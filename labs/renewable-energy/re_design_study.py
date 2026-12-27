#!/usr/bin/env python3
"""A design study of the course plant: array, battery and inverter swept on the synthetic day, and the design checked.

Purpose
-------
Turn the load and the resource of the synthetic day into requirements, sweep the capacity of the battery and the
number of strings and read where more adds little, check the design of the course plant against the limits met in
the course, and write it as a table of requirement, value, limit, margin and evidence.

Inputs
------
    --capacity  kWh  nominal capacity of the battery, 0 ... 40 in steps of 4 (default 20)

The plant, the day and the tariff are those of plant_design.py, the network that of network_design.py. This lab
restates none of their parameters. It varies two of them to see what they do: the ampere-hours of the cells (the
same 128 cells in series, with their current limit and their resistance scaled) and the number of strings.

Model
-----
    day        the day of re_hybrid_plant.py with its rule; so that every design is judged on a day that can repeat,
               the day is run again from where it ended until it ends where it began
    cost       the bill of that day under the tariff of the design, as in re_dispatch.py
    knee       the capacity from which one more kilowatt-hour gains less than half of what the first one gained
    checks     cold open-circuit voltage of the string against the DC bus; largest power of the inverter against its
               rating; largest battery current against its limit; state of charge against its window; voltage rise
               at bus 4 against the band of the network (re_hosting_capacity.py)

Assumptions
-----------
All parameters are representative and assumed, the day is synthetic and the tariff is made up. One day stands for
the year here, which no real study would accept. Cost of equipment is not part of the study: no price of a
module, a cell or an inverter is assumed.

Outputs
-------
JSON: the requirements; the sweep (self-sufficiency, cost of the day, export, curtailment for every capacity and
1, 2 and 3 strings); the knee of each curve; the checks of the design with their margins; the design table.

Validation
----------
The design of the course plant reproduces the day of re_hybrid_plant.py; more battery never lowers the
self-sufficiency; every day of the sweep ends where it began.

    python labs/renewable-energy/re_design_study.py
    python labs/renewable-energy/re_design_study.py --capacity 32

Standard library only. A calculation on an assumed plant and a synthetic day, not a measurement and not a design
for a real site.
"""
from __future__ import annotations

import argparse
import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "power-systems"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import network_design as net  # noqa: E402
import inverter_core as core  # noqa: E402
import re_hybrid_plant as hybrid  # noqa: E402
import re_hosting_capacity as hosting  # noqa: E402

q, finite = core.q, core.finite
MODEL = "aipe-academy-design-study-1"
STRINGS = (1, 2, 3)
CAPACITIES = tuple(4.0e3 * k for k in range(11))           # Wh nominal: the steps of the interactive figure
DESIGN_CAPACITY = hybrid.PACK["energy"]                    # Wh
DESIGN_STRINGS = plant.PV_STRINGS


@functools.lru_cache(maxsize=None)
def closed_day(strings: int, capacity: float) -> dict:
    """The day of a design, repeated until it ends at the state of charge it began with."""
    array = strings / plant.PV_STRINGS
    if capacity <= 0.0:
        run, start = hybrid.simulate(battery=False, array=array), hybrid.START
    else:
        size, start = capacity / hybrid.PACK["energy"], hybrid.START
        for _ in range(200):
            level = start
            run = hybrid.simulate(policy=lambda hour, soc, surplus: (-surplus, hybrid.LOW if hour < hybrid.NOON else level),
                                  start=start, size=size, array=array)
            if abs(run["end"] - start) < 1e-7:
                break
            start = run["end"]
        else:
            raise ValueError("the day does not settle")
    e = hybrid.energies(run)
    rows = run["rows"]
    return {"strings": strings, "capacity": capacity, "energy": e, "start": start, "end": run["end"],
            "largest_battery_current": max(row["battery_current"] for row in rows),
            "battery_current_limit": hybrid.PACK["current"] * capacity / hybrid.PACK["energy"],
            "lowest": min(row["soc"] for row in rows), "highest": max(row["soc"] for row in rows)}


