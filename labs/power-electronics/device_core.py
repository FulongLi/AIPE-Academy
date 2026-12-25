"""Shared model for the module "Power devices and gate driving" (standard library only).

The six labs of the module (device_*.py, gate_drive_*.py) use one representative device and one
circuit, defined here, so that their numbers fit together. The example is one switch position of
the 10 kW inverter of the module "Three-phase inverter and modulation" (800 V DC link, 22.68 A
peak phase current, 10.05 kHz).

The representative devices describe no product. Their figures are assumed, of the size found in
1200 V devices of this class, and are chosen so that the arithmetic can be followed:

    MOSFET (silicon carbide class)       40 mOhm at 25 degC, threshold 2.8 V, driven +18 V / -4 V
    IGBT with diode (silicon class)      1.0 V + 30 mOhm, diode 1.2 V + 25 mOhm

MOSFET model
    channel       i_ch = min( K/2 (v_GS - V_th)^2 , v_DS / R_on )     a current source set by the
                  gate until the voltage has collapsed, then a resistor
    capacitances  C_GS constant; C_GD(v_DG) and C_DS(v_DS) fall with voltage as
                  C0 / sqrt(1 + v / V0), and stay at C0 for negative voltage
    temperature   R_on rises and V_th falls with junction temperature

Switching circuit (one leg, inductive load, the upper position freewheels)
    DC link - loop inductance - upper position (ideal diode with the output capacitance of an
    identical device) - switch node - lower MOSFET; the load current enters the switch node and
    is constant during the event; the gate is driven through a resistor from a voltage step.
    The four state equations are integrated with a fixed-step fourth-order Runge-Kutta method
    and the energy balance of every run is checked.

Not modelled: reverse recovery of the freewheeling diode (a majority-carrier diode has only its
capacitive charge), common-source inductance, gate-loop inductance, the dependence of R_on on
gate voltage, self-heating during the event. Model results, not measurements.
"""
from __future__ import annotations

import dataclasses
import functools
import math

import inverter_core as core

q = core.q
positive = core.positive
finite = core.finite
run_cli = core.run_cli


def non_negative(name: str, value: float) -> float:
    value = finite(name, value)
    if value < 0.0:
        raise ValueError(f"{name} must not be negative, got {value!r}")
    return value


# ----------------------------------------------------------------------------- nonlinear capacitance

def junction_capacitance(c0: float, v0: float, v: float) -> float:
    """C(v) = C0 / sqrt(1 + v / V0) for v >= 0 and C0 for v < 0."""
    return c0 / math.sqrt(1.0 + v / v0) if v > 0.0 else c0


def junction_charge(c0: float, v0: float, v: float) -> float:
    """Charge moved between 0 and v: the integral of C dv."""
    if v <= 0.0 or v < 1e-6 * v0:   # below that ratio the capacitance is constant to rounding
        return c0 * v
    return 2.0 * c0 * v0 * (math.sqrt(1.0 + v / v0) - 1.0)


def junction_energy(c0: float, v0: float, v: float) -> float:
    """Energy stored at v: the integral of C v dv."""
    if v <= 0.0 or v < 1e-6 * v0:
        return 0.5 * c0 * v * v
    u = 1.0 + v / v0
    return c0 * v0 * v0 * ((2.0 / 3.0) * (u ** 1.5 - 1.0) - 2.0 * (math.sqrt(u) - 1.0))


# ----------------------------------------------------------------------------- representative devices

