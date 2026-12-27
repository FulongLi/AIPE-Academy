"""Lab - The course network as an island: a generator set and a converter share the load by frequency droop.

Purpose
    The breaker at bus 1 of the course network (labs/power-systems/network_design.py) is open and the grid is gone.
    The generator set at bus 2 and the converter at bus 4 feed the load at bus 3 together, each with a frequency
    droop. The lab shares the load between them by the droops alone, then solves the power flow of the island with
    the cable losses: an island has no slack bus that supplies the losses at 50 Hz, so the frequency is the unknown
    that balances it. It reports the voltages against the band, the two terms r p and x q that make the voltage
    differences along the cables, the shift of the droop lines by which secondary control brings the island back
    to nominal frequency, and the same island for other droops of the converter.

Inputs (SI units)
    --converter-droop   droop of the converter in per unit of frequency for rated power (default: the design's 0.04)
    --generator-droop   droop of the generator set (default: the design's 0.04)
    --load-power        load at bus 3 in W (default: the design's 40e3)
    --no-sweep          skip the rows against the droop of the converter

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value and none describes a
    real site. Balanced three-phase steady state, per unit on the common base. Each source injects the active power
    P_i = (f_i0 - f) K_i with K_i = P_rated / (droop f0); its no-load frequency f_i0 is the nominal 50 Hz until
    secondary control shifts it. The generator set holds the voltage of bus 2 and supplies all the reactive power;
    the converter runs at unity power factor. A voltage droop against reactive power is not modelled: the design
    holds none. The load draws constant power whatever voltage and frequency. Impedances are those at 50 Hz;
    transformer T1 carries nothing; the capacitance of the cables is left out.

Outputs (JSON)
    units              rated power, droop and droop gain of the two sources
    sharing_of_load    the load alone shared by the droops (labs/power-systems/ps_frequency.py: droop_share)
    island             the power flow of the island: frequency, power of each source with its part of the losses,
                       reactive power, losses of the cables, voltages of buses 2 to 4 and whether they keep the band
    voltage_terms      r p and x q of the two cables, in per unit of the nominal voltage
    secondary          the shift of both droop lines that brings the island to nominal frequency
    adequacy           rated power against the load; what the converter alone could not carry
    reconnection       the difference of frequency across the open breaker before and after secondary control
    against_droop      the rows of the interactive figure, one for each droop of DROOPS

Validation performed by the script
    The power balance of buses 3 and 4 closes to 1e-10 per unit; the two sources give the load and the losses; each
    source lies on its droop line; the part of the losses each carries is in the ratio of the droop gains; with the
    droop lines shifted the island runs at nominal frequency with the same powers; the grid-connected power flow of
    the course network (ps_network.solve) with the generator set dispatched at the island's value draws nothing
    from the grid and has the same voltages. The lab raises an error if one of these fails.

Limits
    A steady state only: no transient, no inertia, no protection, no load shedding, no limit of a source. The lab
    does not cap the converter at its rating: where the droop law asks more of it than its rated power, the row says
    so and gives beside it the island with the converter held at its rating. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_microgrid.py
    python labs/power-systems/ps_microgrid.py --converter-droop 0.02 --no-sweep
    python labs/power-systems/ps_microgrid.py --load-power 50e3 --no-sweep
"""
from __future__ import annotations

import argparse
import math

import network_design as nd
import ps_frequency
from ps_network import Case, cq, finite, header, q, require, run_cli
from ps_network import solve as grid_solve

MODEL = "aipe-academy-ps-microgrid-1"
DROOPS = (0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08)   # per unit: the steps of the interactive figure
ASSUMED = list(nd.ASSUMED) + [
    "Each source follows its droop line exactly; the no-load frequency of both is the nominal frequency until secondary control shifts it.",
    "The generator set holds the voltage of bus 2 and supplies all the reactive power; the converter runs at unity power factor.",
    "The load draws constant power whatever voltage and frequency; the impedances are those at nominal frequency.",
]
LIMITATIONS = [
    "A steady state: no transient, no protection, no load shedding. A voltage droop against reactive power is not modelled.",
    "The converter is not capped at its rating; a row in which the droop law asks more of it than that says so.",
    "A model result, not a measurement.",
]
BUSES = tuple(bus for bus in nd.BUSES if bus != 1)   # the buses of the island: all but the 11 kV busbar behind the open breaker


