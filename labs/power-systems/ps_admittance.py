"""Lab - The power-flow problem of the course network: the bus admittance matrix and repeated substitution.

Purpose
    Take the four-bus course network of labs/power-systems/network_design.py and set up its power-flow problem. The
    lab turns the three branches into admittances, builds the bus admittance matrix from them, sorts the buses into
    slack, PV and PQ buses and counts unknowns against equations, for the base case and for the case with the
    generator set on. It then solves the base case by repeated substitution, one bus after the other, and prints the
    voltages after every round with their distance to the solution. The first two rounds are also computed by the
    formulas a reader uses by hand.

Inputs (SI units)
    --load-power   active power of the load at bus 3 in W (default: the design's 40e3; another value is a variation)

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value and none describes a
    real site. Balanced three-phase steady state, one phase of the star equivalent, per unit on 100 kVA. Bus 1 is the
    slack bus at 1.0 pu and angle zero; T1 stands at its nominal ratio. No shunt branches: the magnetising branch of
    T1 and the capacitance of the cables are left out. The load draws constant power whatever its voltage, and the
    converter injects constant power.

Outputs (JSON)
    branches        impedance and admittance of each branch, per unit
    matrix          the 4 x 4 bus admittance matrix, rows and columns in the order of the buses
    pattern         which entries are not zero
    bus_types       for the base case and for the generator set on: what is given and what is asked at each bus,
                    and the count of unknowns and equations
    by_hand         the first two rounds of substitution by the hand formulas
    rounds          one row per round: the voltages, the distance to the solution, the largest power mismatch
    solution        the voltages the rounds approach, and how many rounds it takes
    not_linear      the current of the load at two voltages, and the loss of voltage at bus 3 with the load doubled
    generator_on    the solution with the generator set holding bus 2

Validation performed by the script
    The matrix built here from the branches equals ps_network.admittance_matrix; it is symmetric and each of its rows
    adds up to zero. The rounds computed by hand equal those of ps_network.solve. The power balance of every bus
    closes at the solution, computed with the matrix of this lab. Unknowns and equations are equal in number in both
    cases. The lab raises an error if one of these fails.

Limits
    A small radial network in balanced steady state. Repeated substitution is shown because it can be followed by
    hand; it is slow. No voltage-dependent load, no limit of the generator's reactive power. A model result, not a
    measurement.

Reproduce
    python labs/power-systems/ps_admittance.py
    python labs/power-systems/ps_admittance.py --load-power 80e3
"""
from __future__ import annotations

import argparse

import network_design as nd
import ps_network
from ps_network import Case, cq, finite, header, q, require, run_cli

MODEL = "aipe-academy-ps-admittance-1"
ROUNDS = tuple(range(11))   # the steps of the interactive figure: rounds of substitution, 0 is the start
ASSUMED = list(nd.ASSUMED)
LIMITATIONS = [
    "Positive-sequence network in per unit without shunt branches; T1 at its nominal ratio; constant-power load and converter.",
    "Repeated substitution is shown because it can be followed by hand; it needs many rounds.",
    "A model result, not a measurement.",
]
BRANCH_NAMES = {(1, 2): "T1", (2, 3): "cable A", (2, 4): "cable B"}


def branch_admittances(branches: dict[tuple[int, int], complex]) -> dict[tuple[int, int], complex]:
    """The series admittance of every branch: one over its impedance."""
    return {ends: 1.0 / z for ends, z in branches.items()}


def build_matrix(branches: dict[tuple[int, int], complex]) -> list[list[complex]]:
    """The bus admittance matrix from the branches: a branch between m and n adds its admittance to the two diagonal
    entries (m, m) and (n, n) and subtracts it from the two entries (m, n) and (n, m)."""
    size = len(nd.BUSES)
    matrix = [[0j] * size for _ in range(size)]
    for (m, n), y in branch_admittances(branches).items():
        matrix[m - 1][m - 1] += y
        matrix[n - 1][n - 1] += y
        matrix[m - 1][n - 1] -= y
        matrix[n - 1][m - 1] -= y
    return matrix


def injected_power(matrix: list[list[complex]], voltage: list[complex], bus: int) -> complex:
    """P + jQ that enters the network at a bus: its voltage times the conjugate of the current the matrix asks for."""
    current = sum(matrix[bus - 1][m] * voltage[m] for m in range(len(voltage)))
    return voltage[bus - 1] * current.conjugate()


