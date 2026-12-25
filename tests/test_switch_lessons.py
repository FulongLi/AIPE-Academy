"""The picture-first Foundations lesson on diodes and transistors as switches: every number taught is computed by its
lab, the statements the lesson makes about those numbers hold, the English and Chinese editions are in step, the
figures are current, safe to serve and referenced, and the interactive figure follows its contract."""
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

import diodes_and_transistors as lab  # noqa: E402
import build_switch_figures as figures  # noqa: E402
import interactive_figures as interactive  # noqa: E402
import visual_lesson_checks as checks  # noqa: E402

f = checks.f
MU = "\u03bc"
FOLDERS = {"diodes-and-transistors-as-switches": "curriculum/foundations/electronics"}
LESSONS = tuple(FOLDERS)
SWITCHES = LESSONS[0]
MODULES = {SWITCHES: "f.electronics"}
# What the lesson states and does not compute. Everything it teaches with is a value of quoted_numbers(): the
# assumed device values are inputs of the lab and are formatted from its output like the results.
GIVEN = {SWITCHES: []}


def text(slug: str, language: str = "en") -> str:
    return (ROOT / FOLDERS[slug] / f"{slug}{'.zh-CN' if language == 'zh-CN' else ''}.md").read_text(encoding="utf-8")


def v(quantity: dict) -> float:
    return quantity["value"]


def quoted_numbers() -> dict[str, list[str]]:
    """What the lab computes now, formatted as the lesson prints it. The lesson quotes some of these and the lab
    prints them all; no other number may appear in the lesson."""
    d = lab.analyse()
    inputs, diode, circuit, worst, full, on = d["inputs"], d["diode"], d["diode_circuit"], d["worst_point"], d["fully_on"], d["on_state"]
    return {SWITCHES: [
        f(v(inputs["voltage"]), 0, "V"), f(v(inputs["resistance"]), 1, "Ω"), f(v(inputs["current"]), 1, "A"), f(v(inputs["duty"]), 1),
        f(1e6 * v(inputs["saturation_current"]), 0, MU + "A"), f(1e3 * v(inputs["slope_voltage"]), 0, "mV"),
        f(v(inputs["knee"]), 2, "V"), f(v(inputs["diode_resistance"]), 2, "Ω"), f(v(inputs["threshold"]), 0, "V"),
        f(v(inputs["gate_on"]), 0, "V"), f(v(inputs["on_resistance"]), 2, "Ω"),
        f(v(diode["drop_exponential"]), 2, "V"), f(v(diode["drop_straight_line"]), 2, "V"),
        f(v(circuit["forward"]["current"]), 2, "A"), f(v(circuit["forward"]["diode_voltage"]), 2, "V"),
        f(v(circuit["reversed"]["diode_voltage"]), 0, "V"),
        *[f(v(row["gate_voltage"]), 0 if v(row["gate_voltage"]).is_integer() else 1, "V") for row in d["transistor"]["curves"]],
        f(v(worst["gate_voltage"]), 2, "V"), f(v(worst["voltage"]), 0, "V"), f(v(worst["current"]), 1, "A"), f(v(worst["power"]), 0, "W"),
        f(v(full["voltage"]), 2, "V"), f(v(full["current"]), 2, "A"), f(v(full["power"]), 1, "W"), f(v(full["resistor_power"]), 1, "W"),
        f(v(on["transistor"]["drop"]), 3, "V"), f(v(on["transistor"]["power_while_on"]), 2, "W"),
        f(v(on["transistor"]["average_current"]), 2, "A"), f(v(on["transistor"]["rms_current"]), 2, "A"),
        f(v(on["diode"]["conduction_loss"]), 2, "W"), f(v(on["transistor"]["conduction_loss"]), 2, "W"),
    ]}


