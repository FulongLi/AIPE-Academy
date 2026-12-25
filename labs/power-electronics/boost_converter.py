"""Lab - The boost converter: conversion ratio, ripples and device stresses.

Purpose
    The switching cell with the source at its low-voltage port: an inductor from the source to the switch node, a
    switch from the node to the return, a diode from the node to the output capacitor and the load. Find the output
    voltage, the inductor current and its ripple, what the switch and the diode carry and block, and the ripple and
    the RMS current of the output capacitor, which is fed in pulses. Find the load at which the diode stops
    conducting before the period ends, and what the output voltage does beyond it.

Inputs (SI units)
    --v-in          source voltage in V (default 12)
    --duty          share of the period for which the switch is on (default 0.5)
    --load          load resistance in Ohm (default 19.2)
    --frequency     switching frequency in Hz (default 100e3)
    --inductance    L in H (default 150e-6)
    --capacitance   output capacitance in F (default 100e-6)
    --light-load    a lighter load to compare, in Ohm (default 500)
    --no-simulation do not run the check against the switched circuit

Assumptions
    Ideal switch and ideal diode, no loss, no series resistance in the capacitor. The output voltage is taken as
    constant when the balances are written (small ripple). The diode conducts one way only, so at light load the
    inductor current reaches zero and stays there: discontinuous conduction, which the lab treats with the same two
    balances over three intervals.

Outputs (JSON)
    operating_point  mode, output voltage and current, conversion ratio, inductor current (average, ripple, minimum,
                     maximum), input power and output power
    switch, diode    average, RMS and peak current, and the voltage each blocks
    capacitor        ripple of the output voltage (peak to peak), RMS current, and the RMS current the capacitor of
                     the same cell carries when the cell is read as a buck stage
    boundary         the output current and the load resistance at which conduction becomes discontinuous
    light_load       the operating point at the boundary load and at the lighter load, with the same duty cycle
    against_duty     the same quantities for duty cycles from 0.1 to 0.7 at the same load
    waveforms        inductor, switch, diode and capacitor current over two periods
    switching_cell   the same operating point from labs/power-electronics/switching_cell.py, read as a boost stage
    aipe_electrical  the same stage sized by AIPE Electrical Design v0.6.0 (`aipe_electrical.analysis.dcdc`), which goes
                     the other way: from the ripples to the inductance and the capacitance; or why it was skipped
    simulation       comparison with the periodic steady state of the switched circuit, found without either balance
                     (labs/power-electronics/periodic_steady_state.py), or why it was skipped

Validation performed by the script
    Power in equals power out. Switch and diode currents add up to the inductor current, in average and in mean
    square. The capacitor current averages to zero. The switching-cell lab gives the same numbers. The periodic
    steady state of the switched circuit agrees with the balances.

Limits
    A calculation on ideal elements, not a measurement. Losses change the conversion ratio at high duty cycle: the
    lesson on the steady-state equivalent circuit treats that.

Reproduce
    python labs/power-electronics/boost_converter.py
    python labs/power-electronics/boost_converter.py --duty 0.75
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import inverter_core as core  # noqa: E402
import periodic_steady_state as steady  # noqa: E402

MODEL = "aipe-academy-boost-converter-1"
DUTIES = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7)
q = core.q


def point(v_in: float, duty: float, load: float, frequency: float, inductance: float, capacitance: float) -> dict:
    """Steady state from the two balances (plain numbers), in continuous or discontinuous conduction."""
    period = 1.0 / frequency
    ripple = v_in * duty * period / inductance              # the on-interval alone: the source across the inductor
    # Continuous conduction: v_in d = (v_out - v_in)(1 - d), and the diode's average current is the load current.
    v_out = v_in / (1.0 - duty)
    i_out = v_out / load
    i_l = i_out / (1.0 - duty)
    critical_current = (1.0 - duty) * ripple / 2.0          # output current at which the inductor current just reaches zero
    if i_l >= ripple / 2.0 * (1.0 - 1e-9):
        mode, fall = "continuous", 1.0 - duty
        low, high = i_l - ripple / 2.0, i_l + ripple / 2.0
    else:
        # Discontinuous conduction: the current starts each period at zero, peaks at `ripple`, and the diode
        # conducts for the share `fall` of the period. Volt-seconds: v_in d = (v_out - v_in) fall.
        # Charge: the diode's triangle, ripple * fall / 2, is the load current v_out / load.
        k = 2.0 * inductance / (load * period)
        ratio = (1.0 + math.sqrt(1.0 + 4.0 * duty * duty / k)) / 2.0
        mode, v_out = "discontinuous", ratio * v_in
        i_out = v_out / load
        fall = duty / (ratio - 1.0)
        low, high = 0.0, ripple
        i_l = ripple * (duty + fall) / 2.0
    # Mean squares of the pieces: a ramp from a to b over the share s of the period has s (a^2 + a b + b^2) / 3.
    ramp = (low * low + low * high + high * high) / 3.0
    switch_ms, diode_ms = duty * ramp, fall * ramp
    diode_avg = fall * (low + high) / 2.0
    # Capacitor: it carries the diode current less the load current. Its voltage is lowest when the diode current
    # rises above the load current and highest when it falls below it again.
    slope = (v_out - v_in) / inductance
    if low >= i_out:
        charge = i_out * duty * period                       # the capacitor feeds the load alone while the switch is on
    else:
        charge = (high - i_out) ** 2 / (2.0 * slope)         # the part of the diode's ramp above the load current
    capacitor_ms = diode_ms - 2.0 * i_out * diode_avg + i_out * i_out
    return {
        "mode": mode, "v_out": v_out, "i_out": i_out, "i_l": i_l, "ripple": ripple, "low": low, "high": high, "fall": fall,
        "switch_avg": duty * (low + high) / 2.0, "switch_rms": math.sqrt(switch_ms), "diode_avg": diode_avg, "diode_rms": math.sqrt(diode_ms),
        "inductor_rms": math.sqrt(switch_ms + diode_ms), "capacitor_ripple": charge / capacitance, "capacitor_rms": math.sqrt(max(capacitor_ms, 0.0)),
        "p_in": v_in * i_l, "p_out": v_out * i_out, "critical_current": critical_current, "critical_load": v_in / (1.0 - duty) / critical_current,
    }


def waveforms(duty: float, p: dict, periods: int = 2) -> list[dict]:
    """Corner points of the currents over a few periods, in shares of the period (the currents are piecewise linear).
    Where a current jumps, two rows stand at the same instant."""
    end = duty + p["fall"]
    corners = [(0.0, p["low"], "switch"), (duty, p["high"], "switch"), (duty, p["high"], "diode"), (end, p["low"], "diode")]
    if p["mode"] == "discontinuous":
        corners += [(end, 0.0, "none"), (1.0, 0.0, "none")]
    rows = []
    for k in range(periods):
        for x, current, carrier in corners:
            diode = current if carrier == "diode" else 0.0
            rows.append({"period": q(k + x, "1"), "inductor": q(current, "A"), "switch": q(current if carrier == "switch" else 0.0, "A"),
                         "diode": q(diode, "A"), "capacitor": q(diode - p["i_out"], "A")})
    return rows


def simulation_check(v_in: float, duty: float, load: float, frequency: float, inductance: float, capacitance: float, p: dict, enabled: bool) -> dict:
    if not enabled:
        return {"executed": False, "skipped": "switched off with --no-simulation"}
    if p["mode"] != "continuous":
        return {"executed": False, "skipped": "the comparison fixes the switching instants, and in discontinuous conduction the diode chooses one of them"}
    period = 1.0 / frequency
    # States: inductor current, capacitor voltage.
    on = ([[0.0, 0.0], [0.0, -1.0 / (load * capacitance)]], [v_in / inductance, 0.0], duty * period)
    off = ([[0.0, -1.0 / inductance], [1.0 / capacitance, -1.0 / (load * capacitance)]], [v_in / inductance, 0.0], (1.0 - duty) * period)
    _, samples = steady.periodic([on, off])
    if min(x[0] for _, x, _ in samples) <= 0.0:
        return {"executed": False, "skipped": "the inductor current of the switched circuit reaches zero, so the diode would stop conducting"}
    rows = {
        "output_voltage": (p["v_out"], steady.mean(samples, lambda x, i: x[1]), "V"),
        "inductor_current": (p["i_l"], steady.mean(samples, lambda x, i: x[0]), "A"),
        "inductor_ripple": (p["ripple"], steady.peak_to_peak(samples, lambda x, i: x[0]), "A"),
        "capacitor_ripple": (p["capacitor_ripple"], steady.peak_to_peak(samples, lambda x, i: x[1]), "V"),
        "diode_current": (p["diode_avg"], steady.mean(samples, lambda x, i: x[0] if i == 1 else 0.0), "A"),
    }
    comparison = {name: {"balances": q(a, unit), "switched_circuit": q(b, unit), "relative_difference": q(b / a - 1.0, "1")} for name, (a, b, unit) in rows.items()}
    worst = max(abs(row["relative_difference"]["value"]) for row in comparison.values())
    return {"executed": True, "method": "periodic steady state of the switched circuit by integration over one period (labs/power-electronics/periodic_steady_state.py)",
            "comparison": comparison, "largest_relative_difference": q(worst, "1"), "agree_within_one_per_cent": worst < 1e-2}


def cell_check(v_in: float, duty: float, load: float, frequency: float, inductance: float, capacitance: float, p: dict) -> dict:
    """The switching-cell lab read as a boost stage: its upper switch is this lab's diode, its lower switch this lab's switch."""
    if p["mode"] != "continuous":
        return {"executed": False, "skipped": "the cell of that lab has two switches and never conducts discontinuously"}
    import switching_cell
    v_high = v_in / (1.0 - duty)
    cell = switching_cell.analyse(v_high=v_high, duty=1.0 - duty, load=v_in * v_in / p["p_out"], frequency=frequency,
                                  inductance=inductance, capacitance=capacitance, simulate=False)
    pairs = {
        "output_voltage": (p["v_out"], cell["boost"]["output_voltage"]["value"]), "source_current": (p["i_l"], cell["boost"]["source_current"]["value"]),
        "inductor_ripple": (p["ripple"], cell["boost"]["inductor_ripple"]["value"]), "output_current": (p["i_out"], cell["boost"]["output_current"]["value"]),
        "switch_rms": (p["switch_rms"], cell["buck"]["lower_position"]["rms"]["value"]), "diode_rms": (p["diode_rms"], cell["buck"]["upper_position"]["rms"]["value"]),
        "load": (load, cell["boost"]["load_for_the_same_power"]["value"]),
    }
    worst = max(abs(b / a - 1.0) for a, b in pairs.values())
    return {"executed": True, "largest_relative_difference": q(worst, "1"), "agree": worst < 1e-9,
            "capacitor_rms_as_a_buck_stage": q(p["ripple"] / math.sqrt(12.0), "A")}


def tool_check(v_in: float, frequency: float, inductance: float, capacitance: float, p: dict) -> dict:
    """AIPE Electrical Design sizes L and C of a boost stage from the ripples it is given; given this lab's ripples it
    must return this lab's L and C."""
    if p["mode"] != "continuous":
        return {"available": False, "skipped": "the sizing formulas of aipe_electrical hold for continuous conduction only"}
    try:
        from aipe_electrical.analysis import dcdc
    except Exception as error:
        return {"available": False, "skipped": f"aipe_electrical is not installed ({type(error).__name__}); see requirements-labs.txt"}
    try:
        design = dcdc.boost_ccm(v_in=v_in, v_out=p["v_out"], i_out=p["i_out"], f_sw=frequency,
                                ripple_current_fraction=p["ripple"] / p["i_l"], ripple_voltage_fraction=p["capacitor_ripple"] / p["v_out"])
        inductor, capacitor = design.inductors[0], design.capacitors[0]
        rows = {"duty": (1.0 - v_in / p["v_out"], design.duty), "inductance": (inductance, inductor.inductance),
                "inductor_current": (p["i_l"], inductor.current_avg), "inductor_peak": (p["high"], inductor.current_peak),
                "inductor_rms": (p["inductor_rms"], inductor.current_rms)}
        if p["low"] >= p["i_out"]:   # the tool's capacitor formula holds while the diode current stays above the load current
            rows["capacitance"] = (capacitance, capacitor.capacitance)
    except Exception as error:
        return {"available": False, "skipped": f"aipe_electrical could not size this stage: {type(error).__name__}: {error}"}
    worst = max(abs(b / a - 1.0) for a, b in rows.values())
    return {"available": True, "package": "aipe-electrical", "function": "aipe_electrical.analysis.dcdc.boost_ccm",
            "comparison": {name: {"lab": a, "aipe_electrical": b, "relative_difference": b / a - 1.0} for name, (a, b) in rows.items()},
            "largest_relative_difference": q(worst, "1"), "agree": worst < 1e-9}


