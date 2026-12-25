"""Lab - Feedback, loop gain and stability margins: one loop, its Bode plot and its step response.

Purpose
    A feedback loop compares what it has with what it wants and acts on the difference. The
    product of everything once round the loop is the loop gain T(s). A large loop gain makes the
    error small; delay and poles turn its phase, and where the phase has reached -180 degrees
    the loop gain must be below one. The lab studies one loop,

        T(s) = (w_i / s) * exp(-s T_d) / (1 + s / w_p),

    an integrating controller, a pure delay and one pole, closed with unity feedback.

Inputs (SI units)
    --integrator-gain    w_i in rad/s: the angular frequency at which the integrator alone has
                         the gain one (default 20e3)
    --pole               w_p in rad/s, the pole of the plant (default 100e3)
    --delay              T_d in s (default 15e-6: one and a half periods of a converter that
                         switches at 100 kHz)
    --amplifier-gain     gain of the amplifier of the first example, without feedback (default 1e5)
    --feedback-fraction  share of its output that two resistors feed back (default 0.1)
    All values are assumed round figures and describe no product.

Assumptions
    A linear loop with unity feedback: nothing saturates, nothing is sampled. The delay is the
    same at all frequencies.

Outputs (JSON)
    feedback       remaining error against a constant loop gain; the amplifier made into a gain of ten
    loop           crossover frequency, phase margin, frequency of -180 degrees, gain margin
    step           overshoot and curve of the closed-loop response to a step of the reference
    double_delay   the same loop with twice the delay
    against_gain   crossover, margins and overshoot for a list of integrator gains
    checks         what the script compared

Validation performed by the script
    The crossover and the frequency of -180 degrees are found by bisection and put back into the
    complex loop gain, whose size and angle must agree with the closed forms. The closed loop is
    stepped in time (integrator, pole and a delay buffer, trapezoidal rule with a fixed step).
    Without delay the stepped response is compared with the analytic response of the second-order
    system, once overdamped and once oscillating. With the gain raised by the gain margin the
    stepped loop must oscillate without growing or dying, at the frequency of -180 degrees.

Limits
    A calculation on a linear model, not a measurement.

Reproduce
    python labs/foundations/feedback_margins.py
    python labs/foundations/feedback_margins.py --delay 30e-6
"""
from __future__ import annotations

import argparse
import cmath
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402

MODEL = "aipe-academy-feedback-margins-1"
GAINS = (10e3, 15e3, 20e3, 30e3, 40e3, 50e3, 60e3)  # integrator gains of the figure on the step response, rad/s
LOOP_GAINS = (1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0)
MAX_STEPS = 400000


def loop_gain(w: float, w_i: float, w_p: float, t_d: float) -> complex:
    """T(jw): integrator, delay and pole."""
    return w_i / (1j * w) * cmath.exp(-1j * w * t_d) / (1.0 + 1j * w / w_p)


def magnitude(w: float, w_i: float, w_p: float) -> float:
    return w_i / (w * math.hypot(1.0, w / w_p))


def phase(w: float, w_p: float, t_d: float) -> float:
    """Phase of the loop gain in degrees, continuous: -90 from the integrator, then the pole and the delay."""
    return -90.0 - math.degrees(math.atan(w / w_p)) - math.degrees(w * t_d)


def bisect(function, low: float, high: float) -> float:
    """Where a falling function of the angular frequency passes zero, between two values, on a logarithmic scale."""
    for _ in range(200):
        mid = math.sqrt(low * high)
        if function(mid) > 0.0:
            low = mid
        else:
            high = mid
    return math.sqrt(low * high)


