"""Lab - Cascaded loops, limits and anti-windup: a voltage loop around a current loop on the 24 V to 12 V converter.

Purpose
    Close an inner loop on the averaged inductor current with a PI controller (average current control), then an
    outer voltage loop with a second PI controller whose output is the current reference. Read both margins, see
    what the outer loop loses when its crossover approaches the inner one, limit the current reference and watch
    an overload with and without that limit, and compare three ways of treating the outer integrator while the
    reference sits on its limit: nothing, clamping (conditional integration) and back-calculation.

Inputs (SI units)
    --inner-crossover   crossover frequency of the current loop, in Hz (default 10e3)
    --outer-crossover   crossover frequency of the voltage loop, in Hz (default 2e3)
    --current-limit     upper limit of the current reference, in A (default 4.0, assumed)
    --overload-load     load resistance during the overload, in Ohm (default 2.0)
    --overload-time     duration of the overload, in s (default 2e-3)
    --tracking-time     time constant T_t of the back-calculation, in s (default 1e-4, assumed)
    --no-measurement    skip the response of the closed current loop measured on the switched circuit

    The converter is the one of labs/power-electronics/control_core.py and is not an input: 24 V in, duty cycle
    0.5, 150 uH, 100 uF with 0.05 Ohm in series, 4.8 Ohm, 100 kHz.

Assumptions
    The converter of control_core.py: ideal switches conducting both ways, a lossless inductor, a resistive load.
    Both controllers work in physical units: the outer one turns volts of error into amperes of reference, the
    inner one amperes of error into duty cycle; sensing gains and the modulator ramp are folded into the gains.
    Each PI has its zero at a fifth of its crossover. The current reference is held between 0 A and the current
    limit, the duty cycle between 0 and 1; the inner integrator is always clamped. Continuous controllers: no
    sampling, no computation delay (the lesson on digital control adds them). All of this is assumed and
    describes no product.

Outputs (JSON)
    inner            gains, zero, crossover, phase margin and bandwidth of the current loop; its closed-loop response
                     at a few frequencies, as the model gives it and as measured on the switched circuit
    outer_plant      what the voltage loop controls: low-frequency gain, pole and zero of load and capacitor branch
    outer            gains, zero, integral time, crossover and margins of the voltage loop, and the phase it loses
                     to the closed current loop at its crossover
    separation       the rows of the interactive figure: for each outer crossover the margin, the lag of the inner
                     loop, the overshoot of a small step of the reference and the dip of the load step
    load_step        2.5 A to 3 A: the cascade against the single type-3 voltage loop of control_core.py
    overload         the load falls to the overload resistance: inductor current and output voltage with the single
                     voltage loop (no current limit) and with the cascade
    windup           the overload removed again, with no anti-windup, clamping and back-calculation: overshoot,
                     recovery time, the largest value of the integrator; and back-calculation against T_t

    Time-domain values are read on the means over each switching period of a simulation of the switched circuit
    (trailing-edge modulator, as in control_core.simulate), so the switching ripple is not in them; the largest
    instantaneous inductor current of the overload is given beside its mean. Every run is made at two time steps
    and extrapolated to a step of zero, as control_core.simulate does. The overshoot of the reference step (0.1 V)
    is that of the averaged circuit, the model the phase margins belong to; for the fastest outer loop the
    overshoot on the switched circuit, where the ripple passes through both gains, is given beside it. Events
    happen at the start of a switching period. The recovery of the load step is the time after which the mean
    stays within 5 mV of the reference (two periods after the last one outside, as in the other control labs); the
    recovery after the overload is the end of the last period whose mean lies outside 1 % of the reference. The
    controllers read the instantaneous inductor current and output voltage, ripple included.

Validation performed by the script
    Each loop gain has magnitude one at its crossover and passes through one only once. The phase margin of the
    outer loop equals 180 degrees plus the phase of controller and load branch less the lag of the closed current
    loop. The operating point equals that of labs/power-electronics/switching_cell.py. The averaged circuit under
    the same controllers gives the same dip of the load step within 2 %. During the overload the current
    reference sits on its limit and the mean inductor current settles on it; the output settles at limit times
    overload resistance. The tests repeat the simulations with half the time step and find the printed digits unchanged.

Limits
    A model result, not a measurement: averaged small-signal loop gains and a time-stepping simulation of ideal
    elements with continuous controllers. No sensing noise, no delay, no minimum on-time. No AIPE tool and no
    circuit solver is used.

Reproduce
    python labs/power-electronics/control_cascaded.py
    python labs/power-electronics/control_cascaded.py --outer-crossover 7e3
    python labs/power-electronics/control_cascaded.py --tracking-time 4e-4 --no-measurement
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
INNER_CROSSOVER = 10e3      # Hz
OUTER_CROSSOVER = 2e3       # Hz
ZERO_RATIO = 5.0            # a PI zero lies at its crossover divided by this
CURRENT_LIMIT = 4.0         # A, assumed
LOWER_LIMIT = 0.0           # A, assumed: the converter is not asked to take current back from its output
OVERLOAD_LOAD = 2.0         # Ohm
OVERLOAD_TIME = 2e-3        # s
TRACKING_TIME = 1e-4        # s, assumed
TRACKING_TIMES = (1e-4, 4e-4, 4e-3)                   # s, the sweep of the back-calculation
OUTER_CROSSOVERS = (500.0, 1e3, 2e3, 3e3, 5e3, 7e3, 10e3)   # Hz, the steps of the interactive figure
SCHEMES = ("none", "clamping", "back-calculation")
WANTED_MARGIN = 60.0        # degrees, the margin the voltage-mode lesson asks for
STEP_LOAD = 4.0             # Ohm: 2.5 A to 3 A, the load step of the control lessons
REFERENCE_STEP = 0.1        # V
BAND = 0.005                # V, recovery band of the load step (as in the other control labs)
RECOVERY_SHARE = 0.01       # recovery band after the overload, as a share of the reference
MEASURE_AT = (1e3, 2e3, 5e3, 10e3, 20e3)                    # Hz; each divides the switching frequency
STEPS_PER_PERIOD = 100
AVERAGED_STEPS = 20         # steps per period of the averaged circuit, which has no switching instant to resolve
ASSUMED = cc.ASSUMED + [
    "Current limit of 4 A, lower limit of 0 A and tracking time of 0.1 ms: assumed, describing no product.",
    "Both PI controllers have their zero at a fifth of their crossover; controllers are continuous, without sampling or delay; gains in physical units (A/V and 1/A).",
]


@dataclass(frozen=True)
class PI:
    """K_p (1 + w_z / s): proportional gain and the frequency of its zero in Hz. The integral gain is K_p w_z."""
    gain: float
    zero: float

    @property
    def integral_gain(self) -> float:
        return self.gain * 2.0 * math.pi * self.zero

    @property
    def integral_time(self) -> float:
        return 1.0 / (2.0 * math.pi * self.zero)

    def __call__(self, s: complex) -> complex:
        return self.gain * (1.0 + 2.0 * math.pi * self.zero / s)


@dataclass(frozen=True)
class Design:
    inner: PI   # amperes of error to duty cycle, in 1/A
    outer: PI   # volts of error to amperes of reference, in A/V


def inner_loop_gain(inner: PI, s: complex, plant: cc.Plant = PLANT) -> complex:
    return inner(s) * plant.control_to_inductor_current(s)


def closed_inner(inner: PI, s: complex, plant: cc.Plant = PLANT) -> complex:
    """Inductor current per ampere of reference with the current loop closed."""
    t = inner_loop_gain(inner, s, plant)
    return t / (1.0 + t)


def outer_plant(inner: PI, s: complex, plant: cc.Plant = PLANT) -> complex:
    """Output voltage per ampere of current reference: the closed current loop feeding load and capacitor branch."""
    return closed_inner(inner, s, plant) * plant.load_branch(s)


def outer_loop_gain(design: Design, s: complex, plant: cc.Plant = PLANT) -> complex:
    return design.outer(s) * outer_plant(design.inner, s, plant)


def design_inner(crossover: float, plant: cc.Plant = PLANT) -> PI:
    shape = PI(1.0, crossover / ZERO_RATIO)
    return PI(1.0 / abs(inner_loop_gain(shape, 2j * math.pi * crossover, plant)), shape.zero)


def design_outer(inner: PI, crossover: float, plant: cc.Plant = PLANT) -> PI:
    shape = PI(1.0, crossover / ZERO_RATIO)
    return PI(1.0 / abs(outer_loop_gain(Design(inner, shape), 2j * math.pi * crossover, plant)), shape.zero)


def design(inner_crossover: float = INNER_CROSSOVER, outer_crossover: float = OUTER_CROSSOVER) -> Design:
    inner = design_inner(inner_crossover)
    return Design(inner, design_outer(inner, outer_crossover))


def lag(inner: PI, frequency: float) -> float:
    """Phase by which the closed current loop lags its reference at a frequency, in degrees."""
    return -math.degrees(cmath.phase(closed_inner(inner, 2j * math.pi * frequency)))


@dataclass
class Trace:
    """Means over each switching period; reference, integrator and duty cycle as they stand at its end."""
    time: list
    v_out: list
    i_l: list
    i_ref: list
    integrator: list
    duty: list
    i_peak: list      # the largest instantaneous inductor current of each period
    end: tuple = ()   # the state after the last step


def simulate(design_: Design, periods: int, events: tuple = (), scheme: str = "clamping", tracking_time: float = TRACKING_TIME,
             limit: float = CURRENT_LIMIT, switched: bool = True, steps_per_period: int = STEPS_PER_PERIOD, reference_wave=None,
             probe=None, start: tuple | None = None, plant: cc.Plant = PLANT, refine: bool = True) -> Trace:
    """The cascade in time (see simulate_once), with what the time step leaves in a result taken out to first order:
    with `refine` the run is made at half the number of steps and at the full number, and every recorded value is
    extrapolated to a step of zero from the two (twice the finer less the coarser), as control_core.simulate does.
    A printed value then keeps its digits when the step is made finer. A run with a probe or a given start is one run."""
    if not refine or probe is not None or start is not None or steps_per_period % 2:
        return simulate_once(design_, periods, events, scheme, tracking_time, limit, switched, steps_per_period, reference_wave, probe, start, plant)
    coarse = simulate_once(design_, periods, events, scheme, tracking_time, limit, switched, steps_per_period // 2, reference_wave, None, None, plant)
    fine = simulate_once(design_, periods, events, scheme, tracking_time, limit, switched, steps_per_period, reference_wave, None, None, plant)
    both = lambda a, b: [2.0 * y - x for x, y in zip(a, b)]
    return Trace(fine.time, *(both(getattr(coarse, name), getattr(fine, name)) for name in ("v_out", "i_l", "i_ref", "integrator", "duty", "i_peak")), end=fine.end)


def simulate_once(design_: Design, periods: int, events: tuple = (), scheme: str = "clamping", tracking_time: float = TRACKING_TIME,
                  limit: float = CURRENT_LIMIT, switched: bool = True, steps_per_period: int = STEPS_PER_PERIOD, reference_wave=None,
                  probe=None, start: tuple | None = None, plant: cc.Plant = PLANT) -> Trace:
    """The cascade in time, from its steady state. events: (period index, name, value) with name 'load' or 'reference'.

    scheme treats the outer integrator while the current reference is on a limit: 'none' integrates on, 'clamping'
    stops integrating while the error pushes further into the limit, 'back-calculation' adds the difference between
    the limited and the unlimited reference, divided by the tracking time, to what the integrator integrates.
    switched=True steps the two switch states with a trailing-edge modulator, as control_core.simulate does;
    switched=False applies the duty cycle as a continuous quantity. reference_wave(t), if given, opens the outer
    loop and is the current reference; probe(t, i_l), if given, is called after every step. start is the state at
    the first instant (inductor current, voltage inside the capacitor, outer and inner integrator); left out, the
    switched circuit starts in its periodic steady state and the averaged circuit at the operating point.
    """
    if scheme not in SCHEMES:
        raise ValueError(f"scheme must be one of {SCHEMES}")
    h = plant.period / steps_per_period
    k_pv, k_iv = design_.outer.gain, design_.outer.integral_gain
    k_pi, k_ii = design_.inner.gain, design_.inner.integral_gain
    load, reference = plant.load, plant.v_out
    if start is None:
        start = periodic_state(design_, steps_per_period) if switched and reference_wave is None else rough_state(design_, switched)
    i_l, v_c, x_v, x_i = start
    i_ref = plant.current if reference_wave is not None else min(max(k_pv * (reference - plant.output(i_l, v_c, load)) + x_v, LOWER_LIMIT), limit)
    duty = before = min(max(k_pi * (i_ref - i_l) + x_i, 0.0), 1.0)
    pending = sorted(events)
    trace = Trace([], [], [], [], [], [], [])
    for period in range(periods):
        while pending and pending[0][0] <= period:
            _, name, value = pending.pop(0)
            if name == "load":
                load = cc.positive("load", value)
            elif name == "reference":
                reference = cc.finite("reference", value)
            else:
                raise ValueError(f"unknown event {name!r}")
        latched_off = False
        sum_v = sum_i = 0.0
        peak = i_l
        for k in range(steps_per_period):
            v_out = plant.output(i_l, v_c, load)
            if reference_wave is None:
                error = reference - v_out
                wanted = k_pv * error + x_v
                i_ref = min(max(wanted, LOWER_LIMIT), limit)
                if scheme == "none":
                    x_v += h * k_iv * error
                elif scheme == "clamping":
                    if not ((wanted > limit and error > 0.0) or (wanted < LOWER_LIMIT and error < 0.0)):
                        x_v += h * k_iv * error
                else:
                    x_v += h * (k_iv * error + (i_ref - wanted) / tracking_time)
            else:
                i_ref = reference_wave(period * plant.period + k * h)
            error_i = i_ref - i_l
            wanted_duty = k_pi * error_i + x_i
            before, duty = duty, min(max(wanted_duty, 0.0), 1.0)
            if not ((wanted_duty > 1.0 and error_i > 0.0) or (wanted_duty < 0.0 and error_i < 0.0)):
                x_i += h * k_ii * error_i
            if not switched:
                share = duty
            else:
                # The duty command moves from `before` to `duty` over the step, the sawtooth from r0 to r1.
                r0, r1 = k / steps_per_period, (k + 1) / steps_per_period
                if latched_off or before <= r0:
                    share, latched_off = 0.0, True
                elif duty >= r1:
                    share = 1.0
                else:
                    share, latched_off = min(max((before - r0) / ((r1 - r0) - (duty - before)), 0.0), 1.0), True
            i_l, v_c = plant.step(i_l, v_c, share * plant.v_in, h, load)
            sum_v += v_out
            sum_i += i_l
            peak = max(peak, i_l)
            if probe is not None:
                probe(period * plant.period + (k + 1) * h, i_l)
        trace.time.append((period + 1) * plant.period)
        trace.v_out.append(sum_v / steps_per_period)
        trace.i_l.append(sum_i / steps_per_period)
        trace.i_ref.append(i_ref)
        trace.integrator.append(x_v)
        trace.duty.append(duty)
        trace.i_peak.append(peak)
    trace.end = (i_l, v_c, x_v, x_i)
    return trace


def rough_state(design_: Design, switched: bool, plant: cc.Plant = PLANT) -> tuple:
    """The operating point of the averaged circuit; for the switched circuit a first guess of its periodic state: a
    period begins at the valley of the inductor current, half the ripple below its mean, and the modulator meets the
    duty command at the peak, where the proportional path has pulled it down by the gain times half the ripple."""
    half_ripple = 0.5 * plant.v_out * (1.0 - plant.duty) * plant.period / plant.inductance if switched else 0.0
    return (plant.current - half_ripple, plant.v_out, plant.current, plant.duty + design_.inner.gain * half_ripple)


@functools.lru_cache(maxsize=None)
def periodic_state(design_: Design, steps_per_period: int = STEPS_PER_PERIOD) -> tuple:
    """The state at the start of a period that repeats after one period of the switched circuit under both loops:
    found by Newton's method on the map of one period, so that a simulation begins without a start-up transient."""
    def after(state: tuple) -> tuple:
        return simulate_once(design_, 1, start=state, steps_per_period=steps_per_period).end

    state = rough_state(design_, True)
    for _ in range(20):
        base = after(state)
        residual = [b - x for b, x in zip(base, state)]
        if max(abs(r) for r in residual) < 1e-12:
            return state
        columns = []
        for k in range(4):
            moved = list(state)
            moved[k] += 1e-6
            columns.append([(m - b) / 1e-6 for m, b in zip(after(tuple(moved)), base)])
        # Solve (J - 1) dx = -residual by elimination; J[row][k] = columns[k][row].
        rows = [[columns[k][r] - (1.0 if k == r else 0.0) for k in range(4)] + [-residual[r]] for r in range(4)]
        for k in range(4):
            pivot = max(range(k, 4), key=lambda r: abs(rows[r][k]))
            rows[k], rows[pivot] = rows[pivot], rows[k]
            for r in range(4):
                if r != k:
                    factor = rows[r][k] / rows[k][k]
                    rows[r] = [x - factor * y for x, y in zip(rows[r], rows[k])]
        state = tuple(x + rows[k][4] / rows[k][k] for k, x in enumerate(state))
    raise ValueError("internal check failed: no periodic steady state of the switched circuit was found")


