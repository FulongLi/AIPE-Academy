"""Lab - Three-phase faults in the course network: one source behind one impedance, and the current it gives.

Purpose
    Reduce the course network of labs/power-systems/network_design.py, seen from a three-phase fault, to one source
    behind one impedance, and compute from it the fault current and the short-circuit power at buses 2, 3 and 4. Add
    what the generator set gives through its subtransient reactance and what the converter gives at its current
    limit. Describe the fault current over time: the symmetrical current and the decaying offset, with the time
    constant of the path and the peak of the first half cycle. Move the fault along cable A and give the fault
    current and the voltage that remains at bus 2.

Inputs (SI units)
    --place              place of a fault on cable A in m from bus 2, 0 to the length of the cable (default: its far
                         end, bus 3). The places between the buses are a variation: the design holds faults at buses.
    --grid-fault-level   three-phase short-circuit power of the grid behind bus 1 in VA (default: the design's 20e6);
                         another value is a variation
    --generator          count the generator set as running: a second source behind its subtransient reactance at
                         bus 2 (default: off, as in the base case of the design)
    --no-sweep           skip the rows of the places along cable A

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value and none describes a
    real site. A bolted, balanced three-phase fault: one phase of the star equivalent, positive sequence, per unit on
    the common base. Before the fault every bus is at nominal voltage (1 pu) and the load is neglected, so every source
    is 1 pu behind its impedance. The grid is a source behind a pure reactance. The generator set is 1 pu behind its
    subtransient reactance in the first cycles. The converter is a current source at its assumed limit of 1.2 times
    its rated current, whatever the voltage: no standard's and no grid code's number. Currents are RMS and
    symmetrical unless they are called peak.

Outputs (JSON)
    buses            for buses 2, 3 and 4: impedance seen from the fault, fault current, short-circuit power, ratio of
                     reactance to resistance, time constant of the offset, peak of the first half cycle
    at_bus_2         what the grid, the generator set and the converter each give into a fault at bus 2, their sum,
                     and the three levels of the generator's own current (subtransient, transient, synchronous)
    at_place         the fault at --place on cable A: current, and the voltage that remains at bus 2
    waveform         the fault current at bus 2 and at bus 3 over the first cycles, largest offset: samples
    along_cable_a    the rows of the interactive figure

Validation performed by the script
    At the design's fault level and with the generator set off, the impedances, currents and short-circuit powers
    equal network_design.thevenin, fault_current and fault_level. The short-circuit power is computed twice, as
    sqrt(3) V I and as the base power over the per-unit impedance. The waveform starts at zero, and its offset has
    fallen to 1/e after one time constant. The voltage at bus 2 is computed twice, by the divider and as the fault
    current times the impedance of the cable up to the fault. The peak at the instant of the largest offset is within
    4 % of the largest peak over all instants. The lab raises an error if one of these fails.

Limits
    The first cycles of a balanced fault in a small radial network. The decay of the generator's own current from the
    subtransient to the transient and the synchronous level needs time constants the design does not hold: the lab
    gives the three levels and no curve between them. No arc resistance, no motor contribution, no unbalanced fault,
    no behaviour of the converter's control. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_faults.py
    python labs/power-systems/ps_faults.py --generator
    python labs/power-systems/ps_faults.py --place 200 --no-sweep
"""
from __future__ import annotations

import argparse
import math

import network_design as nd
from ps_network import cq, finite, header, q, require, run_cli

MODEL = "aipe-academy-ps-faults-1"
PLACES = tuple(50.0 * k for k in range(9))   # m from bus 2 along cable A: the steps of the interactive figure
ASSUMED = list(nd.ASSUMED) + [
    "Before the fault every bus is at nominal voltage and the load is neglected: each source is 1 pu behind its impedance.",
    "The converter feeds a fault with its assumed limit of 1.2 times rated current, whatever the voltage.",
]
LIMITATIONS = [
    "A bolted, balanced three-phase fault, positive sequence, RMS symmetrical current; no arc resistance and no motor contribution.",
    "The generator's own current is given at three levels (subtransient, transient, synchronous); the design holds no time constants for the decay between them.",
    "A model result, not a measurement.",
]


