"""Tests of the lab of the lesson on vectors, matrices and state space: default values, independent recomputation,
trends, limiting cases, invalid inputs and the command line."""
import cmath
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/foundations"))

import rlc_resonance as rlc  # noqa: E402
import state_space as lab  # noqa: E402

SCRIPT = "labs/foundations/state_space.py"
L, C, R, V = 150e-6, 100e-6, 4.8, 12.0


def v(quantity: dict) -> float:
    return quantity["value"]


def number(value: dict) -> complex:
    return complex(v(value["real"]), v(value["imaginary"]))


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

    def test_the_matrices_are_the_two_storage_laws(self):
        m = self.d["matrices"]
        self.assertEqual([[v(x) for x in row] for row in m["a"]], [[0.0, -1 / L], [1 / C, -1 / (R * C)]])
        self.assertEqual([v(x) for x in m["b"]], [1 / L, 0.0])
        self.assertEqual([[x["unit"] for x in row] for row in m["a"]], [["1/s", "A/(V s)"], ["V/(A s)", "1/s"]])
        for row, per_ms in zip(m["a"], m["a_per_millisecond"]):
            for si, shown in zip(row, per_ms):
                self.assertAlmostEqual(v(shown), 1e-3 * v(si))
        self.assertAlmostEqual(v(m["b_times_input"][0]), V / L)
        self.assertEqual(v(m["b_times_input"][1]), 0.0)
        self.assertEqual(self.d["validation_status"], "analytical-example")
        self.assertTrue(no_nan(self.d))

    def test_one_product_term_by_term(self):
        e = self.d["example_product"]
        i, u = v(e["state"][0]), v(e["state"][1])
        self.assertEqual((i, u), lab.EXAMPLE_STATE)
        self.assertAlmostEqual(v(e["terms"][0][0]) + v(e["terms"][0][1]), v(e["a_times_state"][0]))
        self.assertAlmostEqual(v(e["terms"][1][0]) + v(e["terms"][1][1]), v(e["a_times_state"][1]))
        self.assertAlmostEqual(v(e["a_times_state"][0]), -u / L)
        self.assertAlmostEqual(v(e["a_times_state"][1]), i / C - u / (R * C))
        # With the input added it is what the two storage laws say.
        self.assertAlmostEqual(v(e["rate"][0]), (V - u) / L)
        self.assertAlmostEqual(v(e["rate"][1]), (i - u / R) / C)

    def test_the_resting_point(self):
        rest = self.d["resting_point"]
        self.assertAlmostEqual(v(rest["current"]), V / R)
        self.assertAlmostEqual(v(rest["voltage"]), V)
        self.assertAlmostEqual(v(rest["with_the_inverse"]["current"]), 2.5)
        self.assertAlmostEqual(v(rest["with_the_inverse"]["voltage"]), 12.0)
        self.assertAlmostEqual(v(rest["determinant"]), 1 / (L * C))
        a, _ = lab.matrices(L, C, R)
        inverse = [[v(x) for x in row] for row in rest["inverse"]]
        for row in range(2):  # the inverse times the matrix is the matrix that changes nothing
            for col in range(2):
                product = sum(inverse[row][k] * a[k][col] for k in range(2))
                self.assertAlmostEqual(product, 1.0 if row == col else 0.0)
        for rate in rest["rate_at_the_resting_point"]:
            self.assertAlmostEqual(v(rate), 0.0, delta=1e-6)

    def test_the_eigenvalues_are_those_of_the_rlc_lab(self):
        e = self.d["eigen"]
        damping = rlc.analyse()["damping"]
        natural = rlc.analyse()["natural"]
        first, second = (number(x) for x in e["eigenvalues"])
        self.assertEqual(e["case"], "underdamped")
        self.assertEqual(second, first.conjugate())
        self.assertAlmostEqual(-first.real, v(damping["decay_rate"]))
        self.assertAlmostEqual(first.imag, v(damping["ringing_angular_frequency"]))
        self.assertAlmostEqual(v(e["ringing_frequency"]), v(damping["ringing_frequency"]))
        self.assertAlmostEqual(v(e["envelope_time_constant"]), v(damping["envelope_time_constant"]))
        self.assertAlmostEqual(v(e["natural_angular_frequency"]), v(natural["angular_frequency"]))
        self.assertAlmostEqual(v(e["damping_ratio"]), v(damping["damping_ratio"]))
        self.assertAlmostEqual(v(self.d["rlc_formulas"]["critical_resistance"]), v(damping["critical_resistance"]))

    def test_eigenvalues_recomputed_independently(self):
        e = self.d["eigen"]
        tr, det = -1 / (R * C), 1 / (L * C)
        self.assertAlmostEqual(v(e["trace"]), tr)
        self.assertAlmostEqual(v(e["determinant"]), det)
        roots = [(tr + sign * cmath.sqrt(tr * tr - 4 * det)) / 2 for sign in (1, -1)]
        for found, root in zip(e["eigenvalues"], roots):
            self.assertAlmostEqual(number(found), root)
        # Sum and product of the eigenvalues are the trace and the determinant.
        first, second = (number(x) for x in e["eigenvalues"])
        self.assertAlmostEqual((first + second).real, tr)
        self.assertAlmostEqual((first * second).real / det, 1.0)
        # A v = lambda v for each eigenvector.
        a, _ = lab.matrices(L, C, R)
        for value, vector in zip((first, second), e["eigenvectors"]):
            x = (number(vector["current"]), number(vector["voltage"]))
            image = lab.times(a, x)
            self.assertAlmostEqual(image[0] / (value * x[0]), 1.0)
            self.assertAlmostEqual(image[1] / (value * x[1]), 1.0)
        # They are the zeros of the denominator of the transfer function.
        for value in (first, second):
            self.assertAlmostEqual(abs(1 + value * L / R + value * value * L * C), 0.0, places=9)
        self.assertLess(v(self.d["transfer_function"]["largest_value_at_the_eigenvalues"]), 1e-9)

    def test_the_trajectory_starts_at_rest_and_ends_at_the_resting_point(self):
        path = self.d["trajectory"]
        curve = path["curve"]
        self.assertEqual(len(curve), lab.SAMPLES + 1)
        self.assertEqual((v(curve[0]["current"]), v(curve[0]["voltage"])), (0.0, 0.0))
        self.assertAlmostEqual(v(curve[-1]["current"]), 2.5, delta=0.05)
        self.assertAlmostEqual(v(curve[-1]["voltage"]), 12.0, delta=0.05)
        peak = path["first_voltage_peak"]
        self.assertAlmostEqual(v(peak["voltage"]), v(rlc.analyse()["damping"]["peak_voltage"]))
        # At the peak of the voltage its rate is zero, so the inductor current is the load current.
        self.assertAlmostEqual(v(peak["current"]), v(peak["voltage"]) / R)
        self.assertAlmostEqual(max(v(p["voltage"]) for p in curve), v(peak["voltage"]), delta=0.01)
        self.assertAlmostEqual(max(v(p["current"]) for p in curve), v(path["largest_current"]["current"]))

    def test_the_field_is_the_rate_of_change(self):
        field = self.d["field"]
        self.assertEqual(len(field), len(lab.FIELD_CURRENTS) * len(lab.FIELD_VOLTAGES))
        for row in field:
            self.assertAlmostEqual(v(row["current_rate"]), (V - v(row["voltage"])) / L)
            self.assertAlmostEqual(v(row["voltage_rate"]), (v(row["current"]) - v(row["voltage"]) / R) / C)
        origin = next(row for row in field if v(row["current"]) == 0.0 and v(row["voltage"]) == 0.0)
        self.assertAlmostEqual(v(origin["current_rate"]), V / L)
        self.assertEqual(v(origin["voltage_rate"]), 0.0)

    def test_the_stepped_model_follows_the_closed_form(self):
        checked = self.d["stepping"]["checked"]
        self.assertLess(v(checked["largest_voltage_difference"]), v(checked["allowed_voltage_difference"]))
        self.assertLess(v(checked["largest_voltage_difference"]), 1e-3 * V)
        self.assertAlmostEqual(v(checked["step"]) * checked["steps"], v(self.d["trajectory"]["window"]))
        # A longer step swings further: forward stepping takes too little out of the ringing.
        short, long = self.d["stepping"]["coarse"]
        exact = v(short["highest_voltage_of_the_closed_form"])
        self.assertAlmostEqual(exact, v(self.d["trajectory"]["first_voltage_peak"]["voltage"]), places=4)
        self.assertLess(v(short["step"]), v(long["step"]))
        self.assertLess(exact, v(short["highest_voltage"]))
        self.assertLess(v(short["highest_voltage"]), v(long["highest_voltage"]))
        self.assertFalse(short["left_the_scale"] or long["left_the_scale"])

    def test_one_coarse_step_by_hand(self):
        # x1 = x0 + dt (A x0 + B u) from rest: only the current has moved; then the voltage follows.
        run = self.d["stepping"]["coarse"][1]
        dt = v(run["step"])
        self.assertAlmostEqual(v(run["curve"][1]["current"]), dt * V / L)
        self.assertEqual(v(run["curve"][1]["voltage"]), 0.0)
        self.assertAlmostEqual(v(run["curve"][2]["voltage"]), dt * (dt * V / L) / C)


