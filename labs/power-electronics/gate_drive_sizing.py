"""Lab 4 - What a gate driver must do: gate resistance, peak current and drive power.

Purpose
    Size the gate drive of the representative MOSFET in the 10 kW inverter: the power the
    driver supplies, the peak current it must deliver, and the gate resistances for a wanted
    voltage slope - one for turn-on and one for turn-off - with what the choice costs in
    switching energy and what it does to the voltage overshoot.

Inputs (SI units)
    --dv-dt         wanted voltage slope in V/s, for both edges (default 20e9, i.e. 20 V/ns)
    --f-sw          switching frequency in Hz (default 10050)
    --v-dc, --current, --t-j, --l-loop   as in device_switching.py

Assumptions
    See device_core.py. The driver is an ideal voltage step behind the gate resistance; its own
    output resistance counts as part of the external resistance. The wanted slope is a design
    input (set by the insulation of the load, by interference limits, or by the driver's
    common-mode immunity); the default is an assumed value.

Outputs (JSON)
    drive_power     gate charge, drive power and where it is dissipated
    peak_current    peak gate current for the reference gate resistance, and for a row of
                    resistances the peak and the gate current while the drain voltage falls
    sweep           slopes, energies, overshoot and peak current of the circuit model for a row
                    of external gate resistances
    sizing          the external resistance for the wanted slope at turn-on and at turn-off,
                    the result of the circuit model with those two, and the cost against the
                    reference design
    overshoot       turn-off peak voltage against the blocking voltage

Validation performed by the script
    The sized resistances are confirmed by running the circuit model with them: the slopes
    must meet the wanted value within 3 %. Drive power equals the driver energy of the two
    integrated events times the frequency within 3 %.

Limits
    A model result, not a measurement. Without common-source inductance the model overstates
    how fast the current can change at low gate resistance. Slopes are 10 to 90 % values; the
    resistances are sized at the given current and temperature, and the lab reports how the
    turn-on slope differs at a tenth of the current and when hot.

Reproduce
    python labs/power-electronics/gate_drive_sizing.py
    python labs/power-electronics/gate_drive_sizing.py --dv-dt 10e9
    python labs/power-electronics/gate_drive_sizing.py --f-sw 50000
"""
from __future__ import annotations

import argparse
import math

import device_core as dev

MODEL = "gate-drive-sizing-v1"
SWEEP = (2.0, 5.0, 10.0, 20.0, 33.0, 47.0)
# External gate resistances in Ohm the figure of the gate current steps through: the first attempt and the sized
# turn-on resistance among them.
GATE_CURRENT_STEPS = (5.0, 7.5, dev.R_G_EXT, 13.0, dev.R_G_ON_EXT, 23.0, 30.0)


def row(r_g: float, v_dc: float, current: float, t_j: float, l_loop: float) -> dict:
    on = dev.simulate("on", dev.MOSFET, v_dc, current, r_g, t_j, l_loop).metrics
    off = dev.simulate("off", dev.MOSFET, v_dc, current, r_g, t_j, l_loop).metrics
    return {"r_g": r_g, "dv_dt_on": on["dv_dt"], "dv_dt_off": off["dv_dt"], "di_dt_on": on["di_dt"], "di_dt_off": off["di_dt"],
            "e_on": on["e_channel"], "e_off": off["e_channel"], "v_peak": off["v_ds_peak"], "i_peak": on["i_drain_peak"],
            "e_driver": on["e_driver"] + off["e_driver"]}


def gate_current_row(r_g: float, v_dc: float, current: float, t_j: float, l_loop: float) -> dict:
    """The gate current of a turn-on with the given external gate resistance: its peak and its value while the drain voltage falls."""
    device = dev.MOSFET
    event = dev.simulate("on", device, v_dc, current, r_g, t_j, l_loop)
    times = dev.turn_on_times(event, device, v_dc, current, t_j)
    return {
        "external_gate_resistance": dev.q(r_g, "Ohm"), "total_gate_resistance": dev.q(r_g + device.r_g_int, "Ohm"),
        "peak_gate_current": dev.q((device.v_gs_on - device.v_gs_off) / (r_g + device.r_g_int), "A"),
        "gate_current_while_voltage_falls_from_model": dev.q(times["gate_current_while_voltage_falls"], "A"),
        "voltage_starts_to_fall_after": dev.q(times["current_at_load"], "s"),
        "voltage_fallen_to_5_percent_after": dev.q(times["voltage_fallen"], "s"),
    }


