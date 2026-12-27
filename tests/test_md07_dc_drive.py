"""The lesson "The DC drive: a current loop inside a speed loop": its numbers are the lab's and the course drive's, the
statements it makes about them hold, its answers are recomputed, and every frame of the interactive figure shows what
the lab computes. The common checks are inherited."""
import functools
import math
import unittest

import lesson_checks
from lesson_checks import LessonChecks, f, v

import drive_design as drive  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import control_cascaded as cascade  # noqa: E402
import md_dc_drive as lab  # noqa: E402
import md_load_quadrants as mechanical  # noqa: E402  (the lesson before: the run-up at the current limit)
import md07_dc_drive  # noqa: E402

DEGREE = "\u00b0"
OHM = "\u03a9"
LAB = "labs/machines-and-drives/md_dc_drive.py"


@functools.lru_cache(maxsize=None)
def result(*arguments) -> dict:
    return lab.analyse(*arguments)


class DcDriveWithCascadedControl(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "dc-drive-with-cascaded-control", "curriculum/machines-and-drives/drives-and-control", "md.drive-systems"
    FIGURES = md07_dc_drive
    GIVEN = ["90"]                  # the phase margin an integrator alone would leave
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 20
    INTERACTIVE = ("md07-speed",)

    def quoted(self) -> list[str]:
        d = result()
        i, c, cl, sl, s, n, step = d["inputs"], d["chopper"], d["current_loop"], d["speed_loop"], d["start"], d["start_without_anti_windup"], d["load_step"]
        rows = {v(row["crossover_asked"]): row for row in d["crossovers"]}
        slow, fast = rows[lab.SPEED_CROSSOVERS[0]], rows[lab.SPEED_CROSSOVERS[-1]]
        return [
            f(v(c["dc_link_voltage"]), 0, "V"), f(v(c["rated_voltage"]), 0, "V"), f(v(c["modulation_index"]), 2),
            f(v(i["current_limit"]), 0, "A"), f(v(i["current_crossover"]), 1, "Hz"), f(v(i["speed_crossover"]), 2, "Hz"),
            f(1e3 * v(i["inductance"]), 0, "mH"), f(v(i["inertia"]), 2, "kg m²"), f(v(i["constant"]), 1, "N m/A"),
            f(v(cl["plant_pole"]), 1, "Hz"), f(v(cl["proportional_gain"]), 1, OHM), f(v(cl["integral_gain"]), 0, OHM + "/s"),
            f(v(cl["phase_margin"]), 1) + DEGREE, f(v(i["switching_frequency"]) / 1e3, 2, "kHz"), f(v(cl["crossover"]), 1, "Hz"),
            f(v(sl["proportional_gain"]), 1, "A s/rad"), f(v(sl["zero"]), 2, "Hz"), f(v(sl["integral_gain"]), 0, "A/rad"),
            f(v(sl["margin_of_pi_and_inertia"]), 1) + DEGREE, f(v(sl["crossover"]), 1, "Hz"), f(v(sl["margin_with_fan_damping"]), 1) + DEGREE,
            f(v(sl["lag_of_current_loop_at_crossover"]), 1) + DEGREE, f(v(sl["phase_margin"]), 1) + DEGREE,
            f(abs(v(step["torque_step"])), 2, "N m"), f(100.0 * abs(v(d["inputs"]["load_step"])), 0, "%"), f(v(step["peak_deviation"]), 2, "rad/s"),
            f(v(step["current_before"]), 1, "A"), f(v(step["current_after"]), 1, "A"),
            f(v(slow["crossover_asked"]), 0, "Hz"), f(v(slow["peak_deviation"]), 2, "rad/s"),
            f(v(fast["crossover_asked"]), 0, "Hz"), f(v(fast["peak_deviation"]), 2, "rad/s"), f(v(fast["phase_margin"]), 1) + DEGREE,
            f(v(s["speed_reference"]), 1, "rad/s"), f(v(s["run_up_time"]), 3, "s"), f(v(s["speed_at_end_of_limit"]), 1, "rad/s"),
            f(v(s["time_to_that_speed_at_constant_limit"]), 3, "s"), f(v(s["time_to_rated_speed_at_constant_limit"]), 2, "s"),
            f(v(s["current_behind_reference"]), 2, "A"), f(v(s["voltage_wanted_at_first"]), 0, "V"), f(v(s["peak_voltage"]), 0, "V"),
            f(v(s["end_current"]), 1, "A"), f(v(s["end_voltage"]), 1, "V"),
            f(v(n["peak_speed"]), 1, "rad/s"), f(v(n["time_above_reference"]), 2, "s"), f(v(n["voltage_held_by_the_limit"]), 0, "V"),
        ]

    def test_the_numbers_are_those_of_the_course_drive_and_of_its_plan(self):
        d = result()
        i, cl, sl = d["inputs"], d["current_loop"], d["speed_loop"]
        # What the plan quotes: a current loop at 502.5 Hz needs 63.1 Ohm, a speed loop at 50.25 Hz needs 13.2 A s/rad; the 16 A limit.
        self.assertEqual((f(v(i["current_crossover"]), 1), f(v(cl["proportional_gain"]), 1), f(v(i["speed_crossover"]), 2),
                          f(v(sl["proportional_gain"]), 1), f(v(i["current_limit"]), 0)), ("502.5", "63.1", "50.25", "13.2", "16"))
        self.assertEqual((v(i["current_crossover"]), v(i["speed_crossover"]), v(i["current_limit"])),
                         (drive.CURRENT_LOOP_CROSSOVER, drive.SPEED_LOOP_CROSSOVER, drive.DC_CURRENT))
        self.assertEqual((v(i["resistance"]), v(i["inductance"]), v(i["constant"]), v(i["inertia"])),
                         (drive.DC_RESISTANCE, drive.DC_INDUCTANCE, drive.DC_CONSTANT, drive.DC_INERTIA))
        self.assertEqual(v(d["chopper"]["dc_link_voltage"]), drive.INVERTER.v_dc)
        self.assertEqual(v(i["switching_frequency"]), drive.INVERTER.f_sw)
        self.assertEqual(v(i["zero_ratio"]), cascade.ZERO_RATIO)
        # The rules: the zero of the current PI on the plant pole, the inertia as the plant of the speed loop.
        w_i, w_s = 2.0 * math.pi * drive.CURRENT_LOOP_CROSSOVER, 2.0 * math.pi * drive.SPEED_LOOP_CROSSOVER
        self.assertAlmostEqual(v(cl["proportional_gain"]), w_i * drive.DC_INDUCTANCE)
        self.assertAlmostEqual(v(cl["integral_gain"]), w_i * drive.DC_RESISTANCE)
        self.assertAlmostEqual(v(cl["integral_gain"]) / v(cl["proportional_gain"]), 2.0 * math.pi * v(cl["plant_pole"]))
        self.assertAlmostEqual(v(sl["proportional_gain"]), w_s * drive.DC_INERTIA / drive.DC_CONSTANT)
        self.assertAlmostEqual(v(sl["zero"]), drive.SPEED_LOOP_CROSSOVER / cascade.ZERO_RATIO)
        self.assertAlmostEqual(v(sl["separation"]), 10.0)
        # The start and the load step stand on the rated point and the fan load of the design.
        rated = drive.dc_rated()
        self.assertAlmostEqual(v(d["start"]["speed_reference"]), rated["omega"])
        self.assertAlmostEqual(v(d["start"]["end_torque"]), drive.LOAD_SHARE * rated["torque"], places=6)
        self.assertAlmostEqual(v(d["load_step"]["torque_step"]), -(1.0 - drive.LOAD_SHARE) * rated["torque"])

    def test_statements_about_the_numbers_hold(self):
        d = result()
        c, cl, sl, s, n, step = d["chopper"], d["current_loop"], d["speed_loop"], d["start"], d["start_without_anti_windup"], d["load_step"]
        i = d["inputs"]
        # The chopper: the rated voltage is half the link, and the two legs' duty ratios differ by the modulation index.
        self.assertAlmostEqual(v(c["modulation_index"]) * v(c["dc_link_voltage"]), v(c["rated_voltage"]))
        self.assertAlmostEqual(v(c["duty_of_first_leg"]) - v(c["duty_of_second_leg"]), v(c["modulation_index"]))
        # The current loop: the delay takes its share of the 90 degrees; one and a half periods is the usual estimate.
        self.assertLess(v(cl["phase_margin"]), 90.0)
        self.assertAlmostEqual(v(cl["phase_margin"]), 90.0 - 360.0 * drive.CURRENT_LOOP_CROSSOVER * v(cl["delay"]), delta=1.0)
        self.assertAlmostEqual(v(cl["crossover"]), drive.CURRENT_LOOP_CROSSOVER, delta=0.02 * drive.CURRENT_LOOP_CROSSOVER)
        self.assertAlmostEqual(v(cl["lag_read_from_simulation"]), v(cl["lag_at_design_crossover"]), places=3)
        self.assertEqual(v(cl["delay"]) * v(i["switching_frequency"]), v(cl["delay_in_switching_periods"]))   # "one and a half switching periods"
        self.assertEqual(v(cl["delay_in_switching_periods"]), 1.5)
        # The speed loop: the PI on k/(J s) alone leaves the arctangent of five; the fan's damping adds to it; what the
        # current loop lags comes off. The margins are read at the actual crossovers, a little above those asked for.
        self.assertAlmostEqual(v(sl["margin_of_pi_and_inertia"]), math.degrees(math.atan(5.0)))
        self.assertEqual(cascade.ZERO_RATIO, 5.0)
        self.assertGreater(v(sl["margin_with_fan_damping"]), v(sl["margin_of_pi_and_inertia"]))
        self.assertAlmostEqual(v(sl["damping_of_fan"]), 2.0 * (drive.LOAD_SHARE * drive.dc_rated()["torque"] - drive.DC_FRICTION) / drive.dc_rated()["omega"])
        self.assertAlmostEqual(v(sl["margin_with_fan_damping"]) - v(sl["lag_of_current_loop_at_crossover"]), v(sl["phase_margin"]))
        self.assertEqual(f(v(sl["margin_with_fan_damping"]), 1), f(float(f(v(sl["phase_margin"]), 1)) + float(f(v(sl["lag_of_current_loop_at_crossover"]), 1)), 1))
        self.assertTrue(drive.SPEED_LOOP_CROSSOVER < v(sl["crossover"]) < 1.05 * drive.SPEED_LOOP_CROSSOVER)
        self.assertTrue(drive.CURRENT_LOOP_CROSSOVER < v(cl["crossover"]) < 1.05 * drive.CURRENT_LOOP_CROSSOVER)
        # "the rules ignore the integral part": at the frequency asked for, the PI is more than its proportional gain.
        self.assertGreater(abs(1.0 + v(sl["zero"]) / (1j * drive.SPEED_LOOP_CROSSOVER)), 1.0)
        self.assertGreater(v(cl["plant_pole"]), 10.0 * v(sl["mechanical_pole"]))    # the armature is the fast part of the plant
        # The load step: the current follows the torque, the speed comes back; "at most" is the peak.
        self.assertAlmostEqual(v(step["current_before"]) - v(step["current_after"]), -v(step["torque_step"]) / drive.DC_CONSTANT)
        self.assertGreater(v(step["peak_deviation"]), 0.0)
        self.assertLess(v(step["swing_back"]), 0.01 * v(step["peak_deviation"]))
        # The start: at the limit, then no overshoot with clamping; the run-up time is that of the equation of motion.
        to_that, to_rated = v(s["time_to_that_speed_at_constant_limit"]), v(s["time_to_rated_speed_at_constant_limit"])
        self.assertAlmostEqual(v(s["run_up_time"]), to_that, delta=0.02 * to_that)
        self.assertTrue(to_that < v(s["run_up_time"]) < to_rated)
        # The speed at which the reference leaves the limit: the reference less the limit over the proportional gain.
        self.assertAlmostEqual(v(s["speed_at_end_of_limit"]), v(s["speed_reference"]) - drive.DC_CURRENT / v(sl["proportional_gain"]))
        self.assertAlmostEqual(v(s["speed_at_end_of_limit_simulated"]), v(s["speed_at_end_of_limit"]), delta=0.05)
        # The lesson on the mechanical side computes the same run-up to rated speed at the limit current: one number.
        before = mechanical.analyse()["start"]
        self.assertEqual(v(before["limit"]), drive.DC_CURRENT)
        self.assertAlmostEqual(to_rated, v(before["time_to_rated_speed"]), delta=1e-3)
        self.assertEqual(f(to_rated, 2, "s"), f(v(before["time_to_rated_speed"]), 2, "s"))
        self.assertAlmostEqual(v(s["current_behind_reference"]), v(s["current_behind_reference_expected"]), delta=0.01)
        self.assertLess(abs(v(s["overshoot"])), 1e-3)
        self.assertLess(v(s["peak_current"]), 1.01 * drive.DC_CURRENT)
        self.assertGreater(v(s["voltage_wanted_at_first"]), v(s["peak_voltage"]))
        self.assertEqual(v(s["peak_voltage"]), drive.INVERTER.v_dc)
        self.assertAlmostEqual(v(s["end_voltage"]), drive.DC_RESISTANCE * v(s["end_current"]) + drive.DC_CONSTANT * v(s["end_speed"]), places=3)
        self.assertLess(v(s["end_voltage"]), drive.DC_VOLTAGE)
        self.assertAlmostEqual(v(s["end_current"]), v(step["current_before"]), places=6)
        # Without anti-windup the speed runs on to where the limit current carries the fan, and stays above the reference.
        self.assertAlmostEqual(v(n["peak_speed"]), v(n["speed_held_by_the_limit"]), delta=0.01)
        self.assertGreater(v(n["time_above_reference"]), 3.0 * v(s["run_up_time"]))
        self.assertAlmostEqual(drive.DC_CONSTANT * drive.DC_CURRENT, drive.DC_FRICTION + (drive.LOAD_SHARE * drive.dc_rated()["torque"] - drive.DC_FRICTION)
                               * (v(n["speed_held_by_the_limit"]) / drive.dc_rated()["omega"]) ** 2)       # 16 A balances the fan load there
        self.assertAlmostEqual(v(n["voltage_held_by_the_limit"]), drive.DC_RESISTANCE * drive.DC_CURRENT + drive.DC_CONSTANT * v(n["speed_held_by_the_limit"]))
        self.assertTrue(drive.DC_VOLTAGE < v(n["voltage_held_by_the_limit"]) < drive.INVERTER.v_dc)    # the bridge can, the rating would not
        self.assertAlmostEqual(v(n["highest_voltage_at_the_limit"]), v(n["voltage_held_by_the_limit"]), delta=0.05)   # and the run reaches it
        self.assertGreater(v(n["time_at_current_limit"]), v(n["time_above_reference"]))               # at the limit until the integrator has unwound
        # The load step is a removal: the same step the other way needs the whole rated current and is refused.
        self.assertAlmostEqual(v(step["current_before"]) + (v(step["current_before"]) - v(step["current_after"])), drive.DC_CURRENT)
        # Every step of the crossover: a faster loop is stiffer and has less margin; the gain goes with the crossover.
        rows = d["crossovers"]
        self.assertEqual([v(r["crossover_asked"]) for r in rows], list(lab.SPEED_CROSSOVERS))
        for name in ("phase_margin", "peak_deviation", "time_to_return", "margin_with_fan_damping"):
            values = [v(r[name]) for r in rows]
            self.assertEqual(values, sorted(values, reverse=True), name)
        for row in rows:
            self.assertAlmostEqual(v(row["proportional_gain"]) / v(row["crossover_asked"]), v(sl["proportional_gain"]) / drive.SPEED_LOOP_CROSSOVER)
            self.assertGreater(v(row["phase_margin"]), 60.0)
            self.assertEqual(v(row["margin_of_pi_and_inertia"]), v(sl["margin_of_pi_and_inertia"]))
            self.assertLess(v(row["peak_deviation"]), md07_dc_drive.SPEED_TOP)                 # no curve leaves the plot of the whole response
            self.assertLess(v(row["time_to_return"]), 1e-3 * md07_dc_drive.WHOLE[1])         # and every return lies inside it
        # What the note of the interactive figure says: the slow loops keep more than the PI on the inertia alone.
        self.assertTrue(all(v(r["phase_margin"]) > v(sl["margin_of_pi_and_inertia"]) for r in rows[:2]))
        self.assertTrue(all(v(r["phase_margin"]) < v(sl["margin_of_pi_and_inertia"]) for r in rows[2:]))
        self.assertEqual(next(r for r in rows if v(r["crossover_asked"]) == drive.SPEED_LOOP_CROSSOVER), step)

    def test_what_try_it_asks_to_predict(self):
        d, fast = result(), result(150.0)
        ratio = 150.0 / drive.SPEED_LOOP_CROSSOVER
        self.assertAlmostEqual(v(fast["speed_loop"]["proportional_gain"]), ratio * v(d["speed_loop"]["proportional_gain"]))
        self.assertAlmostEqual(v(d["load_step"]["peak_deviation"]) / v(fast["load_step"]["peak_deviation"]), ratio, delta=0.1 * ratio)
        self.assertAlmostEqual(v(fast["start"]["run_up_time"]), v(d["start"]["run_up_time"]), delta=0.02 * v(d["start"]["run_up_time"]))
        # The third command: the whole load taken off leaves no current to carry.
        off = result(drive.SPEED_LOOP_CROSSOVER, -0.8)
        self.assertAlmostEqual(v(off["load_step"]["current_after"]), 0.0, places=6)
        self.assertEqual(off["crossovers"], [])

    def test_the_lab_runs_and_refuses(self):
        printed = lesson_checks.lab_runs_and_refuses(self, LAB, ["--speed-crossover", "600"])
        self.assertNotIn("trace", printed["start"])
        for bad in (["--speed-crossover", "-1"], ["--load-step", "0"], ["--load-step", "0.2"], ["--load-step", "0.19"], ["--load-step", "-0.9"]):
            self.assertEqual(lesson_checks.run_cli(LAB, *bad).returncode, 2, bad)
        self.assertIn("trace", lab.analyse(traces=True)["start"])

    def test_self_check_answers(self):
        gain = 2 * math.pi * 80 * 0.02 / 0.8
        answers = [f(2 * math.pi * 1000 * 0.005, 1, OHM), f(2 * math.pi * 1000 * 0.5, 0, OHM + "/s"), f(gain, 1, "A s/rad"),
                   f(float(f(gain, 1)) * 0.5, 1, "A"), f(78 - 9, 0) + DEGREE, f(0.8 * 20, 0, "N m"), f(0.8 * 20 / 0.02, 0, "rad/s²"),
                   f(300 / (0.8 * 20 / 0.02), 3, "s"), f(-150 / 600, 2), f(-150 * 10, 0, "W")]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("representative and assumed", "describe no product", "No AIPE tool is needed for this lesson.", "Clamping",
                                          "cascaded-loops-limits-and-anti-windup.md", "dq-frame-and-current-loop.md", "single-phase-inverter-and-pwm.md",
                                          "mechanical-load-and-four-quadrant-operation.md", "one and a half switching periods", "V/A", r"T_\mathrm{L}")),
                                  ("zh-CN", ("假设值", "不对应任何产品", "停止积分", "积分饱和：积分器持续累积", "电流限幅", "课程传动系统", "十倍频程",
                                             "cascaded-loops-limits-and-anti-windup.zh-CN.md", "mechanical-load-and-four-quadrant-operation.zh-CN.md"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
        self.assertNotRegex(self.text(language="zh-CN"), "十倍频(?!程)")
        self.assertTrue(any("assumed" in line for line in result()["assumptions"]))
        self.assertTrue(any("load step is derived from the design" in line for line in result()["assumptions"]))

    def test_every_frame_of_the_crossover_shows_what_the_lab_computes(self):
        rows = result()["crossovers"]
        data = self.manifest("md07-speed")
        self.assertEqual(len(rows), 8)
        self.assertEqual([step["number"] for step in data["steps"]], [v(r["crossover_asked"]) for r in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], drive.SPEED_LOOP_CROSSOVER)
        wanted = []
        for row in rows:
            readouts = [f(v(row["proportional_gain"]), 1, "A s/rad"), f(v(row["phase_margin"]), 1) + DEGREE, f(v(row["peak_deviation"]), 2, "rad/s", sign=True)]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts},
                           "drawn": readouts + [f"{v(row['crossover_asked']):g} Hz", f(v(row["current_before"]), 1), f(v(row["current_after"]), 1),
                                                f(1e3 * v(row["time_to_return"]), 0, "ms"), f(v(row["margin_of_pi_and_inertia"]), 1) + DEGREE]})
        self.frames_show("md07-speed", [f"{v(r['crossover_asked']):g} Hz" for r in rows], wanted)
        # A frame whose curve leaves the enlarged plot says so (the plot of the whole response holds every curve).
        for step, row in zip(data["steps"], rows):
            for name, content in self.frame_texts("md07-speed", step).items():
                self.assertEqual(v(row["peak_deviation"]) > md07_dc_drive.ZOOM_TOP, ("leaves this plot" in content) or ("超出本图" in content), name)
        self.assertEqual([v(row["peak_deviation"]) > md07_dc_drive.ZOOM_TOP for row in rows], [True, True] + [False] * 6)


if __name__ == "__main__":
    unittest.main()
