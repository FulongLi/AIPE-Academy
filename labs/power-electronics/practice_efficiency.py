"""Lab - Measuring efficiency and loss: the uncertainty of a small difference, and the loss measured as heat.

Purpose
    The 10 kW inverter of the loss lessons loses about one per cent of what it carries. Model two ways of
    measuring that loss and find what each can say: the electrical way (input power minus output power, each read
    with an instrument of stated relative uncertainty) and the thermal way (the heat itself, read as the temperature
    rise of a heat sink of known thermal resistance or of a coolant of known flow). The lab propagates the
    uncertainties to first order and checks the propagation of the electrical way against a seeded Monte-Carlo run.
    It is a model of a measurement. No measurement was made.

Inputs (SI units)
    --u-power       relative standard uncertainty of each power reading, as a ratio (default 0.005, that is 0.5 %)
    --correlation   correlation coefficient between the errors of the two power readings, 0 to 1 (default 0:
                    independent)
    --delay         standard uncertainty of the delay between the voltage and the current channel in s
                    (default 10e-6)
    --samples       number of Monte-Carlo samples, 1000 to 200000 (default 20000)

Assumptions
    The converter is the inverter of loss_budget.py at rated load: its output power, loss and efficiency, the power
    factor of its AC side (inverter_core.py), the loss of its six switch positions on one heat sink, that sink's
    thermal resistance and time constant (loss_core.py, thermal_chain.py), and its filter inductor.
    Everything in ASSUMED is an assumed value that describes no product and is taken from no datasheet, standard or
    instrument specification: the instruments' uncertainties, the channel delay, the calibration of the heat sink,
    the temperature sensors, the coolant flow and the heat leak.
    Every uncertainty is a standard uncertainty (one standard deviation). Contributions are combined to first order
    (root of the sum of squares of the sensitivities times the uncertainties); errors are normally distributed in
    the Monte-Carlo run. The two power readings have the same relative uncertainty and the correlation given.
    The phase error of a power reading is taken at one frequency: P = V I cos(phi), so a phase error d_phi changes P
    by -P tan(phi) d_phi, and a delay t_d between the channels is d_phi = 2 pi f t_d.
    The heat sink is one thermal resistance with one time constant; the coolant is water with a constant heat
    capacity.

Outputs (JSON)
    inverter            what the other labs give: powers, loss, efficiency, power factor, heat sink
    electrical          loss and efficiency from input minus output power with their uncertainties, for --u-power
    precise             the same with the assumed precise instrument
    monte_carlo         standard deviations of loss and efficiency from the seeded run, against the formula, and
                        the share of simulated measurements in which the loss comes out negative
    against_instrument  uncertainty of loss and efficiency for six instrument uncertainties
    against_efficiency  the same at 10 kW output for converters of 90 % to 99.5 % efficiency
    power_reading       what one power reading's uncertainty is made of: voltage, current, phase; the phase term
                        at the inverter's AC side and at its filter inductor; the ripple's share
    heat_sink           the loss of the switch positions read from the heat sink's rise, with its uncertainty,
                        the waiting time, and what a reading taken too early would say
    calorimeter         the whole loss read from the temperature rise of a coolant flow, with its uncertainty
    efficiency_from_heat  efficiency from that loss and the input power
    comparison          the three ways side by side
    break_even          the efficiency above which the calorimeter beats each instrument
    validation, cross_check

Validation performed by the script
    Input power less output power equals the loss of loss_budget.py. The Monte-Carlo standard deviations of loss and
    efficiency agree with the first-order formulas within 3 % (more with fewer than 11000 samples). With fully correlated readings the uncertainty of the
    loss is the instrument's relative uncertainty times the loss. The heat sink's rise over its resistance returns
    the loss of thermal_chain.py. At the break-even efficiency the two methods have the same relative uncertainty.

Limits
    A model of a measurement, not a measurement: it prepares for the laboratory and does not replace it. A real
    instrument's uncertainty depends on range, frequency, crest factor and temperature and is not one number; a real
    heat sink's resistance depends on its temperature and the air flow; a real calorimeter has heat leaks that must
    be found by calibration. Not guidance on any standard.

Reproduce
    python labs/power-electronics/practice_efficiency.py
    python labs/power-electronics/practice_efficiency.py --u-power 0.001
    python labs/power-electronics/practice_efficiency.py --correlation 0.9
    python labs/power-electronics/practice_efficiency.py --delay 1e-6
"""
from __future__ import annotations

