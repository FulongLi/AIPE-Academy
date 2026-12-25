"""Lab - Transfer functions and Bode plots: one pole, two poles and a zero, in decibels and degrees.

Purpose
    A sine that enters a linear circuit leaves it as a sine of the same frequency, with another
    amplitude and a shift in time. The transfer function H(s) holds both for every frequency:
    put s = j*2*pi*f, and the size of H is the ratio of the amplitudes and its angle the phase.
    The lab evaluates the RC low-pass (one pole), the LC output filter of a small converter with
    its load (two poles) and the same filter with the series resistance of its capacitor (a zero).

Inputs (SI units)
    --resistance           R of the RC low-pass and load of the LC filter, in Ohm (default 4.8)
    --capacitance          C in F (default 100e-6)
    --inductance           L in H (default 150e-6)
    --esr                  equivalent series resistance of the capacitor in Ohm (default 0.02,
                           an assumed round figure that describes no product)
    --input-voltage        high level of the rectangle at the filter input, in V (default 24)
    --duty                 share of the period at the high level (default 0.5)
    --switching-frequency  frequency of the rectangle in Hz (default 100e3)

Assumptions
    Ideal resistor, capacitor and inductor; the equivalent series resistance is a constant. The
    rectangle at the filter input is replaced by its fundamental, a sine of the peak value
    (2 V / pi) sin(pi D), V being the high level and D the duty cycle.

Outputs (JSON)
    decibels            ratios and what they are in decibels, 20 log10 of a voltage ratio
    one_pole            time constant, corner frequency, pole, gain and phase at three frequencies,
                        the largest error of the straight-line asymptotes, curve
    against_resistance  time constant, corner frequency and pole for a list of resistances
    two_poles           resonant frequency, quality factor, peak, slopes, curve
    against_load        quality factor, gain at the resonant frequency and peak for a list of load resistances
    zero                frequency of the zero, the filter with and without it, the sum of the factors
    switching           what is left of the fundamental of the rectangle after the filter
    time_domain         the same circuits stepped in time with a sine at the input

Validation performed by the script
    The circuits are stepped in time (fourth-order Runge-Kutta) with a sine at the input. Their
    periodic state is found by shooting: for a linear circuit one period from a few starting
    states gives it exactly. Amplitude and phase of the output of that period are compared with
    the transfer function at the corner, at the resonance and at the switching frequency; the
    script stops if they disagree. The peak formula is compared with a search along the curve,
    and the decibels of the factors are added and compared with the decibels of the product.

Limits
    A calculation on ideal elements, not a measurement.

Reproduce
    python labs/foundations/transfer_functions.py
    python labs/foundations/transfer_functions.py --resistance 9.6
"""
from __future__ import annotations

import argparse
import cmath
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402

MODEL = "aipe-academy-transfer-functions-1"
RESISTANCES = (1.2, 2.4, 4.8, 9.6, 19.2)  # the steps of the figure on the corner frequency
LOADS = (0.6, 1.2, 2.4, 4.8, 9.6, 19.2)  # the steps of the figure on the damping
RATIOS = (("2", 2.0), ("10", 10.0), ("100", 100.0), ("1000", 1000.0), ("1/sqrt(2)", math.sqrt(0.5)), ("1/2", 0.5), ("1/10", 0.1))
STEPS_PER_PERIOD = 400


def db(ratio: float) -> float:
    """A voltage (or current) ratio in decibels."""
    return 20.0 * math.log10(ratio)


def h_rc(f: float, r: float, c: float) -> complex:
    return 1.0 / (1.0 + 2j * math.pi * f * r * c)


def lc_factors(f: float, l: float, c: float, r: float, esr: float = 0.0) -> tuple[complex, complex]:
    """Numerator (the zero) and denominator (the two poles) of the loaded LC filter at the frequency f."""
    s = 2j * math.pi * f
    return 1.0 + s * esr * c, 1.0 + s * (l / r + esr * c) + s * s * l * c * (1.0 + esr / r)


