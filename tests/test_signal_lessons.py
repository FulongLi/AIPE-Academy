"""The two picture-first lessons of the module "Signals and feedback": every number taught is computed by its lab, the
statements the lessons make about those numbers hold, the English and Chinese editions are in step, the figures are
current, safe to serve and referenced, and the three interactive figures follow their contract."""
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

import feedback_margins as loop_lab  # noqa: E402
import transfer_functions as tf_lab  # noqa: E402
import build_signal_figures as figures  # noqa: E402
import interactive_figures as interactive  # noqa: E402
import visual_lesson_checks as checks  # noqa: E402

f = checks.f
MU, OMEGA, DEG = "\u03bc", "\u03a9", "\u00b0"
FOLDER = "curriculum/foundations/signals"
LESSONS = ("transfer-functions-and-bode-plots", "feedback-loop-gain-and-stability-margins")
BODE, LOOP = LESSONS
# What a lesson states and does not compute: the frequency of the mains, the definition of the margins (180 degrees)
# and the round figures of a usual design aim (45 to 60 degrees). Everything else is a value of quoted_numbers().
GIVEN = {BODE: [], LOOP: ["50", "180", "45", "60"]}
INTERACTIVE = {BODE: ["s1-corner.svg", "s1-damping.svg"], LOOP: ["s2-step.svg"]}


def text(slug: str, language: str = "en") -> str:
    return (ROOT / FOLDER / f"{slug}{'.zh-CN' if language == 'zh-CN' else ''}.md").read_text(encoding="utf-8")


def v(quantity: dict) -> float:
    return quantity["value"]


def gain_rows() -> dict:
    return {round(v(row["integrator_gain"])): row for row in loop_lab.analyse()["against_gain"]}


