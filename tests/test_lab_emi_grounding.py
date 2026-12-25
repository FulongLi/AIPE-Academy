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
        self.assertEqual(r["validation_status"], "numerical-simulation")
        self.assertTrue(r["assumptions"] and r["limitations"] and no_nan(r))
        self.assertIn("not a measurement", r["limitations"][0])
        self.assertEqual({row["name"] for row in r["assumed"]}, {row["name"] for row in lab.ASSUMED})
        self.assertGreaterEqual(len(lab.ASSUMED), 15)

    def test_agrees_with_the_gate_drive_and_device_labs(self):
        r, gate, event = self.r, high.analyse(), dev.design_event("off")
        self.assertEqual(v(r["edge"]["swing"]), dev.V_DC)
        # The edge is the turn-off of the circuit model: the trace the lessons on layout and on probing use.
        self.assertEqual(v(r["edge"]["steepest_dv_dt"]), dev.steepest_slope(event))
        self.assertEqual(v(r["edge"]["rise_time_10_90"]), event.metrics["voltage_time_10_90"])
        self.assertEqual(v(r["edge"]["steepest_dv_dt_of_all_design_edges"]), v(gate["switch_node"]["steepest_dv_dt"]))
        self.assertEqual(v(r["edge"]["switching_frequency"]), dev.F_SW)
        barrier = r["capacitances"]["isolation_barrier"]
        self.assertAlmostEqual(v(barrier["capacitance"]), high.C_ISOLATOR + high.C_SUPPLY, places=18)
        self.assertEqual(v(r["shared_conductor"]["load_current_peak"]), dev.I_LOAD)
        current = event.i_drain
        slope = max(abs(current[k + 1] - current[k]) / (event.time[k + 1] - event.time[k]) for k in range(len(current) - 1))
        self.assertEqual(v(r["magnetic"]["current_slope"]), slope)
        self.assertEqual(v(r["shield"]["case_to_sink_thermal_resistance_one_layer"]), lc.R_CS)

    def test_default_values_recomputed_by_hand(self):
        r = self.r
        slope = v(r["edge"]["steepest_dv_dt"])
        self.assertAlmostEqual(slope / 1e9, 25.6, places=1)
        self.assertAlmostEqual(v(r["edge"]["equivalent_frequency"]), 0.35 / v(r["edge"]["rise_time_10_90"]), places=3)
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
        self.assertAlmostEqual(v(r["shared_conductor"]["shunt_signal"]), 2e-3 * dev.I_LOAD, places=15)
        # The voltage along it, from the trace of the device lab written out again: R C v' + L C v''.
        event = dev.design_event("off")
        t, u = event.time, event.v_ds
        rate = [(u[k + 1] - u[k]) / (t[k + 1] - t[k]) for k in range(len(t) - 1)]
        worst = 0.0
        for k in range(1, len(rate)):
            curve = (rate[k] - rate[k - 1]) / (0.5 * (t[k + 1] - t[k - 1]))
            worst = max(worst, abs(12e-12 * (v(at["resistance"]) * 0.5 * (rate[k] + rate[k - 1]) + inductance * curve)))
        self.assertAlmostEqual(v(at["error_voltage"]), worst, places=9)
        # Star lead and plane path.
        sp = r["star_and_plane"]
        self.assertAlmostEqual(v(sp["plane_path"]["inductance"]) * 1e9, 4e-7 * math.pi * 0.2e-3 * 0.1 / 20e-3 * 1e9, places=9)
        self.assertAlmostEqual(v(sp["plane_path"]["resistance"]), 1.72e-8 * 0.1 / (20e-3 * 35e-6), places=12)
        self.assertAlmostEqual(v(sp["star_lead"]["inductive_above"]), v(sp["star_lead"]["resistance"]) / (2 * math.pi * v(sp["star_lead"]["inductance"])), places=3)
        self.assertAlmostEqual(v(sp["plane_path_if_it_carried_the_load_current"]["voltage"]), v(sp["plane_path"]["resistance"]) * dev.I_LOAD, places=12)
        self.assertEqual(v(r["shield"]["shield_to_heat_sink"]["earth_current_peak"]), v(r["shield"]["no_shield"]["earth_current_peak"]))
        # Magnetic coupling: the flux of two long conductors through the loop, integrated numerically.
        row = r["magnetic"]["against_spacing"][4]
        steps, flux = 20000, 0.0
        for k in range(steps):
            x = 20e-3 + (k + 0.5) * 5e-3 / steps
            flux += (2e-7 / x - 2e-7 / (x + 5e-3)) * 30e-3 * 5e-3 / steps
        self.assertAlmostEqual(v(row["mutual_inductance"]) * 1e12, flux * 1e12, places=4)

    def driven(self, step_function, state, pieces: int = 4):
        """Runge-Kutta over the trace of the device lab, each piece divided: yields the state after every step."""
        event = dev.design_event("off")
        t, u = event.time, event.v_ds
        for k in range(len(t) - 1):
            rate, h = (u[k + 1] - u[k]) / (t[k + 1] - t[k]), (t[k + 1] - t[k]) / pieces
            for _ in range(pieces):
                k1 = step_function(state, rate)
                k2 = step_function([s + 0.5 * h * d for s, d in zip(state, k1)], rate)
                k3 = step_function([s + 0.5 * h * d for s, d in zip(state, k2)], rate)
                k4 = step_function([s + h * d for s, d in zip(state, k3)], rate)
                state = [s + h * (a + 2 * b + 2 * c + d) / 6 for s, a, b, c, d in zip(state, k1, k2, k3, k4)]
                yield state

    def test_the_chassis_current_matches_an_independent_integration(self):
        r = self.r
        c_s, c_y, res = v(r["capacitances"]["into_chassis"]["capacitance"]), 4.7e-9, 25.0
        # (Cs + Cy) v' + v/R = Cs dv_sw/dt, written out again here.
        peak = max(abs(node) / res for node, in self.driven(lambda state, rate: [(c_s * rate - state[0] / res) / (c_s + c_y)], [0.0]))
        self.assertAlmostEqual(peak / v(r["local_return"]["chosen"]["peak_earth_current"]), 1.0, places=4)
        peak = max(abs(node) / res for node, in self.driven(lambda state, rate: [(c_s * rate - state[0] / res) / c_s], [0.0]))
        self.assertAlmostEqual(peak / v(r["local_return"]["without_capacitor"]["peak_earth_current"]), 1.0, places=3)
        event = dev.design_event("off")
        self.assertAlmostEqual(v(r["local_return"]["chosen"]["charge_through_earth"]), c_s * (event.v_ds[-1] - event.v_ds[0]), places=18)

    def test_the_shielded_case_matches_an_independent_integration_and_does_not_move_with_the_step(self):
        r = self.r
        c, lead = v(r["shield"]["layer_capacitance"]), 10e-9
        # Foil voltage and lead current: 2C v' = C dv_sw/dt - i, L i' = v; into the heat sink flows C v'.
        states = list(self.driven(lambda state, rate: [(c * rate - state[1]) / (2 * c), state[0] / lead], [0.0, 0.0], pieces=8))
        volts_peak = max(abs(s[0]) for s in states)
        shield = r["shield"]["shield_to_dc_link"]
        self.assertAlmostEqual(volts_peak / v(shield["shield_voltage_peak"]), 1.0, places=2)
        edge = lab.edge_of("off")
        coarse, fine, finer = (lab.shield_response(edge, c, pieces=n) for n in (1, 5, 25))
        self.assertAlmostEqual(coarse["earth"] / finer["earth"], 1.0, delta=0.005)   # five and twenty-five times finer steps
        self.assertAlmostEqual(fine["earth"] / finer["earth"], 1.0, delta=0.001)
        self.assertEqual(v(shield["earth_current_peak"]), coarse["earth"])
        self.assertTrue(0.05 < v(shield["earth_current_over_unshielded"]) < 0.25)
        # A shorter lead lets less through.
        self.assertLess(lab.shield_response(edge, c, lead=2e-9)["earth"], coarse["earth"])

    def test_trends_and_limiting_cases(self):
        r = self.r
        steps = r["local_return"]["steps"]
        peaks = [v(row["peak_earth_current"]) for row in steps]
        self.assertEqual(peaks, sorted(peaks, reverse=True))
        self.assertEqual(len({v(row["charge_through_earth"]) for row in steps}), 1)
        self.assertLess(v(r["local_return"]["without_capacitor"]["share_kept_local"]), 0.1)
        self.assertGreater(v(steps[-1]["share_kept_local"]), 0.95)
        # A very large capacitor: the earth current is the charge spread over the time constant.
        big = lab.analyse(c_return=1e-6)["local_return"]["chosen"]
        self.assertAlmostEqual(v(big["peak_earth_current"]) * v(big["time_constant"]) / v(big["charge_through_earth"]), 1.0, delta=0.06)
        # A thicker pad: less capacitance, in inverse proportion.
        thick = lab.analyse(pad_thickness=0.4e-3)
        self.assertAlmostEqual(v(thick["capacitances"]["tab_to_heat_sink"]["capacitance"]) * 2,
                               v(r["capacitances"]["tab_to_heat_sink"]["capacitance"]), places=18)
        # The other edge of the same leg: the node falls, and every result is still finite and positive.
        on = lab.analyse(edge="on")
        self.assertTrue(no_nan(on))
        self.assertEqual(v(on["edge"]["steepest_dv_dt"]), dev.steepest_slope(dev.design_event("on")))
        self.assertGreater(v(on["local_return"]["chosen"]["peak_earth_current"]), 0.0)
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
                       {"shared_length": 0.0}, {"shared_length": 0.5e-3}, {"star_length": -0.1}, {"edge": "up"}, {"edge": ""}):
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
