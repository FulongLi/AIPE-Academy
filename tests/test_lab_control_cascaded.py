"""Tests of the lab "Cascaded loops, limits and anti-windup": default values, independent recomputation, trends,
limiting cases, the time step, invalid inputs, the command line, and agreement with the other labs of the 24 V to
12 V converter."""
import cmath
import json
import math
import unittest

import lesson_checks as course

import control_cascaded as lab  # noqa: E402  (lesson_checks puts the labs on the path)
import control_core as cc  # noqa: E402
import control_current_mode  # noqa: E402
import switching_cell  # noqa: E402

SCRIPT = "labs/power-electronics/control_cascaded.py"
RESULT = lab.analyse()
V_IN, L, C, R, ESR, F_SW = 24.0, 150e-6, 100e-6, 4.8, 0.05, 100e3
v = course.v


def branch(s: complex) -> complex:
    """Load in parallel with the capacitor and its series resistance, written out again from the circuit."""
    z_c = ESR + 1.0 / (s * C)
    return z_c * R / (z_c + R)


def current_plant(s: complex) -> complex:
    return V_IN / (s * L + branch(s))


def pi(gain: float, zero: float, s: complex) -> complex:
    return gain * (1.0 + 2.0 * math.pi * zero / s)


def case(scheme: str, result: dict = RESULT) -> dict:
    return next(row for row in result["windup"]["cases"] if row["scheme"] == scheme)


