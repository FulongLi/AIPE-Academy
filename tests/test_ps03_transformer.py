"""The lesson "Transformers in the network: connections, vector groups and taps" (Power Systems, lesson 3): every number
taught is computed by its lab from the running design, the statements the lesson makes about those numbers hold, every
frame of the interactive figure shows what the lab computes for its tap position, and the lab keeps its contract."""
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f, v

import network_design as nd  # noqa: E402
import ps_network  # noqa: E402
import ps_transformer as lab  # noqa: E402
import ps03_transformer as figures  # noqa: E402

MINUS = "\u2212"


def pct(value: float, digits: int = 1) -> str:
    return f(100.0 * value, digits, "%")


class TransformerConnections(course.LessonChecks, unittest.TestCase):
    SLUG = "three-phase-transformer-connections"
    FOLDER = "curriculum/power-systems/machines-and-transformers"
    MODULE = "ps.transformers"
    FIGURES = figures
    INTERACTIVE = ("ps03-taps",)
    # The design: 11 kV and 400 V, taps of 2.5 %, the load of 40 kW and the converter's 10 kW; and the one variation the lesson makes: a load of 50 kW.
    GIVEN = ["11", "400", "2.5", "50", "40", "10"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()
        cls.heavy = lab.analyse(load_power=50e3)

    def tap(self, position: int, result: dict | None = None) -> dict:
        return next(row for row in (result or self.r)["taps"] if row["tap"] == position)

    def quoted(self) -> list[str]:
        c, p, one = self.r["connection"], self.r["per_unit"], self.r["single_phase"]
        return [
            f(v(c["lv_winding_voltage"]), 1, "V"), f(v(c["turns_ratio"]), 1), f(v(c["line_voltage_ratio"]), 1), f(v(c["phase_shift"]), 0) + "\u00b0",
            pct(v(p["loading"])), pct(v(p["cost"]["approximation"]), 2), pct(v(p["cable_a_cost"]["approximation"]), 2),
            f(v(one["load_current"]), 1, "A"), f(v(one["hv_line_currents"][0]), 2, "A"),
            f(v(self.tap(0, self.heavy)["voltage"]["3"]), 3, "pu"), f(v(self.tap(-1, self.heavy)["voltage"]["3"]), 3, "pu"),
            f"{v(p['r']):.2f} + j{v(p['x']):.4f} pu",
            f(v(p["delivered"]["power"]) / 1e3, 1, "kW"), f(v(p["delivered"]["reactive_power"]) / 1e3, 1, "kvar"), f(v(p["cable_losses"]) / 1e3, 1, "kW"),
            f(v(p["voltage"]["2"]), 3, "pu"), f(v(p["voltage"]["3"]), 3, "pu"),
            f(v(self.tap(-1)["voltage"]["2"]), 3, "pu"), f(v(self.tap(-1)["voltage"]["3"]), 3, "pu"),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.V_BASE_HV, nd.V_BASE_LV, nd.T1_TAP_STEP, nd.T1_VECTOR_GROUP, nd.VOLTAGE_BAND, len(nd.T1_TAPS)], [11e3, 400.0, 0.025, "Dyn11", 0.05, 5])
        self.assertEqual(lab.TAPS, nd.T1_TAPS)
        self.assertEqual(v(self.heavy["inputs"]["load_power"]), 50e3)
        source = (course.ROOT / "labs/power-systems/ps_transformer.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|nd\.|list|\[|\(\"|cmath)", source, flags=re.M), "a lab restates no parameter of the network")

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        c, p = self.r["connection"], self.r["per_unit"]
        self.assertEqual((c["vector_group"], f(v(c["phase_shift"]), 0), c["low_voltage_leads"], c["clock"]), ("Dyn11", "30", True, 11))
        self.assertEqual(f"{v(p['r']):.2f} + j{v(p['x']):.4f} pu", "0.01 + j0.0387 pu")
        self.assertEqual(pct(v(p["cost"]["approximation"])), "1.1 %")
        self.assertEqual(pct(v(p["cost"]["solved"])), "1.1 %")
        self.assertEqual(v(self.r["choice"]["step"]), 0.025)
        # The voltages of the five positions, as the shared solver gives them.
        self.assertEqual([f(v(row["voltage"]["2"]), 4) for row in self.r["taps"]], ["1.0422", "1.0149", "0.9890", "0.9643", "0.9407"])
        self.assertEqual([f(v(row["voltage"]["3"]), 4) for row in self.r["taps"]], ["1.0065", "0.9782", "0.9512", "0.9255", "0.9009"])

    # ---- the statements the lesson makes
    def test_statements_of_the_lesson(self):
        c, p, one = self.r["connection"], self.r["per_unit"], self.r["single_phase"]
        # A delta winding carries the line voltage, a star winding the phase voltage; the turns ratio is larger by sqrt(3).
        self.assertAlmostEqual(v(c["hv_winding_voltage"]), 11e3, places=6)
        self.assertAlmostEqual(v(c["lv_winding_voltage"]), 400.0 / math.sqrt(3.0), places=9)
        self.assertAlmostEqual(v(c["turns_ratio"]), math.sqrt(3.0) * 27.5, places=9)
        # V_AB = V_A - V_B = sqrt(3) V_A at 30 degrees, and V_a lies along it.
        va, vb = (complex(x["re"], x["im"]) for x in c["hv_phase_voltages"][:2])
        vab = complex(c["hv_line_voltages"][0]["re"], c["hv_line_voltages"][0]["im"])
        self.assertAlmostEqual(abs(vab - (va - vb)), 0.0, places=6)
        self.assertAlmostEqual(abs(vab / va), math.sqrt(3.0), places=12)
        self.assertAlmostEqual(c["hv_line_voltages"][0]["deg"] - c["hv_phase_voltages"][0]["deg"], 30.0, places=9)
        self.assertAlmostEqual(c["lv_phase_voltages"][0]["deg"], c["hv_line_voltages"][0]["deg"], places=9)
        # The cost: (r p + x q) / v by hand; most of it through reactive power in T1, almost all through active power in the cable.
        delivered = complex(v(p["delivered"]["p"]), v(p["delivered"]["q"]))
        self.assertAlmostEqual(v(p["cost"]["approximation"]), (0.01 * delivered.real + v(p["x"]) * delivered.imag) / v(p["voltage"]["2"]), places=12)
        self.assertGreater(v(p["cost"]["share_of_reactive_power"]), 0.6)
        self.assertLess(v(p["cable_a_cost"]["share_of_reactive_power"]), 0.15)
        self.assertAlmostEqual(v(p["cost"]["solved"]), 1.0 - v(p["voltage"]["2"]), places=12)
        self.assertAlmostEqual(v(p["cable_a_cost"]["solved"]), v(p["voltage"]["2"]) - v(p["voltage"]["3"]), places=12)
        self.assertAlmostEqual(v(p["loading"]), abs(delivered) / v(p["voltage"]["2"]), places=9)
        # The solved voltages are those of the shared solver.
        base = ps_network.solve()
        for bus in (2, 3, 4):
            self.assertAlmostEqual(v(p["voltage"][str(bus)]), abs(base["voltage"][bus]), places=12)
        # One phase: the load current of the design on phase a; ampere-turns balance; two lines carry it, the third nothing.
        self.assertAlmostEqual(v(one["load_current"]), abs(nd.load()) * nd.i_base(nd.V_BASE_LV), places=9)
        self.assertAlmostEqual(v(one["hv_line_currents"][0]), v(one["load_current"]) / v(c["turns_ratio"]), places=12)
        self.assertEqual([round(v(x), 9) for x in one["hv_line_currents"][1:]], [round(v(one["hv_line_currents"][0]), 9), 0.0])
        self.assertAlmostEqual(v(one["lv_sequence"]["zero"]), v(one["load_current"]) / 3.0, places=9)
        self.assertEqual(v(one["hv_sequence"]["zero"]), 0.0)
        self.assertEqual(v(one["neutral_current"]), v(one["load_current"]))
        dyn = self.r["zero_sequence"][0]
        self.assertEqual(dyn["connection"], "Dyn")
        self.assertTrue(dyn["from_star_side"].startswith("passes") and dyn["from_delta_side"].startswith("blocked"))
        # Taps: fewer turns raise the low voltage; one step moves bus 2 and bus 3 by about one step; the gap between them stays.
        rows = self.r["taps"]
        for before, after in zip(rows, rows[1:]):
            for bus in ("2", "3"):
                self.assertAlmostEqual(v(before["voltage"][bus]) - v(after["voltage"][bus]), 0.025, delta=0.004)
        gaps = [v(row["voltage"]["2"]) - v(row["voltage"]["3"]) for row in rows]
        self.assertLess(max(gaps) - min(gaps), 0.005)
        # "inside the band, with little to spare"; with 50 kW bus 3 is below the band and position -1 brings it back.
        self.assertTrue(0.95 < v(p["voltage"]["3"]) < 0.953)
        self.assertEqual(self.tap(0, self.heavy)["verdict"], "bus 3 below the band")
        self.assertTrue(self.tap(-1, self.heavy)["all_inside"])
        self.assertEqual(self.r["choice"]["positions_inside_the_band"], [-2, -1, 0])
        self.assertEqual(self.r["choice"]["smallest_deviation"], -1)
        # "must still fit when the load is light": at position -1 without load no bus leaves the band.
        light = ps_network.solve(ps_network.Case(tap=-1, load_power=0.0))
        self.assertTrue(all(abs(abs(x) - 1.0) <= 0.05 for x in light["voltage"].values()))
        self.assertTrue(all(self.r["checks"].values()))

    def test_try_it_and_answers(self):
        # Prediction: with 50 kW the positions -2 and -1 keep every bus inside the band.
        self.assertEqual(self.heavy["choice"]["positions_inside_the_band"], [-2, -1])
        # Answers 1, 3 and 5.
        answers = [f(20e3 / (400.0 / math.sqrt(3.0)), 1), pct(0.01 * 0.8 + v(self.r["per_unit"]["x"]) * 0.6),
                   f(v(self.tap(1)["voltage"]["2"]), 3, "pu"), f(v(self.tap(1)["voltage"]["3"]), 3, "pu")]
        self.assertEqual(answers, ["86.6", "3.1 %", "0.964 pu", "0.925 pu"])
        self.assertEqual(self.tap(1)["verdict"], "bus 3 below the band")
        self.assertTrue(self.tap(1)["inside"]["2"])
        for language in ("en", "zh-CN"):
            for string in answers:
                self.assertIn(string, self.text(language=language))

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        values = [MINUS + "2", MINUS + "1", "0", "+1", "+2"]
        wanted, verdicts = [], set()
        for row in self.r["taps"]:
            v2, v3 = f(v(row["voltage"]["2"]), 3, "pu"), f(v(row["voltage"]["3"]), 3, "pu")
            turns = pct(v(row["ratio"]))
            wanted.append({"readouts": {"en": [v2, v3, row["verdict"]], "zh-CN": [v2, v3, figures.verdict_zh(row)]}, "drawn": [v2, v3, turns]})
            verdicts.add(row["verdict"])
            # The verdict names every bus below the band, bus 4 included, and fits a read-out.
            solved_now = ps_network.solve(ps_network.Case(tap=row["tap"]))
            below = [bus for bus in (1, 2, 3, 4) if abs(solved_now["voltage"][bus]) < 1.0 - nd.VOLTAGE_BAND]
            self.assertEqual(row["below"], below)
            self.assertEqual(row["verdict"], lab.verdict_of(below, any(abs(x) > 1.0 + nd.VOLTAGE_BAND for x in solved_now["voltage"].values())))
            for bus in below:
                self.assertIn(str(bus), row["verdict"])
                self.assertIn(str(bus), figures.verdict_zh(row))
            self.assertLessEqual(len(row["verdict"]), 24)
            # What a row says is what the shared solver gives for that position.
            solved = ps_network.solve(ps_network.Case(tap=row["tap"]))
            self.assertAlmostEqual(v(row["voltage"]["3"]), abs(solved["voltage"][3]), places=12)
            self.assertAlmostEqual(v(row["ratio"]), 1.0 + 0.025 * row["tap"], places=12)
        self.frames_show("ps03-taps", values, wanted)
        data = self.manifest("ps03-taps")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "0")
        self.assertEqual([step["number"] for step in data["steps"]], list(nd.T1_TAPS))
        self.assertEqual(len(verdicts), 3)  # the five positions pass through three verdicts
        self.assertEqual(self.tap(2)["verdict"], "bus 2, 3, 4 below band")
        self.assertEqual([lab.verdict_of([3, 4], False), lab.verdict_of([], True)], ["bus 3 and 4 below band", "a bus above the band"])
        for step in data["steps"]:
            for language in ("en", "zh-CN"):
                for readout in step["readouts"]:
                    self.assertIn(readout["value"][language], step["alt"][language])

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"])
        for name in ("ps03-windings.svg", "ps03-windings.zh-CN.narrow.svg"):
            for string in ("11 kV", "230.9 V", "47.6"):
                self.assertIn(string, strip(name), name)
        for name in ("ps03-phase-shift.svg", "ps03-phase-shift.zh-CN.narrow.svg"):
            self.assertIn("30\u00b0", strip(name), name)
        for name in ("ps03-cost.svg", "ps03-cost.zh-CN.narrow.svg"):
            joined = " ".join(re.sub(r"<[^>]+>", " ", outputs[f"{figures.OUT}/{name}"]).split())  # a note may break inside a value
            for string in ("1.10 %", "3.77 %", "31.8 kW", "19.8 kvar", "1.8 kW", "10 kW", "0.01 + j0.0387 pu", "0.08 + j0.02 pu"):
                self.assertIn(string, joined, name)
        self.assertEqual(f"{nd.cable_impedance(nd.CABLE_A_LENGTH).real:.2f} + j{nd.cable_impedance(nd.CABLE_A_LENGTH).imag:.2f} pu", "0.08 + j0.02 pu")
        for name in ("ps03-one-phase.svg", "ps03-one-phase.zh-CN.narrow.svg"):
            for string in ("64.2 A", "1.35 A", "21.4 A"):
                self.assertIn(string, strip(name), name)
        # Every figure says that its data are assumed or that it is a calculation, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(" ".join(strip(f"{name}.svg").split()), r"(?i)assumed|not a measurement|not measured|ideal windings", name)
            self.assertRegex("".join(strip(f"{name}.zh-CN.svg").split()), r"假设|不是测量值|理想绕组", name)

    def test_the_lesson_says_what_is_assumed_and_links_what_it_builds_on(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("All data of T1 are assumed", en)
        self.assertIn("T1 的全部数据都是假设值", zh)
        self.assertIn("an assumed planning value and no standard's number", en)
        self.assertIn("假设的规划值，不是任何标准中的数", zh)
        for text, tail in ((en, ".md"), (zh, ".zh-CN.md")):
            for target in ("../../power-electronics/isolated-and-resonant/transformer-design-for-converters", "../ac-power-networks/lines-and-cables",
                           "../ac-power-networks/per-unit-network-and-single-line-diagram", "synchronous-generator-in-the-network"):
                self.assertIn(f"]({target}{tail})", text)
            # No standard is named: the clock notation is explained in words.
            self.assertIsNone(re.search(r"IEC|IEEE|ANSI|GB/T|\bEN \d", text))
        self.assertTrue((course.ROOT / "curriculum/power-electronics/isolated-and-resonant/transformer-design-for-converters.zh-CN.md").is_file())


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, "labs/power-systems/ps_transformer.py", ["--tap", "3"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "numerical-simulation")
        for bad in (["--load-power", "-1"], ["--load-power", "nan"], ["--load-power", "400e3"]):
            failed = course.run_cli("labs/power-systems/ps_transformer.py", *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)


if __name__ == "__main__":
    unittest.main()
