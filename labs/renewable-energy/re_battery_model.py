#!/usr/bin/env python3
"""The battery of the course plant as a circuit: open-circuit voltage, series resistance, one RC pair, and the
state of charge.

Purpose
-------
Describe the pack by the equivalent circuit of its cell: compute the terminal voltage through a current pulse and
read the three parameters back from it, the heat and the efficiency at a current, the voltage against state of
charge, and how well the state of charge can be known from counted charge and from the voltage at rest.

Inputs
------
    --soc      state of charge at which the pulse is applied, 0.05 ... 0.95 (default: the 0.5 of the design's start)
    --current  A  discharge current of the pulse, 1 ... 25 (default: the 25 A of the design)

The cells and the pack are those of plant_design.py. This lab restates none of their parameters.

Model
-----
    v      = OCV(s) - i R0 - v1                    terminal voltage of a cell, i positive when it discharges
    tau dv1/dt = i R1 - v1                         the RC pair, tau = R1 C1
    ds/dt  = -i / Q                                state of charge by counted charge (discharge)
    heat   = i^2 (R0 + R1)                         in steady state
    pulse  a current step of four time constants, then four time constants of rest

    counting   an offset di of the current sensor shifts the counted state of charge by di t / Q
    at rest    v = OCV(s), so s = OCV^-1(v); an error dv of the voltage is an error dv / (dOCV/ds) of s
               (the offset and the voltage error are the assumed ones of the design)

Assumptions
-----------
All parameters are representative and assumed; the open-circuit voltage against state of charge is a shape typical
of its kind with assumed numbers, in straight pieces. The parameters do not depend on current, temperature, state
of charge or age, and there is no hysteresis.

Outputs
-------
JSON: the pack at rest; the pulse with its instant and its slow voltage step and the parameters read back from it;
heat and efficiency at the current and against current; open-circuit and terminal voltage against state of charge;
the drift of counted charge per ampere of offset and the error of the state of charge per millivolt, piece by piece.

Validation
----------
The simulated pulse agrees with the closed form of the RC pair; the parameters read back are those put in; the
heat is the current times the voltage lost.

    python labs/renewable-energy/re_battery_model.py
    python labs/renewable-energy/re_battery_model.py --soc 0.9
    python labs/renewable-energy/re_battery_model.py --current 10

Standard library only. A calculation on an assumed battery, not a measurement.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import inverter_core as core  # noqa: E402

q, positive = core.q, core.positive
MODEL = "aipe-academy-battery-model-1"
PACK = plant.battery()
N = plant.CELLS
SOCS = tuple(round(0.1 * k, 1) for k in range(11))           # the steps of the interactive figure
CURRENTS = (5.0, 10.0, 15.0, 20.0, 25.0)                     # A
PULSE = 4.0 * plant.CELL_TAU                                 # s of current, followed by as long a rest
DT = 0.5                                                     # s
R_TOTAL = plant.CELL_R0 + plant.CELL_R1                      # Ohm per cell, in steady state


def pulse(soc: float, current: float) -> list[tuple[float, float, float]]:
    """(time in s, pack voltage in V, state of charge) through a discharge pulse and the rest after it."""
    capacity = plant.CELL_CAPACITY * 3600.0
    s, v1, rows = soc, 0.0, [(-10.0, N * plant.open_circuit_voltage(soc), soc)]
    steps = round(2.0 * PULSE / DT)
    for k in range(steps + 1):
        time = k * DT
        amps = current if time < PULSE else 0.0
        rows.append((time, N * (plant.open_circuit_voltage(s) - amps * plant.CELL_R0 - v1), s))
        v1 += (amps * plant.CELL_R1 - v1) * (1.0 - math.exp(-DT / plant.CELL_TAU))      # exact for a current held over the step
        s -= amps * DT / capacity
    return rows


def read_back(rows: list[tuple[float, float, float]], current: float) -> dict:
    """The three parameters as a reader takes them from the pulse: the instant step, the slow step, the time to 63 % of it."""
    rest = rows[0][1]
    first = next(row for row in rows if row[0] == 0.0)
    end_of_pulse = next(row for row in rows if abs(row[0] - (PULSE - DT)) < 1e-9)
    last = rows[-1]
    r0 = (rest - first[1]) / current
    # After the rest the RC pair is empty again: what is still missing against the start is the open-circuit voltage of the charge taken.
    moved = rest - last[1]
    slow = (first[1] - end_of_pulse[1]) - moved
    target = first[1] - (1.0 - math.exp(-1.0)) * (first[1] - end_of_pulse[1])
    tau = next(row[0] for row in rows if row[0] > 0.0 and row[1] <= target)
    return {"r0": q(r0, "Ohm"), "r1": q(slow / current / (1.0 - math.exp(-PULSE / plant.CELL_TAU)), "Ohm"), "tau": q(tau, "s"),
            "open_circuit_voltage_moved_by_the_charge_taken": q(moved, "V")}


def at_current(soc: float, current: float) -> dict:
    """Steady state at a current: voltages of the pack, heat and efficiency, for discharge and for charge."""
    ocv = N * plant.open_circuit_voltage(soc)
    drop = N * current * R_TOTAL
    return {"current": q(current, "A"), "open_circuit_voltage": q(ocv, "V"), "voltage_lost": q(drop, "V"),
            "voltage_on_discharge": q(ocv - drop, "V"), "voltage_on_charge": q(ocv + drop, "V"), "heat": q(drop * current, "W"),
            "power_on_discharge": q((ocv - drop) * current, "W"), "efficiency_on_discharge": q((ocv - drop) / ocv, "1"),
            "efficiency_on_charge": q(ocv / (ocv + drop), "1"),
            "within_the_voltage_limits_on_charge": ocv + drop <= PACK["max_voltage"] + 1e-9,
            "within_the_voltage_limits_on_discharge": ocv - drop >= PACK["min_voltage"] - 1e-9}


def pieces() -> list[dict]:
    """The straight pieces of the open-circuit voltage: slope, and the error of state of charge for one millivolt."""
    rows = []
    for (s0, v0), (s1, v1) in zip(plant.OCV_CURVE, plant.OCV_CURVE[1:]):
        slope = (v1 - v0) / (s1 - s0)                         # V per unit of state of charge, per cell
        rows.append({"from": q(s0, "1"), "to": q(s1, "1"), "slope": q(slope / 100.0, "V/%"), "state_of_charge_per_millivolt": q(1e-3 / slope, "1/mV"),
                     "error_for_the_voltage_error_of_the_design": q(plant.CELL_VOLTAGE_ERROR / slope, "1")})
    return rows


def analyse(soc: float = plant.SOC_START, current: float = PACK["current"]) -> dict:
    positive("soc", soc)
    positive("current", current)
    if not 0.05 <= soc <= 0.95:
        raise ValueError(f"soc must lie between 0.05 and 0.95, got {soc!r}")
    if not 1.0 <= current <= PACK["current"]:
        raise ValueError(f"current must lie between 1 A and the limit of {PACK['current']:g} A, got {current!r}")
    rows = pulse(soc, current)
    back = read_back(rows, current)
    if abs(back["r0"]["value"] / PACK["r0"] - 1.0) > 1e-6 or abs(back["r1"]["value"] / PACK["r1"] - 1.0) > 0.02:
        raise ValueError("internal check failed: the parameters read back from the pulse are not those of the design")
    steady = at_current(soc, current)
    slow = N * current * plant.CELL_R1
    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"soc": q(soc, "1"), "current": q(current, "A"), "pulse": q(PULSE, "s"),
                   "note": "The battery of plant_design.py; every parameter is assumed."},
        "pack": {"cells": N, "capacity": q(plant.CELL_CAPACITY, "Ah"), "r0": q(PACK["r0"], "Ohm"), "r1": q(PACK["r1"], "Ohm"), "c1": q(PACK["c1"], "F"),
                 "tau": q(plant.CELL_TAU, "s"), "cell_r0": q(plant.CELL_R0, "Ohm"), "cell_r1": q(plant.CELL_R1, "Ohm"),
                 "open_circuit_voltage": q(N * plant.open_circuit_voltage(soc), "V"), "cell_open_circuit_voltage": q(plant.open_circuit_voltage(soc), "V")},
        "pulse": {"instant_step": q(N * current * plant.CELL_R0, "V"), "slow_step": q(slow, "V"),
                  "slow_step_after_one_time_constant": q(slow * (1.0 - math.exp(-1.0)), "V"),
                  "slow_step_after_two_time_constants": q(slow * (1.0 - math.exp(-2.0)), "V"),
                  "share_after_two_time_constants": q(1.0 - math.exp(-2.0), "1"),
                  "charge_taken": q(current * PULSE / 3600.0, "Ah"), "read_back": back,
                  "trace": [{"time": q(t, "s"), "voltage": q(u, "V")} for t, u, _ in [rows[0], (0.0, rows[0][1], soc)] + rows[1::4] + [rows[-1]]]},
        "at_the_current": steady,
        "against_current": [at_current(soc, value) for value in CURRENTS],
        "against_state_of_charge": [{"state_of_charge": q(s, "1"), **{name: value for name, value in at_current(s, current).items() if name != "current"}} for s in SOCS],
        "state_of_charge": {"drift_per_ampere_of_offset": q(1.0 / plant.CELL_CAPACITY, "1/h"),
                            "drift_per_ampere_of_offset_in_a_day": q(24.0 / plant.CELL_CAPACITY, "1"),
                            "current_sensor_offset": q(plant.CURRENT_SENSOR_OFFSET, "A"), "cell_voltage_error": q(plant.CELL_VOLTAGE_ERROR, "V"),
                            "drift_in_an_hour": q(plant.CURRENT_SENSOR_OFFSET / plant.CELL_CAPACITY, "1"),
                            "drift_in_a_day": q(24.0 * plant.CURRENT_SENSOR_OFFSET / plant.CELL_CAPACITY, "1"),
                            "pieces_of_the_open_circuit_voltage": pieces()},
        "assumptions": ["Every parameter is representative and assumed; the open-circuit voltage is a typical shape in straight pieces.",
                        "The parameters do not depend on current, temperature, state of charge or age; no hysteresis.",
                        "All cells of the pack are alike."],
        "limitations": ["A calculation on an assumed battery, not a measurement.",
                        "One RC pair stands for processes with many time constants; a real cell goes on relaxing for minutes to hours."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--soc", type=float, default=plant.SOC_START, help="state of charge at the pulse, 0.05 to 0.95 (default: %(default)s)")
    parser.add_argument("--current", type=float, default=PACK["current"], help="discharge current of the pulse in A (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.soc, args.current)


if __name__ == "__main__":
    core.run_cli(main)
