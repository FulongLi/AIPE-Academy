"""Lab - Multilevel inverters: a three-level leg against the two-level leg, and what must be balanced.

Purpose
    Give each leg of the 10 kW inverter of the earlier lessons (800 V link, 400 V grid, 50 Hz, 10.05 kHz) a third
    output level, the midpoint of the DC link. Compare with the two-level bridge on the same link, the same carrier
    frequency and the same inductor: the voltage a switch blocks, the step of the output voltage, the levels of the
    line voltage, the harmonics and the ripple current. Then look at the price: the current that flows into the
    midpoint of the link and the ripple it causes on the two half voltages. Count the devices of the three ways to
    build such a leg.

Inputs (SI units)
    --link-capacitance   each of the two capacitors of the split DC link, in F (default 1000e-6)
    The operating point of the inverter: --v-dc, --v-ll-rms, --f-out, --pulses, --power, --power-factor, --l-phase

Assumptions
    Ideal switches, no dead time. Sine-triangle modulation with natural sampling; the three-level leg compares its
    reference with two carriers in phase, one above the other. The harmonics of the bridge voltage drive current
    through the phase inductor alone. For the midpoint the phase currents are sinusoidal and the two half voltages
    are taken as equal where the output voltage is computed. The link capacitance is assumed.

Outputs (JSON)
    two_level, three_level   blocking voltage, voltage step, levels of pole and line voltage, largest harmonic of
                   the phase voltage and its order, weighted distortion of the line voltage, RMS ripple current,
                   switching events of a device per period
    comparison     three-level over two-level for the quantities above
    midpoint       RMS and peak of the midpoint current averaged over a carrier period, its frequency, the ripple
                   of the half voltages; the same against the power factor
    against_modulation   weighted distortion and line-voltage levels of both bridges for a range of modulation indices
    topologies     devices per leg of the neutral-point-clamped, flying-capacitor and cascaded H-bridge inverter
    waveforms      pole voltage and line voltage of both bridges over one period, as switching instants

Validation performed by the script
    The fundamental of the three-level leg equals modulation index times half the link voltage. The RMS value of its
    pole voltage summed from the harmonics equals the one from the switching instants. The midpoint current
    averaged from the switching instants agrees with the closed form built from the duty cycles, and its mean is zero.

Limits
    A calculation on ideal switches, not a measurement. No balancing control, no dead time, no loss; the midpoint
    ripple is the natural one of this modulation.

Reproduce
    python labs/power-electronics/multilevel_inverter.py
    python labs/power-electronics/multilevel_inverter.py --power-factor 0.5
"""
from __future__ import annotations

import argparse
import cmath
import dataclasses
import functools
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import inverter_core as core  # noqa: E402

MODEL = "aipe-academy-multilevel-inverter-1"
MODULATIONS = (0.2, 0.4, 0.6, 1.0)
POWER_FACTORS = (1.0, 0.9, 0.7, 0.5, 0.2)
q = core.q


def level_three(reference: float, x: float) -> int:
    """Output level of a three-level leg, -1, 0 or +1 half link voltages, for the reference at the carrier phase x."""
    upper = 0.5 * (1.0 + core.carrier(x))        # between 0 and 1
    if reference > upper:
        return 1
    if reference < upper - 1.0:
        return -1
    return 0


def level_two(reference: float, x: float) -> int:
    return 1 if reference > core.carrier(x) else -1


@functools.lru_cache(maxsize=None)
def edges(levels: int, m: float, pulses: int, lag: float = 0.0) -> tuple[tuple[float, int], ...]:
    """(time as a fraction of the period, level from then on) of one leg, from the crossings of reference and carrier."""
    rule = level_three if levels == 3 else level_two

    def at(time: float) -> int:
        return rule(m * math.cos(2.0 * math.pi * time - lag), time * pulses)

    rows = [(0.0, at(1e-12))]
    for k in range(2 * pulses):                   # every half carrier period holds at most one change of level
        lo, hi = k / (2.0 * pulses) + 1e-12, (k + 1) / (2.0 * pulses) - 1e-12
        first, last = at(lo), at(hi)
        if first == last:
            continue
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if at(mid) == first:
                lo = mid
            else:
                hi = mid
        rows.append((0.5 * (lo + hi), last))
    return tuple(rows)


