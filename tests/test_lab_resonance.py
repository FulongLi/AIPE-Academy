"""Tests of the lab of the lesson on RLC circuits and resonance: default values, independent recomputation, trends,
limiting cases, invalid inputs and the command line."""
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/foundations"))

import rlc_resonance as lab  # noqa: E402

SCRIPT = "labs/foundations/rlc_resonance.py"


def v(quantity: dict) -> float:
    return quantity["value"]


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(ROOT / SCRIPT), *args], capture_output=True, text=True, timeout=180)


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


class DefaultValues(unittest.TestCase):
    def setUp(self):
        self.d = lab.analyse()

    def test_natural_frequency_and_characteristic_impedance(self):
        n = self.d["natural"]
        self.assertAlmostEqual(v(n["angular_frequency"]), 1.0 / math.sqrt(150e-6 * 100e-6))
        self.assertAlmostEqual(v(n["frequency"]), 1299.49, places=2)
        self.assertAlmostEqual(v(n["period"]) * v(n["frequency"]), 1.0)
        self.assertAlmostEqual(v(n["characteristic_impedance"]), math.sqrt(1.5))
        self.assertTrue(no_nan(self.d))

    def test_damping_of_the_default_load(self):
        d = self.d["damping"]
        q = 4.8 / math.sqrt(1.5)
        zeta = 1.0 / (2.0 * q)
        self.assertEqual(d["case"], "underdamped")
        self.assertAlmostEqual(v(d["quality_factor"]), q)
        self.assertAlmostEqual(v(d["damping_ratio"]), zeta)
        self.assertAlmostEqual(v(d["ringing_frequency"]), 1299.4947 * math.sqrt(1.0 - zeta * zeta), places=3)
        self.assertAlmostEqual(v(d["overshoot"]), math.exp(-math.pi * zeta / math.sqrt(1.0 - zeta * zeta)))
        self.assertAlmostEqual(v(d["peak_voltage"]), 12.0 * (1.0 + v(d["overshoot"])))
        # For a load across the capacitor the envelope has the time constant 2 R C.
        self.assertAlmostEqual(v(d["envelope_time_constant"]), 2.0 * 4.8 * 100e-6)
        self.assertAlmostEqual(v(d["envelope_at_one_percent_after"]), math.log(100.0) * 2.0 * 4.8 * 100e-6)
        self.assertAlmostEqual(v(d["critical_resistance"]), math.sqrt(1.5) / 2.0)

    def test_the_two_forms_of_the_quality_factor_are_reciprocal(self):
        d = self.d["damping"]
        series = d["same_resistor_in_series_with_the_inductor"]
        self.assertAlmostEqual(v(d["quality_factor"]) * v(series["quality_factor"]), 1.0)
        self.assertAlmostEqual(v(series["damping_ratio"]), 4.8 / (2.0 * math.sqrt(1.5)))
        self.assertEqual(series["case"], "overdamped")
        self.assertIn("parallel", d["circuit"])
        self.assertIn("series", series["circuit"])

    def test_the_lossless_loop_keeps_its_energy(self):
        loop = self.d["lossless"]
        self.assertAlmostEqual(v(loop["energy"]), 0.5 * 100e-6 * 144.0)
        self.assertAlmostEqual(v(loop["current_amplitude"]), 12.0 / math.sqrt(1.5))
        for row in loop["curve"]:
            self.assertAlmostEqual(v(row["capacitor_energy"]) + v(row["inductor_energy"]), v(loop["energy"]), places=12)
        self.assertAlmostEqual(max(v(r["current"]) for r in loop["curve"]), v(loop["current_amplitude"]), places=9)
        other = self.d["same_frequency_other_impedance"]
        self.assertAlmostEqual(v(other["frequency"]), v(self.d["natural"]["frequency"]))
        self.assertAlmostEqual(v(other["characteristic_impedance"]), 4.0 * math.sqrt(1.5))
        self.assertAlmostEqual(v(other["current_amplitude"]), v(loop["current_amplitude"]) / 4.0)


