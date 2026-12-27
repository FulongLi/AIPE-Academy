"""Lab - Field-oriented control of the induction machine: rotor-flux orientation, the slip relation and a wrong
rotor time constant.

Purpose
    No magnet marks the flux of an induction machine: the controller has to compute where the rotor flux is. The
    script takes the induction machine of the course drive at its rated point, resolves the current of the stator
    winding along and across the rotor flux (the flux current and the torque current), and finds the slip frequency
    that belongs to them. It then gives the controller a wrong rotor time constant and finds the flux and the torque
    the machine really makes for the same two current references.

Inputs (the default is the course drive, labs/machines-and-drives/drive_design.py)
    --time-constant-ratio   the rotor time constant the controller believes, over the true one (default 1: the
                            controller knows the machine); between 0.2 and 5

Model (the circuit is the one of the course drive; this lab restates no parameter of it)
    circuit      one phase of the star equivalent, rotor referred to the stator, solved as phasors at the rated slip.
                 The core-loss resistance lies across the terminals; its current is no part of the winding current
                 and takes no part here.
    rotor flux   the flux linkage of the rotor, psi_r = L_m I_w - L_r I_r with L_r = L_m + L_lr', I_w the current of
                 the stator winding and I_r the current of the rotor branch. The d axis lies on it.
    dq currents  peak values (amplitude-invariant): i_d is the part of the winding current along the rotor flux,
                 i_q the part across it, a quarter turn ahead. Motor convention.
    steady state psi_r = L_m i_d;  T = 1.5 p (L_m / L_r) psi_r i_q (air-gap torque);
                 slip angular frequency w_slip = i_q / (tau_r i_d), electrical, with tau_r = L_r / R_r'
    dynamics     the flux follows i_d with the rotor time constant: tau_r d(psi_r)/dt + psi_r = L_m i_d. The torque
                 follows i_q as fast as the current loop: taken as a first-order lag with the crossover frequency of
                 the current loop of the course drive.
    wrong tau_r  the controller believes ratio * tau_r and commands the slip i_q* / (ratio tau_r i_d*) for the rated
                 references. The inverter impresses the current, so the magnitude of the winding current and the
                 slip frequency are what the controller sets. The machine settles where this current divides between
                 the magnetising branch and the rotor branch at this slip frequency.

Outputs (JSON)
    machine, rotor        ratings; rotor inductance, rotor time constant
    rated                 the rated point: winding current, flux current, torque current, rotor flux linkage, torque,
                          slip frequency, and the three checks against the course drive
    dynamics              time for the flux to reach 95 %, time constant of the current loop, time of a torque step
    build_up              flux and torque against time (the figure): flux current stepped first, torque current when
                          the flux has reached 95 %; and both stepped together
    detuned               the machine with the controller's time constant at the ratio asked for
    against_ratio         one row per step of the ratio (the interactive figure)

Validation performed by the script
    The phasor solution gives the rotor current, the terminal current and the air-gap torque of drive_design.im_point.
    The rotor current is across the rotor flux. The two currents make up the winding current; the torque formula
    gives the air-gap torque of the course drive; the slip frequency of the slip relation is the slip times the
    supply frequency. With the true time constant the detuned solution is the rated point. The torque found from the
    air-gap power equals the torque found from flux and torque current at every step.

Limits
    A calculation on a circuit with assumed, constant parameters, not a measurement. No saturation: where the model
    raises the flux above its rated value, the iron of a real machine would not follow. Steady state for the wrong
    time constant; ideal current control (the inverter impresses the current); no controller gains are computed.

Reproduce
    python labs/machines-and-drives/md_foc_induction.py
    python labs/machines-and-drives/md_foc_induction.py --time-constant-ratio 1.5
"""
from __future__ import annotations

import argparse
import math

import drive_design
import md_core as core
from md_core import q

drive = drive_design

