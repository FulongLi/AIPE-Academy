"""Tests of the six labs of the module "Power devices and gate driving" and of their shared model: default values,
invariants, an independent check of the integrator, trends, invalid inputs and the command line."""
import dataclasses
import importlib.util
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
import device_datasheet as datasheet_lab  # noqa: E402
import device_quadrants as quadrants_lab  # noqa: E402
import device_switching as switching_lab  # noqa: E402
import gate_drive_dead_time as dead_time_lab  # noqa: E402
import gate_drive_high_side as high_side_lab  # noqa: E402
import gate_drive_sizing as sizing_lab  # noqa: E402

HAVE_TOOL = importlib.util.find_spec("aipe_electrical") is not None
M = dev.MOSFET


def run_cli(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(LABS / script), *args], capture_output=True, text=True, timeout=120)


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(v) for v in value)
    return not isinstance(value, float) or math.isfinite(value)


def simpson(function, a: float, b: float, steps: int = 4000) -> float:
    h = (b - a) / steps
    return h / 3.0 * sum((1 if k in (0, steps) else 4 if k % 2 else 2) * function(a + k * h) for k in range(steps + 1))


class DeviceModelTests(unittest.TestCase):
    def test_the_module_continues_the_inverter_operating_point(self):
        self.assertAlmostEqual(dev.V_DC, 800.0)
        self.assertAlmostEqual(dev.I_LOAD, 22.68, places=2)
        self.assertAlmostEqual(dev.F_SW, 10050.0)

    def test_capacitance_charge_and_energy_are_integrals_of_each_other(self):
        for c0, v0 in ((M.c_gd0, M.v_gd0), (M.c_ds0, M.v_ds0)):
            for v in (3.0, 50.0, 800.0):
                charge = simpson(lambda x: dev.junction_capacitance(c0, v0, x), 0.0, v)
                energy = simpson(lambda x: dev.junction_capacitance(c0, v0, x) * x, 0.0, v)
                self.assertAlmostEqual(dev.junction_charge(c0, v0, v) / charge, 1.0, places=5)
                self.assertAlmostEqual(dev.junction_energy(c0, v0, v) / energy, 1.0, places=5)
            self.assertAlmostEqual(dev.junction_charge(c0, v0, -2.0), -2.0 * c0)
            self.assertAlmostEqual(dev.junction_energy(c0, v0, -2.0), 2.0 * c0)

    def test_datasheet_capacitances(self):
        self.assertAlmostEqual(M.c_iss(0.0), 2.5e-9)
        self.assertAlmostEqual(M.c_oss(800.0) * 1e12, 106.3, places=1)
        self.assertAlmostEqual(M.c_rss(800.0) * 1e12, 16.4, places=1)
        self.assertAlmostEqual(M.c_oss(100.0), M.c_ds(100.0) + M.c_rss(100.0))
        self.assertLess(M.c_oss(400.0), M.c_oss(100.0))

    def test_temperature_behaviour(self):
        self.assertAlmostEqual(M.r_on(25.0), 0.040)
        self.assertAlmostEqual(M.r_on(150.0), 0.056)
        self.assertAlmostEqual(M.v_th(150.0), 2.05)
        self.assertGreater(M.saturation_current(18.0, 150.0), M.saturation_current(18.0, 25.0))

    def test_channel_is_a_current_source_then_a_resistor(self):
        self.assertEqual(M.channel(2.0, 800.0), 0.0)
        self.assertAlmostEqual(M.channel(M.plateau(20.0), 800.0), 20.0)
        self.assertAlmostEqual(M.channel(18.0, 0.4), 10.0)
        self.assertAlmostEqual(M.plateau(dev.I_LOAD), 2.8 + math.sqrt(2.0 * dev.I_LOAD / 1.6))

    def test_gate_charge_parts(self):
        charge = dev.gate_charge()
        self.assertAlmostEqual(charge["q_gs"] + charge["q_gd"] + charge["q_overdrive"], charge["q_g"])
        self.assertAlmostEqual(charge["q_g"] * 1e9, 77.7, places=1)
        self.assertAlmostEqual(charge["q_gd"] * 1e9, 29.8, places=1)
        # The plateau charge is the gate-drain capacitance integrated over the swing of the drain-gate voltage.
        plateau, on_state = charge["plateau"], dev.I_LOAD * M.r_on()
        numeric = simpson(M.c_gd, on_state - plateau, 0.0) + simpson(M.c_gd, 0.0, 800.0 - plateau, 20000)
        self.assertAlmostEqual(charge["q_gd"] / numeric, 1.0, places=3)
        self.assertLess(dev.gate_charge(v_dc=400.0)["q_gd"], charge["q_gd"])
        self.assertGreater(dev.gate_charge(current=40.0)["plateau"], plateau)

    def test_energy_balance_of_both_events(self):
        for kind in ("on", "off"):
            for current, r_g, t_j in ((dev.I_LOAD, 10.0, 25.0), (5.0, 2.0, 150.0), (40.0, 33.0, 25.0)):
                metrics = dev.simulate(kind, M, 800.0, current, r_g, t_j).metrics
                self.assertLess(abs(metrics["energy_balance_residual"]), 1e-3 * metrics["e_channel"] + 1e-10)

    def test_result_does_not_depend_on_the_time_step(self):
        for kind in ("on", "off"):
            coarse, fine = dev.simulate(kind).metrics, dev.simulate(kind, dt=10e-12).metrics
            for key in ("e_channel", "dv_dt", "v_ds_peak", "i_drain_peak"):
                self.assertAlmostEqual(coarse[key] / fine[key], 1.0, places=3, msg=f"{kind} {key}")

    def test_turn_on_at_zero_current_loses_the_output_charge_times_the_voltage(self):
        for v_dc in (400.0, 800.0):
            loss = dev.simulate("on", M, v_dc, 0.02).metrics["e_channel"]
            self.assertAlmostEqual(loss / (M.q_oss(v_dc) * v_dc), 1.0, delta=0.01)

    def test_integrator_against_the_plateau_solution_for_constant_capacitances(self):
        # With capacitances that do not depend on voltage the drain voltage falls in a straight line during turn-on.
        # Its slope s follows from the gate current at the plateau, where the channel carries the load current plus
        # the current of all capacitances at the switch node:  s R C_gd = V_on - V_th - sqrt(2 (I + C_node s) / K).
        linear = dataclasses.replace(M, c_gd0=30e-12, v_gd0=1e12, c_ds0=150e-12, v_ds0=1e12)
        r_g, current = 20.0 + linear.r_g_int, 20.0
        node = 2.0 * (linear.c_gd0 + linear.c_ds0)
        slope = 1e10
        for _ in range(200):
            slope = (linear.v_gs_on - linear.v_th() - math.sqrt(2.0 * (current + node * slope) / linear.k)) / (r_g * linear.c_gd0)
        metrics = dev.simulate("on", linear, 800.0, current, 20.0, l_loop=1e-9).metrics
        self.assertAlmostEqual(metrics["dv_dt"] / slope, 1.0, delta=0.01)
        # Turn-off: the same with the sign of the capacitive current reversed and the gate pulled to the off level.
        slope = 1e10
        for _ in range(200):
            slope = (linear.v_th() + math.sqrt(2.0 * max(current - node * slope, 0.0) / linear.k) - linear.v_gs_off) / (r_g * linear.c_gd0)
        metrics = dev.simulate("off", linear, 800.0, current, 20.0, l_loop=1e-9).metrics
        self.assertAlmostEqual(metrics["dv_dt"] / slope, 1.0, delta=0.01)

    def test_turn_off_overshoot_grows_with_loop_inductance(self):
        peaks = [dev.simulate("off", l_loop=l).metrics["v_ds_peak"] for l in (5e-9, 20e-9, 60e-9)]
        self.assertEqual(peaks, sorted(peaks))
        self.assertGreater(peaks[0], 800.0)

    def test_invalid_events_are_refused(self):
        with self.assertRaisesRegex(ValueError, "blocking voltage"):
            dev.simulate("on", M, 1200.0)
        with self.assertRaisesRegex(ValueError, "exceeds what the channel carries"):
            dev.simulate("on", M, 800.0, 200.0)
        with self.assertRaisesRegex(ValueError, "'on' or 'off'"):
            dev.simulate("both")
        with self.assertRaisesRegex(ValueError, "positive"):
            dev.simulate("on", M, 800.0, -1.0)

    def test_the_parts_of_a_turn_on(self):
        event = dev.simulate("on")
        times = dev.turn_on_times(event)
        # Delay, current rise, voltage fall: in this order, and at the instants the traces themselves show.
        self.assertLess(0.0, times["gate_at_threshold"])
        self.assertLess(times["gate_at_threshold"], times["current_at_load"])
        self.assertLess(times["current_at_load"], times["voltage_fallen"])
        self.assertAlmostEqual(times["gate_at_threshold"], dead_time_lab.threshold_time(event, M.v_th()))
        at = event.time.index(times["voltage_fallen"])
        self.assertLessEqual(event.v_ds[at], 0.05 * dev.V_DC)
        self.assertGreater(event.v_ds[at - 1], 0.05 * dev.V_DC)
        # While the voltage falls the gate sits near its plateau, so its current is near (V_on - V_plateau)/R_G.
        plateau_current = (M.v_gs_on - M.plateau(dev.I_LOAD)) / (dev.R_G_EXT + M.r_g_int)
        self.assertAlmostEqual(times["gate_current_while_voltage_falls"] / plateau_current, 1.0, delta=0.15)
        with self.assertRaisesRegex(ValueError, "defined for a turn-on"):
            dev.turn_on_times(dev.simulate("off"))
        with self.assertRaisesRegex(ValueError, "not complete"):
            dev.turn_on_times(dev.simulate("on", duration=15e-9))

    def test_igbt_energy_scaling(self):
        e_on, e_off = dev.IGBT.switching_energy(600.0, 40.0)
        self.assertAlmostEqual(e_on, 2.4e-3)
        self.assertAlmostEqual(e_off, 1.6e-3)
        self.assertAlmostEqual(dev.IGBT.switching_energy(300.0, 20.0)[0], 0.6e-3)


