"""Lab - The DC drive: a current loop inside a speed loop, on the DC machine of the course drive.

Purpose
    Two legs of the course inverter feed the armature of the DC machine as a four-quadrant chopper. A PI current
    loop is tuned on the armature circuit, a PI speed loop a decade below it on the inertia, and the output of the
    speed controller, the current reference, is limited to the rated current. The script computes the gains, the
    loop gains and the phase margins of both loops, starts the drive from standstill to its rated speed under the
    current limit, and steps the load torque at rated speed for eight crossovers of the speed loop.

Inputs (SI units; the defaults are the course drive, labs/machines-and-drives/drive_design.py)
    --speed-crossover  crossover of the speed loop in Hz (default: the design's 50.25 Hz); below that of the
                       current loop
    --load-step        step of the load torque at rated speed as a share of the rated torque (default -0.2: the
                       margin between the rated torque and the fan load is taken off the shaft). Allowed: from -0.8
                       (the whole load taken off) up to, but not including, +0.2, and not 0. At +0.2 the load would
                       need the whole rated current, so the current reference would sit on its limit; a smaller
                       added load is refused too if its transient reaches the limit (with the design's loop: above
                       about +0.17). This lab follows only a load step that leaves both loops free
    --traces           print the curves of the figures too

Model
    chopper      two legs of the inverter as a full bridge: an averaged voltage source that follows its command one
                 switching period late and gives at most the DC-link voltage in either direction; no ripple. With
                 the hold of the sampled controller that is the delay of one and a half switching periods of the
                 inverter's dq current loop; it is the only delay of the model
    armature     L di/dt = v - R i - k w: the plant of the current loop is 1/(R + sL); the back-EMF k w moves with
                 the speed, slowly, and the integrator of the current controller removes it (no feed-forward)
    mechanics    J dw/dt = k i - T_load: the plant of the speed loop is k/(J s + B), with B the slope of the fan
                 load at rated speed (the fan's damping); T_load = friction + fan + the load step. The gain rule of
                 the speed controller uses k/(J s) alone
    current PI   K_p = 2 pi f_c L and K_i = 2 pi f_c R: its zero lies on the plant pole R/L, the rule of the
                 inverter's dq current loop (labs/power-electronics/inverter_dq_current_loop.py), whose sampled
                 loop gain with one period of delay and a zero-order hold is used here by import
    speed PI     K_p = 2 pi f_c J / k in A s/rad, and its zero at the crossover divided by the ratio of the cascade
                 lesson (labs/power-electronics/control_cascaded.py, ZERO_RATIO). Its output is the current
                 reference in A, limited to plus and minus the rated current; anti-windup by clamping
    time         both controllers are computed once per switching period; the machine is integrated between the
                 samples with a fourth-order Runge-Kutta step

Outputs (JSON)
    chopper       DC-link voltage, the modulation index and the duty ratios of the two legs for the rated voltage
    current_loop  gains, crossover, phase margin, the lag of the closed loop at the crossover of the speed loop
    speed_loop    gains, the crossover asked for and the actual one, and the phase margin in three steps:
                  `margin_of_pi_and_inertia` (the PI on the ideal plant k/(J s), at the crossover asked for: the
                  arctangent of the zero ratio), `margin_with_fan_damping` (the sampled PI on k/(J s + B) at the
                  actual crossover, the current loop taken as ideal), and `phase_margin` (the same less
                  `lag_of_current_loop_at_crossover`, the lag of the closed current loop at the actual crossover)
    start         the run from standstill to rated speed: the time at the current limit and the speed at which the
                  reference leaves it, against the equation of motion at a constant limit current (the time to that
                  speed and the time to rated speed, which is the run-up time of the lab md_load_quadrants.py), the
                  current during the run-up, the voltage limit, the end values
    start_without_anti_windup
                  the same start with a plain integrator: the speed and the armature voltage at which the limit
                  current balances the fan load, and how long the speed stays above its reference
    load_step     the load step at the chosen crossover, with the time the speed takes to come back to a tenth of
                  its largest deviation; `crossovers` holds one row per step of the interactive figure. The curves
                  (`trace`, `response`) are left out unless --traces is given

Validation performed by the script
    The gain of the current controller puts the crossover of its loop where it was asked. The lag of the closed
    current loop read from a simulation with a sinusoidal reference equals that of the model. The phase margin of
    the speed loop is the margin of its controller and the mechanics (with the fan's damping), less the lag of the
    current loop; the PI on the inertia alone leaves the arctangent of the zero ratio. After
    the start and after the load step the current is the load torque divided by k, the voltage is R i + k w and the
    speed is its reference. The integral of the speed error after the load step is the change of the current
    divided by the integral gain. The run-up time agrees with the equation of motion at constant current.

Limits
    A calculation on a model with assumed parameters, not a measurement. The chopper is an averaged source: no
    ripple, no dead time, no losses, and a DC link that takes back the energy of braking. The current loop carries
    the delay of sampling and PWM; the speed is measured without delay, filter or noise. Constant machine
    parameters; no armature reaction, no brush drop. Without anti-windup the bridge supplies a voltage above the
    rated voltage of the machine, which a real drive would not be allowed to do.

Reproduce
    python labs/machines-and-drives/md_dc_drive.py
    python labs/machines-and-drives/md_dc_drive.py --speed-crossover 150
"""
from __future__ import annotations

