"""Lab - Current-mode control: the inductor current as the inner loop of the 24 V to 12 V converter.

Purpose
    In peak current-mode control a clock turns the upper switch on each period and a comparator turns it off when
    the sensed inductor current reaches the control voltage, less a compensating ramp. This lab simulates that
    cycle by cycle on the switched circuit of labs/power-electronics/control_core.py and answers four questions:
    what a small error of the inductor current does from one period to the next, which ramp makes it die, what
    plant the voltage loop then sees, and what the peak command misses of the average current.

Inputs (SI units)
    --v-in              input voltage, in V (default 24)
    --duty              duty cycle of the operating point; the output voltage is duty times v-in (default 0.5)
    --load              load resistance, in Ohm (default 4.8)
    --frequency         switching frequency, in Hz (default 100e3)
    --inductance        L in H (default 150e-6)
    --capacitance       C in F (default 100e-6)
    --esr               series resistance of the capacitor, in Ohm (default 0.05, assumed)
    --sense-resistance  gain of the current sensing, in V/A (default 0.2, assumed)
    --ramp-share        slope of the compensating ramp as a share of the falling slope of the inductor current
                        (default 0.5, assumed)
    --crossover         crossover frequency wanted of the voltage loop, in Hz (default 10e3)
    --no-measurement    skip the frequency response measured on the switched simulation

Assumptions
    The converter of control_core.py: ideal switches conducting both ways, a lossless inductor, a resistive load.
    An ideal comparator and latch without delay, blanking or minimum on-time; a current sense without noise. The
    sensing gain and the ramp are assumed and describe no product.

Outputs (JSON)
    slopes             rising and falling slope of the inductor current and the compensating ramp
    operating_point    ripple, peak, valley and the control voltage that holds the operating point
    perturbation       the factor by which an error of the inductor current is multiplied per period: from the
                       geometry of the ramps and measured on the simulation
    against_duty_and_ramp   that factor for a list of duty cycles and ramps, both ways
    duty_cases         three duty cycles without a ramp: the error at the start of each period
    ramp_steps         the input fallen to 19 V (duty cycle 12/19) with five ramps: factor, periods until the
                       error is below one hundredth
    plant              control voltage to output: the current-source model, its correction for the ramp, the
                       plant of duty-cycle control for comparison, and points measured on the switched circuit
    compensator        the type 2 for the wanted crossover with its margins
    load_step          load step from the rated current to 1.2 times it (2.5 A to 3 A), for this loop and for the voltage-mode loop
                       of control_core.py
    peak_to_average    what lies between the commanded current and the average current, and how it moves with
                       the input voltage

Validation performed by the script
    The control voltage it computes holds the duty cycle in the simulation. The factor measured on the simulation
    agrees with the geometric one for every row. The gain at zero frequency of the corrected model agrees with
    two simulated steady states, and the average current of the simulation with the commanded one less the gap.
    The lab raises an error where one of these fails. The time stepping is of second order (the circuit by
    control_core.Plant.step, the turn-off instant by a straight line inside a step, the means by the trapezoid
    rule): at 50 steps per period and at 250 the dip of the load step agrees within 0.05 mV and the measured phase
    within 0.01 degree, which tests/test_lab_control_current_mode.py asserts.

Limits
    A model result, not a measurement. The plant model treats the inductor as a current source: it leaves out the
    sampling of the current loop, which turns the phase towards half the switching frequency; the measured
    points show by how much. Limits of the control voltage and wind-up are not treated.

Reproduce
    python labs/power-electronics/control_current_mode.py
    python labs/power-electronics/control_current_mode.py --ramp-share 1.0
    python labs/power-electronics/control_current_mode.py --v-in 19 --duty 0.6316 --ramp-share 0
"""
from __future__ import annotations

import argparse
import cmath
import math
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import control_core as core  # noqa: E402