class TrendsAndLimits(unittest.TestCase):
    def test_against_load(self):
        rows = lab.analyse()["against_load"]
        self.assertEqual([v(row["resistance"]) for row in rows], sorted({*lab.LOADS, 0.5 * math.sqrt(L / C)}))
        self.assertEqual([row["case"] for row in rows], ["overdamped", "critically damped"] + ["underdamped"] * (len(rows) - 2))
        w0 = 1 / math.sqrt(L * C)
        slowest = []
        for row in rows:
            first, second = (number(x) for x in row["eigenvalues"])
            self.assertLess(first.real, 0.0)
            self.assertLess(second.real, 0.0)
            # The product of the eigenvalues is the determinant, which the load does not change.
            self.assertAlmostEqual((first * second).real / (w0 * w0), 1.0)
            self.assertAlmostEqual(v(row["resting_point"]["current"]), V / v(row["resistance"]))
            self.assertAlmostEqual(v(row["resting_point"]["voltage"]), V)
            if row["rings"]:
                self.assertAlmostEqual(abs(first) / w0, 1.0)  # on the circle of radius w0
                self.assertAlmostEqual(v(row["envelope_time_constant"]), 2 * v(row["resistance"]) * C)
            else:
                self.assertEqual((first.imag, second.imag), (0.0, 0.0))
                self.assertNotIn("ringing_frequency", row)
            self.assertAlmostEqual(v(row["time_constants"][0]), -1 / first.real)
            self.assertAlmostEqual(v(row["time_constants"][1]), -1 / second.real)
            slowest.append(v(row["time_constants"][0]))
            self.assertAlmostEqual(v(row["curve"][-1]["voltage"]), V, delta=0.25 * V)
        # From the critical load on, a lighter load decays more slowly.
        self.assertEqual(slowest[1:], sorted(slowest[1:]))

    def test_the_critical_load_has_one_eigenvalue_twice(self):
        z0 = math.sqrt(L / C)
        e = lab.analyse(r=0.5 * z0)["eigen"]
        first, second = (number(x) for x in e["eigenvalues"])
        self.assertEqual(e["case"], "critically damped")
        self.assertEqual(first, second)
        self.assertAlmostEqual(first.real, -1 / math.sqrt(L * C))
        self.assertEqual(len(e["eigenvectors"]), 1)

    def test_a_heavy_load_gives_two_time_constants(self):
        e = lab.analyse(r=0.05)["eigen"]
        self.assertEqual(e["case"], "overdamped")
        slow, fast = (v(x) for x in e["time_constants"])
        # Far from the critical load they approach L/R and R C.
        self.assertAlmostEqual(slow / (L / 0.05), 1.0, delta=0.02)
        self.assertAlmostEqual(fast / (0.05 * C), 1.0, delta=0.02)

    def test_a_light_load_hardly_decays(self):
        e = lab.analyse(r=1e6)["eigen"]
        first = number(e["eigenvalues"][0])
        self.assertAlmostEqual(first.imag * math.sqrt(L * C), 1.0, places=6)
        self.assertLess(-first.real, 1e-3 * first.imag)

    def test_the_voltage_scales_the_trajectory_and_not_the_eigenvalues(self):
        a, b = lab.analyse(), lab.analyse(v=24.0)
        self.assertEqual(a["eigen"]["eigenvalues"], b["eigen"]["eigenvalues"])
        self.assertAlmostEqual(v(b["resting_point"]["current"]), 2 * v(a["resting_point"]["current"]))
        self.assertAlmostEqual(v(b["trajectory"]["first_voltage_peak"]["voltage"]), 2 * v(a["trajectory"]["first_voltage_peak"]["voltage"]))

    def test_helpers(self):
        a = ((2.0, 1.0), (0.0, 3.0))
        self.assertEqual(lab.times(a, (4.0, 5.0)), (13.0, 15.0))
        self.assertEqual(lab.trace_and_determinant(a), (5.0, 6.0))
        inverse = lab.inverse(a)
        self.assertEqual(lab.times(inverse, (13.0, 15.0)), (4.0, 5.0))
        with self.assertRaises(ValueError):
            lab.inverse(((1.0, 2.0), (2.0, 4.0)))


class InvalidInputs(unittest.TestCase):
    def test_non_positive_and_non_finite_inputs_are_refused(self):
        for name in ("l", "c", "r", "v"):
            for bad in (0.0, -1.0, float("nan"), float("inf"), True, "1"):
                with self.assertRaises(ValueError, msg=f"{name}={bad!r}"):
                    lab.analyse(**{name: bad})

    def test_a_load_too_heavy_for_the_fixed_step_is_refused(self):
        with self.assertRaisesRegex(ValueError, "too small"):
            lab.analyse(r=0.001)


class CommandLine(unittest.TestCase):
    def test_default_run_prints_json(self):
        done = run_cli()
        self.assertEqual(done.returncode, 0, done.stderr)
        data = json.loads(done.stdout)
        self.assertEqual(data["model"], lab.MODEL)
        self.assertAlmostEqual(v(data["resting_point"]["current"]), 2.5)
        self.assertIn("not a measurement", data["limitations"][0])

    def test_another_load(self):
        done = run_cli("--resistance", "0.5")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout)["eigen"]["case"], "overdamped")

    def test_invalid_input_exits_with_code_2(self):
        done = run_cli("--resistance", "-1")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: "))
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
