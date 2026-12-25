"""The two Foundations lessons on fields and magnetic circuits: every number taught is computed by its lab, the
statements the lessons make about those numbers hold, the English and Chinese editions are in step, the figures are
current, safe to serve and referenced, and the two interactive figures show what the labs compute."""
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

import fields_and_induction as fields_lab  # noqa: E402
import magnetic_circuits as magnetic_lab  # noqa: E402
import build_field_figures as figures  # noqa: E402
import interactive_figures as interactive  # noqa: E402
import visual_lesson_checks as checks  # noqa: E402

f = checks.f
MU = "\u03bc"
PM = "\u00b1"
MU_0 = 4e-7 * math.pi
FOLDER = "curriculum/foundations/electromagnetism"
LESSONS = ("fields-flux-and-induction", "magnetic-circuits-and-inductance")
MODULES = dict(zip(LESSONS, ("f.electromagnetism", "f.magnetism")))
TRACKS = dict(zip(LESSONS, ("physics", "magnetism-and-measurement")))
FIELDS, MAGNETIC = LESSONS
# What a lesson states and does not compute. Everything else a lesson teaches with must be a value of quoted_numbers().
GIVEN = dict(zip(LESSONS, ([], [])))


def text(slug: str, language: str = "en") -> str:
    return (ROOT / FOLDER / f"{slug}{'.zh-CN' if language == 'zh-CN' else ''}.md").read_text(encoding="utf-8")


def v(quantity: dict) -> float:
    return quantity["value"]


def quoted_numbers() -> dict[str, list[str]]:
    """For each lesson: what its lab computes now, formatted as the lessons print it."""
    d = fields_lab.analyse()
    i, core, at, w = d["inputs"], d["core"], d["core"]["at_the_average_current"], d["two_windings"]
    lesson_1 = [
        f(1e6 * v(i["inductance"]), 0, MU + "H"), f(v(i["voltage"]), 0, "V"), f(1e6 * v(i["half_period"]), 0, MU + "s"),
        f(v(i["current"]), 1, "A"), f(v(i["turns"]), 0), f(1e6 * v(i["area"]), 0, "mm²"), f(1e3 * v(i["path_length"]), 0, "mm"),
        f(v(i["plate_voltage"]), 0, "V"), f(1e6 * v(i["thickness"]), 0, MU + "m"), f(v(i["strength"]) / 1e6, 0, "V/" + MU + "m"),
        f(v(d["electric_field"]["field"]) / 1e6, 0, "V/" + MU + "m"),
        f(1e6 * v(d["flux_linkage"]["swing"]), 0, MU + "V·s"),
        f(1e6 * v(core["permeability_of_free_space"]), 3, MU + "H/m"), f(v(core["relative_permeability"]), 0),
        f(v(at["field_strength"]), 0, "A/m"), f(v(at["flux_density"]), 3, "T"), f(1e3 * v(at["flux_density_in_air"]), 2, "mT"),
        f(1e6 * v(core["swing"]["flux"]), 0, MU + "Wb"), f(1e3 * v(core["swing"]["flux_density"]), 0, "mT"), f(v(core["swing"]["current"]), 1, "A"),
        f(1e6 * v(d["energy"]["from_the_inductance"]), 0, MU + "J"), f(v(w["volts_per_turn"]), 1, "V"),
    ]
    m = magnetic_lab.analyse()
    j, design, s = m["inputs"], m["design"], m["saturation"]
    stop = s["under_constant_voltage"]["stop"]
    lesson_2 = [
        f(1e6 * v(j["inductance"]), 0, MU + "H"), f(v(design["peak_current"]), 1, "A"), f(1e6 * v(j["area"]), 0, "mm²"),
        f(1e3 * v(j["path_length"]), 0, "mm"), f(v(j["relative_permeability"]), 0), f(v(j["saturation_flux_density"]), 2, "T"),
        f(v(j["voltage"]), 0, "V"), f(v(design["least_turns"]), 1), f(v(design["turns"]), 0),
        f(v(design["reluctance_needed"]) / 1e6, 2, "MA/Wb"), f(v(design["core_reluctance"]) / 1e6, 2, "MA/Wb"),
        f(v(design["gap_reluctance"]) / 1e6, 2, "MA/Wb"), f(1e3 * v(design["gap_length"]), 2, "mm"),
        f(v(design["peak_flux_density"]), 2, "T"), f(100 * v(m["energy"]["share_in_the_gap"]), 0, "%"),
        f(1e6 * v(design["without_a_gap"]["inductance"]), 0, MU + "H"), f(v(design["without_a_gap"]["current_at_saturation"]), 2, "A"),
        f(1e6 * v(s["at_the_peak_current"]["inductance"]), 0, MU + "H"), f(1e6 * v(s["inductance_halved"]["inductance"]), 0, MU + "H"),
        f(v(s["inductance_halved"]["current"]), 2, "A"), f(1e6 * v(s["saturated_inductance"]), 1, MU + "H"),
        f(v(stop["current"]), 0, "A"), f(v(stop["linear_current"]), 1, "A"),
    ]
    return dict(zip(LESSONS, (lesson_1, lesson_2)))


