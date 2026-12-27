"""Lab - The induction machine: its torque-speed curve, its start and the two tests that give its parameters.

Purpose
    Seen from the rotor, the supply, the stator winding and the magnetising branch of an induction machine are one
    voltage source behind one impedance: a Thevenin equivalent. With it the torque is a short formula in the slip.
    The script takes the induction machine of the course drive and computes the curve from a slip of 2 (driven
    backwards against the field) through standstill and synchronous speed to a slip of -1 (driven above synchronous
    speed), the breakdown torque and its slip, the current and the torque of a direct start and of a start at a
    reduced voltage, and what a larger rotor resistance does to all of them. It then works the two tests in both
    directions: what the no-load test and the locked-rotor test read on this circuit, and the parameters found again
    from those readings with the usual approximations, beside the parameters of the design.

Inputs (the defaults are the course drive, labs/machines-and-drives/drive_design.py)
    --rotor-resistance   rotor resistance referred to the stator, in ohms (default: that of the design)
    --voltage            line-to-line voltage of the start and of the curve, in volts, at most the rated voltage
                         (default: the rated voltage)

Model
    circuit      one phase of the star equivalent, rotor referred to the stator: R_s + jX_ls, then jX_m across, then
                 jX_lr' + R_r'/s. The core loss is a resistance across the terminals; it draws current from the
                 supply and has no part in the torque.
    Thevenin     V_th = V jX_m / (R_s + j(X_ls + X_m)),  Z_th = R_th + jX_th = (R_s + jX_ls) in parallel with jX_m
    torque       T = 3 V_th^2 (R_r'/s) / (w_s ((R_th + R_r'/s)^2 + (X_th + X_lr')^2)): the air-gap torque, with
                 w_s the synchronous speed in rad/s. Negative slip: a generator. Slip above 1: a brake.
    breakdown    largest where R_r'/s = sqrt(R_th^2 + (X_th + X_lr')^2); the torque there holds no R_r'
    start        slip 1: R_r'/s has shrunk from its value at the rated slip to R_r' itself, and the loop
                 R_th + R_r' + j(X_th + X_lr') is mainly leakage reactance. Current and torque at another voltage: the
                 circuit is linear, so the current follows the voltage and the torque its square. The machine of the
                 course is star-connected: the reduced voltage is one a starting autotransformer would give, and the
                 current falls by 1 / sqrt(3). Only a machine built for delta and started in star sees a third of
                 the line current, because in delta the line current is sqrt(3) times the winding current.
    no-load      rated voltage, the shaft uncoupled: the slip at which the air-gap power covers friction and windage
    locked       slip 1 at the voltage that drives the rated current
    recovery     locked rotor: R = P / (3 I^2), X = sqrt((V / (sqrt(3) I))^2 - R^2); R_r' = R - R_s with R_s from a
                 measurement with direct current; X split equally between stator and rotor (an assumption of the
                 method). No load: the rotor branch is treated as open; X_0 = sqrt((V / (sqrt(3) I))^2 -
                 (P / (3 I^2))^2) = X_ls + X_m, and X_m = X_0 less the stator leakage the other test gave. P less the
                 copper loss of the stator is the core loss with friction and windage. The friction and windage are
                 taken as known (the value of the design): separating them from the core loss needs a second
                 measurement, such as the no-load test repeated at several voltages, which this script does not do.
                 The core loss that is left gives R_c = V^2 / P_core.

Outputs (JSON)
    thevenin, rated, breakdown, starting, reduced_voltage_start, regions
    against_rotor_resistance     one row per step of the rotor resistance (the interactive figure)
    no_load_test, locked_rotor_test, recovered

Validation performed by the script
    With the rotor resistance of the design the torque and the stator current equal those of the course drive
    (drive_design.im_point) at every slip tried, and the breakdown torque and slip equal drive_design.im_breakdown.
    The torque of the Thevenin formula equals the torque of the circuit solved as a whole. No slip tried gives more
    torque than the breakdown torque. The breakdown torque is the same for every rotor resistance and its slip is
    proportional to it.

Limits
    A calculation on a linear circuit with constant, assumed parameters, not a measurement. No saturation of the
    leakage paths at the large starting current and no skin effect in the rotor bars, both of which change the
    start of a real machine; steady state at every slip.

Reproduce
    python labs/machines-and-drives/md_induction_torque.py
    python labs/machines-and-drives/md_induction_torque.py --rotor-resistance 1
    python labs/machines-and-drives/md_induction_torque.py --voltage 200
"""
from __future__ import annotations