def h_lc(f: float, l: float, c: float, r: float, esr: float = 0.0) -> complex:
    numerator, denominator = lc_factors(f, l, c, r, esr)
    return numerator / denominator


def gain_db(h: complex) -> float:
    return db(abs(h))


def phase_rc(f: float, r: float, c: float) -> float:
    return math.degrees(cmath.phase(h_rc(f, r, c)))


def phase_lc(f: float, l: float, c: float, r: float, esr: float = 0.0) -> float:
    """Phase in degrees, as the angle of the numerator less that of the denominator: it does not wrap."""
    numerator, denominator = lc_factors(f, l, c, r, esr)
    return math.degrees(cmath.phase(numerator) - cmath.phase(denominator))


def asymptote_db(f: float, corner: float) -> float:
    """Straight-line magnitude of one pole: flat up to the corner, then 20 dB down per decade."""
    return 0.0 if f <= corner else -20.0 * math.log10(f / corner)


def asymptote_phase(f: float, corner: float) -> float:
    """Straight-line phase of one pole: 0 up to a tenth of the corner, -90 degrees from ten times the corner on."""
    if f <= corner / 10.0:
        return 0.0
    if f >= corner * 10.0:
        return -90.0
    return -45.0 * (1.0 + math.log10(f / corner))


def log_grid(low: float, high: float, per_decade: int) -> list[float]:
    count = round(math.log10(high / low) * per_decade)
    return [low * (high / low) ** (k / count) for k in range(count + 1)]


def quality(l: float, c: float, r: float) -> float:
    return r * math.sqrt(c / l)


def peak(l: float, c: float, r: float) -> tuple[float, float]:
    """Largest gain of the two-pole filter and the frequency where it stands (0 Hz where the curve has no peak)."""
    q, f0 = quality(l, c, r), 1.0 / (2.0 * math.pi * math.sqrt(l * c))
    if q <= math.sqrt(0.5):
        return 1.0, 0.0
    return q / math.sqrt(1.0 - 1.0 / (4.0 * q * q)), f0 * math.sqrt(1.0 - 1.0 / (2.0 * q * q))


# ----------------------------------------------------------------------------- the same circuits stepped in time

def one_period(derivative, state: list[float], f: float, drive: float, record=None) -> list[float]:
    """One period of the input drive*sin(2 pi f t), by fourth-order Runge-Kutta; `record` collects the state."""
    h, w = 1.0 / (f * STEPS_PER_PERIOD), 2.0 * math.pi * f
    x = list(state)
    for k in range(STEPS_PER_PERIOD):
        if record is not None:
            record.append(list(x))
        t = k * h
        u0, u1, u2 = (drive * math.sin(w * (t + d)) for d in (0.0, 0.5 * h, h))
        k1 = derivative(x, u0)
        k2 = derivative([a + 0.5 * h * b for a, b in zip(x, k1)], u1)
        k3 = derivative([a + 0.5 * h * b for a, b in zip(x, k2)], u1)
        k4 = derivative([a + h * b for a, b in zip(x, k3)], u2)
        x = [a + h / 6.0 * (b + 2.0 * p + 2.0 * q + d) for a, b, p, q, d in zip(x, k1, k2, k3, k4)]
    return x


def periodic_state(derivative, order: int, f: float) -> list[float]:
    """The state at which a period with a sine at the input ends where it began (shooting on a linear circuit)."""
    forced = one_period(derivative, [0.0] * order, f, 1.0)
    free = [one_period(derivative, [1.0 if j == k else 0.0 for j in range(order)], f, 0.0) for k in range(order)]
    if order == 1:
        return [forced[0] / (1.0 - free[0][0])]
    a, b, c, d = 1.0 - free[0][0], -free[1][0], -free[0][1], 1.0 - free[1][1]  # (I - F) x = forced, column k of F is free[k]
    det = a * d - b * c
    return [(forced[0] * d - b * forced[1]) / det, (a * forced[1] - c * forced[0]) / det]


