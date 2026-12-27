"""Lab - dq models of AC machines: the permanent-magnet machine of the course drive as two DC circuits.

Purpose
    Seen from axes that turn with the rotor, the three sinusoidal phase quantities of a machine in steady state are
    two constants on each axis. The script transforms the phase voltages and currents of the permanent-magnet machine
    of the course drive with the rotor angle and shows that the dq values stand still, builds the two steady voltages
    from their terms (the resistive drop, the cross-coupling and the back-EMF), separates the torque of the magnets
    from the reluctance torque, checks the power, and follows the voltage against the speed up to the circle of the
    inverter. For the induction machine of the course drive it finds the two currents in a frame on the rotor flux
    from the equivalent circuit, and the time the flux takes to follow its current.

Inputs (SI units; the defaults are the course drive, labs/machines-and-drives/drive_design.py)
    --speed    speed in rpm (default: the rated 3000 rpm), positive
    --torque   torque in N m (default: the rated 30 N m); negative for a generator
    --id       current on the d axis in A, peak (default 0); the q-axis current follows from the torque

Model (the conventions of drive_design.py)
    transform    the amplitude-invariant transform of the inverter lessons (inverter_core.clarke and the park of
                 inverter_dq_current_loop), taken at the electrical angle of the rotor: the d axis lies on the flux of
                 the magnets, the q axis a quarter of an electrical turn ahead of it. dq values are peak values.
    voltages     v_d = R i_d + L_d di_d/dt - w L_q i_q        v_q = R i_q + L_q di_q/dt + w (L_d i_d + psi)
                 with w = p times the mechanical angular speed; motor convention
    torque       T = 1.5 p (psi i_q + (L_d - L_q) i_d i_q): the torque of the magnets and the reluctance torque
    induction    the per-phase equivalent circuit of the course drive at its rated slip. The rotor flux linkage is
    machine      psi_r = L_m i_s + L_r i_r; the d axis is laid on it. In steady state psi_r = L_m i_d, the torque is
                 1.5 p (L_m / L_r) psi_r i_q, the slip frequency is i_q / (tau_r i_d) and, when i_d changes, the flux
                 follows it as a first-order lag with the rotor time constant tau_r = L_r / R_r.

Outputs (JSON)
    machine      the parameters of the permanent-magnet machine and the voltage the inverter can give
    operation    the point asked for: currents, the terms of the two voltages, their sum, torque and power
    rated        the same at the rated point of the course drive
    waves        phase voltages and currents over one electrical period, and their dq values at every instant
    instant      the phase currents at the rotor angle of the sketch, and where their space vector points
    against_speed   the voltage and its terms at seven speeds from standstill to the rated speed
    torque       the two parts of the torque, with a second point that has a negative d-axis current
    induction_machine   the two currents and the flux in the frame on the rotor flux, the torque from them against the
                 torque of the circuit, the three frequencies, and the flux after a step of the d-axis current

Validation performed by the script
    The dq values of the transformed phase quantities are the same at every instant of the period. The phase voltages
    found by differentiating the phase flux linkages numerically (resistive drop added) transform to the two voltage
    equations, with a steady current and with a current that rises. The voltage equals that of the design. The
    electrical power 1.5 (v_d i_d + v_q i_q) equals the copper loss plus torque times mechanical speed. For the
    induction machine the torque from the dq currents equals the air-gap torque of the equivalent circuit, and the
    slip frequency from the two currents equals the slip times the stator frequency.

Limits
    A calculation on models with assumed, constant parameters, not a measurement. No saturation, no iron loss in the
    permanent-magnet machine, sinusoidal flux; the inverter is its voltage limit only. For the induction machine the
    current is that of the stator winding (the core-loss resistance at the terminals is left out) and the flux
    response is that of a current imposed on the stator.

Reproduce
    python labs/machines-and-drives/md_machine_dq.py
    python labs/machines-and-drives/md_machine_dq.py --speed 1500
    python labs/machines-and-drives/md_machine_dq.py --id -10
"""
from __future__ import annotations

import argparse
import math

import drive_design
import md_core as core
from md_core import q

import inverter_core  # the transform of the inverter lessons (drive_design puts its folder on the path)
import inverter_dq_current_loop as inverter_dq