import argparse
import math
import random
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import loss_budget  # noqa: E402
import loss_core as lc  # noqa: E402
import thermal_chain  # noqa: E402

MODEL = "aipe-academy-practice-efficiency-1"

# ---- assumed values: they describe no product and are taken from no datasheet, standard or instrument specification
U_ORDINARY = 0.005            # 1, relative standard uncertainty of a power reading with an ordinary instrument
U_PRECISE = 0.001             # 1, the same with a precise power analyser
U_VOLTAGE = 0.003             # 1, voltage channel of the ordinary instrument
U_CURRENT = 0.004             # 1, current channel of the ordinary instrument
DELAY = 10e-6                 # s, standard uncertainty of the delay between the voltage and the current channel
U_SINK_RESISTANCE = 0.02      # 1, relative standard uncertainty of the heat sink's resistance after calibration
U_SINK_TEMPERATURE = 0.5      # K, each of the two temperature readings (sink and ambient)
FLOW = 0.005                  # kg/s of water through the calorimeter (0.3 litres per minute)
C_WATER = 4180.0              # J/(kg K), heat capacity of water, rounded
U_FLOW = 0.01                 # 1, relative standard uncertainty of the flow
U_COOLANT_TEMPERATURE = 0.05  # K, each of the two temperature readings (inlet and outlet)
U_LEAK = 1.0                  # W, heat that leaves by another way than the coolant, after calibration
SETTLING_TIME_CONSTANTS = 5   # time constants waited before the heat sink is read

ASSUMED = [
    f"Ordinary instrument: each power reading with a relative standard uncertainty of {100 * U_ORDINARY:.1f} % (assumed), made of "
    f"{100 * U_VOLTAGE:.1f} % in the voltage channel and {100 * U_CURRENT:.1f} % in the current channel (assumed).",
    f"Precise instrument: {100 * U_PRECISE:.1f} % for each power reading (assumed).",
    f"Delay between the voltage and the current channel known to {1e6 * DELAY:.0f} us (assumed).",
    f"Heat sink calibrated with a DC heater to {100 * U_SINK_RESISTANCE:.0f} % of its thermal resistance (assumed); sink and ambient "
    f"temperature each read to {U_SINK_TEMPERATURE:.1f} K (assumed).",
    f"Calorimeter: {1e3 * FLOW:.0f} g/s of water known to {100 * U_FLOW:.0f} % (assumed), inlet and outlet temperature each read to "
    f"{U_COOLANT_TEMPERATURE:.2f} K (assumed), heat leak known to {U_LEAK:.0f} W after calibration (assumed).",
    f"The heat sink is read after {SETTLING_TIME_CONSTANTS} of its time constants (assumed).",
]

INSTRUMENT_STEPS = (0.0002, 0.0005, 0.001, 0.002, 0.005, 0.01)
EFFICIENCIES = (0.90, 0.95, 0.97, 0.98, 0.99, 0.995)
SAMPLES = 20000
SEED = 4                       # fixed: the run is the same every time
MC_TOLERANCE = 0.03
q = lc.q


@lru_cache(maxsize=None)
def inverter() -> dict:
    """The operating point under test, taken from the labs of the loss and thermal lessons."""
    budget = loss_budget.budget(1.0, lc.T_J_DESIGN, lc.F_SW, 1)
    chain = thermal_chain.analyse()
    closed = lc.core.closed_form_currents(lc.OP.current_peak, lc.OP.modulation_index, lc.OP.bridge_displacement_factor)
    return {"output": budget["output"], "loss": budget["total"], "input": budget["output"] + budget["total"],
            "efficiency": budget["efficiency"], "power_factor": lc.OP.power_factor, "frequency": lc.OP.f_out,
            "sink_loss": chain["loss"]["on_the_sink"]["value"], "sink_rise": chain["temperatures"]["rise_sink_to_ambient"]["value"],
            "sink_resistance": lc.R_SA, "sink_time_constant": lc.TAU_SA, "phase_rms": closed["phase_rms"],
            "ripple_rms": loss_budget.ripple_rms(lc.F_SW)}


