"""Lab 3 - A hard-switched turn-on and turn-off, from the capacitances and the load current.

Purpose
    Follow one turn-on and one turn-off of a MOSFET that switches an inductive load in a leg:
    gate voltage, drain current, drain voltage and the energy lost. First with straight-line
    edges from the gate charge (the estimate found in textbooks), then with the circuit
    integrated in time, and say where the two differ and why.

Inputs (SI units)
    --v-dc          DC-link voltage in V (default 800)
    --current       load current in A (default: 22.68, the peak phase current of the 10 kW inverter)
    --r-g           external gate resistance in Ohm (default 10)
    --t-j           junction temperature in degC (default 25)
    --l-loop        commutation loop inductance in H (default 20e-9, assumed)
    --trace         also print the time traces of both events
    --no-average    skip the average over the sinusoidal current of the inverter

Assumptions
    See device_core.py: representative device, clamped inductive load with constant current,
    the freewheeling position is an ideal diode with the output capacitance of an identical
    device. No reverse recovery, no common-source inductance.

Outputs (JSON)
    gate_charge     the three parts of the gate charge and the plateau voltage
    estimate        times, slopes and overlap energies from straight-line edges
    circuit_model   the same from the integrated circuit, with the energy dissipated in the
                    channel and the energy a measurement at the terminals would report; and the
                    turn-on for a row of external gate resistances (when the gate reaches its
                    threshold, the current the load current and the voltage 5 % of the DC link)
    comparison      model over estimate, for each energy
    capacitive      Q_oss, E_oss and the turn-on loss Q_oss V_dc that no gate drive removes
    igbt            energies of the representative IGBT scaled to the same voltage and current
    inverter_average    switching loss of one position averaged over the sinusoidal current
    aipe_electrical     comparison of the overlap formula with the AIPE package, if installed

Validation performed by the script
    The energy balance of each integrated event closes (checked in device_core.simulate): source
    and driver energy equal load energy, dissipation and the change of stored energy. With a
    load current near zero the turn-on loss equals Q_oss V_dc.

Limits
    A model result, not a measurement. The estimate and the model use the same device figures;
    they differ only in how the edges are treated.

Reproduce
    python labs/power-electronics/device_switching.py
    python labs/power-electronics/device_switching.py --r-g 20
    python labs/power-electronics/device_switching.py --current 5 --no-average
"""
from __future__ import annotations

import argparse
import math

import device_core as dev

MODEL = "device-switching-v1"
AVERAGE_NODES = 4  # Simpson intervals over a quarter period of the sinusoidal current
GATE_RESISTANCES = (5.0, 7.5, dev.R_G_EXT, 15.0, 20.0)  # external gate resistances in Ohm the figure of the lesson steps through


def event_block(metrics: dict) -> dict:
    return {
        "delay": dev.q(metrics["delay"], "s"),
        "voltage_edge_10_90": dev.q(metrics["voltage_time_10_90"], "s"),
        "current_edge_10_90": dev.q(metrics["current_time_10_90"], "s"),
        "dv_dt": dev.q(metrics["dv_dt"], "V/s"), "di_dt": dev.q(metrics["di_dt"], "A/s"),
        "drain_voltage_peak": dev.q(metrics["v_ds_peak"], "V"), "drain_current_peak": dev.q(metrics["i_drain_peak"], "A"),
        "energy_dissipated_in_channel": dev.q(metrics["e_channel"], "J"),
        "energy_seen_at_terminals": dev.q(metrics["e_terminal"], "J"),
        "energy_in_gate_resistance": dev.q(metrics["e_gate_resistor"], "J"),
        "energy_balance_residual": dev.q(metrics["energy_balance_residual"], "J"),
    }


def turn_on_row(r_g: float, v_dc: float, current: float, t_j: float, l_loop: float) -> dict:
    """A turn-on of the circuit model with the given external gate resistance: when its three parts end, and what it costs."""
    event = dev.simulate("on", dev.MOSFET, v_dc, current, r_g, t_j, l_loop)
    times = dev.turn_on_times(event, dev.MOSFET, v_dc, current, t_j)
    return {
        "external_gate_resistance": dev.q(r_g, "Ohm"),
        "gate_at_threshold_after": dev.q(times["gate_at_threshold"], "s"),
        "current_at_load_current_after": dev.q(times["current_at_load"], "s"),
        "voltage_fallen_to_5_percent_after": dev.q(times["voltage_fallen"], "s"),
        "drain_current_peak": dev.q(event.metrics["i_drain_peak"], "A"),
        "energy_dissipated_in_channel": dev.q(event.metrics["e_channel"], "J"),
    }


