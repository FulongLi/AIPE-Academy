"""Lab - Voltage stability: the curve of voltage against delivered power, and the largest power a feeder can deliver.

Purpose
    Take bus 3 of the course network (labs/power-systems/network_design.py) as a fault study sees it: a source of
    1.0 pu behind the impedance of the grid, T1 and cable A in series. A load at the bus draws constant power at a
    given power factor. The lab solves the two-bus relation, a quadratic in the square of the voltage, for its two
    solutions, finds the nose of the curve where they meet (the largest power and its voltage) and relates it to the
    short-circuit power of the bus. It finds the power at which the limits of the design bind before the nose: the
    voltage band, the rated current of T1 and the current rating of the cable. It repeats the limit for eight power
    factors, and it checks itself against the power flow of labs/power-systems/ps_network.py.

Inputs (SI units)
    --power          active power of the load at bus 3 in W (default: the load of the design)
    --power-factor   power factor that the feeder sees at bus 3 (default: that of the load of the design)
    --leading        the power factor is leading: the bus sends reactive power into the feeder (default: lagging)
    --compensation   share of the reactive power of the load that a capacitor bank or a converter supplies at the
                     bus, 0 to 2 (default: 0, the design; 1 leaves unity power factor). A variation, said to be one

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value and none describes a
    real site. The voltage band of 5 % is the design's own and no standard's. Balanced three-phase steady state, one
    phase of the star equivalent, per unit on 100 kVA and 400 V. The source stands at 1.0 pu. The converter at bus 4
    and cable B are left out: the path is the one of a three-phase fault at bus 3. The load draws constant power at
    constant power factor whatever its voltage; the reactive support follows the load, so the power factor that the
    feeder sees stays the same along the curve.

Outputs (JSON)
    source            impedance of the path, its magnitude and angle, the short-circuit power of bus 3
    load              the power drawn and the power factor that the feeder sees
    operating_point   the two voltages that deliver the power, the current of each, the angle of the upper one
    limit             the nose: largest power, its voltage and current, its share of the short-circuit power,
                      its multiple of the load
    binding           the power at which the voltage band, the rated current of T1 and the rating of the cable bind
    reactive_source   a variation: the same magnitude of impedance as a pure reactance, unity power factor
    against_power_factor   the rows of the interactive figure: the nose for each power factor
    power_flow        the same limit for the path of the power flow (bus 1 held, no grid reactance), the largest
                      load that ps_network.solve accepts, and one voltage of both

Validation performed by the script
    Each of the two voltages, put back into the circuit, gives 1.0 pu at the source. A little below the limit the
    relation has two solutions, a little above it none. At the nose the impedance of the load has the magnitude of
    the impedance of the source. For the path of the power flow the upper voltage equals the voltage of bus 3 that
    ps_network.solve finds, and the solver stops within 0.2 % of the limit. The lab raises an error otherwise.

Limits
    Two buses in steady state: no dynamics of the load, no tap changer in action, no voltage dependence of the load
    or of a capacitor bank, no limit of a source of reactive power. The curve says where a solution exists, not how
    fast a voltage collapses. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_voltage_stability.py
    python labs/power-systems/ps_voltage_stability.py --compensation 1
    python labs/power-systems/ps_voltage_stability.py --power 220e3
"""
from __future__ import annotations

import argparse
import cmath
import math

import network_design as nd
from ps_network import Case, cq, finite, header, q, require, run_cli, solve

MODEL = "aipe-academy-ps-voltage-stability-1"
POWER_FACTORS = (0.80, 0.85, 0.90, 0.95, 0.98, 1.00, -0.98, -0.95)   # the steps of the interactive figure; negative: leading
ASSUMED = list(nd.ASSUMED)
LIMITATIONS = [
    "Two buses in balanced steady state: a source of 1.0 pu behind the impedance of the grid, T1 and cable A; the converter at bus 4 and cable B are left out.",
    "Constant-power load at constant power factor; no dynamics, no tap changer in action, no limit of a source of reactive power.",
    "A model result, not a measurement.",
]


