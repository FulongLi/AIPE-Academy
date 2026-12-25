"""The two lessons of the computation module: every number taught is computed by a lab, every piece of code shown is
the lab's own or prints what the lesson says, the statements the lessons make about the numbers hold, the English and
Chinese editions are in step, the figures are current, safe to serve and referenced, and the two interactive figures
follow their contract and show what the labs compute."""
import contextlib
import io
import json
import math
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/foundations"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import engineering_calculation as calc_lab  # noqa: E402
import numerical_integration as steps_lab  # noqa: E402
import build_computation_figures as figures  # noqa: E402
import interactive_figures as interactive  # noqa: E402
import visual_lesson_checks as checks  # noqa: E402

f = checks.f
MU = "\u03bc"
PYTHON = "python-for-engineering-calculations"
STEPPING = "numerical-integration-of-circuit-equations"
FOLDER = "curriculum/foundations/computation"
LESSONS = (PYTHON, STEPPING)
LABS = {PYTHON: "labs/foundations/engineering_calculation.py", STEPPING: "labs/foundations/numerical_integration.py"}
# What a lesson states and does not compute: the round number of significant digits of a stored number.
GIVEN = {PYTHON: ["16"], STEPPING: []}
INTERACTIVE = {PYTHON: "p1-sweep", STEPPING: "p2-stability"}


def text(slug: str, language: str = "en") -> str:
    return (ROOT / FOLDER / f"{slug}{'.zh-CN' if language == 'zh-CN' else ''}.md").read_text(encoding="utf-8")


def v(quantity: dict) -> float:
    return quantity["value"]


def short(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}".rstrip("0").rstrip(".")


def quoted_numbers() -> dict[str, list[str]]:
    """What the labs compute now, formatted as the lessons print it. A lesson quotes some of these and its lab prints
    them all; no other computed number may appear in the lesson."""
    c, s = calc_lab.analyse(), steps_lab.analyse()
    i, point, ripple, wrong = c["inputs"], c["operating_point"], c["ripple"], c["wrong_formula"]
    one, first, scales = s["at_one_time_constant"], s["rc"]["first_steps"], s["two_time_scales"]
    default = next(row for row in s["against_step_ratio"] if v(row["step_ratio"]) == figures.DEFAULT_RATIO)
    return {
        PYTHON: [
            f(v(i["v_in"]), 0, "V"), f(v(i["v_out"]), 0, "V"), f(1e6 * v(i["inductance"]), 0, MU + "H"),
            f(1e6 * v(i["capacitance"]), 0, MU + "F"), f(v(i["resistance"]), 1, "Ω"), f(v(i["frequency"]) / 1e3, 0, "kHz"),
            f(v(point["duty"]), 1), f(1e6 * v(point["period"]), 0, MU + "s"), f(v(point["output_current"]), 1, "A"),
            f(v(point["power"]), 0, "W"), f(v(c["checks"]["power_balance"]["from_the_source"]), 0, "W"),
            f(v(ripple["current_ripple"]), 2, "A"), f(v(c["checks"]["volt_second_balance"]["fall"]), 2, "A"),
            f(1e3 * v(ripple["voltage_ripple"]), 1, "mV"), f(100 * v(ripple["ripple_share"]), 0, "%"),
            f(v(ripple["peak_current"]), 2, "A"), f(v(wrong["rise"]), 2, "A"),
            f(1e6 * v(c["floating_point"]["accumulation"]["step"]), 0, MU + "s"),
        ],
        STEPPING: [
            f(v(s["inputs"]["voltage"]), 0, "V"), f(v(s["inputs"]["resistance"]), 1, "Ω"), f(1e6 * v(s["inputs"]["capacitance"]), 0, MU + "F"),
            f(1e3 * v(s["rc"]["time_constant"]), 2, "ms"), f(1e3 * v(first["step"]), 2, "ms"),
            f(v(first["after_one_step"]["error"]), 2, "V"), f(v(first["after_two_steps"]["error"]), 2, "V"),
            f(v(s["convergence"]["observed_order"]["forward_euler"]), 2), f(v(s["convergence"]["observed_order"]["midpoint"]), 2),
            f(1e3 * v(default["step"]), 2, "ms"), f(v(default["step_ratio"]), 1),
            f(1e3 * v(s["stability"]["limit"]), 2, "ms"),
            f(1e6 * v(scales["switching_period"]), 0, MU + "s"), f(1e6 * v(scales["filter_period"]), 0, MU + "s"),
            str(s["inputs"]["steps_per_period"]), str(scales["steps"]), str(scales["steps_if_the_filter_were_alone"]),
            f(v(one["exact"]), 2, "V"),
            str(one["forward_euler"][0]["steps"]), f(v(one["forward_euler"][0]["value"]), 2, "V"), f(v(one["forward_euler"][0]["error"]), 2, "V", sign=True),
            str(one["forward_euler"][1]["steps"]), f(v(one["forward_euler"][1]["value"]), 2, "V"), f(v(one["forward_euler"][1]["error"]), 2, "V", sign=True),
            f(v(one["error_ratio"]), 2), f(v(one["midpoint"]["error"]), 3, "V", sign=True),
        ],
    }