import argparse
import cmath
import functools
import math

import drive_design as drive
import md_core as core
from md_core import q

import control_cascaded as cascade  # noqa: E402  (the cascade lesson: where a PI zero lies; the path is set by drive_design)
import inverter_dq_current_loop as dq  # noqa: E402  (the inverter's current loop: sampled loop gain with its delay)

MODEL = "aipe-academy-dc-drive-with-cascaded-control-1"
SPEED_CROSSOVERS = (5.0, 10.0, 20.0, 30.0, drive.SPEED_LOOP_CROSSOVER, 75.0, 100.0, 150.0)   # Hz: the steps of the interactive figure
LOAD_STEP = -round(1.0 - drive.LOAD_SHARE, 12)    # share of the rated torque: the margin the fan load leaves, taken off the shaft
SCHEMES = ("clamping", "none")
SUBSTEPS = 2                             # Runge-Kutta steps per switching period
STEP_WINDOW = 0.8                        # s simulated after a load step
TRACE_WINDOW = 0.6                       # s of a load step kept as a trace
TRACE_DENSE = 0.1                        # s of that trace kept densely (the part a figure enlarges)
RETURN_SHARE = 0.1                       # the speed "is back" when its deviation has fallen to this share of its peak
START_MARGIN = 0.4                       # s simulated after the start without anti-windup is back at its reference

TS = drive.INVERTER.t_sw
R, L, K, J = drive.DC_RESISTANCE, drive.DC_INDUCTANCE, drive.DC_CONSTANT, drive.DC_INERTIA
V_LIMIT = drive.INVERTER.v_dc
I_LIMIT = drive.DC_CURRENT
RATED = drive.dc_rated()
FAN = drive.fan_coefficient(RATED["torque"], drive.DC_FRICTION, RATED["omega"])
DAMPING = 2.0 * FAN * RATED["omega"]     # N m s/rad: slope of the fan load at rated speed


def load_torque(omega: float, extra: float = 0.0) -> float:
    return drive.DC_FRICTION + FAN * omega * omega + extra


# ----------------------------------------------------------------------------- gains and loop gains
def current_gains(crossover: float = drive.CURRENT_LOOP_CROSSOVER) -> tuple[float, float]:
    """K_p in Ohm and K_i in Ohm/s: the zero of the PI on the pole R/L of the armature."""
    return 2.0 * math.pi * crossover * L, 2.0 * math.pi * crossover * R


def speed_gains(crossover: float) -> tuple[float, float]:
    """K_p in A s/rad and K_i in A/rad: the inertia as the plant, the zero at the crossover over ZERO_RATIO."""
    k_p = 2.0 * math.pi * crossover * J / K
    return k_p, k_p * 2.0 * math.pi * crossover / cascade.ZERO_RATIO


def pi_sampled(k_p: float, k_i: float, frequency: float) -> complex:
    z = cmath.exp(2j * math.pi * frequency * TS)
    return k_p + k_i * TS / (1.0 - 1.0 / z)


