"""Lab - Soft switching: the charge a leg must move, the energy condition for zero-voltage switching, and zero-current switching.

Purpose
    The leg of the 10 kW inverter of the earlier lessons (800 V, the representative MOSFET) switched without loss
    in the channel. Before a switch turns on, the current in the leg must have moved the charge of both output
    capacitances, so that the voltage across the switch is zero. See how much charge that is, how long a given
    current takes to move it, which current a given dead time needs, and which current an inductor of given size
    must carry so that its energy suffices. Follow the voltage of the leg through such a transition, with enough
    current and with too little, and see what is lost when it falls short. Compare with hard switching, and with
    switching off at zero current.

Inputs (SI units)
    --inductance   inductor that drives the transition, in H (default 10e-6)
    --current      current in that inductor when the switch turns off, in A (default 8.0)
    --dead-time    time between turning one switch off and the other on, in s (default 150e-9)

Assumptions
    The leg and the representative MOSFET of device_core.py (assumed figures, no product), with its voltage-dependent
    output capacitance. During the transition both channels are off, and the turn-off itself is taken as instant
    and free of loss. The inductor is tied to the rail the leg leaves, as when a transformer winding is shorted during
    freewheeling; a source that helps the transition would lower the current that is needed. No resistance.

Outputs (JSON)
    charge         output charge and stored energy of one switch at the link voltage, the charge the leg must move;
                   output capacitance and charge against voltage
    hard_switching energy lost in the channel when the switch turns on against the full voltage, of which the capacitive
                   part; turn-off energy; loss at the switching frequency
    stiff_current  time to move the charge at the load current, and the least current for the dead time
    energy_condition   least inductor current for the given inductance; the same for a range of inductances
    transition     the leg voltage against time for the given current: whether it reaches the other rail, when,
                   the voltage left if it does not, and the energy lost if the switch turns on at that instant
    against_current    the same key figures for a range of currents
    zero_current   turn-off energy of the representative IGBT at the load current, which switching at zero current
                   avoids, and the recovery event of the diode lesson

Validation performed by the script
    The transition is integrated with the voltage-dependent capacitance; just above the current of the energy
    condition it reaches the rail with only a few per cent of the current left, and the energy the inductor gave up equals the
    charge moved times the link voltage. With a stiff current the integrated time equals charge over current.

Limits
    Model results with assumed figures, not measurements. No gate timing, no channel current during turn-off, no
    loss in the body diode after the transition.

Reproduce
    python labs/power-electronics/soft_switching.py
    python labs/power-electronics/soft_switching.py --current 4
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import device_core as dev  # noqa: E402
import diode_recovery  # noqa: E402

MODEL = "aipe-academy-soft-switching-1"
CURRENTS = (2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 12.0)
INDUCTANCES = (2e-6, 5e-6, 10e-6, 20e-6, 50e-6, 100e-6)
q = dev.q


def leg_capacitance(v: float, v_dc: float, device: dev.Mosfet) -> float:
    """Capacitance at the midpoint of the leg at the voltage v of the lower switch: both output capacitances in parallel."""
    return device.c_oss(max(v, 0.0)) + device.c_oss(max(v_dc - v, 0.0))


def transition(inductance: float | None, current: float, v_dc: float, device: dev.Mosfet, steps_per_unit: int = 4000) -> dict:
    """The voltage across the lower switch from the instant it turns off, charged by the inductor current (or by a
    stiff current if `inductance` is None), until it reaches the link voltage or the current has fallen to zero."""
    charge = 2.0 * device.q_oss(v_dc)
    scale = charge / current                           # the time a stiff current would need
    dt = scale / steps_per_unit
    v, i, t = 0.0, current, 0.0
    rows = [(0.0, 0.0, current)]

    def slope(v_: float, i_: float) -> tuple[float, float]:
        return i_ / leg_capacitance(v_, v_dc, device), (-v_ / inductance if inductance else 0.0)

    reached = False
    while t < 40.0 * scale:
        k1 = slope(v, i)
        k2 = slope(v + 0.5 * dt * k1[0], i + 0.5 * dt * k1[1])
        k3 = slope(v + 0.5 * dt * k2[0], i + 0.5 * dt * k2[1])
        k4 = slope(v + dt * k3[0], i + dt * k3[1])
        v_next = v + dt * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]) / 6.0
        i_next = i + dt * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]) / 6.0
        if v_next >= v_dc:                             # the body diode of the upper switch takes over
            share = (v_dc - v) / (v_next - v)
            t, v, i = t + share * dt, v_dc, i + share * (i_next - i)
            rows.append((t, v, i))
            reached = True
            break
        if i_next <= 0.0:                              # the inductor has nothing left: the voltage turns back from here
            share = i / (i - i_next)
            t, v, i = t + share * dt, v + share * (v_next - v), 0.0
            rows.append((t, v, i))
            break
        t, v, i = t + dt, v_next, i_next
        rows.append((t, v, i))
    else:
        raise ValueError("internal check failed: the transition neither reached the rail nor used up its current")
    left = v_dc - v
    # Turning the upper switch on with `left` across it: its own stored energy, and the charge it must still push
    # into the lower capacitance from the link. This is the best case: the switch turns on at the peak of the
    # voltage. A gate that waits for the end of the dead time finds the voltage on its way back and loses more.
    lost = 0.0 if reached else device.e_oss(left) + (device.q_oss(v_dc) - device.q_oss(v)) * v_dc - (device.e_oss(v_dc) - device.e_oss(v))
    return {"reached": reached, "time": t, "voltage": v, "left": left, "current_left": i, "lost": lost, "rows": rows}


def describe(tr: dict, current: float) -> dict:
    return {"current": q(current, "A"), "reaches_the_rail": tr["reached"], "time": q(tr["time"], "s"), "voltage_reached": q(tr["voltage"], "V"),
            "voltage_left": q(tr["left"], "V"), "current_left": q(tr["current_left"], "A"), "energy_lost_if_turned_on_at_the_peak": q(tr["lost"], "J")}


def analyse(inductance: float = 10e-6, current: float = 8.0, dead_time: float = 150e-9) -> dict:
    for name, value in (("inductance", inductance), ("current", current), ("dead-time", dead_time)):
        dev.positive(name, value)
    device, v_dc, f_sw = dev.MOSFET, dev.V_DC, dev.F_SW
    q_oss, e_oss = device.q_oss(v_dc), device.e_oss(v_dc)
    needed = q_oss * v_dc                                  # what the inductor must give up: the charge of one switch through the link voltage
    i_min = math.sqrt(2.0 * needed / inductance)
    on, off = dev.design_event("on"), dev.design_event("off")
    # Checks.
    stiff = transition(None, dev.I_LOAD, v_dc, device)
    if abs(stiff["time"] / (2.0 * q_oss / dev.I_LOAD) - 1.0) > 1e-3:
        raise ValueError("internal check failed: a stiff current does not move the charge in charge over current")
    edge = transition(inductance, i_min * 1.0005, v_dc, device)
    given = 0.5 * inductance * ((i_min * 1.0005) ** 2 - edge["current_left"] ** 2)
    if not edge["reached"] or abs(given / needed - 1.0) > 5e-3 or edge["current_left"] > 0.06 * i_min:
        raise ValueError("internal check failed: the transition at the least current does not end at the rail with the inductor empty")
    tr = transition(inductance, current, v_dc, device)
    rows = [describe(transition(inductance, i, v_dc, device), i) for i in CURRENTS]
    for row in rows:                                   # enough energy is not enough: the rail must be reached in time
        row["within_the_dead_time"] = row["reaches_the_rail"] and row["time"]["value"] <= dead_time
    pin = diode_recovery.analyse()["diodes"]["pin"]
    igbt_off = dev.IGBT.switching_energy(v_dc, dev.I_LOAD)[1]
    step = max(len(tr["rows"]) // 240, 1)
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"inductance": q(inductance, "H"), "current": q(current, "A"), "dead_time": q(dead_time, "s"), "dc_link_voltage": q(v_dc, "V"),
                   "load_current": q(dev.I_LOAD, "A"), "switching_frequency": q(f_sw, "Hz"), "note": dev.DEVICE_NOTE},
        "charge": {"output_charge": q(q_oss, "C"), "stored_energy": q(e_oss, "J"), "charge_the_leg_must_move": q(2.0 * q_oss, "C"),
                   "charge_equivalent_capacitance": q(q_oss / v_dc, "F"), "energy_equivalent_capacitance": q(2.0 * e_oss / v_dc ** 2, "F"),
                   "capacitance_at_low_voltage": q(device.c_oss(1.0), "F"), "capacitance_at_the_link_voltage": q(device.c_oss(v_dc), "F"),
                   "energy_the_inductor_must_give": q(needed, "J"),
                   "curve": [{"voltage": q(x, "V"), "capacitance": q(device.c_oss(x), "F"), "charge": q(device.q_oss(x), "C")}
                             for x in [1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0, 200.0, 300.0, 400.0, 500.0, 600.0, 700.0, 800.0]]},
        "hard_switching": {"turn_on_energy": q(on.metrics["e_channel"], "J"), "of_which_capacitive": q(needed, "J"),
                           "capacitive_share": q(needed / on.metrics["e_channel"], "1"), "turn_off_energy": q(off.metrics["e_channel"], "J"),
                           "turn_on_loss_at_the_switching_frequency": q(on.metrics["e_channel"] * f_sw, "W"),
                           "capacitive_loss_at_the_switching_frequency": q(needed * f_sw, "W"),
                           "capacitive_loss_at_ten_times_the_frequency": q(needed * 10.0 * f_sw, "W")},
        "stiff_current": {"time_at_the_load_current": q(2.0 * q_oss / dev.I_LOAD, "s"), "least_current_for_the_dead_time": q(2.0 * q_oss / dead_time, "A"),
                          "time_at_one_ampere": q(2.0 * q_oss, "s")},
        "energy_condition": {"least_current": q(i_min, "A"), "energy_at_that_current": q(0.5 * inductance * i_min ** 2, "J"),
                             "energy_at_the_given_current": q(0.5 * inductance * current ** 2, "J"), "satisfied": current >= i_min,
                             "against_inductance": [{"inductance": q(l, "H"), "least_current": q(math.sqrt(2.0 * needed / l), "A")} for l in INDUCTANCES]},
        "transition": {**describe(tr, current), "within_the_dead_time": tr["reached"] and tr["time"] <= dead_time,
                       "curve": [{"time": q(t, "s"), "voltage": q(v, "V"), "current": q(i, "A")} for t, v, i in tr["rows"][::step] + [tr["rows"][-1]]]},
        "against_current": rows,
        "zero_current": {"igbt_turn_off_energy_at_the_load_current": q(igbt_off, "J"), "igbt_turn_off_loss_at_the_switching_frequency": q(igbt_off * f_sw, "W"),
                         "diode_recovery_event": pin["energy_of_the_event"], "mosfet_turn_off_energy": q(off.metrics["e_channel"], "J")},
        "assumptions": ["Both channels off during the transition; the turn-off is instant and free of loss; no resistance.",
                        "The inductor is tied to the rail the leg leaves.", dev.DEVICE_NOTE],
        "limitations": ["Model results with assumed figures, not measurements; no gate timing and no loss in the body diode."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inductance", type=float, default=10e-6, help="inductor that drives the transition, in H (default: %(default)s)")
    parser.add_argument("--current", type=float, default=8.0, help="inductor current at turn-off, in A (default: %(default)s)")
    parser.add_argument("--dead-time", type=float, default=150e-9, help="dead time in s (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.inductance, args.current, args.dead_time)


if __name__ == "__main__":
    dev.core.run_cli(main)
