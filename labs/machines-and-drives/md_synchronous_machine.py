"""Lab - The synchronous machine: where its EMF and its reactances come from, and its two torques against the load angle.

Purpose
    A synchronous machine is a rotor with a field of its own inside the turning field of a stator. The script takes
    the permanent-magnet machine of the course drive and reads it as a synchronous machine at its rated speed: the
    EMF that the turning rotor induces in the stator winding, the reactance of the stator's own field along each of
    the two axes of the rotor, and, with a terminal voltage of fixed size, the torque of the excitation, the
    reluctance torque and their sum against the load angle. It finds the angle of the largest torque and the current
    that point would take, repeats the calculation with the two reactances exchanged (a wound rotor with salient
    poles), and works the rated point of the design with the resistance of the winding, to show how far the angle
    curves, which neglect it, are off.

Inputs (the defaults are the course drive, labs/machines-and-drives/drive_design.py)
    --load-angle   load angle in electrical degrees at which one point is printed, from -180 to 180
                   (default: the step of the interactive figure at which the sum of the two torques is largest)
    --voltage      peak phase voltage at the terminals in volts, at most what the inverter can give
                   (default: the rated voltage of the design)

Model (the dq equations of the design in steady state; peak phase quantities, motor convention, d axis on the rotor flux)
    EMF          E = w psi on the q axis, with w the electrical angular frequency and psi the flux linkage of the magnets
    reactances   X_d = w L_d, X_q = w L_q
    voltages     v_d = R i_d - X_q i_q,  v_q = R i_q + X_d i_d + E
    load angle   delta: the angle by which the terminal voltage leads the EMF, so v_d = -V sin(delta), v_q = V cos(delta).
                 Positive in a motor. The network model of the generator counts the same angle from the voltage to
                 the EMF, positive in a generator.
    currents     without resistance: i_q = V sin(delta) / X_q,  i_d = (V cos(delta) - E) / X_d
    torque       T = 1.5 p (psi i_q + (L_d - L_q) i_d i_q) with p pole pairs; with those currents
                 T = (3 p / (2 w)) [ (E V / X_d) sin(delta) + (V^2 / 2) (1 / X_q - 1 / X_d) sin(2 delta) ]:
                 the torque of the excitation and the reluctance torque
    peak         dT/d(delta) = 0: with T = A sin(delta) + B sin(2 delta), cos(delta) = (-A + sqrt(A^2 + 32 B^2)) / (8 B)
    out of step  two fields of fixed size at an angle theta pull with sin(theta); out of step theta runs on, and the
                 mean over a turn is zero

Outputs (JSON)
    emf, reactances, torque_terms, peak, at_load_angle
    within_current_limit   the load angle up to which the current stays within the limit of the drive
    against_load_angle     one row per step of the load angle (the interactive figure)
    exchanged              the same machine with X_d and X_q exchanged
    rated_point            the rated point of the design, with the resistance: voltages, flux linkages, power factor,
                           and the formula of the angle curves at its load angle
    out_of_step            the torque of a rotor that is not in step, over one turn of the angle between the fields

Validation performed by the script
    At every load angle tried the two terms of the formula add up to the torque of the course drive
    (drive_design.pm_torque) at the currents solved from the voltages, those currents give back the terminal voltage,
    and the electrical power equals torque times speed. No angle tried gives more torque than the peak. With the
    resistance, the voltage and the load angle of the rated point give back the currents of the design.

Limits
    A calculation on a model with constant, assumed parameters, not a measurement: no saturation, no iron loss,
    steady state. The angle curves neglect the resistance of the winding and hold the terminal voltage at one size;
    they say nothing about the current the inverter allows, which the script prints beside them.

Reproduce
    python labs/machines-and-drives/md_synchronous_machine.py
    python labs/machines-and-drives/md_synchronous_machine.py --load-angle 90
    python labs/machines-and-drives/md_synchronous_machine.py --voltage 205
"""
from __future__ import annotations

import argparse
import math

import drive_design
import md_core as core
from md_core import q

drive = drive_design