def code_blocks(slug: str, language: str = "en") -> list[tuple[str, str]]:
    """(kind, body) of every fenced block of a lesson, in order."""
    return re.findall(r"^```(\w+)\n(.*?)^```", text(slug, language), flags=re.S | re.M)


class WorkedExampleNumbers(unittest.TestCase):
    def test_every_number_taught_is_what_the_labs_compute(self):
        checks.numbers_come_from_the_lab(self, text, quoted_numbers(), GIVEN)

    def test_the_lab_of_each_lesson_is_named_in_its_header(self):
        for slug, lab in LABS.items():
            for language in ("en", "zh-CN"):
                self.assertIn(f"`{lab}`", text(slug, language).split("\n## ")[0])

    def test_statements_about_the_python_lesson_hold(self):
        d = calc_lab.analyse()
        point, ripple, wrong = d["operating_point"], d["ripple"], d["wrong_formula"]
        # The worked example: 0.40 A / (8 x 100 kHz x 100 uF) = 5.0 mV; 16 % of 2.5 A; the peak; the two powers.
        self.assertAlmostEqual(v(ripple["voltage_ripple"]), v(ripple["current_ripple"]) / (8 * 100e3 * 100e-6))
        self.assertAlmostEqual(v(ripple["ripple_share"]), v(ripple["current_ripple"]) / v(point["output_current"]))
        self.assertAlmostEqual(v(ripple["peak_current"]), v(point["output_current"]) + v(ripple["current_ripple"]) / 2)
        self.assertAlmostEqual(v(d["checks"]["power_balance"]["from_the_source"]), v(point["power"]))
        self.assertTrue(wrong["refused"])
        self.assertGreater(v(wrong["rise"]), v(wrong["fall"]))
        # "at a thousand times the frequency the ripple must be a thousandth"
        limit = d["checks"]["limiting_case"]
        self.assertAlmostEqual(v(limit["frequency"]), 1000 * v(d["inputs"]["frequency"]))
        self.assertAlmostEqual(1000 * v(limit["current_ripple"]), v(ripple["current_ripple"]))
        # "a prefix a thousand times too large and too small"
        self.assertEqual([row["factor"] for row in d["prefix_mistake"]], [1000.0, 1.0, 0.001])
        # "about 16 significant digits"
        self.assertEqual(round(v(d["floating_point"]["significant_digits"])), 16)
        # The message the lesson shows is the one the lab records; both editions show it.
        for language in ("en", "zh-CN"):
            self.assertIn(("text", wrong["message"] + "\n"), code_blocks(PYTHON, language))

    def test_statements_about_the_stepping_lesson_hold(self):
        d = steps_lab.analyse()
        one, scales = d["at_one_time_constant"], d["two_time_scales"]
        # "The step was halved, and the error fell by the factor 2.04."
        self.assertEqual(one["forward_euler"][1]["steps"], 2 * one["forward_euler"][0]["steps"])
        self.assertAlmostEqual(v(one["error_ratio"]), 2.0, delta=0.1)
        self.assertEqual(one["midpoint"]["steps"], one["forward_euler"][0]["steps"])
        self.assertLess(abs(v(one["midpoint"]["error"])), 0.1 * abs(v(one["forward_euler"][1]["error"])))
        # The limit is twice the time constant, and the lab finds it by trying.
        self.assertAlmostEqual(v(d["stability"]["limit"]), 2 * v(d["rc"]["time_constant"]))
        self.assertAlmostEqual(v(d["stability"]["limit_found_by_trying"]), v(d["stability"]["limit"]), delta=1e-9)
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
        errors = [v(curve["largest_error"]) for curve in d["rc"]["stepped"]]
        self.assertEqual(errors, sorted(errors, reverse=True))
        # "Try it" asks whether 20 steps in a period change the ripple much: they do not.
        self.assertAlmostEqual(v(steps_lab.analyse(steps_per_period=20)["two_time_scales"]["last_period"]["ripple_stepped"]),
                               v(scales["last_period"]["ripple_stepped"]), delta=1e-3)

    def test_what_the_lessons_say_about_the_simulation_lab_is_in_its_documentation(self):
        doc = (ROOT / "labs/power-electronics/buck_switching.py").read_text(encoding="utf-8")
        for phrase in ("Fixed-step, explicit, first-order semi-implicit (symplectic) Euler", "STABILITY_MARGIN\n(0.5) times that limit"):
            self.assertIn(phrase, doc)
        guide = (ROOT / "docs/curriculum-guide.md").read_text(encoding="utf-8")
        self.assertIn("## 4. The lab contract", guide)
        for slug in LESSONS:
            for language, sentence in (("en", "No AIPE tool is needed for this lesson."), ("zh-CN", "本课不需要任何 AIPE 工具。")):
                body = text(slug, language)
                self.assertIn(sentence, body)
                self.assertIn("../../../docs/curriculum-guide.md", body)
                self.assertIn("../../../labs/buck_open.py", body)

    def test_self_check_answers(self):
        ripple = calc_lab.ripple(inductance=300e-6)
        million = calc_lab.analyse()["floating_point"]["accumulation"]["rows"][-1]
        self.assertEqual(million["additions"], 1000000)
        tau = 150e-6 / 4.8
        answers = {
            PYTHON: ["`470e-9`", "1000", "`0.30000000000000004`", f(v(ripple["current_ripple"]), 2, "A"), f(1e3 * v(ripple["voltage_ripple"]), 1, "mV"),
                     f"`{v(million['relative_error']):.0e}`", f"`{sys.float_info.epsilon / 2:.0e}`"],
            STEPPING: [f(1e6 * tau, 2, MU + "s"), f(2e6 * tau, 1, MU + "s"), f(40 / (10 / 2.5), 0, "mV"), f(40 / (10 / 2.5) ** 2, 1, "mV"),
                       f((12 - 6) / 0.48, 1, "V/ms"), f((12 - 6) / 0.48 * 0.12, 1, "V"), f(6 + (12 - 6) / 0.48 * 0.12, 1, "V")],
        }
        for slug, strings in answers.items():
            for language in ("en", "zh-CN"):
                body = text(slug, language).partition("<details>")[2]
                for string in strings:
                    self.assertIn(string, body, f"{slug} ({language}): the answers do not hold {string!r}")
        self.assertFalse(0.1 + 0.2 == 0.3)
        self.assertTrue(math.isclose(0.1 + 0.2, 0.3))
        # One step of forward Euler from 6 V, as the lab takes it.
        self.assertAlmostEqual(steps_lab.euler_step(6.0, 0.12e-3, 12.0, 0.48e-3), 7.5)


