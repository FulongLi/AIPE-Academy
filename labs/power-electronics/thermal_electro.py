"""Lab 5 - Closing the loop between loss and temperature.

Purpose
    The loss of a MOSFET rises with its junction temperature, and the junction temperature
    rises with the loss. Find the operating point at which the two agree, see why iterating
    converges to it, and find where no such point exists any more: thermal runaway.

Inputs (SI units)
    --load          share of the rated 10 kW (default 1.0)
    --r-sa          thermal resistance of the heat sink to ambient in K/W (default 1.2)
    --t-ambient     ambient temperature in degC (default 40)
    --steep         use a device whose on-resistance doubles from 25 to 150 degC, as that of a
                    silicon MOSFET does, instead of rising 1.4 times

Assumptions
    See loss_core.py. Steady state, six equal devices on one sink. The loss model is used up
    to 1.25 times the rated current and up to 175 degC, where its figures were checked; beyond
    that it is an extrapolation and the lab says so. The steep device differs from the
    representative one only in the temperature coefficients of its on-resistance (assumed).

Outputs (JSON)
    loop            junction temperature and loss at the operating point, the iterates that
                    lead to it, and the loop gain there
    against_fixed_loss   the same design with the loss evaluated at 150 degC throughout
    limits          the load at which the junction reaches the design limit and the device
                    limit, and the sink resistance at which it does so at this load
    runaway         whether a second, unstable point exists, the load beyond which no operating
                    point exists, and the same for the steep device
    against_sink_resistance
                    the first passes of the iteration for heat sinks from 0.6 to 2.7 K/W, in
                    the steps of the lesson's figure: where it settles, after how many passes
                    and with which loop gain, or that it does not settle
    aipe_thermal    comparison with AIPE Thermal Design, if installed

Validation performed by the script
    At the operating point returned, the loss at that temperature produces that temperature
    within 1e-6 K; the loop gain there is below one.

Limits
    A model result, not a measurement. Equal current sharing and equal temperatures of the
    six devices; no ageing of the interface.

Reproduce
    python labs/power-electronics/thermal_electro.py
    python labs/power-electronics/thermal_electro.py --load 1.2
    python labs/power-electronics/thermal_electro.py --steep --r-sa 2.0
"""
from __future__ import annotations

import argparse
import dataclasses

import loss_core as lc

MODEL = "thermal-electro-v1"
STEEP = dataclasses.replace(lc.MOSFET, r_on_tc1=4.0e-3, r_on_tc2=3.2e-5)   # R_on(150 degC) = 2.0 R_on(25 degC)
T_SEARCH = 400.0     # degC, upper end of the search for intersections; far outside the device's range
SINK_STEPS = (0.6, 0.9, lc.R_SA, 1.5, 1.8, 2.1, 2.7)   # K/W, the sweep of the heat sink; at the last one the iteration does not settle
PASSES = 8           # passes of the iteration printed for each heat sink of the sweep


def loss(i_peak: float, t_j: float, device=lc.MOSFET) -> float:
    """Loss of one position with the on-resistance of the given device; switching and dead time as in loss_core."""
    t_model = min(t_j, lc.MOSFET.t_j_max)   # the switching fit is not extrapolated in temperature
    return (device.r_on(t_j) * i_peak * i_peak / 4.0 + lc.switching_loss(i_peak, t_model)
            + lc.T_DEAD * lc.F_SW * (device.diode_v0 * 2.0 * i_peak / 3.141592653589793 + (device.diode_r - device.r_on(t_j)) * i_peak * i_peak / 2.0))


def iterate(i_peak: float, r_eff: float, t_ambient: float, device, start: float | None = None, limit: int = 20000):
    """Fixed-point iteration T <- T_a + R_eff P(T); returns (iterates, converged)."""
    t = t_ambient if start is None else start
    out = [t]
    for _ in range(limit):
        t_next = t_ambient + r_eff * loss(i_peak, t, device)
        out.append(t_next)
        if abs(t_next - t) < 1e-9:
            return out, True
        if t_next > T_SEARCH:
            return out, False
        t = t_next
    return out, False


def unstable_point(i_peak: float, r_eff: float, t_ambient: float, device, stable: float) -> float | None:
    """The second intersection of loss and cooling above the stable one, by bisection, if it lies below T_SEARCH."""
    g = lambda t: t_ambient + r_eff * loss(i_peak, t, device) - t      # negative between the two intersections
    low, high = stable + 1.0, T_SEARCH
    if g(low) >= 0.0 or g(high) <= 0.0:
        return None
    for _ in range(80):
        mid = 0.5 * (low + high)
        if g(mid) < 0.0:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


def load_for(target, r_eff: float, t_ambient: float, device, upper: float = 4.0) -> float | None:
    """Largest load share for which target(load) is true, by bisection; None if it is true up to the upper end."""
    if not target(0.05):
        return 0.0
    if target(upper):
        return None
    low, high = 0.05, upper
    for _ in range(60):
        mid = 0.5 * (low + high)
        if target(mid):
            low = mid
        else:
            high = mid
    return low


