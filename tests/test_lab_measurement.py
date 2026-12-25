"""Tests of the lab of the lesson on measuring voltage, current and time: default values, independent recomputation,
agreement with the lab of the lesson on periodic waveforms, trends, limiting cases, invalid inputs and the command line."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lesson_checks import lab_runs_and_refuses, no_nan, v  # noqa: E402

import measurement_basics as lab  # noqa: E402
import periodic_waveforms  # noqa: E402

SCRIPT = "labs/foundations/measurement_basics.py"


class DefaultValues(unittest.TestCase):
    def setUp(self):
        self.d = lab.analyse()

    def test_the_result_is_complete_and_finite(self):
        self.assertTrue(no_nan(self.d))
        self.assertEqual(self.d["validation_status"], "analytical-example")
        self.assertIn("not a measurement", self.d["limitations"][0])

    def test_three_instruments_three_numbers(self):
        r = self.d["readings"]
        self.assertAlmostEqual(v(r["dc_voltmeter"]), 12.0)
        self.assertAlmostEqual(v(r["true_rms_meter_with_the_dc_part"]), 24.0 / math.sqrt(2.0))
        self.assertAlmostEqual(v(r["true_rms_meter_on_its_ac_range"]), 12.0)
        self.assertAlmostEqual(v(r["oscilloscope"]["period"]), 10e-6)

    def test_the_readings_are_those_of_the_lesson_on_periodic_waveforms(self):
        other = periodic_waveforms.analyse()
        r = self.d["readings"]
        self.assertAlmostEqual(v(r["dc_voltmeter"]), v(other["rectangle"]["average"]))
        self.assertAlmostEqual(v(r["true_rms_meter_with_the_dc_part"]), v(other["rectangle"]["rms"]))
        self.assertAlmostEqual(v(r["true_rms_meter_on_its_ac_range"]), v(other["rectangle"]["rms_of_the_alternating_part"]))
        meters = {row["name"]: row for row in self.d["average_responding"]["waveforms"]}
        self.assertAlmostEqual(v(meters["triangle"]["true_rms_of_the_alternating_part"]), v(other["current"]["ripple_rms"]))
        self.assertAlmostEqual(v(meters["sine"]["average_of_the_magnitude"]), v(other["sine"]["average_of_the_magnitude"]))
        self.assertAlmostEqual(v(meters["triangle"]["crest_factor"]), v(other["crest"]["triangle_around_zero"]), places=2)

    def test_loading(self):
        high, low = self.d["loading"]
        self.assertAlmostEqual(v(high["voltage_without_the_meter"]), 12.0)
        self.assertAlmostEqual(v(high["voltage_with_the_meter"]), 24.0 * (10.0 / 11.0) / (1.0 + 10.0 / 11.0))
        self.assertAlmostEqual(v(high["error"]), -1.0 / 21.0)
        self.assertAlmostEqual(v(high["resistance_seen_by_the_meter"]), 500e3)
        self.assertAlmostEqual(v(low["error"]), -500.0 / (10e6 + 500.0))

    def test_shunt(self):
        s = self.d["shunt"]
        self.assertAlmostEqual(v(s["voltage_drop"]), 0.025)
        self.assertAlmostEqual(v(s["dissipation"]), 0.0625)

    def test_average_responding_meter(self):
        a = self.d["average_responding"]
        self.assertAlmostEqual(v(a["form_factor_of_a_sine"]), math.pi / (2.0 * math.sqrt(2.0)))
        sine, square, triangle = a["waveforms"]
        self.assertAlmostEqual(v(sine["error"]), 0.0, places=12)
        self.assertAlmostEqual(v(sine["shown"]), 230.0)
        self.assertAlmostEqual(v(square["shown"]), 12.0 * v(a["form_factor_of_a_sine"]))
        self.assertAlmostEqual(v(square["error"]), v(a["form_factor_of_a_sine"]) - 1.0)
        self.assertAlmostEqual(v(triangle["true_rms_of_the_alternating_part"]), 0.4 / (2.0 * math.sqrt(3.0)))
        self.assertAlmostEqual(v(triangle["shown"]), 0.1 * v(a["form_factor_of_a_sine"]))
        self.assertAlmostEqual(v(triangle["error"]), math.sqrt(3.0) * math.pi / (4.0 * math.sqrt(2.0)) - 1.0)
        self.assertAlmostEqual(v(square["crest_factor"]), 1.0)

    def test_oscilloscope(self):
        o = self.d["oscilloscope"]
        self.assertAlmostEqual(v(o["time_per_division"]), 2e-6)
        self.assertAlmostEqual(v(o["divisions_from_bottom_to_top_of_the_waveform"]), 4.8)
        self.assertAlmostEqual(v(o["divisions_from_one_rising_edge_to_the_next"]), 5.0)
        self.assertAlmostEqual(v(o["period_read"]), 10e-6)
        self.assertAlmostEqual(v(o["amplitude_read"]), 24.0)
        self.assertAlmostEqual(v(o["frequency_read"]), 100e3)
        self.assertAlmostEqual(v(o["time_shown"]), 20e-6)

    def test_sampling(self):
        s = self.d["sampling"]
        rows = s["against_sample_rate"]
        self.assertEqual([v(r["samples_per_period"]) for r in rows], [1.1, 1.25, 1.5, 2.5, 5.0, 10.0, 20.0])
        for row, apparent in zip(rows, (10e3, 25e3, 50e3, 100e3, 100e3, 100e3, 100e3)):
            self.assertAlmostEqual(v(row["apparent_frequency"]), apparent, places=3)
            self.assertEqual(row["frequency_is_shown_right"], v(row["samples_per_period"]) > 2.0)
            self.assertAlmostEqual(v(row["sample_rate"]), v(row["samples_per_period"]) * 100e3, places=3)
            # The samples lie on the signal, and within the window.
            for sample in row["samples"]:
                self.assertAlmostEqual(v(sample["value"]), math.sin(2 * math.pi * 100e3 * v(sample["time"])), places=9)
                self.assertLessEqual(v(sample["time"]), v(s["window"]) + 1e-12)
        self.assertEqual([len(r["samples"]) for r in rows], [12, 13, 16, 26, 51, 101, 201])
        self.assertAlmostEqual(v(s["least_sample_rate_for_the_frequency"]), 200e3)

    def test_bandwidth_and_rise_time(self):
        b = self.d["bandwidth"]
        self.assertAlmostEqual(v(b["rise_time_times_bandwidth"]), math.log(9.0) / (2.0 * math.pi))
        self.assertAlmostEqual(v(b["rise_time_times_bandwidth"]), 0.35, places=2)
        self.assertAlmostEqual(v(b["gain_for_a_sine_at_the_bandwidth"]), 1.0 / math.sqrt(2.0))
        slow, fast = b["instruments"]
        for instrument, bandwidth in ((slow, 20e6), (fast, 200e6)):
            tau = 1.0 / (2.0 * math.pi * bandwidth)
            self.assertAlmostEqual(v(instrument["own_rise_time"]), tau * math.log(9.0))
            self.assertAlmostEqual(v(instrument["rise_time_found_by_stepping"]) / v(instrument["own_rise_time"]), 1.0, places=5)
            self.assertAlmostEqual(v(instrument["shown_rise_time_by_the_root_sum_of_squares"]),
                                   math.hypot(10e-9, v(instrument["own_rise_time"])))
            # The rule is an approximation: it agrees with the straight ramp within a few percent, not exactly.
            self.assertAlmostEqual(v(instrument["rule_over_ramp"]), 1.0, delta=0.03)
            self.assertNotAlmostEqual(v(instrument["rule_over_ramp"]), 1.0, places=3)
            self.assertAlmostEqual(v(instrument["curve"][-1]["shown"]), 1.0, delta=0.01)
        self.assertGreater(v(slow["shown_rise_time_of_the_straight_ramp"]), 2.0 * 10e-9)
        self.assertLess(v(fast["shown_rise_time_of_the_straight_ramp"]), 1.02 * 10e-9)

    def test_the_ramp_response_is_checked_independently(self):
        # Euler steps of tau dy/dt = u - y against the closed form the lab uses.
        tau, ramp = 8e-9, 12.5e-9
        y, dt = 0.0, 1e-12
        for k in range(40000):
            y += dt / tau * (min(k * dt / ramp, 1.0) - y)
            if k % 8000 == 7999:
                self.assertAlmostEqual(y, lab.ramp_response((k + 1) * dt, tau, ramp), places=3)


class TrendsAndLimits(unittest.TestCase):
    def test_a_better_meter_loads_less(self):
        errors = [abs(v(lab.analyse(meter_resistance=r)["loading"][0]["error"])) for r in (1e6, 10e6, 100e6, 1e12)]
        self.assertEqual(errors, sorted(errors, reverse=True))
        self.assertAlmostEqual(errors[0], 1.0 / 3.0)
        self.assertLess(errors[-1], 1e-6)

    def test_a_larger_shunt_gives_more_signal_and_more_heat(self):
        small, large = lab.analyse(shunt_resistance=1e-3, current=50.0)["shunt"], lab.analyse(shunt_resistance=10e-3, current=50.0)["shunt"]
        self.assertAlmostEqual(v(small["voltage_drop"]), 0.05)
        self.assertAlmostEqual(v(small["dissipation"]), 2.5)
        self.assertAlmostEqual(v(large["dissipation"]), 10 * v(small["dissipation"]))

    def test_the_meter_error_depends_on_the_duty_cycle(self):
        # At a duty cycle of 0.25 the average-responding meter reads the alternating part of the rectangle too low.
        quarter = lab.analyse(duty=0.25)["average_responding"]["waveforms"][1]
        self.assertAlmostEqual(v(quarter["true_rms_of_the_alternating_part"]), 24.0 * math.sqrt(0.25 * 0.75))
        self.assertAlmostEqual(v(quarter["shown"]), lab.FORM_FACTOR * 2 * 24.0 * 0.25 * 0.75)
        self.assertLess(v(quarter["error"]), 0.0)
        self.assertGreater(v(lab.analyse()["average_responding"]["waveforms"][1]["error"]), 0.0)
        self.assertAlmostEqual(v(lab.analyse(duty=0.25)["readings"]["dc_voltmeter"]), 6.0)
        self.assertAlmostEqual(v(lab.analyse(duty=0.25)["readings"]["true_rms_meter_with_the_dc_part"]), 12.0)

    def test_other_frequencies_and_edges(self):
        d = lab.analyse(frequency=50.0, edge=1e-6, duty=0.3)
        self.assertTrue(no_nan(d))
        self.assertAlmostEqual(v(d["sampling"]["against_sample_rate"][1]["apparent_frequency"]), 12.5)
        slow = d["bandwidth"]["instruments"][0]
        # An edge far slower than the instrument is shown as it is.
        self.assertAlmostEqual(v(slow["shown_rise_time_of_the_straight_ramp"]) / 1e-6, 1.0, places=3)
        self.assertAlmostEqual(v(slow["error_of_the_shown_rise_time"]), 0.0, places=3)


class InvalidInputs(unittest.TestCase):
    def test_non_positive_and_non_finite_values(self):
        for kwargs in ({"high": 0.0}, {"duty": 0.0}, {"duty": 1.0}, {"frequency": -1.0}, {"meter_resistance": float("nan")},
                       {"shunt_resistance": 0.0}, {"current": float("inf")}, {"ripple": -0.1}, {"sine_rms": 0.0}, {"edge": 0.0}, {"high": True}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)


class CommandLine(unittest.TestCase):
    def test_the_lab_runs_and_refuses_a_bad_input(self):
        result = lab_runs_and_refuses(self, SCRIPT, ["--duty", "1.5"])
        self.assertEqual(result["model"], lab.MODEL)
        self.assertEqual(len(result["sampling"]["against_sample_rate"]), 7)


if __name__ == "__main__":
    unittest.main()
