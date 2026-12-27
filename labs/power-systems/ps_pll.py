"""Lab - The grid-following converter at bus 4: current references, the current limit and the phase-locked loop.

Purpose
    The converter of the course network (the three-phase inverter of the power-electronics course, at bus 4) injects
    a current that it lays on axes it finds by itself: a phase-locked loop (PLL) turns its axes until the q-axis
    voltage it measures is zero. The lab sets the d- and q-axis current references for a wanted active and reactive
    power, finds what the current rating leaves for reactive power, tunes the PLL for a natural frequency and a
    damping ratio, follows a phase jump of the grid through the loop and computes the active and reactive power the
    converter really injects while its angle is wrong.

Inputs (SI units)
    --power        active power reference in W (default: the design's 10 kW)
    --reactive     reactive power reference in var, positive when the converter supplies it (default 0, the base case)
    --bandwidth    natural frequency of the PLL in Hz, which the design calls its bandwidth (default: the design's 20 Hz;
                   another value is a variation)
    --damping      damping ratio of the PLL (default: network_design.PLL_DAMPING where the design holds it, else 0.707, assumed)
    --jump-deg     phase jump of the grid voltage in degrees (default 20, the test signal of the lesson)
    --settle-band  the PLL counts as settled once the angle error stays within this part of the jump (default 0.02)
    --no-sweep     skip the rows against the bandwidth

Assumptions
    Every parameter is the assumed one of the running design. Balanced three-phase voltage of nominal amplitude and
    constant frequency before and after the jump; the jump changes the phase only. Amplitude-invariant dq transform
    with the d axis on the voltage vector: v_d is the peak of the phase voltage, P = 1.5 v_d i_d, Q = -1.5 v_d i_q.
    The PLL is the loop "q-axis voltage, divided by the nominal d-axis voltage, into a PI controller, its output
    integrated to the angle"; no filter, no sampling, no limit of its frequency. The current loop is taken as much
    faster than the PLL: the currents equal their references on the estimated axes at every instant. The converter is
    small against the network, so its current does not move the voltage it measures.

Outputs (JSON)
    references      v_d, the current references, the rated peak current, what is left on the q axis and as reactive power
    pll             natural frequency, gains (per unit of normalised voltage and per volt), -3 dB frequency of the closed
                    loop, crossover frequency and phase margin of the loop gain
    jump            the response to the phase jump: overshoot, settling time, largest frequency deviation the PLL
                    reports; the same for the loop with the sine of the error
    injection       P and Q just after the jump, at the largest overshoot of the angle and when the loop has settled
    against_bandwidth   the rows of the interactive figure

Validation performed by the script
    The references return the wanted power; the current left on the q axis returns the reactive power the rating
    leaves, computed a second way. The simulated response of the linearised loop equals its closed-form solution;
    the loop with the sine of the error ends at the same angle. The injected apparent power stays that of the
    references whatever the angle error. The lab raises an error if one of these fails.

Method
    Classical fourth-order Runge-Kutta with a fixed step of 50 us over 0.4 s, written here; no solver library.

Limits
    An averaged model of the control: no switching, no sampling delay, no harmonics, no unbalance, no change of the
    voltage amplitude and no impedance of the grid. In a weak grid the converter's own current moves the voltage its
    PLL measures, which this lab leaves out. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_pll.py
    python labs/power-systems/ps_pll.py --bandwidth 5
    python labs/power-systems/ps_pll.py --reactive 4000 --no-sweep
"""
from __future__ import annotations

import argparse
import math

import network_design as nd
from ps_network import finite, header, q, require, run_cli

MODEL = "aipe-academy-ps-pll-1"
BANDWIDTHS = (5.0, 7.0, 10.0, 15.0, 20.0, 30.0, 50.0, 100.0)   # Hz: the steps of the interactive figure
DAMPING = getattr(nd, "PLL_DAMPING", 0.707)                    # the design's damping ratio; 0.707, assumed, until the design holds it
ASSUMED = list(nd.ASSUMED) + [
    f"The damping ratio of the PLL, {DAMPING:g}, the phase jump of 20 degrees and the settling band of 2 % of the jump are assumed.",
    "The current loop is much faster than the PLL: the currents equal their references on the estimated axes.",
]
LIMITATIONS = [
    "Averaged model of the control at nominal voltage amplitude and constant frequency: no switching, no sampling delay, no unbalance.",
    "The converter's current does not move the voltage its PLL measures (a strong grid); a weak grid is outside this lab.",
    "A model result, not a measurement.",
]


# ----------------------------------------------------------------------------- current references and the limit
def d_axis_voltage() -> float:
    """The peak of the phase voltage at nominal voltage: v_d with the d axis on the voltage vector (V)."""
    return math.sqrt(2.0 / 3.0) * nd.INVERTER.v_ll_rms