def quoted_numbers() -> dict[str, list[str]]:
    """For each lesson: what its lab computes now, formatted as the lessons print it."""
    d = tf_lab.analyse()
    one, two, sw, inputs = d["one_pole"], d["two_poles"], d["switching"], d["inputs"]
    table = {row["ratio"]: row for row in d["decibels"]}
    bode = [
        f(v(inputs["resistance"]), 1, OMEGA), f(1e6 * v(inputs["capacitance"]), 0, MU + "F"), f(1e6 * v(inputs["inductance"]), 0, MU + "H"),
        f(v(one["corner_frequency"]), 0, "Hz"), f(v(one["at_the_corner"]["gain"]), 2, "V"), f(-v(one["at_the_corner"]["phase"]), 0) + DEG,
        f(v(one["at_the_corner"]["phase"]), 0) + DEG,
        f(v(table["10"]["value"]), 0), f(v(table["10"]["decibels"]), 0, "dB"), f(v(table["100"]["value"]), 0), f(v(table["100"]["decibels"]), 0, "dB"),
        f(v(table["2"]["decibels"]), 1, "dB"), f(v(table["1/sqrt(2)"]["decibels"]), 1, "dB"),
        f(-v(one["slope_far_above_the_corner"]), 0, "dB"), f(v(one["largest_error_of_the_asymptotes"]["magnitude"]), 1, "dB"),
        f(v(one["largest_error_of_the_asymptotes"]["phase"]), 1) + DEG,
        f(v(two["at_the_resonant_frequency"]["phase"]), 0) + DEG, f(-v(two["slope_far_above_the_resonance"]), 0, "dB"),
        f(v(two["phase_far_above_the_resonance"]), 0) + DEG, f(-v(d["zero"]["phase_far_above_the_zero"]), 0) + DEG,
        f(v(inputs["input_voltage"]), 0, "V"), f(v(inputs["switching_frequency"]) / 1e3, 0, "kHz"), f(v(inputs["duty"]), 1),
        f(v(two["resonant_frequency"]) / 1e3, 2, "kHz"), f(v(two["quality_factor"]), 2), f(v(two["at_the_resonant_frequency"]["gain_db"]), 1, "dB"),
        f(v(sw["fundamental_peak"]), 2, "V"), f(v(sw["without_series_resistance"]["gain_db"]), 1, "dB"),
        f(1e3 * v(sw["without_series_resistance"]["residual_peak"]), 2, "mV"), f(1e3 * v(inputs["esr"]), 0, "m" + OMEGA),
        f(v(d["zero"]["frequency"]) / 1e3, 1, "kHz"), f(v(sw["with_series_resistance"]["gain_db"]), 1, "dB"),
        f(1e3 * v(sw["with_series_resistance"]["residual_peak"]), 2, "mV"),
    ]
    d = loop_lab.analyse()
    loop, amplifier, inputs, rows = d["loop"], d["feedback"]["amplifier"], d["inputs"], gain_rows()
    margins = [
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
    return {BODE: bode, LOOP: margins}


class WorkedExampleNumbers(unittest.TestCase):
    def test_every_number_taught_is_what_the_lab_computes(self):
        checks.numbers_come_from_the_lab(self, text, quoted_numbers(), GIVEN)

    def test_statements_about_the_numbers_hold(self):
        d = tf_lab.analyse()
        one, two, sw = d["one_pole"], d["two_poles"], d["switching"]
        # Lesson 1: 45 degrees are an eighth of a period; the curve is nowhere farther from its asymptotes than at the corner.
        self.assertAlmostEqual(v(one["delay_at_the_corner"]) * 8.0, v(one["period_at_the_corner"]))
        self.assertAlmostEqual(v(one["largest_error_of_the_asymptotes"]["magnitude"]), -v(one["at_the_corner"]["gain_db"]))
        # At the resonant frequency the gain is the quality factor; a lighter load gives a higher peak.
        self.assertAlmostEqual(v(two["at_the_resonant_frequency"]["gain"]), v(two["quality_factor"]))
        self.assertGreater(v(tf_lab.analyse(r=9.6)["two_poles"]["peak"]["gain_db"]), v(two["peak"]["gain_db"]))
        # The peak lies slightly below f0 and slightly above Q; below Q = 1/sqrt(2) there is none.
        self.assertTrue(0.98 * v(two["resonant_frequency"]) < v(two["peak"]["frequency"]) < v(two["resonant_frequency"]))
        self.assertTrue(v(two["quality_factor"]) < v(two["peak"]["gain"]) < 1.01 * v(two["quality_factor"]))
        for row in d["against_load"]:
            self.assertEqual(v(row["peak_frequency"]) > 0.0, v(row["quality_factor"]) > math.sqrt(0.5))
            self.assertAlmostEqual(v(row["gain_at_the_resonant_frequency_db"]), 20.0 * math.log10(v(row["quality_factor"])))
        # The zero lifts the gain at the switching frequency; decibels and degrees of the factors add.
        self.assertGreater(v(sw["with_series_resistance"]["gain_db"]), v(sw["without_series_resistance"]["gain_db"]))
        at = d["zero"]["at_the_switching_frequency"]
        self.assertAlmostEqual(v(at["zero_factor_db"]) + v(at["pole_factor_db"]), v(at["product_db"]))
        self.assertAlmostEqual(v(sw["without_series_resistance"]["residual_peak"]),
                               v(sw["fundamental_peak"]) * 10.0 ** (v(sw["without_series_resistance"]["gain_db"]) / 20.0))
        # The lab steps the same circuits in time and finds the same amplitudes and phases.
        for name, row in d["time_domain"].items():
            if name != "method":
                self.assertAlmostEqual(v(row["amplitude_ratio_stepped"]) / v(row["amplitude_ratio_formula"]), 1.0, places=5)
                self.assertAlmostEqual(v(row["phase_stepped"]), v(row["phase_formula"]), places=4)
        # Lesson 2: the three parts of the phase make the margin; twice the delay leaves the crossover where it is.
        d = loop_lab.analyse()
        loop = d["loop"]
        self.assertAlmostEqual(180.0 + sum(v(part) for part in loop["phase_parts"].values()), v(loop["phase_margin"]))
        self.assertAlmostEqual(v(d["double_delay"]["crossover_frequency"]), v(loop["crossover_frequency"]))
        self.assertAlmostEqual(v(d["double_delay"]["delay"]), 2.0 * v(d["inputs"]["delay"]))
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
        # The amplifier: half its gain changes the closed-loop gain in the fourth digit only.
        amplifier = d["feedback"]["amplifier"]
        self.assertLess(v(amplifier["closed_loop_gain"]) - v(amplifier["closed_loop_gain_with_half_the_amplifier_gain"]), 0.0011)

    def test_self_check_answers(self):
        corner = 1.0 / (2.0 * math.pi * 1e3 * 10e-9)
        f0 = 1.0 / (2.0 * math.pi * math.sqrt(10e-6 * 47e-6))
        answers = {
            BODE: [f(20.0 * math.log10(0.05), 1, "dB"), f(corner / 1e3, 1, "kHz"), f(10 * corner / 1e3, 0, "kHz"),
                   f(-math.degrees(math.atan(10.0)), 1) + DEG, f(f0 / 1e3, 2, "kHz"), f(1.0 * math.sqrt(47e-6 / 10e-6), 2),
                   f(-40.0 * math.log10(500e3 / f0), 1, "dB")],
            LOOP: [f(100.0 / (1.0 + 200.0), 2, "%"), f(50000 * 0.01, 0), f(50000.0 / (1.0 + 50000 * 0.01), 2), f(180 - 135, 0) + DEG,
                   f(20.0 * math.log10(1.0 / 0.2), 1, "dB"), f(1.0 / 0.2, 0), f(360.0 * 2e3 * 50e-6, 0) + DEG],
        }
        for slug, strings in answers.items():
            for language in ("en", "zh-CN"):
                body = text(slug, language).partition("<details>")[2]
                for string in strings:
                    self.assertIn(string, body, f"{slug} ({language}): the answers do not hold {string!r}")


class EditionsInStep(unittest.TestCase):
    def test_english_and_chinese_have_the_same_structure_and_numbers(self):
        checks.editions_in_step(self, text, LESSONS, least_delimiters=20)

    def test_figures_follow_the_language(self):
        checks.figures_follow_the_language(self, text, LESSONS)


class FigureTests(unittest.TestCase):
    def test_committed_figures_are_what_the_script_draws(self):
        outputs = figures.build()
        for relative, content in outputs.items():
            self.assertEqual((ROOT / relative).read_text(encoding="utf-8"), content, f"{relative} is stale: run scripts/build_signal_figures.py")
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

    def test_the_block_diagram_is_a_placeholder_and_the_only_one(self):
        holders = sorted(p.name for p in (ROOT / figures.OUT).glob("*.svg") if "Placeholder" in p.read_text(encoding="utf-8"))
        self.assertEqual(holders, ["s2-loop.narrow.svg", "s2-loop.svg"])
        self.assertIn("s2-loop", (ROOT / figures.OUT / "s2-loop.zh-CN.svg").read_text(encoding="utf-8"))


class InteractiveFigures(unittest.TestCase):
    """The contract of docs/website-integration.md: frames beside the plain figure and one manifest."""

    def setUp(self):
        self.schema = json.loads((ROOT / interactive.SCHEMA_PATH).read_text(encoding="utf-8"))
        self.folder = ROOT / figures.OUT

    def frames(self, data: dict, step: dict) -> list[tuple[str, str]]:
        return [(file.name, re.sub(r"<[^>]+>", "", file.read_text(encoding="utf-8")))
                for file in interactive.variants(self.folder, step["frame"], data["languages"]).values()]

    def test_the_figures_follow_the_contract(self):
        for name, kind, count in (("s1-corner", "range", 5), ("s1-damping", "range", 6), ("s2-step", "range", 7)):
            data = interactive.check(self.folder / f"{name}.interactive.json", self.schema)
            self.assertEqual((data["parameter"]["kind"], len(data["steps"])), (kind, count))
            self.assertEqual(data["languages"], ["en", "zh-CN"])
            self.assertEqual(data["steps"][data["default"]]["frame"], data["figure"])  # the default step is the plain figure
            self.assertLessEqual(len(data["steps"]), interactive.MAX_STEPS)
            for step in data["steps"]:
                self.assertLessEqual(len(step["readouts"]), interactive.MAX_READOUTS)
                self.assertRegex(step["alt"]["zh-CN"], r"[\u4e00-\u9fff]")
        # A lesson links at most two interactive figures, links them as plain figures and says that they can be changed.
        for slug, wanted in INTERACTIVE.items():
            linked = [Path(target).name for _, target in checks.catalogue.IMAGE.findall(text(slug))]
            self.assertEqual([name for name in linked if (self.folder / name.replace(".svg", ".interactive.json")).is_file()], wanted)
            self.assertEqual(text(slug).count("on the website"), len(wanted), slug)
            self.assertEqual(text(slug, "zh-CN").count("网站上可调"), len(wanted), slug)

    def test_the_corner_moves_with_the_resistance_as_the_lab_computes(self):
        data = interactive.check(self.folder / "s1-corner.interactive.json", self.schema)
        rows = tf_lab.analyse()["against_resistance"]
        self.assertEqual([step["value"]["en"] for step in data["steps"]], [f(r, 1, OMEGA) for r in tf_lab.RESISTANCES])
        self.assertEqual(data["steps"][data["default"]]["number"], 4.8)
        for step, row in zip(data["steps"], rows):
            wanted = [f(1e3 * v(row["time_constant"]), 2, "ms"), f(v(row["corner_frequency"]), 0, "Hz")]
            for language in ("en", "zh-CN"):
                self.assertEqual([r["value"][language] for r in step["readouts"]], wanted)
            for name, content in self.frames(data, step):
                for number in wanted:
                    self.assertIn(number, content, f"{name} does not show {number}")

    def test_the_peak_moves_with_the_load_as_the_lab_computes(self):
        data = interactive.check(self.folder / "s1-damping.interactive.json", self.schema)
        rows = tf_lab.analyse()["against_load"]
        self.assertEqual([step["value"]["en"] for step in data["steps"]], [f(r, 1, OMEGA) for r in tf_lab.LOADS])
        self.assertEqual(data["steps"][data["default"]]["number"], 4.8)
        for step, row in zip(data["steps"], rows):
            wanted = [f(v(row["quality_factor"]), 2), f(v(row["gain_at_the_resonant_frequency_db"]), 1, "dB")]
            for language in ("en", "zh-CN"):
                self.assertEqual([r["value"][language] for r in step["readouts"]], wanted)
            for name, content in self.frames(data, step):
                for number in wanted:
                    self.assertIn(number, content, f"{name} does not show {number}")
        # The step without a peak says so.
        self.assertIn("no peak", data["steps"][0]["alt"]["en"])
        self.assertEqual(data["steps"][0]["readouts"][1]["label"]["en"], "Gain at resonance")

    def test_the_step_response_moves_with_the_gain_as_the_lab_computes(self):
        data = interactive.check(self.folder / "s2-step.interactive.json", self.schema)
        rows = loop_lab.analyse()["against_gain"]
        self.assertEqual([step["value"]["en"] for step in data["steps"]], [f(gain / 1e3, 0, "krad/s") for gain in loop_lab.GAINS])
        self.assertEqual(data["steps"][data["default"]]["number"], 20e3)
        margins = []
        for step, row in zip(data["steps"], rows):
            wanted = [f(v(row["crossover_frequency"]) / 1e3, 2, "kHz"), f(v(row["phase_margin"]), 1) + DEG, f(100 * v(row["overshoot"]), 1, "%")]
            for language in ("en", "zh-CN"):
                self.assertEqual([r["value"][language] for r in step["readouts"]], wanted)
            for name, content in self.frames(data, step):
                for number in wanted:
                    self.assertIn(number, content, f"{name} does not show {number}")
            margins.append(v(row["phase_margin"]))
            # A step without overshoot says so in words; units in the Chinese texts are symbols.
            self.assertEqual("no overshoot" in step["alt"]["en"], v(row["overshoot"]) < 0.0005)
            self.assertEqual("没有超调" in step["alt"]["zh-CN"], v(row["overshoot"]) < 0.0005)
            self.assertIn("krad/s", step["alt"]["zh-CN"])
        # From a large phase margin to a small one.
        self.assertEqual(margins, sorted(margins, reverse=True))
        self.assertGreater(margins[0], 70.0)
        self.assertLess(margins[-1], 20.0)

    def test_the_whole_tree_of_assets_passes_as_in_the_build(self):
        linked = {manifest.with_name(manifest.name.replace(".interactive.json", ".svg")).resolve()
                  for manifest in (ROOT / "assets").rglob("*.interactive.json")}
        names = {data["figure"] for data in interactive.check_tree(ROOT / "assets", self.schema, linked)}
        self.assertLessEqual({"s1-corner", "s1-damping", "s2-step"}, names)


class Registration(unittest.TestCase):
    def setUp(self):
        self.lessons = {row["slug"]: row for row in checks.catalogue.build()[checks.catalogue.LESSONS_OUT]["lessons"]}

    def test_the_lessons_are_registered_in_the_picture_first_form(self):
        for slug in LESSONS:
            for suffix, language in (("", "en"), ("-zh", "zh-CN")):
                row = self.lessons[slug + suffix]
                self.assertEqual((row["format"], row["language"], row["module"], row["track"]),
                                 ("aipe-lesson-v3", language, "f.signals", "signals-and-control"))
                self.assertTrue(row["labs"])
                self.assertEqual(row["status"], "draft")
                self.assertEqual(row["level"], "undergraduate")
                self.assertEqual(row["translations"], {"en": slug, "zh-CN": slug + "-zh"})
                self.assertEqual(row["sources_verification"], "not-verified-online")
            self.assertEqual(self.lessons[slug + "-zh"]["translation_status"], "machine-translation")
        self.assertEqual(self.lessons[BODE]["academic_references"], ["mit-6-003-2011"])
        self.assertEqual(self.lessons[LOOP]["academic_references"], ["mit-6-302-2007"])

    def test_every_lesson_says_what_kind_of_result_it_gives(self):
        for slug in LESSONS:
            self.assertIn("not a measurement", text(slug), slug)
            self.assertIn("不是测量值", text(slug, "zh-CN"), slug)

    def test_the_lessons_follow_one_another(self):
        self.assertEqual(self.lessons[BODE]["prerequisites"], ["phasors-impedance-and-ac-power", "rlc-circuits-and-resonance"])
        self.assertEqual(self.lessons[BODE]["next"], [LOOP])
        self.assertEqual(self.lessons[LOOP]["prerequisites"], [BODE])
        self.assertEqual(self.lessons[BODE + "-zh"]["next"], [LOOP + "-zh"])

    def test_planned_lessons_are_named_and_not_linked(self):
        planned = ("averaging-and-the-buck-small-signal-model", "voltage-mode-control-and-compensator-design",
                   "digital-control-sampling-and-delay")
        for slug in LESSONS:
            for language in ("en", "zh-CN"):
                for name in planned:
                    self.assertNotIn(name, text(slug, language), f"{slug} ({language}) links the planned lesson {name}")
        self.assertIn("(../circuits/rlc-circuits-and-resonance.md)", text(BODE))
        self.assertIn("Two planned lessons build on this one: *Averaging and the small-signal model of the buck converter*", text(LOOP))

    def test_assumed_values_are_called_assumed(self):
        self.assertIn("assumed, describes no product", text(BODE))
        self.assertIn("假设值，不对应任何产品", text(BODE, "zh-CN"))
        self.assertIn("assumed round values that describe no product", text(LOOP))
        self.assertIn("假设值，不对应任何产品", text(LOOP, "zh-CN"))


if __name__ == "__main__":
    unittest.main()
