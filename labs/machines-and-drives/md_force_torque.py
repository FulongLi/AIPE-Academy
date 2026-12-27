"""Lab - Force, torque and back-EMF: one coil in a field, and the DC machine of the course drive.

Purpose
    A coil that carries a current in a magnetic field is turned by it, and a coil that turns in the field has a
    voltage induced in it. The script shows that one number does both: the torque per ampere of a machine is its
    voltage per radian per second. It computes the torque and the back-EMF of the DC machine of the course drive,
    the electrical and the mechanical power on the two sides of its air gap, one coil against its angle with what a
    commutator makes of it, and the torque of an inductance that changes with angle.

Inputs (SI units; the defaults are the course drive, labs/machines-and-drives/drive_design.py)
    --current             armature current in A (default: the rated 16 A; negative for a generator)
    --speed               angular speed in rad/s (default: the rated speed of the DC machine)
    --angle               angle of the coil in degrees, for the single values of one coil (default 30)
    --reluctance-current  current in the coil whose inductance changes with angle, in A (default: 20 A, the rated
                          peak current of the permanent-magnet machine)

Model
    machine      torque = k i and back-EMF = k w with one constant k (2.4 V s/rad = 2.4 N m/A)
    one coil     a coil in a uniform field links the flux K sin(theta); theta is the angle of its plane from the
                 direction of the field. Its torque per ampere and its voltage per rad/s are both K cos(theta).
                 The commutator reverses the connection of the coil whenever cos(theta) changes sign. K is chosen
                 so that the mean over a turn is the constant k of the machine: K = k pi / 2.
    many coils   n coils spaced evenly over half a turn, each behind the commutator, with the same mean
    reluctance   a coil whose inductance swings between the two inductances of the permanent-magnet machine of the
                 course drive as the rotor turns: L(theta) = (L_q + L_d)/2 + (L_q - L_d)/2 cos(2 theta), with theta
                 the angle of the rotor's long axis from the axis of the coil; torque = (1/2) i^2 dL/dtheta

Outputs (JSON)
    machine      constant, torque, back-EMF, the power on each side of the air gap, motor or generator
    coil         K, the values at --angle and one row per step of 30 degrees
    coils        how far the torque of n coils behind a commutator strays from its mean
    reluctance   the two inductances, the largest torque and the curve against the angle

Validation performed by the script
    The voltage of the coil found by differentiating its flux linkage numerically equals K cos(theta) w. The
    electrical power e i equals the mechanical power T w at every angle. The mean of the commutated coil over a turn
    is the constant of the machine. The reluctance torque equals the numerical derivative of the co-energy.

Limits
    A calculation on ideal models with assumed parameters, not a measurement. The field of the single coil is
    uniform; in a real machine it is nearly radial under a pole, and the armature has many coils. No loss is modelled
    here: the powers are those on the two sides of the air gap.

Reproduce
    python labs/machines-and-drives/md_force_torque.py
    python labs/machines-and-drives/md_force_torque.py --current -16
"""
from __future__ import annotations

import argparse
import math

import drive_design as drive
import md_core as core
from md_core import q

MODEL = "aipe-academy-force-torque-and-back-emf-1"
ANGLES = tuple(range(0, 360, 30))        # degrees: the steps of the interactive figure
DEFAULT_ANGLE = 30.0
COIL_COUNTS = (1, 2, 4, 8, 16)
SAMPLES = 3600


def coil_constant(peak: float, angle_deg: float) -> float:
    """Torque per ampere and voltage per rad/s of one coil at an angle: one number."""
    value = peak * math.cos(math.radians(angle_deg))
    return 0.0 if abs(value) < 1e-12 * abs(peak) else value


def coil_row(peak: float, angle_deg: float, current: float, omega: float) -> dict:
    k = coil_constant(peak, angle_deg)
    linkage = lambda a: peak * math.sin(math.radians(a))
    step = 1e-4
    induced = (linkage(angle_deg + step) - linkage(angle_deg - step)) / math.radians(2.0 * step) * omega
    core.check(abs(induced - k * omega) < 1e-6 * max(peak * abs(omega), 1.0), "the induced voltage is the rate of change of the flux linkage")
    torque, emf = k * current, k * omega
    core.check(abs(torque * omega - emf * current) < 1e-9 * max(abs(emf * current), 1.0), "electrical and mechanical power of the coil are equal")
    sign = 1.0 if k >= 0.0 else -1.0     # the commutator reverses the connection where cos(theta) changes sign
    return {"angle": q(angle_deg, "deg"), "flux_linkage": q(linkage(angle_deg), "Wb"), "constant": q(k, "V s/rad"),
            "torque": q(torque, "N m"), "emf": q(emf, "V"),
            "commutated_torque": q(sign * torque, "N m"), "commutated_emf": q(sign * emf, "V"),
            "power": q(sign * torque * omega, "W")}


def coils_row(count: int) -> dict:
    """n coils spaced evenly over half a turn behind a commutator: the extremes of their sum against its mean."""
    values = [sum(abs(math.cos(math.pi * s / SAMPLES - math.pi * k / count)) for k in range(count)) for s in range(SAMPLES)]
    mean = sum(values) / len(values)
    core.check(abs(mean - count * 2.0 / math.pi) < 1e-4 * count, "the mean of a rectified cosine is 2/pi")
    return {"coils": count, "lowest_share_of_mean": q(min(values) / mean, "1"), "highest_share_of_mean": q(max(values) / mean, "1"),
            "ripple": q((max(values) - min(values)) / mean, "1")}


