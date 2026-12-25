"""Lab - Averaging and the small-signal model of the buck converter, checked against the switched circuit.

Purpose
    Replace the switch node of the 24 V to 12 V converter by its average over one period, perturb the averaged
    circuit around its operating point, and read the result as the control-to-output transfer function: output
    voltage per unit of duty cycle. Then ask the switched circuit, which knows nothing of averaging, whether the
    model is right: by a step of the duty cycle and by points of the frequency response measured on it. Last, look
    at what the average leaves out: the ripple, and the copy of every test signal that the switching puts at the
    switching frequency less the test frequency.

Inputs (SI units)
    --v-in          input voltage, in V (default 24)
    --duty          duty cycle of the upper switch at the operating point (default 0.5)
    --load          load resistance, in Ohm (default 4.8)
    --frequency     switching frequency, in Hz (default 100e3)
    --inductance    L in H (default 150e-6)
    --capacitance   C in F (default 100e-6)
    --esr           series resistance of the capacitor, in Ohm (default 0.05, assumed)
    --duty-step     size of the step of the duty cycle (default 0.05)
    --no-simulation leave out everything that steps the switched circuit in time

Assumptions
    The converter of labs/power-electronics/control_core.py: ideal switches that conduct both ways, so the inductor
    current never stops; a lossless inductor; a resistive load; a capacitor with a series resistance that is assumed
    and describes no product. The duty cycle is set directly, in open loop, by a sawtooth modulator whose falling
    edge moves (the ramp height cancels). The input voltage is constant except in the table of the linearisation.

Outputs (JSON)
    operating_point   output voltage, load current and power at the given duty cycle
    averaging         the average of the switch node, and the ripple that the average leaves out
    linearisation     the product of duty cycle and input voltage for perturbations of both: the two linear terms,
                      the product term that the small-signal model drops, and its share
    corners           low-frequency gain, resonance, Q, the peak, the zero of the capacitor's series resistance
    model             the transfer function at a list of frequencies: magnitude in dB and phase in degrees
    measured          the same points measured on the switched circuit (control_core.measure_switched), with the
                      difference from the model in dB and degrees, or why they were skipped
    duty_step         the response to a step of the duty cycle: the switched circuit, period by period, against the
                      averaged circuit; steady values, peak, overshoot and the largest difference
    echo              what the average leaves out near half the switching frequency: the output component at the
                      switching frequency less the test frequency, measured and estimated
    against_load      Q, peak and resonance for a list of load resistances (the rows of the interactive figure)

Validation performed by the script
    The transfer function is derived twice: from the two state equations of the averaged circuit, solved as a
    linear system here, and as the divider of control_core.Plant; the two and the factored form must agree at every
    frequency. The operating point must agree with labs/power-electronics/switching_cell.py. The time-stepping
    simulation of the switched circuit uses neither the average nor the transfer function.

Limits
    A model result: an averaged small-signal model and a time-stepping simulation of ideal elements, not a
    measurement. Continuous conduction only. No delay of a digital modulator, no loss, no saturation.

Reproduce
    python labs/power-electronics/control_averaging.py
    python labs/power-electronics/control_averaging.py --load 48
    python labs/power-electronics/control_averaging.py --duty-step 0.2 --no-simulation
"""
from __future__ import annotations

import argparse
import cmath
import functools
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import control_core as core  # noqa: E402
import switching_cell  # noqa: E402

MODEL = "aipe-academy-buck-averaged-small-signal-1"
LOADS = (1.2, 2.4, 4.8, 9.6, 19.2, 48.0)   # Ohm: the steps of the interactive figure
TEST_DIVISORS = (100, 80, 50, 20, 10, 4)     # test frequencies: the switching frequency divided by these
ECHO_DIVISORS = (20, 10, 4)                  # test frequencies at which the echo is measured
MODEL_SHARES = (0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 0.5)  # frequencies of the model table, as shares of the switching frequency
PERTURBATIONS = (0.02, 0.05, 0.1, 0.2, 0.5)  # relative perturbation of duty cycle and input voltage together
STATED_PERTURBATION = 0.1
SETTLE_TIME_CONSTANTS = 13.0                 # the simulation starts beside its periodic state: wait this long for the resonance to die out
STEP_WINDOW_RESONANCE_PERIODS = 4.0
STEPS_PER_PERIOD = 100
TEST_AMPLITUDE = 0.02
ASSUMED = list(core.ASSUMED) + [
    "A step of the duty cycle of 0.05 and perturbations of 10 % for the table of the linearisation: chosen for the lesson, assumed.",
    "Load resistances of 1.2 to 48 Ohm for the comparison of loads: assumed, describing no product.",
]
q = core.q


