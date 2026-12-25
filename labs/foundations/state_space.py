"""Lab - Vectors, matrices and state space: one circuit written as dx/dt = A x + B u.

Purpose
    The circuit of the lesson on RLC circuits is written with a state vector x = (inductor
    current, capacitor voltage), a 2x2 matrix A and an input u. The lab multiplies the matrix by
    a state, finds where the state comes to rest, finds the eigenvalues of A and reads them as a
    decay rate and a ringing frequency (or as two time constants), and steps the model in time.

Inputs (SI units)
    --inductance    L in H (default 150e-6)
    --capacitance   C in F (default 100e-6)
    --resistance    load resistor R in Ohm, in parallel with the capacitor (default 4.8)
    --voltage       voltage u of the source after the step, in V (default 12)

Circuit and model
    A source u in series with the inductor; the capacitor and the load resistor in parallel
    behind it. With i the inductor current towards the capacitor and v the capacitor voltage:
        L di/dt = u - v            C dv/dt = i - v / R
    so that, with x = (i, v),
        A = [[0, -1/L], [1/C, -1/(R C)]]        B = (1/L, 0)

Assumptions
    Ideal inductor, capacitor, resistor and source. The state starts at rest, x = (0, 0), and the
    source steps to u at time zero.

Outputs (JSON)
    matrices          A and B in SI units and per millisecond, and B u
    example_product   A times one state, term by term, and the rate of change there
    resting_point     the state at which dx/dt = 0, by substitution and with the inverse of A
    eigen             trace, determinant, eigenvalues and eigenvectors of A, and what they mean
    trajectory        the state after the step, from the closed form of the RLC lab
    field             the rate of change on a grid of states (the arrows of the lesson's figure)
    stepping          x[k+1] = x[k] + dt (A x[k] + B u): a fine step that is checked against the
                      closed form, the longest step with which the stepped motion still decays
                      (the size of 1 + lambda dt below 1 for both eigenvalues), and two coarse
                      steps that show what a long step does
    against_load      eigenvalues, resting point and trajectory for a list of load resistors
    transfer_function the denominator 1 + s L / R + s^2 L C at the eigenvalues

Validation performed by the script
    The script raises if A x + B u is not zero at the resting point, if the two ways to the
    resting point disagree, if an eigenvalue does not satisfy its characteristic equation or is
    not the root -zeta w0 +/- j wd of the RLC lab (labs/foundations/rlc_resonance.py), if
    A v is not lambda v for an eigenvector, if an eigenvalue is not a zero of the denominator of
    the transfer function, or if the stepped state leaves the closed form of the RLC lab by more
    than 0.2 % of the step. That allowance is wide on purpose: the stepping is forward Euler, the
    rule the lesson teaches, whose error falls only in proportion to the step. With the step used
    here (4e-5 of a radian of the natural frequency) a circuit that hardly decays is off by up to
    about 0.1 % of the step at the end of the eight periods; the default circuit by 0.006 %.

Limits
    A calculation on ideal elements, not a measurement. The stepping is the simplest rule there
    is (forward Euler) with a very short step; it is here to be understood, not to be fast.

Reproduce
    python labs/foundations/state_space.py
    python labs/foundations/state_space.py --resistance 0.5
"""
from __future__ import annotations

import argparse
import cmath
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402
import rlc_resonance as rlc  # noqa: E402

MODEL = "aipe-academy-state-space-1"
LOADS = (0.5, 0.8, 1.2, 2.4, 4.8, 9.6, 19.2)  # ohms; the critically damped load is added to them
PERIODS = rlc.PERIODS    # natural periods of a trajectory
SAMPLES = 640            # points of a trajectory
EXAMPLE_STATE = (5.0, 6.0)          # amperes and volts: the state the lesson multiplies the matrix by
FIELD_CURRENTS = (0.0, 2.0, 4.0, 6.0, 8.0, 10.0)      # amperes
FIELD_VOLTAGES = (0.0, 4.0, 8.0, 12.0, 16.0, 20.0)    # volts
ANGLE_STEP = 4e-5        # the checked step, as natural angular frequency times step
COARSE_STEPS = (5e-6, 20e-6)        # seconds: steps that are too long, to show what that does
COARSE_PERIODS = 4       # natural periods shown of a coarsely stepped curve
STEP_TOLERANCE = 2e-3    # of the step voltage (and of the matching current)
TOLERANCE = 1e-9
STIFFEST = 100.0         # the fixed step follows a load down to this fraction of the characteristic impedance
DIVERGED = 1e6           # a coarse curve that leaves the step voltage by this factor is cut off