class QuadrantsLabTests(unittest.TestCase):
    def test_default_values(self):
        result = quadrants_lab.analyse()
        self.assertTrue(no_nan(result))
        self.assertEqual(result["selected_cell"]["smallest_arrangement"], "transistor with anti-parallel diode")
        self.assertEqual({k: v["quadrants"] for k, v in result["cells"].items()},
                         {"buck-switch": 1, "buck-rectifier": 1, "inverter-leg": 2, "current-source-leg": 2, "ac-switch": 4})
        self.assertEqual(result["cells"]["buck-rectifier"]["smallest_arrangement"], "diode")
        self.assertEqual(result["cells"]["ac-switch"]["arrangements_that_fit"], ["two transistors back to back"])
        cold, hot = result["on_state"]["cold_25C"], result["on_state"]["hot"]
        self.assertAlmostEqual(cold["mosfet_drop"]["value"], 0.907, places=3)
        self.assertAlmostEqual(hot["mosfet_drop"]["value"], 1.270, places=3)
        self.assertAlmostEqual(cold["igbt_drop"]["value"], 1.680, places=3)
        self.assertAlmostEqual(cold["crossover_current"]["value"], 100.0)
        self.assertAlmostEqual(hot["crossover_current"]["value"], 38.46, places=2)
        position = result["inverter_position"]
        self.assertAlmostEqual(position["mosfet_loss_hot"]["value"], 7.20, places=2)
        self.assertAlmostEqual(position["igbt_with_diode_loss"]["value"], 11.26, places=2)

    def test_a_synchronous_rectifier_also_fits_the_freewheeling_position(self):
        fits = quadrants_lab.analyse("buck-rectifier")["selected_cell"]["arrangements_that_fit"]
        self.assertIn("diode", fits)
        self.assertIn("transistor with anti-parallel diode", fits)
        self.assertNotIn("transistor", fits)

    def test_above_the_crossover_the_igbt_drops_less(self):
        hot = quadrants_lab.analyse(current=60.0)["on_state"]["hot"]
        self.assertLess(hot["igbt_drop"]["value"], hot["mosfet_drop"]["value"])

    def test_invalid_input_and_cli(self):
        with self.assertRaisesRegex(ValueError, "cell must be one of"):
            quadrants_lab.analyse("flyback")
        with self.assertRaisesRegex(ValueError, "t_hot must lie"):
            quadrants_lab.analyse(t_hot=300.0)
        done = run_cli("device_quadrants.py", "--cell", "ac-switch")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout)["selected_cell"]["quadrants"], 4)
        failed = run_cli("device_quadrants.py", "--current", "-3")
        self.assertEqual(failed.returncode, 2)
        self.assertIn("error:", failed.stderr)


