"""Lab 1 - From DC to three-phase AC: the eight switching states of the two-level bridge.

Purpose
    Tabulate the eight switching states with their pole, line and phase voltages and their
    space vectors, then step through them in six-step (square-wave) operation and find the
    fundamental and the harmonics of the output.

Inputs (SI units)
    --v-dc   DC-link voltage in V (default 800)

Assumptions
    Ideal switches, no dead time, stiff DC link, balanced star-connected load without a
    neutral connection. Voltages only: this lab needs no load current.

Outputs (JSON)
    states       for each state (s_a, s_b, s_c): pole voltages against the DC midpoint O, line
                 voltages, phase voltages against the load star point n, common-mode voltage
                 v_nO, and the space vector (magnitude, angle)
    six_step     state sequence, fundamental and RMS of phase and line voltage, low harmonics
    levels       the distinct values each kind of voltage can take

Validation performed by the script
    v_ab + v_bc + v_ca = 0 and v_an + v_bn + v_cn = 0 in every state; the six-step fundamental
    obtained from the switching instants equals the closed forms 2 V_dc / pi (phase, peak) and
    sqrt(6) V_dc / pi (line, RMS).

Limits
    A model result, not a measurement. Six-step operation is shown as the limit case; it is not
    a recommended modulation.

Reproduce
    python labs/power-electronics/inverter_switching_states.py
    python labs/power-electronics/inverter_switching_states.py --v-dc 600
"""
from __future__ import annotations

import argparse
import cmath
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inverter_core as core  # noqa: E402

MODEL = "three-phase-two-level-bridge-switching-states"
# Six-step order: each state differs from the previous one in exactly one leg.
SIX_STEP_SEQUENCE = ((1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1), (1, 0, 1))
STATE_NAMES = {(0, 0, 0): "V0", (1, 0, 0): "V1", (1, 1, 0): "V2", (0, 1, 0): "V3", (0, 1, 1): "V4",
               (0, 0, 1): "V5", (1, 0, 1): "V6", (1, 1, 1): "V7"}
STATES = tuple(sorted(STATE_NAMES, key=lambda s: int(STATE_NAMES[s][1])))  # V0 to V7, the order of the state table


def state_table(v_dc: float) -> list[dict]:
    rows = []
    for state in STATES:
        pole, line, phase = core.pole_voltages(state, v_dc), core.line_voltages(state, v_dc), core.phase_voltages(state, v_dc)
        if abs(sum(line)) > 1e-9 * v_dc or abs(sum(phase)) > 1e-9 * v_dc:
            raise ValueError("internal check failed: line or phase voltages do not sum to zero")
        vector = core.space_vector(state, v_dc)
        rows.append({
            "name": STATE_NAMES[state], "state": {"a": state[0], "b": state[1], "c": state[2]},
            "kind": "zero" if sum(state) in (0, 3) else "active",
            "pole_voltages_vs_O": {p: core.q(v, "V") for p, v in zip(core.PHASES, pole)},
            "line_voltages": {n: core.q(v, "V") for n, v in zip(("ab", "bc", "ca"), line)},
            "phase_voltages_vs_n": {p: core.q(v, "V") for p, v in zip(core.PHASES, phase)},
            "common_mode_voltage_nO": core.q(core.common_mode_voltage(state, v_dc), "V"),
            "space_vector": {"magnitude": core.q(abs(vector), "V"),
                             "angle": core.q(math.degrees(cmath.phase(vector)) % 360.0 if abs(vector) > 1e-12 else 0.0, "deg")},
        })
    return rows


def six_step_windows(phase: int) -> list[tuple[float, float]]:
    """High-side on-window of one leg in six-step operation, as fractions of the period.

    Leg a is high for half a period centred on t = 0, so that the fundamental of v_an is a cosine;
    b and c follow 120 and 240 degrees later. Windows are wrapped into [0, 1).
    """
    start = (core.PHASE_LAGS[phase] / (2.0 * math.pi) - 0.25) % 1.0
    end = start + 0.5
    return [(start, end)] if end <= 1.0 else [(0.0, end - 1.0), (start, 1.0)]


