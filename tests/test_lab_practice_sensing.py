"""Tests of the practice lab on current and voltage sensing: default values, an independent recomputation, trends,
limiting cases, agreement with the other labs of the running design, invalid inputs and the command line."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT / "labs/power-electronics"
sys.path.insert(0, str(LABS))
sys.path.insert(0, str(ROOT / "tests"))

import lesson_checks  # noqa: E402
import gate_drive_high_side as high_side  # noqa: E402
import inverter_core as core  # noqa: E402
import inverter_currents as currents_lab  # noqa: E402
import inverter_dq_current_loop as loop_lab  # noqa: E402
import practice_sensing as lab  # noqa: E402
import switching_cell as cell_lab  # noqa: E402

SCRIPT = "labs/power-electronics/practice_sensing.py"


def v(quantity: dict) -> float:
    return quantity["value"]


class DefaultValues(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def test_shape_of_the_result(self):
        r = self.r
        self.assertEqual((r["model"], r["validation_status"]), (lab.MODEL, "analytical-example"))
        self.assertTrue(lesson_checks.no_nan(r))
        self.assertTrue(r["assumptions"] and r["limitations"] and r["assumed"])
        self.assertEqual(r["assumed"], lab.ASSUMED)
        self.assertIn("not measurements", " ".join(r["limitations"]))

    def test_the_shunt_recomputed_by_hand(self):
        sh, s = self.r["shunt"], self.r["signals"]
        resistance, inductance, rms, peak = 1e-3, 5e-9, v(s["phase_current_rms"]), v(s["phase_current_peak"])
        self.assertAlmostEqual(v(sh["signal_at_peak_current"]), resistance * peak, places=12)
        self.assertAlmostEqual(v(sh["signal_at_full_scale"]), 0.05, places=12)
        self.assertAlmostEqual(v(sh["loss_at_rated_current"]), rms * rms * resistance, places=12)
        self.assertAlmostEqual(v(sh["loss_of_three_shunts"]), 3.0 * rms * rms * resistance, places=12)
        self.assertAlmostEqual(v(sh["corner_frequency"]), resistance / (2.0 * math.pi * inductance), places=6)
        self.assertAlmostEqual(v(sh["time_constant_L_over_R"]), 5e-6, places=15)
        self.assertAlmostEqual(v(sh["reading_error_at_largest_slope"]), 5e-6 * v(s["phase_current_largest_slope"]), places=9)
        self.assertAlmostEqual(v(sh["error_at_operating_point"]), 0.005 + 50e-6 * 40.0 + 0.005 + 50e-6 / resistance / v(s["phase_current_fundamental_peak"]), places=12)
        self.assertAlmostEqual(v(sh["common_mode"]["difference_amplifier_error_at_input"]), 800.0 / 1e4, places=12)
        self.assertAlmostEqual(v(sh["common_mode"]["difference_amplifier_error_as_current"]), 80.0, places=9)
        self.assertGreater(v(sh["common_mode"]["error_over_signal_at_peak_current"]), 3.0)

    def test_the_matched_filter_returns_the_current_and_no_other_does(self):
        edge = self.r["shunt"]["edge"]
        self.assertLess(v(edge["largest_error_with_matched_filter"]), 1e-9)
        self.assertGreater(v(edge["largest_error_without_filter"]), 0.5)
        self.assertGreater(v(edge["largest_error_with_twice_the_time_constant"]), 0.1)
        self.assertAlmostEqual(v(edge["matched_filter_time_constant"]), v(self.r["shunt"]["time_constant_L_over_R"]))
        # Independently: a first-order filter stepped with a fine explicit rule over the same piecewise-linear current.
        solution = lab.signals()["solution"]
        trace = lab.shunt_trace(solution, 1e-3, 5e-9, None)
        tau, y, worst = 5e-6, trace["true"][0][1], 0.0
        for index in range(0, len(trace["true"]), 2):
            (ta, ia), (tb, ib) = trace["true"][index], trace["true"][index + 1]
            ra = trace["raw"][index][1]
            slope = (ib - ia) / (tb - ta)
            steps = 4000
            h = (tb - ta) / steps
            for k in range(steps):
                t_mid = (k + 0.5) * h
                y += h / tau * ((ra + slope * t_mid) - y) / (1.0 + 0.5 * h / tau)   # implicit midpoint rule
            worst = max(worst, abs(y - ib))
        self.assertLess(worst, 1e-6)

    def test_the_reading_without_filter_is_the_current_plus_the_inductive_step(self):
        solution = lab.signals()["solution"]
        trace = lab.shunt_trace(solution, 1e-3, 5e-9, None)
        for index in range(0, len(trace["true"]), 2):
            (ta, ia), (tb, ib) = trace["true"][index], trace["true"][index + 1]
            slope = (ib - ia) / (tb - ta) / 1.0
            self.assertAlmostEqual(trace["raw"][index][1] - ia, 5e-6 * slope, places=9)
        self.assertEqual(trace["filtered"], [])
        span = trace["true"][-1][0] - trace["true"][0][0]
        self.assertAlmostEqual(span, 2.0 * solution.op.t_sw, places=12)

    def test_the_current_transformer_recomputed_by_hand(self):
        ct, s = self.r["current_transformer"], self.r["signals"]
        n, burden, l_m, area, b_sat = 100.0, 10.0, 20e-3, 20e-6, 0.3
        tau = l_m / burden
        self.assertAlmostEqual(v(ct["gain"]), 0.1)
        self.assertAlmostEqual(v(ct["resistance_seen_by_the_primary"]), 1e-3)
        self.assertAlmostEqual(v(ct["time_constant"]), tau)
        self.assertAlmostEqual(v(ct["high_pass_corner"]), 1.0 / (2.0 * math.pi * tau), places=9)
        # Referred to the primary, burden and inductance both shrink by N squared, and the corner stays.
        self.assertAlmostEqual((burden / n ** 2) / (2.0 * math.pi * l_m / n ** 2), v(ct["high_pass_corner"]), places=9)
        x = 2.0 * math.pi * 50.0 * tau
        self.assertAlmostEqual(v(ct["at_the_fundamental"]["share_of_the_current_reported"]), abs(1j * x / (1.0 + 1j * x)), places=12)
        self.assertTrue(ct["at_the_fundamental"]["saturates"])
        self.assertAlmostEqual(v(ct["droop"]["over_one_switching_period"]), 1.0 - math.exp(-1.0 / 10050.0 / tau), places=12)
        self.assertAlmostEqual(v(ct["droop"]["over_the_on_time_of_the_buck_cell"]), 1.0 - math.exp(-5e-6 / tau), places=12)
        sat = ct["saturation"]
        self.assertAlmostEqual(v(sat["flux_linkage_limit"]), n * area * b_sat, places=15)
        self.assertAlmostEqual(v(sat["smallest_dc_primary_current_that_saturates"]), 3.0, places=9)
        # Volt-seconds: integrate the burden voltage numerically up to the returned time.
        step, t_sat = v(s["phase_current_fundamental_peak"]), v(sat["time_to_saturation"])
        steps = 20000
        integral = sum(burden * step / n * math.exp(-(k + 0.5) * t_sat / steps / tau) * t_sat / steps for k in range(steps))
        self.assertAlmostEqual(integral, n * area * b_sat, delta=1e-9)
        self.assertLess(v(sat["time_to_saturation_without_droop"]), t_sat)
        self.assertAlmostEqual(v(sat["time_to_saturation_without_droop"]), n * area * b_sat / (burden * step / n), places=12)
        self.assertAlmostEqual(v(ct["loss_at_rated_current"]), v(self.r["shunt"]["loss_at_rated_current"]), places=12)

    def test_the_transformer_on_the_sine_and_on_a_pulse_train(self):
        ct, s = self.r["current_transformer"], self.r["signals"]
        n, burden, l_m, limit = 100.0, 10.0, 20e-3, 100.0 * 20e-6 * 0.3
        peak = v(s["phase_current_fundamental_peak"])
        # The 50 Hz current from a zero crossing, stepped without the lab's closed form.
        i_m, t, dt = 0.0, 0.0, 2e-8
        while l_m * i_m < limit:
            i_m += dt * burden * (peak / n * math.sin(2.0 * math.pi * 50.0 * (t + 0.5 * dt)) - i_m) / l_m
            t += dt
        self.assertAlmostEqual(t, v(ct["at_the_fundamental"]["time_to_saturation_from_a_zero_crossing"]), delta=2e-7)
        self.assertAlmostEqual(v(ct["at_the_fundamental"]["burden_loss_at_what_it_reports"]),
                               burden * (v(ct["at_the_fundamental"]["share_of_the_current_reported"]) * peak / math.sqrt(2.0) / n) ** 2, places=12)
        # The pulse train with the burden alone, stepped: on-time fed by I/N, off-time the magnetising current decays through the burden.
        train = ct["pulse_train"]
        period = 1.0 / 10050.0
        i_m, t, dt = 0.0, 0.0, 1e-8
        while l_m * i_m < limit and t < 5e-3:
            source = peak / n if (t % period) < 0.5 * period else 0.0
            i_m += dt * burden * (source - i_m) / l_m
            t += dt
        self.assertAlmostEqual(t, v(train["burden_alone"]["time_to_saturation"]), delta=2e-7)
        self.assertAlmostEqual(v(train["burden_alone"]["reset_voltage_at_most"]), limit / l_m * burden)
        self.assertAlmostEqual(v(train["reset_voltage_needed"]), burden * peak / n, places=12)      # duty cycle 0.5: as much as the on-time voltage
        # With the clamp every period ends at zero flux and the peak is the volt-seconds of one pulse at most.
        clamped = lab.ct_pulse_train(peak, 10050.0, 0.5, n, burden, l_m, limit, lab.CT_CLAMP_VOLTAGE, 2e-3)
        self.assertIsNone(clamped["time_to_saturation"])
        self.assertEqual(clamped["points"][-1][1], 0.0)
        self.assertLessEqual(clamped["peak_flux_linkage"], v(train["volt_seconds_of_one_pulse"]))
        self.assertLess(v(train["volt_seconds_of_one_pulse"]), limit)
        # A clamp too weak for the duty cycle lets the flux walk up to the limit.
        weak = lab.ct_pulse_train(peak, 10050.0, 0.9, n, burden, l_m, limit, lab.CT_CLAMP_VOLTAGE, 0.05)
        self.assertGreater(0.9, v(train["with_diode_and_clamp"]["largest_duty_cycle_that_resets"]))
        self.assertIsNotNone(weak["time_to_saturation"])

    def test_the_step_response_of_the_transformer(self):
        response = lab.ct_step_response(self.r, 4e-3)
        t_sat = v(self.r["current_transformer"]["saturation"]["time_to_saturation"])
        self.assertAlmostEqual(response["ideal"][0][1], v(self.r["signals"]["phase_current_fundamental_peak"]))
        self.assertAlmostEqual(response["ideal"][-1][1], response["ideal"][0][1] * math.exp(-2.0))
        self.assertEqual(response["saturating"][-1], (4e-3, 0.0))
        self.assertTrue(all(t <= t_sat + 1e-15 or y == 0.0 for t, y in response["saturating"]))
        gentle = lab.analyse(ct_burden=10.0, ct_turns=1000.0)       # 22.7 mA of secondary current never reaches 30 mA
        self.assertIsNone(v(gentle["current_transformer"]["saturation"]["time_to_saturation"]))
        self.assertEqual(lab.ct_step_response(gentle, 4e-3)["saturating"], lab.ct_step_response(gentle, 4e-3)["ideal"])

    def test_the_hall_sensor_recomputed_by_hand(self):
        h, s = self.r["hall"], self.r["signals"]
        self.assertAlmostEqual(v(h["offset_as_current"]), 0.25)
        self.assertEqual(h["dc_current_in_the_output"], h["offset_as_current"])
        self.assertAlmostEqual(v(h["delay"]), 1.0 / (2.0 * math.pi * 50e3), places=15)
        f_c = v(s["current_loop_crossover"])
        self.assertAlmostEqual(v(h["phase_lost_at_crossover"]), math.degrees(math.atan2(f_c, 50e3)), places=12)
        self.assertAlmostEqual(v(h["phase_lost_delay_estimate"]), v(h["phase_lost_at_crossover"]), delta=1e-3)
        self.assertAlmostEqual(v(h["phase_margin_with_the_sensor"]), v(s["current_loop_phase_margin"]) - v(h["phase_lost_at_crossover"]))
        self.assertAlmostEqual(lab.phase_lost(f_c, v(h["bandwidth_that_costs_five_degrees"])), 5.0, places=9)
        self.assertAlmostEqual(v(h["error_at_operating_point"]), 0.01 + 0.25 / v(s["phase_current_fundamental_peak"]), places=12)

    def test_the_divider_recomputed_by_hand(self):
        d = self.r["divider"]
        top, k = 2e6, 3.3 / 1000.0
        bottom = v(d["lower_resistor"])
        self.assertAlmostEqual(bottom / (top + bottom), k, places=15)
        self.assertAlmostEqual(v(d["output_at_the_operating_point"]), 800.0 * bottom / (top + bottom), places=12)
        self.assertAlmostEqual(v(d["power"]), 800.0 ** 2 / (top + bottom), places=12)
        self.assertAlmostEqual(v(d["power_of_the_upper_string"]), (800.0 * top / (top + bottom)) ** 2 / top, places=12)
        self.assertAlmostEqual(v(d["power_per_upper_resistor"]) * 5.0 + v(d["current"]) ** 2 * bottom, v(d["power"]), places=12)
        self.assertEqual(d["resistors_in_the_upper_string"], 5)
        self.assertLessEqual(v(d["voltage_per_upper_resistor_at_full_scale"]), lab.RESISTOR_WORKING_VOLTAGE)
        self.assertAlmostEqual(v(d["source_resistance_at_the_tap"]), top * bottom / (top + bottom), places=6)
        self.assertAlmostEqual(v(d["loading_error_at_the_link"]), 100e-9 * top * bottom / (top + bottom) / k, places=9)
        self.assertAlmostEqual(v(d["filter_corner"]), 1.0 / (2.0 * math.pi * 10e-9 * top * bottom / (top + bottom)), places=6)
        # The sensitivity of the ratio, by a small change of each arm.
        ratio = lambda t, b: b / (t + b)
        eps = 1e-6
        self.assertAlmostEqual((ratio(top, bottom * (1 + eps)) / k - 1.0) / eps, v(d["sensitivity_of_the_ratio"]), places=5)
        self.assertAlmostEqual((ratio(top * (1 + eps), bottom) / k - 1.0) / eps, -v(d["sensitivity_of_the_ratio"]), places=5)
        # Worst case exactly: the upper string 1 % high and the lower resistor 1 % low, to first order.
        exact = 1.0 - ratio(top * 1.01, bottom * 0.99) / k
        self.assertAlmostEqual(exact, v(d["ratio_error_worst_case"]), delta=3e-4)
        self.assertAlmostEqual(v(d["ratio_error_worst_case_exact"]), ratio(top * 0.99, bottom * 1.01) / k - 1.0, places=12)
        self.assertGreater(v(d["ratio_error_worst_case_exact"]), exact)
        self.assertLess(v(d["ratio_error_root_sum_square"]), v(d["ratio_error_worst_case"]))
        self.assertAlmostEqual(v(d["ratio_error_root_sum_square"]), (1.0 - k) * 0.01 * math.sqrt(1.0 + 1.0 / 5.0), places=12)

    def test_the_converter_and_the_comparison(self):
        r = self.r
        self.assertAlmostEqual(v(r["adc"]["current_per_count"]), 100.0 / 4096.0)
        self.assertAlmostEqual(v(r["adc"]["voltage_per_count"]), 1000.0 / 4096.0)
        rows = r["comparison"]
        self.assertEqual([row["passes_dc"] for row in rows], [True, False, True, True])
        self.assertEqual([row["isolates"] for row in rows], ["only with its amplifier", "yes", "yes", "no"])
        self.assertTrue(all(v(row["upper_corner"]) > v(row["lower_corner"]) for row in rows))
        self.assertAlmostEqual(v(rows[1]["upper_corner"]), 10.0 / (2.0 * math.pi * 0.5e-6), places=3)
        self.assertAlmostEqual(v(r["buck"]["shunt_loss"]), 0.02 * 2.5 ** 2)


class Trends(unittest.TestCase):
    def test_a_smaller_shunt_loses_less_signals_less_and_has_a_lower_corner(self):
        rows = lab.analyse()["shunt"]["sweep"]
        self.assertEqual([v(row["resistance"]) for row in rows], list(lab.SHUNTS))
        for key in ("signal_at_peak_current", "loss_at_rated_current", "corner_frequency"):
            values = [v(row[key]) for row in rows]
            self.assertEqual(values, sorted(values))
            self.assertAlmostEqual(values[-1] / values[0], 50.0)
        errors = [v(row["reading_error_at_largest_slope"]) for row in rows]
        self.assertEqual(errors, sorted(errors, reverse=True))
        self.assertLess(v(rows[0]["corner_over_switching_frequency"]), 1.0)      # 0.2 mOhm: the corner lies below the switching frequency
        self.assertGreater(v(rows[2]["corner_over_switching_frequency"]), 3.0)

    def test_no_inductance_no_step(self):
        small = lab.analyse(shunt_inductance=1e-15)
        self.assertLess(v(small["shunt"]["edge"]["largest_error_without_filter"]), 1e-6)

    def test_the_divider_trades_loss_against_loading(self):
        rows = lab.analyse()["divider"]["sweep"]
        power = [v(row["power"]) for row in rows]
        loading = [v(row["loading_error_at_the_link"]) for row in rows]
        self.assertEqual(power, sorted(power, reverse=True))
        self.assertEqual(loading, sorted(loading))
        for row in rows:  # their product does not depend on the resistance
            self.assertAlmostEqual(v(row["power"]) * v(row["loading_error_at_the_link"]), power[0] * loading[0], places=9)
        large = lab.analyse(divider_top=20e6, tolerance=0.001)["divider"]
        base = lab.analyse()["divider"]
        self.assertAlmostEqual(v(large["power"]) * 10.0, v(base["power"]))
        self.assertAlmostEqual(v(large["loading_error_at_the_link"]), 10.0 * v(base["loading_error_at_the_link"]))
        self.assertAlmostEqual(v(large["ratio_error_worst_case"]) * 10.0, v(base["ratio_error_worst_case"]))
        self.assertEqual(v(lab.analyse(tolerance=0.0)["divider"]["ratio_error_worst_case"]), 0.0)

    def test_hall_and_transformer_trends(self):
        base = lab.analyse()
        fast = lab.analyse(hall_bandwidth=200e3, hall_offset=0.0)
        self.assertLess(v(fast["hall"]["phase_lost_at_crossover"]), v(base["hall"]["phase_lost_at_crossover"]))
        self.assertEqual(v(fast["hall"]["dc_current_in_the_output"]), 0.0)
        heavy = lab.analyse(ct_burden=20.0)["current_transformer"]
        self.assertAlmostEqual(v(heavy["high_pass_corner"]), 2.0 * v(base["current_transformer"]["high_pass_corner"]))
        self.assertLess(v(heavy["saturation"]["time_to_saturation"]), v(base["current_transformer"]["saturation"]["time_to_saturation"]))
        self.assertAlmostEqual(v(lab.analyse(adc_bits=16)["adc"]["voltage_per_count"]) * 16.0, v(base["adc"]["voltage_per_count"]))


class OneDesign(unittest.TestCase):
    def test_the_signals_are_those_of_the_other_labs(self):
        s = lab.analyse()["signals"]
        op = core.OperatingPoint()
        metrics = core.phase_current_metrics(core.solve(op))
        switched = currents_lab.analyse(run_ngspice=False)["switched_model"]
        self.assertEqual(v(s["phase_current_rms"]), v(switched["phase_current_rms"]))
        self.assertEqual(v(s["phase_current_peak"]), v(switched["phase_current_peak"]))
        self.assertEqual(v(s["phase_current_ripple_peak"]), metrics["ripple_peak"])
        self.assertEqual((v(s["dc_link_voltage"]), v(s["switching_frequency"]), v(s["rated_power"])), (op.v_dc, op.f_sw, op.power))
        self.assertEqual(v(s["phase_current_fundamental_peak"]), op.current_peak)
        loop = loop_lab.analyse()
        self.assertEqual(v(s["current_loop_crossover"]), v(loop["margins"]["gain_crossover"]))
        self.assertEqual(v(s["current_loop_phase_margin"]), v(loop["margins"]["phase_margin"]))
        self.assertEqual(v(s["current_loop_sampling_period"]), op.t_sw)
        drive = high_side.analyse()
        self.assertEqual(v(s["switch_node_steepest_dv_dt"]), v(drive["switch_node"]["steepest_dv_dt"]))
        common = lab.analyse()["shunt"]["common_mode"]
        self.assertEqual(v(common["current_through_the_barrier_at_an_edge"]), v(drive["isolated"]["common_mode_current_signal_isolator"]))
        cell = cell_lab.analyse(simulate=False)["buck"]
        self.assertEqual((v(s["buck_inductor_current"]), v(s["buck_inductor_ripple"])), (v(cell["inductor_current"]), v(cell["inductor_ripple"])))
        # The slope of the phase current never exceeds what the largest inductor voltage of the model allows.
        self.assertLess(v(s["phase_current_largest_slope"]), (2.0 * op.v_dc / 3.0 + op.source_peak) / op.l_phase)
        # The sampling delay of the loop costs what the loop lesson's estimate says: 90 degrees less its margin estimate.
        self.assertAlmostEqual(v(lab.analyse()["hall"]["phase_the_sampling_delay_costs"]),
                               (90.0 - v(loop["margins"]["phase_margin_delay_estimate"])) * v(s["current_loop_crossover"]) / v(loop["inputs"]["crossover_target"]), places=9)


class InvalidInputsAndCommandLine(unittest.TestCase):
    def test_invalid_inputs(self):
        for kwargs in ({"shunt_resistance": 0.0}, {"shunt_resistance": float("nan")}, {"shunt_inductance": -1e-9}, {"ct_turns": 0.5},
                       {"ct_burden": 0.0}, {"hall_offset": -0.1}, {"hall_offset": 1.0}, {"hall_bandwidth": float("inf")},
                       {"divider_top": -1.0}, {"tolerance": 1.5}, {"adc_bits": 4}, {"adc_bits": 12.5}, {"adc_bits": True},
                       {"shunt_resistance": 1.0}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)

    def test_command_line(self):
        result = lesson_checks.lab_runs_and_refuses(self, SCRIPT, ["--shunt-resistance", "-1"])
        self.assertAlmostEqual(v(result["shunt"]["corner_frequency"]), 31830.99, delta=0.01)
        changed = lesson_checks.run_cli(SCRIPT, "--shunt-resistance", "0.5e-3")
        self.assertEqual(changed.returncode, 0, changed.stderr)
        self.assertIn('"corner_frequency"', changed.stdout)

    def test_deterministic(self):
        self.assertEqual(lab.analyse(), lab.analyse())


if __name__ == "__main__":
    unittest.main()
