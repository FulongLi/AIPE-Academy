"""The lesson on node, mesh and equivalent-circuit methods: beside the checks every picture-first lesson inherits,
the statements the lesson makes about its numbers, its agreement with the lab of the previous lesson, its self-check
answers, its place in the course, and the numbers of every frame of its interactive figure."""
import json
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lesson_checks import MINUS, ROOT, LessonChecks, catalogue, f, v  # noqa: E402

import circuit_methods as lab  # noqa: E402
import dc_circuits as previous_lab  # noqa: E402
import d2_circuit_methods as figures  # noqa: E402

SLUG = "circuit-analysis-methods"
INVERTER = "../../power-electronics/ac-dc-and-dc-ac/inverter-device-and-dc-link-currents"


def trim(value: float, digits: int = 1) -> str:
    text = f"{value:.{digits}f}"
    return (text.rstrip("0").rstrip(".") if "." in text else text).replace("-", MINUS)


def drawn(name: str) -> str:
    return re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / name).read_text(encoding="utf-8")).replace("\u200b", "")


class CircuitAnalysisMethods(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/foundations/circuits", "f.dc-circuits"
    FIGURES = figures
    GIVEN: list[str] = []
    INTERACTIVE = ("d2-load-line",)

    def quoted(self) -> list[str]:
        """What the lab computes now, formatted as the lesson prints it."""
        d = lab.analyse()
        inputs, node, mesh, th, sup = d["inputs"], d["node_analysis"], d["mesh_analysis"], d["thevenin"], d["superposition"]
        return [
            f(v(inputs["source_voltage"]), 0, "V"), f(v(inputs["top_resistor"]), 1, "Ω"), f(v(inputs["wire_resistance"]), 1, "Ω"),
            f(v(inputs["load_resistor"]), 1, "Ω"), f(v(inputs["second_source_voltage"]), 0, "V"), f(v(inputs["second_resistance"]), 1, "Ω"),
            f(v(node["by_substitution"]["ratio_of_a_to_b"]), 2), f(v(node["node_a_voltage"]), 0, "V"), f(v(node["node_b_voltage"]), 0, "V"),
            f(v(mesh["first_mesh_current"]), 2, "A"), f(v(mesh["second_mesh_current"]), 2, "A"), f(v(node["bottom_current"]), 2, "A"),
            f(v(th["open_circuit_voltage"]), 0, "V"), f(v(th["resistance"]), 1, "Ω"), f(v(th["short_circuit_current"]), 0, "A"),
            f(v(th["load_voltage"]), 1, "V"), f(v(th["sag"]), 1, "V"), f(v(th["load_current"]), 0, "A"), f(v(th["load_power"]), 1, "W"),
            f(v(th["heat_in_the_equivalent_resistance"]), 1, "W"), f(v(th["heat_in_the_real_divider"]), 1, "W"),
            f(v(th["largest_power"]["power"]), 0, "W"), f(100 * v(th["largest_power"]["efficiency_of_the_equivalent"]), 0, "%"),
            f(100 * v(th["largest_power"]["efficiency_of_the_real_divider"]), 1, "%"),
            f(v(d["norton"]["current"]), 0, "A"),
            f(v(sup["first_source_alone"]["voltage"]), 1, "V"), f(v(sup["second_source_alone"]["voltage"]), 1, "V"),
            f(v(sup["both_sources"]["voltage"]), 1, "V"), f(v(sup["first_source_alone"]["power"]), 1, "W"),
            f(v(sup["second_source_alone"]["power"]), 1, "W"), f(v(sup["both_sources"]["power"]), 1, "W"),
        ]

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        node, mesh, th, norton, sup = d["node_analysis"], d["mesh_analysis"], d["thevenin"], d["norton"], d["superposition"]
        va, vb = v(node["node_a_voltage"]), v(node["node_b_voltage"])
        # The two node equations of the lesson hold, and the second one alone gives the ratio used by hand.
        self.assertAlmostEqual((va - 24.0) / 2.4 + va / 2.4 + (va - vb) / 1.2, 0.0)
        self.assertAlmostEqual((vb - va) / 1.2 + vb / 4.8, 0.0)
        self.assertAlmostEqual(va, v(node["by_substitution"]["ratio_of_a_to_b"]) * vb)
        self.assertEqual(node["unknowns"], mesh["unknowns"])
        # The two mesh equations hold; the shared resistor carries the difference, the load gives the voltage of B.
        i1, i2 = v(mesh["first_mesh_current"]), v(mesh["second_mesh_current"])
        self.assertAlmostEqual(2.4 * i1 + 2.4 * (i1 - i2), 24.0)
        self.assertAlmostEqual(2.4 * (i2 - i1) + 1.2 * i2 + 4.8 * i2, 0.0)
        self.assertAlmostEqual(i1 - i2, v(node["bottom_current"]))
        self.assertAlmostEqual(4.8 * i2, vb)
        # Thevenin: open-circuit voltage, the two resistors in parallel, the divider formula, the load line.
        v_th, r_th = v(th["open_circuit_voltage"]), v(th["resistance"])
        self.assertAlmostEqual(v_th, 24.0 * 2.4 / (2.4 + 2.4))
        self.assertAlmostEqual(r_th, 2.4 * 2.4 / (2.4 + 2.4))
        self.assertAlmostEqual(v(th["load_voltage"]), v_th * 4.8 / (r_th + 4.8))
        self.assertAlmostEqual(v(th["load_voltage"]), v_th - r_th * v(th["load_current"]))
        self.assertAlmostEqual(v(th["load_voltage"]), v(th["load_voltage_by_node_analysis"]))
        self.assertAlmostEqual(v(th["sag"]), v_th - v(th["load_voltage"]))
        # The wire only adds to the Thevenin resistance: the same 8 V as node analysis.
        self.assertAlmostEqual(v(th["with_the_wire"]["load_voltage"]), vb)
        # The power is largest where the load equals the Thevenin resistance; there the equivalent is 50 % efficient
        # and the real divider far less; the equivalent says nothing about the heat inside.
        best = th["largest_power"]
        self.assertAlmostEqual(v(best["load"]), r_th)
        self.assertAlmostEqual(v(best["voltage"]), v_th / 2)
        self.assertAlmostEqual(v(best["power"]), v_th ** 2 / (4 * r_th))
        powers = [v(row["power"]) for row in d["against_load"]]
        self.assertEqual(max(powers), v(best["power"]))
        self.assertEqual(powers.index(max(powers)), [v(row["load"]) for row in d["against_load"]].index(r_th))
        self.assertAlmostEqual(v(best["efficiency_of_the_equivalent"]), 0.5)
        self.assertLess(v(best["efficiency_of_the_real_divider"]), 0.2)
        self.assertLess(v(th["heat_in_the_equivalent_resistance"]), v(th["heat_in_the_real_divider"]) / 20)
        # Norton: the short-circuit current beside the same resistance; the same open-circuit voltage and load voltage.
        self.assertAlmostEqual(v(norton["current"]), v_th / r_th)
        self.assertAlmostEqual(v(norton["current"]) * v(norton["resistance"]), v_th)
        self.assertAlmostEqual(v(norton["load_voltage"]), v(th["load_voltage"]))
        # Superposition: the first source alone is the loaded divider; voltages add, powers do not.
        first, other, both = (sup[key] for key in ("first_source_alone", "second_source_alone", "both_sources"))
        self.assertAlmostEqual(v(first["voltage"]), v(th["load_voltage"]))
        self.assertAlmostEqual(v(first["voltage"]) + v(other["voltage"]), v(both["voltage"]))
        self.assertAlmostEqual((24.0 - v(both["voltage"])) / 2.4 + (12.0 - v(both["voltage"])) / 2.4, v(both["voltage"]) / 4.8)
        self.assertGreater(v(both["power"]), v(first["power"]) + v(other["power"]) + 10.0)
        self.assertAlmostEqual(v(both["power"]), v(both["voltage"]) ** 2 / 4.8)

    def test_the_previous_lesson_computes_the_same_divider(self):
        before = previous_lab.default_example()
        th = lab.analyse()["thevenin"]
        self.assertAlmostEqual(v(th["load_voltage"]), v(before["power_balance"]["output_voltage"]))
        self.assertAlmostEqual(v(th["heat_in_the_real_divider"]), v(before["power_balance"]["power_lost_in_divider"]))
        self.assertAlmostEqual(v(th["largest_power"]["efficiency_of_the_real_divider"]), v(before["against_load"][-1]["efficiency"]))
        self.assertAlmostEqual(v(th["largest_power"]["load"]), v(before["against_load"][-1]["load_resistance"]))
        # The older nodal solver finds the same node voltages for the network of Figure 2.
        network = previous_lab.solve_network([
            {"type": "V", "nodes": ["in", "0"], "value": 24.0}, {"type": "R", "nodes": ["in", "a"], "value": 2.4},
            {"type": "R", "nodes": ["a", "0"], "value": 2.4}, {"type": "R", "nodes": ["a", "b"], "value": 1.2},
            {"type": "R", "nodes": ["b", "0"], "value": 4.8}])
        node = lab.analyse()["node_analysis"]
        self.assertAlmostEqual(v(network["node_voltages"]["a"]), v(node["node_a_voltage"]))
        self.assertAlmostEqual(v(network["node_voltages"]["b"]), v(node["node_b_voltage"]))

    def test_self_check_answers(self):
        r_th = 9.0 / 3.0
        answers = [f(r_th, 0, "Ω"), f(9 * 6 / (r_th + 6), 0, "V"), f(20 / 4, 0, "A"), f(24 * 2.4 / 4.8, 0, "V"), "6 − 2 = 4",
                   f(2 * 9.6, 1, "V"), f((2 * 9.6) ** 2 / 4.8, 1, "W")]
        self.assertEqual(answers, ["3 Ω", "6 V", "5 A", "12 V", "6 − 2 = 4", "19.2 V", "76.8 W"])
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"{language}: the answers do not hold {string!r}")
        # The lab gives the same.
        self.assertAlmostEqual(lab.load_point(9.0, r_th, 6.0)[0], 6.0)
        unloaded = lab.analyse(r_load=2e4)["node_analysis"]  # nearly no load
        for key in ("node_a_voltage", "node_b_voltage"):
            self.assertAlmostEqual(v(unloaded[key]), 12.0, places=2)
        both = lab.analyse(v_second=24.0)["superposition"]
        self.assertEqual(f(v(both["both_sources"]["voltage"]), 1, "V"), answers[5])
        self.assertEqual(f(v(both["both_sources"]["power"]), 1, "W"), answers[6])
        self.assertAlmostEqual(v(both["first_source_alone"]["voltage"]), 9.6)
        self.assertAlmostEqual(v(both["second_source_alone"]["voltage"]), 9.6)
        self.assertEqual(f(v(lab.analyse(r_load=1.2)["thevenin"]["load_power"]), 0, "W"), "30 W")  # the prediction of "Try it"

    def test_the_figures_show_what_the_lab_computes(self):
        d = lab.analyse()
        node, mesh, th, sup = d["node_analysis"], d["mesh_analysis"], d["thevenin"], d["superposition"]
        for tail in (".svg", ".narrow.svg", ".zh-CN.svg", ".zh-CN.narrow.svg"):
            key = drawn("d2-equivalent" + tail)
            for string in ("24 V", "2.4 Ω", f"{trim(v(th['open_circuit_voltage']))} V", f"{trim(v(th['resistance']))} Ω"):
                self.assertIn(string, key, tail)
            nodes = drawn("d2-nodes" + tail)
            for string in (f"{trim(v(node['node_a_voltage']))} V", f"{trim(v(node['node_b_voltage']))} V", "1.2 Ω", "4.8 Ω"):
                self.assertIn(string, nodes, tail)
            meshes = drawn("d2-meshes" + tail)
            for string in (f"{trim(v(mesh['first_mesh_current']), 2)} A", f"{trim(v(mesh['second_mesh_current']), 2)} A",
                           f"{trim(v(node['bottom_current']), 2)} A"):
                self.assertIn(string, meshes, tail)
            norton = drawn("d2-norton" + tail)
            for string in (f"{trim(v(d['norton']['current']))} A", f"{trim(v(th['open_circuit_voltage']))} V"):
                self.assertIn(string, norton, tail)
            self.assertEqual(norton.count(f"{trim(v(th['resistance']))} Ω"), 4, tail)  # twice in the subtitle, once beside each resistor
            two = drawn("d2-superposition" + tail)
            for part in ("first_source_alone", "second_source_alone", "both_sources"):
                self.assertIn(f"{trim(v(sup[part]['voltage']))} V", two, tail)
                self.assertIn(f"{trim(v(sup[part]['power']))} W", two, tail)

    def test_every_frame_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows = d["against_load"]
        data = self.manifest("d2-load-line")
        self.assertTrue(6 <= len(data["steps"]) <= 9)
        self.assertEqual((data["parameter"]["kind"], data["parameter"]["id"]), ("range", "load"))
        self.assertEqual([step["number"] for step in data["steps"]], [v(row["load"]) for row in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], 4.8)
        self.assertIn(v(d["thevenin"]["resistance"]), [step["number"] for step in data["steps"]])
        expected = []
        for row in rows:
            readouts = [f"{trim(v(row['voltage']))} V", f"{trim(v(row['current']))} A", f"{trim(v(row['power']))} W"]
            expected.append({"readouts": {"en": readouts, "zh-CN": readouts},
                             "drawn": readouts + [f"{trim(v(row['load']))} Ω", f"{trim(v(d['thevenin']['largest_power']['power']))} W"]})
        self.frames_show("d2-load-line", [f"{trim(v(row['load']))} Ω" for row in rows], expected)
        for step, row in zip(data["steps"], rows):
            self.assertEqual([r["label"]["en"] for r in step["readouts"]], ["Load voltage", "Load current", "Load power"])
            self.assertEqual([r["label"]["zh-CN"] for r in step["readouts"]], ["负载电压", "负载电流", "负载功率"])
            for language in ("en", "zh-CN"):
                self.assertIn(f"{trim(v(row['power']))} W", step["alt"][language])
            # Only the step whose load equals the Thevenin resistance speaks of the most the source can give.
            at_the_peak = v(row["load"]) == v(d["thevenin"]["resistance"])
            self.assertEqual("the most this source can give" in step["alt"]["en"], at_the_peak)
            self.assertEqual("最大功率" in step["alt"]["zh-CN"], at_the_peak)
            # "Near" an end of the source's line is said of the two extreme steps only.
            extreme = row is rows[0] or row is rows[-1]
            self.assertEqual("near" in step["alt"]["en"], extreme)
            self.assertEqual("接近" in step["alt"]["zh-CN"], extreme)
        # No load line leaves the plot above the open-circuit voltage.
        top = 12.0 / (12.0 * 1.1)
        for step in data["steps"]:
            content = (ROOT / figures.OUT / f"{step['frame']}.svg").read_text(encoding="utf-8")
            line = re.search(r'<polyline points="([^"]+)" class="s2 thick"', content).group(1).split()
            height = float(line[0].split(",")[1]) - float(line[-1].split(",")[1])
            self.assertLessEqual(height / 170.0, top + 1e-3, step["frame"])

    def test_the_operating_point_of_a_frame_is_that_of_the_lab(self):
        # The dashed lines from the operating point to the axes stand where the lab puts the point.
        d = lab.analyse()
        data = self.manifest("d2-load-line")
        x_end, y_end = v(d["thevenin"]["short_circuit_current"]) * 1.06, v(d["thevenin"]["open_circuit_voltage"]) * 1.1
        seen = set()
        for step, row in zip(data["steps"], d["against_load"]):
            content = (ROOT / figures.OUT / f"{step['frame']}.svg").read_text(encoding="utf-8")
            dashes = re.findall(r'<line x1="([^"]+)" y1="([^"]+)" x2="([^"]+)" y2="([^"]+)" class="sec dash"', content)
            self.assertEqual(len(dashes), 2, step["frame"])
            x = float(dashes[0][0])
            y = float(dashes[1][1])
            self.assertAlmostEqual((x - 40.0) / 380.0, v(row["current"]) / x_end, places=3)
            base = float(dashes[0][1])  # the foot of the vertical dash is the zero line of the plot
            self.assertAlmostEqual((base - y) / 170.0, v(row["voltage"]) / y_end, places=3)
            seen.add((x, y))
        self.assertEqual(len(seen), len(data["steps"]))

    def test_the_chinese_texts_of_the_manifest_hold_no_english_word(self):
        data = self.manifest("d2-load-line")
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
            self.assertEqual(row["labs"], ["labs/foundations/circuit_methods.py"])
            self.assertEqual(row["estimated_time"], 55)
            self.assertEqual(row["prerequisites"], ["dc-circuit-fundamentals" + suffix])
            self.assertEqual(row["next"], ["rates-areas-and-first-order-equations" + suffix])
            self.assertEqual(row["academic_references"], ["mit-6-002-2007"])
            self.assertIn(SLUG + suffix, lessons["dc-circuit-fundamentals" + suffix]["next"])
        self.assertEqual(lessons[SLUG]["translation_status"], "original")
        course = json.loads((ROOT / "curriculum/map.json").read_text(encoding="utf-8"))
        self.assertNotIn(SLUG, [entry["slug"] for entry in course["entries"]])  # no longer a planned entry
        records = [row["slug"] for row in json.loads((ROOT / "curriculum/catalogue.json").read_text(encoding="utf-8"))]
        at = records.index("dc-circuit-fundamentals")
        self.assertEqual(records[at:at + 4], ["dc-circuit-fundamentals", "dc-circuit-fundamentals-zh", SLUG, SLUG + "-zh"])

    def test_written_lessons_are_linked(self):
        # The lesson on the steady-state equivalent circuit was planned when this one was written; it is a lesson now.
        course = json.loads((ROOT / "curriculum/map.json").read_text(encoding="utf-8"))
        self.assertNotIn("steady-state-equivalent-circuit-and-efficiency", {entry["slug"] for entry in course["entries"]})
        for language, tail, names in (("en", ".md", ("ideal conversion ratio and its loss elements", "No AIPE tool is needed for this lesson.", "ngspice")),
                                      ("zh-CN", ".zh-CN.md", ("理想变比和各个损耗元件", "本课不需要任何 AIPE 工具。", "ngspice"))):
            body = self.text(language=language)
            for name in names:
                self.assertIn(name, body)
            self.assertNotIn("planned lesson", body)
            self.assertNotIn("计划中", body)
            for target in ("dc-circuit-fundamentals" + tail, INVERTER + tail,
                           "../mathematics/rates-areas-and-first-order-equations" + tail,
                           "../../power-electronics/dc-dc-conversion/steady-state-equivalent-circuit-and-efficiency" + tail):
                self.assertIn(f"]({target})", body)
                self.assertTrue((ROOT / self.FOLDER / target).resolve().is_file(), target)
        # What this lesson says about ngspice is what the inverter lesson and requirements-labs.txt say.
        inverter = (ROOT / self.FOLDER / (INVERTER + ".md")).resolve().read_text(encoding="utf-8")
        self.assertIn("Where ngspice is installed, the lab also runs the same circuit there", inverter)
        self.assertIn("Optional: the labs run without it", (ROOT / "requirements-labs.txt").read_text(encoding="utf-8"))

    def test_maximum_power_is_not_presented_as_a_design_goal(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("not how a source should be built", en)
        self.assertIn("far below the load", en)
        self.assertIn("而不是电源应该怎样设计", zh)
        self.assertIn("both clockwise", en)
        self.assertIn("都取顺时针方向", zh)
        self.assertIn("holds its current whatever the voltage across it", en)
        self.assertIn("of the divider of Figure 1", en)
        self.assertNotIn("环流", zh)
        for name in ("d2-meshes.zh-CN.svg", "d2-meshes.zh-CN.narrow.svg"):
            self.assertNotIn("环流", (ROOT / figures.OUT / name).read_text(encoding="utf-8"), name)
            self.assertIn("网孔电流", (ROOT / figures.OUT / name).read_text(encoding="utf-8"), name)
        # The second series resistor of the superposition circuit is not called R2, which is the divider's lower resistor.
        self.assertIn("R4", (ROOT / figures.OUT / "d2-superposition.svg").read_text(encoding="utf-8").partition("</desc>")[0])
        self.assertIn("An equivalent holds at the terminals only", en)
        self.assertIn("等效电路只在端子上成立", zh)


if __name__ == "__main__":
    unittest.main()
