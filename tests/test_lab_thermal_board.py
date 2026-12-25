"""Tests of the lab on cooling a surface-mount device through the board: default values, an independent
recomputation of its elements, trends, limiting cases, invalid inputs, the command line, and agreement with the
labs of the two running designs."""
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

import loss_core as lc  # noqa: E402
import loss_position as position_lab  # noqa: E402
import switching_cell as cell_lab  # noqa: E402
import thermal_board as lab  # noqa: E402
import thermal_chain as chain_lab  # noqa: E402


def v(quantity: dict) -> float:
    return quantity["value"]


def run_cli(*args: str, **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(LABS / "thermal_board.py"), *args], capture_output=True, text=True, timeout=120, **kwargs)


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


class Defaults(unittest.TestCase):
    def setUp(self):
        self.r = lab.analyse()

    def test_contract(self):
        r = self.r
        self.assertEqual(r["model"], lab.MODEL)
        self.assertEqual(r["validation_status"], "numerical-simulation")
        self.assertTrue(r["assumptions"] and r["limitations"])
        self.assertTrue(no_nan(r))
        self.assertEqual(r["cross_check"]["executed"], False)
        self.assertIn("no AIPE tool", r["cross_check"]["reason"])
        self.assertEqual(lab.analyse(), r)                                    # deterministic
        for line in lab.ASSUMED:
            self.assertIn("assumed", line)
        self.assertIn("Model results, not measurements.", r["limitations"])

    def test_default_values(self):
        c = self.r["chain"]
        self.assertAlmostEqual(v(self.r["loss"]["small_switch"]["total"]), 0.6005, places=4)
        self.assertAlmostEqual(v(c["junction_to_ambient"]), 74.48, places=2)
        self.assertAlmostEqual(v(c["junction"]), 84.73, places=2)
        self.assertAlmostEqual(v(c["fin_efficiency"]), 0.876, places=3)
        self.assertTrue(c["within_design_limit"])
        self.assertAlmostEqual(v(c["margin_to_design_limit"]), 150.0 - v(c["junction"]), places=9)

    def test_elements_recomputed_independently(self):
        e = self.r["elements"]
        # One barrel: a tube 1.6 mm long with an outer diameter of 0.30 mm and a wall of 25 um, of copper.
        wall = math.pi * (0.15e-3 ** 2 - 0.125e-3 ** 2)
        self.assertAlmostEqual(v(e["one_via"]), 1.6e-3 / (390.0 * wall), places=6)
        laminate = 1.6e-3 / (0.3 * (25e-6 - 9 * math.pi * 0.15e-3 ** 2))
        self.assertAlmostEqual(v(e["laminate_under_pad"]), laminate, places=6)
        self.assertAlmostEqual(v(e["pad_to_far_side"]), 1.0 / (1.0 / laminate + 9.0 / v(e["one_via"])), places=6)
        self.assertAlmostEqual(v(e["fin_length"]), math.sqrt(390.0 * 35e-6 / 10.0), places=12)
        self.assertAlmostEqual(v(e["cooled_area"]), 2 * 8.0 - 0.25, places=9)
        c = self.r["chain"]
        self.assertAlmostEqual(v(c["copper_to_air"]), 1.0 / (10.0 * 15.75e-4), places=9)
        self.assertAlmostEqual(v(c["junction_to_ambient"]), 2.0 + v(c["spreading"]) + v(c["copper_to_air"]), places=9)
        self.assertAlmostEqual(v(c["junction"]), 40.0 + v(self.r["loss"]["small_switch"]["total"]) * v(c["junction_to_ambient"]), places=9)
        # Along the path the temperatures fall: junction, pad, mean surface, the copper's rim, ambient.
        order = [v(c[k]) for k in ("junction", "pad", "surface_mean", "copper_edge", "ambient")]
        self.assertEqual(order, sorted(order, reverse=True))

    def test_the_script_checks_itself(self):
        check = self.r["validation"]
        self.assertLess(v(check["energy_balance_error"]), 1e-9)
        self.assertLess(v(check["change_with_twice_the_rings"]), 2e-3)
        self.assertLess(v(check["single_foil_one_face"]["difference"]), 5e-3)
        self.assertLess(v(check["ideal_conductor_against_one_over_hA"]), 1e-4)

    def test_bessel_functions_of_the_check(self):
        # Known values of the modified Bessel functions at 1: I0 = 1.2661, I1 = 0.5652, K0 = 0.4210, K1 = 0.6019.
        for value, known in zip(lab.bessel(1.0), (1.266066, 0.565159, 0.421024, 0.601907)):
            self.assertAlmostEqual(value, known, places=5)
        # The Wronskian I0 K1 + I1 K0 = 1/x holds at the arguments the fin uses.
        for x in (0.05, 0.08, 0.5, 2.0):
            i0, i1, k0, k1 = lab.bessel(x)
            self.assertAlmostEqual((i0 * k1 + i1 * k0) * x, 1.0, places=6)

    def test_banded_solver_against_a_small_system(self):
        # 4 unknowns: [[4,-1,-1,0],[-1,4,-1,-1],[-1,-1,4,-1],[0,-1,-1,4]] x = [1,2,3,4]
        x = lab.solve_banded([4.0, 4.0, 4.0, 4.0], [-1.0, -1.0, -1.0, 0.0], [-1.0, -1.0, 0.0, 0.0], [1.0, 2.0, 3.0, 4.0])
        matrix = [[4, -1, -1, 0], [-1, 4, -1, -1], [-1, -1, 4, -1], [0, -1, -1, 4]]
        for row, right in zip(matrix, (1.0, 2.0, 3.0, 4.0)):
            self.assertAlmostEqual(sum(a * b for a, b in zip(row, x)), right, places=12)


