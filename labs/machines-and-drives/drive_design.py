"""The course drive: the three machines that every lesson of Electric Machines and Drives computes with.

Purpose
-------
The lessons of Electric Machines and Drives share three machines and one inverter. This module holds every number of
them once, so that no two lessons can disagree: a lab of a lesson imports the machines from here and never restates
them. It is a library with a table: `python labs/machines-and-drives/drive_design.py` prints the design, `--json`
prints it as data. The same table stands in docs/course-plans/machines-and-drives.md, and a test holds the two equal.

What it holds (all of it assumed and describing no product)
-----------------------------------------------------------
    the inverter   the three-phase inverter of the course (labs/power-electronics/inverter_core.py): 800 V DC link,
                   10 kW, 16 A; it feeds each of the machines in turn
    DC machine     separately excited, 400 V armature, 16 A: the simplest plant, for the first complete drive
                   (two legs of the inverter as a four-quadrant chopper)
    induction      7.5 kW, 400 V, 50 Hz, four poles, star: per-phase equivalent circuit, volts-per-hertz and
    machine        rotor-flux-oriented control
    PM machine     interior permanent magnets, eight poles, 30 N m at 3000 rpm: dq model, field-oriented control,
                   maximum torque per ampere and field weakening
    transformer    T1 of the course network (labs/power-systems/network_design.py): 100 kVA, 11 kV / 400 V
    load           a fan on each machine: friction plus a torque that grows with the square of speed and reaches
                   80 % of the rated torque at rated speed, so that a drive has torque left to accelerate with
    limits         the drive holds the current of the DC machine and of the induction machine to their rated
                   current, and the current of the PM machine to the current of the inverter

What is assumed
---------------
Every parameter is representative and assumed. None is a manufacturer's value or a nameplate, and none is taken from a
standard. Nothing here is a measurement.

Conventions
-----------
SI units. Voltages of the AC machines are line-to-line RMS unless a phase quantity is named; equivalent-circuit
parameters are per phase of the star equivalent, rotor quantities referred to the stator. Torques of the induction
machine are air-gap torques unless the shaft is named. dq quantities are peak values with the amplitude-invariant
scaling of the inverter lessons. The d axis lies on the rotor flux (in the inverter lessons it lies on the source
voltage). Motor convention:
    v_d = R i_d + L_d di_d/dt - w L_q i_q        v_q = R i_q + L_q di_q/dt + w (L_d i_d + psi)
    T = 1.5 p (psi i_q + (L_d - L_q) i_d i_q)    w = p times the mechanical angular speed
"""
from __future__ import annotations

import argparse
import cmath
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "power-systems"))
import inverter_core  # noqa: E402  (the inverter of the course)
import network_design  # noqa: E402  (T1, the transformer of the transformer lesson)

MODEL = "aipe-academy-course-drive-1"

# ----------------------------------------------------------------------------- the inverter
INVERTER = inverter_core.OperatingPoint()        # 800 V DC link, 400 V, 50 Hz, 10 kW at power factor 0.9, 201 pulses
CURRENT_LOOP_CROSSOVER = INVERTER.f_sw / 20.0    # Hz, the crossover of the dq current loop of the inverter lessons
SPEED_LOOP_CROSSOVER = CURRENT_LOOP_CROSSOVER / 10.0   # Hz, one decade below the current loop

# ----------------------------------------------------------------------------- the DC machine
DC_VOLTAGE = 400.0               # V, rated armature voltage
DC_CURRENT = 16.0                # A, rated armature current
DC_RESISTANCE = 1.5              # Ohm, armature
DC_INDUCTANCE = 20e-3            # H, armature
DC_CONSTANT = 2.4                # V s/rad = N m/A at rated field: back-EMF constant and torque constant
DC_INERTIA = 0.10                # kg m^2, machine and load
DC_FRICTION = 1.0                # N m, constant friction torque
DC_IRON_LOSS = 150.0             # W at rated speed and rated field, growing with the square of speed
DC_FIELD_POWER = 200.0           # W, the separate excitation
DC_THERMAL_TIME_CONSTANT = 1200.0   # s, of the winding temperature
GEAR_RATIO = 3.0                 # motor speed over load speed, where a lesson puts a gear between them
LOAD_SHARE = 0.8                 # share of the rated torque that the fan load asks for at rated speed

