"""Tests of the lab of the lesson on node, mesh and equivalent-circuit methods: default values, independent
recomputation, trends, limiting cases, invalid inputs and the command line."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lesson_checks import lab_runs_and_refuses, no_nan, run_cli, v  # noqa: E402

import circuit_methods as lab  # noqa: E402

SCRIPT = "labs/foundations/circuit_methods.py"


def ladder_by_hand(vs: float, rt: float, rb: float, rw: float, rl: float) -> tuple[float, float]:
    """Node voltages of the ladder by series and parallel reduction, without any equation solver."""
    right = rw + rl
    lower = rb * right / (rb + right)
    va = vs * lower / (rt + lower)
    return va, va * rl / right


class DefaultValues(unittest.TestCase):
    def setUp(self):
        self.d = lab.analyse()

    def test_node_analysis_of_the_ladder(self):
        node = self.d["node_analysis"]
        self.assertAlmostEqual(v(node["node_a_voltage"]), 10.0)
        self.assertAlmostEqual(v(node["node_b_voltage"]), 8.0)
        self.assertAlmostEqual(v(node["by_substitution"]["ratio_of_a_to_b"]), 1.25)
        va, vb = ladder_by_hand(24.0, 2.4, 2.4, 1.2, 4.8)
        self.assertAlmostEqual(v(node["node_a_voltage"]), va)
        self.assertAlmostEqual(v(node["node_b_voltage"]), vb)
        self.assertAlmostEqual(v(node["top_current"]), 14.0 / 2.4)
        self.assertAlmostEqual(v(node["bottom_current"]), 10.0 / 2.4)
        self.assertAlmostEqual(v(node["wire_current"]), v(node["load_current"]))
        self.assertAlmostEqual(v(node["source_power"]), 140.0)
        self.assertAlmostEqual(v(node["sum_of_resistor_powers"]), 140.0)
        self.assertEqual(node["unknowns"], 2)
        self.assertTrue(no_nan(self.d))

    def test_the_matrices_are_those_of_the_two_laws(self):
        g = self.d["node_analysis"]["conductance_matrix"]["value"]
        self.assertAlmostEqual(g[0][0], 1 / 2.4 + 1 / 2.4 + 1 / 1.2)
        self.assertAlmostEqual(g[1][1], 1 / 1.2 + 1 / 4.8)
        self.assertAlmostEqual(g[0][1], -1 / 1.2)
        self.assertEqual(g[0][1], g[1][0])
        self.assertEqual(self.d["node_analysis"]["right_hand_side"]["value"], [10.0, 0.0])
        r = self.d["mesh_analysis"]["resistance_matrix"]["value"]
        self.assertAlmostEqual(r[0][0], 4.8)
        self.assertAlmostEqual(r[1][1], 8.4)
        self.assertEqual((r[0][1], r[1][0]), (-2.4, -2.4))
        self.assertEqual(self.d["mesh_analysis"]["right_hand_side"]["value"], [24.0, 0.0])

    def test_mesh_analysis_agrees_with_node_analysis(self):
        node, mesh = self.d["node_analysis"], self.d["mesh_analysis"]
        self.assertAlmostEqual(v(mesh["first_mesh_current"]), 35.0 / 6.0)
        self.assertAlmostEqual(v(mesh["second_mesh_current"]), 5.0 / 3.0)
        self.assertAlmostEqual(v(mesh["first_mesh_current"]), v(node["top_current"]))
        self.assertAlmostEqual(v(mesh["second_mesh_current"]), v(node["load_current"]))
        self.assertAlmostEqual(v(mesh["node_a_voltage"]), v(node["node_a_voltage"]))
        self.assertAlmostEqual(v(mesh["node_b_voltage"]), v(node["node_b_voltage"]))

    def test_thevenin_and_norton_of_the_divider(self):
        th, norton = self.d["thevenin"], self.d["norton"]
        expected = {"open_circuit_voltage": 12.0, "resistance": 1.2, "short_circuit_current": 10.0, "load_voltage": 9.6,
                    "load_current": 2.0, "load_power": 19.2, "sag": 2.4, "heat_in_the_equivalent_resistance": 4.8,
                    "heat_in_the_real_divider": 124.8}
        for key, value in expected.items():
            self.assertAlmostEqual(v(th[key]), value, msg=key)
        self.assertAlmostEqual(v(th["with_the_wire"]["resistance"]), 2.4)
        self.assertAlmostEqual(v(th["with_the_wire"]["load_voltage"]), 8.0)
        best = th["largest_power"]
        self.assertEqual((round(v(best["load"]), 9), round(v(best["voltage"]), 9), round(v(best["current"]), 9), round(v(best["power"]), 9)),
                         (1.2, 6.0, 5.0, 30.0))
        self.assertAlmostEqual(v(best["efficiency_of_the_equivalent"]), 0.5)
        self.assertAlmostEqual(v(best["efficiency_of_the_real_divider"]), 30.0 / 180.0)
        self.assertAlmostEqual(v(norton["current"]), 10.0)
        self.assertAlmostEqual(v(norton["resistance"]), 1.2)
        self.assertAlmostEqual(v(norton["resistance_with_the_load"]), 0.96)
        self.assertAlmostEqual(v(norton["load_voltage"]), 9.6)
        self.assertAlmostEqual(v(norton["load_current"]), 2.0)

    def test_superposition(self):
        sup = self.d["superposition"]
        self.assertAlmostEqual(v(sup["first_source_alone"]["voltage"]), 9.6)
        self.assertAlmostEqual(v(sup["second_source_alone"]["voltage"]), 4.8)
        self.assertAlmostEqual(v(sup["both_sources"]["voltage"]), 14.4)
        self.assertAlmostEqual(v(sup["sum_of_the_voltages"]), 14.4)
        self.assertAlmostEqual(v(sup["sum_of_the_powers"]), 24.0)
        self.assertAlmostEqual(v(sup["both_sources"]["power"]), 43.2)

    def test_the_steps_of_the_figure(self):
        rows = self.d["against_load"]
        self.assertEqual([v(row["load"]) for row in rows], list(lab.LOADS))
        self.assertTrue(6 <= len(rows) <= 9)
        for row in rows:
            load = v(row["load"])
            self.assertAlmostEqual(v(row["voltage"]), 12.0 * load / (1.2 + load))
            self.assertAlmostEqual(v(row["voltage"]), 12.0 - 1.2 * v(row["current"]))
            self.assertAlmostEqual(v(row["power"]), v(row["voltage"]) * v(row["current"]))
            self.assertLessEqual(v(row["share_of_the_largest_power"]), 1.0)
        self.assertEqual([round(v(row["power"]), 3) for row in rows], [19.2, 26.667, 30.0, 26.667, 19.2, 11.852, 6.644])


class TrendsAndLimits(unittest.TestCase):
    def test_a_heavier_load_lowers_the_voltage_and_raises_the_current(self):
        rows = lab.analyse()["against_load"]
        voltages, currents = [v(row["voltage"]) for row in rows], [v(row["current"]) for row in rows]
        self.assertEqual(voltages, sorted(voltages))
        self.assertEqual(currents, sorted(currents, reverse=True))

    def test_the_power_is_the_same_for_two_loads_on_either_side_of_the_peak(self):
        # Loads R and Rth^2 / R take the same power.
        rows = {v(row["load"]): v(row["power"]) for row in lab.analyse()["against_load"]}
        for load in (0.3, 0.6):
            self.assertAlmostEqual(rows[load], rows[1.2 * 1.2 / load])

    def test_no_load_and_no_wire(self):
        open_circuit = lab.analyse(r_load=1e4, loads=(4.8,))
        self.assertAlmostEqual(v(open_circuit["node_analysis"]["node_a_voltage"]), 12.0, places=2)
        self.assertAlmostEqual(v(open_circuit["node_analysis"]["node_b_voltage"]), 12.0, places=2)
        self.assertAlmostEqual(v(open_circuit["thevenin"]["load_voltage"]), 12.0, places=2)
        short_wire = lab.analyse(r_wire=1e-3)
        self.assertAlmostEqual(v(short_wire["node_analysis"]["node_b_voltage"]), 9.6, places=2)
        heavy = lab.analyse(r_load=1e-3, loads=(4.8,))
        self.assertAlmostEqual(v(heavy["thevenin"]["load_current"]), 10.0, places=1)

    def test_a_spread_of_resistances_that_would_lose_digits_is_refused(self):
        for values in (dict(r_wire=1e-9), dict(r_load=1e12), dict(r_top=1e-6, r_bottom=1e3)):
            with self.subTest(values=values), self.assertRaisesRegex(ValueError, "differ by more than a factor"):
                lab.analyse(**values)
        self.assertTrue(no_nan(lab.analyse(r_wire=1e-3)))

    def test_other_values_agree_with_reduction_by_hand(self):
        for values in ((24.0, 2.4, 2.4, 1.2, 4.8), (48.0, 10.0, 15.0, 2.2, 33.0), (5.0, 1000.0, 2200.0, 470.0, 100.0), (12.0, 0.1, 50.0, 0.05, 2.0)):
            with self.subTest(values=values):
                d = lab.analyse(*values)
                va, vb = ladder_by_hand(*values)
                self.assertAlmostEqual(v(d["node_analysis"]["node_a_voltage"]), va, places=9)
                self.assertAlmostEqual(v(d["mesh_analysis"]["node_b_voltage"]), vb, places=9)
                self.assertAlmostEqual(v(d["thevenin"]["with_the_wire"]["load_voltage"]), vb, places=9)
                th = d["thevenin"]
                self.assertAlmostEqual(v(th["open_circuit_voltage"]), values[0] * values[2] / (values[1] + values[2]))
                self.assertAlmostEqual(v(th["resistance"]), values[1] * values[2] / (values[1] + values[2]))

    def test_superposition_holds_for_other_sources(self):
        for second, resistance in ((24.0, 2.4), (5.0, 10.0), (100.0, 0.5)):
            sup = lab.analyse(v_second=second, r_second=resistance)["superposition"]
            self.assertAlmostEqual(v(sup["first_source_alone"]["voltage"]) + v(sup["second_source_alone"]["voltage"]), v(sup["both_sources"]["voltage"]))
            self.assertGreater(v(sup["both_sources"]["power"]), v(sup["sum_of_the_powers"]))

    def test_the_elimination_routine(self):
        x = lab.solve([[2.0, 1.0, -1.0], [-3.0, -1.0, 2.0], [-2.0, 1.0, 2.0]], [8.0, -11.0, -3.0])
        for got, want in zip(x, (2.0, 3.0, -1.0)):
            self.assertAlmostEqual(got, want)
        # A zero on the diagonal needs a row exchange.
        y = lab.solve([[0.0, 1.0], [1.0, 0.0]], [3.0, 4.0])
        self.assertEqual(y, [4.0, 3.0])
        self.assertEqual(lab.solve([[4.0]], [2.0]), [0.5])
        for matrix, rhs in (([[1.0, 2.0], [2.0, 4.0]], [1.0, 2.0]), ([], []), ([[1.0, 2.0]], [1.0]), ([[1.0, 0.0], [0.0, 1.0]], [1.0])):
            with self.assertRaises(ValueError):
                lab.solve(matrix, rhs)


class InvalidInputs(unittest.TestCase):
    def test_non_positive_and_non_finite_inputs_are_refused(self):
        names = ("v_source", "r_top", "r_bottom", "r_wire", "r_load", "v_second", "r_second")
        for name in names:
            for bad in (0.0, -1.0, math.nan, math.inf, "2.4", True, None):
                with self.subTest(name=name, bad=bad), self.assertRaises(ValueError):
                    lab.analyse(**{name: bad})

    def test_the_list_of_loads_must_ascend(self):
        for loads in ((), (4.8, 1.2), (1.2, 1.2), (1.2, -4.8), (1.2, math.nan)):
            with self.subTest(loads=loads), self.assertRaises(ValueError):
                lab.analyse(loads=loads)

    def test_messages_name_the_input(self):
        with self.assertRaisesRegex(ValueError, "the load resistor must be positive"):
            lab.analyse(r_load=0.0)
        with self.assertRaisesRegex(ValueError, "the source voltage must be a finite number"):
            lab.analyse(v_source=math.inf)


class CommandLine(unittest.TestCase):
    def test_the_command_line_prints_json_and_refuses_a_bad_input(self):
        result = lab_runs_and_refuses(self, SCRIPT, ["--load", "0"])
        self.assertEqual(result["model"], lab.MODEL)
        self.assertAlmostEqual(v(result["thevenin"]["load_voltage"]), 9.6)

    def test_options_reach_the_analysis(self):
        import json
        done = run_cli(SCRIPT, "--load", "1.2", "--wire", "0.6", "--second-source", "24")
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout)
        self.assertAlmostEqual(v(result["thevenin"]["load_power"]), 30.0)
        self.assertAlmostEqual(v(result["inputs"]["wire_resistance"]), 0.6)
        self.assertAlmostEqual(v(result["inputs"]["second_source_voltage"]), 24.0)
        for bad in (["--top", "-2"], ["--wire", "nan"], ["--second-resistance", "0"]):
            failed = run_cli(SCRIPT, *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)

    def test_the_default_run_is_fast_and_deterministic(self):
        import time
        start = time.perf_counter()
        first = run_cli(SCRIPT).stdout
        self.assertLess(time.perf_counter() - start, 3.0)
        self.assertEqual(first, run_cli(SCRIPT).stdout)


if __name__ == "__main__":
    unittest.main()
