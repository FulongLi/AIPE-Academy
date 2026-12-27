"""The lesson "Newton-Raphson power flow: voltages, flows and losses" (Power Systems, lesson 6): every number taught is
computed by its lab from the running design, the Newton-Raphson solver of the lab and the solver by substitution of
ps_network agree, the statements the lesson makes about its numbers hold, every frame of the interactive figure shows
what the lab computes for its step, and the lab keeps its contract."""
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f, v

import network_design as nd  # noqa: E402
import ps_network  # noqa: E402
import ps_power_flow as lab  # noqa: E402
import ps06_power_flow as figures  # noqa: E402

MINUS = "\u2212"


def kw(quantity: dict, digits: int = 2) -> str:
    return f(v(quantity) / 1e3, digits, "kW")


def kvar(quantity: dict, digits: int = 2) -> str:
    return f(v(quantity) / 1e3, digits, "kvar")


def pu(value: float, digits: int = 3) -> str:
    return f(value, digits, "pu")


class NewtonRaphsonPowerFlow(course.LessonChecks, unittest.TestCase):
    SLUG = "newton-raphson-power-flow"
    FOLDER = "curriculum/power-systems/network-analysis"
    MODULE = "ps.power-flow"
    FIGURES = figures
    INTERACTIVE = ("ps06-load",)
    # The design: a load of 40 kW at power factor 0.9, the converter's 10 kW, the base of 100 kVA, the 11 kV winding,
    # the generator set's 30 kW, the cable rating of 200 A; the variation of the load up to 60 kW, with its step at 45 kW.
    GIVEN = ["40", "0.9", "10", "100", "11", "30", "200", "60", "45", "2.5"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()
        cls.on = lab.analyse(generator=nd.G_DISPATCH, sweep=False)
        cls.var = lab.analyse(converter_reactive=5e3, sweep=False)

    def row(self, power: float) -> dict:
        return next(row for row in self.r["against_load"] if v(row["load_power"]) == power)

    def quoted(self) -> list[str]:
        r, b, br, cases = self.r, self.r["buses"], self.r["branches"], self.r["cases"]
        history = [v(x) for x in r["newton"]["largest_mismatch"]]
        return [
            pu(b["2"]["voltage"]["abs"]), pu(b["3"]["voltage"]["abs"]), pu(b["4"]["voltage"]["abs"]),
            kw(r["from_grid"]["power"]), kvar(r["from_grid"]["reactive_power"]), kw(r["loss"]),
            pu(history[0]), pu(history[1], 4), pu(history[2], 5), f(r["substitution"]["sweeps"], 0),
            kw(br["1-2"]["received"]["power"]), f(-v(br["2-4"]["sent"]["power"]) / 1e3, 2, "kW"), kw(br["2-3"]["sent"]["power"]),
            kw(br["2-3"]["loss"]), kw(br["1-2"]["loss"]), kw(br["2-4"]["loss"]), kvar(r["inputs"]["load_reactive_power"]),
            pu(v(self.row(45e3)["voltage"]["3"])), kw(self.row(60e3)["loss"]), f(v(self.row(60e3)["cable_a_current"]), 1, "A"),
            pu(v(cases["tap_down"]["voltage"]["3"])),
            kw(cases["converter_off"]["from_grid"]["power"]), pu(v(cases["converter_off"]["voltage"]["3"])),
            pu(v(cases["generator_on"]["voltage"]["2"])), kvar(cases["generator_on"]["generator"]["reactive_power"]),
            kw(cases["generator_on"]["from_grid"]["power"]), pu(v(cases["generator_on"]["voltage"]["3"])),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.LOAD_POWER, nd.LOAD_POWER_FACTOR, nd.CONVERTER_POWER, nd.S_BASE, nd.V_BASE_HV, nd.G_DISPATCH, nd.CABLE_AMPACITY, nd.VOLTAGE_BAND],
                         [40e3, 0.9, 10e3, 100e3, 11e3, 30e3, 200.0, 0.05])
        self.assertEqual((lab.LOAD_STEPS[0], lab.LOAD_STEPS[-1], len(lab.LOAD_STEPS)), (5e3, 60e3, 12))
        self.assertIn(nd.LOAD_POWER, lab.LOAD_STEPS)
        self.assertIn(45e3, lab.LOAD_STEPS)
        source = (course.ROOT / "labs/power-systems/ps_power_flow.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|\(5e3|list|\[)", source, flags=re.M), "a lab restates no parameter of the network")
        inputs = self.r["inputs"]
        self.assertEqual([v(inputs["load_power"]), v(inputs["load_power_factor"]), v(inputs["converter_power"]), v(inputs["converter_reactive"]), inputs["generator_on"]],
                         [40e3, 0.9, 10e3, 0.0, False])

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        r = self.r
        self.assertEqual(pu(r["buses"]["3"]["voltage"]["abs"]), "0.951 pu")
        self.assertTrue(r["buses"]["3"]["within_band"])
        self.assertLess(r["buses"]["3"]["voltage"]["abs"] - (1.0 - nd.VOLTAGE_BAND), 0.002)      # just inside
        self.assertEqual((kw(r["from_grid"]["power"], 1), kvar(r["from_grid"]["reactive_power"], 1), kw(r["loss"], 1)), ("31.9 kW", "20.4 kvar", "1.9 kW"))
        self.assertEqual(self.on["buses"]["2"]["kind"], "PV")
        self.assertAlmostEqual(self.on["buses"]["2"]["voltage"]["abs"], 1.0, places=12)
        self.assertAlmostEqual(v(self.on["generator"]["power"]), nd.G_DISPATCH, places=6)

    # ---- the two solvers
    def test_newton_raphson_and_substitution_agree(self):
        cases = [ps_network.Case()] + [ps_network.Case(tap=tap) for tap in nd.T1_TAPS] + [ps_network.Case(generator=nd.G_DISPATCH)]
        cases += [ps_network.Case(load_power=power) for power in lab.LOAD_STEPS] + [ps_network.Case(converter_power=0.0), ps_network.Case(converter_reactive=5e3)]
        for case in cases:
            newton, other = lab.newton(case), ps_network.solve(case)
            for bus in ps_network.BUSES:
                self.assertAlmostEqual(newton["voltage"][bus], other["voltage"][bus], places=9, msg=f"{case}, bus {bus}")
            self.assertAlmostEqual(newton["injected"][1], other["slack"], places=8, msg=str(case))
            self.assertAlmostEqual(newton["loss"].real, other["loss"], places=9, msg=str(case))
            self.assertLessEqual(len(newton["history"]) - 1, 5, case)
            self.assertGreater(other["sweeps"], 10 * (len(newton["history"]) - 1), case)
        self.assertLess(v(self.r["substitution"]["largest_voltage_difference"]), 1e-8)
        self.assertTrue(all(self.r["checks"].values()))
        self.assertTrue(all(self.on["checks"].values()))

    # ---- the statements the lesson makes
    def test_one_newton_step(self):
        n = self.r["newton"]
        history = [v(x) for x in n["largest_mismatch"]]
        # Flat start: the largest mismatch is the active power of the load, 0.4 pu.
        self.assertAlmostEqual(history[0], nd.load().real, places=12)
        self.assertEqual((n["iterations"], self.r["substitution"]["sweeps"]), (4, 63))
        self.assertLess(history[-1], ps_network.TOLERANCE)
        # "Each step roughly squares the error": every mismatch is below the one before to the power 1.5.
        for before, after in zip(history, history[1:]):
            self.assertLess(after, before ** 1.5)
        # Substitution removes a fixed share per sweep: the ratio of neighbouring mismatches stays the same.
        sweeps = [v(x) for x in self.r["substitution"]["largest_mismatch"]]
        # Both curves of the figure use one measure: the largest of the mismatches of P and of Q at buses 2, 3 and 4.
        self.assertEqual(len(sweeps), self.r["substitution"]["sweeps"] + 1)
        self.assertAlmostEqual(sweeps[0], history[0], places=12)
        wanted = {2: 0j, 3: -nd.load(), 4: complex(nd.CONVERTER_POWER / nd.S_BASE, 0.0)}
        y = ps_network.admittance_matrix(ps_network.Case())
        for k in (0, 1, 2, 10, 40):
            voltage = ps_network.solve(sweeps=k)["history"][-1]
            delta = [wanted[b] - voltage[b - 1] * sum(y[b - 1][m] * voltage[m] for m in range(4)).conjugate() for b in (2, 3, 4)]
            self.assertAlmostEqual(sweeps[k], max(max(abs(d.real), abs(d.imag)) for d in delta), places=12)
            self.assertLessEqual(sweeps[k], ps_network.solve(sweeps=k)["mismatch"] + 1e-15)
        # (The largest of P and Q changes from bus to bus, so single sweeps differ; twenty sweeps together do not.)
        ratios = [b / a for a, b in zip(sweeps, sweeps[1:])]
        self.assertTrue(all(0.5 < ratio < 0.95 for ratio in ratios), ratios)
        average = [(sweeps[k + 20] / sweeps[k]) ** (1 / 20) for k in range(0, 43)]
        self.assertLess(max(average) - min(average), 0.03)
        self.assertTrue(0.6 < min(average) < max(average) < 0.75, average)
        # Six unknowns with three PQ buses, five when bus 2 holds its voltage; as many equations.
        self.assertEqual((len(n["unknowns"]), len(n["equations"])), (6, 6))
        self.assertEqual((len(self.on["newton"]["unknowns"]), len(self.on["newton"]["equations"])), (5, 5))
        self.assertNotIn("voltage of bus 2", self.on["newton"]["unknowns"])
        self.assertNotIn("Q of bus 2", self.on["newton"]["equations"])
        # The first step is J * correction = mismatch.
        first = n["first_step"]
        correction = [math.radians(v(x)) for x in first["correction"][:3]] + [v(x) for x in first["correction"][3:]]
        for row, wanted in zip(first["jacobian"], first["mismatch"]):
            self.assertAlmostEqual(sum(a * b for a, b in zip(row, correction)), v(wanted), places=10)

    def test_the_balance_checks_the_solution(self):
        r, br = self.r, self.r["branches"]
        # Bus 2: what T1 and cable B bring is what cable A takes.
        self.assertAlmostEqual(v(br["1-2"]["received"]["power"]) - v(br["2-4"]["sent"]["power"]), v(br["2-3"]["sent"]["power"]), places=5)
        for bus in "1234":
            self.assertLess(abs(complex(v(r["balance"]["buses"][bus]["power"]), v(r["balance"]["buses"][bus]["reactive_power"]))), 1e-9)
        # The network: grid and converter feed the load and the loss.
        self.assertAlmostEqual(v(r["from_grid"]["power"]) + 10e3, 40e3 + v(r["loss"]), places=5)
        self.assertAlmostEqual(v(r["from_grid"]["reactive_power"]), v(r["inputs"]["load_reactive_power"]) + v(r["reactive_loss"]), places=5)
        self.assertEqual(kvar(r["reactive_loss"]), "1.00 kvar")
        # The loss of a branch is the difference of its two ends, and 3 I^2 R.
        for name, row in br.items():
            self.assertAlmostEqual(v(row["sent"]["power"]) - v(row["received"]["power"]), v(row["loss"]), places=6)
        self.assertAlmostEqual(v(br["2-3"]["loss"]), 3.0 * v(br["2-3"]["current"]) ** 2 * nd.cable_ohms(nd.CABLE_A_LENGTH).real, places=6)
        self.assertAlmostEqual(sum(v(row["loss"]) for row in br.values()), v(r["loss"]), places=6)
        self.assertEqual(kw(r["buses"]["4"]["power"]), "10.00 kW")
        self.assertEqual(kw(br["2-3"]["received"]["power"]), "40.00 kW")

    def test_more_load_less_voltage(self):
        rows = self.r["against_load"]
        v3 = [v(row["voltage"]["3"]) for row in rows]
        self.assertTrue(all(a > b for a, b in zip(v3, v3[1:])))
        # "Almost along a straight line": no point is further than 0.002 pu from the line through the two ends.
        for k, value in enumerate(v3):
            self.assertLess(abs(value - (v3[0] + (v3[-1] - v3[0]) * k / (len(v3) - 1))), 0.002)
        # Inside the band up to 40 kW, outside from 45 kW; only bus 3 leaves it.
        for row in rows:
            self.assertEqual(row["within_band"]["3"], v(row["load_power"]) <= 40e3)
            self.assertTrue(all(row["within_band"][bus] for bus in "124"))
            # The voltage limits the load before the current does: the cable is never at its rating.
            self.assertLess(v(row["cable_a_loading"]), 0.55)
        # "The loss grows faster than the load."
        self.assertGreater(v(self.row(60e3)["loss"]) / v(self.row(40e3)["loss"]), 2.0)
        self.assertEqual(self.row(40e3)["loss"], self.r["cases"]["base"]["loss"])

    def test_tap_converter_and_generator(self):
        cases = self.r["cases"]
        base, tap, off, on = cases["base"], cases["tap_down"], cases["converter_off"], cases["generator_on"]
        self.assertAlmostEqual(v(base["voltage"]["3"]), self.r["buses"]["3"]["voltage"]["abs"], places=12)
        # One tap step down raises every low-voltage bus by about the step, and the loss falls a little.
        for bus in "234":
            self.assertAlmostEqual(v(tap["voltage"][bus]) - v(base["voltage"][bus]), nd.T1_TAP_STEP, delta=0.003)
        self.assertLess(v(tap["loss"]), v(base["loss"]))
        self.assertGreater(v(tap["loss"]), 0.9 * v(base["loss"]))
        self.assertLess(v(tap["cable_a_current"]), v(base["cable_a_current"]))
        # Without the converter the grid supplies about 10 kW more and bus 3 hardly moves; bus 4 falls onto bus 2.
        self.assertAlmostEqual(v(off["from_grid"]["power"]) - v(base["from_grid"]["power"]), 10e3, delta=100.0)
        self.assertLess(abs(v(off["voltage"]["3"]) - v(base["voltage"]["3"])), 0.002)
        self.assertAlmostEqual(v(off["voltage"]["4"]), v(off["voltage"]["2"]), places=12)
        self.assertTrue(off["within_band"]["3"])
        # The generator set holds bus 2, supplies the reactive power, and leaves the losses to the grid.
        self.assertAlmostEqual(v(on["voltage"]["2"]), 1.0, places=12)
        self.assertAlmostEqual(v(on["from_grid"]["power"]), v(on["loss"]), places=5)
        self.assertGreater(v(on["generator"]["reactive_power"]), 20e3)
        self.assertGreater(v(on["voltage"]["3"]), v(base["voltage"]["3"]) + 0.01)
        self.assertAlmostEqual(v(on["generator"]["power"]) + 10e3, 40e3, places=6)

    def test_try_it_and_answers(self):
        # Prediction: with bus 2 held at 1.0 pu the grid supplies no reactive power; it takes a little.
        self.assertLess(v(self.on["from_grid"]["reactive_power"]), 0.0)
        self.assertGreater(v(self.on["from_grid"]["reactive_power"]), -1e3)
        r, br, var = self.r, self.r["branches"], self.var
        volts = r["buses"]["3"]["voltage"]["abs"] * nd.V_BASE_LV
        path = (nd.transformer_impedance() + nd.cable_impedance(nd.CABLE_B_LENGTH)).imag
        row = self.row(45e3)
        answers = [kvar(self.on["generator"]["reactive_power"]),
                   f(v(br["2-3"]["current"]), 2, "A"), f(nd.cable_ohms(nd.CABLE_A_LENGTH).real, 3, "\u03a9"),
                   f(3.0 * 67.44 ** 2 * 0.128 / 1e3, 2, "kW"), kw(br["2-3"]["sent"]["power"]), kw(br["2-3"]["received"]["power"]),
                   pu(r["buses"]["3"]["voltage"]["abs"], 4), f(volts, 1, "V"), f((1.0 - nd.VOLTAGE_BAND) * nd.V_BASE_LV, 1, "V"),
                   f(volts - (1.0 - nd.VOLTAGE_BAND) * nd.V_BASE_LV, 1, "V"),
                   pu(r["buses"]["4"]["voltage"]["abs"], 4), pu(var["buses"]["4"]["voltage"]["abs"], 4), pu(path, 4), pu(path * 5e3 / nd.S_BASE, 4),
                   kvar(var["from_grid"]["reactive_power"]), kvar(r["from_grid"]["reactive_power"]),
                   pu(v(row["voltage"]["3"])), f(v(row["cable_a_current"]), 1, "A"), f(100.0 * v(row["cable_a_loading"]), 0, "%")]
        self.assertEqual(answers, ["20.26 kvar", "67.44 A", "0.128 \u03a9", "1.75 kW", "41.75 kW", "40.00 kW", "0.9512 pu", "380.5 V", "380.0 V", "0.5 V",
                                   "0.9930 pu", "0.9955 pu", "0.0487 pu", "0.0024 pu", "15.31 kvar", "20.38 kvar", "0.945 pu", "76.4 A", "38 %"])
        # The answers as a reader recomputes them from the rounded numbers of the text.
        self.assertEqual(f(0.9512 * 400.0, 1, "V"), "380.5 V")
        self.assertEqual(pu(0.0487 * 0.05, 4), "0.0024 pu")
        self.assertAlmostEqual(var["buses"]["4"]["voltage"]["abs"] - r["buses"]["4"]["voltage"]["abs"], path * 0.05, delta=0.0003)
        for language in ("en", "zh-CN"):
            for string in answers:
                self.assertIn(string, self.text(language=language))

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["against_load"]
        self.assertEqual([v(row["load_power"]) for row in rows], list(lab.LOAD_STEPS))
        values = [f"{power / 1e3:.0f} kW" for power in lab.LOAD_STEPS]
        wanted = []
        for row, value in zip(rows, values):
            inside = row["within_band"]["3"]
            voltage, loss = pu(v(row["voltage"]["3"])), kw(row["loss"])
            wanted.append({"readouts": {"en": [voltage, loss, "bus 3 inside the band" if inside else "bus 3 below the band"],
                                        "zh-CN": [voltage, loss, "母线 3 在允许范围内" if inside else "母线 3 低于允许范围"]},
                           "drawn": [value, voltage, loss, f(v(row["cable_a_current"]), 1, "A"), f"{nd.CABLE_AMPACITY:.0f} A"]})
            # What a row says is what both solvers find for that load.
            other = ps_network.solve(ps_network.Case(load_power=v(row["load_power"])))
            self.assertAlmostEqual(v(row["voltage"]["3"]), abs(other["voltage"][3]), places=9)
            self.assertAlmostEqual(v(row["loss"]), other["loss"] * nd.S_BASE, places=4)
        self.frames_show("ps06-load", values, wanted)
        data = self.manifest("ps06-load")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "40 kW")
        self.assertEqual([step["number"] for step in data["steps"]], [power / 1e3 for power in lab.LOAD_STEPS])
        self.assertLessEqual(len(data["steps"]), 12)
        # Neighbouring frames differ visibly: bus 3 moves by more than 0.005 pu and the loss by more than 0.07 kW a step.
        v3 = [v(row["voltage"]["3"]) for row in rows]
        loss = [v(row["loss"]) for row in rows]
        self.assertTrue(all(a - b > 0.005 for a, b in zip(v3, v3[1:])), "two neighbouring frames differ too little to be seen")
        self.assertTrue(all(b - a > 70.0 for a, b in zip(loss, loss[1:])))
        # Nothing leaves the fixed axes of the frames.
        self.assertTrue(all(0.915 < v(row["voltage"][bus]) < 1.01 for row in rows for bus in "1234"))
        self.assertLess(max(loss), 5e3)

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"])
        r, cases = self.r, self.r["cases"]
        for name in ("ps06-solution.svg", "ps06-solution.zh-CN.narrow.svg"):
            for string in ("31.93 kW", "20.38 kvar", "1.000 pu", "0.989 pu", "0.951 pu", "0.993 pu", "67.4 A", "1.75 kW", "14.5 A", "0.04 kW", "0.14 kW",
                           "40 kW", "10 kW", "1.93 kW"):
                self.assertIn(string, strip(name), name)
        self.assertEqual(f(v(r["branches"]["2-4"]["current"]), 1, "A"), "14.5 A")
        for string in ("solve", "correct", "repeat until the mismatch is small", "from Y and V"):
            self.assertIn(string, strip("ps06-step.svg"))
        for string in ("求解", "修正", "雅可比矩阵"):
            self.assertIn(string, strip("ps06-step.zh-CN.narrow.svg"))
        for name, strings in (("ps06-convergence.svg", ("4 iterations", "63 sweeps", "4.0e" + MINUS + "1", "1.9e" + MINUS + "2")),
                              ("ps06-convergence.zh-CN.narrow.svg", ("4 次迭代", "63 轮"))):
            for string in strings:
                self.assertIn(string, strip(name), name)
        for name in ("ps06-balance.svg", "ps06-balance.zh-CN.narrow.svg"):
            for string in ("31.79 kW + 9.96 kW", "41.75 kW", "31.93 kW + 10.00 kW", "41.93 kW", "40.00 kW", "1.93 kW", "20.38 kvar", "19.37 kvar", "1.00 kvar"):
                self.assertIn(string, strip(name), name)
        self.assertEqual(f((v(r["from_grid"]["power"]) + 10e3) / 1e3, 2, "kW"), "41.93 kW")
        for name in ("ps06-cases.svg", "ps06-cases.zh-CN.narrow.svg"):
            for key in cases:
                for string in (pu(v(cases[key]["voltage"]["3"])), kw(cases[key]["from_grid"]["power"])):
                    self.assertIn(string, strip(name), name)
        self.assertEqual([kw(cases[key]["from_grid"]["power"]) for key in cases], ["31.93 kW", "31.83 kW", "41.97 kW", "1.75 kW"])
        # Every figure says that its data are assumed or that it is a calculation, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)

    def test_the_lesson_says_what_it_builds_on_and_what_is_varied(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("Every parameter is assumed", en)
        self.assertIn("所有参数都是假设值", zh)
        self.assertIn("is a variation of the design", en)
        self.assertIn("是对设计的一种变化", zh)
        for target in ("power-flow-problem-and-bus-admittance", "symmetrical-fault-currents", "../ac-power-networks/lines-and-cables",
                       "../machines-and-transformers/three-phase-transformer-connections", "../machines-and-transformers/synchronous-generator-in-the-network"):
            self.assertIn(f"]({target}.md)", en)
            self.assertIn(f"]({target}.zh-CN.md)", zh)
        # The Chinese edition links Chinese pages only.
        self.assertEqual(re.findall(r"\]\((?!https)[^)]*(?<!zh-CN)\.md\)", zh), [])
        self.assertTrue(en.rstrip().endswith("Next: [Three-phase faults and the short-circuit level](symmetrical-fault-currents.md)."))
        self.assertTrue(zh.rstrip().endswith("下一课：[三相短路与短路容量](symmetrical-fault-currents.zh-CN.md)。"))


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, "labs/power-systems/ps_power_flow.py", ["--tap", "3"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "numerical-simulation")
        self.assertTrue(all(result["checks"].values()))
        self.assertEqual(len(result["against_load"]), len(lab.LOAD_STEPS))
        for bad in (["--load-power", "nan"], ["--load-power", "-1"], ["--converter-power", "inf"], ["--generator", "-5"], ["--load-power", "400e3"]):
            failed = course.run_cli("labs/power-systems/ps_power_flow.py", *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)
        self.assertIn("does not converge", course.run_cli("labs/power-systems/ps_power_flow.py", "--load-power", "400e3").stderr)

    def test_the_cases_of_the_command_line(self):
        down = lab.analyse(tap=-1, sweep=False)
        self.assertNotIn("against_load", down)
        self.assertEqual(pu(down["buses"]["3"]["voltage"]["abs"]), "0.978 pu")
        on = lab.analyse(generator=30e3, sweep=False)
        self.assertEqual((on["buses"]["2"]["kind"], pu(on["buses"]["2"]["voltage"]["abs"])), ("PV", "1.000 pu"))


if __name__ == "__main__":
    unittest.main()
