"""The lesson "The synchronous machine: a rotor locked to the field": its numbers are the lab's and those of the
permanent-magnet machine of the course drive, the statements it makes about them hold, its answers are recomputed, and
every frame of the interactive figure shows what the lab computes. The common checks are inherited."""
import math
import unittest

import lesson_checks
from lesson_checks import LessonChecks, f, v

import drive_design as drive  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import md_force_torque as first  # noqa: E402
import md_rotating_field as fourth  # noqa: E402
import md_synchronous_machine as lab  # noqa: E402
import md11_synchronous_machine  # noqa: E402

OMEGA = "\u03a9"
DEGREE = "\u00b0"
SCRIPT = "labs/machines-and-drives/md_synchronous_machine.py"


class SynchronousMachineFieldAndReluctanceTorque(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "synchronous-machine-field-and-reluctance-torque", "curriculum/machines-and-drives/dc-and-ac-machines", "md.synchronous-machines"
    FIGURES = md11_synchronous_machine
    GIVEN = ["90"]  # the quarter turn at which the torque of the excitation peaks and the reluctance torque changes its sign
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 20
    INTERACTIVE = ("md11-load-angle",)
    LATIN_ALLOWED = ("rpm",)  # the unit of the speed

    def quoted(self) -> list[str]:
        d = lab.analyse()
        i, x, terms, peak, rated, other = d["inputs"], d["reactances"], d["torque_terms"], d["peak"], d["rated_point"], d["exchanged"]["peak"]
        return [
            f(v(i["speed"]), 0, "rpm"), f(v(i["frequency"]), 0, "Hz"), f(1e3 * v(d["out_of_step"]["half_period"]), 1, "ms"),
            f(v(i["flux_linkage"]), 2, "Wb"), f(v(d["emf"]["peak"]), 0, "V"), f(v(x["x_d"]), 1, OMEGA), f(v(x["x_q"]), 1, OMEGA),
            f(v(i["voltage"]), 1, "V"), f(v(terms["excitation_peak"]), 1, "N m"), f(abs(v(terms["reluctance_amplitude"])), 1, "N m"),
            f(v(peak["torque"]), 1, "N m"), f(v(peak["load_angle"]), 1) + DEGREE, f(v(peak["current_peak"]), 1, "A"), f(v(i["current_limit_peak"]), 1, "A"),
            f(v(i["load_angle"]), 0) + DEGREE, f(v(other["load_angle"]), 1) + DEGREE,
            f(v(rated["i_q"]), 1, "A"), f(v(rated["reactance_drop"]), 0, "V"), f(v(rated["load_angle"]), 1) + DEGREE, f(v(rated["power_factor"]), 3),
            f(v(rated["without_resistance"]["torque"]), 1, "N m"), f(v(rated["torque"]), 0, "N m"),
        ]

    def test_the_numbers_are_those_of_the_course_drive_and_of_the_plan(self):
        d = lab.analyse()
        i, x, rated = d["inputs"], d["reactances"], d["rated_point"]
        # What the plan quotes: at 200 Hz, 7.5 Ohm on the d axis and 12.6 Ohm on the q axis; the d axis has the smaller
        # reactance, so the reluctance torque adds beyond 90 degrees and the sum peaks there.
        self.assertEqual((f(v(i["frequency"]), 0), f(v(x["x_d"]), 1), f(v(x["x_q"]), 1)), ("200", "7.5", "12.6"))
        self.assertLess(v(x["x_d"]), v(x["x_q"]))
        self.assertGreater(v(d["peak"]["load_angle"]), 90.0)
        self.assertGreater(v(d["peak"]["reluctance_torque"]), 0.0)
        # ... and they are the course drive's.
        design, table = drive.pm_rated(), drive.design()["pm_machine"]
        self.assertEqual((v(x["x_d"]), v(x["x_q"])), (design["x_d"], design["x_q"]))
        self.assertEqual((v(table["x_d"]), v(table["x_q"])), (v(x["x_d"]), v(x["x_q"])))
        self.assertEqual((i["pole_pairs"], v(i["flux_linkage"]), v(i["ld"]), v(i["lq"]), v(i["resistance"]), v(i["speed"])),
                         (drive.PM_POLE_PAIRS, drive.PM_FLUX, drive.PM_LD, drive.PM_LQ, drive.PM_RS, drive.PM_SPEED))
        self.assertEqual((v(i["voltage"]), v(i["rated_voltage"])), (design["voltage_rated"], design["voltage_rated"]))
        self.assertEqual((v(d["emf"]["peak"]), v(i["omega_electrical"]), v(i["frequency"])), (design["back_emf_peak"], drive.pm_omega(), design["frequency"]))
        self.assertEqual((v(i["current_limit_peak"]), v(i["rated_torque"])), (drive.pm_current_limit(), drive.PM_TORQUE))
        self.assertEqual((v(rated["v_d"]), v(rated["v_q"]), v(rated["i_q"]), v(rated["voltage"])),
                         (design["v_d"], design["v_q"], design["current_peak"], design["voltage_rated"]))
        self.assertAlmostEqual(v(rated["torque"]), drive.PM_TORQUE)
        # The lessons before it print the same machine: the synchronous speed of lesson 4, the two inductances and the
        # current with which lesson 1 computes a reluctance torque.
        machine = fourth.analyse()["machines"]["permanent_magnet"]
        self.assertEqual((v(machine["synchronous_speed"]), v(machine["frequency"])), (v(i["speed"]), v(i["frequency"])))
        text = lesson_checks.ROOT.joinpath("curriculum/machines-and-drives/machine-fundamentals/force-torque-and-back-emf.md").read_text(encoding="utf-8")
        self.assertIn(f"{1e3 * drive.PM_LD:.0f} mH and {1e3 * drive.PM_LQ:.0f} mH", text)
        self.assertIn("reluctance", first.analyse())

    def test_the_two_torques_and_their_peak(self):
        d = lab.analyse()
        i, terms, peak = d["inputs"], d["torque_terms"], d["peak"]
        p, w, e, volts = drive.PM_POLE_PAIRS, drive.pm_omega(), drive.pm_omega() * drive.PM_FLUX, v(i["voltage"])
        x_d, x_q = w * drive.PM_LD, w * drive.PM_LQ
        # The formula of the lesson, recomputed here, against the dq model of the course drive at the currents that the
        # two voltage equations give without resistance.
        a, b = 3 * p / (2 * w) * e * volts / x_d, 3 * p / (2 * w) * volts ** 2 / 2 * (1 / x_q - 1 / x_d)
        self.assertAlmostEqual(v(terms["excitation_peak"]), a)
        self.assertAlmostEqual(v(terms["reluctance_amplitude"]), b)
        self.assertLess(b, 0.0)
        for k in range(-180, 181, 5):
            delta = math.radians(k)
            i_q, i_d = volts * math.sin(delta) / x_q, (volts * math.cos(delta) - e) / x_d
            wanted = a * math.sin(delta) + b * math.sin(2 * delta)
            self.assertAlmostEqual(sum(lab.torques(k, volts, w)), wanted, places=9)
            self.assertAlmostEqual(drive.pm_torque(i_d, i_q), wanted, places=9)
            mine = lab.currents(k, volts, w)
            self.assertAlmostEqual(mine[0], i_d, places=9)
            self.assertAlmostEqual(mine[1], i_q, places=9)
        # "It takes away below 90 degrees and adds beyond"; it is zero at 90 degrees, where the excitation peaks.
        rows = d["against_load_angle"]
        for row in rows:
            angle, reluctance = v(row["load_angle"]), v(row["reluctance_torque"])
            self.assertTrue(reluctance < 0.0 if 0.0 < angle < 90.0 else reluctance > 0.0 if angle > 90.0 else reluctance == 0.0, angle)
            self.assertAlmostEqual(v(row["torque"]), v(row["excitation_torque"]) + reluctance)
        self.assertAlmostEqual(v(terms["torque_at_90_degrees"]), a)
        # The peak: no angle gives more; it lies past 90 degrees and above the peak of the excitation alone.
        best = max(range(0, 18001), key=lambda k: sum(lab.torques(k / 100.0, volts, w)))
        self.assertAlmostEqual(best / 100.0, v(peak["load_angle"]), delta=0.01)
        self.assertGreater(v(peak["torque"]), a)
        self.assertAlmostEqual(v(peak["torque"]), v(peak["excitation_torque"]) + v(peak["reluctance_torque"]))
        # "Most of the curve lies beyond the current the drive allows": the peak takes three times the limit, and the
        # limit is reached before 45 degrees.
        self.assertEqual(f(v(peak["current_over_limit"]), 0), "3")
        allowed = d["within_current_limit"]
        self.assertLess(v(allowed["load_angle"]), 45.0)
        self.assertAlmostEqual(v(allowed["current_peak"]), drive.pm_current_limit())
        self.assertEqual([v(r["current_over_limit"]) <= 1.0 for r in rows], [v(r["load_angle"]) < v(allowed["load_angle"]) for r in rows])
        # With the reactances exchanged the reluctance term is positive and the sum peaks before 90 degrees.
        other = d["exchanged"]
        self.assertEqual((v(other["x_d"]), v(other["x_q"])), (x_q, x_d))
        self.assertGreater(v(other["reluctance_amplitude"]), 0.0)
        self.assertLess(v(other["peak"]["load_angle"]), 90.0)
        self.assertAlmostEqual(v(other["reluctance_amplitude"]), -b)
        # The default step is the step at which the sum is largest, as the caption says.
        self.assertEqual(max(rows, key=lambda r: v(r["torque"]))["load_angle"]["value"], lab.DEFAULT_ANGLE)
        self.assertEqual(v(d["at_load_angle"]["torque"]), max(v(r["torque"]) for r in rows))
        # What "Try it" asks to predict: at half the voltage the torque of the excitation halves, the reluctance
        # torque falls to a quarter, and the peak of the sum moves towards 90 degrees.
        half = lab.analyse(voltage=volts / 2.0)
        self.assertAlmostEqual(v(half["torque_terms"]["excitation_peak"]), a / 2.0)
        self.assertAlmostEqual(v(half["torque_terms"]["reluctance_amplitude"]), b / 4.0)
        self.assertTrue(90.0 < v(half["peak"]["load_angle"]) < v(peak["load_angle"]))
        self.assertAlmostEqual(v(lab.analyse(voltage=205.0)["torque_terms"]["excitation_peak"]), a * 205.0 / volts)
        self.assertAlmostEqual(v(lab.analyse(load_angle=90.0)["at_load_angle"]["torque"]), a)

    def test_the_rated_point_and_the_fields(self):
        d = lab.analyse()
        rated, out = d["rated_point"], d["out_of_step"]
        w = drive.pm_omega()
        # The whole current on the q axis, in phase with the EMF; the drop in X_q at right angles; V ahead by the load angle.
        self.assertEqual(v(rated["i_d"]), 0.0)
        self.assertAlmostEqual(v(rated["reactance_drop"]), w * drive.PM_LQ * v(rated["i_q"]))
        self.assertAlmostEqual(v(rated["resistance_drop"]), drive.PM_RS * v(rated["i_q"]))
        self.assertAlmostEqual(v(rated["v_d"]), -v(rated["reactance_drop"]))
        self.assertAlmostEqual(v(rated["v_q"]), v(d["emf"]["peak"]) + v(rated["resistance_drop"]))
        self.assertAlmostEqual(math.hypot(v(rated["v_d"]), v(rated["v_q"])), v(rated["voltage"]))
        angle = math.radians(v(rated["load_angle"]))
        self.assertAlmostEqual(-v(rated["voltage"]) * math.sin(angle), v(rated["v_d"]))
        self.assertAlmostEqual(v(rated["voltage"]) * math.cos(angle), v(rated["v_q"]))
        # "The current lags the voltage by that angle, so the power factor is its cosine; the motor takes reactive power."
        self.assertAlmostEqual(v(rated["power_factor"]), math.cos(angle))
        self.assertGreater(v(rated["reactive_power"]), 0.0)
        self.assertAlmostEqual(v(rated["apparent_power"]), math.hypot(v(rated["power"]), v(rated["reactive_power"])))
        self.assertAlmostEqual(v(rated["power"]), drive.PM_TORQUE * w / drive.PM_POLE_PAIRS + drive.pm_rated()["copper_loss"])
        # The check of the worked example: without the resistance the formula is about 2 % low at this angle.
        self.assertAlmostEqual(v(rated["without_resistance"]["torque"]), sum(lab.torques(v(rated["load_angle"]), v(rated["voltage"]), w)))
        self.assertEqual(f(100 * v(rated["without_resistance"]["torque_error"]), 0), "\u22122")
        back = lab.currents(v(rated["load_angle"]), v(rated["voltage"]), w, drive.PM_RS)
        self.assertAlmostEqual(back[0], 0.0, places=9)
        self.assertAlmostEqual(back[1], v(rated["i_q"]), places=9)
        # The key picture: the field of the stator currents a quarter turn ahead of the rotor's, and their sum.
        self.assertEqual(v(rated["angle_of_stator_field_ahead_of_rotor"]), 90.0)
        self.assertAlmostEqual(v(rated["flux_linkage_total"]), math.hypot(v(rated["flux_linkage_rotor"]), v(rated["flux_linkage_stator_current"])))
        self.assertAlmostEqual(w * v(rated["flux_linkage_stator_current"]), v(rated["reactance_drop"]))
        self.assertAlmostEqual(w * v(rated["flux_linkage_rotor"]), v(d["emf"]["peak"]))
        # Out of step: the pull reverses every half period of the supply and averages to zero.
        self.assertAlmostEqual(v(out["half_period"]), 0.5 / v(d["inputs"]["frequency"]))
        self.assertAlmostEqual(v(out["mean_torque_over_peak"]), 0.0)

    def test_the_lab_runs_and_refuses(self):
        result = lesson_checks.lab_runs_and_refuses(self, SCRIPT, ["--voltage", "0"])
        self.assertEqual(result["inputs"]["voltage"]["value"], drive.pm_rated()["voltage_rated"])
        self.assertEqual(result["inputs"]["load_angle"]["value"], lab.DEFAULT_ANGLE)
        for bad in (["--voltage", "-1"], ["--voltage", "500"], ["--voltage", "nan"], ["--load-angle", "200"], ["--load-angle", "inf"]):
            self.assertEqual(lesson_checks.run_cli(SCRIPT, *bad).returncode, 2, bad)
        for good in (["--load-angle", "90"], ["--voltage", "205"], ["--load-angle", "-30"], ["--voltage", "100"]):
            self.assertEqual(lesson_checks.run_cli(SCRIPT, *good).returncode, 0, good)
        self.assertLess(lab.analyse(load_angle=-30.0)["at_load_angle"]["torque"]["value"], 0.0)   # a generator
        source = (lesson_checks.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIn("\nimport drive_design\n", source)
        for name in ("PM_POLE_PAIRS", "PM_FLUX", "PM_LD", "PM_LQ", "PM_RS", "PM_SPEED", "PM_TORQUE"):
            self.assertNotRegex(source, rf"(?m)^{name}\s*=", "the lab restates a parameter of the design")

    def test_self_check_answers(self):
        scale = 3 * 2 / (2 * 2 * math.pi * 50.0)
        answers = [f(60 * 50 / 3, 0, "rpm"), f(scale, 5), f(300.0 * 400.0 / 10.0, 0, "W"), f(scale * 300.0 * 400.0 / 10.0, 1, "N m"),
                   f(1 / 10 - 1 / 5, 1, "S"), f(1 / 5 - 1 / 10, 1, "S", sign=True), f(scale * 400.0 ** 2 / 2 * (1 / 8 - 1 / 20), 1, "N m"), f(9.72 / 12.31, 3)]
        rated = lab.analyse()["rated_point"]
        self.assertEqual((f(v(rated["power"]) / 1e3, 2), f(v(rated["apparent_power"]) / 1e3, 2), f(v(rated["power_factor"]), 3)), ("9.72", "12.31", f(9.72 / 12.31, 3)))
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")
            self.assertIn("9.72 kW", self.text(language=language))
            self.assertIn("12.31 kVA", self.text(language=language))

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("representative and assumed", "describe no product", "No AIPE tool is needed for this lesson.", "air-gap torques",
                                          "peak values of one phase", "an EMF behind the synchronous reactance", "positive in a motor", "over-excited",
                                          "The network model of the synchronous machine is an EMF behind the synchronous reactance", "Power-system studies use a network model",
                                          "in a generator $$E$$ leads $$V$$", "falls out of step", "not the 90°", "round-rotor machine", "one such relation per axis",
                                          "windings-mmf-and-the-rotating-field.md", "force-torque-and-back-emf.md")),
                                  ("zh-CN", ("假设值", "不对应任何产品", "功角", "磁阻转矩", "同步电抗", "电动势", "凸极", "隐极", "过励", "气隙转矩", "同步电机的电网模型是同步电抗后面的一个电动势", "电力系统分析", "失步", "内置式永磁体", "永磁同步电机",
                                             "驱动器允许", "在发电机中 $$E$$ 超前 $$V$$",
                                             "windings-mmf-and-the-rotating-field.zh-CN.md", "force-torque-and-back-emf.zh-CN.md"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
        # The lesson of the network model is not on main yet: it is neither linked nor named.
        for language in ("en", "zh-CN"):
            self.assertNotIn("synchronous-generator-in-the-network", self.text(language=language))
        self.assertTrue(any("assumed" in line for line in lab.analyse()["assumptions"]))
        self.assertTrue(self.text().rstrip().endswith(
            "This lesson builds on [Windings and the rotating field](../machine-fundamentals/windings-mmf-and-the-rotating-field.md). "
            "Previous: [Volts-per-hertz control: changing the speed and keeping the flux](../drives-and-control/volts-per-hertz-control.md). "
            "Next: [The permanent-magnet machine: magnets, flux linkage and back-EMF](pmsm-construction-flux-and-back-emf.md)."))
        self.assertTrue(self.text(language="zh-CN").rstrip().endswith(
            "本课以[绕组与旋转磁场](../machine-fundamentals/windings-mmf-and-the-rotating-field.zh-CN.md)为基础。"
            "上一课：[恒压频比控制：变速而保持磁通](../drives-and-control/volts-per-hertz-control.zh-CN.md)。"
            "下一课：[永磁同步电机：磁体、磁链与反电动势](pmsm-construction-flux-and-back-emf.zh-CN.md)。"))

    def test_every_frame_of_the_load_angle_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows = d["against_load_angle"]
        data = self.manifest("md11-load-angle")
        self.assertEqual(len(rows), 12)
        self.assertEqual([v(r["load_angle"]) for r in rows], list(lab.STEPS))
        self.assertEqual(list(lab.STEPS), [15.0 * k for k in range(12)])
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.STEPS))
        self.assertEqual(data["steps"][data["default"]]["number"], lab.DEFAULT_ANGLE)
        peak = d["peak"]
        values, wanted = [], []
        for row in rows:
            values.append(f(v(row["load_angle"]), 0) + DEGREE)
            readouts = [f(v(row["excitation_torque"]), 1, "N m"), f(v(row["reluctance_torque"]), 1, "N m"), f(v(row["torque"]), 1, "N m")]
            self.assertNotIn("\u22120.0", " ".join(readouts))
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts},
                           "drawn": readouts + [values[-1], f(v(row["current_peak"]), 1, "A"), f(v(d["inputs"]["current_limit_peak"]), 1, "A"),
                                                f(v(peak["torque"]), 1, "N m"), f(v(peak["load_angle"]), 1) + DEGREE]})
        self.frames_show("md11-load-angle", values, wanted)
        # A frame beyond the peak of the sum says in its drawn text that it is no stable point on a fixed supply, and in its
        # alternative text; the frames before the peak say that they are stable. The texts differ by one word.
        data = self.manifest("md11-load-angle")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.STEPS))
        folder = lesson_checks.ROOT / "assets/machines-and-drives/dc-and-ac-machines"
        for number, (step, row) in enumerate(zip(data["steps"], d["against_load_angle"]), start=1):
            beyond = v(row["load_angle"]) > v(d["peak"]["load_angle"])
            self.assertEqual("not a stable point" in step["alt"]["en"], beyond)
            self.assertEqual("不是稳定工作点" in step["alt"]["zh-CN"], beyond)
            for suffix, text in ((".svg", "Not a stable point on a fixed supply" if beyond else "A stable point on a fixed supply"),
                                 (".zh-CN.svg", "接固定电源时不是稳定工作点" if beyond else "接固定电源时是稳定工作点")):
                for edition in (suffix, suffix.replace(".svg", ".narrow.svg")):
                    drawn = (folder / f"md11-load-angle.f{number:02d}{edition}").read_text(encoding="utf-8") if number - 1 != data["default"] \
                        else (folder / f"md11-load-angle{edition}").read_text(encoding="utf-8")
                    self.assertIn(">" + text + "<", drawn, (number, edition))
        self.assertEqual([v(r["load_angle"]) for r in d["against_load_angle"] if v(r["load_angle"]) > v(d["peak"]["load_angle"])], [120.0, 135.0, 150.0, 165.0])
        # Beyond the peak the torque falls as the angle grows: no stable point at a fixed voltage and frequency.
        rows = d["against_load_angle"]
        for before, after in zip(rows, rows[1:]):
            if v(before["load_angle"]) > v(d["peak"]["load_angle"]):
                self.assertLess(v(after["torque"]), v(before["torque"]))


if __name__ == "__main__":
    unittest.main()
