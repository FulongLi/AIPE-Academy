"""Lab - Frequency after a load step: inertia, droop and a governor lag, for one generator set on an island.

Purpose
    The generator set G of the course network (labs/power-systems/network_design.py) runs alone on the island and
    carries a load; the load steps up. The lab computes the first rate of change of frequency from the inertia, the
    steady frequency deviation from the droop, and simulates what lies between: the frequency falls, the governor
    opens the prime mover after its lag, the frequency passes a lowest point and settles. It repeats the step for
    other inertia constants (a variation: the design's is 1.0 s) and shares a step between units with droop.

Inputs (SI units)
    --inertia-constant   inertia constant H of the set in s on its rating (default: the design's 1.0)
    --load               power the set carries before the step in W (default: the design's 30e3)
    --step               load step in W (default: the design's 10e3)
    --droop              droop in per unit of frequency for rated power (default: the design's 0.04)
    --governor-lag       time constant of the governor and prime mover in s (default: the design's 0.5)
    --time-step          step of the integrator in s (default 0.001)
    --duration           simulated time after the step in s (default: twenty times the governor lag, 10 for the design)
    --no-sweep           skip the rows against the inertia constant

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value and none describes a
    real site. One machine, one frequency. The swing equation is written in frequency and linearised about nominal
    speed: (2 H S / f0) df/dt = P_m - P_load. The load draws its power whatever the frequency (no load damping).
    Governor and prime mover are one first-order lag between the frequency deviation and the mechanical power:
    T dP_m/dt = P_set - K (f - f0) - P_m with K = P_rated / (droop f0). The set-point P_set stays where it was
    before the step: primary control only, no secondary control. Voltage and losses of the network are left out.

Outputs (JSON)
    unit            rating, rated power, kinetic energy at nominal speed, the gain K of the droop
    first_rate      rate of change of frequency just after the step, closed form
    steady          frequency deviation and frequency after the transient, closed form
    simulation      method and step; lowest frequency and when it is reached; first rate and final value as simulated;
                    mechanical power at the lowest point; energy the rotor gave up until then (linearised: 2 H S / f0
                    times the deviation); natural frequency and damping ratio of the swing
    trace           time, frequency and mechanical power every 0.1 s
    against_inertia the rows of the interactive figure, one for each inertia constant of INERTIA_CONSTANTS

Validation performed by the script
    The first step of the simulation has the closed-form first rate; the last value is the closed-form steady
    deviation; the whole trace equals the closed-form solution of the same linear model; half the time step gives
    the same lowest point; at the lowest point the mechanical power equals the load; over the rows the first rate
    is inversely proportional to the inertia constant and the steady deviation is the same. The lab raises an
    error if one of these fails.

Limits
    A linear model of one unit. It has no protection and no limits: no under-frequency trip, no load shedding, no
    limit of the prime mover's power or of its rate, no dead band. A real set would trip long before some of the
    deviations the variation shows. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_frequency.py
    python labs/power-systems/ps_frequency.py --inertia-constant 4 --no-sweep
    python labs/power-systems/ps_frequency.py --governor-lag 1.0 --no-sweep
"""
from __future__ import annotations

import argparse
import cmath
import math

import network_design as nd
from ps_network import finite, header, q, require, run_cli

MODEL = "aipe-academy-ps-frequency-1"
INERTIA_CONSTANTS = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0)   # s: the steps of the interactive figure
ASSUMED = list(nd.ASSUMED) + [
    "The load does not change with the frequency (no load damping); governor and prime mover are one first-order lag.",
    "The swing equation is linearised about nominal speed; the set-point of the governor stays as it was before the step.",
]
LIMITATIONS = [
    "One unit, one frequency, a linear model: no protection, no under-frequency trip, no load shedding, no limit of the prime mover.",
    "Primary control only: nothing brings the frequency back to nominal.",
    "A model result, not a measurement.",
]


# ----------------------------------------------------------------------------- closed forms
def first_rate(step: float, inertia_constant: float, rating: float = nd.G_RATING, frequency: float = nd.FREQUENCY) -> float:
    """Rate of change of frequency in Hz/s just after a load step in W: -step f0 / (2 H S)."""
    return -step * frequency / (2.0 * inertia_constant * rating)


def droop_gain(rated_power: float, droop: float, frequency: float = nd.FREQUENCY) -> float:
    """Power in W that a unit adds for each Hz the frequency falls: P_rated / (droop f0)."""
    return rated_power / (droop * frequency)


