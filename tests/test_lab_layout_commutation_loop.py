"""Tests of the lab on the commutation loop: default values, the inductance formulas against independent sums and
limits, trends, agreement with the device and gate-drive labs of the running design, invalid inputs and the command line."""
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
import gate_drive_sizing as sizing_lab  # noqa: E402
import layout_commutation_loop as lab  # noqa: E402

SCRIPT = LABS / "layout_commutation_loop.py"


def v(quantity: dict) -> float:
    return quantity["value"]


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


def filament_sum(width: float, dx: float, dy: float, n: int = 300) -> float:
    """Inductance per metre of two sheets cut into n filaments each, summed directly (independent of the lab's closed form):
    L' = -(mu0 / 2 pi) sum_i sum_j s_i s_j ln r_ij / n^2 with s = +1 on one sheet and -1 on the other; a filament's own
    term uses the mean logarithmic distance of a strip of its width, ln(width) - 3/2."""
    step = width / n
    own = math.log(step) - 1.5
    same = other = 0.0
    for i in range(n):
        for j in range(n):
            same += own if i == j else math.log(abs(i - j) * step)
            other += 0.5 * math.log((dx + (j - i) * step) ** 2 + dy * dy)
    return 4e-7 * math.pi / math.pi * (other - same) / (n * n)


class Defaults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def test_default_values(self):
        r = self.r
        self.assertEqual(r["model"], "layout-commutation-loop-v1")
        self.assertEqual(r["validation_status"], "numerical-simulation")
        self.assertTrue(r["assumptions"] and r["limitations"])
        self.assertTrue(no_nan(r))
        self.assertAlmostEqual(1e9 * v(r["geometry"]["on_two_layers"]["board_inductance"]), 6.009, places=3)
        self.assertAlmostEqual(1e9 * v(r["geometry"]["plane_formula"]["board_inductance"]), 7.238, places=3)
        self.assertAlmostEqual(1e9 * v(r["geometry"]["side_by_side"]["board_inductance"]), 23.232, places=3)
        self.assertAlmostEqual(1e9 * v(r["budget"]["loop"]), 20.0, places=9)
        self.assertAlmostEqual(v(r["turn_off"]["peak_voltage"]), 841.55, places=2)
        self.assertAlmostEqual(v(r["turn_off"]["ringing_frequency"]) / 1e6, 109.15, places=2)
        self.assertAlmostEqual(1e9 * v(r["decoupling"]["without"]["loop_inductance"]), 96.009, places=3)
        self.assertAlmostEqual(v(r["decoupling"]["without"]["peak_voltage"]), 943.0, places=1)

    def test_the_budget_adds_up(self):
        b = self.r["budget"]
        self.assertAlmostEqual(v(b["device_packages"]) + v(b["decoupling_capacitor"]) + v(b["board"]), v(b["loop"]), places=18)
        self.assertGreater(v(b["decoupling_capacitor"]), 0.0)

    def test_the_running_design_is_taken_from_the_device_and_gate_drive_labs(self):
        r, run = self.r, self.r["running_design"]
        self.assertEqual(v(run["dc_link_voltage"]), dev.V_DC)
        self.assertEqual(v(run["switched_current"]), dev.I_LOAD)
        self.assertEqual(v(run["blocking_voltage"]), dev.MOSFET.v_rated)
        self.assertEqual(v(run["external_gate_resistance_turn_off"]), dev.R_G_OFF_EXT)
        # The default geometry is one layout that gives the loop inductance the device lessons assume ...
        self.assertEqual(v(r["budget"]["loop"]), dev.L_LOOP)
        # ... so the turn-off is that of the design, and of the lab that sized the gate resistance.
        self.assertEqual(v(r["turn_off"]["peak_voltage"]), dev.design_event("off").metrics["v_ds_peak"])
        sized = sizing_lab.analyse()
        self.assertAlmostEqual(v(r["turn_off"]["peak_voltage"]), v(sized["overshoot"]["turn_off_peak_voltage_sized"]), delta=0.5)
        self.assertEqual(v(run["design_limit"]), v(sized["overshoot"]["design_limit_80_percent_of_blocking_voltage"]))
        self.assertAlmostEqual(v(r["turn_off"]["voltage_slope_10_90"]), 20e9, delta=0.03 * 20e9)
        # The fast gate resistance is a row of that lab's sweep, with the same turn-off energy and peak.
        self.assertIn(lab.FAST_R_G, sizing_lab.SWEEP)
        row = sizing_lab.row(lab.FAST_R_G, dev.V_DC, dev.I_LOAD, 25.0, dev.L_LOOP)
        self.assertEqual(v(r["speed"]["fast"]["turn_off_energy"]), row["e_off"])
        self.assertEqual(v(r["speed"]["fast"]["peak_voltage"]), row["v_peak"])

    def test_kirchhoff_at_the_peak(self):
        # Finer trace, independent of the stored one: the steepest slope of the loop current times L, plus the resistive drop.
        event = dev.simulate("off", dev.MOSFET, dev.V_DC, dev.I_LOAD, dev.R_G_OFF_EXT, 25.0, dev.L_LOOP, keep=1)
        slope = max(abs(event.i_drain[k + 1] - event.i_drain[k - 1]) / (event.time[k + 1] - event.time[k - 1])
                    for k in range(1, len(event.time) - 1))
        t = self.r["turn_off"]
        self.assertAlmostEqual(v(t["loop_current_slope_at_peak"]), slope, delta=0.01 * slope)
        self.assertAlmostEqual(v(t["inductive_part_of_overshoot"]) + v(t["resistive_part_of_overshoot"]), v(t["overshoot"]), places=9)
        self.assertAlmostEqual(v(t["inductive_part_of_overshoot"]), dev.L_LOOP * v(t["loop_current_slope_at_peak"]), places=9)

    def test_ringing_is_that_of_loop_inductance_and_output_capacitance(self):
        t = self.r["turn_off"]
        expected = 1.0 / (2.0 * math.pi * math.sqrt(dev.L_LOOP * dev.MOSFET.c_oss(dev.V_DC)))
        self.assertAlmostEqual(v(t["ringing_frequency"]), expected, delta=1e-9 * expected)
        self.assertAlmostEqual(v(t["ringing_frequency_from_trace"]), expected, delta=0.02 * expected)

    def test_slow_oscillation_of_the_decoupling_capacitor(self):
        s = self.r["decoupling"]["slow_oscillation"]
        l, c = 80e-9 + lab.CAPACITOR_INDUCTANCE, 100e-9
        self.assertAlmostEqual(v(s["frequency"]), 1.0 / (2.0 * math.pi * math.sqrt(l * c)), delta=1.0)
        # Energy: the current step in the inductance ends up in the capacitor, 1/2 L I^2 = 1/2 C dv^2.
        self.assertAlmostEqual(0.5 * c * v(s["voltage_swing_bound"]) ** 2, 0.5 * l * dev.I_LOAD ** 2, places=12)


