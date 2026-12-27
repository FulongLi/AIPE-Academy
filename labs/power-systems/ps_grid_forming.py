"""Lab - A grid-forming converter alone on an island: droop, virtual inertia, and what a voltage source does that a
current source does not.

Purpose
    The converter of the course network (labs/power-systems/network_design.py), the three-phase inverter of the
    power-electronics course, forms an island alone and carries a load; the load steps up. The lab computes the
    steady frequency deviation from the droop, the first rate of change of frequency from the virtual inertia, the
    time constant of the fall between them and the lowest point, and repeats the step for other virtual inertia
    constants (a variation: the design's is 2 s). It sets the converter as a voltage source beside the same
    converter as a current source at the load step and at a fault at its terminals, and it sets the fall of the
    frequency beside that of the generator set of labs/power-systems/ps_frequency.py.

Inputs (SI units)
    --inertia-constant   virtual inertia constant H in s on the converter's rating (default: the design's 2.0; 0: none)
    --load               power the converter carries before the step in W (default: the design's 5e3)
    --step               load step in W (default: the design's 3e3)
    --droop              droop in per unit of frequency for rated power (default: the design's 0.04)
    --no-sweep           skip the rows against the virtual inertia constant

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value and none describes a
    real site. The converter is a voltage source of nominal voltage behind the reactance of its own inductor, and
    it has the power the load asks for on its DC side. Its control sets the frequency of that source from the
    measured power P: (2 H S / f0) df/dt = P_set - K (f - f0) - P, with K = P_rated / (droop f0) and the set-point
    P_set equal to the load the island carries before the step, so that the frequency is nominal there (as in
    labs/power-systems/ps_frequency.py), and left there after the step. The droop acts without a lag: the design holds none for the converter.
    Alone on the island the converter supplies whatever the load draws, so P is the load. The load is a resistance
    (unity power factor) that draws its power at nominal voltage, whatever the frequency; the voltage drop across
    the reactance is left out of the currents: the source voltage E is the one held at nominal, and the terminal
    voltage, which follows, is given beside them. At a fault the limit of the current is the design's assumed one.

Outputs (JSON)
    converter       rating, rated power and current, the assumed current limit, the reactance of its inductor
    droop           the gain K and the droop in Hz
    first_rate      rate of change of frequency just after the step, closed form (none without virtual inertia)
    steady          frequency deviation and frequency after the transient, closed form
    fall            the inertia 2 H S / f0, the time constant 2 H S / (f0 K), the lowest frequency, the time after
                    which the frequency stays within 2 % of the fall, the virtual kinetic energy H S
    sources         the converter as a voltage source and as a current source: current before and after the step, the
                    angle of the source voltage against the terminals, the voltage a current source would leave on
                    the load, the current a voltage source would give into a fault at its terminals, and the limit
    generator_set   the load step of the frequency lesson for the generator set: first rate, steady and lowest value
    trace           time and frequency every 0.01 s
    against_inertia the rows of the interactive figure, one for each inertia constant of INERTIA_CONSTANTS

Validation performed by the script
    A fourth-order Runge-Kutta integration of the model gives the closed-form curve; its first step has the
    closed-form first rate; the model of the generator set with its governor lag taken to almost nothing gives the
    same curve; the frequency never falls below the steady value; over the rows the first rate is inversely
    proportional to the inertia constant and the steady value is the same. The lab raises an error if one fails.

Limits
    A linear model of one converter that stays inside its rated current. It does not model the current limit: at
    the limit the converter is no longer a voltage source, and what it does then depends on its control. No voltage
    control, no DC-side dynamics, no second source on the island. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_grid_forming.py
    python labs/power-systems/ps_grid_forming.py --inertia-constant 0 --no-sweep
    python labs/power-systems/ps_grid_forming.py --droop 0.02 --no-sweep
"""
from __future__ import annotations

import argparse
import math

import network_design as nd
import ps_frequency as freq
from ps_network import finite, header, q, require, run_cli