class CodeShown(unittest.TestCase):
    """Every piece of Python a lesson shows is a literal excerpt of its lab, or runs in the lab's own namespace and
    prints exactly the text block that follows it."""

    def test_every_python_block_is_the_labs_or_prints_what_the_lesson_says(self):
        source = (ROOT / LABS[PYTHON]).read_text(encoding="utf-8")
        blocks = code_blocks(PYTHON)
        python = [k for k, (kind, _) in enumerate(blocks) if kind == "python"]
        self.assertEqual(len(python), 5)
        excerpts = runs = 0
        for k in python:
            body = blocks[k][1]
            self.assertLessEqual(len(body.splitlines()), 12, "a block of more than a dozen lines")
            if body in source:
                excerpts += 1
                continue
            self.assertEqual(blocks[k + 1][0], "text", f"a block that is not an excerpt needs its output after it:\n{body}")
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                exec(body, dict(vars(calc_lab)))
            self.assertEqual(printed.getvalue(), blocks[k + 1][1], body)
            runs += 1
        self.assertEqual((excerpts, runs), (1, 4))
        # The excerpt is the whole function of the worked example.
        function = next(body for kind, body in blocks if kind == "python" and body in source)
        self.assertTrue(function.startswith("def ripple("))
        self.assertIn(function, dict(checks.catalogue.split_sections(text(PYTHON)))["Worked example"])

    def test_the_editions_show_the_same_code_and_output(self):
        for slug in LESSONS:
            self.assertEqual(code_blocks(slug), code_blocks(slug, "zh-CN"), slug)
        self.assertEqual([kind for kind, _ in code_blocks(STEPPING)], ["sh"])

    def test_the_plot_is_optional(self):
        for language, words in (("en", ("`--plot`", "matplotlib", "optional")), ("zh-CN", ("`--plot`", "matplotlib", "可选"))):
            for word in words:
                self.assertIn(word, text(PYTHON, language))
        lab = (ROOT / LABS[PYTHON]).read_text(encoding="utf-8")
        self.assertNotIn("import matplotlib", lab.split("def plot(")[0])  # imported only inside the plotting function


