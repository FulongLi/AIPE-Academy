"""Lab - Numerical integration of circuit equations: fixed steps, their error and their limits.

Purpose
    A circuit equation gives a slope. A program follows it in steps of a fixed length, and the
    answer depends on that length. The lab steps one equation whose answer is known, the
    charging of a capacitor through a resistor, with two rules for a step, measures how the
    error falls with the step, finds the step at which the simpler rule stops working, counts
    the steps a switching converter needs, and makes the three checks that tell whether a
    stepped answer can be trusted.

Inputs (SI units)
    --voltage           voltage of the step, and output voltage of the converter, in V (default 12)
    --resistance        R in Ohm (default 4.8)
    --capacitance       C in F (default 100e-6)
    --inductance        L in H (default 150e-6)
    --v-in              input voltage of the converter in V, above the voltage (default 24)
    --frequency         switching frequency in Hz (default 100e3)
    --simulated-time    time of the converter that is stepped, in s (default 5e-3)
    --steps-per-period  steps in one switching period, an integer of at least 10 (default 100)

Circuits
    rc         a source of the voltage switched on to R in series with C, which starts uncharged
    filter     the same source switched on to L in series, with C and R in parallel behind it
    converter  the filter fed by a voltage that is v_in for a share of each switching period
               and zero for the rest, from rest (ideal switches that conduct both ways)

Rules for one step of dx/dt = f(x)
    forward Euler   x + dt * f(x)
    midpoint        x + dt * f(x + dt/2 * f(x)): the slope is taken half a step ahead

Outputs (JSON)
    rc                 time constant, exact curve, three stepped curves, the first two steps
    at_one_time_constant   values and errors of both rules at t = tau (the worked example)
    convergence        error at t = tau against the step for both rules, and the observed orders
    stability          the limit of forward Euler, in theory and found by trying, for the RC step
                       and for the filter with its load
    against_step_ratio the stepped curve for a list of steps (the steps of the lesson's figure)
    two_time_scales    the converter stepped through its start-up, and the count of steps; the
                       long curves are lists of values with one unit, every fourth period only
    trust              the three checks on the filter, for a coarse and for a fine step

Validation performed by the script
    The observed orders must lie near 1 and 2; the stability limit found by trying must agree
    with twice the time constant, and the one of forward Euler on the filter with theory; halving the step, the closed form and the energy balance of
    the filter must agree for the fine step; the stepped converter must end with the ripple
    that volt-second balance gives. The script raises if one of them fails.

Limits
    A calculation on ideal elements, not a measurement. Fixed steps and explicit rules only.

Reproduce
    python labs/foundations/numerical_integration.py
    python labs/foundations/numerical_integration.py --steps-per-period 20
    python labs/foundations/numerical_integration.py --resistance 48
"""
from __future__ import annotations

import argparse
import cmath
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402

MODEL = "aipe-academy-numerical-integration-1"
KEY_RATIOS = (0.8, 0.4, 0.1)            # step / tau of the coarse, the medium and the fine curve of the key picture
KEY_WINDOW = 5.0                        # time constants shown there
FIRST_STEP_RATIO = 0.5                  # step / tau of the two steps looked at one by one
EXAMPLE_STEPS = (10, 20)                # steps per time constant of the worked example
CONVERGENCE_STEPS = (4, 8, 16, 32, 64, 128, 256)
STABILITY_RATIOS = (0.1, 0.25, 0.5, 1.0, 1.5, 1.9, 2.1, 2.5)
STABILITY_WINDOW = 10.0                 # time constants shown for each of them
TRUST_STEPS = (64, 640)                 # steps in one natural period of the filter: the coarse and the fine step
TRUST_PERIODS = 5                       # natural periods of the filter that are stepped for them
ZOOM_PERIODS = 3                        # switching periods given at full resolution
PRINTED_EVERY = 4                       # of the periods of the converter, every fourth is printed
EXACT_SAMPLES = 100                     # points of the exact curve of the RC step


def euler_step(v: float, dt: float, target: float, tau: float) -> float:
    """One step of forward Euler for dv/dt = -(v - target)/tau: the slope now, for the whole step."""
    return v + dt * (target - v) / tau


def midpoint_step(v: float, dt: float, target: float, tau: float) -> float:
    """One step of the midpoint rule: half a step along the slope now, then the whole step along the slope found there."""
    half = v + 0.5 * dt * (target - v) / tau
    return v + dt * (target - half) / tau