def angle(power_factor: float) -> float:
    """Phase angle of the load in rad from a signed power factor: positive lagging, negative leading."""
    return math.copysign(math.acos(abs(power_factor)), power_factor)


def demand(p: float, phi: float) -> complex:
    """p + jq in per unit of a load of active power p at the phase angle phi."""
    return complex(p, p * math.tan(phi))


def voltages(z: complex, s: complex) -> tuple[float, ...]:
    """The voltage magnitudes at the load, per unit, that deliver s behind z from a source of 1.0 pu: the upper and
    the lower solution, one value at the nose, none beyond it."""
    along = z.real * s.real + z.imag * s.imag
    root = (1.0 - 2.0 * along) ** 2 - 4.0 * abs(z) ** 2 * abs(s) ** 2
    if root < 0.0:
        return ()
    upper = math.sqrt(((1.0 - 2.0 * along) + math.sqrt(root)) / 2.0)
    lower = math.sqrt(((1.0 - 2.0 * along) - math.sqrt(root)) / 2.0)
    return (upper, lower) if root > 0.0 else (upper,)


def nose(z: complex, phi: float) -> dict:
    """The largest power behind z at the phase angle phi, per unit: active and apparent power, voltage and current."""
    between = cmath.phase(z) - phi
    apparent = 1.0 / (2.0 * abs(z) * (1.0 + math.cos(between)))
    voltage = 1.0 / (2.0 * math.cos(between / 2.0))
    return {"p": apparent * math.cos(phi), "s": apparent, "v": voltage, "i": apparent / voltage}


def curve(z: complex, phi: float, points: int = 60) -> list[tuple[float, float]]:
    """The curve as (active power, voltage) in per unit: along the upper solutions to the nose and back along the lower."""
    top = nose(z, phi)
    # Evenly spaced in the angle of a half circle, so that the points crowd where the curve turns.
    powers = [top["p"] * math.sin(0.5 * math.pi * k / points) for k in range(points)]
    upper = [(p, voltages(z, demand(p, phi))[0]) for p in powers]
    lower = [(p, voltages(z, demand(p, phi))[-1] if p > 0.0 else 0.0) for p in powers]
    return upper + [(top["p"], top["v"])] + lower[::-1]


def impedance_load(z: complex, ratio: float, phi: float) -> tuple[float, float]:
    """(active power, voltage) in per unit of a load of constant impedance, `ratio` times the magnitude of z, at phi."""
    load = ratio * abs(z) * cmath.exp(1j * phi)
    voltage = abs(load / (z + load))
    return voltage ** 2 / abs(load) * math.cos(phi), voltage


def power_where(z: complex, phi: float, reached, top: float) -> float:
    """The active power in per unit, on the upper solutions, at which `reached(power, voltage)` first holds; `top` if never."""
    if not reached(top, voltages(z, demand(top * (1.0 - 1e-12), phi))[0]):
        return top
    low, high = 0.0, top * (1.0 - 1e-12)
    for _ in range(80):
        middle = (low + high) / 2.0
        low, high = (low, middle) if reached(middle, voltages(z, demand(middle, phi))[0]) else (middle, high)
    return (low + high) / 2.0


def row(z: complex, power_factor: float) -> dict:
    """The nose for one signed power factor, as a row of the interactive figure."""
    phi = angle(power_factor)
    top = nose(z, phi)
    return {"power_factor": q(abs(power_factor), "1"), "sense": "unity" if abs(power_factor) == 1.0 else "lagging" if power_factor > 0.0 else "leading",
            "signed_power_factor": q(power_factor, "1"), "angle": q(math.degrees(phi), "deg"),
            "limit": q(top["p"] * nd.S_BASE, "W"), "apparent": q(top["s"] * nd.S_BASE, "VA"), "voltage": q(top["v"], "pu"),
            "share_of_short_circuit_power": q(top["s"] * abs(z), "1")}


