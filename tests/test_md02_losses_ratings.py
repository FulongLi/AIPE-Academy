"""The lesson "Losses, efficiency and ratings: what a nameplate promises": its numbers are the lab's and the course
drive's, the statements it makes about them hold, its answers are recomputed, and every frame of the interactive
figure shows what the lab computes. The common checks are inherited."""
import math
import unittest

import lesson_checks
from lesson_checks import LessonChecks, f, v

import drive_design as drive  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import md_losses_ratings as lab  # noqa: E402
import md02_losses_ratings  # noqa: E402

LAB = "labs/machines-and-drives/md_losses_ratings.py"


class LossesEfficiencyAndRatings(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "losses-efficiency-and-ratings-of-machines", "curriculum/machines-and-drives/machine-fundamentals", "md.electromechanics"
    FIGURES = md02_losses_ratings
    GIVEN = ["100"]                 # the rise of continuous rated operation, in per cent of itself
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 20
    INTERACTIVE = ("md02-overload",)

    def quoted(self) -> list[str]:
        d = lab.analyse()
        p, r, t = d["point"], d["ratings"], d["thermal"]
        at, half_speed, speeds = d["against_current"]["at_the_speed"], d["against_current"]["at_half_the_speed"], d["against_speed"]
        return [
            f(v(r["voltage"]), 0, "V"), f(v(r["current"]), 0, "A"), f(v(p["armature_power"]) / 1e3, 2, "kW"), f(v(p["field_power"]), 0, "W"),
            f(v(p["input_power"]) / 1e3, 2, "kW"), f(drive.DC_RESISTANCE, 1, "Ω"), f(v(p["copper_loss"]), 0, "W"),
            f(v(p["friction_loss"]), 0, "W"), f(v(p["iron_loss"]), 0, "W"), f(v(p["shaft_power"]) / 1e3, 2, "kW"),
            f(100.0 * v(p["efficiency"]), 1, "%"), f(v(at[0]["total_loss"]), 0, "W"), f(v(speeds[0]["total_loss"]), 0, "W"),
            f(100.0 * v(at[50]["efficiency"]), 1, "%"), f(100.0 * v(at[25]["efficiency"]), 1, "%"),
            f(100.0 * v(half_speed[-1]["efficiency"]), 1, "%"), f(v(r["speed_rpm"]), 0, "rpm"),
            f(100.0 * v(d["inputs"]["preload"]), 0, "%"), f(v(t["rise_before_the_overload"]), 0, "%"), f(v(t["overload"]["overload"]), 1), f(v(t["overload"]["steady_rise"]), 0, "%"),
            f(v(t["time_constant_min"]), 0, "min"), f(v(t["overload"]["allowed_time_min"]), 1, "min"),
        ]

    def test_the_numbers_are_those_of_the_course_drive_and_of_its_plan(self):
        d, rated = lab.analyse(), drive.dc_rated()
        p, t = d["point"], d["thermal"]
        # What the plan quotes: 384 W in the armature, 157 W of friction, 150 W in the iron and 200 W for the field
        # beside 5.71 kW at the shaft: 86.5 %; a time constant of 20 min.
        self.assertEqual((f(v(p["copper_loss"]), 0), f(v(p["friction_loss"]), 0), f(v(p["iron_loss"]), 0), f(v(p["field_power"]), 0),
                          f(v(p["shaft_power"]) / 1e3, 2), f(100.0 * v(p["efficiency"]), 1), f(v(t["time_constant_min"]), 0)),
                         ("384", "157", "150", "200", "5.71", "86.5", "20"))
        self.assertAlmostEqual(v(p["copper_loss"]), rated["copper_loss"])
        self.assertAlmostEqual(v(p["friction_loss"]), rated["friction_loss"])
        self.assertAlmostEqual(v(p["iron_loss"]), drive.DC_IRON_LOSS)
        self.assertEqual(v(p["field_power"]), drive.DC_FIELD_POWER)
        self.assertAlmostEqual(v(p["shaft_power"]), rated["shaft_power"])
        self.assertAlmostEqual(v(p["efficiency"]), rated["efficiency"])
        self.assertAlmostEqual(v(p["armature_voltage"]), drive.DC_VOLTAGE)
        self.assertEqual(v(t["time_constant"]), drive.DC_THERMAL_TIME_CONSTANT)
        self.assertEqual(v(d["inputs"]["preload"]), drive.LOAD_SHARE)
        self.assertEqual((v(d["ratings"]["current"]), v(d["ratings"]["voltage"])), (drive.DC_CURRENT, drive.DC_VOLTAGE))
        self.assertAlmostEqual(v(d["ratings"]["speed_at_rated_voltage_without_current_rpm"]), drive.rpm(rated["no_load_omega"]))
        # The power across the air gap is the one of the lesson before this one.
        self.assertAlmostEqual(v(p["air_gap_power"]), rated["torque"] * rated["omega"])

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        p, t = d["point"], d["thermal"]
        at, half_speed, speeds = d["against_current"]["at_the_speed"], d["against_current"]["at_half_the_speed"], d["against_speed"]
        # The losses and the shaft power add up to the input, at every point the lab returns.
        for row in at + half_speed + speeds + [p]:
            self.assertAlmostEqual(v(row["shaft_power"]) + v(row["total_loss"]), v(row["input_power"]))
        # "It is the only loss of this machine that follows the load ... Half the current leaves a quarter of the loss."
        for key in ("iron_loss", "friction_loss", "field_power"):
            self.assertEqual({round(v(row[key]), 9) for row in at}, {round(v(p[key]), 9)})
        self.assertAlmostEqual(v(at[50]["copper_loss"]), 0.25 * v(at[100]["copper_loss"]))
        self.assertEqual(v(at[0]["copper_loss"]), 0.0)
        self.assertAlmostEqual(v(at[0]["total_loss"]), v(p["loss_that_does_not"]))
        # Against the speed: friction in proportion, iron loss with the square; both gone at standstill, nothing at the shaft.
        middle = speeds[len(speeds) // 2]
        self.assertAlmostEqual(v(middle["speed_share"]), 0.5)
        self.assertAlmostEqual(v(middle["friction_loss"]), 0.5 * v(speeds[-1]["friction_loss"]))
        self.assertAlmostEqual(v(middle["iron_loss"]), 0.25 * v(speeds[-1]["iron_loss"]))
        self.assertEqual((v(speeds[0]["friction_loss"]), v(speeds[0]["iron_loss"]), v(speeds[0]["efficiency"])), (0.0, 0.0, 0.0))
        self.assertAlmostEqual(v(speeds[0]["total_loss"]), v(p["copper_loss"]) + v(p["field_power"]))
        # The efficiency falls towards light load and towards low speed; "the copper loss stays while the output halves".
        self.assertGreater(v(at[100]["efficiency"]), v(at[50]["efficiency"]))
        self.assertGreater(v(at[50]["efficiency"]), v(at[25]["efficiency"]))
        self.assertGreater(v(at[100]["efficiency"]), v(half_speed[100]["efficiency"]))
        self.assertAlmostEqual(v(half_speed[100]["efficiency"]), v(middle["efficiency"]))
        self.assertAlmostEqual(v(middle["copper_loss"]), v(p["copper_loss"]))
        self.assertAlmostEqual(v(middle["air_gap_power"]), 0.5 * v(p["air_gap_power"]))
        # The rated voltage is used up at the rated speed with the rated current.
        self.assertAlmostEqual(v(d["ratings"]["constant"]) * v(d["ratings"]["speed"]) + drive.DC_RESISTANCE * v(d["ratings"]["current"]), v(d["ratings"]["voltage"]))
        # The overload: the rise would settle at the square of the multiple, and the formula of the lesson gives the time.
        row = t["overload"]
        self.assertAlmostEqual(v(t["rise_before_the_overload"]), 100.0 * drive.LOAD_SHARE ** 2)
        self.assertAlmostEqual(v(row["steady_rise"]), 100.0 * v(row["overload"]) ** 2)
        end, start = v(row["steady_rise"]), v(t["rise_before_the_overload"])
        self.assertAlmostEqual(v(row["allowed_time_min"]), v(t["time_constant_min"]) * math.log((end - start) / (end - 100.0)))
        self.assertAlmostEqual(100.0 * lab.rise(v(row["allowed_time"]), v(row["overload"]), drive.LOAD_SHARE), 100.0)
        self.assertAlmostEqual(100.0 * lab.integrated_rise(v(row["allowed_time"]), v(row["overload"]), drive.LOAD_SHARE), 100.0, places=3)
        # The harder the overload, the shorter it may last.
        times = [v(step["allowed_time"]) for step in t["steps"]]
        self.assertEqual(times, sorted(times, reverse=True))
        # What "Try it" asks to predict: from cold the same overload may last more than twice as long.
        cold = lab.analyse(preload=0.0)["thermal"]
        self.assertEqual(v(cold["rise_before_the_overload"]), 0.0)
        self.assertGreater(v(cold["overload"]["allowed_time"]), 2.0 * v(row["allowed_time"]))
        self.assertAlmostEqual(v(cold["overload"]["allowed_time"]), v(t["from_cold"]["allowed_time"]))

    def test_the_lab_runs_and_refuses(self):
        lesson_checks.lab_runs_and_refuses(self, LAB, ["--overload", "1"])
        for bad in (["--preload", "1.2"], ["--preload", "-0.1"], ["--current", "0"], ["--speed", "-5"], ["--overload", "0.8"]):
            self.assertEqual(lesson_checks.run_cli(LAB, *bad).returncode, 2, bad)

    def test_self_check_answers(self):
        answers = [f(150 + 60 + 40, 0, "W"), f(2000 - 250, 0, "W"), f(100.0 * 1750 / 2000, 1, "%"), f(200 * 1.5 ** 2, 0, "W"), f(200 * 0.5 ** 2, 0, "W"),
                   f(120 * 0.5 ** 2, 0, "W"), f(80 * 0.5, 0, "W"), f(1.3 ** 2, 2), f(100 * 0.5 ** 2, 0, "%"), f(100 * 2 ** 2, 0, "%"),
                   f((400 - 25) / (400 - 100), 2), f(30 * math.log((400 - 25) / (400 - 100)), 1, "min")]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("representative and assumed", "describe no product", "No AIPE tool is needed for this lesson.",
                                          "one time constant", "only source of heat", "the small torque of the iron loss left aside",
                                          "this design states none", "the design states no temperature")),
                                  ("zh-CN", ("假设值", "不对应任何产品", "只有一个时间常数", "热源只有电枢铜耗", "略去铁耗对应的那一小部分转矩",
                                            "本设计没有给出这个数值", "本设计没有给出温度", "机械损耗（摩擦）", "间歇性负载"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
        result = lab.analyse()
        self.assertTrue(any("assumed" in line for line in result["assumptions"]))
        self.assertTrue(any("No temperature is computed" in line for line in result["limitations"]))
        # The 80 % before the overload is the fan's share of the rated torque, taken as a share of the rated current, and the lab says so.
        self.assertEqual(f(100.0 * v(result["inputs"]["preload"]), 0, "%"), f(v(result["thermal"]["preload_share"]), 0, "%"))
        self.assertTrue(any("torque of the iron loss" in line and "left aside" in line for line in result["assumptions"]))
        self.assertIn("design does not state", result["ratings"]["what_each_limits"]["speed"])

    def test_every_frame_of_the_overload_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows = d["thermal"]["steps"]
        data = self.manifest("md02-overload")
        self.assertEqual(len(rows), 8)
        self.assertEqual([step["number"] for step in data["steps"]], [v(r["overload"]) for r in rows])
        self.assertEqual((data["steps"][0]["number"], data["steps"][-1]["number"]), (1.1, 2.5))
        self.assertEqual(data["steps"][data["default"]]["number"], v(d["inputs"]["overload"]))
        wanted = []
        for row in rows:
            readouts = [f(v(row["copper_loss"]), 0, "W"), f(v(row["steady_rise"]), 0, "%"), f(v(row["allowed_time_min"]), 1, "min")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": readouts + [f(v(row["current"]), 1, "A"), f(v(row["overload"]), 1)]})
        self.frames_show("md02-overload", [f"{v(r['overload']):.1f} \u00d7 rated" for r in rows], wanted)
        # The frames differ: no two steps show the same time.
        self.assertEqual(len({w["readouts"]["en"][2] for w in wanted}), len(wanted))


if __name__ == "__main__":
    unittest.main()