# ---- the electrical way: a difference of two readings

def difference_uncertainty(p_in: float, p_out: float, u: float, correlation: float = 0.0) -> float:
    """Standard uncertainty of p_in - p_out when each is read with the relative standard uncertainty u."""
    return u * math.sqrt(max(p_in ** 2 + p_out ** 2 - 2.0 * correlation * p_in * p_out, 0.0))


def ratio_uncertainty(efficiency: float, u: float, correlation: float = 0.0) -> float:
    """Standard uncertainty of p_out / p_in, to first order."""
    return efficiency * u * math.sqrt(max(2.0 - 2.0 * correlation, 0.0))


def electrical(p_out: float, efficiency: float, u: float, correlation: float = 0.0) -> dict:
    """Loss and efficiency of a converter from its two power readings."""
    p_in = p_out / efficiency
    loss = p_in - p_out
    u_loss = difference_uncertainty(p_in, p_out, u, correlation)
    return {"input": p_in, "output": p_out, "loss": loss, "u_input": u * p_in, "u_output": u * p_out, "u_loss": u_loss,
            "u_loss_relative": u_loss / loss, "u_efficiency": ratio_uncertainty(efficiency, u, correlation)}


def monte_carlo(p_in: float, p_out: float, u: float, correlation: float, samples: int, seed: int = SEED) -> dict:
    """Standard deviations of loss and efficiency over simulated pairs of readings with normal errors."""
    rng = random.Random(seed)
    shared, own = math.sqrt(correlation), math.sqrt(1.0 - correlation)
    losses, ratios = [], []
    for _ in range(samples):
        common = rng.gauss(0.0, 1.0)
        read_in = p_in * (1.0 + u * (shared * common + own * rng.gauss(0.0, 1.0)))
        read_out = p_out * (1.0 + u * (shared * common + own * rng.gauss(0.0, 1.0)))
        losses.append(read_in - read_out)
        ratios.append(read_out / read_in)

    def spread(values: list[float]) -> tuple[float, float]:
        mean = math.fsum(values) / len(values)
        return mean, math.sqrt(math.fsum((x - mean) ** 2 for x in values) / (len(values) - 1))

    (loss_mean, loss_std), (ratio_mean, ratio_std) = spread(losses), spread(ratios)
    return {"loss_mean": loss_mean, "loss_std": loss_std, "efficiency_mean": ratio_mean, "efficiency_std": ratio_std,
            "negative_losses": sum(1 for x in losses if x < 0.0) / samples}


# ---- what one power reading's uncertainty is made of

def phase_error(delay: float, frequency: float) -> float:
    """Phase error in rad that a delay between the channels makes at one frequency."""
    return 2.0 * math.pi * frequency * delay


def power_error(power_factor: float, delay: float, frequency: float) -> float:
    """Relative error of P = V I cos(phi) caused by the delay: tan(phi) times the phase error."""
    return math.sqrt(1.0 - power_factor ** 2) / power_factor * phase_error(delay, frequency)


def reading_uncertainty(u_voltage: float, u_current: float, power_factor: float, delay: float, frequency: float) -> float:
    return math.sqrt(u_voltage ** 2 + u_current ** 2 + power_error(power_factor, delay, frequency) ** 2)


def inductor() -> dict:
    """One filter inductor at the fundamental: what it loses and what it only exchanges."""
    point = inverter()
    active = lc.R_INDUCTOR * point["phase_rms"] ** 2 + lc.P_CORE / 3.0
    reactive = 2.0 * math.pi * point["frequency"] * lc.OP.l_phase * point["phase_rms"] ** 2
    return {"active": active, "reactive": reactive, "power_factor": active / math.hypot(active, reactive)}