def rated_peak_current() -> float:
    """The peak of the rated phase current: the radius of the current limit in the i_d, i_q plane (A)."""
    return math.sqrt(2.0) * nd.converter_rated_current()


def current_references(power: float, reactive: float) -> tuple[float, float]:
    """i_d and i_q in A (peak) for P in W and Q in var supplied, at nominal voltage."""
    v_d = d_axis_voltage()
    return power / (1.5 * v_d), -reactive / (1.5 * v_d)


def injected(power: float, reactive: float, error: float) -> complex:
    """P + jQ really injected when the estimated angle lags the grid angle by `error` (rad): the references turned by it."""
    return complex(power, reactive) * complex(math.cos(error), math.sin(error))


# ----------------------------------------------------------------------------- the PLL
def gains(bandwidth: float, damping: float) -> tuple[float, float, float]:
    """Natural frequency in rad/s, K_p in rad/s and K_i in rad/s^2, per unit of normalised q-axis voltage."""
    omega_n = 2.0 * math.pi * bandwidth
    return omega_n, 2.0 * damping * omega_n, omega_n ** 2


def error_closed_form(t: float, omega_n: float, damping: float) -> float:
    """Angle error of the linearised loop after a unit phase jump at t = 0."""
    a = damping * omega_n
    if damping < 1.0:
        w = omega_n * math.sqrt(1.0 - damping ** 2)
        return math.exp(-a * t) * (math.cos(w * t) - a / w * math.sin(w * t))
    if damping == 1.0:
        return math.exp(-a * t) * (1.0 - a * t)
    w = omega_n * math.sqrt(damping ** 2 - 1.0)
    return math.exp(-a * t) * (math.cosh(w * t) - a / w * math.sinh(w * t))


def simulate(bandwidth: float, damping: float, jump: float, linear: bool = True, window: float = 0.4, step: float = 50e-6) -> list[tuple[float, float, float]]:
    """The estimated angle after a phase jump of `jump` rad at t = 0: rows (time in s, angle in rad, frequency
    deviation the PLL reports in rad/s). Classical Runge-Kutta, fixed step. `linear=False` takes the sine of the error."""
    _, kp, ki = gains(bandwidth, damping)

    def detector(angle: float) -> float:
        return jump - angle if linear else math.sin(jump - angle)

    def slope(angle: float, integral: float) -> tuple[float, float]:
        e = detector(angle)
        return kp * e + integral, ki * e

    angle, integral = 0.0, 0.0
    rows = [(0.0, angle, kp * detector(angle) + integral)]
    for k in range(1, round(window / step) + 1):
        a1, b1 = slope(angle, integral)
        a2, b2 = slope(angle + 0.5 * step * a1, integral + 0.5 * step * b1)
        a3, b3 = slope(angle + 0.5 * step * a2, integral + 0.5 * step * b2)
        a4, b4 = slope(angle + step * a3, integral + step * b3)
        angle += step * (a1 + 2.0 * a2 + 2.0 * a3 + a4) / 6.0
        integral += step * (b1 + 2.0 * b2 + 2.0 * b3 + b4) / 6.0
        rows.append((k * step, angle, kp * detector(angle) + integral))
    return rows


def measures(rows: list[tuple[float, float, float]], jump: float, band: float) -> dict:
    """What the lesson reads from a response: the peak of the angle, the overshoot, the settling time and the largest reported frequency deviation."""
    peak_time, peak, _ = max(rows, key=lambda row: row[1])
    limit = band * abs(jump)
    last = max((k for k, row in enumerate(rows[:-1]) if abs(row[1] - jump) > limit), default=None)
    if last is None:
        settle = 0.0
    else:  # the instant between two points at which the error enters the band for good, by a straight line
        (t0, a0, _), (t1, a1, _) = rows[last], rows[last + 1]
        e0, e1 = abs(a0 - jump), abs(a1 - jump)
        settle = t0 + (t1 - t0) * (e0 - limit) / (e0 - e1)
    return {"peak_angle": peak, "peak_time": peak_time, "overshoot": max(peak / jump - 1.0, 0.0), "settling_time": settle,
            "frequency_peak": max(abs(w) for _, _, w in rows) / (2.0 * math.pi), "final_angle": rows[-1][1]}


