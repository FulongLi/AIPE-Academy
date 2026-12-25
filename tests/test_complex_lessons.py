"""The picture-first lesson on complex numbers: every number taught is computed by its lab, the statements the lesson
makes about those numbers hold, the English and Chinese editions are in step, the figures are current, safe to serve
and referenced, and the interactive figure of the turning arrow follows its contract frame by frame."""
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

import complex_numbers as lab  # noqa: E402
import phasors_ac_power as phasor_lab  # noqa: E402
import build_complex_figures as figures  # noqa: E402
import interactive_figures as interactive  # noqa: E402
import visual_lesson_checks as checks  # noqa: E402

f = checks.f
DEG = "\u00b0"
SLUG = "complex-numbers-for-ac-circuits"
FOLDER = "curriculum/foundations/circuits"
LESSONS = (SLUG,)
# What the lesson states and does not compute: the half turn between an arrow and the opposite arrow.
GIVEN = {SLUG: ["180"]}
INTERACTIVE = "k1-rotating"


def text(slug: str, language: str = "en") -> str:
    return (ROOT / FOLDER / f"{slug}{'.zh-CN' if language == 'zh-CN' else ''}.md").read_text(encoding="utf-8")


def v(quantity: dict) -> float:
    return quantity["value"]


def parts(form: dict, digits: int, unit: str = "") -> str:
    """A number in rectangular form as the lesson prints it: (50.0 + j 86.6) V, or 2.15 − j 2.00 without a unit."""
    a, b = v(form["rectangular"]["horizontal"]), v(form["rectangular"]["vertical"])
    body = f"{f(a, digits)} {'+' if b >= 0 else checks.MINUS} j {f(abs(b), digits)}"
    return f"({body}) {unit}" if unit else body


def polar(form: dict) -> tuple[float, float]:
    return v(form["polar"]["magnitude"]), v(form["polar"]["angle"])


def quoted_numbers() -> dict[str, list[str]]:
    """What the lab computes now, formatted as the lesson prints it. The lesson quotes some of these and the lab
    prints them all; no other computed number may appear in the lesson."""
    d = lab.analyse()
    (a_len, _), (b_len, b_angle), (sum_len, sum_angle) = polar(d["first"]), polar(d["second"]), polar(d["sum"])
    turned, quotient, q, u = d["turned"]["by_j"], d["quotient"], d["quadrant"], d["unit_arrow"]
    row = next(r for r in d["against_angle"] if v(r["angle"]) == figures.DEFAULT_ANGLE)
    return {SLUG: [
        f(v(d["inputs"]["line_voltage_rms"]), 0, "V"), f(a_len, 1, "V"), f(b_len, 0, "V"), f(b_angle, 0) + DEG,
        parts(d["second"], 1, "V"), parts(d["sum"], 1, "V"), f(sum_len, 0, "V"), f(sum_angle, 1) + DEG,
        f(v(d["sum"]["plain_sum_of_the_magnitudes"]), 1, "V"),
        f(v(turned["angle_added"]), 0) + DEG, f(polar(turned)[1], 0) + DEG, parts(turned, 1, "V"),
        f(polar(quotient)[0], 2), f(polar(quotient)[1], 1) + DEG, parts(quotient, 2),
        f(v(q["arctangent_of_the_ratio"]), 1) + DEG, f(v(q["angle"]), 1) + DEG,
        f(v(u["angle_in_radians"]), 3, "rad"), f"{f(v(u['cosine']), 3)} + j {f(v(u['sine']), 3)}",
        f(v(d["rotating"]["peak"]), 1, "V"), f(v(d["inputs"]["frequency"]), 0, "Hz"), f(1e3 * v(row["time"]), 2, "ms"),
        f(v(row["horizontal"]), 1, "V"), f(lab.ANGLES[1] - lab.ANGLES[0], 0) + DEG,
    ]}


