"""Lab 2 - Loss budget of the inverter over load, and its efficiency curve.

Purpose
    Add up every loss of the 10 kW inverter, see how each part changes with load, and explain
    the shape of the efficiency curve: where its peak lies and what moves it.

Inputs (SI units)
    --load          share of the rated 10 kW for the detailed budget (default 1.0)
    --t-j           junction temperature of the six devices in degC (default 150)
    --f-sw          switching frequency in Hz (default 10050)
    --parallel      devices in parallel per switch position (default 1)

Assumptions
    See loss_core.py. Semiconductor losses from the position model of loss_position.py, at one
    junction temperature for all loads. Inductor winding 20 mOhm per phase, inductor core loss
    10 W taken as constant, DC-link capacitor 10 mOhm, control and auxiliary supply 8 W, gate
    drivers 0.11 W each plus the gate charge: all assumed. The phase currents are sinusoidal: their
    ripple is left out of every part. With n devices in parallel a position has R_on / n and the switching
    energy n E(i / n).

Outputs (JSON)
    budget          every loss at --load, in watts and as a share
    curve           loss and efficiency from 5 % to 120 % load
    shape           loss fitted as a + b x + c x^2 in the load share x, the load of best
                    efficiency sqrt(a / c) and the best efficiency, against the curve itself
    against_load    efficiency, loss and the three parts of the fitted loss from 10 % to
                    100 % load, in the steps of the lesson's figure
    weighted        the efficiency weighted over six loads as used for photovoltaic inverters
                    ("European efficiency")
    variants        the curve's peak and the rated efficiency of the design of the lessons,
                    with twice its switching frequency and with two devices in parallel
    not_modelled    what the current ripple would add, and below which current both
                    positions of a leg switch hard, which the model leaves out

Validation performed by the script
    The budget adds up; the peak of the curve lies at sqrt(a / c) within 2 % of rated load,
    and the best efficiency from the fit equals that of the curve within 0.02 percentage points.

Limits
    A model result, not a measurement. Core loss and auxiliary power are assumed constants; no
    magnetics model stands behind them.

Reproduce
    python labs/power-electronics/loss_budget.py
    python labs/power-electronics/loss_budget.py --load 0.2
    python labs/power-electronics/loss_budget.py --parallel 2
"""
from __future__ import annotations

import argparse
import dataclasses
import functools
import math

import device_core as dev
import loss_core as lc

MODEL = "loss-budget-v1"
P_RATED = lc.OP.power
LOADS = (0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2)
LOAD_STEPS = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)   # the sweep of the load along the efficiency curve
EUROPEAN_WEIGHTS = ((0.05, 0.03), (0.10, 0.06), (0.20, 0.13), (0.30, 0.10), (0.50, 0.48), (1.00, 0.20))


@functools.lru_cache(maxsize=4)
def ripple_rms(f_sw: float) -> float:
    """RMS of the phase-current ripple: computed once at the module's switching frequency, in inverse proportion elsewhere."""
    solution = lc.core.solve(lc.OP)
    return lc.core.phase_current_metrics(solution)["ripple_rms"] * lc.F_SW / f_sw


def position(i_peak: float, t_j: float, f_sw: float, parallel: int) -> dict:
    """Loss of one switch position built from n devices sharing the current equally."""
    one = lc.position_loss(i_peak / parallel, t_j, f_sw)
    return {key: parallel * value for key, value in one.items()}


def budget(load: float, t_j: float, f_sw: float, parallel: int) -> dict:
    op = dataclasses.replace(lc.OP, power=load * P_RATED)
    i_peak = op.current_peak
    closed = lc.core.closed_form_currents(i_peak, op.modulation_index, op.bridge_displacement_factor)
    semis = position(i_peak, t_j, f_sw, parallel)
    gate_charge = dev.gate_charge()["q_g"] * (lc.MOSFET.v_gs_on - lc.MOSFET.v_gs_off) * f_sw
    parts = {
        "semiconductor_conduction": lc.POSITIONS * semis["conduction"],
        "semiconductor_switching": lc.POSITIONS * semis["switching"],
        "semiconductor_dead_time": lc.POSITIONS * semis["dead_time"],
        "inductor_winding": 3.0 * lc.R_INDUCTOR * closed["phase_rms"] ** 2,
        "inductor_core": lc.P_CORE,
        "dc_link_capacitor": lc.ESR_DC_LINK * closed["capacitor_rms"] ** 2,
        "gate_drivers": lc.POSITIONS * (lc.P_DRIVER_QUIESCENT + parallel * gate_charge),
        "control_and_auxiliary": lc.P_AUXILIARY,
    }
    total = sum(parts.values())
    output = load * P_RATED
    return {"parts": parts, "total": total, "output": output, "efficiency": output / (output + total), "i_peak": i_peak}


