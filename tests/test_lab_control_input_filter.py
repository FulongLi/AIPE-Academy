"""Tests of the lab "Input filter and control loop": default values, independent recomputation, trends, limiting
cases, invalid inputs, the command line, and agreement with the other labs of the 24 V to 12 V converter."""
import cmath
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT / "labs/power-electronics"
sys.path.insert(0, str(LABS))

import control_core as cc  # noqa: E402
import control_input_filter as lab  # noqa: E402
import switching_cell  # noqa: E402

SCRIPT = LABS / "control_input_filter.py"
RESULT = lab.analyse()
V_IN, D, L, C, R, ESR, RAMP, F_SW = 24.0, 0.5, 150e-6, 100e-6, 4.8, 0.05, 2.0, 100e3
L_F, C_F, R_F, C_D, R_D = 47e-6, 22e-6, 0.01, 100e-6, 0.8


def v(quantity: dict) -> float:
    return quantity["value"]


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(item) for item in value)
    return not isinstance(value, float) or math.isfinite(value)


def case(name: str) -> dict:
    return next(row for row in RESULT["loop_gain"]["cases"] if row["case"] == name)


# ---- the circuit written out again, with nothing of the lab in it
def parallel(*branches: complex) -> complex:
    return 1.0 / sum(1.0 / z for z in branches)


def z_filter(f: float, damped: bool) -> complex:
    s = 2j * math.pi * f
    branches = [s * L_F, R_F + 1.0 / (s * C_F)]
    if damped:
        branches.append(R_D + 1.0 / (s * C_D))
    return parallel(*branches)


def z_constant_duty(f: float) -> complex:
    s = 2j * math.pi * f
    return (s * L + parallel(ESR + 1.0 / (s * C), R)) / D ** 2


def plant_with_source(f: float, z_source: complex) -> complex:
    """Control-to-output response with a source impedance, by another road than the lab's: the source impedance is
    moved to the switch node (times D squared, in series with the inductor), and the duty cycle acts through the
    input voltage it sees less the drop its own current step causes."""
    s = 2j * math.pi * f
    load = parallel(ESR + 1.0 / (s * C), R)
    current = D * V_IN / R
    return (V_IN - z_source * D * current) * load / (s * L + load + D * D * z_source)


def compensator(f: float) -> complex:
    c = lab.COMPENSATOR
    s = 2j * math.pi * f
    out = 2.0 * math.pi * c.integrator / s
    for zero, pole in zip(c.zeros, c.poles):
        out *= (1.0 + s / (2.0 * math.pi * zero)) / (1.0 + s / (2.0 * math.pi * pole))
    return out


