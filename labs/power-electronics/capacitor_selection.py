"""Lab - Capacitors in a converter: ripple voltage, ripple current, heat, lifetime and voltage.

Purpose
    The two capacitors of the switching cell of the first lesson, as real components. The one at the low-voltage
    port is an output filter: it carries the small triangle of the inductor ripple. The one at the high-voltage port
    is a DC link: it carries the chopped current of the upper switch, less its average, which the source supplies.
    Give the capacitor a series resistance (ESR) and a series inductance (ESL) and find its impedance against
    frequency, the two parts of the ripple voltage, the loss of the ripple current, the temperature of the core, the
    lifetime by the ten-kelvin rule, and what the working voltage leaves of the rated voltage and, for a ceramic
    part, of the capacitance.

Inputs (SI units; every component value is assumed and describes no product)
    --capacitance         C in F (default 100e-6)
    --esr                 equivalent series resistance in Ohm (default 0.06)
    --esl                 equivalent series inductance in H (default 10e-9)
    --thermal-resistance  core to ambient, in K/W (default 40)
    --rated-life          life at the rated temperature, in h (default 5000)
    --rated-temperature   in degrees Celsius (default 105)
    --ambient             ambient temperature, in degrees Celsius (default 65)
    --rated-voltage       in V (default 35)
    --ceramic-nominal, --ceramic-rated-voltage, --ceramic-half-voltage
                          a ceramic part for the comparison: nominal capacitance in F (default 22e-6), rated voltage
                          in V (default 25), and the bias at which half the capacitance is left, in V (default 15)

Assumptions
    The currents are those of the switching-cell lab with its default inputs (24 V, duty cycle 0.5, 4.8 Ohm, 100 kHz,
    150 uH). The source supplies only the average of the current drawn from the high-voltage port. ESR is taken as
    constant over frequency and temperature. The lifetime follows the rule of thumb for aluminium electrolytic
    capacitors: it doubles for every 10 K by which the core is cooler than the rated temperature. The ceramic part
    loses capacitance with bias as C0 / (1 + (V / V_half)^2), an assumed shape that describes no product.

Outputs (JSON)
    impedance         magnitude against frequency, the frequency below which the capacitance rules, the resonance,
                      and the magnitude at the switching frequency
    output_capacitor  RMS and peak-to-peak current, ripple voltage of the charge alone, of the ESR alone, and together
    dc_link_capacitor RMS current, loss, temperature rise and temperature of the core, lifetime, share of the rated
                      voltage in use
    against_esr       the ripple voltages of the output capacitor for a range of ESR values
    against_ambient   core temperature and lifetime of the DC-link capacitor for ambient temperatures from 45 to 95 degrees Celsius
    voltage           the ceramic part: capacitance left at 12 V and at 24 V, and the curve
    waveforms         the two capacitor currents and the output ripple voltage over two periods

Validation performed by the script
    Both capacitor currents average to zero. The RMS values equal those of the switching-cell lab and, for the DC
    link, the capacitor of the boost lab (the same cell read the other way). The ripple of the charge alone equals
    the switching-cell lab's.

Limits
    A calculation with assumed component values, not a measurement and not a selection from a catalogue. ESL is left
    out of the ripple voltage; it adds a spike at each switching edge that depends on the layout.

Reproduce
    python labs/power-electronics/capacitor_selection.py
    python labs/power-electronics/capacitor_selection.py --ambient 85
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import inverter_core as core  # noqa: E402
import switching_cell  # noqa: E402

MODEL = "aipe-academy-capacitor-selection-1"
ESR_STEPS = (0.005, 0.01, 0.02, 0.04, 0.06, 0.1)
AMBIENT_STEPS = (45.0, 55.0, 65.0, 75.0, 85.0, 95.0)
HOURS_PER_YEAR = 8760.0
SAMPLES = 400  # per period
q = core.q


def impedance(frequency: float, capacitance: float, esr: float, esl: float) -> float:
    w = 2.0 * math.pi * frequency
    return math.hypot(esr, w * esl - 1.0 / (w * capacitance))


def triangle(x: float, duty: float, ripple: float) -> float:
    """Alternating part of the inductor current at the share x of the period: the output capacitor's current."""
    return ripple * (x / duty - 0.5) if x < duty else ripple * (0.5 - (x - duty) / (1.0 - duty))