drive = drive_design

MODEL = "aipe-academy-machine-dq-models-1"
SPEED_STEPS = 6                  # the steps of the interactive figure: standstill and six equal steps up to the rated speed
WAVE_SAMPLES = 24                # instants of one electrical period that the lab prints
SKETCH_ANGLE = 50.0              # degrees, electrical: the rotor angle at which the axes are sketched (a choice of presentation)
COMPARE_ID_SHARE = -0.5          # the d-axis current of the second torque point, as a share of the rated current (a choice of presentation)
FLUX_TIMES = (1.0, 2.0, 3.0)     # rotor time constants after the step at which the flux is printed
FLUX_CURVE_END = 5.0             # rotor time constants the curve of the flux runs over
TWO_THIRDS = 2.0 * math.pi / 3.0


def speeds() -> tuple[float, ...]:
    """The speeds of the interactive figure in rpm: from standstill to the rated speed of the course drive."""
    return tuple(drive.PM_SPEED * k / SPEED_STEPS for k in range(SPEED_STEPS + 1))


def clean(value: float, scale: float = 1.0) -> float:
    """A value without a negative zero and without the dust of rounding."""
    return 0.0 if abs(value) < 1e-12 * scale else value


def to_dq(abc: tuple[float, float, float], theta: float) -> tuple[float, float]:
    """Three phase quantities seen from the rotor: the transform of the inverter lessons at the rotor angle."""
    return inverter_dq.park(*inverter_core.clarke(*abc), theta)


def to_abc(d: float, q_: float, theta: float) -> tuple[float, float, float]:
    return inverter_dq.inverse_clarke(*inverter_dq.inverse_park(d, q_, theta))


def q_current(torque: float, i_d: float) -> float:
    """The q-axis current that gives a torque at a d-axis current."""
    return torque / (1.5 * drive.PM_POLE_PAIRS * (drive.PM_FLUX + (drive.PM_LD - drive.PM_LQ) * i_d))


def point(speed_rpm: float, i_d: float, i_q: float) -> dict:
    """One steady operating point of the permanent-magnet machine: the two voltages term by term, torque and power."""
    omega = drive.pm_omega(speed_rpm)
    mechanical = omega / drive.PM_POLE_PAIRS
    scale = max(omega * drive.PM_FLUX, drive.PM_RS * math.hypot(i_d, i_q), 1.0)
    terms = {"d_resistive": drive.PM_RS * i_d, "d_coupling": -omega * drive.PM_LQ * i_q,
             "q_resistive": drive.PM_RS * i_q, "q_coupling": omega * drive.PM_LD * i_d, "q_back_emf": omega * drive.PM_FLUX}
    v_d = terms["d_resistive"] + terms["d_coupling"]
    v_q = terms["q_resistive"] + terms["q_coupling"] + terms["q_back_emf"]
    voltage, limit = math.hypot(v_d, v_q), drive.phase_voltage_limit()
    core.check(abs(voltage - drive.pm_voltage(i_d, i_q, omega)) < 1e-9 * scale, "the voltage is that of the design")
    magnet = 1.5 * drive.PM_POLE_PAIRS * drive.PM_FLUX * i_q
    reluctance = 1.5 * drive.PM_POLE_PAIRS * (drive.PM_LD - drive.PM_LQ) * i_d * i_q
    torque = magnet + reluctance
    core.check(abs(torque - drive.pm_torque(i_d, i_q)) < 1e-9 * max(abs(torque), 1.0), "the torque is that of the design")
    electrical = 1.5 * (v_d * i_d + v_q * i_q)
    copper = 1.5 * drive.PM_RS * (i_d ** 2 + i_q ** 2)
    shaft = torque * mechanical
    core.check(abs(electrical - copper - shaft) < 1e-9 * max(abs(electrical), 1.0), "electrical power = copper loss + torque times mechanical speed")
    current = math.hypot(i_d, i_q)
    return {
        "speed": q(speed_rpm, "rpm"), "omega_electrical": q(omega, "rad/s"), "omega_mechanical": q(mechanical, "rad/s"),
        "frequency": q(omega / (2.0 * math.pi), "Hz"),
        "i_d": q(clean(i_d), "A"), "i_q": q(clean(i_q), "A"), "current_peak": q(current, "A"), "current_rms": q(current / math.sqrt(2.0), "A"),
        "d_resistive": q(clean(terms["d_resistive"], scale), "V"), "d_coupling": q(clean(terms["d_coupling"], scale), "V"),
        "q_resistive": q(clean(terms["q_resistive"], scale), "V"), "q_coupling": q(clean(terms["q_coupling"], scale), "V"),
        "q_back_emf": q(clean(terms["q_back_emf"], scale), "V"),
        "v_d": q(clean(v_d, scale), "V"), "v_q": q(clean(v_q, scale), "V"), "voltage_peak": q(voltage, "V"),
        "voltage_angle_from_q": q(math.degrees(math.atan2(-v_d, v_q)) + 0.0, "deg"),
        "voltage_limit": q(limit, "V"), "share_of_limit": q(voltage / limit, "1"), "voltage_left": q(limit - voltage, "V"),
        "inside_the_limit": voltage <= limit,
        "magnet_torque": q(clean(magnet), "N m"), "reluctance_torque": q(clean(reluctance), "N m"), "torque": q(clean(torque), "N m"),
        "electrical_power": q(clean(electrical), "W"), "copper_loss": q(copper, "W"), "shaft_power": q(clean(shaft), "W"),
    }