class Defaults(unittest.TestCase):
    def test_result_has_the_parts_of_the_lab_contract(self):
        self.assertEqual(RESULT["validation_status"], "numerical-simulation")
        self.assertTrue(RESULT["model"] and RESULT["assumptions"] and RESULT["limitations"])
        self.assertTrue(any("not a measurement" in line for line in RESULT["limitations"]))
        self.assertTrue(any("assumed" in line for line in RESULT["assumptions"]))
        self.assertTrue(no_nan(RESULT))
        for key in ("inputs", "input_port", "converter", "filter", "loop_gain", "input_impedance_check", "load_step", "against_damping"):
            self.assertIn(key, RESULT)

    def test_negative_resistance(self):
        port = RESULT["input_port"]
        self.assertAlmostEqual(v(port["power"]), 30.0, places=12)
        self.assertAlmostEqual(v(port["input_current"]), 1.25, places=12)
        self.assertAlmostEqual(v(port["negative_resistance"]), -V_IN ** 2 / 30.0, places=12)
        self.assertAlmostEqual(v(port["negative_resistance"]), -19.2, places=12)
        self.assertAlmostEqual(v(port["negative_resistance"]), -R / D ** 2, places=12)
        self.assertAlmostEqual(1.0 / v(port["slope"]), -19.2, places=6)
        # One volt more at the input and the current falls: 30 W / 25 V.
        self.assertAlmostEqual(v(port["current_one_volt_higher"]), 1.2, places=12)
        self.assertLess(v(port["current_one_volt_higher"]), v(port["input_current"]))

    def test_filter_corner_and_characteristic_resistance(self):
        data = RESULT["filter"]
        self.assertAlmostEqual(v(data["corner"]), 1.0 / (2.0 * math.pi * math.sqrt(L_F * C_F)), places=6)
        self.assertAlmostEqual(v(data["corner"]), 4949.5, delta=0.1)
        self.assertAlmostEqual(v(data["characteristic_resistance"]), math.sqrt(L_F / C_F), places=12)
        self.assertAlmostEqual(v(data["damping_capacitance_ratio"]), C_D / C_F, places=12)

    def test_peaks_of_the_filter_impedance_are_the_circuit_recomputed(self):
        for key, damped in (("without_damping", False), ("with_damping", True)):
            row = RESULT["filter"][key]
            grid = [v(row["peak_frequency"]) * (1.0 + k * 1e-5) for k in range(-3000, 3001)] if not damped else cc.log_frequencies(100.0, 5e4, 3000)
            best = max(abs(z_filter(f, damped)) for f in grid)
            self.assertAlmostEqual(v(row["peak"]) / best, 1.0, delta=1e-4)
            self.assertAlmostEqual(abs(z_filter(v(row["peak_frequency"]), damped)), v(row["peak"]), delta=1e-6 * v(row["peak"]))
            self.assertAlmostEqual(abs(z_constant_duty(v(row["peak_frequency"]))), v(row["constant_duty_there"]), places=9)
        bare, damped = RESULT["filter"]["without_damping"], RESULT["filter"]["with_damping"]
        # Without damping the peak is close to the characteristic resistance squared over the capacitor's series resistance.
        self.assertAlmostEqual(v(bare["peak"]), (L_F / C_F) / R_F, delta=0.01 * v(bare["peak"]))
        self.assertAlmostEqual(v(bare["peak_frequency"]), v(RESULT["filter"]["corner"]), delta=1.0)
        self.assertTrue(bare["exceeds_output_held"])
        self.assertFalse(damped["exceeds_output_held"])
        self.assertLess(v(damped["peak"]), v(RESULT["filter"]["characteristic_resistance"]))
        self.assertLess(v(damped["peak_frequency"]), v(RESULT["filter"]["corner"]))

    def test_converter_impedances_are_the_circuit_recomputed(self):
        for row in RESULT["converter"]["at"]:
            f = v(row["frequency"])
            z_d = z_constant_duty(f)
            self.assertAlmostEqual(v(row["constant_duty"]["magnitude"]), abs(z_d), places=9)
            self.assertAlmostEqual(v(row["constant_duty"]["phase"]), math.degrees(cmath.phase(z_d)), places=9)
            loop = compensator(f) * plant_with_source(f, 0.0) / RAMP
            self.assertAlmostEqual(v(row["loop_gain"]), abs(loop), delta=1e-9 * abs(loop))
            closed = 1.0 / (1.0 / (z_d * (1.0 + loop)) + loop / (-19.2 * (1.0 + loop)))
            self.assertAlmostEqual(v(row["closed_loop"]["magnitude"]), abs(closed), places=9)
            self.assertAlmostEqual(v(row["closed_loop"]["phase"]), math.degrees(cmath.phase(closed)), places=9)
        low = RESULT["converter"]["constant_duty_minimum"]
        self.assertAlmostEqual(v(low["frequency"]), v(RESULT["converter"]["resonance"]), delta=0.01 * v(low["frequency"]))
        self.assertAlmostEqual(v(low["impedance"]), min(abs(z_constant_duty(f)) for f in cc.log_frequencies(1e3, 2e3, 20000)), places=5)

    def test_loop_gain_with_the_filter_by_another_road(self):
        for f in (300.0, 1.4e3, 4.9e3, 4949.48, 5.2e3, 1e4, 3e4):
            for damped, source in ((False, lab.BARE), (True, lab.DAMPED)):
                mine = compensator(f) * plant_with_source(f, z_filter(f, damped)) / RAMP
                self.assertAlmostEqual(abs(lab.loop_gain(2j * math.pi * f, source) / mine - 1.0), 0.0, places=9)
                self.assertAlmostEqual(abs(lab.direct_loop_gain(2j * math.pi * f, source) / mine - 1.0), 0.0, places=9)
        check = RESULT["loop_gain"]
        self.assertLess(v(check["correction_against_direct_solution"]["largest_relative_difference"]), 1e-9)
        self.assertLess(v(check["input_admittance_against_direct_solution"]["largest_relative_difference"]), 1e-9)

    def test_the_three_cases(self):
        none, bare, damped = case("no filter"), case("filter without damping"), case("filter with damping")
        self.assertAlmostEqual(v(none["phase_margin"]), 66.17, delta=0.01)
        self.assertAlmostEqual(v(none["crossover"]), 10e3, delta=1.0)
        self.assertAlmostEqual(v(bare["phase_margin"]), -291.01, delta=0.02)
        self.assertAlmostEqual(v(damped["phase_margin"]), 68.03, delta=0.01)
        self.assertEqual([row["unstable_roots"] for row in (none, bare, damped)], [0, 2, 0])
        self.assertEqual([row["verdict"] for row in (none, bare, damped)], ["stable", "unstable", "stable"])
        for row in (none, bare, damped):
            self.assertEqual(row["unity_crossings"], 1)
            self.assertTrue(row["phase_margin_gives_the_verdict"])
            self.assertEqual(row["time_simulation"]["verdict"], row["verdict"])
        self.assertAlmostEqual(v(bare["largest_change_of_loop_gain"]["change"]), 21.77, delta=0.01)
        self.assertAlmostEqual(v(damped["largest_change_of_loop_gain"]["change"]), -2.55, delta=0.01)   # lowered

    def test_margins_are_the_loop_gain_recomputed(self):
        for name, damped in (("filter without damping", False), ("filter with damping", True)):
            row = case(name)
            f = v(row["crossover"])
            loop = compensator(f) * plant_with_source(f, z_filter(f, damped)) / RAMP
            self.assertAlmostEqual(abs(loop), 1.0, delta=1e-3)
            # The phase at the crossover, up to whole turns: the count of the turns is the lab's.
            phase = math.degrees(cmath.phase(loop))
            self.assertAlmostEqual((v(row["phase_margin"]) - 180.0 - phase + 180.0) % 360.0 - 180.0, 0.0, delta=0.05)
        # Without damping the phase at the crossover lies one whole turn below what it is with damping, give or take a few degrees.
        self.assertAlmostEqual(v(case("filter with damping")["phase_margin"]) - v(case("filter without damping")["phase_margin"]), 360.0, delta=3.0)

    def test_unstable_root(self):
        root = RESULT["loop_gain"]["unstable_root"]
        s = complex(v(root["growth_rate"]), 2.0 * math.pi * v(root["frequency"]))
        z = 1.0 / (1.0 / (s * L_F) + 1.0 / (R_F + 1.0 / (s * C_F)))
        self.assertLess(abs(1.0 + z * lab.closed_loop_input_admittance(s)), 1e-6)
        self.assertLess(abs(1.0 + lab.loop_gain(s, lab.BARE)), 1e-6)   # the same root, seen from the loop
        self.assertGreater(v(root["growth_rate"]), 0.0)
        self.assertAlmostEqual(v(root["frequency"]), v(RESULT["filter"]["corner"]), delta=0.05 * v(root["frequency"]))
        self.assertAlmostEqual(v(root["time_to_double"]), math.log(2.0) / v(root["growth_rate"]), places=12)

    def test_input_impedance_measured_in_time(self):
        check = RESULT["input_impedance_check"]
        self.assertEqual([v(row["frequency"]) for row in check["at"]], [500.0, 2e3, 20e3])
        for row in check["at"]:
            self.assertLess(v(row["averaged"]["relative_difference"]), 0.02)
            if v(row["frequency"]) <= v(check["switched_circuit_checked_up_to"]):
                self.assertLess(v(row["switched"]["relative_difference"]), 0.05)
        # At low frequency the port is the negative resistance; the switched circuit shows it.
        low = check["at"][0]
        self.assertAlmostEqual(v(low["switched"]["magnitude"]), 19.2, delta=0.2)
        self.assertAlmostEqual(abs(v(low["switched"]["phase"])), 180.0, delta=8.0)
        # A fifth of the switching frequency is beyond the averaged model: the lab reports the gap and does not hide it.
        self.assertGreater(v(check["at"][2]["switched"]["relative_difference"]), 0.15)

    def test_a_finer_time_step_brings_the_averaged_circuit_to_the_formula(self):
        f = 5e3
        formula = 1.0 / lab.closed_loop_input_admittance(2j * math.pi * f)
        errors = []
        for steps in (50, 200):
            trace = lab.run(None, 30 * 20, sine=(0.5, f), measure_from=20 * 20, steps_per_period=steps)
            errors.append(abs(trace["impedance"] - formula) / abs(formula))
        self.assertLess(errors[1], 0.4 * errors[0])
        self.assertLess(errors[1], 0.02)

    def test_load_step(self):
        step = RESULT["load_step"]
        self.assertEqual((v(step["current_before"]), v(step["current_after"]), v(step["band"])), (2.5, 3.0, 5e-3))
        self.assertAlmostEqual(1e3 * v(step["no_filter"]["switched"]["dip"]), 60.5, delta=0.05)
        self.assertAlmostEqual(1e6 * v(step["no_filter"]["switched"]["recovery"]), 450.0, delta=0.5)
        self.assertAlmostEqual(1e3 * v(step["with_damping"]["switched"]["dip"]), 62.0, delta=0.05)
        self.assertAlmostEqual(1e6 * v(step["with_damping"]["switched"]["recovery"]), 450.0, delta=0.5)
        self.assertEqual(sorted(step["no_filter"]), ["switched"])   # without a filter only the switched circuit is run
        for name, kind in (("no_filter", "switched"), ("with_damping", "averaged"), ("with_damping", "switched")):
            if True:
                row = step[name][kind]
                self.assertEqual(row["verdict"], "stable")
                self.assertFalse(row["control_reaches_limit"])
                self.assertLess(v(row["swing_third_ms"]), 1e-5)
        for kind in ("averaged", "switched"):
            row = step["without_damping"][kind]
            self.assertEqual(row["verdict"], "unstable")
            self.assertIsNone(row["recovery"])
            self.assertFalse(row["control_reaches_limit"])           # still in the linear range after 3 ms
            self.assertGreater(v(row["swing_third_ms"]), 1.8 * v(row["swing_second_ms"]))
            self.assertGreater(v(row["swing_third_ms"]), 0.1)

    def test_growth_in_time_is_that_of_the_unstable_root(self):
        growth = RESULT["load_step"]["growth"]
        self.assertAlmostEqual(v(growth["measured_growth_rate"]) / v(growth["root_growth_rate"]), 1.0, delta=0.1)
        self.assertAlmostEqual(1e3 * v(growth["time_to_double"]), 1.0, delta=0.01)
        # The root is that of the operating point after the step (3 A), where the negative resistance is smaller.
        self.assertGreater(v(growth["root_growth_rate"]), v(RESULT["loop_gain"]["unstable_root"]["growth_rate"]))
        self.assertAlmostEqual(lab.regulated_impedance(cc.Plant(load=4.0)), -16.0, places=12)
        # The oscillation in time has the frequency of the root: count its turns in the third millisecond.
        response = lab.step_response(lab.BARE, False)
        late = [value - 12.0 for t, value in zip(response["time"], response["v_out"]) if t > 2e-3]
        mean = sum(late) / len(late)
        crossings = sum(1 for a, b in zip(late, late[1:]) if (a - mean) < 0.0 <= (b - mean))
        self.assertAlmostEqual(crossings / 1e-3, v(growth["root_frequency"]), delta=1100.0)

    def test_rows_of_the_interactive_figure(self):
        rows = RESULT["against_damping"]
        self.assertEqual([v(row["damping_resistance"]) for row in rows], list(lab.DAMPING_STEPS))
        self.assertIn(R_D, lab.DAMPING_STEPS)
        self.assertLessEqual(len(rows), 12)
        default = rows[lab.DAMPING_STEPS.index(R_D)]
        self.assertEqual(default["peak"], RESULT["filter"]["with_damping"]["peak"])
        self.assertEqual(v(default["largest_change_of_loop_gain"]), v(case("filter with damping")["largest_change_of_loop_gain"]["change"]))
        for row in rows:
            resistance = v(row["damping_resistance"])
            grid = cc.log_frequencies(100.0, 5e4, 4000)
            best = max(abs(parallel(2j * math.pi * f * L_F, R_F + 1.0 / (2j * math.pi * f * C_F), resistance + 1.0 / (2j * math.pi * f * C_D))) for f in grid)
            self.assertAlmostEqual(v(row["peak"]) / best, 1.0, delta=2e-3)
            self.assertEqual(row["verdict"], "stable" if row["unstable_roots"] == 0 else "unstable")