# ----------------------------------------------------------------------------- the induction machine
IM_POWER = 7.5e3                 # W, rated shaft power
IM_VOLTAGE = 400.0               # V, line-to-line
IM_FREQUENCY = 50.0              # Hz
IM_POLE_PAIRS = 2
IM_RS = 0.60                     # Ohm, stator resistance
IM_RR = 0.50                     # Ohm, rotor resistance referred to the stator
IM_LLS = 4.0e-3                  # H, stator leakage inductance
IM_LLR = 4.0e-3                  # H, rotor leakage inductance referred to the stator
IM_LM = 108e-3                   # H, magnetising inductance
IM_CORE_RESISTANCE = 1000.0      # Ohm per phase across the terminals: the core loss, 160 W at rated voltage
IM_FRICTION_LOSS = 75.0          # W, friction and windage at rated speed
IM_INERTIA = 0.05                # kg m^2, machine and load

# ----------------------------------------------------------------------------- the permanent-magnet machine
PM_POLE_PAIRS = 4
PM_FLUX = 0.25                   # Wb, peak flux linkage of the magnets with one phase
PM_LD = 6.0e-3                   # H
PM_LQ = 10.0e-3                  # H
PM_RS = 0.50                     # Ohm
PM_TORQUE = 30.0                 # N m, rated: 20 A peak on the q axis with no d-axis current
PM_SPEED = 3000.0                # rpm, rated
PM_INERTIA = 0.006               # kg m^2, machine and load

ASSUMED = [
    "Every parameter is representative and assumed; none is a manufacturer's value or a nameplate.",
    "The induction machine is its per-phase equivalent circuit with constant parameters: no saturation, no skin effect "
    "in the rotor bars, the core loss as a resistance across the terminals, friction and windage as a constant power.",
    "The permanent-magnet machine has constant inductances and flux linkage: no saturation, no iron loss in the model.",
    "The load of each machine is a fan: a constant friction torque plus a torque that grows with the square of speed "
    "and reaches 80 % of the rated torque at rated speed.",
    "The DC machine has an iron loss that grows with the square of speed and a separate field supply of constant power.",
]


def q(value: float, unit: str) -> dict:
    return {"value": value, "unit": unit}


def rpm(omega: float) -> float:
    return omega * 30.0 / math.pi


# ----------------------------------------------------------------------------- the inverter as the machines see it
def phase_voltage_limit() -> float:
    """Peak of the fundamental phase voltage at the end of the linear range with a zero-sequence signal: V_dc / sqrt(3)."""
    return INVERTER.v_dc * inverter_core.LINEAR_LIMIT["svm"] / 2.0


def inverter_current() -> float:
    """RMS phase current of the inverter at its operating point: the current the machines may ask of it."""
    return INVERTER.power / INVERTER.power_factor / (math.sqrt(3.0) * INVERTER.v_ll_rms)


# ----------------------------------------------------------------------------- the DC machine
def dc_rated() -> dict:
    emf = DC_VOLTAGE - DC_RESISTANCE * DC_CURRENT
    omega = emf / DC_CONSTANT
    torque = DC_CONSTANT * DC_CURRENT
    copper = DC_RESISTANCE * DC_CURRENT ** 2
    shaft = torque * omega - DC_FRICTION * omega - DC_IRON_LOSS
    return {"emf": emf, "omega": omega, "torque": torque, "copper_loss": copper, "friction_loss": DC_FRICTION * omega,
            "shaft_power": shaft, "efficiency": shaft / (DC_VOLTAGE * DC_CURRENT + DC_FIELD_POWER),
            "no_load_omega": DC_VOLTAGE / DC_CONSTANT, "stall_current": DC_VOLTAGE / DC_RESISTANCE,
            "electrical_time_constant": DC_INDUCTANCE / DC_RESISTANCE,
            "mechanical_time_constant": DC_INERTIA * DC_RESISTANCE / DC_CONSTANT ** 2,
            "kinetic_energy": 0.5 * DC_INERTIA * omega ** 2}


