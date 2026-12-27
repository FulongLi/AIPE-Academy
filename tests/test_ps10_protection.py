"""The lesson "Overcurrent protection: seeing a fault and clearing it in order" (Power Systems, lesson 10): every number
taught is computed by its lab from the running design, the statements the lesson makes about those numbers hold, every
frame of the interactive figure shows what the lab computes for its step, and the lab keeps its contract."""
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f, v

import network_design as nd  # noqa: E402
import ps_protection as lab  # noqa: E402
import ps10_protection as figures  # noqa: E402


def ka(quantity: dict, digits: int = 2) -> str:
    return f(v(quantity) / 1e3, digits, "kA")


class OvercurrentProtection(course.LessonChecks, unittest.TestCase):
    SLUG = "overcurrent-protection-and-coordination"
    FOLDER = "curriculum/power-systems/network-analysis"
    MODULE = "ps.protection"
    FIGURES = figures
    INTERACTIVE = ("ps10-grading",)
    # The design: pick-up currents of 100 A and 180 A, the relay law with A = 10 s, the margin of 0.3 s, the converter's
    # limit of 1.2 times its rated current, 400 V.
    GIVEN = ["100", "180", "10", "0.3", "1.2", "400"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def quoted(self) -> list[str]:
        r = self.r
        faults, first, again = r["faults"], r["checks_at"], r["regraded"]
        return [
            f(v(r["load"]["feeder"]), 1, "A"), f(v(r["load"]["incomer"]), 1, "A"),
            ka(faults["bus_3_earth"]), ka(faults["bus_3_three_phase"]), ka(faults["bus_2_three_phase"]),
            ka(faults["bus_3_earth"], 3), ka(faults["bus_3_three_phase"], 3), ka(faults["bus_2_three_phase"], 3),
            f(v(r["settings"]["feeder_time"]), 1, "s"), f(v(r["settings"]["incomer_time"]), 1, "s"),
            f(v(r["settings"]["feeder_tms"]), 3), f(v(r["settings"]["incomer_tms"]), 3),
            f(v(first["largest"]["margin"]), 3, "s"), f(v(first["earth"]["margin"]), 2, "s"),
            f(v(again["incomer_tms"]), 3), f(v(again["checks_at"]["grading"]["incomer_time"]), 2, "s"),
            f(v(r["island"]["fault_current"]), 1, "A"), f(v(r["island"]["converter_rated_current"]), 1, "A"),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.FEEDER_PICKUP, nd.INCOMER_PICKUP, nd.RELAY_A, nd.RELAY_B, nd.GRADING_MARGIN, nd.CONVERTER_CURRENT_LIMIT, nd.V_BASE_LV],
                         [100.0, 180.0, 10.0, 1.0, 0.3, 1.2, 400.0])
        self.assertEqual(nd.RELAY_LAW, "t = TMS * A / (M ** B - 1), M = current / pick-up current")
        self.assertEqual((lab.CURRENTS[0], lab.CURRENTS[-1], len(lab.CURRENTS)), (150.0, 3200.0, 10))
        self.assertIn(figures.DEFAULT, lab.CURRENTS)
        source = (course.ROOT / "labs/power-systems/ps_protection.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|\(150\.0|list|\[)", source, flags=re.M), "a lab restates no parameter of the network")
        # The time of the feeder relay is an argument, and its default is the margin of the design.
        self.assertEqual(v(self.r["inputs"]["feeder_time"]), nd.GRADING_MARGIN)
        self.assertEqual(v(self.r["inputs"]["cable_a_length"]), nd.CABLE_A_LENGTH)

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        r = self.r
        self.assertEqual((f(v(r["relay"]["feeder_pickup"]), 0, "A"), f(v(r["relay"]["incomer_pickup"]), 0, "A"), f(v(r["relay"]["grading_margin"]), 1, "s")),
                         ("100 A", "180 A", "0.3 s"))
        self.assertEqual([ka(r["faults"][key]) for key in ("bus_2_three_phase", "bus_3_three_phase", "bus_3_two_phase", "bus_3_earth")],
                         ["3.22 kA", "1.31 kA", "1.13 kA", "0.76 kA"])
        self.assertEqual((f(v(r["load"]["feeder"]), 1, "A"), f(v(r["load"]["incomer"]), 1, "A")), ("64.2 A", "144.3 A"))
        self.assertEqual(f(v(r["island"]["fault_current"]), 0, "A"), "19 A")
        self.assertAlmostEqual(v(r["checks_at"]["grading"]["margin"]), 0.3, places=12)
        self.assertFalse(r["island"]["feeder_operates"] or r["island"]["incomer_operates"])

    # ---- the statements the lesson makes
    def test_statements_of_the_lesson(self):
        r = self.r
        faults, first, again, window = r["faults"], r["checks_at"], r["regraded"], r["pickup_window"]
        amp = 100e3 / (math.sqrt(3.0) * 400.0)
        # The load currents by hand: 40 kW at power factor 0.9 and 400 V; the rated current of the 100 kVA transformer.
        self.assertAlmostEqual(v(r["load"]["feeder"]), 40e3 / 0.9 / (math.sqrt(3.0) * 400.0), places=9)
        self.assertAlmostEqual(v(r["load"]["incomer"]), amp, places=9)
        # I_load < I_p < I_fault for both relays; the smallest fault is the earth fault at bus 3, not the three-phase one.
        for name in ("feeder", "incomer"):
            self.assertTrue(window[name]["pickup_between"])
            self.assertLess(v(window[name]["largest_load"]), v(window[name]["pickup"]))
            self.assertGreater(v(window[name]["smallest_fault"]), 4.0 * v(window[name]["pickup"]))
        self.assertEqual(faults["smallest"], "bus_3_earth")
        self.assertLess(v(faults["bus_3_earth"]), v(faults["bus_3_two_phase"]))
        self.assertLess(v(faults["bus_3_two_phase"]), v(faults["bus_3_three_phase"]))
        # The fault currents by hand from the design: positive sequence through grid, T1 and cable; zero sequence
        # through T1 and four times the cable (the delta of T1 ends the path).
        z1 = nd.thevenin(3)
        z0 = nd.transformer_impedance() + 4.0 * nd.cable_impedance(nd.CABLE_A_LENGTH)
        self.assertAlmostEqual(v(faults["bus_3_three_phase"]), amp / abs(z1), places=6)
        self.assertAlmostEqual(v(faults["bus_3_earth"]), 3.0 * amp / abs(2.0 * z1 + z0), places=6)
        self.assertAlmostEqual(v(faults["bus_3_two_phase"]), math.sqrt(3.0) * amp / abs(2.0 * z1), places=6)
        self.assertAlmostEqual(v(faults["bus_2_three_phase"]), nd.fault_current(2), places=6)
        # The law by hand: t = TMS * 10 / (M - 1). With TMS = 1 the relay takes 10 s at twice its pick-up current and
        # 1 s at eleven times (Figure 3); at or below the pick-up current it does not operate.
        self.assertAlmostEqual(lab.operating_time(200.0, 100.0, 1.0), 10.0, places=12)
        self.assertAlmostEqual(lab.operating_time(1100.0, 100.0, 1.0), 1.0, places=12)
        self.assertIsNone(lab.operating_time(100.0, 100.0, 1.0))
        self.assertIsNone(lab.operating_time(60.0, 100.0, 1.0))
        # The settings by hand at the grading point.
        grading, largest = v(faults["bus_3_three_phase"]), v(faults["bus_2_three_phase"])
        feeder, incomer = v(r["settings"]["feeder_tms"]), v(r["settings"]["incomer_tms"])
        self.assertAlmostEqual(feeder, 0.3 * (grading / 100.0 - 1.0) / 10.0, places=12)
        self.assertAlmostEqual(incomer, 0.6 * (grading / 180.0 - 1.0) / 10.0, places=12)
        self.assertAlmostEqual(v(first["grading"]["feeder_time"]), 0.3, places=12)
        self.assertAlmostEqual(v(first["grading"]["incomer_time"]), 0.6, places=12)
        # "Both curves fall as the current grows, and so does the distance between them": the margin falls all the way
        # from the smallest to the largest fault current, so it is smallest at the largest.
        low = v(faults["bus_3_earth"])
        margins = [lab.margin(low * (largest / low) ** (k / 50), feeder, incomer) for k in range(51)]
        self.assertTrue(all(a > b for a, b in zip(margins, margins[1:])))
        self.assertTrue(r["smallest_margin"]["at_largest_current"])
        self.assertFalse(r["smallest_margin"]["kept_everywhere"])
        self.assertLess(v(first["largest"]["margin"]), 0.3)
        self.assertGreater(v(first["earth"]["margin"]), 0.3)
        self.assertGreater(v(first["two_phase"]["margin"]), 0.3)
        # For every fault current the relay of cable A operates first.
        for current in lab.CURRENTS:
            row = lab.at_current(current, feeder, incomer)
            self.assertTrue(row["feeder_operates"])
            if row["incomer_operates"]:
                self.assertGreater(v(row["incomer_time"]), v(row["feeder_time"]))
        # Graded at the largest shared current the margin is kept everywhere; the incomer relay is slower at bus 3.
        self.assertAlmostEqual(v(again["checks_at"]["largest"]["margin"]), 0.3, places=12)
        self.assertGreaterEqual(v(again["smallest_margin"]["margin"]), 0.3 - 1e-9)
        self.assertAlmostEqual(v(again["smallest_margin"]["current"]), largest, places=6)
        self.assertGreater(v(again["checks_at"]["grading"]["incomer_time"]), v(first["grading"]["incomer_time"]))
        self.assertEqual(v(again["feeder_tms"]), feeder)
        # The island: 1.2 times the rated current of the converter (10 kW at power factor 0.9), less than the load
        # current and below both pick-up currents.
        island = r["island"]
        self.assertAlmostEqual(v(island["fault_current"]), 1.2 * 10e3 / 0.9 / (math.sqrt(3.0) * 400.0), places=9)
        self.assertLess(v(island["fault_current"]), v(r["load"]["feeder"]))
        self.assertLess(v(island["feeder_multiple"]), 1.0)
        self.assertLess(v(island["incomer_multiple"]), v(island["feeder_multiple"]))
        self.assertEqual(len(island["used_instead"]), 4)
        self.assertTrue(all(r["checks"].values()))
        self.assertIn("fault_currents_equal_design", r["checks"])

    def test_the_lesson_says_what_is_assumed_and_names_no_standard(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("representative and assumed: they describe no real site and follow no standard", en)
        self.assertIn("有代表性的假设值：它们不代表任何实际场站，也不遵循任何标准", zh)
        self.assertIn("taken from no standard", en)
        self.assertIn("不取自任何标准", zh)
        for word in ("IEC", "IEEE", "ANSI", "standard inverse", "very inverse", "extremely inverse", "60255", "C37"):
            self.assertNotIn(word, en)
            self.assertNotIn(word, zh)
        # What is used instead is named in words.
        for word in ("Voltage-based protection", "directional protection", "Differential protection", "communication"):
            self.assertIn(word, en)
        for word in ("基于电压的保护", "方向保护", "差动保护", "通信"):
            self.assertIn(word, zh)
        # The lessons this one rests on are linked, each edition to its own.
        for name in ("unbalanced-faults", "symmetrical-fault-currents"):
            self.assertIn(f"]({name}.md)", en)
            self.assertIn(f"]({name}.zh-CN.md)", zh)
        # Whether the generator set stays in step for as long as the relays take is answered in the lesson on the swing
        # equation: both editions carry the link, at the end of the worked example, and repeat no number there.
        for text, target, name, heading, closing in (
                (en, "swing-equation-and-equal-area-criterion.md", "The swing equation and the equal-area criterion", "## Worked example", "## Try it"),
                (zh, "swing-equation-and-equal-area-criterion.zh-CN.md", "摇摆方程与等面积定则", "## 算例", "## 动手试试")):
            link = f"[{name}](../dynamics-and-stability/{target})"
            example = text.split(heading)[1].split(closing)[0]
            self.assertEqual(example.count(link), 1)
            sentence = next(line for line in example.splitlines() if link in line)
            self.assertNotRegex(sentence.replace(link, ""), r"\d")
            self.assertTrue((course.ROOT / self.FOLDER / "../dynamics-and-stability" / target).resolve().is_file(), target)
        self.assertIn("Whether the generator set stays in step that long is answered in [The swing equation", en)
        # The neighbours of the last line are held to the map by tests/test_reading_order.py; here: the line before it is linked.
        self.assertIn("Previous: [Unbalanced faults: one phase to earth, two phases, two phases to earth](unbalanced-faults.md).", en)
        self.assertIn("上一课：[不对称故障：单相接地、两相短路与两相接地](unbalanced-faults.zh-CN.md)。", zh)

    def test_try_it_and_answers(self):
        r = self.r
        # Prediction: with cable A twice as long and graded at bus 3 again, the margin for a fault at bus 2 shrinks.
        long = lab.analyse(cable_a_length=800.0, sweep=False)
        self.assertEqual(800.0 / nd.CABLE_A_LENGTH, 2.0)
        self.assertLess(v(long["checks_at"]["largest"]["margin"]), v(r["checks_at"]["largest"]["margin"]))
        self.assertAlmostEqual(v(long["checks_at"]["grading"]["margin"]), 0.3, places=9)
        self.assertEqual(v(long["faults"]["bus_2_three_phase"]), v(r["faults"]["bus_2_three_phase"]))
        self.assertTrue(long["pickup_window"]["incomer"]["pickup_between"])
        # Answers 1 to 5.
        largest = r["checks_at"]["largest"]
        fast = lab.analyse(feeder_time=0.2, sweep=False)
        window = r["pickup_window"]["feeder"]
        answers = [f(lab.operating_time(600.0, 100.0, 0.5), 1, "s"),
                   f(v(window["pickup_over_load"]), 2), f(v(window["fault_over_pickup"]), 1), f(v(r["faults"]["bus_3_earth"]), 1, "A"),
                   f(v(largest["feeder_multiple"]), 2), f(v(largest["incomer_multiple"]), 2),
                   f(v(largest["feeder_time"]), 3, "s"), f(v(largest["incomer_time"]), 3, "s"), f(v(largest["margin"]), 3, "s"),
                   f(v(r["checks_at"]["grading"]["feeder_multiple"]), 2), f(v(r["checks_at"]["grading"]["incomer_multiple"]), 2),
                   f(v(fast["settings"]["feeder_tms"]), 3), f(v(fast["settings"]["incomer_tms"]), 3),
                   f(v(r["island"]["fault_current"]), 1, "A"), f(v(r["island"]["feeder_multiple"]), 2)]
        self.assertEqual(answers, ["1.0 s", "1.56", "7.6", "764.6 A", "32.18", "17.88", "0.116 s", "0.223 s", "0.107 s", "13.09", "7.27",
                                   "0.242", "0.314", "19.2 A", "0.19"])
        self.assertAlmostEqual(v(fast["checks_at"]["grading"]["feeder_time"]), 0.2, places=12)
        self.assertAlmostEqual(v(fast["checks_at"]["grading"]["incomer_time"]), 0.5, places=12)
        for language in ("en", "zh-CN"):
            for string in answers:
                self.assertIn(string, self.text(language=language))

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["against_current"]
        feeder, incomer = v(self.r["settings"]["feeder_tms"]), v(self.r["settings"]["incomer_tms"])
        values = [f"{current:.0f} A" for current in lab.CURRENTS]
        wanted = []
        for row, value in zip(rows, values):
            current = v(row["current"])
            # What a row says is the law at that current.
            self.assertAlmostEqual(v(row["feeder_time"]), feeder * 10.0 / (current / 100.0 - 1.0), places=12)
            first = f(v(row["feeder_time"]), 3, "s")
            if row["incomer_operates"]:
                self.assertGreater(current, 180.0)
                self.assertAlmostEqual(v(row["incomer_time"]), incomer * 10.0 / (current / 180.0 - 1.0), places=12)
                self.assertAlmostEqual(v(row["margin"]), v(row["incomer_time"]) - v(row["feeder_time"]), places=12)
                second, gap = f(v(row["incomer_time"]), 3, "s"), f(v(row["margin"]), 3, "s")
                en, zh = [first, second, gap], [first, second, gap]
                kept = v(row["margin"]) >= 0.3
                self.assertEqual(row["keeps_margin"], kept)
                said = ("the margin of 0.3 s is kept", "满足 0.3 s 的时间级差") if kept else ("shorter than the margin of 0.3 s", "小于要求的时间级差 0.3 s")
            else:
                # Below the incomer's pick-up current the frame says so instead of a time.
                self.assertLess(current, 180.0)
                self.assertNotIn("incomer_time", row)
                self.assertNotIn("margin", row)
                en, zh = [first, "does not operate", "does not apply"], [first, "不动作", "不适用"]
                said = ("below the incomer's pick-up of 180 A", "低于进线继电器的动作电流 180 A")
            wanted.append({"readouts": {"en": en, "zh-CN": zh}, "drawn": [value, first], "said": said})
        self.frames_show("ps10-grading", values, wanted)
        data = self.manifest("ps10-grading")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "1300 A")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.CURRENTS))
        for step, row in zip(data["steps"], wanted):
            for file, content in self.frame_texts("ps10-grading", step).items():
                self.assertIn(row["said"][1 if ".zh-CN" in file else 0], content, file)
            for readout in step["readouts"]:
                for language in ("en", "zh-CN"):
                    self.assertLessEqual(len(readout["value"][language]), 24)
        # Only the first step lies below the incomer's pick-up current; the margin is kept up to the step beside the
        # grading point and is too short above it.
        self.assertEqual([row["incomer_operates"] for row in rows], [False] + [True] * 9)
        self.assertEqual([row.get("keeps_margin") for row in rows], [None] + [True] * 6 + [False] * 3)
        # The frames differ visibly: neighbouring steps lie at least a fifth apart in current on the logarithmic scale.
        self.assertTrue(all(b / a >= 1.3 for a, b in zip(lab.CURRENTS, lab.CURRENTS[1:])))
        self.assertTrue(all(b / a <= 1.6 for a, b in zip(lab.CURRENTS, lab.CURRENTS[1:])), "the steps are spread evenly on the logarithmic scale")
        # The default step lies beside the grading point of the lesson.
        self.assertAlmostEqual(figures.DEFAULT / v(self.r["settings"]["graded_at"]), 1.0, delta=0.01)

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"])
        r = self.r
        first, again = r["checks_at"], r["regraded"]["checks_at"]
        for name in ("ps10-parts.svg", "ps10-parts.zh-CN.narrow.svg"):
            for string in ("180 A", "100 A", "11 kV", "400 V"):
                self.assertIn(string, strip(name), name)
        for word in ("current transformer", "breaker", "relay", "fuse", "trip"):
            self.assertIn(word, strip("ps10-parts.svg"))
        for word in ("电流互感器", "断路器", "继电器", "熔断器", "跳闸"):
            self.assertIn(word, strip("ps10-parts.zh-CN.svg"))
        for name in ("ps10-window.svg", "ps10-window.zh-CN.narrow.svg"):
            for string in ("64.2 A &lt; 100 A &lt; 0.76 kA", "144.3 A &lt; 180 A &lt; 0.76 kA", "3.22 kA"):
                self.assertIn(string, strip(name), name)
        for name in ("ps10-law.svg", "ps10-law.zh-CN.narrow.svg"):
            for string in ("10 s", "1 s", f(v(r["settings"]["feeder_tms"]) * 10.0, 2, "s"), f(v(r["settings"]["feeder_tms"]), 3)):
                self.assertIn(string, strip(name), name)
        for name in ("ps10-grading.svg", "ps10-grading.zh-CN.narrow.svg"):
            for string in (f(v(r["settings"]["feeder_tms"]), 3), f(v(r["settings"]["incomer_tms"]), 3), "1.31 kA", "100 A", "180 A"):
                self.assertIn(string, strip(name), name)
        for name in ("ps10-margin.svg", "ps10-margin.zh-CN.narrow.svg"):
            for row in (first, again):
                for key in ("earth", "grading", "largest"):
                    self.assertIn(f(v(row[key]["margin"]), 3, "s"), strip(name), name)
            self.assertIn(f(v(r["regraded"]["incomer_tms"]), 3), strip(name), name)
        for name in ("ps10-island.svg", "ps10-island.zh-CN.narrow.svg"):
            for string in ("19.2 A", "16.0 A", "100 A", "180 A", "0.76 kA", f(v(r["island"]["feeder_multiple"]), 2),
                           f(v(r["island"]["grid_fault_over_converter_fault"]), 0)):
                self.assertIn(string, strip(name), name)
            # The island is compared with the converter's own rated current, not with a load it could not carry.
            self.assertNotIn("64.2 A", strip(name), name)
        # "About 40 times": 764.6 A / 19.2 A = 39.7.
        ratio = v(r["island"]["grid_fault_over_converter_fault"])
        self.assertEqual((f(ratio, 1), f(ratio, 0), f(764.6 / 19.2, 0)), ("39.7", "40", "40"))
        self.assertIn("about 40 times", strip("ps10-island.svg"))
        self.assertIn("约是它的40倍", re.sub(r"\s", "", strip("ps10-island.zh-CN.narrow.svg")))
        self.assertEqual(f(v(r["island"]["converter_rated_current"]), 1, "A"), "16.0 A")
        self.assertAlmostEqual(v(r["island"]["fault_current"]) / v(r["island"]["converter_rated_current"]), nd.CONVERTER_CURRENT_LIMIT, places=12)
        # Every figure says that its data are assumed or that it is a calculation, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, "labs/power-systems/ps_protection.py", ["--feeder-time", "0"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "analytical-example")
        self.assertIn("taken from no standard", result["relay"]["origin"])
        self.assertEqual(len(result["against_current"]), len(lab.CURRENTS))
        for bad in (["--feeder-time", "nan"], ["--feeder-time", "-1"], ["--cable-a-length", "0"], ["--cable-a-length", "5000"]):
            failed = course.run_cli("labs/power-systems/ps_protection.py", *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)

    def test_a_time_setting_is_found_only_above_the_pick_up_current(self):
        with self.assertRaises(ValueError):
            lab.time_setting(90.0, 100.0, 0.3)
        self.assertAlmostEqual(lab.operating_time(500.0, 100.0, lab.time_setting(500.0, 100.0, 0.7)), 0.7, places=12)
        self.assertIsNone(lab.margin(150.0, 0.3, 0.3))


if __name__ == "__main__":
    unittest.main()
