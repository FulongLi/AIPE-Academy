"""Lab - Windings and the rotating field: three windings 120 degrees apart, and the field they make together.

Purpose
    A winding makes a magnetomotive force (MMF) round the air gap of a machine. The script shows the MMF of one coil
    and of a few coils side by side with their fundamental, adds the fundamentals of three windings 120 degrees
    apart that carry balanced currents, and finds that the sum is one wave of constant size whose peak sits at the
    electrical angle omega t: a field that turns. It computes the synchronous speed of the two AC machines of the
    course drive, reverses the field by swapping two phases and compares the place of the peak with the space vector
    of the inverter lessons.

Inputs (the defaults are the course drive, labs/machines-and-drives/drive_design.py)
    --angle       the instant, as the electrical angle omega t in degrees (default 60)
    --coils       coils side by side per pole and phase, for the shape of the MMF of one phase (default 3; an
                  illustration: the course drive holds no winding data)
    --frequency   supply frequency in Hz for `field` (default: the 50 Hz of the induction machine)
    --pole-pairs  pole pairs for `field` (default: the 2 of the induction machine)

Model (relative quantities: the course drive holds no turns, slots or winding currents, and none is invented)
    angle        theta is the angle round the air gap in electrical degrees, from the axis of phase a: one pole pair
                 is 360 degrees. With p pole pairs a mechanical angle is the electrical angle divided by p.
    one coil     a full-pitch coil makes a rectangular wave of height 1; its fundamental has the size 4/pi and its
                 odd harmonic h the size 4/(pi h), with
                 alternating sign
    one phase    n coils side by side, spread evenly over the 60 degrees a phase has under each pole, each carrying
                 1/n of the height: a staircase. Its harmonic h is that of one coil times
                 sin(h 30 deg) / (n sin(h 30 deg / n)).
    third        with every harmonic of its staircase kept, phase k makes i_k w(theta - k 120 deg). The third harmonic
    harmonic     of w is the same wave for all three phases (3 times 120 degrees is a full turn), so in the sum it is
                 multiplied by i_a + i_b + i_c, which is zero for balanced currents: it remains in one phase and
                 cancels in the sum of the three. The fifth harmonic does not cancel.
    three        from here on only the fundamentals, in units of the peak that one phase has at the peak of its
    phases       current. Phase k has its axis at k times 120 degrees and the current cos(omega t - k 120 deg):
                     F(theta) = sum of  i_k cos(theta - k 120 deg)  =  1.5 cos(theta - omega t)
    space        the amplitude-invariant vector of the inverter lessons (inverter_core.clarke), computed from the
    vector       three currents. The sum of the three fundamentals is 1.5 times its length, with its peak at its angle.
    speed        n = 60 f / p in rpm; in one period the field moves one pole pair, 360/p degrees of the stator

Outputs (JSON)
    coil, winding   the fundamental and the harmonics 3, 5 and 7 of one coil and of the coils of one phase, and the
                    angle between neighbouring coils
    full_waves      the third and the fifth harmonic of the sum of the three staircases, largest value over the steps
    instant         the three currents at --angle, the size of the sum and the place of its peak
    against_time    the same for twelve steps of 30 degrees, with the phase sequence reversed and the space vector
    one_phase       the two fields of opposite direction that one phase alone is made of
    machines        synchronous speed, period and angles of the two AC machines of the course drive
    field           the same for --frequency and --pole-pairs
    space_vector    currents, vector and field at an instant of 40 degrees, at which no contribution vanishes

Validation performed by the script
    The harmonics of the rectangular wave and of the staircase are found a second time by numerical integration. The
    three staircases are added at every step and the third harmonic of the sum, found by integration, is zero. At
    every step the peak of the sum is found by a scan round the air gap and compared with the closed form: its size
    is 1.5 and its place is omega t (minus omega t with two phases swapped). The sum equals 1.5 times the space
    vector at every step. One phase alone equals its two counter-rotating halves at every sampled angle.

Limits
    A calculation on ideal models with assumed parameters, not a measurement. From `instant` on only the fundamental
    of each phase is added; a real winding also has slots and end windings, and iron that saturates.

Reproduce
    python labs/machines-and-drives/md_rotating_field.py
    python labs/machines-and-drives/md_rotating_field.py --angle 150
    python labs/machines-and-drives/md_rotating_field.py --frequency 60
"""
from __future__ import annotations

