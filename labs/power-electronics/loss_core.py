"""Shared model for the modules "Switching losses and efficiency" and "Thermal management" (standard library only).

The five labs of the two modules (loss_*.py, thermal_*.py) describe one design: the 10 kW
three-phase inverter of the earlier modules (800 V DC link, 22.68 A peak phase current,
10.05 kHz) with the representative MOSFET of device_core.py in each of its six switch positions
and the gate drive sized in gate_drive_sizing.py. Everything about the device is assumed, of the
size found in its class, and describes no product; so is everything about the cooling.

Loss of one switch position, for a sinusoidal phase current of peak I and a junction temperature T

    conduction   R_on(T) I^2 / 4            the channel carries the current in both directions
    switching    f_sw ( e0/2 + e1 I/pi + e2 I^2/4 )
                 from the switching energy per period E(i) = e0 + e1 i + e2 i^2, which is spent only
                 in the half period in which the position's own switch carries the current
    dead time    t_d f_sw ( V_F0 2 I/pi + (r_F - R_on(T)) I^2 / 2 )
                 the body diode instead of the channel during the two dead times of a period

The coefficients e0, e1, e2 are a least-squares fit to the circuit model of device_core.py, at
25 degC and at 150 degC, at the nine currents and with the weights of Simpson's rule over a
quarter of the sine. The fitted curve therefore has the same mean over the sinusoidal current
as the circuit model, which is the average the lesson on gate driving quotes. loss_position.py
repeats the fit and compares, also at 1.25 times the rated current, beyond the fitted range.

Cooling, all assumed: junction to case 0.5 K/W (device), case to sink 0.25 K/W (an insulating
pad), six devices on one heat sink of 1.2 K/W, ambient 40 degC, design limit 150 degC at the
junction. The junction-to-case path is a Foster network of four stages; pad and sink have one
time constant each.

Model results, not measurements.
"""
from __future__ import annotations

import math

import device_core as dev
import inverter_core as core

q = core.q
positive = core.positive
finite = core.finite
run_cli = core.run_cli
non_negative = dev.non_negative

MOSFET = dev.MOSFET
OP = dev.INVERTER
I_RATED = dev.I_LOAD                    # A, peak phase current at 10 kW
F_SW = dev.F_SW
V_DC = dev.V_DC
T_DEAD = 150e-9                         # s, dead time chosen in gate_drive_dead_time.py
POSITIONS = 6

# Switching energy per period of the sized design, E(i) = e0 + e1 i + e2 i^2 in J, A: fitted to the circuit model.
# The fit is made at the currents the phase current passes at nine equally spaced angles of a quarter period, with the
# weights of Simpson's rule, so that the fitted curve has the same mean over the sine as the circuit model itself:
# the average loss of the lesson on gate driving and the one of the loss lessons are then one number.
FIT_INTERVALS = 8
FIT_CURRENT_SHARES = tuple(max(math.sin(0.5 * math.pi * k / FIT_INTERVALS), 1e-3) for k in range(FIT_INTERVALS + 1))
FIT_WEIGHTS = tuple(1.0 if k in (0, FIT_INTERVALS) else (4.0 if k % 2 else 2.0) for k in range(FIT_INTERVALS + 1))
FIT_CHECK_SHARE = 1.25                  # the fit is also compared with the circuit model at the largest load the labs accept
E_COEFFICIENTS = {
    25.0: (1.0873e-04, 2.3141e-05, 4.8471e-07),
    150.0: (1.0626e-04, 2.4093e-05, 4.3814e-07),
}

# Cooling (assumed)
R_JC = MOSFET.r_th_jc                   # K/W
R_CS = 0.25                             # K/W, insulating pad between case and sink
R_SA = 1.2                              # K/W, the heat sink chosen in thermal_chain.py
T_AMBIENT = 40.0                        # degC
T_J_DESIGN = 150.0                      # degC, design limit; the device limit is 175 degC
FOSTER_JC = ((0.04, 0.4e-3), (0.12, 4e-3), (0.22, 40e-3), (0.12, 0.3))     # (K/W, s), sums to R_JC
TAU_CS = 2.0                            # s
TAU_SA = 150.0                          # s

