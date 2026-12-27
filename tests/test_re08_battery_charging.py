"""The picture-first lesson on battery management and charging: every number taught is computed by its lab from the
battery of the course plant, the phases of the charge end where the model says they must, and the inherited checks
keep the editions in step, the figures current and the interactive figure in its contract."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/renewable-energy"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import re_battery_charging as lab  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import re08_battery_charging  # noqa: E402

SLUG = "battery-management-and-charging"


class BatteryCharging(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/renewable-energy/energy-storage", "re.batteries"
    FIGURES, LEAST_DELIMITERS, INTERACTIVE = re08_battery_charging, 20, ("re08-phases",)
    GIVEN: list[str] = []

    def quoted(self):
        d = lab.analyse()
        limits, charge, balance = d["limits"], d["charge"], d["balancing"]
        return [
            f(limits["cells"], 0), f(v(limits["cell_voltage_min"]), 2, "V"), f(v(limits["cell_voltage_max"]), 2, "V"), f(v(limits["current"]), 0, "A"),
            f(100 * v(d["inputs"]["start"]), 0, "%"), f(v(charge["voltage_above_open_circuit"]), 3, "V"),
            f(100 * v(charge["constant_current"]["state_of_charge_at_its_end"]), 1, "%"), f(v(charge["constant_current"]["time"]), 2, "h"),
            f(v(limits["cut_off_current"]), 1, "A"), f(v(d["converter"]["pack_power_at_the_switch"]) / 1e3, 1, "kW"), f(v(charge["constant_voltage"]["time"]), 2, "h"),
            f(100 * v(charge["state_of_charge_at_the_end"]), 1, "%"), f(v(charge["time_to_full"]), 2, "h"),
            f(v(balance["balancing_current"]), 1, "A"), f(v(balance["time"]), 0, "h"), f(v(balance["energy_unused_without_balancing"]) / 1e3, 2, "kWh"),
        ]

    def test_limits_and_charge_are_those_of_the_design(self):
        d = lab.analyse()
        self.assertTrue(no_nan(d))
        design = plant.design()["battery"]
        self.assertEqual((v(d["limits"]["cell_voltage_max"]), v(d["limits"]["cell_voltage_min"])), (v(design["cell_max"]), v(design["cell_min"])))
        self.assertEqual(v(d["limits"]["cut_off_current"]), v(design["charge_cut_off_current"]))
        self.assertEqual(v(d["limits"]["current"]), v(design["current"]))
        self.assertEqual(v(d["balancing"]["balancing_current"]), v(design["balancing_current"]))
        # The plan quotes these: 3.65 V near 96 %, the charge ends at 2.5 A, 1 Ah at 0.1 A in ten hours.
        self.assertEqual(f(100 * v(d["charge"]["constant_current"]["state_of_charge_at_its_end"]), 0), "96")
        self.assertEqual((v(d["limits"]["cut_off_current"]), v(d["balancing"]["time"])), (2.5, 10.0))

    def test_the_two_phases(self):
        for current in lab.CURRENTS:
            run = lab.charge(current)
            # The constant-current phase ends where OCV + I (R0 + R1) reaches the limit (the RC pair has long settled).
            ocv = plant.open_circuit_voltage(min(run["switch"]["soc"], 1.0))
            self.assertAlmostEqual(ocv + current * (plant.CELL_R0 + plant.CELL_R1), plant.CELL_MAX, delta=0.003, msg=current)
            # Its length is the charge to be stored over the current, the coulombic efficiency counted.
            expected = (run["switch"]["soc"] - lab.START) * plant.CELL_CAPACITY / (plant.COULOMBIC_EFFICIENCY * current)
            self.assertAlmostEqual(run["switch"]["time"] / 3600.0, expected, delta=0.002, msg=current)
            # At the end the current is the cut-off and the cell stands at its limit: OCV = limit - I_cut R0 - v1.
            self.assertLessEqual(run["end"]["soc"], 1.0)
            self.assertGreater(run["end"]["soc"], 0.99)
            # The charge counted is the capacity between the two states of charge over the coulombic efficiency.
            self.assertAlmostEqual(run["charge"] / 3600.0, (run["end"]["soc"] - lab.START) * plant.CELL_CAPACITY / plant.COULOMBIC_EFFICIENCY, delta=0.02)
        rows = lab.analyse()["against_current"]
        times = [v(r["time_to_full"]) for r in rows]
        held = [v(r["constant_voltage"]["time"]) for r in rows]
        switch = [v(r["constant_current"]["state_of_charge_at_its_end"]) for r in rows]
        self.assertEqual(times, sorted(times, reverse=True))
        self.assertEqual(held, sorted(held))                       # "Predict first": the smaller the current, the shorter the phase at constant voltage
        self.assertEqual(switch, sorted(switch, reverse=True))
        self.assertEqual(held[0], 0.0)                             # at the cut-off current itself there is no second phase
        # The voltage never exceeds its limit and the current never its own.
        for row in lab.analyse()["charge"]["trace"]:
            self.assertLessEqual(v(row["cell_voltage"]), plant.CELL_MAX + 1e-9)
            self.assertLessEqual(v(row["current"]), 25.0 + 1e-9)

    def test_balancing_and_the_converter(self):
        d = lab.analyse()
        b = d["balancing"]
        self.assertAlmostEqual(v(b["time"]), v(b["cell_ahead_by"]) / plant.BALANCING_CURRENT)
        self.assertAlmostEqual(v(b["energy_unused_without_balancing"]), 0.02 * plant.battery()["energy"])
        self.assertAlmostEqual(v(lab.analyse(imbalance=2.0)["balancing"]["time"]), 20.0)
        c = d["converter"]
        self.assertAlmostEqual(v(c["bus_current_at_the_switch"]) * plant.DC_BUS * plant.BATTERY_CONVERTER_EFFICIENCY, plant.battery()["max_voltage"] * 25.0)

    def test_statements_of_the_lesson(self):
        text, zh = self.text(), self.text(language="zh-CN")
        for phrase in ("Every parameter is assumed", "Every value is assumed", "too cold"):
            self.assertIn(phrase, text)
        for phrase in ("所有参数都是假设的", "所有数值均为假设"):
            self.assertIn(phrase, zh)

    def test_refusals_and_command_line(self):
        for kwargs in ({"current": 0.0}, {"current": 1.0}, {"current": 40.0}, {"imbalance": 0.0}, {"imbalance": 9.0}, {"current": float("inf")}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/renewable-energy/re_battery_charging.py", ["--current", "60"])
        self.assertEqual(result["limits"]["cells"], plant.CELLS)

    def test_phases_frames_show_what_the_lab_computes(self):
        rows = []
        for current in lab.CURRENTS:
            c = lab.analyse(current=current)["charge"]
            wanted = [f(v(c["time_to_full"]), 2, "h"), f(v(c["constant_voltage"]["time"]), 2, "h"),
                      f(100 * v(c["constant_current"]["state_of_charge_at_its_end"]), 1, "%")]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("re08-phases", [f"{current:g} A" for current in lab.CURRENTS], rows)


if __name__ == "__main__":
    unittest.main()
