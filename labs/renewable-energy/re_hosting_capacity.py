#!/usr/bin/env python3
"""Voltage rise and hosting capacity: what generation at bus 4 of the course network does to the voltage there.

Purpose
-------
Compute the voltage at the connection point of the course plant from the power it injects and the impedance between
it and the grid, find how much generation the feeder can take before the voltage leaves its band, see what else
limits it, and compare the two ways of lowering the rise: absorbing reactive power and curtailing active power.

Inputs
------
    --generation  kW  generation connected at bus 4, 0 ... 120 in steps of 12 (default 12; the plant itself has 10)

The network (transformer T1, cable B, the load at bus 3, the voltage band) is that of network_design.py and the
plant that of plant_design.py. This lab restates none of their parameters. The power factor at which reactive power
is absorbed is the rated power factor of the inverter of the course.

Model
-----
    network   bus 1 (slack, 1.0 pu) - T1 - bus 2 - cable B - bus 4 (generation); bus 2 - cable A - bus 3 (load)
    exact     a sweep along the radial network until the voltages stand still; loads and sources are constant power
    estimate  rise = (R P + X Q) / V^2 with R and X from bus 1 to bus 4, P and Q injected, in per unit: r p + x q
    least load   the load at bus 3 is off; full load: it draws its 40 kW
    hosting capacity   the generation at which the voltage at bus 4 reaches the top of the band at the least load

Assumptions
-----------
All parameters are representative and assumed; the band of 5 % is the planning band of this network and no
standard's number. Bus 1 is held at 1.0 pu. Balanced three-phase operation; the capacitance of the cables is
left out.

Outputs
-------
JSON: the impedance from the grid to bus 4; the rise the plant causes; the hosting capacity by voltage and the
thermal limits beside it; the same when reactive power is absorbed; what a larger generation would need (curtailment
or reactive power) and what each costs; the voltage against the generation at the least and at the full load.

Validation
----------
The estimate agrees with the sweep for small powers; the power through T1 is the generation less the load less the
losses; absorbing reactive power lowers the voltage and raises the current.

    python labs/renewable-energy/re_hosting_capacity.py
    python labs/renewable-energy/re_hosting_capacity.py --generation 120

Standard library only. A calculation on an assumed network, not a measurement.
"""
from __future__ import annotations

import argparse
import functools
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "power-systems"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import network_design as net  # noqa: E402
import inverter_core as core  # noqa: E402

q, finite = core.q, core.finite
MODEL = "aipe-academy-hosting-capacity-1"
S = net.S_BASE
Z_T, Z_A, Z_B = net.transformer_impedance(), net.cable_impedance(net.CABLE_A_LENGTH), net.cable_impedance(net.CABLE_B_LENGTH)
Z_PATH = Z_T + Z_B                                         # per unit, from the slack bus to bus 4
BAND = net.VOLTAGE_BAND
POWER_FACTOR = plant.INVERTER.power_factor                 # at which the inverter absorbs reactive power when asked to
STEPS = tuple(12.0e3 * k for k in range(11))               # W: the steps of the interactive figure
PLANT = plant.INVERTER.power                               # W


@functools.lru_cache(maxsize=None)
def solve(generation: float, power_factor: float = 1.0, load_share: float = 0.0) -> dict:
    """The radial network with `generation` W injected at bus 4. With a power factor below one the source absorbs
    reactive power. `load_share` of the load at bus 3 is on. Voltages in per unit, powers in W and var."""
    p = generation / S
    s_gen = complex(p, -p * math.tan(math.acos(power_factor)))        # injected at bus 4
    s_load = net.load() * load_share                                  # drawn at bus 3
    v2 = v3 = v4 = complex(1.0, 0.0)
    for _ in range(200):
        i_b = (s_gen / v4).conjugate()                                # from bus 4 towards bus 2
        i_a = (s_load / v3).conjugate()                               # from bus 2 towards bus 3
        i_t = i_a - i_b                                               # from bus 1 towards bus 2
        new2 = 1.0 - Z_T * i_t
        new3, new4 = new2 - Z_A * i_a, new2 + Z_B * i_b
        change = max(abs(new2 - v2), abs(new3 - v3), abs(new4 - v4))
        v2, v3, v4 = new2, new3, new4
        if change < 1e-13:
            break
    else:
        raise ValueError("the network has no solution for this generation")
    through = (1.0 * i_t.conjugate()) * S                             # P + jQ that bus 1 sends into T1
    losses = (abs(i_t) ** 2 * Z_T.real + abs(i_a) ** 2 * Z_A.real + abs(i_b) ** 2 * Z_B.real) * S
    return {"v2": abs(v2), "v3": abs(v3), "v4": abs(v4), "through_t1": through, "losses": losses,
            "cable_b_current": abs(i_b) * net.i_base(net.V_BASE_LV), "t1_loading": abs(i_t) * S / net.T1_RATING,
            "reactive": s_gen.imag * S, "apparent": abs(s_gen) * S}