def solve_resistance(kind: str, target: float, v_dc: float, current: float, t_j: float, l_loop: float) -> float:
    """External gate resistance at which the circuit model gives the wanted slope.

    The slope falls as the resistance grows (where the edge rings against the loop inductance the
    fall is uneven, and the first resistance found is returned). Starting from the estimate "slope in inverse
    proportion to resistance", the root is bracketed and then closed in by bisection on the
    logarithm of the resistance.
    """
    def slope(r_g: float) -> float:
        return dev.simulate(kind, dev.MOSFET, v_dc, current, r_g, t_j, l_loop).metrics["dv_dt"]

    low_limit, high_limit = 0.5, 200.0
    guess = min(max(dev.R_G_EXT * slope(dev.R_G_EXT) / target, low_limit), high_limit)
    low = high = guess
    while slope(low) < target:          # too slow: less resistance
        if low <= low_limit:
            raise ValueError(f"even with {low_limit} Ohm the turn-{kind} edge is slower than the wanted slope")
        low = max(low / 1.5, low_limit)
    while slope(high) > target:         # too fast: more resistance
        if high >= high_limit:
            raise ValueError(f"even with {high_limit} Ohm the turn-{kind} edge is faster than the wanted slope")
        high = min(high * 1.5, high_limit)
    for _ in range(40):
        mid = math.sqrt(low * high)
        value = slope(mid)
        if abs(value - target) <= 0.001 * target:
            return mid
        if value > target:
            low = mid
        else:
            high = mid
    return math.sqrt(low * high)


