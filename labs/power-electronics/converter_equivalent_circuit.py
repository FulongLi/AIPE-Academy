"""Lab - The steady-state equivalent circuit: conversion ratio and efficiency with losses.

Purpose
    The switching cell of the first lesson, now with resistance in the inductor and in the two switches. Put the two
    resistances into the volt-second balance and the result is a DC circuit: an ideal transformer whose ratio is the
    duty cycle, with one resistor in series on the inductor's side. Read conversion ratio and efficiency off that
    circuit in both directions of power flow: as a buck stage the output sags a little at every duty cycle; as a
    boost stage the ratio has a ceiling.

Inputs (SI units)
    --v-high               voltage of the high-voltage port when it is the source, in V (default 24)
    --duty                 share of the period for which the upper switch is on (default 0.5)
    --load                 load resistance at the low-voltage port in the buck direction, in Ohm (default 4.8)
    --inductor-resistance  series resistance of the inductor, in Ohm (default 0.1; assumed, describes no product)
    --switch-resistance    on-resistance of each of the two switches, in Ohm (default 0.05; assumed, describes no product)
    --frequency, --inductance, --capacitance   as in the switching-cell lab; they enter the check, not the result
    --no-simulation        do not run the check against the switched circuit

Assumptions
    Two switches that conduct both ways with the same on-resistance, so the inductor current always passes one of
    them: the series resistance is the same in both states. Switching loss, diode drops, core loss and the loss of
    the capacitor are left out. Small ripple: the loss is that of the average current.

    The boost direction keeps the same cell at the same power level: the source is the ideal low-port voltage
    (duty x v-high) and the load at the high-voltage port is the one that takes the same power without loss.

Outputs (JSON)
    elements       the series resistance and where it comes from
    buck           ideal and real output voltage, current, efficiency, loss in each element
    boost          the same in the other direction, the duty cycle that restores the ideal output voltage, and the
                   ceiling: the largest conversion ratio, the duty cycle at which it occurs and the efficiency there
    against_duty   boost direction: ideal and real conversion ratio and efficiency for lower-switch duty cycles 0.1 to 0.95
    curve          the same in fine steps, for the figure
    aipe_electrical  the buck direction through the first-order loss estimate of AIPE Electrical Design v0.6.0
                   (`aipe_electrical.analysis.losses`), given this lab's output voltage and current; or why it was skipped
    simulation     comparison with the periodic steady state of the switched circuit with its resistances, found
                   without either balance (labs/power-electronics/periodic_steady_state.py), or why it was skipped

Validation performed by the script
    Input power equals output power plus the losses, in both directions. The periodic steady state of the switched
    circuit with the same resistances agrees with the equivalent circuit.

Limits
    A model with assumed resistances, not a measurement. Switching loss, which the equivalent circuit does not hold,
    is treated in the lessons on losses.

Reproduce
    python labs/power-electronics/converter_equivalent_circuit.py
    python labs/power-electronics/converter_equivalent_circuit.py --inductor-resistance 0.4
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import inverter_core as core  # noqa: E402
import periodic_steady_state as steady  # noqa: E402

MODEL = "aipe-academy-converter-equivalent-circuit-1"
DUTIES = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95)
q = core.q


def buck(v_high: float, duty: float, load: float, series: float) -> dict:
    """Source at the high-voltage port. Volt-seconds: d v_high = v_low + i series. Charge: i = v_low / load."""
    v_low = duty * v_high * load / (load + series)
    current = v_low / load
    return {"v_out": v_low, "ideal": duty * v_high, "current": current, "i_in": duty * current, "p_in": v_high * duty * current,
            "p_out": v_low * current, "efficiency": load / (load + series)}


def boost(v_low: float, lower_duty: float, load: float, series: float) -> dict:
    """Source at the low-voltage port, load at the high-voltage port; the upper switch is on for the share x = 1 - lower_duty.
    Volt-seconds: v_low = x v_high + i series. Charge: x i = v_high / load."""
    x = 1.0 - lower_duty
    v_high = v_low * x * load / (x * x * load + series)
    current = v_high / (x * load)
    return {"v_out": v_high, "ideal": v_low / x, "current": current, "i_out": v_high / load, "p_in": v_low * current,
            "p_out": v_high * v_high / load, "efficiency": x * x * load / (x * x * load + series)}


def losses(current: float, upper_share: float, r_inductor: float, r_switch: float) -> dict:
    return {"inductor": q(current * current * r_inductor, "W"), "upper_switch": q(upper_share * current * current * r_switch, "W"),
            "lower_switch": q((1.0 - upper_share) * current * current * r_switch, "W"),
            "total": q(current * current * (r_inductor + r_switch), "W")}


def describe(p: dict, loss: dict, source: float) -> dict:
    return {"ideal_output_voltage": q(p["ideal"], "V"), "output_voltage": q(p["v_out"], "V"),
            "voltage_lost": q(p["ideal"] - p["v_out"], "V"), "conversion_ratio": q(p["v_out"] / source, "1"),
            "inductor_current": q(p["current"], "A"), "power_in": q(p["p_in"], "W"), "power_out": q(p["p_out"], "W"),
            "efficiency": q(p["efficiency"], "1"), "losses": loss}


def simulate(source: float, upper_share: float, load: float, direction: str, r_inductor: float, r_switch: float,
             frequency: float, inductance: float, capacitance: float) -> dict:
    """Periodic steady state of the switched cell with its resistances. States: inductor current (towards the
    low-voltage port in the buck direction, from it in the boost direction) and the voltage of the load's capacitor."""
    period, r = 1.0 / frequency, r_inductor + r_switch
    if direction == "buck":
        a = [[-r / inductance, -1.0 / inductance], [1.0 / capacitance, -1.0 / (load * capacitance)]]
        intervals = [(a, [source / inductance, 0.0], upper_share * period), (a, [0.0, 0.0], (1.0 - upper_share) * period)]
        through = lambda x, i: x[0]
    else:
        lower = ([[-r / inductance, 0.0], [0.0, -1.0 / (load * capacitance)]], [source / inductance, 0.0], (1.0 - upper_share) * period)
        upper = ([[-r / inductance, -1.0 / inductance], [1.0 / capacitance, -1.0 / (load * capacitance)]], [source / inductance, 0.0], upper_share * period)
        intervals = [lower, upper]
        through = lambda x, i: x[0]
    _, samples = steady.periodic(intervals)
    v_out = steady.mean(samples, lambda x, i: x[1])
    current = steady.mean(samples, through)
    if direction == "buck":
        p_in = source * steady.mean(samples, lambda x, i: x[0] if i == 0 else 0.0)
    else:
        p_in = source * current
    p_out = steady.mean(samples, lambda x, i: x[1] * x[1] / load)
    return {"v_out": v_out, "current": current, "efficiency": p_out / p_in}


