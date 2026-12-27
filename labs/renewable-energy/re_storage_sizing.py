#!/usr/bin/env python3
"""Storage by energy, power and duration: the battery of the course plant, its round trip, and the duty of moving
the surplus of the synthetic day into the evening.

Purpose
-------
Describe a store by a few numbers (energy, usable energy, power, duration, round-trip efficiency), discharge the
battery of the plant at a constant power and see how long it lasts and what its resistance takes, follow a round
trip link by link, and size a store for a duty.

Inputs
------
    --power  kW  power of the discharge at the DC bus, 1 ... 10 (default 10, the rating of the inverter)

The battery, its converter, the inverter and the day are those of plant_design.py. This lab restates none of
their parameters.

Model
-----
    duration   usable energy over power
    discharge  from the top to the bottom of the window of state of charge at a constant power at the DC bus;
               pack voltage OCV(s) - i (R0 + R1); the converter takes its share; the current is held at its limit
               where the power would ask for more
    charge     the same upwards; of the charge that enters, the coulombic efficiency is stored
    round trip energy returned to the DC bus over energy taken from it, for one full swing of the window each way
    duty       net power at the DC bus = array + turbine - load / inverter efficiency; the surplus is what is
               above zero, the deficit what is below

Assumptions
-----------
All parameters are representative and assumed, and the day is synthetic. The resistance of the cells is taken in
steady state (R0 + R1), converter efficiencies are constants, and the temperature is constant.

Outputs
-------
JSON: the store in numbers; the discharge at the power asked for and at every step; the round trip at that power,
link by link; the surplus and the deficit of the day and what a store would need for them, against what the
battery of the plant has; the kinds of storage of the design by decades of duration and power, with the two stores
of the plant among them.

Validation
----------
The energy delivered and the losses of a discharge add up to the energy that left the cells; a smaller power
lasts longer and loses a smaller share; the round trip is never better than the product of the two converter
passages and the coulombic efficiency.

    python labs/renewable-energy/re_storage_sizing.py
    python labs/renewable-energy/re_storage_sizing.py --power 5
    python labs/renewable-energy/re_storage_sizing.py --power 1

Standard library only. A calculation on an assumed battery and a synthetic day, not a measurement.
"""
from __future__ import annotations

import argparse
import functools
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import inverter_core as core  # noqa: E402

q, positive = core.q, core.positive
MODEL = "aipe-academy-storage-sizing-1"
PACK = plant.battery()
N = plant.CELLS
POWERS = tuple(1e3 * k for k in range(1, 11))              # W at the DC bus: the steps of the interactive figure
R = PACK["r0"] + PACK["r1"]                                # Ohm, pack, steady state
ETA = plant.BATTERY_CONVERTER_EFFICIENCY
LOW, HIGH = plant.SOC_WINDOW
DT = 5.0                                                   # s
EVENING_FROM = 0.5 * (plant.SUNRISE + plant.SUNSET)        # h: the deficit after noon is the evening's


@functools.lru_cache(maxsize=None)
def swing(power: float, discharge: bool) -> dict:
    """One full swing of the window at a constant power at the DC bus: energies in Wh, time in h, a trace."""
    capacity = plant.CELL_CAPACITY * 3600.0
    soc = HIGH if discharge else LOW
    time = bus = heat = converter = cells = 0.0
    limited = False
    trace = [(0.0, soc)]
    while (soc > LOW) if discharge else (soc < HIGH):
        ocv = N * plant.open_circuit_voltage(soc)
        if discharge:      # (ocv - i R) i = power / eta
            root = ocv * ocv - 4.0 * R * power / ETA
            amps = (ocv - math.sqrt(root)) / (2.0 * R) if root > 0.0 else PACK["current"] + 1.0
        else:              # (ocv + i R) i = power * eta
            amps = (-ocv + math.sqrt(ocv * ocv + 4.0 * R * power * ETA)) / (2.0 * R)
        if amps > PACK["current"]:
            amps, limited = PACK["current"], True
        terminal = (ocv - amps * R) * amps if discharge else (ocv + amps * R) * amps
        at_bus = terminal * ETA if discharge else terminal / ETA
        soc += (-amps if discharge else plant.COULOMBIC_EFFICIENCY * amps) * DT / capacity
        time += DT
        bus += at_bus * DT
        heat += amps * amps * R * DT
        converter += abs(at_bus - terminal) * DT
        cells += ocv * amps * DT
        if round(time) % 300 == 0:
            trace.append((time / 3600.0, soc))
    trace.append((time / 3600.0, soc))
    return {"time": time / 3600.0, "bus": bus / 3600.0, "resistance": heat / 3600.0, "converter": converter / 3600.0, "cells": cells / 3600.0,
            "limited": limited, "trace": trace}


