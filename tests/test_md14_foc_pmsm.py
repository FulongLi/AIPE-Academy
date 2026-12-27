"""The lesson "Field-oriented control of the permanent-magnet machine": its numbers are the lab's and the course drive's,
the statements it makes about them hold, its answers are recomputed, and every frame of the interactive figure shows
what the lab computes. The common checks are inherited."""
import functools
import math
import unittest

import lesson_checks
from lesson_checks import LessonChecks, f, v

import drive_design as drive  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import control_cascaded as cascade  # noqa: E402
import md_dc_drive as dc_drive  # noqa: E402  (lesson 7: the same cascade on the DC machine)
import md_foc_pmsm as lab  # noqa: E402
import md14_foc_pmsm  # noqa: E402

DEGREE = "\u00b0"
OHM = "\u03a9"
LAB = "labs/machines-and-drives/md_foc_pmsm.py"


@functools.lru_cache(maxsize=None)
def result(*arguments) -> dict:
    return lab.analyse(*arguments)


class FieldOrientedControlOfPmsm(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "field-oriented-control-of-pmsm", "curriculum/machines-and-drives/drives-and-control", "md.foc"
    FIGURES = md14_foc_pmsm
    GIVEN = ["90"]                  # the phase margin an integrator alone would leave
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 20
    INTERACTIVE = ("md14-coupling",)
    LATIN_ALLOWED = ("rpm",)        # the unit of the speed, as the course writes it in both languages

    def quoted(self) -> list[str]:
        d = result()
        i, cl, sl, s, step, plain = d["inputs"], d["current_loops"], d["speed_loop"], d["start"], d["torque_step"], d["torque_step_without_decoupling"]
        rows = {v(row["speed"]): row for row in d["speeds"]}
        return [
            f(v(i["current_crossover"]), 1, "Hz"), f(v(i["speed_crossover"]), 2, "Hz"), f(v(i["current_limit"]), 1, "A"),
            f(v(i["voltage_limit"]), 1, "V"), f(v(i["torque_constant"]), 1, "N m/A"), f(v(i["rated_speed"]), 0, "rpm"),
            f(100.0 * v(i["torque_step"]), 0, "%"), f(100.0 * v(i["load_share"]), 0, "%"),
            f(v(cl["d"]["proportional_gain"]), 1, OHM), f(v(cl["q"]["proportional_gain"]), 1, OHM), f(v(cl["d"]["integral_gain"]), 0, OHM + "/s"),
            f(v(cl["d"]["phase_margin"]), 1) + DEGREE, f(v(cl["q"]["phase_margin"]), 1) + DEGREE, f(v(cl["back_emf_at_rated_speed"]), 1, "V"),
            f(1e3 * v(cl["d"]["time_constant"]), 0, "ms"),
            f(v(sl["proportional_gain"]), 2, "A s/rad"), f(v(sl["zero"]), 2, "Hz"), f(v(sl["margin_of_pi_and_inertia"]), 1) + DEGREE,
            f(v(sl["margin_with_fan_damping"]), 2) + DEGREE, f(v(sl["lag_of_current_loop_at_crossover"]), 2) + DEGREE, f(v(sl["phase_margin"]), 1) + DEGREE,
            f(v(step["torque_step"]), 0, "N m"), f(v(step["i_q_before"]), 1, "A"), f(v(step["i_q_after"]), 1, "A"),
            f(v(plain["coupling_voltage"]), 1, "V"), f(v(plain["i_d_deviation"]), 2, "A"), f(v(plain["i_d_at_end_of_window"]), 2, "A"),
            f(v(plain["i_q_sag"]), 2, "A"), f(v(rows[lab.STEP_SPEEDS[1]]["speed"]), 0, "rpm"), f(v(rows[lab.STEP_SPEEDS[1]]["i_d_deviation"]), 2, "A"),
            f(v(step["i_d_deviation"]), 2, "A"), f(1e3 * v(step["time_at_voltage_limit"]), 1, "ms"),
            f(v(s["torque_at_limit"]), 1, "N m"), f(v(s["run_up_time"]), 3, "s"), f(v(s["run_up_time_expected"]), 3, "s"),
            f(v(s["voltage_wanted_at_first"]), 0, "V"), f(v(s["end_i_q"]), 1, "A"), f(v(s["end_voltage"]), 1, "V"), f(v(s["voltage_reserve"]), 1, "V"),
        ]

    def test_the_numbers_are_those_of_the_course_drive_and_of_its_plan(self):
        d = result()
        i, cl, sl, s = d["inputs"], d["current_loops"], d["speed_loop"], d["start"]
        # What the plan quotes: 18.9 Ohm and 31.6 Ohm at 502.5 Hz, 1.26 A s/rad at 50.25 Hz, the start to 3000 rpm under 22.7 A peak.
        self.assertEqual((f(v(cl["d"]["proportional_gain"]), 1), f(v(cl["q"]["proportional_gain"]), 1), f(v(i["current_crossover"]), 1),
                          f(v(sl["proportional_gain"]), 2), f(v(i["speed_crossover"]), 2), f(v(s["speed_reference_rpm"]), 0), f(v(i["current_limit"]), 1)),
                         ("18.9", "31.6", "502.5", "1.26", "50.25", "3000", "22.7"))
        self.assertEqual((v(i["current_crossover"]), v(i["speed_crossover"]), v(i["current_limit"]), v(i["voltage_limit"])),
                         (drive.CURRENT_LOOP_CROSSOVER, drive.SPEED_LOOP_CROSSOVER, drive.pm_current_limit(), drive.phase_voltage_limit()))
        self.assertEqual((i["pole_pairs"], v(i["flux"]), v(i["ld"]), v(i["lq"]), v(i["resistance"]), v(i["inertia"])),
                         (drive.PM_POLE_PAIRS, drive.PM_FLUX, drive.PM_LD, drive.PM_LQ, drive.PM_RS, drive.PM_INERTIA))
        self.assertEqual((v(i["rated_torque"]), v(i["rated_speed"]), v(i["load_share"])), (drive.PM_TORQUE, drive.PM_SPEED, drive.LOAD_SHARE))
        self.assertEqual(v(i["switching_frequency"]), drive.INVERTER.f_sw)
        self.assertEqual(v(i["zero_ratio"]), cascade.ZERO_RATIO)
        self.assertAlmostEqual(v(i["torque_constant"]), v(drive.design()["pm_machine"]["torque_constant"]))
        self.assertAlmostEqual(v(i["fan_coefficient"]), drive.fan_coefficient(drive.PM_TORQUE, 0.0, drive.PM_SPEED * math.pi / 30.0))
        # The rules: the zero of each current PI on the pole of its axis, the inertia as the plant of the speed loop.
        w_i, w_s = 2.0 * math.pi * drive.CURRENT_LOOP_CROSSOVER, 2.0 * math.pi * drive.SPEED_LOOP_CROSSOVER
        for axis, inductance in (("d", drive.PM_LD), ("q", drive.PM_LQ)):
            self.assertAlmostEqual(v(cl[axis]["proportional_gain"]), w_i * inductance)
            self.assertAlmostEqual(v(cl[axis]["integral_gain"]), w_i * drive.PM_RS)
            self.assertAlmostEqual(v(cl[axis]["integral_gain"]) / v(cl[axis]["proportional_gain"]), 2.0 * math.pi * v(cl[axis]["plant_pole"]))
        self.assertAlmostEqual(v(sl["proportional_gain"]), w_s * drive.PM_INERTIA / (1.5 * drive.PM_POLE_PAIRS * drive.PM_FLUX))
        self.assertAlmostEqual(v(sl["zero"]), drive.SPEED_LOOP_CROSSOVER / cascade.ZERO_RATIO)
        self.assertAlmostEqual(v(sl["separation"]), 10.0)
        # The end of the start and of the torque step stand on the steady state of the design.
        rated = drive.pm_rated()
        self.assertAlmostEqual(v(s["end_torque"]), drive.LOAD_SHARE * drive.PM_TORQUE, places=3)
        self.assertAlmostEqual(v(s["end_voltage"]), drive.pm_voltage(0.0, v(s["end_i_q"]), drive.pm_omega()), places=2)
        step = d["torque_step"]
        self.assertAlmostEqual(v(step["i_q_after"]), rated["current_peak"])
        self.assertAlmostEqual(v(step["torque_after"]), drive.PM_TORQUE)
        self.assertAlmostEqual(v(step["end_voltage"]), rated["voltage_rated"], places=2)
        self.assertAlmostEqual(v(step["end_v_d"]), rated["v_d"], places=2)
        self.assertAlmostEqual(v(step["end_v_q"]), rated["v_q"], places=2)
        self.assertAlmostEqual(v(cl["back_emf_at_rated_speed"]), rated["back_emf_peak"])

    def test_the_cascade_is_that_of_the_dc_drive(self):
        # Lesson 7 computes the same cascade on the DC machine: the same crossovers, the same place of the zero, the same
        # model of the delay, and the same share of the rated torque as its step.
        other = dc_drive.analyse()
        d = result()
        self.assertEqual(v(other["inputs"]["current_crossover"]), v(d["inputs"]["current_crossover"]))
        self.assertEqual(v(other["inputs"]["speed_crossover"]), v(d["inputs"]["speed_crossover"]))
        self.assertEqual(v(other["speed_loop"]["zero"]), v(d["speed_loop"]["zero"]))
        self.assertEqual(abs(dc_drive.LOAD_STEP), lab.TORQUE_STEP)
        # With the zero on the plant pole the loop gain is nearly the same integrator with the same delay: the margins agree.
        for axis in ("d", "q"):
            self.assertAlmostEqual(v(d["current_loops"][axis]["phase_margin"]), v(other["current_loop"]["phase_margin"]), delta=0.1)
        self.assertAlmostEqual(v(d["speed_loop"]["lag_of_current_loop_at_crossover"]), v(other["speed_loop"]["lag_of_current_loop_at_crossover"]), delta=0.1)
        self.assertEqual(v(d["speed_loop"]["margin_of_pi_and_inertia"]), v(other["speed_loop"]["margin_of_pi_and_inertia"]))

    def test_statements_about_the_numbers_hold(self):
        d = result()
        i, cl, sl, s, step, plain = d["inputs"], d["current_loops"], d["speed_loop"], d["start"], d["torque_step"], d["torque_step_without_decoupling"]
        # The current loops: the delay takes its share of the 90 degrees, the same on both axes as the lesson prints it.
        for axis in ("d", "q"):
            self.assertLess(v(cl[axis]["phase_margin"]), 90.0)
            self.assertAlmostEqual(v(cl[axis]["phase_margin"]), 90.0 - 360.0 * drive.CURRENT_LOOP_CROSSOVER * v(cl["delay"]), delta=1.0)
            self.assertAlmostEqual(v(cl[axis]["crossover"]), drive.CURRENT_LOOP_CROSSOVER, delta=0.02 * drive.CURRENT_LOOP_CROSSOVER)
        self.assertEqual(f(v(cl["d"]["phase_margin"]), 1), f(v(cl["q"]["phase_margin"]), 1))
        self.assertEqual(v(cl["d"]["integral_gain"]), v(cl["q"]["integral_gain"]))
        # The speed loop: what the q-axis loop lags comes off the margin; the zero is a fifth of the crossover.
        # Its parts by name: the PI on the inertia alone leaves the arctangent of the zero ratio (the zero takes the rest
        # of the 90 degrees); at the actual crossover the fan's damping gives some of that back, and the closed
        # q-axis loop lags. As printed, with two decimals, the last two give the margin the lesson prints with one.
        self.assertAlmostEqual(v(sl["margin_of_pi_and_inertia"]), math.degrees(math.atan(cascade.ZERO_RATIO)))
        self.assertGreater(v(sl["margin_with_fan_damping"]), v(sl["margin_of_pi_and_inertia"]))
        self.assertGreater(v(sl["lag_of_current_loop_at_crossover"]), 0.0)
        self.assertAlmostEqual(v(sl["margin_with_fan_damping"]) - v(sl["lag_of_current_loop_at_crossover"]), v(sl["phase_margin"]))
        self.assertEqual(f(float(f(v(sl["margin_with_fan_damping"]), 2)) - float(f(v(sl["lag_of_current_loop_at_crossover"]), 2)), 1), f(v(sl["phase_margin"]), 1))
        self.assertGreater(v(sl["crossover"]), drive.SPEED_LOOP_CROSSOVER)             # "the real crossover" is not the one asked for
        # The dip of i_q the lesson quotes is the largest one below the reference after the first peak, not a value at the edge of the plot.
        edge = lab.torque_step(drive.PM_SPEED, decoupling=False)["trace"]["i_q"][lab.TRACE_PERIODS]
        self.assertLess(v(plain["i_q_after"]) - edge, 0.5 * v(plain["i_q_sag"]))
        # Decoupling halves the peak of i_d, no more: what collapses is how long the disturbance lasts.
        self.assertAlmostEqual(v(step["i_d_deviation"]) / v(plain["i_d_deviation"]), 0.5, delta=0.05)
        self.assertEqual(cascade.ZERO_RATIO, 5.0)
        # The torque step: 20 % of the rated torque is 6 N m and 4 A; at 3000 rpm it ends at the rated point.
        self.assertAlmostEqual(v(step["torque_step"]), lab.TORQUE_STEP * drive.PM_TORQUE)
        self.assertAlmostEqual(v(step["current_step"]) * v(i["torque_constant"]), v(step["torque_step"]))
        self.assertAlmostEqual(v(step["i_q_before"]) * v(i["torque_constant"]), drive.LOAD_SHARE * drive.PM_TORQUE)
        # Without decoupling: the coupled voltage is w L_q times the step; i_d rises, decays with L_d/R and is still there at the edge.
        self.assertAlmostEqual(v(plain["coupling_voltage"]), drive.pm_omega() * drive.PM_LQ * v(plain["current_step"]))
        self.assertGreater(v(plain["i_d_deviation"]), 0.0)
        self.assertAlmostEqual(v(plain["i_d_deviation"]), v(plain["i_d_deviation_estimate"]), delta=0.25 * v(plain["i_d_deviation_estimate"]))
        self.assertGreater(v(plain["i_d_at_end_of_window"]), 0.4 * v(plain["i_d_deviation"]))
        window = lab.TRACE_PERIODS * lab.TS
        self.assertAlmostEqual(window, 0.012, delta=1e-4)                  # the plot shows 12 ms, one time constant of the d axis
        self.assertAlmostEqual(v(cl["d"]["time_constant"]), drive.PM_LD / drive.PM_RS)
        self.assertGreater(v(plain["i_q_sag"]), 0.1 * v(plain["current_step"]))
        # With decoupling: less than half the deviation, and gone at the edge of the plot; not zero, and the limit is touched.
        self.assertLess(v(step["i_d_deviation"]), 0.5 * v(plain["i_d_deviation"]))
        self.assertGreater(v(step["i_d_deviation"]), 0.0)
        self.assertLess(v(step["time_of_i_d_deviation"]) + 6 * lab.TS, 1.1e-3)   # "within about a millisecond"
        self.assertLess(abs(v(step["i_d_at_end_of_window"])), 0.02 * v(plain["i_d_at_end_of_window"]))
        self.assertGreater(v(step["voltage_wanted"]), drive.phase_voltage_limit())
        self.assertAlmostEqual(v(step["peak_voltage"]), drive.phase_voltage_limit())
        self.assertGreater(v(step["time_at_voltage_limit"]), 0.0)
        # The start: at the limit, then no overshoot; the run-up time is that of the equation of motion at the limit current.
        self.assertAlmostEqual(v(s["torque_at_limit"]), drive.pm_torque(0.0, drive.pm_current_limit()))
        self.assertAlmostEqual(v(s["torque_at_limit"]), v(drive.design()["pm_machine"]["torque_at_limit_id_zero"]))
        self.assertAlmostEqual(v(s["run_up_time"]), v(s["run_up_time_expected"]), delta=0.03 * v(s["run_up_time_expected"]))
        self.assertGreater(v(s["run_up_time"]), v(s["run_up_time_expected"]))
        self.assertGreater(v(s["run_up_time_expected"]), v(s["run_up_time_without_load"]))
        self.assertEqual(v(s["overshoot"]), 0.0)
        self.assertGreater(v(s["voltage_wanted_at_first"]), v(s["peak_voltage"]))
        self.assertAlmostEqual(v(s["peak_voltage"]), drive.phase_voltage_limit())
        self.assertLess(v(s["last_time_at_voltage_limit"]), 1e-3)          # the limit is met in the first instants only
        self.assertLess(v(s["voltage_at_end_of_run_up"]), drive.phase_voltage_limit())
        self.assertLess(abs(v(s["largest_i_d"])), 0.01 * drive.pm_current_limit())   # "the d-axis current stays at zero"
        self.assertAlmostEqual(v(s["voltage_reserve"]), drive.phase_voltage_limit() - v(s["end_voltage"]))
        self.assertAlmostEqual(v(s["end_i_q"]), v(step["i_q_before"]), places=3)
        self.assertEqual(f(v(s["voltage_reserve"]), 1), f(float(f(drive.phase_voltage_limit(), 1)) - float(f(v(s["end_voltage"]), 1)), 1))
        # Every step of the speed: nothing at standstill, and more with every step.
        rows = d["speeds"]
        self.assertEqual([v(r["speed"]) for r in rows], list(lab.STEP_SPEEDS))
        self.assertEqual(list(lab.STEP_SPEEDS), [0.0, 500.0, 1000.0, 1500.0, 2000.0, 2500.0, 3000.0])
        self.assertEqual((v(rows[0]["coupling_voltage"]), v(rows[0]["i_d_deviation"])), (0.0, 0.0))
        for name in ("coupling_voltage", "i_d_deviation", "i_q_sag", "i_d_at_end_of_window"):
            values = [v(r[name]) for r in rows]
            self.assertEqual(values, sorted(values), name)
            self.assertEqual(len(set(f(value, 2) for value in values)), len(values), name)   # every frame reads differently
        for row in rows:
            self.assertAlmostEqual(v(row["i_q_after"]) - v(row["i_q_before"]), v(step["current_step"]))
            self.assertAlmostEqual(v(row["coupling_voltage"]), drive.pm_omega(v(row["speed"])) * drive.PM_LQ * v(step["current_step"]))
        self.assertEqual({key: rows[-1][key] for key in ("i_d_deviation", "i_q_sag", "coupling_voltage")},
                         {key: plain[key] for key in ("i_d_deviation", "i_q_sag", "coupling_voltage")})

    def test_what_try_it_asks_to_predict(self):
        d, half = result(), result(1500.0)
        a, b = d["torque_step_without_decoupling"], half["torque_step_without_decoupling"]
        self.assertAlmostEqual(v(b["coupling_voltage"]), 0.5 * v(a["coupling_voltage"]))
        self.assertAlmostEqual(v(b["i_d_deviation"]), 0.5 * v(a["i_d_deviation"]), delta=0.1 * v(a["i_d_deviation"]))
        self.assertEqual(v(half["torque_step"]["time_at_voltage_limit"]), 0.0)
        self.assertGreater(v(d["torque_step"]["time_at_voltage_limit"]), 0.0)
        self.assertEqual(half["start"], d["start"])                        # the start does not depend on the speed of the step
        # The third command: half the step couples half the voltage, and the table of the seven speeds is left out.
        small = result(drive.PM_SPEED, 0.1)
        self.assertAlmostEqual(v(small["torque_step_without_decoupling"]["coupling_voltage"]), 0.5 * v(a["coupling_voltage"]))
        self.assertEqual(small["speeds"], [])

    def test_the_lab_runs_and_refuses(self):
        printed = lesson_checks.lab_runs_and_refuses(self, LAB, ["--speed", "3500"])
        self.assertNotIn("trace", printed["start"])
        for bad in (["--speed", "-1"], ["--torque-step", "0"], ["--torque-step", "0.3"], ["--torque-step", "-0.1"]):
            self.assertEqual(lesson_checks.run_cli(LAB, *bad).returncode, 2, bad)
        self.assertIn("trace", lab.analyse(traces=True)["start"])
        self.assertIn("import drive_design", (lesson_checks.ROOT / LAB).read_text(encoding="utf-8"))

    def test_self_check_answers(self):
        omega = 3 * 2000 * math.pi / 30
        answers = [f(2 * math.pi * 800 * 0.002, 1, OHM), f(2 * math.pi * 800 * 0.005, 1, OHM), f(2 * math.pi * 800 * 0.2, 0, OHM + "/s"),
                   f(omega, 1, "rad/s"), f(-omega * 0.005 * 30, 1, "V"), f(omega * 0.1, 1, "V"), f(1.5 * 3 * 0.1, 2, "N m/A"),
                   f(2 * math.pi * 40 * 0.002 / 0.45, 2, "A s/rad"), f(0.45 * 40, 0, "N m"), f(18 / 0.002, 0, "rad/s²"),
                   f(2000 * math.pi / 30, 1, "rad/s"), f(2000 * math.pi / 30 / 9000, 3, "s"), f(1e3 * 0.002 / 0.2, 0, "ms"),
                   f(100 * math.exp(-1), 0, "%")]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("representative and assumed", "describe no product", "No AIPE tool is needed for this lesson.", "Clamping",
                                          "a position sensor measures it", "peak values of a phase", "still fed forward", "its direction kept",
                                          "no friction torque", "a question of its own", "after its first peak", "exactly known", "only halves",
                                          "Decoupling shortens the disturbance", "The position sensor gives the angle that both transforms use",
                                          "dc-drive-with-cascaded-control.md", "dq-frame-and-current-loop.md", "cascaded-loops-limits-and-anti-windup.md")),
                                  ("zh-CN", ("假设值", "不对应任何产品", "停止积分", "位置传感器", "每相的峰值", "方向不变", "没有摩擦转矩", "第一个峰值之后", "准确已知", "十倍频程", "解耦缩短扰动的时间",
                                             "dc-drive-with-cascaded-control.zh-CN.md", "cascaded-loops-limits-and-anti-windup.zh-CN.md"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
        lines = result()["assumptions"]
        self.assertTrue(any("assumed" in line for line in lines))
        self.assertTrue(any("torque step is derived from the design" in line for line in lines))
        self.assertTrue(any("position sensor" in line for line in lines))
        self.assertTrue(any("feed-forward of the back-EMF is kept" in line for line in lines))
        self.assertTrue(any("scaled back" in line for line in lines))

    def test_every_frame_of_the_speed_shows_what_the_lab_computes(self):
        rows = result()["speeds"]
        data = self.manifest("md14-coupling")
        self.assertEqual(len(rows), 7)
        self.assertEqual([step["number"] for step in data["steps"]], [v(r["speed"]) for r in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], lab.TAUGHT_SPEED)
        self.assertEqual(lab.TAUGHT_SPEED, drive.PM_SPEED)
        wanted = []
        for row in rows:
            readouts = [f(v(row["coupling_voltage"]), 1, "V"), f(v(row["i_d_deviation"]), 2, "A", sign=True), f(v(row["i_q_sag"]), 2, "A")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": readouts + [f"{v(row['speed']):.0f} rpm"]})
        self.frames_show("md14-coupling", [f"{v(r['speed']):.0f} rpm" for r in rows], wanted)
        # The third read-out is named for what it is: the largest dip of the q-axis current after its first peak.
        for step in data["steps"]:
            self.assertEqual(step["readouts"][2]["label"], {"en": "Largest dip of the q-axis current", "zh-CN": "q 轴电流的最大跌落"})
            for file, content in self.frame_texts("md14-coupling", step).items():
                self.assertIn("q 轴电流的最大跌落" if ".zh-CN." in file else "Largest dip of the q-axis current", content, file)
        # No curve leaves its plot: the axes hold every step.
        for row in rows:
            self.assertLess(max(row_trace := lab.torque_step(v(row["speed"]), decoupling=False)["trace"]["i_d"]), md14_foc_pmsm.D_RANGE[1])
            self.assertGreater(min(row_trace), md14_foc_pmsm.D_RANGE[0])
            rise = [value - v(row["i_q_before"]) for value in lab.torque_step(v(row["speed"]), decoupling=False)["trace"]["i_q"]]
            self.assertLess(max(rise), md14_foc_pmsm.Q_RANGE[1])
            self.assertGreater(min(rise), md14_foc_pmsm.Q_RANGE[0])


if __name__ == "__main__":
    unittest.main()
