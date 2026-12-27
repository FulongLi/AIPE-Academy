"""Lab - Volts-per-hertz control: the induction machine of the course drive at another frequency.

Purpose
    An inverter can give the induction machine any frequency, and with it any synchronous speed. The script asks
    what voltage must go with the frequency. It computes the flux of the machine (the voltage across the magnetising
    branch per hertz, relative to the rated point) with the voltage in proportion to the frequency, the boost that
    the stator resistance asks for and what it restores, the torque-speed curve and the speed on the fan load at
    twelve frequencies, the region above the rated frequency, where the voltage stays at the rated value of the
    machine, and by how much the speed lies below the command at a load.

Inputs (the defaults are the course drive, labs/machines-and-drives/drive_design.py)
    --frequency    the frequency the worked example is computed at, in hertz, within the range of the interactive
                   figure: from a tenth of the rated frequency to 1.2 times it (default: half the rated frequency)
    --load-share   share of the rated air-gap torque that friction and fan together ask for at rated speed, at most 1
                   and large enough to leave the fan a part beside the friction (default: that of the design)

Model
    circuit       one phase of the star equivalent, as in labs/machines-and-drives/md_induction_torque.py, whose
                  functions for the torque, the breakdown and the whole circuit this script uses at another voltage
                  and frequency. Voltages are line-to-line RMS, currents RMS line currents, torques air-gap torques.
    flux          E = V_phase - (R_s + jX_ls) I is the voltage across the magnetising branch, and E / f is
                  proportional to the flux of the air gap. It is given relative to its value at the rated point.
    plain law     V = (V_rated / f_rated) f up to the rated frequency, V_rated above it
    boost         the voltage that keeps the flux at its rated value when the machine gives its rated torque. With
                  the same flux and the same slip frequency the currents are those of the rated point, and E and the
                  drop over X_ls follow the frequency while the drop over R_s does not:
                      V_phase(f) = | (f / f_rated) (V_phase,rated - R_s I_rated) + R_s I_rated |      (phasors)
                  with I_rated the current in the stator winding at the rated point (the line current less the
                  current of the core-loss resistance). Above the rated frequency: V_rated. The figures use this law.
    fixed boost   for comparison, the classical open-loop setting: R_s times the rated line current, added to the
                  plain law in magnitude and limited to V_rated
    load          the fan of the course drive, as the design defines it: friction and fan together reach the load
                  share of the rated air-gap torque at the rated speed. The friction is the friction and windage of
                  the machine itself, 75 W at rated speed in the design, taken as a constant torque (that power over
                  the rated speed) at every speed; the fan adds k w^2 with k = drive_design.fan_coefficient(rated
                  air-gap torque, friction torque, rated speed). The operating point is where the air-gap torque
                  equals the two together.
    limit         the inverter of the course could give more voltage than the machine is rated for; the control
                  holds the rated voltage of the machine above the rated frequency

Outputs (JSON)
    law, rated, at_frequency (plain, boosted and fixed boost: voltage, breakdown, the point on the fan, the point
    at rated torque), against_frequency (one row per step of the interactive figure), flux_against_frequency,
    above_rated, open_loop

Validation performed by the script
    The circuit of this script gives the stator current of md_induction_torque.point and of the course drive. With
    the boost the flux at rated torque is the rated flux and the slip speed is that of the rated point at every
    frequency up to the rated one; at the rated frequency the boosted voltage is the rated voltage. Every operating
    point balances the torques, lies on the stable side of the breakdown and is stable against the load. At the
    rated speed friction and fan together ask for the load share of the rated air-gap torque, and the coefficient
    of the fan is that of drive_design.fan_coefficient.

Limits
    A calculation on a linear circuit in steady state with constant, assumed parameters, not a measurement. No
    saturation: where the script reports a flux above the rated flux, a real machine saturates and draws far more
    magnetising current than the script says. No answer in time: how the machine follows a step of the frequency
    is not in this model. No harmonics of the inverter and no change of the losses with frequency.

Reproduce
    python labs/machines-and-drives/md_volts_per_hertz.py
    python labs/machines-and-drives/md_volts_per_hertz.py --frequency 10
    python labs/machines-and-drives/md_volts_per_hertz.py --load-share 0.4
"""
from __future__ import annotations

