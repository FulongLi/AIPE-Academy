"""Practice lab - Pre-charge of the DC link and the thresholds of the converter's protection.

Purpose
    The 10 kW, 800 V inverter of the course gets what stands around its bridge: a pre-charge circuit for the DC-link
    capacitor and three protections of the converter (overcurrent, overvoltage, overtemperature). The lab computes
    what a direct connection to an empty capacitor does, what a pre-charge resistor changes and what it must
    absorb, what a fault during pre-charge does to that resistor, and for each protection what follows from a
    chosen threshold and a chosen delay: the current, voltage and temperature actually reached. The device-level
    short-circuit protection (desaturation detection, soft turn-off) is the subject of gate_drive_dead_time.py and
    is not repeated here.

Inputs (SI units)
    --resistance      pre-charge resistance in Ohm (default 47)
    --capacitance     DC-link capacitance in F (default 470e-6, assumed)
    --close-share     share of the source voltage at which the main contactor closes (default 0.95)
    --trip-current    overcurrent threshold in A, as set at the sensor (default 40)
    --trip-voltage    overvoltage threshold of the DC link in V, as set at the sensor (default 880)
    --margin          margin in K kept between the junction design limit and the junction at the trip (default 10)

Assumptions
    The design is the inverter of the other labs: DC-link voltage, phase inductance, rated power and peak current
    from inverter_core.py, the device with its blocking voltage, loop inductance and sized gate drive from
    device_core.py, the DC-link capacitor's series resistance, the cooling path and its time constants from
    loss_core.py, the steady temperatures from thermal_chain.py, the ripple and the standstill from
    thermal_transient.py. Everything in ASSUMED is an assumed value that describes no product and comes from no
    datasheet, standard or design guide: the capacitance, the source and its wiring, the resistor's pulse rating,
    the contactor's closing rule, the time-out, the bleeder, every threshold, margin, sensor error and delay.
    Pre-charge: an ideal voltage source behind a series inductance and resistance; no load on the link while it
    charges (the bleeder's current is neglected against the pre-charge current); the inductance is neglected
    against the pre-charge resistor. Overcurrent: one output terminal shorted to a DC rail behind its inductor,
    so that the whole DC-link voltage lies across one phase inductance, which does not saturate below its stated
    limit. Overvoltage: the rated power flows back into a link that nothing discharges; the energy of the phase
    inductors goes to the link when the bridge stops; the turn-off overshoot of the sized gate drive at rated
    current is added unchanged. Overtemperature: the sensor is on the heat sink and follows it with one time
    constant; the overload is a step of the loss in all six devices; loss evaluated at 150 degC.

Outputs (JSON)
    direct_connection       peak current and peak capacitor voltage when the source is switched straight onto the
                            empty capacitor, with the lossless bounds
    precharge               peak current, time constant, time to the closing threshold, energy in the resistor
    bypass                  what closing the main contactor at the threshold does: residual step, peak current
    against_resistance      the same pre-charge with other resistances: the energy stays, peak and time change
    fault_during_precharge  a shorted link: power in the resistor, energy at the time-out, time to its pulse rating
    discharge               stored energy and the time the bleeder needs
    overcurrent             the window for the threshold, the slope of the fault current, the peak reached with a
                            hardware comparator and with a trip sampled once per switching period, against the limit
    overvoltage             the window for the threshold, the rise per millisecond, the voltage ladder up to the device
    overtemperature         the threshold at the sensor, and an overload step: sensor, sink and junction against time
    validation              what the lab checked on itself
    cross_check             no AIPE tool sizes a pre-charge circuit or sets these thresholds; says so

Validation performed by the script
    The closed forms of the series R-L-C step are compared with a numerical integration of the circuit (peak
    current, peak voltage); the energy lost in the series resistance is integrated numerically for the direct
    connection and for the pre-charge and compared with the energy stored in the capacitor; the temperature ladder
    of the overload step tends to the steady state of the thermal resistances; the sensor never leads the sink.
    The lab raises if one of these fails.

Limits
    A model result, not a measurement, and not compliance guidance: the rules that apply to a product decide the
    real values. No contact bounce, no arcing, no source impedance beyond one inductance and one resistance, no
    saturation, no heating of the resistor between attempts taken into account other than as added energy, no
    interaction between the protections. It prepares for the laboratory and does not replace it.

Reproduce
    python labs/power-electronics/practice_protection.py
    python labs/power-electronics/practice_protection.py --resistance 100
    python labs/power-electronics/practice_protection.py --close-share 0.8
    python labs/power-electronics/practice_protection.py --trip-current 55
"""
from __future__ import annotations

import argparse
import math
from functools import lru_cache

import device_core as dev
import inverter_core as core
import loss_core as lc
import thermal_chain
import thermal_transient as tt

MODEL = "practice-protection-v1"
q = core.q

