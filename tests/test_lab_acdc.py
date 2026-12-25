"""Tests of the labs on diode rectifiers, the boost rectifier, the single-phase inverter, output filters and the
three-level inverter: default values, independent recomputation, invariants, trends, invalid inputs, command line."""
import cmath
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import inverter_core as core  # noqa: E402
import inverter_output_filter as filter_lab  # noqa: E402
import multilevel_inverter as multilevel_lab  # noqa: E402
import pfc_boost as pfc_lab  # noqa: E402
import rectifier_diode as rectifier_lab  # noqa: E402
import single_phase_inverter as single_lab  # noqa: E402
import lesson_checks as suite  # noqa: E402

v, no_nan = suite.v, suite.no_nan


class DiodeRectifiers(unittest.TestCase):
    def test_default_values(self):
        r = rectifier_lab.analyse()
        self.assertAlmostEqual(v(r["single_phase"]["peak_voltage"]), 230.0 * math.sqrt(2), places=9)
        self.assertAlmostEqual(v(r["single_phase"]["power_factor"]), 0.44358, places=4)
        self.assertAlmostEqual(v(r["three_phase"]["power_factor"]), 3 / math.pi, places=9)
        self.assertTrue(no_nan(r))

    def test_single_phase_by_time_stepping(self):
        # Step the capacitor voltage through several periods with small steps: C dv/dt = -P/v while the diodes block,
        # v = |source| while they conduct. Compare ripple, RMS current and energy with the lab.
        peak, w, c, p = 230.0 * math.sqrt(2), 2 * math.pi * 50.0, 1000e-6, 1000.0
        steps = 200000
        dt = 0.02 / steps
        voltage, low, square, energy = peak, peak, 0.0, 0.0
        for cycle in range(3):
            low, square, energy = peak, 0.0, 0.0
            for k in range(steps):
                t = (k + 0.5) * dt
                source = abs(peak * math.sin(w * t))
                free = voltage - p / (c * voltage) * dt
                if source >= free:      # the diodes conduct: the capacitor follows the source
                    current = c * (source - voltage) / dt + p / source
                    voltage = source
                else:
                    current, voltage = 0.0, free
                low = min(low, voltage)
                square += current * current * dt
                energy += source * current * dt
        s1 = rectifier_lab.analyse()["single_phase"]
        self.assertAlmostEqual(peak - low, v(s1["ripple"]), delta=0.05)
        self.assertAlmostEqual(math.sqrt(square / 0.02), v(s1["rms_current"]), delta=0.03)
        self.assertAlmostEqual(energy / 0.02, 1000.0, delta=2.0)

    def test_harmonics_add_up_to_the_rms_value(self):
        # The orders up to 15 hold most of the mean square; the rest is positive.
        r = rectifier_lab.analyse()
        partial = math.sqrt(sum(v(h["rms"]) ** 2 for h in r["harmonics"]))
        self.assertLess(partial, v(r["single_phase"]["rms_current"]))
        self.assertGreater(partial, 0.85 * v(r["single_phase"]["rms_current"]))

    def test_three_phase_from_the_waveform(self):
        r = rectifier_lab.analyse()
        rows = r["waveforms"]["three_phase"]
        dc = [v(x["dc_voltage"]) for x in rows[:-1]]
        self.assertAlmostEqual(sum(dc) / len(dc), v(r["three_phase"]["average_voltage"]), delta=0.2)
        current = [v(x["line_current_a"]) for x in rows[:-1]]
        self.assertAlmostEqual(math.sqrt(sum(i * i for i in current) / len(current)), v(r["three_phase"]["line_current_rms"]), delta=0.1)
        self.assertAlmostEqual(v(r["three_phase"]["average_voltage"]) * v(r["three_phase"]["dc_current"]), 10000.0, places=6)

    def test_invalid_inputs(self):
        for kwargs in ({"voltage": 0.0}, {"frequency": -50.0}, {"power": 0.0}, {"capacitance": 0.0}, {"capacitance": 5e-6}, {"line_voltage": 0.0}, {"power_three": -1.0}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                rectifier_lab.analyse(**kwargs)

    def test_command_line(self):
        result = suite.lab_runs_and_refuses(self, "labs/power-electronics/rectifier_diode.py", ["--capacitance", "0"])
        self.assertEqual(len(result["against_capacitance"]), len(rectifier_lab.CAPACITORS))


class BoostRectifier(unittest.TestCase):
    def test_default_values(self):
        p = pfc_lab.analyse()
        self.assertAlmostEqual(v(p["line"]["peak_current"]), math.sqrt(2) * 1000.0 / 230.0, places=9)
        self.assertAlmostEqual(v(p["conduction"]["continuous_everywhere_above"]), 230.0 ** 2 / (2 * 500e-6 * 100e3), places=9)
        self.assertTrue(no_nan(p))

    def test_stresses_by_numerical_integration(self):
        # Over a half line period: the switch carries the sine for the share d, the diode for 1 - d.
        p = pfc_lab.analyse(simulate_circuit=False)
        peak, i_peak, steps = v(p["line"]["peak_voltage"]), v(p["line"]["peak_current"]), 20000
        switch = diode = diode_avg = ripple = 0.0
        for k in range(steps):
            theta = math.pi * (k + 0.5) / steps
            d = 1.0 - peak * math.sin(theta) / 400.0
            i = i_peak * math.sin(theta)
            switch += i * i * d / steps
            diode += i * i * (1 - d) / steps
            diode_avg += i * (1 - d) / steps
            ripple += (peak * math.sin(theta) * d / (500e-6 * 100e3)) ** 2 / 12.0 / steps
        self.assertAlmostEqual(math.sqrt(switch), v(p["stress"]["switch_rms_current"]), places=6)
        self.assertAlmostEqual(math.sqrt(diode), v(p["stress"]["diode_rms_current"]), places=6)
        self.assertAlmostEqual(diode_avg, v(p["output"]["diode_average_current"]), places=6)
        self.assertAlmostEqual(math.sqrt(ripple), v(p["inductor"]["ripple_rms_over_the_line_period"]), places=6)

    def test_discontinuous_band_of_the_waveform(self):
        # In the discontinuous stretch the triangle starts at zero and its average is the reference.
        p = pfc_lab.analyse(power=200.0, simulate_circuit=False)
        found = 0
        for row in p["waveforms"][1:-1]:
            if v(row["valley"]) == 0.0:
                found += 1
                line, crest, average = v(row["line_voltage"]), v(row["crest"]), v(row["current"])
                on = crest * 500e-6 * 100e3 / line
                fall = on * line / (400.0 - line)
                self.assertLessEqual(on + fall, 1.0 + 1e-9)
                self.assertAlmostEqual(0.5 * crest * (on + fall), average, places=9)
        self.assertAlmostEqual(found / 179.0, v(p["conduction"]["discontinuous_share"]), delta=0.02)

    def test_trends(self):
        base = pfc_lab.analyse(simulate_circuit=False)
        big = pfc_lab.analyse(capacitance=940e-6, simulate_circuit=False)
        self.assertAlmostEqual(v(big["output"]["ripple"]), 0.5 * v(base["output"]["ripple"]), places=9)
        more_l = pfc_lab.analyse(inductance=1e-3, simulate_circuit=False)
        self.assertLess(v(more_l["conduction"]["continuous_everywhere_above"]), v(base["conduction"]["continuous_everywhere_above"]))

    def test_invalid_inputs(self):
        for kwargs in ({"voltage": 0.0}, {"v_out": 300.0}, {"power": -5.0}, {"inductance": 0.0}, {"capacitance": 0.0}, {"switching_frequency": 5e3},
                       {"filter_capacitance": 0.0}, {"frequency": 0.0}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                pfc_lab.analyse(simulate_circuit=False, **kwargs)

    def test_command_line(self):
        result = suite.lab_runs_and_refuses(self, "labs/power-electronics/pfc_boost.py", ["--v-out", "300"])
        self.assertIn("simulation", result)


class SinglePhaseInverter(unittest.TestCase):
    def test_default_values(self):
        s = single_lab.analyse()
        self.assertAlmostEqual(v(s["modulation"]["modulation_index"]), math.sqrt(2) * 400.0 / math.sqrt(3) / 400.0, places=12)
        self.assertEqual(s["unipolar"]["largest_harmonic_order"], 401)
        self.assertTrue(no_nan(s))

    def test_spectrum_by_direct_sampling(self):
        # Sample both output voltages finely from reference and carrier, and take a few harmonics by a plain sum.
        m, pulses, n_samples = single_lab.analyse()["modulation"]["modulation_index"]["value"], 201, 201 * 600
        wanted = {"bipolar": (1, 201, 199), "unipolar": (1, 401, 201)}
        sums = {kind: {n: 0j for n in orders} for kind, orders in wanted.items()}
        for k in range(n_samples):
            x = (k + 0.5) / n_samples
            reference, carrier = m * math.cos(2 * math.pi * x), core.carrier(x * pulses)
            a, b = (1 if reference > carrier else 0), (1 if -reference > carrier else 0)
            levels = {"bipolar": 400.0 * (2 * a - 1), "unipolar": 400.0 * (a - b)}
            for kind, orders in wanted.items():
                for n in orders:
                    sums[kind][n] += levels[kind] * cmath.exp(-2j * math.pi * n * x)
        for kind, orders in wanted.items():
            for n in orders:
                sampled = abs(sums[kind][n]) * 2.0 / n_samples
                exact = abs(single_lab.harmonic(kind, m, pulses, 400.0, n))
                self.assertAlmostEqual(sampled, exact, delta=1.0, msg=f"{kind} {n}")
        self.assertLess(abs(single_lab.harmonic("unipolar", m, pulses, 400.0, 201)), 1e-6)

    def test_rms_values(self):
        s = single_lab.analyse()
        self.assertEqual(v(s["bipolar"]["rms"]), 400.0)
        # Unipolar: the output is on for the share |m cos| of the time, on average 2 m / pi.
        m = v(s["modulation"]["modulation_index"])
        self.assertAlmostEqual(v(s["unipolar"]["rms"]), 400.0 * math.sqrt(2 * m / math.pi), delta=0.5)
        for kind in ("bipolar", "unipolar"):
            self.assertLess(v(s[kind]["rms_from_harmonics_up_to_the_limit"]), v(s[kind]["rms"]))
            self.assertGreater(v(s[kind]["rms_from_harmonics_up_to_the_limit"]), 0.9 * v(s[kind]["rms"]))

    def test_ripple_by_the_volt_seconds_of_one_pulse(self):
        # Near the zero crossing of the reference a bipolar output is a square wave: V T / (4 L) peak to peak... per half carrier period.
        s = single_lab.analyse()
        self.assertAlmostEqual(v(s["bipolar"]["ripple_current_peak_to_peak"]), 400.0 / (2 * 2.5e-3 * 10050.0), delta=0.02)
        self.assertAlmostEqual(v(s["unipolar"]["ripple_current_peak_to_peak"]), 400.0 / (8 * 2.5e-3 * 10050.0), delta=0.02)

    def test_invalid_inputs(self):
        for kwargs in ({"v_dc": 0.0}, {"v_out": 300.0}, {"f_out": 0.0}, {"pulses": 200}, {"pulses": 7}, {"inductance": 0.0}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                single_lab.analyse(**kwargs)

    def test_command_line(self):
        result = suite.lab_runs_and_refuses(self, "labs/power-electronics/single_phase_inverter.py", ["--pulses", "200"])
        self.assertEqual(result["bipolar"]["first_group_order"], 201)


class OutputFilters(unittest.TestCase):
    def test_default_values(self):
        d = filter_lab.analyse()
        self.assertAlmostEqual(v(d["lcl"]["resonance_frequency"]), 2599.0, delta=0.5)
        self.assertAlmostEqual(v(d["inductor"]["distortion"]), 0.046035, places=5)
        self.assertTrue(no_nan(d))

    def test_the_ripple_of_the_plain_inductor_is_that_of_the_sine_triangle_lab(self):
        # The same bridge and inductor as the lab of the sine-triangle lesson, which finds its ripple in the time domain.
        import inverter_spwm
        there = v(inverter_spwm.analyse()["current_ripple"]["ripple_rms"])
        self.assertAlmostEqual(v(filter_lab.analyse()["inductor"]["ripple_rms"]), there, delta=0.002 * there)

    def test_a_pulse_number_that_is_no_multiple_of_three_is_refused(self):
        import dataclasses
        op = dataclasses.replace(core.OperatingPoint(), pulses=203)
        with self.assertRaisesRegex(ValueError, "multiple of three"):
            filter_lab.phase_harmonics(op, 50)
        with self.assertRaisesRegex(ValueError, "multiple of three"):
            multilevel_lab.describe(3, op, 50)

    def test_lcl_by_nodal_analysis(self):
        # Solve the two-node circuit directly: converter voltage 1 V, grid shorted.
        l1, c, l2, r = 1.5e-3, 10e-6, 0.5e-3, 2.0
        for f in (50.0, 1000.0, 2599.0, 10050.0, 30000.0):
            w = 2 * math.pi * f
            y1, y2, yc = 1 / (1j * w * l1), 1 / (1j * w * l2), 1 / (r + 1 / (1j * w * c))
            node = y1 / (y1 + y2 + yc)                 # voltage of the capacitor node
            i_1, i_g, i_c = filter_lab.lcl_admittance(w, l1, c, l2, r)
            self.assertAlmostEqual(abs(i_g - node * y2), 0.0, places=12)
            self.assertAlmostEqual(abs(i_c - node * yc), 0.0, places=12)
            self.assertAlmostEqual(abs(i_1 - (1 - node) * y1), 0.0, places=12)

    def test_inductor_ripple_agrees_with_the_switched_model_of_the_inverter_lessons(self):
        op = core.OperatingPoint()
        metrics = core.phase_current_metrics(core.solve(op, "spwm"))
        ripple = math.sqrt(max(metrics["rms"] ** 2 - metrics["fundamental_rms"] ** 2, 0.0))
        self.assertAlmostEqual(v(filter_lab.analyse()["inductor"]["ripple_rms"]), ripple, delta=0.03 * ripple)

    def test_capacitor_and_loss(self):
        d = filter_lab.analyse()
        lcl = d["lcl"]
        self.assertAlmostEqual(v(lcl["capacitor_reactive_power"]), 2 * math.pi * 50.0 * 10e-6 * 400.0 ** 2, places=6)
        self.assertAlmostEqual(v(lcl["capacitor_reactive_share"]), v(lcl["capacitor_reactive_power"]) / 10000.0, places=9)
        self.assertGreater(v(lcl["damping_loss"]), 3 * 2.0 * v(lcl["capacitor_current_fundamental"]) ** 2)

    def test_invalid_inputs(self):
        for kwargs in ({"l_converter": 0.0}, {"capacitance": -1e-6}, {"l_grid": 0.0}, {"damping": -1.0}, {"capacitance": 0.2e-6}, {"capacitance": 500e-6}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                filter_lab.analyse(**kwargs)

    def test_command_line(self):
        result = suite.lab_runs_and_refuses(self, "labs/power-electronics/inverter_output_filter.py", ["--damping", "-1"])
        self.assertEqual(len(result["against_damping"]), len(filter_lab.DAMPING))


class MultilevelInverter(unittest.TestCase):
    def test_default_values(self):
        m = multilevel_lab.analyse()
        self.assertAlmostEqual(v(m["comparison"]["ripple_current"]), 0.44670, places=4)
        self.assertEqual(m["three_level"]["line_voltage_levels"], 5)
        self.assertTrue(no_nan(m))

    def test_three_level_spectrum_by_direct_sampling(self):
        op = core.OperatingPoint()
        m, pulses, n_samples = op.modulation_index, op.pulses, op.pulses * 600
        orders = (1, 199, 401, 403)
        sums = {n: 0j for n in orders}
        square = 0.0
        for k in range(n_samples):
            x = (k + 0.5) / n_samples
            level = multilevel_lab.level_three(m * math.cos(2 * math.pi * x), x * pulses)
            square += level * level
            for n in orders:
                sums[n] += level * cmath.exp(-2j * math.pi * n * x)
        for n in orders:
            self.assertAlmostEqual(abs(sums[n]) * 2.0 / n_samples * 400.0, abs(multilevel_lab.harmonic(3, m, pulses, op.v_dc, n)), delta=0.6, msg=str(n))
        self.assertAlmostEqual(400.0 * math.sqrt(square / n_samples), v(multilevel_lab.analyse()["three_level"]["pole_rms"]), delta=0.3)

    def test_two_level_agrees_with_the_inverter_library(self):
        op = core.OperatingPoint()
        windows = core.gate_windows(op.modulation_index, 0.0, op.pulses, 0, "spwm")
        for n in (1, 199, 203, 401):
            self.assertAlmostEqual(abs(multilevel_lab.harmonic(2, op.modulation_index, op.pulses, op.v_dc, n)), abs(core.pole_harmonic(windows, op.v_dc, n)), places=6)

    def test_midpoint_charge(self):
        m = multilevel_lab.analyse()
        doubled = multilevel_lab.analyse(link_capacitance=2000e-6)
        self.assertAlmostEqual(v(doubled["midpoint"]["half_voltage_ripple"]), 0.5 * v(m["midpoint"]["half_voltage_ripple"]), places=9)
        self.assertEqual(v(doubled["midpoint"]["current_rms"]), v(m["midpoint"]["current_rms"]))
        ripples = [v(r["half_voltage_ripple"]) for r in m["midpoint"]["against_power_factor"]]
        self.assertTrue(all("power_factor_of_the_load" in r for r in m["midpoint"]["against_power_factor"]))
        self.assertEqual(ripples, sorted(ripples))

    def test_device_counts(self):
        three, five = multilevel_lab.topologies(3), multilevel_lab.topologies(5)
        self.assertEqual((three["neutral_point_clamped"]["switches"], three["neutral_point_clamped"]["clamping_diodes"]), (4, 2))
        self.assertEqual(three["flying_capacitor"]["flying_capacitors"], 1)
        self.assertEqual(three["cascaded_h_bridge"]["isolated_dc_sources"], 1)
        self.assertEqual((five["neutral_point_clamped"]["switches"], five["neutral_point_clamped"]["clamping_diodes"]), (8, 12))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            multilevel_lab.analyse(link_capacitance=0.0)
        with self.assertRaises(ValueError):
            multilevel_lab.analyse(op=core.OperatingPoint(v_dc=500.0))

    def test_command_line(self):
        result = suite.lab_runs_and_refuses(self, "labs/power-electronics/multilevel_inverter.py", ["--link-capacitance", "0"])
        self.assertEqual(result["two_level"]["line_voltage_levels"], 3)


if __name__ == "__main__":
    unittest.main()
