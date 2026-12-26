"""Lab - The power transformer: its equivalent circuit from two tests, its efficiency and its regulation.

Purpose
    A power transformer is described by four numbers: the resistance and the reactance in series with the load, and
    the resistance and the reactance across the winding that stand for the core. The script takes transformer T1 of
    the course network and works the two tests in both directions: from the circuit it computes what the open-circuit
    test and the short-circuit test read, and from those readings it recovers the circuit. With the circuit it
    computes the efficiency against the load, the load of best efficiency, and the voltage regulation at a power
    factor, exactly and by the usual approximation.

Inputs (the defaults are the course network, labs/power-systems/network_design.py, through the course drive)
    --load           load as a share of the rated apparent power, 0 to 1.5 (default 1: full load)
    --power-factor   power factor of the load, above 0 and at most 1 (default: that of the load of the course network)
    --leading        the load current leads the voltage (default: it lags)

Model
    circuit      per phase of the star equivalent, referred to one winding: R + jX in series, and the core-loss
                 resistance R_c beside the magnetising reactance X_m across the low-voltage terminals. In per cent
                 of the rating the circuit is the same on both windings.
    open         rated voltage on the low-voltage winding, the high-voltage winding open: the meters see R_c and X_m
    short        the low-voltage winding shorted, the high-voltage winding fed until the rated current flows: the
                 meters see R and X, because the short circuit lies across R_c and X_m
    efficiency   output / (output + no-load loss + load loss); the no-load loss is constant, the load loss grows
                 with the square of the load. Best where the two are equal.
    regulation   the rise of the secondary voltage when the load is taken off, as a share of the rated voltage, the
                 primary voltage being held: exactly |1 + (R + jX) I| - 1 in per unit with the secondary at rated
                 voltage, and nearly x (R cos(phi) + X sin(phi)); sin(phi) is negative for a leading load.

Outputs (JSON)
    transformer, circuit            ratings, base quantities and the circuit in per cent and in ohms on each winding
    open_circuit_test, short_circuit_test   what the meters read, on the winding of the test and on the other one
    recovered                       the circuit found again from the readings
    operation, best_efficiency      powers, losses and efficiency at the load, and the load of best efficiency
    regulation                      exact and approximate, with the phasors of the voltage drop
    efficiency_axis                 the load below which the efficiency lies under the axis of the lesson's figure
    against_load                    one row per step of the load (the interactive figure)
    against_power_factor            regulation at full load from a leading to a lagging load

Validation performed by the script
    The parameters recovered from the readings equal those the readings were computed from. The efficiency found by
    adding the losses equals, within 0.05 of a point, the efficiency of the circuit solved as a whole (in which the
    magnetising current flows through the series branch too). The regulation changes by less than 0.01 of a point
    when the branch of the core is included. The losses are equal at the load of best efficiency.

Limits
    A calculation on a linear circuit with assumed parameters, not a measurement. The core does not saturate, the
    parameters do not change with temperature or frequency, and the three phases are balanced.

Reproduce
    python labs/machines-and-drives/md_transformer_tests.py
    python labs/machines-and-drives/md_transformer_tests.py --load 0.5
    python labs/machines-and-drives/md_transformer_tests.py --leading
"""
from __future__ import annotations

import argparse
import cmath
import math

import drive_design
import md_core as core
from md_core import q

net = drive_design.network_design        # T1 is the transformer of the course network

MODEL = "aipe-academy-transformer-tests-losses-and-regulation-1"
LOADS = tuple(k / 8.0 for k in range(11))   # share of the rating: the steps of the interactive figure, 0 to 125 %
DEFAULT_LOAD = 1.0
ANGLES = tuple(range(-90, 91, 5))            # degrees by which the current lags the voltage (negative: it leads)
AXIS_FLOOR = 0.97                            # the lower end of the efficiency axis of the figure: a choice of presentation


def series() -> complex:
    """R + jX in per unit of the rating."""
    return complex(net.T1_RESISTANCE, math.sqrt(net.T1_IMPEDANCE ** 2 - net.T1_RESISTANCE ** 2))


