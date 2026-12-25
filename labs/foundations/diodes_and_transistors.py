"""Lab - Diodes and transistors as switches: characteristics, operating points and on-state loss.

Purpose
    A diode conducts one way, a transistor conducts when its control terminal says so. The lab
    draws the current-voltage characteristic of each from a simple assumed model, finds where a
    source and a resistor put the device on that characteristic (the operating point), and
    computes what the device dissipates there and what its on-state costs in a converter.

Inputs (SI units; the device values are assumed round figures and describe no product)
    --voltage             source voltage of the test circuit, in V (default 24)
    --resistance          resistor of the test circuit, in Ohm (default 4.8)
    --current             current the devices carry in the converter, in A (default 2.5)
    --duty                share of the period for which the transistor conducts (default 0.5)
    --saturation-current  scale current of the exponential diode model, in A (default 1e-6)
    --slope-voltage       voltage scale of the exponential diode model, in V (default 0.05)
    --knee                knee voltage of the straight-line diode model, in V (default 0.65)
    --diode-resistance    resistance of the straight-line diode model, in Ohm (default 0.04)
    --threshold           gate voltage below which the transistor does not conduct, in V (default 2)
    --gate-on             gate voltage that turns the transistor fully on, in V (default 10)
    --on-resistance       resistance of the transistor at that gate voltage, in Ohm (default 0.05)

Assumptions
    Diode: i = I_S (exp(v / V_S) - 1), and as its straight-line replacement no current below
    the knee voltage and v = V_0 + r_D i above it. Transistor: a square-law model, no current
    below the threshold; above it i = k ((v_GS - V_th) v - v^2 / 2) while v < v_GS - V_th and
    the constant i = k (v_GS - V_th)^2 / 2 beyond, with k chosen so that the slope at the origin
    at the full gate voltage is the stated on-resistance. Static characteristics only: no
    capacitance, no switching time, no temperature. In the converter the current is a rectangle
    of the stated height: the ripple is ignored.

Outputs (JSON)
    diode               drop at the converter current from both models, their difference over a
                        range of currents, and the curves
    diode_circuit       the source and the resistor with the diode forward and reversed: the
                        assume-and-check method on the straight-line model, and the operating
                        point of the exponential model
    transistor          gain, on-resistance, the characteristics for a few gate voltages
    against_gate_voltage  the operating point on the load line for each step of the gate voltage:
                        current, voltage across the transistor, power dissipated in it
    worst_point         where the transistor dissipates most
    on_state            drops and losses at the converter current, over a period at the duty cycle

Validation performed by the script
    Every operating point is found by bisection and solves both the load line and the device
    equation (the residual is checked); the power of the source equals that of the resistor plus
    that of the device; the largest dissipation found by scanning the gate voltage agrees with
    the closed form V^2 / (4 R); the average and RMS values of the rectangular currents agree
    with a sampled period.

Limits
    A calculation on assumed static models, not a measurement.

Reproduce
    python labs/foundations/diodes_and_transistors.py
    python labs/foundations/diodes_and_transistors.py --duty 0.25
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402

MODEL = "aipe-academy-diodes-and-transistors-1"
GATE_STEPS = (1.0, 2.5, 3.0, 3.75, 4.0, 5.0, 7.0, 10.0)  # the worst point is added to these
CURVE_GATES = (3.0, 3.5, 4.0, 10.0)
SAMPLES = 1000


def diode_current(v: float, i_s: float, v_s: float) -> float:
    """The exponential model."""
    if v / v_s > 700.0:
        raise ValueError("a diode voltage this far above the slope voltage is outside the range of the exponential model")
    return i_s * math.expm1(v / v_s)


def diode_voltage(i: float, i_s: float, v_s: float) -> float:
    return v_s * math.log1p(i / i_s)


def line_current(v: float, knee: float, r_d: float) -> float:
    """The straight-line model: nothing below the knee, a small resistance above it."""
    return max(v - knee, 0.0) / r_d


def transistor_current(v: float, gate: float, threshold: float, gain: float) -> float:
    """The square-law model, for a voltage v >= 0 across the transistor."""
    drive = gate - threshold
    if drive <= 0.0 or v <= 0.0:
        return 0.0
    if v < drive:
        return gain * (drive * v - 0.5 * v * v)
    return 0.5 * gain * drive * drive


def operating_point(device, source: float, r: float, upper: float | None = None) -> tuple[float, float]:
    """Where the load line i = (V - v) / R meets the characteristic i = device(v): (v, i), by bisection."""
    low, high = 0.0, source if upper is None else upper
    for _ in range(200):
        mid = 0.5 * (low + high)
        if device(mid) - (source - mid) / r > 0.0:
            high = mid
        else:
            low = mid
    v = 0.5 * (low + high)
    i = (source - v) / r
    scale = source / r
    if abs(device(v) - i) > 1e-6 * scale:
        raise ValueError("internal check failed: the operating point does not solve the device equation")
    if abs(source * i - r * i * i - v * i) > 1e-9 * source * scale:
        raise ValueError("internal check failed: the power balance of the circuit does not close")
    return v, i


def rectangle(height: float, share: float) -> tuple[float, float]:
    """Average and RMS value of a current that is `height` for the share of the period and zero otherwise."""
    average, rms = height * share, height * math.sqrt(share)
    on = round(share * SAMPLES)
    if abs(share * SAMPLES - on) < 1e-9:  # the share falls on a sample: compare with a sampled period
        samples = [height] * on + [0.0] * (SAMPLES - on)
        if abs(sum(samples) / SAMPLES - average) > 1e-9 * height or abs(math.sqrt(sum(x * x for x in samples) / SAMPLES) - rms) > 1e-9 * height:
            raise ValueError("internal check failed: the sampled rectangle disagrees with the closed forms")
    return average, rms


def analyse(source: float = 24.0, r: float = 4.8, current: float = 2.5, duty: float = 0.5, i_s: float = 1e-6, v_s: float = 0.05,
            knee: float = 0.65, r_d: float = 0.04, threshold: float = 2.0, gate_on: float = 10.0, r_on: float = 0.05) -> dict:
    for name, value in (("voltage", source), ("resistance", r), ("current", current), ("saturation-current", i_s), ("slope-voltage", v_s),
                        ("knee", knee), ("diode-resistance", r_d), ("threshold", threshold), ("gate-on", gate_on), ("on-resistance", r_on)):
        fc.positive(name, value)
    if not 0.0 < fc.finite("duty", duty) < 1.0:
        raise ValueError("duty must lie between 0 and 1")
    if gate_on <= threshold:
        raise ValueError("gate-on must be above the threshold")
    if source <= knee:
        raise ValueError("voltage must be above the knee voltage of the diode")
    if i_s >= current:
        raise ValueError("saturation-current must be far below the current")
    gain = 1.0 / (r_on * (gate_on - threshold))

    # ---- the diode alone
    drop_exp, drop_line = diode_voltage(current, i_s, v_s), knee + r_d * current
    compare = []
    for k in range(1, 11):
        i = 2.0 * current * k / 10
        compare.append({"current": fc.q(i, "A"), "exponential": fc.q(diode_voltage(i, i_s, v_s), "V"), "straight_line": fc.q(knee + r_d * i, "V"),
                        "difference": fc.q(knee + r_d * i - diode_voltage(i, i_s, v_s), "V")})
    top = max(diode_voltage(2.2 * current, i_s, v_s), knee + r_d * 2.2 * current)
    diode_curve = [{"voltage": fc.q(x, "V"), "exponential": fc.q(diode_current(x, i_s, v_s), "A"), "straight_line": fc.q(line_current(x, knee, r_d), "A")}
                   for x in (-1.0 + (top + 1.0) * k / 240 for k in range(241))]

    # ---- the diode with the source and the resistor: assume a state, solve, check
    on_current = (source - knee) / (r + r_d)  # assumed on, forward
    on_voltage = knee + r_d * on_current
    reversed_on = (-source - knee) / (r + r_d)  # assumed on, source reversed: the current would be negative
    v_exp, i_exp = operating_point(lambda x: diode_current(x, i_s, v_s), source, r, upper=min(source, diode_voltage(source / r, i_s, v_s)))
    if abs(source - r * on_current - on_voltage) > 1e-9 * source:
        raise ValueError("internal check failed: the straight-line operating point is not on the load line")

    # ---- the transistor on the load line
    def point(gate: float) -> dict:
        v, i = operating_point(lambda x: transistor_current(x, gate, threshold, gain), source, r)
        drive = gate - threshold
        return {"gate_voltage": fc.q(gate, "V"), "current": fc.q(i, "A"), "voltage": fc.q(v, "V"), "power": fc.q(v * i, "W"),
                "resistor_power": fc.q(r * i * i, "W"), "source_power": fc.q(source * i, "W"),
                "state": "off" if drive <= 0.0 else "constant-current region" if v >= drive else "resistive region"}

    half = 0.5 * source / r  # the current at which the transistor takes half the source voltage
    worst_gate = threshold + math.sqrt(2.0 * half / gain)
    if not threshold < worst_gate < gate_on or 0.5 * source < worst_gate - threshold:
        raise ValueError("the circuit never brings this transistor to its worst point between the threshold and gate-on")
    worst = point(worst_gate)
    scanned = max(point(threshold + (gate_on - threshold) * k / 400)["power"]["value"] for k in range(401))
    closed = source * source / (4.0 * r)
    if abs(worst["power"]["value"] - closed) > 1e-6 * closed or scanned > closed * (1.0 + 1e-9) or scanned < 0.99 * closed:
        raise ValueError("internal check failed: the largest dissipation disagrees with V^2 / (4 R)")
    steps = sorted({g for g in GATE_STEPS if g < gate_on and abs(g - worst_gate) > 0.05} | {worst_gate, gate_on})
    against = [point(g) for g in steps]
    full = against[-1]
    span = 0.25 * source
    curves = [{"gate_voltage": fc.q(g, "V"),
               "points": [{"voltage": fc.q(span * k / 120, "V"), "current": fc.q(transistor_current(span * k / 120, g, threshold, gain), "A")} for k in range(121)]}
              for g in CURVE_GATES if threshold < g <= gate_on]

    # ---- the on-state in the converter
    t_avg, t_rms = rectangle(current, duty)
    d_avg, d_rms = rectangle(current, 1.0 - duty)
    drop_on = r_on * current
    drive = gate_on - threshold
    if current >= 0.5 * gain * drive * drive:
        raise ValueError("the transistor cannot carry the current at gate-on: lower the current or the on-resistance")
    v_model = drive - math.sqrt(drive * drive - 2.0 * current / gain)  # the square law solved for the voltage
    if abs(transistor_current(v_model, gate_on, threshold, gain) - current) > 1e-9 * current:
        raise ValueError("internal check failed: the drop of the square-law model does not carry the current")
    diode_loss, transistor_loss = knee * d_avg + r_d * d_rms * d_rms, r_on * t_rms * t_rms
    if abs(diode_loss - (1.0 - duty) * drop_line * current) > 1e-12 * max(diode_loss, 1.0) or abs(transistor_loss - duty * drop_on * current) > 1e-12 * max(transistor_loss, 1.0):
        raise ValueError("internal check failed: the conduction losses disagree with drop times current times share")
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"voltage": fc.q(source, "V"), "resistance": fc.q(r, "Ohm"), "current": fc.q(current, "A"), "duty": fc.q(duty, "1"),
                   "saturation_current": fc.q(i_s, "A"), "slope_voltage": fc.q(v_s, "V"), "knee": fc.q(knee, "V"), "diode_resistance": fc.q(r_d, "Ohm"),
                   "threshold": fc.q(threshold, "V"), "gate_on": fc.q(gate_on, "V"), "on_resistance": fc.q(r_on, "Ohm"),
                   "note": "The device values are assumed round figures and describe no product."},
        "diode": {
            "drop_exponential": fc.q(drop_exp, "V"), "drop_straight_line": fc.q(drop_line, "V"), "difference": fc.q(drop_line - drop_exp, "V"),
            "power_at_the_current": fc.q(drop_line * current, "W"),
            "largest_difference_in_the_range": fc.q(max(abs(row["difference"]["value"]) for row in compare), "V"),
            "reverse_current_exponential": fc.q(-diode_current(-source, i_s, v_s), "A"),
            "against_current": compare, "curve": diode_curve,
        },
        "diode_circuit": {
            "forward": {
                "assumed": "on", "current": fc.q(on_current, "A"), "diode_voltage": fc.q(on_voltage, "V"), "resistor_voltage": fc.q(r * on_current, "V"),
                "check": "the current is positive: the diode is on", "consistent": on_current > 0.0,
                "exponential_model": {"current": fc.q(i_exp, "A"), "diode_voltage": fc.q(v_exp, "V")},
            },
            "reversed": {
                "assumed": "off", "current": fc.q(0.0, "A"), "diode_voltage": fc.q(-source, "V"),
                "check": "the voltage across the diode is below the knee: the diode is off", "consistent": -source < knee,
                "if_assumed_on": {"current": fc.q(reversed_on, "A"), "check": "the current would be negative: the assumption is wrong", "consistent": reversed_on > 0.0},
            },
            "load_line": {"voltage_at_no_current": fc.q(source, "V"), "current_at_no_voltage": fc.q(source / r, "A")},
        },
        "transistor": {
            "gain": fc.q(gain, "A/V^2"), "on_resistance_at_gate_on": fc.q(1.0 / (gain * (gate_on - threshold)), "Ohm"),
            "curves": curves,
        },
        "against_gate_voltage": against,
        "worst_point": {**worst, "closed_form_power": fc.q(closed, "W"), "share_of_the_source_voltage": fc.q(worst["voltage"]["value"] / source, "1"),
                        "largest_power_found_by_scanning": fc.q(scanned, "W")},
        "fully_on": {**full, "share_of_the_source_power": fc.q(full["power"]["value"] / full["source_power"]["value"], "1")},
        "on_state": {
            "transistor": {"drop": fc.q(drop_on, "V"), "drop_from_the_square_law": fc.q(v_model, "V"), "power_while_on": fc.q(drop_on * current, "W"),
                           "average_current": fc.q(t_avg, "A"), "rms_current": fc.q(t_rms, "A"), "conduction_loss": fc.q(transistor_loss, "W")},
            "diode": {"drop": fc.q(drop_line, "V"), "power_while_on": fc.q(drop_line * current, "W"),
                      "average_current": fc.q(d_avg, "A"), "rms_current": fc.q(d_rms, "A"),
                      "knee_part": fc.q(knee * d_avg, "W"), "resistance_part": fc.q(r_d * d_rms * d_rms, "W"), "conduction_loss": fc.q(diode_loss, "W")},
            "total": fc.q(diode_loss + transistor_loss, "W"),
            "note": "Rectangular currents: the ripple of the inductor current is ignored. Switching loss is not part of this lesson.",
        },
        "assumptions": ["Assumed static device models with round parameters that describe no product.",
                        "Ideal source and resistor; rectangular device currents in the converter."],
        "limitations": fc.LIMITATIONS,
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--voltage", type=float, default=24.0, help="source voltage in V (default: %(default)s)")
    parser.add_argument("--resistance", type=float, default=4.8, help="resistor in Ohm (default: %(default)s)")
    parser.add_argument("--current", type=float, default=2.5, help="current in the converter in A (default: %(default)s)")
    parser.add_argument("--duty", type=float, default=0.5, help="share of the period the transistor conducts (default: %(default)s)")
    parser.add_argument("--saturation-current", type=float, default=1e-6, help="scale current of the diode in A (default: %(default)s)")
    parser.add_argument("--slope-voltage", type=float, default=0.05, help="voltage scale of the diode in V (default: %(default)s)")
    parser.add_argument("--knee", type=float, default=0.65, help="knee voltage of the diode in V (default: %(default)s)")
    parser.add_argument("--diode-resistance", type=float, default=0.04, help="resistance of the diode in Ohm (default: %(default)s)")
    parser.add_argument("--threshold", type=float, default=2.0, help="threshold of the transistor in V (default: %(default)s)")
    parser.add_argument("--gate-on", type=float, default=10.0, help="gate voltage for fully on in V (default: %(default)s)")
    parser.add_argument("--on-resistance", type=float, default=0.05, help="on-resistance in Ohm (default: %(default)s)")
    a = parser.parse_args()
    return analyse(a.voltage, a.resistance, a.current, a.duty, a.saturation_current, a.slope_voltage, a.knee, a.diode_resistance,
                   a.threshold, a.gate_on, a.on_resistance)


if __name__ == "__main__":
    fc.run_cli(main)
