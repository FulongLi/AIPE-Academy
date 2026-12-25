"""The lesson "Current and voltage sensing": its numbers are those of its lab, the statements it makes about them
hold, its interactive figure shows the lab's value at every step, and its inverter is the one of the other labs."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

import lesson_checks  # noqa: E402  (puts the labs and the figure modules on the path)
from lesson_checks import f  # noqa: E402

import gate_drive_high_side as high_side  # noqa: E402
import inverter_core as core  # noqa: E402
import inverter_dq_current_loop as loop_lab  # noqa: E402
import p3_sensing as figures  # noqa: E402
import practice_sensing as lab  # noqa: E402
import switching_cell as cell_lab  # noqa: E402


def v(quantity: dict) -> float:
    return quantity["value"]


def shunt_strings(row: dict) -> list[str]:
    return [f(1e3 * v(row["signal_at_peak_current"]), 1, "mV"), f(v(row["loss_at_rated_current"]), 2, "W"), f(v(row["corner_frequency"]) / 1e3, 1, "kHz")]


class SensingLesson(lesson_checks.LessonChecks, unittest.TestCase):
    SLUG = "current-and-voltage-sensing"
    FOLDER = "curriculum/power-electronics/practical-design"
    MODULE = "pe.practical"
    FIGURES = figures
    INTERACTIVE = ("p3-shunt",)
    # Assumed parts and givens of the design: rejection 80 dB; 100 turns, 10 Ohm, 20 mH; offset 0.5 % of 50 A;
    # a core of 20 mm2 and 0.3 T, pulses at a duty cycle of 0.5; 1000 V into 3.3 V, 200 V per resistor, 100 nA, 10 nF; 12 bits; the 360 degrees of a full turn.
    GIVEN = ["80", "100", "10", "20", "0.3", "0.5", "50", "1000", "3.3", "200", "12", "360"]

    def quoted(self) -> list[str]:
        r = lab.analyse()
        s, sh, ct, h, d, adc = r["signals"], r["shunt"], r["current_transformer"], r["hall"], r["divider"], r["adc"]
        shunt, _, hall, divider = r["comparison"]
        return [
            *shunt_strings(sh),
            f(v(s["phase_current_rms"]), 1, "A"), f(v(sh["edge"]["largest_step_without_filter"]), 1, "A"),
            f(v(s["dc_link_voltage"]), 0, "V"), f(v(s["switch_node_steepest_dv_dt"]) / 1e9, 1, "V/ns"),
            f(1e3 * v(sh["common_mode"]["difference_amplifier_error_at_input"]), 0, "mV"),
            f(v(ct["gain"]), 1, "V/A"), f(v(ct["high_pass_corner"]), 1, "Hz"), f(v(s["output_frequency"]), 0, "Hz"),
            f(100.0 * v(ct["at_the_fundamental"]["share_of_the_current_reported"]), 1, "%"),
            f(v(s["phase_current_fundamental_peak"]), 1, "A"), f(1e3 * v(ct["saturation"]["time_to_saturation"]), 2, "ms"),
            f(1e3 * v(ct["at_the_fundamental"]["time_to_saturation_from_a_zero_crossing"]), 2, "ms"),
            f(v(ct["pulse_train"]["burden_alone"]["reset_voltage_at_most"]), 1, "V"),
            f(1e3 * v(ct["pulse_train"]["burden_alone"]["time_to_saturation"]), 2, "ms"),
            f(v(ct["pulse_train"]["reset_voltage_needed"]), 1, "V"),
            f(v(h["offset_as_current"]), 2, "A"), f(v(h["loop_crossover"]), 0, "Hz"), f(v(h["phase_margin_of_the_loop"]), 1) + "°",
            f(v(h["bandwidth"]) / 1e3, 0, "kHz"), f(v(h["phase_lost_at_crossover"]), 2) + "°",
            f(v(d["power"]), 2, "W"), f(v(d["loading_error_at_the_link"]), 1, "V"), f(v(d["error_worst_case_at_the_link"]), 1, "V"),
            f(v(d["error_root_sum_square_at_the_link"]), 1, "V"), f(v(d["filter_corner"]) / 1e3, 1, "kHz"),
            f(100.0 * v(shunt["error_at_operating_point"]), 1, "%"), f(100.0 * v(hall["error_at_operating_point"]), 1, "%"),
            f(1e3 * v(adc["current_per_count"]), 1, "mA"), f(v(adc["voltage_per_count"]), 2, "V"),
        ]

    def test_statements_about_the_numbers_hold(self):
        r = lab.analyse()
        s, sh, ct, h, d, adc = r["signals"], r["shunt"], r["current_transformer"], r["hall"], r["divider"], r["adc"]
        # The shunt of the lesson: 1 mOhm with 5 nH; its loss is that of the rated current; the corner lies above the
        # switching frequency; the common-mode error of a plain difference amplifier exceeds the signal.
        self.assertEqual((v(sh["resistance"]), v(sh["inductance_assumed"]), v(sh["time_constant_L_over_R"])), (1e-3, 5e-9, 5e-6))
        self.assertGreater(v(sh["corner_frequency"]), v(s["switching_frequency"]))
        self.assertGreater(v(sh["common_mode"]["difference_amplifier_error_at_input"]), v(sh["signal_at_peak_current"]))
        self.assertEqual(v(sh["common_mode"]["difference_amplifier_rejection"]), 80.0)
        # "cancels the bracket": behind the matched filter the reading is the current; the steps are gone.
        self.assertLess(v(sh["edge"]["largest_error_with_matched_filter"]), 1e-9)
        self.assertGreater(v(sh["edge"]["largest_step_without_filter"]), 1.0)
        # The current transformer: 100 turns and 10 Ohm "at the loss of the shunt above"; the corner above 50 Hz; a
        # step of the peak of the fundamental saturates it, and so does the fundamental itself.
        self.assertEqual((v(ct["turns"]), v(ct["burden"]), v(ct["magnetising_inductance_assumed"])), (100.0, 10.0, 20e-3))
        self.assertAlmostEqual(v(ct["loss_at_rated_current"]), v(sh["loss_at_rated_current"]), places=12)
        self.assertGreater(v(ct["high_pass_corner"]), v(s["output_frequency"]))
        self.assertTrue(ct["at_the_fundamental"]["saturates"])
        self.assertEqual(v(ct["saturation"]["step_of_primary_current"]), v(s["phase_current_fundamental_peak"]))
        # "Even unsaturated ... 53.2 %", and the 50 Hz current saturates the core within its first quarter period.
        self.assertLess(v(ct["at_the_fundamental"]["time_to_saturation_from_a_zero_crossing"]), 0.25 / v(s["output_frequency"]))
        # Pulses: the burden alone offers far less than the reset needs and the core saturates; a diode and a clamp
        # above the needed voltage reset it in every period. 22.7 A pulses at a duty cycle of 0.5.
        train = ct["pulse_train"]
        self.assertEqual((v(train["amplitude"]), v(train["duty"])), (v(s["phase_current_fundamental_peak"]), 0.5))
        self.assertLess(5.0 * v(train["burden_alone"]["reset_voltage_at_most"]), v(train["reset_voltage_needed"]))
        self.assertTrue(train["burden_alone"]["saturates"])
        self.assertGreater(v(train["with_diode_and_clamp"]["clamp_voltage_assumed"]), v(train["reset_voltage_needed"]))
        self.assertFalse(train["with_diode_and_clamp"]["saturates"])
        # The Hall sensor: 0.5 % of 50 A; the direct current in the output is the offset; the sensor costs far less
        # phase than the sampling delay.
        self.assertEqual((v(h["offset_as_share_of_full_scale"]), v(h["full_scale_current"]), v(h["bandwidth"])), (0.005, 50.0, 50e3))
        self.assertEqual(v(h["dc_current_in_the_output"]), v(h["offset_as_current"]))
        self.assertLess(40.0 * v(h["phase_lost_at_crossover"]), v(h["phase_the_sampling_delay_costs"]))
        self.assertAlmostEqual(v(h["phase_lost_delay_estimate"]), v(h["phase_lost_at_crossover"]), delta=0.001)   # the approximation of the equation
        # The divider: 1000 V into 3.3 V, 2 MOhm of five resistors below 200 V each, 100 nA, 1 %, 10 nF.
        self.assertEqual((v(d["full_scale_voltage"]), v(d["converter_range"]), v(d["upper_string"]), d["resistors_in_the_upper_string"]), (1000.0, 3.3, 2e6, 5))
        self.assertLessEqual(v(d["voltage_per_upper_resistor_at_full_scale"]), 200.0)
        self.assertEqual((v(d["leakage_current_assumed"]), v(d["tolerance"]), lab.FILTER_CAPACITANCE), (100e-9, 0.01, 10e-9))
        self.assertLess(v(d["error_root_sum_square_at_the_link"]), v(d["error_worst_case_at_the_link"]))
        self.assertEqual(d["root_sum_square_takes_as_independent"], 6)                      # "six independent resistors"
        self.assertGreater(v(d["error_worst_case_exact_at_the_link"]), v(d["error_worst_case_at_the_link"]))   # "to first order"
        self.assertLess(v(d["error_worst_case_exact_at_the_link"]) / v(d["error_worst_case_at_the_link"]), 1.02)
        self.assertLess(v(d["filter_corner"]), v(s["switching_frequency"]))
        # Choosing: shunt and Hall sensor pass direct current and the transformer does not; 12 bits; a sample where
        # the carrier turns reads the average of the ripple.
        self.assertEqual([row["passes_dc"] for row in r["comparison"]], [True, False, True, True])
        self.assertEqual(r["comparison"][1]["loss"], ct["at_the_fundamental"]["burden_loss_at_what_it_reports"])
        # "505 Hz in the sampled loop": the target of the loop lesson is the twentieth of the switching frequency.
        self.assertEqual(v(h["loop_crossover_target"]), v(s["switching_frequency"]) / 20.0)
        self.assertLess(abs(v(h["loop_crossover"]) / v(h["loop_crossover_target"]) - 1.0), 0.01)
        self.assertEqual(adc["bits"], 12)
        self.assertLess(100.0 * v(adc["sample_where_the_carrier_turns_differs_from_the_fundamental_by"]), v(s["phase_current_ripple_peak"]))
        self.assertGreater(v(adc["sample_a_quarter_period_later_differs_by"]), 0.9 * v(s["phase_current_ripple_peak"]))

    def test_the_answers_of_the_self_check(self):
        self.assertEqual(f(2e-3 * 14.1 * 1e3, 1), "28.2")
        self.assertAlmostEqual(10.0 ** 2 * 2e-3, 0.2)
        self.assertAlmostEqual(4e-9 / 2e-3, 2e-6)
        self.assertEqual(f(2e-3 / (2.0 * math.pi * 4e-9) / 1e3, 1), "79.6")
        cell = cell_lab.analyse(simulate=False)["buck"]
        self.assertEqual((v(cell["inductor_current"]), v(cell["inductor_ripple"])), (2.5, 0.4))
        self.assertEqual(f(lab.phase_lost(2e3, 20e3), 1), "5.7")
        k = 10.0 / 1000.0
        self.assertEqual((f(100.0 * (1.0 - k) * 0.02, 2), f(400.0 * (1.0 - k) * 0.02, 1)), ("1.98", "7.9"))
        # The prediction of "Try it": half the shunt halves signal, loss and corner.
        rows = {v(row["resistance"]): row for row in lab.analyse()["shunt"]["sweep"]}
        for key in ("signal_at_peak_current", "loss_at_rated_current", "corner_frequency"):
            self.assertAlmostEqual(v(rows[0.5e-3][key]) * 2.0, v(rows[1e-3][key]))

    def test_every_frame_shows_the_lab_values_of_its_step(self):
        rows = lab.analyse()["shunt"]["sweep"]
        values = [f"{1e3 * v(row['resistance']):g} mΩ" for row in rows]
        self.assertEqual(values, ["0.2 mΩ", "0.5 mΩ", "1 mΩ", "2 mΩ", "5 mΩ", "10 mΩ"])
        self.frames_show("p3-shunt", values, [
            {"readouts": {"en": shunt_strings(row), "zh-CN": shunt_strings(row)}, "drawn": shunt_strings(row) + [value]}
            for row, value in zip(rows, values)])
        data = self.manifest("p3-shunt")
        self.assertEqual([step["number"] for step in data["steps"]], [1e3 * v(row["resistance"]) for row in rows])
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "1 mΩ")
        self.assertEqual([r["value"]["en"] for r in data["steps"][data["default"]]["readouts"]], ["23.8 mV", "0.26 W", "31.8 kHz"])
        for step, row in zip(data["steps"], rows):
            for language in ("en", "zh-CN"):
                for text in shunt_strings(row):
                    self.assertIn(text, step["alt"][language])

    def test_the_curves_of_the_figures_are_the_lab_s(self):
        # The window of figure 2 holds every reading of every step, and the trace is the lab's for the step.
        solution = lab.signals()["solution"]
        for resistance in lab.SHUNTS:
            trace = lab.shunt_trace(solution, resistance, 5e-9, 5e-9 / resistance)
            for key in ("true", "raw", "filtered"):
                self.assertTrue(all(figures.SHUNT_Y[0] < y < figures.SHUNT_Y[1] for _, y in trace[key]), (resistance, key))
            self.assertLess(trace["filter_residual"], 1e-9)
        # The texts of the comparison figure are the lab's rows.
        rows = figures.comparison_rows()
        self.assertEqual([row["dc"] for row in rows], [True, False, True, True])
        drawn = self.outputs()[f"{figures.OUT}/p3-comparison.svg"]
        for text in ("1.4\u00a0%", "53.2\u00a0%", "2.1\u00a0%", "2.0\u00a0%", "0.26 W", "0.07 W", "0.32 W", "75 mW", "200 kHz", "79.6 Hz", "3.2 MHz", "50 kHz", "2.4 kHz", "10.05 kHz"):
            self.assertIn(text, drawn)

    def test_one_design(self):
        s = lab.analyse()["signals"]
        op = core.OperatingPoint()
        self.assertEqual((v(s["dc_link_voltage"]), v(s["switching_frequency"]), v(s["phase_current_fundamental_peak"])), (op.v_dc, op.f_sw, op.current_peak))
        loop = loop_lab.analyse()
        self.assertEqual((v(s["current_loop_crossover"]), v(s["current_loop_phase_margin"])),
                         (v(loop["margins"]["gain_crossover"]), v(loop["margins"]["phase_margin"])))
        # The lesson on the dq frame prints the same margin, and the lesson on the high side the same slope.
        self.assertEqual(f(v(loop["margins"]["phase_margin"]), 1), "62.9")
        self.assertEqual(v(s["switch_node_steepest_dv_dt"]), v(high_side.analyse()["switch_node"]["steepest_dv_dt"]))
        cell = cell_lab.analyse(simulate=False)["buck"]
        self.assertEqual(v(s["buck_inductor_current"]), v(cell["inductor_current"]))


if __name__ == "__main__":
    unittest.main()
