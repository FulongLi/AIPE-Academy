"""Tests of the lab on current-mode control: default values, the factor per period recomputed here, trends, limiting
cases, agreement with the shared control model and the switching cell, invalid inputs and the command line."""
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

import control_core as core  # noqa: E402
import control_current_mode as lab  # noqa: E402
import switching_cell  # noqa: E402

SCRIPT = LABS / "control_current_mode.py"


def v(quantity: dict) -> float:
    return quantity["value"]


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=120)


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


class Defaults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def test_contract(self):
        r = self.r
        self.assertEqual(r["model"], lab.MODEL)
        self.assertEqual(r["validation_status"], "numerical-simulation")
        self.assertTrue(any("assumed" in line for line in r["assumptions"]))
        self.assertTrue(any("not a measurement" in line for line in r["limitations"]))
        self.assertTrue(no_nan(r))
        json.dumps(r, allow_nan=False)

    def test_slopes_and_operating_point(self):
        r = self.r
        self.assertAlmostEqual(v(r["slopes"]["rising"]), (24.0 - 12.0) / 150e-6)
        self.assertAlmostEqual(v(r["slopes"]["falling"]), 12.0 / 150e-6)
        self.assertAlmostEqual(v(r["slopes"]["compensating_ramp"]), 0.5 * 12.0 / 150e-6)
        self.assertAlmostEqual(v(r["slopes"]["ramp_over_one_period"]), 0.08, places=9)
        op = r["operating_point"]
        self.assertAlmostEqual(v(op["ripple"]), 0.4, places=3)
        self.assertAlmostEqual(v(op["peak"]), 2.7, places=3)
        self.assertAlmostEqual(v(op["control_voltage"]), 0.2 * (2.7 + 0.2), places=3)
        self.assertAlmostEqual(v(op["control_voltage_without_ramp"]), 0.54, places=3)

    def test_agrees_with_the_switching_cell_and_the_control_model(self):
        cell = switching_cell.analyse(simulate=False)["buck"]
        op = self.r["operating_point"]
        self.assertAlmostEqual(v(op["output_voltage"]), v(cell["output_voltage"]))
        self.assertAlmostEqual(v(op["current"]), v(cell["inductor_current"]))
        self.assertAlmostEqual(v(op["ripple"]), v(cell["inductor_ripple"]), places=3)
        self.assertAlmostEqual(v(op["peak"]), v(cell["inductor_current_max"]), places=3)
        self.assertAlmostEqual(v(op["valley"]), v(cell["inductor_current_min"]), places=3)
        states = switching_cell.analyse(simulate=False)["states"]
        self.assertAlmostEqual(v(self.r["slopes"]["rising"]), v(states[0]["current_slope"]))
        self.assertAlmostEqual(v(self.r["slopes"]["falling"]), -v(states[1]["current_slope"]))
        plant = core.Plant()
        block = self.r["plant"]
        self.assertAlmostEqual(v(block["current_source"]["esr_zero"]), plant.esr_zero)
        self.assertAlmostEqual(v(block["duty_cycle_control"]["resonance"]), plant.resonance)
        self.assertAlmostEqual(v(block["duty_cycle_control"]["quality"]), plant.quality)
        self.assertAlmostEqual(v(block["duty_cycle_control"]["dc_gain"]), plant.v_in / core.V_RAMP)
        self.assertAlmostEqual(v(self.r["compensator"]["pole"]), plant.esr_zero)

    def test_the_factor_is_the_geometry_of_the_two_ramps(self):
        # Recomputed here from the time at which the current meets the threshold, not from the lab's formula.
        for row in self.r["against_duty_and_ramp"]:
            d, share = v(row["duty"]), v(row["ramp_share"])
            v_in = 12.0 / d
            up, down = (v_in - 12.0) / 150e-6, 12.0 / 150e-6
            ramp, error, period, level, valley = share * down, 1e-3, 10e-6, 3.0, 2.3

            def end_of_period(start: float) -> float:
                on = (level - start) / (up + ramp)  # the rising current meets the falling threshold
                return start + up * on - down * (period - on)

            after = end_of_period(valley + error) - end_of_period(valley)
            self.assertAlmostEqual(v(row["factor"]), after / error, places=9)
            self.assertAlmostEqual(v(row["factor_simulated"]), v(row["factor"]), delta=0.005 * max(1.0, abs(v(row["factor"]))))
            expected = "boundary" if abs(abs(after / error) - 1.0) < 1e-9 else ("dies out" if abs(after / error) < 1.0 else "grows")
            self.assertEqual(row["verdict"], expected)

    def test_boundary_growth_and_cure(self):
        r = self.r
        self.assertAlmostEqual(v(r["perturbation"]["factor_without_ramp"]), -1.0)
        self.assertAlmostEqual(v(r["perturbation"]["factor_without_ramp_simulated"]), -1.0, delta=0.005)
        self.assertAlmostEqual(v(r["perturbation"]["factor"]), -1.0 / 3.0)
        self.assertEqual(r["perturbation"]["periods_until_small"], 5)  # (1/3)^5 < 0.01 < (1/3)^4
        low, boundary, high = r["duty_cases"]
        self.assertEqual([case["verdict"] for case in r["duty_cases"]], ["dies out", "boundary", "grows"])
        self.assertAlmostEqual(v(high["factor"]), -12.0 / 7.0)
        self.assertAlmostEqual(v(high["v_in"]), 19.0)
        errors = [abs(v(e)) for e in high["errors"]]
        self.assertTrue(all(b > 1.65 * a for a, b in zip(errors, errors[1:])))
        errors = [abs(v(e)) for e in low["errors"]]
        self.assertTrue(all(b < 0.7 * a for a, b in zip(errors, errors[1:])))
        # Half the falling slope is enough at every duty cycle; the whole falling slope ends the error in one period.
        for row in r["against_duty_and_ramp"]:
            if v(row["ramp_share"]) >= 0.5:
                self.assertLess(abs(v(row["factor"])), 1.0)
            if v(row["ramp_share"]) == 1.0:
                self.assertAlmostEqual(v(row["factor"]), 0.0)
                self.assertLess(abs(v(row["factor_simulated"])), 0.005)
        for d in (0.05, 0.5, 0.95, 0.999):
            up, down = (12.0 / d - 12.0) / 150e-6, 12.0 / 150e-6
            self.assertLess(abs(lab.factor(up, down, 0.5 * down)), 1.0)

    def test_ramp_steps_of_the_interactive_figure(self):
        steps = self.r["ramp_steps"]
        self.assertEqual([v(s["ramp_share"]) for s in steps], list(lab.RAMPS))
        self.assertEqual([s["periods_until_small"] for s in steps], [None, 44, 6, 3, 1])
        for s in steps:
            a, count = v(s["factor"]), s["periods_until_small"]
            if count is not None and count > 1:
                self.assertLess(abs(a) ** count, lab.SMALL)
                self.assertGreaterEqual(abs(a) ** (count - 1), lab.SMALL)
            self.assertAlmostEqual(v(s["errors"][0]), lab.PERTURBATION)
            self.assertAlmostEqual(v(s["errors"][1]) / v(s["errors"][0]), a, delta=0.005)
            self.assertEqual(len(s["errors"]), lab.PERIODS + 1)
            self.assertEqual(len(s["moved"]), 2 * lab.PERIODS + 1)
        self.assertEqual(lab.periods_until_small(-1.0), None)
        self.assertEqual(lab.periods_until_small(0.0), 1)
        self.assertEqual(lab.periods_until_small(0.1), 3)  # 0.1^2 is not below 0.01

    def test_plant(self):
        block = self.r["plant"]
        simple, ramp = block["current_source"], block["with_ramp"]
        self.assertAlmostEqual(v(simple["dc_gain"]), 4.8 / 0.2)
        self.assertAlmostEqual(v(simple["pole"]), 1.0 / (2.0 * math.pi * 4.85 * 100e-6))
        conductance = 40e3 * 10e-6 / 24.0
        self.assertAlmostEqual(v(ramp["source_conductance"]), conductance)
        self.assertAlmostEqual(v(ramp["dc_gain"]), 5.0 / (1.0 / 4.8 + conductance))
        self.assertAlmostEqual(v(ramp["dc_gain_simulated"]) / v(ramp["dc_gain"]), 1.0, places=3)
        # The simulation tells the corrected model from the plain current source.
        self.assertGreater(abs(v(ramp["dc_gain_simulated"]) - v(simple["dc_gain"])), 1.5)
        self.assertLess(v(ramp["dc_gain"]), v(simple["dc_gain"]))
        self.assertGreater(v(ramp["pole"]), v(simple["pole"]))
        # No resonance: the phase stays above -90 degrees, where duty-cycle control is near -180.
        self.assertGreater(v(ramp["phase_at_crossover"]), -90.0)
        self.assertLess(v(block["duty_cycle_control"]["phase_at_crossover"]), -150.0)
        rows = block["measurement"]["points"]
        self.assertEqual([v(row["frequency"]) for row in rows], list(lab.MEASURED))
        for row in rows:
            f = v(row["frequency"])
            if f <= 10e3:
                self.assertAlmostEqual(v(row["measured_db"]), v(row["model_db"]), delta=0.25)
            if f <= 1e3:
                self.assertAlmostEqual(v(row["measured_phase"]), v(row["model_phase"]), delta=1.0)
        # What the model leaves out grows with frequency: a lag towards half the switching frequency.
        lags = [-v(row["phase_difference"]) for row in rows]
        self.assertEqual(lags, sorted(lags))
        self.assertGreater(lags[-1], 20.0)

    def test_compensator(self):
        c = self.r["compensator"]
        self.assertEqual(c["kind"], "type 2")
        self.assertAlmostEqual(v(c["zero"]), 2000.0)
        self.assertAlmostEqual(v(c["crossover"]), 10e3, delta=1.0)
        # Margin recomputed from the corner frequencies.
        conductance = 40e3 * 10e-6 / 24.0
        s = 2j * math.pi * 10e3
        z = 1.0 / (1.0 / 4.8 + 1.0 / (0.05 + 1.0 / (s * 100e-6)) + conductance)
        comp = (1.0 / s) * (1.0 + s / (2.0 * math.pi * 2000.0)) / (1.0 + s / (2.0 * math.pi * v(c["pole"])))
        self.assertAlmostEqual(v(c["phase_margin"]), 180.0 + math.degrees(cmath.phase(comp * z)), places=2)
        self.assertIsNone(c["gain_margin_db"])
        self.assertLess(v(c["phase_margin_from_measured_point"]), v(c["phase_margin"]))
        self.assertGreater(v(c["phase_margin_from_measured_point"]), 60.0)
        self.assertAlmostEqual(v(c["loop_gain_measured_at_crossover_db"]), 0.0, delta=0.3)

    def test_load_step_and_the_voltage_mode_loop_of_the_shared_model(self):
        step = self.r["load_step"]
        self.assertTrue(step["executed"])
        self.assertAlmostEqual(v(step["to_current"]), 1.2 * v(step["from_current"]))
        self.assertAlmostEqual(v(step["to_current"]), 3.0)
        plant = core.Plant()
        trace = core.simulate(plant, core.design_type3(plant, 10e3), 300 * plant.period, (core.Event(150 * plant.period, "load", 4.0),))
        self.assertEqual(step["voltage_mode"]["trace"]["v_out"], trace.v_out)
        after = trace.v_out[150:]
        self.assertAlmostEqual(v(step["voltage_mode"]["largest_deviation"]), min(after) - 12.0)
        self.assertAlmostEqual(v(step["voltage_mode"]["time_of_largest_deviation"]), (after.index(min(after)) + 1) * plant.period)
        outside = [k for k, value in enumerate(after) if abs(value - 12.0) > 0.005]
        self.assertAlmostEqual(v(step["voltage_mode"]["settling_time"]), (outside[-1] + 2) * plant.period)
        cm, vm = step["current_mode"], step["voltage_mode"]
        self.assertLess(v(cm["settling_time"]), v(vm["settling_time"]))
        self.assertLess(abs(v(cm["final_deviation"])), 1e-3)
        # Before the step both loops hold the output.
        self.assertAlmostEqual(cm["trace"]["v_out"][149], 12.0, places=3)
        self.assertAlmostEqual(vm["trace"]["v_out"][149], 12.0, places=3)

    def test_peak_to_average(self):
        gap = self.r["peak_to_average"]
        self.assertAlmostEqual(v(gap["half_ripple"]), 0.2)
        self.assertAlmostEqual(v(gap["taken_by_the_ramp"]), 0.2)
        self.assertAlmostEqual(v(gap["gap"]), 0.4)
        self.assertAlmostEqual(v(gap["average_current_simulated"]), 2.5, places=3)
        self.assertAlmostEqual(v(gap["commanded_current"]) - v(gap["average_current_simulated"]), v(gap["gap"]), places=3)
        self.assertAlmostEqual(v(gap["half_ripple_share_of_average"]), 0.08)
        # With a ramp of half the falling slope the two parts move against each other as the input voltage changes.
        for row in gap["against_input_voltage"]:
            self.assertAlmostEqual(v(row["total"]), 12.0 * 10e-6 / (2.0 * 150e-6))
        ripples = [v(row["half_ripple"]) for row in gap["against_input_voltage"]]
        self.assertEqual(ripples, sorted(ripples))