import argparse
import functools
import math

import drive_design
import md_core as core
import md_induction_torque as curve
from md_core import q

drive = drive_design

MODEL = "aipe-academy-volts-per-hertz-control-1"
FREQUENCIES = tuple(drive.IM_FREQUENCY * k / 10.0 for k in range(1, 13))   # the twelve steps of the interactive figure
TAUGHT_FREQUENCY = drive.IM_FREQUENCY / 2.0                                # the step the lesson teaches
LOWEST, HIGHEST = FREQUENCIES[0], FREQUENCIES[-1]                          # the range of the worked example
FURTHEST = 2.0 * drive.IM_FREQUENCY       # where the curve of the largest torque above the rated frequency ends
ROOT3 = math.sqrt(3.0)


@functools.lru_cache(maxsize=None)
def rated_point() -> dict:
    """The rated point of the course drive (computed once)."""
    return drive.im_rated()


# ----------------------------------------------------------------------------- the circuit and its flux
def winding(slip: float, voltage: float, frequency: float) -> tuple[complex, complex]:
    """Current in the stator winding and voltage across the magnetising branch (per phase, RMS, phase voltage real)."""
    w = 2.0 * math.pi * frequency
    v_phase = voltage / ROOT3
    stator, magnetising = complex(drive.IM_RS, w * drive.IM_LLS), complex(0.0, w * drive.IM_LM)
    rotor = complex(drive.IM_RR / slip, w * drive.IM_LLR)
    current = v_phase / (stator + rotor * magnetising / (rotor + magnetising))
    return current, v_phase - current * stator


@functools.lru_cache(maxsize=None)
def rated_phasors() -> tuple[complex, complex]:
    return winding(rated_point()["slip"], drive.IM_VOLTAGE, drive.IM_FREQUENCY)


def flux(slip: float, voltage: float, frequency: float) -> float:
    """Flux of the air gap relative to the rated point: the voltage across the magnetising branch per hertz."""
    return abs(winding(slip, voltage, frequency)[1]) / frequency / (abs(rated_phasors()[1]) / drive.IM_FREQUENCY)


# ----------------------------------------------------------------------------- the three laws of the voltage
def volts_per_hertz() -> float:
    return drive.IM_VOLTAGE / drive.IM_FREQUENCY


def plain_voltage(frequency: float) -> float:
    return min(drive.IM_VOLTAGE, volts_per_hertz() * frequency)


def boosted_voltage(frequency: float) -> float:
    """The voltage that keeps the rated flux at the rated torque; the rated voltage above the rated frequency."""
    if frequency >= drive.IM_FREQUENCY:
        return drive.IM_VOLTAGE
    drop = drive.IM_RS * rated_phasors()[0]
    return ROOT3 * abs(frequency / drive.IM_FREQUENCY * (drive.IM_VOLTAGE / ROOT3 - drop) + drop)


def fixed_boost() -> float:
    """R_s times the rated line current, as a line-to-line voltage."""
    return ROOT3 * drive.IM_RS * rated_point()["stator_current"]


def fixed_boost_voltage(frequency: float) -> float:
    return min(drive.IM_VOLTAGE, volts_per_hertz() * frequency + fixed_boost())


LAWS = {"plain": plain_voltage, "boosted": boosted_voltage, "fixed_boost": fixed_boost_voltage}


# ----------------------------------------------------------------------------- the load
def friction_torque() -> float:
    """Friction and windage as a constant torque: its power in the design over the rated speed."""
    return drive.IM_FRICTION_LOSS / rated_point()["speed"]


def fan_coefficient(load_share: float = drive.LOAD_SHARE) -> float:
    """k of the load torque friction + k w^2 that reaches the load share of the rated air-gap torque at rated speed."""
    rated = rated_point()
    design = drive.fan_coefficient(rated["torque"], friction_torque(), rated["speed"])
    return design + (load_share - drive.LOAD_SHARE) * rated["torque"] / rated["speed"] ** 2


def fan_torque(omega: float, load_share: float = drive.LOAD_SHARE) -> float:
    """What the air-gap torque must balance at a speed: friction and windage and the fan."""
    return fan_coefficient(load_share) * omega ** 2 + friction_torque()


