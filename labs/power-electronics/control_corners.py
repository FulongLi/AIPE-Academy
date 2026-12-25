"""Lab - Design-oriented analysis: the control-to-output transfer function of the buck converter read by its corners.

Purpose
    Write the control-to-output transfer function of the 24 V to 12 V converter as a gain, a zero and a pole pair,
    say which components set each of them, draw its magnitude with three straight lines, and measure how far
    the lines are from the exact curve. Read the open-loop output impedance of the same circuit the same way.

Inputs (SI units; defaults are the running design of labs/power-electronics/control_core.py)
    --v-in          input voltage, in V (default 24)
    --duty          duty cycle of the upper switch (default 0.5)
    --inductance    L in H (default 150e-6)
    --capacitance   C in F (default 100e-6)
    --load          load resistance R in Ohm (default 4.8)
    --esr           series resistance r of the capacitor in Ohm, larger than zero (default 0.05, ASSUMED)
    --frequency     switching frequency in Hz (default 100e3)
    --no-simulation do not measure the two check points on the switched circuit

Assumptions
    The averaged small-signal model of control_core.Plant: ideal switches conducting both ways, a lossless
    inductor, a capacitor with a series resistance, a resistive load. The capacitor's series resistance of
    0.05 Ohm is assumed and describes no product.

Outputs (JSON)
    factored_form       gain, resonance, Q, zero of the capacitor branch, each with the components behind it
    factored_check      the circuit's transfer function against the factored form at several frequencies
    asymptotes          the three straight lines, the reason for each from the circuit, and where they meet
    sensitivity         resonance, Q, zero and gain with L, C, R, r and the input voltage doubled, one at a time
    damping             the two contributions to 1/Q (load, series resistance), Q against the load resistance
    asymptote_error     exact curve minus straight lines at the named frequencies, in dB
    output_impedance    its factored form, the impedance of each of the three branches it is made of, its peak
    line_to_output      the same denominator with another gain
    bode                the curve and its lines from 100 Hz to 100 kHz
    capacitance_steps   the rows of the interactive figure: the corners for seven capacitances
    simulation          two points measured on the switched circuit (no averaging in it), or why they were skipped

Validation performed by the script
    The factored form equals the divider of the circuit at every checked frequency. Resonance and Q computed here
    from the coefficients of the denominator equal those of control_core. The output impedance and the
    line-to-output function have the same denominator. Far from a corner the straight lines and the curve agree.
    Two points of the response are measured on the switched circuit and compared with the averaged model.

Limits
    A small-signal model around one operating point, good well below the switching frequency. A model result,
    not a measurement.

Reproduce
    python labs/power-electronics/control_corners.py
    python labs/power-electronics/control_corners.py --capacitance 220e-6
    python labs/power-electronics/control_corners.py --esr 0.1 --no-simulation
"""
from __future__ import annotations

import argparse
import cmath
import math
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import control_core as core  # noqa: E402

MODEL = "aipe-academy-control-corners-1"
ASSUMED = list(core.ASSUMED)
CHECK_FREQUENCIES = (10.0, 100.0, 1e3, 1.293e3, 5e3, 10e3, 31.8e3, 50e3, 1e6)  # Hz
CAPACITANCE_STEPS = (47e-6, 68e-6, 100e-6, 150e-6, 220e-6, 330e-6, 470e-6)  # F, the steps of the interactive figure
DOUBLED = (("inductance", "L"), ("capacitance", "C"), ("load", "R"), ("esr", "r"), ("v_in", "V_in"))
LOADS = (1.0, 1.5, 2.0, 3.0, 4.8, 7.0, 10.0, 15.0, 20.0, 30.0, 50.0, 70.0, 100.0)  # Ohm
PLOT_RANGE = (100.0, 100e3)  # Hz
SIMULATED = (2e3, 10e3)  # Hz; both divide the default switching frequency
q = core.q


def s_of(frequency: float) -> complex:
    return 2j * math.pi * frequency


def coefficients(plant: core.Plant) -> tuple[float, float]:
    """a1 (s) and a2 (s^2) of the denominator 1 + a1 s + a2 s^2, written down from the circuit.

    The divider of the inductor and of the capacitor branch in parallel with the load is
        (1 + s r C) / (1 + s (L/R + r C) + s^2 L C (1 + r/R)).
    """
    a1 = plant.inductance / plant.load + plant.esr * plant.capacitance
    a2 = plant.inductance * plant.capacitance * (1.0 + plant.esr / plant.load)
    return a1, a2