def state_space_control_to_output(plant: core.Plant, s: complex) -> complex:
    """G_vd from the two state equations of the averaged circuit, perturbed and solved as a linear system.

        L s i + k r i + k v_c = V_in d          (inductor: the average of the switch node less the output voltage)
        -k i + (C s + k / R) v_c = 0            (capacitor: the inductor current less the load current)
        v_out = k v_c + k r i,  k = 1 / (1 + r / R)

    with i the inductor current, v_c the voltage inside the capacitor and r its series resistance.
    """
    k = 1.0 / (1.0 + plant.esr / plant.load)
    a11, a12 = s * plant.inductance + k * plant.esr, k
    a21, a22 = -k, s * plant.capacitance + k / plant.load
    det = a11 * a22 - a12 * a21
    current, v_c = plant.v_in * a22 / det, -plant.v_in * a21 / det
    return k * v_c + k * plant.esr * current


def peak(plant: core.Plant) -> tuple[float, float]:
    """The largest magnitude of G_vd over its low-frequency value, in dB, and the frequency at which it stands.

    Returns (0.0, 0.0) where the magnitude never rises above its low-frequency value.
    """
    def gain(f: float) -> float:
        return abs(plant.control_to_output(2j * math.pi * f))

    f0 = plant.resonance
    grid = [f0 * 10.0 ** (-2.0 + 2.5 * k / 1000.0) for k in range(1001)]
    best = max(range(len(grid)), key=lambda k: gain(grid[k]))
    if best == 0 or gain(grid[best]) <= plant.v_in:
        return 0.0, 0.0
    low, high = grid[best - 1], grid[min(best + 1, len(grid) - 1)]
    ratio = (math.sqrt(5.0) - 1.0) / 2.0
    for _ in range(60):  # golden-section search on the logarithm of the frequency
        a = high * (low / high) ** ratio
        b = low * (high / low) ** ratio
        if gain(a) < gain(b):
            low = a
        else:
            high = b
    f_peak = math.sqrt(low * high)
    return core.db(gain(f_peak) / plant.v_in), f_peak


def corners(plant: core.Plant) -> dict:
    peak_db, peak_frequency = peak(plant)
    return {
        "low_frequency_gain": q(plant.v_in, "V"), "low_frequency_gain_db": q(core.db(plant.v_in), "dB"),
        "resonance": q(plant.resonance, "Hz"), "quality": q(plant.quality, "1"),
        "quality_from_load_alone": q(plant.quality_from_load_alone, "1"),
        "characteristic_resistance": q(plant.characteristic_resistance, "Ohm"),
        "peak_above_low_frequency_gain": q(peak_db, "dB"), "peak_frequency": q(peak_frequency, "Hz"),
        "quality_in_db": q(core.db(plant.quality), "dB"),
        "esr_zero": q(plant.esr_zero, "Hz") if math.isfinite(plant.esr_zero) else None,
        "resonance_share_of_switching_frequency": q(plant.resonance / plant.frequency, "1"),
    }


def response(plant: core.Plant, frequencies) -> list[dict]:
    """Magnitude in dB (of V per unit of duty cycle) and phase in degrees of the model at the given frequencies."""
    return core.sweep(plant.control_to_output, frequencies)


def phase_of(value: complex) -> float:
    """Phase in degrees, between minus 270 and plus 90: the plant only ever lags."""
    phase = math.degrees(cmath.phase(value))
    return phase - 360.0 if phase > 90.0 else phase


