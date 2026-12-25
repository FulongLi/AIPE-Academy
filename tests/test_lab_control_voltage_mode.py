"""Tests of the lab "Voltage-mode control": default values, independent recomputation, trends, limiting cases,
invalid inputs, the command line, and agreement with the other labs of the 24 V to 12 V converter."""
import cmath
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

import control_core as cc  # noqa: E402
import control_voltage_mode as lab  # noqa: E402
import switching_cell  # noqa: E402

SCRIPT = LABS / "control_voltage_mode.py"
RESULT = lab.analyse()
V_IN, L, C, R, ESR, RAMP, F_SW = 24.0, 150e-6, 100e-6, 4.8, 0.05, 2.0, 100e3


def v(quantity: dict) -> float:
    return quantity["value"]


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(item) for item in value)
    return not isinstance(value, float) or math.isfinite(value)


def plant(f: float) -> complex:
    """The control-to-output response written out again from the circuit, with nothing of the lab in it."""
    s = 2j * math.pi * f
    z_c = ESR + 1.0 / (s * C)
    z = z_c * R / (z_c + R)
    return V_IN * z / (s * L + z)


def lead(f: float, zero: float, pole: float) -> float:
    """Phase of one zero-pole pair at a frequency, in degrees."""
    return math.degrees(math.atan(f / zero) - math.atan(f / pole))


def design(kind: str) -> dict:
    return next(row for row in RESULT["designs"] if row["kind"] == kind)


