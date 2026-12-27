"""Lab - The DC machine: its armature circuit, its torque-speed line and a direct start.

Purpose
    The armature of a DC machine is a resistance and an inductance in series with the back-EMF. In steady state that
    circuit gives a straight line of torque against speed. The script computes the line of the DC machine of the
    course drive, its two ends (the no-load speed and the standstill current), the operating point where it meets the
    fan load, how the armature voltage and the field move the line, the two time constants of the machine, and a
    start in which the full voltage is switched on at standstill.

Inputs (SI units; the defaults are the course drive, labs/machines-and-drives/drive_design.py)
    --voltage    armature voltage in V (default: the rated 400 V; 0 to the rated voltage)
    --field      field as a share of the rated field (default 1; above 0, at most 1): the machine constant follows it

Model
    armature     v = R i + L di/dt + k w        k is the machine constant at the field asked for: share times 2.4 V s/rad
    torque       T = k i, the torque in the air gap
    load         T_load = friction + c w^2: the fan of the course drive, friction included; c is chosen in the design so
                 that the load asks for 80 % of the rated torque at rated speed
    motion       J dw/dt = T - T_load; a machine at rest stays at rest while its torque is below the friction
    line         steady state: T = k (v - k w) / R, from k v / R at standstill to zero at the no-load speed v / k
    point        the speed at which the line meets the load: the positive root of c w^2 + (k^2 / R) w + friction = k v / R
    friction     the constant friction torque is the machine's own (bearings and brushes). It is counted with the load
                 because both oppose the air-gap torque.
    iron loss    the design holds it as a power: 150 W at rated speed and rated field, growing with the square of the
                 speed. The balance of torques leaves it out. The script takes it off the power at the shaft, as the
                 design does at the rated point, and prints the torque it would be at rated speed beside it. It also
                 prints the point the machine would settle at if the balance held the iron loss as a torque in
                 proportion to the speed: the point of the lesson stays the one without it.
    damping      without any load torque (no friction, no fan) armature and inertia are a second-order system,
                 tau_m tau_e s^2 + tau_m s + 1, with the damping 0.5 sqrt(tau_m / tau_e): below 1, and so with an
                 overshoot, when the mechanical time constant is less than four times the electrical one. The simulated
                 start holds the load; the damping printed is that of the idealised system.
    start        the two differential equations stepped from rest with the classical fourth-order Runge-Kutta rule

Outputs (JSON)
    machine      constant, resistance, inductance, inertia, the two time constants, their ratio and the damping
    rated        back-EMF, speed and torque at the rated voltage and the rated current
    line         the two ends of the line at --voltage and its slope
    load         friction, the coefficient of the fan and the torque it asks for at rated speed
    point        speed, current, torque and powers where the line meets the load, and the point with the iron loss
    against_voltage, against_field    one row per armature voltage and per field share
    start        the peak of the current and the back-EMF at it, the largest speed and the end of the start, with a trace

Validation performed by the script
    The operating point satisfies the armature circuit and the balance of torques. At the rated voltage and current
    the script reproduces the rated point of the design, its shaft power included. The simulated start ends on the
    analytic operating point, and halving the time step moves the peak of the current by less than one part in 10^6.

Limits
    A calculation on a model with assumed parameters, not a measurement. Constant resistance, inductance and machine
    constant: no saturation, no armature reaction, no brush voltage, no heating. The source of the start is ideal: a
    real supply and real brushes would not carry the current computed here. The design gives the iron loss at the
    rated field only, so the script does not report it for a weaker field.

Reproduce
    python labs/machines-and-drives/md_dc_machine.py
    python labs/machines-and-drives/md_dc_machine.py --voltage 200
    python labs/machines-and-drives/md_dc_machine.py --field 0.8
"""
from __future__ import annotations

import argparse
import math

import drive_design as drive
import md_core as core
from md_core import q

MODEL = "aipe-academy-dc-machine-model-and-torque-speed-curve-1"
VOLTAGE_STEPS = 9                          # the steps of the interactive figure: 0 V to the rated voltage, evenly
VOLTAGES = tuple(drive.DC_VOLTAGE * k / (VOLTAGE_STEPS - 1) for k in range(VOLTAGE_STEPS))
FIELD_SHARES = (1.0, 0.8, 0.6)             # the fields the lesson shows side by side
START_SPAN = 12.0                          # length of the simulated start, in mechanical time constants
START_STEPS = 2000                         # time steps of the simulation per electrical time constant
TRACE_POINTS = 300                         # points of the trace that is kept for the figure


def fan() -> float:
    """The coefficient c of the load torque friction + c w^2 of the DC machine."""
    rated = drive.dc_rated()
    return drive.fan_coefficient(rated["torque"], drive.DC_FRICTION, rated["omega"])


