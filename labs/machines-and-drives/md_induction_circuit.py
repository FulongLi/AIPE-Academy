"""Lab - The induction machine: slip, the per-phase equivalent circuit and the power from the terminals to the shaft.

Purpose
    The rotor of an induction machine turns a little slower than the field of its stator, and that difference, the
    slip, decides everything else. The script takes the induction machine of the course drive and, at a slip, reads
    its per-phase equivalent circuit: the current, the power factor, the torque, the efficiency, and the power on
    its way from the terminals to the shaft with every loss that leaves it. It then reads the rated point the way a
    nameplate is read: poles, slip, input power and efficiency from six lines.

Inputs (the default is the course drive, labs/machines-and-drives/drive_design.py)
    --slip   slip as a share of the synchronous speed, above 0 and at most 1 (default: the slip at which the shaft
             delivers the rated power)

Model (the circuit is the one of the course drive, solved there by drive_design.im_point; this lab does not
restate it)
    circuit      one phase of the star equivalent, rotor quantities referred to the stator: the core-loss resistance
                 R_c across the terminals; behind it R_s and the stator leakage in series; then the magnetising
                 inductance in parallel with the rotor branch, R_r'/s in series with the rotor leakage
    slip         s = (n_s - n) / n_s with the synchronous speed n_s = 60 f / p; the rotor sees the field pass at the
                 frequency s f
    the split    R_r'/s = R_r' + R_r' (1 - s) / s: the first part is the copper of the rotor, the second stands for
                 the mechanical power
    power        input = core loss + stator copper loss + air-gap power; air-gap power = rotor copper loss +
                 mechanical power, in the shares s and 1 - s; shaft = mechanical power - friction and windage
    torque       air-gap power over the synchronous angular speed (the air-gap torque); at the shaft, the shaft
                 power over the angular speed of the rotor

Outputs (JSON)
    machine, circuit      ratings, synchronous speed and the elements of the circuit in ohms at the rated frequency
    operation             the point at the slip: speeds, currents, the power flow, torques, efficiency
    rated                 the same at the rated slip
    nameplate             the lines an assumed nameplate of this machine would carry (the rated point, rounded) and
                          what follows from those lines alone
    against_slip          one row per step of the slip (the interactive figure)
    curve                 current, power factor, torque and efficiency on a fine grid of the slip

Validation performed by the script
    The losses are found from the currents and the elements, not from differences of powers, and then: input power
    = core loss + stator copper loss + air-gap power; rotor copper loss = slip times air-gap power; shaft power =
    mechanical power - friction and windage. The reactive power at the terminals equals the reactive power of the
    three inductances. The rated point delivers the rated power. What is read from the rounded nameplate agrees
    with the circuit within the rounding.

Limits
    A calculation on a circuit with assumed, constant parameters, not a measurement: no saturation, no skin effect in
    the rotor bars, no stray load loss, friction and windage as a constant power. Steady state only. The
    torque-speed curve over the whole range of the slip, starting and the two tests belong to the next lesson.

Reproduce
    python labs/machines-and-drives/md_induction_circuit.py
    python labs/machines-and-drives/md_induction_circuit.py --slip 0.05
"""
from __future__ import annotations

import argparse
import math

import drive_design
import md_core as core
from md_core import q

drive = drive_design

MODEL = "aipe-academy-induction-machine-slip-and-equivalent-circuit-1"
ROUND_SLIPS = (0.005, 0.01, 0.015, 0.02, 0.04, 0.05, 0.06, 0.08, 0.10)   # the steps of the interactive figure ...
CURVE_POINTS = 80            # points of the fine grid, from the first step of the slip to the last
# What an assumed nameplate would print of each line: decimals of the speed (rpm), the current (A), the power factor.
NAMEPLATE_DIGITS = {"speed": 0, "current": 1, "power_factor": 3}


def rated_slip() -> float:
    return drive.im_rated()["slip"]


def slips() -> tuple[float, ...]:
    """... with the rated slip of the course drive among them, in ascending order: ten steps."""
    return tuple(sorted(ROUND_SLIPS + (rated_slip(),)))


def omega_electrical() -> float:
    return 2.0 * math.pi * drive.IM_FREQUENCY