class Formulas(unittest.TestCase):
    def test_closed_form_against_a_filament_sum(self):
        for dx, dy in ((0.0, lab.SPACING), (lab.WIDTH + lab.GAP, 0.0), (0.0, 0.4e-3), (3e-3, 1e-3)):
            closed = lab.sheet_pair_inductance(lab.WIDTH, dx, dy)
            # The sum takes neighbouring filaments of one sheet as lines, an error in proportion to 1/n: two sums of
            # different fineness are extrapolated to n -> infinity.
            summed = 2.0 * filament_sum(lab.WIDTH, dx, dy, 240) - filament_sum(lab.WIDTH, dx, dy, 120)
            self.assertAlmostEqual(closed, summed, delta=2e-4 * closed)

    def test_thin_limit_is_the_plane_formula(self):
        for ratio, tolerance in ((1e-4, 1e-3), (1e-2, 0.02)):
            sheet = lab.on_two_layers(lab.WIDTH, ratio * lab.WIDTH, lab.LENGTH)
            plane = lab.plane_formula(lab.WIDTH, ratio * lab.WIDTH, lab.LENGTH)
            self.assertLess(sheet, plane)
            self.assertAlmostEqual(sheet / plane, 1.0, delta=tolerance)

    def test_far_apart_the_pair_is_two_filaments(self):
        # Far against their width, two sheets are two lines: L' = (mu0 / pi) ln(d / (w e^-1.5)).
        d = 200.0 * lab.WIDTH
        expected = lab.MU0 / math.pi * (math.log(d / lab.WIDTH) + 1.5)
        for dx, dy in ((d, 0.0), (0.0, d)):
            self.assertAlmostEqual(lab.sheet_pair_inductance(lab.WIDTH, dx, dy), expected, delta=1e-4 * expected)

    def test_scaling(self):
        base = lab.on_two_layers(lab.WIDTH, lab.SPACING, lab.LENGTH)
        self.assertAlmostEqual(lab.on_two_layers(lab.WIDTH, lab.SPACING, 2 * lab.LENGTH), 2 * base, places=18)
        # Per length the inductance depends on the shape only: twice the width and twice the spacing change nothing.
        self.assertAlmostEqual(lab.on_two_layers(2 * lab.WIDTH, 2 * lab.SPACING, lab.LENGTH), base, delta=1e-12 * base)
        self.assertLess(lab.on_two_layers(2 * lab.WIDTH, lab.SPACING, lab.LENGTH), base)