def describe(v_in: float, duty: float, p: dict) -> dict:
    return {
        "operating_point": {
            "mode": p["mode"], "output_voltage": q(p["v_out"], "V"), "conversion_ratio": q(p["v_out"] / v_in, "1"),
            "output_current": q(p["i_out"], "A"), "inductor_current": q(p["i_l"], "A"), "inductor_ripple": q(p["ripple"], "A"),
            "inductor_current_min": q(p["low"], "A"), "inductor_current_max": q(p["high"], "A"),
            "diode_conducts_for": q(p["fall"], "1"), "power_in": q(p["p_in"], "W"), "power_out": q(p["p_out"], "W"),
        },
        "switch": {"average": q(p["switch_avg"], "A"), "rms": q(p["switch_rms"], "A"), "peak": q(p["high"], "A"), "blocks": q(p["v_out"], "V")},
        "diode": {"average": q(p["diode_avg"], "A"), "rms": q(p["diode_rms"], "A"), "peak": q(p["high"], "A"), "blocks": q(p["v_out"], "V")},
        "capacitor": {"voltage_ripple": q(p["capacitor_ripple"], "V"), "voltage_ripple_share_of_output": q(p["capacitor_ripple"] / p["v_out"], "1"),
                      "rms_current": q(p["capacitor_rms"], "A")},
        "boundary": {"critical_output_current": q(p["critical_current"], "A"), "critical_load": q(p["critical_load"], "Ohm"),
                     "note": "With a lighter load than this the inductor current reaches zero before the period ends (at this duty cycle)."},
    }


