"""Lab - Periodic waveforms: average, RMS and harmonics.

Purpose
    The three things that describe a repeating waveform in a converter. The average is what a
    filter keeps and what carries DC power. The RMS value is what heats a resistance. The
    harmonics say which sinusoids the waveform is made of. All three are computed here from
    sampled waveforms and compared with the closed forms for a rectangle, a triangle and a sine.

Inputs (SI units)
    --high          top level of the rectangular voltage, in V (default 24)
    --duty          share of the period at the top level (default 0.5)
    --frequency     repetition frequency, in Hz (default 100e3)
    --dc-current    DC value of the current with ripple, in A (default 2.5)
    --ripple        peak-to-peak value of its triangular ripple, in A (default 0.4)
    --sine-rms      RMS value of the sine that is compared, in V (default 230)

Assumptions
    Ideal shapes: a rectangle between zero and the top level, a symmetrical triangle on a DC
    value, a pure sine. Harmonics are those of the rectangle.

Outputs (JSON)
    rectangle       average, RMS, RMS of the alternating part, harmonics up to the fifteenth;
                    against_duty holds the average, the RMS value and the same harmonics for
                    duty cycles from 0.1 to 0.9
    current         average and RMS of the current with ripple, and of the same current when
                    it flows only while the rectangle is high
    sine            peak, RMS and the average of its magnitude
    crest           peak over RMS for the three shapes

Validation performed by the script
    The sampled values agree with the closed forms. The DC value squared plus the squares of
    the harmonic RMS values approach the RMS value squared (Parseval): the script reports how
    much the first fifteen harmonics carry. The rows of against_duty are closed forms too,
    compared with a coarser sampling of each rectangle.

Limits
    A calculation on ideal shapes, not a measurement.

Reproduce
    python labs/foundations/periodic_waveforms.py
    python labs/foundations/periodic_waveforms.py --duty 0.25
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402

MODEL = "aipe-academy-periodic-waveforms-1"
SAMPLES = 20000
HARMONICS = 15
DUTIES = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)  # duty cycles for which the spectrum of the rectangle is also printed
SWEEP_SAMPLES = 2000  # samples of a period with which each of those spectra is checked


def mean(values) -> float:
    return math.fsum(values) / len(values)


def rms(values) -> float:
    return math.sqrt(math.fsum(x * x for x in values) / len(values))


def harmonic_peak(values, order: int) -> float:
    """Amplitude of one harmonic of a sampled period (discrete Fourier sum)."""
    count = len(values)
    a = math.fsum(x * math.cos(2 * math.pi * order * k / count) for k, x in enumerate(values)) * 2 / count
    b = math.fsum(x * math.sin(2 * math.pi * order * k / count) for k, x in enumerate(values)) * 2 / count
    return math.hypot(a, b)


def rectangle_row(high: float, duty: float) -> dict:
    """Average, RMS value and harmonic peaks of the rectangle at one duty cycle: closed forms, checked by sampling."""
    count = SWEEP_SAMPLES
    wave = [(math.cos(2 * math.pi * k / count), math.sin(2 * math.pi * k / count)) for k in range(count)]
    high_samples = [k for k in range(count) if (k + 0.5) / count < duty]  # where the sampled rectangle is at its top level
    if abs(high * len(high_samples) / count - duty * high) > 2e-3 * high:
        raise ValueError(f"internal check failed: the average of the rectangle sampled at a duty cycle of {duty} disagrees with the closed form")
    rows = []
    for order in range(1, HARMONICS + 1):
        peak = 2 * high / (order * math.pi) * abs(math.sin(order * math.pi * duty))
        if peak < 1e-12 * high:
            peak = 0.0  # a harmonic that vanishes exactly, not the rounding of the sine
        a = math.fsum(wave[order * k % count][0] for k in high_samples) * 2 * high / count
        b = math.fsum(wave[order * k % count][1] for k in high_samples) * 2 * high / count
        if abs(math.hypot(a, b) - peak) > 2e-3 * high:
            raise ValueError(f"internal check failed: harmonic {order} of the rectangle sampled at a duty cycle of {duty} disagrees with the closed form")
        rows.append({"order": order, "peak": fc.q(peak, "V")})
    return {"duty": fc.q(duty, "1"), "average": fc.q(duty * high, "V"), "rms": fc.q(high * math.sqrt(duty), "V"), "harmonics": rows}


def analyse(high: float = 24.0, duty: float = 0.5, frequency: float = 100e3, dc: float = 2.5, ripple: float = 0.4,
            sine_rms: float = 230.0) -> dict:
    for name, value in (("high", high), ("frequency", frequency), ("dc-current", dc), ("ripple", ripple), ("sine-rms", sine_rms)):
        fc.positive(name, value)
    if not 0.0 < fc.finite("duty", duty) < 1.0:
        raise ValueError("duty must lie between 0 and 1")
    if ripple >= 2 * dc:
        raise ValueError("the ripple must stay below twice the DC value, or the current would change sign")
    # Samples at the middle of each step, so that an edge never falls on a sample.
    phase = [(k + 0.5) / SAMPLES for k in range(SAMPLES)]
    rect = [high if x < duty else 0.0 for x in phase]
    tri = [dc + ripple * ((x / duty - 0.5) if x < duty else (0.5 - (x - duty) / (1.0 - duty))) for x in phase]
    gated = [i if x < duty else 0.0 for i, x in zip(tri, phase)]
    sine = [math.sqrt(2.0) * sine_rms * math.sin(2 * math.pi * x) for x in phase]
    closed = {
        "rect_avg": duty * high, "rect_rms": high * math.sqrt(duty), "rect_ac": high * math.sqrt(duty * (1.0 - duty)),
        "tri_rms": math.sqrt(dc * dc + ripple * ripple / 12.0), "gated_avg": duty * dc,
        "gated_rms": math.sqrt(duty * (dc * dc + ripple * ripple / 12.0)),
    }
    sampled = {"rect_avg": mean(rect), "rect_rms": rms(rect), "rect_ac": rms([x - mean(rect) for x in rect]),
               "tri_rms": rms(tri), "gated_avg": mean(gated), "gated_rms": rms(gated)}
    for key, value in closed.items():
        if abs(sampled[key] - value) > 2e-4 * abs(value):
            raise ValueError(f"internal check failed: the sampled {key} is {sampled[key]}, the closed form {value}")
    if abs(rms(sine) - sine_rms) > 2e-4 * sine_rms or abs(mean(sine)) > 2e-4 * sine_rms:
        raise ValueError("internal check failed: the sampled sine disagrees with its RMS value or has an average")
    rows, carried = [], closed["rect_avg"] ** 2
    for order in range(1, HARMONICS + 1):
        peak = 2 * high / (order * math.pi) * abs(math.sin(order * math.pi * duty))
        if peak < 1e-12 * high:
            peak = 0.0  # a harmonic that vanishes exactly, not the rounding of the sine
        if abs(harmonic_peak(rect, order) - peak) > 2e-3 * high:
            raise ValueError(f"internal check failed: harmonic {order} of the sampled rectangle disagrees with the closed form")
        carried += peak * peak / 2.0
        rows.append({"order": order, "frequency": fc.q(order * frequency, "Hz"), "peak": fc.q(peak, "V"), "rms": fc.q(peak / math.sqrt(2.0), "V"),
                     "share_of_rms_squared_so_far": fc.q(carried / closed["rect_rms"] ** 2, "1")})
    fundamental = rows[0]["rms"]["value"]
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"high": fc.q(high, "V"), "duty": fc.q(duty, "1"), "frequency": fc.q(frequency, "Hz"), "period": fc.q(1.0 / frequency, "s"),
                   "dc_current": fc.q(dc, "A"), "ripple_peak_to_peak": fc.q(ripple, "A"), "sine_rms": fc.q(sine_rms, "V")},
        "rectangle": {
            "average": fc.q(closed["rect_avg"], "V"), "rms": fc.q(closed["rect_rms"], "V"),
            "rms_of_the_alternating_part": fc.q(closed["rect_ac"], "V"),
            "fundamental_peak": rows[0]["peak"], "fundamental_rms": rows[0]["rms"],
            # Of the mean square of the alternating part, the share the fundamental carries.
            "fundamental_share_of_the_alternating_mean_square": fc.q(fundamental ** 2 / closed["rect_ac"] ** 2, "1"),
            # RMS value of all harmonics above the fundamental, divided by the RMS value of the fundamental.
            "harmonics_above_the_fundamental_relative_to_it": fc.q(
                math.sqrt(max(closed["rect_ac"] ** 2 - fundamental ** 2, 0.0)) / fundamental, "1"),
            "harmonics": rows,
            "against_duty": [rectangle_row(high, d) for d in DUTIES],
        },
        "current": {
            "average": fc.q(dc, "A"), "ripple_rms": fc.q(ripple / math.sqrt(12.0), "A"), "rms": fc.q(closed["tri_rms"], "A"),
            "rms_above_average": fc.q(closed["tri_rms"] / dc - 1.0, "1"),
            "while_the_rectangle_is_high": {"average": fc.q(closed["gated_avg"], "A"), "rms": fc.q(closed["gated_rms"], "A")},
            "loss_in_one_ohm": {"with_the_rms_value": fc.q(closed["tri_rms"] ** 2, "W"), "with_the_average_only": fc.q(dc * dc, "W")},
        },
        "sine": {"rms": fc.q(sine_rms, "V"), "peak": fc.q(math.sqrt(2.0) * sine_rms, "V"),
                 "average_of_the_magnitude": fc.q(2.0 * math.sqrt(2.0) * sine_rms / math.pi, "V"), "average": fc.q(0.0, "V"),
                 "sampled_rms": fc.q(rms(sine), "V")},
        "crest": {"rectangle": fc.q(1.0 / math.sqrt(duty), "1"), "sine": fc.q(math.sqrt(2.0), "1"),
                  "triangle_around_zero": fc.q(math.sqrt(3.0), "1")},
        "assumptions": ["Ideal rectangle, triangle and sine."],
        "limitations": fc.LIMITATIONS,
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--high", type=float, default=24.0, help="top level of the rectangle in V (default: %(default)s)")
    parser.add_argument("--duty", type=float, default=0.5, help="share of the period at the top level (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=100e3, help="repetition frequency in Hz (default: %(default)s)")
    parser.add_argument("--dc-current", type=float, default=2.5, help="DC value of the current in A (default: %(default)s)")
    parser.add_argument("--ripple", type=float, default=0.4, help="peak-to-peak ripple in A (default: %(default)s)")
    parser.add_argument("--sine-rms", type=float, default=230.0, help="RMS value of the sine in V (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.high, args.duty, args.frequency, args.dc_current, args.ripple, args.sine_rms)


if __name__ == "__main__":
    fc.run_cli(main)
