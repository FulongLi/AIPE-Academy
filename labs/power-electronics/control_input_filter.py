"""Lab - Input filter and control loop: what an L-C filter at the input does to the voltage loop of the 24 V to 12 V converter.

Purpose
    Show that the regulated converter looks like a negative resistance at its input, compute its input impedance
    with the loop open and closed, put an L-C filter between source and converter, and compute what the filter's
    output impedance does to the loop gain: without damping and with a series R-C branch across the filter
    capacitor. Check the result in time with a load step and with a small sine added to the input voltage.

Inputs (SI units)
    --filter-inductance     series inductance of the filter, in H (default 47e-6)
    --filter-capacitance    shunt capacitance of the filter, in F (default 22e-6)
    --filter-esr            series resistance of that capacitor, in Ohm (default 0.01), the only loss of the bare filter
    --damping-capacitance   capacitance of the damping branch, in F (default 100e-6)
    --damping-resistance    resistance of the damping branch, in Ohm (default 0.8)
    --no-simulation         do not run the time simulations

    The converter and its loop are those of labs/power-electronics/control_core.py and are not inputs: 24 V in,
    duty cycle 0.5, 150 uH, 100 uF, 4.8 Ohm, 100 kHz, a capacitor series resistance of 0.05 Ohm, a modulator ramp
    of 2 V, a sensing gain of one, and the type-3 compensator of control_core.design_type3 for a crossover at
    10 kHz. Every filter value is assumed and describes no product.

Assumptions
    Ideal switches conducting both ways, lossless inductors, a resistive load, an ideal voltage source in front of
    the filter. The filter is one L-C section; its capacitor's series resistance is its only loss. The damping
    branch is an ideal resistor in series with an ideal capacitor across the filter capacitor.

Outputs (JSON)
    input_port        the constant-power curve at the operating point and its slope, the negative resistance
    converter         the two input impedances of the converter (constant duty cycle; output held perfectly) and
                      the closed-loop input impedance at a few frequencies, with the loop gain there
    filter            corner frequency, characteristic resistance, the peak of the output impedance without and
                      with damping, and the converter's impedances at those peaks
    loop_gain         the factor by which the filter changes the loop gain, checked against a direct solution of
                      the averaged circuit with the filter in it; crossover, phase margin and the number of
                      right-half-plane roots of the closed loop for no filter, the bare filter and the damped one
    input_impedance_check   the closed-loop input impedance measured in time (a sine on the input voltage) on
                      the averaged circuit and on the switched one, against the formula
    load_step         the three cases answering a load step: dip and recovery, or the growth of the oscillation
    against_damping   the rows of the interactive figure: one per damping resistance

Validation performed by the script
    The operating point equals that of labs/power-electronics/switching_cell.py. The slope of the constant-power
    curve equals the impedance with the output held perfectly. The loop gain computed with the correction factor
    equals the loop gain solved directly from the averaged circuit with the filter in it, and the closed-loop
    input admittance equals the one solved directly. One plus the loop gain with the filter factors into the
    same without filter and the filter loaded by the closed-loop input admittance. The number of unstable roots
    counted from the frequency response agrees with what the time simulation does. The growth rate of the
    oscillation in time agrees with the unstable root. The input impedance measured on the averaged circuit
    agrees with the formula at every test frequency, and the one measured on the switched circuit up to a fiftieth
    of the switching frequency; above that the switched circuit is reported, not checked.
    Without a filter the time stepping is that of control_core.simulate, step for step; tests/ asserts that the
    printed dips do not move when the time step is made finer (they are extrapolated to a step of zero).

Limits
    A model result, not a measurement: an averaged small-signal model and a time-stepping simulation of ideal
    elements. The averaged model holds well below half the switching frequency only. The filter is not sized for
    any attenuation here, and no emission limit is checked. No AIPE tool and no circuit solver is used.

Reproduce
    python labs/power-electronics/control_input_filter.py
    python labs/power-electronics/control_input_filter.py --damping-resistance 0.2
    python labs/power-electronics/control_input_filter.py --filter-capacitance 220e-6
"""
from __future__ import annotations

import argparse
import cmath
import functools
import math
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import control_core as cc  # noqa: E402
import switching_cell  # noqa: E402

