"""Lab 3 - From loss to junction temperature: the thermal resistance chain and the heat sink.

Purpose
    Take the loss of the six switch positions of the 10 kW inverter and find the temperatures
    of sink, case and junction with all six devices on one heat sink. Then turn the question
    round: which heat sink keeps the junction at its design limit?

Inputs (SI units)
    --load          share of the rated 10 kW (default 1.0)
    --r-sa          thermal resistance of the heat sink to ambient in K/W (default 1.2)
    --r-cs          thermal resistance from case to sink in K/W (default 0.25, an insulating pad)
    --t-ambient     ambient temperature in degC (default 40)
    --t-loss        junction temperature at which the loss is evaluated, in degC (default 150)

Assumptions
    See loss_core.py. Steady state. The six devices lose the same power and sit on one sink of
    uniform temperature, so the sink carries the loss of all six. The loss is evaluated at a
    fixed junction temperature, by default the design limit, which is pessimistic whenever the
    junction ends up cooler; thermal_electro.py removes that assumption. All thermal
    resistances are assumed values.

Outputs (JSON)
    loss            loss per device and on the sink
    temperatures    ambient, sink, case and junction, and the rise across each element
    heat_sink       the largest sink resistance for the design limit and for the device limit,
                    and the margin of the chosen one
    against_sink_resistance
                    the temperatures along the path and the margin to the design limit for
                    heat sinks from 0.6 to 1.8 K/W, in the steps of the lesson's figure
    interface       the same with thermal grease instead of the insulating pad
    ambient         junction temperature at other ambient temperatures and the highest ambient
    aipe_thermal    comparison with AIPE Thermal Design, if installed

Validation performed by the script
    The rises add up to the junction temperature; with the largest sink resistance returned
    the junction sits exactly on its limit.

Limits
    A model result, not a measurement. No heat spreading in the sink, no heat path other than
    the sink, no mutual heating other than through the common sink temperature.

Reproduce
    python labs/power-electronics/thermal_chain.py
    python labs/power-electronics/thermal_chain.py --r-sa 0.8
    python labs/power-electronics/thermal_chain.py --t-ambient 55 --r-cs 0.1
"""
from __future__ import annotations

import argparse

import loss_core as lc

MODEL = "thermal-chain-v1"
R_CS_GREASE = 0.10   # K/W, thermal grease without insulation (assumed)
SINK_STEPS = (0.6, 0.8, 1.0, lc.R_SA, 1.4, 1.6, 1.8)   # K/W, the sweep of the heat sink


def ladder(loss: float, r_sa: float, r_cs: float, t_ambient: float) -> dict:
    t = lc.junction_steady(loss, r_sa, t_ambient, lc.POSITIONS, r_cs)
    return {
        "ambient": lc.q(t_ambient, "degC"), "sink": lc.q(t["sink"], "degC"), "case": lc.q(t["case"], "degC"),
        "junction": lc.q(t["junction"], "degC"),
        "rise_sink_to_ambient": lc.q(t["sink"] - t_ambient, "K"), "rise_case_to_sink": lc.q(t["case"] - t["sink"], "K"),
        "rise_junction_to_case": lc.q(t["junction"] - t["case"], "K"),
        "share_of_the_sink_in_the_rise": lc.q((t["sink"] - t_ambient) / (t["junction"] - t_ambient), "1"),
    }


def sink_row(loss: float, r_sa: float, r_cs: float, t_ambient: float) -> dict:
    """The ladder with another heat sink and the same loss, and where the junction then stands against its design limit."""
    row = ladder(loss, r_sa, r_cs, t_ambient)
    margin = lc.T_J_DESIGN - row["junction"]["value"]
    return dict(row, sink_to_ambient=lc.q(r_sa, "K/W"), margin_to_design_limit=lc.q(margin, "K"), within_design_limit=margin >= 0.0)


def largest_sink_resistance(loss: float, t_limit: float, r_cs: float, t_ambient: float) -> float:
    return (t_limit - t_ambient - loss * (lc.R_JC + r_cs)) / (lc.POSITIONS * loss)


def aipe_comparison(loss: float, r_sa: float, r_cs: float, t_ambient: float, junction: float) -> dict:
    try:
        from aipe_thermal import network as net, system as sy
    except ImportError:
        return {"status": "skipped", "reason": "aipe_thermal is not installed; see requirements-labs.txt"}
    positions = [sy.SwitchPosition(f"switch.{k}", sink="sink", loss=sy.DeviceLoss.constant(loss), r_jc=lc.R_JC, r_cs=r_cs) for k in range(lc.POSITIONS)]
    result = sy.evaluate_system(positions, {"sink": net.SharedHeatSink(r_sa=r_sa, t_ambient_C=t_ambient)}, t_ambient_C=t_ambient, electrothermal=False)
    theirs = result["sinks"]["sink"]["devices"][0]["t_j_C"]
    return {"status": "executed", "what": "junction temperature of six equal devices on one shared sink, constant loss",
            "aipe_thermal": lc.q(theirs, "degC"), "this_lab": lc.q(junction, "degC"), "difference": lc.q(junction - theirs, "K")}


