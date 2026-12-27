#!/usr/bin/env python3
"""Battery management on the battery of the course plant: limits, a full charge at constant current and constant
voltage, and passive balancing.

Purpose
-------
Follow a full charge of the pack from the bottom of its window: constant current until the cell voltage reaches
its limit, then that voltage until the current has fallen to the cut-off. Compute how long each phase lasts for a
charging current, how long passive balancing takes to bring one cell back to the others, and what the bidirectional
converter carries on the side of the DC bus.

Inputs
------
    --current    A   charging current of the constant-current phase, 2.5 ... 25 (default: the 25 A of the design)
    --imbalance  Ah  charge by which one cell is ahead of the others, 0.1 ... 5 (default 1)

The cells, the limits, the cut-off, the balancing current and the converter are those of plant_design.py. This lab
restates none of their parameters.

Model
-----
    cell      v = OCV(s) + i R0 + v1,   tau dv1/dt = i R1 - v1          (i positive when charging)
    charge    ds/dt = eta_c i / Q        of the charge that enters, the share eta_c is stored
    phase 1   i = I until v reaches the largest cell voltage
    phase 2   v held at that voltage; i falls; the charge ends when i reaches the cut-off current
    balance   a resistor across the cell that is ahead takes the balancing current: t = dQ / I_bal

Assumptions
-----------
All parameters are representative and assumed; the open-circuit voltage against state of charge is a shape typical
of its kind with assumed numbers, in straight pieces. All cells are alike except where one is said to be ahead. The
temperature is constant and no ageing is modelled.

Outputs
-------
JSON: the limits a management system watches; the charge at the current asked for (time and state of charge at the
end of each phase, charge and energy taken, a sampled trace); the same against the charging current; balancing;
and the current of the converter at the DC bus.

Validation
----------
The constant-current phase ends where OCV(s) + I (R0 + R1) reaches the limit; the charge counted is the capacity
between the states of charge over the coulombic efficiency; a smaller current reaches a higher state of charge
before the voltage limit.

    python labs/renewable-energy/re_battery_charging.py
    python labs/renewable-energy/re_battery_charging.py --current 5
    python labs/renewable-energy/re_battery_charging.py --imbalance 2

Standard library only. A calculation on an assumed battery, not a measurement.
"""
from __future__ import annotations

import argparse
import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import inverter_core as core  # noqa: E402

q, positive = core.q, core.positive
MODEL = "aipe-academy-battery-charging-1"
PACK = plant.battery()
CUT_OFF = plant.CHARGE_CUT_OFF * plant.CELL_CAPACITY                    # A
CURRENTS = tuple(CUT_OFF * k for k in range(1, 11))                      # A: the steps of the interactive figure
START = plant.SOC_WINDOW[0]                                              # the charge begins at the bottom of the window
DT = 1.0                                                                 # s


@functools.lru_cache(maxsize=None)
def charge(current: float) -> dict:
    """A full charge of one cell from the bottom of the window; every cell of the pack does the same."""
    capacity = plant.CELL_CAPACITY * 3600.0                              # As
    soc, v1, time, amps = START, 0.0, 0.0, current
    charge_in = energy_in = 0.0
    trace, switch = [], None
    while True:
        ocv = plant.open_circuit_voltage(min(soc, 1.0))
        if switch is None:
            amps = current
            if ocv + amps * plant.CELL_R0 + v1 >= plant.CELL_MAX:
                switch = {"time": time, "soc": soc}
        if switch is not None:
            amps = (plant.CELL_MAX - ocv - v1) / plant.CELL_R0
            if amps <= CUT_OFF:
                break
        volts = ocv + amps * plant.CELL_R0 + v1
        if round(time) % 60 == 0:
            trace.append((time, soc, amps, volts))
        soc += plant.COULOMBIC_EFFICIENCY * amps * DT / capacity
        v1 += (amps * plant.CELL_R1 - v1) * DT / plant.CELL_TAU
        charge_in += amps * DT
        energy_in += amps * volts * DT
        time += DT
    trace.append((time, soc, CUT_OFF, plant.CELL_MAX))
    switch = switch or {"time": time, "soc": soc}
    return {"current": current, "switch": switch, "end": {"time": time, "soc": soc}, "charge": charge_in, "cell_energy": energy_in, "trace": trace}


