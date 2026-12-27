#!/usr/bin/env python3
"""Wind generators and their converters: fixed speed, doubly fed and full converter, on the rotor of the course plant.

Purpose
-------
Set three generator concepts beside each other on the same rotor: an induction generator straight on the network,
a doubly-fed generator with a converter in its rotor circuit, and the generator of the course plant behind a
converter for its full power. Compare their speed range and the rating of their converters, follow how the power
of a doubly-fed generator divides between stator and rotor, and follow the power of the course turbine stage by stage.

Inputs
------
    --wind-speed  m/s  4 ... 12 in steps of 1 (default 8)

The rotor, the turbine and the speed range of the doubly-fed variant are those of plant_design.py; the slip of the
fixed-speed machine is the rated slip of the induction machine of drive_design.py. This lab restates none of
their parameters.

Model
-----
    rotor         the power coefficient of the plant against tip-speed ratio; rated power held above the rated wind
    full converter   the rotor runs at the best tip-speed ratio up to its rated speed (the course plant)
    doubly fed    the rotor follows the best tip-speed ratio between the two ends of the speed range, s either side of
                  synchronous speed, with the top of the range at the rated speed; below the range it turns at the
                  lower end. Slip = 1 - speed / synchronous speed. Without losses the stator carries P / (1 - slip)
                  and the rotor circuit -slip times that: out of the rotor above synchronous speed, into it below.
    fixed speed   the rotor turns at its rated speed at every wind; the speed moves only by the slip of the machine
    stages        shaft -> generator and active rectifier -> DC bus -> inverter -> AC side, with the efficiencies of the plant

Assumptions
-----------
All parameters are representative and assumed. Losses are left out of the power division of the doubly-fed
generator, and the reactive power of the three concepts is not compared. The gearbox that the first two concepts
need is not modelled.

Outputs
-------
JSON: the three concepts by speed range and converter rating; the doubly-fed generator at the wind asked for and at
every step (speed, slip, stator and rotor power); the wind at which the rotor power changes sign; the power of the
course turbine through its stages; the energy of a year that each concept takes from the wind of the site, against
the full converter.

Validation
----------
Stator and rotor power add up to the power of the turbine; the rotor power is zero at synchronous speed and equals
the design's figure at the top of the range; the full converter takes at least as much energy as the other two.

    python labs/renewable-energy/re_wind_generators.py
    python labs/renewable-energy/re_wind_generators.py --wind-speed 6

Standard library only. A calculation on an assumed turbine, not a measurement.
"""
from __future__ import annotations

import argparse
import functools
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "machines-and-drives"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import drive_design as drive  # noqa: E402
import inverter_core as core  # noqa: E402
import re_wind_turbine as turbine  # noqa: E402

q, finite = core.q, core.finite
MODEL = "aipe-academy-wind-generators-1"
SPEEDS = tuple(float(v) for v in range(4, 13))             # m/s: the steps of the interactive figure
RANGE = plant.DFIG_SPEED_RANGE
TOP = turbine.RATED_OMEGA                                  # rad/s of the rotor at the top of the range
SYNCHRONOUS = TOP / (1.0 + RANGE)                          # rad/s of the rotor at which the machine turns at synchronous speed
BOTTOM = SYNCHRONOUS * (1.0 - RANGE)
RPM = 30.0 / math.pi


def best_omega(speed: float) -> float:
    return plant.TIP_SPEED_RATIO * speed / turbine.RADIUS


def power_at(speed: float, omega: float) -> float:
    """Electrical power in W of the rotor of the plant at a wind speed and a rotor speed, held at the rating."""
    if speed < plant.CUT_IN or speed > plant.CUT_OUT:
        return 0.0
    coefficient = plant.power_coefficient(omega * turbine.RADIUS / speed)
    return min(plant.WIND_RATED_POWER, plant.WIND_EFFICIENCY * coefficient * turbine.wind_power_through_the_rotor(speed))


def doubly_fed(speed: float) -> dict:
    omega = min(max(best_omega(speed), BOTTOM), TOP)
    power = power_at(speed, omega)
    slip = 1.0 - omega / SYNCHRONOUS
    stator = power / (1.0 - slip)
    rotor = -slip * stator                                   # positive: out of the rotor circuit, through the converter, to the network
    return {"wind_speed": q(speed, "m/s"), "rotor_speed": q(omega * RPM, "rpm"), "slip": q(slip, "1"), "power": q(power, "W"),
            "stator_power": q(stator, "W"), "rotor_power": q(rotor, "W"),
            "rotor_circuit": "delivers" if rotor > 1e-9 else "takes" if rotor < -1e-9 else "carries nothing",
            "at_the_best_tip_speed_ratio": BOTTOM <= best_omega(speed) <= TOP}


def omega_of(concept: str, speed: float) -> float:
    if concept == "fixed speed":
        return TOP
    if concept == "doubly fed":
        return min(max(best_omega(speed), BOTTOM), TOP)
    return min(best_omega(speed), TOP)


