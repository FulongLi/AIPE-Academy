"""The lesson "Three-phase faults and the short-circuit level" (Power Systems, lesson 7): every number taught is
computed by its lab from the running design, the statements the lesson makes about those numbers hold, every frame of
the interactive figure shows what the lab computes for its step, and the lab keeps its contract."""
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f, v

import network_design as nd  # noqa: E402
import ps_faults as lab  # noqa: E402
import ps07_faults as figures  # noqa: E402

SCRIPT = "labs/power-systems/ps_faults.py"


def z(row: dict, digits: int = 4) -> str:
    return f"{v(row['r']):.2f} + j{v(row['x']):.{digits}f} pu"


def ka(quantity: dict) -> str:
    return f(v(quantity) / 1e3, 2, "kA")


def mva(quantity: dict) -> str:
    return f(v(quantity) / 1e6, 3, "MVA")


def ms(quantity: dict) -> str:
    return f(1e3 * v(quantity), 1, "ms")


class SymmetricalFaults(course.LessonChecks, unittest.TestCase):
    SLUG = "symmetrical-fault-currents"
    FOLDER = "curriculum/power-systems/network-analysis"
    MODULE = "ps.faults"
    FIGURES = figures
    INTERACTIVE = ("ps07-place",)
    # The design: 100 kVA and 400 V; the generator set of 60 kVA with 0.15 pu on its rating, 0.25 pu on the common base;
    # the converter's assumed limit of 1.2 times its rated current, on a rating of 11.11 kVA; 50 Hz. The angle of 90 degrees
    # is that of the largest offset.
    GIVEN = ["100", "400", "60", "0.15", "0.25", "1.2", "11.11", "50", "90"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()
        cls.on = lab.analyse(generator=True)

    def quoted(self) -> list[str]:
        r = self.r
        b, a = r["buses"], r["at_bus_2"]
        return [
            f(v(r["base"]["current"]), 2, "A"), f(v(a["converter"]["rated_current"]), 2, "A"),
            z(b["2"]), f(v(b["2"]["magnitude"]), 5, "pu"), ka(b["2"]["current"]), mva(b["2"]["short_circuit_power"]),
            z(b["3"]), ka(b["3"]["current"]), mva(b["3"]["short_circuit_power"]),
            z(b["4"]), ka(b["4"]["current"]), mva(b["4"]["short_circuit_power"]),
            f(v(a["generator"]["current"]), 0, "A"), f(v(a["converter"]["current"]), 0, "A"),
            f(v(a["grid_and_generator"]["current"]) - v(a["grid"]["current"]), 0, "A"),
            ms(b["2"]["time_constant"]), ka(b["2"]["first_peak"]), ms(b["3"]["time_constant"]),
            f(v(b["2"]["peak_factor"]), 3), f(v(r["along_cable_a"][-1]["voltage_bus_2"]), 3, "pu"),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.S_BASE, nd.V_BASE_LV, nd.G_RATING, nd.G_XD_SUBTRANSIENT, nd.generator_reactance(nd.G_XD_SUBTRANSIENT), nd.CONVERTER_CURRENT_LIMIT, nd.FREQUENCY],
                         [100e3, 400.0, 60e3, 0.15, 0.25, 1.2, 50.0])
        self.assertEqual(f(nd.converter_rating() / 1e3, 2), "11.11")
        self.assertEqual(lab.PLACES, tuple(50.0 * k for k in range(9)))
        self.assertEqual(lab.PLACES[-1], nd.CABLE_A_LENGTH)
        source = (course.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|tuple\(50\.0|list|\[)", source, flags=re.M), "a lab restates no parameter of the network")
        for text in (self.text(), self.text(language="zh-CN")):
            self.assertRegex(text, r"assumed 1\.2 times|假设为额定电流 16\.04 A 的 1\.2 倍")

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        b, a = self.r["buses"], self.r["at_bus_2"]
        self.assertEqual([ka(b[k]["current"]) for k in "234"], ["3.22 kA", "1.31 kA", "1.97 kA"])
        self.assertEqual([mva(b[k]["short_circuit_power"]) for k in "234"], ["2.229 MVA", "0.907 MVA", "1.362 MVA"])
        self.assertEqual((f(v(a["generator"]["current"]), 0, "A"), f(v(a["converter"]["current"]), 0, "A")), ("577 A", "19 A"))
        self.assertEqual(f(v(self.r["along_cable_a"][-1]["voltage_bus_2"]), 2, "pu"), "0.75 pu")
        for bus in (2, 3, 4):
            row = b[str(bus)]
            self.assertAlmostEqual(complex(v(row["r"]), v(row["x"])), nd.thevenin(bus), places=12)
            self.assertAlmostEqual(v(row["current"]), nd.fault_current(bus), places=6)
            self.assertAlmostEqual(v(row["short_circuit_power"]), nd.fault_level(bus), places=3)
        self.assertTrue(all(self.r["checks"].values()))
        self.assertIn("equal_design", self.r["checks"])

    # ---- the statements the lesson makes
    def test_statements_of_the_lesson(self):
        r = self.r
        b, a = r["buses"], r["at_bus_2"]
        amp = 100e3 / (math.sqrt(3.0) * 400.0)
        for row in b.values():
            # i_sc = 1 / |z|, I_sc = i_sc I_b, and S_sc = sqrt(3) V I_sc = S_b / |z|.
            self.assertAlmostEqual(v(row["current"]), amp / abs(complex(v(row["r"]), v(row["x"]))), places=6)
            self.assertAlmostEqual(v(row["short_circuit_power"]), math.sqrt(3.0) * 400.0 * v(row["current"]), places=3)
            self.assertAlmostEqual(v(row["short_circuit_power"]), 100e3 / v(row["magnitude"]), places=3)
            # tau = x / (omega r).
            self.assertAlmostEqual(v(row["time_constant"]), v(row["x"]) / (2.0 * math.pi * 50.0 * v(row["r"])), places=12)
        # The reader's own division, with the numbers as the lesson prints them, gives the lesson's currents.
        self.assertEqual(f(144.34 / 0.04486 / 1e3, 2, "kA"), ka(b["2"]["current"]))
        self.assertEqual(f(100.0 / 0.04486 / 1e3, 3, "MVA"), mva(b["2"]["short_circuit_power"]))
        self.assertEqual(f(144.34 / abs(complex(0.09, 0.0637)) / 1e3, 2, "kA"), ka(b["3"]["current"]))
        self.assertEqual(f(144.34 / abs(complex(0.05, 0.0537)) / 1e3, 2, "kA"), ka(b["4"]["current"]))
        self.assertEqual(f(1e3 * 0.0437 / (2.0 * math.pi * 50.0 * 0.01), 1, "ms"), ms(b["2"]["time_constant"]))
        self.assertEqual(f(1e3 * 0.0637 / (2.0 * math.pi * 50.0 * 0.09), 1, "ms"), ms(b["3"]["time_constant"]))
        self.assertEqual(f(1.494 * math.sqrt(2.0) * 3.22, 2, "kA"), ka(b["2"]["first_peak"]))
        # The generator set: 1 pu behind 0.25 pu; "several times its rated current".
        self.assertAlmostEqual(v(a["generator"]["current"]), amp / 0.25, places=9)
        self.assertGreater(v(a["generator"]["times_rated_current"]), 6.0)
        # Its three levels fall, and the last is below its rated current.
        levels = [v(a["generator"]["levels"][name]["current"]) for name in ("subtransient", "transient", "synchronous")]
        self.assertEqual(levels, sorted(levels, reverse=True))
        self.assertLess(levels[-1], v(a["generator"]["rated_current"]))
        # The converter: 1.2 times its rated current, 11.11 kVA at 400 V; "little more than its rated current".
        self.assertAlmostEqual(v(a["converter"]["current"]), 1.2 * 11.111111e3 / (math.sqrt(3.0) * 400.0), places=3)
        self.assertIn("assumed", a["converter"]["limit_is"])
        # "Behind the transformer the path is reactive and the offset lasts; at the end of the cable it is resistive
        # and the offset is gone within half a cycle" (less than a hundredth is left after 10 ms).
        self.assertGreater(v(b["2"]["x_over_r"]), 4.0)
        self.assertLess(v(b["3"]["x_over_r"]), 1.0)
        self.assertGreater(v(b["2"]["time_constant"]), 6.0 * v(b["3"]["time_constant"]))
        self.assertGreater(math.exp(-0.02 / v(b["2"]["time_constant"])), 0.2)
        self.assertLess(math.exp(-0.01 / v(b["3"]["time_constant"])), 0.02)
        # The waveform: it starts at zero, the offset starts at the peak of the symmetrical current (theta = -90 degrees),
        # and no offset arises for theta = 0.
        wave = r["waveform"]["2"]
        self.assertAlmostEqual(wave["total"][0], 0.0, places=12)
        self.assertAlmostEqual(wave["offset"][0], 1.0, places=12)
        self.assertEqual(max(wave["total"]), max(abs(x) for x in wave["total"]))
        self.assertAlmostEqual(max(wave["total"]), v(b["2"]["peak_factor"]), delta=2e-3)
        self.assertEqual(lab.offset_current(nd.thevenin(2), 0.0, 0.004)[1], 0.0)
        # The first peak comes a little after half a cycle and is close to 1 + exp(-half a cycle / tau).
        self.assertAlmostEqual(v(b["2"]["peak_factor"]), 1.0 + math.exp(-0.01 / v(b["2"]["time_constant"])), delta=0.01)
        self.assertLess(v(b["3"]["peak_factor"]), 1.02)
        # A fault at bus 2 takes its voltage to zero; a fault at bus 3 leaves about three quarters.
        rows = r["along_cable_a"]
        self.assertEqual(v(rows[0]["voltage_bus_2"]), 0.0)
        self.assertAlmostEqual(v(rows[-1]["voltage_bus_2"]), abs(complex(0.08, 0.02)) / abs(complex(0.09, 0.0637)), places=3)
        # "The smallest current, that of a fault at the far end."
        currents = [v(row["current"]) for row in rows]
        self.assertEqual(currents, sorted(currents, reverse=True))

    def test_try_it_and_answers(self):
        r, on = self.r, self.on
        b, a = r["buses"], r["at_bus_2"]
        # Prediction: the generator set adds 577 A at bus 2 by itself, and far less to a fault at bus 3.
        added = {k: v(on["buses"][k]["current"]) - v(b[k]["current"]) for k in "23"}
        self.assertLess(added["3"], 0.2 * v(a["generator"]["current"]))
        self.assertGreater(added["3"], 0.0)
        self.assertAlmostEqual(v(on["buses"]["2"]["current"]), v(a["grid_and_generator"]["current"]), places=6)
        # The third command: 200 m along cable A is the impedance of bus 4.
        there = lab.analyse(200.0, sweep=False)["at_place"]
        self.assertAlmostEqual(v(there["current"]), v(b["4"]["current"]), places=6)
        self.assertNotIn("along_cable_a", lab.analyse(200.0, sweep=False))
        # Answers.
        levels = a["generator"]["levels"]
        answers = [f(5e6 / (math.sqrt(3.0) * 400.0) / 1e3, 2, "kA"), f(100e3 / 5e6, 2, "pu"),
                   f(100.0 * v(a["generator"]["current"]) / v(b["2"]["current"]), 1, "%"), f(100.0 * v(a["converter"]["current"]) / v(b["2"]["current"]), 1, "%"),
                   f(v(levels["subtransient"]["current"]), 0, "A"), f(v(levels["transient"]["current"]), 0, "A"), f(v(levels["synchronous"]["current"]), 0, "A"),
                   f(v(a["generator"]["rated_current"]), 1, "A"), ms(b["4"]["time_constant"]), ms(b["2"]["time_constant"]),
                   z(there), f(v(there["magnitude"]), 5, "pu"), ka(there["current"]), f(v(there["cable_magnitude"]), 5, "pu"), f(v(there["voltage_bus_2"]), 3, "pu")]
        self.assertEqual(answers, ["7.22 kA", "0.02 pu", "17.9 %", "0.6 %", "577 A", "346 A", "48 A", "86.6 A", "3.4 ms", "13.9 ms",
                                   "0.05 + j0.0537 pu", "0.07340 pu", "1.97 kA", "0.04123 pu", "0.562 pu"])
        for language in ("en", "zh-CN"):
            for string in answers + ["577/3218", "19/3218", "144.34/0.4167", "144.34/3.0"]:
                self.assertIn(string, self.text(language=language))
        # The answers as a reader computes them from the printed numbers.
        self.assertEqual((f(100.0 * 577 / 3218, 1), f(100.0 * 19 / 3218, 1), f(144.34 / 0.4167, 0), f(144.34 / 3.0, 0)), ("17.9", "0.6", "346", "48"))
        self.assertEqual(f(v(b["2"]["current"]), 0), "3218")
        # The set contributes 577 A, but the phasor sum with the grid's current rises by less: 565 A, 17.6 %, to 3.78 kA.
        total = v(a["grid_and_generator"]["current"])
        self.assertEqual((ka(a["grid_and_generator"]["current"]), f(total - v(a["grid"]["current"]), 0, "A"), f(100.0 * (total - v(a["grid"]["current"])) / v(a["grid"]["current"]), 1, "%")),
                         ("3.78 kA", "565 A", "17.6 %"))
        self.assertLess(total - v(a["grid"]["current"]), v(a["generator"]["current"]))
        for language in ("en", "zh-CN"):
            for string in ("3.78 kA", "565 A", "17.6 %"):
                self.assertIn(string, self.text(language=language))
            self.assertNotRegex(self.text(language=language), r"577 A more|增加 577 A|up to 6\.80|最高可达|有效值[，、]对称分量|对称电流")
        # The first peak the lesson names is that of the instant of the largest offset; the largest over all instants is a little higher.
        self.assertGreater(v(b["2"]["peak_factor_any_instant"]), v(b["2"]["peak_factor"]))
        self.assertEqual(f(1e3 * 0.0537 / (2.0 * math.pi * 50.0 * 0.05), 1), "3.4")
        self.assertEqual(f(0.04123 / 0.07340, 3), "0.562")
        # "A rating nine times smaller than the base"; "four times as much resistance as reactance".
        self.assertAlmostEqual(nd.S_BASE / nd.converter_rating(), 9.0, places=9)
        self.assertAlmostEqual(nd.cable_impedance(nd.CABLE_B_LENGTH).real / nd.cable_impedance(nd.CABLE_B_LENGTH).imag, 4.0, places=9)

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["along_cable_a"]
        values = [f"{distance:.0f} m" for distance in lab.PLACES]
        wanted = []
        for row, value in zip(rows, values):
            readouts = [ka(row["current"]), f(v(row["voltage_bus_2"]), 3, "pu"), f(v(row["magnitude"]), 4, "pu")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": readouts + [value]})
            # What a row says: the series sum up to the fault, and the divider at bus 2.
            cable = nd.cable_impedance(v(row["distance"])) if v(row["distance"]) else 0j
            total = nd.thevenin(2) + cable
            self.assertAlmostEqual(v(row["magnitude"]), abs(total), places=12)
            self.assertAlmostEqual(v(row["current"]), nd.i_base(nd.V_BASE_LV) / abs(total), places=6)
            self.assertAlmostEqual(v(row["voltage_bus_2"]), abs(cable) / abs(total), places=12)
        self.frames_show("ps07-place", values, wanted)
        data = self.manifest("ps07-place")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(len(data["steps"]), 9)
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "400 m")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.PLACES))
        # Neighbouring frames differ visibly: the current by more than 100 A and the voltage by more than 0.03 pu a step.
        currents = [v(row["current"]) for row in rows]
        voltages = [v(row["voltage_bus_2"]) for row in rows]
        self.assertTrue(all(a - b > 100.0 for a, b in zip(currents, currents[1:])))
        self.assertTrue(all(b - a > 0.03 for a, b in zip(voltages, voltages[1:])))
        for step in data["steps"]:
            for readout in step["readouts"]:
                self.assertLessEqual(len(readout["value"]["en"]), 24)

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"]).replace("&#8203;", "")
        for name in ("ps07-equivalent.svg", "ps07-equivalent.zh-CN.narrow.svg"):
            for string in ("j0.005", "0.01 + j0.0387", "0.08 + j0.02", "0.09 + j0.0637", "1.31 kA", "0.1103 pu", "9.07 pu"):
                self.assertIn(string, strip(name), name)
        for name in ("ps07-buses.svg", "ps07-buses.zh-CN.narrow.svg"):
            for string in ("0.0449 pu", "3.22 kA", "2.229 MVA", "0.0734 pu", "1.97 kA", "1.362 MVA", "0.1103 pu", "1.31 kA", "0.907 MVA",
                           "0.01 + j0.0437", "0.05 + j0.0537", "0.09 + j0.0637"):
                self.assertIn(string, strip(name), name)
        for name in ("ps07-sources.svg", "ps07-sources.zh-CN.narrow.svg"):
            for string in ("3.22 kA", "577 A", "19 A", "j0.25", "0.01 + j0.0437", "1.2 × 16.04 A", "346 A", "48 A"):
                self.assertIn(string, strip(name), name)
        for name in ("ps07-offset.svg", "ps07-offset.zh-CN.narrow.svg"):
            for string in ("13.9 ms", "2.3 ms", "1.494", "6.80 kA", "1.012", "1.87 kA", "4.55 kA", "1.85 kA"):
                self.assertIn(string, strip(name), name)
        for name in ("ps07-place.svg", "ps07-place.zh-CN.narrow.svg"):
            for string in ("1.31 kA", "0.748 pu", "0.1103 pu"):
                self.assertIn(string, strip(name), name)
        # Every figure says that its data are assumed or that it is a calculation, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)

    def test_the_lesson_links_what_it_builds_on(self):
        en, zh = self.text(), self.text(language="zh-CN")
        for target in ("../ac-power-networks/per-unit-network-and-single-line-diagram", "../machines-and-transformers/synchronous-generator-in-the-network",
                       "../../foundations/circuits/capacitors-inductors-and-rc-rl-transients", "overcurrent-protection-and-coordination",
                       "newton-raphson-power-flow", "symmetrical-components"):
            self.assertIn(f"]({target}.md)", en)
            self.assertIn(f"]({target}.zh-CN.md)", zh)
        # The generator's decay is told in words, and no curve of it is drawn.
        self.assertIn("so no curve is given", en)
        self.assertIn("所以不画曲线", zh)


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, SCRIPT, ["--place", "500"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "analytical-example")
        self.assertEqual(len(result["along_cable_a"]), len(lab.PLACES))
        for bad in (["--place", "-1"], ["--place", "nan"], ["--grid-fault-level", "0"], ["--grid-fault-level", "5e4"]):
            failed = course.run_cli(SCRIPT, *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)

    def test_the_variations_hold_together(self):
        # A weaker grid gives less current at every bus; the generator set gives more.
        base, weak, on = lab.analyse(sweep=False), lab.analyse(grid_fault_level=5e6, sweep=False), lab.analyse(generator=True, sweep=False)
        for bus in "234":
            self.assertLess(v(weak["buses"][bus]["current"]), v(base["buses"][bus]["current"]))
            self.assertGreater(v(on["buses"][bus]["current"]), v(base["buses"][bus]["current"]))
        self.assertNotIn("equal_design", weak["checks"])


if __name__ == "__main__":
    unittest.main()