q = cc.q
PLANT = cc.Plant()
CROSSOVER = 10e3           # Hz, the crossover of the voltage-mode lesson
COMPENSATOR = cc.design_type3(PLANT, CROSSOVER)
FILTER_INDUCTANCE = 47e-6  # H, assumed
FILTER_CAPACITANCE = 22e-6 # F, assumed
FILTER_ESR = 0.01          # Ohm, assumed
DAMPING_CAPACITANCE = 100e-6  # F, assumed
DAMPING_RESISTANCE = 0.8   # Ohm, assumed
DAMPING_STEPS = (0.1, 0.2, 0.4, 0.8, 1.5, 3.0, 10.0, 30.0, 100.0, 300.0)  # Ohm, the steps of the interactive figure
STEP_LOAD = 4.0            # Ohm after the load step: 2.5 A becomes 3 A, as in the voltage-mode lesson
BAND = 5e-3                # V around the reference, for the recovery time
SETTLE = 1.5e-3            # s a switched circuit runs before the step
AFTER = 3e-3               # s simulated after the step
INJECT = (500.0, 2e3, 20e3)  # Hz, the frequencies of the sine on the input voltage
INJECT_AMPLITUDE = 0.5     # V
AVERAGING_HOLDS = 0.02     # share of the switching frequency up to which the switched circuit is checked against the formula
STEPS = 100                # time steps per switching period for the sine on the input voltage
STEP_STEPS = 200           # and for the load step, as control_core.simulate takes them
LOW, HIGH = 100.0, PLANT.frequency / 2.0  # Hz, the band the impedances are compared in
ASSUMED = cc.ASSUMED + [
    "Input filter of 47 uH and 22 uF, the capacitor with a series resistance of 0.01 Ohm; damping branch of 100 uF in series with 0.8 Ohm: "
    "all assumed, describing no product and sized for no attenuation.",
    "An ideal voltage source in front of the filter; a lossless filter inductor.",
    "Load step from 4.8 Ohm to 4.0 Ohm (2.5 A to 3 A), recovery band of 5 mV and a test sine of 0.5 V on the input voltage: assumed.",
]


@dataclass(frozen=True)
class Filter:
    """One L-C section between source and converter, with an optional series R-C damping branch across the capacitor."""
    inductance: float = FILTER_INDUCTANCE
    capacitance: float = FILTER_CAPACITANCE
    esr: float = FILTER_ESR
    damping_capacitance: float | None = None
    damping_resistance: float | None = None

    def __post_init__(self):
        cc.positive("filter-inductance", self.inductance)
        cc.positive("filter-capacitance", self.capacitance)
        if cc.finite("filter-esr", self.esr) < 0.0:
            raise ValueError("filter-esr must not be negative")
        if (self.damping_capacitance is None) != (self.damping_resistance is None):
            raise ValueError("a damping branch has a capacitance and a resistance, or neither")
        if self.damped:
            cc.positive("damping-capacitance", self.damping_capacitance)
            cc.positive("damping-resistance", self.damping_resistance)
        elif self.esr == 0.0:
            raise ValueError("a filter without damping branch needs a filter-esr above zero: without any loss its impedance peak is infinite")

    @property
    def damped(self) -> bool:
        return self.damping_capacitance is not None

    @property
    def corner(self) -> float:
        """Resonance of the inductance with the filter capacitance alone, in Hz."""
        return 1.0 / (2.0 * math.pi * math.sqrt(self.inductance * self.capacitance))

    @property
    def characteristic_resistance(self) -> float:
        return math.sqrt(self.inductance / self.capacitance)

    def shunt_admittance(self, s: complex) -> complex:
        """Everything from the converter's input node to the return: the capacitor and the damping branch."""
        y = 1.0 / (self.esr + 1.0 / (s * self.capacitance))
        if self.damped:
            y += 1.0 / (self.damping_resistance + 1.0 / (s * self.damping_capacitance))
        return y

    def output_impedance(self, s: complex) -> complex:
        """What the converter sees looking back into the filter with the source shorted, in Ohm."""
        return 1.0 / (1.0 / (s * self.inductance) + self.shunt_admittance(s))

    def with_damping(self, capacitance: float, resistance: float) -> "Filter":
        return Filter(self.inductance, self.capacitance, self.esr, capacitance, resistance)

    def bare(self) -> "Filter":
        return Filter(self.inductance, self.capacitance, self.esr)


BARE = Filter()
DAMPED = BARE.with_damping(DAMPING_CAPACITANCE, DAMPING_RESISTANCE)


# ---- the converter's input port
def regulated_impedance(plant: cc.Plant = PLANT) -> float:
    """Input impedance with the output held perfectly, in Ohm: the slope of the constant-power curve."""
    return -plant.load / plant.duty ** 2


def gain_to_duty(compensator: cc.Compensator, s: complex) -> complex:
    """Duty cycle per volt of output error: sensing, compensator and modulator."""
    return cc.SENSE_GAIN * compensator(s) / cc.V_RAMP


def closed_loop_input_admittance(s: complex, plant: cc.Plant = PLANT, compensator: cc.Compensator = COMPENSATOR) -> complex:
    """Input admittance with the loop closed, in S: the two admittances weighted by the loop gain."""
    loop = cc.loop_gain(plant, compensator, s)
    return 1.0 / (plant.input_impedance(s) * (1.0 + loop)) + loop / (regulated_impedance(plant) * (1.0 + loop))


def correction(s: complex, source: Filter, plant: cc.Plant = PLANT) -> complex:
    """Factor by which a source impedance changes the control-to-output response, and with it the loop gain."""
    z = source.output_impedance(s)
    return (1.0 + z / regulated_impedance(plant)) / (1.0 + z / plant.input_impedance(s))


def loop_gain(s: complex, source: Filter | None = None, plant: cc.Plant = PLANT, compensator: cc.Compensator = COMPENSATOR) -> complex:
    loop = cc.loop_gain(plant, compensator, s)
    return loop if source is None else loop * correction(s, source, plant)