# ----------------------------------------------------------------------------- the design, from the other labs
OP = lc.OP
V_DC = dev.V_DC                        # V
L_PHASE = OP.l_phase                   # H
ESR_DC_LINK = lc.ESR_DC_LINK           # Ohm
OVERLOAD = 1.25                        # the largest load the loss and thermal labs accept

# ----------------------------------------------------------------------------- assumed values (no product, no standard)
C_LINK = 470e-6            # F, DC-link capacitance
L_SOURCE = 10e-6           # H, source and cable inductance
R_SOURCE = 0.050           # Ohm, source, cable and contact resistance
R_PRECHARGE = 47.0         # Ohm
RESISTANCES = (10.0, 22.0, 47.0, 100.0, 220.0, 470.0)    # Ohm, the steps of the interactive figure
CLOSE_SHARE = 0.95         # the main contactor closes when the link has reached this share of the source voltage
TIMEOUT_FACTOR = 1.5       # the pre-charge is given up after this multiple of the expected time to the threshold
PULSE_RATING = 2000.0      # J, energy the pre-charge resistor absorbs in one burst without damage
ATTEMPTS = 3               # healthy pre-charges in a row before the resistor has cooled
R_BLEEDER = 68e3           # Ohm, discharge resistor across the link
V_LOW = 60.0               # V, voltage below which the link is taken as discharged
I_TRIP = 40.0              # A, overcurrent threshold
CURRENT_ERROR = 0.05       # relative error of the current sensing at the threshold
T_CURRENT_SENSOR = 2e-6    # s, delay of the current sensor
T_CURRENT_FILTER = 5e-6    # s, filter in front of the comparator
T_CURRENT_OFF = 1e-6       # s, logic, gate driver and turn-off
SAMPLED_PERIODS = 2        # a trip decided by the controller: one period until the sample, one to act
I_SATURATION = 60.0        # A, current up to which the phase inductor keeps its inductance
I_DEVICE_PEAK = 80.0       # A, peak current the device may turn off repeatedly
V_TRIP = 880.0             # V, overvoltage threshold
VOLTAGE_ERROR = 0.01       # relative error of the voltage sensing
SOURCE_TOLERANCE = 0.05    # the source may stand this far above its nominal voltage
T_VOLTAGE_DETECT = 200e-6  # s, filter and reaction of the overvoltage detection
T_MARGIN = 10.0            # K, margin between the junction design limit and the junction at the trip
T_WARNING_BELOW = 8.0      # K, the warning level lies this far below the trip level
TAU_SENSOR = 10.0          # s, time constant of the temperature sensor on the heat sink
ASSUMED = [
    "DC-link capacitance 470 uF (assumed; no other lab of the design holds it).",
    "Source: ideal voltage source behind 10 uH and 0.050 Ohm of cable and contacts (assumed).",
    "Pre-charge resistor 47 Ohm with a pulse rating of 2000 J; three healthy attempts in a row (assumed, describes no product).",
    "The main contactor closes at 95 % of the source voltage; the pre-charge is given up after 1.5 times the expected time (assumed).",
    "Bleeder 68 kOhm; the link is taken as discharged below 60 V (assumed, taken from no standard).",
    "Overcurrent: threshold 40 A, sensing error 5 %, sensor 2 us, filter 5 us, logic and turn-off 1 us; a trip decided by the "
    "controller takes two switching periods (assumed).",
    "The phase inductor keeps its inductance up to 60 A; the device may turn off 80 A repeatedly (assumed, describes no product).",
    "Overvoltage: threshold 880 V, sensing error 1 %, source up to 5 % above nominal, detection 200 us (assumed).",
    "Overtemperature: margin 10 K, warning 8 K below the trip, sensor time constant 10 s (assumed).",
]


def share(name: str, value: float, low: float, high: float) -> float:
    value = core.finite(name, value)
    if not low < value < high:
        raise ValueError(f"{name} must lie between {low} and {high}, got {value!r}")
    return value


# ----------------------------------------------------------------------------- series R-L-C on a voltage step

def ring_state(step: float, inductance: float, resistance: float, capacitance: float, t: float) -> tuple[float, float]:
    """Current and capacitor voltage at the time t after a voltage step onto a series R-L-C at rest."""
    alpha, w0 = resistance / (2.0 * inductance), 1.0 / math.sqrt(inductance * capacitance)
    if alpha < w0 * (1.0 - 1e-9):
        wd = math.sqrt(w0 * w0 - alpha * alpha)
        decay = math.exp(-alpha * t)
        return (step / (wd * inductance) * decay * math.sin(wd * t),
                step * (1.0 - decay * (math.cos(wd * t) + alpha / wd * math.sin(wd * t))))
    if alpha <= w0 * (1.0 + 1e-9):
        decay = math.exp(-alpha * t)
        return step / inductance * t * decay, step * (1.0 - decay * (1.0 + alpha * t))
    root = math.sqrt(alpha * alpha - w0 * w0)
    s1, s2 = -alpha + root, -alpha - root
    return (step / (inductance * (s1 - s2)) * (math.exp(s1 * t) - math.exp(s2 * t)),
            step * (1.0 - (s1 * math.exp(s2 * t) - s2 * math.exp(s1 * t)) / (s1 - s2)))


