"""Tests for labs/power-electronics/simulation_netlist.py: the netlist, the fixed-step solver, the reading of its
result (steady state, time step, switch resistance), the parser of ngspice's measurements on a synthetic output, the
path taken when ngspice is absent, and the command line. Standard library only."""
import json
import math
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
LAB_PATH = ROOT / "labs" / "power-electronics" / "simulation_netlist.py"
for folder in ("labs/power-electronics", "labs"):
    if str(ROOT / folder) not in sys.path:
        sys.path.insert(0, str(ROOT / folder))

import buck_open  # noqa: E402
import simulation_netlist as lab  # noqa: E402
import switching_cell  # noqa: E402


def v(quantity: dict) -> float:
    return quantity["value"]


# What ngspice prints for .meas lines in batch mode has this shape; the text is made up for the test.
SYNTHETIC_OUTPUT = """
Note: No compatibility mode selected!

Circuit: * open-loop buck converter, 24 v in, duty cycle 0.5, ideal switches

Doing analysis at TEMP = 27.000000 and TNOM = 27.000000

No. of Data Rows : 412345

  Measurements for Transient Analysis

vout_mean           =  1.195100e+01 from=  1.999000e-02 to=  2.000000e-02
vout_prev           =  1.195099e+01 from=  1.998000e-02 to=  1.999000e-02
vout_pp             =  5.010000e-03 from=  1.999000e-02 to=  2.000000e-02
il_mean             =  2.489800e+00 from=  1.999000e-02 to=  2.000000e-02
il_pp               =  4.002000e-01 from=  1.999000e-02 to=  2.000000e-02
something_else      =  7.000000e+00
il_broken           =  failed
"""


class DefaultCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = lab.default()

    def test_metadata_and_serialisation(self):
        r = self.r
        self.assertEqual((r["model"], r["validation_status"]), (lab.MODEL, "numerical-simulation"))
        self.assertTrue(r["assumptions"] and r["limitations"] and r["assumed"])
        self.assertIn("not a measurement", " ".join(r["limitations"]))
        self.assertEqual(r["inputs"]["time_step"]["unit"], "s")
        self.assertEqual((r["inputs"]["steps_per_period"], r["inputs"]["periods"]), (200, 2000))
        json.dumps(r, allow_nan=False)

    def test_the_netlist_states_the_circuit(self):
        text = self.r["netlist"]["text"]
        self.assertEqual(text, lab.netlist())
        for line in ("Vin   in  0   DC 24", "Vg    g   0   PULSE(0 1 0 20n 20n 4.98u 10u)", "S1    in  sw  g   0   ideal",
                     "S2    sw  0   hi  g   ideal", ".model ideal SW(VT=0.5 VH=0 RON=20m ROFF=1Meg)", "L1    lx  out 150u IC=0",
                     "C1    out 0   100u IC=0", "Rload out 0   4.8", ".tran 50n 20m 0 50n UIC", ".end"):
            self.assertIn(line + "\n", text)
        self.assertTrue(text.startswith("*"))            # the first line of a netlist is its title
        self.assertEqual(text.count(".meas tran"), len(lab.MEASUREMENTS))
        for name in lab.MEASUREMENTS:
            self.assertRegex(text, rf"\.meas tran {name}\s")
        self.assertIn("FROM=19.99m TO=20m", text)
        self.assertIn("FROM=19.98m TO=19.99m", text)
        self.assertLessEqual(self.r["netlist"]["lines"], 26)
        self.assertIn("ngspice 42", self.r["netlist"]["status"])
        self.assertEqual(v(self.r["netlist"]["recorded_run"]["output_voltage"]), lab.RECORDED_RUN["vout_mean"])
        # From crossing to crossing the gate is high for the duty cycle times the period.
        up, down = lab.crossings(0.5, 1e-5)
        self.assertAlmostEqual(down - up, 5e-6, delta=1e-15)
        self.assertAlmostEqual(lab.gate_voltage(up, 0.5, 1e-5), 0.5)
        self.assertAlmostEqual(lab.gate_voltage(down, 0.5, 1e-5), 0.5)
        other = lab.netlist(v_in=48.0, duty=0.25, frequency=200e3, on_resistance=0.06, time_step=25e-9, stop_time=10e-3)
        self.assertIn("PULSE(0 1 0 20n 20n 1.23u 5u)", other)
        self.assertIn("RON=60m", other)
        self.assertIn(".tran 25n 10m 0 25n UIC", other)

    def test_spice_numbers(self):
        self.assertEqual([lab.spice_number(x) for x in (24.0, 0.5, 0.02, 150e-6, 4.98e-6, 50e-9, 1e6, 4.8, 0.0, 0.01999, 2200.0)],
                         ["24", "0.5", "20m", "150u", "4.98u", "50n", "1Meg", "4.8", "0", "19.99m", "2.2k"])

    def test_the_ideal_balances_are_those_of_the_other_labs(self):
        ideal = self.r["analytical"]["ideal_switches"]
        cell = switching_cell.analyse(simulate=False)["buck"]
        first = buck_open.calculate()
        self.assertEqual(v(ideal["output_voltage"]), v(cell["output_voltage"]))
        self.assertEqual(v(ideal["inductor_current"]), v(cell["inductor_current"]))
        self.assertAlmostEqual(v(ideal["inductor_ripple"]), v(cell["inductor_ripple"]), places=12)
        self.assertAlmostEqual(v(ideal["capacitor_ripple"]), v(cell["capacitor_ripple"]), places=14)
        self.assertEqual(v(ideal["inductor_current"]), v(first["output_current"]))
        self.assertAlmostEqual(v(ideal["inductor_ripple"]), v(first["inductor_ripple_pp"]), places=12)
        self.assertEqual(v(first["load_resistance"]), v(self.r["inputs"]["load"]))
        self.assertTrue(self.r["other_labs"]["executed"])
        self.assertLess(v(self.r["other_labs"]["largest_relative_difference"]), 1e-12)

    def test_with_negligible_switch_resistance_the_solver_returns_the_ideal_cell(self):
        limit = self.r["ideal_limit"]
        self.assertAlmostEqual(v(limit["output_voltage"]["simulated"]), 12.0, delta=1e-6)       # V
        self.assertAlmostEqual(v(limit["inductor_current"]["simulated"]), 2.5, delta=1e-6)      # A
        self.assertAlmostEqual(v(limit["inductor_ripple"]["simulated"]), 0.4, delta=0.4e-3)     # A, one per mille
        self.assertAlmostEqual(v(limit["capacitor_ripple"]["simulated"]), 5e-3, delta=5e-6)     # V, one per mille
        self.assertTrue(limit["agree_within_one_per_mille"])

    def test_the_switch_resistance_moves_the_output_as_predicted(self):
        model = self.r["analytical"]["with_switch_resistance"]
        last = self.r["steady_state"]["last_period"]
        expected = 12.0 * 4.8 / (4.8 + 0.02)
        self.assertAlmostEqual(v(model["output_voltage"]), expected, delta=1e-6)
        self.assertAlmostEqual(v(last["output_voltage"]), expected, delta=1e-6)
        self.assertAlmostEqual(v(model["output_below_the_ideal_value"]), 0.0498, delta=1e-4)
        self.assertAlmostEqual(v(model["output_below_the_ideal_value"]), v(model["drop_across_the_on_resistance"]), delta=1e-9)
        self.assertAlmostEqual(v(last["inductor_current"]), expected / 4.8, delta=1e-6)
        self.assertAlmostEqual(v(last["inductor_ripple"]), 0.4, delta=0.4e-3)
        self.assertAlmostEqual(v(last["capacitor_ripple"]), 5e-3, delta=5e-6)
        self.assertTrue(self.r["comparison"]["agree_within_one_per_mille"])
        rows = self.r["against_on_resistance"]
        self.assertEqual([round(1e3 * v(row["on_resistance"]), 6) for row in rows], [0.0, 10.0, 20.0, 50.0, 100.0])
        outputs = [v(row["simulated_output"]) for row in rows]
        self.assertEqual(outputs, sorted(outputs, reverse=True))        # more resistance, less output
        for row in rows:
            self.assertAlmostEqual(v(row["simulated_output"]), 12.0 * 4.8 / (4.8 + v(row["on_resistance"])), delta=2e-6)

    def test_power_adds_up_and_the_only_loss_is_conduction(self):
        last = self.r["steady_state"]["last_period"]
        self.assertAlmostEqual(v(last["input_power"]), v(last["load_power"]) + v(last["loss_in_the_switches"]), delta=1e-3)
        current, ripple = v(last["inductor_current"]), v(last["inductor_ripple"])
        self.assertAlmostEqual(v(last["loss_in_the_switches"]), 0.02 * (current ** 2 + ripple ** 2 / 12.0), delta=2e-3)
        self.assertEqual(v(last["switching_loss"]), 0.0)

    def test_start_up_and_steady_state(self):
        start, steady, filt = self.r["startup"], self.r["steady_state"], self.r["analytical"]["filter"]
        self.assertGreater(v(start["peak_output_voltage"]), 1.5 * 12.0)
        self.assertLess(v(start["peak_output_voltage"]), 24.0)
        self.assertGreater(v(start["peak_inductor_current"]), 4.0 * 2.5)
        # The overshoot of a second-order filter with this Q: exp(-pi / sqrt(4 Q^2 - 1)) above the final value.
        quality = v(filt["quality"])
        self.assertAlmostEqual(v(start["peak_output_over_steady_output"]), 1.0 + math.exp(-math.pi / math.sqrt(4.0 * quality ** 2 - 1.0)), delta=0.01)
        self.assertTrue(steady["reached"])
        self.assertLess(abs(v(steady["last_period"]["change_from_the_period_before"])), 1e-8)
        self.assertLess(v(steady["largest_change_in_the_last_window"]), v(steady["tolerance"]))
        # The change decays with the time constant of the filter: the envelope falls as exp(-t / tau).
        rows = steady["envelope"]
        slope = math.log(v(rows[40]["largest_change"]) / v(rows[10]["largest_change"])) / (v(rows[40]["time"]) - v(rows[10]["time"]))
        self.assertAlmostEqual(-1.0 / slope, v(filt["time_constant_of_the_ring"]), delta=0.01 * v(filt["time_constant_of_the_ring"]))
        self.assertAlmostEqual(v(rows[0]["largest_change"]), v(steady["predicted_envelope_of_the_change_at_time_zero"])
                               * math.exp(-v(rows[0]["time"]) / v(filt["time_constant_of_the_ring"])), delta=0.05)
        self.assertEqual(steady["window_periods"], math.ceil(v(filt["periods_per_ring"]) / 2.0))
        self.assertAlmostEqual(v(filt["time_constant_of_the_ring"]), 2 * 150e-6 * 100e-6 / (150e-6 / 4.8 + 0.02 * 100e-6), delta=1e-9)
        # A shorter run reads something else.
        stops = self.r["against_stop_time"]
        self.assertEqual([row["periods"] for row in stops], [100, 200, 400, 800, 1200, 1600, 2000])
        self.assertGreater(abs(v(stops[0]["difference_from_the_analytical_value"])), 0.1)
        differences = [abs(v(row["difference_from_the_analytical_value"])) for row in stops[1:]]
        self.assertEqual(differences, sorted(differences, reverse=True))

    def test_a_coarser_step_moves_the_switching_instants(self):
        rows = {row["steps_per_period"]: row for row in self.r["against_time_step"]}
        self.assertEqual(sorted(rows), [5, 10, 25, 50, 125, 200])
        self.assertEqual([round(1e9 * v(rows[n]["on_time"])) for n in (200, 125, 50, 25, 10, 5)], [5000, 4960, 5000, 4800, 5000, 4000])
        for row in rows.values():
            # The whole error is the duty cycle the grid gives, and it stays within one step of on-time.
            self.assertAlmostEqual(v(row["output_mean"]), v(row["analytical_value_for_the_duty_seen"]), delta=1e-6)
            self.assertLessEqual(abs(v(row["difference_from_the_analytical_value"])), v(row["largest_error_a_step_can_cause"]))
        self.assertAlmostEqual(v(rows[25]["output_mean"]), 0.48 * 24.0 * 4.8 / 4.82, delta=1e-5)

    def test_waveforms_and_edge(self):
        rows = self.r["waveforms"]
        self.assertAlmostEqual(v(rows[-1]["time"]), 2e-5, delta=1e-12)
        nodes = {round(v(row["switch_node"]), 1) for row in rows}
        self.assertTrue(nodes <= {23.9, 24.0, -0.1, -0.0, 0.0}, nodes)
        for row in rows[:-1]:
            self.assertEqual(row["upper_switch_closed"], v(row["switch_node"]) > 12.0)
        edge = self.r["edge"]["rows"]
        closed = [row["upper_switch_closed"] for row in edge]
        self.assertEqual(closed, [True] * 4 + [False] * 5)
        self.assertGreater(v(edge[3]["switch_node"]), 23.9)
        self.assertLess(v(edge[4]["switch_node"]), 0.0)          # the lower switch carries the inductor current


