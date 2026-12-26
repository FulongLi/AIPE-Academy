"""Lab - The course network in per unit: from the single-line diagram to one impedance diagram.

Purpose
    Take the course network of labs/power-systems/network_design.py as its single-line diagram gives it (a grid by
    its fault level, a transformer by its rating and its per-cent impedance, two cables in ohms per kilometre, a
    generator set by reactances on its own rating) and bring every element to one base of 100 kVA. The result is one
    impedance diagram without a transformer in it, and the impedance between the source and each bus. The lab also
    shows what the choice of the grid's fault level does to that impedance, and what a tap away from the nominal ratio
    leaves in the diagram.

Inputs (SI units)
    --grid-fault-level   three-phase short-circuit power of the grid behind bus 1 in VA (default: the design's 20e6)
    --tap                tap position of T1, -2 to 2 (default 0, the nominal ratio)
    --no-sweep           skip the rows against the fault level

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value and none describes a
    real site. Balanced three-phase steady state, one phase of the star equivalent. The grid is a source behind a pure
    reactance. Generator set off in the path from the source to a bus; its reactances are converted for later use.

Outputs (JSON)
    base            base power, and base voltage, impedance and current at each of the two voltage levels
    elements        every element as given and on the common base
    two_sides       the transformer impedance in ohms seen from each side
    paths           impedance from the source to each bus, per unit and in ohms at the bus
    to_load         the parts of the impedance from the source to bus 3: grid, transformer, cable
    tap             what the tap leaves in the diagram: an ideal ratio, and the no-load voltage of bus 2
    against_fault_level   the rows of the interactive figure

Validation performed by the script
    The per-unit impedance of the transformer is the same from either side; the ohmic values differ by the square of
    the voltage ratio. Every conversion is done twice, by the base impedance and by the change-of-base rule. The
    impedances to the buses equal those of network_design.thevenin at the design's fault level. The lab raises an
    error if one of these fails.

Limits
    An impedance diagram in per unit, positive sequence only; no magnetising branch, no cable capacitance. It says
    nothing yet about currents and voltages under load. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_per_unit.py
    python labs/power-systems/ps_per_unit.py --grid-fault-level 5e6
    python labs/power-systems/ps_per_unit.py --tap -1 --no-sweep
"""
from __future__ import annotations

import argparse
import math

import network_design as nd
from ps_network import finite, header, q, require, run_cli

MODEL = "aipe-academy-ps-per-unit-1"
FAULT_LEVELS = (5e6, 10e6, 20e6, 30e6, 50e6, 70e6, 100e6)   # VA: the steps of the interactive figure
ASSUMED = list(nd.ASSUMED)
LIMITATIONS = [
    "Positive-sequence impedance diagram in per unit; the magnetising branch of T1 and the capacitance of the cables are left out.",
    "The generator set is off in the paths from the source to the buses.",
    "A model result, not a measurement.",
]


def change_base(value: float, own_power: float, own_voltage: float, voltage: float) -> float:
    """A per-unit impedance given on a rating, on the common base: times the ratio of the powers and the square of the voltages."""
    return value * (nd.S_BASE / own_power) * (own_voltage / voltage) ** 2


def path(bus: int, grid: complex) -> dict:
    """The parts of the impedance from the source to a bus."""
    parts = {"grid": grid}
    if bus >= 2:
        parts["transformer"] = nd.transformer_impedance()
    if bus == 3:
        parts["cable"] = nd.cable_impedance(nd.CABLE_A_LENGTH)
    if bus == 4:
        parts["cable"] = nd.cable_impedance(nd.CABLE_B_LENGTH)
    return parts


def to_load(fault_level: float) -> dict:
    """The impedance from the source to bus 3 and the share of each element in it, for a fault level of the grid."""
    grid = complex(0.0, nd.S_BASE / fault_level)
    parts = path(3, grid)
    total = sum(parts.values())
    return {
        "fault_level": q(fault_level, "VA"),
        "grid_x": q(grid.imag, "pu"),
        "r": q(total.real, "pu"), "x": q(total.imag, "pu"), "magnitude": q(abs(total), "pu"),
        "parts": {name: {"r": q(z.real, "pu"), "x": q(z.imag, "pu")} for name, z in parts.items()},
        "share_of_x": {name: q(z.imag / total.imag, "1") for name, z in parts.items()},
        "share_of_r": {name: q(z.real / total.real, "1") for name, z in parts.items()},
        "grid_share_of_magnitude": q(1.0 - abs(total - grid) / abs(total), "1"),
        "fault_level_at_bus": q(nd.S_BASE / abs(total), "VA"),
    }


