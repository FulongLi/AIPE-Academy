#!/usr/bin/env python3
"""Energy, power and efficiency of the course plant on its synthetic day.

Purpose
-------
Count what the sources of the course plant deliver: the energy of a day as the area under a power curve, full-load
hours and capacity factor, the power that sunlight and wind offer per square metre, and the efficiency of a chain of
conversions as the product of its links.

Inputs
------
    --hour        h    the hour of the day up to which the energy is counted, 0 < hour <= 24 (default 24)
    --wind-speed  m/s  the wind speed at which the power of the wind is evaluated (default 8)

Every parameter of the plant and every series of the day is imported from plant_design.py; this lab restates none.

Model
-----
    E      = sum of P over the samples of the day, times the 15 minutes between two samples
    hours  = E / P_rated                       full-load hours
    CF     = E / (P_rated * 24 h)              capacity factor of that day
    p_wind = 1/2 rho v^3                       power of the wind per square metre it blows through
    eta    = eta_1 * eta_2 * ...               efficiency of a chain of conversions

Assumptions
-----------
All parameters are representative and assumed. The day is synthetic: irradiance, wind speed and load are formulas of
the hour in plant_design.py, and no measured series stands behind them. Converter efficiencies are constants.

Outputs
-------
JSON: the ratings, the energies of the day with full-load hours and capacity factor, the power and the energy
gathered so far at every second hour, the resource per square metre, and the two conversion chains.

Validation
----------
The energies are those of plant_design.day(); the energy gathered by midnight is the energy of the day; a chain is
never better than its weakest link. A capacity factor of one synthetic day is not that of a year.

    python labs/renewable-energy/re_energy_and_efficiency.py
    python labs/renewable-energy/re_energy_and_efficiency.py --hour 12
    python labs/renewable-energy/re_energy_and_efficiency.py --wind-speed 6

Standard library only. A calculation on an assumed plant and a synthetic day, not a measurement.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402  (also puts the labs of the other courses on the path)
import inverter_core as core  # noqa: E402

q, positive = core.q, core.positive
MODEL = "aipe-academy-energy-and-efficiency-1"
HOURS = tuple(float(h) for h in range(2, 25, 2))          # the steps of the interactive figure
WIND_SPEEDS = (3.0, 6.0, 8.0, 10.0, 12.0)                 # m/s, for the table of the power of the wind
DAY = 24.0                                                # h


def wind_power_density(speed: float) -> float:
    """Power of the wind in W per square metre of the area it blows through."""
    return 0.5 * plant.AIR_DENSITY * speed ** 3


def gathered(series: list[float], hour: float) -> float:
    """Energy in Wh of the samples before `hour`, counted as plant_design.day() counts the day."""
    return sum(value for t, value in zip(plant.hours(), series) if t < hour - 1e-9) * plant.DAY_STEP


def chain(links: list[tuple[str, float]]) -> dict:
    total = 1.0
    rows = []
    for name, efficiency in links:
        total *= efficiency
        rows.append({"link": name, "efficiency": q(efficiency, "1"), "after_this_link": q(total, "1")})
    weakest = min(links, key=lambda link: link[1])
    return {"links": rows, "efficiency": q(total, "1"), "weakest_link": weakest[0], "weakest_efficiency": q(weakest[1], "1")}


def analyse(hour: float = DAY, wind_speed: float = 8.0) -> dict:
    positive("hour", hour)
    positive("wind-speed", wind_speed)
    if hour > DAY:
        raise ValueError(f"hour must not exceed 24, got {hour!r}")
    if wind_speed > 60.0:
        raise ValueError(f"wind-speed must not exceed 60 m/s, got {wind_speed!r}")
    day = plant.day()
    ratings = {"pv_power": plant.array_point()["p_mp"], "wind_power": plant.WIND_RATED_POWER}
    sources = {}
    for name, rated in ratings.items():
        energy = day["energy"][name]
        sources[name] = {"rated_power": q(rated, "W"), "energy": q(energy, "Wh"), "full_load_hours": q(energy / rated, "h"),
                         "capacity_factor": q(energy / (rated * DAY), "1"), "mean_power": q(energy / DAY, "W"),
                         "peak_power": q(max(day[name]), "W")}
    load_energy = day["energy"]["load"]
    load = {"energy": q(load_energy, "Wh"), "mean_power": q(load_energy / DAY, "W"), "peak_power": q(max(day["load"]), "W"),
            "mean_over_peak": q(load_energy / DAY / max(day["load"]), "1")}
    together = day["energy"]["pv_power"] + day["energy"]["wind_power"]

    def at(t: float) -> dict:
        return {"hour": q(t, "h"),
                "pv_power": q(plant.pv_power(t), "W"), "wind_power": q(plant.wind_power(plant.wind_speed(t)), "W"), "load": q(plant.site_load(t), "W"),
                "pv_energy": q(gathered(day["pv_power"], t), "Wh"), "wind_energy": q(gathered(day["wind_power"], t), "Wh"),
                "load_energy": q(gathered(day["load"], t), "Wh")}

    rows = [at(t) for t in HOURS]
    if abs(rows[-1]["pv_energy"]["value"] - day["energy"]["pv_power"]) > 1e-6:
        raise ValueError("internal check failed: the energy gathered by midnight is not the energy of the day")
    area = plant.swept_area()
    wind = {"speed": q(wind_speed, "m/s"), "power_per_area": q(wind_power_density(wind_speed), "W/m2"),
            "power_through_the_rotor": q(wind_power_density(wind_speed) * area, "W"),
            "power_at_the_dc_bus": q(plant.wind_power(wind_speed), "W"),
            "table": [{"speed": q(s, "m/s"), "power_per_area": q(wind_power_density(s), "W/m2")} for s in WIND_SPEEDS]}
    # The wind speed at which a square metre of wind carries what a square metre of full sunlight carries.
    equal = (2.0 * plant.IRRADIANCE_PEAK / plant.AIR_DENSITY) ** (1.0 / 3.0)
    wind_chain = chain([("rotor", plant.CP_MAX), ("generator and active rectifier", plant.WIND_EFFICIENCY), ("inverter", plant.INVERTER_EFFICIENCY)])
    pv_chain = chain([("boost converter", plant.PV_CONVERTER_EFFICIENCY), ("inverter", plant.INVERTER_EFFICIENCY)])
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"hour": q(hour, "h"), "wind_speed": q(wind_speed, "m/s"),
                   "note": "The course plant and its synthetic day (plant_design.py); every parameter is assumed."},
        "day": {"length": q(DAY, "h"), "step": q(plant.DAY_STEP, "h"), "pv": sources["pv_power"], "wind": sources["wind_power"], "load": load,
                "sources_together": {"energy": q(together, "Wh"), "share_of_the_load_energy": q(together / load_energy, "1"),
                                     "missing": q(load_energy - together, "Wh")}},
        "so_far": at(hour),
        "every_second_hour": rows,
        "resource": {"sunlight_at_noon": q(plant.IRRADIANCE_PEAK, "W/m2"), "sunlight_of_the_day": q(day["energy"]["irradiance"], "Wh/m2"),
                     "rotor_area": q(area, "m2"), "wind": wind, "wind_speed_that_equals_full_sunlight": q(equal, "m/s")},
        "chains": {"wind_to_network": wind_chain, "array_terminals_to_network": pv_chain},
        "assumptions": ["Every parameter of the plant is representative and assumed; none describes a product or a site.",
                        "The day is synthetic: irradiance, wind speed and load are formulas of the hour, not measured series.",
                        "Converter efficiencies are constants; the turbine works at its best tip-speed ratio below rated power."],
        "limitations": ["A calculation on an assumed plant and a synthetic day, not a measurement.",
                        "The capacity factor of one day is not that of a year, which needs the distribution of wind and sun over the year."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--hour", type=float, default=DAY, help="hour up to which the energy is counted (default: %(default)s)")
    parser.add_argument("--wind-speed", type=float, default=8.0, help="wind speed in m/s for the power of the wind (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.hour, args.wind_speed)


if __name__ == "__main__":
    core.run_cli(main)