def corners(plant: core.Plant) -> dict:
    """Resonance (Hz), Q, zero (Hz) and the two parts of 1/Q, from the coefficients alone."""
    a1, a2 = coefficients(plant)
    w0 = 1.0 / math.sqrt(a2)
    from_load = w0 * plant.inductance / plant.load
    from_esr = w0 * plant.esr * plant.capacitance
    return {"resonance": w0 / (2.0 * math.pi), "quality": 1.0 / (w0 * a1), "esr_zero": 1.0 / (2.0 * math.pi * plant.esr * plant.capacitance),
            "from_load": from_load, "from_esr": from_esr}


def shape(plant: core.Plant, frequency: float) -> float:
    """What the zero and the pole pair leave of the straight lines: 1 below both corners, then the slopes."""
    return max(1.0, frequency / plant.esr_zero) / max(1.0, (frequency / plant.resonance) ** 2)


def asymptote(plant: core.Plant, frequency: float) -> float:
    """Magnitude of the straight-line approximation of G_vd, in V."""
    return plant.v_in * shape(plant, frequency)


def impedance_asymptote(plant: core.Plant, frequency: float) -> float:
    """Magnitude of the straight-line approximation of the output impedance, in Ohm."""
    return 2.0 * math.pi * frequency * plant.inductance * shape(plant, frequency)


def factored_impedance(plant: core.Plant, s: complex) -> complex:
    """Output impedance in factored form: the inductor, the zero of the capacitor branch, the same pole pair."""
    w0, wz = 2.0 * math.pi * plant.resonance, 2.0 * math.pi * plant.esr_zero
    return s * plant.inductance * (1.0 + s / wz) / (1.0 + s / (plant.quality * w0) + (s / w0) ** 2)


def peak(function, low: float, high: float) -> tuple[float, float]:
    """Frequency and value of the highest point of a positive function with one hump between two frequencies."""
    a, b = math.log(low), math.log(high)
    ratio = (math.sqrt(5.0) - 1.0) / 2.0
    c, d = b - ratio * (b - a), a + ratio * (b - a)
    for _ in range(120):
        if function(math.exp(c)) > function(math.exp(d)):
            b, d = d, c
            c = b - ratio * (b - a)
        else:
            a, c = c, d
            d = a + ratio * (b - a)
    f = math.exp((a + b) / 2.0)
    return f, function(f)


def error_db(plant: core.Plant, frequency: float) -> float:
    """Exact magnitude of G_vd minus its straight lines, in dB."""
    return core.db(abs(plant.control_to_output(s_of(frequency))) / asymptote(plant, frequency))


def step_row(plant: core.Plant) -> dict:
    """The corners of one plant as the interactive figure shows them."""
    return {"capacitance": q(plant.capacitance, "F"), "resonance": q(plant.resonance, "Hz"), "quality": q(plant.quality, "1"),
            "esr_zero": q(plant.esr_zero, "Hz"), "peak_above_flat_line": q(core.db(plant.quality), "dB"),
            "line_at_100_khz": q(core.db(asymptote(plant, 100e3)), "dB")}


def bode_rows(plant: core.Plant, per_decade: int = 60) -> list[dict]:
    rows = core.sweep(plant.control_to_output, core.log_frequencies(*PLOT_RANGE, per_decade))
    for row in rows:
        row["asymptote_db"] = core.db(asymptote(plant, row["frequency"]))
    return rows


def simulation_check(plant: core.Plant, enabled: bool) -> dict:
    if not enabled:
        return {"executed": False, "skipped": "switched off with --no-simulation"}
    points = []
    for frequency in SIMULATED:
        ratio = plant.frequency / frequency
        if abs(ratio - round(ratio)) > 1e-9 or ratio < 4.0:
            return {"executed": False, "skipped": f"{frequency:g} Hz does not divide the switching frequency of {plant.frequency:g} Hz at least four times"}
        if plant.quality > 20.0:
            return {"executed": False, "skipped": "the resonance of this plant rings too long for the short measurement of this lab"}
        measured = core.measure_switched(plant, frequency)
        model = plant.control_to_output(s_of(frequency))
        points.append({"frequency": q(frequency, "Hz"), "model": q(core.db(abs(model)), "dB"), "switched_circuit": q(core.db(abs(measured)), "dB"),
                       "difference": q(core.db(abs(measured) / abs(model)), "dB"),
                       "phase_difference": q(math.degrees(cmath.phase(measured / model)), "deg")})
    worst = max(abs(p["difference"]["value"]) for p in points)
    return {"executed": True, "method": "the duty cycle of the switched circuit is wobbled by a sine and the output correlated with it (control_core.measure_switched)",
            "points": points, "largest_difference": q(worst, "dB"), "agree_within_half_a_decibel": worst < 0.5}


