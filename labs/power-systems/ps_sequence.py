"""Lab - Symmetrical components: three balanced sets for one unbalanced set, and the sequence networks of the course network.

Purpose
    Take three phasors that are not balanced and write them as the sum of three balanced sets: a positive-sequence
    set (order a, b, c), a negative-sequence set (order a, c, b) and a zero-sequence set (three equal phasors). Put
    the sets together again, and state the unbalance of the set as the negative-sequence magnitude over the
    positive-sequence one. The default set is the worked example of the lesson: the line current of the load of the
    course network (labs/power-systems/network_design.py) at nominal voltage, placed on phase a alone. The lab then
    carries the three sequence currents through the Dyn11 transformer T1 to the 11 kV side, and gives the three
    sequence networks of the course network as a bus sees them: the positive-, negative- and zero-sequence
    impedance between the bus and the reference.

Inputs (SI units)
    --magnitudes A B C   RMS magnitudes of the three phasors (default: the load current of the design on phase a,
                         nothing on b and c)
    --angles A B C       their angles in degrees (default 0, -120, 120)
    --unit               the unit the set is printed in: A, V or pu (default A)
    --bus                the bus from which the sequence networks are seen: 2, 3 or 4 (default 3)
    --no-sweep           skip the rows of the interactive figure

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value and none describes a
    real site. Phasors are RMS values at one frequency. The network is symmetrical: its three phases are alike, so
    the three sequences do not couple. It is static (no rotating machine in the path: the generator set is off), so
    the negative-sequence impedances equal the positive-sequence ones. As the design assumes, the zero-sequence
    impedance of T1 equals its positive-sequence impedance and that of the cable is a multiple of it; the star point
    of T1 is earthed solidly; the delta winding keeps zero-sequence current out of the 11 kV side, so the grid is not
    part of the zero-sequence network.

Outputs (JSON)
    set             the three phasors
    sequence        the zero-, positive- and negative-sequence component of phase a, and the three phasors of each set
    rebuilt         the sum of the three sets, phase by phase
    unbalance       negative over positive and zero over positive magnitude
    neutral         the sum of the three phasors: three times the zero-sequence component
    single_phase_load   the worked example: the design's load current on phase a alone, its sequence currents at
                        400 V, and what the 11 kV lines carry behind the delta
    networks        the three sequence impedances seen from the bus, element by element
    return_path     the impedance of a common return that would give the cable's zero-sequence impedance
    against_phase_a the rows of the interactive figure: phases b and c carry the load current, phase a a multiple of it

Validation performed by the script
    The three sets add up to the set that was given. The operator a satisfies 1 + a + a^2 = 0. The positive- and
    negative-sequence impedances at the bus equal network_design.thevenin. The 11 kV line currents of the
    single-phase load add up to zero. The lab raises an error if one of these fails.

Limits
    Steady-state phasors only. No fault is computed here. A rotating machine has a negative-sequence impedance of
    its own, and a converter answers a negative-sequence voltage as its control decides: neither is modelled. A
    model result, not a measurement.

Reproduce
    python labs/power-systems/ps_sequence.py
    python labs/power-systems/ps_sequence.py --magnitudes 64.2 64.2 0
    python labs/power-systems/ps_sequence.py --magnitudes 230 230 207 --unit V --no-sweep
"""
from __future__ import annotations

import argparse
import cmath
import math

import network_design as nd
from ps_network import cq, finite, header, q, require, run_cli

MODEL = "aipe-academy-ps-sequence-1"
PHASE_A_STEPS = (0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0)   # the steps of the interactive figure
ASSUMED = list(nd.ASSUMED)
LIMITATIONS = [
    "Steady-state phasors in a symmetrical, static network: the three sequences do not couple and the negative-sequence impedances equal the positive-sequence ones.",
    "No fault is computed; a rotating machine and a converter have a negative-sequence behaviour of their own, which is not modelled.",
    "A model result, not a measurement.",
]
A = cmath.rect(1.0, 2.0 * math.pi / 3.0)            # the operator that turns a phasor by 120 degrees
NAMES = ("zero", "positive", "negative")


def load_current() -> float:
    """Line current in A (RMS) of the load of the design at nominal voltage."""
    return abs(nd.load()) * nd.i_base(nd.V_BASE_LV)


def balanced(magnitude: float) -> tuple[complex, complex, complex]:
    """A balanced set of the order a, b, c with phase a on the reference."""
    return (complex(magnitude), magnitude * A ** 2, magnitude * A)


def decompose(phasors) -> tuple[complex, complex, complex]:
    """The zero-, positive- and negative-sequence component of phase a of three phasors a, b, c."""
    a, b, c = phasors
    return ((a + b + c) / 3.0, (a + A * b + A ** 2 * c) / 3.0, (a + A ** 2 * b + A * c) / 3.0)