MODEL = "aipe-academy-ps-grid-forming-1"
INERTIA_CONSTANTS = (0.0, 0.5, 1.0, 2.0, 3.0, 4.0, 5.0)   # s: the steps of the interactive figure
ASSUMED = list(nd.ASSUMED) + [
    "The converter is a voltage source behind the reactance of its inductor; its droop acts without a lag and its DC side gives the power asked for.",
    "The load is a resistance that draws its power at nominal voltage whatever the frequency; the voltage drop across the reactance is left out of the currents.",
]
LIMITATIONS = [
    "One converter inside its rated current, a linear model: the current limit is not modelled, and at the limit the converter is no longer a voltage source.",
    "No voltage control, no DC-side dynamics, no second source on the island.",
    "A model result, not a measurement.",
]


def v(quantity: dict) -> float:
    return quantity["value"]


# ----------------------------------------------------------------------------- the frequency after the step
def inertia(inertia_constant: float) -> float:
    """2 H S / f0 in W per Hz/s for a virtual inertia constant in s on the converter's rating."""
    return 2.0 * inertia_constant * nd.converter_rating() / nd.FREQUENCY


def time_constant(inertia_constant: float, droop: float = nd.CONVERTER_DROOP) -> float:
    """Time constant in s of the fall of the frequency: 2 H S / (f0 K)."""
    return inertia(inertia_constant) / freq.droop_gain(nd.CONVERTER_POWER, droop)


def deviation(time: float, step: float = nd.CONVERTER_ISLAND_STEP, inertia_constant: float = nd.VIRTUAL_INERTIA, droop: float = nd.CONVERTER_DROOP) -> float:
    """Frequency deviation in Hz at a time in s after a load step in W: a first-order fall to the steady deviation;
    without virtual inertia the frequency steps at once."""
    steady = freq.steady_deviation(step, nd.CONVERTER_POWER, droop)
    if time <= 0.0:
        return 0.0
    tau = time_constant(inertia_constant, droop)
    return steady if tau == 0.0 else steady * (1.0 - math.exp(-time / tau))


def simulate(inertia_constant: float, step: float, droop: float, time_step: float = 1e-3, duration: float = 2.0) -> list[float]:
    """The same model by the classical fourth-order Runge-Kutta method: the frequency deviation in Hz at every step."""
    m, gain = inertia(inertia_constant), freq.droop_gain(nd.CONVERTER_POWER, droop)
    slope = lambda x: (-step - gain * x) / m
    out, x = [0.0], 0.0
    for _ in range(round(duration / time_step)):
        a = slope(x)
        b = slope(x + 0.5 * time_step * a)
        c = slope(x + 0.5 * time_step * b)
        d = slope(x + time_step * c)
        x += time_step * (a + 2.0 * b + 2.0 * c + d) / 6.0
        out.append(x)
    return out


def response(inertia_constant: float, step: float, droop: float) -> dict:
    """One load step for one virtual inertia constant: the closed-form numbers of the fall."""
    steady = freq.steady_deviation(step, nd.CONVERTER_POWER, droop)
    tau = time_constant(inertia_constant, droop)
    at_once = inertia_constant == 0.0
    return {
        "inertia_constant": q(inertia_constant, "s"),
        "steps_at_once": at_once,
        "first_rate": q(None if at_once else freq.first_rate(step, inertia_constant, nd.converter_rating()), "Hz/s"),
        "time_constant": q(tau, "s"),
        "steady_deviation": q(steady, "Hz"),
        "steady_frequency": q(nd.FREQUENCY + steady, "Hz"),
        "lowest_frequency": q(nd.FREQUENCY + steady, "Hz"),            # the fall is monotonic: the lowest point is where it settles
        "lowest_over_steady": q(1.0, "1"),
        "time_within_2_percent": q(tau * math.log(50.0), "s"),
        "virtual_energy": q(inertia_constant * nd.converter_rating(), "J"),
    }


