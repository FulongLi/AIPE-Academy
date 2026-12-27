"""Lab - The mechanical side of a drive: load, inertia and four quadrants, on the DC machine of the course drive.

Purpose
    A drive changes its speed only as fast as the torque that is left over can accelerate its inertia. The script
    steps the equation of motion of the DC machine of the course drive with its fan load: the start under a current
    limit, the limit below which the drive never reaches its rated speed, the point where the torque-speed line of
    the machine meets the load and whether that point is stable, the four quadrants of torque and speed, the stop by
    braking with the energy it takes out of the drive, and what a gear does to an inertia and a torque.

Inputs (the defaults are the course drive, labs/machines-and-drives/drive_design.py)
    --limit     current limit of the drive in A, above the current the friction needs and up to the rated current
                (default: the rated 16 A, to which the drive limits the current)
    --inertia   moment of inertia of machine and load in kg m^2 (default: the 0.10 kg m^2 of the course drive)
    --ratio     gear ratio, motor speed over load speed, 1 or more (default: the ratio 3 of the course drive)

Model
    machine      a source of torque T = k i in the air gap; the drive holds the current at its limit while the speed
                 changes, and holds the rated speed once it is reached (how it does that is not part of this lab)
    load         the fan load of the course drive: a constant friction torque plus a torque that grows with the
                 square of the speed, T_L = T_f + k_fan w^2. The iron loss of the machine is not part of it: the
                 torque is the air-gap torque and the load torque is the fan load of the design, nothing else.
    motion       J dw/dt = T - T_L(w), stepped with the classical fourth-order Runge-Kutta rule
    start        from standstill with T = k i_limit. With a square-law load the closed form is
                 w(t) = w_end tanh(t / t0), w_end = sqrt((T - T_f) / k_fan), t0 = J / (k_fan w_end)
    stop         from the rated speed with T = -k i_limit, the load torque helping. Closed form of the time:
                 t = J / sqrt(b k_fan) atan(w sqrt(k_fan / b)), b = k i_limit + T_f
    line         the torque-speed line of the machine at its rated voltage, T = k (V - k w) / R, which meets the
                 load where the two torques are equal; the point is stable if the load torque rises faster with the
                 speed than the motor torque does
    gear         ratio n = motor speed / load speed, without loss: an inertia behind it counts J / n^2 at the motor
                 shaft and a torque T / n

Outputs (JSON)
    load         the fan load, the three shapes of load torque against the speed, what the load asks at rated speed
    start        the start under --limit: speed against time, the time to the rated speed, the two estimates
    steps        one row per step of the interactive figure: the limits 10 A to 16 A
    operating_point   where the line of the machine at rated voltage meets the load, the two slopes, stable or not
    quadrants    the four quadrants: signs of speed and torque, direction of the power
    stop         the stop by braking at --limit and by coasting, and where the kinetic energy goes: what the load
                 takes, what enters the machine through the air gap, what its armature resistance turns into heat
                 and what reaches its terminals; the speed below which the supply still feeds power in while the
                 machine brakes; the iron-loss torque that the stop leaves out
    gear         the factors of a gear of --ratio, and the load of the design seen through such a gear

Validation performed by the script
    The stepped start agrees with its closed form at every sample and in the time to the rated speed; the stepped
    stop agrees with its closed form in time and in energy; the energies of the stop add up to the kinetic energy;
    the operating point lies on both curves.

Limits
    A calculation on a model with assumed parameters, not a measurement. The current is at its limit at once (the
    armature inductance is left out), the shaft is stiff, the friction torque is constant down to standstill, and
    the supply takes back whatever reaches the terminals of the machine. The iron loss is left out of the stop: with
    the field on it brakes as well, so the coasting time is an upper figure.

Reproduce
    python labs/machines-and-drives/md_load_quadrants.py
    python labs/machines-and-drives/md_load_quadrants.py --limit 13
    python labs/machines-and-drives/md_load_quadrants.py --inertia 0.2
"""
from __future__ import annotations

import argparse
import math

import drive_design as drive
import md_core as core
from md_core import q