def rpm_of(slip: float, frequency: float) -> float:
    return drive.rpm(drive.im_synchronous_speed(frequency) * (1.0 - slip)) + 0.0


# ----------------------------------------------------------------------------- operating points
def bisect(function, low: float, high: float) -> float:
    """The zero of a function that is negative at low and not negative at high."""
    for _ in range(200):
        middle = 0.5 * (low + high)
        low, high = (middle, high) if function(middle) < 0.0 else (low, middle)
    return 0.5 * (low + high)


def slip_at_load(voltage: float, frequency: float, load) -> float | None:
    """Slip on the stable side of the breakdown at which the air-gap torque equals load(speed); None if there is none."""
    top = curve.breakdown(voltage=voltage, frequency=frequency)["slip"]
    w_s = drive.im_synchronous_speed(frequency)

    def surplus(slip: float) -> float:
        return curve.torque(slip, voltage=voltage, frequency=frequency) - load(w_s * (1.0 - slip))

    if surplus(top) < 0.0:
        return None
    return bisect(surplus, 1e-9, top)


def slip_at_current(voltage: float, frequency: float, current: float) -> float | None:
    """Slip on the stable side of the breakdown at which the line current is the given one; None if it is always more."""
    top = curve.breakdown(voltage=voltage, frequency=frequency)["slip"]

    def surplus(slip: float) -> float:
        return curve.point(slip, voltage=voltage, frequency=frequency)["stator_current"] - current

    if surplus(1e-9) >= 0.0 or surplus(top) < 0.0:
        return None
    return bisect(surplus, 1e-9, top)


def state(slip: float, voltage: float, frequency: float) -> dict:
    at = curve.point(slip, voltage=voltage, frequency=frequency)
    rated = rated_point()
    sync = drive.rpm(drive.im_synchronous_speed(frequency))
    return {"slip": q(slip, "1"), "speed": q(rpm_of(slip, frequency), "rpm"), "slip_speed": q(sync * slip, "rpm"),
            "torque": q(at["torque"], "N m"), "current": q(at["stator_current"], "A"),
            "current_over_rated": q(at["stator_current"] / rated["stator_current"], "1"),
            "flux": q(flux(slip, voltage, frequency), "1"),
            "shaft_power": q((at["torque"] - friction_torque()) * at["speed"], "W")}


def on_fan(voltage: float, frequency: float, load_share: float) -> dict:
    slip = slip_at_load(voltage, frequency, lambda omega: fan_torque(omega, load_share))
    core.check(slip is not None, "the fan load meets the curve on its stable side")
    at = state(slip, voltage, frequency)
    omega = drive.im_synchronous_speed(frequency) * (1.0 - slip)
    core.check(abs(at["torque"]["value"] - fan_torque(omega, load_share)) < 1e-9 * rated_point()["torque"], "the torques balance on the fan")
    # Stable (lesson 6): a little faster, the load asks for more than the machine gives.
    step = 1e-6
    core.check(curve.torque(slip - step, voltage=voltage, frequency=frequency)
               < fan_torque(drive.im_synchronous_speed(frequency) * (1.0 - slip + step), load_share), "the point on the fan is stable")
    return at


def at_rated_torque(voltage: float, frequency: float) -> dict:
    slip = slip_at_load(voltage, frequency, lambda omega: rated_point()["torque"])
    if slip is None:
        return {"reached": False, "note": "the breakdown torque at this voltage and frequency is less than the rated torque"}
    return dict(state(slip, voltage, frequency), reached=True)


def case(law: str, frequency: float, load_share: float) -> dict:
    voltage = LAWS[law](frequency)
    top = curve.breakdown(voltage=voltage, frequency=frequency)
    return {"voltage": q(voltage, "V"), "voltage_above_plain": q(voltage - plain_voltage(frequency) + 0.0, "V"),
            "breakdown_torque": q(top["torque"], "N m"), "breakdown_slip": q(top["slip"], "1"),
            "breakdown_speed": q(rpm_of(top["slip"], frequency), "rpm"),
            "breakdown_over_rated_frequency": q(top["torque"] / drive.im_breakdown()["torque"], "1"),
            "fan": on_fan(voltage, frequency, load_share), "rated_torque": at_rated_torque(voltage, frequency)}