class Trends(unittest.TestCase):
    def test_the_peak_has_a_minimum_between_too_little_and_too_much_resistance(self):
        peaks = [v(row["peak"]) for row in RESULT["against_damping"]]
        lowest = peaks.index(min(peaks))
        self.assertEqual(lab.DAMPING_STEPS[lowest], R_D)
        self.assertEqual(peaks[:lowest + 1], sorted(peaks[:lowest + 1], reverse=True))
        self.assertEqual(peaks[lowest:], sorted(peaks[lowest:]))
        # A finer search finds no much better resistance than the assumed one.
        finer = min(lab.impedance_peak(lab.BARE.with_damping(C_D, 0.4 + 0.02 * k))[0] for k in range(41))
        self.assertGreater(finer, 0.97 * min(peaks))

    def test_too_little_resistance_moves_the_peak_to_the_corner_with_both_capacitors(self):
        row = RESULT["against_damping"][0]
        self.assertAlmostEqual(v(row["peak_frequency"]), 1.0 / (2.0 * math.pi * math.sqrt(L_F * (C_F + C_D))), delta=0.02 * v(row["peak_frequency"]))
        self.assertAlmostEqual(v(RESULT["against_damping"][-1]["peak_frequency"]), v(RESULT["filter"]["corner"]), delta=5.0)

    def test_too_much_resistance_ends_in_instability_and_the_time_simulation_agrees(self):
        verdicts = [row["verdict"] for row in RESULT["against_damping"]]
        self.assertEqual(verdicts, ["stable"] * 8 + ["unstable"] * 2)
        for resistance, verdict in zip(lab.DAMPING_STEPS, verdicts):
            source = lab.BARE.with_damping(C_D, resistance)
            trace = lab.run(source, 2 + 500, load_after=4.0, step_period=2, steps_per_period=50)
            late = [value for value in trace["v_out"][302:]]
            early = [value for value in trace["v_out"][102:302]]
            growing = lab.spread(late) > lab.spread(early)
            self.assertEqual("unstable" if growing else "stable", verdict, resistance)

    def test_a_peak_above_the_negative_resistance_need_not_be_unstable(self):
        # The impedance rule is on the safe side: at 30 Ohm the peak exceeds 19.2 Ohm and the loop still holds.
        row = RESULT["against_damping"][lab.DAMPING_STEPS.index(30.0)]
        self.assertGreater(v(row["peak"]), 19.2)
        self.assertEqual(row["verdict"], "stable")

    def test_a_larger_filter_capacitor_lowers_the_peak_and_the_change(self):
        small = lab.analyse(simulate=False)
        large = lab.analyse(filter_capacitance=220e-6, damping_capacitance=1000e-6, damping_resistance=0.25, simulate=False)
        self.assertLess(v(large["filter"]["with_damping"]["peak"]), 0.5 * v(small["filter"]["with_damping"]["peak"]))
        self.assertLess(abs(v(large["loop_gain"]["cases"][2]["largest_change_of_loop_gain"]["change"])),
                        abs(v(small["loop_gain"]["cases"][2]["largest_change_of_loop_gain"]["change"])))

    def test_closed_loop_impedance_runs_from_the_negative_resistance_to_the_open_loop_impedance(self):
        low = 1.0 / lab.closed_loop_input_admittance(2j * math.pi * 10.0)
        self.assertAlmostEqual(abs(low), 19.2, delta=0.01)
        self.assertAlmostEqual(abs(math.degrees(cmath.phase(low))), 180.0, delta=0.5)
        f = 1e8  # the formula's own limit, reached only far beyond the range in which the averaged model holds
        high = 1.0 / lab.closed_loop_input_admittance(2j * math.pi * f)
        self.assertAlmostEqual(abs(high / z_constant_duty(f) - 1.0), 0.0, delta=0.01)
        magnitudes = [abs(1.0 / lab.closed_loop_input_admittance(2j * math.pi * f)) for f in (100.0, 1e3, 1e4, 3e4)]
        self.assertEqual(magnitudes, sorted(magnitudes))
        # Inside that range the port is still far from the open-loop impedance: at 30 kHz the angles differ by more than 90 degrees.
        at = next(row for row in RESULT["converter"]["at"] if v(row["frequency"]) == 3e4)
        self.assertGreater(v(at["constant_duty"]["phase"]) - v(at["closed_loop"]["phase"]), 90.0)


