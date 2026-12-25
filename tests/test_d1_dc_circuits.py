"""The lesson on DC circuit fundamentals: beside the checks every picture-first lesson inherits, the statements the
lesson makes about its numbers, its agreement with the lab of the next lesson, its self-check answers, its place in
the course, and the numbers of every frame of its interactive figure."""
import json
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lesson_checks import MINUS, ROOT, LessonChecks, catalogue, f, v  # noqa: E402

import circuit_methods as next_lab  # noqa: E402
import dc_circuits as lab  # noqa: E402
import d1_dc_circuits as figures  # noqa: E402

SLUG = "dc-circuit-fundamentals"
CELL = "../../power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance"


def trim(value: float, digits: int = 1) -> str:
    text = f"{value:.{digits}f}"
    return (text.rstrip("0").rstrip(".") if "." in text else text).replace("-", MINUS)


def drawn(name: str) -> str:
    return re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / name).read_text(encoding="utf-8")).replace("\u200b", "")


class DcCircuitFundamentals(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/foundations/circuits", "f.dc-circuits"
    FIGURES = figures
    GIVEN: list[str] = []
    INTERACTIVE = ("d1-divider",)

    def quoted(self) -> list[str]:
        """What the lab computes now, formatted as the lesson prints it."""
        d = lab.default_example()
        ohm, loaded, unloaded, source = d["ohm"], d["power_balance"], d["power_balance_unloaded"], d["real_source"]
        return [
            f(v(ohm["voltage"]), 0, "V"), f(v(ohm["resistance"]), 1, "Ω"), f(v(ohm["current"]), 1, "A"), f(v(ohm["power"]), 0, "W"),
            f(v(loaded["input_voltage"]), 0, "V"), f(v(loaded["r_top"]), 1, "Ω"), f(v(loaded["load_resistance"]), 1, "Ω"),
            f(v(d["series"]["equivalent_resistance"]), 1, "Ω"), f(v(unloaded["top_current"]), 0, "A"),
            f(v(unloaded["output_voltage"]), 0, "V"), f(v(unloaded["source_power"]), 0, "W"),
            f(v(d["bottom_parallel_load"]["equivalent_resistance"]), 1, "Ω"),
            f(v(loaded["output_voltage"]), 1, "V"), f(v(loaded["top_voltage"]), 1, "V"),
            f(v(loaded["top_current"]), 0, "A"), f(v(loaded["bottom_current"]), 0, "A"), f(v(loaded["load_current"]), 0, "A"),
            f(v(loaded["top_power"]), 1, "W"), f(v(loaded["bottom_power"]), 1, "W"), f(v(loaded["load_power"]), 1, "W"),
            f(v(loaded["source_power"]), 0, "W"), f(100 * v(loaded["efficiency"]), 1, "%"),
            f(100 * v(d["series_dropper"]["efficiency"]), 0, "%"),
            f(v(source["open_circuit_voltage"]), 0, "V"), f(v(source["internal_resistance"]), 1, "Ω"), f(v(source["load_current"]), 1, "A"),
            f(v(source["terminal_voltage"]), 1, "V"), f(v(source["short_circuit_current"]), 0, "A"),
        ]

    def test_statements_about_the_numbers_hold(self):
        d = lab.default_example()
        ohm, loaded, unloaded, source = d["ohm"], d["power_balance"], d["power_balance_unloaded"], d["real_source"]
        # Ohm's law and the three forms of a resistor's power; the source delivers what the resistor takes.
        volts, amps, ohms = v(ohm["voltage"]), v(ohm["current"]), v(ohm["resistance"])
        self.assertAlmostEqual(volts, ohms * amps)
        for power in (volts * amps, ohms * amps ** 2, volts ** 2 / ohms):
            self.assertAlmostEqual(v(ohm["power"]), power)
        single = {b["name"]: b for b in d["network"]["branches"]}
        loop = {b["name"]: b for b in lab.solve_network(lab.example_network("single-resistor"))["branches"]}
        self.assertAlmostEqual(v(loop["R1"]["power"]), 30.0)
        self.assertAlmostEqual(v(loop["V1"]["power"]), -30.0)
        self.assertAlmostEqual(v(loop["V1"]["current"]), -2.5)
        # Kirchhoff's current law at the output node and the voltage law round the source loop, as Figure 4 states them.
        self.assertAlmostEqual(v(loaded["top_current"]), v(loaded["bottom_current"]) + v(loaded["load_current"]))
        self.assertAlmostEqual(v(loaded["input_voltage"]), v(loaded["top_voltage"]) + v(loaded["output_voltage"]))
        self.assertTrue(d["kcl_kvl_check"]["passes"])
        self.assertAlmostEqual(v(single["Rtop"]["current"]), v(loaded["top_current"]))
        # Series and parallel, the divider with and without its load.
        top, bottom, load = v(loaded["r_top"]), v(loaded["r_bottom"]), v(loaded["load_resistance"])
        self.assertAlmostEqual(v(d["series"]["equivalent_resistance"]), top + bottom)
        self.assertAlmostEqual(v(d["bottom_parallel_load"]["equivalent_resistance"]), bottom * load / (bottom + load))
        self.assertAlmostEqual(v(unloaded["output_voltage"]), 24.0 * bottom / (top + bottom))
        lower = v(d["bottom_parallel_load"]["equivalent_resistance"])
        self.assertAlmostEqual(v(loaded["output_voltage"]), 24.0 * lower / (top + lower))
        self.assertLess(v(loaded["output_voltage"]), v(unloaded["output_voltage"]))
        # The power balance and the efficiency; the unloaded divider wastes all it draws.
        parts = v(loaded["top_power"]) + v(loaded["bottom_power"]) + v(loaded["load_power"])
        self.assertAlmostEqual(parts, v(loaded["source_power"]))
        self.assertAlmostEqual(v(loaded["source_power"]), 24.0 * v(loaded["top_current"]))
        self.assertAlmostEqual(v(loaded["efficiency"]), v(loaded["load_power"]) / v(loaded["source_power"]))
        self.assertEqual(v(unloaded["load_power"]), 0.0)
        self.assertAlmostEqual(v(unloaded["power_lost_in_divider"]), v(unloaded["source_power"]))
        # Smaller resistors sag less and waste more.
        stiff = lab.divider_power_balance(24.0, 0.24, 0.24, 4.8)
        self.assertGreater(v(stiff["output_voltage"]), v(loaded["output_voltage"]))
        self.assertGreater(v(stiff["power_lost_in_divider"]), v(loaded["power_lost_in_divider"]))
        self.assertLess(v(stiff["efficiency"]), 0.5)
        # A divider chosen to give 12 V with the load connected: at most 50 %, reached without the lower resistor.
        dropper = d["series_dropper"]
        self.assertAlmostEqual(v(dropper["output_voltage"]), 12.0)
        self.assertAlmostEqual(v(dropper["efficiency"]), 0.5)
        for bottom in (1.2, 2.4, 24.0):
            upper = bottom * 4.8 / (bottom + 4.8)
            chosen = lab.divider_power_balance(24.0, upper, bottom, 4.8)
            self.assertAlmostEqual(v(chosen["output_voltage"]), 12.0)
            self.assertLess(v(chosen["efficiency"]), 0.5)
            self.assertGreater(v(chosen["top_current"]), v(chosen["load_current"]))
        # The real source: a straight line between the open-circuit voltage and the short-circuit current.
        self.assertAlmostEqual(v(source["terminal_voltage"]), 24.0 - v(source["internal_resistance"]) * v(source["load_current"]))
        self.assertAlmostEqual(v(source["short_circuit_current"]), 24.0 / v(source["internal_resistance"]))
        self.assertEqual(v(lab.real_source(24.0, 0.2, 0.0)["terminal_voltage"]), 24.0)
        self.assertAlmostEqual(v(lab.real_source(24.0, 0.2, 120.0)["terminal_voltage"]), 0.0)
        # The source sags far less than the divider at the same kind of load.
        self.assertLess(24.0 - v(source["terminal_voltage"]), v(unloaded["output_voltage"]) - v(loaded["output_voltage"]))

    def test_the_next_lesson_computes_the_same_divider(self):
        loaded = lab.default_example()["power_balance"]
        th = next_lab.analyse()["thevenin"]
        self.assertAlmostEqual(v(th["load_voltage"]), v(loaded["output_voltage"]))
        self.assertAlmostEqual(v(th["load_power"]), v(loaded["load_power"]))
        self.assertAlmostEqual(v(th["heat_in_the_real_divider"]), v(loaded["power_lost_in_divider"]))
        self.assertAlmostEqual(v(th["open_circuit_voltage"]), v(lab.default_example()["power_balance_unloaded"]["output_voltage"]))
        self.assertAlmostEqual(v(th["resistance"]), v(lab.default_example()["voltage_divider"]["thevenin_resistance"]))

    def test_self_check_answers(self):
        lower = 1.0 * 1.0 / (1.0 + 1.0)
        inner = (24.0 - 23.0) / 4.0
        answers = [f(10 * 3, 0, "V"), f(30 * 3, 0, "W"), f(12 * -2, 0, "W"), f(5 - 1.5, 1, "A"), f(24 * 1 / (3 + 1), 0, "V"),
                   f(lower, 1, "Ω"), f(24 * lower / (3 + lower), 2, "V"), f(inner, 2, "Ω"), f(24 / inner, 0, "A")]
        self.assertEqual(answers, ["30 V", "90 W", MINUS + "24 W", "3.5 A", "6 V", "0.5 Ω", "3.43 V", "0.25 Ω", "96 A"])
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"{language}: the answers do not hold {string!r}")
        # The lab gives the same.
        first = lab.ohm(i=3.0, r=10.0)
        self.assertEqual((f(v(first["voltage"]), 0, "V"), f(v(first["power"]), 0, "W")), (answers[0], answers[1]))
        self.assertTrue(lab.kcl_kvl_check(branch_currents=[-5.0, 1.5, 3.5])["passes"])
        divider = lab.voltage_divider(24.0, 3.0, 1.0, 1.0)
        self.assertEqual(f(v(divider["output_unloaded"]), 0, "V"), answers[4])
        self.assertEqual(f(v(divider["r_bottom_parallel_load"]), 1, "Ω"), answers[5])
        self.assertEqual(f(v(divider["output_loaded"]), 2, "V"), answers[6])
        source = lab.real_source(24.0, inner, 4.0)
        self.assertAlmostEqual(v(source["terminal_voltage"]), 23.0)
        self.assertEqual(f(v(source["short_circuit_current"]), 0, "A"), answers[8])

    def test_the_figures_show_what_the_lab_computes(self):
        d = lab.default_example()
        loaded, source = d["power_balance"], d["real_source"]
        for tail in (".svg", ".narrow.svg", ".zh-CN.svg", ".zh-CN.narrow.svg"):
            loop = drawn("d1-loop" + tail)
            for string in (f"= {trim(v(d['ohm']['current']))} A", f"{trim(v(d['ohm']['resistance']))} Ω", f"= {trim(v(d['ohm']['power']))} W"):
                self.assertIn(string, loop, tail)
            marks = drawn("d1-directions" + tail)
            for string in ("= +2.5 A", f"= {MINUS}2.5 A", "= +30 W", f"= {MINUS}30 W"):
                self.assertIn(string, marks, tail)
            node = drawn("d1-kirchhoff" + tail)
            for key in ("top_current", "bottom_current", "load_current"):
                self.assertIn(f"{trim(v(loaded[key]))} A", node, tail)
            for string in (f"{trim(v(loaded['output_voltage']))} V", f"{trim(v(loaded['top_voltage']))} V"):
                self.assertIn(string, node, tail)
            real = drawn("d1-source" + tail)
            for string in (f"{trim(v(source['terminal_voltage']))} V", f"{trim(v(source['internal_resistance']))} Ω",
                           f"{trim(v(source['short_circuit_current']))} A"):
                self.assertIn(string, real, tail)
        ohm = drawn("d1-ohm.svg")
        self.assertIn("12 V × 2.5 A = 30 W", ohm)

    def test_every_frame_shows_what_the_lab_computes(self):
        rows = lab.default_example()["against_load"]
        data = self.manifest("d1-divider")
        self.assertTrue(6 <= len(data["steps"]) <= 9)
        self.assertEqual((data["parameter"]["kind"], data["parameter"]["id"]), ("range", "load"))
        # From no load to a heavy load: the parameter rises with the load's conductance.
        numbers = [step["number"] for step in data["steps"]]
        self.assertEqual(numbers[0], 0.0)
        self.assertIsNone(rows[0]["load_resistance"])
        for number, row in zip(numbers[1:], rows[1:]):
            self.assertAlmostEqual(number, 1.0 / v(row["load_resistance"]), places=6)
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "4.8 Ω")
        names, expected = [], []
        for row in rows:
            name = {"en": "no load", "zh-CN": "空载"} if row["load_resistance"] is None else dict.fromkeys(("en", "zh-CN"), f"{trim(v(row['load_resistance']))} Ω")
            names.append(name)
            readouts = [f"{trim(v(row['output_voltage']))} V", f"{v(row['load_current']):.2f} A", f"{trim(100 * v(row['efficiency']))} %"]
            # The read-outs multiply to the stated power to within their rounding.
            self.assertAlmostEqual(float(readouts[0][:-2]) * float(readouts[1][:-2]), v(row["load_power"]), delta=0.12)
            expected.append({"readouts": {"en": readouts, "zh-CN": readouts},
                             "drawn": readouts + [f"{trim(v(row['load_power']))} W", f"{trim(v(row['source_power']))} W"]})
        self.frames_show("d1-divider", [name["en"] for name in names], expected)
        outputs = [v(row["output_voltage"]) for row in rows]
        self.assertEqual(outputs, sorted(outputs, reverse=True))
        for step, row, name in zip(data["steps"], rows, names):
            self.assertEqual(step["value"], name)
            self.assertEqual([r["label"]["en"] for r in step["readouts"]], ["Output voltage", "Load current", "Efficiency"])
            self.assertEqual([r["label"]["zh-CN"] for r in step["readouts"]], ["输出电压", "负载电流", "效率"])
            for language in ("en", "zh-CN"):
                self.assertIn(f"{trim(v(row['output_voltage']))} V", step["alt"][language])
                self.assertIn(f"{trim(v(row['source_power']))} W", step["alt"][language])
            for file, content in self.frame_texts("d1-divider", step).items():
                self.assertIn(name["zh-CN" if ".zh-CN" in file else "en"], content, file)

    def test_the_bars_of_a_frame_have_the_lengths_the_lab_gives(self):
        rows = lab.default_example()["against_load"]
        data = self.manifest("d1-divider")
        most = max(v(row["source_power"]) for row in rows)
        for step, row in zip(data["steps"], rows):
            content = (ROOT / figures.OUT / f"{step['frame']}.svg").read_text(encoding="utf-8")
            widths = {cls: float(width) for width, cls in re.findall(r'<rect x="[^"]+" y="[^"]+" width="([^"]+)" height="[^"]+" rx="[^"]+" class="(s\df)" style', content)}
            self.assertAlmostEqual(widths["s1f"] / 414.0, v(row["output_voltage"]) / (12.0 * 1.12), places=3)
            for key, cls in (("load_power", "s3f"), ("bottom_power", "s4f"), ("top_power", "s2f")):
                self.assertAlmostEqual(widths.get(cls, 0.0) / 414.0, v(row[key]) / (most * 1.04), places=3)

    def test_the_chinese_texts_of_the_manifest_hold_no_english_word(self):
        data = self.manifest("d1-divider")
        texts = [data["parameter"]["label"]["zh-CN"]]
        for step in data["steps"]:
            texts += [step["value"]["zh-CN"], step["alt"]["zh-CN"]] + [r[key]["zh-CN"] for r in step["readouts"] for key in ("label", "value")]
        for text in texts:
            self.assertNotRegex(text, r"[A-Za-z]{3,}", text)
        self.assertNotRegex(json.dumps(data, ensure_ascii=False), "欧|ohms")

    def test_the_lesson_stands_where_the_map_puts_it(self):
        lessons = {row["slug"]: row for row in catalogue.build()[catalogue.LESSONS_OUT]["lessons"]}
        for suffix in ("", "-zh"):
            row = lessons[SLUG + suffix]
            self.assertEqual(row["level"], "beginner")
            self.assertEqual(row["labs"], ["labs/foundations/dc_circuits.py"])
            self.assertEqual(row["estimated_time"], 50)
            self.assertEqual(row["covers"], ["f.quantities"])
            self.assertEqual(row["academic_references"], ["mit-6-002-2007"])
            self.assertEqual(row["next"][:2], ["circuit-analysis-methods" + suffix, "rates-areas-and-first-order-equations" + suffix])
            self.assertEqual(row["url"], f"/academy/foundations/{SLUG}{suffix}/")
        self.assertEqual(lessons[SLUG]["translation_status"], "original")
        self.assertEqual(lessons["first-circuit-zh"]["next"][0], SLUG + "-zh")
        self.assertEqual(lessons["first-circuit-zh"]["status"], "available")
        course = json.loads((ROOT / "curriculum/map.json").read_text(encoding="utf-8"))
        modules = [module for subject in course["subjects"] for module in subject["modules"]]
        module = next(module for module in modules if module["id"] == "f.dc-circuits")
        self.assertEqual(module["lessons"], ["first-circuit-zh", SLUG, SLUG + "-zh", "circuit-analysis-methods", "circuit-analysis-methods-zh"])

    def test_the_switching_cell_is_linked_and_the_planned_lesson_is_not(self):
        for language, tail, names in (("en", ".md", ("Previous: [Quantities, units and engineering estimation](", "No AIPE tool is needed for this lesson.")),
                                      ("zh-CN", ".zh-CN.md", ("上一课：[物理量、单位与工程估算](", "本课不需要任何 AIPE 工具。"))):
            body = self.text(language=language)
            for name in names:
                self.assertIn(name, body)
            self.assertEqual(body.count(CELL + tail), 2)
            self.assertTrue((ROOT / self.FOLDER / (CELL + tail)).resolve().is_file())
            for target in ("../mathematics/quantities-units-and-estimation" + tail, "circuit-analysis-methods" + tail,
                           "capacitors-inductors-and-rc-rl-transients" + tail):
                self.assertIn(f"]({target})", body)
                self.assertTrue((ROOT / self.FOLDER / target).resolve().is_file(), target)
            self.assertNotIn("rates-areas-and-first-order-equations", body)  # that lesson has no resistor circuit
            self.assertIn("assumed, describes no product" if language == "en" else "假设值，不对应任何产品", body)
        # The lesson this one says takes up its load does so.
        later = (ROOT / self.FOLDER / "capacitors-inductors-and-rc-rl-transients.md").read_text(encoding="utf-8")
        self.assertIn("4.8 Ω", later)

    def test_the_sign_convention_is_said_once_and_the_exception_is_named(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("Unless it says otherwise, this course draws the arrow into the terminal marked plus", en)
        self.assertIn("除非另有说明", zh)
        self.assertIn("positive charge flows along it", en)
        self.assertIn("正电荷顺着箭头流动", zh)
        self.assertIn("is the power the source delivers", en)
        self.assertIn("from minus to plus is a rise", en)
        # The conventions are drawn as well as stated: polarity on every resistor of Figure 4, arrow and polarity in Figure 6.
        for tail in (".svg", ".narrow.svg", ".zh-CN.svg", ".zh-CN.narrow.svg"):
            self.assertEqual(drawn("d1-kirchhoff" + tail).count(">+<") + (ROOT / figures.OUT / ("d1-kirchhoff" + tail)).read_text(encoding="utf-8").count(">+</text>"), 3, tail)
            self.assertIn("= 2.5 A", drawn("d1-source" + tail), tail)
            self.assertIn("58.75 W", drawn("d1-source" + tail), tail)
            self.assertIn("= 12 V", drawn("d1-loop" + tail), tail)
        self.assertIn("counted out of the plus terminal", en)
        self.assertIn("流入标正号的端子", zh)
        self.assertIn("从正端流出", zh)


if __name__ == "__main__":
    unittest.main()