# ----------------------------------------------------------------------------- voltage source against current source
def sources(load: float, step: float) -> dict:
    """The converter as a voltage source and as a current source, at the load step and at a fault at its terminals."""
    phase = nd.INVERTER.v_ll_rms / math.sqrt(3.0)
    reactance = 2.0 * math.pi * nd.FREQUENCY * nd.INVERTER.l_phase
    current = lambda power: power / (math.sqrt(3.0) * nd.INVERTER.v_ll_rms)
    angle = lambda power: math.degrees(math.atan2(reactance * current(power), phase))
    rated, limit = nd.converter_rated_current(), nd.CONVERTER_CURRENT_LIMIT * nd.converter_rated_current()
    prospective = phase / reactance
    return {
        "phase_voltage": q(phase, "V"),
        "inductance": q(nd.INVERTER.l_phase, "H"),
        "reactance": q(reactance, "Ohm"),
        "reactance_on_own_base": q(reactance / nd.converter_base_impedance(), "pu"),
        "synchronising_power": q(nd.INVERTER.v_ll_rms ** 2 / reactance, "W/rad"),
        "current_before": q(current(load), "A"),
        "current_after": q(current(load + step), "A"),
        "angle_before": q(angle(load), "deg"),
        "angle_after": q(angle(load + step), "deg"),
        # The source voltage E is held at nominal; the terminal voltage follows it, behind the reactance, as the cosine of that angle.
        "held": "the source voltage E, at nominal; the terminal voltage follows",
        "terminal_voltage_before": q(math.cos(math.radians(angle(load))), "pu"),
        "terminal_voltage_after": q(math.cos(math.radians(angle(load + step))), "pu"),
        # A current source that keeps its current into the larger load, a fixed resistance, with nobody else to hold the voltage.
        "current_source_voltage_after": q(load / (load + step), "pu"),
        "current_source_power_after": q(load ** 2 / (load + step), "W"),
        "fault": {
            "prospective_current": q(prospective, "A"),
            "prospective_on_rating": q(prospective / rated, "pu"),
            "current_limit": q(nd.CONVERTER_CURRENT_LIMIT, "pu"),
            "limited_current": q(limit, "A"),
            "prospective_over_limit": q(prospective / limit, "1"),
        },
    }


def generator_set() -> dict:
    """The load step of the frequency lesson for the generator set alone, from its lab."""
    r = freq.analyse(sweep=False)
    sim = r["simulation"]
    return {"step": r["inputs"]["step"], "first_rate": r["first_rate"], "steady_deviation": r["steady"]["deviation"],
            "steady_frequency": r["steady"]["frequency"], "lowest_frequency": sim["lowest_frequency"],
            "lowest_deviation": sim["lowest_deviation"], "time_of_lowest": sim["time_of_lowest"],
            "lowest_over_steady": sim["lowest_over_steady"], "governor_lag": r["inputs"]["governor_lag"]}


