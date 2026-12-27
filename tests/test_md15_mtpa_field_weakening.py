"""The lesson "More torque per ampere, more speed per volt: MTPA and field weakening": its numbers are the lab's and
those of the permanent-magnet machine of the course drive, the statements it makes about them hold, its answers are
recomputed, and every frame of the interactive figure shows what the lab computes. The common checks are inherited."""
import math
import unittest

import lesson_checks
from lesson_checks import LessonChecks, f, v

import drive_design as drive  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import md_mtpa_field_weakening as lab  # noqa: E402
import md15_mtpa_field_weakening  # noqa: E402

DEGREE = "\u00b0"
SCRIPT = "labs/machines-and-drives/md_mtpa_field_weakening.py"


def row_at(d: dict, speed: float) -> dict:
    return next(row for row in d["against_speed"] if v(row["speed"]) == speed)


class MtpaAndFieldWeakening(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "mtpa-and-field-weakening", "curriculum/machines-and-drives/drives-and-control", "md.foc"
    FIGURES = md15_mtpa_field_weakening
    GIVEN: list[str] = []
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 20
    INTERACTIVE = ("md15-speed",)
    LATIN_ALLOWED = ("rpm",)  # the unit of the speed

    def quoted(self) -> list[str]:
        d = lab.analyse()
        i, plane, top, at, base, high = d["inputs"], d["plane"], d["mtpa"]["at_limit"], d["mtpa"]["at_torque"], d["base_speed"], d["high_speed"]
        here, r4000, r6000, r6500 = d["at_speed"], row_at(d, 4000.0), row_at(d, 6000.0), row_at(d, 6500.0)
        return [
            f(v(i["flux"]), 2, "Wb"), f(v(i["lq"]) * 1e3, 0, "mH"), f(v(i["rated_torque"]), 0, "N m"), f(v(i["rated_speed"]), 0, "rpm"),
            f(v(i["current_limit"]), 2, "A"), f(v(i["dc_link_voltage"]), 0, "V"), f(v(i["voltage_limit"]), 1, "V"), f(v(i["inverter_power"]) / 1e3, 1, "kW"),
            f(v(plane["centre_i_d"]), 1, "A"), f(v(plane["half_axis_d"]), 1, "A"), f(v(plane["half_axis_q"]), 1, "A"),
            f(v(top["angle"]), 1) + DEGREE, f(v(top["i_d"]), 2, "A"), f(v(top["i_q"]), 2, "A"), f(v(top["torque"]), 1, "N m"),
            f(v(top["torque_q_axis_alone"]), 1, "N m"), f(v(top["magnet_torque"]), 1, "N m"), f(v(top["reluctance_torque"]), 1, "N m"),
            f(v(at["current_q_axis_alone"]), 2, "A"), f(v(at["current"]), 2, "A"), f(100 * v(at["copper_loss_saved"]), 1, "%"),
            f(v(base["at_torque_q_axis_alone"]), 0, "rpm"), f(v(base["at_current_limit_mtpa"]), 0, "rpm"), f(v(base["with_no_current"]), 0, "rpm"),
            f(v(here["speed"]), 0, "rpm"), f(v(here["i_d"]), 2, "A"), f(v(here["i_q"]), 2, "A"), f(v(here["torque"]), 1, "N m"), f(v(here["power"]) / 1e3, 1, "kW"),
            f(v(r4000["speed"]), 0, "rpm"), f(v(r6000["speed"]), 0, "rpm"), f(v(r6000["torque"]), 1, "N m"), f(v(r6000["power"]) / 1e3, 1, "kW"),
            f(v(r6500["speed"]), 0, "rpm"), f(v(r6500["power"]) / 1e3, 1, "kW"),
            f(v(high["largest_speed_without_resistance"]), 0, "rpm"), f(v(high["speed"]), 0, "rpm"), f(v(high["back_emf_peak"]), 0, "V"),
            f(v(high["back_emf_line_to_line_peak"]), 0, "V"), f(v(high["back_emf_over_dc_link"]), 2),
        ]

    def test_the_numbers_are_those_of_the_course_drive_and_of_the_plan(self):
        d = lab.analyse()
        i, top, base, high = d["inputs"], d["mtpa"]["at_limit"], d["base_speed"], d["high_speed"]
        # What the plan quotes: the current limit of 22.7 A peak; 34.0 N m on the q axis alone, 36.0 N m at -6.8 A and
        # (the plan says 21.7 A; the value is 21.648 A, which the lesson prints with two decimals as the table of the
        # course drive does); base speed 3386 rpm at rated torque; 29.3 N m at 5000 rpm and 23.4 N m at 6000 rpm.
        self.assertEqual((f(v(i["current_limit"]), 1), f(v(top["torque_q_axis_alone"]), 1), f(v(top["torque"]), 1), f(v(top["i_d"]), 1), f(v(top["i_q"]), 2)),
                         ("22.7", "34.0", "36.0", "\u22126.8", "21.65"))
        self.assertEqual(f(v(base["at_torque_q_axis_alone"]), 0), "3386")
        self.assertEqual((f(v(row_at(d, 5000.0)["torque"]), 1), f(v(row_at(d, 6000.0)["torque"]), 1)), ("29.3", "23.4"))
        # "At 9000 rpm the back-EMF alone is twice what the DC link can take": the line-to-line peak of the back-EMF
        # over the DC-link voltage, which is also its peak per phase over the voltage limit per phase: 2.04.
        self.assertEqual(v(high["speed"]), 9000.0)
        omega = drive.PM_POLE_PAIRS * 9000.0 * math.pi / 30.0
        self.assertAlmostEqual(v(high["back_emf_peak"]), omega * drive.PM_FLUX)
        self.assertAlmostEqual(v(high["back_emf_line_to_line_peak"]), math.sqrt(3.0) * omega * drive.PM_FLUX)
        self.assertAlmostEqual(v(high["back_emf_over_dc_link"]), v(high["back_emf_line_to_line_peak"]) / drive.INVERTER.v_dc)
        self.assertAlmostEqual(v(high["back_emf_over_dc_link"]), v(high["back_emf_peak"]) / drive.phase_voltage_limit())
        self.assertEqual((f(v(high["back_emf_over_dc_link"]), 2), f(v(high["back_emf_over_dc_link"]), 0)), ("2.04", "2"))
        # ... and they are the course drive's: its limits, its MTPA pair, its base speeds, its largest torques.
        rated, table = drive.pm_rated(), drive.design()["pm_machine"]
        self.assertEqual((v(i["current_limit"]), v(i["voltage_limit"]), v(i["dc_link_voltage"])), (drive.pm_current_limit(), drive.phase_voltage_limit(), drive.INVERTER.v_dc))
        self.assertEqual((v(i["flux"]), v(i["ld"]), v(i["lq"]), v(i["rs"]), i["pole_pairs"], v(i["rated_torque"]), v(i["rated_speed"])),
                         (drive.PM_FLUX, drive.PM_LD, drive.PM_LQ, drive.PM_RS, drive.PM_POLE_PAIRS, drive.PM_TORQUE, drive.PM_SPEED))
        self.assertAlmostEqual(v(top["i_d"]), rated["i_d_mtpa"], places=9)
        self.assertAlmostEqual(v(top["i_q"]), rated["i_q_mtpa"], places=9)
        self.assertAlmostEqual(v(top["torque"]), v(table["torque_mtpa"]), places=9)
        self.assertAlmostEqual(v(top["torque_q_axis_alone"]), v(table["torque_at_limit_id_zero"]), places=9)
        self.assertAlmostEqual(v(base["at_torque_q_axis_alone"]), v(table["base_speed"]), places=9)
        self.assertAlmostEqual(v(base["at_current_limit_mtpa"]), v(table["base_speed_at_limit"]), places=9)
        self.assertAlmostEqual(v(d["plane"]["characteristic_current"]), v(table["characteristic_current"]))
        self.assertAlmostEqual(v(high["largest_speed_without_resistance"]), v(table["no_load_speed_limit"]))
        for entry, mine in zip(table["capability"], d["design_table"]):
            self.assertEqual((v(mine["speed"]), v(mine["torque"]), v(mine["power"])), (v(entry["speed"]), v(entry["torque"]), v(entry["power"])))
        # The torque (and so the power) printed is the course drive's; the two currents printed are the exact point
        # where the current circle meets the voltage limit, which the grid of the course drive's search misses by
        # less than 0.03 A. The exact pair gives never less torque than the one printed, and at most 0.03 N m more.
        limit, voltage = drive.pm_current_limit(), drive.phase_voltage_limit()
        for row in d["against_speed"] + [d["at_speed"], lab.speed_row(9000.0)]:
            found, exact = drive.pm_capability(v(row["speed"])), lab.largest_torque(v(row["speed"]))
            self.assertEqual(v(row["torque"]), found["torque"])
            self.assertEqual((v(row["i_d"]), v(row["i_q"])), (exact["i_d"], exact["i_q"]))
            self.assertAlmostEqual(math.hypot(v(row["i_d"]), v(row["i_q"])), limit, places=9)
            self.assertLessEqual(drive.pm_voltage(v(row["i_d"]), v(row["i_q"]), drive.pm_omega(v(row["speed"]))), voltage * (1.0 + 1e-9))
            if row["field_weakening"]:
                self.assertAlmostEqual(drive.pm_voltage(v(row["i_d"]), v(row["i_q"]), drive.pm_omega(v(row["speed"]))), voltage, places=6)
            self.assertLess(abs(v(row["i_d"]) - found["i_d"]), 0.03)
            self.assertLess(abs(v(row["i_q"]) - found["i_q"]), 0.03)
            pair = drive.pm_torque(v(row["i_d"]), v(row["i_q"]))
            self.assertEqual(v(row["torque_of_the_pair"]), pair)
            self.assertLessEqual(v(row["torque"]), pair + 1e-9)
            self.assertLess(pair - v(row["torque"]), 0.03)
        # The exact currents at the speeds a reader checked by hand.
        for speed, pair in ((4000.0, ("\u221211.16", "19.74")), (4500.0, ("\u221214.47", "17.47")), (7500.0, ("\u221221.34", "7.68"))):
            self.assertEqual((f(v(row_at(d, speed)["i_d"]), 2), f(v(row_at(d, speed)["i_q"]), 2)), pair)
        self.assertEqual((v(high["torque"]), v(high["i_d"])), (drive.pm_capability(9000.0)["torque"], lab.largest_torque(9000.0)["i_d"]))

    def test_the_limits_in_the_plane(self):
        d = lab.analyse()
        plane, limit, voltage = d["plane"], drive.pm_current_limit(), drive.phase_voltage_limit()
        # The centre of the voltage limits is -psi / L_d, outside the current circle.
        self.assertAlmostEqual(v(plane["centre_i_d"]), -drive.PM_FLUX / drive.PM_LD)
        self.assertGreater(-v(plane["centre_i_d"]), limit)
        # The half-axes of the lesson's formula at the speed of the lesson, inversely proportional to the frequency.
        omega = drive.pm_omega(lab.DEFAULT_SPEED)
        self.assertAlmostEqual(v(plane["half_axis_d"]), voltage / (omega * drive.PM_LD))
        self.assertAlmostEqual(v(plane["half_axis_q"]), voltage / (omega * drive.PM_LQ))
        rows = d["against_speed"]
        for a, b in zip(rows, rows[1:]):
            self.assertAlmostEqual(v(a["half_axis_d"]) * v(a["speed"]), v(b["half_axis_d"]) * v(b["speed"]))
            self.assertLess(v(b["half_axis_q"]), v(a["half_axis_q"]))
        # The curve the figures draw keeps the limit with resistance, and without resistance it is the ellipse of the
        # lesson to within the little the resistance shifts it: less than 3 % inside the current circle, less than 6 % anywhere.
        for speed in (3000.0, 5000.0, 8000.0):
            w = drive.pm_omega(speed)
            for i_d, i_q in lab.voltage_limit_curve(speed):
                self.assertAlmostEqual(drive.pm_voltage(i_d, i_q, w), voltage, places=6)
                ellipse = math.hypot(drive.PM_LD * i_d + drive.PM_FLUX, drive.PM_LQ * i_q) * w / voltage
                self.assertLess(abs(ellipse - 1.0), 0.03 if math.hypot(i_d, i_q) <= limit else 0.06)
        self.assertLess(abs(v(plane["limit_on_d_axis"]) - v(plane["limit_on_d_axis_without_resistance"])), 0.01)

    def test_most_torque_per_ampere(self):
        d = lab.analyse()
        top, at = d["mtpa"]["at_limit"], d["mtpa"]["at_torque"]
        limit, factor, delta = drive.pm_current_limit(), 1.5 * drive.PM_POLE_PAIRS, drive.PM_LQ - drive.PM_LD
        # The formula of the lesson, recomputed here, and the torque by its two parts.
        sine = (-drive.PM_FLUX + math.sqrt(drive.PM_FLUX ** 2 + 8.0 * delta ** 2 * limit ** 2)) / (4.0 * delta * limit)
        self.assertAlmostEqual(v(top["angle"]), math.degrees(math.asin(sine)))
        self.assertAlmostEqual(v(top["i_d"]), -limit * sine)
        self.assertAlmostEqual(v(top["i_q"]), limit * math.sqrt(1.0 - sine ** 2))
        self.assertAlmostEqual(v(top["magnet_torque"]), factor * drive.PM_FLUX * v(top["i_q"]))
        self.assertAlmostEqual(v(top["reluctance_torque"]), factor * (drive.PM_LD - drive.PM_LQ) * v(top["i_d"]) * v(top["i_q"]))
        self.assertAlmostEqual(v(top["torque"]), v(top["magnet_torque"]) + v(top["reluctance_torque"]))
        self.assertAlmostEqual(v(top["torque_q_axis_alone"]), factor * drive.PM_FLUX * limit)
        # No angle gives more, and the search without the formula finds the same angle.
        for k in range(0, 901):
            self.assertLessEqual(drive.pm_torque(*lab.on_circle(math.radians(k / 10.0), limit)), v(top["torque"]) + 1e-9)
        self.assertAlmostEqual(math.degrees(lab.mtpa_angle_search(limit)), v(top["angle"]), places=4)
        # The printed parts add up to the printed torque.
        self.assertEqual(f(float(f(v(top["magnet_torque"]), 1)) + float(f(v(top["reluctance_torque"]), 1)), 1), f(v(top["torque"]), 1))
        # The rated torque: 20 A on the q axis, less on the curve; the copper loss follows the square of the current.
        self.assertEqual((v(at["torque"]), v(at["current_q_axis_alone"])), (drive.PM_TORQUE, drive.pm_rated_current()))
        self.assertAlmostEqual(drive.pm_torque(v(at["i_d"]), v(at["i_q"])), drive.PM_TORQUE)
        self.assertAlmostEqual(math.hypot(v(at["i_d"]), v(at["i_q"])), v(at["current"]))
        self.assertAlmostEqual(v(at["i_d"]), drive.pm_mtpa(v(at["current"]))[0])
        self.assertAlmostEqual(v(at["copper_loss_saved"]), 1.0 - (v(at["current"]) / v(at["current_q_axis_alone"])) ** 2)
        # "A line of constant torque comes closest to the origin where it crosses that curve."
        for k in range(-250, 51):
            i_d = k / 10.0
            i_q = drive.PM_TORQUE / (factor * (drive.PM_FLUX + (drive.PM_LD - drive.PM_LQ) * i_d))
            self.assertGreaterEqual(math.hypot(i_d, i_q), v(at["current"]) - 1e-9)

    def test_base_speed_field_weakening_and_the_largest_speed(self):
        d = lab.analyse()
        top, at, base, high = d["mtpa"]["at_limit"], d["mtpa"]["at_torque"], d["base_speed"], d["high_speed"]
        voltage = drive.phase_voltage_limit()
        # At its base speed a pair needs all the voltage.
        for pair, speed in (((0.0, v(at["current_q_axis_alone"])), v(base["at_torque_q_axis_alone"])),
                            ((v(at["i_d"]), v(at["i_q"])), v(base["at_torque_mtpa"])),
                            ((v(top["i_d"]), v(top["i_q"])), v(base["at_current_limit_mtpa"]))):
            self.assertAlmostEqual(drive.pm_voltage(pair[0], pair[1], drive.pm_omega(speed)), voltage, places=6)
        # "The second pair gives more torque and yet a higher base speed."
        self.assertGreater(v(top["torque"]), v(at["torque"]))
        self.assertGreater(v(base["at_current_limit_mtpa"]), v(base["at_torque_q_axis_alone"]))
        self.assertLess(drive.PM_LD * v(top["i_d"]) + drive.PM_FLUX, drive.PM_FLUX)
        # Without current the back-EMF alone is the limit; that is also where its line-to-line peak is the DC link.
        self.assertAlmostEqual(drive.pm_omega(v(base["with_no_current"])) * drive.PM_FLUX, voltage)
        self.assertAlmostEqual(drive.pm_omega(v(high["speed_at_which_back_emf_reaches_dc_link"])) * drive.PM_FLUX * math.sqrt(3.0), drive.INVERTER.v_dc)
        self.assertEqual(v(base["with_no_current"]), v(high["speed_at_which_back_emf_reaches_dc_link"]))
        # Below the base speed of the current limit the point is the MTPA pair; above, it slides along the circle
        # towards the negative d axis, on the voltage limit, and the torque falls.
        rows = d["against_speed"]
        for row in rows:
            below = v(row["speed"]) < v(base["at_current_limit_mtpa"])
            self.assertEqual(row["field_weakening"], not below)
            self.assertTrue(row["reachable"])
            self.assertAlmostEqual(v(row["current"]), drive.pm_current_limit(), places=9)
            self.assertAlmostEqual(v(row["power"]), v(row["torque"]) * v(row["speed"]) * math.pi / 30.0)
            if below:
                self.assertAlmostEqual(v(row["i_d"]), v(top["i_d"]), places=9)
                self.assertLess(v(row["voltage"]), voltage)
            else:
                self.assertAlmostEqual(v(row["voltage"]), voltage, places=6)
                self.assertGreater(drive.pm_voltage(v(top["i_d"]), v(top["i_q"]), drive.pm_omega(v(row["speed"]))), voltage)
            # The course drive's search and the point where the limits meet: never more, at most 0.03 N m less.
            mine = lab.largest_torque(v(row["speed"]))
            self.assertLessEqual(v(row["torque"]), mine["torque"] + 1e-9)
            self.assertLess(mine["torque"] - v(row["torque"]), 0.03)
        weak = [row for row in rows if row["field_weakening"]]
        for a, b in zip(weak, weak[1:]):
            self.assertLess(v(b["i_d"]), v(a["i_d"]))
            self.assertLess(v(b["i_q"]), v(a["i_q"]))
            self.assertLess(v(b["torque"]), v(a["torque"]))
        # "From 4000 rpm to 6500 rpm the power stays between 14.1 kW and 15.3 kW", above the 10 kW of the inverter's
        # operating point, which uses the same current at a lower voltage.
        powers = [v(row["power"]) for row in rows if 4000.0 <= v(row["speed"]) <= 6500.0]
        self.assertEqual((f(min(powers) / 1e3, 1), f(max(powers) / 1e3, 1)), ("14.1", "15.3"))
        self.assertEqual(min(powers), v(row_at(d, 6500.0)["power"]))
        self.assertEqual(max(powers), v(d["at_speed"]["power"]))
        self.assertGreater(min(powers), drive.INVERTER.power)
        self.assertAlmostEqual(drive.pm_current_limit() / math.sqrt(2.0), drive.inverter_current())
        self.assertLess(drive.INVERTER.v_ll_rms, voltage * math.sqrt(1.5))
        # The largest speed: the whole current on the negative d axis; the resistance moves it by 3 rpm.
        top_speed = v(high["largest_speed"])
        self.assertAlmostEqual(drive.pm_voltage(-drive.pm_current_limit(), 0.0, drive.pm_omega(top_speed)), voltage, places=6)
        self.assertIsNone(lab.largest_torque(top_speed + 1.0))
        self.assertIsNotNone(lab.largest_torque(top_speed - 1.0))
        self.assertLess(abs(top_speed - v(high["largest_speed_without_resistance"])), 5.0)
        # At 9000 rpm, below that speed, the drive holds the voltage at the limit, by a d-axis current close to the whole limit.
        self.assertLess(v(high["speed"]), top_speed)
        self.assertAlmostEqual(v(high["voltage_held"]), voltage, delta=0.2)
        self.assertLess(v(high["i_d"]), -0.98 * drive.pm_current_limit())
        self.assertGreater(v(high["back_emf_peak"]), 2.0 * voltage)
        # What "Try it" asks to predict: at 7000 rpm both currents have moved towards the negative d axis and the
        # power is lower; at 20 N m MTPA saves a smaller share of the current than at 30 N m.
        fast = lab.analyse(speed=7000.0)["at_speed"]
        here = d["at_speed"]
        self.assertLess(v(fast["i_d"]), v(here["i_d"]))
        self.assertLess(v(fast["i_q"]), v(here["i_q"]))
        self.assertLess(v(fast["power"]), v(here["power"]))
        low = lab.analyse(torque=20.0)["mtpa"]["at_torque"]
        self.assertLess(v(low["current_saved"]), v(at["current_saved"]))
        self.assertGreater(v(low["current_saved"]), 0.0)

    def test_the_lab_runs_and_refuses(self):
        result = lesson_checks.lab_runs_and_refuses(self, SCRIPT, ["--speed", "0"])
        self.assertEqual((result["inputs"]["speed"]["value"], result["inputs"]["torque"]["value"]), (lab.DEFAULT_SPEED, drive.PM_TORQUE))
        for bad in (["--speed", "-100"], ["--torque", "0"], ["--torque", "40"], ["--speed", "nan"]):
            self.assertEqual(lesson_checks.run_cli(SCRIPT, *bad).returncode, 2, bad)
        for good in (["--speed", "7000"], ["--torque", "20"], ["--speed", "9500"], ["--speed", "12000"]):
            done = lesson_checks.run_cli(SCRIPT, *good)
            self.assertEqual(done.returncode, 0, good)
        # Beyond the largest speed the lab says that no pair keeps both limits.
        self.assertFalse(lab.analyse(speed=12000.0)["at_speed"]["reachable"])
        source = (lesson_checks.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIn("\nimport drive_design\n", source)
        for name in ("PM_POLE_PAIRS", "PM_FLUX", "PM_LD", "PM_LQ", "PM_RS", "PM_TORQUE", "PM_SPEED"):
            self.assertNotRegex(source, rf"(?m)^{name}\s*=", "the lab restates a parameter of the design")

    def test_self_check_answers(self):
        magnet, reluctance = 1.5 * 3 * 0.1 * 20.0, 1.5 * 3 * (0.002 - 0.005) * -10.0 * 20.0
        flux = math.hypot(0.004 * 50.0, 0.2)
        omega = 300.0 / flux
        twice = 2.0 * omega
        allowed = 300.0 / twice
        fast = 4 * 12000.0 * math.pi / 30.0
        safe = 600.0 / (math.sqrt(3.0) * 0.1)
        answers = [f(-0.1 / 0.002, 0, "A"), f(magnet, 1, "N m"), f(reluctance, 1, "N m"), f(magnet + reluctance, 1, "N m"),
                   f(flux, 3, "Wb"), f(omega, 0, "rad/s"), f(omega / 2 * 30.0 / math.pi, 0, "rpm"),
                   f(twice, 0, "rad/s"), f(allowed, 3, "Wb"), f((allowed - 0.2) / 0.004, 1, "A"),
                   f(fast, 0, "rad/s"), f(fast * 0.1, 0, "V"), f(fast * 0.1 * math.sqrt(3.0), 0, "V"), f(fast * 0.1 * math.sqrt(3.0) / 600.0, 2),
                   f(safe, 0, "rad/s"), f(safe / 4 * 30.0 / math.pi, 0, "rpm")]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("representative and assumed", "describe no product", "No AIPE tool is needed for this lesson.", "peak values per phase",
                                          "air-gap values", "field weakening", "stops switching", "resistance left out",
                                          "third-harmonic-injection-and-svm.md", "dq-frame-and-current-loop.md")),
                                  ("zh-CN", ("假设值", "不对应任何产品", "最大转矩电流比", "弱磁", "基速", "磁阻转矩", "反电动势", "磁链", "峰值", "停止开关",
                                             "third-harmonic-injection-and-svm.zh-CN.md", "dq-frame-and-current-loop.zh-CN.md"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
        self.assertTrue(any("assumed" in line for line in lab.analyse()["assumptions"]))
        # The reading order: the two neighbours of the course.
        self.assertTrue(self.text().rstrip().endswith(
            "This lesson builds on the dq model and the field-oriented control of the permanent-magnet machine. Previous: [Field-oriented control of the "
            "permanent-magnet machine](field-oriented-control-of-pmsm.md). Next: [Field-oriented control of the induction machine]"
            "(field-oriented-control-of-induction-machines.md)."))
        self.assertTrue(self.text(language="zh-CN").rstrip().endswith(
            "本课以永磁同步电机的 dq 模型和磁场定向控制为基础。上一课：[永磁同步电机的磁场定向控制](field-oriented-control-of-pmsm.zh-CN.md)。"
            "下一课：[感应电机的磁场定向控制](field-oriented-control-of-induction-machines.zh-CN.md)。"))

    def test_every_frame_of_the_speed_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows = d["against_speed"]
        data = self.manifest("md15-speed")
        self.assertEqual(len(rows), 12)
        self.assertEqual([v(r["speed"]) for r in rows], list(lab.STEP_SPEEDS))
        self.assertEqual(list(lab.STEP_SPEEDS), [2500.0 + 500.0 * k for k in range(12)])
        self.assertEqual([step["number"] for step in data["steps"]], [v(r["speed"]) for r in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], v(d["inputs"]["speed"]))
        self.assertEqual(v(d["inputs"]["speed"]), lab.DEFAULT_SPEED)
        values, wanted = [], []
        for row in rows:
            values.append(f(v(row["speed"]), 0, "rpm"))
            readouts = [f(v(row["torque"]), 1, "N m"), f(v(row["power"]) / 1e3, 1, "kW"), f(v(row["i_d"]), 2, "A") + ", " + f(v(row["i_q"]), 2, "A")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": readouts + [values[-1]]})
        self.frames_show("md15-speed", values, wanted)
        # The frames differ: the read-outs of no two steps above the base speed are the same, and below it the speed
        # and the power differ while the voltage limit of the picture shrinks.
        self.assertEqual(len({tuple(row["readouts"]["en"]) for row in wanted}), 12)
        self.assertEqual(len({f(v(row["half_axis_q"]), 1) for row in rows}), 12)


if __name__ == "__main__":
    unittest.main()