@dataclasses.dataclass(frozen=True)
class Mosfet:
    """Representative 1200 V MOSFET of the silicon-carbide class (assumed figures, no product)."""

    v_rated: float = 1200.0        # V, drain-source blocking voltage
    r_on_25: float = 0.040         # Ohm at 25 degC and the on-state gate voltage
    r_on_tc1: float = 1.0e-3       # 1/K
    r_on_tc2: float = 1.76e-5      # 1/K^2: R_on(150 degC) = 1.4 R_on(25 degC)
    v_th_25: float = 2.8           # V
    v_th_tc: float = -6.0e-3       # V/K
    k: float = 1.6                 # A/V^2, transfer characteristic i = K/2 (v_GS - V_th)^2
    c_gs: float = 1.9e-9           # F
    c_gd0: float = 600e-12         # F at zero drain-gate voltage
    v_gd0: float = 0.6             # V
    c_ds0: float = 1800e-12        # F at zero drain-source voltage
    v_ds0: float = 2.0             # V
    r_g_int: float = 2.0           # Ohm, internal gate resistance
    r_th_jc: float = 0.5           # K/W, junction to case
    t_j_max: float = 175.0         # degC
    v_gs_on: float = 18.0          # V, recommended on-state gate voltage
    v_gs_off: float = -4.0         # V, recommended off-state gate voltage
    diode_v0: float = 3.0          # V, body diode knee
    diode_r: float = 0.030         # Ohm, body diode slope
    short_circuit_withstand: float = 3.0e-6   # s at 800 V, assumed

    def r_on(self, t_j: float = 25.0) -> float:
        d = t_j - 25.0
        return self.r_on_25 * (1.0 + self.r_on_tc1 * d + self.r_on_tc2 * d * d)

    def v_th(self, t_j: float = 25.0) -> float:
        return self.v_th_25 + self.v_th_tc * (t_j - 25.0)

    def saturation_current(self, v_gs: float, t_j: float = 25.0) -> float:
        over = v_gs - self.v_th(t_j)
        return 0.5 * self.k * over * over if over > 0.0 else 0.0

    def channel(self, v_gs: float, v_ds: float, t_j: float = 25.0) -> float:
        """Channel current: the smaller of the gate-set current and the on-resistance line, in either direction."""
        limit = self.saturation_current(v_gs, t_j)
        return max(-limit, min(limit, v_ds / self.r_on(t_j)))

    def plateau(self, current: float, t_j: float = 25.0) -> float:
        """Gate voltage at which the channel just carries the given current."""
        return self.v_th(t_j) + math.sqrt(2.0 * max(current, 0.0) / self.k)

    def c_gd(self, v_dg: float) -> float:
        return junction_capacitance(self.c_gd0, self.v_gd0, v_dg)

    def c_ds(self, v_ds: float) -> float:
        return junction_capacitance(self.c_ds0, self.v_ds0, v_ds)

    def q_gd(self, v_dg: float) -> float:
        return junction_charge(self.c_gd0, self.v_gd0, v_dg)

    # Datasheet capacitances are stated at zero gate-source voltage, where v_DG = v_DS.
    def c_iss(self, v_ds: float) -> float:
        return self.c_gs + self.c_gd(v_ds)

    def c_oss(self, v_ds: float) -> float:
        return self.c_ds(v_ds) + self.c_gd(v_ds)

    def c_rss(self, v_ds: float) -> float:
        return self.c_gd(v_ds)

    def q_oss(self, v_ds: float) -> float:
        return junction_charge(self.c_ds0, self.v_ds0, v_ds) + junction_charge(self.c_gd0, self.v_gd0, v_ds)

    def e_oss(self, v_ds: float) -> float:
        return junction_energy(self.c_ds0, self.v_ds0, v_ds) + junction_energy(self.c_gd0, self.v_gd0, v_ds)

    def body_diode_drop(self, current: float) -> float:
        return self.diode_v0 + self.diode_r * current


@dataclasses.dataclass(frozen=True)
class Igbt:
    """Representative 1200 V, 40 A IGBT with anti-parallel diode of the silicon class (assumed figures, no product)."""

    v_rated: float = 1200.0
    i_rated: float = 40.0
    v_ce0: float = 1.0             # V, on-state knee
    r_ce: float = 0.030            # Ohm, on-state slope
    diode_v0: float = 1.2
    diode_r: float = 0.025
    e_on_ref: float = 2.4e-3       # J at the reference point, diode recovery included
    e_off_ref: float = 1.6e-3      # J at the reference point, tail current included
    v_ref: float = 600.0           # V, reference point of the switching energies
    i_ref: float = 40.0            # A

    def drop(self, current: float) -> float:
        return self.v_ce0 + self.r_ce * current

    def switching_energy(self, v_dc: float, current: float) -> tuple[float, float]:
        """Turn-on and turn-off energy scaled in proportion to voltage and current from the reference point."""
        scale = (v_dc / self.v_ref) * (current / self.i_ref)
        return self.e_on_ref * scale, self.e_off_ref * scale


MOSFET = Mosfet()
IGBT = Igbt()