def sets(components) -> dict[str, tuple[complex, complex, complex]]:
    """The three phasors a, b, c of each sequence set, from the components of phase a."""
    zero, positive, negative = components
    return {"zero": (zero, zero, zero), "positive": (positive, A ** 2 * positive, A * positive), "negative": (negative, A * negative, A ** 2 * negative)}


def compose(components) -> tuple[complex, complex, complex]:
    """The three phasors a, b, c that the sequence components of phase a add up to."""
    parts = sets(components)
    return tuple(sum(parts[name][k] for name in NAMES) for k in range(3))


def unbalance(phasors) -> float:
    """Negative-sequence over positive-sequence magnitude."""
    _, positive, negative = decompose(phasors)
    require(abs(positive) > 0.0, "the set has no positive-sequence component, so its unbalance is not defined")
    return abs(negative) / abs(positive)


def behind_the_delta(components) -> dict:
    """Sequence components of the 400 V line currents carried to the 11 kV lines of T1 (Dyn11, ideal windings).

    The positive sequence is turned back by 30 degrees and the negative sequence forward by 30 degrees; both are
    scaled by the ratio of the line voltages. The zero sequence circulates in the delta and does not leave it."""
    zero, positive, negative = components
    ratio = nd.V_BASE_LV / nd.V_BASE_HV
    shift = cmath.rect(1.0, math.radians(30.0))
    hv = (0j, positive * ratio / shift, negative * ratio * shift)
    return {"components": hv, "lines": compose(hv), "circulating": abs(zero) * ratio * math.sqrt(3.0)}


def sequence_impedances(bus: int = 3, cable_zero_ratio: float = nd.CABLE_ZERO_SEQUENCE_RATIO) -> dict[str, dict[str, complex]]:
    """The elements between the reference and a bus in each sequence network, per unit, the generator set off."""
    cable = {2: None, 3: nd.cable_impedance(nd.CABLE_A_LENGTH), 4: nd.cable_impedance(nd.CABLE_B_LENGTH)}[bus]
    series = {"grid": nd.grid_impedance(), "transformer": nd.transformer_impedance()}
    zero = {"transformer": nd.transformer_impedance()}                # the delta is the way to the reference; the grid is behind it
    if cable is not None:
        series["cable"] = cable
        zero["cable"] = cable_zero_ratio * cable
    return {"positive": dict(series), "negative": dict(series), "zero": zero}


def phase_a_row(factor: float, current: float) -> dict:
    """Phases b and c carry `current` at their balanced angles; phase a carries `factor` times it at its own angle."""
    b, c = balanced(current)[1:]
    phasors = (complex(factor * current), b, c)
    components = tuple(x if abs(x) > 1e-12 * current else 0j for x in decompose(phasors))   # a balanced step leaves rounding dust
    return {
        "factor": q(factor, "1"),
        "set": [cq(x, "A") for x in phasors],
        "sequence": {name: cq(x, "A") for name, x in zip(NAMES, components)},
        "sets": {name: [cq(x, "A") for x in three] for name, three in sets(components).items()},
        "unbalance": q(abs(components[2]) / abs(components[1]), "1"),
        "neutral": q(abs(sum(phasors)), "A"),
    }


