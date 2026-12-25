"""Tests of the lab practice_bring_up.py: defaults, trends, limiting cases, invalid inputs and the command line."""
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))

import device_core as dev  # noqa: E402
import loss_core as lc  # noqa: E402
import practice_bring_up as lab  # noqa: E402

SCRIPT = ROOT / "labs/power-electronics/practice_bring_up.py"


def v(quantity: dict) -> float:
    return quantity["value"]


class Defaults(unittest.TestCase):
    def test_the_result_follows_the_lab_contract(self):
        r = lab.analyse()
        self.assertEqual(r["model"], "practice-bring-up-v1")
        self.assertEqual(r["validation_status"], "analytical-example")
        self.assertTrue(r["assumptions"] and r["limitations"])
        self.assertIn("not measurements", " ".join(r["limitations"]))
        self.assertFalse(r["cross_check"]["aipe_tools"]["executed"])
        self.assertFalse(r["cross_check"]["measurement"]["executed"])
        self.assertEqual([stage["stage"] for stage in r["plan"]], [0, 1, 2, 3, 4])
        json.dumps(r, allow_nan=False)

    def test_default_values(self):
        r = lab.analyse()
        rows = r["voltage_stages"]["rows"]
        self.assertEqual([v(row["dc_link_voltage"]) for row in rows], [48.0, 100.0, 200.0, 400.0, 600.0, 800.0])
        self.assertAlmostEqual(v(r["voltage_stages"]["test_current_peak"]), 0.25 * dev.I_LOAD, places=12)
        self.assertAlmostEqual(v(rows[0]["stored_energy"]), 0.54144, places=9)
        self.assertAlmostEqual(v(rows[-1]["stored_energy"]), 150.4, places=9)
        self.assertAlmostEqual(v(rows[0]["supply_current"]["expected"]), 0.0652, places=3)
        self.assertAlmostEqual(v(rows[0]["device_peak_voltage"]), 60.3, places=1)
        self.assertAlmostEqual(v(r["auxiliary"]["auxiliary_current"]["expected"]), 0.364, places=3)
        self.assertEqual([v(row["share_of_rated_power"]) for row in r["power_stages"]["rows"]], [0.25, 0.5, 0.75, 1.0])
        self.assertAlmostEqual(v(r["power_stages"]["rows"][-1]["sink_temperature"]), 88.83, places=2)
        self.assertAlmostEqual(v(r["power_stages"]["wait"]["wait_time"]), 449.36, places=2)

    def test_the_modulation_index_drives_the_test_current(self):
        r = lab.analyse()
        resistance, impedance = lab.phase_impedance(25.0)
        self.assertAlmostEqual(resistance, lc.R_INDUCTOR + dev.MOSFET.r_on(25.0), places=12)
        self.assertAlmostEqual(impedance, math.hypot(resistance, 2.0 * math.pi * 50.0 * 2.5e-3), places=12)
        for row in r["voltage_stages"]["rows"]:
            self.assertAlmostEqual(v(row["modulation_index"]) * v(row["dc_link_voltage"]) / 2.0, v(r["voltage_stages"]["test_current_peak"]) * impedance, places=9)
            self.assertLessEqual(v(row["modulation_index"]), 1.0)

    def test_the_parts_of_the_loss_add_up(self):
        for row in lab.analyse()["voltage_stages"]["rows"]:
            self.assertAlmostEqual(sum(v(part) for part in row["loss_parts"].values()), v(row["supply_power"]), places=9)
            self.assertAlmostEqual(v(row["loss_parts"]["inductor_core"]), 10.0 * (v(row["dc_link_voltage"]) / 800.0) ** 2, places=12)


