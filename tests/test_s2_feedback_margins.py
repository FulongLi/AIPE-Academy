"""The lesson "Feedback, loop gain and stability margins": the common checks of a picture-first lesson, and its own:
the statements it makes about its numbers, its self-check answers, its links, and the numbers of every frame."""
import math
import unittest

from lesson_checks import LessonChecks, catalogue, f, v

import feedback_margins as loop_lab
import s2_feedback_margins as figures

MU, DEG = "\u03bc", "\u00b0"


class FeedbackLoopGainAndStabilityMargins(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "feedback-loop-gain-and-stability-margins", "curriculum/foundations/signals", "f.signals"
    FIGURES = figures
    # What the lesson states and does not compute: the frequency of the mains, the definition of the margins (180
    # degrees) and the round figures of a usual design aim (45 to 60 degrees).
    GIVEN = ["50", "180", "45", "60"]
    INTERACTIVE = ("s2-step",)

    def quoted(self) -> list[str]:
        d = loop_lab.analyse()
        loop, amplifier, inputs = d["loop"], d["feedback"]["amplifier"], d["inputs"]
        rows = {round(v(row["integrator_gain"])): row for row in d["against_gain"]}
        return [
            *[f(v(rows[gain]["phase_margin"]), 0) + DEG for gain in (10000, 20000, 60000)],
            f(v(inputs["integrator_gain"]) / 1e3, 0, "krad/s"), f(v(inputs["pole"]) / 1e3, 0, "krad/s"), f(1e6 * v(inputs["delay"]), 0, MU + "s"),
            f(v(inputs["amplifier_gain"]), 0), f(v(amplifier["wanted_gain"]), 0), f(v(inputs["feedback_fraction"]), 1),
            f(v(amplifier["loop_gain"]), 0), f(v(amplifier["closed_loop_gain"]), 3),
            f(v(amplifier["closed_loop_gain_with_half_the_amplifier_gain"]), 3),
            f(v(loop["sine_of_50_hz"]["loop_gain"]), 0), f(100 * v(loop["sine_of_50_hz"]["error"]), 1, "%"),
            f(v(loop["frequency_of_minus_180_degrees"]) / 1e3, 1, "kHz"),
            f(v(loop["crossover_angular_frequency"]) / 1e3, 1, "krad/s"), f(v(loop["crossover_frequency"]) / 1e3, 2, "kHz"),
            *[f(v(loop["phase_parts"][part]), digits) + DEG for part, digits in (("integrator", 0), ("pole", 1), ("delay", 1))],
            f(v(loop["phase_margin"]), 1) + DEG, f(v(loop["gain_at_minus_180_degrees_db"]), 1, "dB"), f(v(loop["gain_margin"]), 1, "dB"),
            f(100 * v(d["step"]["overshoot"]), 1, "%"), f(1e6 * v(d["double_delay"]["delay"]), 0, MU + "s"),
            f(v(d["double_delay"]["phase_margin"]), 1) + DEG,
        ]

    def test_statements_about_the_numbers_hold(self):
        d = loop_lab.analyse()
        loop = d["loop"]
        # The three parts of the phase make the margin; twice the delay leaves the crossover where it is.
        self.assertAlmostEqual(180.0 + sum(v(part) for part in loop["phase_parts"].values()), v(loop["phase_margin"]))
        self.assertAlmostEqual(v(d["double_delay"]["crossover_frequency"]), v(loop["crossover_frequency"]))
        self.assertAlmostEqual(v(d["double_delay"]["delay"]), 2.0 * v(d["inputs"]["delay"]))
        # The crossover is a little below the integrator gain, because the pole lies far above.
        self.assertTrue(0.95 * v(d["inputs"]["integrator_gain"]) < v(loop["crossover_angular_frequency"]) < v(d["inputs"]["integrator_gain"]))
        # The design is a sensible one: the margins the lesson calls the usual aim, and a few percent of overshoot.
        self.assertTrue(60.0 <= v(loop["phase_margin"]) <= 65.0)
        self.assertGreater(v(loop["gain_margin"]), 10.0)
        self.assertLess(v(d["step"]["overshoot"]), 0.05)
        # Below about 45 degrees the response rings: every step of the figure there overshoots by more than a quarter.
        for row in d["against_gain"]:
            if v(row["phase_margin"]) < 45.0:
                self.assertGreater(v(row["overshoot"]), 0.25)
        # At the gain the gain margin predicts, the stepped loop oscillates without growing or dying.
        self.assertAlmostEqual(v(d["checks"]["at_the_gain_margin"]["ratio_of_late_peaks"]), 1.0, delta=0.02)
        # The amplifier: the closed-loop gain is A/(1 + T) = (1/beta) T/(1 + T); half the gain moves it in the fourth digit.
        amplifier, inputs = d["feedback"]["amplifier"], d["inputs"]
        t = v(amplifier["loop_gain"])
        self.assertAlmostEqual(t, v(inputs["amplifier_gain"]) * v(inputs["feedback_fraction"]))
        self.assertAlmostEqual(v(amplifier["closed_loop_gain"]), v(inputs["amplifier_gain"]) / (1.0 + t))
        self.assertAlmostEqual(v(amplifier["closed_loop_gain"]), t / (1.0 + t) / v(inputs["feedback_fraction"]))
        self.assertLess(v(amplifier["closed_loop_gain"]) - v(amplifier["closed_loop_gain_with_half_the_amplifier_gain"]), 0.0011)
        # At 50 Hz the error is about one over the loop gain.
        sine = loop["sine_of_50_hz"]
        self.assertAlmostEqual(v(sine["error"]) * v(sine["loop_gain"]), 1.0, delta=0.01)

    def test_self_check_answers(self):
        answers = [f(100.0 / (1.0 + 200.0), 2, "%"), f(50000 * 0.01, 0), f(50000.0 / (1.0 + 50000 * 0.01), 2), f(180 - 135, 0) + DEG,
                   f(20.0 * math.log10(1.0 / 0.2), 1, "dB"), f(1.0 / 0.2, 0), f(360.0 * 2e3 * 50e-6, 0) + DEG]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"{language}: the answers do not hold {string!r}")

    def test_the_step_response_moves_with_the_gain_as_the_lab_computes(self):
        rows, margins = [], []
        lab_rows = loop_lab.analyse()["against_gain"]
        for row in lab_rows:
            wanted = [f(v(row["crossover_frequency"]) / 1e3, 2, "kHz"), f(v(row["phase_margin"]), 1) + DEG, f(100 * v(row["overshoot"]), 1, "%")]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
            margins.append(v(row["phase_margin"]))
        self.frames_show("s2-step", [f(gain / 1e3, 0, "krad/s") for gain in loop_lab.GAINS], rows)
        data = self.manifest("s2-step")
        self.assertEqual((data["parameter"]["kind"], data["steps"][data["default"]]["number"]), ("range", 20e3))
        # From a large phase margin to a small one.
        self.assertEqual(margins, sorted(margins, reverse=True))
        self.assertGreater(margins[0], 70.0)
        self.assertLess(margins[-1], 20.0)
        # A step without overshoot says so in words; units in the Chinese texts are symbols.
        for step, row in zip(data["steps"], lab_rows):
            self.assertEqual("no overshoot" in step["alt"]["en"], v(row["overshoot"]) < 0.0005)
            self.assertEqual("没有超调" in step["alt"]["zh-CN"], v(row["overshoot"]) < 0.0005)
            self.assertIn("krad/s", step["alt"]["zh-CN"])

    def test_the_lesson_follows_its_neighbours(self):
        row = {r["slug"]: r for r in catalogue.build()[catalogue.LESSONS_OUT]["lessons"]}[self.SLUG]
        self.assertEqual((row["track"], row["level"]), ("signals-and-control", "undergraduate"))
        self.assertEqual(row["prerequisites"], ["transfer-functions-and-bode-plots"])
        self.assertEqual(row["academic_references"], ["mit-6-302-2007"])
        # The three lessons that build on this one are linked, each edition to its own language; assumed values are called assumed.
        for language, tail in (("en", ".md"), ("zh-CN", ".zh-CN.md")):
            for name in ("averaging-and-the-buck-small-signal-model", "voltage-mode-control-and-compensator-design", "digital-control-sampling-and-delay"):
                self.assertIn(f"](../../power-electronics/modelling-and-control/{name}{tail})", self.text(language=language))
        self.assertIn("Two lessons build on this one: [Averaging and the small-signal model of the buck converter]", self.text())
        self.assertIn("assumed round values that describe no product", self.text())
        self.assertIn("假设值，不对应任何产品", self.text(language="zh-CN"))

    def test_the_loop_is_stated_in_general_and_drawn_for_this_lesson(self):
        # The text gives the general loop with A and beta; the block diagram shows the case beta = 1 and says so.
        for language in ("en", "zh-CN"):
            body = self.text(language=language)
            self.assertIn("T = A\\beta", body)
            self.assertIn("\\frac{y}{r} = \\frac{A}{1 + T} = \\frac{1}{\\beta}\\cdot\\frac{T}{1 + T}", body)
            caption = body[body.index("s2-loop"):].split("\n\n")[1]
            self.assertIn("\\beta = 1", caption)


if __name__ == "__main__":
    unittest.main()