# The operating point of the inverter that the device, gate-drive, loss and thermal lessons share (inverter_core).
INVERTER = core.OperatingPoint()
V_DC = INVERTER.v_dc
I_LOAD = INVERTER.current_peak          # 22.68 A, the peak of the phase current
F_SW = INVERTER.f_sw                    # 10.05 kHz
T_HOT = 150.0                           # degC, junction temperature used for "hot" figures
L_LOOP = 20e-9                          # H, commutation loop inductance, assumed
R_LOOP = 0.1                            # Ohm, loop resistance, assumed
R_G_EXT = 10.0                          # Ohm, external gate resistance of the first attempt (lessons 3 and 4)
# The design the later labs build on: gate resistances sized in gate_drive_sizing.py for 20 V/ns, rounded.
R_G_ON_EXT = 17.3                       # Ohm, turn-on
R_G_OFF_EXT = 17.7                      # Ohm, turn-off


# ----------------------------------------------------------------------------- gate charge

def gate_charge(device: Mosfet = MOSFET, v_dc: float = V_DC, current: float = I_LOAD, t_j: float = 25.0) -> dict:
    """Gate charge from the off level to the on level with a clamped inductive load, in its three parts."""
    plateau = device.plateau(current, t_j)
    v_on_state = current * device.r_on(t_j)
    off, on = device.v_gs_off, device.v_gs_on
    q_rise = device.c_gs * (plateau - off) + device.q_gd(v_dc - off) - device.q_gd(v_dc - plateau)
    q_miller = device.q_gd(v_dc - plateau) - device.q_gd(v_on_state - plateau)
    q_over = device.c_gs * (on - plateau) + device.q_gd(v_on_state - plateau) - device.q_gd(v_on_state - on)
    q_to_threshold = device.c_gs * (device.v_th(t_j) - off) + device.q_gd(v_dc - off) - device.q_gd(v_dc - device.v_th(t_j))
    return {
        "plateau": plateau, "q_to_threshold": q_to_threshold, "q_gs": q_rise, "q_gd": q_miller, "q_overdrive": q_over,
        "q_g": q_rise + q_miller + q_over,
        # (charge, gate voltage) corner points of the curve
        "curve": [(0.0, off), (q_rise, plateau), (q_rise + q_miller, plateau), (q_rise + q_miller + q_over, on)],
    }


# ----------------------------------------------------------------------------- first-order estimate

def switching_estimate(device: Mosfet = MOSFET, v_dc: float = V_DC, current: float = I_LOAD, r_g_ext: float = R_G_EXT,
                       t_j: float = 25.0) -> dict:
    """Times and energies from the gate charge alone: straight-line current and voltage edges."""
    r_g = r_g_ext + device.r_g_int
    on, off = device.v_gs_on, device.v_gs_off
    threshold, plateau = device.v_th(t_j), device.plateau(current, t_j)
    tau = r_g * device.c_iss(v_dc)
    charge = gate_charge(device, v_dc, current, t_j)
    i_g_on, i_g_off = (on - plateau) / r_g, (plateau - off) / r_g
    t_delay_on = tau * math.log((on - off) / (on - threshold))
    t_current_rise = tau * math.log((on - threshold) / (on - plateau))
    t_voltage_fall = charge["q_gd"] / i_g_on
    tau_on_state = r_g * (device.c_gs + device.c_gd0)
    t_delay_off = tau_on_state * math.log((on - off) / (plateau - off))
    t_voltage_rise = charge["q_gd"] / i_g_off
    t_current_fall = tau * math.log((plateau - off) / (threshold - off))
    q_oss, e_oss = device.q_oss(v_dc), device.e_oss(v_dc)
    return {
        "gate_resistance_total": r_g, "plateau": plateau, "gate_current_on": i_g_on, "gate_current_off": i_g_off,
        "t_delay_on": t_delay_on, "t_current_rise": t_current_rise, "t_voltage_fall": t_voltage_fall,
        "t_delay_off": t_delay_off, "t_voltage_rise": t_voltage_rise, "t_current_fall": t_current_fall,
        "dv_dt_on": v_dc / t_voltage_fall, "dv_dt_off": v_dc / t_voltage_rise,
        "di_dt_on": current / t_current_rise, "di_dt_off": current / t_current_fall,
        "e_on_overlap": 0.5 * v_dc * current * (t_current_rise + t_voltage_fall),
        "e_off_overlap": 0.5 * v_dc * current * (t_voltage_rise + t_current_fall),
        # A hard turn-on in a leg of two identical devices dissipates Q_oss V_dc in the channel: the energy of
        # its own output capacitance and what is lost while the other one is charged.
        "e_on_capacitive": q_oss * v_dc, "e_oss": e_oss, "q_oss": q_oss,
    }


# ----------------------------------------------------------------------------- circuit model