MODEL = "aipe-academy-mechanical-load-and-four-quadrants-1"
LIMITS = tuple(float(a) for a in range(10, 17))    # A: the steps of the interactive figure
TIME_AXIS = 2.0                                    # s: the time every frame of the interactive figure shows
STEP = 1e-4                                        # s: step of the integration
SAMPLE = 200                                       # steps between two samples that are returned
SHARES = tuple(k / 20.0 for k in range(0, 21))     # of the rated speed, for the shapes of load torque


def series(values, unit: str) -> dict:
    """A curve: its values in one unit."""
    return {"values": [value + 0.0 for value in values], "unit": unit}


def fan() -> float:
    rated = drive.dc_rated()
    return drive.fan_coefficient(rated["torque"], drive.DC_FRICTION, rated["omega"])


def load_torque(omega: float) -> float:
    """The fan load of the course drive at a speed that is not negative."""
    return drive.DC_FRICTION + fan() * omega ** 2


def rk4(omega: float, torque: float, inertia: float, dt: float) -> float:
    """One step of J dw/dt = torque - load_torque(w)."""
    rate = lambda w: (torque - load_torque(max(w, 0.0))) / inertia
    k1 = rate(omega)
    k2 = rate(omega + 0.5 * dt * k1)
    k3 = rate(omega + 0.5 * dt * k2)
    k4 = rate(omega + dt * k3)
    return omega + dt * (k1 + 2.0 * k2 + 2.0 * k3 + k4) / 6.0


# ----------------------------------------------------------------------------- the start
def start_closed_form(limit: float, inertia: float) -> dict:
    rated = drive.dc_rated()
    end = math.sqrt((drive.DC_CONSTANT * limit - drive.DC_FRICTION) / fan())    # where torque and load are equal
    t0 = inertia / (fan() * end)
    return {"end": end, "t0": t0, "time": t0 * math.atanh(rated["omega"] / end) if end > rated["omega"] else None}


def start(limit: float, inertia: float) -> dict:
    """The start from standstill with the current at the limit, stepped; the rated speed is held once it is reached."""
    rated = drive.dc_rated()
    torque, closed = drive.DC_CONSTANT * limit, start_closed_form(limit, inertia)
    omega, reached, samples = 0.0, None, [(0.0, 0.0)]
    for k in range(1, int(round(TIME_AXIS / STEP)) + 1):
        if reached is None:
            after = rk4(omega, torque, inertia, STEP)
            if after >= rated["omega"]:
                reached = (k - 1) * STEP + STEP * (rated["omega"] - omega) / (after - omega)
                after = rated["omega"]
            else:
                core.check(abs(after - closed["end"] * math.tanh(k * STEP / closed["t0"])) < 1e-6 * rated["omega"],
                           "the stepped start agrees with its closed form")
            omega = after
        if k % SAMPLE == 0:
            samples.append((k * STEP, omega))
    if reached is None and closed["time"] is not None and closed["time"] < TIME_AXIS:
        core.check(False, "the stepped start reaches the rated speed where the closed form does")
    if reached is not None:
        core.check(abs(reached - closed["time"]) < 1e-6, "the time to the rated speed agrees with its closed form")
    settles = min(closed["end"], rated["omega"])
    asked = load_torque(rated["omega"])
    return {"limit": q(limit, "A"), "torque": q(torque, "N m"),
            "torque_left_at_standstill": q(torque - load_torque(0.0), "N m"),
            "torque_left_at_rated_speed": q(torque - asked + 0.0, "N m"),
            "reaches_rated_speed": closed["time"] is not None,
            "time_to_rated_speed": None if closed["time"] is None else q(closed["time"], "s"),
            "time_to_rated_speed_stepped": None if reached is None else q(reached, "s"),
            "settles_at": q(settles, "rad/s"), "settles_at_rpm": q(drive.rpm(settles), "rpm"),
            "current_once_settled": q(load_torque(settles) / drive.DC_CONSTANT, "A"),
            "speed_at_the_end_of_the_axis_rpm": q(drive.rpm(omega), "rpm"),
            "time": series((t for t, _ in samples), "s"), "speed_rpm": series((drive.rpm(w) for _, w in samples), "rpm")}