class LimitingCases(unittest.TestCase):
    def test_a_filter_of_no_impedance_changes_nothing(self):
        tiny = lab.Filter(1e-12, 1.0, 1e-6)
        for f in (100.0, 1e3, 1e4):
            self.assertAlmostEqual(abs(lab.correction(2j * math.pi * f, tiny) - 1.0), 0.0, places=6)

    def test_a_large_source_impedance_turns_the_response_by_the_ratio_of_the_two_impedances(self):
        # Where the filter's impedance dwarfs both converter impedances the factor tends to Z_D / Z_N.
        s = 2j * math.pi * lab.BARE.corner
        z_o = lab.BARE.output_impedance(s)
        self.assertGreater(abs(z_o), 10.0 * 19.2)
        expected = PLANT_Z_D(s) / -19.2
        self.assertAlmostEqual(abs(lab.correction(s, lab.BARE) / expected - 1.0), 0.0, delta=0.2)

    def test_without_filter_the_run_is_the_shared_simulation(self):
        plant = cc.Plant()
        shared = cc.simulate(plant, lab.COMPENSATOR, 2.5e-3, (cc.Event(1.5e-3, "load", 4.0),), switched=True, refine=False)
        mine = lab.run(None, 250, load_after=4.0, step_period=150, switched=True, steps_per_period=200)
        for a, b in zip(shared.v_out, mine["v_out"]):
            self.assertAlmostEqual(a, b, places=9)
        averaged = cc.simulate(plant, lab.COMPENSATOR, 1e-3, (cc.Event(2e-5, "load", 4.0),), switched=False, refine=False)
        mine = lab.run(None, 100, load_after=4.0, step_period=2, switched=False, steps_per_period=200)
        for a, b in zip(averaged.v_out, mine["v_out"]):
            self.assertAlmostEqual(a, b, places=9)

    def test_with_the_filter_the_circuit_rests_at_its_operating_point(self):
        trace = lab.run(lab.DAMPED, 50)
        self.assertLess(max(abs(value - 12.0) for value in trace["v_out"]), 1e-9)

    def test_without_simulation_the_lab_says_what_it_skipped(self):
        result = lab.analyse(simulate=False)
        self.assertEqual(result["load_step"], {"executed": False, "reason": "--no-simulation"})
        self.assertEqual(result["input_impedance_check"], {"executed": False, "reason": "--no-simulation"})
        self.assertEqual(result["loop_gain"]["cases"][1]["time_simulation"], {"executed": False, "reason": "--no-simulation"})
        self.assertEqual(result["filter"], RESULT["filter"])
        self.assertEqual(result["against_damping"], RESULT["against_damping"])

    def test_deterministic(self):
        self.assertEqual(lab.analyse(simulate=False), lab.analyse(simulate=False))