import argparse
import math

import drive_design
import md_core as core
from md_core import q

drive = drive_design

MODEL = "aipe-academy-induction-machine-torque-speed-and-starting-1"
STEPS = 8                                                            # steps of the interactive figure
ROTOR_RESISTANCES = tuple(drive.IM_RR * k / 2.0 for k in range(1, STEPS + 1))   # half the design value to four times it
CHECK_SLIPS = (0.001, 0.005, 0.01, 0.02, 0.03, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5, 0.7, 0.9, 1.0)


def thevenin(voltage: float = drive.IM_VOLTAGE, frequency: float = drive.IM_FREQUENCY) -> tuple[complex, complex]:
    """Source voltage (per phase, RMS, with its angle) and impedance of the stator and the magnetising branch seen by the rotor."""
    w = 2.0 * math.pi * frequency
    stator, magnetising = complex(drive.IM_RS, w * drive.IM_LLS), complex(0.0, w * drive.IM_LM)
    return voltage / math.sqrt(3.0) * magnetising / (stator + magnetising), stator * magnetising / (stator + magnetising)


def torque(slip: float, rotor_resistance: float = drive.IM_RR, voltage: float = drive.IM_VOLTAGE, frequency: float = drive.IM_FREQUENCY) -> float:
    """Air-gap torque at any slip but zero, from the Thevenin equivalent."""
    v_th, z_th = thevenin(voltage, frequency)
    reactance = z_th.imag + 2.0 * math.pi * frequency * drive.IM_LLR
    return 3.0 * abs(v_th) ** 2 * (rotor_resistance / slip) / (drive.im_synchronous_speed(frequency) * ((z_th.real + rotor_resistance / slip) ** 2 + reactance ** 2))


def point(slip: float, rotor_resistance: float = drive.IM_RR, voltage: float = drive.IM_VOLTAGE, frequency: float = drive.IM_FREQUENCY) -> dict:
    """One steady point of the whole circuit at any slip but zero: the stator current with the core-loss current, the torque, the power."""
    w = 2.0 * math.pi * frequency
    v_phase = voltage / math.sqrt(3.0)
    stator, magnetising = complex(drive.IM_RS, w * drive.IM_LLS), complex(0.0, w * drive.IM_LM)
    rotor = complex(rotor_resistance / slip, w * drive.IM_LLR)
    i_winding = v_phase / (stator + rotor * magnetising / (rotor + magnetising))
    i_rotor = (v_phase - i_winding * stator) / rotor
    i_stator = i_winding + v_phase / drive.IM_CORE_RESISTANCE
    air_gap = 3.0 * abs(i_rotor) ** 2 * rotor_resistance / slip
    power = 3.0 * (v_phase * i_stator.conjugate()).real
    return {"slip": slip, "speed": drive.im_synchronous_speed(frequency) * (1.0 - slip), "stator_current": abs(i_stator),
            "winding_current": abs(i_winding), "rotor_current": abs(i_rotor), "air_gap_power": air_gap,
            "torque": air_gap / drive.im_synchronous_speed(frequency), "input_power": power,
            "power_factor": power / (3.0 * v_phase * abs(i_stator)), "shaft_power": air_gap * (1.0 - slip) - drive.IM_FRICTION_LOSS}