class WorkedExampleNumbers(unittest.TestCase):
    def test_every_number_taught_is_what_the_lab_computes(self):
        checks.numbers_come_from_the_lab(self, text, quoted_numbers(), GIVEN)

    def test_the_numbers_are_printed_as_the_lesson_shows_them(self):
        strings = quoted_numbers()[SLUG]
        for wanted in ("400 V", "230.9 V", "100 V", "60°", "(50.0 + j 86.6) V", "(280.9 + j 86.6) V", "294 V", "17.1°", "330.9 V", "90°", "150°",
                       "(−86.6 + j 50.0) V", "2.94", "−42.9°", "2.15 − j 2.00", "−53.1°", "126.9°", "1.047 rad", "0.500 + j 0.866",
                       "326.6 V", "50 Hz", "3.33 ms", "163.3 V", "30°"):
            self.assertIn(wanted, strings)
            for language in ("en", "zh-CN"):
                self.assertIn(wanted, text(SLUG, language), f"{language}: {wanted}")

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        (a_len, _), (b_len, b_angle), (sum_len, sum_angle) = polar(d["first"]), polar(d["second"]), polar(d["sum"])
        # The first voltage is the phase voltage of the 400 V system; the sum is shorter than the two lengths together.
        self.assertAlmostEqual(a_len, 400.0 / math.sqrt(3.0))
        self.assertLess(sum_len, v(d["sum"]["plain_sum_of_the_magnitudes"]))
        self.assertAlmostEqual(v(d["sum"]["plain_sum_of_the_magnitudes"]), a_len + b_len)
        # Times j: the same length, 90 degrees further; twice: the opposite arrow.
        t_len, t_angle = polar(d["turned"]["by_j"])
        self.assertAlmostEqual(t_len, b_len)
        self.assertAlmostEqual(t_angle - b_angle, 90.0)
        for part in ("horizontal", "vertical"):
            self.assertAlmostEqual(v(d["turned"]["by_j_twice"]["rectangular"][part]), -v(d["second"]["rectangular"][part]))
        # In rectangular form the two parts change places and one changes sign.
        self.assertAlmostEqual(v(d["turned"]["by_j"]["rectangular"]["horizontal"]), -v(d["second"]["rectangular"]["vertical"]))
        self.assertAlmostEqual(v(d["turned"]["by_j"]["rectangular"]["vertical"]), v(d["second"]["rectangular"]["horizontal"]))
        # Dividing: lengths divide, angles subtract.
        q_len, q_angle = polar(d["quotient"])
        self.assertAlmostEqual(q_len, sum_len / b_len)
        self.assertAlmostEqual(q_angle, sum_angle - b_angle)
        # The steps of the worked example, redone with the rounded numbers a reader has, give the printed results.
        self.assertEqual(f(math.hypot(280.9, 86.6), 0), f(sum_len, 0))
        self.assertEqual(f(math.degrees(math.atan2(86.6, 280.9)), 1), f(sum_angle, 1))
        self.assertEqual(f(294 / 100, 2), f(q_len, 2))
        self.assertEqual(f(17.1 - 60, 1), f(q_angle, 1))
        # The arctangent of the ratio is half a turn away from the angle of the arrow.
        self.assertAlmostEqual(v(d["quadrant"]["angle"]) - v(d["quadrant"]["arctangent_of_the_ratio"]), float(GIVEN[SLUG][0]))
        # A number times its conjugate is its magnitude squared.
        self.assertAlmostEqual(v(d["conjugate"]["second_times_its_conjugate"]["horizontal"]), b_len ** 2)
        self.assertAlmostEqual(v(d["conjugate"]["second_times_its_conjugate"]["vertical"]), 0.0)
        # The series arrives at the unit arrow, and the second voltage is 100 V times that arrow.
        u = d["unit_arrow"]
        self.assertLess(v(u["partial_sums"][-1]["distance_from_the_arrow"]), 1e-6)
        self.assertAlmostEqual(v(d["second"]["rectangular"]["horizontal"]), b_len * v(u["cosine"]))
        self.assertAlmostEqual(v(d["second"]["rectangular"]["vertical"]), b_len * v(u["sine"]))
        # The turning arrow is as long as the peak of the first voltage; its vertical part is the same wave 90 degrees behind.
        rows = d["against_angle"]
        self.assertAlmostEqual(v(d["rotating"]["peak"]), math.sqrt(2.0) * a_len)
        for k, row in enumerate(rows):
            self.assertAlmostEqual(v(row["vertical"]), v(rows[(k - 3) % 12]["horizontal"]), places=9)

    def test_self_check_answers(self):
        current = (5 * math.cos(math.radians(-36.9)), 5 * math.sin(math.radians(-36.9)))
        d = lab.analyse(second_magnitude=12.6, second_angle=64.2)
        answers = [
            f(current[0], 1, "A"), f(current[1], 1, "A"), f"({f(current[0], 1)} − j {f(-current[1], 1)}) A", f"({f(current[0], 1)} + j {f(-current[1], 1)}) A",
            f(math.hypot(6, 8), 0), f(math.degrees(math.atan(-8 / -6)), 1) + DEG, f(math.degrees(math.atan2(-8, -6)), 1) + DEG,
            parts(d["second"], 2, "V"), parts(d["sum"], 2, "V"), f(polar(d["sum"])[0], 1, "V"), f(polar(d["sum"])[1], 1) + DEG,
            f(2 * 3, 0), f(30 + 45, 0) + DEG, f(2 / 3, 3), f(30 - 45, 0) + DEG, f(0 - 90, 0) + DEG,
            f(1e3 / 50, 0, "ms"), f(1e3 / 50 * 45 / 360, 1, "ms"), f(1e3 / 50 * 90 / 360, 0, "ms"),
            f(325 * math.cos(math.radians(45)), 1, "V"), f(abs(325 * math.cos(math.radians(90))), 0, "V"),
        ]
        self.assertEqual(answers[:4], ["4.0 A", "−3.0 A", "(4.0 − j 3.0) A", "(4.0 + j 3.0) A"])
        self.assertEqual(answers[7:11], ["(5.48 + j 11.34) V", "(236.42 + j 11.34) V", "236.7 V", "2.7°"])
        for language in ("en", "zh-CN"):
            # The question gives the first voltage with the two decimals that the parts of the answer are added from.
            self.assertIn(f(polar(d["first"])[0], 2, "V"), text(SLUG, language).partition("<details>")[0])
            self.assertEqual(f(float(f(polar(d["first"])[0], 2)) + float(f(v(d["second"]["rectangular"]["horizontal"]), 2)), 2), "236.42")
            body = text(SLUG, language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"{language}: the answers do not hold {string!r}")

    def test_the_lesson_leads_to_the_phasors_of_the_next_one(self):
        # The third self-check question adds the two voltages that the lesson on phasors adds in its worked example.
        phasors = phasor_lab.analyse()
        d = lab.analyse(second_magnitude=12.6, second_angle=64.2)
        self.assertAlmostEqual(polar(d["first"])[0], v(phasors["phase"]["voltage_rms"]))
        self.assertAlmostEqual(v(d["rotating"]["peak"]), v(phasors["phase"]["voltage_peak"]))
        self.assertEqual(f(polar(d["second"])[0], 1, "V"), f(v(phasors["inductor"]["voltage_rms"]), 1, "V"))
        self.assertEqual(f(polar(d["sum"])[0], 1, "V"), f(v(phasors["sending_end"]["voltage_rms"]), 1, "V"))
        for language in ("en", "zh-CN"):
            self.assertIn(f(v(phasors["sending_end"]["voltage_rms"]), 1, "V"), text("phasors-impedance-and-ac-power", language))