def row(frequency: float, load_share: float) -> dict:
    """One step of the interactive figure: the curve with the boost, the point on the fan, the curve without."""
    boosted, plain = case("boosted", frequency, load_share), case("plain", frequency, load_share)
    return {"frequency": q(frequency, "Hz"), "synchronous_speed": q(drive.rpm(drive.im_synchronous_speed(frequency)), "rpm"),
            "voltage": boosted["voltage"], "plain_voltage": plain["voltage"],
            "breakdown_torque": boosted["breakdown_torque"], "breakdown_speed": boosted["breakdown_speed"],
            "plain_breakdown_torque": plain["breakdown_torque"],
            "speed": boosted["fan"]["speed"], "slip": boosted["fan"]["slip"], "slip_speed": boosted["fan"]["slip_speed"],
            "torque": boosted["fan"]["torque"], "current": boosted["fan"]["current"],
            "current_over_rated": boosted["fan"]["current_over_rated"], "flux": boosted["fan"]["flux"],
            "plain_flux": plain["fan"]["flux"], "plain_speed": plain["fan"]["speed"],
            "rated_torque_slip_speed": boosted["rated_torque"].get("slip_speed"),
            "rated_torque_flux": boosted["rated_torque"].get("flux")}


def at_rated_current(frequency: float) -> dict:
    """What the machine gives at its rated current with the boosted law: the torque it can hold for good."""
    voltage = boosted_voltage(frequency)
    slip = slip_at_current(voltage, frequency, rated_point()["stator_current"])
    core.check(slip is not None, "the rated current lies on the stable side of the curve")
    at = state(slip, voltage, frequency)
    top = curve.breakdown(voltage=voltage, frequency=frequency)
    return {"frequency": q(frequency, "Hz"), "voltage": q(voltage, "V"), "torque": at["torque"], "speed": at["speed"], "flux": at["flux"],
            "shaft_power": at["shaft_power"], "breakdown_torque": q(top["torque"], "N m"),
            "breakdown_over_rated_frequency": q(top["torque"] / drive.im_breakdown()["torque"], "1"),
            "frequency_ratio_squared": q((drive.IM_FREQUENCY / frequency) ** 2, "1")}