def steady_deviation(step: float, rated_power: float, droop: float, frequency: float = nd.FREQUENCY) -> float:
    """Frequency deviation in Hz after a load step in W carried by one unit with droop: -droop f0 step / P_rated."""
    return -step / droop_gain(rated_power, droop, frequency)


def droop_share(step: float, units: list[tuple[float, float]], frequency: float = nd.FREQUENCY) -> dict:
    """A load step in W shared by units given as (rated power in W, droop in per unit): each takes the part
    (P_rated / droop) / sum of (P_rated / droop), and all see one frequency deviation."""
    require(len(units) > 0, "at least one unit shares the step")
    for rated_power, droop in units:
        finite("the rated power of a unit", rated_power, positive=True)
        finite("the droop of a unit", droop, positive=True)
    gains = [droop_gain(rated_power, droop, frequency) for rated_power, droop in units]
    deviation = -step / sum(gains)
    return {"deviation": q(deviation, "Hz"), "gain": q(sum(gains), "W/Hz"),
            "shares": [{"power": q(-gain * deviation, "W"), "part": q(gain / sum(gains), "1"), "gain": q(gain, "W/Hz")} for gain in gains]}


def closed_form(time: float, step: float, inertia: float, gain: float, lag: float) -> float | None:
    """Frequency deviation in Hz of the linear model at a time after the step; None where its two roots coincide.

    `inertia` is 2 H S / f0 in W per Hz/s. The deviation is -step (1 + s T) / (s (M T s^2 + M s + K)) in the
    Laplace variable s; the roots of the bracket give two exponentials."""
    wn2 = gain / (inertia * lag)
    root = cmath.sqrt(1.0 / (4.0 * lag ** 2) - wn2)
    s1, s2 = -1.0 / (2.0 * lag) + root, -1.0 / (2.0 * lag) - root
    if abs(s1 - s2) < 1e-6:
        return None
    a1 = wn2 * (1.0 + s1 * lag) / (s1 * (s1 - s2))
    a2 = wn2 * (1.0 + s2 * lag) / (s2 * (s2 - s1))
    return (-step / gain * (1.0 + a1 * cmath.exp(s1 * time) + a2 * cmath.exp(s2 * time))).real


# ----------------------------------------------------------------------------- the simulation
def simulate(inertia_constant: float = nd.G_INERTIA_CONSTANT, load: float = nd.ISLAND_LOAD, step: float = nd.ISLAND_STEP,
             droop: float = nd.G_DROOP, governor_lag: float = nd.G_GOVERNOR_LAG, time_step: float = 1e-3, duration: float = 10.0) -> dict:
    """The load step by the classical fourth-order Runge-Kutta method with a fixed step: lists of time in s, frequency
    in Hz and mechanical power in W. The step is applied at time zero; before it the set runs steadily at nominal
    frequency."""
    inertia = 2.0 * inertia_constant * nd.G_RATING / nd.FREQUENCY          # W per Hz/s
    gain = droop_gain(nd.G_RATING * nd.G_POWER_FACTOR, droop)             # W per Hz
    after = load + step

    def slope(deviation: float, mechanical: float) -> tuple[float, float]:
        return (mechanical - after) / inertia, (load - gain * deviation - mechanical) / governor_lag

    count = round(duration / time_step)
    deviation, mechanical = 0.0, load
    time, frequency, power = [0.0], [nd.FREQUENCY], [load]
    for k in range(1, count + 1):
        a = slope(deviation, mechanical)
        b = slope(deviation + 0.5 * time_step * a[0], mechanical + 0.5 * time_step * a[1])
        c = slope(deviation + 0.5 * time_step * b[0], mechanical + 0.5 * time_step * b[1])
        d = slope(deviation + time_step * c[0], mechanical + time_step * c[1])
        deviation += time_step * (a[0] + 2.0 * b[0] + 2.0 * c[0] + d[0]) / 6.0
        mechanical += time_step * (a[1] + 2.0 * b[1] + 2.0 * c[1] + d[1]) / 6.0
        time.append(k * time_step)
        frequency.append(nd.FREQUENCY + deviation)
        power.append(mechanical)
    return {"time": time, "frequency": frequency, "mechanical_power": power, "inertia": inertia, "gain": gain}


