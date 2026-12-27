#!/usr/bin/env python3
"""Dispatch of the battery against a tariff: no battery, a rule, and the best schedule found by search.

Purpose
-------
State the dispatch problem of the course plant on its synthetic day (what is decided, what constrains it, what it
costs), cost the day without a battery and with the rule of the hybrid-plant lesson, find the cheapest schedule
that ends the day at the state of charge it began with, and see what a wrong forecast costs.

Inputs
------
    --peak-price  money per kWh in the peak hours, 0.15 ... 0.60 in steps of 0.05 (default: the tariff of the design)

The plant, the day, the hours of the peak and the other prices are those of plant_design.py. This lab restates none
of their parameters; the price of the peak hours can be varied to see what it does to the schedule.

Model
-----
    decided      the state of charge at the end of each quarter of an hour, on a grid of one per cent
    constrained  the window of state of charge, the current limit of the battery, the rating of the inverter, and
                 the state of charge at the end of the day, which is that of midnight
    cost         import x price of the hour - export x export price, summed over the day
    battery      a quarter at constant current between two states of charge: pack voltage OCV(s) -/+ i (R0 + R1),
                 the converter's share, the coulombic efficiency (the same battery as in re_hybrid_plant.py)
    inverter     works in both directions here: the battery may be charged from the network
    search       dynamic programming backwards through the day: for every hour and every state of charge, the
                 cheapest way to the end. Among schedules of equal cost, the one that moves the battery least.
    forecast     the schedule that is best for the clear day, carried out on the day with the cloud, against the
                 schedule that is best for the day with the cloud

Assumptions
-----------
All parameters are representative and assumed, the day is synthetic and the tariff is made up, in no currency. The
search knows the whole day in advance. Wear of the battery costs nothing here.

Outputs
-------
JSON: the cost of the day without a battery, with the rule and with the best schedule; what the best schedule does
(energy bought, sold, charged from the network, discharged in the peak hours); the same against the price of the
peak hours and against the capacity of the battery, from none to twice that of the design; the cost of a wrong forecast; the series of the schedules.

Validation
----------
The best schedule never costs more than the rule or than no battery; it starts and ends at the state of charge of
midnight and stays inside the window; with the peak price equal to the off-peak price it does not charge from the
network.

    python labs/renewable-energy/re_dispatch.py
    python labs/renewable-energy/re_dispatch.py --peak-price 0.60

Standard library only. A calculation on an assumed plant, a synthetic day and a made-up tariff, not a measurement.
"""
from __future__ import annotations

import argparse
import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import inverter_core as core  # noqa: E402
import re_hybrid_plant as hybrid  # noqa: E402

q, finite = core.q, core.finite
MODEL = "aipe-academy-dispatch-1"
GRID = 0.01                                                # of the capacity: the step of the state of charge in the search
LEVELS = round((hybrid.HIGH - hybrid.LOW) / GRID) + 1
HOME = round((hybrid.START - hybrid.LOW) / GRID)           # the level of midnight
STEP = plant.DAY_STEP
OFF_PEAK, EXPORT = plant.TARIFF["off_peak"], plant.TARIFF["export"]
PRICES = tuple(round(0.15 + 0.05 * k, 2) for k in range(10))   # money per kWh in the peak hours: the steps of the interactive figure
SIZES = tuple(k / 3.0 for k in range(7))                   # of the battery of the design: the steps of the interactive figure
TIE = 1e-7                                                 # money per level moved: among equal costs, the least use of the battery
PIECES = 6                                                 # of a quarter, for the open-circuit voltage along the way


def level_soc(level: int) -> float:
    return hybrid.LOW + GRID * level


