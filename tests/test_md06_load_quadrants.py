"""The lesson "The mechanical side: load, inertia and four quadrants": its numbers are the lab's and the course
drive's, the statements it makes about them hold, its answers are recomputed, and every frame of the interactive
figure shows what the lab computes. The common checks are inherited."""
import math
import unittest

import lesson_checks
from lesson_checks import LessonChecks, MINUS, f, v

import drive_design as drive  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import md_load_quadrants as lab  # noqa: E402
import md06_load_quadrants  # noqa: E402

LAB = "labs/machines-and-drives/md_load_quadrants.py"


class MechanicalLoadAndFourQuadrants(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "mechanical-load-and-four-quadrant-operation", "curriculum/machines-and-drives/drives-and-control", "md.drive-systems"
    FIGURES = md06_load_quadrants
    GIVEN: list[str] = []
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 20
    INTERACTIVE = ("md06-start",)
    LATIN_ALLOWED = ("rpm",)        # the unit of the speed, as the course writes it in both languages

    def quoted(self) -> list[str]:
        d = lab.analyse()
        m, load, start, point, stop = d["machine"], d["load"], d["start"], d["operating_point"], d["stop"]
        ten = d["steps"][0]
        return [
            f(v(m["constant"]), 1, "N m/A"), f(v(m["rated_current"]), 0, "A"), f(v(m["rated_torque"]), 1, "N m"),
            f(v(m["rated_speed_rpm"]), 0, "rpm"), f(v(m["rated_speed"]), 1, "rad/s"),
            f(v(load["torque_at_rated_speed"]), 2, "N m"), f(100.0 * v(load["share_of_rated_torque"]), 0, "%"),
            f(v(load["current_it_needs_at_rated_speed"]), 1, "A"), f(v(load["friction"]), 1, "N m"),
            f(v(start["torque_left_at_rated_speed"]), 2, "N m"), f(v(d["inputs"]["inertia"]), 2, "kg m²"),
            f(v(start["estimate_without_load"]), 2, "s"), f(v(start["time_to_rated_speed"]), 2, "s"),
            f(v(ten["limit"]), 0, "A"), f(v(ten["settles_at_rpm"]), 0, "rpm"),
            f(drive.DC_VOLTAGE, 0, "V"), f(v(point["speed_rpm"]), 0, "rpm"), f(v(point["torque"]), 1, "N m"),
            f(v(point["slope_of_the_load_torque"]), 2, "N m"), f(-v(point["slope_of_the_motor_torque"]), 2, "N m"),
            f(v(d["quadrants"]["power_at_rated_torque_and_speed"]) / 1e3, 2, "kW"),
            f(v(stop["kinetic_energy"]) / 1e3, 2, "kJ"), f(v(stop["braking"]["time"]), 2, "s"),
            f(v(stop["braking"]["energy_into_the_machine"]) / 1e3, 2, "kJ"), f(v(stop["braking"]["energy_into_the_load"]) / 1e3, 2, "kJ"),
            f(v(stop["braking"]["energy_at_the_terminals"]) / 1e3, 2, "kJ"),
            f(v(stop["braking"]["speed_below_which_the_supply_still_feeds_in"]), 0, "rad/s"),
            f(v(stop["iron_loss_torque_at_rated_speed_left_out"]), 2, "N m"),
            f(v(stop["coasting"]["time"]), 1, "s"), f(v(d["gear"]["ratio"]), 0),
        ]

    def test_the_numbers_are_those_of_the_course_drive_and_of_its_plan(self):
        d, rated = lab.analyse(), drive.dc_rated()
        m, load, start, stop = d["machine"], d["load"], d["start"], d["stop"]
        # What the plan quotes: a fan load of 80 % of the rated torque at rated speed, 0.10 kg m2, the 16 A limit,
        # 1.23 kJ of kinetic energy; an interactive figure of seven steps from 10 A to 16 A.
        self.assertEqual((f(100.0 * v(load["share_of_rated_torque"]), 0), f(v(d["inputs"]["inertia"]), 2), f(v(d["inputs"]["limit"]), 0),
                          f(v(stop["kinetic_energy"]) / 1e3, 2)), ("80", "0.10", "16", "1.23"))
        self.assertEqual(lab.LIMITS, (10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0))
        # What the integrator's notes quote: 30.72 N m at rated speed, which needs 12.8 A.
        self.assertEqual((f(v(load["torque_at_rated_speed"]), 2), f(v(d["least_limit_that_reaches_rated_speed"]), 1)), ("30.72", "12.8"))
        # The design.
        self.assertEqual((v(d["inputs"]["limit"]), v(d["inputs"]["inertia"]), v(d["inputs"]["ratio"])), (drive.DC_CURRENT, drive.DC_INERTIA, drive.GEAR_RATIO))
        self.assertEqual((v(m["constant"]), v(load["friction"])), (drive.DC_CONSTANT, drive.DC_FRICTION))
        self.assertAlmostEqual(v(m["rated_torque"]), rated["torque"])
        self.assertAlmostEqual(v(m["rated_speed"]), rated["omega"])
        self.assertAlmostEqual(v(stop["kinetic_energy"]), rated["kinetic_energy"])
        self.assertAlmostEqual(v(load["fan_coefficient"]), drive.fan_coefficient(rated["torque"], drive.DC_FRICTION, rated["omega"]))
        self.assertAlmostEqual(v(load["torque_at_rated_speed"]), drive.LOAD_SHARE * rated["torque"])
        self.assertAlmostEqual(v(start["torque"]), drive.DC_CONSTANT * drive.DC_CURRENT)
        # The line of the machine at rated voltage is the one of the design: no-load speed and stall torque.
        self.assertAlmostEqual(v(d["operating_point"]["no_load_speed_rpm"]), drive.rpm(rated["no_load_omega"]))
        self.assertAlmostEqual(v(d["operating_point"]["torque_at_standstill"]), drive.DC_CONSTANT * rated["stall_current"])
        self.assertAlmostEqual(lab.motor_torque(rated["omega"]), rated["torque"])

    def test_statements_about_the_numbers_hold(self):
        d, rated = lab.analyse(), drive.dc_rated()
        load, start, point, stop, steps = d["load"], d["start"], d["operating_point"], d["stop"], d["steps"]
        kf, omega = v(load["fan_coefficient"]), rated["omega"]
        # The start: the stepped time is the closed form; it lies between the two estimates the lab gives.
        end = math.sqrt((v(start["torque"]) - drive.DC_FRICTION) / kf)
        closed = drive.DC_INERTIA / (kf * end) * math.atanh(omega / end)
        self.assertAlmostEqual(v(start["time_to_rated_speed"]), closed)
        self.assertAlmostEqual(v(start["time_to_rated_speed_stepped"]), closed, places=6)
        self.assertAlmostEqual(v(start["estimate_without_load"]), drive.DC_INERTIA * omega / v(start["torque"]))
        self.assertLess(v(start["estimate_without_load"]), v(start["time_to_rated_speed"]))
        self.assertLess(v(start["time_to_rated_speed"]), v(start["estimate_with_the_load_of_rated_speed"]))
        self.assertAlmostEqual(v(start["torque_left_at_rated_speed"]), v(start["torque"]) - v(load["torque_at_rated_speed"]))
        self.assertAlmostEqual(v(start["current_once_settled"]), v(load["current_it_needs_at_rated_speed"]))
        # "A drive limited to less never gets there": the steps below 12.8 A settle below the rated speed, where the
        # load torque equals the torque of the machine; the steps above reach it, the sooner the higher the limit.
        least = v(d["least_limit_that_reaches_rated_speed"])
        for row in steps:
            self.assertEqual(row["reaches_rated_speed"], v(row["limit"]) > least)
            if row["reaches_rated_speed"]:
                self.assertAlmostEqual(v(row["settles_at"]), omega)
                self.assertAlmostEqual(row["speed_rpm"]["values"][-1], drive.rpm(omega))
            else:
                self.assertIsNone(row["time_to_rated_speed"])
                self.assertLess(v(row["settles_at"]), omega)
                self.assertAlmostEqual(lab.load_torque(v(row["settles_at"])), v(row["torque"]))
                self.assertLess(row["speed_rpm"]["values"][-1], v(row["settles_at_rpm"]))
                self.assertGreater(row["speed_rpm"]["values"][-1], 0.99 * v(row["settles_at_rpm"]))   # the axis shows the levelling off
            self.assertEqual(row["time"]["values"][-1], lab.TIME_AXIS)
        times = [v(row["time_to_rated_speed"]) for row in steps if row["reaches_rated_speed"]]
        self.assertEqual(len(times), 4)
        self.assertEqual(times, sorted(times, reverse=True))
        self.assertLess(max(times), lab.TIME_AXIS)
        # The shapes of load torque: all end in the same point; the fan load starts at the friction torque.
        last, first, middle = load["shapes"][-1], load["shapes"][0], load["shapes"][len(load["shapes"]) // 2]
        for key in ("fan_load", "constant", "proportional", "square"):
            self.assertAlmostEqual(v(last[key]), v(load["torque_at_rated_speed"]))
        self.assertEqual(v(first["fan_load"]), drive.DC_FRICTION)
        self.assertAlmostEqual(v(middle["proportional"]), 0.5 * v(last["proportional"]))
        self.assertAlmostEqual(v(middle["square"]), 0.25 * v(last["square"]))
        self.assertAlmostEqual(v(middle["fan_load"]) - drive.DC_FRICTION, 0.25 * (v(last["fan_load"]) - drive.DC_FRICTION))
        # The operating point lies on both curves and is stable by the test the lesson states.
        w = v(point["speed"])
        self.assertAlmostEqual(lab.motor_torque(w), lab.load_torque(w))
        self.assertAlmostEqual(v(point["torque"]), lab.load_torque(w))
        self.assertAlmostEqual(v(point["slope_of_the_motor_torque"]), -drive.DC_CONSTANT ** 2 / drive.DC_RESISTANCE)
        self.assertAlmostEqual(v(point["slope_of_the_load_torque"]), (lab.load_torque(w + 1e-4) - lab.load_torque(w - 1e-4)) / 2e-4, places=6)
        self.assertGreater(v(point["slope_of_the_load_torque"]), v(point["slope_of_the_motor_torque"]))
        self.assertTrue(point["stable"])
        self.assertGreater(w, omega)                            # with the full voltage and less than the rated torque
        # The quadrants: the power is the product of torque and speed, positive where the signs agree.
        power = v(d["quadrants"]["power_at_rated_torque_and_speed"])
        self.assertAlmostEqual(power, rated["torque"] * omega)
        for row in d["quadrants"]["list"]:
            self.assertEqual(v(row["power"]) > 0.0, row["speed"] == row["torque"])
            self.assertEqual("motoring" in row["name"], row["speed"] == row["torque"])
            self.assertAlmostEqual(abs(v(row["power"])), power)
        # The stop: the two energies are the kinetic energy; the closed forms; coasting takes far longer.
        b, c = stop["braking"], stop["coasting"]
        self.assertAlmostEqual(v(b["energy_into_the_machine"]) + v(b["energy_into_the_load"]), v(stop["kinetic_energy"]), places=3)
        self.assertAlmostEqual(v(c["energy_into_the_load"]), v(stop["kinetic_energy"]), places=3)
        self.assertEqual(v(c["energy_into_the_machine"]), 0.0)
        reach = v(b["braking_torque"]) + drive.DC_FRICTION
        self.assertAlmostEqual(v(b["time"]), drive.DC_INERTIA / math.sqrt(reach * kf) * math.atan(omega * math.sqrt(kf / reach)), places=5)
        self.assertAlmostEqual(v(b["energy_into_the_machine"]), drive.DC_INERTIA * v(b["braking_torque"]) / (2.0 * kf) * math.log(1.0 + kf * omega ** 2 / reach), places=3)
        self.assertLess(v(b["time"]), drive.DC_INERTIA * omega / v(b["braking_torque"]))          # "because the load torque helps"
        self.assertGreater(v(c["time"]), 10.0 * v(b["time"]))
        self.assertAlmostEqual(v(b["energy_at_the_terminals"]) + v(b["armature_copper"]), v(b["energy_into_the_machine"]))
        self.assertAlmostEqual(v(b["power_into_the_machine_at_the_start"]), power)
        # What enters the machine through the air gap is not what comes back: the armature resistance takes its
        # part at the current of the stop, and what reaches the terminals is less. Below the speed where the
        # back-EMF equals the resistive drop the terminals take power in although the machine brakes.
        current = -v(b["current"])
        self.assertEqual(current, drive.DC_CURRENT)
        self.assertAlmostEqual(v(b["armature_copper"]), drive.DC_RESISTANCE * current ** 2 * v(b["time"]))
        self.assertLess(v(b["energy_at_the_terminals"]), v(b["energy_into_the_machine"]))
        self.assertGreater(v(b["energy_at_the_terminals"]), 0.0)
        low = v(b["speed_below_which_the_supply_still_feeds_in"])
        self.assertAlmostEqual(drive.DC_CONSTANT * low, drive.DC_RESISTANCE * current)
        self.assertAlmostEqual(v(b["speed_below_which_the_supply_still_feeds_in_rpm"]), drive.rpm(low))
        for speed, sign in ((0.5 * low, 1.0), (2.0 * low, -1.0)):          # terminal power v i with i = -current
            self.assertGreater(sign * (drive.DC_RESISTANCE * current - drive.DC_CONSTANT * speed) * current, 0.0)
        self.assertLess(low, 0.1 * omega)                                   # "at very low speed"
        # The iron loss the stop leaves out would brake as well: the coasting time is an upper figure.
        iron = v(stop["iron_loss_torque_at_rated_speed_left_out"])
        self.assertAlmostEqual(iron, drive.DC_IRON_LOSS / omega)
        self.assertGreater(iron, 0.0)
        self.assertEqual(v(c["speed_below_which_the_supply_still_feeds_in"]), 0.0)
        # The friction is the machine's own loss, the one the design subtracts from the air-gap power.
        self.assertAlmostEqual(rated["friction_loss"], v(load["friction"]) * omega)
        self.assertEqual(b["samples"]["speed_rpm"]["values"][-1], 0.0)
        # As the worked example prints them, the two energies add up to the kinetic energy.
        self.assertEqual(f(v(b["energy_into_the_machine"]) / 1e3 + v(b["energy_into_the_load"]) / 1e3, 2), f(v(stop["kinetic_energy"]) / 1e3, 2))
        self.assertAlmostEqual(float(f(v(b["energy_into_the_machine"]) / 1e3, 2)) + float(f(v(b["energy_into_the_load"]) / 1e3, 2)),
                               float(f(v(stop["kinetic_energy"]) / 1e3, 2)))
        # The gear: power and kinetic energy are the same on both sides.
        g, n = d["gear"], drive.GEAR_RATIO
        self.assertAlmostEqual(v(g["torque_factor"]), 1.0 / n)
        self.assertAlmostEqual(v(g["inertia_factor"]), 1.0 / n ** 2)
        shown = g["illustration"]
        self.assertAlmostEqual(v(shown["torque_at_the_motor_shaft"]) * omega, v(shown["torque_at_the_load_shaft"]) * omega / n)
        self.assertAlmostEqual(0.5 * v(shown["inertia_at_the_motor_shaft"]) * omega ** 2, 0.5 * v(shown["inertia_at_the_load_shaft"]) * (omega / n) ** 2)
        # What "Try it" asks to predict: at 13 A the start takes more than twice as long as at 16 A; twice the
        # inertia doubles the time and the kinetic energy.
        slow = lab.analyse(limit=13.0)["start"]
        self.assertGreater(v(slow["time_to_rated_speed"]), 2.0 * v(start["time_to_rated_speed"]))
        heavy = lab.analyse(inertia=0.2)
        self.assertAlmostEqual(v(heavy["start"]["time_to_rated_speed"]), 2.0 * v(start["time_to_rated_speed"]))
        self.assertAlmostEqual(v(heavy["stop"]["kinetic_energy"]), 2.0 * v(stop["kinetic_energy"]))

    def test_the_lab_runs_and_refuses(self):
        lesson_checks.lab_runs_and_refuses(self, LAB, ["--limit", "17"])
        for bad in (["--limit", "0.4"], ["--limit", "-3"], ["--inertia", "0"], ["--ratio", "0.5"]):
            self.assertEqual(lesson_checks.run_cli(LAB, *bad).returncode, 2, bad)
        self.assertIn("import drive_design", (lesson_checks.ROOT / LAB).read_text(encoding="utf-8"))

    def test_self_check_answers(self):
        answers = [f(20 - 8, 0, "N m"), f(0.5 * 120 / 12, 1, "s"), f(-15 * 100, 0, "W"), f(0.5 * 2 * 150 ** 2, 0, "J"),
                   f(0.5 * 2 * 150 ** 2 / 1e3, 1, "kJ"), f(0.5 * 2 * 150 ** 2 / 3 / 1e3, 1, "kW"), f(2.0 / 5 ** 2, 2, "kg m²"),
                   f(2.0 / 5 ** 2 + 0.02, 2, "kg m²"), f(40 / 5, 0, "N m")]
        self.assertEqual(answers[2], MINUS + "1500 W")
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("representative and assumed", "describe no product", "No AIPE tool is needed for this lesson.",
                                          "air-gap torque", "the iron loss is not counted as a load", "specifies neither",
                                          "the machine's own, in bearings and brushes", "through the air gap", "reach the terminals",
                                          "upper figure", "reverses the sense of rotation", "motor's own inertia")),
                                  ("zh-CN", ("假设值", "不对应任何产品", "气隙转矩", "铁耗不算作负载", "两者都没有给出",
                                             "电机自身的（轴承和电刷）", "经气隙进入电机", "到达端子", "上限", "转向相反", "电机自身的转动惯量",
                                             "驱动系统，第 1 课", "提升机", "黏性摩擦"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
        result = lab.analyse()
        self.assertTrue(any("assumed" in line for line in result["assumptions"]))
        self.assertTrue(any("iron loss" in line for line in result["assumptions"]))
        self.assertTrue(any("no DC-link capacitance and no braking resistor" in line for line in result["limitations"]))
        self.assertTrue(any("upper figure" in line for line in result["limitations"]))
        for language in ("en", "zh-CN"):                 # no edition calls what enters the machine energy "taken back"
            for phrase in ("takes 0.89 kJ back", "由电机回收", "起重机", "粘性"):
                self.assertNotIn(phrase, self.text(language=language))

    def test_every_frame_of_the_start_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows = d["steps"]
        data = self.manifest("md06-start")
        self.assertEqual(len(rows), 7)
        self.assertEqual([step["number"] for step in data["steps"]], [v(r["limit"]) for r in rows])
        self.assertEqual((data["steps"][0]["number"], data["steps"][-1]["number"]), (10.0, 16.0))
        self.assertEqual(data["steps"][data["default"]]["number"], v(d["inputs"]["limit"]))
        wanted = []
        for row in rows:
            time = {"en": f(v(row["time_to_rated_speed"]), 2, "s"), "zh-CN": f(v(row["time_to_rated_speed"]), 2, "s")} if row["reaches_rated_speed"] \
                else {"en": "never", "zh-CN": "达不到"}
            head = [f(v(row["torque"]), 1, "N m"), f(v(row["settles_at_rpm"]), 0, "rpm")]
            wanted.append({"readouts": {language: head + [time[language]] for language in ("en", "zh-CN")},
                           "drawn": head + [f(v(row["limit"]), 0, "A"), f(v(d["load"]["torque_at_rated_speed"]), 2, "N m"),
                                            f(v(d["least_limit_that_reaches_rated_speed"]), 1, "A")]})
        self.frames_show("md06-start", [f(v(r["limit"]), 0, "A") for r in rows], wanted)
        # The frames differ: no two steps show the same torque, and no two the same pair of speed and time.
        self.assertEqual(len({w["readouts"]["en"][0] for w in wanted}), len(wanted))
        self.assertEqual(len({tuple(w["readouts"]["en"][1:]) for w in wanted}), len(wanted))


if __name__ == "__main__":
    unittest.main()