# ---- the thermal way

def sink_reading(loss: float, resistance: float, u_resistance: float, u_temperature: float) -> dict:
    """Loss from the rise of a heat sink of known resistance: P = rise / R."""
    rise = loss * resistance
    u_rise = math.sqrt(2.0) * u_temperature
    relative = math.hypot(u_resistance, u_rise / rise)
    return {"rise": rise, "u_rise": u_rise, "u_loss_relative": relative, "u_loss": relative * loss}


def settled_share(time: float, time_constant: float) -> float:
    """Share of its final rise that a heat sink of one time constant has reached after a step of loss."""
    return 1.0 - math.exp(-time / time_constant)


def flow_reading(loss: float, flow: float, u_flow: float, u_temperature: float, u_leak: float) -> dict:
    """Loss from the temperature rise of a coolant: P = flow c rise."""
    rise = loss / (flow * C_WATER)
    u_rise = math.sqrt(2.0) * u_temperature
    parts = {"flow": u_flow, "temperature_rise": u_rise / rise, "heat_leak": u_leak / loss}
    relative = math.sqrt(sum(value ** 2 for value in parts.values()))
    return {"rise": rise, "u_rise": u_rise, "parts": parts, "u_loss_relative": relative, "u_loss": relative * loss}


def efficiency_from_loss(loss: float, u_loss: float, p_in: float, u_in_relative: float) -> dict:
    """Efficiency as 1 - loss / p_in with its standard uncertainty."""
    share = loss / p_in
    return {"efficiency": 1.0 - share, "u_efficiency": share * math.hypot(u_loss / loss, u_in_relative)}


def break_even(u: float, thermal_relative: float, p_out: float) -> float | None:
    """Efficiency at which the electrical way has the relative uncertainty of the thermal way (bisection)."""
    def excess(efficiency: float) -> float:
        return electrical(p_out, efficiency, u)["u_loss_relative"] - thermal_relative
    low, high = 0.01, 1.0 - 1e-9
    if excess(low) > 0.0:
        return None
    for _ in range(100):
        middle = 0.5 * (low + high)
        low, high = (middle, high) if excess(middle) < 0.0 else (low, middle)
    return 0.5 * (low + high)


def summary(e: dict) -> dict:
    return {"loss": q(e["loss"], "W"), "u_input_power": q(e["u_input"], "W"), "u_output_power": q(e["u_output"], "W"),
            "u_loss": q(e["u_loss"], "W"), "u_loss_relative": q(e["u_loss_relative"], "1"),
            "expanded_u_loss_k2": q(2.0 * e["u_loss"], "W"), "u_efficiency": q(e["u_efficiency"], "1")}


