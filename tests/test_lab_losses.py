"""Tests of the five labs of the modules "Switching losses and efficiency" and "Thermal management" and of their
shared model: default values, invariants, independent recomputation, trends, invalid inputs and the command line.
Comparisons with the AIPE tools run when those are installed."""
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT / "labs/power-electronics"
sys.path.insert(0, str(LABS))

import device_core as dev  # noqa: E402
import loss_budget as budget_lab  # noqa: E402
import loss_core as lc  # noqa: E402
import loss_position as position_lab  # noqa: E402
import thermal_chain as chain_lab  # noqa: E402
import thermal_electro as electro_lab  # noqa: E402
import thermal_transient as transient_lab  # noqa: E402

HAVE_THERMAL = importlib.util.find_spec("aipe_thermal") is not None
HAVE_CHAIN = all(importlib.util.find_spec(name) is not None for name in ("aipe_devices", "aipe_electrical", "aipe_core"))
I = lc.I_RATED


def run_cli(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(LABS / script), *args], capture_output=True, text=True, timeout=180)


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(v) for v in value)
    return not isinstance(value, float) or math.isfinite(value)


def mean_over_period(function, steps: int = 7200) -> float:
    return sum(function(2.0 * math.pi * (k + 0.5) / steps) for k in range(steps)) / steps


class LossModelTests(unittest.TestCase):
    def test_closed_forms_are_the_means_of_the_loss_over_the_period(self):
        for load, t_j in ((1.0, 150.0), (0.4, 25.0), (1.2, 100.0)):
            i_peak = lc.peak_current(load)
            parts = lc.position_loss(i_peak, t_j)
            self.assertAlmostEqual(mean_over_period(lambda th: lc.position_power(th, i_peak, t_j)) / parts["total"], 1.0, places=5)
            # Each term on its own, written out again here.
            r = lc.MOSFET.r_on(t_j)
            current = lambda th: i_peak * math.sin(th)
            duty = lambda th: 0.5 * (1.0 + lc.OP.modulation_index * math.sin(th + math.acos(lc.OP.bridge_displacement_factor)))
            self.assertAlmostEqual(mean_over_period(lambda th: duty(th) * r * current(th) ** 2) / parts["conduction"], 1.0, places=6)
            switching = lambda th: lc.F_SW * lc.switching_energy(current(th), t_j) if current(th) > 0 else 0.0
            self.assertAlmostEqual(mean_over_period(switching) / parts["switching"], 1.0, places=5)

    def test_stored_energy_coefficients_are_a_fit_to_the_circuit_model(self):
        for t_j, stored in lc.E_COEFFICIENTS.items():
            points = lc.switching_energy_points(t_j)
            fresh = lc.fit_switching_energy(t_j)
            for a, b in zip(stored, fresh):
                self.assertAlmostEqual(a / b, 1.0, delta=1e-3)
            for current, energy in points[2:]:
                self.assertAlmostEqual(lc.switching_energy(current, t_j) / energy, 1.0, delta=0.05)   # the fit follows the model
            self.assertGreater(points[0][1], stored[0])            # at almost no current the model lies above the fit
            # The fit keeps the mean over the sine: the weighted residuals add up to nothing, so the average loss is that
            # of the circuit model itself, to the accuracy of the stored digits.
            direct = dev.average_switching_energy(dev.R_G_ON_EXT, dev.R_G_OFF_EXT, t_j, lc.FIT_INTERVALS)["loss"]
            self.assertAlmostEqual(lc.switching_loss(I, t_j) / direct, 1.0, delta=2e-4)
            beyond = lc.FIT_CHECK_SHARE * I
            self.assertAlmostEqual(lc.switching_energy(beyond, t_j) / lc.switching_energy_at(beyond, t_j), 1.0, delta=0.03)

    def test_weighted_fit(self):
        points = [(0.0, 1.0), (1.0, 2.0), (2.0, 2.5), (3.0, 5.0)]
        weights = [1.0, 4.0, 2.0, 1.0]
        a, b, c = lc.fit_quadratic(points, weights)
        self.assertAlmostEqual(sum(w * (a + b * x + c * x * x - y) for (x, y), w in zip(points, weights)), 0.0)

    def test_fit_quadratic_recovers_a_quadratic(self):
        a, b, c = lc.fit_quadratic([(x, 3.0 - 2.0 * x + 0.5 * x * x) for x in (0.0, 1.0, 2.0, 4.0, 7.0)])
        self.assertAlmostEqual(a, 3.0)
        self.assertAlmostEqual(b, -2.0)
        self.assertAlmostEqual(c, 0.5)

    def test_rated_values(self):
        hot, cold = lc.position_loss(I, 150.0), lc.position_loss(I, 25.0)
        self.assertAlmostEqual(hot["conduction"], 7.20, places=2)
        self.assertAlmostEqual(hot["switching"], 2.848, places=3)
        self.assertAlmostEqual(hot["total"], 10.105, places=3)
        self.assertAlmostEqual(cold["total"], 8.057, places=3)
        self.assertAlmostEqual(lc.conduction_loss(I, 150.0), lc.MOSFET.r_on(150.0) * (I / 2.0) ** 2)

    def test_loss_profile_keeps_the_mean(self):
        for windows in (12, 24, 48):
            profile = lc.loss_profile(I, 150.0, windows)
            self.assertAlmostEqual(sum(profile) / windows, lc.position_loss(I, 150.0)["total"], places=4)

    def test_thermal_helpers(self):
        self.assertAlmostEqual(sum(r for r, _ in lc.FOSTER_JC), lc.R_JC)
        self.assertAlmostEqual(lc.foster_impedance(lc.FOSTER_JC, 1e6), lc.R_JC)
        self.assertEqual(lc.foster_impedance(lc.FOSTER_JC, 0.0), 0.0)
        steady = lc.junction_steady(10.0)
        self.assertAlmostEqual(steady["junction"], 40.0 + 60.0 * 1.2 + 10.0 * 0.75)
        self.assertAlmostEqual(lc.effective_resistance(), 0.5 + 0.25 + 6 * 1.2)


class PositionLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = position_lab.analyse(chain=False)

    def test_default_values(self):
        result = self.result
        self.assertTrue(no_nan(result))
        hot = result["loss"]["at_junction_temperature"]
        self.assertAlmostEqual(hot["total"]["value"], 10.105, places=3)
        self.assertAlmostEqual(hot["conduction_share"]["value"], 0.713, places=3)
        self.assertAlmostEqual(result["loss"]["hot_over_cold"]["value"], 1.254, places=3)
        self.assertAlmostEqual(result["against_frequency"]["frequency_where_switching_equals_conduction"]["value"] / 1e3, 25.4, delta=0.1)
        # Each kilohertz costs the switching and the dead-time loss of one kilohertz.
        at_20k = next(r for r in result["against_frequency"]["rows"] if r["switching_frequency"]["value"] == 20e3)
        self.assertAlmostEqual(hot["total"]["value"] + (20.0 - lc.F_SW / 1e3) * result["against_frequency"]["loss_per_kilohertz"]["value"],
                               at_20k["total"]["value"], places=6)
        self.assertAlmostEqual(result["igbt"]["total"]["value"], 20.94, places=2)
        self.assertLess(result["fit"]["largest_difference_of_stored_coefficients_in_loss"]["value"], 0.005)

    def test_the_sweep_of_the_switching_frequency_is_the_lab_run_at_each_of_them(self):
        sweep = self.result["against_frequency"]["sweep"]
        self.assertEqual([r["switching_frequency"]["value"] for r in sweep], list(position_lab.FREQUENCY_STEPS))
        self.assertIn(lc.F_SW, position_lab.FREQUENCY_STEPS)
        for row in sweep:
            alone = position_lab.analyse(f_sw=row["switching_frequency"]["value"], fit=False, chain=False)["loss"]["at_junction_temperature"]
            self.assertEqual({key: row[key] for key in alone}, alone)
            self.assertAlmostEqual(row["conduction"]["value"] + row["switching"]["value"] + row["dead_time"]["value"], row["total"]["value"])

    def test_trends(self):
        rows = self.result["against_temperature"]
        self.assertEqual([r["conduction"]["value"] for r in rows], sorted(r["conduction"]["value"] for r in rows))
        # Switching loss hardly moves with temperature in this model; conduction carries the rise.
        self.assertLess(abs(rows[-1]["switching"]["value"] / rows[0]["switching"]["value"] - 1.0), 0.02)
        by_frequency = self.result["against_frequency"]["rows"]
        self.assertAlmostEqual(by_frequency[-1]["switching"]["value"] / by_frequency[0]["switching"]["value"], 25.0)
        self.assertEqual(len({round(r["conduction"]["value"], 9) for r in by_frequency}), 1)
        half = position_lab.analyse(load=0.5, fit=False, chain=False)["loss"]["at_junction_temperature"]
        self.assertAlmostEqual(half["conduction"]["value"] * 4.0, self.result["loss"]["at_junction_temperature"]["conduction"]["value"])

    def test_invalid_input_and_cli(self):
        with self.assertRaisesRegex(ValueError, "outside the currents"):
            position_lab.analyse(load=1.5, fit=False, chain=False)
        with self.assertRaisesRegex(ValueError, "t_j must lie"):
            position_lab.analyse(t_j=200.0, fit=False, chain=False)
        done = run_cli("loss_position.py", "--t-j", "25", "--no-fit", "--no-chain", "--trace")
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout)
        self.assertNotIn("fit", result)
        self.assertEqual(result["aipe_chain"]["status"], "skipped")
        self.assertEqual(len(result["trace"]["angle"]["value"]), len(result["trace"]["loss"]["value"]))
        self.assertEqual(run_cli("loss_position.py", "--load", "0", "--no-chain").returncode, 2)

    def test_chain_section_reports_itself(self):
        section = position_lab.analyse(fit=False)["aipe_chain"]
        self.assertEqual(section["status"], "executed" if HAVE_CHAIN else "skipped")
        if not HAVE_CHAIN:
            self.assertIn("requirements-labs.txt", section["reason"])

    @unittest.skipUnless(HAVE_CHAIN, "aipe_electrical with aipe_core and aipe_devices are not installed")
    def test_the_aipe_tools_give_a_loss_of_the_same_order_for_a_device_record(self):
        section = position_lab.analyse(fit=False)["aipe_chain"]
        self.assertEqual((section["device_record"], section["database_tag"]), ("wolfspeed_c3m0040120k", "v3.6.0"))
        own = self.result["loss"]["at_junction_temperature"]["total"]["value"]
        theirs = section["loss"]["at_junction_temperature"]
        self.assertTrue(0.5 * own < theirs["total"]["value"] < 2.0 * own)
        self.assertGreater(theirs["conduction"]["value"], section["loss"]["25C"]["conduction"]["value"])
        # The stress document carries the same RMS current the lab works with: conduction at 25 degC corresponds to
        # a resistance close to the 40 mOhm class of both devices.
        self.assertAlmostEqual(section["loss"]["25C"]["conduction"]["value"] / (I / 2.0) ** 2, 0.040, delta=0.004)


class BudgetLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = budget_lab.analyse()

    def test_default_values(self):
        result = self.result
        self.assertTrue(no_nan(result))
        budget = result["budget"]
        self.assertAlmostEqual(sum(v["value"] for v in budget["parts"].values()), budget["total_loss"]["value"])
        self.assertAlmostEqual(sum(v["value"] for v in budget["shares"].values()), 1.0)
        self.assertAlmostEqual(budget["total_loss"]["value"], 95.7, places=1)
        self.assertAlmostEqual(budget["efficiency"]["value"], 0.9905, places=4)
        self.assertAlmostEqual(budget["parts"]["semiconductor_conduction"]["value"], 6 * lc.conduction_loss(I, 150.0))
        self.assertAlmostEqual(budget["parts"]["inductor_winding"]["value"], 3 * 0.02 * (I / math.sqrt(2)) ** 2)
        shape = result["shape"]
        self.assertAlmostEqual(shape["load_of_best_efficiency_on_curve"]["value"], 0.591, places=3)
        self.assertAlmostEqual(shape["best_efficiency_on_curve"]["value"], 0.9916, places=4)
        self.assertAlmostEqual(result["weighted"]["weighted_efficiency"]["value"], 0.9886, places=4)
        light = result["not_modelled"]["light_load"]
        self.assertAlmostEqual(light["current_that_swings_the_switch_node_within_the_dead_time"]["value"],
                               2.0 * lc.MOSFET.q_oss(lc.V_DC) / lc.T_DEAD)
        self.assertAlmostEqual(light["no_load_switching_loss_if_every_position_switches_hard"]["value"],
                               6 * lc.F_SW * lc.MOSFET.q_oss(lc.V_DC) * lc.V_DC)
        self.assertGreater(light["difference"]["value"], 0.0)
        self.assertAlmostEqual(sum(w["weight"]["value"] for w in result["weighted"]["weights"]), 1.0)

    def test_the_sweep_of_the_load_is_the_budget_at_each_of_them(self):
        rows, shape = self.result["against_load"], self.result["shape"]
        self.assertEqual([r["load_share"]["value"] for r in rows], list(budget_lab.LOAD_STEPS))
        for row in rows:
            x = row["load_share"]["value"]
            point = budget_lab.budget(x, 150.0, lc.F_SW, 1)
            self.assertEqual((row["total_loss"]["value"], row["efficiency"]["value"]), (point["total"], point["efficiency"]))
            self.assertAlmostEqual(row["output_power"]["value"] / (row["output_power"]["value"] + row["total_loss"]["value"]), row["efficiency"]["value"])
            # The three parts are those of the fitted loss, which follows the budget closely.
            self.assertEqual(row["constant_loss"]["value"], shape["constant_loss_a"]["value"])
            self.assertAlmostEqual(row["proportional_loss"]["value"], shape["linear_loss_b_at_rated_load"]["value"] * x)
            self.assertAlmostEqual(row["quadratic_loss"]["value"], shape["quadratic_loss_c_at_rated_load"]["value"] * x * x)
            self.assertAlmostEqual(sum(row[key]["value"] for key in ("constant_loss", "proportional_loss", "quadratic_loss")), point["total"], delta=0.05)
        self.assertEqual(rows[-1]["efficiency"]["value"], self.result["budget"]["efficiency"]["value"])

    def test_the_peak_lies_where_constant_and_quadratic_loss_are_equal(self):
        shape = self.result["shape"]
        self.assertAlmostEqual(shape["constant_and_quadratic_loss_at_the_peak"]["value"], shape["constant_loss_a"]["value"], delta=0.05)
        self.assertAlmostEqual(shape["load_of_best_efficiency_from_fit"]["value"],
                               math.sqrt(shape["constant_loss_a"]["value"] / shape["quadratic_loss_c_at_rated_load"]["value"]))
        curve = {round(r["load_share"]["value"], 2): r["efficiency"]["value"] for r in self.result["curve"]}
        self.assertEqual(max(curve, key=curve.get), 0.6)

    def test_variants(self):
        variants = self.result["variants"]
        base, fast, two = variants["design_of_the_lessons"], variants["twice_the_switching_frequency"], variants["two_devices_in_parallel"]
        # The variants are those of the design of the lessons whatever the command line asks for.
        self.assertEqual(budget_lab.analyse(f_sw=20100.0, parallel=2)["variants"], variants)
        self.assertLess(fast["efficiency_at_rated_load"]["value"], base["efficiency_at_rated_load"]["value"])
        self.assertGreater(two["efficiency_at_rated_load"]["value"], base["efficiency_at_rated_load"]["value"])
        self.assertGreater(two["load_of_best_efficiency"]["value"], base["load_of_best_efficiency"]["value"])
        self.assertGreater(two["constant_loss"]["value"], base["constant_loss"]["value"])
        # Two devices in parallel: half the conduction loss, the same linear switching term, twice the constant one.
        one = lc.position_loss(I, 150.0)
        pair = budget_lab.position(I, 150.0, lc.F_SW, 2)
        self.assertAlmostEqual(pair["conduction"], one["conduction"] / 2.0)
        e0, e1, e2 = lc.energy_coefficients(150.0)
        self.assertAlmostEqual(pair["switching"], lc.F_SW * (2 * e0 / 2 + e1 * I / math.pi + e2 * I * I / 8))

    def test_invalid_input_and_cli(self):
        for kwargs, pattern in (({"load": 2.0}, "between 0.05 and 1.2"), ({"parallel": 0}, "integer from 1 to 4"), ({"t_j": 10.0}, "t_j must lie")):
            with self.assertRaisesRegex(ValueError, pattern):
                budget_lab.analyse(**kwargs)
        done = run_cli("loss_budget.py", "--load", "0.2")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertAlmostEqual(json.loads(done.stdout)["budget"]["output_power"]["value"], 2000.0)
        self.assertEqual(run_cli("loss_budget.py", "--parallel", "9").returncode, 2)


class ChainLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = chain_lab.analyse()

    def test_default_values(self):
        result = self.result
        self.assertTrue(no_nan(result))
        t = result["temperatures"]
        self.assertAlmostEqual(t["sink"]["value"], 112.76, places=2)
        self.assertAlmostEqual(t["junction"]["value"], 120.34, places=2)
        self.assertAlmostEqual(t["share_of_the_sink_in_the_rise"]["value"], 0.906, places=3)
        sink = result["heat_sink"]
        self.assertAlmostEqual(sink["largest_resistance_for_design_limit"]["value"], 1.69, places=2)
        self.assertAlmostEqual(sink["margin_to_design_limit"]["value"], 29.66, places=2)
        # The device limit is evaluated with the loss at the device limit, not with the one at the design limit.
        hot = lc.position_loss(I, lc.MOSFET.t_j_max)["total"]
        self.assertAlmostEqual(sink["loss_at_device_limit"]["value"], hot)
        self.assertAlmostEqual(sink["largest_resistance_for_device_limit"]["value"], (175.0 - 40.0 - hot * 0.75) / (6 * hot))
        self.assertAlmostEqual(result["ambient"]["highest_ambient_for_design_limit"]["value"], 69.7, places=1)

    def test_hand_calculation(self):
        loss = lc.position_loss(I, 150.0)["total"]
        self.assertAlmostEqual(self.result["temperatures"]["junction"]["value"], 40.0 + 6 * loss * 1.2 + loss * 0.25 + loss * 0.5)
        self.assertAlmostEqual(self.result["heat_sink"]["largest_resistance_for_design_limit"]["value"], (150.0 - 40.0 - loss * 0.75) / (6 * loss))
        at_limit = chain_lab.analyse(r_sa=self.result["heat_sink"]["largest_resistance_for_design_limit"]["value"])
        self.assertAlmostEqual(at_limit["temperatures"]["junction"]["value"], 150.0)

    def test_trends(self):
        better = chain_lab.analyse(r_sa=0.8)["temperatures"]["junction"]["value"]
        grease = chain_lab.analyse(r_cs=0.1)["temperatures"]["junction"]["value"]
        base = self.result["temperatures"]["junction"]["value"]
        self.assertLess(better, base)
        self.assertAlmostEqual(base - grease, self.result["interface"]["junction_lower_by"]["value"])
        self.assertAlmostEqual(chain_lab.analyse(t_ambient=55.0)["temperatures"]["junction"]["value"] - base, 15.0)

    def test_the_sweep_of_the_heat_sink_is_the_lab_run_with_each_of_them(self):
        rows = self.result["against_sink_resistance"]
        self.assertEqual([r["sink_to_ambient"]["value"] for r in rows], list(chain_lab.SINK_STEPS))
        self.assertIn(lc.R_SA, chain_lab.SINK_STEPS)
        for row in rows:
            alone = chain_lab.analyse(r_sa=row["sink_to_ambient"]["value"])
            self.assertEqual({key: row[key] for key in alone["temperatures"]}, alone["temperatures"])
            self.assertAlmostEqual(row["margin_to_design_limit"]["value"], alone["heat_sink"]["margin_to_design_limit"]["value"])
            self.assertEqual(row["within_design_limit"], alone["heat_sink"]["within_design_limit"])

    def test_invalid_input_and_cli(self):
        for kwargs, pattern in (({"load": 1.5}, "outside the currents"), ({"t_ambient": 160.0}, "t_ambient must lie"), ({"r_sa": 0.0}, "positive")):
            with self.assertRaisesRegex(ValueError, pattern):
                chain_lab.analyse(**kwargs)
        done = run_cli("thermal_chain.py", "--t-ambient", "55", "--r-cs", "0.1")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(run_cli("thermal_chain.py", "--r-sa", "-1").returncode, 2)

    def test_tool_section_reports_itself(self):
        section = self.result["aipe_thermal"]
        self.assertEqual(section["status"], "executed" if HAVE_THERMAL else "skipped")

    @unittest.skipUnless(HAVE_THERMAL, "aipe_thermal is not installed")
    def test_agrees_with_aipe_thermal(self):
        self.assertLess(abs(self.result["aipe_thermal"]["difference"]["value"]), 1e-6)


class TransientLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = transient_lab.analyse()

    def test_default_values(self):
        result = self.result
        self.assertTrue(no_nan(result))
        ripple = result["ripple"]
        self.assertAlmostEqual(ripple["mean"]["value"], 120.34, places=2)
        self.assertAlmostEqual(ripple["peak_to_peak"]["value"], 3.65, places=2)
        self.assertAlmostEqual(ripple["peak"]["value"], 122.62, places=2)
        self.assertAlmostEqual(result["standstill"]["junction"]["value"], 130.8, places=1)
        self.assertAlmostEqual(result["standstill"]["ratio_to_mean_loss"]["value"], 2.30, places=2)
        over = result["overload"]
        self.assertAlmostEqual(over["junction_at_end"]["value"], 126.18, places=2)
        self.assertAlmostEqual(over["time_to_design_limit"]["value"], 208.6, delta=0.5)
        self.assertAlmostEqual(over["peak_at_end"]["value"], over["junction_at_end"]["value"] + over["peak_above_mean_during_overload"]["value"])
        self.assertLess(over["time_until_the_peak_reaches_the_design_limit"]["value"], over["time_to_design_limit"]["value"])

    def test_the_sweep_of_the_overload_is_the_lab_run_for_each_duration(self):
        over = self.result["overload"]
        rows = over["against_duration"]
        self.assertEqual([r["time"]["value"] for r in rows], list(transient_lab.OVERLOAD_TIMES))
        default = rows[transient_lab.OVERLOAD_TIMES.index(10.0)]
        self.assertEqual((default["junction"], default["rise"], default["peak"]), (over["junction_at_end"], over["rise"], over["peak_at_end"]))
        for duration in (60.0, 300.0):
            row, alone = rows[transient_lab.OVERLOAD_TIMES.index(duration)], transient_lab.analyse(overload_time=duration)["overload"]
            self.assertEqual((row["junction"], row["rise"], row["peak"]), (alone["junction_at_end"], alone["rise"], alone["peak_at_end"]))
        for row in rows:
            self.assertAlmostEqual(row["peak_margin_to_design_limit"]["value"], lc.T_J_DESIGN - row["peak"]["value"])
            self.assertEqual(row["peak_within_design_limit"], row["peak"]["value"] <= lc.T_J_DESIGN)
        self.assertEqual([r["peak_within_design_limit"] for r in rows], [r["time"]["value"] < over["time_until_the_peak_reaches_the_design_limit"]["value"] for r in rows])

    def test_more_windows_do_not_change_the_ripple(self):
        coarse = transient_lab.junction_over_period(lc.loss_profile(I, 150.0, transient_lab.WINDOWS), 0.5)
        fine_windows = 4 * transient_lab.WINDOWS
        period = 1.0 / 0.5
        fine = transient_lab.periodic_response(transient_lab.DEVICE_STAGES, lc.loss_profile(I, 150.0, fine_windows), period)
        self.assertAlmostEqual(coarse["peak"] - coarse["minimum"], max(fine) - min(fine), delta=0.02)

    def test_standstill_has_no_output_voltage(self):
        # With a duty cycle of one half the hottest device carries half of R I^2, its full switching loss and no dead-time loss.
        still = self.result["standstill"]
        expected = 0.5 * lc.MOSFET.r_on(150.0) * I * I + lc.F_SW * lc.switching_energy(I, 150.0)
        self.assertAlmostEqual(still["loss_of_the_most_loaded_device"]["value"], expected, places=6)
        self.assertEqual(still["duty_cycle"]["value"], 0.5)

    def test_periodic_response_against_a_long_time_march(self):
        # The closed periodic solution of one RC stage against stepping the same stage through many periods.
        profile = lc.loss_profile(I, 150.0, transient_lab.WINDOWS)
        r, tau, period = 0.22, 40e-3, 0.02
        closed = transient_lab.periodic_response(((r, tau),), profile, period)
        dt, x, trace = period / len(profile) / transient_lab.SAMPLES, 0.0, []
        for cycle in range(40):
            trace = []
            for p in profile:
                for _ in range(transient_lab.SAMPLES):
                    trace.append(x)
                    x += (r * p - x) * (1.0 - math.exp(-dt / tau))
        for a, b in zip(closed, trace):
            self.assertAlmostEqual(a, b, places=6)

    def test_mean_and_limits_of_the_impedance(self):
        rows = self.result["impedance"]
        self.assertAlmostEqual(rows[-1]["junction_to_case"]["value"], lc.R_JC, places=6)
        self.assertAlmostEqual(rows[-1]["junction_to_sink"]["value"], lc.R_JC + lc.R_CS, places=6)
        self.assertAlmostEqual(rows[-1]["junction_to_ambient_six_devices"]["value"], lc.effective_resistance(), delta=0.02)
        for key in ("junction_to_case", "junction_to_sink", "junction_to_ambient_six_devices"):
            values = [row[key]["value"] for row in rows]
            self.assertEqual(values, sorted(values))
        self.assertAlmostEqual(self.result["ripple"]["mean"]["value"], self.result["ripple"]["steady_state_from_resistances"]["value"], places=2)

    def test_ripple_grows_as_the_output_frequency_falls(self):
        rows = self.result["ripple"]["against_output_frequency"]
        values = [row["peak_to_peak"]["value"] for row in rows]
        self.assertEqual(values, sorted(values))
        slow = transient_lab.analyse(f_out=5.0)["ripple"]
        self.assertGreater(slow["peak_to_peak"]["value"], 2.0 * self.result["ripple"]["peak_to_peak"]["value"])
        self.assertAlmostEqual(slow["mean"]["value"], self.result["ripple"]["mean"]["value"], places=2)

    def test_standstill_by_hand(self):
        still = self.result["standstill"]
        expected = 40.0 + still["loss_on_the_sink"]["value"] * 1.2 + still["loss_of_the_most_loaded_device"]["value"] * 0.75
        self.assertAlmostEqual(still["junction"]["value"], expected)
        at_limit = transient_lab.standstill(still["load_share_at_design_limit"]["value"])["junction"]
        self.assertAlmostEqual(at_limit, 150.0, delta=0.01)

    def test_invalid_input_and_cli(self):
        with self.assertRaisesRegex(ValueError, "outside the currents"):
            transient_lab.analyse(overload=1.5)
        with self.assertRaisesRegex(ValueError, "must not be smaller"):
            transient_lab.analyse(load=1.0, overload=0.8)
        done = run_cli("thermal_transient.py", "--f-out", "5", "--trace")
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout)
        self.assertEqual(len(result["trace"]["junction"]["value"]), transient_lab.WINDOWS * transient_lab.SAMPLES)
        self.assertEqual(run_cli("thermal_transient.py", "--f-out", "0").returncode, 2)

    @unittest.skipUnless(HAVE_THERMAL, "aipe_thermal is not installed")
    def test_agrees_with_aipe_thermal(self):
        section = self.result["aipe_thermal"]
        self.assertLess(abs(section["relative_difference"]["value"]), 1e-6)
        self.assertAlmostEqual(section["mean_junction_aipe_thermal"]["value"], section["mean_junction_this_lab"]["value"], places=2)


class ElectroLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = electro_lab.analyse()

    def test_default_values(self):
        result = self.result
        self.assertTrue(no_nan(result))
        loop = result["loop"]
        self.assertAlmostEqual(loop["junction_temperature"]["value"], 113.2, places=1)
        self.assertAlmostEqual(loop["loss_per_device"]["value"], 9.21, places=2)
        self.assertAlmostEqual(loop["loop_gain"]["value"], 0.167, places=3)
        fixed = result["against_fixed_loss"]
        self.assertAlmostEqual(fixed["pessimism"]["value"], 7.1, places=1)
        runaway = result["runaway"]
        self.assertAlmostEqual(runaway["this_device"]["load_at_design_limit"]["value"], 1.198, places=3)
        self.assertAlmostEqual(runaway["other_device"]["load_beyond_which_no_operating_point_exists"]["value"], 1.132, places=3)

    def test_the_sweep_of_the_heat_sink_settles_until_the_last_step(self):
        rows = self.result["against_sink_resistance"]
        self.assertEqual([r["sink_to_ambient"]["value"] for r in rows], list(electro_lab.SINK_STEPS))
        self.assertIn(lc.R_SA, electro_lab.SINK_STEPS)
        self.assertTrue(no_nan(rows))
        for row in rows[:-1]:
            alone = electro_lab.analyse(r_sa=row["sink_to_ambient"]["value"])["loop"]
            self.assertTrue(row["settles"])
            for key in ("junction_temperature", "loop_gain", "iterations_to_within_one_kelvin", "outside_the_fitted_range"):
                self.assertEqual(row[key], alone[key], key)
            passes = row["iterates"]["value"]
            self.assertEqual(len(passes), electro_lab.PASSES + 1)
            self.assertEqual(passes, alone["iterates"]["value"][:electro_lab.PASSES + 1])
            self.assertLess(row["loop_gain"]["value"], 1.0)
        # The last heat sink leaves no operating point: the row says so and carries no number that does not exist,
        # and the lab refuses that heat sink when it is asked for the operating point.
        last = rows[-1]
        self.assertFalse(last["settles"])
        self.assertEqual([last[key] for key in ("junction_temperature", "loop_gain", "iterations_to_within_one_kelvin")], [None, None, None])
        run = electro_lab.solve(1.0, last["sink_to_ambient"]["value"], 40.0, lc.MOSFET)["iterates"]
        self.assertEqual(last["iterates"]["value"], run[:electro_lab.PASSES + 1])       # the first passes of a run ...
        self.assertEqual(run, sorted(run))
        self.assertGreater(run[-1], electro_lab.T_SEARCH)                               # ... that goes on to leave the search
        self.assertGreater(run[-1] - run[-2], run[-2] - run[-3])                        # with steps that grow again: it runs away
        with self.assertRaisesRegex(ValueError, "runs away"):
            electro_lab.analyse(r_sa=last["sink_to_ambient"]["value"])
        failed = run_cli("thermal_electro.py", "--r-sa", str(last["sink_to_ambient"]["value"]))
        self.assertEqual(failed.returncode, 2)
        # A run that has converged before the last pass printed stays at the temperature it settled at.
        quick = electro_lab.sink_row(0.2, 0.05, 40.0, lc.MOSFET)
        self.assertLess(len(electro_lab.solve(0.2, 0.05, 40.0, lc.MOSFET)["iterates"]), electro_lab.PASSES + 1)
        self.assertEqual(len(quick["iterates"]["value"]), electro_lab.PASSES + 1)
        self.assertEqual(quick["iterates"]["value"][-1], quick["junction_temperature"]["value"])

    def test_the_last_operating_point_is_where_loss_and_cooling_touch(self):
        last = self.result["runaway"]["other_device"]["load_beyond_which_no_operating_point_exists"]["value"]
        r_eff = lc.effective_resistance()
        gap = lambda load: max((t - 40.0) / r_eff - electro_lab.loss(lc.peak_current(load), t, electro_lab.STEEP) for t in range(41, 600))
        self.assertGreater(gap(last - 0.002), 0.0)       # just below: the cooling line still lies above the loss somewhere
        self.assertLess(gap(last + 0.002), 0.0)          # just above: the loss lies above the line everywhere

    def test_the_operating_point_solves_the_loop(self):
        loop = self.result["loop"]
        t_j = loop["junction_temperature"]["value"]
        loss = electro_lab.loss(I, t_j)
        self.assertAlmostEqual(40.0 + lc.effective_resistance() * loss, t_j, places=6)
        self.assertAlmostEqual(loss, lc.position_loss(I, t_j)["total"], places=9)   # the lab's loss is the model's
        # Each iterate is closer than the one before by about the loop gain.
        iterates = loop["iterates"]["value"]
        ratio = (iterates[4] - t_j) / (iterates[3] - t_j)
        self.assertAlmostEqual(ratio, loop["loop_gain"]["value"], delta=0.02)

    def test_limits(self):
        own = self.result["runaway"]["this_device"]
        at_limit = electro_lab.analyse(load=own["load_at_design_limit"]["value"])["loop"]["junction_temperature"]["value"]
        self.assertAlmostEqual(at_limit, 150.0, delta=0.01)
        sink = self.result["limits"]["sink_resistance_at_design_limit"]["value"]
        self.assertAlmostEqual(electro_lab.analyse(r_sa=sink)["loop"]["junction_temperature"]["value"], 150.0, delta=0.01)
        # With the junction on the design limit the loss is the one evaluated at that limit: the fixed-loss sizing
        # of the chain lab gives the same sink.
        self.assertAlmostEqual(sink, chain_lab.analyse()["heat_sink"]["largest_resistance_for_design_limit"]["value"], places=4)

    def test_the_steep_device_runs_away_earlier(self):
        steep = electro_lab.analyse(steep=True)
        self.assertGreater(steep["loop"]["junction_temperature"]["value"], self.result["loop"]["junction_temperature"]["value"])
        self.assertGreater(steep["loop"]["loop_gain"]["value"], self.result["loop"]["loop_gain"]["value"])
        self.assertLess(steep["runaway"]["this_device"]["load_beyond_which_no_operating_point_exists"]["value"],
                        self.result["runaway"]["this_device"]["load_beyond_which_no_operating_point_exists"]["value"])
        with self.assertRaisesRegex(ValueError, "runs away"):
            electro_lab.analyse(load=1.2, steep=True)

    def test_invalid_input_and_cli(self):
        with self.assertRaisesRegex(ValueError, "t_ambient must lie"):
            electro_lab.analyse(t_ambient=200.0)
        done = run_cli("thermal_electro.py", "--load", "1.2")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertGreater(json.loads(done.stdout)["loop"]["junction_temperature"]["value"], 149.0)
        failed = run_cli("thermal_electro.py", "--steep", "--r-sa", "2.0")
        self.assertEqual(failed.returncode, 2)
        self.assertIn("runs away", failed.stderr)

    @unittest.skipUnless(HAVE_THERMAL, "aipe_thermal is not installed")
    def test_agrees_with_aipe_thermal(self):
        self.assertLess(abs(self.result["aipe_thermal"]["difference"]["value"]), 1e-3)