def margins(w_i: float, w_p: float, t_d: float) -> dict:
    w_c = bisect(lambda w: magnitude(w, w_i, w_p) - 1.0, w_i * 1e-9, w_i)
    w_180 = bisect(lambda w: phase(w, w_p, t_d) + 180.0, 1e-9 / t_d, math.pi / (2.0 * t_d))
    for w, size, angle in ((w_c, 1.0, phase(w_c, w_p, t_d)), (w_180, magnitude(w_180, w_i, w_p), -180.0)):
        t = loop_gain(w, w_i, w_p, t_d)
        turned = (math.degrees(cmath.phase(t)) - angle + 180.0) % 360.0 - 180.0
        if abs(abs(t) - size) > 1e-9 * size or abs(turned) > 1e-6:
            raise ValueError("internal check failed: the complex loop gain disagrees with its magnitude and phase in closed form")
    return {"w_c": w_c, "phase_at_crossover": phase(w_c, w_p, t_d), "phase_margin": 180.0 + phase(w_c, w_p, t_d),
            "w_180": w_180, "gain_at_180": magnitude(w_180, w_i, w_p), "gain_margin_db": -20.0 * math.log10(magnitude(w_180, w_i, w_p))}


def step_response(w_i: float, w_p: float, t_d: float, until: float) -> tuple[float, list[float]]:
    """Output of the closed loop after a unit step of the reference: the time step and the samples from t = 0.

    Integrator x' = w_i (1 - y), delay u(t) = x(t - T_d), pole y' = w_p (u - y); trapezoidal rule, the delay a whole
    number of steps."""
    target = 1.0 / (40.0 * max(w_i, w_p))
    if t_d > 0.0:
        delay = max(math.ceil(t_d / target), 60)
        dt = t_d / delay
    else:
        delay, dt = 0, target
    count = math.ceil(until / dt)
    if count > MAX_STEPS:
        raise ValueError("the delay is too short against the time to be shown for the fixed step of this lab")
    a, b = 0.5 * w_p * dt, 0.5 * w_i * dt
    xs, ys = [0.0], [0.0]
    for n in range(count):
        x0, y0 = xs[n], ys[n]
        if delay:
            u0 = xs[n - delay] if n >= delay else 0.0
            u1 = xs[n + 1 - delay] if n + 1 >= delay else 0.0
            y1 = (y0 * (1.0 - a) + a * (u0 + u1)) / (1.0 + a)
        else:  # u = x at both ends of the step: the two equations are solved together
            y1 = (y0 * (1.0 - a) + 2.0 * a * x0 + a * b * (2.0 - y0)) / (1.0 + a + a * b)
        xs.append(x0 + b * (2.0 - y0 - y1))
        ys.append(y1)
    return dt, ys


def overshoot(samples: list[float]) -> tuple[float, int]:
    """How far the response passes its end value, as a share of the step, and the sample where it is highest."""
    top = max(range(len(samples)), key=samples.__getitem__)
    return max(samples[top] - 1.0, 0.0), top


def second_order(t: float, w_i: float, w_p: float) -> float:
    """Step response of the loop without delay, T/(1 + T) = w_i w_p / (s^2 + w_p s + w_i w_p)."""
    root = cmath.sqrt(w_p * w_p - 4.0 * w_i * w_p)
    s1, s2 = (-w_p + root) / 2.0, (-w_p - root) / 2.0
    if abs(s1 - s2) < 1e-9 * w_p:
        return 1.0 - (1.0 - s1.real * t) * math.exp(s1.real * t)
    return (1.0 - (s2 * cmath.exp(s1 * t) - s1 * cmath.exp(s2 * t)) / (s2 - s1)).real


