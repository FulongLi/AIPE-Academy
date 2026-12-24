"""The pilot module "Three-phase inverter and modulation": every number quoted in a worked example is computed by
its lab, the English and Chinese editions are in step, the figures are current, safe to serve and referenced, and
the build refuses lessons that break the picture-first form."""
import dataclasses
import importlib.util
import json
import math
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest
import xml.dom.minidom

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(ROOT / "scripts"))

import inverter_core as core  # noqa: E402
import inverter_currents as currents_lab  # noqa: E402
import inverter_dq_current_loop as dq_lab  # noqa: E402
import inverter_spwm as spwm_lab  # noqa: E402
import inverter_switching_states as states_lab  # noqa: E402
import inverter_zero_sequence as zero_lab  # noqa: E402
import build_inverter_figures as figures  # noqa: E402

spec = importlib.util.spec_from_file_location("catalogue", ROOT / "scripts/build_catalogue.py")
catalogue = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalogue)

FOLDER = ROOT / "curriculum/power-electronics/ac-dc-and-dc-ac"
LESSONS = ("two-level-inverter-switching-states", "sine-triangle-pwm", "third-harmonic-injection-and-svm",
           "inverter-device-and-dc-link-currents", "dq-frame-and-current-loop")
MINUS = "\u2212"


def text(slug: str, language: str = "en") -> str:
    return (FOLDER / f"{slug}{'.zh-CN' if language == 'zh-CN' else ''}.md").read_text(encoding="utf-8")


def f(value: float, digits: int, unit: str = "", sign: bool = False) -> str:
    """A number as the lessons print it: fixed decimals, a real minus sign, a space before the unit."""
    body = f"{value:+.{digits}f}" if sign else f"{value:.{digits}f}"
    return body.replace("-", MINUS) + (f" {unit}" if unit else "")