@dataclasses.dataclass(frozen=True)
class Event:
    """Result of one integrated switching event."""

    kind: str
    time: tuple[float, ...]
    v_gs: tuple[float, ...]
    v_ds: tuple[float, ...]
    i_drain: tuple[float, ...]      # current into the drain terminal: load current plus loop current
    i_channel: tuple[float, ...]
    i_gate: tuple[float, ...]
    v_top: tuple[float, ...]        # voltage across the upper, freewheeling position
    metrics: dict


def _crossing(time, values, level: float, rising: bool, start: int = 0) -> float:
    """Time at which the trace first passes the level in the given direction (linear interpolation)."""
    for k in range(max(start, 1), len(values)):
        a, b = values[k - 1], values[k]
        if (rising and a < level <= b) or (not rising and a > level >= b):
            return time[k - 1] + (time[k] - time[k - 1]) * (level - a) / (b - a)
    return math.nan


@functools.lru_cache(maxsize=512)
def simulate(kind: str, device: Mosfet = MOSFET, v_dc: float = V_DC, current: float = I_LOAD, r_g_ext: float = R_G_EXT,
             t_j: float = 25.0, l_loop: float = L_LOOP, r_loop: float = R_LOOP, v_off: float | None = None,
             duration: float | None = None, dt: float = 40e-12, keep: int = 3) -> Event:
    """Integrate a turn-on or turn-off of the lower MOSFET of one leg with a clamped inductive load."""
    if kind not in ("on", "off"):
        raise ValueError("kind must be 'on' or 'off'")
    positive("v_dc", v_dc), positive("current", current), positive("l_loop", l_loop), non_negative("r_g_ext", r_g_ext)
    if v_dc >= device.v_rated:
        raise ValueError(f"v_dc = {v_dc} V is not below the blocking voltage of {device.v_rated} V")
    on, off = device.v_gs_on, device.v_gs_off if v_off is None else v_off
    r_g, r_on = r_g_ext + device.r_g_int, device.r_on(t_j)
    if current >= device.saturation_current(on, t_j):
        raise ValueError("the load current exceeds what the channel carries at the on-state gate voltage")
    if duration is None:
        estimate = switching_estimate(device, v_dc, current, r_g_ext, t_j)
        duration = (3.0 * (estimate["t_delay_on"] + estimate["t_current_rise"] + estimate["t_voltage_fall"]) if kind == "on"
                    else 3.0 * (estimate["t_delay_off"] + estimate["t_voltage_rise"] + estimate["t_current_fall"])) + 20e-9
    # In the on-state the drain voltage settles with R_on times the capacitance at the switch node; the fixed step
    # must stay well below that time constant for the method to be stable.
    dt = min(dt, 0.5 * r_on * (device.c_ds0 + device.c_gd0))
    steps = int(math.ceil(duration / dt))
    v_drive = on if kind == "on" else off
    c_gs = device.c_gs

    def top_capacitance(v: float) -> float:
        return device.c_oss(v)

    def stored(v_gs: float, v_ds: float, i_s: float, v_top: float) -> float:
        return (0.5 * c_gs * v_gs * v_gs + junction_energy(device.c_gd0, device.v_gd0, v_ds - v_gs)
                + junction_energy(device.c_ds0, device.v_ds0, v_ds) + device.e_oss(v_top) + 0.5 * l_loop * i_s * i_s)

    def derivative(state, diode_on: bool):
        v_gs, v_ds, i_s, v_top = state
        c_gd, c_ds = device.c_gd(v_ds - v_gs), device.c_ds(v_ds)
        i_g = (v_drive - v_gs) / r_g
        node = i_s + current - device.channel(v_gs, v_ds, t_j)
        a, d = c_gs + c_gd, c_ds + c_gd
        det = a * d - c_gd * c_gd
        d_top = 0.0 if diode_on else i_s / top_capacitance(v_top)
        d_is = (v_dc - (0.0 if diode_on else v_top) - v_ds - r_loop * i_s) / l_loop
        return ((i_g * d + c_gd * node) / det, (a * node + c_gd * i_g) / det, d_is, d_top)

    if kind == "on":
        state = (off, v_dc + r_loop * current, -current, 0.0)   # the diode carries the load current through the loop
    else:
        v_on_state = current * r_on
        state = (on, v_on_state, 0.0, v_dc - v_on_state)
    energy_start = stored(*state)

    def powers(s):
        v_gs, v_ds, i_s, _ = s
        i_g = (v_drive - v_gs) / r_g
        i_ch = device.channel(v_gs, v_ds, t_j)
        return (i_ch * v_ds, i_g * i_g * r_g, r_loop * i_s * i_s, v_dc * (current + i_s), current * (v_dc - v_ds),
                v_drive * i_g, v_ds * (current + i_s), i_ch, i_g)

    time, v_gs_t, v_ds_t, i_d_t, i_ch_t, i_g_t, v_top_t = [], [], [], [], [], [], []
    sums = [0.0] * 7
    previous = powers(state)
    for k in range(steps + 1):
        if k % keep == 0 or k == steps:
            time.append(k * dt), v_gs_t.append(state[0]), v_ds_t.append(state[1]), i_d_t.append(current + state[2])
            i_ch_t.append(previous[7]), i_g_t.append(previous[8]), v_top_t.append(state[3])
        if k == steps:
            break
        diode_on = state[3] <= 0.0 and state[2] < 0.0
        k1 = derivative(state, diode_on)
        k2 = derivative(tuple(s + 0.5 * dt * d for s, d in zip(state, k1)), diode_on)
        k3 = derivative(tuple(s + 0.5 * dt * d for s, d in zip(state, k2)), diode_on)
        k4 = derivative(tuple(s + dt * d for s, d in zip(state, k3)), diode_on)
        state = tuple(s + dt * (p + 2.0 * q_ + 2.0 * r + w) / 6.0 for s, p, q_, r, w in zip(state, k1, k2, k3, k4))
        if state[3] < 0.0:
            state = (state[0], state[1], state[2], 0.0)
        now = powers(state)
        for j in range(7):
            sums[j] += 0.5 * dt * (previous[j] + now[j])
        previous = now
    e_channel, e_gate_resistor, e_loop, e_source, e_load, e_driver, e_terminal = sums
    balance = e_source + e_driver - e_load - e_channel - e_gate_resistor - e_loop - (stored(*state) - energy_start)

    time, v_ds_t, i_d_t, v_gs_t = tuple(time), tuple(v_ds_t), tuple(i_d_t), tuple(v_gs_t)
    if kind == "on":
        t_i10, t_i90 = _crossing(time, i_d_t, 0.1 * current, True), _crossing(time, i_d_t, 0.9 * current, True)
        t_v90, t_v10 = _crossing(time, v_ds_t, 0.9 * v_dc, False), _crossing(time, v_ds_t, 0.1 * v_dc, False)
        delay = t_i10
    else:
        t_v10, t_v90 = _crossing(time, v_ds_t, 0.1 * v_dc, True), _crossing(time, v_ds_t, 0.9 * v_dc, True)
        t_i90, t_i10 = _crossing(time, i_d_t, 0.9 * current, False), _crossing(time, i_d_t, 0.1 * current, False)
        delay = t_v10
    voltage_time, current_time = abs(t_v10 - t_v90), abs(t_i10 - t_i90)
    metrics = {
        "delay": delay, "voltage_time_10_90": voltage_time, "current_time_10_90": current_time,
        "dv_dt": 0.8 * v_dc / voltage_time, "di_dt": 0.8 * current / current_time,
        "duration": max(t_i10, t_i90, t_v10, t_v90),
        "v_ds_peak": max(v_ds_t), "i_drain_peak": max(i_d_t), "v_ds_end": v_ds_t[-1],
        "e_channel": e_channel, "e_terminal": e_terminal, "e_gate_resistor": e_gate_resistor, "e_loop_resistance": e_loop,
        "e_driver": e_driver, "energy_balance_residual": balance,
    }
    if abs(balance) > 0.01 * max(e_channel, 1e-9) + 1e-9:
        raise ValueError(f"internal check failed: energy balance of the {kind} event is off by {balance:.3e} J")
    return Event(kind, time, v_gs_t, v_ds_t, i_d_t, tuple(i_ch_t), tuple(i_g_t), tuple(v_top_t), metrics)