def current_loop_gain(frequency: float) -> complex:
    k_p, k_i = current_gains()
    return dq.loop_gain(frequency, k_p, k_i, L, R, TS)


def closed_current_loop(frequency: float) -> complex:
    """Armature current per ampere of reference with the current loop closed."""
    t = current_loop_gain(frequency)
    return t / (1.0 + t)


def mechanics(frequency: float) -> complex:
    return K / (2j * math.pi * frequency * J + DAMPING)


def speed_loop_gain(frequency: float, crossover: float, inner: bool = True) -> complex:
    k_p, k_i = speed_gains(crossover)
    return pi_sampled(k_p, k_i, frequency) * mechanics(frequency) * (closed_current_loop(frequency) if inner else 1.0)


def phase(value: complex) -> float:
    """Phase in degrees in (-360, 0]: the loops here start near -90 or -180 degrees and only fall."""
    angle = math.degrees(cmath.phase(value))
    return angle if angle <= 0.0 else angle - 360.0


def margin(gain) -> tuple[float, float]:
    """First frequency at which a loop gain falls through 1, and the phase margin there."""
    grid = [0.05 * (0.5 / TS / 0.05) ** (k / 2000.0) for k in range(2001)]
    for low, high in zip(grid, grid[1:]):
        if abs(gain(low)) >= 1.0 > abs(gain(high)):
            for _ in range(60):
                middle = math.sqrt(low * high)
                low, high = (middle, high) if abs(gain(middle)) >= 1.0 else (low, middle)
            crossover = math.sqrt(low * high)
            return crossover, 180.0 + phase(gain(crossover))
    raise ValueError("the loop gain never falls through 1 below half the switching frequency; lower the crossover")


def lag(frequency: float) -> float:
    """Degrees by which the closed current loop lags its reference."""
    return -math.degrees(cmath.phase(closed_current_loop(frequency)))


# ----------------------------------------------------------------------------- the drive in time
def simulate(crossover: float, duration: float, state: tuple, reference: float, extra: float = 0.0, scheme: str = "clamping",
             wave=None, stop=None) -> dict:
    """The drive sample by sample. state = (current, speed, speed integrator, current integrator, voltage command).

    `wave(t)`, if given, is the current reference and the rotor is held (the speed loop is open): the test of the
    closed current loop. `stop(row)`, if given, ends the run early when it returns True."""
    kp_w, ki_w = speed_gains(crossover)
    kp_i, ki_i = current_gains()
    i, w, x_w, x_i, command = state
    h = TS / SUBSTEPS
    held = wave is not None
    out = {name: [] for name in ("time", "speed", "current", "reference", "voltage", "limited")}

    def slope(i_: float, w_: float, v_: float) -> tuple[float, float]:
        di = (v_ - R * i_ - K * w_) / L
        if held:
            return di, 0.0
        torque = K * i_ - load_torque(w_, extra)
        return di, 0.0 if w_ <= 0.0 and torque <= 0.0 else torque / J

    for n in range(int(round(duration / TS))):
        t = n * TS
        if held:
            i_ref, limited = wave(t), False
        else:
            error = reference - w
            wanted = kp_w * error + x_w + ki_w * TS * error
            limited = abs(wanted) > I_LIMIT
            if scheme == "none" or not (limited and wanted * error > 0.0):
                x_w += ki_w * TS * error           # clamping: no integration while the error pushes further into the limit
            i_ref = min(max(kp_w * error + x_w, -I_LIMIT), I_LIMIT)
        error_i = i_ref - i
        wanted_v = kp_i * error_i + x_i + ki_i * TS * error_i
        if not (abs(wanted_v) > V_LIMIT and wanted_v * error_i > 0.0):
            x_i += ki_i * TS * error_i
        applied, command = command, min(max(kp_i * error_i + x_i, -V_LIMIT), V_LIMIT)   # the bridge is one period late
        for name, value in (("time", t), ("speed", w), ("current", i), ("reference", i_ref), ("voltage", applied), ("limited", limited)):
            out[name].append(value)
        if stop is not None and stop(out):
            break
        for _ in range(SUBSTEPS):
            a1, b1 = slope(i, w, applied)
            a2, b2 = slope(i + 0.5 * h * a1, w + 0.5 * h * b1, applied)
            a3, b3 = slope(i + 0.5 * h * a2, w + 0.5 * h * b2, applied)
            a4, b4 = slope(i + h * a3, w + h * b3, applied)
            i += h * (a1 + 2.0 * a2 + 2.0 * a3 + a4) / 6.0
            w = max(w + h * (b1 + 2.0 * b2 + 2.0 * b3 + b4) / 6.0, 0.0)
    out["end"] = (i, w, x_w, x_i, command)
    return out