def analyse(magnitudes: tuple[float, float, float] | None = None, angles: tuple[float, float, float] = (0.0, -120.0, 120.0), unit: str = "A",
            bus: int = 3, sweep: bool = True) -> dict:
    load = load_current()
    magnitudes = (load, 0.0, 0.0) if magnitudes is None else tuple(magnitudes)
    require(len(magnitudes) == 3 and len(angles) == 3, "a set has three magnitudes and three angles: phase a, b and c")
    for name, value in zip("abc", magnitudes):
        finite(f"the magnitude of phase {name}", value, least=0.0)
    for name, value in zip("abc", angles):
        finite(f"the angle of phase {name}", value, least=-360.0, most=360.0)
    require(unit in ("A", "V", "pu"), "the unit of the set must be A, V or pu")
    require(bus in (2, 3, 4), "the sequence networks are seen from bus 2, 3 or 4")
    require(any(value > 0.0 for value in magnitudes), "at least one phasor of the set must be larger than zero")

    phasors = tuple(cmath.rect(m, math.radians(angle)) for m, angle in zip(magnitudes, angles))
    components = decompose(phasors)
    parts = sets(components)
    rebuilt = compose(components)
    positive = abs(components[1])
    scale = max(abs(x) for x in phasors)

    # ---- the worked example: the load current of the design on phase a alone
    one = decompose((complex(load), 0j, 0j))
    hv = behind_the_delta(one)
    single = {
        "load_current": q(load, "A"),
        "lv_sequence": {name: cq(x, "A") for name, x in zip(NAMES, one)},
        "lv_neutral": q(abs(3.0 * one[0]), "A"),
        "lv_unbalance": q(abs(one[2]) / abs(one[1]), "1"),
        "hv_sequence": {name: cq(x, "A") for name, x in zip(NAMES, hv["components"])},
        "hv_line_currents": [cq(x, "A") for x in hv["lines"]],
        "hv_sum": q(abs(sum(hv["lines"])), "A"),
        "delta_winding_current": q(hv["circulating"], "A"),
        "hv_unbalance": q(abs(hv["components"][2]) / abs(hv["components"][1]), "1"),
    }

    # ---- the three sequence networks seen from the bus
    elements = sequence_impedances(bus)
    networks = {}
    for name, chain in elements.items():
        total = sum(chain.values())
        networks[name] = {"r": q(total.real, "pu"), "x": q(total.imag, "pu"), "magnitude": q(abs(total), "pu"),
                          "elements": {part: {"r": q(z.real, "pu"), "x": q(z.imag, "pu")} for part, z in chain.items()},
                          "source": name == "positive"}
    networks["zero"]["grid"] = "not in this network: the delta winding of T1 lets no zero-sequence current into the 11 kV side"
    z1, z0 = abs(sum(elements["positive"].values())), abs(sum(elements["zero"].values()))

    result = {
        **header(MODEL, "analytical-example", ASSUMED, LIMITATIONS),
        "inputs": {"magnitudes": [q(m, unit) for m in magnitudes], "angles": [q(angle, "deg") for angle in angles], "bus": bus},
        "operator": {"a": cq(A, "1"), "a_squared": cq(A ** 2, "1")},
        "set": [cq(x, unit) for x in phasors],
        "sequence": {name: cq(x, unit) for name, x in zip(NAMES, components)},
        "sets": {name: [cq(x, unit) for x in three] for name, three in parts.items()},
        "rebuilt": [cq(x, unit) for x in rebuilt],
        "unbalance": {"defined": positive > 1e-12 * scale,
                      "negative_over_positive": q(abs(components[2]) / positive if positive > 1e-12 * scale else 0.0, "1"),
                      "zero_over_positive": q(abs(components[0]) / positive if positive > 1e-12 * scale else 0.0, "1")},
        "neutral": q(abs(sum(phasors)), unit),
        "single_phase_load": single,
        "networks": networks,
        "zero_over_positive_impedance": q(z0 / z1, "1"),
        "return_path": {"cable_zero_sequence_ratio": q(nd.CABLE_ZERO_SEQUENCE_RATIO, "1"),
                        "return_over_conductor": q((nd.CABLE_ZERO_SEQUENCE_RATIO - 1.0) / 3.0, "1"),
                        "what": "a common return with this multiple of one conductor's impedance gives the cable's zero-sequence impedance: Z0 = Z + 3 Zn"},
    }
    if sweep:
        result["against_phase_a"] = [phase_a_row(factor, load) for factor in PHASE_A_STEPS]

    # ---- validation
    checks = {
        "sets_add_up_to_the_set": all(abs(x - y) <= 1e-9 * scale for x, y in zip(rebuilt, phasors)),
        "operator_sums_to_zero": abs(1.0 + A + A ** 2) < 1e-12,
        "positive_set_is_balanced": abs(sum(parts["positive"])) <= 1e-9 * scale and abs(sum(parts["negative"])) <= 1e-9 * scale,
        "neutral_is_three_times_zero_sequence": math.isclose(abs(sum(phasors)), 3.0 * abs(components[0]), rel_tol=1e-9, abs_tol=1e-9 * scale),
        "positive_network_equals_design": abs(sum(elements["positive"].values()) - nd.thevenin(bus)) < 1e-12,
        "no_zero_sequence_behind_the_delta": abs(sum(hv["lines"])) < 1e-9 * load,
        "one_third_each": all(math.isclose(abs(x), load / 3.0, rel_tol=1e-12) for x in one),
    }
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")
    result["checks"] = checks
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--magnitudes", type=float, nargs=3, default=None, metavar=("A", "B", "C"),
                        help="RMS magnitudes of the three phasors (default: the design's load current on phase a alone)")
    parser.add_argument("--angles", type=float, nargs=3, default=(0.0, -120.0, 120.0), metavar=("A", "B", "C"), help="their angles in degrees (default: 0 -120 120)")
    parser.add_argument("--unit", default="A", help="unit of the set: A, V or pu (default: %(default)s)")
    parser.add_argument("--bus", type=int, default=3, help="bus from which the sequence networks are seen (default: %(default)s)")
    parser.add_argument("--no-sweep", action="store_true", help="skip the rows of the interactive figure")
    args = parser.parse_args()
    return analyse(None if args.magnitudes is None else tuple(args.magnitudes), tuple(args.angles), args.unit, args.bus, sweep=not args.no_sweep)


if __name__ == "__main__":
    run_cli(main)