def measure_inner(inner: PI, frequency: float, amplitude: float = 0.1, steps_per_period: int = STEPS_PER_PERIOD) -> complex:
    """One point of i_L / i_ref measured on the switched circuit: the reference is wobbled by a sine, the outer loop is
    open, and the inductor current is correlated with that sine over whole periods of it."""
    per = int(round(PLANT.frequency / frequency))
    if abs(PLANT.frequency / frequency - per) > 1e-9 or per < 4:
        raise ValueError("the test frequency must divide the switching frequency at least four times")
    w = 2.0 * math.pi * frequency
    settle, measure = math.ceil(200 / per), max(2, math.ceil(40 / per))  # 2 ms for the output to follow, then whole periods
    first = settle * per * PLANT.period
    sums = [0.0, 0.0, 0]

    def probe(t: float, i_l: float) -> None:
        if t > first + 1e-12:
            sums[0] += i_l * math.sin(w * t)
            sums[1] += i_l * math.cos(w * t)
            sums[2] += 1

    simulate(Design(inner, PI(1.0, 1.0)), (settle + measure) * per, reference_wave=lambda t: PLANT.current + amplitude * math.sin(w * t),
             probe=probe, steps_per_period=steps_per_period)
    return complex(2.0 * sums[0] / sums[2], 2.0 * sums[1] / sums[2]) / amplitude


