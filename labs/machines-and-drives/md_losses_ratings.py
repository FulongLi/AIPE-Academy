"""Lab - Losses, efficiency and ratings: the DC machine of the course drive between its terminals and its shaft.

Purpose
    Not all the power that enters a machine arrives at its shaft. The script separates the losses of the DC machine
    of the course drive at an operating point, computes its efficiency, shows how each loss grows with the current
    and with the speed, states what the rated values fence in, and computes how long an overload may last before the
    winding is as warm as the rating allows.

Inputs (the defaults are the course drive, labs/machines-and-drives/drive_design.py)
    --current    armature current in A (default: the rated 16 A)
    --speed      angular speed in rad/s (default: the rated speed of the DC machine)
    --overload   armature current of the overload as a multiple of the rated current, above 1 (default 1.5, the
                 step the lesson is drawn at)
    --preload    armature current before the overload as a share of the rated current, 0 to 1 (default: the share
                 of the rated torque that the fan load of the course drive asks for, taken as the same share of the
                 rated current, the small torque of the iron loss left aside; 0 is a start from cold)

Model
    armature     voltage = k w + R i; copper loss R i^2, with the square of the current
    air gap      power k w i crosses the air gap (the lesson before this one)
    iron         the iron loss of the design at rated speed and rated field, growing with the square of the speed
    friction     a constant friction torque, so its power grows in proportion to the speed
    field        the separate excitation: a constant power, supplied beside the armature
    shaft        air-gap power less iron loss and friction; efficiency = shaft power / (armature power + field power)
    winding      the temperature rise of the armature winding above its surroundings follows the armature copper
                 loss with one time constant. It is counted in per cent of the rise that continuous operation at the
                 rated current ends at, which is the rise the rating allows: a current of x times the rated current
                 would end at x^2 times 100 %. No temperature, ambient or thermal resistance is assumed.
    overload     the winding starts from the steady rise of the preload and may be overloaded until its rise is
                 100 %: t = tau ln((x^2 - p^2) / (x^2 - 1))

Outputs (JSON)
    point            the powers and losses from the terminals to the shaft at --current and --speed, the efficiency
    against_current  the losses and the efficiency against the current, at --speed and at half of it
    against_speed    the losses and the efficiency against the speed, at --current
    ratings          the rated values, what each limits, and the speed at which the rated voltage is reached
    thermal          the time constant, the rise before the overload, the overload of --overload and one row per
                     step of the interactive figure

Validation performed by the script
    The losses and the shaft power add up to the input. The rated point is the one of the course drive. The time
    an overload may last, put into the first-order response and into a numerical integration of the heating of the
    winding, ends at 100 % of the allowed rise.

Limits
    A calculation on a model with assumed parameters, not a measurement. The resistance does not grow with the
    temperature, the brushes drop no voltage, there is no stray loss, and the cooling does not depend on the speed.
    The thermal model is one time constant driven by the armature copper loss alone; a real machine has several, and
    its other losses warm the winding too.

Reproduce
    python labs/machines-and-drives/md_losses_ratings.py
    python labs/machines-and-drives/md_losses_ratings.py --overload 2.5
    python labs/machines-and-drives/md_losses_ratings.py --preload 0
"""
from __future__ import annotations

import argparse
import math

import drive_design as drive
import md_core as core
from md_core import q

MODEL = "aipe-academy-losses-efficiency-and-ratings-1"
OVERLOADS = (1.1, 1.3, 1.5, 1.7, 1.9, 2.1, 2.3, 2.5)    # times the rated current: the steps of the interactive figure
DEFAULT_OVERLOAD = 1.5
CURRENT_SHARES = tuple(k / 100.0 for k in range(0, 101))  # of the rated current
SPEED_SHARES = tuple(k / 20.0 for k in range(0, 21))    # of the rated speed
ALLOWED_RISE = 1.0                                      # the rise of continuous rated operation, by definition


