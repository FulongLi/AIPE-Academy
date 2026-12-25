"""Tests of the lab on digital control: the delay and the phase it takes, the trapezoidal substitution, the sampled
loop evaluated exactly, the ripple a sample reads, the three loops in time, invalid inputs and the command line."""
import cmath
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/power-electronics/control_digital.py"
sys.path.insert(0, str(ROOT / "labs/power-electronics"))

import control_core as cc  # noqa: E402
import control_digital as lab  # noqa: E402
import switching_cell  # noqa: E402

RESULT = lab.analyse()
T = lab.PLANT.period


def v(quantity: dict) -> float:
    return quantity["value"]


class Defaults(unittest.TestCase):
    def test_the_contract_of_a_lab(self):
        for key in ("model", "validation_status", "assumptions", "limitations", "inputs"):
            self.assertIn(key, RESULT)
        self.assertEqual(RESULT["validation_status"], "model")
        self.assertTrue(any("not a measurement" in line for line in RESULT["limitations"]))
        self.assertTrue(any("assumed" in line for line in RESULT["assumptions"]))
        json.dumps(RESULT, allow_nan=False)
        self.assertEqual(lab.analyse(), RESULT)  # deterministic

    def test_the_converter_is_the_one_of_the_course(self):
        cell = switching_cell.analyse(simulate=False)
        self.assertAlmostEqual(v(cell["buck"]["output_voltage"]), v(RESULT["plant"]["v_out"]), places=12)
        self.assertAlmostEqual(v(cell["buck"]["inductor_current"]), v(RESULT["load_step"]["current_before"]), places=12)
        self.assertEqual(v(cell["inputs"]["frequency"]), v(RESULT["plant"]["switching_frequency"]))
        shared = cc.Plant()
        self.assertEqual((v(RESULT["plant"]["resonance"]), v(RESULT["plant"]["quality"]), v(RESULT["plant"]["esr_zero"])),
                         (shared.resonance, shared.quality, shared.esr_zero))
        self.assertEqual((v(RESULT["plant"]["ramp"]), v(RESULT["plant"]["sense_gain"])), (cc.V_RAMP, cc.SENSE_GAIN))

    def test_the_delay_is_one_and_a_half_periods(self):
        timing = RESULT["timing"]
        self.assertAlmostEqual(v(timing["computation"]), T, places=15)
        self.assertAlmostEqual(v(timing["modulator"]), 0.5 * T, places=15)
        self.assertAlmostEqual(timing["total_in_periods"], 1.5, places=12)
        # A later sample shortens the way to the update; a longer computation adds whole periods.
        self.assertAlmostEqual(lab.delays(0.25)["total"], 1.25 * T, places=15)
        self.assertAlmostEqual(lab.delays(0.0, 2)["total"], 2.5 * T, places=15)
        self.assertAlmostEqual(lab.delays(0.0, 0)["total"], 0.5 * T, places=15)

    def test_with_no_delay_the_numbers_are_those_of_control_core(self):
        shared = cc.Plant()
        found = cc.margins(lambda s: cc.loop_gain(shared, cc.design_type3(shared, 10e3), s))
        self.assertAlmostEqual(v(RESULT["analogue"]["phase_margin"]), found["phase_margin"], places=9)
        self.assertAlmostEqual(v(RESULT["analogue"]["crossover"]), found["crossover"], places=6)
        row = RESULT["against_delay"][0]
        self.assertEqual(row["delay_periods"], 0.0)
        self.assertEqual(v(row["phase_lost"]), 0.0)
        self.assertAlmostEqual(v(row["phase_margin"]), found["phase_margin"], places=9)
        self.assertEqual(f"{found['phase_margin']:.1f}", "66.2")
        for f in (100.0, 3e3, 2e4):
            s = 2j * math.pi * f
            self.assertAlmostEqual(lab.simple_loop(lab.shape_of(lab.analogue_design()), 0.0)(s), cc.loop_gain(shared, cc.design_type3(shared, 10e3), s), places=9)

    def test_the_delay_takes_54_degrees_at_the_crossover(self):
        self.assertAlmostEqual(v(RESULT["delay"]["phase_lost_at_crossover"]), 54.0, delta=1e-3)
        self.assertAlmostEqual(v(RESULT["delay"]["phase_margin_left"]), v(RESULT["analogue"]["phase_margin"]) - 54.0, delta=1e-3)
        self.assertAlmostEqual(v(RESULT["delay"]["phase_lost_at_digital_crossover"]), 27.0, places=9)
        self.assertEqual(lab.phase_lost(10e3, 0.0), 0.0)
        self.assertAlmostEqual(lab.phase_lost(20e3, 15e-6), 2.0 * lab.phase_lost(10e3, 15e-6), places=9)   # in proportion to frequency
        self.assertAlmostEqual(lab.phase_lost(10e3, 30e-6), 2.0 * lab.phase_lost(10e3, 15e-6), places=9)   # and to the delay
        # A pure delay leaves the magnitude alone.
        s = 2j * math.pi * 7e3
        shape = lab.shape_of(lab.analogue_design())
        self.assertAlmostEqual(abs(lab.simple_loop(shape, 15e-6)(s)), abs(lab.simple_loop(shape, 0.0)(s)), places=12)

    def test_the_rows_of_the_delay_figure(self):
        rows = RESULT["against_delay"]
        self.assertEqual([row["delay_periods"] for row in rows], list(lab.DELAYS))
        margins = [v(row["phase_margin"]) for row in rows]
        self.assertEqual(margins, sorted(margins, reverse=True))
        for row in rows:
            self.assertAlmostEqual(v(row["phase_margin"]), margins[0] - v(row["phase_lost"]), delta=0.01)
            self.assertEqual(row["verdict"], "stable" if v(row["phase_margin"]) > 0.0 else "unstable")
            if row["exact_sampled_loop"]:   # the delays a sample at the start of the period gives
                self.assertEqual(row["exact_sampled_loop"]["verdict"], row["verdict"])
                self.assertAlmostEqual(v(row["exact_sampled_loop"]["phase_margin"]), v(row["phase_margin"]), delta=lab.TOLERANCE)
        self.assertEqual([row["verdict"] for row in rows], ["stable"] * 4 + ["unstable"] * 2)
        self.assertEqual([row["delay_periods"] for row in rows if row["exact_sampled_loop"]], [0.5, 1.5, 2.5])