class WorkedExampleNumbers(unittest.TestCase):
    def test_every_number_taught_is_what_the_lab_computes(self):
        checks.numbers_come_from_the_lab(self, text, quoted_numbers(), GIVEN)

    def test_statements_about_the_numbers_hold(self):
        d = fields_lab.analyse()
        # Lesson 1: the volt-seconds are the flux linkage; the ripple is that of the converter; one weber is one volt-second.
        self.assertAlmostEqual(v(d["flux_linkage"]["swing"]), v(d["inputs"]["turns"]) * v(d["core"]["swing"]["flux"]))
        self.assertAlmostEqual(v(d["core"]["swing"]["current"]), 0.4)
        self.assertAlmostEqual(v(d["energy"]["from_the_inductance"]), v(d["energy"]["in_the_field_of_the_core"]))
        self.assertTrue(d["electric_field"]["withstands"])
        # The ring has the inductance N^2 mu A / l, and the core gives hundreds of times the flux density of air.
        i, core = d["inputs"], d["core"]
        self.assertAlmostEqual(v(i["turns"]) ** 2 * v(core["permeability"]) * v(i["area"]) / v(i["path_length"]), v(i["inductance"]))
        self.assertGreater(v(core["relative_permeability"]), 100.0)
        # The voltages of the two windings have no average: the positive and the negative volt-seconds cancel.
        self.assertAlmostEqual(v(d["flux_linkage"]["positive_volt_seconds"]) + v(d["flux_linkage"]["negative_volt_seconds"]), 0.0)
        m = magnetic_lab.analyse()
        design, s = m["design"], m["saturation"]
        # Lesson 2: the peak current is that of the converter; 30 turns are above the least number; the gap dominates.
        self.assertAlmostEqual(v(design["peak_current"]), 2.5 + 0.4 / 2)
        self.assertGreater(v(design["turns"]), v(design["least_turns"]))
        self.assertGreater(v(design["gap_to_core_reluctance"]), 8.0)
        self.assertAlmostEqual(v(m["energy"]["share_in_the_gap"]), v(design["gap_share_of_the_reluctance"]))
        self.assertTrue(design["below_saturation"])
        # The inductor of the first lesson and the one designed here are the same 150 uH with the same ripple.
        self.assertEqual(v(m["inputs"]["inductance"]), v(d["inputs"]["inductance"]))
        self.assertAlmostEqual(v(m["inputs"]["ripple"]), v(d["core"]["swing"]["current"]))
        # Saturation: the inductance sags, is halved above the peak current, and ends as that of the winding in air.
        self.assertLess(v(s["at_the_peak_current"]["inductance"]), v(m["inputs"]["inductance"]))
        self.assertGreater(v(s["inductance_halved"]["current"]), v(design["peak_current"]))
        self.assertLess(v(s["saturated_inductance"]), 0.01 * v(m["inputs"]["inductance"]))
        self.assertAlmostEqual(v(s["under_constant_voltage"]["stop"]["stepped_current"]), v(s["under_constant_voltage"]["stop"]["current"]), delta=1e-3)
        # What "Try it" asks to predict: with 24 turns the gap is shorter and little margin is left.
        fewer = magnetic_lab.analyse(turns=24)["design"]
        self.assertLess(v(fewer["gap_length"]), v(design["gap_length"]))
        self.assertLess(v(fewer["margin_to_saturation"]), 0.02)

    def test_self_check_answers(self):
        answers = {
            FIELDS: [f(400 / 5, 0, "V/" + MU + "m"), f(50 * 0.2 / 0.08, 0, "A/m"), f(1e6 * 0.25 * 80e-6, 0, MU + "Wb"),
                     f(40 * 20, 0, MU + "V·s"), f(24 * 4, 0, MU + "V·s"), f(96 / 12, 0, MU + "Wb"), f(8e-6 / 80e-6, 1, "T"),
                     PM + f(48 * 25 / 100, 0, "V")],
            MAGNETIC: [f(0.06 / (1500 * MU_0 * 40e-6) / 1e6, 2, "MA/Wb"), f(0.5e-3 / (MU_0 * 40e-6) / 1e6, 2, "MA/Wb"),
                       f(1e6 * 20 ** 2 / 4e6, 0, MU + "H"), f(100e-6 * 3 / (20 * 40e-6), 3, "T"), f(100e-6 * 3 / (25 * 40e-6), 2, "T"),
                       f(1e6 * MU_0, 3, MU + "H/m")],
        }
        self.assertGreater(0.5e-3 / (MU_0 * 40e-6) / (0.06 / (1500 * MU_0 * 40e-6)), 12.0)
        for slug, strings in answers.items():
            for language in ("en", "zh-CN"):
                body = text(slug, language).partition("<details>")[2]
                for string in strings:
                    self.assertIn(string, body, f"{slug} ({language}): the answers do not hold {string!r}")


