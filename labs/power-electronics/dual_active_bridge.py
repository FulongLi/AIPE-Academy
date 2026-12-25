#!/usr/bin/env python3
"""Dual active bridge with single phase shift: power, current and where soft switching is lost.

Two full bridges put square waves of half the period on the two sides of a transformer. Between them stands the
series inductance L (the leakage of the transformer and any inductor added to it). The second bridge switches later
than the first by the phase shift; the inductor sees the difference of the two voltages and its current carries
the power.

Model (lossless, ideal switches, stiff DC ports, ideal transformer, no magnetising current):

    V2'  = n V2                                   port-2 voltage referred to the primary, n = Np / Ns
    P    = V1 V2' phi (pi - phi) / (2 pi^2 f L)   phase shift phi in radians, 0 ... pi/2
    Pmax = V1 V2' / (8 f L)                       at a quarter of the period
    i(0)   = -(pi V1 + (2 phi - pi) V2') / (4 pi f L)   inductor current when bridge 1 switches
    i(phi) =  (pi V2' + (2 phi - pi) V1) / (4 pi f L)   inductor current when bridge 2 switches

The current is made of straight pieces, so its RMS value is exact. For zero-voltage switching the current must at
least have the right direction when a bridge switches: i(0) < 0 and i(phi) > 0. That is necessary, not sufficient:
the lab adds the energy the inductor must hold for bridge 1. Both legs of bridge 1 switch, each moving twice the
output charge Qoss of one switch, while the inductor works against the voltage of bridge 2: it must give up
2 Qoss V2'. Qoss is that of the lab of the soft-switching lesson. Only power from port 1 to port 2 is modelled;
a negative phase shift mirrors it.

The default values are the 10 kW example of AIPE Electrical Design (800 V to 400 V, 100 kHz, 35 uH, 22.5 degrees).
Where that tool is installed (requirements-labs.txt) the lab compares itself with its single-phase-shift model and
reports the differences; without it the lab says that it skipped the comparison.

    python labs/power-electronics/dual_active_bridge.py
    python labs/power-electronics/dual_active_bridge.py --phase-shift 45
    python labs/power-electronics/dual_active_bridge.py --v2 360

Standard library only. A calculation on ideal elements, not a measurement; the values describe no product.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import inverter_core as core  # noqa: E402
import soft_switching  # noqa: E402

q, positive = core.q, core.positive
MODEL = "aipe-academy-dual-active-bridge-1"
PHASE_SHIFTS = (5.0, 10.0, 15.0, 22.5, 30.0, 45.0, 60.0, 75.0, 90.0)     # degrees
OUTPUT_VOLTAGES = (320.0, 360.0, 400.0, 440.0, 480.0)                    # V at port 2


def power(v1: float, v2r: float, f: float, inductance: float, phi: float) -> float:
    return v1 * v2r * phi * (math.pi - phi) / (2.0 * math.pi ** 2 * f * inductance)


def switching_currents(v1: float, v2r: float, f: float, inductance: float, phi: float) -> tuple[float, float]:
    """Inductor current at the instant bridge 1 switches to +V1, and at the instant bridge 2 follows."""
    scale = 4.0 * math.pi * f * inductance
    return -(math.pi * v1 + (2.0 * phi - math.pi) * v2r) / scale, (math.pi * v2r + (2.0 * phi - math.pi) * v1) / scale


def half_period(v1: float, v2r: float, f: float, inductance: float, phi: float) -> list[tuple[float, float]]:
    """Corner points (time, current) of the inductor current over the half period in which bridge 1 is at +V1."""
    i0, i1 = switching_currents(v1, v2r, f, inductance, phi)
    return [(0.0, i0), (phi / (2.0 * math.pi * f), i1), (0.5 / f, -i0)]


def rms_and_mean(points: list[tuple[float, float]]) -> tuple[float, float]:
    """RMS and mean of a current of straight pieces, exactly."""
    span = points[-1][0] - points[0][0]
    square = sum((b * b + a * b + a * a) / 3.0 * (t1 - t0) for (t0, a), (t1, b) in zip(points, points[1:]))
    mean = sum(0.5 * (a + b) * (t1 - t0) for (t0, a), (t1, b) in zip(points, points[1:]))
    return math.sqrt(square / span), mean / span


def describe(v1: float, v2r: float, f: float, inductance: float, phi: float) -> dict:
    points = half_period(v1, v2r, f, inductance, phi)
    rms, mean = rms_and_mean(points)
    i0, i1 = points[0][1], points[1][1]
    p = power(v1, v2r, f, inductance, phi)
    return {"phase_shift": q(math.degrees(phi), "deg"), "power": q(p, "W"), "power_from_the_waveform": q(v1 * mean, "W"),
            "current_rms": q(rms, "A"), "current_peak": q(max(abs(x) for _, x in points), "A"),
            "current_when_bridge_1_switches": q(i0, "A"), "current_when_bridge_2_switches": q(i1, "A"),
            "apparent_power_of_bridge_1": q(v1 * rms, "VA"), "power_over_apparent_power": q(p / (v1 * rms) if rms > 0 else 0.0, "1"),
            "direction_right_at_bridge_1": i0 < 0.0, "direction_right_at_bridge_2": i1 > 0.0}


def least_phase_shift(ratio: float) -> float:
    """Smallest phase shift at which the current has the right direction at both bridges; ratio = V2' / V1."""
    return max(0.0, 0.5 * math.pi * (1.0 - 1.0 / ratio), 0.5 * math.pi * (1.0 - ratio))


