"""Tests of the five inverter labs and their shared model: default values, invariants, trends, limits, invalid
inputs and the command line. Cross-checks against AIPE-Electrical-Design and ngspice run when they are installed."""
import dataclasses
import importlib.util
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT / "labs/power-electronics"
sys.path.insert(0, str(LABS))

import inverter_core as core  # noqa: E402
import inverter_currents as currents_lab  # noqa: E402
import inverter_dq_current_loop as dq_lab  # noqa: E402
import inverter_spwm as spwm_lab  # noqa: E402
import inverter_switching_states as states_lab  # noqa: E402
import inverter_zero_sequence as zero_lab  # noqa: E402

HAVE_TOOL = importlib.util.find_spec("aipe_electrical") is not None
HAVE_NGSPICE = shutil.which("ngspice") is not None
OP = core.OperatingPoint()


def run_cli(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(LABS / script), *args], capture_output=True, text=True, timeout=120)


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(v) for v in value)
    return not isinstance(value, float) or math.isfinite(value)


class CoreTests(unittest.TestCase):
    def test_state_voltages_are_consistent_in_all_eight_states(self):
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    state = (a, b, c)
                    pole, line, phase = core.pole_voltages(state, 800.0), core.line_voltages(state, 800.0), core.phase_voltages(state, 800.0)
                    self.assertAlmostEqual(sum(line), 0.0)
                    self.assertAlmostEqual(sum(phase), 0.0)
                    common = core.common_mode_voltage(state, 800.0)
                    for k in range(3):
                        self.assertAlmostEqual(pole[k], phase[k] + common)
                    self.assertAlmostEqual(line[0], phase[0] - phase[1])
                    self.assertAlmostEqual(abs(core.space_vector(state, 800.0)), 0.0 if a == b == c else 1600.0 / 3.0)

    def test_clarke_is_amplitude_invariant(self):
        for degrees in (0, 17, 90, 211):
            theta = math.radians(degrees)
            alpha, beta = core.clarke(*(5.0 * math.cos(theta - lag) for lag in core.PHASE_LAGS))
            self.assertAlmostEqual(alpha, 5.0 * math.cos(theta))
            self.assertAlmostEqual(beta, 5.0 * math.sin(theta))

    def test_operating_point_matches_hand_calculation(self):
        self.assertAlmostEqual(OP.source_peak, math.sqrt(2.0) * 400.0 / math.sqrt(3.0))
        self.assertAlmostEqual(1.5 * OP.source_peak * OP.current_peak * 0.9, 10_000.0)
        drop = OP.omega * OP.l_phase * OP.current_peak
        expected = math.hypot(OP.source_peak + drop * math.sin(OP.phi), drop * math.cos(OP.phi))
        self.assertAlmostEqual(abs(OP.bridge_phasor), expected)
        self.assertAlmostEqual(OP.modulation_index, expected / 400.0)

    def test_leading_current_lowers_the_bridge_voltage(self):
        leading = dataclasses.replace(OP, leading=True)
        self.assertLess(leading.modulation_index, OP.modulation_index)
        self.assertLess(leading.bridge_angle * 0 + abs(leading.bridge_phasor), OP.source_peak + 1e-9)

    def test_zero_sequence_is_common_and_lowers_the_peak(self):
        for scheme in ("thi", "svm"):
            for k in range(360):
                theta = math.radians(k + 0.5)
                plain, injected = core.references(1.0, theta, "spwm"), core.references(1.0, theta, scheme)
                self.assertAlmostEqual(plain[0] - plain[1], injected[0] - injected[1])
                self.assertAlmostEqual(plain[1] - plain[2], injected[1] - injected[2])
            self.assertAlmostEqual(zero_lab.reference_peak(1.0, scheme), math.sqrt(3.0) / 2.0, places=5)
        refs = core.references(1.0, 0.3, "svm")
        self.assertAlmostEqual(max(refs), -min(refs))

    def test_gate_windows_are_ordered_and_follow_the_duty_cycle(self):
        windows = core.gate_windows(0.8, 0.0, 201, 0)
        self.assertEqual(len(windows), 201)
        previous = 0.0
        for k, (on, off) in enumerate(windows):
            self.assertLessEqual(previous, on)
            self.assertLess(on, off)
            previous = off
            reference = 0.8 * math.cos(2.0 * math.pi * (k + 0.5) / 201)
            self.assertAlmostEqual((off - on) * 201, core.duty_cycle(reference), delta=0.01)
        self.assertLessEqual(previous, 1.0)

    def test_a_reference_that_touches_the_carrier_gives_no_pulse_there(self):
        # M = 1 with the peak of the reference on a vertex of the carrier: at the trough the on-window has no width,
        # at the peak it runs through the end of the period, and the fundamental is still M V_dc / 2.
        windows = core.gate_windows(1.0, 0.0, 9, 0)
        self.assertEqual(windows[4], (4.5 / 9.0, 4.5 / 9.0))
        self.assertEqual((windows[0][0], windows[-1][1]), (0.0, 1.0))
        for k, (on, off) in enumerate(windows):
            self.assertLessEqual(k / 9.0, on)
            self.assertLessEqual(on, off)
            self.assertLessEqual(off, (k + 1) / 9.0)
        self.assertAlmostEqual(sum(off - on for on, off in windows), 0.5, places=9)
        self.assertAlmostEqual(abs(core.pole_harmonic(windows, 800.0, 1)), 400.0, delta=0.01)

    def test_fundamental_and_sidebands_match_closed_forms(self):
        windows = core.gate_windows(0.7, 0.4, 201, 0)
        self.assertAlmostEqual(abs(core.pole_harmonic(windows, 800.0, 1)), 0.7 * 400.0, places=6)
        for multiple, sideband in ((1, 0), (1, 2), (1, -2), (2, 1), (2, -1), (2, 3)):
            numeric = abs(core.pole_harmonic(windows, 800.0, multiple * 201 + sideband))
            self.assertAlmostEqual(numeric, core.spwm_sideband_peak(800.0, 0.7, multiple, sideband), places=5)
        for order in (2, 3, 5, 7, 50):
            self.assertLess(abs(core.pole_harmonic(windows, 800.0, order)), 1e-6)

    def test_bessel_function_values(self):
        self.assertAlmostEqual(core.bessel_j(0, 0.0), 1.0)
        self.assertAlmostEqual(core.bessel_j(0, 2.404825557695773), 0.0, places=12)
        self.assertAlmostEqual(core.bessel_j(1, 1.0), 0.4400505857449335, places=12)
        self.assertAlmostEqual(core.bessel_j(2, 3.0), 0.4860912605858911, places=12)

    def test_switched_solution_invariants(self):
        for scheme in core.SCHEMES:
            solution = core.solve(OP, scheme)
            self.assertEqual(len(solution.states), len(solution.times) - 1)
            for row in solution.currents[:: 97]:
                self.assertAlmostEqual(sum(row), 0.0, places=9)
            for phase in range(3):
                self.assertAlmostEqual(core.pl_mean(solution.phase_current(phase), OP.period), 0.0, places=9)
                self.assertAlmostEqual(solution.currents[0][phase], solution.currents[-1][phase], places=9)
            metrics = [core.phase_current_metrics(solution, phase) for phase in range(3)]
            self.assertAlmostEqual(metrics[0]["rms"], metrics[1]["rms"], places=4)
            self.assertAlmostEqual(metrics[0]["rms"], metrics[2]["rms"], places=4)
            link = core.dc_link(solution)
            self.assertAlmostEqual(link["avg"] * OP.v_dc, OP.power, delta=1e-3 * OP.power)

    def test_position_currents_add_up(self):
        solution = core.solve(OP)
        high, low = core.position_currents(solution, 0, True), core.position_currents(solution, 0, False)
        self.assertAlmostEqual(high["forward_rms"] ** 2 + high["reverse_rms"] ** 2, high["position_rms"] ** 2)
        self.assertAlmostEqual(high["forward_rms"], low["forward_rms"], places=6)
        self.assertAlmostEqual(high["position_rms"] ** 2 + low["position_rms"] ** 2, core.phase_current_metrics(solution)["rms"] ** 2, places=6)
        self.assertAlmostEqual(3.0 * high["position_avg"], core.dc_link(solution)["avg"], places=6)

    def test_closed_forms_limits(self):
        unity = core.closed_form_currents(10.0, 1.0, 1.0)
        self.assertAlmostEqual(unity["forward_rms"] ** 2 + unity["reverse_rms"] ** 2, 25.0)
        self.assertAlmostEqual(unity["dc_link_avg"], 7.5)
        rectifier, inverter = core.closed_form_currents(10.0, 0.8, -0.9), core.closed_form_currents(10.0, 0.8, 0.9)
        self.assertAlmostEqual(rectifier["forward_avg"], inverter["reverse_avg"])
        self.assertAlmostEqual(rectifier["reverse_rms"], inverter["forward_rms"])
        self.assertAlmostEqual(core.closed_form_currents(10.0, 0.0, 1.0)["capacitor_rms"], 0.0)
        ratios = [core.closed_form_currents(1.0, m / 100.0, 1.0)["capacitor_rms"] * math.sqrt(2.0) for m in range(1, 116)]
        self.assertAlmostEqual(max(ratios), 0.65, delta=0.005)

    def test_invalid_operating_points_are_refused(self):
        for bad in ({"v_dc": 0.0}, {"v_dc": float("nan")}, {"v_ll_rms": -1.0}, {"power": 0.0}, {"power_factor": 0.0},
                    {"power_factor": 1.2}, {"pulses": 3}, {"pulses": 20.5}, {"l_phase": float("inf")}, {"f_out": True}):
            with self.assertRaises(ValueError, msg=str(bad)):
                core.OperatingPoint(**bad)
        with self.assertRaisesRegex(ValueError, "linear range"):
            core.solve(dataclasses.replace(OP, v_dc=620.0), "spwm")
        with self.assertRaisesRegex(ValueError, "scheme"):
            core.solve(OP, "dpwm")