def stepped_response(derivative, output, order: int, f: float) -> tuple[float, float, list[float]]:
    """Amplitude ratio, phase in degrees and the samples of one period of the output, for a sine of amplitude 1."""
    rows: list[list[float]] = []
    one_period(derivative, periodic_state(derivative, order, f), f, 1.0, rows)
    samples = [output(x) for x in rows]
    n = len(samples)
    in_phase = 2.0 / n * sum(y * math.sin(2.0 * math.pi * k / n) for k, y in enumerate(samples))
    quadrature = 2.0 / n * sum(y * math.cos(2.0 * math.pi * k / n) for k, y in enumerate(samples))
    return math.hypot(in_phase, quadrature), math.degrees(math.atan2(quadrature, in_phase)), samples


def rc_circuit(r: float, c: float):
    return (lambda x, u: [(u - x[0]) / (r * c)]), (lambda x: x[0]), 1


def lc_circuit(l: float, c: float, r: float, esr: float):
    """States: inductor current and the voltage of the ideal capacitor; the output is the voltage across the load."""
    def out(x):
        return (x[1] + esr * x[0]) * r / (r + esr)

    def derivative(x, u):
        vo = out(x)
        return [(u - vo) / l, (x[0] - vo / r) / c]

    return derivative, out, 2


def compare(name: str, circuit, f: float, h: complex) -> dict:
    amplitude, phase, _ = stepped_response(*circuit, f)
    wanted = math.degrees(cmath.phase(h))
    difference = (phase - wanted + 180.0) % 360.0 - 180.0
    if abs(amplitude - abs(h)) > 1e-3 * abs(h) or abs(difference) > 0.05:
        raise ValueError(f"internal check failed: the {name} stepped in time gives {amplitude:.6g} at {phase:.3f} degrees, "
                         f"the transfer function {abs(h):.6g} at {wanted:.3f} degrees")
    return {"frequency": fc.q(f, "Hz"), "amplitude_ratio_stepped": fc.q(amplitude, "1"), "amplitude_ratio_formula": fc.q(abs(h), "1"),
            "phase_stepped": fc.q(phase, "deg"), "phase_formula": fc.q(wanted, "deg")}


# ----------------------------------------------------------------------------- the lab

def point(f: float, h: complex, phase: float) -> dict:
    return {"frequency": fc.q(f, "Hz"), "gain": fc.q(abs(h), "1"), "gain_db": fc.q(gain_db(h), "dB"), "phase": fc.q(phase, "deg")}