class EditionsInStep(unittest.TestCase):
    def test_english_and_chinese_have_the_same_structure_and_numbers(self):
        checks.editions_in_step(self, text, LESSONS, least_delimiters=-1)  # the first lesson shows code, not mathematics
        self.assertGreater(text(STEPPING).count("$$"), 20)

    def test_figures_follow_the_language(self):
        checks.figures_follow_the_language(self, text, LESSONS)


class FigureTests(unittest.TestCase):
    def test_committed_figures_are_what_the_script_draws(self):
        outputs = figures.build()
        for relative, content in outputs.items():
            self.assertEqual((ROOT / relative).read_text(encoding="utf-8"), content, f"{relative} is stale: run scripts/build_computation_figures.py")
        self.assertEqual({p.name for p in (ROOT / figures.OUT).iterdir()}, {Path(r).name for r in outputs})

    def test_every_figure_is_used_and_every_use_exists(self):
        used = set()
        for slug in LESSONS:
            for language in ("en", "zh-CN"):
                names = [Path(target).name for _, target in checks.catalogue.IMAGE.findall(text(slug, language))]
                self.assertEqual(len(names), 6, slug)
                # The figures of the first lesson are named p1-..., those of the second p2-...
                self.assertTrue(all(name.startswith("p1-" if slug == PYTHON else "p2-") for name in names), names)
                used |= set(names)
        expected = used | {name[:-4] + ".narrow.svg" for name in used}
        # The frames of the interactive figures are the only other pictures of the folder.
        for manifest in (ROOT / figures.OUT).glob("*.interactive.json"):
            data = json.loads(manifest.read_text(encoding="utf-8"))
            for step in data["steps"]:
                expected |= {file.name for file in interactive.variants(manifest.parent, step["frame"], data["languages"]).values()}
        self.assertEqual(expected, {p.name for p in (ROOT / figures.OUT).glob("*.svg")})

    def test_figures_are_static_accessible_vector_images(self):
        checks.figures_are_static_accessible_vector_images(self, figures.OUT)

    def test_no_figure_is_a_placeholder(self):
        for path in sorted((ROOT / figures.OUT).glob("*.svg")):
            content = path.read_text(encoding="utf-8")
            self.assertNotIn("Placeholder '", content, path.name)
            self.assertNotIn("占位图", content, path.name)

    def test_the_figures_show_the_values_of_the_labs(self):
        c, s = calc_lab.analyse(), steps_lab.analyse()

        def shown(name: str) -> str:
            return re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / f"{name}.svg").read_text(encoding="utf-8"))

        chain = shown("p1-chain")
        for string in quoted_numbers()[PYTHON][:6] + [f(v(c["ripple"]["current_ripple"]), 2, "A"), f(1e3 * v(c["ripple"]["voltage_ripple"]), 1, "mV"),
                                                       f(v(c["operating_point"]["power"]), 0, "W")]:
            self.assertIn(string, chain)
        prefix = shown("p1-prefix")
        for row, typed, label in zip(c["prefix_mistake"], ("150 mH", f"150 {MU}H", "150 nH"), ("0.4 mA", "0.4 A", "400 A")):
            self.assertEqual(label, f"{1e3 * v(row['current_ripple']):.1f} mA" if row["factor"] > 1 else
                             f"{v(row['current_ripple']):.1f} A" if row["factor"] == 1 else f"{v(row['current_ripple']):.0f} A")
            self.assertIn(typed, prefix)
            self.assertIn(label, prefix)
        calls = shown("p1-calls")
        for row in c["calls"]:
            self.assertIn(row["call"], calls)
            self.assertIn(f"{v(row['current_ripple']):.2f} A", calls)
            self.assertIn(f"{1e3 * v(row['voltage_ripple']):.2f} mV", calls)
        balance = shown("p1-balance")
        for amps in (v(c["wrong_formula"]["rise"]), v(c["wrong_formula"]["fall"])):
            self.assertIn(f"{amps:.1f} A", balance)
        rounding = (ROOT / figures.OUT / "p1-rounding.svg").read_text(encoding="utf-8")
        self.assertEqual(len(max(re.findall(r'<polyline points="([^"]+)"', rounding), key=len).split()), len(calc_lab.ADDITIONS))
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
        self.assertEqual(lengths, [len(s["two_time_scales"]["last_periods"])] + [len(s["two_time_scales"]["per_period"])] * 2)
        trust = shown("p2-checks")
        for run in s["trust"]:
            self.assertIn(f"{1e6 * v(run['step']):.1f} {MU}s", trust)