def steady_state(omega: float, extra: float = 0.0) -> tuple:
    current = load_torque(omega, extra) / K
    voltage = R * current + K * omega
    return current, omega, current, voltage, voltage


def run_up_time(current: float, omega: float) -> float:
    """Time from standstill to a speed at a constant current, from J dw/dt = k i - friction - fan w^2."""
    a, c = K * current - drive.DC_FRICTION, FAN
    if a <= c * omega * omega:
        raise ValueError("the current cannot carry the load up to that speed")
    return J / (2.0 * math.sqrt(a * c)) * math.log((math.sqrt(a) + math.sqrt(c) * omega) / (math.sqrt(a) - math.sqrt(c) * omega))


@functools.lru_cache(maxsize=None)
def measured_lag(frequency: float, amplitude: float = 1.0, cycles: int = 12) -> float:
    """The lag of the closed current loop read from the simulation: a sinusoidal reference, the rotor held."""
    samples = round(1.0 / (frequency * TS))
    run = simulate(drive.SPEED_LOOP_CROSSOVER, cycles * samples * TS, (0.0, 0.0, 0.0, 0.0, 0.0), 0.0,
                   wave=lambda t: amplitude * math.sin(2.0 * math.pi * frequency * t))
    tail = range((cycles - 4) * samples, cycles * samples)
    wave = lambda name: sum(run[name][n] * cmath.exp(-2j * math.pi * frequency * run["time"][n]) for n in tail)
    return -math.degrees(cmath.phase(wave("current") / wave("reference")))


def v_of(quantity: dict) -> float:
    return quantity["value"]


def thin(run: dict, names: tuple, first: int, every: int, until: float, dense: int = 1) -> dict:
    """A trace for a figure: of the first samples one in `dense`, then one in `every`, up to a time."""
    count = sum(1 for t in run["time"] if t <= until)
    keep = list(range(0, min(first, count), dense)) + list(range(first, count, every))
    return {name: [round(run[name][n], 6) + 0.0 for n in keep] for name in names}


def events(run: dict, names: tuple, every: int, steps: dict) -> dict:
    """A long trace for a figure: one sample in `every`, and every sample at which a quantity has moved by its step
    since the last one kept, so that a short swing is not lost."""
    keep, last = [], None
    for n in range(len(run["time"])):
        if last is None or n - last >= every or n == len(run["time"]) - 1 or any(abs(run[name][n] - run[name][last]) >= step for name, step in steps.items()):
            keep.append(n)
            last = n
    return {name: [round(run[name][n], 6) + 0.0 for n in keep] for name in names}