MODEL = "aipe-academy-current-mode-control-1"
SENSE_RESISTANCE = 0.2   # V/A, assumed
RAMP_SHARE = 0.5         # compensating ramp over the falling slope of the inductor current, assumed
CROSSOVER = 10e3         # Hz
ZERO_SHARE = 0.2         # the zero of the type 2 as a share of the crossover frequency
STEPS = 50               # time steps per switching period
DUTIES = (0.3, 0.4, 0.5, 0.6, 0.7)
RAMPS = (0.0, 0.25, 0.5, 0.75, 1.0)
CASE_DUTIES = (0.4, 0.5)
LOW_INPUT = 19.0 / 24.0  # the input voltage of the unstable case and of the interactive figure, over the rated one: 19 V
PERTURBATION = 0.06      # A, the error of the inductor current the figures start with
PERIODS = 3              # periods the figures follow it for
SMALL = 0.01             # an error counts as gone below this share of its start
MEASURED = (200.0, 1e3, 5e3, 10e3, 20e3, 25e3)  # Hz, each divides the switching frequency
STEP_FACTOR = 1.2        # the load current after the step over the current before it (2.5 A to 3 A)
SETTLE_BAND = 0.005      # V, the band around the output voltage inside which a load step counts as settled
ASSUMED = ["A current-sensing gain of 0.2 V/A and a compensating ramp of half the falling slope of the inductor current: assumed, describing no product.",
           "An ideal comparator and latch: no delay, no blanking time, no minimum on-time, no noise on the sensed current."] + core.ASSUMED
LIMITATIONS = ["A model result: a cycle-by-cycle simulation of ideal elements and a current-source model of the plant, not a measurement.",
               "The current-source model leaves out the sampling of the current loop; the measured points show what that costs towards half the switching frequency.",
               "Limits of the control voltage and integrator wind-up are not treated."]
q = core.q


def slopes(plant: core.Plant) -> tuple[float, float]:
    """Rising and falling slope of the inductor current, in A/s, both counted positive."""
    return (plant.v_in - plant.v_out) / plant.inductance, plant.v_out / plant.inductance


def factor(rising: float, falling: float, ramp: float) -> float:
    """What an error of the inductor current at the start of a period is multiplied by until the next start.

    The switch turns off where the rising current meets the falling threshold: an error e makes that happen
    e / (rising + ramp) earlier. The peak is then higher by ramp times that time and the current falls for that
    much longer, so the error at the end is (ramp - falling) e / (rising + ramp).
    """
    return (ramp - falling) / (rising + ramp) + 0.0


def periods_until_small(a: float, share: float = SMALL) -> int | None:
    """Whole periods until an error multiplied by a each period is below the share of its start; None if it never is."""
    if abs(a) >= 1.0 - 1e-9:
        return None
    count = 1
    while abs(a) ** count >= share:
        count += 1
    return count


def _fixed_duty_period(plant: core.Plant, i_l: float, v_c: float, steps: int) -> tuple[float, float, float]:
    """One period at the plant's duty cycle: the state at its end and the current where the upper switch turns off."""
    h, edge, peak = plant.period / steps, plant.duty * steps, i_l
    for k in range(steps):
        share = min(max(edge - k, 0.0), 1.0)
        if share > 0.0:
            i_l, v_c = plant.step(i_l, v_c, plant.v_in, share * h)
            peak = i_l
        if share < 1.0:
            i_l, v_c = plant.step(i_l, v_c, 0.0, (1.0 - share) * h)
    return i_l, v_c, peak


def periodic_state(plant: core.Plant, steps: int = STEPS) -> dict:
    """The state that repeats each period at the plant's duty cycle, found exactly: one period is an affine map."""
    b = _fixed_duty_period(plant, 0.0, 0.0, steps)[:2]
    c1 = _fixed_duty_period(plant, 1.0, 0.0, steps)[:2]
    c2 = _fixed_duty_period(plant, 0.0, 1.0, steps)[:2]
    a11, a21, a12, a22 = c1[0] - b[0], c1[1] - b[1], c2[0] - b[0], c2[1] - b[1]
    # (I - A) x = b
    m11, m12, m21, m22 = 1.0 - a11, -a12, -a21, 1.0 - a22
    det = m11 * m22 - m12 * m21
    i_l, v_c = (b[0] * m22 - m12 * b[1]) / det, (m11 * b[1] - m21 * b[0]) / det
    end_i, end_v, peak = _fixed_duty_period(plant, i_l, v_c, steps)
    if abs(end_i - i_l) > 1e-9 or abs(end_v - v_c) > 1e-9:
        raise ValueError("internal check failed: the periodic state does not repeat")
    return {"valley": i_l, "capacitor": v_c, "peak": peak}