def point(current: float, omega: float) -> dict:
    """Powers and losses from the terminals to the shaft at an armature current and a speed."""
    rated = drive.dc_rated()
    emf = drive.DC_CONSTANT * omega
    voltage = emf + drive.DC_RESISTANCE * current
    copper = drive.DC_RESISTANCE * current ** 2
    iron = drive.DC_IRON_LOSS * (omega / rated["omega"]) ** 2
    friction = drive.DC_FRICTION * omega
    air_gap = emf * current
    shaft = air_gap - iron - friction
    power_in = voltage * current + drive.DC_FIELD_POWER
    losses = copper + iron + friction + drive.DC_FIELD_POWER
    core.check(abs(power_in - shaft - losses) < 1e-9 * power_in, "the losses and the shaft power add up to the input")
    return {"current": q(current, "A"), "current_share": q(current / drive.DC_CURRENT, "1"),
            "speed": q(omega, "rad/s"), "speed_rpm": q(drive.rpm(omega), "rpm"), "speed_share": q(omega / rated["omega"], "1"),
            "armature_voltage": q(voltage, "V"), "emf": q(emf, "V"),
            "armature_power": q(voltage * current, "W"), "field_power": q(drive.DC_FIELD_POWER, "W"), "input_power": q(power_in, "W"),
            "copper_loss": q(copper, "W"), "air_gap_power": q(air_gap, "W"), "iron_loss": q(iron, "W"), "friction_loss": q(friction, "W"),
            "shaft_power": q(shaft, "W"), "total_loss": q(losses, "W"),
            "loss_that_follows_the_current": q(copper, "W"), "loss_that_does_not": q(iron + friction + drive.DC_FIELD_POWER, "W"),
            "efficiency": q(max(shaft, 0.0) / power_in, "1")}


def steady_rise(share: float) -> float:
    """Rise of the winding that a current of `share` times the rated current ends at, as a share of the allowed rise."""
    return share ** 2


def rise(time: float, overload: float, preload: float) -> float:
    """Rise of the winding `time` seconds after the current went from `preload` to `overload` times the rated current."""
    end, start = steady_rise(overload), steady_rise(preload)
    return end - (end - start) * math.exp(-time / drive.DC_THERMAL_TIME_CONSTANT)


def allowed_time(overload: float, preload: float) -> float:
    """Seconds until the rise of the winding is the allowed one."""
    end, start = steady_rise(overload), steady_rise(preload)
    return drive.DC_THERMAL_TIME_CONSTANT * math.log((end - start) / (end - ALLOWED_RISE))


def integrated_rise(time: float, overload: float, preload: float, steps: int = 20000) -> float:
    """The same rise by stepping d(rise)/dt = (end - rise) / tau with the midpoint rule: a check of the closed form."""
    value, dt = steady_rise(preload), time / steps
    for _ in range(steps):
        half = value + 0.5 * dt * (steady_rise(overload) - value) / drive.DC_THERMAL_TIME_CONSTANT
        value += dt * (steady_rise(overload) - half) / drive.DC_THERMAL_TIME_CONSTANT
    return value


def overload_row(overload: float, preload: float) -> dict:
    time = allowed_time(overload, preload)
    core.check(abs(rise(time, overload, preload) - ALLOWED_RISE) < 1e-9, "the rise is the allowed one at the end of the overload")
    core.check(abs(integrated_rise(time, overload, preload) - ALLOWED_RISE) < 1e-6, "the integrated heating agrees with the closed form")
    return {"overload": q(overload, "1"), "current": q(overload * drive.DC_CURRENT, "A"),
            "copper_loss": q(drive.DC_RESISTANCE * (overload * drive.DC_CURRENT) ** 2, "W"),
            "copper_loss_share_of_rated": q(steady_rise(overload), "1"),
            "steady_rise": q(100.0 * steady_rise(overload), "%"),
            "allowed_time": q(time, "s"), "allowed_time_min": q(time / 60.0, "min"),
            "allowed_time_share_of_time_constant": q(time / drive.DC_THERMAL_TIME_CONSTANT, "1")}