# Rest of the inverter (assumed), for the loss budget
R_INDUCTOR = 0.020                      # Ohm per phase, winding resistance
P_CORE = 10.0                           # W, core loss of the three inductors, taken as constant
ESR_DC_LINK = 0.010                     # Ohm
P_AUXILIARY = 8.0                       # W, control and auxiliary supply
P_DRIVER_QUIESCENT = 0.11               # W per gate driver (5 mA at 22 V)


def fit_quadratic(points: list[tuple[float, float]], weights: list[float] | None = None) -> tuple[float, float, float]:
    """Weighted least-squares fit of y = a + b x + c x^2 to the given points (normal equations, Cramer's rule)."""
    weights = [1.0] * len(points) if weights is None else weights
    s = [sum(w * x ** k for (x, _), w in zip(points, weights)) for k in range(5)]
    b = [sum(w * y * x ** k for (x, y), w in zip(points, weights)) for k in range(3)]
    a = [[s[0], s[1], s[2]], [s[1], s[2], s[3]], [s[2], s[3], s[4]]]

    def det(m):
        return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
                + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))

    d = det(a)
    out = []
    for k in range(3):
        m = [row[:] for row in a]
        for r in range(3):
            m[r][k] = b[r]
        out.append(det(m) / d)
    return out[0], out[1], out[2]


def switching_energy_at(current: float, t_j: float) -> float:
    """Switching energy per period of the sized design from the circuit model."""
    return dev.design_event("on", current, t_j).metrics["e_channel"] + dev.design_event("off", current, t_j).metrics["e_channel"]


def switching_energy_points(t_j: float) -> list[tuple[float, float]]:
    """Switching energy per period from the circuit model at the currents of the fit: (current, energy)."""
    return [(share * I_RATED, switching_energy_at(share * I_RATED, t_j)) for share in FIT_CURRENT_SHARES]


def fit_switching_energy(t_j: float) -> tuple[float, float, float]:
    """The three coefficients at a temperature, fitted anew to the circuit model with the weights of the average."""
    return fit_quadratic(switching_energy_points(t_j), list(FIT_WEIGHTS))


def energy_coefficients(t_j: float) -> tuple[float, float, float]:
    """e0, e1, e2 at a junction temperature: straight line between the fits at 25 and 150 degC."""
    cold, hot = E_COEFFICIENTS[25.0], E_COEFFICIENTS[150.0]
    x = (t_j - 25.0) / 125.0
    return tuple(c + x * (h - c) for c, h in zip(cold, hot))


def switching_energy(current: float, t_j: float) -> float:
    e0, e1, e2 = energy_coefficients(t_j)
    return e0 + e1 * current + e2 * current * current if current > 0.0 else 0.0


def conduction_loss(i_peak: float, t_j: float) -> float:
    return MOSFET.r_on(t_j) * i_peak * i_peak / 4.0


def switching_loss(i_peak: float, t_j: float, f_sw: float = F_SW) -> float:
    e0, e1, e2 = energy_coefficients(t_j)
    return f_sw * (e0 / 2.0 + e1 * i_peak / math.pi + e2 * i_peak * i_peak / 4.0)


def dead_time_loss(i_peak: float, t_j: float, f_sw: float = F_SW, t_dead: float = T_DEAD) -> float:
    return t_dead * f_sw * (MOSFET.diode_v0 * 2.0 * i_peak / math.pi + (MOSFET.diode_r - MOSFET.r_on(t_j)) * i_peak * i_peak / 2.0)


def position_loss(i_peak: float, t_j: float, f_sw: float = F_SW) -> dict:
    """Mean loss of one switch position in W, by cause."""
    parts = {"conduction": conduction_loss(i_peak, t_j), "switching": switching_loss(i_peak, t_j, f_sw),
             "dead_time": dead_time_loss(i_peak, t_j, f_sw)}
    parts["total"] = sum(parts.values())
    return parts


def position_power_parts(theta: float, i_peak: float, t_j: float, f_sw: float = F_SW, modulation: float | None = None) -> tuple[float, float, float]:
    """Conduction, switching and dead-time loss of the upper position of a leg at the angle theta of the fundamental period.

    Each is averaged over a switching period. The phase current is i = I sin(theta). The position is on for the duty
    cycle d = (1 + M sin(theta + phi)) / 2, with M and phi the modulation index and the angle of the bridge voltage
    against the current at the rated point, and carries the current through its channel while on, in either
    direction. Its own switch commutates the current hard while i > 0; while i < 0 its body diode carries the
    current during the two dead times. ``modulation`` replaces the modulation index of the rated point; zero stands
    for an output voltage of zero, where each position of a leg is on for half of the time.
    """
    i = i_peak * math.sin(theta)
    duty = duty_cycle(theta, modulation)
    conduction = duty * MOSFET.r_on(t_j) * i * i
    if i > 0.0:
        return conduction, f_sw * switching_energy(i, t_j), 0.0
    return conduction, 0.0, 2.0 * T_DEAD * f_sw * (MOSFET.diode_v0 * abs(i) + (MOSFET.diode_r - MOSFET.r_on(t_j)) * i * i)


