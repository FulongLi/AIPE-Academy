"""Lab - RLC circuits and resonance: the swing of two storage elements, its damping and its build-up.

Purpose
    An inductor and a capacitor pass their energy to and fro at a frequency of their own. A
    resistor takes energy out of the swing, and how fast is told by one number, the quality
    factor. Driven at its own frequency the circuit builds up a swing larger than the drive.
    The lab works in the time domain: closed forms, and the two circuit equations stepped.

Inputs (SI units)
    --inductance    L in H (default 150e-6)
    --capacitance   C in F (default 100e-6)
    --resistance    load resistor R in Ohm, in parallel with the capacitor (default 4.8)
    --voltage       voltage of the step and of the charged capacitor, in V (default 12)
    --drive         amplitude of the sinusoidal drive, in V (default 1)

Circuits
    lossless        the capacitor, charged to the voltage, connected to the inductor alone
    step, driven    a source in series with the inductor; the capacitor and the load resistor
                    in parallel behind it (the output filter of a converter). For this circuit
                    Q = R / Z0. A resistor in series with the inductor and no load gives the
                    reciprocal, Q = Z0 / R; the lab prints both and names the circuit of each.

Assumptions
    Ideal inductor, capacitor, resistor and source: no loss in the storage elements, no
    saturation. Everything starts at rest except the charged capacitor of the lossless loop.

Outputs (JSON)
    natural         angular frequency, frequency, period, characteristic impedance
    lossless        amplitudes, energy, and the curves of voltage, current and both energies
    same_frequency_other_impedance   a second pair of L and C with the same frequency
    damping         quality factor, damping ratio, ringing frequency, envelope, overshoot
    step_response   three loads: the given one, the critically damped and an overdamped one
    against_load    the step response for a list of loads (the steps of the lesson's figure);
                    a load of the list that the fixed step cannot follow is left out
    driven          the build-up of the swing when the source is a sine at the natural frequency

Validation performed by the script
    Every curve is also found by stepping the two circuit equations with a fixed step
    (classical Runge-Kutta); the script raises if a stepped voltage or current disagrees with
    the closed form, if the energies of the lossless loop do not add up to a constant, or if
    the energy from the source is not the stored energy plus the heat in the resistor.

Limits
    A calculation on ideal elements, not a measurement.

Reproduce
    python labs/foundations/rlc_resonance.py
    python labs/foundations/rlc_resonance.py --resistance 48
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402

MODEL = "aipe-academy-rlc-resonance-1"
LOADS = (1.2, 2.4, 4.8, 9.6, 19.2)  # ohms; the critically damped load and the overdamped example are added to them
PERIODS = 8          # natural periods shown of a step response and of the build-up
SAMPLES = 320        # points of such a curve
STEPS_PER_SAMPLE = 25
MOST_STEPS = 400000
IMPEDANCE_FACTOR = 4.0   # the second pair has this multiple of L and this fraction of C
OVERDAMPED_RATIO = 2.0   # damping ratio of the overdamped example
TOLERANCE = 1e-6


def natural(l: float, c: float) -> tuple[float, float]:
    """Natural angular frequency in rad/s and characteristic impedance in ohms."""
    return 1.0 / math.sqrt(l * c), math.sqrt(l / c)


def damping_case(zeta: float) -> str:
    if abs(zeta - 1.0) <= 1e-9:
        return "critically damped"
    return "underdamped" if zeta < 1.0 else "overdamped"


def step_response(t: float, v: float, l: float, c: float, r: float) -> tuple[float, float]:
    """Capacitor voltage and inductor current at time t after a step of v, from rest (closed form)."""
    w0, z0 = natural(l, c)
    zeta = z0 / (2.0 * r)
    case = damping_case(zeta)
    if case == "underdamped":
        alpha, wd = zeta * w0, w0 * math.sqrt(1.0 - zeta * zeta)
        decay = math.exp(-alpha * t)
        voltage = v * (1.0 - decay * (math.cos(wd * t) + alpha / wd * math.sin(wd * t)))
        slope = v * decay * w0 * w0 / wd * math.sin(wd * t)
    elif case == "critically damped":
        decay = math.exp(-w0 * t)
        voltage = v * (1.0 - decay * (1.0 + w0 * t))
        slope = v * w0 * w0 * t * decay
    else:
        root = math.sqrt(zeta * zeta - 1.0)
        s1, s2 = -w0 * (zeta - root), -w0 * (zeta + root)
        e1, e2 = math.exp(s1 * t), math.exp(s2 * t)
        voltage = v * (1.0 - (s2 * e1 - s1 * e2) / (s2 - s1))
        slope = -v * w0 * w0 * (e1 - e2) / (s2 - s1)
    return voltage, c * slope + voltage / r


def driven_response(t: float, drive: float, l: float, c: float, r: float) -> float:
    """Capacitor voltage for a source drive*sin(w0 t) switched on at rest; underdamped circuits only."""
    w0, z0 = natural(l, c)
    q = r / z0
    alpha = w0 / (2.0 * q)
    wd = math.sqrt(w0 * w0 - alpha * alpha)
    return q * drive * (math.exp(-alpha * t) * (math.cos(wd * t) + alpha / wd * math.sin(wd * t)) - math.cos(w0 * t))


def stepped(l: float, c: float, conductance: float, source, current: float, voltage: float, until: float,
            samples: int, per_sample: int = STEPS_PER_SAMPLE) -> tuple[list[tuple[float, float, float]], float, float]:
    """The two circuit equations, L di/dt = u - v and C dv/dt = i - G v, stepped with a fixed step.

    Returns the samples (time, current, voltage), the energy the source has delivered and the heat in the resistor.
    """
    dt = until / (samples * per_sample)
    from_source = heat = 0.0
    rows = [(0.0, current, voltage)]
    step = 0
    for _ in range(samples):
        for _ in range(per_sample):
            t = step * dt
            u0, um, u1 = source(t), source(t + 0.5 * dt), source(t + dt)
            a1, b1 = (u0 - voltage) / l, (current - conductance * voltage) / c
            i2, v2 = current + 0.5 * dt * a1, voltage + 0.5 * dt * b1
            a2, b2 = (um - v2) / l, (i2 - conductance * v2) / c
            i3, v3 = current + 0.5 * dt * a2, voltage + 0.5 * dt * b2
            a3, b3 = (um - v3) / l, (i3 - conductance * v3) / c
            i4, v4 = current + dt * a3, voltage + dt * b3
            a4, b4 = (u1 - v4) / l, (i4 - conductance * v4) / c
            from_source += dt / 6.0 * (u0 * current + 2.0 * um * i2 + 2.0 * um * i3 + u1 * i4)
            heat += dt / 6.0 * conductance * (voltage * voltage + 2.0 * v2 * v2 + 2.0 * v3 * v3 + v4 * v4)
            current += dt / 6.0 * (a1 + 2.0 * a2 + 2.0 * a3 + a4)
            voltage += dt / 6.0 * (b1 + 2.0 * b2 + 2.0 * b3 + b4)
            step += 1
        rows.append((step * dt, current, voltage))
    return rows, from_source, heat


def steps_needed(q: float) -> int:
    """Steps per sample that follow the fastest part of the response of a circuit with this quality factor."""
    return max(STEPS_PER_SAMPLE, math.ceil(PERIODS * 2.0 * math.pi * max(1.0, 1.0 / q) / 0.05 / SAMPLES))


def steps_per_sample(q: float) -> int:
    """Enough steps for the fastest part of the response; a load too heavy for a fixed step is refused."""
    if steps_needed(q) * SAMPLES > MOST_STEPS:
        raise ValueError("the resistance is too small against the characteristic impedance for the fixed step of this lab")
    return steps_needed(q)


def checked_step(v: float, l: float, c: float, r: float) -> tuple[list[dict], dict]:
    """The step response over the window, closed form and stepped, with the energy balance at its end."""
    w0, z0 = natural(l, c)
    window = PERIODS * 2.0 * math.pi / w0
    rows, from_source, heat = stepped(l, c, 1.0 / r, lambda t: v, 0.0, 0.0, window, SAMPLES, steps_per_sample(r / z0))
    zeta = z0 / (2.0 * r)
    rings = damping_case(zeta) == "underdamped"
    curve = []
    for t, current, voltage in rows:
        exact_v, exact_i = step_response(t, v, l, c, r)
        if abs(voltage - exact_v) > TOLERANCE * v or abs(current - exact_i) > TOLERANCE * v / min(r, z0):
            raise ValueError("internal check failed: the stepped circuit disagrees with the closed form of the step response")
        point = {"time": fc.q(t, "s"), "voltage": fc.q(exact_v, "V"), "current": fc.q(exact_i, "A")}
        if rings:
            decay = v * math.exp(-zeta * w0 * t)
            point["envelope_upper"], point["envelope_lower"] = fc.q(v + decay, "V"), fc.q(v - decay, "V")
        curve.append(point)
    _, current, voltage = rows[-1]
    stored = 0.5 * l * current * current + 0.5 * c * voltage * voltage
    if abs(from_source - stored - heat) > TOLERANCE * from_source:
        raise ValueError("internal check failed: the energy from the source is not the stored energy plus the heat")
    energy = {"from_source": fc.q(from_source, "J"), "stored": fc.q(stored, "J"), "heat": fc.q(heat, "J"),
              "note": "Taken at the end of the curve, by stepping the circuit equations."}
    return curve, energy


def describe(v: float, l: float, c: float, r: float) -> dict:
    """The numbers that tell how the circuit with this load settles."""
    w0, z0 = natural(l, c)
    q = r / z0
    zeta = 1.0 / (2.0 * q)
    case = damping_case(zeta)
    out = {
        "resistance": fc.q(r, "Ohm"), "quality_factor": fc.q(q, "1"), "damping_ratio": fc.q(zeta, "1"), "case": case,
        "rings": case == "underdamped",
    }
    if case == "underdamped":
        wd = w0 * math.sqrt(1.0 - zeta * zeta)
        overshoot = math.exp(-math.pi * zeta * w0 / wd)
        out.update({
            "ringing_angular_frequency": fc.q(wd, "rad/s"), "ringing_frequency": fc.q(wd / (2.0 * math.pi), "Hz"),
            "ringing_period": fc.q(2.0 * math.pi / wd, "s"), "overshoot": fc.q(overshoot, "1"),
            "peak_voltage": fc.q(v * (1.0 + overshoot), "V"), "time_of_the_peak": fc.q(math.pi / wd, "s"),
            "decay_rate": fc.q(zeta * w0, "1/s"), "envelope_time_constant": fc.q(1.0 / (zeta * w0), "s"),
            "envelope_at_one_percent_after": fc.q(math.log(100.0) / (zeta * w0), "s"),
        })
    else:
        out.update({"overshoot": fc.q(0.0, "1"), "peak_voltage": fc.q(v, "V")})
    return out


def analyse(l: float = 150e-6, c: float = 100e-6, r: float = 4.8, v: float = 12.0, drive: float = 1.0) -> dict:
    for name, value in (("inductance", l), ("capacitance", c), ("resistance", r), ("voltage", v), ("drive", drive)):
        fc.positive(name, value)
    w0, z0 = natural(l, c)
    period = 2.0 * math.pi / w0
    if not all(math.isfinite(x) and x > 0.0 for x in (w0, z0, period)):
        raise ValueError("inductance and capacitance are out of the range this lab can compute")

    # The lossless loop: the capacitor starts at v, the current is counted out of the capacitor into the inductor.
    amplitude = v / z0
    energy = 0.5 * c * v * v
    rows, _, _ = stepped(l, c, 0.0, lambda t: 0.0, 0.0, v, 2.0 * period, 160)
    lossless = []
    for t, current, voltage in rows:
        exact_v, exact_i = v * math.cos(w0 * t), amplitude * math.sin(w0 * t)
        in_c, in_l = 0.5 * c * exact_v * exact_v, 0.5 * l * exact_i * exact_i
        if abs(voltage - exact_v) > TOLERANCE * v or abs(-current - exact_i) > TOLERANCE * amplitude:
            raise ValueError("internal check failed: the stepped lossless loop disagrees with the cosine and the sine")
        if abs(in_c + in_l - energy) > TOLERANCE * energy:
            raise ValueError("internal check failed: the two energies of the lossless loop do not add up to a constant")
        lossless.append({"time": fc.q(t, "s"), "voltage": fc.q(exact_v, "V"), "current": fc.q(exact_i, "A"),
                         "capacitor_energy": fc.q(in_c, "J"), "inductor_energy": fc.q(in_l, "J")})

    # A second pair with the same natural frequency and another characteristic impedance.
    l2, c2 = IMPEDANCE_FACTOR * l, c / IMPEDANCE_FACTOR
    w2, z2 = natural(l2, c2)
    other = {
        "inductance": fc.q(l2, "H"), "capacitance": fc.q(c2, "F"), "frequency": fc.q(w2 / (2.0 * math.pi), "Hz"),
        "characteristic_impedance": fc.q(z2, "Ohm"), "current_amplitude": fc.q(v / z2, "A"),
        "curve": [{"time": p["time"], "current": fc.q(v / z2 * math.sin(w2 * p["time"]["value"]), "A")} for p in lossless],
    }

    # The step: the given load, the critically damped load and an overdamped one.
    critical = 0.5 * z0
    cases = []
    for name, load in (("load", r), ("critically damped", critical), ("overdamped", z0 / (2.0 * OVERDAMPED_RATIO))):
        curve, balance = checked_step(v, l, c, load)
        cases.append({"name": name, **describe(v, l, c, load), "energy": balance, "curve": curve})
    against_load = []
    for load in sorted({*LOADS, critical, z0 / (2.0 * OVERDAMPED_RATIO)}):
        if steps_needed(load / z0) * SAMPLES > MOST_STEPS:
            continue  # a load of the list that is too heavy for this pair of L and C is left out
        curve, _ = checked_step(v, l, c, load)
        against_load.append({**describe(v, l, c, load), "curve": [{k: p[k] for k in p if k != "current"} for p in curve]})

    # The drive: a sine at the natural frequency, from rest.
    q = r / z0
    window = PERIODS * period
    driven = {"drive_amplitude": fc.q(drive, "V"), "frequency": fc.q(w0 / (2.0 * math.pi), "Hz"),
              "steady_amplitude": fc.q(q * drive, "V"), "amplitude_over_drive": fc.q(q, "1")}
    if q > 0.5:
        rows, from_source, heat = stepped(l, c, 1.0 / r, lambda t: drive * math.sin(w0 * t), 0.0, 0.0, window, SAMPLES,
                                          steps_per_sample(q))
        curve = []
        for t, current, voltage in rows:
            exact = driven_response(t, drive, l, c, r)
            if abs(voltage - exact) > TOLERANCE * q * drive:
                raise ValueError("internal check failed: the stepped driven circuit disagrees with the closed form")
            curve.append({"time": fc.q(t, "s"), "drive": fc.q(drive * math.sin(w0 * t), "V"), "voltage": fc.q(exact, "V")})
        _, current, voltage = rows[-1]
        stored = 0.5 * l * current * current + 0.5 * c * voltage * voltage
        if abs(from_source - stored - heat) > TOLERANCE * max(from_source, stored):
            raise ValueError("internal check failed: the energy fed in by the drive is not the stored energy plus the heat")
        last = [abs(p["voltage"]["value"]) for p in curve[-SAMPLES // PERIODS - 1:]]
        per_period = (q * drive) ** 2 / (2.0 * r) * period
        driven.update({
            "largest_voltage_in_the_last_period_shown": fc.q(max(last), "V"),
            "envelope_time_constant": fc.q(2.0 * r * c, "s"),
            "energy_per_period_in_steady_state": {"fed_in": fc.q(drive * q * drive / (2.0 * z0) * period, "J"),
                                                  "turned_to_heat": fc.q(per_period, "J")},
            "energy_over_the_curve": {"from_source": fc.q(from_source, "J"), "stored": fc.q(stored, "J"), "heat": fc.q(heat, "J")},
            "curve": curve,
        })
    else:
        driven["note"] = "This load does not let the circuit ring, so no build-up is computed."

    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"inductance": fc.q(l, "H"), "capacitance": fc.q(c, "F"), "resistance": fc.q(r, "Ohm"),
                   "voltage": fc.q(v, "V"), "drive": fc.q(drive, "V")},
        "natural": {"angular_frequency": fc.q(w0, "rad/s"), "frequency": fc.q(w0 / (2.0 * math.pi), "Hz"),
                    "period": fc.q(period, "s"), "characteristic_impedance": fc.q(z0, "Ohm")},
        "damping": {
            **describe(v, l, c, r),
            "circuit": "load resistor in parallel with the capacitor: Q = R / Z0",
            "critical_resistance": fc.q(critical, "Ohm"),
            "same_resistor_in_series_with_the_inductor": {
                "quality_factor": fc.q(z0 / r, "1"), "damping_ratio": fc.q(r / (2.0 * z0), "1"),
                "case": damping_case(r / (2.0 * z0)), "circuit": "resistor in series, no load: Q = Z0 / R",
            },
        },
        "lossless": {"voltage_amplitude": fc.q(v, "V"), "current_amplitude": fc.q(amplitude, "A"), "energy": fc.q(energy, "J"),
                     "curve": lossless},
        "same_frequency_other_impedance": other,
        "step_response": {"window": fc.q(window, "s"), "cases": cases},
        "against_load": against_load,
        "driven": driven,
        "assumptions": ["Ideal inductor, capacitor, resistor and source; everything starts at rest except the charged "
                        "capacitor of the lossless loop."],
        "limitations": fc.LIMITATIONS,
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inductance", type=float, default=150e-6, help="L in H (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=100e-6, help="C in F (default: %(default)s)")
    parser.add_argument("--resistance", type=float, default=4.8, help="load resistor in Ohm (default: %(default)s)")
    parser.add_argument("--voltage", type=float, default=12.0, help="step voltage in V (default: %(default)s)")
    parser.add_argument("--drive", type=float, default=1.0, help="amplitude of the sinusoidal drive in V (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.inductance, args.capacitance, args.resistance, args.voltage, args.drive)


if __name__ == "__main__":
    fc.run_cli(main)