class StepSize(unittest.TestCase):
    def test_the_numbers_do_not_move_with_a_step_five_times_finer(self):
        coarse, fine = lab.default(), lab.analyse(time_step=10e-9, ngspice=False)
        self.assertEqual(fine["inputs"]["steps_per_period"], 5 * coarse["inputs"]["steps_per_period"])
        for name, tolerance in (("output_voltage", 1e-8), ("inductor_current", 1e-8), ("inductor_ripple", 1e-5), ("capacitor_ripple", 1e-5)):
            a, b = v(coarse["steady_state"]["last_period"][name]), v(fine["steady_state"]["last_period"][name])
            self.assertAlmostEqual(a, b, delta=tolerance * abs(a), msg=name)          # relative tolerance
        for name in ("peak_output_voltage", "peak_inductor_current"):
            a, b = v(coarse["startup"][name]), v(fine["startup"][name])
            self.assertAlmostEqual(a, b, delta=1e-4 * abs(a), msg=name)
        self.assertEqual(coarse["steady_state"]["settled_after_periods"], fine["steady_state"]["settled_after_periods"])


class Trends(unittest.TestCase):
    def test_duty_cycle_and_load(self):
        r = lab.analyse(duty=0.25, ngspice=False)
        self.assertAlmostEqual(v(r["steady_state"]["last_period"]["output_voltage"]), 6.0 * 4.8 / 4.82, delta=1e-5)
        self.assertAlmostEqual(v(r["analytical"]["ideal_switches"]["inductor_ripple"]), 0.3)
        light = lab.analyse(load=48.0, stop_time=40e-3, ngspice=False)
        self.assertGreater(v(light["analytical"]["filter"]["quality"]), 5.0 * v(lab.default()["analytical"]["filter"]["quality"]))
        self.assertGreater(v(light["analytical"]["filter"]["time_constant_of_the_ring"]), 0.005)
        self.assertFalse(light["steady_state"]["reached"])     # a light load rings for longer than this run
        self.assertFalse(light["comparison"]["agree_within_one_per_mille"])
        self.assertIsNone(light["steady_state"]["settled_after"])

    def test_a_heavily_damped_filter_does_not_ring(self):
        r = lab.analyse(load=0.5, ngspice=False)
        self.assertEqual(v(r["analytical"]["filter"]["ring_frequency"]), 0.0)
        self.assertTrue(r["steady_state"]["reached"])
        self.assertAlmostEqual(v(r["steady_state"]["last_period"]["output_voltage"]), 12.0 * 0.5 / 0.52, delta=1e-5)

    def test_a_coarse_step_from_the_command_line_is_reported_not_hidden(self):
        r = lab.analyse(time_step=400e-9, ngspice=False)
        self.assertFalse(r["comparison"]["the_time_step_keeps_the_duty_cycle"])
        self.assertFalse(r["comparison"]["agree_within_one_per_mille"])
        self.assertAlmostEqual(v(r["steady_state"]["last_period"]["output_voltage"]), 11.4722, delta=1e-4)


