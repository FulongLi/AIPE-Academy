"""Lab 6 - Dead time, parasitic turn-on and short-circuit protection of one leg.

Purpose
    Three things a gate drive must get right beyond switching the device: the dead time between
    the two switches of a leg and what it costs, the gate voltage that the rising drain voltage
    induces on the switch that is off, and the time available to detect a short circuit and to
    turn it off without exceeding the blocking voltage.

Inputs (SI units)
    --dead-time     dead time in s (default 150e-9)
    --mismatch      spread of driver propagation delays in s (default 25e-9, assumed)
    --blanking      time the short-circuit detection ignores after turn-on, in s (default 300e-9)
    --t-hot         hot junction temperature in degC (default 150)

Assumptions
    See device_core.py. The gate resistances are those of the design sized in
    gate_drive_sizing.py: 17.3 Ohm for turn-on and 17.7 Ohm for turn-off. The dead-time voltage error assumes that the current keeps its sign and
    is large enough to move the switch node within the dead time. The induced gate voltage is
    computed for the switch that is off, with the voltage across it taken from the circuit
    model of the other switch turning on. Detection threshold, filter and driver delay are
    assumed values; the short-circuit withstand time is an assumed datasheet figure.

Outputs (JSON)
    timing          when the channel of the outgoing switch is off and when the incoming one
                    starts to conduct, cold and hot, and the smallest safe dead time
    cost            voltage error, fifth-harmonic current and diode loss caused by the dead time,
                    for the chosen value, for 2 us, and for a row of dead times from 150 ns upwards
    induced_gate_voltage    peak gate voltage of the off switch for several off-state
                    resistances and off-state voltages, against the threshold when hot
    short_circuit   current, power, the detection time budget and the gate resistance for a
                    soft turn-off

Validation performed by the script
    With the chosen dead time the two channels never conduct together in the model (the
    outgoing channel is off before the incoming gate reaches threshold); the induced gate
    voltage never exceeds what the whole gate-drain charge would cause on an open gate.

Limits
    A model result, not a measurement. No common-source inductance, which in practice adds to
    the induced gate voltage.

Reproduce
    python labs/power-electronics/gate_drive_dead_time.py
    python labs/power-electronics/gate_drive_dead_time.py --dead-time 2e-6
    python labs/power-electronics/gate_drive_dead_time.py --blanking 3e-6
"""
from __future__ import annotations

import argparse
import math

import device_core as dev

MODEL = "gate-drive-dead-time-v1"
V_DESAT, T_FILTER, T_DRIVER = 9.0, 100e-9, 50e-9
VOLTAGE_LIMIT_SHARE = 0.8
# Dead times in s the figure of the lesson steps through, from the one the design takes upwards: a shorter one is
# refused, because both channels of the leg would conduct together.
DEAD_TIME_STEPS = (150e-9, 200e-9, 300e-9, 400e-9, 500e-9, 600e-9)


def channel_off_time(event: dev.Event, current: float) -> float:
    """Time after the turn-off command at which the channel current has fallen below 1 % of the load current."""
    last = 0.0
    for t, i in zip(event.time, event.i_channel):
        if i > 0.01 * current:
            last = t
    return last


def threshold_time(event: dev.Event, threshold: float) -> float:
    """Time after the turn-on command at which the gate reaches the threshold voltage."""
    for k in range(1, len(event.time)):
        if event.v_gs[k] >= threshold:
            a, b = event.v_gs[k - 1], event.v_gs[k]
            return event.time[k - 1] + (event.time[k] - event.time[k - 1]) * (threshold - a) / (b - a)
    raise ValueError("internal check failed: the gate never reaches threshold")


def timing(t_hot: float, mismatch: float) -> dict:
    device, rows = dev.MOSFET, []
    for t_j in (25.0, t_hot):
        for share in (1.0, 0.1):
            current = share * dev.I_LOAD
            off, on = dev.design_event("off", current, t_j), dev.design_event("on", current, t_j)
            rows.append({"t_j": t_j, "current": current, "channel_off": channel_off_time(off, current),
                         "threshold_on": threshold_time(on, device.v_th(t_j))})
    worst = max(r["channel_off"] for r in rows) - min(r["threshold_on"] for r in rows)
    return {"rows": rows, "overlap_without_dead_time": worst, "minimum": worst + mismatch}


