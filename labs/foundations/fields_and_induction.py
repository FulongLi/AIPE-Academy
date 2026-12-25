"""Lab - Electric and magnetic fields, flux and induction: from a voltage across a coil to the flux in its core.

Purpose
    The voltage across a coil is the rate of change of the flux it links. The script follows one
    inductor from its terminals into its core: volt-seconds become flux linkage, flux linkage
    divided by the turns is flux, flux divided by the cross-section is flux density, and the
    current times the turns divided by the path length is the magnetic field strength. It also
    gives the electric field between two plates and the voltage of a second winding on the core.

Inputs (SI units)
    --inductance       L in H (default 150e-6)
    --voltage          voltage across the winding, +V then -V, in V (default 12)
    --half-period      time each voltage is applied, in s (default 5e-6)
    --current          average current of the winding in A (default 2.5)
    --turns            turns of the winding (default 20; assumed)
    --area             cross-section of the core in m^2 (default 50e-6; assumed)
    --path-length      length of the closed path through the core in m (default 0.1; assumed)
    --plate-voltage    voltage between two plates in V (default 800)
    --thickness        distance between the plates in m (default 10e-6; assumed)
    --strength         field the dielectric withstands in V/m (default 300e6; assumed)
    --secondary-turns  turns of a second winding on the same core (default 10)

Assumptions
    A ring core without an air gap, of a linear material that does not saturate, with the same
    flux in every turn. Its permeability is not an input: the script chooses it so that the ring
    has the inductance asked for, L = N^2 mu A / l. The field between the plates is uniform. The
    core, the dielectric and all their figures are assumed and describe no product.

Outputs (JSON)
    electric_field   field between the plates and the least thickness the dielectric allows
    flux_linkage     volt-seconds of each half period and the curve of the flux linkage
    core             permeability, field strength, flux density, flux and flux linkage at the average
                     current, and their swings over a half period; the same field strength in air
    energy           (1/2) L i^2 and the energy of the field in the core, (1/2) B H times the volume
    two_windings     volts per turn and the voltage of a second winding for several numbers of turns

Validation performed by the script
    The flux linkage found by stepping the voltage over a half period equals L times the change
    of the current, and equals the turns times the change of the flux computed from the field in
    the core. The energy (1/2) L i^2 equals the energy of the field in the core.

Limits
    A calculation on an ideal linear core, not a measurement. No air gap, no saturation, no
    leakage, no loss: the next lesson adds the gap and saturation.

Reproduce
    python labs/foundations/fields_and_induction.py
    python labs/foundations/fields_and_induction.py --turns 40
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402

MODEL = "aipe-academy-fields-and-induction-1"
MU_0 = 4e-7 * math.pi  # permeability of free space in H/m
STEPS = 2000
SECONDARY_TURNS = (5, 10, 15, 20, 30, 40, 60)


def whole(name: str, value: float) -> int:
    if fc.positive(name, value) != int(value):
        raise ValueError(f"{name} must be a whole number, got {value!r}")
    return int(value)


def step_half_period(v: float, l: float, start: float, duration: float) -> tuple[float, float]:
    """Volt-seconds and current at the end of a time with a constant voltage, by stepping v = L di/dt."""
    dt, area, current = duration / STEPS, 0.0, start
    for _ in range(STEPS):
        area += v * dt
        current += v / l * dt
    return area, current


def analyse(l: float = 150e-6, v: float = 12.0, half_period: float = 5e-6, i_avg: float = 2.5, turns: float = 20,
            area: float = 50e-6, path: float = 0.1, plate_voltage: float = 800.0, thickness: float = 10e-6,
            strength: float = 300e6, secondary: float = 10) -> dict:
    for name, value in (("inductance", l), ("voltage", v), ("half-period", half_period), ("current", i_avg), ("area", area),
                        ("path-length", path), ("plate-voltage", plate_voltage), ("thickness", thickness), ("strength", strength)):
        fc.positive(name, value)
    n1, n2 = whole("turns", turns), whole("secondary-turns", secondary)
    mu = l * path / (n1 * n1 * area)  # the permeability with which the ring has the inductance asked for
    if mu < MU_0:
        raise ValueError("the ring would need a permeability below that of air: use fewer turns, a smaller cross-section or a longer path")
    ripple = v * half_period / l
    if ripple >= 2.0 * i_avg:
        raise ValueError("the current would reach zero within the half period: raise the current or the inductance")
    low = i_avg - 0.5 * ripple

    def field(i: float) -> float:
        return n1 * i / path

    def flux(i: float) -> float:
        return mu * field(i) * area

    volt_seconds, high = step_half_period(v, l, low, half_period)
    linkage_swing = n1 * (flux(high) - flux(low))
    if abs(volt_seconds - l * (high - low)) > 1e-9 * volt_seconds or abs(volt_seconds - linkage_swing) > 1e-9 * volt_seconds:
        raise ValueError("internal check failed: the stepped volt-seconds disagree with L times the change of current or with the flux in the core")
    volume = area * path
    stored, in_field = 0.5 * l * i_avg * i_avg, 0.5 * mu * field(i_avg) * field(i_avg) * volume
    if abs(stored - in_field) > 1e-9 * stored:
        raise ValueError("internal check failed: the energy of the field in the core is not (1/2) L i^2")
    samples = 20
    curve = []
    for k in range(2 * samples + 1):
        t = half_period * k / samples
        rise = v * t if k <= samples else v * (2.0 * half_period - t)
        curve.append({"time": fc.q(t, "s"), "voltage": fc.q(v if k < samples else -v, "V"), "flux_linkage_change": fc.q(rise, "V s"),
                      "flux_linkage": fc.q(l * low + rise, "V s"), "current": fc.q(low + rise / l, "A")})
    e_field = plate_voltage / thickness
    turns_list = sorted(set(SECONDARY_TURNS) | {n2})
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"inductance": fc.q(l, "H"), "voltage": fc.q(v, "V"), "half_period": fc.q(half_period, "s"), "period": fc.q(2 * half_period, "s"),
                   "current": fc.q(i_avg, "A"), "turns": fc.q(n1, "1"), "area": fc.q(area, "m^2"), "path_length": fc.q(path, "m"),
                   "plate_voltage": fc.q(plate_voltage, "V"), "thickness": fc.q(thickness, "m"), "strength": fc.q(strength, "V/m"),
                   "secondary_turns": fc.q(n2, "1")},
        "electric_field": {
            "field": fc.q(e_field, "V/m"), "share_of_the_strength": fc.q(e_field / strength, "1"),
            "least_thickness": fc.q(plate_voltage / strength, "m"), "withstands": e_field < strength,
        },
        "flux_linkage": {
            "positive_volt_seconds": fc.q(volt_seconds, "V s"), "negative_volt_seconds": fc.q(-volt_seconds, "V s"),
            "swing": fc.q(volt_seconds, "V s"), "at_the_average_current": fc.q(l * i_avg, "V s"),
            "lowest": fc.q(l * low, "V s"), "highest": fc.q(l * high, "V s"), "curve": curve,
        },
        "core": {
            "permeability_of_free_space": fc.q(MU_0, "H/m"), "permeability": fc.q(mu, "H/m"), "relative_permeability": fc.q(mu / MU_0, "1"),
            "volume": fc.q(volume, "m^3"),
            "at_the_average_current": {"field_strength": fc.q(field(i_avg), "A/m"), "flux_density": fc.q(mu * field(i_avg), "T"),
                                       "flux": fc.q(flux(i_avg), "Wb"), "flux_linkage": fc.q(n1 * flux(i_avg), "V s"),
                                       "flux_density_in_air": fc.q(MU_0 * field(i_avg), "T")},
            "swing": {"current": fc.q(ripple, "A"), "lowest_current": fc.q(low, "A"), "highest_current": fc.q(high, "A"),
                      "field_strength": fc.q(field(ripple), "A/m"), "flux": fc.q(volt_seconds / n1, "Wb"),
                      "flux_density": fc.q(volt_seconds / (n1 * area), "T")},
        },
        "energy": {"from_the_inductance": fc.q(stored, "J"), "in_the_field_of_the_core": fc.q(in_field, "J"),
                   "density_in_the_core": fc.q(in_field / volume, "J/m^3")},
        "two_windings": {
            "primary_turns": fc.q(n1, "1"), "primary_voltage": fc.q(v, "V"), "volts_per_turn": fc.q(v / n1, "V"),
            "flux_swing": fc.q(volt_seconds / n1, "Wb"),
            "secondary": {"turns": fc.q(n2, "1"), "turns_ratio": fc.q(n2 / n1, "1"), "voltage": fc.q(v * n2 / n1, "V")},
            "against_secondary_turns": [{"turns": fc.q(n, "1"), "turns_ratio": fc.q(n / n1, "1"), "voltage": fc.q(v * n / n1, "V")}
                                        for n in turns_list],
            "note": "The same change of flux passes through every turn of both windings; the voltages have no average, "
                    "because a flux cannot rise for ever.",
        },
        "assumptions": ["A ring core without an air gap, of a linear material that does not saturate; the same flux in every turn.",
                        "The permeability of the core is chosen so that the ring has the inductance asked for.",
                        "A uniform field between the plates.",
                        "The core, the dielectric and their figures are assumed and describe no product."],
        "limitations": fc.LIMITATIONS + ["No air gap, no saturation, no leakage and no loss."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inductance", type=float, default=150e-6, help="L in H (default: %(default)s)")
    parser.add_argument("--voltage", type=float, default=12.0, help="voltage across the winding in V (default: %(default)s)")
    parser.add_argument("--half-period", type=float, default=5e-6, help="time each voltage is applied in s (default: %(default)s)")
    parser.add_argument("--current", type=float, default=2.5, help="average current in A (default: %(default)s)")
    parser.add_argument("--turns", type=float, default=20, help="turns of the winding (default: %(default)s)")
    parser.add_argument("--area", type=float, default=50e-6, help="cross-section of the core in m^2 (default: %(default)s)")
    parser.add_argument("--path-length", type=float, default=0.1, help="length of the path through the core in m (default: %(default)s)")
    parser.add_argument("--plate-voltage", type=float, default=800.0, help="voltage between the plates in V (default: %(default)s)")
    parser.add_argument("--thickness", type=float, default=10e-6, help="distance between the plates in m (default: %(default)s)")
    parser.add_argument("--strength", type=float, default=300e6, help="field the dielectric withstands in V/m (default: %(default)s)")
    parser.add_argument("--secondary-turns", type=float, default=10, help="turns of a second winding (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.inductance, args.voltage, args.half_period, args.current, args.turns, args.area, args.path_length,
                   args.plate_voltage, args.thickness, args.strength, args.secondary_turns)


if __name__ == "__main__":
    fc.run_cli(main)