MODEL = "aipe-academy-synchronous-machine-field-and-reluctance-torque-1"
STEP = 15.0                                              # degrees between the steps of the interactive figure
STEPS = tuple(STEP * k for k in range(12))               # 0 to 165 degrees
DEFAULT_ANGLE = 105.0                                    # the step at which the sum of the two torques is largest (a test holds it so)
RATED_VOLTAGE = drive.pm_rated()["voltage_rated"]        # V peak per phase, the terminal voltage of the angle curves


def reactances(omega: float, exchanged: bool = False) -> tuple[float, float]:
    """X_d and X_q at an electrical angular frequency; `exchanged` gives the d axis the larger one."""
    x_d, x_q = omega * drive.PM_LD, omega * drive.PM_LQ
    return (x_q, x_d) if exchanged else (x_d, x_q)


def currents(angle_deg: float, voltage: float, omega: float, resistance: float = 0.0, exchanged: bool = False) -> tuple[float, float]:
    """i_d and i_q (peak) from the two voltage equations at a load angle, with or without the resistance of the winding."""
    x_d, x_q = reactances(omega, exchanged)
    delta = math.radians(angle_deg)
    v_d, v_q = -voltage * math.sin(delta), voltage * math.cos(delta)
    emf = omega * drive.PM_FLUX
    # v_d = R i_d - X_q i_q ;  v_q - E = X_d i_d + R i_q
    determinant = resistance ** 2 + x_d * x_q
    return (resistance * v_d + x_q * (v_q - emf)) / determinant + 0.0, (resistance * (v_q - emf) - x_d * v_d) / determinant + 0.0


def amplitudes(voltage: float, omega: float, exchanged: bool = False) -> tuple[float, float]:
    """The peak of the torque of the excitation and the amplitude of the reluctance torque, with its sign."""
    x_d, x_q = reactances(omega, exchanged)
    scale = 3.0 * drive.PM_POLE_PAIRS / (2.0 * omega)
    return scale * omega * drive.PM_FLUX * voltage / x_d, scale * voltage ** 2 / 2.0 * (1.0 / x_q - 1.0 / x_d)


def torques(angle_deg: float, voltage: float, omega: float, exchanged: bool = False) -> tuple[float, float]:
    """The torque of the excitation and the reluctance torque at a load angle, by the formula without resistance."""
    a, b = amplitudes(voltage, omega, exchanged)
    delta = math.radians(angle_deg)
    excitation, reluctance = a * math.sin(delta), b * math.sin(2.0 * delta)
    return (excitation if abs(excitation) > 1e-12 * a else 0.0), (reluctance if abs(reluctance) > 1e-12 * a else 0.0)


def peak_angle(voltage: float, omega: float, exchanged: bool = False) -> float:
    """The load angle in degrees between 0 and 180 at which the sum of the two torques is largest."""
    a, b = amplitudes(voltage, omega, exchanged)
    if abs(b) < 1e-12 * a:
        return 90.0
    return math.degrees(math.acos((-a + math.sqrt(a ** 2 + 32.0 * b ** 2)) / (8.0 * b)))


def model_torque(i_d: float, i_q: float, exchanged: bool = False) -> float:
    """The torque of the dq model; with the inductances of the design it is drive_design.pm_torque."""
    if not exchanged:
        return drive.pm_torque(i_d, i_q)
    return 1.5 * drive.PM_POLE_PAIRS * (drive.PM_FLUX * i_q + (drive.PM_LQ - drive.PM_LD) * i_d * i_q)


def point(angle_deg: float, voltage: float, omega: float, exchanged: bool = False) -> dict:
    """One point of the angle curves: the two torques, the currents, the power and the power factor (no resistance)."""
    excitation, reluctance = torques(angle_deg, voltage, omega, exchanged)
    i_d, i_q = currents(angle_deg, voltage, omega, exchanged=exchanged)
    delta = math.radians(angle_deg)
    v_d, v_q = -voltage * math.sin(delta), voltage * math.cos(delta)
    current = math.hypot(i_d, i_q)
    power, reactive = 1.5 * (v_d * i_d + v_q * i_q), 1.5 * (v_q * i_d - v_d * i_q)
    return {"load_angle": q(angle_deg + 0.0, "deg"), "excitation_torque": q(excitation, "N m"), "reluctance_torque": q(reluctance, "N m"),
            "torque": q(excitation + reluctance + 0.0, "N m"), "i_d": q(i_d, "A"), "i_q": q(i_q, "A"), "current_peak": q(current, "A"),
            "current_over_limit": q(current / drive.pm_current_limit(), "1"), "power": q(power + 0.0, "W"), "reactive_power": q(reactive + 0.0, "var"),
            "power_factor": q(power / (1.5 * voltage * current) + 0.0 if current > 1e-12 else 1.0, "1")}