# ---- reading traces
def step_metrics(v_out: list, at: int, reference: float, band: float) -> dict:
    """Largest deviation after period `at` and the time after which the mean stays within the band."""
    after = v_out[at:]
    low, high = min(after), max(after)
    largest = low - reference if reference - low >= high - reference else high - reference
    outside = [k for k, value in enumerate(after) if abs(value - reference) > band]
    return {"largest_deviation": q(largest, "V"), "settling_time": q((outside[-1] + 2) * PLANT.period if outside else 0.0, "s")}


def packed(trace, at: int, names: tuple) -> dict:
    """A trace for the figures: time in s counted from period `at`, each mean drawn at the middle of its period."""
    out = {"time": [t - (at + 0.5) * PLANT.period for t in trace.time]}
    for name in names:
        out[name] = list(getattr(trace, name))
    return out


def load_step(design_: Design, switched: bool = True, steps_per_period: int = STEPS_PER_PERIOD, periods: int = 400, at: int = 20) -> dict:
    trace = simulate(design_, periods, ((at, "load", STEP_LOAD),), switched=switched, steps_per_period=steps_per_period)
    out = step_metrics(trace.v_out, at, PLANT.v_out, BAND)
    out["reference_reaches_limit"] = max(trace.i_ref) >= CURRENT_LIMIT
    out["trace"] = packed(trace, at, ("v_out", "i_l"))
    return out


