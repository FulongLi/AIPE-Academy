#!/usr/bin/env python3
"""Flyback converter: an inductor with two windings that stores energy from the input and hands it to the output.

While the switch is on, the input voltage lies across the primary winding and the current in the magnetising
inductance rises; the diode blocks. When the switch turns off, the same core current goes on in the secondary
winding, scaled by the turns ratio, and falls against the output voltage. Nothing passes straight through: all
the energy is stored in the core in between.

Model (ideal switch and diode, lossless except for the clamp, stiff input, continuous or discontinuous conduction):

    n = Np / Ns                               turns ratio
    Vout = Vin D / (n (1 - D))                continuous conduction, duty cycle D
    Im   = Iout / (n (1 - D))                 average magnetising current, seen from the primary
    dIm  = Vin D / (Lm f)                     its ripple, peak to peak
    Vsw  = Vin + n Vout                       voltage across the switch while it is off (the plateau)
    Vd   = Vout + Vin / n                     reverse voltage across the diode
    Pcl  = 1/2 Lk Ipk^2 f Vcl / (Vcl - n Vout)    power a clamp at Vcl takes from the leakage inductance Lk

Below the load at which the magnetising current just reaches zero, conduction is discontinuous: the energy of each
period, 1/2 Lm Ipk^2, is fixed by the on-time, and the output voltage rises unless the duty cycle is reduced. The
lab then finds the duty cycle that keeps the output voltage.

The default values continue the 24 V to 12 V cell of the earlier lessons (150 uH, 100 uF, 4.8 ohm, 100 kHz), now
isolated, with an assumed turns ratio of 2, an assumed leakage of 1 % and an assumed clamp. They describe no product.

    python labs/power-electronics/flyback_converter.py
    python labs/power-electronics/flyback_converter.py --load-current 0.2
    python labs/power-electronics/flyback_converter.py --turns-ratio 1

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
MODEL = "aipe-academy-flyback-1"
LOAD_CURRENTS = (0.1, 0.2, 0.4, 0.8, 1.5, 2.5)                  # A at the output
TURNS_RATIOS = (1.0, 2.0, 4.0)
CLAMP_FACTORS = (1.2, 1.35, 1.5, 2.0, 3.0)                      # clamp voltage over the reflected output voltage


def operate(v_in: float, v_out: float, n: float, l_m: float, f: float, i_out: float) -> dict:
    """Duty cycle and currents that hold v_out at the load i_out, in whichever conduction mode results."""
    reflected = n * v_out
    duty_ccm = reflected / (v_in + reflected)
    ripple_ccm = v_in * duty_ccm / (l_m * f)
    boundary = n * (1.0 - duty_ccm) * 0.5 * ripple_ccm           # output current at which the valley touches zero
    if i_out >= boundary:
        duty, fall = duty_ccm, 1.0 - duty_ccm
        mean = i_out / (n * (1.0 - duty))
        valley, peak = mean - 0.5 * ripple_ccm, mean + 0.5 * ripple_ccm
        mode = "continuous"
    else:
        # Energy per period 1/2 Lm Ipk^2 f = Vout Iout, with Ipk = Vin D / (Lm f).
        peak = math.sqrt(2.0 * v_out * i_out / (l_m * f))
        duty = peak * l_m * f / v_in
        fall = peak * l_m * f / reflected                        # share of the period in which the secondary conducts
        valley, mode = 0.0, "discontinuous"
        mean = 0.5 * peak * (duty + fall)
    # Primary current: a trapezoid during the on-time. Secondary current: n times the falling trapezoid.
    rms_primary = math.sqrt(duty * (valley * valley + valley * peak + peak * peak) / 3.0)
    rms_secondary = n * math.sqrt(fall * (valley * valley + valley * peak + peak * peak) / 3.0)
    return {"mode": mode, "duty": duty, "fall": fall, "valley": valley, "peak": peak, "mean": mean, "boundary": boundary,
            "ripple": peak - valley, "rms_primary": rms_primary, "rms_secondary": rms_secondary,
            "input_current": 0.5 * (valley + peak) * duty, "output_current": n * 0.5 * (valley + peak) * fall}


def row_of(point: dict, i_out: float) -> dict:
    return {"load_current": q(i_out, "A"), "mode": point["mode"], "duty_cycle": q(point["duty"], "1"),
            "secondary_conducts_for": q(point["fall"], "1"), "magnetising_current_peak": q(point["peak"], "A"),
            "magnetising_current_valley": q(point["valley"], "A"), "primary_current_rms": q(point["rms_primary"], "A"),
            "secondary_current_rms": q(point["rms_secondary"], "A"), "secondary_current_peak": q(point["peak"] * point["n"], "A")}


def analyse(v_in: float = 24.0, v_out: float = 12.0, turns_ratio: float = 2.0, inductance: float = 150e-6, frequency: float = 100e3,
            load_current: float = 2.5, capacitance: float = 100e-6, leakage_share: float = 0.01, clamp_factor: float = 1.5) -> dict:
    for name, value in (("v-in", v_in), ("v-out", v_out), ("turns-ratio", turns_ratio), ("inductance", inductance), ("frequency", frequency),
                        ("load-current", load_current), ("capacitance", capacitance), ("leakage-share", leakage_share)):
        positive(name, value)
    positive("clamp-factor", clamp_factor)
    if clamp_factor <= 1.0:
        raise ValueError("clamp-factor must exceed 1: a clamp at the reflected output voltage would never let the leakage current fall")
    if leakage_share > 0.05:
        raise ValueError("leakage-share must not exceed 0.05: the operating point is computed without the leakage, which holds only while it is small")
    n, reflected = turns_ratio, turns_ratio * v_out
    point = {**operate(v_in, v_out, n, inductance, frequency, load_current), "n": n}
    # Balances: the input delivers what the output takes, and the output current is the load current.
    if abs(point["output_current"] / load_current - 1.0) > 1e-9 or abs(v_in * point["input_current"] / (v_out * load_current) - 1.0) > 1e-9:
        raise ValueError("internal check failed: the currents of the two windings do not carry the power of the load")
    if point["mode"] == "continuous" and abs(v_in * point["duty"] - reflected * (1.0 - point["duty"])) > 1e-9 * v_in:
        raise ValueError("internal check failed: the volt-seconds of the magnetising inductance do not balance")
    leakage = leakage_share * inductance
    clamp = clamp_factor * reflected
    # The leakage current falls from the peak to zero in Lk Ipk / (Vcl - n Vout); the model takes that as short.
    commutation = leakage * point["peak"] / (clamp - reflected) * frequency
    if commutation > 0.2 * point["fall"]:
        raise ValueError(f"the leakage current would need {100 * commutation / point['fall']:.0f} % of the time the secondary conducts to move over: "
                         "raise clamp-factor or lower leakage-share")
    # Output ripple: the charge the secondary current delivers above the load current.
    top, bottom = n * point["peak"], n * point["valley"]
    if bottom >= load_current:
        charge = load_current * (1.0 - point["fall"]) / frequency
    else:
        charge = 0.5 * (top - load_current) ** 2 / (top - bottom) * point["fall"] / frequency
    ripple = charge / capacitance
    if ripple > 0.1 * v_out:
        raise ValueError(f"the output ripple would be {ripple:.2g} V: the model takes the output voltage as stiff, so capacitance and frequency must keep it below a tenth of v-out")

    def clamp_power(factor: float) -> float:
        return 0.5 * leakage * point["peak"] ** 2 * frequency * factor / (factor - 1.0)

    rows = []
    for value in sorted(set(LOAD_CURRENTS) | {load_current}):
        other = {**operate(v_in, v_out, n, inductance, frequency, value), "n": n}
        rows.append({**row_of(other, value), "design_point": abs(value - load_current) < 1e-12})
    ratios = []
    for value in sorted(set(TURNS_RATIOS) | {n}):
        other = operate(v_in, v_out, value, inductance, frequency, load_current)
        ratios.append({"turns_ratio": q(value, "1"), "design_point": abs(value - n) < 1e-12, "mode": other["mode"], "duty_cycle": q(other["duty"], "1"),
                       "switch_voltage": q(v_in + value * v_out, "V"), "diode_voltage": q(v_out + v_in / value, "V"),
                       "primary_current_peak": q(other["peak"], "A")})
    period = 1.0 / frequency
    t_on, t_fall = point["duty"] * period, point["fall"] * period
    wave = [{"time": q(0.0, "s"), "primary": q(point["valley"], "A"), "secondary": q(0.0, "A")},
            {"time": q(t_on, "s"), "primary": q(point["peak"], "A"), "secondary": q(n * point["peak"], "A")},
            {"time": q(t_on + t_fall, "s"), "primary": q(0.0, "A"), "secondary": q(n * point["valley"], "A")},
            {"time": q(period, "s"), "primary": q(0.0, "A"), "secondary": q(0.0, "A")}]
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"v_in": q(v_in, "V"), "v_out": q(v_out, "V"), "turns_ratio": q(n, "1"), "magnetising_inductance": q(inductance, "H"),
                   "frequency": q(frequency, "Hz"), "load_current": q(load_current, "A"), "capacitance": q(capacitance, "F"),
                   "leakage_share": q(leakage_share, "1"), "clamp_factor": q(clamp_factor, "1"),
                   "note": "Turns ratio, leakage and clamp are assumed; the values describe no product."},
        "operating_point": {"mode": point["mode"], "duty_cycle": q(point["duty"], "1"), "reflected_output_voltage": q(reflected, "V"),
                            "power": q(v_out * load_current, "W"), "magnetising_current_average": q(point["mean"], "A"),
                            "magnetising_current_ripple": q(point["ripple"], "A"), "magnetising_current_peak": q(point["peak"], "A"),
                            "magnetising_current_valley": q(point["valley"], "A"), "primary_current_rms": q(point["rms_primary"], "A"),
                            "secondary_current_peak": q(n * point["peak"], "A"), "secondary_current_rms": q(point["rms_secondary"], "A"),
                            "energy_stored_at_the_peak": q(0.5 * inductance * point["peak"] ** 2, "J"),
                            "energy_handed_over_per_period": q(v_out * load_current / frequency, "J")},
        "conduction": {"load_current_at_the_boundary": q(point["boundary"], "A"), "power_at_the_boundary": q(v_out * point["boundary"], "W")},
        "stress": {"switch_voltage_plateau": q(v_in + reflected, "V"), "clamp_voltage": q(clamp, "V"), "switch_voltage_with_clamp": q(v_in + clamp, "V"),
                   "diode_reverse_voltage": q(v_out + v_in / n, "V")},
        "leakage": {"inductance": q(leakage, "H"), "commutation_time": q(commutation / frequency, "s"), "energy_per_period": q(0.5 * leakage * point["peak"] ** 2, "J"),
                    "power_without_the_clamp_factor": q(0.5 * leakage * point["peak"] ** 2 * frequency, "W"),
                    "clamp_power": q(clamp_power(clamp_factor), "W"), "share_of_the_output_power": q(clamp_power(clamp_factor) / (v_out * load_current), "1"),
                    "against_clamp_factor": [{"clamp_factor": q(k, "1"), "clamp_voltage": q(k * reflected, "V"), "switch_voltage": q(v_in + k * reflected, "V"),
                                              "clamp_power": q(clamp_power(k), "W")} for k in sorted(set(CLAMP_FACTORS) | {clamp_factor})]},
        "output": {"voltage_ripple": q(ripple, "V"),
                   "capacitor_current_rms": q(math.sqrt(max(point["rms_secondary"] ** 2 - load_current ** 2, 0.0)), "A")},
        "against_load": rows,
        "against_turns_ratio": ratios,
        "waveform": wave,
        "assumptions": ["Ideal switch and diode; stiff input and output voltages for the currents.",
                        "The leakage inductance is small beside the magnetising inductance; its energy goes to the clamp.",
                        "Turns ratio, leakage share and clamp voltage are assumed."],
        "limitations": ["A calculation on ideal elements, not a measurement; no loss except the clamp, no ringing.",
                        "The operating point is computed without the leakage: the clamp power is not taken from its balance. Part of it "
                        "comes from the core and never reaches the output unless the duty cycle rises a little."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v-in", type=float, default=24.0, help="input voltage in V (default: %(default)s)")
    parser.add_argument("--v-out", type=float, default=12.0, help="output voltage in V (default: %(default)s)")
    parser.add_argument("--turns-ratio", type=float, default=2.0, help="primary turns over secondary turns (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=150e-6, help="magnetising inductance seen from the primary, in H (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=100e3, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--load-current", type=float, default=2.5, help="load current in A (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=100e-6, help="output capacitance in F (default: %(default)s)")
    parser.add_argument("--leakage-share", type=float, default=0.01, help="leakage inductance over magnetising inductance (default: %(default)s)")
    parser.add_argument("--clamp-factor", type=float, default=1.5, help="clamp voltage over the reflected output voltage (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.v_in, args.v_out, args.turns_ratio, args.inductance, args.frequency, args.load_current, args.capacitance,
                   args.leakage_share, args.clamp_factor)


if __name__ == "__main__":
    core.run_cli(main)
