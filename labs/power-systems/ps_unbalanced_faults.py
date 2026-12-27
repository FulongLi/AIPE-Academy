"""Lab - Unbalanced faults at a bus of the course network: the sequence networks connected for each kind of fault.

Purpose
    Compute the currents and the voltages of the four kinds of short circuit at a low-voltage bus of the course
    network of labs/power-systems/network_design.py (bus 3, the load, unless another is asked for): three phases,
    one phase to earth, two phases, two phases to earth. Each fault is one way of connecting the positive-, the
    negative- and the zero-sequence network seen from the bus. The lab then shows what the earthing does: the
    zero-sequence impedance of the cable is swept from 1 to 6 times its positive-sequence impedance, and a resistance
    may be put between the star point of T1 and earth. It also states what the converter at bus 4 can feed.

Inputs (SI units)
    --bus                          the faulted bus: 2, 3 or 4 (default 3)
    --cable-zero-sequence-ratio    zero-sequence over positive-sequence impedance of the cable (default: the design's 4)
    --earthing-resistance          resistance in Ohm between the star point of T1 and earth (default 0: earthed solidly,
                                   as the design has it; any other value is a variation)
    --no-sweep                     skip the rows against the zero-sequence impedance of the cable

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value and none describes a
    real site. The fault is fed by the grid alone; before the fault the bus stands at nominal voltage and the load is
    neglected. No impedance in the fault itself. The negative-sequence impedance equals the positive-sequence one (a
    grid behind a reactance, a transformer and a cable: nothing rotates in the path). The zero-sequence network starts
    at the earthed star point of T1, because the delta winding lets no zero-sequence current through to the grid: it
    holds T1, with the same impedance as in the positive sequence, and the cable. Phase a is the faulted phase of the
    fault of one phase to earth; b and c are the faulted phases of the other two.

Outputs (JSON)
    sequence_impedances   the three impedances seen from the bus, per unit on 100 kVA
    faults                for each kind: sequence currents, phase currents in A (RMS), the current to earth, the phase
                          voltages at the fault in per unit of the phase voltage before the fault and in V (RMS, phase
                          to earth), and the current against that of the three-phase fault
    earthing              the two ends of the lever: the star point earthed as asked for, and isolated
    converter             what the converter at bus 4 can feed into a fault (the design's assumed limit)
    against_cable_ratio   the rows of the interactive figure

Validation performed by the script
    The lab holds its own transform between phases and sequence components; a set goes there and back unchanged. The
    conditions at the fault hold for every kind (no voltage on a faulted phase, no current in a healthy one, the two
    currents of a fault between two phases equal and opposite). The positive-sequence impedance is
    network_design.thevenin of the bus and the three-phase current is network_design.fault_current. The lab raises an
    error if one of these fails.

Limits
    Steady-state fault currents at the fundamental frequency, without the decaying offset; no load, no generator set,
    no arc. A converter is not an impedance and is not in these networks. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_unbalanced_faults.py
    python labs/power-systems/ps_unbalanced_faults.py --cable-zero-sequence-ratio 1
    python labs/power-systems/ps_unbalanced_faults.py --earthing-resistance 1 --no-sweep
    python labs/power-systems/ps_unbalanced_faults.py --bus 2 --no-sweep
"""
from __future__ import annotations

import argparse
import cmath
import math

import network_design as nd
from ps_network import cq, finite, header, q, require, run_cli

MODEL = "aipe-academy-ps-unbalanced-faults-1"
CABLE_RATIOS = (1.0, 2.0, 3.0, 4.0, 5.0, 6.0)   # zero-sequence / positive-sequence impedance of the cable: the steps of the interactive figure
KINDS = ("three-phase", "one-phase-to-earth", "two-phases", "two-phases-to-earth")
ASSUMED = list(nd.ASSUMED) + [
    "The fault is fed by the grid alone at nominal voltage; the load is neglected and the fault has no impedance.",
    "Negative-sequence impedance equals positive-sequence impedance; the zero-sequence network holds T1 and the cable and ends at the delta winding.",
]
LIMITATIONS = [
    "Steady-state currents at the fundamental frequency; no decaying offset, no load, no generator set, no arc.",
    "A converter is a controlled current source, not an impedance: it is stated beside the networks, not solved in them.",
    "A model result, not a measurement.",
]


def operator() -> complex:
    """The operator a: a turn of 120 degrees."""
    return cmath.exp(2j * math.pi / 3.0)


def to_sequence(a: complex, b: complex, c: complex) -> tuple[complex, complex, complex]:
    """Zero-, positive- and negative-sequence component (of phase a) of three phasors."""
    t = operator()
    return (a + b + c) / 3.0, (a + t * b + t * t * c) / 3.0, (a + t * t * b + t * c) / 3.0