class Discretisation(unittest.TestCase):
    def test_the_substitution_is_the_trapezoidal_rule(self):
        # An integrator: y[n] = y[n-1] + (w T / 2)(e[n] + e[n-1]).
        difference = lab.bilinear(lab.Shape(100.0), T)
        w = 2.0 * math.pi * 100.0
        self.assertEqual(difference.name, "1P1Z")
        for found, expected in zip(difference.b + difference.a, (w * T / 2.0, w * T / 2.0, -1.0)):
            self.assertAlmostEqual(found, expected, places=12)

    def test_the_difference_equation_is_the_compensator_at_a_warped_frequency(self):
        # On the unit circle the substitution gives s = j (2/T) tan(w T / 2): the response is the analogue one,
        # read at a frequency that runs away towards half the sampling frequency.
        for shape in (lab.shape_of(lab.analogue_design()), lab.digital_design()):
            difference = lab.bilinear(shape, T)
            for f in (10.0, 1e3, 1e4, 3e4, 4.5e4):
                warped = 2j / T * math.tan(math.pi * f * T)
                found, expected = difference(cmath.exp(2j * math.pi * f * T)), shape(warped)
                self.assertAlmostEqual(abs(found / expected - 1.0), 0.0, places=7)

    def test_the_forms(self):
        self.assertEqual(RESULT["forms"], {"integrator": "1P1Z", "integrator and one zero (PI)": "1P1Z", "type 2": "2P2Z",
                                           "integrator, two zeros and one pole": "2P2Z", "type 3": "3P3Z"})
        self.assertEqual((RESULT["naive"]["form"], RESULT["redesigned"]["form"]), ("3P3Z", "2P2Z"))
        self.assertEqual(sorted(RESULT["redesigned"]["coefficients"]), ["a1", "a2", "b0", "b1", "b2"])

    def test_an_integrator_is_a_pole_at_one(self):
        for name in ("naive", "redesigned"):
            c = RESULT[name]["coefficients"]
            self.assertAlmostEqual(1.0 + sum(value for key, value in c.items() if key.startswith("a")), 0.0, places=12)

    def test_the_pole_on_the_zero_of_the_capacitor_branch_lands_on_z_equal_zero(self):
        # That zero lies at f_s / pi here (r C = T / 2), where the substitution gives z = 0: no memory of the output is needed for it.
        self.assertAlmostEqual(lab.PLANT.esr_zero, lab.PLANT.frequency / math.pi, places=6)
        self.assertEqual(RESULT["redesigned"]["coefficients"]["a2"], 0.0)
        self.assertAlmostEqual(RESULT["redesigned"]["coefficients"]["a1"], -1.0, places=12)
        self.assertEqual(RESULT["naive"]["coefficients"]["a3"], 0.0)

    def test_the_difference_equation_agrees_below_a_tenth_of_the_sampling_frequency_and_parts_above(self):
        rows = {v(row["frequency"]): row for row in RESULT["discretisation"]["at"]}
        for f in (1e3, 5e3, 10e3):
            self.assertLess(abs(v(rows[f]["magnitude_difference"])), 0.3)
            self.assertLess(abs(v(rows[f]["phase_difference"])), 0.5)
        self.assertGreater(abs(v(rows[40e3]["phase_difference"])), 15.0)
        self.assertGreater(abs(v(rows[40e3]["magnitude_difference"])), 1.0)
        phases = [abs(v(rows[f]["phase_difference"])) for f in (10e3, 20e3, 40e3)]
        self.assertEqual(phases, sorted(phases))

    def test_a_compensator_with_more_zeros_than_poles_is_refused(self):
        with self.assertRaises(ValueError):
            lab.bilinear(lab.Shape(1.0, (1e3, 1e3)), T)


