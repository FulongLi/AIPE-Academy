"""Lab - Single-phase inverters: the half bridge, and the full bridge with bipolar and with unipolar PWM.

Purpose
    Make one phase voltage of the 10 kW inverter of the earlier lessons, 230.9 V at 50 Hz, in three ways. A half
    bridge on the 800 V link switches its output between +400 V and -400 V. A full bridge on a 400 V link does the
    same with bipolar PWM, and with unipolar PWM adds the level zero. Compare the spectra: where the first group of
    harmonics lies, how large it is, and what ripple current it drives through the same inductor.

Inputs (SI units)
    --v-dc         DC-link voltage of the full bridge in V (default 400); the half bridge uses twice this
    --v-out        RMS value of the fundamental output voltage in V (default 400 / sqrt(3))
    --f-out        fundamental frequency in Hz (default 50)
    --pulses       carrier periods per fundamental period, an odd whole number (default 201)
    --inductance   inductor in series with the output, in H (default 2.5e-3)

Assumptions
    Ideal switches, no dead time, a stiff DC link. Sine-triangle modulation with natural sampling; both legs of the
    full bridge use the same carrier, and with unipolar PWM the second leg follows the inverted reference. Behind
    the inductor stands a sinusoidal voltage of the output frequency, so that the harmonics of the bridge voltage
    drive current through the inductor alone.

Outputs (JSON)
    modulation     modulation index, switching frequency, the fundamental each bridge produces
    half_bridge, bipolar, unipolar
                   voltage levels, RMS value, first harmonic group (order and frequency), largest harmonic and its
                   order, weighted distortion, RMS and largest peak-to-peak value of the ripple current,
                   voltage across a blocking switch, switching events per device and fundamental period
    spectra        the harmonics above one per cent of the fundamental, up to three times the carrier frequency
    against_modulation   the largest harmonic of bipolar and unipolar PWM for a range of modulation indices
    waveforms      reference, carrier and the three output voltages over a few carrier periods

Validation performed by the script
    The fundamental equals modulation index times DC-link voltage. The RMS value summed from the harmonics equals the
    one from the switching instants. The carrier harmonic of bipolar PWM matches the classical closed form with a
    Bessel function. The full bridge with bipolar PWM on half the link voltage gives the output of the half bridge.

Limits
    A calculation on ideal switches, not a measurement: dead time, device drops and a real load change the low
    harmonics.

Reproduce
    python labs/power-electronics/single_phase_inverter.py
    python labs/power-electronics/single_phase_inverter.py --pulses 51
"""
from __future__ import annotations

import argparse
import functools
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import inverter_core as core  # noqa: E402

MODEL = "aipe-academy-single-phase-inverter-1"
MODULATIONS = (0.2, 0.4, 0.6, 0.95)
q = core.q


@functools.lru_cache(maxsize=None)
def windows(m: float, pulses: int) -> tuple[tuple[float, float], ...]:
    return tuple(core.gate_windows(m, 0.0, pulses, 0, "spwm"))


@functools.lru_cache(maxsize=None)
def harmonic(kind: str, m: float, pulses: int, v_dc: float, n: int) -> complex:
    """Peak phasor of harmonic n of the output voltage. `v_dc` is the link of the full bridge."""
    first = core.pole_harmonic(list(windows(m, pulses)), v_dc, n)
    if kind == "unipolar":
        return first - core.pole_harmonic(list(windows(-m, pulses)), v_dc, n)
    return 2.0 * first            # bipolar: the second leg is the complement; the half bridge on twice the link is the same


def edges(kind: str, m: float, pulses: int, v_dc: float) -> list[tuple[float, float]]:
    """(time as a fraction of the period, output voltage from then on), sorted."""
    a = list(windows(m, pulses))
    if kind != "unipolar":
        rows = []
        for on, off in a:
            rows += [(on, v_dc), (off, -v_dc)]
        return [(0.0, -v_dc)] + rows
    b = list(windows(-m, pulses))
    events = sorted([(on, "a", 1) for on, _ in a] + [(off, "a", 0) for _, off in a] + [(on, "b", 1) for on, _ in b] + [(off, "b", 0) for _, off in b])
    state = {"a": 0, "b": 0}
    rows = [(0.0, 0.0)]
    for time, leg, value in events:
        state[leg] = value
        rows.append((time, v_dc * (state["a"] - state["b"])))
    return rows