# ----------------------------------------------------------------------------- the induction machine
def im_synchronous_speed(frequency: float = IM_FREQUENCY) -> float:
    """Mechanical angular speed of the rotating field in rad/s."""
    return 2.0 * math.pi * frequency / IM_POLE_PAIRS


def im_point(slip: float, voltage: float = IM_VOLTAGE, frequency: float = IM_FREQUENCY) -> dict:
    """One steady operating point of the per-phase equivalent circuit at a slip (0 < slip <= 1)."""
    w = 2.0 * math.pi * frequency
    v_phase = voltage / math.sqrt(3.0)
    rotor = complex(IM_RR / slip, w * IM_LLR)
    magnetising = complex(0.0, w * IM_LM)
    i_winding = v_phase / (complex(IM_RS, w * IM_LLS) + rotor * magnetising / (rotor + magnetising))
    i_rotor = (v_phase - i_winding * complex(IM_RS, w * IM_LLS)) / rotor
    i_stator = i_winding + v_phase / IM_CORE_RESISTANCE              # the core loss is drawn at the terminals
    air_gap = 3.0 * abs(i_rotor) ** 2 * IM_RR / slip
    speed = im_synchronous_speed(frequency) * (1.0 - slip)
    shaft = air_gap * (1.0 - slip) - IM_FRICTION_LOSS
    power_in = 3.0 * (v_phase * i_stator.conjugate()).real
    return {"slip": slip, "speed": speed, "stator_current": abs(i_stator), "rotor_current": abs(i_rotor),
            "power_factor": power_in / (3.0 * v_phase * abs(i_stator)), "air_gap_power": air_gap,
            "torque": air_gap / im_synchronous_speed(frequency), "shaft_power": shaft,
            "shaft_torque": shaft / speed if speed > 0.0 else 0.0, "input_power": power_in,
            "core_loss": 3.0 * v_phase ** 2 / IM_CORE_RESISTANCE, "efficiency": shaft / power_in if shaft > 0.0 else 0.0}


def im_rated() -> dict:
    """The slip at which the shaft delivers the rated power, by bisection on the stable side of the curve."""
    low, high = 1e-5, im_breakdown()["slip"]
    for _ in range(100):
        middle = 0.5 * (low + high)
        low, high = (middle, high) if im_point(middle)["shaft_power"] < IM_POWER else (low, middle)
    return im_point(0.5 * (low + high))


def im_breakdown(voltage: float = IM_VOLTAGE, frequency: float = IM_FREQUENCY) -> dict:
    """Largest air-gap torque and its slip, from the Thevenin equivalent of the stator seen by the rotor."""
    w = 2.0 * math.pi * frequency
    stator, magnetising = complex(IM_RS, w * IM_LLS), complex(0.0, w * IM_LM)
    v_th = abs(voltage / math.sqrt(3.0) * magnetising / (stator + magnetising))
    z_th = stator * magnetising / (stator + magnetising)
    reach = math.hypot(z_th.real, z_th.imag + w * IM_LLR)
    return {"slip": IM_RR / reach, "torque": 3.0 * v_th ** 2 / (2.0 * im_synchronous_speed(frequency) * (z_th.real + reach))}


# ----------------------------------------------------------------------------- the permanent-magnet machine
def pm_omega(speed_rpm: float = PM_SPEED) -> float:
    """Electrical angular frequency in rad/s at a speed in rpm."""
    return PM_POLE_PAIRS * speed_rpm * math.pi / 30.0