def discharge_row(power: float) -> dict:
    run = swing(power, True)
    return {"power": q(power, "W"), "duration": q(run["time"], "h"), "energy_delivered_to_the_dc_bus": q(run["bus"], "Wh"),
            "taken_by_the_resistance": q(run["resistance"], "Wh"), "taken_by_the_converter": q(run["converter"], "Wh"),
            "energy_out_of_the_cells": q(run["cells"], "Wh"), "share_taken_by_the_resistance": q(run["resistance"] / run["cells"], "1"),
            "current_held_at_its_limit": run["limited"]}


def round_trip(power: float) -> dict:
    up, down = swing(power, False), swing(power, True)
    stored = up["bus"] - up["converter"] - up["resistance"]            # what the cells took, as energy at their open-circuit voltage
    links = [("converter, charging", (up["bus"] - up["converter"]) / up["bus"]),
             ("resistance, charging", stored / (up["bus"] - up["converter"])),
             ("charge not returned", down["cells"] / stored),
             ("resistance, discharging", (down["cells"] - down["resistance"]) / down["cells"]),
             ("converter, discharging", down["bus"] / (down["cells"] - down["resistance"]))]
    total, rows = 1.0, []
    for name, share in links:
        total *= share
        rows.append({"link": name, "efficiency": q(share, "1"), "after_this_link": q(total, "1")})
    return {"power": q(power, "W"), "energy_taken_from_the_dc_bus": q(up["bus"], "Wh"), "energy_returned_to_the_dc_bus": q(down["bus"], "Wh"),
            "time_to_charge": q(up["time"], "h"), "time_to_discharge": q(down["time"], "h"),
            "efficiency": q(down["bus"] / up["bus"], "1"), "links": rows}


def duty() -> dict:
    """The surplus and the deficit of the synthetic day at the DC bus, and the store that would move all the surplus."""
    day = plant.day()
    net = [pv + wind - load / plant.INVERTER_EFFICIENCY for pv, wind, load in zip(day["pv_power"], day["wind_power"], day["load"])]
    step = plant.DAY_STEP
    surplus = sum(x for x in net if x > 0.0) * step
    deficit = -sum(x for x in net if x < 0.0) * step
    evening = -sum(x for t, x in zip(day["hour"], net) if x < 0.0 and t >= EVENING_FROM) * step
    to_store = surplus * ETA                                                  # into the cells, their resistance apart
    window = HIGH - LOW
    return {"surplus": {"energy": q(surplus, "Wh"), "peak_power": q(max(net), "W"), "hours": q(sum(step for x in net if x > 0.0), "h")},
            "deficit": {"energy": q(deficit, "Wh"), "of_which_in_the_evening": q(evening, "Wh"), "peak_power": q(-min(net), "W")},
            "store_for_all_the_surplus": {"energy_into_the_cells": q(to_store, "Wh"), "nominal_energy": q(to_store / window, "Wh"),
                                          "charging_power": q(max(net), "W"), "discharging_power": q(-min(net), "W")},
            "battery_of_the_plant": {"nominal_energy": q(PACK["energy"], "Wh"), "usable_energy": q(PACK["usable_energy"], "Wh"),
                                     "power": q(PACK["power"], "W"), "share_of_the_surplus_it_can_hold": q(PACK["usable_energy"] / to_store, "1"),
                                     "power_is_enough": PACK["power"] >= max(max(net), -min(net))},
            "series": {"hour": day["hour"], "net_power": net}}


