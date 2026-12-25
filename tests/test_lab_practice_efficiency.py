"""Tests of the lab on measuring efficiency and loss: default values, an independent recomputation, trends, limiting
cases, invalid inputs, the command line, and agreement with the labs of the inverter it measures."""
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT / "labs/power-electronics"
sys.path.insert(0, str(LABS))

import loss_budget as budget_lab  # noqa: E402
import loss_core as lc  # noqa: E402
import practice_efficiency as lab  # noqa: E402
import thermal_chain as chain_lab  # noqa: E402


def v(quantity: dict) -> float:
    return quantity["value"]


def run_cli(*args: str, **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(LABS / "practice_efficiency.py"), *args], capture_output=True, text=True, timeout=120, **kwargs)


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


class Defaults(unittest.TestCase):
    def setUp(self):
        self.r = lab.analyse()

    def test_contract(self):
        r = self.r
        self.assertEqual(r["model"], lab.MODEL)
        self.assertEqual(r["validation_status"], "analytical-example")
        self.assertTrue(r["assumptions"] and r["limitations"])
        self.assertTrue(no_nan(r))
        self.assertEqual(r["cross_check"]["executed"], False)
        self.assertIn("no AIPE tool", r["cross_check"]["reason"])
        self.assertEqual(lab.analyse(), r)                                    # deterministic, the seeded run included
        for line in lab.ASSUMED:
            self.assertIn("assumed", line)
        self.assertIn("no measurement was made", r["limitations"][0])
        self.assertIn("Model results, not measurements.", r["limitations"])

    def test_default_values(self):
        r = self.r
        self.assertAlmostEqual(v(r["inverter"]["loss"]), 95.687, places=3)
        self.assertAlmostEqual(v(r["inverter"]["efficiency"]), 0.990522, places=6)
        self.assertAlmostEqual(v(r["electrical"]["u_loss"]), 71.050, places=3)
        self.assertAlmostEqual(v(r["electrical"]["u_loss_relative"]), 0.74252, places=5)
        self.assertAlmostEqual(v(r["electrical"]["u_efficiency"]), 0.0070040, places=7)
        self.assertAlmostEqual(v(r["precise"]["u_loss"]), 14.210, places=3)
        self.assertAlmostEqual(v(r["power_reading"]["ac_side"]["power_error"]), 15.215, places=3)
        self.assertAlmostEqual(v(r["power_reading"]["inductor"]["power_factor"]), 0.041929, places=6)
        self.assertAlmostEqual(v(r["heat_sink"]["u_loss"]), 1.3482, places=4)
        self.assertAlmostEqual(v(r["calorimeter"]["rise"]), 4.5783, places=4)
        self.assertAlmostEqual(v(r["calorimeter"]["u_loss"]), 2.0248, places=4)
        self.assertAlmostEqual(v(r["efficiency_from_heat"]["u_efficiency"]), 0.00020608, places=8)
        self.assertAlmostEqual(v(r["break_even"]["precise_instrument"]), 0.93529, places=5)

    def test_agreement_with_the_labs_of_the_inverter(self):
        i = self.r["inverter"]
        budget = budget_lab.analyse()["budget"]
        chain = chain_lab.analyse()
        self.assertEqual(v(i["loss"]), v(budget["total_loss"]))
        self.assertEqual(v(i["efficiency"]), v(budget["efficiency"]))
        self.assertEqual(v(i["output_power"]), lc.OP.power)
        self.assertEqual(v(i["loss_on_the_heat_sink"]), v(chain["loss"]["on_the_sink"]))
        self.assertEqual(v(i["sink_rise"]), v(chain["temperatures"]["rise_sink_to_ambient"]))
        self.assertEqual(v(i["sink_to_ambient"]), lc.R_SA)
        self.assertEqual(v(i["sink_time_constant"]), lc.TAU_SA)
        self.assertEqual(v(i["output_frequency"]), lc.OP.f_out)

    def test_independent_monte_carlo(self):
        """Another generator, another seed and another way of drawing: the spread of the loss is the formula's."""
        i = self.r["inverter"]
        rng = random.Random(987654321)
        losses = []
        for _ in range(40000):
            losses.append(rng.normalvariate(v(i["input_power"]), 0.005 * v(i["input_power"])) - rng.normalvariate(v(i["output_power"]), 0.005 * v(i["output_power"])))
        mean = sum(losses) / len(losses)
        std = math.sqrt(sum((x - mean) ** 2 for x in losses) / (len(losses) - 1))
        self.assertLess(abs(std / v(self.r["electrical"]["u_loss"]) - 1.0), 0.02)
        self.assertLess(abs(mean - v(i["loss"])), 1.5)
        m = self.r["monte_carlo"]
        self.assertLess(abs(v(m["loss_standard_deviation"]) / v(m["loss_formula"]) - 1.0), 0.01)
        self.assertLess(abs(v(m["loss_mean"]) - v(i["loss"])), 1.5)

    def test_rows(self):
        r = self.r
        self.assertEqual([v(row["u_power"]) for row in r["against_instrument"]["rows"]], list(lab.INSTRUMENT_STEPS))
        self.assertEqual([v(row["efficiency"]) for row in r["against_efficiency"]["rows"]], list(lab.EFFICIENCIES))
        default = next(row for row in r["against_instrument"]["rows"] if v(row["u_power"]) == lab.U_ORDINARY)
        self.assertEqual(default["u_loss"], r["electrical"]["u_loss"])
        self.assertEqual(len(r["comparison"]), 3)
        self.assertEqual(r["comparison"][1]["u_loss"], r["precise"]["u_loss"])