def response(inertia_constant: float, load: float, step: float, droop: float, governor_lag: float, time_step: float, duration: float) -> dict:
    """One load step: the closed-form numbers, what the simulation gives, and the checks of the one against the other."""
    rated_power = nd.G_RATING * nd.G_POWER_FACTOR
    run = simulate(inertia_constant, load, step, droop, governor_lag, time_step, duration)
    time, frequency, power = run["time"], run["frequency"], run["mechanical_power"]
    rate = first_rate(step, inertia_constant)
    steady = steady_deviation(step, rated_power, droop)
    k = min(range(len(frequency)), key=frequency.__getitem__)
    lowest = frequency[k] - nd.FREQUENCY
    wn = math.sqrt(run["gain"] / (run["inertia"] * governor_lag))
    damping = 1.0 / (2.0 * governor_lag * wn)
    exact = [closed_form(t, step, run["inertia"], run["gain"], governor_lag) for t in time[::50]]
    finer = simulate(inertia_constant, load, step, droop, governor_lag, time_step / 2.0, min(duration, time[k] + 1.0))
    checks = {
        "first_step_has_the_closed_form_rate": math.isclose((frequency[1] - frequency[0]) / time_step, rate, rel_tol=1e-3),
        "last_value_is_the_steady_deviation": abs(frequency[-1] - nd.FREQUENCY - steady) <= 0.01 * abs(steady),
        "trace_equals_the_closed_form": all(x is None or abs(x - (y - nd.FREQUENCY)) < 1e-6 * max(1.0, abs(steady)) for x, y in zip(exact, frequency[::50])),
        "half_the_step_gives_the_same_lowest_point": abs(min(finer["frequency"]) - frequency[k]) < 1e-6 * max(1.0, abs(steady)),
        "at_the_lowest_point_power_equals_load": 0 < k < len(time) - 1 and abs(power[k] - (load + step)) <= 0.01 * step,
    }
    require(all(checks.values()), f"a validation check of the lab failed (is the duration long enough for the transient to end?): {checks}")
    return {
        "inertia_constant": q(inertia_constant, "s"),
        "kinetic_energy": q(inertia_constant * nd.G_RATING, "J"),
        "first_rate": q(rate, "Hz/s"),
        "steady_deviation": q(steady, "Hz"),
        "steady_frequency": q(nd.FREQUENCY + steady, "Hz"),
        "lowest_frequency": q(frequency[k], "Hz"),
        "lowest_deviation": q(lowest, "Hz"),
        "time_of_lowest": q(time[k], "s"),
        "lowest_over_steady": q(lowest / steady, "1"),
        "simulated_first_rate": q((frequency[1] - frequency[0]) / time_step, "Hz/s"),
        "final_frequency": q(frequency[-1], "Hz"),
        "power_at_lowest": q(power[k], "W"),
        "highest_power": q(max(power), "W"),
        "energy_from_rotor": q(-run["inertia"] * lowest, "J"),                       # by the linearised equation: 2 H S / f0 times the fall
        "energy_from_rotor_exact": q(inertia_constant * nd.G_RATING * (1.0 - (frequency[k] / nd.FREQUENCY) ** 2), "J"),   # H S (1 - (f / f0)^2)
        "time_at_first_rate_to_steady": q(steady / rate, "s"),
        "natural_frequency": q(wn / (2.0 * math.pi), "Hz"),
        "damping_ratio": q(damping, "1"),
        "checks": checks,
    }


