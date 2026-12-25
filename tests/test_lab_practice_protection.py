"""The lab of the lesson "Pre-charge and converter protection": default values, trends, limiting cases, invalid
inputs, the command line, and agreement with the other labs of the 10 kW inverter."""
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))

import device_core as dev  # noqa: E402
import inverter_core as core  # noqa: E402
import loss_core as lc  # noqa: E402
import practice_protection as lab  # noqa: E402
import thermal_chain  # noqa: E402

LAB = ROOT / "labs/power-electronics/practice_protection.py"


def v(quantity: dict) -> float:
    return quantity["value"]


class DefaultDesign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def test_the_result_has_the_form_of_a_lab(self):
        r = self.r
        self.assertEqual(r["model"], "practice-protection-v1")
        self.assertEqual(r["validation_status"], "analytical-example")
        self.assertTrue(r["assumptions"])
        self.assertTrue(r["limitations"])
        self.assertEqual(r["assumed"]["list"], lab.ASSUMED)
        self.assertFalse(r["cross_check"]["executed"])
        self.assertTrue(r["cross_check"]["reason"])
        json.dumps(r, allow_nan=False)

    def test_the_design_comes_from_the_other_labs(self):
        d = self.r["design"]
        op = core.OperatingPoint()
        self.assertEqual(v(d["dc_link_voltage"]), op.v_dc)
        self.assertEqual(v(d["rated_power"]), op.power)
        self.assertEqual(v(d["phase_inductance"]), op.l_phase)
        self.assertEqual(v(d["rated_peak_phase_current"]), op.current_peak)
        self.assertEqual(v(d["switching_frequency"]), op.f_sw)
        self.assertEqual(v(d["blocking_voltage"]), dev.MOSFET.v_rated)
        self.assertEqual(v(d["commutation_loop_inductance"]), dev.L_LOOP)
        self.assertEqual(v(d["dc_link_series_resistance"]), lc.ESR_DC_LINK)
        self.assertEqual(v(d["junction_design_limit"]), lc.T_J_DESIGN)
        chain = thermal_chain.analyse()
        self.assertEqual(v(self.r["overtemperature"]["sink_at_rated_load"]), v(chain["temperatures"]["sink"]))
        self.assertEqual(v(self.r["overtemperature"]["junction_at_rated_load"]), v(chain["temperatures"]["junction"]))

    def test_the_direct_connection(self):
        d = self.r["direct_connection"]
        z0 = math.sqrt(10e-6 / 470e-6)
        self.assertAlmostEqual(v(d["characteristic_impedance"]), z0, places=12)
        self.assertAlmostEqual(v(d["lossless_peak_current"]), 800.0 / z0, places=9)
        self.assertAlmostEqual(v(d["damping_ratio"]), 0.06 / (2.0 * z0), places=12)
        zeta = v(d["damping_ratio"])
        self.assertAlmostEqual(v(d["peak_capacitor_voltage"]), 800.0 * (1.0 + math.exp(-math.pi * zeta / math.sqrt(1.0 - zeta * zeta))), places=6)
        self.assertAlmostEqual(v(d["peak_current"]), 4117.9, delta=0.1)
        self.assertAlmostEqual(v(d["peak_capacitor_voltage"]), 1213.4, delta=0.1)
        # An independent integration with a simple explicit scheme agrees with the closed form.
        i = u = peak_i = peak_u = 0.0
        h = 2e-9
        for _ in range(400000):
            i += h * (800.0 - 0.06 * i - u) / 10e-6
            u += h * i / 470e-6
            peak_i, peak_u = max(peak_i, i), max(peak_u, u)
        self.assertAlmostEqual(peak_i / v(d["peak_current"]), 1.0, places=3)
        self.assertAlmostEqual(peak_u / v(d["peak_capacitor_voltage"]), 1.0, places=3)

    def test_the_precharge(self):
        p = self.r["precharge"]
        self.assertAlmostEqual(v(p["peak_current"]), 800.0 / 47.0, places=12)
        self.assertAlmostEqual(v(p["time_constant"]), 47.0 * 470e-6, places=15)
        self.assertAlmostEqual(v(p["time_to_close"]), 47.0 * 470e-6 * math.log(20.0), places=12)
        self.assertAlmostEqual(v(p["stored_energy"]), 150.4, places=9)
        self.assertAlmostEqual(v(p["energy_in_resistor_at_close"]), 150.4 * (1.0 - 0.05 ** 2), places=9)
        current, voltage, energy = lab.precharge_state(800.0, 47.0, 470e-6, v(p["time_to_close"]))
        self.assertAlmostEqual(voltage, 760.0, places=9)
        self.assertAlmostEqual(current, 40.0 / 47.0, places=9)
        self.assertAlmostEqual(energy, v(p["energy_in_resistor_at_close"]), places=9)
        # Energy balance at any time: what the source delivered is in the capacitor or lost in the resistor.
        for t in (1e-3, 0.02, 0.2):
            current, voltage, energy = lab.precharge_state(800.0, 47.0, 470e-6, t)
            self.assertAlmostEqual(800.0 * 470e-6 * voltage, 0.5 * 470e-6 * voltage ** 2 + energy, places=9)

    def test_the_validation_of_the_lab_passes(self):
        for value in self.r["validation"].values():
            self.assertLess(v(value), 2e-3)

    def test_the_protections(self):
        oc, ov, ot = self.r["overcurrent"], self.r["overvoltage"], self.r["overtemperature"]
        self.assertAlmostEqual(v(oc["trips_at_the_latest_at"]), 40.0 / 0.95, places=12)
        self.assertAlmostEqual(v(oc["hardware_trip"]["peak_current"]), 40.0 / 0.95 + 320e3 * 8e-6, places=9)
        self.assertAlmostEqual(v(ov["trips_at_the_latest_at"]), 888.8, places=9)
        self.assertAlmostEqual(v(ov["link_when_the_bridge_stops"]), math.sqrt(888.8 ** 2 + 2.0 * 10e3 * 200e-6 / 470e-6), places=9)
        self.assertAlmostEqual(v(ov["inductive_energy_at_rated_current"]), 3 * 0.5 * 2.5e-3 * 0.5 * dev.I_LOAD ** 2, places=12)
        self.assertAlmostEqual(v(ot["trip_level_at_the_sensor"]), 132.42, delta=0.01)
        self.assertAlmostEqual(v(ot["overload"]["at_the_trip"]["sensor"]), v(ot["trip_level_at_the_sensor"]), places=6)

    def test_the_sum_of_squares_of_three_balanced_currents(self):
        peak = dev.I_LOAD
        for angle in (0.0, 0.4, 1.3):
            total = sum(0.5 * 2.5e-3 * (peak * math.cos(angle - k * 2.0 * math.pi / 3.0)) ** 2 for k in range(3))
            self.assertAlmostEqual(total, v(self.r["overvoltage"]["inductive_energy_at_rated_current"]), places=12)