def largest_solved() -> float:
    """The largest load at bus 3 in W, at the power factor of the design and without the converter, that the power flow solves."""
    def solves(power: float) -> bool:
        try:
            solve(Case(load_power=power, converter_power=0.0))
        except ValueError:
            return False
        return True

    low, high = nd.LOAD_POWER, 2.0 * nd.fault_level(3)
    require(solves(low) and not solves(high), "validation failed: the power flow does not stop between the load and the short-circuit power")
    for _ in range(40):
        middle = (low + high) / 2.0
        low, high = (middle, high) if solves(middle) else (low, middle)
    return low


def analyse(power: float = nd.LOAD_POWER, power_factor: float = nd.LOAD_POWER_FACTOR, leading: bool = False, compensation: float = 0.0) -> dict:
    finite("the power of the load", power, positive=True)
    finite("the power factor", power_factor, least=0.5, most=1.0)
    finite("the compensation", compensation, least=0.0, most=2.0)
    z = nd.thevenin(3)
    amp, short_circuit = nd.i_base(nd.V_BASE_LV), nd.fault_level(3)
    # What the feeder sees: the reactive power of the load less what is supplied at the bus.
    phi = math.atan(math.tan(angle(-power_factor if leading else power_factor)) * (1.0 - compensation))
    s = demand(power / nd.S_BASE, phi)
    top = nose(z, phi)
    found = voltages(z, s)
    require(len(found) == 2, f"this feeder cannot deliver that power: its limit at this power factor is {top['p'] * nd.S_BASE / 1e3:.1f} kW")
    upper, lower = found
    for voltage in found:
        current = (s / voltage).conjugate()
        require(abs(abs(voltage + z * current) - 1.0) < 1e-9, "validation failed: a solution does not give 1.0 pu at the source")
    require(len(voltages(z, demand(top["p"] * (1.0 - 1e-9), phi))) == 2 and not voltages(z, demand(top["p"] * (1.0 + 1e-9), phi)),
            "validation failed: the nose is not where the two solutions meet")
    matched = impedance_load(z, 1.0, phi)
    require(abs(matched[0] - top["p"]) < 1e-12 and abs(matched[1] - top["v"]) < 1e-12,
            "validation failed: at the nose the load does not have the magnitude of the source impedance")

    band_edge = 1.0 - nd.VOLTAGE_BAND
    t1_current, cable_current = nd.T1_RATING / nd.S_BASE, nd.CABLE_AMPACITY / amp
    binding = {}
    for name, reached, limit in (("voltage_band", lambda p, v: v <= band_edge, q(band_edge, "pu")),
                                 ("transformer_current", lambda p, v: abs(demand(p, phi)) / v >= t1_current, q(t1_current * amp, "A")),
                                 ("cable_current", lambda p, v: abs(demand(p, phi)) / v >= cable_current, q(cable_current * amp, "A"))):
        at = power_where(z, phi, reached, top["p"])
        voltage = voltages(z, demand(at, phi))[0]
        binding[name] = {"limit": limit, "power": q(at * nd.S_BASE, "W"), "voltage": q(voltage, "pu"),
                         "current": q(abs(demand(at, phi)) / voltage * amp, "A"), "before_the_nose": at < top["p"] * (1.0 - 1e-9)}
    order = sorted(binding, key=lambda name: binding[name]["power"]["value"])

    reactance = complex(0.0, abs(z))
    half = nose(reactance, 0.0)

    path = z - nd.grid_impedance()
    path_top = nose(path, angle(nd.LOAD_POWER_FACTOR))
    solved = largest_solved()
    flow = solve(Case(converter_power=0.0))
    mine = voltages(path, nd.load())[0]
    require(abs(abs(flow["voltage"][3]) - mine) < 1e-9, "validation failed: the power flow finds another voltage at bus 3")
    require(0.0 <= 1.0 - solved / (path_top["p"] * nd.S_BASE) < 2e-3, "validation failed: the power flow does not stop at the limit")

    return {
        **header(MODEL, "analytical-example", ASSUMED, LIMITATIONS),
        "inputs": {"power": q(power, "W"), "power_factor": q(power_factor, "1"), "leading": leading, "compensation": q(compensation, "1"),
                   "varied_from_the_design": compensation != 0.0},
        "source": {"bus": 3, "voltage": q(1.0, "pu"), "impedance": cq(z, "pu"), "r": q(z.real, "pu"), "x": q(z.imag, "pu"), "magnitude": q(abs(z), "pu"),
                   "angle": q(math.degrees(cmath.phase(z)), "deg"), "short_circuit_power": q(short_circuit, "VA")},
        "load": {"p": q(s.real, "pu"), "q": q(s.imag, "pu"), "power": q(power, "W"), "reactive_power": q(s.imag * nd.S_BASE, "var"),
                 "power_factor_seen": q(math.cos(phi), "1"), "angle": q(math.degrees(phi), "deg"),
                 "sense": "unity" if phi == 0.0 else "lagging" if phi > 0.0 else "leading"},
        "operating_point": {"upper": q(upper, "pu"), "lower": q(lower, "pu"),
                            "current_upper": q(abs(s) / upper * amp, "A"), "current_lower": q(abs(s) / lower * amp, "A"),
                            "angle_upper": q(math.degrees(cmath.phase(1.0 / (1.0 + z * s.conjugate() / upper ** 2))), "deg"),
                            "within_band": abs(upper - 1.0) <= nd.VOLTAGE_BAND},
        "limit": {"power": q(top["p"] * nd.S_BASE, "W"), "apparent": q(top["s"] * nd.S_BASE, "VA"), "voltage": q(top["v"], "pu"),
                  "current": q(top["i"] * amp, "A"), "share_of_short_circuit_power": q(top["s"] * abs(z), "1"),
                  "times_the_load": q(top["p"] * nd.S_BASE / power, "1"), "angle_between": q(math.degrees(cmath.phase(z) - phi), "deg")},
        "binding": {**binding, "order": order, "band": q(nd.VOLTAGE_BAND, "pu")},
        "reactive_source": {"note": "a variation, not a parameter of the design: the same magnitude of impedance as a pure reactance, load at unity power factor",
                            "x": q(abs(z), "pu"), "limit": q(half["p"] * nd.S_BASE, "W"), "voltage": q(half["v"], "pu"),
                            "share_of_short_circuit_power": q(half["s"] * abs(z), "1")},
        "against_power_factor": [row(z, step) for step in POWER_FACTORS],
        "power_flow": {"note": "the power flow holds bus 1 at 1.0 pu, so its path is T1 and cable A without the reactance of the grid; converter off",
                       "impedance": cq(path, "pu"), "limit": q(path_top["p"] * nd.S_BASE, "W"), "limit_voltage": q(path_top["v"], "pu"),
                       "largest_solved": q(solved, "W"), "gap": q(1.0 - solved / (path_top["p"] * nd.S_BASE), "1"),
                       "voltage_at_design_load": q(mine, "pu"), "solver_voltage_at_design_load": q(abs(flow["voltage"][3]), "pu")},
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--power", type=float, default=nd.LOAD_POWER, help="load at bus 3 in W (default: %(default)s)")
    parser.add_argument("--power-factor", type=float, default=nd.LOAD_POWER_FACTOR, help="power factor of the load (default: %(default)s)")
    parser.add_argument("--leading", action="store_true", help="the power factor is leading (default: lagging)")
    parser.add_argument("--compensation", type=float, default=0.0, help="share of the load's reactive power supplied at the bus; a variation (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.power, args.power_factor, args.leading, args.compensation)


if __name__ == "__main__":
    run_cli(main)
