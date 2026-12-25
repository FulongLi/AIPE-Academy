"""The lesson on vectors, matrices and state space: every number taught is computed by its lab, the statements the
lesson makes about those numbers hold, it gives the numbers of the lesson on RLC circuits it continues, the English
and Chinese editions are in step, the figures are current, safe to serve and referenced, and the interactive figure
follows its contract and shows what the lab computes."""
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

import rlc_resonance as rlc  # noqa: E402
import state_space as lab  # noqa: E402
import build_state_space_figures as figures  # noqa: E402
import interactive_figures as interactive  # noqa: E402
import visual_lesson_checks as checks  # noqa: E402

f = checks.f
MU = "\u03bc"
SLUG = "vectors-matrices-and-state-space"
FOLDER = "curriculum/foundations/mathematics"
LESSONS = (SLUG,)
# The lesson states nothing that its lab does not compute (the example state, 5 A and 6 V, is two single digits).
GIVEN = {SLUG: []}
RLC = "curriculum/foundations/circuits/rlc-circuits-and-resonance.md"
DQ = "curriculum/power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md"
BUCK_LAB = "labs/power-electronics/buck_switching.py"


def text(slug: str = SLUG, language: str = "en") -> str:
    return (ROOT / FOLDER / f"{slug}{'.zh-CN' if language == 'zh-CN' else ''}.md").read_text(encoding="utf-8")


def v(quantity: dict) -> float:
    return quantity["value"]


def per_ms(quantity: dict) -> float:
    return 1e-3 * v(quantity)


def load_text(resistance: float) -> str:
    return f"{resistance:.2f}".rstrip("0").rstrip(".")


def quoted_numbers() -> dict[str, list[str]]:
    """What the lab computes now, formatted as the lesson prints it. The lesson quotes some of these and the lab
    prints them all; no other computed number may appear in the lesson."""
    d = lab.analyse()
    inputs, m, example, eigen = d["inputs"], d["matrices"], d["example_product"], d["eigen"]
    a = m["a_per_millisecond"]
    peak, rest = d["trajectory"]["first_voltage_peak"], d["resting_point"]
    first = eigen["eigenvalues"][0]
    fine, coarse = d["stepping"]["coarse"]
    return {SLUG: [
        f(1e6 * v(inputs["inductance"]), 0, MU + "H"), f(1e6 * v(inputs["capacitance"]), 0, MU + "F"),
        f(v(inputs["resistance"]), 1, "Ω"), f(v(inputs["voltage"]), 0, "V"),
        f(v(a[0][1]), 2, "A/(V·ms)"), f(v(a[1][0]), 0, "V/(A·ms)"), f(v(a[1][1]), 2, "/ms"),
        f(v(m["b_per_millisecond"][0]), 2, "A/(V·ms)"), f(per_ms(m["b_times_input"][0]), 0, "A/ms"),
        f(per_ms(example["a_times_state"][0]), 1, "A/ms"), f(per_ms(example["a_times_state"][1]), 1, "V/ms"),
        f(per_ms(example["rate"][0]), 1, "A/ms"),
        f(1e3 * v(peak["time"]), 2, "ms"), f(v(peak["current"]), 2, "A"), f(v(peak["voltage"]), 1, "V"),
        f(v(rest["current"]), 1, "A"), f(1e-6 * v(eigen["determinant"]), 2, "/ms²"),
        f(per_ms(first["real"]), 2, "/ms"), f(per_ms(first["imaginary"]), 2, "rad/ms"),
        f(1e3 * v(eigen["envelope_time_constant"]), 2, "ms"), f(v(eigen["ringing_frequency"]), 0, "Hz"),
        f(per_ms(eigen["natural_angular_frequency"]), 3, "rad/ms"),
        f(v(d["rlc_formulas"]["critical_resistance"]), 2, "Ω"),
        f(1e6 * v(fine["step"]), 0, MU + "s"), f(1e6 * v(coarse["step"]), 0, MU + "s"),
        f(v(fine["highest_voltage"]), 1, "V"), f(v(coarse["highest_voltage"]), 1, "V"),
    ]}