class Trends(unittest.TestCase):
    def test_a_larger_capacitor_stores_more_and_changes_nothing_else(self):
        base, larger = lab.analyse(), lab.analyse(c_link=1e-3)
        for a, b in zip(base["voltage_stages"]["rows"], larger["voltage_stages"]["rows"]):
            self.assertAlmostEqual(v(b["stored_energy"]) / v(a["stored_energy"]), 1e-3 / 470e-6, places=9)
            self.assertEqual(a["supply_current"], b["supply_current"])
        self.assertLess(v(larger["energy"]["voltage_at_which_the_capacitor_stores_it"]), v(base["energy"]["voltage_at_which_the_capacitor_stores_it"]))

    def test_more_test_current_means_more_loss_and_more_overshoot(self):
        base, more = lab.analyse(), lab.analyse(test_current=0.5)
        for a, b in zip(base["voltage_stages"]["rows"], more["voltage_stages"]["rows"]):
            self.assertGreater(v(b["supply_power"]), v(a["supply_power"]))
            self.assertGreater(v(b["turn_off_overshoot"]), v(a["turn_off_overshoot"]))

    def test_band_and_limit_follow_their_inputs(self):
        r = lab.analyse(tolerance=0.1, margin=2.0)
        row = r["voltage_stages"]["rows"][0]["supply_current"]
        self.assertAlmostEqual(v(row["high"]), 1.1 * v(row["expected"]), places=12)
        self.assertAlmostEqual(v(row["limit"]), 2.0 * v(row["expected"]), places=12)

    def test_a_warmer_laboratory_gives_warmer_readings(self):
        base, warm = lab.analyse(), lab.analyse(t_ambient=35.0)
        for a, b in zip(base["power_stages"]["rows"], warm["power_stages"]["rows"]):
            self.assertGreater(v(b["sink_temperature"]), v(a["sink_temperature"]) + 9.9)
            self.assertGreater(v(b["loss_per_device"]), v(a["loss_per_device"]))

    def test_temperatures_and_losses_rise_with_the_power(self):
        rows = lab.analyse()["power_stages"]["rows"]
        for key in ("loss_per_device", "sink_temperature", "junction_temperature", "dc_supply_current", "device_peak_voltage"):
            values = [v(row[key]) for row in rows]
            self.assertEqual(values, sorted(values), key)
        self.assertAlmostEqual(v(rows[-1]["dc_supply_current"]), (10_000.0 + v(rows[-1]["loss_of_the_power_stage"])) / 800.0, places=12)


class LimitingCases(unittest.TestCase):
    def test_a_lower_starting_voltage_cannot_drive_the_rated_current(self):
        r = lab.analyse(v_start=24.0)
        self.assertIn("skipped", r["voltage_stages"]["rated_current_at_the_starting_voltage"])
        self.assertEqual(v(r["voltage_stages"]["rows"][0]["dc_link_voltage"]), 24.0)
        self.assertAlmostEqual(v(r["energy"]["at_the_starting_voltage"]), 0.5 * 470e-6 * 24.0 ** 2, places=12)

    def test_the_two_point_rule_tends_to_the_capacitive_energy_at_no_current(self):
        tiny = lab.switching_loss_of_a_position(800.0, 0.05, 25.0)
        self.assertLess(abs(tiny["at_peak"] / tiny["e0"] - 1.0), 0.1)
        self.assertAlmostEqual(tiny["e0"], dev.MOSFET.q_oss(800.0) * 800.0, places=15)

    def test_after_a_long_wait_the_trace_reaches_the_settled_value(self):
        r = lab.analyse()
        final = v(r["power_stages"]["rows"][0]["sink_temperature"])
        first_stage = [point for point in lab.thermal_trace(r, 30) if point[0] <= v(r["power_stages"]["wait"]["wait_time"]) + 1e-9]
        self.assertAlmostEqual(first_stage[0][1], 25.0, places=9)
        self.assertAlmostEqual(final - first_stage[-1][1], 0.05 * (final - 25.0), places=9)


class InvalidInputs(unittest.TestCase):
    def test_invalid_inputs_are_refused(self):
        for kwargs in ({"c_link": 0.0}, {"c_link": float("nan")}, {"v_start": 100.0}, {"v_start": -5.0}, {"v_start": 5.0},
                       {"test_current": 0.0}, {"test_current": 1.2}, {"tolerance": 0.0}, {"tolerance": 1.0},
                       {"margin": 1.1}, {"margin": float("inf")}, {"t_ambient": 80.0}, {"t_ambient": float("nan")}, {"c_link": True}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)


class CommandLine(unittest.TestCase):
    def run_script(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=60)

    def test_smoke(self):
        done = self.run_script()
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout)
        self.assertEqual(result, json.loads(json.dumps(lab.analyse())))

    def test_an_option_changes_the_result(self):
        done = self.run_script("--c-link", "1e-3")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertAlmostEqual(v(json.loads(done.stdout)["energy"]["at_the_full_voltage"]), 320.0, places=9)

    def test_failure(self):
        done = self.run_script("--margin", "1.1")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: "))
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
