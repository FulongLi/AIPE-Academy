"""The lesson on RLC circuits and resonance: every number taught is computed by its lab, the statements the lesson
makes about those numbers hold, the English and Chinese editions are in step, the figures are current, safe to serve
and referenced, and the interactive figure follows its contract and shows what the lab computes."""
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

import rlc_resonance as lab  # noqa: E402
import build_resonance_figures as figures  # noqa: E402
import interactive_figures as interactive  # noqa: E402
import visual_lesson_checks as checks  # noqa: E402

f = checks.f
MU = "\u03bc"
SLUG = "rlc-circuits-and-resonance"
FOLDER = "curriculum/foundations/circuits"
LESSONS = (SLUG,)
# What the lesson states and does not compute: the switching frequency of the small converter, 100 kHz.
GIVEN = {SLUG: ["100"]}
BUCK = "curriculum/power-electronics/dc-dc-conversion/buck-converter-fundamentals.md"


def text(slug: str = SLUG, language: str = "en") -> str:
    return (ROOT / FOLDER / f"{slug}{'.zh-CN' if language == 'zh-CN' else ''}.md").read_text(encoding="utf-8")


def v(quantity: dict) -> float:
    return quantity["value"]


def load_text(resistance: float) -> str:
    return f"{resistance:.2f}".rstrip("0").rstrip(".")


def quoted_numbers() -> dict[str, list[str]]:
    """What the lab computes now, formatted as the lesson prints it. The lesson quotes some of these and the lab
    prints them all; no other computed number may appear in the lesson."""
    d = lab.analyse()
    inputs, nat, damping, other = d["inputs"], d["natural"], d["damping"], d["same_frequency_other_impedance"]
    cases = {case["name"]: case for case in d["step_response"]["cases"]}
    return {SLUG: [
        f(1e6 * v(inputs["inductance"]), 0, MU + "H"), f(1e6 * v(inputs["capacitance"]), 0, MU + "F"),
        f(v(inputs["resistance"]), 1, "Ω"), f(v(inputs["voltage"]), 0, "V"), f(v(inputs["drive"]), 0, "V"),
        f(v(nat["angular_frequency"]), 0, "rad/s"), f(v(nat["frequency"]), 0, "Hz"), f(v(nat["characteristic_impedance"]), 2, "Ω"),
        f(v(d["lossless"]["current_amplitude"]), 2, "A"),
        f(1e6 * v(other["inductance"]), 0, MU + "H"), f(1e6 * v(other["capacitance"]), 0, MU + "F"),
        f(v(other["characteristic_impedance"]), 2, "Ω"), f(v(other["current_amplitude"]), 2, "A"),
        f(v(damping["quality_factor"]), 2), f(v(damping["damping_ratio"]), 3),
        f(v(damping["same_resistor_in_series_with_the_inductor"]["quality_factor"]), 2),
        f(v(cases["critically damped"]["resistance"]), 2, "Ω"), f(v(cases["overdamped"]["resistance"]), 2, "Ω"),
        f(v(damping["ringing_frequency"]), 0, "Hz"), f(100 * v(damping["overshoot"]), 0, "%"), f(v(damping["peak_voltage"]), 1, "V"),
        f(1e3 * v(damping["envelope_time_constant"]), 2, "ms"), f(1e3 * v(damping["envelope_at_one_percent_after"]), 2, "ms"),
        f(v(d["driven"]["steady_amplitude"]), 2, "V"),
    ]}


