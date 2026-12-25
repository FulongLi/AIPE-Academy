"""Lab - Circuit analysis methods: node analysis, mesh analysis, equivalent sources and superposition.

Purpose
    A network of sources and resistors is solved in two systematic ways, by node voltages and by
    mesh currents, and the two must agree. Seen from two terminals the same network behaves like
    one source and one resistor (Thevenin), or like a current source with a resistor across it
    (Norton). With two sources the response is the sum of the responses to each source alone.

Inputs (SI units)
    --source             voltage of the source in V (default 24)
    --top                resistor from the source to node A in Ohm (default 2.4)
    --bottom             resistor from node A to the reference node in Ohm (default 2.4)
    --wire               resistor from node A to node B in Ohm (default 1.2)
    --load               load resistor from node B to the reference node in Ohm (default 4.8)
    --second-source      voltage of the second source of the superposition circuit in V (default 12)
    --second-resistance  resistor between the second source and the output node in Ohm (default 2.4)

Circuits
    ladder          the source, the top resistor to node A, the bottom resistor from A to the
                    reference node, the wire from A to node B, the load from B to the reference
                    node. Two unknown node voltages, or two mesh currents.
    divider         the ladder without the wire: source, top and bottom resistor, and the load
                    across the bottom resistor. Its two output terminals are node A and the
                    reference node; the equivalents are those of the divider without its load.
    two sources     the source through the top resistor and the second source through the second
                    resistance feed one node, from which the load goes to the reference node.

Sign conventions
    Node voltages are counted against the reference node. A resistor current is counted from the
    node named first to the node named second. Mesh currents circulate clockwise; the first mesh
    holds the source, the top and the bottom resistor, the second the bottom resistor, the wire
    and the load. Power is counted positive where it is taken (passive sign convention).

Assumptions
    Ideal voltage and current sources, ideal resistors, wires without resistance, steady DC.

Outputs (JSON)
    node_analysis   the two equations as a matrix, the node voltages by elimination and by
                    substitution, the branch currents and the power balance
    mesh_analysis   the two equations as a matrix, the mesh currents and the node voltages they give
    thevenin        open-circuit voltage, resistance with the source set to zero, short-circuit
                    current; the load voltage, current and power; the ladder solved through the
                    equivalent; the load that takes the most power, with the efficiency of the
                    equivalent circuit and of the real divider
    against_load    the load voltage, current and power for a list of loads (the steps of the
                    lesson's figure)
    norton          the equivalent current source and the load voltage it gives
    superposition   the load voltage and power for each source alone and for both

Validation performed by the script
    The script raises if node analysis by elimination and by substitution disagree, if mesh
    analysis gives other node voltages than node analysis, if Kirchhoff's current law or the
    power balance of the ladder fails, if the Thevenin resistance found with the source set to
    zero is not the open-circuit voltage divided by the short-circuit current, if the load voltage
    through the Thevenin or the Norton equivalent is not that of node analysis, if any load of the
    list takes more power than the load equal to the Thevenin resistance, or if the voltages of
    the two sources alone do not add up to the voltage with both.

Limits
    A calculation on ideal elements, not a measurement. The resistors may differ by a factor
    of 1e5 at most: beyond that a current is the difference of two nearly equal node voltages
    and loses its digits, and the script refuses the input instead of printing such a value. An equivalent source reproduces the
    voltage and the current at the two terminals; it says nothing about the power turned to
    heat inside the network it replaces.

Reproduce
    python labs/foundations/circuit_methods.py
    python labs/foundations/circuit_methods.py --load 1.2
    python labs/foundations/circuit_methods.py --wire 0.6 --load 9.6
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402

MODEL = "aipe-academy-circuit-methods-1"
LOADS = (0.3, 0.6, 1.2, 2.4, 4.8, 9.6, 19.2)  # ohms: the steps of the lesson's figure
TOLERANCE = 1e-9
WIDEST_SPREAD = 1e5  # largest ratio between two resistors of the network


def solve(matrix: list[list[float]], rhs: list[float]) -> list[float]:
    """The unknowns of a small set of linear equations, by Gaussian elimination with row exchange."""
    size = len(matrix)
    if size == 0 or any(len(row) != size for row in matrix) or len(rhs) != size:
        raise ValueError("the equations need a square matrix and one right-hand side per row")
    rows = [[float(x) for x in row] + [float(b)] for row, b in zip(matrix, rhs)]
    scale = max(abs(x) for row in matrix for x in row)
    for k in range(size):
        pivot = max(range(k, size), key=lambda r: abs(rows[r][k]))
        if abs(rows[pivot][k]) <= 1e-12 * scale:
            raise ValueError("the equations have no single solution: a node floats or two equations say the same")
        rows[k], rows[pivot] = rows[pivot], rows[k]
        for r in range(k + 1, size):
            factor = rows[r][k] / rows[k][k]
            for c in range(k, size + 1):
                rows[r][c] -= factor * rows[k][c]
    unknowns = [0.0] * size
    for k in reversed(range(size)):
        unknowns[k] = (rows[k][size] - sum(rows[k][c] * unknowns[c] for c in range(k + 1, size))) / rows[k][k]
    return unknowns


def parallel(a: float, b: float) -> float:
    return a * b / (a + b)


def agree(name: str, a: float, b: float, scale: float) -> None:
    if abs(a - b) > TOLERANCE * max(abs(scale), 1e-300):
        raise ValueError(f"internal check failed: {name} ({a!r} against {b!r})")


def one_node(sources: list[tuple[float, float]], shunts: list[float]) -> float:
    """Voltage of one node fed by sources (voltage, series resistance) and loaded by resistors to the reference node."""
    conductance = sum(1.0 / r for _, r in sources) + sum(1.0 / r for r in shunts)
    return solve([[conductance]], [sum(u / r for u, r in sources)])[0]


def load_point(v_open: float, r_inner: float, load: float) -> tuple[float, float, float]:
    """Voltage, current and power of a load on a source of open-circuit voltage v_open behind r_inner."""
    current = v_open / (r_inner + load)
    return load * current, current, load * current * current


def analyse(v_source: float = 24.0, r_top: float = 2.4, r_bottom: float = 2.4, r_wire: float = 1.2, r_load: float = 4.8,
            v_second: float = 12.0, r_second: float = 2.4, loads: tuple[float, ...] = LOADS) -> dict:
    vs = fc.positive("the source voltage", v_source)
    rt, rb = fc.positive("the top resistor", r_top), fc.positive("the bottom resistor", r_bottom)
    rw, rl = fc.positive("the wire resistance", r_wire), fc.positive("the load resistor", r_load)
    v2, r2 = fc.positive("the second source voltage", v_second), fc.positive("the second resistance", r_second)
    loads = tuple(fc.positive("a load of the list", x) for x in loads)
    if not loads or list(loads) != sorted(set(loads)):
        raise ValueError("the loads of the list must be distinct and in ascending order")
    resistors = (rt, rb, rw, rl, r2) + loads
    if max(resistors) > WIDEST_SPREAD * min(resistors):
        raise ValueError(f"the resistors differ by more than a factor of {WIDEST_SPREAD:g}: a current would be the difference of "
                         "two nearly equal voltages and lose its digits")

    # ---- node analysis of the ladder: Kirchhoff's current law at A and at B, currents leaving the node
    g_matrix = [[1.0 / rt + 1.0 / rb + 1.0 / rw, -1.0 / rw],
                [-1.0 / rw, 1.0 / rw + 1.0 / rl]]
    g_rhs = [vs / rt, 0.0]
    va, vb = solve(g_matrix, g_rhs)
    # By hand: the equation at B gives vA = vB (1 + Rw/RL); put into the equation at A.
    ratio = 1.0 + rw / rl
    vb_hand = (vs / rt) / (ratio * (1.0 / rt + 1.0 / rb + 1.0 / rw) - 1.0 / rw)
    va_hand = ratio * vb_hand
    agree("node analysis by elimination and by substitution give different voltages at A", va, va_hand, vs)
    agree("node analysis by elimination and by substitution give different voltages at B", vb, vb_hand, vs)
    i_top, i_bottom, i_wire = (vs - va) / rt, va / rb, (va - vb) / rw
    i_load = vb / rl
    agree("Kirchhoff's current law fails at node A", i_top, i_bottom + i_wire, i_top)
    agree("Kirchhoff's current law fails at node B", i_wire, i_load, i_top)
    p_source = vs * i_top
    p_parts = [(vs - va) * i_top, va * i_bottom, (va - vb) * i_wire, vb * i_load]
    agree("the power balance of the ladder fails", p_source, sum(p_parts), p_source)

    # ---- mesh analysis of the ladder: Kirchhoff's voltage law round each mesh, currents clockwise
    r_matrix = [[rt + rb, -rb],
                [-rb, rb + rw + rl]]
    r_rhs = [vs, 0.0]
    i1, i2 = solve(r_matrix, r_rhs)
    agree("mesh analysis and node analysis give different voltages at A", rb * (i1 - i2), va, vs)
    agree("mesh analysis and node analysis give different voltages at B", rl * i2, vb, vs)

    # ---- Thevenin equivalent of the divider (source, top, bottom) at its output, node A
    v_open = one_node([(vs, rt)], [rb])
    r_th = parallel(rt, rb)                      # the source set to zero is a wire: top and bottom in parallel
    i_short = vs / rt                            # a wire across the output takes all the current of the top resistor
    agree("the Thevenin resistance is not the open-circuit voltage over the short-circuit current", r_th, v_open / i_short, r_th)
    agree("a test current of 1 A into the output with the source at zero does not see the Thevenin resistance",
          solve([[1.0 / rt + 1.0 / rb]], [1.0])[0], r_th, r_th)
    v_load, i_through, p_load = load_point(v_open, r_th, rl)
    v_node = one_node([(vs, rt)], [rb, rl])
    agree("the Thevenin equivalent and node analysis give different load voltages", v_load, v_node, vs)
    p_source_divider = vs * (vs - v_node) / rt
    v_ladder, _, _ = load_point(v_open, r_th + rw, rl)
    agree("the Thevenin equivalent with the wire and node analysis of the ladder disagree", v_ladder, vb, vs)
    v_best, i_best, p_best = load_point(v_open, r_th, r_th)
    v_best_node = one_node([(vs, rt)], [rb, r_th])
    p_source_best = vs * (vs - v_best_node) / rt

    against_load = []
    for load in loads:
        voltage, current, power = load_point(v_open, r_th, load)
        if power > p_best * (1.0 + TOLERANCE):
            raise ValueError(f"internal check failed: a load of {load} Ohm takes more power than the load equal to the Thevenin resistance")
        agree("a load of the list has another voltage by node analysis", voltage, one_node([(vs, rt)], [rb, load]), vs)
        against_load.append({"load": fc.q(load, "Ohm"), "voltage": fc.q(voltage, "V"), "current": fc.q(current, "A"),
                             "power": fc.q(power, "W"), "share_of_the_largest_power": fc.q(power / p_best, "1")})

    # ---- Norton equivalent: the short-circuit current with the same resistance across it
    v_norton = i_short * parallel(r_th, rl)
    agree("the Norton equivalent and the Thevenin equivalent give different load voltages", v_norton, v_load, vs)
    i_norton_load = i_short * r_th / (r_th + rl)   # current division
    agree("the Norton equivalent and the Thevenin equivalent give different load currents", i_norton_load, i_through, i_short)

    # ---- superposition: two sources feed one node; a source set to zero is a wire
    v_first = one_node([(vs, rt), (0.0, r2)], [rl])
    v_other = one_node([(0.0, rt), (v2, r2)], [rl])
    v_both = one_node([(vs, rt), (v2, r2)], [rl])
    agree("the voltages of the two sources alone do not add up to the voltage with both", v_first + v_other, v_both, vs)

    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"source_voltage": fc.q(vs, "V"), "top_resistor": fc.q(rt, "Ohm"), "bottom_resistor": fc.q(rb, "Ohm"),
                   "wire_resistance": fc.q(rw, "Ohm"), "load_resistor": fc.q(rl, "Ohm"),
                   "second_source_voltage": fc.q(v2, "V"), "second_resistance": fc.q(r2, "Ohm")},
        "node_analysis": {
            "unknowns": 2,
            "conductance_matrix": {"value": g_matrix, "unit": "S"},
            "right_hand_side": {"value": g_rhs, "unit": "A"},
            "node_a_voltage": fc.q(va, "V"), "node_b_voltage": fc.q(vb, "V"),
            "by_substitution": {"ratio_of_a_to_b": fc.q(ratio, "1"), "node_a_voltage": fc.q(va_hand, "V"), "node_b_voltage": fc.q(vb_hand, "V")},
            "top_current": fc.q(i_top, "A"), "bottom_current": fc.q(i_bottom, "A"), "wire_current": fc.q(i_wire, "A"),
            "load_current": fc.q(i_load, "A"),
            "source_power": fc.q(p_source, "W"), "sum_of_resistor_powers": fc.q(sum(p_parts), "W"),
        },
        "mesh_analysis": {
            "unknowns": 2,
            "resistance_matrix": {"value": r_matrix, "unit": "Ohm"},
            "right_hand_side": {"value": r_rhs, "unit": "V"},
            "first_mesh_current": fc.q(i1, "A"), "second_mesh_current": fc.q(i2, "A"),
            "node_a_voltage": fc.q(rb * (i1 - i2), "V"), "node_b_voltage": fc.q(rl * i2, "V"),
        },
        "thevenin": {
            "open_circuit_voltage": fc.q(v_open, "V"), "resistance": fc.q(r_th, "Ohm"), "short_circuit_current": fc.q(i_short, "A"),
            "load_voltage": fc.q(v_load, "V"), "load_current": fc.q(i_through, "A"), "load_power": fc.q(p_load, "W"),
            "load_voltage_by_node_analysis": fc.q(v_node, "V"),
            "sag": fc.q(v_open - v_load, "V"),
            "heat_in_the_equivalent_resistance": fc.q(r_th * i_through * i_through, "W"),
            "heat_in_the_real_divider": fc.q(p_source_divider - p_load, "W"),
            "with_the_wire": {"resistance": fc.q(r_th + rw, "Ohm"), "load_voltage": fc.q(v_ladder, "V")},
            "largest_power": {
                "load": fc.q(r_th, "Ohm"), "voltage": fc.q(v_best, "V"), "current": fc.q(i_best, "A"), "power": fc.q(p_best, "W"),
                "efficiency_of_the_equivalent": fc.q(p_best / (v_open * i_best), "1"),
                "efficiency_of_the_real_divider": fc.q(p_best / p_source_best, "1"),
            },
        },
        "against_load": against_load,
        "norton": {"current": fc.q(i_short, "A"), "resistance": fc.q(r_th, "Ohm"),
                   "resistance_with_the_load": fc.q(parallel(r_th, rl), "Ohm"),
                   "load_voltage": fc.q(v_norton, "V"), "load_current": fc.q(i_norton_load, "A")},
        "superposition": {
            "first_source_alone": {"voltage": fc.q(v_first, "V"), "power": fc.q(v_first * v_first / rl, "W")},
            "second_source_alone": {"voltage": fc.q(v_other, "V"), "power": fc.q(v_other * v_other / rl, "W")},
            "sum_of_the_voltages": fc.q(v_first + v_other, "V"),
            "sum_of_the_powers": fc.q((v_first * v_first + v_other * v_other) / rl, "W"),
            "both_sources": {"voltage": fc.q(v_both, "V"), "power": fc.q(v_both * v_both / rl, "W")},
        },
        "assumptions": ["Ideal voltage and current sources, ideal resistors, wires without resistance, steady DC."],
        "limitations": fc.LIMITATIONS + ["An equivalent source reproduces the terminals only, not the heat inside the network it replaces."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", type=float, default=24.0, help="source voltage in V (default: %(default)s)")
    parser.add_argument("--top", type=float, default=2.4, help="top resistor in Ohm (default: %(default)s)")
    parser.add_argument("--bottom", type=float, default=2.4, help="bottom resistor in Ohm (default: %(default)s)")
    parser.add_argument("--wire", type=float, default=1.2, help="wire resistance in Ohm (default: %(default)s)")
    parser.add_argument("--load", type=float, default=4.8, help="load resistor in Ohm (default: %(default)s)")
    parser.add_argument("--second-source", type=float, default=12.0, help="second source voltage in V (default: %(default)s)")
    parser.add_argument("--second-resistance", type=float, default=2.4, help="second resistance in Ohm (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.source, args.top, args.bottom, args.wire, args.load, args.second_source, args.second_resistance)


if __name__ == "__main__":
    fc.run_cli(main)