# ---- the averaged circuit solved directly, as a check that owes nothing to the formulas above
def solve(matrix: list[list[complex]], right: list[complex]) -> list[complex]:
    """Gaussian elimination with partial pivoting."""
    n = len(right)
    rows = [list(row) + [value] for row, value in zip(matrix, right)]
    for k in range(n):
        pivot = max(range(k, n), key=lambda r: abs(rows[r][k]))
        if abs(rows[pivot][k]) == 0.0:
            raise ValueError("internal check failed: the averaged circuit has no unique solution")
        rows[k], rows[pivot] = rows[pivot], rows[k]
        for r in range(k + 1, n):
            factor = rows[r][k] / rows[k][k]
            for c in range(k, n + 1):
                rows[r][c] -= factor * rows[k][c]
    out = [0j] * n
    for k in reversed(range(n)):
        out[k] = (rows[k][n] - sum(rows[k][c] * out[c] for c in range(k + 1, n))) / rows[k][k]
    return out


def direct(s: complex, source: Filter | None, duty_wobble: complex = 0.0, feedback: complex = 0.0, input_wobble: complex = 0.0,
           plant: cc.Plant = PLANT) -> dict:
    """Small-signal solution of the averaged circuit: unknowns are the converter's input voltage, its input current,
    the inductor current, the output voltage and the duty cycle.

    duty_wobble is a wobble added to the duty cycle, feedback the duty cycle per volt of output error (zero: open
    loop), input_wobble a wobble of the source voltage (or of the input voltage itself without a filter)."""
    d, v, i = plant.duty, plant.v_in, plant.current
    y_load = 1.0 / plant.load + 1.0 / (plant.esr + 1.0 / (s * plant.capacitance))
    # unknowns: v_g, i_g, i_l, v_o, duty
    if source is None:
        first, first_right = [1.0, 0.0, 0.0, 0.0, 0.0], input_wobble                     # v_g is the source
    else:  # node at the converter's input: (source - v_g)/(sL) = v_g Y_shunt + i_g
        first = [1.0 / (s * source.inductance) + source.shunt_admittance(s), 1.0, 0.0, 0.0, 0.0]
        first_right = input_wobble / (s * source.inductance)
    matrix = [
        first,
        [0.0, 1.0, -d, 0.0, -i],                      # i_g = D i_l + I duty
        [-d, 0.0, s * plant.inductance, 1.0, -v],     # s L i_l = D v_g + V duty - v_o
        [0.0, 0.0, -1.0, y_load, 0.0],                # i_l = v_o Y_load
        [0.0, 0.0, 0.0, feedback, 1.0],               # duty = wobble - feedback v_o
    ]
    v_g, i_g, i_l, v_o, duty = solve(matrix, [first_right, 0.0, 0.0, 0.0, duty_wobble])
    return {"v_g": v_g, "i_g": i_g, "i_l": i_l, "v_o": v_o, "duty": duty}


def direct_loop_gain(s: complex, source: Filter | None, plant: cc.Plant = PLANT, compensator: cc.Compensator = COMPENSATOR) -> complex:
    """Loop gain from the circuit with the filter in it: output voltage per unit of duty cycle, times the rest of the loop."""
    return direct(s, source, duty_wobble=1.0, plant=plant)["v_o"] * gain_to_duty(compensator, s)


def direct_input_admittance(s: complex, plant: cc.Plant = PLANT, compensator: cc.Compensator = COMPENSATOR) -> complex:
    found = direct(s, None, feedback=gain_to_duty(compensator, s), input_wobble=1.0, plant=plant)
    return found["i_g"] / found["v_g"]


# ---- reading curves
def peak(function, start: float = LOW, stop: float = HIGH, per_decade: int = 200) -> tuple[float, float]:
    """Largest value of a positive function of frequency and where it lies; refined around the best grid point."""
    grid = cc.log_frequencies(start, stop, per_decade)
    values = [function(f) for f in grid]
    k = max(range(len(grid)), key=values.__getitem__)
    low, high = grid[max(k - 1, 0)], grid[min(k + 1, len(grid) - 1)]
    for _ in range(60):  # ternary search on the logarithm of frequency
        a, b = low * (high / low) ** (1.0 / 3.0), low * (high / low) ** (2.0 / 3.0)
        if function(a) < function(b):
            low = a
        else:
            high = b
    best = math.sqrt(low * high)
    return function(best), best


def impedance_peak(source: Filter) -> tuple[float, float]:
    return peak(lambda f: abs(source.output_impedance(2j * math.pi * f)))


def largest_change(source: Filter, plant: cc.Plant = PLANT) -> tuple[float, float]:
    """Largest change of the loop gain's magnitude the filter causes between 100 Hz and half the switching frequency, in dB,
    with its sign (positive: the loop gain is raised there; negative: lowered), and the frequency at which it lies."""
    _, where = peak(lambda f: abs(cc.db(abs(correction(2j * math.pi * f, source, plant)))))
    return cc.db(abs(correction(2j * math.pi * where, source, plant))), where