class WorkedExampleNumbers(unittest.TestCase):
    def test_every_number_taught_is_what_the_lab_computes(self):
        checks.numbers_come_from_the_lab(self, text, quoted_numbers(), GIVEN)

    def test_the_lesson_quotes_what_it_says_it_quotes(self):
        d = lab.analyse()
        on = d["on_state"]
        for language in ("en", "zh-CN"):
            body = text(SWITCHES, language)
            for string in ("0.74 V", "0.75 V", "4.82 A", "0.84 V", checks.MINUS + "24 V", "3.41 V", "30 W", "1.2 W", "117.5 W", "0.125 V",
                           "0.31 W", "1.25 A", "1.77 A", "0.94 W", "0.16 W"):
                self.assertIn(string, body, f"{language}: {string}")
        self.assertEqual(f(v(on["diode"]["conduction_loss"]), 2, "W"), "0.94 W")
        self.assertEqual(f(v(on["transistor"]["conduction_loss"]), 2, "W"), "0.16 W")
        self.assertEqual(f(v(d["worst_point"]["gate_voltage"]), 2, "V"), "3.41 V")

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        diode, circuit, worst, full, on = d["diode"], d["diode_circuit"], d["worst_point"], d["fully_on"], d["on_state"]
        # The straight line and the exponential agree at the converter current to about 0.01 V.
        self.assertAlmostEqual(v(diode["difference"]), 0.01, delta=0.005)
        # The current grows by the factor e with every slope voltage, and backwards it is the negligible scale current.
        self.assertAlmostEqual(lab.diode_current(0.70, 1e-6, 0.05) / lab.diode_current(0.65, 1e-6, 0.05), math.e, places=4)
        self.assertLess(v(diode["reverse_current_exponential"]), 1e-5)
        # Forward the assumption "on" holds, reversed the assumption "off"; reversed and assumed on the current is negative.
        self.assertTrue(circuit["forward"]["consistent"] and circuit["reversed"]["consistent"])
        self.assertLess(v(circuit["reversed"]["if_assumed_on"]["current"]), 0.0)
        self.assertLess(v(circuit["reversed"]["diode_voltage"]), v(d["inputs"]["knee"]))
        # At the gate voltage for fully on, the flat part lies far above any current of the circuit.
        gain, drive = v(d["transistor"]["gain"]), v(d["inputs"]["gate_on"]) - v(d["inputs"]["threshold"])
        self.assertGreater(0.5 * gain * drive * drive, 10 * v(d["diode_circuit"]["load_line"]["current_at_no_voltage"]))
        # At the worst point the transistor dissipates as much as the resistor receives; at both ends it dissipates little.
        self.assertAlmostEqual(v(worst["power"]), v(worst["resistor_power"]), places=5)
        self.assertEqual(v(d["against_gate_voltage"][0]["power"]), 0.0)
        self.assertLess(v(full["power"]), 0.05 * v(worst["power"]))
        self.assertAlmostEqual(v(full["voltage"]) * v(full["current"]), v(full["power"]))
        # The diode loses more than the transistor, and most of its loss comes from the knee voltage.
        self.assertGreater(v(on["diode"]["conduction_loss"]), 5 * v(on["transistor"]["conduction_loss"]))
        self.assertGreater(v(on["diode"]["knee_part"]), 5 * v(on["diode"]["resistance_part"]))
        # The prediction of "Try it": at a duty cycle of 0.25 the transistor loses less and the diode more.
        short = lab.analyse(duty=0.25)["on_state"]
        self.assertLess(v(short["transistor"]["conduction_loss"]), v(on["transistor"]["conduction_loss"]))
        self.assertGreater(v(short["diode"]["conduction_loss"]), v(on["diode"]["conduction_loss"]))

    def test_the_lesson_leads_to_the_converter_of_the_later_lessons(self):
        d = lab.analyse()
        # The running example of the course: 24 V in, 12 V out at a duty cycle of 0.5, 4.8 ohms, so 2.5 A and 30 W.
        self.assertAlmostEqual(v(d["inputs"]["duty"]) * v(d["inputs"]["voltage"]) / v(d["inputs"]["resistance"]), v(d["inputs"]["current"]))
        self.assertLess(v(d["on_state"]["total"]), 0.05 * 30.0)

    def test_self_check_answers(self):
        fully_on = 48 / (12 + 0.02)
        answers = [f(0.8 + 0.02 * 10, 1, "V"), f((0.8 + 0.02 * 10) * 10, 0, "W"), f(1e3 * (12 - 0.65) / 100, 1, "mA"),
                   f(1e3 * (3 - 2.6 - 0.65) / 10, 0, "mA"), f(3 - 2.6, 1, "V"), f(10 * math.sqrt(0.3), 2, "A"), f(0.02 * 10 ** 2 * 0.3, 1, "W"),
                   f(48 / 2, 0, "V"), f(48 / 2 / 12, 0, "A"), f(48 ** 2 / (4 * 12), 0, "W"), f(fully_on, 2, "A"), f(0.02 * fully_on ** 2, 2, "W")]
        self.assertLess(3 - 2.6, 0.65)  # question 3: below the knee, so the diode is off
        for language in ("en", "zh-CN"):
            body = text(SWITCHES, language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"{language}: the answers do not hold {string!r}")