# ----------------------------------------------------------------------------- the two experiments
@functools.lru_cache(maxsize=None)
def load_step(crossover: float, share: float = LOAD_STEP) -> dict:
    """The load torque stepped at rated speed, from the steady state, with the loop that crosses at `crossover`."""
    k_p, k_i = speed_gains(crossover)
    actual, phase_margin = margin(lambda f: speed_loop_gain(f, crossover))
    alone = 180.0 + phase(speed_loop_gain(actual, crossover, inner=False))
    core.check(abs(phase_margin - (alone - lag(actual))) < 1e-6, "the margin of the speed loop is that of controller and mechanics less the lag of the current loop")
    s = 2j * math.pi * crossover         # the rule's own picture: a continuous PI on k/(J s), read where the rule puts the crossover
    ideal = 180.0 + phase((k_p + k_i / s) * K / (J * s))
    core.check(abs(ideal - math.degrees(math.atan(cascade.ZERO_RATIO))) < 1e-9, "the PI on the inertia alone leaves the arctangent of the zero ratio")
    omega, extra = RATED["omega"], share * RATED["torque"]
    before, after = steady_state(omega), steady_state(omega, extra)
    run = simulate(crossover, STEP_WINDOW, before, omega, extra)
    deviation = [w - omega for w in run["speed"]]
    peak = max(deviation, key=abs)
    at = run["time"][deviation.index(peak)]
    if any(run["limited"]):
        raise ValueError("load-step puts the current reference on its limit; this lab follows a load step that leaves the loops free")
    core.check(abs(run["end"][0] - after[0]) < 2e-3 * I_LIMIT, "after the load step the current is the load torque divided by k")
    core.check(abs(run["end"][1] - omega) < 1e-4 * omega, "after the load step the speed is back at its reference")
    area = -sum(deviation) * TS          # integral of the speed error
    core.check(abs(area - (after[0] - before[0]) / k_i) < 0.02 * abs(after[0] - before[0]) / k_i,
               "the integral of the speed error is the change of the current over the integral gain")
    swing = max((-d if peak > 0.0 else d) for d in deviation[deviation.index(peak):])   # how far it swings past the reference on the way back
    back = max(n for n, d in enumerate(deviation) if abs(d) > RETURN_SHARE * abs(peak)) + 1
    core.check(back < len(deviation) - 1, "the speed is back within the simulated window")
    dense = sum(1 for t in run["time"] if t <= TRACE_DENSE)
    kept = thin({"time": run["time"], "deviation": deviation, "current": run["current"]}, ("time", "deviation", "current"), dense, 24, TRACE_WINDOW, 4)
    return {"crossover_asked": q(crossover, "Hz"), "proportional_gain": q(k_p, "A s/rad"), "integral_gain": q(k_i, "A/rad"),
            "zero": q(crossover / cascade.ZERO_RATIO, "Hz"), "crossover": q(actual, "Hz"), "phase_margin": q(phase_margin, "deg"),
            "margin_of_pi_and_inertia": q(ideal, "deg"), "margin_with_fan_damping": q(alone, "deg"),
            "lag_of_current_loop_at_crossover": q(lag(actual), "deg"),
            "torque_step": q(extra, "N m"), "current_before": q(before[0], "A"), "current_after": q(after[0], "A"),
            "current_extreme": q(min(run["current"]) if extra < 0.0 else max(run["current"]), "A"),
            "peak_deviation": q(peak, "rad/s"), "peak_deviation_rpm": q(drive.rpm(peak), "rpm"), "time_of_peak": q(at, "s"),
            "time_to_return": q(run["time"][back], "s"), "return_share": q(RETURN_SHARE, "1"),
            "swing_back": q(max(swing, 0.0), "rad/s"), "speed_error_integral": q(area, "rad"), "trace": kept}