def check_without_delay(w_i: float, w_p: float) -> dict:
    """The stepped loop without delay against the analytic second-order response, as given and with a gain that oscillates."""
    worst = 0.0
    for gain in (w_i, 5.0 * w_p):
        dt, samples = step_response(gain, w_p, 0.0, 12.0 / min(gain, w_p))
        worst = max(worst, max(abs(y - second_order(k * dt, gain, w_p)) for k, y in enumerate(samples)))
    zeta = 0.5 * math.sqrt(w_p / (5.0 * w_p))
    analytic = math.exp(-math.pi * zeta / math.sqrt(1.0 - zeta * zeta))
    stepped = overshoot(samples)[0]
    if worst > 1e-3 or abs(stepped - analytic) > 1e-3:
        raise ValueError("internal check failed: the stepped loop without delay disagrees with the analytic second-order response")
    return {"largest_difference_from_the_analytic_response": fc.q(worst, "1"),
            "overshoot_at_five_times_the_pole_stepped": fc.q(stepped, "1"), "overshoot_at_five_times_the_pole_analytic": fc.q(analytic, "1")}


def check_at_the_gain_margin(w_i: float, w_p: float, t_d: float, m: dict) -> dict:
    """With the gain raised by the gain margin the loop oscillates steadily at the frequency of -180 degrees."""
    period = 2.0 * math.pi / m["w_180"]
    dt, samples = step_response(w_i / m["gain_at_180"], w_p, t_d, 40.0 * period)
    tops = [k for k in range(1, len(samples) - 1) if samples[k - 1] < samples[k] >= samples[k + 1] and samples[k] > 1.0]
    late = tops[len(tops) // 2:]
    growth = (samples[late[-1]] - 1.0) / (samples[late[0]] - 1.0)
    measured = dt * (late[-1] - late[0]) / (len(late) - 1)
    if len(late) < 5 or abs(growth - 1.0) > 0.02 or abs(measured - period) > 0.01 * period:
        raise ValueError("internal check failed: at the gain the gain margin predicts, the stepped loop does not oscillate steadily")
    return {"integrator_gain": fc.q(w_i / m["gain_at_180"], "rad/s"), "ratio_of_late_peaks": fc.q(growth, "1"),
            "period_stepped": fc.q(measured, "s"), "period_of_the_frequency_of_minus_180_degrees": fc.q(period, "s")}


def row(w_i: float, w_p: float, t_d: float, until: float, curve: bool = False) -> dict:
    m = margins(w_i, w_p, t_d)
    dt, samples = step_response(w_i, w_p, t_d, until)
    over, top = overshoot(samples)
    out = {
        "integrator_gain": fc.q(w_i, "rad/s"), "delay": fc.q(t_d, "s"),
        "crossover_angular_frequency": fc.q(m["w_c"], "rad/s"), "crossover_frequency": fc.q(m["w_c"] / (2.0 * math.pi), "Hz"),
        "phase_at_crossover": fc.q(m["phase_at_crossover"], "deg"),
        "phase_parts": {"integrator": fc.q(-90.0, "deg"), "pole": fc.q(-math.degrees(math.atan(m["w_c"] / w_p)), "deg"),
                        "delay": fc.q(-math.degrees(m["w_c"] * t_d), "deg")},
        "phase_margin": fc.q(m["phase_margin"], "deg"),
        "frequency_of_minus_180_degrees": fc.q(m["w_180"] / (2.0 * math.pi), "Hz"),
        "angular_frequency_of_minus_180_degrees": fc.q(m["w_180"], "rad/s"),
        "gain_at_minus_180_degrees": fc.q(m["gain_at_180"], "1"), "gain_at_minus_180_degrees_db": fc.q(-m["gain_margin_db"], "dB"),
        "gain_margin": fc.q(m["gain_margin_db"], "dB"), "gain_margin_as_a_factor": fc.q(1.0 / m["gain_at_180"], "1"),
        "stable": m["phase_margin"] > 0.0,
        "overshoot": fc.q(over, "1"), "time_of_the_peak": fc.q(top * dt, "s"), "value_at_the_end_of_the_window": fc.q(samples[-1], "1"),
    }
    if curve:
        every = max(len(samples) // 600, 1)
        out["curve"] = [{"time": fc.q(k * dt, "s"), "output": fc.q(samples[k], "1")} for k in range(0, len(samples), every)]
    return out


def analyse(w_i: float = 20e3, w_p: float = 100e3, t_d: float = 15e-6, a_ol: float = 1e5, beta: float = 0.1) -> dict:
    for name, value in (("integrator-gain", w_i), ("pole", w_p), ("delay", t_d), ("amplifier-gain", a_ol)):
        fc.positive(name, value)
    if not 0.0 < fc.finite("feedback-fraction", beta) <= 1.0:
        raise ValueError("feedback-fraction must be above 0 and at most 1")
    window = 30.0 / w_i
    main = row(w_i, w_p, t_d, window, curve=True)
    m = margins(w_i, w_p, t_d)
    w_50 = 2.0 * math.pi * 50.0
    t_50 = loop_gain(w_50, w_i, w_p, t_d)
    half = a_ol / 2.0
    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"integrator_gain": fc.q(w_i, "rad/s"), "pole": fc.q(w_p, "rad/s"), "delay": fc.q(t_d, "s"),
                   "amplifier_gain": fc.q(a_ol, "1"), "feedback_fraction": fc.q(beta, "1"), "window": fc.q(window, "s")},
        "feedback": {
            "error_against_loop_gain": [{"loop_gain": fc.q(t, "1"), "error": fc.q(1.0 / (1.0 + t), "1"),
                                         "closed_loop_gain": fc.q(t / (1.0 + t), "1")} for t in LOOP_GAINS],
            "amplifier": {
                "wanted_gain": fc.q(1.0 / beta, "1"), "loop_gain": fc.q(a_ol * beta, "1"),
                "closed_loop_gain": fc.q(a_ol / (1.0 + a_ol * beta), "1"), "shortfall": fc.q(1.0 / (1.0 + a_ol * beta), "1"),
                "closed_loop_gain_with_half_the_amplifier_gain": fc.q(half / (1.0 + half * beta), "1"),
                "note": "The shortfall is the share by which the closed-loop gain stays below the wanted gain, 1/(1 + T).",
            },
        },
        "loop": {
            **{key: value for key, value in main.items() if key not in ("overshoot", "time_of_the_peak", "value_at_the_end_of_the_window", "curve")},
            "critical_integrator_gain": fc.q(w_i / m["gain_at_180"], "rad/s"),
            "sine_of_50_hz": {"loop_gain": fc.q(abs(t_50), "1"), "error": fc.q(abs(1.0 / (1.0 + t_50)), "1")},
        },
        "step": {"overshoot": main["overshoot"], "time_of_the_peak": main["time_of_the_peak"],
                 "value_at_the_end_of_the_window": main["value_at_the_end_of_the_window"], "curve": main["curve"]},
        "double_delay": row(w_i, w_p, 2.0 * t_d, window),
        "against_gain": [row(gain, w_p, t_d, window) for gain in GAINS],
        "checks": {"without_delay": check_without_delay(w_i, w_p), "at_the_gain_margin": check_at_the_gain_margin(w_i, w_p, t_d, m)},
        "assumptions": ["A linear loop with unity feedback: nothing saturates and nothing is sampled.",
                        "All values are assumed round figures and describe no product."],
        "limitations": ["A linear model and exact arithmetic on it: a calculation, not a measurement."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--integrator-gain", type=float, default=20e3, help="w_i in rad/s (default: %(default)s)")
    parser.add_argument("--pole", type=float, default=100e3, help="w_p in rad/s (default: %(default)s)")
    parser.add_argument("--delay", type=float, default=15e-6, help="T_d in s (default: %(default)s)")
    parser.add_argument("--amplifier-gain", type=float, default=1e5, help="gain of the amplifier without feedback (default: %(default)s)")
    parser.add_argument("--feedback-fraction", type=float, default=0.1, help="share of the output fed back (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.integrator_gain, args.pole, args.delay, args.amplifier_gain, args.feedback_fraction)


if __name__ == "__main__":
    fc.run_cli(main)