class Defaults(unittest.TestCase):
    def test_result_has_the_parts_of_the_lab_contract(self):
        self.assertEqual(RESULT["validation_status"], "numerical-simulation")
        self.assertTrue(RESULT["model"] and RESULT["assumptions"] and RESULT["limitations"])
        self.assertTrue(any("not a measurement" in line for line in RESULT["limitations"]))
        self.assertTrue(any("assumed" in line for line in RESULT["assumptions"]))
        self.assertTrue(course.no_nan(RESULT))
        json.dumps(RESULT, allow_nan=False)

    def test_the_inner_loop_recomputed_from_the_circuit(self):
        inner = RESULT["inner"]
        s = 2j * math.pi * 10e3
        self.assertAlmostEqual(v(inner["zero"]), 2e3)
        gain = 1.0 / abs(pi(1.0, 2e3, s) * current_plant(s))
        self.assertAlmostEqual(v(inner["gain"]), gain, places=9)
        self.assertAlmostEqual(v(inner["integral_gain"]), gain * 2.0 * math.pi * 2e3, places=6)
        # Above the resonance the plant is the inductor alone, so the gain is close to w_c L / V_in.
        self.assertAlmostEqual(v(inner["gain_from_inductor_alone"]), 2.0 * math.pi * 10e3 * L / V_IN)
        self.assertLess(abs(v(inner["gain"]) / v(inner["gain_from_inductor_alone"]) - 1.0), 0.05)
        loop = pi(gain, 2e3, s) * current_plant(s)
        self.assertAlmostEqual(abs(loop), 1.0)
        self.assertAlmostEqual(v(inner["phase_margin"]), 180.0 + math.degrees(cmath.phase(loop)), places=2)
        self.assertAlmostEqual(v(inner["phase_margin"]), 79.03, places=2)
        closed = loop / (1.0 + loop)
        self.assertAlmostEqual(v(inner["lag_at_inner_crossover"]), -math.degrees(cmath.phase(closed)), places=6)
        # The bandwidth: the closed loop is 3 dB down there.
        w = 2j * math.pi * v(inner["bandwidth"])
        t = pi(gain, 2e3, w) * current_plant(w)
        self.assertAlmostEqual(cc.db(abs(t / (1.0 + t))), -3.0, places=2)
        self.assertAlmostEqual(v(inner["bandwidth"]) / 1e3, 11.64, places=2)

    def test_the_outer_loop_recomputed_from_the_circuit(self):
        inner, outer, plant = RESULT["inner"], RESULT["outer"], RESULT["outer_plant"]
        self.assertAlmostEqual(v(plant["dc_gain"]), R)
        self.assertAlmostEqual(v(plant["pole"]), 1.0 / (2.0 * math.pi * (R + ESR) * C))
        self.assertAlmostEqual(v(plant["esr_zero"]), 1.0 / (2.0 * math.pi * ESR * C))
        s = 2j * math.pi * 2e3
        t = pi(v(inner["gain"]), 2e3, s) * current_plant(s)
        closed = t / (1.0 + t)
        gain = 1.0 / abs(pi(1.0, 400.0, s) * closed * branch(s))
        self.assertAlmostEqual(v(outer["gain"]), gain, places=9)
        self.assertAlmostEqual(v(outer["zero"]), 400.0)
        self.assertAlmostEqual(v(outer["integral_time"]), v(outer["gain"]) / v(outer["integral_gain"]))
        loop = pi(gain, 400.0, s) * closed * branch(s)
        self.assertAlmostEqual(v(outer["phase_margin"]), 180.0 + math.degrees(cmath.phase(loop)), places=2)
        self.assertAlmostEqual(v(outer["phase_margin"]), 87.29, places=2)
        # The margin is what controller and load branch leave, less the lag of the closed current loop.
        self.assertAlmostEqual(v(outer["phase_margin_without_inner_lag"]) - v(inner["lag_at_outer_crossover"]), v(outer["phase_margin"]), places=3)
        self.assertAlmostEqual(v(inner["lag_at_outer_crossover"]), -math.degrees(cmath.phase(closed)), places=6)
        # At low frequency the closed current loop is a gain of one and the outer plant is the load resistance.
        low = 2j * math.pi * 1.0
        self.assertAlmostEqual(abs(lab.outer_plant(lab.design().inner, low)), R, places=2)

    def test_the_measured_current_loop_follows_the_model(self):
        points = RESULT["inner"]["measurement"]["points"]
        self.assertEqual([v(p["frequency"]) for p in points], list(lab.MEASURE_AT))
        for point in points:
            self.assertAlmostEqual(v(point["measured_db"]), v(point["model_db"]), delta=0.3)
            self.assertLess(abs(v(point["phase_difference"])), 2.0 if v(point["frequency"]) <= 10e3 else 5.0)
        # The switched circuit lags the model, and by more at a higher frequency.
        lags = [-v(p["phase_difference"]) for p in points]
        self.assertEqual(lags, sorted(lags))
        self.assertGreater(lags[0], 0.0)

    def test_default_time_domain_values(self):
        step = RESULT["load_step"]
        self.assertAlmostEqual(v(step["cascade"]["largest_deviation"]), -0.2612, places=4)
        self.assertAlmostEqual(v(step["cascade"]["settling_time"]), 1.84e-3, places=6)
        self.assertFalse(step["cascade"]["reference_reaches_limit"])
        over = RESULT["overload"]
        self.assertAlmostEqual(v(over["current_asked"]), 6.0)
        self.assertAlmostEqual(v(over["single_loop"]["held_current"]), 6.0, places=3)
        self.assertAlmostEqual(v(over["cascade"]["held_current"]), 4.0, places=3)
        self.assertAlmostEqual(v(over["cascade"]["sagged_voltage"]), 8.0, places=2)
        self.assertAlmostEqual(v(over["cascade"]["peak_current"]), 4.275, places=2)
        # Within a period the current swings above its mean by about half the ripple at the sagged output voltage.
        half_ripple = 0.5 * 8.0 * (1.0 - 8.0 / V_IN) / (L * F_SW)
        self.assertAlmostEqual(v(over["cascade"]["instantaneous_peak_when_settled"]), 4.0 + half_ripple, delta=0.01)
        self.assertAlmostEqual(v(over["cascade"]["instantaneous_peak"]), 4.47, places=2)
        self.assertAlmostEqual(v(case("none")["overshoot"]), 6.31, places=2)
        self.assertAlmostEqual(v(case("clamping")["overshoot"]), 0.15, places=2)
        self.assertAlmostEqual(v(case("back-calculation")["overshoot"]), 0.0, places=3)
        self.assertEqual([round(v(case(s)["recovery_time"]) * 1e3, 2) for s in lab.SCHEMES], [2.91, 0.73, 0.88])
        self.assertAlmostEqual(v(case("none")["integrator_peak"]), 25.3, places=1)

    def test_the_simulation_rests_at_the_operating_point_without_an_event(self):
        design = lab.design()
        for switched in (True, False):
            trace = lab.simulate(design, 200, switched=switched)
            self.assertLess(max(abs(x - 12.0) for x in trace.v_out), 1e-9)
            self.assertLess(max(abs(x - 2.5) for x in trace.i_l), 1e-9)
        # The periodic state of the switched circuit: a period begins at the valley, half the ripple below the mean.
        state = lab.periodic_state(design)
        ripple = 12.0 * 0.5 / (L * F_SW)
        self.assertAlmostEqual(state[0], 2.5 - ripple / 2.0, places=3)
        self.assertAlmostEqual(lab.simulate(design, 1).end[0], state[0], places=10)


