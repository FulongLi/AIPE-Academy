"""Lab 3 - More from the same DC bus: third-harmonic injection and space-vector modulation.

Purpose
    Add a common (zero-sequence) signal to the three sinusoidal references and show what changes
    and what does not: the line voltages and their fundamental stay, the peak of each reference
    falls, the linear range grows from M = 1 to M = 2 / sqrt(3), and the switching ripple changes.
    Then show that the carrier-based "min-max" injection produces exactly the dwell times that
    space-vector modulation computes from the voltage vector.

Schemes
    spwm   sinusoidal references, no injection
    thi    one-sixth third harmonic:  z = -(M / 6) cos(3 theta)
    svm    min-max injection:         z = -(max + min) / 2 of the three sinusoidal references

Inputs (SI units; defaults are the 10 kW reference point of the module)
    --v-dc 800  --v-ll-rms 400  --f-out 50  --pulses 201  --power 10000  --power-factor 0.9
    --l-phase 2.5e-3  [--leading]  [--sag-v-dc 620]

Outputs (JSON)
    schemes            per scheme: reference peak, linear limit, largest line voltage, minimum DC-link
                       voltage for this operating point, fundamental and third harmonic read from the
                       switching instants, current ripple
    space_vector       hexagon geometry, and the dwell-time check of the min-max scheme
    sagging_dc_link    which schemes still reach the operating point at the lower DC-link voltage, and per scheme the
                       peak of the reference and of the injected signal there

Validation performed by the script
    The fundamental of the line voltage is the same for the three schemes within 1e-4; the third
    harmonic appears in the pole voltage and not in the line voltage; the carrier-based dwell times
    equal the space-vector formulas within 1e-9 of the carrier period at 360 angles.

Limits
    Continuous schemes only (no discontinuous PWM, no overmodulation). AIPE-Electrical-Design v0.6.0
    implements sine-triangle PWM only, so the two injected schemes have no cross-check against it.
    A model result, not a measurement.

Reproduce
    python labs/power-electronics/inverter_zero_sequence.py
    python labs/power-electronics/inverter_zero_sequence.py --sag-v-dc 600
"""
from __future__ import annotations

import argparse
import dataclasses
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inverter_core as core  # noqa: E402

MODEL = "three-phase-two-level-zero-sequence-injection"
SCHEMES = core.SCHEMES  # the three modulators compared, in the order the lab prints them


def reference_peak(m_index: float, scheme: str, samples: int = 7200) -> float:
    """Largest magnitude of a modulating signal over one period, in units of V_dc / 2."""
    return max(abs(core.references(m_index, 2.0 * math.pi * k / samples, scheme)[0]) for k in range(samples))


def injected_peak(m_index: float, scheme: str, samples: int = 7200) -> float:
    """Largest magnitude of the signal added to all three references, in units of V_dc / 2."""
    return max(abs(core.zero_sequence(m_index, 2.0 * math.pi * k / samples, scheme)) for k in range(samples))