class SampledLoop(unittest.TestCase):
    def test_the_sampled_plant_is_what_the_switched_circuit_does(self):
        """One period with a slightly longer on-time, in open loop; the samples at the start of each later period,
        less those of an undisturbed run, are the pulse response. Its sum over z is the lab's closed form."""
        plant, steps, periods, extra = lab.PLANT, 100, 900, 0.01
        h = T / steps

        def run(disturbed: bool) -> list[float]:
            (i_l, v_c), _ = lab.periodic_state(plant.duty)
            samples = []
            for period in range(periods):
                on = (plant.duty + (extra if disturbed and period == 0 else 0.0)) * steps
                for k in range(steps):
                    if k == 0:
                        samples.append(plant.output(i_l, v_c))
                    i_l, v_c = plant.step(i_l, v_c, min(max(on - k, 0.0), 1.0) * plant.v_in, h)
            return samples

        response = [(a - b) / extra for a, b in zip(run(True), run(False))]
        self.assertEqual(response[0], 0.0)   # the sample at the start of the period comes before its edge
        self.assertLess(abs(response[-1]), 1e-3 * max(abs(x) for x in response))
        for f in (1e3, 5e3, 1e4, 2e4):
            z = cmath.exp(2j * math.pi * f * T)
            measured = sum(x * z ** -k for k, x in enumerate(response))
            self.assertAlmostEqual(abs(measured / lab.sampled_plant(z) - 1.0), 0.0, delta=0.02)

    def test_well_below_the_sampling_frequency_the_sampled_plant_is_the_averaged_one_with_the_modulator_delay(self):
        for f in (100.0, 1e3, 5e3):
            s = 2j * math.pi * f
            ratio = lab.sampled_plant(cmath.exp(s * T)) / (lab.PLANT.control_to_output(s) * cmath.exp(-s * 0.5 * T))
            self.assertAlmostEqual(abs(ratio), 1.0, delta=0.01)
            self.assertAlmostEqual(math.degrees(cmath.phase(ratio)), 0.0, delta=0.5)

    def test_the_simple_model_and_the_exact_loop_agree(self):
        for name in ("naive", "redesigned"):
            rows = RESULT[name]
            self.assertLess(v(rows["difference"]), 1.0)
            self.assertLess(v(rows["difference"]), lab.TOLERANCE)
            self.assertAlmostEqual(v(rows["exact_sampled_loop"]["crossover"]) / v(rows["simple_delay_model"]["crossover"]), 1.0, delta=0.02)
        self.assertAlmostEqual(v(RESULT["naive"]["simple_delay_model"]["phase_margin"]), v(RESULT["delay"]["phase_margin_left"]), delta=1e-3)
        self.assertLess(v(RESULT["naive"]["exact_sampled_loop"]["phase_margin"]), 15.0)
        self.assertLess(v(RESULT["naive"]["exact_sampled_loop"]["gain_margin"]), 3.0)
        self.assertGreater(v(RESULT["redesigned"]["exact_sampled_loop"]["gain_margin"]), 10.0)

    def test_the_redesign_reaches_its_margin_at_its_crossover(self):
        row = RESULT["redesigned"]
        self.assertAlmostEqual(v(row["simple_delay_model"]["phase_margin"]), 60.0, delta=0.05)
        self.assertAlmostEqual(v(row["exact_sampled_loop"]["phase_margin"]), 60.0, delta=0.5)
        self.assertAlmostEqual(v(row["simple_delay_model"]["crossover"]), 5e3, delta=1.0)
        # The margin written out: 90 + plant + boost of the zeros - lag of the pole - delay.
        fc, fz, fp = 5e3, v(row["zeros"][0]), v(row["poles"][0])
        margin = (90.0 + v(row["plant_phase_at_crossover"]) + 2.0 * math.degrees(math.atan(fc / fz)) - math.degrees(math.atan(fc / fp))
                  - 360.0 * fc * 1.5 * T)
        self.assertAlmostEqual(margin, 60.0, places=6)
        self.assertEqual(fp, lab.PLANT.esr_zero)
        self.assertEqual(v(row["zeros"][0]), v(row["zeros"][1]))
        self.assertLess(fz, lab.PLANT.resonance)   # the zeros have to come below the resonance to give that much phase

    def test_trends_of_the_redesign(self):
        zero = lambda **kw: lab.digital_design(**kw).zeros[0]
        self.assertGreater(zero(wanted_margin=45.0), zero(wanted_margin=60.0))          # less margin asks less of the zeros
        self.assertGreater(zero(delay=0.5 * T), zero(delay=1.5 * T))                    # and so does less delay
        self.assertGreater(lab.digital_design(crossover=6e3, wanted_margin=45.0).integrator, lab.digital_design(crossover=4e3, wanted_margin=45.0).integrator)
        with self.assertRaises(ValueError):
            lab.digital_design(crossover=20e3)
        with self.assertRaises(ValueError):
            lab.digital_design(wanted_margin=120.0)

    def test_the_exact_loop_finds_where_the_switched_circuit_stops_being_stable(self):
        """Discretised as it is, the type 3 loses its margin near 12 kHz; the time simulation agrees on both sides."""
        for crossover, stable in ((11e3, True), (13e3, False)):
            difference = lab.loop_difference("naive", crossover)
            margin = lab.read_margins(lab.exact_loop(difference), lab.EXACT_STOP)["phase_margin"]
            self.assertEqual(margin > 0.0, stable)
            trace = lab.simulate_digital(difference, 4e-3, (cc.Event(0.3e-3, "load", 4.0),))
            tail = trace.v_out[-50:]
            self.assertEqual(max(tail) - min(tail) < 1e-3, stable, crossover)