class ClosedFormsAndStepping(unittest.TestCase):
    L, C, V = 150e-6, 100e-6, 12.0

    def residual(self, r: float, t: float) -> float:
        """How far the closed form is from satisfying L C v'' + (L/R) v' + v = V, by central differences."""
        h = 1e-7
        before, here, after = (lab.step_response(x, self.V, self.L, self.C, r)[0] for x in (t - h, t, t + h))
        second, first = (after - 2.0 * here + before) / (h * h), (after - before) / (2.0 * h)
        return self.L * self.C * second + self.L / r * first + here - self.V

    def test_the_closed_forms_satisfy_the_circuit_equation(self):
        for r in (0.3, math.sqrt(1.5) / 2.0, 1.2, 4.8, 48.0):
            for t in (0.1e-3, 0.4e-3, 1.3e-3, 4.0e-3):
                self.assertAlmostEqual(self.residual(r, t), 0.0, delta=2e-4, msg=f"R = {r}, t = {t}")
            voltage, current = lab.step_response(0.0, self.V, self.L, self.C, r)
            self.assertAlmostEqual(voltage, 0.0)
            self.assertAlmostEqual(current, 0.0)
            end_v, end_i = lab.step_response(1.0, self.V, self.L, self.C, r)
            self.assertAlmostEqual(end_v, self.V, places=6)
            self.assertAlmostEqual(end_i, self.V / r, places=6)

    def test_the_inductor_current_is_the_capacitor_current_plus_the_load_current(self):
        h = 1e-8
        for r in (0.3, 4.8):
            for t in (0.2e-3, 0.9e-3):
                slope = (lab.step_response(t + h, self.V, self.L, self.C, r)[0] - lab.step_response(t - h, self.V, self.L, self.C, r)[0]) / (2 * h)
                voltage, current = lab.step_response(t, self.V, self.L, self.C, r)
                self.assertAlmostEqual(current, self.C * slope + voltage / r, places=4)

    def test_an_independent_simple_stepping_agrees(self):
        # Semi-implicit Euler with a small step, written here and not taken from the lab.
        steps, until = 400000, 2.0e-3
        dt, current, voltage = until / steps, 0.0, 0.0
        for _ in range(steps):
            current += dt * (self.V - voltage) / self.L
            voltage += dt * (current - voltage / 4.8) / self.C
        exact_v, exact_i = lab.step_response(until, self.V, self.L, self.C, 4.8)
        self.assertAlmostEqual(voltage, exact_v, delta=2e-3)
        self.assertAlmostEqual(current, exact_i, delta=2e-3)

    def test_the_energy_balance_of_the_step_closes(self):
        for case in lab.analyse()["step_response"]["cases"]:
            e = case["energy"]
            self.assertAlmostEqual(v(e["from_source"]), v(e["stored"]) + v(e["heat"]), delta=1e-6 * v(e["from_source"]))
            self.assertGreater(v(e["heat"]), 0.0)

    def test_the_envelope_passes_through_the_peak(self):
        d = lab.analyse()["damping"]
        t = v(d["time_of_the_peak"])
        self.assertAlmostEqual(lab.step_response(t, self.V, self.L, self.C, 4.8)[0], v(d["peak_voltage"]))
        self.assertAlmostEqual(self.V * (1.0 + math.exp(-v(d["decay_rate"]) * t)), v(d["peak_voltage"]))
        # No sample of the curve lies above that peak, and every later peak and trough lies on the envelope too.
        curve = lab.analyse()["step_response"]["cases"][0]["curve"]
        self.assertLessEqual(max(v(p["voltage"]) for p in curve), v(d["peak_voltage"]) + 1e-12)
        for k in range(1, 8):
            turn = k * t
            sign = 1.0 if k % 2 else -1.0
            self.assertAlmostEqual(lab.step_response(turn, self.V, self.L, self.C, 4.8)[0],
                                   self.V * (1.0 + sign * math.exp(-v(d["decay_rate"]) * turn)))
        self.assertAlmostEqual(v(curve[0]["envelope_upper"]), 2.0 * self.V)
        self.assertAlmostEqual(v(curve[0]["envelope_lower"]), 0.0)


