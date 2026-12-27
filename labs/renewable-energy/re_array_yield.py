#!/usr/bin/env python3
"""The yield of the array of the course plant over its synthetic day: irradiance, cell temperature, performance ratio.

Purpose
-------
Estimate the energy an array delivers in a day from the irradiance in its plane and its rating: the peak-sun hours,
what the temperature of the cells and the converter take away, and the performance ratio that sums it up. A cloud
of adjustable depth shows how the energy of the day follows the irradiance.

Inputs
------
    --cloud-share  share of the clear-day irradiance that the cloud of the synthetic day lets through, 0.05 ... 1
                   (default 1: the clear day; the design's own cloud leaves 0.35)

The array, the converter, the law of the cell temperature and the day are those of plant_design.py; the module is
that of pv_model.py. This lab restates none of their parameters.

Model
-----
    H        = sum of G over the samples of the day, times 15 minutes        irradiation of the day, Wh/m2
    hours    = H / (1000 W/m2)                                               peak-sun hours
    E_ref    = P_rated * hours                                               what the rating would give
    T_cell   = T_ambient + c * G                                             the law of the design
    E_array  = sum of the maximum power of the array at G and T_cell         at the array terminals
    E_bus    = eta_converter * E_array                                       at the DC bus
    PR       = E_bus / E_ref                                                 performance ratio
    cos(theta)                                                               share of a direct beam that a plane
                                                                             receives at the angle of incidence theta

Assumptions
-----------
All parameters are representative and assumed, and the day is synthetic: its irradiance is a formula of the hour in
the plane of the array, with no site, no date, no tilt and no measured series behind it. The array is held at its
maximum power point; the converter efficiency is a constant.

Outputs
-------
JSON: the day's irradiation and peak-sun hours, the energies from the rating down to the network with what each
step takes, the performance ratio, the warmest cell, the power temperature coefficient of the model, the cosine of
the angle of incidence, the series of the day, and the energy for every step of the cloud's depth.

Validation
----------
With no cloud the energy at the DC bus is that of plant_design.day(); with the design's own share it is that of
plant_design.day(cloud=True); a cell held at 25 degC would lose almost nothing against the rating.

    python labs/renewable-energy/re_array_yield.py
    python labs/renewable-energy/re_array_yield.py --cloud-share 0.35
    python labs/renewable-energy/re_array_yield.py --cloud-share 0.1

Standard library only. A calculation on an assumed array and a synthetic day, not a measurement and not a yield forecast.
"""
from __future__ import annotations

import argparse
import functools
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import pv_model  # noqa: E402
import inverter_core as core  # noqa: E402

q, positive = core.q, core.positive
MODEL = "aipe-academy-array-yield-1"
SHARES = tuple(round(0.1 * k, 1) for k in range(1, 11))        # 0.1 ... 1.0: the steps of the interactive figure
ANGLES = (0.0, 15.0, 30.0, 45.0, 60.0, 75.0, 90.0)             # degrees, angle of incidence
STC_G, STC_T = pv_model.IRRADIANCE_STC, pv_model.TEMPERATURE_STC_C
STEP = plant.DAY_STEP


def irradiance(hour: float, share: float) -> float:
    """W/m2 in the plane of the array when the cloud of the design lets `share` of the clear-day irradiance through.

    Built from the two days of the design: the clear one and the one with its own cloud, whose depth is scaled."""
    clear, cloudy = plant.irradiance(hour), plant.irradiance(hour, cloud=True)
    return clear - (clear - cloudy) * (1.0 - share) / (1.0 - plant.CLOUD[2])


def at(hour: float, share: float = 1.0) -> tuple[float, float, float, float]:
    """Irradiance (W/m2), ambient and cell temperature (degC) and power at the array terminals (W) at an hour."""
    sun, air = irradiance(hour, share), plant.ambient(hour)
    cell = plant.cell_temperature(sun, air)
    return sun, air, cell, (plant.array_point(sun, cell)["p_mp"] if sun > 0.0 else 0.0)


@functools.lru_cache(maxsize=None)
def day(share: float = 1.0) -> dict:
    """The day sample by sample: irradiance, ambient and cell temperature, power at the array terminals and at the DC bus."""
    rows = {"hour": plant.hours(), "irradiance": [], "ambient": [], "cell_temperature": [], "array_power": [], "bus_power": [], "at_25_degc": []}
    for hour in rows["hour"]:
        sun, air, cell, power = at(hour, share)
        rows["irradiance"].append(sun)
        rows["ambient"].append(air)
        rows["cell_temperature"].append(cell)
        rows["array_power"].append(power)
        rows["bus_power"].append(power * plant.PV_CONVERTER_EFFICIENCY)
        rows["at_25_degc"].append(plant.array_point(sun, STC_T)["p_mp"] if sun > 0.0 else 0.0)
    return rows