def series(values: list[float], unit: str) -> dict:
    """A long curve as one list of values with their unit, which prints shorter than a quantity for every point."""
    return {"unit": unit, "values": list(values)}


def exact(t: float, target: float, tau: float) -> float:
    return target * (1.0 - math.exp(-t / tau))


def stepped(rule, steps: int, dt: float, target: float, tau: float) -> list[float]:
    """The values after 0, 1, ... steps, from an uncharged capacitor."""
    values = [0.0]
    for _ in range(steps):
        values.append(rule(values[-1], dt, target, tau))
    return values


def slope_of_logarithms(xs: list[float], ys: list[float]) -> float:
    """Least-squares slope of log y against log x: the order a method shows."""
    lx, ly = [math.log(x) for x in xs], [math.log(y) for y in ys]
    mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
    return sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / sum((a - mx) ** 2 for a in lx)


def stability_limit_by_trying(tau: float) -> float:
    """The step at which forward Euler stops closing in on its end value, found by bisection, in seconds."""
    def closes_in(dt: float) -> bool:
        return abs(stepped(euler_step, 200, dt, 1.0, tau)[-1] - 1.0) < 1.0
    low, high = tau, 3.0 * tau
    for _ in range(60):
        middle = 0.5 * (low + high)
        low, high = (middle, high) if closes_in(middle) else (low, middle)
    return 0.5 * (low + high)


def filter_slopes(i: float, v: float, source: float, l: float, c: float, r: float) -> tuple[float, float]:
    """di/dt and dv/dt of the filter: the inductor sees the source less the output, the capacitor the current the load leaves."""
    return (source - v) / l, (i - v / r) / c


def filter_step(i: float, v: float, dt: float, source: float, l: float, c: float, r: float) -> tuple[float, float]:
    """One midpoint step of the two equations of the filter."""
    di, dv = filter_slopes(i, v, source, l, c, r)
    di, dv = filter_slopes(i + 0.5 * dt * di, v + 0.5 * dt * dv, source, l, c, r)
    return i + dt * di, v + dt * dv


def filter_euler_limit(l: float, c: float, r: float) -> float:
    """The longest step in s for which forward Euler on the filter closes in on its end value (theory).

    A step multiplies each mode of the circuit by 1 + s dt, s being a root of s^2 + s/(RC) + 1/(LC); that factor
    is below 1 in size while dt < -2 Re(s)/|s|^2. For a filter that swings, both roots give L/R."""
    middle, root = -1.0 / (2.0 * r * c), cmath.sqrt(1.0 / (2.0 * r * c) ** 2 - 1.0 / (l * c))
    return min(-2.0 * s.real / abs(s) ** 2 for s in (middle + root, middle - root))


def filter_euler_limit_by_trying(l: float, c: float, r: float) -> float:
    """The same limit found by stepping: the step at which the distance from the end value stops shrinking, in s."""
    def closes_in(dt: float) -> bool:
        i, v = -1.0 / r, -1.0  # the distances of current and voltage from their end values, for a step of 1 V
        start = 0.5 * l * i * i + 0.5 * c * v * v
        for _ in range(4000):
            di, dv = filter_slopes(i, v, 0.0, l, c, r)
            i, v = i + dt * di, v + dt * dv
            if 0.5 * l * i * i + 0.5 * c * v * v > 1e6 * start:
                return False
        return 0.5 * l * i * i + 0.5 * c * v * v < start
    low, high = 1e-4 * math.sqrt(l * c), 100.0 * math.sqrt(l * c)
    for _ in range(60):
        middle = math.sqrt(low * high)
        low, high = (middle, high) if closes_in(middle) else (low, middle)
    return math.sqrt(low * high)


def filter_exact(t: float, source: float, l: float, c: float, r: float) -> float:
    """Capacitor voltage of the filter after a step of the source, from rest (closed form)."""
    middle, root = -1.0 / (2.0 * r * c), cmath.sqrt(1.0 / (2.0 * r * c) ** 2 - 1.0 / (l * c))
    s1, s2 = middle + root, middle - root
    return source * (1.0 - ((s2 * cmath.exp(s1 * t) - s1 * cmath.exp(s2 * t)) / (s2 - s1)).real)