def tool_check(v1: float, v2: float, turns_ratio: float, f: float, inductance: float, phi: float, here: dict) -> dict:
    """AIPE Electrical Design models the same converter. With the same inputs it must return the same numbers."""
    try:
        from aipe_electrical.topologies.dab import sps
    except Exception as error:
        return {"available": False, "skipped": f"aipe_electrical is not installed ({type(error).__name__}); see requirements-labs.txt"}
    try:
        op = sps.SpsOperatingPoint(v1=v1, v2=v2, turns_ratio_np_ns=turns_ratio, f_sw=f, l_series_total=inductance, phi_rad=phi)
        there = {"power": float(sps.power(op)), "current_rms": float(sps.current_rms(op)), "current_peak": float(sps.current_peak(op)),
                 "largest_power": float(sps.max_power(v1=v1, v2=v2, turns_ratio_np_ns=turns_ratio, f_sw=f, l_series_total=inductance))}
    except Exception as error:
        return {"available": False, "skipped": f"aipe_electrical could not evaluate the operating point: {type(error).__name__}: {error}"}
    rows = {name: (here[name], value) for name, value in there.items()}
    worst = max(abs(b / a - 1.0) for a, b in rows.values())
    return {"available": True, "package": "aipe-electrical", "model": "aipe_electrical.topologies.dab.sps",
            "comparison": {name: {"lab": a, "aipe_electrical": b, "relative_difference": b / a - 1.0} for name, (a, b) in rows.items()},
            "largest_relative_difference": q(worst, "1"), "agree": worst < 1e-9}