class EditionsInStep(unittest.TestCase):
    def test_english_and_chinese_have_the_same_structure_and_numbers(self):
        checks.editions_in_step(self, text, LESSONS, least_delimiters=10)

    def test_figures_follow_the_language(self):
        checks.figures_follow_the_language(self, text, LESSONS)


class FigureTests(unittest.TestCase):
    def test_committed_figures_are_what_the_script_draws(self):
        outputs = figures.build()
        for relative, content in outputs.items():
            self.assertEqual((ROOT / relative).read_text(encoding="utf-8"), content, f"{relative} is stale: run scripts/build_field_figures.py")
        self.assertEqual({p.name for p in (ROOT / figures.OUT).iterdir()}, {Path(r).name for r in outputs})

    def test_every_figure_is_used_and_every_use_exists(self):
        used = set()
        for slug in LESSONS:
            for language in ("en", "zh-CN"):
                used |= {Path(target).name for _, target in checks.catalogue.IMAGE.findall(text(slug, language))}
        expected = used | {name[:-4] + ".narrow.svg" for name in used}
        # The frames of the interactive figures are the only other pictures of the folder.
        for manifest in (ROOT / figures.OUT).glob("*.interactive.json"):
            data = json.loads(manifest.read_text(encoding="utf-8"))
            for step in data["steps"]:
                expected |= {file.name for file in interactive.variants(manifest.parent, step["frame"], data["languages"]).values()}
        self.assertEqual(expected, {p.name for p in (ROOT / figures.OUT).glob("*.svg")})

    def test_figures_are_static_accessible_vector_images(self):
        checks.figures_are_static_accessible_vector_images(self, figures.OUT)

    def test_no_schematic_is_drawn_by_hand(self):
        # The two lessons hold physical sketches, curves and bars only: no placeholder was needed.
        for path in (ROOT / figures.OUT).glob("*.svg"):
            self.assertNotIn("Placeholder", path.read_text(encoding="utf-8"), path.name)