def estimate(generation: float, power_factor: float = 1.0) -> float:
    """Rise at bus 4 in per unit by the rule r p + x q."""
    p = generation / S
    return Z_PATH.real * p - Z_PATH.imag * p * math.tan(math.acos(power_factor))


def bisect(function, low: float, high: float) -> float:
    for _ in range(60):
        mid = 0.5 * (low + high)
        low, high = (mid, high) if function(mid) < 0.0 else (low, mid)
    return 0.5 * (low + high)


@functools.lru_cache(maxsize=None)
def hosting(power_factor: float = 1.0) -> dict:
    """The generation in W at which each limit is met at the least load, and the smallest of them."""
    by_voltage = bisect(lambda p: solve(p, power_factor)["v4"] - (1.0 + BAND), 0.0, 400e3)
    by_transformer = bisect(lambda p: solve(p, power_factor)["t1_loading"] - 1.0, 0.0, 400e3)
    by_cable = bisect(lambda p: solve(p, power_factor)["cable_b_current"] - net.CABLE_AMPACITY, 0.0, 400e3)
    limits = {"voltage band": by_voltage, "rating of T1": by_transformer, "ampacity of cable B": by_cable}
    name = min(limits, key=limits.get)
    return {"by_voltage": by_voltage, "by_transformer": by_transformer, "by_cable": by_cable, "capacity": limits[name], "binding": name}


def point(generation: float, power_factor: float = 1.0, load_share: float = 0.0) -> dict:
    s = solve(generation, power_factor, load_share)
    return {"generation": q(generation, "W"), "power_factor": q(power_factor, "1"), "reactive_power_absorbed": q(-s["reactive"], "var"),
            "voltage_at_bus_4": q(s["v4"], "pu"), "rise": q(s["v4"] - 1.0, "pu"), "within_the_band": s["v4"] <= 1.0 + BAND + 1e-12,
            "voltage_at_bus_2": q(s["v2"], "pu"), "power_into_t1_from_the_grid": q(s["through_t1"].real, "W"),
            "flow_is_reversed": s["through_t1"].real < 0.0, "losses": q(s["losses"], "W"),
            "current_in_cable_b": q(s["cable_b_current"], "A"), "loading_of_t1": q(s["t1_loading"], "1")}


def remedies(generation: float) -> dict:
    """For a generation above the hosting capacity: what curtailment and what reactive power bring it back into the band."""
    unity = solve(generation)
    capacity = hosting()["by_voltage"]
    if unity["v4"] <= 1.0 + BAND:
        return {"needed": False}
    needed = bisect(lambda pf: solve(generation, pf)["v4"] - (1.0 + BAND), 0.5, 1.0)   # the voltage falls as the power factor falls
    with_q = solve(generation, needed)
    return {"needed": True, "rise_at_unity": q(unity["v4"] - 1.0, "pu"),
            "curtail": {"to": q(capacity, "W"), "power_given_up": q(generation - capacity, "W"), "share": q(1.0 - capacity / generation, "1")},
            "absorb": {"power_factor": q(needed, "1"), "reactive_power": q(-with_q["reactive"], "var"), "apparent_power": q(with_q["apparent"], "VA"),
                       "losses": q(with_q["losses"], "W"), "losses_at_unity": q(unity["losses"], "W"),
                       "loading_of_t1": q(with_q["t1_loading"], "1"), "t1_is_overloaded": with_q["t1_loading"] > 1.0}}