# ----------------------------------------------------------------------------- the operating point
def motor_torque(omega: float, voltage: float = drive.DC_VOLTAGE) -> float:
    """The torque-speed line of the DC machine at an armature voltage: T = k (V - k w) / R."""
    return drive.DC_CONSTANT * (voltage - drive.DC_CONSTANT * omega) / drive.DC_RESISTANCE


def operating_point(inertia: float) -> dict:
    k, r, kf = drive.DC_CONSTANT, drive.DC_RESISTANCE, fan()
    slope_motor = -k ** 2 / r
    stall = k * drive.DC_VOLTAGE / r
    omega = (slope_motor + math.sqrt(slope_motor ** 2 + 4.0 * kf * (stall - drive.DC_FRICTION))) / (2.0 * kf)
    core.check(abs(motor_torque(omega) - load_torque(omega)) < 1e-9 * stall, "the operating point lies on both curves")
    slope_load = 2.0 * kf * omega
    return {"speed": q(omega, "rad/s"), "speed_rpm": q(drive.rpm(omega), "rpm"), "torque": q(load_torque(omega), "N m"),
            "current": q(load_torque(omega) / k, "A"),
            "slope_of_the_motor_torque": q(slope_motor, "N m s/rad"), "slope_of_the_load_torque": q(slope_load, "N m s/rad"),
            "stable": slope_load > slope_motor,
            "time_constant_of_a_disturbance": q(inertia / (slope_load - slope_motor), "s"),
            "torque_at_standstill": q(stall, "N m"), "no_load_speed_rpm": q(drive.rpm(drive.DC_VOLTAGE / k), "rpm"),
            "line": [{"speed_rpm": q(drive.rpm(w), "rpm"), "torque": q(round(motor_torque(w), 9) + 0.0, "N m")}
                     for w in (0.0, omega, drive.DC_VOLTAGE / k)]}


# ----------------------------------------------------------------------------- the stop
def stop(torque: float, inertia: float, every: int = 100) -> dict:
    """From the rated speed to standstill with a braking torque (0 is coasting), the load torque helping."""
    rated = drive.dc_rated()
    omega, time, to_machine, to_load, samples = rated["omega"], 0.0, 0.0, 0.0, []
    power = lambda w: (torque * w, load_torque(w) * w)
    k = 0
    while omega > 0.0:
        if k % every == 0:
            samples.append((time, omega))
        after = rk4(omega, -torque, inertia, STEP)
        dt = STEP if after > 0.0 else STEP * omega / (omega - after)
        after = max(after, 0.0)
        middle = rk4(omega, -torque, inertia, 0.5 * dt)
        (a, c), (m, e), (b, g) = power(omega), power(middle), power(after)            # Simpson's rule over the step
        to_machine += dt * (a + 4.0 * m + b) / 6.0
        to_load += dt * (c + 4.0 * e + g) / 6.0
        omega, time, k = after, time + dt, k + 1
    samples.append((time, 0.0))
    b, kf = torque + drive.DC_FRICTION, fan()
    closed_time = inertia / math.sqrt(b * kf) * math.atan(rated["omega"] * math.sqrt(kf / b))
    closed_energy = inertia * torque / (2.0 * kf) * math.log(1.0 + kf * rated["omega"] ** 2 / b)
    kinetic = 0.5 * inertia * rated["omega"] ** 2
    core.check(abs(time - closed_time) < 1e-5, "the time of the stepped stop agrees with its closed form")
    core.check(abs(to_machine - closed_energy) < 1e-6 * kinetic, "the energy the machine takes agrees with its closed form")
    core.check(abs(to_machine + to_load - kinetic) < 1e-6 * kinetic, "the energies of the stop add up to the kinetic energy")
    current = torque / drive.DC_CONSTANT
    copper = drive.DC_RESISTANCE * current ** 2 * time
    feeds = drive.DC_RESISTANCE * current / drive.DC_CONSTANT      # k w < R i: the back-EMF is smaller than the resistive drop
    return {"braking_torque": q(torque, "N m"), "current": q(-current + 0.0, "A"), "time": q(time, "s"),
            "energy_into_the_machine": q(to_machine, "J"), "energy_into_the_load": q(to_load, "J"),
            "share_into_the_machine": q(to_machine / kinetic, "1"),
            "armature_copper": q(copper, "J"), "energy_at_the_terminals": q(to_machine - copper, "J"),
            "speed_below_which_the_supply_still_feeds_in": q(feeds, "rad/s"),
            "speed_below_which_the_supply_still_feeds_in_rpm": q(drive.rpm(feeds), "rpm"),
            "power_into_the_machine_at_the_start": q(torque * rated["omega"], "W"),
            "power_into_the_load_at_the_start": q(load_torque(rated["omega"]) * rated["omega"], "W"),
            "samples": {"time": series((t for t, _ in samples), "s"), "speed_rpm": series((drive.rpm(w) for _, w in samples), "rpm"),
                        "power_into_the_machine": series((torque * w for _, w in samples), "W"),
                        "power_into_the_load": series((load_torque(w) * w if w > 0.0 else 0.0 for _, w in samples), "W")}}


