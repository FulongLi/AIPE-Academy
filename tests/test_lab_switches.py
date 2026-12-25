"""Tests of the lab of the Foundations lesson on diodes and transistors as switches: default values, independent
recomputation, invariants, trends, limiting cases, invalid inputs and the command line."""
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/foundations"))

import diodes_and_transistors as lab  # noqa: E402

SCRIPT = "labs/foundations/diodes_and_transistors.py"


def v(quantity: dict) -> float:
    return quantity["value"]


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(ROOT / SCRIPT), *args], capture_output=True, text=True, timeout=180)


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


class Diode(unittest.TestCase):
    def test_default_values(self):
        d = lab.analyse()
        diode = d["diode"]
        self.assertAlmostEqual(v(diode["drop_exponential"]), 0.05 * math.log(2.5 / 1e-6 + 1.0))
        self.assertAlmostEqual(v(diode["drop_straight_line"]), 0.65 + 0.04 * 2.5)
        self.assertLess(abs(v(diode["difference"])), 0.02)
        self.assertAlmostEqual(v(diode["reverse_current_exponential"]), 1e-6, places=12)
        self.assertTrue(no_nan(d))

    def test_the_two_models_are_inverse_and_agree_in_the_working_range(self):
        for current in (0.5, 2.5, 5.0):
            voltage = lab.diode_voltage(current, 1e-6, 0.05)
            self.assertAlmostEqual(lab.diode_current(voltage, 1e-6, 0.05), current, places=9)
        rows = lab.analyse()["diode"]["against_current"]
        self.assertTrue(all(abs(v(row["difference"])) < 0.1 for row in rows))
        # Below the knee the straight line carries nothing; the exponential carries little.
        self.assertEqual(lab.line_current(0.5, 0.65, 0.04), 0.0)
        self.assertLess(lab.diode_current(0.5, 1e-6, 0.05), 0.03)

    def test_assume_and_check_finds_the_state(self):
        c = lab.analyse()["diode_circuit"]
        forward, reverse = c["forward"], c["reversed"]
        self.assertTrue(forward["consistent"])
        self.assertAlmostEqual(v(forward["current"]), (24.0 - 0.65) / (4.8 + 0.04))
        self.assertAlmostEqual(v(forward["diode_voltage"]) + v(forward["resistor_voltage"]), 24.0)
        self.assertTrue(reverse["consistent"])
        self.assertEqual(v(reverse["current"]), 0.0)
        self.assertEqual(v(reverse["diode_voltage"]), -24.0)
        self.assertFalse(reverse["if_assumed_on"]["consistent"])
        self.assertLess(v(reverse["if_assumed_on"]["current"]), 0.0)
        # The exponential model, solved by bisection, gives nearly the same operating point.
        exact = forward["exponential_model"]
        self.assertAlmostEqual(v(exact["current"]), v(forward["current"]), delta=0.03)
        self.assertAlmostEqual(lab.diode_current(v(exact["diode_voltage"]), 1e-6, 0.05), v(exact["current"]), places=6)
        self.assertAlmostEqual(v(exact["diode_voltage"]) + 4.8 * v(exact["current"]), 24.0, places=9)


class Transistor(unittest.TestCase):
    def test_default_values(self):
        d = lab.analyse()
        self.assertAlmostEqual(v(d["transistor"]["gain"]), 2.5)
        self.assertAlmostEqual(v(d["transistor"]["on_resistance_at_gate_on"]), 0.05)
        worst = d["worst_point"]
        self.assertAlmostEqual(v(worst["gate_voltage"]), 2.0 + math.sqrt(2.0))
        self.assertAlmostEqual(v(worst["voltage"]), 12.0, places=6)
        self.assertAlmostEqual(v(worst["current"]), 2.5, places=6)
        self.assertAlmostEqual(v(worst["power"]), 30.0, places=5)
        self.assertAlmostEqual(v(worst["share_of_the_source_voltage"]), 0.5, places=6)
        self.assertLess(v(d["fully_on"]["share_of_the_source_power"]), 0.011)

    def test_the_model_has_three_regions(self):
        self.assertEqual(lab.transistor_current(5.0, 1.9, 2.0, 2.5), 0.0)  # below the threshold
        self.assertAlmostEqual(lab.transistor_current(5.0, 4.0, 2.0, 2.5), 5.0)  # flat: k (v_GS - V_th)^2 / 2
        self.assertAlmostEqual(lab.transistor_current(0.01, 10.0, 2.0, 2.5), 0.01 / 0.05, delta=2e-4)  # a resistance
        # The two pieces meet without a step where the curve becomes flat.
        self.assertAlmostEqual(lab.transistor_current(2.0 - 1e-9, 4.0, 2.0, 2.5), lab.transistor_current(2.0, 4.0, 2.0, 2.5), places=6)

    def test_every_operating_point_lies_on_the_load_line_and_on_the_characteristic(self):
        d = lab.analyse()
        rows = d["against_gate_voltage"]
        self.assertLessEqual(len(rows), 12)
        self.assertGreaterEqual(len(rows), 7)
        for row in rows:
            gate, i, across = v(row["gate_voltage"]), v(row["current"]), v(row["voltage"])
            self.assertAlmostEqual(across + 4.8 * i, 24.0, places=9)
            self.assertAlmostEqual(lab.transistor_current(across, gate, 2.0, 2.5), i, places=5)
            self.assertAlmostEqual(v(row["source_power"]), v(row["resistor_power"]) + v(row["power"]), places=9)
        # The current rises and the voltage falls with the gate voltage; the dissipation is largest at the worst point.
        currents = [v(row["current"]) for row in rows]
        self.assertEqual(currents, sorted(currents))
        self.assertEqual(max(rows, key=lambda row: v(row["power"]))["gate_voltage"], d["worst_point"]["gate_voltage"])
        self.assertEqual(v(rows[0]["power"]), 0.0)
        self.assertEqual(rows[0]["state"], "off")
        self.assertEqual(rows[-1]["state"], "resistive region")
        self.assertLess(v(rows[-1]["power"]), 0.05 * v(d["worst_point"]["power"]))

    def test_the_worst_point_is_a_quarter_of_the_short_circuit_power_for_any_circuit(self):
        for source, r in ((24.0, 4.8), (48.0, 12.0), (12.0, 1.0)):
            worst = lab.analyse(source=source, r=r)["worst_point"]
            self.assertAlmostEqual(v(worst["power"]), source * source / (4.0 * r), places=4)
            self.assertAlmostEqual(v(worst["voltage"]), source / 2.0, places=5)