def pm_torque(i_d: float, i_q: float) -> float:
    return 1.5 * PM_POLE_PAIRS * (PM_FLUX * i_q + (PM_LD - PM_LQ) * i_d * i_q)


def pm_voltage(i_d: float, i_q: float, omega: float) -> float:
    """Peak phase voltage in steady state at electrical angular frequency omega."""
    return math.hypot(PM_RS * i_d - omega * PM_LQ * i_q, PM_RS * i_q + omega * (PM_LD * i_d + PM_FLUX))


def pm_rated_current() -> float:
    """Peak current on the q axis that gives the rated torque with no d-axis current."""
    return PM_TORQUE / (1.5 * PM_POLE_PAIRS * PM_FLUX)


def pm_current_limit() -> float:
    """Peak current the drive allows the PM machine: the current of the inverter."""
    return inverter_current() * math.sqrt(2.0)


def pm_mtpa(current_peak: float) -> tuple[float, float]:
    """The (i_d, i_q) of a given peak current that gives the largest torque."""
    difference = PM_LQ - PM_LD
    sine = (-PM_FLUX + math.sqrt(PM_FLUX ** 2 + 8.0 * difference ** 2 * current_peak ** 2)) / (4.0 * difference * current_peak)
    return -current_peak * sine, current_peak * math.sqrt(1.0 - sine ** 2)


def pm_base_speed(i_d: float, i_q: float) -> float:
    """Speed in rpm at which a pair of currents needs all the voltage the inverter has (resistance included)."""
    low, high = 0.0, 1e5
    for _ in range(200):
        middle = 0.5 * (low + high)
        low, high = (middle, high) if pm_voltage(i_d, i_q, pm_omega(middle)) < phase_voltage_limit() else (low, middle)
    return 0.5 * (low + high)


def pm_capability(speed_rpm: float) -> dict:
    """The largest torque at a speed within the current limit and the voltage limit, and the currents that give it.

    The characteristic current of this machine (flux linkage / L_d) is larger than the current limit, so the point of
    largest torque lies on the current circle: where the torque is largest for that current while the voltage allows it,
    and above that speed where the circle meets the voltage limit. The meeting point is found by halving the angle
    between the current and the q axis, not on a grid.
    """
    omega, limit = pm_omega(speed_rpm), pm_current_limit()
    if PM_FLUX / PM_LD <= limit:
        raise ValueError("the current limit reaches the characteristic current: the largest torque may lie inside the current circle")

    def at(angle: float) -> tuple[float, float]:
        return -limit * math.sin(angle), limit * math.cos(angle)

    i_d, i_q = pm_mtpa(limit)
    low, high = math.atan2(-i_d, i_q), 0.5 * math.pi
    if pm_voltage(i_d, i_q, omega) > phase_voltage_limit():
        if pm_voltage(*at(high), omega) > phase_voltage_limit():
            return {"torque": 0.0, "i_d": 0.0, "i_q": 0.0}
        for _ in range(80):
            middle = 0.5 * (low + high)
            low, high = (middle, high) if pm_voltage(*at(middle), omega) > phase_voltage_limit() else (low, middle)
        i_d, i_q = at(high)
    return {"torque": pm_torque(i_d, i_q), "i_d": i_d, "i_q": i_q}


