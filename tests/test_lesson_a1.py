"""The lesson "From specification to design review": every number taught is computed by its lab from the labs of the
running inverter design, the statements the lesson makes about those numbers hold, and every frame of the interactive
figure shows what the lab computes for its ambient temperature."""
import dataclasses
import re
import unittest

import lesson_checks as course
from lesson_checks import f

import design_review as lab  # noqa: E402
import device_core as dev  # noqa: E402
import loss_core as lc  # noqa: E402
import thermal_electro as electro_lab  # noqa: E402
import a1_design_review as figures  # noqa: E402

DEGREE_C = "\u00b0C"
MU = "\u03bc"
# How the lesson and its figures print the value and the limit of each row: factor, decimals, unit.
PRINT = {
    "modulation_index": (1.0, 3, ""), "voltage_peak": (1.0, 0, "V"), "device_current": (1.0, 2, "A"), "induced_gate": (1.0, 2, "V"),
    "dead_time": (1e9, 1, "ns"), "short_circuit": (1e6, 2, MU + "s"), "loss": (1.0, 1, "W"), "junction_steady": (1.0, 1, DEGREE_C),
    "junction_overload": (1.0, 1, DEGREE_C), "capacitor_current": (1.0, 2, "A"),
}
NAMES = {
    "modulation_index": "Modulation index", "voltage_peak": "Turn-off voltage peak", "device_current": "Device RMS current",
    "induced_gate": "Induced gate voltage", "dead_time": "Dead time needed", "short_circuit": "Short-circuit time",
    "loss": "Loss at rated power", "junction_steady": "Junction, steady", "junction_overload": "Junction, overload",
    "capacitor_current": "Capacitor RMS current",
}


def v(quantity: dict) -> float:
    return quantity["value"]


def pair(key: str, row: dict) -> str:
    factor, digits, unit = PRINT[key]
    return f"{f(factor * v(row['value']), digits)} / {f(factor * v(row['limit']), digits, unit)}"


def percent(share: float, digits: int = 1) -> str:
    return f(100.0 * share, digits, "%")


def drawn(name: str) -> str:
    """The text drawn in a figure file, without markup."""
    return re.sub(r"<[^>]+>", "", (course.ROOT / figures.OUT / name).read_text(encoding="utf-8"))