def linearisation(plant: core.Plant) -> dict:
    """The one product of the averaged buck converter, d times v_in, for perturbations of both factors."""
    def row(share: float) -> dict:
        d, v = share * plant.duty, share * plant.v_in
        linear_duty, linear_input, dropped = plant.v_in * d, plant.duty * v, d * v
        exact = (plant.duty + d) * (plant.v_in + v) - plant.duty * plant.v_in
        if abs(exact - (linear_duty + linear_input + dropped)) > 1e-12 * plant.v_in:
            raise ValueError("internal check failed: the three terms of the product do not add up")
        return {"relative_perturbation": q(share, "1"), "duty_perturbation": q(d, "1"), "input_perturbation": q(v, "V"),
                "term_of_the_duty_cycle": q(linear_duty, "V"), "term_of_the_input_voltage": q(linear_input, "V"),
                "linear_change": q(linear_duty + linear_input, "V"), "dropped_product_term": q(dropped, "V"),
                "exact_change": q(exact, "V"), "dropped_share_of_linear": q(dropped / (linear_duty + linear_input), "1")}

    return {"note": "The average of the switch node is d times v_in. Perturbing both gives two linear terms and their product; "
                    "the small-signal model keeps the linear terms. With a constant input voltage nothing is dropped: the averaged "
                    "buck converter is linear in the duty cycle.",
            "stated": row(STATED_PERTURBATION), "rows": [row(share) for share in PERTURBATIONS]}


def settle_periods(plant: core.Plant, frequency: float) -> int:
    """Whole periods of a signal of the given frequency that cover the settling time of the resonance."""
    decay = 2.0 * plant.quality / (2.0 * math.pi * plant.resonance)
    return max(4, math.ceil(SETTLE_TIME_CONSTANTS * decay * frequency))


def measured_points(plant: core.Plant) -> dict:
    rows = []
    for divisor in TEST_DIVISORS:
        f = plant.frequency / divisor
        value = core.measure_switched(plant, f, TEST_AMPLITUDE, settle_periods(plant, f), steps_per_period=STEPS_PER_PERIOD)
        model = plant.control_to_output(2j * math.pi * f)
        rows.append({"frequency": q(f, "Hz"), "switching_periods_per_test_period": divisor,
                     "measured_magnitude": q(core.db(abs(value)), "dB"), "measured_phase": q(phase_of(value), "deg"),
                     "model_magnitude": q(core.db(abs(model)), "dB"), "model_phase": q(phase_of(model), "deg"),
                     "magnitude_difference": q(core.db(abs(value / model)), "dB"),
                     "phase_difference": q(math.degrees(cmath.phase(value / model)), "deg")})
    worst_db = max(rows, key=lambda r: abs(r["magnitude_difference"]["value"]))
    # What remains at the worst point: measured again with half the test amplitude. It shrinks, so it belongs to the
    # size of the test signal and not to the average.
    f_worst = worst_db["frequency"]["value"]
    again = core.measure_switched(plant, f_worst, TEST_AMPLITUDE / 2.0, settle_periods(plant, f_worst), steps_per_period=STEPS_PER_PERIOD)
    at_half = abs(core.db(abs(again / plant.control_to_output(2j * math.pi * f_worst))))
    worst_deg = max(rows, key=lambda r: abs(r["phase_difference"]["value"]))
    return {"executed": True,
            "method": "control_core.measure_switched: the duty cycle of the switched circuit is wobbled by a sine, and the output voltage "
                      "is correlated with that sine over whole periods; no average and no transfer function is used",
            "test_amplitude": q(TEST_AMPLITUDE, "1"), "rows": rows,
            "largest_magnitude_difference": q(abs(worst_db["magnitude_difference"]["value"]), "dB"),
            "largest_magnitude_difference_at": worst_db["frequency"],
            "largest_phase_difference": q(abs(worst_deg["phase_difference"]["value"]), "deg"),
            "largest_phase_difference_at": worst_deg["frequency"],
            "largest_magnitude_difference_at_half_the_amplitude": q(at_half, "dB"),
            "note": "The simulation is second-order accurate and waits thirteen time constants of the resonance before it reads. "
                    "What remains at the highest test frequency shrinks when the test amplitude is halved: it comes from the "
                    "finite size of the test signal, not from averaging.",
            "agree_within_a_hundredth_of_a_decibel_and_of_a_degree": abs(worst_db["magnitude_difference"]["value"]) < 0.01
                                                                     and abs(worst_deg["phase_difference"]["value"]) < 0.01}


