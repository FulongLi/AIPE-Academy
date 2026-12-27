"""The lesson "Windings and the rotating field": its numbers are the lab's and the course drive's, the statements it
makes about them hold, its answers are recomputed, and every frame of the interactive figure shows what the lab
computes. The common checks are inherited."""
import cmath
import math
import unittest

import lesson_checks
from lesson_checks import LessonChecks, f, v

import drive_design as drive  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import inverter_core  # noqa: E402
import md_rotating_field as lab  # noqa: E402
import md04_rotating_field  # noqa: E402

DEGREE = "\u00b0"
SCRIPT = "labs/machines-and-drives/md_rotating_field.py"


def deg(value: float) -> str:
    return f(value + 0.0, 0) + DEGREE


def rel(value: float, sign: bool = True) -> str:
    return f(value + 0.0 if abs(value) >= 0.005 else 0.0, 2, sign=sign and abs(value) >= 0.005)


class WindingsAndTheRotatingField(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "windings-mmf-and-the-rotating-field", "curriculum/machines-and-drives/machine-fundamentals", "md.rotating-fields"
    FIGURES = md04_rotating_field
    GIVEN = ["60"]                  # seconds in a minute, in n = 60 f / p (the instant of 60 degrees is the lab's)
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 20
    INTERACTIVE = ("md04-field",)
    LATIN_ALLOWED = ("a", "b", "c")

    def quoted(self) -> list[str]:
        d = lab.analyse()
        i, now, s = d["inputs"], d["instant"], d["space_vector"]
        im, pm = d["machines"]["induction"], d["machines"]["permanent_magnet"]
        share = lambda block, h: 100.0 * v(next(row for row in block["harmonics"] if row["harmonic"] == h)["share_of_fundamental"])
        fifth = lambda block: share(block, 5)
        return [
            deg(v(d["winding"]["step"])), f(share(d["coil"], 3), 0, "%"), f(share(d["winding"], 3), 0, "%"),
            deg(v(i["spacing_of_the_windings"])), deg(2.0 * v(i["spacing_of_the_windings"])), deg(v(i["one_pole_pair"])),
            deg(v(i["step_of_the_instants"])), deg(v(i["angle"])),
            f(v(d["coil"]["fundamental"]), 2), f(fifth(d["coil"]), 0, "%"), f(fifth(d["winding"]), 1, "%"),
            rel(v(now["current_a"])), rel(v(now["current_c"])), rel(v(now["size"]), False), rel(v(d["one_phase"]["forward"]), False),
            deg(v(now["peak_at"])), deg(v(now["peak_at_swapped"])),
            f(v(im["frequency"]), 0, "Hz"), f(v(im["synchronous_speed"]), 0, "rpm"), f(1e3 * v(im["period"]), 0, "ms"),
            deg(v(im["stator_angle_per_period"])), deg(v(im["stator_angle_of_the_instant"])), f(v(im["synchronous_speed_swapped"]), 0, "rpm"),
            f(v(pm["frequency"]), 0, "Hz"), f(v(pm["synchronous_speed"]), 0, "rpm"),
            deg(v(pm["stator_angle_per_period"])), deg(v(pm["stator_angle_of_the_instant"])),
            deg(v(s["angle"])), rel(v(s["current_a"])), rel(v(s["current_b"])), rel(v(s["current_c"])), rel(v(s["vector_length"]), False),
        ]

    def test_the_numbers_are_those_of_the_course_drive_and_of_its_plan(self):
        d = lab.analyse()
        im, pm = d["machines"]["induction"], d["machines"]["permanent_magnet"]
        # What the plan quotes: four poles at 50 Hz turn the field at 1500 rpm, eight poles at 200 Hz at 3000 rpm.
        self.assertEqual((im["poles"], f(v(im["frequency"]), 0), f(v(im["synchronous_speed"]), 0)), (4, "50", "1500"))
        self.assertEqual((pm["poles"], f(v(pm["frequency"]), 0), f(v(pm["synchronous_speed"]), 0)), (8, "200", "3000"))
        self.assertEqual((im["pole_pairs"], v(im["frequency"])), (drive.IM_POLE_PAIRS, drive.IM_FREQUENCY))
        self.assertAlmostEqual(v(im["mechanical_speed"]), drive.im_synchronous_speed())
        self.assertAlmostEqual(v(im["synchronous_speed"]), v(drive.design()["induction_machine"]["synchronous_speed"]))
        self.assertEqual(pm["pole_pairs"], drive.PM_POLE_PAIRS)
        self.assertAlmostEqual(v(pm["frequency"]), drive.pm_rated()["frequency"])
        self.assertAlmostEqual(v(pm["synchronous_speed"]), drive.PM_SPEED)
        self.assertAlmostEqual(2.0 * math.pi * v(pm["frequency"]), drive.pm_omega())
        # The interactive figure of the plan: twelve steps of 30 degrees within one period.
        self.assertEqual(lab.STEPS, tuple(float(a) for a in range(0, 360, 30)))
        # The defaults of the lab are the induction machine of the design.
        self.assertEqual(d["field"], im)

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        # "Its fundamental is 4/pi times as high", and the harmonics of one coil fall as 1/h.
        self.assertAlmostEqual(v(d["coil"]["fundamental"]), 4.0 / math.pi)
        for row in d["coil"]["harmonics"]:
            self.assertAlmostEqual(v(row["share_of_fundamental"]), 1.0 / row["harmonic"])
        # The wave of one coil is square, that of three coils climbs in three steps on each side.
        self.assertEqual({lab.winding_wave(t, 1) for t in range(0, 360, 5)}, {-1.0, 1.0})
        self.assertEqual(len({round(lab.winding_wave(t + 0.5, 3), 9) for t in range(0, 360)}), 4)
        # Spread over more coils, the fifth harmonic is a smaller share of the fundamental.
        fifth = lambda block: v(next(row for row in block["harmonics"] if row["harmonic"] == 5)["share_of_fundamental"])
        self.assertLess(fifth(d["winding"]), fifth(d["coil"]))
        self.assertLess(fifth(lab.analyse(coils=5)["winding"]), fifth(d["coil"]))
        # "3 coils side by side, 20 degrees apart": the spacing is that of the lab, a third of the 60 degrees of a phase.
        self.assertEqual((d["winding"]["coils"], deg(v(d["winding"]["step"]))), (3, "20" + DEGREE))
        self.assertAlmostEqual(v(d["winding"]["step"]) * d["winding"]["coils"], lab.BELT)
        self.assertEqual(lab.coil_offsets(3), [-20.0, 0.0, 20.0])
        # "Its third harmonic only falls from 33 % to 23 %": it remains in one phase, and is larger than the fifth.
        third = lambda block: v(next(row for row in block["harmonics"] if row["harmonic"] == 3)["share_of_fundamental"])
        self.assertLess(third(d["winding"]), third(d["coil"]))
        self.assertGreater(third(d["winding"]), 5.0 * fifth(d["winding"]))
        self.assertAlmostEqual(v(d["full_waves"]["third_harmonic_of_one_phase"]), third(d["winding"]))
        # "With balanced currents the third harmonics of the three phases cancel in the sum": the three staircases
        # with all their harmonics, added at several instants; the fifth harmonic does not cancel.
        self.assertEqual(v(d["full_waves"]["third_harmonic_of_the_sum"]), 0.0)
        self.assertAlmostEqual(v(d["full_waves"]["fifth_harmonic_of_the_sum"]), fifth(d["winding"]), places=3)
        for a in (0.0, 40.0, 75.0, 200.0):
            balanced = tuple(math.cos(math.radians(a - k * 120.0)) for k in range(3))
            for coils in (1, 3):
                self.assertLess(lab.harmonic_of_the_sum(balanced, 3, coils), 1e-3)
                self.assertGreater(lab.harmonic_of_the_sum(balanced, 5, coils), 0.05)
        # Not so for currents that do not add up to zero: the third harmonic of one phase alone is there.
        self.assertAlmostEqual(lab.harmonic_of_the_sum((1.0, 0.0, 0.0), 3, 3), abs(v(d["winding"]["harmonics"][0]["size"])), places=3)
        # One phase alone stays at its axis: the peak of its wave is at 0 or at 180 degrees at every instant.
        for a in (20.0, 75.0, 130.0, 250.0):
            _, place = lab.peak((math.cos(math.radians(a)), 0.0, 0.0))
            self.assertIn(round(place), (0, 180))
        # "The sum is one wave of the constant size 1.50, and its peak sits at theta = omega t", at every step.
        self.assertEqual(len(d["against_time"]), 12)
        for row in d["against_time"]:
            three = (v(row["current_a"]), v(row["current_b"]), v(row["current_c"]))
            self.assertAlmostEqual(sum(three), 0.0)
            self.assertAlmostEqual(v(row["size"]), 1.5)
            self.assertAlmostEqual(v(row["peak_at"]), v(row["angle"]))
            for theta in range(0, 360, 20):
                self.assertAlmostEqual(lab.total(three, theta), 1.5 * math.cos(math.radians(theta - v(row["angle"]))))
            # "The same wave, travelling the other way."
            self.assertAlmostEqual(v(row["peak_at_swapped"]), (360.0 - v(row["angle"])) % 360.0)
            # The space vector of the inverter lessons: two thirds of the sum of the arrows, at the place of the peak.
            vector = complex(*inverter_core.clarke(*three))
            arrows = sum(i * cmath.exp(1j * math.radians(k * 120.0)) for k, i in enumerate(three))
            self.assertAlmostEqual(abs(vector - 2.0 / 3.0 * arrows), 0.0)
            self.assertAlmostEqual(v(row["vector_length"]), 1.0)
            self.assertAlmostEqual(abs(cmath.exp(1j * math.radians(v(row["vector_angle"]))) - cmath.exp(1j * math.radians(v(row["peak_at"])))), 0.0)
        # "Two waves of size 0.50 that travel in opposite directions": the forward three coincide, the backward three cancel.
        half = v(d["one_phase"]["forward"])
        for a in (0.0, 40.0, 200.0):
            forward = sum(half * cmath.exp(1j * math.radians(a)) for k in range(3))
            backward = sum(half * cmath.exp(1j * math.radians(-a + 2.0 * k * 120.0)) for k in range(3))
            self.assertAlmostEqual(abs(forward), 1.5)
            self.assertAlmostEqual(abs(backward), 0.0)
        # The instant of the figures and of the worked example.
        now = d["instant"]
        self.assertEqual((rel(v(now["current_a"])), rel(v(now["current_b"])), rel(v(now["current_c"]))), ("+0.50", "+0.50", lesson_checks.MINUS + "1.00"))
        # Pole pairs: in one period the field moves one pole pair, 1/p of a turn; the angle on the stator is theta / p.
        for row in d["machines"].values():
            self.assertAlmostEqual(v(row["stator_angle_per_period"]) * row["pole_pairs"], 360.0)
            self.assertAlmostEqual(v(row["stator_angle_of_the_instant"]) * row["pole_pairs"], v(d["inputs"]["angle"]))
            self.assertAlmostEqual(v(row["synchronous_speed"]) / 60.0 * v(row["period"]) * 360.0, v(row["stator_angle_per_period"]))
            self.assertAlmostEqual(v(row["synchronous_speed_swapped"]), -v(row["synchronous_speed"]))
        # The space-vector figure: an instant at which no contribution vanishes.
        s = d["space_vector"]
        self.assertTrue(all(abs(v(s[key])) > 0.1 for key in ("current_a", "current_b", "current_c")))
        self.assertAlmostEqual(v(s["size"]), v(s["field_per_vector"]) * v(s["vector_length"]))
        self.assertAlmostEqual(v(s["vector_angle"]), v(s["angle"]))
        # What "Try it" asks to predict: at 60 Hz the field of the four-pole machine turns at 1800 rpm and still moves 180 degrees in one period.
        faster = lab.analyse(frequency=60.0)["field"]
        self.assertAlmostEqual(v(faster["synchronous_speed"]), 1800.0)
        self.assertAlmostEqual(v(faster["stator_angle_per_period"]), v(d["machines"]["induction"]["stator_angle_per_period"]))

    def test_the_lab_runs_and_refuses(self):
        lesson_checks.lab_runs_and_refuses(self, SCRIPT, ["--coils", "0"])
        for bad in (["--angle", "400"], ["--frequency", "0"], ["--pole-pairs", "0"], ["--coils", "13"]):
            self.assertEqual(lesson_checks.run_cli(SCRIPT, *bad).returncode, 2, bad)
        for good in (["--angle", "150"], ["--frequency", "60"], ["--coils", "1"], ["--pole-pairs", "4", "--frequency", "200"]):
            self.assertEqual(lesson_checks.run_cli(SCRIPT, *good).returncode, 0, good)

    def test_self_check_answers(self):
        alpha, beta = inverter_core.clarke(6.0, -2.0, -4.0)
        answers = [f(60 * 50 / 3, 0, "rpm"), f(3 * 1800 / 60, 0, "Hz"), f(60 * 50 / 2, 0, "rpm"),
                   f(10 * math.cos(math.radians(90)) + 0.0, 0, "A"), f(10 * math.cos(math.radians(90 - 120)), 2, "A"),
                   f(10 * math.cos(math.radians(90 - 240)), 2, "A"), f(90 / 2, 0) + DEGREE,
                   f(4 / math.pi * 200, 0, "A"), f(4 / math.pi * 200 / 5, 0, "A"),
                   f(alpha, 0, "A"), f(beta, 2, "A"), f(math.hypot(alpha, beta), 2, "A"), f(math.degrees(math.atan2(beta, alpha)), 1) + DEGREE]
        self.assertEqual(answers[3], "0 A")
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("representative and assumed", "describe no product", "No AIPE tool is needed for this lesson.", "holds no winding data")),
                                  ("zh-CN", ("假设值", "不对应任何产品", "没有绕组数据", "（英文）"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
        result = lab.analyse()
        self.assertTrue(any("assumed" in line for line in result["assumptions"]))
        self.assertTrue(any("no winding data" in line for line in result["assumptions"]))

    def test_every_frame_of_the_instant_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows = d["against_time"]
        data = self.manifest("md04-field")
        self.assertEqual(len(rows), 12)
        self.assertEqual([step["number"] for step in data["steps"]], [v(r["angle"]) for r in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], v(d["inputs"]["angle"]))
        wanted = []
        for row in rows:
            readouts = [rel(v(row["current_a"])), rel(v(row["size"]), False), deg(v(row["peak_at"]))]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts},
                           "drawn": readouts + [rel(v(row["current_b"])), rel(v(row["current_c"])), "= " + deg(v(row["angle"]))]})
        self.frames_show("md04-field", [deg(v(r["angle"])) for r in rows], wanted)
        # The frames differ: the peak is at another place in each.
        self.assertEqual(len({deg(v(r["peak_at"])) for r in rows}), 12)


if __name__ == "__main__":
    unittest.main()