def analyse(r: float = 4.8, c: float = 100e-6, l: float = 150e-6, esr: float = 0.02, v_in: float = 24.0, duty: float = 0.5,
            f_sw: float = 100e3) -> dict:
    for name, value in (("resistance", r), ("capacitance", c), ("inductance", l), ("esr", esr), ("input-voltage", v_in),
                        ("switching-frequency", f_sw)):
        fc.positive(name, value)
    if not 0.0 < fc.finite("duty", duty) < 1.0:
        raise ValueError("duty must lie between 0 and 1")

    # One pole: the RC low-pass.
    tau = r * c
    corner = 1.0 / (2.0 * math.pi * tau)
    grid = log_grid(corner / 100.0, corner * 100.0, 200)
    magnitude_error = max(abs(gain_db(h_rc(f, r, c)) - asymptote_db(f, corner)) for f in grid)
    phase_error = max(abs(phase_rc(f, r, c) - asymptote_phase(f, corner)) for f in grid)
    slope_one = gain_db(h_rc(1000.0 * corner, r, c)) - gain_db(h_rc(100.0 * corner, r, c))
    rc_check = compare("RC low-pass", rc_circuit(r, c), corner, h_rc(corner, r, c))
    _, _, rc_samples = stepped_response(*rc_circuit(r, c), corner)
    period = 1.0 / corner
    sine = [{"time": fc.q(period * k / len(rc_samples), "s"), "input": fc.q(math.sin(2.0 * math.pi * k / len(rc_samples)), "V"),
             "output": fc.q(y, "V")} for k, y in enumerate(rc_samples) if k % 4 == 0]

    # Two poles: the LC filter with its load.
    f0 = 1.0 / (2.0 * math.pi * math.sqrt(l * c))
    q = quality(l, c, r)
    peak_gain, peak_frequency = peak(l, c, r)
    searched = max(abs(h_lc(f, l, c, r)) for f in log_grid(f0 / 10.0, f0 * 10.0, 4000))
    if abs(max(searched, 1.0) - peak_gain) > 1e-4 * peak_gain:
        raise ValueError("internal check failed: the peak formula disagrees with a search along the curve")
    slope_two = gain_db(h_lc(1000.0 * f0, l, c, r)) - gain_db(h_lc(100.0 * f0, l, c, r))
    lc_check = compare("LC filter at its resonant frequency", lc_circuit(l, c, r, 0.0), f0, h_lc(f0, l, c, r))

    # The zero of the equivalent series resistance, and what is left of the switching frequency.
    f_zero = 1.0 / (2.0 * math.pi * esr * c)
    numerator, denominator = lc_factors(f_sw, l, c, r, esr)
    total = h_lc(f_sw, l, c, r, esr)
    if abs(db(abs(numerator)) - db(abs(denominator)) - gain_db(total)) > 1e-9:
        raise ValueError("internal check failed: the decibels of the factors do not add up to those of the product")
    plain = h_lc(f_sw, l, c, r)
    fundamental = 2.0 * v_in / math.pi * math.sin(math.pi * duty)
    sw_plain = compare("LC filter at the switching frequency", lc_circuit(l, c, r, 0.0), f_sw, plain)
    sw_esr = compare("LC filter with series resistance at the switching frequency", lc_circuit(l, c, r, esr), f_sw, total)
    far = 100.0 * max(f_zero, f0)
    slope_zero = gain_db(h_lc(10.0 * far, l, c, r, esr)) - gain_db(h_lc(far, l, c, r, esr))

    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"resistance": fc.q(r, "Ohm"), "capacitance": fc.q(c, "F"), "inductance": fc.q(l, "H"), "esr": fc.q(esr, "Ohm"),
                   "input_voltage": fc.q(v_in, "V"), "duty": fc.q(duty, "1"), "switching_frequency": fc.q(f_sw, "Hz")},
        "decibels": [{"ratio": name, "value": fc.q(value, "1"), "decibels": fc.q(db(value), "dB")} for name, value in RATIOS],
        "one_pole": {
            "time_constant": fc.q(tau, "s"), "corner_frequency": fc.q(corner, "Hz"), "corner_angular_frequency": fc.q(1.0 / tau, "rad/s"),
            "pole": fc.q(-1.0 / tau, "1/s"), "period_at_the_corner": fc.q(period, "s"),
            "delay_at_the_corner": fc.q(-phase_rc(corner, r, c) / 360.0 * period, "s"),
            "at_a_tenth_of_the_corner": point(corner / 10.0, h_rc(corner / 10.0, r, c), phase_rc(corner / 10.0, r, c)),
            "at_the_corner": point(corner, h_rc(corner, r, c), phase_rc(corner, r, c)),
            "at_ten_times_the_corner": point(corner * 10.0, h_rc(corner * 10.0, r, c), phase_rc(corner * 10.0, r, c)),
            "slope_far_above_the_corner": fc.q(slope_one, "dB/decade"),
            "largest_error_of_the_asymptotes": {"magnitude": fc.q(magnitude_error, "dB"), "phase": fc.q(phase_error, "deg")},
            "sine_at_the_corner": sine,
        },
        "against_resistance": [{"resistance": fc.q(x, "Ohm"), "time_constant": fc.q(x * c, "s"),
                                "corner_frequency": fc.q(1.0 / (2.0 * math.pi * x * c), "Hz"), "pole": fc.q(-1.0 / (x * c), "1/s")}
                               for x in RESISTANCES],
        "two_poles": {
            "resonant_frequency": fc.q(f0, "Hz"), "resonant_angular_frequency": fc.q(2.0 * math.pi * f0, "rad/s"),
            "characteristic_impedance": fc.q(math.sqrt(l / c), "Ohm"), "quality_factor": fc.q(q, "1"),
            "at_the_resonant_frequency": point(f0, h_lc(f0, l, c, r), phase_lc(f0, l, c, r)),
            "peak": {"gain": fc.q(peak_gain, "1"), "gain_db": fc.q(db(peak_gain), "dB"), "frequency": fc.q(peak_frequency, "Hz")},
            "slope_far_above_the_resonance": fc.q(slope_two, "dB/decade"),
            "phase_far_above_the_resonance": fc.q(phase_lc(1000.0 * f0, l, c, r), "deg"),
        },
        "against_load": [{"load": fc.q(x, "Ohm"), "quality_factor": fc.q(quality(l, c, x), "1"),
                          "gain_at_the_resonant_frequency_db": fc.q(db(quality(l, c, x)), "dB"),
                          "peak_db": fc.q(db(peak(l, c, x)[0]), "dB"), "peak_frequency": fc.q(peak(l, c, x)[1], "Hz")} for x in LOADS],
        "zero": {
            "frequency": fc.q(f_zero, "Hz"),
            "at_the_switching_frequency": {
                "zero_factor_db": fc.q(db(abs(numerator)), "dB"), "pole_factor_db": fc.q(-db(abs(denominator)), "dB"),
                "product_db": fc.q(gain_db(total), "dB"),
                "zero_factor_phase": fc.q(math.degrees(cmath.phase(numerator)), "deg"),
                "pole_factor_phase": fc.q(-math.degrees(cmath.phase(denominator)), "deg"),
                "product_phase": fc.q(phase_lc(f_sw, l, c, r, esr), "deg"),
            },
            "slope_far_above_the_zero": fc.q(slope_zero, "dB/decade"),
            "phase_far_above_the_zero": fc.q(phase_lc(10.0 * far, l, c, r, esr), "deg"),
        },
        "switching": {
            "frequency": fc.q(f_sw, "Hz"), "fundamental_peak": fc.q(fundamental, "V"),
            "formula": "peak of the fundamental of a rectangle between 0 and V with duty cycle D: (2 V / pi) sin(pi D)",
            "without_series_resistance": {"gain_db": fc.q(gain_db(plain), "dB"), "phase": fc.q(phase_lc(f_sw, l, c, r), "deg"),
                                          "residual_peak": fc.q(fundamental * abs(plain), "V")},
            "with_series_resistance": {"gain_db": fc.q(gain_db(total), "dB"), "phase": fc.q(phase_lc(f_sw, l, c, r, esr), "deg"),
                                       "residual_peak": fc.q(fundamental * abs(total), "V")},
        },
        "time_domain": {
            "method": "Fourth-order Runge-Kutta; the periodic state by shooting; amplitude and phase by projecting one period on sine and cosine.",
            "rc_at_the_corner": rc_check, "lc_at_the_resonant_frequency": lc_check,
            "lc_at_the_switching_frequency": sw_plain, "lc_with_series_resistance_at_the_switching_frequency": sw_esr,
        },
        "assumptions": ["Ideal resistor, capacitor and inductor; a constant equivalent series resistance (an assumed figure that describes no product).",
                        "The rectangle at the filter input is replaced by its fundamental."],
        "limitations": fc.LIMITATIONS,
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--resistance", type=float, default=4.8, help="R and load in Ohm (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=100e-6, help="C in F (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=150e-6, help="L in H (default: %(default)s)")
    parser.add_argument("--esr", type=float, default=0.02, help="series resistance of the capacitor in Ohm (default: %(default)s)")
    parser.add_argument("--input-voltage", type=float, default=24.0, help="high level of the rectangle in V (default: %(default)s)")
    parser.add_argument("--duty", type=float, default=0.5, help="duty cycle of the rectangle (default: %(default)s)")
    parser.add_argument("--switching-frequency", type=float, default=100e3, help="frequency of the rectangle in Hz (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.resistance, args.capacitance, args.inductance, args.esr, args.input_voltage, args.duty, args.switching_frequency)


if __name__ == "__main__":
    fc.run_cli(main)
