"""The picture-first lessons on the boost converter, the steady-state equivalent circuit and capacitors: every number
taught is computed by its lab, the statements the lessons make about those numbers hold, the three labs agree with
the switching cell they are built on, the English and Chinese editions are in step, the figures are current, safe to
serve and referenced, and the four interactive figures follow their contract."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import boost_converter as boost_lab  # noqa: E402
import capacitor_selection as cap_lab  # noqa: E402
import converter_equivalent_circuit as eq_lab  # noqa: E402
import switching_cell as cell_lab  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v  # noqa: E402
import b1_boost_converter  # noqa: E402
import e1_equivalent_circuit  # noqa: E402
import k1_capacitors  # noqa: E402

checks = lesson_checks.checks
MU, OHM, DEG = "\u03bc", "\u03a9", "\u00b0C"
FOLDERS = {
    "steady-state-equivalent-circuit-and-efficiency": "curriculum/power-electronics/dc-dc-conversion",
    "capacitors-in-power-converters": "curriculum/power-electronics/devices-and-components",
    "boost-converter-fundamentals": "curriculum/power-electronics/dc-dc-conversion",
}
LESSONS = tuple(FOLDERS)
EQ, CAP, BOOST = LESSONS
# What a lesson states and does not compute. The capacitor lesson: the 10 K of the lifetime rule and the 12 under the
# root of a triangle's RMS value, both inside formulas.
GIVEN = {EQ: [], CAP: ["10", "12"], BOOST: []}


def hours(value: float) -> str:
    """A lifetime as the lesson and the figure print it: rounded to a hundred hours."""
    return f"{round(value, -2):.0f} h"


def text(slug: str, language: str = "en") -> str:
    return (ROOT / FOLDERS[slug] / f"{slug}{'.zh-CN' if language == 'zh-CN' else ''}.md").read_text(encoding="utf-8")


def quoted_numbers() -> dict[str, list[str]]:
    """For each lesson: what its lab computes now, formatted as the lesson prints it."""
    e = eq_lab.analyse(simulate_circuit=False)
    down, up = e["buck"], e["boost"]
    lesson_eq = [
        f(v(e["inputs"]["v_high"]), 0, "V"), f(v(e["inputs"]["duty"]), 1), f(v(e["inputs"]["load"]), 1, OHM),
        f(v(e["inputs"]["inductor_resistance"]), 1, OHM), f(v(e["inputs"]["switch_resistance"]), 2, OHM), f(v(e["elements"]["series_resistance"]), 2, OHM),
        f(v(down["ideal_output_voltage"]), 0, "V"), f(v(down["output_voltage"]), 2, "V"), f(v(down["inductor_current"]), 2, "A"),
        f(100 * v(down["efficiency"]), 1, "%"), f(v(up["load"]), 1, OHM), f(v(up["output_voltage"]), 2, "V"),
        f(v(up["duty_that_restores_the_ideal_output"]["lower_switch_duty"]), 3), f(v(up["ceiling"]["conversion_ratio"]), 2),
        f(100 * v(up["ceiling"]["efficiency"]), 0, "%"),
    ]
    c = cap_lab.analyse()
    out, link = c["output_capacitor"], c["dc_link_capacitor"]
    lesson_cap = [
        f(v(c["inputs"]["switching_frequency"]) / 1e3, 0, "kHz"), f(1e6 * v(c["inputs"]["capacitance"]), 0, MU + "F"), f(1e3 * v(c["inputs"]["esr"]), 0, "m" + OHM),
        f(v(c["inputs"]["thermal_resistance"]), 0, "K/W"), f(v(c["inputs"]["rated_voltage"]), 0, "V"), f(v(c["inputs"]["rated_life"]), 0, "h"),
        f(v(c["inputs"]["rated_temperature"]), 0, DEG), f(v(c["inputs"]["ambient"]), 0, DEG), f(v(out["current_peak_to_peak"]), 1, "A"),
        f(1e3 * v(out["ripple_of_the_esr_alone"]), 0, "mV"), f(1e3 * v(out["ripple_voltage"]), 0, "mV"), f(v(link["current_rms"]), 2, "A"),
        f(1e3 * v(link["loss"]), 0, "mW"), f(v(link["core_temperature"]), 1, DEG), hours(v(link["lifetime"])), f(v(link["lifetime_years"]), 1),
        f(v(c["voltage"]["ceramic_rated_voltage"]), 0, "V"),
        f(v(link["dc_voltage"]), 0, "V"), f(100 * v(link["share_of_rated_voltage"]), 0, "%"),
    ]
    b = boost_lab.analyse(simulate=False)
    op, light = b["operating_point"], b["light_load"]
    lesson_boost = [
        f(v(b["inputs"]["v_in"]), 0, "V"), f(v(b["inputs"]["duty"]), 1), f(100 * v(b["inputs"]["duty"]), 0, "%"), f(v(b["inputs"]["frequency"]) / 1e3, 0, "kHz"),
        f(1e6 * v(b["inputs"]["inductance"]), 0, MU + "H"), f(1e6 * v(b["inputs"]["capacitance"]), 0, MU + "F"), f(v(b["inputs"]["load"]), 1, OHM),
        f(v(op["output_voltage"]), 0, "V"), f(v(op["output_current"]), 2, "A"), f(v(op["inductor_current"]), 1, "A"), f(v(op["inductor_ripple"]), 1, "A"),
        f(v(b["switch"]["peak"]), 1, "A"), f(v(b["switch"]["blocks"]), 0, "V"), f(1e3 * v(b["capacitor"]["voltage_ripple"]), 1, "mV"),
        f(v(b["capacitor"]["rms_current"]), 2, "A"), f(v(b["switching_cell"]["capacitor_rms_as_a_buck_stage"]), 2, "A"),
        f(v(light[0]["load"]), 0, OHM), f(v(light[1]["load"]), 0, OHM), f(v(light[1]["operating_point"]["output_voltage"]), 1, "V"),
    ]
    return dict(zip(LESSONS, (lesson_eq, lesson_cap, lesson_boost)))


class WorkedExampleNumbers(unittest.TestCase):
    def test_statements_about_the_numbers_hold(self):
        # Equivalent circuit: the same efficiency in both directions; the ceiling is half the root of load over series
        # resistance and half the power is lost there; more resistance lowers the ceiling.
        e = eq_lab.analyse(simulate_circuit=False)
        self.assertAlmostEqual(v(e["buck"]["efficiency"]), v(e["boost"]["efficiency"]), places=12)
        top = e["boost"]["ceiling"]
        self.assertAlmostEqual(v(top["conversion_ratio"]), 0.5 * math.sqrt(v(e["boost"]["load"]) / v(e["elements"]["series_resistance"])), places=12)
        self.assertEqual(v(top["efficiency"]), 0.5)
        ratios = [v(r["ratio"]) for r in e["curve"]]
        self.assertAlmostEqual(max(ratios), v(top["conversion_ratio"]), delta=1e-3)
        self.assertLess(ratios[-1], max(ratios))
        self.assertLess(v(eq_lab.analyse(inductor_resistance=0.4, simulate_circuit=False)["boost"]["ceiling"]["conversion_ratio"]), v(top["conversion_ratio"]))
        self.assertAlmostEqual(v(e["boost"]["duty_that_restores_the_ideal_output"]["output_voltage"]), 24.0, places=9)
        # Capacitors: the series resistance rules at the switching frequency; the two parts of the ripple do not add;
        # the DC-link current is the inductor current times the root of d (1 - d) while the ripple is small.
        c = cap_lab.analyse()
        self.assertLess(v(c["impedance"]["capacitance_rules_below"]), v(c["inputs"]["switching_frequency"]))
        out = c["output_capacitor"]
        self.assertLess(v(out["ripple_voltage"]), v(out["ripple_of_the_charge_alone"]) + v(out["ripple_of_the_esr_alone"]))
        self.assertAlmostEqual(v(out["ripple_of_the_charge_alone"]), 0.005, places=9)
        self.assertAlmostEqual(v(out["ripple_voltage"]), v(out["ripple_of_the_esr_alone"]), places=9)
        self.assertAlmostEqual(v(c["dc_link_capacitor"]["current_rms"]), 2.5 * math.sqrt(0.5 * 0.5), delta=0.005)
        hot = cap_lab.analyse(ambient=85.0)["dc_link_capacitor"]
        self.assertAlmostEqual(v(c["dc_link_capacitor"]["lifetime"]) / v(hot["lifetime"]), 4.0, places=9)
        # Boost: the capacitor current is of the size of the load current; the inductor current grows faster than the
        # output voltage; beyond the boundary the output voltage lies above the ideal value.
        b = boost_lab.analyse(simulate=False)
        self.assertAlmostEqual(v(b["capacitor"]["rms_current"]), v(b["operating_point"]["output_current"]), delta=0.01)
        high = boost_lab.analyse(duty=0.75, simulate=False)["operating_point"]
        self.assertGreater(v(high["inductor_current"]) / v(b["operating_point"]["inductor_current"]), 2.0)
        self.assertEqual(b["light_load"][1]["operating_point"]["mode"], "discontinuous")
        self.assertGreater(v(b["light_load"][1]["operating_point"]["output_voltage"]), v(b["operating_point"]["output_voltage"]))

    def test_the_three_labs_stand_on_the_switching_cell(self):
        cell = cell_lab.analyse(simulate=False)
        b = boost_lab.analyse(simulate=False)
        self.assertTrue(b["switching_cell"]["agree"])
        self.assertAlmostEqual(v(b["operating_point"]["output_voltage"]), v(cell["boost"]["output_voltage"]), places=9)
        self.assertAlmostEqual(v(b["inputs"]["load"]), v(cell["boost"]["load_for_the_same_power"]), places=9)
        self.assertAlmostEqual(v(b["operating_point"]["inductor_ripple"]), v(cell["buck"]["inductor_ripple"]), places=12)
        e = eq_lab.analyse(simulate_circuit=False)
        self.assertAlmostEqual(v(e["buck"]["ideal_output_voltage"]), v(cell["buck"]["output_voltage"]), places=12)
        self.assertAlmostEqual(v(e["boost"]["ideal_output_voltage"]), v(cell["boost"]["output_voltage"]), places=12)
        self.assertAlmostEqual(v(e["boost"]["load"]), v(b["inputs"]["load"]), places=9)
        c = cap_lab.analyse()
        # The DC-link capacitor of the cell is the output capacitor of the boost stage: the same cell read the other way.
        self.assertAlmostEqual(v(c["dc_link_capacitor"]["current_rms"]), v(b["capacitor"]["rms_current"]), places=9)
        self.assertAlmostEqual(v(c["output_capacitor"]["current_rms"]), v(b["switching_cell"]["capacitor_rms_as_a_buck_stage"]), places=12)
        self.assertAlmostEqual(v(c["output_capacitor"]["ripple_of_the_charge_alone"]), v(cell["buck"]["capacitor_ripple"]), delta=1e-8)
        for slug in (BOOST, CAP):
            for language in ("en", "zh-CN"):
                self.assertIn("1.25 A", text(slug, language))

    def test_self_check_answers(self):
        answers = {
            EQ: [f(0.25 * 48 * 2 / 2.2, 2, "V"), f(100 * 2 / 2.2, 1, "%"), f(0.5 * math.sqrt(50 / 0.5), 0), "50 %"],
            CAP: [f(1 / (2 * math.pi * 0.03 * 470e-6) / 1e3, 1, "kHz"), f(2 * 30, 0, "mV"), f(8 * math.sqrt(0.25 * 0.75), 2, "A"), "16 000 h"],
            BOOST: [f(5 / 0.4, 1, "V"), f(0.4 / 0.4, 0, "A"), f(5 * 1.2 / 47, 2, "A"), f(0.4 * 1.2 / 22 * 1e3, 0, "mV")],
        }
        self.assertEqual(2000 * 2 ** 3, 16000)
        for slug, strings in answers.items():
            for language in ("en", "zh-CN"):
                body = text(slug, language).partition("<details>")[2]
                for string in strings:
                    self.assertIn(string, body, f"{slug} ({language}): the answers do not hold {string!r}")


class Registration(unittest.TestCase):
    MODULES = {EQ: "pe.topologies", CAP: "pe.passives", BOOST: "pe.boost"}

    def test_the_lessons_follow_each_other(self):
        lessons = {row["slug"]: row for row in checks.catalogue.build()[checks.catalogue.LESSONS_OUT]["lessons"]}
        self.assertIn(EQ, lessons["switching-cells-and-steady-state-balance"]["next"])
        self.assertIn(CAP, lessons["safe-operating-area"]["next"])   # the last lesson on devices leads to the capacitors
        # `next` is the reading order of the map: the buck lesson, its lab, its tutorial, then the boost converter.
        for before, after in zip(("buck-converter-fundamentals", "buck-open-lab", "buck-converter"), ("buck-open-lab", "buck-converter", BOOST)):
            self.assertEqual(lessons[before]["next"], [after])
        self.assertIn("buck-converter-fundamentals", lessons[BOOST]["prerequisites"])

    def test_every_lesson_says_what_kind_of_result_it_gives(self):
        for slug in LESSONS:
            self.assertIn("not a measurement", text(slug), slug)
            self.assertIn("不是测量值", text(slug, "zh-CN"), slug)
        # Assumed component values are called assumed, in both editions.
        for slug in (EQ, CAP):
            self.assertIn("assumed and describe no product", text(slug), slug)
            self.assertIn("不代表任何产品", text(slug, "zh-CN"), slug)

    def test_the_tool_named_by_a_lesson_is_the_one_the_lab_compares_itself_with(self):
        # Without the tool the labs say what they skipped; with it they must agree (asserted where it is installed).
        for lab, key in ((boost_lab.analyse(simulate=False), "aipe_electrical"), (eq_lab.analyse(simulate_circuit=False), "aipe_electrical")):
            section = lab[key]
            if section["available"]:
                self.assertTrue(section["agree"], section)
            else:
                self.assertIn("aipe_electrical", section["skipped"])
        for slug in (EQ, BOOST):
            self.assertIn("AIPE-Electrical-Design/blob/v0.6.0/", text(slug), slug)


class EquivalentCircuit(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = EQ, FOLDERS[EQ], "pe.topologies"
    FIGURES, GIVEN, LEAST_DELIMITERS, INTERACTIVE = e1_equivalent_circuit, GIVEN[EQ], 10, ("e1-ceiling",)

    def quoted(self):
        return quoted_numbers()[EQ]

    def test_ceiling_frames_show_what_the_lab_computes(self):
        rows = []
        for row in eq_lab.analyse(simulate_circuit=False)["against_duty"]:
            wanted = [f"{v(row['ideal_ratio']):.2f}", f"{v(row['ratio']):.2f}", f"{100 * v(row['efficiency']):.1f} %"]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("e1-ceiling", [f"{d:g}" for d in eq_lab.DUTIES], rows)


class Capacitors(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = CAP, FOLDERS[CAP], "pe.passives"
    FIGURES, GIVEN, LEAST_DELIMITERS, INTERACTIVE = k1_capacitors, GIVEN[CAP], 10, ("k1-ripple", "k1-lifetime")

    def quoted(self):
        return quoted_numbers()[CAP]

    def test_capacitor_frames_show_what_the_lab_computes(self):
        c = cap_lab.analyse()
        rows = []
        for row in c["against_esr"]:
            wanted = [f"{1e3 * v(row[key]):.1f} mV" for key in ("ripple_of_the_charge_alone", "ripple_of_the_esr_alone", "ripple_voltage")]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("k1-ripple", [f"{1e3 * r:.0f} m{OHM}" for r in cap_lab.ESR_STEPS], rows)
        rows = []
        for row in c["against_ambient"]:
            core, life, years = f"{v(row['core_temperature']):.1f} {DEG}", hours(v(row["lifetime"])), f"{v(row['lifetime_years']):.1f}"
            self.assertTrue(row["within_rated_temperature"])   # no step of the figure lies beyond the rating
            rows.append({"readouts": {"en": [core, life, f"{years} years"], "zh-CN": [core, life, f"{years} 年"]}, "drawn": [core, life, years]})
        self.frames_show("k1-lifetime", [f"{t:.0f} {DEG}" for t in cap_lab.AMBIENT_STEPS], rows)


class Boost(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = BOOST, FOLDERS[BOOST], "pe.boost"
    FIGURES, GIVEN, LEAST_DELIMITERS, INTERACTIVE = b1_boost_converter, GIVEN[BOOST], 10, ("b1-duty",)

    def quoted(self):
        return quoted_numbers()[BOOST]

    def test_boost_duty_frames_show_what_the_lab_computes(self):
        rows = []
        for row in boost_lab.analyse(simulate=False)["against_duty"]:
            op = row["operating_point"]
            wanted = [f"{v(op['output_voltage']):.1f} V", f"{v(op['inductor_current']):.2f} A", f"{v(op['inductor_ripple']):.2f} A"]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("b1-duty", [f"{100 * d:.0f} %" for d in boost_lab.DUTIES], rows)


if __name__ == "__main__":
    unittest.main()
