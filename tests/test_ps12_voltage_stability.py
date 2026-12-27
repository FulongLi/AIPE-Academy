"""The lesson "Voltage stability: how much power a feeder can deliver" (Power Systems, lesson 12): every number taught
is computed by its lab from the running design, the statements the lesson makes about those numbers hold, the lab's
limit agrees with the point at which the shared power flow stops, every frame of the interactive figure shows what
the lab computes for its step, and the lab keeps its contract."""
import cmath
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f, v

import network_design as nd  # noqa: E402
import ps_lines  # noqa: E402
import ps_network  # noqa: E402
import ps_voltage_stability as lab  # noqa: E402
import ps12_voltage_stability as figures  # noqa: E402

DEGREE = "\u00b0"
LAB = "labs/power-systems/ps_voltage_stability.py"


def pc(value: float, digits: int = 1) -> str:
    return f(100.0 * value, digits, "%")


def kw(quantity: dict, digits: int = 1) -> str:
    return f(v(quantity) / 1e3, digits, "kW")


def kva(quantity: dict, digits: int = 1) -> str:
    return f(v(quantity) / 1e3, digits, "kVA")


class VoltageStability(course.LessonChecks, unittest.TestCase):
    SLUG = "voltage-stability-and-the-pv-curve"
    FOLDER = "curriculum/power-systems/dynamics-and-stability"
    MODULE = "ps.stability"
    FIGURES = figures
    INTERACTIVE = ("ps12-power-factor",)
    # The design: the load of 40 kW at a power factor of 0.9, the cable rated 200 A, the base of 100 kVA. The lesson's
    # own: a pure reactance at unity power factor (90 degrees), a load of 220 kW beyond the nose, and the first step
    # of the interactive figure, 0.80 lagging.
    GIVEN = ["40", "0.9", "200", "100", "90", "220", "0.80"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    @staticmethod
    def cable_alone() -> str:
        """The far-end voltage of the cable lesson: cable A alone behind a sending end at nominal voltage."""
        return f(ps_lines.far_end(nd.cable_impedance(nd.CABLE_A_LENGTH), nd.load()), 3, "pu")

    def rows(self) -> dict:
        return {v(row["signed_power_factor"]): row for row in self.r["against_power_factor"]}

    def quoted(self) -> list[str]:
        r = self.r
        s, op, top, b, flow = r["source"], r["operating_point"], r["limit"], r["binding"], r["power_flow"]
        rows = self.rows()
        return [
            f"{v(s['r']):.4f} + j{v(s['x']):.4f} pu", kva(s["short_circuit_power"], 0),
            f(v(op["upper"]), 3, "pu"), f(v(op["lower"]), 3, "pu"), self.cable_alone(),
            kw(top["power"]), f(v(top["voltage"]), 3, "pu"), kva(top["apparent"]), pc(v(top["share_of_short_circuit_power"])), f(v(top["times_the_load"]), 1),
            f(v(s["angle"]), 1) + DEGREE, f(v(r["load"]["angle"]), 1) + DEGREE,
            kw(rows[1.0]["limit"]), f(v(rows[1.0]["voltage"]), 3, "pu"), kw(rows[-0.95]["limit"]), f(v(rows[-0.95]["voltage"]), 3, "pu"),
            f(v(b["voltage_band"]["limit"]), 2, "pu"), kw(b["voltage_band"]["power"]), kw(b["transformer_current"]["power"]), kw(b["cable_current"]["power"]),
            f(v(b["transformer_current"]["limit"]), 1, "A"), f(v(top["current"]), 0, "A"),
            kw(flow["limit"]), pc(v(flow["gap"]), 2),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.LOAD_POWER, nd.LOAD_POWER_FACTOR, nd.CABLE_AMPACITY, nd.T1_RATING, nd.S_BASE, nd.VOLTAGE_BAND], [40e3, 0.9, 200.0, 100e3, 100e3, 0.05])
        i = self.r["inputs"]
        self.assertEqual([v(i["power"]), v(i["power_factor"]), i["leading"], v(i["compensation"]), i["varied_from_the_design"]], [40e3, 0.9, False, 0.0, False])
        self.assertTrue(lab.analyse(compensation=1.0)["inputs"]["varied_from_the_design"])
        # Eight steps from 0.8 lagging to 0.95 leading, the design value and unity among them.
        self.assertEqual(lab.POWER_FACTORS, (0.80, 0.85, 0.90, 0.95, 0.98, 1.00, -0.98, -0.95))
        self.assertIn(nd.LOAD_POWER_FACTOR, lab.POWER_FACTORS)
        source = (course.ROOT / LAB).read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|\(0\.80, 0\.85|list|\[)", source, flags=re.M), "a lab restates no parameter of the network")
        # The source is the path of a three-phase fault at bus 3: the grid, T1 and cable A in series.
        z = nd.grid_impedance() + nd.transformer_impedance() + nd.cable_impedance(nd.CABLE_A_LENGTH)
        s = self.r["source"]
        self.assertAlmostEqual(complex(s["impedance"]["re"], s["impedance"]["im"]), z, places=15)
        self.assertEqual(nd.thevenin(3), z)
        self.assertAlmostEqual(v(s["short_circuit_power"]), nd.fault_level(3), places=6)
        self.assertIn("left out", " ".join(self.r["limitations"]))

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        r = self.r
        self.assertEqual(f"{v(r['source']['r']):.2f} + j{v(r['source']['x']):.4f} pu", "0.09 + j0.0637 pu")   # "behind 0.09 + j0.0637 pu"
        self.assertEqual(kw(r["limit"]["power"], 0), "205 kW")                    # "the limit is about 205 kW"
        self.assertEqual(f(v(r["limit"]["voltage"]), 2, "pu"), "0.50 pu")          # "at a voltage near 0.50 pu"
        self.assertEqual(f(v(r["limit"]["times_the_load"]), 0), "5")               # "five times the load"
        self.assertEqual(f(v(r["source"]["short_circuit_power"]) / 1e6, 3, "MVA"), "0.907 MVA")
        # "far more than the cable and T1 may carry: the current rating and the voltage band bind first"
        b = r["binding"]
        self.assertEqual(b["order"], ["voltage_band", "transformer_current", "cable_current"])
        for name in b["order"]:
            self.assertTrue(b[name]["before_the_nose"])
            self.assertLess(v(b[name]["power"]), 0.6 * v(r["limit"]["power"]))
        self.assertGreater(v(r["limit"]["current"]), 3.0 * nd.CABLE_AMPACITY)

    # ---- the statements the lesson makes
    def test_statements_of_the_lesson(self):
        r = self.r
        z, s = nd.thevenin(3), nd.load()
        op, top = r["operating_point"], r["limit"]
        # The quadratic in the square of the voltage, and E = V + z I for each of its two solutions.
        along = z.real * s.real + z.imag * s.imag
        for voltage in (v(op["upper"]), v(op["lower"])):
            self.assertAlmostEqual(voltage ** 4 - (1.0 - 2.0 * along) * voltage ** 2 + abs(z) ** 2 * abs(s) ** 2, 0.0, places=12)
            self.assertAlmostEqual(abs(voltage + z * (s / voltage).conjugate()), 1.0, places=12)
            across = z.imag * s.real - z.real * s.imag
            self.assertAlmostEqual((voltage + along / voltage) ** 2 + (across / voltage) ** 2, 1.0, places=12)
        # The upper solution is the far-end voltage by the formula of the cable lesson, for the whole path. That lesson
        # had cable A alone and found 0.963 pu; with the grid and T1 in the path as well it is lower.
        self.assertAlmostEqual(v(op["upper"]), ps_lines.far_end(z, s), places=12)
        self.assertEqual(self.cable_alone(), "0.963 pu")
        self.assertLess(v(op["upper"]), ps_lines.far_end(nd.cable_impedance(nd.CABLE_A_LENGTH), nd.load()))
        self.assertGreater(abs(z), abs(nd.cable_impedance(nd.CABLE_A_LENGTH)))
        self.assertIn("0.963 pu", (course.ROOT / "curriculum/power-systems/ac-power-networks/lines-and-cables.md").read_text(encoding="utf-8"))
        # "A leading load can take more" than half the short-circuit power behind a pure reactance: at 0.95 leading, 68 %.
        phi = -math.acos(0.95)
        self.assertGreater(1.0 / (2.0 * (1.0 + math.cos(math.pi / 2.0 - phi))), 0.6)
        for language, phrase in (("en", "a leading load can take more"), ("zh-CN", "超前的负载还能更多")):
            self.assertIn(phrase, self.text(language=language))
        self.assertNotRegex(self.text(language="zh-CN"), "压降(?!落)")
        # The nose: S_max = S_sc / (2 (1 + cos(theta - phi))) and V = E / (2 cos((theta - phi) / 2)).
        theta, phi = cmath.phase(z), math.acos(0.9)
        self.assertAlmostEqual(v(top["apparent"]), nd.fault_level(3) / (2.0 * (1.0 + math.cos(theta - phi))), places=6)
        self.assertAlmostEqual(v(top["voltage"]), 1.0 / (2.0 * math.cos((theta - phi) / 2.0)), places=12)
        self.assertAlmostEqual(v(top["power"]), 0.9 * v(top["apparent"]), places=6)
        self.assertAlmostEqual(v(r["source"]["angle"]) - v(r["load"]["angle"]), v(top["angle_between"]), places=12)
        # Just below the nose two solutions, just above it none; at the nose the load impedance has the magnitude of z.
        p = v(top["power"]) / nd.S_BASE
        self.assertEqual(len(lab.voltages(z, lab.demand(p * 0.999, phi))), 2)
        self.assertEqual(lab.voltages(z, lab.demand(p * 1.001, phi)), ())
        self.assertAlmostEqual(v(top["voltage"]) ** 2 / (v(top["apparent"]) / nd.S_BASE), abs(z), places=12)
        with self.assertRaises(ValueError):
            ps_lines.far_end(z, lab.demand(p * 1.001, phi))
        # A pure reactance at unity power factor: half the short-circuit power, at 90 degrees between the impedances.
        half = r["reactive_source"]
        self.assertAlmostEqual(v(half["share_of_short_circuit_power"]), 0.5, places=12)
        self.assertAlmostEqual(v(half["limit"]), 0.5 * nd.fault_level(3), places=6)
        self.assertIn("a variation", half["note"])
        # "lie close together": the share here is about a quarter, the smallest a path can have.
        self.assertAlmostEqual(v(top["share_of_short_circuit_power"]), 0.25, delta=0.005)
        # Reactive support: the limit and its voltage rise from lagging to leading; "the gain is modest".
        rows = r["against_power_factor"]
        limits, volts = [v(row["limit"]) for row in rows], [v(row["voltage"]) for row in rows]
        self.assertEqual(limits, sorted(limits))
        self.assertEqual(volts, sorted(volts))
        self.assertLess(v(self.rows()[1.0]["limit"]), 1.25 * v(top["power"]))
        self.assertGreater(z.real, z.imag)                                         # "more resistance than reactance"
        full = lab.analyse(compensation=1.0)
        self.assertAlmostEqual(v(full["limit"]["power"]), v(self.rows()[1.0]["limit"]), places=6)
        self.assertEqual(full["load"]["sense"], "unity")
        # What binds first: the band below the load itself, T1 at its rated current, the cable at its rating.
        b = r["binding"]
        self.assertLess(v(b["voltage_band"]["power"]), nd.LOAD_POWER)
        self.assertFalse(op["within_band"])
        self.assertAlmostEqual(v(b["voltage_band"]["voltage"]), 0.95, places=9)
        self.assertAlmostEqual(v(b["transformer_current"]["limit"]), nd.T1_RATING / (math.sqrt(3.0) * nd.V_BASE_LV), places=9)
        self.assertAlmostEqual(v(b["transformer_current"]["current"]), v(b["transformer_current"]["limit"]), places=6)
        self.assertAlmostEqual(v(b["cable_current"]["current"]), nd.CABLE_AMPACITY, places=6)
        # In the base case of the power flow, with the converter, bus 3 is inside the band.
        self.assertGreater(abs(ps_network.solve()["voltage"][3]), 0.95)
        # A load of constant impedance crosses the curve once, wherever it lies.
        for ratio in figures.IMPEDANCE_RATIOS + (100.0, 0.01):
            power, voltage = lab.impedance_load(z, ratio, phi)
            load = lab.demand(power, phi)
            self.assertAlmostEqual(voltage ** 4 - (1.0 - 2.0 * (z.real * load.real + z.imag * load.imag)) * voltage ** 2 + abs(z) ** 2 * abs(load) ** 2, 0.0, places=12)
            self.assertAlmostEqual(abs(voltage + z * (load / voltage).conjugate()), 1.0, places=12)

    def test_the_power_flow_stops_where_the_lab_says(self):
        flow = self.r["power_flow"]
        path = nd.transformer_impedance() + nd.cable_impedance(nd.CABLE_A_LENGTH)
        self.assertAlmostEqual(complex(flow["impedance"]["re"], flow["impedance"]["im"]), path, places=15)
        self.assertEqual(f"{path.real:.4f} + j{path.imag:.4f} pu", "0.0900 + j0.0587 pu")
        limit = v(flow["limit"])
        # Below the limit the shared solver finds the upper solution; beyond it, it says that it does not converge.
        for share in (0.2, 0.6, 0.95):
            solved = ps_network.solve(ps_network.Case(load_power=share * limit, converter_power=0.0))
            mine = lab.voltages(path, lab.demand(share * limit / nd.S_BASE, math.acos(0.9)))[0]
            self.assertAlmostEqual(abs(solved["voltage"][3]), mine, places=8)
        with self.assertRaisesRegex(ValueError, "does not converge"):
            ps_network.solve(ps_network.Case(load_power=1.002 * limit, converter_power=0.0))
        with self.assertRaisesRegex(ValueError, "does not converge"):
            ps_network.solve(ps_network.Case(load_power=figures.BEYOND, converter_power=0.0))
        self.assertLess(v(flow["largest_solved"]), limit)
        self.assertLess(v(flow["gap"]), 1e-3)
        self.assertGreater(limit, v(self.r["limit"]["power"]))                    # without the reactance of the grid the limit is higher

    def test_try_it_and_answers(self):
        # Prediction: 220 kW is beyond the nose and the lab refuses it, naming the limit; with the reactive power supplied it is delivered.
        with self.assertRaisesRegex(ValueError, "cannot deliver that power: its limit at this power factor is 205.4 kW"):
            lab.analyse(power=220e3)
        supported = lab.analyse(power=220e3, compensation=1.0)
        self.assertEqual(f(v(supported["operating_point"]["upper"]), 3, "pu"), "0.694 pu")
        self.assertGreater(figures.BEYOND, v(self.r["limit"]["power"]))
        self.assertEqual(figures.BEYOND, 220e3)
        # Answers.
        r = self.r
        one = lab.nose(complex(0.0, nd.S_BASE / 2e6), 0.0)
        bus2 = lab.nose(nd.thevenin(2), lab.angle(0.9))
        op = r["operating_point"]
        answers = [f(one["p"] * nd.S_BASE / 1e3, 0, "kW"), f(one["v"], 3, "pu"),
                   f(v(op["current_lower"]), 0, "A"), f(v(op["current_upper"]), 1, "A"), f(v(op["current_lower"]) / v(op["current_upper"]), 0) + " ",
                   f(math.degrees(cmath.phase(nd.thevenin(2))), 1) + DEGREE, f(bus2["s"] * nd.S_BASE / 1e3, 1, "kVA"), pc(bus2["s"] * abs(nd.thevenin(2))),
                   f(bus2["p"] * nd.S_BASE / 1e3, 1, "kW"), f(bus2["v"], 3, "pu"),
                   f(100.0 * (v(self.rows()[1.0]["limit"]) / v(r["limit"]["power"]) - 1.0), 0, "%"),
                   f"{r['power_flow']['impedance']['re']:.4f} + j{r['power_flow']['impedance']['im']:.4f} pu", kw(r["power_flow"]["limit"])]
        self.assertEqual(answers, ["1000 kW", "0.707 pu", "1242 A", "67.6 A", "18 ", "77.1°", "685.7 kVA", "30.8 %", "617.1 kW", "0.555 pu", "22 %",
                                   "0.0900 + j0.0587 pu", "210.2 kW"])
        self.assertEqual(f"{nd.thevenin(2).real:.4f} + j{nd.thevenin(2).imag:.4f} pu", "0.0100 + j0.0437 pu")
        self.assertEqual(f(nd.fault_level(2) / 1e6, 3, "MVA"), "2.229 MVA")
        self.assertAlmostEqual(1.0 / abs(complex(0.0, nd.S_BASE / 2e6)) * nd.S_BASE, 2e6, places=6)
        for language in ("en", "zh-CN"):
            answer = self.text(language=language).split("<details>")[1]
            for string in answers + ["0.0100 + j0.0437 pu", "2.229 MVA", "205.4 kW", "249.7 kW"]:
                self.assertIn(string, self.text(language=language) if "MVA" in string or "0.0100" in string else answer, string)

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["against_power_factor"]
        values = ["0.80 lagging", "0.85 lagging", "0.90 lagging", "0.95 lagging", "0.98 lagging", "1.00", "0.98 leading", "0.95 leading"]
        z = nd.thevenin(3)
        wanted = []
        for row, value in zip(rows, values):
            numbers = [kw(row["limit"]), f(v(row["voltage"]), 3, "pu"), pc(v(row["share_of_short_circuit_power"]))]
            wanted.append({"readouts": {"en": numbers, "zh-CN": numbers}, "drawn": numbers + [kva(row["apparent"]), value.split()[0]]})
            self.assertTrue(all(len(number) <= 24 for number in numbers))
            # What a row says is the nose of the quadratic at that power factor.
            phi = lab.angle(v(row["signed_power_factor"]))
            self.assertAlmostEqual(math.cos(phi), v(row["power_factor"]), places=12)
            self.assertEqual(row["sense"], value.split()[1] if " " in value else "unity")
            p = v(row["limit"]) / nd.S_BASE
            both = lab.voltages(z, lab.demand(p * (1.0 - 1e-9), phi))
            self.assertEqual(len(both), 2)
            self.assertAlmostEqual(both[0], v(row["voltage"]), places=4)
            self.assertAlmostEqual(both[1], v(row["voltage"]), places=4)
            self.assertEqual(lab.voltages(z, lab.demand(p * (1.0 + 1e-9), phi)), ())
            self.assertAlmostEqual(v(row["share_of_short_circuit_power"]), v(row["apparent"]) / nd.fault_level(3), places=12)
        self.frames_show("ps12-power-factor", values, wanted)
        data = self.manifest("ps12-power-factor")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "0.90 lagging")
        self.assertEqual(data["steps"][5]["value"]["zh-CN"], "1.00")
        self.assertEqual(data["steps"][-1]["value"]["zh-CN"], "0.95 超前")
        self.assertEqual(len(data["steps"]), 8)
        numbers = [step["number"] for step in data["steps"]]
        self.assertEqual(numbers, sorted(numbers))
        # Neighbouring frames differ visibly: the nose moves by at least 5 kW, which is more than 6 canvas units of the plot.
        limits = [v(row["limit"]) / 1e3 for row in rows]
        self.assertTrue(all(b - a > 5.0 for a, b in zip(limits, limits[1:])), limits)
        # Every curve stays inside the fixed axes, and the plain figure is the frame of the default step.
        for step in lab.POWER_FACTORS:
            self.assertLess(max(x for x, _ in figures.points(step)), 300.0)
            self.assertLess(max(y for _, y in figures.points(step)), 1.1)
        self.assertEqual(figures.fig_power_factor().render(), figures.fig_power_factor(nd.LOAD_POWER_FACTOR).render())

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"])
        r = self.r
        op, top, b = r["operating_point"], r["limit"], r["binding"]
        for name in ("ps12-circuit.svg", "ps12-circuit.zh-CN.narrow.svg"):
            for string in ("0.0900 + j0.0637 pu", "907 kVA", "0.1103 pu", "1 pu"):
                self.assertIn(string, strip(name), name)
        for name in ("ps12-curve.svg", "ps12-curve.zh-CN.narrow.svg"):
            for string in (f(v(op["upper"]), 3, "pu"), f(v(op["lower"]), 3, "pu"), f"{kw(top['power'])}, {f(v(top['voltage']), 3, 'pu')}", "67.6 A", "1242 A"):
                self.assertIn(string, strip(name), name)
        for name in ("ps12-limit.svg", "ps12-limit.zh-CN.narrow.svg"):
            for string in ("907 kVA", "453 kW (50 %)", "249.7 kW (27.5 %)", "205.4 kW (228.2 kVA: 25.2 %)", "40 kW"):
                self.assertIn(string, strip(name), name)
        for name in ("ps12-binding.svg", "ps12-binding.zh-CN.narrow.svg"):
            for string in (kw(b["voltage_band"]["power"]), kw(b["transformer_current"]["power"]), kw(b["cable_current"]["power"]), kw(top["power"]),
                           "144.3 A", "200 A", "657 A", "0.95 pu"):
                self.assertIn(string, strip(name), name)
        crossings = [lab.impedance_load(nd.thevenin(3), ratio, math.acos(0.9)) for ratio in figures.IMPEDANCE_RATIOS]
        self.assertAlmostEqual(crossings[1][0] * nd.S_BASE, v(top["power"]), places=6)      # the matched load sits on the nose
        self.assertGreater(crossings[0][1], v(top["voltage"]))                               # one on the upper branch
        self.assertLess(crossings[2][1], v(top["voltage"]))                                  # one on the lower branch
        for name in ("ps12-load.svg", "ps12-load.zh-CN.narrow.svg"):
            for string in ["40 kW", "220 kW"] + [f(p * nd.S_BASE / 1e3, 0, "kW") for p, _ in crossings] + [f(voltage, 3, "pu") for _, voltage in crossings]:
                self.assertIn(string, strip(name), name)
        for name in ("ps12-limit.svg", "ps12-load.svg"):
            self.assertRegex(re.sub(r"\s+", " ", strip(name)), r"variations?, not part of the design", name)
        # Every figure says that its data are assumed or that it is a calculation, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)

    def test_the_lesson_says_what_is_assumed(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("Every value is assumed", en)
        self.assertIn("全部数值都是假设值", zh)
        self.assertIn("which is assumed and no standard's", en)
        self.assertIn("这是假设值，不取自任何标准", zh)
        self.assertIn("a variation made in the lab, not part of the design", en)
        self.assertIn("不属于课程设计", zh)
        self.assertIn("The converter at bus 4 and cable B are left out", en)
        self.assertIn("母线 4 的变换器和电缆 B 没有计入", zh)
        # The terms of the plan.
        for term in ("馈线", "短路容量", "电压允许范围", "潮流", "变换器", "分接开关"):
            self.assertIn(term, zh)
        # The lessons this one builds on and its neighbours are linked, each edition to its own language.
        for language, tail in (("en", ".md"), ("zh-CN", ".zh-CN.md")):
            text = self.text(language=language)
            for target in ("../network-analysis/symmetrical-fault-currents", "../ac-power-networks/lines-and-cables", "../network-analysis/newton-raphson-power-flow",
                           "swing-equation-and-equal-area-criterion", "frequency-control-and-droop"):
                self.assertIn(f"]({target}{tail})", text)
                if target.startswith(".."):
                    self.assertTrue((course.ROOT / self.FOLDER / f"{target}{tail}").resolve().is_file(), target)
        self.assertIn("MIT 6.691 — Seminar in Electric Power Systems (Spring 2006), https://ocw.mit.edu/courses/6-691-seminar-in-electric-power-systems-spring-2006/", en)
        self.assertIn("MIT 6.691 — Seminar in Electric Power Systems (Spring 2006), https://ocw.mit.edu/courses/6-691-seminar-in-electric-power-systems-spring-2006/", zh)


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, LAB, ["--power", "220e3"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "analytical-example")
        for bad in (["--power", "0"], ["--power", "nan"], ["--power-factor", "1.2"], ["--power-factor", "0.2"], ["--compensation", "-1"],
                    ["--compensation", "3"], ["--power", "300e3", "--compensation", "1"]):
            failed = course.run_cli(LAB, *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)
        done = course.run_cli(LAB, "--power", "220e3", "--compensation", "1")
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_limiting_cases(self):
        # No impedance to speak of: the voltage stays at the source. No load to speak of: the upper solution is the source.
        self.assertAlmostEqual(lab.voltages(complex(1e-9, 1e-9), nd.load())[0], 1.0, places=8)
        self.assertAlmostEqual(lab.voltages(nd.thevenin(3), complex(1e-9, 0.0))[0], 1.0, places=8)
        # Source and load of the same angle: a quarter of the short-circuit power at half the voltage.
        z = nd.thevenin(3)
        same = lab.nose(z, cmath.phase(z))
        self.assertAlmostEqual(same["s"] * abs(z), 0.25, places=12)
        self.assertAlmostEqual(same["v"], 0.5, places=12)
        # Leading by flag and by compensation agree: twice the reactive power of the load supplied mirrors the angle.
        mirrored = lab.analyse(compensation=2.0)
        flagged = lab.analyse(leading=True)
        self.assertAlmostEqual(v(mirrored["limit"]["power"]), v(flagged["limit"]["power"]), places=6)
        self.assertEqual(flagged["load"]["sense"], "leading")
        # The curve runs from no load along the upper solutions to the nose and back to zero voltage.
        points = lab.curve(z, lab.angle(0.9))
        self.assertEqual(points[0], (0.0, 1.0))
        self.assertEqual(points[-1], (0.0, 0.0))
        self.assertAlmostEqual(max(p for p, _ in points) * nd.S_BASE, v(lab.analyse()["limit"]["power"]), places=6)
        self.assertTrue(course.no_nan(lab.analyse()))


if __name__ == "__main__":
    unittest.main()
