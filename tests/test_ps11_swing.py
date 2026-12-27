"""The lesson "The swing equation and the equal-area criterion" (Power Systems, lesson 11): every number taught is
computed by its lab from the running design, the statements the lesson makes about those numbers hold, the stepped
swing agrees with the criterion, every frame of the interactive figure shows what the lab computes for its step, and
the lab keeps its contract."""
import cmath
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import MINUS, f, v

import network_design as nd  # noqa: E402
import ps_protection  # noqa: E402
import ps_swing as lab  # noqa: E402
import ps11_swing as figures  # noqa: E402

DEGREE = "\u00b0"
AREA = "pu\u00b7rad"


def deg(value: float, digits: int = 1) -> str:
    return f(value, digits) + DEGREE


def current(quantity: dict) -> str:
    return f"{quantity['re']:.2f} {MINUS} j{abs(quantity['im']):.2f} pu"


class SwingEquation(course.LessonChecks, unittest.TestCase):
    SLUG = "swing-equation-and-equal-area-criterion"
    FOLDER = "curriculum/power-systems/dynamics-and-stability"
    MODULE = "ps.stability"
    FIGURES = figures
    INTERACTIVE = ("ps11-clearing",)
    # The design: 48 kW at a power factor of 0.8 on the common base of 100 kVA, at 50 Hz.
    GIVEN = ["48", "0.8", "100", "50"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()
        cls.half = lab.analyse(power=24e3, sweep=False)
        cls.heavy = lab.analyse(inertia_constant=2.0, sweep=False)
        # The incomer relay of the overcurrent lesson at a three-phase fault at bus 2, with the settings of that lesson.
        cls.incomer = ps_protection.analyse(sweep=False)["checks_at"]["largest"]

    def row(self, clearing_time: float) -> dict:
        return next(row for row in self.r["against_clearing_time"] if v(row["clearing_time"]) == clearing_time)

    def quoted(self) -> list[str]:
        r = self.r
        m, b, c, s = r["model"], r["before_fault"], r["criterion"], r["simulation"]
        shown = self.row(figures.default_clearing_time())
        return [
            f(v(m["x_machine"]), 4, "pu"), f(v(m["x_transformer"]), 4, "pu"), f(v(m["x_grid"]), 3, "pu"), f(v(m["x_total"]), 4, "pu"),
            current(b["current"]), f(b["emf"]["abs"], 3, "pu"), f(b["source"]["abs"], 3, "pu"),
            f(v(m["mechanical_power"]), 2, "pu"), f(v(m["kinetic_energy"]) / 1e3, 0, "kJ"), f(v(m["inertia_constant_common_base"]), 1, "s"),
            deg(v(b["power_angle"])), deg(v(c["angle_of_no_return"])), f(v(b["largest_power"]), 3, "pu"),
            f(v(b["swing_frequency"]), 2, "Hz"), f(v(b["swing_period"]), 3, "s"),
            deg(v(c["critical_angle"])), f(v(c["accelerating_area"]), 3, AREA), f(v(c["critical_time"]), 3, "s"),
            f(v(s["just_below"]["clearing_time"]), 3, "s"), f(v(s["just_above"]["clearing_time"]), 3, "s"),
            f(v(shown["clearing_time"]), 3, "s"), deg(v(shown["clearing_angle"])), deg(v(shown["largest_angle"])),
            f(v(self.incomer["incomer_time"]), 3, "s"),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.G_RATING * nd.G_POWER_FACTOR, nd.G_POWER_FACTOR, nd.S_BASE, nd.FREQUENCY, nd.G_INERTIA_CONSTANT, nd.G_XD_TRANSIENT],
                         [48e3, 0.8, 100e3, 50.0, 1.0, 0.25])
        self.assertEqual(v(self.r["inputs"]["power"]), 48e3)
        self.assertEqual((lab.CLEARING_TIMES[0], lab.CLEARING_TIMES[-1], len(lab.CLEARING_TIMES)), (0.05, 0.3, 11))
        self.assertTrue(all(math.isclose(b - a, 0.025) for a, b in zip(lab.CLEARING_TIMES, lab.CLEARING_TIMES[1:])))
        source = (course.ROOT / "labs/power-systems/ps_swing.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|\(0\.05, |list|\[)", source, flags=re.M), "a lab restates no parameter of the network")
        m = self.r["model"]
        self.assertAlmostEqual(v(m["x_machine"]), nd.generator_reactance(nd.G_XD_TRANSIENT), places=12)
        self.assertAlmostEqual(v(m["x_transformer"]), nd.transformer_impedance().imag, places=12)
        self.assertAlmostEqual(v(m["x_grid"]), nd.grid_impedance().imag, places=12)
        self.assertAlmostEqual(v(m["inertia_constant_common_base"]), nd.G_INERTIA_CONSTANT * nd.G_RATING / nd.S_BASE, places=12)

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        b, c = self.r["before_fault"], self.r["criterion"]
        # "a power angle near 11 degrees before the fault, a critical angle near 117 degrees and a critical clearing time near 0.17 s"
        self.assertEqual((f(v(b["power_angle"]), 0), f(v(c["critical_angle"]), 0), f(v(c["critical_time"]), 2, "s")), ("11", "117", "0.17 s"))
        self.assertEqual((deg(v(b["power_angle"])), deg(v(c["critical_angle"])), f(v(c["critical_time"]), 3, "s")), ("11.1" + DEGREE, "116.8" + DEGREE, "0.171 s"))

    # ---- the statements the lesson makes
    def test_the_operating_point_gives_the_two_voltages(self):
        b, m = self.r["before_fault"], self.r["model"]
        # 48 kW at a power factor of 0.8 lagging at bus 2, which stands at 1 pu: the current, and the voltage on either side.
        i = complex(0.48, -0.36)
        self.assertAlmostEqual(complex(b["current"]["re"], b["current"]["im"]), i, places=12)
        emf = 1.0 + 1j * v(m["x_machine"]) * i
        source = 1.0 - 1j * (v(m["x_transformer"]) + v(m["x_grid"])) * i
        self.assertAlmostEqual(b["emf"]["abs"], abs(emf), places=12)
        self.assertAlmostEqual(b["source"]["abs"], abs(source), places=12)
        self.assertAlmostEqual(math.radians(v(b["power_angle"])), cmath.phase(emf) - cmath.phase(source), places=12)
        self.assertAlmostEqual(v(m["x_total"]), v(m["x_machine"]) + v(m["x_transformer"]) + v(m["x_grid"]), places=12)
        # The power-angle relation returns the 0.48 pu, and the two powers balance again at 180 degrees less the steady angle.
        self.assertAlmostEqual(v(b["largest_power"]), abs(emf) * abs(source) / v(m["x_total"]), places=12)
        self.assertAlmostEqual(v(b["largest_power"]) * math.sin(math.radians(v(b["power_angle"]))), 0.48, places=12)
        self.assertAlmostEqual(v(self.r["criterion"]["angle_of_no_return"]), 180.0 - v(b["power_angle"]), places=9)
        # "G holds 60 kJ, so H is 0.6 s on 100 kVA."
        self.assertAlmostEqual(v(m["kinetic_energy"]), nd.G_INERTIA_CONSTANT * nd.G_RATING, places=6)
        self.assertAlmostEqual(v(m["kinetic_energy"]) / nd.S_BASE, v(m["inertia_constant_common_base"]), places=12)

    def test_small_swings(self):
        b, m, small = self.r["before_fault"], self.r["model"], self.r["simulation"]["small_swing"]
        omega, h = 2.0 * math.pi * 50.0, v(m["inertia_constant_common_base"])
        slope = v(b["largest_power"]) * math.cos(math.radians(v(b["power_angle"])))
        self.assertAlmostEqual(v(b["swing_frequency"]), math.sqrt(omega * slope / (2.0 * h)) / (2.0 * math.pi), places=12)
        self.assertAlmostEqual(v(b["swing_period"]) * v(b["swing_frequency"]), 1.0, places=12)
        # Stepped in time, a swing of a few degrees has the period of the formula to a tenth of a per cent.
        self.assertLess(v(small["offset"]), 10.0)
        self.assertAlmostEqual(v(small["period"]) / v(b["swing_period"]), 1.0, delta=1e-3)
        # No damping: after three periods the swing is as large as at the start.
        machine = lab.machine()
        start = machine.delta0 + math.radians(v(small["offset"]))
        points = machine.swing(0.0, 3.2 * v(b["swing_period"]), 1e-3, start=start)
        self.assertAlmostEqual(max(delta for t, delta, _ in points if t > 2.5 * v(b["swing_period"])), start, delta=math.radians(0.01))

    def test_the_equal_area_criterion(self):
        b, c, m = self.r["before_fault"], self.r["criterion"], self.r["model"]
        d0, dcr, pm, pmax = math.radians(v(b["power_angle"])), math.radians(v(c["critical_angle"])), v(m["mechanical_power"]), v(b["largest_power"])
        # The formula of the lesson, and the two areas by hand.
        self.assertAlmostEqual(math.cos(dcr), (math.pi - 2.0 * d0) * math.sin(d0) - math.cos(d0), places=12)
        self.assertAlmostEqual(v(c["accelerating_area"]), pm * (dcr - d0), places=12)
        braking = pmax * (math.cos(dcr) - math.cos(math.pi - d0)) - pm * (math.pi - d0 - dcr)
        self.assertAlmostEqual(v(c["decelerating_area"]), braking, places=12)
        self.assertAlmostEqual(v(c["accelerating_area"]), v(c["decelerating_area"]), places=9)
        omega, h = 2.0 * math.pi * 50.0, v(m["inertia_constant_common_base"])
        self.assertAlmostEqual(v(c["critical_time"]), math.sqrt(4.0 * h * (dcr - d0) / (omega * pm)), places=12)
        # During the fault the angle accelerates with omega_0 P_m / (2 H): 7200 degrees per second squared.
        self.assertAlmostEqual(v(m["acceleration_during_fault"]), math.degrees(omega * pm / (2.0 * h)), places=6)
        self.assertEqual(f(v(m["acceleration_during_fault"]), 0), "7200")

    def test_time_graded_protection_is_too_slow(self):
        c, incomer = self.r["criterion"], self.incomer
        # "The incomer relay needs 0.223 s for a fault at bus 2": longer than the critical 0.171 s of G at 48 kW.
        self.assertIn("bus 2", incomer["fault"])
        self.assertTrue(incomer["incomer_operates"])
        self.assertEqual((f(v(incomer["incomer_time"]), 3, "s"), f(v(c["critical_time"]), 3, "s")), ("0.223 s", "0.171 s"))
        self.assertGreater(v(incomer["incomer_time"]), v(c["critical_time"]))
        # "With those settings the set would fall out of step": stepped in time, a fault of that length loses the machine.
        case = lab.analyse(clearing_time=v(incomer["incomer_time"]), sweep=False)["case"]
        self.assertFalse(case["stable"] or case["simulation"]["stable"])
        for language, phrase in (("en", "too slow"), ("zh-CN", "太慢")):
            self.assertIn("0.223 s", self.text(language=language))
            self.assertIn(phrase, self.text(language=language))
        # The stiff source follows from holding bus 2 at 1 pu and is not 1 pu itself.
        self.assertLess(self.r["before_fault"]["source"]["abs"], 0.99)
        self.assertEqual(v(self.r["inputs"]["terminal_voltage"]), 1.0)

    def test_the_simulation_agrees_with_the_criterion(self):
        s, c = self.r["simulation"], self.r["criterion"]
        self.assertIn("midpoint", s["method"])
        self.assertEqual((v(s["step"]), s["damping"]), (1e-3, "none"))
        # Stable just below the critical time, lost just above it; the two instants are one millisecond apart.
        self.assertTrue(s["just_below"]["stable"])
        self.assertFalse(s["just_above"]["stable"])
        self.assertLess(v(s["just_below"]["clearing_time"]), v(c["critical_time"]))
        self.assertGreater(v(s["just_above"]["clearing_time"]), v(c["critical_time"]))
        self.assertAlmostEqual(v(s["just_above"]["clearing_time"]) - v(s["just_below"]["clearing_time"]), 1e-3, places=9)
        self.assertLess(abs(v(s["difference_from_criterion"])), 1e-5)
        # A step half as long finds the same critical time: the step is short enough.
        self.assertAlmostEqual(v(lab.analyse(step=5e-4, sweep=False)["simulation"]["critical_time"]), v(s["critical_time"]), delta=1e-5)
        # Row by row: the verdict, the angle at clearing and the largest angle of the swing.
        for row in self.r["against_clearing_time"]:
            self.assertEqual(row["stable"], row["simulation"]["stable"])
            self.assertEqual(row["stable"], v(row["clearing_time"]) < v(c["critical_time"]))
            self.assertAlmostEqual(v(row["clearing_angle"]), v(row["simulation"]["clearing_angle"]), places=6)
            if row["stable"]:
                self.assertAlmostEqual(v(row["largest_angle"]), v(row["simulation"]["largest_angle"]), delta=0.01)
                self.assertGreater(v(row["decelerating_area_available"]), v(row["accelerating_area"]))
            else:
                self.assertLess(v(row["decelerating_area_available"]), v(row["accelerating_area"]))
        self.assertTrue(all(self.r["checks"].values()))
        # The stepped swing of the default frame turns at the two angles the areas give, again and again.
        shown = self.row(figures.default_clearing_time())
        angles = [math.degrees(delta) for _, delta, _ in lab.machine().swing(v(shown["clearing_time"]), 1.0, 1e-3)]
        self.assertAlmostEqual(max(angles), v(shown["largest_angle"]), delta=0.05)
        self.assertAlmostEqual(min(angles), v(shown["smallest_angle"]), delta=0.05)

    def test_try_it_and_answers(self):
        half, heavy, r = self.half, self.heavy, self.r
        # Prediction: half the power does not double the critical clearing time.
        ratio = v(half["criterion"]["critical_time"]) / v(r["criterion"]["critical_time"])
        self.assertGreater(ratio, 1.4)
        self.assertLess(ratio, 1.7)
        # The second command of "Try it" reports a stable case close to the limit.
        case = lab.analyse(clearing_time=0.16, sweep=False)["case"]
        self.assertTrue(case["stable"] and case["simulation"]["stable"])
        b = half["before_fault"]
        row = self.row(0.1)
        growth = 0.5 * v(r["model"]["acceleration_during_fault"]) * 0.1 ** 2
        self.assertAlmostEqual(v(r["before_fault"]["power_angle"]) + growth, v(row["clearing_angle"]), places=9)
        # Answer 2 gives the equation its turning point solves: P_m (d_m - d_0) = P_max (cos d_c - cos d_m).
        machine = lab.machine()
        turn, cleared = math.radians(v(row["largest_angle"])), math.radians(v(row["clearing_angle"]))
        self.assertAlmostEqual(machine.pm * (turn - machine.delta0), machine.pmax * (math.cos(cleared) - math.cos(turn)), places=9)
        for language in ("en", "zh-CN"):
            self.assertIn("$$P_m(\\delta_m - \\delta_0)$$ $${} = P_{max}(\\cos\\delta_c - \\cos\\delta_m)$$", self.text(language=language))
        answers = [
            # 1: 24 kW at the same power factor.
            current(b["current"]), f(b["emf"]["abs"], 3, "pu"), f(b["source"]["abs"], 3, "pu"), f(v(b["largest_power"]), 3, "pu"),
            deg(v(b["power_angle"])), deg(v(half["criterion"]["critical_angle"])), f(v(half["criterion"]["critical_time"]), 3, "s"),
            # 2: cleared after 0.100 s.
            f(v(r["model"]["acceleration_during_fault"]), 0) + DEGREE + "/s\u00b2", f(v(row["clearing_time"]), 3, "s"), deg(growth), deg(v(row["clearing_angle"])),
            deg(v(r["criterion"]["critical_angle"])), deg(v(row["largest_angle"])),
            # 3: twice the inertia constant.
            deg(v(heavy["criterion"]["critical_angle"])), f(v(heavy["criterion"]["critical_time"]), 3, "s"), f(v(heavy["before_fault"]["swing_frequency"]), 2, "Hz"),
        ]
        self.assertEqual(answers, ["0.24 " + MINUS + " j0.18 pu", "1.080 pu", "0.992 pu", "2.327 pu", "5.9" + DEGREE, "133.8" + DEGREE, "0.267 s",
                                   "7200" + DEGREE + "/s\u00b2", "0.100 s", "36.0" + DEGREE, "47.1" + DEGREE, "116.8" + DEGREE, "58.6" + DEGREE,
                                   "116.8" + DEGREE, "0.242 s", "2.85 Hz"])
        for language in ("en", "zh-CN"):
            for string in answers:
                self.assertIn(string, self.text(language=language))
        # Answer 3: the angle is the same, the time grows and the frequency falls with the square root of the inertia.
        self.assertAlmostEqual(v(heavy["criterion"]["critical_time"]) / v(r["criterion"]["critical_time"]), math.sqrt(2.0), places=9)
        self.assertAlmostEqual(v(r["before_fault"]["swing_frequency"]) / v(heavy["before_fault"]["swing_frequency"]), math.sqrt(2.0), places=9)

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["against_clearing_time"]
        limit = deg(v(self.r["criterion"]["angle_of_no_return"]))
        values = [f"{t:.3f} s" for t in lab.CLEARING_TIMES]
        wanted = []
        for row, value in zip(rows, values):
            angle, gained = deg(v(row["clearing_angle"])), f(v(row["accelerating_area"]), 3, AREA)
            verdict = {"en": f"stable, up to {deg(v(row['largest_angle']))}", "zh-CN": f"稳定，最大 {deg(v(row['largest_angle']))}"} if row["stable"] else \
                {"en": "out of step", "zh-CN": "失步"}
            wanted.append({"readouts": {language: [angle, gained, verdict[language]] for language in ("en", "zh-CN")},
                           "drawn": [value, angle, gained, limit, f(v(row["decelerating_area_available"]), 3, AREA)]})
        self.frames_show("ps11-clearing", values, wanted)
        data = self.manifest("ps11-clearing")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.CLEARING_TIMES))
        # The default step is the last stable one, near the middle of the steps; stable up to the critical time.
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "0.150 s")
        self.assertEqual(data["default"], 4)
        self.assertEqual([row["stable"] for row in rows], [True] * 5 + [False] * 6)
        for step, row in zip(data["steps"], rows):
            self.assertEqual("leaves the plot" in step["alt"]["en"], not row["stable"])
            self.assertTrue(all(len(readout["value"][language]) <= 24 for readout in step["readouts"] for language in ("en", "zh-CN")))
        # Neighbouring frames differ visibly: the clearing angle moves by nine degrees at least, the fault band by 0.025 s.
        angles = [v(row["clearing_angle"]) for row in rows]
        self.assertTrue(all(b - a > 9.0 for a, b in zip(angles, angles[1:])))
        # Every frame says that an angle beyond the edge is cut off, in both languages.
        for step in data["steps"]:
            for file, content in self.frame_texts("ps11-clearing", step).items():
                said = "".join(content.split()) if ".zh-CN" in file else " ".join(content.split())   # the note is wrapped
                self.assertIn("在图的边缘处截断" if ".zh-CN" in file else "cut off at the edge of the plot", said, file)
                self.assertIn("读数给出的则是全部面积" if ".zh-CN" in file else "the read-out gives the whole area", said, file)

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: course.checks.visible_text(outputs[f"{figures.OUT}/{name}"])
        r = self.r
        m, b, c = r["model"], r["before_fault"], r["criterion"]
        steady, limit, critical = deg(v(b["power_angle"])), deg(v(c["angle_of_no_return"])), deg(v(c["critical_angle"]))
        for name in ("ps11-system.svg", "ps11-system.zh-CN.narrow.svg"):
            for string in (f(b["emf"]["abs"], 3, "pu"), f(b["source"]["abs"], 3, "pu"), f"j{v(m['x_machine']):.4f} pu", f"j{v(m['x_transformer']):.4f} pu",
                           f"j{v(m['x_grid']):.3f} pu", f(v(m["x_total"]), 4, "pu"), steady, "48 kW"):
                self.assertIn(string, strip(name), name)
        for name in ("ps11-balance.svg", "ps11-balance.zh-CN.narrow.svg"):
            for string in (f(v(b["largest_power"]), 3, "pu"), f(v(m["mechanical_power"]), 2, "pu"), steady, limit):
                self.assertIn(string, strip(name), name)
        for name in ("ps11-small-swing.svg", "ps11-small-swing.zh-CN.narrow.svg"):
            for string in (f(v(b["swing_frequency"]), 2, "Hz"), f(v(b["swing_period"]), 3, "s"), f(v(r["simulation"]["small_swing"]["period"]), 4, "s"), steady):
                self.assertIn(string, strip(name), name)
        for name in ("ps11-critical.svg", "ps11-critical.zh-CN.narrow.svg"):
            for string in (f(v(c["accelerating_area"]), 3, AREA), critical, limit, f(v(c["critical_time"]), 3, "s")):
                self.assertIn(string, strip(name), name)
        # Every figure says that its data are assumed or that it is a calculation, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)

    def test_the_lesson_says_what_it_models(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("representative and assumed", en)
        self.assertIn("有代表性的假设值", zh)
        self.assertIn("no damping", en)
        self.assertIn("没有阻尼", zh)
        self.assertIn("midpoint rule", en)
        self.assertIn("中点法", zh)
        for target in ("../machines-and-transformers/synchronous-generator-in-the-network", "../../foundations/computation/numerical-integration-of-circuit-equations",
                       "../network-analysis/overcurrent-protection-and-coordination", "voltage-stability-and-the-pv-curve"):
            self.assertIn(f"]({target}.md)", en)
            self.assertIn(f"]({target}.zh-CN.md)", zh)
        self.assertIn("https://ocw.mit.edu/courses/6-691-seminar-in-electric-power-systems-spring-2006/", en)
        self.assertIn("https://ocw.mit.edu/courses/6-691-seminar-in-electric-power-systems-spring-2006/", zh)


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, "labs/power-systems/ps_swing.py", ["--power", "60e3"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "numerical-simulation")
        self.assertEqual(len(result["against_clearing_time"]), len(lab.CLEARING_TIMES))
        for bad in (["--power", "0"], ["--power", "nan"], ["--power-factor", "1.2"], ["--terminal-voltage", "0.5"], ["--inertia-constant", "0"],
                    ["--clearing-time", "-0.1"], ["--step", "0.1"]):
            failed = course.run_cli("labs/power-systems/ps_swing.py", *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)

    def test_variations_keep_the_checks(self):
        for arguments in ({"power": 12e3}, {"power_factor": 1.0}, {"terminal_voltage": 0.95}, {"inertia_constant": 4.0}, {"clearing_time": 0.171}):
            result = lab.analyse(sweep=False, **arguments)
            self.assertTrue(all(result["checks"].values()), arguments)
        # At unity power factor the steady angle is larger and the critical time shorter: the excitation helps.
        unity = lab.analyse(power_factor=1.0, sweep=False)
        base = lab.analyse(sweep=False)
        self.assertGreater(v(unity["before_fault"]["power_angle"]), v(base["before_fault"]["power_angle"]))
        self.assertLess(v(unity["criterion"]["critical_time"]), v(base["criterion"]["critical_time"]))


if __name__ == "__main__":
    unittest.main()