class EditionsInStep(unittest.TestCase):
    def test_english_and_chinese_have_the_same_structure_and_numbers(self):
        checks.editions_in_step(self, text, LESSONS, least_delimiters=10)

    def test_figures_follow_the_language(self):
        checks.figures_follow_the_language(self, text, LESSONS)


class FigureTests(unittest.TestCase):
    def test_committed_figures_are_what_the_script_draws(self):
        outputs = figures.build()
        for relative, content in outputs.items():
            self.assertEqual((ROOT / relative).read_text(encoding="utf-8"), content, f"{relative} is stale: run scripts/build_switch_figures.py")
        self.assertEqual({p.name for p in (ROOT / figures.OUT).iterdir()}, {Path(r).name for r in outputs})

    def test_every_figure_is_used_and_every_use_exists(self):
        used = set()
        for language in ("en", "zh-CN"):
            used |= {Path(target).name for _, target in checks.catalogue.IMAGE.findall(text(SWITCHES, language))}
        expected = used | {name[:-4] + ".narrow.svg" for name in used}
        # The frames of the interactive figure are the only other pictures of the folder.
        for manifest in (ROOT / figures.OUT).glob("*.interactive.json"):
            data = json.loads(manifest.read_text(encoding="utf-8"))
            for step in data["steps"]:
                expected |= {file.name for file in interactive.variants(manifest.parent, step["frame"], data["languages"]).values()}
        self.assertEqual(expected, {p.name for p in (ROOT / figures.OUT).glob("*.svg")})
        self.assertEqual(len(checks.catalogue.IMAGE.findall(text(SWITCHES))), 6)

    def test_figures_are_static_accessible_vector_images(self):
        checks.figures_are_static_accessible_vector_images(self, figures.OUT)

    def test_no_schematic_is_drawn_by_hand(self):
        # The lesson carries its circuit by load lines: no placeholder and no circuit symbol in the folder.
        for path in (ROOT / figures.OUT).glob("*.svg"):
            self.assertNotIn("Placeholder", path.read_text(encoding="utf-8"), path.name)


class InteractiveFigure(unittest.TestCase):
    """The contract of docs/website-integration.md: frames beside the plain figure and one manifest."""

    def setUp(self):
        self.schema = json.loads((ROOT / interactive.SCHEMA_PATH).read_text(encoding="utf-8"))
        self.folder = ROOT / figures.OUT
        self.data = interactive.check(self.folder / "e1-load-line.interactive.json", self.schema)

    def test_the_figure_follows_the_contract(self):
        data = self.data
        self.assertEqual((data["parameter"]["kind"], data["parameter"]["id"]), ("range", "gate-voltage"))
        self.assertTrue(7 <= len(data["steps"]) <= 10)
        self.assertEqual(data["languages"], ["en", "zh-CN"])
        self.assertEqual(data["steps"][data["default"]]["frame"], data["figure"])  # the default step is the plain figure
        for step in data["steps"]:
            self.assertLessEqual(len(step["readouts"]), interactive.MAX_READOUTS)
            self.assertRegex(step["alt"]["zh-CN"], r"[\u4e00-\u9fff]")
        linked = [Path(target).name for _, target in checks.catalogue.IMAGE.findall(text(SWITCHES))]
        self.assertEqual([name for name in linked if (self.folder / name.replace(".svg", ".interactive.json")).is_file()], ["e1-load-line.svg"])
        for language, clause in (("en", "On the AIPE website the gate voltage can be changed"), ("zh-CN", "网站上可调")):
            self.assertIn(clause, text(SWITCHES, language))

    def test_every_frame_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows = d["against_gate_voltage"]
        steps = self.data["steps"]
        self.assertEqual([step["number"] for step in steps], [v(row["gate_voltage"]) for row in rows])
        self.assertEqual([step["value"]["en"] for step in steps], [f(v(row["gate_voltage"]), 2, "V") for row in rows])
        # The default step is the worst point, and the steps run from below the threshold to fully on.
        self.assertEqual(steps[self.data["default"]]["number"], v(d["worst_point"]["gate_voltage"]))
        self.assertLess(steps[0]["number"], v(d["inputs"]["threshold"]))
        self.assertEqual(steps[-1]["number"], v(d["inputs"]["gate_on"]))
        for step, row in zip(steps, rows):
            wanted = [f(v(row["current"]), 2, "A"), f(v(row["voltage"]), 2, "V"), f(v(row["power"]), 1, "W")]
            self.assertEqual([r["value"]["en"] for r in step["readouts"]], wanted)
            self.assertEqual([r["value"]["zh-CN"] for r in step["readouts"]], wanted)
            for language in ("en", "zh-CN"):
                for number in wanted:
                    self.assertIn(number, step["alt"][language])
            for file in interactive.variants(self.folder, step["frame"], self.data["languages"]).values():
                content = re.sub(r"<[^>]+>", "", file.read_text(encoding="utf-8"))
                for number in (*wanted, f(v(row["gate_voltage"]), 2, "V")):
                    self.assertIn(number, content, f"{file.name} does not show {number}")
        # The read-outs say what the section says: little at both ends, most in the middle.
        powers = [v(row["power"]) for row in rows]
        self.assertEqual(max(powers), powers[self.data["default"]])
        self.assertLess(max(powers[0], powers[-1]), 0.05 * max(powers))