class Trends(unittest.TestCase):
    def test_a_faster_outer_loop_dips_less_and_has_less_margin(self):
        rows = RESULT["separation"]
        self.assertEqual([v(row["outer_crossover"]) for row in rows], list(lab.OUTER_CROSSOVERS))
        margins = [v(row["phase_margin"]) for row in rows]
        dips = [abs(v(row["dip"])) for row in rows]
        overshoots = [v(row["overshoot"]) for row in rows]
        # On the switched circuit the ripple passes through the gains: more overshoot than on the averaged model.
        self.assertEqual([("overshoot_switched" in row) for row in rows], [False] * 6 + [True])
        self.assertGreater(v(rows[-1]["overshoot_switched"]), v(rows[-1]["overshoot"]) + 4.0)
        self.assertEqual(margins, sorted(margins, reverse=True))
        self.assertEqual(dips, sorted(dips, reverse=True))
        self.assertEqual(overshoots, sorted(overshoots))
        # From the default crossover on, the lag of the current loop grows with the frequency.
        lags = [v(row["inner_lag"]) for row in rows if v(row["outer_crossover"]) >= 1e3]
        self.assertEqual(lags, sorted(lags))
        for row in rows:
            self.assertEqual(row["unity_crossings"], 1)
            self.assertEqual(row["meets_wanted_margin"], v(row["phase_margin"]) >= 60.0)
            self.assertLess(v(row["largest_reference"]), lab.CURRENT_LIMIT)  # the reference step stays linear
        self.assertEqual([row["meets_wanted_margin"] for row in rows], [True] * 5 + [False] * 2)

    def test_a_longer_overload_winds_the_plain_integrator_further_and_leaves_clamping_alone(self):
        long = lab.analyse(overload_time=4e-3, measure=False)
        self.assertGreater(v(case("none", long)["integrator_peak"]), 1.5 * v(case("none")["integrator_peak"]))
        self.assertGreater(v(case("none", long)["overshoot"]), v(case("none")["overshoot"]))
        self.assertGreater(v(case("none", long)["recovery_time"]), v(case("none")["recovery_time"]))
        self.assertAlmostEqual(v(case("clamping", long)["overshoot"]), v(case("clamping")["overshoot"]), places=3)
        self.assertAlmostEqual(v(case("clamping", long)["recovery_time"]), v(case("clamping")["recovery_time"]), places=5)

    def test_back_calculation_overshoots_more_with_a_longer_tracking_time(self):
        sweep = RESULT["windup"]["back_calculation_against_tracking_time"]
        self.assertEqual([v(row["tracking_time"]) for row in sweep], sorted(lab.TRACKING_TIMES))
        overshoots = [v(row["overshoot"]) for row in sweep]
        self.assertEqual(overshoots, sorted(overshoots))
        peaks = [v(row["integrator_peak"]) for row in sweep]
        self.assertEqual(peaks, sorted(peaks))
        self.assertLess(overshoots[-1], v(case("none")["overshoot"]))

    def test_the_limit_sets_the_current_and_the_sagged_voltage(self):
        for limit in (3.0, 5.0):
            result = lab.analyse(current_limit=limit, measure=False)
            self.assertAlmostEqual(v(result["overload"]["cascade"]["held_current"]), limit, places=2)
            self.assertAlmostEqual(v(result["overload"]["cascade"]["sagged_voltage"]), limit * 2.0, places=2)
            self.assertAlmostEqual(v(result["windup"]["ceiling"]), limit * R)


