"""Lab - The converter on a weak grid: short-circuit ratio, the power limit of the connection and the loop of the PLL.

Purpose
    The converter of the course network is small against bus 4. On the weak connection of the design it stands alone
    behind a pure reactance to a stiff source, and that reactance is one over the short-circuit ratio on the
    converter's own rating. The lab turns each ratio of the design into a reactance, follows the voltage at the
    connection point as the converter injects power, finds the largest power the connection carries with and without
    reactive power, says what current and voltage those limits would ask of the converter, and then puts the reactance into the loop of the converter's phase-locked loop (PLL): what is
    left of its loop gain, how strong the positive feedback through the inductance is, and at which natural
    frequency the loop loses stability.

Inputs (SI units)
    --power        active power in W that the converter's active current would give at nominal voltage: its current
                   reference (default: the design's 10 kW; another value is a variation)
    --reactive     reactive power in var supplied at the connection point for the second voltage curve (default: all
                   that the rating leaves beside the active power)
    --bandwidth    the natural frequency of the PLL in Hz: the design calls this natural frequency the bandwidth
                   (default: the design's 20 Hz; another value is a variation)
    --damping      damping ratio of the PLL (default: the design's, assumed)
    --jump-deg     phase jump of the stiff source in degrees for the simulated response (default 20, the test signal of the PLL lesson)

Assumptions
    Every parameter is the assumed one of the running design. Balanced three-phase conditions, one phase, per unit on
    the converter's own rating at 400 V. The grid is a stiff source of 1.0 pu behind a pure inductance: no
    resistance, no capacitance, no load beside the converter. For the voltage curves the converter holds the active
    and the reactive power at the connection point. For the PLL the converter is an ideal current source: its current
    equals a constant reference on the axes of its own PLL at every instant (a current loop much faster than the
    PLL), with no reactive current; the PLL is the loop of labs/power-systems/ps_pll.py, which divides the q-axis
    voltage by the nominal peak phase voltage, with no filter and no delay on the measured voltage. Under these
    assumptions the voltage across the inductance is the inductance times the current times the frequency of the
    PLL's own axes, exactly, so the q-axis voltage the PLL measures is

        v_q = -E sin(delta) + (omega_0 + d_omega) L i_d        delta: angle of the PLL ahead of the source

    and the small-signal loop has the characteristic polynomial

        (1 - K_p a) s^2 + (K_p c - K_i a) s + K_i c,           c = cos(delta_0),  a = L i_d / V = x i_d / omega_0

Outputs (JSON)
    converter       rating, base impedance, rated current, the active current reference in per unit
    bus_4           the short-circuit ratio of bus 4 for the one converter and the impedance behind it on the converter's base
    weak            one row for each short-circuit ratio of the design, in ascending order (the steps of the interactive
                    figure): reactance, power limit at unity power factor, the operating point at the current
                    reference and at rated current, what reactive power does (with the current and the voltage at each
                    limit, and whether the converter's assumed current limit and the voltage band allow them), and
                    the PLL on that reactance
    pll             the gains of the PLL and the model of the loop
    variation_of_bandwidth   at the weakest connection: the natural frequency at which the loop loses stability

Validation performed by the script
    The power limit and the voltage at it equal those of labs/power-systems/ps_voltage_stability.py for a pure
    reactance at unity power factor; the voltage equals that of labs/power-systems/ps_ride_through.py; the operating
    point of the current source lies on the voltage curve; the simulated linearised loop equals the closed-form
    solution built from the roots of the characteristic polynomial, and the loop with the sine returns to the same
    angle; a natural frequency just below the stated limit is stable and one just above is not. The lab raises an
    error if one of these fails.

Method
    Closed forms; the response to a phase jump by the classical fourth-order Runge-Kutta method with a fixed step of
    50 us over 0.4 s, written here; no solver library.

Limits
    A model of the mechanism, not of a product: an ideal current source, a pure inductance and an unfiltered
    measurement. In this model the natural frequency of the closed loop grows without bound as the leading
    coefficient goes to zero, so the stated limit is a result of the model and a real boundary lies lower; it is
    not computed here. A filter on the measured voltage, a current loop of finite speed, sampling delay, the resistance and
    capacitance of a real grid and an outer loop for power or voltage all change where the loop loses stability;
    none is in this lab. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_weak_grid.py
    python labs/power-systems/ps_weak_grid.py --bandwidth 60
    python labs/power-systems/ps_weak_grid.py --power 5000
"""
from __future__ import annotations