def unstable_roots(function) -> int:
    """Number of right-half-plane roots of 1 + T(s) for a loop gain T(s) that has one pole at the origin and all others
    in the left half plane: counted from the turning of 1 + T(j w) between very low and very high frequency.

    For a stable loop the angle of 1 + T rises by 90 degrees along the way (from minus 90 degrees, where the
    integrator rules, to zero); every root in the right half plane takes 180 degrees from that."""
    def angle_step(a: complex, b: complex) -> float:
        return cmath.phase(b / a)

    def turn(f0: float, v0: complex, f1: float, v1: complex, depth: int = 0) -> float:
        step = angle_step(v0, v1)
        if abs(step) < 0.5 or depth > 40:
            return step
        middle = math.sqrt(f0 * f1)
        value = 1.0 + function(2j * math.pi * middle)
        return turn(f0, v0, middle, value, depth + 1) + turn(middle, value, f1, v1, depth + 1)

    grid = cc.log_frequencies(0.01, 1e9, 60)
    values = [1.0 + function(2j * math.pi * f) for f in grid]
    total = sum(turn(f0, v0, f1, v1) for f0, v0, f1, v1 in zip(grid, values, grid[1:], values[1:]))
    count = (90.0 - math.degrees(total)) / 180.0
    if abs(count - round(count)) > 0.05 or round(count) < 0:
        raise ValueError("internal check failed: the count of unstable roots is not a whole number")
    return int(round(count))


def unstable_root(source: Filter, plant: cc.Plant = PLANT, compensator: cc.Compensator = COMPENSATOR) -> complex | None:
    """The closed-loop root near the filter's corner, by Newton's method on 1 + Z_filter Y_in; None if it does not converge."""
    def function(s: complex) -> complex:
        return 1.0 + source.output_impedance(s) * closed_loop_input_admittance(s, plant, compensator)

    s = complex(0.0, 2.0 * math.pi * source.corner)
    for _ in range(80):
        slope = (function(s * (1.0 + 1e-7)) - function(s)) / (s * 1e-7)
        change = function(s) / slope
        s -= change
        if abs(change) < 1e-9 * abs(s):
            return s
    return None


def read_margins(source: Filter | None) -> dict:
    """Crossover and phase margin of the loop gain; a sharp filter resonance needs a fine sweep."""
    return cc.margins(lambda s: loop_gain(s, source), per_decade=400 if source is None else 4000)


def bode(function, start: float = LOW, stop: float = HIGH, per_decade: int = 60, fine: tuple[float, float] | None = None) -> list[dict]:
    """Magnitude and phase for a figure, the phase counted from minus 90 degrees at the low end as cc.margins counts it.
    fine=(low, high) adds a dense run of frequencies in that band, for a sharp resonance."""
    grid = set(cc.log_frequencies(10.0, stop, per_decade))
    if fine is not None:
        grid |= set(cc.log_frequencies(fine[0], fine[1], 4000))
    rows = cc.sweep(function, sorted(grid))
    offset = 360.0 * round((rows[0]["phase_deg"] + 90.0) / 360.0)
    return [{**row, "phase_deg": row["phase_deg"] - offset} for row in rows if row["frequency"] >= start * (1.0 - 1e-12)]