def flux_linkages(i_d: float, i_q: float, theta: float) -> tuple[float, float, float]:
    """The flux linkages of the three phases at a rotor angle: L_d i_d + psi on the d axis, L_q i_q on the q axis."""
    return to_abc(drive.PM_LD * i_d + drive.PM_FLUX, drive.PM_LQ * i_q, theta)


def phase_values(row: dict, theta: float) -> dict:
    """Phase voltages and currents of a steady point at the rotor angle theta (electrical, in radians)."""
    return {"voltages": to_abc(row["v_d"]["value"], row["v_q"]["value"], theta), "currents": to_abc(row["i_d"]["value"], row["i_q"]["value"], theta),
            "back_emf_a": -row["q_back_emf"]["value"] * math.sin(theta)}


def voltages_from_the_phases(omega: float, i_d: float, i_q: float, theta: float, rise_d: float = 0.0, rise_q: float = 0.0) -> tuple[float, float]:
    """v = R i + d(flux linkage)/dt in each phase, differentiated numerically, then seen from the rotor.

    `rise_d` and `rise_q` are the rates at which the two currents rise, in A/s."""
    step = 1e-4 / max(omega, 1.0)                 # a ten-thousandth of a radian of rotor angle
    after = flux_linkages(i_d + rise_d * step, i_q + rise_q * step, theta + omega * step)
    before = flux_linkages(i_d - rise_d * step, i_q - rise_q * step, theta - omega * step)
    currents = to_abc(i_d, i_q, theta)
    return to_dq(tuple(drive.PM_RS * i + (a - b) / (2.0 * step) for i, a, b in zip(currents, after, before)), theta)


