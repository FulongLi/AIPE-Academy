"""Lab - Power diodes: forward drop, reverse recovery and what it costs the opposite switch.

Purpose
    One leg of the 10 kW inverter at the instant its lower switch turns on while the upper position freewheels. The
    circuit model of the device lessons leaves the freewheeling diode without stored charge. This lab adds it: a
    diode that has carried current holds a charge Q_rr which must be removed before it blocks, and the switch that
    turns on has to carry that charge on top of the load current, at the full DC-link voltage. Find the peak of the
    recovery current, the peak current in the switch, the extra energy of the event and where it is lost, the
    overvoltage when the recovery current snaps off in the loop inductance, and the average loss over a period of
    the phase current. Compare three kinds of freewheeling diode.

Inputs (SI units)
    --di-dt       rate at which the switch takes over the current, in A/s (default: the turn-on of the sized gate
                  drive in the circuit model of device_core.py)
    --current     load current at the event, in A (default: the peak phase current of the inverter)
    --softness    fall time of the recovery current over its rise time, t_b / t_a (default 0.5)

Assumptions
    Every diode figure is assumed, of the size found in 1200 V parts of its class, and describes no product:

        silicon PiN diode                      1.2 V + 25 mOhm, recovery charge 1.5 uC
        body diode of the representative MOSFET 3.0 V + 30 mOhm, recovery charge 0.15 uC
        silicon-carbide Schottky diode         0.9 V + 40 mOhm, no stored charge, capacitive charge 0.08 uC

    The forward figures of the first two are those of device_core.py. The recovery charge is stated at the peak
    phase current and a hot junction and is taken in proportion to the current. The recovery current is a triangle:
    it falls through zero at the rate di/dt to its peak during t_a, and returns to zero during t_b = softness x t_a.
    During t_a the diode still conducts, so the switch holds the whole DC-link voltage; during t_b the voltage moves
    from the switch to the diode in a straight line. The Schottky diode has no stored charge, but it
    lies in parallel with the upper MOSFET and adds its capacitive charge to the one the circuit model of the device
    lessons already counts: the DC link supplies V_dc Q_c more at every turn-on, taken here as lost in the switch.
    The energy stored in the loop inductance at the recovery peak, a few per cent of the event, is left out.

Outputs (JSON)
    diodes          for each kind: forward drop at the load current, recovery times, peak recovery current, peak
                    current in the switch, extra energy in the switch and energy in the diode, their sum, the
                    overvoltage at the snap-off, and the average loss of one position over a period of the phase
                    current
    against_di_dt   the PiN diode for a range of di/dt
    against_softness  the PiN diode with a snappy, the default and a soft fall of the recovery current
    forward         the three forward characteristics
    waveforms       diode current, diode voltage and switch current of the PiN diode over the event
    reference       turn-on energy and switching loss of the same position without recovery, from device_core.py
                    and loss_core.py

Validation performed by the script
    The charge under the triangle is Q_rr. The energy of the event, integrated from the waveforms, equals
    V_dc (Q_rr + I t_a): the recovery charge and the delayed load current, both at the full voltage. Switch and
    diode share V_dc Q_rr between them.

Limits
    A model with straight edges and assumed charges, not a measurement. In a real diode the recovery charge itself
    grows with di/dt, current and temperature, and the shape of the fall decides the ringing.

Reproduce
    python labs/power-electronics/diode_recovery.py
    python labs/power-electronics/diode_recovery.py --di-dt 5e8
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import device_core as dev  # noqa: E402
import loss_core  # noqa: E402

MODEL = "aipe-academy-diode-recovery-1"
q = dev.q
DIODES = {
    "pin": {"name": "silicon PiN diode", "v0": dev.IGBT.diode_v0, "r": dev.IGBT.diode_r, "q_rr": 1.5e-6, "q_c": 0.0},
    "body": {"name": "body diode of the representative MOSFET", "v0": dev.MOSFET.diode_v0, "r": dev.MOSFET.diode_r, "q_rr": 0.15e-6, "q_c": 0.0},
    "schottky": {"name": "silicon-carbide Schottky diode", "v0": 0.9, "r": 0.040, "q_rr": 0.0, "q_c": 0.08e-6},
}
DI_DT_STEPS = (0.2e9, 0.5e9, 1.0e9, 2.0e9, 4.0e9)
SOFTNESS_STEPS = (0.2, 0.5, 1.0)
SAMPLES = 200


def recovery(q_rr: float, di_dt: float, softness: float, current: float, v_dc: float, loop: float) -> dict:
    """The triangle of the recovery current and the energies of the event (plain numbers)."""
    if q_rr <= 0.0:
        return {"t_a": 0.0, "t_b": 0.0, "i_rm": 0.0, "e_switch": 0.0, "e_diode": 0.0, "e_total": 0.0, "overshoot": 0.0}
    i_rm = math.sqrt(2.0 * q_rr * di_dt / (1.0 + softness))   # Q_rr = I_rm (t_a + t_b) / 2 with t_a = I_rm / (di/dt)
    t_a = i_rm / di_dt
    t_b = softness * t_a
    # During t_a the switch holds v_dc and carries the load current and the rising recovery current. During t_b the
    # voltage moves to the diode in a straight line while the recovery current falls in a straight line; the load
    # current during t_b belongs to the voltage fall that a turn-on has anyway, and is not counted as extra.
    e_switch = v_dc * (current * t_a + i_rm * t_a / 2.0 + i_rm * t_b / 3.0)
    e_diode = v_dc * i_rm * t_b / 6.0
    return {"t_a": t_a, "t_b": t_b, "i_rm": i_rm, "e_switch": e_switch, "e_diode": e_diode, "e_total": e_switch + e_diode,
            "overshoot": loop * i_rm / t_b}


def average_loss(q_rr_peak: float, di_dt: float, softness: float, i_peak: float, v_dc: float, f_sw: float) -> float:
    """Mean loss of one position over a period of a sinusoidal phase current: the events occur in the half period in
    which this position's switch turns on against a conducting diode, and the charge follows the current."""
    total = 0.0
    for k in range(SAMPLES):
        share = math.sin(math.pi * (k + 0.5) / SAMPLES)
        total += recovery(q_rr_peak * share, di_dt, softness, i_peak * share, v_dc, 0.0)["e_total"]
    return f_sw * total / SAMPLES / 2.0