@functools.lru_cache(maxsize=None)
def year(concept: str) -> float:
    """Mean power in W over the wind of the site."""
    step = turbine.TOP / turbine.STEPS
    return sum(power_at((k + 0.5) * step, omega_of(concept, (k + 0.5) * step)) * turbine.density((k + 0.5) * step) for k in range(turbine.STEPS)) * step


def stages(speed: float) -> dict:
    electrical = power_at(speed, min(best_omega(speed), TOP))
    shaft = electrical / plant.WIND_EFFICIENCY
    return {"wind_speed": q(speed, "m/s"), "shaft": q(shaft, "W"), "dc_bus": q(electrical, "W"), "ac_side": q(electrical * plant.INVERTER_EFFICIENCY, "W"),
            "lost_in_generator_and_rectifier": q(shaft - electrical, "W"), "lost_in_the_inverter": q(electrical * (1.0 - plant.INVERTER_EFFICIENCY), "W"),
            "rotor_speed_is_set_by": "the active rectifier, through the torque of the generator",
            "dc_bus_is_held_by": "the inverter, which passes on what arrives"}


def analyse(wind_speed: float = 8.0) -> dict:
    finite("wind_speed", wind_speed)
    if wind_speed not in SPEEDS:
        raise ValueError(f"wind speed must be one of {SPEEDS[0]:g} ... {SPEEDS[-1]:g} m/s in steps of 1 m/s, got {wind_speed!r}")
    rated_slip = drive.im_rated()["slip"]
    top = doubly_fed(turbine.RATED_SPEED)
    if abs(top["rotor_power"]["value"] - plant.dfig_converter_power()) > 1e-6 * plant.WIND_RATED_POWER:
        raise ValueError("internal check failed: the rotor power at the top of the range is not the design's")
    full = year("full converter")
    concepts = [
        {"concept": "fixed speed", "machine": "induction generator on the network", "speed_range": q(rated_slip, "1"),
         "converter_rating": q(0.0, "W"), "converter_share": q(0.0, "1"), "energy_against_the_full_converter": q(year("fixed speed") / full, "1")},
        {"concept": "doubly fed", "machine": "wound-rotor induction generator, converter in the rotor circuit", "speed_range": q(RANGE, "1"),
         "converter_rating": q(plant.dfig_converter_power(), "W"), "converter_share": q(plant.dfig_converter_power() / plant.WIND_RATED_POWER, "1"),
         "energy_against_the_full_converter": q(year("doubly fed") / full, "1")},
        {"concept": "full converter", "machine": "permanent-magnet generator behind an active rectifier (the course plant)", "speed_range": q(1.0, "1"),
         "converter_rating": q(plant.WIND_RATED_POWER, "W"), "converter_share": q(1.0, "1"), "energy_against_the_full_converter": q(1.0, "1")},
    ]
    return {
        "model": MODEL,
        "validation_status": "analytical-calculation",
        "inputs": {"wind_speed": q(wind_speed, "m/s"), "note": "The turbine of plant_design.py and the induction machine of drive_design.py; every parameter is assumed."},
        "turbine": {"rated_power": q(plant.WIND_RATED_POWER, "W"), "rated_wind_speed": q(turbine.RATED_SPEED, "m/s"), "rated_rotor_speed": q(TOP * RPM, "rpm"),
                    "dc_bus": q(plant.DC_BUS, "V")},
        "concepts": concepts,
        "doubly_fed": {"speed_range": q(RANGE, "1"), "synchronous_rotor_speed": q(SYNCHRONOUS * RPM, "rpm"), "lowest_rotor_speed": q(BOTTOM * RPM, "rpm"),
                       "highest_rotor_speed": q(TOP * RPM, "rpm"), "wind_at_synchronous_speed": q(SYNCHRONOUS * turbine.RADIUS / plant.TIP_SPEED_RATIO, "m/s"),
                       "wind_at_the_lowest_speed": q(BOTTOM * turbine.RADIUS / plant.TIP_SPEED_RATIO, "m/s"),
                       "at_the_top": {"stator_power": top["stator_power"], "rotor_power": top["rotor_power"],
                                      "share_of_the_rating": q(top["rotor_power"]["value"] / plant.WIND_RATED_POWER, "1")},
                       "at_the_wind_speed": doubly_fed(wind_speed), "against_wind_speed": [doubly_fed(v) for v in SPEEDS]},
        "course_turbine": {"at_the_wind_speed": stages(wind_speed), "at_rated_wind": stages(turbine.RATED_SPEED)},
        "assumptions": ["Every parameter is representative and assumed.",
                        "No losses in the power division of the doubly-fed generator; reactive power is not compared.",
                        "The fixed-speed rotor turns at the rated speed of the plant's rotor; its speed moves only by the slip of the machine."],
        "limitations": ["A calculation on an assumed turbine, not a measurement.",
                        "Gearbox, grid-code behaviour in a fault and the cost of the converters are not modelled."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--wind-speed", type=float, default=8.0, help="wind speed in m/s (default: %(default)s)")
    return analyse(parser.parse_args().wind_speed)


if __name__ == "__main__":
    core.run_cli(main)