def quoted_numbers() -> dict[str, list[str]]:
    """For each lesson: the strings its text must contain, formatted from what the labs compute now."""
    op = core.OperatingPoint()
    states = states_lab.analyse(800.0)
    v2 = next(s for s in states["states"] if s["name"] == "V2")
    six = states["six_step"]
    fifth = next(h for h in six["harmonics"] if h["order"] == 5)
    per_volt = states_lab.six_step(1.0)["line_voltage_fundamental_rms"]["value"]
    lesson_1 = [
        f(v2["phase_voltages_vs_n"]["a"]["value"], 0, "V", True), f(v2["phase_voltages_vs_n"]["c"]["value"], 0, "V", True),
        f(v2["common_mode_voltage_nO"]["value"], 0, "V", True), f(six["phase_voltage_fundamental_peak"]["value"], 1, "V"),
        f(six["line_voltage_fundamental_rms"]["value"], 1, "V"), f(six["line_voltage_rms"]["value"], 1, "V"),
        f(100 * six["line_voltage_thd"]["value"], 1, "%"), f(fifth["line_voltage_rms"]["value"], 1, "V"),
        f(400.0 / per_volt, 0, "V"),
    ]
    spwm = spwm_lab.analyse(op)
    point, groups = spwm["operating_point"], {g["order"]: g for g in spwm["harmonics"]["carrier_groups"]}
    lesson_2 = [
        f(point["source_phase_voltage_peak"]["value"], 1, "V"), f(point["phase_current_peak"]["value"], 2, "A"),
        f(point["phase_current_rms"]["value"], 2, "A"), f(point["inductor_reactance"]["value"], 3, "Ω"),
        f(point["inductor_voltage_peak"]["value"], 1, "V"), f(point["bridge_phase_voltage_peak"]["value"], 1, "V"),
        f(point["bridge_voltage_lead_angle"]["value"], 2) + "°", f(point["modulation_index"]["value"], 3),
        f(point["modulation_index_without_inductor_drop"]["value"], 3), f(spwm["linear_range"]["line_voltage_rms_at_limit"]["value"], 1, "V"),
        f(100 * spwm["linear_range"]["fraction_of_six_step_at_limit"]["value"], 1, "%"),
        f(groups[199]["line_voltage_rms"]["value"], 1, "V"), f(groups[401]["line_voltage_rms"]["value"], 1, "V"),
        f(spwm["current_ripple"]["ripple_rms"]["value"], 2, "A"), f(100 * spwm["current_ripple"]["ripple_rms_over_fundamental_rms"]["value"], 1, "%"),
        f(100 * spwm["line_voltage"]["thd"]["value"], 0, "%"),
    ]
    zero = zero_lab.analyse(op, 620.0)
    schemes, dwell = zero["schemes"], zero["space_vector"]["example_at_20_deg"]["space_vector_formula"]
    lesson_3 = [
        f(schemes["thi"]["reference_peak"]["value"], 3), f(schemes["spwm"]["minimum_dc_link_voltage_for_this_point"]["value"], 1, "V"),
        f(schemes["svm"]["minimum_dc_link_voltage_for_this_point"]["value"], 1, "V"), f(zero["sagging_dc_link"]["modulation_index_needed"]["value"], 3),
        f(zero["sagging_dc_link"]["reference_peak"]["svm"]["value"], 3), f(schemes["spwm"]["line_voltage_rms_at_limit"]["value"], 1, "V"),
        f(schemes["svm"]["line_voltage_rms_at_limit"]["value"], 1, "V"), f(dwell["d1"], 3), f(dwell["d2"], 3), f(dwell["d0"], 3),
        f(schemes["spwm"]["line_voltage_fundamental_rms"]["value"], 1, "V"), f(schemes["thi"]["pole_voltage_third_harmonic_peak"]["value"], 1, "V"),
        f(schemes["svm"]["pole_voltage_third_harmonic_peak"]["value"], 1, "V"), f(schemes["spwm"]["phase_current_ripple_rms"]["value"], 2, "A"),
        f(schemes["thi"]["phase_current_ripple_rms"]["value"], 2, "A"), f(schemes["svm"]["phase_current_ripple_rms"]["value"], 2, "A"),
        f(100 * zero["gain_in_linear_range"]["value"], 1, "%"), f(schemes["svm"]["modulation_index_limit"]["value"], 3),
        f(schemes["svm"]["reference_peak_per_modulation_index"]["value"], 3),
    ]
    currents = currents_lab.analyse(op, run_ngspice=False)
    closed, model, stress = currents["closed_forms"], currents["switched_model"], currents["device_stress"]
    position, loss = model["high_side_position"], stress["conduction_loss_example"]
    lesson_4 = [
        f(currents["operating_point"]["displacement_factor_at_bridge"]["value"], 3),
        f(op.modulation_index * op.bridge_displacement_factor, 3),
        f(closed["forward_current_avg"]["value"], 2, "A"), f(closed["forward_current_rms"]["value"], 2, "A"),
        f(closed["reverse_current_avg"]["value"], 2, "A"), f(closed["reverse_current_rms"]["value"], 2, "A"),
        f(closed["dc_link_current_avg"]["value"], 1, "A"), f(closed["dc_link_capacitor_current_rms"]["value"], 2, "A"),
        f(closed["dc_link_capacitor_current_rms"]["value"] / (op.current_peak / math.sqrt(2.0)), 2),
        f(position["forward_current_rms"]["value"], 2, "A"), f(model["dc_link_capacitor_current_rms"]["value"], 2, "A"),
        f(stress["peak_current"]["value"], 1, "A"), f(position["position_current_rms"]["value"], 2) + "²",
        f(loss["mosfet_position"]["loss"]["value"], 1, "W"), f(loss["igbt_with_diode_position"]["igbt_loss"]["value"], 2, "W"),
        f(loss["igbt_with_diode_position"]["diode_loss"]["value"], 2, "W"), f(loss["igbt_with_diode_position"]["loss"]["value"], 1, "W"),
    ]
    dq = dq_lab.analyse(op)
    state, margins, step = dq["steady_state"], dq["margins"], dq["step_response"]
    tenth = next(row for row in dq["bandwidth_sweep"] if row["crossover_target"] == "f_sw / 10")
    lesson_5 = [
        f(dq["transform"]["v_d"]["value"], 1, "V"), f(state["i_d"]["value"], 2, "A"), f(state["i_q"]["value"], 2, "A"),
        f(dq["transform"]["reactive_power"]["value"] / 1000.0, 2, "kvar"), f(state["bridge_voltage_d"]["value"], 1, "V"),
        f(state["bridge_voltage_q"]["value"], 1, "V"), f(state["bridge_voltage_magnitude"]["value"], 1, "V"),
        f(state["modulation_index"]["value"], 3), f(dq["controller"]["kp"]["value"], 2, "V/A"),
        f(dq["controller"]["ki"]["value"], 1, "V/(A·s)"), f(margins["phase_margin_delay_estimate"]["value"], 1) + "°",
        f(margins["gain_crossover"]["value"], 1, "Hz"), f(margins["phase_margin"]["value"], 1) + "°",
        f(margins["gain_margin"]["value"], 1, "dB"), f(100 * step["overshoot"]["value"], 1, "%"),
        f(1000 * step["settling_time_2_percent"]["value"], 2, "ms"), f(step["i_q_peak_deviation_with_decoupling"]["value"], 2, "A"),
        f(step["i_q_peak_deviation_without_decoupling"]["value"], 2, "A"), f(tenth["phase_margin"]["value"], 1) + "°",
        f(100 * tenth["step_overshoot"]["value"], 0, "%"), f(1000 * step["rise_time_10_90"]["value"], 1, "ms"),
        f(dq["transform"]["power_invariant_convention_for_comparison"]["v_d"]["value"], 0, "V"),
        f(step["bridge_voltage_peak"]["value"], 0, "V"), f(1000 * op.l_phase / 0.02, 0, "ms"),
    ]
    return dict(zip(LESSONS, (lesson_1, lesson_2, lesson_3, lesson_4, lesson_5)))


