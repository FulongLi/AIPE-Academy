"""The picture-first lesson on the battery as a circuit: every number taught is computed by its lab from the battery
of the course plant, the simulated pulse agrees with the closed form of the RC pair, and the inherited checks keep
the editions in step, the figures current and the interactive figure in its contract."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/renewable-energy"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import re_battery_model as lab  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import re07_battery_model  # noqa: E402

SLUG = "battery-models-and-state-of-charge"


class BatteryModel(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/renewable-energy/energy-storage", "re.batteries"
    FIGURES, LEAST_DELIMITERS, INTERACTIVE = re07_battery_model, 20, ("re07-ocv",)
    GIVEN = ["10", "20", "80", "90", "63"]   # per cent: corners of the design's open-circuit curve, and 1 - 1/e of an RC step

    def quoted(self):
        d = lab.analyse()
        pack, pulse, steady, soc = d["pack"], d["pulse"], d["at_the_current"], d["state_of_charge"]
        piece = {(v(r["from"]), v(r["to"])): r for r in soc["pieces_of_the_open_circuit_voltage"]}
        return [
            f(100 * v(d["inputs"]["soc"]), 0, "%"), f(v(pack["cell_open_circuit_voltage"]), 2, "V"), f(pack["cells"], 0), f(v(pack["open_circuit_voltage"]), 1, "V"),
            f(v(d["inputs"]["current"]), 0, "A"), f(v(pulse["instant_step"]), 1, "V"), f(1e3 * v(pack["r0"]), 0, "mΩ"), f(v(pulse["slow_step"]), 1, "V"),
            f(1e3 * v(pack["r1"]), 0, "mΩ"), f(v(pack["tau"]), 0, "s"), f(v(pulse["slow_step_after_two_time_constants"]), 1, "V"),
            f(v(steady["voltage_on_discharge"]), 1, "V"), f(v(steady["heat"]), 0, "W"), f(100 * v(steady["efficiency_on_discharge"]), 1, "%"),
            f(100 * v(pulse["share_after_two_time_constants"]), 0, "%"), f(v(pack["capacity"]), 0, "Ah"),
            f(v(soc["current_sensor_offset"]), 1, "A"), f(100 * v(soc["drift_in_an_hour"]), 1, "%"), f(100 * v(soc["drift_in_a_day"]), 1, "%"),
            f(1e3 * v(soc["cell_voltage_error"]), 0, "mV"),
            f(100 * v(piece[(0.2, 0.5)]["error_for_the_voltage_error_of_the_design"]), 1, "%"),
            f(100 * v(piece[(0.5, 0.8)]["error_for_the_voltage_error_of_the_design"]), 1, "%"),
            f(100 * v(piece[(0.9, 1.0)]["error_for_the_voltage_error_of_the_design"]), 2, "%"),
        ]

    def test_the_pack_is_that_of_the_design(self):
        d = lab.analyse()
        self.assertTrue(no_nan(d))
        design = plant.design()["battery"]
        for key in ("r0", "r1", "c1"):
            self.assertAlmostEqual(v(d["pack"][key]), v(design[key]), places=12)
        self.assertAlmostEqual(v(d["pack"]["open_circuit_voltage"]), plant.CELLS * plant.open_circuit_voltage(plant.SOC_START))
        # The plan quotes these.
        self.assertEqual([f(v(d["pack"]["open_circuit_voltage"]), 1), f(v(d["pulse"]["instant_step"]), 1), f(v(d["pulse"]["slow_step"]), 1),
                          f(v(d["at_the_current"]["heat"]), 0)], ["422.4", "9.6", "6.4", "400"])
        # "Within about a minute": two time constants of 30 s bring most of the slow step.
        self.assertEqual(2.0 * v(d["pack"]["tau"]), 60.0)
        self.assertGreater(v(d["pulse"]["share_after_two_time_constants"]), 0.85)

    def test_the_pulse_is_the_closed_form_of_the_rc_pair(self):
        for soc, current in ((0.5, 25.0), (0.3, 10.0), (0.9, 25.0)):
            rows = lab.pulse(soc, current)
            capacity = plant.CELL_CAPACITY * 3600.0
            for time, volts, _ in rows[1:]:
                on = min(time, lab.PULSE)
                state = soc - current * on / capacity
                v1 = current * plant.CELL_R1 * (1.0 - math.exp(-on / plant.CELL_TAU))
                if time >= lab.PULSE:
                    v1 *= math.exp(-(time - lab.PULSE) / plant.CELL_TAU)
                amps = current if time < lab.PULSE else 0.0
                expected = plant.CELLS * (plant.open_circuit_voltage(state) - amps * plant.CELL_R0 - v1)
                self.assertAlmostEqual(volts, expected, places=6, msg=(soc, current, time))
            back = lab.read_back(rows, current)
            self.assertAlmostEqual(v(back["r0"]), lab.PACK["r0"], places=9)
            self.assertAlmostEqual(v(back["r1"]), lab.PACK["r1"], delta=0.03 * lab.PACK["r1"])
            self.assertAlmostEqual(v(back["tau"]), plant.CELL_TAU, delta=3.0)
        # "Predict first": at 90 % the two steps are the same; only the voltage the pack returns to has moved more.
        low, high = lab.analyse(soc=0.5)["pulse"], lab.analyse(soc=0.9)["pulse"]
        self.assertEqual((v(low["instant_step"]), v(low["slow_step"])), (v(high["instant_step"]), v(high["slow_step"])))
        self.assertGreater(v(high["read_back"]["open_circuit_voltage_moved_by_the_charge_taken"]), v(low["read_back"]["open_circuit_voltage_moved_by_the_charge_taken"]))

    def test_heat_efficiency_and_the_voltage_against_state_of_charge(self):
        d = lab.analyse()
        for row in d["against_current"]:
            self.assertAlmostEqual(v(row["heat"]), v(row["current"]) ** 2 * (lab.PACK["r0"] + lab.PACK["r1"]))
            self.assertAlmostEqual(v(row["heat"]), v(row["voltage_lost"]) * v(row["current"]))
            self.assertAlmostEqual(v(row["efficiency_on_discharge"]), 1.0 - v(row["voltage_lost"]) / v(row["open_circuit_voltage"]))
        rows = d["against_state_of_charge"]
        self.assertEqual([v(r["state_of_charge"]) for r in rows], list(lab.SOCS))
        ocv = [v(r["open_circuit_voltage"]) for r in rows]
        self.assertEqual(ocv, sorted(ocv))
        self.assertEqual((ocv[0], ocv[-1]), (plant.CELLS * 2.80, plant.CELLS * 3.65))
        # Only at the very top does a charge at full current leave the range of the pack.
        self.assertEqual([r["within_the_voltage_limits_on_charge"] for r in rows], [True] * 10 + [False])
        self.assertTrue(all(r["within_the_voltage_limits_on_discharge"] for r in rows))

    def test_the_state_of_charge(self):
        soc = lab.analyse()["state_of_charge"]
        self.assertAlmostEqual(v(soc["drift_per_ampere_of_offset"]), 1.0 / 50.0)
        pieces = soc["pieces_of_the_open_circuit_voltage"]
        self.assertEqual(len(pieces), len(plant.OCV_CURVE) - 1)
        for piece in pieces:
            # One millivolt along the piece moves the state of charge by what the lab says.
            s0 = 0.5 * (v(piece["from"]) + v(piece["to"]))
            s1 = s0 + v(piece["state_of_charge_per_millivolt"])
            self.assertAlmostEqual(plant.open_circuit_voltage(s1) - plant.open_circuit_voltage(s0), 1e-3, places=9)
            self.assertAlmostEqual(v(piece["error_for_the_voltage_error_of_the_design"]), 1e3 * plant.CELL_VOLTAGE_ERROR * v(piece["state_of_charge_per_millivolt"]))
        # The sensor errors are those of the design, and the drift is their integral.
        self.assertEqual((v(soc["current_sensor_offset"]), v(soc["cell_voltage_error"])), (plant.CURRENT_SENSOR_OFFSET, plant.CELL_VOLTAGE_ERROR))
        self.assertAlmostEqual(v(soc["drift_in_a_day"]), 24.0 * v(soc["drift_in_an_hour"]))
        self.assertAlmostEqual(v(soc["drift_in_an_hour"]), plant.CURRENT_SENSOR_OFFSET * v(soc["drift_per_ampere_of_offset"]))
        flat = max(v(p["state_of_charge_per_millivolt"]) for p in pieces)
        steep = min(v(p["state_of_charge_per_millivolt"]) for p in pieces)
        self.assertGreater(flat / steep, 30.0)

    def test_statements_of_the_lesson(self):
        text, zh = self.text(), self.text(language="zh-CN")
        for phrase in ("Every parameter is assumed", "Every value is assumed", "typical shape with assumed numbers"):
            self.assertIn(phrase, text)
        for phrase in ("所有参数都是假设的", "所有数值均为假设"):
            self.assertIn(phrase, zh)

    def test_refusals_and_command_line(self):
        for kwargs in ({"soc": 0.0}, {"soc": 1.0}, {"current": 0.0}, {"current": 30.0}, {"soc": float("nan")}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/renewable-energy/re_battery_model.py", ["--soc", "1.5"])
        self.assertAlmostEqual(result["pack"]["open_circuit_voltage"]["value"], 422.4, places=9)

    def test_ocv_frames_show_what_the_lab_computes(self):
        rows = []
        for row in lab.analyse()["against_state_of_charge"]:
            wanted = [f(v(row[key]), 1, "V") for key in ("open_circuit_voltage", "voltage_on_discharge", "voltage_on_charge")]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("re07-ocv", [f"{100 * s:.0f} %" for s in lab.SOCS], rows)


if __name__ == "__main__":
    unittest.main()