def analyse(frequency: float = TAUGHT_FREQUENCY, load_share: float = drive.LOAD_SHARE) -> dict:
    core.within("frequency", frequency, LOWEST, HIGHEST)
    core.finite("load-share", load_share)
    rated = rated_point()
    if not friction_torque() / rated["torque"] < load_share <= 1.0:
        raise ValueError(f"load-share must be at most 1 and above the share of friction and windage alone, got {load_share!r}")
    i_rated, e_rated = rated_phasors()
    sync_rated = drive.rpm(drive.im_synchronous_speed())
    rated_slip_speed = sync_rated * rated["slip"]

    # The circuit of this script is that of the lesson before and of the course drive.
    for slip in curve.CHECK_SLIPS:
        for f in (LOWEST, TAUGHT_FREQUENCY, drive.IM_FREQUENCY, HIGHEST, FURTHEST):
            voltage = boosted_voltage(f)
            mine = abs(winding(slip, voltage, f)[0] + voltage / ROOT3 / drive.IM_CORE_RESISTANCE)
            core.check(abs(mine - curve.point(slip, voltage=voltage, frequency=f)["stator_current"]) < 1e-9 * mine, "the current is that of the lesson before")
            core.check(abs(curve.torque(slip, voltage=voltage, frequency=f) - drive.im_point(slip, voltage, f)["torque"]) < 1e-9 * rated["torque"],
                       "the torque is that of the course drive")
    core.check(abs(flux(rated["slip"], drive.IM_VOLTAGE, drive.IM_FREQUENCY) - 1.0) < 1e-12, "the flux is 1 at the rated point")
    core.check(abs(boosted_voltage(drive.IM_FREQUENCY) - drive.IM_VOLTAGE) < 1e-9, "at the rated frequency the boosted voltage is the rated voltage")
    core.check(abs(fan_torque(rated["speed"], load_share) - load_share * rated["torque"]) < 1e-9, "friction and fan ask for their share at rated speed")
    core.check(abs(fan_coefficient() - drive.fan_coefficient(rated["torque"], friction_torque(), rated["speed"])) < 1e-15, "the fan is that of the design")
    core.check(abs(rated["torque"] - friction_torque() - rated["shaft_torque"]) < 1e-9, "friction and windage is the difference of the two rated torques")
    # With the boost the flux at rated torque is the rated flux and the slip speed is that of the rated point.
    for f in FREQUENCIES:
        if f <= drive.IM_FREQUENCY:
            held = at_rated_torque(boosted_voltage(f), f)
            core.check(held["reached"] and abs(held["flux"]["value"] - 1.0) < 1e-9, "the boost holds the rated flux at rated torque")
            core.check(abs(held["slip_speed"]["value"] - rated_slip_speed) < 1e-6, "the slip speed at rated torque is that of the rated point")
            core.check(boosted_voltage(f) >= plain_voltage(f) - 1e-9, "the boost adds voltage")

    here = {law: case(law, frequency, load_share) for law in LAWS}
    rows = [row(f, load_share) for f in FREQUENCIES]
    for r in rows:
        core.check(r["torque"]["value"] < r["breakdown_torque"]["value"], "the point on the fan lies below the breakdown torque")

    # The flux against the frequency, for the figure of the boost: at rated torque without the boost (from the lowest
    # frequency at which the rated torque is reached), and on the fan with and without it.
    def reaches(f: float) -> float:
        return curve.breakdown(voltage=plain_voltage(f), frequency=f)["torque"] - rated["torque"]

    least = bisect(reaches, LOWEST / 5.0, drive.IM_FREQUENCY) if reaches(LOWEST / 5.0) < 0.0 else LOWEST / 5.0
    points = 45
    grid = [LOWEST + (drive.IM_FREQUENCY - LOWEST) * k / points for k in range(points + 1)]
    start = least * 1.0001                                       # the curve is steep at its start: closer points there
    plain_rated = [(f, at_rated_torque(plain_voltage(f), f)["flux"]["value"])
                   for f in (start + (drive.IM_FREQUENCY - start) * (k / 60.0) ** 2 for k in range(61))]
    fan_boosted = [(f, on_fan(boosted_voltage(f), f, load_share)["flux"]["value"]) for f in grid]
    fan_plain = [(f, on_fan(plain_voltage(f), f, load_share)["flux"]["value"]) for f in grid]

    # Above the rated frequency: the voltage stays, the flux and the breakdown torque fall.
    above = [at_rated_current(f) for f in (drive.IM_FREQUENCY,) + tuple(f for f in FREQUENCIES if f > drive.IM_FREQUENCY) + (FURTHEST,)]
    span = [at_rated_current(LOWEST + (FURTHEST - LOWEST) * k / 95.0) for k in range(96)]
    fan_limit = bisect(lambda f: on_fan(boosted_voltage(f), f, load_share)["current"]["value"] - rated["stator_current"], drive.IM_FREQUENCY, HIGHEST) \
        if on_fan(boosted_voltage(HIGHEST), HIGHEST, load_share)["current"]["value"] > rated["stator_current"] else None

    fan_here, held_here = here["boosted"]["fan"], here["boosted"]["rated_torque"]
    sync_here = drive.rpm(drive.im_synchronous_speed(frequency))
    limit = drive.phase_voltage_limit() * math.sqrt(1.5)
    return {
        "model": MODEL,
        "validation_status": "analytical-example; assumed design data, not a measurement",
        "inputs": {"frequency": q(frequency, "Hz"), "load_share": q(load_share, "1"), "rated_voltage": q(drive.IM_VOLTAGE, "V"),
                   "rated_frequency": q(drive.IM_FREQUENCY, "Hz"), "rated_power": q(drive.IM_POWER, "W"), "poles": 2 * drive.IM_POLE_PAIRS,
                   "stator_resistance": q(drive.IM_RS, "Ohm"), "synchronous_speed": q(sync_here, "rpm"),
                   "rated_synchronous_speed": q(sync_rated, "rpm"), "frequency_over_rated": q(frequency / drive.IM_FREQUENCY, "1")},
        "law": {"volts_per_hertz": q(volts_per_hertz(), "V/Hz"),
                "inverter_voltage_limit": q(limit, "V"), "inverter_limit_over_rated_voltage": q(limit / drive.IM_VOLTAGE, "1"),
                "boost": "the voltage that keeps the rated flux at the rated torque: |(f / f_rated)(V_phase - R_s I) + R_s I| with the phasors of the rated point",
                "resistive_drop_at_rated_point": q(ROOT3 * drive.IM_RS * abs(i_rated), "V"),
                "boost_estimate": {"note": "the part of the resistive drop in phase with the voltage, times (1 - f / f_rated)",
                                   "value": q(ROOT3 * drive.IM_RS * i_rated.real * (1.0 - min(frequency / drive.IM_FREQUENCY, 1.0)), "V")},
                "fixed_boost": q(fixed_boost(), "V")},
        "rated": {"slip": q(rated["slip"], "1"), "speed": q(drive.rpm(rated["speed"]), "rpm"), "slip_speed": q(rated_slip_speed, "rpm"),
                  "current": q(rated["stator_current"], "A"), "winding_current": q(abs(i_rated), "A"), "power_factor": q(rated["power_factor"], "1"),
                  "torque": q(rated["torque"], "N m"), "shaft_torque": q(rated["shaft_torque"], "N m"),
                  "air_gap_voltage": q(abs(e_rated) * ROOT3, "V"), "breakdown_torque": q(drive.im_breakdown()["torque"], "N m"),
                  "friction_and_windage_torque": q(friction_torque(), "N m"), "fan_coefficient": q(fan_coefficient(load_share), "N m s2/rad2"),
                  "load_torque_at_rated_speed": q(load_share * rated["torque"], "N m")},
        "at_frequency": here,
        "against_frequency": rows,
        "flux_against_frequency": {"least_frequency_for_rated_torque_without_boost": q(least, "Hz"),
                                   "at_rated_torque_without_boost": [{"frequency": q(f, "Hz"), "flux": q(x, "1")} for f, x in plain_rated],
                                   "on_the_fan_with_boost": [{"frequency": q(f, "Hz"), "flux": q(x, "1")} for f, x in fan_boosted],
                                   "on_the_fan_without_boost": [{"frequency": q(f, "Hz"), "flux": q(x, "1")} for f, x in fan_plain]},
        "above_rated": {"note": "at the rated current, with the rated voltage of the machine above the rated frequency",
                        "points": above, "curve": span,
                        "fan_reaches_rated_current_at": None if fan_limit is None else q(fan_limit, "Hz")},
        "open_loop": {"note": "the speed lies below the synchronous speed of the commanded frequency by the slip, which the load sets",
                      "synchronous_speed": q(sync_here, "rpm"), "speed_on_fan": fan_here["speed"], "below_command_on_fan": fan_here["slip_speed"],
                      "speed_at_rated_torque": held_here.get("speed"), "below_command_at_rated_torque": held_here.get("slip_speed"),
                      "share_of_command_at_rated_torque": None if not held_here["reached"] else q(held_here["slip_speed"]["value"] / sync_here, "1"),
                      "speed_change_from_fan_to_rated_torque": None if not held_here["reached"]
                      else q(held_here["speed"]["value"] - fan_here["speed"]["value"], "rpm")},
        "assumptions": [core.ASSUMED,
                        "One phase of the star equivalent with constant parameters; voltages are line-to-line RMS, currents RMS line currents, torques air-gap torques.",
                        "The load is the fan of the course drive as the design defines it: friction and fan together reach the load share of the rated "
                        "air-gap torque at the rated speed. The friction is the friction and windage of the machine, a constant torque (its power in the "
                        "design over the rated speed); the fan adds a torque with the square of the speed.",
                        "The boost is the voltage that keeps the rated flux at the rated torque; above the rated frequency the voltage is the rated voltage of the machine.",
                        "The flux is the voltage across the magnetising branch per hertz, relative to the rated point."],
        "limitations": core.LIMITATIONS + ["A linear circuit in steady state: no saturation, so a flux above the rated flux is what the linear circuit gives and "
                                           "not what a real machine reaches; no answer in time to a change of the frequency; no harmonics of the inverter."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--frequency", type=float, default=TAUGHT_FREQUENCY, help="frequency of the worked example in hertz (default: %(default)s)")
    parser.add_argument("--load-share", type=float, default=drive.LOAD_SHARE, help="share of the rated air-gap torque that friction and fan ask for at rated speed (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.frequency, args.load_share)


if __name__ == "__main__":
    core.run_cli(main)