def load_torque(omega: float) -> float:
    """The torque the fan asks of the air gap at a speed above zero, friction included."""
    return drive.DC_FRICTION + fan() * omega ** 2


def line_torque(omega: float, voltage: float, k: float) -> float:
    """The air-gap torque of the steady state at a speed: the torque-speed line."""
    return k * (voltage - k * omega) / drive.DC_RESISTANCE


def operating_point(voltage: float, k: float) -> dict:
    """Where the line meets the load. Below the friction torque the machine stays at rest."""
    resistance = drive.DC_RESISTANCE
    stall = k * voltage / resistance
    if stall <= drive.DC_FRICTION:
        omega, current = 0.0, voltage / resistance
    else:
        c, b = fan(), k ** 2 / resistance
        omega = (-b + math.sqrt(b ** 2 + 4.0 * c * (stall - drive.DC_FRICTION))) / (2.0 * c)
        current = (voltage - k * omega) / resistance
        core.check(abs(k * current - load_torque(omega)) < 1e-9 * stall, "the torque of the machine equals the torque of the load")
    core.check(abs(voltage - resistance * current - k * omega) < 1e-9 * max(voltage, 1.0), "the armature circuit holds in steady state")
    return {"omega": omega, "current": current + 0.0, "torque": k * current + 0.0, "emf": k * omega,
            "runs": omega > 0.0}


def point_with_iron_loss(voltage: float, k: float) -> dict:
    """The point if the balance of torques held the iron loss too: a power with the square of the speed is a torque
    in proportion to the speed. Rated field only, as the design gives the loss."""
    resistance, rated = drive.DC_RESISTANCE, drive.dc_rated()
    stall = k * voltage / resistance
    if stall <= drive.DC_FRICTION:
        return {"omega": 0.0, "current": voltage / resistance}
    c, b = fan(), k ** 2 / resistance + drive.DC_IRON_LOSS / rated["omega"] ** 2
    omega = (-b + math.sqrt(b ** 2 + 4.0 * c * (stall - drive.DC_FRICTION))) / (2.0 * c)
    current = (voltage - k * omega) / resistance
    iron = drive.DC_IRON_LOSS * omega / rated["omega"] ** 2
    core.check(abs(k * current - load_torque(omega) - iron) < 1e-9 * stall, "with the iron loss the torques balance too")
    return {"omega": omega, "current": current}


def point_row(voltage: float, share: float) -> dict:
    k = share * drive.DC_CONSTANT
    p = operating_point(voltage, k)
    return {"voltage": q(voltage, "V"), "field_share": q(share, "1"), "constant": q(k, "V s/rad"),
            "no_load_speed": q(voltage / k, "rad/s"), "no_load_speed_rpm": q(drive.rpm(voltage / k), "rpm"),
            "stall_current": q(voltage / drive.DC_RESISTANCE, "A"), "stall_torque": q(k * voltage / drive.DC_RESISTANCE, "N m"),
            "speed": q(p["omega"], "rad/s"), "speed_rpm": q(drive.rpm(p["omega"]), "rpm"), "current": q(p["current"], "A"),
            "current_share_of_rated": q(p["current"] / drive.DC_CURRENT, "1"),
            "torque": q(p["torque"], "N m"), "emf": q(p["emf"], "V"), "runs": p["runs"]}


def derivatives(current: float, omega: float, voltage: float, k: float) -> tuple[float, float]:
    torque = k * current
    if omega > 0.0:
        net = torque - load_torque(omega)
    else:                                   # at rest the friction holds whatever is below it
        net = max(torque - drive.DC_FRICTION, 0.0)
    return (voltage - drive.DC_RESISTANCE * current - k * omega) / drive.DC_INDUCTANCE, net / drive.DC_INERTIA