def harmonic(levels: int, m: float, pulses: int, v_dc: float, n: int) -> complex:
    """Peak phasor of harmonic n of the pole voltage against the midpoint of the link."""
    rows = edges(levels, m, pulses) + ((1.0, 0),)
    total = 0j
    for (t0, level), (t1, _) in zip(rows, rows[1:]):
        if level:
            total += level * (cmath.exp(-2j * math.pi * n * t1) - cmath.exp(-2j * math.pi * n * t0)) / (-2j * math.pi * n)
    return v_dc * total            # 2 x (v_dc / 2) x the Fourier coefficient


def describe(levels: int, op: core.OperatingPoint, top: int) -> dict:
    if op.pulses % 3:
        raise ValueError("f-sw over f-out must be a multiple of three: only then are the harmonics common to the three legs exactly those of orders that are multiples of three")
    m = op.modulation_index
    amplitudes = {n: abs(harmonic(levels, m, op.pulses, op.v_dc, n)) for n in range(1, top + 1)}
    first = amplitudes[1]
    phase = {n: a for n, a in amplitudes.items() if n > 1 and n % 3}            # what a three-wire load sees
    worst = max(phase, key=phase.get)
    w = op.omega
    ripple = math.sqrt(sum((a / (n * w * op.l_phase)) ** 2 / 2.0 for n, a in phase.items()))
    rows = edges(levels, m, op.pulses) + ((1.0, 0),)
    mean_square = sum(level * level * (t1 - t0) for (t0, level), (t1, _) in zip(rows, rows[1:]))
    step = op.v_dc if levels == 2 else 0.5 * op.v_dc
    # Line voltage a - b takes the differences of two pole levels that occur.
    lag = core.PHASE_LAGS[1]
    other = edges(levels, m, op.pulses, lag)
    seen = set()
    events = sorted([(t, 0, level) for t, level in rows[:-1]] + [(t, 1, level) for t, level in other])
    state = [rows[0][1], other[0][1]]
    for _, leg, level in events:
        state[leg] = level
        seen.add(state[0] - state[1])
    return {
        "blocking_voltage": q(step, "V"), "voltage_step": q(step, "V"),
        "pole_levels": levels, "line_voltage_levels": len(seen),
        "fundamental_peak": q(first, "V"), "pole_rms": q(0.5 * op.v_dc * math.sqrt(mean_square), "V"),
        "pole_rms_from_harmonics_up_to_the_limit": q(math.sqrt(sum(a * a / 2.0 for a in amplitudes.values())), "V"),
        "largest_harmonic_order": worst, "largest_harmonic_frequency": q(worst * op.f_out, "Hz"), "largest_harmonic_peak": q(phase[worst], "V"),
        "weighted_distortion": q(math.sqrt(sum((a / n) ** 2 for n, a in phase.items())) / first, "1"),
        "ripple_current_rms": q(ripple, "A"), "ripple_current_share": q(ripple / (op.current_peak / math.sqrt(2.0)), "1"),
        "switching_events_per_device_and_period": len(rows) - 2 if levels == 2 else sum(1 for (_, a), (_, b) in zip(rows, rows[1:-1]) if {a, b} == {0, 1}),
        "switches_per_leg": 2 if levels == 2 else 4,
    }