def parallel(a: complex, b: complex) -> complex:
    return a * b / (a + b)


def omega() -> float:
    return 2.0 * math.pi * nd.FREQUENCY


def seen_from_bus_2(grid_fault_level: float = nd.GRID_FAULT_LEVEL, generator: bool = False) -> complex:
    """Impedance in per unit seen from bus 2: the grid and T1 in series, beside them the generator set if it runs."""
    z = complex(0.0, nd.S_BASE / grid_fault_level) + nd.transformer_impedance()
    return parallel(z, complex(0.0, nd.generator_reactance(nd.G_XD_SUBTRANSIENT))) if generator else z


def seen_from(bus: int, grid_fault_level: float = nd.GRID_FAULT_LEVEL, generator: bool = False) -> complex:
    """Impedance in per unit seen from a fault at bus 2, 3 or 4."""
    cable = {2: 0j, 3: nd.cable_impedance(nd.CABLE_A_LENGTH), 4: nd.cable_impedance(nd.CABLE_B_LENGTH)}[bus]
    return seen_from_bus_2(grid_fault_level, generator) + cable


def offset_current(z: complex, start: float, t: float) -> tuple[float, float]:
    """The fault current behind an impedance z at the time t in s, in per unit of the peak of the symmetrical current:
    (symmetrical part, offset). `start` is the angle in rad of the symmetrical current at the instant of the fault,
    counted from its rising zero: the offset begins at minus the sine of it."""
    tau = z.imag / (omega() * z.real)
    return math.sin(omega() * t + start), -math.sin(start) * math.exp(-t / tau)


def first_peak(z: complex, start: float = -math.pi / 2.0, samples: int = 4000) -> float:
    """Largest instantaneous current in the first cycle, in per unit of the peak of the symmetrical current."""
    period = 1.0 / nd.FREQUENCY
    return max(abs(sum(offset_current(z, start, period * k / samples))) for k in range(samples + 1))


def fault(z: complex) -> dict:
    """What one source of 1 pu behind the impedance z gives into a fault at 400 V."""
    amp = nd.i_base(nd.V_BASE_LV)
    current = amp / abs(z)
    factor = first_peak(z)
    return {
        "impedance": cq(z, "pu"), "r": q(z.real, "pu"), "x": q(z.imag, "pu"), "magnitude": q(abs(z), "pu"),
        "current_pu": q(1.0 / abs(z), "pu"), "current": q(current, "A"),
        "short_circuit_power": q(math.sqrt(3.0) * nd.V_BASE_LV * current, "VA"),
        "x_over_r": q(z.imag / z.real, "1"),
        "time_constant": q(z.imag / (omega() * z.real), "s"),
        "symmetrical_peak": q(math.sqrt(2.0) * current, "A"),
        "peak_factor": q(factor, "1"),
        "first_peak": q(factor * math.sqrt(2.0) * current, "A"),
        "peak_factor_any_instant": q(max(first_peak(z, -math.pi * k / 90.0, 1000) for k in range(91)), "1"),
    }


def at_place(distance: float, grid_fault_level: float = nd.GRID_FAULT_LEVEL, generator: bool = False) -> dict:
    """A fault on cable A at a distance in m from bus 2: the current, and the voltage that remains at bus 2."""
    behind, cable = seen_from_bus_2(grid_fault_level, generator), nd.cable_impedance(distance) if distance else 0j
    z = behind + cable
    amp = nd.i_base(nd.V_BASE_LV)
    return {
        "distance": q(distance, "m"), "r": q(z.real, "pu"), "x": q(z.imag, "pu"), "magnitude": q(abs(z), "pu"),
        "cable_magnitude": q(abs(cable), "pu"),
        "current": q(amp / abs(z), "A"), "short_circuit_power": q(nd.S_BASE / abs(z), "VA"),
        "voltage_bus_2": q(abs(cable) / abs(z), "pu"),
        "voltage_bus_2_by_current": q(abs(cable) * (1.0 / abs(z)), "pu"),
        "x_over_r": q(z.imag / z.real, "1"),
    }