def solve(load: float, r_sa: float, t_ambient: float, device) -> dict:
    i_peak, r_eff = lc.peak_current(load), lc.effective_resistance(r_sa)
    iterates, converged = iterate(i_peak, r_eff, t_ambient, device)
    if not converged:
        return {"exists": False, "iterates": iterates, "r_eff": r_eff}
    t_j = iterates[-1]
    slope = (loss(i_peak, t_j + 0.01, device) - loss(i_peak, t_j - 0.01, device)) / 0.02
    return {"exists": True, "t_j": t_j, "loss": loss(i_peak, t_j, device), "gain": r_eff * slope, "iterates": iterates, "r_eff": r_eff,
            "unstable": unstable_point(i_peak, r_eff, t_ambient, device, t_j)}


def sink_row(load: float, r_sa: float, t_ambient: float, device) -> dict:
    """The iteration with another heat sink: its first passes, and where it settles if it does.

    A run that does not settle has no junction temperature, no loop gain and no number of passes: they are None, and
    its passes are the first ones of a run that goes on to leave T_SEARCH. A run that settles before the last pass
    printed stays there."""
    point = solve(load, r_sa, t_ambient, device)
    passes = point["iterates"][:PASSES + 1]
    if not point["exists"]:
        return {"sink_to_ambient": lc.q(r_sa, "K/W"), "settles": False, "junction_temperature": None, "loop_gain": None,
                "iterations_to_within_one_kelvin": None, "iterates": lc.q(passes, "degC"), "outside_the_fitted_range": True}
    passes += [point["t_j"]] * (PASSES + 1 - len(passes))
    return {"sink_to_ambient": lc.q(r_sa, "K/W"), "settles": True, "junction_temperature": lc.q(point["t_j"], "degC"),
            "loop_gain": lc.q(point["gain"], "1"),
            "iterations_to_within_one_kelvin": next(k for k, t in enumerate(point["iterates"]) if abs(t - point["t_j"]) < 1.0),
            "iterates": lc.q(passes, "degC"), "outside_the_fitted_range": load > 1.25 or point["t_j"] > lc.MOSFET.t_j_max}


def limits(r_sa: float, t_ambient: float, device) -> dict:
    r_eff = lc.effective_resistance(r_sa)

    def below(limit: float):
        def test(load: float) -> bool:
            point = solve(load, r_sa, t_ambient, device)
            return point["exists"] and point["t_j"] <= limit
        return test

    exists = lambda load: solve(load, r_sa, t_ambient, device)["exists"]
    return {"design": load_for(below(lc.T_J_DESIGN), r_eff, t_ambient, device), "device": load_for(below(lc.MOSFET.t_j_max), r_eff, t_ambient, device),
            "runaway": load_for(exists, r_eff, t_ambient, device)}


def aipe_comparison(i_peak: float, r_sa: float, t_ambient: float, device, t_j: float) -> dict:
    try:
        from aipe_thermal import network as net, system as sy
    except ImportError:
        return {"status": "skipped", "reason": "aipe_thermal is not installed; see requirements-labs.txt"}
    function = sy.DeviceLoss.function(lambda t: loss(i_peak, t, device))
    positions = [sy.SwitchPosition(f"switch.{k}", sink="sink", loss=function, r_jc=lc.R_JC, r_cs=lc.R_CS) for k in range(lc.POSITIONS)]
    result = sy.evaluate_system(positions, {"sink": net.SharedHeatSink(r_sa=r_sa, t_ambient_C=t_ambient)}, t_ambient_C=t_ambient, electrothermal=True)
    theirs = result["sinks"]["sink"]["devices"][0]["t_j_C"]
    return {"status": "executed", "what": "junction temperature with the electro-thermal loop closed, six equal devices on one sink",
            "aipe_thermal": lc.q(theirs, "degC"), "this_lab": lc.q(t_j, "degC"), "difference": lc.q(t_j - theirs, "K")}


def share(value: float | None) -> dict | None:
    return None if value is None else lc.q(value, "1")