def matrices(l: float, c: float, r: float) -> tuple[tuple[tuple[float, float], tuple[float, float]], tuple[float, float]]:
    """A and B of dx/dt = A x + B u for x = (inductor current, capacitor voltage), in SI units."""
    return ((0.0, -1.0 / l), (1.0 / c, -1.0 / (r * c))), (1.0 / l, 0.0)


def times(a, x):
    """A matrix of two rows and two columns times a vector of two components (real or complex)."""
    return a[0][0] * x[0] + a[0][1] * x[1], a[1][0] * x[0] + a[1][1] * x[1]


def rate(a, b, x, u: float):
    """dx/dt = A x + B u."""
    ax = times(a, x)
    return ax[0] + b[0] * u, ax[1] + b[1] * u


def trace_and_determinant(a) -> tuple[float, float]:
    return a[0][0] + a[1][1], a[0][0] * a[1][1] - a[0][1] * a[1][0]


def inverse(a):
    """The inverse of a 2x2 matrix: swap the diagonal, change the sign of the other two, divide by the determinant."""
    _, det = trace_and_determinant(a)
    if det == 0.0:
        raise ValueError("the matrix has no inverse: its determinant is zero")
    return (a[1][1] / det, -a[0][1] / det), (-a[1][0] / det, a[0][0] / det)


def eigenvalues(a) -> tuple[str, complex, complex]:
    """The case and the two roots of lambda^2 - trace lambda + determinant = 0, the slower one first."""
    tr, det = trace_and_determinant(a)
    zeta = -tr / (2.0 * math.sqrt(det))
    case = rlc.damping_case(zeta)
    if case == "underdamped":
        root = math.sqrt(4.0 * det - tr * tr) / 2.0
        return case, complex(tr / 2.0, root), complex(tr / 2.0, -root)
    if case == "critically damped":
        return case, complex(tr / 2.0, 0.0), complex(tr / 2.0, 0.0)
    fast = (tr - math.sqrt(tr * tr - 4.0 * det)) / 2.0
    return case, complex(det / fast, 0.0), complex(fast, 0.0)


def eigenvector(a, value: complex) -> tuple[complex, complex]:
    """The direction that A only stretches by the eigenvalue, written with a first component of one."""
    return 1.0 + 0.0j, (value - a[0][0]) / a[0][1]


def complex_q(value: complex, unit_real: str, unit_imaginary: str) -> dict:
    return {"real": fc.q(value.real, unit_real), "imaginary": fc.q(value.imag, unit_imaginary)}


def checked_eigen(l: float, c: float, r: float) -> dict:
    """Eigenvalues and eigenvectors of A, checked four ways, with what they mean for the circuit."""
    a, _ = matrices(l, c, r)
    tr, det = trace_and_determinant(a)
    case, first, second = eigenvalues(a)
    w0, z0 = rlc.natural(l, c)
    zeta = z0 / (2.0 * r)
    if case == "underdamped":
        expected = (complex(-zeta * w0, w0 * math.sqrt(1.0 - zeta * zeta)), complex(-zeta * w0, -w0 * math.sqrt(1.0 - zeta * zeta)))
    elif case == "critically damped":
        expected = (complex(-w0, 0.0), complex(-w0, 0.0))
    else:
        expected = (complex(-w0 * (zeta - math.sqrt(zeta * zeta - 1.0)), 0.0), complex(-w0 * (zeta + math.sqrt(zeta * zeta - 1.0)), 0.0))
    vectors, largest = [], 0.0
    for value, formula in zip((first, second), expected):
        if abs(value * value - tr * value + det) > TOLERANCE * det:
            raise ValueError("internal check failed: an eigenvalue does not satisfy lambda^2 - trace lambda + determinant = 0")
        if abs(value - formula) > 1e-6 * w0:
            raise ValueError("internal check failed: an eigenvalue is not the root -zeta w0 +/- j wd of the RLC formulas")
        vector = eigenvector(a, value)
        image = times(a, vector)
        for k in range(2):
            if abs(image[k] - value * vector[k]) > 1e-6 * abs(value * vector[k]):
                raise ValueError("internal check failed: A v is not lambda v for a computed eigenvector")
        denominator = 1.0 + value * l / r + value * value * l * c
        largest = max(largest, abs(denominator))
        if abs(denominator) > 1e-6:
            raise ValueError("internal check failed: an eigenvalue is not a zero of 1 + s L / R + s^2 L C")
        vectors.append({"current": complex_q(vector[0], "A", "A"), "voltage": complex_q(vector[1], "V", "V")})
    out = {
        "trace": fc.q(tr, "1/s"), "determinant": fc.q(det, "1/s^2"), "discriminant": fc.q(tr * tr - 4.0 * det, "1/s^2"),
        "case": case, "rings": case == "underdamped",
        "eigenvalues": [complex_q(first, "1/s", "rad/s"), complex_q(second, "1/s", "rad/s")],
        "eigenvectors": vectors[:1] if case == "critically damped" else vectors,
        "natural_angular_frequency": fc.q(math.sqrt(det), "rad/s"), "damping_ratio": fc.q(-tr / (2.0 * math.sqrt(det)), "1"),
        "largest_denominator_at_the_eigenvalues": fc.q(largest, "1"),
    }
    if case == "underdamped":
        out.update({
            "decay_rate": fc.q(-first.real, "1/s"), "envelope_time_constant": fc.q(-1.0 / first.real, "s"),
            "ringing_angular_frequency": fc.q(first.imag, "rad/s"), "ringing_frequency": fc.q(first.imag / (2.0 * math.pi), "Hz"),
            "time_constants": [fc.q(-1.0 / first.real, "s"), fc.q(-1.0 / second.real, "s")],
        })
    else:
        out["time_constants"] = [fc.q(-1.0 / first.real, "s"), fc.q(-1.0 / second.real, "s")]
    return out