class EditionsInStep(unittest.TestCase):
    def test_english_and_chinese_have_the_same_structure_and_numbers(self):
        checks.editions_in_step(self, text, LESSONS)

    def test_figures_follow_the_language(self):
        checks.figures_follow_the_language(self, text, LESSONS)


class FigureTests(unittest.TestCase):
    def test_committed_figures_are_what_the_script_draws(self):
        outputs = figures.build()
        for relative, content in outputs.items():
            self.assertEqual((ROOT / relative).read_text(encoding="utf-8"), content, f"{relative} is stale: run scripts/build_complex_figures.py")
        self.assertEqual({p.name for p in (ROOT / figures.OUT).iterdir()}, {Path(r).name for r in outputs})

    def test_every_figure_is_used_and_every_use_exists(self):
        used = set()
        for language in ("en", "zh-CN"):
            used |= {Path(target).name for _, target in checks.catalogue.IMAGE.findall(text(SLUG, language))}
        expected = used | {name[:-4] + ".narrow.svg" for name in used}
        self.assertEqual(len(used), 2 * (len(figures.FIGURES) + len(figures.INTERACTIVE)))
        # The frames of the interactive figure are the only other pictures of the folder.
        for manifest in (ROOT / figures.OUT).glob("*.interactive.json"):
            data = json.loads(manifest.read_text(encoding="utf-8"))
            for step in data["steps"]:
                expected |= {file.name for file in interactive.variants(manifest.parent, step["frame"], data["languages"]).values()}
        self.assertEqual(expected, {p.name for p in (ROOT / figures.OUT).glob("*.svg")})

    def test_figures_are_static_accessible_vector_images(self):
        checks.figures_are_static_accessible_vector_images(self, figures.OUT)

    def test_the_figures_show_what_the_lab_computes(self):
        shown = {
            "k1-arrow": ["100 V", "60°", "50.0 V", "86.6 V"],
            "k1-quadrants": ["53.1°", "126.9°", "−53.1°"],
            "k1-adding": ["230.9 V", "50.0 V", "86.6 V", "294 V", "17.1°", "330.9 V"],
            "k1-multiplying": ["100 V", "60°", "150°", "−120°", "90°"],
            "k1-unit-arrow": ["cos 60° = 0.500", "sin 60° = 0.866", "1.047 rad"],
        }
        strings = set(quoted_numbers()[SLUG])
        for name, wanted in shown.items():
            for suffix in (".svg", ".narrow.svg", ".zh-CN.svg", ".zh-CN.narrow.svg"):
                content = re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / (name + suffix)).read_text(encoding="utf-8"))
                for string in wanted:
                    self.assertIn(string, content, f"{name}{suffix} does not show {string}")
        # What the figures show beyond the lesson's own strings is computed here from the lab.
        d = lab.analyse()
        self.assertEqual(f(polar(d["turned"]["by_j_twice"])[1], 0) + DEG, "−120°")
        self.assertEqual(f(v(d["quadrant"]["mirror_number_angle"]), 1) + DEG, "53.1°")
        self.assertTrue({"230.9 V", "294 V", "17.1°", "330.9 V", "126.9°", "−53.1°", "1.047 rad"} <= strings)


