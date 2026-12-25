"""Tests of the labs of the module "Signals and feedback": default values, independent recomputation, trends, limiting
cases, invalid inputs and the command line."""
import cmath
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/foundations"))

import feedback_margins as loop_lab  # noqa: E402
import transfer_functions as tf_lab  # noqa: E402

SCRIPTS = {
    "labs/foundations/transfer_functions.py": ["--duty", "1"],
    "labs/foundations/feedback_margins.py": ["--delay", "0"],
}


def v(quantity: dict) -> float:
    return quantity["value"]


def run_cli(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(ROOT / script), *args], capture_output=True, text=True, timeout=180)


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


class TransferFunctions(unittest.TestCase):
    def test_default_values(self):
        d = tf_lab.analyse()
        one, two = d["one_pole"], d["two_poles"]
        self.assertAlmostEqual(v(one["time_constant"]), 4.8 * 100e-6)
        self.assertAlmostEqual(v(one["corner_frequency"]), 1.0 / (2.0 * math.pi * 4.8e-4))
        self.assertAlmostEqual(v(one["pole"]), -1.0 / 4.8e-4)
        self.assertAlmostEqual(v(one["at_the_corner"]["gain"]), math.sqrt(0.5))
        self.assertAlmostEqual(v(one["at_the_corner"]["phase"]), -45.0)
        self.assertAlmostEqual(v(one["delay_at_the_corner"]), v(one["period_at_the_corner"]) / 8.0)
        self.assertAlmostEqual(v(two["resonant_frequency"]), 1.0 / (2.0 * math.pi * math.sqrt(150e-6 * 100e-6)))
        self.assertAlmostEqual(v(two["quality_factor"]), 4.8 / math.sqrt(1.5))
        self.assertAlmostEqual(v(two["characteristic_impedance"]), math.sqrt(1.5))
        self.assertAlmostEqual(v(two["at_the_resonant_frequency"]["gain"]), v(two["quality_factor"]))
        self.assertAlmostEqual(v(two["at_the_resonant_frequency"]["phase"]), -90.0)
        self.assertAlmostEqual(v(d["zero"]["frequency"]), 1.0 / (2.0 * math.pi * 0.02 * 100e-6))
        self.assertAlmostEqual(v(d["switching"]["fundamental_peak"]), 48.0 / math.pi)
        self.assertEqual(d["validation_status"], "analytical-example")
        self.assertTrue(no_nan(d))

    def test_the_gain_at_the_switching_frequency_is_what_complex_arithmetic_gives(self):
        d = tf_lab.analyse()
        s = 2j * math.pi * 100e3
        load = 1.0 / (1.0 / 4.8 + s * 100e-6)  # the capacitor in parallel with the load
        plain = load / (s * 150e-6 + load)
        self.assertAlmostEqual(v(d["switching"]["without_series_resistance"]["gain_db"]), 20.0 * math.log10(abs(plain)), places=9)
        self.assertAlmostEqual(v(d["switching"]["without_series_resistance"]["residual_peak"]), 48.0 / math.pi * abs(plain), places=12)
        branch = 1.0 / (1.0 / 4.8 + 1.0 / (0.02 + 1.0 / (s * 100e-6)))  # with the series resistance in the capacitor branch
        real = branch / (s * 150e-6 + branch)
        self.assertAlmostEqual(v(d["switching"]["with_series_resistance"]["gain_db"]), 20.0 * math.log10(abs(real)), places=9)
        self.assertAlmostEqual(v(d["switching"]["with_series_resistance"]["phase"]), math.degrees(cmath.phase(real)), places=9)
        at = d["zero"]["at_the_switching_frequency"]
        self.assertAlmostEqual(v(at["zero_factor_db"]) + v(at["pole_factor_db"]), v(at["product_db"]), places=9)
        self.assertAlmostEqual(v(at["zero_factor_phase"]) + v(at["pole_factor_phase"]), v(at["product_phase"]), places=9)

    def test_the_circuits_stepped_in_time_agree_with_the_transfer_functions(self):
        for name, row in tf_lab.analyse()["time_domain"].items():
            if name == "method":
                continue
            self.assertAlmostEqual(v(row["amplitude_ratio_stepped"]) / v(row["amplitude_ratio_formula"]), 1.0, places=5, msg=name)
            self.assertAlmostEqual(v(row["phase_stepped"]), v(row["phase_formula"]), places=4, msg=name)
        # An independent run of the stepping, at a frequency the lab does not use.
        amplitude, phase, samples = tf_lab.stepped_response(*tf_lab.lc_circuit(150e-6, 100e-6, 4.8, 0.02), 5000.0)
        h = tf_lab.h_lc(5000.0, 150e-6, 100e-6, 4.8, 0.02)
        self.assertAlmostEqual(amplitude, abs(h), places=7)
        self.assertAlmostEqual(phase, math.degrees(cmath.phase(h)), places=5)
        self.assertEqual(len(samples), tf_lab.STEPS_PER_PERIOD)

    def test_decibels_and_asymptotes(self):
        d = tf_lab.analyse()
        table = {row["ratio"]: v(row["decibels"]) for row in d["decibels"]}
        self.assertAlmostEqual(table["10"], 20.0)
        self.assertAlmostEqual(table["100"], 40.0)
        self.assertAlmostEqual(table["2"], 6.0206, places=4)
        self.assertAlmostEqual(table["1/sqrt(2)"], -3.0103, places=4)
        self.assertAlmostEqual(table["2"] + table["1/2"], 0.0)
        errors = d["one_pole"]["largest_error_of_the_asymptotes"]
        self.assertAlmostEqual(v(errors["magnitude"]), 10.0 * math.log10(2.0), places=9)
        self.assertAlmostEqual(v(errors["phase"]), math.degrees(math.atan(0.1)), places=9)
        self.assertEqual(tf_lab.asymptote_db(10.0, 100.0), 0.0)
        self.assertAlmostEqual(tf_lab.asymptote_db(1000.0, 100.0), -20.0)
        self.assertAlmostEqual(tf_lab.asymptote_phase(100.0, 100.0), -45.0)
        self.assertEqual((tf_lab.asymptote_phase(5.0, 100.0), tf_lab.asymptote_phase(5000.0, 100.0)), (0.0, -90.0))

    def test_slopes_and_limits(self):
        d = tf_lab.analyse()
        self.assertAlmostEqual(v(d["one_pole"]["slope_far_above_the_corner"]), -20.0, places=2)
        self.assertAlmostEqual(v(d["two_poles"]["slope_far_above_the_resonance"]), -40.0, places=2)
        self.assertAlmostEqual(v(d["zero"]["slope_far_above_the_zero"]), -20.0, places=2)
        self.assertAlmostEqual(v(d["two_poles"]["phase_far_above_the_resonance"]), -180.0, delta=0.1)
        self.assertAlmostEqual(v(d["zero"]["phase_far_above_the_zero"]), -90.0, delta=0.1)
        self.assertAlmostEqual(abs(tf_lab.h_lc(0.1, 150e-6, 100e-6, 4.8, 0.02)), 1.0, places=6)
        # A series resistance that is far too small to matter leaves the ideal filter.
        tiny = tf_lab.analyse(esr=1e-9)["switching"]
        self.assertAlmostEqual(v(tiny["with_series_resistance"]["gain_db"]), v(tiny["without_series_resistance"]["gain_db"]), places=4)

    def test_trends(self):
        base, double = tf_lab.analyse(), tf_lab.analyse(r=9.6)
        self.assertAlmostEqual(v(double["one_pole"]["corner_frequency"]), v(base["one_pole"]["corner_frequency"]) / 2.0)
        self.assertAlmostEqual(v(double["two_poles"]["quality_factor"]), 2.0 * v(base["two_poles"]["quality_factor"]))
        self.assertAlmostEqual(v(double["two_poles"]["resonant_frequency"]), v(base["two_poles"]["resonant_frequency"]))
        self.assertGreater(v(double["two_poles"]["peak"]["gain_db"]), v(base["two_poles"]["peak"]["gain_db"]))
        self.assertGreater(v(tf_lab.analyse(esr=0.05)["switching"]["with_series_resistance"]["residual_peak"]),
                           v(base["switching"]["with_series_resistance"]["residual_peak"]))
        rows = base["against_resistance"]
        self.assertEqual([v(row["resistance"]) for row in rows], list(tf_lab.RESISTANCES))
        self.assertTrue(all(v(a["corner_frequency"]) > v(b["corner_frequency"]) for a, b in zip(rows, rows[1:])))
        loads = base["against_load"]
        self.assertEqual([v(row["load"]) for row in loads], list(tf_lab.LOADS))
        self.assertTrue(all(v(a["quality_factor"]) < v(b["quality_factor"]) for a, b in zip(loads, loads[1:])))
        # A heavily damped filter has no peak: its gain never rises above one.
        self.assertEqual((v(loads[0]["peak_db"]), v(loads[0]["peak_frequency"])), (0.0, 0.0))
        self.assertLess(v(loads[0]["quality_factor"]), math.sqrt(0.5))
        self.assertAlmostEqual(v(loads[3]["peak_db"]), v(base["two_poles"]["peak"]["gain_db"]))
        self.assertAlmostEqual(v(loads[3]["gain_at_the_resonant_frequency_db"]), v(base["two_poles"]["at_the_resonant_frequency"]["gain_db"]))
        self.assertLess(v(loads[0]["gain_at_the_resonant_frequency_db"]), 0.0)

    def test_invalid_inputs(self):
        for kwargs in ({"r": 0.0}, {"c": -1e-6}, {"l": float("nan")}, {"esr": 0.0}, {"v_in": float("inf")}, {"duty": 0.0}, {"duty": 1.0}, {"f_sw": -1.0}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                tf_lab.analyse(**kwargs)


class FeedbackMargins(unittest.TestCase):
    def test_default_values(self):
        d = loop_lab.analyse()
        loop = d["loop"]
        w_c = v(loop["crossover_angular_frequency"])
        self.assertAlmostEqual(abs(loop_lab.loop_gain(w_c, 20e3, 100e3, 15e-6)), 1.0, places=9)
        self.assertAlmostEqual(v(loop["crossover_frequency"]), w_c / (2.0 * math.pi))
        closed_form = -90.0 - math.degrees(math.atan(w_c / 100e3)) - math.degrees(w_c * 15e-6)
        self.assertAlmostEqual(v(loop["phase_at_crossover"]), closed_form, places=9)
        self.assertAlmostEqual(v(loop["phase_margin"]), 180.0 + closed_form, places=9)
        self.assertAlmostEqual(sum(v(part) for part in loop["phase_parts"].values()), closed_form, places=9)
        self.assertAlmostEqual(v(loop["phase_margin"]), 62.03, places=2)
        w_180 = v(loop["angular_frequency_of_minus_180_degrees"])
        t = loop_lab.loop_gain(w_180, 20e3, 100e3, 15e-6)
        self.assertAlmostEqual(t.imag, 0.0, places=9)
        self.assertLess(t.real, 0.0)
        self.assertAlmostEqual(v(loop["gain_margin"]), -20.0 * math.log10(abs(t)), places=9)
        self.assertAlmostEqual(v(loop["gain_margin_as_a_factor"]) * abs(t), 1.0)
        self.assertAlmostEqual(v(loop["critical_integrator_gain"]), 20e3 / abs(t))
        self.assertTrue(loop["stable"])
        self.assertEqual(d["validation_status"], "numerical-simulation")
        self.assertTrue(no_nan(d))

    def test_feedback_makes_the_error_small(self):
        d = loop_lab.analyse()["feedback"]
        for row in d["error_against_loop_gain"]:
            self.assertAlmostEqual(v(row["error"]) + v(row["closed_loop_gain"]), 1.0)
            self.assertAlmostEqual(v(row["error"]), 1.0 / (1.0 + v(row["loop_gain"])))
        amplifier = d["amplifier"]
        self.assertAlmostEqual(v(amplifier["loop_gain"]), 1e4)
        self.assertAlmostEqual(v(amplifier["closed_loop_gain"]), 1e5 / 10001.0)
        self.assertAlmostEqual(v(amplifier["closed_loop_gain"]), v(amplifier["wanted_gain"]) * (1.0 - v(amplifier["shortfall"])))
        # Half the amplifier gain moves the closed-loop gain by one part in ten thousand.
        self.assertLess(v(amplifier["closed_loop_gain"]) - v(amplifier["closed_loop_gain_with_half_the_amplifier_gain"]), 0.0011)
        sine = loop_lab.analyse()["loop"]["sine_of_50_hz"]
        self.assertAlmostEqual(v(sine["loop_gain"]), 20e3 / (100.0 * math.pi), places=1)
        self.assertAlmostEqual(v(sine["error"]), abs(1.0 / (1.0 + loop_lab.loop_gain(100.0 * math.pi, 20e3, 100e3, 15e-6))))

    def test_twice_the_delay_costs_the_phase_of_the_delay_once_more(self):
        d = loop_lab.analyse()
        loop, double = d["loop"], d["double_delay"]
        self.assertAlmostEqual(v(double["crossover_frequency"]), v(loop["crossover_frequency"]))
        self.assertAlmostEqual(v(loop["phase_margin"]) - v(double["phase_margin"]), -v(loop["phase_parts"]["delay"]), places=9)
        self.assertGreater(v(double["overshoot"]), v(d["step"]["overshoot"]))
        self.assertLess(v(double["gain_margin"]), v(loop["gain_margin"]))

    def test_more_gain_means_less_margin_and_more_overshoot(self):
        d = loop_lab.analyse()
        rows = d["against_gain"]
        self.assertEqual([v(row["integrator_gain"]) for row in rows], list(loop_lab.GAINS))
        for a, b in zip(rows, rows[1:]):
            self.assertGreater(v(b["crossover_frequency"]), v(a["crossover_frequency"]))
            self.assertLess(v(b["phase_margin"]), v(a["phase_margin"]))
            self.assertLess(v(b["gain_margin"]), v(a["gain_margin"]))
            self.assertGreaterEqual(v(b["overshoot"]), v(a["overshoot"]))
        # The gain margin in decibels falls exactly by the decibels of the gain that was added.
        self.assertAlmostEqual(v(rows[0]["gain_margin"]) - v(rows[2]["gain_margin"]), 20.0 * math.log10(2.0), places=9)
        self.assertAlmostEqual(v(rows[2]["phase_margin"]), v(d["loop"]["phase_margin"]))
        self.assertAlmostEqual(v(rows[2]["overshoot"]), v(d["step"]["overshoot"]))
        self.assertEqual(v(rows[0]["overshoot"]), 0.0)
        # Every step response of the list has settled at the reference by the end of the window.
        self.assertTrue(all(abs(v(row["value_at_the_end_of_the_window"]) - 1.0) < 1e-3 for row in rows))
        self.assertAlmostEqual(v(d["step"]["curve"][-1]["output"]), 1.0, places=6)

    def test_the_gain_margin_is_where_the_stepped_loop_starts_to_oscillate(self):
        d = loop_lab.analyse()
        check = d["checks"]["at_the_gain_margin"]
        self.assertAlmostEqual(v(check["ratio_of_late_peaks"]), 1.0, delta=0.02)
        self.assertAlmostEqual(v(check["period_stepped"]), v(check["period_of_the_frequency_of_minus_180_degrees"]), delta=1e-6)
        critical = v(d["loop"]["critical_integrator_gain"])
        window = 40.0 * v(check["period_stepped"])
        for factor, grows in ((0.9, False), (1.1, True)):
            _, samples = loop_lab.step_response(factor * critical, 100e3, 15e-6, window)
            early = max(abs(y - 1.0) for y in samples[len(samples) // 4:len(samples) // 2])
            late = max(abs(y - 1.0) for y in samples[3 * len(samples) // 4:])
            self.assertEqual(late > early, grows, f"gain at {factor} of the critical value")
        self.assertFalse(loop_lab.analyse(w_i=90e3)["loop"]["stable"])

    def test_without_delay_the_loop_is_the_second_order_system(self):
        check = loop_lab.analyse()["checks"]["without_delay"]
        self.assertLess(v(check["largest_difference_from_the_analytic_response"]), 1e-4)
        zeta = 0.5 / math.sqrt(5.0)
        self.assertAlmostEqual(v(check["overshoot_at_five_times_the_pole_analytic"]), math.exp(-math.pi * zeta / math.sqrt(1.0 - zeta ** 2)))
        self.assertAlmostEqual(v(check["overshoot_at_five_times_the_pole_stepped"]), v(check["overshoot_at_five_times_the_pole_analytic"]), places=4)
        # At w_i = w_p / 4 the two poles of the closed loop coincide: the response is the critically damped one.
        dt, samples = loop_lab.step_response(25e3, 100e3, 0.0, 4e-4)
        for k in range(0, len(samples), 200):
            t = k * dt
            self.assertAlmostEqual(samples[k], 1.0 - (1.0 + 50e3 * t) * math.exp(-50e3 * t), places=4)
            self.assertAlmostEqual(loop_lab.second_order(t, 25e3, 100e3), 1.0 - (1.0 + 50e3 * t) * math.exp(-50e3 * t), places=9)

    def test_invalid_inputs(self):
        for kwargs in ({"w_i": 0.0}, {"w_p": -1.0}, {"t_d": 0.0}, {"t_d": float("nan")}, {"a_ol": 0.0}, {"beta": 0.0}, {"beta": 1.5},
                       {"t_d": 1e-12}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                loop_lab.analyse(**kwargs)


class CommandLine(unittest.TestCase):
    def test_every_lab_prints_json_and_refuses_invalid_input(self):
        for script, bad in SCRIPTS.items():
            result = run_cli(script)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertIn("model", data)
            self.assertIn("not a measurement", " ".join(data["limitations"]))
            self.assertTrue(no_nan(data))
            failed = run_cli(script, *bad)
            self.assertEqual(failed.returncode, 2, script)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)
            self.assertEqual(failed.stdout, "")

    def test_the_command_line_takes_the_inputs(self):
        data = json.loads(run_cli("labs/foundations/transfer_functions.py", "--resistance", "9.6").stdout)
        self.assertAlmostEqual(v(data["one_pole"]["time_constant"]), 9.6e-4)
        data = json.loads(run_cli("labs/foundations/feedback_margins.py", "--delay", "30e-6").stdout)
        self.assertAlmostEqual(v(data["loop"]["phase_margin"]), v(loop_lab.analyse()["double_delay"]["phase_margin"]))


if __name__ == "__main__":
    unittest.main()