def space_vector_dwell(m_index: float, theta: float) -> dict:
    """Dwell fractions of one carrier period from the space-vector construction.

    The reference vector has length M V_dc / 2 and angle theta. In its 60-degree sector it is built
    from the two adjacent active vectors (length 2 V_dc / 3) for the fractions d1 and d2; the rest
    of the period, d0, is spent on the zero vectors.
    """
    sector = int((theta % (2.0 * math.pi)) // (math.pi / 3.0))
    gamma = theta % (math.pi / 3.0)
    scale = math.sqrt(3.0) * m_index / 2.0
    d1, d2 = scale * math.sin(math.pi / 3.0 - gamma), scale * math.sin(gamma)
    return {"sector": sector + 1, "d1": d1, "d2": d2, "d0": 1.0 - d1 - d2}


def carrier_dwell(m_index: float, theta: float, scheme: str) -> dict:
    """The same fractions from the carrier comparison: sort the three duty cycles."""
    duties = sorted((core.duty_cycle(r) for r in core.references(m_index, theta, scheme)), reverse=True)
    # With the duties sorted, the legs switch one after the other: 000 -> one leg high -> two legs high -> 111.
    return {"d_one_leg_high": duties[0] - duties[1], "d_two_legs_high": duties[1] - duties[2],
            "d_111": duties[2], "d_000": 1.0 - duties[0]}


def dwell_check(m_index: float, steps: int = 360) -> dict:
    worst_active = worst_split = 0.0
    for k in range(steps):
        theta = 2.0 * math.pi * (k + 0.5) / steps
        vector, carried = space_vector_dwell(m_index, theta), carrier_dwell(m_index, theta, "svm")
        # In odd sectors the first active vector has one leg high, in even sectors two legs high.
        first, second = (carried["d_one_leg_high"], carried["d_two_legs_high"]) if vector["sector"] % 2 else (carried["d_two_legs_high"], carried["d_one_leg_high"])
        worst_active = max(worst_active, abs(first - vector["d1"]), abs(second - vector["d2"]))
        worst_split = max(worst_split, abs(carried["d_000"] - carried["d_111"]))
    return {"angles_checked": steps, "largest_dwell_difference": core.q(worst_active, "carrier periods"),
            "largest_difference_between_the_two_zero_vectors": core.q(worst_split, "carrier periods")}


def scheme_result(op: core.OperatingPoint, scheme: str) -> dict:
    m_index, v_dc = op.modulation_index, op.v_dc
    limit = core.LINEAR_LIMIT[scheme]
    bridge_peak = abs(op.bridge_phasor)
    result = {
        "name": core.SCHEME_NAMES[scheme],
        "reference_peak": core.q(reference_peak(m_index, scheme), "1"),
        "reference_peak_per_modulation_index": core.q(reference_peak(1.0, scheme), "1"),
        "modulation_index_limit": core.q(limit, "1"),
        "line_voltage_rms_at_limit": core.q(limit * math.sqrt(3.0) / (2.0 * math.sqrt(2.0)) * v_dc, "V"),
        "minimum_dc_link_voltage_for_this_point": core.q(2.0 * bridge_peak / limit, "V"),
        "within_linear_range": m_index <= limit + 1e-12,
    }
    if not result["within_linear_range"]:
        result["skipped"] = "switching pattern not computed: the operating point is outside the linear range of this scheme"
        return result
    windows = [core.gate_windows(m_index, op.bridge_angle, op.pulses, phase, scheme) for phase in range(2)]
    pole = {n: [core.pole_harmonic(w, v_dc, n) for w in windows] for n in (1, 3)}
    clean = lambda value: 0.0 if value < 1e-9 * v_dc else value
    metrics = core.phase_current_metrics(core.solve(op, scheme))
    result.update({
        "pole_voltage_fundamental_peak": core.q(abs(pole[1][0]), "V"),
        "line_voltage_fundamental_rms": core.q(abs(pole[1][0] - pole[1][1]) / math.sqrt(2.0), "V"),
        "pole_voltage_third_harmonic_peak": core.q(clean(abs(pole[3][0])), "V"),
        "line_voltage_third_harmonic_rms": core.q(clean(abs(pole[3][0] - pole[3][1]) / math.sqrt(2.0)), "V"),
        "phase_current_ripple_rms": core.q(metrics["ripple_rms"], "A"),
        "phase_current_ripple_peak": core.q(metrics["ripple_peak"], "A"),
    })
    return result


def analyse(op: core.OperatingPoint | None = None, sag_v_dc: float = 620.0) -> dict:
    op = op or core.OperatingPoint()
    sag_v_dc = core.positive("sag_v_dc", sag_v_dc)
    core.check_linear(op, "svm")
    schemes = {scheme: scheme_result(op, scheme) for scheme in core.SCHEMES}
    computed = [s for s in schemes.values() if s["within_linear_range"]]
    lines = [s["line_voltage_fundamental_rms"]["value"] for s in computed]
    if max(lines) - min(lines) > 1e-4 * op.v_dc:
        raise ValueError("internal check failed: the schemes do not give the same line-voltage fundamental")
    if any(s["line_voltage_third_harmonic_rms"]["value"] > 1e-6 * op.v_dc for s in computed):
        raise ValueError("internal check failed: a third harmonic appears in the line voltage")
    dwell = dwell_check(op.modulation_index)
    if dwell["largest_dwell_difference"]["value"] > 1e-9 or dwell["largest_difference_between_the_two_zero_vectors"]["value"] > 1e-9:
        raise ValueError("internal check failed: carrier-based and space-vector dwell times differ")
    sagged = dataclasses.replace(op, v_dc=sag_v_dc)
    sample_angle = math.radians(20.0)
    v_dc = op.v_dc
    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {**core.operating_point_inputs(op), "sagging_dc_link_voltage": core.q(sag_v_dc, "V")},
        "modulation_index": core.q(op.modulation_index, "1"),
        "bridge_phase_voltage_peak": core.q(abs(op.bridge_phasor), "V"),
        "schemes": schemes,
        "gain_in_linear_range": core.q(2.0 / math.sqrt(3.0) - 1.0, "1"),
        "space_vector": {
            "active_vector_length": core.q(2.0 * v_dc / 3.0, "V"),
            "largest_circle_inside_the_hexagon": core.q(v_dc / math.sqrt(3.0), "V"),
            "circle_reached_by_sine_triangle_pwm": core.q(v_dc / 2.0, "V"),
            "reference_vector_length": core.q(abs(op.bridge_phasor), "V"),
            "example_at_20_deg": {
                "space_vector_formula": space_vector_dwell(op.modulation_index, sample_angle),
                "carrier_comparison": carrier_dwell(op.modulation_index, sample_angle, "svm"),
            },
            "dwell_time_check": dwell,
        },
        "sagging_dc_link": {
            "dc_link_voltage": core.q(sag_v_dc, "V"),
            "modulation_index_needed": core.q(sagged.modulation_index, "1"),
            "reachable": {scheme: sagged.modulation_index <= core.LINEAR_LIMIT[scheme] + 1e-12 for scheme in core.SCHEMES},
            "reference_peak": {scheme: core.q(reference_peak(sagged.modulation_index, scheme), "1") for scheme in core.SCHEMES},
            "by_scheme": [{"scheme": scheme, "reference_peak": core.q(reference_peak(sagged.modulation_index, scheme), "1"),
                           "injected_signal_peak": core.q(injected_peak(sagged.modulation_index, scheme), "1"),
                           "inside_carrier_range": sagged.modulation_index <= core.LINEAR_LIMIT[scheme] + 1e-12}
                          for scheme in SCHEMES],
        },
        "aipe_electrical": {
            "available": False,
            "skipped": "AIPE-Electrical-Design v0.6.0 implements sine-triangle PWM only; it has no third-harmonic or space-vector "
                       "modulator to compare with. The sine-triangle case is cross-checked in inverter_spwm.py.",
        },
        "assumptions": core.COMMON_ASSUMPTIONS + [
            "Natural sampling, synchronous carrier; the zero vectors share their time equally in the min-max scheme.",
            "The current is taken as linear between switching instants.",
        ],
        "limitations": ["Continuous modulation in the linear range only. A model result, not a measurement."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    core.add_operating_point_arguments(parser)
    parser.add_argument("--sag-v-dc", type=float, default=620.0, help="a lower DC-link voltage to test in V (default: %(default)s)")
    args = parser.parse_args()
    return analyse(core.operating_point_from(args), args.sag_v_dc)


if __name__ == "__main__":
    core.run_cli(main)