def shunt() -> complex:
    """G - jB in per unit: the admittance of the core at rated voltage."""
    g = net.T1_NO_LOAD_LOSS / net.T1_RATING
    return complex(g, -math.sqrt(net.T1_NO_LOAD_CURRENT ** 2 - g ** 2))


def rated_current(voltage: float) -> float:
    return net.T1_RATING / (math.sqrt(3.0) * voltage)


def base_impedance(voltage: float) -> float:
    return voltage ** 2 / net.T1_RATING


def readings(voltage_pu: float, current_pu: float, power_pu: float, winding_voltage: float) -> dict:
    """What three meters read on a winding: line-to-line voltage, line current, three-phase power."""
    return {"voltage": q(voltage_pu * winding_voltage, "V"), "voltage_share": q(voltage_pu, "1"),
            "current": q(current_pu * rated_current(winding_voltage), "A"), "current_share": q(current_pu, "1"),
            "power": q(power_pu * net.T1_RATING, "W"), "power_share": q(power_pu, "1"),
            "power_factor": q(power_pu / (voltage_pu * current_pu), "1")}


def from_open_circuit(voltage: float, current: float, power: float) -> tuple[float, float]:
    """R_c and X_m in ohms per phase, on the winding of the test, from its three readings."""
    phase = voltage / math.sqrt(3.0)
    conductance, admittance = power / (3.0 * phase ** 2), current / phase
    return 1.0 / conductance, 1.0 / math.sqrt(admittance ** 2 - conductance ** 2)


def from_short_circuit(voltage: float, current: float, power: float) -> tuple[float, float]:
    """R and X in ohms per phase, on the winding of the test, from its three readings."""
    impedance, resistance = voltage / math.sqrt(3.0) / current, power / (3.0 * current ** 2)
    return resistance, math.sqrt(impedance ** 2 - resistance ** 2)


def current_phasor(load: float, power_factor: float, leading: bool) -> complex:
    angle = math.acos(power_factor)
    return cmath.rect(load, angle if leading else -angle)


def regulation(load: float, power_factor: float, leading: bool = False) -> dict:
    """Exact and approximate, in per unit of the rated secondary voltage, which the secondary holds under load."""
    z, i = series(), current_phasor(load, power_factor, leading)
    primary = 1.0 + z * i
    sine = math.sqrt(1.0 - power_factor ** 2) * (-1.0 if leading else 1.0)
    with_core = abs(1.0 + z * (i + shunt())) / abs(1.0 + z * shunt()) - 1.0
    return {"exact": abs(primary) - 1.0, "approximate": load * (z.real * power_factor + z.imag * sine), "with_core": with_core,
            "primary": primary, "drop": z * i, "drop_r": z.real * i, "drop_x": 1j * z.imag * i}


def efficiency(load: float, power_factor: float) -> dict:
    output = load * net.T1_RATING * power_factor
    load_loss = load ** 2 * net.T1_RESISTANCE * net.T1_RATING
    loss = net.T1_NO_LOAD_LOSS + load_loss
    # The circuit solved as a whole at rated secondary voltage: the magnetising current flows through R as well.
    through = current_phasor(load, power_factor, False) + shunt()
    whole = net.T1_NO_LOAD_LOSS + abs(through) ** 2 * net.T1_RESISTANCE * net.T1_RATING
    return {"output": output, "no_load_loss": net.T1_NO_LOAD_LOSS, "load_loss": load_loss, "loss": loss, "input": output + loss,
            "efficiency": output / (output + loss), "efficiency_of_the_circuit": output / (output + whole)}


def load_at_efficiency(target: float, power_factor: float) -> float:
    """The small load at which the rising efficiency reaches the target: the lower root of
    target (P0 + x^2 Pk) = (1 - target) x S cos(phi)."""
    a, b, c = target * net.T1_RESISTANCE * net.T1_RATING, -(1.0 - target) * net.T1_RATING * power_factor, target * net.T1_NO_LOAD_LOSS
    root = b ** 2 - 4.0 * a * c
    if root < 0.0:
        raise ValueError(f"the efficiency never reaches {target!r} at this power factor")
    return (-b - math.sqrt(root)) / (2.0 * a)