@functools.lru_cache(maxsize=None)
def move(start: int, end: int, size: float = 1.0) -> float | None:
    """Mean power at the DC bus in W (positive: discharge) of a quarter at constant current from one level to another;
    None where the current limit forbids it. `size` scales the battery as in re_hybrid_plant.py."""
    if start == end:
        return 0.0
    seconds = STEP * 3600.0
    s0, s1 = level_soc(start), level_soc(end)
    discharge = end < start
    capacity, resistance = hybrid.CAPACITY * size, hybrid.R / size
    amps = (s0 - s1) * capacity / seconds if discharge else (s1 - s0) * capacity / (seconds * plant.COULOMBIC_EFFICIENCY)
    if amps > hybrid.PACK["current"] * size * (1.0 + 1e-9):
        return None
    total = 0.0
    for k in range(PIECES):
        ocv = hybrid.N * plant.open_circuit_voltage(s0 + (s1 - s0) * (k + 0.5) / PIECES)
        total += (ocv - amps * resistance) * amps * hybrid.ETA_B if discharge else -(ocv + amps * resistance) * amps / hybrid.ETA_B
    return total / PIECES


def price(hour: float, peak: float) -> float:
    return peak if plant.TARIFF_PEAK[0] <= hour < plant.TARIFF_PEAK[1] else OFF_PEAK


def exchange(pv: float, wind: float, load: float, battery: float) -> float | None:
    """Power bought from the network in W (negative: sold); None where the inverter would pass its rating."""
    into = pv + wind + battery
    ac = hybrid.ETA_I * into if into >= 0.0 else into / hybrid.ETA_I
    if abs(ac) > plant.INVERTER.power + 1e-9:
        return None
    return load - ac


def money(bought: float, hour: float, peak: float) -> float:
    """Cost of a quarter of an hour at `bought` W from the network."""
    return (bought * price(hour, peak) if bought >= 0.0 else bought * EXPORT) * STEP / 1e3


@functools.lru_cache(maxsize=None)
def the_day(cloud: bool = False) -> tuple:
    day = plant.day(cloud)
    return tuple(zip(day["hour"], day["pv_power"], day["wind_power"], day["load"]))


@functools.lru_cache(maxsize=None)
def best(peak: float, cloud: bool = False, size: float = 1.0) -> tuple[int, ...]:
    """The cheapest levels at the end of each quarter, from the level of midnight back to it."""
    rows = the_day(cloud)
    inf = float("inf")
    ahead = [0.0 if level == HOME else inf for level in range(LEVELS)]
    choice = []
    reach = round(hybrid.PACK["current"] * STEP * 3600.0 / hybrid.CAPACITY / GRID) + 1
    for hour, pv, wind, load in reversed(rows):
        here, pick = [inf] * LEVELS, [0] * LEVELS
        for level in range(LEVELS):
            for nxt in range(max(0, level - reach), min(LEVELS - 1, level + reach) + 1):
                if ahead[nxt] == inf:
                    continue
                power = move(level, nxt, size)
                if power is None:
                    continue
                bought = exchange(pv, wind, load, power)
                if bought is None:
                    continue
                cost = money(bought, hour, peak) + TIE * abs(nxt - level) + ahead[nxt]
                if cost < here[level]:
                    here[level], pick[level] = cost, nxt
        ahead = here
        choice.append(pick)
    choice.reverse()
    levels, level = [], HOME
    for pick in choice:
        level = pick[level]
        levels.append(level)
    return tuple(levels)


def carry_out(levels: tuple[int, ...], peak: float, cloud: bool = False, size: float = 1.0) -> dict:
    """A schedule of levels on a day: the series and the sums."""
    rows, level = [], HOME
    for (hour, pv, wind, load), nxt in zip(the_day(cloud), levels):
        power = move(level, nxt, size)
        bought = None if power is None else exchange(pv, wind, load, power)
        if power is None or bought is None:
            raise ValueError("internal check failed: the schedule passes a limit")
        rows.append({"hour": hour, "battery": power, "soc": level_soc(nxt), "import": max(bought, 0.0), "export": max(-bought, 0.0),
                     "cost": money(bought, hour, peak), "surplus": pv + wind - load / hybrid.ETA_I})
        level = nxt
    return summed(rows, peak)