def v(quantity: dict) -> float:
    return quantity["value"]


def generator_power() -> float:
    """Rated active power of the generator set in W."""
    return nd.G_RATING * nd.G_POWER_FACTOR


def island_matrix(case: Case = Case()) -> list[list[complex]]:
    """The bus admittance matrix of the island, per unit, rows and columns in the order of the buses 2, 3, 4: the
    two cables; the transformer, with the breaker at bus 1 open, carries nothing and is left out."""
    y = [[0j] * 3 for _ in BUSES]
    for (m, n), z in case.branches().items():
        if m in BUSES and n in BUSES:
            a, b = BUSES.index(m), BUSES.index(n)
            y[a][a] += 1.0 / z
            y[b][b] += 1.0 / z
            y[a][b] -= 1.0 / z
            y[b][a] -= 1.0 / z
    return y


def island_flow(load_power: float = nd.LOAD_POWER, generator_droop: float = nd.G_DROOP, converter_droop: float = nd.CONVERTER_DROOP,
                shift: float = 0.0, converter_fixed: float | None = None) -> dict:
    """The power flow of the island. Unknowns: the frequency and the voltages of buses 3 and 4. Bus 2 is held at
    nd.G_VOLTAGE and angle zero by the generator set. Each round takes the converter's power from its droop line at
    the present frequency (or `converter_fixed` in W, a converter held at a limit), solves the two voltages by one
    sweep of substitution, reads the power the generator set must give at bus 2, and sets the frequency at which
    the droop lines give the sum of the two powers. `shift` in Hz raises the no-load frequency of both lines."""
    case = Case(load_power=load_power)
    y = island_matrix(case)
    gain_g = ps_frequency.droop_gain(generator_power(), generator_droop) / nd.S_BASE          # pu of power per Hz
    gain_c = 0.0 if converter_fixed is not None else ps_frequency.droop_gain(nd.CONVERTER_POWER, converter_droop) / nd.S_BASE
    no_load = nd.FREQUENCY + shift
    demand = case.load()
    voltage = [complex(nd.G_VOLTAGE), complex(nd.G_VOLTAGE), complex(nd.G_VOLTAGE)]
    frequency, rounds = no_load, 0

    def current(k: int) -> complex:
        return sum(y[k][m] * voltage[m] for m in range(3))

    def converter() -> float:
        return converter_fixed / nd.S_BASE if converter_fixed is not None else (no_load - frequency) * gain_c

    for rounds in range(1, 2001):
        before, was = list(voltage), frequency
        given = {1: -demand, 2: complex(converter(), 0.0)}
        for k in (1, 2):
            rest = sum(y[k][m] * voltage[m] for m in range(3) if m != k)
            voltage[k] = (given[k].conjugate() / voltage[k].conjugate() - rest) / y[k][k]
        from_set = (voltage[0] * current(0).conjugate()).real
        frequency = no_load - (from_set + (0.0 if converter_fixed is not None else converter())) / (gain_g + gain_c)
        if max(abs(a - b) for a, b in zip(voltage, before)) < 1e-14 and abs(frequency - was) < 1e-12:
            break
    injected = [voltage[k] * current(k).conjugate() for k in range(3)]
    given = {1: -demand, 2: complex(converter(), 0.0)}
    mismatch = max(abs(injected[k] - given[k]) for k in (1, 2))
    require(mismatch < 1e-10 and all(abs(x) > 0.5 for x in voltage), "the power flow of the island does not converge: the sources cannot carry that load")
    flows = {}
    for (m, n), z in case.branches().items():
        if m in BUSES and n in BUSES:
            i = (voltage[BUSES.index(m)] - voltage[BUSES.index(n)]) / z
            flows[(m, n)] = {"current": i, "loss": abs(i) ** 2 * z.real, "reactive_loss": abs(i) ** 2 * z.imag}
    return {"frequency": frequency, "no_load": no_load, "voltage": dict(zip(BUSES, voltage)), "generator": injected[0], "converter": given[2].real,
            "load": demand, "loss": sum(row["loss"] for row in flows.values()), "flows": flows, "mismatch": mismatch, "rounds": rounds,
            "gain_generator": gain_g * nd.S_BASE, "gain_converter": gain_c * nd.S_BASE}