# ----------------------------------------------------------------------------- the lab
def analyse(limit: float = drive.DC_CURRENT, inertia: float = drive.DC_INERTIA, ratio: float = drive.GEAR_RATIO) -> dict:
    rated = drive.dc_rated()
    core.positive("limit", limit)
    core.positive("inertia", inertia)
    core.finite("ratio", ratio)
    least = drive.DC_FRICTION / drive.DC_CONSTANT
    if limit <= least:
        raise ValueError(f"limit must be above {least:.3f} A, the current that the friction torque alone needs: below it the drive does not start, got {limit!r}")
    if limit > drive.DC_CURRENT:
        raise ValueError(f"limit must not be above the rated current of {drive.DC_CURRENT:g} A, to which the course drive limits the current, got {limit!r}")
    if ratio < 1.0:
        raise ValueError(f"ratio must be 1 or more: the gear of the course drive lets the motor turn faster than the load, got {ratio!r}")
    asked = load_torque(rated["omega"])
    torque = drive.DC_CONSTANT * limit
    kinetic = 0.5 * inertia * rated["omega"] ** 2
    if inertia == drive.DC_INERTIA:
        core.check(abs(kinetic - rated["kinetic_energy"]) < 1e-9, "the kinetic energy is the one of the course drive")
    core.check(abs(asked - drive.LOAD_SHARE * rated["torque"]) < 1e-9, "the load asks for its share of the rated torque at rated speed")
    here = start(limit, inertia)
    power = rated["torque"] * rated["omega"]
    return {
        "model": MODEL,
        "validation_status": "analytical-example; assumed design data, not a measurement",
        "inputs": {"limit": q(limit, "A"), "inertia": q(inertia, "kg m2"), "ratio": q(ratio, "1")},
        "machine": {"constant": q(drive.DC_CONSTANT, "N m/A"), "rated_current": q(drive.DC_CURRENT, "A"), "rated_torque": q(rated["torque"], "N m"),
                    "rated_speed": q(rated["omega"], "rad/s"), "rated_speed_rpm": q(drive.rpm(rated["omega"]), "rpm"),
                    "kinetic_energy_at_rated_speed": q(kinetic, "J")},
        "load": {
            "friction": q(drive.DC_FRICTION, "N m"), "fan_coefficient": q(fan(), "N m s2/rad2"),
            "torque_at_rated_speed": q(asked, "N m"), "share_of_rated_torque": q(asked / rated["torque"], "1"),
            "current_it_needs_at_rated_speed": q(asked / drive.DC_CONSTANT, "A"),
            "power_at_rated_speed": q(asked * rated["omega"], "W"),
            "shapes": [{"speed_share": q(s, "1"), "speed_rpm": q(drive.rpm(s * rated["omega"]), "rpm"),
                        "fan_load": q(load_torque(s * rated["omega"]), "N m"),
                        "constant": q(asked, "N m"), "proportional": q(asked * s, "N m"), "square": q(asked * s ** 2, "N m")} for s in SHARES],
        },
        "start": dict(here, **{
            "estimate_without_load": q(inertia * rated["omega"] / torque, "s"),
            "estimate_with_the_load_of_rated_speed": None if torque <= asked else q(inertia * rated["omega"] / (torque - asked), "s"),
        }),
        "steps": [start(a, inertia) for a in LIMITS],
        "least_limit_that_reaches_rated_speed": q(asked / drive.DC_CONSTANT, "A"),
        "operating_point": operating_point(inertia),
        "quadrants": {
            "power_at_rated_torque_and_speed": q(power, "W"),
            "list": [
                {"name": "motoring forwards", "speed": "+", "torque": "+", "power": q(power, "W"), "direction": "from the supply to the load"},
                {"name": "braking forwards", "speed": "+", "torque": "-", "power": q(-power, "W"), "direction": "from the load into the machine through the air gap: the machine generates, except at very low speed"},
                {"name": "motoring backwards", "speed": "-", "torque": "-", "power": q(power, "W"), "direction": "from the supply to the load"},
                {"name": "braking backwards", "speed": "-", "torque": "+", "power": q(-power, "W"), "direction": "from the load into the machine through the air gap: the machine generates, except at very low speed"},
            ],
        },
        "stop": {"kinetic_energy": q(kinetic, "J"), "braking": stop(torque, inertia), "coasting": stop(0.0, inertia, every=1000),
                 "iron_loss_torque_at_rated_speed_left_out": q(drive.DC_IRON_LOSS / rated["omega"], "N m"),
                 "where_the_energy_can_go": ["back into the supply, if the supply can take it", "into a capacitor of the DC link, whose voltage rises",
                                             "into a braking resistor", "into the losses of the machine and of the load"]},
        "gear": {"ratio": q(ratio, "1"), "inertia_factor": q(1.0 / ratio ** 2, "1"), "torque_factor": q(1.0 / ratio, "1"),
                 "illustration": {"what": "the inertia of the course drive and the torque its fan asks at rated speed, if they sat behind the gear; "
                                          "the design gives the ratio only",
                                  "inertia_at_the_load_shaft": q(inertia, "kg m2"), "inertia_at_the_motor_shaft": q(inertia / ratio ** 2, "kg m2"),
                                  "torque_at_the_load_shaft": q(asked, "N m"), "torque_at_the_motor_shaft": q(asked / ratio, "N m")}},
        "assumptions": [core.ASSUMED,
                        "The machine is a source of air-gap torque k i; the drive holds the current at its limit while the speed changes and holds the rated speed once it is reached.",
                        "The load torque is the fan load of the course drive: a constant friction torque plus a torque with the square of the speed. "
                        "The iron loss of the machine is not counted as a load torque. The friction torque is the machine's own (bearings and brushes); "
                        "it is counted with the load because both oppose the air-gap torque.",
                        "The gear has no loss and no inertia of its own."],
        "limitations": core.LIMITATIONS + ["The current is at its limit at once: the armature inductance and the loops of the drive are left out.",
                                           "The course drive holds no DC-link capacitance and no braking resistor: where the energy of braking goes is said in words, "
                                           "and the supply is taken to accept what reaches the terminals of the machine.",
                                           "The stop and the coasting leave out the iron loss, which with the field on is a further braking torque "
                                           "(its size at rated speed is printed): the coasting time is an upper figure.",
                                           "The friction torque is constant down to standstill and the shaft is stiff."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--limit", type=float, default=drive.DC_CURRENT, help="current limit of the drive in A (default: %(default)s)")
    parser.add_argument("--inertia", type=float, default=drive.DC_INERTIA, help="moment of inertia in kg m^2 (default: %(default)s)")
    parser.add_argument("--ratio", type=float, default=drive.GEAR_RATIO, help="gear ratio, motor speed over load speed (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.limit, args.inertia, args.ratio)


if __name__ == "__main__":
    core.run_cli(main)
