"""The lesson "The network in per unit: from single-line diagram to impedance diagram" (Power Systems, lesson 1): every
number taught is computed by its lab from the running design, the statements the lesson makes about those numbers
hold, every frame of the interactive figure shows what the lab computes for its step, and the lab keeps its contract."""
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f, v

import network_design as nd  # noqa: E402
import ps_network  # noqa: E402
import ps_per_unit as lab  # noqa: E402
import ps01_per_unit as figures  # noqa: E402

OMEGA = "\u03a9"


def z(r: float, x: float, digits: int, unit: str) -> str:
    return f"{r:.2f} + j{x:.{digits}f} {unit}"


class PerUnitNetwork(course.LessonChecks, unittest.TestCase):
    SLUG = "per-unit-network-and-single-line-diagram"
    FOLDER = "curriculum/power-systems/ac-power-networks"
    MODULE = "ps.per-unit"
    FIGURES = figures
    INTERACTIVE = ("ps01-shares",)
    # The design: 100 kVA, 11 kV and 400 V; T1 of 4 % (0.04 pu); taps of 2.5 %; the generator set of 60 kVA with 0.25 pu;
    # the grid of 20 MVA, varied from 5 to 100 MVA.
    GIVEN = ["100", "11", "400", "0.04", "2.5", "60", "0.25", "20"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()
        cls.down = lab.analyse(tap=-1, sweep=False)

    def quoted(self) -> list[str]:
        r, e = self.r, self.r["elements"]
        rows = r["against_fault_level"]
        to3 = r["paths"]["3"]
        return [
            f(v(r["base"]["hv"]["impedance"]), 0, OMEGA), f(v(r["base"]["lv"]["impedance"]), 2, OMEGA),
            f(v(r["two_sides"]["ohm_at_11kv"]), 1, OMEGA), f(v(r["two_sides"]["ohm_at_400v"]), 3, OMEGA),
            z(v(e["cable_a"]["given"]["r"]), v(e["cable_a"]["given"]["x"]), 3, OMEGA).replace("0.13 ", "0.128 "),
            z(v(e["cable_a"]["r"]), v(e["cable_a"]["x"]), 2, "pu"),
            f(v(e["generator"]["xd_transient"]), 3, "pu"),
            z(v(e["transformer"]["r"]), v(e["transformer"]["x"]), 4, "pu"),
            z(v(to3["r"]), v(to3["x"]), 4, "pu"), f(v(to3["magnitude"]), 3, "pu"), f(v(to3["magnitude_ohm"]), 3, OMEGA),
            f(v(rows[0]["grid_x"]), 4, "pu"), f(v(rows[-1]["grid_x"]), 4, "pu"),
            f(v(rows[0]["magnitude"]), 4, "pu"), f(v(rows[-1]["magnitude"]), 4, "pu"),
            f(v(self.down["tap"]["ratio"]), 3, "pu"), f(v(self.down["tap"]["no_load_voltage_bus_2"]), 4, "pu"),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.S_BASE, nd.V_BASE_HV, nd.V_BASE_LV, nd.T1_IMPEDANCE, nd.T1_TAP_STEP, nd.G_RATING, nd.G_XD_TRANSIENT, nd.GRID_FAULT_LEVEL],
                         [100e3, 11e3, 400.0, 0.04, 0.025, 60e3, 0.25, 20e6])
        self.assertEqual((lab.FAULT_LEVELS[0], lab.FAULT_LEVELS[-1], len(lab.FAULT_LEVELS)), (5e6, 100e6, 7))
        self.assertIn(nd.GRID_FAULT_LEVEL, lab.FAULT_LEVELS)
        source = (course.ROOT / "labs/power-systems/ps_per_unit.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|\(5e6|list|\[)", source, flags=re.M), "a lab restates no parameter of the network")
        self.assertIn("0.128 + j0.032 " + OMEGA, self.quoted())

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        r, e = self.r, self.r["elements"]
        self.assertEqual(z(v(e["cable_a"]["r"]), v(e["cable_a"]["x"]), 2, "pu"), "0.08 + j0.02 pu")
        self.assertEqual(f(v(e["generator"]["xd_transient"]), 3, "pu"), "0.417 pu")
        self.assertEqual(f(v(e["grid"]["x"]), 3, "pu"), "0.005 pu")
        self.assertEqual(z(v(r["paths"]["3"]["r"]), v(r["paths"]["3"]["x"]), 4, "pu"), "0.09 + j0.0637 pu")

    # ---- the statements the lesson makes
    def test_statements_of_the_lesson(self):
        r, e = self.r, self.r["elements"]
        # Base impedance and base current by hand; one per-unit number for both sides of the transformer.
        self.assertAlmostEqual(v(r["base"]["hv"]["impedance"]), 11e3 ** 2 / 100e3, places=9)
        self.assertAlmostEqual(v(r["base"]["lv"]["impedance"]), 400.0 ** 2 / 100e3, places=12)
        self.assertAlmostEqual(v(r["base"]["hv"]["current"]), 100e3 / (math.sqrt(3.0) * 11e3), places=9)
        self.assertAlmostEqual(v(r["two_sides"]["ohm_at_11kv"]) / v(r["two_sides"]["ohm_at_400v"]), (11e3 / 400.0) ** 2, places=6)
        # Change of base: by the ratio of the powers; the grid is 1 pu on its fault level.
        self.assertAlmostEqual(v(e["generator"]["xd_transient"]), 0.25 * 100.0 / 60.0, places=12)
        self.assertAlmostEqual(v(e["grid"]["x"]), 100e3 / 20e6, places=15)
        # "A smaller machine is a larger impedance on the same base."
        self.assertGreater(v(e["generator"]["xd_transient"]), v(e["generator"]["given"]["xd_transient"]))
        # x = sqrt(z^2 - r^2), and the series sum along the path.
        self.assertAlmostEqual(v(e["transformer"]["x"]), math.sqrt(0.04 ** 2 - 0.01 ** 2), places=12)
        total = complex(0.0, v(e["grid"]["x"])) + complex(v(e["transformer"]["r"]), v(e["transformer"]["x"])) + complex(v(e["cable_a"]["r"]), v(e["cable_a"]["x"]))
        self.assertAlmostEqual(abs(total), v(r["paths"]["3"]["magnitude"]), places=12)
        self.assertAlmostEqual(v(r["paths"]["3"]["magnitude_ohm"]), abs(total) * 1.6, places=12)
        # "The cable is mostly resistance and the transformer mostly reactance"; at bus 3 r exceeds x, at bus 2 it does not.
        self.assertGreater(v(e["cable_a"]["r"]), 3.0 * v(e["cable_a"]["x"]))
        self.assertGreater(v(e["transformer"]["x"]), 3.0 * v(e["transformer"]["r"]))
        self.assertTrue(r["paths"]["3"]["resistive"])
        self.assertFalse(r["paths"]["2"]["resistive"])
        # "moves only from ... to ...": a grid twenty times stronger changes the impedance to bus 3 by about a tenth.
        rows = r["against_fault_level"]
        self.assertLess(v(rows[0]["magnitude"]) / v(rows[-1]["magnitude"]), 1.12)
        self.assertEqual(v(rows[0]["fault_level"]) / v(rows[-1]["fault_level"]), 0.05)
        for row in rows:
            self.assertLess(v(row["share_of_x"]["grid"]), 0.3)
            self.assertEqual(v(row["share_of_r"]["grid"]), 0.0)
        # The tap: one step of 2.5 % down leaves 0.975 of the turns and raises the no-load voltage of bus 2.
        self.assertAlmostEqual(v(self.down["tap"]["ratio"]), 1.0 - 0.025, places=12)
        self.assertAlmostEqual(v(self.down["tap"]["no_load_voltage_bus_2"]), 1.0 / 0.975, places=12)
        self.assertEqual(v(r["tap"]["ratio"]), 1.0)
        # The shared solver agrees: without load and without injection, bus 2 stands at 1 / ratio.
        idle = ps_network.solve(ps_network.Case(tap=-1, load_power=0.0, converter_power=0.0))
        self.assertAlmostEqual(abs(idle["voltage"][2]), 1.0 / 0.975, places=9)

    def test_the_paths_are_those_of_the_running_design(self):
        for bus in nd.BUSES:
            path = self.r["paths"][str(bus)]
            self.assertAlmostEqual(complex(v(path["r"]), v(path["x"])), nd.thevenin(bus), places=12)
        self.assertTrue(all(self.r["checks"].values()))

    def test_try_it_and_answers(self):
        # Prediction: with a grid four times weaker, bus 1 changes most in proportion, bus 3 least.
        weak = lab.analyse(5e6, sweep=False)
        self.assertEqual(nd.GRID_FAULT_LEVEL / 5e6, 4.0)
        growth = {bus: v(weak["paths"][bus]["magnitude"]) / v(self.r["paths"][bus]["magnitude"]) for bus in "1234"}
        self.assertEqual(max(growth, key=growth.get), "1")
        self.assertEqual(min(growth, key=growth.get), "3")
        # Answers 1, 2, 3 and 5.
        answers = [f(0.05 * 100.0 / 250.0, 2, "pu"), f(v(self.r["base"]["hv"]["impedance"]), 0, OMEGA), f(v(self.r["base"]["hv"]["current"]), 3, "A"),
                   f(v(self.r["elements"]["grid"]["x_ohm_at_11kv"]), 2, OMEGA),
                   z(v(self.r["elements"]["cable_b"]["r"]), v(self.r["elements"]["cable_b"]["x"]), 2, "pu"),
                   z(v(self.r["paths"]["4"]["r"]), v(self.r["paths"]["4"]["x"]), 4, "pu"), f(v(self.r["paths"]["4"]["magnitude"]), 4, "pu")]
        half = lab.analyse(10e6, sweep=False)
        answers += [z(v(half["paths"]["3"]["r"]), v(half["paths"]["3"]["x"]), 4, "pu"), f(v(half["paths"]["3"]["magnitude"]), 4, "pu"),
                    f(v(self.r["paths"]["3"]["magnitude"]), 4, "pu"),
                    f(100.0 * (v(half["paths"]["3"]["magnitude"]) / v(self.r["paths"]["3"]["magnitude"]) - 1.0), 1, "%")]
        self.assertEqual(answers, ["0.02 pu", "1210 " + OMEGA, "5.249 A", "6.05 " + OMEGA, "0.04 + j0.01 pu", "0.05 + j0.0537 pu", "0.0734 pu",
                                   "0.09 + j0.0687 pu", "0.1132 pu", "0.1103 pu", "2.7 %"])
        for language in ("en", "zh-CN"):
            for string in answers:
                self.assertIn(string, self.text(language=language))

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["against_fault_level"]
        values = [f"{level / 1e6:g} MVA" for level in lab.FAULT_LEVELS]
        wanted = []
        for row, value in zip(rows, values):
            readouts = [f(v(row["grid_x"]), 4, "pu"), f(v(row["magnitude"]), 4, "pu"), f(v(row["fault_level_at_bus"]) / 1e6, 3, "MVA")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts},
                           "drawn": readouts + [value, f(v(row["r"]), 4, "pu"), f(v(row["x"]), 4, "pu")]})
            # What a row says is the series sum for that fault level.
            total = complex(0.0, 100e3 / v(row["fault_level"])) + nd.transformer_impedance() + nd.cable_impedance(nd.CABLE_A_LENGTH)
            self.assertAlmostEqual(v(row["magnitude"]), abs(total), places=12)
            self.assertAlmostEqual(v(row["fault_level_at_bus"]), 100e3 / abs(total), places=6)
        self.frames_show("ps01-shares", values, wanted)
        data = self.manifest("ps01-shares")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "20 MVA")
        self.assertEqual([step["number"] for step in data["steps"]], [level / 1e6 for level in lab.FAULT_LEVELS])
        # The frames differ visibly: the grid's part of the reactance goes from a quarter to a fiftieth.
        self.assertGreater(v(rows[0]["share_of_x"]["grid"]), 0.25)
        self.assertLess(v(rows[-1]["share_of_x"]["grid"]), 0.02)
        shares = [v(row["share_of_x"]["grid"]) for row in rows]
        self.assertTrue(all(a - b > 0.015 for a, b in zip(shares, shares[1:])), "two neighbouring frames differ too little to be seen")

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"])
        r = self.r
        for name in ("ps01-single-line.svg", "ps01-single-line.zh-CN.narrow.svg"):
            for string in ("20 MVA", "11 kV", "400 V", "100 kVA, 4 %", "60 kVA", "400 m", "200 m", "40 kW", "10 kW"):
                self.assertIn(string, strip(name), name)
        for name in ("ps01-impedance-diagram.svg", "ps01-impedance-diagram.zh-CN.narrow.svg"):
            for string in ("j0.005", "0.01 + j0.0387", "0.08 + j0.02", "0.04 + j0.01", "0.09 + j0.0637 pu", f(v(r["paths"]["3"]["magnitude"]), 3, "pu")):
                self.assertIn(string, strip(name), name)
        for name in ("ps01-bases.svg", "ps01-bases.zh-CN.narrow.svg"):
            for string in ("48.4 " + OMEGA, "0.064 " + OMEGA, "0.005 pu", "0.04 pu", "0.0825 pu", "0.4167 pu"):
                self.assertIn(string, strip(name), name)
        for string in ("1 → 0.005 pu", "0.04 → 0.04 pu", "0.15 → 0.25 pu", "0.25 → 0.4167 pu", "1.8 → 3 pu"):
            self.assertIn(string, strip("ps01-common-base.svg"))
        for name in ("ps01-tap.svg", "ps01-tap.zh-CN.narrow.svg"):
            for string in ("0.975 : 1", "1.0256 pu", "0.01 + j0.0387"):
                self.assertIn(string, strip(name), name)
        # Every figure says that its data are assumed or that it is a calculation, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)

    def test_the_lesson_says_what_the_network_is(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("representative and assumed: it describes no real site", en)
        self.assertIn("有代表性的假设值：它不代表任何实际场站", zh)
        # The reference lesson is linked, and the Chinese edition says that it is in English.
        self.assertIn("[Three-phase system fundamentals](three-phase-fundamentals.md)", en)
        self.assertEqual(zh.count("](three-phase-fundamentals.md)（英文）"), 2)
        self.assertNotIn("three-phase-fundamentals.md)", zh.replace("three-phase-fundamentals.md)（英文）", ""))


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, "labs/power-systems/ps_per_unit.py", ["--tap", "3"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "analytical-example")
        for bad in (["--grid-fault-level", "0"], ["--grid-fault-level", "nan"], ["--grid-fault-level", "5e4"]):
            failed = course.run_cli("labs/power-systems/ps_per_unit.py", *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)

    def test_the_shared_solver_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, "labs/power-systems/ps_network.py", ["--tap", "3"])
        self.assertEqual(result["within_band"], {"1": True, "2": True, "3": True, "4": True})
        failed = course.run_cli("labs/power-systems/ps_network.py", "--load-power", "400e3")
        self.assertEqual(failed.returncode, 2)
        self.assertIn("does not converge", failed.stderr)

    def test_the_shared_solver_gives_the_base_case_of_the_plan(self):
        base = ps_network.solve()
        self.assertEqual(f(abs(base["voltage"][3]), 3, "pu"), "0.951 pu")
        self.assertEqual((f(base["slack"].real * 100.0, 1, "kW"), f(base["slack"].imag * 100.0, 1, "kvar"), f(base["loss"] * 100.0, 1, "kW")),
                         ("31.9 kW", "20.4 kvar", "1.9 kW"))
        # The balance closes: what enters at bus 1 and bus 4 is the load and the losses.
        self.assertAlmostEqual(base["slack"].real + 0.1, 0.4 + base["loss"], places=9)
        # With the generator set on, bus 2 holds its voltage and the grid supplies almost nothing.
        on = ps_network.solve(ps_network.Case(generator=nd.G_DISPATCH))
        self.assertAlmostEqual(abs(on["voltage"][2]), 1.0, places=9)
        self.assertAlmostEqual(on["generator"].real, 0.3, places=8)
        self.assertLess(abs(on["slack"].real), 0.03)
        # A tap step down raises every low-voltage bus by about the step.
        down = ps_network.solve(ps_network.Case(tap=-1))
        for bus in (2, 3, 4):
            self.assertAlmostEqual(abs(down["voltage"][bus]) - abs(base["voltage"][bus]), 0.027, delta=0.003)


if __name__ == "__main__":
    unittest.main()
