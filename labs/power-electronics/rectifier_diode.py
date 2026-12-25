"""Lab - Diode rectifiers: a single-phase bridge with a capacitor, a three-phase bridge with a smoothing inductor.

Purpose
    Predict what a diode bridge delivers and what it draws. Single-phase, 230 V and 50 Hz, with a capacitor and a
    load of constant power behind it: DC voltage and its ripple, the short current pulses that recharge the
    capacitor, their harmonics and the power factor. Three-phase, 400 V, with a large inductor on the DC side: the
    six-pulse DC voltage, the current blocks in the lines, their harmonics and the power factor. See how a larger
    capacitor trades ripple against current peak and power factor.

Inputs (SI units)
    --voltage       RMS voltage of the single-phase source in V (default 230)
    --frequency     line frequency in Hz (default 50)
    --power         power of the single-phase load in W (default 1000)
    --capacitance   capacitor behind the single-phase bridge in F (default 1000e-6)
    --line-voltage  RMS line-to-line voltage of the three-phase source in V (default 400)
    --power-three   power of the three-phase load in W (default 10000)

Assumptions
    Ideal diodes and a source without impedance. Single-phase: the load draws constant power, as a converter behind
    the capacitor does; while a pair of diodes conducts, the capacitor voltage is the rectified source voltage.
    Three-phase: the inductor is large enough for a constant DC current, and commutation takes no time.

Outputs (JSON)
    single_phase   peak, lowest and average DC voltage, ripple, conduction interval, peak and RMS input current,
                   fundamental, displacement and distortion factor, power factor, total harmonic distortion
    harmonics      the odd harmonics of the single-phase input current up to the 15th, relative to the fundamental
    against_capacitance  the same key figures for a range of capacitors
    inductive      the single-phase bridge with a constant DC current instead of a capacitor, for comparison
    three_phase    average and ripple of the DC voltage, DC current, line current, harmonics, power factor
    waveforms      source voltage, capacitor voltage and input current of the single-phase bridge over one period;
                   line voltages, DC voltage and one line current of the three-phase bridge

Validation performed by the script
    The energy drawn from the source in a half period equals the energy delivered to the load. The capacitor voltage
    at the end of the discharge equals the source voltage at the start of the next conduction. The harmonics of the
    three-phase line current, integrated numerically, match the closed form 1/n.

Limits
    A calculation on ideal elements, not a measurement. Any real source has inductance, which widens and lowers the
    single-phase current pulse and makes commutation in the three-phase bridge take time.

Reproduce
    python labs/power-electronics/rectifier_diode.py
    python labs/power-electronics/rectifier_diode.py --capacitance 470e-6
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import inverter_core as core  # noqa: E402

MODEL = "aipe-academy-diode-rectifiers-1"
CAPACITORS = (220e-6, 330e-6, 470e-6, 680e-6, 1000e-6, 1500e-6, 2200e-6)
ORDERS = (1, 3, 5, 7, 9, 11, 13, 15)
STEPS = 4000
q = core.q


def bisect(func, lo: float, hi: float) -> float:
    f_lo = func(lo)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if (func(mid) > 0.0) == (f_lo > 0.0):
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def single_phase(voltage: float, frequency: float, power: float, capacitance: float) -> dict:
    """Steady state of the bridge with capacitor and constant-power load. Angles in radians within one half period."""
    peak, w = math.sqrt(2.0) * voltage, 2.0 * math.pi * frequency

    def current(theta: float) -> float:        # input current while the diodes conduct: capacitor plus load
        return w * capacitance * peak * math.cos(theta) + power / (peak * math.sin(theta))

    # Conduction ends after the crest, where the current through the diodes has fallen to zero.
    # (Close to the zero crossing a load of constant power would ask for an unbounded current; the root after the crest is meant.)
    if current(0.75 * math.pi) >= 0.0:
        raise ValueError("capacitance is too small for this power: the capacitor voltage would follow the source down to zero")
    end = bisect(current, math.pi / 2.0, 0.75 * math.pi)
    v_end = peak * math.sin(end)

    def discharged(theta: float) -> float:     # capacitor voltage at the angle theta of the next half period, minus the source
        squared = v_end * v_end - 2.0 * power * (theta + math.pi - end) / (w * capacitance)
        return (math.sqrt(squared) if squared > 0.0 else 0.0) - peak * math.sin(theta)

    if discharged(1e-9) <= 0.0:
        raise ValueError("capacitance is too small for this power: the capacitor is empty before the source returns")
    start = bisect(discharged, 1e-9, math.pi / 2.0)
    v_start = peak * math.sin(start)
    span = (end - start) / STEPS
    angles = [start + (k + 0.5) * span for k in range(STEPS)]
    values = [current(a) for a in angles]
    charge_energy = sum(peak * math.sin(a) * i for a, i in zip(angles, values)) * span / w      # J per half period
    mean_square = sum(i * i for i in values) * span / math.pi
    harmonics = {}
    for n in ORDERS:   # half-wave symmetry: only odd orders, and a half period suffices
        a_n = 2.0 / math.pi * sum(i * math.cos(n * a) for a, i in zip(angles, values)) * span
        b_n = 2.0 / math.pi * sum(i * math.sin(n * a) for a, i in zip(angles, values)) * span
        harmonics[n] = (math.hypot(a_n, b_n), math.atan2(a_n, b_n))
    rms = math.sqrt(mean_square)
    fundamental = harmonics[1][0] / math.sqrt(2.0)
    # Average of the capacitor voltage over a half period: source during conduction, square-root curve in between.
    conducting = sum(peak * math.sin(a) for a in angles) * span
    gap = math.pi - end + start
    resting = sum(math.sqrt(v_end * v_end - 2.0 * power * ((k + 0.5) * gap / STEPS) / (w * capacitance)) for k in range(STEPS)) * gap / STEPS
    return {
        "peak": peak, "w": w, "start": start, "end": end, "v_start": v_start, "v_end": v_end, "current": current,
        "average": (conducting + resting) / math.pi, "ripple": peak - v_start, "peak_current": max(values + [current(start)]),
        "rms": rms, "fundamental": fundamental, "displacement": math.cos(harmonics[1][1]), "distortion": fundamental / rms,
        "power_factor": power / (voltage * rms), "thd": math.sqrt(max(rms * rms - fundamental * fundamental, 0.0)) / fundamental,
        "harmonics": harmonics, "energy_in": charge_energy, "energy_out": power / (2.0 * frequency),
        "crest": peak, "apparent": voltage * rms, "capacitance": capacitance, "power": power,
    }


def summary(s: dict, capacitance: float) -> dict:
    return {
        "capacitance": q(capacitance, "F"), "peak_voltage": q(s["peak"], "V"), "lowest_voltage": q(s["v_start"], "V"),
        "average_voltage": q(s["average"], "V"), "ripple": q(s["ripple"], "V"), "ripple_share": q(s["ripple"] / s["peak"], "1"),
        "conduction_start": q(math.degrees(s["start"]), "deg"), "conduction_end": q(math.degrees(s["end"]), "deg"),
        "conduction_time": q((s["end"] - s["start"]) / s["w"], "s"), "conduction_share": q((s["end"] - s["start"]) / math.pi, "1"),
        "peak_current": q(s["peak_current"], "A"), "rms_current": q(s["rms"], "A"), "fundamental_rms": q(s["fundamental"], "A"),
        "displacement_factor": q(s["displacement"], "1"), "distortion_factor": q(s["distortion"], "1"),
        "power_factor": q(s["power_factor"], "1"), "total_harmonic_distortion": q(s["thd"], "1"), "apparent_power": q(s["apparent"], "VA"),
    }


def three_phase(line_voltage: float, power: float) -> dict:
    peak = math.sqrt(2.0) * line_voltage                      # the bridge rides on the crests of the line voltages
    average = 3.0 * peak / math.pi
    lowest = peak * math.cos(math.pi / 6.0)
    i_dc = power / average
    rms = math.sqrt(2.0 / 3.0) * i_dc
    fundamental = math.sqrt(6.0) / math.pi * i_dc
    # Numerical check of the harmonics of the 120-degree blocks.
    steps = 6000
    orders = (1, 5, 7, 11, 13, 17, 19)
    found = {}
    for n in orders:
        b_n = 0.0
        for k in range(steps):
            theta = (k + 0.5) * 2.0 * math.pi / steps
            x = theta % (2.0 * math.pi)
            block = 1.0 if math.pi / 6.0 < x < 5.0 * math.pi / 6.0 else -1.0 if 7.0 * math.pi / 6.0 < x < 11.0 * math.pi / 6.0 else 0.0
            b_n += block * math.sin(n * theta)
        found[n] = abs(b_n) * 2.0 / steps
    worst = max(abs(found[n] / found[1] - 1.0 / n) for n in orders)
    if worst > 2e-3:
        raise ValueError("internal check failed: the harmonics of the current blocks are not 1/n")
    phase_rms = line_voltage / math.sqrt(3.0)
    return {
        "average_voltage": q(average, "V"), "peak_voltage": q(peak, "V"), "lowest_voltage": q(lowest, "V"),
        "ripple": q(peak - lowest, "V"), "ripple_share": q((peak - lowest) / peak, "1"), "ripple_frequency_multiple": 6,
        "average_over_line_rms": q(average / line_voltage, "1"),
        "dc_current": q(i_dc, "A"), "line_current_rms": q(rms, "A"), "line_current_fundamental_rms": q(fundamental, "A"),
        "conduction_per_diode": q(120.0, "deg"),
        "harmonics": [{"order": n, "relative_to_fundamental": q(1.0 / n, "1"), "integrated": q(found[n] / found[1], "1")} for n in orders],
        "total_harmonic_distortion": q(math.sqrt(rms * rms - fundamental * fundamental) / fundamental, "1"),
        "displacement_factor": q(1.0, "1"), "distortion_factor": q(fundamental / rms, "1"),
        "power_factor": q(power / (3.0 * phase_rms * rms), "1"),
        "diode_average_current": q(i_dc / 3.0, "A"), "diode_reverse_voltage": q(peak, "V"),
    }


def inductive_single(voltage: float, power: float) -> dict:
    """The single-phase bridge with a constant DC current: a square-wave input current."""
    peak = math.sqrt(2.0) * voltage
    average = 2.0 * peak / math.pi
    i_dc = power / average
    fundamental = 2.0 * math.sqrt(2.0) / math.pi * i_dc
    return {"average_voltage": q(average, "V"), "dc_current": q(i_dc, "A"), "input_current_rms": q(i_dc, "A"),
            "fundamental_rms": q(fundamental, "A"), "power_factor": q(fundamental / i_dc, "1"),
            "total_harmonic_distortion": q(math.sqrt(i_dc * i_dc - fundamental * fundamental) / fundamental, "1"),
            "third_harmonic": q(1.0 / 3.0, "1")}


def waveform_single(s: dict, points: int = 361) -> list[dict]:
    rows = []
    for k in range(points):
        theta = 2.0 * math.pi * k / (points - 1)
        x = theta % math.pi
        sign = 1.0 if theta % (2.0 * math.pi) < math.pi else -1.0
        source = s["peak"] * math.sin(theta)
        if s["start"] <= x <= s["end"]:
            v_c, i = s["peak"] * math.sin(x), sign * s["current"](x)
        else:
            since = x - s["end"] if x > s["end"] else x + math.pi - s["end"]
            v_c, i = math.sqrt(s["v_end"] ** 2 - 2.0 * s["power"] * since / (s["w"] * s["capacitance"])), 0.0
        rows.append({"angle": q(math.degrees(theta), "deg"), "source_voltage": q(source, "V"), "capacitor_voltage": q(v_c, "V"), "input_current": q(i, "A")})
    return rows


def waveform_three(line_voltage: float, i_dc: float, points: int = 361) -> list[dict]:
    phase_peak = math.sqrt(2.0) * line_voltage / math.sqrt(3.0)
    rows = []
    for k in range(points):
        theta = 2.0 * math.pi * k / (points - 1)
        phases = [phase_peak * math.sin(theta - shift) for shift in core.PHASE_LAGS]
        top, bottom = max(phases), min(phases)
        current = i_dc if phases[0] == top else -i_dc if phases[0] == bottom else 0.0
        rows.append({"angle": q(math.degrees(theta), "deg"), "phase_a": q(phases[0], "V"), "phase_b": q(phases[1], "V"), "phase_c": q(phases[2], "V"),
                     "dc_voltage": q(top - bottom, "V"), "line_current_a": q(current, "A")})
    return rows


def analyse(voltage: float = 230.0, frequency: float = 50.0, power: float = 1000.0, capacitance: float = 1000e-6,
            line_voltage: float = 400.0, power_three: float = 10000.0) -> dict:
    for name, value in (("voltage", voltage), ("frequency", frequency), ("power", power), ("capacitance", capacitance),
                        ("line-voltage", line_voltage), ("power-three", power_three)):
        core.positive(name, value)
    s = single_phase(voltage, frequency, power, capacitance)
    if abs(s["energy_in"] / s["energy_out"] - 1.0) > 1e-4:
        raise ValueError("internal check failed: the energy drawn in a half period differs from the energy delivered")
    rows = []
    for c in CAPACITORS:
        try:
            rows.append(summary(single_phase(voltage, frequency, power, c), c))
        except ValueError:
            continue
    three = three_phase(line_voltage, power_three)
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"voltage": q(voltage, "V"), "frequency": q(frequency, "Hz"), "power": q(power, "W"), "capacitance": q(capacitance, "F"),
                   "line_voltage": q(line_voltage, "V"), "power_three": q(power_three, "W")},
        "single_phase": {**summary(s, capacitance),
                         "sine_current_for_the_same_power": q(power / voltage, "A"),
                         "energy_per_half_period": q(s["energy_out"], "J"), "energy_drawn_per_half_period": q(s["energy_in"], "J")},
        "harmonics": [{"order": n, "rms": q(s["harmonics"][n][0] / math.sqrt(2.0), "A"),
                       "relative_to_fundamental": q(s["harmonics"][n][0] / s["harmonics"][1][0], "1")} for n in ORDERS],
        "against_capacitance": rows,
        "inductive": inductive_single(voltage, power),
        "three_phase": three,
        "waveforms": {"single_phase": waveform_single(s), "three_phase": waveform_three(line_voltage, three["dc_current"]["value"])},
        "assumptions": ["Ideal diodes, a source without impedance.",
                        "Single-phase: a load of constant power behind the capacitor. Three-phase: a constant DC current, instant commutation."],
        "limitations": ["A calculation on ideal elements, not a measurement; source inductance widens the current pulses and slows commutation."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--voltage", type=float, default=230.0, help="RMS source voltage, single-phase, in V (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=50.0, help="line frequency in Hz (default: %(default)s)")
    parser.add_argument("--power", type=float, default=1000.0, help="single-phase load power in W (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=1000e-6, help="capacitor in F (default: %(default)s)")
    parser.add_argument("--line-voltage", type=float, default=400.0, help="RMS line-to-line voltage, three-phase, in V (default: %(default)s)")
    parser.add_argument("--power-three", type=float, default=10000.0, help="three-phase load power in W (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.voltage, args.frequency, args.power, args.capacitance, args.line_voltage, args.power_three)


if __name__ == "__main__":
    core.run_cli(main)