def analyse(v_in: float = core.V_IN, duty: float = core.DUTY, inductance: float = core.INDUCTANCE, capacitance: float = core.CAPACITANCE,
            load: float = core.LOAD, esr: float = core.ESR, frequency: float = core.FREQUENCY, simulate: bool = True) -> dict:
    core.positive("esr", esr)  # this lab is about the zero the series resistance makes; without it there is none
    plant = core.Plant(v_in=v_in, duty=duty, inductance=inductance, capacitance=capacitance, load=load, frequency=frequency, esr=esr)
    own = corners(plant)
    f0, quality, fz = plant.resonance, plant.quality, plant.esr_zero
    r0 = plant.characteristic_resistance

    # ---- the script checks itself
    for name, mine, theirs in (("resonance", own["resonance"], f0), ("quality", own["quality"], quality), ("zero", own["esr_zero"], fz)):
        if abs(mine / theirs - 1.0) > 1e-12:
            raise ValueError(f"internal check failed: the {name} from the coefficients differs from control_core")
    if abs((own["from_load"] + own["from_esr"]) * quality - 1.0) > 1e-12:
        raise ValueError("internal check failed: the two parts of the damping do not add up to 1/Q")
    check = []
    for f in CHECK_FREQUENCIES:
        s = s_of(f)
        circuit, factored = plant.control_to_output(s), plant.factored_control_to_output(s)
        a1, a2 = coefficients(plant)
        polynomial = plant.v_in * (1.0 + s * plant.esr * plant.capacitance) / (1.0 + a1 * s + a2 * s * s)
        z_circuit, z_factored = plant.output_impedance(s), factored_impedance(plant, s)
        line = plant.line_to_output(s)
        worst = max(abs(factored / circuit - 1.0), abs(polynomial / circuit - 1.0), abs(z_factored / z_circuit - 1.0),
                    abs(line * plant.v_in / (plant.duty * circuit) - 1.0))
        if worst > 1e-9:
            raise ValueError(f"internal check failed: the factored forms differ from the circuit at {f:g} Hz")
        check.append({"frequency": q(f, "Hz"), "circuit": q(core.db(abs(circuit)), "dB"), "factored_form": q(core.db(abs(factored)), "dB"),
                      "phase": q(math.degrees(cmath.phase(circuit)), "deg"), "largest_relative_difference": q(worst, "1")})
    low, high = min(f0, fz), max(f0, fz)
    for f in (low / 1e3, high * 1e3):
        if abs(error_db(plant, f)) > 0.01:
            raise ValueError("internal check failed: far from the corners the straight lines leave the curve")

    # ---- each component doubled, one at a time
    sensitivity = []
    for field, symbol in DOUBLED:
        other = replace(plant, **{field: 2.0 * getattr(plant, field)})
        sensitivity.append({
            "doubled": symbol, "resonance": q(other.resonance, "Hz"), "quality": q(other.quality, "1"), "esr_zero": q(other.esr_zero, "Hz"),
            "gain": q(core.db(other.v_in), "dB"),
            "resonance_ratio": q(other.resonance / f0, "1"), "quality_ratio": q(other.quality / quality, "1"),
            "esr_zero_ratio": q(other.esr_zero / fz, "1"), "gain_change": q(core.db(other.v_in / plant.v_in), "dB"),
        })

    # ---- the output impedance and the curve's highest points
    z_peak_f, z_peak = peak(lambda f: abs(plant.output_impedance(s_of(f))), low / 10.0, high) if quality > 0.5 else (f0, abs(plant.output_impedance(s_of(f0))))
    g_peak_f, g_peak = peak(lambda f: abs(plant.control_to_output(s_of(f))), f0 / 10.0, f0 * 3.0) if quality > 1.0 else (f0, abs(plant.control_to_output(s_of(f0))))
    named = (("a decade below the resonance", f0 / 10.0), ("an octave below the resonance", f0 / 2.0), ("at the resonance", f0),
             ("an octave above the resonance", 2.0 * f0), ("a decade below the zero", fz / 10.0), ("at the zero", fz),
             ("a decade above the zero", 10.0 * fz), ("at 10 kHz", 10e3))
    w0 = 2.0 * math.pi * f0
    # Seen from the output three branches lie in parallel: the inductor, the capacitor with its series resistance, the load.
    branches = {"inductor": lambda f: 2.0 * math.pi * f * plant.inductance,
                "capacitor_branch": lambda f: abs(plant.esr + 1.0 / (s_of(f) * plant.capacitance)), "load": lambda f: plant.load}

    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"v_in": q(plant.v_in, "V"), "duty": q(plant.duty, "1"), "inductance": q(plant.inductance, "H"), "capacitance": q(plant.capacitance, "F"),
                   "load": q(plant.load, "Ohm"), "esr": q(plant.esr, "Ohm"), "frequency": q(plant.frequency, "Hz"),
                   "output_voltage": q(plant.v_out, "V")},
        "factored_form": {
            "expression": "G_vd(s) = G_0 (1 + s/w_z) / (1 + s/(Q w_0) + (s/w_0)^2)",
            "gain": {"value": plant.v_in, "unit": "V", "decibel": q(core.db(plant.v_in), "dB"), "set_by": "the input voltage alone: G_0 = V_in"},
            "resonance": {"value": f0, "unit": "Hz", "set_by": "inductance and capacitance: w_0 = 1 / sqrt(L C (1 + r/R)); load and series resistance move it by less than a per cent here"},
            "quality": {"value": quality, "unit": "1", "decibel": q(core.db(quality), "dB"),
                        "set_by": "the load against the characteristic resistance, and the series resistance: 1/Q = w_0 L / R + w_0 r C"},
            "esr_zero": {"value": fz, "unit": "Hz", "set_by": "the capacitor and its series resistance: w_z = 1 / (r C)"},
            "characteristic_resistance": q(r0, "Ohm"),
            "denominator": {"a1": q(coefficients(plant)[0], "s"), "a2": q(coefficients(plant)[1], "s^2")},
            "poles_are_a_complex_pair": quality > 0.5,
        },
        "factored_check": check,
        "asymptotes": {
            "below_the_resonance": {"slope": q(0.0, "dB/decade"), "level": q(core.db(plant.v_in), "dB"),
                                    "why": "the inductor is a short circuit and the capacitor an open one: the output is the average of the switch node, d V_in"},
            "between_resonance_and_zero": {"slope": q(-40.0, "dB/decade"),
                                           "why": "the inductor (w L) stands above the capacitor (1 / (w C)), which is below the load: the divider is 1 / (w^2 L C)"},
            "above_the_zero": {"slope": q(-20.0, "dB/decade"),
                               "why": "the capacitor is now its series resistance: the divider is r / (w L), which no longer holds the capacitance"},
            "first_corner": q(f0, "Hz"), "second_corner": q(fz, "Hz"),
            "zero_lies_above_the_resonance": fz > f0,
            "line_at_10_khz": q(core.db(asymptote(plant, 10e3)), "dB"),
            "line_at_100_khz": q(core.db(asymptote(plant, 100e3)), "dB"),
        },
        "sensitivity": sensitivity,
        "damping": {
            "from_load": q(own["from_load"], "1"), "from_series_resistance": q(own["from_esr"], "1"),
            "one_over_q": q(1.0 / quality, "1"), "share_of_load": q(own["from_load"] * quality, "1"),
            "quality": q(quality, "1"), "quality_from_load_alone": q(plant.quality_from_load_alone, "1"),
            "quality_from_series_resistance_alone": q(r0 / plant.esr, "1"),
            "load_at_which_both_damp_equally": q(r0 * r0 / plant.esr, "Ohm"),
            "against_load": [{"load": q(r, "Ohm"), "quality": q(replace(plant, load=r).quality, "1"),
                              "from_load_alone": q(r / r0, "1"), "from_series_resistance_alone": q(r0 / plant.esr, "1")} for r in LOADS],
        },
        "asymptote_error": {
            "rows": [{"where": name, "frequency": q(f, "Hz"), "exact": q(core.db(abs(plant.control_to_output(s_of(f)))), "dB"),
                      "straight_lines": q(core.db(asymptote(plant, f)), "dB"), "error": q(error_db(plant, f), "dB"),
                      "phase": q(math.degrees(cmath.phase(plant.control_to_output(s_of(f)))), "deg")} for name, f in named],
            "at_the_resonance": q(error_db(plant, f0), "dB"), "twenty_log_q": q(core.db(quality), "dB"),
            "at_the_zero": q(error_db(plant, fz), "dB"),
            "a_decade_below_the_resonance": q(error_db(plant, f0 / 10.0), "dB"),
            "a_decade_above_the_zero": q(error_db(plant, fz * 10.0), "dB"),
            "highest_point": {"frequency": q(g_peak_f, "Hz"), "magnitude": q(core.db(g_peak), "dB"),
                              "above_the_flat_line": q(core.db(g_peak / plant.v_in), "dB")},
        },
        "output_impedance": {
            "expression": "Z_out(s) = s L (1 + s/w_z) / (1 + s/(Q w_0) + (s/w_0)^2)",
            "at_the_resonance": q(abs(plant.output_impedance(s_of(f0))), "Ohm"),
            "peak": {"frequency": q(z_peak_f, "Hz"), "magnitude": q(z_peak, "Ohm")},
            "corner_of_the_lines": q(w0 * plant.inductance, "Ohm"),
            "q_times_the_corner": q(quality * w0 * plant.inductance, "Ohm"),
            "peak_over_load": q(z_peak / plant.load, "1"),
            "high_frequency_level": q(plant.esr * plant.load / (plant.esr + plant.load), "Ohm"),
            "at_100_hz": q(abs(plant.output_impedance(s_of(100.0))), "Ohm"),
            "at_10_khz": q(abs(plant.output_impedance(s_of(10e3))), "Ohm"),
            "at_100_khz": q(abs(plant.output_impedance(s_of(100e3))), "Ohm"),
            "rows": [{"frequency": q(f, "Hz"), "exact": q(abs(plant.output_impedance(s_of(f))), "Ohm"),
                      "straight_lines": q(impedance_asymptote(plant, f), "Ohm"),
                      **{name: q(function(f), "Ohm") for name, function in branches.items()}}
                     for f in core.log_frequencies(*PLOT_RANGE, 20)],
        },
        "line_to_output": {
            "expression": "G_vg(s) = D (1 + s/w_z) / (1 + s/(Q w_0) + (s/w_0)^2)",
            "gain": {"value": plant.duty, "unit": "1", "decibel": q(core.db(plant.duty), "dB")},
            "note": "The same zero and the same pole pair as G_vd: only the gain differs.",
        },
        "bode": [{"frequency": q(row["frequency"], "Hz"), "magnitude": q(row["magnitude_db"], "dB"), "straight_lines": q(row["asymptote_db"], "dB"),
                  "phase": q(row["phase_deg"], "deg")} for row in bode_rows(plant, 20)],
        "capacitance_steps": [step_row(replace(plant, capacitance=c)) for c in CAPACITANCE_STEPS],
        "simulation": simulation_check(plant, simulate),
        "aipe_tool": {"executed": False, "skipped": "no AIPE tool computes the small-signal transfer functions of a single buck stage; nothing to compare with"},
        "assumptions": ASSUMED,
        "limitations": core.LIMITATIONS + ["Small-signal quantities around one operating point; the averaged model holds well below the switching frequency."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v-in", type=float, default=core.V_IN, help="input voltage in V (default: %(default)s)")
    parser.add_argument("--duty", type=float, default=core.DUTY, help="duty cycle of the upper switch (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=core.INDUCTANCE, help="L in H (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=core.CAPACITANCE, help="C in F (default: %(default)s)")
    parser.add_argument("--load", type=float, default=core.LOAD, help="load resistance in Ohm (default: %(default)s)")
    parser.add_argument("--esr", type=float, default=core.ESR, help="series resistance of the capacitor in Ohm (default: %(default)s, assumed)")
    parser.add_argument("--frequency", type=float, default=core.FREQUENCY, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--no-simulation", action="store_true", help="skip the two points measured on the switched circuit")
    args = parser.parse_args()
    return analyse(args.v_in, args.duty, args.inductance, args.capacitance, args.load, args.esr, args.frequency, simulate=not args.no_simulation)


if __name__ == "__main__":
    core.run_cli(main)