def analyse(u_power: float = U_ORDINARY, correlation: float = 0.0, delay: float = DELAY, samples: int = SAMPLES) -> dict:
    u_power, delay, correlation = lc.positive("u_power", u_power), lc.positive("delay", delay), lc.finite("correlation", correlation)
    if u_power > 0.05:
        raise ValueError("u_power must not exceed 0.05: the first-order propagation is for small relative uncertainties")
    if not 0.0 <= correlation <= 1.0:
        raise ValueError("correlation must lie between 0 and 1")
    if delay > 1e-3:
        raise ValueError("delay must not exceed 1e-3 s")
    if isinstance(samples, bool) or not isinstance(samples, int) or not 1000 <= samples <= 200000:
        raise ValueError("samples must be an integer from 1000 to 200000")
    point = inverter()
    p_in, p_out, loss, efficiency = point["input"], point["output"], point["loss"], point["efficiency"]
    if abs((p_in - p_out) - loss) > 1e-9 or abs(p_out / p_in - efficiency) > 1e-12:
        raise ValueError("internal check failed: the powers do not give the loss and efficiency of the loss budget")

    chosen = electrical(p_out, efficiency, u_power, correlation)
    precise = electrical(p_out, efficiency, U_PRECISE, correlation)
    run = monte_carlo(p_in, p_out, u_power, correlation, samples)
    # With fully correlated readings the efficiency has no spread at all: compare only what the formula does not put at zero.
    differences = {"loss": run["loss_std"] / chosen["u_loss"] - 1.0,
                   "efficiency": run["efficiency_std"] / chosen["u_efficiency"] - 1.0 if chosen["u_efficiency"] > 1e-12 else run["efficiency_std"]}
    tolerance = max(MC_TOLERANCE, 4.5 / math.sqrt(2.0 * samples))     # the spread of a standard deviation over n samples is 1 / sqrt(2 n)
    if max(abs(x) for x in differences.values()) > tolerance:
        raise ValueError("internal check failed: the Monte-Carlo run does not confirm the first-order propagation")
    if abs(difference_uncertainty(p_in, p_out, u_power, 1.0) - u_power * loss) > 1e-9:
        raise ValueError("internal check failed: fully correlated readings must leave the instrument's uncertainty of the loss alone")

    # one power reading
    choke = inductor()
    w = 2.0 * math.pi * point["frequency"]
    ac_error = power_error(point["power_factor"], delay, point["frequency"])
    choke_error = power_error(choke["power_factor"], delay, point["frequency"])
    ripple_loss = (lc.POSITIONS * lc.MOSFET.r_on(lc.T_J_DESIGN) / 2.0 + 3.0 * lc.R_INDUCTOR) * point["ripple_rms"] ** 2

    # heat
    sink = sink_reading(point["sink_loss"], point["sink_resistance"], U_SINK_RESISTANCE, U_SINK_TEMPERATURE)
    if abs(sink["rise"] - point["sink_rise"]) > 1e-9:
        raise ValueError("internal check failed: the heat sink's rise is not that of thermal_chain.py")
    tau = point["sink_time_constant"]
    flow = flow_reading(loss, FLOW, U_FLOW, U_COOLANT_TEMPERATURE, U_LEAK)
    from_heat = efficiency_from_loss(loss, flow["u_loss"], p_in, u_power)
    if abs(from_heat["efficiency"] - efficiency) > 1e-12:
        raise ValueError("internal check failed: the efficiency from the loss is not that of the loss budget")
    even = {name: break_even(u, flow["u_loss_relative"], p_out) for name, u in (("chosen", u_power), ("precise", U_PRECISE))}
    for name, u in (("chosen", u_power), ("precise", U_PRECISE)):
        if even[name] is not None and abs(electrical(p_out, even[name], u)["u_loss_relative"] - flow["u_loss_relative"]) > 1e-6:
            raise ValueError("internal check failed: the break-even efficiency does not equalise the two methods")

    def even_quantity(value):
        return q(value, "1") if value is not None else {"value": None, "unit": "1", "note": "the calorimeter is better at every efficiency above 1 %"}

    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"u_power": q(u_power, "1"), "correlation": q(correlation, "1"), "channel_delay": q(delay, "s"), "samples": samples},
        "assumed": {
            "u_ordinary": q(U_ORDINARY, "1"), "u_precise": q(U_PRECISE, "1"), "u_voltage": q(U_VOLTAGE, "1"), "u_current": q(U_CURRENT, "1"),
            "channel_delay": q(DELAY, "s"), "u_sink_resistance": q(U_SINK_RESISTANCE, "1"), "u_sink_temperature": q(U_SINK_TEMPERATURE, "K"),
            "flow": q(FLOW, "kg/s"), "heat_capacity": q(C_WATER, "J/(kg K)"), "u_flow": q(U_FLOW, "1"),
            "u_coolant_temperature": q(U_COOLANT_TEMPERATURE, "K"), "u_heat_leak": q(U_LEAK, "W"),
            "settling_time_constants": SETTLING_TIME_CONSTANTS,
        },
        "inverter": {
            "output_power": q(p_out, "W"), "input_power": q(p_in, "W"), "loss": q(loss, "W"), "efficiency": q(efficiency, "1"),
            "power_factor": q(point["power_factor"], "1"), "output_frequency": q(point["frequency"], "Hz"),
            "loss_on_the_heat_sink": q(point["sink_loss"], "W"), "sink_to_ambient": q(point["sink_resistance"], "K/W"),
            "sink_rise": q(point["sink_rise"], "K"), "sink_time_constant": q(tau, "s"),
        },
        "electrical": summary(chosen),
        "precise": summary(precise),
        "monte_carlo": {
            "samples": samples, "seed": SEED,
            "loss_mean": q(run["loss_mean"], "W"), "loss_standard_deviation": q(run["loss_std"], "W"), "loss_formula": q(chosen["u_loss"], "W"),
            "efficiency_standard_deviation": q(run["efficiency_std"], "1"), "efficiency_formula": q(chosen["u_efficiency"], "1"),
            "relative_difference_loss": q(differences["loss"], "1"), "relative_difference_efficiency": q(differences["efficiency"], "1"),
            "share_of_runs_with_a_negative_loss": q(run["negative_losses"], "1"),
            "share_expected_from_the_normal_distribution": q(0.5 * math.erfc(loss / chosen["u_loss"] / math.sqrt(2.0)), "1"),
        },
        "against_instrument": {"rows": [
            {"u_power": q(u, "1"), **{key: value for key, value in summary(electrical(p_out, efficiency, u, correlation)).items()
                                      if key in ("u_loss", "u_loss_relative", "u_efficiency")}} for u in INSTRUMENT_STEPS]},
        "against_efficiency": {"rows": [
            {"efficiency": q(eta, "1"), **{key: value for key, value in summary(electrical(p_out, eta, u_power, correlation)).items()
                                           if key in ("loss", "u_loss", "u_loss_relative", "u_efficiency")}} for eta in EFFICIENCIES]},
        "power_reading": {
            "u_voltage": q(U_VOLTAGE, "1"), "u_current": q(U_CURRENT, "1"), "u_gain": q(math.hypot(U_VOLTAGE, U_CURRENT), "1"),
            "phase_error": q(w * delay, "rad"), "phase_error_degrees": q(math.degrees(w * delay), "deg"),
            "ac_side": {"power_factor": q(point["power_factor"], "1"), "tan_phi": q(math.sqrt(1.0 - point["power_factor"] ** 2) / point["power_factor"], "1"),
                        "power_error_relative": q(ac_error, "1"), "power_error": q(ac_error * p_out, "W"),
                        "as_share_of_the_loss": q(ac_error * p_out / loss, "1"),
                        "u_power_with_phase": q(reading_uncertainty(U_VOLTAGE, U_CURRENT, point["power_factor"], delay, point["frequency"]), "1")},
            "inductor": {"loss": q(choke["active"], "W"), "reactive_power": q(choke["reactive"], "var"), "power_factor": q(choke["power_factor"], "1"),
                         "power_error_relative": q(choke_error, "1"), "power_error": q(choke_error * choke["active"], "W")},
            "at_the_switching_frequency": {"frequency": q(lc.F_SW, "Hz"), "phase_error_degrees": q(math.degrees(phase_error(delay, lc.F_SW)), "deg")},
            "ripple": {"phase_current_ripple_rms": q(point["ripple_rms"], "A"), "loss_it_adds": q(ripple_loss, "W"),
                       "as_share_of_the_loss": q(ripple_loss / loss, "1")},
        },
        "heat_sink": {
            "loss": q(point["sink_loss"], "W"), "share_of_the_whole_loss": q(point["sink_loss"] / loss, "1"),
            "resistance": q(point["sink_resistance"], "K/W"), "rise": q(sink["rise"], "K"), "u_rise": q(sink["u_rise"], "K"),
            "u_resistance": q(U_SINK_RESISTANCE, "1"), "u_loss_relative": q(sink["u_loss_relative"], "1"), "u_loss": q(sink["u_loss"], "W"),
            "calibration_heater": {"power": q(point["sink_loss"], "W"), "u_power": q(u_power * point["sink_loss"], "W")},
            "waiting": {"time_constant": q(tau, "s"), "time": q(SETTLING_TIME_CONSTANTS * tau, "s"),
                        "short_of_the_final_rise": q(1.0 - settled_share(SETTLING_TIME_CONSTANTS * tau, tau), "1")},
            "read_too_early": [{"time": q(k * tau, "s"), "share_of_the_final_rise": q(settled_share(k * tau, tau), "1"),
                                "rise": q(sink["rise"] * settled_share(k * tau, tau), "K"),
                                "apparent_loss": q(point["sink_loss"] * settled_share(k * tau, tau), "W")} for k in range(1, 7)],
        },
        "calorimeter": {
            "loss": q(loss, "W"), "flow": q(FLOW, "kg/s"), "heat_capacity": q(C_WATER, "J/(kg K)"), "rise": q(flow["rise"], "K"),
            "u_rise": q(flow["u_rise"], "K"), "contributions": {key: q(value, "1") for key, value in flow["parts"].items()},
            "u_loss_relative": q(flow["u_loss_relative"], "1"), "u_loss": q(flow["u_loss"], "W"),
            "expanded_u_loss_k2": q(2.0 * flow["u_loss"], "W"),
        },
        "efficiency_from_heat": {"efficiency": q(from_heat["efficiency"], "1"), "u_efficiency": q(from_heat["u_efficiency"], "1"),
                                 "u_input_power_relative": q(u_power, "1")},
        "comparison": [
            {"method": "input minus output power, chosen instrument", "u_loss": q(chosen["u_loss"], "W"),
             "u_loss_relative": q(chosen["u_loss_relative"], "1"), "u_efficiency": q(chosen["u_efficiency"], "1")},
            {"method": "input minus output power, precise instrument", "u_loss": q(precise["u_loss"], "W"),
             "u_loss_relative": q(precise["u_loss_relative"], "1"), "u_efficiency": q(precise["u_efficiency"], "1")},
            {"method": "heat carried by the coolant", "u_loss": q(flow["u_loss"], "W"),
             "u_loss_relative": q(flow["u_loss_relative"], "1"), "u_efficiency": q(from_heat["u_efficiency"], "1")},
        ],
        "break_even": {"chosen_instrument": even_quantity(even["chosen"]), "precise_instrument": even_quantity(even["precise"]),
                       "note": "Efficiency of a 10 kW converter above which the calorimeter states the loss better than the difference of two readings, "
                               "with the relative uncertainty the calorimeter has at this inverter's loss."},
        "validation": {
            "powers_give_the_loss_of_the_budget": True,
            "monte_carlo_confirms_the_formula_within": q(tolerance, "1"),
            "largest_monte_carlo_difference": q(max(abs(x) for x in differences.values()), "1"),
            "correlated_readings_leave_the_instrument_uncertainty_of_the_loss": True,
            "sink_rise_is_that_of_thermal_chain": True,
        },
        "cross_check": {"executed": False, "reason": "no AIPE tool measures or computes a measurement uncertainty; "
                                                     "the lab checks its propagation against its own Monte-Carlo run instead"},
        "assumptions": ASSUMED + ["Standard uncertainties, combined to first order; the two power readings have the same relative uncertainty; "
                                  "the phase error is taken at the fundamental; the heat sink has one resistance and one time constant.",
                                  lc.DEVICE_NOTE, lc.COOLING_NOTE],
        "limitations": ["A model of a measurement: no measurement was made. A real instrument's uncertainty depends on range, frequency and "
                        "waveform; a real heat sink's resistance on temperature and air flow; a real calorimeter on its heat leaks.",
                        lc.LIMITATIONS[0]],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--u-power", type=float, default=U_ORDINARY, help="relative standard uncertainty of each power reading (default: %(default)s)")
    parser.add_argument("--correlation", type=float, default=0.0, help="correlation of the two readings' errors, 0 to 1 (default: %(default)s)")
    parser.add_argument("--delay", type=float, default=DELAY, help="uncertainty of the channel delay in s (default: %(default)s)")
    parser.add_argument("--samples", type=int, default=SAMPLES, help="Monte-Carlo samples (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.u_power, args.correlation, args.delay, args.samples)


if __name__ == "__main__":
    lc.run_cli(main)