class Defaults(unittest.TestCase):
    def test_result_has_the_parts_of_the_lab_contract(self):
        self.assertEqual(RESULT["validation_status"], "numerical-simulation")
        self.assertTrue(RESULT["model"] and RESULT["assumptions"] and RESULT["limitations"])
        self.assertTrue(any("not a measurement" in line for line in RESULT["limitations"]))
        self.assertTrue(any("assumed" in line for line in RESULT["assumptions"]))
        self.assertTrue(no_nan(RESULT))
        json.dumps(RESULT, allow_nan=False)

    def test_corners_of_the_plant(self):
        self.assertAlmostEqual(v(RESULT["plant"]["resonance"]), 1292.78, places=1)
        self.assertAlmostEqual(v(RESULT["plant"]["quality"]), 3.396, places=3)
        self.assertAlmostEqual(v(RESULT["plant"]["esr_zero"]), 1.0 / (2.0 * math.pi * ESR * C), places=6)

    def test_plant_at_the_crossover_is_the_circuit_recomputed(self):
        value = plant(10e3)
        at = RESULT["plant"]["at_crossover"]
        self.assertAlmostEqual(v(at["gain"]), abs(value), places=9)
        self.assertAlmostEqual(v(at["phase"]), math.degrees(cmath.phase(value)), places=9)
        self.assertAlmostEqual(v(at["phase"]), -160.34, places=2)
        self.assertAlmostEqual(v(at["gain_db"]), 20.0 * math.log10(abs(value)), places=9)

    def test_modulator(self):
        self.assertEqual(v(RESULT["modulator"]["gain"]), 1.0 / RAMP)
        self.assertEqual(v(RESULT["modulator"]["control_voltage"]), 0.5 * RAMP)

    def test_requirement_is_the_sum_of_its_parts(self):
        need = RESULT["requirement"]
        phase = math.degrees(cmath.phase(plant(10e3)))
        self.assertAlmostEqual(v(need["margin_with_integrator_alone"]), 180.0 - 90.0 + phase, places=9)
        self.assertAlmostEqual(v(need["boost_needed"]), 60.0 - (90.0 + phase), places=9)
        self.assertAlmostEqual(v(need["boost_needed"]), 130.34, places=2)
        self.assertTrue(need["met_by_type_3"])

    def test_the_three_designs(self):
        f0, fz = v(RESULT["plant"]["resonance"]), v(RESULT["plant"]["esr_zero"])
        expected = {"integrator": ([], [], 0.0), "type 2": ([f0], [fz], lead(10e3, f0, fz)),
                    "type 3": ([f0, f0], [fz, F_SW / 2.0], lead(10e3, f0, fz) + lead(10e3, f0, F_SW / 2.0))}
        phase = math.degrees(cmath.phase(plant(10e3)))
        for kind, (zeros, poles, boost) in expected.items():
            row = design(kind)
            self.assertEqual([v(z) for z in row["zeros"]], zeros, kind)
            self.assertEqual([v(p) for p in row["poles"]], poles, kind)
            self.assertAlmostEqual(v(row["boost_at_crossover"]), boost, places=9, msg=kind)
            self.assertAlmostEqual(v(row["phase_margin"]), 90.0 + phase + boost, places=9, msg=kind)
            self.assertAlmostEqual(v(row["crossover"]), 10e3, delta=0.1, msg=kind)
            self.assertEqual(row["unity_crossings"], 1, kind)
            self.assertAlmostEqual(v(row["integrator_gain"]), 2.0 * math.pi * v(row["integrator_frequency"]), places=6)
            # The gain puts the magnitude of the loop gain at one: integrator gain over omega, times the pairs, the ramp and the plant.
            s = 2j * math.pi * 10e3
            pairs = 1.0
            for zero, pole in zip(zeros, poles):
                pairs *= abs((1.0 + s / (2.0 * math.pi * zero)) / (1.0 + s / (2.0 * math.pi * pole)))
            self.assertAlmostEqual(v(row["integrator_gain"]) / abs(s) * pairs * abs(plant(10e3)) / RAMP, 1.0, places=9, msg=kind)
        self.assertAlmostEqual(v(design("type 3")["phase_margin"]), 66.17, places=2)
        self.assertAlmostEqual(v(design("type 2")["phase_margin"]), -5.15, places=2)
        self.assertAlmostEqual(v(design("integrator")["phase_margin"]), -70.34, places=2)

    def test_verdicts_of_margins_and_of_the_time_simulation(self):
        for kind, verdict in (("integrator", "unstable"), ("type 2", "unstable"), ("type 3", "stable")):
            row = design(kind)
            self.assertEqual(row["verdict"], verdict)
            self.assertEqual(row["time_simulation"]["verdict"], verdict)
        self.assertTrue(design("integrator")["time_simulation"]["control_reaches_limit"])
        self.assertLess(v(design("type 3")["time_simulation"]["output_swing_at_the_end"]), 1e-3)
        # The unstable loops have their phase below minus 180 degrees where the gain is above one: a negative gain margin.
        self.assertLess(v(design("integrator")["gain_margin"]["margin"]), 0.0)
        self.assertLess(v(design("type 2")["gain_margin"]["margin"]), 0.0)

    def test_type_3_has_no_gain_margin_below_half_the_switching_frequency(self):
        row = design("type 3")
        self.assertIsNone(row["gain_margin"])
        self.assertIn("never reaches", row["gain_margin_note"])
        self.assertGreater(v(row["lowest_phase"]["phase"]), -180.0)
        # Recomputed on a fine grid of its own.
        compensator = lab.design("type 3")
        lowest = min(math.degrees(cmath.phase(cc.loop_gain(lab.PLANT, compensator, 2j * math.pi * f))) for f in cc.log_frequencies(10.0, F_SW / 2.0, 500))
        self.assertAlmostEqual(lowest, v(row["lowest_phase"]["phase"]), places=2)

    def test_load_step(self):
        step = RESULT["load_step"]
        self.assertEqual(v(step["current_before"]), 2.5)
        self.assertEqual(v(step["current_after"]), 3.0)
        self.assertAlmostEqual(1e3 * v(step["switched"]["dip"]), 60.55, places=1)
        self.assertAlmostEqual(1e3 * v(step["averaged"]["dip"]), 61.29, places=1)
        self.assertAlmostEqual(v(step["dip_difference"]), abs(v(step["switched"]["dip"]) - v(step["averaged"]["dip"])), places=12)
        self.assertLess(v(step["dip_difference"]), 0.02 * v(step["switched"]["dip"]))
        self.assertAlmostEqual(1e6 * v(step["switched"]["recovery"]), 450.0, places=6)
        self.assertEqual(step["step_instant"], "start of a switching period")
        for model in ("switched", "averaged"):
            self.assertTrue(step[model]["recovered_within_the_run"])
            self.assertFalse(step[model]["control_reaches_limit"])
            self.assertGreater(v(step[model]["recovery"]), v(step[model]["time_of_dip"]))
        # The step cannot dip by less than the new current makes at once across the capacitor's series resistance,
        # averaged over the first period, and not by more than the open-loop peak impedance would give.
        self.assertGreater(v(step["switched"]["dip"]), 0.5 * 0.5 * ESR)
        self.assertLess(v(step["switched"]["dip"]), 0.5 * v(RESULT["output_impedance"]["peak"]["open_loop"]["impedance"]))

    def test_dip_and_recovery_are_read_on_the_means_as_stated(self):
        response = lab.step_response(10e3, True)
        metrics = lab.step_metrics(10e3, True)
        self.assertAlmostEqual(v(metrics["dip"]), 12.0 - min(response["v_out"]), places=12)
        last = max(k for k, value in enumerate(response["v_out"]) if abs(value - 12.0) > lab.BAND)
        self.assertAlmostEqual(v(metrics["recovery"]), (last + 2) * 1e-5, places=12)
        self.assertAlmostEqual(response["start"], 12.0, delta=1e-4)  # the start-up transient is over before the step

    def test_dip_and_recovery_do_not_depend_on_the_time_step(self):
        coarse, fine = lab.step_metrics(10e3, True, steps_per_period=200), lab.step_metrics(10e3, True, steps_per_period=1000)
        self.assertAlmostEqual(v(coarse["dip"]) / v(fine["dip"]), 1.0, delta=0.005)
        self.assertEqual(v(coarse["recovery"]), v(fine["recovery"]))
        self.assertEqual(f"{1e3 * v(coarse['dip']):.1f}", "60.6")
        self.assertAlmostEqual(1e3 * v(fine["dip"]), 60.5, delta=0.05)
        # The saturated step too, with the model's limit on the control voltage.
        coarse, fine = lab.step_metrics(10e3, True, lab.LARGE_STEP_LOAD, 200), lab.step_metrics(10e3, True, lab.LARGE_STEP_LOAD, 1000)
        self.assertAlmostEqual(v(coarse["dip"]) / v(fine["dip"]), 1.0, delta=0.005)
        self.assertEqual(f"{v(coarse['dip']):.2f}", f"{v(fine['dip']):.2f}")

    def test_large_step_reaches_the_limit_of_the_control_voltage(self):
        self.assertIn("limit of this model", RESULT["large_step"]["note"])
        large = RESULT["large_step"]
        self.assertEqual(v(large["current_after"]), 5.0)
        self.assertTrue(large["switched"]["control_reaches_limit"])
        self.assertGreater(v(large["switched"]["dip"]), 1.5 * v(large["dip_if_the_loop_stayed_linear"]))
        self.assertAlmostEqual(v(large["dip_if_the_loop_stayed_linear"]), 5.0 * v(RESULT["load_step"]["switched"]["dip"]), places=12)

    def test_output_impedance(self):
        compensator = lab.design("type 3")
        for row in RESULT["output_impedance"]["at"]:
            s = 2j * math.pi * v(row["frequency"])
            z_c = ESR + 1.0 / (s * C)
            z = 1.0 / (1.0 / (s * L) + 1.0 / z_c + 1.0 / R)  # inductor, capacitor branch and load in parallel
            loop = compensator(s) * plant(v(row["frequency"])) / RAMP
            self.assertAlmostEqual(v(row["open_loop"]), abs(z), places=12)
            self.assertAlmostEqual(v(row["loop_gain"]), abs(loop), places=9)
            self.assertAlmostEqual(v(row["closed_loop"]), abs(z / (1.0 + loop)), places=12)
        peak = RESULT["output_impedance"]["peak"]
        self.assertAlmostEqual(v(peak["open_loop"]["frequency"]), v(RESULT["plant"]["resonance"]), delta=10.0)
        self.assertAlmostEqual(v(peak["open_loop"]["impedance"]), 4.141, places=3)
        self.assertAlmostEqual(v(peak["closed_loop"]["impedance"]), 0.1757, places=4)
        self.assertLess(v(peak["closed_loop"]["frequency"]), 10e3)