import argparse
import cmath
import math

import drive_design as drive
import md_core as core
from md_core import q

MODEL = "aipe-academy-windings-and-the-rotating-field-1"
STEPS = tuple(float(a) for a in range(0, 360, 30))   # degrees of omega t: the steps of the interactive figure
DEFAULT_ANGLE = 60.0
DEFAULT_COILS = 3
VECTOR_ANGLE = 40.0          # an instant between the steps: no contribution vanishes or lies along the sum
SPACING = 120.0              # degrees between the axes of the three windings
BELT = 60.0                  # electrical degrees one phase has under each pole of a three-phase winding
HARMONICS = (3, 5, 7)
SAMPLES = 7200
SCAN = 720                   # places round the air gap at which the peak of the sum is looked for


def clean(value: float, tiny: float = 1e-12) -> float:
    return 0.0 if abs(value) < tiny else value


def coil_wave(theta_deg: float) -> float:
    """MMF of one full-pitch coil whose axis is at 0 degrees: +1 within a quarter turn of the axis, -1 elsewhere."""
    return 1.0 if math.cos(math.radians(theta_deg)) > 0.0 else -1.0


def coil_offsets(coils: int) -> list[float]:
    return [(k - (coils - 1) / 2.0) * BELT / coils for k in range(coils)]


def winding_wave(theta_deg: float, coils: int) -> float:
    """MMF of one phase: `coils` coils side by side over 60 degrees, each with 1/coils of the height."""
    return sum(coil_wave(theta_deg - offset) for offset in coil_offsets(coils)) / coils


def distribution(harmonic: int, coils: int) -> float:
    half = math.radians(harmonic * BELT / 2.0)
    return math.sin(half) / (coils * math.sin(half / coils))


def harmonic_of(wave, harmonic: int) -> float:
    """Cosine coefficient of a wave that is even about 0 degrees, by the midpoint rule."""
    step = 360.0 / SAMPLES
    return 2.0 / SAMPLES * sum(wave((s + 0.5) * step) * math.cos(math.radians(harmonic * (s + 0.5) * step)) for s in range(SAMPLES))


def shape(coils: int) -> dict:
    """Fundamental and harmonics of the MMF of `coils` coils side by side (1: one full-pitch coil)."""
    fundamental = 4.0 / math.pi * distribution(1, coils)
    core.check(abs(harmonic_of(lambda t: winding_wave(t, coils), 1) - fundamental) < 1e-3, "the fundamental is that of the staircase")
    rows = []
    for h in HARMONICS:
        size = 4.0 / (math.pi * h) * round(math.sin(h * math.pi / 2.0)) * distribution(h, coils)   # the sign alternates
        core.check(abs(harmonic_of(lambda t: winding_wave(t, coils), h) - size) < 1e-3, "a harmonic is that of the staircase")
        rows.append({"harmonic": h, "size": q(clean(size), "1"), "share_of_fundamental": q(abs(size) / fundamental, "1")})
    return {"coils": coils, "step": q(BELT / coils, "deg"), "fundamental": q(fundamental, "1"),
            "distribution_factor": q(distribution(1, coils), "1"), "harmonics": rows}


def harmonic_of_the_sum(three: tuple[float, float, float], harmonic: int, coils: int) -> float:
    """Size of one space harmonic of the sum of the three staircases, each scaled by the current of its phase."""
    step = 360.0 / SAMPLES
    coefficient = 0j
    for s in range(SAMPLES):
        theta = (s + 0.5) * step
        value = sum(i * winding_wave(theta - k * SPACING, coils) for k, i in enumerate(three))
        coefficient += value * cmath.exp(-1j * math.radians(harmonic * theta))
    return abs(2.0 / SAMPLES * coefficient)