class Trends(unittest.TestCase):
    def test_the_resistance_changes_peak_and_time_and_not_the_energy(self):
        small, large = lab.analyse(resistance=22.0), lab.analyse(resistance=220.0)
        self.assertAlmostEqual(v(small["precharge"]["peak_current"]), 10.0 * v(large["precharge"]["peak_current"]), places=9)
        self.assertAlmostEqual(10.0 * v(small["precharge"]["time_to_close"]), v(large["precharge"]["time_to_close"]), places=9)
        self.assertEqual(v(small["precharge"]["energy_in_resistor"]), v(large["precharge"]["energy_in_resistor"]))
        self.assertAlmostEqual(v(small["fault_during_precharge"]["energy_at_timeout"]), v(large["fault_during_precharge"]["energy_at_timeout"]), places=6)
        self.assertEqual(v(small["direct_connection"]["peak_current"]), v(large["direct_connection"]["peak_current"]))

    def test_a_larger_capacitor_stores_more_and_rises_more_slowly(self):
        base, large = lab.analyse(), lab.analyse(capacitance=940e-6)
        self.assertAlmostEqual(v(large["precharge"]["stored_energy"]), 2.0 * v(base["precharge"]["stored_energy"]), places=9)
        self.assertAlmostEqual(v(large["overvoltage"]["rise_rate_at_nominal"]), 0.5 * v(base["overvoltage"]["rise_rate_at_nominal"]), places=6)
        self.assertGreater(v(large["direct_connection"]["peak_current"]), v(base["direct_connection"]["peak_current"]))
        self.assertLess(v(large["overvoltage"]["peak_at_the_device"]), v(base["overvoltage"]["peak_at_the_device"]))

    def test_closing_earlier_leaves_a_larger_step(self):
        early, late = lab.analyse(close_share=0.8), lab.analyse(close_share=0.98)
        self.assertGreater(v(early["bypass"]["peak_current"]), v(late["bypass"]["peak_current"]))
        self.assertLess(v(early["precharge"]["time_to_close"]), v(late["precharge"]["time_to_close"]))
        self.assertAlmostEqual(v(early["bypass"]["peak_current"]) / v(early["direct_connection"]["peak_current"]), 0.2, places=9)

    def test_a_higher_threshold_reaches_a_higher_peak(self):
        low, high = lab.analyse(trip_current=36.0), lab.analyse(trip_current=50.0)
        self.assertLess(v(low["overcurrent"]["hardware_trip"]["peak_current"]), v(high["overcurrent"]["hardware_trip"]["peak_current"]))
        self.assertLess(v(lab.analyse(trip_voltage=860.0)["overvoltage"]["peak_at_the_device"]), v(lab.analyse(trip_voltage=900.0)["overvoltage"]["peak_at_the_device"]))
        # A threshold above its window is a verdict, not an error: the device then passes its design limit.
        self.assertFalse(lab.analyse(trip_voltage=910.0)["overvoltage"]["within_design_limit"])
        self.assertTrue(lab.analyse(trip_voltage=900.0)["overvoltage"]["within_design_limit"])
        loose, tight = lab.analyse(margin=5.0), lab.analyse(margin=15.0)
        self.assertGreater(v(loose["overtemperature"]["trip_level_at_the_sensor"]), v(tight["overtemperature"]["trip_level_at_the_sensor"]))
        self.assertGreater(v(loose["overtemperature"]["overload"]["time_to_trip"]), v(tight["overtemperature"]["overload"]["time_to_trip"]))