class WorkedExampleNumbers(unittest.TestCase):
    def test_every_quoted_number_is_what_the_lab_computes(self):
        for slug, strings in quoted_numbers().items():
            for language in ("en", "zh-CN"):
                body = text(slug, language)
                for string in strings:
                    self.assertIn(string, body, f"{slug} ({language}) does not quote the lab value {string!r}")

    def test_statements_about_agreement_hold(self):
        op = core.OperatingPoint()
        currents = currents_lab.analyse(op, run_ngspice=False)
        # Lesson 4 says: "The closed forms are within about 0.2 %."
        self.assertLess(max(abs(v["value"]) for v in currents["difference_closed_form_vs_switched_model"].values()), 0.0021)
        # Lesson 5 says: unstable at f_sw / 6, usable at f_sw / 20.
        sweep = {row["crossover_target"]: row for row in dq_lab.analyse(op)["bandwidth_sweep"]}
        self.assertFalse(sweep["f_sw / 6"]["stable"])
        self.assertTrue(sweep["f_sw / 20"]["stable"])
        # Lesson 3 asks whether 570 V is enough: it is not, 580 V is.
        self.assertGreater(dataclasses.replace(op, v_dc=570.0).modulation_index, core.LINEAR_LIMIT["svm"])
        self.assertLess(dataclasses.replace(op, v_dc=580.0).modulation_index, core.LINEAR_LIMIT["svm"])
        # Lesson 2 says the inductor impedance is about 200 times larger at the switching frequency.
        self.assertEqual(op.pulses, 201)

    def test_self_check_answers(self):
        self.assertAlmostEqual(math.sqrt(3.0 / 8.0) * 0.9 * 600.0, 331.0, delta=0.5)                      # lesson 2, question 1
        self.assertAlmostEqual(core.duty_cycle(0.5), 0.75)                                                # lesson 2, question 2
        self.assertAlmostEqual(700.0 / math.sqrt(2.0), 495.0, delta=0.5)                                  # lesson 3, question 2
        dwell = zero_lab.space_vector_dwell(1.0, math.radians(30.0))
        self.assertAlmostEqual(dwell["d1"], 0.433, places=3)                                              # lesson 3, question 5
        self.assertAlmostEqual(dwell["d0"], 0.134, places=3)
        closed = core.closed_form_currents(30.0, 1.0, 0.5)
        self.assertAlmostEqual(closed["forward_avg"], 6.65, places=2)                                     # lesson 4, question 2
        self.assertAlmostEqual(closed["forward_rms"], 12.7, places=1)
        self.assertAlmostEqual(1.5 * 326.6 * 10.0 / 1000.0, 4.90, places=2)                               # lesson 5, question 2
        self.assertAlmostEqual(90.0 - 360.0 * 1000.0 * 1.5 / 20000.0, 63.0)                               # lesson 5, question 4
        self.assertAlmostEqual(core.phase_voltages((1, 0, 0), 600.0)[0], 400.0)                           # lesson 1, question 3
        self.assertAlmostEqual(core.phase_voltages((1, 0, 0), 600.0)[1], -200.0)