class Registration(unittest.TestCase):
    def test_the_lesson_is_registered_in_the_picture_first_form(self):
        lessons = {row["slug"]: row for row in checks.catalogue.build()[checks.catalogue.LESSONS_OUT]["lessons"]}
        for slug in LESSONS:
            for suffix, language in (("", "en"), ("-zh", "zh-CN")):
                row = lessons[slug + suffix]
                self.assertEqual((row["format"], row["language"], row["module"]), ("aipe-lesson-v3", language, MODULES[slug]))
                self.assertEqual((row["domain"], row["track"], row["level"]), ("foundations", "electronics", "beginner"))
                self.assertEqual(row["labs"], ["labs/foundations/diodes_and_transistors.py"])
                self.assertEqual(row["status"], "draft")
                self.assertEqual(row["translations"], {"en": slug, "zh-CN": slug + "-zh"})
                self.assertEqual(row["sources_verification"], "not-verified-online")
            self.assertEqual(lessons[slug + "-zh"]["translation_status"], "machine-translation")
            self.assertEqual(lessons[slug]["translation_status"], "original")

    def test_the_lesson_says_what_kind_of_result_it_gives(self):
        self.assertIn("not a measurement", text(SWITCHES))
        self.assertIn("不是测量值", text(SWITCHES, "zh-CN"))
        self.assertIn("describe no product", text(SWITCHES))
        self.assertIn("不对应任何产品", text(SWITCHES, "zh-CN"))

    def test_the_lesson_stands_between_the_storage_elements_and_the_switching_cell(self):
        lessons = {row["slug"]: row for row in checks.catalogue.build()[checks.catalogue.LESSONS_OUT]["lessons"]}
        row, zh = lessons[SWITCHES], lessons[SWITCHES + "-zh"]
        self.assertEqual(row["prerequisites"], ["dc-circuit-fundamentals", "capacitors-inductors-and-rc-rl-transients"])
        self.assertEqual(row["next"], ["switching-cells-and-steady-state-balance"])
        self.assertEqual(zh["next"], ["switching-cells-and-steady-state-balance-zh"])
        for language, links in (("en", ("periodic-waveforms-average-rms-and-harmonics.md", "switching-cells-and-steady-state-balance.md",
                                        "the-ideal-switch-and-real-devices.md")),
                                ("zh-CN", ("periodic-waveforms-average-rms-and-harmonics.zh-CN.md", "switching-cells-and-steady-state-balance.zh-CN.md",
                                           "the-ideal-switch-and-real-devices.zh-CN.md"))):
            for link in links:
                self.assertIn(link, text(SWITCHES, language))


if __name__ == "__main__":
    unittest.main()
