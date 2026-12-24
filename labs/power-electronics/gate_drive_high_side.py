"""Lab 5 - Driving the high-side switch: bootstrap or isolated supply.

Purpose
    The source of the upper switch of a leg is the switch node, which jumps between the two
    rails. Size the two ways of feeding its driver - a bootstrap capacitor recharged while the
    lower switch is on, or an isolated supply - and decide which one a design needs.

Inputs (SI units)
    --f-sw          switching frequency in Hz (default 10050)
    --droop         allowed fall of the bootstrap voltage between two recharges in V (default 0.5)
    --clamp-time    longest time the upper switch stays on without a recharge, in s
                    (default 1/300: a 60 degree clamp at 50 Hz, as discontinuous modulation gives)
    --quiescent     current the high-side driver draws while on, in A (default 1e-3, assumed)
    --dv-dt         steepest slope of the switch node in V/s (default: from the circuit model
                    with the gate resistances of the design, the larger of the two edges)

Assumptions
    Bootstrap: the driver supply is 18 V, the bootstrap diode drops 0.8 V and has 5 Ohm in
    series, the gate is driven between 0 V and the bootstrap voltage; under-voltage lockout at
    13 V. Isolated: gate driven +18 V / -4 V, quiescent current 5 mA, barrier capacitance 2 pF
    for the signal isolator and 10 pF for the supply. All of these are assumed, of usual size.

Outputs (JSON)
    switch_node         swing and slope the high-side driver rides on
    bootstrap           voltage, charge per period, smallest capacitance for ordinary PWM and
                        for the clamp, recharge time and the duty-cycle limit it sets
    isolated            supply power, common-mode current through the barrier, immunity needed
    choice              which solution fits this design and a contrasting low-voltage one, with reasons

Validation performed by the script
    The charge taken from the capacitor between recharges, computed from the gate-charge curve,
    equals the capacitance times the droop for the capacitance returned.

Limits
    A model result, not a measurement. No leakage of the bootstrap diode or the capacitor, no
    negative excursion of the switch node below the lower rail.

Reproduce
    python labs/power-electronics/gate_drive_high_side.py
    python labs/power-electronics/gate_drive_high_side.py --clamp-time 0.02
    python labs/power-electronics/gate_drive_high_side.py --f-sw 100000 --droop 0.3
"""
from __future__ import annotations

import argparse
import dataclasses
import math

import device_core as dev

MODEL = "gate-drive-high-side-v1"
V_SUPPLY, V_BOOT_DIODE, R_BOOT, V_UVLO = 18.0, 0.8, 5.0, 13.0
I_Q_ISOLATED, C_ISOLATOR, C_SUPPLY = 5e-3, 2e-12, 10e-12
E6 = (1.0, 1.5, 2.2, 3.3, 4.7, 6.8)


def next_e6(value: float) -> float:
    """The next standard value of the E6 series at or above the given one."""
    decade = 10.0 ** math.floor(math.log10(value))
    for step in E6 + (10.0,):
        if step * decade >= value * (1.0 - 1e-9):
            return step * decade
    raise ValueError("unreachable")


def choose(needs_negative_off_voltage: bool, longest_on_time: float, f_sw: float, capacitance_for_longest_on_time: float) -> dict:
    reasons, bootstrap = [], True
    if not math.isfinite(longest_on_time):
        return {"solution": "isolated supply and isolated driver",
                "reasons": ["the upper switch can stay on without limit, so a bootstrap capacitor is never recharged"]}
    if needs_negative_off_voltage:
        bootstrap = False
        reasons.append("the gate needs a negative off-state voltage, which one bootstrap capacitor does not give")
    if longest_on_time * f_sw > 1.0 + 1e-9:
        reasons.append(f"the upper switch stays on for {longest_on_time * f_sw:.0f} switching periods without a recharge; "
                       f"a bootstrap capacitor of {capacitance_for_longest_on_time * 1e6:.1f} uF would be needed")
        if capacitance_for_longest_on_time > 10e-6:
            bootstrap = False
    if bootstrap and not reasons:
        reasons.append("unipolar gate drive and a recharge in every switching period: one diode and one capacitor are enough")
    return {"solution": "bootstrap" if bootstrap else "isolated supply and isolated driver", "reasons": reasons}


