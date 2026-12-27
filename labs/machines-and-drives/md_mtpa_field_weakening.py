"""Lab - The permanent-magnet machine at its limits: most torque per ampere, base speed and field weakening.

Purpose
    A drive of a permanent-magnet machine chooses two currents, i_d and i_q. The inverter sets two limits to the
    choice: a largest current and a largest voltage. In the plane of the two currents the first is a circle and the
    second a curve round the point (-psi / L_d, 0) that shrinks as the speed rises. The script takes the
    permanent-magnet machine of the course drive and computes: the pair of currents that gives the most torque for a
    current (MTPA) and what it gains over a current on the q axis alone; the base speed, at which such a pair needs
    all the voltage; above it the pair on the current limit that still fits the voltage limit, with its torque and
    power, speed by speed; the speed beyond which nothing fits; and the back-EMF at a high speed against the DC
    link, which is what the diodes of the inverter rectify if it stops switching.

Inputs (the defaults are the course drive, labs/machines-and-drives/drive_design.py)
    --speed     speed in rpm of the operating point that is worked in full (default: the step the lesson teaches)
    --torque    torque in N m of the comparison between a current on the q axis and the MTPA pair, and of the base
                speed (default: the rated torque of the design); at most the largest torque at the current limit

Model (dq quantities are peak values, d axis on the rotor flux, motor convention, steady state)
    torque       T = 1.5 p (psi i_q + (L_d - L_q) i_d i_q): the magnet part and the reluctance part
    voltage      v_d = R i_d - w L_q i_q,  v_q = R i_q + w (L_d i_d + psi),  V = sqrt(v_d^2 + v_q^2), peak per phase;
                 w = p times the mechanical angular speed
    limits       i_d^2 + i_q^2 <= I_max^2 (the current of the inverter);  V <= V_dc / sqrt(3) (the end of the linear
                 range of the inverter with a zero-sequence signal). Without R the voltage limit is the ellipse
                 (L_d i_d + psi)^2 + (L_q i_q)^2 = (V / w)^2 with centre (-psi / L_d, 0) and half-axes V / (w L_d)
                 and V / (w L_q); the script finds the curve with R, numerically.
    MTPA         i_d = -I sin(beta), i_q = I cos(beta): dT/dbeta = 0 gives
                 sin(beta) = (-psi + sqrt(psi^2 + 8 (L_q - L_d)^2 I^2)) / (4 (L_q - L_d) I)
    weakening    above the base speed: the point of the current circle at which V equals the limit
    risk         back-EMF w psi, peak per phase; its line-to-line peak is sqrt(3) times that. With the inverter
                 switched off its diodes conduct once that peak exceeds the DC-link voltage.

Outputs (JSON)
    plane, mtpa, base_speed, at_speed, against_speed (one row per step of the interactive figure), design_table,
    high_speed

Validation performed by the script
    The MTPA angle found by a search equals the closed form of the lesson and that of the course drive
    (drive_design.pm_mtpa), and no other angle tried gives more torque. The point where the current circle meets the
    voltage limit, found here, is the largest torque that the course drive finds by searching the whole area inside
    both limits (drive_design.pm_capability): the search walks a grid, finds never more and, at every speed the
    lesson uses, at most 0.03 N m less. The torque and the power printed are those of the course drive. The two
    currents printed are the exact point where the circle meets the voltage limit (a bisection along the circle),
    not the grid point of that search, which can differ from it in the last digit printed. The torque of the exact
    pair is therefore up to 0.03 N m more than the torque printed beside it, which can show in the last digit
    (at 7500 rpm: 15.5 N m by the pair, 15.4 N m printed). Every point returned keeps both limits. The two ways of
    writing the back-EMF against the DC link give one ratio.

Limits
    A calculation on a model with constant, assumed parameters, not a measurement: no saturation (which changes L_q
    most and moves the MTPA angle), no iron loss, steady state, the fundamental only. What the DC link reaches after
    a trip depends on its capacitor and on what is connected to it; the script gives the voltage the machine offers.

Reproduce
    python labs/machines-and-drives/md_mtpa_field_weakening.py
    python labs/machines-and-drives/md_mtpa_field_weakening.py --speed 7000
    python labs/machines-and-drives/md_mtpa_field_weakening.py --torque 20
"""
from __future__ import annotations