def shape(t_j: float, f_sw: float, parallel: int) -> dict:
    rows = [(x, budget(x, t_j, f_sw, parallel)) for x in LOADS]
    a, b, c = lc.fit_quadratic([(x, r["total"]) for x, r in rows])
    best_load = math.sqrt(a / c)
    best = 1.0 / (1.0 + (b + 2.0 * math.sqrt(a * c)) / P_RATED)
    # The peak of the curve itself, by golden-section search on the budget.
    low, high, g = 0.05, 1.2, (math.sqrt(5.0) - 1.0) / 2.0
    for _ in range(60):
        x1, x2 = high - g * (high - low), low + g * (high - low)
        if budget(x1, t_j, f_sw, parallel)["efficiency"] > budget(x2, t_j, f_sw, parallel)["efficiency"]:
            high = x2
        else:
            low = x1
    peak_load = 0.5 * (low + high)
    peak = budget(peak_load, t_j, f_sw, parallel)["efficiency"]
    return {"rows": rows, "a": a, "b": b, "c": c, "best_load": best_load, "best": best, "peak_load": peak_load, "peak": peak}


def weighted(t_j: float, f_sw: float, parallel: int) -> float:
    return sum(w * budget(x, t_j, f_sw, parallel)["efficiency"] for x, w in EUROPEAN_WEIGHTS)


def summary(t_j: float, f_sw: float, parallel: int) -> dict:
    s = shape(t_j, f_sw, parallel)
    rated = budget(1.0, t_j, f_sw, parallel)
    return {"switching_frequency": lc.q(f_sw, "Hz"), "devices_in_parallel": parallel,
            "loss_at_rated_load": lc.q(rated["total"], "W"), "efficiency_at_rated_load": lc.q(rated["efficiency"], "1"),
            "load_of_best_efficiency": lc.q(s["peak_load"], "1"), "best_efficiency": lc.q(s["peak"], "1"),
            "weighted_efficiency": lc.q(weighted(t_j, f_sw, parallel), "1"),
            "constant_loss": lc.q(s["a"], "W"), "quadratic_loss_at_rated_load": lc.q(s["c"], "W")}