def duty_step(plant: core.Plant, step: float) -> dict:
    """A step of the duty cycle in open loop: the switched circuit, period by period, against the averaged circuit."""
    period, n = plant.period, STEPS_PER_PERIOD
    before = settle_periods(plant, plant.frequency)
    window = max(20, int(round(STEP_WINDOW_RESONANCE_PERIODS * plant.frequency / plant.resonance)))
    lead = min(20, before)  # periods before the step that are kept, for the picture
    t_step = before * period
    switched = core.simulate(plant, None, (before + window) * period, switched=True, steps_per_period=n, record_every=1,
                             duty_wave=lambda t: plant.duty + (step if t > t_step - 0.25 * period / n else 0.0))
    averaged = core.simulate(plant, None, window * period, switched=False, steps_per_period=n, duty=plant.duty + step)
    rows = []
    for k in range(before - lead, before + window):
        v = switched.v_out[k * n:(k + 1) * n]
        i = switched.i_l[k * n:(k + 1) * n]
        j = k - before
        rows.append({"time": q((j + 1) * period, "s"),
                     "switched_output_mean": q(sum(v) / n, "V"), "switched_output_min": q(min(v), "V"), "switched_output_max": q(max(v), "V"),
                     "switched_current_mean": q(sum(i) / n, "A"), "switched_current_min": q(min(i), "A"), "switched_current_max": q(max(i), "A"),
                     "averaged_output": q(averaged.v_out[j] if j >= 0 else plant.v_out, "V"),
                     "averaged_current": q(averaged.i_l[j] if j >= 0 else plant.current, "A")})
    after = rows[lead:]
    final = (plant.duty + step) * plant.v_in
    change = final - plant.v_out
    extreme = max if step > 0 else min
    peak_switched = extreme(r["switched_output_mean"]["value"] for r in after)
    peak_averaged = extreme(r["averaged_output"]["value"] for r in after)
    peak_row = next(r for r in after if r["switched_output_mean"]["value"] == peak_switched)
    difference = max(abs(r["switched_output_mean"]["value"] - r["averaged_output"]["value"]) for r in rows)
    current_difference = max(abs(r["switched_current_mean"]["value"] - r["averaged_current"]["value"]) for r in rows)
    steady = rows[:lead]
    return {
        "executed": True,
        "method": "control_core.simulate in open loop: the switched circuit with its modulator, and the same circuit with the duty "
                  "cycle applied as a continuous quantity; the switched circuit is read as the mean of each switching period",
        "duty_before": q(plant.duty, "1"), "duty_after": q(plant.duty + step, "1"), "step": q(step, "1"),
        "output_before": q(plant.v_out, "V"), "output_after": q(final, "V"), "change": q(change, "V"),
        "current_after": q(final / plant.load, "A"),
        "peak_switched": q(peak_switched, "V"), "peak_averaged": q(peak_averaged, "V"), "time_of_peak": peak_row["time"],
        "overshoot_switched": q((peak_switched - final) / change, "1"), "overshoot_averaged": q((peak_averaged - final) / change, "1"),
        "largest_difference_of_period_means": q(difference, "V"),
        "largest_difference_of_period_mean_currents": q(current_difference, "A"),
        "output_ripple_before_the_step": q(max(r["switched_output_max"]["value"] - r["switched_output_min"]["value"] for r in steady), "V"),
        "current_ripple_before_the_step": q(max(r["switched_current_max"]["value"] - r["switched_current_min"]["value"] for r in steady), "A"),
        "end_of_window_switched": after[-1]["switched_output_mean"], "end_of_window_averaged": after[-1]["averaged_output"],
        "window": q(window * period, "s"), "rows": rows,
    }


