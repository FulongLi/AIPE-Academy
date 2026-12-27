"""Lab - The permanent-magnet machine: magnets, flux linkage and back-EMF, on the PM machine of the course drive.

Purpose
    The magnets of the rotor link each phase of the stator with a flux that swings as the rotor turns. The script
    computes what follows from that one number and the pole pairs: the back-EMF of the three phases at a speed, in
    the three ways it is quoted (peak per phase, RMS per phase, line-to-line RMS), the torque constant and the
    back-EMF constant with the power on the two sides of the air gap, the torque of a current on the q axis and what
    a part of it on the d axis adds, and how far the back-EMF stands from the voltage the inverter can give, at the
    given speed and at the twelve speeds of the interactive figure.

Inputs (SI units; the defaults are the course drive, labs/machines-and-drives/drive_design.py)
    --speed     speed in rpm (default: the rated 3000 rpm)
    --current   peak phase current in A (default: the rated 20 A; at most the current limit of the drive)
    --angle     angle in degrees by which the current is turned from the q axis towards the negative d axis, for the
                example of the reluctance torque (default 15; between -90 and 90)

Model (the conventions of the course drive)
    dq quantities are peak values with the amplitude-invariant scaling of the inverter lessons. The d axis lies on
    the flux of the magnets, the q axis a quarter of an electrical period ahead of it. Motor convention.
    flux linkage   of the magnets with phase a: psi cos(theta), theta the electrical angle of the d axis from the
                   axis of phase a; phases b and c follow a third of a period later each
    back-EMF       the rate of change of that flux linkage: -w psi sin(theta), with w = p times the mechanical
                   angular speed. Peak per phase w psi; RMS per phase w psi / sqrt(2); line-to-line RMS sqrt(3)
                   times that
    torque         T = 1.5 p (psi i_q + (L_d - L_q) i_d i_q); the first part is the torque of the magnets, the second
                   the reluctance torque
    inverter       the largest peak of the fundamental phase voltage in the linear range with a zero-sequence
                   signal: V_dc / sqrt(3)

Outputs (JSON)
    machine        pole pairs, flux linkage, the two inductances, the angle between the d and the q axis
    back_emf       at the speed: the angular speeds, the frequency, the back-EMF in its three forms
    constants      the back-EMF constant and the torque constant, per ampere peak and per ampere RMS; the power on
                   the two sides of the air gap
    d_axis         the torque of the same current on the q axis alone, turned towards the negative d axis and
                   turned towards the positive d axis: the part of the magnets, the reluctance part and their sum
    limits         the voltage the inverter can give, the back-EMF as a share of it, the voltage the machine needs
                   at this speed and current, and the speed at which the back-EMF alone reaches the limit
    waveforms      flux linkage and back-EMF of the three phases against the electrical angle
    against_speed  one row for each of the twelve speeds of the interactive figure

Validation performed by the script
    The back-EMF equals the numerical derivative of the flux linkage times the angular speed. The three back-EMFs
    add up to zero. The electrical power 1.5 e i_q equals the torque of the magnets times the mechanical angular
    speed. The parts of the torque add up to the torque of the design. At the speed where the back-EMF reaches the
    limit of the inverter, its line-to-line peak equals the DC-link voltage.

Limits
    A calculation on a model with assumed parameters, not a measurement. The flux linkage of the magnets is a pure
    sine of the angle and constant; the inductances are constant (no saturation); no iron loss. The voltage the
    machine needs is the steady-state value of the course drive, resistance included.

Reproduce
    python labs/machines-and-drives/md_pm_machine.py
    python labs/machines-and-drives/md_pm_machine.py --speed 6000
    python labs/machines-and-drives/md_pm_machine.py --angle 30
"""
from __future__ import annotations

import argparse
import math

import drive_design
import md_core as core
from md_core import q

drive = drive_design
MODEL = "aipe-academy-pm-machine-flux-and-back-emf-1"
SPEEDS = tuple(500.0 * k for k in range(1, 13))   # rpm: the steps of the interactive figure
DEFAULT_ANGLE = 15.0                              # degrees: how far the example turns the current from the q axis
PHASES = ("a", "b", "c")
PHASE_STEP = 120.0                                # electrical degrees between the phases
ANGLE_STEP = 5                                    # electrical degrees between the rows of the waveforms


def mechanical_omega(speed_rpm: float) -> float:
    return speed_rpm * math.pi / 30.0


def clean(value: float, scale: float = 1.0) -> float:
    """A value that is zero but for rounding is printed as zero (and never as -0.0)."""
    return 0.0 if abs(value) < 1e-12 * scale else value + 0.0


def linkage(theta_deg: float, phase: int = 0) -> float:
    """Flux linkage of the magnets with a phase at an electrical angle of the d axis from the axis of phase a."""
    return drive.PM_FLUX * math.cos(math.radians(theta_deg - phase * PHASE_STEP))