def single_loop_step(periods: int = 300, at: int = 150) -> dict:
    """The same load step with the type-3 voltage loop of the shared model: the reference case of the control lessons."""
    trace = cc.simulate(PLANT, cc.design_type3(PLANT, 10e3), periods * PLANT.period, (cc.Event(at * PLANT.period, "load", STEP_LOAD),))
    out = step_metrics(trace.v_out, at, PLANT.v_out, BAND)
    out["trace"] = packed(trace, at, ("v_out", "i_l"))
    return out


def reference_step(design_: Design, crossover: float, switched: bool = False, steps_per_period: int | None = None) -> dict:
    """A step of the reference by REFERENCE_STEP. On the averaged circuit by default: the model the margins belong to."""
    steps_per_period = steps_per_period or (STEPS_PER_PERIOD if switched else AVERAGED_STEPS)
    at = 20
    periods = at + int(round(max(2e-3, 2.5 / crossover) * PLANT.frequency))
    trace = simulate(design_, periods, ((at, "reference", PLANT.v_out + REFERENCE_STEP),), switched=switched, steps_per_period=steps_per_period)
    peak = max(trace.v_out[at:]) - PLANT.v_out
    return {"overshoot": q(max(peak / REFERENCE_STEP - 1.0, 0.0) * 100.0, "%"), "largest_reference": q(max(trace.i_ref), "A"),
            "trace": packed(trace, at, ("v_out",))}