@functools.lru_cache(maxsize=None)
def start(crossover: float, scheme: str = "clamping") -> dict:
    """From standstill to the rated speed: the reference steps at time zero."""
    k_p, _ = speed_gains(crossover)
    omega = RATED["omega"]
    leave = omega - I_LIMIT / k_p        # with the integrator held at zero the reference leaves the limit at this speed
    expected = run_up_time(I_LIMIT, leave)
    to_rated = run_up_time(I_LIMIT, omega)   # the run-up of the lesson on the mechanical side (md_load_quadrants.py)
    if scheme == "clamping":
        run = simulate(crossover, v_of(start(crossover, "none")["trace_end"]), (0.0,) * 5, omega)   # as long as the start without anti-windup
    else:
        seen = []                        # the instant the speed is back at its reference; the run goes on for the margin

        def back(out: dict) -> bool:
            if not seen and out["time"][-1] > expected and not out["limited"][-1] and abs(out["speed"][-1] - omega) < 1e-3 * omega:
                seen.append(out["time"][-1])
            return bool(seen) and out["time"][-1] > seen[0] + START_MARGIN

        run = simulate(crossover, 40.0 * expected, (0.0,) * 5, omega, scheme="none", stop=back)
    first = next(n for n, limited in enumerate(run["limited"]) if limited)
    off = next(n for n in range(first, len(run["time"])) if not run["limited"][n])
    peak = max(run["speed"])
    result = {"scheme": scheme, "time_at_current_limit": q(run["time"][off], "s"), "peak_speed": q(peak, "rad/s"),
              "overshoot": q(peak - omega, "rad/s"), "overshoot_share": q((peak - omega) / omega, "1"),
              "peak_current": q(max(run["current"]), "A"), "lowest_current": q(min(run["current"]) + 0.0, "A"),
              "trace": events(run, ("time", "speed", "current", "reference", "voltage"), 100, {"current": 0.4, "voltage": 12.0, "speed": 2.0})}
    if scheme == "none":
        above = [t for t, w in zip(run["time"], run["speed"]) if w > omega * (1.0 + 1e-3)]
        held = math.sqrt((K * I_LIMIT - drive.DC_FRICTION) / FAN)      # where the torque of the limit current is the fan's
        needed = R * I_LIMIT + K * held
        highest = max(run["voltage"][n] for n in range(first, off) if run["time"][n] > expected)   # while the reference is still on its limit
        core.check(highest < (1.0 + 2e-3) * needed, "without anti-windup the voltage at the limit stays below R i + k w at the speed the limit current holds")
        core.check(needed < V_LIMIT, "the bridge can supply the voltage the speed held by the limit needs")
        result["time_above_reference"] = q(above[-1] - above[0] if above else 0.0, "s")
        result["speed_held_by_the_limit"] = q(held, "rad/s")
        result["voltage_held_by_the_limit"] = q(needed, "V")
        result["voltage_above_rated"] = q(needed - drive.DC_VOLTAGE, "V")
        result["highest_voltage_at_the_limit"] = q(highest, "V")       # what the run reaches of it before the integrator has unwound
        result["trace_end"] = q(run["time"][-1], "s")
        return result
    middle = off // 2
    current, speed = run["current"][middle], run["speed"][middle]
    emf_slope = K * (K * current - load_torque(speed)) / J
    behind = I_LIMIT - current
    core.check(abs(behind - emf_slope / current_gains()[1]) < 0.05 * behind, "during the run-up the current lags its reference by the slope of the back-EMF over K_i")
    core.check(abs(run["time"][off] - expected) < 0.02 * expected, "the run-up time agrees with the equation of motion at constant current")
    core.check(abs(run["speed"][off] - leave) < 2e-3 * omega, "the reference leaves the limit at the speed the proportional gain gives")
    core.check(expected < run["time"][off], "the limit is left later than a constant limit current would take to that speed")
    end = steady_state(omega)
    core.check(abs(run["end"][0] - end[0]) < 2e-3 * I_LIMIT, "after the start the current is the load torque divided by k")
    core.check(abs(run["end"][1] - omega) < 1e-4 * omega, "after the start the speed is its reference")
    core.check(abs(run["voltage"][-1] - end[3]) < 1e-3 * end[3], "after the start the voltage is R i + k w")
    at_limit = [n for n, value in enumerate(run["voltage"]) if abs(value) >= V_LIMIT]
    result.update({
        "speed_reference": q(omega, "rad/s"), "speed_reference_rpm": q(drive.rpm(omega), "rpm"),
        "speed_at_end_of_limit": q(leave, "rad/s"), "speed_at_end_of_limit_simulated": q(run["speed"][off], "rad/s"),
        "run_up_time": q(run["time"][off], "s"),
        "time_to_that_speed_at_constant_limit": q(expected, "s"), "time_to_rated_speed_at_constant_limit": q(to_rated, "s"),
        "run_up_time_without_load": q(J * leave / (K * I_LIMIT), "s"),
        "current_during_run_up": q(current, "A"), "current_behind_reference": q(behind, "A"),
        "current_behind_reference_expected": q(emf_slope / current_gains()[1], "A"), "back_emf_slope": q(emf_slope, "V/s"),
        "peak_voltage": q(max(abs(value) for value in run["voltage"]), "V"), "time_at_voltage_limit": q(len(at_limit) * TS, "s"),
        "voltage_wanted_at_first": q(current_gains()[0] * I_LIMIT, "V"), "voltage_at_end_of_run_up": q(run["voltage"][off], "V"),
        "end_current": q(run["end"][0], "A"), "end_voltage": q(run["voltage"][-1], "V"), "end_speed": q(run["end"][1], "rad/s"),
        "end_torque": q(K * run["end"][0], "N m"),
    })
    return result