def energies(share: float = 1.0) -> dict:
    rows = day(share)
    rated = plant.array_point()["p_mp"]
    irradiation = sum(rows["irradiance"]) * STEP
    reference = rated * irradiation / STC_G
    cool, array, bus = (sum(rows[name]) * STEP for name in ("at_25_degc", "array_power", "bus_power"))
    return {"cloud_share": q(share, "1"), "irradiation": q(irradiation, "Wh/m2"), "peak_sun_hours": q(irradiation / STC_G, "h"),
            "at_the_rating": q(reference, "Wh"), "with_cells_at_25_degc": q(cool, "Wh"), "at_the_array_terminals": q(array, "Wh"),
            "at_the_dc_bus": q(bus, "Wh"), "at_the_network": q(bus * plant.INVERTER_EFFICIENCY, "Wh"),
            "taken_by_low_irradiance": q(reference - cool, "Wh"), "taken_by_cell_temperature": q(cool - array, "Wh"),
            "taken_by_the_converter": q(array - bus, "Wh"),
            "performance_ratio": q(bus / reference, "1"), "performance_ratio_to_the_network": q(bus * plant.INVERTER_EFFICIENCY / reference, "1"),
            "peak_power_at_the_dc_bus": q(max(rows["bus_power"]), "W")}


def analyse(cloud_share: float = 1.0) -> dict:
    positive("cloud-share", cloud_share)
    if not 0.05 <= cloud_share <= 1.0:
        raise ValueError(f"cloud-share must lie between 0.05 and 1, got {cloud_share!r}")
    rows = day(cloud_share)
    clear = energies(1.0)
    design = plant.day()
    if abs(clear["at_the_dc_bus"]["value"] - design["energy"]["pv_power"]) > 1e-6:
        raise ValueError("internal check failed: the clear day is not the day of the design")
    k = max(range(len(rows["hour"])), key=rows["cell_temperature"].__getitem__)
    rated = plant.array_point()
    warm = plant.array_point(cell_temperature=STC_T + 10.0)
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"cloud_share": q(cloud_share, "1"), "cloud_from": q(plant.CLOUD[0], "h"), "cloud_to": q(plant.CLOUD[1], "h"),
                   "share_of_the_design": q(plant.CLOUD[2], "1"),
                   "note": "The array and the synthetic day of plant_design.py; every parameter is assumed."},
        "array": {"rated_power": q(rated["p_mp"], "W"), "converter_efficiency": q(plant.PV_CONVERTER_EFFICIENCY, "1"),
                  "cell_rise": q(plant.PV_CELL_RISE * STC_G, "K"),
                  "power_change_per_kelvin": q((warm["p_mp"] / rated["p_mp"] - 1.0) / 10.0, "1/K")},
        "yield": energies(cloud_share),
        "clear_day": clear,
        "with_the_cloud_of_the_design": energies(plant.CLOUD[2]),
        "warmest_cell": {"hour": q(rows["hour"][k], "h"), "irradiance": q(rows["irradiance"][k], "W/m2"), "ambient": q(rows["ambient"][k], "degC"),
                         "cell_temperature": q(rows["cell_temperature"][k], "degC"), "bus_power": q(rows["bus_power"][k], "W"),
                         "share_of_the_rating": q(rows["array_power"][k] / rated["p_mp"], "1")},
        "angle_of_incidence": [{"angle": q(angle, "deg"), "share_of_the_beam": q(max(math.cos(math.radians(angle)), 0.0), "1")} for angle in ANGLES],
        "series": {name: [q(x, unit) for x in rows[name]] for name, unit in (("hour", "h"), ("irradiance", "W/m2"), ("ambient", "degC"),
                                                                             ("cell_temperature", "degC"), ("bus_power", "W"))},
        "against_cloud_share": [energies(share) for share in SHARES],
        "assumptions": ["Every parameter is representative and assumed; none describes a product or a site.",
                        "The day is synthetic: the irradiance is a formula of the hour in the plane of the array, not a measured series.",
                        "The array works at its maximum power point; converter and inverter efficiencies are constants."],
        "limitations": ["A calculation on an assumed array and a synthetic day, not a measurement and not a yield forecast.",
                        "No spectrum, no reflection at flat angles, no soiling, no shade, no wiring loss, no ageing; one day, not a year."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cloud-share", type=float, default=1.0, help="share of the irradiance the cloud lets through (default: %(default)s)")
    return analyse(parser.parse_args().cloud_share)


if __name__ == "__main__":
    core.run_cli(main)