# ---- the circuit in time
def run(source: Filter | None, periods: int, load_after: float | None = None, step_period: int = 0, switched: bool = False,
        steps_per_period: int | None = None, sine: tuple[float, float] | None = None, measure_from: int = 0,
        plant: cc.Plant = PLANT, compensator: cc.Compensator = COMPENSATOR) -> dict:
    """The closed voltage loop with a filter at its input, from the steady state of the averaged circuit.

    The loop is that of control_core.simulate, step for step: the compensator is advanced with
    Compensator.advance, the modulator finds the switching instant inside a step, and the circuit takes a
    predictor and a corrector (second order) with the rates of control_core.Plant; the filter adds its inductor
    current and its capacitor voltages to that step. switched=True opens and closes the switch with a
    trailing-edge modulator; otherwise the duty cycle acts as a continuous quantity (the averaged circuit).
    load_after replaces the load from step_period on. sine=(amplitude, frequency) adds a sine to the source
    voltage; from period measure_from on, the input voltage and current of the converter are correlated with it.
    Returns the per-period means of the output voltage and the extremes of the control voltage after the step.
    """
    n = steps_per_period or STEPS
    h = plant.period / n
    ramp, reference = cc.V_RAMP, plant.v_out * cc.SENSE_GAIN
    load = plant.load
    i_l, v_c = plant.current, plant.v_out
    state = compensator.start(plant.duty * ramp)
    control = plant.duty * ramp
    i_f, v_f, v_d = plant.duty * plant.current, plant.v_in, plant.v_in  # filter inductor current, capacitor voltages
    damped = source is not None and source.damped
    if source is not None:
        g_c = 0.0 if source.esr == 0.0 else 1.0 / source.esr
        g_d = 1.0 / source.damping_resistance if damped else 0.0
        l_f, c_f = source.inductance, source.capacitance
        c_d = source.damping_capacitance if damped else 1.0

    def rates(i_f, v_f, v_d, i_l, v_c, share, v_source):
        """Rates of change of the five states with the switch closed for the given share of the step, and the
        converter's input voltage and current."""
        i_in = share * i_l
        if source is None:
            v_g = v_source
            d_f = d_vf = d_vd = 0.0
        else:
            v_g = v_f if g_c == 0.0 else (i_f - i_in + g_c * v_f + g_d * v_d) / (g_c + g_d)
            i_d = g_d * (v_g - v_d)
            d_f, d_vf, d_vd = (v_source - v_g) / l_f, (i_f - i_in - i_d) / c_f, i_d / c_d
        d_l, d_vc = plant.rates(i_l, v_c, share * v_g, load, 0.0)
        return d_f, d_vf, d_vd, d_l, d_vc, v_g, i_in

    w = 0.0 if sine is None else 2.0 * math.pi * sine[1]
    sums = [0.0] * 4  # input voltage and input current, each against sine and cosine
    means, control_low, control_high = [], math.inf, -math.inf
    for period in range(periods):
        if load_after is not None and period == step_period:
            load = load_after
        latched_off = False
        total = 0.0
        for k in range(n):
            t = (period * n + k) * h
            v_out = plant.output(i_l, v_c, load)
            before = control
            control = compensator.advance(state, reference - cc.SENSE_GAIN * v_out, h, 0.0, ramp)
            if not switched:
                share = control / ramp
            else:  # the control voltage moves from `before` to `control` over the step, the sawtooth from r0 to r1
                r0, r1 = ramp * k / n, ramp * (k + 1) / n
                if latched_off or before <= r0:
                    share, latched_off = 0.0, True
                elif control >= r1:
                    share = 1.0
                else:
                    share, latched_off = (before - r0) / ((r1 - r0) - (control - before)), True
            if sine is None:
                v_0 = v_1 = plant.v_in
            else:
                v_0, v_1 = plant.v_in + sine[0] * math.sin(w * t), plant.v_in + sine[0] * math.sin(w * (t + h))
            # Predictor and corrector, as control_core.Plant.step takes them, over all five states at once.
            a = rates(i_f, v_f, v_d, i_l, v_c, share, v_0)
            b = rates(i_f + h * a[0], v_f + h * a[1], v_d + h * a[2], i_l + h * a[3], v_c + h * a[4], share, v_1)
            i_f, v_f, v_d = i_f + 0.5 * h * (a[0] + b[0]), v_f + 0.5 * h * (a[1] + b[1]), v_d + 0.5 * h * (a[2] + b[2])
            i_l, v_c = i_l + 0.5 * h * (a[3] + b[3]), v_c + 0.5 * h * (a[4] + b[4])
            v_g_mean, i_in_mean = 0.5 * (a[5] + b[5]), 0.5 * (a[6] + b[6])
            total += v_out
            if sine is not None and period >= measure_from:
                # Input voltage and current as their means over the step, against the sine at the middle of the step.
                sin, cos = math.sin(w * (t + 0.5 * h)), math.cos(w * (t + 0.5 * h))
                sums[0] += v_g_mean * sin
                sums[1] += v_g_mean * cos
                sums[2] += i_in_mean * sin
                sums[3] += i_in_mean * cos
            if period >= step_period:
                control_low, control_high = min(control_low, control), max(control_high, control)
        means.append(total / n)
    out = {"time": [(k + 1) * plant.period for k in range(periods)], "v_out": means, "control_low": control_low, "control_high": control_high}
    if sine is not None:
        out["impedance"] = complex(sums[0], sums[1]) / complex(sums[2], sums[3])
    return out


@functools.lru_cache(maxsize=None)
def step_response(source: Filter | None, switched: bool, load: float = STEP_LOAD, after: float = AFTER, steps: int = STEP_STEPS) -> dict:
    """The load step of the lesson: time counted from the step, output voltage as means over each switching period."""
    before = int(round(SETTLE / PLANT.period)) if switched else 2
    trace = run(source, before + int(round(after / PLANT.period)), load_after=load, step_period=before, switched=switched, steps_per_period=steps)
    return {"time": [t - before * PLANT.period for t in trace["time"][before:]], "v_out": trace["v_out"][before:],
            "control_low": trace["control_low"], "control_high": trace["control_high"]}


def spread(values: list[float]) -> float:
    return max(values) - min(values)