class DesignReview(course.LessonChecks, unittest.TestCase):
    SLUG = "converter-specification-to-design-review"
    FOLDER = "curriculum/power-electronics/systems-integration"
    MODULE = "pe.applications"
    FIGURES = figures
    INTERACTIVE = ("a1-review",)
    LEAST_DELIMITERS = 10   # a lesson about a review has one equation and a handful of symbols
    # The running design and the assumed conditions the lesson states: 10 kW (and steps of 10 %), 400 V, 800 V, an
    # ambient of 40 degC, a worst-case ambient of 55 degC, on-resistance up to 1.3 times typical, 20 nH of loop.
    GIVEN = ["10", "400", "800", "40", "55", "1.3", "20"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()
        cls.rows = lab.by_id(cls.r["review"]["rows"])
        cls.corner = {row["id"]: row for row in cls.r["corner"]["rows"]}
        cls.inputs = {item["id"]: item for item in cls.r["sensitivity"]["inputs"]}

    def quoted(self) -> list[str]:
        r, rows, corner = self.r, self.rows, self.corner
        peak, loss, steady = rows["voltage_peak"], rows["loss"], rows["junction_steady"]
        return [
            f(v(peak["value"]), 0, "V"), f(v(peak["limit"]), 0, "V"), f(v(peak["margin"]), 0, "V"), percent(v(peak["margin_share"])),
            f(v(loss["value"]), 1, "W"), f(v(loss["limit"]), 1, "W"), percent(v(r["inputs"]["required_efficiency"])),
            f(v(steady["value"]), 1, DEGREE_C), f(v(steady["margin"]), 1, "K"), f(v(steady["limit"]), 0, DEGREE_C),
            f(v(corner["junction_steady"]["corner"]["value"]), 1, DEGREE_C), f(v(corner["voltage_peak"]["corner"]["value"]), 0, "V"),
            f(v(self.inputs["dc_link_voltage"]["smallest_margin"]), 1, "V"),
            percent(v(r["efficiency_condition"]["holds_from_load_share"]), 0),
        ]

    # ---- the givens are the running design and the lab's defaults
    def test_the_givens_are_the_running_design_and_the_defaults_of_the_lab(self):
        design, inputs, c = self.r["design"], self.r["inputs"], self.r["corner"]
        self.assertEqual([v(design["power"]), v(design["line_to_line_voltage_rms"]), v(design["dc_link_voltage"]), v(design["ambient_temperature"])],
                         [10e3, 400.0, 800.0, 40.0])
        self.assertEqual([v(inputs["highest_ambient_temperature"]), v(c["on_resistance_over_typical"]), round(1e9 * dev.L_LOOP, 9)], [55.0, 1.3, 20.0])
        self.assertEqual((v(inputs["sensitivity_step"]), v(inputs["dc_link_tolerance"])), (0.10, 0.05))   # "10 % either way", "within 5 %"
        self.assertEqual((lc.OP.power, lc.OP.v_dc, lc.OP.v_ll_rms, lc.T_AMBIENT), (10e3, 800.0, 400.0, 40.0))

    # ---- the statements the lesson makes about its numbers
    def test_key_picture_and_objectives(self):
        order = [row["id"] for row in self.r["review"]["rows"]]
        self.assertEqual(len(order), 10)                       # "ten horizontal bars"
        self.assertEqual(order[0], "voltage_peak")             # "the tightest row at the top"
        self.assertEqual(order[-1], "short_circuit")           # "the short-circuit time at the bottom uses least"
        self.assertTrue(self.r["review"]["all_rows_meet"])

    def test_a_requirement_becomes_a_row(self):
        e = self.r["efficiency_condition"]
        self.assertTrue(e["holds_at_rated_power"])              # "met at rated power"
        self.assertFalse(e["holds_at_the_lowest_load"])         # "and missed below 23 % of it"
        points = {round(v(p["load_share"]), 2): v(p["efficiency"]) for p in e["curve"]}
        self.assertLess(points[0.2], v(e["required_efficiency"]))
        self.assertGreater(points[0.3], v(e["required_efficiency"]))
        self.assertTrue(0.2 < v(e["holds_from_load_share"]) < 0.3)
        # Alternative text: "rises steeply at light load and is nearly flat above half load".
        above = [value for load, value in points.items() if load >= 0.5]
        self.assertLess(max(above) - min(above), 0.002)
        self.assertGreater(points[0.5] - points[0.05], 0.03)
        # "Compact" never became a quantity; "efficient" became the loss row with its condition and verification.
        words = self.r["application"]["rows_of_each_word"]
        self.assertEqual(words["compact"], [])
        loss = self.rows[words["efficient"][0]]
        self.assertIn("rated power", loss["condition"])
        self.assertIn("analysis", loss["verification"])
        self.assertIn("measurement", loss["verification"])
        for row in self.r["review"]["rows"]:                    # four parts in every row
            self.assertTrue(row["limit"]["unit"] and row["condition"] and row["verification"])

    def test_margins_rank_the_risks(self):
        # The equation of the lesson, row by row; a temperature is counted from the ambient.
        for row in self.r["review"]["rows"]:
            x, x_lim, x_0 = v(row["value"]), v(row["limit"]), v(row["counted_from"])
            self.assertAlmostEqual(v(row["margin"]), x_lim - x, places=12)
            self.assertAlmostEqual(v(row["margin_share"]), (x_lim - x) / (x_lim - x_0), places=12)
            self.assertEqual(x_0 != 0.0, row["limit"]["unit"] == "degC")
        # "Of the three rows in Figure 3, the one with the widest nominal margin is the one that fails."
        widest = max(self.corner, key=lambda key: v(self.corner[key]["nominal"]["margin_share"]))
        self.assertEqual(widest, "junction_steady")
        self.assertEqual([key for key, row in self.corner.items() if row["corner"]["verdict"] != "meets"], [widest])
        # Alternative text: the worst-case bars of the other two are a little longer and stay below the limit.
        for key in ("voltage_peak", "modulation_index"):
            row = self.corner[key]
            self.assertTrue(v(row["nominal"]["share_of_limit"]) < v(row["corner"]["share_of_limit"]) < 1.0)
            self.assertLess(v(row["corner"]["share_of_limit"]) - v(row["nominal"]["share_of_limit"]), 0.06)

    def test_what_moves_the_tightest_margin(self):
        s = self.r["sensitivity"]
        self.assertEqual(s["row"], self.r["review"]["tightest"])
        spans = {key: v(item["span"]) for key, item in self.inputs.items()}
        others = [span for key, span in spans.items() if key != "dc_link_voltage"]
        self.assertEqual(len(others), 3)                                   # "four horizontal bars"
        self.assertGreater(spans["dc_link_voltage"], 10.0 * max(others))   # "dominates", "many times longer"
        # "the peak is the link voltage plus a small overshoot"
        overshoot = v(self.rows["voltage_peak"]["value"]) - dev.V_DC
        self.assertTrue(0.0 < overshoot < 0.06 * dev.V_DC)
        # "assumed and could be far off": at twice the loop inductance the margin is clearly smaller.
        self.assertLess(v(s["loop_inductance_doubled"]["margin"]), v(s["nominal_margin"]) - 25.0)

    def test_evidence_and_findings(self):
        review = self.r["review"]
        self.assertEqual(review["evidence"], {"analytical": 5, "simulated": 5, "measured": 0})   # "share the rows equally", "empty"
        self.assertTrue(all(row["measured"] == "none" for row in review["rows"]))
        junction = self.r["findings"][1]
        self.assertEqual(list(junction), ["requirement", "evidence", "gap", "action", "owner"])   # "five parts"
        self.assertIn("names no ambient range", junction["gap"])
        self.assertIn("State the ambient range", junction["action"])
        self.assertIn("lower the sink resistance", junction["action"])
        self.assertTrue(junction["owner"].startswith("system engineer"))
        topics = " ".join(item["topic"] for item in self.r["not_reviewed"])
        for word in ("EMC", "insulation", "grid-side control", "pulsed-current", "mechanics", "cost", "lifetime"):
            self.assertIn(word, topics)
        # The lessons named as planned are planned, and are not linked.
        text = self.text()
        self.assertNotIn("conducted-emi-and-filter-design", text)
        self.assertIn("conducted EMI (planned)", text)
        # The lessons of the practice module that are written are linked, in both editions.
        for slug in ("insulation-creepage-and-clearance", "precharge-and-converter-protection", "from-schematic-to-prototype", "measuring-efficiency-and-loss"):
            for language, tail in (("en", ".md"), ("zh-CN", ".zh-CN.md")):
                self.assertIn(f"(../practical-design/{slug}{tail})", self.text(language=language))
                self.assertTrue((course.ROOT / "curriculum/power-electronics/practical-design" / (slug + tail)).is_file())
        self.assertFalse(any("planned" in item["why"] for item in self.r["not_reviewed"]))

    def test_worked_example_recomputed(self):
        rows, corner = self.rows, self.corner
        # Step 1, by hand from the two printed values.
        peak = rows["voltage_peak"]
        self.assertEqual(v(peak["limit"]), 0.8 * dev.MOSFET.v_rated)
        self.assertAlmostEqual(v(peak["margin"]), 960.0 - v(peak["value"]), places=9)
        self.assertEqual(percent((960.0 - v(peak["value"])) / 960.0), "12.3 %")
        self.assertEqual(f(960.0 - round(v(peak["value"])), 0, "V"), f(v(peak["margin"]), 0, "V"))   # from the two printed values
        self.assertEqual(f(150.0 - round(v(rows["junction_steady"]["value"]), 1), 1, "K"), f(v(rows["junction_steady"]["margin"]), 1, "K"))
        # Step 2: the loss that an efficiency of 98.8 % allows at 10 kW.
        self.assertEqual(f(10e3 * (1.0 / 0.988 - 1.0), 1, "W"), f(v(rows["loss"]["limit"]), 1, "W"))
        self.assertLess(v(rows["loss"]["value"]), v(rows["loss"]["limit"]))
        # Step 3: loss and temperature solved together, here by iterating on the loss model of the loss lessons.
        t = lc.T_AMBIENT
        for _ in range(200):
            t = lc.T_AMBIENT + lc.effective_resistance() * lc.position_loss(lc.peak_current(1.0), t)["total"]
        self.assertAlmostEqual(t, v(rows["junction_steady"]["value"]), places=6)
        self.assertAlmostEqual(lc.T_J_DESIGN - t, v(rows["junction_steady"]["margin"]), places=6)
        # Step 4: the worst case, again by iteration, with the larger on-resistance and the hotter ambient.
        worst = dataclasses.replace(lc.MOSFET, r_on_25=1.3 * lc.MOSFET.r_on_25)
        t = 55.0
        for _ in range(400):
            t = 55.0 + lc.effective_resistance() * electro_lab.loss(lc.peak_current(1.0), t, worst)
        self.assertAlmostEqual(t, v(corner["junction_steady"]["corner"]["value"]), places=6)
        self.assertGreater(t, lc.T_J_DESIGN)                                   # "above the limit"
        self.assertEqual(v(self.r["corner"]["dc_link_high"]), 840.0)
        self.assertEqual(v(corner["voltage_peak"]["corner"]["value"]), dev.simulate("off", dev.MOSFET, 840.0, dev.I_LOAD, dev.R_G_OFF_EXT, 25.0, dev.L_LOOP).metrics["v_ds_peak"])
        # Step 5: "a DC link 10 % higher leaves a margin of ..."
        item = self.inputs["dc_link_voltage"]
        self.assertEqual(v(item["smallest_margin"]), v(item["margin_at_plus"]))
        self.assertAlmostEqual(v(item["margin_at_plus"]), 960.0 - dev.simulate("off", dev.MOSFET, 880.0, dev.I_LOAD, dev.R_G_OFF_EXT, 25.0, dev.L_LOOP).metrics["v_ds_peak"], places=9)
        # Step 6.
        self.assertEqual([self.r["review"]["evidence"][k] for k in ("analytical", "simulated", "measured")], [5, 5, 0])

    def test_try_it_and_answers(self):
        # The prediction: with 99 % required, the loss row becomes the tightest and is still met.
        strict = lab.analyse(efficiency_min=0.99)["review"]
        self.assertEqual(strict["tightest"], "loss")
        self.assertTrue(strict["all_rows_meet"])
        self.assertEqual(lab.analyse(t_ambient_max=70.0)["corner"]["rows"][2]["corner"]["verdict"], "does not meet")
        self.assertEqual(lab.analyse(dc_link_tolerance=0.1, efficiency_min=0.99)["model"], "design-review-v1")
        # Answers 2 and 3 by hand; answer 4 quotes the junction row.
        self.assertEqual((f(15.0 - 12.0, 0, "A"), percent((15.0 - 12.0) / 15.0, 0)), ("3 A", "20 %"))
        self.assertEqual((f(150.0 - 125.0, 0, "K"), percent((150.0 - 125.0) / (150.0 - 50.0), 0)), ("25 K", "25 %"))
        share = v(self.rows["junction_steady"]["margin_share"])
        self.assertEqual(percent(share), "33.4 %")
        self.assertAlmostEqual(share, 1.0 / 3.0, delta=0.01)                  # question 4: "a third of its limit"
        text, text_zh = self.text(), self.text(language="zh-CN")
        for string in ("3 A/15 A = 20 %", "= 25 K", "margin is 25 %", "33.4 %"):
            self.assertIn(string, text)
        for string in ("3 A/15 A = 20 %", "= 25 K", "33.4 %"):
            self.assertIn(string, text_zh)

    def test_where_aipe_uses_this(self):
        for language in ("en", "zh-CN"):
            text = self.text(language=language)
            self.assertIn("https://github.com/AIPE-Labs/AIPE-Workflows/blob/v0.5.1/", text)
            self.assertIn("https://github.com/AIPE-Labs/AIPE-Core/blob/v0.2.3/", text)
        self.assertFalse(self.r["aipe"]["executed"])
        self.assertIn("the review prepares for the laboratory and does not replace it", self.text())
        self.assertIn("它为实验室工作做准备，不能代替实验室工作", self.text(language="zh-CN"))

    # ---- the static figures show the lab's numbers
    def test_static_figures_show_what_the_lab_computes(self):
        e, s, c = self.r["efficiency_condition"], self.r["sensitivity"], self.r["corner"]
        for tail in (".svg", ".narrow.svg", ".zh-CN.svg", ".zh-CN.narrow.svg"):
            condition = drawn("a1-condition" + tail)
            for string in (f(100.0 * v(e["at_rated_power"]), 2, "%"), f(100.0 * v(e["at_the_lowest_load"]), 2, "%"),
                           percent(v(e["required_efficiency"])), percent(v(e["holds_from_load_share"]), 0)):
                self.assertIn(string, condition, tail)
            evidence = drawn("a1-evidence" + tail)
            self.assertEqual(len(re.findall(r"\b5\b", evidence)), 2, tail)
            corner = drawn("a1-corner" + tail)
            for key, row in self.corner.items():
                factor, digits, unit = PRINT[key]
                self.assertIn(f"{f(factor * v(row['nominal']['value']), digits)} \u2192 {f(factor * v(row['corner']['value']), digits, unit)}", corner, tail)
                self.assertIn(f"{percent(v(row['nominal']['margin_share']))} \u2192 {percent(v(row['corner']['margin_share']))}", corner, tail)
            for string in (f(v(c["dc_link_high"]), 0, "V"), f(v(c["dc_link_low"]), 0, "V"), f(v(c["ambient"]), 0, DEGREE_C)):
                self.assertIn(string, corner, tail)
            sensitivity = drawn("a1-sensitivity" + tail)
            self.assertIn(f(v(s["nominal_margin"]), 1, "V"), sensitivity, tail)
            for item in s["inputs"]:
                low, high = sorted((v(item["margin_at_minus"]), v(item["margin_at_plus"])))
                self.assertRegex(sensitivity, re.escape(f(low, 1)) + r" (to|至) " + re.escape(f(high, 1, "V")), tail)
        self.assertIn("3", drawn("a1-evidence.svg"))

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        data = self.manifest("a1-review")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual([step["value"]["en"] for step in data["steps"]], [f(t, 0, DEGREE_C) for t in lab.AMBIENTS])
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], f(lc.T_AMBIENT, 0, DEGREE_C))
        self.assertEqual(len(data["steps"]), len(self.r["ambient"]))
        for step, summary in zip(data["steps"], self.r["ambient"]):
            t_ambient = v(summary["ambient"])
            self.assertEqual(step["number"], t_ambient)
            rows = lab.by_id(lab.rows(t_ambient))
            steady = rows["junction_steady"]
            self.assertEqual(v(steady["value"]), v(summary["junction"]))
            tightest = min(rows.values(), key=lambda row: v(row["margin_share"]))
            self.assertEqual(tightest["id"], summary["tightest"])
            wanted = [f(v(steady["value"]), 1, DEGREE_C), f(v(steady["margin"]), 1, "K")]
            self.assertEqual([readout["value"]["en"] for readout in step["readouts"]], wanted + [NAMES[tightest["id"]]])
            self.assertEqual([readout["value"]["zh-CN"] for readout in step["readouts"]][:2], wanted)
            self.assertEqual(step["readouts"][2]["value"]["zh-CN"], figures.NAMES[tightest["id"]][1])
            for language in ("en", "zh-CN"):
                for string in wanted + [percent(v(tightest["margin_share"]))]:
                    self.assertIn(string, step["alt"][language])
            self.assertIn(NAMES[tightest["id"]], step["alt"]["en"])
            failing = [key for key, row in rows.items() if row["verdict"] != "meets"]
            self.assertEqual(sorted(failing), sorted(summary["rows_that_do_not_meet"]))
            self.assertEqual("Every row meets its limit." in step["alt"]["en"], not failing)
            for key in failing:
                self.assertIn(NAMES[key], step["alt"]["en"].split("do not meet their limit:")[1])
            for file, content in self.frame_texts("a1-review", step).items():
                self.assertIn(f"{t_ambient:.0f} {DEGREE_C}", content, file)
                for key, row in rows.items():
                    self.assertIn(f"{pair(key, row)} \u00b7 {percent(v(row['margin_share']))}", content, file)
                    if ".zh-CN" not in file:
                        self.assertIn(NAMES[key], content, file)
                self.assertIn(percent(v(tightest["margin_share"])), content.split("Tightest row:" if ".zh-CN" not in file else "最紧的一行：")[1], file)
        # The names the figures print are those of the lab's rows.
        self.assertEqual({key: names[0] for key, names in figures.NAMES.items()}, {row["id"]: row["name"] for row in self.r["review"]["rows"]})
        self.assertEqual(NAMES, {row["id"]: row["name"] for row in self.r["review"]["rows"]})


if __name__ == "__main__":
    unittest.main()
