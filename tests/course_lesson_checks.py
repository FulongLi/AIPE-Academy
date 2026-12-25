"""Checks shared by the tests of the lessons on modelling, control and practice: one lesson, one figure module.

A test of such a lesson subclasses LessonChecks beside unittest.TestCase and states the lesson (SLUG, FOLDER, MODULE),
its figure module (FIGURES, a module of scripts/course_figures/), what its lab computes as the lesson prints it
(quoted()) and what the lesson states without computing (GIVEN). It inherits the checks every picture-first lesson
must pass and adds its own: the statements the lesson makes about its numbers, the agreement with the other labs of
the running design, and the numbers of every frame of an interactive figure."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
for folder in ("labs/power-electronics", "scripts", "scripts/course_figures", "tests"):
    if str(ROOT / folder) not in sys.path:
        sys.path.insert(0, str(ROOT / folder))

import build_course_figures as builder  # noqa: E402
import interactive_figures as interactive  # noqa: E402
import visual_lesson_checks as checks  # noqa: E402

f = checks.f
catalogue = checks.catalogue


class LessonChecks:
    SLUG = ""
    FOLDER = ""             # folder of the two Markdown files
    MODULE = ""             # taxonomy id of the module
    FIGURES = None          # the figure module
    GIVEN: list[str] = []   # numbers the lesson states and does not compute
    LEAST_QUOTED = 6        # lab values, with their units, the worked example quotes at least
    LEAST_DELIMITERS = 20   # mathematics delimiters a lesson has at least
    INTERACTIVE: tuple[str, ...] = ()  # names of the interactive figures, in the order the lesson links them

    def quoted(self) -> list[str]:
        raise NotImplementedError

    def text(self, slug: str = "", language: str = "en") -> str:
        return (ROOT / self.FOLDER / f"{self.SLUG}{'.zh-CN' if language == 'zh-CN' else ''}.md").read_text(encoding="utf-8")

    def outputs(self) -> dict[str, str]:
        return builder.build_module(self.FIGURES)

    def manifest(self, name: str) -> dict:
        return json.loads((ROOT / self.FIGURES.OUT / f"{name}.interactive.json").read_text(encoding="utf-8"))

    def frame_texts(self, name: str, step: dict) -> dict[str, str]:
        """The drawn text of every file of a step's frame, without markup: file name -> text."""
        import re
        data = self.manifest(name)
        return {file.name: re.sub(r"<[^>]+>", "", file.read_text(encoding="utf-8"))
                for file in interactive.variants(ROOT / self.FIGURES.OUT, step["frame"], data["languages"]).values()}

    # ---- the checks every lesson inherits
    def test_every_number_taught_is_what_the_lab_computes(self):
        checks.numbers_come_from_the_lab(self, self.text, {self.SLUG: self.quoted()}, {self.SLUG: list(self.GIVEN)}, self.LEAST_QUOTED)

    def test_the_editions_are_in_step(self):
        checks.editions_in_step(self, self.text, [self.SLUG], self.LEAST_DELIMITERS)
        checks.figures_follow_the_language(self, self.text, [self.SLUG])

    def test_committed_figures_are_drawn_by_the_script(self):
        outputs = self.outputs()
        for relative, content in outputs.items():
            self.assertEqual((ROOT / relative).read_text(encoding="utf-8"), content, f"{relative} is stale: run python scripts/build_course_figures.py")
        committed = {p.name for p in (ROOT / self.FIGURES.OUT).glob(self.FIGURES.PREFIX + "*")}
        self.assertEqual(committed, {Path(r).name for r in outputs})

    def test_every_figure_is_used(self):
        used = set()
        for language in ("en", "zh-CN"):
            used |= {Path(target).name for _, target in catalogue.IMAGE.findall(self.text(language=language))}
        self.assertTrue(all(name.startswith(self.FIGURES.PREFIX) for name in used), used)
        expected = used | {name[:-4] + ".narrow.svg" for name in used}
        for name in self.INTERACTIVE:
            data = self.manifest(name)
            for step in data["steps"]:
                expected |= {file.name for file in interactive.variants(ROOT / self.FIGURES.OUT, step["frame"], data["languages"]).values()}
        self.assertEqual(expected, {p.name for p in (ROOT / self.FIGURES.OUT).glob(self.FIGURES.PREFIX + "*.svg")})

    def test_figures_are_static_accessible_vector_images(self):
        checks.figures_are_static_accessible_vector_images(self, self.FIGURES.OUT)

    def test_interactive_figures_follow_the_contract(self):
        schema = json.loads((ROOT / interactive.SCHEMA_PATH).read_text(encoding="utf-8"))
        linked = [Path(target).name for _, target in catalogue.IMAGE.findall(self.text())]
        found = [name[:-4] for name in linked if (ROOT / self.FIGURES.OUT / name.replace(".svg", ".interactive.json")).is_file()]
        self.assertEqual(found, list(self.INTERACTIVE))
        self.assertLessEqual(len(found), interactive.MAX_PER_LESSON)
        for name in found:
            data = interactive.check(ROOT / self.FIGURES.OUT / f"{name}.interactive.json", schema)
            self.assertEqual(data["languages"], ["en", "zh-CN"])
            self.assertEqual(data["steps"][data["default"]]["frame"], data["figure"])
            for step in data["steps"]:
                self.assertRegex(step["alt"]["zh-CN"], r"[\u4e00-\u9fff]")
                # What a read-out says stands in the picture of its step, in both languages and editions.
                for file, content in self.frame_texts(name, step).items():
                    language = "zh-CN" if ".zh-CN" in file else "en"
                    for readout in step["readouts"]:
                        self.assertIn(readout["value"][language], content, f"{file} does not show {readout['value'][language]}")
        # The captions of the interactive figures say that the figure can be changed on the website.
        if found:
            self.assertGreaterEqual(self.text().count("AIPE website"), len(found))
            self.assertGreaterEqual(self.text(language="zh-CN").count("AIPE 网站"), len(found))

    def test_the_lesson_is_registered_in_the_picture_first_form(self):
        lessons = {row["slug"]: row for row in catalogue.build()[catalogue.LESSONS_OUT]["lessons"]}
        for suffix, language in (("", "en"), ("-zh", "zh-CN")):
            row = lessons[self.SLUG + suffix]
            self.assertEqual((row["format"], row["language"], row["module"]), ("aipe-lesson-v3", language, self.MODULE))
            self.assertTrue(row["labs"])
            self.assertEqual(row["status"], "draft")
            self.assertEqual(row["translations"], {"en": self.SLUG, "zh-CN": self.SLUG + "-zh"})
        self.assertEqual(lessons[self.SLUG + "-zh"]["translation_status"], "machine-translation")
        self.assertEqual(lessons[self.SLUG]["sources_verification"], "not-verified-online")

    def test_the_lesson_says_what_kind_of_result_it_gives(self):
        self.assertIn("not a measurement", self.text())
        self.assertIn("不是测量值", self.text(language="zh-CN"))