import argparse
import cmath
import math

import network_design as nd
import ps_pll
import ps_ride_through
import ps_voltage_stability
from ps_network import cq, finite, header, q, require, run_cli

MODEL = "aipe-academy-ps-weak-grid-1"
RATIOS = tuple(sorted(nd.WEAK_GRID_RATIOS))   # the steps of the interactive figure, in ascending order
ASSUMED = list(nd.ASSUMED) + [
    "The weak connection is a stiff source of 1.0 pu behind a pure inductance; the converter is alone on it.",
    "For the PLL the converter is an ideal current source on the axes of its own PLL, with no reactive current, and the PLL measures the voltage without filter or delay.",
]
LIMITATIONS = [
    "One phase of a balanced system in per unit on the converter's rating; no resistance, capacitance or load in the grid.",
    "The loop of the PLL is modelled without a filter on the measured voltage, without the dynamics of the current loop, without sampling delay and without "
    "an outer loop; each of these moves the point where a real converter loses stability.",
    "A model result, not a measurement.",
]


# ----------------------------------------------------------------------------- the connection
def reactance(ratio: float) -> float:
    """Reactance of the weak connection in per unit on the converter's own rating: one over the short-circuit ratio."""
    return nd.weak_grid_reactance(ratio) / nd.converter_base_impedance()


def power_limit(x: float, reactive: float = 0.0, source: float = 1.0) -> float:
    """Largest active power in per unit that a bus can inject through x into a source, while it supplies `reactive`
    (per unit) at the bus; zero where the connection cannot even carry that reactive power."""
    return math.sqrt(max(source ** 4 / (4.0 * x * x) + source ** 2 * reactive / x, 0.0))


def voltages(x: float, p: float, reactive: float = 0.0, source: float = 1.0) -> tuple[float, ...]:
    """Voltage magnitudes in per unit at the bus that injects p + j reactive through x into the source: the upper and
    the lower solution, one at the limit, none beyond it."""
    b = source ** 2 + 2.0 * x * reactive
    root = b * b - 4.0 * x * x * (p * p + reactive * reactive)
    if root < 0.0 or b <= 0.0:
        return ()
    upper, lower = math.sqrt((b + math.sqrt(root)) / 2.0), math.sqrt(max(b - math.sqrt(root), 0.0) / 2.0)
    return (upper, lower) if root > 0.0 else (upper,)


def curve(x: float, reactive: float = 0.0, points: int = 60) -> list[tuple[float, float]]:
    """The voltage against the injected power as (power, voltage) in per unit: along the upper solutions to the limit
    and back along the lower ones."""
    top = power_limit(x, reactive)
    if top <= 0.0:
        return []
    powers = [top * math.sin(0.5 * math.pi * k / points) for k in range(points)]
    upper = [(p, voltages(x, p, reactive)[0]) for p in powers]
    lower = [(p, voltages(x, p, reactive)[-1]) for p in powers]
    nose = math.sqrt((1.0 + 2.0 * x * reactive) / 2.0)
    return upper + [(top, nose)] + lower[::-1]


def at_limit(x: float, reactive: float, source: float = 1.0) -> tuple[float, float]:
    """The voltage and the current in per unit at the power limit with `reactive` supplied at the bus."""
    voltage = math.sqrt((source ** 2 + 2.0 * x * reactive) / 2.0)
    return voltage, math.hypot(power_limit(x, reactive, source), reactive) / voltage


