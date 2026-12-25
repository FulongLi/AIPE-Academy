"""The lesson "Current-mode control": its numbers are the lab's, its statements about them hold, its editions are
in step, its figures are current, and every frame of its interactive figure shows what the lab computes."""
import math
import unittest

import lesson_checks as course

import control_core as core  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import control_current_mode as lab  # noqa: E402
import k2_current_mode as figures  # noqa: E402
import switching_cell  # noqa: E402

f = course.f
MINUS = "\u2212"


def v(quantity: dict) -> float:
    return quantity["value"]


class CurrentModeControl(course.LessonChecks, unittest.TestCase):
    SLUG = "current-mode-control"
    FOLDER = "curriculum/power-electronics/modelling-and-control"
    MODULE = "pe.control"
    FIGURES = figures
    # The running design, the second operating point of the lesson and round figures it states without computing.
    GIVEN = ["0.2", "24", "12", "19", "50", "10", "2.5", "90", "180"]
    INTERACTIVE = ("k2-ramp",)

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def quoted(self) -> list[str]:
        r = self.r
        plant, comp, step, gap = r["plant"], r["compensator"], r["load_step"], r["peak_to_average"]
        at_crossover = next(row for row in plant["measurement"]["points"] if v(row["frequency"]) == 10e3)
        design_ramp = next(row for row in r["ramp_steps"] if v(row["ramp_share"]) == lab.RAMP_SHARE)
        return [
            f(v(r["slopes"]["rising"]) / 1e3, 0, "A/ms"),
            f(v(r["slopes"]["compensating_ramp"]) / 1e3, 0, "A/ms"),
            f(v(r["perturbation"]["factor_without_ramp"]), 2),
            f(v(r["ramp_steps"][0]["factor"]), 2),
            f(v(r["ramp_steps"][0]["duty"]), 2),
            f(v(r["perturbation"]["factor"]), 2),
            f(v(design_ramp["factor"]), 2),
            f(v(r["ramp_steps"][0]["errors"][0]), 2, "A"),
            f(v(plant["current_source"]["pole"]), 0, "Hz"),
            f(v(plant["current_source"]["esr_zero"]) / 1e3, 1, "kHz"),
            f(v(plant["current_source"]["dc_gain_db"]), 1, "dB"),
            f(v(plant["with_ramp"]["dc_gain_db"]), 1, "dB"),
            f(v(plant["with_ramp"]["pole"]), 0, "Hz"),
            f(-v(at_crossover["phase_difference"]), 1) + "\u00b0",
            f(v(comp["zero"]) / 1e3, 1, "kHz"),
            f(v(comp["phase_margin"]), 1) + "\u00b0",
            f(v(comp["phase_margin_from_measured_point"]), 1) + "\u00b0",
            f(v(step["current_mode"]["largest_deviation"]) * 1e3, 1, "mV"),
            f(v(step["voltage_mode"]["largest_deviation"]) * 1e3, 1, "mV"),
            f(v(step["current_mode"]["settling_time"]) * 1e3, 2, "ms"),
            f(v(step["voltage_mode"]["settling_time"]) * 1e3, 2, "ms"),
            f(v(gap["gap"]), 2, "A"),
        ]

    def test_the_quoted_values_are_the_ones_printed_in_the_lesson(self):
        self.assertEqual(self.quoted(), ["80 A/ms", "40 A/ms", MINUS + "1.00", MINUS + "1.71", "0.63", MINUS + "0.33", MINUS + "0.46", "0.06 A", "328 Hz",
                                         "31.8 kHz", "27.6 dB", "26.9 dB", "354 Hz", "9.2\u00b0", "2.0 kHz", "80.7\u00b0", "71.5\u00b0",
                                         MINUS + "62.2 mV", MINUS + "60.5 mV", "0.22 ms", "0.45 ms", "0.40 A"])
        text = self.text()
        for string in self.quoted():
            self.assertIn(string.lstrip(MINUS), text, string)

    def test_statements_about_the_numbers_hold(self):
        r = self.r
        # "Below a duty cycle of one half the error shrinks each period. Above it the error grows."
        for row in r["against_duty_and_ramp"]:
            if v(row["ramp_share"]) == 0.0:
                d = v(row["duty"])
                self.assertAlmostEqual(v(row["factor"]), -d / (1.0 - d))
                self.assertEqual(row["verdict"], "dies out" if d < 0.5 else ("boundary" if d == 0.5 else "grows"))
                self.assertAlmostEqual(v(row["factor_simulated"]), v(row["factor"]), delta=0.01)
        # "the boundary, where an error neither dies nor grows": the running design without a ramp.
        self.assertEqual(r["duty_cases"][1]["verdict"], "boundary")
        self.assertAlmostEqual(abs(v(r["duty_cases"][1]["errors"][3])), abs(v(r["duty_cases"][1]["errors"][0])), delta=0.001)
        # Figure 2: "ends each period further from the steady one, on alternating sides".
        errors = [v(e) for e in r["ramp_steps"][0]["errors"]]
        self.assertTrue(all(a * b < 0.0 and abs(b) > abs(a) for a, b in zip(errors, errors[1:])))
        # "With m_c = m_2/2 this factor is smaller than one in size at every duty cycle."
        for d in [k / 100.0 for k in range(1, 100)]:
            up, down = (12.0 / d - 12.0) / 150e-6, 12.0 / 150e-6
            self.assertLess(abs(lab.factor(up, down, down / 2.0)), 1.0)
            self.assertAlmostEqual(lab.factor(up, down, down), 0.0)  # "the error is gone after one period"
        self.assertLess(abs(v(r["ramp_steps"][-1]["errors"][1])), 0.005 * lab.PERTURBATION)
        # Figure 3: "after three periods the two currents nearly coincide" (ramp of 50 %).
        design = r["ramp_steps"][2]
        self.assertLess(abs(v(design["errors"][3])), 0.1 * v(design["errors"][0]))
        # "the steeper it is, the less the current decides": more ramp, less gain from control voltage to output.
        gains = [v(lab.analyse(ramp_share=share, measure=False)["plant"]["with_ramp"]["dc_gain"]) for share in (0.0, 0.5, 1.0, 2.0)]
        self.assertEqual(gains, sorted(gains, reverse=True))
        # "The resonance is gone": the magnitude of the current-mode plant only falls; under duty-cycle control it peaks.
        plant = core.Plant()
        ramp = v(r["slopes"]["compensating_ramp"])
        frequencies = core.log_frequencies(10.0, 50e3, 100)
        current = [row["magnitude_db"] for row in core.sweep(lab.current_source_plant(plant, 0.2, ramp), frequencies)]
        duty = [row["magnitude_db"] for row in core.sweep(lab.duty_control_plant(plant), frequencies)]
        self.assertEqual(current, sorted(current, reverse=True))
        self.assertGreater(max(duty), duty[0] + 9.0)
        # "The phase of this model never passes -90 degrees, where duty-cycle control fell towards -180."
        phases = [row["phase_deg"] for row in core.sweep(lab.current_source_plant(plant, 0.2, ramp), frequencies)]
        self.assertGreater(min(phases), -90.0)
        self.assertLess(min(row["phase_deg"] for row in core.sweep(lab.duty_control_plant(plant), frequencies)), -160.0)
        # "the gain at zero frequency falls ... and the pole moves": and the simulation agrees with the corrected value.
        block = r["plant"]
        self.assertLess(v(block["with_ramp"]["dc_gain_db"]), v(block["current_source"]["dc_gain_db"]))
        self.assertGreater(v(block["with_ramp"]["pole"]), v(block["current_source"]["pole"]))
        self.assertAlmostEqual(core.db(v(block["with_ramp"]["dc_gain_simulated"])), v(block["with_ramp"]["dc_gain_db"]), places=2)
        # "at 10 kHz the measured phase lags it by 9.3 degrees, and by more towards half the switching frequency."
        lags = {v(row["frequency"]): -v(row["phase_difference"]) for row in block["measurement"]["points"]}
        self.assertGreater(lags[25e3], lags[20e3])
        self.assertGreater(lags[20e3], lags[10e3])
        # "The zero lies at a fifth of the 10 kHz crossover", "a pole on the zero of the capacitor branch".
        comp = r["compensator"]
        self.assertAlmostEqual(v(comp["zero"]), 10e3 / 5.0)
        self.assertAlmostEqual(v(comp["pole"]), plant.esr_zero)
        self.assertAlmostEqual(v(comp["crossover"]), 10e3, delta=1.0)
        self.assertLess(v(comp["phase_margin_from_measured_point"]), v(comp["phase_margin"]))
        # The load step: "dips by 62.7 mV and is back within 5 mV after 0.21 ms. The voltage-mode loop ... 61.3 mV and 0.42 ms."
        step = r["load_step"]
        self.assertEqual(v(step["band"]), 0.005)
        self.assertEqual((v(step["from_current"]), v(step["to_current"])), (2.5, 3.0))
        self.assertLess(v(step["current_mode"]["settling_time"]), v(step["voltage_mode"]["settling_time"]))
        # Figure 5: both loops dip by about the same amount within the first periods; recovery in about half the time.
        # "equal crossovers give nearly equal dips, and the recovery follows each compensator's zeros, which lie higher here."
        self.assertGreater(v(comp["zero"]), 1.5 * plant.resonance)  # the type 3 of the shared model has its zeros on the resonance
        self.assertEqual(core.design_type3(plant, 10e3).zeros, (plant.resonance, plant.resonance))
        dips = [abs(v(step[k]["largest_deviation"])) for k in ("current_mode", "voltage_mode")]
        self.assertLess(abs(dips[0] / dips[1] - 1.0), 0.05)
        for k in ("current_mode", "voltage_mode"):
            self.assertLessEqual(v(step[k]["time_of_largest_deviation"]), 5e-5)
        self.assertAlmostEqual(v(step["current_mode"]["settling_time"]) / v(step["voltage_mode"]["settling_time"]), 0.5, delta=0.1)
        # The voltage-mode loop stays linear at this step: its control voltage keeps away from its limits.
        plant_ = core.Plant()
        control = core.simulate(plant_, core.design_type3(plant_, 10e3), 300 * plant_.period, (core.Event(150 * plant_.period, "load", 4.0),)).control
        self.assertTrue(0.05 * core.V_RAMP < min(control) and max(control) < 0.95 * core.V_RAMP)
        # "lower by half the ripple, and the ramp takes its own share: 0.40 A in all, on a load current of 2.5 A."
        gap = r["peak_to_average"]
        self.assertAlmostEqual(v(gap["half_ripple"]), v(r["operating_point"]["ripple"]) / 2.0, places=3)
        self.assertAlmostEqual(v(gap["half_ripple"]) + v(gap["taken_by_the_ramp"]), v(gap["gap"]))
        self.assertAlmostEqual(v(gap["average_current_simulated"]), 2.5, places=3)
        self.assertAlmostEqual(v(gap["commanded_current"]) - v(gap["gap"]), v(gap["average_current_simulated"]), places=3)
        # Worked example, step 3: the design ramp is the 40 A/ms of the example at both input voltages.
        self.assertAlmostEqual(v(r["ramp_steps"][2]["ramp"]), v(r["slopes"]["compensating_ramp"]))
        self.assertAlmostEqual(v(r["ramp_steps"][2]["v_in"]), 19.0)
        self.assertAlmostEqual(v(r["ramp_steps"][0]["duty"]), 12.0 / 19.0)
        self.assertAlmostEqual(v(r["ramp_steps"][0]["factor"]), -12.0 / 7.0)
        # "Try it": the prediction. With the ramp equal to the falling slope the gain at zero frequency is lower.
        self.assertLess(gains[2], gains[1])

    def test_the_voltage_mode_numbers_are_the_shared_model_s(self):
        plant = core.Plant()
        trace = core.simulate(plant, core.design_type3(plant, 10e3), 300 * plant.period, (core.Event(150 * plant.period, "load", 4.0),))
        after = trace.v_out[150:]
        self.assertEqual(f((min(after) - plant.v_out) * 1e3, 1, "mV"), MINUS + "60.5 mV")
        outside = [k for k, value in enumerate(after) if abs(value - plant.v_out) > 0.005]
        self.assertEqual(f((outside[-1] + 2) * plant.period * 1e3, 2, "ms"), "0.45 ms")
        # The type 3 of the shared model is the one the previous lesson states: crossover 10 kHz, 66.2 degrees.
        found = core.margins(lambda s: core.loop_gain(plant, core.design_type3(plant, 10e3), s))
        self.assertEqual(f(found["phase_margin"], 1), "66.2")

    def test_agreement_with_the_other_labs_of_the_running_design(self):
        cell = switching_cell.analyse(simulate=False)
        plant = core.Plant()
        op = self.r["operating_point"]
        self.assertEqual((v(self.r["inputs"]["v_in"]), v(self.r["inputs"]["duty"]), v(self.r["inputs"]["load"])),
                         (v(cell["inputs"]["v_high"]), v(cell["inputs"]["duty"]), v(cell["inputs"]["load"])))
        self.assertAlmostEqual(v(op["output_voltage"]), v(cell["buck"]["output_voltage"]))
        self.assertAlmostEqual(v(op["ripple"]), v(cell["buck"]["inductor_ripple"]), places=3)
        self.assertAlmostEqual(v(self.r["slopes"]["rising"]), v(cell["states"][0]["current_slope"]))
        self.assertAlmostEqual(v(self.r["plant"]["duty_cycle_control"]["resonance"]), plant.resonance)
        self.assertEqual(f(plant.resonance / 1e3, 2), "1.29")
        self.assertEqual(f(plant.esr_zero / 1e3, 1, "kHz"), "31.8 kHz")

    def test_every_frame_shows_what_the_lab_computes(self):
        data = self.manifest("k2-ramp")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.RAMPS))
        self.assertEqual(data["default"], list(lab.RAMPS).index(lab.RAMP_SHARE))
        counts = {None: ("never: it grows", "不会：误差增大")}
        for step, row in zip(data["steps"], self.r["ramp_steps"]):
            self.assertEqual(step["number"], v(row["ramp_share"]))
            up, down = v(row["rising_slope"]), v(row["falling_slope"])
            a = (step["number"] * down - down) / (up + step["number"] * down)
            factor = "0.00" if abs(a) < 0.005 else f(a, 2)
            count = row["periods_until_small"]
            if count is not None:
                self.assertLess(abs(a) ** count, 0.01)
                self.assertTrue(count == 1 or abs(a) ** (count - 1) >= 0.01)
            else:
                self.assertGreaterEqual(abs(a), 1.0)
            en, zh = counts.get(count, (f"{count} period" + ("" if count == 1 else "s"), f"{count} 个周期"))
            share = f"{100 * step['number']:.0f} %"
            self.assertEqual(step["value"], {"en": share, "zh-CN": share})
            self.assertEqual([readout["value"] for readout in step["readouts"]], [{"en": factor, "zh-CN": factor}, {"en": en, "zh-CN": zh}])
            self.assertEqual(step["readouts"][0]["label"]["en"], "Factor per period")
            for text in step["alt"].values():
                self.assertIn(share, text)
                self.assertIn(factor, text)
                self.assertIn("0.63", text)
            self.assertIn("grows" if count is None else en, step["alt"]["en"])
            self.assertIn("增大" if count is None else zh, step["alt"]["zh-CN"])
            for file, content in self.frame_texts("k2-ramp", step).items():
                chinese = ".zh-CN" in file
                self.assertIn(("斜坡：" if chinese else "Ramp: ") + share, content, file)
                self.assertIn(("每周期乘以：" if chinese else "Factor per period: ") + factor, content, file)
                self.assertIn(("降到 1 % 以下需要：" + zh) if chinese else ("Below 1 % after: " + en), content, file)
                self.assertIn(f(v(row["errors"][0]), 2) + " A", content, file)  # the error the frame starts with, in its subtitle
            # The waveform of the frame is the lab's: the error after each period follows the factor.
            errors = [v(e) for e in row["errors"]]
            self.assertAlmostEqual(errors[1] / errors[0], a, delta=0.005)
        self.assertEqual([step["readouts"][1]["value"]["en"] for step in data["steps"]],
                         ["never: it grows", "44 periods", "6 periods", "3 periods", "1 period"])
        self.assertEqual([step["readouts"][0]["value"]["en"] for step in data["steps"]],
                         [MINUS + "1.71", MINUS + "0.90", MINUS + "0.46", MINUS + "0.19", "0.00"])

    def test_figures_show_the_lab_s_numbers(self):
        outputs = self.outputs()
        folder = figures.OUT
        gap, op = self.r["peak_to_average"], self.r["operating_point"]
        average = outputs[f"{folder}/k2-average.svg"]
        for value in (v(gap["commanded_current"]), v(op["peak"]), v(gap["average_current_simulated"])):
            self.assertIn(f"{value:.1f} A", average)
        self.assertIn(f"gap of {v(gap['gap']):.1f} A", average)
        error = outputs[f"{folder}/k2-error.svg"]
        for value in self.r["ramp_steps"][0]["errors"]:
            self.assertIn(("+" if v(value) > 0 else MINUS) + f"{abs(v(value)):.2f} A", error)
        peak = outputs[f"{folder}/k2-peak.svg"]
        self.assertIn(f"{v(op['control_voltage_without_ramp']):.2f} V", peak)
        step = outputs[f"{folder}/k2-step.svg"]
        self.assertIn(f"{abs(v(self.r['load_step']['voltage_mode']['largest_deviation'])) * 1e3:.1f} mV", step)
        self.assertIn(f"{abs(v(self.r['load_step']['current_mode']['largest_deviation'])) * 1e3:.1f} mV", step)
        plant = outputs[f"{folder}/k2-plant.svg"]
        self.assertIn(f"{v(self.r['plant']['with_ramp']['pole']):.0f} Hz", plant)

    def test_self_check_answers(self):
        answers = self.text().split("<details>")[1]
        d = 36.0 / 48.0
        self.assertEqual((d, -d / (1.0 - d)), (0.75, -3.0))
        up, down = 12.0 / 100e-6, 36.0 / 100e-6
        least = (down - up) / 2.0
        self.assertEqual((round(up / 1e3), round(down / 1e3), round(least / 1e3)), (120, 360, 120))
        self.assertAlmostEqual(lab.factor(up, down, least), -1.0)
        self.assertLess(abs(lab.factor(up, down, 1.01 * least)), 1.0)
        self.assertAlmostEqual(0.1 * least / 1e3, 12.0)
        self.assertAlmostEqual(core.db(10.0 / 0.1), 40.0)
        pole = 1.0 / (2.0 * math.pi * 10.0 * 220e-6)
        self.assertEqual(f(pole, 1, "Hz"), "72.3 Hz")
        self.assertAlmostEqual(4.0 - 0.6 / 2.0, 3.7)
        for string in ("0.75", MINUS + "3", "120 A/ms", "360 A/ms", "12 V/ms", "40 dB", "72.3 Hz", "3.7 A"):
            self.assertIn(string, answers)


if __name__ == "__main__":
    unittest.main()