class Trends(unittest.TestCase):
    def test_rows_of_the_interactive_figures(self):
        self.assertEqual([row["kind"] for row in RESULT["against_kind"]], list(lab.KINDS))
        for row in RESULT["against_kind"]:
            self.assertAlmostEqual(v(row["phase_margin"]), v(design(row["kind"])["phase_margin"]), places=3)
            self.assertEqual(row["verdict"], design(row["kind"])["verdict"])
        rows = RESULT["against_crossover"]
        self.assertEqual([v(row["crossover"]) for row in rows], list(lab.CROSSOVERS))
        self.assertLessEqual(len(rows), 12)
        self.assertTrue(all(row["unity_crossings"] == 1 and not row["control_reaches_limit"] for row in rows))
        default = next(row for row in rows if v(row["crossover"]) == 10e3)
        self.assertEqual(default["dip"], RESULT["load_step"]["switched"]["dip"])
        self.assertEqual(default["recovery"], RESULT["load_step"]["switched"]["recovery"])

    def test_a_higher_crossover_gives_a_smaller_and_shorter_dip(self):
        rows = RESULT["against_crossover"]
        for key in ("dip", "dip_averaged", "recovery", "recovery_averaged"):
            values = [v(row[key]) for row in rows]
            self.assertEqual(values, sorted(values, reverse=True), key)
        for row in rows:  # switched circuit and averaged model agree while the loop is linear
            self.assertAlmostEqual(v(row["dip"]) / v(row["dip_averaged"]), 1.0, delta=0.07)

    def test_phase_margin_peaks_between_the_corners(self):
        margins = [v(row["phase_margin"]) for row in RESULT["against_crossover"]]
        self.assertEqual(max(margins), margins[lab.CROSSOVERS.index(10e3)])
        self.assertTrue(all(value > 45.0 for value in margins))

    def test_a_smaller_step_dips_less_and_in_proportion(self):
        small = lab.analyse(step_load=4.4)["load_step"]
        ratio = (12.0 / 4.4 - 2.5) / 0.5
        self.assertAlmostEqual(v(small["switched"]["dip"]) / v(RESULT["load_step"]["switched"]["dip"]), ratio, delta=0.02 * ratio)

    def test_another_crossover(self):
        other = lab.analyse(crossover=5e3, simulate=False)
        self.assertAlmostEqual(v(other["designs"][2]["crossover"]), 5e3, delta=0.1)
        self.assertLess(v(other["designs"][2]["phase_margin"]), v(design("type 3")["phase_margin"]))
        self.assertGreater(v(other["designs"][2]["phase_margin"]), 0.0)
        self.assertLess(v(other["designs"][2]["integrator_gain"]), v(design("type 3")["integrator_gain"]))