class WorkedExampleNumbers(unittest.TestCase):
    def test_every_number_taught_is_what_the_lab_computes(self):
        checks.numbers_come_from_the_lab(self, text, quoted_numbers(), GIVEN)

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        a = [[v(x) for x in row] for row in d["matrices"]["a_per_millisecond"]]
        bu = per_ms(d["matrices"]["b_times_input"][0])
        # The entries are -1/L, 1/C and -1/(RC), per millisecond; the zero stands for the missing series resistance.
        self.assertEqual(a[0][0], 0.0)
        self.assertAlmostEqual(a[0][1], -1e-3 / 150e-6)
        self.assertAlmostEqual(a[1][0], 1e-3 / 100e-6)
        self.assertAlmostEqual(a[1][1], -1e-3 / (4.8 * 100e-6))
        self.assertAlmostEqual(v(d["matrices"]["b_per_millisecond"][0]), -a[0][1])
        self.assertAlmostEqual(bu, 12.0 * 1e-3 / 150e-6)
        # The product of the lesson: rows times the state (5 A, 6 V), then B u added.
        example = d["example_product"]
        i, u = (v(x) for x in example["state"])
        self.assertEqual((i, u), (5.0, 6.0))
        self.assertAlmostEqual(per_ms(example["a_times_state"][0]), a[0][0] * i + a[0][1] * u)
        self.assertAlmostEqual(per_ms(example["a_times_state"][1]), a[1][0] * i + a[1][1] * u)
        self.assertAlmostEqual(per_ms(example["rate"][0]), per_ms(example["a_times_state"][0]) + bu)
        self.assertAlmostEqual(per_ms(example["rate"][1]), per_ms(example["a_times_state"][1]))
        # The resting point by substitution, and with the inverse as step 5 of the worked example writes it.
        rest = d["resting_point"]
        det = a[0][0] * a[1][1] - a[0][1] * a[1][0]
        self.assertAlmostEqual(v(rest["voltage"]), 12.0)
        self.assertAlmostEqual(v(rest["current"]), 12.0 / 4.8)
        self.assertAlmostEqual(-a[1][1] * bu / det, v(rest["current"]))
        self.assertAlmostEqual(a[1][0] * bu / det, v(rest["voltage"]))
        self.assertAlmostEqual(det, 1e-6 * v(d["eigen"]["determinant"]))
        # On the two lines of Figure 4 one rate each is zero, and both are zero where they cross.
        matrix, b = lab.matrices(150e-6, 100e-6, 4.8)
        self.assertEqual(lab.rate(matrix, b, (1.0, 12.0), 12.0)[0], 0.0)
        self.assertAlmostEqual(lab.rate(matrix, b, (1.0, 4.8), 12.0)[1], 0.0, places=6)
        # Eigenvalues: real part half the trace, imaginary part from the characteristic equation.
        eigen = d["eigen"]
        trace = a[0][0] + a[1][1]
        real, imaginary = per_ms(eigen["eigenvalues"][0]["real"]), per_ms(eigen["eigenvalues"][0]["imaginary"])
        self.assertAlmostEqual(real, trace / 2)
        self.assertAlmostEqual(imaginary, math.sqrt(det - trace * trace / 4))
        self.assertAlmostEqual(per_ms(eigen["eigenvalues"][1]["imaginary"]), -imaginary)
        self.assertAlmostEqual(1e3 * v(eigen["envelope_time_constant"]), -1 / real)
        self.assertAlmostEqual(v(eigen["ringing_frequency"]), 1e3 * imaginary / (2 * math.pi))
        # The determinant is the square of the natural frequency, so the pair lies on a circle of that radius.
        self.assertAlmostEqual(per_ms(eigen["natural_angular_frequency"]), math.sqrt(det))
        self.assertAlmostEqual(math.hypot(real, imaginary), math.sqrt(det))
        # At the critical load the two meet on the real axis; below it there are two real numbers.
        rows = d["against_load"]
        critical = next(row for row in rows if row["case"] == "critically damped")
        self.assertAlmostEqual(v(critical["resistance"]), v(d["rlc_formulas"]["critical_resistance"]))
        self.assertEqual(critical["eigenvalues"][0], critical["eigenvalues"][1])
        for row in rows:
            self.assertEqual(row["case"] == "overdamped", v(row["resistance"]) < v(critical["resistance"]))
        # The marked instant of Figures 1 and 2 is the first peak of the voltage.
        peak = d["trajectory"]["first_voltage_peak"]
        self.assertAlmostEqual(v(peak["current"]), v(peak["voltage"]) / 4.8)
        # A longer step puts the first peak higher.
        fine, coarse = d["stepping"]["coarse"]
        self.assertLess(v(peak["voltage"]), v(fine["highest_voltage"]))
        self.assertLess(v(fine["highest_voltage"]), v(coarse["highest_voltage"]))
        # The poles of the transfer function are the eigenvalues.
        self.assertTrue(d["transfer_function"]["poles_are_the_eigenvalues"])
        self.assertLess(v(d["transfer_function"]["largest_value_at_the_eigenvalues"]), 1e-9)

    def test_the_lesson_gives_the_numbers_of_the_lesson_it_continues(self):
        d = lab.analyse()
        eigen = d["eigen"]
        r = rlc.analyse()
        self.assertAlmostEqual(v(eigen["natural_angular_frequency"]), v(r["natural"]["angular_frequency"]))
        self.assertAlmostEqual(v(eigen["damping_ratio"]), v(r["damping"]["damping_ratio"]))
        self.assertAlmostEqual(v(eigen["ringing_frequency"]), v(r["damping"]["ringing_frequency"]))
        self.assertAlmostEqual(v(eigen["envelope_time_constant"]), v(r["damping"]["envelope_time_constant"]))
        previous = (ROOT / RLC).read_text(encoding="utf-8")
        shared = [f(v(eigen["ringing_frequency"]), 0, "Hz"), f(1e3 * v(eigen["envelope_time_constant"]), 2, "ms"),
                  f(v(d["trajectory"]["first_voltage_peak"]["voltage"]), 1, "V"),
                  f(v(d["rlc_formulas"]["critical_resistance"]), 2, "Ω")]
        for string in shared:
            self.assertIn(string, previous)
            for language in ("en", "zh-CN"):
                self.assertIn(string, text(SLUG, language))
        self.assertIn(f(v(eigen["natural_angular_frequency"]), 0, "rad/s"), previous)
        # The natural frequency is printed here per millisecond with the same four digits.
        self.assertEqual(f(per_ms(eigen["natural_angular_frequency"]), 3, "rad/ms").replace(".", ""), f(v(eigen["natural_angular_frequency"]), 0, "rad/ms"))
        # The storage laws are written as the previous lesson writes them.
        for law in (r"L\,\mathrm{d}i/\mathrm{d}t = V - v", r"C\,\mathrm{d}v/\mathrm{d}t = i - v/R"):
            self.assertIn(law, previous)
        self.assertIn(r"L\,\mathrm{d}i/\mathrm{d}t = u - v", text())
        self.assertIn(r"C\,\mathrm{d}v/\mathrm{d}t = i - v/R", text())

    def test_self_check_answers(self):
        a = ((2.0, 1.0), (0.0, 3.0))
        product = lab.times(a, (4.0, 5.0))
        trace, det = lab.trace_and_determinant(a)
        inverse = lab.inverse(a)
        self.assertEqual(product, (13.0, 15.0))
        self.assertEqual((trace, det), (5.0, 6.0))
        self.assertEqual([[round(6 * x) for x in row] for row in inverse], [[3, -1], [0, 2]])
        self.assertEqual(lab.times(inverse, product), (4.0, 5.0))
        roots = sorted((trace + sign * math.sqrt(trace * trace - 4 * det)) / 2 for sign in (1, -1))
        self.assertEqual(roots, [2.0, 3.0])
        # Question 4: without a load the trace is zero and the eigenvalues are purely imaginary.
        d = lab.analyse()
        det_ms = 1e-6 * v(d["eigen"]["determinant"])
        unloaded = lab.analyse(r=1e9)["eigen"]
        self.assertAlmostEqual(per_ms(unloaded["trace"]), 0.0, places=5)
        self.assertEqual(f(per_ms(unloaded["eigenvalues"][0]["imaginary"]), 3, "rad/ms"), f(math.sqrt(det_ms), 3, "rad/ms"))
        # Question 5: a load of 1.2 ohms.
        trace_ms = -1e-3 / (1.2 * 100e-6)
        imaginary = math.sqrt(det_ms - trace_ms * trace_ms / 4)
        answers = ["(13, 15)", "(3, −1)/6", "(0, 2)/6", f(det_ms, 2, "/ms²"), "±j" + f(math.sqrt(det_ms), 3, "rad/ms"),
                   f(trace_ms, 2, "/ms"), f(trace_ms / 2, 2, "/ms"), "±" + f(imaginary, 2, "rad/ms"),
                   f(-2 / trace_ms, 2, "ms"), f(imaginary / (2 * math.pi), 2, "kHz")]
        for language in ("en", "zh-CN"):
            body = text(SLUG, language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"{language}: the answers do not hold {string!r}")
        row = next(row for row in d["against_load"] if v(row["resistance"]) == 1.2)
        self.assertEqual(f(per_ms(row["trace"]), 2, "/ms"), answers[5])
        self.assertEqual(f(per_ms(row["eigenvalues"][0]["real"]), 2, "/ms"), answers[6])
        self.assertEqual("±" + f(per_ms(row["eigenvalues"][0]["imaginary"]), 2, "rad/ms"), answers[7])
        self.assertEqual(f(1e3 * v(row["envelope_time_constant"]), 2, "ms"), answers[8])
        self.assertEqual(f(1e-3 * v(row["ringing_frequency"]), 2, "kHz"), answers[9])
        # The answers can be reached from the rounded numbers the lesson prints.
        self.assertEqual(f(math.sqrt(66.67 - 4.17 ** 2), 2), f(imaginary, 2))
        self.assertEqual(f(7.02 / (2 * math.pi), 2), f(imaginary / (2 * math.pi), 2))
        self.assertEqual(f(1 / 4.17, 2), f(-2 / trace_ms, 2))