def run_peak(plant: core.Plant, sense: float, ramp: float, periods: int, level: float = 0.0, start: tuple[float, float] | None = None,
             wave=None, compensator: core.Compensator | None = None, load_at: tuple[int, float] | None = None,
             steps: int = STEPS, samples: bool = False) -> dict:
    """Peak current-mode control, cycle by cycle, on the switched circuit.

    A clock turns the upper switch on at the start of each period. It turns off when the sensed current
    sense * i_L reaches the control voltage less the compensating ramp, that is when i_L reaches
    control / sense - ramp * (time since the clock), with ramp in A/s. The control voltage is the constant
    `level`, or wave(t), or the output of a compensator acting on the error of the output voltage (the voltage
    loop closed, starting from `level`). load_at = (period, resistance) changes the load at the start of a period.
    The instant of turn-off is found inside a time step by a straight line, and the step is split there.
    Returns per period: the current at its start, the share of it the switch was on, the means of output voltage
    and inductor current; with samples=True also every sample of the output voltage and its time.
    """
    h = plant.period / steps
    i_l, v_c = (plant.current, plant.v_out) if start is None else start
    load, control, before = plant.load, level, level
    state = None if compensator is None else compensator.start(level)
    reference = plant.v_out * core.SENSE_GAIN
    out = {"start": [], "on_share": [], "peak": [], "v_out": [], "i_l": [], "control": [], "time": [], "samples": []}
    for period in range(periods):
        if load_at is not None and period == load_at[0]:
            load = load_at[1]
        on, on_time, peak, area_v, area_i = True, plant.period, i_l, 0.0, 0.0
        out["start"].append(i_l)
        v_out = plant.output(i_l, v_c, load)
        for k in range(steps):
            t = k * h
            # The control voltage at the start of the step and, for the threshold, at its end: the test signal is
            # known there, the compensator's output is carried on along its last step (second order in the step).
            if state is not None:
                control = compensator.advance(state, reference - core.SENSE_GAIN * v_out, h)
                ahead, before = 2.0 * control - before, control
            elif wave is not None:
                control, ahead = wave(period * plant.period + t), wave(period * plant.period + t + h)
            else:
                ahead = control
            if samples:
                out["samples"].append((period * plant.period + t, v_out))
            pieces = [(0.0 if not on else plant.v_in, h)]
            if on:
                ahead_i, _ = plant.step(i_l, v_c, plant.v_in, h, load)
                threshold_now, threshold_ahead = control / sense - ramp * t, ahead / sense - ramp * (t + h)
                if ahead_i >= threshold_ahead:
                    closing = (ahead_i - i_l) - (threshold_ahead - threshold_now)
                    share = min(max((threshold_now - i_l) / closing, 0.0), 1.0) if closing > 0.0 else 0.0
                    pieces = [(plant.v_in, share * h), (0.0, (1.0 - share) * h)]
                    on, on_time = False, t + share * h
            for index, (v_switch, dt) in enumerate(pieces):
                if dt > 0.0:
                    was_i, was_v = i_l, v_out
                    i_l, v_c = plant.step(i_l, v_c, v_switch, dt, load)
                    v_out = plant.output(i_l, v_c, load)
                    area_v += 0.5 * dt * (was_v + v_out)  # means over the period by the trapezoid rule, piece by piece
                    area_i += 0.5 * dt * (was_i + i_l)
                if len(pieces) == 2 and index == 0:
                    peak = i_l
        out["on_share"].append(on_time / plant.period)
        out["peak"].append(peak if not on else i_l)
        out["v_out"].append(area_v / plant.period)
        out["i_l"].append(area_i / plant.period)
        out["control"].append(control)
        out["time"].append((period + 1) * plant.period)
    out["end"] = (i_l, v_c)
    return out


def control_level(plant: core.Plant, sense: float, ramp: float, orbit: dict) -> float:
    """The control voltage that turns the switch off at the duty cycle of the operating point, in V."""
    return sense * (orbit["peak"] + ramp * plant.duty * plant.period)


