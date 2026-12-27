"""Lab - Converters in the place of machines: inertia, rate of change of frequency, lowest point and fault current
of the island of the course network against the share of its rating that stands behind converters.

Purpose
    The island of the course network (labs/power-systems/network_design.py) keeps its rating and its load, and a
    growing share of that rating is taken from the synchronous generator set and put behind grid-following
    converters. The lab computes, for each share, what the machines that remain still give: the inertia constant of
    the system, the first rate of change of frequency after the load step of the design, the lowest point of the
    frequency by simulation, and the fault current at bus 2. It repeats the step with a fast response of the
    converters, and with converters that form the grid and carry the virtual inertia of the design.

The model (defined here from the running design; it describes no real system)
    The island has the rating S of the generator set (60 kVA), its rated power (48 kW) and its load. A share s of
    the rating is converter, the share 1 - s is synchronous machine; rated power and load divide in the same way.
    The machine share keeps the inertia constant H, the droop and the governor lag of the generator set, each on
    the machine's own rating, and its subtransient reactance. The converters follow the grid: they have no inertia,
    and into a fault they give their assumed limit of 1.2 times their rated current.
        inertia constant of the system, on S      (1 - s) H
        first rate of change of frequency         -step f0 / (2 (1 - s) H S)
        fault current at bus 2                    (1 - s) I_machine + s 1.2 I_rated      (magnitudes added)
    Three cases of who answers the frequency:
        machines_only   the governors of the machine share alone: gain (1 - s) P_rated / (R f0), behind the lag
        fast_response   as before, and the converters add the droop of the design on their share of the rated
                        power, s P_rated / (R_c f0), without a lag
        forming         closed form only: the converters form the grid and carry the virtual inertia of the design
                        on their share of the rating; the inertia constant is (1 - s) H + s H_virtual

Inputs (SI units)
    --step        load step in W (default: the design's 10e3)
    --load        load of the island before the step in W (default: the design's 30e3)
    --fall        fall of the frequency in Hz whose time is reported (default 1.0): a yardstick of this lab to
                  compare times with, not a limit of any grid code
    --time-step   step of the integrator in s (default 0.001)
    --duration    simulated time after the step in s (default 8)

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value and none describes a
    real site. One frequency in the whole island; the swing equation linearised about nominal speed; a load that
    does not change with the frequency; no losses and no voltages of the network. The converters' fault current of
    1.2 times rated current is assumed and is no standard's and no grid code's number. Fault currents are RMS,
    symmetrical, of the first cycles, at nominal voltage, and the two contributions are added as magnitudes: an
    upper bound of their phasor sum.

Outputs (JSON)
    island          rating, rated power, rated current, the machine's and the converters' fault current for the whole
                    rating, the governor lag
    rows            one row for each share of SHARES: ratings, inertia constant, kinetic energy, first rate, the time
                    to fall by --fall at that rate, fault current and fault level, the reactance behind bus 2 and the
                    short-circuit ratio of the converter share, and the three cases named above
    checks          the validation checks

Validation performed by the script
    Without converters the rows are those of the frequency lab (ps_frequency.py). In every row the case
    machines_only equals ps_frequency.simulate with the inertia constant and the droop scaled to the machine share;
    the simulated frequency ends at the closed-form steady value; half the time step gives the same lowest point
    within 0.0001 Hz; the first rate times the inertia constant is the same in every row; the fault current falls
    in equal steps; a fast response never lowers the lowest point and leaves the first rate as it is. The lab
    raises an error if one of these fails.

Limits
    A linear model without protection and without limits: no under-frequency trip, no load shedding, no limit of the
    prime mover or of the converters' power. At high shares it shows deviations at which a real set would have
    tripped and at which the linearised equation is no longer good; the rows say where the power of the machines or
    of the converters passes its rated value (`reachable`): such a row is what the linear model gives, not a state
    the island could reach. The interaction of a converter's control with the grid impedance is
    not computed: the design holds no filter and no controller for it. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_low_inertia.py
    python labs/power-systems/ps_low_inertia.py --step 5e3
    python labs/power-systems/ps_low_inertia.py --fall 0.5
"""
from __future__ import annotations

import argparse
import math

import network_design as nd
import ps_frequency
from ps_network import finite, header, q, require, run_cli