def breakdown(rotor_resistance: float = drive.IM_RR, voltage: float = drive.IM_VOLTAGE, frequency: float = drive.IM_FREQUENCY) -> dict:
    """The largest torque as a motor and as a generator, and the slips at which they occur."""
    v_th, z_th = thevenin(voltage, frequency)
    reach = math.hypot(z_th.real, z_th.imag + 2.0 * math.pi * frequency * drive.IM_LLR)
    scale = 3.0 * abs(v_th) ** 2 / (2.0 * drive.im_synchronous_speed(frequency))
    return {"slip": rotor_resistance / reach, "torque": scale / (reach + z_th.real),
            "generator_slip": -rotor_resistance / reach, "generator_torque": -scale / (reach - z_th.real), "reach": reach}


def rpm_of(slip: float, frequency: float = drive.IM_FREQUENCY) -> float:
    return drive.rpm(drive.im_synchronous_speed(frequency) * (1.0 - slip)) + 0.0


def no_load_slip() -> float:
    """The slip of the uncoupled machine at rated voltage: the air-gap power covers friction and windage."""
    low, high = 1e-7, drive.im_rated()["slip"]
    for _ in range(100):
        middle = 0.5 * (low + high)
        low, high = (middle, high) if point(middle)["shaft_power"] < 0.0 else (low, middle)
    return 0.5 * (low + high)


def from_locked_rotor(voltage: float, current: float, power: float, stator_resistance: float) -> dict:
    """R_r' and the two leakage reactances from the three readings and the stator resistance measured with direct current."""
    resistance = power / (3.0 * current ** 2)
    reactance = math.sqrt((voltage / (math.sqrt(3.0) * current)) ** 2 - resistance ** 2)
    return {"resistance": resistance, "reactance": reactance, "rotor_resistance": resistance - stator_resistance, "leakage_reactance": reactance / 2.0}


def from_no_load(voltage: float, current: float, power: float, stator_resistance: float, stator_leakage_reactance: float, friction_loss: float) -> dict:
    """X_m, the loss that does not depend on the load and, with the friction and windage taken as known, R_c: from
    the three readings and what the other test gave. The rotor branch is treated as open."""
    resistance = power / (3.0 * current ** 2)
    reactance = math.sqrt((voltage / (math.sqrt(3.0) * current)) ** 2 - resistance ** 2)
    constant = power - 3.0 * current ** 2 * stator_resistance
    return {"reactance": reactance, "magnetising_reactance": reactance - stator_leakage_reactance,
            "constant_loss": constant, "core_loss": constant - friction_loss, "core_resistance": voltage ** 2 / (constant - friction_loss)}


def readings(at: dict, voltage: float) -> dict:
    return {"voltage": q(voltage, "V"), "current": q(at["stator_current"], "A"), "power": q(at["input_power"], "W"),
            "power_factor": q(at["power_factor"], "1"), "slip": q(at["slip"], "1")}


def start(rotor_resistance: float, voltage: float, rated: dict) -> dict:
    at = point(1.0, rotor_resistance, voltage)
    return {"voltage": q(voltage, "V"), "current": q(at["stator_current"], "A"), "torque": q(at["torque"], "N m"),
            "current_over_rated": q(at["stator_current"] / rated["stator_current"], "1"),
            "torque_over_rated": q(at["torque"] / rated["torque"], "1"), "power_factor": q(at["power_factor"], "1")}


def resistance_row(rotor_resistance: float, voltage: float, rated: dict) -> dict:
    top, at = breakdown(rotor_resistance, voltage), point(1.0, rotor_resistance, voltage)
    return {"rotor_resistance": q(rotor_resistance, "Ohm"), "breakdown_torque": q(top["torque"], "N m"), "breakdown_slip": q(top["slip"], "1"),
            "breakdown_speed": q(rpm_of(top["slip"]), "rpm"), "starting_torque": q(at["torque"], "N m"),
            "starting_current": q(at["stator_current"], "A"), "starting_current_over_rated": q(at["stator_current"] / rated["stator_current"], "1")}


