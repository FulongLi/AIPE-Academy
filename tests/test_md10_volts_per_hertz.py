"""The lesson "Volts-per-hertz control: changing the speed and keeping the flux": its numbers are the lab's and those of
the induction machine of the course drive, the statements it makes about them hold, its answers are recomputed, and
every frame of the interactive figure shows what the lab computes. The common checks are inherited."""
import math
import unittest

import lesson_checks
from lesson_checks import LessonChecks, f, v

import drive_design as drive  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import md_induction_torque as lesson_9  # noqa: E402  (the lesson before: the torque-speed curve)
import md_volts_per_hertz as lab  # noqa: E402
import md10_volts_per_hertz  # noqa: E402

SCRIPT = "labs/machines-and-drives/md_volts_per_hertz.py"
ROOT3 = math.sqrt(3.0)


def row_at(d: dict, frequency: float) -> dict:
    return next(row for row in d["against_frequency"] if v(row["frequency"]) == frequency)


class VoltsPerHertzControl(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "volts-per-hertz-control", "curriculum/machines-and-drives/drives-and-control", "md.scalar-control"
    FIGURES = md10_volts_per_hertz
    GIVEN: list[str] = []
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 20
    INTERACTIVE = ("md10-frequency",)
    LATIN_ALLOWED = ("rpm",)  # the unit of the speed

    def quoted(self) -> list[str]:
        d = lab.analyse()
        i, law, rated, here, loop = d["inputs"], d["law"], d["rated"], d["at_frequency"], d["open_loop"]
        plain, boosted = here["plain"], here["boosted"]
        low, top = d["against_frequency"][0], d["against_frequency"][-1]
        far = d["above_rated"]["points"][-1]
        return [
            f(v(i["rated_power"]) / 1e3, 1, "kW"), f(v(i["rated_voltage"]), 0, "V"), f(v(i["rated_frequency"]), 0, "Hz"),
            f(100 * v(i["load_share"]), 0, "%"), f(v(law["volts_per_hertz"]), 0, "V/Hz"), f(v(law["inverter_voltage_limit"]), 0, "V"),
            f(v(i["frequency"]), 0, "Hz"), f(v(i["synchronous_speed"]), 0, "rpm"),
            f(v(plain["voltage"]), 0, "V"), f(v(plain["breakdown_torque"]), 0, "N m"), f(v(rated["breakdown_torque"]), 0, "N m"),
            f(v(boosted["voltage"]), 1, "V"), f(v(boosted["voltage_above_plain"]), 1, "V"), f(v(boosted["breakdown_torque"]), 0, "N m"),
            f(v(boosted["fan"]["speed"]), 1, "rpm"), f(v(boosted["fan"]["torque"]), 1, "N m"), f(v(boosted["fan"]["current"]), 2, "A"),
            f(100 * v(boosted["fan"]["flux"]), 1, "%"), f(100 * v(low["flux"]), 1, "%"), f(v(low["frequency"]), 0, "Hz"),
            f(v(far["frequency"]), 0, "Hz"), f(v(top["breakdown_torque"]), 0, "N m"), f(v(top["frequency"]), 0, "Hz"),
            f(v(d["above_rated"]["fan_reaches_rated_current_at"]), 1, "Hz"),
            f(v(loop["below_command_at_rated_torque"]), 1, "rpm"), f(100 * v(loop["share_of_command_at_rated_torque"]), 1, "%"),
            f(-v(loop["speed_change_from_fan_to_rated_torque"]), 0, "rpm"),
        ]

    def test_the_numbers_are_those_of_the_course_drive_and_of_the_plan(self):
        d = lab.analyse()
        i, law, rated, here = d["inputs"], d["law"], d["rated"], d["at_frequency"]
        # What the plan quotes: the machine at 25 Hz and 200 V; twelve steps of the frequency from 5 Hz to 60 Hz.
        self.assertEqual((f(v(i["frequency"]), 0), f(v(here["plain"]["voltage"]), 0)), ("25", "200"))
        self.assertEqual([f(x, 0) for x in lab.FREQUENCIES], ["5", "10", "15", "20", "25", "30", "35", "40", "45", "50", "55", "60"])
        self.assertEqual(lab.TAUGHT_FREQUENCY, drive.IM_FREQUENCY / 2.0)
        # ... and the machine is the course drive's: its rated point, its breakdown, its limit of the inverter.
        at_rated, top = drive.im_rated(), drive.im_breakdown()
        self.assertEqual((v(i["rated_voltage"]), v(i["rated_frequency"]), v(i["rated_power"]), i["poles"], v(i["stator_resistance"]), v(i["load_share"])),
                         (drive.IM_VOLTAGE, drive.IM_FREQUENCY, drive.IM_POWER, 2 * drive.IM_POLE_PAIRS, drive.IM_RS, drive.LOAD_SHARE))
        self.assertEqual((v(rated["slip"]), v(rated["current"]), v(rated["torque"]), v(rated["shaft_torque"])),
                         (at_rated["slip"], at_rated["stator_current"], at_rated["torque"], at_rated["shaft_torque"]))
        self.assertAlmostEqual(v(rated["breakdown_torque"]), top["torque"])
        self.assertAlmostEqual(v(law["inverter_voltage_limit"]), drive.phase_voltage_limit() * math.sqrt(1.5))
        self.assertEqual(f(drive.phase_voltage_limit(), 1), "461.9")
        self.assertGreater(v(law["inverter_voltage_limit"]), drive.IM_VOLTAGE)       # "the inverter of the course could give 566 V"
        # The curve at any voltage and frequency is that of the course drive and of the lesson before.
        for frequency in lab.FREQUENCIES:
            for law_name, voltage in (("plain", lab.plain_voltage(frequency)), ("boosted", lab.boosted_voltage(frequency))):
                theirs = drive.im_breakdown(voltage, frequency)
                mine = lab.case(law_name, frequency, drive.LOAD_SHARE)
                self.assertAlmostEqual(v(mine["breakdown_torque"]), theirs["torque"], places=9)
                self.assertAlmostEqual(v(mine["breakdown_slip"]), theirs["slip"], places=12)
                slip = v(mine["fan"]["slip"])
                self.assertAlmostEqual(v(mine["fan"]["torque"]), drive.im_point(slip, voltage, frequency)["torque"], places=9)
                self.assertAlmostEqual(v(mine["fan"]["current"]), drive.im_point(slip, voltage, frequency)["stator_current"], places=9)
        # The lesson before computes the same machine at the rated frequency: the two labs print the same numbers.
        before = lesson_9.analyse()
        at_50 = row_at(d, drive.IM_FREQUENCY)
        self.assertAlmostEqual(v(at_50["breakdown_torque"]), v(before["breakdown"]["torque"]), places=9)
        self.assertAlmostEqual(v(at_50["breakdown_speed"]), v(before["breakdown"]["speed"]), places=9)
        self.assertEqual(v(rated["current"]), v(before["rated"]["current"]))
        self.assertEqual(f(v(rated["breakdown_torque"]), 0, "N m"), f(v(before["breakdown"]["torque"]), 0, "N m"))
        # At 200 V and 50 Hz (a command of the lesson before) the breakdown torque is a quarter; at 200 V and 25 Hz it is not.
        self.assertAlmostEqual(v(lesson_9.analyse(voltage=200.0)["breakdown"]["torque"]), 0.25 * top["torque"])
        self.assertGreater(v(here["plain"]["breakdown_torque"]), 0.75 * top["torque"])

    def test_the_flux_and_the_boost(self):
        d = lab.analyse()
        here, law, rated = d["at_frequency"], d["law"], d["rated"]
        at_rated = drive.im_rated()
        # The flux is E / f relative to the rated point, with E by the circuit of the lesson, recomputed here.
        def e_over_f(slip, voltage, frequency):
            w = 2.0 * math.pi * frequency
            stator, magnetising = complex(drive.IM_RS, w * drive.IM_LLS), complex(0.0, w * drive.IM_LM)
            rotor = complex(drive.IM_RR / slip, w * drive.IM_LLR)
            current = voltage / ROOT3 / (stator + rotor * magnetising / (rotor + magnetising))
            return abs(voltage / ROOT3 - current * stator) / frequency, current
        base, i_n = e_over_f(at_rated["slip"], drive.IM_VOLTAGE, drive.IM_FREQUENCY)
        self.assertAlmostEqual(v(rated["winding_current"]), abs(i_n))
        slip = v(here["boosted"]["fan"]["slip"])
        self.assertAlmostEqual(v(here["boosted"]["fan"]["flux"]), e_over_f(slip, v(here["boosted"]["voltage"]), 25.0)[0] / base)
        # The plain law: 400 V / 50 Hz = 8 V/Hz, and the rated voltage above the rated frequency.
        self.assertEqual(v(law["volts_per_hertz"]), drive.IM_VOLTAGE / drive.IM_FREQUENCY)
        self.assertEqual([lab.plain_voltage(x) for x in (25.0, 50.0, 55.0, 60.0)], [200.0, 400.0, 400.0, 400.0])
        self.assertEqual([lab.boosted_voltage(x) for x in (50.0, 55.0, 60.0)], [400.0, 400.0, 400.0])
        # The boost by the formula of the lesson, recomputed here with the phasors of the rated point.
        for frequency in (5.0, 10.0, 25.0, 40.0):
            share = frequency / drive.IM_FREQUENCY
            wanted = ROOT3 * abs(share * (drive.IM_VOLTAGE / ROOT3 - drive.IM_RS * i_n) + drive.IM_RS * i_n)
            self.assertAlmostEqual(lab.boosted_voltage(frequency), wanted)
            # ... and it does what it is for: at rated torque the flux is the rated flux, and the current in the winding the rated one.
            held = lab.at_rated_torque(wanted, frequency)
            self.assertAlmostEqual(v(held["flux"]), 1.0, places=9)
            self.assertAlmostEqual(abs(e_over_f(v(held["slip"]), wanted, frequency)[1]), abs(i_n), places=9)
            # "under load the flux sags" without it, "and the breakdown torque with it"
            plain = lab.at_rated_torque(lab.plain_voltage(frequency), frequency)
            if plain["reached"]:
                self.assertLess(v(plain["flux"]), 1.0)
            self.assertLess(drive.im_breakdown(lab.plain_voltage(frequency), frequency)["torque"], drive.im_breakdown(wanted, frequency)["torque"])
        # "A good estimate": the in-phase part of the drop times (1 - f / f_N), within 1 % at 25 Hz.
        estimate = ROOT3 * drive.IM_RS * i_n.real * (1.0 - 25.0 / drive.IM_FREQUENCY)
        self.assertAlmostEqual(v(law["boost_estimate"]["value"]), estimate)
        self.assertLess(abs(estimate / v(here["boosted"]["voltage_above_plain"]) - 1.0), 0.01)
        # The worked example: 206.2 V is 6.2 V more than 200 V; the breakdown torque rises from 123 N m to 130 N m and stays below 153 N m.
        self.assertEqual(f(v(here["boosted"]["voltage"]) - v(here["plain"]["voltage"]), 1), f(v(here["boosted"]["voltage_above_plain"]), 1))
        self.assertLess(v(here["plain"]["breakdown_torque"]), v(here["boosted"]["breakdown_torque"]))
        self.assertLess(v(here["boosted"]["breakdown_torque"]), v(rated["breakdown_torque"]))
        # "At breakdown the current is far larger."
        top_slip = v(here["boosted"]["breakdown_slip"])
        self.assertGreater(drive.im_point(top_slip, v(here["boosted"]["voltage"]), 25.0)["stator_current"], 3.0 * at_rated["stator_current"])
        # "The boost fits one load only": on the fan the flux is above the rated flux, the more the lower the frequency;
        # "a fan needs little or no boost": without it the flux on the fan is within 3 % of the rated flux up to 50 Hz.
        rows = [r for r in d["against_frequency"] if v(r["frequency"]) <= drive.IM_FREQUENCY]
        fluxes = [v(r["flux"]) for r in rows]
        self.assertEqual(fluxes, sorted(fluxes, reverse=True))
        self.assertTrue(all(x > 1.0 for x in fluxes))
        self.assertTrue(all(abs(v(r["plain_flux"]) - 1.0) < 0.03 for r in rows))
        # The classical fixed boost, for comparison: R_s times the rated current, more voltage and more flux than the boost of the lesson.
        self.assertAlmostEqual(v(law["fixed_boost"]), ROOT3 * drive.IM_RS * at_rated["stator_current"])
        self.assertGreater(v(here["fixed_boost"]["voltage"]), v(here["boosted"]["voltage"]))
        self.assertGreater(v(here["fixed_boost"]["rated_torque"]["flux"]), 1.0)
        # Below about 6.5 Hz the machine cannot give its rated torque without the boost (figure 4).
        least = v(d["flux_against_frequency"]["least_frequency_for_rated_torque_without_boost"])
        self.assertAlmostEqual(drive.im_breakdown(lab.plain_voltage(least), least)["torque"], at_rated["torque"], places=6)
        self.assertFalse(lab.at_rated_torque(lab.plain_voltage(5.0), 5.0)["reached"])

    def test_the_fan_load_and_the_family_of_curves(self):
        d = lab.analyse()
        at_rated = drive.im_rated()
        rated = d["rated"]
        # The load is the design's: friction and fan together are 80 % of the rated air-gap torque at rated speed, with
        # the coefficient of drive_design.fan_coefficient; the friction is friction and windage as a constant torque,
        # the 75 W of the design over the rated speed, which is the difference of the two rated torques.
        self.assertAlmostEqual(v(rated["load_torque_at_rated_speed"]), drive.LOAD_SHARE * at_rated["torque"])
        self.assertEqual(v(rated["fan_coefficient"]), drive.fan_coefficient(at_rated["torque"], drive.IM_FRICTION_LOSS / at_rated["speed"], at_rated["speed"]))
        self.assertEqual(lab.fan_coefficient(), v(rated["fan_coefficient"]))
        self.assertAlmostEqual(lab.fan_torque(at_rated["speed"], 0.4), 0.4 * at_rated["torque"])
        self.assertAlmostEqual(v(rated["friction_and_windage_torque"]), drive.IM_FRICTION_LOSS / at_rated["speed"])
        self.assertAlmostEqual(v(rated["friction_and_windage_torque"]), at_rated["torque"] - at_rated["shaft_torque"])
        self.assertAlmostEqual(lab.fan_torque(at_rated["speed"]), drive.LOAD_SHARE * at_rated["torque"])
        self.assertAlmostEqual(lab.fan_torque(0.0), drive.IM_FRICTION_LOSS / at_rated["speed"])
        self.assertAlmostEqual(lab.fan_torque(0.5 * at_rated["speed"]) - lab.fan_torque(0.0), 0.25 * (drive.LOAD_SHARE * at_rated["torque"] - lab.fan_torque(0.0)))
        for r in d["against_frequency"]:
            omega = v(r["speed"]) * math.pi / 30.0
            # Each point balances the torques, below the synchronous speed and on the steep side of the breakdown.
            self.assertAlmostEqual(v(r["torque"]), lab.fan_torque(omega), places=8)
            self.assertLess(v(r["speed"]), v(r["synchronous_speed"]))
            self.assertGreater(v(r["speed"]), v(r["breakdown_speed"]))
            self.assertAlmostEqual(v(r["synchronous_speed"]), 60.0 * v(r["frequency"]) / drive.IM_POLE_PAIRS)
            self.assertAlmostEqual(v(r["slip_speed"]), v(r["synchronous_speed"]) - v(r["speed"]))
        # "At 25 Hz it runs at 741.9 rpm, a little below the synchronous 750 rpm."
        here = row_at(d, 25.0)
        self.assertEqual(v(here["speed"]), v(d["at_frequency"]["boosted"]["fan"]["speed"]))
        self.assertLess(v(here["slip_speed"]), 10.0)
        # The family: the curve moves with the synchronous speed; with the boost the peak rises with the frequency up to 50 Hz.
        peaks = [v(r["breakdown_torque"]) for r in d["against_frequency"] if v(r["frequency"]) <= drive.IM_FREQUENCY]
        self.assertEqual(peaks, sorted(peaks))
        self.assertEqual(md10_volts_per_hertz.FAMILY, (10.0, 20.0, 30.0, 40.0, 50.0, 60.0))

    def test_above_the_rated_frequency_and_the_open_loop(self):
        d = lab.analyse()
        points, loop, rated = d["above_rated"]["points"], d["open_loop"], d["rated"]
        at_rated = drive.im_rated()
        self.assertEqual([v(p["frequency"]) for p in points], [50.0, 55.0, 60.0, 100.0])
        for p in points:
            self.assertEqual(v(p["voltage"]), drive.IM_VOLTAGE)
            # the flux falls about as 1 / f, the torque at the rated current about as 1 / f, the breakdown torque about as 1 / f^2
            ratio = drive.IM_FREQUENCY / v(p["frequency"])
            self.assertLess(abs(v(p["flux"]) / ratio - 1.0), 0.04)
            self.assertLess(abs(v(p["torque"]) / (at_rated["torque"] * ratio) - 1.0), 0.06)
            self.assertLess(abs(v(p["breakdown_over_rated_frequency"]) / ratio ** 2 - 1.0), 0.13)
            # "so the shaft power stays near 7.5 kW": within 4 % up to twice the rated frequency
            self.assertLess(abs(v(p["shaft_power"]) / drive.IM_POWER - 1.0), 0.04)
        self.assertAlmostEqual(v(points[0]["shaft_power"]), drive.IM_POWER, places=3)
        # Up to 50 Hz the rated current gives about the rated torque: the region of constant torque.
        for p in d["above_rated"]["curve"]:
            if v(p["frequency"]) <= drive.IM_FREQUENCY:
                self.assertLess(abs(v(p["torque"]) / at_rated["torque"] - 1.0), 0.02)
        # "From 54.2 Hz on, the fan needs more than the rated current."
        limit = v(d["above_rated"]["fan_reaches_rated_current_at"])
        self.assertAlmostEqual(v(lab.on_fan(lab.boosted_voltage(limit), limit, drive.LOAD_SHARE)["current"]), at_rated["stator_current"], places=6)
        self.assertLess(v(row_at(d, 50.0)["current_over_rated"]), 1.0)
        self.assertGreater(v(row_at(d, 55.0)["current_over_rated"]), 1.0)
        self.assertGreater(v(row_at(d, 60.0)["current_over_rated"]), 1.0)
        # Open loop: at rated torque the speed is the slip speed of the rated point below the command at every frequency up to 50 Hz.
        self.assertAlmostEqual(v(rated["slip_speed"]), 60.0 * drive.IM_FREQUENCY / drive.IM_POLE_PAIRS * at_rated["slip"])
        for r in d["against_frequency"]:
            if v(r["frequency"]) <= drive.IM_FREQUENCY:
                self.assertAlmostEqual(v(r["rated_torque_slip_speed"]), v(rated["slip_speed"]), places=6)
            else:
                self.assertGreater(v(r["rated_torque_slip_speed"]), v(rated["slip_speed"]))
        self.assertAlmostEqual(v(loop["below_command_at_rated_torque"]), v(rated["slip_speed"]), places=6)
        self.assertAlmostEqual(v(loop["share_of_command_at_rated_torque"]), v(rated["slip_speed"]) / 750.0, places=9)
        self.assertAlmostEqual(v(loop["speed_change_from_fan_to_rated_torque"]), v(loop["below_command_on_fan"]) - v(loop["below_command_at_rated_torque"]), places=6)
        # What "Try it" asks to predict: at 10 Hz the breakdown torque with the boost is less than at 25 Hz, and the boost adds more volts.
        ten, here = lab.analyse(frequency=10.0)["at_frequency"]["boosted"], d["at_frequency"]["boosted"]
        self.assertLess(v(ten["breakdown_torque"]), v(here["breakdown_torque"]))
        self.assertGreater(v(ten["voltage_above_plain"]), v(here["voltage_above_plain"]))
        # With a lighter fan (the third command) the speed lies closer to the command.
        light = lab.analyse(load_share=0.4)
        self.assertLess(v(light["open_loop"]["below_command_on_fan"]), v(loop["below_command_on_fan"]))

    def test_the_lab_runs_and_refuses(self):
        result = lesson_checks.lab_runs_and_refuses(self, SCRIPT, ["--frequency", "0"])
        self.assertEqual(result["inputs"]["frequency"]["value"], drive.IM_FREQUENCY / 2.0)
        for bad in (["--frequency", "-5"], ["--frequency", "4"], ["--frequency", "61"], ["--frequency", "nan"], ["--load-share", "0"], ["--load-share", "0.005"], ["--load-share", "1.5"]):
            self.assertEqual(lesson_checks.run_cli(SCRIPT, *bad).returncode, 2, bad)
        for good in (["--frequency", "10"], ["--frequency", "60"], ["--load-share", "0.4"]):
            self.assertEqual(lesson_checks.run_cli(SCRIPT, *good).returncode, 0, good)
        source = (lesson_checks.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIn("\nimport drive_design\n", source)
        for name in ("IM_RS", "IM_RR", "IM_LLS", "IM_LLR", "IM_LM", "IM_VOLTAGE", "IM_FREQUENCY", "IM_POLE_PAIRS", "IM_CORE_RESISTANCE", "IM_FRICTION_LOSS", "LOAD_SHARE"):
            self.assertNotRegex(source, rf"(?m)^{name}\s*=", "the lab restates a parameter of the design")

    def test_self_check_answers(self):
        ratio = 400.0 / 50.0
        phase = 0.5 * 12.0 * 0.8 * (1.0 - 10.0 / 50.0)
        answers = [f(ratio * 30.0, 0, "V"), f(60.0 * 30.0 / 2.0, 0, "rpm"),
                   f(100 * 50.0 / 75.0, 1, "%"), f((50.0 / 75.0) ** 2, 3), f(150.0 * (50.0 / 75.0) ** 2, 1, "N m"),
                   f(0.5 * 12.0 * 0.8, 1, "V"), f(phase, 2, "V"), f(phase * ROOT3, 2, "V"),
                   f(100 * 40.0 / 1500.0, 1, "%"), f(100 * 40.0 / 150.0, 1, "%")]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("representative and assumed", "describe no product", "No AIPE tool is needed for this lesson.", "air-gap torques",
                                          "line-to-line RMS", "friction and windage", "fixed boost", "with the boost, at every frequency", "a real machine saturates", "steady states only",
                                          "induction-machine-torque-speed-and-starting.md", "induction-machine-slip-and-equivalent-circuit.md",
                                          "mechanical-load-and-four-quadrant-operation.md", "third-harmonic-injection-and-svm.md")),
                                  ("zh-CN", ("假设值", "不对应任何产品", "恒压频比控制", "磁通", "最大转矩", "同步转速", "机械特性", "气隙转矩", "线电压有效值",
                                             "摩擦与通风损耗", "低频电压补偿", "驱动器", "induction-machine-torque-speed-and-starting.zh-CN.md", "third-harmonic-injection-and-svm.zh-CN.md"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
        self.assertTrue(any("assumed" in line for line in lab.analyse()["assumptions"]))
        # The lesson does not announce what is taught later.
        for word in ("field-oriented", "vector control", "磁场定向", "矢量控制"):
            self.assertNotIn(word, self.text() + self.text(language="zh-CN"))
        # The reading order: a Previous and a Next.
        self.assertTrue(self.text().rstrip().endswith(
            "Previous: [The torque-speed curve, starting and the two tests](../dc-and-ac-machines/induction-machine-torque-speed-and-starting.md). "
            "Next: [The synchronous machine: a rotor locked to the field](../dc-and-ac-machines/synchronous-machine-field-and-reluctance-torque.md)."))
        self.assertTrue(self.text(language="zh-CN").rstrip().endswith(
            "上一课：[机械特性、起动与两项试验](../dc-and-ac-machines/induction-machine-torque-speed-and-starting.zh-CN.md)。"
            "下一课：[同步电机：与旋转磁场同步的转子](../dc-and-ac-machines/synchronous-machine-field-and-reluctance-torque.zh-CN.md)。"))

    def test_every_frame_of_the_frequency_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows = d["against_frequency"]
        data = self.manifest("md10-frequency")
        self.assertEqual(len(rows), 12)
        self.assertEqual([v(r["frequency"]) for r in rows], list(lab.FREQUENCIES))
        self.assertEqual([step["number"] for step in data["steps"]], [v(r["frequency"]) for r in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], v(d["inputs"]["frequency"]))
        self.assertEqual(data["steps"][data["default"]]["number"], lab.TAUGHT_FREQUENCY)
        values, wanted = [], []
        for row in rows:
            values.append(f(v(row["frequency"]), 0, "Hz"))
            readouts = [f(v(row["speed"]), 1, "rpm"), f(v(row["breakdown_torque"]), 0, "N m"), f(v(row["current"]), 2, "A")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts},
                           "drawn": readouts + [values[-1], f(v(row["voltage"]), 1, "V"), f(100 * v(row["flux"]), 1, "%"), f(drive.im_rated()["stator_current"], 2, "A")]})
            # Above the rated frequency the voltage stays at the rated value of the machine.
            self.assertEqual(v(row["voltage"]), drive.IM_VOLTAGE if v(row["frequency"]) >= drive.IM_FREQUENCY else lab.boosted_voltage(v(row["frequency"])))
        self.frames_show("md10-frequency", values, wanted)
        # A step whose flux the linear model overstates, or whose current is above the rated current, says so in its alt text.
        for step, row in zip(data["steps"], rows):
            self.assertEqual("saturates" in step["alt"]["en"], v(row["flux"]) > 1.1)
            self.assertEqual("above the rated" in step["alt"]["en"], v(row["current_over_rated"]) > 1.0)
        # No value of a frame sits on a rounding edge (a half that Python rounds to even).
        for row in rows:
            for value, digits in ((v(row["speed"]), 1), (v(row["breakdown_torque"]), 0), (v(row["current"]), 2), (v(row["voltage"]), 1), (100 * v(row["flux"]), 1)):
                scaled = value * 10 ** digits
                self.assertGreater(abs(scaled - math.floor(scaled) - 0.5), 1e-6, (row["frequency"], value))


if __name__ == "__main__":
    unittest.main()
