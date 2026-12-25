"""Tests of the lab on probing a switching waveform: default values, the filters and the loop formula against
independent calculations, trends, limiting cases, agreement with the device and gate-drive labs of the running
design, invalid inputs and the command line."""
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

import device_core as dev  # noqa: E402
import device_switching as switching_lab  # noqa: E402
import gate_drive_high_side as high_side_lab  # noqa: E402
import practice_probing as lab  # noqa: E402

SCRIPT = LABS / "practice_probing.py"


def v(quantity: dict) -> float:
    return quantity["value"]


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


def sine(frequency: float, periods: int = 40, per_period: int = 200):
    time = tuple(k / (frequency * per_period) for k in range(periods * per_period + 1))
    return time, tuple(math.sin(2.0 * math.pi * frequency * t) for t in time)


def amplitude(values, per_period: int = 200) -> float:
    last = values[-2 * per_period:]
    return 0.5 * (max(last) - min(last))


class Defaults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def test_contract(self):
        r = self.r
        self.assertEqual(r["model"], "practice-probing-v1")
        self.assertEqual(r["validation_status"], "numerical-simulation")
        self.assertTrue(r["assumptions"] and r["limitations"])
        self.assertTrue(no_nan(r))
        self.assertEqual(v(r["inputs"]["chain_bandwidth"]), 50e6)
        self.assertEqual(r["running_design"]["true_peak_voltage"], {"value": dev.design_event("off").metrics["v_ds_peak"], "unit": "V"})
        self.assertEqual(lab.analyse(), r)   # deterministic

    def test_the_running_design_is_that_of_the_device_and_gate_drive_labs(self):
        run, off, on = self.r["running_design"], dev.design_event("off"), dev.design_event("on")
        self.assertEqual(v(run["true_peak_voltage"]), off.metrics["v_ds_peak"])
        self.assertEqual(v(run["true_rise_time_10_90"]), off.metrics["voltage_time_10_90"])
        self.assertEqual(v(run["true_voltage_slope_10_90"]), off.metrics["dv_dt"])
        self.assertEqual(v(run["loop_inductance"]), dev.L_LOOP)
        self.assertEqual(v(run["external_gate_resistance_turn_off"]), dev.R_G_OFF_EXT)
        self.assertEqual((v(run["gate_voltage_on"]), v(run["gate_voltage_off"])), (dev.MOSFET.v_gs_on, dev.MOSFET.v_gs_off))
        # The lab on switching, run with the sized gate resistance, reports the same edge and the same terminal energy.
        model = switching_lab.analyse(r_g=dev.R_G_OFF_EXT, average=False)["circuit_model"]["turn_off"]
        self.assertEqual(v(model["drain_voltage_peak"]), v(run["true_peak_voltage"]))
        self.assertEqual(v(model["voltage_edge_10_90"]), v(run["true_rise_time_10_90"]))
        self.assertAlmostEqual(v(model["energy_seen_at_terminals"]) / v(self.r["skew"]["turn_off_energy_at_terminals"]), 1.0, places=2)
        self.assertAlmostEqual(v(self.r["skew"]["turn_off_energy_at_terminals"]) / off.metrics["e_terminal"], 1.0, places=2)
        self.assertAlmostEqual(v(self.r["skew"]["turn_on_energy_at_terminals"]) / on.metrics["e_terminal"], 1.0, places=2)
        # Over a period the terminal energies sum to what the channel dissipates (the device lesson's statement).
        total = v(self.r["skew"]["turn_off_energy_at_terminals"]) + v(self.r["skew"]["turn_on_energy_at_terminals"])
        self.assertAlmostEqual(total / (off.metrics["e_channel"] + on.metrics["e_channel"]), 1.0, places=2)
        # The switch node of the high-side lab swings by the DC-link voltage, which is the common-mode step here.
        self.assertEqual(v(high_side_lab.analyse()["switch_node"]["swing"]), dev.V_DC)
        self.assertAlmostEqual(v(self.r["reference"]["common_mode_swing"]), dev.V_DC, delta=10.0)
        # The ringing frequency is that of the loop inductance and the output capacitance.
        self.assertAlmostEqual(v(run["circuit_ringing_frequency"]),
                               1.0 / (2.0 * math.pi * math.sqrt(dev.L_LOOP * dev.MOSFET.c_oss(dev.V_DC))), delta=1.0)

    def test_single_pole_relation(self):
        b = self.r["bandwidth"]
        self.assertAlmostEqual(v(b["rise_time_times_bandwidth"]), math.log(9.0) / (2.0 * math.pi), places=15)
        self.assertAlmostEqual(v(b["rise_time_times_bandwidth"]), 0.35, places=2)
        self.assertAlmostEqual(v(b["edge_content_up_to"]) * v(self.r["running_design"]["true_rise_time_10_90"]), v(b["rise_time_times_bandwidth"]), places=12)
        # A sinusoid at that bandwidth is shown with 95 %.
        self.assertAlmostEqual(lab.ringing_share(v(b["bandwidth_for_ringing_within_tolerance"]), v(self.r["running_design"]["circuit_ringing_frequency"])), 0.95, places=12)

    def test_low_pass_against_its_frequency_response(self):
        for frequency, bandwidth in ((50e6, 100e6), (109e6, 50e6), (10e6, 200e6)):
            time, wave = sine(frequency)
            shown = lab.low_pass(time, wave, bandwidth)
            self.assertAlmostEqual(amplitude(shown), lab.ringing_share(bandwidth, frequency), places=3)
        # A step, sampled finely: 10 to 90 % in ln(9) tau.
        time = tuple(k * 1e-12 for k in range(20001))
        step = (0.0,) + (1.0,) * 20000
        shown = lab.low_pass(time, step, 100e6)
        self.assertAlmostEqual(lab.rise_time(time, shown, 1.0) * 100e6, math.log(9.0) / (2.0 * math.pi), places=3)

    def test_quadrature_rule_against_the_exact_cascade(self):
        c = self.r["bandwidth"]["chain"]
        self.assertAlmostEqual(v(c["rise_time_by_quadrature"]), math.hypot(v(c["probe_rise_time"]), v(c["instrument_rise_time"])), places=18)
        # Exact, independently: the cascade simulated on a fine grid.
        time = tuple(k * 1e-12 for k in range(30001))
        step = (0.0,) + (1.0,) * 30000
        shown = lab.low_pass(time, lab.low_pass(time, step, lab.PROBE_BANDWIDTH), lab.INSTRUMENT_BANDWIDTH)
        self.assertAlmostEqual(lab.rise_time(time, shown, 1.0) / v(c["rise_time_exact"]), 1.0, places=3)
        # The rule is a few per cent short for two first-order stages, and exact when one stage dominates.
        self.assertTrue(-0.06 < v(c["quadrature_error"]) < 0.0)
        self.assertAlmostEqual(lab.cascade_rise_time(100e6, 1e13) * 100e6, lab.RISE_FACTOR, places=6)
        equal = lab.cascade_rise_time(100e6, 100e6)
        self.assertTrue(1.05 < equal / (math.sqrt(2.0) * lab.RISE_FACTOR / 100e6) < 1.10)   # two equal stages: the rule is 8 % short
        # The single-pole stand-in of the chain displays the peak of the exact cascade to a small fraction of a volt.
        self.assertAlmostEqual(v(c["displayed_peak_exact_cascade"]), v(c["displayed_peak_single_pole_stand_in"]), delta=0.1)

    def test_rows_against_bandwidth(self):
        rows, run = self.r["against_bandwidth"], self.r["running_design"]
        self.assertEqual([v(row["bandwidth"]) for row in rows], list(lab.CHAIN_BANDWIDTHS))
        self.assertLessEqual(len(rows), 12)
        peaks = [v(row["displayed_peak"]) for row in rows]
        rises = [v(row["displayed_rise_time"]) for row in rows]
        self.assertEqual(peaks, sorted(peaks))
        self.assertEqual(rises, sorted(rises, reverse=True))
        for row in rows:
            self.assertLess(v(row["displayed_peak"]), v(run["true_peak_voltage"]))
            self.assertAlmostEqual(v(row["peak_error"]), v(row["displayed_peak"]) - v(run["true_peak_voltage"]), places=9)
            self.assertGreater(v(row["displayed_rise_time"]), v(run["true_rise_time_10_90"]))
            # The quadrature rule is an upper estimate for this edge, within 5 %.
            self.assertTrue(0.0 <= v(row["rise_time_by_quadrature"]) / v(row["displayed_rise_time"]) - 1.0 < 0.05)
        # Limiting case: the widest chain shows the true edge.
        self.assertAlmostEqual(v(rows[-1]["displayed_peak"]), v(run["true_peak_voltage"]), delta=0.2)
        self.assertAlmostEqual(v(rows[-1]["displayed_rise_time"]) / v(run["true_rise_time_10_90"]), 1.0, places=3)
        self.assertEqual(self.r["bandwidth"]["now"], rows[1])
        self.assertEqual(lab.bandwidth_row(lab.CHAIN_BANDWIDTH), rows[1])

    def test_loop_inductance(self):
        g = self.r["ground_lead"]
        long, spring = g["long_lead"], g["spring_tip"]
        radius = 0.15 / (2.0 * math.pi)
        self.assertAlmostEqual(v(long["inductance"]), 4e-7 * math.pi * radius * (math.log(8.0 * radius / 0.5e-3) - 2.0), places=18)
        self.assertAlmostEqual(v(long["resonance"]), 1.0 / (2.0 * math.pi * math.sqrt(v(long["inductance"]) * 10e-12)), delta=1.0)
        # Against Neumann's integral with another sampling than the lab uses.
        r1, r2, n, total = radius, radius - 0.5e-3, 400000, 0.0
        for k in range(n):
            phi = math.pi * ((k + 0.5) / n) ** 2
            total += math.cos(phi) / math.sqrt(r1 * r1 + r2 * r2 - 2.0 * r1 * r2 * math.cos(phi)) * 2.0 * math.pi * (k + 0.5) / n / n
        neumann = 4e-7 * math.pi * r1 * r2 * total
        self.assertAlmostEqual(neumann / lab.loop_inductance_numerical(0.15, 0.5e-3), 1.0, places=3)
        self.assertAlmostEqual(v(long["inductance"]) / neumann, 1.0, delta=0.03)
        self.assertAlmostEqual(v(g["formula_against_neumann_integral"]["long_lead"]), v(long["inductance"]) / lab.loop_inductance_numerical(0.15, 0.5e-3) - 1.0, places=12)
        # The thin-wire formula is worse for the small loop of thick wire: its stated limit.
        self.assertGreater(v(g["formula_against_neumann_integral"]["spring_tip"]), v(g["formula_against_neumann_integral"]["long_lead"]))
        self.assertLess(v(g["formula_against_neumann_integral"]["spring_tip"]), 0.15)
        # Trends: a longer lead has more inductance, a thicker wire less.
        self.assertGreater(lab.loop_inductance(0.3, 0.5e-3), 2.0 * lab.loop_inductance(0.15, 0.5e-3))
        self.assertLess(lab.loop_inductance(0.15, 1e-3), lab.loop_inductance(0.15, 0.5e-3))
        self.assertGreater(v(long["inductance"]), 10.0 * v(spring["inductance"]))

    def test_resonant_probe_against_its_frequency_response(self):
        l, c, r = lab.loop_inductance(lab.LONG_LOOP, lab.LONG_WIRE), lab.PROBE_CAPACITANCE, lab.DAMPING_RESISTANCE
        for frequency in (50e6, 109e6, 146e6, 300e6):
            time, wave = sine(frequency, periods=60)
            shown = lab.resonant_probe(time, wave, l, c, r)
            w = 2.0 * math.pi * frequency
            exact = abs(1.0 / (1.0 + 1j * w * r * c - w * w * l * c))
            self.assertAlmostEqual(amplitude(shown) / exact, 1.0, places=2)
            self.assertAlmostEqual(lab.resonant_gain(frequency, l, c, r), exact, places=12)
        # The analytic step response starts at zero, ends at one and overshoots when underdamped.
        self.assertAlmostEqual(lab.resonant_step(0.0, l, c, r), 0.0, places=12)
        self.assertAlmostEqual(lab.resonant_step(1e-6, l, c, r), 1.0, places=9)
        self.assertGreater(max(lab.resonant_step(k * 1e-10, l, c, r) for k in range(200)), 1.3)
        short = lab.loop_inductance(lab.SHORT_LOOP, lab.SHORT_WIRE)
        self.assertLess(max(lab.resonant_step(k * 1e-11, short, c, r) for k in range(2000)), 1.05)   # well damped
        self.assertGreater(lab.resonant_step(2e-9, short, c, 200.0), 0.0)                                   # the overdamped branch
        self.assertLess(max(lab.resonant_step(k * 1e-11, short, c, 200.0) for k in range(2000)), 1.0 + 1e-12)
        self.assertAlmostEqual(lab.resonant_step(1e-7, short, c, r), 1.0, places=9)

    def test_the_resonant_circuit_does_not_move_with_the_step_size(self):
        event = dev.design_event("off")
        l, c, r = lab.loop_inductance(lab.LONG_LOOP, lab.LONG_WIRE), lab.PROBE_CAPACITANCE, lab.DAMPING_RESISTANCE
        default = lab.resonant_probe(event.time, event.v_ds, l, c, r)
        finer = lab.resonant_probe(event.time, event.v_ds, l, c, r, substeps=30)   # five times finer steps
        self.assertAlmostEqual(max(default), max(finer), delta=0.01)                # V, on a peak of 850 V
        self.assertLess(max(abs(a - b) for a, b in zip(default, finer)), 0.01)
        short = lab.loop_inductance(lab.SHORT_LOOP, lab.SHORT_WIRE)
        self.assertLess(max(abs(a - b) for a, b in zip(lab.resonant_probe(event.time, event.v_ds, short, c, r),
                                                       lab.resonant_probe(event.time, event.v_ds, short, c, r, substeps=30))), 0.01)

        g, run = self.r["ground_lead"], self.r["running_design"]
        long, spring = g["long_lead"], g["spring_tip"]
        self.assertGreater(v(long["displayed_peak"]), v(run["true_peak_voltage"]) + 5.0)
        self.assertGreater(v(long["first_swing_displayed"]), 1.3 * v(run["true_first_swing_of_ringing"]))
        self.assertGreater(v(long["gain_at_circuit_ringing"]), 1.5)
        self.assertAlmostEqual(v(spring["displayed_peak"]), v(run["true_peak_voltage"]), delta=0.2)
        self.assertAlmostEqual(v(spring["gain_at_circuit_ringing"]), 1.0, delta=0.02)
        self.assertGreater(v(long["quality_factor"]), 1.0)
        self.assertLess(v(spring["quality_factor"]), 1.0)
        self.assertFalse(long["exceeds_probe_rating"])
        self.assertGreater(v(self.r["ratings"]["margin"]), 0.0)
        # A shorter lead moves the resonance up and the display towards the truth.
        shorter = lab.analyse(lead_loop=0.05, sweep=False)["ground_lead"]["long_lead"]
        self.assertGreater(v(shorter["resonance"]), v(long["resonance"]))
        self.assertLess(abs(v(shorter["peak_error"])), abs(v(long["peak_error"])))

    def test_loading(self):
        load, run = self.r["loading"], self.r["running_design"]
        c_oss = v(run["output_capacitance_at_dc_link_voltage"])
        self.assertAlmostEqual(v(load["circuit_ringing_with_probe"]) / v(run["circuit_ringing_frequency"]), math.sqrt(c_oss / (c_oss + 10e-12)), places=12)
        self.assertLess(v(load["ringing_shift"]), 0.0)
        self.assertLess(v(load["static_gate_voltage_error"]), 1e-5)
        self.assertEqual(v(load["gate_resistance_total"]), dev.R_G_OFF_EXT + dev.MOSFET.r_g_int)
        more = lab.analyse(probe_capacitance=20e-12, sweep=False)["loading"]
        self.assertLess(v(more["circuit_ringing_with_probe"]), v(load["circuit_ringing_with_probe"]))

    def test_reference(self):
        ref, run = self.r["reference"], self.r["running_design"]
        diff, iso, two = ref["differential_probe"], ref["isolated_probe"], ref["two_channels"]
        self.assertEqual((v(diff["rejection_at_dc"]), v(iso["rejection_at_dc"]), v(two["rejection"])), (80.0, 120.0, 40.0))
        # The largest error of the differential probe is the steepest slope over 2 pi f_c CMRR, within the smoothing of its bandwidth.
        by_hand = v(run["true_steepest_slope"]) / (2.0 * math.pi * 100e3 * 1e4)
        self.assertAlmostEqual(v(diff["error_at_steepest_slope"]), by_hand, places=12)
        self.assertAlmostEqual(v(diff["largest_error"]) / by_hand, 1.0, delta=0.05)
        # Independent check of the model at one frequency: a common-mode sine is shown with amplitude / CMRR(f).
        self.assertAlmostEqual(lab.rejection(lab.DIFFERENTIAL, 0.0), 1e4, places=6)
        self.assertAlmostEqual(lab.rejection(lab.DIFFERENTIAL, 100e3), 1e4 / math.sqrt(2.0), places=6)
        self.assertAlmostEqual(abs(1.0 / (1e4 / (1.0 + 1j * 109e6 / 100e3))), 1.0 / lab.rejection(lab.DIFFERENTIAL, 109e6), places=12)
        # Two channels: the mismatch times the step.
        self.assertAlmostEqual(v(two["error_after_the_edge"]), 0.01 * v(ref["common_mode_swing"]), places=9)
        self.assertTrue(two["displayed_above_threshold"])
        self.assertFalse(diff["displayed_above_threshold"])
        self.assertFalse(iso["displayed_above_threshold"])
        self.assertLess(v(iso["largest_error"]), 0.01)
        self.assertGreater(v(diff["largest_error"]), 1000.0 * v(iso["largest_error"]))
        self.assertIn("must not be connected", ref["ground_referenced_probe"])

    def test_skew(self):
        s = self.r["skew"]
        rows = s["rows"]
        self.assertEqual([round(1e9 * v(row["skew"])) for row in rows], list(range(-5, 6)))
        self.assertEqual(v(rows[5]["turn_off_error"]), 0.0)
        offs = [v(row["turn_off_energy"]) for row in rows]
        ons = [v(row["turn_on_energy"]) for row in rows]
        self.assertEqual(offs, sorted(offs))
        self.assertEqual(ons, sorted(ons, reverse=True))
        one = s["per_nanosecond_current_late"]
        self.assertEqual(one, rows[6])
        self.assertEqual(s["at_skew"], rows[6])
        # The estimate V I delta has the size of both errors, and the errors nearly cancel in the sum.
        estimate = v(s["voltage_times_current"]) * 1e-9
        self.assertAlmostEqual(estimate, dev.V_DC * dev.I_LOAD * 1e-9, places=15)
        self.assertTrue(0.7 * estimate < v(one["turn_off_error"]) < 1.2 * estimate)
        self.assertTrue(0.7 * estimate < -v(one["turn_on_error"]) < 1.2 * estimate)
        self.assertLess(abs(v(one["sum_error_relative"])), 0.2 * abs(v(one["turn_off_error_relative"])))
        # Independent recomputation of one row: shift the stored current by whole samples.
        event = dev.design_event("off")
        step = event.time[1] - event.time[0]
        shift = 25
        energy = sum(0.5 * (event.v_ds[k] * event.i_drain[max(k - shift, 0)] + event.v_ds[k - 1] * event.i_drain[max(k - 1 - shift, 0)]) * step
                     for k in range(1, len(event.time)))
        self.assertAlmostEqual(lab.product_energy("off", shift * step) / energy, 1.0, places=4)