def analyse(v_in: float = 12.0, duty: float = 0.5, load: float = 19.2, frequency: float = 100e3, inductance: float = 150e-6,
            capacitance: float = 100e-6, simulate: bool = True, light_load: float = 500.0) -> dict:
    for name, value in (("v-in", v_in), ("load", load), ("light-load", light_load), ("frequency", frequency), ("inductance", inductance), ("capacitance", capacitance)):
        core.positive(name, value)
    if isinstance(duty, bool) or not isinstance(duty, (int, float)) or not 0.0 < duty < 1.0:
        raise ValueError("duty must lie between 0 and 1")
    p = point(v_in, duty, load, frequency, inductance, capacitance)
    if abs(p["p_in"] - p["p_out"]) > 1e-9 * p["p_out"]:
        raise ValueError("internal check failed: power in and power out differ")
    if abs(p["switch_avg"] + p["diode_avg"] - p["i_l"]) > 1e-9 * p["i_l"]:
        raise ValueError("internal check failed: switch and diode do not share the inductor current")
    if abs(p["diode_avg"] - p["i_out"]) > 1e-9 * p["i_out"]:
        raise ValueError("internal check failed: the capacitor would carry an average current")
    result = {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"v_in": q(v_in, "V"), "duty": q(duty, "1"), "load": q(load, "Ohm"), "frequency": q(frequency, "Hz"),
                   "period": q(1.0 / frequency, "s"), "on_time": q(duty / frequency, "s"), "inductance": q(inductance, "H"), "capacitance": q(capacitance, "F")},
        **describe(v_in, duty, p),
        "light_load": [{"load": q(r, "Ohm"), **describe(v_in, duty, other), "waveforms": waveforms(duty, other)}
                       for r in (p["critical_load"], light_load) for other in [point(v_in, duty, r, frequency, inductance, capacitance)]],
        "against_duty": [{"duty": q(d, "1"), **describe(v_in, d, point(v_in, d, load, frequency, inductance, capacitance))} for d in DUTIES],
        "waveforms": waveforms(duty, p),
        "switching_cell": cell_check(v_in, duty, load, frequency, inductance, capacitance, p),
        "aipe_electrical": tool_check(v_in, frequency, inductance, capacitance, p),
        "simulation": simulation_check(v_in, duty, load, frequency, inductance, capacitance, p, simulate),
        "assumptions": ["Ideal switch and diode, no loss, no series resistance in the capacitor; small ripple of the output voltage."],
        "limitations": ["A calculation on ideal elements, not a measurement."],
    }
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v-in", type=float, default=12.0, help="source voltage in V (default: %(default)s)")
    parser.add_argument("--duty", type=float, default=0.5, help="share of the period with the switch on (default: %(default)s)")
    parser.add_argument("--load", type=float, default=19.2, help="load resistance in Ohm (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=100e3, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=150e-6, help="L in H (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=100e-6, help="output capacitance in F (default: %(default)s)")
    parser.add_argument("--light-load", type=float, default=500.0, help="a lighter load to compare, in Ohm (default: %(default)s)")
    parser.add_argument("--no-simulation", action="store_true", help="skip the check against the switched circuit")
    args = parser.parse_args()
    return analyse(args.v_in, args.duty, args.load, args.frequency, args.inductance, args.capacitance, simulate=not args.no_simulation, light_load=args.light_load)


if __name__ == "__main__":
    core.run_cli(main)