def analyse(load: float = 1.0, r_sa: float = lc.R_SA, t_ambient: float = lc.T_AMBIENT, steep: bool = False) -> dict:
    load, r_sa, t_ambient = lc.positive("load", load), lc.positive("r_sa", r_sa), lc.finite("t_ambient", t_ambient)
    if not -40.0 <= t_ambient < lc.T_J_DESIGN:
        raise ValueError("t_ambient must lie between -40 degC and the design limit of the junction")
    device = STEEP if steep else lc.MOSFET
    i_peak = lc.peak_current(load)
    point = solve(load, r_sa, t_ambient, device)
    if not point["exists"]:
        raise ValueError(f"no operating point exists at a load of {load:g} with {r_sa:g} K/W: the junction temperature runs away "
                         f"(iterates: {', '.join(f'{t:.0f}' for t in point['iterates'][:6])} ... degC)")
    t_j, r_eff = point["t_j"], point["r_eff"]
    if abs(t_ambient + r_eff * loss(i_peak, t_j, device) - t_j) > 1e-6 or point["gain"] >= 1.0:
        raise ValueError("internal check failed: the operating point is not a stable solution")
    fixed_loss = loss(i_peak, lc.T_J_DESIGN, device)
    fixed_t = t_ambient + r_eff * fixed_loss
    own, other = limits(r_sa, t_ambient, device), limits(r_sa, t_ambient, lc.MOSFET if steep else STEEP)
    extrapolated = load > 1.25 or t_j > lc.MOSFET.t_j_max

    def sink_for(limit: float) -> float:
        low, high = 0.01, 20.0
        for _ in range(60):
            mid = 0.5 * (low + high)
            p = solve(load, mid, t_ambient, device)
            if p["exists"] and p["t_j"] <= limit:
                low = mid
            else:
                high = mid
        return low

    def runaway_block(result: dict) -> dict:
        return {"load_at_design_limit": share(result["design"]), "load_at_device_limit": share(result["device"]),
                "load_beyond_which_no_operating_point_exists": share(result["runaway"]),
                "note": "Above 1.25 times the rated load the loss model was not checked against the circuit model."}

    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"load_share": lc.q(load, "1"), "sink_to_ambient": lc.q(r_sa, "K/W"), "ambient_temperature": lc.q(t_ambient, "degC"),
                   "device": "steep: on-resistance doubles from 25 to 150 degC" if steep else "representative: on-resistance rises 1.4 times"},
        "cooling": lc.cooling_inputs(),
        "loop": {
            "junction_to_ambient_per_watt": lc.q(r_eff, "K/W"),
            "junction_temperature": lc.q(t_j, "degC"), "loss_per_device": lc.q(point["loss"], "W"),
            "iterates": lc.q(point["iterates"][:12], "degC"), "iterations_to_converge": len(point["iterates"]) - 1,
            "iterations_to_within_one_kelvin": next(k for k, t in enumerate(point["iterates"]) if abs(t - t_j) < 1.0),
            "loss_rise_per_kelvin": lc.q(point["gain"] / r_eff, "W/K"), "loop_gain": lc.q(point["gain"], "1"),
            "outside_the_fitted_range": extrapolated,
        },
        "against_fixed_loss": {
            "loss_at_design_limit": lc.q(fixed_loss, "W"), "junction_with_that_loss": lc.q(fixed_t, "degC"),
            "junction_with_the_loop_closed": lc.q(t_j, "degC"), "pessimism": lc.q(fixed_t - t_j, "K"),
            "loss_overstated_by": lc.q(fixed_loss / point["loss"] - 1.0, "1"),
            "junction_with_loss_at_25C": lc.q(t_ambient + r_eff * loss(i_peak, 25.0, device), "degC"),
        },
        "limits": {
            "margin_to_design_limit": lc.q(lc.T_J_DESIGN - t_j, "K"),
            "sink_resistance_at_design_limit": lc.q(sink_for(lc.T_J_DESIGN), "K/W"),
            "sink_resistance_at_device_limit": lc.q(sink_for(lc.MOSFET.t_j_max), "K/W"),
        },
        "runaway": {
            "unstable_point": lc.q(point["unstable"], "degC") if point["unstable"] is not None else None,
            "unstable_point_searched_up_to": lc.q(T_SEARCH, "degC"),
            "this_device": runaway_block(own), "other_device": runaway_block(other),
            "other_device_is": "representative" if steep else "steep",
        },
        "against_sink_resistance": [sink_row(load, r, t_ambient, device) for r in SINK_STEPS],
        "aipe_thermal": aipe_comparison(i_peak, r_sa, t_ambient, device, t_j),
        "assumptions": [lc.DEVICE_NOTE, lc.COOLING_NOTE, "Six equal devices on one sink; equal current sharing.",
                        "The steep device differs only in the temperature coefficients of its on-resistance."],
        "limitations": ["Above 1.25 times the rated current or above 175 degC the loss model was not checked against the circuit model. "
                        + lc.LIMITATIONS[0]],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--load", type=float, default=1.0, help="share of rated power (default: %(default)s)")
    parser.add_argument("--r-sa", type=float, default=lc.R_SA, help="sink to ambient in K/W (default: %(default)s)")
    parser.add_argument("--t-ambient", type=float, default=lc.T_AMBIENT, help="ambient temperature in degC (default: %(default)s)")
    parser.add_argument("--steep", action="store_true", help="device whose on-resistance doubles from 25 to 150 degC")
    args = parser.parse_args()
    return analyse(args.load, args.r_sa, args.t_ambient, args.steep)


if __name__ == "__main__":
    lc.run_cli(main)