class InteractiveFigures(unittest.TestCase):
    """The contract of docs/website-integration.md: frames beside the plain figure and one manifest."""

    def setUp(self):
        self.schema = json.loads((ROOT / interactive.SCHEMA_PATH).read_text(encoding="utf-8"))
        self.folder = ROOT / figures.OUT
        self.sweep = calc_lab.analyse()["against_frequency"]
        self.ratios = steps_lab.analyse()["against_step_ratio"]

    def frames(self, data: dict, step: dict) -> dict[str, str]:
        return {file.name: re.sub(r"<[^>]+>", "", file.read_text(encoding="utf-8"))
                for file in interactive.variants(self.folder, step["frame"], data["languages"]).values()}

    def test_the_figures_follow_the_contract(self):
        for slug, name, parameter, count, default, clauses in (
                (PYTHON, "p1-sweep", "frequency", len(self.sweep), 100e3, ("on the website the frequency can be changed", "频率在网站上可调")),
                (STEPPING, "p2-stability", "step", len(self.ratios), 0.5, ("on the website the step can be changed", "步长在网站上可调"))):
            data = interactive.check(self.folder / f"{name}.interactive.json", self.schema)
            self.assertEqual((data["parameter"]["kind"], data["parameter"]["id"], len(data["steps"])), ("range", parameter, count))
            self.assertTrue(6 <= len(data["steps"]) <= 10)
            self.assertEqual(data["languages"], ["en", "zh-CN"])
            self.assertEqual(data["steps"][data["default"]]["frame"], data["figure"])  # the default step is the plain figure
            self.assertEqual(data["steps"][data["default"]]["number"], default)
            for step in data["steps"]:
                self.assertLessEqual(len(step["readouts"]), interactive.MAX_READOUTS)
                self.assertRegex(step["alt"]["zh-CN"], r"[\u4e00-\u9fff]")
            # The lesson links one interactive figure, and links it as a plain figure.
            linked = [Path(target).name for _, target in checks.catalogue.IMAGE.findall(text(slug))]
            self.assertEqual([n for n in linked if (self.folder / n.replace(".svg", ".interactive.json")).is_file()], [f"{name}.svg"])
            for language, clause in zip(("en", "zh-CN"), clauses):
                self.assertIn(clause, text(slug, language))

    def test_every_frame_of_the_sweep_shows_what_the_lab_computes(self):
        data = json.loads((self.folder / "p1-sweep.interactive.json").read_text(encoding="utf-8"))
        self.assertEqual([step["number"] for step in data["steps"]], [v(row["frequency"]) for row in self.sweep])
        self.assertEqual([step["value"]["en"] for step in data["steps"]], [f"{short(v(row['frequency']) / 1e3)} kHz" for row in self.sweep])
        waves = set()
        for step, row in zip(data["steps"], self.sweep):
            ripple, peak, share = f(v(row["current_ripple"]), 2, "A"), f(v(row["peak_current"]), 2, "A"), f(100 * v(row["ripple_share"]), 0, "%")
            for language in ("en", "zh-CN"):
                self.assertEqual([r["value"][language] for r in step["readouts"]], [ripple, peak, share])
                for number in (ripple, peak, share):
                    self.assertIn(number, step["alt"][language])
            self.assertEqual([r["label"]["en"] for r in step["readouts"]], ["Ripple", "Peak current", "Ripple as a share of the average"])
            period = f"{short(1e6 * v(row['period']), 1)} {MU}s"
            for name, content in self.frames(data, step).items():
                for number in (f"{short(v(row['frequency']) / 1e3)} kHz", period, ripple, peak, share):
                    self.assertIn(number, content, f"{name} does not show {number}")
            # The waveform of the frame has the corners of the lab's waveform: the frames differ in it.
            wide = (self.folder / f"{step['frame']}.svg").read_text(encoding="utf-8")
            polylines = re.findall(r'<polyline points="([^"]+)" class="s1 thick"', wide)
            self.assertEqual([len(points.split()) for points in polylines], [len(row["waveform"])])
            waves.add(polylines[0])
        self.assertEqual(len(waves), len(data["steps"]))
        # The plain figure is the frame of the converter of the lesson: 0.40 A, 2.70 A, 16 %.
        ripple = calc_lab.analyse()["ripple"]
        plain = re.sub(r"<[^>]+>", "", (self.folder / "p1-sweep.svg").read_text(encoding="utf-8"))
        for number in (f(v(ripple["current_ripple"]), 2, "A"), f(v(ripple["peak_current"]), 2, "A"), f(100 * v(ripple["ripple_share"]), 0, "%")):
            self.assertIn(number, plain)

    def test_every_frame_of_the_stability_figure_shows_what_the_lab_computes(self):
        data = json.loads((self.folder / "p2-stability.interactive.json").read_text(encoding="utf-8"))
        self.assertEqual([step["number"] for step in data["steps"]], [v(row["step_ratio"]) for row in self.ratios])
        self.assertEqual([step["value"]["en"] for step in data["steps"]], [f"{short(v(row['step_ratio']))} time constants" for row in self.ratios])
        # The steps run from a tenth of the time constant to beyond the limit, and both verdicts occur.
        self.assertEqual((v(self.ratios[0]["step_ratio"]), v(self.ratios[-1]["step_ratio"])), (0.1, 2.5))
        self.assertEqual({row["stable"] for row in self.ratios}, {True, False})
        for step, row in zip(data["steps"], self.ratios):
            length, error = f"{short(1e3 * v(row['step']), 3)} ms", f(v(row["largest_error"]), 2, "V")
            self.assertEqual([r["value"]["en"] for r in step["readouts"]], [length, error, "stable" if row["stable"] else "unstable"])
            self.assertEqual([r["value"]["zh-CN"] for r in step["readouts"]], [length, error, "稳定" if row["stable"] else "不稳定"])
            self.assertEqual([r["label"]["en"] for r in step["readouts"]], ["Step", "Largest error", "Forward Euler is"])
            self.assertIn("stable" if row["stable"] else "unstable", step["alt"]["en"])
            self.assertEqual("unstable" in step["alt"]["en"], not row["stable"])
            for language in ("en", "zh-CN"):
                self.assertIn(length, step["alt"][language])
                self.assertIn(error, step["alt"][language])
            factor = short(v(row["factor_per_step"])).replace("-", checks.MINUS)
            for name, content in self.frames(data, step).items():
                verdict = ("不稳定" if not row["stable"] else "：稳定") if ".zh-CN" in name else ("unstable" if not row["stable"] else ": stable")
                for number in (length, error, verdict, f"12 V by {factor}" if ".zh-CN" not in name else f"乘以 {factor}"):
                    self.assertIn(number, content, f"{name} does not show {number}")
        # The plain figure is the frame of the caption: a step of 0.24 ms, 0.5 time constants.
        plain = re.sub(r"<[^>]+>", "", (self.folder / "p2-stability.svg").read_text(encoding="utf-8"))
        self.assertIn("step 0.24 ms, 0.5 time constants: stable", plain)
        frames = {(self.folder / f"{step['frame']}.svg").read_text(encoding="utf-8") for step in data["steps"]}
        self.assertEqual(len(frames), len(data["steps"]))

    def test_a_frame_that_leaves_the_plot_is_cut_at_its_edge(self):
        # An unstable frame is drawn in pieces that end at the edge of the plot; nothing is drawn outside it.
        pieces = figures.clipped([(0.0, 0.0), (1.0, 30.0), (2.0, -15.0), (3.0, 52.5)], -6.0, 30.0)
        self.assertTrue(all(-6.0 <= y <= 30.0 for piece in pieces for _, y in piece))
        self.assertEqual(pieces[0][:2], [(0.0, 0.0), (1.0, 30.0)])
        self.assertGreater(len(pieces), 1)
        self.assertEqual(figures.clipped([(0.0, 1.0), (1.0, 2.0), (2.0, 3.0)], 0.0, 5.0), [[(0.0, 1.0), (1.0, 2.0), (2.0, 3.0)]])