def PLANT_Z_D(s: complex) -> complex:
    return z_constant_duty(s.imag / (2.0 * math.pi))


class OneDesign(unittest.TestCase):
    def test_operating_point_is_that_of_the_switching_cell(self):
        cell = switching_cell.analyse(simulate=False)
        self.assertAlmostEqual(v(cell["buck"]["output_voltage"]), v(RESULT["converter"]["v_out"]), places=12)
        self.assertAlmostEqual(v(cell["buck"]["inductor_current"]), v(RESULT["converter"]["load_current"]), places=12)
        self.assertEqual(v(cell["inputs"]["frequency"]), v(RESULT["converter"]["switching_frequency"]))
        self.assertAlmostEqual(v(RESULT["input_port"]["power"]), v(cell["buck"]["output_voltage"]) * v(cell["buck"]["inductor_current"]), places=12)

    def test_plant_and_loop_are_those_of_the_shared_model(self):
        shared = cc.Plant()
        self.assertEqual((shared.v_in, shared.duty, shared.inductance, shared.capacitance, shared.load, shared.esr, shared.frequency),
                         (V_IN, D, L, C, R, ESR, F_SW))
        self.assertEqual(lab.COMPENSATOR, cc.design_type3(shared, 10e3))
        self.assertEqual(v(RESULT["converter"]["resonance"]), shared.resonance)
        found = cc.margins(lambda s: cc.loop_gain(shared, cc.design_type3(shared, 10e3), s))
        self.assertAlmostEqual(found["phase_margin"], v(case("no filter")["phase_margin"]), places=9)
        self.assertEqual(f"{found['phase_margin']:.1f}", "66.2")
        for f in (100.0, 1e3, 1e4):
            self.assertAlmostEqual(abs(shared.input_impedance(2j * math.pi * f) - z_constant_duty(f)), 0.0, places=9)


