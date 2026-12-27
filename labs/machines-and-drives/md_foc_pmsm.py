"""Lab - Field-oriented control of the permanent-magnet machine of the course drive.

Purpose
    The course inverter feeds the permanent-magnet machine. The rotor angle, measured by a position sensor, turns
    the phase currents into two constant currents: i_d along the flux of the magnets and i_q across it. One PI
    controller for each is tuned on its axis, the terms that the speed adds to the two voltage equations are added
    to the controllers' outputs (decoupling and feed-forward of the back-EMF), and a PI speed loop a decade below
    asks for the q-axis current, limited to the current of the inverter. The script computes the gains, the loop
    gains and the phase margins of the three loops, starts the drive from standstill to its rated speed on the fan
    load, and steps the torque reference at seven speeds with and without decoupling.

Inputs (SI units; the defaults are the course drive, labs/machines-and-drives/drive_design.py)
    --speed        speed in rpm at which the torque step arrives (default: the rated 3000 rpm); 0 to the rated speed
    --torque-step  the step of the torque reference as a share of the rated torque (default 0.2: the margin the fan
                   load leaves below the rated torque); above 0, at most 0.2
    --traces       print the curves of the figures too

Model (dq quantities are peak values, amplitude-invariant; d axis on the rotor flux; motor convention)
    machine      L_d di_d/dt = v_d - R i_d + w L_q i_q
                 L_q di_q/dt = v_q - R i_q - w (L_d i_d + psi)
                 T = 1.5 p (psi i_q + (L_d - L_q) i_d i_q),   w = p times the mechanical angular speed
    mechanics    J dW/dt = T - k W^2: the fan load of the design without friction (the design holds a friction torque
                 for the DC machine only), k such that the load is 80 % of the rated torque at rated speed
    inverter     an averaged voltage source in the rotor frame that follows its command one switching period late;
                 the length of the voltage vector is at most V_dc / sqrt(3): a longer command is scaled back to that
                 length, its direction kept
    current PI   one for each axis: K_p = 2 pi f_c L_d and 2 pi f_c L_q, K_i = 2 pi f_c R for both: the zero of each
                 on the pole of its axis, the rule of the inverter's dq current loop
                 (labs/power-electronics/inverter_dq_current_loop.py), whose sampled loop gain with one period of
                 delay and a zero-order hold is used here by import; no integration while the voltage is scaled back
    decoupling   added to the controllers' outputs from the sampled currents and speed:
                 v_d: - w L_q i_q        v_q: + w L_d i_d  and the back-EMF  + w psi
                 "without decoupling" drops the two terms with a current and keeps the back-EMF
    speed PI     K_p = 2 pi f_c J / K_t in A s/rad with K_t = 1.5 p psi, its zero at the crossover divided by the
                 ratio of the cascade lesson (labs/power-electronics/control_cascaded.py, ZERO_RATIO). Its output is
                 the reference of i_q in A peak, limited to plus and minus the current of the inverter; anti-windup
                 by clamping. The reference of i_d is zero
    torque step  the speed loop is open and the speed is held (a load machine holds it): the reference of i_q steps
                 from the current that carries the fan load at that speed, up by the step
    time         the controllers are computed once per switching period; the machine is integrated between the
                 samples with a fourth-order Runge-Kutta step

Outputs (JSON)
    current_loops  gains, crossover and phase margin of the two axes
    speed_loop     gains, crossover and phase margin, and the parts of that margin by name:
                   `margin_of_pi_and_inertia` (the PI on the ideal plant K_t/(J s), at the crossover asked for: the
                   arctangent of the zero ratio, so the zero takes the rest of the 90 degrees),
                   `margin_with_fan_damping` (the sampled PI on K_t/(J s + B) at the actual crossover) and
                   `lag_of_current_loop_at_crossover` (the lag of the closed q-axis current loop there); the margin
                   is the second less the third
    start          from standstill to the rated speed: run-up time against the equation of motion at the limit
                   current, the voltage used, the end values
    torque_step    the step at the chosen speed with decoupling, `torque_step_without_decoupling` the same without;
                   `speeds` holds one row per step of the interactive figure. The curves (`trace`) are left out
                   unless --traces is given

Validation performed by the script
    The gains put the crossovers of the two current loops where they were asked. After the start and after every
    torque step the currents, the voltages and the torque are those of the steady state of the design (pm_voltage,
    pm_torque). The run-up time agrees with the equation of motion at the limit current. Without decoupling the
    largest deviation of i_d agrees with a second-order estimate and grows with the speed; with decoupling it is
    less than half of that and a twentieth of it at the end of the trace.

Limits
    A calculation on a model with assumed parameters, not a measurement. The inverter is an averaged source: no
    ripple, no dead time, no loss. The command is applied one period late in the rotor frame, as if the angle of
    the inverse transform were advanced by what the rotor turns in the meantime. Angle and speed are measured
    without error, delay or noise; the decoupling knows the inductances and the flux linkage exactly. Constant inductances and flux
    linkage: no saturation, no iron loss.

Reproduce
    python labs/machines-and-drives/md_foc_pmsm.py
    python labs/machines-and-drives/md_foc_pmsm.py --speed 1500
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

MODEL = "aipe-academy-field-oriented-control-of-pmsm-1"
STEPS = 6
STEP_SPEEDS = tuple(drive.PM_SPEED * k / STEPS for k in range(STEPS + 1))   # rpm: the steps of the interactive figure
TAUGHT_SPEED = drive.PM_SPEED                 # rpm: the step the lesson teaches, where the coupling is strongest
TORQUE_STEP = round(1.0 - drive.LOAD_SHARE, 12)   # share of the rated torque: the margin the fan load leaves
SUBSTEPS = 2                                  # Runge-Kutta steps per switching period
STEP_PERIODS = 2000                           # switching periods simulated after a torque step
TRACE_PERIODS = 120                           # of which so many are kept as a trace
START_MARGIN = 0.15                           # s simulated after the current reference has left its limit

TS = drive.INVERTER.t_sw
P, PSI, LD, LQ, R, J = drive.PM_POLE_PAIRS, drive.PM_FLUX, drive.PM_LD, drive.PM_LQ, drive.PM_RS, drive.PM_INERTIA
KT = 1.5 * P * PSI                            # N m/A with no d-axis current
V_LIMIT = drive.phase_voltage_limit()
I_LIMIT = drive.pm_current_limit()
RATED_OMEGA = drive.PM_SPEED * math.pi / 30.0                 # rad/s, mechanical
FAN = drive.fan_coefficient(drive.PM_TORQUE, 0.0, RATED_OMEGA)   # N m s2/rad2: no friction torque for this machine
DAMPING = 2.0 * FAN * RATED_OMEGA             # N m s/rad: slope of the fan load at rated speed


def load_torque(omega: float) -> float:
    return FAN * omega * omega


# ----------------------------------------------------------------------------- gains and loop gains
def current_gains(inductance: float, crossover: float = drive.CURRENT_LOOP_CROSSOVER) -> tuple[float, float]:
    """K_p in Ohm and K_i in Ohm/s of one axis: the zero of the PI on the pole R/L of that axis."""
    return 2.0 * math.pi * crossover * inductance, 2.0 * math.pi * crossover * R


def speed_gains(crossover: float = drive.SPEED_LOOP_CROSSOVER) -> tuple[float, float]:
    """K_p in A s/rad and K_i in A/rad: the inertia as the plant, the zero at the crossover over ZERO_RATIO."""
    k_p = 2.0 * math.pi * crossover * J / KT
    return k_p, k_p * 2.0 * math.pi * crossover / cascade.ZERO_RATIO


def current_loop_gain(frequency: float, inductance: float) -> complex:
    k_p, k_i = current_gains(inductance)
    return dq.loop_gain(frequency, k_p, k_i, inductance, R, TS)


def closed_q_loop(frequency: float) -> complex:
    """q-axis current per ampere of its reference with the current loop closed and the axes decoupled."""
    t = current_loop_gain(frequency, LQ)
    return t / (1.0 + t)


def speed_loop_gain(frequency: float, inner: bool = True) -> complex:
    k_p, k_i = speed_gains()
    z = cmath.exp(2j * math.pi * frequency * TS)
    controller = k_p + k_i * TS / (1.0 - 1.0 / z)
    return controller * KT / (2j * math.pi * frequency * J + DAMPING) * (closed_q_loop(frequency) if inner else 1.0)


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
    raise AssertionError("internal check failed: the loop gain falls through 1 below half the switching frequency")


# ----------------------------------------------------------------------------- the drive in time
def simulate(periods: int, state: tuple, speed_reference: float | None = None, q_reference: float = 0.0, decoupling: bool = True,
             stop=None) -> dict:
    """The drive sample by sample. state = (i_d, i_q, mechanical speed, x_d, x_q, x_speed, (v_d, v_q) on its way).

    With a speed reference the speed loop is closed and the rotor moves. Without one the speed is held and
    `q_reference` is the reference of i_q. `stop(out)`, if given, ends the run early when it returns True."""
    kp_d, ki = current_gains(LD)
    kp_q, _ = current_gains(LQ)
    kp_w, ki_w = speed_gains()
    i_d, i_q, w, x_d, x_q, x_w, command = state
    held = speed_reference is None
    h = TS / SUBSTEPS
    names = ("time", "speed", "i_d", "i_q", "reference", "v_d", "v_q", "voltage", "wanted", "limited", "scaled")
    out = {name: [] for name in names}

    def slope(d: float, q_: float, w_: float, v_d: float, v_q: float) -> tuple[float, float, float]:
        we = P * w_
        torque = drive.pm_torque(d, q_)
        return ((v_d - R * d + we * LQ * q_) / LD, (v_q - R * q_ - we * (LD * d + PSI)) / LQ,
                0.0 if held or (w_ <= 0.0 and torque <= load_torque(w_)) else (torque - load_torque(w_)) / J)

    for n in range(periods):
        we = P * w
        if held:
            reference, limited = q_reference, False
        else:
            error = speed_reference - w
            wanted = kp_w * error + x_w + ki_w * TS * error
            limited = abs(wanted) > I_LIMIT
            if not (limited and wanted * error > 0.0):
                x_w += ki_w * TS * error           # clamping: no integration while the error pushes further into the limit
            reference = min(max(kp_w * error + x_w, -I_LIMIT), I_LIMIT)
        e_d, e_q = 0.0 - i_d, reference - i_q
        forward_d = -we * LQ * i_q if decoupling else 0.0
        forward_q = we * PSI + (we * LD * i_d if decoupling else 0.0)
        v_d = kp_d * e_d + x_d + ki * TS * e_d + forward_d
        v_q = kp_q * e_q + x_q + ki * TS * e_q + forward_q
        length = math.hypot(v_d, v_q)
        scaled = length > V_LIMIT
        if scaled:                                 # the vector is scaled back to the limit; the integrators wait
            v_d, v_q = v_d * V_LIMIT / length, v_q * V_LIMIT / length
        else:
            x_d += ki * TS * e_d
            x_q += ki * TS * e_q
        applied, command = command, (v_d, v_q)     # the inverter is one period late
        for name, value in zip(names, (n * TS, w, i_d, i_q, reference, applied[0], applied[1], math.hypot(*applied), length, limited, scaled)):
            out[name].append(value)
        if stop is not None and stop(out):
            break
        for _ in range(SUBSTEPS):
            a1 = slope(i_d, i_q, w, *applied)
            a2 = slope(i_d + 0.5 * h * a1[0], i_q + 0.5 * h * a1[1], w + 0.5 * h * a1[2], *applied)
            a3 = slope(i_d + 0.5 * h * a2[0], i_q + 0.5 * h * a2[1], w + 0.5 * h * a2[2], *applied)
            a4 = slope(i_d + h * a3[0], i_q + h * a3[1], w + h * a3[2], *applied)
            i_d += h * (a1[0] + 2.0 * a2[0] + 2.0 * a3[0] + a4[0]) / 6.0
            i_q += h * (a1[1] + 2.0 * a2[1] + 2.0 * a3[1] + a4[1]) / 6.0
            w = max(w + h * (a1[2] + 2.0 * a2[2] + 2.0 * a3[2] + a4[2]) / 6.0, 0.0)
    out["end"] = (i_d, i_q, w, x_d, x_q, x_w, command)
    return out


def steady_state(i_q: float, omega: float, decoupling: bool = True) -> tuple:
    """The state in which the drive rests at a q-axis current and a mechanical speed, with no d-axis current."""
    we = P * omega
    v_d, v_q = -we * LQ * i_q, R * i_q + we * PSI
    return 0.0, i_q, omega, 0.0 if decoupling else v_d, R * i_q, i_q, (v_d, v_q)


def run_up_time(current: float, omega: float) -> float:
    """Time from standstill to a speed at a constant q-axis current, from J dW/dt = K_t i_q - k W^2."""
    a, c = KT * current, FAN
    core.check(a > c * omega * omega, "the limit current carries the fan load up to the speed asked")
    return J / (2.0 * math.sqrt(a * c)) * math.log((math.sqrt(a) + math.sqrt(c) * omega) / (math.sqrt(a) - math.sqrt(c) * omega))


def rounded(values: list) -> list:
    return [round(value, 6) + 0.0 for value in values]


# ----------------------------------------------------------------------------- the two experiments
@functools.lru_cache(maxsize=None)
def torque_step(speed_rpm: float, share: float = TORQUE_STEP, decoupling: bool = True) -> dict:
    """The torque reference stepped at a held speed, from the current that carries the fan load there."""
    omega = speed_rpm * math.pi / 30.0
    we = P * omega
    before = load_torque(omega) / KT
    step = share * drive.PM_TORQUE / KT
    after = before + step
    run = simulate(STEP_PERIODS, steady_state(before, omega, decoupling), q_reference=after, decoupling=decoupling)
    i_d, i_q, *_ = run["end"]
    core.check(abs(i_d) < 2e-3 * step and abs(i_q - after) < 2e-3 * step, "after the torque step the currents are their references")
    core.check(abs(run["voltage"][-1] - drive.pm_voltage(0.0, after, we)) < 1e-3 * V_LIMIT, "after the torque step the voltage is that of the steady state")
    core.check(abs(drive.pm_torque(i_d, i_q) - (load_torque(omega) + share * drive.PM_TORQUE)) < 2e-3 * drive.PM_TORQUE,
               "after the torque step the torque is the fan load plus the step")
    d_peak = max(run["i_d"], key=abs)
    top = next(n for n in range(1, len(run["i_q"])) if run["i_q"][n + 1] <= run["i_q"][n] and run["i_q"][n] > before + 0.5 * step)   # its first maximum
    reached = next(n for n, value in enumerate(run["i_q"]) if value >= before + 0.9 * step)
    estimate = we * LQ * step / (2.0 * math.pi * drive.CURRENT_LOOP_CROSSOVER * LD)     # what an integrator loop of the d axis lets through
    if not decoupling:
        core.check(abs(d_peak - estimate) <= 0.25 * estimate + 1e-9, "without decoupling the deviation of i_d agrees with the second-order estimate")
    keep = range(TRACE_PERIODS + 1)
    return {"speed": q(speed_rpm, "rpm"), "electrical_frequency": q(we / (2.0 * math.pi), "Hz"), "decoupling": decoupling,
            "torque_step": q(share * drive.PM_TORQUE, "N m"), "current_step": q(step, "A"),
            "i_q_before": q(before, "A"), "i_q_after": q(after, "A"),
            "torque_before": q(load_torque(omega), "N m"), "torque_after": q(drive.pm_torque(0.0, after), "N m"),
            "coupling_voltage": q(we * LQ * step, "V"), "i_d_deviation": q(d_peak + 0.0, "A"), "i_d_deviation_estimate": q(estimate, "A"),
            "time_of_i_d_deviation": q(run["time"][run["i_d"].index(d_peak)], "s"),
            "i_q_overshoot": q(max(max(run["i_q"]) - after, 0.0), "A"), "rise_time_to_90_percent": q(run["time"][reached], "s"),
            "i_q_sag": q(max(after - min(run["i_q"][top:]), 0.0), "A"),     # the largest dip of i_q below its reference after its first peak
            "i_d_at_end_of_window": q(run["i_d"][TRACE_PERIODS] + 0.0, "A"),
            "torque_lost_to_i_d": q(max(max(drive.pm_torque(0.0, q_) - drive.pm_torque(d, q_) for d, q_ in zip(run["i_d"], run["i_q"])), 0.0), "N m"),
            "peak_voltage": q(max(run["voltage"]), "V"), "voltage_wanted": q(max(run["wanted"]), "V"),
            "time_at_voltage_limit": q(sum(run["scaled"]) * TS, "s"), "end_voltage": q(run["voltage"][-1], "V"),
            "end_v_d": q(run["v_d"][-1], "V"), "end_v_q": q(run["v_q"][-1], "V"),
            "trace": {name: rounded([run[name][n] for n in keep]) for name in ("time", "i_d", "i_q")}}


@functools.lru_cache(maxsize=None)
def start() -> dict:
    """From standstill to the rated speed on the fan load: the speed reference steps at time zero."""
    k_p, _ = speed_gains()
    leave = RATED_OMEGA - I_LIMIT / k_p      # with the integrator held at zero the reference leaves the limit at this speed
    expected = run_up_time(I_LIMIT, leave)
    left = lambda out: len(out["time"]) > 2 and not out["limited"][-1] and out["time"][-1] > expected + START_MARGIN
    run = simulate(int(round((4.0 * expected + START_MARGIN) / TS)), (0.0,) * 6 + ((0.0, 0.0),), speed_reference=RATED_OMEGA, stop=left)
    first = next(n for n, limited in enumerate(run["limited"]) if limited)
    off = next(n for n in range(first, len(run["time"])) if not run["limited"][n])
    i_d, i_q, w, *_ = run["end"]
    we = P * w
    end_current = load_torque(RATED_OMEGA) / KT
    core.check(abs(run["time"][off] - expected) < 0.03 * expected, "the run-up time agrees with the equation of motion at the limit current")
    core.check(abs(w - RATED_OMEGA) < 1e-4 * RATED_OMEGA, "after the start the speed is its reference")
    core.check(abs(i_q - end_current) < 2e-3 * I_LIMIT and abs(i_d) < 2e-3 * I_LIMIT, "after the start i_q carries the fan load and i_d is zero")
    core.check(abs(run["voltage"][-1] - drive.pm_voltage(i_d, i_q, we)) < 1e-3 * V_LIMIT, "after the start the voltage is that of the steady state")
    core.check(abs(drive.pm_torque(i_d, i_q) - drive.LOAD_SHARE * drive.PM_TORQUE) < 2e-3 * drive.PM_TORQUE, "after the start the torque is the fan load")
    core.check(run["voltage"][-1] < V_LIMIT, "at the rated speed on the fan load the voltage stays inside the limit of the inverter")
    middle = off // 2
    after_first = [n for n in range(len(run["time"])) if run["scaled"][n]]
    peak = max(run["speed"])
    count = sum(1 for t in run["time"] if t <= expected + START_MARGIN)
    keep = list(range(min(20, count))) + list(range(20, count, 5))
    return {
        "speed_reference": q(RATED_OMEGA, "rad/s"), "speed_reference_rpm": q(drive.rpm(RATED_OMEGA), "rpm"),
        "current_limit": q(I_LIMIT, "A"), "torque_at_limit": q(drive.pm_torque(0.0, I_LIMIT), "N m"),
        "speed_at_end_of_limit": q(leave, "rad/s"), "speed_at_end_of_limit_rpm": q(drive.rpm(leave), "rpm"),
        "run_up_time": q(run["time"][off], "s"), "run_up_time_expected": q(expected, "s"),
        "run_up_time_without_load": q(J * leave / (KT * I_LIMIT), "s"),
        "i_q_during_run_up": q(run["i_q"][middle], "A"), "largest_i_d": q(max(run["i_d"], key=abs) + 0.0, "A"),
        "voltage_wanted_at_first": q(run["wanted"][0], "V"), "peak_voltage": q(max(run["voltage"]), "V"),
        "time_at_voltage_limit": q(len(after_first) * TS, "s"),
        "last_time_at_voltage_limit": q(run["time"][after_first[-1]] if after_first else 0.0, "s"),
        "voltage_at_end_of_run_up": q(run["voltage"][off], "V"),
        "voltage_at_end_of_run_up_expected": q(drive.pm_voltage(0.0, I_LIMIT, P * leave), "V"),
        "overshoot": q(max(peak - RATED_OMEGA, 0.0), "rad/s"), "overshoot_rpm": q(drive.rpm(max(peak - RATED_OMEGA, 0.0)), "rpm"),
        "end_speed": q(w, "rad/s"), "end_i_q": q(i_q, "A"), "end_i_d": q(i_d + 0.0 if abs(i_d) > 1e-9 else 0.0, "A"),
        "end_torque": q(drive.pm_torque(i_d, i_q), "N m"),
        "end_v_d": q(run["v_d"][-1], "V"), "end_v_q": q(run["v_q"][-1], "V"), "end_voltage": q(run["voltage"][-1], "V"),
        "voltage_limit": q(V_LIMIT, "V"), "voltage_reserve": q(V_LIMIT - run["voltage"][-1], "V"),
        "trace": {name: rounded([run[name][n] for n in keep]) for name in ("time", "speed", "i_d", "i_q", "reference", "voltage")},
    }


def without_traces(value):
    if isinstance(value, dict):
        return {key: without_traces(item) for key, item in value.items() if key != "trace"}
    return [without_traces(item) for item in value] if isinstance(value, list) else value


def analyse(speed: float = TAUGHT_SPEED, torque_step_share: float = TORQUE_STEP, traces: bool = False) -> dict:
    """The whole lesson; with `traces` the curves of the figures are returned too (they are long)."""
    result = everything(speed, torque_step_share)
    return result if traces else without_traces(result)


def everything(speed: float, share: float) -> dict:
    core.within("speed", speed, 0.0, drive.PM_SPEED)
    core.positive("torque-step", share)
    core.within("torque-step", share, 0.0, TORQUE_STEP + 1e-9)
    axes = {}
    for name, inductance in (("d", LD), ("q", LQ)):
        k_p, k_i = current_gains(inductance)
        found = dq.margins(k_p, k_i, inductance, R, TS)
        core.check(abs(abs(current_loop_gain(drive.CURRENT_LOOP_CROSSOVER, inductance)) - 1.0) < 0.02,
                   "the gain of the current controller puts the crossover where it was asked")
        core.check(abs(found["phase_margin_deg"] - (90.0 - 360.0 * drive.CURRENT_LOOP_CROSSOVER * 1.5 * TS)) < 2.0,
                   "the margin of a current loop is 90 degrees less the lag of one and a half periods of delay")
        axes[name] = {"inductance": q(inductance, "H"), "plant_pole": q(R / (2.0 * math.pi * inductance), "Hz"),
                      "time_constant": q(inductance / R, "s"), "proportional_gain": q(k_p, "Ohm"), "integral_gain": q(k_i, "Ohm/s"),
                      "crossover": q(found["gain_crossover_hz"], "Hz"), "phase_margin": q(found["phase_margin_deg"], "deg"),
                      "gain_margin": q(found["gain_margin_db"], "dB")}
    k_p, k_i = speed_gains()
    crossover, phase_margin = margin(speed_loop_gain)
    s = 2j * math.pi * drive.SPEED_LOOP_CROSSOVER     # the rule's own picture: a continuous PI on K_t/(J s), read where the rule puts the crossover
    ideal = 180.0 + phase((k_p + k_i / s) * KT / (J * s))
    core.check(abs(ideal - math.degrees(math.atan(cascade.ZERO_RATIO))) < 1e-9, "the PI on the inertia alone leaves the arctangent of the zero ratio")
    alone = 180.0 + phase(speed_loop_gain(crossover, inner=False))
    lag = -math.degrees(cmath.phase(closed_q_loop(crossover)))
    core.check(abs(phase_margin - (alone - lag)) < 1e-6, "the margin of the speed loop is that of controller and mechanics less the lag of the current loop")
    chosen, plain = torque_step(speed, share), torque_step(speed, share, False)
    rows = []
    if share == TORQUE_STEP:
        for value in STEP_SPEEDS:
            with_, without = torque_step(value), torque_step(value, decoupling=False)
            rows.append({key: without[key] for key in ("speed", "electrical_frequency", "i_q_before", "i_q_after", "coupling_voltage", "i_d_deviation",
                                                       "i_d_deviation_estimate", "i_q_overshoot", "i_q_sag", "i_d_at_end_of_window", "torque_lost_to_i_d", "time_at_voltage_limit", "trace")}
                        | {"i_d_deviation_with_decoupling": with_["i_d_deviation"], "i_d_at_end_of_window_with_decoupling": with_["i_d_at_end_of_window"],
                           "i_q_sag_with_decoupling": with_["i_q_sag"]})
        deviations = [row["i_d_deviation"]["value"] for row in rows]
        core.check(deviations == sorted(deviations) and deviations[0] == 0.0, "without decoupling the deviation of i_d is zero at standstill and grows with the speed")
        core.check(all(abs(row["i_d_deviation_with_decoupling"]["value"]) <= 0.5 * row["i_d_deviation"]["value"]
                       and abs(row["i_d_at_end_of_window_with_decoupling"]["value"]) <= 0.05 * row["i_d_at_end_of_window"]["value"] for row in rows[1:]),
                   "with decoupling the deviation of i_d is less than half of what it is without, and a twentieth at the end of the window")
    rated = drive.pm_rated()
    return {
        "model": MODEL,
        "validation_status": "analytical-example and simulation of an averaged model; assumed design data, not a measurement",
        "inputs": {"speed": q(speed, "rpm"), "torque_step": q(share, "1"), "current_crossover": q(drive.CURRENT_LOOP_CROSSOVER, "Hz"),
                   "speed_crossover": q(drive.SPEED_LOOP_CROSSOVER, "Hz"), "current_limit": q(I_LIMIT, "A"), "voltage_limit": q(V_LIMIT, "V"),
                   "dc_link_voltage": q(drive.INVERTER.v_dc, "V"), "pole_pairs": P, "flux": q(PSI, "Wb"), "ld": q(LD, "H"), "lq": q(LQ, "H"),
                   "resistance": q(R, "Ohm"), "inertia": q(J, "kg m2"), "torque_constant": q(KT, "N m/A"),
                   "rated_torque": q(drive.PM_TORQUE, "N m"), "rated_speed": q(drive.PM_SPEED, "rpm"), "rated_current": q(rated["current_peak"], "A"),
                   "load_share": q(drive.LOAD_SHARE, "1"), "fan_coefficient": q(FAN, "N m s2/rad2"), "zero_ratio": q(cascade.ZERO_RATIO, "1"),
                   "sampling_period": q(TS, "s"), "switching_frequency": q(1.0 / TS, "Hz")},
        "current_loops": {"d": axes["d"], "q": axes["q"], "delay": q(1.5 * TS, "s"), "phase_margin_without_delay": q(90.0, "deg"),
                          "back_emf_at_rated_speed": q(rated["back_emf_peak"], "V"),
                          "d_term_at_rated_point": q(rated["omega_electrical"] * LQ * rated["current_peak"], "V"),
                          "note": "Decoupling adds -w L_q i_q to the d-axis command and +w L_d i_d to the q-axis command; the feed-forward adds the back-EMF w psi to the q axis."},
        "speed_loop": {"proportional_gain": q(k_p, "A s/rad"), "integral_gain": q(k_i, "A/rad"), "zero": q(drive.SPEED_LOOP_CROSSOVER / cascade.ZERO_RATIO, "Hz"),
                       "crossover": q(crossover, "Hz"), "phase_margin": q(phase_margin, "deg"), "margin_of_pi_and_inertia": q(ideal, "deg"),
                       "margin_with_fan_damping": q(alone, "deg"), "lag_of_current_loop_at_crossover": q(lag, "deg"),
                       "damping_of_fan": q(DAMPING, "N m s/rad"),
                       "separation": q(drive.CURRENT_LOOP_CROSSOVER / drive.SPEED_LOOP_CROSSOVER, "1")},
        "start": start(),
        "torque_step": chosen,
        "torque_step_without_decoupling": plain,
        "speeds": rows,
        "assumptions": [core.ASSUMED,
                        "The rotor angle and the speed are measured by a position sensor, without error, delay or noise.",
                        "The load is the fan of the design without friction: the design holds a friction torque for the DC machine only, so the load of this "
                        f"machine is a pure square law through {drive.LOAD_SHARE * 100:.0f} % of the rated torque at rated speed.",
                        "The inverter is an averaged voltage source in the rotor frame that follows its command one switching period late; a command longer "
                        "than the limit of the inverter is scaled back to that length with its direction kept, and the current controllers do not integrate meanwhile.",
                        "Each current controller has its zero on the pole of its axis; the speed controller has its zero at its crossover divided by the ratio "
                        "of the cascade lesson; its output, the reference of i_q, is limited to the current of the inverter with anti-windup by clamping; "
                        "the reference of i_d is zero.",
                        f"The torque step is derived from the design: the margin between the rated torque and the fan load, {TORQUE_STEP * 100:.0f} % of the rated "
                        "torque, added to the torque that carries the fan load at the speed of the step; the speed loop is open and the speed is held.",
                        "Without decoupling the two terms with a current are dropped and the feed-forward of the back-EMF is kept.",
                        "The speed reference of the start is a step from standstill to the rated speed; the design holds no ramp."],
        "limitations": core.LIMITATIONS + ["The inverter has no ripple, no dead time and no loss; the turn of the rotor during the delay of the inverter is taken as compensated.",
                                           "The decoupling knows the inductances and the flux linkage exactly; the machine has constant parameters, no saturation and no iron loss."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--speed", type=float, default=TAUGHT_SPEED, help="speed in rpm at which the torque step arrives (default: %(default)s)")
    parser.add_argument("--torque-step", type=float, default=TORQUE_STEP, help="torque step as a share of the rated torque (default: %(default).1f)")
    parser.add_argument("--traces", action="store_true", help="print the curves of the figures too")
    args = parser.parse_args()
    return analyse(args.speed, args.torque_step, args.traces)


if __name__ == "__main__":
    core.run_cli(main)
