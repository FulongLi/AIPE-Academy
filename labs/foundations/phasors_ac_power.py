"""Lab - Phasors, impedance and AC power.

Purpose
    Solve a sinusoidal circuit with arrows instead of waveforms. One phase of a three-phase
    source receives power through an inductor: find the current, the voltage across the
    inductor, the voltage that must stand at the other end, and the active, reactive and
    apparent power at both ends.

Inputs (SI units)
    --line-voltage  line-to-line RMS voltage of the three-phase source, in V (default 400)
    --frequency     in Hz (default 50)
    --power         active power delivered to the source by the three phases, in W (default 10e3)
    --power-factor  power factor at the source, current lagging (default 0.9)
    --inductance    inductance in each phase, in H (default 2.5e-3)

Assumptions
    Balanced three phases, pure sines, an ideal inductor without resistance. One phase is
    solved; the other two are the same, shifted by a third of a period. The current is counted
    into the source and lags its voltage.

Outputs (JSON)
    phase           voltage, current and angle of one phase at the source
    inductor        reactance, voltage and reactive power of the inductor
    sending_end     voltage in front of the inductor (magnitude, peak, angle), power factor there;
                    against_power_factor holds the current, the inductor voltage and that voltage
                    for power factors from 0.99 to 0.5 at the same active power
    power           active, reactive and apparent power per phase and for three phases, at both ends
    series_rl       the impedance view of the same numbers: an equivalent resistance and reactance

Validation performed by the script
    The average of voltage times current over a period, taken from the waveforms, equals the
    active power from the phasors. The three phase powers add up to a constant at every
    instant. Active power is the same at both ends of the inductor; reactive power differs by
    what the inductor takes.

Limits
    A calculation on ideal elements, not a measurement.

Reproduce
    python labs/foundations/phasors_ac_power.py
    python labs/foundations/phasors_ac_power.py --power-factor 1.0
"""
from __future__ import annotations

import argparse
import cmath
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402

MODEL = "aipe-academy-phasors-ac-power-1"
SAMPLES = 3600
# Power factors at the source for which the sum of the arrows is also printed, in ascending order of the angle of lag.
POWER_FACTORS = (0.99, 0.95, 0.9, 0.8, 0.7, 0.6, 0.5)


def sending_end_row(e: float, power: float, power_factor: float, x: float) -> dict:
    """The arrows of one phase for one power factor at the source: current, inductor voltage and their sum with E."""
    phi = math.acos(power_factor)
    i_rms = power / (3.0 * e * power_factor)
    current = cmath.rect(i_rms, -phi)
    v_l = 1j * x * current
    u = e + v_l
    if abs((u * current.conjugate()).real - power / 3.0) > 1e-9 * power:
        raise ValueError("internal check failed: the active power differs between the two ends of the inductor")
    return {
        "power_factor": fc.q(power_factor, "1"), "current_lags_by": fc.q(math.degrees(phi), "deg"), "current_rms": fc.q(i_rms, "A"),
        "inductor_voltage_rms": fc.q(abs(v_l), "V"),
        "inductor_voltage_along_the_source_voltage": fc.q(v_l.real, "V"),
        "inductor_voltage_at_a_right_angle_to_it": fc.q(v_l.imag, "V"),
        "sending_end_voltage_rms": fc.q(abs(u), "V"), "sending_end_leads_the_source_by": fc.q(math.degrees(cmath.phase(u)), "deg"),
        "plain_sum_of_the_magnitudes": fc.q(e + abs(v_l), "V"),
    }