def pm_rated() -> dict:
    i_q, limit = pm_rated_current(), pm_current_limit()
    i_d_mtpa, i_q_mtpa = pm_mtpa(limit)
    omega = pm_omega()
    return {"omega_electrical": omega, "frequency": omega / (2.0 * math.pi), "shaft_power": PM_TORQUE * PM_SPEED * math.pi / 30.0,
            "current_peak": i_q, "current_rms": i_q / math.sqrt(2.0), "current_limit_peak": limit,
            "back_emf_peak": omega * PM_FLUX, "back_emf_line_rms": omega * PM_FLUX * math.sqrt(1.5),
            "v_d": -omega * PM_LQ * i_q, "v_q": PM_RS * i_q + omega * PM_FLUX, "voltage_rated": pm_voltage(0.0, i_q, omega),
            "base_speed": pm_base_speed(0.0, i_q), "base_speed_at_limit": pm_base_speed(i_d_mtpa, i_q_mtpa),
            "torque_at_limit_id_zero": pm_torque(0.0, limit), "i_d_mtpa": i_d_mtpa, "i_q_mtpa": i_q_mtpa,
            "torque_mtpa": pm_torque(i_d_mtpa, i_q_mtpa), "characteristic_current": PM_FLUX / PM_LD,
            "no_load_speed_limit": rpm(phase_voltage_limit() / (PM_FLUX - PM_LD * limit) / PM_POLE_PAIRS),
            "copper_loss": 3.0 * PM_RS * (i_q / math.sqrt(2.0)) ** 2,
            "x_d": omega * PM_LD, "x_q": omega * PM_LQ}


def fan_coefficient(rated_torque: float, friction: float, rated_omega: float) -> float:
    """k of the load torque friction + k w^2 that reaches LOAD_SHARE of the rated torque at rated speed."""
    return (LOAD_SHARE * rated_torque - friction) / rated_omega ** 2


# ----------------------------------------------------------------------------- the design as data and as a table
PM_SPEEDS = (3000.0, 4000.0, 5000.0, 6000.0)     # rpm at which the table gives the largest torque of the PM machine