class EditionsInStep(unittest.TestCase):
    def test_english_and_chinese_have_the_same_structure_and_numbers(self):
        checks.editions_in_step(self, text, LESSONS)

    def test_figures_follow_the_language(self):
        checks.figures_follow_the_language(self, text, LESSONS)


class FigureTests(unittest.TestCase):
    def test_committed_figures_are_what_the_script_draws(self):
        outputs = figures.build()
        for relative, content in outputs.items():
            self.assertEqual((ROOT / relative).read_text(encoding="utf-8"), content, f"{relative} is stale: run scripts/build_state_space_figures.py")
        self.assertEqual({p.name for p in (ROOT / figures.OUT).iterdir()}, {Path(r).name for r in outputs})

    def test_every_figure_is_used_and_every_use_exists(self):
        used = set()
        for language in ("en", "zh-CN"):
            used |= {Path(target).name for _, target in checks.catalogue.IMAGE.findall(text(SLUG, language))}
        expected = used | {name[:-4] + ".narrow.svg" for name in used}
        # The frames of the interactive figure are the only other pictures of the folder.
        for manifest in (ROOT / figures.OUT).glob("*.interactive.json"):
            data = json.loads(manifest.read_text(encoding="utf-8"))
            for step in data["steps"]:
                expected |= {file.name for file in interactive.variants(manifest.parent, step["frame"], data["languages"]).values()}
        self.assertEqual(expected, {p.name for p in (ROOT / figures.OUT).glob("*.svg")})

    def test_figures_are_static_accessible_vector_images(self):
        checks.figures_are_static_accessible_vector_images(self, figures.OUT)

    def test_no_figure_is_a_placeholder(self):
        # The circuit is the one of the previous lesson and is not repeated here.
        for path in sorted((ROOT / figures.OUT).glob("*.svg")):
            content = path.read_text(encoding="utf-8")
            self.assertFalse("Placeholder '" in content or "占位图" in content, path.name)

    def test_the_figures_show_what_the_lab_computes(self):
        d = lab.analyse()
        peak, rest = d["trajectory"]["first_voltage_peak"], d["resting_point"]

        def shown(name: str) -> str:
            return re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / name).read_text(encoding="utf-8"))

        trajectory = shown("v1-trajectory.svg")
        for string in (f(1e3 * v(peak["time"]), 2, "ms"), f(v(peak["current"]), 2, "A"), f(v(peak["voltage"]), 1, "V"), f(v(rest["current"]), 1, "A")):
            self.assertIn(string, trajectory)
        components = shown("v1-components.svg")
        self.assertIn(f(v(peak["current"]), 2, "A"), components)
        self.assertIn(f(v(peak["voltage"]), 1, "V"), components)
        field = shown("v1-field.svg")
        example = d["example_product"]
        self.assertIn(f"+{per_ms(example['rate'][0]):.1f} A/ms", field)
        self.assertIn(f"+{per_ms(example['rate'][1]):.1f} V/ms", field)
        self.assertIn(f"{1e6 * figures.ARROW_TIME:.0f} {MU}s", field)
        self.assertIn(f(v(rest["current"]), 1, "A"), shown("v1-rest.svg"))
        stepping = shown("v1-stepping.svg")
        for run in d["stepping"]["coarse"]:
            self.assertIn(f"{1e6 * v(run['step']):.0f} {MU}s: {v(run['highest_voltage']):.1f} V", stepping)
        self.assertIn(f"{v(peak['voltage']):.1f} V", stepping)
        # The curve of the key picture is the trajectory of the lab, point for point.
        content = (ROOT / figures.OUT / "v1-trajectory.svg").read_text(encoding="utf-8")
        longest = max(re.findall(r'<polyline points="([^"]+)"', content), key=len)
        self.assertEqual(len(longest.split()), lab.SAMPLES + 1)
        # The field figure draws one arrow or dot for every state of the lab's grid.
        content = (ROOT / figures.OUT / "v1-field.svg").read_text(encoding="utf-8")
        marks = content.count('class="secf" style="stroke:none"')
        self.assertEqual(marks, len(d["field"]))