def duty_cycle(theta: float, modulation: float | None = None) -> float:
    """Duty cycle of the upper position at the angle theta of the phase current; at the rated point unless a modulation index is given."""
    m = OP.modulation_index if modulation is None else modulation
    return 0.5 * (1.0 + m * math.sin(theta + math.acos(OP.bridge_displacement_factor)))


def position_power(theta: float, i_peak: float, t_j: float, f_sw: float = F_SW, modulation: float | None = None) -> float:
    """Loss of the upper position of a leg at the angle theta, averaged over a switching period: the sum of its parts."""
    return sum(position_power_parts(theta, i_peak, t_j, f_sw, modulation))


def loss_profile(i_peak: float, t_j: float, windows: int = 24, f_sw: float = F_SW) -> list[float]:
    """Mean loss in each of the given number of equal windows of the fundamental period (Simpson's rule in each)."""
    out, steps = [], 8
    for k in range(windows):
        a, b = 2.0 * math.pi * k / windows, 2.0 * math.pi * (k + 1) / windows
        h = (b - a) / steps
        total = sum((1 if j in (0, steps) else 4 if j % 2 else 2) * position_power(a + j * h, i_peak, t_j, f_sw) for j in range(steps + 1))
        out.append(total * h / 3.0 / (b - a))
    return out


def peak_current(load_share: float) -> float:
    """Peak phase current at a share of the rated power, at the rated voltage and power factor."""
    return load_share * I_RATED


# ----------------------------------------------------------------------------- thermal

def foster_impedance(stages, t: float) -> float:
    """Thermal impedance of a Foster network at the time t after a power step, in K/W."""
    return sum(r * (1.0 - math.exp(-t / tau)) for r, tau in stages)


def junction_steady(loss_per_device: float, r_sa: float = R_SA, t_ambient: float = T_AMBIENT, devices: int = POSITIONS,
                    r_cs: float = R_CS) -> dict:
    """Steady temperatures with equal devices on one sink: the sink sees the loss of all of them."""
    t_sink = t_ambient + devices * loss_per_device * r_sa
    t_case = t_sink + loss_per_device * r_cs
    return {"sink": t_sink, "case": t_case, "junction": t_case + loss_per_device * R_JC}


def effective_resistance(r_sa: float = R_SA, devices: int = POSITIONS, r_cs: float = R_CS) -> float:
    """Junction rise above ambient per watt in one device when all devices on the sink lose the same."""
    return R_JC + r_cs + devices * r_sa


def design_inputs() -> dict:
    return {
        "dc_link_voltage": q(V_DC, "V"), "rated_peak_phase_current": q(I_RATED, "A"), "switching_frequency": q(F_SW, "Hz"),
        "gate_resistance_on": q(dev.R_G_ON_EXT, "Ohm"), "gate_resistance_off": q(dev.R_G_OFF_EXT, "Ohm"), "dead_time": q(T_DEAD, "s"),
        "on_resistance_25C": q(MOSFET.r_on_25, "Ohm"), "on_resistance_150C": q(MOSFET.r_on(150.0), "Ohm"),
    }


def cooling_inputs() -> dict:
    return {
        "junction_to_case": q(R_JC, "K/W"), "case_to_sink": q(R_CS, "K/W"), "sink_to_ambient": q(R_SA, "K/W"),
        "devices_on_the_sink": POSITIONS, "ambient_temperature": q(T_AMBIENT, "degC"),
        "junction_design_limit": q(T_J_DESIGN, "degC"), "junction_device_limit": q(MOSFET.t_j_max, "degC"),
    }


DEVICE_NOTE = dev.DEVICE_NOTE
COOLING_NOTE = "Thermal resistances, time constants and the ambient temperature are assumed values of usual size."
LIMITATIONS = ["Model results, not measurements.", DEVICE_NOTE]