MODEL = "aipe-academy-ps-low-inertia-1"
SHARES = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)   # share of the rating behind converters: the steps of the interactive figure
ASSUMED = list(nd.ASSUMED) + [
    "The island keeps the rating, the rated power and the load of the generator set; a share of them stands behind grid-following converters "
    "without inertia, the rest is synchronous machine with the inertia constant, droop, governor lag and subtransient reactance of the set.",
    "The load does not change with the frequency; the swing equation is linearised about nominal speed; a fast response of the converters is a "
    "droop without a lag.",
    "Fault currents of machines and converters are added as magnitudes, an upper bound of their phasor sum.",
]
LIMITATIONS = [
    "A linear model without protection and without limits: no under-frequency trip, no load shedding, no limit of the prime mover or of the converters.",
    "The interaction of a converter's control with the grid impedance is described in the lesson and not computed: the design holds no filter and no controller for it.",
    "A model result, not a measurement.",
]


# ----------------------------------------------------------------------------- closed forms
def rated_power() -> float:
    """Rated active power of the island in W: that of the generator set."""
    return nd.G_RATING * nd.G_POWER_FACTOR


def rated_current() -> float:
    """Rated current in A of the whole rating of the island at 400 V."""
    return nd.G_RATING / (math.sqrt(3.0) * nd.V_BASE_LV)


def inertia_constant(share: float, forming: bool = False) -> float:
    """Inertia constant of the system in s on the whole rating. Grid-following converters add nothing; converters that
    form the grid add the virtual inertia of the design on their share."""
    return (1.0 - share) * nd.G_INERTIA_CONSTANT + (share * nd.VIRTUAL_INERTIA if forming else 0.0)


def first_rate(share: float, step: float = nd.ISLAND_STEP, forming: bool = False) -> float:
    """Rate of change of frequency in Hz/s just after a load step in W."""
    return ps_frequency.first_rate(step, inertia_constant(share, forming))


def machine_fault_current() -> float:
    """Current in A that the whole rating gives into a fault at bus 2 as a synchronous machine: nominal voltage behind
    the subtransient reactance (RMS, symmetrical, first cycles)."""
    return nd.i_base(nd.V_BASE_LV) / nd.generator_reactance(nd.G_XD_SUBTRANSIENT)


def converter_fault_current() -> float:
    """Current in A that the whole rating gives into a fault as converters: the assumed limit times the rated current."""
    return nd.CONVERTER_CURRENT_LIMIT * rated_current()


def fault_current(share: float) -> float:
    """Fault current in A at bus 2 of the island: machine share and converter share, magnitudes added."""
    return (1.0 - share) * machine_fault_current() + share * converter_fault_current()


def grid_reactance(share: float) -> float:
    """Reactance in Ohm per phase behind bus 2 at 50 Hz: the subtransient reactance of the machines that remain. The
    converters, current sources, do not lower it."""
    return nd.V_BASE_LV / (math.sqrt(3.0) * (1.0 - share) * machine_fault_current())


def short_circuit_ratio(share: float) -> float | None:
    """Fault level that the machines give at bus 2 over the rating of the converters; None without converters."""
    return None if share == 0.0 else (1.0 - share) * machine_fault_current() / (share * rated_current())


def gains(share: float, fast: bool) -> tuple[float, float]:
    """Droop gains in W/Hz: of the governors of the machine share, and of the converters (zero unless they answer)."""
    machines = ps_frequency.droop_gain((1.0 - share) * rated_power(), nd.G_DROOP)
    converters = ps_frequency.droop_gain(share * rated_power(), nd.CONVERTER_DROOP) if fast and share > 0.0 else 0.0
    return machines, converters


def machine_load_of(share: float, load: float) -> float:
    """Power in W the machines carry before the step: their share of the load."""
    return (1.0 - share) * load


