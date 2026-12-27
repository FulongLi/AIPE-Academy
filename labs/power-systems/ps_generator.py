"""Lab - The synchronous generator in the network: a voltage behind a reactance.

Purpose
    Take the generator set G of the course network (labs/power-systems/network_design.py) as the simplest model that
    answers network questions: an EMF behind the synchronous reactance, round rotor, stator resistance neglected.
    From the active power and the power factor at its terminals the lab finds the current, the EMF and the power
    angle, the largest power that this excitation can carry, the reactive power at other excitations, and the limits
    of operation in the P-Q plane. It also lists the three reactances that stand for the machine in three kinds of
    study, and what the inertia constant measures.

Inputs (SI units)
    --power          active power delivered at the terminals in W (default: the rated 48e3)
    --power-factor   power factor at the terminals, lagging: the machine supplies reactive power (default: the rated 0.8)
    --no-sweep       skip the rows against the excitation

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value. Balanced steady state,
    one phase of the star equivalent, per unit on the generator's own rating (60 kVA, 400 V). The terminal voltage is
    1.0 pu at angle zero: bus 2 is held by the network. Round rotor: one reactance for both axes. No resistance, no
    saturation.

Outputs (JSON)
    base            the generator's own base: power, voltage, current, impedance
    point           P, Q, current, the voltage across the reactance, EMF, power angle, the largest power at this EMF
    limits          the four limits in the P-Q plane and the points where they meet
    reactances      x_d, x_d', x_d'' on the own rating, on the common base and in ohms, with the study each serves
    inertia         the inertia constant and the kinetic energy at rated speed
    against_excitation   the rows of the interactive figure: the same active power at eight values of the EMF

Validation performed by the script
    The power-angle relation returns the active and the reactive power the point was computed from. The rated point
    lies on the stator limit, the field limit and the prime-mover limit at once. The reactances on the common base
    equal those of network_design. The lab raises an error if one of these fails.

Limits
    A steady-state model of a round-rotor machine. It says nothing about the first instants of a fault or a swing,
    about saliency, saturation, losses or the regulator that sets the excitation. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_generator.py
    python labs/power-systems/ps_generator.py --power 24e3
    python labs/power-systems/ps_generator.py --power-factor 1.0 --no-sweep
"""
from __future__ import annotations

import argparse
import cmath
import math

import network_design as nd
from ps_network import cq, finite, header, q, require, run_cli

MODEL = "aipe-academy-ps-generator-1"
EMF_BELOW_RATED = (1.5, 1.6, 1.75, 1.9, 2.05, 2.2, 2.35)   # per unit: the steps of the interactive figure below the rated EMF
ASSUMED = list(nd.ASSUMED)
LIMITATIONS = [
    "Round-rotor machine in balanced steady state: an EMF behind the synchronous reactance; no resistance, no saturation, no saliency.",
    "The terminal voltage is held at 1.0 pu by the network; the regulator that sets the excitation is not modelled.",
    "A model result, not a measurement.",
]
RATED_POWER = nd.G_RATING * nd.G_POWER_FACTOR      # W
VOLTAGE = 1.0                                      # per unit: the terminals stand at the nominal voltage of bus 2


def base_current() -> float:
    """Rated phase current of the generator set in A (RMS)."""
    return nd.G_RATING / (math.sqrt(3.0) * nd.V_BASE_LV)


def base_impedance() -> float:
    """Base impedance in Ohm on the generator's own rating."""
    return nd.V_BASE_LV ** 2 / nd.G_RATING


def emf_of(p: float, reactive: float) -> complex:
    """EMF in per unit (terminal voltage at angle zero) for P + jQ delivered, per unit on the own rating."""
    current = complex(p, -reactive) / VOLTAGE
    return VOLTAGE + 1j * nd.G_XD * current


def power_at(emf: float, angle: float) -> complex:
    """P + jQ delivered at the terminals by the power-angle relation, per unit; the angle in radians."""
    return complex(emf * VOLTAGE * math.sin(angle), emf * VOLTAGE * math.cos(angle) - VOLTAGE ** 2) / nd.G_XD