def ring(step: float, inductance: float, resistance: float, capacitance: float) -> dict:
    """Peak current and peak capacitor voltage of the step response, with the lossless bounds."""
    alpha, w0 = resistance / (2.0 * inductance), 1.0 / math.sqrt(inductance * capacitance)
    z0 = math.sqrt(inductance / capacitance)
    if alpha < w0 * (1.0 - 1e-9):
        wd = math.sqrt(w0 * w0 - alpha * alpha)
        t_peak, t_voltage = math.atan2(wd, alpha) / wd, math.pi / wd
    elif alpha <= w0 * (1.0 + 1e-9):
        t_peak, t_voltage = 1.0 / alpha, None
    else:
        root = math.sqrt(alpha * alpha - w0 * w0)
        t_peak, t_voltage = math.log((alpha + root) / (alpha - root)) / (2.0 * root), None
    peak_voltage = step if t_voltage is None else ring_state(step, inductance, resistance, capacitance, t_voltage)[1]
    return {"peak_current": ring_state(step, inductance, resistance, capacitance, t_peak)[0], "time_of_peak_current": t_peak,
            "peak_voltage": peak_voltage, "time_of_peak_voltage": t_voltage, "characteristic_impedance": z0,
            "damping_ratio": alpha / w0, "lossless_peak_current": step / z0, "lossless_peak_voltage": 2.0 * step,
            "ring_period": 2.0 * math.pi / w0, "decay_time": 1.0 / alpha}


def ring_numerical(step: float, inductance: float, resistance: float, capacitance: float, duration: float, steps: int = 20000) -> dict:
    """The same circuit integrated step by step (Runge-Kutta), for the lab's check of its closed forms."""
    def slope(i: float, u: float) -> tuple[float, float]:
        return (step - resistance * i - u) / inductance, i / capacitance

    h, i, u, peak_i, peak_u, energy = duration / steps, 0.0, 0.0, 0.0, 0.0, 0.0
    for _ in range(steps):
        a = slope(i, u)
        b = slope(i + 0.5 * h * a[0], u + 0.5 * h * a[1])
        c = slope(i + 0.5 * h * b[0], u + 0.5 * h * b[1])
        d = slope(i + h * c[0], u + h * c[1])
        i_next = i + h * (a[0] + 2.0 * b[0] + 2.0 * c[0] + d[0]) / 6.0
        u_next = u + h * (a[1] + 2.0 * b[1] + 2.0 * c[1] + d[1]) / 6.0
        i_mid = i + 0.5 * h * b[0]
        energy += resistance * h * (i * i + 4.0 * i_mid * i_mid + i_next * i_next) / 6.0
        i, u = i_next, u_next
        peak_i, peak_u = max(peak_i, i), max(peak_u, u)
    return {"peak_current": peak_i, "peak_voltage": peak_u, "energy_in_resistance": energy, "final_voltage": u}


# ----------------------------------------------------------------------------- pre-charge through a resistor

def precharge_state(v: float, resistance: float, capacitance: float, t: float) -> tuple[float, float, float]:
    """Current, capacitor voltage and energy lost in the resistor at the time t after the pre-charge relay closes."""
    decay = math.exp(-t / (resistance * capacitance))
    return v / resistance * decay, v * (1.0 - decay), 0.5 * capacitance * v * v * (1.0 - decay * decay)


def precharge(v: float, resistance: float, capacitance: float, close_share: float) -> dict:
    tau = resistance * capacitance
    stored = 0.5 * capacitance * v * v
    return {"peak_current": v / resistance, "peak_power": v * v / resistance, "time_constant": tau,
            "time_to_close": tau * math.log(1.0 / (1.0 - close_share)),
            "time_constants_to_close": math.log(1.0 / (1.0 - close_share)),
            "energy_in_resistor": stored, "energy_in_resistor_at_close": stored * (1.0 - (1.0 - close_share) ** 2),
            "stored_energy": stored}


def precharge_energy_numerical(v: float, resistance: float, capacitance: float, steps: int = 4000) -> float:
    """Energy lost in the resistor, integrated over twelve time constants with Simpson's rule."""
    span = 12.0 * resistance * capacitance
    h = span / steps
    total = 0.0
    for k in range(steps + 1):
        current = precharge_state(v, resistance, capacitance, k * h)[0]
        total += (1.0 if k in (0, steps) else 4.0 if k % 2 else 2.0) * resistance * current * current
    return total * h / 3.0


# ----------------------------------------------------------------------------- overcurrent

def fault_current(start: float, slope: float, stop: float, t: float) -> float:
    """Current after a fault at t = 0: it rises with the slope until the bridge is off at the time stop, then stays."""
    return start + slope * min(t, stop)


