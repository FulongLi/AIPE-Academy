"""Tests of the labs on the boost converter, the steady-state equivalent circuit and capacitors, and of the periodic
steady-state solver they check themselves with: default values, independent recomputation, invariants, trends,
limiting cases, invalid inputs and the command line."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import boost_converter as boost_lab  # noqa: E402
import capacitor_selection as cap_lab  # noqa: E402
import converter_equivalent_circuit as eq_lab  # noqa: E402
import periodic_steady_state as steady  # noqa: E402
import picture_lesson_suite as suite  # noqa: E402

v, no_nan = suite.v, suite.no_nan


class PeriodicSteadyState(unittest.TestCase):
    def test_an_rc_circuit_fed_by_a_rectangle(self):
        # One state: a resistor of 1 kOhm charges 1 uF from 10 V for half of 1 ms and from 0 V for the other half.
        tau, period = 1e-3, 1e-3
        on, off = ([[-1.0 / tau]], [10.0 / tau], period / 2), ([[-1.0 / tau]], [0.0], period / 2)
        start, samples = steady.periodic([on, off])
        k = math.exp(-0.5)
        self.assertAlmostEqual(start[0], 10.0 * k / (1.0 + k), places=9)       # the closed form of the periodic solution
        self.assertAlmostEqual(samples[-1][1][0], start[0], places=9)           # it returns to itself
        self.assertAlmostEqual(steady.mean(samples, lambda x, i: x[0]), 5.0, places=6)
        self.assertAlmostEqual(steady.peak_to_peak(samples, lambda x, i: x[0]), 10.0 * (1.0 - k) / (1.0 + k), places=9)

    def test_a_circuit_without_a_steady_state_is_refused(self):
        with self.assertRaisesRegex(ValueError, "no unique periodic steady state"):
            steady.periodic([([[0.0]], [0.0], 1e-3)])


class BoostConverter(unittest.TestCase):
    def test_default_values(self):
        d = boost_lab.analyse()
        op = d["operating_point"]
        self.assertEqual(op["mode"], "continuous")
        self.assertAlmostEqual(v(op["output_voltage"]), 24.0)
        self.assertAlmostEqual(v(op["output_current"]), 1.25)
        self.assertAlmostEqual(v(op["inductor_current"]), 2.5)
        self.assertAlmostEqual(v(op["inductor_ripple"]), 12.0 * 5e-6 / 150e-6)
        self.assertAlmostEqual(v(d["switch"]["peak"]), 2.7)
        self.assertAlmostEqual(v(d["switch"]["blocks"]), 24.0)
        self.assertAlmostEqual(v(d["capacitor"]["voltage_ripple"]), 1.25 * 5e-6 / 100e-6)
        self.assertAlmostEqual(v(d["boundary"]["critical_load"]), 240.0)
        self.assertTrue(no_nan(d))

    def test_capacitor_rms_current_recomputed_from_the_waveform(self):
        d = boost_lab.analyse(simulate=False)
        rows = d["waveforms"][:4]  # one period
        square = sum((b["period"]["value"] - a["period"]["value"]) * (v(a["capacitor"]) ** 2 + v(a["capacitor"]) * v(b["capacitor"]) + v(b["capacitor"]) ** 2) / 3.0
                     for a, b in zip(rows, rows[1:]))
        self.assertAlmostEqual(math.sqrt(square), v(d["capacitor"]["rms_current"]), places=12)
        mean = sum((b["period"]["value"] - a["period"]["value"]) * (v(a["capacitor"]) + v(b["capacitor"])) / 2.0 for a, b in zip(rows, rows[1:]))
        self.assertAlmostEqual(mean, 0.0, places=12)

    def test_the_switched_circuit_agrees_without_using_a_balance(self):
        for duty in (0.3, 0.5, 0.7):
            sim = boost_lab.analyse(duty=duty)["simulation"]
            self.assertTrue(sim["executed"], duty)
            self.assertLess(v(sim["largest_relative_difference"]), 2e-3, duty)

    def test_discontinuous_conduction(self):
        d = boost_lab.analyse(load=500.0)
        op = d["operating_point"]
        self.assertEqual(op["mode"], "discontinuous")
        self.assertFalse(d["simulation"]["executed"])
        self.assertFalse(d["switching_cell"]["executed"])
        # The two balances over three intervals, recomputed: volt-seconds and the charge the diode delivers.
        fall, peak, out = v(op["diode_conducts_for"]), v(op["inductor_current_max"]), v(op["output_voltage"])
        self.assertAlmostEqual(12.0 * 0.5, (out - 12.0) * fall, places=9)
        self.assertAlmostEqual(peak * fall / 2.0, out / 500.0, places=9)
        self.assertLess(0.5 + fall, 1.0)
        self.assertGreater(out, 24.0)
        # At the boundary the two descriptions meet.
        edge = boost_lab.analyse(load=240.0, simulate=False)["operating_point"]
        self.assertAlmostEqual(v(edge["output_voltage"]), 24.0, places=6)
        self.assertAlmostEqual(v(edge["inductor_current_min"]), 0.0, places=9)

    def test_trends(self):
        rows = boost_lab.analyse(simulate=False)["against_duty"]
        for a, b in zip(rows, rows[1:]):
            self.assertGreater(v(b["operating_point"]["output_voltage"]), v(a["operating_point"]["output_voltage"]))
            self.assertGreater(v(b["capacitor"]["rms_current"]), v(a["capacitor"]["rms_current"]))
        self.assertLess(v(boost_lab.analyse(inductance=300e-6, simulate=False)["operating_point"]["inductor_ripple"]), 0.4)

    def test_invalid_inputs(self):
        for kwargs in ({"duty": 0.0}, {"duty": 1.0}, {"duty": True}, {"v_in": -12.0}, {"load": 0.0}, {"inductance": float("nan")}, {"light_load": -1.0}):
            with self.assertRaises(ValueError, msg=kwargs):
                boost_lab.analyse(simulate=False, **kwargs)

    def test_command_line(self):
        result = suite.lab_runs_and_refuses(self, "labs/power-electronics/boost_converter.py", ["--duty", "1"])
        self.assertTrue(result["simulation"]["agree_within_one_per_cent"])


class EquivalentCircuit(unittest.TestCase):
    def test_default_values(self):
        d = eq_lab.analyse()
        self.assertAlmostEqual(v(d["elements"]["series_resistance"]), 0.15)
        self.assertAlmostEqual(v(d["buck"]["output_voltage"]), 12.0 * 4.8 / 4.95)
        self.assertAlmostEqual(v(d["buck"]["efficiency"]), 4.8 / 4.95)
        self.assertAlmostEqual(v(d["boost"]["output_voltage"]), 24.0 / (1.0 + 0.15 / (0.25 * 19.2)))
        self.assertAlmostEqual(v(d["boost"]["ceiling"]["conversion_ratio"]), 0.5 * math.sqrt(19.2 / 0.15))
        self.assertTrue(d["simulation"]["agree_within_one_per_cent"])
        self.assertTrue(no_nan(d))

    def test_power_balance_and_loss_split(self):
        d = eq_lab.analyse(simulate_circuit=False)
        for side in ("buck", "boost"):
            p = d[side]
            self.assertAlmostEqual(v(p["power_in"]), v(p["power_out"]) + v(p["losses"]["total"]), places=9)
            self.assertAlmostEqual(v(p["losses"]["total"]), sum(v(p["losses"][k]) for k in ("inductor", "upper_switch", "lower_switch")), places=12)
            self.assertAlmostEqual(v(p["efficiency"]), v(p["power_out"]) / v(p["power_in"]), places=12)

    def test_the_switched_circuit_agrees_at_other_points(self):
        for kwargs in ({"duty": 0.3}, {"duty": 0.7, "inductor_resistance": 0.3}, {"load": 2.0}):
            sim = eq_lab.analyse(**kwargs)["simulation"]
            self.assertLess(v(sim["largest_relative_difference"]), 5e-3, kwargs)

    def test_limiting_cases(self):
        ideal = eq_lab.analyse(inductor_resistance=0.0, switch_resistance=0.0, simulate_circuit=False)
        self.assertAlmostEqual(v(ideal["buck"]["output_voltage"]), 12.0)
        self.assertAlmostEqual(v(ideal["boost"]["output_voltage"]), 24.0)
        self.assertFalse(ideal["boost"]["ceiling"]["exists"])
        self.assertFalse(ideal["aipe_electrical"]["available"])
        # So much resistance that the ideal output lies above the ceiling.
        lossy = eq_lab.analyse(inductor_resistance=2.0, simulate_circuit=False)
        self.assertFalse(lossy["boost"]["duty_that_restores_the_ideal_output"]["reachable"])

    def test_invalid_inputs(self):
        for kwargs in ({"duty": 0.0}, {"duty": 1.5}, {"inductor_resistance": -0.1}, {"switch_resistance": float("inf")}, {"load": 0.0}, {"v_high": "24"}):
            with self.assertRaises(ValueError, msg=kwargs):
                eq_lab.analyse(simulate_circuit=False, **kwargs)

    def test_command_line(self):
        suite.lab_runs_and_refuses(self, "labs/power-electronics/converter_equivalent_circuit.py", ["--inductor-resistance", "-1"])


class CapacitorSelection(unittest.TestCase):
    def test_default_values(self):
        d = cap_lab.analyse()
        self.assertAlmostEqual(v(d["impedance"]["capacitance_rules_below"]), 1.0 / (2.0 * math.pi * 0.06 * 100e-6))
        self.assertAlmostEqual(v(d["impedance"]["at_switching_frequency"]),
                               math.hypot(0.06, 2 * math.pi * 1e5 * 10e-9 - 1.0 / (2 * math.pi * 1e5 * 100e-6)))
        self.assertAlmostEqual(v(d["output_capacitor"]["current_rms"]), 0.4 / math.sqrt(12.0))
        self.assertAlmostEqual(v(d["output_capacitor"]["ripple_of_the_esr_alone"]), 0.024)
        link = d["dc_link_capacitor"]
        self.assertAlmostEqual(v(link["loss"]), v(link["current_rms"]) ** 2 * 0.06)
        self.assertAlmostEqual(v(link["core_temperature"]), 65.0 + v(link["loss"]) * 40.0)
        self.assertAlmostEqual(v(link["lifetime"]), 5000.0 * 2.0 ** ((105.0 - v(link["core_temperature"])) / 10.0))
        self.assertAlmostEqual(v(d["voltage"]["at_the_output"]["share_of_nominal"]), 1.0 / (1.0 + (12.0 / 15.0) ** 2))
        self.assertTrue(no_nan(d))

    def test_ripple_voltage_recomputed_from_the_waveform(self):
        d = cap_lab.analyse(esr=0.01)
        rows = d["waveforms"]["output_capacitor"]
        total = [v(r["ripple_voltage"]) for r in rows]
        self.assertAlmostEqual(max(total) - min(total), v(d["output_capacitor"]["ripple_voltage"]), places=9)
        for r in rows:
            self.assertAlmostEqual(v(r["ripple_voltage"]), v(r["charge_part"]) + v(r["esr_part"]), places=12)
            self.assertAlmostEqual(v(r["esr_part"]), 0.01 * v(r["current"]), places=12)
        # With a small series resistance the two parts are of similar size and the total lies between the larger and the sum.
        out = d["output_capacitor"]
        self.assertGreater(v(out["ripple_voltage"]), max(v(out["ripple_of_the_charge_alone"]), v(out["ripple_of_the_esr_alone"])))
        self.assertLess(v(out["ripple_voltage"]), v(out["ripple_of_the_charge_alone"]) + v(out["ripple_of_the_esr_alone"]))

    def test_trends(self):
        d = cap_lab.analyse()
        rows = d["against_ambient"]
        for a, b in zip(rows, rows[1:]):
            self.assertAlmostEqual(v(a["lifetime"]) / v(b["lifetime"]), 2.0, places=9)  # ten kelvin apart
        self.assertTrue(rows[-1]["within_rated_temperature"])
        self.assertFalse(cap_lab.analyse(ambient=105.0)["dc_link_capacitor"]["within_rated_temperature"])
        self.assertTrue(d["impedance"]["has_a_resistive_stretch"])
        self.assertFalse(cap_lab.analyse(esr=0.01, capacitance=47e-6)["impedance"]["has_a_resistive_stretch"])
        ripple = [v(r["ripple_voltage"]) for r in d["against_esr"]]
        self.assertEqual(ripple, sorted(ripple))
        shares = [v(r["share_of_nominal"]) for r in d["voltage"]["curve"]]
        self.assertEqual(shares[0], 1.0)
        self.assertEqual(shares, sorted(shares, reverse=True))
        self.assertAlmostEqual(v(cap_lab.analyse(capacitance=200e-6)["output_capacitor"]["ripple_voltage"]), v(d["output_capacitor"]["ripple_voltage"]), places=9)

    def test_invalid_inputs(self):
        for kwargs in ({"esr": 0.0}, {"capacitance": -1e-6}, {"rated_voltage": 20.0}, {"ambient": float("nan")}, {"ambient": -300.0}, {"ceramic_half_voltage": 0.0}):
            with self.assertRaises(ValueError, msg=kwargs):
                cap_lab.analyse(**kwargs)

    def test_command_line(self):
        suite.lab_runs_and_refuses(self, "labs/power-electronics/capacitor_selection.py", ["--esr", "0"])


if __name__ == "__main__":
    unittest.main()
