"""The lesson "Unbalanced faults: one phase to earth, two phases, two phases to earth" (Power Systems, lesson 9): every
number taught is computed by its lab from the running design, the statements the lesson makes about those numbers
hold, every frame of the interactive figure shows what the lab computes for its step, and the lab keeps its contract."""
import cmath
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import MINUS, f, v

import network_design as nd  # noqa: E402
import ps_unbalanced_faults as lab  # noqa: E402
import ps09_unbalanced_faults as figures  # noqa: E402

SCRIPT = "labs/power-systems/ps_unbalanced_faults.py"


def z(impedance: dict, digits: int = 4) -> str:
    return f"{v(impedance['r']):.2f} + j{v(impedance['x']):.{digits}f} pu"


def ka(quantity: dict) -> str:
    return f(v(quantity) / 1e3, 2, "kA")


def pc(value: float, digits: int = 0) -> str:
    return f(100.0 * value, digits, "%")


def number(quantity: dict) -> complex:
    return complex(quantity["re"], quantity["im"])


class UnbalancedFaults(course.LessonChecks, unittest.TestCase):
    SLUG = "unbalanced-faults"
    FOLDER = "curriculum/power-systems/network-analysis"
    MODULE = "ps.faults"
    FIGURES = figures
    INTERACTIVE = ("ps09-earthing",)
    # The design: 400 V line-to-line at bus 3; the converter's assumed limit of 1.2 times its rated current.
    GIVEN = ["400", "1.2"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()
        cls.bus2 = lab.analyse(bus=2, sweep=False)
        cls.bus4 = lab.analyse(bus=4, sweep=False)
        cls.twice = lab.analyse(cable_ratio=2.0, sweep=False)
        cls.resistor = lab.analyse(earthing_resistance=1.0, sweep=False)

    def quoted(self) -> list[str]:
        r = self.r
        s, faults, rows = r["sequence_impedances"], r["faults"], r["against_cable_ratio"]
        earth = faults["one-phase-to-earth"]
        i0 = earth["sequence_currents"]["zero"]
        return [
            z(s["positive"]), z(s["zero"]), z(s["series_of_three"]), f(v(s["series_of_three"]["magnitude"]), 3, "pu"),
            f(i0["abs"], 2, "pu"), f(v(r["base"]["current"]), 1, "A"),
            ka(earth["current"]), pc(v(earth["against_three_phase"])),
            pc(v(faults["two-phases"]["against_three_phase"])), ka(faults["two-phases"]["current"]), ka(faults["three-phase"]["current"]),
            f(v(earth["healthy_voltages"]["b"]["per_unit"]), 2, "pu"), f(v(earth["healthy_voltages"]["c"]["per_unit"]), 2, "pu"),
            f(v(r["inputs"]["voltage_before_fault"]["phase"]), 0, "V"),
            f"{i0['re']:.2f} {MINUS} j{abs(i0['im']):.2f} pu",
            ka(rows[0]["current"]), ka(rows[-1]["current"]), f(v(rows[-1]["voltage_c"]["per_unit"]), 2, "pu"),
            f(v(r["earthing"]["star_point_isolated"]["highest_healthy_voltage"]), 2, "pu"),
            f(v(r["converter"]["fault_current"]), 1, "A"), pc(v(r["converter"]["against_earth_fault_current_of_grid"]), 1),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.V_BASE_LV, nd.CABLE_ZERO_SEQUENCE_RATIO, nd.CONVERTER_CURRENT_LIMIT, nd.T1_VECTOR_GROUP], [400.0, 4.0, 1.2, "Dyn11"])
        self.assertEqual(lab.CABLE_RATIOS, (1.0, 2.0, 3.0, 4.0, 5.0, 6.0))
        self.assertIn(nd.CABLE_ZERO_SEQUENCE_RATIO, lab.CABLE_RATIOS)
        source = (course.ROOT / SCRIPT).read_text(encoding="utf-8")
        # Only the model name, the kinds of fault, the texts and the steps of the interactive figure are constants.
        self.assertEqual(re.findall(r"^([A-Z_]+) = ", source, flags=re.M), ["MODEL", "CABLE_RATIOS", "KINDS", "ASSUMED", "LIMITATIONS"])
        self.assertEqual(v(self.r["inputs"]["earthing_resistance"]), 0.0)
        self.assertEqual(v(self.r["inputs"]["cable_zero_sequence_ratio"]), nd.CABLE_ZERO_SEQUENCE_RATIO)
        self.assertEqual(self.r["inputs"]["bus"], 3)
        self.assertIn("0.09 + j0.0637 pu", self.quoted())
        self.assertIn(f"1.59 {MINUS} j0.77 pu", self.quoted())

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        faults = self.r["faults"]
        self.assertEqual((ka(faults["one-phase-to-earth"]["current"]), ka(faults["two-phases"]["current"]), ka(faults["three-phase"]["current"])),
                         ("0.76 kA", "1.13 kA", "1.31 kA"))
        self.assertEqual(f(v(self.r["converter"]["fault_current"]), 1, "A"), "19.2 A")
        self.assertAlmostEqual(v(faults["three-phase"]["current"]), nd.fault_current(3), places=9)

    # ---- the statements the lesson makes
    def test_the_sequence_impedances_are_those_of_the_design(self):
        s = self.r["sequence_impedances"]
        z1 = complex(v(s["positive"]["r"]), v(s["positive"]["x"]))
        z0 = complex(v(s["zero"]["r"]), v(s["zero"]["x"]))
        self.assertAlmostEqual(z1, nd.thevenin(3), places=12)
        self.assertEqual(s["negative"], s["positive"])
        # The zero-sequence network: T1 as in the positive sequence and four times the cable; the grid is not in it.
        self.assertAlmostEqual(z0, nd.transformer_impedance() + 4.0 * nd.cable_impedance(nd.CABLE_A_LENGTH), places=12)
        self.assertAlmostEqual(z0 + nd.grid_impedance() + 3.0 * nd.cable_impedance(nd.CABLE_A_LENGTH) * -1.0, nd.thevenin(3) - 0j, places=12)
        self.assertTrue(all(self.r["checks"].values()))

    def test_statements_of_the_lesson(self):
        r, amp = self.r, nd.i_base(nd.V_BASE_LV)
        z1, z0 = nd.thevenin(3), nd.transformer_impedance() + 4.0 * nd.cable_impedance(nd.CABLE_A_LENGTH)
        faults = r["faults"]
        # One phase to earth: the three networks in series, and three times the sequence current in the fault.
        earth = faults["one-phase-to-earth"]
        self.assertAlmostEqual(v(earth["current"]), 3.0 * amp / abs(2.0 * z1 + z0), places=9)
        self.assertAlmostEqual(v(earth["current"]), v(earth["earth_current"]), places=9)
        for name in ("zero", "negative"):
            self.assertAlmostEqual(number(earth["sequence_currents"][name]), number(earth["sequence_currents"]["positive"]), places=12)
        # Two phases: the loop of the positive and the negative network, always root three over two of the three-phase current.
        two = faults["two-phases"]
        self.assertAlmostEqual(v(two["current"]), math.sqrt(3.0) * amp / abs(2.0 * z1), places=9)
        self.assertAlmostEqual(v(two["against_three_phase"]), math.sqrt(3.0) / 2.0, places=12)
        self.assertAlmostEqual(number(two["sequence_currents"]["negative"]), -number(two["sequence_currents"]["positive"]), places=12)
        self.assertEqual(v(two["earth_current"]), 0.0)
        self.assertAlmostEqual(number(two["phase_currents"]["b"]), -1j * math.sqrt(3.0) * number(two["sequence_currents"]["positive"]) * amp, places=6)
        # Two phases to earth: the zero network across the negative one; three times the zero-sequence current to earth.
        both = faults["two-phases-to-earth"]
        i1 = 1.0 / (z1 + z1 * z0 / (z1 + z0))
        self.assertAlmostEqual(number(both["sequence_currents"]["positive"]), i1, places=12)
        self.assertAlmostEqual(number(both["sequence_currents"]["zero"]), -i1 * z1 / (z1 + z0), places=12)
        self.assertAlmostEqual(v(both["earth_current"]), 3.0 * abs(i1 * z1 / (z1 + z0)) * amp, places=9)
        self.assertAlmostEqual(abs(number(both["phase_currents"]["b"]) + number(both["phase_currents"]["c"])), v(both["earth_current"]), places=6)
        # "against 1.31 kA": every unbalanced fault at bus 3 draws less than the three-phase fault.
        for kind in lab.KINDS[1:]:
            self.assertLess(v(faults[kind]["current"]), v(faults["three-phase"]["current"]))
        # The conditions at the fault, in the phases.
        self.assertAlmostEqual(earth["phase_voltages"]["a"]["abs"], 0.0, places=12)
        self.assertAlmostEqual(abs(number(earth["phase_currents"]["b"])) + abs(number(earth["phase_currents"]["c"])), 0.0, places=9)
        self.assertAlmostEqual(number(two["phase_voltages"]["b"]), number(two["phase_voltages"]["c"]), places=12)
        self.assertAlmostEqual(two["phase_voltages"]["a"]["abs"], 1.0, places=12)
        self.assertAlmostEqual(both["phase_voltages"]["b"]["abs"] + both["phase_voltages"]["c"]["abs"], 0.0, places=12)

    def test_the_healthy_phases_by_another_way(self):
        # In the phases themselves: a self impedance (Z0 + 2 Z1) / 3 and a mutual one (Z0 - Z1) / 3. The fault current
        # of phase a induces a voltage in the other two through the mutual impedance.
        s = self.r["sequence_impedances"]
        z1, z0 = complex(v(s["positive"]["r"]), v(s["positive"]["x"])), complex(v(s["zero"]["r"]), v(s["zero"]["x"]))
        own, mutual = (z0 + 2.0 * z1) / 3.0, (z0 - z1) / 3.0
        a = cmath.exp(2j * math.pi / 3.0)
        current = 1.0 / own
        earth = self.r["faults"]["one-phase-to-earth"]
        self.assertAlmostEqual(abs(current) * nd.i_base(nd.V_BASE_LV), v(earth["current"]), places=9)
        self.assertAlmostEqual(a * a - mutual * current, number(earth["phase_voltages"]["b"]), places=12)
        self.assertAlmostEqual(a - mutual * current, number(earth["phase_voltages"]["c"]), places=12)
        # "rise above their normal voltage", and in volts as the figure says.
        for name in "bc":
            self.assertGreater(v(earth["healthy_voltages"][name]["per_unit"]), 1.15)
            self.assertAlmostEqual(v(earth["healthy_voltages"][name]["volts"]), v(earth["healthy_voltages"][name]["per_unit"]) * 400.0 / math.sqrt(3.0), places=9)
        # The sequence current the lesson gives reproduces the three voltages at the fault.
        i0 = number(earth["sequence_currents"]["zero"])
        self.assertAlmostEqual(-z0 * i0 + (1.0 - z1 * i0) - z1 * i0, 0j, places=12)

    def test_what_the_earthing_does(self):
        rows = self.r["against_cable_ratio"]
        currents = [v(row["current"]) for row in rows]
        # "slightly more than the three-phase fault" at a ratio of one: the grid's reactance is not in the zero network.
        self.assertGreater(currents[0], nd.fault_current(3))
        self.assertLess(currents[0], 1.02 * nd.fault_current(3))
        self.assertTrue(all(a > b for a, b in zip(currents, currents[1:])))
        for key in ("voltage_b", "voltage_c"):
            volts = [v(row[key]["per_unit"]) for row in rows]
            self.assertTrue(all(a < b for a, b in zip(volts, volts[1:])))
            self.assertLess(volts[-1], math.sqrt(3.0))
        self.assertEqual(rows[3]["current"], self.r["faults"]["one-phase-to-earth"]["current"] | {})
        # A resistance in the star point stands three times in the zero-sequence network.
        s = self.resistor["sequence_impedances"]
        self.assertAlmostEqual(v(s["zero"]["r"]) - v(self.r["sequence_impedances"]["zero"]["r"]), 3.0 * 1.0 / 1.6, places=12)
        # The star point isolated: no current in this model, and the line-to-line voltage on the healthy phases.
        isolated = self.r["earthing"]["star_point_isolated"]
        self.assertEqual(v(isolated["earth_fault_current"]), 0.0)
        self.assertAlmostEqual(v(isolated["highest_healthy_voltage_volts"]), 400.0, places=9)

    def test_what_the_converter_feeds(self):
        conv = self.r["converter"]
        self.assertAlmostEqual(v(conv["fault_current"]), 1.2 * nd.converter_rated_current(), places=12)
        self.assertAlmostEqual(v(conv["fault_current"]), nd.design()["converter"]["fault_current"]["value"], places=12)
        self.assertAlmostEqual(v(conv["against_earth_fault_current_of_grid"]), v(conv["fault_current"]) / v(self.r["faults"]["one-phase-to-earth"]["current"]), places=12)
        # Check yourself 5: the converter's largest current is below the load current of the design.
        self.assertLess(v(conv["fault_current"]), nd.design()["load"]["current"]["value"])
        self.assertLess(v(conv["fault_current"]), nd.FEEDER_PICKUP)
        # A balanced set of currents has no negative-sequence component: the lab's own transform says so.
        a = lab.operator()
        zero, positive, negative = lab.to_sequence(19.2, 19.2 * a * a, 19.2 * a)
        self.assertAlmostEqual(abs(negative) + abs(zero), 0.0, places=9)
        self.assertAlmostEqual(positive, 19.2, places=9)
        for language in ("en", "zh-CN"):
            self.assertNotRegex(self.text(language=language), r"IEEE|IEC|VDE|ENTSO|GB/T|EN 5")

    def test_try_it_and_answers(self):
        # Prediction: 1 Ohm in the star point leaves a small part of the earth-fault current, and the healthy phases
        # come close to the line-to-line voltage.
        earth = self.resistor["faults"]["one-phase-to-earth"]
        self.assertEqual(f(v(earth["current"]), 0, "A"), "181 A")
        self.assertLess(v(earth["current"]), 0.25 * v(self.r["faults"]["one-phase-to-earth"]["current"]))
        self.assertEqual([f(v(earth["healthy_voltages"][name]["per_unit"]), 2, "pu") for name in "bc"], ["1.59 pu", "1.67 pu"])
        # The other two faults hardly change: the zero network is not in the one and matters little in the other.
        self.assertEqual(self.resistor["faults"]["two-phases"]["current"], self.r["faults"]["two-phases"]["current"])
        # Answers 1, 2, 4 and 5.
        two, four, twice = self.bus2, self.bus4, self.twice
        answers = [z(two["sequence_impedances"]["positive"]), z(two["sequence_impedances"]["zero"]), ka(two["faults"]["three-phase"]["current"]),
                   z(two["sequence_impedances"]["series_of_three"]), f(v(two["sequence_impedances"]["series_of_three"]["magnitude"]), 4, "pu"),
                   ka(two["faults"]["one-phase-to-earth"]["current"]),
                   ka(four["faults"]["three-phase"]["current"]), ka(four["faults"]["two-phases"]["current"]),
                   z(twice["sequence_impedances"]["zero"]), z(twice["sequence_impedances"]["series_of_three"]),
                   f(v(twice["sequence_impedances"]["series_of_three"]["magnitude"]), 3, "pu"), ka(twice["faults"]["one-phase-to-earth"]["current"]),
                   f(v(self.r["converter"]["fault_current"]), 1, "A"), f(nd.design()["load"]["current"]["value"], 1, "A")]
        self.assertEqual(answers, ["0.01 + j0.0437 pu", "0.01 + j0.0387 pu", "3.22 kA", "0.03 + j0.1262 pu", "0.1297 pu", "3.34 kA", "1.97 kA", "1.70 kA",
                                   "0.17 + j0.0787 pu", "0.35 + j0.2062 pu", "0.406 pu", "1.07 kA", "19.2 A", "64.2 A"])
        # The arithmetic the answers print, with the rounded numbers of the text.
        self.assertEqual(f(3.0 * 144.3 / 0.1297 / 1e3, 2, "kA"), "3.34 kA")
        self.assertEqual(f(3.0 * 144.3 / 0.406 / 1e3, 2, "kA"), "1.07 kA")
        self.assertEqual(f(3.0 * 1.77 * 144.3 / 1e3, 2, "kA"), "0.77 kA")  # with the rounded 1.77 pu; the lab's 0.76 kA is unrounded
        self.assertGreater(v(two["faults"]["one-phase-to-earth"]["current"]), v(two["faults"]["three-phase"]["current"]))
        for language in ("en", "zh-CN"):
            for string in answers:
                self.assertIn(string, self.text(language=language))

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["against_cable_ratio"]
        values = [f"\u00d7 {ratio:g}" for ratio in lab.CABLE_RATIOS]
        wanted = []
        for row, ratio in zip(rows, lab.CABLE_RATIOS):
            highest = max(v(row["voltage_b"]["per_unit"]), v(row["voltage_c"]["per_unit"]))
            readouts = [ka(row["current"]), pc(v(row["against_three_phase"])), f(highest, 2, "pu")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts},
                           "drawn": readouts + [f(v(row["voltage_b"]["per_unit"]), 2, "pu"), f(v(row["voltage_c"]["per_unit"]), 2, "pu"), "1.31 kA", "1.73 pu"]})
            # What a row says is the series connection for that zero-sequence impedance.
            z0 = nd.transformer_impedance() + ratio * nd.cable_impedance(nd.CABLE_A_LENGTH)
            self.assertAlmostEqual(v(row["current"]), 3.0 * nd.i_base(400.0) / abs(2.0 * nd.thevenin(3) + z0), places=9)
            self.assertAlmostEqual(v(row["against_three_phase"]), v(row["current"]) / nd.fault_current(3), places=12)
        self.frames_show("ps09-earthing", values, wanted)
        data = self.manifest("ps09-earthing")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "\u00d7 4")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.CABLE_RATIOS))
        self.assertEqual([step["value"]["zh-CN"] for step in data["steps"]], [f"{ratio:g} 倍" for ratio in lab.CABLE_RATIOS])
        # The frames differ visibly: the marker moves a fifth of the plot at each step and the current by 70 A at least.
        currents = [v(row["current"]) for row in rows]
        self.assertTrue(all(a - b > 70.0 for a, b in zip(currents, currents[1:])), "two neighbouring frames differ too little to be seen")

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"])
        for name in ("ps09-one-phase.svg", "ps09-one-phase.zh-CN.narrow.svg"):
            for string in ("0.09 + j0.0637 pu", "0.33 + j0.1187 pu", "0.51 + j0.2462 pu", "0.566 pu", "1.77 pu", "0.76 kA"):
                self.assertIn(string, strip(name), name)
        for name in ("ps09-two-phases.svg", "ps09-two-phases.zh-CN.narrow.svg"):
            for string in ("1.13 kA", "87 %", "1.31 kA", "1.22 kA", "0.54 kA"):
                self.assertIn(string, strip(name), name)
        for name in ("ps09-healthy.svg", "ps09-healthy.zh-CN.narrow.svg"):
            for string in ("1.20 pu", "1.33 pu", "231 V", "278 V", "308 V"):
                self.assertIn(string, strip(name), name)
        for name in ("ps09-converter.svg", "ps09-converter.zh-CN.narrow.svg"):
            for string in ("19.2 A", "16.0 A", "2.5 %", "0.09 + j0.0637 pu"):
                self.assertIn(string, strip(name), name)
        both = self.r["faults"]["two-phases-to-earth"]
        self.assertEqual((ka(both["current"]), ka(both["earth_current"])), ("1.22 kA", "0.54 kA"))
        # Every figure says that its data are assumed or that it is a calculation, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)

    def test_the_lesson_says_what_the_network_is(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("representative and assumed", en)
        self.assertIn("有代表性的假设值", zh)
        self.assertIn("an assumed limit", en)
        self.assertIn("假设的限值", zh)
        for slug in ("symmetrical-components", "symmetrical-fault-currents", "overcurrent-protection-and-coordination"):
            self.assertIn(f"]({slug}.md)", en)
            self.assertIn(f"]({slug}.zh-CN.md)", zh)
        self.assertNotRegex(en, r"(?i)\b(planned|coming|upcoming|later lesson)\b")


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, SCRIPT, ["--bus", "1"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "analytical-example")
        self.assertEqual(len(result["against_cable_ratio"]), len(lab.CABLE_RATIOS))
        for bad in (["--cable-zero-sequence-ratio", "0"], ["--cable-zero-sequence-ratio", "nan"], ["--earthing-resistance", "-1"], ["--bus", "5"]):
            failed = course.run_cli(SCRIPT, *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)
        short = course.run_cli(SCRIPT, "--bus", "2", "--no-sweep")
        self.assertEqual(short.returncode, 0, short.stderr)
        self.assertNotIn("against_cable_ratio", short.stdout)

    def test_the_transform_of_the_lab(self):
        a = lab.operator()
        self.assertAlmostEqual(1.0 + a + a * a, 0j, places=12)
        probe = (2.0 + 1.0j, -0.5 + 0.2j, 0.3 - 1.4j)
        for x, y in zip(lab.to_phases(*lab.to_sequence(*probe)), probe):
            self.assertAlmostEqual(x, y, places=12)
        # One phase alone: three equal sequence components, a third each.
        for part in lab.to_sequence(3.0, 0.0, 0.0):
            self.assertAlmostEqual(part, 1.0, places=12)


if __name__ == "__main__":
    unittest.main()
