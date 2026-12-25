"""Tests of the lab "Grounding and shielding": default values, independent recomputation, trends, limiting cases,
invalid inputs, the command line, and agreement with the device and gate-drive labs of the inverter."""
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
import emi_grounding as lab  # noqa: E402
import gate_drive_high_side as high  # noqa: E402
import loss_core as lc  # noqa: E402


def v(quantity: dict) -> float:
    return quantity["value"]


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(LABS / "emi_grounding.py"), *args], capture_output=True, text=True, timeout=60)


class DefaultsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def test_contract(self):
        r = self.r
        self.assertEqual(r["model"], "emi-grounding-v1")
        self.assertEqual(r["validation_status"], "analytical-example")
        self.assertTrue(r["assumptions"] and r["limitations"] and no_nan(r))
        self.assertIn("not a measurement", r["limitations"][0])
        self.assertEqual({row["name"] for row in r["assumed"]}, {row["name"] for row in lab.ASSUMED})
        self.assertGreaterEqual(len(lab.ASSUMED), 15)

    def test_agrees_with_the_gate_drive_and_device_labs(self):
        r, gate = self.r, high.analyse()
        self.assertEqual(v(r["edge"]["swing"]), dev.V_DC)
        self.assertEqual(v(r["edge"]["steepest_dv_dt"]), v(gate["switch_node"]["steepest_dv_dt"]))
        self.assertEqual(v(r["edge"]["switching_frequency"]), dev.F_SW)
        barrier = r["capacitances"]["isolation_barrier"]
        self.assertAlmostEqual(v(barrier["capacitance"]), high.C_ISOLATOR + high.C_SUPPLY, places=18)
        # The barrier current is the sum of the two the gate-drive lesson prints.
        self.assertAlmostEqual(v(barrier["peak_current"]), v(gate["isolated"]["common_mode_current_signal_isolator"])
                               + v(gate["isolated"]["common_mode_current_supply"]), places=12)
        self.assertEqual(v(r["shared_conductor"]["load_current_peak"]), dev.I_LOAD)
        slopes = [dev.design_event(kind, t_j=t).metrics["di_dt"] for kind in ("on", "off") for t in (25.0, dev.T_HOT)]
        self.assertEqual(v(r["magnetic"]["current_slope"]), max(slopes))
        self.assertEqual(v(r["shield"]["case_to_sink_thermal_resistance_one_layer"]), lc.R_CS)

    def test_default_values_recomputed_by_hand(self):
        r = self.r
        slope, swing = v(r["edge"]["steepest_dv_dt"]), 800.0
        duration = math.pi * swing / (2 * slope)
        self.assertAlmostEqual(v(r["edge"]["duration"]) * 1e9, duration * 1e9, places=9)
        self.assertAlmostEqual(v(r["edge"]["duration"]) * 1e9, 31.24, places=2)
        self.assertAlmostEqual(v(r["edge"]["equivalent_frequency"]) / 1e6, slope / (math.pi * swing) / 1e6, places=9)
        c_tab = 8.8541878128e-12 * 4.0 * 200e-6 / 0.2e-3
        self.assertAlmostEqual(v(r["capacitances"]["tab_to_heat_sink"]["capacitance"]) * 1e12, c_tab * 1e12, places=9)
        self.assertAlmostEqual(c_tab * 1e12, 35.42, places=2)
        chassis = r["capacitances"]["into_chassis"]
        self.assertAlmostEqual(v(chassis["capacitance"]), c_tab + 100e-12, places=20)
        self.assertAlmostEqual(v(chassis["peak_current"]), (c_tab + 100e-12) * slope, places=9)
        self.assertAlmostEqual(v(chassis["charge_per_edge"]) * 1e9, 108.33, places=2)
        # Shared trace: resistance and partial inductance of 10 mm of 0.5 mm by 35 um copper.
        at = r["shared_conductor"]["at_shared_length"]
        self.assertAlmostEqual(v(at["resistance"]), 1.72e-8 * 0.01 / (0.5e-3 * 35e-6), places=12)
        inductance = 2e-7 * 0.01 * (math.log(0.02 / 0.535e-3) + 0.5)
        self.assertAlmostEqual(v(at["inductance"]) * 1e9, inductance * 1e9, places=9)
        i_barrier, omega = 12e-12 * slope, math.pi / duration
        self.assertAlmostEqual(v(at["error_voltage"]), math.hypot(v(at["resistance"]) * i_barrier, inductance * omega * i_barrier), places=12)
        self.assertAlmostEqual(v(r["shared_conductor"]["shunt_signal"]), 2e-3 * dev.I_LOAD, places=15)
        # Star lead and plane path.
        sp = r["star_and_plane"]
        self.assertAlmostEqual(v(sp["plane_path"]["inductance"]) * 1e9, 4e-7 * math.pi * 0.2e-3 * 0.1 / 20e-3 * 1e9, places=9)
        self.assertAlmostEqual(v(sp["plane_path"]["resistance"]), 1.72e-8 * 0.1 / (20e-3 * 35e-6), places=12)
        self.assertAlmostEqual(v(sp["star_lead"]["inductive_above"]), v(sp["star_lead"]["resistance"]) / (2 * math.pi * v(sp["star_lead"]["inductance"])), places=3)
        self.assertAlmostEqual(v(sp["plane_path_if_it_carried_the_load_current"]["voltage"]), v(sp["plane_path"]["resistance"]) * dev.I_LOAD, places=12)
        # Shield.
        shield = r["shield"]
        self.assertAlmostEqual(v(shield["shield_to_dc_link"]["earth_current_over_unshielded"]), omega ** 2 * 10e-9 * c_tab, places=12)
        self.assertEqual(v(shield["shield_to_heat_sink"]["earth_current_peak"]), v(shield["no_shield"]["earth_current_peak"]))
        # Magnetic coupling: the flux of two long conductors through the loop, integrated numerically.
        row = r["magnetic"]["against_spacing"][4]
        steps, flux = 20000, 0.0
        for k in range(steps):
            x = 20e-3 + (k + 0.5) * 5e-3 / steps
            flux += (2e-7 / x - 2e-7 / (x + 5e-3)) * 30e-3 * 5e-3 / steps
        self.assertAlmostEqual(v(row["mutual_inductance"]) * 1e12, flux * 1e12, places=4)

    def test_the_closed_form_of_the_chassis_current_matches_a_crude_integration(self):
        r = self.r
        slope, duration = v(r["edge"]["steepest_dv_dt"]), v(r["edge"]["duration"])
        c_s, c_y, res = v(r["capacitances"]["into_chassis"]["capacitance"]), 4.7e-9, 25.0
        # Explicit Euler on (Cs + Cy) v' + v/R = Cs dv_sw/dt, written out again here.
        steps, node, peak, charge = 200000, 0.0, 0.0, 0.0
        h = 12 * duration / steps
        for k in range(steps):
            t = k * h
            rate = slope * math.sin(math.pi * t / duration) if t <= duration else 0.0
            node += h * (c_s * rate - node / res) / (c_s + c_y)
            peak = max(peak, node / res)
            charge += h * node / res
        chosen = r["local_return"]["chosen"]
        self.assertAlmostEqual(peak / v(chosen["peak_earth_current"]), 1.0, places=3)
        tail = node * res * (c_s + c_y) / res
        self.assertAlmostEqual((charge + tail) / v(chosen["charge_through_earth"]), 1.0, places=3)
        self.assertAlmostEqual(v(chosen["charge_through_earth"]), c_s * 800.0, places=18)

    def test_the_two_return_currents_add_up_to_the_current_through_the_stray_capacitance(self):
        r = self.r
        edge = lab.Edge(800.0, v(r["edge"]["steepest_dv_dt"]))
        case = lab.LocalReturn(edge, v(r["capacitances"]["into_chassis"]["capacitance"]), 4.7e-9)
        h = 1e-14
        for t in (5e-9, 15e-9, 30e-9, 50e-9, 90e-9):
            node_rate = (case.node_voltage(t + h) - case.node_voltage(t - h)) / (2 * h)
            through_stray = case.c_stray * (edge.rate(t) - node_rate)
            self.assertAlmostEqual(case.earth_current(t) + case.local_current(t), through_stray, places=4)

    def test_trends_and_limiting_cases(self):
        r = self.r
        steps = r["local_return"]["steps"]
        peaks = [v(row["peak_earth_current"]) for row in steps]
        self.assertEqual(peaks, sorted(peaks, reverse=True))
        self.assertEqual(len({v(row["charge_through_earth"]) for row in steps}), 1)
        self.assertLess(v(r["local_return"]["without_capacitor"]["share_kept_local"]), 0.1)
        self.assertGreater(v(steps[-1]["share_kept_local"]), 0.98)
        # A very large capacitor: the earth current is the charge spread over the time constant.
        big = lab.analyse(c_return=1e-6)["local_return"]["chosen"]
        self.assertAlmostEqual(v(big["peak_earth_current"]) * v(big["time_constant"]) / v(big["charge_through_earth"]), 1.0, places=2)
        # A thicker pad: less capacitance, in inverse proportion.
        thick = lab.analyse(pad_thickness=0.4e-3)
        self.assertAlmostEqual(v(thick["capacitances"]["tab_to_heat_sink"]["capacitance"]) * 2,
                               v(r["capacitances"]["tab_to_heat_sink"]["capacitance"]), places=18)
        # Every capacitive current is in proportion to the slope.
        slow = lab.analyse(dv_dt=10e9)
        self.assertAlmostEqual(v(slow["capacitances"]["isolation_barrier"]["peak_current"]), 0.12, places=12)
        self.assertLess(v(slow["shared_conductor"]["at_shared_length"]["error_voltage"]), v(r["shared_conductor"]["at_shared_length"]["error_voltage"]))
        errors = [v(row["error_voltage"]) for row in r["shared_conductor"]["against_length"]]
        self.assertEqual(errors, sorted(errors))
        induced = [v(row["induced_voltage"]) for row in r["magnetic"]["against_spacing"]]
        self.assertEqual(induced, sorted(induced))
        # A thin loop: the induced voltage is in proportion to its area.
        a, b = r["magnetic"]["against_spacing"][:2]
        self.assertAlmostEqual(v(b["induced_voltage"]) / v(a["induced_voltage"]), 2.5, delta=0.05)
        for row in r["star_and_plane"]["against_frequency"]:
            self.assertGreater(v(row["star_lead"]), v(row["plane_path"]))
        equal = v(r["shared_conductor"]["length_at_which_error_equals_signal"])
        self.assertAlmostEqual(v(lab.analyse(shared_length=equal)["shared_conductor"]["at_shared_length"]["error_over_signal"]), 1.0, places=6)

    def test_invalid_inputs(self):
        for kwargs in ({"c_return": -1e-9}, {"c_return": math.nan}, {"pad_thickness": 0.0}, {"pad_thickness": math.inf},
                       {"shared_length": 0.0}, {"shared_length": 0.5e-3}, {"star_length": -0.1}, {"dv_dt": 0.0}, {"dv_dt": math.nan},
                       {"pad_thickness": 1e-6, "dv_dt": 400e9}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)

    def test_cli(self):
        done = run_cli()
        self.assertEqual(done.returncode, 0, done.stderr)
        data = json.loads(done.stdout)
        self.assertEqual(data["model"], "emi-grounding-v1")
        self.assertAlmostEqual(v(data["local_return"]["chosen"]["peak_earth_current"]), v(self.r["local_return"]["chosen"]["peak_earth_current"]), places=12)
        changed = json.loads(run_cli("--c-return", "47e-9").stdout)
        self.assertLess(v(changed["local_return"]["chosen"]["peak_earth_current"]), 0.1)

    def test_cli_failure(self):
        done = run_cli("--pad-thickness", "0")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: "))
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
