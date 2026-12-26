"""Lab 2 - Sine-triangle PWM: modulation index, fundamental, linear range and harmonics.

Purpose
    For one operating point of the three-phase two-level inverter, find the modulation index the
    bridge needs, generate the naturally sampled sine-triangle switching pattern and read the
    fundamental and the harmonics of pole and line voltage from the switching instants.

Inputs (SI units; defaults are the 10 kW reference point of the module)
    --v-dc 800  --v-ll-rms 400  --f-out 50  --pulses 201  --power 10000  --power-factor 0.9
    --l-phase 2.5e-3  [--leading]

Assumptions
    Ideal switches, no dead time, stiff DC link, natural sampling, synchronous carrier
    (an integer number of carrier periods per fundamental period), balanced sinusoidal source
    behind one inductor per phase, no neutral connection.

Outputs (JSON)
    operating_point   source and bridge voltages, current, modulation index M
    linear_range      what M = 1 delivers, and the ratio to six-step operation
    against_modulation_index   fundamental and duty-cycle range for a few modulation indices and that of the operating point
    fundamental       from the switching instants, against M V_dc / 2
    harmonics         the largest harmonics of pole and line voltage, the carrier group checked
                      against the Bessel-function closed form
    line_voltage      RMS and total harmonic distortion, exact from the switching pattern
    current_ripple    RMS and peak of the switching ripple of the phase current
    aipe_electrical   the same point computed by AIPE-Electrical-Design v0.6.0, if installed

Validation performed by the script
    The fundamental read from the switching instants equals M V_dc / 2 within 1e-6; the carrier
    sidebands equal the Bessel closed form within 1e-6 of V_dc; when aipe_electrical is installed,
    its modulation index and currents are compared and the differences reported.

Limits
    M > 1 is refused (overmodulation is not modelled). A model result, not a measurement.

Reproduce
    python labs/power-electronics/inverter_spwm.py
    python labs/power-electronics/inverter_spwm.py --v-dc 700
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inverter_core as core  # noqa: E402

MODEL = "three-phase-two-level-spwm-natural-sampling"
MODULATION_STEPS = (0.2, 0.4, 0.6, 1.0)  # modulation indices tabulated beside that of the operating point


def harmonic_spectrum(op: core.OperatingPoint, scheme: str = "spwm", max_order: int | None = None) -> list[dict]:
    """Peak of pole voltage and RMS of line voltage for every harmonic order up to max_order."""
    max_order = max_order or 2 * op.pulses + 6
    windows = [core.gate_windows(op.modulation_index, op.bridge_angle, op.pulses, phase, scheme) for phase in range(2)]
    rows = []
    for n in range(1, max_order + 1):
        pole_a, pole_b = (core.pole_harmonic(w, op.v_dc, n) for w in windows)
        rows.append({"order": n, "pole_peak": abs(pole_a), "line_rms": abs(pole_a - pole_b) / math.sqrt(2.0)})
    return rows


def line_voltage_rms(op: core.OperatingPoint, scheme: str = "spwm") -> float:
    """Exact RMS of v_ab: it is +-V_dc whenever legs a and b are in different states."""
    solution = core.solve(op, scheme)
    differing = sum(t1 - t0 for (t0, t1), state in zip(zip(solution.times, solution.times[1:]), solution.states) if state[0] != state[1])
    return op.v_dc * math.sqrt(differing / op.period)


def modulation_sweep(op: core.OperatingPoint) -> list[dict]:
    """What other modulation indices give from the same DC link: the fundamental read from the switching instants of
    this pulse number, and the range the duty cycle of the upper switch covers. One row per index, ascending; the
    index of the operating point is one of them."""
    rows = []
    for m_index in sorted({*MODULATION_STEPS, op.modulation_index}):
        windows = [core.gate_windows(m_index, op.bridge_angle, op.pulses, phase) for phase in range(2)]
        pole_a, pole_b = (core.pole_harmonic(w, op.v_dc, 1) for w in windows)
        rows.append({
            "modulation_index": core.q(m_index, "1"), "is_the_operating_point": m_index == op.modulation_index,
            "pole_voltage_fundamental_peak": core.q(abs(pole_a), "V"),
            "line_voltage_fundamental_rms": core.q(abs(pole_a - pole_b) / math.sqrt(2.0), "V"),
            "duty_cycle_smallest": core.q(core.duty_cycle(-m_index), "1"),
            "duty_cycle_largest": core.q(core.duty_cycle(m_index), "1"),
        })
    return rows


def tool_comparison(op: core.OperatingPoint, metrics: dict) -> dict:
    tool, tool_op, reason = core.aipe_operating_point(op)
    if tool is None:
        return {"available": False, "skipped": reason}
    analysis = tool.analyse(tool_op)
    rows = {
        "modulation_index": (op.modulation_index, analysis["fundamental"]["modulation_index"]["value"]),
        "phase_current_peak_fundamental": (op.current_peak, analysis["fundamental"]["phase_current_peak"]["value"]),
        "phase_current_rms_with_ripple": (metrics["rms"], analysis["switched_model"]["phase_current_rms"]["value"]),
        "phase_current_ripple_rms": (metrics["ripple_rms"], analysis["switched_model"]["phase_current_ripple_rms"]["value"]),
    }
    return {
        "available": True, "package": "aipe-electrical", "model": analysis["model"], "model_version": analysis["model_version"],
        "comparison": {name: {"lab": lab, "aipe_electrical": ref, "relative_difference": core.relative_difference(lab, ref)}
                       for name, (lab, ref) in rows.items()},
    }


def analyse(op: core.OperatingPoint | None = None) -> dict:
    op = op or core.OperatingPoint()
    core.check_linear(op, "spwm")
    m_index, v_dc = op.modulation_index, op.v_dc
    spectrum = harmonic_spectrum(op)
    fundamental_peak = spectrum[0]["pole_peak"]
    if abs(fundamental_peak - m_index * v_dc / 2.0) > 1e-6 * v_dc:
        raise ValueError("internal check failed: fundamental differs from M V_dc / 2")
    pulses = op.pulses
    carrier_group = []
    for multiple, sideband in ((1, 0), (1, -2), (1, 2), (1, -4), (1, 4), (2, -1), (2, 1), (2, -3), (2, 3), (2, -5), (2, 5)):
        order = multiple * pulses + sideband
        row = spectrum[order - 1]
        closed = core.spwm_sideband_peak(v_dc, m_index, multiple, sideband)
        if abs(row["pole_peak"] - closed) > 1e-6 * v_dc:
            raise ValueError(f"internal check failed: harmonic {order} differs from the Bessel closed form")
        carrier_group.append({
            "order": order, "position": f"{multiple} x pulses {sideband:+d}" if sideband else f"{multiple} x pulses",
            "frequency": core.q(order * op.f_out, "Hz"), "pole_voltage_peak": core.q(row["pole_peak"], "V"),
            "pole_voltage_peak_closed_form": core.q(closed, "V"),
            "line_voltage_rms": core.q(0.0 if row["line_rms"] < 1e-9 * v_dc else row["line_rms"], "V"),
        })
    low_order = max(row["line_rms"] for row in spectrum[1:pulses // 2])
    line_rms = line_voltage_rms(op)
    line_fundamental = spectrum[0]["line_rms"]
    solution = core.solve(op)
    metrics = core.phase_current_metrics(solution)
    full = math.sqrt(3.0) / (2.0 * math.sqrt(2.0)) * v_dc
    six_step = math.sqrt(6.0) / math.pi * v_dc
    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": core.operating_point_inputs(op),
        "operating_point": {
            "source_phase_voltage_peak": core.q(op.source_peak, "V"),
            "phase_current_peak": core.q(op.current_peak, "A"),
            "phase_current_rms": core.q(op.current_peak / math.sqrt(2.0), "A"),
            "inductor_reactance": core.q(op.omega * op.l_phase, "Ohm"),
            "inductor_voltage_peak": core.q(op.omega * op.l_phase * op.current_peak, "V"),
            "bridge_phase_voltage_peak": core.q(abs(op.bridge_phasor), "V"),
            "bridge_voltage_lead_angle": core.q(math.degrees(op.bridge_angle), "deg"),
            "modulation_index": core.q(m_index, "1"),
            "modulation_index_without_inductor_drop": core.q(op.source_peak / (v_dc / 2.0), "1"),
        },
        "linear_range": {
            "modulation_index_limit": core.q(1.0, "1"),
            "phase_voltage_peak_at_limit": core.q(v_dc / 2.0, "V"),
            "line_voltage_rms_at_limit": core.q(full, "V"),
            "line_voltage_rms_six_step": core.q(six_step, "V"),
            "fraction_of_six_step_at_limit": core.q(full / six_step, "1"),
            "margin_left": core.q(1.0 - m_index, "1"),
        },
        "against_modulation_index": modulation_sweep(op),
        "fundamental": {
            "pole_voltage_peak_from_switching_instants": core.q(fundamental_peak, "V"),
            "pole_voltage_peak_expected": core.q(m_index * v_dc / 2.0, "V"),
            "line_voltage_rms_from_switching_instants": core.q(line_fundamental, "V"),
            "line_voltage_rms_expected": core.q(full * m_index, "V"),
        },
        "harmonics": {
            "largest_line_voltage_harmonic_below_half_the_carrier": core.q(0.0 if low_order < 1e-9 * v_dc else low_order, "V"),
            "carrier_groups": carrier_group,
            "note": "Harmonics at multiples of the carrier frequency are the same in all three legs and cancel in the line voltage.",
        },
        "line_voltage": {
            "rms": core.q(line_rms, "V"), "fundamental_rms": core.q(line_fundamental, "V"),
            "thd": core.q(math.sqrt(max(line_rms ** 2 - line_fundamental ** 2, 0.0)) / line_fundamental, "1"),
        },
        "current_ripple": {
            "phase_current_rms_with_ripple": core.q(metrics["rms"], "A"),
            "ripple_rms": core.q(metrics["ripple_rms"], "A"), "ripple_peak": core.q(metrics["ripple_peak"], "A"),
            "ripple_rms_over_fundamental_rms": core.q(metrics["ripple_rms"] / metrics["fundamental_rms"], "1"),
        },
        "aipe_electrical": tool_comparison(op, metrics),
        "assumptions": core.COMMON_ASSUMPTIONS + [
            "Natural sampling with a triangular carrier common to the three legs; synchronous pulse number.",
            "The current is taken as linear between switching instants.",
        ],
        "limitations": ["Linear range only (M <= 1); no dead time, no losses, no filter capacitor. A model result, not a measurement."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    core.add_operating_point_arguments(parser)
    return analyse(core.operating_point_from(parser.parse_args()))


if __name__ == "__main__":
    core.run_cli(main)