class DatasheetLabTests(unittest.TestCase):
    def test_default_values(self):
        result = datasheet_lab.analyse()
        self.assertTrue(no_nan(result))
        charge = result["output_charge"]
        self.assertAlmostEqual(charge["q_oss"]["value"] * 1e9, 162.6, places=1)
        self.assertAlmostEqual(charge["e_oss"]["value"] * 1e6, 45.3, places=1)
        self.assertAlmostEqual(charge["charge_equivalent_capacitance"]["value"] * 1e12, 203.2, places=1)
        self.assertAlmostEqual(charge["energy_equivalent_capacitance"]["value"] * 1e12, 141.5, places=1)
        self.assertGreater(charge["charge_equivalent_capacitance"]["value"], charge["energy_equivalent_capacitance"]["value"])
        self.assertGreater(charge["energy_equivalent_capacitance"]["value"], charge["c_oss_at_voltage"]["value"])
        rating = result["current_rating"]
        self.assertAlmostEqual(rating["headline_at_25C_case"]["continuous_current"]["value"], 69.65, places=2)
        self.assertAlmostEqual(rating["at_case_temperature"]["continuous_current"]["value"], 49.25, places=2)
        self.assertAlmostEqual(result["in_use"]["junction_temperature"]["value"], 106.0)
        hot = next(r for r in result["on_resistance"] if r["junction_temperature"]["value"] == 150.0)
        self.assertAlmostEqual(hot["relative_to_25C"]["value"], 1.4)
        self.assertAlmostEqual(hot["maximum"]["value"], 0.0728)

    def test_the_row_of_temperatures_the_figure_steps_through(self):
        result = datasheet_lab.analyse()
        rows = result["on_resistance_against_temperature"]
        self.assertEqual([r["junction_temperature"]["value"] for r in rows], list(datasheet_lab.STEP_TEMPERATURES))
        self.assertEqual((rows[0]["junction_temperature"]["value"], rows[-1]["junction_temperature"]["value"]), (25.0, M.t_j_max))
        for row in rows:
            t = row["junction_temperature"]["value"]
            self.assertEqual(row["typical"]["value"], M.r_on(t))
            self.assertAlmostEqual(row["maximum"]["value"] / row["typical"]["value"], 1.3)
            self.assertAlmostEqual(row["relative_to_25C"]["value"], M.r_on(t) / M.r_on(25.0))
        typical = [r["typical"]["value"] for r in rows]
        self.assertEqual(typical, sorted(typical))                  # a MOSFET's resistance rises with temperature
        self.assertEqual(rows[0]["relative_to_25C"]["value"], 1.0)
        # The step at 150 degC is the row the worked example quotes; another spread moves the maximum only.
        hot = next(r for r in result["on_resistance"] if r["junction_temperature"]["value"] == 150.0)
        self.assertEqual(next(r for r in rows if r["junction_temperature"]["value"] == 150.0), hot)
        wide = datasheet_lab.analyse(spread=1.5)["on_resistance_against_temperature"]
        self.assertEqual([r["typical"] for r in wide], [r["typical"] for r in rows])
        self.assertAlmostEqual(wide[0]["maximum"]["value"], 1.5 * M.r_on(25.0))

    def test_rated_current_heats_the_junction_to_its_limit(self):
        rating = datasheet_lab.analyse(t_case=80.0)["current_rating"]["at_case_temperature"]
        current = rating["continuous_current"]["value"]
        self.assertAlmostEqual(80.0 + current ** 2 * M.r_on(M.t_j_max) * M.r_th_jc, M.t_j_max)

    def test_trends(self):
        low, high = datasheet_lab.analyse(v_ds=400.0), datasheet_lab.analyse(v_ds=800.0)
        self.assertLess(low["output_charge"]["q_oss"]["value"], high["output_charge"]["q_oss"]["value"])
        self.assertLess(low["gate_charge"]["q_gd"]["value"], high["gate_charge"]["q_gd"]["value"])
        # Charge grows more slowly than voltage, energy more slowly than its square.
        self.assertGreater(low["output_charge"]["q_oss"]["value"] / 400.0, high["output_charge"]["q_oss"]["value"] / 800.0)

    def test_invalid_input_and_cli(self):
        for kwargs, pattern in (({"v_ds": 1200.0}, "below the blocking voltage"), ({"t_case": 180.0}, "below the junction limit"),
                                ({"spread": 0.9}, "cannot be below 1"), ({"loss": 400.0}, "exceeds the junction limit")):
            with self.assertRaisesRegex(ValueError, pattern):
                datasheet_lab.analyse(**kwargs)
        done = run_cli("device_datasheet.py", "--v-ds", "400")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout)["inputs"]["drain_source_voltage"]["value"], 400.0)
        self.assertEqual(run_cli("device_datasheet.py", "--loss", "0").returncode, 2)


class SwitchingLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = switching_lab.analyse()

    def test_default_values(self):
        result = self.result
        self.assertTrue(no_nan(result))
        self.assertAlmostEqual(result["gate_charge"]["plateau_voltage"]["value"], 8.12, places=2)
        estimate, model = result["estimate"], result["circuit_model"]
        self.assertAlmostEqual(estimate["turn_on"]["voltage_fall"]["value"] * 1e9, 36.2, places=1)
        self.assertAlmostEqual(estimate["turn_on"]["overlap_energy"]["value"] * 1e6, 418.2, places=1)
        self.assertAlmostEqual(model["turn_on"]["energy_dissipated_in_channel"]["value"] * 1e6, 440.7, delta=0.2)
        self.assertAlmostEqual(model["turn_off"]["energy_dissipated_in_channel"]["value"] * 1e6, 129.3, delta=0.2)
        self.assertAlmostEqual(model["turn_off"]["drain_voltage_peak"]["value"], 855.1, delta=0.2)
        self.assertAlmostEqual(model["turn_on"]["drain_current_peak"]["value"], 38.67, delta=0.05)
        self.assertAlmostEqual(result["inverter_average"]["mosfet_switching_loss"]["value"], 1.92, delta=0.01)
        self.assertAlmostEqual(result["inverter_average"]["igbt_switching_loss"]["value"], 9.67, delta=0.01)

    def test_terminal_and_dissipated_energy_differ_by_the_stored_energy(self):
        # At turn-on a measurement at the terminals misses the energy of the device's own output capacitance,
        # at turn-off it includes the energy that is only stored.
        model, e_oss = self.result["circuit_model"], M.e_oss(800.0)
        on, off = model["turn_on"], model["turn_off"]
        self.assertAlmostEqual(on["energy_dissipated_in_channel"]["value"] - on["energy_seen_at_terminals"]["value"], e_oss, delta=0.02 * e_oss)
        self.assertGreater(off["energy_seen_at_terminals"]["value"], off["energy_dissipated_in_channel"]["value"])
        total_channel = on["energy_dissipated_in_channel"]["value"] + off["energy_dissipated_in_channel"]["value"]
        total_terminal = on["energy_seen_at_terminals"]["value"] + off["energy_seen_at_terminals"]["value"]
        self.assertAlmostEqual(total_terminal / total_channel, 1.0, delta=0.02)

    def test_trends(self):
        slow = switching_lab.analyse(r_g=20.0, average=False)["circuit_model"]
        fast = self.result["circuit_model"]
        self.assertGreater(slow["energy_per_switching_period"]["value"], fast["energy_per_switching_period"]["value"])
        self.assertLess(slow["turn_on"]["dv_dt"]["value"], fast["turn_on"]["dv_dt"]["value"])
        small = switching_lab.analyse(current=5.0, average=False)["circuit_model"]
        self.assertLess(small["turn_off"]["energy_dissipated_in_channel"]["value"], 5e-6)  # the capacitances take the current
        self.assertGreater(small["turn_on"]["energy_dissipated_in_channel"]["value"], M.q_oss(800.0) * 800.0)

    def test_the_row_of_gate_resistances_the_figure_steps_through(self):
        model = self.result["circuit_model"]
        rows = model["turn_on_against_gate_resistance"]
        self.assertEqual([r["external_gate_resistance"]["value"] for r in rows], list(switching_lab.GATE_RESISTANCES))
        self.assertIn(dev.R_G_EXT, switching_lab.GATE_RESISTANCES)
        for row in rows:    # delay, then the current rises, then the voltage falls
            self.assertLess(0.0, row["gate_at_threshold_after"]["value"])
            self.assertLess(row["gate_at_threshold_after"]["value"], row["current_at_load_current_after"]["value"])
            self.assertLess(row["current_at_load_current_after"]["value"], row["voltage_fallen_to_5_percent_after"]["value"])
            event = dev.simulate("on", r_g_ext=row["external_gate_resistance"]["value"])
            self.assertAlmostEqual(row["gate_at_threshold_after"]["value"], dead_time_lab.threshold_time(event, M.v_th()))
            reached = event.time.index(row["current_at_load_current_after"]["value"])
            self.assertGreaterEqual(event.i_drain[reached], dev.I_LOAD)
            self.assertLess(event.i_drain[reached - 1], dev.I_LOAD)
            fallen = event.time.index(row["voltage_fallen_to_5_percent_after"]["value"])
            self.assertLessEqual(event.v_ds[fallen], 40.0)
            self.assertGreater(event.v_ds[fallen - 1], 40.0)
        # More gate resistance: every part takes longer, the current overshoots less, the turn-on costs more.
        for key, rising in (("gate_at_threshold_after", True), ("current_at_load_current_after", True),
                            ("voltage_fallen_to_5_percent_after", True), ("drain_current_peak", False), ("energy_dissipated_in_channel", True)):
            values = [row[key]["value"] for row in rows]
            self.assertEqual(values, sorted(values, reverse=not rising), key)
        # The gate charges through a resistance: the delay grows in proportion to the total gate resistance.
        first, last = rows[0], rows[-1]
        self.assertAlmostEqual(last["gate_at_threshold_after"]["value"] / first["gate_at_threshold_after"]["value"],
                               (last["external_gate_resistance"]["value"] + M.r_g_int) / (first["external_gate_resistance"]["value"] + M.r_g_int), delta=0.02)
        # The step of the first attempt is the event of the worked example.
        default = next(r for r in rows if r["external_gate_resistance"]["value"] == dev.R_G_EXT)
        self.assertEqual(default["energy_dissipated_in_channel"], model["turn_on"]["energy_dissipated_in_channel"])
        self.assertEqual(default["drain_current_peak"], model["turn_on"]["drain_current_peak"])
        # The row follows the inputs of the lab.
        small = switching_lab.analyse(current=5.0, average=False)["circuit_model"]["turn_on_against_gate_resistance"]
        self.assertLess(small[2]["drain_current_peak"]["value"], default["drain_current_peak"]["value"])

    def test_traces_and_cli(self):
        done = run_cli("device_switching.py", "--trace", "--no-average", "--r-g", "5")
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout)
        self.assertNotIn("inverter_average", result)
        traces = result["traces"]["turn_on"]
        self.assertEqual(len(traces["time"]["value"]), len(traces["v_ds"]["value"]))
        self.assertAlmostEqual(traces["v_ds"]["value"][0], 800.0 + dev.R_LOOP * dev.I_LOAD)   # the diode current flows through the loop
        self.assertAlmostEqual(traces["i_drain"]["value"][0], 0.0, places=6)
        failed = run_cli("device_switching.py", "--current", "500")
        self.assertEqual(failed.returncode, 2)
        self.assertIn("error:", failed.stderr)
        with self.assertRaisesRegex(ValueError, "t_j must lie"):
            switching_lab.analyse(t_j=250.0)

    def test_tool_section_reports_itself(self):
        section = self.result["aipe_electrical"]
        self.assertEqual(section["status"], "executed" if HAVE_TOOL else "skipped")
        if not HAVE_TOOL:
            self.assertIn("not installed", section["reason"])

    @unittest.skipUnless(HAVE_TOOL, "aipe_electrical is not installed")
    def test_overlap_formula_agrees_with_aipe_electrical(self):
        self.assertLess(abs(self.result["aipe_electrical"]["relative_difference"]["value"]), 1e-9)


class SizingLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = sizing_lab.analyse()

    def test_default_values(self):
        result = self.result
        self.assertTrue(no_nan(result))
        self.assertAlmostEqual(result["drive_power"]["power"]["value"] * 1e3, 17.18, places=2)
        self.assertAlmostEqual(result["peak_current"]["peak_gate_current"]["value"], 22.0 / 12.0)
        sizing = result["sizing"]
        self.assertAlmostEqual(sizing["turn_on_resistance"]["value"], 17.3, delta=0.1)
        self.assertAlmostEqual(sizing["turn_off_resistance"]["value"], 17.7, delta=0.1)
        self.assertAlmostEqual(sizing["dv_dt_on"]["value"] / 20e9, 1.0, delta=0.002)
        self.assertAlmostEqual(sizing["dv_dt_off"]["value"] / 20e9, 1.0, delta=0.002)
        self.assertAlmostEqual(sizing["energy_ratio_to_reference"]["value"], 1.54, delta=0.01)
        self.assertGreater(result["overshoot"]["margin_to_design_limit"]["value"], 0.0)
        first = sizing["first_value_from_gate_charge"]
        self.assertAlmostEqual(first["total_gate_resistance"]["value"], (18.0 - M.plateau(dev.I_LOAD)) / (dev.gate_charge()["q_gd"] / 40e-9))
        self.assertLess(first["total_gate_resistance"]["value"], sizing["turn_on_resistance"]["value"] + M.r_g_int)
        self.assertGreater(sizing["turn_on_dv_dt_at_a_tenth_of_the_current"]["value"], sizing["dv_dt_on"]["value"])
        self.assertAlmostEqual(sizing["average_switching_loss_of_a_position_reference"]["value"], 1.92, delta=0.01)
        self.assertAlmostEqual(sizing["average_switching_loss_of_a_position"]["value"], 2.85, delta=0.01)
        self.assertLess(result["peak_current"]["gate_current_while_voltage_falls_from_model"]["value"],
                        result["peak_current"]["gate_current_at_plateau_on"]["value"])

    def test_the_row_of_gate_resistances_the_figure_steps_through(self):
        current = self.result["peak_current"]
        rows = current["against_gate_resistance"]
        self.assertEqual([r["external_gate_resistance"]["value"] for r in rows], list(sizing_lab.GATE_CURRENT_STEPS))
        self.assertEqual(list(sizing_lab.GATE_CURRENT_STEPS), sorted(sizing_lab.GATE_CURRENT_STEPS))
        self.assertIn(dev.R_G_EXT, sizing_lab.GATE_CURRENT_STEPS)       # the first attempt
        self.assertIn(dev.R_G_ON_EXT, sizing_lab.GATE_CURRENT_STEPS)    # the sized turn-on resistance
        for row in rows:
            total = row["total_gate_resistance"]["value"]
            self.assertAlmostEqual(total, row["external_gate_resistance"]["value"] + M.r_g_int)
            self.assertAlmostEqual(row["peak_gate_current"]["value"] * total, M.v_gs_on - M.v_gs_off)   # the whole swing across the resistance
            # While the voltage falls the gate sits near its plateau: less than the peak, and near (V_on - V_plateau)/R.
            during = row["gate_current_while_voltage_falls_from_model"]["value"]
            self.assertLess(during, row["peak_gate_current"]["value"])
            self.assertAlmostEqual(during * total / (M.v_gs_on - M.plateau(dev.I_LOAD)), 1.0, delta=0.2)
            self.assertLess(row["voltage_starts_to_fall_after"]["value"], row["voltage_fallen_to_5_percent_after"]["value"])
        for key, rising in (("peak_gate_current", False), ("gate_current_while_voltage_falls_from_model", False),
                            ("voltage_starts_to_fall_after", True), ("voltage_fallen_to_5_percent_after", True)):
            values = [row[key]["value"] for row in rows]
            self.assertEqual(values, sorted(values, reverse=not rising), key)
        # The step of the first attempt carries the two currents of the worked example.
        default = next(r for r in rows if r["external_gate_resistance"]["value"] == dev.R_G_EXT)
        self.assertEqual(default["peak_gate_current"], current["peak_gate_current"])
        self.assertEqual(default["gate_current_while_voltage_falls_from_model"], current["gate_current_while_voltage_falls_from_model"])

    def test_sweep_is_monotonic(self):
        sweep = self.result["sweep"]
        for key, falling in (("dv_dt_on", True), ("dv_dt_off", True), ("di_dt_on", True), ("energy_per_period", False),
                             ("turn_on_peak_current", True)):
            values = [row[key]["value"] for row in sweep]
            self.assertEqual(values, sorted(values, reverse=falling), key)

    def test_drive_power_follows_frequency_and_not_the_resistance(self):
        fast = sizing_lab.analyse(f_sw=50250.0)
        self.assertAlmostEqual(fast["drive_power"]["power"]["value"] / self.result["drive_power"]["power"]["value"], 5.0)
        self.assertAlmostEqual(fast["sizing"]["turn_on_resistance"]["value"], self.result["sizing"]["turn_on_resistance"]["value"])

    def test_slower_edge_needs_more_resistance(self):
        slow = sizing_lab.analyse(dv_dt=10e9)["sizing"]
        self.assertGreater(slow["turn_on_resistance"]["value"], self.result["sizing"]["turn_on_resistance"]["value"])
        self.assertGreater(slow["energy_per_period"]["value"], self.result["sizing"]["energy_per_period"]["value"])

    def test_invalid_input_and_cli(self):
        with self.assertRaisesRegex(ValueError, "faster than the wanted slope|slower than the wanted slope"):
            sizing_lab.analyse(dv_dt=500e9)
        done = run_cli("gate_drive_sizing.py", "--dv-dt", "30e9")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertLess(json.loads(done.stdout)["sizing"]["turn_on_resistance"]["value"], 17.0)
        self.assertEqual(run_cli("gate_drive_sizing.py", "--dv-dt", "0").returncode, 2)