class TrendsAndLimits(unittest.TestCase):
    def test_more_copper_more_vias_more_air_all_help(self):
        base = v(lab.analyse()["chain"]["junction_to_ambient"])
        self.assertLess(v(lab.analyse(copper_area=16.0)["chain"]["junction_to_ambient"]), base)
        self.assertLess(v(lab.analyse(vias=25)["chain"]["junction_to_ambient"]), base)
        self.assertGreater(v(lab.analyse(vias=0)["chain"]["junction_to_ambient"]), base)
        self.assertLess(v(lab.analyse(h=20.0)["chain"]["junction_to_ambient"]), base)
        self.assertGreater(v(lab.analyse(near_area=1.0)["chain"]["junction_to_ambient"]), base)
        hot, cool = lab.analyse(t_ambient=60.0)["chain"], lab.analyse()["chain"]
        self.assertAlmostEqual(v(hot["junction"]) - v(cool["junction"]), 20.0, places=9)   # every kelvin of ambient appears at the junction

    def test_the_area_curve_falls_and_flattens(self):
        r = lab.analyse()
        values = [v(row["junction_to_ambient"]) for row in r["against_area"]["rows"]]
        self.assertEqual(values, sorted(values, reverse=True))
        self.assertLess(v(r["against_area"]["floor"]["junction_to_ambient"]), values[-1])
        self.assertGreater(v(r["against_area"]["floor"]["junction_to_ambient"]), lab.R_JUNCTION_PAD)

    def test_near_area_equal_to_the_far_one_is_the_default(self):
        self.assertEqual(lab.analyse(near_area=8.0)["chain"], lab.analyse()["chain"])
        nearly = lab.analyse(near_area=7.99)["chain"]
        self.assertAlmostEqual(v(nearly["junction_to_ambient"]), v(lab.analyse()["chain"]["junction_to_ambient"]), delta=0.05)

    def test_limiting_cases(self):
        # A perfect conductor in place of the copper: the board is the air film alone.
        ideal = lab.board_model(8e-4, 1e-9, 10.0, 10.0, k_copper=1e9)
        self.assertAlmostEqual(ideal["board"], 1.0 / (10.0 * 15.75e-4), delta=1e-3)
        # No path through the board and no copper on the far face's side of the model: one foil, one face, the closed form.
        single = lab.board_model(8e-4, 1e12, 10.0, 0.0, k_laminate=0.0)["board"]
        self.assertAlmostEqual(single, lab.annular_fin(8e-4, 10.0), delta=1e-3 * single)
        # A short fin is nearly isothermal: its resistance is close to 1 / (h A) of the ring it covers.
        small = lab.annular_fin(1e-4, 10.0)
        self.assertAlmostEqual(small, 1.0 / (10.0 * (1e-4 - lab.PAD_AREA)), delta=0.03 * small)
        # Many vias: the pad and the far copper under it are one temperature, and more vias change nothing more.
        self.assertLess(lab.through_resistance(25), lab.through_resistance(9))
        self.assertAlmostEqual(lab.through_resistance(0), 1.6e-3 / (0.3 * 25e-6), places=9)

    def test_invalid_inputs(self):
        for kwargs in ({"copper_area": 0.0}, {"copper_area": -1.0}, {"copper_area": 0.5}, {"copper_area": 500.0},
                       {"copper_area": float("nan")}, {"vias": -1}, {"vias": 26}, {"vias": 2.5}, {"vias": True},
                       {"h": 0.0}, {"h": 1000.0}, {"h": float("inf")}, {"t_ambient": 150.0}, {"t_ambient": float("nan")},
                       {"near_area": 0.1}, {"near_area": 9.0}, {"near_area": -1.0}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)