def tool_check(v_high: float, down: dict, frequency: float, r_inductor: float, r_switch: float) -> dict:
    """AIPE Electrical Design estimates the losses of a buck stage from its output voltage and current. It does not
    feed the loss back into the output voltage, so it is given the output this lab found."""
    try:
        from aipe_electrical.analysis import losses as tool
    except Exception as error:
        return {"available": False, "skipped": f"aipe_electrical is not installed ({type(error).__name__}); see requirements-labs.txt"}
    try:
        estimate = tool.buck_first_order_losses(v_in=v_high, v_out=down["v_out"], i_out=down["current"], f_sw=frequency, r_ds_on_high=r_switch,
                                                r_ds_on_low=r_switch, r_dcr=r_inductor, t_rise=0.0, t_fall=0.0)
        rows = {"conduction_loss": (down["p_in"] - down["p_out"], estimate.total_loss), "efficiency": (down["efficiency"], estimate.efficiency)}
    except Exception as error:
        return {"available": False, "skipped": f"aipe_electrical could not evaluate this stage: {type(error).__name__}: {error}"}
    worst = max(abs(b / a - 1.0) for a, b in rows.values())
    return {"available": True, "package": "aipe-electrical", "function": "aipe_electrical.analysis.losses.buck_first_order_losses",
            "note": "Rise and fall time were set to zero: the equivalent circuit of this lab holds conduction loss only.",
            "comparison": {name: {"lab": a, "aipe_electrical": b, "relative_difference": b / a - 1.0} for name, (a, b) in rows.items()},
            "largest_relative_difference": q(worst, "1"), "agree": worst < 1e-9}