def without_traces(value):
    if isinstance(value, dict):
        return {key: without_traces(item) for key, item in value.items() if key not in ("trace", "response")}
    return [without_traces(item) for item in value] if isinstance(value, list) else value


def analyse(speed_crossover: float = drive.SPEED_LOOP_CROSSOVER, load_step_share: float = LOAD_STEP, traces: bool = False) -> dict:
    """The whole lesson; with `traces` the curves of the figures are returned too (they are long)."""
    result = everything(speed_crossover, load_step_share)
    return result if traces else without_traces(result)


def everything(speed_crossover: float, load_step_share: float) -> dict:
    core.positive("speed-crossover", speed_crossover)
    core.within("load-step", load_step_share, -drive.LOAD_SHARE - 1e-9, 1.0 - drive.LOAD_SHARE + 1e-9)
    if load_step_share >= 1.0 - drive.LOAD_SHARE - 1e-9:
        raise ValueError(f"load-step must stay below +{1.0 - drive.LOAD_SHARE:.1f}: with that much more load the drive needs its whole rated current "
                         "and the current reference sits on its limit")
    if speed_crossover >= drive.CURRENT_LOOP_CROSSOVER:
        raise ValueError(f"speed-crossover must lie below the crossover of the current loop, {drive.CURRENT_LOOP_CROSSOVER:g} Hz")
    if load_step_share == 0.0:
        raise ValueError("load-step must not be zero: there would be no step to follow")
    k_p, k_i = current_gains()
    inner = dq.margins(k_p, k_i, L, R, TS)
    core.check(abs(abs(current_loop_gain(drive.CURRENT_LOOP_CROSSOVER)) - 1.0) < 0.02, "the gain of the current controller puts the crossover where it was asked")
    core.check(abs(inner["phase_margin_deg"] - (90.0 - 360.0 * drive.CURRENT_LOOP_CROSSOVER * 1.5 * TS)) < 2.0,
               "the margin of the current loop is 90 degrees less the lag of one and a half periods of delay")
    core.check(abs(measured_lag(drive.SPEED_LOOP_CROSSOVER) - lag(drive.SPEED_LOOP_CROSSOVER)) < 0.05,
               "the lag of the closed current loop read from the simulation is that of the model")
    low, high = drive.CURRENT_LOOP_CROSSOVER, 0.5 / TS
    for _ in range(60):
        middle = math.sqrt(low * high)
        low, high = (middle, high) if abs(closed_current_loop(middle)) > math.sqrt(0.5) else (low, middle)
    chosen = load_step(speed_crossover, load_step_share)
    if load_step_share == LOAD_STEP:
        rows = [load_step(f) for f in SPEED_CROSSOVERS]
        margins = [row["phase_margin"]["value"] for row in rows]
        core.check(margins == sorted(margins, reverse=True), "a faster speed loop has less phase margin")
    else:
        rows = []
    run, plain = start(speed_crossover), start(speed_crossover, "none")
    modulation = drive.DC_VOLTAGE / V_LIMIT
    return {
        "model": MODEL,
        "validation_status": "analytical-example and simulation of an averaged model; assumed design data, not a measurement",
        "inputs": {"speed_crossover": q(speed_crossover, "Hz"), "load_step": q(load_step_share, "1"),
                   "current_crossover": q(drive.CURRENT_LOOP_CROSSOVER, "Hz"), "current_limit": q(I_LIMIT, "A"),
                   "resistance": q(R, "Ohm"), "inductance": q(L, "H"), "constant": q(K, "V s/rad"), "inertia": q(J, "kg m2"),
                   "zero_ratio": q(cascade.ZERO_RATIO, "1"), "sampling_period": q(TS, "s"), "switching_frequency": q(1.0 / TS, "Hz")},
        "chopper": {"dc_link_voltage": q(V_LIMIT, "V"), "rated_voltage": q(drive.DC_VOLTAGE, "V"), "modulation_index": q(modulation, "1"),
                    "duty_of_first_leg": q(0.5 * (1.0 + modulation), "1"), "duty_of_second_leg": q(0.5 * (1.0 - modulation), "1"),
                    "note": "The mean armature voltage is the modulation index times the DC-link voltage, of either sign; with the "
                            "current of either sign that makes four quadrants."},
        "current_loop": {"plant_pole": q(R / (2.0 * math.pi * L), "Hz"), "electrical_time_constant": q(L / R, "s"),
                         "proportional_gain": q(k_p, "Ohm"), "integral_gain": q(k_i, "Ohm/s"),
                         "crossover": q(inner["gain_crossover_hz"], "Hz"), "phase_margin": q(inner["phase_margin_deg"], "deg"),
                         "phase_margin_without_delay": q(90.0, "deg"), "delay": q(1.5 * TS, "s"), "delay_in_switching_periods": q(1.5, "1"),
                         "gain_margin": q(inner["gain_margin_db"], "dB"), "bandwidth": q(math.sqrt(low * high), "Hz"),
                         "lag_at_speed_crossover": q(lag(chosen["crossover"]["value"]), "deg"),
                         "lag_at_design_crossover": q(lag(drive.SPEED_LOOP_CROSSOVER), "deg"),
                         "lag_read_from_simulation": q(measured_lag(drive.SPEED_LOOP_CROSSOVER), "deg"),
                         "response": [{"frequency": q(f, "Hz"), "magnitude_db": q(20.0 * math.log10(abs(closed_current_loop(f))), "dB"),
                                       "lag": q(-phase(closed_current_loop(f)) + 0.0, "deg"), "loop_gain_db": q(20.0 * math.log10(abs(current_loop_gain(f))), "dB"),
                                       "loop_phase": q(phase(current_loop_gain(f)), "deg")}
                                      for f in [10.0 ** (0.5 + 3.0 * n / 120.0) for n in range(121)]]},
        "speed_loop": {key: chosen[key] for key in ("crossover_asked", "proportional_gain", "integral_gain", "zero", "crossover", "phase_margin",
                                                    "margin_of_pi_and_inertia", "margin_with_fan_damping", "lag_of_current_loop_at_crossover")}
                      | {"damping_of_fan": q(DAMPING, "N m s/rad"), "mechanical_pole": q(DAMPING / (2.0 * math.pi * J), "Hz"),
                         "separation": q(drive.CURRENT_LOOP_CROSSOVER / speed_crossover, "1")},
        "start": run,
        "start_without_anti_windup": plain,
        "load_step": chosen,
        "crossovers": rows,
        "assumptions": [core.ASSUMED,
                        "The chopper is two legs of the course inverter as a full bridge, modelled as an averaged voltage source of at most the DC-link "
                        "voltage in either direction that follows its command one switching period late.",
                        "The current controller has its zero on the pole of the armature; the speed controller has its zero at its crossover divided by "
                        "the ratio of the cascade lesson; anti-windup by clamping; both are computed once per switching period.",
                        f"The load step is derived from the design: the margin between the rated torque and the fan load, {-LOAD_STEP * 100:.0f} % of the rated torque, "
                        "taken off the shaft at rated speed.",
                        "The speed reference of the start is a step from standstill to the rated speed; the design holds no ramp."],
        "limitations": core.LIMITATIONS + ["The chopper has no ripple, no dead time and no loss, and its DC link takes back the energy of braking.",
                                           "The current loop carries the delay of sampling and PWM, one and a half switching periods; the speed is "
                                           "measured without delay, filter or noise; the machine has constant parameters.",
                                           "Without anti-windup the bridge supplies more than the rated voltage of the machine, which its rating would not allow."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--speed-crossover", type=float, default=drive.SPEED_LOOP_CROSSOVER, help="crossover of the speed loop in Hz (default: %(default)s)")
    parser.add_argument("--load-step", type=float, default=LOAD_STEP, help="load step as a share of the rated torque, from -0.8 up to, but not including, +0.2, and not 0 (default: %(default).1f)")
    parser.add_argument("--traces", action="store_true", help="print the curves of the figures too")
    args = parser.parse_args()
    return analyse(args.speed_crossover, args.load_step, args.traces)


if __name__ == "__main__":
    core.run_cli(main)
