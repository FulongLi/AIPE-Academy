"""The lesson on the numerical integration of circuit equations: beside the checks every picture-first lesson
inherits, the statements the lesson makes about its numbers, what it says of the simulation lab and of the lesson on
state space, its self-check answers, and the numbers of every frame of its interactive figure."""
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lesson_checks import MINUS, ROOT, LessonChecks, catalogue, f, v  # noqa: E402

import numerical_integration as lab  # noqa: E402
import p2_numerical_integration as figures  # noqa: E402

MU = "\u03bc"
SLUG = "numerical-integration-of-circuit-equations"
PYTHON = "python-for-engineering-calculations"
LAB = "labs/foundations/numerical_integration.py"
STATE_SPACE = "curriculum/foundations/mathematics/vectors-matrices-and-state-space"


def short(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}".rstrip("0").rstrip(".")


class NumericalIntegration(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/foundations/computation", "f.computation"
    FIGURES = figures
    INTERACTIVE = ("p2-stability",)

    def quoted(self) -> list[str]:
        """What the lab computes now, formatted as the lesson prints it."""
        s = lab.analyse()
        one, first, scales = s["at_one_time_constant"], s["rc"]["first_steps"], s["two_time_scales"]
        default = next(row for row in s["against_step_ratio"] if v(row["step_ratio"]) == figures.DEFAULT_RATIO)
        return [
            f(v(s["inputs"]["voltage"]), 0, "V"), f(v(s["inputs"]["resistance"]), 1, "Ω"), f(1e6 * v(s["inputs"]["capacitance"]), 0, MU + "F"),
            f(1e3 * v(s["rc"]["time_constant"]), 2, "ms"), f(1e3 * v(first["step"]), 2, "ms"),
            f(v(first["after_one_step"]["error"]), 2, "V"), f(v(first["after_two_steps"]["error"]), 2, "V"),
            f(v(s["convergence"]["observed_order"]["forward_euler"]), 2), f(v(s["convergence"]["observed_order"]["midpoint"]), 2),
            f(1e3 * v(default["step"]), 2, "ms"), f(v(default["step_ratio"]), 1),
            f(1e3 * v(s["stability"]["limit"]), 2, "ms"), f(1e6 * v(s["stability"]["forward_euler_on_the_filter"]["limit"]), 2, MU + "s"),
            f(1e6 * v(scales["switching_period"]), 0, MU + "s"), f(1e6 * v(scales["filter_period"]), 0, MU + "s"),
            str(s["inputs"]["steps_per_period"]), str(scales["steps"]), str(scales["steps_if_the_filter_were_alone"]),
            f(v(one["exact"]), 2, "V"),
            str(one["forward_euler"][0]["steps"]), f(v(one["forward_euler"][0]["value"]), 2, "V"), f(v(one["forward_euler"][0]["error"]), 3, "V", sign=True),
            str(one["forward_euler"][1]["steps"]), f(v(one["forward_euler"][1]["value"]), 2, "V"), f(v(one["forward_euler"][1]["error"]), 3, "V", sign=True),
            f(v(one["error_ratio"]), 2), f(v(one["midpoint"]["error"]), 3, "V", sign=True),
        ]

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        one, scales = d["at_one_time_constant"], d["two_time_scales"]
        # "The step was halved, and the error fell by the factor 2.04."
        self.assertEqual(one["forward_euler"][1]["steps"], 2 * one["forward_euler"][0]["steps"])
        self.assertAlmostEqual(v(one["error_ratio"]), 2.0, delta=0.1)
        # The two errors as printed give the ratio as printed.
        printed = [float(f(v(row["error"]), 3)) for row in one["forward_euler"]]
        self.assertEqual(f(printed[0] / printed[1], 2), f(v(one["error_ratio"]), 2))
        self.assertEqual(one["midpoint"]["steps"], one["forward_euler"][0]["steps"])
        self.assertLess(abs(v(one["midpoint"]["error"])), 0.1 * abs(v(one["forward_euler"][1]["error"])))
        # The limit is twice the time constant, and the lab finds it by trying.
        self.assertAlmostEqual(v(d["stability"]["limit"]), 2 * v(d["rc"]["time_constant"]))
        self.assertAlmostEqual(v(d["stability"]["limit_found_by_trying"]), v(d["stability"]["limit"]), delta=1e-9)
        # The limit 2 tau belongs to the one equation: forward Euler on the filter with its load is stable only below
        # L/R, far shorter, and the lab finds that by stepping too. The steps of the lesson on state space, 5 and
        # 20 microseconds, lie below it: there the peak is too high, and the run still settles.
        on_filter = d["stability"]["forward_euler_on_the_filter"]
        self.assertAlmostEqual(v(on_filter["limit"]), 150e-6 / 4.8)
        self.assertAlmostEqual(v(on_filter["limit_found_by_trying"]), v(on_filter["limit"]), delta=2e-3 * v(on_filter["limit"]))
        self.assertLess(v(on_filter["limit"]), v(d["stability"]["limit"]) / 20)
        self.assertLess(20e-6, v(on_filter["limit"]))
        # The slopes of Figure 3 are "close to 1 and 2", a little above both.
        for name, order in (("forward_euler", 1.0), ("midpoint", 2.0)):
            self.assertTrue(order < v(d["convergence"]["observed_order"][name]) < order + 0.05)
        # 5 ms at 100 steps in each period of 10 us; the load time constant is that of the RC step.
        self.assertAlmostEqual(v(d["inputs"]["simulated_time"]), 5e-3)
        self.assertEqual(scales["steps"], round(5e-3 / v(scales["switching_period"])) * d["inputs"]["steps_per_period"])
        self.assertAlmostEqual(v(scales["load_time_constant"]), v(d["rc"]["time_constant"]))
        self.assertLess(scales["steps_if_the_filter_were_alone"], scales["steps"] / 50)
        # "With the finer step all three residuals shrink together."
        coarse, fine = d["trust"]
        for key in ("moved_when_the_step_is_halved", "distance_from_the_closed_form", "energy_not_accounted_for"):
            self.assertLess(v(fine[key]), v(coarse[key]) / 20)
        # The key picture: the shorter the step, the smaller the largest error.
        # "The energy residual is far smaller than the error of the voltage."
        for run in (coarse, fine):
            self.assertLess(v(run["energy_not_accounted_for"]), v(run["distance_from_the_closed_form"]) / 50)
        errors = [v(curve["largest_error"]) for curve in d["rc"]["stepped"]]
        self.assertEqual(errors, sorted(errors, reverse=True))
        # "Try it" asks whether 20 steps in a period change the ripple much: they do not.
        self.assertAlmostEqual(v(lab.analyse(steps_per_period=20)["two_time_scales"]["last_period"]["ripple_stepped"]),
                               v(scales["last_period"]["ripple_stepped"]), delta=1e-3)
        # ... and says that with the third command 5 ms is too short for the filter to settle.
        light = lab.analyse(resistance=48.0)["two_time_scales"]["last_period"]
        self.assertGreater(abs(v(light["ripple_stepped"]) - v(light["ripple_by_balance"])), 0.1)

    def test_what_the_lesson_says_about_the_other_labs_and_lessons_is_so(self):
        doc = (ROOT / "labs/power-electronics/buck_switching.py").read_text(encoding="utf-8")
        for phrase in ("Fixed-step, explicit, first-order semi-implicit (symplectic) Euler", "STABILITY_MARGIN\n(0.5) times that limit"):
            self.assertIn(phrase, doc)
        self.assertIn("## 4. The lab contract", (ROOT / "docs/curriculum-guide.md").read_text(encoding="utf-8"))
        for language, sentence, tail in (("en", "No AIPE tool is needed for this lesson.", ".md"), ("zh-CN", "本课不需要任何 AIPE 工具。", ".zh-CN.md")):
            body = self.text(language=language)
            self.assertIn(sentence, body)
            self.assertIn("../../../docs/curriculum-guide.md", body)
            self.assertIn("../../../labs/buck_open.py", body)
            self.assertIn(f"`{LAB}`", body.split("\n## ")[0])
            # The lesson on state space steps the same filter as a model with two states, by forward Euler.
            self.assertIn("../mathematics/vectors-matrices-and-state-space" + tail, body)
            other = (ROOT / (STATE_SPACE + tail)).read_text(encoding="utf-8")
            self.assertIn("x_{k+1} = x_k + \\Delta t\\,(A x_k + B u)", other)
            self.assertTrue("numerical integration of circuit equations" in other.lower() or "电路方程的数值积分" in other)
        self.assertIn("This course does not treat implicit methods yet", self.text())
        for language, words in (("en", ("they do not make a long step accurate", "belongs to this one equation and this rule")),
                                ("zh-CN", ("并不能让大步长变得准确", "只属于这一个方程和这一种方法"))):
            for phrase in words:
                self.assertIn(phrase, self.text(language=language))
        self.assertIn("本课程目前还没有讲隐式方法", self.text(language="zh-CN"))
        # The only code the lesson shows is the commands of "Try it".
        self.assertEqual(re.findall(r"^```(\w+)", self.text(), flags=re.M), ["sh"])

    def test_self_check_answers(self):
        tau = 150e-6 / 2.4
        answers = [f(1e6 * tau, 1, MU + "s"), f(2e6 * tau, 0, MU + "s"), f(40 / (10 / 2.5), 0, "mV"), f(40 / (10 / 2.5) ** 2, 1, "mV"),
                   f((12 - 6) / 0.48, 1, "V/ms"), f((12 - 6) / 0.48 * 0.12, 1, "V"), f(6 + (12 - 6) / 0.48 * 0.12, 1, "V")]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"{language}: the answers do not hold {string!r}")
        # One step of forward Euler from 6 V, as the lab takes it.
        self.assertAlmostEqual(lab.euler_step(6.0, 0.12e-3, 12.0, 0.48e-3), 7.5)

    def test_the_figures_show_the_values_of_the_lab(self):
        s = lab.analyse()

        def shown(name: str) -> str:
            return re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / f"{name}.svg").read_text(encoding="utf-8"))

        steps = shown("p2-steps")
        for curve in s["rc"]["stepped"]:
            self.assertIn(f"{1e3 * v(curve['step']):.3f}".rstrip("0") + " ms", steps)
        one = shown("p2-one-step")
        for key in ("after_one_step", "after_two_steps"):
            self.assertIn(f"+{v(s['rc']['first_steps'][key]['error']):.2f} V", one)
        order = shown("p2-order")
        for name in ("forward_euler", "midpoint"):
            self.assertIn(f"{v(s['convergence']['observed_order'][name]):.2f}", order)
        scales = (ROOT / figures.OUT / "p2-time-scales.svg").read_text(encoding="utf-8")
        lengths = sorted(len(points.split()) for points in re.findall(r'<polyline points="([^"]+)"', scales))
        rows, zoom = s["two_time_scales"]["per_period"], s["two_time_scales"]["last_periods"]
        self.assertEqual(lengths, sorted([len(zoom["current"]["values"])] + [len(rows["time"]["values"]) + 1] * 2))
        trust = shown("p2-checks")
        for run in s["trust"]:
            self.assertIn(f"{1e6 * v(run['step']):.1f} {MU}s", trust)

    def test_every_frame_shows_what_the_lab_computes(self):
        rows = lab.analyse()["against_step_ratio"]
        data = self.manifest("p2-stability")
        self.assertTrue(7 <= len(data["steps"]) <= 10)
        self.assertEqual((data["parameter"]["kind"], data["parameter"]["id"]), ("range", "step"))
        self.assertEqual([step["number"] for step in data["steps"]], [v(row["step_ratio"]) for row in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], 0.5)
        # The steps run from a tenth of the time constant to beyond the limit, and both verdicts occur.
        self.assertEqual((v(rows[0]["step_ratio"]), v(rows[-1]["step_ratio"])), (0.1, 2.5))
        self.assertEqual({row["stable"] for row in rows}, {True, False})
        expected = []
        for row in rows:
            length, error = f"{short(1e3 * v(row['step']), 3)} ms", f(v(row["largest_error"]), 2, "V")
            expected.append({"readouts": {"en": [length, error, "stable" if row["stable"] else "unstable"],
                                          "zh-CN": [length, error, "稳定" if row["stable"] else "不稳定"]},
                             "drawn": [length, error]})
        self.frames_show("p2-stability", [figures.constants(v(row["step_ratio"])) for row in rows], expected)
        self.assertEqual(figures.constants(1.0), "1 time constant")
        for step, row in zip(data["steps"], rows):
            # A curve that leaves the plot is said to do so.
            outside = any(not -6.0 <= volt <= 30.0 for volt in row["points"]["voltage"]["values"])
            self.assertEqual("off the scale" in step["alt"]["en"], outside)
            self.assertEqual("超出图的范围" in step["alt"]["zh-CN"], outside)
        for step, row, want in zip(data["steps"], rows, expected):
            self.assertEqual([r["label"]["en"] for r in step["readouts"]], ["Step", "Largest error", "Forward Euler is"])
            self.assertEqual("unstable" in step["alt"]["en"], not row["stable"])
            self.assertEqual("不稳定" in step["alt"]["zh-CN"], not row["stable"])
            for language in ("en", "zh-CN"):
                for number in want["drawn"]:
                    self.assertIn(number, step["alt"][language])
            factor = short(v(row["factor_per_step"])).replace("-", MINUS)
            for file, content in self.frame_texts("p2-stability", step).items():
                chinese = ".zh-CN" in file
                verdict = ("不稳定" if not row["stable"] else "：稳定") if chinese else ("unstable" if not row["stable"] else ": stable")
                for string in (verdict, f"乘以 {factor}" if chinese else f"12 V by {factor}"):
                    self.assertIn(string, content, f"{file} does not show {string}")
        # The plain figure is the frame of the caption: a step of 0.24 ms, 0.5 time constants.
        plain = re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / "p2-stability.svg").read_text(encoding="utf-8"))
        self.assertIn("step 0.24 ms, 0.5 time constants: stable", plain)
        frames = {(ROOT / figures.OUT / f"{step['frame']}.svg").read_text(encoding="utf-8") for step in data["steps"]}
        self.assertEqual(len(frames), len(data["steps"]))

    def test_a_frame_that_leaves_the_plot_is_cut_at_its_edge(self):
        # An unstable frame is drawn in pieces that end at the edge of the plot; nothing is drawn outside it.
        pieces = figures.clipped([(0.0, 0.0), (1.0, 30.0), (2.0, -15.0), (3.0, 52.5)], -6.0, 30.0)
        self.assertTrue(all(-6.0 <= y <= 30.0 for piece in pieces for _, y in piece))
        self.assertEqual(pieces[0][:2], [(0.0, 0.0), (1.0, 30.0)])
        self.assertGreater(len(pieces), 1)
        self.assertEqual(figures.clipped([(0.0, 1.0), (1.0, 2.0), (2.0, 3.0)], 0.0, 5.0), [[(0.0, 1.0), (1.0, 2.0), (2.0, 3.0)]])

    def test_the_lesson_stands_where_the_map_puts_it(self):
        lessons = {row["slug"]: row for row in catalogue.build()[catalogue.LESSONS_OUT]["lessons"]}
        for suffix in ("", "-zh"):
            row = lessons[SLUG + suffix]
            self.assertEqual((row["level"], row["track"], row["labs"]), ("beginner", "computation", [LAB]))
            self.assertEqual(row["prerequisites"], [PYTHON + suffix, "rates-areas-and-first-order-equations" + suffix])
            self.assertEqual(row["academic_references"], ["mit-18-03sc-2011"])


if __name__ == "__main__":
    unittest.main()