def overcurrent(trip: float) -> dict:
    metrics = phase_metrics()
    normal = OVERLOAD * OP.current_peak + metrics["ripple_peak"]
    reads_at_most = normal * (1.0 + CURRENT_ERROR)
    if trip <= reads_at_most:
        raise ValueError(f"an overcurrent threshold of {trip:.1f} A lies at or below what the sensor may read at the largest normal peak "
                         f"({reads_at_most:.1f} A): the converter would trip in normal operation")
    latest = trip / (1.0 - CURRENT_ERROR)
    slope = V_DC / L_PHASE
    limit = min(I_SATURATION, I_DEVICE_PEAK)
    if latest >= limit:
        raise ValueError(f"an overcurrent threshold of {trip:.1f} A may trip as late as {latest:.1f} A, which is not below the limit of {limit:.0f} A")
    hardware = T_CURRENT_SENSOR + T_CURRENT_FILTER + T_CURRENT_OFF
    sampled = SAMPLED_PERIODS * OP.t_sw

    def path(delay: float) -> dict:
        peak = latest + slope * delay
        return {"delay": q(delay, "s"), "current_above_the_trip": q(slope * delay, "A"), "peak_current": q(peak, "A"),
                "time_from_fault_to_off": q((latest - normal) / slope + delay, "s"), "within_limit": peak <= limit}

    return {
        "rated_peak_phase_current": q(OP.current_peak, "A"), "ripple_peak": q(metrics["ripple_peak"], "A"),
        "peak_with_ripple_at_rated_load": q(metrics["peak"], "A"),
        "overload_share": q(OVERLOAD, "1"), "largest_normal_peak": q(normal, "A"),
        "sensing_error": q(CURRENT_ERROR, "1"), "sensor_reads_at_most": q(reads_at_most, "A"),
        "threshold": q(trip, "A"), "lowest_threshold": q(reads_at_most, "A"),
        "highest_threshold_with_hardware_trip": q((limit - slope * hardware) * (1.0 - CURRENT_ERROR), "A"),
        "trips_at_the_earliest_at": q(trip / (1.0 + CURRENT_ERROR), "A"), "trips_at_the_latest_at": q(latest, "A"),
        "fault": "one output terminal shorted to a DC rail behind its inductor: the DC-link voltage across one phase inductance",
        "current_slope": q(slope, "A/s"), "time_from_largest_normal_peak_to_latest_trip": q((latest - normal) / slope, "s"),
        "inductor_saturation_current": q(I_SATURATION, "A"), "device_peak_current": q(I_DEVICE_PEAK, "A"), "limit": q(limit, "A"),
        "allowed_delay": q((limit - latest) / slope, "s"),
        "hardware_trip": {"sensor": q(T_CURRENT_SENSOR, "s"), "filter": q(T_CURRENT_FILTER, "s"), "logic_and_turn_off": q(T_CURRENT_OFF, "s"),
                          **path(hardware)},
        "sampled_trip": {"switching_period": q(OP.t_sw, "s"), "periods": SAMPLED_PERIODS, **path(sampled)},
        "shoot_through": {"loop_inductance": q(dev.L_LOOP, "H"), "current_slope": q(V_DC / dev.L_LOOP, "A/s"),
                          "ratio_to_the_output_fault": q(L_PHASE / dev.L_LOOP, "1"),
                          "note": "limited by the device, detected by the gate driver: see gate_drive_dead_time.py"},
    }


# ----------------------------------------------------------------------------- overvoltage

def raised(voltage: float, energy: float, capacitance: float) -> float:
    """Capacitor voltage after it has taken up an energy: (1/2) C (V2^2 - V1^2) = E."""
    return math.sqrt(voltage * voltage + 2.0 * energy / capacitance)