# ----------------------------------------------------------------------------- the simulation
def simulate(share: float, step: float = nd.ISLAND_STEP, load: float = nd.ISLAND_LOAD, fast: bool = False,
             time_step: float = 1e-3, duration: float = 8.0) -> dict:
    """The load step at time zero by the classical fourth-order Runge-Kutta method with a fixed step: lists of time in
    s, frequency in Hz, mechanical power of the machines and power of the converters in W."""
    inertia = 2.0 * inertia_constant(share) * nd.G_RATING / nd.FREQUENCY          # W per Hz/s
    machine_gain, converter_gain = gains(share, fast)
    machine_load, converter_load = (1.0 - share) * load, share * load

    def slope(deviation: float, mechanical: float) -> tuple[float, float]:
        converters = converter_load - converter_gain * deviation
        return (mechanical + converters - load - step) / inertia, (machine_load - machine_gain * deviation - mechanical) / nd.G_GOVERNOR_LAG

    deviation, mechanical = 0.0, machine_load
    time, frequency, machines, converters = [0.0], [nd.FREQUENCY], [machine_load], [converter_load]
    for k in range(1, round(duration / time_step) + 1):
        a = slope(deviation, mechanical)
        b = slope(deviation + 0.5 * time_step * a[0], mechanical + 0.5 * time_step * a[1])
        c = slope(deviation + 0.5 * time_step * b[0], mechanical + 0.5 * time_step * b[1])
        d = slope(deviation + time_step * c[0], mechanical + time_step * c[1])
        deviation += time_step * (a[0] + 2.0 * b[0] + 2.0 * c[0] + d[0]) / 6.0
        mechanical += time_step * (a[1] + 2.0 * b[1] + 2.0 * c[1] + d[1]) / 6.0
        time.append(k * time_step)
        frequency.append(nd.FREQUENCY + deviation)
        machines.append(mechanical)
        converters.append(converter_load - converter_gain * deviation)
    return {"time": time, "frequency": frequency, "machine_power": machines, "converter_power": converters,
            "inertia": inertia, "first_slope": slope(0.0, machine_load)[0]}


def time_to_fall(run: dict, fall: float) -> float | None:
    """Time in s at which the simulated frequency has first fallen by `fall` Hz; None if it never does."""
    level = nd.FREQUENCY - fall
    for k in range(1, len(run["frequency"])):
        before, after = run["frequency"][k - 1], run["frequency"][k]
        if after <= level < before:
            return run["time"][k - 1] + (before - level) / (before - after) * (run["time"][k] - run["time"][k - 1])
    return None


def case(share: float, step: float, load: float, fast: bool, fall: float, time_step: float, duration: float) -> tuple[dict, dict]:
    """One share, one answer to the frequency: the closed-form steady value and what the simulation gives, with its checks."""
    run = simulate(share, step, load, fast, time_step, duration)
    machine_gain, converter_gain = gains(share, fast)
    steady = -step / (machine_gain + converter_gain)
    k = min(range(len(run["frequency"])), key=run["frequency"].__getitem__)
    finer = simulate(share, step, load, fast, time_step / 2.0, min(duration, run["time"][k] + 0.2))
    machine_rated = (1.0 - share) * rated_power()
    reached = time_to_fall(run, fall)
    checks = {
        "ends_at_the_steady_value": abs(run["frequency"][-1] - nd.FREQUENCY - steady) <= 0.01 * abs(steady),
        "machines_settle_at_the_closed_form_power": abs(run["machine_power"][-1] - (machine_load_of(share, load) - machine_gain * steady)) <= 0.01 * step,
        "half_the_step_gives_the_same_lowest_point": abs(min(finer["frequency"]) - run["frequency"][k]) < 1e-4,
        "the_first_slope_is_the_closed_form": math.isclose(run["first_slope"], first_rate(share, step), rel_tol=1e-12),
    }
    return {
        "droop_gain": q(machine_gain + converter_gain, "W/Hz"),
        "machine_droop_gain": q(machine_gain, "W/Hz"),
        "converter_droop_gain": q(converter_gain, "W/Hz"),
        "steady_deviation": q(steady, "Hz"),
        "steady_frequency": q(nd.FREQUENCY + steady, "Hz"),
        "lowest_frequency": q(run["frequency"][k], "Hz"),
        "lowest_deviation": q(run["frequency"][k] - nd.FREQUENCY, "Hz"),
        "time_of_lowest": q(run["time"][k], "s"),
        "time_to_fall": q(reached, "s"),
        "settled_machine_power": q(machine_load_of(share, load) - machine_gain * steady, "W"),
        "highest_machine_power": q(max(run["machine_power"]), "W"),
        "highest_converter_power": q(max(run["converter_power"]), "W"),
        "machine_rated_power": q(machine_rated, "W"),
        "machines_within_rated_power": max(run["machine_power"]) <= machine_rated + 1e-6,
        "converter_rated_power": q(share * rated_power(), "W"),
        "converters_within_rated_power": max(run["converter_power"]) <= share * rated_power() + 1e-6,
        # Where the machines are asked for more than their rated power the row is what the linear model gives, not a
        # state the island could reach: the machines would be at their limit first.
        "reachable": max(run["machine_power"]) <= machine_rated + 1e-6 and max(run["converter_power"]) <= share * rated_power() + 1e-6,
    }, checks