class OneDesign(unittest.TestCase):
    def test_the_small_switch_is_the_upper_switch_of_the_buck_cell(self):
        cell = cell_lab.analyse()
        small = lab.analyse()["loss"]["small_switch"]
        self.assertEqual(v(small["rms_current"]), v(cell["buck"]["upper_position"]["rms"]))
        self.assertEqual(v(small["switching_frequency"]), v(cell["inputs"]["frequency"]))
        self.assertEqual((v(cell["inputs"]["v_high"]), v(cell["buck"]["output_voltage"]), v(cell["buck"]["inductor_current"])), (24.0, 12.0, 2.5))
        self.assertAlmostEqual(v(small["conduction"]), 0.080 * v(cell["buck"]["upper_position"]["rms"]) ** 2, places=12)
        self.assertAlmostEqual(v(small["switching"]), 3.5e-6 * 100e3, places=12)

    def test_the_inverter_position_is_that_of_the_thermal_lessons(self):
        chain, position = chain_lab.analyse(), position_lab.analyse(fit=False, chain=False)
        inverter = lab.analyse()["decision"]["inverter_position"]
        self.assertEqual(v(inverter["loss"]), v(chain["loss"]["per_device"]))
        self.assertAlmostEqual(v(inverter["loss"]), v(position["loss"]["at_junction_temperature"]["total"]), places=9)
        self.assertEqual(v(inverter["junction_to_case"]), v(chain["cooling"]["junction_to_case"]))
        self.assertEqual(v(inverter["on_the_heat_sink"]["junction"]), v(chain["temperatures"]["junction"]))
        r = lab.analyse()
        self.assertEqual(v(r["inputs"]["ambient_temperature"]), v(chain["cooling"]["ambient_temperature"]))
        self.assertEqual(v(r["inputs"]["junction_design_limit"]), v(chain["cooling"]["junction_design_limit"]))
        self.assertAlmostEqual(v(inverter["on_the_board"]["junction"]),
                               40.0 + v(inverter["loss"]) * v(inverter["on_the_board"]["junction_to_ambient"]), places=9)
        self.assertTrue(inverter["heat_sink_needed"])
        self.assertFalse(inverter["on_the_board"]["within_design_limit"])


class CommandLine(unittest.TestCase):
    def test_default_run(self):
        done = run_cli()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout)["chain"], json.loads(json.dumps(lab.analyse()["chain"])))

    def test_arguments(self):
        done = run_cli("--copper-area", "16", "--near-area", "1", "--vias", "0", "--h", "5", "--t-ambient", "25")
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout)
        self.assertEqual(result["chain"], json.loads(json.dumps(lab.analyse(16.0, 0, 5.0, 25.0, 1.0)["chain"])))
        self.assertEqual(v(result["inputs"]["copper_area_near_face"]), 1.0)

    def test_runs_from_an_empty_directory_without_a_path(self):
        with tempfile.TemporaryDirectory() as folder:
            done = run_cli(cwd=folder, env={})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout)["model"], lab.MODEL)

    def test_failure(self):
        done = run_cli("--vias", "40")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: vias must lie between 0 and 25"))
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