def back_emf(theta_deg: float, omega: float, phase: int = 0) -> float:
    """The voltage the magnets induce in a phase: the rate of change of its flux linkage."""
    return -omega * drive.PM_FLUX * math.sin(math.radians(theta_deg - phase * PHASE_STEP))


def emf_forms(omega: float) -> dict:
    """The back-EMF at an electrical angular frequency in the forms in which it is quoted."""
    peak = omega * drive.PM_FLUX
    return {"peak": peak, "rms": peak / math.sqrt(2.0), "line_rms": peak * math.sqrt(3.0) / math.sqrt(2.0), "line_peak": peak * math.sqrt(3.0)}


def torque_parts(current_peak: float, angle_deg: float) -> dict:
    """A current of a given peak turned by an angle from the q axis towards the negative d axis, and its torque."""
    i_d = clean(-current_peak * math.sin(math.radians(angle_deg)), current_peak)
    i_q = current_peak * math.cos(math.radians(angle_deg))
    magnets = 1.5 * drive.PM_POLE_PAIRS * drive.PM_FLUX * i_q
    reluctance = clean(1.5 * drive.PM_POLE_PAIRS * (drive.PM_LD - drive.PM_LQ) * i_d * i_q, 1.0)
    total = drive.pm_torque(i_d, i_q)
    core.check(abs(magnets + reluctance - total) < 1e-9 * max(abs(total), 1.0), "the two parts of the torque add up to the torque of the design")
    return {"angle": q(clean(angle_deg), "deg"), "i_d": q(i_d, "A"), "i_q": q(i_q, "A"), "magnet_torque": q(magnets, "N m"),
            "reluctance_torque": q(reluctance, "N m"), "torque": q(total, "N m")}


def speed_row(speed_rpm: float) -> dict:
    omega, limit = drive.pm_omega(speed_rpm), drive.phase_voltage_limit()
    emf = emf_forms(omega)
    return {"speed": q(speed_rpm, "rpm"), "frequency": q(omega / (2.0 * math.pi), "Hz"), "back_emf_peak": q(emf["peak"], "V"),
            "back_emf_line_rms": q(emf["line_rms"], "V"), "back_emf_line_peak": q(emf["line_peak"], "V"),
            "share_of_limit": q(emf["peak"] / limit, "1"), "margin": q(limit - emf["peak"], "V"), "within_the_limit": emf["peak"] <= limit}


