"""Tests of the lab on averaging and the small-signal model of the buck converter: default values, an independent
recomputation, trends, limiting cases, agreement with the other labs of the running design, invalid inputs and the
command line."""
import cmath
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT / "labs/power-electronics"
sys.path.insert(0, str(LABS))

import control_averaging as lab  # noqa: E402
import control_core as core  # noqa: E402
import switching_cell as cell_lab  # noqa: E402


def v(quantity: dict) -> float:
    return quantity["value"]


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(LABS / "control_averaging.py"), *args], capture_output=True, text=True, timeout=180)


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


class DefaultValues(unittest.TestCase):
    def setUp(self):
        self.result = lab.default()

    def test_operating_point_and_corners(self):
        r = self.result
        self.assertEqual(r["model"], lab.MODEL)
        self.assertEqual(r["validation_status"], "numerical-simulation")
        self.assertAlmostEqual(v(r["operating_point"]["output_voltage"]), 12.0)
        self.assertAlmostEqual(v(r["operating_point"]["load_current"]), 2.5)
        self.assertAlmostEqual(v(r["operating_point"]["power"]), 30.0)
        c = r["corners"]
        self.assertAlmostEqual(v(c["low_frequency_gain"]), 24.0)
        self.assertAlmostEqual(v(c["resonance"]), 1292.8, delta=0.05)
        self.assertAlmostEqual(v(c["quality"]), 3.396, delta=0.0005)
        self.assertAlmostEqual(v(c["esr_zero"]), 31831.0, delta=0.5)
        self.assertAlmostEqual(v(c["peak_above_low_frequency_gain"]), 10.72, delta=0.005)
        self.assertTrue(no_nan(r))
        self.assertTrue(r["assumptions"] and r["limitations"] and r["assumed"])

    def test_the_corners_recomputed_by_hand(self):
        # Without the lab's code path: w0 = 1 / sqrt(L C (1 + r/R)), Q = 1 / (w0 (L/R + r C)), w_z = 1 / (r C).
        L, C, R, r = 150e-6, 100e-6, 4.8, 0.05
        w0 = 1.0 / math.sqrt(L * C * (1.0 + r / R))
        c = self.result["corners"]
        self.assertAlmostEqual(v(c["resonance"]), w0 / (2.0 * math.pi), places=6)
        self.assertAlmostEqual(v(c["quality"]), 1.0 / (w0 * (L / R + r * C)), places=9)
        self.assertAlmostEqual(v(c["esr_zero"]), 1.0 / (2.0 * math.pi * r * C), places=6)
        self.assertAlmostEqual(v(c["quality_from_load_alone"]), R / math.sqrt(L / C), places=9)
        # The series resistance damps: Q is below what the load alone would give, and the peak is close to Q in dB.
        self.assertLess(v(c["quality"]), v(c["quality_from_load_alone"]))
        self.assertAlmostEqual(v(c["peak_above_low_frequency_gain"]), v(c["quality_in_db"]), delta=0.2)
        self.assertLess(v(c["peak_frequency"]), v(c["resonance"]))

    def test_the_transfer_function_is_the_impedance_divider_written_out(self):
        # G_vd = V_in Z / (s L + Z), Z = (r + 1/(sC)) parallel R, written here without control_core.
        L, C, R, r, V = 150e-6, 100e-6, 4.8, 0.05, 24.0
        for row in self.result["model_rows"]:
            s = 2j * math.pi * v(row["frequency"])
            zc = r + 1.0 / (s * C)
            z = zc * R / (zc + R)
            g = V * z / (s * L + z)
            self.assertAlmostEqual(v(row["magnitude"]), 20.0 * math.log10(abs(g)), places=9)
            self.assertAlmostEqual((v(row["phase"]) - math.degrees(cmath.phase(g)) + 180.0) % 360.0, 180.0, places=7)
        # At the resonance the phase has fallen by nearly a quarter turn; far above it the zero brings it back.
        rows = {round(v(r["frequency"])): r for r in self.result["model_rows"]}
        self.assertAlmostEqual(v(rows[1293]["phase"]), -90.0, delta=3.0)
        self.assertGreater(v(rows[50000]["phase"]), v(rows[3000]["phase"]))

    def test_state_equations_divider_and_factored_form_agree(self):
        plant = core.Plant()
        for f in (1.0, 37.0, 1292.78, 4000.0, 31830.0, 2.0e5):
            s = 2j * math.pi * f
            self.assertAlmostEqual(abs(lab.state_space_control_to_output(plant, s) / plant.control_to_output(s) - 1.0), 0.0, places=11)
            self.assertAlmostEqual(abs(plant.factored_control_to_output(s) / plant.control_to_output(s) - 1.0), 0.0, places=11)

    def test_linearisation(self):
        stated = self.result["linearisation"]["stated"]
        self.assertAlmostEqual(v(stated["duty_perturbation"]), 0.05)
        self.assertAlmostEqual(v(stated["input_perturbation"]), 2.4)
        self.assertAlmostEqual(v(stated["linear_change"]), 2.4)
        self.assertAlmostEqual(v(stated["dropped_product_term"]), 0.12)
        self.assertAlmostEqual(v(stated["exact_change"]), 0.55 * 26.4 - 12.0)
        self.assertAlmostEqual(v(stated["dropped_share_of_linear"]), 0.05)
        shares = [v(r["dropped_share_of_linear"]) for r in self.result["linearisation"]["rows"]]
        self.assertEqual(shares, sorted(shares))  # the dropped term grows with the perturbation: half the relative size
        for row in self.result["linearisation"]["rows"]:
            self.assertAlmostEqual(v(row["dropped_share_of_linear"]), v(row["relative_perturbation"]) / 2.0)

    def test_the_switched_circuit_agrees_with_the_model(self):
        measured = self.result["measured"]
        self.assertTrue(measured["executed"])
        self.assertEqual([v(r["frequency"]) for r in measured["rows"]], [1000.0, 1250.0, 2000.0, 5000.0, 10000.0, 25000.0])
        self.assertTrue(measured["agree_within_a_hundredth_of_a_decibel_and_of_a_degree"])
        self.assertLess(v(measured["largest_magnitude_difference_at_half_the_amplitude"]), v(measured["largest_magnitude_difference"]) / 3.0)
        self.assertLess(v(measured["largest_magnitude_difference"]), 0.05)
        self.assertLess(v(measured["largest_phase_difference"]), 0.25)
        for row in measured["rows"]:
            self.assertAlmostEqual(v(row["measured_magnitude"]) - v(row["model_magnitude"]), v(row["magnitude_difference"]), places=9)

    def test_duty_step(self):
        step = self.result["duty_step"]
        self.assertAlmostEqual(v(step["output_after"]), 13.2)
        self.assertAlmostEqual(v(step["current_after"]), 2.75)
        # Overshoot of a pole pair of this Q, with the small help of the zero: exp(-pi / sqrt(4 Q^2 - 1)) without it.
        q_factor = v(self.result["corners"]["quality"])
        self.assertAlmostEqual(v(step["overshoot_averaged"]), math.exp(-math.pi / math.sqrt(4.0 * q_factor ** 2 - 1.0)), delta=0.01)
        self.assertAlmostEqual(v(step["peak_switched"]), v(step["peak_averaged"]), delta=0.001)
        self.assertLess(v(step["largest_difference_of_period_means"]), 0.005)
        self.assertLess(v(step["largest_difference_of_period_means"]), 0.25 * v(step["output_ripple_before_the_step"]))
        # The ripple the average leaves out: that of the switching cell for the current, 20 mV at the output.
        self.assertAlmostEqual(v(step["current_ripple_before_the_step"]), v(self.result["averaging"]["inductor_ripple_left_out"]), delta=0.001)
        self.assertAlmostEqual(v(step["output_ripple_before_the_step"]), 0.020, delta=0.0005)
        self.assertLessEqual(v(step["output_ripple_before_the_step"]), v(self.result["averaging"]["output_ripple_left_out_estimate"]))
        # The window ends near the new steady value, and the rows before the step stand at the old one.
        self.assertAlmostEqual(v(step["end_of_window_switched"]), 13.2, delta=0.05)
        self.assertAlmostEqual(v(step["rows"][0]["switched_output_mean"]), 12.0, delta=0.0005)
        self.assertAlmostEqual(v(step["rows"][0]["switched_current_mean"]), 2.5, delta=0.0005)

    def test_echo(self):
        echo = self.result["echo"]
        self.assertEqual([v(r["frequency"]) + v(r["echo_frequency"]) for r in echo["rows"]], [100e3] * 3)
        below = [v(r["echo_below_answer_measured"]) for r in echo["rows"]]
        self.assertEqual(below, sorted(below, reverse=True))  # the echo comes closer to the answer as the test frequency rises
        self.assertGreater(below[0], 40.0)
        self.assertLess(below[-1], 14.0)
        self.assertLess(v(echo["largest_difference_from_estimate"]), 0.2)
        for row in echo["rows"]:
            self.assertAlmostEqual(v(row["answer_measured"]), v(row["answer_model"]), delta=0.05)
        # At half the switching frequency the two frequencies are one: the estimate of the echo equals the answer.
        plant = core.Plant()
        half = plant.frequency / 2.0
        self.assertAlmostEqual(abs(plant.control_to_output(2j * math.pi * half)), abs(plant.control_to_output(2j * math.pi * (plant.frequency - half))))

    def test_the_echo_measurement_agrees_with_measure_switched(self):
        plant = core.Plant()
        row = next(r for r in self.result["echo"]["rows"] if v(r["frequency"]) == 10000.0)
        same = next(r for r in self.result["measured"]["rows"] if v(r["frequency"]) == 10000.0)
        self.assertAlmostEqual(v(row["answer_measured"]), v(same["measured_magnitude"]), places=9)
        self.assertAlmostEqual(v(same["measured_magnitude"]),
                               core.db(abs(core.measure_switched(plant, 10000.0, lab.TEST_AMPLITUDE, lab.settle_periods(plant, 10000.0)))), places=9)

    def test_loads(self):
        rows = self.result["against_load"]
        self.assertEqual([v(r["load"]) for r in rows], list(lab.LOADS))
        for key in ("quality", "peak_above_low_frequency_gain", "peak_frequency", "resonance"):
            values = [v(r[key]) for r in rows]
            self.assertEqual(values, sorted(values), key)  # a lighter load damps less
        default = next(r for r in rows if v(r["load"]) == 4.8)
        self.assertAlmostEqual(v(default["quality"]), v(self.result["corners"]["quality"]))
        self.assertTrue(all(v(r["low_frequency_gain"]) == 24.0 for r in rows))  # the load does not move the low-frequency gain


