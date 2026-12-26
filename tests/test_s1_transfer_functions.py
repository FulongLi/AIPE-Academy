"""The lesson "Transfer functions and Bode plots": the common checks of a picture-first lesson, and its own: the
statements it makes about its numbers, its self-check answers, its links, and the numbers of every frame."""
import math
import unittest

from lesson_checks import LessonChecks, catalogue, f, v

import s1_transfer_functions as figures
import transfer_functions as tf_lab

MU, OMEGA, DEG = "\u03bc", "\u03a9", "\u00b0"


class TransferFunctionsAndBodePlots(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "transfer-functions-and-bode-plots", "curriculum/foundations/signals", "f.signals"
    FIGURES = figures
    GIVEN: list[str] = []
    INTERACTIVE = ("s1-corner", "s1-damping")

    def quoted(self) -> list[str]:
        d = tf_lab.analyse()
        one, two, sw, inputs = d["one_pole"], d["two_poles"], d["switching"], d["inputs"]
        table = {row["ratio"]: row for row in d["decibels"]}
        return [
            f(v(inputs["resistance"]), 1, OMEGA), f(1e6 * v(inputs["capacitance"]), 0, MU + "F"), f(1e6 * v(inputs["inductance"]), 0, MU + "H"),
            f(v(one["corner_frequency"]), 0, "Hz"), f(v(one["at_the_corner"]["gain"]), 2, "V"), f(-v(one["at_the_corner"]["phase"]), 0) + DEG,
            f(v(one["at_the_corner"]["phase"]), 0) + DEG,
            f(v(table["10"]["value"]), 0), f(v(table["10"]["decibels"]), 0, "dB"), f(v(table["100"]["value"]), 0), f(v(table["100"]["decibels"]), 0, "dB"),
            f(v(table["2"]["decibels"]), 1, "dB"), f(v(table["1/sqrt(2)"]["decibels"]), 1, "dB"),
            f(-v(one["slope_far_above_the_corner"]), 0, "dB"), f(v(one["largest_error_of_the_asymptotes"]["magnitude"]), 1, "dB"),
            f(v(one["largest_error_of_the_asymptotes"]["phase"]), 1) + DEG,
            f(v(two["at_the_resonant_frequency"]["phase"]), 0) + DEG, f(-v(two["slope_far_above_the_resonance"]), 0, "dB"),
            f(v(two["phase_far_above_the_resonance"]), 0) + DEG, f(-v(d["zero"]["phase_far_above_the_zero"]), 0) + DEG,
            f(v(inputs["input_voltage"]), 0, "V"), f(v(inputs["switching_frequency"]) / 1e3, 0, "kHz"), f(v(inputs["duty"]), 1),
            f(v(two["resonant_frequency"]) / 1e3, 2, "kHz"), f(v(two["quality_factor"]), 2), f(v(two["at_the_resonant_frequency"]["gain_db"]), 1, "dB"),
            f(v(sw["fundamental_peak"]), 2, "V"), f(v(sw["without_series_resistance"]["gain_db"]), 1, "dB"),
            f(1e3 * v(sw["without_series_resistance"]["residual_peak"]), 2, "mV"), f(1e3 * v(inputs["esr"]), 0, "m" + OMEGA),
            f(v(d["zero"]["frequency"]) / 1e3, 1, "kHz"), f(v(sw["with_series_resistance"]["gain_db"]), 1, "dB"),
            f(1e3 * v(sw["with_series_resistance"]["residual_peak"]), 2, "mV"),
        ]

    def test_statements_about_the_numbers_hold(self):
        d = tf_lab.analyse()
        one, two, sw = d["one_pole"], d["two_poles"], d["switching"]
        # 45 degrees are an eighth of a period; the curve is nowhere farther from its asymptotes than at the corner.
        self.assertAlmostEqual(v(one["delay_at_the_corner"]) * 8.0, v(one["period_at_the_corner"]))
        self.assertAlmostEqual(v(one["largest_error_of_the_asymptotes"]["magnitude"]), -v(one["at_the_corner"]["gain_db"]))
        # At the resonant frequency the gain is the quality factor; a lighter load gives a higher peak.
        self.assertAlmostEqual(v(two["at_the_resonant_frequency"]["gain"]), v(two["quality_factor"]))
        self.assertGreater(v(tf_lab.analyse(r=9.6)["two_poles"]["peak"]["gain_db"]), v(two["peak"]["gain_db"]))
        # The peak lies slightly below f0 and slightly above Q; below Q = 1/sqrt(2) there is none.
        self.assertTrue(0.98 * v(two["resonant_frequency"]) < v(two["peak"]["frequency"]) < v(two["resonant_frequency"]))
        self.assertTrue(v(two["quality_factor"]) < v(two["peak"]["gain"]) < 1.01 * v(two["quality_factor"]))
        for row in d["against_load"]:
            self.assertEqual(v(row["peak_frequency"]) > 0.0, v(row["quality_factor"]) > math.sqrt(0.5))
            self.assertAlmostEqual(v(row["gain_at_the_resonant_frequency_db"]), 20.0 * math.log10(v(row["quality_factor"])))
        # The zero lifts the gain at the switching frequency; decibels and degrees of the factors add.
        self.assertGreater(v(sw["with_series_resistance"]["gain_db"]), v(sw["without_series_resistance"]["gain_db"]))
        at = d["zero"]["at_the_switching_frequency"]
        self.assertAlmostEqual(v(at["zero_factor_db"]) + v(at["pole_factor_db"]), v(at["product_db"]))
        self.assertAlmostEqual(v(sw["without_series_resistance"]["residual_peak"]),
                               v(sw["fundamental_peak"]) * 10.0 ** (v(sw["without_series_resistance"]["gain_db"]) / 20.0))
        # The lab steps the same circuits in time and finds the same amplitudes and phases.
        for name, row in d["time_domain"].items():
            if name != "method":
                self.assertAlmostEqual(v(row["amplitude_ratio_stepped"]) / v(row["amplitude_ratio_formula"]), 1.0, places=5)
                self.assertAlmostEqual(v(row["phase_stepped"]), v(row["phase_formula"]), places=4)

    def test_self_check_answers(self):
        corner = 1.0 / (2.0 * math.pi * 1e3 * 10e-9)
        f0 = 1.0 / (2.0 * math.pi * math.sqrt(10e-6 * 47e-6))
        answers = [f(20.0 * math.log10(0.05), 1, "dB"), f(corner / 1e3, 1, "kHz"), f(10 * corner / 1e3, 0, "kHz"),
                   f(-math.degrees(math.atan(10.0)), 1) + DEG, f(f0 / 1e3, 2, "kHz"), f(1.0 * math.sqrt(47e-6 / 10e-6), 2),
                   f(-40.0 * math.log10(500e3 / f0), 1, "dB")]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"{language}: the answers do not hold {string!r}")

    def test_the_corner_moves_with_the_resistance_as_the_lab_computes(self):
        rows = []
        for row in tf_lab.analyse()["against_resistance"]:
            wanted = [f(1e3 * v(row["time_constant"]), 2, "ms"), f(v(row["corner_frequency"]), 0, "Hz")]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("s1-corner", [f(r, 1, OMEGA) for r in tf_lab.RESISTANCES], rows)
        data = self.manifest("s1-corner")
        self.assertEqual((data["parameter"]["kind"], data["steps"][data["default"]]["number"]), ("range", 4.8))

    def test_the_gain_at_resonance_moves_with_the_load_as_the_lab_computes(self):
        rows = []
        for row in tf_lab.analyse()["against_load"]:
            wanted = [f(v(row["quality_factor"]), 2), f(v(row["gain_at_the_resonant_frequency_db"]), 1, "dB")]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("s1-damping", [f(r, 1, OMEGA) for r in tf_lab.LOADS], rows)
        data = self.manifest("s1-damping")
        self.assertEqual((data["parameter"]["kind"], data["steps"][data["default"]]["number"]), ("range", 4.8))
        # The read-out is the gain at the resonant frequency, and the step without a peak says so.
        self.assertEqual(data["steps"][0]["readouts"][1]["label"]["en"], "Gain at resonance")
        self.assertIn("no peak", data["steps"][0]["alt"]["en"])

    def test_the_lesson_follows_its_neighbours(self):
        lessons = {row["slug"]: row for row in catalogue.build()[catalogue.LESSONS_OUT]["lessons"]}
        row = lessons[self.SLUG]
        self.assertEqual((row["track"], row["level"]), ("signals-and-control", "undergraduate"))
        self.assertEqual(row["prerequisites"], ["phasors-impedance-and-ac-power", "rlc-circuits-and-resonance"])
        self.assertEqual(row["next"], ["feedback-loop-gain-and-stability-margins"])
        self.assertEqual(row["academic_references"], ["mit-6-003-2011"])
        self.assertIn("(../circuits/rlc-circuits-and-resonance.md)", self.text())
        # The two lessons that build on this one are linked, each edition to its own language; an assumed value is called assumed.
        for language, tail in (("en", ".md"), ("zh-CN", ".zh-CN.md")):
            for name in ("averaging-and-the-buck-small-signal-model", "voltage-mode-control-and-compensator-design"):
                self.assertIn(f"](../../power-electronics/modelling-and-control/{name}{tail})", self.text(language=language))
        self.assertIn("assumed, describes no product", self.text())
        self.assertIn("假设值，不对应任何产品", self.text(language="zh-CN"))


if __name__ == "__main__":
    unittest.main()
