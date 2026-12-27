#!/usr/bin/env python3
"""Modules in series and in parallel, the voltage window of the string, and one module in shade.

Purpose
-------
Build the curve of the string and of the array of the course plant from the curve of its module, check the string
against the DC bus of its boost converter when the cells are cold and when they are hot, and find what one shaded
module does to the string with and without bypass diodes.

Inputs
------
    --shade  W/m2  irradiance on the one shaded module of the string, 0 ... 1000 (default 500)

The module is the synthetic 60-cell module of pv_model.py; the string, the array, the bus and the day are those of
plant_design.py. This lab restates none of their parameters.

Model
-----
    module     the single-diode equation of pv_model.py, solved here for the voltage at a given current, so that it
               also holds in reverse: a module forced to carry more than its own photocurrent has a negative voltage
    string     18 modules carry one current; their voltages add
    array      2 strings share one voltage; their currents add
    bypass     one ideal diode across each module: the voltage of a module cannot fall below zero
    shade      17 modules at 1000 W/m2 and one at the irradiance given, all cells at 25 degC

Assumptions
-----------
All parameters are representative and assumed. The bypass diode is ideal (no forward voltage) and there is one per
module; modules in the field have several, each across a group of cells. The single-diode model has no reverse
breakdown, and its reverse branch is its assumed shunt resistance: the reverse voltages and the heat it gives
without a diode are those of the model, not of a real cell.

Outputs
-------
JSON: module, string and array at standard test conditions; the string voltage against cell temperature and the
cold and hot checks; the shaded string with and without bypass diodes, its maxima and what the mismatch costs; what
one shaded cell has to stand; the maxima for every step of the shade.

Validation
----------
The inverse solution returns the current of pv_model.current_at_voltage; with no shade the string is 18 modules and
the array is the array of plant_design.py; with bypass diodes the string never delivers less than 17 modules.

    python labs/renewable-energy/re_pv_string_shading.py
    python labs/renewable-energy/re_pv_string_shading.py --shade 0
    python labs/renewable-energy/re_pv_string_shading.py --shade 900

Standard library only. A calculation on an assumed module, not a measurement.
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

q, finite = core.q, core.finite
MODEL = "aipe-academy-pv-string-shading-1"
SHADES = tuple(100.0 * k for k in range(11))          # W/m2 on the shaded module: the steps of the interactive figure
TEMPERATURES = tuple(-10.0 + 10.0 * k for k in range(9))   # degC, cell temperature
STC_G, STC_T = pv_model.IRRADIANCE_STC, pv_model.TEMPERATURE_STC_C
N = plant.PV_MODULES_PER_STRING
CURRENT_POINTS = 1800                                  # samples of the string current from zero to short circuit


@functools.lru_cache(maxsize=None)
def state(irradiance: float, temperature: float) -> tuple[float, float, float]:
    """Photocurrent (A), saturation current (A) and thermal voltage of the module (V), all from pv_model."""
    module = plant.PV_MODULE
    a = pv_model.thermal_voltage(temperature + pv_model.KELVIN_OFFSET, module["ideality"], module["cells_in_series"])
    return (pv_model.photocurrent(irradiance, temperature, module["i_sc_stc"], module["alpha_isc"]),
            pv_model.saturation_current(module, temperature), a)


def module_voltage(current: float, irradiance: float = STC_G, temperature: float = STC_T, cells: int | None = None) -> float:
    """Terminal voltage in V of the module at a current in A; negative when the module is forced beyond its photocurrent.

    With `cells`, the voltage of that many of its cells in series (all alike): one cell is cells=1."""
    module = plant.PV_MODULE
    photo, saturation, a = state(irradiance, temperature)

    def surplus(junction: float) -> float:   # falls as the junction voltage rises
        return photo - saturation * math.expm1(min(junction / a, 700.0)) - junction / module["r_sh"] - current

    low, high = -module["r_sh"] * (abs(current) + photo + 1.0), 2.0 * module["v_oc_stc"]
    for _ in range(200):
        middle = 0.5 * (low + high)
        if surplus(middle) > 0.0:
            low = middle
        else:
            high = middle
        if high - low < 1e-12:
            break
    voltage = 0.5 * (low + high) - current * module["r_s"]
    return voltage if cells is None else voltage * cells / module["cells_in_series"]


def string_voltage(current: float, shade: float, bypass: bool) -> float:
    """Voltage in V of the string of 18 modules, one of them at the irradiance `shade`, at a string current in A."""
    shaded = module_voltage(current, shade)
    if bypass:
        shaded = max(shaded, 0.0)
    return (N - 1) * module_voltage(current) + shaded


@functools.lru_cache(maxsize=None)
def string_curve(shade: float, bypass: bool) -> tuple[tuple[float, float, float], ...]:
    """(voltage, current, power) of the string from open circuit to short circuit, by rising current."""
    top = state(STC_G, STC_T)[0] * 1.02
    rows = []
    for k in range(CURRENT_POINTS + 1):
        current = top * k / CURRENT_POINTS
        voltage = string_voltage(current, shade, bypass)
        if voltage < 0.0:   # past the short circuit: close the curve on the axis, at the current where the voltage is zero
            low, high = rows[-1][1], current
            for _ in range(60):
                middle = 0.5 * (low + high)
                low, high = (middle, high) if string_voltage(middle, shade, bypass) > 0.0 else (low, middle)
            rows.append((0.0, 0.5 * (low + high), 0.0))
            break
        rows.append((voltage, current, voltage * current))
    return tuple(rows)


def golden(function, low: float, high: float) -> float:
    """The argument between low and high at which a function with one maximum there is largest."""
    ratio = (math.sqrt(5.0) - 1.0) / 2.0
    a, b = high - ratio * (high - low), low + ratio * (high - low)
    fa, fb = function(a), function(b)
    for _ in range(80):
        if fa < fb:
            low, a, fa = a, b, fb
            b = low + ratio * (high - low)
            fb = function(b)
        else:
            high, b, fb = b, a, fa
            a = high - ratio * (high - low)
            fa = function(a)
    return 0.5 * (low + high)


def maxima(shade: float, bypass: bool) -> list[dict]:
    """The maxima of the power curve of the string, from the highest voltage to the lowest."""
    rows = string_curve(shade, bypass)
    found = []
    for k in range(1, len(rows) - 1):
        if rows[k][2] > rows[k - 1][2] and rows[k][2] >= rows[k + 1][2]:
            current = golden(lambda i: i * string_voltage(i, shade, bypass), rows[k - 1][1], rows[k + 1][1])
            voltage = string_voltage(current, shade, bypass)
            found.append({"voltage": q(voltage, "V"), "current": q(current, "A"), "power": q(voltage * current, "W")})
    return found


def shaded_string(shade: float) -> dict:
    module = plant.module_point()
    lit, dim = module["p_mp"], (plant.module_point(shade)["p_mp"] if shade > 0.0 else 0.0)
    with_diodes, without = maxima(shade, True), maxima(shade, False)
    best = max(with_diodes, key=lambda row: row["power"]["value"])
    best_without = max(without, key=lambda row: row["power"]["value"])
    available = (N - 1) * lit + dim
    lesser = [row for row in with_diodes if row is not best]
    # Without diodes, at the short circuit of the string, the shaded module stands the voltage of all the others.
    short = string_curve(shade, False)[-1][1]
    reverse = module_voltage(short, shade)
    return {"shade": q(shade, "W/m2"), "sum_of_the_module_maxima": q(available, "W"),
            "with_bypass_diodes": {"maxima": with_diodes, "largest": best, "second": lesser[0] if lesser else None,
                                   "lost_to_mismatch": q(available - best["power"]["value"], "W"),
                                   "share_of_the_unshaded_string": q(best["power"]["value"] / (N * lit), "1")},
            "without_bypass_diodes": {"maxima": without, "largest": best_without,
                                      "lost_to_mismatch": q(available - best_without["power"]["value"], "W"),
                                      "share_of_the_unshaded_string": q(best_without["power"]["value"] / (N * lit), "1"),
                                      "at_short_circuit": {"current": q(short, "A"), "voltage_of_the_shaded_module": q(reverse, "V"),
                                                           "heat_in_the_shaded_module": q(-reverse * short, "W")}}}


def shaded_cell(shade: float) -> dict:
    """One cell at the irradiance `shade` in a module whose other cells are fully lit and whose string carries the
    current of the maximum power point: the cell is driven into reverse and heats, until the bypass diode takes over."""
    cells = plant.PV_MODULE["cells_in_series"]
    current = plant.module_point()["i_mp"]

    def module_volts(i: float) -> float:
        return module_voltage(i, cells=cells - 1) + module_voltage(i, shade, cells=1)

    bypassed = module_volts(current) < 0.0
    if bypassed:   # the diode holds the module at zero volts; the cells carry what makes their voltages cancel
        low, high = 0.0, current
        for _ in range(100):
            middle = 0.5 * (low + high)
            low, high = (middle, high) if module_volts(middle) > 0.0 else (low, middle)
        current = 0.5 * (low + high)
    cell = module_voltage(current, shade, cells=1)
    return {"shade": q(shade, "W/m2"), "current_through_the_cells": q(current, "A"), "bypass_diode_conducts": bypassed,
            "voltage_of_the_shaded_cell": q(cell, "V"), "heat_in_the_shaded_cell": q(max(-cell * current, 0.0), "W"),
            "voltage_of_the_module": q(module_volts(current), "V"),
            "power_of_one_cell_in_full_light": q(plant.module_point()["p_mp"] / cells, "W")}


def window() -> dict:
    """The string voltage against cell temperature at 1000 W/m2, and the cold and the hot check against the DC bus."""
    rows = []
    for temperature in TEMPERATURES:
        point = plant.array_point(cell_temperature=temperature)
        rows.append({"cell_temperature": q(temperature, "degC"), "v_oc": q(point["v_oc"], "V"), "v_mp": q(point["v_mp"], "V"),
                     "p_mp": q(point["p_mp"], "W")})
    cold = plant.array_point(cell_temperature=plant.PV_COLD_CELL)
    day = plant.day()
    cells = [plant.cell_temperature(g, t) for g, t in zip(day["irradiance"], day["ambient"])]
    k = max(range(len(cells)), key=cells.__getitem__)
    hot = plant.array_point(day["irradiance"][k], cells[k])
    per_module = cold["v_oc"] / N
    return {"dc_bus": q(plant.DC_BUS, "V"), "against_cell_temperature": rows,
            "cold": {"cell_temperature": q(plant.PV_COLD_CELL, "degC"), "v_oc": q(cold["v_oc"], "V"), "v_oc_of_one_module": q(per_module, "V"),
                     "margin_to_the_bus": q(plant.DC_BUS - cold["v_oc"], "V"), "below_the_bus": cold["v_oc"] < plant.DC_BUS,
                     "most_modules_below_the_bus": int(plant.DC_BUS // per_module)},
            "hot": {"hour": q(day["hour"][k], "h"), "irradiance": q(day["irradiance"][k], "W/m2"), "cell_temperature": q(cells[k], "degC"),
                    "v_mp": q(hot["v_mp"], "V"), "p_mp": q(hot["p_mp"], "W"), "duty_cycle": q(1.0 - hot["v_mp"] / plant.DC_BUS, "1"),
                    "note": "The warmest cell of the synthetic day."},
            "v_oc_change_per_kelvin": q((rows[-1]["v_oc"]["value"] - rows[0]["v_oc"]["value"]) / (TEMPERATURES[-1] - TEMPERATURES[0]), "V/K")}


def analyse(shade: float = 500.0) -> dict:
    finite("shade", shade)
    if not 0.0 <= shade <= STC_G:
        raise ValueError(f"shade must lie between 0 and {STC_G:.0f} W/m2, got {shade!r}")
    module, array = plant.module_point(), plant.array_point()
    short = plant.PV_MODULE["i_sc_stc"]
    unshaded = maxima(STC_G, True)
    if len(unshaded) != 1 or abs(unshaded[0]["power"]["value"] / (N * module["p_mp"]) - 1.0) > 1e-6:
        raise ValueError("internal check failed: the unshaded string is not 18 modules")
    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"shade": q(shade, "W/m2"), "cell_temperature": q(STC_T, "degC"),
                   "note": "The module of pv_model.py in the string and array of plant_design.py; every parameter is assumed."},
        "standard_test_conditions": {
            "module": {"v_oc": q(module["v_oc"], "V"), "i_sc": q(short, "A"), "v_mp": q(module["v_mp"], "V"), "i_mp": q(module["i_mp"], "A"),
                       "p_mp": q(module["p_mp"], "W")},
            "string": {"modules": N, "v_oc": q(N * module["v_oc"], "V"), "i_sc": q(short, "A"), "v_mp": q(N * module["v_mp"], "V"),
                       "i_mp": q(module["i_mp"], "A"), "p_mp": q(N * module["p_mp"], "W")},
            "array": {"strings": plant.PV_STRINGS, "v_oc": q(array["v_oc"], "V"), "i_sc": q(array["i_sc"], "A"), "v_mp": q(array["v_mp"], "V"),
                      "i_mp": q(array["i_mp"], "A"), "p_mp": q(array["p_mp"], "W")}},
        "voltage_window": window(),
        "shaded_string": shaded_string(shade),
        "shaded_cell": shaded_cell(shade),
        "against_shade": [shaded_string(value) for value in SHADES],
        "assumptions": ["Every parameter is representative and assumed; the module is the synthetic module of pv_model.py.",
                        "One ideal bypass diode across each module; all cells at 25 degC; all cells of a module alike.",
                        "17 modules of the string at 1000 W/m2, one at the irradiance given."],
        "limitations": ["A calculation on an assumed module, not a measurement.",
                        "The single-diode model has no reverse breakdown: the reverse voltages without a diode are those of the model, "
                        "and the reverse branch is the assumed shunt resistance: they are not those of a real cell.",
                        "Modules in the field have several bypass diodes, each across a group of cells."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--shade", type=float, default=500.0, help="irradiance on the shaded module in W/m2 (default: %(default)s)")
    return analyse(parser.parse_args().shade)


if __name__ == "__main__":
    core.run_cli(main)