def follow(plant: core.Plant, sense: float, ramp: float, error: float = PERTURBATION, periods: int = PERIODS, steps: int = STEPS) -> dict:
    """The steady waveform and the one that starts with an error of the inductor current, period by period."""
    orbit = periodic_state(plant, steps)
    level = control_level(plant, sense, ramp, orbit)
    start = (orbit["valley"], orbit["capacitor"])
    steady = run_peak(plant, sense, ramp, periods, level, start, steps=steps)
    moved = run_peak(plant, sense, ramp, periods, level, (start[0] + error, start[1]), steps=steps)
    if abs(steady["on_share"][0] - plant.duty) > 1e-6:
        raise ValueError("internal check failed: the control voltage does not hold the duty cycle")
    errors = [b - a for a, b in zip(steady["start"] + [steady["end"][0]], moved["start"] + [moved["end"][0]])]

    def vertices(run: dict) -> list[tuple[float, float]]:
        """The corners of the current: start of each period, turn-off, end (time in periods)."""
        points = []
        for k in range(periods):
            points += [(float(k), run["start"][k]), (k + run["on_share"][k], run["peak"][k])]
        return points + [(float(periods), run["end"][0])]

    return {"level": level, "orbit": orbit, "errors": errors, "ratio": errors[1] / errors[0],
            "steady": vertices(steady), "moved": vertices(moved), "on_share": moved["on_share"]}


def measured_factor(plant: core.Plant, sense: float, ramp: float, steps: int = STEPS) -> float:
    """The ratio of the error after one period to a small error injected at the start, on the simulation."""
    return follow(plant, sense, ramp, 1e-3, 1, steps)["ratio"]


def at_duty(plant: core.Plant, duty: float) -> core.Plant:
    """The same converter and output voltage, fed from the input voltage that asks for this duty cycle."""
    return replace(plant, v_in=plant.v_out / duty, duty=duty)


# ---- the plant the voltage loop sees
def ramp_conductance(plant: core.Plant, ramp: float) -> float:
    """What the peak command loses per volt of output voltage, in A/V: the current source's own conductance.

    Average current = control / sense - ramp d T - (v_in - v) d T / (2 L), and at low frequency d = v / v_in.
    Its slope against v, sign reversed, is ramp T / v_in + (1 - 2 D) T / (2 L).
    """
    return ramp * plant.period / plant.v_in + (1.0 - 2.0 * plant.duty) * plant.period / (2.0 * plant.inductance)


def current_source_plant(plant: core.Plant, sense: float, ramp: float | None = None):
    """Control voltage to output voltage, in V/V: a current source of 1/sense into capacitor and load.

    With ramp=None the source is ideal; with a ramp (A/s) it has the conductance of ramp_conductance beside it.
    """
    g = 0.0 if ramp is None else ramp_conductance(plant, ramp)
    return lambda s: (1.0 / sense) / (1.0 / plant.load_branch(s) + g)


def duty_control_plant(plant: core.Plant, ramp_peak: float = core.V_RAMP):
    """Control voltage to output voltage of duty-cycle control, in V/V: the modulator and the filter."""
    return lambda s: plant.control_to_output(s) / ramp_peak


def measure_point(plant: core.Plant, sense: float, ramp: float, level: float, start: tuple[float, float], frequency: float,
                  amplitude: float = 0.005, steps: int = STEPS) -> complex:
    """One point of control voltage to output voltage, measured on the switched simulation with the voltage loop open."""
    ratio = plant.frequency / core.positive("frequency", frequency)
    if abs(ratio - round(ratio)) > 1e-9 or ratio < 4.0:
        raise ValueError("the test frequency must divide the switching frequency at least four times")
    per, w = int(round(ratio)), 2.0 * math.pi * frequency
    # The slowest thing to die out is the pole of capacitor and load: wait several of its time constants.
    wait = 8.0 * (plant.load + plant.esr) * plant.capacitance
    settle, measure = max(2, math.ceil(wait * frequency)), 2
    run = run_peak(plant, sense, ramp, (settle + measure) * per, level, start, wave=lambda t: level + amplitude * math.sin(w * t),
                   steps=steps, samples=True)
    kept = run["samples"][settle * per * steps:]
    real = sum(v * math.sin(w * t) for t, v in kept)
    imag = sum(v * math.cos(w * t) for t, v in kept)
    return complex(2.0 * real / len(kept), 2.0 * imag / len(kept)) / amplitude