def inverter_average(v_dc: float, r_g: float, t_j: float, l_loop: float) -> dict:
    """Average switching loss of one position: hard-switched while its switch carries the current, half of the period."""
    if v_dc != dev.V_DC or l_loop != dev.L_LOOP:
        raise ValueError("the average over the inverter current is defined for the 800 V DC link and the default loop inductance; use --no-average")
    average = dev.average_switching_energy(r_g, r_g, t_j, AVERAGE_NODES)
    igbt_on, igbt_off = dev.IGBT.switching_energy(v_dc, dev.I_LOAD)
    return {
        "switching_frequency": dev.q(dev.F_SW, "Hz"),
        "energy_per_period_at_peak_current": dev.q(average["at_peak_current"], "J"),
        "energy_per_period_near_zero_current": dev.q(average["near_zero_current"], "J"),
        "mean_energy_per_switching_period": dev.q(average["mean"], "J"),
        "mosfet_switching_loss": dev.q(average["loss"], "W"),
        # Energy in proportion to current averages to 1/pi of its value at the peak.
        "igbt_switching_loss": dev.q((igbt_on + igbt_off) / math.pi * dev.F_SW, "W"),
    }


def aipe_comparison(v_dc: float, current: float, estimate: dict) -> dict:
    try:
        from aipe_electrical.analysis.losses import buck_first_order_losses
    except ImportError:
        return {"status": "skipped", "reason": "aipe_electrical is not installed"}
    rise, fall = estimate["t_current_rise"] + estimate["t_voltage_fall"], estimate["t_voltage_rise"] + estimate["t_current_fall"]
    result = buck_first_order_losses(v_in=v_dc, v_out=v_dc / 2.0, i_out=current, f_sw=dev.F_SW, r_ds_on_high=dev.MOSFET.r_on_25,
                                     r_dcr=1e-3, t_rise=rise, t_fall=fall, r_ds_on_low=dev.MOSFET.r_on_25)
    own = (estimate["e_on_overlap"] + estimate["e_off_overlap"]) * dev.F_SW
    return {"status": "executed", "what": "overlap loss 1/2 V I (t_rise + t_fall) f_sw of a hard-switched position",
            "aipe_electrical": dev.q(result.switching, "W"), "this_lab": dev.q(own, "W"),
            "relative_difference": dev.q(dev.core.relative_difference(own, result.switching), "1")}