def response(bandwidth: float, damping: float, jump_deg: float, band: float) -> dict:
    """One row against the bandwidth: gains and what the linearised loop and the loop with the sine do after the jump."""
    jump = math.radians(jump_deg)
    omega_n, kp, ki = gains(bandwidth, damping)
    v_d = d_axis_voltage()
    linear, sine = simulate(bandwidth, damping, jump), simulate(bandwidth, damping, jump, linear=False)
    m, s = measures(linear, jump, band), measures(sine, jump, band)
    worst = max(abs((jump - angle) / jump - error_closed_form(t, omega_n, damping)) for t, angle, _ in linear)
    require(worst < 1e-6, f"the simulated loop departs from its closed-form solution by {worst:.2e} of the jump")
    require(abs(m["final_angle"] - jump) < 1e-3 * jump and abs(s["final_angle"] - jump) < 1e-3 * jump, "the loop has not settled within the simulated window")
    return {
        "bandwidth": q(bandwidth, "Hz"), "natural_frequency": q(omega_n, "rad/s"),
        "kp": q(kp, "rad/s"), "ki": q(ki, "rad/s^2"), "kp_per_volt": q(kp / v_d, "rad/(s V)"), "ki_per_volt": q(ki / v_d, "rad/(s^2 V)"),
        "peak_angle": q(math.degrees(m["peak_angle"]), "deg"), "peak_time": q(m["peak_time"], "s"), "overshoot": q(m["overshoot"], "1"),
        "settling_time": q(m["settling_time"], "s"), "frequency_peak": q(m["frequency_peak"], "Hz"),
        "with_sine": {"peak_angle": q(math.degrees(s["peak_angle"]), "deg"), "overshoot": q(s["overshoot"], "1"),
                      "settling_time": q(s["settling_time"], "s"), "frequency_peak": q(s["frequency_peak"], "Hz"),
                      "largest_difference": q(math.degrees(max(abs(a[1] - b[1]) for a, b in zip(linear, sine))), "deg")},
        "checks": {"largest_departure_from_closed_form": q(worst, "1")},
    }


def trace(bandwidth: float, damping: float = DAMPING, jump_deg: float = 20.0, power: float = nd.CONVERTER_POWER, reactive: float = 0.0,
          every: int = 10) -> list[dict]:
    """The response of the linearised loop as points for a figure: time in s, estimated angle in degrees, P in W, Q in var."""
    jump = math.radians(jump_deg)
    points = []
    for t, angle, _ in simulate(bandwidth, damping, jump)[::every]:
        s = injected(power, reactive, jump - angle)
        points.append({"time": t, "angle": math.degrees(angle), "power": s.real, "reactive": s.imag})
    return points