def design_type2(plant_function, crossover: float, pole: float, zero_share: float = ZERO_SHARE) -> core.Compensator:
    """Integrator, one zero at a share of the crossover frequency, one pole on the zero of the capacitor branch."""
    shape = core.Compensator(1.0, (zero_share * crossover,), (pole,))
    s = 2j * math.pi * crossover
    return shape.scaled(1.0 / abs(shape(s) * plant_function(s)))


def step_metrics(time: list[float], v_out: list[float], at: float, nominal: float, band: float = SETTLE_BAND) -> dict:
    """Largest deviation of the per-period means after a step at time `at`, when it occurs, and the recovery time:
    the end of the first period from which the mean stays inside the band."""
    after = [(t - at, value - nominal) for t, value in zip(time, v_out) if t > at + 1e-12]
    worst = min(after, key=lambda row: row[1])
    outside = [k for k, (_, dv) in enumerate(after) if abs(dv) > band]
    recovery = 0.0 if not outside else after[min(outside[-1] + 1, len(after) - 1)][0]
    return {"largest_deviation": q(worst[1], "V"), "time_of_largest_deviation": q(worst[0], "s"),
            "settling_time": q(recovery, "s"), "final_deviation": q(after[-1][1], "V")}


def load_step(plant: core.Plant, sense: float, ramp: float, compensator: core.Compensator, level: float, start: tuple[float, float],
              before: int = 150, after: int = 150) -> dict:
    """Load step to 1.2 times the current, with this loop and with the voltage-mode loop of control_core."""
    at, heavy = before * plant.period, plant.load / STEP_FACTOR
    current = run_peak(plant, sense, ramp, before + after, level, start, compensator=compensator, load_at=(before, heavy))
    type3 = core.design_type3(plant, CROSSOVER)
    voltage = core.simulate(plant, type3, (before + after) * plant.period, (core.Event(at, "load", heavy),))
    return {"from_current": q(plant.current, "A"), "to_current": q(plant.v_out / heavy, "A"), "at": q(at, "s"),
            "band": q(SETTLE_BAND, "V"),
            "current_mode": {**step_metrics(current["time"], current["v_out"], at, plant.v_out),
                             "trace": {"time": current["time"], "v_out": current["v_out"], "i_l": current["i_l"]}},
            "voltage_mode": {**step_metrics(voltage.time, voltage.v_out, at, plant.v_out), "compensator": "control_core.design_type3 at the same crossover",
                             "trace": {"time": voltage.time, "v_out": voltage.v_out, "i_l": voltage.i_l}}}


def gap(plant: core.Plant, ramp: float) -> dict:
    """What lies between the commanded current control / sense and the average inductor current, in A."""
    rising, _ = slopes(plant)
    by_ramp, by_ripple = ramp * plant.duty * plant.period, rising * plant.duty * plant.period / 2.0
    return {"ramp": by_ramp, "half_ripple": by_ripple, "total": by_ramp + by_ripple}


