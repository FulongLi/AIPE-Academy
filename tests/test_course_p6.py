"""The lesson "Insulation, creepage and clearance": every number it teaches is computed by its lab, the statements it
makes about those numbers hold, the frames of its interactive figure show the lab's values, its voltages are those of
the inverter's other labs, and it presents its distances as assumed and itself as no compliance guidance."""
import math
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import course_lesson_checks as course  # noqa: E402

import device_core as dev  # noqa: E402
import gate_drive_high_side as high_side_lab  # noqa: E402
import gate_drive_sizing as sizing_lab  # noqa: E402
import p6_insulation as figures  # noqa: E402
import practice_insulation as lab  # noqa: E402

f = course.f
MM = 1e-3


def v(quantity: dict) -> float:
    return quantity["value"]


def mm(quantity: dict, digits: int = 1) -> str:
    return f(v(quantity) / MM, digits, "mm")


class Insulation(course.LessonChecks, unittest.TestCase):
    SLUG = "insulation-creepage-and-clearance"
    FOLDER = "curriculum/power-electronics/practical-design"
    MODULE = "pe.practical"
    FIGURES = figures
    INTERACTIVE = ("p6-slot",)
    # The given distances and the assumed dimensions (assumed, taken from no standard), and the number of the
    # standard that is named for orientation.
    GIVEN = ["6.0", "10.0", "3.5", "7.5", "1.5", "3.2", "12", "60664"]

    def quoted(self) -> list[str]:
        r = lab.analyse()
        narrow, _, wide, trace, _ = r["barrier"]["variants"]
        link, fld = r["link"], r["field"]
        return [
            f(v(r["voltages"]["working"]), 0, "V"), f(v(r["voltages"]["repetitive_peak"]), 0, "V"),
            f(v(r["voltages"]["assumed_transient"]) / 1e3, 1, "kV"),
            f(v(fld["barrier_transient_at_given_clearance"]["uniform_field"]) / 1e6, 2, "kV/mm"),
            f(v(fld["link_peak_at_given_clearance"]["uniform_field"]) / 1e6, 2, "kV/mm"),
            mm(r["cross_sections"]["plain"]["creepage"]),
            mm(narrow["creepage"]), f(-v(narrow["check"]["creepage_margin"]) / MM, 1, "mm"),
            mm(wide["creepage"]), mm(trace["creepage"]), f(-v(trace["check"]["creepage_margin"]) / MM, 1, "mm"),
            f(-v(link["plain"]["check"]["creepage_margin"]) / MM, 1, "mm"),
            mm(link["slot"]["creepage"]), mm(link["slot"]["check"]["creepage_margin"]),
        ]

    # ---- the statements the lesson makes about its numbers
    def test_the_voltages_are_those_of_the_inverter(self):
        r = lab.analyse()["voltages"]
        self.assertEqual(v(r["working"]), dev.V_DC)
        self.assertEqual(v(r["working"]), v(high_side_lab.analyse()["switch_node"]["swing"]))
        self.assertEqual(v(r["repetitive_peak"]), dev.design_event("off").metrics["v_ds_peak"])
        # The lesson on gate-drive requirements prints the same peak.
        self.assertEqual(f(v(sizing_lab.analyse()["overshoot"]["turn_off_peak_voltage_sized"]), 0, "V"), f(v(r["repetitive_peak"]), 0, "V"))
        self.assertGreater(v(r["assumed_transient"]), 3 * v(r["repetitive_peak"]))          # "several times that level"

    def test_the_given_distances_are_the_ones_the_lesson_states(self):
        given = lab.analyse()["given"]
        self.assertEqual(given["note"], "assumed, taken from no standard")
        self.assertEqual([mm(given["barrier"]["clearance"]), mm(given["barrier"]["creepage"])], ["6.0 mm", "10.0 mm"])
        self.assertEqual([mm(given["link"]["clearance"]), mm(given["link"]["creepage"])], ["3.5 mm", "7.5 mm"])
        for pair in (given["barrier"], given["link"]):
            self.assertGreater(v(pair["creepage"]), v(pair["clearance"]))                    # creepage is the longer of the two
        self.assertGreater(v(given["barrier"]["clearance"]), v(given["link"]["clearance"]))  # the barrier asks more than the link
        self.assertEqual(f(v(lab.analyse()["inputs"]["min_counted_width"]) / MM, 1), "1.5")
        self.assertEqual(f(lab.TRACE_REACH / MM, 1), "3.2")
        self.assertEqual(f(lab.SLOT_LENGTH / MM, 0), "12")

    def test_the_field_is_far_below_the_round_figure_for_air(self):
        r = lab.analyse()
        fld = r["field"]
        self.assertEqual(v(fld["air_round_figure"]), 3.0e6)
        barrier, link = fld["barrier_transient_at_given_clearance"], fld["link_peak_at_given_clearance"]
        self.assertAlmostEqual(v(barrier["uniform_field"]), v(r["voltages"]["assumed_transient"]) / v(r["given"]["barrier"]["clearance"]), places=6)
        self.assertAlmostEqual(v(link["uniform_field"]), v(r["voltages"]["repetitive_peak"]) / v(r["given"]["link"]["clearance"]), places=6)
        self.assertAlmostEqual(v(barrier["air_figure_over_field"]), 6.0, places=9)           # "a sixth of it" in the figure's description
        self.assertLess(v(link["uniform_field"]), v(barrier["uniform_field"]))               # "smaller still"

    def test_a_surface_path_is_never_the_shorter_one(self):
        r = lab.analyse()
        cases = [r["cross_sections"][key] for key in ("plain", "narrow_groove", "counted_groove", "rib")]
        cases += r["link"]["against_slot_length"] + [x["board"] for x in r["barrier"]["variants"]] + r["barrier"]["variants"]
        for case in cases:
            self.assertGreaterEqual(v(case["creepage"]), v(case["clearance"]) - 1e-12)

    def test_grooves_and_ribs_do_what_the_lesson_says(self):
        s = lab.analyse()["cross_sections"]
        spacing = v(s["spacing"])
        self.assertEqual(mm(s["spacing"]), "5.0 mm")
        # The formula of the section: d_cr = s + 2 h, for the groove that counts.
        self.assertAlmostEqual(v(s["counted_groove"]["creepage"]), spacing + 2 * lab.GROOVE_COUNTED[1], places=12)
        self.assertAlmostEqual(v(s["counted_groove"]["clearance"]), spacing, places=12)
        # A narrow groove is counted straight across.
        self.assertLess(lab.GROOVE_NARROW[0], v(lab.analyse()["inputs"]["min_counted_width"]))
        self.assertGreaterEqual(lab.GROOVE_COUNTED[0], v(lab.analyse()["inputs"]["min_counted_width"]))
        self.assertAlmostEqual(v(s["narrow_groove"]["creepage"]), spacing, places=12)
        # A rib lengthens both paths.
        self.assertGreater(v(s["rib"]["clearance"]), spacing)
        self.assertGreater(v(s["rib"]["creepage"]), v(s["rib"]["clearance"]))
        # The key picture is the groove that counts.
        self.assertEqual([mm(s["counted_groove"]["clearance"]), mm(s["counted_groove"]["creepage"])], ["5.0 mm", "7.0 mm"])

    def test_a_slot_gains_only_beyond_the_copper_and_follows_the_formula(self):
        link = lab.analyse()["link"]
        gap, facing = v(link["pad_gap"]), v(link["pad_length"])
        for row in link["against_slot_length"]:
            length, width = v(row["slot_length"]), v(row["slot_width"])
            self.assertAlmostEqual(v(row["clearance"]), gap, places=12)                      # the air path crosses the slot unchanged
            if length <= facing:
                self.assertAlmostEqual(v(row["creepage"]), gap, places=12)                   # "gains nothing"
            else:
                a, e = (gap - width) / 2, (length - facing) / 2
                self.assertAlmostEqual(v(row["creepage"]), 2 * math.sqrt(a * a + e * e) + width, places=12)
                self.assertGreater(v(row["creepage"]), gap)

    def test_the_isolator_is_as_good_as_the_shorter_of_its_two_paths(self):
        narrow, narrow_slot, wide, trace, wide_slot = lab.analyse()["barrier"]["variants"]
        for case in (narrow, narrow_slot, wide, trace, wide_slot):
            self.assertAlmostEqual(v(case["creepage"]), min(v(case["board"]["creepage"]), v(case["package_own"]["creepage"])), places=15)
            self.assertAlmostEqual(v(case["clearance"]), min(v(case["board"]["clearance"]), v(case["package_own"]["clearance"])), places=15)
        # "A slot cannot rescue a package that is too narrow."
        self.assertLess(v(narrow["package_own"]["creepage"]), v(lab.analyse()["given"]["barrier"]["creepage"]))
        self.assertGreater(v(narrow_slot["board"]["creepage"]), v(narrow["board"]["creepage"]))
        self.assertFalse(narrow_slot["check"]["creepage_kept"])
        self.assertEqual(narrow_slot["creepage_limited_by"], "the package")
        # "one careless trace shortens both distances from 10.5 mm to 7.3 mm"
        self.assertEqual([mm(wide["clearance"]), mm(wide["creepage"])], ["10.5 mm", "10.5 mm"])
        self.assertEqual([mm(trace["clearance"]), mm(trace["creepage"])], ["7.3 mm", "7.3 mm"])

    def test_the_worked_example_says_what_the_lab_finds(self):
        r = lab.analyse()
        narrow, _, wide, trace, _ = r["barrier"]["variants"]
        self.assertTrue(narrow["check"]["clearance_kept"])                                   # step 2
        self.assertFalse(narrow["check"]["creepage_kept"])
        self.assertTrue(wide["check"]["passes"])                                             # step 3
        self.assertFalse(trace["check"]["creepage_kept"])                                    # step 4
        self.assertTrue(trace["check"]["clearance_kept"])
        plain, slot = r["link"]["plain"], r["link"]["slot"]
        self.assertEqual(mm(r["link"]["pad_gap"]), "5.0 mm")                                 # step 5
        self.assertTrue(plain["check"]["clearance_kept"])
        self.assertFalse(plain["check"]["creepage_kept"])
        self.assertEqual(mm(slot["slot_width"], 0), "2 mm")                                  # step 6
        self.assertEqual(mm(slot["slot_length"], 0), "12 mm")
        self.assertTrue(slot["check"]["passes"])
        self.assertAlmostEqual(v(slot["check"]["creepage_margin"]), v(slot["creepage"]) - v(r["given"]["link"]["creepage"]), places=15)

    def test_the_prediction_and_the_answers_are_what_the_lab_finds(self):
        # "Try it": a slot 1 mm wide is narrower than the least width that counts, so it gains nothing.
        narrow = lab.analyse(slot_width=0.001)["link"]
        self.assertFalse(narrow["slot_counted"])
        self.assertEqual(mm(narrow["slot"]["creepage"]), "5.0 mm")
        self.assertFalse(lab.analyse(slot_length=0.008)["link"]["slot"]["check"]["passes"])
        answers = self.text().split("<details>")[1]
        # Questions 2 and 3: a groove 2 mm wide and 1.5 mm deep between conductors 4 mm apart, then 0.5 mm wide.
        groove = lambda width: lab.section(4 * MM, [{"kind": "groove", "start": (4 - width) / 2 * MM, "width": width * MM, "size": 1.5 * MM}])
        self.assertEqual([f(v(groove(2.0)[key]) / MM, 0, "mm") for key in ("clearance", "creepage")], ["4 mm", "7 mm"])
        self.assertEqual(f(v(groove(0.5)["creepage"]) / MM, 0, "mm"), "4 mm")
        self.assertIn("4 mm + 2 × 1.5 mm = 7 mm", answers)
        # Question 4: found by the search, with pads of the lab's length and a slot that outruns them by 4 mm.
        side_a, side_b = lab.two_strips(5 * MM, lab.PAD_LENGTH, lab.PAD_WIDTH)
        found = lab.surface_path(side_a, side_b, lab.centred_slot(5 * MM, 1.6 * MM, lab.PAD_LENGTH + 8 * MM))
        self.assertEqual(f(found[0] / MM, 1, "mm"), "10.3 mm")
        self.assertIn("= 10.3 mm", answers)
        self.assertEqual(f(lab.air_path(side_a, side_b)[0] / MM, 0, "mm"), "5 mm")
        # Question 5: the package states 8 mm, 8.5 mm are asked for.
        self.assertIn("0.5 mm short", answers)

    # ---- what a practice lesson on a safety subject must say
    def test_the_lesson_gives_no_compliance_guidance_and_no_value_of_a_standard(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("not compliance guidance", en)
        self.assertIn("不是合规指导", zh)
        self.assertGreaterEqual(en.count("assumed, taken from no standard"), 3)
        self.assertGreaterEqual(zh.count("不取自任何标准"), 3)
        for phrase in ("qualified reviewer", "dielectric tests", "prepares for a design review and for the laboratory"):
            self.assertIn(phrase, en)
        # The standard is named for orientation; no clause, table, class boundary or category value is given.
        for edition in (en, zh):
            self.assertNotRegex(edition, r"(?i)\btable \d|\bclause \d|category (?:I|II|III|IV)\b|pollution degree \d|\bCTI\s*[<>≥≤=]|group (?:I|II|III)[ab]?\b")
            self.assertNotRegex(edition, r"污染等级\s*\d|过电压类别\s*[IV\d]|材料组别\s*[IV]")
        r = lab.analyse()
        self.assertIn("not compliance guidance", " ".join(r["limitations"]))
        self.assertTrue(all("taken from no standard" in line for line in r["assumed"][:4]))

    def test_every_figure_says_that_it_is_a_model_or_a_calculation_and_how_it_is_scaled(self):
        for name, function in figures.FIGURES.items():
            for language in ("en", "zh-CN"):
                figures_kit = sys.modules["course_figure_kit"]
                figures_kit.LANG = language
                try:
                    fig = function()
                finally:
                    figures_kit.LANG = "en"
                if language == "en":
                    self.assertRegex(fig.subtitle, r"[Mm]odel|[Cc]alculation", name)
                    self.assertRegex(fig.subtitle, r"to scale|Calculation", name)
                else:
                    self.assertRegex(fig.subtitle, r"模型|计算", name)
                    self.assertRegex(fig.subtitle, r"比例|计算", name)
        for file in sorted((course.ROOT / figures.OUT).glob("p6-*.svg")):
            content = re.sub(r"<[^>]+>", " ", file.read_text(encoding="utf-8"))          # a note may be wrapped anywhere
            if ".zh-CN" in file.name:
                self.assertIn("不是测量值", re.sub(r"\s+", "", content), file.name)
            else:
                self.assertRegex(re.sub(r"\s+", " ", content), r"[Nn]ot a measurement", file.name)

    # ---- the interactive figure
    def test_every_frame_of_the_slot_figure_shows_what_the_lab_computes(self):
        data = self.manifest("p6-slot")
        self.assertEqual([step["number"] for step in data["steps"]], [round(each / MM, 6) for each in lab.SLOT_LENGTHS])
        self.assertEqual(data["steps"][data["default"]]["number"], round(lab.SLOT_LENGTH / MM, 6))
        self.assertEqual(data["parameter"]["kind"], "range")
        given = lab.analyse()["given"]["link"]
        for step in data["steps"]:
            again = lab.analyse(slot_length=step["number"] * MM)["link"]["slot"]         # the step computed as its own design
            kept = again["check"]["passes"]
            short = f(-v(again["check"]["creepage_margin"]) / MM, 1, "mm")
            en = [mm(again["clearance"]), mm(again["creepage"]), "both distances kept" if kept else f"creepage short by {short}"]
            zh = [mm(again["clearance"]), mm(again["creepage"]), "两个给定距离都满足" if kept else f"爬电距离还差 {short}"]
            self.assertEqual([readout["value"]["en"] for readout in step["readouts"]], en)
            self.assertEqual([readout["value"]["zh-CN"] for readout in step["readouts"]], zh)
            self.assertEqual(kept, v(again["creepage"]) >= v(given["creepage"]) and v(again["clearance"]) >= v(given["clearance"]))
            value = "no slot" if step["number"] == 0 else f"{step['number']:.0f} mm"
            self.assertEqual(step["value"]["en"], value)
            for file, content in self.frame_texts("p6-slot", step).items():
                chinese = ".zh-CN" in file
                for text in (zh if chinese else en) + [mm(given["clearance"]), mm(given["creepage"]), "不开槽" if chinese and step["number"] == 0 else value]:
                    self.assertIn(text, content, file)
            self.assertIn(f(v(again["creepage"]) / MM, 1), step["alt"]["en"])
            self.assertIn(f(v(again["creepage"]) / MM, 1), step["alt"]["zh-CN"])
            self.assertIn("are kept" if kept else "not reached", step["alt"]["en"])
        # The plain figure is the slot of the worked example, and the caption names its length.
        self.assertIn("slot 12 mm long", self.text())
        passing = [step["number"] for step in data["steps"] if step["readouts"][2]["value"]["en"] == "both distances kept"]
        self.assertEqual(passing, [12.0, 14.0, 16.0])
        self.assertTrue(10.0 < v(lab.analyse()["link"]["shortest_slot_that_keeps_the_creepage"]) / MM < 12.0)


if __name__ == "__main__":
    unittest.main()
