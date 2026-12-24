"""Lab 1 - The ideal switch and the devices that approximate it.

Purpose
    State what a switch position of a converter must do - which current directions it carries
    while on and which voltage polarities it blocks while off - and find the device
    arrangements that can do it. Then compare how two of them conduct: a MOSFET, which is a
    resistance, and an IGBT, which has a knee voltage.

Inputs (SI units)
    --cell          the switch position to analyse (default: inverter-leg); one of
                    buck-switch, buck-rectifier, inverter-leg, current-source-leg, ac-switch
    --current       current at which the on-state voltages are compared, in A (default: the
                    22.68 A peak phase current of the 10 kW example inverter)
    --t-hot         junction temperature of the "hot" column in degC (default 150)

Assumptions
    The on-state of the MOSFET is its on-resistance, that of IGBT and diode a knee voltage in
    series with a slope resistance. Both devices are representative, with assumed figures; they
    describe no product. The class ranges of voltage and frequency are an orientation and not a
    limit of any technology.

Outputs (JSON)
    cells           what each position must carry and block, and the arrangements that fit
    selected_cell   the same for the chosen position
    on_state        voltage drop and loss of MOSFET and IGBT at the given current, cold and hot,
                    and the current at which the two drops are equal
    inverter_position   average conduction loss of one position of the 10 kW inverter
    device_classes  orientation ranges of blocking voltage and switching frequency

Validation performed by the script
    Every position is matched by at least one arrangement; an arrangement that fits also fits
    every position that asks for less; at the crossover current the two drops are equal.

Limits
    A model result, not a measurement. Conduction only: switching follows in lesson 3.

Reproduce
    python labs/power-electronics/device_quadrants.py
    python labs/power-electronics/device_quadrants.py --cell buck-rectifier
    python labs/power-electronics/device_quadrants.py --current 60
"""
from __future__ import annotations

import argparse
import math

import device_core as dev
import inverter_core as core

MODEL = "device-quadrants-v1"
# A position is described by the current directions it carries while on and the voltage polarities
# it blocks while off. Positive current flows in the reference direction of the position, positive
# voltage is the one that would drive that current.
ARRANGEMENTS = {
    "diode": {"carries": {"-"}, "blocks": {"+"}, "controlled": False,
              "note": "conducts when the circuit forces current through it; no gate"},
    "transistor": {"carries": {"+"}, "blocks": {"+"}, "controlled": True,
                   "note": "an IGBT without diode, or a MOSFET whose reverse conduction is not used"},
    "transistor with anti-parallel diode": {"carries": {"+", "-"}, "blocks": {"+"}, "controlled": True,
                                            "note": "a MOSFET with its body diode, or an IGBT with a diode beside it"},
    "transistor in series with a diode": {"carries": {"+"}, "blocks": {"+", "-"}, "controlled": True,
                                          "note": "also a reverse-blocking IGBT or a thyristor"},
    "two transistors back to back": {"carries": {"+", "-"}, "blocks": {"+", "-"}, "controlled": True,
                                     "note": "each with its diode, in anti-series"},
}
CELLS = {
    "buck-switch": {"carries": {"+"}, "blocks": {"+"}, "controlled": True,
                    "where": "the switch of a buck or boost converter"},
    "buck-rectifier": {"carries": {"-"}, "blocks": {"+"}, "controlled": False,
                       "where": "the freewheeling position of a buck converter"},
    "inverter-leg": {"carries": {"+", "-"}, "blocks": {"+"}, "controlled": True,
                     "where": "each position of a voltage-source inverter leg"},
    "current-source-leg": {"carries": {"+"}, "blocks": {"+", "-"}, "controlled": True,
                           "where": "each position of a current-source converter"},
    "ac-switch": {"carries": {"+", "-"}, "blocks": {"+", "-"}, "controlled": True,
                  "where": "a switch between two AC nodes, as in a matrix converter"},
}
# Orientation only: where commercial devices of each class are mostly found.
DEVICE_CLASSES = [
    {"class": "silicon MOSFET", "voltage": (20.0, 900.0), "frequency": (20e3, 1e6)},
    {"class": "silicon IGBT", "voltage": (600.0, 6500.0), "frequency": (1e3, 30e3)},
    {"class": "silicon-carbide MOSFET", "voltage": (650.0, 3300.0), "frequency": (10e3, 300e3)},
    {"class": "gallium-nitride transistor", "voltage": (40.0, 650.0), "frequency": (100e3, 5e6)},
]


def fits(arrangement: dict, cell: dict) -> bool:
    return cell["carries"] <= arrangement["carries"] and cell["blocks"] <= arrangement["blocks"] and (
        arrangement["controlled"] or not cell["controlled"])


def quadrants(part: dict) -> int:
    return len(part["carries"]) * len(part["blocks"])


def describe(name: str, cell: dict) -> dict:
    matching = [key for key, value in ARRANGEMENTS.items() if fits(value, cell)]
    if not matching:
        raise ValueError(f"internal check failed: nothing fits the position {name}")
    return {
        "where": cell["where"],
        "carries_current": sorted(cell["carries"]), "blocks_voltage": sorted(cell["blocks"]),
        "must_be_controlled": cell["controlled"], "quadrants": quadrants(cell),
        "smallest_arrangement": min(matching, key=lambda key: (quadrants(ARRANGEMENTS[key]), ARRANGEMENTS[key]["controlled"])),
        "arrangements_that_fit": matching,
    }


