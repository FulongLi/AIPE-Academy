"""Lab - Complex numbers for AC circuits: one arrow, two ways to write it, and the arrow that turns.

Purpose
    A complex number is an arrow in a plane. It is written with a horizontal and a vertical part
    (rectangular form) or with a length and an angle (polar form). The lab converts between the
    two, adds two voltages with the parts, multiplies and divides with length and angle, sums the
    series of the exponential function term by term, and follows an arrow that turns once per
    period: its horizontal part is a cosine.

Inputs (SI units, angles in degrees)
    --line-voltage      RMS voltage between two lines of a three-phase system, in V (default 400);
                        the first voltage is the phase voltage, this value divided by sqrt(3), at 0 degrees
    --second-magnitude  RMS value of the second voltage, in V (default 100)
    --second-angle      angle of the second voltage, in degrees (default 60)
    --frequency         frequency of the turning arrow, in Hz (default 50)
    --unit-angle        angle of the unit arrow whose series is summed, in degrees, between
                        -180 and 180 (default 60)

Assumptions
    Pure sines of one frequency. The numbers are exact objects of arithmetic, not signals of a
    circuit: nothing here has a resistance, a loss or a tolerance.

Outputs (JSON)
    first, second   the two voltages in both forms
    sum             their sum, in both forms, and the plain sum of the two lengths
    turned          the second voltage times j, and times j again
    quotient        the sum divided by the second voltage, in both forms
    conjugate       the conjugate of the second voltage and the product of the two
    quadrant        a number left of the vertical axis: what the arctangent of the ratio returns,
                    and the angle that atan2 returns
    unit_arrow      cosine and sine of the unit angle, and the partial sums of the series
    rotating        the arrow of the first voltage, as long as its peak value, turning at the frequency
    against_angle   that arrow every 30 degrees of one turn: time, horizontal and vertical part

Validation performed by the script
    All arithmetic is done on pairs of floats by the small functions below. Every result is then
    compared with Python's built-in complex numbers and the cmath module. A product formed with
    the parts is compared with the one formed with lengths and angles, a quotient is multiplied
    back, and the series must arrive at cos + j sin. Any disagreement raises an error.

Limits
    A calculation with exact numbers, not a measurement.

Reproduce
    python labs/foundations/complex_numbers.py
    python labs/foundations/complex_numbers.py --second-angle 90
"""
from __future__ import annotations

import argparse
import cmath
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402

MODEL = "aipe-academy-complex-numbers-1"
ANGLES = [30.0 * k for k in range(12)]  # the steps of one turn that the lesson shows
TRAP = (-3.0, 4.0)  # a number left of the vertical axis, for the quadrant of the arctangent
SERIES_TERMS = 40
TOLERANCE = 1e-9

Pair = tuple[float, float]  # (horizontal part, vertical part)


def to_rect(magnitude: float, degrees: float) -> Pair:
    return magnitude * math.cos(math.radians(degrees)), magnitude * math.sin(math.radians(degrees))


def to_polar(z: Pair) -> tuple[float, float]:
    """Length (Pythagoras) and angle in degrees, in the right quadrant (atan2), between -180 and 180."""
    return math.hypot(z[0], z[1]), math.degrees(math.atan2(z[1], z[0]))


def add(z: Pair, w: Pair) -> Pair:
    return z[0] + w[0], z[1] + w[1]


def multiply(z: Pair, w: Pair) -> Pair:
    """(a + jb)(c + jd) = (ac - bd) + j(ad + bc), because j times j is -1."""
    return z[0] * w[0] - z[1] * w[1], z[0] * w[1] + z[1] * w[0]


def conjugate(z: Pair) -> Pair:
    return z[0], -z[1]


def divide(z: Pair, w: Pair) -> Pair:
    """Multiply above and below by the conjugate of the divisor: below stands its length squared."""
    below = w[0] * w[0] + w[1] * w[1]
    if below == 0.0:
        raise ValueError("cannot divide by a number of length zero")
    above = multiply(z, conjugate(w))
    return above[0] / below, above[1] / below


def series_of_the_exponential(radians: float, terms: int = SERIES_TERMS) -> list[Pair]:
    """Partial sums of 1 + (j theta) + (j theta)^2/2! + ...: each term is the last one times j theta / n."""
    term, total, sums = (1.0, 0.0), (1.0, 0.0), [(1.0, 0.0)]
    for n in range(1, terms):
        term = multiply(term, (0.0, radians / n))
        total = add(total, term)
        sums.append(total)
    return sums


def wrap(degrees: float) -> float:
    """The same direction as an angle between -180 (excluded) and 180 degrees."""
    wrapped = math.fmod(degrees, 360.0)
    if wrapped > 180.0:
        wrapped -= 360.0
    elif wrapped <= -180.0:
        wrapped += 360.0
    return wrapped