def analyse(dv_dt: float = 20e9, f_sw: float = dev.F_SW, v_dc: float = dev.V_DC, current: float = dev.I_LOAD, t_j: float = 25.0,
            l_loop: float = dev.L_LOOP) -> dict:
    device = dev.MOSFET
    dv_dt, f_sw = dev.positive("dv_dt", dv_dt), dev.positive("f_sw", f_sw)
    charge = dev.gate_charge(device, v_dc, current, t_j)
    swing = device.v_gs_on - device.v_gs_off
    power = charge["q_g"] * swing * f_sw
    r_total = dev.R_G_EXT + device.r_g_int
    reference = row(dev.R_G_EXT, v_dc, current, t_j, l_loop)
    if abs(reference["e_driver"] * f_sw - power) > 0.03 * power:
        raise ValueError("internal check failed: driver energy of the model differs from Q_g times the gate swing")
    sweep = [row(r, v_dc, current, t_j, l_loop) for r in SWEEP]
    r_on = solve_resistance("on", dv_dt, v_dc, current, t_j, l_loop)
    r_off = solve_resistance("off", dv_dt, v_dc, current, t_j, l_loop)
    on = dev.simulate("on", device, v_dc, current, r_on, t_j, l_loop).metrics
    off = dev.simulate("off", device, v_dc, current, r_off, t_j, l_loop).metrics
    for name, metrics in (("on", on), ("off", off)):
        if abs(metrics["dv_dt"] - dv_dt) > 0.03 * dv_dt:
            raise ValueError(f"internal check failed: the sized turn-{name} resistance misses the wanted slope")
    estimate = dev.switching_estimate(device, v_dc, current, dev.R_G_EXT, t_j)
    # First value from the gate charge alone: the plateau current that moves Q_GD in the wanted time.
    first_gate_current = charge["q_gd"] * dv_dt / v_dc
    first_total = (device.v_gs_on - charge["plateau"]) / first_gate_current
    # Gate current of the circuit model while the drain voltage falls (first attempt, turn-on).
    event = dev.simulate("on", device, v_dc, current, dev.R_G_EXT, t_j, l_loop)
    falling = [i for i, v, d in zip(event.i_gate, event.v_ds, event.i_drain) if d >= current and v > 0.05 * v_dc]
    model_gate_current = sum(falling) / len(falling)
    # The sizing holds at the stated current and temperature; the turn-on edge is steeper at low current and when hot.
    standard = v_dc == dev.V_DC and l_loop == dev.L_LOOP and current == dev.I_LOAD
    design = standard and t_j == 25.0 and dv_dt == 20e9
    r_check = dev.R_G_ON_EXT if design else r_on      # the rounded value the later labs build on
    low_current = dev.simulate("on", device, v_dc, 0.1 * current, r_check, t_j, l_loop).metrics["dv_dt"]
    hot = dev.simulate("on", device, v_dc, current, r_check, dev.T_HOT, l_loop).metrics["dv_dt"]
    average = {name: dev.average_switching_energy(a, b, t_j)["mean"] * f_sw
               for name, (a, b) in (("first", (dev.R_G_EXT, dev.R_G_EXT)), ("sized", (r_on, r_off)))} if standard else None
    if standard and t_j == 25.0 and dv_dt == 20e9 and (abs(r_on - dev.R_G_ON_EXT) > 0.1 or abs(r_off - dev.R_G_OFF_EXT) > 0.1):
        raise ValueError("internal check failed: the design resistances in device_core.py are not what this lab sizes")
    e_reference, e_sized = reference["e_on"] + reference["e_off"], on["e_channel"] + off["e_channel"]
    limit = 0.8 * device.v_rated
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"wanted_dv_dt": dev.q(dv_dt, "V/s"), "switching_frequency": dev.q(f_sw, "Hz"), "dc_link_voltage": dev.q(v_dc, "V"),
                   "load_current": dev.q(current, "A"), "junction_temperature": dev.q(t_j, "degC"), "loop_inductance": dev.q(l_loop, "H")},
        "device": dev.device_inputs(device),
        "drive_power": {
            "gate_charge": dev.q(charge["q_g"], "C"), "gate_voltage_swing": dev.q(swing, "V"),
            "energy_per_period": dev.q(charge["q_g"] * swing, "J"), "power": dev.q(power, "W"),
            "average_supply_current": dev.q(charge["q_g"] * f_sw, "A"),
            "share_in_external_resistance": dev.q(dev.R_G_EXT / r_total, "1"),
            "share_inside_the_device": dev.q(device.r_g_int / r_total, "1"),
            "power_at_ten_times_the_frequency": dev.q(10.0 * power, "W"),
        },
        "peak_current": {
            "reference_external_resistance": dev.q(dev.R_G_EXT, "Ohm"), "total_gate_resistance": dev.q(r_total, "Ohm"),
            "peak_gate_current": dev.q(swing / r_total, "A"),
            "gate_current_at_plateau_on": dev.q(estimate["gate_current_on"], "A"),
            "gate_current_at_plateau_off": dev.q(estimate["gate_current_off"], "A"),
            "gate_current_while_voltage_falls_from_model": dev.q(model_gate_current, "A"),
            "against_gate_resistance": [gate_current_row(r, v_dc, current, t_j, l_loop) for r in GATE_CURRENT_STEPS],
        },
        "sweep": [{"external_gate_resistance": dev.q(r["r_g"], "Ohm"), "dv_dt_on": dev.q(r["dv_dt_on"], "V/s"),
                   "dv_dt_off": dev.q(r["dv_dt_off"], "V/s"), "di_dt_on": dev.q(r["di_dt_on"], "A/s"),
                   "turn_on_energy": dev.q(r["e_on"], "J"), "turn_off_energy": dev.q(r["e_off"], "J"),
                   "energy_per_period": dev.q(r["e_on"] + r["e_off"], "J"),
                   "turn_off_peak_voltage": dev.q(r["v_peak"], "V"), "turn_on_peak_current": dev.q(r["i_peak"], "A")} for r in sweep],
        "sizing": {
            "first_value_from_gate_charge": {
                "voltage_transition_time": dev.q(v_dc / dv_dt, "s"), "plateau_gate_current": dev.q(first_gate_current, "A"),
                "total_gate_resistance": dev.q(first_total, "Ohm"), "external_gate_resistance": dev.q(first_total - device.r_g_int, "Ohm"),
            },
            "turn_on_resistance": dev.q(r_on, "Ohm"), "turn_off_resistance": dev.q(r_off, "Ohm"),
            "dv_dt_on": dev.q(on["dv_dt"], "V/s"), "dv_dt_off": dev.q(off["dv_dt"], "V/s"),
            "peak_source_current": dev.q(swing / (r_on + device.r_g_int), "A"),
            "peak_sink_current": dev.q(swing / (r_off + device.r_g_int), "A"),
            "turn_on_energy": dev.q(on["e_channel"], "J"), "turn_off_energy": dev.q(off["e_channel"], "J"),
            "energy_per_period": dev.q(e_sized, "J"), "energy_per_period_reference": dev.q(e_reference, "J"),
            "energy_ratio_to_reference": dev.q(e_sized / e_reference, "1"),
            "loss_at_this_current": dev.q(e_sized * f_sw, "W"), "loss_at_this_current_reference": dev.q(e_reference * f_sw, "W"),
            "turn_on_dv_dt_at_a_tenth_of_the_current": dev.q(low_current, "V/s"),
            "turn_on_dv_dt_hot": dev.q(hot, "V/s"),
            "average_switching_loss_of_a_position": dev.q(average["sized"], "W") if average else None,
            "average_switching_loss_of_a_position_reference": dev.q(average["first"], "W") if average else None,
        },
        "overshoot": {
            "turn_off_peak_voltage_reference": dev.q(reference["v_peak"], "V"), "turn_off_peak_voltage_sized": dev.q(off["v_ds_peak"], "V"),
            "overshoot_sized": dev.q(off["v_ds_peak"] - v_dc, "V"),
            "design_limit_80_percent_of_blocking_voltage": dev.q(limit, "V"),
            "margin_to_design_limit": dev.q(limit - off["v_ds_peak"], "V"),
        },
        "assumptions": [dev.DEVICE_NOTE, "The wanted slope and the 80 % voltage limit are design inputs, assumed here.",
                        "Ideal driver: a voltage step behind the gate resistance."],
        "limitations": ["No common-source inductance and no gate-loop inductance. " + dev.COMMON_LIMITATIONS[0]],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dv-dt", type=float, default=20e9, help="wanted voltage slope in V/s (default: %(default)s)")
    parser.add_argument("--f-sw", type=float, default=dev.F_SW, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--v-dc", type=float, default=dev.V_DC, help="DC-link voltage in V (default: %(default)s)")
    parser.add_argument("--current", type=float, default=dev.I_LOAD, help="load current in A (default: 22.68)")
    parser.add_argument("--t-j", type=float, default=25.0, help="junction temperature in degC (default: %(default)s)")
    parser.add_argument("--l-loop", type=float, default=dev.L_LOOP, help="loop inductance in H (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.dv_dt, args.f_sw, args.v_dc, args.current, args.t_j, args.l_loop)


if __name__ == "__main__":
    dev.run_cli(main)
