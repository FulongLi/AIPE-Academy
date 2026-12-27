"""The lesson "The DC machine: armature circuit and torque-speed line": its numbers are the lab's and the course
drive's, the statements it makes about them hold, its answers are recomputed, and every frame of the interactive
figure shows what the lab computes. The common checks are inherited."""
import math
import unittest

import lesson_checks
from lesson_checks import LessonChecks, f, v

import drive_design as drive  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import md_dc_machine as lab  # noqa: E402
import md05_dc_machine  # noqa: E402

LAB = "labs/machines-and-drives/md_dc_machine.py"


class DcMachineModelAndTorqueSpeedCurve(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "dc-machine-model-and-torque-speed-curve", "curriculum/machines-and-drives/dc-and-ac-machines", "md.dc-machines"
    FIGURES = md05_dc_machine
    GIVEN = []
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 20
    INTERACTIVE = ("md05-voltage",)
    LATIN_ALLOWED = ("rpm",)        # the unit of the speed

    @classmethod
    def setUpClass(cls):
        cls.d = lab.analyse()
        cls.half = lab.analyse(voltage=0.5 * drive.DC_VOLTAGE)
        cls.weak = lab.analyse(field=lab.FIELD_SHARES[1])

    def quoted(self) -> list[str]:
        d, half, weak = self.d, self.half, self.weak
        m, r, ends, load, p, s = d["machine"], d["rated"], d["line"], d["load"], d["point"], d["start"]
        return [
            f(v(r["voltage"]), 0, "V"), f(v(r["current"]), 0, "A"), f(v(m["resistance"]), 1, "Ω"), f(v(r["resistive_drop"]), 0, "V"),
            f(v(r["emf"]), 0, "V"), f(v(m["constant"]), 1, "V s/rad"), f(v(r["speed_rpm"]), 0, "rpm"), f(v(r["torque"]), 1, "N m"),
            f(v(ends["no_load_speed_rpm"]), 0, "rpm"), f(v(ends["stall_current"]), 0, "A"), f(v(ends["stall_torque"]), 0, "N m"),
            f(v(r["speed_drop_from_no_load"]), 0, "rad/s"), f(100.0 * v(load["share_of_rated_torque_at_rated_speed"]), 0, "%"),
            f(v(p["speed_rpm"]), 0, "rpm"), f(v(p["current"]), 1, "A"), f(v(load["iron_loss_at_rated_speed"]), 0, "W"),
            f(v(load["iron_loss_as_a_torque_at_rated_speed"]), 2, "N m"), f(v(r["current_limit_of_the_drive"]), 0, "A"),
            f(v(half["inputs"]["voltage"]), 0, "V"), f(v(half["point"]["speed_rpm"]), 0, "rpm"),
            f(100.0 * v(weak["inputs"]["field_share"]), 0, "%"), f(v(weak["line"]["no_load_speed_rpm"]), 0, "rpm"),
            f(v(weak["point"]["speed_rpm"]), 0, "rpm"), f(v(weak["point"]["current"]), 1, "A"),
            f(1e3 * v(m["electrical_time_constant"]), 1, "ms"), f(1e3 * v(m["mechanical_time_constant"]), 1, "ms"),
            f(v(s["peak_current"]), 0, "A"), f(1e3 * v(s["peak_time"]), 0, "ms"), f(v(s["peak_multiple_of_rated_current"]), 1),
            f(v(r["speed_drop_from_no_load_rpm"]), 0, "rpm"), f(100.0 * v(r["speed_drop_share_of_no_load_speed"]), 0, "%"),
            f(v(load["friction"]), 1, "N m"), f(v(p["speed_rpm_with_iron_loss_in_the_balance"]), 0, "rpm"),
            f(v(p["current_with_iron_loss_in_the_balance"]), 1, "A"), f(v(s["emf_at_peak_current"]), 0, "V"),
            f(v(m["ratio_of_time_constants"]), 2), f(v(s["largest_speed_rpm"]), 0, "rpm"), f(100.0 * v(s["overshoot"]), 1, "%"),
            f(v(m["damping_without_load"]), 2),
        ]

    def test_the_numbers_are_those_of_the_course_drive_and_of_its_plan(self):
        d, rated = self.d, drive.dc_rated()
        m, r, ends = d["machine"], d["rated"], d["line"]
        # What the plan quotes: 400 V and 16 A give 376 V of back-EMF, 1496 rpm and 38.4 N m; 1592 rpm at no load and
        # 267 A at standstill. The design notes: 13.3 ms and 26.0 ms.
        self.assertEqual((f(v(r["voltage"]), 0), f(v(r["current"]), 0), f(v(r["emf"]), 0), f(v(r["speed_rpm"]), 0), f(v(r["torque"]), 1),
                          f(v(ends["no_load_speed_rpm"]), 0), f(v(ends["stall_current"]), 0)), ("400", "16", "376", "1496", "38.4", "1592", "267"))
        self.assertEqual((f(1e3 * v(m["electrical_time_constant"]), 1), f(1e3 * v(m["mechanical_time_constant"]), 1)), ("13.3", "26.0"))
        self.assertEqual((v(r["voltage"]), v(r["current"]), v(m["resistance"]), v(m["inductance"]), v(m["constant"]), v(m["inertia"])),
                         (drive.DC_VOLTAGE, drive.DC_CURRENT, drive.DC_RESISTANCE, drive.DC_INDUCTANCE, drive.DC_CONSTANT, drive.DC_INERTIA))
        for key, value in (("emf", rated["emf"]), ("speed", rated["omega"]), ("torque", rated["torque"])):
            self.assertAlmostEqual(v(r[key]), value)
        self.assertAlmostEqual(v(ends["no_load_speed"]), rated["no_load_omega"])
        self.assertAlmostEqual(v(ends["stall_current"]), rated["stall_current"])
        self.assertAlmostEqual(v(m["electrical_time_constant"]), rated["electrical_time_constant"])
        self.assertAlmostEqual(v(m["mechanical_time_constant"]), rated["mechanical_time_constant"])
        # The load is the fan of the design: friction plus c w^2, 80 % of the rated torque at rated speed.
        load = d["load"]
        self.assertEqual(v(load["friction"]), drive.DC_FRICTION)
        self.assertAlmostEqual(v(load["fan_coefficient"]), drive.fan_coefficient(rated["torque"], drive.DC_FRICTION, rated["omega"]))
        self.assertAlmostEqual(v(load["torque_at_rated_speed"]), drive.LOAD_SHARE * rated["torque"])
        self.assertEqual(v(load["iron_loss_at_rated_speed"]), drive.DC_IRON_LOSS)
        self.assertAlmostEqual(v(load["iron_loss_as_a_torque_at_rated_speed"]), drive.DC_IRON_LOSS / rated["omega"])
        self.assertEqual(v(r["current_limit_of_the_drive"]), drive.DC_CURRENT)

    def test_statements_about_the_numbers_hold(self):
        d = self.d
        m, r, ends, p, s = d["machine"], d["rated"], d["line"], d["point"], d["start"]
        k, resistance = v(m["constant"]), v(m["resistance"])
        # "At the no-load speed the back-EMF equals the voltage"; "at standstill only the resistance limits the current".
        self.assertAlmostEqual(k * v(ends["no_load_speed"]), v(r["voltage"]))
        self.assertAlmostEqual(v(ends["stall_torque"]), k * v(r["voltage"]) / resistance)
        self.assertAlmostEqual(lab.line_torque(v(ends["no_load_speed"]), v(r["voltage"]), k), 0.0)
        self.assertAlmostEqual(lab.line_torque(v(r["speed"]), v(r["voltage"]), k), v(r["torque"]))
        # The operating point: the armature circuit and the balance of air-gap torque and load torque, friction included.
        self.assertAlmostEqual(v(p["emf"]) + resistance * v(p["current"]), v(r["voltage"]))
        self.assertAlmostEqual(v(p["torque"]), lab.load_torque(v(p["speed"])))
        self.assertLess(v(p["current"]), v(r["current"]))
        # The iron loss is left out of the balance and taken off the power at the shaft, as the design does.
        self.assertAlmostEqual(v(p["shaft_power"]), v(p["air_gap_power"]) - v(p["friction_loss"]) - v(p["iron_loss"]))
        self.assertAlmostEqual(v(p["iron_loss"]), drive.DC_IRON_LOSS * (v(p["speed"]) / drive.dc_rated()["omega"]) ** 2)
        self.assertLess(v(d["load"]["iron_loss_as_a_torque_at_rated_speed"]), 0.03 * v(r["torque"]))
        # With the iron loss in the balance the point would move a little: slower, with more current. The lesson says
        # "1511 rpm and 13.5 A instead of 1513 rpm and 13.1 A" and keeps the point without it.
        self.assertEqual((f(v(p["speed_rpm_with_iron_loss_in_the_balance"]), 0), f(v(p["current_with_iron_loss_in_the_balance"]), 1),
                          f(v(p["speed_rpm"]), 0), f(v(p["current"]), 1)), ("1511", "13.5", "1513", "13.1"))
        other = lab.point_with_iron_loss(v(r["voltage"]), k)
        iron_torque = drive.DC_IRON_LOSS * other["omega"] / drive.dc_rated()["omega"] ** 2
        self.assertAlmostEqual(k * other["current"], lab.load_torque(other["omega"]) + iron_torque)
        self.assertAlmostEqual(v(r["voltage"]), resistance * other["current"] + k * other["omega"])
        # The speed drop from no load to the rated current, in rpm and as a share: R i / v.
        self.assertAlmostEqual(v(r["speed_drop_from_no_load_rpm"]), drive.rpm(v(r["speed_drop_from_no_load"])))
        self.assertAlmostEqual(v(r["speed_drop_share_of_no_load_speed"]), resistance * v(r["current"]) / v(r["voltage"]))
        # "A lower voltage moves the line to the left and does not turn it": the same speed drop for a torque at every voltage.
        rows = d["against_voltage"]
        self.assertEqual([v(row["voltage"]) for row in rows], [0.0, 50.0, 100.0, 150.0, 200.0, 250.0, 300.0, 350.0, 400.0])
        for row in rows:
            self.assertAlmostEqual(v(row["no_load_speed"]), v(row["voltage"]) / k)
            if row["runs"]:
                self.assertAlmostEqual((v(row["no_load_speed"]) - v(row["speed"])) / v(row["torque"]), v(ends["speed_drop_per_torque"]))
        speeds = [v(row["speed"]) for row in rows]
        self.assertEqual(speeds, sorted(speeds))
        self.assertEqual((v(rows[0]["speed"]), v(rows[0]["current"]), v(rows[0]["torque"]), rows[0]["runs"]), (0.0, 0.0, 0.0, False))
        self.assertAlmostEqual(v(self.half["point"]["speed"]), v(rows[4]["speed"]))
        # A weaker field: a higher no-load speed, a flatter line, and on this fan more than the rated current.
        fields = d["against_field"]
        self.assertEqual(v(fields[0]["field_share"]), 1.0)
        for strong, weak in zip(fields, fields[1:]):
            self.assertGreater(v(weak["no_load_speed"]), v(strong["no_load_speed"]))
            self.assertLess(v(weak["stall_torque"]) / v(weak["no_load_speed"]), v(strong["stall_torque"]) / v(strong["no_load_speed"]))
            self.assertGreater(v(weak["speed"]), v(strong["speed"]))
            self.assertGreater(v(weak["current"]), v(r["current"]))
        self.assertAlmostEqual(v(self.weak["point"]["current"]), v(fields[1]["current"]))
        self.assertAlmostEqual(v(self.weak["machine"]["constant"]), lab.FIELD_SHARES[1] * drive.DC_CONSTANT)
        self.assertNotIn("iron_loss", self.weak["point"])
        # The mechanical time constant is the time the standstill torque needs to bring the inertia to the no-load speed.
        self.assertAlmostEqual(v(m["mechanical_time_constant"]), v(m["inertia"]) * v(ends["no_load_speed"]) / v(ends["stall_torque"]))
        # The start: the simulation ends on the analytic point; the peak lies between the rated and the standstill current.
        self.assertAlmostEqual(v(s["final_speed"]), v(p["speed"]), delta=1e-3 * v(p["speed"]))
        self.assertAlmostEqual(v(s["final_current"]), v(p["current"]), delta=1e-2)
        self.assertLess(v(s["peak_current"]), v(ends["stall_current"]))
        self.assertGreater(v(s["peak_current"]), 10.0 * v(r["current"]))
        self.assertAlmostEqual(v(s["peak_multiple_of_rated_current"]), v(s["peak_current"]) / drive.DC_CURRENT)
        self.assertGreater(v(s["largest_speed"]), v(p["speed"]))        # "passes slightly above its final value"
        self.assertLess(v(s["overshoot"]), 0.1)
        self.assertAlmostEqual(v(s["overshoot"]), v(s["largest_speed"]) / v(p["speed"]) - 1.0, delta=1e-4)
        # "When tau_m is less than four times tau_e, current and speed swing past their final values": the ratio, the
        # damping of the idealised system without load torque (tau_m tau_e s^2 + tau_m s + 1), and the swing itself.
        ratio = v(m["mechanical_time_constant"]) / v(m["electrical_time_constant"])
        self.assertAlmostEqual(v(m["ratio_of_time_constants"]), ratio)
        self.assertLess(ratio, 4.0)
        self.assertTrue(m["overshoots_without_load"])
        natural = 1.0 / math.sqrt(v(m["mechanical_time_constant"]) * v(m["electrical_time_constant"]))
        self.assertAlmostEqual(v(m["damping_without_load"]), 0.5 * v(m["mechanical_time_constant"]) * natural)
        self.assertAlmostEqual(v(m["damping_without_load"]), 0.5 * math.sqrt(ratio))
        self.assertLess(v(m["damping_without_load"]), 1.0)
        after = [v(row["current"]) for row in s["trace"] if v(row["time"]) > v(s["peak_time"])]
        self.assertLess(min(after), v(p["current"]))                    # the current swings below its final value
        # At the peak of the current the back-EMF is what keeps it below the standstill current.
        self.assertAlmostEqual(v(s["emf_at_peak_current"]), v(r["voltage"]) - resistance * v(s["peak_current"]), delta=0.5)
        self.assertEqual(f(v(s["emf_at_peak_current"]), 0), "143")
        self.assertLess(v(s["largest_speed"]), v(ends["no_load_speed"]))
        self.assertAlmostEqual(v(s["duration"]), lab.START_SPAN * v(m["mechanical_time_constant"]), delta=1e-4)
        # What "Try it" asks to predict: at half the voltage the no-load speed and the standstill current halve, and the
        # speed drop from no load to the rated current stays.
        h = self.half
        self.assertAlmostEqual(v(h["line"]["no_load_speed"]), 0.5 * v(ends["no_load_speed"]))
        self.assertAlmostEqual(v(h["line"]["stall_current"]), 0.5 * v(ends["stall_current"]))
        self.assertAlmostEqual(v(h["line"]["speed_drop_per_torque"]) * v(r["torque"]), v(r["speed_drop_from_no_load"]))
        self.assertAlmostEqual(v(h["line"]["speed_drop_per_torque"]), v(ends["speed_drop_per_torque"]))

    def test_the_lab_runs_and_refuses(self):
        lesson_checks.lab_runs_and_refuses(self, LAB, ["--voltage", "500"])
        for bad in (["--voltage", "-1"], ["--field", "0"], ["--field", "1.2"]):
            self.assertEqual(lesson_checks.run_cli(LAB, *bad).returncode, 2, bad)
        # Without a voltage the machine stays at rest and there is no start to simulate.
        still = lab.analyse(voltage=0.0)
        self.assertFalse(still["start"]["runs"])
        self.assertEqual(v(still["point"]["speed"]), 0.0)

    def test_self_check_answers(self):
        k, resistance, voltage, torque = 0.5, 2.0, 100.0, 5.0
        current = torque / k
        weak = 0.8 * k
        answers = [f(voltage / k, 0, "rad/s"), f(voltage / resistance, 0, "A"), f(k * voltage / resistance, 0, "N m"),
                   f(current, 0, "A"), f(resistance * current, 0, "V"), f(voltage - resistance * current, 0, "V"),
                   f((voltage - resistance * current) / k, 0, "rad/s"),
                   f(60.0 - resistance * current, 0, "V"), f((60.0 - resistance * current) / k, 0, "rad/s"), f(60.0 / k, 0, "rad/s"),
                   f(60.0 / k - (60.0 - resistance * current) / k, 0, "rad/s"),
                   f(weak, 1, "V s/rad"), f(torque / weak, 1, "A"), f(resistance * torque / weak, 0, "V"),
                   f(voltage - resistance * torque / weak, 0, "V"), f((voltage - resistance * torque / weak) / weak, 1, "rad/s"),
                   f(1e3 * 0.01 / resistance, 0, "ms"), f(1e3 * 0.02 * resistance / k ** 2, 0, "ms")]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("representative and assumed", "describe no product", "No AIPE tool is needed for this lesson.",
                                          "friction included", "leaves it out", "bearings and brushes", "less than four times")),
                                  ("zh-CN", ("假设值", "不对应任何产品", "含摩擦", "没有计入", "轴承和电刷", "堵转", "驱动器"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
        self.assertTrue(any("assumed" in line for line in self.d["assumptions"]))
        self.assertTrue(any("iron loss" in line for line in self.d["assumptions"]))
        self.assertNotIn("调速系统", self.text(language="zh-CN"))

    def test_every_frame_of_the_voltage_shows_what_the_lab_computes(self):
        rows = self.d["against_voltage"]
        data = self.manifest("md05-voltage")
        self.assertEqual(len(rows), 9)
        self.assertEqual([step["number"] for step in data["steps"]], [v(row["voltage"]) for row in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], drive.DC_VOLTAGE)
        wanted = []
        for row in rows:
            readouts = [f(v(row["speed_rpm"]) + 0.0, 0, "rpm"), f(v(row["current"]) + 0.0, 1, "A"), f(v(row["torque"]) + 0.0, 1, "N m")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": readouts + [f(v(row["voltage"]), 0, "V")]})
        self.frames_show("md05-voltage", [f(v(row["voltage"]), 0, "V") for row in rows], wanted)
        # The frames differ: the operating point of every step is another one.
        self.assertEqual(len({tuple(row["readouts"]["en"]) for row in wanted}), len(rows))


if __name__ == "__main__":
    unittest.main()