def same(z: Pair, reference: complex, scale: float) -> bool:
    return abs(complex(z[0], z[1]) - reference) <= TOLERANCE * max(scale, 1.0)


def both_forms(z: Pair, unit: str) -> dict:
    magnitude, angle = to_polar(z)
    return {"rectangular": {"horizontal": fc.q(z[0], unit), "vertical": fc.q(z[1], unit)},
            "polar": {"magnitude": fc.q(magnitude, unit), "angle": fc.q(angle, "deg")}}


def analyse(line_voltage: float = 400.0, second_magnitude: float = 100.0, second_angle: float = 60.0,
            frequency: float = 50.0, unit_angle: float = 60.0) -> dict:
    fc.positive("line-voltage", line_voltage)
    fc.positive("second-magnitude", second_magnitude)
    fc.positive("frequency", frequency)
    if not -360.0 <= fc.finite("second-angle", second_angle) <= 360.0:
        raise ValueError(f"second-angle must lie between -360 and 360 degrees, got {second_angle!r}")
    if not -180.0 <= fc.finite("unit-angle", unit_angle) <= 180.0:
        raise ValueError(f"unit-angle must lie between -180 and 180 degrees, got {unit_angle!r}")
    phase_voltage = line_voltage / math.sqrt(3.0)
    scale = phase_voltage + second_magnitude
    j = (0.0, 1.0)

    # ---- the two voltages, their sum, a turn and a quotient, with pairs of floats
    a, b = to_rect(phase_voltage, 0.0), to_rect(second_magnitude, second_angle)
    total = add(a, b)
    turned, turned_twice = multiply(j, b), multiply(j, multiply(j, b))
    quotient = divide(total, b)
    b_star = conjugate(b)
    b_times_conjugate = multiply(b, b_star)

    # ---- the same with Python's own complex numbers
    ca, cb = cmath.rect(phase_voltage, 0.0), cmath.rect(second_magnitude, math.radians(second_angle))
    checks = [
        ("the sum", total, ca + cb, scale), ("the product with j", turned, 1j * cb, scale),
        ("the product with j times j", turned_twice, -cb, scale), ("the quotient", quotient, (ca + cb) / cb, abs((ca + cb) / cb)),
        ("the conjugate", b_star, cb.conjugate(), scale), ("a number times its conjugate", b_times_conjugate, cb * cb.conjugate(), scale * scale),
        ("the quotient multiplied back", multiply(quotient, b), ca + cb, scale),
    ]
    for name, mine, reference, size in checks:
        if not same(mine, reference, size):
            raise ValueError(f"internal check failed: {name} disagrees with Python's complex arithmetic")
    for name, z, reference in (("the sum", total, ca + cb), ("the second voltage", b, cb), ("the quotient", quotient, (ca + cb) / cb)):
        magnitude, angle = to_polar(z)
        if abs(magnitude - abs(reference)) > TOLERANCE * max(scale, abs(reference)) or abs(wrap(angle - math.degrees(cmath.phase(reference)))) > 1e-7:
            raise ValueError(f"internal check failed: the polar form of {name} disagrees with cmath")
    # Lengths multiply and angles add; lengths divide and angles subtract.
    sum_magnitude, sum_angle = to_polar(total)
    if not same(to_rect(1.0 * second_magnitude, 90.0 + second_angle), 1j * cb, scale):
        raise ValueError("internal check failed: multiplying with lengths and angles disagrees with multiplying with the parts")
    if not same(to_rect(sum_magnitude / second_magnitude, sum_angle - second_angle), (ca + cb) / cb, abs((ca + cb) / cb)):
        raise ValueError("internal check failed: dividing with lengths and angles disagrees with dividing with the parts")
    if abs(b_times_conjugate[0] - second_magnitude ** 2) > TOLERANCE * scale * scale or abs(b_times_conjugate[1]) > TOLERANCE * scale * scale:
        raise ValueError("internal check failed: a number times its conjugate is not its length squared")

    # ---- the quadrant of the arctangent
    trap_magnitude, trap_angle = to_polar(TRAP)
    plain_arctangent = math.degrees(math.atan(TRAP[1] / TRAP[0]))
    if abs(trap_angle - math.degrees(cmath.phase(complex(*TRAP)))) > 1e-9:
        raise ValueError("internal check failed: atan2 disagrees with cmath")

    # ---- the unit arrow: the series of the exponential function, summed term by term
    theta = math.radians(unit_angle)
    sums = series_of_the_exponential(theta)
    target = (math.cos(theta), math.sin(theta))
    errors = [math.hypot(s[0] - target[0], s[1] - target[1]) for s in sums]
    if errors[-1] > 1e-12 or not same(sums[-1], cmath.exp(1j * theta), 1.0):
        raise ValueError("internal check failed: the series of the exponential does not arrive at cos + j sin")
    terms_to_a_millionth = next(k + 1 for k, error in enumerate(errors) if error < 1e-6)

    # ---- the arrow that turns once per period
    period, omega, peak = 1.0 / frequency, 2.0 * math.pi * frequency, math.sqrt(2.0) * phase_voltage
    rows = []
    for degrees in ANGLES:
        time = degrees / 360.0 * period
        arrow = multiply((peak, 0.0), to_rect(1.0, degrees))
        if not same(arrow, peak * cmath.exp(1j * omega * time), peak) or abs(arrow[0] - peak * math.cos(omega * time)) > TOLERANCE * peak:
            raise ValueError("internal check failed: the horizontal part of the turning arrow is not the cosine")
        # A part that is zero but for rounding is printed as zero.
        horizontal, vertical = (0.0 if abs(part) < TOLERANCE * peak else part for part in arrow)
        rows.append({"angle": fc.q(degrees, "deg"), "time": fc.q(time, "s"), "horizontal": fc.q(horizontal, "V"), "vertical": fc.q(vertical, "V")})

    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"line_voltage_rms": fc.q(line_voltage, "V"), "second_magnitude": fc.q(second_magnitude, "V"),
                   "second_angle": fc.q(second_angle, "deg"), "frequency": fc.q(frequency, "Hz"), "unit_angle": fc.q(unit_angle, "deg")},
        "first": both_forms(a, "V"),
        "second": both_forms(b, "V"),
        "sum": {**both_forms(total, "V"), "plain_sum_of_the_magnitudes": fc.q(phase_voltage + second_magnitude, "V")},
        "turned": {
            "by_j": {**both_forms(turned, "V"), "angle_added": fc.q(90.0, "deg")},
            "by_j_twice": {**both_forms(turned_twice, "V"), "angles_added": fc.q(second_angle + 180.0, "deg"),
                           "note": "Two quarter turns: the arrow points the opposite way, which is the number times -1."},
        },
        "quotient": {**both_forms(quotient, "1"), "note": "The sum divided by the second voltage: lengths divide, angles subtract."},
        "conjugate": {
            "of_the_second": both_forms(b_star, "V"),
            "second_times_its_conjugate": {"horizontal": fc.q(b_times_conjugate[0], "V^2"), "vertical": fc.q(b_times_conjugate[1], "V^2")},
            "magnitude_squared": fc.q(second_magnitude ** 2, "V^2"),
        },
        "quadrant": {
            "number": {"horizontal": fc.q(TRAP[0], "1"), "vertical": fc.q(TRAP[1], "1")},
            "magnitude": fc.q(trap_magnitude, "1"),
            "arctangent_of_the_ratio": fc.q(plain_arctangent, "deg"),
            "angle": fc.q(trap_angle, "deg"),
            "mirror_number_angle": fc.q(to_polar((-TRAP[0], TRAP[1]))[1], "deg"),
            "note": "The arctangent of vertical/horizontal is the angle of the opposite arrow; atan2 looks at both signs.",
        },
        "unit_arrow": {
            "angle": fc.q(unit_angle, "deg"), "angle_in_radians": fc.q(theta, "rad"),
            "cosine": fc.q(target[0], "1"), "sine": fc.q(target[1], "1"),
            "terms_until_closer_than_a_millionth": terms_to_a_millionth,
            "partial_sums": [{"terms": k + 1, "horizontal": fc.q(s[0], "1"), "vertical": fc.q(s[1], "1"), "distance_from_the_arrow": fc.q(e, "1")}
                             for k, (s, e) in enumerate(zip(sums, errors))][:12],
        },
        "rotating": {
            "peak": fc.q(peak, "V"), "period": fc.q(period, "s"), "angular_frequency": fc.q(omega, "rad/s"),
            "time_per_step": fc.q(period / len(ANGLES), "s"),
        },
        "against_angle": rows,
        "assumptions": ["Pure sines of one frequency; the first voltage is the reference at 0 degrees."],
        "limitations": ["Exact arithmetic on numbers: a calculation, not a measurement."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--line-voltage", type=float, default=400.0, help="line-to-line RMS voltage in V (default: %(default)s)")
    parser.add_argument("--second-magnitude", type=float, default=100.0, help="RMS value of the second voltage in V (default: %(default)s)")
    parser.add_argument("--second-angle", type=float, default=60.0, help="angle of the second voltage in degrees (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=50.0, help="frequency of the turning arrow in Hz (default: %(default)s)")
    parser.add_argument("--unit-angle", type=float, default=60.0, help="angle of the unit arrow in degrees (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.line_voltage, args.second_magnitude, args.second_angle, args.frequency, args.unit_angle)


if __name__ == "__main__":
    fc.run_cli(main)