def six_step(v_dc: float, harmonics: tuple[int, ...] = (1, 3, 5, 7, 11, 13)) -> dict:
    windows = [six_step_windows(p) for p in range(3)]
    table = []
    for n in harmonics:
        pole = [core.pole_harmonic(w, v_dc, n) for w in windows]
        phase_a = pole[0] - sum(pole) / 3.0
        line_ab = pole[0] - pole[1]
        clean = lambda value: 0.0 if value < 1e-9 * v_dc else value  # triplen harmonics cancel exactly
        table.append({"order": n, "pole_voltage_peak": core.q(clean(abs(pole[0])), "V"),
                      "phase_voltage_peak": core.q(clean(abs(phase_a)), "V"),
                      "line_voltage_rms": core.q(clean(abs(line_ab) / math.sqrt(2.0)), "V")})
    fundamental = table[0]
    closed_phase_peak, closed_line_rms = 2.0 * v_dc / math.pi, math.sqrt(6.0) * v_dc / math.pi
    if abs(fundamental["phase_voltage_peak"]["value"] - closed_phase_peak) > 1e-9 * v_dc:
        raise ValueError("internal check failed: six-step fundamental differs from 2 V_dc / pi")
    # RMS values from the time each level is present: phase voltage is +-V_dc/3 for 2/3 of the period and
    # +-2V_dc/3 for 1/3; line voltage is +-V_dc for 2/3 of the period and 0 for 1/3.
    phase_rms = math.sqrt((2.0 / 3.0) * (v_dc / 3.0) ** 2 + (1.0 / 3.0) * (2.0 * v_dc / 3.0) ** 2)
    line_rms = math.sqrt((2.0 / 3.0) * v_dc ** 2)
    line_fundamental_rms = fundamental["line_voltage_rms"]["value"]
    return {
        "state_sequence": [STATE_NAMES[s] for s in SIX_STEP_SEQUENCE],
        "dwell_per_state": core.q(60.0, "deg"),
        "phase_voltage_fundamental_peak": core.q(fundamental["phase_voltage_peak"]["value"], "V"),
        "phase_voltage_fundamental_peak_closed_form": core.q(closed_phase_peak, "V"),
        "line_voltage_fundamental_rms": core.q(line_fundamental_rms, "V"),
        "line_voltage_fundamental_rms_closed_form": core.q(closed_line_rms, "V"),
        "phase_voltage_rms": core.q(phase_rms, "V"),
        "line_voltage_rms": core.q(line_rms, "V"),
        "line_voltage_thd": core.q(math.sqrt(line_rms ** 2 - line_fundamental_rms ** 2) / line_fundamental_rms, "1"),
        "harmonics": table,
    }


def analyse(v_dc: float = 800.0) -> dict:
    v_dc = core.positive("v_dc", v_dc)
    rows = state_table(v_dc)

    def levels(key: str) -> list[float]:
        return sorted({round(q["value"], 9) for row in rows for q in row[key].values()})

    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"dc_link_voltage": core.q(v_dc, "V")},
        "states": rows,
        "levels": {
            "pole_voltage_vs_O": core.q(levels("pole_voltages_vs_O"), "V"),
            "line_voltage": core.q(levels("line_voltages"), "V"),
            "phase_voltage_vs_n": core.q(levels("phase_voltages_vs_n"), "V"),
            "common_mode_voltage_nO": core.q(sorted({round(r["common_mode_voltage_nO"]["value"], 9) for r in rows}), "V"),
        },
        "active_vector_magnitude": core.q(2.0 * v_dc / 3.0, "V"),
        "six_step": six_step(v_dc),
        "assumptions": core.COMMON_ASSUMPTIONS + ["Space vectors use the amplitude-invariant (2/3) definition."],
        "limitations": ["Voltages of an ideal bridge only; no current, no losses, no dead time. A model result, not a measurement."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v-dc", type=float, default=800.0, help="DC-link voltage in V (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.v_dc)


if __name__ == "__main__":
    core.run_cli(main)