def storage_map() -> dict:
    """The kinds of storage of the design by decades of duration and power, and the two stores the plant itself has."""
    link_energy = 0.5 * plant.DC_LINK_CAPACITANCE * plant.DC_BUS ** 2
    kinds = [{"kind": kind, "duration": [q(shortest, "s"), q(longest, "s")], "power": [q(smallest, "W"), q(largest, "W")],
              "energy": [q(shortest * smallest / 3600.0, "Wh"), q(longest * largest / 3600.0, "Wh")]}
             for kind, shortest, longest, smallest, largest in plant.STORAGE_KINDS]
    return {"kinds": kinds,
            "of_the_plant": {"dc_link": {"energy": q(link_energy, "J"), "power": q(plant.INVERTER.power, "W"),
                                         "duration": q(link_energy / plant.INVERTER.power, "s")},
                             "battery": {"energy": q(PACK["usable_energy"], "Wh"), "power": q(PACK["power"], "W"),
                                         "duration": q(PACK["usable_energy"] / PACK["power"] * 3600.0, "s")}},
            "note": "Orders of magnitude, assumed for a picture of the kinds; no product, no survey and no source stand behind them."}


def analyse(power: float = POWERS[-1]) -> dict:
    positive("power", power)
    if not POWERS[0] <= power <= POWERS[-1]:
        raise ValueError(f"power must lie between {POWERS[0] / 1e3:g} kW and {POWERS[-1] / 1e3:g} kW, got {power / 1e3!r} kW")
    row = discharge_row(power)
    run = swing(power, True)
    if abs(run["bus"] + run["resistance"] + run["converter"] - run["cells"]) > 1e-6 * run["cells"]:
        raise ValueError("internal check failed: delivered energy and losses do not add up to the energy that left the cells")
    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"power": q(power, "W"), "note": "The battery and the synthetic day of plant_design.py; every parameter is assumed."},
        "store": {"cells": N, "nominal_voltage": q(PACK["nominal_voltage"], "V"), "nominal_energy": q(PACK["energy"], "Wh"),
                  "window": [q(LOW, "1"), q(HIGH, "1")], "usable_energy": q(PACK["usable_energy"], "Wh"), "current": q(PACK["current"], "A"),
                  "power": q(PACK["power"], "W"), "duration_at_full_power": q(PACK["usable_energy"] / PACK["power"], "h"),
                  "resistance": q(R, "Ohm"), "converter_efficiency": q(ETA, "1"), "coulombic_efficiency": q(plant.COULOMBIC_EFFICIENCY, "1")},
        "discharge": {**row, "trace": [{"time": q(t, "h"), "state_of_charge": q(s, "1")} for t, s in run["trace"]]},
        "against_power": [discharge_row(value) for value in POWERS],
        "round_trip": round_trip(power),
        "round_trip_against_power": [{name: value for name, value in round_trip(value).items() if name != "links"} for value in POWERS],
        "duty": {name: value for name, value in duty().items() if name != "series"},
        "map_of_power_against_duration": storage_map(),
        "assumptions": ["Every parameter is representative and assumed; the day is synthetic.",
                        "The resistance of the cells in steady state; constant converter efficiencies; constant temperature.",
                        "Of the charge that enters the cells, the coulombic efficiency is stored."],
        "limitations": ["A calculation on an assumed battery and a synthetic day, not a measurement.",
                        "Cycle life, calendar ageing and the dependence of resistance on temperature and state of charge are not modelled."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--power", type=float, default=POWERS[-1] / 1e3, help="power of the discharge at the DC bus in kW (default: %(default)s)")
    return analyse(parser.parse_args().power * 1e3)


if __name__ == "__main__":
    core.run_cli(main)