class InteractiveFigure(unittest.TestCase):
    """The contract of docs/website-integration.md: frames beside the plain figure and one manifest."""

    def setUp(self):
        self.schema = json.loads((ROOT / interactive.SCHEMA_PATH).read_text(encoding="utf-8"))
        self.folder = ROOT / figures.OUT
        self.manifest = json.loads((self.folder / f"{INTERACTIVE}.interactive.json").read_text(encoding="utf-8"))

    def test_the_figure_follows_the_contract(self):
        checked = interactive.check(self.folder / f"{INTERACTIVE}.interactive.json", self.schema)
        self.assertEqual(checked["figure"], INTERACTIVE)
        data = self.manifest
        self.assertEqual(data["languages"], ["en", "zh-CN"])
        self.assertEqual((data["parameter"]["id"], data["parameter"]["kind"]), ("angle", "range"))
        self.assertEqual(len(data["steps"]), 12)
        self.assertLessEqual(len(data["steps"]), interactive.MAX_STEPS)
        self.assertEqual(data["steps"][data["default"]]["frame"], INTERACTIVE)
        self.assertEqual(data["steps"][data["default"]]["number"], figures.DEFAULT_ANGLE)
        for step in data["steps"]:
            self.assertEqual(len(step["readouts"]), interactive.MAX_READOUTS)
        # The lesson links one interactive figure, and links it as a plain figure; its caption says it can be changed.
        linked = [Path(target).name for _, target in checks.catalogue.IMAGE.findall(text(SLUG))]
        self.assertEqual([name for name in linked if (self.folder / name.replace(".svg", ".interactive.json")).is_file()], [f"{INTERACTIVE}.svg"])
        self.assertIn("on the website the angle can be changed", text(SLUG))
        self.assertIn("网站上可调", text(SLUG, "zh-CN"))

    def test_every_frame_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows = d["against_angle"]
        steps = self.manifest["steps"]
        self.assertEqual([step["number"] for step in steps], [v(row["angle"]) for row in rows])
        self.assertEqual([step["value"]["en"] for step in steps], [f(v(row["angle"]), 0) + DEG for row in rows])
        peak = f(v(d["rotating"]["peak"]), 1, "V")
        seen = set()
        for step, row in zip(steps, rows):
            wanted = [f(v(row["angle"]), 0) + DEG, f(1e3 * v(row["time"]), 2, "ms"), f(v(row["horizontal"]), 1, "V")]
            self.assertEqual([r["value"]["en"] for r in step["readouts"]], wanted)
            self.assertEqual([r["value"]["zh-CN"] for r in step["readouts"]], wanted)
            self.assertEqual([r["label"]["en"] for r in step["readouts"]], ["Angle", "Time", "Horizontal part"])
            for language in ("en", "zh-CN"):
                self.assertIn(wanted[1], step["alt"][language])
                self.assertIn(wanted[2], step["alt"][language])
                self.assertLessEqual(len(step["alt"][language]), 240)
            for file in interactive.variants(self.folder, step["frame"], self.manifest["languages"]).values():
                content = re.sub(r"<[^>]+>", "", file.read_text(encoding="utf-8"))
                for string in (f"= {wanted[0]}", f"= {wanted[1]}", f"= {wanted[2]}", peak):
                    self.assertIn(string, content, f"{file.name} does not show {string}")
                seen.add(file.name)
        self.assertEqual(len(seen), 4 * 12)
        # No value is printed with a signed zero, and the values of opposite angles are opposite.
        self.assertFalse(any("−0.0" in r["value"]["en"] for step in steps for r in step["readouts"]))
        for k in range(6):
            self.assertAlmostEqual(v(rows[k]["horizontal"]), -v(rows[k + 6]["horizontal"]), places=9)

    def test_all_frames_of_an_edition_have_one_canvas(self):
        for language in ("en", "zh-CN"):
            for edition in ("wide", "narrow"):
                boxes = set()
                for step in self.manifest["steps"]:
                    file = interactive.variants(self.folder, step["frame"], self.manifest["languages"])[(language, edition)]
                    boxes.add(re.search(r'viewBox="([^"]+)"', file.read_text(encoding="utf-8")).group(1))
                self.assertEqual(len(boxes), 1, f"{language} {edition}: {boxes}")