def ripple(kind: str, m: float, pulses: int, v_dc: float, inductance: float, f_out: float) -> tuple[float, float]:
    """RMS and largest peak-to-peak value within one carrier period of the current that the harmonics drive through L."""
    rows = edges(kind, m, pulses, v_dc) + [(1.0, 0.0)]
    period, w = 1.0 / f_out, 2.0 * math.pi * f_out
    first = m * v_dc
    points, flux = [], 0.0
    for (t0, level), (t1, _) in zip(rows, rows[1:]):
        points.append((t0, flux))
        # Integral of level - first cos(w t) over the piece, in volt-seconds.
        flux += level * (t1 - t0) * period - first * (math.sin(2.0 * math.pi * t1) - math.sin(2.0 * math.pi * t0)) / w
    points.append((1.0, flux))
    largest = 0.0
    for k in range(pulses):
        inside = [value for time, value in points if k / pulses <= time <= (k + 1) / pulses]
        if inside:
            largest = max(largest, max(inside) - min(inside))
    return largest / inductance


def describe(kind: str, m: float, pulses: int, v_dc: float, inductance: float, f_out: float, top: int) -> dict:
    link = 2.0 * v_dc if kind == "half_bridge" else v_dc
    amplitudes = {n: abs(harmonic(kind, m, pulses, v_dc, n)) for n in range(1, top + 1)}
    first = amplitudes[1]
    rest = {n: a for n, a in amplitudes.items() if n > 1}
    largest = max(rest, key=rest.get)
    group = pulses if kind != "unipolar" else 2 * pulses
    w = 2.0 * math.pi * f_out
    ripple_ms = sum((a / (n * w * inductance)) ** 2 / 2.0 for n, a in rest.items())
    rms_harmonics = math.sqrt(sum(a * a / 2.0 for a in amplitudes.values()))
    rms_exact = v_dc if kind != "unipolar" else v_dc * math.sqrt(sum(abs(v) / v_dc * (t1 - t0) for (t0, v), (t1, _) in
                                                                      zip(edges(kind, m, pulses, v_dc), edges(kind, m, pulses, v_dc)[1:] + [(1.0, 0.0)])))
    return {
        "dc_link": q(link, "V"), "levels": [q(x, "V") for x in ((v_dc, -v_dc) if kind != "unipolar" else (v_dc, 0.0, -v_dc))],
        "voltage_step": q(2.0 * v_dc if kind != "unipolar" else v_dc, "V"),
        "fundamental_peak": q(first, "V"), "fundamental_rms": q(first / math.sqrt(2.0), "V"),
        "rms": q(rms_exact, "V"), "rms_from_harmonics_up_to_the_limit": q(rms_harmonics, "V"),
        "first_group_order": group, "first_group_frequency": q(group * f_out, "Hz"),
        "largest_harmonic_order": largest, "largest_harmonic_frequency": q(largest * f_out, "Hz"),
        "largest_harmonic_peak": q(rest[largest], "V"), "largest_harmonic_over_fundamental": q(rest[largest] / first, "1"),
        "weighted_distortion": q(math.sqrt(sum((a / n) ** 2 for n, a in rest.items())) / first, "1"),
        "ripple_current_rms": q(math.sqrt(ripple_ms), "A"), "ripple_current_peak_to_peak": q(ripple(kind, m, pulses, v_dc, inductance, f_out), "A"),
        "blocking_voltage": q(link, "V"), "switches": 2 if kind == "half_bridge" else 4,
        "switching_events_per_device_and_period": 2 * pulses,
        # Average of the two output terminals against the midpoint of the link. Bipolar PWM: the terminals are at
        # opposite rails, the average stays at zero. Unipolar PWM: both terminals are at times on the same rail. Half
        # bridge: one terminal is the midpoint itself, the other jumps between the rails.
        "common_mode_voltage_switches": kind != "bipolar",
        "common_mode_voltage_peak_to_peak": q(0.0 if kind == "bipolar" else v_dc, "V"),
    }


