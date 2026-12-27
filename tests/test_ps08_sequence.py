"""The lesson "Symmetrical components: three balanced sets for one unbalanced one" (Power Systems, lesson 8): every
number taught is computed by its lab from the running design, the lab agrees with the lab of the transformer lesson
about the single-phase load, the statements the lesson makes about its numbers hold, every frame of the interactive
figure shows what the lab computes for its step, and the lab keeps its contract."""
import cmath
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f, v

import network_design as nd  # noqa: E402
import ps_sequence as lab  # noqa: E402
import ps_transformer  # noqa: E402
import ps08_sequence as figures  # noqa: E402

A = cmath.rect(1.0, 2.0 * math.pi / 3.0)


def z(r: float, x: float, digits: int, unit: str = "") -> str:
    return f"{r:.2f} + j{x:.{digits}f}" + (f" {unit}" if unit else "")


def zq(network: dict, digits: int = 4, unit: str = "pu") -> str:
    return z(v(network["r"]), v(network["x"]), digits, unit)


def percent(ratio: float) -> str:
    return f(100.0 * ratio, 1, "%")


class SymmetricalComponents(course.LessonChecks, unittest.TestCase):
    SLUG = "symmetrical-components"
    FOLDER = "curriculum/power-systems/network-analysis"
    MODULE = "ps.faults"
    FIGURES = figures
    INTERACTIVE = ("ps08-unbalance",)
    # The operator turns by 120 degrees, its square by 240; the two voltage levels of the design, 400 V and 11 kV; the
    # step of the interactive figure that the lesson shows, phase a at 0.5 times the current of the other two.
    # Dyn11 turns the two sequences by 30 degrees, one back and one forward.
    GIVEN = ["120", "240", "400", "11", "0.5", "30"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()
        cls.one = cls.r["single_phase_load"]
        cls.rows = {v(row["factor"]): row for row in cls.r["against_phase_a"]}

    def quoted(self) -> list[str]:
        one, nets, shown, open_ = self.one, self.r["networks"], self.rows[0.5], self.rows[0.0]
        return [
            f(v(one["load_current"]), 1, "A"), f(v(one["load_current"]), 2, "A"), f(one["lv_sequence"]["positive"]["abs"], 1, "A"), percent(v(one["lv_unbalance"])),
            f(one["hv_sequence"]["positive"]["abs"], 3, "A"), f(one["hv_line_currents"][0]["abs"], 2, "A"),
            zq(nets["positive"]), f(v(nets["positive"]["magnitude"]), 3, "pu"), zq(nets["zero"]), f(v(nets["zero"]["magnitude"]), 3, "pu"),
            f(shown["sequence"]["positive"]["abs"], 1, "A"), f(shown["sequence"]["negative"]["abs"], 1, "A"), percent(v(shown["unbalance"])),
            percent(v(open_["unbalance"])),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.V_BASE_LV, nd.V_BASE_HV, nd.CABLE_ZERO_SEQUENCE_RATIO, nd.T1_VECTOR_GROUP], [400.0, 11e3, 4.0, "Dyn11"])
        self.assertAlmostEqual(lab.load_current(), abs(nd.load()) * nd.i_base(nd.V_BASE_LV), places=12)
        self.assertEqual(lab.PHASE_A_STEPS, tuple(0.25 * k for k in range(9)))
        self.assertIn(figures.DEFAULT_STEP, lab.PHASE_A_STEPS)
        self.assertEqual(figures.DEFAULT_STEP, 0.5)
        source = (course.ROOT / "labs/power-systems/ps_sequence.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|\(0\.0, 0\.25|list|\[|cmath\.rect\(1\.0, 2\.0 \* math\.pi / 3\.0\)|\(\"zero\")", source, flags=re.M),
                          "a lab restates no parameter of the network")
        # The zero-sequence assumptions are the design's own words.
        self.assertIn("zero-sequence impedance equals positive-sequence impedance in T1 and is four times it in the cable", " ".join(nd.ASSUMED))

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        one = self.one
        self.assertEqual(f(v(one["load_current"]), 1, "A"), "64.2 A")
        self.assertEqual([f(one["lv_sequence"][name]["abs"], 1, "A") for name in lab.NAMES], ["21.4 A"] * 3)
        # The default set of the lab is that load: phase a alone.
        self.assertEqual([f(x["abs"], 1, "A") for x in self.r["set"]], ["64.2 A", "0.0 A", "0.0 A"])
        self.assertEqual([f(self.r["sequence"][name]["abs"], 1, "A") for name in lab.NAMES], ["21.4 A"] * 3)
        # The zero-sequence network of the course network stops at the delta winding of T1: no grid in it.
        zero = self.r["networks"]["zero"]
        self.assertEqual(sorted(zero["elements"]), ["cable", "transformer"])
        self.assertIn("delta winding of T1", zero["grid"])
        self.assertEqual(sorted(self.r["networks"]["positive"]["elements"]), ["cable", "grid", "transformer"])

    def test_the_lab_agrees_with_the_lab_of_the_transformer_lesson(self):
        other = ps_transformer.single_phase(lab.load_current())
        one = self.one
        self.assertAlmostEqual(v(other["load_current"]), v(one["load_current"]), places=12)
        self.assertAlmostEqual(v(other["neutral_current"]), v(one["lv_neutral"]), places=9)
        self.assertAlmostEqual(v(other["delta_winding_current"]), v(one["delta_winding_current"]), places=9)
        for name in lab.NAMES:
            self.assertAlmostEqual(v(other["lv_sequence"][name]), one["lv_sequence"][name]["abs"], places=9)
            self.assertAlmostEqual(v(other["hv_sequence"][name]), one["hv_sequence"][name]["abs"], places=9)
        for mine, theirs in zip(one["hv_line_currents"], other["hv_line_currents"]):
            self.assertAlmostEqual(mine["abs"], v(theirs), places=9)
        # As that lesson prints it: 1.35 A in lines A and B and nothing in line C.
        self.assertEqual([f(x["abs"], 2, "A") for x in one["hv_line_currents"]], ["1.35 A", "1.35 A", "0.00 A"])
        self.assertLess(v(one["hv_sum"]), 1e-12)

    # ---- the statements the lesson makes
    def test_statements_of_the_lesson(self):
        r, one, nets = self.r, self.one, self.r["networks"]
        load = lab.load_current()
        # The operator: 1 at 120 degrees; its square at 240; the three add up to zero.
        self.assertAlmostEqual(r["operator"]["a"]["deg"], 120.0, places=9)
        self.assertAlmostEqual(r["operator"]["a_squared"]["deg"] % 360.0, 240.0, places=9)
        self.assertAlmostEqual(abs(1.0 + A + A ** 2), 0.0, places=12)
        # The formulas of the lesson, by hand, on a set without any symmetry; and the way back.
        ia, ib, ic = cmath.rect(10.0, 0.3), cmath.rect(4.0, -2.0), cmath.rect(7.0, 2.5)
        i0, i1, i2 = lab.decompose((ia, ib, ic))
        self.assertAlmostEqual(i0, (ia + ib + ic) / 3.0, places=12)
        self.assertAlmostEqual(i1, (ia + A * ib + A ** 2 * ic) / 3.0, places=12)
        self.assertAlmostEqual(i2, (ia + A ** 2 * ib + A * ic) / 3.0, places=12)
        for mine, given in zip(lab.compose((i0, i1, i2)), (i0 + i1 + i2, i0 + A ** 2 * i1 + A * i2, i0 + A * i1 + A ** 2 * i2)):
            self.assertAlmostEqual(mine, given, places=12)
        for mine, given in zip(lab.compose((i0, i1, i2)), (ia, ib, ic)):
            self.assertAlmostEqual(mine, given, places=12)
        # A balanced set of the order a, b, c is pure positive sequence; of the order a, c, b pure negative sequence.
        for name, value in zip(lab.NAMES, lab.decompose(lab.balanced(5.0))):
            self.assertAlmostEqual(abs(value), 5.0 if name == "positive" else 0.0, places=12)
        swapped = lab.balanced(5.0)
        for name, value in zip(lab.NAMES, lab.decompose((swapped[0], swapped[2], swapped[1]))):
            self.assertAlmostEqual(abs(value), 5.0 if name == "negative" else 0.0, places=12)
        # "The sum of the three currents is 3 I0: the current in the neutral."
        self.assertAlmostEqual(v(one["lv_neutral"]), 3.0 * one["lv_sequence"]["zero"]["abs"], places=9)
        self.assertAlmostEqual(v(r["neutral"]), load, places=9)
        # Worked example: a third each, in phase with phase a; 3 x 21.4 A in phase a, nothing in b and c; unbalance 100 %.
        for name in lab.NAMES:
            self.assertAlmostEqual(one["lv_sequence"][name]["abs"], load / 3.0, places=9)
            self.assertAlmostEqual(one["lv_sequence"][name]["deg"], 0.0, places=9)
        self.assertEqual([f(x["abs"], 1, "A") for x in r["rebuilt"]], ["64.2 A", "0.0 A", "0.0 A"])
        self.assertEqual(v(one["lv_unbalance"]), 1.0)
        # Behind T1: nothing of the zero sequence; the other two scaled by 400 V / 11 kV; two lines carry their sum.
        self.assertEqual(one["hv_sequence"]["zero"]["abs"], 0.0)
        self.assertAlmostEqual(one["hv_sequence"]["positive"]["abs"], load / 3.0 * 400.0 / 11e3, places=12)
        self.assertAlmostEqual(one["hv_sequence"]["negative"]["abs"], one["hv_sequence"]["positive"]["abs"], places=12)
        # Sequence networks at bus 3: positive is the design's impedance to bus 3, negative equals it, zero is T1 and 4 times cable A.
        positive = complex(v(nets["positive"]["r"]), v(nets["positive"]["x"]))
        self.assertAlmostEqual(positive, nd.thevenin(3), places=12)
        self.assertEqual(nets["negative"]["elements"], nets["positive"]["elements"])
        self.assertTrue(nets["positive"]["source"])
        self.assertFalse(nets["negative"]["source"] or nets["zero"]["source"])
        zero = nd.transformer_impedance() + 4.0 * nd.cable_impedance(nd.CABLE_A_LENGTH)
        self.assertAlmostEqual(complex(v(nets["zero"]["r"]), v(nets["zero"]["x"])), zero, places=12)
        self.assertAlmostEqual(v(nets["zero"]["magnitude"]), abs(zero), places=12)
        # Z0 = Z + 3 Zn: the cable's ratio of 4 is what a return as large as one conductor gives.
        back = r["return_path"]
        self.assertAlmostEqual(1.0 + 3.0 * v(back["return_over_conductor"]), v(back["cable_zero_sequence_ratio"]), places=12)
        self.assertEqual(f(v(back["return_over_conductor"]), 0), "1")
        # The unbalance: 20.0 % with phase a at 0.5 times the others, 50.0 % with phase a open, none when balanced.
        self.assertEqual([percent(v(self.rows[k]["unbalance"])) for k in (0.5, 0.0, 1.0)], ["20.0 %", "50.0 %", "0.0 %"])
        self.assertTrue(all(self.r["checks"].values()))

    def test_try_it_and_answers(self):
        # Prediction: with phases a and b loaded and c open the unbalance is smaller than with phase a alone.
        two = lab.analyse((64.2, 64.2, 0.0), sweep=False)
        self.assertLess(v(two["unbalance"]["negative_over_positive"]), v(self.one["lv_unbalance"]))
        # Answer 1: three equal currents in phase are pure zero sequence.
        same = lab.analyse((10.0, 10.0, 10.0), (0.0, 0.0, 0.0), sweep=False)
        self.assertEqual([f(same["sequence"][name]["abs"], 0, "A") for name in lab.NAMES], ["10 A", "0 A", "0 A"])
        self.assertFalse(same["unbalance"]["defined"])
        # Answer 2.
        answers = [f(two["sequence"]["positive"]["abs"], 1, "A"), f(two["sequence"]["negative"]["abs"], 1, "A"), f(two["sequence"]["zero"]["abs"], 1, "A"),
                   percent(v(two["unbalance"]["negative_over_positive"]))]
        self.assertAlmostEqual(two["sequence"]["positive"]["abs"], 2.0 * 64.2 / 3.0, places=9)
        # Answer 3: voltages of 230 V, 230 V and 207 V.
        volts = lab.analyse((230.0, 230.0, 207.0), unit="V", sweep=False)
        self.assertAlmostEqual(complex(volts["sequence"]["negative"]["re"], volts["sequence"]["negative"]["im"]), -23.0 * A ** 2 / 3.0, places=9)
        self.assertEqual(volts["set"][0]["unit"], "V")
        answers += [f(volts["sequence"]["positive"]["abs"], 1, "V"), f(volts["sequence"]["negative"]["abs"], 1, "V"),
                    percent(v(volts["unbalance"]["negative_over_positive"]))]
        # Answer 5: the zero-sequence impedance seen from bus 4.
        four = lab.analyse(bus=4, sweep=False)["networks"]["zero"]
        cable = four["elements"]["cable"]
        answers += [z(v(cable["r"]), v(cable["x"]), 2), zq(four), f(v(four["magnitude"]), 3, "pu")]
        self.assertEqual(answers, ["42.8 A", "21.4 A", "21.4 A", "50.0 %", "222.3 V", "7.7 V", "3.4 %", "0.16 + j0.04", "0.17 + j0.0787 pu", "0.187 pu"])
        self.assertEqual(z(nd.cable_impedance(nd.CABLE_B_LENGTH).real, nd.cable_impedance(nd.CABLE_B_LENGTH).imag, 2, "pu"), "0.04 + j0.01 pu")
        for language in ("en", "zh-CN"):
            for string in answers + ["10 A", "0.04 + j0.01 pu", "0.01 + j0.0387"]:
                self.assertIn(string, self.text(language=language))

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        load = lab.load_current()
        values = [f"{factor:g} ×" for factor in lab.PHASE_A_STEPS]
        wanted = []
        for factor in lab.PHASE_A_STEPS:
            row = self.rows[factor]
            readouts = [f(row["sequence"]["positive"]["abs"], 1, "A"), f(row["sequence"]["negative"]["abs"], 1, "A"), percent(v(row["unbalance"]))]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts},
                           "drawn": readouts + [" / ".join(f"{x['abs']:.1f}" for x in row["set"]) + " A"]})
            # What a row says, by hand: phase a at the factor, b and c at the load current; the three components.
            self.assertAlmostEqual(row["set"][0]["abs"], factor * load, places=9)
            self.assertAlmostEqual(row["set"][1]["abs"], load, places=9)
            self.assertAlmostEqual(row["set"][2]["abs"], load, places=9)
            self.assertAlmostEqual(row["sequence"]["positive"]["abs"], (factor + 2.0) * load / 3.0, places=9)
            self.assertAlmostEqual(row["sequence"]["negative"]["abs"], abs(factor - 1.0) * load / 3.0, places=9)
            self.assertAlmostEqual(row["sequence"]["zero"]["abs"], row["sequence"]["negative"]["abs"], places=9)
            self.assertAlmostEqual(v(row["neutral"]), abs(factor - 1.0) * load, places=9)
            # Below the others the two small sets point against phase a, above them along it.
            if factor != 1.0:
                for name in ("negative", "zero"):
                    self.assertAlmostEqual(abs(row["sequence"][name]["deg"]), 180.0 if factor < 1.0 else 0.0, places=6)
        self.frames_show("ps08-unbalance", values, wanted)
        data = self.manifest("ps08-unbalance")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "0.5 ×")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.PHASE_A_STEPS))
        # The balanced frame has no arrow in the negative and the zero set, and says so in a drawn line.
        for step, factor in zip(data["steps"], lab.PHASE_A_STEPS):
            for file, content in self.frame_texts("ps08-unbalance", step).items():
                said = content.count("为零：没有箭头" if ".zh-CN" in file else "zero: no arrow")
                self.assertEqual(said, 2 if factor == 1.0 else 0, file)
        # The frames differ visibly: from one step to the next phase a changes by a quarter of the load current.
        sizes = [self.rows[factor]["set"][0]["abs"] for factor in lab.PHASE_A_STEPS]
        self.assertTrue(all(b - a > 0.2 * load for a, b in zip(sizes, sizes[1:])), "two neighbouring frames differ too little to be seen")

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"\s+", " ", course.checks.visible_text(outputs[f"{figures.OUT}/{name}"]))   # a note wraps where it must
        for name in ("ps08-decomposition.svg", "ps08-decomposition.zh-CN.narrow.svg"):
            for string in ("64.2 / 0.0 / 0.0 A", "21.4 A", "100.0 %"):
                self.assertIn(string, strip(name), name)
            self.assertEqual(strip(name).count("21.4 A"), 3, name)
        for name in ("ps08-sum.svg", "ps08-sum.zh-CN.narrow.svg"):
            self.assertIn("3 × 21.4 A = 64.2 A", strip(name), name)
        for name in ("ps08-networks.svg", "ps08-networks.zh-CN.narrow.svg"):
            for string in ("j0.005", "0.01 + j0.0387", "0.08 + j0.02", "0.09 + j0.0637 pu", "0.110 pu", "0.33 + j0.1187 pu", "0.351 pu", "1.0 pu"):
                self.assertIn(string, strip(name), name)
        self.assertIn("4 × cable A", strip("ps08-networks.svg"))
        self.assertIn("4 × 电缆 A", strip("ps08-networks.zh-CN.svg"))
        self.assertIn("assumed to have 4 times", strip("ps08-return.svg"))
        self.assertIn("a return with 1 × the impedance of one conductor", strip("ps08-return.svg"))
        self.assertEqual(figures.MAGNIFIED, 3)
        self.assertIn("drawn 3 times larger", strip("ps08-unbalance.svg"))
        # Every figure says that its data are assumed or that it is a calculation, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)

    def test_the_lesson_says_what_the_network_is(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("representative and assumed: it describes no real site", en)
        self.assertIn("有代表性的假设值：它不代表任何实际场站", zh)
        # The prerequisites are linked, each in the language of the edition; no fault is computed here.
        for target in ("../machines-and-transformers/three-phase-transformer-connections", "../../foundations/circuits/complex-numbers-for-ac-circuits",
                       "symmetrical-fault-currents", "unbalanced-faults"):
            self.assertIn(f"]({target}.md)", en)
            self.assertIn(f"]({target}.zh-CN.md)", zh)
            self.assertTrue((course.ROOT / self.FOLDER / f"{target}.md").resolve().is_file(), target)
            self.assertTrue((course.ROOT / self.FOLDER / f"{target}.zh-CN.md").resolve().is_file(), target)
        self.assertNotIn("fault_current", " ".join(self.r))


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, "labs/power-systems/ps_sequence.py", ["--bus", "1"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "analytical-example")
        self.assertEqual(len(result["against_phase_a"]), len(lab.PHASE_A_STEPS))
        for bad in (["--magnitudes", "0", "0", "0"], ["--magnitudes", "1", "nan", "1"], ["--magnitudes", "-1", "1", "1"], ["--unit", "kV"],
                    ["--angles", "0", "-120", "400"]):
            failed = course.run_cli("labs/power-systems/ps_sequence.py", *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)


if __name__ == "__main__":
    unittest.main()