class Limits(unittest.TestCase):
    def test_without_simulation_the_lab_says_what_it_skipped(self):
        quiet = lab.analyse(simulate=False)
        self.assertEqual(quiet["load_step"], {"executed": False, "reason": "--no-simulation"})
        self.assertEqual(quiet["designs"][0]["time_simulation"], {"executed": False, "reason": "--no-simulation"})
        self.assertEqual(quiet["designs"][2]["phase_margin"], design("type 3")["phase_margin"])
        self.assertNotIn("dip", quiet["against_crossover"][0])

    def test_at_low_frequency_the_loop_divides_the_impedance_by_its_gain(self):
        row = RESULT["output_impedance"]["at"][0]
        self.assertAlmostEqual(v(row["closed_loop"]) * v(row["loop_gain"]) / v(row["open_loop"]), 1.0, delta=0.01)

    def test_far_above_the_crossover_the_loop_changes_nothing(self):
        opened, closed, gain = lab.impedance(49e3, lab.design("type 3"))
        self.assertLess(gain, 0.2)
        self.assertAlmostEqual(closed / opened, 1.0, delta=0.2)

    def test_deterministic(self):
        self.assertEqual(lab.analyse(), RESULT)


class OneDesign(unittest.TestCase):
    def test_operating_point_is_that_of_the_switching_cell(self):
        cell = switching_cell.analyse(simulate=False)
        self.assertEqual(v(cell["inputs"]["v_high"]), v(RESULT["plant"]["v_in"]))
        self.assertAlmostEqual(v(cell["buck"]["output_voltage"]), v(RESULT["plant"]["v_out"]), places=12)
        self.assertAlmostEqual(v(cell["buck"]["inductor_current"]), v(RESULT["load_step"]["current_before"]), places=12)

    def test_plant_is_that_of_the_shared_model(self):
        shared = cc.Plant()
        self.assertEqual(lab.PLANT, shared)
        self.assertEqual((shared.v_in, shared.inductance, shared.capacitance, shared.load, shared.esr, shared.frequency), (V_IN, L, C, R, ESR, F_SW))
        self.assertEqual((cc.V_RAMP, cc.SENSE_GAIN), (RAMP, 1.0))
        self.assertEqual(v(RESULT["plant"]["resonance"]), shared.resonance)
        self.assertEqual(v(RESULT["plant"]["quality"]), shared.quality)
        for f in (100.0, 1e3, 1e4):
            self.assertAlmostEqual(abs(shared.control_to_output(2j * math.pi * f) - plant(f)), 0.0, places=9)
        self.assertEqual(lab.design("type 3"), cc.design_type3(shared, 10e3))