def describe(key: str, di_dt: float, softness: float, current: float) -> dict:
    d = DIODES[key]
    share = current / dev.I_LOAD
    r = recovery(d["q_rr"] * share, di_dt, softness, current, dev.V_DC, dev.L_LOOP)
    capacitive = dev.V_DC * d["q_c"]            # a diode added in parallel with the upper MOSFET: its charge crosses the DC link
    return {
        "name": d["name"], "forward_drop": q(d["v0"] + d["r"] * current, "V"), "recovery_charge": q(d["q_rr"] * share, "C"),
        "capacitive_charge": q(d["q_c"], "C"), "t_a": q(r["t_a"], "s"), "t_b": q(r["t_b"], "s"), "recovery_time": q(r["t_a"] + r["t_b"], "s"),
        "peak_recovery_current": q(r["i_rm"], "A"), "peak_switch_current": q(current + r["i_rm"], "A"),
        "extra_energy_in_the_switch": q(r["e_switch"] + capacitive, "J"), "energy_in_the_diode": q(r["e_diode"], "J"),
        "energy_of_the_event": q(r["e_total"] + capacitive, "J"), "capacitive_energy": q(capacitive, "J"),
        "overvoltage_at_snap_off": q(r["overshoot"], "V"),
        # Over a period of the rated phase current, whatever --current says; the capacitive charge does not depend on the current.
        "average_loss_per_position": q(average_loss(d["q_rr"], di_dt, softness, dev.I_LOAD, dev.V_DC, dev.F_SW) + dev.F_SW * capacitive / 2.0, "W"),
    }


def waveform(key: str, di_dt: float, softness: float, current: float) -> list[dict]:
    """Corner points of the event: the diode current falls from the load current, through zero, to the recovery peak
    and back; the switch carries what the diode does not."""
    r = recovery(DIODES[key]["q_rr"] * current / dev.I_LOAD, di_dt, softness, current, dev.V_DC, 0.0)
    t_fall = current / di_dt
    lead = 0.5 * t_fall
    points = [(-lead - t_fall, current, 0.0), (-t_fall, current, 0.0), (0.0, 0.0, 0.0), (r["t_a"], -r["i_rm"], 0.0),
              (r["t_a"] + r["t_b"], 0.0, dev.V_DC), (r["t_a"] + r["t_b"] + lead, 0.0, dev.V_DC)]
    return [{"time": q(t, "s"), "diode_current": q(i, "A"), "diode_reverse_voltage": q(u, "V"), "switch_current": q(current - i, "A"),
             "switch_voltage": q(dev.V_DC - u, "V")} for t, i, u in points]