def analyse(v_dc: float = 400.0, v_out: float = 400.0 / math.sqrt(3.0), f_out: float = 50.0, pulses: int = 201, inductance: float = 2.5e-3) -> dict:
    for name, value in (("v-dc", v_dc), ("v-out", v_out), ("f-out", f_out), ("inductance", inductance)):
        core.positive(name, value)
    if isinstance(pulses, bool) or not isinstance(pulses, int) or pulses < 9 or pulses % 2 == 0:
        raise ValueError("pulses must be an odd whole number of at least 9")
    m = math.sqrt(2.0) * v_out / v_dc
    if m > 1.0:
        raise ValueError(f"v-out needs a modulation index of {m:.2f}: the peak of the output cannot exceed the DC-link voltage")
    top = 3 * pulses + 20
    kinds = ("half_bridge", "bipolar", "unipolar")
    result = {kind: describe(kind, m, pulses, v_dc, inductance, f_out, top) for kind in kinds}
    for kind in kinds:
        if abs(result[kind]["fundamental_peak"]["value"] / (m * v_dc) - 1.0) > 2e-3:
            raise ValueError("internal check failed: the fundamental is not modulation index times DC-link voltage")
    closed = 2.0 * core.spwm_sideband_peak(v_dc, m, 1, 0)
    if abs(abs(harmonic("bipolar", m, pulses, v_dc, pulses)) / closed - 1.0) > 2e-3:
        raise ValueError("internal check failed: the carrier harmonic differs from the closed form")
    spectra = {kind: [{"order": n, "frequency": q(n * f_out, "Hz"), "peak": q(abs(harmonic(kind, m, pulses, v_dc, n)), "V")}
                      for n in range(1, top + 1) if abs(harmonic(kind, m, pulses, v_dc, n)) > 0.01 * m * v_dc] for kind in ("bipolar", "unipolar")}
    rows = []
    for value in sorted(set(MODULATIONS) | {m}):          # the design point stands among the steps
        row = {"modulation_index": q(value, "1"), "design_point": value == m}
        for kind in ("bipolar", "unipolar"):
            amplitudes = {n: abs(harmonic(kind, value, pulses, v_dc, n)) for n in range(2, top + 1)}
            n = max(amplitudes, key=amplitudes.get)
            row[kind] = {"largest_harmonic_order": n, "largest_harmonic_peak": q(amplitudes[n], "V"),
                         "ripple_current_peak_to_peak": q(ripple(kind, value, pulses, v_dc, inductance, f_out), "A")}
        rows.append(row)
    # A few carrier periods around the crest of the reference, for the figure.
    span, samples = 4, 400
    shape = {kind: edges(kind, m, pulses, v_dc) for kind in ("bipolar", "unipolar")}

    def level(kind: str, time: float) -> float:
        value = shape[kind][0][1]
        for t, v in shape[kind]:
            if t > time:
                break
            value = v
        return value

    waves = []
    for k in range(samples + 1):
        time = k * span / (samples * pulses)
        theta = 2.0 * math.pi * time
        waves.append({"carrier_periods": q(k * span / samples, "1"), "reference": q(m * math.cos(theta), "1"), "carrier": q(core.carrier(time * pulses), "1"),
                      "bipolar": q(level("bipolar", time), "V"), "unipolar": q(level("unipolar", time), "V")})
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"v_dc": q(v_dc, "V"), "v_out": q(v_out, "V"), "f_out": q(f_out, "Hz"), "pulses": pulses, "inductance": q(inductance, "H")},
        "modulation": {"modulation_index": q(m, "1"), "switching_frequency": q(pulses * f_out, "Hz"), "fundamental_peak": q(m * v_dc, "V"),
                       "largest_output_rms_of_the_full_bridge": q(v_dc / math.sqrt(2.0), "V"),
                       "carrier_harmonic_closed_form": q(closed, "V")},
        **result,
        "comparison": {"largest_harmonic_unipolar_over_bipolar": q(result["unipolar"]["largest_harmonic_peak"]["value"] / result["bipolar"]["largest_harmonic_peak"]["value"], "1"),
                       "ripple_unipolar_over_bipolar": q(result["unipolar"]["ripple_current_peak_to_peak"]["value"] / result["bipolar"]["ripple_current_peak_to_peak"]["value"], "1"),
                       "ripple_rms_unipolar_over_bipolar": q(result["unipolar"]["ripple_current_rms"]["value"] / result["bipolar"]["ripple_current_rms"]["value"], "1")},
        "spectra": spectra,
        "against_modulation": rows,
        "waveforms": waves,
        "assumptions": ["Ideal switches, no dead time, a stiff DC link; sine-triangle modulation with natural sampling.",
                        "The harmonics of the bridge voltage drive current through the inductor alone."],
        "limitations": ["A calculation on ideal switches, not a measurement; dead time and device drops add low harmonics."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v-dc", type=float, default=400.0, help="DC-link voltage of the full bridge in V (default: %(default)s)")
    parser.add_argument("--v-out", type=float, default=400.0 / math.sqrt(3.0), help="RMS fundamental output voltage in V (default: %(default).1f)")
    parser.add_argument("--f-out", type=float, default=50.0, help="fundamental frequency in Hz (default: %(default)s)")
    parser.add_argument("--pulses", type=int, default=201, help="carrier periods per fundamental period (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=2.5e-3, help="series inductor in H (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.v_dc, args.v_out, args.f_out, args.pulses, args.inductance)


if __name__ == "__main__":
    core.run_cli(main)