def separation_row(inner: PI, inner_crossover: float, crossover: float, simulate_: bool = True) -> dict:
    design_ = Design(inner, design_outer(inner, crossover))
    found = cc.margins(lambda s: outer_loop_gain(design_, s))
    margin = found["phase_margin"]
    row = {"outer_crossover": q(crossover, "Hz"), "ratio": q(inner_crossover / crossover, ""), "gain": q(design_.outer.gain, "A/V"),
           "phase_margin": q(margin, "deg"), "inner_lag": q(lag(inner, crossover), "deg"), "unity_crossings": found["crossings"],
           "meets_wanted_margin": margin >= WANTED_MARGIN}
    if simulate_:
        step = reference_step(design_, crossover)
        if crossover == inner_crossover:  # where the ripple that passes through the outer gain tells most
            row["overshoot_switched"] = reference_step(design_, crossover, switched=True)["overshoot"]
        row.update({"overshoot": step["overshoot"], "largest_reference": step["largest_reference"], "trace": step["trace"],
                    "dip": load_step(design_, periods=20 + max(60, int(round(1.5 / crossover * PLANT.frequency))))["largest_deviation"]})
    return row


def overload_events(start: int, length: int, overload_load: float) -> tuple:
    return ((start, "load", overload_load), (start + length, "load", PLANT.load))