def midpoint(op: core.OperatingPoint, capacitance: float, power_factor: float | None = None) -> dict:
    """Current into the midpoint of the link, averaged over a carrier period: each phase is connected to it for the
    share 1 - |reference| of the time."""
    m = op.modulation_index
    angle = op.bridge_angle + (op.phi if power_factor is None else math.acos(power_factor))      # current lags the bridge voltage by this
    peak = op.current_peak
    steps = 3600

    def current(theta: float) -> float:
        total = 0.0
        for lag in core.PHASE_LAGS:
            total += (1.0 - abs(m * math.cos(theta - lag))) * peak * math.cos(theta - lag - angle)
        return total

    values = [current(2.0 * math.pi * (k + 0.5) / steps) for k in range(steps)]
    mean = sum(values) / steps
    rms = math.sqrt(sum(x * x for x in values) / steps)
    # Charge: the midpoint sees the two capacitors in parallel.
    charge, low, high = 0.0, 0.0, 0.0
    for x in values:
        charge += (x - mean) / (op.f_out * steps)
        low, high = min(low, charge), max(high, charge)
    third = abs(sum(x * cmath.exp(-3j * 2.0 * math.pi * (k + 0.5) / steps) for k, x in enumerate(values))) * 2.0 / steps
    return {"mean": mean, "rms": rms, "peak": max(abs(x) for x in values), "third": third, "ripple": (high - low) / (2.0 * capacitance),
            "values": values}


def midpoint_from_switching(op: core.OperatingPoint) -> float:
    """RMS of the midpoint current averaged over each carrier period, from the switching instants of the three legs."""
    m, pulses = op.modulation_index, op.pulses
    angle = op.bridge_angle + op.phi
    sums = [0.0] * pulses
    for lag in core.PHASE_LAGS:
        rows = edges(3, m, pulses, lag) + ((1.0, 0),)
        for (t0, level), (t1, _) in zip(rows, rows[1:]):
            if level:
                continue
            # The piece may run across carrier periods: split it.
            k0, k1 = int(t0 * pulses), min(int(t1 * pulses), pulses - 1)
            for k in range(k0, k1 + 1):
                a, b = max(t0, k / pulses), min(t1, (k + 1) / pulses)
                if b > a:
                    integral = op.current_peak * (math.sin(2.0 * math.pi * b - lag - angle) - math.sin(2.0 * math.pi * a - lag - angle)) / (2.0 * math.pi)
                    sums[k] += integral * pulses
    return math.sqrt(sum(x * x for x in sums) / pulses)