class WorkedExampleNumbers(unittest.TestCase):
    def test_every_number_taught_is_what_the_lab_computes(self):
        checks.numbers_come_from_the_lab(self, text, quoted_numbers(), GIVEN)

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        nat, damping, loop = d["natural"], d["damping"], d["lossless"]
        # The two energies add up to a constant, and each is the whole when the other is zero.
        for row in loop["curve"]:
            self.assertAlmostEqual(v(row["capacitor_energy"]) + v(row["inductor_energy"]), v(loop["energy"]), places=12)
        quarter = loop["curve"][len(loop["curve"]) // 8]
        self.assertAlmostEqual(v(quarter["time"]), v(nat["period"]) / 4)
        self.assertAlmostEqual(v(quarter["voltage"]), 0.0, places=9)
        self.assertAlmostEqual(v(quarter["inductor_energy"]), v(loop["energy"]))
        # The characteristic impedance is the ratio of the two amplitudes; the second pair has the same frequency.
        self.assertAlmostEqual(v(loop["voltage_amplitude"]) / v(loop["current_amplitude"]), v(nat["characteristic_impedance"]))
        other = d["same_frequency_other_impedance"]
        self.assertAlmostEqual(v(other["frequency"]), v(nat["frequency"]))
        self.assertAlmostEqual(v(d["inputs"]["voltage"]) / v(other["current_amplitude"]), v(other["characteristic_impedance"]))
        # Q = R / Z0 for the load across the capacitor, the reciprocal for the same resistor in series.
        self.assertAlmostEqual(v(damping["quality_factor"]), v(d["inputs"]["resistance"]) / v(nat["characteristic_impedance"]))
        self.assertAlmostEqual(v(damping["damping_ratio"]), 1 / (2 * v(damping["quality_factor"])))
        self.assertAlmostEqual(v(damping["same_resistor_in_series_with_the_inductor"]["quality_factor"]), 1 / v(damping["quality_factor"]))
        # Critical damping at R = Z0 / 2; all three cases end at the step voltage; the heavier load is the more damped.
        cases = d["step_response"]["cases"]
        self.assertAlmostEqual(v(cases[1]["resistance"]), v(nat["characteristic_impedance"]) / 2)
        self.assertEqual([c["case"] for c in cases], ["underdamped", "critically damped", "overdamped"])
        for case in cases:
            self.assertAlmostEqual(v(case["curve"][-1]["voltage"]), 12.0, delta=0.05)
        self.assertGreater(v(cases[0]["resistance"]), v(cases[1]["resistance"]))
        self.assertGreater(v(cases[1]["resistance"]), v(cases[2]["resistance"]))
        # The ringing is a little slower than the natural frequency; the envelope has the time constant 2 R C.
        self.assertLess(v(damping["ringing_frequency"]), v(nat["frequency"]))
        self.assertGreater(v(damping["ringing_frequency"]), 0.99 * v(nat["frequency"]))
        self.assertAlmostEqual(v(damping["envelope_time_constant"]), 2 * v(d["inputs"]["resistance"]) * v(d["inputs"]["capacitance"]))
        self.assertAlmostEqual(v(damping["peak_voltage"]), 12.0 * (1 + v(damping["overshoot"])))
        # Driven at the natural frequency the swing levels off at Q times the drive, where heat and feed are equal.
        driven = d["driven"]
        self.assertAlmostEqual(v(driven["frequency"]), v(nat["frequency"]))
        self.assertAlmostEqual(v(driven["steady_amplitude"]), v(damping["quality_factor"]) * v(driven["drive_amplitude"]))
        self.assertAlmostEqual(v(driven["largest_voltage_in_the_last_period_shown"]), v(driven["steady_amplitude"]), delta=0.01)
        per_period = driven["energy_per_period_in_steady_state"]
        self.assertAlmostEqual(v(per_period["fed_in"]), v(per_period["turned_to_heat"]))
        # The switching frequency of the converter lies far above the natural frequency of its filter.
        self.assertGreater(100e3 / v(nat["frequency"]), 50.0)

    def test_the_buck_lesson_says_what_this_lesson_says_about_it(self):
        buck = (ROOT / BUCK).read_text(encoding="utf-8")
        damping = lab.analyse()["damping"]
        self.assertIn(f"peaks at {f(v(damping['peak_voltage']), 1, 'V')}", buck)
        self.assertIn(f"= {f(v(damping['damping_ratio']), 3)}", buck)
        self.assertIn("ringing of parasitic capacitance and inductance at the switch node", buck)
        for language in ("en", "zh-CN"):
            self.assertIn(f(v(damping["peak_voltage"]), 1, "V"), text(SLUG, language).partition("</details>")[2])

    def test_self_check_answers(self):
        l, c = 10e-6, 1e-6
        w0, z0 = 1 / math.sqrt(l * c), math.sqrt(l / c)
        z_filter = math.sqrt(150e-6 / 100e-6)
        answers = [f(w0, 0, "rad/s"), f(w0 / (2 * math.pi) / 1e3, 1, "kHz"), f(z0, 2, "Ω"), f(5 / z0, 2, "A"), f(10 / z0, 2),
                   f(z0 / (2 * 10), 3), f(z0 / 2, 2, "Ω"), f(z_filter / 0.1, 1), f(48 / z_filter, 1), f(48 / z_filter, 1, "V")]
        for language in ("en", "zh-CN"):
            body = text(SLUG, language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"{language}: the answers do not hold {string!r}")
        # The lab gives the same for the loop of the questions and for the lightly loaded filter.
        loop = lab.analyse(l=l, c=c, r=10.0, v=5.0)
        self.assertEqual(f(v(loop["natural"]["frequency"]) / 1e3, 1, "kHz"), answers[1])
        self.assertEqual(f(v(loop["lossless"]["current_amplitude"]), 2, "A"), answers[3])
        self.assertEqual(f(v(loop["damping"]["damping_ratio"]), 3), answers[5])
        self.assertTrue(loop["damping"]["rings"])
        self.assertEqual(f(v(loop["damping"]["critical_resistance"]), 2, "Ω"), answers[6])
        self.assertEqual(f(v(lab.analyse(r=0.1)["damping"]["same_resistor_in_series_with_the_inductor"]["quality_factor"]), 1), answers[7])
        self.assertEqual(f(v(lab.analyse(r=48.0)["driven"]["steady_amplitude"]), 1, "V"), answers[9])


class EditionsInStep(unittest.TestCase):
    def test_english_and_chinese_have_the_same_structure_and_numbers(self):
        checks.editions_in_step(self, text, LESSONS)

    def test_figures_follow_the_language(self):
        checks.figures_follow_the_language(self, text, LESSONS)


class FigureTests(unittest.TestCase):
    def test_committed_figures_are_what_the_script_draws(self):
        outputs = figures.build()
        for relative, content in outputs.items():
            self.assertEqual((ROOT / relative).read_text(encoding="utf-8"), content, f"{relative} is stale: run scripts/build_resonance_figures.py")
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

    def test_the_circuit_is_a_placeholder_and_nothing_else_is(self):
        for path in sorted((ROOT / figures.OUT).glob("*.svg")):
            content = path.read_text(encoding="utf-8")
            self.assertEqual("Placeholder 'r1-circuit'" in content or "占位图“r1-circuit”" in content, path.name.startswith("r1-circuit."), path.name)

    def test_the_curves_are_those_of_the_lab(self):
        d = lab.analyse()
        wide = (ROOT / figures.OUT / "r1-energy.svg").read_text(encoding="utf-8")
        self.assertIn(f"{1e3 * v(d['lossless']['energy']):.1f} mJ", wide)
        swing = re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / "r1-swing.svg").read_text(encoding="utf-8"))
        self.assertIn(f"{v(d['lossless']['current_amplitude']):.2f} A", swing)
        cases = re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / "r1-cases.svg").read_text(encoding="utf-8"))
        for case in d["step_response"]["cases"]:
            self.assertIn(f"{load_text(v(case['resistance']))} Ω", cases)
        self.assertIn(f"{v(d['damping']['peak_voltage']):.1f} V", cases)
        build_up = re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / "r1-build-up.svg").read_text(encoding="utf-8"))
        self.assertIn(f"{v(d['driven']['steady_amplitude']):.2f} V", build_up)
        self.assertIn(f"{v(d['natural']['frequency']):.0f} Hz", build_up)