class LimitingCases(unittest.TestCase):
    def test_the_ring_without_damping_reaches_twice_the_step(self):
        ring = lab.ring(100.0, 1e-3, 1e-9, 1e-6)
        self.assertAlmostEqual(ring["peak_voltage"], 200.0, places=3)
        self.assertAlmostEqual(ring["peak_current"], 100.0 / math.sqrt(1e-3 / 1e-6), places=4)

    def test_a_heavily_damped_ring_is_the_resistor_charge(self):
        ring = lab.ring(100.0, 1e-6, 100.0, 1e-6)
        self.assertEqual(ring["peak_voltage"], 100.0)
        self.assertAlmostEqual(ring["peak_current"], 1.0, places=2)
        current, voltage = lab.ring_state(100.0, 1e-6, 100.0, 1e-6, 1e-4)
        self.assertAlmostEqual(voltage, 100.0 * (1.0 - math.exp(-1.0)), delta=0.02)
        critical = lab.ring(100.0, 1e-3, 2.0 * math.sqrt(1e-3 / 1e-6), 1e-6)
        self.assertEqual(critical["peak_voltage"], 100.0)
        self.assertAlmostEqual(critical["peak_current"], 100.0 / 1e-3 * math.sqrt(1e-3 * 1e-6) / math.e, places=9)

    def test_the_overload_step_starts_and_ends_at_the_steady_states(self):
        start = lab.overload_step(4.0, 110.0, 120.0, 0.0)
        self.assertEqual((start["sink"], start["sensor"], start["junction"]), (110.0, 110.0, 120.0))
        end = lab.overload_step(4.0, 110.0, 120.0, 1e5)
        self.assertAlmostEqual(end["sink"], 110.0 + 6 * 4.0 * lc.R_SA, places=9)
        self.assertAlmostEqual(end["sensor"], end["sink"], places=9)
        self.assertAlmostEqual(end["junction"], 120.0 + 4.0 * lc.effective_resistance(), places=9)

    def test_the_fault_current_stays_once_the_bridge_is_off(self):
        self.assertEqual(lab.fault_current(30.0, 320e3, 50e-6, 0.0), 30.0)
        self.assertAlmostEqual(lab.fault_current(30.0, 320e3, 50e-6, 25e-6), 38.0, places=9)
        self.assertEqual(lab.fault_current(30.0, 320e3, 50e-6, 50e-6), lab.fault_current(30.0, 320e3, 50e-6, 1.0))