def verify(angle_deg: float, voltage: float, omega: float, exchanged: bool = False) -> None:
    """The formula against the dq model of the course drive at one load angle."""
    excitation, reluctance = torques(angle_deg, voltage, omega, exchanged)
    i_d, i_q = currents(angle_deg, voltage, omega, exchanged=exchanged)
    x_d, x_q = reactances(omega, exchanged)
    scale = amplitudes(voltage, omega, exchanged)[0]
    core.check(abs(excitation + reluctance - model_torque(i_d, i_q, exchanged)) < 1e-9 * scale, "the two terms add up to the torque of the dq model")
    core.check(abs(math.hypot(-x_q * i_q, x_d * i_d + omega * drive.PM_FLUX) - voltage) < 1e-9 * voltage, "the currents give back the terminal voltage")
    delta = math.radians(angle_deg)
    power = 1.5 * (-voltage * math.sin(delta) * i_d + voltage * math.cos(delta) * i_q)
    core.check(abs(power - (excitation + reluctance) * omega / drive.PM_POLE_PAIRS) < 1e-9 * scale * omega, "the electrical power is torque times speed")
    if not exchanged:
        core.check(abs(drive.pm_voltage(i_d, i_q, omega) - math.hypot(drive.PM_RS * i_d - x_q * i_q, drive.PM_RS * i_q + x_d * i_d + omega * drive.PM_FLUX))
                   < 1e-9 * voltage, "the voltage equations are those of the course drive")


def limit_angle(voltage: float, omega: float) -> float:
    """The load angle between 0 and 90 degrees at which the current reaches the limit of the drive (no resistance)."""
    low, high = 0.0, 90.0
    for _ in range(100):
        middle = 0.5 * (low + high)
        low, high = (middle, high) if math.hypot(*currents(middle, voltage, omega)) < drive.pm_current_limit() else (low, middle)
    return 0.5 * (low + high)


def top(voltage: float, omega: float, exchanged: bool = False) -> dict:
    angle = peak_angle(voltage, omega, exchanged)
    at = point(angle, voltage, omega, exchanged)
    for k in range(1801):
        core.check(sum(torques(k / 10.0, voltage, omega, exchanged)) <= at["torque"]["value"] * (1.0 + 1e-12), "no load angle gives more than the peak")
    return at