class TrendsAndLimits(unittest.TestCase):
    def test_more_ramp_lowers_the_gain_and_speeds_the_decay(self):
        gains, factors = [], []
        for share in (0.25, 0.5, 1.0, 2.0):
            r = lab.analyse(ramp_share=share, measure=False)
            gains.append(v(r["plant"]["with_ramp"]["dc_gain"]))
            factors.append(v(r["perturbation"]["factor"]))
            self.assertAlmostEqual(v(r["plant"]["with_ramp"]["dc_gain_simulated"]) / gains[-1], 1.0, places=2)
        self.assertEqual(gains, sorted(gains, reverse=True))
        self.assertEqual(factors, sorted(factors))
        self.assertGreater(factors[-1], 0.0)  # more ramp than the falling slope: the error keeps its sign

    def test_an_unstable_point_is_reported_not_measured(self):
        r = lab.analyse(v_in=19.0, duty=12.0 / 19.0, ramp_share=0.0)
        self.assertEqual(r["perturbation"]["verdict"], "grows")
        self.assertIsNone(r["perturbation"]["periods_until_small"])
        self.assertFalse(r["plant"]["measurement"]["executed"])
        self.assertFalse(r["load_step"]["executed"])
        self.assertIn("not stable", r["load_step"]["skipped"])
        self.assertAlmostEqual(v(r["perturbation"]["least_ramp_share_at_this_duty"]), (80e3 - 7.0 / 150e-6) / (2.0 * 80e3), places=6)
        boundary = lab.analyse(ramp_share=0.0)
        self.assertEqual(boundary["perturbation"]["verdict"], "boundary")
        self.assertFalse(boundary["load_step"]["executed"])

    def test_skipping_the_measurement_is_said(self):
        r = lab.analyse(measure=False)
        self.assertEqual(r["plant"]["measurement"], {"executed": False, "skipped": "switched off with --no-measurement"})
        self.assertNotIn("phase_margin_from_measured_point", r["compensator"])
        self.assertTrue(r["load_step"]["executed"])

    def test_a_low_duty_cycle_needs_no_ramp(self):
        r = lab.analyse(v_in=40.0, duty=0.3, ramp_share=0.0, measure=False)
        self.assertEqual(r["perturbation"]["verdict"], "dies out")
        self.assertAlmostEqual(v(r["perturbation"]["factor"]), -0.3 / 0.7)
        self.assertEqual(v(r["perturbation"]["least_ramp_share_at_this_duty"]), 0.0)
        # Without a ramp the gap between command and average is half the ripple alone.
        self.assertAlmostEqual(v(r["peak_to_average"]["gap"]), v(r["operating_point"]["ripple"]) / 2.0, places=3)

    def test_the_periodic_state_repeats_and_the_measurement_needs_a_whole_ratio(self):
        plant = core.Plant()
        orbit = lab.periodic_state(plant)
        run = lab.run_peak(plant, 0.2, 0.0, 4, 0.2 * orbit["peak"], (orbit["valley"], orbit["capacitor"]))
        for share in run["on_share"]:
            self.assertAlmostEqual(share, 0.5, places=3)
        with self.assertRaises(ValueError):
            lab.measure_point(plant, 0.2, 40e3, 0.58, (2.3, 12.0), 3e3)