MODEL = "aipe-academy-field-oriented-control-of-induction-machines-1"
# Choices of presentation, not parameters of a machine:
RATIOS = (0.5, 2.0 / 3.0, 0.8, 1.0, 1.25, 1.5, 2.0)   # believed over true rotor time constant: the steps of the interactive figure
KNOWN = 1.0                 # the controller knows the machine: the case the lesson teaches
FLUX_SHARE = 0.95           # the share of its final value at which the lesson reads a rise time
TRACE_POINTS = 200          # points of the traces of the build-up
TRACE_END = 1.5             # the traces end at this multiple of the time the flux takes to reach FLUX_SHARE
RATIO_RANGE = (0.2, 5.0)    # what the command line accepts


def rotor_inductance() -> float:
    return drive.IM_LM + drive.IM_LLR


def rotor_time_constant() -> float:
    return rotor_inductance() / drive.IM_RR


def torque_factor() -> float:
    """T = factor * psi_r * i_q, with peak dq quantities."""
    return 1.5 * drive.IM_POLE_PAIRS * drive.IM_LM / rotor_inductance()


def resolve(winding: complex, rotor: complex) -> dict:
    """The winding current (RMS phasor) resolved along and across the rotor flux, as peak values."""
    flux = drive.IM_LM * winding - rotor_inductance() * rotor          # RMS phasor of the rotor flux linkage
    axis = flux / abs(flux)
    along, across = winding * axis.conjugate(), rotor * axis.conjugate()
    core.check(abs(across.real) < 1e-9 * abs(rotor), "the rotor current is across the rotor flux")
    i_d, i_q = math.sqrt(2.0) * along.real, math.sqrt(2.0) * along.imag
    core.check(abs(math.sqrt(2.0) * abs(flux) - drive.IM_LM * i_d) < 1e-9 * abs(flux), "rotor flux linkage = L_m i_d")
    return {"i_d": i_d, "i_q": i_q, "flux": math.sqrt(2.0) * abs(flux), "torque": torque_factor() * math.sqrt(2.0) * abs(flux) * i_q}


def rated_point() -> dict:
    """The rated point of the course drive, solved as phasors and resolved on the rotor flux."""
    design = drive.im_rated()
    slip, w = design["slip"], 2.0 * math.pi * drive.IM_FREQUENCY
    v_phase = drive.IM_VOLTAGE / math.sqrt(3.0)
    branch, magnetising = complex(drive.IM_RR / slip, w * drive.IM_LLR), complex(0.0, w * drive.IM_LM)
    winding = v_phase / (complex(drive.IM_RS, w * drive.IM_LLS) + branch * magnetising / (branch + magnetising))
    rotor = winding * magnetising / (branch + magnetising)
    core.check(abs(abs(rotor) - design["rotor_current"]) < 1e-9 * abs(rotor), "the rotor current is that of the course drive")
    core.check(abs(abs(winding + v_phase / drive.IM_CORE_RESISTANCE) - design["stator_current"]) < 1e-9 * abs(winding),
               "winding current plus core-loss current is the terminal current of the course drive")
    dq = resolve(winding, rotor)
    peak = math.sqrt(2.0) * abs(winding)
    slip_omega = dq["i_q"] / (rotor_time_constant() * dq["i_d"])
    checks = {"current": math.hypot(dq["i_d"], dq["i_q"]) - peak, "torque": dq["torque"] - design["torque"],
              "slip_frequency": slip_omega / (2.0 * math.pi) - slip * drive.IM_FREQUENCY}
    core.check(abs(checks["current"]) < 1e-9 * peak, "flux current and torque current make up the winding current")
    core.check(abs(checks["torque"]) < 1e-9 * design["torque"], "the torque formula gives the air-gap torque of the course drive")
    core.check(abs(checks["slip_frequency"]) < 1e-9, "the slip relation gives the slip frequency of the rated point")
    return {**dq, "slip": slip, "winding_rms": abs(winding), "winding_peak": peak, "terminal_rms": design["stator_current"],
            "rotor_rms": abs(rotor), "magnetising_rms": abs(winding - rotor), "slip_omega": slip_omega, "speed": design["speed"],
            "design_torque": design["torque"], "checks": checks}