def echo(plant: core.Plant) -> dict:
    """The copy of a test signal that the switching puts at the switching frequency less the test frequency.

    Moving the falling edge of the switch node by a little adds or removes a sliver of voltage once per period: a
    sampled copy of the duty-cycle signal. A sampled signal of frequency f also holds f_s - f (and f_s + f ...), each
    as large at the switch node as the signal itself, so the output holds about G_vd(f_s - f) times the duty-cycle
    amplitude at f_s - f. The average keeps only the part at f.
    """
    rows = []
    for divisor in ECHO_DIVISORS:
        f = plant.frequency / divisor
        w = 2.0 * math.pi * f
        settle = settle_periods(plant, f)
        measure = 2
        trace = core.simulate(plant, None, (settle + measure) * divisor * plant.period, switched=True, steps_per_period=STEPS_PER_PERIOD,
                              duty_wave=lambda t: plant.duty + TEST_AMPLITUDE * math.sin(w * t), record_every=1)
        first = settle * divisor * STEPS_PER_PERIOD
        times, samples = trace.time[first:], trace.v_out[first:]

        def component(order: int) -> float:
            real = sum(v * math.sin(order * w * t) for t, v in zip(times, samples))
            imag = sum(v * math.cos(order * w * t) for t, v in zip(times, samples))
            return 2.0 * math.hypot(real, imag) / len(samples) / TEST_AMPLITUDE

        answer, copy = component(1), component(divisor - 1)
        model = abs(plant.control_to_output(2j * math.pi * f))
        estimate = abs(plant.control_to_output(2j * math.pi * (plant.frequency - f)))
        rows.append({"frequency": q(f, "Hz"), "echo_frequency": q(plant.frequency - f, "Hz"),
                     "answer_measured": q(core.db(answer), "dB"), "answer_model": q(core.db(model), "dB"),
                     "echo_measured": q(core.db(copy), "dB"), "echo_estimate": q(core.db(estimate), "dB"),
                     "echo_below_answer_measured": q(core.db(answer / copy), "dB"), "echo_below_answer_estimate": q(core.db(model / estimate), "dB"),
                     "echo_share_of_answer": q(copy / answer, "1")})
    return {"executed": True,
            "method": "the output of the switched circuit, with its duty cycle wobbled at f, correlated at f and at f_s - f; "
                      "the estimate is the magnitude of the model's transfer function at f_s - f",
            "half_switching_frequency": q(plant.frequency / 2.0, "Hz"), "rows": rows,
            "largest_difference_from_estimate": q(max(abs(r["echo_measured"]["value"] - r["echo_estimate"]["value"]) for r in rows), "dB")}


def load_row(plant: core.Plant, load: float) -> dict:
    other = core.replace(plant, load=load)
    peak_db, peak_frequency = peak(other)
    return {"load": q(load, "Ohm"), "load_current": q(other.current, "A"), "quality": q(other.quality, "1"),
            "peak_above_low_frequency_gain": q(peak_db, "dB"), "peak_frequency": q(peak_frequency, "Hz"),
            "resonance": q(other.resonance, "Hz"), "low_frequency_gain": q(other.v_in, "V")}


