"""The lesson "Cascaded loops, limits and anti-windup": its numbers are the lab's, its statements about them hold,
its editions are in step, its figures are current, and every frame of its interactive figures shows what the lab
computes."""
import math
import unittest

import lesson_checks as course

import control_cascaded as lab  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import control_core as core  # noqa: E402
import control_current_mode  # noqa: E402
import k4_cascaded as figures  # noqa: E402
import switching_cell  # noqa: E402

f = course.f
v = course.v
MINUS = "\u2212"
DEGREE = "\u00b0"


def case(result: dict, scheme: str) -> dict:
    return next(row for row in result["windup"]["cases"] if row["scheme"] == scheme)


class CascadedLoops(course.LessonChecks, unittest.TestCase):
    SLUG = "cascaded-loops-limits-and-anti-windup"
    FOLDER = "curriculum/power-electronics/modelling-and-control"
    MODULE = "pe.control"
    FIGURES = figures
    # The running design, the assumed limit, tracking times and crossovers of the lesson.
    GIVEN = ["24", "12", "10", "4.8", "2.5", "0.1"]
    INTERACTIVE = ("k4-separation", "k4-windup")

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def row(self, crossover: float) -> dict:
        return next(row for row in self.r["separation"] if v(row["outer_crossover"]) == crossover)

    def sweep(self, tracking_time: float) -> dict:
        return next(row for row in self.r["windup"]["back_calculation_against_tracking_time"] if v(row["tracking_time"]) == tracking_time)

    def quoted(self) -> list[str]:
        r = self.r
        inner, outer, step, over = r["inner"], r["outer"], r["load_step"], r["overload"]
        fast = self.row(10e3)
        return [
            f(v(inner["gain_from_inductor_alone"]), 3) + "/A",
            f(v(inner["gain"]), 3) + "/A",
            f(v(inner["phase_margin"]), 1) + DEGREE,
            f(v(inner["bandwidth"]) / 1e3, 1, "kHz"),
            f(v(r["outer_plant"]["pole"]), 0, "Hz"),
            f(v(outer["zero"]), 0, "Hz"),
            f(v(outer["gain"]), 2, "A/V"),
            f(v(inner["lag_at_outer_crossover"]), 1) + DEGREE,
            f(v(outer["phase_margin"]), 1) + DEGREE,
            f(v(fast["inner_lag"]), 1) + DEGREE,
            f(v(fast["phase_margin"]), 1) + DEGREE,
            f(v(fast["overshoot"]), 1, "%"),
            f(v(self.row(5e3)["phase_margin"]), 1) + DEGREE,
            f(v(fast["overshoot_switched"]), 1, "%"),
            f(v(step["cascade"]["largest_deviation"]) * 1e3, 1, "mV"),
            f(abs(v(fast["dip"])) * 1e3, 0, "mV"),
            f(v(step["single_loop"]["largest_deviation"]) * 1e3, 1, "mV"),
            f(v(over["single_loop"]["held_current"]), 1, "A"),
            f(v(over["cascade"]["peak_current"]), 1, "A"),
            f(v(over["cascade"]["held_current"]), 1, "A"),
            f(v(over["cascade"]["sagged_voltage"]), 1, "V"),
            f(v(over["cascade"]["instantaneous_peak"]), 1, "A"),
            f(v(case(r, "none")["integrator_peak"]), 1, "A"),
            f(v(case(r, "none")["overshoot"]), 2, "V"),
            f(v(case(r, "none")["recovery_time"]) * 1e3, 2, "ms"),
            f(v(case(r, "clamping")["overshoot"]), 2, "V"),
            f(v(case(r, "clamping")["recovery_time"]) * 1e3, 2, "ms"),
            f(v(outer["integral_time"]) * 1e3, 2, "ms"),
            f(v(case(r, "back-calculation")["overshoot"]), 2, "V"),
            f(v(case(r, "back-calculation")["recovery_time"]) * 1e3, 2, "ms"),
            f(v(self.sweep(4e-3)["overshoot"]), 2, "V"),
        ]

    PRINTED = ["0.393/A", "0.379/A", "79.0" + DEGREE, "11.6 kHz", "328 Hz", "400 Hz", "1.20 A/V", "4.3" + DEGREE, "87.3" + DEGREE, "50.5" + DEGREE,
               "47.5" + DEGREE, "24.7 %", "64.8" + DEGREE, "29.2 %", MINUS + "261.2 mV", "65 mV", MINUS + "60.5 mV", "6.0 A", "4.3 A", "4.0 A", "8.0 V",
               "4.5 A", "25.3 A", "6.31 V", "2.91 ms", "0.15 V", "0.73 ms", "0.40 ms", "0.00 V", "0.88 ms", "5.41 V"]

    def test_the_quoted_values_are_the_ones_printed_in_the_lesson(self):
        self.assertEqual(self.quoted(), self.PRINTED)
        for language in ("en", "zh-CN"):
            text = self.text(language=language)
            for string in self.quoted():
                self.assertIn(string.lstrip(MINUS), text, string)

    def test_time_domain_values_keep_their_printed_digits_with_a_finer_time_step(self):
        """Every simulated number of the lesson and of the frames, recomputed with twice the steps per period."""
        r, design, fine = self.r, lab.design(), 2 * lab.STEPS_PER_PERIOD
        self.assertEqual(f(v(lab.load_step(design, steps_per_period=fine)["largest_deviation"]) * 1e3, 1, "mV"), MINUS + "261.2 mV")
        for scheme, tracking in [(name, lab.TRACKING_TIME) for name in lab.SCHEMES] + [("back-calculation", 4e-3)]:
            coarse = self.sweep(tracking) if tracking != lab.TRACKING_TIME else case(r, scheme)
            again = lab.overload_case(design, scheme, tracking, 4.0, 2.0, 200, steps_per_period=fine)
            for key, digits, scale in (("overshoot", 2, 1.0), ("recovery_time", 2, 1e3), ("integrator_peak", 1, 1.0)):
                self.assertEqual(f(v(again[key]) * scale, digits), f(v(coarse[key]) * scale, digits), f"{scheme} {tracking} {key}")
            for key in ("peak_current", "held_current", "sagged_voltage", "instantaneous_peak"):
                self.assertEqual(f(v(again[key]), 1), f(v(case(r, "clamping")[key]), 1), key)
        for row in r["separation"]:
            crossover = v(row["outer_crossover"])
            other = lab.Design(design.inner, lab.design_outer(design.inner, crossover))
            self.assertEqual(f(v(lab.reference_step(other, crossover, steps_per_period=2 * lab.AVERAGED_STEPS)["overshoot"]), 1), f(v(row["overshoot"]), 1), crossover)
            periods = 20 + max(60, int(round(1.5 / crossover * 100e3)))
            self.assertEqual(f(v(lab.load_step(other, steps_per_period=fine, periods=periods)["largest_deviation"]) * 1e3, 0), f(v(row["dip"]) * 1e3, 0), crossover)
            if "overshoot_switched" in row:
                self.assertEqual(f(v(lab.reference_step(other, crossover, switched=True, steps_per_period=fine)["overshoot"]), 1), f(v(row["overshoot_switched"]), 1), crossover)

    def test_no_chinese_text_of_a_manifest_begins_or_runs_in_english(self):
        import re
        for name in self.INTERACTIVE:
            data = self.manifest(name)
            texts = [data["parameter"]["label"]["zh-CN"]]
            for step in data["steps"]:
                texts += [step["value"]["zh-CN"], step["alt"]["zh-CN"]] + [t["zh-CN"] for readout in step["readouts"] for t in (readout["label"], readout["value"])]
            for text in texts:
                self.assertIsNone(re.search(r"[A-Za-z]{4,}", text), f"{name}: English words in a Chinese text: {text}")
                self.assertIsNone(re.match(r"\s*[A-Z][a-z]", text), f"{name}: a Chinese text begins in English: {text}")
            for step in data["steps"]:
                self.assertRegex(step["alt"]["zh-CN"], r"^[\u4e00-\u9fff]")
        # The description inside every frame is that of its own step, not of the default one.
        for name in self.INTERACTIVE:
            data = self.manifest(name)
            for step in data["steps"]:
                for file in course.interactive.variants(course.ROOT / figures.OUT, step["frame"], data["languages"]).values():
                    desc = re.search(r"<desc[^>]*>(.*?)</desc>", file.read_text(encoding="utf-8"), flags=re.S).group(1)
                    language = "zh-CN" if ".zh-CN" in file.name else "en"
                    for readout in step["readouts"][:2]:
                        self.assertIn(readout["value"][language], desc, f"{file.name}: the description is not that of this step")
                    if name == "k4-windup":
                        self.assertIn(step["alt"][language], desc, file.name)

    def test_statements_about_the_numbers_hold(self):
        r = self.r
        inputs, inner, outer = r["inputs"], r["inner"], r["outer"]
        plant = core.Plant()
        design = lab.design()
        # The design the lesson states: 10 kHz and 2 kHz, limit 4 A, tracking time 0.1 ms, overload to 2 Ohm for 2 ms.
        self.assertEqual((v(inputs["inner_crossover"]), v(inputs["outer_crossover"]), v(inputs["current_limit"]), v(inputs["tracking_time"]),
                          v(inputs["overload_load"]), v(inputs["overload_time"])), (10e3, 2e3, 4.0, 1e-4, 2.0, 2e-3))
        # "Above the resonance the plant from duty cycle to inductor current is the inductor alone, V_in/(sL)."
        for frequency in (5e3, 10e3, 20e3):
            s = 2j * math.pi * frequency
            self.assertLess(abs(plant.control_to_inductor_current(s) * s * plant.inductance / plant.v_in - 1.0), 0.1)
        self.assertGreater(5e3, 3.0 * plant.resonance)
        # "The proportional gain sets the crossover": the rule gives the exact gain within a few per cent.
        self.assertLess(abs(v(inner["gain_from_inductor_alone"]) / v(inner["gain"]) - 1.0), 0.05)
        self.assertAlmostEqual(v(inner["crossover"]), 10e3, delta=5.0)
        # "With the zero of the PI at a fifth of the crossover": both controllers.
        self.assertAlmostEqual(v(inner["zero"]), 10e3 / 5.0)
        self.assertAlmostEqual(v(outer["zero"]), 2e3 / 5.0)
        # "the closed loop follows its reference up to 11.6 kHz": within 1 dB below 5 kHz, 3 dB down at the bandwidth.
        for frequency in (100.0, 1e3, 5e3):
            self.assertLess(abs(core.db(abs(lab.closed_inner(design.inner, 2j * math.pi * frequency)))), 1.0)
        self.assertAlmostEqual(core.db(abs(lab.closed_inner(design.inner, 2j * math.pi * v(inner["bandwidth"])))), -3.0, places=2)
        # Figure 2: "measured dots lie on the lines".
        for point in inner["measurement"]["points"]:
            self.assertAlmostEqual(v(point["measured_db"]), v(point["model_db"]), delta=0.3)
            self.assertLess(abs(v(point["phase_difference"])), 5.0)
        # "The current loop of the inverter in the dq frame is designed by the same rule": K_p = w_c L there, V_in/(sL) here.
        self.assertAlmostEqual(v(inner["gain_from_inductor_alone"]) * plant.v_in, 2.0 * math.pi * 10e3 * plant.inductance)
        # "The second factor is the plant of the current-mode lesson: one pole, at 328 Hz, and no resonance."
        other = control_current_mode.analyse(measure=False)["plant"]["current_source"]
        self.assertAlmostEqual(v(r["outer_plant"]["pole"]), v(other["pole"]))
        magnitudes = [row["magnitude_db"] for row in core.sweep(plant.load_branch, core.log_frequencies(10.0, 20e3, 50))]
        self.assertEqual(magnitudes, sorted(magnitudes, reverse=True))
        # "The first factor is one only well below the inner crossover."
        self.assertLess(abs(abs(lab.closed_inner(design.inner, 2j * math.pi * 200.0)) - 1.0), 0.05)
        self.assertLess(abs(lab.closed_inner(design.inner, 2j * math.pi * 20e3)), 0.5)
        # "that lag comes straight off the phase margin of the voltage loop."
        self.assertAlmostEqual(v(outer["phase_margin_without_inner_lag"]) - v(inner["lag_at_outer_crossover"]), v(outer["phase_margin"]), places=3)
        fast = self.row(10e3)
        self.assertAlmostEqual(v(fast["inner_lag"]), v(inner["lag_at_inner_crossover"]))
        self.assertLess(v(fast["phase_margin"]), v(outer["phase_margin"]) - 30.0)
        # "the customary rule, a fifth of the inner crossover or below": the design of the lesson follows it.
        self.assertEqual(v(outer["ratio_of_crossovers"]), 5.0)
        # "the lag alone does not force the rule": at 5 kHz the model leaves more than the 60 degrees the voltage-mode lesson asks for.
        self.assertGreater(v(self.row(5e3)["phase_margin"]), lab.WANTED_MARGIN)
        self.assertLess(v(fast["phase_margin"]), lab.WANTED_MARGIN)
        # "the step of Figure 3": 0.1 V, on the averaged model, the one the margins belong to; it stays below the limit.
        self.assertEqual(v(inputs["reference_step"]), 0.1)
        averaged = lab.reference_step(lab.Design(design.inner, lab.design_outer(design.inner, 10e3)), 10e3)
        self.assertEqual(v(averaged["overshoot"]), v(fast["overshoot"]))
        # "On the switched circuit the 10 kHz step overshoots by 29.2 %": more than the averaged model.
        self.assertGreater(v(fast["overshoot_switched"]), v(fast["overshoot"]) + 4.0)
        # "The price belongs to the low crossover, not to the cascade": at 10 kHz the cascade dips nearly as little as the single loop.
        self.assertLess(abs(v(fast["dip"])), 1.1 * abs(v(r["load_step"]["single_loop"]["largest_deviation"])))
        self.assertAlmostEqual(core.margins(lambda s: core.loop_gain(plant, core.design_type3(plant, 10e3), s))["crossover"], 10e3, delta=10.0)
        # The cascade at 2 kHz dips more than the single loop and more than a faster outer loop.
        step = r["load_step"]
        self.assertEqual((v(step["from_current"]), v(step["to_current"])), (2.5, 3.0))
        self.assertGreater(abs(v(step["cascade"]["largest_deviation"])), 4.0 * abs(v(step["single_loop"]["largest_deviation"])))
        self.assertAlmostEqual(v(self.row(2e3)["dip"]), v(step["cascade"]["largest_deviation"]), places=9)
        self.assertLess(abs(v(fast["dip"])), abs(v(self.row(2e3)["dip"])))
        self.assertFalse(step["cascade"]["reference_reaches_limit"])
        # Figure 3: "rises to the new reference within about half a millisecond and overshoots only slightly".
        default = self.row(2e3)
        at_half = next(y for t, y in zip(default["trace"]["time"], default["trace"]["v_out"]) if t >= 0.5e-3)
        self.assertLess(abs(at_half - 12.1), 0.005)
        self.assertLess(v(default["overshoot"]), 3.0)
        # Figure 4 and "A voltage loop alone supplies whatever current holds the voltage".
        over = r["overload"]
        self.assertAlmostEqual(v(over["current_asked"]), 12.0 / 2.0)
        self.assertAlmostEqual(v(over["single_loop"]["held_current"]), v(over["current_asked"]), places=2)
        self.assertAlmostEqual(v(over["single_loop"]["voltage_at_end_of_overload"]), 12.0, places=2)
        # "limits the mean of the inductor current over a period ... The ripple rides on top": the instantaneous peak lies above the mean.
        self.assertGreater(v(over["cascade"]["instantaneous_peak"]), v(over["cascade"]["peak_current"]) + 0.15)
        self.assertGreater(v(over["cascade"]["instantaneous_peak_when_settled"]), 4.1)
        # "that mean peaks at 4.3 A and settles at 4.0 A, and the output sinks to 8.0 V": limit times resistance.
        self.assertAlmostEqual(v(over["cascade"]["held_current"]), 4.0, places=2)
        self.assertAlmostEqual(v(over["cascade"]["sagged_voltage"]), 4.0 * 2.0, places=2)
        self.assertGreater(v(over["cascade"]["peak_current"]), v(over["cascade"]["held_current"]))
        self.assertLess(v(over["cascade"]["peak_current"]), v(over["single_loop"]["held_current"]))
        # "As long as the limit acts, the voltage loop is open": the reference sits on the limit to the end of the overload.
        clamped = case(r, "clamping")
        plain, tracked = case(r, "none"), case(r, "back-calculation")
        for row in (clamped, plain, tracked):
            self.assertEqual(v(row["reference_at_end_of_overload"]), 4.0)
        # "During the overload the voltage error stays large": 4 V at its end.
        self.assertAlmostEqual(12.0 - v(clamped["sagged_voltage"]), 4.0, places=2)
        # "Its state winds up to 25.3 A, though no more than the limit can pass."
        self.assertGreater(v(plain["integrator_peak"]), 6.0 * v(inputs["current_limit"]))
        # "the error must stay negative until the integrator has unwound": the output stays above 12 V while the plain integrator is above the limit.
        trace = plain["trace"]
        release = v(over["duration"])
        above = [y for t, y, x in zip(trace["time"], trace["v_out"], trace["integrator"]) if t > release + 1e-3 and x > 4.5]
        self.assertTrue(above and min(above) > 12.0)
        self.assertLess(v(plain["peak_voltage"]), v(r["windup"]["ceiling"]))
        # The order of the three treatments, in overshoot and in recovery.
        self.assertGreater(v(plain["overshoot"]), 30.0 * v(clamped["overshoot"]))
        self.assertGreater(v(plain["recovery_time"]), 3.0 * v(clamped["recovery_time"]))
        self.assertEqual(v(r["windup"]["band"]), 0.01 * 12.0)
        # Clamping: "the integrator stays near its value" (Figure 5).
        self.assertLess(abs(v(clamped["integrator_peak"]) - 2.5), 0.5)
        # "With T_t = 0.1 ms, below the PI's integral time of 0.40 ms": the integral time is K_p / K_i.
        self.assertAlmostEqual(v(outer["integral_time"]), v(outer["gain"]) / v(outer["integral_gain"]))
        self.assertLess(v(inputs["tracking_time"]), v(outer["integral_time"]))
        self.assertAlmostEqual(v(outer["integral_time"]), 4e-4, delta=0.1e-4)  # "0.4 ms, about the PI's integral time" (Try it)
        # "With T_t = 0.1 ms there is no overshoot ... With 4 ms the integrator is hardly held."
        self.assertLess(v(tracked["overshoot"]), 0.005)
        slow = self.sweep(4e-3)
        self.assertGreater(v(slow["overshoot"]), 0.8 * v(plain["overshoot"]))
        self.assertGreater(v(slow["integrator_peak"]), 0.7 * v(plain["integrator_peak"]))
        # The equation of back-calculation: during the overload the integrator rests where K_i e = (u - i_ref) / T_t.
        error = 12.0 - v(tracked["sagged_voltage"])
        rest = 4.0 + v(outer["integral_gain"]) * error * 1e-4 - v(outer["gain"]) * error
        self.assertAlmostEqual(v(tracked["integrator_at_release"]), rest, places=2)
        # "Try it": the prediction. A tracking time of 0.4 ms lies nearer to clamping than to no anti-windup.
        middle = v(self.sweep(4e-4)["overshoot"])
        self.assertLess(abs(middle - v(clamped["overshoot"])), abs(middle - v(plain["overshoot"])))
        # The second command of "Try it": the row of the interactive figure at 7 kHz.
        self.assertAlmostEqual(v(lab.analyse(outer_crossover=7e3, measure=False)["outer"]["phase_margin"]), v(self.row(7e3)["phase_margin"]), places=6)

    def test_agreement_with_the_other_labs_of_the_running_design(self):
        cell = switching_cell.analyse(simulate=False)
        plant = core.Plant()
        op = self.r["operating_point"]
        self.assertEqual((v(op["v_in"]), v(op["duty"])), (v(cell["inputs"]["v_high"]), v(cell["inputs"]["duty"])))
        self.assertAlmostEqual(v(op["output_voltage"]), v(cell["buck"]["output_voltage"]))
        self.assertAlmostEqual(v(op["inductor_current"]), v(cell["buck"]["inductor_current"]))
        self.assertEqual(f(plant.resonance / 1e3, 2), "1.29")
        self.assertEqual(f(plant.esr_zero / 1e3, 1, "kHz"), "31.8 kHz")
        # The single loop is the reference case of the control lessons: 60.5 mV and 0.45 ms, 66.2 degrees.
        trace = core.simulate(plant, core.design_type3(plant, 10e3), 300 * plant.period, (core.Event(150 * plant.period, "load", 4.0),))
        after = trace.v_out[150:]
        self.assertEqual(f((min(after) - plant.v_out) * 1e3, 1, "mV"), MINUS + "60.5 mV")
        outside = [k for k, value in enumerate(after) if abs(value - plant.v_out) > 0.005]
        self.assertEqual(f((outside[-1] + 2) * plant.period * 1e3, 2, "ms"), "0.45 ms")
        single = self.r["load_step"]["single_loop"]
        self.assertAlmostEqual(v(single["largest_deviation"]), min(after) - plant.v_out)
        self.assertEqual(f(v(single["settling_time"]) * 1e3, 2, "ms"), "0.45 ms")
        found = core.margins(lambda s: core.loop_gain(plant, core.design_type3(plant, 10e3), s))
        self.assertEqual(f(found["phase_margin"], 1), "66.2")
        # The current-mode lesson quotes the same pole of load and capacitor.
        self.assertEqual(f(v(control_current_mode.analyse(measure=False)["plant"]["current_source"]["pole"]), 0, "Hz"), "328 Hz")

    def test_every_frame_of_the_separation_figure_shows_what_the_lab_computes(self):
        data = self.manifest("k4-separation")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.OUTER_CROSSOVERS))
        self.assertEqual(data["default"], list(lab.OUTER_CROSSOVERS).index(lab.OUTER_CROSSOVER))
        rows = []
        for step, row in zip(data["steps"], self.r["separation"]):
            self.assertEqual(step["number"], v(row["outer_crossover"]))
            margin = f(v(row["phase_margin"]), 1) + DEGREE
            overshoot = f(v(row["overshoot"]), 1, "%")
            dip = f(abs(v(row["dip"])) * 1e3, 0, "mV")
            readouts = [margin, overshoot, dip]
            rows.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": readouts + [f"{v(row['outer_crossover']) / 1e3:g} kHz"]})
            for text in step["alt"].values():
                for string in readouts:
                    self.assertIn(string, text)
            self.assertIn("at least" if v(row["phase_margin"]) >= 60.0 else "below", step["alt"]["en"])
            self.assertIn("不低于" if v(row["phase_margin"]) >= 60.0 else "低于", step["alt"]["zh-CN"])
            self.assertEqual([readout["label"]["en"] for readout in step["readouts"]],
                             ["Phase margin", "Overshoot of the reference step", "Dip of the load step"])
        self.frames_show("k4-separation", ["0.5 kHz", "1 kHz", "2 kHz", "3 kHz", "5 kHz", "7 kHz", "10 kHz"], rows)
        self.assertEqual([step["readouts"][0]["value"]["en"] for step in data["steps"]],
                         [x + DEGREE for x in ("111.4", "98.0", "87.3", "78.8", "64.8", "55.4", "47.5")])
        self.assertEqual([step["readouts"][1]["value"]["en"] for step in data["steps"]],
                         ["0.0 %", "0.0 %", "1.7 %", "3.8 %", "8.9 %", "17.0 %", "24.7 %"])
        self.assertEqual([step["readouts"][2]["value"]["en"] for step in data["steps"]],
                         ["669 mV", "435 mV", "261 mV", "193 mV", "128 mV", "95 mV", "65 mV"])
        # The title of the figure: a faster voltage loop dips less and loses phase margin.
        margins = [v(row["phase_margin"]) for row in self.r["separation"]]
        dips = [abs(v(row["dip"])) for row in self.r["separation"]]
        self.assertEqual(margins, sorted(margins, reverse=True))
        self.assertEqual(dips, sorted(dips, reverse=True))

    def test_every_frame_of_the_windup_figure_shows_what_the_lab_computes(self):
        data = self.manifest("k4-windup")
        self.assertEqual(data["parameter"]["kind"], "steps")
        self.assertEqual(data["default"], 1)
        rows = []
        for step, scheme in zip(data["steps"], lab.SCHEMES):
            row = case(self.r, scheme)
            readouts = [f(v(row["overshoot"]), 2, "V"), f(v(row["recovery_time"]) * 1e3, 2, "ms"), f(v(row["integrator_peak"]), 1, "A")]
            rows.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": readouts})
            for text in step["alt"].values():
                for string in readouts:
                    self.assertIn(string, text)
        self.frames_show("k4-windup", ["None", "Clamping", "Back-calculation"], rows)
        self.assertEqual([[r["value"]["en"] for r in step["readouts"]] for step in data["steps"]],
                         [["6.31 V", "2.91 ms", "25.3 A"], ["0.15 V", "0.73 ms", "2.8 A"], ["0.00 V", "0.88 ms", "2.6 A"]])
        for step in data["steps"]:
            for file, content in self.frame_texts("k4-windup", step).items():
                for word in (("跟踪", "0.1 ms") if ".zh-CN" in file else ("tracking", "0.1 ms")):  # the subtitle may be wrapped
                    self.assertIn(word, content, file)

    def test_figures_show_the_lab_s_numbers(self):
        outputs = self.outputs()
        folder = figures.OUT
        inner, over = self.r["inner"], self.r["overload"]
        bode = outputs[f"{folder}/k4-inner.svg"]
        self.assertIn(f"{v(inner['bandwidth']) / 1e3:.1f} kHz", bode)
        for value in (v(inner["lag_at_outer_crossover"]), v(inner["lag_at_inner_crossover"])):
            self.assertIn(MINUS + f"{value:.1f}" + DEGREE, bode)
        limit = outputs[f"{folder}/k4-limit.svg"]
        for string in (f(v(over["single_loop"]["held_current"]), 1, "A"), f(v(over["cascade"]["held_current"]), 1, "A"),
                       f(v(over["cascade"]["sagged_voltage"]), 1, "V"), f(v(over["single_loop"]["voltage_at_end_of_overload"]), 1, "V"), "limit 4 A", "6 A at 12 V", f(v(over["cascade"]["instantaneous_peak"]), 1, "A")):
            self.assertIn(string, limit)
        self.assertIn("at 4 A or", outputs[f"{folder}/k4-cascade.svg"])

    def test_self_check_answers(self):
        answers = self.text().split("<details>")[1]
        self.assertEqual(f(2.0 * math.pi * 20e3 * 47e-6 / 48.0, 3), "0.123")
        self.assertEqual(80 - 12, 68)
        self.assertAlmostEqual(5.0 / 0.2, 25.0)
        self.assertAlmostEqual(10.0 * 0.2, 2.0)
        self.assertAlmostEqual(2000.0 * (5.0 - 2.0) * 5e-3, 30.0)
        self.assertAlmostEqual(30.0 / 10.0, 3.0)
        self.assertAlmostEqual(2000.0 * 3.0 * 0.2e-3, 1.2)
        for string in ("0.123/A", "68" + DEGREE, "25 A", "2 V", "3 V", "30 A", "three times", "1.2 A"):
            self.assertIn(string, answers)
        # The lab's own simulation agrees with answers 4 and 5 in kind: integrator travel = K_i e t while on the limit.
        r = self.r
        travel = v(r["outer"]["integral_gain"]) * 4.0 * 2e-3
        self.assertAlmostEqual(v(case(r, "none")["integrator_at_release"]) - 2.5, travel, delta=0.15 * travel)


if __name__ == "__main__":
    unittest.main()