def inductance(theta_deg: float) -> float:
    return 0.5 * (drive.PM_LQ + drive.PM_LD) + 0.5 * (drive.PM_LQ - drive.PM_LD) * math.cos(2.0 * math.radians(theta_deg))


def reluctance_torque(theta_deg: float, current: float) -> float:
    """(1/2) i^2 dL/dtheta: negative for a positive angle, so it pulls the rotor back into line with the coil."""
    return -0.5 * current ** 2 * (drive.PM_LQ - drive.PM_LD) * math.sin(2.0 * math.radians(theta_deg))


def analyse(current: float = drive.DC_CURRENT, omega: float | None = None, angle: float = DEFAULT_ANGLE,
            reluctance_current: float | None = None) -> dict:
    rated = drive.dc_rated()
    omega = rated["omega"] if omega is None else omega
    reluctance_current = drive.pm_rated_current() if reluctance_current is None else reluctance_current
    core.finite("current", current)
    core.finite("speed", omega)
    core.within("angle", angle, 0.0, 360.0)
    core.positive("reluctance-current", reluctance_current)
    if current == 0.0 or omega == 0.0:
        raise ValueError("current and speed must not be zero: there would be no power to follow")
    k = drive.DC_CONSTANT
    torque, emf = k * current, k * omega
    electrical, mechanical = emf * current, torque * omega
    core.check(abs(electrical - mechanical) < 1e-9 * abs(electrical), "the two sides of the air gap carry the same power")
    peak = k * math.pi / 2.0
    rows = [coil_row(peak, a, current, omega) for a in ANGLES]
    mean = sum(abs(coil_constant(peak, 360.0 * s / SAMPLES)) for s in range(SAMPLES)) / SAMPLES
    core.check(abs(mean - k) < 1e-6 * k, "the commutated coil has the constant of the machine on average")
    here = coil_row(peak, angle, current, omega)
    curve = [{"angle": q(a, "deg"), "inductance": q(inductance(a), "H"), "torque": q(reluctance_torque(a, reluctance_current), "N m")}
             for a in range(0, 181, 5)]
    step = 1e-3
    for a in (20.0, 45.0, 110.0):
        slope = 0.5 * reluctance_current ** 2 * (inductance(a + step) - inductance(a - step)) / math.radians(2.0 * step)
        core.check(abs(slope - reluctance_torque(a, reluctance_current)) < 1e-6, "the reluctance torque is the derivative of the co-energy")
    return {
        "model": MODEL,
        "validation_status": "analytical-example; assumed design data, not a measurement",
        "inputs": {"current": q(current, "A"), "speed": q(omega, "rad/s"), "speed_rpm": q(drive.rpm(omega), "rpm"), "angle": q(angle, "deg"),
                   "reluctance_current": q(reluctance_current, "A")},
        "machine": {
            "constant": q(k, "V s/rad"), "torque": q(torque, "N m"), "emf": q(emf, "V"),
            "electrical_power": q(electrical, "W"), "mechanical_power": q(mechanical, "W"),
            "mode": "motor" if electrical > 0.0 else "generator",
            "terminal_voltage": q(emf + drive.DC_RESISTANCE * current, "V"),
            "note": "Motor convention: the current is counted into the terminal that the back-EMF makes positive. A positive "
                    "product of back-EMF and current is power that leaves the electrical side and arrives at the shaft.",
        },
        "coil": {
            "peak_constant": q(peak, "V s/rad"), "peak_flux_linkage": q(peak, "Wb"), "mean_share_of_peak": q(2.0 / math.pi, "1"),
            "peak_torque": q(peak * abs(current), "N m"), "peak_emf": q(peak * abs(omega), "V"),
            "mean_torque": q(k * abs(current), "N m"), "mean_emf": q(k * abs(omega), "V"),
            "at_the_angle": here, "against_angle": rows,
        },
        "coils": [coils_row(n) for n in COIL_COUNTS],
        "reluctance": {
            "smallest_inductance": q(drive.PM_LD, "H"), "largest_inductance": q(drive.PM_LQ, "H"), "current": q(reluctance_current, "A"),
            "peak_torque": q(0.5 * reluctance_current ** 2 * (drive.PM_LQ - drive.PM_LD), "N m"), "angle_of_peak": q(45.0, "deg"),
            "curve": curve,
        },
        "assumptions": [core.ASSUMED,
                        "One coil in a uniform field; its peak flux linkage is chosen so that, behind a commutator, it has the constant of the DC machine of the course drive on average.",
                        "The coil of the reluctance example has the two inductances of the permanent-magnet machine of the course drive as its extremes; no saturation.",
                        "No loss: the powers are those on the two sides of the air gap."],
        "limitations": core.LIMITATIONS + ["The field of a real machine is nearly radial under a pole, and its armature has many coils."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--current", type=float, default=drive.DC_CURRENT, help="armature current in A (default: %(default)s)")
    parser.add_argument("--speed", type=float, default=None, help="angular speed in rad/s (default: the rated speed of the DC machine)")
    parser.add_argument("--angle", type=float, default=DEFAULT_ANGLE, help="angle of the coil in degrees (default: %(default)s)")
    parser.add_argument("--reluctance-current", type=float, default=None, help="current of the reluctance example in A (default: the rated peak current of the PM machine)")
    args = parser.parse_args()
    return analyse(args.current, args.speed, args.angle, args.reluctance_current)


if __name__ == "__main__":
    core.run_cli(main)