class LimitingCases(unittest.TestCase):
    def test_a_very_long_tracking_time_is_no_anti_windup(self):
        design = lab.design()
        slow = lab.overload_case(design, "back-calculation", 10.0, 4.0, 2.0, 200)
        self.assertAlmostEqual(v(slow["overshoot"]), v(case("none")["overshoot"]), places=2)
        self.assertAlmostEqual(v(slow["integrator_peak"]), v(case("none")["integrator_peak"]), places=1)

    def test_while_the_limit_does_not_act_the_three_schemes_are_one_controller(self):
        design = lab.design()
        traces = [lab.simulate(design, 300, ((20, "load", 4.0),), scheme=scheme).v_out for scheme in lab.SCHEMES]
        for other in traces[1:]:
            self.assertLess(max(abs(a - b) for a, b in zip(traces[0], other)), 1e-9)

    def test_the_averaged_circuit_agrees_with_the_switched_one(self):
        step = RESULT["load_step"]
        self.assertAlmostEqual(v(step["cascade_averaged"]["largest_deviation"]) / v(step["cascade"]["largest_deviation"]), 1.0, delta=0.01)
        design = lab.design()
        for scheme in lab.SCHEMES:
            averaged = lab.overload_case(design, scheme, lab.TRACKING_TIME, 4.0, 2.0, 200, switched=False)
            self.assertAlmostEqual(v(averaged["overshoot"]), v(case(scheme)["overshoot"]), delta=0.02)
            self.assertAlmostEqual(v(averaged["recovery_time"]), v(case(scheme)["recovery_time"]), delta=3e-5)

    def test_results_do_not_move_with_the_time_step(self):
        design = lab.design()
        fine = lab.load_step(design, steps_per_period=200)
        coarse = RESULT["load_step"]["cascade"]
        self.assertAlmostEqual(v(fine["largest_deviation"]) / v(coarse["largest_deviation"]), 1.0, delta=0.005)
        self.assertEqual(v(fine["settling_time"]), v(coarse["settling_time"]))
        for scheme in lab.SCHEMES:
            finer = lab.overload_case(design, scheme, lab.TRACKING_TIME, 4.0, 2.0, 200, steps_per_period=200)
            self.assertAlmostEqual(v(finer["overshoot"]), v(case(scheme)["overshoot"]), delta=0.002)
            self.assertAlmostEqual(v(finer["recovery_time"]), v(case(scheme)["recovery_time"]), delta=1.5e-5)
            self.assertAlmostEqual(v(finer["peak_current"]), v(case(scheme)["peak_current"]), delta=0.005)
        # The reference step at the inner crossover, where the result is most sensitive: averaged and switched.
        row = RESULT["separation"][-1]
        fastest = lab.Design(design.inner, lab.design_outer(design.inner, 10e3))
        self.assertAlmostEqual(v(lab.reference_step(fastest, 10e3, steps_per_period=40)["overshoot"]), v(row["overshoot"]), delta=0.04)
        self.assertAlmostEqual(v(lab.reference_step(fastest, 10e3, switched=True, steps_per_period=200)["overshoot"]), v(row["overshoot_switched"]), delta=0.04)
        self.assertAlmostEqual(v(lab.load_step(fastest, steps_per_period=200, periods=120)["largest_deviation"]), v(row["dip"]), delta=5e-5)

    def test_extrapolation_to_a_step_of_zero(self):
        design = lab.design()
        events = ((20, "load", 4.0),)
        coarse = lab.simulate_once(design, 100, events, steps_per_period=50)
        fine = lab.simulate_once(design, 100, events, steps_per_period=100)
        both = lab.simulate(design, 100, events)
        for a, b, c in zip(coarse.v_out, fine.v_out, both.v_out):
            self.assertAlmostEqual(c, 2.0 * b - a, places=12)
        # What the step leaves is of first order: halving it halves the distance to the extrapolated value.
        k = min(range(100), key=lambda n: both.v_out[n])
        self.assertAlmostEqual((coarse.v_out[k] - both.v_out[k]) / (fine.v_out[k] - both.v_out[k]), 2.0, delta=1e-9)
        self.assertEqual(lab.simulate(design, 30, events, refine=False).v_out, lab.simulate_once(design, 30, events).v_out)