def row(share: float, step: float = nd.ISLAND_STEP, load: float = nd.ISLAND_LOAD, fall: float = 1.0,
        time_step: float = 1e-3, duration: float = 8.0) -> tuple[dict, dict]:
    """Everything the lab says of one share, and the checks made on the way."""
    rate = first_rate(share, step)
    machines, converters = (1.0 - share) * machine_fault_current(), share * converter_fault_current()
    alone, checks_alone = case(share, step, load, False, fall, time_step, duration)
    fast, checks_fast = case(share, step, load, True, fall, time_step, duration)
    # The same step by the frequency lab, with inertia constant and droop scaled to the machine share.
    reference = ps_frequency.simulate((1.0 - share) * nd.G_INERTIA_CONSTANT, load, step, nd.G_DROOP / (1.0 - share), nd.G_GOVERNOR_LAG, time_step, duration)
    checks = {f"machines_only_{name}": passed for name, passed in checks_alone.items()}
    checks.update({f"fast_response_{name}": passed for name, passed in checks_fast.items()})
    checks["machines_only_is_the_frequency_lab_scaled"] = abs(min(reference["frequency"]) - alone["lowest_frequency"]["value"]) < 1e-9
    checks["a_fast_response_does_not_lower_the_lowest_point"] = fast["lowest_frequency"]["value"] >= alone["lowest_frequency"]["value"] - 1e-12
    ratio = short_circuit_ratio(share)
    return {
        "share": q(share, "1"),
        "machine_rating": q((1.0 - share) * nd.G_RATING, "VA"),
        "converter_rating": q(share * nd.G_RATING, "VA"),
        "inertia_constant": q(inertia_constant(share), "s"),
        "kinetic_energy": q(inertia_constant(share) * nd.G_RATING, "J"),
        "first_rate": q(rate, "Hz/s"),
        "time_to_fall_at_first_rate": q(fall / abs(rate), "s"),
        "time_to_fall_over_governor_lag": q(fall / abs(rate) / nd.G_GOVERNOR_LAG, "1"),
        "fault_current": q(machines + converters, "A"),
        "fault_current_machines": q(machines, "A"),
        "fault_current_converters": q(converters, "A"),
        "fault_current_over_rated": q((machines + converters) / rated_current(), "1"),
        "fault_level": q(math.sqrt(3.0) * nd.V_BASE_LV * (machines + converters), "VA"),
        "grid_reactance": q(grid_reactance(share), "Ohm"),
        "short_circuit_ratio": q(ratio, "1"),
        "spare_machine_power": q((1.0 - share) * (rated_power() - load), "W"),
        "machines_only": alone,
        "fast_response": fast,
        "forming": {"inertia_constant": q(inertia_constant(share, True), "s"), "first_rate": q(first_rate(share, step, True), "Hz/s")},
    }, checks