class InvalidInputs(unittest.TestCase):
    def test_invalid_inputs_are_refused(self):
        cases = [dict(crossover=0.0), dict(crossover=-1e3), dict(crossover=float("nan")), dict(crossover=float("inf")),
                 dict(crossover=True), dict(crossover=25e3), dict(crossover=40e3), dict(crossover=1500.0), dict(crossover=500.0),
                 dict(wanted_margin=0.0), dict(wanted_margin=90.0), dict(wanted_margin=float("nan")),
                 dict(step_load=0.0), dict(step_load=-1.0), dict(step_load=4.8), dict(step_load=6.0), dict(step_load=2.0),
                 dict(step_load=float("inf"))]
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                lab.analyse(simulate=False, **case)

    def test_the_message_names_what_is_wrong(self):
        with self.assertRaisesRegex(ValueError, "resonance"):
            lab.analyse(crossover=1500.0, simulate=False)
        with self.assertRaisesRegex(ValueError, "quarter of the switching frequency"):
            lab.analyse(crossover=30e3, simulate=False)


class CommandLine(unittest.TestCase):
    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        # From an empty folder and with an empty environment: the script finds what it needs by itself.
        with tempfile.TemporaryDirectory() as folder:
            return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=180, cwd=folder, env={})

    def test_default_run_prints_the_result_as_json(self):
        done = self.run_cli()
        self.assertEqual(done.returncode, 0, done.stderr)
        data = json.loads(done.stdout)
        self.assertEqual(data["designs"][2]["phase_margin"], RESULT["designs"][2]["phase_margin"])
        self.assertEqual(data["load_step"]["switched"]["dip"], RESULT["load_step"]["switched"]["dip"])

    def test_options(self):
        done = self.run_cli("--crossover", "5e3", "--no-simulation")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout)["inputs"]["crossover"]["value"], 5e3)

    def test_invalid_input_exits_with_code_2(self):
        done = self.run_cli("--crossover", "-5")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: "), done.stderr)
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