def waves(row: dict) -> dict:
    """One electrical period: the phase quantities are sines, their dq values are the same at every instant."""
    omega = row["omega_electrical"]["value"]
    period = 2.0 * math.pi / omega
    scale_v, scale_i = max(row["voltage_peak"]["value"], 1.0), max(row["current_peak"]["value"], 1.0)
    rows, spread_v, spread_i = [], 0.0, 0.0
    for k in range(WAVE_SAMPLES * 15):
        theta = 2.0 * math.pi * k / (WAVE_SAMPLES * 15)
        phases = phase_values(row, theta)
        v_d, v_q = to_dq(phases["voltages"], theta)
        i_d, i_q = to_dq(phases["currents"], theta)
        spread_v = max(spread_v, abs(v_d - row["v_d"]["value"]), abs(v_q - row["v_q"]["value"]))
        spread_i = max(spread_i, abs(i_d - row["i_d"]["value"]), abs(i_q - row["i_q"]["value"]))
        core.check(abs(sum(phases["voltages"])) < 1e-9 * scale_v and abs(sum(phases["currents"])) < 1e-9 * scale_i, "the three phase quantities add up to zero")
        if k % 15 == 0:
            rows.append({"angle": q(math.degrees(theta), "deg"), "time": q(theta / omega, "s"),
                         "v_a": q(clean(phases["voltages"][0], scale_v), "V"), "v_b": q(clean(phases["voltages"][1], scale_v), "V"),
                         "v_c": q(clean(phases["voltages"][2], scale_v), "V"),
                         "i_a": q(clean(phases["currents"][0], scale_i), "A"), "i_b": q(clean(phases["currents"][1], scale_i), "A"),
                         "i_c": q(clean(phases["currents"][2], scale_i), "A"),
                         "v_d": q(clean(v_d, scale_v), "V"), "v_q": q(clean(v_q, scale_v), "V"), "i_d": q(clean(i_d, scale_i), "A"), "i_q": q(clean(i_q, scale_i), "A")})
    core.check(spread_v < 1e-9 * scale_v and spread_i < 1e-9 * scale_i, "the dq values stand still over the period")
    return {"period": q(period, "s"), "frequency": q(1.0 / period, "Hz"),
            "phase_voltage_peak": q(row["voltage_peak"]["value"], "V"), "phase_current_peak": q(row["current_peak"]["value"], "A"),
            "largest_change_of_a_dq_voltage": q(spread_v, "V"), "largest_change_of_a_dq_current": q(spread_i, "A"),
            "note": "The rotor angle is the electrical angle of the d axis from the axis of phase a; it is zero at the first instant.",
            "against_angle": rows}


def instant(row: dict, angle_deg: float) -> dict:
    """The phase currents at one rotor angle, and where their space vector points."""
    theta = math.radians(angle_deg)
    currents = phase_values(row, theta)["currents"]
    alpha, beta = inverter_core.clarke(*currents)
    scale = max(row["current_peak"]["value"], 1.0)
    return {"rotor_angle": q(angle_deg, "deg"), "i_a": q(clean(currents[0], scale), "A"), "i_b": q(clean(currents[1], scale), "A"),
            "i_c": q(clean(currents[2], scale), "A"), "i_alpha": q(clean(alpha, scale), "A"), "i_beta": q(clean(beta, scale), "A"),
            "current_vector_length": q(math.hypot(alpha, beta), "A"),
            "current_vector_angle": q(math.degrees(math.atan2(beta, alpha)) % 360.0 if math.hypot(alpha, beta) > 0.0 else 0.0, "deg"),
            "q_axis_angle": q((angle_deg + 90.0) % 360.0, "deg")}


def check_the_equations(omega: float, i_d: float, i_q: float) -> None:
    """The voltage equations against the phases, with steady currents and with currents that rise."""
    scale = max(omega * drive.PM_FLUX, 1.0)
    rise = drive.pm_rated_current() * max(omega, 1.0) / (2.0 * math.pi)     # the rated current in one electrical period
    for theta in (0.3, 1.7, 4.1):
        for rise_d, rise_q in ((0.0, 0.0), (rise, 0.0), (0.0, rise)):
            v_d, v_q = voltages_from_the_phases(omega, i_d, i_q, theta, rise_d, rise_q)
            want_d = drive.PM_RS * i_d + drive.PM_LD * rise_d - omega * drive.PM_LQ * i_q
            want_q = drive.PM_RS * i_q + drive.PM_LQ * rise_q + omega * (drive.PM_LD * i_d + drive.PM_FLUX)
            core.check(abs(v_d - want_d) < 1e-5 * scale and abs(v_q - want_q) < 1e-5 * scale,
                       "the phase voltages, differentiated numerically, transform to the dq voltage equations")