def overvoltage(trip: float, capacitance: float) -> dict:
    device = dev.MOSFET
    design_limit = 0.8 * device.v_rated
    overshoot = turn_off_peak() - V_DC
    highest_normal = V_DC * (1.0 + SOURCE_TOLERANCE)
    lowest = highest_normal / (1.0 - VOLTAGE_ERROR)
    power = OP.power
    fed_during_delay = power * T_VOLTAGE_DETECT
    inductive = 0.75 * L_PHASE * OP.current_peak ** 2      # sum of (1/2) L i^2 over three balanced phase currents
    stop_limit = design_limit - overshoot
    if stop_limit * stop_limit <= 2.0 * fed_during_delay / capacitance:
        raise ValueError("the DC-link capacitance is too small: the detection delay alone lifts the link past the design limit")
    highest = math.sqrt(stop_limit * stop_limit - 2.0 * fed_during_delay / capacitance) / (1.0 + VOLTAGE_ERROR)
    if trip <= lowest:
        raise ValueError(f"an overvoltage threshold of {trip:.0f} V lies at or below what the sensor may read at the highest normal "
                         f"link voltage ({lowest:.1f} V): the converter would trip in normal operation")
    latest = trip * (1.0 + VOLTAGE_ERROR)
    at_stop = raised(latest, fed_during_delay, capacitance)
    device_peak = at_stop + overshoot
    after = raised(at_stop, inductive, capacitance)
    return {
        "nominal": q(V_DC, "V"), "source_tolerance": q(SOURCE_TOLERANCE, "1"), "highest_normal": q(highest_normal, "V"),
        "sensing_error": q(VOLTAGE_ERROR, "1"), "threshold": q(trip, "V"),
        "lowest_threshold": q(lowest, "V"), "highest_threshold": q(highest, "V"),
        "trips_at_the_latest_at": q(latest, "V"),
        "power_fed_back": q(power, "W"), "rise_rate_at_nominal": q(power / (capacitance * V_DC), "V/s"),
        "energy_from_nominal_to_threshold": q(0.5 * capacitance * (trip * trip - V_DC * V_DC), "J"),
        "time_from_nominal_to_threshold": q(0.5 * capacitance * (trip * trip - V_DC * V_DC) / power, "s"),
        "detection_delay": q(T_VOLTAGE_DETECT, "s"), "energy_during_delay": q(fed_during_delay, "J"),
        "link_when_the_bridge_stops": q(at_stop, "V"),
        "turn_off_peak_at_nominal": q(turn_off_peak(), "V"), "turn_off_overshoot": q(overshoot, "V"),
        "peak_at_the_device": q(device_peak, "V"),
        "inductive_energy_at_rated_current": q(inductive, "J"), "link_after_the_inductors_have_emptied": q(after, "V"),
        "rise_from_the_inductors": q(after - at_stop, "V"),
        "design_limit": q(design_limit, "V"), "blocking_voltage": q(device.v_rated, "V"),
        "margin_to_design_limit": q(design_limit - device_peak, "V"), "margin_to_blocking_voltage": q(device.v_rated - device_peak, "V"),
        "within_design_limit": device_peak <= design_limit,
    }


# ----------------------------------------------------------------------------- overtemperature

def overload_step(extra: float, sink_before: float, junction_before: float, t: float) -> dict:
    """Mean temperatures at the time t after the loss of every device has risen by extra watts."""
    final_rise = lc.POSITIONS * extra * lc.R_SA
    sink = sink_before + final_rise * (1.0 - math.exp(-t / lc.TAU_SA))
    lag = (lc.TAU_SA * math.exp(-t / lc.TAU_SA) - TAU_SENSOR * math.exp(-t / TAU_SENSOR)) / (lc.TAU_SA - TAU_SENSOR)
    sensor = sink_before + final_rise * (1.0 - lag)
    junction = junction_before + extra * (lc.foster_impedance(tt.DEVICE_STAGES, t) + lc.POSITIONS * lc.foster_impedance(((lc.R_SA, lc.TAU_SA),), t))
    return {"sink": sink, "sensor": sensor, "junction": junction}


def crossing(function, level: float, high: float) -> float | None:
    """Time at which a rising function of time reaches a level, or None if it does not within the span."""
    if function(high) < level:
        return None
    low = 0.0
    for _ in range(80):
        mid = 0.5 * (low + high)
        if function(mid) < level:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


