"""The lesson "Field-oriented control of the induction machine": its numbers are the lab's and those of the course
drive, the rotor-flux-oriented steady state agrees with the equivalent circuit of the earlier lessons, the statements
it makes hold, its answers are recomputed, and every frame of the interactive figure shows what the lab computes.
The common checks are inherited."""
import math
import unittest

import lesson_checks
from lesson_checks import LessonChecks, f, v

import drive_design as drive  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import md_foc_induction as lab  # noqa: E402
import md_induction_circuit as circuit_lab  # noqa: E402  (the lesson on slip and the equivalent circuit)
import md16_foc_induction  # noqa: E402

OMEGA = "\u03a9"
DEGREE = "\u00b0"
SCRIPT = "labs/machines-and-drives/md_foc_induction.py"


def pct(share: float, digits: int = 1) -> str:
    return f(100.0 * share, digits, "%")


class FieldOrientedControlOfInductionMachines(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "field-oriented-control-of-induction-machines", "curriculum/machines-and-drives/drives-and-control", "md.foc"
    FIGURES = md16_foc_induction
    GIVEN: list[str] = []
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 20
    INTERACTIVE = ("md16-detuning",)

    def quoted(self) -> list[str]:
        d = lab.analyse()
        m, rotor, r, dyn = d["machine"], d["rotor"], d["rated"], d["dynamics"]
        rows = {round(100 * v(row["ratio"])): row for row in d["against_ratio"]}
        return [
            f(v(m["power"]) / 1e3, 1, "kW"), f(v(m["voltage"]), 0, "V"), f(v(m["frequency"]), 0, "Hz"),
            f(1e3 * v(rotor["rotor_inductance"]), 0, "mH"), f(1e3 * v(rotor["magnetising_inductance"]), 0, "mH"),
            f(v(rotor["rotor_resistance"]), 2, OMEGA), f(v(rotor["time_constant"]), 3, "s"),
            f(v(r["winding_current_rms"]), 2, "A"), f(v(r["winding_current_peak"]), 2, "A"),
            f(v(r["flux_current"]), 2, "A"), f(v(r["torque_current"]), 2, "A"), f(v(r["flux"]), 3, "Wb"), f(v(r["torque"]), 1, "N m"),
            f(v(r["torque_per_ampere"]), 2, "N m/A"), f(v(r["slip_angular_frequency"]), 2, "rad/s"), f(v(r["slip_frequency"]), 2, "Hz"),
            f(100 * v(r["slip"]), 2, "%"), f(v(r["slip_period"]), 2, "s"), f(v(r["rotor_electrical_frequency"]), 2, "Hz"),
            f(v(dyn["flux_rise_time"]), 2, "s"), pct(v(dyn["share"]), 0), f(1e3 * v(dyn["torque_rise_time"]), 2, "ms"),
            pct(v(rows[100]["ratio"]), 0), pct(v(rows[150]["ratio"]), 0), pct(v(rows[50]["ratio"]), 0),
            pct(v(rows[150]["flux_ratio"])), pct(v(rows[150]["torque_ratio"])), pct(v(rows[50]["flux_ratio"])), pct(v(rows[50]["torque_ratio"])),
        ]

    def test_the_numbers_are_those_of_the_course_drive_and_of_its_plan(self):
        d = lab.analyse()
        rotor, r = d["rotor"], d["rated"]
        # What the plan quotes: a rotor time constant of 0.224 s; the design's rated point: slip 2.84 %, 1457 rpm, 14.29 A, 49.6 N m.
        self.assertEqual((f(v(rotor["time_constant"]), 3), f(100 * v(r["slip"]), 2), f(v(r["speed"]), 0), f(v(r["terminal_current_rms"]), 2), f(v(r["torque"]), 1)),
                         ("0.224", "2.84", "1457", "14.29", "49.6"))
        # ... the flux current, the torque current and the slip frequency that belongs to them, as the lesson prints them.
        self.assertEqual((f(v(r["flux_current"]), 2), f(v(r["torque_current"]), 2), f(v(r["winding_current_peak"]), 2), f(v(r["winding_current_rms"]), 2),
                          f(v(r["flux"]), 3), f(v(r["slip_frequency"]), 2), f(v(r["slip_angular_frequency"]), 2)),
                         ("8.91", "17.82", "19.93", "14.09", "0.963", "1.42", "8.93"))
        # They are the course drive's.
        design, rated = drive.design()["induction_machine"], drive.im_rated()
        self.assertAlmostEqual(v(rotor["time_constant"]), v(design["rotor_time_constant"]))
        self.assertTrue(any("rotor time constant 224 ms" in row for row in drive.table()))
        self.assertEqual((v(rotor["magnetising_inductance"]), v(rotor["rotor_leakage_inductance"]), v(rotor["rotor_resistance"])),
                         (drive.IM_LM, drive.IM_LLR, drive.IM_RR))
        self.assertEqual(v(r["slip"]), rated["slip"])
        self.assertEqual(v(r["terminal_current_rms"]), rated["stator_current"])
        self.assertAlmostEqual(v(r["design_torque"]), v(design["air_gap_torque"]))
        self.assertAlmostEqual(v(r["speed"]), v(design["speed"]))
        # The three checks the lesson rests on close far below the digits printed.
        self.assertAlmostEqual(math.hypot(v(r["flux_current"]), v(r["torque_current"])), v(r["winding_current_peak"]), places=9)
        self.assertAlmostEqual(v(r["torque"]), rated["torque"], places=9)
        self.assertAlmostEqual(v(r["slip_frequency"]), rated["slip"] * drive.IM_FREQUENCY, places=9)
        for key in ("current", "torque", "slip_frequency"):
            self.assertLess(abs(v(r["checks"][key])), 1e-9, key)

    def test_the_lesson_on_the_equivalent_circuit_computes_the_same_currents(self):
        d = lab.analyse()
        r, there = d["rated"], circuit_lab.analyse()["rated"]
        self.assertAlmostEqual(v(r["winding_current_rms"]), v(there["winding_current"]), places=9)
        self.assertAlmostEqual(v(r["rotor_current_rms"]), v(there["rotor_current"]), places=9)
        self.assertAlmostEqual(v(r["torque"]), v(there["torque"]), places=9)
        self.assertAlmostEqual(v(r["slip_frequency"]), v(there["rotor_frequency"]), places=9)
        self.assertEqual((f(v(r["slip_frequency"]), 2, "Hz"), f(100 * v(r["slip"]), 2, "%")), (f(v(there["rotor_frequency"]), 2, "Hz"), f(100 * v(there["slip"]), 2, "%")))
        # With a wrong time constant the current divides as that circuit divides it at the slip frequency commanded:
        # the share of the winding current in the rotor branch depends on the slip frequency alone.
        l_r = drive.IM_LM + drive.IM_LLR
        for row in d["against_ratio"]:
            at = circuit_lab.point(v(row["slip_frequency"]) / drive.IM_FREQUENCY)
            share = drive.IM_LM / l_r * v(row["torque_current"]) / v(r["winding_current_peak"])
            self.assertAlmostEqual(share, v(at["rotor_current"]) / v(at["winding_current"]), places=9, msg=str(v(row["ratio"])))

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        rotor, r, dyn, rows = d["rotor"], d["rated"], d["dynamics"], d["against_ratio"]
        p, l_m, l_r, tau = drive.IM_POLE_PAIRS, drive.IM_LM, drive.IM_LM + drive.IM_LLR, v(rotor["time_constant"])
        i_d, i_q = v(r["flux_current"]), v(r["torque_current"])
        # The equations of the lesson, with the lab's numbers.
        self.assertAlmostEqual(v(rotor["rotor_inductance"]), l_r)
        self.assertAlmostEqual(tau, l_r / drive.IM_RR)
        self.assertAlmostEqual(v(r["flux"]), l_m * i_d)
        self.assertAlmostEqual(v(r["torque"]), 1.5 * p * l_m / l_r * v(r["flux"]) * i_q)
        self.assertAlmostEqual(v(r["slip_angular_frequency"]), i_q / (tau * i_d))
        self.assertAlmostEqual(v(r["torque_per_ampere"]), v(r["torque"]) / i_q)
        self.assertAlmostEqual(v(r["winding_current_peak"]), math.sqrt(2.0) * v(r["winding_current_rms"]))
        # "The current of the core-loss resistance is no part of it": the terminal current is the larger.
        self.assertGreater(v(r["terminal_current_rms"]), v(r["winding_current_rms"]))
        # The flux turns at the stator frequency, the rotor a little slower; the difference is the slip frequency.
        self.assertAlmostEqual(v(r["stator_frequency"]) - v(r["rotor_electrical_frequency"]), v(r["slip_frequency"]))
        self.assertAlmostEqual(v(r["rotor_electrical_frequency"]), drive.IM_POLE_PAIRS * drive.im_rated()["speed"] / (2.0 * math.pi))
        self.assertAlmostEqual(v(r["slip_period"]), 1.0 / v(r["slip_frequency"]))
        # The flux slowly, the torque at once.
        self.assertEqual(v(dyn["share"]), 0.95)
        self.assertAlmostEqual(v(dyn["flux_rise_time"]), tau * math.log(20.0))
        self.assertAlmostEqual(v(dyn["current_loop_crossover"]), drive.CURRENT_LOOP_CROSSOVER)
        self.assertAlmostEqual(v(dyn["torque_rise_time"]), math.log(20.0) / (2.0 * math.pi * drive.CURRENT_LOOP_CROSSOVER))
        self.assertGreater(v(dyn["flux_rise_time"]), 500.0 * v(dyn["torque_rise_time"]))
        self.assertGreater(v(dyn["time_constants_to_rise"]), 2.9)      # "several rotor time constants"
        self.assertAlmostEqual(v(dyn["torque_at_step"]), 0.95 * v(r["torque"]))
        self.assertEqual((f(v(dyn["torque_at_step"]), 1), f(v(dyn["current_loop_crossover"]), 1)), ("47.2", "502.5"))
        trace = d["build_up"]
        self.assertEqual(v(trace[0]["flux_share"]), 0.0)
        self.assertTrue(all(v(a["flux_share"]) < v(b["flux_share"]) < 1.0 for a, b in zip(trace, trace[1:])))
        self.assertTrue(all(v(row["torque"]) == 0.0 for row in trace if v(row["time"]) <= v(dyn["flux_rise_time"])))
        self.assertAlmostEqual(v(trace[-1]["torque"]), v(trace[-1]["torque_together"]), places=6)
        self.assertLess(v(trace[-1]["torque"]), v(r["torque"]))
        self.assertGreater(v(trace[-1]["torque"]), v(dyn["torque_at_step"]))
        # A wrong rotor time constant: the steady state in closed form, from the current the inverter impresses.
        peak = v(r["winding_current_peak"])
        for row in rows:
            x = v(row["ratio"])
            slip = i_q / (x * tau * i_d)
            true_d = peak / math.sqrt(1.0 + (slip * tau) ** 2)
            true_q = slip * tau * true_d
            self.assertAlmostEqual(v(row["believed_time_constant"]), x * tau)
            self.assertAlmostEqual(v(row["slip_frequency"]), slip / (2.0 * math.pi))
            self.assertAlmostEqual(v(row["flux_current"]), true_d)
            self.assertAlmostEqual(v(row["torque_current"]), true_q)
            self.assertAlmostEqual(math.hypot(v(row["flux_current"]), v(row["torque_current"])), peak)
            self.assertAlmostEqual(v(row["flux"]), l_m * true_d)
            self.assertAlmostEqual(v(row["torque"]), 1.5 * p * l_m ** 2 / l_r * true_d * true_q)
            self.assertAlmostEqual(v(row["flux_ratio"]), true_d / i_d)
            self.assertAlmostEqual(v(row["torque_ratio"]), true_d * true_q / (i_d * i_q))
            self.assertAlmostEqual(v(row["orientation_error"]), math.degrees(math.atan2(true_q, true_d) - math.atan2(i_q, i_d)))
            # "Commands too little slip; more of the current magnetises": above the true value flux and torque exceed
            # their references in the model, below it they fall short; the current turns towards or away from the flux.
            if x > 1.0:
                self.assertTrue(v(row["slip_frequency"]) < v(r["slip_frequency"]) and v(row["flux_ratio"]) > 1.0 and v(row["torque_ratio"]) > 1.0 and v(row["orientation_error"]) < 0.0)
            elif x < 1.0:
                self.assertTrue(v(row["slip_frequency"]) > v(r["slip_frequency"]) and v(row["flux_ratio"]) < 1.0 and v(row["torque_ratio"]) < 1.0 and v(row["orientation_error"]) > 0.0)
            else:
                self.assertEqual((f(v(row["flux_ratio"]), 9), f(v(row["torque_ratio"]), 9), f(abs(v(row["orientation_error"])), 9)), ("1.000000000", "1.000000000", "0.000000000"))
        # The model says so itself: the figures above 100 % are a limit of a model without saturation.
        self.assertTrue(any("saturation" in line for line in d["limitations"]))
        self.assertTrue(any("saturation" in line for line in d["assumptions"]))
        # What "Try it" asks to predict: at 150 % the slip commanded is too small and the model gives more flux than asked.
        there = lab.analyse(time_constant_ratio=1.5)["detuned"]
        self.assertEqual(there, next(row for row in rows if v(row["ratio"]) == 1.5))
        self.assertLess(v(there["slip_frequency"]), v(r["slip_frequency"]))
        self.assertGreater(v(there["flux_ratio"]), 1.0)
        self.assertEqual(lab.analyse()["detuned"], next(row for row in rows if v(row["ratio"]) == 1.0))

    def test_the_lab_runs_and_refuses(self):
        result = lesson_checks.lab_runs_and_refuses(self, SCRIPT, ["--time-constant-ratio", "0"])
        self.assertEqual(result["inputs"]["time_constant_ratio"]["value"], 1.0)
        for bad in (["--time-constant-ratio", "-1"], ["--time-constant-ratio", "9"], ["--time-constant-ratio", "nan"]):
            self.assertEqual(lesson_checks.run_cli(SCRIPT, *bad).returncode, 2, bad)
        self.assertEqual(lesson_checks.run_cli(SCRIPT, "--time-constant-ratio", "1.5").returncode, 0)
        source = (lesson_checks.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIn("\nimport drive_design\n", source)
        for name in ("IM_POWER", "IM_VOLTAGE", "IM_FREQUENCY", "IM_POLE_PAIRS", "IM_RS", "IM_RR", "IM_LLS", "IM_LLR", "IM_LM",
                     "IM_CORE_RESISTANCE", "CURRENT_LOOP_CROSSOVER"):
            self.assertNotRegex(source, rf"(?m)^{name}\s*=", "the lab restates a parameter of the design")
        for typed in ("0.224", "0.0284", "502.5", "108e-3"):
            self.assertNotIn(typed, source)

    def test_self_check_answers(self):
        l_m, l_lr, r_r, i_d, i_q = 80e-3, 5e-3, 0.34, 6.0, 12.0
        tau = (l_m + l_lr) / r_r
        slip = i_q / (tau * i_d)
        warm = tau / 1.25
        peak = math.hypot(i_d, i_q)
        true_d = peak / math.sqrt(1.0 + (slip * warm) ** 2)
        true_q = slip * warm * true_d
        answers = [f(1e3 * (l_m + l_lr), 0, "mH"), f(tau, 2, "s"), f(slip, 1, "rad/s"), f(slip / (2.0 * math.pi), 2, "Hz"),
                   f(math.log(20.0), 1), f(tau * math.log(20.0), 2, "s"),
                   f(warm, 2, "s"), pct(tau / warm, 0), f(i_q / (warm * i_d), 1, "rad/s"), f(peak, 2, "A"), f(true_d, 2, "A"), f(true_q, 2, "A"),
                   pct(true_d / i_d), pct(true_d * true_q / (i_d * i_q))]
        self.assertEqual(answers, ["85 mH", "0.25 s", "8.0 rad/s", "1.27 Hz", "3.0", "0.75 s", "0.20 s", "125 %", "10.0 rad/s", "13.42 A", "7.11 A", "11.38 A",
                                   "118.5 %", "112.4 %"])
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("representative and assumed", "describe no product", "No AIPE tool is needed for this lesson.",
                                          "peak values", "air-gap torque", "no saturation", "indirect orientation", "Direct orientation",
                                          "Volts-per-hertz control", "open loop", "transient inductance", "core-loss resistance",
                                          "induction-machine-slip-and-equivalent-circuit.md", "dq-frame-and-current-loop.md",
                                          "Previous: [More torque per ampere, more speed per volt: MTPA and field weakening](mtpa-and-field-weakening.md).")),
                                  ("zh-CN", ("假设值", "不对应任何产品", "转子磁链", "转子时间常数", "励磁电流", "转矩电流", "转差频率", "峰值", "气隙转矩",
                                             "不计饱和", "间接定向", "直接定向", "恒压频比控制", "开环", "磁场定向",
                                             "上一课：[最大转矩电流比与弱磁控制](mtpa-and-field-weakening.zh-CN.md)。"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
        # The last lesson of the course: a previous lesson and no next one; no controller gain is computed.
        for language, word in (("en", "Next:"), ("zh-CN", "下一课")):
            self.assertNotIn(word, self.text(language=language))
        self.assertNotIn("K_p", self.text())
        self.assertTrue(any("assumed" in line for line in lab.analyse()["assumptions"]))

    def test_every_frame_of_the_time_constant_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows, r = d["against_ratio"], d["rated"]
        data = self.manifest("md16-detuning")
        self.assertEqual(len(rows), 7)
        self.assertEqual([v(row["ratio"]) for row in rows], list(lab.RATIOS))
        self.assertEqual((lab.RATIOS[0], lab.RATIOS[-1]), (0.5, 2.0))       # from half to twice the true value
        self.assertEqual(sorted(lab.RATIOS), list(lab.RATIOS))
        self.assertEqual([step["number"] for step in data["steps"]], [round(100.0 * v(row["ratio"]), 2) for row in rows])
        # The default step is the controller that knows the machine: the rated point, the case the lesson teaches.
        self.assertEqual(data["steps"][data["default"]]["number"], 100.0)
        self.assertAlmostEqual(v(rows[data["default"]]["torque"]), v(r["torque"]), places=9)
        # The scales hold every step: no arrow leaves the plane, no bar is clipped.
        top = md16_foc_induction.axis_top()
        self.assertTrue(all(max(v(row["flux_current"]), v(row["torque_current"])) < top for row in rows))
        self.assertTrue(all(max(v(row["flux_ratio"]), v(row["torque_ratio"])) < md16_foc_induction.BAR_TOP for row in rows))
        # The frames differ visibly: from one step to the next the true current turns by more than three degrees.
        errors = [v(row["orientation_error"]) for row in rows]
        self.assertTrue(all(a - b > 3.0 for a, b in zip(errors, errors[1:])))
        values, wanted = [], []
        for row in rows:
            values.append(pct(v(row["ratio"]), 0))
            readouts = [pct(v(row["torque_ratio"])), pct(v(row["flux_ratio"])), f(v(row["slip_frequency"]), 2, "Hz")]
            drawn = readouts + [values[-1], f(v(row["flux_current"]), 2, "A"), f(v(row["torque_current"]), 2, "A"), pct(md16_foc_induction.BAR_TOP, 0)]
            if abs(v(row["orientation_error"])) >= 0.05:
                drawn.append(f(abs(v(row["orientation_error"])), 1) + DEGREE)
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": drawn})
        self.assertEqual(values, ["50 %", "67 %", "80 %", "100 %", "125 %", "150 %", "200 %"])
        self.frames_show("md16-detuning", values, wanted)


if __name__ == "__main__":
    unittest.main()