class OneDesignAcrossModules(unittest.TestCase):
    """The loss lessons, the inverter module, the device module and the gate-drive module describe one design: the
    numbers they share are the same numbers."""

    def test_switching_loss_is_the_one_of_the_gate_drive_lesson(self):
        import gate_drive_sizing as sizing_lab

        sized = sizing_lab.analyse()["sizing"]
        f2 = lambda value: f"{value:.2f}"
        f3 = lambda value: f"{value:.3f}"
        # 2.85 W per position with the sized gate resistors, 1.92 W with the first 10 Ohm.
        self.assertEqual(f2(sized["average_switching_loss_of_a_position"]["value"]), "2.85")
        self.assertEqual(f2(lc.switching_loss(I, 25.0)), "2.85")
        self.assertEqual(f2(lc.switching_loss(I, 150.0)), "2.85")
        self.assertEqual(f2(sized["average_switching_loss_of_a_position_reference"]["value"]), "1.92")
        self.assertEqual(f2(dev.average_switching_energy()["loss"]), "1.92")
        # The energy of one switching period at the peak current: 0.878 mJ from the circuit model in the gate-drive
        # lesson (25 degC); the fitted curve of the loss lessons passes within one per cent of the circuit model there.
        self.assertEqual(f3(1e3 * sized["energy_per_period"]["value"]), "0.878")
        for t_j in (25.0, 150.0):
            self.assertAlmostEqual(lc.switching_energy(I, t_j) / lc.switching_energy_at(I, t_j), 1.0, delta=0.01)
        self.assertAlmostEqual(lc.switching_energy_at(I, 25.0), sized["energy_per_period"]["value"], delta=0.002 * sized["energy_per_period"]["value"])
        # The design itself: gate resistances and dead time.
        self.assertEqual((dev.R_G_ON_EXT, dev.R_G_OFF_EXT, lc.T_DEAD), (17.3, 17.7, 150e-9))

    def test_conduction_loss_is_the_one_of_the_device_and_inverter_lessons(self):
        import device_quadrants as quadrants_lab
        import inverter_currents as currents_lab

        position = quadrants_lab.analyse()["inverter_position"]
        self.assertAlmostEqual(position["mosfet_loss_hot"]["value"], lc.conduction_loss(I, 150.0), places=9)       # 7.20 W
        example = currents_lab.analyse(run_ngspice=False)["device_stress"]["conduction_loss_example"]
        mine = position_lab.analyse(fit=False, chain=False)
        ripple = mine["with_current_ripple"]
        # 5.2 W in the inverter lesson: the same resistance and the same current, with the ripple this module leaves out.
        self.assertAlmostEqual(example["mosfet_position"]["loss"]["value"], ripple["conduction_25C_with_ripple"]["value"], places=9)
        self.assertAlmostEqual(ripple["conduction_25C_with_ripple"]["value"] - ripple["added_by_ripple_25C"]["value"],
                               mine["loss"]["cold_25C"]["conduction"]["value"], places=9)
        self.assertEqual(f"{example['mosfet_position']['loss']['value']:.1f}", "5.2")
        # 8.83 W and 2.44 W for the IGBT and its diode: the inverter lesson with ripple, this module without.
        igbt = mine["igbt"]
        pair = example["igbt_with_diode_position"]
        self.assertEqual((f"{pair['igbt_loss']['value']:.2f}", f"{pair['diode_loss']['value']:.2f}"), ("8.83", "2.44"))
        self.assertEqual((f"{igbt['conduction_of_the_igbt']['value']:.2f}", f"{igbt['conduction_of_the_diode']['value']:.2f}"), ("8.83", "2.44"))


if __name__ == "__main__":
    unittest.main()