class EditionsInStep(unittest.TestCase):
    def test_english_and_chinese_have_the_same_structure_and_numbers(self):
        for slug in LESSONS:
            en, zh = text(slug), text(slug, "zh-CN")
            for edition in (en, zh):
                self.assertGreater(edition.count("$$"), 20, f"{slug}: the mathematics delimiters are missing")
                self.assertEqual(edition.count("$$") % 2, 0, slug)
                self.assertIsNone(re.search(r"\d{4,}[A-Za-z\\]", edition), f"{slug}: a number runs into a symbol")
            self.assertEqual(en.count("$$"), zh.count("$$"), slug)
            sections_en, sections_zh = catalogue.split_sections(en), catalogue.split_sections(zh)
            self.assertEqual(len(sections_en), len(sections_zh), slug)
            self.assertEqual(len(catalogue.IMAGE.findall(en)), len(catalogue.IMAGE.findall(zh)), slug)
            display = r"^\$\$\s*$.*?^\$\$\s*$"
            maths_en = [re.sub(r"\\text\{[^}]*\}", "", m) for m in re.findall(display, en, flags=re.S | re.M)]
            maths_zh = [re.sub(r"\\text\{[^}]*\}", "", m) for m in re.findall(display, zh, flags=re.S | re.M)]
            self.assertEqual(maths_en, maths_zh, f"{slug}: display equations differ between the editions")
            self.assertEqual(re.findall(r"```sh\n(.*?)```", en, flags=re.S), re.findall(r"```sh\n(.*?)```", zh, flags=re.S), slug)
            number = r"\d+\.\d+|\d{2,}"  # single digits may be written as words in one language
            for (heading_en, body_en), (_, body_zh) in zip(sections_en[:-1], sections_zh[:-1]):
                strip = lambda body: re.sub(r"!\[[^\]]*\]\([^)]*\)", "", body)
                self.assertEqual(sorted(re.findall(number, strip(body_en))), sorted(re.findall(number, strip(body_zh))),
                                 f"{slug}: numbers differ in section '{heading_en}'")

    def test_figures_follow_the_language(self):
        for slug in LESSONS:
            names_en = [Path(target).name for _, target in catalogue.IMAGE.findall(text(slug))]
            names_zh = [Path(target).name for _, target in catalogue.IMAGE.findall(text(slug, "zh-CN"))]
            self.assertEqual([n.replace(".svg", ".zh-CN.svg") for n in names_en], names_zh, slug)


