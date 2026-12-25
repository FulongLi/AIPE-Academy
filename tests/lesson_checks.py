"""Checks shared by the tests of lessons built on the common harness: one lesson, one figure module, one test class.

A test of such a lesson subclasses LessonChecks beside unittest.TestCase and states the lesson (SLUG, FOLDER, MODULE),
its figure module (FIGURES, a module of scripts/lesson_figures/), what its lab computes as the lesson prints it
(quoted()) and what the lesson states without computing (GIVEN). It inherits the checks every picture-first lesson
must pass and adds its own: the statements the lesson makes about its numbers, the agreement with the other labs of
the running design, and the numbers of every frame of an interactive figure (frames_show).

    class Averaging(LessonChecks, unittest.TestCase):
        SLUG, FOLDER, MODULE = "state-space-averaging", "curriculum/power-electronics/modelling-and-control", "pe.modelling"
        FIGURES = m1_averaging
        INTERACTIVE = ("m1-duty-step",)
        def quoted(self): return [f(v(lab()["gain"]), 1, "dB"), ...]

The functions at the foot serve the tests of the labs: lab_runs_and_refuses, no_nan.
"""
import json
import math
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
for folder in [str(p) for p in sorted((ROOT / "labs").iterdir()) if p.is_dir()] + [str(ROOT / "scripts"), str(ROOT / "scripts/lesson_figures"), str(ROOT / "tests")]:
    if folder not in sys.path:
        sys.path.insert(0, folder)

import build_lesson_figures as builder  # noqa: E402
import figure_tools as tools  # noqa: E402
import interactive_figures as interactive  # noqa: E402
import visual_lesson_checks as checks  # noqa: E402

f = checks.f
catalogue = checks.catalogue
MINUS = checks.MINUS


def v(quantity: dict) -> float:
    return quantity["value"]