class Trends(unittest.TestCase):
    def test_the_uncertainty_of_the_loss_is_proportional_to_the_instrument(self):
        rows = lab.analyse()["against_instrument"]["rows"]
        for row in rows:
            self.assertAlmostEqual(v(row["u_loss"]) / v(row["u_power"]), v(rows[0]["u_loss"]) / v(rows[0]["u_power"]), places=6)

    def test_the_relative_uncertainty_grows_with_efficiency_and_the_absolute_one_does_not(self):
        rows = lab.analyse()["against_efficiency"]["rows"]
        relative = [v(row["u_loss_relative"]) for row in rows]
        self.assertEqual(relative, sorted(relative))
        self.assertGreater(relative[-1], 20 * relative[0])
        absolute = [v(row["u_loss"]) for row in rows]
        self.assertLess(max(absolute) / min(absolute), 1.06)
        for row in rows:
            eta = v(row["efficiency"])
            self.assertAlmostEqual(v(row["u_loss_relative"]), 0.005 * math.sqrt(1 + eta ** 2) / (1 - eta), places=9)

    def test_correlation_lowers_the_uncertainty(self):
        values = [v(lab.analyse(correlation=c)["electrical"]["u_loss"]) for c in (0.0, 0.5, 0.9, 1.0)]
        self.assertEqual(values, sorted(values, reverse=True))
        self.assertAlmostEqual(values[-1], 0.005 * v(lab.analyse()["inverter"]["loss"]), places=9)
        partly = lab.analyse(correlation=0.5)["monte_carlo"]
        self.assertLess(abs(v(partly["relative_difference_loss"])), 0.02)

    def test_the_phase_error_is_proportional_to_the_delay(self):
        short, long = lab.analyse(delay=1e-6)["power_reading"], lab.analyse(delay=10e-6)["power_reading"]
        self.assertAlmostEqual(10 * v(short["ac_side"]["power_error"]), v(long["ac_side"]["power_error"]), places=9)
        self.assertAlmostEqual(10 * v(short["inductor"]["power_error_relative"]), v(long["inductor"]["power_error_relative"]), places=12)

    def test_the_thermal_way_does_not_depend_on_the_power_instrument(self):
        a, b = lab.analyse(u_power=0.001), lab.analyse(u_power=0.01)
        self.assertEqual(a["calorimeter"], b["calorimeter"])
        self.assertEqual(a["heat_sink"]["u_loss"], b["heat_sink"]["u_loss"])
        self.assertLess(v(a["efficiency_from_heat"]["u_efficiency"]), v(b["efficiency_from_heat"]["u_efficiency"]))


class LimitingCases(unittest.TestCase):
    def test_functions(self):
        self.assertAlmostEqual(lab.difference_uncertainty(100.0, 100.0, 0.01), math.sqrt(2.0), places=12)
        self.assertEqual(lab.difference_uncertainty(100.0, 100.0, 0.01, 1.0), 0.0)
        self.assertEqual(lab.ratio_uncertainty(0.9, 0.01, 1.0), 0.0)
        self.assertEqual(lab.power_error(1.0, 1e-3, 50.0), 0.0)               # unity power factor: no first-order phase error
        self.assertAlmostEqual(lab.phase_error(0.02, 50.0), 2 * math.pi, places=12)
        self.assertEqual(lab.settled_share(0.0, 150.0), 0.0)
        self.assertAlmostEqual(lab.settled_share(1e6, 150.0), 1.0, places=12)
        sink = lab.sink_reading(50.0, 2.0, 0.0, 0.0)
        self.assertEqual((sink["rise"], sink["u_loss"]), (100.0, 0.0))
        flow = lab.flow_reading(418.0, 0.01, 0.0, 0.0, 0.0)
        self.assertAlmostEqual(flow["rise"], 10.0, places=12)
        self.assertEqual(flow["u_loss"], 0.0)
        self.assertGreater(lab.break_even(0.0001, 1.0, 10000.0), 0.999)       # a poor calorimeter wins only at the very top
        self.assertIsNone(lab.break_even(0.05, 0.001, 10000.0))               # a very good one wins at every efficiency

    def test_fully_correlated_readings(self):
        r = lab.analyse(correlation=1.0)
        self.assertEqual(v(r["electrical"]["u_efficiency"]), 0.0)
        self.assertEqual(v(r["monte_carlo"]["share_of_runs_with_a_negative_loss"]), 0.0)


class Invalid(unittest.TestCase):
    def test_invalid_inputs(self):
        for kwargs in ({"u_power": 0.0}, {"u_power": -0.001}, {"u_power": 0.06}, {"u_power": float("nan")}, {"u_power": "0.1"},
                       {"correlation": -0.1}, {"correlation": 1.1}, {"correlation": float("inf")},
                       {"delay": 0.0}, {"delay": 0.01}, {"samples": 999}, {"samples": 200001}, {"samples": 2000.0}, {"samples": True}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)


class CommandLine(unittest.TestCase):
    def test_smoke_from_an_empty_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            done = run_cli(cwd=folder, env={})
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout)
        self.assertEqual(result["model"], lab.MODEL)
        self.assertEqual(result["electrical"], json.loads(json.dumps(lab.analyse()["electrical"])))

    def test_arguments(self):
        done = run_cli("--u-power", "0.001", "--correlation", "0.5", "--delay", "1e-6", "--samples", "2000")
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout)
        self.assertEqual(v(result["inputs"]["u_power"]), 0.001)
        self.assertEqual(result["inputs"]["samples"], 2000)

    def test_failure(self):
        done = run_cli("--u-power", "-1")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: "))
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