class FigureTests(unittest.TestCase):
    def test_committed_figures_are_what_the_script_draws(self):
        outputs = figures.build()
        for relative, content in outputs.items():
            self.assertEqual((ROOT / relative).read_text(encoding="utf-8"), content, f"{relative} is stale: run scripts/build_inverter_figures.py")
        committed = {p.name for p in (ROOT / figures.OUT).glob("*.svg")}
        self.assertEqual(committed, {Path(r).name for r in outputs})

    def test_every_figure_is_used_and_every_use_exists(self):
        used = set()
        for slug in LESSONS:
            for language in ("en", "zh-CN"):
                used |= {Path(target).name for _, target in catalogue.IMAGE.findall(text(slug, language))}
        # Each figure a lesson links has a narrow twin for phones; nothing else is committed.
        self.assertEqual(used | {name[:-4] + ".narrow.svg" for name in used}, {p.name for p in (ROOT / figures.OUT).glob("*.svg")})

    def test_figures_are_static_accessible_vector_images(self):
        for path in sorted((ROOT / figures.OUT).glob("*.svg")):
            content = path.read_text(encoding="utf-8")
            document = xml.dom.minidom.parseString(content)
            root = document.documentElement
            self.assertEqual(root.tagName, "svg", path.name)
            self.assertTrue(root.getAttribute("viewBox"), path.name)
            self.assertEqual(root.getAttribute("viewBox").split()[2], "440", path.name)
            narrow = path.name.endswith(".narrow.svg")
            shown = float(root.getAttribute("width"))
            self.assertEqual(shown, 340.0 if narrow else 720.0, path.name)
            # Text between 11 and 15 px at the width the edition is shown at.
            for size in re.findall(r"font-size:([0-9.]+)px", content):
                self.assertTrue(10.95 <= float(size) * shown / 440.0 <= 15.05, f"{path.name}: text of {float(size) * shown / 440.0:.1f} px")
            self.assertNotIn('class="bg"', content, path.name)  # no frame and no background: the page supplies the card
            self.assertTrue(document.getElementsByTagName("title")[0].firstChild.data.strip(), path.name)
            self.assertGreater(len(document.getElementsByTagName("desc")[0].firstChild.data), 30 if ".zh-CN" in path.name else 60, path.name)
            self.assertIn("#1f6f9c", content, path.name)  # the shared AIPE figure palette, light only
            self.assertNotIn("prefers-color-scheme", content, path.name)
            # What the website refuses in an imported image, and anything fetched from elsewhere.
            self.assertIsNone(re.search(r"<\s*(?:script|foreignObject|image|use)\b|\bon\w+\s*=|(?:href|src)\s*=", content, re.I), path.name)
            self.assertNotIn("{{", content, path.name)
            self.assertNotIn("{%", content, path.name)
            if path.name.endswith(".zh-CN.svg"):
                self.assertRegex(document.getElementsByTagName("title")[0].firstChild.data, r"[\u4e00-\u9fff]", path.name)