class InteractiveFigure(unittest.TestCase):
    """The contract of docs/website-integration.md: frames beside the plain figure and one manifest."""

    def setUp(self):
        self.schema = json.loads((ROOT / interactive.SCHEMA_PATH).read_text(encoding="utf-8"))
        self.folder = ROOT / figures.OUT
        self.rows = lab.analyse()["against_load"]

    def test_the_figure_follows_the_contract(self):
        data = interactive.check(self.folder / "r1-load.interactive.json", self.schema)
        self.assertEqual((data["parameter"]["kind"], data["parameter"]["id"], len(data["steps"])), ("range", "load", len(self.rows)))
        self.assertTrue(7 <= len(data["steps"]) <= 9)
        self.assertEqual(data["languages"], ["en", "zh-CN"])
        self.assertEqual(data["steps"][data["default"]]["frame"], data["figure"])  # the default step is the plain figure
        self.assertEqual(data["steps"][data["default"]]["number"], 4.8)
        for step in data["steps"]:
            self.assertLessEqual(len(step["readouts"]), interactive.MAX_READOUTS)
            self.assertRegex(step["alt"]["zh-CN"], r"[\u4e00-\u9fff]")
        # The lesson links one interactive figure, and links it as a plain figure.
        linked = [Path(target).name for _, target in checks.catalogue.IMAGE.findall(text())]
        self.assertEqual([name for name in linked if (self.folder / name.replace(".svg", ".interactive.json")).is_file()], ["r1-load.svg"])
        for language, clause in (("en", "on the website the load can be changed"), ("zh-CN", "网站上可调")):
            self.assertIn(clause, text(SLUG, language))

    def test_every_frame_shows_what_the_lab_computes(self):
        data = json.loads((self.folder / "r1-load.interactive.json").read_text(encoding="utf-8"))
        self.assertEqual([step["number"] for step in data["steps"]], [v(row["resistance"]) for row in self.rows])
        self.assertEqual([step["value"]["en"] for step in data["steps"]], [f"{load_text(v(row['resistance']))} Ω" for row in self.rows])
        # The steps hold the load of the lesson and the critically damped load, from heavily to lightly damped.
        self.assertEqual([row["case"] for row in self.rows], ["overdamped", "critically damped"] + ["underdamped"] * (len(self.rows) - 2))
        self.assertAlmostEqual(v(self.rows[1]["resistance"]), v(lab.analyse()["damping"]["critical_resistance"]))
        # The first step is the overdamped load of Figure 5.
        self.assertEqual(v(self.rows[0]["resistance"]), v(lab.analyse()["step_response"]["cases"][2]["resistance"]))
        for step, row in zip(data["steps"], self.rows):
            quality, overshoot = f(v(row["quality_factor"]), 2), f(100 * v(row["overshoot"]), 0, "%")
            ringing = f(v(row["ringing_frequency"]), 0, "Hz") if row["rings"] else None
            self.assertEqual([r["value"]["en"] for r in step["readouts"]], [quality, overshoot, ringing or "none"])
            self.assertEqual([r["value"]["zh-CN"] for r in step["readouts"]], [quality, overshoot, ringing or "无"])
            self.assertEqual([r["label"]["en"] for r in step["readouts"]], ["Quality factor", "Overshoot", "Ringing frequency"])
            self.assertEqual([r["label"]["zh-CN"] for r in step["readouts"]], ["品质因数", "超调量", "振荡频率"])
            self.assertNotRegex(step["alt"]["zh-CN"] + step["alt"]["en"], "欧|ohms")
            self.assertIn(quality, step["alt"]["en"])
            self.assertIn(quality, step["alt"]["zh-CN"])
            for name, file in interactive.variants(self.folder, step["frame"], data["languages"]).items():
                content = re.sub(r"<[^>]+>", "", file.read_text(encoding="utf-8"))
                shown = [f"{load_text(v(row['resistance']))} Ω", quality, overshoot] + ([ringing] if ringing else [])
                self.assertEqual("envelope through the peaks" in content or "经过各峰值的包络线" in content, row["rings"], file.name)
                for number in shown:
                    self.assertIn(number, content, f"{file.name} does not show {number}")
                if not ringing:
                    self.assertTrue("no ringing" in content or "不振荡" in content, file.name)
        # The plain figure is the frame of the load of the lesson.
        plain = re.sub(r"<[^>]+>", "", (self.folder / "r1-load.svg").read_text(encoding="utf-8"))
        damping = lab.analyse()["damping"]
        for number in (f(v(damping["quality_factor"]), 2), f(100 * v(damping["overshoot"]), 0, "%"), f(v(damping["ringing_frequency"]), 0, "Hz")):
            self.assertIn(number, plain)

    def test_the_curve_of_a_frame_is_the_curve_of_the_lab(self):
        # The peak marker of each ringing frame stands where the lab puts the first peak: the frames differ in it.
        data = json.loads((self.folder / "r1-load.interactive.json").read_text(encoding="utf-8"))
        polylines = set()
        for step in data["steps"]:
            content = (self.folder / f"{step['frame']}.svg").read_text(encoding="utf-8")
            longest = max(re.findall(r'<polyline points="([^"]+)"', content), key=len)
            self.assertEqual(len(longest.split()), lab.SAMPLES + 1)
            polylines.add(longest)
        self.assertEqual(len(polylines), len(data["steps"]))