def detuned(ratio: float) -> dict:
    """The steady state of the machine when the controller believes ratio times the true rotor time constant."""
    ref = rated_point()
    tau = rotor_time_constant()
    slip_omega = ref["i_q"] / (ratio * tau * ref["i_d"])              # what the controller commands, electrical rad/s
    winding = complex(ref["winding_peak"] / math.sqrt(2.0), 0.0)      # impressed by the inverter: the phase is free
    # The current divides between the magnetising branch and the rotor branch; at the slip s the rotor branch is
    # R_r'/s + j w L_lr', and multiplying both branches by s leaves only the slip frequency s w in the division.
    rotor = winding * complex(0.0, slip_omega * drive.IM_LM) / complex(drive.IM_RR, slip_omega * rotor_inductance())
    dq = resolve(winding, rotor)
    from_power = 3.0 * drive.IM_POLE_PAIRS * abs(rotor) ** 2 * drive.IM_RR / slip_omega   # air-gap power over the synchronous speed
    core.check(abs(from_power - dq["torque"]) < 1e-9 * dq["torque"], "torque from the air-gap power = torque from flux and torque current")
    core.check(abs(dq["i_q"] / dq["i_d"] - slip_omega * tau) < 1e-9, "the true currents obey the slip relation with the true time constant")
    error = math.degrees(math.atan2(dq["i_q"], dq["i_d"]) - math.atan2(ref["i_q"], ref["i_d"]))
    return {
        "ratio": q(ratio, "1"), "believed_time_constant": q(ratio * tau, "s"),
        "slip_frequency": q(slip_omega / (2.0 * math.pi), "Hz"),
        "flux_current": q(dq["i_d"], "A"), "torque_current": q(dq["i_q"], "A"),
        "flux": q(dq["flux"], "Wb"), "torque": q(dq["torque"], "N m"),
        "flux_ratio": q(dq["flux"] / ref["flux"], "1"), "torque_ratio": q(dq["torque"] / ref["torque"], "1"),
        "orientation_error": q(error + 0.0, "deg"),
    }


def rise_time(time_constant: float) -> float:
    """Time a first-order lag takes to reach FLUX_SHARE of its final value."""
    return time_constant * math.log(1.0 / (1.0 - FLUX_SHARE))


def current_time_constant() -> float:
    """The closed current loop taken as a first-order lag with the crossover of the course drive."""
    return 1.0 / (2.0 * math.pi * drive.CURRENT_LOOP_CROSSOVER)


def build_up() -> list[dict]:
    """Flux and torque against time, as shares of the rated flux and in N m."""
    ref, tau, tau_i = rated_point(), rotor_time_constant(), current_time_constant()
    step = rise_time(tau)
    rows = []
    for k in range(TRACE_POINTS + 1):
        t = TRACE_END * step * k / TRACE_POINTS
        flux = 1.0 - math.exp(-t / tau)
        late = 1.0 - math.exp(-(t - step) / tau_i) if t > step else 0.0
        rows.append({"time": q(t, "s"), "flux_share": q(flux, "1"), "torque": q(ref["torque"] * flux * late, "N m"),
                     "torque_together": q(ref["torque"] * flux * (1.0 - math.exp(-t / tau_i)), "N m")})
    return rows