def analyse(di_dt: float | None = None, current: float = dev.I_LOAD, softness: float = 0.5) -> dict:
    model_event = dev.design_event("on")
    if di_dt is None:
        di_dt = model_event.metrics["di_dt"]
    for name, value in (("di-dt", di_dt), ("current", current), ("softness", softness)):
        dev.positive(name, value)
    if current > 2.0 * dev.I_LOAD:
        raise ValueError(f"current must not exceed twice the peak phase current of the design ({2.0 * dev.I_LOAD:.1f} A)")
    diodes = {key: describe(key, di_dt, softness, current) for key in DIODES}
    pin = DIODES["pin"]
    r = recovery(pin["q_rr"] * current / dev.I_LOAD, di_dt, softness, current, dev.V_DC, dev.L_LOOP)
    if abs(r["i_rm"] * (r["t_a"] + r["t_b"]) / 2.0 - pin["q_rr"] * current / dev.I_LOAD) > 1e-12 * pin["q_rr"]:
        raise ValueError("internal check failed: the triangle does not hold the recovery charge")
    if abs(r["e_total"] - dev.V_DC * (pin["q_rr"] * current / dev.I_LOAD + current * r["t_a"])) > 1e-9 * r["e_total"]:
        raise ValueError("internal check failed: the energy of the event is not v_dc (q_rr + i t_a)")
    hot = loss_core.position_loss(loss_core.I_RATED, 150.0)
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"dc_link_voltage": q(dev.V_DC, "V"), "load_current": q(current, "A"), "di_dt": q(di_dt, "A/s"), "softness": q(softness, "1"),
                   "loop_inductance": q(dev.L_LOOP, "H"), "switching_frequency": q(dev.F_SW, "Hz"),
                   "note": "Every diode figure is assumed and describes no product."},
        "diodes": diodes,
        "against_di_dt": [{"di_dt": q(rate, "A/s"), **{k: describe("pin", rate, softness, current)[k] for k in
                                                       ("t_a", "recovery_time", "peak_recovery_current", "peak_switch_current",
                                                        "energy_of_the_event", "overvoltage_at_snap_off")},
                           "waveform": waveform("pin", rate, softness, current)} for rate in DI_DT_STEPS],
        "against_softness": [{"softness": q(s, "1"), **{k: describe("pin", di_dt, s, current)[k] for k in
                                                         ("t_a", "t_b", "peak_recovery_current", "energy_of_the_event", "overvoltage_at_snap_off")},
                              "waveform": waveform("pin", di_dt, s, current)} for s in SOFTNESS_STEPS],
        "forward": [{"current": q(i, "A"), **{key: q(d["v0"] + d["r"] * i, "V") for key, d in DIODES.items()}} for i in (0.0, 10.0, 20.0, 30.0, 40.0)],
        "waveforms": waveform("pin", di_dt, softness, current),
        "reference": {
            "note": "The same position without recovery: the circuit model of device_core.py and the loss model of loss_core.py.",
            "turn_on_energy_without_recovery": q(model_event.metrics["e_channel"], "J"),
            "peak_switch_current_without_recovery": q(model_event.metrics["i_drain_peak"], "A"),
            "di_dt_of_the_circuit_model": q(model_event.metrics["di_dt"], "A/s"),
            "switching_loss_per_position_hot": q(hot["switching"], "W"),
            "conduction_loss_per_position_hot": q(hot["conduction"], "W"),
        },
        "assumptions": ["Triangular recovery current; the voltage moves from switch to diode in a straight line during t_b.",
                        "Recovery charge in proportion to the current and independent of di/dt.",
                        "Every diode figure is assumed and describes no product."],
        "limitations": ["A model with straight edges and assumed charges, not a measurement."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--di-dt", type=float, default=None, help="rate at which the switch takes over the current, in A/s (default: the circuit model's turn-on)")
    parser.add_argument("--current", type=float, default=dev.I_LOAD, help="load current at the event in A (default: %(default).2f)")
    parser.add_argument("--softness", type=float, default=0.5, help="t_b / t_a (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.di_dt, args.current, args.softness)


if __name__ == "__main__":
    dev.run_cli(main)