class Trends(unittest.TestCase):
    def test_spacing_raises_inductance_peak_and_lowers_the_ringing_frequency(self):
        rows = lab.analyse()["against_spacing"]
        self.assertEqual([v(r["spacing"]) for r in rows], list(lab.SPACINGS))
        for a, b in zip(rows, rows[1:]):
            self.assertGreater(v(b["loop_inductance"]), v(a["loop_inductance"]))
            self.assertGreater(v(b["peak_voltage"]), v(a["peak_voltage"]))
            self.assertLess(v(b["ringing_frequency"]), v(a["ringing_frequency"]))

    def test_peak_rises_with_loop_inductance_and_with_speed(self):
        fast, sized = lab.analyse()["speed"]["rows"]
        for row in (fast, sized):
            peaks = [v(p["peak_voltage"]) for p in row["against_loop_inductance"]]
            self.assertEqual(peaks, sorted(peaks))
        for a, b in zip(fast["against_loop_inductance"], sized["against_loop_inductance"]):
            self.assertGreater(v(a["peak_voltage"]), v(b["peak_voltage"]))

    def test_small_loop_small_overshoot(self):
        self.assertLess(lab.turn_off(1e-9)["overshoot"], 8.0)

    def test_other_inputs(self):
        r = lab.analyse(spacing=0.2e-3, sweep=False)
        self.assertNotIn("against_spacing", r)
        self.assertLess(v(r["turn_off"]["peak_voltage"]), v(lab.analyse(sweep=False)["turn_off"]["peak_voltage"]))
        longer = lab.analyse(dc_link_inductance=150e-9, sweep=False)
        self.assertGreater(v(longer["decoupling"]["without"]["peak_voltage"]), v(lab.analyse(sweep=False)["decoupling"]["without"]["peak_voltage"]))
        self.assertEqual(v(longer["turn_off"]["peak_voltage"]), v(lab.analyse(sweep=False)["turn_off"]["peak_voltage"]))
        bigger = lab.analyse(decoupling_capacitance=400e-9, sweep=False)["decoupling"]["slow_oscillation"]
        self.assertAlmostEqual(v(bigger["voltage_swing_bound"]),
                               0.5 * v(lab.analyse(sweep=False)["decoupling"]["slow_oscillation"]["voltage_swing_bound"]), places=9)


class InvalidInputs(unittest.TestCase):
    def test_rejected(self):
        for kwargs in ({"spacing": 0.0}, {"spacing": -1e-3}, {"width": 0.0}, {"length": float("nan")}, {"gap": 0.0},
                       {"dc_link_inductance": float("inf")}, {"decoupling_capacitance": -1e-9}, {"spacing": True},
                       {"dc_link_inductance": 1e-6}, {"length": 5.0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                lab.analyse(sweep=False, **kwargs)
        with self.assertRaises(ValueError):
            lab.sheet_pair_inductance(10e-3, 5e-3, 0.0)   # overlapping on one layer
        with self.assertRaises(ValueError):
            lab.turn_off(0.0)


class CommandLine(unittest.TestCase):
    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=120)

    def test_smoke(self):
        done = self.run_cli("--spacing", "0.4e-3", "--no-sweep")
        self.assertEqual(done.returncode, 0, done.stderr)
        data = json.loads(done.stdout)
        self.assertEqual(data["inputs"]["spacing"], {"value": 0.0004, "unit": "m"})
        self.assertEqual(data["turn_off"]["peak_voltage"]["unit"], "V")

    def test_default_run_is_deterministic(self):
        first, second = self.run_cli(), self.run_cli()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        self.assertIn("against_spacing", json.loads(first.stdout))

    def test_failure(self):
        done = self.run_cli("--spacing", "-1")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: "))
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