def allowed(voltage: float, current: float) -> dict:
    """Whether the converter's assumed current limit and the assumed voltage band of the design allow a point."""
    return {"within_current_limit": current <= nd.CONVERTER_CURRENT_LIMIT, "within_rated_current": current <= 1.0 + 1e-12,
            "within_voltage_band": abs(voltage - 1.0) <= nd.VOLTAGE_BAND + 1e-12}


def holding(x: float, p: float, voltage: float = 1.0, source: float = 1.0) -> float | None:
    """Reactive power in per unit the bus must supply so that its voltage is `voltage` while it injects p; None where
    no reactive power does that."""
    inside = source ** 2 - (x * p / voltage) ** 2
    return None if inside < 0.0 else voltage * (voltage - math.sqrt(inside)) / x


def current_source(x: float, current: float, source: float = 1.0) -> dict | None:
    """The operating point of a converter that lays the active current `current` (per unit) on the voltage it measures:
    the angle of that voltage ahead of the source in rad, its magnitude and the power, per unit. None where x times
    the current reaches the source voltage: no voltage is left to lock to."""
    sine = x * current / source
    if sine >= 1.0:
        return None
    angle = math.asin(sine)
    voltage = source * math.cos(angle)
    return {"angle": angle, "voltage": voltage, "power": voltage * current}


# ----------------------------------------------------------------------------- the PLL behind the reactance
def loop(x: float, current: float, bandwidth: float, damping: float, source: float = 1.0) -> dict | None:
    """The small-signal loop of the PLL of a current source behind x: what is left of the loop gain, the feedback
    through the inductance, the characteristic polynomial and its roots, and the natural frequencies at which a
    coefficient changes sign. None where the PLL has nothing to lock to."""
    point = current_source(x, current, source)
    if point is None:
        return None
    omega_0 = 2.0 * math.pi * nd.FREQUENCY
    _, kp, ki = ps_pll.gains(bandwidth, damping)
    c = source * math.cos(point["angle"])          # the slope of the q-axis voltage against the angle, over the nominal voltage
    a = x * current / omega_0                      # L i_d / V in s: the q-axis voltage per rad/s of the PLL's frequency
    m = 1.0 - kp * a
    coefficients = (m, kp * c - ki * a, ki * c)
    if m != 0.0:
        disc = cmath.sqrt(coefficients[1] ** 2 - 4.0 * m * coefficients[2])
        roots = tuple((-coefficients[1] + sign * disc) / (2.0 * m) for sign in (1.0, -1.0))
    else:
        roots = (complex(-coefficients[2] / coefficients[1]),)
    sine = math.sin(point["angle"])
    by_feedback = nd.FREQUENCY / (2.0 * damping * sine) if sine > 0.0 else math.inf         # 1 - K_p a = 0
    by_damping = 2.0 * damping * nd.FREQUENCY * c / sine if sine > 0.0 else math.inf        # K_p c - K_i a = 0
    return {"angle": point["angle"], "voltage": point["voltage"], "gain_left": c, "per_frequency": a, "feedback": kp * a, "margin": m,
            "coefficients": coefficients, "roots": roots, "stable": m > 0.0 and coefficients[1] > 0.0 and coefficients[2] > 0.0,
            "damping": coefficients[1] / (2.0 * math.sqrt(m * coefficients[2])) if m > 0.0 else None,
            "natural_frequency": math.sqrt(coefficients[2] / m) / (2.0 * math.pi) if m > 0.0 else None,
            "limit_by_feedback": by_feedback, "limit_by_damping": by_damping, "limit": min(by_feedback, by_damping)}