class Convergence(unittest.TestCase):
    def test_the_simulation_does_not_depend_on_its_step_size(self):
        # The default of 50 steps per period against five times finer steps: the load step of the closed loop, a
        # point of the measured response and the factor of an unstable case.
        plant, sense, ramp = core.Plant(), lab.SENSE_RESISTANCE, 40e3
        compensator = lab.design_type2(lab.current_source_plant(plant, sense, ramp), lab.CROSSOVER, plant.esr_zero)
        found = []
        for steps in (lab.STEPS, 5 * lab.STEPS):
            orbit = lab.periodic_state(plant, steps)
            level, start = lab.control_level(plant, sense, ramp, orbit), (orbit["valley"], orbit["capacitor"])
            run = lab.run_peak(plant, sense, ramp, 300, level, start, compensator=compensator, load_at=(150, 4.0), steps=steps)
            metrics = lab.step_metrics(run["time"], run["v_out"], 150 * plant.period, 12.0)
            point = lab.measure_point(plant, sense, ramp, level, start, 10e3, steps=steps)
            factor = lab.measured_factor(lab.at_duty(plant, 12.0 / 19.0), sense, 0.0, steps)
            found.append((v(metrics["largest_deviation"]), v(metrics["settling_time"]), core.db(abs(point)), math.degrees(cmath.phase(point)), factor,
                          orbit["peak"] - orbit["valley"]))
        coarse, fine = found
        self.assertAlmostEqual(coarse[0], fine[0], delta=0.05e-3)   # dip: within 0.05 mV
        self.assertEqual(coarse[1], fine[1])                        # recovery: the same period
        self.assertAlmostEqual(coarse[2], fine[2], delta=0.001)     # measured gain: within 0.001 dB
        self.assertAlmostEqual(coarse[3], fine[3], delta=0.01)      # measured phase: within 0.01 degree
        self.assertAlmostEqual(coarse[4], fine[4], delta=1e-4)      # factor per period
        self.assertAlmostEqual(coarse[5], fine[5], delta=1e-6)      # ripple of the periodic state


class InvalidInputs(unittest.TestCase):
    def test_invalid_inputs(self):
        for kwargs in ({"v_in": 0.0}, {"duty": 1.0}, {"duty": 0.0}, {"load": -1.0}, {"frequency": float("nan")}, {"inductance": 0.0},
                       {"capacitance": float("inf")}, {"esr": 0.0}, {"sense_resistance": 0.0}, {"ramp_share": -0.1}, {"ramp_share": 5.0},
                       {"crossover": 0.0}, {"crossover": 30e3}, {"ramp_share": float("nan")}, {"sense_resistance": True}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(measure=False, **kwargs)


class CommandLine(unittest.TestCase):
    def test_cli_smoke(self):
        done = run_cli("--no-measurement")
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout)
        self.assertEqual(result["model"], lab.MODEL)
        self.assertAlmostEqual(v(result["perturbation"]["factor"]), -1.0 / 3.0)

    def test_cli_failure(self):
        done = run_cli("--ramp-share", "-1")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: "))
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