def point(slip: float) -> dict:
    """The operating point of the course drive at a slip, with the power flow found from currents and elements."""
    p = drive.im_point(slip)
    w, v_phase = omega_electrical(), drive.IM_VOLTAGE / math.sqrt(3.0)
    # The current of the stator winding: the terminal current less what the core-loss resistance draws, as phasors
    # on the phase voltage. The machine draws a lagging current.
    cosine = p["power_factor"]
    sine = math.sqrt(max(1.0 - cosine ** 2, 0.0))
    winding = complex(p["stator_current"] * cosine - v_phase / drive.IM_CORE_RESISTANCE, -p["stator_current"] * sine)
    stator_copper = 3.0 * drive.IM_RS * abs(winding) ** 2
    rotor_copper = 3.0 * drive.IM_RR * p["rotor_current"] ** 2
    mechanical = 3.0 * drive.IM_RR * (1.0 - slip) / slip * p["rotor_current"] ** 2
    shaft = mechanical - drive.IM_FRICTION_LOSS
    gap_voltage = p["rotor_current"] * math.hypot(drive.IM_RR / slip, w * drive.IM_LLR)
    reactive = 3.0 * (abs(winding) ** 2 * w * drive.IM_LLS + p["rotor_current"] ** 2 * w * drive.IM_LLR + gap_voltage ** 2 / (w * drive.IM_LM))
    core.check(abs(p["input_power"] - (p["core_loss"] + stator_copper + p["air_gap_power"])) < 1e-6 * p["input_power"],
               "input power = core loss + stator copper loss + air-gap power")
    core.check(abs(rotor_copper - slip * p["air_gap_power"]) < 1e-9 * p["air_gap_power"], "rotor copper loss = slip times air-gap power")
    core.check(abs(rotor_copper + mechanical - p["air_gap_power"]) < 1e-9 * p["air_gap_power"], "the two parts of R_r'/s take the air-gap power")
    core.check(abs(shaft - p["shaft_power"]) < 1e-6 * p["air_gap_power"], "shaft power = mechanical power - friction and windage")
    core.check(abs(reactive - 3.0 * v_phase * p["stator_current"] * sine) < 1e-6 * reactive, "the reactive power is that of the three inductances")
    core.check(abs(p["torque"] * drive.im_synchronous_speed() - p["air_gap_power"]) < 1e-9 * p["air_gap_power"], "air-gap torque times synchronous speed")
    synchronous = drive.rpm(drive.im_synchronous_speed())
    return {
        "slip": q(slip, "1"), "speed": q(drive.rpm(p["speed"]), "rpm"), "slip_speed": q(slip * synchronous, "rpm"),
        "rotor_frequency": q(slip * drive.IM_FREQUENCY, "Hz"),
        "rotor_branch_resistance": q(drive.IM_RR / slip, "Ohm"), "mechanical_resistance": q(drive.IM_RR * (1.0 - slip) / slip, "Ohm"),
        "stator_current": q(p["stator_current"], "A"), "winding_current": q(abs(winding), "A"), "rotor_current": q(p["rotor_current"], "A"),
        "power_factor": q(cosine, "1"),
        "input_power": q(p["input_power"], "W"), "core_loss": q(p["core_loss"], "W"), "stator_copper_loss": q(stator_copper, "W"),
        "air_gap_power": q(p["air_gap_power"], "W"), "rotor_copper_loss": q(rotor_copper, "W"), "mechanical_power": q(mechanical, "W"),
        "friction_loss": q(drive.IM_FRICTION_LOSS, "W"), "shaft_power": q(shaft + 0.0, "W"),
        "total_loss": q(p["core_loss"] + stator_copper + rotor_copper + drive.IM_FRICTION_LOSS, "W"),
        "torque": q(p["torque"], "N m"), "shaft_torque": q(p["shaft_torque"] + 0.0, "N m"), "efficiency": q(p["efficiency"] + 0.0, "1"),
    }