def simulate(x: float, current: float, bandwidth: float, damping: float, jump: float, linear: bool = False, window: float = 0.4,
             step: float = 50e-6) -> list[tuple[float, float]]:
    """The angle of the PLL after the source jumps ahead by `jump` rad at t = 0, as rows (time in s, angle the PLL has
    caught up by, in rad). The equations of the loop with the sine of the angle (`linear=True`: with its tangent at
    the operating point), classical Runge-Kutta, fixed step."""
    point = current_source(x, current)
    require(point is not None, "the PLL has no voltage to lock to at this current and reactance")
    omega_0 = 2.0 * math.pi * nd.FREQUENCY
    _, kp, ki = ps_pll.gains(bandwidth, damping)
    a, delta_0 = x * current / omega_0, point["angle"]
    m = 1.0 - kp * a
    require(abs(m) > 1e-9, "the feedback through the inductance equals one: the model has no solution at this natural frequency")

    def slope(delta: float, integral: float) -> tuple[float, float]:
        sine = math.sin(delta_0) + math.cos(delta_0) * (delta - delta_0) if linear else math.sin(delta)
        u = (-sine + x * current * (1.0 + integral / omega_0)) / m       # the q-axis voltage over the nominal voltage
        return kp * u + integral, ki * u

    delta, integral = delta_0 - jump, 0.0
    rows = [(0.0, 0.0)]
    for k in range(1, round(window / step) + 1):
        a1, b1 = slope(delta, integral)
        a2, b2 = slope(delta + 0.5 * step * a1, integral + 0.5 * step * b1)
        a3, b3 = slope(delta + 0.5 * step * a2, integral + 0.5 * step * b2)
        a4, b4 = slope(delta + step * a3, integral + step * b3)
        delta += step * (a1 + 2.0 * a2 + 2.0 * a3 + a4) / 6.0
        integral += step * (b1 + 2.0 * b2 + 2.0 * b3 + b4) / 6.0
        rows.append((k * step, delta - delta_0 + jump))
    return rows


def closed_form(t: float, model: dict, kp: float) -> float:
    """What is left of a unit phase jump at the time t in the linearised loop, from the roots of its polynomial."""
    s1, s2 = model["roots"]
    start, rate = 1.0, -kp * model["gain_left"] / model["margin"]
    if abs(s1 - s2) < 1e-9 * abs(s1):
        return ((start + (rate - s1 * start) * t) * cmath.exp(s1 * t)).real
    first = (rate - s2 * start) / (s1 - s2)
    return (first * cmath.exp(s1 * t) + (start - first) * cmath.exp(s2 * t)).real


def response(x: float, current: float, bandwidth: float, damping: float, jump_deg: float) -> dict:
    """The response to the phase jump: the overshoot of the linearised loop and of the loop with the sine, and how far
    the simulated linearised loop is from its closed form."""
    jump = math.radians(jump_deg)
    model = loop(x, current, bandwidth, damping)
    _, kp, _ = ps_pll.gains(bandwidth, damping)
    linear, sine = simulate(x, current, bandwidth, damping, jump, linear=True), simulate(x, current, bandwidth, damping, jump)
    worst = max(abs((jump - angle) / jump - closed_form(t, model, kp)) for t, angle in linear)
    return {"overshoot": q(max(max(angle for _, angle in linear) / jump - 1.0, 0.0), "1"),
            "overshoot_with_sine": q(max(max(angle for _, angle in sine) / jump - 1.0, 0.0), "1"),
            "final_error_with_sine": q(math.degrees(abs(sine[-1][1] - jump)), "deg"),
            "largest_departure_from_closed_form": q(worst, "1")}


