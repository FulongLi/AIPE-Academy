#!/usr/bin/env python3
"""From array to grid: what each architecture tracks, how an array is sized against its inverter, and the DC link.

Purpose
-------
Compare conversion at the level of the array, of the string and of the module by what one shaded module costs in
each; size the array of the course plant against its 10 kW inverter for one to four strings and find what the
inverter clips on the synthetic day; and state the power balance of the DC-link capacitor, which the voltage loop
of the inverter closes.

Inputs
------
    --strings  number of strings of 18 modules in parallel, 1 ... 4 (default: the 2 of the design)

The array, the inverter, the DC link and the day are those of plant_design.py; the shaded string is that of
re_pv_string_shading.py. This lab restates none of their parameters.

Model
-----
    shade       one module of one string at 500 W/m2, ideal bypass diodes, all cells at 25 degC
    central     one tracker for the array: the strings share one voltage, and the best such voltage is taken
    string      one tracker for each string: each string works at its own largest maximum
    module      one tracker for each module: each module works at its own maximum
    ratio       rated power of the array over rated power of the inverter
    clipping    the inverter passes no more than its rating to the network; above that the tracker leaves the
                maximum power point and the surplus of the array is not harvested
    DC link     C v dv/dt = p_in - p_out; the voltage loop sets the active current of the inverter so that
                p_out follows p_in

Assumptions
-----------
All parameters are representative and assumed, and the day is synthetic. Every architecture is counted with the
same lossless trackers, so the comparison shows the mismatch alone; the efficiencies of the plant enter the day
only. The inverter efficiency is a constant, taken at rated power.

Outputs
-------
JSON: the three architectures under shade; for the number of strings asked for, and for one to four, the rating,
the ratio, the currents and the day with what is clipped; the DC link and the currents of the inverter.

Validation
----------
Without shade the three architectures deliver the same; under shade module level is at least string level, which
is at least central; with the strings of the design nothing is clipped and the day is that of plant_design.day().

    python labs/renewable-energy/re_pv_inverter_sizing.py
    python labs/renewable-energy/re_pv_inverter_sizing.py --strings 3
    python labs/renewable-energy/re_pv_inverter_sizing.py --strings 4

Standard library only. A calculation on an assumed plant and a synthetic day, not a measurement.
"""
from __future__ import annotations

import argparse
import bisect
import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import re_pv_string_shading as strings  # noqa: E402
import inverter_core as core  # noqa: E402

q = core.q
MODEL = "aipe-academy-pv-inverter-sizing-1"
STRING_COUNTS = (1, 2, 3, 4)                       # the steps of the interactive figure
SHADE = strings.analyse()["inputs"]["shade"]["value"]   # W/m2 on the one shaded module: the case of the shading lesson
N = plant.PV_MODULES_PER_STRING
STEP = plant.DAY_STEP
DAY = 24.0


@functools.lru_cache(maxsize=None)
def table(shade: float) -> tuple[tuple[float, ...], tuple[float, ...]]:
    rows = sorted((voltage, current) for voltage, current, _ in strings.string_curve(shade, True))
    return tuple(row[0] for row in rows), tuple(row[1] for row in rows)


def string_current(voltage: float, shade: float) -> float:
    """Current in A of a string with bypass diodes, one module at the irradiance `shade`, read from the curve of the shading lab."""
    volts, amps = table(shade)
    if voltage >= volts[-1]:
        return 0.0
    k = max(bisect.bisect_right(volts, voltage), 1)
    share = (voltage - volts[k - 1]) / (volts[k] - volts[k - 1])
    return amps[k - 1] + share * (amps[k] - amps[k - 1])


def architectures() -> dict:
    """Power of the array of the design with one module of one string in shade, for three places of the tracker."""
    module = plant.module_point()["p_mp"]
    dim = plant.module_point(SHADE)["p_mp"]
    lit_strings = plant.PV_STRINGS - 1
    shaded = strings.shaded_string(SHADE)["with_bypass_diodes"]["largest"]
    # Central: the strings share one voltage. Search the whole range, then refine round the best sample.
    def power(voltage: float) -> float:
        return voltage * (lit_strings * string_current(voltage, strings.STC_G) + string_current(voltage, SHADE))
    top = N * plant.PV_MODULE["v_oc_stc"]
    best = max((top * k / 2000.0 for k in range(1, 2000)), key=power)
    voltage = strings.golden(power, best - top / 2000.0, best + top / 2000.0)
    unshaded = plant.array_point()["p_mp"]
    available = (plant.PV_STRINGS * N - 1) * module + dim
    rows = {"central": power(voltage), "string": lit_strings * N * module + shaded["power"]["value"], "module": available}
    return {"shade": q(SHADE, "W/m2"), "without_shade": q(unshaded, "W"), "sum_of_the_module_maxima": q(available, "W"),
            "central_voltage": q(voltage, "V"),
            **{name: {"trackers": count, "power": q(value, "W"), "lost_to_mismatch": q(available - value, "W"),
                      "share_of_the_unshaded_array": q(value / unshaded, "1")}
               for (name, value), count in zip(rows.items(), (1, plant.PV_STRINGS, plant.PV_STRINGS * N))}}