def output_ripple(duty: float, ripple: float, period: float, capacitance: float, esr: float) -> dict:
    """Ripple voltage of the output capacitor: the charge alone, the ESR alone, and the two together (sampled)."""
    charge, v, i = 0.0, [], []
    for k in range(SAMPLES + 1):
        x = k / SAMPLES
        current = triangle(x, duty, ripple)
        if k:
            charge += 0.5 * (i[-1] + current) * period / SAMPLES
        i.append(current)
        v.append(charge / capacitance)
    mean = sum(v[:-1]) / SAMPLES
    v = [value - mean for value in v]
    total = [a + esr * b for a, b in zip(v, i)]
    return {"charge": max(v) - min(v), "esr": esr * ripple, "total": max(total) - min(total),
            "samples": [(k / SAMPLES, i[k], v[k], esr * i[k], total[k]) for k in range(SAMPLES + 1)]}


def lifetime(core_temperature: float, rated_life: float, rated_temperature: float) -> float:
    """The ten-kelvin rule of aluminium electrolytic capacitors, in hours."""
    return rated_life * 2.0 ** ((rated_temperature - core_temperature) / 10.0)


def link_row(ambient: float, loss: float, thermal_resistance: float, rated_life: float, rated_temperature: float) -> dict:
    rise = loss * thermal_resistance
    hours = lifetime(ambient + rise, rated_life, rated_temperature)
    return {"ambient": q(ambient, "degC"), "temperature_rise": q(rise, "K"), "core_temperature": q(ambient + rise, "degC"),
            "lifetime": q(hours, "h"), "lifetime_years": q(hours / HOURS_PER_YEAR, "a"),
            "within_rated_temperature": ambient + rise <= rated_temperature}


def ceramic(bias: float, nominal: float, half_voltage: float) -> float:
    return nominal / (1.0 + (bias / half_voltage) ** 2)


