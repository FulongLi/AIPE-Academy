"""The lesson "The permanent-magnet machine: magnets, flux linkage and back-EMF": its numbers are the lab's and the
course drive's, the statements it makes about them hold, its answers are recomputed, it agrees with the lesson that
first showed the two inductances on one coil, and every frame of the interactive figure shows what the lab computes.
The common checks are inherited."""
import math
import unittest

import lesson_checks
from lesson_checks import LessonChecks, f, v

import drive_design as drive  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import md_force_torque as first_lab  # noqa: E402
import md_pm_machine as lab  # noqa: E402
import md12_pm_machine  # noqa: E402

DEGREE = "\u00b0"
MINUS = lesson_checks.MINUS
SCRIPT = "labs/machines-and-drives/md_pm_machine.py"


class PmsmConstructionFluxAndBackEmf(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "pmsm-construction-flux-and-back-emf", "curriculum/machines-and-drives/dc-and-ac-machines", "md.pmsm"
    FIGURES = md12_pm_machine
    GIVEN = ["15"]                  # the angle by which the example turns the current from the q axis
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 20
    INTERACTIVE = ("md12-speed",)
    LATIN_ALLOWED = ("rpm",)        # the unit of the speed

    def quoted(self) -> list[str]:
        d = lab.analyse()
        m, e, c, a, lim = d["machine"], d["back_emf"], d["constants"], d["d_axis"], d["limits"]
        turned, other = a["towards_negative_d"], a["towards_positive_d"]
        return [
            f(v(m["flux_linkage"]), 2, "Wb"), f(v(c["torque_constant"]), 1, "N m/A"), f(v(c["torque_constant"]), 1, "N m"),
            f(v(c["torque_constant_per_ampere_rms"]), 2, "N m/A"), f(v(c["back_emf_constant"]), 1, "V s/rad"),
            f(v(c["torque_constant"]) / v(c["back_emf_constant"]), 1),      # "1.5 times the 1.0 V s/rad is the 1.5 N m/A"
            f(v(c["torque"]), 0, "N m"), f(v(c["current_peak"]), 0, "A"), f(v(c["current_rms"]), 1, "A"),
            f(v(d["inputs"]["speed"]), 0, "rpm"), f(v(e["peak"]), 0, "V"), f(v(e["rms"]), 0, "V"), f(v(e["line_rms"]), 0, "V"),
            f(v(c["electrical_power"]) / 1e3, 2, "kW"),
            f(1e3 * v(m["ld"]), 0, "mH"), f(1e3 * v(m["lq"]), 0, "mH"), f"{v(m['mechanical_angle_between_d_and_q']):.1f}{DEGREE}",
            f(v(turned["magnet_torque"]), 1, "N m"), f(v(turned["reluctance_torque"]), 1, "N m"), f(v(turned["torque"]), 1, "N m"),
            f(v(other["torque"]), 1, "N m"),
            f(v(lim["dc_link_voltage"]), 0, "V"), f(v(lim["voltage_limit"]), 1, "V"), f(v(lim["voltage_needed"]), 1, "V"),
            f(100 * v(lim["back_emf_share_of_limit"]), 1, "%"), f(100 * v(lim["voltage_needed_share_of_limit"]), 1, "%"),
            f(v(lim["back_emf_reaches_limit_at"]), 0, "rpm"),
        ]

    def test_the_numbers_are_those_of_the_course_drive_and_of_its_plan(self):
        d, rated, table = lab.analyse(), drive.pm_rated(), drive.design()["pm_machine"]
        m, e, c, lim = d["machine"], d["back_emf"], d["constants"], d["limits"]
        # What the plan quotes: 0.25 Wb and four pole pairs give 1.5 N m/A; 30 N m takes 20 A peak (14.1 A RMS) on the q
        # axis; at 3000 rpm the back-EMF is 314 V peak per phase against the 462 V the inverter can give.
        self.assertEqual((f(v(m["flux_linkage"]), 2), m["pole_pairs"], f(v(c["torque_constant"]), 1), f(v(c["torque"]), 0), f(v(c["current_peak"]), 0),
                          f(v(c["current_rms"]), 1), f(v(d["inputs"]["speed"]), 0), f(v(e["peak"]), 0), f(v(lim["voltage_limit"]), 0)),
                         ("0.25", 4, "1.5", "30", "20", "14.1", "3000", "314", "462"))
        self.assertEqual(f(v(lim["voltage_limit"]), 1), "461.9")
        self.assertEqual(f(v(lim["voltage_needed"]), 1), "410.2")
        # They are the design's.
        self.assertEqual((v(m["flux_linkage"]), m["pole_pairs"], v(m["ld"]), v(m["lq"])), (drive.PM_FLUX, drive.PM_POLE_PAIRS, drive.PM_LD, drive.PM_LQ))
        self.assertEqual(v(d["inputs"]["speed"]), drive.PM_SPEED)
        self.assertEqual(v(c["current_peak"]), drive.pm_rated_current())
        self.assertAlmostEqual(v(c["torque"]), drive.PM_TORQUE)
        self.assertAlmostEqual(v(c["torque_constant"]), v(table["torque_constant"]))
        self.assertAlmostEqual(v(c["current_rms"]), rated["current_rms"])
        self.assertAlmostEqual(v(e["electrical_omega"]), rated["omega_electrical"])
        self.assertAlmostEqual(v(e["frequency"]), rated["frequency"])
        self.assertAlmostEqual(v(e["peak"]), rated["back_emf_peak"])
        self.assertAlmostEqual(v(e["line_rms"]), rated["back_emf_line_rms"])
        self.assertAlmostEqual(v(c["mechanical_power"]), rated["shaft_power"])
        self.assertEqual(v(lim["voltage_limit"]), drive.phase_voltage_limit())
        self.assertEqual(v(lim["dc_link_voltage"]), drive.INVERTER.v_dc)
        self.assertAlmostEqual(v(lim["voltage_needed"]), rated["voltage_rated"])
        # The speed at which the back-EMF alone reaches the limit is not the no-load limit of the design, which counts
        # a d-axis current at the current limit; the lesson uses the first and does not name the second.
        self.assertLess(v(lim["back_emf_reaches_limit_at"]), rated["no_load_speed_limit"])
        self.assertNotIn(f(rated["no_load_speed_limit"], 0), self.text())

    def test_it_agrees_with_the_lesson_that_showed_the_two_inductances_on_one_coil(self):
        m, r = lab.analyse()["machine"], first_lab.analyse()["reluctance"]
        self.assertEqual((v(m["ld"]), v(m["lq"])), (v(r["smallest_inductance"]), v(r["largest_inductance"])))
        self.assertEqual(v(lab.analyse()["constants"]["current_peak"]), v(r["current"]))

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        m, e, c, a, lim = d["machine"], d["back_emf"], d["constants"], d["d_axis"], d["limits"]
        # The q axis is a quarter of an electrical period from the d axis: 90 degrees over the pole pairs on the rotor.
        self.assertEqual(v(m["mechanical_angle_between_d_and_q"]) * m["pole_pairs"], 90.0)
        self.assertLess(v(m["ld"]), v(m["lq"]))
        # The electrical angular frequency is the pole pairs times that of the shaft; the peak of the back-EMF is w psi.
        self.assertAlmostEqual(v(e["electrical_omega"]), m["pole_pairs"] * v(e["mechanical_omega"]))
        self.assertAlmostEqual(v(e["peak"]), v(e["electrical_omega"]) * v(m["flux_linkage"]))
        # The three forms: RMS per phase is the peak over sqrt(2), line-to-line RMS is sqrt(3) times that.
        self.assertAlmostEqual(v(e["rms"]), v(e["peak"]) / math.sqrt(2.0))
        self.assertAlmostEqual(v(e["line_rms"]), v(e["rms"]) * math.sqrt(3.0))
        # Flux linkage and back-EMF of the three phases: a third of a period apart, the voltage zero where the flux
        # linkage is largest, and the three voltages add up to zero.
        rows = {v(row["angle"]): row for row in d["waveforms"]}
        self.assertAlmostEqual(v(rows[0.0]["flux_linkage"]["a"]), v(m["flux_linkage"]))
        self.assertEqual(v(rows[0.0]["back_emf"]["a"]), 0.0)
        self.assertAlmostEqual(v(rows[120.0]["flux_linkage"]["b"]), v(m["flux_linkage"]))
        self.assertAlmostEqual(v(rows[240.0]["flux_linkage"]["c"]), v(m["flux_linkage"]))
        self.assertAlmostEqual(abs(v(rows[90.0]["back_emf"]["a"])), v(e["peak"]))
        for row in rows.values():
            self.assertAlmostEqual(sum(v(x) for x in row["back_emf"].values()), 0.0, places=9)
        # One constant: the torque per ampere is 1.5 times the back-EMF constant, and the two sides carry the same power.
        self.assertAlmostEqual(v(c["torque_constant"]), 1.5 * v(c["back_emf_constant"]))
        self.assertAlmostEqual(v(c["back_emf_constant"]) * v(e["mechanical_omega"]), v(e["peak"]))
        self.assertAlmostEqual(v(c["torque_constant_per_ampere_rms"]) * v(c["current_rms"]), v(c["torque"]))
        self.assertAlmostEqual(v(c["electrical_power"]), 1.5 * v(e["peak"]) * v(c["current_peak"]))
        self.assertAlmostEqual(v(c["electrical_power"]), v(c["torque"]) * v(e["mechanical_omega"]))
        # The same current in three directions: a negative d-axis current adds reluctance torque, a positive one takes
        # as much away, and on the q axis there is none.
        on_q, turned, other = a["on_the_q_axis"], a["towards_negative_d"], a["towards_positive_d"]
        self.assertEqual(v(on_q["reluctance_torque"]), 0.0)
        self.assertLess(v(turned["i_d"]), 0.0)
        self.assertGreater(v(turned["reluctance_torque"]), 0.0)
        self.assertAlmostEqual(v(other["reluctance_torque"]), -v(turned["reluctance_torque"]))
        self.assertGreater(v(turned["torque"]), v(on_q["torque"]))
        self.assertLess(v(other["torque"]), v(on_q["torque"]))
        for case in (on_q, turned, other):
            self.assertAlmostEqual(math.hypot(v(case["i_d"]), v(case["i_q"])), v(c["current_peak"]))
            self.assertAlmostEqual(v(case["torque"]), drive.pm_torque(v(case["i_d"]), v(case["i_q"])))
            self.assertAlmostEqual(v(case["torque"]), v(case["magnet_torque"]) + v(case["reluctance_torque"]))
        self.assertEqual(v(turned["angle"]), float(self.GIVEN[0]))
        # Against the inverter: the limit is V_dc / sqrt(3); the back-EMF and the voltage needed lie inside it at the
        # rated point; at the speed where the back-EMF alone reaches it, the line-to-line peak is the DC-link voltage.
        self.assertAlmostEqual(v(lim["voltage_limit"]), v(lim["dc_link_voltage"]) / math.sqrt(3.0))
        self.assertLess(v(e["peak"]), v(lim["voltage_needed"]))
        self.assertLess(v(lim["voltage_needed"]), v(lim["voltage_limit"]))
        self.assertGreater(v(lim["back_emf_reaches_limit_at"]), v(d["inputs"]["speed"]))
        there = lab.analyse(speed_rpm=v(lim["back_emf_reaches_limit_at"]))["back_emf"]
        self.assertAlmostEqual(v(there["peak"]), v(lim["voltage_limit"]))
        self.assertAlmostEqual(v(there["line_peak"]), v(lim["dc_link_voltage"]))
        # What "Try it" asks to predict: at 6000 rpm and the same current the torque stays, the back-EMF doubles and
        # lies above the limit.
        fast = lab.analyse(speed_rpm=6000.0)
        self.assertAlmostEqual(v(fast["constants"]["torque"]), v(c["torque"]))
        self.assertAlmostEqual(v(fast["back_emf"]["peak"]), 2.0 * v(e["peak"]))
        self.assertGreater(v(fast["limits"]["back_emf_share_of_limit"]), 1.0)

    def test_the_lab_runs_and_refuses(self):
        result = lesson_checks.lab_runs_and_refuses(self, SCRIPT, ["--speed", "0"])
        self.assertEqual(result["inputs"]["speed"]["value"], drive.PM_SPEED)
        for bad in (["--speed", "-100"], ["--current", "0"], ["--current", "30"], ["--angle", "120"], ["--speed", "nan"]):
            self.assertEqual(lesson_checks.run_cli(SCRIPT, *bad).returncode, 2, bad)
        for good in (["--speed", "6000"], ["--angle", "30"]):
            self.assertEqual(lesson_checks.run_cli(SCRIPT, *good).returncode, 0, good)
        source = (lesson_checks.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIn("\nimport drive_design\n", source)
        for name in ("PM_POLE_PAIRS", "PM_FLUX", "PM_LD", "PM_LQ", "PM_RS", "PM_TORQUE", "PM_SPEED"):
            self.assertNotRegex(source, rf"(?m)^{name}\s*=", "the lab restates a parameter of the design")

    def test_self_check_answers(self):
        p, psi, v_dc = 3, 0.1, 300.0
        k = 1.5 * p * psi
        shaft = 2000.0 * math.pi / 30.0
        peak = p * shaft * psi
        limit = v_dc / math.sqrt(3.0)
        reluctance = 1.5 * p * (0.002 - 0.005) * -4.0 * 8.0
        fast = 8000.0 * math.pi / 30.0
        answers = [f(k, 2, "N m/A"), f(k * 10.0, 1, "N m"),
                   f(shaft, 1, "rad/s"), f(p * shaft, 1, "rad/s"), f(p * shaft / (2.0 * math.pi), 0, "Hz"), f(peak, 1, "V"),
                   f(peak * math.sqrt(3.0) / math.sqrt(2.0), 1, "V"),
                   f(limit, 1, "V"), f(limit / psi, 0, "rad/s"), f(limit / psi / p, 1, "rad/s"), f(limit / psi / p * 30.0 / math.pi, 0, "rpm"),
                   f(k * 8.0, 2, "N m"), f(reluctance, 2, "N m"), f(k * 8.0 + reluctance, 2, "N m"),
                   f(fast, 1, "rad/s"), f(p * fast, 0, "rad/s"), f(p * fast * psi, 1, "V"), f(p * fast * psi * math.sqrt(3.0), 1, "V")]
        self.assertGreater(p * fast * psi * math.sqrt(3.0), v_dc)
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("representative and assumed", "describe no product", "No AIPE tool is needed for this lesson.",
                                          "peak values per phase", "line-to-line RMS", "here it lies on the rotor flux", "through the diodes",
                                          "dq-frame-and-current-loop.md", "third-harmonic-injection-and-svm.md", "force-torque-and-back-emf.md",
                                          "windings-mmf-and-the-rotating-field.md", "synchronous-machine-field-and-reluctance-torque.md")),
                                  ("zh-CN", ("假设值", "不对应任何产品", "每相的峰值", "线电压有效值", "d 轴", "q 轴", "磁链", "反电动势", "转矩常数", "磁阻转矩",
                                             "极对数", "永磁体", "dq-frame-and-current-loop.zh-CN.md", "third-harmonic-injection-and-svm.zh-CN.md",
                                             "synchronous-machine-field-and-reluctance-torque.zh-CN.md"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
        self.assertTrue(any("assumed" in line for line in lab.analyse()["assumptions"]))
        # Lessons that do not exist yet are not announced.
        both = self.text() + self.text(language="zh-CN")
        for word in ("field weakening", "maximum torque per ampere", "弱磁控制", "最大转矩电流比"):
            self.assertFalse(word in both, word)
        # The foot names the previous lesson (the reading order itself is held by tests/test_reading_order.py).
        self.assertIn("Previous: [The synchronous machine: a rotor locked to the field](synchronous-machine-field-and-reluctance-torque.md).", self.text())
        self.assertIn("上一课：[同步电机：与旋转磁场同步的转子](synchronous-machine-field-and-reluctance-torque.zh-CN.md)。", self.text(language="zh-CN"))

    def test_every_frame_of_the_speed_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows, lim = d["against_speed"], d["limits"]
        data = self.manifest("md12-speed")
        self.assertEqual(len(rows), 12)
        self.assertEqual([v(r["speed"]) for r in rows], list(lab.SPEEDS))
        self.assertEqual(list(lab.SPEEDS), [500.0 * k for k in range(1, 13)])
        self.assertIn(drive.PM_SPEED, lab.SPEEDS)
        self.assertEqual([step["number"] for step in data["steps"]], [v(r["speed"]) for r in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], v(d["inputs"]["speed"]))
        values, wanted = [], []
        for row in rows:
            # A row of the table is the lab at that speed.
            alone = lab.analyse(speed_rpm=v(row["speed"]))
            self.assertAlmostEqual(v(row["back_emf_peak"]), v(alone["back_emf"]["peak"]))
            self.assertAlmostEqual(v(row["back_emf_line_rms"]), v(alone["back_emf"]["line_rms"]))
            self.assertAlmostEqual(v(row["share_of_limit"]), v(alone["limits"]["back_emf_share_of_limit"]))
            self.assertEqual(row["within_the_limit"], v(row["speed"]) <= v(lim["back_emf_reaches_limit_at"]))
            values.append(f(v(row["speed"]), 0, "rpm"))
            readouts = [f(v(row["back_emf_peak"]), 0, "V"), f(100 * v(row["share_of_limit"]), 1, "%"), f(v(row["back_emf_line_rms"]), 0, "V")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts},
                           "drawn": readouts + [values[-1], f(v(row["frequency"]), 0, "Hz"), f(v(lim["voltage_limit"]), 1, "V"),
                                                f(v(lim["voltage_needed"]), 1, "V"), f(v(lim["back_emf_reaches_limit_at"]), 0, "rpm")]})
        self.frames_show("md12-speed", values, wanted)
        # Each frame says on which side of the limit it stands, and the frames above it say what that means.
        for step, row in zip(data["steps"], rows):
            self.assertEqual("below the limit" in step["alt"]["en"], row["within_the_limit"], step["number"])
            self.assertEqual("above the limit" in step["alt"]["en"], not row["within_the_limit"], step["number"])
            self.assertEqual("低于极限" in step["alt"]["zh-CN"], row["within_the_limit"], step["number"])
            self.assertEqual("weakens the flux" in step["alt"]["en"], not row["within_the_limit"], step["number"])
        self.assertEqual([row["within_the_limit"] for row in rows], [True] * 8 + [False] * 4)


if __name__ == "__main__":
    unittest.main()
