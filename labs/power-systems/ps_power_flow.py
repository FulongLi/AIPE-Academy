"""Lab - Newton-Raphson power flow of the course network: voltages, flows and losses.

Purpose
    Solve the four-bus course network of labs/power-systems/network_design.py by the Newton-Raphson method, written
    out in full: the power each bus injects from the bus admittance matrix and the voltages (polar form), the
    mismatch against the power that is given, the Jacobian matrix of the partial derivatives, and the correction from
    a small Gaussian elimination. The lab prints the mismatch of every iteration and the first step in detail, the
    bus voltages, the flow at both ends of every branch, the losses, and the power balance of every bus and of the
    whole network. It solves the same case again by repeated substitution (labs/power-systems/ps_network.py) and
    compares, solves three changed cases (a tap step, the converter without injection, the generator set holding the
    voltage of bus 2), and solves the network for a row of loads at bus 3.

Inputs (SI units)
    --tap                 tap position of T1, -2 to 2 (default 0, the nominal ratio)
    --load-power          active power of the load at bus 3 in W (default: the design's 40e3); the power factor stays
                          the design's. Another load is a variation, not the design
    --converter-power     active power the converter injects at bus 4 in W (default: the design's 10e3)
    --converter-reactive  reactive power it injects in var (default 0: unity power factor)
    --generator           power in W that the generator set injects at bus 2 while it holds bus 2 at 1.0 pu
                          (default: the set is off; the design's case "generator on" is 30e3)
    --no-sweep            skip the changed cases and the rows against the load

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value and none describes a
    real site. Balanced three-phase steady state, one phase of the star equivalent, per unit on 100 kVA. Bus 1 is the
    slack bus at 1.0 pu and angle zero. The transformer is its series impedance behind an ideal ratio; its magnetising
    branch and the capacitance of the cables are left out. The load draws constant power whatever its voltage. The
    generator set, when on, gives whatever reactive power holding its voltage takes: no limit is checked.

Outputs (JSON)
    buses           kind, voltage (per unit and degrees), injected active and reactive power, inside the band or not
    from_grid, generator   what enters at bus 1 and what the generator set gives
    branches        current in A, power sent and received, loss, for T1 and the two cables
    loss, reactive_loss    of the whole network
    balance         for every bus: the power injected minus the power leaving into its branches; for the network:
                    everything injected minus the losses
    newton          the largest mismatch before every iteration, and the first step: mismatch, Jacobian, correction
    substitution    the number of sweeps the solver by substitution takes, and its largest mismatch after every sweep,
                    measured as for Newton-Raphson: the largest of the mismatches of P and of Q
    cases           the base case and three changed cases, solved again
    against_load    the rows of the interactive figure

Validation performed by the script
    Every bus voltage equals that of ps_network.solve, the solver by repeated substitution, to 1e-8 per unit. The
    power balance of every bus closes to 1e-9 per unit, and so does that of the network: what is injected is what is
    lost. The Jacobian matrix of the first step equals one found by finite differences. The lab raises an error if
    one of these fails or if the iteration does not converge.

Limits
    A small radial network in balanced steady state. No voltage-dependent load, no limit of the generator's reactive
    power, no shunt branch, no unbalance. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_power_flow.py
    python labs/power-systems/ps_power_flow.py --tap -1 --no-sweep
    python labs/power-systems/ps_power_flow.py --generator 30e3 --no-sweep
"""
from __future__ import annotations

import argparse
import cmath
import math

import network_design as nd
import ps_network
from ps_network import Case, admittance_matrix, cq, finite, header, q, require, run_cli

MODEL = "aipe-academy-ps-power-flow-1"
LOAD_STEPS = (5e3, 10e3, 15e3, 20e3, 25e3, 30e3, 35e3, 40e3, 45e3, 50e3, 55e3, 60e3)   # W: the steps of the interactive figure
ASSUMED = list(nd.ASSUMED)
LIMITATIONS = [
    "A small radial network in balanced steady state; constant-power load; no shunt branches; no limit of the generator's reactive power.",
    "The load steps other than the design's are a variation of the design.",
    "A model result, not a measurement.",
]