def analyse(time_constant_ratio: float = KNOWN) -> dict:
    core.within("time-constant-ratio", time_constant_ratio, *RATIO_RANGE)
    ref, tau, tau_i = rated_point(), rotor_time_constant(), current_time_constant()
    rows = [detuned(ratio) for ratio in RATIOS]
    known = detuned(KNOWN)
    core.check(len(RATIOS) == 7 and KNOWN in RATIOS and list(RATIOS) == sorted(RATIOS), "seven ascending steps with the true value among them")
    core.check(abs(known["torque"]["value"] - ref["torque"]) < 1e-9 * ref["torque"] and abs(known["flux_current"]["value"] - ref["i_d"]) < 1e-9 * ref["i_d"],
               "with the true time constant the machine is at the rated point")
    core.check(all(a["flux"]["value"] < b["flux"]["value"] and a["torque"]["value"] < b["torque"]["value"] for a, b in zip(rows, rows[1:])),
               "flux and torque grow with the believed time constant over the steps")
    return {
        "model": MODEL,
        "validation_status": "analytical-example; assumed design data, not a measurement",
        "inputs": {"time_constant_ratio": q(time_constant_ratio, "1")},
        "machine": {
            "is": "the induction machine of the course drive (labs/machines-and-drives/drive_design.py)",
            "power": q(drive.IM_POWER, "W"), "voltage": q(drive.IM_VOLTAGE, "V"), "frequency": q(drive.IM_FREQUENCY, "Hz"),
            "pole_pairs": drive.IM_POLE_PAIRS, "poles": 2 * drive.IM_POLE_PAIRS,
            "note": "dq currents and the flux linkage are peak values (amplitude-invariant); the d axis lies on the rotor flux; "
                    "torques are air-gap torques; angles and the slip frequency are electrical.",
        },
        "rotor": {"magnetising_inductance": q(drive.IM_LM, "H"), "rotor_leakage_inductance": q(drive.IM_LLR, "H"),
                  "rotor_inductance": q(rotor_inductance(), "H"), "rotor_resistance": q(drive.IM_RR, "Ohm"),
                  "time_constant": q(tau, "s")},
        "rated": {
            "slip": q(ref["slip"], "1"), "speed": q(drive.rpm(ref["speed"]), "rpm"),
            "terminal_current_rms": q(ref["terminal_rms"], "A"), "winding_current_rms": q(ref["winding_rms"], "A"),
            "winding_current_peak": q(ref["winding_peak"], "A"),
            "magnetising_current_rms": q(ref["magnetising_rms"], "A"), "rotor_current_rms": q(ref["rotor_rms"], "A"),
            "flux_current": q(ref["i_d"], "A"), "torque_current": q(ref["i_q"], "A"),
            "current_angle": q(math.degrees(math.atan2(ref["i_q"], ref["i_d"])), "deg"),
            "flux": q(ref["flux"], "Wb"), "torque": q(ref["torque"], "N m"), "design_torque": q(ref["design_torque"], "N m"),
            "torque_per_ampere": q(ref["torque"] / ref["i_q"], "N m/A"),
            "slip_angular_frequency": q(ref["slip_omega"], "rad/s"), "slip_frequency": q(ref["slip_omega"] / (2.0 * math.pi), "Hz"),
            "slip_period": q(2.0 * math.pi / ref["slip_omega"], "s"),
            "stator_frequency": q(drive.IM_FREQUENCY, "Hz"), "rotor_electrical_frequency": q((1.0 - ref["slip"]) * drive.IM_FREQUENCY, "Hz"),
            "checks": {key: q(value + 0.0, unit) for (key, value), unit in zip(ref["checks"].items(), ("A", "N m", "Hz"))},
        },
        "dynamics": {
            "share": q(FLUX_SHARE, "1"), "flux_rise_time": q(rise_time(tau), "s"), "time_constants_to_rise": q(rise_time(tau) / tau, "1"),
            "current_loop_crossover": q(drive.CURRENT_LOOP_CROSSOVER, "Hz"), "current_loop_time_constant": q(tau_i, "s"),
            "torque_rise_time": q(rise_time(tau_i), "s"), "torque_at_step": q(FLUX_SHARE * ref["torque"], "N m"),
            "note": "The closed current loop is taken as a first-order lag with the crossover of the current loop of the course drive.",
        },
        "build_up": build_up(),
        "detuned": detuned(time_constant_ratio),
        "against_ratio": rows,
        "assumptions": [core.ASSUMED,
                        "The circuit is the one of the course drive: constant parameters, no saturation. The core-loss resistance lies across "
                        "the terminals; its current is no part of the winding current that is resolved here.",
                        "The inverter impresses the current: the magnitude of the winding current and the slip frequency are what the controller sets.",
                        "The closed current loop is a first-order lag with the crossover of the current loop of the course drive."],
        "limitations": core.LIMITATIONS + ["No saturation: where the model raises the flux above its rated value, the iron of a real machine would not follow.",
                                          "Steady state for the wrong time constant; no controller gains are computed; volts-per-hertz control is "
                                          "compared at the steady point only."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--time-constant-ratio", type=float, default=KNOWN,
                        help="the rotor time constant the controller believes over the true one (default 1)")
    return analyse(parser.parse_args().time_constant_ratio)


if __name__ == "__main__":
    core.run_cli(main)