def analyse(v_in: float = core.V_IN, duty: float = core.DUTY, load: float = core.LOAD, frequency: float = core.FREQUENCY,
            inductance: float = core.INDUCTANCE, capacitance: float = core.CAPACITANCE, esr: float = core.ESR,
            sense_resistance: float = SENSE_RESISTANCE, ramp_share: float = RAMP_SHARE, crossover: float = CROSSOVER,
            measure: bool = True) -> dict:
    plant = core.Plant(v_in=v_in, duty=duty, inductance=inductance, capacitance=capacitance, load=load, frequency=frequency, esr=esr)
    sense = core.positive("sense-resistance", sense_resistance)
    if core.finite("ramp-share", ramp_share) < 0.0 or ramp_share > 4.0:
        raise ValueError("ramp-share must lie between 0 and 4")
    if not 0.0 < core.positive("crossover", crossover) <= frequency / 5.0:
        raise ValueError("crossover must not exceed a fifth of the switching frequency")
    if esr <= 0.0:
        raise ValueError("esr must be positive: the type 2 of this lab places its pole on the zero of the capacitor branch")
    rising, falling = slopes(plant)
    ramp = ramp_share * falling
    a = factor(rising, falling, ramp)
    stable = abs(a) < 1.0 - 1e-9
    point = follow(plant, sense, ramp, 1e-3, 1)
    orbit, level = point["orbit"], point["level"]
    start = (orbit["valley"], orbit["capacitor"])
    ripple = orbit["peak"] - orbit["valley"]
    if abs(point["ratio"] - a) > 0.01:
        raise ValueError("internal check failed: the simulated factor differs from the geometric one")

    # ---- the factor for a list of duty cycles and ramps
    table = []
    for d in DUTIES:
        other = at_duty(plant, d)
        up, down = slopes(other)
        for share in RAMPS:
            formula, simulated = factor(up, down, share * down), measured_factor(other, sense, share * down)
            if abs(formula - simulated) > 0.01:
                raise ValueError(f"internal check failed: at duty {d} and ramp share {share} the simulation gives {simulated}, the geometry {formula}")
            table.append({"duty": q(d, "1"), "v_in": q(other.v_in, "V"), "ramp_share": q(share, "1"), "factor": q(formula, "1"),
                          "factor_simulated": q(simulated, "1"), "verdict": verdict(formula)})

    def case(other: core.Plant, share: float) -> dict:
        up, down = slopes(other)
        formula = factor(up, down, share * down)
        run = follow(other, sense, share * down)
        count = periods_until_small(formula)
        return {"duty": q(other.duty, "1"), "v_in": q(other.v_in, "V"), "ramp_share": q(share, "1"), "ramp": q(share * down, "A/s"),
                "rising_slope": q(up, "A/s"), "falling_slope": q(down, "A/s"),
                "factor": q(formula, "1"), "factor_simulated": q(measured_factor(other, sense, share * down), "1"),
                "verdict": verdict(formula), "periods_until_small": count,
                "errors": [q(e, "A") for e in run["errors"]], "control_current": q(run["level"] / sense, "A"),
                "steady": run["steady"], "moved": run["moved"]}

    low = at_duty(plant, min(plant.duty / LOW_INPUT, 0.95))  # the same output from the lower input voltage
    duty_cases = [case(at_duty(plant, d), 0.0) for d in CASE_DUTIES] + [case(low, 0.0)]
    ramp_steps = [case(low, share) for share in RAMPS]

    # ---- the plant
    simple, corrected, by_duty = current_source_plant(plant, sense), current_source_plant(plant, sense, ramp), duty_control_plant(plant)
    conductance = ramp_conductance(plant, ramp)
    resistance = 1.0 / (1.0 / plant.load + conductance)
    s_cross = 2j * math.pi * crossover
    plant_block = {
        "current_source": {"dc_gain": q(plant.load / sense, "V/V"), "dc_gain_db": q(core.db(plant.load / sense), "dB"),
                           "pole": q(1.0 / (2.0 * math.pi * (plant.load + plant.esr) * plant.capacitance), "Hz"),
                           "esr_zero": q(plant.esr_zero, "Hz"),
                           "phase_at_crossover": q(math.degrees(cmath.phase(simple(s_cross))), "deg")},
        "with_ramp": {"source_conductance": q(conductance, "S"), "dc_gain": q(resistance / sense, "V/V"),
                      "dc_gain_db": q(core.db(resistance / sense), "dB"),
                      "pole": q(1.0 / (2.0 * math.pi * (resistance + plant.esr) * plant.capacitance), "Hz"),
                      "phase_at_crossover": q(math.degrees(cmath.phase(corrected(s_cross))), "deg"),
                      "gain_at_crossover_db": q(core.db(abs(corrected(s_cross))), "dB")},
        "duty_cycle_control": {"dc_gain": q(plant.v_in / core.V_RAMP, "V/V"), "dc_gain_db": q(core.db(plant.v_in / core.V_RAMP), "dB"),
                               "resonance": q(plant.resonance, "Hz"), "quality": q(plant.quality, "1"),
                               "phase_at_crossover": q(math.degrees(cmath.phase(by_duty(s_cross))), "deg")},
    }
    compensator = design_type2(corrected, crossover, plant.esr_zero)
    found = core.margins(lambda s: compensator(s) * corrected(s) * core.SENSE_GAIN)
    design = {"kind": compensator.kind, "integrator": q(compensator.integrator, "Hz"), "zero": q(compensator.zeros[0], "Hz"),
              "pole": q(compensator.poles[0], "Hz"), "crossover": q(found["crossover"], "Hz"), "phase_margin": q(found["phase_margin"], "deg"),
              "gain_margin_db": None if found["gain_margin_db"] is None else q(found["gain_margin_db"], "dB"),
              "gain_margin_note": "the phase of the model does not reach minus 180 degrees below half the switching frequency" if found["gain_margin_db"] is None else "",
              "phase_boost_at_crossover": q(compensator.phase_boost(crossover), "deg")}

    gap_now = gap(plant, ramp)
    peak_to_average = {
        "commanded_current": q(level / sense, "A"), "taken_by_the_ramp": q(gap_now["ramp"], "A"), "half_ripple": q(gap_now["half_ripple"], "A"),
        "gap": q(gap_now["total"], "A"), "average_current": q(level / sense - gap_now["total"], "A"),
        "half_ripple_share_of_average": q(gap_now["half_ripple"] / plant.current, "1"),
        "against_input_voltage": [{"v_in": q(v, "V"), "duty": q(plant.v_out / v, "1"), **{k: q(x, "A") for k, x in gap(at_duty(plant, plant.v_out / v), ramp).items()}}
                                  for v in [plant.v_out * (1.2 + 0.1 * k) for k in range(19)]],
        "average_current_mode": "An error amplifier compares the averaged sensed current with the control voltage, so the gap is zero at every input voltage; "
                                "the price is a second compensator.",
    }

    skipped = {"executed": False, "skipped": "the current loop is not stable at this duty cycle and ramp: there is no steady state to measure around"}
    if stable:
        steady = run_peak(plant, sense, ramp, 3, level, start)
        if abs(steady["i_l"][-1] - (level / sense - gap_now["total"])) > 2e-3 * plant.current:
            raise ValueError("internal check failed: the simulated average current is not the commanded one less the gap")
        peak_to_average["average_current_simulated"] = q(steady["i_l"][-1], "A")
        # Gain at zero frequency from two steady states, a little above and a little below the operating point.
        settle = math.ceil(12.0 * (plant.load + plant.esr) * plant.capacitance * plant.frequency)
        delta = 0.005
        high = run_peak(plant, sense, ramp, settle, level + delta, start)["v_out"][-1]
        low = run_peak(plant, sense, ramp, settle, level - delta, start)["v_out"][-1]
        simulated_gain = (high - low) / (2.0 * delta)
        if abs(simulated_gain / (resistance / sense) - 1.0) > 0.01:
            raise ValueError("internal check failed: the gain at zero frequency of the model differs from the simulated one")
        plant_block["with_ramp"]["dc_gain_simulated"] = q(simulated_gain, "V/V")
        if measure:
            rows = []
            for f in MEASURED:
                if f > plant.frequency / 4.0 or abs(plant.frequency / f - round(plant.frequency / f)) > 1e-9:
                    continue
                s = 2j * math.pi * f
                value, model, ideal = measure_point(plant, sense, ramp, level, start, f), corrected(s), simple(s)
                rows.append({"frequency": q(f, "Hz"), "measured_db": q(core.db(abs(value)), "dB"), "measured_phase": q(math.degrees(cmath.phase(value)), "deg"),
                             "model_db": q(core.db(abs(model)), "dB"), "model_phase": q(math.degrees(cmath.phase(model)), "deg"),
                             "current_source_db": q(core.db(abs(ideal)), "dB"), "current_source_phase": q(math.degrees(cmath.phase(ideal)), "deg"),
                             "phase_difference": q(math.degrees(cmath.phase(value / model)), "deg")})
            measurement = {"executed": True, "method": "the control voltage is wobbled by a sine on the switched simulation with the voltage loop open; "
                                                       "the output is correlated with it over whole periods", "points": rows}
            if abs(crossover - CROSSOVER) < 1e-9 and any(row["frequency"]["value"] == crossover for row in rows):
                value = measure_point(plant, sense, ramp, level, start, crossover) * compensator(s_cross) * core.SENSE_GAIN
                design["loop_gain_measured_at_crossover_db"] = q(core.db(abs(value)), "dB")
                design["phase_margin_from_measured_point"] = q(180.0 + math.degrees(cmath.phase(value)), "deg")
        else:
            measurement = {"executed": False, "skipped": "switched off with --no-measurement"}
        step = {"executed": True, **load_step(plant, sense, ramp, compensator, level, start)}
    else:
        measurement, step = skipped, skipped

    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"v_in": q(plant.v_in, "V"), "duty": q(plant.duty, "1"), "load": q(plant.load, "Ohm"), "frequency": q(plant.frequency, "Hz"),
                   "inductance": q(plant.inductance, "H"), "capacitance": q(plant.capacitance, "F"), "esr": q(plant.esr, "Ohm"),
                   "sense_resistance": q(sense, "V/A"), "ramp_share": q(ramp_share, "1"), "crossover": q(crossover, "Hz")},
        "slopes": {"rising": q(rising, "A/s"), "falling": q(falling, "A/s"), "compensating_ramp": q(ramp, "A/s"),
                   "compensating_ramp_at_the_comparator": q(ramp * sense, "V/s"),
                   "ramp_over_one_period": q(ramp * sense * plant.period, "V")},
        "operating_point": {"output_voltage": q(plant.v_out, "V"), "current": q(plant.current, "A"), "ripple": q(ripple, "A"),
                            "peak": q(orbit["peak"], "A"), "valley": q(orbit["valley"], "A"), "control_voltage": q(level, "V"),
                            "control_voltage_without_ramp": q(sense * orbit["peak"], "V"), "sensed_peak": q(sense * orbit["peak"], "V"),
                            "sensed_valley": q(sense * orbit["valley"], "V")},
        "perturbation": {"factor": q(a, "1"), "factor_simulated": q(point["ratio"], "1"), "verdict": verdict(a),
                         "periods_until_small": periods_until_small(a), "small_means_share_of_start": q(SMALL, "1"),
                         "least_ramp_share_at_this_duty": q(max(0.0, (falling - rising) / (2.0 * falling)), "1"),
                         "ramp_share_enough_at_every_duty": q(0.5, "1"), "ramp_share_that_ends_it_in_one_period": q(1.0, "1"),
                         "factor_without_ramp": q(factor(rising, falling, 0.0), "1"),
                         "factor_without_ramp_simulated": q(measured_factor(plant, sense, 0.0), "1")},
        "against_duty_and_ramp": table,
        "duty_cases": duty_cases,
        "ramp_steps": ramp_steps,
        "plant": {**plant_block, "measurement": measurement},
        "compensator": design,
        "load_step": step,
        "peak_to_average": peak_to_average,
        "assumptions": ASSUMED,
        "limitations": LIMITATIONS,
    }