def analyse(v_ll: float = 400.0, frequency: float = 50.0, power: float = 10e3, power_factor: float = 0.9, inductance: float = 2.5e-3) -> dict:
    for name, value in (("line-voltage", v_ll), ("frequency", frequency), ("power", power), ("inductance", inductance)):
        fc.positive(name, value)
    if not 0.0 < fc.finite("power-factor", power_factor) <= 1.0:
        raise ValueError("power-factor must lie between 0 (excluded) and 1")
    e = v_ll / math.sqrt(3.0)                       # phase voltage, RMS, the reference arrow
    phi = math.acos(power_factor)
    i_rms = power / (3.0 * e * power_factor)
    current = cmath.rect(i_rms, -phi)               # lags the voltage
    omega = 2.0 * math.pi * frequency
    x = omega * inductance
    v_l = 1j * x * current                           # a quarter period ahead of the current
    u = e + v_l                                      # Kirchhoff with arrows
    s_source = e * current.conjugate()               # P + jQ of one phase at the source
    s_sending = u * current.conjugate()
    q_inductor = x * i_rms * i_rms
    if abs(s_sending.real - s_source.real) > 1e-9 * power or abs(s_sending.imag - s_source.imag - q_inductor) > 1e-9 * power:
        raise ValueError("internal check failed: the power balance across the inductor does not close")
    # The same from waveforms: mean of v times i, and the sum of the three phases at every instant.
    angles = [2.0 * math.pi * k / SAMPLES for k in range(SAMPLES)]
    p_mean = math.fsum(2.0 * e * i_rms * math.sin(a) * math.sin(a - phi) for a in angles) / SAMPLES
    spread = 0.0
    for a in angles[::30]:
        total = sum(2.0 * e * i_rms * math.sin(a - shift) * math.sin(a - shift - phi) for shift in (0.0, 2.0 * math.pi / 3.0, 4.0 * math.pi / 3.0))
        spread = max(spread, abs(total - power))
    if abs(p_mean - power / 3.0) > 1e-9 * power or spread > 1e-9 * power:
        raise ValueError("internal check failed: the waveforms do not return the power of the phasors")
    z = e / current                                  # what the source looks like to the current that flows into it
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"line_voltage_rms": fc.q(v_ll, "V"), "frequency": fc.q(frequency, "Hz"), "power": fc.q(power, "W"),
                   "power_factor": fc.q(power_factor, "1"), "inductance": fc.q(inductance, "H")},
        "phase": {
            "voltage_rms": fc.q(e, "V"), "voltage_peak": fc.q(math.sqrt(2.0) * e, "V"),
            "current_rms": fc.q(i_rms, "A"), "current_peak": fc.q(math.sqrt(2.0) * i_rms, "A"),
            "current_lags_by": fc.q(math.degrees(phi), "deg"), "current_lags_by_time": fc.q(phi / omega, "s"),
            "current_in_phase": fc.q(current.real, "A"), "current_in_quadrature": fc.q(current.imag, "A"),
        },
        "inductor": {
            "reactance": fc.q(x, "Ohm"), "voltage_rms": fc.q(abs(v_l), "V"), "voltage_peak": fc.q(math.sqrt(2.0) * abs(v_l), "V"),
            "voltage_leads_the_current_by": fc.q(math.degrees(cmath.phase(v_l) - cmath.phase(current)), "deg"),
            "reactive_power": fc.q(q_inductor, "var"),
        },
        "sending_end": {
            "voltage_rms": fc.q(abs(u), "V"), "voltage_peak": fc.q(math.sqrt(2.0) * abs(u), "V"),
            "leads_the_source_by": fc.q(math.degrees(cmath.phase(u)), "deg"),
            "plain_sum_of_the_magnitudes": fc.q(e + abs(v_l), "V"),
            "power_factor": fc.q(s_sending.real / abs(s_sending), "1"),
            "against_power_factor": [sending_end_row(e, power, pf, x) for pf in POWER_FACTORS],
        },
        "power": {
            "per_phase_at_the_source": {"active": fc.q(s_source.real, "W"), "reactive": fc.q(s_source.imag, "var"), "apparent": fc.q(abs(s_source), "VA")},
            "three_phase_at_the_source": {"active": fc.q(3 * s_source.real, "W"), "reactive": fc.q(3 * s_source.imag, "var"),
                                          "apparent": fc.q(3 * abs(s_source), "VA")},
            "per_phase_at_the_sending_end": {"active": fc.q(s_sending.real, "W"), "reactive": fc.q(s_sending.imag, "var"),
                                             "apparent": fc.q(abs(s_sending), "VA")},
            "mean_of_voltage_times_current": fc.q(p_mean, "W"),
            "largest_deviation_of_the_three_phase_power_from_constant": fc.q(spread, "W"),
        },
        "series_rl": {
            "note": "Seen from the current, one phase of the source behaves like this resistance in series with this reactance.",
            "magnitude": fc.q(abs(z), "Ohm"), "angle": fc.q(math.degrees(cmath.phase(z)), "deg"),
            "resistance": fc.q(z.real, "Ohm"), "reactance": fc.q(z.imag, "Ohm"),
        },
        "assumptions": ["Balanced three phases, pure sines, an ideal inductor; current counted into the source and lagging."],
        "limitations": fc.LIMITATIONS,
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--line-voltage", type=float, default=400.0, help="line-to-line RMS voltage in V (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=50.0, help="frequency in Hz (default: %(default)s)")
    parser.add_argument("--power", type=float, default=10e3, help="three-phase active power in W (default: %(default)s)")
    parser.add_argument("--power-factor", type=float, default=0.9, help="power factor at the source, lagging (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=2.5e-3, help="inductance per phase in H (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.line_voltage, args.frequency, args.power, args.power_factor, args.inductance)


if __name__ == "__main__":
    fc.run_cli(main)