def rated_emf() -> float:
    return abs(emf_of(nd.G_POWER_FACTOR, math.sqrt(1.0 - nd.G_POWER_FACTOR ** 2)))


def emf_steps() -> tuple[float, ...]:
    """The eight values of the EMF of the interactive figure: seven below the rated EMF, and the rated EMF."""
    return EMF_BELOW_RATED + (rated_emf(),)


def at_emf(emf: float, p: float) -> dict:
    """The operating point at an EMF and an active power, both per unit on the own rating."""
    require(emf * VOLTAGE / nd.G_XD > p, f"an EMF of {emf:g} pu cannot carry {p:g} pu of power: the largest is {emf * VOLTAGE / nd.G_XD:.3f} pu")
    angle = math.asin(p * nd.G_XD / (emf * VOLTAGE))
    s = power_at(emf, angle)
    current = s.conjugate() / VOLTAGE
    return {
        "emf": q(emf, "pu"), "emf_volts": q(emf * nd.V_BASE_LV, "V"), "power_angle": q(math.degrees(angle), "deg"),
        "p": q(s.real, "pu"), "q": q(s.imag, "pu"), "power": q(s.real * nd.G_RATING, "W"), "reactive_power": q(s.imag * nd.G_RATING, "var"),
        "apparent": q(abs(s), "pu"), "current": cq(current, "pu"), "current_amps": q(abs(current) * base_current(), "A"),
        "reactance_voltage": cq(1j * nd.G_XD * current, "pu"), "emf_phasor": cq(cmath.rect(emf, angle), "pu"),
        "largest_power": q(emf * VOLTAGE / nd.G_XD, "pu"), "largest_power_watts": q(emf * VOLTAGE / nd.G_XD * nd.G_RATING, "W"),
        "state": "supplies reactive power" if s.imag > 0.0 else "absorbs reactive power",
        "within_stator_limit": abs(s) <= 1.0 + 1e-9, "within_field_limit": emf <= rated_emf() + 1e-9,
    }