class Agreement(unittest.TestCase):
    def test_the_single_loop_is_the_reference_case_of_the_control_lessons(self):
        single = RESULT["load_step"]["single_loop"]
        self.assertEqual(f"{v(single['largest_deviation']) * 1e3:.1f}", "-60.5")
        self.assertEqual(f"{v(single['settling_time']) * 1e6:.0f}", "450")
        plant = cc.Plant()
        trace = cc.simulate(plant, cc.design_type3(plant, 10e3), 300 * plant.period, (cc.Event(150 * plant.period, "load", 4.0),))
        self.assertAlmostEqual(min(trace.v_out[150:]) - 12.0, v(single["largest_deviation"]))
        found = cc.margins(lambda s: cc.loop_gain(plant, cc.design_type3(plant, 10e3), s))
        self.assertEqual(f"{found['phase_margin']:.1f}", "66.2")

    def test_the_operating_point_is_that_of_the_switching_cell(self):
        cell = switching_cell.analyse(simulate=False)
        op = RESULT["operating_point"]
        self.assertEqual((v(op["v_in"]), v(op["duty"])), (v(cell["inputs"]["v_high"]), v(cell["inputs"]["duty"])))
        self.assertAlmostEqual(v(op["output_voltage"]), v(cell["buck"]["output_voltage"]))
        self.assertAlmostEqual(v(op["inductor_current"]), v(cell["buck"]["inductor_current"]))
        self.assertAlmostEqual(2.0 * (v(op["inductor_current"]) - lab.periodic_state(lab.design())[0]), v(cell["buck"]["inductor_ripple"]), places=2)

    def test_the_outer_plant_is_the_one_the_current_mode_lesson_found(self):
        other = control_current_mode.analyse(measure=False)["plant"]["current_source"]
        self.assertAlmostEqual(v(RESULT["outer_plant"]["pole"]), v(other["pole"]))
        self.assertAlmostEqual(v(RESULT["outer_plant"]["esr_zero"]), v(other["esr_zero"]))
        plant = cc.Plant()
        s = 2j * math.pi * 700.0
        self.assertAlmostEqual(abs(plant.load_branch(s) - branch(s)), 0.0)
        self.assertAlmostEqual(abs(plant.control_to_inductor_current(s) - current_plant(s)), 0.0)


class InvalidInputs(unittest.TestCase):
    def test_bad_values_are_refused(self):
        for kwargs in ({"inner_crossover": 0.0}, {"inner_crossover": 2e3}, {"inner_crossover": 30e3}, {"outer_crossover": 50.0},
                       {"outer_crossover": 12e3}, {"current_limit": 2.5}, {"current_limit": 20.0}, {"overload_load": 4.0},
                       {"overload_load": 0.1}, {"overload_time": 1e-4}, {"overload_time": 1.0}, {"tracking_time": 0.0},
                       {"tracking_time": 1e-8}, {"tracking_time": float("nan")}, {"current_limit": float("inf")}, {"outer_crossover": True}):
            with self.assertRaises(ValueError, msg=kwargs):
                lab.analyse(measure=False, **kwargs)
        with self.assertRaises(ValueError):
            lab.simulate(lab.design(), 10, scheme="reset")
        with self.assertRaises(ValueError):
            lab.simulate(lab.design(), 10, ((2, "v_in", 30.0),))
        with self.assertRaises(ValueError):
            lab.measure_inner(lab.design().inner, 3e3)


class CommandLine(unittest.TestCase):
    def test_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, SCRIPT, ["--current-limit", "1"])
        self.assertAlmostEqual(v(result["outer"]["phase_margin"]), v(RESULT["outer"]["phase_margin"]))
        self.assertTrue(result["inner"]["measurement"]["executed"])

    def test_it_says_what_it_skipped(self):
        done = course.run_cli(SCRIPT, "--no-measurement", "--tracking-time", "4e-4")
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout)
        self.assertEqual(result["inner"]["measurement"], {"executed": False, "reason": "--no-measurement"})
        self.assertAlmostEqual(v(lab.analyse(outer_crossover=7e3, measure=False)["outer"]["phase_margin"]), v(RESULT["separation"][5]["phase_margin"]), places=6)
        self.assertAlmostEqual(v(case("back-calculation", result)["overshoot"]),
                               v(RESULT["windup"]["back_calculation_against_tracking_time"][1]["overshoot"]), places=6)


if __name__ == "__main__":
    unittest.main()