def analyse(inertia_constant: float = nd.G_INERTIA_CONSTANT, load: float = nd.ISLAND_LOAD, step: float = nd.ISLAND_STEP,
            droop: float = nd.G_DROOP, governor_lag: float = nd.G_GOVERNOR_LAG, time_step: float = 1e-3, duration: float | None = None,
            sweep: bool = True) -> dict:
    rated_power = nd.G_RATING * nd.G_POWER_FACTOR
    finite("the inertia constant", inertia_constant, least=0.1, most=20.0)
    finite("the load before the step", load, least=0.0)
    finite("the load step", step, positive=True)
    require(load + step <= rated_power, f"the load after the step must stay within the rated power of the set ({rated_power / 1e3:.0f} kW): the model has no limit of the prime mover")
    finite("the droop", droop, least=0.005, most=0.2)
    finite("the governor lag", governor_lag, least=0.05, most=5.0)
    finite("the time step", time_step, least=1e-4, most=0.01)
    duration = 20.0 * governor_lag if duration is None else duration
    finite("the duration", duration, least=20.0 * governor_lag, most=120.0)

    main_row = response(inertia_constant, load, step, droop, governor_lag, time_step, duration)
    run = simulate(inertia_constant, load, step, droop, governor_lag, time_step, duration)
    every = max(1, round(0.1 / time_step))
    result = {
        **header(MODEL, "numerical-simulation", ASSUMED, LIMITATIONS),
        "inputs": {"inertia_constant": q(inertia_constant, "s"), "load": q(load, "W"), "step": q(step, "W"), "droop": q(droop, "pu"),
                   "governor_lag": q(governor_lag, "s"), "time_step": q(time_step, "s"), "duration": q(duration, "s"),
                   "frequency": q(nd.FREQUENCY, "Hz")},
        "unit": {"rating": q(nd.G_RATING, "VA"), "rated_power": q(rated_power, "W"), "kinetic_energy": main_row["kinetic_energy"],
                 "droop_gain": q(droop_gain(rated_power, droop), "W/Hz"), "droop_in_hertz": q(droop * nd.FREQUENCY, "Hz"),
                 "load_after_step": q(load + step, "W"), "step_on_rating": q(step / nd.G_RATING, "pu")},
        "first_rate": main_row["first_rate"],
        "steady": {"deviation": main_row["steady_deviation"], "frequency": main_row["steady_frequency"]},
        "simulation": {"method": "classical fourth-order Runge-Kutta, fixed step", "time_step": q(time_step, "s"), "duration": q(duration, "s"),
                       **{key: main_row[key] for key in ("lowest_frequency", "lowest_deviation", "time_of_lowest", "lowest_over_steady", "simulated_first_rate",
                                                         "final_frequency", "power_at_lowest", "highest_power", "energy_from_rotor", "energy_from_rotor_exact",
                                                         "time_at_first_rate_to_steady", "natural_frequency", "damping_ratio")}},
        "trace": {"time": q(run["time"][::every], "s"), "frequency": q(run["frequency"][::every], "Hz"),
                  "mechanical_power": q(run["mechanical_power"][::every], "W")},
        "checks": dict(main_row["checks"]),
    }
    if sweep:
        rows = [response(value, load, step, droop, governor_lag, time_step, duration) for value in INERTIA_CONSTANTS]
        result["against_inertia"] = rows
        result["checks"].update({
            "rate_is_inversely_proportional_to_inertia": all(math.isclose(v(row["first_rate"]) * v(row["inertia_constant"]),
                                                                          v(rows[0]["first_rate"]) * v(rows[0]["inertia_constant"]), rel_tol=1e-12) for row in rows),
            "steady_deviation_does_not_depend_on_inertia": all(v(row["steady_deviation"]) == v(rows[0]["steady_deviation"]) for row in rows),
            "more_inertia_gives_a_shallower_lowest_point": all(v(a["lowest_frequency"]) < v(b["lowest_frequency"]) for a, b in zip(rows, rows[1:])),
        })
        require(all(result["checks"].values()), f"a validation check of the lab failed: {result['checks']}")
    return result


def v(quantity: dict) -> float:
    return quantity["value"]


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inertia-constant", type=float, default=nd.G_INERTIA_CONSTANT, help="inertia constant in s on the rating (default: %(default)s)")
    parser.add_argument("--load", type=float, default=nd.ISLAND_LOAD, help="load before the step in W (default: %(default)s)")
    parser.add_argument("--step", type=float, default=nd.ISLAND_STEP, help="load step in W (default: %(default)s)")
    parser.add_argument("--droop", type=float, default=nd.G_DROOP, help="droop in per unit (default: %(default)s)")
    parser.add_argument("--governor-lag", type=float, default=nd.G_GOVERNOR_LAG, help="governor lag in s (default: %(default)s)")
    parser.add_argument("--time-step", type=float, default=1e-3, help="step of the integrator in s (default: %(default)s)")
    parser.add_argument("--duration", type=float, default=None, help="simulated time in s (default: twenty times the governor lag)")
    parser.add_argument("--no-sweep", action="store_true", help="skip the rows against the inertia constant")
    args = parser.parse_args()
    return analyse(args.inertia_constant, args.load, args.step, args.droop, args.governor_lag, args.time_step, args.duration, sweep=not args.no_sweep)


if __name__ == "__main__":
    run_cli(main)