class Inputs(unittest.TestCase):
    def test_invalid_inputs(self):
        for kwargs in ({"bandwidth": 0.0}, {"bandwidth": -1e6}, {"bandwidth": 1e3}, {"bandwidth": 1e12}, {"bandwidth": float("nan")},
                       {"lead_loop": 0.0}, {"lead_loop": 0.005}, {"lead_loop": float("inf")}, {"probe_capacitance": 0.0},
                       {"probe_capacitance": -1e-12}, {"skew": float("nan")}, {"skew": 1e-6}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)

    def test_other_inputs(self):
        r = lab.analyse(bandwidth=20e6, skew=-2e-9, sweep=False)
        self.assertNotIn("against_bandwidth", r)
        self.assertNotIn("rows", r["skew"])
        self.assertEqual(r["bandwidth"]["now"], lab.bandwidth_row(20e6))
        self.assertLess(v(r["skew"]["at_skew"]["turn_off_error"]), 0.0)
        self.assertGreater(v(r["skew"]["at_skew"]["turn_on_error"]), 0.0)


class CommandLine(unittest.TestCase):
    def run_cli(self, *args: str, cwd=None, env=None) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=120, cwd=cwd, env=env)

    def test_default_run_prints_json(self):
        done = self.run_cli()
        self.assertEqual(done.returncode, 0, done.stderr)
        data = json.loads(done.stdout)
        self.assertEqual(data["model"], lab.MODEL)
        self.assertEqual(data, json.loads(json.dumps(lab.analyse())))

    def test_runs_from_an_empty_directory_with_an_empty_path(self):
        with tempfile.TemporaryDirectory() as folder:
            done = self.run_cli("--no-sweep", cwd=folder, env={"PATH": ""})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertNotIn("against_bandwidth", json.loads(done.stdout))

    def test_bad_input_exits_with_code_2(self):
        for args in (("--bandwidth", "0"), ("--lead-loop", "0.005"), ("--skew", "1e-6")):
            done = self.run_cli(*args)
            self.assertEqual(done.returncode, 2, args)
            self.assertTrue(done.stderr.startswith("error: "), done.stderr)
            self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