def analyse(load_angle: float = DEFAULT_ANGLE, voltage: float = RATED_VOLTAGE) -> dict:
    core.within("load-angle", load_angle, -180.0, 180.0)
    core.positive("voltage", voltage)
    if voltage > drive.phase_voltage_limit():
        raise ValueError(f"voltage must be at most the {drive.phase_voltage_limit():.1f} V peak per phase of the inverter, got {voltage!r}")
    rated = drive.pm_rated()
    omega, emf = drive.pm_omega(), rated["back_emf_peak"]
    x_d, x_q = reactances(omega)
    a, b = amplitudes(voltage, omega)
    core.check(abs(emf - omega * drive.PM_FLUX) < 1e-12 * emf, "the EMF is that of the course drive")
    core.check(abs(x_d - rated["x_d"]) < 1e-12 and abs(x_q - rated["x_q"]) < 1e-12, "the reactances are those of the course drive")
    core.check(b < 0.0 < a, "with the smaller reactance on the d axis the reluctance term is negative")

    for angle in tuple(k * 2.5 for k in range(-72, 73)) + (load_angle,):
        verify(angle, voltage, omega)
        verify(angle, voltage, omega, exchanged=True)
    rows = [point(angle, voltage, omega) for angle in STEPS]
    peak, other = top(voltage, omega), top(voltage, omega, exchanged=True)
    core.check(peak["load_angle"]["value"] > 90.0 > other["load_angle"]["value"], "the peak lies beyond 90 degrees, and before it with the reactances exchanged")
    a_x, b_x = amplitudes(voltage, omega, exchanged=True)
    # Up to which load angle the current stays within the limit of the drive (at the rated voltage it does at zero and not at 90 degrees).
    note = "the load angle at which the current of the angle curves reaches the limit of the drive"
    if math.hypot(*currents(0.0, voltage, omega)) < drive.pm_current_limit() < math.hypot(*currents(90.0, voltage, omega)):
        allowed = dict(point(limit_angle(voltage, omega), voltage, omega), note=note)
        core.check(abs(allowed["current_over_limit"]["value"] - 1.0) < 1e-9, "the current at that load angle is the limit of the drive")
        core.check(all((row["current_over_limit"]["value"] <= 1.0) == (row["load_angle"]["value"] <= allowed["load_angle"]["value"]) for row in rows[:7]),
                   "the steps within the current limit are those up to that load angle")
    else:
        allowed = {"note": note + "; at this voltage there is none between a load angle of zero, where the current is "
                           f"{math.hypot(*currents(0.0, voltage, omega)):.1f} A, and 90 degrees"}

    # The rated point of the design, with the resistance of the winding: no d-axis current, the rated torque.
    i_q = rated["current_peak"]
    v_d, v_q = rated["v_d"], rated["v_q"]
    rated_angle = math.degrees(math.atan2(-v_d, v_q))
    back_d, back_q = currents(rated_angle, rated["voltage_rated"], omega, drive.PM_RS)
    core.check(abs(back_d) < 1e-9 and abs(back_q - i_q) < 1e-9, "voltage and load angle of the rated point give back its currents")
    core.check(abs(drive.pm_voltage(0.0, i_q, omega) - rated["voltage_rated"]) < 1e-9, "the voltage of the rated point is that of the course drive")
    power, reactive = 1.5 * v_q * i_q, -1.5 * v_d * i_q
    apparent = 1.5 * rated["voltage_rated"] * i_q
    lossless = point(rated_angle, rated["voltage_rated"], omega)
    core.check(abs(power - drive.pm_torque(0.0, i_q) * omega / drive.PM_POLE_PAIRS - rated["copper_loss"]) < 1e-6,
               "the power at the terminals is the power of the air gap and the copper loss")

    # A rotor that is not in step: the angle between two fields of fixed size runs through a whole turn.
    samples = 360
    mean = sum(math.sin(2.0 * math.pi * (k + 0.5) / samples) for k in range(samples)) / samples
    core.check(abs(mean) < 1e-12, "out of step the torque averages to zero")

    return {
        "model": MODEL,
        "validation_status": "analytical-example; assumed design data, not a measurement",
        "inputs": {"pole_pairs": drive.PM_POLE_PAIRS, "poles": 2 * drive.PM_POLE_PAIRS, "flux_linkage": q(drive.PM_FLUX, "Wb"),
                   "ld": q(drive.PM_LD, "H"), "lq": q(drive.PM_LQ, "H"), "resistance": q(drive.PM_RS, "Ohm"), "speed": q(drive.PM_SPEED, "rpm"),
                   "frequency": q(rated["frequency"], "Hz"), "omega_electrical": q(omega, "rad/s"), "voltage": q(voltage, "V"),
                   "rated_voltage": q(rated["voltage_rated"], "V"), "load_angle": q(load_angle, "deg"),
                   "current_limit_peak": q(drive.pm_current_limit(), "A"), "rated_torque": q(drive.PM_TORQUE, "N m")},
        "emf": {"note": "peak per phase: the voltage the turning field of the rotor induces in a stator winding",
                "peak": q(emf, "V"), "over_voltage": q(emf / voltage, "1")},
        "reactances": {"note": "the stator's own field seen as a reactance, along the axis of the rotor field (d) and across it (q)",
                       "x_d": q(x_d, "Ohm"), "x_q": q(x_q, "Ohm"), "ratio_q_over_d": q(x_q / x_d, "1")},
        "torque_terms": {"note": "T = excitation_peak sin(delta) + reluctance_amplitude sin(2 delta); no resistance",
                         "excitation_peak": q(a, "N m"), "reluctance_amplitude": q(b, "N m"),
                         "torque_at_90_degrees": q(sum(torques(90.0, voltage, omega)), "N m")},
        "peak": dict(peak, gain_over_90_degrees=q(peak["torque"]["value"] - a, "N m"), torque_over_rated=q(peak["torque"]["value"] / drive.PM_TORQUE, "1")),
        "within_current_limit": allowed,
        "at_load_angle": point(load_angle, voltage, omega),
        "against_load_angle": rows,
        "exchanged": {"note": "the same EMF and voltage with the two reactances exchanged, as on a wound rotor with salient poles: the d axis has the larger one",
                      "x_d": q(x_q, "Ohm"), "x_q": q(x_d, "Ohm"), "excitation_peak": q(a_x, "N m"), "reluctance_amplitude": q(b_x, "N m"),
                      "peak": other},
        "rated_point": {
            "note": "the rated point of the design with the resistance of the winding: the whole current on the q axis",
            "i_d": q(0.0, "A"), "i_q": q(i_q, "A"), "current_rms": q(rated["current_rms"], "A"), "v_d": q(v_d, "V"), "v_q": q(v_q, "V"),
            "voltage": q(rated["voltage_rated"], "V"), "load_angle": q(rated_angle, "deg"), "torque": q(drive.pm_torque(0.0, i_q), "N m"),
            "reactance_drop": q(x_q * i_q, "V"), "resistance_drop": q(drive.PM_RS * i_q, "V"),
            "flux_linkage_rotor": q(drive.PM_FLUX, "Wb"), "flux_linkage_stator_current": q(drive.PM_LQ * i_q, "Wb"),
            "flux_linkage_total": q(math.hypot(drive.PM_FLUX, drive.PM_LQ * i_q), "Wb"),
            "flux_angle": q(math.degrees(math.atan2(drive.PM_LQ * i_q, drive.PM_FLUX)), "deg"),
            "angle_of_stator_field_ahead_of_rotor": q(math.degrees(math.atan2(i_q, 0.0)), "deg"),
            "power": q(power, "W"), "reactive_power": q(reactive, "var"), "apparent_power": q(apparent, "VA"),
            "power_factor": q(power / apparent, "1"), "power_factor_is": "lagging: the machine takes reactive power from its supply",
            "without_resistance": {"note": "the formula of the angle curves at this load angle and this voltage",
                                   "torque": lossless["torque"], "i_d": lossless["i_d"], "i_q": lossless["i_q"],
                                   "torque_error": q(lossless["torque"]["value"] / drive.pm_torque(0.0, i_q) - 1.0, "1")},
        },
        "out_of_step": {"note": "two fields of fixed size, the rotor at standstill on a supply of fixed frequency",
                        "frequency": q(rated["frequency"], "Hz"), "period": q(1.0 / rated["frequency"], "s"),
                        "half_period": q(0.5 / rated["frequency"], "s"),
                        "mean_torque_over_peak": q(mean + 0.0, "1")},
        "assumptions": [core.ASSUMED,
                        "dq quantities are peak phase values in the motor convention, with the d axis on the flux of the rotor; angles are electrical.",
                        "The load angle is the angle by which the terminal voltage leads the EMF: positive in a motor, negative in a generator.",
                        "The angle curves hold the terminal voltage at one size and neglect the resistance of the winding; the rated point is worked with it.",
                        "Torques are air-gap torques; there is no iron loss and no friction in the model."],
        "limitations": core.LIMITATIONS + ["Constant inductances and flux linkage in steady state: no saturation, which changes both reactances of a real machine.",
                                           "The angle curves do not know the current limit of the drive: most of their range lies beyond it."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--load-angle", type=float, default=DEFAULT_ANGLE, help="load angle in electrical degrees (default: %(default)s)")
    parser.add_argument("--voltage", type=float, default=RATED_VOLTAGE, help="peak phase voltage in volts (default: the rated voltage of the design, %(default).1f)")
    args = parser.parse_args()
    return analyse(args.load_angle, args.voltage)


if __name__ == "__main__":
    core.run_cli(main)