def summary(current: float) -> dict:
    run = charge(current)
    total, first = run["end"]["time"], run["switch"]["time"]
    return {"current": q(current, "A"), "c_rate": q(current / plant.CELL_CAPACITY, "1/h"),
            "constant_current": {"time": q(first / 3600.0, "h"), "state_of_charge_at_its_end": q(run["switch"]["soc"], "1")},
            "constant_voltage": {"time": q((total - first) / 3600.0, "h"), "share_of_the_time": q((total - first) / total, "1")},
            "time_to_full": q(total / 3600.0, "h"), "state_of_charge_at_the_end": q(run["end"]["soc"], "1"),
            "charge_taken": q(run["charge"] / 3600.0, "Ah"), "energy_taken_by_the_pack": q(run["cell_energy"] * plant.CELLS / 3600.0, "Wh"),
            "energy_taken_from_the_dc_bus": q(run["cell_energy"] * plant.CELLS / 3600.0 / plant.BATTERY_CONVERTER_EFFICIENCY, "Wh")}


def analyse(current: float = PACK["current"], imbalance: float = 1.0) -> dict:
    positive("current", current)
    positive("imbalance", imbalance)
    if not CUT_OFF <= current <= PACK["current"]:
        raise ValueError(f"current must lie between the cut-off of {CUT_OFF:g} A and the limit of {PACK['current']:g} A, got {current!r}")
    if not 0.1 <= imbalance <= 5.0:
        raise ValueError(f"imbalance must lie between 0.1 Ah and 5 Ah, got {imbalance!r}")
    run = charge(current)
    expected = plant.CELL_MAX - current * (plant.CELL_R0 + plant.CELL_R1)      # the open-circuit voltage at which the limit is reached
    if abs(plant.open_circuit_voltage(min(run["switch"]["soc"], 1.0)) - expected) > 0.01:
        raise ValueError("internal check failed: the constant-current phase does not end where OCV + I (R0 + R1) reaches the limit")
    pack_power = PACK["max_voltage"] * current
    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"current": q(current, "A"), "imbalance": q(imbalance, "Ah"), "start": q(START, "1"),
                   "note": "The battery of plant_design.py; every parameter is assumed."},
        "limits": {"cell_voltage_max": q(plant.CELL_MAX, "V"), "cell_voltage_min": q(plant.CELL_MIN, "V"),
                   "pack_voltage_max": q(PACK["max_voltage"], "V"), "pack_voltage_min": q(PACK["min_voltage"], "V"),
                   "current": q(PACK["current"], "A"), "state_of_charge_window": [q(x, "1") for x in plant.SOC_WINDOW],
                   "cut_off_current": q(CUT_OFF, "A"), "cells": plant.CELLS, "capacity": q(plant.CELL_CAPACITY, "Ah")},
        "charge": {**summary(current),
                   "open_circuit_voltage_at_the_switch": q(expected, "V"), "voltage_above_open_circuit": q(current * (plant.CELL_R0 + plant.CELL_R1), "V"),
                   "trace": [{"time": q(t / 3600.0, "h"), "state_of_charge": q(s, "1"), "current": q(i, "A"), "cell_voltage": q(u, "V")}
                             for t, s, i, u in run["trace"][::max(len(run["trace"]) // 150, 1)] + [run["trace"][-1]]]},
        "against_current": [summary(value) for value in CURRENTS],
        "balancing": {"cell_ahead_by": q(imbalance, "Ah"), "share_of_the_capacity": q(imbalance / plant.CELL_CAPACITY, "1"),
                      "balancing_current": q(plant.BALANCING_CURRENT, "A"), "time": q(imbalance / plant.BALANCING_CURRENT, "h"),
                      "heat_in_the_resistor": q(plant.BALANCING_CURRENT * plant.CELL_MAX, "W"),
                      "energy_unused_without_balancing": q(imbalance / plant.CELL_CAPACITY * PACK["energy"], "Wh")},
        "converter": {"efficiency": q(plant.BATTERY_CONVERTER_EFFICIENCY, "1"), "dc_bus": q(plant.DC_BUS, "V"),
                      "pack_power_at_the_switch": q(pack_power, "W"),
                      "bus_current_at_the_switch": q(pack_power / plant.BATTERY_CONVERTER_EFFICIENCY / plant.DC_BUS, "A"),
                      "voltage_ratio_at_the_switch": q(PACK["max_voltage"] / plant.DC_BUS, "1")},
        "assumptions": ["Every parameter is representative and assumed; the open-circuit voltage is a typical shape in straight pieces.",
                        "All cells alike, constant temperature, no ageing; of the charge that enters, the coulombic efficiency is stored.",
                        "The converter efficiency is a constant."],
        "limitations": ["A calculation on an assumed battery, not a measurement.",
                        "Limits of temperature, which a management system also watches, are named in the lesson and not modelled here."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--current", type=float, default=PACK["current"], help="charging current in A (default: %(default)s)")
    parser.add_argument("--imbalance", type=float, default=1.0, help="charge by which one cell is ahead, in Ah (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.current, args.imbalance)


if __name__ == "__main__":
    core.run_cli(main)