def simulation_check(pairs: list, enabled: bool) -> dict:
    if not enabled:
        return {"executed": False, "skipped": "switched off with --no-simulation"}
    comparison, worst = {}, 0.0
    for name, model, simulated in pairs:
        row = {}
        for key, unit in (("v_out", "V"), ("current", "A"), ("efficiency", "1")):
            difference = simulated[key] / model[key] - 1.0
            worst = max(worst, abs(difference))
            row[key] = {"equivalent_circuit": q(model[key], unit), "switched_circuit": q(simulated[key], unit), "relative_difference": q(difference, "1")}
        comparison[name] = row
    return {"executed": True, "method": "periodic steady state of the switched circuit with its resistances (labs/power-electronics/periodic_steady_state.py)",
            "comparison": comparison, "largest_relative_difference": q(worst, "1"), "agree_within_one_per_cent": worst < 1e-2}


def analyse(v_high: float = 24.0, duty: float = 0.5, load: float = 4.8, inductor_resistance: float = 0.1, switch_resistance: float = 0.05,
            frequency: float = 100e3, inductance: float = 150e-6, capacitance: float = 100e-6, simulate_circuit: bool = True) -> dict:
    for name, value in (("v-high", v_high), ("load", load), ("frequency", frequency), ("inductance", inductance), ("capacitance", capacitance)):
        core.positive(name, value)
    for name, value in (("inductor-resistance", inductor_resistance), ("switch-resistance", switch_resistance)):
        core.finite(name, value)
        if value < 0.0:
            raise ValueError(f"{name} must not be negative, got {value!r}")
    if isinstance(duty, bool) or not isinstance(duty, (int, float)) or not 0.0 < duty < 1.0:
        raise ValueError("duty must lie between 0 and 1")
    series = inductor_resistance + switch_resistance
    down = buck(v_high, duty, load, series)
    # The same cell at the same power level, read the other way.
    v_low, lower_duty = duty * v_high, 1.0 - duty
    load_high = load / (duty * duty)
    up = boost(v_low, lower_duty, load_high, series)
    for p in (down, up):
        if abs(p["p_in"] - p["p_out"] - p["current"] ** 2 * series) > 1e-9 * p["p_in"]:
            raise ValueError("internal check failed: input power is not output power plus loss")
    # The duty cycle that restores the ideal output voltage in the boost direction: the root with the smaller current.
    target = up["ideal"]
    root = (v_low * load_high) ** 2 - 4.0 * target * target * load_high * series
    if root >= 0.0:
        x = (v_low * load_high + math.sqrt(root)) / (2.0 * target * load_high)
        restored = boost(v_low, 1.0 - x, load_high, series)
        restore = {"reachable": True, "lower_switch_duty": q(1.0 - x, "1"), "efficiency": q(restored["efficiency"], "1"),
                   "inductor_current": q(restored["current"], "A"), "output_voltage": q(restored["v_out"], "V")}
    else:
        restore = {"reachable": False, "note": "the ceiling of the conversion ratio lies below the ideal output voltage"}
    # The ceiling: the ratio x load / (x^2 load + series) is largest at x = sqrt(series / load).
    if series > 0.0:
        x_peak = math.sqrt(series / load_high)
        ceiling = {"exists": x_peak < 1.0, "conversion_ratio": q(0.5 / x_peak, "1"), "output_voltage": q(0.5 * v_low / x_peak, "V"),
                   "lower_switch_duty": q(1.0 - x_peak, "1"), "efficiency": q(0.5, "1")}
    else:
        ceiling = {"exists": False, "note": "without resistance the ratio has no ceiling"}

    def row(d: float) -> dict:
        p = boost(v_low, d, load_high, series)
        return {"lower_switch_duty": q(d, "1"), "ideal_ratio": q(1.0 / (1.0 - d), "1"), "ratio": q(p["v_out"] / v_low, "1"),
                "output_voltage": q(p["v_out"], "V"), "efficiency": q(p["efficiency"], "1"), "inductor_current": q(p["current"], "A")}

    pairs = []
    if simulate_circuit:
        pairs = [("buck", down, simulate(v_high, duty, load, "buck", inductor_resistance, switch_resistance, frequency, inductance, capacitance)),
                 ("boost", up, simulate(v_low, duty, load_high, "boost", inductor_resistance, switch_resistance, frequency, inductance, capacitance))]
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"v_high": q(v_high, "V"), "duty": q(duty, "1"), "load": q(load, "Ohm"), "inductor_resistance": q(inductor_resistance, "Ohm"),
                   "switch_resistance": q(switch_resistance, "Ohm"), "frequency": q(frequency, "Hz"), "inductance": q(inductance, "H"),
                   "capacitance": q(capacitance, "F")},
        "elements": {"series_resistance": q(series, "Ohm"),
                     "note": "The inductor current always passes the inductor and one of the two switches, so the series resistance is the sum "
                             "of the two and does not depend on the duty cycle. The resistances are assumed and describe no product.",
                     "series_resistance_seen_from_the_high_port": q(series / (duty * duty), "Ohm")},
        "buck": {"source_voltage": q(v_high, "V"), "load": q(load, "Ohm"), **describe(down, losses(down["current"], duty, inductor_resistance, switch_resistance), v_high)},
        "boost": {"source_voltage": q(v_low, "V"), "load": q(load_high, "Ohm"), "lower_switch_duty": q(lower_duty, "1"),
                  **describe(up, losses(up["current"], duty, inductor_resistance, switch_resistance), v_low),
                  "duty_that_restores_the_ideal_output": restore, "ceiling": ceiling},
        "against_duty": [row(d) for d in DUTIES],
        "curve": [row(k / 400.0) for k in range(0, 399)],
        "aipe_electrical": tool_check(v_high, down, frequency, inductor_resistance, switch_resistance) if series > 0.0 else
                           {"available": False, "skipped": "without resistance there is no loss to compare"},
        "simulation": simulation_check(pairs, simulate_circuit),
        "assumptions": ["Two switches of equal on-resistance that conduct both ways; no switching loss, no diode drop, no core loss; small ripple.",
                        "The resistances are assumed and describe no product."],
        "limitations": ["A model with assumed resistances, not a measurement."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v-high", type=float, default=24.0, help="voltage of the high-voltage port in V (default: %(default)s)")
    parser.add_argument("--duty", type=float, default=0.5, help="share of the period with the upper switch on (default: %(default)s)")
    parser.add_argument("--load", type=float, default=4.8, help="load resistance at the low-voltage port in Ohm (default: %(default)s)")
    parser.add_argument("--inductor-resistance", type=float, default=0.1, help="series resistance of the inductor in Ohm, assumed (default: %(default)s)")
    parser.add_argument("--switch-resistance", type=float, default=0.05, help="on-resistance of each switch in Ohm, assumed (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=100e3, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=150e-6, help="L in H (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=100e-6, help="C in F (default: %(default)s)")
    parser.add_argument("--no-simulation", action="store_true", help="skip the check against the switched circuit")
    args = parser.parse_args()
    return analyse(args.v_high, args.duty, args.load, args.inductor_resistance, args.switch_resistance, args.frequency, args.inductance,
                   args.capacitance, simulate_circuit=not args.no_simulation)


if __name__ == "__main__":
    core.run_cli(main)