def cost(dead_time: float, t_hot: float) -> dict:
    op, device = dev.INVERTER, dev.MOSFET
    error = op.v_dc * dead_time * op.f_sw
    fundamental = 4.0 / math.pi * error
    bridge = abs(op.bridge_phasor)
    fifth_voltage = fundamental / 5.0
    fifth_current = fifth_voltage / (5.0 * op.omega * op.l_phase)
    peak = op.current_peak
    diode_loss = 2.0 * dead_time * op.f_sw * (device.diode_v0 * 2.0 * peak / math.pi
                                               + (device.diode_r - device.r_on(t_hot)) * peak * peak / 2.0)
    return {
        "dead_time": dev.q(dead_time, "s"), "share_of_switching_period": dev.q(dead_time * op.f_sw, "1"),
        "average_voltage_error_per_period": dev.q(error, "V"),
        "fundamental_voltage_error_peak": dev.q(fundamental, "V"),
        "fundamental_error_over_bridge_voltage": dev.q(fundamental / bridge, "1"),
        "fifth_harmonic_voltage_peak": dev.q(fifth_voltage, "V"),
        "fifth_harmonic_current_peak": dev.q(fifth_current, "A"),
        "fifth_harmonic_current_over_fundamental": dev.q(fifth_current / peak, "1"),
        "extra_diode_loss_per_leg": dev.q(diode_loss, "W"),
        "current_below_which_the_node_is_not_moved_in_time": dev.q(2.0 * device.q_oss(op.v_dc) / dead_time, "A"),
    }


def induced_gate_trace(r_off_ext: float, v_off: float, t_j: float) -> tuple[list[float], list[float], float]:
    """Gate voltage against time of the switch that is off, and the steepest slope of the voltage across it."""
    device = dev.MOSFET
    aggressor = dev.design_event("on", dev.I_LOAD, t_j)
    r_g = r_off_ext + device.r_g_int
    time, v_top = aggressor.time, aggressor.v_top
    v_gs, steepest, trace = v_off, 0.0, [v_off]
    for k in range(1, len(time)):
        dt = time[k] - time[k - 1]
        slope = (v_top[k] - v_top[k - 1]) / dt
        steepest = max(steepest, slope)
        sub = max(1, int(math.ceil(dt / 10e-12)))
        h = dt / sub
        for j in range(sub):
            v_ds = v_top[k - 1] + slope * (j + 0.5) * h

            def rate(v: float) -> float:
                c_gd = device.c_gd(v_ds - v)
                return ((v_off - v) / r_g + c_gd * slope) / (device.c_gs + c_gd)

            k1 = rate(v_gs)
            k2 = rate(v_gs + 0.5 * h * k1)
            k3 = rate(v_gs + 0.5 * h * k2)
            k4 = rate(v_gs + h * k3)
            v_gs += h * (k1 + 2.0 * k2 + 2.0 * k3 + k4) / 6.0
        trace.append(v_gs)
    return list(time), trace, steepest


def induced_gate_voltage(r_off_ext: float, v_off: float, t_j: float) -> dict:
    """Peak gate voltage of the switch that is off while the other switch of the leg turns on and the voltage across it rises."""
    device = dev.MOSFET
    _, trace, steepest = induced_gate_trace(r_off_ext, v_off, t_j)
    peak = max(trace)
    v_top_peak = max(dev.design_event("on", dev.I_LOAD, t_j).v_top)
    # No more charge can reach the gate than the gate-drain capacitance passes over the whole voltage swing.
    bound = v_off + (device.q_gd(v_top_peak - v_off) - device.q_gd(-v_off)) / device.c_gs
    if peak > bound + 1e-6:
        raise ValueError("internal check failed: induced gate voltage exceeds what the gate-drain charge can cause")
    threshold = device.v_th(t_j)
    return {
        "off_resistance_external": dev.q(r_off_ext, "Ohm"), "off_voltage": dev.q(v_off, "V"),
        "peak_gate_voltage": dev.q(peak, "V"), "rise_above_off_level": dev.q(peak - v_off, "V"),
        "threshold_when_hot": dev.q(threshold, "V"), "margin_to_threshold": dev.q(threshold - peak, "V"),
        "stays_off": peak < threshold,
        "channel_current_at_the_peak": dev.q(device.saturation_current(peak, t_j), "A"),
        "steepest_voltage_slope": dev.q(steepest, "V/s"),
    }


