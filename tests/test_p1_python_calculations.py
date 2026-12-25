"""The lesson on Python for engineering calculations: beside the checks every picture-first lesson inherits, every
piece of code shown is the lab's own or prints what the lesson says, the statements the lesson makes about its numbers
hold, its self-check answers are recomputed, and every frame of its interactive figure shows what the lab computes."""
import contextlib
import io
import json
import math
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lesson_checks import ROOT, LessonChecks, catalogue, f, v  # noqa: E402

import engineering_calculation as lab  # noqa: E402
import p1_python_calculations as figures  # noqa: E402

MU = "\u03bc"
SLUG = "python-for-engineering-calculations"
NEXT = "numerical-integration-of-circuit-equations"
LAB = "labs/foundations/engineering_calculation.py"


def short(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}".rstrip("0").rstrip(".")


class PythonCalculations(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/foundations/computation", "f.computation"
    FIGURES = figures
    GIVEN = ["16"]  # the round number of significant digits of a stored number
    LEAST_DELIMITERS = -1  # the lesson shows code, not mathematics
    INTERACTIVE = ("p1-sweep",)

    def quoted(self) -> list[str]:
        """What the lab computes now, formatted as the lesson prints it."""
        c = lab.analyse()
        i, point, ripple, wrong = c["inputs"], c["operating_point"], c["ripple"], c["wrong_formula"]
        return [
            f(v(i["v_in"]), 0, "V"), f(v(i["v_out"]), 0, "V"), f(1e6 * v(i["inductance"]), 0, MU + "H"),
            f(1e6 * v(i["capacitance"]), 0, MU + "F"), f(v(i["resistance"]), 1, "Ω"), f(v(i["frequency"]) / 1e3, 0, "kHz"),
            f(v(point["duty"]), 1), f(1e6 * v(point["period"]), 0, MU + "s"), f(v(point["output_current"]), 1, "A"),
            f(v(point["power"]), 0, "W"), f(v(c["checks"]["power_balance"]["from_the_source"]), 0, "W"),
            f(v(ripple["current_ripple"]), 2, "A"), f(v(c["checks"]["volt_second_balance"]["fall"]), 2, "A"),
            f(1e3 * v(ripple["voltage_ripple"]), 1, "mV"), f(100 * v(ripple["ripple_share"]), 0, "%"),
            f(v(ripple["peak_current"]), 2, "A"), f(v(wrong["rise"]), 2, "A"),
            f(1e6 * v(c["floating_point"]["accumulation"]["step"]), 0, MU + "s"),
            f(v(c["checks"]["limiting_case"]["frequency"]) / v(i["frequency"]), 0),
        ]

    def code_blocks(self, language: str = "en") -> list[tuple[str, str]]:
        """(kind, body) of every fenced block of the lesson, in order."""
        return re.findall(r"^```(\w+)\n(.*?)^```", self.text(language=language), flags=re.S | re.M)

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        point, ripple, wrong = d["operating_point"], d["ripple"], d["wrong_formula"]
        # The worked example: the last line of the function, 0.40 A / (8 x 100 kHz x 100 uF), gives 5.0 mV; 16 % of 2.5 A;
        # the peak; the two powers.
        self.assertAlmostEqual(v(ripple["voltage_ripple"]), v(ripple["current_ripple"]) / (8 * 100e3 * 100e-6))
        self.assertAlmostEqual(v(ripple["ripple_share"]), v(ripple["current_ripple"]) / v(point["output_current"]))
        self.assertAlmostEqual(v(ripple["peak_current"]), v(point["output_current"]) + v(ripple["current_ripple"]) / 2)
        self.assertAlmostEqual(v(d["checks"]["power_balance"]["from_the_source"]), v(point["power"]))
        self.assertTrue(wrong["refused"])
        self.assertGreater(v(wrong["rise"]), v(wrong["fall"]))
        # "at 1000 times the frequency the ripple must be 1/1000 of what it was"
        limit = d["checks"]["limiting_case"]
        self.assertAlmostEqual(v(limit["frequency"]), 1000 * v(d["inputs"]["frequency"]))
        self.assertAlmostEqual(1000 * v(limit["current_ripple"]), v(ripple["current_ripple"]))
        # "a prefix a thousand times too large and too small"
        self.assertEqual([row["factor"] for row in d["prefix_mistake"]], [1000.0, 1.0, 0.001])
        # "about 16 significant digits"
        self.assertEqual(round(v(d["floating_point"]["significant_digits"])), 16)
        # The message the lesson shows is the one the lab records; both editions show it.
        for language in ("en", "zh-CN"):
            self.assertIn(("text", wrong["message"] + "\n"), self.code_blocks(language))

    def test_every_python_block_is_the_labs_or_prints_what_the_lesson_says(self):
        # The blocks are run as a newcomer would type them: in the order printed, in one session that starts empty,
        # with Python started in the folder of the lab. Nothing but what the lesson shows is there, so a block that
        # needs an import the lesson does not show fails here.
        source = (ROOT / LAB).read_text(encoding="utf-8")
        blocks = self.code_blocks()
        python = [k for k, (kind, _) in enumerate(blocks) if kind == "python"]
        self.assertEqual(len(python), 5)
        self.assertIn("folder `labs/foundations`", self.text())
        self.assertIn("continue one another", self.text())
        self.assertIn("`labs/foundations` 文件夹", self.text(language="zh-CN"))
        session: dict = {}
        excerpts = runs = 0
        for k in python:
            body = blocks[k][1]
            self.assertLessEqual(len(body.splitlines()), 12, "a block of more than a dozen lines")
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                exec(body, session)
            if body in source:
                excerpts += 1
                self.assertEqual(printed.getvalue(), "")
                continue
            self.assertEqual(blocks[k + 1][0], "text", f"a block that is not an excerpt needs its output after it:\n{body}")
            self.assertEqual(printed.getvalue(), blocks[k + 1][1], body)
            runs += 1
        self.assertEqual((excerpts, runs), (1, 4))
        # The function the session imports is the one the worked example prints.
        self.assertIs(session["ripple"].__globals__["math"], math)
        self.assertEqual(session["ripple"]()["current_ripple"], lab.ripple()["current_ripple"])
        # The excerpt is the whole function of the worked example.
        function = next(body for kind, body in blocks if kind == "python" and body in source)
        self.assertTrue(function.startswith("def ripple("))
        self.assertIn(function, dict(catalogue.split_sections(self.text()))["Worked example"])
        # The Chinese edition shows the same code and the same output.
        self.assertEqual(blocks, self.code_blocks("zh-CN"))

    def test_the_plot_is_optional(self):
        for language, words in (("en", ("`--plot`", "matplotlib", "optional")), ("zh-CN", ("`--plot`", "matplotlib", "可选"))):
            for word in words:
                self.assertIn(word, self.text(language=language))
        source = (ROOT / LAB).read_text(encoding="utf-8")
        self.assertNotIn("import matplotlib", source.split("def plot(")[0])  # imported only inside the plotting function

    def test_self_check_answers(self):
        ripple = lab.ripple(inductance=300e-6)
        million = lab.analyse()["floating_point"]["accumulation"]["rows"][-1]
        self.assertEqual(million["additions"], 1000000)
        answers = ["`470e-9`", "1000", "`0.30000000000000004`", f(v(ripple["current_ripple"]), 2, "A"), f(1e3 * v(ripple["voltage_ripple"]), 1, "mV"),
                   f"`{v(million['relative_error']):.0e}`", f"`{sys.float_info.epsilon / 2:.0e}`"]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"{language}: the answers do not hold {string!r}")
        self.assertFalse(0.1 + 0.2 == 0.3)
        self.assertTrue(math.isclose(0.1 + 0.2, 0.3))

    def test_the_figures_show_the_values_of_the_lab(self):
        c = lab.analyse()

        def shown(name: str) -> str:
            return re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / f"{name}.svg").read_text(encoding="utf-8"))

        chain = shown("p1-chain")
        for string in self.quoted()[:6] + [f(v(c["ripple"]["current_ripple"]), 2, "A"), f(1e3 * v(c["ripple"]["voltage_ripple"]), 1, "mV"),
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
            self.assertIn(figures.millivolts(v(row["voltage_ripple"])), calls)
        self.assertEqual([figures.millivolts(v(row["voltage_ripple"])) for row in c["calls"]], ["5.0 mV", "1.25 mV", "15.96 mV"])
        # The Chinese figures leave no English phrase beside the names of the program.
        for name in ("p1-chain.zh-CN.svg", "p1-chain.zh-CN.narrow.svg"):
            content = (ROOT / figures.OUT / name).read_text(encoding="utf-8")
            self.assertNotIn("voltage ripple", content)
            self.assertIn("电压纹波 = rise", content)
        balance = shown("p1-balance")
        for amps in (v(c["wrong_formula"]["rise"]), v(c["wrong_formula"]["fall"])):
            self.assertIn(f"{amps:.1f} A", balance)
        rounding = (ROOT / figures.OUT / "p1-rounding.svg").read_text(encoding="utf-8")
        self.assertEqual(len(max(re.findall(r'<polyline points="([^"]+)"', rounding), key=len).split()), len(lab.ADDITIONS))

    def test_every_frame_shows_what_the_lab_computes(self):
        rows = lab.analyse()["against_frequency"]
        data = self.manifest("p1-sweep")
        self.assertTrue(6 <= len(data["steps"]) <= 9)
        self.assertEqual((data["parameter"]["kind"], data["parameter"]["id"]), ("range", "frequency"))
        self.assertEqual([step["number"] for step in data["steps"]], [v(row["frequency"]) for row in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], 100e3)
        expected = []
        for row in rows:
            readouts = [f(v(row["current_ripple"]), 2, "A"), f(v(row["peak_current"]), 2, "A"), f(100 * v(row["ripple_share"]), 0, "%")]
            expected.append({"readouts": {"en": readouts, "zh-CN": readouts},
                             "drawn": [f"{short(v(row['frequency']) / 1e3)} kHz", f"{short(1e6 * v(row['period']), 1)} {MU}s"] + readouts})
        self.frames_show("p1-sweep", [f"{short(v(row['frequency']) / 1e3)} kHz" for row in rows], expected)
        waves = set()
        for step, row, want in zip(data["steps"], rows, expected):
            self.assertEqual([r["label"]["en"] for r in step["readouts"]], ["Ripple", "Peak current", "Ripple as a share of the average"])
            for language in ("en", "zh-CN"):
                for number in want["readouts"]["en"]:
                    self.assertIn(number, step["alt"][language])
            # The waveform of the frame has the corners of the lab's waveform: the frames differ in it.
            wide = (ROOT / figures.OUT / f"{step['frame']}.svg").read_text(encoding="utf-8")
            polylines = re.findall(r'<polyline points="([^"]+)" class="s1 thick"', wide)
            self.assertEqual([len(points.split()) for points in polylines], [len(row["waveform"])])
            waves.add(polylines[0])
        self.assertEqual(len(waves), len(data["steps"]))
        # The plain figure is the frame of the converter of the lesson: 0.40 A, 2.70 A, 16 %.
        ripple = lab.analyse()["ripple"]
        plain = re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / "p1-sweep.svg").read_text(encoding="utf-8"))
        for number in (f(v(ripple["current_ripple"]), 2, "A"), f(v(ripple["peak_current"]), 2, "A"), f(100 * v(ripple["ripple_share"]), 0, "%")):
            self.assertIn(number, plain)

    def test_the_lesson_stands_where_the_map_puts_it(self):
        lessons = {row["slug"]: row for row in catalogue.build()[catalogue.LESSONS_OUT]["lessons"]}
        for suffix in ("", "-zh"):
            row = lessons[SLUG + suffix]
            self.assertEqual((row["level"], row["track"], row["labs"]), ("beginner", "computation", [LAB]))
            self.assertEqual(row["next"], [NEXT + suffix])
            self.assertEqual(row["academic_references"], [])
        self.assertEqual(lessons[SLUG]["prerequisites"], ["dc-circuit-fundamentals", "capacitors-inductors-and-rc-rl-transients"])
        # dc-circuit-fundamentals has no Chinese twin yet: the Chinese record names the English lesson.
        self.assertEqual(lessons[SLUG + "-zh"]["prerequisites"], ["dc-circuit-fundamentals", "capacitors-inductors-and-rc-rl-transients-zh"])
        slugs = [row["slug"] for row in json.loads((ROOT / "curriculum/catalogue.json").read_text(encoding="utf-8"))]
        start = slugs.index("complex-numbers-for-ac-circuits-zh") + 1
        self.assertEqual(slugs[start:start + 4], [SLUG, SLUG + "-zh", NEXT, NEXT + "-zh"])
        data = json.loads((ROOT / "curriculum/map.json").read_text(encoding="utf-8"))
        module = next(m for subject in data["subjects"] for m in subject.get("modules", []) if m["id"] == "f.computation")
        self.assertEqual(module["lessons"], [SLUG, SLUG + "-zh", NEXT, NEXT + "-zh"])
        self.assertFalse([entry for entry in data["entries"] if entry.get("slug") in (SLUG, NEXT)])

    def test_the_lab_contract_and_the_other_labs_are_named_as_they_are(self):
        self.assertIn("## 4. The lab contract", (ROOT / "docs/curriculum-guide.md").read_text(encoding="utf-8"))
        for language, sentence in (("en", "No AIPE tool is needed for this lesson."), ("zh-CN", "本课不需要任何 AIPE 工具。")):
            body = self.text(language=language)
            self.assertIn(sentence, body)
            self.assertIn("../../../docs/curriculum-guide.md", body)
            self.assertIn("../../../labs/buck_open.py", body)
            self.assertIn(f"`{LAB}`", body.split("\n## ")[0])


if __name__ == "__main__":
    unittest.main()