def analyse(rotor_resistance: float = drive.IM_RR, voltage: float = drive.IM_VOLTAGE) -> dict:
    core.positive("rotor-resistance", rotor_resistance)
    core.positive("voltage", voltage)
    if voltage > drive.IM_VOLTAGE:
        raise ValueError(f"voltage must be at most the rated {drive.IM_VOLTAGE:g} V, got {voltage!r}")
    w = 2.0 * math.pi * drive.IM_FREQUENCY
    rated, design_top = drive.im_rated(), drive.im_breakdown()
    v_th, z_th = thevenin(voltage)
    top = breakdown(rotor_resistance, voltage)

    # The calculation of this lab against the course drive, with the rotor resistance of the design.
    for slip in CHECK_SLIPS:
        mine, theirs = point(slip), drive.im_point(slip)
        core.check(abs(mine["torque"] - theirs["torque"]) < 1e-9 * theirs["torque"], "the torque is that of the course drive")
        core.check(abs(mine["stator_current"] - theirs["stator_current"]) < 1e-9 * theirs["stator_current"], "the current is that of the course drive")
    core.check(abs(breakdown()["torque"] - design_top["torque"]) < 1e-9 * design_top["torque"], "the breakdown torque is that of the course drive")
    core.check(abs(breakdown()["slip"] - design_top["slip"]) < 1e-12, "the slip at breakdown is that of the course drive")
    # The Thevenin formula against the circuit solved as a whole, on all three regions of the curve.
    for slip in CHECK_SLIPS + (-0.05, -0.2, -1.0, 1.5, 2.0):
        core.check(abs(torque(slip, rotor_resistance, voltage) - point(slip, rotor_resistance, voltage)["torque"]) < 1e-9 * top["torque"],
                   "the Thevenin formula gives the torque of the whole circuit")
    for k in range(1, 400):
        slip = k / 200.0
        core.check(torque(slip, rotor_resistance, voltage) <= top["torque"] * (1.0 + 1e-12), "no slip gives more than the breakdown torque")
        core.check(torque(-slip, rotor_resistance, voltage) >= top["generator_torque"] * (1.0 + 1e-12), "no slip generates more than the breakdown torque")
    rows = [resistance_row(r, voltage, rated) for r in ROTOR_RESISTANCES]
    for row in rows:
        core.check(abs(row["breakdown_torque"]["value"] - top["torque"]) < 1e-9 * top["torque"], "the breakdown torque does not depend on the rotor resistance")
        core.check(abs(row["breakdown_slip"]["value"] / row["rotor_resistance"]["value"] - 1.0 / top["reach"]) < 1e-12, "its slip is proportional to it")

    # A start at 1 / sqrt(3) of the line-to-line voltage, as an autotransformer would give (the machine is star-connected).
    here, third = start(rotor_resistance, voltage, rated), start(rotor_resistance, voltage / math.sqrt(3.0), rated)
    core.check(abs(third["current"]["value"] * 3.0 - here["current"]["value"] * math.sqrt(3.0)) < 1e-9 * here["current"]["value"], "the current follows the voltage")
    core.check(abs(third["torque"]["value"] * 3.0 - here["torque"]["value"]) < 1e-9 * here["torque"]["value"], "the torque follows the square of the voltage")

    # The two tests on the circuit of the design, forwards ...
    slip_0 = no_load_slip()
    idle = point(slip_0)
    locked_voltage = drive.IM_VOLTAGE * rated["stator_current"] / point(1.0)["stator_current"]
    locked = point(1.0, voltage=locked_voltage)
    core.check(abs(locked["stator_current"] - rated["stator_current"]) < 1e-9 * rated["stator_current"], "the locked-rotor test runs at the rated current")
    no_load, locked_rotor = readings(idle, drive.IM_VOLTAGE), readings(locked, locked_voltage)
    # ... and backwards, with the usual approximations.
    short = from_locked_rotor(locked_voltage, locked["stator_current"], locked["input_power"], drive.IM_RS)
    empty = from_no_load(drive.IM_VOLTAGE, idle["stator_current"], idle["input_power"], drive.IM_RS, short["leakage_reactance"], drive.IM_FRICTION_LOSS)
    x_m, x_lr = w * drive.IM_LM, w * drive.IM_LLR
    refined = short["rotor_resistance"] * ((x_lr + x_m) / x_m) ** 2      # the magnetising branch carries part of the current
    constant = rated["core_loss"] + drive.IM_FRICTION_LOSS

    def found(value: float, wanted: float, unit: str) -> dict:
        return {"found": q(value, unit), "design": q(wanted, unit), "error": q(value / wanted - 1.0, "1")}

    return {
        "model": MODEL,
        "validation_status": "analytical-example; assumed design data, not a measurement",
        "inputs": {"rotor_resistance": q(rotor_resistance, "Ohm"), "voltage": q(voltage, "V"), "frequency": q(drive.IM_FREQUENCY, "Hz"),
                   "rated_voltage": q(drive.IM_VOLTAGE, "V"), "rated_power": q(drive.IM_POWER, "W"), "poles": 2 * drive.IM_POLE_PAIRS,
                   "stator_resistance": q(drive.IM_RS, "Ohm"), "design_rotor_resistance": q(drive.IM_RR, "Ohm"),
                   "stator_leakage_reactance": q(w * drive.IM_LLS, "Ohm"), "rotor_leakage_reactance": q(x_lr, "Ohm"),
                   "magnetising_reactance": q(x_m, "Ohm"), "synchronous_speed": q(rpm_of(0.0), "rpm")},
        "thevenin": {"voltage": q(abs(v_th), "V"), "voltage_over_phase_voltage": q(abs(v_th) / (voltage / math.sqrt(3.0)), "1"),
                     "phase_voltage": q(voltage / math.sqrt(3.0), "V"), "resistance": q(z_th.real, "Ohm"), "reactance": q(z_th.imag, "Ohm"),
                     "reactance_with_rotor_leakage": q(z_th.imag + x_lr, "Ohm")},
        "rated": {"note": "the rated point of the design, at rated voltage and with the rotor resistance of the design",
                  "slip": q(rated["slip"], "1"), "speed": q(drive.rpm(rated["speed"]), "rpm"), "current": q(rated["stator_current"], "A"),
                  "torque": q(rated["torque"], "N m"), "shaft_torque": q(rated["shaft_torque"], "N m")},
        "breakdown": {"torque": q(top["torque"], "N m"), "slip": q(top["slip"], "1"), "speed": q(rpm_of(top["slip"]), "rpm"),
                      "torque_over_rated": q(top["torque"] / rated["torque"], "1"),
                      "current": q(point(top["slip"], rotor_resistance, voltage)["stator_current"], "A"),
                      "rotor_resistance_for_breakdown_at_standstill": q(top["reach"], "Ohm")},
        "starting": dict(here, loop_impedance=q(abs(complex(z_th.real + rotor_resistance, z_th.imag + x_lr)), "Ohm"),
                         loop_reactance=q(z_th.imag + x_lr, "Ohm"), loop_resistance=q(z_th.real + rotor_resistance, "Ohm"),
                         rotor_branch_resistance=q(rotor_resistance, "Ohm"),
                         rotor_branch_resistance_at_rated_slip=q(drive.IM_RR / rated["slip"], "Ohm"),
                         note="the loop is the Thevenin impedance with the rotor branch at a slip of 1; the rated slip is that of the design"),
        "reduced_voltage_start": dict(third, note="at 1 / sqrt(3) of the line-to-line voltage, as a starting autotransformer would give: the machine of the "
                                                  "course is star-connected and cannot be started star-delta. line_current_share_star_delta is what the line "
                                                  "of a machine built for delta sees when it starts in star",
                                      current_share=q(third["current"]["value"] / here["current"]["value"], "1"),
                                      line_current_share_star_delta=q(third["current"]["value"] / here["current"]["value"] / math.sqrt(3.0), "1"),
                                      torque_share=q(third["torque"]["value"] / here["torque"]["value"], "1")),
        "regions": {
            "motor": {"slip_from": q(0.0, "1"), "slip_to": q(1.0, "1"), "speed_from": q(rpm_of(1.0), "rpm"), "speed_to": q(rpm_of(0.0), "rpm")},
            "generator": {"breakdown_torque": q(top["generator_torque"], "N m"), "breakdown_slip": q(top["generator_slip"], "1"),
                          "breakdown_speed": q(rpm_of(top["generator_slip"]), "rpm")},
            "brake": {"slip": q(2.0, "1"), "speed": q(rpm_of(2.0), "rpm"), "torque": q(torque(2.0, rotor_resistance, voltage), "N m"),
                      "current": q(point(2.0, rotor_resistance, voltage)["stator_current"], "A"),
                      "current_over_rated": q(point(2.0, rotor_resistance, voltage)["stator_current"] / rated["stator_current"], "1")},
        },
        "against_rotor_resistance": rows,
        "no_load_test": {"readings": no_load, "speed": q(rpm_of(slip_0), "rpm"), "current_over_rated": q(idle["stator_current"] / rated["stator_current"], "1"),
                         "stator_copper_loss": q(3.0 * idle["stator_current"] ** 2 * drive.IM_RS, "W"),
                         "core_loss": q(rated["core_loss"], "W"), "friction_loss": q(drive.IM_FRICTION_LOSS, "W"),
                         "voltage_squared_over_power": q(drive.IM_VOLTAGE ** 2 / idle["input_power"], "Ohm")},
        "locked_rotor_test": {"readings": locked_rotor, "voltage_share": q(locked_voltage / drive.IM_VOLTAGE, "1")},
        "recovered": {
            "note": "R_s is taken as measured with direct current; the leakage reactance is split equally between stator and rotor, an assumption of the "
                    "method; at no load the rotor branch is treated as open; the friction and windage are taken as known, because separating them from "
                    "the core loss needs a second measurement (the no-load test at several voltages) that is not made here",
            "locked_rotor_resistance": q(short["resistance"], "Ohm"), "locked_rotor_reactance": q(short["reactance"], "Ohm"),
            "rotor_resistance": found(short["rotor_resistance"], drive.IM_RR, "Ohm"),
            "rotor_resistance_corrected": found(refined, drive.IM_RR, "Ohm"),
            "leakage_reactance": found(short["leakage_reactance"], x_lr, "Ohm"),
            "leakage_inductance": found(short["leakage_reactance"] / w, drive.IM_LLR, "H"),
            "no_load_reactance": q(empty["reactance"], "Ohm"),
            "magnetising_reactance": found(empty["magnetising_reactance"], x_m, "Ohm"),
            "magnetising_inductance": found(empty["magnetising_reactance"] / w, drive.IM_LM, "H"),
            "constant_loss": found(empty["constant_loss"], constant, "W"),
            "friction_loss_taken_as_known": q(drive.IM_FRICTION_LOSS, "W"),
            "core_loss": found(empty["core_loss"], rated["core_loss"], "W"),
            "core_resistance": found(empty["core_resistance"], drive.IM_CORE_RESISTANCE, "Ohm"),
        },
        "assumptions": [core.ASSUMED,
                        "One phase of the star equivalent with constant parameters; the core loss is a resistance across the terminals and has no part in the torque.",
                        "Torques are air-gap torques; currents are RMS line currents and include the current of the core-loss resistance.",
                        "The no-load test runs the uncoupled machine at rated voltage; the locked-rotor test holds the rotor at the voltage that drives the rated current, at rated frequency.",
                        "The recovery takes the stator resistance as measured with direct current and splits the leakage reactance equally between stator and rotor.",
                        "The recovery treats the rotor branch as open at no load and takes the friction and windage as known; a real test separates them from the core loss with a second measurement."],
        "limitations": core.LIMITATIONS + ["A linear circuit in steady state: no saturation of the leakage paths at the starting current and no skin effect in the rotor bars."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rotor-resistance", type=float, default=drive.IM_RR, help="rotor resistance referred to the stator in ohms (default: %(default)s)")
    parser.add_argument("--voltage", type=float, default=drive.IM_VOLTAGE, help="line-to-line voltage in volts (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.rotor_resistance, args.voltage)


if __name__ == "__main__":
    core.run_cli(main)