class Registration(unittest.TestCase):
    def test_the_lesson_is_registered_in_the_picture_first_form(self):
        lessons = {row["slug"]: row for row in checks.catalogue.build()[checks.catalogue.LESSONS_OUT]["lessons"]}
        for suffix, language in (("", "en"), ("-zh", "zh-CN")):
            row = lessons[SLUG + suffix]
            self.assertEqual((row["format"], row["language"], row["module"]), ("aipe-lesson-v3", language, "f.dynamics"))
            self.assertEqual(row["labs"], ["labs/foundations/rlc_resonance.py"])
            self.assertEqual(row["status"], "draft")
            self.assertEqual(row["level"], "undergraduate")
            self.assertEqual(row["translations"], {"en": SLUG, "zh-CN": SLUG + "-zh"})
            self.assertEqual(row["prerequisites"], ["capacitors-inductors-and-rc-rl-transients" + suffix])
            self.assertEqual(row["next"], ["periodic-waveforms-average-rms-and-harmonics" + suffix])
            self.assertEqual(row["academic_references"], ["mit-6-002-2007"])
        self.assertEqual(lessons[SLUG + "-zh"]["translation_status"], "machine-translation")
        self.assertEqual(lessons[SLUG]["sources_verification"], "not-verified-online")

    def test_the_lesson_says_what_kind_of_result_it_gives(self):
        self.assertIn("not a measurement", text())
        self.assertIn("不是测量值", text(SLUG, "zh-CN"))

    def test_the_bode_lesson_is_linked_and_the_planned_lesson_is_not(self):
        for language, names in (("en", ("transfer functions and Bode plots", "planned lesson on soft switching")),
                                ("zh-CN", ("传递函数与 Bode 图", "计划中关于软开关"))):
            body = text(SLUG, language)
            for name in names:
                self.assertIn(name, body)
            self.assertIn("../signals/transfer-functions-and-bode-plots" + (".md" if language == "en" else ".zh-CN.md"), body)
            self.assertNotIn("soft-switching-zvs-and-zcs", body)
            self.assertIn("No AIPE tool is needed for this lesson." if language == "en" else "本课不需要任何 AIPE 工具。", body)


if __name__ == "__main__":
    unittest.main()