def resting_point(l: float, c: float, r: float, u: float) -> dict:
    """Where dx/dt = 0: A x = -B u, solved by substitution and with the inverse of A."""
    a, b = matrices(l, c, r)
    _, det = trace_and_determinant(a)
    inv = inverse(a)
    bu = (b[0] * u, b[1] * u)
    by_inverse = times(inv, (-bu[0], -bu[1]))
    # Substitution: the first row, 0 = -v/L + u/L, gives v = u; the second, 0 = i/C - v/(R C), then gives i = v/R.
    by_substitution = (u / r, u)
    residual = rate(a, b, by_inverse, u)
    if abs(residual[0]) > TOLERANCE * abs(bu[0]) or abs(residual[1]) > TOLERANCE * abs(a[1][0] * by_inverse[0]):
        raise ValueError("internal check failed: A x + B u is not zero at the resting point")
    if abs(by_inverse[0] - by_substitution[0]) > TOLERANCE * by_substitution[0] or abs(by_inverse[1] - by_substitution[1]) > TOLERANCE * u:
        raise ValueError("internal check failed: substitution and the inverse matrix give different resting points")
    return {
        "current": fc.q(by_substitution[0], "A"), "voltage": fc.q(by_substitution[1], "V"),
        "with_the_inverse": {"current": fc.q(by_inverse[0], "A"), "voltage": fc.q(by_inverse[1], "V")},
        "determinant": fc.q(det, "1/s^2"),
        "inverse": [[fc.q(inv[0][0], "s"), fc.q(inv[0][1], "A s/V")], [fc.q(inv[1][0], "V s/A"), fc.q(inv[1][1], "s")]],
        "rate_at_the_resting_point": [fc.q(residual[0], "A/s"), fc.q(residual[1], "V/s")],
        "lines": {"current_stands_still": "v = u", "voltage_stands_still": "v = R i"},
    }


def trajectory(l: float, c: float, r: float, u: float) -> list[dict]:
    """The state after the step, from rest, over the window: the closed form of the RLC lab."""
    w0, _ = rlc.natural(l, c)
    window = PERIODS * 2.0 * math.pi / w0
    curve = []
    for k in range(SAMPLES + 1):
        t = window * k / SAMPLES
        voltage, current = rlc.step_response(t, u, l, c, r)
        curve.append({"time": fc.q(t, "s"), "current": fc.q(current, "A"), "voltage": fc.q(voltage, "V")})
    return curve