def verdict(a: float) -> str:
    if abs(a) < 1.0 - 1e-9:
        return "dies out"
    return "boundary" if abs(a) <= 1.0 + 1e-9 else "grows"


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v-in", type=float, default=core.V_IN, help="input voltage in V (default: %(default)s)")
    parser.add_argument("--duty", type=float, default=core.DUTY, help="duty cycle of the operating point (default: %(default)s)")
    parser.add_argument("--load", type=float, default=core.LOAD, help="load resistance in Ohm (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=core.FREQUENCY, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=core.INDUCTANCE, help="L in H (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=core.CAPACITANCE, help="C in F (default: %(default)s)")
    parser.add_argument("--esr", type=float, default=core.ESR, help="series resistance of the capacitor in Ohm (default: %(default)s)")
    parser.add_argument("--sense-resistance", type=float, default=SENSE_RESISTANCE, help="current-sensing gain in V/A (default: %(default)s)")
    parser.add_argument("--ramp-share", type=float, default=RAMP_SHARE, help="compensating ramp over the falling slope (default: %(default)s)")
    parser.add_argument("--crossover", type=float, default=CROSSOVER, help="crossover frequency in Hz (default: %(default)s)")
    parser.add_argument("--no-measurement", action="store_true", help="skip the measured frequency response")
    args = parser.parse_args()
    return analyse(args.v_in, args.duty, args.load, args.frequency, args.inductance, args.capacitance, args.esr,
                   args.sense_resistance, args.ramp_share, args.crossover, measure=not args.no_measurement)


if __name__ == "__main__":
    core.run_cli(main)