def overtemperature(margin: float) -> dict:
    chain = steady_chain()
    sink, junction = chain["temperatures"]["sink"]["value"], chain["temperatures"]["junction"]["value"]
    loss = chain["loss"]["per_device"]["value"]
    r_js = lc.R_JC + lc.R_CS
    drop = junction - sink
    trip = lc.T_J_DESIGN - margin - drop
    warning = trip - T_WARNING_BELOW
    if warning <= sink:
        raise ValueError(f"a margin of {margin:.1f} K puts the warning level at {warning:.1f} degC, not above the heat sink at rated load "
                         f"({sink:.1f} degC): the converter would warn in normal operation")
    loss_over = lc.position_loss(lc.peak_current(OVERLOAD), tt.T_LOSS)["total"]
    extra = loss_over - loss
    swing_rated, swing_over = ripple_swing(1.0), ripple_swing(OVERLOAD)
    span = 20.0 * lc.TAU_SA
    final = overload_step(extra, sink, junction, span)
    t_warning = crossing(lambda t: overload_step(extra, sink, junction, t)["sensor"], warning, span)
    t_trip = crossing(lambda t: overload_step(extra, sink, junction, t)["sensor"], trip, span)
    still = tt.standstill(1.0)
    result = {
        "sensor_position": "on the heat sink, beside the devices",
        "junction_design_limit": q(lc.T_J_DESIGN, "degC"), "junction_device_limit": q(lc.MOSFET.t_j_max, "degC"),
        "junction_to_sink": q(r_js, "K/W"), "loss_per_device_at_rated_load": q(loss, "W"),
        "sink_at_rated_load": q(sink, "degC"), "junction_at_rated_load": q(junction, "degC"),
        "drop_junction_to_sink_at_rated_load": q(drop, "K"), "margin": q(margin, "K"),
        "trip_level_at_the_sensor": q(trip, "degC"), "warning_level_at_the_sensor": q(warning, "degC"),
        "headroom_from_rated_load_to_warning": q(warning - sink, "K"),
        "ambient_at_which_rated_load_warns": q(lc.T_AMBIENT + warning - sink, "degC"),
        "overload": {
            "load_share": q(OVERLOAD, "1"), "loss_per_device": q(loss_over, "W"), "extra_loss_per_device": q(extra, "W"),
            "drop_junction_to_sink": q(loss_over * r_js, "K"), "extra_drop": q(extra * r_js, "K"),
            "ripple_peak_above_mean": q(swing_over, "K"), "ripple_peak_above_mean_at_rated_load": q(swing_rated, "K"),
            "after_one_second": {"junction_rise": q(overload_step(extra, sink, junction, 1.0)["junction"] - junction, "K"),
                                 "sensor_rise": q(overload_step(extra, sink, junction, 1.0)["sensor"] - sink, "K")},
            "sink_if_it_lasted": q(final["sink"], "degC"), "junction_if_it_lasted": q(final["junction"], "degC"),
            "time_to_warning": q(t_warning, "s") if t_warning is not None else None,
            "time_to_trip": q(t_trip, "s") if t_trip is not None else None,
        },
        "standstill": {"loss_of_the_most_loaded_device": q(still["hottest"], "W"), "drop_junction_to_sink": q(still["hottest"] * r_js, "K"),
                       "junction_with_the_sink_at_the_trip_level": q(trip + still["hottest"] * r_js, "degC"),
                       "note": "at standstill one device carries the peak current without pause; the sensor on the sink cannot see it"},
    }
    if t_trip is not None:
        at = overload_step(extra, sink, junction, t_trip)
        result["overload"]["at_the_trip"] = {
            "sensor": q(at["sensor"], "degC"), "sink": q(at["sink"], "degC"), "sensor_behind_the_sink": q(at["sink"] - at["sensor"], "K"),
            "junction_mean": q(at["junction"], "degC"), "junction_peak": q(at["junction"] + swing_over, "degC"),
            "margin_left_to_design_limit": q(lc.T_J_DESIGN - at["junction"] - swing_over, "K"),
            "margin_used": q(margin - (lc.T_J_DESIGN - at["junction"] - swing_over), "K"),
            "within_design_limit": at["junction"] + swing_over <= lc.T_J_DESIGN,
        }
        result["overload"]["time_between_warning_and_trip"] = q(t_trip - t_warning, "s")
    return result


# ----------------------------------------------------------------------------- what the other labs compute (cached)

@lru_cache(maxsize=None)
def phase_metrics() -> dict:
    return core.phase_current_metrics(core.solve(OP))


@lru_cache(maxsize=None)
def turn_off_peak() -> float:
    """Peak drain voltage of a turn-off of the rated current with the sized gate drive, at the nominal DC link."""
    return dev.design_event("off").metrics["v_ds_peak"]


@lru_cache(maxsize=None)
def steady_chain() -> dict:
    return thermal_chain.analyse()


@lru_cache(maxsize=None)
def ripple_swing(load: float) -> float:
    """How far the peak of the junction temperature lies above its mean over the output period."""
    period = tt.junction_over_period(lc.loss_profile(lc.peak_current(load), tt.T_LOSS, tt.WINDOWS), OP.f_out)
    return period["peak"] - period["mean"]


# ----------------------------------------------------------------------------- the lab