def load_current(voltage: float, power: complex) -> float:
    """Magnitude of the current, per unit, that a load of constant power P + jQ draws at a voltage magnitude."""
    return abs(power) / voltage


def bus_types(generator_on: bool) -> dict:
    """What is given and what is asked at each bus, and the count of unknowns against equations."""
    kinds = {1: "slack", 2: "PV" if generator_on else "PQ", 3: "PQ", 4: "PQ"}
    given = {"slack": ["V", "angle"], "PV": ["P", "V"], "PQ": ["P", "Q"]}
    connected = {1: "grid", 2: "generator set" if generator_on else "nothing", 3: "load", 4: "converter"}
    rows = {}
    for bus, kind in kinds.items():
        rows[str(bus)] = {"type": kind, "connected": connected[bus], "given": given[kind],
                          "asked": [name for name in ("P", "Q", "V", "angle") if name not in given[kind]]}
    # An unknown of the power flow is a voltage magnitude or an angle that is not given; an equation is a power that is.
    unknowns = sum(name in ("V", "angle") for row in rows.values() for name in row["asked"])
    equations = sum(name in ("P", "Q") for row in rows.values() for name in row["given"])
    return {"buses": rows, "unknowns": unknowns, "equations": equations,
            "count": {kind: sum(row["type"] == kind for row in rows.values()) for kind in ("slack", "PV", "PQ")}}


def by_hand(case: Case) -> dict:
    """The first two rounds by the formulas of the lesson, buses in the order 2, 3, 4, every voltage starting at 1 pu.

    Bus 3 and bus 4 hang on one branch each, so their line of the matrix says: the voltage of bus 2 minus the drop of
    the bus's own current in its cable. Bus 2 carries no power of its own, so its line says: the average of its three
    neighbours, weighted with the admittances of the branches."""
    z = case.branches()
    y = branch_admittances(z)
    power = case.injection()                     # P + jQ injected: negative at the load

    def end_of_cable(bus: int, v2: complex, old: complex) -> complex:
        current = (power[bus] / old).conjugate()  # current injected at the bus, from its power and its last voltage
        return v2 + z[(2, bus)] * current

    def busbar(v1: complex, v3: complex, v4: complex) -> complex:
        return (y[(1, 2)] * v1 + y[(2, 3)] * v3 + y[(2, 4)] * v4) / (y[(1, 2)] + y[(2, 3)] + y[(2, 4)])

    v1 = 1 + 0j
    rounds = [[v1, 1 + 0j, 1 + 0j, 1 + 0j]]
    for _ in range(2):
        _, v2, v3, v4 = rounds[-1]
        v2 = busbar(v1, v3, v4)
        v3 = end_of_cable(3, v2, v3)
        v4 = end_of_cable(4, v2, v4)
        rounds.append([v1, v2, v3, v4])
    return {"rounds": rounds, "first_current_of_load": (power[3] / rounds[0][2]).conjugate()}