class TrendsAndLimits(unittest.TestCase):
    def test_a_lighter_load_rings_higher_and_nearer_to_the_natural_frequency(self):
        rows = lab.analyse()["against_load"]
        self.assertEqual([round(v(r["resistance"]), 4) for r in rows], [0.3062, 0.6124, 1.2, 2.4, 4.8, 9.6, 19.2])
        self.assertEqual([r["case"] for r in rows], ["overdamped", "critically damped"] + ["underdamped"] * 5)
        ringing = [r for r in rows if r["rings"]]
        overshoots = [v(r["overshoot"]) for r in ringing]
        frequencies = [v(r["ringing_frequency"]) for r in ringing]
        self.assertEqual(overshoots, sorted(overshoots))
        self.assertEqual(frequencies, sorted(frequencies))
        self.assertLess(frequencies[-1], v(lab.analyse()["natural"]["frequency"]))
        for r in rows:
            self.assertEqual(len(r["curve"]), lab.SAMPLES + 1)
            self.assertEqual("envelope_upper" in r["curve"][0], r["rings"])

    def test_without_ringing_the_voltage_never_crosses_the_end_value(self):
        for case in lab.analyse()["step_response"]["cases"][1:]:
            voltages = [v(p["voltage"]) for p in case["curve"]]
            self.assertEqual(voltages, sorted(voltages))
            self.assertLessEqual(voltages[-1], 12.0)
            self.assertAlmostEqual(v(case["overshoot"]), 0.0)
        cases = lab.analyse()["step_response"]["cases"]
        self.assertEqual([c["case"] for c in cases], ["underdamped", "critically damped", "overdamped"])
        self.assertAlmostEqual(v(cases[1]["damping_ratio"]), 1.0)
        self.assertAlmostEqual(v(cases[2]["damping_ratio"]), lab.OVERDAMPED_RATIO)
        # The critically damped circuit is within 1 % of the end value before the overdamped one.
        first = [next(v(p["time"]) for p in c["curve"] if v(p["voltage"]) > 0.99 * 12.0) for c in cases[1:]]
        self.assertLess(first[0], first[1])

    def test_an_almost_unloaded_filter_swings_to_nearly_twice_the_step(self):
        d = lab.analyse(r=1000.0)["damping"]
        self.assertAlmostEqual(v(d["peak_voltage"]), 24.0, delta=0.05)
        self.assertAlmostEqual(v(d["ringing_frequency"]), v(lab.analyse()["natural"]["frequency"]), places=2)

    def test_the_driven_swing_levels_off_at_the_quality_factor_times_the_drive(self):
        for r, drive in ((4.8, 1.0), (2.4, 0.5)):
            d = lab.analyse(r=r, drive=drive)["driven"]
            q = r / math.sqrt(1.5)
            self.assertAlmostEqual(v(d["steady_amplitude"]), q * drive)
            self.assertAlmostEqual(v(d["largest_voltage_in_the_last_period_shown"]), q * drive, delta=0.01 * q * drive)
            per = d["energy_per_period_in_steady_state"]
            self.assertAlmostEqual(v(per["fed_in"]), v(per["turned_to_heat"]))
            whole = d["energy_over_the_curve"]
            self.assertAlmostEqual(v(whole["from_source"]), v(whole["stored"]) + v(whole["heat"]), delta=1e-6 * v(whole["from_source"]))
            # The swing grows: the largest voltage of each period is above that of the period before.
            n = lab.SAMPLES // lab.PERIODS
            peaks = [max(abs(v(p["voltage"])) for p in d["curve"][k * n:(k + 1) * n + 1]) for k in range(lab.PERIODS)]
            self.assertEqual(peaks[:5], sorted(peaks[:5]))
        self.assertIn("note", lab.analyse(r=0.3)["driven"])

    def test_the_frequency_scales_with_the_root_of_the_product(self):
        base = v(lab.analyse()["natural"]["frequency"])
        self.assertAlmostEqual(v(lab.analyse(l=600e-6)["natural"]["frequency"]), base / 2.0)
        self.assertAlmostEqual(v(lab.analyse(c=25e-6)["natural"]["frequency"]), base * 2.0)
        # A voltage scales every voltage and no ratio.
        a, b = lab.analyse()["damping"], lab.analyse(v=24.0)["damping"]
        self.assertAlmostEqual(v(b["peak_voltage"]), 2.0 * v(a["peak_voltage"]))
        self.assertAlmostEqual(v(b["overshoot"]), v(a["overshoot"]))


class InvalidInputsAndCommandLine(unittest.TestCase):
    def test_invalid_inputs_are_refused(self):
        for kwargs in ({"l": 0.0}, {"c": -1e-6}, {"r": 0.0}, {"v": float("nan")}, {"drive": float("inf")}, {"r": True}, {"l": "1"}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    lab.analyse(**kwargs)
        with self.assertRaisesRegex(ValueError, "too small against the characteristic impedance"):
            lab.analyse(r=1e-4)

    def test_a_load_of_the_list_that_cannot_be_stepped_is_left_out(self):
        rows = lab.analyse(l=1e-3, c=1e-9, r=5000.0)["against_load"]
        self.assertTrue(0 < len(rows) < len(lab.LOADS) + 2)

    def test_cli_prints_json(self):
        result = run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["model"], lab.MODEL)
        self.assertEqual(data["validation_status"], "analytical-example")
        self.assertTrue(data["assumptions"] and data["limitations"])
        self.assertAlmostEqual(v(data["damping"]["quality_factor"]), 4.8 / math.sqrt(1.5))
        changed = json.loads(run_cli("--resistance", "48").stdout)
        self.assertAlmostEqual(v(changed["damping"]["quality_factor"]), 48.0 / math.sqrt(1.5))

    def test_cli_fails_with_code_2_on_invalid_input(self):
        result = run_cli("--resistance", "-1")
        self.assertEqual(result.returncode, 2)
        self.assertTrue(result.stderr.startswith("error: "))
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