def simulate(voltage: float, k: float, steps_per_constant: int = START_STEPS) -> dict:
    """The full voltage switched on at standstill: current and speed against time, by the Runge-Kutta rule."""
    rated = drive.dc_rated()
    tau_e = rated["electrical_time_constant"]
    tau_m = drive.DC_INERTIA * drive.DC_RESISTANCE / k ** 2
    h = tau_e / steps_per_constant
    count = int(math.ceil(START_SPAN * tau_m / h))
    keep = max(count // TRACE_POINTS, 1)
    current = omega = 0.0
    peak, peak_time, peak_omega, fastest, fastest_time = 0.0, 0.0, 0.0, 0.0, 0.0
    trace = [(0.0, 0.0, 0.0)]
    for step in range(1, count + 1):
        a1, b1 = derivatives(current, omega, voltage, k)
        a2, b2 = derivatives(current + 0.5 * h * a1, omega + 0.5 * h * b1, voltage, k)
        a3, b3 = derivatives(current + 0.5 * h * a2, omega + 0.5 * h * b2, voltage, k)
        a4, b4 = derivatives(current + h * a3, omega + h * b3, voltage, k)
        current += h * (a1 + 2.0 * a2 + 2.0 * a3 + a4) / 6.0
        omega = max(omega + h * (b1 + 2.0 * b2 + 2.0 * b3 + b4) / 6.0, 0.0)
        if current > peak:
            peak, peak_time, peak_omega = current, step * h, omega
        if omega > fastest:
            fastest, fastest_time = omega, step * h
        if step % keep == 0 or step == count:
            trace.append((step * h, current, omega))
    return {"peak": peak, "peak_time": peak_time, "peak_omega": peak_omega, "fastest": fastest, "fastest_time": fastest_time,
            "current": current, "omega": omega, "duration": count * h, "trace": trace}


def analyse(voltage: float = drive.DC_VOLTAGE, field: float = 1.0) -> dict:
    voltage = core.within("voltage", voltage, 0.0, drive.DC_VOLTAGE)
    if core.finite("field", field) <= 0.0 or field > 1.0:
        raise ValueError(f"field must be above 0 and at most 1 (the rated field), got {field!r}")
    field = float(field)
    rated = drive.dc_rated()
    resistance, k = drive.DC_RESISTANCE, field * drive.DC_CONSTANT
    # ---- the rated point: rated voltage and rated current at the field asked for
    emf = drive.DC_VOLTAGE - resistance * drive.DC_CURRENT
    rated_omega, rated_torque = emf / k, k * drive.DC_CURRENT
    if field == 1.0:
        core.check(abs(rated_omega - rated["omega"]) < 1e-12 * rated["omega"] and abs(rated_torque - rated["torque"]) < 1e-12 * rated["torque"],
                   "the rated point is that of the design")
        shaft = rated_torque * rated_omega - drive.DC_FRICTION * rated_omega - drive.DC_IRON_LOSS
        core.check(abs(shaft - rated["shaft_power"]) < 1e-9 * rated["shaft_power"], "the shaft power at the rated point is that of the design")
    # ---- the line and the point where it meets the load
    here = point_row(voltage, field)
    p = operating_point(voltage, k)
    air_gap = p["torque"] * p["omega"]
    friction = drive.DC_FRICTION * p["omega"]
    point = dict(here)
    point.update({"armature_power": q(voltage * p["current"], "W"), "copper_loss": q(resistance * p["current"] ** 2, "W"),
                  "air_gap_power": q(air_gap, "W"), "friction_loss": q(friction, "W"),
                  "load_share_of_rated_torque": q(p["torque"] / rated_torque, "1")})
    if field == 1.0:
        iron = drive.DC_IRON_LOSS * (p["omega"] / rated["omega"]) ** 2
        point.update({"iron_loss": q(iron, "W"), "shaft_power": q(air_gap - friction - iron + 0.0, "W")})
        other = point_with_iron_loss(voltage, k)
        core.check(other["omega"] <= p["omega"] and other["current"] >= p["current"], "the iron loss slows the machine and asks for current")
        point.update({"speed_rpm_with_iron_loss_in_the_balance": q(drive.rpm(other["omega"]), "rpm"),
                      "current_with_iron_loss_in_the_balance": q(other["current"], "A")})
    # ---- the start
    tau_e = rated["electrical_time_constant"]
    tau_m = drive.DC_INERTIA * resistance / k ** 2
    if field == 1.0:
        core.check(abs(tau_m - rated["mechanical_time_constant"]) < 1e-12, "the mechanical time constant is that of the design")
    start = {"voltage": q(voltage, "V"), "runs": p["runs"]}
    if p["runs"]:
        run = simulate(voltage, k)
        core.check(abs(run["omega"] - p["omega"]) < 1e-3 * p["omega"] and abs(run["current"] - p["current"]) < 1e-3 * (voltage / resistance),
                   "the simulated start ends on the analytic operating point")
        finer = simulate(voltage, k, 2 * START_STEPS)
        core.check(abs(finer["peak"] - run["peak"]) < 1e-6 * run["peak"], "the peak of the current does not depend on the time step")
        core.check(run["peak"] < voltage / resistance, "the peak of the current stays below the standstill current")
        start.update({
            "peak_current": q(run["peak"], "A"), "peak_time": q(run["peak_time"], "s"),
            "peak_share_of_standstill_current": q(run["peak"] * resistance / voltage, "1"),
            "peak_multiple_of_rated_current": q(run["peak"] / drive.DC_CURRENT, "1"),
            "peak_torque": q(k * run["peak"], "N m"), "emf_at_peak_current": q(k * run["peak_omega"], "V"),
            "largest_speed": q(run["fastest"], "rad/s"), "largest_speed_rpm": q(drive.rpm(run["fastest"]), "rpm"),
            "largest_speed_time": q(run["fastest_time"], "s"), "overshoot": q(max(run["fastest"] / p["omega"] - 1.0, 0.0), "1"),
            "final_current": q(run["current"], "A"), "final_speed": q(run["omega"], "rad/s"), "final_speed_rpm": q(drive.rpm(run["omega"]), "rpm"),
            "duration": q(run["duration"], "s"),
            "trace": [{"time": q(t, "s"), "current": q(i, "A"), "speed_rpm": q(drive.rpm(w), "rpm")} for t, i, w in run["trace"]],
        })
    return {
        "model": MODEL,
        "validation_status": "analytical-example with a simulated start; assumed design data, not a measurement",
        "inputs": {"voltage": q(voltage, "V"), "field_share": q(field, "1")},
        "machine": {
            "constant": q(k, "V s/rad"), "resistance": q(resistance, "Ohm"), "inductance": q(drive.DC_INDUCTANCE, "H"),
            "inertia": q(drive.DC_INERTIA, "kg m2"),
            "electrical_time_constant": q(tau_e, "s"), "mechanical_time_constant": q(tau_m, "s"),
            "ratio_of_time_constants": q(tau_m / tau_e, "1"),
            "damping_without_load": q(0.5 * math.sqrt(tau_m / tau_e), "1"),
            "overshoots_without_load": tau_m < 4.0 * tau_e,
        },
        "rated": {
            "voltage": q(drive.DC_VOLTAGE, "V"), "current": q(drive.DC_CURRENT, "A"), "resistive_drop": q(resistance * drive.DC_CURRENT, "V"),
            "emf": q(emf, "V"), "speed": q(rated_omega, "rad/s"), "speed_rpm": q(drive.rpm(rated_omega), "rpm"), "torque": q(rated_torque, "N m"),
            "speed_drop_from_no_load": q(drive.DC_VOLTAGE / k - rated_omega, "rad/s"),
            "speed_drop_from_no_load_rpm": q(drive.rpm(drive.DC_VOLTAGE / k - rated_omega), "rpm"),
            "speed_drop_share_of_no_load_speed": q(1.0 - rated_omega * k / drive.DC_VOLTAGE, "1"),
            "current_limit_of_the_drive": q(drive.DC_CURRENT, "A"),
        },
        "line": {
            "no_load_speed": here["no_load_speed"], "no_load_speed_rpm": here["no_load_speed_rpm"],
            "stall_current": here["stall_current"], "stall_torque": here["stall_torque"],
            "stall_current_multiple_of_rated": q(voltage / resistance / drive.DC_CURRENT, "1"),
            "speed_drop_per_torque": q(resistance / k ** 2, "rad/s per N m"),
        },
        "load": {
            "friction": q(drive.DC_FRICTION, "N m"), "fan_coefficient": q(fan(), "N m s2/rad2"),
            "torque_at_rated_speed": q(load_torque(rated["omega"]), "N m"),
            "share_of_rated_torque_at_rated_speed": q(drive.LOAD_SHARE, "1"),
            "iron_loss_at_rated_speed": q(drive.DC_IRON_LOSS, "W"),
            "iron_loss_as_a_torque_at_rated_speed": q(drive.DC_IRON_LOSS / rated["omega"], "N m"),
            "note": "The balance of torques sets the air-gap torque against friction plus the fan. The friction is the machine's own, "
                    "bearings and brushes, counted with the load because both oppose the air-gap torque. The iron loss is left out of "
                    "the balance and taken off the power at the shaft, as the design does at the rated point.",
        },
        "point": point,
        "against_voltage": [point_row(value, field) for value in VOLTAGES],
        "against_field": [point_row(voltage, share) for share in FIELD_SHARES],
        "start": start,
        "assumptions": [core.ASSUMED,
                        "The load is the fan of the course drive: a constant friction torque plus a torque with the square of the speed, 80 % of the rated torque at rated speed.",
                        "The machine constant is in proportion to the field; resistance, inductance and constant do not change with current or temperature.",
                        "The balance of torques leaves the iron loss out; it is taken off the power at the shaft.",
                        "The start is from rest on an ideal source that steps to the armature voltage.",
                        "The damping printed is that of armature and inertia without any load torque; the simulated start holds the load."],
        "limitations": core.LIMITATIONS + ["No saturation, no armature reaction, no brush voltage and no heating are modelled.",
                                            "A real supply and real brushes would not carry the current of the simulated start.",
                                            "The design gives the iron loss at the rated field only: for a weaker field it is not reported."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--voltage", type=float, default=drive.DC_VOLTAGE, help="armature voltage in V (default: %(default)s)")
    parser.add_argument("--field", type=float, default=1.0, help="field as a share of the rated field (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.voltage, args.field)


if __name__ == "__main__":
    core.run_cli(main)