def full_waves(coils: int) -> dict:
    """The three staircases with all their harmonics, added at every step of balanced currents."""
    block = shape(coils)
    share = {row["harmonic"]: row["share_of_fundamental"]["value"] for row in block["harmonics"]}
    fundamental = block["fundamental"]["value"]
    third = fifth = 0.0
    for a in STEPS:
        three = tuple(math.cos(math.radians(a - k * SPACING)) for k in range(3))
        core.check(abs(harmonic_of_the_sum(three, 1, coils) - 1.5 * fundamental) < 1e-3, "the fundamentals add up to 1.5 times that of one phase")
        third = max(third, harmonic_of_the_sum(three, 3, coils))
        fifth = max(fifth, harmonic_of_the_sum(three, 5, coils))
    core.check(third < 1e-3, "the third harmonics of the three phases cancel in the sum for balanced currents")
    core.check(abs(fifth - 1.5 * share[5] * fundamental) < 1e-3, "the fifth harmonics of the three phases do not cancel")
    return {"third_harmonic_of_one_phase": q(share[3], "1"), "third_harmonic_of_the_sum": q(clean(third, 1e-3), "1"),
            "fifth_harmonic_of_the_sum": q(fifth / (1.5 * fundamental), "1"),
            "note": "Shares of the fundamental. The staircases of the three phases are added with all their harmonics, with balanced currents, "
                    "at each of the twelve steps; the largest value is given."}


def currents(angle_deg: float, swapped: bool = False) -> tuple[float, float, float]:
    """Balanced currents of peak 1 at the instant omega t; `swapped` exchanges the supply of phases b and c."""
    lags = (0.0, 2.0 * SPACING, SPACING) if swapped else (0.0, SPACING, 2.0 * SPACING)
    return tuple(clean(math.cos(math.radians(angle_deg - lag))) for lag in lags)


def contribution(phase: int, current: float, theta_deg: float) -> float:
    """Fundamental of the MMF of one phase at the place theta: its axis is at phase times 120 degrees."""
    return current * math.cos(math.radians(theta_deg - phase * SPACING))


def total(three: tuple[float, float, float], theta_deg: float) -> float:
    return sum(contribution(k, i, theta_deg) for k, i in enumerate(three))


def peak(three: tuple[float, float, float]) -> tuple[float, float]:
    """Size and place (degrees, 0 to 360) of the peak of the sum, checked against a scan round the air gap."""
    along = sum(i * math.cos(math.radians(k * SPACING)) for k, i in enumerate(three))
    across = sum(i * math.sin(math.radians(k * SPACING)) for k, i in enumerate(three))
    size, place = math.hypot(along, across), math.degrees(math.atan2(across, along)) % 360.0
    place = 0.0 if abs(place - 360.0) < 1e-9 else round(place, 9)
    step = 360.0 / SCAN
    found = max(range(SCAN), key=lambda s: total(three, s * step))
    core.check(abs(total(three, found * step) - size) < 1e-4 * max(size, 1.0), "the scan finds the size of the peak")
    core.check(min(abs(found * step - place), 360.0 - abs(found * step - place)) <= step, "the scan finds the place of the peak")
    return size, place


def instant_row(angle_deg: float) -> dict:
    three = currents(angle_deg)
    size, place = peak(three)
    back_size, back_place = peak(currents(angle_deg, swapped=True))
    vector = complex(*drive.inverter_core.clarke(*three))
    core.check(abs(size - 1.5) < 1e-9 and abs(back_size - 1.5) < 1e-9, "the sum of the three phases has the constant size 1.5")
    core.check(abs(cmath.exp(1j * math.radians(place)) - cmath.exp(1j * math.radians(angle_deg))) < 1e-6, "the peak sits at omega t")
    core.check(abs(cmath.exp(1j * math.radians(back_place)) - cmath.exp(-1j * math.radians(angle_deg))) < 1e-6, "with two phases swapped the peak sits at minus omega t")
    core.check(abs(1.5 * vector - cmath.rect(size, math.radians(place))) < 1e-9, "the sum is 1.5 times the space vector")
    return {"angle": q(angle_deg, "deg"),
            "current_a": q(three[0], "1"), "current_b": q(three[1], "1"), "current_c": q(three[2], "1"),
            "size": q(size, "1"), "peak_at": q(place, "deg"), "peak_at_swapped": q(back_place, "deg"),
            "vector_alpha": q(clean(vector.real), "1"), "vector_beta": q(clean(vector.imag), "1"),
            "vector_length": q(abs(vector), "1"), "vector_angle": q(clean(math.degrees(cmath.phase(vector)) % 360.0, 1e-9), "deg")}