def analyse(current: float = drive.DC_CURRENT, omega: float | None = None, overload: float = DEFAULT_OVERLOAD,
            preload: float = drive.LOAD_SHARE) -> dict:
    rated = drive.dc_rated()
    omega = rated["omega"] if omega is None else omega
    core.positive("current", current)
    core.positive("speed", omega)
    core.finite("overload", overload)
    core.within("preload", preload, 0.0, 1.0)
    if overload <= 1.0:
        raise ValueError(f"overload must be above 1: at the rated current or below it the winding never reaches the allowed rise, got {overload!r}")
    here = point(current, omega)
    at_rated = point(drive.DC_CURRENT, rated["omega"])
    for key, value in (("copper_loss", rated["copper_loss"]), ("friction_loss", rated["friction_loss"]), ("iron_loss", drive.DC_IRON_LOSS),
                       ("shaft_power", rated["shaft_power"]), ("efficiency", rated["efficiency"]), ("armature_voltage", drive.DC_VOLTAGE)):
        core.check(abs(at_rated[key]["value"] - value) < 1e-9 * abs(value), f"the rated point is the one of the course drive ({key})")
    no_load = drive.DC_VOLTAGE / drive.DC_CONSTANT
    return {
        "model": MODEL,
        "validation_status": "analytical-example; assumed design data, not a measurement",
        "inputs": {"current": q(current, "A"), "speed": q(omega, "rad/s"), "speed_rpm": q(drive.rpm(omega), "rpm"),
                   "overload": q(overload, "1"), "preload": q(preload, "1")},
        "point": here,
        "against_current": {
            "at_the_speed": [point(share * drive.DC_CURRENT, omega) for share in CURRENT_SHARES],
            "at_half_the_speed": [point(share * drive.DC_CURRENT, 0.5 * omega) for share in CURRENT_SHARES],
        },
        "against_speed": [point(current, share * rated["omega"]) for share in SPEED_SHARES],
        "ratings": {
            "current": q(drive.DC_CURRENT, "A"), "voltage": q(drive.DC_VOLTAGE, "V"), "constant": q(drive.DC_CONSTANT, "V s/rad"),
            "speed": q(rated["omega"], "rad/s"), "speed_rpm": q(drive.rpm(rated["omega"]), "rpm"),
            "torque": q(rated["torque"], "N m"), "shaft_power": q(rated["shaft_power"], "W"),
            "speed_at_rated_voltage_without_current_rpm": q(drive.rpm(no_load), "rpm"),
            "what_each_limits": {
                "current": "the temperature of the winding: the copper loss grows with the square of the current",
                "voltage": "the insulation, and with the flux the speed at which the back-EMF uses the voltage up",
                "flux": "saturation: beyond the rated field more field current adds little flux",
                "speed": "none of its own: the rated speed is the speed reached at rated voltage and rated current. The largest speed the rotor, "
                         "the bearings and the commutator may turn at is a separate, mechanical limit, which the design does not state",
            },
        },
        "thermal": {
            "time_constant": q(drive.DC_THERMAL_TIME_CONSTANT, "s"), "time_constant_min": q(drive.DC_THERMAL_TIME_CONSTANT / 60.0, "min"),
            "allowed_rise": q(100.0 * ALLOWED_RISE, "%"),
            "preload_current": q(preload * drive.DC_CURRENT, "A"), "preload_share": q(100.0 * preload, "%"),
            "rise_before_the_overload": q(100.0 * steady_rise(preload), "%"),
            "overload": overload_row(overload, preload),
            "from_cold": overload_row(overload, 0.0),
            "steps": [overload_row(x, preload) for x in OVERLOADS],
        },
        "assumptions": [core.ASSUMED,
                        "The iron loss grows with the square of the speed, the friction torque is constant and the field takes a constant power, as the course drive states them.",
                        "The temperature rise of the winding follows the armature copper loss alone, with the one thermal time constant of the course drive; "
                        "it is counted in per cent of the rise of continuous operation at the rated current, which is taken as the rise the rating allows.",
                        "Before the overload the machine has run long enough on the preload for its winding to be in the steady state; "
                        "the default preload is the share of the rated torque that the fan load of the course drive asks for at rated speed, taken as the same share of the rated current. "
                        "The torque of the iron loss, which the armature current must also supply and which would raise that current and the rise slightly, is left aside."],
        "limitations": core.LIMITATIONS + ["No temperature is computed: the design holds no ambient, no thermal resistance and no limit of the insulation.",
                                           "One time constant and one source of heat; the resistance does not grow with temperature; the cooling does not depend on the speed."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--current", type=float, default=drive.DC_CURRENT, help="armature current in A (default: %(default)s)")
    parser.add_argument("--speed", type=float, default=None, help="angular speed in rad/s (default: the rated speed of the DC machine)")
    parser.add_argument("--overload", type=float, default=DEFAULT_OVERLOAD, help="overload current as a multiple of the rated current (default: %(default)s)")
    parser.add_argument("--preload", type=float, default=drive.LOAD_SHARE, help="current before the overload as a share of the rated current (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.current, args.speed, args.overload, args.preload)


if __name__ == "__main__":
    core.run_cli(main)