# ----------------------------------------------------------------------------- one connection
def row(ratio: float, current: float, room: float, bandwidth: float, damping: float, jump_deg: float) -> dict:
    """Everything the lesson reads for one short-circuit ratio; `current` and `room` in per unit on the rating."""
    rating, amp = nd.converter_rating(), nd.converter_rated_current()
    x = reactance(ratio)
    ohm = nd.weak_grid_reactance(ratio)
    limit = power_limit(x)
    out = {
        "short_circuit_ratio": q(ratio, "1"), "reactance": q(x, "pu"), "reactance_ohm": q(ohm, "Ohm"),
        "inductance": q(ohm / (2.0 * math.pi * nd.FREQUENCY), "H"),
        "power_limit": q(limit, "pu"), "power_limit_w": q(limit * rating, "W"), "voltage_at_limit": q(voltages(x, limit)[0], "pu"),
        "current_at_limit": q(limit / voltages(x, limit)[0], "pu"),
        "delivers_the_rating": limit >= 1.0,
        "no_lock_at_current": q(1.0 / x, "pu"),
    }
    for name, value in (("at_reference", current), ("at_rated_current", 1.0)):
        point = current_source(x, value)
        if point is not None:
            out[name] = {"current": q(value, "pu"), "current_a": q(value * amp, "A"), "angle": q(math.degrees(point["angle"]), "deg"),
                         "voltage": q(point["voltage"], "pu"), "power": q(point["power"], "pu"), "power_w": q(point["power"] * rating, "W"),
                         "on_upper_branch": point["voltage"] >= voltages(x, limit)[0] - 1e-12}
    # Reactive power: what it does to the limit, and what holds the nominal voltage at the active power of the reference.
    with_all = power_limit(x, room)
    hold = holding(x, current)
    nose_v, nose_i = at_limit(x, room)
    out["with_reactive_power"] = {"reactive_power": q(room, "pu"), "power_limit": q(with_all, "pu"), "power_limit_w": q(with_all * rating, "W"),
                                  "voltage_at_limit": q(nose_v, "pu"), "current_at_limit": q(nose_i, "pu"), "limit_is": allowed(nose_v, nose_i)}
    both = voltages(x, current, room)      # all that reactive power at the active power of the reference
    if both:
        out["with_reactive_power"]["at_reference_power"] = {"power": q(current, "pu"), "voltage": q(both[0], "pu"),
                                                            "current": q(math.hypot(current, room) / both[0], "pu"),
                                                            "is": allowed(both[0], math.hypot(current, room) / both[0])}
    if hold is not None:
        out["holding_nominal_voltage"] = {"power": q(current, "pu"), "reactive_power": q(hold, "pu"), "reactive_power_var": q(hold * rating, "var"),
                                          "current": q(math.hypot(current, hold), "pu"), "within_rated_current": math.hypot(current, hold) <= 1.0 + 1e-12,
                                          "power_limit": q(power_limit(x, hold), "pu"), "power_limit_w": q(power_limit(x, hold) * rating, "W"),
                                          "voltage_at_limit": q(at_limit(x, hold)[0], "pu"), "current_at_limit": q(at_limit(x, hold)[1], "pu"),
                                          "limit_is": allowed(*at_limit(x, hold))}
    model = loop(x, current, bandwidth, damping)
    if model is not None:
        out["pll"] = {
            "angle": q(math.degrees(model["angle"]), "deg"), "gain_left": q(model["gain_left"], "1"),
            "feedback": q(model["feedback"], "1"), "margin": q(model["margin"], "1"), "stable": model["stable"],
            "roots": [cq(root, "1/s") for root in model["roots"]],
            "loses_stability_at": q(model["limit"], "Hz"), "limit_by_feedback": q(model["limit_by_feedback"], "Hz"),
            "limit_by_damping": q(model["limit_by_damping"], "Hz"),
            # The leading coefficient is the first to reach zero only while cos(delta_0) exceeds 1 / (4 zeta^2).
            "leading_coefficient_first_above": q(1.0 / (4.0 * damping * damping), "1"),
            "leading_coefficient_is_first": model["gain_left"] > 1.0 / (4.0 * damping * damping),
        }
        if model["stable"]:
            out["pll"]["damping"] = q(model["damping"], "1")
            out["pll"]["natural_frequency"] = q(model["natural_frequency"], "Hz")
            out["pll"]["jump"] = response(x, current, bandwidth, damping, jump_deg)
    return out


