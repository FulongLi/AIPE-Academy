"""The lesson "Grounding and shielding": every number it teaches is computed by its lab, what it says about those
numbers holds, the two editions are in step, its figures are current, and every frame and read-out of its interactive
figure shows what the lab computes for that step."""
import math
import unittest

import course_lesson_checks as course
from course_lesson_checks import f

import device_core as dev  # noqa: E402
import e3_grounding as figures  # noqa: E402
import emi_grounding as lab  # noqa: E402
import gate_drive_high_side as high  # noqa: E402

MU = "\u03bc"


def v(quantity: dict) -> float:
    return quantity["value"]


class GroundingAndShielding(course.LessonChecks, unittest.TestCase):
    SLUG = "grounding-and-shielding"
    FOLDER = "curriculum/power-electronics/practical-design"
    MODULE = "pe.emi-pcb"
    FIGURES = figures
    INTERACTIVE = ("e3-return",)
    # Assumed values the lesson states: the return capacitor in nF, the shared length and the length of the lead in mm.
    GIVEN = ["4.7", "10", "100"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def quoted(self) -> list[str]:
        r = self.r
        edge, caps, back = r["edge"], r["capacitances"], r["local_return"]
        shared, sp = r["shared_conductor"], r["star_and_plane"]
        return [
            f(v(edge["swing"]), 0, "V"), f(v(edge["steepest_dv_dt"]) / 1e9, 1, "V/ns"), f(v(edge["equivalent_frequency"]) / 1e6, 1, "MHz"),
            f(v(caps["into_chassis"]["capacitance"]) * 1e12, 1, "pF"), f(v(caps["into_chassis"]["peak_current"]), 2, "A"),
            f(v(back["chosen"]["peak_earth_current"]), 2, "A"), f(v(back["without_capacitor"]["peak_earth_current"]), 2, "A"),
            f(v(caps["isolation_barrier"]["capacitance"]) * 1e12, 0, "pF"), f(v(caps["isolation_barrier"]["peak_current"]), 2, "A"),
            f(v(shared["at_shared_length"]["error_voltage"]), 2, "V"), f(v(shared["shunt_signal"]) * 1e3, 1, "mV"),
            f(v(sp["star_lead"]["voltage_of_barrier_current"]), 2, "V"), f(v(sp["plane_path"]["voltage_of_barrier_current"]) * 1e3, 1, "mV"),
            f(v(sp["plane_path_if_it_carried_the_load_current"]["voltage"]) * 1e3, 1, "mV"),
            f(v(sp["star_lead"]["inductive_above"]) / 1e3, 0, "kHz"),
        ]

    # ---- what the lesson says about its numbers
    def test_the_givens_are_the_assumed_values_of_the_lab(self):
        self.assertEqual((lab.C_RETURN, lab.SHARED_LENGTH, lab.STAR_LENGTH), (4.7e-9, 10e-3, 100e-3))
        self.assertEqual(v(self.r["inputs"]["return_capacitance"]), 4.7e-9)

    def test_the_inverter_is_the_one_of_the_gate_drive_lessons(self):
        gate = high.analyse()
        self.assertEqual(v(self.r["edge"]["steepest_dv_dt"]), v(gate["switch_node"]["steepest_dv_dt"]))
        self.assertEqual(v(self.r["edge"]["swing"]), dev.V_DC)
        barrier = self.r["capacitances"]["isolation_barrier"]
        self.assertAlmostEqual(v(barrier["peak_current"]), v(gate["isolated"]["common_mode_current_signal_isolator"])
                               + v(gate["isolated"]["common_mode_current_supply"]), places=12)

    def test_the_capacitor_takes_most_of_the_edge_and_removes_no_charge(self):
        back = self.r["local_return"]
        self.assertGreater(v(back["chosen"]["share_kept_local"]), 0.5)
        self.assertLess(v(back["chosen"]["peak_earth_current"]), v(back["without_capacitor"]["peak_earth_current"]))
        self.assertEqual(v(back["chosen"]["charge_through_earth"]), v(back["without_capacitor"]["charge_through_earth"]))
        self.assertAlmostEqual(v(back["chosen"]["time_constant"]),
                               v(back["supply_resistance_to_earth"]) * (v(self.r["capacitances"]["into_chassis"]["capacitance"]) + 4.7e-9), places=18)

    def test_the_shared_trace_and_the_signal(self):
        shared = self.r["shared_conductor"]
        per_mm = v(shared["at_shared_length"]["inductance"]) * 1e9 / 10.0
        self.assertTrue(0.5 < per_mm < 1.5)                       # "roughly a nanohenry per millimetre"
        self.assertTrue(0.02 < v(shared["shunt_signal"]) < 0.1)   # "some tens of millivolts"
        self.assertGreater(v(shared["at_shared_length"]["inductive_voltage"]), 10 * v(shared["at_shared_length"]["resistive_voltage"]))
        self.assertLess(v(shared["length_at_which_error_equals_signal"]), 5e-3)   # "a few millimetres" (title of Figure 4)

    def test_star_and_plane(self):
        sp, edge = self.r["star_and_plane"], self.r["edge"]
        load = sp["plane_path_if_it_carried_the_load_current"]
        self.assertGreater(v(load["voltage"]), v(load["shunt_signal"]))
        self.assertAlmostEqual(v(edge["equivalent_frequency"]), 1.0 / (2.0 * v(edge["duration"])), places=3)
        self.assertLess(dev.F_SW, v(sp["star_lead"]["inductive_above"]))          # a resistor at the switching frequency
        self.assertGreater(v(edge["equivalent_frequency"]), 10 * v(sp["star_lead"]["inductive_above"]))
        for key in ("impedance_at_switching_frequency", "impedance_at_edge_frequency"):
            self.assertGreater(v(sp["star_lead"][key]), 10 * v(sp["plane_path"][key]))   # "far lower at both"

    def test_the_shield(self):
        shield = self.r["shield"]
        self.assertLess(v(shield["shield_to_dc_link"]["earth_current_over_unshielded"]), 0.01)
        self.assertEqual(v(shield["shield_to_heat_sink"]["earth_current_peak"]), v(shield["no_shield"]["earth_current_peak"]))
        self.assertGreater(v(shield["case_to_sink_thermal_resistance_two_layers"]), v(shield["case_to_sink_thermal_resistance_one_layer"]))

    def test_the_answers(self):
        text, zh = self.text(), self.text(language="zh-CN")
        c = lab.plate_capacitance(150e-6, 0.3e-3, 5.0)
        slope = 2 * math.pi * 20e6 * 0.3
        rows = {round(v(row["wire_spacing"]) * 1e3, 1): row for row in self.r["magnetic"]["against_spacing"]}
        last = self.r["local_return"]["steps"][-1]
        self.assertEqual(v(last["return_capacitance"]), 47e-9)
        for string in (f(c * 1e12, 1, "pF"), f(c * 30e9, 2, "A"), f(v(last["peak_earth_current"]), 2, "A"),
                       f(v(self.r["capacitances"]["into_chassis"]["charge_per_edge"]) * 1e9, 1, "nC"),
                       f(slope / 1e6, 1, f"A/{MU}s"), f(5e-9 * slope, 2, "V"),
                       f(v(rows[5.0]["induced_voltage"]), 2, "V"), f(v(rows[0.2]["induced_voltage"]) * 1e3, 1, "mV")):
            self.assertIn(string, text.split("<details>")[1])
            self.assertIn(string, zh.split("<details>")[1])

    # ---- the figures
    def test_the_figures_show_the_numbers_of_the_lab(self):
        r, outputs = self.r, self.outputs()
        caps, sp, shield = r["capacitances"], r["star_and_plane"], r["shield"]
        expected = {
            "e3-pulses": [f(v(caps[key]["peak_current"]), 2, "A") for key in ("load_cable_to_screen", "tab_to_heat_sink", "isolation_barrier")]
                         + [f(v(r["edge"]["duration"]) * 1e9, 1, "ns"), f(v(r["edge"]["steepest_dv_dt"]) / 1e9, 1, "V/ns")],
            "e3-shared": [f(v(r["shared_conductor"]["at_shared_length"]["error_voltage"]), 2, "V"),
                          f(v(r["shared_conductor"]["shunt_signal"]) * 1e3, 1, "mV"),
                          f(v(r["shared_conductor"]["length_at_which_error_equals_signal"]) * 1e3, 1, "mm")],
            "e3-star-plane": [f(v(sp["star_lead"]["impedance_at_edge_frequency"]), 1, "\u03a9"), f(v(sp["plane_path"]["impedance_at_edge_frequency"]), 2, "\u03a9"),
                              f(v(sp["star_lead"]["inductive_above"]) / 1e3, 0, "kHz")],
            "e3-shield": [f(v(shield["no_shield"]["earth_current_peak"]), 2, "A"), f(v(shield["shield_to_dc_link"]["earth_current_peak"]) * 1e3, 1, "mA")],
        }
        for name, strings in expected.items():
            for tail in (".svg", ".narrow.svg", ".zh-CN.svg", ".zh-CN.narrow.svg"):
                content = outputs[f"{figures.OUT}/{name}{tail}"]
                for string in strings:
                    self.assertIn(string, content, f"{name}{tail} does not show {string}")
        # A practice lesson: every figure says that it is a calculation or a placeholder.
        for name in figures.FIGURES:
            content = outputs[f"{figures.OUT}/{name}.svg"]
            self.assertTrue(any(word in content for word in ("calculat", "Placeholder")), name)

    def test_every_step_of_the_interactive_figure_is_what_the_lab_computes(self):
        data = self.manifest("e3-return")
        steps = self.r["local_return"]["steps"]
        self.assertEqual(len(data["steps"]), len(steps))
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["default"], list(lab.C_RETURN_STEPS).index(lab.C_RETURN))
        without = f(v(self.r["local_return"]["without_capacitor"]["peak_earth_current"]), 2, "A")
        edge = lab.Edge(v(self.r["edge"]["swing"]), v(self.r["edge"]["steepest_dv_dt"]))
        for step, row in zip(data["steps"], steps):
            c = v(row["return_capacitance"])
            # The row is the lab's own calculation for this capacitance.
            again = lab.LocalReturn(edge, v(self.r["capacitances"]["into_chassis"]["capacitance"]), c).row()
            self.assertEqual(again, row)
            self.assertAlmostEqual(step["number"], c * 1e9, places=9)
            name = f"{c * 1e9:g} nF"
            values = [f(v(row["peak_earth_current"]), 2, "A"), f"{100 * v(row['share_kept_local']):.0f} %", f(v(row["time_constant"]) * 1e9, 0, "ns")]
            self.assertEqual(step["value"], {"en": name, "zh-CN": name})
            self.assertEqual([readout["value"]["en"] for readout in step["readouts"]], values)
            self.assertEqual([readout["value"]["zh-CN"] for readout in step["readouts"]], values)
            for language in ("en", "zh-CN"):
                for string in [name] + values:
                    self.assertIn(string, step["alt"][language])
            for file, content in self.frame_texts("e3-return", step).items():
                for string in [f"= {name}", without] + [f": {value}" for value in values]:
                    self.assertIn(string, content, f"{file} does not show {string}")
        peaks = [v(row["peak_earth_current"]) for row in steps]
        self.assertEqual(peaks, sorted(peaks, reverse=True))


if __name__ == "__main__":
    unittest.main()