def analyse(step: float = nd.ISLAND_STEP, load: float = nd.ISLAND_LOAD, fall: float = 1.0, time_step: float = 1e-3, duration: float = 8.0) -> dict:
    finite("the load step", step, positive=True)
    finite("the load before the step", load, least=0.0)
    require(load + step <= rated_power(), f"the load after the step must stay within the rated power of the island ({rated_power() / 1e3:.0f} kW)")
    finite("the fall of the frequency", fall, least=0.1, most=5.0)
    finite("the time step", time_step, least=1e-4, most=2e-3)
    finite("the duration", duration, least=8.0, most=60.0)

    rows, checks = [], {}
    for share in SHARES:
        item, made = row(share, step, load, fall, time_step, duration)
        rows.append(item)
        for name, passed in made.items():
            checks[name] = checks.get(name, True) and passed
    first = rows[0]
    by_frequency_lab = ps_frequency.simulate(nd.G_INERTIA_CONSTANT, load, step, nd.G_DROOP, nd.G_GOVERNOR_LAG, time_step, duration)
    checks.update({
        "without_converters_the_rate_is_the_frequency_lab_s": first["first_rate"]["value"] == ps_frequency.first_rate(step, nd.G_INERTIA_CONSTANT),
        "without_converters_the_lowest_point_is_the_frequency_lab_s": abs(first["machines_only"]["lowest_frequency"]["value"] - min(by_frequency_lab["frequency"])) < 1e-9,
        "without_converters_the_fault_current_is_the_machine_s": first["fault_current"]["value"] == machine_fault_current(),
        "rate_times_inertia_is_the_same_in_every_row": all(math.isclose(item["first_rate"]["value"] * item["inertia_constant"]["value"],
                                                                         first["first_rate"]["value"] * first["inertia_constant"]["value"], rel_tol=1e-12) for item in rows),
        "the_fault_current_falls_in_equal_steps": all(math.isclose(a["fault_current"]["value"] - b["fault_current"]["value"],
                                                                    (machine_fault_current() - converter_fault_current()) * (SHARES[1] - SHARES[0]), rel_tol=1e-9)
                                                      for a, b in zip(rows, rows[1:])),
        "with_a_fast_response_the_steady_value_is_the_same_in_every_row": all(math.isclose(item["fast_response"]["steady_deviation"]["value"],
                                                                                           first["machines_only"]["steady_deviation"]["value"], rel_tol=1e-12) for item in rows),
    })
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")
    return {
        **header(MODEL, "numerical-simulation", ASSUMED, LIMITATIONS),
        "inputs": {"step": q(step, "W"), "load": q(load, "W"), "fall": q(fall, "Hz"), "time_step": q(time_step, "s"), "duration": q(duration, "s"),
                   "frequency": q(nd.FREQUENCY, "Hz")},
        "island": {"rating": q(nd.G_RATING, "VA"), "rated_power": q(rated_power(), "W"), "rated_current": q(rated_current(), "A"),
                   "inertia_constant_of_the_machines": q(nd.G_INERTIA_CONSTANT, "s"), "droop": q(nd.G_DROOP, "pu"), "governor_lag": q(nd.G_GOVERNOR_LAG, "s"),
                   "converter_droop": q(nd.CONVERTER_DROOP, "pu"),
                   "converter_droop_is_on": "the converters' share of the rated power of the island (its power factor times their kVA), so that the "
                                            "droop gain of the whole island does not change with the share",
                   "power_factor": q(nd.G_POWER_FACTOR, "1"), "droop_gain_with_a_fast_response": q(ps_frequency.droop_gain(rated_power(), nd.G_DROOP), "W/Hz"), "virtual_inertia": q(nd.VIRTUAL_INERTIA, "s"),
                   "subtransient_reactance": q(nd.G_XD_SUBTRANSIENT, "pu"),
                   "machine_fault_current": q(machine_fault_current(), "A"),
                   "converter_current_limit": q(nd.CONVERTER_CURRENT_LIMIT, "pu"),
                   "converter_fault_current": q(converter_fault_current(), "A"),
                   "converter_limit_is": "assumed; no standard's and no grid code's number"},
        "simulation": {"method": "classical fourth-order Runge-Kutta, fixed step", "time_step": q(time_step, "s"), "duration": q(duration, "s")},
        "rows": rows,
        "checks": checks,
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--step", type=float, default=nd.ISLAND_STEP, help="load step in W (default: %(default)s)")
    parser.add_argument("--load", type=float, default=nd.ISLAND_LOAD, help="load before the step in W (default: %(default)s)")
    parser.add_argument("--fall", type=float, default=1.0, help="fall of the frequency in Hz whose time is reported (default: %(default)s)")
    parser.add_argument("--time-step", type=float, default=1e-3, help="step of the integrator in s (default: %(default)s)")
    parser.add_argument("--duration", type=float, default=8.0, help="simulated time in s (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.step, args.load, args.fall, args.time_step, args.duration)


if __name__ == "__main__":
    run_cli(main)