def checked_stepping(l: float, c: float, r: float, u: float) -> dict:
    """x[k+1] = x[k] + dt (A x[k] + B u) with a very short step, compared with the closed form at every sample."""
    a, b = matrices(l, c, r)
    w0, z0 = rlc.natural(l, c)
    window = PERIODS * 2.0 * math.pi / w0
    per_sample = math.ceil(window * w0 / ANGLE_STEP / SAMPLES)
    dt = window / (SAMPLES * per_sample)
    a12, a21, a22, bu = a[0][1], a[1][0], a[1][1], b[0] * u
    current = voltage = 0.0
    worst_v = worst_i = 0.0
    for sample in range(1, SAMPLES + 1):
        for _ in range(per_sample):
            current, voltage = current + dt * (a12 * voltage + bu), voltage + dt * (a21 * current + a22 * voltage)
        exact_v, exact_i = rlc.step_response(window * sample / SAMPLES, u, l, c, r)
        worst_v, worst_i = max(worst_v, abs(voltage - exact_v)), max(worst_i, abs(current - exact_i))
    if not (worst_v <= STEP_TOLERANCE * u and worst_i <= STEP_TOLERANCE * u / min(r, z0)):
        raise ValueError("internal check failed: the stepped state-space model disagrees with the closed form of the RLC lab")
    # One step multiplies each natural motion by 1 + lambda dt; it shrinks only while that factor is smaller than 1 in size.
    _, first, second = eigenvalues(a)
    limit = min(-2.0 * value.real / abs(value) ** 2 for value in (first, second))
    return {"rule": "x[k+1] = x[k] + dt (A x[k] + B u)", "step": fc.q(dt, "s"), "steps": SAMPLES * per_sample,
            "longest_step_that_still_decays": fc.q(limit, "s"),
            "largest_voltage_difference": fc.q(worst_v, "V"), "largest_current_difference": fc.q(worst_i, "A"),
            "allowed_voltage_difference": fc.q(STEP_TOLERANCE * u, "V")}


def coarse_stepping(l: float, c: float, r: float, u: float, dt: float) -> dict:
    """The same rule with a step that is too long: the curve, its highest voltage and the exact one beside it."""
    a, b = matrices(l, c, r)
    w0, _ = rlc.natural(l, c)
    until = COARSE_PERIODS * 2.0 * math.pi / w0
    x = (0.0, 0.0)
    curve = [{"time": fc.q(0.0, "s"), "current": fc.q(0.0, "A"), "voltage": fc.q(0.0, "V")}]
    diverged = False
    for k in range(1, int(until / dt) + 1):
        dx = rate(a, b, x, u)
        x = (x[0] + dt * dx[0], x[1] + dt * dx[1])
        if abs(x[1]) > DIVERGED * u:
            diverged = True
            break
        curve.append({"time": fc.q(k * dt, "s"), "current": fc.q(x[0], "A"), "voltage": fc.q(x[1], "V")})
    highest = max(curve, key=lambda p: p["voltage"]["value"])
    exact = max(rlc.step_response(until * k / 4000, u, l, c, r)[0] for k in range(4001))
    return {"step": fc.q(dt, "s"), "steps": len(curve) - 1, "left_the_scale": diverged,
            "highest_voltage": highest["voltage"], "time_of_the_highest_voltage": highest["time"],
            "highest_voltage_of_the_closed_form": fc.q(exact, "V"), "curve": curve}


