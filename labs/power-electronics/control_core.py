"""Shared model of the modelling and control lessons: the 24 V to 12 V converter as a plant, its loop and its simulations.

One design carries the lessons on modelling and control. It is the switching cell of
labs/power-electronics/switching_cell.py read as a buck converter (24 V in, duty cycle 0.5, 150 uH, 100 uF,
4.8 Ohm, 100 kHz), with what a control loop adds, all of it assumed and describing no product:

    ESR         0.05 Ohm   series resistance of the output capacitor
    V_RAMP      2.0 V      peak of the sawtooth of the pulse-width modulator
    SENSE_GAIN  1.0        the output voltage is compared with a reference of its own size

This module holds no lesson of its own. It gives the labs of those lessons

    Plant               the averaged small-signal transfer functions of the converter and one time step of its circuit
    Compensator         integrator, type 2 or type 3, as a transfer function and as a state-space block
    design_type3 ...    the placement rule the lessons teach (zeros on the resonance, poles on the ESR zero and at half
                        the switching frequency, gain for the wanted crossover)
    sweep, margins      frequency response and stability margins of any transfer function
    simulate            the closed voltage loop in time: the switched circuit with its modulator, or its average
    measure_switched    one point of a frequency response measured on the switched circuit, with no averaging in it

Standard library only. Every result is a model result: nothing here was measured.
"""
from __future__ import annotations

import cmath
import math
from dataclasses import dataclass, field, replace

V_IN = 24.0          # V
DUTY = 0.5
INDUCTANCE = 150e-6  # H
CAPACITANCE = 100e-6 # F
LOAD = 4.8           # Ohm
FREQUENCY = 100e3    # Hz
ESR = 0.05           # Ohm, assumed
V_RAMP = 2.0         # V, assumed
SENSE_GAIN = 1.0     # assumed
ASSUMED = ["Capacitor series resistance of 0.05 Ohm, modulator ramp of 2 V and a sensing gain of one: assumed, describing no product.",
           "Ideal switches conducting both ways (the inductor current never stops), a lossless inductor, a resistive load."]
LIMITATIONS = ["A model result: an averaged small-signal model and a time-stepping simulation of ideal elements, not a measurement."]


def q(value: float, unit: str) -> dict:
    return {"value": value, "unit": unit}


def finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number, got {value!r}")
    return float(value)


def positive(name: str, value: float) -> float:
    if finite(name, value) <= 0.0:
        raise ValueError(f"{name} must be positive, got {value!r}")
    return float(value)


def run_cli(main_function) -> None:
    """Print the lab result as JSON; on invalid input print 'error: ...' to stderr and exit with code 2."""
    import json
    import sys
    try:
        result = main_function()
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(2)
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False, allow_nan=False)
    sys.stdout.write("\n")


def db(magnitude: float) -> float:
    return 20.0 * math.log10(magnitude)