def row(strings: int, capacity: float) -> dict:
    d = closed_day(strings, capacity)
    e = d["energy"]
    return {"strings": strings, "capacity": q(capacity, "Wh"), "self_sufficiency": q(e["self_sufficiency"], "1"),
            "self_consumption": q(e["self_consumption"], "1"), "cost": q(e["cost"], "money"), "import": q(e["import"], "Wh"),
            "export": q(e["export"], "Wh"), "curtailed": q(e["curtailed"], "Wh"),
            "largest_inverter_power": q(e["largest_inverter_power"], "W"), "state_of_charge_at_midnight": q(d["start"], "1")}


PROBE = 1.0e3                                              # Wh: the step over which the slope of a curve is taken
FINE = tuple(2.0e3 * k for k in range(21))                 # Wh: the capacities at which the curves of the figures are drawn


def knee(strings: int) -> dict:
    """Where more battery adds little: the capacity from which a further kilowatt-hour gains less than half of what
    the first one gained. Found by bisection, the curve being straight before its bend and flat after it."""
    share = lambda capacity: closed_day(strings, capacity)["energy"]["self_sufficiency"]      # noqa: E731
    slope = lambda capacity: share(capacity + PROBE) - share(capacity)                          # noqa: E731
    first, top = slope(0.0), CAPACITIES[-1]
    if slope(top - PROBE) >= 0.5 * first:
        return {"strings": strings, "gain_of_the_first_kilowatt_hour": q(first, "1"), "capacity": None, "self_sufficiency_there": None,
                "reached_inside_the_sweep": False}
    low, high = 0.0, top - PROBE
    for _ in range(12):
        mid = 0.5 * (low + high)
        low, high = (mid, high) if slope(mid) >= 0.5 * first else (low, mid)
    bend = high + 0.5 * PROBE
    return {"strings": strings, "gain_of_the_first_kilowatt_hour": q(first, "1"), "capacity": q(bend, "Wh"),
            "self_sufficiency_there": q(share(bend), "1"), "reached_inside_the_sweep": True}


def cheapest(strings: int) -> dict:
    """The capacity of the fine sweep at which the day costs least, and what the largest battery costs."""
    costs = [(closed_day(strings, capacity)["energy"]["cost"], capacity) for capacity in FINE]
    cost, capacity = min(costs)
    return {"strings": strings, "capacity": q(capacity, "Wh"), "cost": q(cost, "money"), "cost_at_the_largest_capacity": q(costs[-1][0], "money")}


def margin(value: float, limit: float) -> float:
    return 1.0 - value / limit


def checks() -> list[dict]:
    """The design of the course plant against the limits met in the course."""
    d = closed_day(DESIGN_STRINGS, DESIGN_CAPACITY)
    cold = plant.array_point(cell_temperature=plant.PV_COLD_CELL)["v_oc"]
    rise = hosting.solve(hosting.PLANT)["v4"] - 1.0
    return [
        {"requirement": "the string stays below the DC bus when cold and open", "value": q(cold, "V"), "limit": q(plant.DC_BUS, "V"),
         "margin": q(margin(cold, plant.DC_BUS), "1"), "evidence": "re_pv_inverter_sizing.py, lesson pv-inverter-architectures"},
        {"requirement": "the inverter carries the largest power of the day", "value": q(d["energy"]["largest_inverter_power"], "W"),
         "limit": q(plant.INVERTER.power, "W"), "margin": q(margin(d["energy"]["largest_inverter_power"], plant.INVERTER.power), "1"),
         "evidence": "re_hybrid_plant.py, lesson pv-storage-hybrid-system"},
        {"requirement": "the battery current stays within its limit", "value": q(d["largest_battery_current"], "A"),
         "limit": q(hybrid.PACK["current"], "A"), "margin": q(margin(d["largest_battery_current"], hybrid.PACK["current"]), "1"),
         "evidence": "re_hybrid_plant.py, lesson battery-management-and-charging"},
        {"requirement": "the voltage at the connection point stays in the band at the least load", "value": q(rise, "pu"),
         "limit": q(net.VOLTAGE_BAND, "pu"), "margin": q(margin(rise, net.VOLTAGE_BAND), "1"),
         "evidence": "re_hosting_capacity.py, lesson hosting-capacity-and-voltage-rise"},
    ]