def analyse(v_in: float = core.V_IN, duty: float = core.DUTY, load: float = core.LOAD, frequency: float = core.FREQUENCY,
            inductance: float = core.INDUCTANCE, capacitance: float = core.CAPACITANCE, esr: float = core.ESR,
            duty_step_size: float = 0.05, simulate: bool = True) -> dict:
    plant = core.Plant(v_in, duty, inductance, capacitance, load, frequency, esr)
    step = core.finite("duty-step", duty_step_size)
    if step == 0.0 or not 0.0 < duty + step < 1.0:
        raise ValueError("duty-step must not be zero and must leave the duty cycle between 0 and 1")
    if not plant.resonance < frequency / 10.0:
        raise ValueError("the resonance of inductor and capacitor must lie at least ten times below the switching frequency: "
                         "an average over one period means nothing otherwise")
    cell = switching_cell.cell(v_in, duty, load, frequency, inductance, capacitance)
    if abs(cell["v_low"] - plant.v_out) > 1e-12 * plant.v_out or abs(cell["current"] - plant.current) > 1e-12 * plant.current:
        raise ValueError("internal check failed: the operating point differs from that of the switching cell")
    frequencies = sorted({share * frequency for share in MODEL_SHARES} | {plant.resonance})
    model_rows = []
    for f in frequencies:
        s = 2j * math.pi * f
        direct, solved, factored = plant.control_to_output(s), state_space_control_to_output(plant, s), plant.factored_control_to_output(s)
        if abs(solved - direct) > 1e-9 * abs(direct) or abs(factored - direct) > 1e-9 * abs(direct):
            raise ValueError("internal check failed: the state equations, the divider and the factored form give different transfer functions")
        model_rows.append({"frequency": q(f, "Hz"), "magnitude": q(core.db(abs(direct)), "dB"), "phase": q(phase_of(direct), "deg"),
                           "gain": q(abs(direct), "V")})
    low = abs(state_space_control_to_output(plant, 2j * math.pi * plant.resonance * 1e-6))
    if abs(low - v_in) > 1e-6 * v_in:
        raise ValueError("internal check failed: the low-frequency gain is not the input voltage")
    skipped = {"executed": False, "skipped": "switched off with --no-simulation"}
    return {
        "model": MODEL,
        "validation_status": "numerical-simulation" if simulate else "analytical-example",
        "inputs": {"v_in": q(v_in, "V"), "duty": q(duty, "1"), "load": q(load, "Ohm"), "frequency": q(frequency, "Hz"),
                   "inductance": q(inductance, "H"), "capacitance": q(capacitance, "F"), "esr": q(esr, "Ohm"),
                   "duty_step": q(step, "1")},
        "operating_point": {"output_voltage": q(plant.v_out, "V"), "load_current": q(plant.current, "A"),
                            "power": q(plant.v_out * plant.current, "W"), "period": q(plant.period, "s")},
        "averaging": {
            "switch_node_average": q(duty * v_in, "V"), "switch_node_high": q(v_in, "V"), "share_of_period_high": q(duty, "1"),
            "inductor_ripple_left_out": q(cell["ripple"], "A"),
            "output_ripple_left_out_estimate": q(cell["ripple"] * esr + cell["capacitor_ripple"], "V"),
            "note": "The estimate of the output ripple adds the ripple across the series resistance and that of the capacitance, "
                    "which do not peak together: an upper bound. The duty-step simulation gives the simulated value.",
        },
        "linearisation": linearisation(plant),
        "corners": corners(plant),
        "transfer_function": "G_vd(s) = V_in (1 + s/w_z) / (1 + s/(Q w_0) + s^2/w_0^2): output voltage per unit of duty cycle",
        "model_rows": model_rows,
        "measured": measured_points(plant) if simulate else skipped,
        "duty_step": duty_step(plant, step) if simulate else skipped,
        "echo": echo(plant) if simulate else skipped,
        "against_load": [load_row(plant, value) for value in LOADS],
        "assumed": ASSUMED,
        "assumptions": list(core.ASSUMED) + ["The duty cycle is set in open loop; the input voltage is constant except in the table of the linearisation."],
        "limitations": list(core.LIMITATIONS) + ["Continuous conduction only; no modulator delay, no loss, no saturation of the inductor."],
    }


@functools.lru_cache(maxsize=None)
def default() -> dict:
    """The result with the default inputs, computed once (for the figures and the tests)."""
    return analyse()


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v-in", type=float, default=core.V_IN, help="input voltage in V (default: %(default)s)")
    parser.add_argument("--duty", type=float, default=core.DUTY, help="duty cycle at the operating point (default: %(default)s)")
    parser.add_argument("--load", type=float, default=core.LOAD, help="load resistance in Ohm (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=core.FREQUENCY, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=core.INDUCTANCE, help="L in H (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=core.CAPACITANCE, help="C in F (default: %(default)s)")
    parser.add_argument("--esr", type=float, default=core.ESR, help="series resistance of the capacitor in Ohm (default: %(default)s)")
    parser.add_argument("--duty-step", type=float, default=0.05, help="step of the duty cycle (default: %(default)s)")
    parser.add_argument("--no-simulation", action="store_true", help="leave out everything that steps the switched circuit in time")
    args = parser.parse_args()
    return analyse(args.v_in, args.duty, args.load, args.frequency, args.inductance, args.capacitance, args.esr, args.duty_step,
                   simulate=not args.no_simulation)


if __name__ == "__main__":
    core.run_cli(main)
