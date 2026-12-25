"""Lab - Digital control: sampling, delay and a discrete compensator in the voltage loop of the 24 V to 12 V converter.

Purpose
    Let a processor do what the analogue compensator of the voltage-mode lesson did. Count the delay between a
    sample of the output voltage and the switching edge it moves, read what that delay takes from the phase margin,
    turn a compensator into a difference equation by the trapezoidal (bilinear) substitution, and watch three loops
    answer the same load step: the analogue type 3, its coefficients simply discretised, and a two-pole two-zero
    compensator designed with the delay counted.

Inputs (SI units)
    --crossover           crossover frequency of the analogue type-3 loop that is discretised, in Hz (default 10e3)
    --digital-crossover   crossover frequency of the loop designed with the delay counted, in Hz (default 5e3)
    --wanted-margin       phase margin wanted of that loop, in degrees (default 60)
    --sample-at           instant of the sample as a share of the switching period, 0 to below 1 (default 0)
    --step-load           load resistance after the load step, in Ohm (default 4.0; before the step 4.8)
    --no-simulation       do not run the time simulations

    The converter is the one of labs/power-electronics/control_core.py and is not an input: 24 V in, duty cycle
    0.5, 150 uH, 100 uF, 4.8 Ohm, 100 kHz, with a capacitor series resistance of 0.05 Ohm, a modulator ramp of
    2 V and a sensing gain of one (these three assumed, describing no product).

Assumptions
    The processor samples the output voltage once per switching period, at the stated instant; it loads the new
    control value into the modulator at the start of the next period, and the modulator uses that value for the
    whole period (trailing edge: the upper switch turns on at the start of the period and off when the sawtooth
    passes the held value). The numbers of the processor have no rounding: converter and timer resolution are not
    modelled. Ideal switches conducting both ways, a lossless inductor, a resistive load.

Outputs (JSON)
    timing            from the sample to the update, from the update to the edge, and their sum
    analogue          the type-3 loop of the voltage-mode lesson: corners, crossover, phase margin
    delay             phase the delay takes at that crossover and the margin it leaves (the simple model, a pure delay)
    naive             the type 3 turned into a difference equation: coefficients, and the margin of the sampled loop
                      evaluated exactly on the unit circle beside the margin of the simple model
    redesigned        integrator, two zeros and one pole for the lower crossover with the delay counted: corners,
                      coefficients of the two-pole two-zero difference equation, margins by both models
    forms             the order of the difference equation each kind of analogue compensator becomes
    discretisation    difference between the difference equation and the analogue compensator at named frequencies
    sampling          the ripple of the output voltage, what a sample reads at named instants, what a sampler that
                      is not locked to the switching period would read, and the margins with the sample at mid on-time
    load_step         dip, overshoot and recovery of the three loops for the same step of the load
    against_delay     the rows of the interactive figure: the analogue design with a delay of 0 to 2.5 periods
    aipe_electrical   the coefficients of the redesigned difference equation beside those of the function tustin_2p2z
                      of AIPE Electrical Design v0.6.0, if that package is installed; otherwise why it was skipped

    The digital loops are stepped with second-order accuracy and the falling edge at its exact instant; the dip of the
    analogue loop is extrapolated to a step size of zero from two runs of control_core.simulate (its per-period means
    are of first order in the step). The printed digits do not move with the step size; a test asserts it.

    Dip, overshoot and recovery are read on the means of the output voltage over each switching period, counted
    from the level the loop regulates the mean to (the reference, less what the sample reads off the mean). The
    recovery is the time after which that mean stays within the band (5 mV) around that level.

Validation performed by the script
    With no delay the simple model returns the margins of control_core. The loop gain of each design has magnitude
    one at its crossover. The difference equation has a pole at z = 1 (an integrator) and equals the analogue
    compensator at low frequency. The exact sampled loop and the simple delay model agree in phase margin within
    the stated tolerance (3 degrees). In the time simulation the mean output of a digital loop lies above the
    reference by what the sample reads below the mean. The analogue loop is simulated by control_core.simulate.
    The operating point equals that of labs/power-electronics/switching_cell.py.

Limits
    A model result, not a measurement: an averaged small-signal model, an exact small-signal model of the sampled
    loop and a time-stepping simulation of ideal elements. No rounding of numbers, no noise, no dead time. No AIPE
    tool designs this loop; only the bilinear coefficients are compared with one, where it is installed.

Reproduce
    python labs/power-electronics/control_digital.py
    python labs/power-electronics/control_digital.py --digital-crossover 4e3
    python labs/power-electronics/control_digital.py --sample-at 0.25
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
CROSSOVER = 10e3          # Hz, crossover of the analogue type 3 of the voltage-mode lesson
DIGITAL_CROSSOVER = 5e3   # Hz, crossover of the loop designed with the delay counted
WANTED_MARGIN = 60.0      # degrees
SAMPLE_AT = 0.0           # share of the period at which the output is sampled: the start of the period
UPDATE_AFTER = 1          # whole periods between the period of the sample and the period that uses the result
STEP_LOAD = 4.0           # Ohm after the load step: 2.5 A becomes 3 A
BAND = 5e-3               # V around the regulated level, for the recovery time
SETTLE = 1.5e-3           # s the analogue loop runs before the step, as in the voltage-mode lesson
AFTER = 3.0e-3            # s recorded after the step
STEPS = 200               # time steps per switching period of the analogue loop, as in the voltage-mode lesson
SETTLE_DIGITAL = 0.3e-3   # s the digital loops run before the step: they start in their periodic steady state
DIGITAL_STEPS = 100       # time steps per switching period of the digital loops
DELAYS = (0.0, 0.5, 1.0, 1.5, 2.0, 2.5)   # switching periods, the steps of the interactive figure
RESPONSE_AT = (1e3, 5e3, 10e3, 20e3, 40e3)  # Hz, where the difference equation is compared with the analogue compensator
ASYNCHRONOUS_RATIO = 1.1  # sampling period of a sampler that is not locked, in switching periods
EXACT_STOP = 0.499 * cc.FREQUENCY   # Hz: at half the sampling frequency itself a difference equation may have a zero
TOLERANCE = 3.0           # degrees within which the simple delay model and the exact sampled loop agree
ASSUMED = cc.ASSUMED + [
    "One sample of the output voltage per switching period at its start, the result loaded at the start of the next period and held for it: assumed, describing no product.",
    "Crossover frequencies of 10 kHz (analogue) and 5 kHz (digital), a wanted phase margin of 60 degrees and a load step from 2.5 A to 3 A: assumed, taken from no specification.",
    "A band of 5 mV for the recovery time, and a sampler at 1.1 switching periods as the example of one that is not locked: assumed, taken from no standard.",
]
# The delays of the interactive figure that a sample at the start of the period gives: whole periods to the update.
REALISED = {0.5: 0, 1.5: 1, 2.5: 2}


# ---- small linear algebra for the two states of the converter (inductor current, voltage inside the capacitor)
def _mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(2)) for j in range(2)] for i in range(2)]


def _apply(a, x):
    return [a[0][0] * x[0] + a[0][1] * x[1], a[1][0] * x[0] + a[1][1] * x[1]]


def _solve(a, y):
    det = a[0][0] * a[1][1] - a[0][1] * a[1][0]
    return [(a[1][1] * y[0] - a[0][1] * y[1]) / det, (a[0][0] * y[1] - a[1][0] * y[0]) / det]


def _expm(a, t: float):
    """exp(a t) of a 2 x 2 matrix by scaling, a Taylor series and squaring."""
    halvings, scale = 0, max(abs(x) for row in a for x in row) * abs(t)
    while scale > 0.25:
        scale, halvings = scale / 2.0, halvings + 1
    m = [[x * t / 2.0 ** halvings for x in row] for row in a]
    out, term = [[1.0, 0.0], [0.0, 1.0]], [[1.0, 0.0], [0.0, 1.0]]
    for k in range(1, 16):
        term = [[x / k for x in row] for row in _mul(term, m)]
        out = [[out[i][j] + term[i][j] for j in range(2)] for i in range(2)]
    for _ in range(halvings):
        out = _mul(out, out)
    return out


def state_space(plant: cc.Plant = PLANT):
    """dx/dt = A x + B v_switch, v_out = C x, for x = (inductor current, voltage inside the capacitor)."""
    k = 1.0 / (1.0 + plant.esr / plant.load)
    a = [[-plant.esr * k / plant.inductance, -k / plant.inductance], [k / plant.capacitance, -k / (plant.load * plant.capacitance)]]
    return a, [1.0 / plant.inductance, 0.0], [plant.esr * k, k]


# ---- timing
def check_timing(sample_at: float, update_after: int) -> None:
    if cc.finite("sample-at", sample_at) < 0.0 or sample_at >= 1.0:
        raise ValueError("sample-at is a share of the switching period: 0 to below 1")
    if isinstance(update_after, bool) or not isinstance(update_after, int) or update_after < 0 or (update_after == 0 and sample_at != 0.0):
        raise ValueError("the update follows the sample by whole periods; none only for a sample at the start of the period")


def delays(sample_at: float = SAMPLE_AT, update_after: int = UPDATE_AFTER, plant: cc.Plant = PLANT) -> dict:
    """From the sample to the update of the modulator, from the update to the edge it moves, and their sum, in s."""
    check_timing(sample_at, update_after)
    computation = (update_after - sample_at) * plant.period
    modulator = plant.duty * plant.period   # a trailing-edge modulator acts at its falling edge, the share D of a period after the update
    return {"computation": computation, "modulator": modulator, "total": computation + modulator}


def phase_lost(frequency: float, delay: float) -> float:
    """Phase a pure delay takes at a frequency, in degrees."""
    return 360.0 * frequency * delay


# ---- compensators: any number of zeros and poles beside the integrator, and their difference equations
@dataclass(frozen=True)
class Shape:
    """G_c(s) = (w_i / s) prod(1 + s/w_z) / prod(1 + s/w_p); frequencies in Hz. A cc.Compensator without its rule
    that poles and zeros come in pairs."""
    integrator: float
    zeros: tuple[float, ...] = ()
    poles: tuple[float, ...] = ()

    def __call__(self, s: complex) -> complex:
        out = 2.0 * math.pi * self.integrator / s
        for zero in self.zeros:
            out *= 1.0 + s / (2.0 * math.pi * zero)
        for pole in self.poles:
            out /= 1.0 + s / (2.0 * math.pi * pole)
        return out

    def scaled(self, factor: float) -> "Shape":
        return Shape(self.integrator * cc.positive("gain factor", factor), self.zeros, self.poles)


def shape_of(compensator: cc.Compensator) -> Shape:
    return Shape(compensator.integrator, compensator.zeros, compensator.poles)


def _poly(p, r):
    out = [0.0] * (len(p) + len(r) - 1)
    for i, x in enumerate(p):
        for j, y in enumerate(r):
            out[i + j] += x * y
    return out


@dataclass(frozen=True)
class Difference:
    """y[n] = b0 e[n] + b1 e[n-1] + ... - a1 y[n-1] - a2 y[n-2] - ...; a holds a1, a2, ... (a0 is one)."""
    b: tuple[float, ...]
    a: tuple[float, ...]

    @property
    def name(self) -> str:
        return f"{len(self.a)}P{len(self.b) - 1}Z"

    def __call__(self, z: complex) -> complex:
        zi = 1.0 / z
        return sum(x * zi ** k for k, x in enumerate(self.b)) / (1.0 + sum(x * zi ** (k + 1) for k, x in enumerate(self.a)))


def bilinear(shape: Shape, period: float) -> Difference:
    """The trapezoidal substitution s -> (2/T)(1 - z^-1)/(1 + z^-1) applied to a compensator, term by term.

    Numerator and denominator are polynomials in s. A power s^k becomes (2/T)^k (1 - z^-1)^k (1 + z^-1)^(n-k) once
    both are multiplied by (1 + z^-1)^n, n being the order (the number of poles, the integrator included)."""
    cc.positive("period", period)
    num, den = [2.0 * math.pi * shape.integrator], [0.0, 1.0]
    for zero in shape.zeros:
        num = _poly(num, [1.0, 1.0 / (2.0 * math.pi * zero)])
    for pole in shape.poles:
        den = _poly(den, [1.0, 1.0 / (2.0 * math.pi * pole)])
    order = len(den) - 1
    if len(num) > len(den):
        raise ValueError("a compensator with more zeros than poles and integrator together has no difference equation")

    def substitute(poly):
        out = [0.0] * (order + 1)
        for k, coefficient in enumerate(poly):
            term = [coefficient * (2.0 / period) ** k]
            for _ in range(k):
                term = _poly(term, [1.0, -1.0])
            for _ in range(order - k):
                term = _poly(term, [1.0, 1.0])
            for i, x in enumerate(term):
                out[i] += x
        return out

    b, a = substitute(num), substitute(den)
    b, a = [x / a[0] for x in b], [x / a[0] for x in a]
    tidy = lambda x: 0.0 if abs(x) < 1e-12 else x   # a pole that lands on z = 0 leaves a coefficient of zero
    return Difference(tuple(tidy(x) for x in b), tuple(tidy(x) for x in a[1:]))


def analogue_design(crossover: float = CROSSOVER) -> cc.Compensator:
    return cc.design_type3(PLANT, crossover)


def digital_design(crossover: float = DIGITAL_CROSSOVER, wanted_margin: float = WANTED_MARGIN, delay: float | None = None) -> Shape:
    """Integrator, two zeros at one frequency and one pole on the zero of the capacitor branch, for a crossover and a
    phase margin with the delay counted.

    Phase margin = 90 + phase of the plant + 2 atan(f_c / f_z) - atan(f_c / f_p) - 360 f_c T_d, solved for f_z."""
    delay = delays()["total"] if delay is None else delay
    cc.positive("digital-crossover", crossover)
    if crossover >= PLANT.frequency / 2.0:
        raise ValueError("the crossover must lie below half the sampling frequency")
    pole = min(PLANT.esr_zero, PLANT.frequency / 2.0)
    plant_phase = math.degrees(cmath.phase(PLANT.control_to_output(2j * math.pi * crossover)))
    boost = cc.finite("wanted-margin", wanted_margin) - 90.0 - plant_phase + math.degrees(math.atan(crossover / pole)) + phase_lost(crossover, delay)
    if not 0.0 < boost < 179.0:
        raise ValueError(f"two zeros cannot give the {boost:.0f} degrees this crossover and margin ask for")
    zero = crossover / math.tan(math.radians(boost / 2.0))
    shape = Shape(1.0, (zero, zero), (pole,))
    return shape.scaled(1.0 / abs(cc.SENSE_GAIN * shape(2j * math.pi * crossover) * PLANT.control_to_output(2j * math.pi * crossover) / cc.V_RAMP))


# ---- the loop gain: the simple model (a pure delay) and the sampled loop evaluated exactly
def simple_loop(shape, delay: float):
    """T(s) of the averaged model with a pure delay: the compensator as an analogue transfer function."""
    return lambda s: cc.SENSE_GAIN * shape(s) * PLANT.control_to_output(s) / cc.V_RAMP * cmath.exp(-s * delay)


def sampled_plant(z: complex, sample_at: float = SAMPLE_AT, plant: cc.Plant = PLANT) -> complex:
    """Samples of the output voltage per unit of duty cycle, as a function of z, exactly (small signal).

    A small change of the duty cycle of one period moves its falling edge: the switch node carries the input
    voltage for that much longer, which changes the inductor current by a step at the edge. From there the circuit
    runs free, and the sampler reads it once per period. The sum of that sequence is closed with the matrix
    exponential of one period. A sample at or before the edge of its own period is not yet touched by it."""
    a, b, c = state_space(plant)
    first = 0 if sample_at > plant.duty else 1
    lead = _expm(a, (first + sample_at - plant.duty) * plant.period)
    phi = _expm(a, plant.period)
    zi = 1.0 / z
    x = _solve([[1.0 - zi * phi[0][0], -zi * phi[0][1]], [-zi * phi[1][0], 1.0 - zi * phi[1][1]]], b)
    y = _apply(lead, x)
    return (c[0] * y[0] + c[1] * y[1]) * plant.v_in * plant.period * zi ** first


def exact_loop(difference: Difference, sample_at: float = SAMPLE_AT, update_after: int = UPDATE_AFTER):
    """Loop gain of the sampled loop as a function of s = j w, evaluated on the unit circle z = exp(s T)."""
    check_timing(sample_at, update_after)

    def gain(s: complex) -> complex:
        z = cmath.exp(s * PLANT.period)
        return cc.SENSE_GAIN * difference(z) * z ** (-update_after) * sampled_plant(z, sample_at) / cc.V_RAMP
    return gain


def read_margins(function, stop: float = PLANT.frequency / 2.0) -> dict:
    found = cc.margins(function, stop=stop)
    return {key: found[key] for key in ("crossover", "phase_margin", "gain_margin_db", "crossings")}


def margin_rows(shape, difference: Difference, sample_at: float, update_after: int) -> dict:
    total = delays(sample_at, update_after)["total"]
    simple, exact = read_margins(simple_loop(shape, total)), read_margins(exact_loop(difference, sample_at, update_after), EXACT_STOP)
    return {"simple_delay_model": {"crossover": q(simple["crossover"], "Hz"), "phase_margin": q(simple["phase_margin"], "deg"),
                                   "gain_margin": None if simple["gain_margin_db"] is None else q(simple["gain_margin_db"], "dB")},
            "exact_sampled_loop": {"crossover": q(exact["crossover"], "Hz"), "phase_margin": q(exact["phase_margin"], "deg"),
                                   "gain_margin": None if exact["gain_margin_db"] is None else q(exact["gain_margin_db"], "dB")},
            "difference": q(abs(simple["phase_margin"] - exact["phase_margin"]), "deg")}


# ---- the ripple and what a sample of it reads
def periodic_state(duty: float, plant: cc.Plant = PLANT) -> tuple[list[float], list[float]]:
    """Inductor current and capacitor voltage at the start of a period and at the falling edge, in the periodic
    steady state at a constant duty cycle, exactly."""
    a, b, _ = state_space(plant)
    forced = _solve(a, [-b[0] * plant.v_in, -b[1] * plant.v_in])   # the state the on-interval heads for
    e_on, e_off = _expm(a, duty * plant.period), _expm(a, (1.0 - duty) * plant.period)
    # x(T) = e_off (forced + e_on (x0 - forced)) = x0
    m = _mul(e_off, e_on)
    moved = _apply(e_on, forced)
    x0 = _solve([[1.0 - m[0][0], -m[0][1]], [-m[1][0], 1.0 - m[1][1]]], _apply(e_off, [forced[k] - moved[k] for k in range(2)]))
    rise = _apply(e_on, [x0[k] - forced[k] for k in range(2)])
    return x0, [forced[k] + rise[k] for k in range(2)]


def ripple_wave(points: int = 200, plant: cc.Plant = PLANT, duty: float | None = None) -> list[tuple[float, float]]:
    """One period of the output voltage in its periodic steady state at constant duty cycle, exactly: (share of the
    period, deviation from the mean in V), `points` intervals from 0 to 1."""
    duty = plant.duty if duty is None else duty
    a, b, c = state_space(plant)
    forced = _solve(a, [-b[0] * plant.v_in, -b[1] * plant.v_in])
    x0, x_edge = periodic_state(duty, plant)
    wave = []
    for k in range(points + 1):
        t = k / points * plant.period
        if t <= duty * plant.period:
            free = _apply(_expm(a, t), [x0[i] - forced[i] for i in range(2)])
            x = [forced[j] + free[j] for j in range(2)]
        else:
            x = _apply(_expm(a, t - duty * plant.period), x_edge)
        wave.append((k / points, c[0] * x[0] + c[1] * x[1]))
    mean = sum((wave[k][1] + wave[k + 1][1]) / 2.0 for k in range(points)) / points
    return [(share, value - mean) for share, value in wave]


def reading(share: float, wave: list[tuple[float, float]] | None = None) -> float:
    """What a sample at a share of the period reads, as a deviation from the mean of the output voltage, in V."""
    wave = ripple_wave() if wave is None else wave
    position = (share % 1.0) * (len(wave) - 1)
    k = min(int(position), len(wave) - 2)
    return wave[k][1] + (position - k) * (wave[k + 1][1] - wave[k][1])


def sample_instants(plant: cc.Plant = PLANT) -> list[tuple[str, float]]:
    d = plant.duty
    return [("start of the period", 0.0), ("middle of the on-time", d / 2.0), ("end of the on-time", d), ("middle of the off-time", (1.0 + d) / 2.0)]


# ---- the sampled loop in time
def simulate_digital(difference: Difference, duration: float, events: tuple[cc.Event, ...] = (), sample_at: float = SAMPLE_AT,
                     update_after: int = UPDATE_AFTER, plant: cc.Plant = PLANT, steps: int = DIGITAL_STEPS, fine: list | None = None) -> cc.Trace:
    """The switched converter with the processor in the loop, from its periodic steady state.

    In every period: the modulator uses the value loaded at its start (trailing edge, as control_core.simulate
    switches); at the stated instant the output voltage is sampled and the difference equation gives a new control
    value, held between zero and the ramp peak; that value is loaded `update_after` periods later. Records the mean
    of the output voltage over each period, the inductor current and the control value in use. A list given as
    `fine` receives (time, output voltage, whether the sample was taken at this step) for every time step."""
    check_timing(sample_at, update_after)
    cc.positive("duration", duration)
    h = plant.period / steps
    periods = int(round(duration / plant.period))
    sample_step = int(round(sample_at * steps))
    v_in, load, i_extra, reference = plant.v_in, plant.load, 0.0, plant.v_out * cc.SENSE_GAIN
    # Start in the periodic state in which the sample reads the reference: the mean output then lies off the
    # reference by what the sample reads off the mean, and the duty cycle is the one that gives this mean.
    duty = plant.duty - reading(sample_at) / plant.v_in
    (i_l, v_c), _ = periodic_state(duty, plant)
    rest = duty * cc.V_RAMP
    errors, outputs = [0.0] * len(difference.b), [rest] * len(difference.a)
    queue = [rest] * (update_after + 1)   # control values on their way to the modulator; queue[0] is in use
    pending = sorted(events, key=lambda e: e.time)
    trace = cc.Trace()
    for period in range(periods):
        t0 = period * plant.period
        while pending and pending[0].time <= t0 + 1e-15:
            event = pending.pop(0)
            if event.name == "load":
                load = cc.positive("load", event.value)
            elif event.name == "i_load":
                i_extra = cc.finite("i_load", event.value)
            elif event.name == "v_in":
                v_in = cc.positive("v_in", event.value)
            elif event.name == "reference":
                reference = cc.finite("reference", event.value)
            else:
                raise ValueError(f"unknown event {event.name!r}")
        if update_after:
            queue = queue[1:] + [queue[-1]]
        on_steps = queue[0] / cc.V_RAMP * steps   # the falling edge, in time steps from the start of the period
        sum_v = sum_i = 0.0
        for k in range(steps):
            v_out = plant.output(i_l, v_c, load, i_extra)
            if k == sample_step:
                errors = [reference - cc.SENSE_GAIN * v_out] + errors[:-1]
                value = sum(b * e for b, e in zip(difference.b, errors)) - sum(a * y for a, y in zip(difference.a, outputs))
                value = min(max(value, 0.0), cc.V_RAMP)
                outputs = [value] + outputs[:-1]
                queue[-1] = value
                if not update_after:
                    on_steps = value / cc.V_RAMP * steps
            if fine is not None:
                fine.append((t0 + k * h, v_out, k == sample_step))
            share = min(max(on_steps - k, 0.0), 1.0)
            before = i_l
            if 0.0 < share < 1.0:   # the falling edge lies inside this step: step up to it, then on from it
                i_l, v_c = plant.step(i_l, v_c, v_in, share * h, load, i_extra)
                i_l, v_c = plant.step(i_l, v_c, 0.0, (1.0 - share) * h, load, i_extra)
            else:
                i_l, v_c = plant.step(i_l, v_c, share * v_in, h, load, i_extra)
            # Means by the trapezoidal rule, so that they are of second order like the steps themselves.
            sum_v += 0.5 * (v_out + plant.output(i_l, v_c, load, i_extra))
            sum_i += 0.5 * (before + i_l)
        trace.time.append(t0 + plant.period)
        trace.v_out.append(sum_v / steps)
        trace.i_l.append(sum_i / steps)
        trace.control.append(queue[0])
    return trace


LOOPS = ("analogue", "naive", "redesigned")


def loop_difference(name: str, crossover: float = CROSSOVER, digital_crossover: float = DIGITAL_CROSSOVER, wanted_margin: float = WANTED_MARGIN,
                    sample_at: float = SAMPLE_AT) -> Difference:
    if name == "naive":
        return bilinear(shape_of(analogue_design(crossover)), PLANT.period)
    return bilinear(digital_design(digital_crossover, wanted_margin, delays(sample_at)["total"]), PLANT.period)


@functools.lru_cache(maxsize=None)
def step_response(name: str, crossover: float = CROSSOVER, digital_crossover: float = DIGITAL_CROSSOVER, wanted_margin: float = WANTED_MARGIN,
                  sample_at: float = SAMPLE_AT, load: float = STEP_LOAD) -> dict:
    """One of the three loops answering the load step: time from the step (s), per-period means of the output
    voltage (V), the control value (V), the level the loop regulates the mean to (V: the reference, less what the
    sample reads off the mean) and the mean of the last periods before the step (V)."""
    if name == "analogue":
        settle, level = SETTLE, PLANT.v_out * cc.SENSE_GAIN
        trace = cc.simulate(PLANT, analogue_design(crossover), SETTLE + AFTER, (cc.Event(SETTLE, "load", load),), switched=True, steps_per_period=STEPS, refine=False)
    else:
        settle, level = SETTLE_DIGITAL, PLANT.v_out * cc.SENSE_GAIN - reading(sample_at)
        trace = simulate_digital(loop_difference(name, crossover, digital_crossover, wanted_margin, sample_at), settle + AFTER,
                                 (cc.Event(settle, "load", load),), sample_at)
    first = int(round(settle / PLANT.period))
    before = trace.v_out[first - 10:first]
    return {"time": [(k + 1) * PLANT.period for k in range(len(trace.v_out) - first)], "v_out": trace.v_out[first:],
            "control": trace.control[first:], "level": level, "mean_before": sum(before) / len(before), "swing_before": max(before) - min(before)}


@functools.lru_cache(maxsize=None)
def timing_example(periods: int = 3, load: float = STEP_LOAD) -> dict:
    """The first periods after the load step in the redesigned loop, for the timing picture: the output voltage at
    every time step, the samples, the control value each period uses and the falling edge of each period.

    Times in s from the step, which falls on the start of a period and so on a sample."""
    fine: list = []
    difference = loop_difference("redesigned")
    trace = simulate_digital(difference, SETTLE_DIGITAL + periods * PLANT.period, (cc.Event(SETTLE_DIGITAL, "load", load),), fine=fine)
    first = int(round(SETTLE_DIGITAL / PLANT.period))
    rows = [(t - SETTLE_DIGITAL, value, sampled) for t, value, sampled in fine[(first - 1) * DIGITAL_STEPS:]]
    control = trace.control[first - 1:]
    return {"time": [t for t, _, _ in rows], "v_out": [value for _, value, _ in rows],
            "samples": [(t, value) for t, value, sampled in rows if sampled],
            "control": control, "edges": [(k - 1 + value / cc.V_RAMP) * PLANT.period for k, value in enumerate(control)],
            "level": PLANT.v_out * cc.SENSE_GAIN - reading(SAMPLE_AT)}


@functools.lru_cache(maxsize=None)
def analogue_dip(crossover: float = CROSSOVER, load: float = STEP_LOAD, steps: int = STEPS) -> dict:
    """The dip of the analogue loop, taken to a step size of zero.

    The per-period means of control_core.simulate approach their limit in proportion to the step size (60.55 mV at
    200 steps per period, 60.48 mV at 1600), so the dip at `steps` and at half as many steps are extrapolated:
    twice the finer value less the coarser one."""
    def dip(count: int) -> float:
        trace = cc.simulate(PLANT, analogue_design(crossover), SETTLE + 0.3e-3, (cc.Event(SETTLE, "load", load),), switched=True, steps_per_period=count, refine=False)
        return PLANT.v_out * cc.SENSE_GAIN - min(trace.v_out[int(round(SETTLE / PLANT.period)):])
    fine, coarse = dip(steps), dip(steps // 2)
    return {"at_the_default_step": fine, "at_half_as_many_steps": coarse, "extrapolated": 2.0 * fine - coarse}


def step_metrics(response: dict) -> dict:
    level, values = response["level"], response["v_out"]
    lowest = min(values)
    outside = [k for k, value in enumerate(values) if abs(value - level) > BAND]
    beyond = [abs(value - level) > BAND for value in values]
    excursions = sum(1 for k, out in enumerate(beyond) if out and (k == 0 or not beyond[k - 1]))
    return {"regulated_level": q(level, "V"),
            "mean_before_the_step": q(response["mean_before"], "V"),
            "swing_before_the_step": q(response["swing_before"], "V"),
            "dip": q(level - lowest, "V"),
            "time_of_dip": q(response["time"][values.index(lowest)], "s"),
            "overshoot": q(max(max(values) - level, 0.0), "V"),
            "recovery": q(response["time"][outside[-1]] + PLANT.period if outside else 0.0, "s"),
            "recovered_within_the_run": not outside or outside[-1] < len(values) - 1,
            "excursions_beyond_the_band": excursions,
            "control_reaches_limit": max(response["control"]) > 0.99 * cc.V_RAMP or min(response["control"]) < 0.01 * cc.V_RAMP}


def coefficients(difference: Difference) -> dict:
    out = {f"b{k}": x for k, x in enumerate(difference.b)}
    out.update({f"a{k + 1}": x for k, x in enumerate(difference.a)})
    return out


def delay_row(periods: float, crossover: float = CROSSOVER) -> dict:
    """The analogue design with a pure delay of so many switching periods: one step of the interactive figure."""
    delay = periods * PLANT.period
    shape = shape_of(analogue_design(crossover))
    found = read_margins(simple_loop(shape, delay))
    row = {"delay_periods": periods, "delay": q(delay, "s"), "phase_lost": q(phase_lost(found["crossover"], delay), "deg"),
           "phase_margin": q(found["phase_margin"], "deg"), "verdict": "stable" if found["phase_margin"] > 0.0 else "unstable",
           "exact_sampled_loop": None}
    if periods in REALISED:
        update_after = REALISED[periods]
        exact = read_margins(exact_loop(bilinear(shape, PLANT.period), 0.0, update_after), EXACT_STOP)
        row["exact_sampled_loop"] = {"sample_at": 0.0, "update_after_periods": update_after,
                                     "phase_margin": q(exact["phase_margin"], "deg"),
                                     "verdict": "stable" if exact["phase_margin"] > 0.0 else "unstable"}
    return row


def tool_comparison(shape: Shape, difference: Difference, period: float) -> dict:
    """The coefficients of the two-pole two-zero difference equation beside those of AIPE Electrical Design, if installed."""
    try:
        from aipe_electrical.control.controllers import tustin_2p2z
    except Exception as error:
        return {"executed": False, "reason": f"aipe_electrical with its control part is not installed ({type(error).__name__}); install it with: "
                "python -m pip install \"aipe-electrical[sim,core] @ git+https://github.com/AIPE-Labs/AIPE-Electrical-Design@v0.6.0\""}
    if len(shape.zeros) != 2 or len(shape.poles) != 1:
        return {"executed": False, "reason": "the tool's function takes an integrator, two zeros and one pole"}
    b, a = tustin_2p2z(2.0 * math.pi * shape.integrator, shape.zeros[0], shape.zeros[1], shape.poles[0], period)
    own, tool = list(difference.b) + list(difference.a), list(b) + list(a[1:])
    return {"executed": True, "package": "aipe-electrical", "function": "control.controllers.tustin_2p2z",
            "coefficients": {name: {"lab": x, "aipe_electrical": y} for name, x, y in zip(("b0", "b1", "b2", "a1", "a2"), own, tool)},
            "largest_difference": max(abs(x - y) for x, y in zip(own, tool))}


def analyse(crossover: float = CROSSOVER, digital_crossover: float = DIGITAL_CROSSOVER, wanted_margin: float = WANTED_MARGIN,
            sample_at: float = SAMPLE_AT, step_load: float = STEP_LOAD, simulate: bool = True) -> dict:
    cc.positive("crossover", crossover)
    cc.positive("step-load", step_load)
    if crossover >= PLANT.frequency / 2.0:
        raise ValueError("the crossover must lie below half the sampling frequency")
    period = PLANT.period
    timing = delays(sample_at)
    analogue = analogue_design(crossover)
    shape3 = shape_of(analogue)
    found = cc.margins(lambda s: cc.loop_gain(PLANT, analogue, s))
    no_delay = read_margins(simple_loop(shape3, 0.0))
    if abs(no_delay["phase_margin"] - found["phase_margin"]) > 1e-9 or abs(no_delay["crossover"] - found["crossover"]) > 1e-6:
        raise ValueError("internal check failed: with no delay the loop is not that of control_core")
    lost = phase_lost(found["crossover"], timing["total"])

    naive = bilinear(shape3, period)
    naive_margins = margin_rows(shape3, naive, sample_at, UPDATE_AFTER)
    redesign = digital_design(digital_crossover, wanted_margin, timing["total"])
    two_pole = bilinear(redesign, period)
    redesign_margins = margin_rows(redesign, two_pole, sample_at, UPDATE_AFTER)
    for name, difference, shape in (("naive", naive, shape3), ("redesigned", two_pole, redesign)):
        if abs(1.0 + sum(difference.a)) > 1e-9:
            raise ValueError(f"internal check failed: the {name} difference equation has no pole at z = 1")
        low = 2j * math.pi * 10.0
        if abs(difference(cmath.exp(low * period)) / shape(low) - 1.0) > 1e-3:
            raise ValueError(f"internal check failed: the {name} difference equation differs from its compensator at low frequency")
    at_crossover = abs(simple_loop(redesign, timing["total"])(2j * math.pi * digital_crossover))
    if abs(at_crossover - 1.0) > 1e-9 or abs(redesign_margins["simple_delay_model"]["phase_margin"]["value"] - wanted_margin) > 0.05:
        raise ValueError("internal check failed: the redesigned loop misses its crossover or its margin")
    for name, rows in (("naive", naive_margins), ("redesigned", redesign_margins)):
        if sample_at == SAMPLE_AT and crossover <= CROSSOVER and rows["difference"]["value"] > TOLERANCE:
            raise ValueError(f"internal check failed: the delay model and the sampled loop disagree about the {name} loop by more than {TOLERANCE} degrees")

    wave = ripple_wave()
    readings = [{"instant": name, "share_of_period": share, "reads": q(reading(share, wave), "V"),
                 "delay_to_the_edge": q(delays(share)["total"], "s") if share < 1.0 else None} for name, share in sample_instants()]
    mid_on = PLANT.duty / 2.0
    mid_naive = margin_rows(shape3, naive, mid_on, UPDATE_AFTER)
    alias = PLANT.frequency * abs(1.0 - 1.0 / ASYNCHRONOUS_RATIO) if ASYNCHRONOUS_RATIO < 2.0 else None

    cell = switching_cell.analyse(simulate=False)
    if abs(cell["buck"]["output_voltage"]["value"] - PLANT.v_out) > 1e-9 or abs(cell["buck"]["inductor_current"]["value"] - PLANT.current) > 1e-9:
        raise ValueError("internal check failed: the operating point differs from that of switching_cell.py")

    def describe(shape) -> dict:
        return {"integrator": q(shape.integrator, "Hz"), "zeros": [q(z, "Hz") for z in shape.zeros], "poles": [q(p, "Hz") for p in shape.poles]}

    result = {
        "model": "Voltage loop of a buck converter with a sampled compensator: a pure delay in the averaged model, the exact small-signal sampled loop, and a time simulation",
        "validation_status": "model",
        "inputs": {"crossover": q(crossover, "Hz"), "digital_crossover": q(digital_crossover, "Hz"), "wanted_margin": q(wanted_margin, "deg"),
                   "sample_at": sample_at, "update_after_periods": UPDATE_AFTER, "step_load": q(step_load, "Ohm")},
        "plant": {"v_in": q(PLANT.v_in, "V"), "v_out": q(PLANT.v_out, "V"), "duty": PLANT.duty, "switching_frequency": q(PLANT.frequency, "Hz"),
                  "period": q(period, "s"), "resonance": q(PLANT.resonance, "Hz"), "quality": q(PLANT.quality, ""), "esr_zero": q(PLANT.esr_zero, "Hz"),
                  "ramp": q(cc.V_RAMP, "V"), "sense_gain": q(cc.SENSE_GAIN, "")},
        "timing": {"computation": q(timing["computation"], "s"), "modulator": q(timing["modulator"], "s"), "total": q(timing["total"], "s"),
                   "total_in_periods": timing["total"] / period},
        "analogue": {**describe(shape3), "kind": analogue.kind, "crossover": q(found["crossover"], "Hz"), "phase_margin": q(found["phase_margin"], "deg")},
        "delay": {"phase_lost_at_crossover": q(lost, "deg"), "phase_margin_left": q(found["phase_margin"] - lost, "deg"),
                  "phase_lost_at_digital_crossover": q(phase_lost(digital_crossover, timing["total"]), "deg"),
                  "crossover_for_no_margin": q(found["phase_margin"] / (360.0 * timing["total"]), "Hz")},
        "naive": {"form": naive.name, "coefficients": coefficients(naive), **naive_margins},
        "redesigned": {**describe(redesign), "form": two_pole.name, "coefficients": coefficients(two_pole),
                       "boost_at_crossover": q(math.degrees(cmath.phase(redesign(2j * math.pi * digital_crossover))) + 90.0, "deg"),
                       "plant_phase_at_crossover": q(math.degrees(cmath.phase(PLANT.control_to_output(2j * math.pi * digital_crossover))), "deg"),
                       **redesign_margins},
        "forms": {name: bilinear(shape, period).name for name, shape in (
            ("integrator", Shape(1.0)), ("integrator and one zero (PI)", Shape(1.0, (1e3,))), ("type 2", Shape(1.0, (1e3,), (2e4,))),
            ("integrator, two zeros and one pole", Shape(1.0, (1e3, 1e3), (2e4,))), ("type 3", Shape(1.0, (1e3, 1e3), (2e4, 4e4))))},
        "discretisation": {"of": "redesigned", "at": [
            {"frequency": q(f, "Hz"),
             "magnitude_difference": q(cc.db(abs(two_pole(cmath.exp(2j * math.pi * f * period)) / redesign(2j * math.pi * f))), "dB"),
             "phase_difference": q(math.degrees(cmath.phase(two_pole(cmath.exp(2j * math.pi * f * period)) / redesign(2j * math.pi * f))), "deg")}
            for f in RESPONSE_AT]},
        "sampling": {"ripple_peak_to_peak": q(max(v for _, v in wave) - min(v for _, v in wave), "V"), "readings": readings,
                     "mean_output_above_reference": q(-reading(sample_at, wave), "V"),
                     "not_locked": {"sampling_period_in_switching_periods": ASYNCHRONOUS_RATIO, "alias_frequency": q(alias, "Hz"),
                                    "amplitude_peak_to_peak": q(max(v for _, v in wave) - min(v for _, v in wave), "V")},
                     "sample_at_mid_on_time": {"share_of_period": mid_on, "total_delay": q(delays(mid_on)["total"], "s"), "naive": mid_naive}},
        "against_delay": [delay_row(periods, crossover) for periods in DELAYS],
        "aipe_electrical": tool_comparison(redesign, two_pole, period),
        "assumptions": ASSUMED,
        "limitations": cc.LIMITATIONS + ["The processor's numbers are not rounded: no converter or timer resolution, so no limit cycle. No noise, no dead time."],
    }
    if simulate:
        steps = {}
        for name in LOOPS:
            response = step_response(name, crossover, digital_crossover, wanted_margin, sample_at, step_load)
            steps[name] = step_metrics(response)
        limit = analogue_dip(crossover, step_load)
        if abs(limit["at_the_default_step"] - steps["analogue"]["dip"]["value"]) > 1e-9:
            raise ValueError("internal check failed: the analogue loop gives two different dips at one step size")
        steps["analogue"]["dip_at_the_default_step"] = steps["analogue"]["dip"]
        steps["analogue"]["dip"] = q(limit["extrapolated"], "V")
        for name, rows in (("naive", naive_margins), ("redesigned", redesign_margins)):
            # The simulated loop holds its mean where the exact ripple says a sample at this instant puts it
            # (a loop with next to no margin, or none, does not hold still and is not asked to).
            if rows["exact_sampled_loop"]["phase_margin"]["value"] < 5.0:
                continue
            if abs(steps[name]["mean_before_the_step"]["value"] - steps[name]["regulated_level"]["value"]) > 0.3e-3 or steps[name]["swing_before_the_step"]["value"] > 0.3e-3:
                raise ValueError(f"internal check failed: the mean output of the {name} loop is not where the sample puts it")
        offset = steps["redesigned"]["mean_before_the_step"]["value"] - PLANT.v_out * cc.SENSE_GAIN
        result["load_step"] = {"current_before": q(PLANT.current, "A"), "current_after": q(PLANT.v_out / step_load, "A"), "band": q(BAND, "V"),
                               "read_on": "means of the output voltage over each switching period, counted from the level the loop regulates the mean to",
                               **steps, "mean_output_above_reference_in_the_simulation": q(offset, "V")}
    else:
        result["load_step"] = {"executed": False, "reason": "--no-simulation"}
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--crossover", type=float, default=CROSSOVER)
    parser.add_argument("--digital-crossover", type=float, default=DIGITAL_CROSSOVER)
    parser.add_argument("--wanted-margin", type=float, default=WANTED_MARGIN)
    parser.add_argument("--sample-at", type=float, default=SAMPLE_AT)
    parser.add_argument("--step-load", type=float, default=STEP_LOAD)
    parser.add_argument("--no-simulation", action="store_true")
    args = parser.parse_args()
    return analyse(args.crossover, args.digital_crossover, args.wanted_margin, args.sample_at, args.step_load, simulate=not args.no_simulation)


if __name__ == "__main__":
    cc.run_cli(main)