def filter_run(dt: float, steps: int, source: float, l: float, c: float, r: float) -> dict:
    """The filter stepped from rest; the voltages at every step and the three energies at the end."""
    i = v = from_source = heat = 0.0
    voltages = [0.0]
    for _ in range(steps):
        i_next, v_next = filter_step(i, v, dt, source, l, c, r)
        from_source += 0.5 * dt * source * (i + i_next)
        heat += 0.5 * dt * (v * v + v_next * v_next) / r
        i, v = i_next, v_next
        voltages.append(v)
    return {"voltages": voltages, "from_source": from_source, "heat": heat, "stored": 0.5 * l * i * i + 0.5 * c * v * v}


def trust(per_period: int, source: float, l: float, c: float, r: float) -> dict:
    """The three checks for one step: halve it, compare with the closed form, add up the energy."""
    dt, steps = 2.0 * math.pi * math.sqrt(l * c) / per_period, TRUST_PERIODS * per_period
    run, finer = filter_run(dt, steps, source, l, c, r), filter_run(dt / 2.0, 2 * steps, source, l, c, r)
    moved = max(abs(a - b) for a, b in zip(run["voltages"], finer["voltages"][::2]))
    off = max(abs(a - filter_exact(n * dt, source, l, c, r)) for n, a in enumerate(run["voltages"]))
    balance = abs(run["from_source"] - run["stored"] - run["heat"])
    return {
        "steps_per_natural_period": per_period, "step": fc.q(dt, "s"), "steps": steps,
        "moved_when_the_step_is_halved": fc.q(moved / source, "1"),
        "distance_from_the_closed_form": fc.q(off / source, "1"),
        "energy": {"from_the_source": fc.q(run["from_source"], "J"), "stored": fc.q(run["stored"], "J"),
                   "turned_to_heat": fc.q(run["heat"], "J")},
        "energy_not_accounted_for": fc.q(balance / run["from_source"], "1"),
    }


def converter(v_in: float, share: float, l: float, c: float, r: float, period: float, periods: int, per_period: int) -> dict:
    """The filter behind a voltage that is v_in for the first steps of each period and zero for the rest."""
    dt, on_steps = period / per_period, round(share * per_period)
    i = v = 0.0
    rows, zoom = [], []
    for k in range(periods):
        low = high = i
        total = 0.0
        if k >= periods - ZOOM_PERIODS and not zoom:
            zoom.append((k * period, i))
        for n in range(per_period):
            i_next, v_next = filter_step(i, v, dt, v_in if n < on_steps else 0.0, l, c, r)
            total += 0.5 * (v + v_next)
            i, v = i_next, v_next
            low, high = min(low, i), max(high, i)
            if zoom:
                zoom.append((k * period + (n + 1) * dt, i))
        if not (math.isfinite(i) and math.isfinite(v)) or abs(v) > 10.0 * v_in:
            raise ValueError(f"the stepped converter runs away with {per_period} steps per period: choose more steps")
        rows.append(((k + 1) * period, low, high, total / per_period))
    return {"rows": rows, "zoom": zoom}