def analyse(grid_fault_level: float = nd.GRID_FAULT_LEVEL, tap: int = 0, sweep: bool = True) -> dict:
    finite("the fault level of the grid", grid_fault_level, positive=True)
    require(grid_fault_level >= nd.T1_RATING, "the fault level of the grid must be at least the rating of T1 (100 kVA)")
    require(tap in nd.T1_TAPS, f"the tap position must be one of {', '.join(str(t) for t in nd.T1_TAPS)}")
    zb_hv, zb_lv = nd.z_base(nd.V_BASE_HV), nd.z_base(nd.V_BASE_LV)
    grid = complex(0.0, nd.S_BASE / grid_fault_level)
    zt = nd.transformer_impedance()
    cable_a, cable_b = nd.cable_ohms(nd.CABLE_A_LENGTH), nd.cable_ohms(nd.CABLE_B_LENGTH)

    elements = {
        "grid": {"given": {"fault_level": q(grid_fault_level, "VA")}, "x": q(grid.imag, "pu"), "x_ohm_at_11kv": q(grid.imag * zb_hv, "Ohm")},
        "transformer": {"given": {"rating": q(nd.T1_RATING, "VA"), "impedance": q(nd.T1_IMPEDANCE, "pu"), "resistance": q(nd.T1_RESISTANCE, "pu")},
                        "r": q(zt.real, "pu"), "x": q(zt.imag, "pu"), "magnitude": q(abs(zt), "pu")},
        "cable_a": {"given": {"length": q(nd.CABLE_A_LENGTH, "m"), "r": q(cable_a.real, "Ohm"), "x": q(cable_a.imag, "Ohm")},
                    "r": q(cable_a.real / zb_lv, "pu"), "x": q(cable_a.imag / zb_lv, "pu")},
        "cable_b": {"given": {"length": q(nd.CABLE_B_LENGTH, "m"), "r": q(cable_b.real, "Ohm"), "x": q(cable_b.imag, "Ohm")},
                    "r": q(cable_b.real / zb_lv, "pu"), "x": q(cable_b.imag / zb_lv, "pu")},
        "generator": {"given": {"rating": q(nd.G_RATING, "VA"), "xd": q(nd.G_XD, "pu"), "xd_transient": q(nd.G_XD_TRANSIENT, "pu"),
                                "xd_subtransient": q(nd.G_XD_SUBTRANSIENT, "pu")},
                      "xd": q(change_base(nd.G_XD, nd.G_RATING, nd.V_BASE_LV, nd.V_BASE_LV), "pu"),
                      "xd_transient": q(change_base(nd.G_XD_TRANSIENT, nd.G_RATING, nd.V_BASE_LV, nd.V_BASE_LV), "pu"),
                      "xd_subtransient": q(change_base(nd.G_XD_SUBTRANSIENT, nd.G_RATING, nd.V_BASE_LV, nd.V_BASE_LV), "pu"),
                      "xd_transient_ohm": q(nd.G_XD_TRANSIENT * nd.V_BASE_LV ** 2 / nd.G_RATING, "Ohm")},
        "load": {"given": {"power": q(nd.LOAD_POWER, "W"), "power_factor": q(nd.LOAD_POWER_FACTOR, "1")},
                 "p": q(nd.load().real, "pu"), "q": q(nd.load().imag, "pu")},
        "converter": {"given": {"power": q(nd.CONVERTER_POWER, "W")}, "p": q(nd.CONVERTER_POWER / nd.S_BASE, "pu")},
    }

    paths = {}
    for bus in nd.BUSES:
        total = sum(path(bus, grid).values())
        zb = zb_hv if bus == 1 else zb_lv
        paths[str(bus)] = {"r": q(total.real, "pu"), "x": q(total.imag, "pu"), "magnitude": q(abs(total), "pu"),
                           "magnitude_ohm": q(abs(total) * zb, "Ohm"), "x_over_r": q(total.imag / total.real if total.real else 0.0, "1"),
                           "resistive": total.real > total.imag}

    ratio = 1.0 + tap * nd.T1_TAP_STEP
    result = {
        **header(MODEL, "analytical-example", ASSUMED, LIMITATIONS),
        "inputs": {"grid_fault_level": q(grid_fault_level, "VA"), "tap": tap},
        "base": {"power": q(nd.S_BASE, "VA"),
                 "hv": {"voltage": q(nd.V_BASE_HV, "V"), "impedance": q(zb_hv, "Ohm"), "current": q(nd.i_base(nd.V_BASE_HV), "A")},
                 "lv": {"voltage": q(nd.V_BASE_LV, "V"), "impedance": q(zb_lv, "Ohm"), "current": q(nd.i_base(nd.V_BASE_LV), "A")},
                 "impedance_ratio": q(zb_hv / zb_lv, "1"), "voltage_ratio": q(nd.V_BASE_HV / nd.V_BASE_LV, "1")},
        "elements": elements,
        "two_sides": {"per_unit": q(abs(zt), "pu"), "ohm_at_11kv": q(abs(zt) * zb_hv, "Ohm"), "ohm_at_400v": q(abs(zt) * zb_lv, "Ohm")},
        "paths": paths,
        "to_load": to_load(grid_fault_level),
        "tap": {"position": tap, "ratio": q(ratio, "pu"), "no_load_voltage_bus_2": q(1.0 / ratio, "pu"),
                "positions": [{"position": t, "ratio": q(1.0 + t * nd.T1_TAP_STEP, "pu"), "no_load_voltage_bus_2": q(1.0 / (1.0 + t * nd.T1_TAP_STEP), "pu")}
                              for t in nd.T1_TAPS],
                "what_stays": "an ideal transformer of that ratio in series with the transformer impedance; at the nominal ratio it is 1 and vanishes"},
    }
    if sweep:
        result["against_fault_level"] = [to_load(level) for level in FAULT_LEVELS]

    # ---- validation
    checks = {
        "per_unit_equal_from_both_sides": math.isclose(result["two_sides"]["ohm_at_11kv"]["value"] / zb_hv, result["two_sides"]["ohm_at_400v"]["value"] / zb_lv, rel_tol=1e-12),
        "ohms_differ_by_ratio_squared": math.isclose(result["two_sides"]["ohm_at_11kv"]["value"] / result["two_sides"]["ohm_at_400v"]["value"],
                                                     (nd.V_BASE_HV / nd.V_BASE_LV) ** 2, rel_tol=1e-12),
        "change_of_base_equals_base_impedance": math.isclose(elements["generator"]["xd_transient"]["value"],
                                                             elements["generator"]["xd_transient_ohm"]["value"] / zb_lv, rel_tol=1e-12),
        "generator_equals_design": math.isclose(elements["generator"]["xd_subtransient"]["value"], nd.generator_reactance(nd.G_XD_SUBTRANSIENT), rel_tol=1e-12),
    }
    if grid_fault_level == nd.GRID_FAULT_LEVEL:
        checks["paths_equal_design"] = all(abs(complex(paths[str(bus)]["r"]["value"], paths[str(bus)]["x"]["value"]) - nd.thevenin(bus)) < 1e-12 for bus in nd.BUSES)
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")
    result["checks"] = checks
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--grid-fault-level", type=float, default=nd.GRID_FAULT_LEVEL, help="fault level of the grid in VA (default: %(default)s)")
    parser.add_argument("--tap", type=int, default=0, help="tap position of T1 (default: %(default)s)")
    parser.add_argument("--no-sweep", action="store_true", help="skip the rows against the fault level")
    args = parser.parse_args()
    return analyse(args.grid_fault_level, args.tap, sweep=not args.no_sweep)


if __name__ == "__main__":
    run_cli(main)