def analyse(inertia_constant: float = nd.VIRTUAL_INERTIA, load: float = nd.CONVERTER_ISLAND_LOAD, step: float = nd.CONVERTER_ISLAND_STEP,
            droop: float = nd.CONVERTER_DROOP, sweep: bool = True) -> dict:
    finite("the virtual inertia constant", inertia_constant, least=0.0, most=20.0)
    finite("the load before the step", load, least=0.0)
    finite("the load step", step, positive=True)
    finite("the droop", droop, least=0.005, most=0.2)
    rating = nd.converter_rating()
    require(load + step <= rating, f"the load after the step must stay within the rating of the converter ({rating / 1e3:.2f} kVA): "
                                   "beyond its rated current the converter limits the current, and the model does not hold")

    gain = freq.droop_gain(nd.CONVERTER_POWER, droop)
    row = response(inertia_constant, step, droop)
    steady = v(row["steady_deviation"])
    times = [k * 0.01 for k in range(201)]
    trace = [deviation(t, step, inertia_constant, droop) for t in times]
    checks = {"frequency_never_falls_below_the_steady_value": all(steady - 1e-12 <= x <= 0.0 for x in trace),
              "steady_deviation_is_droop_times_step": math.isclose(steady, -droop * nd.FREQUENCY * step / nd.CONVERTER_POWER, rel_tol=1e-12)}
    if inertia_constant > 0.0:
        dt = min(1e-3, v(row["time_constant"]) / 50.0)
        run = simulate(inertia_constant, step, droop, dt, 2.0)
        lagless = [freq.closed_form(t, step, inertia(inertia_constant), gain, 1e-6) for t in times[1:]]
        checks.update({
            "runge_kutta_gives_the_closed_form": all(abs(x - deviation(k * dt, step, inertia_constant, droop)) < 1e-7 * abs(steady) for k, x in enumerate(run)),
            "first_step_has_the_closed_form_rate": math.isclose(run[1] / dt, v(row["first_rate"]), rel_tol=0.02),
            "generator_model_without_lag_gives_the_same_curve": all(x is not None and abs(x - y) < 1e-4 * abs(steady) for x, y in zip(lagless, trace[1:])),
            "tangent_reaches_the_steady_value_after_one_time_constant": math.isclose(steady / v(row["first_rate"]), v(row["time_constant"]), rel_tol=1e-12),
        })
    result = {
        **header(MODEL, "analytical-example", ASSUMED, LIMITATIONS),
        "inputs": {"inertia_constant": q(inertia_constant, "s"), "load": q(load, "W"), "step": q(step, "W"), "droop": q(droop, "pu"),
                   "frequency": q(nd.FREQUENCY, "Hz")},
        "converter": {"rating": q(rating, "VA"), "rated_power": q(nd.CONVERTER_POWER, "W"), "rated_current": q(nd.converter_rated_current(), "A"),
                      "load_after_step": q(load + step, "W")},
        "droop": {"gain": q(gain, "W/Hz"), "droop_in_hertz": q(droop * nd.FREQUENCY, "Hz"), "set_point": q(load, "W"),
                  "frequency_at_set_point": q(nd.FREQUENCY, "Hz"),
                  "law": "f = f0 - (P - P_set) / K: a source carries its set-point plus K times the fall of the frequency, "
                         "so sources share a change of load in proportion to their gains"},
        "first_rate": row["first_rate"],
        "steady": {"deviation": row["steady_deviation"], "frequency": row["steady_frequency"]},
        "fall": {"inertia": q(inertia(inertia_constant), "W/(Hz/s)"), **{key: row[key] for key in (
            "steps_at_once", "time_constant", "lowest_frequency", "lowest_over_steady", "time_within_2_percent", "virtual_energy")}},
        "sources": sources(load, step),
        "generator_set": generator_set(),
        "trace": {"time": q(times, "s"), "frequency": q([nd.FREQUENCY + x for x in trace], "Hz")},
        "checks": checks,
    }
    if sweep:
        rows = [response(value, step, droop) for value in INERTIA_CONSTANTS]
        result["against_inertia"] = rows
        with_inertia = [item for item in rows if not item["steps_at_once"]]
        checks.update({
            "rate_is_inversely_proportional_to_inertia": all(math.isclose(v(item["first_rate"]) * v(item["inertia_constant"]),
                                                                          v(with_inertia[0]["first_rate"]) * v(with_inertia[0]["inertia_constant"]), rel_tol=1e-12)
                                                             for item in with_inertia),
            "steady_value_does_not_depend_on_inertia": all(v(item["steady_frequency"]) == v(rows[0]["steady_frequency"]) for item in rows),
            "time_constant_grows_with_inertia": all(v(a["time_constant"]) < v(b["time_constant"]) for a, b in zip(rows, rows[1:])),
        })
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inertia-constant", type=float, default=nd.VIRTUAL_INERTIA, help="virtual inertia constant in s on the rating (default: %(default)s)")
    parser.add_argument("--load", type=float, default=nd.CONVERTER_ISLAND_LOAD, help="load before the step in W (default: %(default)s)")
    parser.add_argument("--step", type=float, default=nd.CONVERTER_ISLAND_STEP, help="load step in W (default: %(default)s)")
    parser.add_argument("--droop", type=float, default=nd.CONVERTER_DROOP, help="droop in per unit (default: %(default)s)")
    parser.add_argument("--no-sweep", action="store_true", help="skip the rows against the virtual inertia constant")
    args = parser.parse_args()
    return analyse(args.inertia_constant, args.load, args.step, args.droop, sweep=not args.no_sweep)


if __name__ == "__main__":
    run_cli(main)
