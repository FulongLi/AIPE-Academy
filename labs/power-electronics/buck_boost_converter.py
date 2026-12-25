#!/usr/bin/env python3
"""Inverting buck-boost converter: conversion ratio, currents and device stress from the two balances.

The switch connects the inductor to the input; the diode connects it to the output. The inductor is never
connected to both at once, so all the energy passes through it, and the output voltage has the opposite sign.

Model (ideal switch and diode, no loss, continuous or discontinuous conduction; magnitudes of the output):

    Vout = Vin D / (1 - D)             volt-second balance of the inductor, continuous conduction
    IL   = Iout / (1 - D)              charge balance of the capacitor: the diode carries IL for 1 - D
    dIL  = Vin D / (L f)               ripple of the inductor current, peak to peak
    Vsw  = Vd = Vin + Vout             what the switch and the diode block
    dVout = Iout D / (f C)             output ripple while the inductor current stays above the load current: the
                                       capacitor alone feeds the load for D (otherwise the lab integrates the charge)

Below the load at which the inductor current just reaches zero, conduction is discontinuous and the duty cycle
that holds the output voltage is smaller. The lab also puts the buck, the boost and the buck-boost converter side
by side: at the same duty cycle, and for the task of the earlier lessons (12 V from 24 V).

The default values are the cell of the earlier lessons (24 V, 150 uH, 100 uF, 100 kHz) with its load of 2.5 A at
12 V; they describe no product.

    python labs/power-electronics/buck_boost_converter.py
    python labs/power-electronics/buck_boost_converter.py --v-out 48
    python labs/power-electronics/buck_boost_converter.py --load-current 0.1

Standard library only. A calculation on ideal elements, not a measurement.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import inverter_core as core  # noqa: E402

q, positive = core.q, core.positive
MODEL = "aipe-academy-buck-boost-1"
DUTIES = (0.2, 0.3, 0.4, 0.5, 0.6, 0.7)


def operate(v_in: float, v_out: float, inductance: float, f: float, i_out: float) -> dict:
    """Duty cycle and inductor current that hold v_out at the load i_out, in whichever conduction mode results."""
    duty_ccm = v_out / (v_in + v_out)
    ripple_ccm = v_in * duty_ccm / (inductance * f)
    boundary = (1.0 - duty_ccm) * 0.5 * ripple_ccm
    if i_out >= boundary:
        duty, fall = duty_ccm, 1.0 - duty_ccm
        mean = i_out / (1.0 - duty)
        valley, peak, mode = mean - 0.5 * ripple_ccm, mean + 0.5 * ripple_ccm, "continuous"
    else:
        peak = math.sqrt(2.0 * v_out * i_out / (inductance * f))        # 1/2 L Ipk^2 f = Vout Iout
        duty = peak * inductance * f / v_in
        fall = peak * inductance * f / v_out
        valley, mode = 0.0, "discontinuous"
        mean = 0.5 * peak * (duty + fall)
    return {"mode": mode, "duty": duty, "fall": fall, "valley": valley, "peak": peak, "mean": mean, "boundary": boundary,
            "switch_average": 0.5 * (valley + peak) * duty, "diode_average": 0.5 * (valley + peak) * fall,
            "switch_rms": math.sqrt(duty * (valley * valley + valley * peak + peak * peak) / 3.0),
            "diode_rms": math.sqrt(fall * (valley * valley + valley * peak + peak * peak) / 3.0)}


def three_converters(duty: float) -> dict:
    """Ideal continuous conduction at one duty cycle: output over input voltage, inductor current over output
    current, and what the devices block over the input voltage."""
    rows = {"buck": (duty, 1.0, 1.0), "boost": (1.0 / (1.0 - duty), 1.0 / (1.0 - duty), 1.0 / (1.0 - duty)),
            "buck_boost": (duty / (1.0 - duty), 1.0 / (1.0 - duty), 1.0 / (1.0 - duty))}
    return {name: {"voltage_ratio": q(a, "1"), "inductor_current_over_output_current": q(b, "1"), "blocking_voltage_over_input_voltage": q(c, "1")}
            for name, (a, b, c) in rows.items()}


def analyse(v_in: float = 24.0, v_out: float = 12.0, inductance: float = 150e-6, capacitance: float = 100e-6, frequency: float = 100e3,
            load_current: float = 2.5) -> dict:
    for name, value in (("v-in", v_in), ("v-out", v_out), ("inductance", inductance), ("capacitance", capacitance), ("frequency", frequency),
                        ("load-current", load_current)):
        positive(name, value)
    point = operate(v_in, v_out, inductance, frequency, load_current)
    # The two balances, from the waveform and not from the formulas above.
    if abs(point["diode_average"] / load_current - 1.0) > 1e-9 or abs(v_in * point["switch_average"] / (v_out * load_current) - 1.0) > 1e-9:
        raise ValueError("internal check failed: the currents of switch and diode do not carry the power of the load")
    # Output ripple: the charge the diode current delivers above the load current.
    if point["valley"] >= load_current:
        charge = load_current * (1.0 - point["fall"]) / frequency
    else:
        charge = 0.5 * (point["peak"] - load_current) ** 2 / (point["peak"] - point["valley"]) * point["fall"] / frequency
    ripple = charge / capacitance
    if ripple > 0.1 * v_out:
        raise ValueError(f"the output ripple would be {ripple:.2g} V: the model takes the output voltage as stiff, so capacitance and frequency must keep it below a tenth of v-out")
    rows = []
    for duty in DUTIES:                                   # the same load current at other duty cycles, continuous conduction
        out = v_in * duty / (1.0 - duty)
        current = load_current
        swing = v_in * duty / (inductance * frequency)
        mean = current / (1.0 - duty)
        if mean - 0.5 * swing < 0.0:                       # this load is too light for continuous conduction at this duty cycle
            rows.append({"duty_cycle": q(duty, "1"), "continuous": False,
                         "note": "discontinuous at this load: the values of continuous conduction do not hold"})
            continue
        rows.append({"duty_cycle": q(duty, "1"), "output_voltage": q(out, "V"), "load_current": q(current, "A"), "inductor_current": q(mean, "A"),
                     "inductor_current_peak": q(mean + 0.5 * swing, "A"), "inductor_current_valley": q(mean - 0.5 * swing, "A"),
                     "blocking_voltage": q(v_in + out, "V"), "continuous": True, **{k: x for k, x in three_converters(duty).items()}})
    buck_duty = v_out / v_in if v_out < v_in else None
    task = {"buck_boost": {"duty_cycle": q(point["duty"], "1"), "inductor_current": q(point["mean"], "A"), "blocking_voltage": q(v_in + v_out, "V"),
                           "switch_current_rms": q(point["switch_rms"], "A")}}
    swing = (v_in - v_out) * buck_duty / (inductance * frequency) if buck_duty is not None else 0.0
    low, high = load_current - 0.5 * swing, load_current + 0.5 * swing
    if buck_duty is not None and low >= 0.0:              # the comparison is made in continuous conduction only
        task["buck"] = {"duty_cycle": q(buck_duty, "1"), "inductor_current": q(load_current, "A"), "blocking_voltage": q(v_in, "V"),
                        "switch_current_rms": q(math.sqrt(buck_duty * (low * low + low * high + high * high) / 3.0), "A")}
    period = 1.0 / frequency
    wave = [{"time": q(0.0, "s"), "current": q(point["valley"], "A")}, {"time": q(point["duty"] * period, "s"), "current": q(point["peak"], "A")},
            {"time": q((point["duty"] + point["fall"]) * period, "s"), "current": q(point["valley"], "A")}, {"time": q(period, "s"), "current": q(point["valley"], "A")}]
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"v_in": q(v_in, "V"), "v_out": q(v_out, "V"), "inductance": q(inductance, "H"), "capacitance": q(capacitance, "F"),
                   "frequency": q(frequency, "Hz"), "load_current": q(load_current, "A"),
                   "note": "The output voltage is negative against the common line; the lab works with its magnitude. The values describe no product."},
        "operating_point": {"mode": point["mode"], "duty_cycle": q(point["duty"], "1"), "power": q(v_out * load_current, "W"),
                            "inductor_current_average": q(point["mean"], "A"), "inductor_current_ripple": q(point["peak"] - point["valley"], "A"),
                            "inductor_current_peak": q(point["peak"], "A"), "inductor_current_valley": q(point["valley"], "A"),
                            "input_current_average": q(point["switch_average"], "A"), "switch_current_rms": q(point["switch_rms"], "A"),
                            "diode_current_average": q(point["diode_average"], "A"), "diode_current_rms": q(point["diode_rms"], "A")},
        "stress": {"switch_blocks": q(v_in + v_out, "V"), "diode_blocks": q(v_in + v_out, "V")},
        "output": {"voltage_ripple": q(ripple, "V"), "capacitor_current_rms": q(math.sqrt(max(point["diode_rms"] ** 2 - load_current ** 2, 0.0)), "A")},
        "conduction": {"load_current_at_the_boundary": q(point["boundary"], "A"), "power_at_the_boundary": q(v_out * point["boundary"], "W")},
        "same_task": task,
        "against_duty_cycle": rows,
        "waveform": wave,
        "assumptions": ["Ideal switch and diode, no loss; stiff input and output voltages for the currents.",
                        "The table against the duty cycle keeps the load current and assumes continuous conduction."],
        "limitations": ["A calculation on ideal elements, not a measurement. With loss the output voltage falls off at a high duty cycle."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v-in", type=float, default=24.0, help="input voltage in V (default: %(default)s)")
    parser.add_argument("--v-out", type=float, default=12.0, help="magnitude of the output voltage in V (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=150e-6, help="inductance in H (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=100e-6, help="output capacitance in F (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=100e3, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--load-current", type=float, default=2.5, help="load current in A (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.v_in, args.v_out, args.inductance, args.capacitance, args.frequency, args.load_current)


if __name__ == "__main__":
    core.run_cli(main)