def on_state(current: float, t_hot: float) -> dict:
    mosfet, igbt = dev.MOSFET, dev.IGBT
    rows = {}
    for label, t_j in (("cold_25C", 25.0), ("hot", t_hot)):
        r_on = mosfet.r_on(t_j)
        crossover = igbt.v_ce0 / (r_on - igbt.r_ce) if r_on > igbt.r_ce else math.inf
        if math.isfinite(crossover) and abs(crossover * r_on - igbt.drop(crossover)) > 1e-9:
            raise ValueError("internal check failed: the drops differ at the crossover current")
        rows[label] = {
            "junction_temperature": dev.q(t_j, "degC"),
            "mosfet_on_resistance": dev.q(r_on, "Ohm"),
            "mosfet_drop": dev.q(current * r_on, "V"),
            "mosfet_loss": dev.q(current * current * r_on, "W"),
            "igbt_drop": dev.q(igbt.drop(current), "V"),
            "igbt_loss": dev.q(current * igbt.drop(current), "W"),
            "crossover_current": dev.q(crossover, "A") if math.isfinite(crossover) else None,
        }
    return rows


def inverter_position(t_hot: float) -> dict:
    """Average conduction loss of one position of the 10 kW inverter, from the closed forms of inverter_core."""
    op = dev.INVERTER
    closed = core.closed_form_currents(op.current_peak, op.modulation_index, op.bridge_displacement_factor)
    position_rms = op.current_peak / 2.0
    igbt = dev.IGBT
    igbt_loss = igbt.v_ce0 * closed["forward_avg"] + igbt.r_ce * closed["forward_rms"] ** 2
    diode_loss = igbt.diode_v0 * closed["reverse_avg"] + igbt.diode_r * closed["reverse_rms"] ** 2
    return {
        "position_current_rms": dev.q(position_rms, "A"),
        "mosfet_loss_25C": dev.q(dev.MOSFET.r_on(25.0) * position_rms ** 2, "W"),
        "mosfet_loss_hot": dev.q(dev.MOSFET.r_on(t_hot) * position_rms ** 2, "W"),
        "igbt_loss": dev.q(igbt_loss, "W"), "diode_loss": dev.q(diode_loss, "W"),
        "igbt_with_diode_loss": dev.q(igbt_loss + diode_loss, "W"),
        "note": "MOSFET gated on for both current directions; phase-current ripple neglected.",
    }


def analyse(cell: str = "inverter-leg", current: float = dev.I_LOAD, t_hot: float = dev.T_HOT) -> dict:
    if cell not in CELLS:
        raise ValueError(f"cell must be one of {', '.join(CELLS)}")
    current = dev.positive("current", current)
    t_hot = dev.finite("t_hot", t_hot)
    if not 25.0 <= t_hot <= dev.MOSFET.t_j_max:
        raise ValueError(f"t_hot must lie between 25 and {dev.MOSFET.t_j_max:.0f} degC")
    cells = {name: describe(name, value) for name, value in CELLS.items()}
    for name, value in CELLS.items():  # an arrangement that fits a position also fits one that asks for less
        for other in CELLS.values():
            if other["carries"] <= value["carries"] and other["blocks"] <= value["blocks"]:
                for key in cells[name]["arrangements_that_fit"]:
                    if ARRANGEMENTS[key]["controlled"] and not fits(ARRANGEMENTS[key], other):
                        raise ValueError("internal check failed: arrangement table is inconsistent")
    op = dev.INVERTER
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"cell": cell, "current": dev.q(current, "A"), "hot_junction_temperature": dev.q(t_hot, "degC")},
        "arrangements": {name: {"carries_current": sorted(a["carries"]), "blocks_voltage": sorted(a["blocks"]),
                                "controlled": a["controlled"], "quadrants": quadrants(a), "note": a["note"]}
                         for name, a in ARRANGEMENTS.items()},
        "cells": cells,
        "selected_cell": cells[cell],
        "inverter_position_requirement": {
            "current_peak": dev.q(op.current_peak, "A"), "blocking_voltage": dev.q(op.v_dc, "V"),
            "voltage_utilisation_of_1200V_device": dev.q(op.v_dc / dev.MOSFET.v_rated, "1"),
        },
        "on_state": on_state(current, t_hot),
        "inverter_position": inverter_position(t_hot),
        "device_classes": [{"class": row["class"], "blocking_voltage_range": dev.q(list(row["voltage"]), "V"),
                            "switching_frequency_range": dev.q(list(row["frequency"]), "Hz")} for row in DEVICE_CLASSES],
        "assumptions": [
            "MOSFET on-state: on-resistance, rising with temperature. IGBT and diode: knee voltage plus slope resistance, taken as constant with temperature.",
            dev.DEVICE_NOTE,
            "Class ranges are an orientation to where commercial devices are mostly found, not limits.",
        ],
        "limitations": ["Conduction only; no switching loss. " + dev.COMMON_LIMITATIONS[0]],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cell", default="inverter-leg", choices=sorted(CELLS), help="switch position (default: %(default)s)")
    parser.add_argument("--current", type=float, default=dev.I_LOAD, help="current of the on-state comparison in A (default: 22.68)")
    parser.add_argument("--t-hot", type=float, default=dev.T_HOT, help="hot junction temperature in degC (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.cell, args.current, args.t_hot)


if __name__ == "__main__":
    dev.run_cli(main)