def design_event(kind: str, current: float = I_LOAD, t_j: float = 25.0) -> Event:
    """A turn-on or turn-off with the sized gate resistances of the design."""
    return simulate(kind, MOSFET, V_DC, current, R_G_ON_EXT if kind == "on" else R_G_OFF_EXT, t_j)


def turn_on_times(event: Event, device: Mosfet = MOSFET, v_dc: float = V_DC, current: float = I_LOAD, t_j: float = 25.0) -> dict:
    """The three parts of a turn-on of the circuit model, as times after the step of the driver.

    The gate reaches its threshold (end of the delay), the drain current reaches the load current (end of the
    current rise), and the drain voltage has fallen to 5 % of the DC-link voltage (end of the voltage fall). While
    the voltage falls the gate current is nearly constant; its mean over that part is returned as well.
    """
    if event.kind != "on":
        raise ValueError("the parts of a turn-on are defined for a turn-on event")
    threshold = _crossing(event.time, event.v_gs, device.v_th(t_j), True)
    reached = next((t for t, i in zip(event.time, event.i_drain) if i >= current), None)
    fallen = next((t for t, v in zip(event.time, event.v_ds) if v <= 0.05 * v_dc), None)
    falling = [i for i, v, d in zip(event.i_gate, event.v_ds, event.i_drain) if d >= current and v > 0.05 * v_dc]
    if math.isnan(threshold) or reached is None or fallen is None or not falling:
        raise ValueError("the turn-on is not complete within the time that was integrated")
    return {"gate_at_threshold": threshold, "current_at_load": reached, "voltage_fallen": fallen,
            "gate_current_while_voltage_falls": sum(falling) / len(falling)}