class InvalidInputs(unittest.TestCase):
    def test_invalid_inputs_are_refused(self):
        for kwargs in ({"filter_inductance": 0.0}, {"filter_inductance": -1e-6}, {"filter_capacitance": 0.0}, {"filter_capacitance": math.nan},
                       {"filter_esr": -0.01}, {"filter_esr": 0.0}, {"damping_capacitance": 0.0}, {"damping_resistance": 0.0},
                       {"damping_resistance": math.inf}, {"filter_inductance": True}, {"damping_resistance": "1"}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(simulate=False, **kwargs)

    def test_the_message_names_what_is_wrong(self):
        with self.assertRaisesRegex(ValueError, "filter-inductance"):
            lab.analyse(filter_inductance=-1.0, simulate=False)
        with self.assertRaisesRegex(ValueError, "damping-resistance"):
            lab.analyse(damping_resistance=0.0, simulate=False)
        with self.assertRaisesRegex(ValueError, "filter-esr"):
            lab.analyse(filter_esr=0.0, simulate=False)
        with self.assertRaisesRegex(ValueError, "divide the switching frequency"):
            lab.measure_input_impedance(3e3, False)
        with self.assertRaisesRegex(ValueError, "or neither"):
            lab.Filter(damping_capacitance=1e-4)


class CommandLine(unittest.TestCase):
    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        # From an empty folder and with an empty environment: the script finds what it needs by itself.
        with tempfile.TemporaryDirectory() as folder:
            return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=180, cwd=folder, env={})

    def test_default_run_prints_the_result_as_json(self):
        done = self.run_cli()
        self.assertEqual(done.returncode, 0, done.stderr)
        data = json.loads(done.stdout)
        self.assertEqual(data["loop_gain"]["cases"], RESULT["loop_gain"]["cases"])
        self.assertEqual(data["load_step"]["with_damping"]["switched"]["dip"], RESULT["load_step"]["with_damping"]["switched"]["dip"])

    def test_options(self):
        done = self.run_cli("--damping-resistance", "0.2", "--no-simulation")
        self.assertEqual(done.returncode, 0, done.stderr)
        data = json.loads(done.stdout)
        self.assertEqual(data["inputs"]["damping_resistance"]["value"], 0.2)
        self.assertEqual(data["filter"]["with_damping"]["peak"], RESULT["against_damping"][1]["peak"])

    def test_invalid_input_exits_with_code_2(self):
        done = self.run_cli("--filter-capacitance", "-1")
        self.assertEqual(done.returncode, 2)
        self.assertIn("error: filter-capacitance", done.stderr)
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