def sharing(load_power: float, generator_droop: float, converter_droop: float) -> dict:
    """The load alone shared by the two droops, the losses left out: ps_frequency.droop_share with the two units."""
    return ps_frequency.droop_share(load_power, [(generator_power(), generator_droop), (nd.CONVERTER_POWER, converter_droop)])


def row(load_power: float, generator_droop: float, converter_droop: float) -> dict:
    """One island: the sharing of the load alone, the power flow, and what the converter's rating says to it."""
    alone = sharing(load_power, generator_droop, converter_droop)
    flow = island_flow(load_power, generator_droop, converter_droop)
    set_power, converter_power = flow["generator"].real * nd.S_BASE, flow["converter"] * nd.S_BASE
    over = converter_power > nd.CONVERTER_POWER
    out = {
        "converter_droop": q(converter_droop, "pu"),
        "share_of_load": {"generator": alone["shares"][0]["power"], "converter": alone["shares"][1]["power"],
                          "generator_part": alone["shares"][0]["part"], "converter_part": alone["shares"][1]["part"],
                          "frequency": q(nd.FREQUENCY + v(alone["deviation"]), "Hz")},
        "generator_power": q(set_power, "W"),
        "converter_power": q(converter_power, "W"),
        "frequency": q(flow["frequency"], "Hz"),
        "loss": q(flow["loss"] * nd.S_BASE, "W"),
        "voltage_bus_3": q(abs(flow["voltage"][3]), "pu"),
        "voltage_bus_4": q(abs(flow["voltage"][4]), "pu"),
        "converter_loading": q(converter_power / nd.CONVERTER_POWER, "1"),
        "generator_loading": q(set_power / generator_power(), "1"),
        "converter_beyond_rating": over,
    }
    if over:
        held = island_flow(load_power, generator_droop, converter_droop, converter_fixed=nd.CONVERTER_POWER)
        out["converter_at_rating"] = {"converter_power": q(nd.CONVERTER_POWER, "W"), "generator_power": q(held["generator"].real * nd.S_BASE, "W"),
                                      "frequency": q(held["frequency"], "Hz")}
    return out


