"""The lesson "The torque-speed curve, starting and the two tests": its numbers are the lab's and those of the induction
machine of the course drive, the statements it makes about them hold, its answers are recomputed, and every frame of
the interactive figure shows what the lab computes. The common checks are inherited."""
import math
import unittest

import lesson_checks
from lesson_checks import LessonChecks, f, v

import drive_design as drive  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import md_induction_torque as lab  # noqa: E402
import md09_induction_torque  # noqa: E402

OMEGA = "\u03a9"
SCRIPT = "labs/machines-and-drives/md_induction_torque.py"


class InductionMachineTorqueSpeedAndStarting(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "induction-machine-torque-speed-and-starting", "curriculum/machines-and-drives/dc-and-ac-machines", "md.induction-machines"
    FIGURES = md09_induction_torque
    GIVEN: list[str] = []
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 20
    INTERACTIVE = ("md09-rotor-resistance",)
    LATIN_ALLOWED = ("rpm",)  # the unit of the speed

    def quoted(self) -> list[str]:
        d = lab.analyse()
        i, th, rated, top, start, low = d["inputs"], d["thevenin"], d["rated"], d["breakdown"], d["starting"], d["reduced_voltage_start"]
        gen, brake = d["regions"]["generator"], d["regions"]["brake"]
        idle, locked, found = d["no_load_test"]["readings"], d["locked_rotor_test"]["readings"], d["recovered"]
        double = next(row for row in d["against_rotor_resistance"] if v(row["rotor_resistance"]) == 2.0 * drive.IM_RR)
        return [
            f(v(i["rated_power"]) / 1e3, 1, "kW"), f(v(i["voltage"]), 0, "V"), f(v(i["frequency"]), 0, "Hz"), f(v(i["synchronous_speed"]), 0, "rpm"),
            f(v(th["voltage"]), 1, "V"), f(v(th["resistance"]), 2, OMEGA), f(v(th["reactance"]), 2, OMEGA),
            f(v(top["rotor_resistance_for_breakdown_at_standstill"]), 2, OMEGA), f(v(i["rotor_resistance"]), 2, OMEGA),
            f(100 * v(top["slip"]), 1, "%"), f(v(top["torque"]), 0, "N m"), f(v(top["speed"]), 0, "rpm"),
            f(v(start["current"]), 1, "A"), f(v(rated["current"]), 2, "A"), f(v(start["torque"]), 1, "N m"),
            f(v(low["voltage"]), 0, "V"), f(v(low["current"]), 1, "A"), f(v(low["torque"]), 1, "N m"),
            f(v(double["rotor_resistance"]), 2, OMEGA), f(100 * v(double["breakdown_slip"]), 1, "%"),
            f(v(double["starting_torque"]), 1, "N m"), f(v(double["starting_current"]), 1, "A"),
            f(v(gen["breakdown_torque"]), 0, "N m"), f(v(gen["breakdown_speed"]), 0, "rpm"), f(v(brake["torque"]), 1, "N m"), f(v(brake["current"]), 1, "A"),
            f(v(idle["current"]), 2, "A"), f(v(idle["power"]), 0, "W"), f(v(locked["voltage"]), 1, "V"), f(v(locked["power"]), 0, "W"),
            f(v(found["rotor_resistance"]["found"]), 2, OMEGA), f(v(found["leakage_reactance"]["found"]), 2, OMEGA),
            f(v(found["leakage_reactance"]["design"]), 2, OMEGA), f(v(found["magnetising_reactance"]["found"]), 1, OMEGA),
            f(v(found["magnetising_reactance"]["design"]), 1, OMEGA),
            f(v(start["rotor_branch_resistance_at_rated_slip"]), 1, OMEGA), f(v(start["loop_reactance"]), 2, OMEGA), f(v(start["loop_impedance"]), 2, OMEGA),
            f(v(d["no_load_test"]["core_loss"]), 0, "W"), f(v(d["no_load_test"]["friction_loss"]), 0, "W"), f(v(d["no_load_test"]["stator_copper_loss"]), 0, "W"),
            f(v(found["core_resistance"]["found"]), 0, OMEGA), f(v(found["core_resistance"]["design"]), 0, OMEGA),
        ]

    def test_the_numbers_are_those_of_the_course_drive_and_of_the_plan(self):
        d = lab.analyse()
        top, start, rated = d["breakdown"], d["starting"], d["rated"]
        # What the plan quotes: breakdown at 153 N m and a slip of 19.7 %; a direct start draws 85.8 A, six times the
        # rated current, for 65 N m.
        self.assertEqual((f(v(top["torque"]), 0), f(100 * v(top["slip"]), 1), f(v(start["current"]), 1), f(v(start["current_over_rated"]), 0), f(v(start["torque"]), 0)),
                         ("153", "19.7", "85.8", "6", "65"))
        self.assertEqual(round(v(start["current"]) / v(rated["current"])), 6)
        # ... and they are the course drive's: its breakdown, its start, its rated point, its table.
        design, at_start, at_rated = drive.im_breakdown(), drive.im_point(1.0), drive.im_rated()
        self.assertAlmostEqual(v(top["torque"]), design["torque"], places=9)
        self.assertAlmostEqual(v(top["slip"]), design["slip"], places=12)
        self.assertAlmostEqual(v(start["current"]), at_start["stator_current"], places=9)
        self.assertAlmostEqual(v(start["torque"]), at_start["torque"], places=9)
        self.assertEqual((v(rated["current"]), v(rated["torque"]), v(rated["slip"])), (at_rated["stator_current"], at_rated["torque"], at_rated["slip"]))
        table = drive.design()["induction_machine"]
        self.assertAlmostEqual(v(table["breakdown_torque"]), v(top["torque"]), places=9)
        self.assertAlmostEqual(v(table["starting_current"]), v(start["current"]), places=9)
        i = d["inputs"]
        self.assertEqual((v(i["rotor_resistance"]), v(i["voltage"]), v(i["frequency"]), v(i["rated_power"]), i["poles"], v(i["stator_resistance"])),
                         (drive.IM_RR, drive.IM_VOLTAGE, drive.IM_FREQUENCY, drive.IM_POWER, 2 * drive.IM_POLE_PAIRS, drive.IM_RS))
        self.assertAlmostEqual(v(i["synchronous_speed"]), drive.rpm(drive.im_synchronous_speed()))
        # The calculation of the lab is that of the course drive at every slip, with the rotor resistance of the design.
        for k in range(1, 201):
            slip = k / 200.0
            theirs = drive.im_point(slip)
            self.assertAlmostEqual(lab.torque(slip), theirs["torque"], places=9)
            self.assertAlmostEqual(lab.point(slip)["torque"], theirs["torque"], places=9)
            self.assertAlmostEqual(lab.point(slip)["stator_current"], theirs["stator_current"], places=9)

    def test_the_thevenin_equivalent_and_the_breakdown(self):
        d = lab.analyse()
        th, top = d["thevenin"], d["breakdown"]
        # The equivalent by the formulas of the lesson, recomputed here.
        w = 2.0 * math.pi * drive.IM_FREQUENCY
        stator, x_m, x_lr = complex(drive.IM_RS, w * drive.IM_LLS), w * drive.IM_LM, w * drive.IM_LLR
        v_th = drive.IM_VOLTAGE / math.sqrt(3.0) * 1j * x_m / (stator + 1j * x_m)
        z_th = 1j * x_m * stator / (stator + 1j * x_m)
        self.assertAlmostEqual(v(th["voltage"]), abs(v_th))
        self.assertAlmostEqual(v(th["resistance"]), z_th.real)
        self.assertAlmostEqual(v(th["reactance"]), z_th.imag)
        reach = math.hypot(z_th.real, z_th.imag + x_lr)
        w_s = drive.im_synchronous_speed()
        self.assertAlmostEqual(v(top["rotor_resistance_for_breakdown_at_standstill"]), reach)
        self.assertAlmostEqual(v(top["slip"]), drive.IM_RR / reach)
        self.assertAlmostEqual(v(top["torque"]), 3.0 * abs(v_th) ** 2 / (2.0 * w_s * (z_th.real + reach)))
        # The worked example divides the printed values: 0.50 / 2.54 = 19.7 %.
        self.assertEqual(f(100 * float(f(drive.IM_RR, 2)) / float(f(reach, 2)), 1), f(100 * v(top["slip"]), 1))
        # The torque formula of the lesson, at a slip in each region.
        for slip in (0.03, 0.5, 1.0, 2.0, -0.1):
            wanted = 3.0 * abs(v_th) ** 2 * (drive.IM_RR / slip) / (w_s * ((z_th.real + drive.IM_RR / slip) ** 2 + (z_th.imag + x_lr) ** 2))
            self.assertAlmostEqual(lab.torque(slip), wanted)
            self.assertAlmostEqual(lab.point(slip)["torque"], wanted)
        # No slip gives more; the torque at breakdown is the largest of the curve.
        self.assertTrue(all(lab.torque(k / 500.0) <= v(top["torque"]) + 1e-9 for k in range(1, 1001)))
        self.assertAlmostEqual(lab.torque(v(top["slip"])), v(top["torque"]))
        # "The breakdown torque holds no R_r'; its slip is proportional to R_r'."
        rows = d["against_rotor_resistance"]
        for row in rows:
            self.assertAlmostEqual(v(row["breakdown_torque"]), v(top["torque"]))
            self.assertAlmostEqual(v(row["breakdown_slip"]), v(row["rotor_resistance"]) / reach)
            self.assertLess(v(row["breakdown_slip"]), 1.0)
        # More rotor resistance: more starting torque, up to the breakdown torque, and less starting current.
        torques, currents = [v(r["starting_torque"]) for r in rows], [v(r["starting_current"]) for r in rows]
        self.assertEqual(torques, sorted(torques))
        self.assertEqual(currents, sorted(currents, reverse=True))
        self.assertLess(torques[-1], v(top["torque"]))
        self.assertAlmostEqual(lab.analyse(rotor_resistance=reach)["starting"]["torque"]["value"], v(top["torque"]))

    def test_the_regions_and_the_start(self):
        d = lab.analyse()
        top, start, low, rated = d["breakdown"], d["starting"], d["reduced_voltage_start"], d["rated"]
        gen, brake = d["regions"]["generator"], d["regions"]["brake"]
        sync = v(d["inputs"]["synchronous_speed"])
        # Generator: above synchronous speed the torque is negative, with a breakdown deeper than the motor's.
        self.assertGreater(v(gen["breakdown_speed"]), sync)
        self.assertAlmostEqual(v(gen["breakdown_slip"]), -v(top["slip"]))
        self.assertLess(v(gen["breakdown_torque"]), -v(top["torque"]))
        self.assertAlmostEqual(lab.torque(v(gen["breakdown_slip"])), v(gen["breakdown_torque"]))
        self.assertTrue(all(lab.torque(-k / 100.0) < 0.0 for k in range(1, 101)))
        self.assertTrue(all(lab.torque(-k / 500.0) >= v(gen["breakdown_torque"]) - 1e-9 for k in range(1, 501)))
        # Brake: against the field the slip is above 1 and the torque still acts with the field.
        self.assertEqual((v(brake["slip"]), v(brake["speed"])), (2.0, -sync))
        self.assertTrue(all(lab.torque(1.0 + k / 100.0) > 0.0 for k in range(1, 101)))
        self.assertGreater(v(brake["current"]), v(start["current"]))
        # The start: slip 1; the rated point lies on the steep part beyond the breakdown.
        self.assertGreater(v(rated["speed"]), v(top["speed"]))
        self.assertGreater(v(start["torque"]), v(rated["torque"]))
        # At 1 / sqrt(3) of the line-to-line voltage (an autotransformer; the machine is star-connected): a third of
        # the torque, and the current in proportion to the voltage; a third of the line current only where a machine
        # built for delta starts in star.
        self.assertAlmostEqual(v(low["voltage"]), drive.IM_VOLTAGE / math.sqrt(3.0))
        self.assertAlmostEqual(v(low["torque_share"]), 1.0 / 3.0)
        self.assertAlmostEqual(v(low["current_share"]), 1.0 / math.sqrt(3.0))
        self.assertAlmostEqual(v(low["line_current_share_star_delta"]), 1.0 / 3.0)
        self.assertAlmostEqual(v(lab.analyse(voltage=v(low["voltage"]))["starting"]["torque"]), v(low["torque"]))
        # The title of the figure of the start: the current falls slowly at first, 58.5 A are left at the speed of the
        # breakdown torque (about two thirds of the starting current, as the alternative text says).
        self.assertAlmostEqual(v(top["current"]), lab.point(v(top["slip"]))["stator_current"])
        self.assertEqual(f(v(top["current"]), 1, "A"), "58.5 A")
        self.assertAlmostEqual(v(top["current"]) / v(start["current"]), 2.0 / 3.0, delta=0.02)
        for language in ("en", "zh-CN"):
            for edition in ("", ".narrow"):
                name = "md09-starting" + ("" if language == "en" else ".zh-CN") + edition + ".svg"
                drawn = (lesson_checks.ROOT / md09_induction_torque.OUT / name).read_text(encoding="utf-8")
                self.assertIn("58.5 A", drawn, name)
                self.assertIn("line-to-line" if language == "en" else "\u7ebf\u7535\u538b", drawn, name)
        # "At standstill R_r'/s has shrunk from its value at the rated slip to R_r' itself, and mainly leakage reactance
        # limits the current": the loop of the Thevenin equivalent at a slip of 1.
        w = 2.0 * math.pi * drive.IM_FREQUENCY
        _, z_th = lab.thevenin()
        loop = complex(z_th.real + drive.IM_RR, z_th.imag + w * drive.IM_LLR)
        self.assertAlmostEqual(v(start["loop_impedance"]), abs(loop))
        self.assertAlmostEqual(v(start["loop_reactance"]), loop.imag)
        self.assertAlmostEqual(v(start["loop_reactance"]), v(d["thevenin"]["reactance_with_rotor_leakage"]))
        self.assertGreater(v(start["loop_reactance"]), 0.9 * v(start["loop_impedance"]))
        self.assertAlmostEqual(v(start["rotor_branch_resistance_at_rated_slip"]), drive.IM_RR / drive.im_rated()["slip"])
        self.assertEqual(v(start["rotor_branch_resistance"]), drive.IM_RR)
        # The generator's peak is deeper than the motor's: R_th adds to the root for a motor and subtracts for a generator.
        scale = 3.0 * v(d["thevenin"]["voltage"]) ** 2 / (2.0 * drive.im_synchronous_speed())
        reach = v(top["rotor_resistance_for_breakdown_at_standstill"])
        self.assertAlmostEqual(v(top["torque"]), scale / (reach + z_th.real))
        self.assertAlmostEqual(v(gen["breakdown_torque"]), -scale / (reach - z_th.real))
        # What "Try it" asks to predict: twice the rotor resistance leaves the breakdown torque, doubles its slip,
        # raises the starting torque and lowers the starting current.
        twice = lab.analyse(rotor_resistance=2.0 * drive.IM_RR)
        self.assertAlmostEqual(v(twice["breakdown"]["torque"]), v(top["torque"]))
        self.assertAlmostEqual(v(twice["breakdown"]["slip"]), 2.0 * v(top["slip"]))
        self.assertGreater(v(twice["starting"]["torque"]), v(start["torque"]))
        self.assertLess(v(twice["starting"]["current"]), v(start["current"]))
        # At 200 V (the third command) the current follows the voltage and the torque its square.
        half = lab.analyse(voltage=200.0)
        self.assertAlmostEqual(v(half["starting"]["current"]), 0.5 * v(start["current"]))
        self.assertAlmostEqual(v(half["breakdown"]["torque"]), 0.25 * v(top["torque"]))
        self.assertAlmostEqual(v(half["breakdown"]["slip"]), v(top["slip"]))

    def test_the_two_tests_give_the_circuit_back(self):
        d = lab.analyse()
        idle, locked, found = d["no_load_test"], d["locked_rotor_test"], d["recovered"]
        w = 2.0 * math.pi * drive.IM_FREQUENCY
        # No load: rated voltage, almost no slip, the shaft delivers nothing. Locked rotor: slip 1 at the rated current.
        self.assertEqual(v(idle["readings"]["voltage"]), drive.IM_VOLTAGE)
        self.assertLess(v(idle["readings"]["slip"]), 0.001)
        self.assertAlmostEqual(lab.point(v(idle["readings"]["slip"]))["shaft_power"], 0.0, places=6)
        self.assertEqual(v(locked["readings"]["slip"]), 1.0)
        self.assertAlmostEqual(v(locked["readings"]["current"]), drive.im_rated()["stator_current"])
        self.assertLess(v(locked["voltage_share"]), 0.2)
        self.assertAlmostEqual(v(locked["readings"]["current"]), drive.im_point(1.0, voltage=v(locked["readings"]["voltage"]))["stator_current"])
        self.assertAlmostEqual(v(locked["readings"]["power"]), drive.im_point(1.0, voltage=v(locked["readings"]["voltage"]))["input_power"])
        self.assertAlmostEqual(v(idle["readings"]["power"]), drive.im_point(v(idle["readings"]["slip"]))["input_power"])
        # From three readings each, by the formulas of the lesson, recomputed here.
        V, I, P = (v(locked["readings"][k]) for k in ("voltage", "current", "power"))
        r_r = P / (3.0 * I ** 2) - drive.IM_RS
        x = math.sqrt(V ** 2 / (3.0 * I ** 2) - (P / (3.0 * I ** 2)) ** 2)
        self.assertAlmostEqual(v(found["rotor_resistance"]["found"]), r_r)
        self.assertAlmostEqual(v(found["leakage_reactance"]["found"]), x / 2.0)
        V, I, P = (v(idle["readings"][k]) for k in ("voltage", "current", "power"))
        x_m = math.sqrt(V ** 2 / (3.0 * I ** 2) - (P / (3.0 * I ** 2)) ** 2) - x / 2.0
        self.assertAlmostEqual(v(found["magnetising_reactance"]["found"]), x_m)
        # Beside the design: the reactances within 2 %, the rotor resistance 6 % low; the correction for the
        # magnetising branch brings it within 2 %.
        self.assertEqual((v(found["rotor_resistance"]["design"]), v(found["leakage_reactance"]["design"]), v(found["magnetising_reactance"]["design"])),
                         (drive.IM_RR, w * drive.IM_LLR, w * drive.IM_LM))
        self.assertEqual(f(100 * v(found["rotor_resistance"]["error"]), 0), "\u22126")
        self.assertLess(abs(v(found["leakage_reactance"]["error"])), 0.02)
        self.assertLess(abs(v(found["magnetising_reactance"]["error"])), 0.02)
        self.assertLess(abs(v(found["rotor_resistance_corrected"]["error"])), 0.02)
        # The no-load power less the stator copper loss is the core loss with friction and windage.
        self.assertLess(abs(v(found["constant_loss"]["error"])), 0.01)
        self.assertAlmostEqual(v(found["constant_loss"]["design"]), drive.im_rated()["core_loss"] + drive.IM_FRICTION_LOSS)
        # What the no-load power holds, and the core-loss resistance: only with the stator copper loss and the
        # friction (taken as known: the design's) off the power does V^2 / P give it; V^2 / P_0 is about half.
        self.assertEqual((v(idle["core_loss"]), v(idle["friction_loss"])), (drive.im_rated()["core_loss"], drive.IM_FRICTION_LOSS))
        self.assertAlmostEqual(v(idle["stator_copper_loss"]), 3.0 * I ** 2 * drive.IM_RS)
        self.assertAlmostEqual(v(idle["core_loss"]) + v(idle["friction_loss"]) + v(idle["stator_copper_loss"]), P, delta=0.005 * P)
        self.assertEqual(v(found["friction_loss_taken_as_known"]), drive.IM_FRICTION_LOSS)
        self.assertAlmostEqual(v(found["core_resistance"]["found"]), V ** 2 / (P - 3.0 * I ** 2 * drive.IM_RS - drive.IM_FRICTION_LOSS))
        self.assertEqual(v(found["core_resistance"]["design"]), drive.IM_CORE_RESISTANCE)
        self.assertLess(abs(v(found["core_resistance"]["error"])), 0.01)
        self.assertLess(v(idle["voltage_squared_over_power"]), 0.6 * drive.IM_CORE_RESISTANCE)
        self.assertIn("taken as known", found["note"])
        # "A leakage reactance per side of 1.23 Ohm, half the measured total."
        self.assertAlmostEqual(v(found["leakage_reactance"]["found"]), v(found["locked_rotor_reactance"]) / 2.0)

    def test_the_lab_runs_and_refuses(self):
        result = lesson_checks.lab_runs_and_refuses(self, SCRIPT, ["--rotor-resistance", "0"])
        self.assertEqual(result["inputs"]["rotor_resistance"]["value"], drive.IM_RR)
        for bad in (["--rotor-resistance", "-1"], ["--voltage", "0"], ["--voltage", "500"], ["--voltage", "nan"]):
            self.assertEqual(lesson_checks.run_cli(SCRIPT, *bad).returncode, 2, bad)
        for good in (["--rotor-resistance", "1"], ["--voltage", "200"]):
            self.assertEqual(lesson_checks.run_cli(SCRIPT, *good).returncode, 0, good)
        source = (lesson_checks.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIn("\nimport drive_design\n", source)
        for name in ("IM_RS", "IM_RR", "IM_LLS", "IM_LLR", "IM_LM", "IM_VOLTAGE", "IM_FREQUENCY", "IM_POLE_PAIRS", "IM_CORE_RESISTANCE", "IM_FRICTION_LOSS"):
            self.assertNotRegex(source, rf"(?m)^{name}\s*=", "the lab restates a parameter of the design")

    def test_self_check_answers(self):
        z = 50.0 / (math.sqrt(3.0) * 10.0)
        r = 300.0 / (3.0 * 10.0 ** 2)
        x = math.sqrt(z ** 2 - r ** 2)
        sync = 60.0 * 50.0 / 2.0
        answers = [f(0.4 / 0.2, 1, OMEGA), f(0.4 / 0.2 - 0.4, 1, OMEGA),
                   f(120.0 / 3.0, 0, "A"), f(80.0 / 3.0, 1, "N m"), f(120.0 / 2.0, 0, "A"), f(80.0 / 4.0, 0, "N m"),
                   f(r, 1, OMEGA), f(r - 0.5, 1, OMEGA), f(z, 2, OMEGA), f(x, 2, OMEGA), f(x / 2.0, 2, OMEGA),
                   f(sync, 0, "rpm"), f(100 * (sync - 1560.0) / sync, 1, "%"), f((sync + 300.0) / sync, 1), f(160.0 / 4.0, 0, "N m")]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("representative and assumed", "describe no product", "No AIPE tool is needed for this lesson.", "air-gap torques",
                                          "is an assumption", "line-to-line", "wound rotor", "cage rotor", "slip rings", "autotransformer", "taken off", "circuit-analysis-methods.md", "transformer-tests-losses-and-regulation.md",
                                          "induction-machine-slip-and-equivalent-circuit.md")),
                                  ("zh-CN", ("假设值", "不对应任何产品", "空载试验", "堵转试验", "最大转矩", "临界转差率", "机械特性", "气隙转矩", "线电压", "绕线转子", "滑环", "自耦变压器", "反接制动", "漏电抗",
                                             "circuit-analysis-methods.zh-CN.md", "transformer-tests-losses-and-regulation.zh-CN.md"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
        self.assertTrue(any("assumed" in line for line in lab.analyse()["assumptions"]))
        # The last lesson of the course for now: a Previous and no Next.
        self.assertTrue(self.text().rstrip().endswith("Previous: [The induction machine: slip and the equivalent circuit](induction-machine-slip-and-equivalent-circuit.md)."))
        self.assertTrue(self.text(language="zh-CN").rstrip().endswith("上一课：[感应电机：转差率与等效电路](induction-machine-slip-and-equivalent-circuit.zh-CN.md)。"))

    def test_every_frame_of_the_rotor_resistance_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows = d["against_rotor_resistance"]
        data = self.manifest("md09-rotor-resistance")
        self.assertEqual(len(rows), 8)
        self.assertEqual([v(r["rotor_resistance"]) for r in rows], list(lab.ROTOR_RESISTANCES))
        self.assertEqual(list(lab.ROTOR_RESISTANCES), [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0])
        self.assertIn(drive.IM_RR, lab.ROTOR_RESISTANCES)
        self.assertEqual([step["number"] for step in data["steps"]], [v(r["rotor_resistance"]) for r in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], v(d["inputs"]["rotor_resistance"]))
        values, wanted = [], []
        for row in rows:
            values.append(f(v(row["rotor_resistance"]), 2, OMEGA))
            readouts = [f(100 * v(row["breakdown_slip"]), 1, "%"), f(v(row["starting_torque"]), 1, "N m"), f(v(row["starting_current"]), 1, "A")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts},
                           "drawn": readouts + [values[-1], f(v(row["breakdown_torque"]), 0, "N m"), f(drive.IM_RR, 2, OMEGA)]})
        self.frames_show("md09-rotor-resistance", values, wanted)


if __name__ == "__main__":
    unittest.main()