class OneDesign(unittest.TestCase):
    def test_agreement_with_the_switching_cell_and_the_control_core(self):
        r = lab.default()
        cell = cell_lab.analyse(simulate=False)
        for mine, theirs in (("v_in", "v_high"), ("duty", "duty"), ("load", "load"), ("frequency", "frequency"),
                             ("inductance", "inductance"), ("capacitance", "capacitance")):
            self.assertEqual(v(r["inputs"][mine]), v(cell["inputs"][theirs]), mine)
        self.assertAlmostEqual(v(r["operating_point"]["output_voltage"]), v(cell["buck"]["output_voltage"]))
        self.assertAlmostEqual(v(r["operating_point"]["load_current"]), v(cell["buck"]["inductor_current"]))
        self.assertAlmostEqual(v(r["operating_point"]["power"]), v(cell["buck"]["power_out"]))
        self.assertAlmostEqual(v(r["averaging"]["inductor_ripple_left_out"]), v(cell["buck"]["inductor_ripple"]))
        self.assertAlmostEqual(v(r["averaging"]["switch_node_average"]), v(cell["balance"]["switch_node_average"]))
        plant = core.Plant()
        self.assertEqual(v(r["inputs"]["esr"]), core.ESR)
        self.assertEqual(v(r["corners"]["resonance"]), plant.resonance)
        self.assertEqual(v(r["corners"]["quality"]), plant.quality)
        self.assertEqual(v(r["corners"]["esr_zero"]), plant.esr_zero)
        # The figures every control lesson quotes.
        self.assertEqual((f"{plant.resonance / 1e3:.2f}", f"{plant.quality:.2f}", f"{plant.esr_zero / 1e3:.1f}"), ("1.29", "3.40", "31.8"))


