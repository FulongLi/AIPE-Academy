"""Tests of the lab on design-oriented analysis: default values, the factored form against the circuit, trends,
limiting cases, invalid inputs, the command line, and agreement with the other labs of the running design."""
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

import control_core as core  # noqa: E402
import control_corners as lab  # noqa: E402
import switching_cell as cell_lab  # noqa: E402

SCRIPT = LABS / "control_corners.py"


def v(quantity: dict) -> float:
    return quantity["value"]


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


def run_cli(*args: str, **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=120, **kwargs)


class DefaultDesign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = lab.analyse()

    def test_the_corners_of_the_running_design(self):
        form = self.result["factored_form"]
        self.assertEqual(self.result["model"], lab.MODEL)
        self.assertEqual(self.result["validation_status"], "analytical-example")
        self.assertAlmostEqual(form["gain"]["value"], 24.0)
        self.assertAlmostEqual(v(form["gain"]["decibel"]), 20.0 * math.log10(24.0), places=12)
        # Recomputed here from the component values alone.
        l, c, r_load, esr = 150e-6, 100e-6, 4.8, 0.05
        w0 = 1.0 / math.sqrt(l * c * (1.0 + esr / r_load))
        self.assertAlmostEqual(form["resonance"]["value"], w0 / (2.0 * math.pi), places=9)
        self.assertAlmostEqual(form["quality"]["value"], 1.0 / (w0 * (l / r_load + esr * c)), places=12)
        self.assertAlmostEqual(form["esr_zero"]["value"], 1.0 / (2.0 * math.pi * esr * c), places=9)
        self.assertAlmostEqual(form["resonance"]["value"], 1292.8, delta=0.1)
        self.assertAlmostEqual(form["quality"]["value"], 3.396, delta=0.001)
        self.assertAlmostEqual(form["esr_zero"]["value"], 31831.0, delta=1.0)
        self.assertTrue(form["poles_are_a_complex_pair"])
        self.assertTrue(no_nan(self.result))
        self.assertTrue(self.result["assumptions"] and self.result["limitations"])

    def test_it_agrees_with_the_other_labs_of_the_running_design(self):
        inputs, plant = self.result["inputs"], core.Plant()
        cell = cell_lab.analyse(simulate=False)
        for mine, theirs in (("v_in", "v_high"), ("duty", "duty"), ("inductance", "inductance"), ("capacitance", "capacitance"),
                             ("load", "load"), ("frequency", "frequency")):
            self.assertEqual(v(inputs[mine]), v(cell["inputs"][theirs]), mine)
        self.assertAlmostEqual(v(inputs["output_voltage"]), v(cell["buck"]["output_voltage"]))
        form = self.result["factored_form"]
        self.assertAlmostEqual(form["resonance"]["value"], plant.resonance, places=9)
        self.assertAlmostEqual(form["quality"]["value"], plant.quality, places=12)
        self.assertAlmostEqual(form["esr_zero"]["value"], plant.esr_zero, places=9)
        self.assertAlmostEqual(v(form["characteristic_resistance"]), plant.characteristic_resistance)
        self.assertAlmostEqual(v(self.result["damping"]["quality_from_load_alone"]), plant.quality_from_load_alone)
        self.assertEqual(v(inputs["esr"]), core.ESR)

    def test_the_factored_form_is_the_transfer_function_of_the_circuit(self):
        self.assertGreaterEqual(len(self.result["factored_check"]), 5)
        for row in self.result["factored_check"]:
            self.assertLess(v(row["largest_relative_difference"]), 1e-12)
            self.assertAlmostEqual(v(row["circuit"]), v(row["factored_form"]), places=9)
        # Independently: the circuit solved as two node equations, not as the divider of control_core.
        plant = core.Plant()
        for f in (30.0, 700.0, 1293.0, 4e3, 4e4, 3e5):
            s = 2j * math.pi * f
            # unknowns: output voltage v and voltage inside the capacitor u; the switch node is driven with 1
            # (1 - v)/(sL) = v/R + (v - u)/r ;  (v - u)/r = s C u
            u_over_v = 1.0 / (1.0 + s * plant.esr * plant.capacitance)
            out = (1.0 / (s * plant.inductance)) / (1.0 / (s * plant.inductance) + 1.0 / plant.load + (1.0 - u_over_v) / plant.esr)
            self.assertAlmostEqual(abs(plant.v_in * out / plant.factored_control_to_output(s) - 1.0), 0.0, places=12)
            # the output impedance: a test current into the output node with the switch node at zero
            z = 1.0 / (1.0 / (s * plant.inductance) + 1.0 / plant.load + (1.0 - u_over_v) / plant.esr)
            self.assertAlmostEqual(abs(z / lab.factored_impedance(plant, s) - 1.0), 0.0, places=12)

    def test_the_straight_lines_have_the_slopes_and_corners_the_lab_states(self):
        plant = core.Plant()
        lines = self.result["asymptotes"]
        self.assertTrue(lines["zero_lies_above_the_resonance"])
        self.assertAlmostEqual(core.db(lab.asymptote(plant, 50.0) / lab.asymptote(plant, 500.0)), 0.0)
        self.assertAlmostEqual(core.db(lab.asymptote(plant, 20e3) / lab.asymptote(plant, 2e3)), v(lines["between_resonance_and_zero"]["slope"]))
        self.assertAlmostEqual(core.db(lab.asymptote(plant, 1e6) / lab.asymptote(plant, 1e5)), v(lines["above_the_zero"]["slope"]))
        # above the zero the line is r / (w L) times the input voltage: the capacitance has dropped out
        self.assertAlmostEqual(lab.asymptote(plant, 1e5), plant.v_in * plant.esr * plant.load / (plant.esr + plant.load) / (2 * math.pi * 1e5 * plant.inductance), places=9)
        self.assertAlmostEqual(v(lines["line_at_10_khz"]), core.db(24.0 * (plant.resonance / 10e3) ** 2), places=9)

    def test_the_errors_of_the_lines(self):
        error = self.result["asymptote_error"]
        self.assertAlmostEqual(v(error["at_the_resonance"]), v(error["twenty_log_q"]), delta=0.02)
        self.assertAlmostEqual(v(error["at_the_zero"]), 10.0 * math.log10(2.0), delta=0.02)
        self.assertLess(v(error["a_decade_below_the_resonance"]), 0.1)
        self.assertLess(v(error["a_decade_above_the_zero"]), 0.05)
        self.assertGreater(v(error["highest_point"]["above_the_flat_line"]), v(error["at_the_resonance"]))
        self.assertLess(v(error["highest_point"]["frequency"]), self.result["factored_form"]["resonance"]["value"])
        for row in error["rows"]:
            self.assertAlmostEqual(v(row["exact"]) - v(row["straight_lines"]), v(row["error"]), places=9)
            self.assertGreater(v(row["error"]), 0.0)

    def test_the_damping_has_two_parts_that_add(self):
        damping = self.result["damping"]
        self.assertAlmostEqual(v(damping["from_load"]) + v(damping["from_series_resistance"]), 1.0 / v(damping["quality"]), places=12)
        self.assertGreater(v(damping["from_load"]), v(damping["from_series_resistance"]))
        self.assertLess(v(damping["quality"]), v(damping["quality_from_load_alone"]))
        self.assertLess(v(damping["quality"]), v(damping["quality_from_series_resistance_alone"]))
        qualities = [v(row["quality"]) for row in damping["against_load"]]
        self.assertEqual(qualities, sorted(qualities))
        for row in damping["against_load"]:
            self.assertLess(v(row["quality"]), min(v(row["from_load_alone"]), v(row["from_series_resistance_alone"])))

    def test_the_output_impedance(self):
        z, plant = self.result["output_impedance"], core.Plant()
        self.assertAlmostEqual(v(z["peak"]["frequency"]), plant.resonance, delta=0.01 * plant.resonance)
        self.assertLess(v(z["peak"]["magnitude"]), plant.load)
        self.assertGreater(v(z["peak"]["magnitude"]), 3.0 * v(z["corner_of_the_lines"]))
        self.assertAlmostEqual(v(z["peak"]["magnitude"]), v(z["q_times_the_corner"]), delta=0.01)
        self.assertGreaterEqual(v(z["peak"]["magnitude"]), max(v(row["exact"]) for row in z["rows"]))
        self.assertAlmostEqual(v(z["at_100_hz"]), 2 * math.pi * 100.0 * plant.inductance, delta=0.002)
        self.assertAlmostEqual(v(z["high_frequency_level"]), 0.05 * 4.8 / 4.85, places=12)

    def test_the_switched_circuit_agrees(self):
        simulation = self.result["simulation"]
        self.assertTrue(simulation["executed"])
        self.assertTrue(simulation["agree_within_half_a_decibel"])
        self.assertLess(v(simulation["largest_difference"]), 0.02)
        for point in simulation["points"]:
            self.assertLess(abs(v(point["phase_difference"])), 0.1)
        self.assertFalse(self.result["aipe_tool"]["executed"])
        self.assertIn("no AIPE tool", self.result["aipe_tool"]["skipped"])