class Sampling(unittest.TestCase):
    def test_the_ripple(self):
        wave = lab.ripple_wave()
        swing = v(RESULT["sampling"]["ripple_peak_to_peak"])
        self.assertAlmostEqual(sum((a[1] + b[1]) / 2.0 for a, b in zip(wave, wave[1:])) / (len(wave) - 1), 0.0, places=12)
        self.assertAlmostEqual(wave[0][1], wave[-1][1], places=9)   # periodic
        # Mostly the inductor's ripple current in the capacitor's series resistance.
        cell = switching_cell.analyse(simulate=False)
        ripple_current = v(cell["buck"]["inductor_ripple"])
        self.assertAlmostEqual(swing, lab.PLANT.esr * ripple_current, delta=0.02 * swing)

    def test_what_a_sample_reads(self):
        reads = {row["instant"]: v(row["reads"]) for row in RESULT["sampling"]["readings"]}
        swing = v(RESULT["sampling"]["ripple_peak_to_peak"])
        self.assertAlmostEqual(reads["start of the period"], -swing / 2.0, delta=1e-5)       # the valley
        self.assertAlmostEqual(reads["end of the on-time"], swing / 2.0, delta=1e-5)         # the crest
        self.assertLess(abs(reads["middle of the on-time"]), 0.15 * swing)                   # near the mean, not on it
        self.assertLess(reads["middle of the on-time"], 0.0)
        self.assertAlmostEqual(reads["middle of the off-time"], -reads["middle of the on-time"], delta=1e-6)
        self.assertAlmostEqual(v(RESULT["sampling"]["mean_output_above_reference"]), -reads["start of the period"], places=15)
        delays = {row["instant"]: v(row["delay_to_the_edge"]) for row in RESULT["sampling"]["readings"]}
        self.assertAlmostEqual(delays["middle of the on-time"], 12.5e-6, places=12)

    def test_the_loop_regulates_the_sample_not_the_mean(self):
        for name in ("naive", "redesigned"):
            row = RESULT["load_step"][name]
            self.assertAlmostEqual(v(row["mean_before_the_step"]) - 12.0, v(RESULT["sampling"]["mean_output_above_reference"]), delta=0.2e-3)
        self.assertAlmostEqual(v(RESULT["load_step"]["analogue"]["mean_before_the_step"]), 12.0, delta=0.1e-3)

    def test_a_sampler_that_is_not_locked_reads_a_slow_wave(self):
        row = RESULT["sampling"]["not_locked"]
        self.assertAlmostEqual(v(row["alias_frequency"]), 100e3 - 100e3 / 1.1, places=6)
        self.assertLess(v(row["alias_frequency"]), v(RESULT["analogue"]["crossover"]))   # inside the band of the fast loop
        wave = lab.ripple_wave()
        taken = [lab.reading(k * 1.1, wave) for k in range(11)]
        self.assertAlmostEqual(max(taken) - min(taken), v(row["amplitude_peak_to_peak"]), delta=1e-4)
        self.assertAlmostEqual(lab.reading(10 * 1.1, wave), taken[0], places=9)           # it repeats after ten samples, eleven switching periods

    def test_a_later_sample_shortens_the_delay_and_raises_the_margin(self):
        row = RESULT["sampling"]["sample_at_mid_on_time"]
        self.assertAlmostEqual(v(row["total_delay"]), 1.25 * T, places=15)
        self.assertGreater(v(row["naive"]["exact_sampled_loop"]["phase_margin"]), v(RESULT["naive"]["exact_sampled_loop"]["phase_margin"]))