def analyse(l: float = 150e-6, c: float = 100e-6, r: float = 4.8, v: float = 12.0) -> dict:
    for name, value in (("inductance", l), ("capacitance", c), ("resistance", r), ("voltage", v)):
        fc.positive(name, value)
    w0, z0 = rlc.natural(l, c)
    if not all(math.isfinite(x) and x > 0.0 for x in (w0, z0, 1.0 / w0, 1.0 / (r * c), 1.0 / l)):
        raise ValueError("inductance, capacitance and resistance are out of the range this lab can compute")
    if r < z0 / STIFFEST:
        raise ValueError("the resistance is too small against the characteristic impedance for the fixed step of this lab")
    a, b = matrices(l, c, r)
    units_a = (("1/s", "A/(V s)"), ("V/(A s)", "1/s"))
    units_ms = (("1/ms", "A/(V ms)"), ("V/(A ms)", "1/ms"))

    # One product, slowly: A times the example state, then B u added.
    x = EXAMPLE_STATE
    terms = [[a[row][col] * x[col] for col in range(2)] for row in range(2)]
    ax = times(a, x)
    dx = rate(a, b, x, v)
    if abs(dx[0] - (v - x[1]) / l) > TOLERANCE * abs(v / l) or abs(dx[1] - (x[0] - x[1] / r) / c) > TOLERANCE * abs(x[0] / c):
        raise ValueError("internal check failed: A x + B u is not what the two storage laws give")
    example = {
        "state": [fc.q(x[0], "A"), fc.q(x[1], "V")],
        "terms": [[fc.q(terms[0][0], "A/s"), fc.q(terms[0][1], "A/s")], [fc.q(terms[1][0], "V/s"), fc.q(terms[1][1], "V/s")]],
        "a_times_state": [fc.q(ax[0], "A/s"), fc.q(ax[1], "V/s")],
        "rate": [fc.q(dx[0], "A/s"), fc.q(dx[1], "V/s")],
    }

    eigen = checked_eigen(l, c, r)
    curve = trajectory(l, c, r, v)
    window = curve[-1]["time"]["value"]
    described = rlc.describe(v, l, c, r)
    path = {"window": fc.q(window, "s"), "start": {"current": fc.q(0.0, "A"), "voltage": fc.q(0.0, "V")}}
    if described["rings"]:
        peak_time = described["time_of_the_peak"]["value"]
        peak_v, peak_i = rlc.step_response(peak_time, v, l, c, r)
        path["first_voltage_peak"] = {"time": fc.q(peak_time, "s"), "current": fc.q(peak_i, "A"), "voltage": fc.q(peak_v, "V")}
    largest = max(curve, key=lambda p: p["current"]["value"])
    path["largest_current"] = {"time": largest["time"], "current": largest["current"], "voltage": largest["voltage"]}
    path["curve"] = curve

    field = []
    for volts in FIELD_VOLTAGES:
        for amps in FIELD_CURRENTS:
            slope = rate(a, b, (amps, volts), v)
            field.append({"current": fc.q(amps, "A"), "voltage": fc.q(volts, "V"),
                          "current_rate": fc.q(slope[0], "A/s"), "voltage_rate": fc.q(slope[1], "V/s")})

    against_load = []
    for load in sorted({*LOADS, 0.5 * z0}):
        if load < z0 / STIFFEST:
            continue
        rest = resting_point(l, c, load, v)
        against_load.append({"resistance": fc.q(load, "Ohm"), **checked_eigen(l, c, load),
                             "resting_point": {"current": rest["current"], "voltage": rest["voltage"]},
                             "curve": trajectory(l, c, load, v)})

    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"inductance": fc.q(l, "H"), "capacitance": fc.q(c, "F"), "resistance": fc.q(r, "Ohm"), "voltage": fc.q(v, "V")},
        "state": {"components": ["inductor current towards the capacitor, in A", "capacitor voltage, in V"],
                  "input": fc.q(v, "V"), "equation": "dx/dt = A x + B u"},
        "matrices": {
            "a": [[fc.q(a[row][col], units_a[row][col]) for col in range(2)] for row in range(2)],
            "b": [fc.q(b[0], "A/(V s)"), fc.q(b[1], "1/s")],
            "a_per_millisecond": [[fc.q(1e-3 * a[row][col], units_ms[row][col]) for col in range(2)] for row in range(2)],
            "b_per_millisecond": [fc.q(1e-3 * b[0], "A/(V ms)"), fc.q(1e-3 * b[1], "1/ms")],
            "b_times_input": [fc.q(b[0] * v, "A/s"), fc.q(b[1] * v, "V/s")],
        },
        "example_product": example,
        "resting_point": resting_point(l, c, r, v),
        "eigen": eigen,
        "rlc_formulas": {"natural_angular_frequency": fc.q(w0, "rad/s"), "damping_ratio": fc.q(z0 / (2.0 * r), "1"),
                         "critical_resistance": fc.q(0.5 * z0, "Ohm")},
        "trajectory": path,
        "field": field,
        "stepping": {"checked": checked_stepping(l, c, r, v),
                     "coarse": [coarse_stepping(l, c, r, v, dt) for dt in COARSE_STEPS]},
        "against_load": against_load,
        "transfer_function": {"denominator": "1 + s L / R + s^2 L C",
                              "largest_value_at_the_eigenvalues": eigen["largest_denominator_at_the_eigenvalues"],
                              "poles_are_the_eigenvalues": True},
        "assumptions": ["Ideal inductor, capacitor, resistor and source; the state starts at rest and the source steps at time zero."],
        "limitations": fc.LIMITATIONS,
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inductance", type=float, default=150e-6, help="L in H (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=100e-6, help="C in F (default: %(default)s)")
    parser.add_argument("--resistance", type=float, default=4.8, help="load resistor in Ohm (default: %(default)s)")
    parser.add_argument("--voltage", type=float, default=12.0, help="source voltage after the step in V (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.inductance, args.capacitance, args.resistance, args.voltage)


if __name__ == "__main__":
    fc.run_cli(main)
