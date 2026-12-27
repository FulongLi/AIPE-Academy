#!/usr/bin/env python3
"""The hybrid plant over its synthetic day: the power balance of the DC bus, step by step.

Purpose
-------
Follow the course plant (array, turbine and battery on one DC bus, one inverter to the site and the network)
through its synthetic day: what the battery does, what crosses the connection point, how the state of charge moves,
and what share of the load the plant covers itself.

Inputs
------
    --hour  h  the hour whose power flows are printed, 0 ... 23.75 in steps of a quarter (default 12)

The array, the turbine, the battery, the converters and the day are those of plant_design.py. This lab restates
none of their parameters.

Model
-----
    DC bus    array + turbine + battery = power into the inverter (battery counted positive when it discharges)
    inverter  AC power = efficiency x DC power when it feeds the AC side; held at its rating
    AC side   inverter + import = load + export
    battery   pack voltage OCV(s) -/+ i (R0 + R1); its converter takes its share; the current is held at its
              limit; the state of charge stays inside its window; of the charge that enters, the coulombic
              efficiency is stored
    rule      charge from the surplus, discharge into the deficit. So that the day ends where it began, after noon
              the battery is not discharged below the state of charge it had at midnight.

The powers of the day are held over each quarter of an hour; the battery is stepped every 30 s within it.

Assumptions
-----------
All parameters are representative and assumed, and the day is synthetic. Converter efficiencies are constants, the
resistance of the cells is taken in steady state, and the temperature of the battery is constant. The inverter is
not used to charge the battery from the network.

Outputs
-------
JSON: the energies of the day (array, turbine, load, import, export, through the battery, losses), the
self-sufficiency and the self-consumption with the battery and without it, where each limit binds, the flows at the
hour asked for, and the series of the day.

Validation
----------
The energies close on the DC bus and on the AC side; the state of charge ends where it began; without a battery the
import and the export are the two sides of the net power.

    python labs/renewable-energy/re_hybrid_plant.py
    python labs/renewable-energy/re_hybrid_plant.py --hour 19

Standard library only. A calculation on an assumed plant and a synthetic day, not a measurement.
"""
from __future__ import annotations

import argparse
import functools
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import inverter_core as core  # noqa: E402

q, finite = core.q, core.finite
MODEL = "aipe-academy-hybrid-plant-1"
PACK = plant.battery()
N = plant.CELLS
R = PACK["r0"] + PACK["r1"]                                # Ohm, pack, steady state
ETA_B = plant.BATTERY_CONVERTER_EFFICIENCY
ETA_I = plant.INVERTER_EFFICIENCY
LOW, HIGH = plant.SOC_WINDOW
START = plant.SOC_START
STEP = plant.DAY_STEP                                      # h
DT = 30.0                                                  # s, the step of the battery within a quarter of an hour
NOON = 0.5 * (plant.SUNRISE + plant.SUNSET)                # h
HOURS = tuple(2.0 * k for k in range(12))                  # h: the steps of the interactive figure
CAPACITY = plant.CELL_CAPACITY * 3600.0                    # A s


def battery_quarter(soc: float, wanted: float, floor: float, ceiling: float = HIGH, size: float = 1.0) -> dict:
    """A quarter of an hour of the battery asked for `wanted` W at the DC bus (positive: discharge).

    `size` scales the capacity of the cells: the same number of cells in series, `size` times the ampere-hours, the
    current limit with them and the resistance against them. The battery of the plant has size 1.

    Returns the new state of charge, the mean power at the DC bus (same sign), the losses in Wh and what held it back."""
    bus = heat = converter = peak = 0.0
    held = set()
    capacity, resistance, limit = CAPACITY * size, R / size, PACK["current"] * size
    for _ in range(round(STEP * 3600.0 / DT)):
        ocv = N * plant.open_circuit_voltage(soc)
        if wanted > 0.0:
            root = ocv * ocv - 4.0 * resistance * wanted / ETA_B           # (ocv - i R) i = wanted / eta
            amps = (ocv - math.sqrt(root)) / (2.0 * resistance) if root > 0.0 else limit + 1.0
            if amps > limit:
                amps = limit
                held.add("current")
            room = (soc - floor) * capacity / DT
            if amps >= room:
                amps = max(room, 0.0)
                held.add("floor")
            terminal = (ocv - amps * resistance) * amps
            soc -= amps * DT / capacity
            bus += terminal * ETA_B * DT
            converter += terminal * (1.0 - ETA_B) * DT
        elif wanted < 0.0:
            amps = (-ocv + math.sqrt(ocv * ocv - 4.0 * resistance * wanted * ETA_B)) / (2.0 * resistance)   # (ocv + i R) i = -wanted eta
            if amps > limit:
                amps = limit
                held.add("current")
            room = (ceiling - soc) * capacity / (DT * plant.COULOMBIC_EFFICIENCY)
            if amps >= room:
                amps = max(room, 0.0)
                held.add("ceiling")
            terminal = (ocv + amps * resistance) * amps
            soc += plant.COULOMBIC_EFFICIENCY * amps * DT / capacity
            bus -= terminal / ETA_B * DT
            converter += terminal * (1.0 / ETA_B - 1.0) * DT
        else:
            amps = 0.0
        heat += amps * amps * resistance * DT
        peak = max(peak, amps)
    seconds = STEP * 3600.0
    return {"soc": soc, "power": bus / seconds, "heat": heat / 3600.0, "converter": converter / 3600.0, "held": held, "current": peak}