import argparse
import functools
import math

import drive_design
import md_core as core
from md_core import q

drive = drive_design

MODEL = "aipe-academy-mtpa-and-field-weakening-1"
# Choices of presentation: which speeds the interactive figure steps through, which one the lesson teaches, and at
# which speed it shows the risk. Everything physical comes from the course drive.
STEP_SPEEDS = tuple(2500.0 + 500.0 * k for k in range(12))     # rpm
DEFAULT_SPEED = 5000.0                                         # rpm
RISK_SPEED = 9000.0                                            # rpm


def limit_current() -> float:
    return drive.pm_current_limit()


def limit_voltage() -> float:
    return drive.phase_voltage_limit()


def centre() -> float:
    """i_d of the point round which the voltage limit closes: -psi / L_d, the characteristic current."""
    return -drive.PM_FLUX / drive.PM_LD


def on_circle(angle: float, current: float) -> tuple[float, float]:
    """(i_d, i_q) of a current of the given peak value at an angle (rad) ahead of the q axis."""
    return -current * math.sin(angle) + 0.0, current * math.cos(angle) + 0.0


def mtpa_angle_formula(current: float) -> float:
    """The angle ahead of the q axis at which a current gives the most torque: the closed form of the lesson."""
    difference = drive.PM_LQ - drive.PM_LD
    return math.asin((-drive.PM_FLUX + math.sqrt(drive.PM_FLUX ** 2 + 8.0 * difference ** 2 * current ** 2)) / (4.0 * difference * current))


def mtpa_angle_search(current: float) -> float:
    """The same angle, found without the formula: where the torque along the circle stops rising."""
    low, high = 0.0, 0.5 * math.pi
    for _ in range(200):
        a, b = low + (high - low) / 3.0, high - (high - low) / 3.0
        low, high = (a, high) if drive.pm_torque(*on_circle(a, current)) < drive.pm_torque(*on_circle(b, current)) else (low, b)
    return 0.5 * (low + high)


def torque_parts(i_d: float, i_q: float) -> tuple[float, float]:
    """Magnet torque and reluctance torque of a pair of currents."""
    factor = 1.5 * drive.PM_POLE_PAIRS
    return factor * drive.PM_FLUX * i_q, factor * (drive.PM_LD - drive.PM_LQ) * i_d * i_q


def mtpa_current_for(torque: float) -> float:
    """The peak current whose MTPA pair gives a torque."""
    low, high = 0.0, limit_current()
    for _ in range(200):
        middle = 0.5 * (low + high)
        low, high = (middle, high) if drive.pm_torque(*drive.pm_mtpa(middle)) < torque else (low, middle)
    return 0.5 * (low + high)


def speed_without_resistance(i_d: float, i_q: float) -> float:
    """Speed in rpm at which a pair of currents needs all the voltage, the resistance left out: the ellipse."""
    omega = limit_voltage() / math.hypot(drive.PM_LQ * i_q, drive.PM_LD * i_d + drive.PM_FLUX)
    return drive.rpm(omega / drive.PM_POLE_PAIRS)


def voltage_limit_curve(speed_rpm: float, points: int = 72) -> list[tuple[float, float]]:
    """The voltage limit at a speed for i_q >= 0, as (i_d, i_q) from its right end to its left end, resistance included."""
    omega, limit, out = drive.pm_omega(speed_rpm), limit_voltage(), []
    for k in range(points + 1):
        angle = math.pi * k / points
        low, high = 0.0, 1.0
        while drive.pm_voltage(centre() + high * math.cos(angle), high * math.sin(angle), omega) < limit:
            high *= 2.0
        for _ in range(80):
            middle = 0.5 * (low + high)
            inside = drive.pm_voltage(centre() + middle * math.cos(angle), middle * math.sin(angle), omega) < limit
            low, high = (middle, high) if inside else (low, middle)
        out.append((centre() + low * math.cos(angle), low * math.sin(angle) + 0.0))
    return out