class OnState(unittest.TestCase):
    def test_default_values(self):
        o = lab.analyse()["on_state"]
        self.assertAlmostEqual(v(o["transistor"]["drop"]), 0.125)
        self.assertAlmostEqual(v(o["transistor"]["drop_from_the_square_law"]), 0.125, delta=0.002)
        self.assertAlmostEqual(v(o["transistor"]["rms_current"]), 2.5 * math.sqrt(0.5))
        self.assertAlmostEqual(v(o["transistor"]["conduction_loss"]), 0.05 * 2.5 ** 2 * 0.5)
        self.assertAlmostEqual(v(o["diode"]["average_current"]), 1.25)
        self.assertAlmostEqual(v(o["diode"]["conduction_loss"]), 0.65 * 1.25 + 0.04 * 2.5 ** 2 * 0.5)
        self.assertAlmostEqual(v(o["total"]), v(o["diode"]["conduction_loss"]) + v(o["transistor"]["conduction_loss"]))

    def test_the_duty_cycle_moves_the_loss_from_one_device_to_the_other(self):
        short, even, long = (lab.analyse(duty=d)["on_state"] for d in (0.25, 0.5, 0.75))
        self.assertLess(v(short["transistor"]["conduction_loss"]), v(even["transistor"]["conduction_loss"]))
        self.assertGreater(v(short["diode"]["conduction_loss"]), v(even["diode"]["conduction_loss"]))
        self.assertLess(v(long["diode"]["conduction_loss"]), v(even["diode"]["conduction_loss"]))
        # A resistance loses in proportion to the square of the current, a knee in proportion to the current.
        twice = lab.analyse(current=5.0)["on_state"]
        self.assertAlmostEqual(v(twice["transistor"]["conduction_loss"]), 4.0 * v(even["transistor"]["conduction_loss"]))
        self.assertAlmostEqual(v(twice["diode"]["knee_part"]), 2.0 * v(even["diode"]["knee_part"]))

    def test_a_smaller_on_resistance_loses_less(self):
        self.assertLess(v(lab.analyse(r_on=0.02)["on_state"]["transistor"]["conduction_loss"]),
                        v(lab.analyse()["on_state"]["transistor"]["conduction_loss"]))
        self.assertLess(v(lab.analyse(r_on=0.02)["fully_on"]["power"]), v(lab.analyse()["fully_on"]["power"]))


class InvalidInputAndCommandLine(unittest.TestCase):
    def test_the_script_runs_and_refuses_a_wrong_input(self):
        good = run_cli()
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertEqual(good.stderr, "")
        data = json.loads(good.stdout)
        self.assertEqual(data["model"], lab.MODEL)
        self.assertEqual(data["validation_status"], "analytical-example")
        self.assertIn("limitations", data)
        self.assertEqual(data, json.loads(json.dumps(lab.analyse())))
        changed = json.loads(run_cli("--duty", "0.25").stdout)
        self.assertAlmostEqual(v(changed["on_state"]["transistor"]["average_current"]), 0.625)
        refused = run_cli("--duty", "1.5")
        self.assertEqual(refused.returncode, 2)
        self.assertTrue(refused.stderr.startswith("error: "))
        self.assertEqual(refused.stdout, "")

    def test_wrong_values_raise(self):
        for call in (lambda: lab.analyse(duty=0.0), lambda: lab.analyse(duty=True), lambda: lab.analyse(r=0.0),
                     lambda: lab.analyse(source=float("nan")), lambda: lab.analyse(gate_on=1.5), lambda: lab.analyse(source=0.5),
                     lambda: lab.analyse(knee=-0.1), lambda: lab.analyse(i_s=3.0), lambda: lab.analyse(current=500.0),
                     lambda: lab.analyse(r_on=float("inf")), lambda: lab.analyse(source=2.0, r=0.01)):
            with self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