def overload_case(design_: Design, scheme: str, tracking_time: float, limit: float, overload_load: float, length: int,
                  start: int = 20, tail: int = 380, steps_per_period: int = STEPS_PER_PERIOD, switched: bool = True) -> dict:
    """Overload from period `start` for `length` periods, then the nominal load again; read during and after it."""
    release = start + length
    band = RECOVERY_SHARE * PLANT.v_out
    while True:  # a wound-up integrator can take long: the simulation is made longer until the output has come back
        trace = simulate(design_, release + tail, overload_events(start, length, overload_load), scheme, tracking_time, limit,
                         switched=switched, steps_per_period=steps_per_period)
        if all(abs(value - PLANT.v_out) <= band for value in trace.v_out[-50:]) or tail >= 6000:
            break
        tail *= 2
    after = trace.v_out[release:]
    outside = [k for k, value in enumerate(after) if abs(value - PLANT.v_out) > band]
    during = slice(start, release)
    return {
        "scheme": scheme,
        "peak_current": q(max(trace.i_l[during]), "A"),
        "held_current": q(trace.i_l[release - 1], "A"),
        "instantaneous_peak": q(max(trace.i_peak[during]), "A"),
        "instantaneous_peak_when_settled": q(trace.i_peak[release - 1], "A"),
        "sagged_voltage": q(trace.v_out[release - 1], "V"),
        "reference_at_end_of_overload": q(trace.i_ref[release - 1], "A"),
        "integrator_peak": q(max(trace.integrator), "A"),
        "integrator_at_release": q(trace.integrator[release - 1], "A"),
        "overshoot": q(max(max(after) - PLANT.v_out, 0.0), "V"),
        "peak_voltage": q(max(after), "V"),
        "recovery_time": q((outside[-1] + 1) * PLANT.period if outside else 0.0, "s"),  # the end of the last period outside the band
        "recovered": all(abs(value - PLANT.v_out) <= band for value in after[-50:]),
        "lowest_reference_after": q(min(trace.i_ref[release:]), "A"),
        "trace": packed(trace, start, ("v_out", "i_l", "i_ref", "integrator")),
    }


def single_loop_overload(overload_load: float, length: int, start: int = 150, tail: int = 50) -> dict:
    """The overload with the type-3 voltage loop alone: nothing limits the current."""
    trace = cc.simulate(PLANT, cc.design_type3(PLANT, 10e3), (start + length + tail) * PLANT.period,
                        tuple(cc.Event(k * PLANT.period, name, value) for k, name, value in overload_events(start, length, overload_load)))
    during = slice(start, start + length)
    return {"peak_current": q(max(trace.i_l[during]), "A"), "held_current": q(trace.i_l[start + length - 1], "A"),
            "lowest_voltage": q(min(trace.v_out[during]), "V"), "voltage_at_end_of_overload": q(trace.v_out[start + length - 1], "V"),
            "trace": packed(trace, start, ("v_out", "i_l"))}