def analyse(load: float = 1.0, t_j: float = 150.0, f_sw: float = lc.F_SW, parallel: int = 1) -> dict:
    load, f_sw, t_j = lc.positive("load", load), lc.positive("f_sw", f_sw), lc.finite("t_j", t_j)
    if isinstance(parallel, bool) or not isinstance(parallel, int) or not 1 <= parallel <= 4:
        raise ValueError("parallel must be an integer from 1 to 4")
    if not 0.05 <= load <= 1.2:
        raise ValueError("load must lie between 0.05 and 1.2 of rated power")
    if not 25.0 <= t_j <= lc.MOSFET.t_j_max:
        raise ValueError(f"t_j must lie between 25 and {lc.MOSFET.t_j_max:.0f} degC")
    point = budget(load, t_j, f_sw, parallel)
    if abs(sum(point["parts"].values()) - point["total"]) > 1e-9:
        raise ValueError("internal check failed: the budget does not add up")
    s = shape(t_j, f_sw, parallel)
    if abs(s["peak_load"] - s["best_load"]) > 0.02 or abs(s["peak"] - s["best"]) > 2e-4:
        raise ValueError("internal check failed: the fitted loss does not reproduce the peak of the efficiency curve")
    semis = sum(v for k, v in point["parts"].items() if k.startswith("semiconductor"))
    ripple = ripple_rms(f_sw)
    node_current = 2.0 * lc.MOSFET.q_oss(lc.V_DC) / lc.T_DEAD
    hard = lc.POSITIONS * f_sw * lc.MOSFET.q_oss(lc.V_DC) * lc.V_DC
    modelled = lc.POSITIONS * f_sw * lc.energy_coefficients(t_j)[0] / 2.0
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"load_share": lc.q(load, "1"), "junction_temperature": lc.q(t_j, "degC"), "switching_frequency": lc.q(f_sw, "Hz"),
                   "devices_in_parallel": parallel},
        "design": lc.design_inputs(),
        "budget": {
            "output_power": lc.q(point["output"], "W"), "peak_phase_current": lc.q(point["i_peak"], "A"),
            "parts": {key: lc.q(value, "W") for key, value in point["parts"].items()},
            "shares": {key: lc.q(value / point["total"], "1") for key, value in point["parts"].items()},
            "semiconductors": lc.q(semis, "W"), "semiconductor_share": lc.q(semis / point["total"], "1"),
            "total_loss": lc.q(point["total"], "W"), "efficiency": lc.q(point["efficiency"], "1"),
        },
        "curve": [{"load_share": lc.q(x, "1"), "total_loss": lc.q(r["total"], "W"), "efficiency": lc.q(r["efficiency"], "1"),
                   "loss_over_output": lc.q(r["total"] / r["output"], "1")} for x, r in s["rows"]],
        "shape": {
            "constant_loss_a": lc.q(s["a"], "W"), "linear_loss_b_at_rated_load": lc.q(s["b"], "W"),
            "quadratic_loss_c_at_rated_load": lc.q(s["c"], "W"),
            "load_of_best_efficiency_from_fit": lc.q(s["best_load"], "1"), "best_efficiency_from_fit": lc.q(s["best"], "1"),
            "load_of_best_efficiency_on_curve": lc.q(s["peak_load"], "1"), "best_efficiency_on_curve": lc.q(s["peak"], "1"),
            "constant_and_quadratic_loss_at_the_peak": lc.q(s["c"] * s["peak_load"] ** 2, "W"),
        },
        "against_load": [{"load_share": lc.q(x, "1"), "output_power": lc.q(r["output"], "W"), "total_loss": lc.q(r["total"], "W"),
                          "efficiency": lc.q(r["efficiency"], "1"), "constant_loss": lc.q(s["a"], "W"),
                          "proportional_loss": lc.q(s["b"] * x, "W"), "quadratic_loss": lc.q(s["c"] * x * x, "W")}
                         for x, r in ((x, budget(x, t_j, f_sw, parallel)) for x in LOAD_STEPS)],
        "weighted": {"weights": [{"load_share": lc.q(x, "1"), "weight": lc.q(w, "1"),
                                  "efficiency": lc.q(budget(x, t_j, f_sw, parallel)["efficiency"], "1")} for x, w in EUROPEAN_WEIGHTS],
                     "weighted_efficiency": lc.q(weighted(t_j, f_sw, parallel), "1")},
        # The variants are always those of the design of the lessons, whatever --f-sw and --parallel say.
        "variants": {"design_of_the_lessons": summary(t_j, lc.F_SW, 1), "twice_the_switching_frequency": summary(t_j, 2.0 * lc.F_SW, 1),
                     "two_devices_in_parallel": summary(t_j, lc.F_SW, 2)},
        "not_modelled": {
            "current_ripple": {"phase_current_ripple_rms": lc.q(ripple, "A"),
                               "would_add_in_switches_and_windings": lc.q((lc.POSITIONS * lc.MOSFET.r_on(t_j) / 2.0 + 3.0 * lc.R_INDUCTOR) * ripple ** 2, "W")},
            "light_load": {
                "current_that_swings_the_switch_node_within_the_dead_time": lc.q(node_current, "A"),
                "as_share_of_the_rated_peak_current": lc.q(node_current / lc.I_RATED, "1"),
                "no_load_switching_loss_if_every_position_switches_hard": lc.q(hard, "W"),
                "no_load_switching_loss_in_this_model": lc.q(modelled, "W"), "difference": lc.q(hard - modelled, "W"),
                "note": "Below that current the load does not recharge the switch node in the dead time and both positions of a leg "
                        "switch hard. The model keeps the rule of one hard-switching position per leg, so its constant loss is too "
                        "small by up to the difference, and the efficiencies at 5 % and 10 % load are too high.",
            },
        },
        "assumptions": [lc.DEVICE_NOTE, "One junction temperature for all loads; electro-thermal feedback follows in thermal_electro.py.",
                        "Load is varied at the rated voltage and power factor, so the phase current is in proportion to it.",
                        "Winding resistance (a DC value), core loss, capacitor resistance, the drivers' own consumption and the "
                        "auxiliary power are assumed values. The same inductor and core loss at every switching frequency.",
                        "Sinusoidal phase currents: the current ripple is left out of every part."],
        "limitations": ["Core loss and auxiliary power are constants without a model behind them. " + lc.LIMITATIONS[0]],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--load", type=float, default=1.0, help="share of rated power (default: %(default)s)")
    parser.add_argument("--t-j", type=float, default=150.0, help="junction temperature in degC (default: %(default)s)")
    parser.add_argument("--f-sw", type=float, default=lc.F_SW, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--parallel", type=int, default=1, help="devices in parallel per position (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.load, args.t_j, args.f_sw, args.parallel)


if __name__ == "__main__":
    lc.run_cli(main)