@dataclass(frozen=True)
class Plant:
    """The buck converter around its operating point. Small-signal quantities are functions of s = j 2 pi f."""
    v_in: float = V_IN
    duty: float = DUTY
    inductance: float = INDUCTANCE
    capacitance: float = CAPACITANCE
    load: float = LOAD
    frequency: float = FREQUENCY
    esr: float = ESR

    def __post_init__(self):
        for name in ("v_in", "inductance", "capacitance", "load", "frequency"):
            positive(name.replace("_", "-"), getattr(self, name))
        if finite("esr", self.esr) < 0.0:
            raise ValueError("esr must not be negative")
        if isinstance(self.duty, bool) or not isinstance(self.duty, (int, float)) or not 0.0 < self.duty < 1.0:
            raise ValueError("duty must lie between 0 and 1")

    # ---- operating point and the quantities that name the corners
    @property
    def v_out(self) -> float:
        return self.duty * self.v_in

    @property
    def current(self) -> float:
        return self.v_out / self.load

    @property
    def period(self) -> float:
        return 1.0 / self.frequency

    @property
    def resonance(self) -> float:
        """Frequency of the pole pair, in Hz."""
        return 1.0 / (2.0 * math.pi * math.sqrt(self.inductance * self.capacitance * (1.0 + self.esr / self.load)))

    @property
    def characteristic_resistance(self) -> float:
        return math.sqrt(self.inductance / self.capacitance)

    @property
    def quality(self) -> float:
        """Q of the pole pair: the load and the capacitor's series resistance both damp it."""
        w0 = 2.0 * math.pi * self.resonance
        return 1.0 / (w0 * (self.inductance / self.load + self.esr * self.capacitance))

    @property
    def quality_from_load_alone(self) -> float:
        return self.load / self.characteristic_resistance

    @property
    def esr_zero(self) -> float:
        """Frequency of the zero of the capacitor branch, in Hz (infinite without series resistance)."""
        return math.inf if self.esr == 0.0 else 1.0 / (2.0 * math.pi * self.esr * self.capacitance)

    # ---- transfer functions
    def load_branch(self, s: complex) -> complex:
        """Impedance of the capacitor (with its series resistance) in parallel with the load."""
        z_c = self.esr + 1.0 / (s * self.capacitance)
        return z_c * self.load / (z_c + self.load)

    def filter_gain(self, s: complex) -> complex:
        """Switch-node average to output voltage: the divider of inductor and load branch."""
        z = self.load_branch(s)
        return z / (s * self.inductance + z)

    def control_to_output(self, s: complex) -> complex:
        """G_vd: output voltage per unit of duty cycle, in V."""
        return self.v_in * self.filter_gain(s)

    def line_to_output(self, s: complex) -> complex:
        """G_vg: output voltage per volt of input voltage."""
        return self.duty * self.filter_gain(s)

    def control_to_inductor_current(self, s: complex) -> complex:
        """G_id: inductor current per unit of duty cycle, in A."""
        return self.v_in / (s * self.inductance + self.load_branch(s))

    def output_impedance(self, s: complex) -> complex:
        """Open-loop output impedance, in Ohm: inductor in parallel with the load branch."""
        z, zl = self.load_branch(s), s * self.inductance
        return z * zl / (z + zl)

    def input_impedance(self, s: complex) -> complex:
        """Open-loop input impedance at constant duty cycle, in Ohm."""
        return (s * self.inductance + self.load_branch(s)) / (self.duty * self.duty)

    def factored_control_to_output(self, s: complex) -> complex:
        """G_vd written in factored form from its named corners; equals control_to_output exactly."""
        w0, wz = 2.0 * math.pi * self.resonance, 2.0 * math.pi * self.esr_zero
        zero = 1.0 if math.isinf(wz) else 1.0 + s / wz
        return self.v_in * zero / (1.0 + s / (self.quality * w0) + (s / w0) ** 2)

    # ---- the circuit in time
    def output(self, i_l: float, v_c: float, load: float | None = None, i_load: float = 0.0) -> float:
        """Output voltage from the inductor current and the voltage inside the capacitor; i_load is an extra load current."""
        r = self.load if load is None else load
        i_c = (i_l - i_load - v_c / r) / (1.0 + self.esr / r)
        return v_c + self.esr * i_c

    def rates(self, i_l: float, v_c: float, v_switch: float, load: float, i_load: float) -> tuple[float, float]:
        i_c = (i_l - i_load - v_c / load) / (1.0 + self.esr / load)
        return (v_switch - v_c - self.esr * i_c) / self.inductance, i_c / self.capacitance

    def step(self, i_l: float, v_c: float, v_switch: float, h: float, load: float | None = None, i_load: float = 0.0) -> tuple[float, float]:
        """One step of the circuit with the switch-node voltage held: a predictor and a corrector (second order)."""
        r = self.load if load is None else load
        di, dv = self.rates(i_l, v_c, v_switch, r, i_load)
        di2, dv2 = self.rates(i_l + h * di, v_c + h * dv, v_switch, r, i_load)
        return i_l + 0.5 * h * (di + di2), v_c + 0.5 * h * (dv + dv2)