# ----------------------------------------------------------------------------- the pieces of one Newton step
def injected(y: list[list[complex]], magnitude: list[float], angle: list[float]) -> list[complex]:
    """P + jQ that each bus injects into the network, from the admittance matrix and the voltages in polar form."""
    voltage = [cmath.rect(m, a) for m, a in zip(magnitude, angle)]
    return [voltage[k] * sum(y[k][m] * voltage[m] for m in range(len(y))).conjugate() for k in range(len(y))]


def jacobian(y: list[list[complex]], magnitude: list[float], angle: list[float], angles: list[int], magnitudes: list[int]) -> list[list[float]]:
    """Partial derivatives of the injected P (rows: the buses in `angles`) and Q (rows: the buses in `magnitudes`)
    by the angles of the buses in `angles` and the voltage magnitudes of the buses in `magnitudes`."""
    s = injected(y, magnitude, angle)

    def terms(k: int, m: int) -> tuple[float, float]:
        """G cos + B sin and G sin - B cos of the pair, with the difference of their angles."""
        g, b, d = y[k][m].real, y[k][m].imag, angle[k] - angle[m]
        return g * math.cos(d) + b * math.sin(d), g * math.sin(d) - b * math.cos(d)

    def dp_dangle(k: int, m: int) -> float:
        return -s[k].imag - y[k][k].imag * magnitude[k] ** 2 if k == m else magnitude[k] * magnitude[m] * terms(k, m)[1]

    def dp_dmagnitude(k: int, m: int) -> float:
        return s[k].real / magnitude[k] + y[k][k].real * magnitude[k] if k == m else magnitude[k] * terms(k, m)[0]

    def dq_dangle(k: int, m: int) -> float:
        return s[k].real - y[k][k].real * magnitude[k] ** 2 if k == m else -magnitude[k] * magnitude[m] * terms(k, m)[0]

    def dq_dmagnitude(k: int, m: int) -> float:
        return s[k].imag / magnitude[k] - y[k][k].imag * magnitude[k] if k == m else magnitude[k] * terms(k, m)[1]

    return ([[dp_dangle(k, m) for m in angles] + [dp_dmagnitude(k, m) for m in magnitudes] for k in angles]
            + [[dq_dangle(k, m) for m in angles] + [dq_dmagnitude(k, m) for m in magnitudes] for k in magnitudes])


def eliminate(matrix: list[list[float]], right: list[float]) -> list[float]:
    """Solve matrix * x = right by Gaussian elimination with row exchange."""
    size = len(right)
    rows = [list(row) + [value] for row, value in zip(matrix, right)]
    for column in range(size):
        pivot = max(range(column, size), key=lambda r: abs(rows[r][column]))
        require(abs(rows[pivot][column]) > 1e-12, "the Jacobian matrix is singular: the power flow of this case has no solution nearby")
        rows[column], rows[pivot] = rows[pivot], rows[column]
        for r in range(column + 1, size):
            factor = rows[r][column] / rows[column][column]
            for c in range(column, size + 1):
                rows[r][c] -= factor * rows[column][c]
    x = [0.0] * size
    for r in reversed(range(size)):
        x[r] = (rows[r][size] - sum(rows[r][c] * x[c] for c in range(r + 1, size))) / rows[r][r]
    return x


def substitution_mismatch(case: Case, history: list[list[complex]]) -> list[float]:
    """The largest of the mismatches of P and of Q after every sweep of the solver by substitution: the measure the
    Newton-Raphson iteration uses, so that the two can be drawn on one scale. A bus that holds its voltage has no
    equation for Q."""
    y, given = admittance_matrix(case), case.injection()
    on = case.generator is not None
    wanted = {1: complex(case.generator / nd.S_BASE, 0.0) if on else 0j, 2: given[3], 3: given[4]}   # by index
    rows = []
    for voltage in history:
        s = [voltage[k] * sum(y[k][m] * voltage[m] for m in range(4)).conjugate() for k in range(4)]
        rows.append(max([abs(wanted[k].real - s[k].real) for k in (1, 2, 3)]
                        + [abs(wanted[k].imag - s[k].imag) for k in ((2, 3) if on else (1, 2, 3))]))
    return rows