class TrendsAndLimits(unittest.TestCase):
    def rows(self, **kwargs) -> dict:
        return {row["doubled"]: row for row in lab.analyse(simulate=False, **kwargs)["sensitivity"]}

    def test_each_component_moves_what_it_sets(self):
        rows = self.rows()
        root = 1.0 / math.sqrt(2.0)
        self.assertAlmostEqual(v(rows["L"]["resonance_ratio"]), root, places=9)
        self.assertEqual(v(rows["L"]["esr_zero_ratio"]), 1.0)
        self.assertLess(v(rows["L"]["quality_ratio"]), 1.0)
        self.assertAlmostEqual(v(rows["C"]["resonance_ratio"]), root, places=9)
        self.assertAlmostEqual(v(rows["C"]["esr_zero_ratio"]), 0.5)
        self.assertGreater(v(rows["C"]["quality_ratio"]), 1.0)
        self.assertAlmostEqual(v(rows["R"]["resonance_ratio"]), 1.0, delta=0.01)
        self.assertEqual(v(rows["R"]["esr_zero_ratio"]), 1.0)
        self.assertGreater(v(rows["R"]["quality_ratio"]), 1.7)
        self.assertAlmostEqual(v(rows["r"]["resonance_ratio"]), 1.0, delta=0.01)
        self.assertAlmostEqual(v(rows["r"]["esr_zero_ratio"]), 0.5)
        self.assertLess(v(rows["r"]["quality_ratio"]), 1.0)
        for name in "LCRr":
            self.assertEqual(v(rows[name]["gain_change"]), 0.0)
        self.assertAlmostEqual(v(rows["V_in"]["gain_change"]), 20.0 * math.log10(2.0))
        self.assertEqual((v(rows["V_in"]["resonance_ratio"]), v(rows["V_in"]["quality_ratio"]), v(rows["V_in"]["esr_zero_ratio"])), (1.0, 1.0, 1.0))

    def test_the_capacitance_steps(self):
        steps = lab.analyse(simulate=False)["capacitance_steps"]
        self.assertEqual([v(row["capacitance"]) for row in steps], list(lab.CAPACITANCE_STEPS))
        self.assertLessEqual(len(steps), 12)
        for a, b in zip(steps, steps[1:]):
            self.assertGreater(v(a["resonance"]), v(b["resonance"]))
            self.assertGreater(v(a["esr_zero"]), v(b["esr_zero"]))
            self.assertLess(v(a["quality"]), v(b["quality"]))
            self.assertAlmostEqual(v(a["line_at_100_khz"]), v(b["line_at_100_khz"]), places=9)
        for row in steps:
            self.assertLess(v(row["esr_zero"]), 100e3)
            self.assertGreater(v(row["resonance"]), 100.0)

    def test_limiting_cases(self):
        r0 = math.sqrt(150e-6 / 100e-6)
        almost_none = lab.analyse(esr=1e-9, simulate=False)
        self.assertAlmostEqual(almost_none["factored_form"]["quality"]["value"], 4.8 / r0, places=6)
        self.assertGreater(almost_none["factored_form"]["esr_zero"]["value"], 1e12)
        no_load = lab.analyse(load=1e9, simulate=False)
        self.assertAlmostEqual(no_load["factored_form"]["quality"]["value"], r0 / 0.05, places=5)
        heavy = lab.analyse(load=0.5, simulate=False)
        self.assertFalse(heavy["factored_form"]["poles_are_a_complex_pair"])
        self.assertTrue(no_nan(heavy))
        # a zero below the resonance: the lines still follow the curve far from the corners
        low_zero = lab.analyse(esr=2.0, capacitance=470e-6, simulate=False)
        self.assertFalse(low_zero["asymptotes"]["zero_lies_above_the_resonance"])
        self.assertTrue(no_nan(low_zero))
        other = lab.analyse(v_in=48.0, duty=0.25, simulate=False)
        self.assertAlmostEqual(v(other["inputs"]["output_voltage"]), 12.0)
        self.assertAlmostEqual(v(other["line_to_output"]["gain"]["decibel"]), 20.0 * math.log10(0.25))

    def test_a_skipped_simulation_says_so(self):
        self.assertIn("--no-simulation", lab.analyse(simulate=False)["simulation"]["skipped"])
        odd = lab.analyse(frequency=95e3)["simulation"]
        self.assertFalse(odd["executed"])
        self.assertIn("does not divide", odd["skipped"])

    def test_invalid_inputs(self):
        for kwargs in ({"esr": 0.0}, {"esr": -0.1}, {"load": 0.0}, {"inductance": -1e-6}, {"capacitance": float("nan")},
                       {"duty": 1.0}, {"duty": 0.0}, {"v_in": float("inf")}, {"frequency": 0.0}, {"load": True}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(simulate=False, **kwargs)


class CommandLine(unittest.TestCase):
    def test_cli_prints_json_and_is_deterministic(self):
        first, second = run_cli(), run_cli()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        data = json.loads(first.stdout)
        self.assertAlmostEqual(data["factored_form"]["quality"]["value"], core.Plant().quality)
        other = json.loads(run_cli("--capacitance", "220e-6", "--no-simulation").stdout)
        self.assertLess(other["factored_form"]["resonance"]["value"], data["factored_form"]["resonance"]["value"])

    def test_cli_runs_from_an_empty_directory_with_an_empty_environment(self):
        with tempfile.TemporaryDirectory() as folder:
            done = run_cli("--no-simulation", cwd=folder, env={})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout)["model"], lab.MODEL)

    def test_cli_rejects_invalid_input(self):
        done = run_cli("--esr", "0")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: "))
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