class PictureFirstFormRules(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for path in ("schemas", "curriculum", "references", "labs", "assets"):
            shutil.copytree(ROOT / path, self.root / path)
        self.lesson = self.root / "curriculum/power-electronics/ac-dc-and-dc-ac/sine-triangle-pwm.md"

    def tearDown(self):
        self.temp.cleanup()

    def rewrite(self, function, path: Path | None = None) -> None:
        path = path or self.lesson
        path.write_text(function(path.read_text(encoding="utf-8")), encoding="utf-8")

    def refused(self, pattern: str) -> None:
        with self.assertRaisesRegex(ValueError, pattern):
            catalogue.build(self.root)

    def test_the_pilot_lessons_are_registered_in_the_form(self):
        lessons = {row["slug"]: row for row in catalogue.build()[catalogue.LESSONS_OUT]["lessons"]}
        for slug in LESSONS:
            for suffix, language in (("", "en"), ("-zh", "zh-CN")):
                row = lessons[slug + suffix]
                self.assertEqual((row["format"], row["language"], row["module"]), ("aipe-lesson-v3", language, "pe.inverters"))
                self.assertTrue(row["labs"])
                self.assertEqual(row["translations"], {"en": slug, "zh-CN": slug + "-zh"})
            self.assertEqual(lessons[slug + "-zh"]["translation_status"], "machine-translation")
            self.assertEqual(lessons[slug]["sources_verification"], "not-verified-online")

    def test_section_without_a_figure_is_refused(self):
        self.rewrite(lambda t: re.sub(r"!\[[^\]]*\]\([^)]*l2-duty-cycle\.svg\)\n", "", t))
        self.refused("exactly one figure")

    def test_missing_caption_is_refused(self):
        self.rewrite(lambda t: t.replace("*Figure 2.", "Figure 2."))
        self.refused("without a caption")

    def test_missing_alternative_text_is_refused(self):
        self.rewrite(lambda t: re.sub(r"!\[[^\]]*\]\(([^)]*l2-spectrum\.svg)\)", r"![spectrum](\1)", t))
        self.refused("alternative text")

    def test_figure_outside_assets_is_refused(self):
        self.rewrite(lambda t: t.replace("../../../assets/power-electronics/three-phase-inverter/l2-spectrum.svg", "../../../labs/buck_open.py"))
        self.refused("vector image under assets")

    def test_wrong_sections_are_refused(self):
        self.rewrite(lambda t: t.replace("## Try it", "## Laboratory"))
        self.refused("picture-first lesson sections")

    def test_too_few_idea_sections_are_refused(self):
        self.rewrite(lambda t: re.sub(r"## Why the current is smooth.*?(?=## Worked example)", "", t, flags=re.S))
        self.rewrite(lambda t: re.sub(r"## Where the harmonics go.*?(?=## Worked example)", "", t, flags=re.S))
        self.refused("four to six idea sections")

    def test_four_objectives_are_refused(self):
        self.rewrite(lambda t: t.replace("## The key picture", "- One objective too many.\n\n## The key picture", 1))
        self.refused("three at most")

    def test_four_questions_are_refused(self):
        self.rewrite(lambda t: re.sub(r"^5\. The switching frequency is doubled.*\n", "", t, flags=re.M))
        self.refused("self-check questions")

    def test_long_paragraph_is_refused(self):
        self.rewrite(lambda t: t.replace("## Worked example\n", "## Worked example\n\nOne. Two. Three. Four.\n", 1))
        self.refused("more than 3 sentences")

    def test_too_many_words_are_refused(self):
        filler = "\n\n".join("These words only make the lesson longer than its form allows. " * 3 for _ in range(12))
        self.rewrite(lambda t: t.replace("## Worked example\n", "## Worked example\n\n" + filler + "\n", 1))
        self.refused("words outside captions")

    def test_chinese_lesson_must_use_chinese_figures(self):
        path = self.lesson.with_name("sine-triangle-pwm.zh-CN.md")
        self.rewrite(lambda t: t.replace("l2-spectrum.zh-CN.svg", "l2-spectrum.svg"), path)
        self.refused("Chinese edition of the figure")

    def test_figure_without_a_narrow_edition_is_refused(self):
        (self.root / "assets/power-electronics/three-phase-inverter/l2-spectrum.narrow.svg").unlink()
        self.refused("narrow edition")

    def test_lesson_without_a_lab_is_refused(self):
        path = self.root / "curriculum/catalogue.json"
        rows = json.loads(path.read_text(encoding="utf-8"))
        next(r for r in rows if r["slug"] == "sine-triangle-pwm")["labs"] = []
        path.write_text(json.dumps(rows), encoding="utf-8")
        self.refused("needs a lab")


if __name__ == "__main__":
    unittest.main()