def to_phases(zero: complex, positive: complex, negative: complex) -> tuple[complex, complex, complex]:
    """The three phasors a, b, c from the sequence components of phase a."""
    t = operator()
    return zero + positive + negative, zero + t * t * positive + t * negative, zero + t * positive + t * t * negative


def cable_of(bus: int) -> complex:
    """Positive-sequence impedance, per unit, of the cable between bus 2 and the faulted bus (none for bus 2)."""
    return {2: 0j, 3: nd.cable_impedance(nd.CABLE_A_LENGTH), 4: nd.cable_impedance(nd.CABLE_B_LENGTH)}[bus]


def sequence_impedances(bus: int = 3, cable_ratio: float = nd.CABLE_ZERO_SEQUENCE_RATIO, earthing_resistance: float = 0.0) -> tuple[complex, complex, complex]:
    """Positive-, negative- and zero-sequence impedance seen from a low-voltage bus, per unit.

    Three times the earthing resistance stands in the zero-sequence network: all three zero-sequence currents
    return through it."""
    positive = nd.thevenin(bus)
    zero = nd.transformer_impedance() + cable_ratio * cable_of(bus) + 3.0 * earthing_resistance / nd.z_base(nd.V_BASE_LV)
    return positive, positive, zero


def sequence_currents(kind: str, z1: complex, z2: complex, z0: complex | None, emf: complex = 1.0 + 0j) -> tuple[complex, complex, complex]:
    """Zero-, positive- and negative-sequence current of a fault, per unit, from the connection of the networks.

    `z0` None stands for a zero-sequence network that is open (an isolated star point)."""
    if kind == "three-phase":
        return 0j, emf / z1, 0j
    if kind == "two-phases":                         # positive and negative network joined at the fault: one loop
        return 0j, emf / (z1 + z2), -emf / (z1 + z2)
    if kind == "one-phase-to-earth":                 # the three networks in series: one current
        i = 0j if z0 is None else emf / (z1 + z2 + z0)
        return i, i, i
    if kind == "two-phases-to-earth":                # negative and zero network in parallel, fed through the positive
        if z0 is None:
            return sequence_currents("two-phases", z1, z2, None, emf)
        i1 = emf / (z1 + z2 * z0 / (z2 + z0))
        return -i1 * z2 / (z2 + z0), i1, -i1 * z0 / (z2 + z0)
    raise ValueError(f"the kind of fault must be one of {', '.join(KINDS)}")


def fault(kind: str, z1: complex, z2: complex, z0: complex | None) -> dict:
    """Currents and voltages at the fault as complex numbers: currents in per unit, voltages in per unit of the phase voltage before the fault."""
    emf = 1.0 + 0j
    i0, i1, i2 = sequence_currents(kind, z1, z2, z0, emf)
    # Each network by itself: the voltage at the fault is the source less the drop (only the positive network has a source).
    v1, v2 = emf - z1 * i1, -z2 * i2
    v0 = -(emf - z1 * i1 - z2 * i2) if z0 is None and kind == "one-phase-to-earth" else (0j if z0 is None else -z0 * i0)
    currents, voltages = to_phases(i0, i1, i2), to_phases(v0, v1, v2)
    return {"sequence_currents": (i0, i1, i2), "sequence_voltages": (v0, v1, v2), "currents": currents, "voltages": voltages, "earth": 3.0 * i0}


def faulted_phases(kind: str) -> tuple[int, ...]:
    return {"three-phase": (0, 1, 2), "one-phase-to-earth": (0,), "two-phases": (1, 2), "two-phases-to-earth": (1, 2)}[kind]


def conditions_hold(kind: str, f: dict) -> bool:
    """What the fault itself imposes on the phases."""
    i, u = f["currents"], f["voltages"]
    small = 1e-9
    healthy = [k for k in range(3) if k not in faulted_phases(kind)]
    ok = all(abs(i[k]) < small for k in healthy)
    if kind == "two-phases":
        ok = ok and abs(i[1] + i[2]) < small and abs(u[1] - u[2]) < small and abs(f["earth"]) < small
    else:
        ok = ok and all(abs(u[k]) < small for k in faulted_phases(kind))
    return ok and abs(sum(i) - f["earth"]) < small


