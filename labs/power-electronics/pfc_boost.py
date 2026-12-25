"""Lab - Power factor correction: a boost stage behind the diode bridge draws a sinusoidal current.

Purpose
    The diode bridge of the lesson before, 230 V and 50 Hz with a load of 1 kW, now followed by a boost converter
    that regulates 400 V. The duty cycle follows the rectified line voltage so that the inductor current is a
    rectified sine in phase with it. See the duty cycle, the inductor ripple and the power over a line period, the
    100 Hz ripple the output capacitor must take, and what keeps the power factor below one: the capacitor of the
    input filter, the switching ripple, discontinuous conduction at light load, and the ripple of the output
    voltage that the voltage loop passes on to the current.

Inputs (SI units)
    --voltage             RMS line voltage in V (default 230)
    --frequency           line frequency in Hz (default 50)
    --v-out               regulated output voltage in V (default 400)
    --power               output power in W (default 1000)
    --inductance          boost inductor in H (default 500e-6)
    --capacitance         output capacitor in F (default 470e-6)
    --switching-frequency in Hz (default 100e3)
    --filter-capacitance  capacitor across the line in the input filter, in F (default 1e-6)

Assumptions
    Ideal switch, diode, inductor and capacitors, no loss. The current loop is ideal: the average of the inductor
    current over a switching period follows its reference exactly. The line voltage does not change within a
    switching period. The output voltage is taken as constant where the duty cycle is computed. Component values
    are assumed, of ordinary size for this power.

Outputs (JSON)
    line           peak line voltage and current, the sine current for this power
    duty           duty cycle at the crest and at the zero crossing
    inductor       largest ripple and where it occurs, ripple at the crest, RMS of the ripple over a line period
    conduction     the power below which the current becomes discontinuous near the zero crossings, and the share
                   of the half period in which it is
    output         average diode current, 100 Hz ripple of the output voltage, RMS current of the capacitor
    stress         peak and RMS current of the switch, voltages
    power_factor   with the filter capacitor; with the switching ripple unfiltered; the third harmonic caused by
                   the output ripple in the voltage loop
    against_power  conduction share, ripple and power factor for a range of loads
    waveforms      line voltage, duty cycle, average current, ripple envelope and power over a half line period
    simulation     the inductor current switched period by period, compared with the formulas

Validation performed by the script
    The inductor current is stepped through every switching period of a half line period with the duty cycle of an
    ideal current loop: its average follows the sine, its ripple matches the formula, and the capacitor voltage,
    integrated from the diode current, shows the 100 Hz ripple of the formula.

Limits
    A calculation on ideal elements with assumed values, not a measurement. No current-sensing error, no delay, no
    zero-crossing distortion of a real controller, no loss.

Reproduce
    python labs/power-electronics/pfc_boost.py
    python labs/power-electronics/pfc_boost.py --power 300
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import inverter_core as core  # noqa: E402
import rectifier_diode  # noqa: E402

MODEL = "aipe-academy-pfc-boost-1"
POWERS = (100.0, 200.0, 300.0, 500.0, 750.0, 1000.0)
q = core.q


def point(voltage: float, frequency: float, v_out: float, power: float, inductance: float, f_sw: float, c_filter: float) -> dict:
    peak, w = math.sqrt(2.0) * voltage, 2.0 * math.pi * frequency
    i_peak = math.sqrt(2.0) * power / voltage
    ratio = peak / v_out

    def ripple(theta: float) -> float:          # peak-to-peak inductor ripple in continuous conduction
        v = peak * abs(math.sin(theta))
        return v * (1.0 - v / v_out) / (inductance * f_sw)

    # Continuous conduction needs the average current to exceed half the ripple: I sin > V sin (1 - V sin / Vo) / (2 L f).
    critical_power = voltage * voltage / (2.0 * inductance * f_sw)
    need = (1.0 - 2.0 * inductance * f_sw * i_peak / peak) / ratio      # discontinuous while sin(theta) is below this
    if need <= 0.0:
        dcm_share, dcm_angle = 0.0, 0.0
    elif need >= 1.0:
        dcm_share, dcm_angle = 1.0, math.pi / 2.0
    else:
        dcm_angle = math.asin(need)
        dcm_share = 2.0 * dcm_angle / math.pi
    steps = 2000
    ripple_ms = sum(ripple((k + 0.5) * math.pi / steps) ** 2 / 12.0 for k in range(steps)) / steps
    line_rms = power / voltage
    i_filter = w * c_filter * voltage
    return {"peak": peak, "w": w, "i_peak": i_peak, "ratio": ratio, "ripple": ripple, "critical_power": critical_power,
            "dcm_share": dcm_share, "dcm_angle": dcm_angle, "ripple_rms": math.sqrt(ripple_ms), "line_rms": line_rms,
            "i_filter": i_filter, "pf_filter": line_rms / math.hypot(line_rms, i_filter),
            "pf_ripple": line_rms / math.hypot(line_rms, math.sqrt(ripple_ms))}


def simulate(voltage: float, frequency: float, v_out: float, power: float, inductance: float, capacitance: float, f_sw: float) -> dict:
    """Step the inductor current through the switching periods of one half line period, the duty cycle chosen in each
    so that the current ends half a ripple below the sine; integrate the capacitor charge from the diode current."""
    peak, w = math.sqrt(2.0) * voltage, 2.0 * math.pi * frequency
    i_peak, period = math.sqrt(2.0) * power / voltage, 1.0 / f_sw
    count = round(f_sw / (2.0 * frequency))
    load = power / v_out
    current = 0.0                    # inductor current at the start of a period (its valley)
    charge, charges = 0.0, []
    worst_average, worst_ripple, pairs = 0.0, 0.0, 0
    for k in range(count):
        t = k * period
        v = peak * math.sin(w * (t + 0.5 * period))
        target = i_peak * math.sin(w * (t + 0.5 * period))
        # The loop sets the duty cycle so that the valley at the end of the period lies half a ripple below the sine there:
        # end = current + [v d - (v_out - v)(1 - d)] T / L, solved for d.
        v_next = peak * math.sin(w * (t + 1.5 * period))
        wanted = i_peak * math.sin(w * (t + period)) - 0.5 * v_next * (1.0 - v_next / v_out) / (inductance * f_sw)
        duty = ((max(wanted, 0.0) - current) * inductance / period + (v_out - v)) / v_out
        duty = min(max(duty, 0.0), 1.0)
        top = current + v * duty * period / inductance
        end = max(top - (v_out - v) * (1.0 - duty) * period / inductance, 0.0)
        average = current * duty + 0.5 * (top - current) * duty + 0.5 * (top + end) * (1.0 - duty)
        diode_charge = 0.5 * (top + end) * (1.0 - duty) * period
        charge += diode_charge - load * period
        charges.append(charge)
        if 0.2 < w * t / math.pi < 0.8:     # away from the zero crossings, where the current is continuous and the sine well resolved
            worst_average = max(worst_average, abs(average / target - 1.0))
            expected = v * (1.0 - v / v_out) / (inductance * f_sw)
            worst_ripple = max(worst_ripple, abs((top - current) / expected - 1.0))
            pairs += 1
        current = end
    swing = (max(charges) - min(charges)) / capacitance
    return {"periods": count, "compared": pairs, "largest_error_of_the_average": q(worst_average, "1"), "largest_error_of_the_ripple": q(worst_ripple, "1"),
            "output_ripple": q(swing, "V"), "output_ripple_formula": q(power / (w * capacitance * v_out), "V")}


def analyse(voltage: float = 230.0, frequency: float = 50.0, v_out: float = 400.0, power: float = 1000.0, inductance: float = 500e-6,
            capacitance: float = 470e-6, switching_frequency: float = 100e3, filter_capacitance: float = 1e-6, simulate_circuit: bool = True) -> dict:
    for name, value in (("voltage", voltage), ("frequency", frequency), ("v-out", v_out), ("power", power), ("inductance", inductance),
                        ("capacitance", capacitance), ("switching-frequency", switching_frequency), ("filter-capacitance", filter_capacitance)):
        core.positive(name, value)
    if v_out <= math.sqrt(2.0) * voltage:
        raise ValueError(f"v-out must exceed the peak of the line voltage, {math.sqrt(2.0) * voltage:.0f} V: a boost stage cannot step down")
    if switching_frequency < 200.0 * frequency:
        raise ValueError("switching-frequency must be at least 200 times the line frequency for the line voltage to stand still within a period")
    p = point(voltage, frequency, v_out, power, inductance, switching_frequency, filter_capacitance)
    peak, w, i_peak, ratio = p["peak"], p["w"], p["i_peak"], p["ratio"]
    theta_max = math.asin(min(1.0, 0.5 / ratio))
    ripple_out = power / (w * capacitance * v_out)                  # peak to peak, at twice the line frequency
    relative = 0.5 * ripple_out / v_out
    switch_ms = i_peak * i_peak * (0.5 - 4.0 * ratio / (3.0 * math.pi))
    sim = simulate(voltage, frequency, v_out, power, inductance, capacitance, switching_frequency) if simulate_circuit else {"skipped": "not requested"}
    if simulate_circuit and power >= p["critical_power"]:
        if max(sim["largest_error_of_the_average"]["value"], sim["largest_error_of_the_ripple"]["value"]) > 0.02:
            raise ValueError("internal check failed: the stepped inductor current does not follow the sine")
        if abs(sim["output_ripple"]["value"] / ripple_out - 1.0) > 0.03:
            raise ValueError("internal check failed: the stepped capacitor voltage does not show the ripple of the formula")
    bridge = rectifier_diode.single_phase(voltage, frequency, power, 1000e-6)

    def row(load: float) -> dict:
        r = point(voltage, frequency, v_out, load, inductance, switching_frequency, filter_capacitance)
        return {"power": q(load, "W"), "line_current_rms": q(r["line_rms"], "A"), "peak_current": q(r["i_peak"], "A"),
                "discontinuous_share": q(r["dcm_share"], "1"), "discontinuous_until": q(math.degrees(r["dcm_angle"]), "deg"),
                "ripple_at_the_crest_over_peak": q(r["ripple"](math.pi / 2.0) / r["i_peak"], "1"),
                "power_factor_with_filter_capacitor": q(r["pf_filter"], "1")}

    waves = []
    for k in range(181):
        theta = math.pi * k / 180.0
        v = peak * math.sin(theta)
        average, swing = i_peak * math.sin(theta), p["ripple"](theta)
        if average >= 0.5 * swing:                       # continuous: the ripple rides on the average
            low, high = average - 0.5 * swing, average + 0.5 * swing
        else:                                            # discontinuous: a triangle from zero whose average is the reference
            on = math.sqrt(2.0 * inductance * average * (v_out - v) * switching_frequency / (v * v_out)) if v > 0.0 else 0.0
            low, high = 0.0, v * on / (inductance * switching_frequency)
        waves.append({"valley": q(low, "A"), "crest": q(high, "A"),"angle": q(math.degrees(theta), "deg"), "line_voltage": q(v, "V"), "duty": q(1.0 - v / v_out, "1"),
                      "current": q(i_peak * math.sin(theta), "A"), "ripple": q(p["ripple"](theta), "A"), "power": q(2.0 * power * math.sin(theta) ** 2, "W"),
                      "output_ripple": q(-0.5 * ripple_out * math.sin(2.0 * theta), "V")})
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"voltage": q(voltage, "V"), "frequency": q(frequency, "Hz"), "v_out": q(v_out, "V"), "power": q(power, "W"),
                   "inductance": q(inductance, "H"), "capacitance": q(capacitance, "F"), "switching_frequency": q(switching_frequency, "Hz"),
                   "filter_capacitance": q(filter_capacitance, "F"), "note": "Component values are assumed and describe no product."},
        "line": {"peak_voltage": q(peak, "V"), "current_rms": q(p["line_rms"], "A"), "peak_current": q(i_peak, "A"),
                 "peak_power": q(2.0 * power, "W"), "power_ripple_frequency": q(2.0 * frequency, "Hz")},
        "duty": {"at_the_crest": q(1.0 - ratio, "1"), "at_the_zero_crossing": q(1.0, "1"), "formula": "d = 1 - |v_line| / V_out"},
        "inductor": {"largest_ripple": q(v_out / (4.0 * inductance * switching_frequency), "A"), "largest_ripple_at": q(math.degrees(theta_max), "deg"),
                     "largest_ripple_at_line_voltage": q(0.5 * v_out, "V"), "ripple_at_the_crest": q(p["ripple"](math.pi / 2.0), "A"),
                     "peak_current": q(i_peak + 0.5 * p["ripple"](math.pi / 2.0), "A"), "ripple_rms_over_the_line_period": q(p["ripple_rms"], "A"),
                     "slope_needed_at_the_zero_crossing": q(w * i_peak, "A/s")},
        "conduction": {"continuous_everywhere_above": q(p["critical_power"], "W"), "discontinuous_share": q(p["dcm_share"], "1"),
                       "discontinuous_until": q(math.degrees(p["dcm_angle"]), "deg")},
        "output": {"diode_average_current": q(power / v_out, "A"), "ripple": q(ripple_out, "V"), "ripple_frequency": q(2.0 * frequency, "Hz"),
                   "ripple_relative_amplitude": q(relative, "1"), "capacitor_rms_current_at_twice_line_frequency": q(power / (math.sqrt(2.0) * v_out), "A"),
                   "energy_swing": q(power / w, "J")},
        "stress": {"switch_voltage": q(v_out, "V"), "switch_rms_current": q(math.sqrt(switch_ms), "A"),
                   "diode_rms_current": q(math.sqrt(0.5 * i_peak * i_peak - switch_ms), "A"), "inductor_rms_current": q(i_peak / math.sqrt(2.0), "A")},
        "power_factor": {"filter_capacitor_current": q(p["i_filter"], "A"), "with_filter_capacitor": q(p["pf_filter"], "1"),
                         "with_unfiltered_switching_ripple": q(p["pf_ripple"], "1"),
                         "third_harmonic_if_the_loop_passes_the_output_ripple": q(0.5 * relative, "1"),
                         "bridge_with_capacitor_alone": q(bridge["power_factor"], "1"), "bridge_with_capacitor_alone_rms_current": q(bridge["rms"], "A"),
                         "bridge_with_capacitor_alone_peak_current": q(bridge["peak_current"], "A")},
        "against_power": [row(load) for load in POWERS],
        "waveforms": waves,
        "simulation": sim,
        "assumptions": ["Ideal elements, no loss; an ideal current loop; the line voltage constant within a switching period.",
                        "Component values are assumed and describe no product."],
        "limitations": ["A calculation on ideal elements, not a measurement; a real controller adds delay and distortion near the zero crossings."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--voltage", type=float, default=230.0, help="RMS line voltage in V (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=50.0, help="line frequency in Hz (default: %(default)s)")
    parser.add_argument("--v-out", type=float, default=400.0, help="output voltage in V (default: %(default)s)")
    parser.add_argument("--power", type=float, default=1000.0, help="output power in W (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=500e-6, help="boost inductor in H (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=470e-6, help="output capacitor in F (default: %(default)s)")
    parser.add_argument("--switching-frequency", type=float, default=100e3, help="in Hz (default: %(default)s)")
    parser.add_argument("--filter-capacitance", type=float, default=1e-6, help="input filter capacitor in F (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.voltage, args.frequency, args.v_out, args.power, args.inductance, args.capacitance, args.switching_frequency, args.filter_capacitance)


if __name__ == "__main__":
    core.run_cli(main)