def analyse(power: float = RATED_POWER, power_factor: float = nd.G_POWER_FACTOR, sweep: bool = True) -> dict:
    finite("the power", power, positive=True)
    finite("the power factor", power_factor, positive=True, most=1.0)
    require(power <= RATED_POWER * (1.0 + 1e-9), f"the power must not exceed what the prime mover gives, {RATED_POWER / 1e3:g} kW")
    p = power / nd.G_RATING
    reactive = p * math.tan(math.acos(power_factor))
    emf = emf_of(p, reactive)
    point = at_emf(abs(emf), p)
    e_rated = rated_emf()
    centre = -VOLTAGE ** 2 / nd.G_XD

    def reactance(own: float, study: str) -> dict:
        return {"own": q(own, "pu"), "common_base": q(nd.generator_reactance(own), "pu"), "ohm": q(own * base_impedance(), "Ohm"), "stands_for_the_machine_in": study,
                "current_into_a_short_circuit_from_1_pu_behind_it": q(1.0 / own, "pu")}

    result = {
        **header(MODEL, "analytical-example", ASSUMED, LIMITATIONS),
        "inputs": {"power": q(power, "W"), "power_factor": q(power_factor, "1"), "terminal_voltage": q(VOLTAGE, "pu")},
        "base": {"power": q(nd.G_RATING, "VA"), "voltage": q(nd.V_BASE_LV, "V"), "current": q(base_current(), "A"), "impedance": q(base_impedance(), "Ohm"),
                 "rated_power": q(RATED_POWER, "W"), "rated_power_factor": q(nd.G_POWER_FACTOR, "1")},
        "point": point,
        "limits": {
            # The region that the field, the prime mover and stability enclose reaches furthest from the origin at its
            # corners: the rated point, the corner on the stability line and the field limit at no power.
            "stator_current": {"apparent": q(1.0, "pu"), "apparent_va": q(nd.G_RATING, "VA"),
                               "apparent_at_the_stability_corner": q(math.hypot(RATED_POWER / nd.G_RATING, centre), "pu"),
                               "touches_the_region_only_at_the_rated_point":
                                   math.hypot(RATED_POWER / nd.G_RATING, centre) < 1.0 and (e_rated * VOLTAGE - VOLTAGE ** 2) / nd.G_XD < 1.0},
            "field_current": {"emf": q(e_rated, "pu"), "centre_q": q(centre, "pu"), "radius": q(e_rated * VOLTAGE / nd.G_XD, "pu"),
                              "largest_reactive_at_no_power": q((e_rated * VOLTAGE - VOLTAGE ** 2) / nd.G_XD, "pu"),
                              "largest_reactive_at_no_power_var": q((e_rated * VOLTAGE - VOLTAGE ** 2) / nd.G_XD * nd.G_RATING, "var")},
            "prime_mover": {"p": q(RATED_POWER / nd.G_RATING, "pu"), "power": q(RATED_POWER, "W")},
            "steady_state_stability": {"power_angle": q(90.0, "deg"), "q": q(centre, "pu"), "reactive_power": q(centre * nd.G_RATING, "var")},
            "rated_point": {"p": q(nd.G_POWER_FACTOR, "pu"), "q": q(math.sqrt(1.0 - nd.G_POWER_FACTOR ** 2), "pu")},
        },
        "reactances": {"synchronous": reactance(nd.G_XD, "a steady-state study"), "transient": reactance(nd.G_XD_TRANSIENT, "a stability study"),
                       "subtransient": reactance(nd.G_XD_SUBTRANSIENT, "a fault study")},
        "inertia": {"constant": q(nd.G_INERTIA_CONSTANT, "s"), "kinetic_energy": q(nd.G_INERTIA_CONSTANT * nd.G_RATING, "J"),
                    "meaning": "kinetic energy of the rotating masses at rated speed divided by the rated apparent power"},
    }
    if sweep:
        result["against_excitation"] = [at_emf(value, p) for value in emf_steps() if value * VOLTAGE / nd.G_XD > p]

    # ---- validation
    back = power_at(abs(emf), cmath.phase(emf))
    rated = at_emf(e_rated, nd.G_POWER_FACTOR)
    checks = {
        "power_angle_relation_returns_p_and_q": abs(back - complex(p, reactive)) < 1e-12,
        "rated_point_on_stator_limit": math.isclose(v(rated["apparent"]), 1.0, rel_tol=1e-12),
        "rated_point_on_prime_mover_limit": math.isclose(v(rated["p"]), RATED_POWER / nd.G_RATING, rel_tol=1e-12),
        "rated_point_on_field_limit": math.isclose(math.hypot(v(rated["p"]), v(rated["q"]) - centre), e_rated * VOLTAGE / nd.G_XD, rel_tol=1e-12),
        "chain_closes": abs(VOLTAGE + complex(point["reactance_voltage"]["re"], point["reactance_voltage"]["im"])
                            - complex(point["emf_phasor"]["re"], point["emf_phasor"]["im"])) < 1e-12,
        "common_base_equals_design": all(math.isclose(row["common_base"]["value"], row["own"]["value"] * nd.S_BASE / nd.G_RATING, rel_tol=1e-12)
                                         for row in result["reactances"].values()),
    }
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")
    result["checks"] = checks
    return result


def v(quantity: dict) -> float:
    return quantity["value"]


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--power", type=float, default=RATED_POWER, help="active power at the terminals in W (default: %(default)s)")
    parser.add_argument("--power-factor", type=float, default=nd.G_POWER_FACTOR, help="power factor, lagging (default: %(default)s)")
    parser.add_argument("--no-sweep", action="store_true", help="skip the rows against the excitation")
    args = parser.parse_args()
    return analyse(args.power, args.power_factor, sweep=not args.no_sweep)


if __name__ == "__main__":
    run_cli(main)