@dataclass(frozen=True)
class Compensator:
    """An integrator with up to two zeros and two poles: G_c(s) = (w_i / s) prod(1 + s/w_z) / prod(1 + s/w_p).

    No zero and no pole is a plain integrator, one of each a type 2, two of each a type 3. Frequencies in Hz.
    """
    integrator: float                  # frequency at which the integrator alone has gain one, in Hz
    zeros: tuple[float, ...] = ()
    poles: tuple[float, ...] = ()

    def __post_init__(self):
        positive("integrator frequency", self.integrator)
        if len(self.zeros) != len(self.poles) or len(self.zeros) > 2:
            raise ValueError("a compensator has as many poles as zeros, two at most")
        for value in self.zeros + self.poles:
            positive("corner frequency", value)

    @property
    def kind(self) -> str:
        return ("integrator", "type 2", "type 3")[len(self.zeros)]

    def __call__(self, s: complex) -> complex:
        out = 2.0 * math.pi * self.integrator / s
        for zero, pole in zip(self.zeros, self.poles):
            out *= (1.0 + s / (2.0 * math.pi * zero)) / (1.0 + s / (2.0 * math.pi * pole))
        return out

    def scaled(self, factor: float) -> "Compensator":
        return replace(self, integrator=self.integrator * positive("gain factor", factor))

    def phase_boost(self, frequency: float) -> float:
        """Phase the zeros and poles add to the integrator's minus 90 degrees at a frequency, in degrees."""
        return math.degrees(cmath.phase(self(2j * math.pi * frequency))) + 90.0

    # ---- state-space form: lead-lag sections first, the integrator last, so that the output is continuous
    def start(self, output: float) -> list[float]:
        """State with a constant output and zero error: the lags, the integrator and the last input of each stage."""
        return [0.0] * len(self.zeros) + [output] + [0.0] * (len(self.zeros) + 1)

    def advance(self, state: list[float], error: float, h: float, low: float = -math.inf, high: float = math.inf) -> float:
        """Advance by one step to the given error; the integrator is held inside [low, high]. Returns the output.

        Each stage takes its input as the mean of the value at the start and at the end of the step (second order).
        """
        count = len(self.zeros)
        last = state[count + 1:]
        u = error
        for k, (zero, pole) in enumerate(zip(self.zeros, self.poles)):
            w_p = 2.0 * math.pi * pole
            mean = 0.5 * (u + last[k])
            last[k] = u
            lag = state[k] + (mean - state[k]) * (1.0 - math.exp(-w_p * h))
            state[k] = lag
            u = lag + (pole / zero) * (u - lag)
        mean = 0.5 * (u + last[count])
        last[count] = u
        state[count] = min(max(state[count] + h * 2.0 * math.pi * self.integrator * mean, low), high)
        state[count + 1:] = last
        return state[count]


def loop_gain(plant: Plant, compensator: Compensator, s: complex, ramp: float = V_RAMP, sense: float = SENSE_GAIN) -> complex:
    """T(s) of the voltage loop: sensing, compensator, modulator (1 / ramp) and plant."""
    return sense * compensator(s) * plant.control_to_output(s) / ramp


def gain_for_crossover(plant: Plant, shape: Compensator, crossover: float, ramp: float = V_RAMP, sense: float = SENSE_GAIN) -> Compensator:
    """The compensator of the given shape whose loop gain has magnitude one at the crossover frequency."""
    return shape.scaled(1.0 / abs(loop_gain(plant, shape, 2j * math.pi * positive("crossover", crossover), ramp, sense)))


def design_integrator(plant: Plant, crossover: float) -> Compensator:
    return gain_for_crossover(plant, Compensator(1.0), crossover)