def design() -> dict:
    dc, im, top, pm = dc_rated(), im_rated(), im_breakdown(), pm_rated()
    start = im_point(1.0)
    return {
        "model": MODEL,
        "validation_status": "assumed design data; not a measurement",
        "inverter": {"dc_link_voltage": q(INVERTER.v_dc, "V"), "power": q(INVERTER.power, "W"), "current": q(inverter_current(), "A"),
                     "phase_voltage_limit": q(phase_voltage_limit(), "V"), "switching_frequency": q(INVERTER.f_sw, "Hz"),
                     "current_loop_crossover": q(CURRENT_LOOP_CROSSOVER, "Hz"), "speed_loop_crossover": q(SPEED_LOOP_CROSSOVER, "Hz")},
        "load": {"share_of_rated_torque_at_rated_speed": q(LOAD_SHARE, "1"), "gear_ratio": q(GEAR_RATIO, "1")},
        "dc_machine": {"voltage": q(DC_VOLTAGE, "V"), "current": q(DC_CURRENT, "A"), "resistance": q(DC_RESISTANCE, "Ohm"),
                       "inductance": q(DC_INDUCTANCE, "H"), "constant": q(DC_CONSTANT, "V s/rad"), "inertia": q(DC_INERTIA, "kg m2"),
                       "friction": q(DC_FRICTION, "N m"), "iron_loss": q(DC_IRON_LOSS, "W"), "field_power": q(DC_FIELD_POWER, "W"),
                       "thermal_time_constant": q(DC_THERMAL_TIME_CONSTANT, "s"), "emf": q(dc["emf"], "V"), "speed": q(rpm(dc["omega"]), "rpm"),
                       "torque": q(dc["torque"], "N m"), "copper_loss": q(dc["copper_loss"], "W"), "friction_loss": q(dc["friction_loss"], "W"),
                       "shaft_power": q(dc["shaft_power"], "W"), "efficiency": q(dc["efficiency"], "1"),
                       "no_load_speed": q(rpm(dc["no_load_omega"]), "rpm"), "stall_current": q(dc["stall_current"], "A"),
                       "electrical_time_constant": q(dc["electrical_time_constant"], "s"),
                       "mechanical_time_constant": q(dc["mechanical_time_constant"], "s"), "kinetic_energy": q(dc["kinetic_energy"], "J"),
                       "fan_coefficient": q(fan_coefficient(dc["torque"], DC_FRICTION, dc["omega"]), "N m s2/rad2")},
        "induction_machine": {"power": q(IM_POWER, "W"), "voltage": q(IM_VOLTAGE, "V"), "frequency": q(IM_FREQUENCY, "Hz"),
                              "pole_pairs": IM_POLE_PAIRS, "rs": q(IM_RS, "Ohm"), "rr": q(IM_RR, "Ohm"), "lls": q(IM_LLS, "H"),
                              "llr": q(IM_LLR, "H"), "lm": q(IM_LM, "H"), "core_resistance": q(IM_CORE_RESISTANCE, "Ohm"),
                              "core_loss": q(im["core_loss"], "W"), "friction_loss": q(IM_FRICTION_LOSS, "W"), "inertia": q(IM_INERTIA, "kg m2"),
                              "synchronous_speed": q(rpm(im_synchronous_speed()), "rpm"), "slip": q(im["slip"], "1"),
                              "speed": q(rpm(im["speed"]), "rpm"), "current": q(im["stator_current"], "A"),
                              "power_factor": q(im["power_factor"], "1"), "input_power": q(im["input_power"], "W"),
                              "air_gap_torque": q(im["torque"], "N m"), "shaft_torque": q(im["shaft_torque"], "N m"),
                              "efficiency": q(im["efficiency"], "1"), "breakdown_torque": q(top["torque"], "N m"),
                              "breakdown_slip": q(top["slip"], "1"), "starting_current": q(start["stator_current"], "A"),
                              "starting_torque": q(start["torque"], "N m"), "rotor_time_constant": q((IM_LM + IM_LLR) / IM_RR, "s")},
        "pm_machine": {"pole_pairs": PM_POLE_PAIRS, "flux": q(PM_FLUX, "Wb"), "ld": q(PM_LD, "H"), "lq": q(PM_LQ, "H"),
                       "rs": q(PM_RS, "Ohm"), "torque": q(PM_TORQUE, "N m"), "speed": q(PM_SPEED, "rpm"), "inertia": q(PM_INERTIA, "kg m2"),
                       "frequency": q(pm["frequency"], "Hz"), "shaft_power": q(pm["shaft_power"], "W"),
                       "current_peak": q(pm["current_peak"], "A"), "current_rms": q(pm["current_rms"], "A"),
                       "current_limit_peak": q(pm["current_limit_peak"], "A"), "torque_constant": q(1.5 * PM_POLE_PAIRS * PM_FLUX, "N m/A"),
                       "back_emf_peak": q(pm["back_emf_peak"], "V"), "back_emf_line_rms": q(pm["back_emf_line_rms"], "V"),
                       "v_d": q(pm["v_d"], "V"), "v_q": q(pm["v_q"], "V"), "voltage_rated": q(pm["voltage_rated"], "V"),
                       "x_d": q(pm["x_d"], "Ohm"), "x_q": q(pm["x_q"], "Ohm"),
                       "base_speed": q(pm["base_speed"], "rpm"), "base_speed_at_limit": q(pm["base_speed_at_limit"], "rpm"),
                       "torque_at_limit_id_zero": q(pm["torque_at_limit_id_zero"], "N m"),
                       "i_d_mtpa": q(pm["i_d_mtpa"], "A"), "i_q_mtpa": q(pm["i_q_mtpa"], "A"), "torque_mtpa": q(pm["torque_mtpa"], "N m"),
                       "characteristic_current": q(pm["characteristic_current"], "A"),
                       "no_load_speed_limit": q(pm["no_load_speed_limit"], "rpm"),
                       "capability": [{"speed": q(speed, "rpm"), "torque": q(pm_capability(speed)["torque"], "N m"),
                                       "power": q(pm_capability(speed)["torque"] * speed * math.pi / 30.0, "W")} for speed in PM_SPEEDS]},
        "transformer": {"is": "T1 of labs/power-systems/network_design.py", "rating": q(network_design.T1_RATING, "VA"),
                        "impedance": q(network_design.T1_IMPEDANCE, "pu"), "resistance": q(network_design.T1_RESISTANCE, "pu"),
                        "no_load_loss": q(network_design.T1_NO_LOAD_LOSS, "W"), "no_load_current": q(network_design.T1_NO_LOAD_CURRENT, "pu")},
        "assumed": ASSUMED,
    }