def analyse(v1: float = 800.0, v2: float = 400.0, turns_ratio: float = 2.0, frequency: float = 100e3, inductance: float = 35e-6,
            phase_shift: float = 22.5) -> dict:
    for name, value in (("v1", v1), ("v2", v2), ("turns-ratio", turns_ratio), ("frequency", frequency), ("inductance", inductance),
                        ("phase-shift", phase_shift)):
        positive(name, value)
    if phase_shift > 90.0:
        raise ValueError("phase-shift must not exceed 90 degrees: beyond a quarter of the period the power falls again while the current keeps rising")
    phi = math.radians(phase_shift)
    v2r = turns_ratio * v2
    point = describe(v1, v2r, frequency, inductance, phi)
    largest = v1 * v2r / (8.0 * frequency * inductance)
    if abs(point["power_from_the_waveform"]["value"] / point["power"]["value"] - 1.0) > 1e-9:
        raise ValueError("internal check failed: the power of the waveform is not the power of the closed form")
    if abs(power(v1, v2r, frequency, inductance, 0.5 * math.pi) / largest - 1.0) > 1e-12:
        raise ValueError("internal check failed: the largest power is not reached at a quarter of the period")

    # Energy condition of the soft-switching lesson for bridge 1, which is its 800 V leg with the same device.
    soft = soft_switching.analyse(inductance=inductance)
    # The charge is known at the link voltage of that lab only; for another v1 the energy condition is left out.
    energy_current = None
    if abs(v1 - soft["inputs"]["dc_link_voltage"]["value"]) < 1e-9:
        energy = 2.0 * soft["charge"]["output_charge"]["value"] * v2r        # both legs, against the voltage of bridge 2
        energy_current = math.sqrt(2.0 * energy / inductance)
    light = None
    if energy_current is not None and abs(v2r / v1 - 1.0) < 1e-12:
        # Matched voltages: the current at the switching instant is V1 phi / (2 pi f L).
        phi_light = energy_current * 2.0 * math.pi * frequency * inductance / v1
        light = {"least_current_at_the_switching_instant": q(energy_current, "A"), "phase_shift": q(math.degrees(phi_light), "deg"),
                 "power": q(power(v1, v2r, frequency, inductance, phi_light), "W"),
                 "energy_the_inductor_must_give": q(energy, "J"),
                 "note": "Bridge 1 only, matched voltages; output charge of the representative MOSFET of the soft-switching lesson."}

    rows = [describe(v1, v2r, frequency, inductance, math.radians(angle)) for angle in sorted(set(PHASE_SHIFTS) | {phase_shift})]
    for row in rows:
        row["design_point"] = abs(row["phase_shift"]["value"] - phase_shift) < 1e-9
    voltages = []
    for value in sorted(set(OUTPUT_VOLTAGES) | {v2}):
        ratio = turns_ratio * value / v1
        least = least_phase_shift(ratio)
        reachable = point["power"]["value"] <= v1 * turns_ratio * value / (8.0 * frequency * inductance)
        at_power = describe(v1, turns_ratio * value, frequency, inductance,
                            phase_shift_for_power(v1, turns_ratio * value, frequency, inductance, point["power"]["value"])) if reachable else None
        voltages.append({"v2": q(value, "V"), "voltage_ratio": q(ratio, "1"), "design_point": abs(value - v2) < 1e-9,
                         "least_phase_shift_for_the_right_direction": q(math.degrees(least), "deg"),
                         "power_below_which_one_bridge_loses_it": q(power(v1, turns_ratio * value, frequency, inductance, least), "W"),
                         "bridge_that_loses_it": "none" if least == 0.0 else ("bridge 1" if ratio > 1.0 else "bridge 2"),
                         "at_the_power_of_the_design_point": {"phase_shift": at_power["phase_shift"], "current_rms": at_power["current_rms"]} if at_power else None})
    period = 1.0 / frequency
    corners = half_period(v1, v2r, frequency, inductance, phi)
    wave = [{"time": q(t, "s"), "current": q(x, "A")} for t, x in corners] + [{"time": q(t + 0.5 * period, "s"), "current": q(-x, "A")} for t, x in corners[1:]]
    here = {"power": point["power"]["value"], "current_rms": point["current_rms"]["value"], "current_peak": point["current_peak"]["value"],
            "largest_power": largest}
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"v1": q(v1, "V"), "v2": q(v2, "V"), "turns_ratio": q(turns_ratio, "1"), "frequency": q(frequency, "Hz"),
                   "inductance": q(inductance, "H"), "phase_shift": q(phase_shift, "deg"),
                   "note": "The operating point of the 10 kW example of AIPE Electrical Design; it describes no product."},
        "referred": {"v2_referred_to_the_primary": q(v2r, "V"), "voltage_ratio": q(v2r / v1, "1"),
                     "phase_shift_as_time": q(phi / (2.0 * math.pi * frequency), "s")},
        "operating_point": point,
        "largest_power": {"power": q(largest, "W"), "phase_shift": q(90.0, "deg"), "design_point_share": q(point["power"]["value"] / largest, "1")},
        "soft_switching": {"right_direction_at_both_bridges": point["direction_right_at_bridge_1"] and point["direction_right_at_bridge_2"],
                           "least_phase_shift_for_the_right_direction": q(math.degrees(least_phase_shift(v2r / v1)), "deg"),
                           "energy_condition_at_light_load": light,
                           "note": "The direction of the current is a necessary condition only; charge, dead time and magnetising current decide the rest."},
        "against_phase_shift": rows,
        "against_output_voltage": voltages,
        "waveform": {"bridge_1_voltage": q(v1, "V"), "bridge_2_voltage_referred": q(v2r, "V"), "current": wave},
        "aipe_electrical_design": tool_check(v1, v2, turns_ratio, frequency, inductance, phi, here),
        "assumptions": ["Ideal switches, no dead time, no loss; stiff DC voltages at both ports.",
                        "Ideal transformer without magnetising current; all series inductance referred to the primary.",
                        "Single phase shift: both bridges switch with half the period on each diagonal."],
        "limitations": ["A calculation on ideal elements, not a measurement.",
                        "The direction of the current at the switching instant is necessary for zero-voltage switching, not sufficient."],
    }


def phase_shift_for_power(v1: float, v2r: float, f: float, inductance: float, wanted: float) -> float:
    """The smaller of the two phase shifts that carry the wanted power."""
    largest = v1 * v2r / (8.0 * f * inductance)
    if wanted > largest:
        raise ValueError(f"the power of {wanted:.0f} W exceeds the largest power of {largest:.0f} W this inductance can carry")
    return 0.5 * math.pi * (1.0 - math.sqrt(1.0 - wanted / largest))


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v1", type=float, default=800.0, help="DC voltage of port 1 in V (default: %(default)s)")
    parser.add_argument("--v2", type=float, default=400.0, help="DC voltage of port 2 in V (default: %(default)s)")
    parser.add_argument("--turns-ratio", type=float, default=2.0, help="primary turns over secondary turns (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=100e3, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=35e-6, help="total series inductance referred to the primary, in H (default: %(default)s)")
    parser.add_argument("--phase-shift", type=float, default=22.5, help="phase shift in degrees, up to 90 (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.v1, args.v2, args.turns_ratio, args.frequency, args.inductance, args.phase_shift)


if __name__ == "__main__":
    core.run_cli(main)