def analyse(power: float = nd.CONVERTER_POWER, reactive: float = 0.0, bandwidth: float = nd.PLL_BANDWIDTH, damping: float = DAMPING,
            jump_deg: float = 20.0, band: float = 0.02, sweep: bool = True) -> dict:
    rating = nd.converter_rating()
    finite("the active power reference", power)
    finite("the reactive power reference", reactive)
    require(math.hypot(power, reactive) <= rating * (1.0 + 1e-9),
            f"the references ask for {math.hypot(power, reactive) / 1e3:.2f} kVA, more than the rating of {rating / 1e3:.2f} kVA: the current limit forbids it")
    finite("the bandwidth of the PLL", bandwidth, least=1.0, most=200.0)
    finite("the damping ratio", damping, least=0.3, most=2.0)
    finite("the phase jump", jump_deg, least=1.0, most=60.0)
    finite("the settling band", band, least=0.005, most=0.2)

    v_d, i_max = d_axis_voltage(), rated_peak_current()
    i_d, i_q = current_references(power, reactive)
    i_q_room = math.sqrt(max(i_max ** 2 - i_d ** 2, 0.0))
    q_room = 1.5 * v_d * i_q_room
    references = {
        "voltage_line_to_line_rms": q(nd.INVERTER.v_ll_rms, "V"), "v_d": q(v_d, "V"),
        "power": q(power, "W"), "reactive_power": q(reactive, "var"),
        "i_d": q(i_d, "A"), "i_q": q(i_q, "A"), "current_peak": q(math.hypot(i_d, i_q), "A"),
        "rating": q(rating, "VA"), "rated_current_rms": q(nd.converter_rated_current(), "A"), "rated_current_peak": q(i_max, "A"),
        "i_q_room": q(i_q_room, "A"), "reactive_room": q(q_room, "var"),
        "power_factor_at_the_limit": q(power / rating, "1"),
        "loading": q(math.hypot(i_d, i_q) / i_max, "1"),
    }

    row = response(bandwidth, damping, jump_deg, band)
    omega_n = row["natural_frequency"]["value"]
    u = (1.0 + 2.0 * damping ** 2) + math.sqrt((1.0 + 2.0 * damping ** 2) ** 2 + 1.0)        # (w / w_n)^2 where the closed loop is 3 dB down
    c = 2.0 * damping ** 2 + math.sqrt(4.0 * damping ** 4 + 1.0)                             # (w / w_n)^2 where the loop gain is 1
    pll = {
        "bandwidth": row["bandwidth"], "damping": q(damping, "1"), "natural_frequency": row["natural_frequency"],
        "kp": row["kp"], "ki": row["ki"], "kp_per_volt": row["kp_per_volt"], "ki_per_volt": row["ki_per_volt"],
        "closed_loop_3db_frequency": q(math.sqrt(u) * bandwidth, "Hz"),
        "crossover_frequency": q(math.sqrt(c) * bandwidth, "Hz"),
        "phase_margin": q(math.degrees(math.atan(2.0 * damping * math.sqrt(c))), "deg"),
        "loop": "q-axis voltage / nominal d-axis voltage -> K_p + K_i / s -> frequency correction -> 1 / s -> estimated angle",
    }

    jump = math.radians(jump_deg)
    at_peak = jump - math.radians(row["peak_angle"]["value"])

    def powers(error: float) -> dict:
        s = injected(power, reactive, error)
        return {"angle_error": q(math.degrees(error), "deg"), "power": q(s.real, "W"), "reactive_power": q(s.imag, "var"), "apparent_power": q(abs(s), "VA")}
    injection = {"before": powers(0.0), "just_after": powers(jump), "at_peak_of_angle": powers(at_peak), "settled": powers(0.0),
                 "rule": "P + jQ = (P* + jQ*) exp(j error), the error being the grid angle minus the estimated angle"}

    result = {
        **header(MODEL, "numerical-simulation", ASSUMED, LIMITATIONS),
        "inputs": {"power": q(power, "W"), "reactive_power": q(reactive, "var"), "bandwidth": q(bandwidth, "Hz"), "damping": q(damping, "1"),
                   "jump": q(jump_deg, "deg"), "settle_band": q(band, "1"),
                   "damping_from_design": hasattr(nd, "PLL_DAMPING"), "bandwidth_is_design": bandwidth == nd.PLL_BANDWIDTH},
        "method": {"integrator": "classical fourth-order Runge-Kutta, fixed step", "step": q(simulate.__defaults__[2], "s"), "window": q(simulate.__defaults__[1], "s")},
        "references": references,
        "pll": pll,
        "jump": {key: row[key] for key in ("peak_angle", "peak_time", "overshoot", "settling_time", "frequency_peak", "with_sine")},
        "injection": injection,
    }
    if sweep:
        result["against_bandwidth"] = [response(value, damping, jump_deg, band) for value in BANDWIDTHS]

    # ---- validation
    back = injected(*[1.5 * v_d * x for x in (i_d, -i_q)], 0.0)
    checks = {
        "references_return_the_power": math.isclose(back.real, power, rel_tol=1e-12, abs_tol=1e-9) and math.isclose(back.imag, reactive, rel_tol=1e-12, abs_tol=1e-9),
        "room_equals_rating_triangle": math.isclose(q_room, math.sqrt(max(rating ** 2 - power ** 2, 0.0)), rel_tol=1e-9, abs_tol=1e-6),
        "apparent_power_unchanged_by_the_error": all(math.isclose(case["apparent_power"]["value"], math.hypot(power, reactive), rel_tol=1e-12)
                                                     for case in (injection["just_after"], injection["at_peak_of_angle"])),
        "simulation_equals_closed_form": row["checks"]["largest_departure_from_closed_form"]["value"] < 1e-6,
        "gains_give_the_natural_frequency": math.isclose(math.sqrt(row["ki"]["value"]), omega_n, rel_tol=1e-12)
                                            and math.isclose(row["kp"]["value"] / (2.0 * omega_n), damping, rel_tol=1e-12),
    }
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")
    result["checks"] = checks
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--power", type=float, default=nd.CONVERTER_POWER, help="active power reference in W (default: %(default)s)")
    parser.add_argument("--reactive", type=float, default=0.0, help="reactive power reference in var, positive when supplied (default: %(default)s)")
    parser.add_argument("--bandwidth", type=float, default=nd.PLL_BANDWIDTH, help="natural frequency of the PLL in Hz (default: %(default)s)")
    parser.add_argument("--damping", type=float, default=DAMPING, help="damping ratio of the PLL (default: %(default)s)")
    parser.add_argument("--jump-deg", type=float, default=20.0, help="phase jump of the grid in degrees (default: %(default)s)")
    parser.add_argument("--settle-band", type=float, default=0.02, help="settled within this part of the jump (default: %(default)s)")
    parser.add_argument("--no-sweep", action="store_true", help="skip the rows against the bandwidth")
    args = parser.parse_args()
    return analyse(args.power, args.reactive, args.bandwidth, args.damping, args.jump_deg, args.settle_band, sweep=not args.no_sweep)


if __name__ == "__main__":
    run_cli(main)