def largest_torque(speed_rpm: float) -> dict | None:
    """The pair on the current circle with the most torque that keeps the voltage limit; None where none keeps it.

    Below the base speed it is the MTPA pair. Above, the voltage along the circle falls from the MTPA pair towards
    the negative d axis, so the pair is where it meets the limit."""
    omega, current, limit = drive.pm_omega(speed_rpm), limit_current(), limit_voltage()
    low, high = mtpa_angle_formula(current), 0.5 * math.pi
    if drive.pm_voltage(*on_circle(low, current), omega) <= limit:
        angle, weakened = low, False
    elif drive.pm_voltage(*on_circle(high, current), omega) > limit:
        return None
    else:
        for _ in range(100):
            middle = 0.5 * (low + high)
            low, high = (middle, high) if drive.pm_voltage(*on_circle(middle, current), omega) > limit else (low, middle)
        angle, weakened = high, True
    i_d, i_q = on_circle(angle, current)
    return {"i_d": i_d, "i_q": i_q, "torque": drive.pm_torque(i_d, i_q), "angle": angle, "weakened": weakened}


def largest_speed() -> float:
    """Speed in rpm at which the whole current limit on the negative d axis just keeps the voltage limit, with resistance."""
    current = limit_current()
    omega = math.sqrt(limit_voltage() ** 2 - (drive.PM_RS * current) ** 2) / (drive.PM_FLUX - drive.PM_LD * current)
    return drive.rpm(omega / drive.PM_POLE_PAIRS)


@functools.lru_cache(maxsize=None)
def design_capability(speed_rpm: float) -> tuple[float, float, float]:
    """(torque, i_d, i_q) of the largest torque at a speed as the course drive finds it (a search of the whole area)."""
    found = drive.pm_capability(speed_rpm)
    return found["torque"], found["i_d"] + 0.0, found["i_q"] + 0.0


def power(torque: float, speed_rpm: float) -> float:
    return torque * speed_rpm * math.pi / 30.0


def speed_row(speed_rpm: float, close: bool = True) -> dict:
    """The operating point of largest torque at a speed: the course drive's torque, the exact pair of currents.

    The search of the course drive walks a grid of i_d, so it finds a little less than the point where the two
    limits meet, never more, and its currents are off in the last digit printed. The row therefore gives the torque
    and the power of the course drive and the currents of the exact point (`largest_torque`). `close` asks that the
    search comes within 0.03 N m and 0.03 A of that point, which holds at the speeds the lesson uses; close to the
    largest speed the curve is steep and the grid loses more."""
    omega = drive.pm_omega(speed_rpm)
    torque, i_d, i_q = design_capability(speed_rpm)
    mine = largest_torque(speed_rpm)
    reachable = mine is not None
    if reachable:
        core.check(torque <= mine["torque"] + 1e-9, "the course drive finds no more torque than the point where the limits meet")
        if close:
            core.check(mine["torque"] - torque < 0.03, "the point on the current circle is the largest torque of the course drive")
            core.check(abs(i_d - mine["i_d"]) < 0.03 and abs(i_q - mine["i_q"]) < 0.03, "and so are its currents")
        core.check(math.hypot(i_d, i_q) <= limit_current() * (1.0 + 1e-9), "the point of the course drive keeps the current limit")
        core.check(drive.pm_voltage(i_d, i_q, omega) <= limit_voltage() * (1.0 + 1e-6), "the point of the course drive keeps the voltage limit")
        i_d, i_q = mine["i_d"], mine["i_q"]                              # printed: the exact point
        core.check(abs(math.hypot(i_d, i_q) - limit_current()) < 1e-9, "the exact point lies on the current circle")
        core.check(drive.pm_voltage(i_d, i_q, omega) <= limit_voltage() * (1.0 + 1e-9), "the exact point keeps the voltage limit")
    else:
        core.check(torque == 0.0, "above the largest speed the course drive finds no torque either")
    return {"speed": q(speed_rpm, "rpm"), "frequency": q(omega / (2.0 * math.pi), "Hz"),
            "reachable": reachable, "field_weakening": bool(reachable and mine["weakened"]),
            "torque": q(torque, "N m"), "power": q(power(torque, speed_rpm), "W"),
            "torque_of_the_pair": q(mine["torque"] if reachable else 0.0, "N m"),
            "i_d": q(i_d, "A"), "i_q": q(i_q, "A"), "current": q(math.hypot(i_d, i_q), "A"),
            "current_angle": q(math.degrees(math.atan2(-i_d, i_q)) + 0.0 if reachable else 0.0, "deg"),
            "voltage": q(drive.pm_voltage(i_d, i_q, omega) if reachable else 0.0, "V"),
            "back_emf": q(omega * drive.PM_FLUX, "V"),
            "half_axis_d": q(limit_voltage() / (omega * drive.PM_LD), "A"), "half_axis_q": q(limit_voltage() / (omega * drive.PM_LQ), "A"),
            "limit_on_d_axis": q(voltage_limit_curve(speed_rpm, 2)[0][0], "A")}