class InteractiveFigures(unittest.TestCase):
    """The contract of docs/website-integration.md: frames beside the plain figure and one manifest."""

    def setUp(self):
        self.schema = json.loads((ROOT / interactive.SCHEMA_PATH).read_text(encoding="utf-8"))
        self.folder = ROOT / figures.OUT

    def drawn(self, file: Path) -> str:
        return re.sub(r"<[^>]+>", "", file.read_text(encoding="utf-8"))

    def test_the_two_figures_follow_the_contract(self):
        turns = interactive.check(self.folder / "m1-turns.interactive.json", self.schema)
        gap = interactive.check(self.folder / "m2-gap.interactive.json", self.schema)
        self.assertEqual((turns["parameter"]["kind"], len(turns["steps"])), ("range", 7))
        self.assertEqual((gap["parameter"]["kind"], len(gap["steps"])), ("range", 7))
        for data in (turns, gap):
            self.assertEqual(data["languages"], ["en", "zh-CN"])
            self.assertEqual(data["steps"][data["default"]]["frame"], data["figure"])  # the default step is the plain figure
            self.assertLessEqual(len(data["steps"]), interactive.MAX_STEPS)
            for step in data["steps"]:
                self.assertLessEqual(len(step["readouts"]), interactive.MAX_READOUTS)
                self.assertRegex(step["alt"]["zh-CN"], r"[\u4e00-\u9fff]")
        # Each lesson links one interactive figure, as a plain figure, and says that it can be changed on the website.
        for slug, name in ((FIELDS, "m1-turns.svg"), (MAGNETIC, "m2-gap.svg")):
            linked = [Path(target).name for _, target in checks.catalogue.IMAGE.findall(text(slug))]
            self.assertEqual([n for n in linked if (self.folder / n.replace(".svg", ".interactive.json")).is_file()], [name])
            self.assertIn("on the website", text(slug))
            self.assertIn("网站上可调", text(slug, "zh-CN"))

    def test_no_chinese_text_of_a_manifest_holds_a_latin_word(self):
        # A text built outside the language being written would carry an English word ("above", "turns") into Chinese.
        def texts(node):
            if isinstance(node, dict):
                if "zh-CN" in node and isinstance(node["zh-CN"], str):
                    yield node["zh-CN"]
                for value in node.values():
                    yield from texts(value)
            elif isinstance(node, list):
                for value in node:
                    yield from texts(value)

        for name in ("m1-turns", "m2-gap"):
            data = json.loads((self.folder / f"{name}.interactive.json").read_text(encoding="utf-8"))
            found = list(texts(data))
            self.assertGreater(len(found), 20, name)
            for string in found:
                self.assertIsNone(re.search(r"[A-Za-z]{3,}", string), f"{name}: an untranslated word in {string!r}")
        gap = json.loads((self.folder / "m2-gap.interactive.json").read_text(encoding="utf-8"))
        for step, row in zip(gap["steps"], magnetic_lab.analyse()["against_gap"]):
            self.assertIn("低于" if row["below_saturation"] else "高于", step["alt"]["zh-CN"])
            self.assertNotIn("高于" if row["below_saturation"] else "低于", step["alt"]["zh-CN"])

    def test_every_frame_of_the_turns_shows_what_the_lab_computes(self):
        w = fields_lab.analyse()["two_windings"]
        rows = w["against_secondary_turns"]
        data = json.loads((self.folder / "m1-turns.interactive.json").read_text(encoding="utf-8"))
        self.assertEqual([step["number"] for step in data["steps"]], [round(v(r["turns"])) for r in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], round(v(w["secondary"]["turns"])))
        for step, row in zip(data["steps"], rows):
            wanted = [f"{v(row['turns']):.0f} : {v(w['primary_turns']):.0f}", PM + f(v(row["voltage"]), 0, "V"), f(v(w["volts_per_turn"]), 1, "V")]
            for language in ("en", "zh-CN"):
                self.assertEqual([r["value"][language] for r in step["readouts"]], wanted)
            self.assertEqual(step["value"]["en"], f"{v(row['turns']):.0f} turns")
            self.assertAlmostEqual(v(row["voltage"]), v(w["primary_voltage"]) * v(row["turns"]) / v(w["primary_turns"]))
            for file in interactive.variants(self.folder, step["frame"], data["languages"]).values():
                content = self.drawn(file)
                for shown in (f"{v(row['turns']):.0f} ", PM + f(v(row["voltage"]), 0, "V"), PM + f(v(w["primary_voltage"]), 0, "V"), f(v(w["volts_per_turn"]), 1, "V")):
                    self.assertIn(shown, content, f"{file.name} does not show {shown}")

    def test_every_frame_of_the_gap_shows_what_the_lab_computes(self):
        m = magnetic_lab.analyse()
        rows = m["against_gap"]
        data = json.loads((self.folder / "m2-gap.interactive.json").read_text(encoding="utf-8"))
        self.assertEqual([step["value"]["en"] for step in data["steps"]], [f(1e3 * v(r["gap"]), 2, "mm") for r in rows])
        # The default step is the gap the design asks for.
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], f(1e3 * v(m["design"]["gap_length"]), 2, "mm"))
        for step, row in zip(data["steps"], rows):
            wanted = [f(1e6 * v(row["inductance"]), 0, MU + "H"), f(v(row["peak_flux_density"]), 2, "T"),
                      f(v(row["margin_to_saturation"]), 2, "T", sign=True)]
            for language in ("en", "zh-CN"):
                self.assertEqual([r["value"][language] for r in step["readouts"]], wanted)
            self.assertAlmostEqual(step["number"], 1e3 * v(row["gap"]), places=4)
            self.assertEqual("below" in step["alt"]["en"], row["below_saturation"])
            for file in interactive.variants(self.folder, step["frame"], data["languages"]).values():
                content = self.drawn(file)
                for shown in (f(1e3 * v(row["gap"]), 2, "mm"), wanted[0], wanted[1]):
                    self.assertIn(shown, content, f"{file.name} does not show {shown}")
        # Only the designed gap gives the inductance wanted, and a shorter gap saturates the core at the peak current.
        self.assertEqual([r["below_saturation"] for r in rows], [False, False, False, True, True, True, True])