def analyse(converter_droop: float = nd.CONVERTER_DROOP, generator_droop: float = nd.G_DROOP, load_power: float = nd.LOAD_POWER, sweep: bool = True) -> dict:
    finite("the droop of the converter", converter_droop, least=0.005, most=0.2)
    finite("the droop of the generator set", generator_droop, least=0.005, most=0.2)
    finite("the load power", load_power, positive=True)
    rated = generator_power() + nd.CONVERTER_POWER
    require(load_power <= rated, f"the load must stay within the rated power of the two sources together ({rated / 1e3:.0f} kW): the lab sheds no load")

    alone = sharing(load_power, generator_droop, converter_droop)
    flow = island_flow(load_power, generator_droop, converter_droop)
    require(flow["generator"].real * nd.S_BASE <= generator_power(), "with these droops the generator set would be asked for more than its rated power: the lab has no limit of the prime mover")
    gain_g, gain_c = flow["gain_generator"], flow["gain_converter"]
    set_power, converter_power = flow["generator"].real * nd.S_BASE, flow["converter"] * nd.S_BASE
    loss = flow["loss"] * nd.S_BASE
    deviation = flow["frequency"] - nd.FREQUENCY
    restored = island_flow(load_power, generator_droop, converter_droop, shift=-deviation)
    tied = grid_solve(Case(load_power=load_power, converter_power=converter_power, generator=set_power, generator_voltage=nd.G_VOLTAGE))

    # r p + x q along each cable, at its receiving end (the end away from bus 2), per unit of the nominal voltage.
    z_a, z_b = Case().branches()[(2, 3)], Case().branches()[(2, 4)]
    load = flow["load"]
    terms = {
        "cable_a": {"r": q(z_a.real, "pu"), "x": q(z_a.imag, "pu"), "r_over_x": q(z_a.real / z_a.imag, "1"),
                    "p": q(load.real * nd.S_BASE, "W"), "q": q(load.imag * nd.S_BASE, "var"),
                    "r_p": q(z_a.real * load.real, "pu"), "x_q": q(z_a.imag * load.imag, "pu"),
                    "voltage_fall": q(abs(flow["voltage"][2]) - abs(flow["voltage"][3]), "pu")},
        # The converter injects active power only; the second term is what an equal reactive power would add (a what-if).
        "cable_b": {"r": q(z_b.real, "pu"), "x": q(z_b.imag, "pu"), "r_over_x": q(z_b.real / z_b.imag, "1"),
                    "p": q(converter_power, "W"), "q": q(0.0, "var"), "q_what_if": q(converter_power, "var"),
                    "r_p": q(z_b.real * flow["converter"], "pu"), "x_q": q(0.0, "pu"), "x_q_what_if": q(z_b.imag * flow["converter"], "pu"),
                    "voltage_rise": q(abs(flow["voltage"][4]) - abs(flow["voltage"][2]), "pu")},
    }
    checks = {
        "power_balance_closes": flow["mismatch"] < 1e-10,
        "sources_give_load_and_losses": math.isclose(set_power + converter_power, load_power + loss, rel_tol=1e-9),
        "each_source_lies_on_its_droop_line": math.isclose(set_power, -deviation * gain_g, rel_tol=1e-9) and math.isclose(converter_power, -deviation * gain_c, rel_tol=1e-9),
        "losses_are_shared_as_the_load_is": math.isclose((set_power - v(alone["shares"][0]["power"])) * gain_c, (converter_power - v(alone["shares"][1]["power"])) * gain_g, rel_tol=1e-6),
        "shifted_lines_give_nominal_frequency_and_the_same_powers": abs(restored["frequency"] - nd.FREQUENCY) < 1e-9
        and math.isclose(restored["generator"].real, flow["generator"].real, rel_tol=1e-9) and math.isclose(restored["converter"], flow["converter"], rel_tol=1e-9),
        "grid_connected_flow_with_this_dispatch_draws_nothing": abs(tied["slack"]) < 1e-8 and all(abs(tied["voltage"][k] - flow["voltage"][k]) < 1e-8 for k in BUSES),
    }
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")

    result = {
        **header(MODEL, "numerical-simulation", ASSUMED, LIMITATIONS),
        "inputs": {"converter_droop": q(converter_droop, "pu"), "generator_droop": q(generator_droop, "pu"), "load_power": q(load_power, "W"),
                   "load_power_factor": q(nd.LOAD_POWER_FACTOR, "1"), "frequency": q(nd.FREQUENCY, "Hz"), "generator_voltage": q(nd.G_VOLTAGE, "pu"),
                   "voltage_band": q(nd.VOLTAGE_BAND, "pu")},
        "units": {"generator": {"bus": 2, "rated_power": q(generator_power(), "W"), "droop": q(generator_droop, "pu"), "gain": q(gain_g, "W/Hz")},
                  "converter": {"bus": 4, "rated_power": q(nd.CONVERTER_POWER, "W"), "droop": q(converter_droop, "pu"), "gain": q(gain_c, "W/Hz")},
                  "gain": q(gain_g + gain_c, "W/Hz"), "rated_power": q(rated, "W")},
        "sharing_of_load": {"generator": alone["shares"][0]["power"], "converter": alone["shares"][1]["power"],
                            "generator_part": alone["shares"][0]["part"], "converter_part": alone["shares"][1]["part"],
                            "deviation": alone["deviation"], "frequency": q(nd.FREQUENCY + v(alone["deviation"]), "Hz")},
        "island": {
            "frequency": q(flow["frequency"], "Hz"), "deviation": q(deviation, "Hz"),
            "generator": {"power": q(set_power, "W"), "reactive_power": q(flow["generator"].imag * nd.S_BASE, "var"),
                          "part_of_losses": q(set_power - v(alone["shares"][0]["power"]), "W"), "loading": q(set_power / generator_power(), "1")},
            "converter": {"power": q(converter_power, "W"), "reactive_power": q(0.0, "var"),
                          "part_of_losses": q(converter_power - v(alone["shares"][1]["power"]), "W"), "loading": q(converter_power / nd.CONVERTER_POWER, "1")},
            "load": {"power": q(load.real * nd.S_BASE, "W"), "reactive_power": q(load.imag * nd.S_BASE, "var")},
            "loss": q(loss, "W"),
            "branches": {f"{m}-{n}": {"current": q(abs(item["current"]) * nd.i_base(nd.V_BASE_LV), "A"), "loss": q(item["loss"] * nd.S_BASE, "W"),
                                      "reactive_loss": q(item["reactive_loss"] * nd.S_BASE, "var")} for (m, n), item in flow["flows"].items()},
            "voltage": {str(k): cq(x, "pu") for k, x in flow["voltage"].items()},
            "within_band": {str(k): abs(abs(x) - 1.0) <= nd.VOLTAGE_BAND for k, x in flow["voltage"].items()},
            "band": {"lowest": q(1.0 - nd.VOLTAGE_BAND, "pu"), "highest": q(1.0 + nd.VOLTAGE_BAND, "pu")},
            "rounds": flow["rounds"], "largest_mismatch": q(flow["mismatch"], "pu"),
        },
        "voltage_terms": terms,
        "secondary": {"shift": q(-deviation, "Hz"), "no_load_frequency": q(nd.FREQUENCY - deviation, "Hz"),
                      "frequency_after": q(restored["frequency"], "Hz"),
                      "generator_power_after": q(restored["generator"].real * nd.S_BASE, "W"), "converter_power_after": q(restored["converter"] * nd.S_BASE, "W")},
        "adequacy": {"rated_power": q(rated, "W"), "demand": q(load_power + loss, "W"), "margin": q(rated - load_power - loss, "W"),
                     "enough": rated >= load_power + loss,
                     "converter_alone": {"rated_power": q(nd.CONVERTER_POWER, "W"), "enough": nd.CONVERTER_POWER >= load_power,
                                         "to_shed_at_least": q(max(load_power - nd.CONVERTER_POWER, 0.0), "W")}},
        "reconnection": {"must_agree": ["voltage magnitude", "frequency", "phase angle"],
                         "frequency_difference_before_secondary": q(-deviation, "Hz"),
                         "time_for_one_turn_of_the_angle": q(1.0 / abs(deviation), "s"),
                         "frequency_difference_after_secondary": q(abs(restored["frequency"] - nd.FREQUENCY), "Hz"),
                         "voltage_difference": q(abs(flow["voltage"][2]) - 1.0, "pu")},
        "checks": checks,
    }
    if sweep:
        rows = [row(load_power, generator_droop, value) for value in DROOPS]
        result["against_droop"] = rows
        result["checks"].update({
            "a_stiffer_converter_takes_more_and_holds_the_frequency_higher": all(v(a["converter_power"]) > v(b["converter_power"]) and v(a["frequency"]) > v(b["frequency"])
                                                                                for a, b in zip(rows, rows[1:])),
            "the_generator_set_stays_within_its_rating": all(v(item["generator_loading"]) <= 1.0 for item in rows),
        })
        require(all(result["checks"].values()), f"a validation check of the lab failed: {result['checks']}")
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--converter-droop", type=float, default=nd.CONVERTER_DROOP, help="droop of the converter in per unit (default: %(default)s)")
    parser.add_argument("--generator-droop", type=float, default=nd.G_DROOP, help="droop of the generator set in per unit (default: %(default)s)")
    parser.add_argument("--load-power", type=float, default=nd.LOAD_POWER, help="load at bus 3 in W (default: %(default)s)")
    parser.add_argument("--no-sweep", action="store_true", help="skip the rows against the droop of the converter")
    args = parser.parse_args()
    return analyse(args.converter_droop, args.generator_droop, args.load_power, sweep=not args.no_sweep)


if __name__ == "__main__":
    run_cli(main)