class SwitchingStatesLabTests(unittest.TestCase):
    def test_default_values(self):
        result = states_lab.analyse()
        self.assertEqual(len(result["states"]), 8)
        v2 = next(s for s in result["states"] if s["name"] == "V2")
        self.assertEqual(v2["state"], {"a": 1, "b": 1, "c": 0})
        self.assertAlmostEqual(v2["line_voltages"]["bc"]["value"], 800.0)
        self.assertAlmostEqual(v2["phase_voltages_vs_n"]["a"]["value"], 800.0 / 3.0)
        self.assertAlmostEqual(v2["phase_voltages_vs_n"]["c"]["value"], -1600.0 / 3.0)
        self.assertAlmostEqual(v2["common_mode_voltage_nO"]["value"], 400.0 / 3.0)
        self.assertAlmostEqual(v2["space_vector"]["angle"]["value"], 60.0)
        self.assertEqual(result["levels"]["line_voltage"]["value"], [-800.0, 0.0, 800.0])
        self.assertEqual(len(result["levels"]["phase_voltage_vs_n"]["value"]), 5)
        six = result["six_step"]
        self.assertAlmostEqual(six["phase_voltage_fundamental_peak"]["value"], 2.0 * 800.0 / math.pi)
        self.assertAlmostEqual(six["line_voltage_fundamental_rms"]["value"], math.sqrt(6.0) * 800.0 / math.pi)
        self.assertAlmostEqual(six["line_voltage_thd"]["value"], math.sqrt(math.pi ** 2 / 9.0 - 1.0))
        by_order = {h["order"]: h for h in six["harmonics"]}
        self.assertEqual(by_order[3]["line_voltage_rms"]["value"], 0.0)
        self.assertGreater(by_order[3]["pole_voltage_peak"]["value"], 100.0)
        for order in (5, 7, 11, 13):
            self.assertAlmostEqual(by_order[order]["line_voltage_rms"]["value"], by_order[1]["line_voltage_rms"]["value"] / order)
        self.assertTrue(no_nan(result))

    def test_the_state_table_follows_the_exported_order(self):
        self.assertEqual([states_lab.STATE_NAMES[state] for state in states_lab.STATES], [f"V{k}" for k in range(8)])
        rows = states_lab.analyse()["states"]
        self.assertEqual([tuple(row["state"][leg] for leg in "abc") for row in rows], list(states_lab.STATES))

    def test_everything_scales_with_the_dc_link(self):
        base, lower = states_lab.analyse(800.0), states_lab.analyse(600.0)
        self.assertAlmostEqual(lower["six_step"]["line_voltage_fundamental_rms"]["value"] / base["six_step"]["line_voltage_fundamental_rms"]["value"], 0.75)
        self.assertAlmostEqual(lower["six_step"]["line_voltage_thd"]["value"], base["six_step"]["line_voltage_thd"]["value"])

    def test_invalid_input_and_cli(self):
        for bad in (0.0, -5.0, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                states_lab.analyse(bad)
        ok = run_cli("inverter_switching_states.py")
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(json.loads(ok.stdout)["model"], states_lab.MODEL)
        bad = run_cli("inverter_switching_states.py", "--v-dc", "-1")
        self.assertEqual(bad.returncode, 2)
        self.assertTrue(bad.stderr.startswith("error: "))


class SpwmLabTests(unittest.TestCase):
    def test_default_values(self):
        result = spwm_lab.analyse()
        point = result["operating_point"]
        self.assertAlmostEqual(point["modulation_index"]["value"], 0.8368683651742604, places=12)
        self.assertAlmostEqual(point["phase_current_peak"]["value"], 22.68046058132572, places=10)
        self.assertAlmostEqual(point["bridge_phase_voltage_peak"]["value"], 334.7473460697042, places=9)
        self.assertAlmostEqual(result["linear_range"]["line_voltage_rms_at_limit"]["value"], 800.0 * math.sqrt(3.0 / 8.0))
        self.assertAlmostEqual(result["linear_range"]["fraction_of_six_step_at_limit"]["value"], math.pi / 4.0)
        self.assertAlmostEqual(result["fundamental"]["pole_voltage_peak_from_switching_instants"]["value"], 334.7473460697, places=6)
        orders = {g["order"]: g for g in result["harmonics"]["carrier_groups"]}
        self.assertEqual(orders[201]["line_voltage_rms"]["value"], 0.0)
        self.assertEqual(orders[399]["line_voltage_rms"]["value"], 0.0)
        self.assertAlmostEqual(orders[199]["line_voltage_rms"]["value"], orders[203]["line_voltage_rms"]["value"], places=3)
        self.assertEqual(result["harmonics"]["largest_line_voltage_harmonic_below_half_the_carrier"]["value"], 0.0)
        self.assertAlmostEqual(result["current_ripple"]["ripple_rms"]["value"], 0.7385, places=4)
        self.assertTrue(no_nan(result))

    def test_the_sweep_over_the_modulation_index(self):
        result = spwm_lab.analyse()
        rows = result["against_modulation_index"]
        indices = [row["modulation_index"]["value"] for row in rows]
        self.assertEqual(indices, sorted({*spwm_lab.MODULATION_STEPS, OP.modulation_index}))
        self.assertEqual([row["is_the_operating_point"] for row in rows], [m == OP.modulation_index for m in indices])
        for row in rows:
            m_index = row["modulation_index"]["value"]
            self.assertAlmostEqual(row["pole_voltage_fundamental_peak"]["value"], m_index * 400.0, places=6)
            self.assertAlmostEqual(row["line_voltage_fundamental_rms"]["value"], m_index * 800.0 * math.sqrt(3.0 / 8.0), places=6)
            self.assertAlmostEqual(row["duty_cycle_smallest"]["value"] + row["duty_cycle_largest"]["value"], 1.0)
            self.assertAlmostEqual(row["duty_cycle_largest"]["value"], core.duty_cycle(m_index))
        own = next(row for row in rows if row["is_the_operating_point"])
        self.assertAlmostEqual(own["line_voltage_fundamental_rms"]["value"], result["fundamental"]["line_voltage_rms_from_switching_instants"]["value"], places=9)
        self.assertAlmostEqual(rows[-1]["line_voltage_fundamental_rms"]["value"], result["linear_range"]["line_voltage_rms_at_limit"]["value"], places=6)
        # Another operating point is one row of its own sweep, in its place.
        lower_bus = spwm_lab.modulation_sweep(dataclasses.replace(OP, v_dc=700.0))
        self.assertEqual([row["is_the_operating_point"] for row in lower_bus], [False, False, False, True, False])

    def test_line_voltage_rms_equals_the_sum_of_its_harmonics(self):
        low = dataclasses.replace(OP, pulses=21)
        rows = spwm_lab.harmonic_spectrum(low, max_order=6000)
        self.assertAlmostEqual(math.sqrt(sum(r["line_rms"] ** 2 for r in rows)), spwm_lab.line_voltage_rms(low), delta=3.0)

    def test_trends(self):
        base = spwm_lab.analyse()
        lower_bus = spwm_lab.analyse(dataclasses.replace(OP, v_dc=700.0))
        self.assertAlmostEqual(lower_bus["operating_point"]["modulation_index"]["value"], base["operating_point"]["modulation_index"]["value"] * 800.0 / 700.0)
        fewer = spwm_lab.analyse(dataclasses.replace(OP, pulses=99))
        ratio = fewer["current_ripple"]["ripple_rms"]["value"] / base["current_ripple"]["ripple_rms"]["value"]
        self.assertAlmostEqual(ratio, 201.0 / 99.0, delta=0.05)
        bigger = spwm_lab.analyse(dataclasses.replace(OP, l_phase=5e-3, v_dc=900.0))
        self.assertLess(bigger["current_ripple"]["ripple_rms"]["value"], 0.6 * spwm_lab.analyse(dataclasses.replace(OP, v_dc=900.0))["current_ripple"]["ripple_rms"]["value"])

    def test_overmodulation_is_refused_and_cli(self):
        with self.assertRaisesRegex(ValueError, "linear range"):
            spwm_lab.analyse(dataclasses.replace(OP, v_dc=600.0))
        ok = run_cli("inverter_spwm.py", "--pulses", "99")
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(json.loads(ok.stdout)["inputs"]["pulses_per_fundamental_period"], 99)
        bad = run_cli("inverter_spwm.py", "--v-dc", "600")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("linear range", bad.stderr)

    def test_tool_section_reports_itself(self):
        section = spwm_lab.analyse()["aipe_electrical"]
        if HAVE_TOOL:
            self.assertTrue(section["available"])
        else:
            self.assertFalse(section["available"])
            self.assertIn("not installed", section["skipped"])

    @unittest.skipUnless(HAVE_TOOL, "aipe_electrical (AIPE-Electrical-Design v0.6.0) is not installed")
    def test_agrees_with_aipe_electrical(self):
        comparison = spwm_lab.analyse()["aipe_electrical"]["comparison"]
        for name, row in comparison.items():
            self.assertLess(abs(row["relative_difference"]), 1e-5, name)


class ZeroSequenceLabTests(unittest.TestCase):
    def test_default_values(self):
        result = zero_lab.analyse()
        schemes = result["schemes"]
        self.assertAlmostEqual(schemes["spwm"]["modulation_index_limit"]["value"], 1.0)
        for scheme in ("thi", "svm"):
            self.assertAlmostEqual(schemes[scheme]["modulation_index_limit"]["value"], 2.0 / math.sqrt(3.0))
            self.assertAlmostEqual(schemes[scheme]["line_voltage_rms_at_limit"]["value"], 800.0 / math.sqrt(2.0))
            self.assertAlmostEqual(schemes[scheme]["minimum_dc_link_voltage_for_this_point"]["value"], math.sqrt(3.0) * abs(OP.bridge_phasor))
            self.assertEqual(schemes[scheme]["line_voltage_third_harmonic_rms"]["value"], 0.0)
            self.assertGreater(schemes[scheme]["pole_voltage_third_harmonic_peak"]["value"], 50.0)
            self.assertLess(schemes[scheme]["phase_current_ripple_rms"]["value"], schemes["spwm"]["phase_current_ripple_rms"]["value"])
        self.assertAlmostEqual(schemes["thi"]["pole_voltage_third_harmonic_peak"]["value"], OP.modulation_index * 400.0 / 6.0, places=3)
        self.assertEqual(schemes["spwm"]["pole_voltage_third_harmonic_peak"]["value"], 0.0)
        lines = [schemes[s]["line_voltage_fundamental_rms"]["value"] for s in core.SCHEMES]
        self.assertLess(max(lines) - min(lines), 0.05)
        self.assertAlmostEqual(result["gain_in_linear_range"]["value"], 0.1547, places=4)
        self.assertEqual(result["sagging_dc_link"]["reachable"], {"spwm": False, "thi": True, "svm": True})
        self.assertFalse(result["aipe_electrical"]["available"])
        self.assertTrue(no_nan(result))

    def test_the_three_references_at_the_lower_dc_link(self):
        sag = zero_lab.analyse()["sagging_dc_link"]
        rows, needed = sag["by_scheme"], sag["modulation_index_needed"]["value"]
        self.assertEqual([row["scheme"] for row in rows], list(zero_lab.SCHEMES))
        for row in rows:
            self.assertEqual(row["reference_peak"]["value"], sag["reference_peak"][row["scheme"]]["value"])
            self.assertEqual(row["inside_carrier_range"], sag["reachable"][row["scheme"]])
            self.assertEqual(row["inside_carrier_range"], row["reference_peak"]["value"] <= 1.0)
        sine, third, minmax = rows
        self.assertAlmostEqual(sine["reference_peak"]["value"], needed)
        self.assertEqual(sine["injected_signal_peak"]["value"], 0.0)
        self.assertAlmostEqual(third["injected_signal_peak"]["value"], needed / 6.0)
        self.assertAlmostEqual(minmax["injected_signal_peak"]["value"], needed / 4.0)
        for row in (third, minmax):  # both signals lower the peak to sqrt(3)/2 of the sine
            self.assertAlmostEqual(row["reference_peak"]["value"], math.sqrt(3.0) / 2.0 * needed, places=6)

    def test_space_vector_dwell_times(self):
        for degrees in (5, 20, 59, 61, 100, 185, 250, 331):
            theta = math.radians(degrees)
            vector, carried = zero_lab.space_vector_dwell(0.9, theta), zero_lab.carrier_dwell(0.9, theta, "svm")
            self.assertAlmostEqual(vector["d0"], carried["d_000"] + carried["d_111"])
            self.assertAlmostEqual(carried["d_000"], carried["d_111"])
            self.assertAlmostEqual(vector["d1"] + vector["d2"], carried["d_one_leg_high"] + carried["d_two_legs_high"])
        # The vector built from the dwell times is the reference vector.
        theta, m_index, v_dc = math.radians(20.0), 0.9, 800.0
        dwell = zero_lab.space_vector_dwell(m_index, theta)
        built = dwell["d1"] * core.space_vector((1, 0, 0), v_dc) + dwell["d2"] * core.space_vector((1, 1, 0), v_dc)
        self.assertAlmostEqual(abs(built), m_index * v_dc / 2.0)
        self.assertAlmostEqual(math.atan2(built.imag, built.real), theta)
        limit = zero_lab.space_vector_dwell(2.0 / math.sqrt(3.0), math.radians(30.0))
        self.assertAlmostEqual(limit["d0"], 0.0)

    def test_limits_and_cli(self):
        with self.assertRaisesRegex(ValueError, "linear range"):
            zero_lab.analyse(dataclasses.replace(OP, v_dc=570.0))
        with self.assertRaises(ValueError):
            zero_lab.analyse(OP, sag_v_dc=0.0)
        only_injection = zero_lab.analyse(dataclasses.replace(OP, v_dc=620.0), sag_v_dc=600.0)
        self.assertFalse(only_injection["schemes"]["spwm"]["within_linear_range"])
        self.assertIn("skipped", only_injection["schemes"]["spwm"])
        ok = run_cli("inverter_zero_sequence.py", "--sag-v-dc", "570")
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(json.loads(ok.stdout)["sagging_dc_link"]["reachable"], {"spwm": False, "thi": False, "svm": False})
        bad = run_cli("inverter_zero_sequence.py", "--v-dc", "500")
        self.assertEqual(bad.returncode, 2)
        self.assertTrue(bad.stderr.startswith("error: "))


class CurrentsLabTests(unittest.TestCase):
    def test_default_values(self):
        result = currents_lab.analyse(run_ngspice=False)
        position = result["switched_model"]["high_side_position"]
        self.assertAlmostEqual(position["forward_current_avg"]["value"], 5.6941, places=4)
        self.assertAlmostEqual(position["forward_current_rms"]["value"], 10.2289, places=4)
        self.assertAlmostEqual(position["reverse_current_avg"]["value"], 1.5275, places=4)
        self.assertAlmostEqual(position["reverse_current_rms"]["value"], 4.9245, places=4)
        self.assertAlmostEqual(result["switched_model"]["dc_link_capacitor_current_rms"]["value"], 9.2969, places=4)
        self.assertAlmostEqual(result["closed_forms"]["dc_link_current_avg"]["value"], 12.5)
        self.assertAlmostEqual(result["closed_forms"]["dc_link_capacitor_current_rms"]["value"], 9.2782, places=4)
        for name, difference in result["difference_closed_form_vs_switched_model"].items():
            self.assertLess(abs(difference["value"]), 0.0025, name)
        self.assertLess(result["operating_point"]["displacement_factor_at_bridge"]["value"], 0.9)
        self.assertEqual(result["ngspice"], {"executed": False, "skipped": "switched off with --no-ngspice"})
        loss = result["device_stress"]["conduction_loss_example"]
        self.assertTrue(loss["parameters_are_assumptions"])
        self.assertAlmostEqual(loss["mosfet_position"]["loss"]["value"], 0.040 * position["position_current_rms"]["value"] ** 2)
        self.assertAlmostEqual(loss["igbt_with_diode_position"]["loss"]["value"],
                               1.0 * position["forward_current_avg"]["value"] + 0.030 * position["forward_current_rms"]["value"] ** 2
                               + 1.2 * position["reverse_current_avg"]["value"] + 0.025 * position["reverse_current_rms"]["value"] ** 2)
        self.assertTrue(no_nan(result))

    def test_the_sweep_over_the_angle_of_lag(self):
        result = currents_lab.analyse(run_ngspice=False)
        rows = result["against_current_angle"]
        angles = [row["current_lag_angle"]["value"] for row in rows]
        self.assertEqual(angles, sorted({*currents_lab.LAG_ANGLES_DEG, math.degrees(OP.phi)}))
        own = next(row for row in rows if row["is_the_operating_point"])
        position = result["switched_model"]["high_side_position"]
        for key in ("forward_current_avg", "forward_current_rms", "reverse_current_avg", "reverse_current_rms"):
            self.assertEqual(own[key]["value"], position[key]["value"])
        for row in rows:
            # The same current amplitude at every angle; the power follows the cosine.
            self.assertAlmostEqual(row["phase_current_peak_fundamental"]["value"], OP.current_peak)
            self.assertAlmostEqual(row["power_factor_at_source"]["value"], math.cos(math.radians(row["current_lag_angle"]["value"])))
            self.assertAlmostEqual(row["power"]["value"], OP.power * row["power_factor_at_source"]["value"] / OP.power_factor, places=6)
            # Switch and diode together carry the rectified half wave; their difference is what M cos(phi) says.
            product = row["modulation_index_times_displacement_factor"]["value"]
            self.assertAlmostEqual(row["forward_current_avg"]["value"] + row["reverse_current_avg"]["value"], OP.current_peak / math.pi, delta=0.02)
            self.assertAlmostEqual(row["forward_current_avg"]["value"] - row["reverse_current_avg"]["value"], OP.current_peak * product / 4.0, delta=0.02)
        switch = [row["forward_current_avg"]["value"] for row in rows]
        diode = [row["reverse_current_avg"]["value"] for row in rows]
        self.assertEqual(switch, sorted(switch, reverse=True))
        self.assertEqual(diode, sorted(diode))
        self.assertLess(switch[-1] - diode[-1], 0.5)  # nearly reactive current: the two share almost equally

    def test_an_angle_outside_the_linear_range_is_skipped_not_refused(self):
        # At 676 V the operating point still fits; with the current further behind, the bridge voltage does not.
        rows = currents_lab.analyse(dataclasses.replace(OP, v_dc=676.0), run_ngspice=False)["against_current_angle"]
        self.assertNotIn("skipped", rows[1])
        self.assertIn("linear range", rows[-1]["skipped"])
        self.assertNotIn("forward_current_avg", rows[-1])
        self.assertGreater(rows[-1]["modulation_index"]["value"], 1.0)
        leading = currents_lab.angle_sweep(dataclasses.replace(OP, leading=True))
        self.assertTrue(leading[0]["is_the_operating_point"])
        self.assertLess(leading[0]["current_lag_angle"]["value"], 0.0)

    def test_trends(self):
        base = currents_lab.analyse(run_ngspice=False)["switched_model"]["high_side_position"]
        poor = currents_lab.analyse(dataclasses.replace(OP, power_factor=0.5), run_ngspice=False)["switched_model"]["high_side_position"]
        self.assertGreater(poor["reverse_current_avg"]["value"] / poor["forward_current_avg"]["value"],
                           base["reverse_current_avg"]["value"] / base["forward_current_avg"]["value"])
        for scheme in ("thi", "svm"):
            other = currents_lab.analyse(scheme=scheme, run_ngspice=False)
            self.assertAlmostEqual(other["switched_model"]["high_side_position"]["forward_current_rms"]["value"], base["forward_current_rms"]["value"], delta=0.02)
            self.assertFalse(other["aipe_electrical"]["available"])
            for difference in other["difference_closed_form_vs_switched_model"].values():
                self.assertLess(abs(difference["value"]), 0.005)  # the ripple differs between schemes, the closed forms do not

    def test_invalid_input_and_cli(self):
        with self.assertRaises(ValueError):
            currents_lab.analyse(r_on=0.0, run_ngspice=False)
        with self.assertRaises(ValueError):
            currents_lab.analyse(scheme="six-step", run_ngspice=False)
        ok = run_cli("inverter_currents.py", "--no-ngspice", "--scheme", "svm")
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertFalse(json.loads(ok.stdout)["ngspice"]["executed"])
        bad = run_cli("inverter_currents.py", "--no-ngspice", "--power-factor", "1.5")
        self.assertEqual(bad.returncode, 2)
        self.assertTrue(bad.stderr.startswith("error: "))

    @unittest.skipUnless(HAVE_TOOL, "aipe_electrical (AIPE-Electrical-Design v0.6.0) is not installed")
    def test_agrees_with_aipe_electrical(self):
        section = currents_lab.analyse(run_ngspice=False)["aipe_electrical"]
        self.assertEqual(section["model_version"], "0.6.0")
        for name, row in section["comparison"].items():
            self.assertLess(abs(row["relative_difference"]), 1e-9, name)

    @unittest.skipUnless(HAVE_TOOL and HAVE_NGSPICE, "needs aipe_electrical with its sim extra and ngspice")
    def test_agrees_with_the_executed_ngspice_circuit(self):
        section = currents_lab.analyse()["ngspice"]
        self.assertTrue(section["executed"], section)
        self.assertTrue(section["steady_state"])
        self.assertTrue(section["all_within_tolerance"])
        self.assertLess(section["largest_relative_difference"], 0.005)
        own = currents_lab.analyse(run_ngspice=False)["switched_model"]
        self.assertAlmostEqual(section["comparison"]["dc_link_capacitor_current_rms"]["ngspice"], own["dc_link_capacitor_current_rms"]["value"], delta=0.02)
        self.assertAlmostEqual(section["comparison"]["phase_current_rms"]["ngspice"], own["phase_current_rms"]["value"], delta=0.02)

    def test_without_ngspice_the_lab_says_what_it_skipped(self):
        section = currents_lab.ngspice_comparison(OP, "svm", True)
        self.assertFalse(section["executed"])
        self.assertIn("sine-triangle", section["skipped"])
        if not (HAVE_TOOL and HAVE_NGSPICE):
            section = currents_lab.ngspice_comparison(OP, "spwm", True)
            self.assertFalse(section["executed"])
            self.assertTrue(section["skipped"])


class DqCurrentLoopLabTests(unittest.TestCase):
    def test_transform_round_trip_and_power(self):
        theta = 1.234
        abc = (3.0, -1.0, -2.0)
        d, q_ = dq_lab.abc_to_dq(abc, theta)
        back = dq_lab.inverse_clarke(*dq_lab.inverse_park(d, q_, theta))
        for a, b in zip(abc, back):
            self.assertAlmostEqual(a, b)
        v_d, v_q = dq_lab.abc_to_dq(tuple(100.0 * math.cos(theta - lag) for lag in core.PHASE_LAGS), theta)
        self.assertAlmostEqual(v_d, 100.0)
        self.assertAlmostEqual(v_q, 0.0)
        behind = dq_lab.abc_to_dq(tuple(100.0 * math.cos(theta - 0.3 - lag) for lag in core.PHASE_LAGS), theta)
        self.assertLess(behind[1], 0.0)  # a lagging quantity has a negative q component

    def test_default_values(self):
        result = dq_lab.analyse()
        transform = result["transform"]
        self.assertAlmostEqual(transform["v_d"]["value"], OP.source_peak)
        self.assertEqual(transform["v_q"]["value"], 0.0)
        self.assertAlmostEqual(transform["i_d"]["value"], OP.current_peak * 0.9)
        self.assertAlmostEqual(transform["active_power"]["value"], 10_000.0)
        self.assertAlmostEqual(transform["reactive_power"]["value"], 10_000.0 * math.tan(math.acos(0.9)))
        self.assertAlmostEqual(transform["power_invariant_convention_for_comparison"]["v_d"]["value"], 400.0)
        state = result["steady_state"]
        self.assertAlmostEqual(state["modulation_index"]["value"], 0.8379, places=4)
        self.assertAlmostEqual(result["controller"]["kp"]["value"], 2.0 * math.pi * 502.5 * 2.5e-3)
        self.assertAlmostEqual(result["controller"]["ki"]["value"], 2.0 * math.pi * 502.5 * 0.02)
        self.assertAlmostEqual(result["margins"]["phase_margin"]["value"], 62.877, places=2)
        self.assertAlmostEqual(result["margins"]["gain_margin"]["value"], 10.054, places=2)
        self.assertAlmostEqual(result["margins"]["phase_margin_delay_estimate"]["value"], 63.0)
        step = result["step_response"]
        self.assertAlmostEqual(step["overshoot"]["value"], 0.0219, places=3)
        self.assertLess(step["i_q_peak_deviation_with_decoupling"]["value"], step["i_q_peak_deviation_without_decoupling"]["value"])
        self.assertTrue(step["within_sine_triangle_limit"])
        self.assertTrue(no_nan(result))

    def test_bandwidth_sweep_loses_phase_margin(self):
        sweep = dq_lab.analyse()["bandwidth_sweep"]
        margins = [row["phase_margin"]["value"] for row in sweep]
        self.assertEqual(margins, sorted(margins, reverse=True))
        self.assertTrue(all(row["stable"] for row in sweep[:4]))
        self.assertFalse(sweep[-1]["stable"])
        self.assertIsNone(sweep[-1]["step_overshoot"]["value"])
        for row in sweep[:3]:
            self.assertAlmostEqual(row["phase_margin"]["value"], row["phase_margin_delay_estimate"]["value"], delta=1.5)

    def test_step_response_sweep(self):
        result = dq_lab.analyse()
        rows = result["step_response_sweep"]
        self.assertEqual([row["crossover_target"] for row in rows], [f"f_sw / {n:g}" for n in dq_lab.STEP_DIVISORS])
        self.assertEqual([row["crossover_over_switching_frequency"]["value"] for row in rows], [1.0 / n for n in dq_lab.STEP_DIVISORS])
        default = next(row for row in rows if row["crossover_target"] == "f_sw / 20")
        for key in ("overshoot", "rise_time_10_90", "settling_time_2_percent", "i_q_peak_deviation_with_decoupling", "i_q_peak_deviation_without_decoupling"):
            self.assertEqual(default[key]["value"], result["step_response"][key]["value"], key)
        self.assertAlmostEqual(default["phase_margin"]["value"], result["margins"]["phase_margin"]["value"])
        self.assertAlmostEqual(default["kp"]["value"], result["controller"]["kp"]["value"])
        # Where the two sweeps meet they agree.
        bandwidth = {row["crossover_target"]: row for row in result["bandwidth_sweep"]}
        for row in rows:
            self.assertNotIn("skipped", row)
            if row["crossover_target"] in bandwidth:
                self.assertEqual(row["phase_margin"]["value"], bandwidth[row["crossover_target"]]["phase_margin"]["value"])
                self.assertEqual(row["overshoot"]["value"], bandwidth[row["crossover_target"]]["step_overshoot"]["value"])
        margins = [row["phase_margin"]["value"] for row in rows]
        overshoots = [row["overshoot"]["value"] for row in rows]
        self.assertEqual(margins, sorted(margins, reverse=True))
        self.assertEqual(overshoots, sorted(overshoots))
        rises = [row["rise_time_10_90"]["value"] for row in rows]
        self.assertEqual(rises, sorted(rises, reverse=True))
        self.assertTrue(no_nan(rows))

    def test_step_reaches_the_reference(self):
        w_c = 2.0 * math.pi * OP.f_sw / 20.0
        step = dq_lab.simulate_step(OP, 0.02, w_c * OP.l_phase, w_c * 0.02, 0.1, periods=400)
        _, i_d, i_q, _, _ = step["trace"][-1]
        target = dq_lab.steady_state(OP, 0.02)
        self.assertAlmostEqual(i_d, target["i_d"], places=3)
        self.assertAlmostEqual(i_q, target["i_q"], places=3)
        coupled = dq_lab.simulate_step(OP, 0.02, w_c * OP.l_phase, w_c * 0.02, 0.1, decoupling=False, periods=20000)
        self.assertAlmostEqual(coupled["trace"][-1][2], target["i_q"], places=2)

    def test_invalid_input_and_cli(self):
        for kwargs in ({"r_phase": 0.0}, {"crossover_hz": 6000.0}, {"crossover_hz": -1.0}, {"step_fraction": 0.0}, {"step_fraction": 2.0}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                dq_lab.analyse(**kwargs)
        ok = run_cli("inverter_dq_current_loop.py", "--crossover-hz", "1005", "--trace")
        self.assertEqual(ok.returncode, 0, ok.stderr)
        payload = json.loads(ok.stdout)
        self.assertAlmostEqual(payload["margins"]["phase_margin"]["value"], 35.05, places=1)
        self.assertEqual(payload["step_response"]["trace"]["columns"][0], "t_s")
        bad = run_cli("inverter_dq_current_loop.py", "--crossover-hz", "3000")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("diverges", bad.stderr)

    @unittest.skipUnless(HAVE_TOOL, "aipe_electrical (AIPE-Electrical-Design v0.6.0) is not installed")
    def test_agrees_with_aipe_electrical(self):
        for crossover in (None, 1005.0):
            comparison = dq_lab.analyse(crossover_hz=crossover)["aipe_electrical"]["comparison"]
            self.assertEqual(set(comparison), {"kp", "ki", "gain_crossover_hz", "phase_margin_deg", "gain_margin_db"})
            for name, row in comparison.items():
                self.assertLess(abs(row["relative_difference"]), 1e-4, name)


if __name__ == "__main__":
    unittest.main()