def design_type2(plant: Plant, crossover: float) -> Compensator:
    """One zero on the resonance and one pole on the zero of the capacitor branch (or at half the switching frequency)."""
    pole = min(plant.esr_zero, plant.frequency / 2.0)
    return gain_for_crossover(plant, Compensator(1.0, (plant.resonance,), (pole,)), crossover)


def design_type3(plant: Plant, crossover: float) -> Compensator:
    """The rule of the lesson: both zeros on the resonance, one pole on the zero of the capacitor branch, one pole at
    half the switching frequency, and the gain that puts the crossover where it is wanted."""
    first = min(plant.esr_zero, plant.frequency / 2.0)
    return gain_for_crossover(plant, Compensator(1.0, (plant.resonance, plant.resonance), (first, plant.frequency / 2.0)), crossover)


def log_frequencies(start: float, stop: float, per_decade: int = 200) -> list[float]:
    count = max(2, int(round(per_decade * math.log10(stop / start))) + 1)
    return [start * (stop / start) ** (k / (count - 1)) for k in range(count)]


def sweep(function, frequencies) -> list[dict]:
    """Magnitude in dB and unwrapped phase in degrees of function(s) over ascending frequencies."""
    rows, previous, turns = [], None, 0.0
    for f in frequencies:
        value = function(2j * math.pi * f)
        phase = math.degrees(cmath.phase(value))
        if previous is not None:
            while phase + turns - previous > 180.0:
                turns -= 360.0
            while phase + turns - previous < -180.0:
                turns += 360.0
        previous = phase + turns
        rows.append({"frequency": f, "magnitude_db": db(abs(value)), "phase_deg": previous})
    return rows


def _crossings(rows: list[dict], key: str, level: float) -> list[float]:
    """Frequencies at which a column of a sweep crosses a level (interpolated on the logarithm of frequency)."""
    out = []
    for a, b in zip(rows, rows[1:]):
        ya, yb = a[key] - level, b[key] - level
        if ya == 0.0:
            out.append(a["frequency"])
        elif ya * yb < 0.0:
            share = ya / (ya - yb)
            out.append(a["frequency"] * (b["frequency"] / a["frequency"]) ** share)
    return out


def _at(rows: list[dict], key: str, frequency: float) -> float:
    for a, b in zip(rows, rows[1:]):
        if a["frequency"] <= frequency <= b["frequency"]:
            share = math.log(frequency / a["frequency"]) / math.log(b["frequency"] / a["frequency"])
            return a[key] + share * (b[key] - a[key])
    raise ValueError("frequency outside the sweep")


def margins(function, start: float = 10.0, stop: float = FREQUENCY / 2.0, per_decade: int = 400) -> dict:
    """Crossover frequency, phase margin and gain margin of a loop gain T(s), read as a stable-plant Bode criterion.

    The phase is counted from the low-frequency end of the sweep, where an integrating loop sits at minus 90 degrees.
    The crossover is the highest frequency at which the magnitude passes through one. The gain margin is taken at
    the first frequency above nothing at which the phase passes minus 180 degrees; None where it never does below
    the end of the sweep.
    """
    rows = sweep(function, log_frequencies(start, stop, per_decade))
    offset = 360.0 * round((rows[0]["phase_deg"] + 90.0) / 360.0)  # an integrating loop starts near -90 degrees
    for row in rows:
        row["phase_deg"] -= offset
    unity = _crossings(rows, "magnitude_db", 0.0)
    if not unity:
        return {"crossover": None, "phase_margin": None, "gain_margin_db": None, "gain_margin_frequency": None, "crossings": 0, "rows": rows}
    crossover = unity[-1]
    phase_margin = 180.0 + _at(rows, "phase_deg", crossover)
    minus_180 = _crossings(rows, "phase_deg", -180.0)
    gain_margin = None if not minus_180 else -_at(rows, "magnitude_db", minus_180[-1])
    return {"crossover": crossover, "phase_margin": phase_margin, "gain_margin_db": gain_margin,
            "gain_margin_frequency": minus_180[-1] if minus_180 else None, "crossings": len(unity), "rows": rows}