def rule(hour: float, soc: float, surplus: float) -> tuple[float, float]:
    """The rule of this lesson: what the battery is asked for at the DC bus, and the floor of its state of charge."""
    return -surplus, (LOW if hour < NOON else START)


def simulate(policy=rule, start: float = START, battery: bool = True, day: dict | None = None, size: float = 1.0, array: float = 1.0) -> dict:
    """The day, quarter by quarter. `policy(hour, soc, surplus)` gives the power asked of the battery at the DC bus
    (positive: discharge) and the floor of the state of charge for that quarter. `size` scales the battery and
    `array` the power of the array, for a design study; the plant itself has 1 and 1."""
    day = day or plant.day()
    rows, soc = [], start
    for hour, pv, wind, load in zip(day["hour"], day["pv_power"], day["wind_power"], day["load"]):
        pv *= array
        surplus = pv + wind - load / ETA_I                                # at the DC bus, before the battery
        if battery:
            wanted, floor = policy(hour, soc, surplus)
            step = battery_quarter(soc, wanted, floor, size=size)
        else:
            step = {"soc": soc, "power": 0.0, "heat": 0.0, "converter": 0.0, "held": set(), "current": 0.0}
        into_inverter = pv + wind + step["power"]
        curtailed = 0.0
        if into_inverter >= 0.0:
            ac = ETA_I * into_inverter
            if ac > plant.INVERTER.power:
                curtailed = (ac - plant.INVERTER.power) / ETA_I
                ac = plant.INVERTER.power
                step["held"].add("inverter")
        else:
            ac = into_inverter / ETA_I                                    # the inverter rectifies: more is drawn than arrives
        exchange = load - ac                                              # positive: import
        rows.append({"hour": hour, "pv": pv, "wind": wind, "load": load, "battery": step["power"], "soc_before": soc, "soc": step["soc"],
                     "inverter_dc": into_inverter - curtailed, "inverter_ac": ac, "import": max(exchange, 0.0), "export": max(-exchange, 0.0),
                     "curtailed": curtailed, "battery_current": step["current"], "battery_heat": step["heat"], "battery_converter": step["converter"], "held": sorted(step["held"]),
                     "tariff": plant.tariff(hour)})
        soc = step["soc"]
    return {"rows": rows, "start": start, "end": soc}


def energies(run: dict) -> dict:
    """The energies of a simulated day in Wh, and the two shares."""
    rows = run["rows"]
    total = lambda key: sum(row[key] for row in rows) * STEP              # noqa: E731
    generation = total("pv") + total("wind") - total("curtailed")
    load, bought, sold = total("load"), total("import"), total("export")
    discharged = sum(max(row["battery"], 0.0) for row in rows) * STEP
    charged = sum(max(-row["battery"], 0.0) for row in rows) * STEP
    inverter_loss = sum(abs(row["inverter_dc"] - row["inverter_ac"]) for row in rows) * STEP
    return {"pv": total("pv"), "wind": total("wind"), "curtailed": total("curtailed"), "generation": generation, "load": load,
            "import": bought, "export": sold, "charged": charged, "discharged": discharged,
            "battery_loss": sum(row["battery_heat"] + row["battery_converter"] for row in rows),
            "inverter_loss": inverter_loss,
            "self_sufficiency": 1.0 - bought / load,
            "self_consumption": 1.0 - (sold / ETA_I) / generation,
            "cost": sum(row["import"] * row["tariff"] - row["export"] * plant.TARIFF["export"] for row in rows) * STEP / 1e3,
            "largest_import": max(row["import"] for row in rows), "largest_export": max(row["export"] for row in rows),
            "largest_inverter_power": max(abs(row["inverter_ac"]) for row in rows)}


@functools.lru_cache(maxsize=None)
def the_day(battery: bool = True) -> dict:
    run = simulate(battery=battery)
    return {"run": run, "energy": energies(run)}


def binding(run: dict) -> dict:
    """Where each limit holds the plant back: the hours of the day, in h."""
    rows = run["rows"]
    count = lambda name: sum(STEP for row in rows if name in row["held"])   # noqa: E731
    full = [row["hour"] for row in rows if "ceiling" in row["held"]]
    empty = [row["hour"] for row in rows if "floor" in row["held"]]
    return {"battery_full": {"hours": q(count("ceiling"), "h"), "first": q(full[0], "h") if full else None},
            "battery_at_its_floor": {"hours": q(count("floor"), "h"), "first": q(empty[0], "h") if empty else None,
                                     "first_after_noon": q(min(h for h in empty if h >= NOON), "h") if any(h >= NOON for h in empty) else None},
            "battery_current": {"hours": q(count("current"), "h"), "limit": q(PACK["current"], "A")},
            "inverter_rating": {"hours": q(count("inverter"), "h"), "rating": q(plant.INVERTER.power, "W"),
                                "largest_power": q(max(abs(row["inverter_ac"]) for row in rows), "W")}}