def summed(rows: list[dict], peak: float) -> dict:
    in_peak = lambda row: plant.TARIFF_PEAK[0] <= row["hour"] < plant.TARIFF_PEAK[1]   # noqa: E731
    return {"rows": rows, "cost": sum(row["cost"] for row in rows),
            "import": sum(row["import"] for row in rows) * STEP, "export": sum(row["export"] for row in rows) * STEP,
            "import_in_the_peak_hours": sum(row["import"] for row in rows if in_peak(row)) * STEP,
            "discharged_in_the_peak_hours": sum(max(row["battery"], 0.0) for row in rows if in_peak(row)) * STEP,
            "discharged": sum(max(row["battery"], 0.0) for row in rows) * STEP,
            "charged": sum(max(-row["battery"], 0.0) for row in rows) * STEP,
            "charged_from_the_network": sum(min(max(-row["battery"], 0.0), max(-row["battery"] - max(row["surplus"], 0.0), 0.0)) for row in rows) * STEP,
            "end": rows[-1]["soc"]}


@functools.lru_cache(maxsize=None)
def by_rule(peak: float, battery: bool = True, cloud: bool = False, size: float = 1.0) -> dict:
    """The day of re_hybrid_plant.py, with its rule or without the battery, costed at this peak price."""
    run = hybrid.simulate(battery=battery, day=plant.day(cloud), size=size)
    rows = [{"hour": row["hour"], "battery": row["battery"], "soc": row["soc"], "import": row["import"], "export": row["export"],
             "cost": money(row["import"] - row["export"], row["hour"], peak), "surplus": row["pv"] + row["wind"] - row["load"] / hybrid.ETA_I}
            for row in run["rows"]]
    return summed(rows, peak)


def account(run: dict) -> dict:
    return {"cost": q(run["cost"], "money"), "import": q(run["import"], "Wh"), "export": q(run["export"], "Wh"),
            "import_in_the_peak_hours": q(run["import_in_the_peak_hours"], "Wh"),
            "discharged_in_the_peak_hours": q(run["discharged_in_the_peak_hours"], "Wh"),
            "charged_at_the_dc_bus": q(run["charged"], "Wh"), "discharged_at_the_dc_bus": q(run["discharged"], "Wh"),
            "charged_from_the_network": q(run["charged_from_the_network"], "Wh"),
            "state_of_charge_at_the_end": q(run["end"], "1")}


def compare(peak: float) -> dict:
    bare, rule, optimum = by_rule(peak, battery=False), by_rule(peak), carry_out(best(peak), peak)
    return {"peak_price": q(peak, "money/kWh"), "without_battery": q(bare["cost"], "money"), "rule": q(rule["cost"], "money"),
            "best": q(optimum["cost"], "money"), "rule_saves": q(bare["cost"] - rule["cost"], "money"),
            "best_saves_over_the_rule": q(rule["cost"] - optimum["cost"], "money"),
            "best_discharges_in_the_peak_hours": q(optimum["discharged_in_the_peak_hours"], "Wh"),
            "best_charges_from_the_network": q(optimum["charged_from_the_network"], "Wh")}


@functools.lru_cache(maxsize=None)
def at_size(size: float, peak: float = plant.TARIFF["peak"]) -> dict:
    """The rule and the best schedule for a battery `size` times that of the design; with no battery both are the bare day."""
    if size <= 0.0:
        rule = optimum = by_rule(peak, battery=False)
    else:
        rule, optimum = by_rule(peak, size=size), carry_out(best(peak, False, size), peak, size=size)
        if abs(rule["end"] - hybrid.START) > 1e-3:
            raise ValueError("internal check failed: the rule does not end the day where it began")
    return {"rule": rule, "best": optimum}


def capacity_row(size: float, peak: float = plant.TARIFF["peak"]) -> dict:
    runs = at_size(size, peak)
    return {"size": q(size, "1"), "usable_capacity": q(size * hybrid.PACK["usable_energy"], "Wh"), "rule": q(runs["rule"]["cost"], "money"),
            "best": q(runs["best"]["cost"], "money"), "best_saves_over_the_rule": q(runs["rule"]["cost"] - runs["best"]["cost"], "money"),
            "best_discharges_in_the_peak_hours": q(runs["best"]["discharged_in_the_peak_hours"], "Wh")}