class HighSideLabTests(unittest.TestCase):
    def test_default_values(self):
        result = high_side_lab.analyse()
        self.assertTrue(no_nan(result))
        boot = result["bootstrap"]
        self.assertAlmostEqual(boot["bootstrap_voltage"]["value"], 17.2)
        self.assertAlmostEqual(boot["ordinary_pwm"]["smallest_capacitance"]["value"] * 1e6, 0.335, places=3)
        self.assertAlmostEqual(boot["ordinary_pwm"]["chosen_capacitance"]["value"], 0.68e-6)
        self.assertAlmostEqual(boot["with_clamp"]["smallest_capacitance"]["value"] * 1e6, 6.80, places=2)
        self.assertAlmostEqual(boot["ordinary_pwm"]["largest_duty_cycle_of_upper_switch"]["value"], 0.897, places=3)
        isolated = result["isolated"]
        self.assertAlmostEqual(isolated["supply_power"]["value"], 0.127, places=3)
        self.assertAlmostEqual(isolated["common_mode_current_supply"]["value"], 0.40, places=2)
        node = result["switch_node"]
        self.assertGreater(node["steepest_dv_dt"]["value"], 1.5 * node["average_dv_dt_10_90_from_circuit_model"]["value"])
        self.assertAlmostEqual(node["average_dv_dt_10_90_from_circuit_model"]["value"] / 20e9, 1.0, delta=0.1)
        self.assertEqual(result["choice"]["a_leg_that_can_stay_on_indefinitely"]["solution"], "isolated supply and isolated driver")
        self.assertEqual(result["choice"]["this_design"]["solution"], "isolated supply and isolated driver")
        self.assertEqual(result["choice"]["this_design_if_unipolar_and_without_clamp"]["solution"], "bootstrap")

    def test_the_row_of_on_times_the_figure_steps_through(self):
        result = high_side_lab.analyse()
        boot, pwm = result["bootstrap"], result["bootstrap"]["ordinary_pwm"]
        rows = pwm["against_on_time"]
        shares = [r["upper_switch_on_share"]["value"] for r in rows]
        largest = pwm["largest_duty_cycle_of_upper_switch"]["value"]
        self.assertEqual(shares, sorted([*high_side_lab.UPPER_ON_SHARES, largest]))
        v_boot, c, period = boot["bootstrap_voltage"]["value"], pwm["chosen_capacitance"]["value"], pwm["on_time"]["value"]
        q_gate, quiescent = boot["gate_charge_0V_to_bootstrap_voltage"]["value"], result["inputs"]["driver_quiescent_current"]["value"]
        tau = high_side_lab.R_BOOT * c
        for row in rows:
            share, fall = row["upper_switch_on_share"]["value"], row["fall_per_period"]["value"]
            self.assertAlmostEqual(row["on_time"]["value"] + row["recharge_time"]["value"], period)
            self.assertAlmostEqual(fall * c, q_gate + quiescent * row["on_time"]["value"])          # the charge the lesson's formula counts
            self.assertAlmostEqual(row["step_at_turn_on"]["value"] * c, q_gate)
            self.assertAlmostEqual(row["recharge_time_in_time_constants"]["value"] * tau, row["recharge_time"]["value"])
            trace = high_side_lab.bootstrap_trace(share, period, v_boot, q_gate, quiescent, c)
            self.assertEqual(trace[0], (0.0, v_boot))
            self.assertAlmostEqual(trace[-1][0], high_side_lab.TRACE_PERIODS * period)
            self.assertLessEqual(max(voltage for _, voltage in trace), v_boot)                      # a recharge never overshoots the supply
            self.assertEqual(row["lowest_voltage_in_three_periods"]["value"], min(voltage for _, voltage in trace))
            self.assertEqual(row["voltage_after_three_periods"]["value"], trace[-1][1])
            # Many periods later the trace has settled where the closed form says, and never below it.
            settled = high_side_lab.bootstrap_trace(share, period, v_boot, q_gate, quiescent, c, periods=60)
            self.assertAlmostEqual(min(voltage for _, voltage in settled), row["lowest_voltage_in_steady_state"]["value"], places=9)
            self.assertGreaterEqual(row["lowest_voltage_in_three_periods"]["value"], row["lowest_voltage_in_steady_state"]["value"] - 1e-12)
        # A longer on-time takes more charge and leaves less time: the voltage falls further and comes back less.
        for key in ("lowest_voltage_in_three_periods", "voltage_after_three_periods", "lowest_voltage_in_steady_state"):
            values = [row[key]["value"] for row in rows]
            self.assertEqual(values, sorted(values, reverse=True), key)
        # Up to the largest duty cycle the recharge restores all but 5 % of the fall; beyond it, it does not.
        limit = next(r for r in rows if r["upper_switch_on_share"]["value"] == largest)
        self.assertAlmostEqual(limit["recharge_time"]["value"], pwm["recharge_time_3_tau"]["value"])
        self.assertAlmostEqual(limit["recharge_time_in_time_constants"]["value"], 3.0)
        for row in rows:
            missing = v_boot - row["voltage_after_three_periods"]["value"]
            if row["upper_switch_on_share"]["value"] <= largest:
                self.assertLess(missing, 0.06 * row["fall_per_period"]["value"])
            else:
                self.assertGreater(missing, 0.2 * row["fall_per_period"]["value"])
        # With the chosen capacitance the allowed droop is kept at every step that leaves three time constants.
        self.assertGreater(limit["lowest_voltage_in_steady_state"]["value"], boot["lowest_voltage_with_droop"]["value"])
        self.assertLess(rows[-1]["lowest_voltage_in_steady_state"]["value"], boot["lowest_voltage_with_droop"]["value"])

    def test_standard_values(self):
        self.assertAlmostEqual(high_side_lab.next_e6(0.67e-6), 0.68e-6)
        self.assertAlmostEqual(high_side_lab.next_e6(0.69e-6), 1.0e-6)
        self.assertAlmostEqual(high_side_lab.next_e6(1.0e-6), 1.0e-6)
        self.assertAlmostEqual(high_side_lab.next_e6(7e-9), 10e-9)

    def test_trends(self):
        base = high_side_lab.analyse()["bootstrap"]
        tight = high_side_lab.analyse(droop=0.25)["bootstrap"]
        self.assertAlmostEqual(tight["ordinary_pwm"]["smallest_capacitance"]["value"] / base["ordinary_pwm"]["smallest_capacitance"]["value"], 2.0)
        long = high_side_lab.analyse(clamp_time=0.02)
        self.assertGreater(long["bootstrap"]["with_clamp"]["smallest_capacitance"]["value"], 10e-6)
        self.assertEqual(long["choice"]["this_design_if_unipolar_with_clamp"]["solution"], "isolated supply and isolated driver")
        steep = high_side_lab.analyse(dv_dt=100e9)["isolated"]
        self.assertAlmostEqual(steep["common_mode_current_supply"]["value"], 1.0)

    def test_invalid_input_and_cli(self):
        with self.assertRaisesRegex(ValueError, "under-voltage lockout"):
            high_side_lab.analyse(droop=5.0)
        done = run_cli("gate_drive_high_side.py", "--f-sw", "50000")
        self.assertEqual(done.returncode, 0, done.stderr)
        with self.assertRaisesRegex(ValueError, "longer than the switching period"):
            high_side_lab.analyse(f_sw=100e3, droop=0.3)
        self.assertEqual(run_cli("gate_drive_high_side.py", "--droop", "-1").returncode, 2)


class DeadTimeLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = dead_time_lab.analyse()

    def test_default_values(self):
        result = self.result
        self.assertTrue(no_nan(result))
        self.assertAlmostEqual(result["timing"]["smallest_safe_dead_time"]["value"] * 1e9, 119.8, delta=0.3)
        self.assertAlmostEqual(result["timing"]["chosen_dead_time"]["value"], 150e-9)
        cost, long = result["cost"]["chosen"], result["cost"]["two_microseconds"]
        self.assertAlmostEqual(cost["average_voltage_error_per_period"]["value"], 1.206)
        self.assertAlmostEqual(long["fundamental_error_over_bridge_voltage"]["value"], 0.0612, places=4)
        self.assertAlmostEqual(long["fifth_harmonic_current_peak"]["value"], 1.043, places=3)
        self.assertAlmostEqual(long["average_voltage_error_per_period"]["value"] / cost["average_voltage_error_per_period"]["value"], 2e-6 / 150e-9)
        rows = result["cost"]["against_dead_time"]
        self.assertEqual([r["dead_time"]["value"] for r in rows], list(dead_time_lab.DEAD_TIME_STEPS))
        self.assertEqual(rows[0], cost)                                             # the first step is the dead time the design takes
        self.assertGreaterEqual(dead_time_lab.DEAD_TIME_STEPS[0], result["timing"]["smallest_safe_dead_time"]["value"])
        self.assertEqual(list(dead_time_lab.DEAD_TIME_STEPS), sorted(dead_time_lab.DEAD_TIME_STEPS))
        for row in rows:    # every cost is in proportion to the dead time
            ratio = row["dead_time"]["value"] / 150e-9
            self.assertAlmostEqual(row["share_of_switching_period"]["value"], row["dead_time"]["value"] * dev.F_SW)
            self.assertAlmostEqual(row["average_voltage_error_per_period"]["value"], dev.V_DC * row["share_of_switching_period"]["value"])
            self.assertAlmostEqual(row["fundamental_error_over_bridge_voltage"]["value"] / cost["fundamental_error_over_bridge_voltage"]["value"], ratio)
            self.assertAlmostEqual(row["fundamental_voltage_error_peak"]["value"], 4.0 / math.pi * row["average_voltage_error_per_period"]["value"])
        short = result["short_circuit"]
        self.assertAlmostEqual(short["short_circuit_current_25C"]["value"], 184.8, places=1)
        self.assertAlmostEqual(short["short_circuit_current_hot"]["value"], 203.5, places=1)
        self.assertTrue(short["normal_turn_off"]["exceeds_design_limit"])
        self.assertFalse(short["normal_turn_off"]["exceeds_blocking_voltage"])
        self.assertAlmostEqual(short["soft_turn_off"]["total_gate_resistance"]["value"], 36.6, places=1)
        self.assertLess(short["share_of_withstand_time"]["value"], 0.25)

    def test_the_timing_uses_the_sized_gate_resistances(self):
        # Slower edges than with the first 10 Ohm: the outgoing channel conducts longer, so more dead time is needed.
        first = dead_time_lab.channel_off_time(dev.simulate("off", t_j=dev.T_HOT), dev.I_LOAD)
        sized = dead_time_lab.channel_off_time(dev.design_event("off", t_j=dev.T_HOT), dev.I_LOAD)
        self.assertGreater(sized, 1.4 * first)
        self.assertAlmostEqual(max(c["outgoing_channel_off_after"]["value"] for c in self.result["timing"]["cases"]), sized)

    def test_induced_gate_voltage_cases(self):
        r_off = dev.R_G_OFF_EXT
        cases = {(c["off_resistance_external"]["value"], c["off_voltage"]["value"]): c for c in self.result["induced_gate_voltage"]}
        self.assertFalse(cases[(r_off, -4.0)]["stays_off"])
        self.assertFalse(cases[(r_off, 0.0)]["stays_off"])
        self.assertTrue(cases[(0.0, -4.0)]["stays_off"])
        self.assertFalse(cases[(0.0, 0.0)]["stays_off"])
        self.assertAlmostEqual(cases[(r_off, -4.0)]["peak_gate_voltage"]["value"], 3.27, delta=0.02)
        self.assertGreater(cases[(r_off, 0.0)]["channel_current_at_the_peak"]["value"], dev.I_LOAD)
        # Less resistance and a lower off level both lower the peak.
        self.assertLess(cases[(0.0, 0.0)]["peak_gate_voltage"]["value"], cases[(r_off, 0.0)]["peak_gate_voltage"]["value"])
        self.assertLess(cases[(r_off, -4.0)]["peak_gate_voltage"]["value"], cases[(r_off, 0.0)]["peak_gate_voltage"]["value"])
        # A second integration with a different method (explicit Euler, finer step) gives the same trace.
        event = dev.design_event("on", dev.I_LOAD, dev.T_HOT)
        r_g, v_gs, peak = r_off + M.r_g_int, -4.0, -4.0
        for k in range(1, len(event.time)):
            dt = event.time[k] - event.time[k - 1]
            slope = (event.v_top[k] - event.v_top[k - 1]) / dt
            for j in range(100):
                v_ds = event.v_top[k - 1] + slope * (j + 0.5) * dt / 100
                c_gd = M.c_gd(v_ds - v_gs)
                v_gs += dt / 100 * ((-4.0 - v_gs) / r_g + c_gd * slope) / (M.c_gs + c_gd)
                peak = max(peak, v_gs)
        self.assertAlmostEqual(peak, cases[(r_off, -4.0)]["peak_gate_voltage"]["value"], delta=0.01)

    def test_soft_turn_off_keeps_the_voltage_at_the_limit(self):
        short = self.result["short_circuit"]["soft_turn_off"]
        self.assertAlmostEqual(800.0 + dev.L_LOOP * short["allowed_current_slope"]["value"], 960.0)
        r_total = short["total_gate_resistance"]["value"]
        slope = M.k * (18.0 - M.v_th(dev.T_HOT)) * 22.0 / (r_total * M.c_iss(800.0))
        self.assertAlmostEqual(slope / short["allowed_current_slope"]["value"], 1.0, places=9)

    def test_unsafe_settings_are_refused_and_cli(self):
        with self.assertRaisesRegex(ValueError, "both channels of the leg would conduct together"):
            dead_time_lab.analyse(dead_time=100e-9)
        with self.assertRaisesRegex(ValueError, "every turn-on would be taken for a fault"):
            dead_time_lab.analyse(blanking=30e-9)
        with self.assertRaisesRegex(ValueError, "would not survive a short circuit"):
            dead_time_lab.analyse(blanking=2.9e-6)
        with self.assertRaisesRegex(ValueError, "tenth of the switching period"):
            dead_time_lab.analyse(dead_time=20e-6)
        done = run_cli("gate_drive_dead_time.py", "--dead-time", "2e-6")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertAlmostEqual(json.loads(done.stdout)["cost"]["chosen"]["average_voltage_error_per_period"]["value"], 16.08)
        failed = run_cli("gate_drive_dead_time.py", "--blanking", "3e-6")
        self.assertEqual(failed.returncode, 2)
        self.assertIn("error:", failed.stderr)


if __name__ == "__main__":
    unittest.main()