class InteractiveFigure(unittest.TestCase):
    """The contract of docs/website-integration.md: frames beside the plain figure and one manifest."""

    def setUp(self):
        self.schema = json.loads((ROOT / interactive.SCHEMA_PATH).read_text(encoding="utf-8"))
        self.folder = ROOT / figures.OUT
        self.rows = lab.analyse()["against_load"]

    def expected(self, row: dict, language: str) -> tuple[str, str, str]:
        """Real parts, ringing frequency and time constants of a load, as the read-outs print them."""
        both, none, joiner = ("(both)", "none", "and") if language == "en" else ("（两个）", "无", "和")
        first, second = row["eigenvalues"]
        taus = [f"{1e3 * v(q):.2f}" for q in row["time_constants"]]
        if row["case"] == "overdamped":
            return (f"{f(per_ms(first['real']), 2)} {joiner} {f(per_ms(second['real']), 2)} /ms", none, f"{taus[0]} {joiner} {taus[1]} ms")
        ringing = f(v(row["ringing_frequency"]), 0, "Hz") if row["rings"] else none
        return f"{f(per_ms(first['real']), 2, '/ms')} {both}", ringing, f"{taus[0]} ms {both}"

    def test_the_figure_follows_the_contract(self):
        data = interactive.check(self.folder / "v1-eigenvalues.interactive.json", self.schema)
        self.assertEqual((data["parameter"]["kind"], data["parameter"]["id"], len(data["steps"])), ("range", "load", len(self.rows)))
        self.assertTrue(6 <= len(data["steps"]) <= 9)
        self.assertEqual(data["languages"], ["en", "zh-CN"])
        self.assertEqual(data["steps"][data["default"]]["frame"], data["figure"])  # the default step is the plain figure
        self.assertEqual(data["steps"][data["default"]]["number"], 4.8)
        for step in data["steps"]:
            self.assertLessEqual(len(step["readouts"]), interactive.MAX_READOUTS)
            self.assertRegex(step["alt"]["zh-CN"], r"[\u4e00-\u9fff]")
        # The lesson links one interactive figure, and links it as a plain figure.
        linked = [Path(target).name for _, target in checks.catalogue.IMAGE.findall(text())]
        self.assertEqual([name for name in linked if (self.folder / name.replace(".svg", ".interactive.json")).is_file()], ["v1-eigenvalues.svg"])
        for language, clause in (("en", "on the website the load can be changed"), ("zh-CN", "网站上可调")):
            self.assertIn(clause, text(SLUG, language))

    def test_every_frame_shows_what_the_lab_computes(self):
        data = json.loads((self.folder / "v1-eigenvalues.interactive.json").read_text(encoding="utf-8"))
        self.assertEqual([step["number"] for step in data["steps"]], [v(row["resistance"]) for row in self.rows])
        self.assertEqual([step["value"]["en"] for step in data["steps"]], [f"{load_text(v(row['resistance']))} Ω" for row in self.rows])
        # The steps hold the load of the lesson and the critically damped load of the RLC lab.
        self.assertEqual([row["case"] for row in self.rows], ["overdamped", "critically damped"] + ["underdamped"] * (len(self.rows) - 2))
        self.assertAlmostEqual(v(self.rows[1]["resistance"]), v(rlc.analyse()["damping"]["critical_resistance"]))
        for step, row in zip(data["steps"], self.rows):
            for language in ("en", "zh-CN"):
                self.assertEqual([r["value"][language] for r in step["readouts"]], list(self.expected(row, language)))
            self.assertEqual([r["label"]["en"] for r in step["readouts"]], ["Real parts", "Ringing frequency", "Time constants"])
            self.assertEqual([r["label"]["zh-CN"] for r in step["readouts"]], ["实部", "振荡频率", "时间常数"])
            first, second = row["eigenvalues"]
            real = f(per_ms(first["real"]), 2)
            taus = [f"{1e3 * v(q):.2f}" for q in row["time_constants"]]
            if row["rings"]:
                in_frame = [f"{real} ± j{per_ms(first['imaginary']):.2f} /ms", f"{taus[0]} ms", f(v(row["ringing_frequency"]), 0, "Hz")]
            elif row["case"] == "critically damped":
                in_frame = [f"{real} /ms", f"{taus[0]} ms"]
            else:
                in_frame = [real, f(per_ms(second["real"]), 2) + " /ms", taus[0], f"{taus[1]} ms"]
            for language in ("en", "zh-CN"):
                self.assertIn(real, step["alt"][language])
                self.assertIn(f"{v(row['resting_point']['current']):.2f} A", step["alt"][language])
            for name, file in interactive.variants(self.folder, step["frame"], data["languages"]).items():
                content = re.sub(r"<[^>]+>", "", file.read_text(encoding="utf-8"))
                for number in [f"{load_text(v(row['resistance']))} Ω"] + in_frame:
                    self.assertIn(number, content, f"{file.name} does not show {number}")
                if not row["rings"]:
                    self.assertTrue("no ringing" in content or "不振荡" in content, file.name)
        # The plain figure is the frame of the load of the lesson.
        plain = re.sub(r"<[^>]+>", "", (self.folder / "v1-eigenvalues.svg").read_text(encoding="utf-8"))
        eigen = lab.analyse()["eigen"]
        for number in (f(per_ms(eigen["eigenvalues"][0]["real"]), 2), f(1e3 * v(eigen["envelope_time_constant"]), 2, "ms"),
                       f(v(eigen["ringing_frequency"]), 0, "Hz"), f(per_ms(eigen["natural_angular_frequency"]), 3, "rad/ms")):
            self.assertIn(number, plain)

    def test_the_marks_of_a_frame_stand_where_the_lab_puts_them(self):
        data = json.loads((self.folder / "v1-eigenvalues.interactive.json").read_text(encoding="utf-8"))
        polylines, dots = set(), set()
        for step, row in zip(data["steps"], self.rows):
            content = (self.folder / f"{step['frame']}.svg").read_text(encoding="utf-8")
            longest = max(re.findall(r'<polyline points="([^"]+)"', content), key=len)
            self.assertEqual(len(longest.split()), lab.SAMPLES + 1)
            polylines.add(longest)
            marks = re.findall(r'<circle cx="([0-9.]+)" cy="([0-9.]+)" r="[0-9.]+" class="s2f" style="stroke:#ffffff', content)
            self.assertEqual(len(marks), 2)
            # Two eigenvalues: mirror images in the real axis, on one spot when the load is critical, side by side when real.
            (x1, y1), (x2, y2) = ((float(a), float(b)) for a, b in marks)
            if row["rings"]:
                self.assertEqual(x1, x2)
                self.assertLess(y1, y2)
            elif row["case"] == "critically damped":
                self.assertEqual((x1, y1), (x2, y2))
            else:
                self.assertEqual(y1, y2)
                self.assertGreater(x1, x2)
            dots.add((x1, y1, x2, y2))
        self.assertEqual(len(polylines), len(data["steps"]))
        self.assertEqual(len(dots), len(data["steps"]))


