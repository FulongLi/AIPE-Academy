"""The lesson "Force, torque and back-EMF: one coil in a field": its numbers are the lab's and the course drive's, the
statements it makes about them hold, its answers are recomputed, and every frame of the interactive figure shows what
the lab computes. The common checks are inherited."""
import math
import unittest

import lesson_checks
from lesson_checks import LessonChecks, f, v

import drive_design as drive  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import md_force_torque as lab  # noqa: E402
import md01_force_torque  # noqa: E402

DEGREE = "\u00b0"
MINUS = lesson_checks.MINUS


class ForceTorqueAndBackEmf(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "force-torque-and-back-emf", "curriculum/machines-and-drives/machine-fundamentals", "md.electromechanics"
    FIGURES = md01_force_torque
    GIVEN = ["30", "45"]            # the angle the coil is drawn at, and the angle of the largest reluctance torque
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 20
    INTERACTIVE = ("md01-angle",)

    def quoted(self) -> list[str]:
        d = lab.analyse()
        m, c, r, here = d["machine"], d["coil"], d["reluctance"], d["coil"]["at_the_angle"]
        coils = next(row for row in d["coils"] if row["coils"] == 16)
        return [
            f(v(m["constant"]), 1, "V s/rad"), f(v(m["constant"]), 1, "N m/A"), f(v(m["constant"]), 1, "N m"), f(v(m["constant"]), 1, "V"),
            f(v(d["inputs"]["current"]), 0, "A"), f(v(m["torque"]), 1, "N m"), f(v(d["inputs"]["speed"]), 1, "rad/s"),
            f(v(d["inputs"]["speed_rpm"]), 0, "rpm"), f(v(m["emf"]), 0, "V"), f(v(m["electrical_power"]) / 1e3, 1, "kW"),
            f(v(m["mechanical_power"]) / 1e3, 1, "kW"), f(v(c["peak_constant"]), 2, "N m/A"),
            f(v(here["torque"]), 1, "N m"), f(v(here["emf"]), 0, "V"), f(coils["coils"], 0), f(100.0 * v(coils["ripple"]), 1, "%"),
            f(1e3 * v(r["smallest_inductance"]), 0, "mH"), f(1e3 * v(r["largest_inductance"]), 0, "mH"), f(v(r["current"]), 0, "A"),
            f(v(r["peak_torque"]), 1, "N m"),
        ]

    def test_the_numbers_are_those_of_the_course_drive_and_of_its_plan(self):
        d, rated = lab.analyse(), drive.dc_rated()
        m = d["machine"]
        # What the plan quotes: 2.4 V s/rad, so 16 A give 38.4 N m and 156.7 rad/s give 376 V; 6.0 kW on both sides.
        self.assertEqual(v(m["constant"]), drive.DC_CONSTANT)
        self.assertEqual(v(d["inputs"]["current"]), drive.DC_CURRENT)
        self.assertEqual(v(d["inputs"]["speed"]), rated["omega"])
        self.assertEqual((f(v(m["constant"]), 1), f(v(d["inputs"]["current"]), 0), f(v(m["torque"]), 1), f(v(d["inputs"]["speed"]), 1),
                          f(v(m["emf"]), 0), f(v(m["electrical_power"]) / 1e3, 1)), ("2.4", "16", "38.4", "156.7", "376", "6.0"))
        self.assertAlmostEqual(v(m["torque"]), rated["torque"])
        self.assertAlmostEqual(v(m["emf"]), rated["emf"])
        self.assertAlmostEqual(v(m["terminal_voltage"]), drive.DC_VOLTAGE)
        self.assertEqual((v(d["reluctance"]["smallest_inductance"]), v(d["reluctance"]["largest_inductance"])), (drive.PM_LD, drive.PM_LQ))
        self.assertEqual(v(d["reluctance"]["current"]), drive.pm_rated_current())

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        m, c = d["machine"], d["coil"]
        # The two sides of the air gap carry the same power, and the machine is a motor at a positive current.
        self.assertAlmostEqual(v(m["electrical_power"]), v(m["mechanical_power"]))
        self.assertEqual(m["mode"], "motor")
        # With the current reversed at the same speed the torque reverses and the same power flows back: a generator.
        g = lab.analyse(current=-drive.DC_CURRENT)["machine"]
        self.assertEqual(g["mode"], "generator")
        self.assertAlmostEqual(v(g["torque"]), -v(m["torque"]))
        self.assertAlmostEqual(v(g["electrical_power"]), -v(m["electrical_power"]))
        self.assertAlmostEqual(v(g["emf"]), v(m["emf"]))
        # One coil: the same factor in torque and voltage at every angle; its mean behind the commutator is the constant.
        for row in c["against_angle"]:
            self.assertAlmostEqual(v(row["torque"]) * v(d["inputs"]["speed"]), v(row["emf"]) * v(d["inputs"]["current"]))
            self.assertAlmostEqual(v(row["constant"]), v(c["peak_constant"]) * math.cos(math.radians(v(row["angle"]))))
            self.assertGreaterEqual(v(row["commutated_torque"]), 0.0)
        self.assertAlmostEqual(v(c["peak_constant"]) * 2.0 / math.pi, v(m["constant"]))
        self.assertAlmostEqual(v(c["mean_torque"]), v(m["torque"]))
        # "Alone, the coil pushes forwards for half a turn and backwards for the other half."
        signs = [v(row["torque"]) for row in c["against_angle"]]
        self.assertEqual(sum(1 for s in signs if s > 1e-9), sum(1 for s in signs if s < -1e-9))
        # More coils, less ripple.
        ripples = [v(row["ripple"]) for row in d["coils"]]
        self.assertEqual(ripples, sorted(ripples, reverse=True))
        # The reluctance torque is zero where the inductance is largest and smallest, and pulls towards the largest.
        curve = {v(p["angle"]): p for p in d["reluctance"]["curve"]}
        self.assertAlmostEqual(v(curve[0.0]["torque"]), 0.0)
        self.assertAlmostEqual(v(curve[90.0]["torque"]), 0.0)
        self.assertEqual(v(curve[0.0]["inductance"]), max(v(p["inductance"]) for p in curve.values()))
        self.assertLess(v(curve[45.0]["torque"]), 0.0)   # at a positive angle the torque turns the rotor back
        self.assertAlmostEqual(-v(curve[45.0]["torque"]), v(d["reluctance"]["peak_torque"]))
        self.assertAlmostEqual(v(d["reluctance"]["peak_torque"]), 0.5 * drive.pm_rated_current() ** 2 * (drive.PM_LQ - drive.PM_LD))
        # What "Try it" asks to predict: at half the speed and the same current the torque stays, the back-EMF and the power halve.
        half = lab.analyse(omega=0.5 * v(d["inputs"]["speed"]))["machine"]
        self.assertAlmostEqual(v(half["torque"]), v(m["torque"]))
        self.assertAlmostEqual(v(half["emf"]), 0.5 * v(m["emf"]))
        self.assertAlmostEqual(v(half["electrical_power"]), 0.5 * v(m["electrical_power"]))

    def test_the_lab_runs_and_refuses(self):
        lesson_checks.lab_runs_and_refuses(self, "labs/machines-and-drives/md_force_torque.py", ["--current", "0"])
        for bad in (["--angle", "400"], ["--reluctance-current", "-1"], ["--speed", "0"]):
            self.assertEqual(lesson_checks.run_cli("labs/machines-and-drives/md_force_torque.py", *bad).returncode, 2, bad)

    def test_self_check_answers(self):
        k = 2 * 50 * 0.8 * 0.2 * 0.05
        answers = [f(0.8 * 30 * 0.2, 1, "N"), f(k, 1, "Wb"), f(k * 5, 0, "N m"), f(k * 100, 0, "V"), f(k * 100 * math.cos(math.radians(60)), 0, "V"),
                   f(0.5 * 200, 0, "V"), f(0.5 * -10, 0, "N m"), f(0.5 * 200 * -10, 0, "W")]
        # Question 5: T = ½ i² dL/dθ with dL/dθ = −2 × 15 mH × sin 2θ; opposite signs at 45° and at 135°.
        answers += [f(0.5 * 4 ** 2 * -2 * 0.015 * math.sin(math.radians(2 * angle)), 2, "N m", sign=True) for angle in (45, 135)]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("representative and assumed", "describe no product", "No AIPE tool is needed for this lesson.")),
                                  ("zh-CN", ("假设值", "不对应任何产品"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
        self.assertTrue(any("assumed" in line for line in lab.analyse()["assumptions"]))

    def test_every_frame_of_the_angle_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows = d["coil"]["against_angle"]
        data = self.manifest("md01-angle")
        self.assertEqual(len(rows), 12)
        self.assertEqual([step["number"] for step in data["steps"]], [v(r["angle"]) for r in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], v(d["inputs"]["angle"]))
        signed = lambda value, digits, unit, least: f(value + 0.0, digits, unit, sign=abs(value) >= least)
        wanted = []
        for row in rows:
            readouts = [signed(v(row["torque"]), 1, "N m", 0.05), signed(v(row["emf"]), 0, "V", 0.5), f(v(row["commutated_torque"]) + 0.0, 1, "N m")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts},
                           "drawn": readouts + [f(v(row["commutated_emf"]) + 0.0, 0, "V"), f"{v(row['angle']):.0f}{DEGREE}"]})
        self.frames_show("md01-angle", [f"{v(r['angle']):.0f}{DEGREE}" for r in rows], wanted)
        # Where the coil stands across the field the frame says that the commutator is changing over, not which way it stands.
        for step in data["steps"]:
            changing = step["number"] in (90.0, 270.0)
            self.assertEqual("changing over" in step["alt"]["en"], changing, step["number"])
            self.assertEqual("正在换接" in step["alt"]["zh-CN"], changing, step["number"])
            self.assertIn("at the brushes", step["alt"]["en"])
            self.assertIn("电刷上为", step["alt"]["zh-CN"])


if __name__ == "__main__":
    unittest.main()