class InvalidInputs(unittest.TestCase):
    def test_rejected(self):
        for arguments, message in (
                ({"v_in": 0.0}, "v-in"), ({"load": -1.0}, "load"), ({"inductance": float("nan")}, "inductance"),
                ({"capacitance": float("inf")}, "capacitance"), ({"frequency": True}, "frequency"),
                ({"duty": 0.0}, "duty"), ({"duty": 1.0}, "duty"), ({"duty": "x"}, "duty"),
                ({"duty": 0.001}, "shorter than the edge"), ({"off_resistance": 1.0}, "thousand times"),
                ({"time_step": 30e-9}, "whole number of time steps"), ({"time_step": 1e-5}, "whole number of time steps"),
                ({"stop_time": 20.005e-3}, "whole number of periods"), ({"stop_time": 1e-4}, "whole number of periods"),
                ({"time_step": 5e-6, "duty": 0.2}, "too coarse")):
            with self.subTest(arguments=arguments):
                with self.assertRaisesRegex(ValueError, message):
                    lab.analyse(**arguments, ngspice=False)


class Ngspice(unittest.TestCase):
    solver = {"vout_mean": 11.9502, "vout_prev": 11.9502, "vout_pp": 5.0e-3, "il_mean": 2.4896, "il_pp": 0.4}

    def test_parser_reads_the_measurements_of_the_netlist(self):
        found = lab.parse_measurements(SYNTHETIC_OUTPUT)
        self.assertEqual(found, {"vout_mean": 11.951, "vout_prev": 11.95099, "vout_pp": 5.01e-3, "il_mean": 2.4898, "il_pp": 0.4002})
        self.assertEqual(lab.parse_measurements(""), {})
        self.assertEqual(lab.parse_measurements("vout_mean = nan\nil_pp = 1e400\nil_mean=-2.5\n  vout_pp   =   .005 at= 1\n"),
                         {"il_mean": -2.5, "vout_pp": 0.005})
        self.assertEqual(lab.parse_measurements("vout_mean = 1.0\nvout_mean = 2.0\n"), {"vout_mean": 2.0})

    def test_skipped_when_switched_off_or_absent(self):
        off = lab.ngspice_check(lab.netlist(), self.solver, enabled=False)
        self.assertEqual((off["executed"], off["skipped"]), (False, "switched off with --no-ngspice"))
        absent = lab.ngspice_check(lab.netlist(), self.solver, program="a-program-that-is-not-installed-anywhere")
        self.assertFalse(absent["executed"])
        self.assertIn("not installed", absent["skipped"])
        with mock.patch.object(lab.shutil, "which", return_value=None):
            result = lab.analyse(stop_time=2e-3)
        self.assertFalse(result["ngspice"]["executed"])
        self.assertIn("not found on PATH", result["ngspice"]["skipped"])

    def run_with(self, script: str) -> dict:
        """The check with a stand-in program that prints what the test gives it (no ngspice is involved)."""
        with tempfile.TemporaryDirectory() as folder:
            program = Path(folder) / "stand-in"
            program.write_text(script, encoding="utf-8")
            program.chmod(0o755)
            with mock.patch.object(lab.shutil, "which", return_value=str(program)):
                return lab.ngspice_check(lab.netlist(), self.solver)

    @unittest.skipIf(os.name == "nt", "the stand-in program is started through its first line")
    def test_differences_are_reported_from_what_the_program_prints(self):
        result = self.run_with(f"#!{sys.executable}\nimport os, sys\nif not os.path.isfile(sys.argv[2]):\n    sys.exit(3)\n"
                               f"sys.stdout.write({SYNTHETIC_OUTPUT!r})\n")
        self.assertTrue(result["executed"])
        self.assertEqual(set(result["comparison"]), {"vout_mean", "vout_pp", "il_mean", "il_pp"})
        self.assertAlmostEqual(v(result["comparison"]["vout_mean"]["relative_difference"]), 11.951 / 11.9502 - 1.0)
        self.assertAlmostEqual(v(result["largest_relative_difference"]), 5.01 / 5.0 - 1.0)
        self.assertTrue(result["agree_within_one_per_cent"])
        self.assertAlmostEqual(v(result["change_from_the_period_before"]), 1e-5, delta=1e-9)

    @unittest.skipIf(os.name == "nt", "the stand-in program is started through its first line")
    def test_a_run_without_measurements_is_not_counted_as_executed(self):
        result = self.run_with(f"#!{sys.executable}\nimport sys\nprint('Error: something went wrong')\nsys.exit(1)\n")
        self.assertFalse(result["executed"])
        self.assertIn("did not print vout_mean", result["skipped"])
        self.assertIn("something went wrong", result["skipped"])

    @unittest.skipUnless(shutil.which("ngspice"), "ngspice is not installed: the real cross-check is skipped")
    def test_the_real_cross_check_agrees_where_ngspice_is_installed(self):
        result = lab.analyse()["ngspice"]
        self.assertTrue(result["executed"], result)
        self.assertEqual(result["exit_code"], 0)
        self.assertLess(v(result["largest_relative_difference"]), 1e-3)          # within 0.1 % of the lab's solver
        self.assertTrue(result["agree_within_one_per_cent"])
        self.assertLess(abs(v(result["change_from_the_period_before"])), 1e-5)   # ngspice has reached steady state too
        for name in ("vout_mean", "vout_pp", "il_mean", "il_pp"):                # and prints what was recorded for the lesson
            self.assertAlmostEqual(v(result["comparison"][name]["ngspice"]), lab.RECORDED_RUN[name], delta=2e-3 * lab.RECORDED_RUN[name])

    def test_a_program_that_cannot_be_started_is_reported(self):
        with mock.patch.object(lab.shutil, "which", return_value="/nonexistent/ngspice"):
            result = lab.ngspice_check(lab.netlist(), self.solver)
        self.assertFalse(result["executed"])
        self.assertIn("could not be run", result["skipped"])