class Registration(unittest.TestCase):
    def test_the_lessons_are_registered_in_the_picture_first_form(self):
        lessons = {row["slug"]: row for row in checks.catalogue.build()[checks.catalogue.LESSONS_OUT]["lessons"]}
        for slug in LESSONS:
            for suffix, language in (("", "en"), ("-zh", "zh-CN")):
                row = lessons[slug + suffix]
                self.assertEqual((row["format"], row["language"], row["module"], row["track"]), ("aipe-lesson-v3", language, "f.computation", "computation"))
                self.assertEqual(row["labs"], [LABS[slug]])
                self.assertEqual(row["status"], "draft")
                self.assertEqual(row["level"], "beginner")
                self.assertEqual(row["translations"], {"en": slug, "zh-CN": slug + "-zh"})
                self.assertEqual(row["sources_verification"], "not-verified-online")
            self.assertEqual(lessons[slug + "-zh"]["translation_status"], "machine-translation")
            self.assertEqual(lessons[slug]["translation_status"], "original")
        self.assertEqual(lessons[PYTHON]["prerequisites"], ["dc-circuit-fundamentals", "capacitors-inductors-and-rc-rl-transients"])
        self.assertEqual(lessons[PYTHON]["next"], [STEPPING])
        self.assertEqual(lessons[PYTHON + "-zh"]["next"], [STEPPING + "-zh"])
        self.assertEqual(lessons[STEPPING]["prerequisites"], [PYTHON, "rates-areas-and-first-order-equations"])
        self.assertEqual(lessons[STEPPING + "-zh"]["prerequisites"], [PYTHON + "-zh", "rates-areas-and-first-order-equations-zh"])
        self.assertEqual(lessons[PYTHON]["academic_references"], [])
        self.assertEqual(lessons[STEPPING]["academic_references"], ["mit-18-03sc-2011"])

    def test_the_records_stand_after_the_lesson_on_complex_numbers(self):
        slugs = [row["slug"] for row in json.loads((ROOT / "curriculum/catalogue.json").read_text(encoding="utf-8"))]
        start = slugs.index("complex-numbers-for-ac-circuits-zh") + 1
        self.assertEqual(slugs[start:start + 4], [PYTHON, PYTHON + "-zh", STEPPING, STEPPING + "-zh"])

    def test_the_map_holds_the_lessons_and_no_longer_plans_them(self):
        data = json.loads((ROOT / "curriculum/map.json").read_text(encoding="utf-8"))
        module = next(m for subject in data["subjects"] for m in subject.get("modules", []) if m["id"] == "f.computation")
        self.assertEqual(module["lessons"], [PYTHON, PYTHON + "-zh", STEPPING, STEPPING + "-zh"])
        self.assertFalse([entry for entry in data["entries"] if entry.get("slug") in LESSONS])

    def test_the_lessons_say_what_kind_of_result_they_give(self):
        for slug in LESSONS:
            self.assertIn("not a measurement", text(slug))
            self.assertIn("不是测量值", text(slug, "zh-CN"))

    def test_implicit_methods_are_named_and_not_taught(self):
        self.assertIn("this course does not treat implicit methods yet", text(STEPPING))
        self.assertIn("本课程目前还没有讲隐式方法", text(STEPPING, "zh-CN"))

    def test_the_figure_script_is_built_with_the_others(self):
        import build_lesson_figures
        self.assertIn("build_computation_figures", build_lesson_figures.SCRIPTS)


if __name__ == "__main__":
    unittest.main()