def analyse(capacitance: float = 100e-6, esr: float = 0.06, esl: float = 10e-9, thermal_resistance: float = 40.0, rated_life: float = 5000.0,
            rated_temperature: float = 105.0, ambient: float = 65.0, rated_voltage: float = 35.0, ceramic_nominal: float = 22e-6,
            ceramic_rated_voltage: float = 25.0, ceramic_half_voltage: float = 15.0) -> dict:
    for name, value in (("capacitance", capacitance), ("esr", esr), ("esl", esl), ("thermal-resistance", thermal_resistance), ("rated-life", rated_life),
                        ("rated-voltage", rated_voltage), ("ceramic-nominal", ceramic_nominal), ("ceramic-rated-voltage", ceramic_rated_voltage),
                        ("ceramic-half-voltage", ceramic_half_voltage)):
        core.positive(name, value)
    for name, value in (("rated-temperature", rated_temperature), ("ambient", ambient)):
        core.finite(name, value)
    if ambient < -273.15 or rated_temperature < -273.15:
        raise ValueError("a temperature below absolute zero was given")
    cell = switching_cell.analyse(capacitance=capacitance, simulate=False)
    buck, inputs = cell["buck"], cell["inputs"]
    duty, period, frequency = inputs["duty"]["value"], inputs["period"]["value"], inputs["frequency"]["value"]
    ripple, v_low, v_high = buck["inductor_ripple"]["value"], buck["output_voltage"]["value"], inputs["v_high"]["value"]
    if rated_voltage < v_high:
        raise ValueError(f"rated-voltage must be at least the {v_high:g} V of the DC link")
    # Output capacitor: the triangle of the inductor ripple.
    out = output_ripple(duty, ripple, period, capacitance, esr)
    output_rms = ripple / math.sqrt(12.0)
    if abs(sum(sample[1] for sample in out["samples"][:-1])) > 1e-9 * ripple * SAMPLES:
        raise ValueError("internal check failed: the output capacitor would carry an average current")
    if abs(out["charge"] - buck["capacitor_ripple"]["value"]) > 1e-3 * out["charge"]:
        raise ValueError("internal check failed: the ripple of the charge alone differs from the switching-cell lab")
    # DC-link capacitor: the current of the upper switch less its average.
    upper = buck["upper_position"]
    link_rms = math.sqrt(upper["rms"]["value"] ** 2 - upper["average"]["value"] ** 2)
    loss = link_rms * link_rms * esr
    link = link_row(ambient, loss, thermal_resistance, rated_life, rated_temperature)
    lo, hi, i_in = buck["inductor_current_min"]["value"], buck["inductor_current_max"]["value"], buck["input_current"]["value"]
    link_wave = [(0.0, i_in - lo), (duty, i_in - hi), (duty, i_in), (1.0, i_in)]  # positive: the capacitor is being charged
    mean = sum(0.5 * (a[1] + b[1]) * (b[0] - a[0]) for a, b in zip(link_wave, link_wave[1:]))
    if abs(mean) > 1e-12:
        raise ValueError("internal check failed: the DC-link capacitor would carry an average current")
    corner = 1.0 / (2.0 * math.pi * esr * capacitance)
    resonance = 1.0 / (2.0 * math.pi * math.sqrt(esl * capacitance))
    upper_corner = esr / (2.0 * math.pi * esl)
    decades = [10.0 ** (2.0 + 5.0 * k / 200.0) for k in range(201)]
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"capacitance": q(capacitance, "F"), "esr": q(esr, "Ohm"), "esl": q(esl, "H"), "thermal_resistance": q(thermal_resistance, "K/W"),
                   "rated_life": q(rated_life, "h"), "rated_temperature": q(rated_temperature, "degC"), "ambient": q(ambient, "degC"),
                   "rated_voltage": q(rated_voltage, "V"), "switching_frequency": q(frequency, "Hz"),
                   "note": "Every component value is assumed and describes no product."},
        "impedance": {
            "at_switching_frequency": q(impedance(frequency, capacitance, esr, esl), "Ohm"),
            "reactance_of_the_capacitance_at_switching_frequency": q(1.0 / (2.0 * math.pi * frequency * capacitance), "Ohm"),
            "capacitance_rules_below": q(corner, "Hz"), "resonance": q(resonance, "Hz"), "inductance_rules_above": q(upper_corner, "Hz"),
            # With a small series resistance the two corners cross: there is no resistive stretch, only a resonance.
            "has_a_resistive_stretch": corner < upper_corner,
            "curve": [{"frequency": q(f, "Hz"), "magnitude": q(impedance(f, capacitance, esr, esl), "Ohm"),
                       "capacitance_alone": q(1.0 / (2.0 * math.pi * f * capacitance), "Ohm")} for f in decades],
        },
        "output_capacitor": {
            "dc_voltage": q(v_low, "V"), "current_rms": q(output_rms, "A"), "current_peak_to_peak": q(ripple, "A"),
            "ripple_of_the_charge_alone": q(out["charge"], "V"), "ripple_of_the_esr_alone": q(out["esr"], "V"), "ripple_voltage": q(out["total"], "V"),
            "loss": q(output_rms * output_rms * esr, "W"),
        },
        "dc_link_capacitor": {
            "dc_voltage": q(v_high, "V"), "current_rms": q(link_rms, "A"), "loss": q(loss, "W"), **{k: link[k] for k in link if k != "ambient"},
            "share_of_rated_voltage": q(v_high / rated_voltage, "1"),
        },
        "against_esr": [{"esr": q(r, "Ohm"), "ripple_of_the_charge_alone": q(o["charge"], "V"), "ripple_of_the_esr_alone": q(o["esr"], "V"),
                         "ripple_voltage": q(o["total"], "V")} for r in ESR_STEPS for o in [output_ripple(duty, ripple, period, capacitance, r)]],
        "against_ambient": [link_row(t, loss, thermal_resistance, rated_life, rated_temperature) for t in AMBIENT_STEPS],
        "voltage": {
            "ceramic_nominal": q(ceramic_nominal, "F"), "ceramic_rated_voltage": q(ceramic_rated_voltage, "V"), "half_capacitance_at": q(ceramic_half_voltage, "V"),
            "at_the_output": {"bias": q(v_low, "V"), "capacitance": q(ceramic(v_low, ceramic_nominal, ceramic_half_voltage), "F"),
                              "share_of_nominal": q(ceramic(v_low, 1.0, ceramic_half_voltage), "1")},
            "at_the_dc_link": {"bias": q(v_high, "V"), "capacitance": q(ceramic(v_high, ceramic_nominal, ceramic_half_voltage), "F"),
                               "share_of_nominal": q(ceramic(v_high, 1.0, ceramic_half_voltage), "1"),
                               "share_of_rated_voltage": q(v_high / ceramic_rated_voltage, "1")},
            "curve": [{"bias": q(b, "V"), "share_of_nominal": q(ceramic(b, 1.0, ceramic_half_voltage), "1")}
                      for b in [ceramic_rated_voltage * k / 100.0 for k in range(101)]],
            "note": "The shape of the curve is assumed and describes no product; a real part is read from its maker's data.",
        },
        "waveforms": {
            "output_capacitor": [{"period": q(k + x, "1"), "current": q(i, "A"), "charge_part": q(vc, "V"), "esr_part": q(ve, "V"), "ripple_voltage": q(vt, "V")}
                                 for k in range(2) for x, i, vc, ve, vt in out["samples"][::4]],
            "dc_link_capacitor": [{"period": q(k + x, "1"), "current": q(i, "A")} for k in range(2) for x, i in link_wave],
        },
        "assumptions": ["Currents of the switching-cell lab with its default inputs; the source supplies only the average input current.",
                        "Constant ESR; ten-kelvin rule for the lifetime; assumed bias curve of the ceramic part.",
                        "Every component value is assumed and describes no product."],
        "limitations": ["A calculation with assumed component values, not a measurement; ESL is left out of the ripple voltage."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--capacitance", type=float, default=100e-6, help="C in F (default: %(default)s)")
    parser.add_argument("--esr", type=float, default=0.06, help="series resistance in Ohm, assumed (default: %(default)s)")
    parser.add_argument("--esl", type=float, default=10e-9, help="series inductance in H, assumed (default: %(default)s)")
    parser.add_argument("--thermal-resistance", type=float, default=40.0, help="core to ambient in K/W, assumed (default: %(default)s)")
    parser.add_argument("--rated-life", type=float, default=5000.0, help="life at the rated temperature in h, assumed (default: %(default)s)")
    parser.add_argument("--rated-temperature", type=float, default=105.0, help="in degrees Celsius (default: %(default)s)")
    parser.add_argument("--ambient", type=float, default=65.0, help="ambient temperature in degrees Celsius (default: %(default)s)")
    parser.add_argument("--rated-voltage", type=float, default=35.0, help="in V (default: %(default)s)")
    parser.add_argument("--ceramic-nominal", type=float, default=22e-6, help="nominal capacitance of the ceramic part in F (default: %(default)s)")
    parser.add_argument("--ceramic-rated-voltage", type=float, default=25.0, help="in V (default: %(default)s)")
    parser.add_argument("--ceramic-half-voltage", type=float, default=15.0, help="bias that leaves half the capacitance, in V, assumed (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.capacitance, args.esr, args.esl, args.thermal_resistance, args.rated_life, args.rated_temperature, args.ambient,
                   args.rated_voltage, args.ceramic_nominal, args.ceramic_rated_voltage, args.ceramic_half_voltage)


if __name__ == "__main__":
    core.run_cli(main)