def table() -> list[str]:
    """The design as the lines of a table; docs/course-plans/machines-and-drives.md holds the same lines."""
    dc, im, top, pm = dc_rated(), im_rated(), im_breakdown(), pm_rated()
    start = im_point(1.0)
    rows = [
        ("Inverter", f"{INVERTER.v_dc:.0f} V DC link, {INVERTER.power / 1e3:.0f} kW, {inverter_current():.2f} A RMS, {INVERTER.f_sw / 1e3:.2f} kHz"),
        ("Inverter voltage limit", f"{phase_voltage_limit():.1f} V peak per phase (end of the linear range)"),
        ("Loops", f"current loop crossover {CURRENT_LOOP_CROSSOVER:.1f} Hz, speed loop crossover {SPEED_LOOP_CROSSOVER:.2f} Hz"),
        ("Load", f"a fan: friction plus a torque with the square of speed, {LOAD_SHARE * 100:.0f} % of the rated torque at rated speed; gear ratio {GEAR_RATIO:.0f} where a gear is used"),
        ("DC machine", f"{DC_VOLTAGE:.0f} V, {DC_CURRENT:.0f} A, {DC_RESISTANCE:.1f} Ohm, {DC_INDUCTANCE * 1e3:.0f} mH, "
                       f"{DC_CONSTANT:.1f} V s/rad, {DC_INERTIA:.2f} kg m2, friction {DC_FRICTION:.1f} N m"),
        ("DC machine, rated", f"back-EMF {dc['emf']:.0f} V, {rpm(dc['omega']):.0f} rpm, {dc['torque']:.1f} N m in the air gap, {dc['shaft_power'] / 1e3:.2f} kW at the shaft"),
        ("DC machine, losses", f"armature {dc['copper_loss']:.0f} W, friction {dc['friction_loss']:.0f} W, iron {DC_IRON_LOSS:.0f} W, field {DC_FIELD_POWER:.0f} W: "
                               f"efficiency {dc['efficiency'] * 100:.1f} %; thermal time constant {DC_THERMAL_TIME_CONSTANT / 60.0:.0f} min"),
        ("DC machine, limits", f"no-load speed {rpm(dc['no_load_omega']):.0f} rpm, stall current {dc['stall_current']:.0f} A; the drive limits the current to {DC_CURRENT:.0f} A"),
        ("DC machine, dynamics", f"electrical {dc['electrical_time_constant'] * 1e3:.1f} ms, mechanical {dc['mechanical_time_constant'] * 1e3:.1f} ms; "
                                 f"kinetic energy at rated speed {dc['kinetic_energy'] / 1e3:.2f} kJ"),
        ("Induction machine", f"{IM_POWER / 1e3:.1f} kW, {IM_VOLTAGE:.0f} V, {IM_FREQUENCY:.0f} Hz, {2 * IM_POLE_PAIRS} poles, star"),
        ("Induction machine, circuit", f"R_s {IM_RS:.2f} Ohm, R_r' {IM_RR:.2f} Ohm, L_ls {IM_LLS * 1e3:.1f} mH, L_lr' {IM_LLR * 1e3:.1f} mH, L_m {IM_LM * 1e3:.0f} mH; "
                                       f"core loss {IM_CORE_RESISTANCE:.0f} Ohm across the terminals"),
        ("Induction machine, losses", f"core {im['core_loss']:.0f} W, friction and windage {IM_FRICTION_LOSS:.0f} W; inertia {IM_INERTIA:.2f} kg m2"),
        ("Induction machine, rated", f"slip {im['slip'] * 100:.2f} %, {rpm(im['speed']):.0f} rpm, {im['stator_current']:.2f} A, power factor {im['power_factor']:.3f}, "
                                     f"{im['input_power'] / 1e3:.2f} kW in, efficiency {im['efficiency'] * 100:.1f} %"),
        ("Induction machine, torque", f"rated {im['torque']:.1f} N m in the air gap, {im['shaft_torque']:.1f} N m at the shaft; breakdown {top['torque']:.0f} N m at slip {top['slip'] * 100:.1f} %; "
                                      f"start {start['torque']:.1f} N m at {start['stator_current']:.1f} A"),
        ("Induction machine, field", f"synchronous speed {rpm(im_synchronous_speed()):.0f} rpm; rotor time constant {(IM_LM + IM_LLR) / IM_RR * 1e3:.0f} ms"),
        ("PM machine", f"{2 * PM_POLE_PAIRS} poles, {PM_FLUX:.2f} Wb, L_d {PM_LD * 1e3:.0f} mH, L_q {PM_LQ * 1e3:.0f} mH, {PM_RS:.1f} Ohm, {PM_INERTIA:.3f} kg m2"),
        ("PM machine, rated", f"{PM_TORQUE:.0f} N m, {PM_SPEED:.0f} rpm ({pm['frequency']:.0f} Hz), {pm['shaft_power'] / 1e3:.2f} kW; "
                              f"{pm['current_peak']:.0f} A peak ({pm['current_rms']:.2f} A RMS) on the q axis, {1.5 * PM_POLE_PAIRS * PM_FLUX:.1f} N m/A"),
        ("PM machine, rated voltages", f"back-EMF {pm['back_emf_peak']:.0f} V; v_d {pm['v_d']:.0f} V, v_q {pm['v_q']:.0f} V, {pm['voltage_rated']:.1f} V peak per phase in all"),
        ("PM machine, reactances at rated speed", f"{pm['x_d']:.2f} Ohm on the d axis, {pm['x_q']:.2f} Ohm on the q axis"),
        ("PM machine, current limit", f"{pm['current_limit_peak']:.2f} A peak (the inverter's {inverter_current():.2f} A RMS): {pm['torque_at_limit_id_zero']:.2f} N m on the q axis alone, "
                                      f"{pm['torque_mtpa']:.2f} N m at i_d {pm['i_d_mtpa']:.2f} A, i_q {pm['i_q_mtpa']:.2f} A"),
        ("PM machine, voltage limit", f"base speed {pm['base_speed']:.0f} rpm at rated torque with i_d = 0, {pm['base_speed_at_limit']:.0f} rpm at the current limit; "
                                      f"characteristic current {pm['characteristic_current']:.1f} A; no-load limit {pm['no_load_speed_limit']:.0f} rpm"),
        ("PM machine, largest torque", "; ".join(f"{pm_capability(speed)['torque']:.1f} N m at {speed:.0f} rpm" for speed in PM_SPEEDS)
                                       + " (within the current and the voltage of the inverter, which is more than the 10 kW of its operating point)"),
        ("Transformer", f"T1 of the course network: {network_design.T1_RATING / 1e3:.0f} kVA, 11 kV / 400 V, {network_design.T1_IMPEDANCE * 100:.0f} % impedance, "
                        f"{network_design.T1_NO_LOAD_LOSS:.0f} W no load, {network_design.T1_RESISTANCE * network_design.T1_RATING:.0f} W load loss"),
    ]
    width = max(len(name) for name, _ in rows)
    return [f"{name:<{width}}  {value}" for name, value in rows]


def main() -> None:
    parser = argparse.ArgumentParser(description="The course drive of Electric Machines and Drives: every number of the running design.")
    parser.add_argument("--json", action="store_true", help="print the design as JSON instead of the table")
    arguments = parser.parse_args()
    print(json.dumps(design(), indent=2) if arguments.json else "\n".join(table()))


if __name__ == "__main__":
    main()