def analyse(resistance: float = R_PRECHARGE, capacitance: float = C_LINK, close_share: float = CLOSE_SHARE,
            trip_current: float = I_TRIP, trip_voltage: float = V_TRIP, margin: float = T_MARGIN) -> dict:
    resistance, capacitance = core.positive("resistance", resistance), core.positive("capacitance", capacitance)
    close_share = share("close_share", close_share, 0.5, 1.0)
    trip_current, trip_voltage = core.positive("trip_current", trip_current), core.positive("trip_voltage", trip_voltage)
    margin = core.positive("margin", margin)
    r_loop = R_SOURCE + ESR_DC_LINK
    if resistance <= 10.0 * r_loop:
        raise ValueError(f"a pre-charge resistance of {resistance:g} Ohm is not large against the {r_loop:g} Ohm of the source and the capacitor")
    if R_BLEEDER / (resistance + R_BLEEDER) <= close_share:
        raise ValueError(f"with {resistance:g} Ohm in front of the bleeder of {R_BLEEDER:g} Ohm the link never reaches {100 * close_share:.0f} % of the source voltage")
    stored = 0.5 * capacitance * V_DC * V_DC

    direct = ring(V_DC, L_SOURCE, r_loop, capacitance)
    charge = precharge(V_DC, resistance, capacitance, close_share)
    residual = (1.0 - close_share) * V_DC
    bypass = ring(residual, L_SOURCE, r_loop, capacitance)
    timeout = TIMEOUT_FACTOR * charge["time_to_close"]
    fault_power = V_DC * V_DC / resistance
    fault_energy = fault_power * timeout

    # ---- the lab's checks of itself
    span = 12.0 * direct["decay_time"]
    numerical = ring_numerical(V_DC, L_SOURCE, r_loop, capacitance, span)
    checks = {
        "peak_current_closed_form_against_integration": abs(numerical["peak_current"] / direct["peak_current"] - 1.0),
        "peak_voltage_closed_form_against_integration": abs(numerical["peak_voltage"] / direct["peak_voltage"] - 1.0),
        "energy_in_loop_resistance_against_stored_energy": abs(numerical["energy_in_resistance"] / stored - 1.0),
        "energy_in_precharge_resistor_against_stored_energy": abs(precharge_energy_numerical(V_DC, resistance, capacitance) / stored - 1.0),
    }
    if max(checks.values()) > 2e-3:
        raise ValueError(f"internal check failed: closed forms and numerical integration differ ({checks})")
    hot = overtemperature(margin)
    chain = steady_chain()
    extra = hot["overload"]["extra_loss_per_device"]["value"]
    settled = overload_step(extra, hot["sink_at_rated_load"]["value"], hot["junction_at_rated_load"]["value"], 40.0 * lc.TAU_SA)
    steady_over = lc.junction_steady(hot["overload"]["loss_per_device"]["value"])
    if abs(settled["junction"] - steady_over["junction"]) > 1e-6 or abs(settled["sink"] - steady_over["sink"]) > 1e-6:
        raise ValueError("internal check failed: the overload step does not tend to the steady state of the thermal resistances")
    for t in (0.5, 5.0, 50.0, 500.0):
        now = overload_step(extra, hot["sink_at_rated_load"]["value"], hot["junction_at_rated_load"]["value"], t)
        if now["sensor"] > now["sink"] + 1e-12:
            raise ValueError("internal check failed: the sensor leads the heat sink")
    if abs(chain["temperatures"]["junction"]["value"] - chain["temperatures"]["sink"]["value"]
           - chain["loss"]["per_device"]["value"] * (lc.R_JC + lc.R_CS)) > 1e-9:
        raise ValueError("internal check failed: the drop from junction to sink is not the loss times the resistance")

    rows = []
    for r in RESISTANCES:
        p = precharge(V_DC, r, capacitance, close_share)
        rows.append({"resistance": q(r, "Ohm"), "peak_current": q(p["peak_current"], "A"), "time_constant": q(p["time_constant"], "s"),
                     "time_to_close": q(p["time_to_close"], "s"), "energy_in_resistor": q(p["energy_in_resistor"], "J"),
                     "peak_power": q(p["peak_power"], "W")})
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"precharge_resistance": q(resistance, "Ohm"), "dc_link_capacitance": q(capacitance, "F"), "close_share": q(close_share, "1"),
                   "overcurrent_threshold": q(trip_current, "A"), "overvoltage_threshold": q(trip_voltage, "V"), "temperature_margin": q(margin, "K")},
        "design": {"dc_link_voltage": q(V_DC, "V"), "rated_power": q(OP.power, "W"), "phase_inductance": q(L_PHASE, "H"),
                   "rated_peak_phase_current": q(OP.current_peak, "A"), "switching_frequency": q(OP.f_sw, "Hz"),
                   "blocking_voltage": q(dev.MOSFET.v_rated, "V"), "commutation_loop_inductance": q(dev.L_LOOP, "H"),
                   "dc_link_series_resistance": q(ESR_DC_LINK, "Ohm"), "junction_design_limit": q(lc.T_J_DESIGN, "degC")},
        "assumed": {"source_inductance": q(L_SOURCE, "H"), "source_resistance": q(R_SOURCE, "Ohm"), "timeout_factor": q(TIMEOUT_FACTOR, "1"),
                    "pulse_rating": q(PULSE_RATING, "J"), "attempts_in_a_row": ATTEMPTS, "bleeder": q(R_BLEEDER, "Ohm"),
                    "discharged_below": q(V_LOW, "V"), "list": ASSUMED},
        "direct_connection": {
            "loop_resistance": q(r_loop, "Ohm"), "characteristic_impedance": q(direct["characteristic_impedance"], "Ohm"),
            "damping_ratio": q(direct["damping_ratio"], "1"),
            "peak_current": q(direct["peak_current"], "A"), "time_of_peak_current": q(direct["time_of_peak_current"], "s"),
            "peak_capacitor_voltage": q(direct["peak_voltage"], "V"),
            "overshoot": q(direct["peak_voltage"] - V_DC, "V"),
            "exceeds_blocking_voltage": direct["peak_voltage"] > dev.MOSFET.v_rated,
            "lossless_peak_current": q(direct["lossless_peak_current"], "A"), "lossless_peak_voltage": q(direct["lossless_peak_voltage"], "V"),
            "ring_period": q(direct["ring_period"], "s"), "energy_lost_in_the_loop_resistance": q(stored, "J"),
            "ratio_to_rated_peak_phase_current": q(direct["peak_current"] / OP.current_peak, "1"),
        },
        "precharge": {
            "resistance": q(resistance, "Ohm"), "peak_current": q(charge["peak_current"], "A"), "peak_power": q(charge["peak_power"], "W"),
            "time_constant": q(charge["time_constant"], "s"), "time_constants_to_close": q(charge["time_constants_to_close"], "1"),
            "close_at": q(close_share * V_DC, "V"), "time_to_close": q(charge["time_to_close"], "s"),
            "stored_energy": q(stored, "J"), "energy_in_resistor": q(charge["energy_in_resistor"], "J"),
            "energy_in_resistor_at_close": q(charge["energy_in_resistor_at_close"], "J"),
            "energy_of_the_attempts_in_a_row": q(ATTEMPTS * stored, "J"), "attempts_within_pulse_rating": int(PULSE_RATING // stored),
            "largest_load_current_that_still_reaches_the_threshold": q(residual / resistance, "A"),
            "direct_peak_over_precharge_peak": q(direct["peak_current"] / charge["peak_current"], "1"),
        },
        "bypass": {
            "residual_step": q(residual, "V"), "peak_current": q(bypass["peak_current"], "A"),
            "resistive_bound": q(residual / r_loop, "A"), "peak_capacitor_voltage": q(close_share * V_DC + bypass["peak_voltage"], "V"),
            "share_of_the_direct_peak": q(bypass["peak_current"] / direct["peak_current"], "1"),
        },
        "against_resistance": {"rows": rows},
        "fault_during_precharge": {
            "fault": "the link is shorted, so the capacitor never charges and the resistor carries the whole source voltage",
            "power_in_resistor": q(fault_power, "W"), "timeout": q(timeout, "s"), "energy_at_timeout": q(fault_energy, "J"),
            "energy_at_timeout_over_stored_energy": q(fault_energy / stored, "1"),
            "pulse_rating": q(PULSE_RATING, "J"), "time_to_pulse_rating": q(PULSE_RATING / fault_power, "s"),
            "within_pulse_rating": fault_energy <= PULSE_RATING,
            "faulted_attempts_within_pulse_rating": int(PULSE_RATING // fault_energy),
        },
        "discharge": {"stored_energy": q(stored, "J"), "time_constant": q(R_BLEEDER * capacitance, "s"),
                      "time_to_low_voltage": q(R_BLEEDER * capacitance * math.log(V_DC / V_LOW), "s"),
                      "bleeder_power": q(V_DC * V_DC / R_BLEEDER, "W")},
        "overcurrent": overcurrent(trip_current),
        "overvoltage": overvoltage(trip_voltage, capacitance),
        "overtemperature": hot,
        "validation": {name: q(value, "1") for name, value in checks.items()},
        "cross_check": {"executed": False, "reason": "no AIPE tool sizes a pre-charge circuit or sets protection thresholds; the lab checks its "
                                                     "closed forms against its own numerical integration instead"},
        "assumptions": ASSUMED + ["Ideal source behind one inductance and one resistance; no load on the link during pre-charge.",
                                  "Output fault: the whole DC-link voltage across one phase inductance, which keeps its value up to its limit.",
                                  "Overvoltage: the rated power flows back into a link that nothing discharges; the turn-off overshoot of the "
                                  "sized gate drive at rated current is added unchanged.",
                                  "Overtemperature: a step of the loss in all six devices, evaluated at 150 degC; the sensor follows the sink "
                                  "with one time constant.", lc.DEVICE_NOTE, lc.COOLING_NOTE],
        "limitations": ["A model, not a measurement, and not compliance guidance: no contact bounce or arcing, no saturation, no cooling of the "
                        "resistor between attempts, no interaction between the protections. The rules that apply to a product decide the real "
                        "values.", lc.LIMITATIONS[0]],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--resistance", type=float, default=R_PRECHARGE, help="pre-charge resistance in Ohm (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=C_LINK, help="DC-link capacitance in F (default: %(default)s)")
    parser.add_argument("--close-share", type=float, default=CLOSE_SHARE, help="share of the source voltage at which the main contactor closes (default: %(default)s)")
    parser.add_argument("--trip-current", type=float, default=I_TRIP, help="overcurrent threshold in A (default: %(default)s)")
    parser.add_argument("--trip-voltage", type=float, default=V_TRIP, help="overvoltage threshold in V (default: %(default)s)")
    parser.add_argument("--margin", type=float, default=T_MARGIN, help="temperature margin in K (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.resistance, args.capacitance, args.close_share, args.trip_current, args.trip_voltage, args.margin)


if __name__ == "__main__":
    core.run_cli(main)
