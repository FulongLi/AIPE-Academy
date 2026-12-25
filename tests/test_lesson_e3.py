"""The lesson "Grounding and shielding": every number it teaches is computed by its lab, what it says about those
numbers holds, the two editions are in step, its figures are current, and every frame and read-out of its interactive
figure shows what the lab computes for that step."""
import math
import unittest

import lesson_checks as course
from lesson_checks import f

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
    # Assumed values the lesson states: the return capacitor in nF, the shared length and the length of the lead in mm
    # (the cable's capacitance in pF is 100 too), the tab's area in mm2 and its insulator in mm, the supply in Ohm, the
    # width of the trace in mm, the permittivity of free space in pF/m, the shield's lead in nH (10, as the shared length).
    GIVEN = ["4.7", "10", "100", "200", "0.2", "25", "0.5", "8.85"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def quoted(self) -> list[str]:
        r = self.r
        edge, caps, back = r["edge"], r["capacitances"], r["local_return"]
        shared, sp, shield = r["shared_conductor"], r["star_and_plane"], r["shield"]
        return [
            f(v(edge["swing"]), 0, "V"), f(v(edge["steepest_dv_dt"]) / 1e9, 1, "V/ns"), f(v(edge["equivalent_frequency"]) / 1e6, 1, "MHz"),
            f(v(edge["rise_time_10_90"]) * 1e9, 1, "ns"),
            f(v(caps["tab_to_heat_sink"]["capacitance"]) * 1e12, 1, "pF"),
            f(v(caps["into_chassis"]["capacitance"]) * 1e12, 1, "pF"), f(v(caps["into_chassis"]["peak_current"]), 2, "A"),
            f(v(back["chosen"]["peak_earth_current"]), 2, "A"), f(v(back["without_capacitor"]["peak_earth_current"]), 2, "A"),
            f(v(caps["isolation_barrier"]["capacitance"]) * 1e12, 0, "pF"), f(v(caps["isolation_barrier"]["peak_current"]), 2, "A"),
            f(v(caps["isolation_barrier"]["supply_transformer"]) * 1e12, 0, "pF"),
            f(v(shared["at_shared_length"]["error_voltage"]), 2, "V"), f(v(shared["shunt_signal"]) * 1e3, 1, "mV"),
            f(v(shared["load_current_peak"]), 1, "A"),
            f(v(sp["star_lead"]["voltage_of_barrier_current"]), 2, "V"), f(v(sp["plane_path"]["voltage_of_barrier_current"]) * 1e3, 1, "mV"),
            f(v(sp["plane_path_if_it_carried_the_load_current"]["voltage"]) * 1e3, 1, "mV"),
            f(v(sp["star_lead"]["inductive_above"]) / 1e3, 0, "kHz"),
            f(v(shield["no_shield"]["earth_current_peak"]), 2, "A"), f(v(shield["shield_to_dc_link"]["earth_current_peak"]), 2, "A"),
        ]

    # ---- what the lesson says about its numbers
    def test_the_givens_are_the_assumed_values_of_the_lab(self):
        self.assertEqual((lab.C_RETURN, lab.SHARED_LENGTH, lab.STAR_LENGTH), (4.7e-9, 10e-3, 100e-3))
        self.assertEqual((lab.PAD_AREA, lab.PAD_THICKNESS, lab.PAD_PERMITTIVITY), (200e-6, 0.2e-3, 4.0))
        self.assertEqual((lab.CABLE_CAPACITANCE * lab.CABLE_LENGTH, lab.R_SUPPLY, lab.TRACE_WIDTH, lab.R_SHUNT, lab.SHIELD_LEAD),
                         (100e-12, 25.0, 0.5e-3, 2e-3, 10e-9))
        self.assertAlmostEqual(lab.EPS0 * 1e12, 8.85, places=2)
        self.assertEqual(v(self.r["capacitances"]["isolation_barrier"]["signal_isolator"]), 2e-12)
        self.assertEqual(v(self.r["inputs"]["return_capacitance"]), 4.7e-9)

    def test_the_edge_is_the_one_of_the_device_layout_and_probing_lessons(self):
        event, edge = dev.design_event("off"), self.r["edge"]
        self.assertEqual(v(edge["steepest_dv_dt"]), dev.steepest_slope(event))
        self.assertEqual(v(edge["rise_time_10_90"]), event.metrics["voltage_time_10_90"])
        self.assertEqual(v(edge["peak_voltage"]), event.metrics["v_ds_peak"])
        self.assertEqual(v(edge["swing"]), dev.V_DC)
        self.assertAlmostEqual(v(edge["equivalent_frequency"]), 0.35 / v(edge["rise_time_10_90"]), places=3)
        gate = high.analyse()
        self.assertEqual(v(edge["steepest_dv_dt_of_all_design_edges"]), v(gate["switch_node"]["steepest_dv_dt"]))
        self.assertLess(v(edge["steepest_dv_dt"]), v(edge["steepest_dv_dt_of_all_design_edges"]))
        barrier = self.r["capacitances"]["isolation_barrier"]
        self.assertAlmostEqual(v(barrier["capacitance"]), high.C_ISOLATOR + high.C_SUPPLY, places=18)
        self.assertAlmostEqual(v(barrier["peak_current"]), v(barrier["capacitance"]) * v(edge["steepest_dv_dt"]), places=12)
        self.assertAlmostEqual(v(self.r["magnetic"]["current_slope"]) / 1e9, 2.00, places=2)   # the 2.00 A/ns of the lesson on layout

    def test_the_capacitor_takes_most_of_the_edge_and_removes_no_charge(self):
        back = self.r["local_return"]
        self.assertGreater(v(back["chosen"]["share_kept_local"]), 0.5)
        self.assertLess(v(back["chosen"]["peak_earth_current"]), v(back["without_capacitor"]["peak_earth_current"]))
        self.assertEqual(v(back["chosen"]["charge_through_earth"]), v(back["without_capacitor"]["charge_through_earth"]))
        # Step 3 of the worked example: without a capacitor the peak is a little under C dv/dt, because R and Cs lag.
        injected = v(self.r["capacitances"]["into_chassis"]["peak_current"])
        self.assertTrue(0.95 * injected < v(back["without_capacitor"]["peak_earth_current"]) < injected)
        self.assertAlmostEqual(v(back["chosen"]["time_constant"]),
                               v(back["supply_resistance_to_earth"]) * (v(self.r["capacitances"]["into_chassis"]["capacitance"]) + 4.7e-9), places=18)

    def test_the_shared_trace_and_the_signal(self):
        shared = self.r["shared_conductor"]
        per_mm = v(shared["at_shared_length"]["inductance"]) * 1e9 / 10.0
        self.assertTrue(0.7 < per_mm < 1.0)                       # "somewhat under a nanohenry per millimetre"
        self.assertTrue(0.02 < v(shared["shunt_signal"]) < 0.1)   # "some tens of millivolts"
        self.assertGreater(v(shared["at_shared_length"]["inductive_voltage"]), 10 * v(shared["at_shared_length"]["resistive_voltage"]))
        self.assertLess(v(shared["length_at_which_error_equals_signal"]), 2e-3)   # "a millimetre or two" (title of Figure 4)
        # The prediction of "Try it": at 2 mm the error is still above the signal.
        self.assertGreater(v(lab.analyse(shared_length=2e-3)["shared_conductor"]["at_shared_length"]["error_over_signal"]), 1.0)

    def test_star_and_plane(self):
        sp, edge = self.r["star_and_plane"], self.r["edge"]
        load = sp["plane_path_if_it_carried_the_load_current"]
        self.assertGreater(v(load["voltage"]), v(load["shunt_signal"]))
        self.assertLess(dev.F_SW, v(sp["star_lead"]["inductive_above"]))          # a resistor at the switching frequency
        self.assertGreater(v(edge["equivalent_frequency"]), 10 * v(sp["star_lead"]["inductive_above"]))
        for key in ("impedance_at_switching_frequency", "impedance_at_edge_frequency"):
            self.assertGreater(v(sp["star_lead"][key]), 10 * v(sp["plane_path"][key]))   # "far lower at both"

    def test_the_shield(self):
        shield = self.r["shield"]
        # "returns most of the current": solved in time, the shield passes about an eighth, not a few thousandths.
        self.assertTrue(0.05 < v(shield["shield_to_dc_link"]["earth_current_over_unshielded"]) < 0.25)
        self.assertAlmostEqual(v(shield["shield_to_dc_link"]["earth_current_peak_with_five_times_finer_steps"])
                               / v(shield["shield_to_dc_link"]["earth_current_peak"]), 1.0, delta=0.01)
        self.assertAlmostEqual(v(shield["resonance_of_lead_and_layers"]),
                               1.0 / (2 * math.pi * math.sqrt(10e-9 * 2 * v(shield["layer_capacitance"]))), places=0)
        self.assertEqual(v(shield["shield_to_heat_sink"]["earth_current_peak"]), v(shield["no_shield"]["earth_current_peak"]))
        self.assertGreater(v(shield["case_to_sink_thermal_resistance_two_layers"]), v(shield["case_to_sink_thermal_resistance_one_layer"]))

    def test_the_answers(self):
        text, zh = self.text(), self.text(language="zh-CN")
        c = lab.plate_capacitance(150e-6, 0.3e-3, 5.0)
        slope = 2 * math.pi * 20e6 * 0.3
        induced = [v(row["induced_voltage"]) for row in self.r["magnetic"]["against_spacing"]]
        self.assertEqual(induced, sorted(induced))   # answer 5: the induced voltage falls with the area of the loop
        last = self.r["local_return"]["steps"][-1]
        self.assertEqual(v(last["return_capacitance"]), 47e-9)
        for string in (f(c * 1e12, 1, "pF"), f(c * 30e9, 2, "A"), f(v(last["peak_earth_current"]), 2, "A"),
                       f(v(self.r["capacitances"]["into_chassis"]["charge_per_edge"]) * 1e9, 1, "nC"),
                       f(slope / 1e6, 1, f"A/{MU}s"), f(5e-9 * slope, 2, "V")):
            self.assertIn(string, text.split("<details>")[1])
            self.assertIn(string, zh.split("<details>")[1])

    # ---- the figures
    def test_the_figures_show_the_numbers_of_the_lab(self):
        r, outputs = self.r, self.outputs()
        caps, sp, shield = r["capacitances"], r["star_and_plane"], r["shield"]
        expected = {
            "e3-pulses": [f(v(caps[key]["peak_current"]), 2, "A") for key in ("load_cable_to_screen", "tab_to_heat_sink", "isolation_barrier")]
                         + [f(v(r["edge"]["steepest_dv_dt"]) / 1e9, 1, "V/ns")],
            "e3-shared": [f(v(r["shared_conductor"]["at_shared_length"]["error_voltage"]), 2, "V"),
                          f(v(r["shared_conductor"]["shunt_signal"]) * 1e3, 1, "mV"),
                          f(v(r["shared_conductor"]["length_at_which_error_equals_signal"]) * 1e3, 1, "mm")],
            "e3-star-plane": [f(v(sp["star_lead"]["impedance_at_edge_frequency"]), 1, "\u03a9"), f(v(sp["plane_path"]["impedance_at_edge_frequency"]), 2, "\u03a9"),
                              f(v(sp["star_lead"]["inductive_above"]) / 1e3, 0, "kHz")],
            "e3-shield": [f(v(shield["no_shield"]["earth_current_peak"]), 2, "A"), f(v(shield["shield_to_dc_link"]["earth_current_peak"]), 2, "A"),
                          f(v(shield["resonance_of_lead_and_layers"]) / 1e6, 0, "MHz")],
        }
        for name, strings in expected.items():
            for tail in (".svg", ".narrow.svg", ".zh-CN.svg", ".zh-CN.narrow.svg"):
                content = outputs[f"{figures.OUT}/{name}{tail}"]
                for string in strings:
                    self.assertIn(string, content, f"{name}{tail} does not show {string}")
        # A practice lesson: every figure says that it is a calculation or a model.
        for name in figures.FIGURES:
            content = outputs[f"{figures.OUT}/{name}.svg"]
            self.assertTrue(any(word in content for word in ("calculat", "circuit model")), name)

    def test_every_step_of_the_interactive_figure_is_what_the_lab_computes(self):
        data = self.manifest("e3-return")
        steps = self.r["local_return"]["steps"]
        self.assertEqual(len(data["steps"]), len(steps))
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["default"], list(lab.C_RETURN_STEPS).index(lab.C_RETURN))
        without = f(v(self.r["local_return"]["without_capacitor"]["peak_earth_current"]), 2, "A")
        edge = lab.edge_of("off")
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
                # The description inside a frame is that of its own step.
                self.assertIn(f"With {name} from" if ".zh-CN" not in file else f"接 {name} 时", (course.ROOT / figures.OUT / file).read_text(encoding="utf-8").split("</desc>")[0])
        peaks = [v(row["peak_earth_current"]) for row in steps]
        self.assertEqual(peaks, sorted(peaks, reverse=True))


if __name__ == "__main__":
    unittest.main()