class CommandLine(unittest.TestCase):
    def run_lab(self, *arguments, cwd=None, env=None):
        return subprocess.run([sys.executable, str(LAB_PATH), *arguments], capture_output=True, text=True, cwd=cwd, env=env, timeout=60)

    def test_smoke_from_an_empty_directory_with_an_empty_environment(self):
        with tempfile.TemporaryDirectory() as folder:
            done = self.run_lab(cwd=folder, env={})
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout)
        self.assertEqual(result["model"], lab.MODEL)
        self.assertEqual(result["steady_state"]["last_period"]["output_voltage"], lab.default()["steady_state"]["last_period"]["output_voltage"])
        # ngspice is used where the machine has it; where it has not, the lab says what it skipped.
        self.assertTrue(result["ngspice"]["executed"] or "ngspice" in result["ngspice"]["skipped"])
        self.assertTrue(result["other_labs"]["executed"])

    def test_netlist_alone(self):
        done = self.run_lab("--netlist")
        self.assertEqual((done.returncode, done.stdout), (0, lab.netlist()))

    def test_failure(self):
        for arguments in (("--duty", "1.5"), ("--time-step", "3e-8"), ("--netlist", "--load", "0")):
            done = self.run_lab(*arguments)
            self.assertEqual(done.returncode, 2, arguments)
            self.assertTrue(done.stderr.startswith("error: "), done.stderr)
            self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