def waveform(z: complex, cycles: float = 3.0, samples: int = 240) -> dict:
    """Samples of the fault current at the instant of the largest offset, in per unit of the peak of the symmetrical current."""
    period = 1.0 / nd.FREQUENCY
    times = [cycles * period * k / samples for k in range(samples + 1)]
    parts = [offset_current(z, -math.pi / 2.0, t) for t in times]
    return {"unit_of_time": "s", "unit_of_current": "peak of the symmetrical current",
            "time": times, "symmetrical": [a for a, _ in parts], "offset": [b for _, b in parts], "total": [a + b for a, b in parts]}


def analyse(place: float = nd.CABLE_A_LENGTH, grid_fault_level: float = nd.GRID_FAULT_LEVEL, generator: bool = False, sweep: bool = True) -> dict:
    finite("the place of the fault", place, least=0.0, most=nd.CABLE_A_LENGTH)
    finite("the fault level of the grid", grid_fault_level, positive=True)
    require(grid_fault_level >= nd.T1_RATING, "the fault level of the grid must be at least the rating of T1 (100 kVA)")
    amp = nd.i_base(nd.V_BASE_LV)
    buses = {str(bus): fault(seen_from(bus, grid_fault_level, generator)) for bus in (2, 3, 4)}

    # ---- a fault at bus 2: each source by itself
    grid = fault(seen_from_bus_2(grid_fault_level))
    x_sub, x_tr, x_syn = (nd.generator_reactance(x) for x in (nd.G_XD_SUBTRANSIENT, nd.G_XD_TRANSIENT, nd.G_XD))
    grid_phasor, set_phasor = 1.0 / seen_from_bus_2(grid_fault_level), 1.0 / complex(0.0, x_sub)
    converter = nd.CONVERTER_CURRENT_LIMIT * nd.converter_rated_current()
    at_bus_2 = {
        "grid": {"current": grid["current"], "short_circuit_power": grid["short_circuit_power"]},
        "generator": {"reactance": q(x_sub, "pu"), "voltage_behind": q(1.0, "pu"), "current_pu": q(1.0 / x_sub, "pu"),
                      "current": q(amp / x_sub, "A"), "short_circuit_power": q(nd.S_BASE / x_sub, "VA"),
                      "levels": {"subtransient": {"reactance": q(x_sub, "pu"), "current": q(amp / x_sub, "A")},
                                 "transient": {"reactance": q(x_tr, "pu"), "current": q(amp / x_tr, "A")},
                                 "synchronous": {"reactance": q(x_syn, "pu"), "current": q(amp / x_syn, "A")}},
                      "rated_current": q(nd.G_RATING / (math.sqrt(3.0) * nd.V_BASE_LV), "A"),
                      "times_rated_current": q((amp / x_sub) / (nd.G_RATING / (math.sqrt(3.0) * nd.V_BASE_LV)), "1")},
        "converter": {"rated_current": q(nd.converter_rated_current(), "A"), "limit": q(nd.CONVERTER_CURRENT_LIMIT, "pu"),
                      "current": q(converter, "A"), "limit_is": "assumed; no standard's and no grid code's number"},
        "grid_and_generator": {"current": q(abs(grid_phasor + set_phasor) * amp, "A"),
                               "short_circuit_power": q(abs(grid_phasor + set_phasor) * nd.S_BASE, "VA")},
        "sum_of_magnitudes": q(v(grid["current"]) + amp / x_sub + converter, "A"),
        "generator_share_of_sum": q((amp / x_sub) / (v(grid["current"]) + amp / x_sub + converter), "1"),
        "converter_share_of_sum": q(converter / (v(grid["current"]) + amp / x_sub + converter), "1"),
    }

    result = {
        **header(MODEL, "analytical-example", ASSUMED, LIMITATIONS),
        "inputs": {"place": q(place, "m"), "grid_fault_level": q(grid_fault_level, "VA"), "generator_on": generator,
                   "voltage_before_fault": q(1.0, "pu"), "frequency": q(nd.FREQUENCY, "Hz")},
        "base": {"power": q(nd.S_BASE, "VA"), "voltage": q(nd.V_BASE_LV, "V"), "current": q(amp, "A")},
        "parts": {"grid": cq(complex(0.0, nd.S_BASE / grid_fault_level), "pu"), "transformer": cq(nd.transformer_impedance(), "pu"),
                  "cable_a": cq(nd.cable_impedance(nd.CABLE_A_LENGTH), "pu"), "cable_b": cq(nd.cable_impedance(nd.CABLE_B_LENGTH), "pu")},
        "buses": buses,
        "at_bus_2": at_bus_2,
        "at_place": at_place(place, grid_fault_level, generator),
        "waveform": {"2": waveform(seen_from(2, grid_fault_level, generator)), "3": waveform(seen_from(3, grid_fault_level, generator))},
    }
    if sweep:
        result["along_cable_a"] = [at_place(distance, grid_fault_level, generator) for distance in PLACES]

    # ---- validation
    wave = result["waveform"]["2"]
    tau = v(buses["2"]["time_constant"])
    checks = {
        "power_two_ways": all(math.isclose(v(row["short_circuit_power"]), nd.S_BASE / v(row["magnitude"]), rel_tol=1e-12) for row in buses.values()),
        "waveform_starts_at_zero": abs(wave["total"][0]) < 1e-12 and math.isclose(wave["offset"][0], 1.0, rel_tol=1e-12),
        "offset_falls_to_1_over_e": math.isclose(offset_current(seen_from(2, grid_fault_level, generator), -math.pi / 2.0, tau)[1], math.exp(-1.0), rel_tol=1e-12),
        "voltage_two_ways": math.isclose(v(result["at_place"]["voltage_bus_2"]), v(result["at_place"]["voltage_bus_2_by_current"]), rel_tol=1e-12, abs_tol=1e-15),
        "largest_offset_is_nearly_the_worst_instant": all(v(row["peak_factor"]) - 1e-4 <= v(row["peak_factor_any_instant"]) <= 1.04 * v(row["peak_factor"]) for row in buses.values()),
        "levels_fall": x_sub < x_tr < x_syn,
    }
    if grid_fault_level == nd.GRID_FAULT_LEVEL and not generator:
        checks["equal_design"] = all(abs(complex(v(buses[str(bus)]["r"]), v(buses[str(bus)]["x"])) - nd.thevenin(bus)) < 1e-12
                                     and math.isclose(v(buses[str(bus)]["current"]), nd.fault_current(bus), rel_tol=1e-12)
                                     and math.isclose(v(buses[str(bus)]["short_circuit_power"]), nd.fault_level(bus), rel_tol=1e-12) for bus in (2, 3, 4))
        if sweep:
            rows = result["along_cable_a"]
            checks["ends_of_cable_are_the_buses"] = (math.isclose(v(rows[0]["current"]), nd.fault_current(2), rel_tol=1e-12)
                                                     and math.isclose(v(rows[-1]["current"]), nd.fault_current(3), rel_tol=1e-12)
                                                     and v(rows[0]["voltage_bus_2"]) == 0.0)
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")
    result["checks"] = checks
    return result


def v(quantity: dict) -> float:
    return quantity["value"]


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--place", type=float, default=nd.CABLE_A_LENGTH, help="place of the fault on cable A in m from bus 2 (default: %(default)s)")
    parser.add_argument("--grid-fault-level", type=float, default=nd.GRID_FAULT_LEVEL, help="fault level of the grid in VA (default: %(default)s)")
    parser.add_argument("--generator", action="store_true", help="the generator set runs: a second source at bus 2")
    parser.add_argument("--no-sweep", action="store_true", help="skip the rows of the places along cable A")
    args = parser.parse_args()
    return analyse(args.place, args.grid_fault_level, args.generator, sweep=not args.no_sweep)


if __name__ == "__main__":
    run_cli(main)
