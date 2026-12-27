"""The lesson "dq models of AC machines: the machine as two DC circuits": its numbers are the lab's and those of the
course drive, the statements it makes about them hold, its answers are recomputed, and every frame of the interactive
figure shows what the lab computes. The common checks are inherited."""
import cmath
import math
import unittest

import lesson_checks
from lesson_checks import LessonChecks, f, v

import drive_design as drive  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import inverter_core  # noqa: E402
import inverter_dq_current_loop as inverter_dq  # noqa: E402
import md_induction_circuit as circuit_lab  # noqa: E402
import md_machine_dq as lab  # noqa: E402
import md13_machine_dq  # noqa: E402

DEGREE = "\u00b0"
SCRIPT = "labs/machines-and-drives/md_machine_dq.py"


class SpaceVectorsAndMachineDqEquations(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "space-vectors-and-machine-dq-equations", "curriculum/machines-and-drives/drives-and-control", "md.machine-dq-models"
    FIGURES = md13_machine_dq
    GIVEN: list[str] = []
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 20
    INTERACTIVE = ("md13-plane",)
    LATIN_ALLOWED = ("rpm",)        # the unit of the speed

    def quoted(self) -> list[str]:
        d = lab.analyse()
        m, r, w, im = d["machine"], d["rated"], d["waves"], d["induction_machine"]
        there = d["torque"]["with_a_negative_d_current"]
        first, last = im["flux_after_a_step"][0], im["flux_after_a_step"][-1]
        return [
            f(v(m["rated_torque"]), 0, "N m"), f(v(m["rated_speed"]), 0, "rpm"), f"{v(d['instant']['rotor_angle']):.0f}{DEGREE}",
            f(v(w["frequency"]), 0, "Hz"), f(v(w["phase_voltage_peak"]), 1, "V"), f(v(r["v_d"]), 0, "V"), f(v(r["v_q"]), 0, "V"),
            f(v(r["i_q"]), 0, "A"), f(v(r["q_resistive"]), 0, "V"), f(v(m["voltage_limit"]), 1, "V"), f(v(m["torque_per_ampere"]), 1, "N m/A"),
            f(1e3 * v(m["l_d"]), 0, "mH"), f(1e3 * v(m["l_q"]), 0, "mH"), f(v(there["i_d"]), 0, "A"), f(v(there["reluctance_torque"]), 1, "N m"),
            f(v(there["magnet_torque"]), 1, "N m"), f(v(there["torque"]), 1, "N m"),
            f(v(im["rotor_time_constant"]), 3, "s"), f(100 * v(first["share"]), 1, "%"), f(100 * v(last["share"]), 1, "%"), f(v(last["time"]), 3, "s"),
            f(v(im["rotor_electrical_frequency"]), 2, "Hz"), f(v(im["slip_frequency"]), 2, "Hz"), f(v(im["stator_frequency"]), 0, "Hz"),
            f(v(im["i_d"]), 1, "A"), f(v(im["i_q"]), 1, "A"), f(v(im["torque_from_dq"]), 1, "N m"),
            f(v(r["omega_electrical"]), 0, "rad/s"), f(v(r["q_back_emf"]), 0, "V"), f(v(r["voltage_peak"]), 1, "V"), f(100 * v(r["share_of_limit"]), 1, "%"),
            f(v(r["electrical_power"]), 0, "W"), f(v(r["copper_loss"]), 0, "W"), f(v(r["shaft_power"]), 0, "W"),
        ]

    def test_the_numbers_are_those_of_the_course_drive_and_of_its_plan(self):
        d = lab.analyse()
        m, r = d["machine"], d["rated"]
        # What the plan quotes: 30 N m and 3000 rpm with no d-axis current: -251 V and 324 V, 410.2 V in all, inside 461.9 V.
        self.assertEqual((f(v(r["torque"]), 0), f(v(r["speed"]), 0), f(v(r["i_d"]), 0), f(v(r["v_d"]), 0), f(v(r["v_q"]), 0),
                          f(v(r["voltage_peak"]), 1), f(v(r["voltage_limit"]), 1)),
                         ("30", "3000", "0", lesson_checks.MINUS + "251", "324", "410.2", "461.9"))
        self.assertTrue(r["inside_the_limit"])
        # ... the design notes: all of v_d is cross-coupling; v_q is 10 V of resistive drop plus 314 V of back-EMF; 20 A peak.
        self.assertEqual((v(r["d_resistive"]), v(r["q_coupling"])), (0.0, 0.0))
        self.assertEqual(v(r["v_d"]), v(r["d_coupling"]))
        self.assertEqual((f(v(r["q_resistive"]), 0), f(v(r["q_back_emf"]), 0), f(v(r["i_q"]), 0)), ("10", "314", "20"))
        # ... and they are the course drive's: the default of the lab is its rated point.
        design = drive.pm_rated()
        self.assertEqual(d["operation"], r)
        self.assertEqual((v(d["inputs"]["speed"]), v(d["inputs"]["torque"]), v(d["inputs"]["i_d"])), (drive.PM_SPEED, drive.PM_TORQUE, 0.0))
        for mine, theirs in (("v_d", "v_d"), ("v_q", "v_q"), ("voltage_peak", "voltage_rated"), ("i_q", "current_peak"), ("q_back_emf", "back_emf_peak"),
                             ("omega_electrical", "omega_electrical"), ("frequency", "frequency"), ("shaft_power", "shaft_power"), ("copper_loss", "copper_loss")):
            self.assertAlmostEqual(v(r[mine]), design[theirs], msg=mine)
        self.assertEqual((m["pole_pairs"], m["poles"], v(m["flux_linkage"]), v(m["l_d"]), v(m["l_q"]), v(m["resistance"])),
                         (drive.PM_POLE_PAIRS, 8, drive.PM_FLUX, drive.PM_LD, drive.PM_LQ, drive.PM_RS))
        self.assertEqual((v(m["voltage_limit"]), v(m["current_limit_peak"]), v(m["rated_current_peak"])),
                         (drive.phase_voltage_limit(), drive.pm_current_limit(), drive.pm_rated_current()))
        self.assertAlmostEqual(v(m["torque_per_ampere"]), 1.5 * drive.PM_POLE_PAIRS * drive.PM_FLUX)
        # What the figures print beside the lesson.
        self.assertEqual((f(v(m["resistance"]), 2), f(v(m["flux_linkage"]), 2), f(v(r["frequency"]), 1)), ("0.50", "0.25", "200.0"))

    def test_the_transform_is_that_of_the_inverter_lessons_and_the_dq_values_stand_still(self):
        d = lab.analyse()
        r, w = d["rated"], d["waves"]
        # The lab takes the transform by import and holds no copy of it.
        source = (lesson_checks.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIn("inverter_dq.park(*inverter_core.clarke(*abc), theta)", source)
        self.assertNotIn("math.sqrt(3.0)) * ", source.partition("def induction_machine")[0])
        rows = w["against_angle"]
        self.assertEqual(len(rows), lab.WAVE_SAMPLES)
        for row in rows:
            theta = math.radians(v(row["angle"]))
            # The phase quantities are sines of the stated peak, a third of a period apart, and add up to zero.
            self.assertAlmostEqual(v(row["v_a"]) + v(row["v_b"]) + v(row["v_c"]), 0.0, delta=1e-9)
            self.assertAlmostEqual(v(row["i_a"]), -v(r["i_q"]) * math.sin(theta), delta=1e-9)
            self.assertAlmostEqual(v(row["i_b"]), -v(r["i_q"]) * math.sin(theta - 2.0 * math.pi / 3.0), delta=1e-9)
            self.assertAlmostEqual(v(row["v_a"]), v(r["voltage_peak"]) * math.cos(theta + math.atan2(v(r["v_q"]), v(r["v_d"]))), delta=1e-9)
            # Transformed here again with the functions of the inverter lessons, at the rotor angle: the constants of the rated point.
            v_d, v_q = inverter_dq.park(*inverter_core.clarke(v(row["v_a"]), v(row["v_b"]), v(row["v_c"])), theta)
            i_d, i_q = inverter_dq.abc_to_dq((v(row["i_a"]), v(row["i_b"]), v(row["i_c"])), theta)
            for got, want in ((v_d, v(r["v_d"])), (v_q, v(r["v_q"])), (i_d, 0.0), (i_q, v(r["i_q"])), (v(row["v_d"]), v(r["v_d"])), (v(row["v_q"]), v(r["v_q"]))):
                self.assertAlmostEqual(got, want, delta=1e-9)
            # The transform as the lesson prints it, two thirds of the three phase quantities against cosines and
            # (with a minus sign) sines of the rotor angle, a third of a turn apart: the same values, sign included.
            third = 2.0 * math.pi / 3.0
            for abc, d_axis, q_axis in (((v(row["i_a"]), v(row["i_b"]), v(row["i_c"])), v(row["i_d"]), v(row["i_q"])),
                                        ((v(row["v_a"]), v(row["v_b"]), v(row["v_c"])), v(row["v_d"]), v(row["v_q"]))):
                x_d = 2.0 / 3.0 * (abc[0] * math.cos(theta) + abc[1] * math.cos(theta - third) + abc[2] * math.cos(theta + third))
                x_q = -2.0 / 3.0 * (abc[0] * math.sin(theta) + abc[1] * math.sin(theta - third) + abc[2] * math.sin(theta + third))
                self.assertAlmostEqual(x_d, d_axis, delta=1e-9)
                self.assertAlmostEqual(x_q, q_axis, delta=1e-9)
                self.assertAlmostEqual(x_d, inverter_dq.abc_to_dq(abc, theta)[0], delta=1e-9)
                self.assertAlmostEqual(x_q, inverter_dq.abc_to_dq(abc, theta)[1], delta=1e-9)
        # Each transform is printed on three lines, broken before its second and its third term, so that it fits a phone's line.
        printed = (r"x_d = \tfrac23\Bigl[x_a\cos\theta", r"{} + x_b\cos\bigl(\theta - \tfrac{2\pi}{3}\bigr)", r"{} + x_c\cos\bigl(\theta + \tfrac{2\pi}{3}\bigr)\Bigr]",
                   r"x_q = -\tfrac23\Bigl[x_a\sin\theta", r"{} + x_b\sin\bigl(\theta - \tfrac{2\pi}{3}\bigr)", r"{} + x_c\sin\bigl(\theta + \tfrac{2\pi}{3}\bigr)\Bigr]")
        for language in ("en", "zh-CN"):
            self.assertIn("\n$$\n\n$$\n".join(printed), self.text(language=language))
            self.assertIn(r"\omega = p\,\omega_\mathrm{m}", self.text(language=language))      # the mechanical speed, written as in the next lesson
        self.assertLess(v(w["largest_change_of_a_dq_voltage"]), 1e-9)
        self.assertLess(v(w["largest_change_of_a_dq_current"]), 1e-9)
        # "At 3000 rpm the phase quantities alternate at 200 Hz"; the peaks of the phases are the lengths of the dq vectors.
        self.assertAlmostEqual(v(w["frequency"]), drive.PM_POLE_PAIRS * drive.PM_SPEED / 60.0)
        self.assertAlmostEqual(max(abs(v(row["v_a"])) for row in rows), v(r["voltage_peak"]), delta=0.02 * v(r["voltage_peak"]))
        # The sketch: with all the current on q its space vector points along the q axis, a quarter turn ahead of the rotor angle.
        now = d["instant"]
        self.assertAlmostEqual(v(now["current_vector_angle"]), v(now["rotor_angle"]) + 90.0)
        self.assertAlmostEqual(v(now["current_vector_length"]), v(r["i_q"]))
        self.assertEqual(v(now["rotor_angle"]), lab.SKETCH_ANGLE)

    def test_the_voltage_equations_follow_from_the_phases(self):
        # v = R i + d(flux linkage)/dt in each phase, differentiated numerically here, gives the two equations:
        # the speed terms with steady currents, and L di/dt on top when a current rises.
        omega, i_d, i_q = drive.pm_omega(), -6.0, 14.0
        for theta in (0.0, 0.9, 2.5):
            v_d, v_q = lab.voltages_from_the_phases(omega, i_d, i_q, theta)
            self.assertAlmostEqual(v_d, drive.PM_RS * i_d - omega * drive.PM_LQ * i_q, delta=1e-3)
            self.assertAlmostEqual(v_q, drive.PM_RS * i_q + omega * (drive.PM_LD * i_d + drive.PM_FLUX), delta=1e-3)
            self.assertAlmostEqual(math.hypot(v_d, v_q), drive.pm_voltage(i_d, i_q, omega), delta=1e-3)
            rise = 2000.0
            rising_d, _ = lab.voltages_from_the_phases(omega, i_d, i_q, theta, rise_d=rise)
            _, rising_q = lab.voltages_from_the_phases(omega, i_d, i_q, theta, rise_q=rise)
            self.assertAlmostEqual(rising_d - v_d, drive.PM_LD * rise, delta=1e-3)
            self.assertAlmostEqual(rising_q - v_q, drive.PM_LQ * rise, delta=1e-3)
        # At standstill no speed term is left.
        still_d, still_q = lab.voltages_from_the_phases(0.0, i_d, i_q, 1.1)
        self.assertAlmostEqual(still_d, drive.PM_RS * i_d, delta=1e-6)
        self.assertAlmostEqual(still_q, drive.PM_RS * i_q, delta=1e-6)

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        r, t = d["rated"], d["torque"]
        # Power: 1.5 (v_d i_d + v_q i_q) = copper loss + torque times mechanical speed, at the rated point and elsewhere.
        for row in [r, lab.point(1800.0, -8.0, 12.0), lab.point(900.0, 5.0, -15.0)] + d["against_speed"]:
            electrical = 1.5 * (v(row["v_d"]) * v(row["i_d"]) + v(row["v_q"]) * v(row["i_q"]))
            self.assertAlmostEqual(v(row["electrical_power"]), electrical, delta=1e-6)
            self.assertAlmostEqual(electrical, v(row["copper_loss"]) + v(row["torque"]) * v(row["omega_mechanical"]), delta=1e-6)
            self.assertAlmostEqual(v(row["copper_loss"]), 1.5 * drive.PM_RS * (v(row["i_d"]) ** 2 + v(row["i_q"]) ** 2))
            self.assertAlmostEqual(v(row["omega_electrical"]), drive.PM_POLE_PAIRS * v(row["omega_mechanical"]))
            self.assertAlmostEqual(v(row["torque"]), drive.pm_torque(v(row["i_d"]), v(row["i_q"])))
            self.assertAlmostEqual(v(row["torque"]), v(row["magnet_torque"]) + v(row["reluctance_torque"]))
        # The worked example adds up in whole watts, and its share is the voltage over the limit.
        self.assertEqual(round(v(r["electrical_power"])), round(v(r["copper_loss"])) + round(v(r["shaft_power"])))
        self.assertAlmostEqual(v(r["share_of_limit"]), v(r["voltage_peak"]) / drive.phase_voltage_limit())
        self.assertAlmostEqual(v(r["voltage_peak"]), math.hypot(v(r["v_d"]), v(r["v_q"])))
        # Torque: with no d-axis current only the magnets act; a d-axis current against them adds a reluctance torque.
        here, there = t["at_the_rated_point"], t["with_a_negative_d_current"]
        self.assertEqual((v(here["reluctance_torque"]), v(here["torque"])), (0.0, drive.PM_TORQUE))
        self.assertEqual((v(there["i_q"]), v(there["magnet_torque"])), (v(here["i_q"]), v(here["magnet_torque"])))
        self.assertAlmostEqual(v(there["i_d"]), lab.COMPARE_ID_SHARE * drive.pm_rated_current())
        self.assertAlmostEqual(v(there["reluctance_torque"]), 1.5 * drive.PM_POLE_PAIRS * (drive.PM_LD - drive.PM_LQ) * v(there["i_d"]) * v(there["i_q"]))
        self.assertGreater(v(there["reluctance_torque"]), 0.0)
        self.assertAlmostEqual(v(there["torque"]), drive.pm_torque(v(there["i_d"]), v(there["i_q"])))
        self.assertLess(v(there["current_peak"]), drive.pm_current_limit())     # the point is one the drive allows
        # Figure 5: the torque of the magnets is level, the reluctance torque a straight line through zero, the sum falls.
        curve = t["against_d_current"]
        self.assertEqual(len({v(row["magnet_torque"]) for row in curve}), 1)
        self.assertEqual(v(curve[len(curve) // 2]["reluctance_torque"]), 0.0)
        self.assertAlmostEqual(v(curve[0]["reluctance_torque"]), -v(curve[-1]["reluctance_torque"]))
        totals = [v(row["torque"]) for row in curve]
        self.assertEqual(totals, sorted(totals, reverse=True))
        self.assertTrue(all(-10.0 < v(row[key]) < 40.0 for row in curve for key in ("magnet_torque", "reluctance_torque", "torque")))
        # Figure 4: the speed terms grow with the speed, the resistive drop stays, the voltage stays inside the circle.
        rows = d["against_speed"]
        self.assertEqual(len({v(row["q_resistive"]) for row in rows}), 1)
        for a, b in zip(rows, rows[1:]):
            self.assertGreater(v(b["q_back_emf"]), v(a["q_back_emf"]))
            self.assertLess(v(b["d_coupling"]), v(a["d_coupling"]))
            self.assertGreater(v(b["voltage_peak"]), v(a["voltage_peak"]))
        self.assertTrue(all(row["inside_the_limit"] for row in rows))
        self.assertEqual((v(rows[0]["v_d"]), v(rows[0]["q_back_emf"])), (0.0, 0.0))
        self.assertEqual(v(rows[0]["v_q"]), v(rows[0]["q_resistive"]))
        # What "Try it" asks to predict: at half the speed and the same torque the speed terms halve, the resistive drop stays.
        half = lab.analyse(speed=0.5 * drive.PM_SPEED)["operation"]
        self.assertAlmostEqual(v(half["d_coupling"]), 0.5 * v(r["d_coupling"]))
        self.assertAlmostEqual(v(half["q_back_emf"]), 0.5 * v(r["q_back_emf"]))
        self.assertEqual(v(half["q_resistive"]), v(r["q_resistive"]))
        # The third command of "Try it" is the second point of the torque section, at the rated speed.
        other = lab.analyse(i_d=-10.0)["operation"]
        self.assertAlmostEqual(v(other["i_d"]), v(there["i_d"]))
        self.assertAlmostEqual(v(other["torque"]), drive.PM_TORQUE)

    def test_the_induction_machine_in_the_frame_on_its_rotor_flux(self):
        im = lab.analyse()["induction_machine"]
        rated = drive.im_rated()
        # The torque from the dq currents is the air-gap torque of the equivalent circuit, to the last digit printed and beyond.
        self.assertAlmostEqual(v(im["torque_from_dq"]), rated["torque"], delta=1e-9 * rated["torque"])
        self.assertEqual(f(v(im["torque_from_dq"]), 1), f(rated["torque"], 1))
        # The lesson on the equivalent circuit computes the same point: the two labs agree.
        other = circuit_lab.analyse()["rated"]
        self.assertAlmostEqual(v(im["torque_from_dq"]), v(other["torque"]), delta=1e-9 * rated["torque"])
        self.assertAlmostEqual(v(im["slip_frequency"]), v(other["rotor_frequency"]))
        self.assertAlmostEqual(v(im["slip"]), v(other["slip"]))
        self.assertAlmostEqual(v(im["winding_current_peak"]), math.sqrt(2.0) * v(other["winding_current"]))
        self.assertAlmostEqual(v(im["rotor_current_peak"]), math.sqrt(2.0) * v(other["rotor_current"]))
        # The circuit solved here again, with its phasors: the two currents, the flux and the torque expression.
        slip, w = rated["slip"], 2.0 * math.pi * drive.IM_FREQUENCY
        l_r = drive.IM_LM + drive.IM_LLR
        peak = math.sqrt(2.0) * drive.IM_VOLTAGE / math.sqrt(3.0)
        rotor, magnetising = complex(drive.IM_RR / slip, w * drive.IM_LLR), complex(0.0, w * drive.IM_LM)
        gap = 1.0 / (1.0 / rotor + 1.0 / magnetising)
        i_s = peak / (complex(drive.IM_RS, w * drive.IM_LLS) + gap)
        i_r = i_s * gap / rotor
        flux = drive.IM_LM * i_s - l_r * i_r
        turned = i_s * cmath.exp(-1j * cmath.phase(flux))
        self.assertAlmostEqual(v(im["i_d"]), turned.real)
        self.assertAlmostEqual(v(im["i_q"]), turned.imag)
        self.assertAlmostEqual(v(im["rotor_flux_linkage"]), abs(flux))
        self.assertAlmostEqual(abs(flux), drive.IM_LM * turned.real)                     # psi_r = L_m i_d in steady state
        self.assertAlmostEqual(1.5 * drive.IM_POLE_PAIRS * drive.IM_LM / l_r * abs(flux) * turned.imag, rated["torque"])
        self.assertAlmostEqual(math.hypot(v(im["i_d"]), v(im["i_q"])), v(im["winding_current_peak"]))
        # The rotor time constant is the design's; the flux is a first-order lag; the frame turns at the stator frequency.
        self.assertAlmostEqual(v(im["rotor_time_constant"]), v(drive.design()["induction_machine"]["rotor_time_constant"]))
        self.assertEqual(f(v(im["rotor_time_constant"]) * 1e3, 0), "224")
        for step in im["flux_after_a_step"]:
            self.assertAlmostEqual(v(step["time"]), v(step["time_constants"]) * v(im["rotor_time_constant"]))
            self.assertAlmostEqual(v(step["share"]), 1.0 - math.exp(-v(step["time_constants"])))
        self.assertEqual([v(step["time_constants"]) for step in im["flux_after_a_step"]], [1.0, 2.0, 3.0])
        self.assertAlmostEqual(v(im["rotor_electrical_frequency"]) + v(im["slip_frequency"]), v(im["stator_frequency"]))
        self.assertAlmostEqual(2.0 * math.pi * v(im["slip_frequency"]), v(im["i_q"]) / (v(im["rotor_time_constant"]) * v(im["i_d"])))
        self.assertEqual(f(v(im["rotor_electrical_frequency"]) + v(im["slip_frequency"]), 0), f(v(im["stator_frequency"]), 0))

    def test_the_lab_runs_and_refuses(self):
        result = lesson_checks.lab_runs_and_refuses(self, SCRIPT, ["--speed", "0"])
        self.assertEqual(result["inputs"]["speed"]["value"], drive.PM_SPEED)
        for bad in (["--speed", "-100"], ["--id", "-30"], ["--torque", "40"], ["--torque", "nan"], ["--id", "20", "--torque", "30"]):
            self.assertEqual(lesson_checks.run_cli(SCRIPT, *bad).returncode, 2, bad)
        for good in (["--speed", "1500"], ["--id", "-10"], ["--torque", "-30"]):
            self.assertEqual(lesson_checks.run_cli(SCRIPT, *good).returncode, 0, good)
        # A negative torque at a positive speed is a generator: the power flows back.
        self.assertLess(v(lab.analyse(torque=-drive.PM_TORQUE)["operation"]["electrical_power"]), 0.0)
        source = (lesson_checks.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIn("\nimport drive_design\n", source)
        for name in ("PM_POLE_PAIRS", "PM_FLUX", "PM_LD", "PM_LQ", "PM_RS", "PM_TORQUE", "PM_SPEED", "IM_RR", "IM_LM", "IM_LLR", "IM_RS", "IM_LLS"):
            self.assertNotRegex(source, rf"(?m)^{name}\s*=", "the lab restates a parameter of the design")
        for number in ("0.224", "461.9", "0.25", "3000.0", "30.0"):
            self.assertNotIn(number, source.partition('"""\nfrom __future__')[2], "the lab holds a number of the design")

    def test_self_check_answers(self):
        omega = 3 * 2000.0 * 2.0 * math.pi / 60.0
        v_d, v_q = -500.0 * 0.005 * 30.0, 0.2 * 30.0 + 500.0 * 0.1
        magnet, reluctance = 1.5 * 2 * 0.1 * 30.0, 1.5 * 2 * (0.002 - 0.005) * -20.0 * 30.0
        tau = (0.080 + 0.004) / 0.3
        self.assertAlmostEqual(1.0 - math.exp(-3.0), 0.95, delta=0.001)
        answers = [f(omega, 1, "rad/s"), f(omega / (2.0 * math.pi), 0, "Hz"), f(v_d, 0, "V"), f(0.2 * 30.0, 0, "V"), f(500.0 * 0.1, 0, "V"), f(v_q, 0, "V"),
                   f(math.hypot(v_d, v_q), 1, "V"), f(magnet, 1, "N m"), f(reluctance, 1, "N m"), f(magnet + reluctance, 1, "N m"),
                   f(1e3 * (0.080 + 0.004), 0, "mH"), f(tau, 2, "s"), f(3.0 * tau, 2, "s")]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("representative and assumed", "describe no product", "No AIPE tool is needed for this lesson.",
                                          "amplitude-invariant", "peak values", "Motor convention", "electrical angle of the rotor",
                                          "cross-coupling", "back-EMF", "reluctance torque", "rotor time constant", "air-gap torque",
                                          "dq-frame-and-current-loop.md", "windings-mmf-and-the-rotating-field.md",
                                          "induction-machine-slip-and-equivalent-circuit.md", "force-torque-and-back-emf.md")),
                                  ("zh-CN", ("假设值", "不对应任何产品", "等幅值", "峰值", "电动机惯例", "电角度", "交叉耦合", "反电动势", "磁阻转矩",
                                             "转子时间常数", "磁链", "气隙转矩", "dq-frame-and-current-loop.zh-CN.md"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
        # What later lessons of the course teach is not taught, and no lesson is announced.
        for word in ("maximum torque per ampere", "MTPA", "field weakening", "field-weakening", "PI controller"):
            self.assertNotIn(word, self.text())
        for word in ("弱磁", "最大转矩电流比"):
            self.assertNotIn(word, self.text(language="zh-CN"))
        self.assertTrue(any("assumed" in line for line in lab.analyse()["assumptions"]))

    def test_every_frame_of_the_speed_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows = d["against_speed"]
        data = self.manifest("md13-plane")
        self.assertEqual(len(rows), 7)
        self.assertEqual([v(row["speed"]) for row in rows], [0.0, 500.0, 1000.0, 1500.0, 2000.0, 2500.0, 3000.0])
        self.assertEqual([v(row["speed"]) for row in rows], list(lab.speeds()))
        self.assertEqual([step["number"] for step in data["steps"]], [v(row["speed"]) for row in rows])
        # The default step is the rated point of the course drive, the case the lesson teaches.
        self.assertEqual(data["steps"][data["default"]]["number"], drive.PM_SPEED)
        self.assertEqual(rows[data["default"]], d["rated"])
        # The corner of the plane that is drawn holds every step and the quarter circle.
        d0, d1, q0, q1 = md13_machine_dq.PLANE
        self.assertTrue(all(d0 < v(row["v_d"]) <= 0.0 < d1 and q0 < 0.0 < v(row["v_q"]) < q1 for row in rows))
        self.assertTrue(d0 < -drive.phase_voltage_limit() and drive.phase_voltage_limit() < q1)
        values, wanted = [], []
        for row in rows:
            values.append(f(v(row["speed"]), 0, "rpm"))
            readouts = [f(v(row["v_d"]) + 0.0, 0, "V"), f(v(row["v_q"]), 0, "V"), f(v(row["voltage_peak"]), 1, "V")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts},
                           "drawn": readouts + [values[-1], f(v(row["frequency"]), 1, "Hz"), f(100 * v(row["share_of_limit"]), 1, "%"),
                                                f(v(row["voltage_limit"]), 1, "V"), f(v(row["q_resistive"]), 0, "V")]})
        self.assertEqual((values[data["default"]], wanted[data["default"]]["readouts"]["en"]),
                         ("3000 rpm", [lesson_checks.MINUS + "251 V", "324 V", "410.2 V"]))
        self.frames_show("md13-plane", values, wanted)
        # No two frames show the same voltage.
        self.assertEqual(len({tuple(row["readouts"]["en"]) for row in wanted}), len(rows))


if __name__ == "__main__":
    unittest.main()