def analyse(power: float = nd.CONVERTER_POWER, reactive: float | None = None, bandwidth: float = nd.PLL_BANDWIDTH, damping: float = nd.PLL_DAMPING,
            jump_deg: float = 20.0) -> dict:
    rating = nd.converter_rating()
    finite("the active power of the current reference", power, positive=True, most=rating)
    room = math.sqrt(max(rating ** 2 - power ** 2, 0.0))
    reactive = room if reactive is None else finite("the reactive power", reactive, least=-room * (1.0 + 1e-12), most=room * (1.0 + 1e-12))
    finite("the natural frequency of the PLL", bandwidth, least=1.0, most=500.0)
    finite("the damping ratio", damping, least=0.3, most=2.0)
    finite("the phase jump", jump_deg, least=1.0, most=30.0)
    current, own = power / rating, reactive / rating
    for ratio in RATIOS:
        feedback = ps_pll.gains(bandwidth, damping)[1] * reactance(ratio) * current / (2.0 * math.pi * nd.FREQUENCY)
        require(abs(1.0 - feedback) > 1e-6, f"at a short-circuit ratio of {ratio:g} the feedback through the inductance is exactly one at this natural frequency: "
                                            "the model has no solution there; choose a natural frequency a little higher or lower")

    omega_n, kp, ki = ps_pll.gains(bandwidth, damping)
    z4 = nd.thevenin(4) * rating / nd.S_BASE
    weak = [row(ratio, current, own, bandwidth, damping, jump_deg) for ratio in RATIOS]
    weakest = weak[0]
    result = {
        **header(MODEL, "analytical-example", ASSUMED, LIMITATIONS),
        "inputs": {"power": q(power, "W"), "reactive_power": q(reactive, "var"), "bandwidth": q(bandwidth, "Hz"), "damping": q(damping, "1"),
                   "jump": q(jump_deg, "deg"), "bandwidth_is_design": bandwidth == nd.PLL_BANDWIDTH, "power_is_design": power == nd.CONVERTER_POWER},
        "converter": {"rating": q(rating, "VA"), "base_impedance": q(nd.converter_base_impedance(), "Ohm"), "rated_current": q(nd.converter_rated_current(), "A"),
                      "active_current": q(current, "pu"), "active_current_a": q(current * nd.converter_rated_current(), "A"),
                      "reactive_room": q(room, "var"), "reactive_room_own_base": q(room / rating, "pu")},
        "bus_4": {"fault_level": q(nd.fault_level(4), "VA"), "short_circuit_ratio": q(nd.short_circuit_ratio(), "1"),
                  "impedance_on_own_base": cq(z4, "pu"), "impedance_magnitude": q(abs(z4), "pu"),
                  "voltage_with_the_converter": q(ps_ride_through.behind_impedance(z4, current, 0.0), "pu")},
        "weak": weak,
        "pll": {"bandwidth": q(bandwidth, "Hz"), "damping": q(damping, "1"), "natural_frequency": q(omega_n, "rad/s"), "kp": q(kp, "rad/s"), "ki": q(ki, "rad/s^2"),
                "nominal_frequency": q(2.0 * math.pi * nd.FREQUENCY, "rad/s"), "nominal_voltage_peak": q(ps_pll.d_axis_voltage(), "V"), "active_current_peak": q(current * ps_pll.rated_peak_current(), "A"),
                "model": "v_q / V = -sin(delta) + x i_d (1 + d_omega / omega_0), in per unit; linearised: "
                         "(1 - K_p a) s^2 + (K_p c - K_i a) s + K_i c = 0, c = cos(delta_0), a = L i_d / V = x i_d / omega_0",
                "voltage_divided_by": "the gains K_p and K_i act on the q-axis voltage divided by the nominal peak phase voltage, as in ps_pll.py",
                "limit_is": "a result of this model without filter, delay or current loop; the natural frequency of its closed loop grows without bound "
                            "towards it, so a real boundary lies lower and is not computed here",
                "stable_at_every_ratio": all(item.get("pll", {}).get("stable", False) for item in weak)},
        "variation_of_bandwidth": {"short_circuit_ratio": weakest["short_circuit_ratio"],
                                   "loses_stability_at": weakest["pll"]["loses_stability_at"] if "pll" in weakest else q(0.0, "Hz"),
                                   "this_is": "a variation: the design's PLL has the natural frequency network_design.PLL_BANDWIDTH"},
    }

    # ---- validation
    checks = {"limit_is_half_the_ratio": all(math.isclose(v(item["power_limit"]), v(item["short_circuit_ratio"]) / 2.0, rel_tol=1e-12) for item in weak)}
    for ratio, item in zip(RATIOS, weak):
        x = reactance(ratio)
        nose = ps_voltage_stability.nose(complex(0.0, x), 0.0)
        checks[f"nose_of_the_voltage_lesson_{ratio:g}"] = (math.isclose(nose["p"], v(item["power_limit"]), rel_tol=1e-12)
                                                          and math.isclose(nose["v"], v(item["voltage_at_limit"]), rel_tol=1e-7))
        p = 0.5 * v(item["power_limit"])
        checks[f"voltage_of_the_ride_through_lesson_{ratio:g}"] = math.isclose(voltages(x, p, own)[0], ps_ride_through.behind_impedance(complex(0.0, x), p, own), rel_tol=1e-12)
        if "at_reference" in item:
            point = item["at_reference"]
            both = voltages(x, v(point["power"]))
            checks[f"current_source_lies_on_the_curve_{ratio:g}"] = any(math.isclose(v(point["voltage"]), value, rel_tol=1e-9) for value in both)
        for key in ("with_reactive_power", "holding_nominal_voltage"):
            if key in item:      # the stated voltage and current at a limit solve the network equation there
                part = item[key]
                only = voltages(x, v(part["power_limit"]) * (1.0 - 1e-12), v(part["reactive_power"]))
                checks[f"point_at_the_limit_{key}_{ratio:g}"] = bool(only) and math.isclose(only[0], v(part["voltage_at_limit"]), rel_tol=1e-4)
        if "holding_nominal_voltage" in item:
            checks[f"held_voltage_is_nominal_{ratio:g}"] = math.isclose(voltages(x, current, v(item["holding_nominal_voltage"]["reactive_power"]))[0], 1.0, rel_tol=1e-9)
        if "pll" in item and "jump" in item["pll"]:
            jump = item["pll"]["jump"]
            checks[f"simulation_equals_closed_form_{ratio:g}"] = v(jump["largest_departure_from_closed_form"]) < 1e-6
            checks[f"loop_with_sine_settles_{ratio:g}"] = v(jump["final_error_with_sine"]) < 1e-3 * jump_deg
        if "pll" in item and math.isfinite(v(item["pll"]["loses_stability_at"])):
            edge = v(item["pll"]["loses_stability_at"])
            checks[f"stable_below_and_not_above_the_limit_{ratio:g}"] = (loop(x, current, 0.999 * edge, damping)["stable"]
                                                                        and not loop(x, current, 1.001 * edge, damping)["stable"])
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")
    result["checks"] = checks
    return result


def v(quantity: dict) -> float:
    return quantity["value"]


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--power", type=float, default=nd.CONVERTER_POWER,
                        help="active power in W that the active current gives at nominal voltage (default: %(default)s)")
    parser.add_argument("--reactive", type=float, default=None, help="reactive power supplied at the connection point in var (default: all the rating leaves)")
    parser.add_argument("--bandwidth", type=float, default=nd.PLL_BANDWIDTH, help="natural frequency of the PLL in Hz, which the design calls its bandwidth (default: %(default)s)")
    parser.add_argument("--damping", type=float, default=nd.PLL_DAMPING, help="damping ratio of the PLL (default: %(default)s)")
    parser.add_argument("--jump-deg", type=float, default=20.0, help="phase jump of the source in degrees (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.power, args.reactive, args.bandwidth, args.damping, args.jump_deg)


if __name__ == "__main__":
    run_cli(main)