class Registration(unittest.TestCase):
    def setUp(self):
        self.lessons = {row["slug"]: row for row in checks.catalogue.build()[checks.catalogue.LESSONS_OUT]["lessons"]}

    def test_the_lesson_is_registered_in_the_picture_first_form(self):
        for suffix, language in (("", "en"), ("-zh", "zh-CN")):
            row = self.lessons[SLUG + suffix]
            self.assertEqual((row["format"], row["language"], row["module"], row["level"]), ("aipe-lesson-v3", language, "f.ac", "beginner"))
            self.assertEqual(row["labs"], ["labs/foundations/complex_numbers.py"])
            self.assertEqual(row["status"], "draft")
            self.assertEqual(row["translations"], {"en": SLUG, "zh-CN": SLUG + "-zh"})
            self.assertEqual(row["sources_verification"], "not-verified-online")
        self.assertEqual(self.lessons[SLUG]["translation_status"], "original")
        self.assertEqual(self.lessons[SLUG + "-zh"]["translation_status"], "machine-translation")

    def test_the_lesson_stands_between_the_waveforms_and_the_phasors(self):
        before, after = "periodic-waveforms-average-rms-and-harmonics", "phasors-impedance-and-ac-power"
        for suffix in ("", "-zh"):
            row = self.lessons[SLUG + suffix]
            self.assertEqual(row["prerequisites"], [before + suffix])
            self.assertEqual(row["next"], [after + suffix])
            self.assertIn(SLUG + suffix, self.lessons[after + suffix]["prerequisites"])
        for language, name in (("en", ".md"), ("zh-CN", ".zh-CN.md")):
            last = text(SLUG, language).strip().splitlines()[-1]
            self.assertIn(f"({before}{name})", last)
            self.assertIn(f"({after}{name})", last)

    def test_the_lesson_says_what_kind_of_result_it_gives(self):
        self.assertIn("not a measurement", text(SLUG))
        self.assertIn("不是测量值", text(SLUG, "zh-CN"))

    def test_the_cited_courses_are_in_the_reference_catalogue(self):
        courses = {c["id"]: c for c in json.loads((ROOT / "references/mit-ocw-catalogue.json").read_text(encoding="utf-8"))["courses"]}
        for reference in self.lessons[SLUG]["academic_references"]:
            course = courses[reference]
            line = f"MIT {course['course_number']} — {course['title']} ({course['term']}), {course['url']}"
            for language in ("en", "zh-CN"):
                self.assertIn(line, text(SLUG, language))


if __name__ == "__main__":
    unittest.main()
