"""Tests of the labs of the picture-first Foundations lessons and of the switching-cell lab: default values,
independent recomputation, invariants, trends, invalid inputs and the command line."""
import cmath
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/foundations"))
sys.path.insert(0, str(ROOT / "labs/power-electronics"))

import periodic_waveforms as waves_lab  # noqa: E402
import phasors_ac_power as phasor_lab  # noqa: E402
import rates_and_areas as rates_lab  # noqa: E402
import storage_transients as storage_lab  # noqa: E402
import switching_cell as cell_lab  # noqa: E402

SCRIPTS = {
    "labs/foundations/rates_and_areas.py": ["--tau", "-1"],
    "labs/foundations/storage_transients.py": ["--positive-share", "1.5"],
    "labs/foundations/periodic_waveforms.py": ["--duty", "0"],
    "labs/foundations/phasors_ac_power.py": ["--power-factor", "1.2"],
    "labs/power-electronics/switching_cell.py": ["--duty", "1"],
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


class RatesAndAreas(unittest.TestCase):
    def test_default_values(self):
        d = rates_lab.analyse()
        w, first = d["waveform"], d["first_order"]
        self.assertEqual([round(v(p["slope"])) for p in w["pieces"]], [500, 0, -1000])
        self.assertAlmostEqual(v(w["charge"]), 0.018)
        self.assertAlmostEqual(v(w["average"]), 1.5)
        self.assertAlmostEqual(v(first["rate_at_start"]), -65.0 / 120.0)
        self.assertAlmostEqual(v(first["after_one_time_constant"]), 25.0 + 65.0 / math.e)
        self.assertAlmostEqual(v(first["time_to_threshold"]), 120.0 * math.log(65.0 / 15.0))
        self.assertTrue(no_nan(d))

    def test_area_and_slope_undo_each_other(self):
        rows = rates_lab.analyse()["waveform"]["samples"]
        # An independent trapezoidal sum of the sampled current returns the accumulated charge at every sample.
        total = 0.0
        for a, b in zip(rows, rows[1:]):
            total += 0.5 * (v(a["current"]) + v(b["current"])) * (v(b["time"]) - v(a["time"]))
            self.assertAlmostEqual(total, v(b["charge"]), places=12)

    def test_stepping_converges_in_proportion_to_the_step(self):
        errors = [abs(rates_lab.stepped(90.0, 25.0, 120.0, 120.0, n) - rates_lab.settle(120.0, 90.0, 25.0, 120.0)) for n in (10, 100, 1000)]
        self.assertAlmostEqual(errors[0] / errors[1], 10.0, delta=0.6)
        self.assertAlmostEqual(errors[1] / errors[2], 10.0, delta=0.1)

    def test_a_heating_part_works_like_a_cooling_one(self):
        d = rates_lab.analyse(start=20.0, end=100.0, tau=30.0, threshold=60.0)["first_order"]
        self.assertGreater(v(d["rate_at_start"]), 0.0)
        self.assertAlmostEqual(v(d["time_to_threshold"]), 30.0 * math.log(2.0))


class StorageTransients(unittest.TestCase):
    def test_default_values(self):
        d = storage_lab.analyse()
        self.assertAlmostEqual(v(d["capacitor"]["slope_for_the_current"]), 0.5 / 100e-6)
        self.assertAlmostEqual(v(d["inductor"]["slope_for_the_voltage"]), 12.0 / 150e-6)
        self.assertAlmostEqual(v(d["rc_step"]["time_constant"]), 4.8 * 100e-6)
        self.assertAlmostEqual(v(d["rl_step"]["time_constant"]), 150e-6 / 4.8)
        self.assertAlmostEqual(v(d["rc_step"]["after_one_time_constant"]), 12.0 * (1.0 - math.exp(-1.0)))
        self.assertAlmostEqual(v(d["rl_step"]["after_one_time_constant"]), 2.5 * (1.0 - math.exp(-1.0)))
        self.assertTrue(no_nan(d))

    def test_the_source_delivers_what_is_stored_and_what_is_lost(self):
        energy = storage_lab.analyse()["rc_step"]["energy_after_five_time_constants"]
        self.assertAlmostEqual(v(energy["from_source"]), v(energy["stored"]) + v(energy["heat"]), places=9)
        # Charged for long enough, half of the energy from the source ends in the resistor, whatever its value.
        for r in (1.0, 4.8, 100.0):
            _, from_source, heat = storage_lab.step_rc(12.0, r, 100e-6, 12 * r * 100e-6)
            self.assertAlmostEqual(heat / from_source, 0.5, places=4)

    def test_balance(self):
        for share, expected in ((0.5, 0.0), (0.6, 0.16), (0.4, -0.16)):
            b = storage_lab.analyse(share=share)["balance"]
            self.assertAlmostEqual(v(b["change_of_current_per_period"]), expected, places=12)
            self.assertEqual(b["periodic"], share == 0.5)
        ripple = storage_lab.analyse()["balance"]["capacitor_taking_the_ripple"]
        self.assertAlmostEqual(v(ripple["voltage_ripple_peak_to_peak"]), 0.4 / (8 * 100e3 * 100e-6))


class PeriodicWaveforms(unittest.TestCase):
    def test_default_values(self):
        d = waves_lab.analyse()
        self.assertAlmostEqual(v(d["rectangle"]["average"]), 12.0)
        self.assertAlmostEqual(v(d["rectangle"]["rms"]), 24.0 / math.sqrt(2.0))
        self.assertAlmostEqual(v(d["rectangle"]["fundamental_peak"]), 48.0 / math.pi)
        self.assertAlmostEqual(v(d["current"]["rms"]), math.sqrt(2.5 ** 2 + 0.4 ** 2 / 12.0))
        self.assertAlmostEqual(v(d["current"]["while_the_rectangle_is_high"]["rms"]), math.sqrt(0.5) * v(d["current"]["rms"]))
        self.assertAlmostEqual(v(d["sine"]["peak"]), 230.0 * math.sqrt(2.0))
        self.assertTrue(no_nan(d))

    def test_the_squares_of_the_components_add_up(self):
        for duty in (0.5, 0.25, 0.1):
            rect = waves_lab.analyse(duty=duty)["rectangle"]
            self.assertAlmostEqual(v(rect["rms"]) ** 2, v(rect["average"]) ** 2 + v(rect["rms_of_the_alternating_part"]) ** 2, places=9)
            shares = [v(h["share_of_rms_squared_so_far"]) for h in rect["harmonics"]]
            self.assertEqual(shares, sorted(shares))
            self.assertLess(shares[-1], 1.0)
            self.assertGreater(shares[-1], 0.9)

    def test_trends(self):
        rms = [v(waves_lab.analyse(duty=d)["rectangle"]["rms"]) for d in (0.1, 0.3, 0.6, 0.9)]
        self.assertEqual(rms, sorted(rms))
        self.assertGreater(v(waves_lab.analyse(ripple=2.0)["current"]["rms"]), v(waves_lab.analyse()["current"]["rms"]))


class PhasorsAndPower(unittest.TestCase):
    def test_default_values_and_an_independent_solution(self):
        d = phasor_lab.analyse()
        e = 400.0 / math.sqrt(3.0)
        current = 10e3 / (3.0 * e * 0.9) * cmath.exp(-1j * math.acos(0.9))
        u = e + 1j * 2 * math.pi * 50 * 2.5e-3 * current
        self.assertAlmostEqual(v(d["phase"]["current_rms"]), abs(current))
        self.assertAlmostEqual(v(d["sending_end"]["voltage_rms"]), abs(u))
        self.assertAlmostEqual(v(d["sending_end"]["leads_the_source_by"]), math.degrees(cmath.phase(u)))
        self.assertAlmostEqual(v(d["power"]["three_phase_at_the_source"]["active"]), 10e3)
        self.assertAlmostEqual(v(d["power"]["per_phase_at_the_source"]["apparent"]), e * abs(current))
        self.assertTrue(no_nan(d))

    def test_power_balance_and_unity_power_factor(self):
        d = phasor_lab.analyse()
        src, snd = d["power"]["per_phase_at_the_source"], d["power"]["per_phase_at_the_sending_end"]
        self.assertAlmostEqual(v(snd["reactive"]) - v(src["reactive"]), v(d["inductor"]["reactive_power"]))
        unity = phasor_lab.analyse(power_factor=1.0)
        self.assertAlmostEqual(v(unity["power"]["per_phase_at_the_source"]["reactive"]), 0.0, places=9)
        self.assertGreater(v(unity["sending_end"]["voltage_rms"]), v(unity["phase"]["voltage_rms"]))
        self.assertLess(v(unity["sending_end"]["voltage_rms"]) - v(unity["phase"]["voltage_rms"]), 0.5)


class SwitchingCell(unittest.TestCase):
    def test_it_says_when_the_output_is_no_longer_nearly_constant(self):
        self.assertTrue(cell_lab.analyse(simulate=False)["buck"]["small_ripple_assumption_holds"])
        weak = cell_lab.analyse(capacitance=1e-8, simulate=False)["buck"]
        self.assertFalse(weak["small_ripple_assumption_holds"])
        self.assertGreater(v(weak["capacitor_ripple_share_of_output"]), cell_lab.SMALL_RIPPLE)

    def test_default_values(self):
        d = cell_lab.analyse(simulate=False)
        buck = d["buck"]
        self.assertAlmostEqual(v(buck["output_voltage"]), 12.0)
        self.assertAlmostEqual(v(buck["inductor_current"]), 2.5)
        self.assertAlmostEqual(v(buck["inductor_ripple"]), 0.4)
        self.assertAlmostEqual(v(buck["capacitor_ripple"]), 0.005)
        self.assertAlmostEqual(v(buck["upper_position"]["rms"]), math.sqrt(0.5 * (2.5 ** 2 + 0.4 ** 2 / 12.0)))
        self.assertAlmostEqual(v(d["boost"]["output_voltage"]), 24.0)
        self.assertAlmostEqual(v(d["balance"]["net"]), 0.0)
        self.assertTrue(no_nan(d))

    def test_the_two_positions_share_the_inductor_current_at_every_duty_cycle(self):
        for row in cell_lab.analyse(simulate=False)["against_duty"]:
            self.assertAlmostEqual(v(row["upper_average"]) + v(row["lower_average"]), v(row["inductor_current"]))
            self.assertAlmostEqual(v(row["output_voltage"]), v(row["duty"]) * 24.0)
            self.assertAlmostEqual(v(row["power"]), v(row["output_voltage"]) ** 2 / 4.8)
        ripples = [v(r["inductor_ripple"]) for r in cell_lab.analyse(simulate=False)["against_duty"]]
        self.assertEqual(max(ripples), ripples[4])  # largest at a duty cycle of one half

    def test_the_time_stepping_simulation_agrees_with_the_balances(self):
        for duty in (0.5, 0.25):
            check = cell_lab.analyse(duty=duty)["simulation"]
            self.assertTrue(check["executed"], check)
            self.assertTrue(check["agree_within_one_per_mille"], check)
        skipped = cell_lab.analyse(load=200.0)["simulation"]
        self.assertFalse(skipped["executed"])
        self.assertIn("diode", skipped["skipped"])
        self.assertEqual(cell_lab.analyse(simulate=False)["simulation"]["skipped"], "switched off with --no-simulation")

    def test_the_waveforms_have_the_average_of_the_balances(self):
        d = cell_lab.analyse(duty=0.3, simulate=False)
        rows = d["waveforms"][:200]  # one period
        self.assertAlmostEqual(sum(v(r["switch_node"]) for r in rows) / len(rows), v(d["buck"]["output_voltage"]), places=9)
        self.assertAlmostEqual(max(v(r["inductor_current"]) for r in d["waveforms"]), v(d["buck"]["inductor_current_max"]), places=9)


class InvalidInputAndCommandLine(unittest.TestCase):
    def test_every_script_runs_and_refuses_a_wrong_input(self):
        for script, bad in SCRIPTS.items():
            good = run_cli(script)
            self.assertEqual(good.returncode, 0, script + good.stderr)
            self.assertEqual(good.stderr, "")
            data = json.loads(good.stdout)
            self.assertIn("model", data)
            self.assertIn("limitations", data)
            refused = run_cli(script, *bad)
            self.assertEqual(refused.returncode, 2, script)
            self.assertTrue(refused.stderr.startswith("error: "), script)
            self.assertEqual(refused.stdout, "")

    def test_wrong_values_raise(self):
        for call in (lambda: rates_lab.analyse(threshold=100.0), lambda: rates_lab.analyse(start=25.0),
                     lambda: storage_lab.analyse(c=0.0), lambda: storage_lab.analyse(share=1.0),
                     lambda: waves_lab.analyse(ripple=6.0), lambda: waves_lab.analyse(high=float("nan")),
                     lambda: phasor_lab.analyse(power_factor=0.0), lambda: phasor_lab.analyse(inductance=-1.0),
                     lambda: cell_lab.analyse(duty=True), lambda: cell_lab.analyse(load=0.0)):
            with self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