def analyse(speed: float = DEFAULT_SPEED, torque: float = drive.PM_TORQUE) -> dict:
    core.positive("speed", speed)
    core.positive("torque", torque)
    rated, current, voltage = drive.pm_rated(), limit_current(), limit_voltage()
    if torque > rated["torque_mtpa"]:
        raise ValueError(f"torque must be at most the {rated['torque_mtpa']:.2f} N m of the current limit, got {torque!r}")
    factor = 1.5 * drive.PM_POLE_PAIRS

    # ---- most torque per ampere at the current limit: a search, the formula of the lesson, the course drive
    searched, formula = mtpa_angle_search(current), mtpa_angle_formula(current)
    i_d, i_q = on_circle(formula, current)
    core.check(abs(searched - formula) < 1e-6, "the search finds the angle of the formula")
    core.check(abs(i_d - rated["i_d_mtpa"]) < 1e-9 and abs(i_q - rated["i_q_mtpa"]) < 1e-9, "the MTPA pair is that of the course drive")
    best = drive.pm_torque(i_d, i_q)
    for k in range(0, 901):
        core.check(drive.pm_torque(*on_circle(math.radians(k / 10.0), current)) <= best * (1.0 + 1e-12), "no angle gives more torque")
    slope = -drive.PM_FLUX * math.sin(formula) + (drive.PM_LQ - drive.PM_LD) * current * math.cos(2.0 * formula)
    core.check(abs(slope) < 1e-12, "the torque does not change with the angle there")
    q_axis = drive.pm_torque(0.0, current)
    core.check(abs(q_axis - rated["torque_at_limit_id_zero"]) < 1e-12, "the torque on the q axis is that of the course drive")
    magnet, reluctance = torque_parts(i_d, i_q)

    # ---- the same torque with less current
    q_current = torque / (factor * drive.PM_FLUX)
    mtpa_current = mtpa_current_for(torque)
    t_d, t_q = drive.pm_mtpa(mtpa_current)
    core.check(abs(drive.pm_torque(t_d, t_q) - torque) < 1e-9, "the MTPA pair gives the torque asked for")
    core.check(mtpa_current <= q_current, "and needs no more current than the q axis alone")

    # ---- base speeds: where a pair of currents needs all the voltage
    base = {"q_axis": drive.pm_base_speed(0.0, q_current), "mtpa": drive.pm_base_speed(t_d, t_q), "limit": drive.pm_base_speed(i_d, i_q)}
    for (a, b), found in (((0.0, q_current), base["q_axis"]), ((t_d, t_q), base["mtpa"]), ((i_d, i_q), base["limit"])):
        core.check(abs(drive.pm_voltage(a, b, drive.pm_omega(found)) - voltage) < 1e-6, "at its base speed a pair needs all the voltage")
        core.check(found < speed_without_resistance(a, b), "the resistance lowers the base speed")
    if torque == drive.PM_TORQUE:
        core.check(abs(base["q_axis"] - rated["base_speed"]) < 1e-9, "the base speed at rated torque is that of the course drive")
    core.check(abs(base["limit"] - rated["base_speed_at_limit"]) < 1e-9, "the base speed at the current limit is that of the course drive")
    no_current = voltage / drive.PM_FLUX                                 # rad/s electrical: the back-EMF alone is the limit

    # ---- above the base speed
    rows = [speed_row(s) for s in STEP_SPEEDS]
    torques = [row["torque"]["value"] for row in rows]
    core.check(all(a >= b for a, b in zip(torques, torques[1:])), "the largest torque never rises with the speed")
    here = speed_row(speed, close=speed in STEP_SPEEDS)
    top = largest_speed()
    core.check(top < rated["no_load_speed_limit"] < top * 1.001, "the resistance moves the largest speed by less than a thousandth")
    core.check(-centre() > current, "the centre of the voltage limit lies outside the current circle")
    core.check(largest_torque(top * 0.9999) is not None and largest_torque(top * 1.0001) is None, "beyond the largest speed no pair keeps both limits")

    # ---- the back-EMF against the DC link
    omega = drive.pm_omega(RISK_SPEED)
    emf = omega * drive.PM_FLUX
    v_dc = drive.INVERTER.v_dc
    ratio = emf * math.sqrt(3.0) / v_dc
    core.check(abs(ratio - emf / voltage) < 1e-12, "line-to-line peak over the DC link is the phase peak over the phase limit")
    risk = speed_row(RISK_SPEED)
    core.check(risk["reachable"] and RISK_SPEED < top, "the speed of the risk is one the drive can hold")
    held = drive.pm_voltage(risk["i_d"]["value"], risk["i_q"]["value"], omega)

    return {
        "model": MODEL,
        "validation_status": "analytical-example; assumed design data, not a measurement",
        "inputs": {"speed": q(speed, "rpm"), "torque": q(torque, "N m"), "pole_pairs": drive.PM_POLE_PAIRS, "flux": q(drive.PM_FLUX, "Wb"),
                   "ld": q(drive.PM_LD, "H"), "lq": q(drive.PM_LQ, "H"), "rs": q(drive.PM_RS, "Ohm"),
                   "rated_torque": q(drive.PM_TORQUE, "N m"), "rated_speed": q(drive.PM_SPEED, "rpm"),
                   "current_limit": q(current, "A"), "current_limit_rms": q(current / math.sqrt(2.0), "A"),
                   "voltage_limit": q(voltage, "V"), "dc_link_voltage": q(v_dc, "V"),
                   "inverter_power": q(drive.INVERTER.power, "W"), "inverter_voltage": q(drive.INVERTER.v_ll_rms, "V")},
        "plane": {"note": "i_d horizontal, i_q vertical, peak values; the voltage limit closes round (centre_i_d, 0)",
                  "current_limit_radius": q(current, "A"), "characteristic_current": q(-centre(), "A"), "centre_i_d": q(centre(), "A"),
                  "characteristic_current_over_limit": q(-centre() / current, "1"),
                  "half_axis_d": here["half_axis_d"], "half_axis_q": here["half_axis_q"],
                  "limit_on_d_axis": here["limit_on_d_axis"],
                  "limit_on_d_axis_without_resistance": q(centre() + here["half_axis_d"]["value"], "A")},
        "mtpa": {
            "at_limit": {"current": q(current, "A"), "angle": q(math.degrees(formula), "deg"), "i_d": q(i_d, "A"), "i_q": q(i_q, "A"),
                         "torque": q(best, "N m"), "magnet_torque": q(magnet, "N m"), "reluctance_torque": q(reluctance, "N m"),
                         "torque_q_axis_alone": q(q_axis, "N m"), "gain": q(best / q_axis - 1.0, "1")},
            "at_torque": {"torque": q(torque, "N m"), "current_q_axis_alone": q(q_current, "A"), "current": q(mtpa_current, "A"),
                          "i_d": q(t_d + 0.0, "A"), "i_q": q(t_q, "A"), "angle": q(math.degrees(math.atan2(-t_d, t_q)) + 0.0, "deg"),
                          "current_saved": q(1.0 - mtpa_current / q_current, "1"),
                          "copper_loss_saved": q(1.0 - (mtpa_current / q_current) ** 2, "1")},
        },
        "base_speed": {
            "note": "the speed at which a pair of currents needs all the voltage, resistance included",
            "at_torque_q_axis_alone": q(base["q_axis"], "rpm"), "at_torque_mtpa": q(base["mtpa"], "rpm"), "at_current_limit_mtpa": q(base["limit"], "rpm"),
            "at_torque_q_axis_alone_without_resistance": q(speed_without_resistance(0.0, q_current), "rpm"),
            "with_no_current": q(drive.rpm(no_current / drive.PM_POLE_PAIRS), "rpm"),
        },
        "at_speed": here,
        "against_speed": rows,
        "design_table": [dict(speed_row(s), note="a speed of the table of the course drive") for s in drive.PM_SPEEDS],
        "high_speed": {
            "speed": q(RISK_SPEED, "rpm"), "back_emf_peak": q(emf, "V"), "back_emf_line_to_line_peak": q(emf * math.sqrt(3.0), "V"),
            "dc_link_voltage": q(v_dc, "V"), "back_emf_over_dc_link": q(ratio, "1"),
            "torque": risk["torque"], "power": risk["power"], "i_d": risk["i_d"], "i_q": risk["i_q"], "voltage_held": q(held, "V"),
            "voltage_held_line_to_line_peak": q(held * math.sqrt(3.0), "V"),
            "speed_at_which_back_emf_reaches_dc_link": q(drive.rpm(no_current / drive.PM_POLE_PAIRS), "rpm"),
            "largest_speed": q(top, "rpm"), "largest_speed_without_resistance": q(rated["no_load_speed_limit"], "rpm"),
        },
        "assumptions": [core.ASSUMED,
                        "dq quantities are peak values with the amplitude-invariant scaling; the d axis lies on the rotor flux; motor convention; steady state.",
                        "The current limit is the current of the inverter; the voltage limit is the end of its linear range with a zero-sequence signal, V_dc / sqrt(3) peak per phase.",
                        "Torque and power are those of the air gap: the model holds no iron loss and no friction.",
                        "The largest torque and its power at a speed are the course drive's search of the area inside both limits; this lab checks them against the point where the two limits meet.",
                        "The currents i_d and i_q of that point are the exact intersection of the current circle and the voltage limit, not the grid point of the search; the torque of the exact pair (torque_of_the_pair) is at most 0.03 N m more than the torque given, which can differ in the last digit printed."],
        "limitations": core.LIMITATIONS + ["Constant inductances and flux linkage: no saturation, which in a real machine changes L_q and the MTPA angle; the fundamental only.",
                                           "The back-EMF is what the machine offers the diodes of an inverter that has stopped switching; what the DC link then reaches depends on its capacitor and on what is connected to it."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--speed", type=float, default=DEFAULT_SPEED, help="speed in rpm (default: %(default)s)")
    parser.add_argument("--torque", type=float, default=drive.PM_TORQUE, help="torque in N m (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.speed, args.torque)


if __name__ == "__main__":
    core.run_cli(main)