def analyse(voltage: float = 12.0, resistance: float = 4.8, capacitance: float = 100e-6, inductance: float = 150e-6,
            v_in: float = 24.0, frequency: float = 100e3, simulated_time: float = 5e-3, steps_per_period: int = 100) -> dict:
    v, r, c = fc.positive("voltage", voltage), fc.positive("resistance", resistance), fc.positive("capacitance", capacitance)
    l, v_in, frequency = fc.positive("inductance", inductance), fc.positive("v_in", v_in), fc.positive("frequency", frequency)
    simulated_time = fc.positive("simulated_time", simulated_time)
    if isinstance(steps_per_period, bool) or not isinstance(steps_per_period, int) or not 10 <= steps_per_period <= 1000:
        raise ValueError(f"steps_per_period must be an integer from 10 to 1000, got {steps_per_period!r}")
    if v >= v_in:
        raise ValueError(f"voltage must be below v_in ({v_in!r} V), got {v!r}")
    period = 1.0 / frequency
    periods = round(simulated_time / period)
    if not 10 <= periods <= 2000:
        raise ValueError(f"simulated_time must hold 10 to 2000 switching periods, got {simulated_time / period:.6g}")
    on_steps = round(v / v_in * steps_per_period)
    if not 1 <= on_steps < steps_per_period:
        raise ValueError("the on-time is shorter than one step or longer than the period less one step: choose more steps")
    if math.isclose(l / c, (2.0 * r) ** 2, rel_tol=1e-6):
        raise ValueError("this load damps the filter critically and the closed form used here divides by zero: change the resistance a little")
    tau = r * c

    # ---- the RC step: exact curve, three stepped curves, and the first two steps one by one
    samples = EXACT_SAMPLES
    exact_curve = [{"time": fc.q(KEY_WINDOW * tau * k / samples, "s"), "voltage": fc.q(exact(KEY_WINDOW * tau * k / samples, v, tau), "V")}
                   for k in range(samples + 1)]
    curves = []
    for ratio in KEY_RATIOS:
        dt = ratio * tau
        values = stepped(euler_step, int(KEY_WINDOW / ratio + 1e-9), dt, v, tau)
        curves.append({"step_ratio": fc.q(ratio, "1"), "step": fc.q(dt, "s"),
                       "largest_error": fc.q(max(abs(a - exact(n * dt, v, tau)) for n, a in enumerate(values)), "V"),
                       "points": [{"time": fc.q(n * dt, "s"), "voltage": fc.q(a, "V")} for n, a in enumerate(values)]})
    dt = FIRST_STEP_RATIO * tau
    two = stepped(euler_step, 2, dt, v, tau)
    first_steps = {
        "step": fc.q(dt, "s"), "slope_at_start": fc.q(v / tau, "V/s"),
        "after_one_step": {"stepped": fc.q(two[1], "V"), "exact": fc.q(exact(dt, v, tau), "V"), "error": fc.q(two[1] - exact(dt, v, tau), "V")},
        "after_two_steps": {"stepped": fc.q(two[2], "V"), "exact": fc.q(exact(2 * dt, v, tau), "V"),
                            "error": fc.q(two[2] - exact(2 * dt, v, tau), "V")},
    }

    # ---- error at t = tau against the step
    at_tau = exact(tau, v, tau)

    def at_one(rule, per_tau: int) -> dict:
        value = stepped(rule, per_tau, tau / per_tau, v, tau)[-1]
        return {"steps": per_tau, "step": fc.q(tau / per_tau, "s"), "value": fc.q(value, "V"), "error": fc.q(value - at_tau, "V")}

    rows = {name: [at_one(rule, n) for n in CONVERGENCE_STEPS] for name, rule in (("forward_euler", euler_step), ("midpoint", midpoint_step))}
    orders = {name: slope_of_logarithms([row["step"]["value"] for row in found], [abs(row["error"]["value"]) for row in found])
              for name, found in rows.items()}
    if not (0.9 < orders["forward_euler"] < 1.1 and 1.9 < orders["midpoint"] < 2.1):
        raise ArithmeticError(f"the observed orders are {orders}, not near 1 and 2")
    example = [at_one(euler_step, n) for n in EXAMPLE_STEPS]

    # ---- the limit of forward Euler
    limit_found = stability_limit_by_trying(tau)
    if not math.isclose(limit_found, 2.0 * tau, rel_tol=1e-6):
        raise ArithmeticError("the stability limit found by trying is not twice the time constant")
    filter_limit, filter_limit_found = filter_euler_limit(l, c, r), filter_euler_limit_by_trying(l, c, r)
    if not math.isclose(filter_limit_found, filter_limit, rel_tol=5e-3):
        raise ArithmeticError("the stability limit of forward Euler on the filter, found by trying, is not the one theory gives")
    against = []
    for ratio in STABILITY_RATIOS:
        dt = ratio * tau
        values = stepped(euler_step, int(STABILITY_WINDOW / ratio + 1e-9), dt, v, tau)
        against.append({
            "step_ratio": fc.q(ratio, "1"), "step": fc.q(dt, "s"), "factor_per_step": fc.q(1.0 - ratio, "1"),
            "stable": abs(1.0 - ratio) < 1.0,
            "largest_error": fc.q(max(abs(a - exact(n * dt, v, tau)) for n, a in enumerate(values)), "V"),
            "points": {"time": series([n * dt for n in range(len(values))], "s"), "voltage": series(values, "V")},
        })

    # ---- two time scales: the converter
    natural_period = 2.0 * math.pi * math.sqrt(l * c)
    run = converter(v_in, v / v_in, l, c, r, period, periods, steps_per_period)
    share = on_steps / steps_per_period
    last = run["rows"][-1]
    printed = run["rows"][PRINTED_EVERY - 1::PRINTED_EVERY]
    ripple_stepped = last[2] - last[1]
    ripple_by_balance = (v_in - share * v_in) * share * period / l
    settled = periods * period > 5.0 * 2.0 * r * c  # the swing of the start-up has died away
    if settled and steps_per_period >= 50 and not math.isclose(ripple_stepped, ripple_by_balance, rel_tol=0.03):
        raise ArithmeticError("the stepped converter does not end with the ripple that volt-second balance gives")

    # ---- three checks on the filter
    checks = [trust(n, v, l, c, r) for n in TRUST_STEPS]
    coarse, fine = checks
    for key in ("moved_when_the_step_is_halved", "distance_from_the_closed_form", "energy_not_accounted_for"):
        if fine[key]["value"] > 1e-3 or fine[key]["value"] > coarse[key]["value"] / 20.0:
            raise ArithmeticError(f"the fine step fails the check '{key}': {fine[key]['value']:.3g}")

    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"voltage": fc.q(v, "V"), "resistance": fc.q(r, "Ohm"), "capacitance": fc.q(c, "F"), "inductance": fc.q(l, "H"),
                   "v_in": fc.q(v_in, "V"), "frequency": fc.q(frequency, "Hz"), "simulated_time": fc.q(periods * period, "s"),
                   "steps_per_period": steps_per_period},
        "rc": {"time_constant": fc.q(tau, "s"), "window": fc.q(KEY_WINDOW * tau, "s"), "exact": exact_curve,
               "stepped": curves, "first_steps": first_steps},
        "at_one_time_constant": {
            "exact": fc.q(at_tau, "V"), "forward_euler": example,
            "error_ratio": fc.q(example[0]["error"]["value"] / example[1]["error"]["value"], "1"),
            "midpoint": at_one(midpoint_step, EXAMPLE_STEPS[0]),
        },
        "convergence": {"rows": rows, "observed_order": {name: fc.q(order, "1") for name, order in orders.items()}},
        "stability": {"limit": fc.q(2.0 * tau, "s"), "limit_found_by_trying": fc.q(limit_found, "s"),
                      "window": fc.q(STABILITY_WINDOW * tau, "s"),
                      "forward_euler_on_the_filter": {"limit": fc.q(filter_limit, "s"), "limit_found_by_trying": fc.q(filter_limit_found, "s"),
                                                      "note": "for a filter that swings this is L/R; the midpoint rule, which this lab uses on the filter, has another limit"}},
        "against_step_ratio": against,
        "two_time_scales": {
            "switching_period": fc.q(period, "s"), "filter_period": fc.q(natural_period, "s"), "load_time_constant": fc.q(tau, "s"),
            "step": fc.q(period / steps_per_period, "s"), "steps": periods * steps_per_period,
            "steps_if_the_filter_were_alone": math.ceil(periods * period / (natural_period / steps_per_period)),
            "duty_used": fc.q(share, "1"),
            "last_period": {"ripple_stepped": fc.q(ripple_stepped, "A"), "ripple_by_balance": fc.q(ripple_by_balance, "A"),
                            "average_voltage": fc.q(last[3], "V")},
            "highest_current": fc.q(max(row[2] for row in run["rows"]), "A"),
            "per_period": {"every": PRINTED_EVERY, "time": series([row[0] for row in printed], "s"),
                           "lowest_current": series([row[1] for row in printed], "A"),
                           "highest_current": series([row[2] for row in printed], "A")},
            "last_periods": {"time": series([t for t, _ in run["zoom"]], "s"), "current": series([a for _, a in run["zoom"]], "A")},
        },
        "trust": checks,
        "assumptions": ["Ideal source, resistor, inductor and capacitor; ideal switches that conduct both ways; everything starts at rest."],
        "limitations": fc.LIMITATIONS + ["Fixed steps and explicit rules only; implicit methods are not treated."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--voltage", type=float, default=12.0, help="step and output voltage in V (default: %(default)s)")
    parser.add_argument("--resistance", type=float, default=4.8, help="R in Ohm (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=100e-6, help="C in F (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=150e-6, help="L in H (default: %(default)s)")
    parser.add_argument("--v-in", type=float, default=24.0, help="input voltage of the converter in V (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=100e3, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--simulated-time", type=float, default=5e-3, help="stepped time of the converter in s (default: %(default)s)")
    parser.add_argument("--steps-per-period", type=int, default=100, help="steps in one switching period (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.voltage, args.resistance, args.capacitance, args.inductance, args.v_in, args.frequency,
                   args.simulated_time, args.steps_per_period)


if __name__ == "__main__":
    fc.run_cli(main)
