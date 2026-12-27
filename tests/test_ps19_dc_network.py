"""The lesson "DC networks: from the DC link to HVDC" (Power Systems, lesson 19): every number taught is computed by
its lab from the DC variant of the running design, the statements the lesson makes about those numbers hold, every
frame of the interactive figure shows what the lab computes for its step, and the lab keeps its contract."""
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f, v

import network_design as nd  # noqa: E402
import ps_dc_network as lab  # noqa: E402
import ps19_dc_network as figures  # noqa: E402

OMEGA = "\u03a9"
SCRIPT = "labs/power-systems/ps_dc_network.py"


def pct(value: float, digits: int = 2) -> str:
    return f(100.0 * value, digits, "%")


class DcNetwork(course.LessonChecks, unittest.TestCase):
    SLUG = "hvdc-and-dc-distribution"
    FOLDER = "curriculum/power-systems/modern-grids"
    MODULE = "ps.dc-grids"
    FIGURES = figures
    INTERACTIVE = ("ps19-sharing",)
    # The design: 10 kW over the 200 m of cable B, 400 V AC, 800 V DC; the second source behind 400 m; the droop is
    # varied from 1 % to 10 %.
    GIVEN = ["10", "200", "400", "800"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def quoted(self) -> list[str]:
        r = self.r
        ac, dc, peak, sh = r["ac"], r["dc"], r["dc_at_equal_peak"], r["sharing"]
        rows = r["against_droop"]
        return [
            f(v(ac["current"]), 2, "A"), f(v(ac["loss"]), 0, "W"), f(v(dc["current"]), 1, "A"), f(v(dc["loss"]), 0, "W"),
            f(v(dc["loop_resistance"]), 3, OMEGA), f(v(sh["droop_resistance"]), 1, OMEGA), f(v(sh["cable_resistance"][1]), 3, OMEGA),
            f(v(sh["bus_voltage"]), 1, "V"), f(v(sh["current"][0]), 2, "A"), f(v(sh["current"][1]), 2, "A"), pct(v(sh["sharing_error"])),
            f(v(ac["conductor_resistance"]), 3, OMEGA), pct(v(ac["drop_relative"])), pct(v(dc["drop_relative"])), f(v(peak["voltage"]), 0, "V"),
            pct(v(r["without_droop"]["sharing_error"]), 1), pct(v(rows[0]["sharing_error"])), pct(v(rows[-1]["sharing_error"])),
            f(v(rows[0]["bus_voltage"]), 1, "V"), f(v(rows[-1]["bus_voltage"]), 1, "V"),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.DC_SOURCE_POWER, nd.CABLE_B_LENGTH, nd.V_BASE_LV, nd.DC_VOLTAGE, nd.DC_DROOP, nd.DC_SOURCE_LENGTHS, nd.DC_CONDUCTORS],
                         [10e3, 200.0, 400.0, 800.0, 0.05, (200.0, 400.0), 2])
        self.assertEqual(nd.dc_source_current(), 12.5)
        self.assertEqual((lab.DROOPS[0], lab.DROOPS[-1], len(lab.DROOPS)), (0.01, 0.10, 8))
        self.assertIn(nd.DC_DROOP, lab.DROOPS)
        source = (course.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|\(0\.01|list|\[)", source, flags=re.M), "a lab restates no parameter of the network")
        inputs = self.r["inputs"]
        self.assertEqual([v(inputs["power"]), v(inputs["length"]), v(inputs["droop"])], [nd.DC_SOURCE_POWER, nd.CABLE_B_LENGTH, nd.DC_DROOP])

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        r = self.r
        self.assertEqual((f(v(r["ac"]["loss"]), 0, "W"), f(v(r["dc"]["loss"]), 0, "W")), ("40 W", "20 W"))
        self.assertEqual((v(r["ac"]["voltage"]), v(r["dc"]["voltage"]), v(r["sharing"]["droop"])), (400.0, 800.0, 0.05))
        self.assertAlmostEqual(v(r["ac"]["loss"]), 40.0, places=9)
        self.assertAlmostEqual(v(r["dc"]["loss"]), 20.0, places=9)
        # The 40 W of the lesson on lines and cables: r p^2 of cable B in per unit.
        self.assertAlmostEqual(v(r["ac"]["loss"]), nd.cable_impedance(nd.CABLE_B_LENGTH).real * 0.1 ** 2 * nd.S_BASE, places=9)

    # ---- the statements the lesson makes
    def test_statements_of_the_lesson(self):
        r = self.r
        ac, dc, peak, sh = r["ac"], r["dc"], r["dc_at_equal_peak"], r["sharing"]
        # The two formulas of the losses, by hand.
        self.assertAlmostEqual(v(ac["current"]), 10e3 / (math.sqrt(3.0) * 400.0), places=12)
        self.assertAlmostEqual(v(ac["loss"]), 10e3 ** 2 * 0.064 / 400.0 ** 2, places=9)
        self.assertAlmostEqual(v(dc["loss"]), 2.0 * 10e3 ** 2 * 0.064 / 800.0 ** 2, places=9)
        self.assertEqual((ac["conductors"], dc["conductors"]), (3, 2))
        # At the peak of the AC voltage between two lines DC loses as much as AC, and drops as much in proportion.
        self.assertAlmostEqual(v(peak["voltage"]), math.sqrt(2.0) * 400.0, places=9)
        self.assertAlmostEqual(v(peak["loss"]), v(ac["loss"]), places=9)
        self.assertAlmostEqual(v(peak["drop_relative"]), v(ac["drop_relative"]), places=12)
        self.assertAlmostEqual(v(dc["drop_relative"]), 12.5 * 0.128 / 800.0, places=12)
        # At unity power factor the reactance hardly shows in the AC drop: the exact drop is the resistive one to 0.1 %.
        self.assertAlmostEqual(v(ac["drop_exact"]) / v(ac["drop"]), 1.0, delta=1e-3)
        self.assertGreater(v(ac["charging"]), 0.0)
        # Droop: 5 % of 800 V at 12.5 A; each current is (V0 - Vb) / (Rd + Rk); the bus voltage is the upper root.
        rd = 0.05 * 800.0 / 12.5
        self.assertAlmostEqual(v(sh["droop_resistance"]), rd, places=12)
        bus = v(sh["bus_voltage"])
        conductance = 1.0 / (rd + 0.128) + 1.0 / (rd + 0.256)
        self.assertAlmostEqual(bus * (800.0 - bus) * conductance, 10e3, places=6)
        self.assertGreater(bus, 400.0)
        for current, cable, terminal in zip(sh["current"], (0.128, 0.256), sh["terminal_voltage"]):
            self.assertAlmostEqual(v(current), (800.0 - bus) / (rd + cable), places=10)
            self.assertAlmostEqual(v(terminal), 800.0 - rd * v(current), places=10)
            self.assertAlmostEqual(v(terminal) - cable * v(current), bus, places=9)
        # "The source behind the longer cable sits higher on the droop line, at a smaller current."
        self.assertGreater(v(sh["terminal_voltage"][1]), v(sh["terminal_voltage"][0]))
        self.assertLess(v(sh["current"][1]), v(sh["current"][0]))
        self.assertGreater(v(sh["cable_drop"][1]), v(sh["cable_drop"][0]))
        # The sharing error and its closed form; without droop the cables alone decide.
        self.assertAlmostEqual(v(sh["sharing_error"]), 0.128 / (2.0 * rd + 0.128 + 0.256), places=12)
        self.assertAlmostEqual(v(r["without_droop"]["sharing_error"]), (0.256 - 0.128) / (0.256 + 0.128), places=12)
        # "Better sharing is bought with voltage": along the steps the error falls and the bus voltage falls.
        rows = r["against_droop"]
        errors, voltages = [v(row["sharing_error"]) for row in rows], [v(row["bus_voltage"]) for row in rows]
        self.assertEqual(errors, sorted(errors, reverse=True))
        self.assertEqual(voltages, sorted(voltages, reverse=True))
        # No source is asked for more than its rating.
        self.assertTrue(all(v(item) < 1.0 for row in rows for item in row["loading"]))
        self.assertTrue(all(r["checks"].values()))

    def test_try_it_and_answers(self):
        # Prediction: equal cables share exactly, and with less resistance in the way the bus stands a little higher.
        equal = lab.analyse(source_lengths=(200.0, 200.0), sweep=False)["sharing"]
        self.assertAlmostEqual(v(equal["sharing_error"]), 0.0, places=12)
        self.assertGreater(v(equal["bus_voltage"]), v(self.r["sharing"]["bus_voltage"]))
        # Answers 1, 2 and 4.
        double = lab.analyse(power=20e3, sweep=False)
        two = lab.analyse(droop=0.02, sweep=False)["sharing"]
        answers = [f(v(double["ac"]["loss"]), 0, "W"), f(v(double["dc"]["loss"]), 0, "W"), f(v(self.r["dc_at_equal_peak"]["voltage"]), 0, "V"),
                   f(v(two["droop_resistance"]), 2, OMEGA), pct(v(two["sharing_error"])), f(v(two["bus_voltage"]), 1, "V")]
        self.assertEqual(answers, ["160 W", "80 W", "566 V", "1.28 " + OMEGA, "4.35 %", "790.7 V"])
        self.assertAlmostEqual(v(two["sharing_error"]), 0.128 / (2 * 1.28 + 0.128 + 0.256), places=12)
        for language in ("en", "zh-CN"):
            for string in answers:
                self.assertIn(string, self.text(language=language))

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["against_droop"]
        values = [f"{100.0 * droop:.0f} %" for droop in lab.DROOPS]
        wanted = []
        for row, value, droop in zip(rows, values, lab.DROOPS):
            readouts = [pct(v(row["sharing_error"])), f(v(row["bus_voltage"]), 1, "V"),
                        f"{v(row['current'][0]):.2f} A / {v(row['current'][1]):.2f} A"]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": readouts + [value]})
            # What a row says is the solution of the bus for that droop.
            rd = droop * 800.0 / 12.5
            self.assertAlmostEqual(v(row["sharing_error"]), 0.128 / (2.0 * rd + 0.384), places=12)
            self.assertAlmostEqual(v(row["bus_voltage"]) * sum(v(item) for item in row["current"]), 10e3, places=6)
        self.frames_show("ps19-sharing", values, wanted)
        data = self.manifest("ps19-sharing")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "5 %")
        self.assertEqual([step["number"] for step in data["steps"]], [1, 2, 3, 4, 5, 6, 8, 10])
        # The frames differ visibly: the marker moves by a step of the axis, and the bus voltage by some volts.
        voltages = [v(row["bus_voltage"]) for row in rows]
        self.assertTrue(all(a - b > 4.0 for a, b in zip(voltages, voltages[1:])), "two neighbouring frames differ too little to be seen")
        # Every step stays inside the fixed axes.
        for row in rows:
            self.assertTrue(figures.VOLTAGE_RANGE[0] < v(row["bus_voltage"]) < figures.VOLTAGE_RANGE[1])
            self.assertTrue(all(figures.CURRENT_RANGE[0] < v(item) < figures.CURRENT_RANGE[1] for item in row["current"]))

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"])
        r = self.r
        sh = r["sharing"]
        for name in ("ps19-feeders.svg", "ps19-feeders.zh-CN.narrow.svg"):
            for string in ("400 V", "800 V", "10 kW", "14.43 A", "12.5 A", "0.064 + j0.016 " + OMEGA, "0.064 " + OMEGA, "40 W", "20 W"):
                self.assertIn(string, strip(name), name)
        for name in ("ps19-compare.svg", "ps19-compare.zh-CN.narrow.svg"):
            for string in ("14.43 A", "17.68 A", "12.5 A", "566 V", "0.40 %", "0.20 %", "40 W", "20 W"):
                self.assertIn(string, strip(name), name)
        for name in ("ps19-droop-lines.svg", "ps19-droop-lines.zh-CN.narrow.svg"):
            for string in (f(v(sh["bus_voltage"]), 1, "V"), f(v(sh["cable_drop"][0]), 2, "V"), f(v(sh["cable_drop"][1]), 2, "V"),
                           f(v(sh["current"][0]), 2, "A"), f(v(sh["current"][1]), 2, "A"), "3.2 " + OMEGA):
                self.assertIn(string, strip(name), name)
        self.assertEqual((f(v(sh["cable_drop"][0]), 2, "V"), f(v(sh["cable_drop"][1]), 2, "V")), ("0.84 V", "1.61 V"))
        # The drawing of the DC link carries no number of any link: no voltage, no power, no length.
        for name in ("ps19-link.svg", "ps19-link.zh-CN.svg"):
            self.assertIsNone(re.search(r"\d\s*(?:kV|MW|GW|km|V\b|A\b)", strip(name)), name)
        # Every figure says that its data are assumed or that it is no measurement, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)

    def test_what_the_drop_is_a_share_of_and_which_stations_set_reactive_power(self):
        en, zh = self.text(), self.text(language="zh-CN")
        ac, dc = self.r["ac"], self.r["dc"]
        # The AC drop is a share of the phase voltage, the DC drop a share of the voltage between the poles.
        self.assertAlmostEqual(v(ac["drop_relative"]), v(ac["current"]) * v(ac["conductor_resistance"]) / (nd.V_BASE_LV / math.sqrt(3.0)), places=12)
        self.assertAlmostEqual(v(dc["drop_relative"]), v(dc["current"]) * v(dc["loop_resistance"]) / nd.DC_VOLTAGE, places=12)
        self.assertIn("from 0.40 % of the phase voltage to 0.20 % of the voltage between the poles", en)
        self.assertIn("从相电压的 0.40 % 降到两极间电压的 0.20 %", zh)
        # At unity power factor the reactance does not enter the AC figure to first order: the exact fall of the
        # magnitude, reactance included, differs from current times resistance by far less than that product.
        self.assertLess(abs(v(ac["drop_exact"]) - v(ac["drop"])), 0.01 * v(ac["drop"]))
        self.assertIn("At unity power factor the cable's reactance does not enter the AC figure to first order", en)
        self.assertIn("功率因数为 1 时，电缆的电抗在一阶近似下不进入交流的这个数值", zh)
        # Which stations set their reactive power, in the text and in the figure of the link.
        self.assertIn("Stations built from voltage-source converters, as here, also set the reactive power $$Q$$ of their own AC side", en)
        self.assertIn("stations with thyristors absorb reactive power and cannot set it freely", en)
        self.assertIn("由晶闸管构成的换流站则要吸收无功功率，不能自由设定", zh)
        self.assertNotIn("Each station also sets the reactive power", en)
        outputs = self.outputs()
        flat = lambda name: re.sub(r"\s", "", re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"]))
        self.assertIn("astationwiththyristorsabsorbsreactivepowerandcannotsetitfreely", flat("ps19-link.svg"))
        self.assertIn("由晶闸管构成的换流站要吸收无功功率，不能自由设定", flat("ps19-link.zh-CN.narrow.svg"))
        self.assertNotIn("eachgivesreactivepowertoitsownACside", flat("ps19-link.svg"))
        # Chinese: the fall of the magnitude is 电压损耗.
        self.assertIn("电压损耗从相电压的", zh)
        self.assertIn("电压损耗", flat("ps19-compare.zh-CN.svg"))
        self.assertNotIn("电压降落", flat("ps19-compare.zh-CN.svg"))

    def test_the_lesson_says_what_is_compared_and_links_what_it_builds_on(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("That sets 800 V against 400 V", en)
        self.assertIn("这是拿 800 V 与 400 V 相比", zh)
        self.assertIn("are left out", en)
        for target in ("../ac-power-networks/lines-and-cables", "grid-following-converter-and-pll", "microgrid-structure-and-droop-control",
                       "../../power-electronics/ac-dc-and-dc-ac/multilevel-inverters"):
            self.assertIn(f"]({target}.md)", en)
            self.assertIn(f"]({target}.zh-CN.md)", zh)
        # No lesson is announced as coming, and no real link is named.
        self.assertIsNone(re.search(r"(?i)\bplanned\b|\bcoming\b|next lesson", en.rsplit("\n", 2)[0]))


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, SCRIPT, ["--droop", "0.5"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "analytical-example")
        self.assertEqual(len(result["against_droop"]), len(lab.DROOPS))
        for bad in (["--power", "0"], ["--power", "30e3"], ["--length", "nan"], ["--source-lengths", "200", "-5"], ["--droop", "-0.01"]):
            failed = course.run_cli(SCRIPT, *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)

    def test_a_variation_is_an_argument(self):
        self.assertNotIn("against_droop", lab.analyse(sweep=False))
        longer = lab.analyse(length=400.0, sweep=False)
        self.assertAlmostEqual(v(longer["ac"]["loss"]), 80.0, places=9)
        self.assertAlmostEqual(v(longer["dc"]["loss"]), 40.0, places=9)


if __name__ == "__main__":
    unittest.main()