def newton(case: Case = Case(), most: int = 20) -> dict:
    """The case solved by Newton-Raphson from a flat start. Buses are counted from 0 here: bus 1 is index 0."""
    case.check()
    y, given = admittance_matrix(case), case.injection()
    on = case.generator is not None
    wanted = {1: complex(case.generator / nd.S_BASE, 0.0) if on else 0j, 2: given[3], 3: given[4]}   # by index
    angles = [1, 2, 3]                                   # the angle of every bus but the slack bus is unknown
    magnitudes = [2, 3] if on else [1, 2, 3]             # a bus that holds its voltage has no unknown magnitude
    magnitude = [1.0, case.generator_voltage if on else 1.0, 1.0, 1.0]
    angle = [0.0] * 4

    def mismatch() -> list[float]:
        s = injected(y, magnitude, angle)
        return [wanted[k].real - s[k].real for k in angles] + [wanted[k].imag - s[k].imag for k in magnitudes]

    history, first = [], None
    for _ in range(most + 1):
        delta = mismatch()
        history.append(max(abs(value) for value in delta))
        if history[-1] < ps_network.TOLERANCE:
            break
        matrix = jacobian(y, magnitude, angle, angles, magnitudes)
        step = eliminate(matrix, delta)
        if first is None:
            first = {"mismatch": delta, "jacobian": matrix, "correction": step}
        for place, k in enumerate(angles):
            angle[k] += step[place]
        for place, k in enumerate(magnitudes):
            magnitude[k] += step[len(angles) + place]
    require(history[-1] < ps_network.TOLERANCE and all(0.3 < value < 2.0 for value in magnitude),
            "the power flow of this case does not converge: the network cannot deliver that power")
    voltage = [cmath.rect(m, a) for m, a in zip(magnitude, angle)]
    flows = {}
    for (m, n), z in case.branches().items():
        a = case.ratio() if (m, n) == (1, 2) else 1.0
        current = (voltage[m - 1] / a - voltage[n - 1]) / z
        flows[(m, n)] = {"current": current, "sent": voltage[m - 1] / a * current.conjugate(), "received": voltage[n - 1] * current.conjugate(),
                         "loss": abs(current) ** 2 * z}
    return {"case": case, "voltage": {k + 1: voltage[k] for k in range(4)}, "injected": {k + 1: s for k, s in enumerate(injected(y, magnitude, angle))},
            "flows": flows, "loss": sum(row["loss"] for row in flows.values()), "history": history, "first": first,
            "unknowns": [f"angle of bus {k + 1}" for k in angles] + [f"voltage of bus {k + 1}" for k in magnitudes],
            "equations": [f"P of bus {k + 1}" for k in angles] + [f"Q of bus {k + 1}" for k in magnitudes],
            "kinds": {1: "slack", 2: "PV" if on else "PQ", 3: "PQ", 4: "PQ"}, "y": y, "angles": angles, "magnitudes": magnitudes}


def balances(s: dict) -> dict[int, complex]:
    """For every bus: the power injected minus the power that leaves into its branches (zero in a solution)."""
    left = dict(s["injected"])
    for (m, n), row in s["flows"].items():
        left[m] -= row["sent"]
        left[n] += row["received"]
    return left


# ----------------------------------------------------------------------------- the result as the lesson reads it
def summary(case: Case) -> dict:
    """One solved case in a few lines: for the changed cases and the rows against the load."""
    s = newton(case)
    amp = nd.i_base(nd.V_BASE_LV)
    current_a = abs(s["flows"][(2, 3)]["current"]) * amp
    return {
        "tap": case.tap, "load_power": q(case.load_power, "W"), "converter_power": q(case.converter_power, "W"),
        "converter_reactive": q(case.converter_reactive, "var"), "generator_on": case.generator is not None,
        "voltage": {str(k): q(abs(x), "pu") for k, x in s["voltage"].items()},
        "within_band": {str(k): abs(abs(x) - 1.0) <= nd.VOLTAGE_BAND for k, x in s["voltage"].items()},
        "from_grid": {"power": q(s["injected"][1].real * nd.S_BASE, "W"), "reactive_power": q(s["injected"][1].imag * nd.S_BASE, "var")},
        "generator": {"power": q(s["injected"][2].real * nd.S_BASE if case.generator is not None else 0.0, "W"),
                      "reactive_power": q(s["injected"][2].imag * nd.S_BASE if case.generator is not None else 0.0, "var")},
        "loss": q(s["loss"].real * nd.S_BASE, "W"),
        "cable_a_current": q(current_a, "A"), "cable_a_loading": q(current_a / nd.CABLE_AMPACITY, "1"),
        "iterations": len(s["history"]) - 1,
    }