def nameplate(rated: dict) -> dict:
    """The lines an assumed nameplate of the course machine would carry, and what those lines alone say."""
    speed = round(rated["speed"]["value"], NAMEPLATE_DIGITS["speed"])
    current = round(rated["stator_current"]["value"], NAMEPLATE_DIGITS["current"])
    power_factor = round(rated["power_factor"]["value"], NAMEPLATE_DIGITS["power_factor"])
    # The synchronous speeds of the supply frequency are 60 f / p; the rotor of a motor runs a little below one of them.
    pole_pairs = int(60.0 * drive.IM_FREQUENCY // speed)
    synchronous = 60.0 * drive.IM_FREQUENCY / pole_pairs
    slip = (synchronous - speed) / synchronous
    power_in = math.sqrt(3.0) * drive.IM_VOLTAGE * current * power_factor
    core.check(pole_pairs == drive.IM_POLE_PAIRS, "the nameplate speed tells the pole pairs")
    core.check(abs(slip - rated["slip"]["value"]) < 0.5 / synchronous, "the slip read from the nameplate is the rated slip within the rounding of the speed")
    core.check(abs(power_in - rated["input_power"]["value"]) < 0.005 * power_in, "the input power read from the nameplate is that of the circuit within the rounding")
    return {
        "note": "Assumed lines for the machine of the course drive: its rated point, rounded. They describe no product.",
        "lines": {"power": q(drive.IM_POWER, "W"), "voltage": q(drive.IM_VOLTAGE, "V"), "frequency": q(drive.IM_FREQUENCY, "Hz"),
                  "speed": q(speed, "rpm"), "current": q(current, "A"), "power_factor": q(power_factor, "1")},
        "read_from_the_lines": {"pole_pairs": pole_pairs, "poles": 2 * pole_pairs, "synchronous_speed": q(synchronous, "rpm"),
                                "slip": q(slip, "1"), "slip_speed": q(synchronous - speed, "rpm"), "rotor_frequency": q(slip * drive.IM_FREQUENCY, "Hz"),
                                "input_power": q(power_in, "W"), "loss": q(power_in - drive.IM_POWER, "W"),
                                "efficiency": q(drive.IM_POWER / power_in, "1")},
        "synchronous_speeds": [{"pole_pairs": p, "poles": 2 * p, "speed": q(60.0 * drive.IM_FREQUENCY / p, "rpm")} for p in (1, 2, 3)],
    }


def analyse(slip: float | None = None) -> dict:
    if slip is None:
        slip = rated_slip()
    core.finite("slip", slip)
    if not 0.0 < slip <= 1.0:
        raise ValueError(f"slip must be above 0 and at most 1, got {slip!r}")
    w = omega_electrical()
    rated, here = point(rated_slip()), point(slip)
    core.check(abs(rated["shaft_power"]["value"] - drive.IM_POWER) < 1e-6 * drive.IM_POWER, "the rated slip delivers the rated power")
    steps = slips()
    rows = [point(s) for s in steps]
    core.check(len(steps) == 10 and rated_slip() in steps, "ten steps of the slip, the rated slip among them")
    core.check(all(a["stator_current"]["value"] < b["stator_current"]["value"] and a["torque"]["value"] < b["torque"]["value"]
                   for a, b in zip(rows, rows[1:])), "current and torque grow with the slip over the steps")
    curve = [point(steps[0] + (steps[-1] - steps[0]) * k / CURVE_POINTS) for k in range(CURVE_POINTS + 1)]
    best = max(curve, key=lambda row: row["efficiency"]["value"])
    return {
        "model": MODEL,
        "validation_status": "analytical-example; assumed design data, not a measurement",
        "inputs": {"slip": q(slip, "1"), "rated_slip": q(rated_slip(), "1")},
        "machine": {
            "is": "the induction machine of the course drive (labs/machines-and-drives/drive_design.py)",
            "power": q(drive.IM_POWER, "W"), "voltage": q(drive.IM_VOLTAGE, "V"), "phase_voltage": q(drive.IM_VOLTAGE / math.sqrt(3.0), "V"),
            "frequency": q(drive.IM_FREQUENCY, "Hz"), "pole_pairs": drive.IM_POLE_PAIRS, "poles": 2 * drive.IM_POLE_PAIRS,
            "synchronous_speed": q(drive.rpm(drive.im_synchronous_speed()), "rpm"),
            "note": "Three-phase, star; the circuit is one phase, voltages are line-to-line unless the phase is named, currents RMS, powers three-phase.",
        },
        "circuit": {
            "stator_resistance": q(drive.IM_RS, "Ohm"), "rotor_resistance": q(drive.IM_RR, "Ohm"),
            "stator_leakage_reactance": q(w * drive.IM_LLS, "Ohm"), "rotor_leakage_reactance": q(w * drive.IM_LLR, "Ohm"),
            "magnetising_reactance": q(w * drive.IM_LM, "Ohm"), "core_loss_resistance": q(drive.IM_CORE_RESISTANCE, "Ohm"),
            "friction_loss": q(drive.IM_FRICTION_LOSS, "W"),
        },
        "operation": here,
        "rated": rated,
        "nameplate": nameplate(rated),
        "best_efficiency": {"slip": best["slip"], "efficiency": best["efficiency"], "shaft_power": best["shaft_power"]},
        "against_slip": rows,
        "curve": curve,
        "assumptions": [core.ASSUMED,
                        "The circuit is the one of the course drive: one phase of the star equivalent with constant parameters, the core loss as a "
                        "resistance across the terminals, friction and windage as a constant power.",
                        "The nameplate is not a real one: its lines are the rated point of the assumed circuit, rounded."],
        "limitations": core.LIMITATIONS + ["Steady state; no saturation, no skin effect in the rotor bars, no stray load loss.",
                                          "The whole torque-speed curve, starting and the two tests are not treated here."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--slip", type=float, default=None, help="slip as a share of the synchronous speed (default: the rated slip of the course drive)")
    return analyse(parser.parse_args().slip)


if __name__ == "__main__":
    core.run_cli(main)