class TrendsAndLimits(unittest.TestCase):
    def test_without_series_resistance(self):
        r = lab.analyse(esr=0.0, simulate=False)
        self.assertIsNone(r["corners"]["esr_zero"])
        self.assertAlmostEqual(v(r["corners"]["quality"]), v(r["corners"]["quality_from_load_alone"]))
        self.assertAlmostEqual(v(r["corners"]["resonance"]), 1.0 / (2.0 * math.pi * math.sqrt(150e-6 * 100e-6)))
        # With no zero the phase goes on to minus half a turn.
        self.assertAlmostEqual(v(r["model_rows"][-1]["phase"]), -180.0, delta=1.0)
        self.assertTrue(no_nan(r))

    def test_the_gain_follows_the_input_voltage_and_not_the_duty_cycle(self):
        base = lab.analyse(simulate=False)
        higher = lab.analyse(v_in=48.0, simulate=False)
        other_duty = lab.analyse(duty=0.25, simulate=False)
        self.assertAlmostEqual(v(higher["corners"]["low_frequency_gain"]), 48.0)
        self.assertAlmostEqual(v(higher["model_rows"][3]["magnitude"]) - v(base["model_rows"][3]["magnitude"]), core.db(2.0))
        self.assertEqual(other_duty["model_rows"], base["model_rows"])
        self.assertAlmostEqual(v(other_duty["operating_point"]["output_voltage"]), 6.0)

    def test_a_heavier_load_can_remove_the_peak(self):
        r = lab.analyse(load=0.5, simulate=False)
        self.assertLess(v(r["corners"]["quality"]), 0.5)
        self.assertEqual(v(r["corners"]["peak_above_low_frequency_gain"]), 0.0)

    def test_without_simulation_the_lab_says_what_it_skipped(self):
        r = lab.analyse(simulate=False)
        self.assertEqual(r["validation_status"], "analytical-example")
        for part in ("measured", "duty_step", "echo"):
            self.assertFalse(r[part]["executed"])
            self.assertIn("--no-simulation", r[part]["skipped"])

    def test_a_larger_step_scales_the_response(self):
        # With a constant input voltage the averaged buck converter is linear in the duty cycle: four times the step,
        # four times the change, the same overshoot.
        small = lab.default()["duty_step"]
        large = lab.analyse(duty_step_size=0.2)["duty_step"]
        self.assertAlmostEqual(v(large["change"]), 4.0 * v(small["change"]))
        self.assertAlmostEqual(v(large["overshoot_averaged"]), v(small["overshoot_averaged"]), places=9)
        self.assertAlmostEqual(v(large["overshoot_switched"]), v(small["overshoot_switched"]), delta=0.001)


class InvalidInputs(unittest.TestCase):
    def test_invalid_inputs(self):
        for kwargs in ({"v_in": 0.0}, {"v_in": float("nan")}, {"duty": 1.0}, {"duty": 0.0}, {"load": -1.0}, {"frequency": 0.0},
                       {"inductance": float("inf")}, {"capacitance": 0.0}, {"esr": -0.01}, {"duty_step_size": 0.0},
                       {"duty_step_size": 0.6}, {"duty_step_size": float("nan")}, {"frequency": 5e3}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(simulate=False, **kwargs)

    def test_cli_smoke(self):
        done = run_cli("--no-simulation")
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout)
        self.assertEqual(result["model"], lab.MODEL)
        self.assertAlmostEqual(v(result["corners"]["quality"]), core.Plant().quality)
        done = run_cli("--load", "48", "--no-simulation")
        self.assertAlmostEqual(v(json.loads(done.stdout)["corners"]["quality"]), 15.08, delta=0.005)

    def test_cli_default_run_is_the_default_result(self):
        done = run_cli()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout), json.loads(json.dumps(lab.default())))

    def test_cli_failure(self):
        done = run_cli("--duty", "1.2")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: "))
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