def step_metrics(source: Filter | None, switched: bool, load: float = STEP_LOAD, steps: int = STEP_STEPS) -> dict:
    """Dip (the lowest mean in the first half millisecond), recovery, and what the oscillation does later: its swing in
    the second and in the third millisecond after the step."""
    response = step_response(source, switched, load, AFTER, steps)
    reference = PLANT.v_out
    time, values = response["time"], response["v_out"]
    low = min(value for t, value in zip(time, values) if t <= 0.5e-3)
    outside = [t for t, value in zip(time, values) if abs(value - reference) > BAND]
    early = [value for t, value in zip(time, values) if 1e-3 < t <= 2e-3 + 1e-9]
    late = [value for t, value in zip(time, values) if 2e-3 < t <= 3e-3 + 1e-9]
    growing = spread(late) > spread(early) and spread(late) > 2.0 * BAND
    limit = response["control_low"] <= 1e-9 or response["control_high"] >= cc.V_RAMP - 1e-9
    out = {"dip": q(reference - low, "V"), "dip_time": q(time[values.index(low)], "s"),
           "swing_second_ms": q(spread(early), "V"), "swing_third_ms": q(spread(late), "V"),
           "control_reaches_limit": limit, "verdict": "unstable" if growing else "stable"}
    if growing:
        out["recovery"] = None
        out["growth_rate"] = q(math.log(spread(late) / spread(early)) / 1e-3, "1/s")
    else:
        out["recovery"] = q(outside[-1] + PLANT.period if outside else 0.0, "s")
        if switched:
            # The switched loop has the compensator act once per time step, which leaves an error in proportion to
            # the step: the dip is taken again with steps twice as long and the two are extrapolated to a step of zero.
            out["dip_at_the_default_step"] = out["dip"]
            out["dip"] = q(2.0 * (reference - low) - dip_only(source, STEP_STEPS // 2, load), "V")
    return out


def dip_only(source: Filter | None, steps_per_period: int, load: float = STEP_LOAD) -> float:
    """Dip of the switched circuit after the load step with a given number of time steps per period, in V."""
    before = int(round(SETTLE / PLANT.period))
    trace = run(source, before + 50, load_after=load, step_period=before, switched=True, steps_per_period=steps_per_period)
    return PLANT.v_out - min(trace["v_out"][before:])


def measure_input_impedance(frequency: float, switched: bool, steps_per_period: int | None = None) -> complex:
    """Closed-loop input impedance from a time simulation without filter: a sine on the input voltage, the input
    current correlated with it over whole periods of the sine after the loop has settled.

    The switched circuit is stepped with the compensator acting once per time step, which leaves an error that
    falls in proportion to the step. It is therefore run with two step sizes, one half the other, and the two
    results are extrapolated to a step of zero; steps_per_period gives one run as it is."""
    per = PLANT.frequency / frequency
    if abs(per - round(per)) > 1e-9:
        raise ValueError("the test frequency must divide the switching frequency")
    per = int(round(per))
    settle = int(round(1e-3 * PLANT.frequency))       # switching periods before the measurement: the loop has settled by then
    measure = max(1, math.ceil(0.5e-3 * frequency))   # whole periods of the sine

    def once(steps: int) -> complex:
        return run(None, settle + measure * per, switched=switched, sine=(INJECT_AMPLITUDE, frequency), measure_from=settle,
                   steps_per_period=steps)["impedance"]

    if steps_per_period is not None:
        return once(steps_per_period)
    if not switched:
        return once(STEPS)
    return 2.0 * once(STEPS) - once(STEPS // 2)


# ---- the result
def ohm_phase(value: complex) -> dict:
    return {"magnitude": q(abs(value), "Ohm"), "phase": q(math.degrees(cmath.phase(value)), "deg")}


def describe_case(name: str, source: Filter | None, simulate: bool) -> dict:
    found = read_margins(source)
    roots = unstable_roots(lambda s: loop_gain(s, source))
    row = {"case": name, "crossover": q(found["crossover"], "Hz"), "phase_margin": q(found["phase_margin"], "deg"),
           "unity_crossings": found["crossings"], "unstable_roots": roots, "verdict": "stable" if roots == 0 else "unstable",
           # With one crossover the sign of the phase margin decides; with several it need not, and the roots do.
           "phase_margin_gives_the_verdict": (found["phase_margin"] > 0.0) == (roots == 0)}
    if found["crossings"] == 1 and not row["phase_margin_gives_the_verdict"]:
        raise ValueError("internal check failed: the phase margin and the count of unstable roots disagree")
    if source is not None:
        change, where = largest_change(source)
        row["largest_change_of_loop_gain"] = {"change": q(change, "dB"), "frequency": q(where, "Hz")}
    if simulate:
        averaged = step_metrics(source, source is None, STEP_LOAD, STEP_STEPS // 2 if source is not None and not source.damped else STEP_STEPS)  # without a filter the switched circuit, which the load step needs anyway
        row["time_simulation"] = {"verdict": averaged["verdict"]}
        # An oscillation that grows too slowly to show within the simulated time is not held against the count.
        root = None if source is None or roots == 0 else unstable_root(source, cc.Plant(load=STEP_LOAD))
        decided = roots == 0 or (root is not None and root.real * AFTER > 1.0)
        if decided and averaged["verdict"] != row["verdict"]:
            raise ValueError("internal check failed: the time simulation and the count of unstable roots disagree")
    else:
        row["time_simulation"] = {"executed": False, "reason": "--no-simulation"}
    return row


def damping_row(source: Filter, resistance: float) -> dict:
    damped = source.with_damping(DAMPING_CAPACITANCE if source.damping_capacitance is None else source.damping_capacitance, resistance)
    value, where = impedance_peak(damped)
    change, at = largest_change(damped)
    roots = unstable_roots(lambda s: loop_gain(s, damped))
    return {"damping_resistance": q(resistance, "Ohm"), "peak": q(value, "Ohm"), "peak_frequency": q(where, "Hz"),
            "largest_change_of_loop_gain": q(change, "dB"), "change_frequency": q(at, "Hz"), "unstable_roots": roots,
            "verdict": "stable" if roots == 0 else "unstable"}


def analyse(filter_inductance: float = FILTER_INDUCTANCE, filter_capacitance: float = FILTER_CAPACITANCE, filter_esr: float = FILTER_ESR,
            damping_capacitance: float = DAMPING_CAPACITANCE, damping_resistance: float = DAMPING_RESISTANCE, simulate: bool = True) -> dict:
    bare = Filter(filter_inductance, filter_capacitance, filter_esr)
    damped = bare.with_damping(damping_capacitance, damping_resistance)
    plant, z_n = PLANT, regulated_impedance()
    power = plant.v_out * plant.current
    i_in = power / plant.v_in

    # ---- checks that owe nothing to the simulations
    cell = switching_cell.analyse(simulate=False)
    if abs(cell["buck"]["output_voltage"]["value"] - plant.v_out) > 1e-9 or abs(cell["buck"]["inductor_current"]["value"] - plant.current) > 1e-9:
        raise ValueError("internal check failed: the operating point differs from that of switching_cell.py")
    slope = (power / (plant.v_in + 1e-4) - power / (plant.v_in - 1e-4)) / 2e-4   # dI/dV on the constant-power curve
    if abs(1.0 / slope - z_n) > 1e-6 * abs(z_n) or abs(z_n + plant.v_in / i_in) > 1e-9:
        raise ValueError("internal check failed: the slope of the constant-power curve is not the regulated input impedance")
    worst_factor = worst_admittance = worst_product = 0.0
    for f in cc.log_frequencies(LOW, HIGH, 30):
        s = 2j * math.pi * f
        for source in (bare, damped):
            formula, solved = loop_gain(s, source), direct_loop_gain(s, source)
            worst_factor = max(worst_factor, abs(formula - solved) / abs(solved))
            left = 1.0 + formula
            right = (1.0 + loop_gain(s)) * (1.0 + source.output_impedance(s) * closed_loop_input_admittance(s)) / (1.0 + source.output_impedance(s) / plant.input_impedance(s))
            worst_product = max(worst_product, abs(left - right) / abs(left))
        worst_admittance = max(worst_admittance, abs(closed_loop_input_admittance(s) - direct_input_admittance(s)) / abs(direct_input_admittance(s)))
    if worst_factor > 1e-9 or worst_admittance > 1e-9 or worst_product > 1e-9:
        raise ValueError("internal check failed: the formulas differ from the direct solution of the averaged circuit")

    bare_peak, bare_at = impedance_peak(bare)
    damped_peak, damped_at = impedance_peak(damped)
    cases = [describe_case("no filter", None, simulate), describe_case("filter without damping", bare, simulate),
             describe_case("filter with damping", damped, simulate)]

    def converter_at(f: float) -> dict:
        s = 2j * math.pi * f
        return {"frequency": q(f, "Hz"), "constant_duty": ohm_phase(plant.input_impedance(s)), "output_held": ohm_phase(complex(z_n)),
                "closed_loop": ohm_phase(1.0 / closed_loop_input_admittance(s)), "loop_gain": q(abs(loop_gain(s)), "")}

    result = {
        "model": "input filter and voltage loop of the 24 V to 12 V converter: averaged small-signal impedances and loop gain, "
                 "and a time simulation of the closed loop with the filter",
        "validation_status": "numerical-simulation",
        "assumptions": ASSUMED,
        "limitations": cc.LIMITATIONS + ["The averaged model holds well below half the switching frequency only.",
                                         "The filter is sized for no attenuation and no emission limit is checked: this is not EMC guidance.",
                                         "No AIPE tool and no circuit solver is used."],
        "inputs": {"filter_inductance": q(filter_inductance, "H"), "filter_capacitance": q(filter_capacitance, "F"), "filter_esr": q(filter_esr, "Ohm"),
                   "damping_capacitance": q(damping_capacitance, "F"), "damping_resistance": q(damping_resistance, "Ohm"),
                   "crossover": q(CROSSOVER, "Hz"), "step_load": q(STEP_LOAD, "Ohm")},
        "input_port": {"v_in": q(plant.v_in, "V"), "power": q(power, "W"), "input_current": q(i_in, "A"),
                       "negative_resistance": q(z_n, "Ohm"), "slope": q(slope, "S"),
                       "current_one_volt_higher": q(power / (plant.v_in + 1.0), "A")},
        "converter": {"v_out": q(plant.v_out, "V"), "load_current": q(plant.current, "A"), "switching_frequency": q(plant.frequency, "Hz"),
                      "resonance": q(plant.resonance, "Hz"), "output_held": q(z_n, "Ohm"),
                      "constant_duty_minimum": dict(zip(("impedance", "frequency"), (q(-peak(lambda f: -abs(plant.input_impedance(2j * math.pi * f)))[0], "Ohm"),
                                                                                    q(peak(lambda f: -abs(plant.input_impedance(2j * math.pi * f)))[1], "Hz")))),
                      "at": [converter_at(f) for f in (100.0, 1e3, bare.corner, CROSSOVER, 3e4)]},
        "filter": {"corner": q(bare.corner, "Hz"), "characteristic_resistance": q(bare.characteristic_resistance, "Ohm"),
                   "damping_capacitance_ratio": q(damping_capacitance / filter_capacitance, ""),
                   "without_damping": {"peak": q(bare_peak, "Ohm"), "peak_frequency": q(bare_at, "Hz"),
                                       "constant_duty_there": q(abs(plant.input_impedance(2j * math.pi * bare_at)), "Ohm"),
                                       "exceeds_output_held": bare_peak > abs(z_n)},
                   "with_damping": {"peak": q(damped_peak, "Ohm"), "peak_frequency": q(damped_at, "Hz"),
                                    "constant_duty_there": q(abs(plant.input_impedance(2j * math.pi * damped_at)), "Ohm"),
                                    "exceeds_output_held": damped_peak > abs(z_n)}},
        "loop_gain": {"correction_against_direct_solution": {"largest_relative_difference": q(worst_factor, ""),
                                                             "frequencies": "100 Hz to 50 kHz, 30 per decade, both filters"},
                      "input_admittance_against_direct_solution": {"largest_relative_difference": q(worst_admittance, "")},
                      "cases": cases},
        "against_damping": [damping_row(bare, value) for value in DAMPING_STEPS],
    }
    root = unstable_root(bare)
    if root is not None and root.real > 0.0:
        result["loop_gain"]["unstable_root"] = {"frequency": q(root.imag / (2.0 * math.pi), "Hz"), "growth_rate": q(root.real, "1/s"),
                                                "time_to_double": q(math.log(2.0) / root.real, "s")}
    if not simulate:
        result["input_impedance_check"] = result["load_step"] = {"executed": False, "reason": "--no-simulation"}
        return result

    # ---- the sine on the input voltage
    rows = []
    for f in INJECT:
        formula = 1.0 / closed_loop_input_admittance(2j * math.pi * f)
        row = {"frequency": q(f, "Hz"), "formula": ohm_phase(formula)}
        for name, switched in (("averaged", False), ("switched", True)):
            measured = measure_input_impedance(f, switched)
            difference = abs(measured - formula) / abs(formula)
            row[name] = {**ohm_phase(measured), "relative_difference": q(difference, "")}
            # The averaged circuit must give the formula at every frequency (what is left is the time step); the
            # switched circuit must give it where averaging holds, a fiftieth of the switching frequency and below.
            if (not switched and difference > 0.02) or (switched and f <= AVERAGING_HOLDS * PLANT.frequency and difference > 0.05):
                raise ValueError("internal check failed: the input impedance measured in time differs from the formula")
        rows.append(row)
    result["input_impedance_check"] = {"amplitude": q(INJECT_AMPLITUDE, "V"), "at": rows,
                                       "switched_circuit_checked_up_to": q(AVERAGING_HOLDS * PLANT.frequency, "Hz"),
                                       "note": "above that frequency the switched circuit is reported, not checked: the averaged model leaves it "
                                               "as the switching frequency comes nearer"}

    # ---- the load step
    steps = {}
    for name, source in (("no_filter", None), ("without_damping", bare), ("with_damping", damped)):
        # The switched circuit with the bare filter only has to show that it is unstable: coarser steps do.
        steps[name] = {"switched": step_metrics(source, True, STEP_LOAD, STEP_STEPS // 2 if source is bare else STEP_STEPS)}
        if source is not None:
            steps[name]["averaged"] = step_metrics(source, False, STEP_LOAD, STEP_STEPS // 2 if source is bare else STEP_STEPS)
    for name, case in zip(("without_damping", "with_damping"), cases[1:]):
        a, b = steps[name]["averaged"], steps[name]["switched"]
        if case["verdict"] == "stable" and (b["verdict"] != "stable" or abs(a["dip"]["value"] - b["dip"]["value"]) > 0.1 * b["dip"]["value"]):
            raise ValueError("internal check failed: the switched circuit and the averaged model disagree about the load step")
    result["load_step"] = {"current_before": q(plant.current, "A"), "current_after": q(plant.v_out / STEP_LOAD, "A"), "band": q(BAND, "V"),
                           "read_on": "means of the output voltage over each switching period", **steps}
    after = cc.Plant(load=STEP_LOAD)  # the oscillation grows around the operating point after the step
    root_after = unstable_root(bare, after)
    grown = steps["without_damping"]["averaged"]
    if root_after is not None and root_after.real > 0.0 and grown["verdict"] == "unstable" and not grown["control_reaches_limit"]:
        measured = grown["growth_rate"]["value"]
        if abs(measured - root_after.real) > 0.15 * root_after.real:
            raise ValueError("internal check failed: the oscillation grows at another rate than the unstable root says")
        result["load_step"]["growth"] = {"root_frequency": q(root_after.imag / (2.0 * math.pi), "Hz"), "root_growth_rate": q(root_after.real, "1/s"),
                                         "time_to_double": q(math.log(2.0) / root_after.real, "s"), "measured_growth_rate": q(measured, "1/s")}
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--filter-inductance", type=float, default=FILTER_INDUCTANCE, help="series inductance of the filter in H")
    parser.add_argument("--filter-capacitance", type=float, default=FILTER_CAPACITANCE, help="shunt capacitance of the filter in F")
    parser.add_argument("--filter-esr", type=float, default=FILTER_ESR, help="series resistance of the filter capacitor in Ohm")
    parser.add_argument("--damping-capacitance", type=float, default=DAMPING_CAPACITANCE, help="capacitance of the damping branch in F")
    parser.add_argument("--damping-resistance", type=float, default=DAMPING_RESISTANCE, help="resistance of the damping branch in Ohm")
    parser.add_argument("--no-simulation", action="store_true", help="do not run the time simulations")
    args = parser.parse_args()
    return analyse(args.filter_inductance, args.filter_capacitance, args.filter_esr, args.damping_capacitance, args.damping_resistance,
                   simulate=not args.no_simulation)


if __name__ == "__main__":
    cc.run_cli(main)