def analyse(tap: int = 0, load_power: float = nd.LOAD_POWER, converter_power: float = nd.CONVERTER_POWER, converter_reactive: float = 0.0,
            generator: float | None = None, sweep: bool = True) -> dict:
    finite("the load power", load_power, least=0.0)
    case = Case(tap=tap, load_power=load_power, converter_power=converter_power, converter_reactive=converter_reactive, generator=generator)
    s = newton(case)
    other = ps_network.solve(case)
    amp = {(1, 2): nd.i_base(nd.V_BASE_HV), (2, 3): nd.i_base(nd.V_BASE_LV), (2, 4): nd.i_base(nd.V_BASE_LV)}
    left = balances(s)
    total = sum(s["injected"].values())
    first = s["first"]

    result = {
        **header(MODEL, "numerical-simulation", ASSUMED, LIMITATIONS),
        "inputs": {"tap": tap, "load_power": q(load_power, "W"), "load_power_factor": q(case.load_power_factor, "1"),
                   "load_reactive_power": q(case.load().imag * nd.S_BASE, "var"),
                   "converter_power": q(converter_power, "W"), "converter_reactive": q(converter_reactive, "var"),
                   "generator_on": generator is not None, "generator_power": q(generator if generator is not None else 0.0, "W"),
                   "voltage_band": q(nd.VOLTAGE_BAND, "pu"), "cable_rating": q(nd.CABLE_AMPACITY, "A")},
        "buses": {str(k): {"kind": s["kinds"][k], "voltage": cq(x, "pu"),
                           "power": q(s["injected"][k].real * nd.S_BASE, "W"), "reactive_power": q(s["injected"][k].imag * nd.S_BASE, "var"),
                           "within_band": abs(abs(x) - 1.0) <= nd.VOLTAGE_BAND} for k, x in s["voltage"].items()},
        "from_grid": {"power": q(s["injected"][1].real * nd.S_BASE, "W"), "reactive_power": q(s["injected"][1].imag * nd.S_BASE, "var")},
        "generator": {"power": q(s["injected"][2].real * nd.S_BASE if generator is not None else 0.0, "W"),
                      "reactive_power": q(s["injected"][2].imag * nd.S_BASE if generator is not None else 0.0, "var")},
        "branches": {f"{m}-{n}": {"current": q(abs(row["current"]) * amp[(m, n)], "A"), "current_pu": q(abs(row["current"]), "pu"),
                                  "sent": {"power": q(row["sent"].real * nd.S_BASE, "W"), "reactive_power": q(row["sent"].imag * nd.S_BASE, "var")},
                                  "received": {"power": q(row["received"].real * nd.S_BASE, "W"), "reactive_power": q(row["received"].imag * nd.S_BASE, "var")},
                                  "loss": q(row["loss"].real * nd.S_BASE, "W"), "reactive_loss": q(row["loss"].imag * nd.S_BASE, "var")}
                     for (m, n), row in s["flows"].items()},
        "loss": q(s["loss"].real * nd.S_BASE, "W"), "reactive_loss": q(s["loss"].imag * nd.S_BASE, "var"),
        "cable_a_loading": q(abs(s["flows"][(2, 3)]["current"]) * amp[(2, 3)] / nd.CABLE_AMPACITY, "1"),
        "balance": {"buses": {str(k): {"power": q(x.real, "pu"), "reactive_power": q(x.imag, "pu")} for k, x in left.items()},
                    "network": {"injected_power": q(total.real * nd.S_BASE, "W"), "injected_reactive_power": q(total.imag * nd.S_BASE, "var"),
                                "injected_minus_loss": q(abs(total - s["loss"]), "pu")}},
        "newton": {"iterations": len(s["history"]) - 1, "unknowns": s["unknowns"], "equations": s["equations"],
                   "largest_mismatch": [q(value, "pu") for value in s["history"]],
                   "first_step": {"start": "every bus at 1.0 pu and angle zero" + (" (bus 2 at the voltage it holds)" if generator is not None else ""),
                                  "mismatch": [q(value, "pu") for value in first["mismatch"]],
                                  "jacobian": first["jacobian"],
                                  "correction": [q(math.degrees(value), "deg") for value in first["correction"][:len(s["angles"])]]
                                                + [q(value, "pu") for value in first["correction"][len(s["angles"]):]],
                                  "voltage_after": {str(k + 1): q((case.generator_voltage if generator is not None and k == 1 else 1.0)
                                                                  + (first["correction"][len(s["angles"]) + s["magnitudes"].index(k)] if k in s["magnitudes"] else 0.0), "pu")
                                                    for k in (1, 2, 3)}}},
        "substitution": {"sweeps": other["sweeps"],
                         "largest_voltage_difference": q(max(abs(other["voltage"][k] - s["voltage"][k]) for k in ps_network.BUSES), "pu")},
    }
    if sweep:
        result["substitution"]["largest_mismatch"] = [q(value, "pu") for value in substitution_mismatch(case, other["history"])]
        result["cases"] = {"base": summary(Case()), "tap_down": summary(Case(tap=-1)), "converter_off": summary(Case(converter_power=0.0)),
                           "generator_on": summary(Case(generator=nd.G_DISPATCH))}
        result["against_load"] = [summary(Case(load_power=power)) for power in LOAD_STEPS]

    # ---- validation
    step = 1e-6
    start_m, start_a = [1.0, case.generator_voltage if generator is not None else 1.0, 1.0, 1.0], [0.0] * 4
    numeric = []
    for kind, k in [("a", k) for k in s["angles"]] + [("m", k) for k in s["magnitudes"]]:
        hi_m, hi_a, lo_m, lo_a = list(start_m), list(start_a), list(start_m), list(start_a)
        (hi_a if kind == "a" else hi_m)[k] += step
        (lo_a if kind == "a" else lo_m)[k] -= step
        hi, lo = injected(s["y"], hi_m, hi_a), injected(s["y"], lo_m, lo_a)
        numeric.append([(hi[b].real - lo[b].real) / (2 * step) for b in s["angles"]] + [(hi[b].imag - lo[b].imag) / (2 * step) for b in s["magnitudes"]])
    checks = {
        "equals_solver_by_substitution": result["substitution"]["largest_voltage_difference"]["value"] < 1e-8,
        "balance_of_every_bus_closes": all(abs(x) < 1e-9 for x in left.values()),
        "balance_of_the_network_closes": abs(total - s["loss"]) < 1e-9,
        "jacobian_equals_finite_differences": all(abs(first["jacobian"][r][c] - numeric[c][r]) < 1e-6 for r in range(len(numeric)) for c in range(len(numeric))),
        "given_powers_are_met": abs(s["injected"][3] + case.load()) < 1e-9 and abs(s["injected"][4] - complex(converter_power, converter_reactive) / nd.S_BASE) < 1e-9,
    }
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")
    result["checks"] = checks
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tap", type=int, default=0, help="tap position of T1 (default: %(default)s)")
    parser.add_argument("--load-power", type=float, default=nd.LOAD_POWER, help="load at bus 3 in W (default: %(default)s)")
    parser.add_argument("--converter-power", type=float, default=nd.CONVERTER_POWER, help="injection at bus 4 in W (default: %(default)s)")
    parser.add_argument("--converter-reactive", type=float, default=0.0, help="reactive injection at bus 4 in var (default: %(default)s)")
    parser.add_argument("--generator", type=float, default=None, help="power of the generator set in W; it then holds bus 2 at 1.0 pu (default: off)")
    parser.add_argument("--no-sweep", action="store_true", help="skip the changed cases and the rows against the load")
    args = parser.parse_args()
    return analyse(args.tap, args.load_power, args.converter_power, args.converter_reactive, args.generator, sweep=not args.no_sweep)


if __name__ == "__main__":
    run_cli(main)