def analyse(v_dc: float = dev.V_DC, current: float = dev.I_LOAD, r_g: float = dev.R_G_EXT, t_j: float = 25.0,
            l_loop: float = dev.L_LOOP, trace: bool = False, average: bool = True) -> dict:
    device = dev.MOSFET
    t_j = dev.finite("t_j", t_j)
    if not -40.0 <= t_j <= device.t_j_max:
        raise ValueError(f"t_j must lie between -40 and {device.t_j_max:.0f} degC")
    charge = dev.gate_charge(device, v_dc, current, t_j)
    estimate = dev.switching_estimate(device, v_dc, current, r_g, t_j)
    on, off = dev.simulate("on", device, v_dc, current, r_g, t_j, l_loop), dev.simulate("off", device, v_dc, current, r_g, t_j, l_loop)
    quiet = dev.simulate("on", device, v_dc, 1e-3 * current, r_g, t_j, l_loop).metrics["e_channel"]
    q_oss = device.q_oss(v_dc)
    if abs(quiet - q_oss * v_dc) > 0.02 * q_oss * v_dc:
        raise ValueError("internal check failed: turn-on loss at zero current differs from Q_oss V_dc")
    e_on, e_off = on.metrics["e_channel"], off.metrics["e_channel"]
    reach = next(k for k, i in enumerate(on.i_drain) if i >= current)
    igbt_on, igbt_off = dev.IGBT.switching_energy(v_dc, current)
    result = {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"dc_link_voltage": dev.q(v_dc, "V"), "load_current": dev.q(current, "A"),
                   "external_gate_resistance": dev.q(r_g, "Ohm"), "junction_temperature": dev.q(t_j, "degC"),
                   "loop_inductance": dev.q(l_loop, "H")},
        "device": dev.device_inputs(device),
        "gate_charge": {"plateau_voltage": dev.q(charge["plateau"], "V"), "threshold_voltage": dev.q(device.v_th(t_j), "V"),
                        "q_gs": dev.q(charge["q_gs"], "C"), "q_gd": dev.q(charge["q_gd"], "C"), "q_g": dev.q(charge["q_g"], "C")},
        "estimate": {
            "gate_resistance_total": dev.q(estimate["gate_resistance_total"], "Ohm"),
            "gate_current_at_plateau_on": dev.q(estimate["gate_current_on"], "A"),
            "gate_current_at_plateau_off": dev.q(estimate["gate_current_off"], "A"),
            "gate_time_constant": dev.q(estimate["gate_resistance_total"] * device.c_iss(v_dc), "s"),
            "input_capacitance": dev.q(device.c_iss(v_dc), "F"),
            "turn_on": {"delay": dev.q(estimate["t_delay_on"], "s"), "current_rise": dev.q(estimate["t_current_rise"], "s"),
                        "voltage_fall": dev.q(estimate["t_voltage_fall"], "s"), "dv_dt": dev.q(estimate["dv_dt_on"], "V/s"),
                        "overlap_energy": dev.q(estimate["e_on_overlap"], "J"),
                        "energy_with_capacitive_part": dev.q(estimate["e_on_overlap"] + estimate["e_on_capacitive"], "J")},
            "turn_off": {"delay": dev.q(estimate["t_delay_off"], "s"), "voltage_rise": dev.q(estimate["t_voltage_rise"], "s"),
                         "current_fall": dev.q(estimate["t_current_fall"], "s"), "dv_dt": dev.q(estimate["dv_dt_off"], "V/s"),
                         "overlap_energy": dev.q(estimate["e_off_overlap"], "J")},
        },
        "circuit_model": {"turn_on": event_block(on.metrics), "turn_off": event_block(off.metrics),
                          "turn_on_drain_voltage_when_current_reaches_load": dev.q(on.v_ds[reach], "V"),
                          "turn_on_current_above_load_at_peak": dev.q(on.metrics["i_drain_peak"] - current, "A"),
                          "turn_on_against_gate_resistance": [turn_on_row(r, v_dc, current, t_j, l_loop) for r in GATE_RESISTANCES],
                          "energy_per_switching_period": dev.q(e_on + e_off, "J"),
                          "loss_at_this_current": dev.q((e_on + e_off) * dev.F_SW, "W")},
        "comparison": {
            "turn_on_model_over_estimate": dev.q(e_on / (estimate["e_on_overlap"] + estimate["e_on_capacitive"]), "1"),
            "turn_off_model_over_estimate": dev.q(e_off / estimate["e_off_overlap"], "1"),
            "why": "At turn-off part of the load current charges the output capacitances instead of flowing through the channel; "
                   "that energy is stored, and lost at the next turn-on.",
        },
        "capacitive": {"q_oss": dev.q(q_oss, "C"), "e_oss": dev.q(device.e_oss(v_dc), "J"),
                       "turn_on_loss_of_a_leg": dev.q(q_oss * v_dc, "J"),
                       "turn_on_loss_at_zero_current_from_model": dev.q(quiet, "J")},
        "igbt": {"turn_on_energy": dev.q(igbt_on, "J"), "turn_off_energy": dev.q(igbt_off, "J"),
                 "energy_per_switching_period": dev.q(igbt_on + igbt_off, "J"),
                 "ratio_to_mosfet": dev.q((igbt_on + igbt_off) / (e_on + e_off), "1"),
                 "note": "Reference energies scaled in proportion to voltage and current."},
        "aipe_electrical": aipe_comparison(v_dc, current, estimate),
        "assumptions": [dev.DEVICE_NOTE, "Constant load current during the event; ideal freewheeling diode with the output capacitance of an identical device.",
                        "Loop inductance and loop resistance are assumed values."],
        "limitations": ["No reverse recovery, no common-source or gate-loop inductance, no self-heating. " + dev.COMMON_LIMITATIONS[0]],
    }
    if average:
        result["inverter_average"] = inverter_average(v_dc, r_g, t_j, l_loop)
    if trace:
        result["traces"] = {name: {"time": dev.q(list(e.time), "s"), "v_gs": dev.q(list(e.v_gs), "V"), "v_ds": dev.q(list(e.v_ds), "V"),
                                   "i_drain": dev.q(list(e.i_drain), "A"), "i_channel": dev.q(list(e.i_channel), "A")}
                            for name, e in (("turn_on", on), ("turn_off", off))}
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v-dc", type=float, default=dev.V_DC, help="DC-link voltage in V (default: %(default)s)")
    parser.add_argument("--current", type=float, default=dev.I_LOAD, help="load current in A (default: 22.68)")
    parser.add_argument("--r-g", type=float, default=dev.R_G_EXT, help="external gate resistance in Ohm (default: %(default)s)")
    parser.add_argument("--t-j", type=float, default=25.0, help="junction temperature in degC (default: %(default)s)")
    parser.add_argument("--l-loop", type=float, default=dev.L_LOOP, help="loop inductance in H (default: %(default)s)")
    parser.add_argument("--trace", action="store_true", help="also print the time traces")
    parser.add_argument("--no-average", action="store_true", help="skip the average over the inverter current")
    args = parser.parse_args()
    return analyse(args.v_dc, args.current, args.r_g, args.t_j, args.l_loop, args.trace, not args.no_average)


if __name__ == "__main__":
    dev.run_cli(main)
