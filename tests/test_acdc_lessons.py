"""The picture-first lessons on diode rectifiers, power factor correction, the single-phase inverter, output filters
and multilevel inverters: every number taught is computed by its lab, the statements the lessons make about those
numbers hold, the labs stand on the inverter and boost labs they continue, the English and Chinese editions are in
step, the figures are current, safe to serve and referenced, and the five interactive figures follow their contract."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import boost_converter as boost_lab  # noqa: E402
import inverter_core as core  # noqa: E402
import inverter_output_filter as filter_lab  # noqa: E402
import multilevel_inverter as multilevel_lab  # noqa: E402
import pfc_boost as pfc_lab  # noqa: E402
import rectifier_diode as rectifier_lab  # noqa: E402
import single_phase_inverter as single_lab  # noqa: E402
import build_acdc_figures as figures  # noqa: E402
import picture_lesson_suite as suite  # noqa: E402
import visual_lesson_checks as checks  # noqa: E402

f, v = checks.f, suite.v
MU, OHM = "\u03bc", "\u03a9"
FOLDER = "curriculum/power-electronics/ac-dc-and-dc-ac"
RECTIFIER, PFC, SINGLE, FILTER, MULTI = ("diode-rectifiers-single-and-three-phase", "power-factor-correction-boost-rectifier",
                                         "single-phase-inverter-and-pwm", "output-filters-l-lc-lcl", "multilevel-inverters")
LESSONS = (RECTIFIER, PFC, SINGLE, FILTER, MULTI)
MODULE = {RECTIFIER: "pe.rectifiers", PFC: "pe.rectifiers", SINGLE: "pe.inverters", FILTER: "pe.inverters", MULTI: "pe.inverters"}
# The 800 V link of the inverter lessons is a given of the running design where a lesson only refers to it.
GIVEN = {RECTIFIER: ["800"], PFC: [], SINGLE: [], FILTER: [], MULTI: []}
INTERACTIVE = {RECTIFIER: {"r2-single": ("range", 7)}, PFC: {"p2-ripple": ("range", 6)}, SINGLE: {"v2-ripple": ("range", 5)},
               FILTER: {"f2-damping": ("range", 6)}, MULTI: {"n2-modulation": ("range", 5)}}


def text(slug: str, language: str = "en") -> str:
    return (ROOT / FOLDER / f"{slug}{'.zh-CN' if language == 'zh-CN' else ''}.md").read_text(encoding="utf-8")


def quoted_numbers() -> dict[str, list[str]]:
    r = rectifier_lab.analyse()
    s1, t3 = r["single_phase"], r["three_phase"]
    harmonic = {row["order"]: v(row["relative_to_fundamental"]) for row in t3["harmonics"]}
    lesson_rectifier = [
        f(v(r["inputs"]["voltage"]), 0, "V"), f(1e6 * v(r["inputs"]["capacitance"]), 0, MU + "F"), f(v(s1["peak_voltage"]), 0, "V"),
        f(v(s1["ripple"]), 0, "V"), f(1e3 * v(s1["conduction_time"]), 1, "ms"), f(v(s1["peak_current"]), 0, "A"), f(v(s1["rms_current"]), 1, "A"),
        f(v(s1["sine_current_for_the_same_power"]), 1, "A"), f(v(s1["power_factor"]), 2), f(v(r["inputs"]["line_voltage"]), 0, "V"),
        f(v(r["inputs"]["power_three"]) / 1e3, 0, "kW"), f(v(t3["average_voltage"]), 0, "V"), f(v(t3["dc_current"]), 1, "A"), f(v(t3["power_factor"]), 3),
        f(t3["ripple_frequency_multiple"] * v(r["inputs"]["frequency"]), 0, "Hz"), f(100 * harmonic[5], 0, "%"), f(100 * harmonic[7], 0, "%"),
    ]
    p = pfc_lab.analyse()
    lesson_pfc = [
        f(v(p["inputs"]["voltage"]), 0, "V"), f(v(p["inputs"]["v_out"]), 0, "V"), f(1e6 * v(p["inputs"]["inductance"]), 0, MU + "H"),
        f(1e6 * v(p["inputs"]["capacitance"]), 0, MU + "F"), f(v(p["inputs"]["switching_frequency"]) / 1e3, 0, "kHz"),
        f(v(p["line"]["current_rms"]), 2, "A"), f(v(p["line"]["peak_current"]), 2, "A"), f(v(p["duty"]["at_the_crest"]), 2),
        f(v(p["inductor"]["largest_ripple"]), 1, "A"), f(v(p["inductor"]["largest_ripple_at_line_voltage"]), 0, "V"),
        f(v(p["output"]["diode_average_current"]), 1, "A"), f(v(p["output"]["ripple"]), 1, "V"), f(v(p["output"]["ripple_frequency"]), 0, "Hz"),
        f(v(p["conduction"]["continuous_everywhere_above"]), 0, "W"),
    ]
    s = single_lab.analyse()
    lesson_single = [
        f(v(s["inputs"]["v_dc"]), 0, "V"), f(v(s["inputs"]["v_out"]), 0, "V"), f(v(s["modulation"]["switching_frequency"]) / 1e3, 2, "kHz"),
        f(v(s["modulation"]["modulation_index"]), 2), f(v(s["modulation"]["fundamental_peak"]), 0, "V"), f(v(s["bipolar"]["voltage_step"]), 0, "V"),
        f(v(s["bipolar"]["largest_harmonic_peak"]), 0, "V"), f(v(s["unipolar"]["largest_harmonic_peak"]), 0, "V"),
        f(v(s["unipolar"]["largest_harmonic_frequency"]) / 1e3, 2, "kHz"), f(v(s["bipolar"]["ripple_current_peak_to_peak"]), 2, "A"),
        f(v(s["unipolar"]["ripple_current_peak_to_peak"]), 2, "A"),
    ]
    d = filter_lab.analyse()
    lcl = d["lcl"]
    lesson_filter = [
        f(v(d["operating_point"]["phase_current_rms"]), 1, "A"), f(1e3 * v(d["inductor"]["inductance"]), 1, "mH"), f(v(d["inductor"]["ripple_rms"]), 2, "A"),
        f(100 * v(d["inductor"]["distortion"]), 1, "%"), f(1e3 * v(d["inputs"]["l_converter"]), 1, "mH"), f(v(lcl["converter_side_ripple_rms"]), 2, "A"),
        f(1e6 * v(d["inputs"]["capacitance"]), 0, MU + "F"), f(100 * v(lcl["capacitor_reactive_share"]), 1, "%"), f(1e3 * v(d["inputs"]["l_grid"]), 1, "mH"),
        f(v(lcl["resonance_frequency"]) / 1e3, 1, "kHz"), f(v(lcl["damping_resistor"]), 1, OHM), f(v(lcl["damping_loss"]), 1, "W"),
        f(100 * v(lcl["grid_distortion"]), 2, "%"),
    ]
    m = multilevel_lab.analyse()
    two, three, mid = m["two_level"], m["three_level"], m["midpoint"]
    lesson_multi = [
        f(2 * v(m["operating_point"]["half_link_voltage"]), 0, "V"), f(1e3 * v(m["inputs"]["phase_inductance"]), 1, "mH"),
        f(v(three["blocking_voltage"]), 0, "V"), f(v(two["blocking_voltage"]), 0, "V"), f(v(three["largest_harmonic_peak"]), 0, "V"),
        f(v(two["largest_harmonic_peak"]), 0, "V"), f(v(three["ripple_current_rms"]), 2, "A"), f(v(two["ripple_current_rms"]), 2, "A"),
        f(1e3 * v(m["comparison"]["inductance_for_the_same_ripple"]), 1, "mH"), f(v(mid["current_rms"]), 1, "A"), f(v(mid["frequency"]), 0, "Hz"),
        f(1e6 * v(m["inputs"]["link_capacitance"]), 0, MU + "F"), f(v(mid["half_voltage_ripple"]), 1, "V"),
    ]
    return dict(zip(LESSONS, (lesson_rectifier, lesson_pfc, lesson_single, lesson_filter, lesson_multi)))


class WorkedExampleNumbers(unittest.TestCase):
    def test_every_number_taught_is_what_the_lab_computes(self):
        checks.numbers_come_from_the_lab(self, text, quoted_numbers(), GIVEN, least=5)

    def test_statements_about_the_rectifiers_hold(self):
        r = rectifier_lab.analyse()
        s1, t3 = r["single_phase"], r["three_phase"]
        # The ripple estimate of the lesson is close to the exact value, and on the safe side.
        estimate = 1000.0 / (2 * 50.0 * 1000e-6 * v(s1["peak_voltage"]))
        self.assertTrue(v(s1["ripple"]) < estimate < 1.15 * v(s1["ripple"]))
        # "A larger capacitor gives less ripple, a shorter pulse and a higher peak" - and a lower power factor.
        rows = r["against_capacitance"]
        for a, b in zip(rows, rows[1:]):
            self.assertLess(v(b["ripple"]), v(a["ripple"]))
            self.assertLess(v(b["conduction_time"]), v(a["conduction_time"]))
            self.assertGreater(v(b["peak_current"]), v(a["peak_current"]))
            self.assertLess(v(b["power_factor"]), v(a["power_factor"]))
        # The third harmonic is almost as large as the fundamental; the power factor is the product of the two factors.
        third = next(h for h in r["harmonics"] if h["order"] == 3)
        self.assertGreater(v(third["relative_to_fundamental"]), 0.9)
        self.assertAlmostEqual(v(s1["power_factor"]), v(s1["distortion_factor"]) * v(s1["displacement_factor"]), places=3)
        # Three-phase: 3 sqrt(2) / pi, no third harmonic, 1/5 and 1/7, in phase; below the 800 V the inverter needs.
        self.assertAlmostEqual(v(t3["average_voltage"]), 3 * math.sqrt(2) / math.pi * 400.0, places=9)
        self.assertNotIn(3, [h["order"] for h in t3["harmonics"]])
        self.assertEqual(v(t3["displacement_factor"]), 1.0)
        self.assertLess(v(t3["average_voltage"]), core.OperatingPoint().v_dc)
        self.assertLess(v(s1["power_factor"]), v(r["inductive"]["power_factor"]))
        self.assertLess(v(r["inductive"]["power_factor"]), v(t3["power_factor"]))
        # "Predict first": 470 uF gives more ripple, a lower peak and a better power factor.
        small = rectifier_lab.analyse(capacitance=470e-6)["single_phase"]
        self.assertGreater(v(small["ripple"]), v(s1["ripple"]))
        self.assertLess(v(small["peak_current"]), v(s1["peak_current"]))
        self.assertGreater(v(small["power_factor"]), v(s1["power_factor"]))

    def test_statements_about_power_factor_correction_hold(self):
        p = pfc_lab.analyse()
        # The formulas of the lesson.
        self.assertAlmostEqual(v(p["duty"]["at_the_crest"]), 1.0 - math.sqrt(2) * 230.0 / 400.0, places=12)
        self.assertAlmostEqual(v(p["inductor"]["largest_ripple"]), 400.0 / (4 * 500e-6 * 100e3), places=12)
        self.assertAlmostEqual(v(p["output"]["ripple"]), 1000.0 / (2 * math.pi * 50.0 * 470e-6 * 400.0), places=9)
        self.assertAlmostEqual(v(p["line"]["peak_power"]), 2000.0, places=9)
        self.assertGreater(v(p["inputs"]["v_out"]), v(p["line"]["peak_voltage"]))
        # The stepped circuit agrees: average on the sine, ripple and capacitor swing as the formulas say.
        sim = p["simulation"]
        self.assertLess(v(sim["largest_error_of_the_average"]), 0.01)
        self.assertLess(v(sim["largest_error_of_the_ripple"]), 0.01)
        self.assertAlmostEqual(v(sim["output_ripple"]), v(p["output"]["ripple"]), delta=0.01 * v(p["output"]["ripple"]))
        # The line current is less than half of what the bridge with a capacitor drew for the same power.
        self.assertLess(v(p["line"]["current_rms"]), 0.5 * v(p["power_factor"]["bridge_with_capacitor_alone_rms_current"]))
        # Light load: the discontinuous share grows and the power factor with the filter capacitor falls.
        rows = p["against_power"]
        for a, b in zip(rows, rows[1:]):
            self.assertGreaterEqual(v(a["discontinuous_share"]), v(b["discontinuous_share"]))
            self.assertLess(v(a["power_factor_with_filter_capacitor"]), v(b["power_factor_with_filter_capacitor"]))
        self.assertEqual(v(rows[-1]["discontinuous_share"]), 0.0)
        self.assertGreater(v(rows[0]["discontinuous_share"]), 0.9)
        # "Predict first": at 300 W the inductor ripple is the same, the output ripple is smaller in proportion.
        light = pfc_lab.analyse(power=300.0)
        self.assertEqual(v(light["inductor"]["largest_ripple"]), v(p["inductor"]["largest_ripple"]))
        self.assertAlmostEqual(v(light["output"]["ripple"]), 0.3 * v(p["output"]["ripple"]), places=9)

    def test_statements_about_the_single_phase_inverter_hold(self):
        s = single_lab.analyse()
        half, bi, uni = s["half_bridge"], s["bipolar"], s["unipolar"]
        # Same output from half the link; the half bridge on twice the link is the bipolar full bridge.
        self.assertEqual(v(half["dc_link"]), 2 * v(bi["dc_link"]))
        self.assertEqual(v(half["blocking_voltage"]), 2 * v(bi["blocking_voltage"]))
        for key in ("fundamental_peak", "largest_harmonic_peak", "ripple_current_peak_to_peak"):
            self.assertEqual(v(half[key]), v(bi[key]))
        self.assertAlmostEqual(v(uni["fundamental_peak"]), v(bi["fundamental_peak"]), delta=1e-6 * v(bi["fundamental_peak"]))
        # Bipolar: first group at the switching frequency. Unipolar: at twice, nothing at the switching frequency.
        self.assertEqual(bi["first_group_order"], 201)
        self.assertEqual(uni["first_group_order"], 402)
        self.assertLess(abs(uni["largest_harmonic_order"] - 402), 6)
        near = [row for row in s["spectra"]["unipolar"] if abs(row["order"] - 201) < 30]
        self.assertEqual(near, [])
        # Half the step, twice as often: a quarter of the ripple at this modulation index.
        self.assertEqual(v(uni["voltage_step"]), 0.5 * v(bi["voltage_step"]))
        self.assertAlmostEqual(v(s["comparison"]["ripple_unipolar_over_bipolar"]), 0.25, delta=0.005)
        self.assertTrue(uni["common_mode_voltage_switches"])
        self.assertFalse(bi["common_mode_voltage_switches"])
        # "Predict first": with 51 carrier periods the first group lies at 102 and the ripple is about four times as large.
        slow = single_lab.analyse(pulses=51)
        self.assertEqual(slow["unipolar"]["first_group_order"], 102)
        self.assertAlmostEqual(v(slow["unipolar"]["ripple_current_peak_to_peak"]) / v(uni["ripple_current_peak_to_peak"]), 201 / 51, delta=0.05)

    def test_statements_about_the_filters_hold(self):
        d = filter_lab.analyse()
        lcl, c = d["lcl"], d["comparison"]
        # The resonance formula, the band, and the starting value of the damping resistor.
        l1, l2, cap = 1.5e-3, 0.5e-3, 10e-6
        f_res = math.sqrt((l1 + l2) / (l1 * l2 * cap)) / (2 * math.pi)
        self.assertAlmostEqual(v(lcl["resonance_frequency"]), f_res, places=6)
        self.assertTrue(v(lcl["resonance_lower_limit"]) < f_res < v(lcl["resonance_upper_limit"]))
        self.assertAlmostEqual(v(lcl["damping_over_capacitor_reactance"]), 1 / 3, delta=0.01)
        # Less inductance in all, far less ripple; a plain inductor of that total would be worse than the 2.5 mH.
        self.assertLess(v(c["inductance_lcl"]), v(c["inductance_inductor"]))
        self.assertGreater(v(c["ripple_inductor_over_lcl"]), 5.0)
        self.assertGreater(v(c["distortion_plain_inductor_of_the_same_total"]), v(c["distortion_inductor"]))
        # Nothing between the fundamental and the first group of harmonics.
        op = core.OperatingPoint()
        volts = filter_lab.phase_harmonics(op, 3 * op.pulses + 20)
        self.assertLess(max(a for n, a in volts.items() if n < 150), 0.01 * op.modulation_index * 0.5 * op.v_dc)
        # Damping costs twice: more loss and more ripple with a larger resistor, and a lower peak.
        rows = d["against_damping"]
        for a, b in zip(rows, rows[1:]):
            self.assertGreater(v(b["loss"]), v(a["loss"]))
            self.assertGreater(v(b["grid_current_distortion"]), v(a["grid_current_distortion"]))
            self.assertGreater(v(b["attenuation_at_the_switching_frequency"]), v(a["attenuation_at_the_switching_frequency"]))
        peaks = [v(row["resonance_peak_over_plain_inductance"]) for row in rows[1:]]
        self.assertEqual(peaks, sorted(peaks, reverse=True))
        self.assertEqual(rows[0]["resonance_peak_over_plain_inductance"], "unbounded")
        # The slopes of the lesson: ten times the frequency, a tenth and a thousandth.
        y = lambda w: abs(filter_lab.lcl_admittance(w, l1, cap, l2, 0.0)[1])
        self.assertAlmostEqual(y(2e6) / y(2e7), 1000.0, delta=5.0)

    def test_statements_about_the_multilevel_inverter_hold(self):
        m = multilevel_lab.analyse()
        two, three, cmp = m["two_level"], m["three_level"], m["comparison"]
        self.assertEqual(v(three["blocking_voltage"]), 0.5 * v(two["blocking_voltage"]))
        self.assertEqual((two["line_voltage_levels"], three["line_voltage_levels"]), (3, 5))
        self.assertAlmostEqual(v(three["fundamental_peak"]), v(two["fundamental_peak"]), delta=1e-3 * v(two["fundamental_peak"]))
        self.assertLess(v(cmp["ripple_current"]), 0.5)
        self.assertAlmostEqual(v(cmp["inductance_for_the_same_ripple"]), 2.5e-3 * v(cmp["ripple_current"]), places=12)
        # The harmonics lie where they lay before: both largest lines in the same group.
        self.assertLess(abs(two["largest_harmonic_order"] - three["largest_harmonic_order"]), 6)
        # At a low modulation index only three levels are used and the gain is gone; at a high one it is more than half.
        rows = m["against_modulation"]
        self.assertEqual(rows[0]["three_level"]["line_voltage_levels"], 3)
        self.assertGreater(v(rows[0]["three_level"]["weighted_distortion"]), v(rows[0]["two_level"]["weighted_distortion"]))
        self.assertLess(v(rows[-1]["three_level"]["weighted_distortion"]), 0.5 * v(rows[-1]["two_level"]["weighted_distortion"]))
        # The midpoint current has no mean and swings at three times the output frequency.
        mid = m["midpoint"]
        self.assertAlmostEqual(v(mid["current_mean"]), 0.0, places=9)
        self.assertGreater(v(mid["third_harmonic_peak"]) / math.sqrt(2), 0.95 * v(mid["current_rms"]))
        self.assertAlmostEqual(v(mid["current_rms_from_the_switching_instants"]), v(mid["current_rms"]), delta=0.02 * v(mid["current_rms"]))
        # "Predict first": the same power at a power factor of 0.5 raises the midpoint current.
        poor = multilevel_lab.analyse(op=core.OperatingPoint(power_factor=0.5))
        self.assertGreater(v(poor["midpoint"]["current_rms"]), v(mid["current_rms"]))

    def test_one_design_runs_through_the_modules(self):
        op = core.OperatingPoint()
        # The single-phase bridge makes the phase voltage of the three-phase inverter at its switching frequency.
        s = single_lab.analyse()
        self.assertAlmostEqual(v(s["inputs"]["v_out"]), op.v_ll_rms / math.sqrt(3), places=9)
        self.assertEqual(v(s["modulation"]["switching_frequency"]), op.f_sw)
        self.assertEqual(v(s["half_bridge"]["dc_link"]), op.v_dc)
        self.assertEqual(v(s["inputs"]["inductance"]), op.l_phase)
        # Filter and multilevel lesson stand on the inverter's operating point; their two-level ripple is one number.
        d, m = filter_lab.analyse(), multilevel_lab.analyse()
        self.assertEqual(v(d["inductor"]["inductance"]), op.l_phase)
        self.assertAlmostEqual(v(d["inductor"]["ripple_rms"]), v(m["two_level"]["ripple_current_rms"]), places=12)
        self.assertAlmostEqual(v(d["operating_point"]["phase_current_rms"]), op.current_peak / math.sqrt(2), places=12)
        self.assertAlmostEqual(v(d["largest_harmonic"]["peak"]), v(m["two_level"]["largest_harmonic_peak"]), places=9)
        # The rectifier and the boost rectifier share line and load; the boost stage follows the boost lesson's balance.
        r, p = rectifier_lab.analyse(), pfc_lab.analyse()
        self.assertEqual(v(r["inputs"]["voltage"]), v(p["inputs"]["voltage"]))
        self.assertEqual(v(r["inputs"]["power"]), v(p["inputs"]["power"]))
        self.assertAlmostEqual(v(p["power_factor"]["bridge_with_capacitor_alone"]), v(r["single_phase"]["power_factor"]), places=12)
        crest = boost_lab.point(v(p["line"]["peak_voltage"]), v(p["duty"]["at_the_crest"]), 160.0, 100e3, 500e-6, 470e-6)
        self.assertAlmostEqual(crest["v_out"], 400.0, places=9)
        self.assertEqual(v(r["inputs"]["line_voltage"]), op.v_ll_rms)
        self.assertEqual(v(r["inputs"]["power_three"]), op.power)

    def test_self_check_answers(self):
        answers = {
            RECTIFIER: [f(math.sqrt(2) * 120, 0, "V"), f(300 / (2 * 60 * 1500e-6 * 170), 1, "V"), f(500 / (230 * 4.0), 2), f(1.35 * 480, 0, "V")],
            PFC: [f(1 - 170 / 200, 2), f(600 / 120, 1, "A"), f(1.414 * 5.0, 2, "A"), f(200 / (4 * 300e-6 * 100e3), 2, "A"),
                  f(600 / (2 * math.pi * 60 * 680e-6 * 200), 1, "V")],
            SINGLE: [f(350 / math.sqrt(2), 0, "V"), f(700, 0, "V"), f(32, 0, "kHz"), f(100 / (2 * math.pi * 32e3 * 1e-3), 2, "A")],
            FILTER: [f(50 / (2 * math.pi * 1e4 * 2e-3), 2, "A"), f(math.sqrt(2e-3 / (1e-3 * 1e-3 * 20e-6)) / (2 * math.pi) / 1e3, 2, "kHz"),
                     f(1 / (1e4 * 20e-6), 1, OHM), f(1 / (3 * 1e4 * 20e-6), 1, OHM)],
            MULTI: [f(6 / 4, 1, "kV"), f(2 * 5 - 1, 0), f(180, 0, "Hz"), f(0.45 * 4, 1, "mH")],
        }
        for slug, strings in answers.items():
            for language in ("en", "zh-CN"):
                body = text(slug, language).partition("<details>")[2]
                for string in strings:
                    self.assertIn(string, body, f"{slug} ({language}): the answers do not hold {string!r}")


class Registration(unittest.TestCase):
    def test_the_lessons_are_registered_in_the_picture_first_form(self):
        lessons = {row["slug"]: row for row in checks.catalogue.build()[checks.catalogue.LESSONS_OUT]["lessons"]}
        for slug in LESSONS:
            for suffix, language in (("", "en"), ("-zh", "zh-CN")):
                row = lessons[slug + suffix]
                self.assertEqual((row["format"], row["language"], row["module"]), ("aipe-lesson-v3", language, MODULE[slug]))
                self.assertTrue(row["labs"])
                self.assertEqual(row["status"], "draft")
                self.assertEqual(row["translations"], {"en": slug, "zh-CN": slug + "-zh"})
            self.assertEqual(lessons[slug + "-zh"]["translation_status"], "machine-translation")
            self.assertEqual(lessons[slug]["sources_verification"], "not-verified-online")
        for chain in (["core-loss-and-winding-loss", RECTIFIER, PFC, "two-level-inverter-switching-states"],
                      ["inverter-device-and-dc-link-currents", SINGLE, FILTER, MULTI, "conduction-and-switching-loss-estimation"]):
            for before, after in zip(chain, chain[1:]):
                self.assertIn(after, lessons[before]["next"], f"{before} does not lead to {after}")

    def test_every_lesson_says_what_kind_of_result_it_gives(self):
        for slug in LESSONS:
            self.assertIn("not a measurement", text(slug), slug)
            self.assertIn("不是测量值", text(slug, "zh-CN"), slug)
            self.assertRegex(text(slug), r"describe no product", slug)
            self.assertIn("不代表任何产品", text(slug, "zh-CN"), slug)

    def test_every_circuit_diagram_is_named_as_a_placeholder(self):
        for slug, name in zip(LESSONS, ("r2-circuits", "p2-circuit", "v2-bridges", "f2-filters", "n2-leg")):
            self.assertIn("waits for the drawing kit", text(slug), slug)
            self.assertIn("绘图工具", text(slug, "zh-CN"), slug)
            self.assertIn("Placeholder for a diagram", (ROOT / figures.OUT / f"{name}.svg").read_text(encoding="utf-8"), name)

    def test_no_tool_is_claimed_for_what_it_does_not_do(self):
        # None of the five labs calls an AIPE tool, and each lesson says that the release was read and not run.
        for slug in LESSONS:
            self.assertRegex(text(slug), r"not run|, not run", slug)
            self.assertIn("没有运行", text(slug, "zh-CN"), slug)
        for lab in ("rectifier_diode", "pfc_boost", "single_phase_inverter", "inverter_output_filter", "multilevel_inverter"):
            source = (ROOT / "labs/power-electronics" / f"{lab}.py").read_text(encoding="utf-8")
            self.assertNotRegex(source, r"import aipe_|from aipe_", lab)


class EditionsInStep(unittest.TestCase):
    def test_english_and_chinese_have_the_same_structure_and_numbers(self):
        checks.editions_in_step(self, text, LESSONS, least_delimiters=8)

    def test_figures_follow_the_language(self):
        checks.figures_follow_the_language(self, text, LESSONS)


class FigureTests(unittest.TestCase):
    def test_committed_figures_are_what_the_script_draws(self):
        suite.figures_are_current(self, figures, "scripts/build_acdc_figures.py")

    def test_every_figure_is_used_and_every_use_exists(self):
        suite.every_figure_is_used(self, text, LESSONS, figures.OUT)

    def test_figures_are_static_accessible_vector_images(self):
        checks.figures_are_static_accessible_vector_images(self, figures.OUT)

    def test_no_text_is_cut_off_at_the_edge_of_a_figure(self):
        suite.text_stays_on_the_canvas(self, figures.OUT, slack=12.0)


class InteractiveFigures(unittest.TestCase):
    def setUp(self):
        self.manifests = suite.interactive_figures_follow_the_contract(self, text, figures.OUT, INTERACTIVE)

    def test_rectifier_frames_show_what_the_lab_computes(self):
        rows = []
        for c in rectifier_lab.CAPACITORS:
            s1 = rectifier_lab.analyse(capacitance=c)["single_phase"]
            wanted = [f"{v(s1['ripple']):.0f} V", f"{v(s1['peak_current']):.0f} A", f"{v(s1['power_factor']):.2f}"]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        suite.frames_show(self, figures.OUT, self.manifests["r2-single"], [f"{1e6 * c:.0f} {MU}F" for c in rectifier_lab.CAPACITORS], rows)

    def test_pfc_frames_show_what_the_lab_computes(self):
        rows = []
        for row in pfc_lab.analyse(simulate_circuit=False)["against_power"]:
            wanted = [f"{v(row['peak_current']):.2f} A", f"{100 * v(row['discontinuous_share']):.0f} %", f"{v(row['power_factor_with_filter_capacitor']):.3f}"]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        suite.frames_show(self, figures.OUT, self.manifests["p2-ripple"], [f"{p:.0f} W" for p in pfc_lab.POWERS], rows)

    def test_single_phase_frames_show_what_the_lab_computes(self):
        rows, values = [], []
        for row in single_lab.analyse()["against_modulation"]:
            wanted = [f"{v(row['bipolar']['ripple_current_peak_to_peak']):.2f} A", f"{v(row['unipolar']['ripple_current_peak_to_peak']):.2f} A",
                      f"{v(row['unipolar']['largest_harmonic_peak']):.0f} V"]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
            values.append(f"{v(row['modulation_index']):.2f}")
        suite.frames_show(self, figures.OUT, self.manifests["v2-ripple"], values, rows)

    def test_filter_frames_show_what_the_lab_computes(self):
        rows = []
        for row in filter_lab.analyse()["against_damping"]:
            peak = row["resonance_peak_over_plain_inductance"]
            loss, distortion = f"{v(row['loss']):.1f} W", f"{100 * v(row['grid_current_distortion']):.2f} %"
            en = ["unbounded" if isinstance(peak, str) else f"{v(peak):.1f}", loss, distortion]
            zh = ["\u65e0\u754c" if isinstance(peak, str) else f"{v(peak):.1f}", loss, distortion]
            rows.append({"readouts": {"en": en, "zh-CN": zh}, "drawn": [loss, distortion]})
        suite.frames_show(self, figures.OUT, self.manifests["f2-damping"], [f"{r:.1f} {OHM}" for r in filter_lab.DAMPING], rows)

    def test_multilevel_frames_show_what_the_lab_computes(self):
        rows, values = [], []
        for row in multilevel_lab.analyse()["against_modulation"]:
            wanted = [f"{100 * v(row['two_level']['weighted_distortion']):.3f} %", f"{100 * v(row['three_level']['weighted_distortion']):.3f} %",
                      f"{row['three_level']['line_voltage_levels']}"]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted[:2]})
            values.append(f"{v(row['modulation_index']):.2f}")
        suite.frames_show(self, figures.OUT, self.manifests["n2-modulation"], values, rows)


if __name__ == "__main__":
    unittest.main()