def flows(row: dict) -> dict:
    return {"hour": q(row["hour"], "h"), "array": q(row["pv"], "W"), "turbine": q(row["wind"], "W"), "load": q(row["load"], "W"),
            "battery": q(row["battery"], "W"), "battery_does": "discharges" if row["battery"] > 0.5 else "charges" if row["battery"] < -0.5 else "rests",
            "inverter_ac": q(row["inverter_ac"], "W"), "import": q(row["import"], "W"), "export": q(row["export"], "W"),
            "state_of_charge": q(row["soc_before"], "1"), "held_by": row["held"]}


def summary(e: dict) -> dict:
    return {"array": q(e["pv"], "Wh"), "turbine": q(e["wind"], "Wh"), "load": q(e["load"], "Wh"), "import": q(e["import"], "Wh"),
            "export": q(e["export"], "Wh"), "charged_at_the_dc_bus": q(e["charged"], "Wh"), "discharged_at_the_dc_bus": q(e["discharged"], "Wh"),
            "lost_in_the_battery_path": q(e["battery_loss"], "Wh"), "lost_in_the_inverter": q(e["inverter_loss"], "Wh"),
            "curtailed": q(e["curtailed"], "Wh"), "self_sufficiency": q(e["self_sufficiency"], "1"), "self_consumption": q(e["self_consumption"], "1"),
            "largest_import": q(e["largest_import"], "W"), "largest_export": q(e["largest_export"], "W")}


def analyse(hour: float = 12.0) -> dict:
    finite("hour", hour)
    index = round(hour / STEP)
    if not 0.0 <= hour < 24.0 or abs(index * STEP - hour) > 1e-9:
        raise ValueError(f"hour must be a quarter of an hour from 0 to 23.75, got {hour!r}")
    with_battery, without = the_day(True), the_day(False)
    run, e, bare = with_battery["run"], with_battery["energy"], without["energy"]
    dc = e["pv"] + e["wind"] - e["curtailed"] + e["discharged"] - e["charged"] - (e["load"] + e["export"] - e["import"]) - e["inverter_loss"]
    if abs(dc) > 1e-6 * e["load"]:
        raise ValueError("internal check failed: the energies of the day do not close")
    if abs(run["end"] - run["start"]) > 1e-3:
        raise ValueError("internal check failed: the state of charge does not end where it began")
    rows = run["rows"]
    covered_directly = sum(min(row["load"], ETA_I * (row["pv"] + row["wind"])) for row in rows) * STEP
    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"hour": q(hour, "h"), "note": "The plant and the synthetic day of plant_design.py; every parameter is assumed."},
        "day": {**summary(e), "state_of_charge_at_midnight": q(run["start"], "1"), "state_of_charge_at_the_end": q(run["end"], "1"),
                "lowest_state_of_charge": q(min(row["soc"] for row in rows), "1"), "highest_state_of_charge": q(max(row["soc"] for row in rows), "1")},
        "load_is_covered_by": {"plant_directly": q(covered_directly, "Wh"), "battery": q(e["load"] - e["import"] - covered_directly, "Wh"),
                               "import": q(e["import"], "Wh")},
        "without_battery": summary(bare),
        "battery_adds": {"self_sufficiency": q(e["self_sufficiency"] - bare["self_sufficiency"], "1"),
                         "import_saved": q(bare["import"] - e["import"], "Wh"), "export_given_up": q(bare["export"] - e["export"], "Wh")},
        "limits": binding(run),
        "at_the_hour": flows(rows[index]),
        "at_the_steps": [flows(rows[round(h / STEP)]) for h in HOURS],
        "series": {"hour": [row["hour"] for row in rows], "array": [row["pv"] for row in rows], "turbine": [row["wind"] for row in rows],
                   "load": [row["load"] for row in rows], "battery": [row["battery"] for row in rows],
                   "exchange": [row["import"] - row["export"] for row in rows], "state_of_charge": [row["soc"] for row in rows],
                   "unit": "W, positive battery power is discharge, positive exchange is import; state of charge at the end of each quarter"},
        "assumptions": ["Every parameter is representative and assumed; the day is synthetic.",
                        "Constant converter efficiencies; the resistance of the cells in steady state; constant temperature.",
                        "The rule: charge from the surplus, discharge into the deficit; after noon not below the state of charge of midnight.",
                        "The battery is not charged from the network."],
        "limitations": ["A calculation on an assumed plant and a synthetic day, not a measurement.",
                        "Quarter-hour powers: nothing faster than that is seen, neither a cloud edge nor a gust.",
                        "The voltage limits of the pack and its ageing are not modelled."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--hour", type=float, default=12.0, help="hour of the day whose flows are printed (default: %(default)s)")
    return analyse(parser.parse_args().hour)


if __name__ == "__main__":
    core.run_cli(main)