class InvalidInputs(unittest.TestCase):
    def test_invalid_inputs_are_refused(self):
        for kwargs in ({"resistance": 0.0}, {"resistance": -47.0}, {"resistance": float("nan")}, {"resistance": 0.5},
                       {"resistance": 5000.0}, {"capacitance": 0.0}, {"capacitance": float("inf")}, {"capacitance": 2e-6},
                       {"close_share": 1.0}, {"close_share": 0.4}, {"close_share": float("nan")},
                       {"trip_current": 30.0}, {"trip_current": 58.0}, {"trip_current": -1.0},
                       {"trip_voltage": 840.0}, {"trip_voltage": 0.0}, {"margin": 0.0}, {"margin": 25.0}, {"resistance": True}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)

    def test_the_messages_say_what_is_wrong(self):
        with self.assertRaisesRegex(ValueError, "trip in normal operation"):
            lab.analyse(trip_current=31.0)
        with self.assertRaisesRegex(ValueError, "not below the limit"):
            lab.analyse(trip_current=58.0)
        with self.assertRaisesRegex(ValueError, "trip in normal operation"):
            lab.analyse(trip_voltage=845.0)
        with self.assertRaisesRegex(ValueError, "never reaches"):
            lab.analyse(resistance=5000.0)
        with self.assertRaisesRegex(ValueError, "warn in normal operation"):
            lab.analyse(margin=25.0)


class CommandLine(unittest.TestCase):
    def run_lab(self, *arguments: str) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as empty:
            return subprocess.run([sys.executable, str(LAB), *arguments], capture_output=True, text=True, cwd=empty, env={"PATH": ""}, timeout=60)

    def test_cli_prints_json_from_an_empty_directory(self):
        done = self.run_lab()
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout)
        self.assertEqual(result["model"], "practice-protection-v1")
        self.assertAlmostEqual(result["precharge"]["stored_energy"]["value"], 150.4, places=9)
        changed = json.loads(self.run_lab("--resistance", "100", "--trip-current", "55").stdout)
        self.assertAlmostEqual(changed["precharge"]["peak_current"]["value"], 8.0, places=12)
        self.assertAlmostEqual(changed["overcurrent"]["threshold"]["value"], 55.0, places=12)

    def test_cli_reports_a_bad_input(self):
        done = self.run_lab("--close-share", "1.2")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: "), done.stderr)
        self.assertEqual(done.stdout, "")

    def test_the_default_run_is_fast(self):
        import time
        start = time.perf_counter()
        self.run_lab()
        self.assertLess(time.perf_counter() - start, 3.0)


if __name__ == "__main__":
    unittest.main()