class LoadStep(unittest.TestCase):
    def test_the_analogue_loop_is_that_of_the_voltage_mode_lesson(self):
        row = RESULT["load_step"]["analogue"]
        # The lab of the lesson on voltage-mode control reads the same step at its default step size.
        import control_voltage_mode
        other = control_voltage_mode.analyse()["load_step"]["switched"]
        self.assertAlmostEqual(v(row["dip_at_the_default_step"]), v(other["dip"]), delta=0.1e-3)
        self.assertAlmostEqual(v(row["recovery"]), v(other["recovery"]), places=12)
        direct = cc.simulate(cc.Plant(), cc.design_type3(cc.Plant(), 10e3), 3.0e-3, (cc.Event(1.5e-3, "load", 4.0),), switched=True, refine=False)
        self.assertAlmostEqual(12.0 - min(direct.v_out), v(row["dip_at_the_default_step"]), places=12)

    def test_the_dip_of_the_analogue_loop_is_quoted_at_a_step_size_of_zero(self):
        """The per-period means of control_core.simulate are of first order in the step: the dip falls from 60.55 mV
        at 200 steps per period towards 60.47 mV. The lab extrapolates; four times finer steps give the same digit."""
        row = RESULT["load_step"]["analogue"]
        default, finer = lab.analogue_dip(), lab.analogue_dip(steps=4 * lab.STEPS)
        self.assertEqual(v(row["dip"]), default["extrapolated"])
        self.assertAlmostEqual(default["extrapolated"], finer["extrapolated"], delta=0.005e-3)
        self.assertEqual((f"{1e3 * default['extrapolated']:.1f}", f"{1e3 * finer['extrapolated']:.1f}"), ("60.5", "60.5"))
        self.assertLess(finer["at_the_default_step"], default["at_the_default_step"])                    # the raw value still moves
        self.assertAlmostEqual(finer["at_the_default_step"], finer["extrapolated"], delta=0.03e-3)     # towards the extrapolated one

    def test_the_digital_loops_do_not_move_with_the_step_size(self):
        """The default (100 steps per period) against five times finer steps: dip, overshoot and the level before
        the step within 0.002 mV, the same recovery."""
        for name in ("naive", "redesigned"):
            difference = lab.loop_difference(name)
            found = []
            for steps in (lab.DIGITAL_STEPS, 5 * lab.DIGITAL_STEPS):
                trace = lab.simulate_digital(difference, lab.SETTLE_DIGITAL + lab.AFTER, (cc.Event(lab.SETTLE_DIGITAL, "load", lab.STEP_LOAD),), steps=steps)
                first = int(round(lab.SETTLE_DIGITAL / T))
                before = trace.v_out[first - 10:first]
                found.append(lab.step_metrics({"time": [(k + 1) * T for k in range(len(trace.v_out) - first)], "v_out": trace.v_out[first:],
                                               "control": trace.control[first:], "level": 12.0 - lab.reading(0.0),
                                               "mean_before": sum(before) / len(before), "swing_before": max(before) - min(before)}))
            coarse, fine = found
            self.assertAlmostEqual(v(coarse["dip"]), v(RESULT["load_step"][name]["dip"]), places=12)
            for key in ("dip", "overshoot", "mean_before_the_step"):
                self.assertAlmostEqual(v(coarse[key]), v(fine[key]), delta=0.002e-3, msg=f"{name}: {key}")
            self.assertEqual(f"{1e3 * v(coarse['dip']):.1f}", f"{1e3 * v(fine['dip']):.1f}")   # the digit the lesson prints holds
            self.assertEqual(v(coarse["recovery"]), v(fine["recovery"]))
            self.assertEqual(coarse["excursions_beyond_the_band"], fine["excursions_beyond_the_band"])

    def test_the_three_loops(self):
        step = RESULT["load_step"]
        self.assertEqual((v(step["current_before"]), v(step["current_after"])), (2.5, 3.0))
        analogue, naive, redesigned = (step[name] for name in lab.LOOPS)
        self.assertLess(v(analogue["dip"]), v(naive["dip"]))
        self.assertLess(v(naive["dip"]), v(redesigned["dip"]))
        self.assertGreater(naive["excursions_beyond_the_band"], 2 * analogue["excursions_beyond_the_band"])   # it rings
        self.assertEqual(redesigned["excursions_beyond_the_band"], analogue["excursions_beyond_the_band"])   # one dip, one overshoot
        self.assertGreater(v(naive["overshoot"]), 3.0 * v(analogue["overshoot"]))
        self.assertGreater(v(redesigned["recovery"]), 4.0 * v(analogue["recovery"]))
        for row in (analogue, naive, redesigned):
            self.assertTrue(row["recovered_within_the_run"])
            self.assertFalse(row["control_reaches_limit"])
            self.assertLess(v(row["swing_before_the_step"]), 0.1e-3)

    def test_recovery_means_what_it_says(self):
        for name in lab.LOOPS:
            response, row = lab.step_response(name), RESULT["load_step"][name]
            after = [value for t, value in zip(response["time"], response["v_out"]) if t >= v(row["recovery"]) - 1e-9]
            self.assertTrue(all(abs(value - response["level"]) <= lab.BAND for value in after), name)
            self.assertAlmostEqual(response["level"] - min(response["v_out"]), v(row.get("dip_at_the_default_step", row["dip"])), places=12)

    def test_less_margin_asked_gives_a_shorter_tail(self):
        slow = lab.step_metrics(lab.step_response("redesigned"))
        quick = lab.step_metrics(lab.step_response("redesigned", wanted_margin=45.0))
        self.assertLess(v(quick["recovery"]), 0.5 * v(slow["recovery"]))

    def test_nothing_happens_for_one_and_a_half_periods(self):
        data = lab.timing_example()
        self.assertAlmostEqual(data["samples"][1][0], 0.0, places=12)           # a sample at the step
        self.assertLess(data["samples"][1][1], data["samples"][0][1] - 0.02)    # which reads the drop across the series resistance
        self.assertAlmostEqual(data["control"][0], data["control"][1], places=4)  # the period of the sample still uses the old value
        self.assertGreater(data["control"][2], data["control"][1] + 0.05)       # the next one uses the new one
        self.assertAlmostEqual(data["edges"][1], 0.5 * T, delta=0.01 * T)
        self.assertGreater(data["edges"][2], 1.5 * T + 0.02 * T)                # and its edge comes later than 1.5 periods

    def test_without_simulation(self):
        result = lab.analyse(simulate=False)
        self.assertEqual(result["load_step"], {"executed": False, "reason": "--no-simulation"})
        self.assertEqual(result["redesigned"], RESULT["redesigned"])