def analyse(speed_rpm: float = drive.PM_SPEED, current_peak: float | None = None, angle: float = DEFAULT_ANGLE) -> dict:
    current_peak = drive.pm_rated_current() if current_peak is None else current_peak
    core.positive("speed", speed_rpm)
    core.positive("current", current_peak)
    core.within("angle", angle, -90.0, 90.0)
    if current_peak > drive.pm_current_limit() + 1e-9:
        raise ValueError(f"current must not exceed the current limit of the drive, {drive.pm_current_limit():.2f} A peak, got {current_peak!r}")
    p, psi = drive.PM_POLE_PAIRS, drive.PM_FLUX
    omega_m, omega = mechanical_omega(speed_rpm), drive.pm_omega(speed_rpm)
    core.check(abs(omega - p * omega_m) < 1e-9 * omega, "the electrical angular frequency is the pole pairs times the mechanical angular speed")
    emf, limit = emf_forms(omega), drive.phase_voltage_limit()

    # The back-EMF is the rate of change of the flux linkage, and the three of them add up to zero.
    step = 1e-4
    for theta in (0.0, 35.0, 90.0, 200.0):
        for phase in range(3):
            slope = (linkage(theta + step, phase) - linkage(theta - step, phase)) / math.radians(2.0 * step) * omega
            core.check(abs(slope - back_emf(theta, omega, phase)) < 1e-6 * emf["peak"], "the back-EMF is the rate of change of the flux linkage")
        core.check(abs(sum(back_emf(theta, omega, k) for k in range(3))) < 1e-9 * emf["peak"], "the three back-EMFs add up to zero")

    # One constant, counted for three phases in peak values.
    emf_constant, torque_constant = p * psi, 1.5 * p * psi
    on_q = torque_parts(current_peak, 0.0)
    electrical, mechanical = 1.5 * emf["peak"] * current_peak, on_q["torque"]["value"] * omega_m
    core.check(abs(electrical - mechanical) < 1e-9 * electrical, "the two sides of the air gap carry the same power")
    core.check(abs(on_q["torque"]["value"] - torque_constant * current_peak) < 1e-9 * current_peak, "the torque of a q-axis current is the constant times the current")

    # Against the inverter.
    limit_speed = drive.rpm(limit / psi / p)
    at_limit = emf_forms(drive.pm_omega(limit_speed))
    core.check(abs(at_limit["peak"] - limit) < 1e-9 * limit, "at the limit speed the back-EMF is the voltage limit")
    core.check(abs(at_limit["line_peak"] - drive.INVERTER.v_dc) < 1e-9 * drive.INVERTER.v_dc, "at the limit speed the line-to-line peak of the back-EMF is the DC-link voltage")
    needed = drive.pm_voltage(0.0, current_peak, omega)

    waveforms = [{"angle": q(float(a), "deg"),
                  "flux_linkage": {name: q(clean(linkage(a, k), psi), "Wb") for k, name in enumerate(PHASES)},
                  "back_emf": {name: q(clean(back_emf(a, omega, k), emf["peak"]), "V") for k, name in enumerate(PHASES)}}
                 for a in range(0, 361, ANGLE_STEP)]
    return {
        "model": MODEL,
        "validation_status": "analytical-example; assumed design data, not a measurement",
        "inputs": {"speed": q(speed_rpm, "rpm"), "current_peak": q(current_peak, "A"), "angle": q(angle, "deg")},
        "machine": {
            "rotor": "buried (interior) magnets: the d-axis inductance is the smaller one",
            "pole_pairs": p, "poles": 2 * p, "flux_linkage": q(psi, "Wb"), "ld": q(drive.PM_LD, "H"), "lq": q(drive.PM_LQ, "H"),
            "electrical_angle_between_d_and_q": q(90.0, "deg"), "mechanical_angle_between_d_and_q": q(90.0 / p, "deg"),
            "mechanical_angle_of_a_pole_pair": q(360.0 / p, "deg"),
        },
        "back_emf": {
            "mechanical_omega": q(omega_m, "rad/s"), "electrical_omega": q(omega, "rad/s"), "frequency": q(omega / (2.0 * math.pi), "Hz"),
            "peak": q(emf["peak"], "V"), "rms": q(emf["rms"], "V"), "line_rms": q(emf["line_rms"], "V"), "line_peak": q(emf["line_peak"], "V"),
            "note": "Peak per phase w psi; RMS per phase is the peak over sqrt(2); line-to-line RMS is sqrt(3) times the RMS per phase.",
        },
        "constants": {
            "back_emf_constant": q(emf_constant, "V s/rad"), "torque_constant": q(torque_constant, "N m/A"),
            "torque_constant_per_ampere_rms": q(torque_constant * math.sqrt(2.0), "N m/A"),
            "current_peak": q(current_peak, "A"), "current_rms": q(current_peak / math.sqrt(2.0), "A"), "torque": on_q["torque"],
            "electrical_power": q(electrical, "W"), "mechanical_power": q(mechanical, "W"),
            "note": "The back-EMF constant is peak volts per phase for each rad/s of the shaft. Three phases with peak values carry "
                    "1.5 e i, so the torque per ampere of peak q-axis current is 1.5 times it. Both powers are those of the air gap.",
        },
        "d_axis": {
            "on_the_q_axis": on_q, "towards_negative_d": torque_parts(current_peak, angle), "towards_positive_d": torque_parts(current_peak, -angle),
            "note": "The same peak current in three directions. With L_d below L_q a negative d-axis current adds reluctance torque and a positive one takes it away.",
        },
        "limits": {
            "dc_link_voltage": q(drive.INVERTER.v_dc, "V"), "voltage_limit": q(limit, "V"),
            "back_emf_share_of_limit": q(emf["peak"] / limit, "1"), "voltage_needed": q(needed, "V"), "voltage_needed_share_of_limit": q(needed / limit, "1"),
            "back_emf_reaches_limit_at": q(limit_speed, "rpm"),
            "note": "The voltage needed is the back-EMF together with the drops across the resistance and the two inductances at this current, "
                    "in steady state. Above the speed at which the back-EMF alone reaches the limit, its line-to-line peak exceeds the DC-link voltage.",
        },
        "waveforms": waveforms,
        "against_speed": [speed_row(speed) for speed in SPEEDS],
        "assumptions": [core.ASSUMED,
                        "The flux linkage of the magnets with a phase is a pure sine of the electrical angle, and constant: no harmonics, no temperature.",
                        "Constant inductances (no saturation) and no iron loss; the powers are those on the two sides of the air gap.",
                        "The voltage limit is the end of the linear range of the inverter with a zero-sequence signal, V_dc / sqrt(3), with no drop in the inverter."],
        "limitations": core.LIMITATIONS + ["The angle of the d-axis example is a choice of presentation; the lab does not look for the best angle."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--speed", type=float, default=drive.PM_SPEED, help="speed in rpm (default: %(default)s)")
    parser.add_argument("--current", type=float, default=None, help="peak phase current in A (default: the rated peak current of the PM machine)")
    parser.add_argument("--angle", type=float, default=DEFAULT_ANGLE, help="angle of the current from the q axis towards the negative d axis, in degrees (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.speed, args.current, args.angle)


if __name__ == "__main__":
    core.run_cli(main)