def describe(kind: str, f: dict, three_phase_current: float) -> dict:
    """One fault as the JSON of the lab."""
    amp, volt = nd.i_base(nd.V_BASE_LV), nd.V_BASE_LV / math.sqrt(3.0)
    largest = max(abs(f["currents"][k]) for k in faulted_phases(kind))
    healthy = [k for k in range(3) if k not in faulted_phases(kind)]
    names = "abc"
    return {
        "faulted_phases": [names[k] for k in faulted_phases(kind)],
        "sequence_currents": {name: cq(value, "pu") for name, value in zip(("zero", "positive", "negative"), f["sequence_currents"])},
        "sequence_voltages": {name: cq(value, "pu") for name, value in zip(("zero", "positive", "negative"), f["sequence_voltages"])},
        "phase_currents": {names[k]: cq(f["currents"][k] * amp, "A") for k in range(3)},
        "current": q(largest * amp, "A"),
        "current_pu": q(largest, "pu"),
        "earth_current": q(abs(f["earth"]) * amp, "A"),
        "against_three_phase": q(largest * amp / three_phase_current, "1"),
        "phase_voltages": {names[k]: cq(f["voltages"][k], "pu") for k in range(3)},
        "healthy_voltages": {names[k]: {"per_unit": q(abs(f["voltages"][k]), "pu"), "volts": q(abs(f["voltages"][k]) * volt, "V")} for k in healthy},
    }


def earth_fault_row(bus: int, cable_ratio: float, earthing_resistance: float) -> dict:
    """The fault of one phase to earth for one zero-sequence impedance of the cable: a row of the interactive figure."""
    z1, z2, z0 = sequence_impedances(bus, cable_ratio, earthing_resistance)
    f = fault("one-phase-to-earth", z1, z2, z0)
    amp, volt = nd.i_base(nd.V_BASE_LV), nd.V_BASE_LV / math.sqrt(3.0)
    three = amp / abs(z1)
    return {
        "cable_ratio": q(cable_ratio, "1"),
        "zero": {"r": q(z0.real, "pu"), "x": q(z0.imag, "pu"), "magnitude": q(abs(z0), "pu")},
        "zero_over_positive": q(abs(z0) / abs(z1), "1"),
        "current": q(abs(f["currents"][0]) * amp, "A"),
        "three_phase_current": q(three, "A"),
        "against_three_phase": q(abs(f["currents"][0]) * amp / three, "1"),
        "voltage_b": {"per_unit": q(abs(f["voltages"][1]), "pu"), "volts": q(abs(f["voltages"][1]) * volt, "V")},
        "voltage_c": {"per_unit": q(abs(f["voltages"][2]), "pu"), "volts": q(abs(f["voltages"][2]) * volt, "V")},
    }