class Registration(unittest.TestCase):
    def test_the_lessons_are_registered_in_the_picture_first_form(self):
        lessons = {row["slug"]: row for row in checks.catalogue.build()[checks.catalogue.LESSONS_OUT]["lessons"]}
        for slug in LESSONS:
            for suffix, language in (("", "en"), ("-zh", "zh-CN")):
                row = lessons[slug + suffix]
                self.assertEqual((row["format"], row["language"], row["module"], row["track"]), ("aipe-lesson-v3", language, MODULES[slug], TRACKS[slug]))
                self.assertTrue(row["labs"])
                self.assertEqual(row["status"], "draft")
                self.assertEqual(row["translations"], {"en": slug, "zh-CN": slug + "-zh"})
            self.assertEqual(lessons[slug + "-zh"]["translation_status"], "machine-translation")
            self.assertEqual(lessons[slug]["sources_verification"], "not-verified-online")

    def test_every_lesson_says_what_kind_of_result_it_gives(self):
        for slug in LESSONS:
            self.assertIn("not a measurement", text(slug), slug)
            self.assertIn("不是测量值", text(slug, "zh-CN"), slug)
            self.assertIn("describes no product", text(slug), slug)
            self.assertIn("不对应任何产品", text(slug, "zh-CN"), slug)
            self.assertIn("No AIPE tool is needed for this lesson.", text(slug), slug)

    def test_the_lessons_follow_one_another(self):
        lessons = {row["slug"]: row for row in checks.catalogue.build()[checks.catalogue.LESSONS_OUT]["lessons"]}
        self.assertIn(MAGNETIC, lessons[FIELDS]["next"])
        self.assertIn(FIELDS, lessons[MAGNETIC]["prerequisites"])
        for slug in LESSONS:
            self.assertIn("capacitors-inductors-and-rc-rl-transients", lessons[slug]["prerequisites"])

    def test_planned_lessons_are_not_linked(self):
        for slug in LESSONS:
            for language in ("en", "zh-CN"):
                self.assertNotIn("inductor-design-step-by-step", text(slug, language))
                self.assertNotIn("core-loss-and-winding-loss", text(slug, language))


if __name__ == "__main__":
    unittest.main()