def topologies(levels: int) -> dict:
    n = levels
    return {"levels": n,
            "neutral_point_clamped": {"switches": 2 * (n - 1), "clamping_diodes": (n - 1) * (n - 2), "link_capacitors_shared_by_the_legs": n - 1},
            "flying_capacitor": {"switches": 2 * (n - 1), "flying_capacitors": (n - 1) * (n - 2) // 2, "link_capacitors_shared_by_the_legs": 1},
            "cascaded_h_bridge": {"switches": 2 * (n - 1), "cells": (n - 1) // 2, "isolated_dc_sources": (n - 1) // 2}}


def analyse(link_capacitance: float = 1000e-6, op: core.OperatingPoint | None = None) -> dict:
    op = op or core.OperatingPoint()
    core.positive("link-capacitance", link_capacitance)
    core.check_linear(op, "spwm")
    top = 12 * op.pulses + 20          # far enough that the ripple agrees with the time-domain value of the sine-triangle lab
    two, three = describe(2, op, top), describe(3, op, top)
    m = op.modulation_index
    if abs(three["fundamental_peak"]["value"] / (m * 0.5 * op.v_dc) - 1.0) > 2e-3:
        raise ValueError("internal check failed: the fundamental of the three-level leg is not m V_dc / 2")
    mid = midpoint(op, link_capacitance)
    switched = midpoint_from_switching(op)
    if abs(mid["mean"]) > 1e-6 * op.current_peak or abs(switched / mid["rms"] - 1.0) > 0.02:
        raise ValueError("internal check failed: the midpoint current from the switching instants differs from the closed form")
    rows = []
    for value in sorted(set(MODULATIONS) | {m}):          # the design point stands among the steps
        point = op if value == m else dataclasses.replace(op, v_ll_rms=value * 0.5 * op.v_dc * math.sqrt(3.0) / math.sqrt(2.0), l_phase=1e-9, power=1.0)
        a, b = describe(2, point, top), describe(3, point, top)
        rows.append({"modulation_index": q(point.modulation_index, "1"), "design_point": value == m,
                     "two_level": {"weighted_distortion": a["weighted_distortion"], "line_voltage_levels": a["line_voltage_levels"]},
                     "three_level": {"weighted_distortion": b["weighted_distortion"], "line_voltage_levels": b["line_voltage_levels"]}})
    ratio = lambda key: q(three[key]["value"] / two[key]["value"], "1")
    factors = []
    for pf in POWER_FACTORS:
        r = midpoint(op, link_capacitance, pf)
        factors.append({"power_factor_of_the_load": q(pf, "1"), "midpoint_current_rms": q(r["rms"], "A"), "half_voltage_ripple": q(r["ripple"], "V")})
    spectrum = lambda levels: [{"order": n, "peak": q(abs(harmonic(levels, m, op.pulses, op.v_dc, n)), "V")} for n in range(2, top + 1)
                               if n % 3 and abs(harmonic(levels, m, op.pulses, op.v_dc, n)) > 0.01 * 0.5 * op.v_dc]
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {**core.operating_point_inputs(op), "link_capacitance": q(link_capacitance, "F"), "note": "The link capacitance is assumed."},
        "operating_point": {"modulation_index": q(m, "1"), "switching_frequency": q(op.f_sw, "Hz"), "phase_current_rms": q(op.current_peak / math.sqrt(2.0), "A"),
                            "half_link_voltage": q(0.5 * op.v_dc, "V"), "power_factor_at_the_bridge": q(op.bridge_displacement_factor, "1")},
        "two_level": two,
        "three_level": three,
        "comparison": {"blocking_voltage": ratio("blocking_voltage"), "largest_harmonic": ratio("largest_harmonic_peak"),
                       "weighted_distortion": ratio("weighted_distortion"), "ripple_current": ratio("ripple_current_rms"),
                       "inductance_for_the_same_ripple": q(op.l_phase * three["ripple_current_rms"]["value"] / two["ripple_current_rms"]["value"], "H")},
        "midpoint": {"current_rms": q(mid["rms"], "A"), "current_peak": q(mid["peak"], "A"), "current_mean": q(mid["mean"], "A"),
                     "third_harmonic_peak": q(mid["third"], "A"), "frequency": q(3.0 * op.f_out, "Hz"),
                     "current_rms_from_the_switching_instants": q(switched, "A"),
                     "half_voltage_ripple": q(mid["ripple"], "V"), "half_voltage_ripple_share": q(mid["ripple"] / (0.5 * op.v_dc), "1"),
                     "against_power_factor": factors,
                     "curve": [{"angle": q(360.0 * (k + 0.5) / len(mid["values"]), "deg"), "current": q(x, "A")} for k, x in enumerate(mid["values"]) if k % 20 == 0]},
        "against_modulation": rows,
        "topologies": [topologies(3), topologies(5)],
        "spectra": {"two_level": spectrum(2), "three_level": spectrum(3)},
        "waveforms": {name: [{"time": q(t, "1"), "level": level} for t, level in edges(levels, m, op.pulses)] for name, levels in (("two_level", 2), ("three_level", 3))},
        "assumptions": ["Ideal switches, no dead time; sine-triangle modulation with natural sampling, two carriers in phase for the three-level leg.",
                        "Sinusoidal phase currents for the midpoint; the link capacitance is assumed.",
                        "The table against the power factor of the load keeps the amplitude of the current and turns only its angle."],
        "limitations": ["A calculation on ideal switches, not a measurement; no balancing control is modelled."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--link-capacitance", type=float, default=1000e-6, help="each half of the DC link in F (default: %(default)s)")
    core.add_operating_point_arguments(parser)
    args = parser.parse_args()
    return analyse(args.link_capacitance, core.operating_point_from(args))


if __name__ == "__main__":
    core.run_cli(main)