def analyse(bus: int = 3, cable_ratio: float = nd.CABLE_ZERO_SEQUENCE_RATIO, earthing_resistance: float = 0.0, sweep: bool = True) -> dict:
    require(bus in (2, 3, 4), "the faulted bus must be 2, 3 or 4: a bus of the 400 V network, whose star point is earthed")
    finite("the zero-sequence ratio of the cable", cable_ratio, least=0.5, most=20.0)
    finite("the earthing resistance", earthing_resistance, least=0.0, most=1000.0)
    amp, volt = nd.i_base(nd.V_BASE_LV), nd.V_BASE_LV / math.sqrt(3.0)
    z1, z2, z0 = sequence_impedances(bus, cable_ratio, earthing_resistance)
    solved = {kind: fault(kind, z1, z2, z0) for kind in KINDS}
    three = abs(solved["three-phase"]["currents"][0]) * amp
    isolated = fault("one-phase-to-earth", z1, z2, None)
    earth = solved["one-phase-to-earth"]
    limit = nd.CONVERTER_CURRENT_LIMIT * nd.converter_rated_current()

    result = {
        **header(MODEL, "analytical-example", ASSUMED, LIMITATIONS),
        "inputs": {"bus": bus, "cable_zero_sequence_ratio": q(cable_ratio, "1"), "earthing_resistance": q(earthing_resistance, "Ohm"),
                   "voltage_before_fault": {"line_to_line": q(nd.V_BASE_LV, "V"), "phase": q(volt, "V")}},
        "base": {"power": q(nd.S_BASE, "VA"), "voltage": q(nd.V_BASE_LV, "V"), "current": q(amp, "A"), "impedance": q(nd.z_base(nd.V_BASE_LV), "Ohm")},
        "sequence_impedances": {
            "positive": {"r": q(z1.real, "pu"), "x": q(z1.imag, "pu"), "magnitude": q(abs(z1), "pu")},
            "negative": {"r": q(z2.real, "pu"), "x": q(z2.imag, "pu"), "magnitude": q(abs(z2), "pu")},
            "zero": {"r": q(z0.real, "pu"), "x": q(z0.imag, "pu"), "magnitude": q(abs(z0), "pu")},
            "zero_parts": {"transformer": {"r": q(nd.transformer_impedance().real, "pu"), "x": q(nd.transformer_impedance().imag, "pu")},
                           "cable": {"r": q((cable_ratio * cable_of(bus)).real, "pu"), "x": q((cable_ratio * cable_of(bus)).imag, "pu")},
                           "earthing": {"r": q(3.0 * earthing_resistance / nd.z_base(nd.V_BASE_LV), "pu")}},
            "zero_over_positive": q(abs(z0) / abs(z1), "1"),
            "series_of_three": {"r": q((z1 + z2 + z0).real, "pu"), "x": q((z1 + z2 + z0).imag, "pu"), "magnitude": q(abs(z1 + z2 + z0), "pu")},
            "positive_and_negative": {"r": q((z1 + z2).real, "pu"), "x": q((z1 + z2).imag, "pu"), "magnitude": q(abs(z1 + z2), "pu")},
        },
        "faults": {kind: describe(kind, solved[kind], three) for kind in KINDS},
        "earthing": {
            "as_asked": {"earth_fault_current": q(abs(earth["currents"][0]) * amp, "A"),
                         "highest_healthy_voltage": q(max(abs(earth["voltages"][1]), abs(earth["voltages"][2])), "pu")},
            "star_point_isolated": {"earth_fault_current": q(abs(isolated["currents"][0]) * amp, "A"),
                                    "highest_healthy_voltage": q(max(abs(isolated["voltages"][1]), abs(isolated["voltages"][2])), "pu"),
                                    "highest_healthy_voltage_volts": q(max(abs(isolated["voltages"][1]), abs(isolated["voltages"][2])) * volt, "V")},
        },
        "converter": {
            "rated_current": q(nd.converter_rated_current(), "A"), "current_limit": q(nd.CONVERTER_CURRENT_LIMIT, "pu"),
            "fault_current": q(limit, "A"),
            "against_earth_fault_current_of_grid": q(limit / (abs(earth["currents"][0]) * amp), "1"),
            "against_three_phase_current_of_grid": q(limit / three, "1"),
            "negative_sequence": "set by its control, not by an impedance: a converter that keeps its three currents balanced feeds none",
        },
    }
    if sweep:
        result["against_cable_ratio"] = [earth_fault_row(bus, ratio, earthing_resistance) for ratio in CABLE_RATIOS]

    # ---- validation
    probe = (1.0 + 0j, cmath.rect(0.7, -2.4), cmath.rect(1.2, 1.9))
    checks = {
        "transform_there_and_back": all(abs(x - y) < 1e-12 for x, y in zip(to_phases(*to_sequence(*probe)), probe)),
        "balanced_set_is_positive_sequence": abs(to_sequence(1.0, operator() ** 2, operator())[1] - 1.0) < 1e-12
                                             and abs(to_sequence(1.0, operator() ** 2, operator())[0]) < 1e-12,
        "fault_conditions_hold": all(conditions_hold(kind, solved[kind]) for kind in KINDS),
        "positive_sequence_is_the_design": abs(z1 - nd.thevenin(bus)) < 1e-12,
        "three_phase_current_is_the_design": math.isclose(three, nd.fault_current(bus), rel_tol=1e-12),
        "two_phases_is_root_three_over_two": math.isclose(v(result["faults"]["two-phases"]["against_three_phase"]), math.sqrt(3.0) / 2.0, rel_tol=1e-12),
        "isolated_star_point_gives_line_voltage": math.isclose(v(result["earthing"]["star_point_isolated"]["highest_healthy_voltage"]), math.sqrt(3.0), rel_tol=1e-12),
    }
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")
    result["checks"] = checks
    return result


def v(quantity: dict) -> float:
    return quantity["value"]


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bus", type=int, default=3, help="the faulted bus, 2, 3 or 4 (default: %(default)s)")
    parser.add_argument("--cable-zero-sequence-ratio", type=float, default=nd.CABLE_ZERO_SEQUENCE_RATIO,
                        help="zero-sequence over positive-sequence impedance of the cable (default: %(default)s)")
    parser.add_argument("--earthing-resistance", type=float, default=0.0, help="resistance between the star point of T1 and earth in Ohm (default: %(default)s, earthed solidly)")
    parser.add_argument("--no-sweep", action="store_true", help="skip the rows against the zero-sequence impedance of the cable")
    args = parser.parse_args()
    return analyse(args.bus, args.cable_zero_sequence_ratio, args.earthing_resistance, sweep=not args.no_sweep)


if __name__ == "__main__":
    run_cli(main)
