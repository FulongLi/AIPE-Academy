"""Lab - Rates, areas and first-order equations: slope, area and the exponential.

Purpose
    Three things every later lesson uses. Read the slope of a waveform as a rate. Read the
    area under a waveform as what has accumulated. Solve the equation in which the rate of a
    quantity is proportional to its distance from an end value, by stepping it and in closed
    form.

Inputs (SI units)
    --rise-time     time the current takes to rise, in s (default 0.004)
    --flat-time     time it stays at its top value, in s (default 0.006)
    --fall-time     time it takes to fall back to zero, in s (default 0.002)
    --top           top value of the current, in A (default 2.0)
    --start         starting temperature of the cooling part, in degC (default 90)
    --end           temperature it settles at, in degC (default 25)
    --tau           time constant of the cooling, in s (default 120)
    --threshold     temperature whose crossing time is asked for, in degC (default 40)

Assumptions
    The current is a trapezoid made of straight pieces. The cooling follows a single time
    constant: its rate is proportional to the distance from the end value and nothing else.

Outputs (JSON)
    waveform        the three pieces of the current with slope and area, the charge moved,
                    the average, and samples of current and accumulated charge
    first_order     rate at the start, values after one, three and five time constants, the
                    time to the threshold, and the same solved by stepping with two step sizes

Validation performed by the script
    The slope of the accumulated charge returns the current at every sample. The stepped
    solution approaches the closed form as the step shrinks: ten times smaller steps give an
    error about ten times smaller.

Limits
    A calculation on ideal shapes, not a measurement.

Reproduce
    python labs/foundations/rates_and_areas.py
    python labs/foundations/rates_and_areas.py --tau 60 --threshold 30
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402

MODEL = "aipe-academy-rates-and-areas-1"
SAMPLES = 120


def trapezoid(t: float, rise: float, flat: float, fall: float, top: float) -> float:
    """The current at time t: a straight rise, a flat top, a straight fall, zero outside."""
    if t <= 0.0 or t >= rise + flat + fall:
        return 0.0
    if t < rise:
        return top * t / rise
    if t <= rise + flat:
        return top
    return top * (rise + flat + fall - t) / fall


def accumulated(t: float, rise: float, flat: float, fall: float, top: float) -> float:
    """The area under the current from zero to t, piece by piece (exact for straight pieces)."""
    t = min(max(t, 0.0), rise + flat + fall)
    if t <= rise:
        return 0.5 * top * t * t / rise
    area = 0.5 * top * rise
    if t <= rise + flat:
        return area + top * (t - rise)
    area += top * flat
    left = rise + flat + fall - t
    return area + 0.5 * top * fall - 0.5 * top * left * left / fall


def settle(t: float, start: float, end: float, tau: float) -> float:
    """Closed form of dx/dt = -(x - end)/tau with x(0) = start."""
    return end + (start - end) * math.exp(-t / tau)


def stepped(start: float, end: float, tau: float, until: float, steps: int) -> float:
    """The same equation taken at its word: in each small step the quantity moves by rate times step."""
    x, dt = start, until / steps
    for _ in range(steps):
        x += -(x - end) / tau * dt
    return x


STEP_COUNTS = (2, 5, 10, 20, 50, 100)  # how many steps the stepped solution takes over one time constant


def analyse(rise: float = 0.004, flat: float = 0.006, fall: float = 0.002, top: float = 2.0,
            start: float = 90.0, end: float = 25.0, tau: float = 120.0, threshold: float = 40.0) -> dict:
    for name, value in (("rise-time", rise), ("flat-time", flat), ("fall-time", fall), ("top", top), ("tau", tau)):
        fc.positive(name, value)
    fc.finite("start", start), fc.finite("end", end), fc.finite("threshold", threshold)
    if start == end:
        raise ValueError("start and end must differ, or nothing changes")
    if not min(start, end) < threshold < max(start, end):
        raise ValueError("the threshold must lie between the start and the end value")
    period = rise + flat + fall
    pieces = [
        {"name": "rise", "duration": fc.q(rise, "s"), "slope": fc.q(top / rise, "A/s"), "area": fc.q(0.5 * top * rise, "C")},
        {"name": "flat", "duration": fc.q(flat, "s"), "slope": fc.q(0.0, "A/s"), "area": fc.q(top * flat, "C")},
        {"name": "fall", "duration": fc.q(fall, "s"), "slope": fc.q(-top / fall, "A/s"), "area": fc.q(0.5 * top * fall, "C")},
    ]
    charge = sum(piece["area"]["value"] for piece in pieces)
    times = [period * k / SAMPLES for k in range(SAMPLES + 1)]
    current = [trapezoid(t, rise, flat, fall, top) for t in times]
    total = [accumulated(t, rise, flat, fall, top) for t in times]
    if abs(total[-1] - charge) > 1e-12 * max(charge, 1.0):
        raise ValueError("internal check failed: the pieces do not add up to the accumulated charge")
    # Going back: the slope of the accumulated charge is the current. A central difference is exact on a straight piece
    # of the current; the corners, where the slope of the current jumps, are left out.
    worst, h, corners = 0.0, period * 1e-4, (0.0, rise, rise + flat, period)
    for t in times:
        if min(abs(t - corner) for corner in corners) > 2 * h:
            slope = (accumulated(t + h, rise, flat, fall, top) - accumulated(t - h, rise, flat, fall, top)) / (2 * h)
            worst = max(worst, abs(slope - trapezoid(t, rise, flat, fall, top)))
    if worst > 1e-6 * top:
        raise ValueError("internal check failed: the slope of the accumulated charge is not the current")
    span = start - end
    coarse, fine = stepped(start, end, tau, tau, 10), stepped(start, end, tau, tau, 100)
    exact = settle(tau, start, end, tau)
    if not abs(fine - exact) < abs(coarse - exact):
        raise ValueError("internal check failed: smaller steps did not come closer to the closed form")
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"rise_time": fc.q(rise, "s"), "flat_time": fc.q(flat, "s"), "fall_time": fc.q(fall, "s"), "top": fc.q(top, "A"),
                   "start": fc.q(start, "degC"), "end": fc.q(end, "degC"), "time_constant": fc.q(tau, "s"), "threshold": fc.q(threshold, "degC")},
        "waveform": {
            "duration": fc.q(period, "s"), "pieces": pieces, "charge": fc.q(charge, "C"), "average": fc.q(charge / period, "A"),
            "samples": [{"time": fc.q(t, "s"), "current": fc.q(i, "A"), "charge": fc.q(c, "C")} for t, i, c in zip(times, current, total)],
            "slope_of_the_charge_returns_the_current_within": fc.q(worst, "A"),
        },
        "first_order": {
            "distance_at_start": fc.q(span, "K"), "rate_at_start": fc.q(-span / tau, "K/s"),
            "tangent_at_start_reaches_the_end_after": fc.q(tau, "s"),
            "after_one_time_constant": fc.q(exact, "degC"), "share_covered_after_one_time_constant": fc.q(1.0 - math.exp(-1.0), "1"),
            "after_three_time_constants": fc.q(settle(3 * tau, start, end, tau), "degC"),
            "after_five_time_constants": fc.q(settle(5 * tau, start, end, tau), "degC"),
            "left_after_five_time_constants": fc.q(math.exp(-5.0), "1"),
            "time_to_threshold": fc.q(tau * math.log(span / (threshold - end)), "s"),
            "stepped": {
                "ten_steps": fc.q(coarse, "degC"), "ten_steps_error": fc.q(coarse - exact, "K"),
                "hundred_steps": fc.q(fine, "degC"), "hundred_steps_error": fc.q(fine - exact, "K"),
                "against_step_count": [{"steps": fc.q(float(n), "1"), "step": fc.q(tau / n, "s"),
                                        "value": fc.q(stepped(start, end, tau, tau, n), "degC"),
                                        "error": fc.q(stepped(start, end, tau, tau, n) - exact, "K")} for n in STEP_COUNTS],
            },
            "curve": [{"time": fc.q(5 * tau * k / 100, "s"), "value": fc.q(settle(5 * tau * k / 100, start, end, tau), "degC")} for k in range(101)],
        },
        "assumptions": ["A trapezoid of straight pieces; a single time constant for the cooling."],
        "limitations": fc.LIMITATIONS,
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rise-time", type=float, default=0.004, help="rise time in s (default: %(default)s)")
    parser.add_argument("--flat-time", type=float, default=0.006, help="time at the top in s (default: %(default)s)")
    parser.add_argument("--fall-time", type=float, default=0.002, help="fall time in s (default: %(default)s)")
    parser.add_argument("--top", type=float, default=2.0, help="top value of the current in A (default: %(default)s)")
    parser.add_argument("--start", type=float, default=90.0, help="starting temperature in degC (default: %(default)s)")
    parser.add_argument("--end", type=float, default=25.0, help="end temperature in degC (default: %(default)s)")
    parser.add_argument("--tau", type=float, default=120.0, help="time constant in s (default: %(default)s)")
    parser.add_argument("--threshold", type=float, default=40.0, help="temperature to reach in degC (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.rise_time, args.flat_time, args.fall_time, args.top, args.start, args.end, args.tau, args.threshold)


if __name__ == "__main__":
    fc.run_cli(main)