def analyse(load: float = 1.0, r_sa: float = lc.R_SA, r_cs: float = lc.R_CS, t_ambient: float = lc.T_AMBIENT, t_loss: float = lc.T_J_DESIGN) -> dict:
    load, r_sa = lc.positive("load", load), lc.positive("r_sa", r_sa)
    r_cs, t_ambient, t_loss = lc.non_negative("r_cs", r_cs), lc.finite("t_ambient", t_ambient), lc.finite("t_loss", t_loss)
    if load > 1.25:
        raise ValueError("load above 1.25 lies outside the currents the switching energy was checked at")
    if not 25.0 <= t_loss <= lc.MOSFET.t_j_max:
        raise ValueError(f"t_loss must lie between 25 and {lc.MOSFET.t_j_max:.0f} degC")
    if not -40.0 <= t_ambient < lc.T_J_DESIGN:
        raise ValueError("t_ambient must lie between -40 degC and the design limit of the junction")
    i_peak = lc.peak_current(load)
    parts = lc.position_loss(i_peak, t_loss)
    loss = parts["total"]
    temperatures = ladder(loss, r_sa, r_cs, t_ambient)
    junction = temperatures["junction"]["value"]
    if abs(t_ambient + sum(temperatures[k]["value"] for k in ("rise_sink_to_ambient", "rise_case_to_sink", "rise_junction_to_case")) - junction) > 1e-9:
        raise ValueError("internal check failed: the temperature rises do not add up")
    loss_at_limit = lc.position_loss(i_peak, lc.MOSFET.t_j_max)["total"]
    r_design = largest_sink_resistance(lc.position_loss(i_peak, lc.T_J_DESIGN)["total"], lc.T_J_DESIGN, r_cs, t_ambient)
    r_device = largest_sink_resistance(loss_at_limit, lc.MOSFET.t_j_max, r_cs, t_ambient)
    check = lc.junction_steady(lc.position_loss(i_peak, lc.T_J_DESIGN)["total"], r_design, t_ambient, lc.POSITIONS, r_cs)["junction"]
    if r_design > 0.0 and abs(check - lc.T_J_DESIGN) > 1e-9:
        raise ValueError("internal check failed: the largest sink resistance does not put the junction on its limit")
    grease = ladder(loss, r_sa, R_CS_GREASE, t_ambient)
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"load_share": lc.q(load, "1"), "sink_to_ambient": lc.q(r_sa, "K/W"), "case_to_sink": lc.q(r_cs, "K/W"),
                   "ambient_temperature": lc.q(t_ambient, "degC"), "junction_temperature_of_the_loss": lc.q(t_loss, "degC")},
        "cooling": lc.cooling_inputs(),
        "loss": {"per_device": lc.q(loss, "W"), "conduction": lc.q(parts["conduction"], "W"), "switching": lc.q(parts["switching"], "W"),
                 "dead_time": lc.q(parts["dead_time"], "W"), "on_the_sink": lc.q(lc.POSITIONS * loss, "W")},
        "temperatures": temperatures,
        "junction_to_ambient_per_watt_in_one_device": lc.q(lc.effective_resistance(r_sa, lc.POSITIONS, r_cs), "K/W"),
        "heat_sink": {
            "largest_resistance_for_design_limit": lc.q(r_design, "K/W"), "design_limit": lc.q(lc.T_J_DESIGN, "degC"),
            "largest_resistance_for_device_limit": lc.q(r_device, "K/W"), "device_limit": lc.q(lc.MOSFET.t_j_max, "degC"),
            "loss_at_design_limit": lc.q(lc.position_loss(i_peak, lc.T_J_DESIGN)["total"], "W"), "loss_at_device_limit": lc.q(loss_at_limit, "W"),
            "note": "Each limit with the loss at that junction temperature.",
            "chosen_resistance": lc.q(r_sa, "K/W"), "margin_to_design_limit": lc.q(lc.T_J_DESIGN - junction, "K"),
            "margin_to_device_limit": lc.q(lc.MOSFET.t_j_max - junction, "K"), "within_design_limit": junction <= lc.T_J_DESIGN,
        },
        "against_sink_resistance": [sink_row(loss, r, r_cs, t_ambient) for r in SINK_STEPS],
        "interface": {"case_to_sink_with_grease": lc.q(R_CS_GREASE, "K/W"), "junction_with_grease": grease["junction"],
                      "junction_lower_by": lc.q(junction - grease["junction"]["value"], "K"),
                      "largest_sink_resistance_with_grease": lc.q(largest_sink_resistance(
                          lc.position_loss(i_peak, lc.T_J_DESIGN)["total"], lc.T_J_DESIGN, R_CS_GREASE, t_ambient), "K/W")},
        "ambient": {"rows": [{"ambient": lc.q(t, "degC"), "junction": lc.q(lc.junction_steady(loss, r_sa, t, lc.POSITIONS, r_cs)["junction"], "degC")}
                             for t in (25.0, 40.0, 55.0, 70.0)],
                    "highest_ambient_for_design_limit": lc.q(lc.T_J_DESIGN - (junction - t_ambient), "degC")},
        "aipe_thermal": aipe_comparison(loss, r_sa, r_cs, t_ambient, junction),
        "assumptions": [lc.DEVICE_NOTE, lc.COOLING_NOTE, "Six equal losses on one sink of uniform temperature; loss evaluated at a fixed junction temperature."],
        "limitations": ["Steady state; no heat spreading, no other heat path. " + lc.LIMITATIONS[0]],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--load", type=float, default=1.0, help="share of rated power (default: %(default)s)")
    parser.add_argument("--r-sa", type=float, default=lc.R_SA, help="sink to ambient in K/W (default: %(default)s)")
    parser.add_argument("--r-cs", type=float, default=lc.R_CS, help="case to sink in K/W (default: %(default)s)")
    parser.add_argument("--t-ambient", type=float, default=lc.T_AMBIENT, help="ambient temperature in degC (default: %(default)s)")
    parser.add_argument("--t-loss", type=float, default=lc.T_J_DESIGN, help="junction temperature of the loss in degC (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.load, args.r_sa, args.r_cs, args.t_ambient, args.t_loss)


if __name__ == "__main__":
    lc.run_cli(main)
