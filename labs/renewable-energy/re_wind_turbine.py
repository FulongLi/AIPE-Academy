#!/usr/bin/env python3
"""The wind turbine of the course plant: the power in the wind, the power curve and its regions, and a year of wind.

Purpose
-------
Compute the power of the wind through the rotor and the share the turbine delivers, follow the operating point
along the power curve from cut-in to cut-out with what controls it in each region, compare a rotor of variable
speed with one held at one speed, and find the energy of a year and the capacity factor from the distribution of
wind speeds at the site.

Inputs
------
    --wind-speed  m/s  wind speed at which the operating point is evaluated, 0.5 ... 30 (default 8)

The rotor, the power coefficient, the speeds, the efficiency and the wind at the site are those of plant_design.py.
This lab restates none of their parameters.

Model
-----
    P_wind = 1/2 rho A v^3                      power of the wind through the swept area A
    lambda = omega R / v                        tip-speed ratio
    P      = eta c_p P_wind                     at the DC bus; c_p at most 16/27, the limit of an ideal rotor
    below cut-in and above cut-out              the turbine stands
    cut-in to rated                             the generator torque holds lambda at its best value: omega follows v
    rated to cut-out                            the rotor speed is held; the blades are pitched so that c_p falls and P stays at rated
    fixed speed                                 for comparison: the rotor at its rated speed at every wind, c_p from the curve of the design
    year                                        Weibull density f(v) of the site; mean power = integral of P(v) f(v) dv

Assumptions
-----------
All parameters are representative and assumed; the curve of the power coefficient is a shape typical of its kind
with assumed numbers. Steady wind, uniform over the rotor; generator and rectifier at a constant efficiency.
The distribution of wind speeds is assumed, not measured.

Outputs
-------
JSON: the rotor; the operating point at the wind speed asked for and at every step; the power curve; the comparison
with a fixed rotor speed; the year: mean power, energy, capacity factor, and how time and energy divide between the
regions.

Validation
----------
The power curve is plant_design.wind_power; the mean of the assumed distribution is the mean wind speed of the
design; the power coefficient never exceeds 16/27; a fixed rotor speed never delivers more than a variable one.

    python labs/renewable-energy/re_wind_turbine.py
    python labs/renewable-energy/re_wind_turbine.py --wind-speed 6
    python labs/renewable-energy/re_wind_turbine.py --wind-speed 14

Standard library only. A calculation on an assumed turbine and an assumed distribution of wind, not a measurement.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import inverter_core as core  # noqa: E402

q, positive = core.q, core.positive
MODEL = "aipe-academy-wind-turbine-1"
SPEEDS = tuple(float(v) for v in range(2, 23, 2))        # m/s: the steps of the interactive figure
BETZ = 16.0 / 27.0                                       # the largest power coefficient of an ideal rotor
RADIUS = plant.ROTOR_DIAMETER / 2.0
AREA = plant.swept_area()
RATED_SPEED = plant.rated_wind_speed()
RATED_OMEGA = plant.TIP_SPEED_RATIO * RATED_SPEED / RADIUS   # rad/s
HOURS_OF_A_YEAR = 8760.0
STEPS = 20000                                            # of the integral over the distribution
TOP = 40.0                                               # m/s, where the integral ends


def wind_power_through_the_rotor(speed: float) -> float:
    return 0.5 * plant.AIR_DENSITY * AREA * speed ** 3


def region(speed: float) -> str:
    if speed < plant.CUT_IN:
        return "below cut-in"
    if speed > plant.CUT_OUT:
        return "above cut-out"
    return "best tip-speed ratio" if speed < RATED_SPEED else "rated power"


def point(speed: float) -> dict:
    """The operating point of the turbine in a steady wind."""
    where = region(speed)
    running = where in ("best tip-speed ratio", "rated power")
    wind = wind_power_through_the_rotor(speed)
    bus = plant.wind_power(speed)
    shaft = bus / plant.WIND_EFFICIENCY
    omega = plant.TIP_SPEED_RATIO * min(speed, RATED_SPEED) / RADIUS if running else 0.0
    ratio = omega * RADIUS / speed
    return {"wind_speed": q(speed, "m/s"), "region": where, "power_of_the_wind": q(wind, "W"), "power_at_the_shaft": q(shaft, "W"),
            "power_at_the_dc_bus": q(bus, "W"), "power_coefficient": q(shaft / wind, "1"),
            "power_coefficient_the_blades_could_give": q(plant.power_coefficient(ratio), "1"),
            "tip_speed_ratio": q(ratio, "1"), "rotor_speed": q(omega * 30.0 / math.pi, "rpm"), "tip_speed": q(omega * RADIUS, "m/s"),
            "torque_at_the_shaft": q(shaft / omega if omega > 0.0 else 0.0, "Nm"),
            "what_controls_it": {"below cut-in": "nothing: the turbine stands", "above cut-out": "the brake: the turbine is stopped",
                                 "best tip-speed ratio": "the torque of the generator, which sets the rotor speed",
                                 "rated power": "the pitch of the blades, which spills the surplus"}[where]}


def fixed_speed_power(speed: float) -> float:
    """Power at the DC bus in W of the same rotor held at its rated speed at every wind."""
    if speed < plant.CUT_IN or speed > plant.CUT_OUT:
        return 0.0
    coefficient = plant.power_coefficient(RATED_OMEGA * RADIUS / speed)
    return min(plant.WIND_RATED_POWER, plant.WIND_EFFICIENCY * coefficient * wind_power_through_the_rotor(speed))


def density(speed: float) -> float:
    """Weibull density of the wind speed at the site, per m/s."""
    k, c = plant.WEIBULL_SHAPE, plant.weibull_scale()
    return (k / c) * (speed / c) ** (k - 1.0) * math.exp(-(speed / c) ** k) if speed > 0.0 else 0.0


def year() -> dict:
    step = TOP / STEPS
    mean_speed = mean_power = mean_fixed = mean_wind = 0.0
    time = {name: 0.0 for name in ("below cut-in", "best tip-speed ratio", "rated power", "above cut-out")}
    energy = dict(time)
    for k in range(STEPS):
        speed = (k + 0.5) * step
        weight = density(speed) * step
        power = plant.wind_power(speed)
        mean_speed += speed * weight
        mean_power += power * weight
        mean_fixed += fixed_speed_power(speed) * weight
        mean_wind += wind_power_through_the_rotor(speed) * weight
        time[region(speed)] += weight
        energy[region(speed)] += power * weight
    at_the_mean = plant.wind_power(plant.WIND_MEAN)
    return {"weibull_shape": q(plant.WEIBULL_SHAPE, "1"), "weibull_scale": q(plant.weibull_scale(), "m/s"), "mean_wind_speed": q(mean_speed, "m/s"),
            "mean_power": q(mean_power, "W"), "energy": q(mean_power * HOURS_OF_A_YEAR, "Wh"), "capacity_factor": q(mean_power / plant.WIND_RATED_POWER, "1"),
            "full_load_hours": q(mean_power * HOURS_OF_A_YEAR / plant.WIND_RATED_POWER, "h"),
            "power_at_the_mean_wind_speed": q(at_the_mean, "W"), "mean_power_over_power_at_the_mean_speed": q(mean_power / at_the_mean, "1"),
            "mean_power_of_the_wind_through_the_rotor": q(mean_wind, "W"),
            "share_of_the_time": {name: q(value, "1") for name, value in time.items()},
            "share_of_the_energy": {name: q(value / mean_power, "1") for name, value in energy.items()},
            "fixed_speed": {"mean_power": q(mean_fixed, "W"), "energy": q(mean_fixed * HOURS_OF_A_YEAR, "Wh"),
                            "share_of_the_variable_speed_energy": q(mean_fixed / mean_power, "1")}}


def analyse(wind_speed: float = 8.0) -> dict:
    positive("wind-speed", wind_speed)
    if not 0.5 <= wind_speed <= 30.0:
        raise ValueError(f"wind-speed must lie between 0.5 m/s and 30 m/s, got {wind_speed!r}")
    annual = year()
    if abs(annual["mean_wind_speed"]["value"] - plant.WIND_MEAN) > 1e-3:
        raise ValueError("internal check failed: the mean of the distribution is not the mean wind speed of the design")
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"wind_speed": q(wind_speed, "m/s"), "note": "The turbine and the wind of plant_design.py; every parameter is assumed."},
        "rotor": {"diameter": q(plant.ROTOR_DIAMETER, "m"), "swept_area": q(AREA, "m2"), "air_density": q(plant.AIR_DENSITY, "kg/m3"),
                  "largest_power_coefficient": q(plant.CP_MAX, "1"), "limit_of_an_ideal_rotor": q(BETZ, "1"),
                  "share_of_that_limit": q(plant.CP_MAX / BETZ, "1"), "best_tip_speed_ratio": q(plant.TIP_SPEED_RATIO, "1"),
                  "efficiency_of_generator_and_rectifier": q(plant.WIND_EFFICIENCY, "1"), "rated_power": q(plant.WIND_RATED_POWER, "W"),
                  "cut_in": q(plant.CUT_IN, "m/s"), "rated_wind_speed": q(RATED_SPEED, "m/s"), "cut_out": q(plant.CUT_OUT, "m/s"),
                  "rated_rotor_speed": q(RATED_OMEGA * 30.0 / math.pi, "rpm"), "rated_tip_speed": q(RATED_OMEGA * RADIUS, "m/s"),
                  "rated_torque_at_the_shaft": q(plant.WIND_RATED_POWER / plant.WIND_EFFICIENCY / RATED_OMEGA, "Nm")},
        "operating_point": point(wind_speed),
        "against_wind_speed": [point(speed) for speed in SPEEDS],
        "fixed_speed": {"rotor_speed": q(RATED_OMEGA * 30.0 / math.pi, "rpm"),
                        "at_the_wind_speed": {"power_at_the_dc_bus": q(fixed_speed_power(wind_speed), "W"),
                                              "tip_speed_ratio": q(RATED_OMEGA * RADIUS / wind_speed, "1"),
                                              "power_coefficient": q(plant.power_coefficient(RATED_OMEGA * RADIUS / wind_speed), "1"),
                                              "share_of_the_variable_speed_power": q(fixed_speed_power(wind_speed) / plant.wind_power(wind_speed)
                                                                                     if plant.wind_power(wind_speed) > 0.0 else 0.0, "1")}},
        "year": annual,
        "assumptions": ["Every parameter is representative and assumed; the curve of the power coefficient is a typical shape with assumed numbers.",
                        "Steady wind, uniform over the rotor; generator and rectifier at a constant efficiency.",
                        "The distribution of wind speeds at the site is an assumed Weibull distribution, not a measured one."],
        "limitations": ["A calculation on an assumed turbine and an assumed distribution of wind, not a measurement.",
                        "Gusts, turbulence, the tower, the dynamics of rotor and pitch, and losses that vary with load are not modelled."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--wind-speed", type=float, default=8.0, help="wind speed in m/s (default: %(default)s)")
    return analyse(parser.parse_args().wind_speed)


if __name__ == "__main__":
    core.run_cli(main)