def forecast(peak: float) -> dict:
    """The plan made for the clear day, carried out under the cloud; the plan made for the cloud; and the rule, which plans nothing."""
    planned, informed = carry_out(best(peak), peak, cloud=True), carry_out(best(peak, True), peak, cloud=True)
    rule = by_rule(peak, cloud=True)
    return {"day": "the synthetic day with its cloud", "plan_for_the_clear_day": q(planned["cost"], "money"),
            "plan_for_the_day_with_the_cloud": q(informed["cost"], "money"),
            "cost_of_the_wrong_forecast": q(planned["cost"] - informed["cost"], "money"),
            "rule": q(rule["cost"], "money"), "rule_ends_at": q(rule["end"], "1"),
            "best_on_the_clear_day": q(carry_out(best(peak), peak)["cost"], "money")}


def analyse(peak_price: float = plant.TARIFF["peak"]) -> dict:
    finite("peak_price", peak_price)
    peak = round(peak_price, 2)
    if peak not in PRICES or abs(peak - peak_price) > 1e-9:
        raise ValueError(f"peak price must be one of {PRICES[0]:.2f} ... {PRICES[-1]:.2f} in steps of 0.05, got {peak_price!r}")
    bare, rule, optimum = by_rule(peak, battery=False), by_rule(peak), carry_out(best(peak), peak)
    if optimum["cost"] > min(rule["cost"], bare["cost"]) + 1e-6 or abs(optimum["end"] - hybrid.START) > 1e-9:
        raise ValueError("internal check failed: the best schedule is not the best, or does not end where it began")
    series = lambda run, key: [row[key] for row in run["rows"]]   # noqa: E731
    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"peak_price": q(peak, "money/kWh"), "note": "The plant, the synthetic day and the made-up tariff of plant_design.py; every parameter is assumed."},
        "tariff": {"peak": q(peak, "money/kWh"), "off_peak": q(OFF_PEAK, "money/kWh"), "export": q(EXPORT, "money/kWh"),
                   "peak_from": q(plant.TARIFF_PEAK[0], "h"), "peak_to": q(plant.TARIFF_PEAK[1], "h")},
        "problem": {"decisions": len(the_day()), "levels_of_state_of_charge": LEVELS, "step_of_state_of_charge": q(GRID, "1"),
                    "state_of_charge_at_midnight_and_at_the_end": q(hybrid.START, "1")},
        "without_battery": account(bare), "rule": account(rule), "best": account(optimum),
        "savings": {"rule_over_no_battery": q(bare["cost"] - rule["cost"], "money"), "best_over_the_rule": q(rule["cost"] - optimum["cost"], "money"),
                    "best_over_no_battery": q(bare["cost"] - optimum["cost"], "money"),
                    "share_of_the_cost_of_the_rule": q((rule["cost"] - optimum["cost"]) / rule["cost"], "1")},
        "against_peak_price": [compare(value) for value in PRICES],
        "against_capacity": [capacity_row(size, peak) for size in SIZES],
        "forecast": forecast(peak),
        "series": {"hour": series(rule, "hour"), "rule_state_of_charge": series(rule, "soc"), "best_state_of_charge": series(optimum, "soc"),
                   "rule_battery": series(rule, "battery"), "best_battery": series(optimum, "battery"),
                   "rule_exchange": [row["import"] - row["export"] for row in rule["rows"]],
                   "best_exchange": [row["import"] - row["export"] for row in optimum["rows"]],
                   "unit": "W, positive battery power is discharge, positive exchange is import; state of charge at the end of each quarter"},
        "assumptions": ["Every parameter is representative and assumed; the day is synthetic and the tariff is made up, in no currency.",
                        "The search knows the whole day in advance and may charge the battery from the network.",
                        "State of charge on a grid of one per cent; a quarter of an hour at constant current.",
                        "Wear of the battery costs nothing."],
        "limitations": ["A calculation on an assumed plant, a synthetic day and a made-up tariff, not a measurement.",
                        "The best schedule is best on the grid of the search, for this day and this tariff only.",
                        "Among schedules of equal cost the search returns the one that moves the battery least; others cost the same."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--peak-price", type=float, default=plant.TARIFF["peak"], help="money per kWh in the peak hours (default: %(default)s)")
    return analyse(parser.parse_args().peak_price)


if __name__ == "__main__":
    core.run_cli(main)