def analyse(inner_crossover: float = INNER_CROSSOVER, outer_crossover: float = OUTER_CROSSOVER, current_limit: float = CURRENT_LIMIT,
            overload_load: float = OVERLOAD_LOAD, overload_time: float = OVERLOAD_TIME, tracking_time: float = TRACKING_TIME,
            measure: bool = True) -> dict:
    inner_crossover = cc.positive("inner-crossover", inner_crossover)
    outer_crossover = cc.positive("outer-crossover", outer_crossover)
    current_limit = cc.positive("current-limit", current_limit)
    overload_load = cc.positive("overload-load", overload_load)
    overload_time = cc.positive("overload-time", overload_time)
    tracking_time = cc.positive("tracking-time", tracking_time)
    if not 3.0 * PLANT.resonance <= inner_crossover <= PLANT.frequency / 5.0:
        raise ValueError("inner-crossover must lie between three times the resonance of the converter and a fifth of the switching frequency")
    if not 100.0 <= outer_crossover <= inner_crossover:
        raise ValueError("outer-crossover must lie between 100 Hz and the inner crossover")
    if not 1.1 * PLANT.current <= current_limit <= 4.0 * PLANT.current:
        raise ValueError("current-limit must lie between 1.1 times and four times the load current of the operating point (2.5 A)")
    if PLANT.v_out / overload_load < 1.1 * current_limit:
        raise ValueError("overload-load must ask for more than 1.1 times the current limit at the nominal output voltage")
    if overload_load < 0.5:
        raise ValueError("overload-load must be 0.5 Ohm or more")
    if not 5e-4 <= overload_time <= 1e-2:
        raise ValueError("overload-time must lie between 0.5 ms and 10 ms")
    if not 1e-6 <= tracking_time <= 1e-1:
        raise ValueError("tracking-time must lie between 1 us and 0.1 s")
    length = int(round(overload_time * PLANT.frequency))

    cell = switching_cell.analyse(simulate=False)["buck"]
    if abs(cell["output_voltage"]["value"] - PLANT.v_out) > 1e-12 or abs(cell["inductor_current"]["value"] - PLANT.current) > 1e-12:
        raise ValueError("internal check failed: the operating point differs from that of the switching cell")

    design_ = design(inner_crossover, outer_crossover)
    inner, outer = design_.inner, design_.outer
    inner_margins = cc.margins(lambda s: inner_loop_gain(inner, s))
    outer_margins = cc.margins(lambda s: outer_loop_gain(design_, s))
    for name, found, wanted in (("inner", inner_margins, inner_crossover), ("outer", outer_margins, outer_crossover)):
        if found["crossings"] != 1 or abs(found["crossover"] / wanted - 1.0) > 1e-3:
            raise ValueError(f"internal check failed: the {name} loop gain does not pass through one once, at its crossover")
        if found["phase_margin"] <= 0.0:
            raise ValueError(f"the {name} loop has no phase margin with these crossovers")
    s_c = 2j * math.pi * outer_crossover
    without_lag = 180.0 + math.degrees(cmath.phase(outer(s_c) * PLANT.load_branch(s_c)))
    if abs(without_lag - lag(inner, outer_crossover) - outer_margins["phase_margin"]) > 0.2:
        raise ValueError("internal check failed: the outer phase margin is not what controller and load branch leave, less the inner lag")
    rows = cc.sweep(lambda s: closed_inner(inner, s), cc.log_frequencies(10.0, PLANT.frequency / 2.0, 200))
    bandwidth = cc._crossings(rows, "magnitude_db", -3.0)
    if len(bandwidth) != 1:
        raise ValueError("internal check failed: the closed current loop has no single bandwidth")

    result = {
        "model": "cascaded control of the 24 V to 12 V converter: PI current loop inside a PI voltage loop; averaged loop gains and a time simulation of the switched circuit",
        "validation_status": "numerical-simulation",
        "assumptions": ASSUMED,
        "limitations": cc.LIMITATIONS + ["Continuous controllers without sampling, delay, noise or minimum on-time; the loop gains are those of the averaged model.",
                                         "No AIPE tool and no circuit solver is used."],
        "inputs": {"inner_crossover": q(inner_crossover, "Hz"), "outer_crossover": q(outer_crossover, "Hz"), "current_limit": q(current_limit, "A"),
                   "lower_limit": q(LOWER_LIMIT, "A"), "overload_load": q(overload_load, "Ohm"), "overload_time": q(overload_time, "s"),
                   "tracking_time": q(tracking_time, "s"), "zero_ratio": q(ZERO_RATIO, ""), "reference_step": q(REFERENCE_STEP, "V")},
        "operating_point": {"v_in": q(PLANT.v_in, "V"), "output_voltage": q(PLANT.v_out, "V"), "inductor_current": q(PLANT.current, "A"),
                            "duty": q(PLANT.duty, ""), "switching_frequency": q(PLANT.frequency, "Hz")},
        "inner": {
            "gain": q(inner.gain, "1/A"), "integral_gain": q(inner.integral_gain, "1/(A s)"), "zero": q(inner.zero, "Hz"),
            "gain_from_inductor_alone": q(2.0 * math.pi * inner_crossover * PLANT.inductance / PLANT.v_in, "1/A"),
            "crossover": q(inner_margins["crossover"], "Hz"), "phase_margin": q(inner_margins["phase_margin"], "deg"),
            "bandwidth": q(bandwidth[0], "Hz"), "peak_db": q(max(row["magnitude_db"] for row in rows), "dB"),
            "lag_at_outer_crossover": q(lag(inner, outer_crossover), "deg"),
            "lag_at_inner_crossover": q(lag(inner, inner_crossover), "deg"),
        },
        "outer_plant": {"dc_gain": q(PLANT.load, "Ohm"), "pole": q(1.0 / (2.0 * math.pi * (PLANT.load + PLANT.esr) * PLANT.capacitance), "Hz"),
                        "esr_zero": q(PLANT.esr_zero, "Hz")},
        "outer": {
            "gain": q(outer.gain, "A/V"), "integral_gain": q(outer.integral_gain, "A/(V s)"), "zero": q(outer.zero, "Hz"),
            "integral_time": q(outer.integral_time, "s"), "crossover": q(outer_margins["crossover"], "Hz"),
            "phase_margin": q(outer_margins["phase_margin"], "deg"), "phase_margin_without_inner_lag": q(without_lag, "deg"),
            "ratio_of_crossovers": q(inner_crossover / outer_crossover, ""),
        },
    }

    # The closed current loop, model against the switched circuit.
    if measure:
        points = []
        for f in MEASURE_AT:
            model, measured = closed_inner(inner, 2j * math.pi * f), measure_inner(inner, f)
            points.append({"frequency": q(f, "Hz"), "model_db": q(cc.db(abs(model)), "dB"), "model_phase": q(math.degrees(cmath.phase(model)), "deg"),
                           "measured_db": q(cc.db(abs(measured)), "dB"), "measured_phase": q(math.degrees(cmath.phase(measured)), "deg"),
                           "phase_difference": q(math.degrees(cmath.phase(measured / model)), "deg")})
        result["inner"]["measurement"] = {"executed": True, "method": "sine on the current reference, outer loop open, correlation over whole periods on the switched circuit",
                                          "points": points}
    else:
        result["inner"]["measurement"] = {"executed": False, "reason": "--no-measurement"}

    # Separation: the outer crossover against the inner one.
    result["separation"] = [separation_row(inner, inner_crossover, value) for value in OUTER_CROSSOVERS if value <= inner_crossover]

    # The load step of the control lessons.
    cascade, averaged, single = load_step(design_), load_step(design_, switched=False, steps_per_period=AVERAGED_STEPS), single_loop_step()
    if abs(averaged["largest_deviation"]["value"] / cascade["largest_deviation"]["value"] - 1.0) > 0.02:
        raise ValueError("internal check failed: the switched circuit and the averaged circuit disagree about the dip of the load step")
    result["load_step"] = {"from_current": q(PLANT.current, "A"), "to_current": q(PLANT.v_out / STEP_LOAD, "A"), "band": q(BAND, "V"),
                           "cascade": cascade, "cascade_averaged": {k: averaged[k] for k in ("largest_deviation", "settling_time")},
                           "single_loop": single}

    # The overload, and the overload removed.
    cases = [overload_case(design_, scheme, tracking_time, current_limit, overload_load, length) for scheme in SCHEMES]
    by_scheme = {case["scheme"]: case for case in cases}
    clamped = by_scheme["clamping"]
    if abs(clamped["reference_at_end_of_overload"]["value"] - current_limit) > 1e-9:
        raise ValueError("internal check failed: the current reference does not sit on its limit during the overload")
    if abs(clamped["held_current"]["value"] / current_limit - 1.0) > 0.01 or abs(clamped["sagged_voltage"]["value"] / (current_limit * overload_load) - 1.0) > 0.01:
        raise ValueError("internal check failed: the overload does not settle at the current limit (make it longer)")
    if not all(case["recovered"] for case in cases):
        raise ValueError("internal check failed: a case has not recovered at the end of the simulation")
    if by_scheme["none"]["overshoot"]["value"] < clamped["overshoot"]["value"]:
        raise ValueError("internal check failed: clamping overshoots more than no anti-windup")
    result["overload"] = {"load": q(overload_load, "Ohm"), "current_asked": q(PLANT.v_out / overload_load, "A"), "duration": q(length * PLANT.period, "s"),
                          "limit": q(current_limit, "A"), "single_loop": single_loop_overload(overload_load, length),
                          "cascade": {k: clamped[k] for k in ("peak_current", "held_current", "instantaneous_peak", "instantaneous_peak_when_settled", "sagged_voltage", "trace")}}
    sweep = []
    for value in sorted(set(TRACKING_TIMES) | {tracking_time}):
        case = by_scheme["back-calculation"] if value == tracking_time else overload_case(design_, "back-calculation", value, current_limit, overload_load, length)
        sweep.append({"tracking_time": q(value, "s"), "overshoot": case["overshoot"], "recovery_time": case["recovery_time"],
                      "integrator_peak": case["integrator_peak"]})
    result["windup"] = {"band": q(RECOVERY_SHARE * PLANT.v_out, "V"), "cases": cases, "back_calculation_against_tracking_time": sweep,
                        "ceiling": q(current_limit * PLANT.load, "V")}
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inner-crossover", type=float, default=INNER_CROSSOVER, help="crossover of the current loop in Hz")
    parser.add_argument("--outer-crossover", type=float, default=OUTER_CROSSOVER, help="crossover of the voltage loop in Hz")
    parser.add_argument("--current-limit", type=float, default=CURRENT_LIMIT, help="upper limit of the current reference in A")
    parser.add_argument("--overload-load", type=float, default=OVERLOAD_LOAD, help="load resistance during the overload in Ohm")
    parser.add_argument("--overload-time", type=float, default=OVERLOAD_TIME, help="duration of the overload in s")
    parser.add_argument("--tracking-time", type=float, default=TRACKING_TIME, help="time constant of the back-calculation in s")
    parser.add_argument("--no-measurement", action="store_true", help="skip the measurement of the closed current loop on the switched circuit")
    args = parser.parse_args()
    return analyse(args.inner_crossover, args.outer_crossover, args.current_limit, args.overload_load, args.overload_time,
                   args.tracking_time, measure=not args.no_measurement)


if __name__ == "__main__":
    cc.run_cli(main)