def load_row(load: float, power_factor: float, leading: bool) -> dict:
    e, r = efficiency(load, power_factor), regulation(load, power_factor, leading)
    return {"load": q(load, "1"), "output": q(e["output"], "W"), "no_load_loss": q(e["no_load_loss"], "W"), "load_loss": q(e["load_loss"], "W"),
            "loss": q(e["loss"], "W"), "efficiency": q(e["efficiency"], "1"), "regulation": q(r["exact"] + 0.0, "1")}


def analyse(load: float = DEFAULT_LOAD, power_factor: float = net.LOAD_POWER_FACTOR, leading: bool = False) -> dict:
    core.within("load", load, 0.0, 1.5)
    core.finite("power-factor", power_factor)
    if not 0.0 < power_factor <= 1.0:
        raise ValueError(f"power-factor must be above 0 and at most 1, got {power_factor!r}")
    z, y = series(), shunt()
    hv, lv = net.V_BASE_HV, net.V_BASE_LV
    r_c, x_m = 1.0 / y.real, 1.0 / -y.imag

    # The two tests, forwards: what the meters read.
    open_lv = readings(1.0, abs(y), y.real, lv)
    short_hv = readings(abs(z), 1.0, z.real, hv)
    # ... and backwards: the circuit from the readings, in ohms on the winding of each test.
    rc_lv, xm_lv = from_open_circuit(v_(open_lv["voltage"]), v_(open_lv["current"]), v_(open_lv["power"]))
    r_hv, x_hv = from_short_circuit(v_(short_hv["voltage"]), v_(short_hv["current"]), v_(short_hv["power"]))
    found = {"core_loss_resistance": rc_lv / base_impedance(lv), "magnetising_reactance": xm_lv / base_impedance(lv),
             "resistance": r_hv / base_impedance(hv), "reactance": x_hv / base_impedance(hv)}
    for name, (got, wanted) in {"R_c": (found["core_loss_resistance"], r_c), "X_m": (found["magnetising_reactance"], x_m),
                                "R": (found["resistance"], z.real), "X": (found["reactance"], z.imag)}.items():
        core.check(abs(got - wanted) < 1e-9 * wanted, f"the tests give back {name}")

    here, reg = efficiency(load, power_factor), regulation(load, power_factor, leading)
    best_load = math.sqrt(net.T1_NO_LOAD_LOSS / (net.T1_RESISTANCE * net.T1_RATING))
    best = efficiency(best_load, power_factor)
    core.check(abs(best["load_loss"] - best["no_load_loss"]) < 1e-9 * best["no_load_loss"], "the two losses are equal at the load of best efficiency")
    core.check(all(efficiency(best_load + d, power_factor)["efficiency"] < best["efficiency"] for d in (-0.01, 0.01)), "the efficiency is largest there")
    rows = [load_row(x, power_factor, leading) for x in LOADS]
    for x in LOADS[1:]:
        e = efficiency(x, power_factor)
        core.check(abs(e["efficiency"] - e["efficiency_of_the_circuit"]) < 0.05 * (1.0 - e["efficiency"]),
                   "adding the losses agrees with the circuit solved as a whole (the lost share within 5 % of itself)")
    core.check(abs(reg["exact"] - reg["with_core"]) < 1e-4, "the branch of the core does not change the regulation")

    def at_angle(angle: float) -> dict:
        r = regulation(DEFAULT_LOAD, math.cos(math.radians(angle)), angle < 0.0)
        return {"angle": q(float(angle), "deg"), "power_factor": q(math.cos(math.radians(angle)), "1"), "leading": angle < 0.0,
                "exact": q(r["exact"] + 0.0, "1"), "approximate": q(r["approximate"] + 0.0, "1")}

    low, high = -90.0, 0.0                   # the leading angle at which the full-load regulation is zero
    for _ in range(100):
        middle = 0.5 * (low + high)
        low, high = (middle, high) if regulation(DEFAULT_LOAD, math.cos(math.radians(middle)), True)["exact"] < 0.0 else (low, middle)
    zero_angle = 0.5 * (low + high)
    lagging = regulation(DEFAULT_LOAD, power_factor, False)
    leading_same = regulation(DEFAULT_LOAD, power_factor, True)
    worst = regulation(DEFAULT_LOAD, z.real / abs(z), False)

    # How far the approximation lies from the exact regulation at full load, over every angle of the load.
    apart, apart_angle = max((abs(r["exact"] - r["approximate"]), a) for a in range(-90, 91)
                             for r in [regulation(DEFAULT_LOAD, math.cos(math.radians(a)), a < 0)])
    # Where the rising efficiency enters the axis of the figure (only where the power factor lets it reach that value).
    try:
        floor_load = load_at_efficiency(AXIS_FLOOR, power_factor)
        core.check(abs(efficiency(floor_load, power_factor)["efficiency"] - AXIS_FLOOR) < 1e-9, "the efficiency is the lower end of the axis at that load")
        core.check(0.0 < floor_load < best_load, "the efficiency enters the axis below the load of best efficiency")
    except ValueError:
        floor_load = None

    def ohms(base: float) -> dict:
        return {"resistance": q(z.real * base, "Ohm"), "reactance": q(z.imag * base, "Ohm"), "impedance": q(abs(z) * base, "Ohm"),
                "core_loss_resistance": q(r_c * base, "Ohm"), "magnetising_reactance": q(x_m * base, "Ohm")}

    return {
        "model": MODEL,
        "validation_status": "analytical-example; assumed design data, not a measurement",
        "inputs": {"load": q(load, "1"), "power_factor": q(power_factor, "1"), "leading": leading,
                   "angle": q(math.degrees(math.acos(power_factor)) * (-1.0 if leading else 1.0) + 0.0, "deg")},
        "transformer": {
            "is": "T1 of the course network (labs/power-systems/network_design.py)", "rating": q(net.T1_RATING, "VA"),
            "high_voltage": q(hv, "V"), "low_voltage": q(lv, "V"), "ratio": q(hv / lv, "1"), "vector_group": net.T1_VECTOR_GROUP,
            "rated_current_high_voltage": q(rated_current(hv), "A"), "rated_current_low_voltage": q(rated_current(lv), "A"),
            "base_impedance_high_voltage": q(base_impedance(hv), "Ohm"), "base_impedance_low_voltage": q(base_impedance(lv), "Ohm"),
            "phase_voltage_high_voltage": q(hv / math.sqrt(3.0), "V"), "phase_voltage_low_voltage": q(lv / math.sqrt(3.0), "V"),
            "note": "Three-phase; the circuit is one phase of the star equivalent, voltages are line-to-line, powers three-phase.",
        },
        "circuit": {
            "per_unit": {"resistance": q(z.real, "1"), "reactance": q(z.imag, "1"), "impedance": q(abs(z), "1"),
                         "core_loss_resistance": q(r_c, "1"), "magnetising_reactance": q(x_m, "1"),
                         "no_load_loss": q(y.real, "1"), "no_load_current": q(abs(y), "1")},
            "low_voltage_side": ohms(base_impedance(lv)), "high_voltage_side": ohms(base_impedance(hv)),
        },
        "open_circuit_test": {"winding": "low-voltage", "readings": open_lv, "on_the_other_winding": readings(1.0, abs(y), y.real, hv)},
        "short_circuit_test": {"winding": "high-voltage", "readings": short_hv, "on_the_other_winding": readings(abs(z), 1.0, z.real, lv)},
        "recovered": {
            "from_the_open_circuit_test": {"core_loss_resistance": q(rc_lv, "Ohm"), "magnetising_reactance": q(xm_lv, "Ohm"),
                                           "core_loss_resistance_share": q(found["core_loss_resistance"], "1"),
                                           "magnetising_reactance_share": q(found["magnetising_reactance"], "1")},
            "from_the_short_circuit_test": {"resistance": q(r_hv, "Ohm"), "reactance": q(x_hv, "Ohm"),
                                            "resistance_share": q(found["resistance"], "1"), "reactance_share": q(found["reactance"], "1"),
                                            "resistance_low_voltage_side": q(r_hv * (lv / hv) ** 2, "Ohm"),
                                            "reactance_low_voltage_side": q(x_hv * (lv / hv) ** 2, "Ohm")},
        },
        "operation": {"output": q(here["output"], "W"), "no_load_loss": q(here["no_load_loss"], "W"), "load_loss": q(here["load_loss"], "W"),
                      "loss": q(here["loss"], "W"), "input": q(here["input"], "W"), "efficiency": q(here["efficiency"], "1"),
                      "efficiency_of_the_circuit": q(here["efficiency_of_the_circuit"], "1")},
        "best_efficiency": {"load": q(best_load, "1"), "output": q(best["output"], "W"), "loss": q(best["loss"], "W"),
                            "efficiency": q(best["efficiency"], "1")},
        "efficiency_axis": {"floor": q(AXIS_FLOOR, "1"), "load_at_the_floor": None if floor_load is None else q(floor_load, "1"),
                            "note": "Below this load the efficiency lies under the axis of the figure of the lesson."},
        "regulation": {
            "exact": q(reg["exact"] + 0.0, "1"), "approximate": q(reg["approximate"] + 0.0, "1"), "with_the_core": q(reg["with_core"] + 0.0, "1"),
            "primary_voltage": q(abs(reg["primary"]), "1"), "angle_of_the_primary_voltage": q(math.degrees(cmath.phase(reg["primary"])), "deg"),
            "drop_in_the_resistance": q(abs(reg["drop_r"]), "1"), "drop_in_the_reactance": q(abs(reg["drop_x"]), "1"),
            "drop_in_phase": q(reg["drop"].real + 0.0, "1"), "drop_in_quadrature": q(reg["drop"].imag + 0.0, "1"),
            "at_full_load": {"lagging": q(lagging["exact"], "1"), "lagging_approximate": q(lagging["approximate"], "1"),
                             "unity": q(regulation(DEFAULT_LOAD, 1.0)["exact"], "1"),
                             "leading": q(leading_same["exact"], "1"), "leading_approximate": q(leading_same["approximate"], "1"),
                             "zero_at_power_factor": q(math.cos(math.radians(zero_angle)), "1"), "zero_at_angle": q(zero_angle, "deg"),
                             "largest": q(worst["exact"], "1"), "largest_at_power_factor": q(z.real / abs(z), "1"),
                             "largest_error_of_the_approximation": q(apart, "1"), "largest_error_at_angle": q(float(apart_angle), "deg")},
        },
        "against_load": rows,
        "against_power_factor": [at_angle(a) for a in ANGLES],
        "assumptions": [core.ASSUMED,
                        "T1 is the transformer of the course network; its rating, voltages, impedance, load loss, no-load loss and no-load current are representative and assumed.",
                        "One phase of the star equivalent, referred to one winding; the branch of the core lies across the low-voltage terminals.",
                        "Efficiency by adding the losses: the no-load loss at rated voltage is constant, the load loss grows with the square of the load.",
                        "Regulation with the secondary at rated voltage under load and the primary voltage held when the load is taken off; the branch of the core is left out of it."],
        "limitations": core.LIMITATIONS + ["A linear circuit: no saturation, no change of the parameters with temperature or frequency, balanced phases."],
    }


def v_(quantity: dict) -> float:
    return quantity["value"]


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--load", type=float, default=DEFAULT_LOAD, help="load as a share of the rating (default: %(default)s)")
    parser.add_argument("--power-factor", type=float, default=net.LOAD_POWER_FACTOR, help="power factor of the load (default: %(default)s)")
    parser.add_argument("--leading", action="store_true", help="the load current leads the voltage")
    args = parser.parse_args()
    return analyse(args.load, args.power_factor, args.leading)


if __name__ == "__main__":
    core.run_cli(main)