def analyse(load_power: float = nd.LOAD_POWER) -> dict:
    finite("the load power", load_power, least=0.0)
    case = Case(load_power=load_power)
    branches = case.branches()
    admittances = branch_admittances(branches)
    matrix = build_matrix(branches)
    solved = ps_network.solve(case)
    final = [solved["voltage"][bus] for bus in ps_network.BUSES]
    history = ps_network.solve(case, sweeps=ROUNDS[-1])["history"]
    hand = by_hand(case)

    rows = []
    for k in ROUNDS:
        voltage = history[k]
        rows.append({
            "round": k,
            "voltage": {str(bus): cq(voltage[bus - 1], "pu") for bus in ps_network.BUSES},
            "distance": {str(bus): q(abs(voltage[bus - 1] - final[bus - 1]), "pu") for bus in ps_network.BUSES},
            "largest_distance": q(max(abs(a - b) for a, b in zip(voltage, final)), "pu"),
            "largest_mismatch": q(ps_network.solve(case, sweeps=k)["mismatch"], "pu"),
        })
    shrink = [rows[k + 1]["largest_distance"]["value"] / rows[k]["largest_distance"]["value"] for k in range(len(rows) - 1)
              if rows[k]["largest_distance"]["value"] > 0.0]

    demand = case.load()
    loss_once = 1.0 - abs(solved["voltage"][3])
    try:
        twice = ps_network.solve(Case(load_power=2.0 * load_power))
        doubled = {"loss_with_twice_the_load": q(1.0 - abs(twice["voltage"][3]), "pu"),
                   "voltage_with_twice_the_load": q(abs(twice["voltage"][3]), "pu"),
                   "ratio_of_losses": q((1.0 - abs(twice["voltage"][3])) / loss_once if loss_once > 0.0 else 0.0, "1")}
    except ValueError:   # the network cannot deliver twice this load: there is nothing to compare
        doubled = {"loss_with_twice_the_load": None, "voltage_with_twice_the_load": None, "ratio_of_losses": None}
    on = ps_network.solve(Case(load_power=load_power, generator=nd.G_DISPATCH))
    types = {"base_case": bus_types(False), "generator_on": bus_types(True)}

    result = {
        **header(MODEL, "numerical-simulation", ASSUMED, LIMITATIONS),
        "inputs": {"load_power": q(load_power, "W"), "load": cq(demand, "pu"), "converter": cq(case.injection()[4], "pu"),
                   "slack_voltage": q(1.0, "pu")},
        "branches": {f"{m}-{n}": {"name": BRANCH_NAMES[(m, n)], "impedance": cq(branches[(m, n)], "pu"), "admittance": cq(admittances[(m, n)], "pu")}
                     for m, n in branches},
        "matrix": [[cq(entry, "pu") for entry in row] for row in matrix],
        "pattern": [[entry != 0j for entry in row] for row in matrix],
        "non_zero_entries": sum(entry != 0j for row in matrix for entry in row),
        "bus_types": types,
        "by_hand": {"round_1": {str(bus): cq(hand["rounds"][1][bus - 1], "pu") for bus in (2, 3, 4)},
                    "round_2": {str(bus): cq(hand["rounds"][2][bus - 1], "pu") for bus in (2, 3, 4)},
                    "first_current_of_load": cq(hand["first_current_of_load"], "pu")},
        "rounds": rows,
        "shrink_per_round": {"least": q(min(shrink), "1"), "most": q(max(shrink), "1")} if shrink else None,
        "solution": {"voltage": {str(bus): cq(final[bus - 1], "pu") for bus in ps_network.BUSES}, "rounds_needed": solved["sweeps"],
                     "from_grid": cq(solved["slack"], "pu"), "within_band": abs(abs(final[2]) - 1.0) <= nd.VOLTAGE_BAND},
        "not_linear": {"current_at_nominal": q(load_current(1.0, demand), "pu"),
                       "current_at_solution": q(load_current(abs(final[2]), demand), "pu"),
                       "loss_at_bus_3": q(loss_once, "pu"), **doubled},
        "generator_on": {"power": q(nd.G_DISPATCH, "W"), "voltage": {str(bus): cq(on["voltage"][bus], "pu") for bus in ps_network.BUSES},
                         "generator_reactive_power": q(on["generator"].imag * nd.S_BASE, "var"), "from_grid": cq(on["slack"], "pu")},
    }

    # ---- validation
    shared = ps_network.admittance_matrix(case)
    size = range(len(matrix))
    wanted = {2: 0j, **case.injection()}
    checks = {
        "matrix_equals_shared_solver": all(abs(matrix[i][j] - shared[i][j]) < 1e-12 for i in size for j in size),
        "matrix_is_symmetric": all(matrix[i][j] == matrix[j][i] for i in size for j in size),
        "rows_add_up_to_zero": all(abs(sum(row)) < 1e-9 for row in matrix),
        "hand_rounds_equal_solver": all(abs(hand["rounds"][k][bus] - history[k][bus]) < 1e-12 for k in (0, 1, 2) for bus in size),
        "balance_closes_at_solution": all(abs(injected_power(matrix, final, bus) - wanted[bus]) < 1e-9 for bus in wanted),
        "slack_supplies_the_rest": abs(injected_power(matrix, final, 1) - solved["slack"]) < 1e-12,
        "unknowns_equal_equations": all(kind["unknowns"] == kind["equations"] for kind in types.values()),
        "generator_holds_bus_2": abs(abs(on["voltage"][2]) - 1.0) < 1e-9,
    }
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")
    result["checks"] = checks
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--load-power", type=float, default=nd.LOAD_POWER, help="load at bus 3 in W (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.load_power)


if __name__ == "__main__":
    run_cli(main)