def induction_machine() -> dict:
    """The induction machine of the course drive at its rated point, seen from a frame on its rotor flux."""
    rated = drive.im_rated()
    slip, w, pairs = rated["slip"], 2.0 * math.pi * drive.IM_FREQUENCY, drive.IM_POLE_PAIRS
    l_r = drive.IM_LM + drive.IM_LLR
    tau = l_r / drive.IM_RR
    # The circuit of the design, with its phasors kept: the current of the stator winding and the rotor current, as peak values.
    peak = math.sqrt(2.0) * drive.IM_VOLTAGE / math.sqrt(3.0)
    rotor, magnetising, stator = complex(drive.IM_RR / slip, w * drive.IM_LLR), complex(0.0, w * drive.IM_LM), complex(drive.IM_RS, w * drive.IM_LLS)
    i_s = peak / (stator + rotor * magnetising / (rotor + magnetising))
    i_r = (peak - i_s * stator) / rotor
    core.check(abs(abs(i_r) / math.sqrt(2.0) - rated["rotor_current"]) < 1e-9 * rated["rotor_current"], "the rotor current is that of the design")
    # Rotor flux linkage: L_m times the magnetising current less what the rotor leakage holds back.
    flux = drive.IM_LM * (i_s - i_r) - drive.IM_LLR * i_r
    core.check(abs(flux - drive.IM_RR * i_r / complex(0.0, slip * w)) < 1e-9 * abs(flux), "the rotor voltage equation holds in steady state")
    along = flux / abs(flux)
    i_d, i_q = (i_s * along.conjugate()).real, (i_s * along.conjugate()).imag
    core.check(abs(abs(flux) - drive.IM_LM * i_d) < 1e-9 * abs(flux), "in steady state the rotor flux linkage is L_m i_d")
    core.check(abs(abs(i_r) - drive.IM_LM / l_r * i_q) < 1e-9 * abs(i_r), "the rotor current is (L_m / L_r) i_q")
    torque = 1.5 * pairs * drive.IM_LM / l_r * abs(flux) * i_q
    core.check(abs(torque - rated["torque"]) < 1e-9 * rated["torque"], "the torque from the dq currents is the air-gap torque of the circuit")
    slip_omega = i_q / (tau * i_d)
    core.check(abs(slip_omega - slip * w) < 1e-9 * slip * w, "the slip frequency follows from the two currents")
    curve = [{"time": q(tau * FLUX_CURVE_END * k / 100.0, "s"), "share": q(1.0 - math.exp(-FLUX_CURVE_END * k / 100.0), "1")} for k in range(101)]
    return {
        "pole_pairs": pairs, "magnetising_inductance": q(drive.IM_LM, "H"), "rotor_inductance": q(l_r, "H"),
        "rotor_resistance": q(drive.IM_RR, "Ohm"), "rotor_time_constant": q(tau, "s"),
        "slip": q(slip, "1"), "winding_current_peak": q(abs(i_s), "A"), "rotor_current_peak": q(abs(i_r), "A"),
        "i_d": q(i_d, "A"), "i_q": q(i_q, "A"), "rotor_flux_linkage": q(abs(flux), "Wb"),
        "torque_from_dq": q(torque, "N m"), "air_gap_torque_of_the_circuit": q(rated["torque"], "N m"),
        "stator_frequency": q(drive.IM_FREQUENCY, "Hz"), "rotor_electrical_frequency": q((1.0 - slip) * drive.IM_FREQUENCY, "Hz"),
        "slip_frequency": q(slip_omega / (2.0 * math.pi), "Hz"),
        "flux_after_a_step": [{"time_constants": q(k, "1"), "time": q(k * tau, "s"), "share": q(1.0 - math.exp(-k), "1"),
                               "flux_linkage": q(abs(flux) * (1.0 - math.exp(-k)), "Wb")} for k in FLUX_TIMES],
        "flux_curve": curve,
        "note": "Peak values in a frame whose d axis lies on the rotor flux. The current is that of the stator winding of the "
                "equivalent circuit, without the current of the core-loss resistance at the terminals. The flux after a step is "
                "that of a d-axis current imposed on the stator, from zero to its rated value.",
    }


