"""Tests of the labs on inductor design, magnetic losses and the transformer: default values, independent
recomputation, invariants, trends, limiting cases, invalid inputs and the command line."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import inductor_design as inductor_lab  # noqa: E402
import magnetic_losses as loss_lab  # noqa: E402
import magnetics_core as mag  # noqa: E402
import transformer_design as transformer_lab  # noqa: E402
import picture_lesson_suite as suite  # noqa: E402

v, no_nan = suite.v, suite.no_nan
CORE = mag.CORE


class MagneticsCore(unittest.TestCase):
    def test_the_assumed_core_is_consistent(self):
        self.assertAlmostEqual(CORE.volume, CORE.area * CORE.path, places=15)
        self.assertAlmostEqual(CORE.window_area, CORE.window_height * CORE.window_width, places=15)
        self.assertLess(CORE.b_design, CORE.b_sat)
        self.assertAlmostEqual(CORE.loss_density_sine(CORE.f_reference, CORE.b_reference), CORE.loss_reference, places=6)

    def test_the_generalised_equation_reduces_to_steinmetz_for_a_sine(self):
        # Integrated numerically here, with another step count than the lab uses.
        for frequency, amplitude in ((50e3, 0.05), (100e3, 0.1), (300e3, 0.2)):
            steps = 7000
            w = 2.0 * math.pi * frequency
            mean = sum(abs(w * amplitude * math.cos(2.0 * math.pi * (k + 0.5) / steps)) ** CORE.alpha for k in range(steps)) / steps
            self.assertAlmostEqual(CORE.igse_k() * mean * (2.0 * amplitude) ** (CORE.beta - CORE.alpha) / CORE.loss_density_sine(frequency, amplitude), 1.0, places=5)

    def test_triangle_by_direct_integration(self):
        # (1/T) integral of k_i |dB/dt|^alpha (dB)^(beta - alpha) over the two straight pieces.
        frequency, amplitude, duty = 100e3, 0.08, 0.3
        period, swing = 1.0 / frequency, 2.0 * amplitude
        up, down = swing / (duty * period), swing / ((1.0 - duty) * period)
        direct = CORE.igse_k() * swing ** (CORE.beta - CORE.alpha) * (up ** CORE.alpha * duty + down ** CORE.alpha * (1.0 - duty))
        self.assertAlmostEqual(CORE.loss_density_triangle(frequency, amplitude, duty) / direct, 1.0, places=12)

    def test_dowell_limits(self):
        self.assertEqual(mag.dowell(0.0, 3), 1.0)
        self.assertAlmostEqual(mag.dowell(0.05, 1), 1.0, places=5)
        # A thick single layer: the resistance of one skin depth, so the factor equals the thickness in skin depths.
        self.assertAlmostEqual(mag.dowell(8.0, 1), 8.0, places=4)
        # Thin layers: 1 + (5 m^2 - 1) / 45 * ratio^4.
        ratio, layers = 0.3, 4
        self.assertAlmostEqual(mag.dowell(ratio, layers), 1.0 + (5 * layers * layers - 1) / 45.0 * ratio ** 4, places=4)
        self.assertGreater(mag.dowell(1.5, 3), mag.dowell(1.5, 2))

    def test_skin_depth_falls_with_the_square_root_of_the_frequency(self):
        self.assertAlmostEqual(mag.skin_depth(400e3), mag.skin_depth(100e3) / 2.0, places=15)


class InductorDesign(unittest.TestCase):
    def test_default_values(self):
        d = inductor_lab.analyse()
        self.assertEqual(d["steps"]["turns"]["value"], 27)
        self.assertAlmostEqual(v(d["steps"]["gap"]["value"]), 0.34144e-3, delta=1e-8)
        self.assertAlmostEqual(v(d["checks"]["saturation_current"]), 3.78, places=9)
        self.assertAlmostEqual(v(d["checks"]["copper_loss"]), 0.38854, places=4)
        self.assertTrue(no_nan(d))

    def test_the_design_recomputed_independently(self):
        d = inductor_lab.analyse()
        n, gap = d["steps"]["turns"]["value"], v(d["steps"]["gap"]["value"])
        reluctance = CORE.path / (mag.MU0 * CORE.mu_r * CORE.area) + gap / (mag.MU0 * CORE.area)
        inductance = n * n / reluctance
        self.assertAlmostEqual(inductance, 150e-6, places=12)
        # Flux density from the magnetic circuit: ampere-turns over reluctance over area.
        self.assertAlmostEqual(n * 2.7 / reluctance / CORE.area, v(d["checks"]["peak_flux_density"]), places=12)
        self.assertAlmostEqual(CORE.b_sat * n * CORE.area / inductance, v(d["checks"]["saturation_current"]), places=9)
        diameter = v(d["steps"]["wire"]["diameter"])
        resistance = mag.RHO_COPPER * n * CORE.mean_turn / (math.pi * diameter ** 2 / 4.0)
        self.assertAlmostEqual(resistance, v(d["checks"]["winding_resistance"]), places=12)
        rms = math.sqrt(2.5 ** 2 + 0.4 ** 2 / 12.0)
        self.assertAlmostEqual(rms, v(d["requirement"]["rms_current"]), places=12)
        self.assertAlmostEqual(rms * rms * resistance, v(d["checks"]["copper_loss"]), places=12)
        self.assertAlmostEqual(n * math.pi * diameter ** 2 / 4.0 / CORE.window_area, v(d["checks"]["window_fill"]), places=12)
        # Energy: the share in the gap is the share of the gap in the reluctance.
        self.assertAlmostEqual(v(d["checks"]["share_of_the_energy_in_the_gap"]), gap / (mag.MU0 * CORE.area) / reluctance, places=12)
        self.assertAlmostEqual(v(d["requirement"]["stored_energy_at_the_peak"]), 0.5 * 150e-6 * 2.7 ** 2, places=15)

    def test_saturation_waveform(self):
        d = inductor_lab.analyse()
        sat = d["saturation"]
        rows = sat["current"]
        # Periodic, with the average the load asks for.
        self.assertAlmostEqual(v(rows[0]["current"]), v(rows[-1]["current"]), places=6)
        times = [v(r["period"]) for r in rows]
        currents = [v(r["current"]) for r in rows]
        mean = sum((a + b) / 2.0 * (t1 - t0) for a, b, t0, t1 in zip(currents, currents[1:], times, times[1:])) / (times[-1] - times[0])
        self.assertAlmostEqual(mean, v(sat["load_current"]), delta=0.02)
        self.assertAlmostEqual(max(currents), v(sat["peak_current"]), delta=0.05)
        # Below the saturation current nothing happens: the ripple is the cell's.
        calm = inductor_lab.analyse(overload=2.5)["saturation"]
        self.assertAlmostEqual(v(calm["ripple"]), 0.4, places=6)

    def test_another_gap_keeps_the_turns(self):
        wide = inductor_lab.analyse(gap=0.6e-3)
        self.assertEqual(wide["steps"]["turns"]["value"], 27)
        self.assertLess(v(wide["selected_gap"]["inductance"]), 150e-6)
        self.assertGreater(v(wide["selected_gap"]["saturation_current"]), 3.78)

    def test_trends(self):
        base = inductor_lab.analyse()
        more_l = inductor_lab.analyse(inductance_asked=200e-6)
        self.assertGreater(more_l["steps"]["turns"]["value"], base["steps"]["turns"]["value"])
        cooler = inductor_lab.analyse(current_density=3e6)
        self.assertGreater(v(cooler["steps"]["wire"]["diameter"]), v(base["steps"]["wire"]["diameter"]))
        self.assertLess(v(cooler["checks"]["copper_loss"]), v(base["checks"]["copper_loss"]))

    def test_invalid_inputs(self):
        for kwargs in ({"inductance_asked": 0.0}, {"current": -1.0}, {"ripple": 0.0}, {"frequency": 0.0}, {"current_density": 0.0}, {"gap": 0.0},
                       {"current": 8.0}, {"inductance_asked": 5e-6}, {"current_density": 2e6}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                inductor_lab.analyse(**kwargs)

    def test_command_line(self):
        result = suite.lab_runs_and_refuses(self, "labs/power-electronics/inductor_design.py", ["--current", "-1"])
        self.assertEqual(result["steps"]["turns"]["value"], 27)


class MagneticLosses(unittest.TestCase):
    def test_default_values(self):
        m = loss_lab.analyse()
        self.assertAlmostEqual(v(m["core_loss"]["loss"]), 4.1268e-3, delta=1e-7)
        self.assertAlmostEqual(v(m["winding"]["skin_depth"]), 0.24137e-3, delta=1e-8)
        self.assertAlmostEqual(v(m["budget"]["total"]), 0.39737, delta=5e-5)
        self.assertTrue(no_nan(m))

    def test_the_budget_recomputed_independently(self):
        m = loss_lab.analyse()
        swing = 150e-6 * 0.4 / (2 * 27 * CORE.area)
        self.assertAlmostEqual(v(m["core_loss"]["flux_swing_amplitude"]), swing, places=15)
        density = CORE.igse_k() * 100e3 ** CORE.alpha * (2 * swing) ** CORE.beta * 2 * 0.5 ** (1 - CORE.alpha)
        self.assertAlmostEqual(v(m["core_loss"]["loss"]), density * CORE.volume, places=12)
        r_dc = v(m["winding"]["dc_resistance"])
        self.assertAlmostEqual(v(m["winding"]["ripple_rms"]), 0.4 / math.sqrt(12.0), places=12)
        self.assertAlmostEqual(v(m["winding"]["loss_of_the_ripple"]), 0.4 ** 2 / 12.0 * r_dc * v(m["winding"]["ac_factor"]), places=12)
        self.assertAlmostEqual(v(m["winding"]["loss_of_the_average_current"]), 2.5 ** 2 * r_dc, places=12)

    def test_diameter_rows(self):
        m = loss_lab.analyse()
        for row in m["against_diameter"]:
            d = v(row["diameter"])
            self.assertAlmostEqual(v(row["dc_resistance"]), mag.RHO_COPPER * 27 * CORE.mean_turn / (math.pi * d * d / 4.0), places=12)
            self.assertAlmostEqual(v(row["loss"]), 2.5 ** 2 * v(row["dc_resistance"]) * v(row["ac_factor"]), places=12)
            # The turns are shared evenly between two layers: 14 in the fuller one.
            side = d * math.sqrt(math.pi / 4.0)
            ratio = side * math.sqrt(14 * side / CORE.window_height) / mag.skin_depth(100e3)
            self.assertAlmostEqual(v(row["thickness_in_skin_depths"]), ratio, places=12)
            self.assertAlmostEqual(v(row["ac_factor"]), mag.dowell(ratio, 2), places=12)
        self.assertEqual(v(m["best_diameter"]), min(m["against_diameter"], key=lambda r: v(r["loss"]))["diameter"]["value"])

    def test_frequency_rows(self):
        rows = loss_lab.analyse()["against_frequency"]
        for a, b in zip(rows, rows[1:]):
            self.assertLess(v(b["ripple"]), v(a["ripple"]))
            self.assertLess(v(b["core_loss"]), v(a["core_loss"]))
            self.assertGreater(v(b["ac_factor"]), v(a["ac_factor"]))

    def test_another_wire(self):
        thin = loss_lab.analyse(wire_diameter=0.5e-3)
        self.assertEqual(thin["winding"]["layers"], 1)
        self.assertGreater(v(thin["budget"]["copper_average_current"]), v(loss_lab.analyse()["budget"]["copper_average_current"]))

    def test_invalid_inputs(self):
        for kwargs in ({"frequency": 0.0}, {"wire_diameter": 0.0}, {"wire_diameter": 2.0e-3}, {"ac_current": 0.0}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                loss_lab.analyse(**kwargs)

    def test_command_line(self):
        result = suite.lab_runs_and_refuses(self, "labs/power-electronics/magnetic_losses.py", ["--frequency", "0"])
        self.assertIn("aipe_magnetics_design", result)


class TransformerDesign(unittest.TestCase):
    def test_default_values(self):
        t = transformer_lab.analyse()
        des = t["design"]
        self.assertAlmostEqual(v(des["peak_flux_density"]), 24.0 / (4 * 12 * CORE.area * 100e3), places=12)
        self.assertAlmostEqual(v(des["magnetising_inductance"]), 144 / CORE.reluctance(), places=12)
        self.assertAlmostEqual(v(des["total_loss"]), 0.42647, places=4)
        self.assertTrue(no_nan(t))

    def test_the_design_recomputed_independently(self):
        t = transformer_lab.analyse()
        des = t["design"]
        # Volt-seconds of half a period swing the flux from minus to plus its peak.
        self.assertAlmostEqual(v(des["volt_seconds_per_half_period"]), 24.0 * 5e-6, places=15)
        self.assertAlmostEqual(v(des["volt_seconds_per_half_period"]) / (12 * CORE.area), 2.0 * v(des["peak_flux_density"]), places=12)
        self.assertAlmostEqual(v(des["core_loss"]), CORE.loss_density_triangle(100e3, v(des["peak_flux_density"])) * CORE.volume, places=12)
        # Each winding takes half of the copper; the copper loss is the sum over the windings.
        for name, turns in (("primary", 12), ("secondary", 6)):
            w = des["windings"][name]
            area = math.pi * v(w["wire_diameter"]) ** 2 / 4.0
            self.assertAlmostEqual(turns * area, 0.5 * 0.3 * CORE.window_area, places=12)
            self.assertAlmostEqual(v(w["dc_resistance"]), mag.RHO_COPPER * turns * CORE.mean_turn / area, places=12)
            self.assertAlmostEqual(v(w["loss"]), v(w["current_rms"]) ** 2 * v(w["dc_resistance"]) * v(w["ac_factor"]), places=12)
            # The factor recomputed harmonic by harmonic of the square wave, with the shares 8 / (pi h)^2 summed far out.
            side = v(w["wire_diameter"]) * math.sqrt(math.pi / 4.0)
            ratio = side * math.sqrt(turns * side / CORE.window_height) / mag.skin_depth(100e3)
            series = sum(8.0 / (math.pi * h) ** 2 * mag.dowell(ratio * math.sqrt(h), 1.0) for h in range(1, 2001, 2))
            self.assertAlmostEqual(v(w["ac_factor"]), series, delta=0.03 * series)
            self.assertTrue(w["fits_in_one_layer"])
        self.assertAlmostEqual(v(des["copper_loss"]), sum(v(des["windings"][k]["loss"]) for k in ("primary", "secondary")), places=12)
        # Primary current: a square wave of the load current plus a triangle of the magnetising current, in phase.
        load, peak = 1.25, v(t["currents"]["magnetising_peak"])
        self.assertAlmostEqual(v(t["currents"]["primary_rms"]), math.sqrt(load ** 2 + peak ** 2 / 3.0), places=9)
        self.assertAlmostEqual(v(des["temperature_rise"]), v(des["total_loss"]) * CORE.r_thermal, places=12)

    def test_waveforms(self):
        rows = transformer_lab.analyse()["waveforms"]
        flux = [v(r["flux_density"]) for r in rows]
        peak = v(transformer_lab.analyse()["design"]["peak_flux_density"])
        self.assertAlmostEqual(max(flux), peak, places=12)
        self.assertAlmostEqual(min(flux), -peak, places=12)
        self.assertAlmostEqual(max(v(r["magnetising_current"]) for r in rows), v(transformer_lab.analyse()["currents"]["magnetising_peak"]), places=12)

    def test_trends(self):
        base = transformer_lab.analyse()
        wide = transformer_lab.analyse(spacing=0.6e-3)
        self.assertGreater(v(wide["design"]["leakage_inductance"]), v(base["design"]["leakage_inductance"]))
        self.assertEqual(v(wide["design"]["core_loss"]), v(base["design"]["core_loss"]))
        fuller = transformer_lab.analyse(fill=0.4)
        self.assertLess(v(fuller["design"]["windings"]["primary"]["dc_resistance"]), v(base["design"]["windings"]["primary"]["dc_resistance"]))

    def test_invalid_inputs(self):
        for kwargs in ({"primary_turns": 9}, {"primary_turns": 0}, {"spacing": 0.0}, {"fill": 0.0}, {"fill": 0.7}, {"spacing": 3e-3}, {"primary_turns": 2}, {"primary_turns": 30}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                transformer_lab.analyse(**kwargs)

    def test_command_line(self):
        result = suite.lab_runs_and_refuses(self, "labs/power-electronics/transformer_design.py", ["--primary-turns", "9"])
        self.assertEqual(result["design"]["secondary_turns"], 6)


if __name__ == "__main__":
    unittest.main()
