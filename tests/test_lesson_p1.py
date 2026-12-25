"""The lesson "From schematic to prototype: a bring-up plan": every number it teaches is computed by its lab, the
statements it makes about those numbers hold, the frames of its interactive figure show the lab's values, and the
lab agrees with the labs of the running inverter design."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import lesson_checks as course  # noqa: E402

import loss_core as lc  # noqa: E402
import p1_bring_up as figures  # noqa: E402
import practice_bring_up as lab  # noqa: E402
import thermal_electro as te  # noqa: E402

f = course.f
DEGREE = "\u00b0"


def v(quantity: dict) -> float:
    return quantity["value"]


def ma(quantity: dict) -> str:
    return f(1e3 * v(quantity), 0, "mA")


def energy(quantity: dict) -> str:
    return f(v(quantity), 2 if v(quantity) < 10.0 else 1, "J")


class BringUp(course.LessonChecks, unittest.TestCase):
    SLUG = "from-schematic-to-prototype"
    FOLDER = "curriculum/power-electronics/practical-design"
    MODULE = "pe.practical"
    FIGURES = figures
    INTERACTIVE = ("p1-energy",)
    # The running design (10 kW, 800 V, gate levels, dead time, time constant and limit of the thermal lessons) and
    # the assumed values of this lesson (starting voltage, capacitance, auxiliary voltage, band, margin).
    GIVEN = ["10", "800", "18", "150", "48", "470", "24", "20", "1.5"]
    LEAST_QUOTED = 6

    def quoted(self) -> list[str]:
        r = lab.analyse()
        rows, e, wait = r["voltage_stages"]["rows"], r["energy"], r["power_stages"]["wait"]
        start, full = rows[0], rows[-1]
        rated = r["voltage_stages"]["rated_current_at_the_starting_voltage"]
        top, last = r["power_stages"]["rows"][-1], wait["readings"][-1]
        return [
            f(v(r["auxiliary"]["auxiliary_current"]["expected"]), 2, "A"),
            f(v(r["voltage_stages"]["test_current_peak"]), 2, "A"),
            ma(start["supply_current"]["expected"]), ma(full["supply_current"]["expected"]),
            ma(start["supply_current"]["low"]), ma(start["supply_current"]["high"]), ma(start["supply_current"]["limit"]),
            f(v(start["supply_power"]), 1, "W"), f(v(e["fault_power_at_the_starting_voltage"]), 1, "W"),
            energy(e["at_the_starting_voltage"]), energy(e["at_the_full_voltage"]), energy(e["short_circuit_energy_a_device_withstands"]),
            f(v(e["ratio"]), 0),
            f(v(start["turn_off_overshoot"]), 1, "V"), f(v(start["device_peak_voltage"]), 1, "V"),
            f(v(rated["turn_off_overshoot"]), 1, "V"), f(v(rated["device_peak_voltage"]), 1, "V"),
            f(v(top["turn_off_overshoot"]), 1, "V"), f(v(top["device_peak_voltage"]), 1, "V"),
            f(v(r["design"]["blocking_voltage"]), 0, "V"), f(v(r["design"]["device_voltage_limit"]), 0, "V"),
            f(v(last["reading_after_one_minute"]), 1, DEGREE + "C"), f(v(top["sink_temperature"]), 1, DEGREE + "C"),
            f(v(wait["wait_time"]), 0, "s"), f(v(top["junction_temperature"]), 1, DEGREE + "C"),
            f(v(full["turn_off_overshoot"]), 1, "V"), f(v(r["inputs"]["laboratory_temperature"]), 0, DEGREE + "C"),
            f(v(r["reference"]["ambient_temperature_of_the_design_lessons"]), 0, DEGREE + "C"),
            f(te.analyse()["loop"]["junction_temperature"]["value"], 1, DEGREE + "C"),
            f(1e6 * v(r["reference"]["short_circuit_withstand_time"]), 0, "\u03bcs"),
        ]

    # ---- agreement with the labs of the running design
    def test_the_design_is_the_inverter_of_the_earlier_modules(self):
        import device_core as dev
        import gate_drive_dead_time as gdt
        import thermal_electro as te
        r = lab.analyse()
        d, aux = r["design"], r["auxiliary"]
        self.assertEqual((v(d["dc_link_voltage"]), v(d["rated_power"]), v(d["switching_frequency"])), (800.0, 10_000.0, 10_050.0))
        self.assertEqual(v(d["rated_peak_phase_current"]), dev.I_LOAD)
        self.assertEqual((v(aux["gate_voltage_on"]), v(aux["gate_voltage_off"])), (dev.MOSFET.v_gs_on, dev.MOSFET.v_gs_off))
        self.assertEqual((v(aux["gate_voltage_on"]), v(aux["gate_voltage_off"])), (18.0, -4.0))
        self.assertEqual(v(aux["gate_charge_at_the_design_point"]), dev.gate_charge()["q_g"])
        protection = gdt.analyse()
        self.assertEqual(v(aux["dead_time"]), v(protection["timing"]["chosen_dead_time"]))
        self.assertEqual(v(aux["dead_time"]), 150e-9)
        short = protection["short_circuit"]
        self.assertAlmostEqual(v(r["energy"]["short_circuit_energy_a_device_withstands"]), v(short["energy_at_withstand_time"]), places=12)
        self.assertEqual(v(d["device_voltage_limit"]), v(short["soft_turn_off"]["voltage_limit"]))
        self.assertEqual(v(r["power_stages"]["wait"]["sink_time_constant"]), lc.TAU_SA)
        self.assertEqual(lc.TAU_SA, 150.0)
        self.assertEqual(v(d["junction_design_limit"]), 150.0)
        # The full-power step is the operating point of the electro-thermal lesson in a laboratory at 25 degC.
        point = te.analyse(t_ambient=25.0)["loop"]
        top = r["power_stages"]["rows"][-1]
        self.assertAlmostEqual(v(top["junction_temperature"]), v(point["junction_temperature"]), places=6)
        self.assertAlmostEqual(v(top["loss_per_device"]), v(point["loss_per_device"]), places=6)
        # Its turn-off is the one of the sized gate drive.
        self.assertEqual(v(top["device_peak_voltage"]), dev.design_event("off").metrics["v_ds_peak"])

    def test_the_peak_at_full_power_is_that_of_the_gate_drive_lesson(self):
        import gate_drive_sizing as sizing
        top = lab.analyse()["power_stages"]["rows"][-1]
        sized = sizing.analyse()["overshoot"]
        # The gate-drive lab uses the unrounded resistance, this lab the rounded one of the design: a tenth of a volt.
        self.assertAlmostEqual(v(top["device_peak_voltage"]), v(sized["turn_off_peak_voltage_sized"]), delta=0.1)
        self.assertEqual(v(lab.analyse()["design"]["device_voltage_limit"]), v(sized["design_limit_80_percent_of_blocking_voltage"]))

    def test_the_loss_of_the_stages_agrees_with_the_loss_lessons(self):
        import loss_budget as lb
        r = lab.analyse()
        full = r["voltage_stages"]["rows"][-1]
        quarter = r["power_stages"]["rows"][0]
        # Circulating a quarter of the current at 800 V loses what delivering a quarter of the power loses, within 2 %.
        self.assertLess(abs(v(full["supply_power"]) / v(quarter["loss_of_the_power_stage"]) - 1.0), 0.02)
        self.assertLess(abs(v(r["cross_check"]["difference"])), 0.05)
        budget = lb.budget(1.0, v(r["power_stages"]["rows"][-1]["junction_temperature"]), lc.F_SW, 1)
        self.assertAlmostEqual(v(r["power_stages"]["rows"][-1]["loss_on_the_sink"]),
                               sum(budget["parts"][k] for k in ("semiconductor_conduction", "semiconductor_switching", "semiconductor_dead_time")), places=6)

    # ---- the statements the lesson makes about its numbers
    def test_stage_one_expects_what_the_auxiliary_supply_delivers(self):
        aux = lab.analyse()["auxiliary"]
        power = lc.P_AUXILIARY + 6 * (lc.P_DRIVER_QUIESCENT + v(aux["gate_charge_without_dc_link"]) * 22.0 * 10_050.0)
        self.assertAlmostEqual(v(aux["auxiliary_current"]["expected"]), power / 24.0, places=12)
        self.assertLess(v(aux["gate_charge_without_dc_link"]), v(aux["gate_charge_at_the_design_point"]))

    def test_the_supply_delivers_only_the_loss_and_less_current_at_full_voltage(self):
        rows = lab.analyse()["voltage_stages"]["rows"]
        currents = [v(row["supply_current"]["expected"]) for row in rows]
        for row in rows:
            self.assertAlmostEqual(v(row["supply_current"]["expected"]), v(row["supply_power"]) / v(row["dc_link_voltage"]), places=12)
            self.assertLess(v(row["supply_current"]["high"]), v(row["supply_current"]["limit"]))
            self.assertAlmostEqual(v(row["supply_current"]["low"]), 0.8 * v(row["supply_current"]["expected"]), places=12)
            self.assertAlmostEqual(v(row["supply_current"]["limit"]), 1.5 * v(row["supply_current"]["expected"]), places=12)
        self.assertEqual(max(currents), currents[0])                       # largest at 48 V
        self.assertEqual(v(rows[currents.index(min(currents))]["dc_link_voltage"]), 400.0)   # "a minimum near 400 V"
        self.assertLess(currents[-1], 0.5 * currents[0])                   # "only 24 mA"
        # "mostly conduction" at 48 V, "nearly all of it conduction and winding resistance".
        parts = {k: v(q) for k, q in rows[0]["loss_parts"].items()}
        self.assertGreater(parts["semiconductor_conduction"], 0.5 * v(rows[0]["supply_power"]))
        self.assertGreater(parts["semiconductor_conduction"] + parts["inductor_winding"], 0.9 * v(rows[0]["supply_power"]))
        # Switching and core loss grow with the voltage and are still the smaller part at 400 V (answer 5).
        at_400 = {k: v(q) for k, q in rows[3]["loss_parts"].items()}
        self.assertGreater(at_400["semiconductor_switching"], parts["semiconductor_switching"])
        self.assertGreater(at_400["inductor_core"], parts["inductor_core"])
        # The prediction of "Try it": twice the test current more than doubles the supply current at 48 V.
        twice = lab.analyse(test_current=0.5)["voltage_stages"]["rows"][0]
        self.assertGreater(v(twice["supply_current"]["expected"]), 2.0 * currents[0])

    def test_the_energy_grows_with_the_square_of_the_voltage(self):
        r = lab.analyse()
        e, rows = r["energy"], r["voltage_stages"]["rows"]
        for row in rows:
            self.assertAlmostEqual(v(row["stored_energy"]), 0.5 * 470e-6 * v(row["dc_link_voltage"]) ** 2, places=12)
        self.assertAlmostEqual(v(e["ratio"]), (800.0 / 48.0) ** 2, places=9)
        # "of the size of": within a fifth of what a device withstands, and just above it (the figure).
        self.assertLess(abs(v(e["at_the_starting_voltage"]) / v(e["short_circuit_energy_a_device_withstands"]) - 1.0), 0.2)
        self.assertGreater(v(e["at_the_starting_voltage"]), v(e["short_circuit_energy_a_device_withstands"]))
        self.assertGreater(v(e["full_voltage_over_withstand"]), 250.0)       # "about three hundred times" in the figure's text
        self.assertLess(v(e["full_voltage_over_withstand"]), 350.0)
        self.assertAlmostEqual(v(e["fault_power_at_the_starting_voltage"]), 48.0 * v(rows[0]["supply_current"]["limit"]), places=12)

    def test_the_overshoot_follows_the_current(self):
        r = lab.analyse()
        by = {(v(row["dc_link_voltage"]), v(row["share_of_rated_current"])): v(row["overshoot"]) for row in r["overshoot"]["rows"]}
        # "hardly on the voltage": at the rated current the two voltages differ by less than a sixth ...
        self.assertLess(abs(by[(48.0, 1.0)] / by[(800.0, 1.0)] - 1.0), 1.0 / 6.0)
        # ... while four times the current gives three times the overshoot or more at either voltage.
        self.assertGreater(by[(48.0, 1.0)], 3.0 * by[(48.0, 0.25)])
        self.assertGreater(by[(800.0, 1.0)], 3.0 * by[(800.0, 0.25)])
        # What the figure shows at the test current: the lower voltage gives about twice the overshoot, and the lines cross.
        self.assertGreater(by[(48.0, 0.25)], 1.8 * by[(800.0, 0.25)])
        self.assertGreater(by[(48.0, 0.5)], by[(800.0, 0.5)])
        self.assertLess(by[(48.0, 0.75)], by[(800.0, 0.75)])
        self.assertEqual(v(r["reference"]["short_circuit_withstand_time"]), 3e-6)
        steps = [v(row["turn_off_overshoot"]) for row in r["power_stages"]["rows"]]
        self.assertEqual(steps, sorted(steps))
        rated = r["voltage_stages"]["rated_current_at_the_starting_voltage"]
        self.assertLessEqual(v(rated["modulation_index"]), 1.0)             # 48 V can drive the rated current
        self.assertEqual(v(rated["turn_off_overshoot"]), by[(48.0, 1.0)])
        self.assertAlmostEqual(v(rated["device_peak_voltage"]), 48.0 + by[(48.0, 1.0)], places=9)
        for row in r["voltage_stages"]["rows"] + r["power_stages"]["rows"]:
            self.assertLess(v(row["device_peak_voltage"]), 960.0)
        self.assertEqual(r["power_stages"]["rows"][0]["device_peak_voltage"], r["voltage_stages"]["rows"][-1]["device_peak_voltage"])

    def test_a_temperature_read_too_early_is_too_low(self):
        r = lab.analyse()
        wait, rows = r["power_stages"]["wait"], r["power_stages"]["rows"]
        self.assertAlmostEqual(v(wait["wait_time"]), 150.0 * math.log(20.0), places=9)
        last = wait["readings"][-1]
        self.assertLess(v(last["reading_after_one_minute"]), v(last["settled"]) - 15.0)
        self.assertLess(v(last["still_to_come"]), 1.5)
        for reading, row in zip(wait["readings"], rows):
            self.assertEqual(v(reading["settled"]), v(row["sink_temperature"]))
            self.assertTrue(row["within_design_limit"])
            self.assertAlmostEqual(v(row["junction_temperature"]), v(row["sink_temperature"]) + v(row["loss_per_device"]) * (lc.R_CS + lc.R_JC), places=6)
            self.assertAlmostEqual(v(row["sink_temperature"]), 25.0 + v(row["loss_on_the_sink"]) * lc.R_SA, places=9)
        # The trace of the figure ends each step at the reading and passes the early reading a minute after the last step.
        trace = lab.thermal_trace(r, 60)
        self.assertAlmostEqual(trace[-1][1], v(last["reading"]), places=9)
        self.assertAlmostEqual(trace[-1][0], 4 * v(wait["wait_time"]), places=9)
        self.assertEqual([t for t, _, _ in trace], sorted(t for t, _, _ in trace))

    # ---- the interactive figure
    def test_every_frame_of_the_energy_figure_shows_what_the_lab_computes(self):
        data = self.manifest("p1-energy")
        rows = lab.analyse()["voltage_stages"]["rows"]
        self.assertEqual([step["number"] for step in data["steps"]], [v(row["dc_link_voltage"]) for row in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], lab.V_START)
        for step, row in zip(data["steps"], rows):
            expected = [energy(row["stored_energy"]), f(v(row["device_peak_voltage"]), 1, "V"), ma(row["supply_current"]["expected"])]
            self.assertEqual([readout["value"]["en"] for readout in step["readouts"]], expected)
            self.assertEqual([readout["value"]["zh-CN"] for readout in step["readouts"]], expected)
            self.assertEqual(step["value"]["en"], f"{step['number']:.0f} V")
            for file, content in self.frame_texts("p1-energy", step).items():
                for text in expected + [f"{step['number']:.0f} V"]:
                    self.assertIn(text, content, file)
            for text in expected:
                self.assertIn(text, step["alt"]["en"])
                self.assertIn(text, step["alt"]["zh-CN"])


if __name__ == "__main__":
    unittest.main()