def short_circuit(blanking: float, t_hot: float) -> dict:
    device = dev.MOSFET
    on, off, v_dc = device.v_gs_on, device.v_gs_off, dev.V_DC
    current_cold = device.saturation_current(on, 25.0)
    current = device.saturation_current(on, t_hot)      # the larger one: the threshold falls with temperature
    threshold = device.v_th(t_hot)
    # Normal turn-on: the drain voltage must be below the detection threshold before the blanking time ends.
    normal = dev.design_event("on", dev.I_LOAD, t_hot)
    below = next(t for t, v in zip(normal.time, normal.v_ds) if v < V_DESAT)
    if blanking <= below:
        raise ValueError(f"a blanking time of {blanking * 1e9:.0f} ns ends before the drain voltage has fallen in a normal turn-on "
                         f"({below * 1e9:.0f} ns): every turn-on would be taken for a fault")
    limit = VOLTAGE_LIMIT_SHARE * device.v_rated
    c_iss = device.c_iss(v_dc)

    def fall(r_total: float) -> tuple[float, float]:
        """Steepest fall of a gate-set current and the time until the gate reaches threshold."""
        tau = r_total * c_iss
        return device.k * (on - threshold) * (on - off) / tau, tau * math.log((on - off) / (threshold - off))

    di_dt_normal, _ = fall(dev.R_G_OFF_EXT + device.r_g_int)
    di_dt_allowed = (limit - v_dc) / dev.L_LOOP
    r_soft_total = device.k * (on - threshold) * (on - off) / (di_dt_allowed * c_iss)
    _, t_soft = fall(r_soft_total)
    reaction = blanking + T_FILTER + T_DRIVER
    total = reaction + t_soft
    withstand = device.short_circuit_withstand
    if total >= withstand:
        raise ValueError(f"from fault to off takes {total * 1e6:.2f} us, not less than the withstand time of {withstand * 1e6:.0f} us: "
                         "the device would not survive a short circuit")
    return {
        "short_circuit_current_25C": dev.q(current_cold, "A"), "short_circuit_current_hot": dev.q(current, "A"),
        "ratio_to_load_current": dev.q(current / dev.I_LOAD, "1"),
        "power_in_the_device": dev.q(v_dc * current, "W"),
        "withstand_time": dev.q(withstand, "s"), "energy_at_withstand_time": dev.q(v_dc * current * withstand, "J"),
        "detection_threshold": dev.q(V_DESAT, "V"),
        "on_state_voltage_at_load_current_hot": dev.q(dev.I_LOAD * device.r_on(t_hot), "V"),
        "drain_voltage_below_threshold_after": dev.q(below, "s"),
        "blanking_time": dev.q(blanking, "s"), "filter_time": dev.q(T_FILTER, "s"), "driver_delay": dev.q(T_DRIVER, "s"),
        "reaction_time": dev.q(reaction, "s"),
        "normal_turn_off": {"total_gate_resistance": dev.q(dev.R_G_OFF_EXT + device.r_g_int, "Ohm"),
                            "current_slope": dev.q(di_dt_normal, "A/s"),
                            "overshoot": dev.q(dev.L_LOOP * di_dt_normal, "V"),
                            "peak_voltage": dev.q(v_dc + dev.L_LOOP * di_dt_normal, "V"),
                            "exceeds_design_limit": v_dc + dev.L_LOOP * di_dt_normal > limit,
                            "exceeds_blocking_voltage": v_dc + dev.L_LOOP * di_dt_normal > device.v_rated},
        "soft_turn_off": {"voltage_limit": dev.q(limit, "V"), "allowed_current_slope": dev.q(di_dt_allowed, "A/s"),
                          "total_gate_resistance": dev.q(r_soft_total, "Ohm"),
                          "external_gate_resistance": dev.q(r_soft_total - device.r_g_int, "Ohm"),
                          "time_until_channel_is_off": dev.q(t_soft, "s")},
        "time_from_fault_to_off": dev.q(total, "s"), "share_of_withstand_time": dev.q(total / withstand, "1"),
        "energy_until_off_upper_bound": dev.q(v_dc * current * total, "J"),
    }


