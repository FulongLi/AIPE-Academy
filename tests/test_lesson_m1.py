"""The lesson "Averaging and the small-signal model of the buck converter": its numbers are those of its lab, the
statements it makes about them hold, its interactive figure shows the lab's value at every step, and its converter
is the one of the other labs."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))

import lesson_checks  # noqa: E402  (puts the labs and the figure modules on the path)
from lesson_checks import f  # noqa: E402

import control_averaging as lab  # noqa: E402
import control_core as core  # noqa: E402
import m1_averaging as figures  # noqa: E402
import switching_cell as cell_lab  # noqa: E402


def v(quantity: dict) -> float:
    return quantity["value"]


class AveragingLesson(lesson_checks.LessonChecks, unittest.TestCase):
    SLUG = "averaging-and-the-buck-small-signal-model"
    FOLDER = "curriculum/power-electronics/modelling-and-control"
    MODULE = "pe.modelling"
    FIGURES = figures
    INTERACTIVE = ("m1-bode",)
    # The running design and what the lesson chooses: 24 V to 12 V, duty cycle 0.5, 4.8 Ohm, 100 kHz; the assumed
    # series resistance; the perturbation of 10 % and the test amplitude.
    GIVEN = ["24", "12", "0.5", "4.8", "0.05", "100", "150", "10", "0.02"]

    def quoted(self) -> list[str]:
        r = lab.default()
        c, step, measured, echo, lin = r["corners"], r["duty_step"], r["measured"], r["echo"], r["linearisation"]["stated"]
        rows = {round(v(row["frequency"])): row for row in echo["rows"]}
        return [
            f(v(c["low_frequency_gain_db"]), 1, "dB"), f(v(c["resonance"]) / 1e3, 2, "kHz"), f(v(c["quality"]), 2),
            f(v(c["peak_above_low_frequency_gain"]), 1, "dB"), f(v(c["esr_zero"]) / 1e3, 1, "kHz"),
            f(v(step["output_after"]), 1, "V"), f(v(step["peak_switched"]), 2, "V"),
            f(1e3 * v(step["largest_difference_of_period_means"]), 1, "mV"),
            f(v(measured["largest_magnitude_difference"]), 3, "dB"), f(v(measured["largest_phase_difference"]), 3) + "°",
            f(v(step["duty_before"]), 2), f(v(step["duty_after"]), 2),
            f(v(lin["linear_change"]), 1, "V"), f(v(lin["dropped_product_term"]), 2, "V"),
            f(v(measured["largest_magnitude_difference_at"]) / 1e3, 0, "kHz"),
            f(v(r["averaging"]["inductor_ripple_left_out"]), 1, "A"), f(1e3 * v(step["output_ripple_before_the_step"]), 0, "mV"),
            f(v(rows[5000]["echo_below_answer_measured"]), 1, "dB"), f(v(rows[25000]["echo_below_answer_measured"]), 1, "dB"),
            f(v(echo["half_switching_frequency"]) / 1e3, 0, "kHz"),
        ]

    def test_statements_about_the_numbers_hold(self):
        r = lab.default()
        c, step, measured, echo = r["corners"], r["duty_step"], r["measured"], r["echo"]
        # The key picture: the averaged circuit follows the switched one; what is missing is the ripple.
        self.assertLess(v(step["largest_difference_of_period_means"]), 0.0025)
        self.assertAlmostEqual(v(step["peak_switched"]), v(step["peak_averaged"]), delta=0.001)
        self.assertEqual(f(v(step["peak_averaged"]), 2, "V"), f(v(step["peak_switched"]), 2, "V"))  # "in both circuits"
        self.assertEqual((v(step["output_before"]), round(v(step["output_after"]), 9)), (12.0, 13.2))
        self.assertAlmostEqual(v(step["step"]), 0.05)
        self.assertGreater(v(step["current_ripple_before_the_step"]), 100.0 * v(step["largest_difference_of_period_mean_currents"]))
        # The ringing is slow, the ripple fast: the resonance lies far below the switching frequency.
        self.assertLess(v(c["resonance"]), v(r["inputs"]["frequency"]) / 50.0)
        # Linearisation: 10 % on both keeps 2.4 V and drops 0.12 V; with a constant input nothing is dropped, so a step
        # four times as large gives four times the change with the same overshoot.
        stated = r["linearisation"]["stated"]
        self.assertAlmostEqual(v(stated["relative_perturbation"]), 0.10)
        self.assertAlmostEqual(v(stated["exact_change"]) - v(stated["linear_change"]), v(stated["dropped_product_term"]))
        large = lab.analyse(duty_step_size=0.2)["duty_step"]
        self.assertAlmostEqual(v(large["change"]) / v(step["change"]), 4.0)
        self.assertAlmostEqual(v(large["overshoot_switched"]), v(step["overshoot_switched"]), delta=0.001)
        # The transfer function: the low-frequency gain is the input voltage; a lighter load raises the peak and leaves
        # the low-frequency gain and the zero where they are; above the zero the phase recovers.
        self.assertEqual(v(c["low_frequency_gain"]), v(r["inputs"]["v_in"]))
        peaks = [v(row["peak_above_low_frequency_gain"]) for row in r["against_load"]]
        self.assertEqual(peaks, sorted(peaks))
        self.assertEqual({v(row["low_frequency_gain"]) for row in r["against_load"]}, {24.0})
        self.assertEqual(lab.analyse(load=48.0, simulate=False)["corners"]["esr_zero"], c["esr_zero"])
        phases = {round(v(row["frequency"])): v(row["phase"]) for row in r["model_rows"]}
        self.assertGreater(phases[50000], phases[10000])
        self.assertGreater(phases[10000], -180.0)
        # Validation: six points up to 25 kHz, on the curve.
        self.assertEqual(len(measured["rows"]), 6)
        self.assertEqual(max(v(row["frequency"]) for row in measured["rows"]), 25000.0)
        self.assertEqual(v(measured["test_amplitude"]), 0.02)
        self.assertTrue(measured["agree_within_a_hundredth_of_a_decibel_and_of_a_degree"])
        # What remains stands at 25 kHz and shrinks with the test sine; the other five points agree far better still.
        self.assertEqual(v(measured["largest_magnitude_difference_at"]), 25000.0)
        self.assertLess(v(measured["largest_magnitude_difference_at_half_the_amplitude"]), v(measured["largest_magnitude_difference"]) / 3.0)
        self.assertTrue(all(abs(v(row["magnitude_difference"])) < 0.0005 for row in measured["rows"][:-1]))
        # What the average leaves out: the echo is far below the answer at 5 kHz, much nearer at 25 kHz, and the two
        # curves meet at half the switching frequency, 50 kHz; the estimate of the figure is what the simulation shows.
        rows = {round(v(row["frequency"])): row for row in echo["rows"]}
        self.assertGreater(v(rows[5000]["echo_below_answer_measured"]), 40.0)
        self.assertLess(v(rows[25000]["echo_below_answer_measured"]), 15.0)
        self.assertLess(v(echo["largest_difference_from_estimate"]), 0.1)
        self.assertEqual(v(echo["half_switching_frequency"]), 50e3)
        plant = core.Plant()
        self.assertTrue(all(abs(core.db(abs(plant.control_to_output(2j * math.pi * x))) + 36.0) < 6.0 for x in (50e3, 75e3, 99e3)))  # "nearly flat near -36 dB"

    def test_the_answers_of_the_self_check(self):
        self.assertEqual(f(core.db(48.0), 1), "33.6")
        self.assertAlmostEqual(1.0 / math.sqrt(100e-6 * 100e-6), 10000.0)
        self.assertEqual(f(10000.0 / (2.0 * math.pi) / 1e3, 2), "1.59")
        self.assertAlmostEqual(10.0 / math.sqrt(100e-6 / 100e-6), 10.0)
        plant = core.Plant(v_in=48.0, inductance=100e-6, capacitance=100e-6, load=10.0, esr=0.0)
        self.assertAlmostEqual(plant.quality, 10.0)
        self.assertEqual(f(plant.resonance / 1e3, 2), "1.59")
        d, vin, share = 0.4, 20.0, 0.05
        self.assertEqual([round(x, 9) for x in (share * d, share * vin, vin * share * d, d * share * vin, share * d * share * vin)],
                         [0.02, 1.0, 0.4, 0.4, 0.02])

    def test_every_frame_shows_the_lab_values_of_its_step(self):
        data = self.manifest("m1-bode")
        rows = lab.default()["against_load"]
        self.assertEqual([step["number"] for step in data["steps"]], [v(row["load"]) for row in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], core.LOAD)
        for step, row in zip(data["steps"], rows):
            expected = [f(v(row["quality"]), 2), f(v(row["peak_above_low_frequency_gain"]), 1, "dB"), f(v(row["resonance"]) / 1e3, 2, "kHz")]
            for language in ("en", "zh-CN"):
                self.assertEqual([readout["value"][language] for readout in step["readouts"]], expected)
                self.assertEqual(step["value"][language], f"{v(row['load']):g} Ω")
                for text in expected + [f"{v(row['load_current']):g} A"]:
                    self.assertIn(text, step["alt"][language])
            for file, content in self.frame_texts("m1-bode", step).items():
                for text in expected + [f"{v(row['load']):g} Ω", "27.6 dB"]:
                    self.assertIn(text, content, file)
        default = data["steps"][data["default"]]
        self.assertEqual([r["value"]["en"] for r in default["readouts"]], ["3.40", "10.7 dB", "1.29 kHz"])

    def test_one_design(self):
        r = lab.default()
        cell = cell_lab.analyse(simulate=False)
        self.assertEqual(v(r["operating_point"]["output_voltage"]), v(cell["buck"]["output_voltage"]))
        self.assertEqual(v(r["operating_point"]["load_current"]), v(cell["buck"]["inductor_current"]))
        self.assertAlmostEqual(v(r["averaging"]["inductor_ripple_left_out"]), v(cell["buck"]["inductor_ripple"]))
        plant = core.Plant()
        self.assertEqual((v(r["corners"]["resonance"]), v(r["corners"]["quality"]), v(r["corners"]["esr_zero"])),
                         (plant.resonance, plant.quality, plant.esr_zero))


if __name__ == "__main__":
    unittest.main()