@dataclass
class Event:
    """A change during a simulation: at `time` (s) the named quantity takes the given value.

    name: 'load' (Ohm), 'i_load' (extra load current, A), 'v_in' (V) or 'reference' (V).
    """
    time: float
    name: str
    value: float


@dataclass
class Trace:
    time: list[float] = field(default_factory=list)
    v_out: list[float] = field(default_factory=list)
    i_l: list[float] = field(default_factory=list)
    control: list[float] = field(default_factory=list)


def simulate(plant: Plant, compensator: Compensator | None, duration: float, events: tuple[Event, ...] = (), switched: bool = True,
             steps_per_period: int = 200, ramp: float = V_RAMP, sense: float = SENSE_GAIN, duty: float | None = None,
             record_every: int | None = None, duty_wave=None, refine: bool = True) -> Trace:
    """The converter in time (see _simulate_once for the model), with its per-period samples freed of the step size.

    What is left of the time step in a result is of first order and small. With `refine` (the default) and samples
    taken once per period, the run is made twice, at half the number of steps and at the full number, and each
    sample is extrapolated to a step of zero from the two: twice the finer value less the coarser. A dip then keeps
    its printed digits when the step is made finer. A trace recorded within the period (record_every) is one run.
    """
    if record_every or not refine or steps_per_period % 2:
        return _simulate_once(plant, compensator, duration, events, switched, steps_per_period, ramp, sense, duty, record_every, duty_wave)
    coarse = _simulate_once(plant, compensator, duration, events, switched, steps_per_period // 2, ramp, sense, duty, None, duty_wave)
    fine = _simulate_once(plant, compensator, duration, events, switched, steps_per_period, ramp, sense, duty, None, duty_wave)
    both = lambda a, b: [2.0 * y - x for x, y in zip(a, b)]
    return Trace(time=fine.time, v_out=both(coarse.v_out, fine.v_out), i_l=both(coarse.i_l, fine.i_l), control=both(coarse.control, fine.control))


def _simulate_once(plant: Plant, compensator: Compensator | None, duration: float, events: tuple[Event, ...] = (), switched: bool = True,
             steps_per_period: int = 200, ramp: float = V_RAMP, sense: float = SENSE_GAIN, duty: float | None = None,
             record_every: int | None = None, duty_wave=None) -> Trace:
    """The converter in time, from its steady state, with the voltage loop closed (or open: compensator None).

    switched=True steps the circuit with its two switch states and a trailing-edge modulator: the upper switch is on
    from the start of each period until the sawtooth passes the control voltage, once per period. switched=False
    applies the duty cycle as a continuous quantity: the averaged model. The control voltage is held between zero
    and the ramp peak. Samples are recorded once per period (the mean over the period for the switched circuit)
    unless record_every gives a number of steps. duty_wave(t), if given, replaces the open-loop duty cycle.
    """
    positive("duration", duration)
    h = plant.period / steps_per_period
    periods = int(round(duration / plant.period))
    v_in, load, i_extra, reference = plant.v_in, plant.load, 0.0, plant.v_out * sense
    open_duty = plant.duty if duty is None else duty
    i_l, v_c = plant.current, plant.v_out  # steady state of the averaged circuit, without ripple: the switched circuit starts slightly off its periodic state and rings at the resonance until that has died out
    state = None if compensator is None else compensator.start(open_duty * ramp)
    control = (open_duty if duty_wave is None else min(max(duty_wave(0.0), 0.0), 1.0)) * ramp
    pending = sorted(events, key=lambda e: e.time)
    trace = Trace()
    for period in range(periods):
        t0 = period * plant.period
        while pending and pending[0].time <= t0 + 1e-15:
            event = pending.pop(0)
            if event.name == "load":
                load = positive("load", event.value)
            elif event.name == "i_load":
                i_extra = finite("i_load", event.value)
            elif event.name == "v_in":
                v_in = positive("v_in", event.value)
            elif event.name == "reference":
                reference = finite("reference", event.value)
            else:
                raise ValueError(f"unknown event {event.name!r}")
        latched_off = False
        sum_v = sum_i = 0.0
        for k in range(steps_per_period):
            v_out = plant.output(i_l, v_c, load, i_extra)
            before, i_before = control, i_l
            if compensator is not None:
                control = compensator.advance(state, reference - sense * v_out, h, 0.0, ramp)
            elif duty_wave is not None:
                control = min(max(duty_wave(t0 + (k + 1) * h), 0.0), 1.0) * ramp  # its value at the end of the step
            if not switched:
                share = control / ramp
            else:
                # The control voltage moves from `before` to `control` over the step, the sawtooth from r0 to r1.
                r0, r1 = ramp * k / steps_per_period, ramp * (k + 1) / steps_per_period
                if latched_off or before <= r0:
                    share, latched_off = 0.0, True
                elif control >= r1:
                    share = 1.0
                else:
                    share, latched_off = (before - r0) / ((r1 - r0) - (control - before)), True
            if switched and 0.0 < share < 1.0:
                # The step that holds the switching instant is taken in its two parts, each with its own switch state.
                i_l, v_c = plant.step(i_l, v_c, v_in, share * h, load, i_extra)
                i_l, v_c = plant.step(i_l, v_c, 0.0, (1.0 - share) * h, load, i_extra)
            else:
                i_l, v_c = plant.step(i_l, v_c, share * v_in, h, load, i_extra)
            # Period means by the trapezoidal rule: the value at the start and at the end of each step.
            sum_v += 0.5 * (v_out + plant.output(i_l, v_c, load, i_extra))
            sum_i += 0.5 * (i_before + i_l)
            if record_every and k % record_every == 0:
                trace.time.append(t0 + k * h)
                trace.v_out.append(v_out)
                trace.i_l.append(i_l)
                trace.control.append(control)
        if not record_every:
            trace.time.append(t0 + plant.period)
            trace.v_out.append(sum_v / steps_per_period)
            trace.i_l.append(sum_i / steps_per_period)
            trace.control.append(control)
    return trace


def measure_switched(plant: Plant, frequency: float, amplitude: float = 0.02, settle_periods: int = 4, measure_periods: int = 2,
                     steps_per_period: int = 100) -> complex:
    """One point of the control-to-output response, measured on the switched circuit in open loop.

    The duty cycle is wobbled by a sine of the given amplitude at a frequency that divides the switching frequency;
    the output is correlated with that sine over whole periods of it. Nothing of the averaged model is used.
    Returns the complex ratio of output voltage to duty cycle, in V.
    """
    ratio = plant.frequency / positive("frequency", frequency)
    if abs(ratio - round(ratio)) > 1e-9 or ratio < 4.0:
        raise ValueError("the test frequency must divide the switching frequency at least four times")
    per = int(round(ratio))  # switching periods per period of the test signal
    w = 2.0 * math.pi * frequency
    # Let the resonance die out first: at least several of its time constants, in whole periods of the test signal.
    decay = 2.0 * plant.quality / (2.0 * math.pi * plant.resonance)
    settle = max(settle_periods, math.ceil(9.0 * decay * frequency))
    total = (settle + measure_periods) * per
    trace = simulate(plant, None, total * plant.period, switched=True, steps_per_period=steps_per_period,
                     duty_wave=lambda t: plant.duty + amplitude * math.sin(w * t), record_every=1)
    first = settle * per * steps_per_period
    real = imag = 0.0
    samples = trace.v_out[first:]
    for t, v in zip(trace.time[first:], samples):
        real += v * math.sin(w * t)
        imag += v * math.cos(w * t)
    return complex(2.0 * real / len(samples), 2.0 * imag / len(samples)) / amplitude