def analyse(dead_time: float = 150e-9, mismatch: float = 25e-9, blanking: float = 300e-9, t_hot: float = dev.T_HOT) -> dict:
    dead_time, blanking = dev.positive("dead_time", dead_time), dev.positive("blanking", blanking)
    mismatch, t_hot = dev.non_negative("mismatch", mismatch), dev.finite("t_hot", t_hot)
    if not 25.0 <= t_hot <= dev.MOSFET.t_j_max:
        raise ValueError(f"t_hot must lie between 25 and {dev.MOSFET.t_j_max:.0f} degC")
    if dead_time * dev.F_SW >= 0.1:
        raise ValueError("the dead time is more than a tenth of the switching period")
    times = timing(t_hot, mismatch)
    if dead_time < times["minimum"]:
        raise ValueError(f"a dead time of {dead_time * 1e9:.0f} ns is below the smallest safe value of {times['minimum'] * 1e9:.0f} ns: "
                         "both channels of the leg would conduct together")
    # External off-state resistance and off-state voltage; 0 Ohm stands for an active clamp at the gate pins.
    cases = [(dev.R_G_OFF_EXT, dev.MOSFET.v_gs_off), (dev.R_G_OFF_EXT, 0.0), (0.0, dev.MOSFET.v_gs_off), (0.0, 0.0)]
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"dead_time": dev.q(dead_time, "s"), "driver_delay_mismatch": dev.q(mismatch, "s"),
                   "blanking_time": dev.q(blanking, "s"), "hot_junction_temperature": dev.q(t_hot, "degC")},
        "device": dev.device_inputs(dev.MOSFET),
        "timing": {
            "cases": [{"junction_temperature": dev.q(r["t_j"], "degC"), "load_current": dev.q(r["current"], "A"),
                       "outgoing_channel_off_after": dev.q(r["channel_off"], "s"),
                       "incoming_gate_at_threshold_after": dev.q(r["threshold_on"], "s")} for r in times["rows"]],
            "overlap_without_dead_time": dev.q(times["overlap_without_dead_time"], "s"),
            "smallest_safe_dead_time": dev.q(times["minimum"], "s"),
            "chosen_dead_time": dev.q(dead_time, "s"), "margin": dev.q(dead_time - times["minimum"], "s"),
        },
        "cost": {"chosen": cost(dead_time, t_hot), "two_microseconds": cost(2e-6, t_hot),
                 "against_dead_time": [cost(t, t_hot) for t in DEAD_TIME_STEPS]},
        "induced_gate_voltage": [induced_gate_voltage(r, v, t_hot) for r, v in cases],
        "short_circuit": short_circuit(blanking, t_hot),
        "assumptions": [dev.DEVICE_NOTE,
                        "Dead-time voltage error: the current keeps its sign and moves the switch node within the dead time.",
                        "Detection threshold, filter time, driver delay, delay mismatch and the withstand time are assumed values.",
                        "Soft turn-off: the current follows the gate voltage; the voltage limit is 80 % of the blocking voltage.",
                        "Gate resistances of the design: 17.3 Ohm for turn-on, 17.7 Ohm for turn-off; 0 Ohm external stands for an active clamp."],
        "limitations": ["No common-source inductance, which adds to the induced gate voltage; no heating during the short circuit. "
                        + dev.COMMON_LIMITATIONS[0]],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dead-time", type=float, default=150e-9, help="dead time in s (default: %(default)s)")
    parser.add_argument("--mismatch", type=float, default=25e-9, help="driver delay mismatch in s (default: %(default)s)")
    parser.add_argument("--blanking", type=float, default=300e-9, help="blanking time in s (default: %(default)s)")
    parser.add_argument("--t-hot", type=float, default=dev.T_HOT, help="hot junction temperature in degC (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.dead_time, args.mismatch, args.blanking, args.t_hot)


if __name__ == "__main__":
    dev.run_cli(main)