def steepest_slope(event: Event) -> float:
    """Largest rate of change of the drain voltage during an event, in V/s (a 10 to 90 % slope is an average)."""
    best = 0.0
    for k in range(1, len(event.time)):
        best = max(best, abs(event.v_ds[k] - event.v_ds[k - 1]) / (event.time[k] - event.time[k - 1]))
    return best


def average_switching_energy(r_on_ext: float = R_G_EXT, r_off_ext: float = R_G_EXT, t_j: float = 25.0, intervals: int = 4) -> dict:
    """Switching energy of one position averaged over the sinusoidal phase current of the inverter.

    A position switches hard only while its own switch carries the current, half of the fundamental
    period; Simpson's rule over a quarter period with the given number of intervals.
    """
    energies = []
    for k in range(intervals + 1):
        current = max(I_LOAD * math.sin(0.5 * math.pi * k / intervals), 1e-3 * I_LOAD)
        on = simulate("on", MOSFET, V_DC, current, r_on_ext, t_j).metrics["e_channel"]
        off = simulate("off", MOSFET, V_DC, current, r_off_ext, t_j).metrics["e_channel"]
        energies.append(on + off)
    h = 0.5 * math.pi / intervals
    weights = [1 if k in (0, intervals) else (4 if k % 2 else 2) for k in range(intervals + 1)]
    quarter = h / 3.0 * sum(w * e for w, e in zip(weights, energies))
    mean = 2.0 * quarter / (2.0 * math.pi)
    return {"at_peak_current": energies[-1], "near_zero_current": energies[0], "mean": mean, "loss": mean * F_SW}


def switching_summary(device: Mosfet = MOSFET, v_dc: float = V_DC, current: float = I_LOAD, r_g_ext: float = R_G_EXT,
                      t_j: float = 25.0, l_loop: float = L_LOOP) -> dict:
    """Both events of one switching period from the circuit model."""
    on = simulate("on", device, v_dc, current, r_g_ext, t_j, l_loop).metrics
    off = simulate("off", device, v_dc, current, r_g_ext, t_j, l_loop).metrics
    return {"on": on, "off": off, "e_total": on["e_channel"] + off["e_channel"]}


def device_inputs(device: Mosfet = MOSFET) -> dict:
    return {
        "blocking_voltage": q(device.v_rated, "V"), "on_resistance_25C": q(device.r_on_25, "Ohm"),
        "threshold_voltage_25C": q(device.v_th_25, "V"), "transfer_coefficient": q(device.k, "A/V^2"),
        "gate_source_capacitance": q(device.c_gs, "F"),
        "gate_drain_capacitance_at_0V": q(device.c_gd0, "F"), "drain_source_capacitance_at_0V": q(device.c_ds0, "F"),
        "internal_gate_resistance": q(device.r_g_int, "Ohm"), "gate_voltage_on": q(device.v_gs_on, "V"),
        "gate_voltage_off": q(device.v_gs_off, "V"), "thermal_resistance_junction_case": q(device.r_th_jc, "K/W"),
        "junction_temperature_max": q(device.t_j_max, "degC"),
    }


DEVICE_NOTE = "Representative device with assumed figures of the size found in its class; it describes no product."
COMMON_LIMITATIONS = [
    "Model results, not measurements.",
    DEVICE_NOTE,
]