class LessonChecks:
    SLUG = ""
    FOLDER = ""             # folder of the two Markdown files
    MODULE = ""             # taxonomy id of the module
    FIGURES = None          # the figure module
    GIVEN: list[str] = []   # numbers the lesson states and does not compute
    LEAST_QUOTED = 6        # lab values, with their units, the worked example quotes at least
    LEAST_DELIMITERS = 20   # mathematics delimiters a lesson has at least
    INTERACTIVE: tuple[str, ...] = ()  # names of the interactive figures, in the order the lesson links them
    LATIN_ALLOWED: tuple[str, ...] = ()  # lower-case symbols of this lesson that may stand in a Chinese manifest text

    def quoted(self) -> list[str]:
        raise NotImplementedError

    def text(self, slug: str = "", language: str = "en") -> str:
        return (ROOT / self.FOLDER / f"{self.SLUG}{'.zh-CN' if language == 'zh-CN' else ''}.md").read_text(encoding="utf-8")

    def outputs(self) -> dict[str, str]:
        tools.PLACEHOLDERS.clear()
        return builder.build_module(self.FIGURES)

    def manifest(self, name: str) -> dict:
        return json.loads((ROOT / self.FIGURES.OUT / f"{name}.interactive.json").read_text(encoding="utf-8"))

    def frame_texts(self, name: str, step: dict) -> dict[str, str]:
        """The drawn text of every file of a step's frame, without markup: file name -> text."""
        data = self.manifest(name)
        return {file.name: re.sub(r"<[^>]+>", "", file.read_text(encoding="utf-8"))
                for file in interactive.variants(ROOT / self.FIGURES.OUT, step["frame"], data["languages"]).values()}

    def frames_show(self, name: str, values: list[str], rows: list[dict]) -> None:
        """Step by step: the value of the parameter, the read-outs, and that every file of the frame prints them.

        `values`: the value text of each step (English). `rows`: for each step {"readouts": {"en": [...], "zh-CN":
        [...]}, "drawn": [...]} with the read-out texts as the test formats them from the lab and the strings every
        file of the step's frame must show."""
        data = self.manifest(name)
        self.assertEqual([step["value"]["en"] for step in data["steps"]], values, name)
        self.assertEqual(len(rows), len(data["steps"]), name)
        for step, row in zip(data["steps"], rows):
            for language in ("en", "zh-CN"):
                self.assertEqual([r["value"][language] for r in step["readouts"]], row["readouts"][language], f"{name} {step['value']['en']} ({language})")
            for file, content in self.frame_texts(name, step).items():
                for string in row["drawn"]:
                    self.assertIn(string, content, f"{file} does not show {string}")

    # ---- the checks every lesson inherits
    def test_every_number_taught_is_what_the_lab_computes(self):
        checks.numbers_come_from_the_lab(self, self.text, {self.SLUG: self.quoted()}, {self.SLUG: list(self.GIVEN)}, self.LEAST_QUOTED)

    def test_the_editions_are_in_step(self):
        checks.editions_in_step(self, self.text, [self.SLUG], self.LEAST_DELIMITERS)
        checks.figures_follow_the_language(self, self.text, [self.SLUG])

    def test_committed_figures_are_drawn_by_the_module_and_none_is_a_placeholder(self):
        outputs = self.outputs()
        self.assertEqual(tools.PLACEHOLDERS, {}, "a schematic or block diagram is still a placeholder")
        for relative, content in outputs.items():
            self.assertEqual((ROOT / relative).read_text(encoding="utf-8"), content, f"{relative} is stale: run python scripts/build_lesson_figures.py")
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
        for file in sorted((ROOT / self.FIGURES.OUT).glob(self.FIGURES.PREFIX + "*.svg")):
            interactive.check_frame(file, "narrow" if file.name.endswith(".narrow.svg") else "wide")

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
            # The caption of the figure says, in the lesson, that it can be changed on the website.
            for language, phrase in (("en", "AIPE website"), ("zh-CN", "AIPE 网站")):
                body = self.text(language=language)
                caption = body[body.index(f"{name}{'.zh-CN' if language == 'zh-CN' else ''}.svg"):].split("\n\n")[1]
                self.assertIn(phrase, caption, f"{self.SLUG} ({language}): the caption of {name} does not say that the figure is interactive")

    def test_no_chinese_text_of_a_manifest_holds_an_english_word(self):
        # A text put together outside the language being written carries an English word ("above", "turns") into the
        # Chinese edition. Names (Buck, Bode), abbreviations (PWM, ESR) and units are not words in this sense.
        for name in self.INTERACTIVE:
            for string in chinese_texts(self.manifest(name)):
                words = {word for word in re.findall(r"(?<![A-Za-z])[a-z]{3,}(?![A-Za-z])", string)
                         if not LATIN_IN_CHINESE.fullmatch(word) and word not in self.LATIN_ALLOWED}
                self.assertFalse(words, f"{name}: untranslated {sorted(words)} in {string!r}; if it is a symbol, name it in LATIN_ALLOWED")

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


# Lower-case Latin that is no English word left untranslated: functions and subscripts in common use, and units
# written in lower case, with a prefix or without (krad/s, kvar).
LATIN_IN_CHINESE = re.compile(r"sin|cos|tan|exp|log|max|min|rms|avg|[kmnpu]?(?:rad|var|deg|ppm|dec|div|bit)")


def chinese_texts(node):
    """Every Chinese text of a manifest."""
    if isinstance(node, dict):
        if isinstance(node.get("zh-CN"), str):
            yield node["zh-CN"]
        for value in node.values():
            yield from chinese_texts(value)
    elif isinstance(node, list):
        for value in node:
            yield from chinese_texts(value)


# ---- for the tests of the labs
def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


def run_cli(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(ROOT / script), *args], capture_output=True, text=True, timeout=180)


def lab_runs_and_refuses(case, script: str, bad_arguments: list[str]) -> dict:
    """The command line prints JSON without NaN with the default inputs, and exits with code 2 and 'error:' on a bad input."""
    done = run_cli(script)
    case.assertEqual(done.returncode, 0, done.stderr)
    result = json.loads(done.stdout)
    case.assertTrue(no_nan(result), script)
    for key in ("model", "validation_status", "assumptions", "limitations"):
        case.assertIn(key, result, script)
    failed = run_cli(script, *bad_arguments)
    case.assertEqual(failed.returncode, 2, script)
    case.assertTrue(failed.stderr.startswith("error: "), failed.stderr)
    case.assertEqual(failed.stdout, "")
    return result