def analyse(speed: float | None = None, torque: float | None = None, i_d: float = 0.0) -> dict:
    speed = drive.PM_SPEED if speed is None else speed
    torque = drive.PM_TORQUE if torque is None else torque
    core.positive("speed", speed)
    core.finite("torque", torque)
    limit = drive.pm_current_limit()
    core.within("id", i_d, -limit, limit)
    i_q = q_current(torque, i_d)
    if math.hypot(i_d, i_q) > limit:
        raise ValueError(f"the torque and the d-axis current ask for {math.hypot(i_d, i_q):.1f} A peak; the drive holds the current to {limit:.1f} A")
    here = point(speed, i_d, i_q)
    rated = point(drive.PM_SPEED, 0.0, drive.pm_rated_current())
    design = drive.pm_rated()
    core.check(abs(rated["v_d"]["value"] - design["v_d"]) < 1e-9 * design["voltage_rated"] and abs(rated["v_q"]["value"] - design["v_q"]) < 1e-9 * design["voltage_rated"]
               and abs(rated["voltage_peak"]["value"] - design["voltage_rated"]) < 1e-9 * design["voltage_rated"], "the rated point is that of the design")
    check_the_equations(here["omega_electrical"]["value"], i_d, i_q)
    i_rated = drive.pm_rated_current()
    compare = point(drive.PM_SPEED, COMPARE_ID_SHARE * i_rated, i_rated)
    span = abs(COMPARE_ID_SHARE) * i_rated
    curve = [point(drive.PM_SPEED, span * (k - 20) / 20.0, i_rated) for k in range(41)]
    return {
        "model": MODEL,
        "validation_status": "analytical-example; assumed design data, not a measurement",
        "inputs": {"speed": q(speed, "rpm"), "torque": q(torque, "N m"), "i_d": q(clean(i_d), "A")},
        "machine": {
            "pole_pairs": drive.PM_POLE_PAIRS, "poles": 2 * drive.PM_POLE_PAIRS, "flux_linkage": q(drive.PM_FLUX, "Wb"),
            "l_d": q(drive.PM_LD, "H"), "l_q": q(drive.PM_LQ, "H"), "resistance": q(drive.PM_RS, "Ohm"),
            "rated_torque": q(drive.PM_TORQUE, "N m"), "rated_speed": q(drive.PM_SPEED, "rpm"), "rated_current_peak": q(i_rated, "A"),
            "current_limit_peak": q(limit, "A"), "voltage_limit": q(drive.phase_voltage_limit(), "V"),
            "dc_link_voltage": q(drive.INVERTER.v_dc, "V"), "torque_per_ampere": q(1.5 * drive.PM_POLE_PAIRS * drive.PM_FLUX, "N m/A"),
            "convention": "Motor convention; dq values are peak values (amplitude-invariant scaling); the d axis lies on the flux of the "
                          "magnets and the q axis a quarter of an electrical turn ahead; the electrical angular speed is the pole pairs "
                          "times the mechanical one.",
        },
        "operation": here,
        "rated": rated,
        "waves": waves(here),
        "instant": instant(here, SKETCH_ANGLE),
        "against_speed": [point(n, i_d, i_q) for n in speeds()],
        "torque": {
            "at_the_rated_point": {key: rated[key] for key in ("i_d", "i_q", "current_peak", "magnet_torque", "reluctance_torque", "torque")},
            "with_a_negative_d_current": {key: compare[key] for key in ("i_d", "i_q", "current_peak", "magnet_torque", "reluctance_torque", "torque",
                                                                         "v_d", "v_q", "voltage_peak")},
            "against_d_current": [{key: row[key] for key in ("i_d", "magnet_torque", "reluctance_torque", "torque")} for row in curve],
            "note": "The second point keeps the q-axis current of the rated point and adds a d-axis current against the magnets.",
        },
        "induction_machine": induction_machine(),
        "assumptions": [core.ASSUMED,
                        "Constant inductances and flux linkage, a sinusoidal flux of the magnets, no iron loss: the permanent-magnet machine of the design.",
                        "The inverter is the largest phase voltage it can give at the end of its linear range; no switching is modelled.",
                        "The induction machine is its equivalent circuit with constant parameters; the core loss at the terminals is left out of the dq currents."],
        "limitations": core.LIMITATIONS + ["Steady operating points; the term of a changing current is checked, not simulated.",
                                           "A real machine saturates: its inductances fall as the current grows."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--speed", type=float, default=None, help="speed in rpm (default: the rated speed of the PM machine)")
    parser.add_argument("--torque", type=float, default=None, help="torque in N m (default: the rated torque of the PM machine)")
    parser.add_argument("--id", type=float, default=0.0, dest="i_d", help="d-axis current in A, peak (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.speed, args.torque, args.i_d)


if __name__ == "__main__":
    core.run_cli(main)