class Tool(unittest.TestCase):
    def test_the_comparison_with_aipe_electrical_runs_or_says_why_not(self):
        row = RESULT["aipe_electrical"]
        if row["executed"]:
            self.assertLess(row["largest_difference"], 1e-9)
        else:
            self.assertIn("not installed", row["reason"])
            self.assertIn("v0.6.0", row["reason"])


class Inputs(unittest.TestCase):
    def test_invalid_inputs(self):
        for kwargs in ({"crossover": 0.0}, {"crossover": 50e3}, {"crossover": float("nan")}, {"digital_crossover": -1.0}, {"digital_crossover": 60e3},
                       {"wanted_margin": float("inf")}, {"wanted_margin": 150.0}, {"sample_at": -0.1}, {"sample_at": 1.0}, {"step_load": 0.0},
                       {"step_load": True}):
            with self.assertRaises(ValueError, msg=kwargs):
                lab.analyse(simulate=False, **kwargs)
        with self.assertRaises(ValueError):
            lab.delays(0.3, 0)
        with self.assertRaises(ValueError):
            lab.simulate_digital(lab.loop_difference("naive"), 1e-3, (cc.Event(0.0, "speed", 1.0),))

    def test_command_line(self):
        done = subprocess.run([sys.executable, str(LAB), "--no-simulation", "--sample-at", "0.25"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout)
        self.assertEqual(result["inputs"]["sample_at"], 0.25)
        self.assertAlmostEqual(v(result["timing"]["total"]), 12.5e-6, places=12)
        self.assertGreater(v(result["redesigned"]["zeros"][0]), v(RESULT["redesigned"]["zeros"][0]))

    def test_command_line_failure(self):
        done = subprocess.run([sys.executable, str(LAB), "--digital-crossover", "60e3"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: "))
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