def analyse(capacity: float = 20.0e3) -> dict:
    finite("capacity", capacity)
    if not any(abs(capacity - step) < 1e-6 for step in CAPACITIES):
        raise ValueError(f"capacity must be one of 0 ... {CAPACITIES[-1] / 1e3:g} kWh in steps of {CAPACITIES[1] / 1e3:g} kWh, got {capacity / 1e3!r} kWh")
    design, reference = closed_day(DESIGN_STRINGS, DESIGN_CAPACITY), hybrid.the_day(True)["energy"]
    if abs(design["energy"]["import"] - reference["import"]) > 1e-6 or abs(design["start"] - hybrid.START) > 1e-9:
        raise ValueError("internal check failed: the design does not reproduce the day of the hybrid plant")
    day = plant.day()
    e, bare = design["energy"], closed_day(DESIGN_STRINGS, 0.0)["energy"]
    table = [{"requirement": "self-sufficiency of the day", "value": q(e["self_sufficiency"], "1"), "limit": None, "margin": None,
              "evidence": "re_hybrid_plant.py; without the battery " + f"{100 * bare['self_sufficiency']:.1f} %"},
             {"requirement": "cost of the day under the tariff", "value": q(e["cost"], "money"), "limit": None, "margin": None,
              "evidence": "re_dispatch.py; without the battery " + f"{bare['cost']:.2f}"}] + checks()
    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"capacity": q(capacity, "Wh"), "note": "The plant, the synthetic day and the made-up tariff of plant_design.py; every parameter is assumed."},
        "requirements": {"load_energy": q(day["energy"]["load"], "Wh"), "load_peak": q(max(day["load"]), "W"),
                         "resource": {"array_per_string": q(day["energy"]["pv_power"] / plant.PV_STRINGS, "Wh"), "turbine": q(day["energy"]["wind_power"], "Wh")},
                         "generation_over_load": q((day["energy"]["pv_power"] + day["energy"]["wind_power"]) * plant.INVERTER_EFFICIENCY / day["energy"]["load"], "1")},
        "design": {"strings": DESIGN_STRINGS, "capacity": q(DESIGN_CAPACITY, "Wh"), "inverter": q(plant.INVERTER.power, "W"), **{k: x for k, x in row(DESIGN_STRINGS, DESIGN_CAPACITY).items() if k not in ("strings", "capacity")}},
        "at_the_capacity": [row(strings, capacity) for strings in STRINGS],
        "sweep": [{"strings": strings, "rows": [row(strings, value) for value in CAPACITIES]} for strings in STRINGS],
        "knee": [knee(strings) for strings in STRINGS],
        "cheapest": [cheapest(strings) for strings in STRINGS],
        "curves": [{"strings": strings, "rows": [row(strings, value) for value in FINE]} for strings in STRINGS],
        "more_than_the_design": {"double_the_battery": row(DESIGN_STRINGS, 2.0 * DESIGN_CAPACITY), "a_third_string": row(3, DESIGN_CAPACITY),
                                 "both": row(3, 2.0 * DESIGN_CAPACITY)},
        "checks": checks(),
        "table": table,
        "assumptions": ["Every parameter is representative and assumed; the day is synthetic and the tariff is made up, in no currency.",
                        "The battery is scaled by the ampere-hours of its cells: current limit with them, resistance against them.",
                        "The rule of the hybrid-plant lesson runs every design; each day is repeated until it ends where it began."],
        "limitations": ["One synthetic day stands for the year; a real study needs years of load and resource.",
                        "No cost of equipment is assumed, so the study says where more adds little, not what is worth buying.",
                        "A calculation on an assumed plant, not a measurement and not a design for a real site."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--capacity", type=float, default=20.0, help="nominal capacity of the battery in kWh (default: %(default)s)")
    return analyse(parser.parse_args().capacity * 1e3)


if __name__ == "__main__":
    core.run_cli(main)