def sizing(count: int) -> dict:
    """The array with `count` strings on the inverter of the plant, and the synthetic day."""
    one = plant.array_point()
    scale = count / plant.PV_STRINGS
    rated = one["p_mp"] * scale
    limit = plant.INVERTER.power / plant.INVERTER_EFFICIENCY          # power at the DC bus at which the inverter delivers its rating
    day = plant.day()
    bus = [power * scale for power in day["pv_power"]]
    passed = [min(power, limit) for power in bus]
    clipped = sum(a - b for a, b in zip(bus, passed)) * STEP
    harvest = sum(bus) * STEP
    delivered = sum(passed) * STEP * plant.INVERTER_EFFICIENCY
    return {"strings": count, "rated_power": q(rated, "W"), "ratio_to_the_inverter": q(rated / plant.INVERTER.power, "1"),
            "open_circuit_voltage_cold": q(plant.array_point(cell_temperature=plant.PV_COLD_CELL)["v_oc"], "V"),
            "current_at_the_maximum": q(one["i_mp"] * scale, "A"), "short_circuit_current": q(one["i_sc"] * scale, "A"),
            "limit_at_the_dc_bus": q(limit, "W"), "peak_at_the_dc_bus": q(max(bus), "W"),
            "energy_at_the_dc_bus": q(harvest, "Wh"), "energy_clipped": q(clipped, "Wh"), "share_clipped": q(clipped / harvest, "1"),
            "hours_of_clipping": q(sum(STEP for power in bus if power > limit), "h"),
            "energy_to_the_network": q(delivered, "Wh"), "energy_to_the_network_per_string": q(delivered / count, "Wh"),
            "use_of_the_inverter": q(delivered / (plant.INVERTER.power * DAY), "1"),
            "series": {"hour": day["hour"], "bus_power": bus}}


def dc_link() -> dict:
    c, bus, power = plant.DC_LINK_CAPACITANCE, plant.DC_BUS, plant.INVERTER.power
    energy = 0.5 * c * bus ** 2
    active = power / (1.5 * plant.INVERTER.source_peak)      # amplitude of the current in phase with the voltage at rated power
    return {"capacitance": q(c, "F"), "voltage": q(bus, "V"), "energy": q(energy, "J"),
            "time_the_energy_lasts_at_rated_power": q(energy / power, "s"),
            "voltage_slope_for_one_kilowatt": q(1e3 / (c * bus), "V/s"), "voltage_slope_for_rated_power": q(power / (c * bus), "V/s"),
            "phase_voltage_peak": q(plant.INVERTER.source_peak, "V"), "active_current_peak_at_rated_power": q(active, "A"),
            "active_current_per_kilowatt": q(active / (power / 1e3), "A/kW"), "current_peak_of_the_design": q(plant.INVERTER.current_peak, "A"),
            "power_factor_of_the_design": q(plant.INVERTER.power_factor, "1"),
            "voltage_loop_crossover": q(plant.DC_LINK_LOOP_CROSSOVER, "Hz"), "switching_frequency": q(plant.INVERTER.f_sw, "Hz")}


def analyse(count: int = plant.PV_STRINGS) -> dict:
    if isinstance(count, bool) or not isinstance(count, int) or count not in STRING_COUNTS:
        raise ValueError(f"strings must be a whole number from {STRING_COUNTS[0]} to {STRING_COUNTS[-1]}, got {count!r}")
    rows = [sizing(k) for k in STRING_COUNTS]
    design = next(row for row in rows if row["strings"] == plant.PV_STRINGS)
    if design["energy_clipped"]["value"] != 0.0 or abs(design["energy_at_the_dc_bus"]["value"] - plant.day()["energy"]["pv_power"]) > 1e-6:
        raise ValueError("internal check failed: with the strings of the design the day is not the day of the design")
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"strings": count, "note": "The array, the inverter and the synthetic day of plant_design.py; every parameter is assumed."},
        "inverter": {"rated_power": q(plant.INVERTER.power, "W"), "efficiency": q(plant.INVERTER_EFFICIENCY, "1"), "dc_bus": q(plant.DC_BUS, "V")},
        "architectures_under_shade": architectures(),
        "sizing": {name: value for name, value in sizing(count).items() if name != "series"},
        "against_strings": [{name: value for name, value in row.items() if name != "series"} for row in rows],
        "dc_link": dc_link(),
        "assumptions": ["Every parameter is representative and assumed; the day is synthetic.",
                        "The architectures are compared with lossless trackers: the difference is the mismatch alone.",
                        "The inverter passes at most its rated power to the network, at a constant efficiency."],
        "limitations": ["A calculation on an assumed plant and a synthetic day, not a measurement.",
                        "The DC link is a power balance here; the dynamics of its voltage loop are not simulated.",
                        "A real choice between architectures also weighs cost, the efficiency of many small converters and maintenance."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--strings", type=int, default=plant.PV_STRINGS, help="strings in parallel, 1 to 4 (default: %(default)s)")
    return analyse(parser.parse_args().strings)


if __name__ == "__main__":
    core.run_cli(main)