class Registration(unittest.TestCase):
    def test_the_lesson_is_registered_in_the_picture_first_form(self):
        lessons = {row["slug"]: row for row in checks.catalogue.build()[checks.catalogue.LESSONS_OUT]["lessons"]}
        for suffix, language in (("", "en"), ("-zh", "zh-CN")):
            row = lessons[SLUG + suffix]
            self.assertEqual((row["format"], row["language"], row["module"], row["track"]), ("aipe-lesson-v3", language, "f.linear-algebra", "mathematics"))
            self.assertEqual(row["labs"], ["labs/foundations/state_space.py"])
            self.assertEqual(row["status"], "draft")
            self.assertEqual(row["level"], "undergraduate")
            self.assertEqual(row["translations"], {"en": SLUG, "zh-CN": SLUG + "-zh"})
            self.assertEqual(row["prerequisites"], ["rlc-circuits-and-resonance" + suffix])
            self.assertEqual(row["next"], ["transfer-functions-and-bode-plots" + suffix])
            self.assertEqual(row["academic_references"], ["mit-18-06sc-2011"])
        self.assertEqual(lessons[SLUG + "-zh"]["translation_status"], "machine-translation")
        self.assertEqual(lessons[SLUG]["sources_verification"], "not-verified-online")
        self.assertEqual(lessons[SLUG + "-zh"]["sources_verification"], "not-verified-online")

    def test_the_lesson_says_what_kind_of_result_it_gives(self):
        self.assertIn("not a measurement", text())
        self.assertIn("不是测量值", text(SLUG, "zh-CN"))

    def test_lessons_that_are_not_written_are_named_without_a_link(self):
        for language, names in (("en", ("planned lesson on the numerical integration of circuit equations",
                                        "planned lesson on averaging and the small-signal model of the buck converter")),
                                ("zh-CN", ("计划中“电路方程的数值积分”一课", "计划中“平均法与 Buck 变换器的小信号模型”一课"))):
            body = text(SLUG, language)
            for name in names:
                self.assertIn(name, body)
            for slug in ("numerical-integration-of-circuit-equations", "averaging-and-the-buck-small-signal-model"):
                self.assertNotIn(slug, body)
            tail = ".md" if language == "en" else ".zh-CN.md"
            self.assertIn("../signals/transfer-functions-and-bode-plots" + tail, body)
            self.assertIn("../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop" + tail, body)
            self.assertIn("No AIPE tool is needed for this lesson." if language == "en" else "本课不需要任何 AIPE 工具。", body)

    def test_what_the_lesson_says_about_other_parts_of_the_course_is_so(self):
        # The dq lesson turns a pair into rotating axes with two equations; the buck lab integrates two state equations.
        dq = (ROOT / DQ).read_text(encoding="utf-8")
        self.assertIn(r"x_d = x_\alpha\cos\theta + x_\beta\sin\theta, \qquad x_q = -x_\alpha\sin\theta + x_\beta\cos\theta", dq)
        buck = " ".join((ROOT / BUCK_LAB).read_text(encoding="utf-8").split())
        self.assertIn("integrates the two state equations of a buck converter one switching interval at a time", buck)
        self.assertIn("`labs/power-electronics/buck_switching.py` integrates the two state equations of a buck converter one switching interval at a time", text())
        # The Bode lesson writes the denominator whose zeros the lab compares with the eigenvalues.
        bode = (ROOT / "curriculum/foundations/signals/transfer-functions-and-bode-plots.md").read_text(encoding="utf-8")
        self.assertIn("poles", bode)


if __name__ == "__main__":
    unittest.main()