def speed_row(frequency: float, pole_pairs: int, angle_deg: float) -> dict:
    rpm = 60.0 * frequency / pole_pairs
    return {"pole_pairs": pole_pairs, "poles": 2 * pole_pairs, "frequency": q(frequency, "Hz"), "period": q(1.0 / frequency, "s"),
            "synchronous_speed": q(rpm, "rpm"), "synchronous_speed_swapped": q(-rpm, "rpm"),
            "mechanical_speed": q(rpm * math.pi / 30.0, "rad/s"),
            "stator_angle_per_period": q(360.0 / pole_pairs, "deg"), "stator_angle_of_the_instant": q(angle_deg / pole_pairs, "deg")}


def analyse(angle: float = DEFAULT_ANGLE, coils: int = DEFAULT_COILS, frequency: float = drive.IM_FREQUENCY,
            pole_pairs: int = drive.IM_POLE_PAIRS) -> dict:
    core.within("angle", angle, 0.0, 360.0)
    core.positive("frequency", frequency)
    for name, value in (("coils", coils), ("pole-pairs", pole_pairs)):
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 12:
            raise ValueError(f"{name} must be a whole number from 1 to 12, got {value!r}")
    rows = [instant_row(a) for a in STEPS]
    # One phase alone stands still and pulsates: two fields of half its size that turn in opposite directions.
    for a in STEPS:
        i_a = math.cos(math.radians(a))
        for theta in range(0, 360, 15):
            two = 0.5 * math.cos(math.radians(theta - a)) + 0.5 * math.cos(math.radians(theta + a))
            core.check(abs(contribution(0, i_a, theta) - two) < 1e-12, "one phase is two fields of opposite direction")
    induction = speed_row(drive.IM_FREQUENCY, drive.IM_POLE_PAIRS, angle)
    core.check(abs(induction["mechanical_speed"]["value"] - drive.im_synchronous_speed()) < 1e-9, "the synchronous speed is that of the design")
    magnet = speed_row(drive.pm_rated()["frequency"], drive.PM_POLE_PAIRS, angle)
    core.check(abs(magnet["synchronous_speed"]["value"] - drive.PM_SPEED) < 1e-6, "the permanent-magnet machine turns with its field")
    core.check(abs(2.0 * math.pi * magnet["frequency"]["value"] - drive.pm_omega()) < 1e-6, "the electrical frequency is that of the design")
    return {
        "model": MODEL,
        "validation_status": "analytical-example; assumed design data, not a measurement",
        "inputs": {"angle": q(angle, "deg"), "coils": coils, "frequency": q(frequency, "Hz"), "pole_pairs": pole_pairs,
                   "spacing_of_the_windings": q(SPACING, "deg"), "step_of_the_instants": q(STEPS[1] - STEPS[0], "deg"),
                   "one_pole_pair": q(360.0, "deg")},
        "coil": shape(1),
        "winding": shape(coils),
        "full_waves": full_waves(coils),
        "instant": instant_row(angle),
        "against_time": rows,
        "one_phase": {"forward": q(0.5, "1"), "backward": q(0.5, "1"),
                      "note": "The fundamental of one phase stands still and pulsates. It equals two fields of this size that turn in opposite directions."},
        "machines": {"induction": induction, "permanent_magnet": magnet},
        "field": speed_row(frequency, pole_pairs, angle),
        "space_vector": instant_row(VECTOR_ANGLE) | {"field_per_vector": q(1.5, "1")},
        "assumptions": [core.ASSUMED,
                        "The course drive holds no winding data. Every MMF is relative: the fundamental of one phase at the peak of its current is 1.",
                        "The number of coils side by side is an illustration of how a winding is spread, not a property of the machines of the course drive.",
                        "Balanced sinusoidal currents; from `instant` on, of each phase only the fundamental of its MMF is added. A uniform air gap and iron that does not saturate."],
        "limitations": core.LIMITATIONS + ["A real winding also has slots and end windings, which are not modelled here; its harmonics are shown only in `coil`, `winding` and `full_waves`."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--angle", type=float, default=DEFAULT_ANGLE, help="the instant as omega t in degrees (default: %(default)s)")
    parser.add_argument("--coils", type=int, default=DEFAULT_COILS, help="coils side by side per pole and phase (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=drive.IM_FREQUENCY, help="supply frequency in Hz (default: %(default)s)")
    parser.add_argument("--pole-pairs", type=int, default=drive.IM_POLE_PAIRS, help="pole pairs (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.angle, args.coils, args.frequency, args.pole_pairs)


if __name__ == "__main__":
    core.run_cli(main)