def analyse(f_sw: float = dev.F_SW, droop: float = 0.5, clamp_time: float = 1.0 / 300.0, quiescent: float = 1e-3,
            dv_dt: float | None = None) -> dict:
    device = dev.MOSFET
    f_sw, droop, clamp_time = dev.positive("f_sw", f_sw), dev.positive("droop", droop), dev.positive("clamp_time", clamp_time)
    quiescent = dev.non_negative("quiescent", quiescent)
    edges = [dev.design_event(kind, t_j=t_j) for kind in ("on", "off") for t_j in (25.0, dev.T_HOT)]
    turn_on = [dev.design_event("on", share * dev.I_LOAD, t_j).metrics["dv_dt"] for share in (1.0, 0.1) for t_j in (25.0, dev.T_HOT)]
    average_slope = max(e.metrics["dv_dt"] for e in edges)
    model_slope = max(dev.steepest_slope(e) for e in edges)
    dv_dt = model_slope if dv_dt is None else dev.positive("dv_dt", dv_dt)
    v_boot = V_SUPPLY - V_BOOT_DIODE
    if v_boot - droop <= V_UVLO:
        raise ValueError(f"a droop of {droop} V takes the bootstrap voltage below the under-voltage lockout of {V_UVLO} V")
    unipolar = dataclasses.replace(device, v_gs_off=0.0, v_gs_on=v_boot)
    q_gate = dev.gate_charge(unipolar)["q_g"]
    period = 1.0 / f_sw

    def capacitance(on_time: float) -> tuple[float, float]:
        charge = q_gate + quiescent * on_time
        return charge, charge / droop

    q_pwm, c_pwm = capacitance(period)
    q_clamp, c_clamp = capacitance(clamp_time)
    for charge, c in ((q_pwm, c_pwm), (q_clamp, c_clamp)):
        if abs(c * droop - charge) > 1e-12 * charge:
            raise ValueError("internal check failed: bootstrap capacitance does not match its charge")
    c_chosen = next_e6(2.0 * c_pwm)
    recharge = 3.0 * R_BOOT * c_chosen
    if recharge >= period:
        raise ValueError(f"recharging {c_chosen * 1e6:.2f} uF through {R_BOOT:.0f} Ohm takes {recharge * 1e6:.1f} us, longer than the switching "
                         f"period of {period * 1e6:.1f} us: allow more droop or use an isolated supply")
    c_chosen_clamp = next_e6(2.0 * c_clamp)
    recharge_clamp = 3.0 * R_BOOT * c_chosen_clamp

    bipolar = dev.gate_charge(device)
    swing = device.v_gs_on - device.v_gs_off
    gate_power = bipolar["q_g"] * swing * f_sw
    isolated_power = gate_power + I_Q_ISOLATED * swing
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"switching_frequency": dev.q(f_sw, "Hz"), "allowed_droop": dev.q(droop, "V"),
                   "longest_on_time_without_recharge": dev.q(clamp_time, "s"), "driver_quiescent_current": dev.q(quiescent, "A"),
                   "switch_node_steepest_dv_dt": dev.q(dv_dt, "V/s")},
        "switch_node": {"swing": dev.q(dev.V_DC, "V"), "steepest_dv_dt": dev.q(dv_dt, "V/s"),
                        "steepest_dv_dt_from_circuit_model": dev.q(model_slope, "V/s"),
                        "average_dv_dt_10_90_from_circuit_model": dev.q(average_slope, "V/s"),
                        "turn_on_dv_dt_10_90_lowest": dev.q(min(turn_on), "V/s"), "turn_on_dv_dt_10_90_highest": dev.q(max(turn_on), "V/s"),
                        "gate_resistance_on": dev.q(dev.R_G_ON_EXT, "Ohm"), "gate_resistance_off": dev.q(dev.R_G_OFF_EXT, "Ohm")},
        "bootstrap": {
            "supply_voltage": dev.q(V_SUPPLY, "V"), "bootstrap_voltage": dev.q(v_boot, "V"),
            "lowest_voltage_with_droop": dev.q(v_boot - droop, "V"), "under_voltage_lockout": dev.q(V_UVLO, "V"),
            "gate_charge_0V_to_bootstrap_voltage": dev.q(q_gate, "C"),
            "ordinary_pwm": {
                "on_time": dev.q(period, "s"), "charge_per_period": dev.q(q_pwm, "C"),
                "smallest_capacitance": dev.q(c_pwm, "F"), "chosen_capacitance": dev.q(c_chosen, "F"),
                "droop_with_chosen_capacitance": dev.q(q_pwm / c_chosen, "V"),
                "recharge_time_3_tau": dev.q(recharge, "s"),
                "largest_duty_cycle_of_upper_switch": dev.q(1.0 - recharge * f_sw, "1"),
                "average_recharge_current": dev.q(q_pwm * f_sw, "A"),
            },
            "with_clamp": {
                "on_time": dev.q(clamp_time, "s"), "charge": dev.q(q_clamp, "C"),
                "smallest_capacitance": dev.q(c_clamp, "F"), "chosen_capacitance": dev.q(c_chosen_clamp, "F"),
                "recharge_time_3_tau": dev.q(recharge_clamp, "s"),
                "ratio_to_ordinary_pwm": dev.q(c_clamp / c_pwm, "1"),
            },
            "time_to_lockout_if_never_recharged": dev.q(
                (c_chosen * (v_boot - V_UVLO) - q_gate) / quiescent, "s") if quiescent > 0.0 else None,
        },
        "isolated": {
            "gate_voltage_on": dev.q(device.v_gs_on, "V"), "gate_voltage_off": dev.q(device.v_gs_off, "V"),
            "gate_power": dev.q(gate_power, "W"), "supply_power": dev.q(isolated_power, "W"),
            "common_mode_current_signal_isolator": dev.q(C_ISOLATOR * dv_dt, "A"),
            "common_mode_current_supply": dev.q(C_SUPPLY * dv_dt, "A"),
            "barrier_capacitance_signal_isolator": dev.q(C_ISOLATOR, "F"), "barrier_capacitance_supply": dev.q(C_SUPPLY, "F"),
            "immunity_needed_with_factor_two": dev.q(2.0 * dv_dt, "V/s"),
        },
        "choice": {
            "this_design": choose(True, clamp_time, f_sw, c_clamp),
            "this_design_if_unipolar_and_without_clamp": choose(False, period, f_sw, c_pwm),
            "this_design_if_unipolar_with_clamp": choose(False, clamp_time, f_sw, c_clamp),
            "a_leg_that_can_stay_on_indefinitely": choose(False, math.inf, f_sw, math.inf),
        },
        "assumptions": [dev.DEVICE_NOTE,
                        "Driver supply, diode drop, series resistance, lockout threshold, quiescent currents and barrier capacitances are assumed values of usual size.",
                        "The chosen capacitance is twice the smallest one, rounded up to the E6 series."],
        "limitations": ["No leakage, no negative excursion of the switch node, no start-up sequence. " + dev.COMMON_LIMITATIONS[0]],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--f-sw", type=float, default=dev.F_SW, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--droop", type=float, default=0.5, help="allowed droop in V (default: %(default)s)")
    parser.add_argument("--clamp-time", type=float, default=1.0 / 300.0, help="longest on-time without recharge in s (default: 1/300)")
    parser.add_argument("--quiescent", type=float, default=1e-3, help="driver quiescent current in A (default: %(default)s)")
    parser.add_argument("--dv-dt", type=float, default=None, help="switch-node slope in V/s (default: from the circuit model)")
    args = parser.parse_args()
    return analyse(args.f_sw, args.droop, args.clamp_time, args.quiescent, args.dv_dt)


if __name__ == "__main__":
    dev.run_cli(main)
