"""Tests of the labs of the computation lessons: default values, independent recomputation, trends, limiting cases,
invalid inputs and the command line."""
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/foundations"))
sys.path.insert(0, str(ROOT / "labs/power-electronics"))

import engineering_calculation as calc_lab  # noqa: E402
import numerical_integration as steps_lab  # noqa: E402
import switching_cell as cell_lab  # noqa: E402

SCRIPTS = {
    "labs/foundations/engineering_calculation.py": ["--v-out", "30"],
    "labs/foundations/numerical_integration.py": ["--steps-per-period", "5"],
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


class EngineeringCalculation(unittest.TestCase):
    def test_default_values(self):
        d = calc_lab.analyse()
        point, ripple = d["operating_point"], d["ripple"]
        self.assertAlmostEqual(v(point["duty"]), 0.5)
        self.assertAlmostEqual(v(point["period"]), 10e-6)
        self.assertAlmostEqual(v(point["output_current"]), 2.5)
        self.assertAlmostEqual(v(point["power"]), 30.0)
        self.assertAlmostEqual(v(ripple["current_ripple"]), 0.4)
        self.assertAlmostEqual(v(ripple["voltage_ripple"]), 5e-3)
        self.assertAlmostEqual(v(ripple["peak_current"]), 2.7)
        self.assertAlmostEqual(v(ripple["valley_current"]), 2.3)
        self.assertAlmostEqual(v(ripple["ripple_share"]), 0.16)
        self.assertEqual(d["validation_status"], "analytical-example")
        self.assertTrue(no_nan(d))

    def test_the_switching_cell_lab_gives_the_same_ripple(self):
        # The lab of the lesson on the switching cell computes the same converter by its own route.
        cell = cell_lab.analyse(simulate=False)["buck"]
        ours = calc_lab.analyse()
        self.assertAlmostEqual(v(cell["inductor_ripple"]), v(ours["ripple"]["current_ripple"]))
        self.assertAlmostEqual(v(cell["capacitor_ripple"]), v(ours["ripple"]["voltage_ripple"]))
        self.assertAlmostEqual(v(cell["inductor_current"]), v(ours["operating_point"]["output_current"]))

    def test_the_function_of_the_lesson(self):
        result = calc_lab.ripple()
        self.assertEqual(set(result), {"current_ripple", "voltage_ripple"})
        self.assertEqual(result["current_ripple"]["unit"], "A")
        self.assertEqual(result["voltage_ripple"]["unit"], "V")
        self.assertAlmostEqual(v(calc_lab.ripple(frequency=200e3)["current_ripple"]), 0.2)
        self.assertAlmostEqual(v(calc_lab.ripple(inductance=300e-6)["voltage_ripple"]), 2.5e-3)
        for bad in ({"inductance": 0.0}, {"frequency": -1.0}, {"v_in": math.inf}, {"capacitance": math.nan}, {"v_out": 24.0}, {"v_out": 30.0}):
            with self.assertRaises(ValueError, msg=str(bad)):
                calc_lab.ripple(**bad)

    def test_the_balance_refuses_the_wrong_formula(self):
        with self.assertRaises(AssertionError) as caught:
            calc_lab.ripple_with_a_mistake()
        self.assertEqual(str(caught.exception), "balance broken: up 0.8 A, down 0.4 A")
        wrong = calc_lab.analyse()["wrong_formula"]
        self.assertTrue(wrong["refused"])
        self.assertEqual(wrong["message"], "AssertionError: balance broken: up 0.8 A, down 0.4 A")
        self.assertAlmostEqual(v(wrong["rise"]), 2 * v(wrong["fall"]))

    def test_checks_close(self):
        checks = calc_lab.analyse(v_in=48.0, v_out=5.0, inductance=22e-6, capacitance=47e-6, resistance=1.0, frequency=350e3)["checks"]
        self.assertLess(v(checks["volt_second_balance"]["residual"]), 1e-12)
        self.assertLess(v(checks["charge_balance"]["residual"]), 1e-12)
        self.assertLess(v(checks["power_balance"]["residual"]), 1e-9)
        # The summed charge is the area of a triangle: half the ripple as height, half the period as base.
        d = calc_lab.analyse()
        self.assertAlmostEqual(v(d["checks"]["charge_balance"]["charge_summed"]), 0.5 * 0.2 * 5e-6)
        self.assertAlmostEqual(v(d["checks"]["limiting_case"]["current_ripple"]) * 1000.0, v(d["ripple"]["current_ripple"]))

    def test_trends(self):
        rows = calc_lab.analyse()["against_frequency"]
        self.assertEqual([v(row["frequency"]) for row in rows], list(calc_lab.FREQUENCIES))
        ripples = [v(row["current_ripple"]) for row in rows]
        self.assertEqual(ripples, sorted(ripples, reverse=True))
        for row in rows:
            # Ripple times frequency is the same for every row; the waveform spans the window between valley and peak.
            self.assertAlmostEqual(v(row["current_ripple"]) * v(row["frequency"]), 0.4 * 100e3)
            self.assertAlmostEqual(v(row["peak_current"]) - v(row["valley_current"]), v(row["current_ripple"]))
            currents = [v(p["current"]) for p in row["waveform"]]
            self.assertAlmostEqual(max(currents), v(row["peak_current"]))
            self.assertAlmostEqual(min(currents), v(row["valley_current"]))
            self.assertAlmostEqual(v(row["waveform"][-1]["time"]), calc_lab.WINDOW)
            times = [v(p["time"]) for p in row["waveform"]]
            self.assertEqual(times, sorted(times))
        # A frequency that is not among the steps is added to them, and its waveform is cut at the window.
        other = calc_lab.analyse(frequency=60e3)["against_frequency"]
        self.assertEqual(len(other), len(rows) + 1)
        self.assertAlmostEqual(v(other[2]["waveform"][-1]["time"]), calc_lab.WINDOW)

    def test_prefix_mistake_and_calls(self):
        d = calc_lab.analyse()
        self.assertEqual([round(math.log10(v(row["current_ripple"]) / 0.4)) for row in d["prefix_mistake"]], [-3, 0, 3])
        self.assertEqual([row["call"] for row in d["calls"]], ["ripple()", "ripple(frequency=200e3)", "ripple(inductance=47e-6)"])
        for row in d["calls"]:
            self.assertAlmostEqual(v(row["current_ripple"]), v(eval("calc_lab." + row["call"])["current_ripple"]))

    def test_floating_point(self):
        floats = calc_lab.analyse()["floating_point"]
        self.assertEqual(floats["sum"]["printed"], "0.30000000000000004")
        self.assertFalse(floats["sum"]["equal_to_0.3"])
        self.assertTrue(floats["sum"]["close_to_0.3"])
        self.assertAlmostEqual(v(floats["significant_digits"]), 16.0, delta=0.1)
        rows = floats["accumulation"]["rows"]
        errors = [v(row["relative_error"]) for row in rows]
        self.assertEqual(errors, sorted(errors))  # the error grows with the number of additions
        self.assertGreater(errors[-1], 1e4 * v(floats["relative_rounding_of_one_operation"]))
        self.assertLess(errors[-1], 1e-9)
        total = 0.0
        for _ in range(1000):
            total += 1e-5
        self.assertEqual(v(rows[1]["accumulated"]), total)

    def test_invalid_inputs(self):
        for bad in ({"v_in": 0.0}, {"v_out": -1.0}, {"inductance": math.nan}, {"capacitance": math.inf}, {"resistance": 0.0},
                    {"frequency": True}, {"v_out": 24.0}, {"v_out": 30.0}):
            with self.assertRaises(ValueError, msg=str(bad)):
                calc_lab.analyse(**bad)


class NumericalIntegration(unittest.TestCase):
    def test_default_values(self):
        d = steps_lab.analyse()
        tau = 4.8 * 100e-6
        self.assertAlmostEqual(v(d["rc"]["time_constant"]), tau)
        one = d["at_one_time_constant"]
        self.assertAlmostEqual(v(one["exact"]), 12.0 * (1 - math.exp(-1)))
        # Forward Euler after n steps of tau/n is 12 (1 - (1 - 1/n)^n); the midpoint rule has the factor 1 - h + h^2/2.
        for row, n in zip(one["forward_euler"], (10, 20)):
            self.assertEqual(row["steps"], n)
            self.assertAlmostEqual(v(row["value"]), 12.0 * (1 - (1 - 1 / n) ** n))
            self.assertAlmostEqual(v(row["error"]), v(row["value"]) - v(one["exact"]))
        self.assertAlmostEqual(v(one["midpoint"]["value"]), 12.0 * (1 - (1 - 0.1 + 0.005) ** 10))
        self.assertAlmostEqual(v(one["error_ratio"]), v(one["forward_euler"][0]["error"]) / v(one["forward_euler"][1]["error"]))
        self.assertAlmostEqual(v(d["stability"]["limit"]), 2 * tau)
        self.assertEqual(d["validation_status"], "numerical-simulation")
        self.assertTrue(no_nan(d))

    def test_the_first_two_steps(self):
        first = steps_lab.analyse()["rc"]["first_steps"]
        self.assertAlmostEqual(v(first["slope_at_start"]), 12.0 / 0.48e-3)
        self.assertAlmostEqual(v(first["after_one_step"]["stepped"]), 6.0)
        self.assertAlmostEqual(v(first["after_two_steps"]["stepped"]), 9.0)
        self.assertAlmostEqual(v(first["after_one_step"]["exact"]), 12.0 * (1 - math.exp(-0.5)))
        self.assertAlmostEqual(v(first["after_two_steps"]["error"]), 9.0 - 12.0 * (1 - math.exp(-1.0)))

    def test_orders(self):
        convergence = steps_lab.analyse()["convergence"]
        self.assertAlmostEqual(v(convergence["observed_order"]["forward_euler"]), 1.0, delta=0.05)
        self.assertAlmostEqual(v(convergence["observed_order"]["midpoint"]), 2.0, delta=0.05)
        for name, factor in (("forward_euler", 2.0), ("midpoint", 4.0)):
            rows = convergence["rows"][name]
            # Halving the step divides the error by two (first order) or by four (second order), ever more closely.
            ratio = v(rows[-2]["error"]) / v(rows[-1]["error"])
            self.assertAlmostEqual(ratio, factor, delta=0.03)
            errors = [abs(v(row["error"])) for row in rows]
            self.assertEqual(errors, sorted(errors, reverse=True))
        # At every step the midpoint rule is the closer of the two.
        for a, b in zip(convergence["rows"]["forward_euler"], convergence["rows"]["midpoint"]):
            self.assertLess(abs(v(b["error"])), abs(v(a["error"])))

    def test_stability(self):
        d = steps_lab.analyse()
        self.assertAlmostEqual(v(d["stability"]["limit_found_by_trying"]), v(d["stability"]["limit"]), delta=1e-9)
        rows = d["against_step_ratio"]
        self.assertEqual([v(row["step_ratio"]) for row in rows], list(steps_lab.STABILITY_RATIOS))
        for row in rows:
            ratio = v(row["step_ratio"])
            self.assertEqual(row["stable"], ratio < 2.0)
            self.assertAlmostEqual(v(row["factor_per_step"]), 1.0 - ratio)
            values = row["points"]["voltage"]["values"]
            self.assertEqual((row["points"]["voltage"]["unit"], row["points"]["time"]["unit"], len(row["points"]["time"]["values"])), ("V", "s", len(values)))
            # The distance to the end value is multiplied by the same factor at every step.
            for n, value in enumerate(values):
                self.assertAlmostEqual(value - 12.0, -12.0 * (1.0 - ratio) ** n, places=6)
            self.assertLessEqual(row["points"]["time"]["values"][-1], v(d["stability"]["window"]) * (1 + 1e-9))
            if not row["stable"]:
                self.assertGreater(abs(values[-1] - 12.0), abs(values[1] - 12.0))
        # Forward Euler on the filter with its load: stable below L/R while the filter swings, and found by stepping.
        on_filter = d["stability"]["forward_euler_on_the_filter"]
        self.assertAlmostEqual(v(on_filter["limit"]), 150e-6 / 4.8)
        self.assertAlmostEqual(v(on_filter["limit_found_by_trying"]) / v(on_filter["limit"]), 1.0, delta=2e-3)
        for step, grows in ((0.9 * 31.25e-6, False), (1.1 * 31.25e-6, True)):
            i, volt = -2.5, -12.0
            for _ in range(3000):
                di, dv = steps_lab.filter_slopes(i, volt, 0.0, 150e-6, 100e-6, 4.8)
                i, volt = i + step * di, volt + step * dv
            self.assertEqual(abs(volt) > 12.0, grows, step)
        # With another time constant the limit moves with it.
        other = steps_lab.analyse(resistance=48.0)
        self.assertAlmostEqual(v(other["stability"]["limit_found_by_trying"]), 2 * 48.0 * 100e-6, delta=1e-8)

    def test_two_time_scales(self):
        scales = steps_lab.analyse()["two_time_scales"]
        self.assertEqual(scales["steps"], 50000)
        self.assertAlmostEqual(v(scales["filter_period"]), 2 * math.pi * math.sqrt(150e-6 * 100e-6))
        self.assertEqual(scales["steps_if_the_filter_were_alone"], math.ceil(5e-3 / (v(scales["filter_period"]) / 100)))
        self.assertAlmostEqual(v(scales["last_period"]["ripple_stepped"]), 0.4, delta=0.01)
        self.assertAlmostEqual(v(scales["last_period"]["average_voltage"]), 12.0, delta=0.1)
        # The long curves are lists with one unit: every fourth of the 500 periods, and every step of the last three.
        rows, zoom = scales["per_period"], scales["last_periods"]
        self.assertEqual((rows["every"], len(rows["time"]["values"]), len(rows["highest_current"]["values"])), (4, 125, 125))
        self.assertAlmostEqual(rows["time"]["values"][-1], 5e-3)
        self.assertAlmostEqual(rows["highest_current"]["values"][-1] - rows["lowest_current"]["values"][-1], v(scales["last_period"]["ripple_stepped"]))
        self.assertLessEqual(max(rows["highest_current"]["values"]), v(scales["highest_current"]))
        self.assertEqual(len(zoom["current"]["values"]), steps_lab.ZOOM_PERIODS * 100 + 1)
        self.assertAlmostEqual(max(zoom["current"]["values"][-101:]) - min(zoom["current"]["values"][-101:]), v(scales["last_period"]["ripple_stepped"]))
        # Fewer steps in a period change the ripple of straight pieces very little; the count of steps falls in proportion.
        coarse = steps_lab.analyse(steps_per_period=20)["two_time_scales"]
        self.assertEqual(coarse["steps"], 10000)
        self.assertAlmostEqual(v(coarse["last_period"]["ripple_stepped"]), v(scales["last_period"]["ripple_stepped"]), delta=1e-3)

    def test_three_checks(self):
        coarse, fine = steps_lab.analyse()["trust"]
        self.assertEqual(fine["steps_per_natural_period"], 10 * coarse["steps_per_natural_period"])
        for key in ("moved_when_the_step_is_halved", "distance_from_the_closed_form"):
            # Second order: a step a tenth as long leaves about a hundredth.
            self.assertAlmostEqual(v(coarse[key]) / v(fine[key]), 100.0, delta=5.0)
        self.assertLess(v(fine["energy_not_accounted_for"]), 1e-6)
        self.assertLess(v(fine["energy_not_accounted_for"]), v(coarse["energy_not_accounted_for"]))
        energy = fine["energy"]
        self.assertAlmostEqual(v(energy["from_the_source"]), v(energy["stored"]) + v(energy["turned_to_heat"]), places=8)

    def test_closed_form_of_the_filter(self):
        # At rest at the start, at the step voltage at the end, and a solution of the circuit equation in between.
        l, c, r = 150e-6, 100e-6, 4.8
        self.assertAlmostEqual(steps_lab.filter_exact(0.0, 12.0, l, c, r), 0.0)
        self.assertAlmostEqual(steps_lab.filter_exact(0.05, 12.0, l, c, r), 12.0, places=6)
        t, h = 3e-4, 1e-7
        f = lambda x: steps_lab.filter_exact(x, 12.0, l, c, r)
        first, second = (f(t + h) - f(t - h)) / (2 * h), (f(t + h) - 2 * f(t) + f(t - h)) / h ** 2
        self.assertAlmostEqual(l * c * second + l / r * first + f(t), 12.0, places=3)
        # An overdamped load is covered by the same closed form.
        self.assertTrue(no_nan(steps_lab.analyse(resistance=0.3)))

    def test_invalid_inputs(self):
        for bad in ({"voltage": 0.0}, {"resistance": -4.8}, {"capacitance": math.nan}, {"inductance": math.inf}, {"v_in": 12.0},
                    {"frequency": 0.0}, {"simulated_time": 1e-6}, {"simulated_time": 1.0}, {"steps_per_period": 5},
                    {"steps_per_period": 2.5}, {"steps_per_period": True}, {"resistance": 0.5 * math.sqrt(150e-6 / 100e-6)}):
            with self.assertRaises(ValueError, msg=str(bad)):
                steps_lab.analyse(**bad)


class CommandLine(unittest.TestCase):
    def test_smoke(self):
        for script in SCRIPTS:
            done = run_cli(script)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertLess(len(done.stdout), 100000, f"{script} prints more than a reader will scroll through")
            data = json.loads(done.stdout)
            self.assertIn("model", data)
            self.assertIn("not a measurement", " ".join(data["limitations"]))

    def test_failure(self):
        for script, args in SCRIPTS.items():
            done = run_cli(script, *args)
            self.assertEqual(done.returncode, 2, script)
            self.assertTrue(done.stderr.startswith("error: "), done.stderr)
            self.assertEqual(done.stdout, "")

    def test_plot_is_optional(self):
        # Without matplotlib the numbers are printed all the same and the script says what is missing.
        with tempfile.TemporaryDirectory() as folder:
            done = run_cli("labs/foundations/engineering_calculation.py", "--plot", "--out", str(Path(folder) / "sweep.png"))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("current_ripple", done.stdout)
        try:
            import matplotlib  # noqa: F401
        except ImportError:
            self.assertIn("matplotlib is not installed", done.stderr)


if __name__ == "__main__":
    unittest.main()