def analyse(generation: float = STEPS[1]) -> dict:
    finite("generation", generation)
    if not any(abs(generation - step) < 1e-6 for step in STEPS):
        raise ValueError(f"generation must be one of 0 ... {STEPS[-1] / 1e3:g} kW in steps of {STEPS[1] / 1e3:g} kW, got {generation / 1e3!r} kW")
    ohm = net.z_base(net.V_BASE_LV)
    own = solve(PLANT)
    check = solve(PLANT, 1.0, 1.0)
    balance = check["through_t1"].real + PLANT - net.LOAD_POWER - check["losses"]
    if abs(balance) > 1e-6 * net.LOAD_POWER:
        raise ValueError("internal check failed: the active powers of the network do not close")
    unity, absorbing = hosting(), hosting(POWER_FACTOR)
    reverse = bisect(lambda p: -solve(p, 1.0, 1.0)["through_t1"].real, 0.0, 400e3)
    at_capacity, at_capacity_q = solve(unity["by_voltage"]), solve(unity["by_voltage"], POWER_FACTOR)
    return {
        "model": MODEL,
        "validation_status": "numerical-calculation",
        "inputs": {"generation": q(generation, "W"), "note": "The course network of network_design.py and the plant of plant_design.py; every parameter is assumed."},
        "path": {"t1": {"r": q(Z_T.real * ohm, "Ohm"), "x": q(Z_T.imag * ohm, "Ohm")},
                 "cable_b": {"r": q(Z_B.real * ohm, "Ohm"), "x": q(Z_B.imag * ohm, "Ohm"), "length": q(net.CABLE_B_LENGTH, "m")},
                 "total": {"r": q(Z_PATH.real * ohm, "Ohm"), "x": q(Z_PATH.imag * ohm, "Ohm"), "r_pu": q(Z_PATH.real, "pu"), "x_pu": q(Z_PATH.imag, "pu"),
                           "x_over_r": q(Z_PATH.imag / Z_PATH.real, "1")},
                 "base": {"power": q(S, "VA"), "voltage": q(net.V_BASE_LV, "V")}},
        "plant": {"power": q(PLANT, "W"), "rise": q(own["v4"] - 1.0, "pu"), "rise_by_the_estimate": q(estimate(PLANT), "pu"),
                  "rise_in_volts": q((own["v4"] - 1.0) * net.V_BASE_LV, "V"),
                  "rise_with_the_load_on": q(check["v4"] - 1.0, "pu"), "voltage_at_bus_4_with_the_load_on": q(check["v4"], "pu")},
        "band": q(BAND, "pu"),
        "hosting_capacity": {"by_voltage": q(unity["by_voltage"], "W"), "by_the_estimate": q(BAND / Z_PATH.real * S, "W"),
                             "by_the_rating_of_t1": q(unity["by_transformer"], "W"), "rating_of_t1": q(net.T1_RATING, "VA"),
                             "by_the_ampacity_of_cable_b": q(unity["by_cable"], "W"), "capacity": q(unity["capacity"], "W"), "binding": unity["binding"],
                             "multiple_of_the_plant": q(unity["capacity"] / PLANT, "1")},
        "absorbing_reactive_power": {"power_factor": q(POWER_FACTOR, "1"),
                                     "rise_of_the_plant": q(solve(PLANT, POWER_FACTOR)["v4"] - 1.0, "pu"),
                                     "at_the_capacity_by_voltage": {"generation": q(unity["by_voltage"], "W"), "rise_at_unity": q(at_capacity["v4"] - 1.0, "pu"),
                                                                    "rise": q(at_capacity_q["v4"] - 1.0, "pu"),
                                                                    "reactive_power": q(-at_capacity_q["reactive"], "var"),
                                                                    "losses_at_unity": q(at_capacity["losses"], "W"), "losses": q(at_capacity_q["losses"], "W"),
                                                                    "loading_of_t1": q(at_capacity_q["t1_loading"], "1")},
                                     "hosting_capacity": {"by_voltage": q(absorbing["by_voltage"], "W"), "by_the_rating_of_t1": q(absorbing["by_transformer"], "W"),
                                                          "by_the_ampacity_of_cable_b": q(absorbing["by_cable"], "W"),
                                                          "capacity": q(absorbing["capacity"], "W"), "binding": absorbing["binding"]}},
        "beyond_the_capacity": {"generation": q(STEPS[-1], "W"), **remedies(STEPS[-1])},
        "reverse_flow": {"load": q(net.LOAD_POWER, "W"), "generation_at_which_t1_reverses": q(reverse, "W"),
                         "at_the_capacity_with_the_load_on": point(unity["by_voltage"], 1.0, 1.0)},
        "at_the_generation": {"least_load": point(generation), "full_load": point(generation, 1.0, 1.0), "absorbing": point(generation, POWER_FACTOR)},
        "against_generation": [{"least_load": point(g), "full_load": point(g, 1.0, 1.0), "absorbing": point(g, POWER_FACTOR)} for g in STEPS],
        "assumptions": ["Every parameter is representative and assumed; the band is the planning band of this network, no standard's number.",
                        "Bus 1 is held at 1.0 pu; balanced operation; constant-power load and source; cable capacitance left out.",
                        "Reactive power is absorbed at the rated power factor of the inverter of the course."],
        "limitations": ["A calculation on an assumed network, not a measurement and not a connection study.",
                        "One feeder with one source: other feeders, other sources, tap changing and unbalance are not modelled.",
                        "The generation beyond the 10 kW of the plant is hypothetical."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--generation", type=float, default=STEPS[1] / 1e3, help="generation at bus 4 in kW (default: %(default)s)")
    return analyse(parser.parse_args().generation * 1e3)


if __name__ == "__main__":
    core.run_cli(main)
