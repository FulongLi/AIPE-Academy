"""Lab - Capacitors, inductors and RC/RL transients: slopes, time constants and balance.

Purpose
    A capacitor turns current into a slope of voltage, an inductor turns voltage into a slope
    of current. With a resistor each settles exponentially with a time constant. Driven by a
    repeating voltage, an inductor settles only if the positive and negative volt-seconds of a
    period cancel; the same holds for a capacitor and charge.

Inputs (SI units)
    --capacitance   C in F (default 100e-6)
    --inductance    L in H (default 150e-6)
    --resistance    R in Ohm (default 4.8)
    --voltage       source voltage of the steps and of the repeating drive, in V (default 12)
    --current       constant current into the capacitor, in A (default 0.5)
    --period        period of the repeating drive, in s (default 10e-6)
    --positive-share  share of the period with the positive voltage (default 0.5)

Assumptions
    Ideal capacitor, inductor, resistor and source: no loss in the storage elements, no
    saturation, no leakage. The repeating drive puts +V across the inductor for the positive
    share of the period and -V for the rest.

Outputs (JSON)
    capacitor       slope and rise of the voltage for a constant current, stored energy
    inductor        slope and rise of the current for a constant voltage, stored energy
    rc_step         time constant, values after one and five time constants, energy balance
    rl_step         time constant, final current, values after one and five time constants
    balance         volt-seconds of each part of a period, the change of current per period,
                    and the ripple of a capacitor that takes the alternating part of the current;
                    against_positive_share holds the same balance for positive shares from 0.3 to
                    0.7, with the current over three periods

Validation performed by the script
    Both steps are also solved by stepping the circuit equations; the stepped values agree
    with the closed forms. In the RC step the source delivers the stored energy plus the
    energy turned to heat in the resistor.

Limits
    A calculation on ideal elements, not a measurement.

Reproduce
    python labs/foundations/storage_transients.py
    python labs/foundations/storage_transients.py --positive-share 0.6
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402

MODEL = "aipe-academy-storage-transients-1"
STEPS = 20000
POSITIVE_SHARES = (0.3, 0.4, 0.5, 0.6, 0.7)  # shares of the period with +V for which the balance is also printed
PERIODS_FOLLOWED = 3  # how many periods the current of each of those shares is followed


def rc_voltage(t: float, v: float, r: float, c: float) -> float:
    return v * (1.0 - math.exp(-t / (r * c)))


def rl_current(t: float, v: float, r: float, l: float) -> float:
    return v / r * (1.0 - math.exp(-t * r / l))


def step_rc(v: float, r: float, c: float, until: float) -> tuple[float, float, float]:
    """Capacitor voltage, energy from the source and energy turned to heat, by stepping (midpoint rule)."""
    dt, vc, from_source, heat = until / STEPS, 0.0, 0.0, 0.0
    for _ in range(STEPS):
        k1 = (v - vc) / (r * c)
        mid = vc + 0.5 * dt * k1
        current = (v - mid) / r
        vc += dt * current / c
        from_source += v * current * dt
        heat += r * current * current * dt
    return vc, from_source, heat


def step_rl(v: float, r: float, l: float, until: float) -> float:
    dt, current = until / STEPS, 0.0
    for _ in range(STEPS):
        mid = current + 0.5 * dt * (v - r * current) / l
        current += dt * (v - r * mid) / l
    return current


def balance_row(v: float, l: float, period: float, share: float) -> dict:
    """The balance of one period for one positive share, and the current at every turn over a few periods."""
    t_on, t_off = share * period, (1.0 - share) * period
    up, down = v * t_on / l, -v * t_off / l
    turns, current = [{"time": fc.q(0.0, "s"), "change_of_current": fc.q(0.0, "A")}], 0.0
    for k in range(PERIODS_FOLLOWED):
        for time, step in ((k * period + t_on, up), ((k + 1) * period, down)):
            current += step
            turns.append({"time": fc.q(time, "s"), "change_of_current": fc.q(current, "A")})
    if abs(current - PERIODS_FOLLOWED * (up + down)) > 1e-9 * max(abs(up), 1.0):
        raise ValueError("internal check failed: the current followed over the periods disagrees with the change per period")
    return {
        "positive_share": fc.q(share, "1"), "positive_duration": fc.q(t_on, "s"), "negative_duration": fc.q(t_off, "s"),
        "positive_volt_seconds": fc.q(v * t_on, "V s"), "negative_volt_seconds": fc.q(-v * t_off, "V s"),
        "net_volt_seconds": fc.q(v * (t_on - t_off), "V s"),
        "rise_in_the_positive_part": fc.q(up, "A"), "fall_in_the_negative_part": fc.q(down, "A"),
        "change_of_current_per_period": fc.q(up + down, "A"), "periodic": abs(up + down) < 1e-12 * max(abs(up), 1.0),
        "current_at_every_turn": turns,
    }


def analyse(c: float = 100e-6, l: float = 150e-6, r: float = 4.8, v: float = 12.0, i: float = 0.5,
            period: float = 10e-6, share: float = 0.5) -> dict:
    for name, value in (("capacitance", c), ("inductance", l), ("resistance", r), ("voltage", v), ("current", i), ("period", period)):
        fc.positive(name, value)
    if not 0.0 < fc.finite("positive-share", share) < 1.0:
        raise ValueError("positive-share must lie between 0 and 1")
    tau_rc, tau_rl = r * c, l / r
    v_end, from_source, heat = step_rc(v, r, c, 5 * tau_rc)
    stored = 0.5 * c * v_end * v_end
    if abs(v_end - rc_voltage(5 * tau_rc, v, r, c)) > 1e-6 * v or abs(from_source - stored - heat) > 1e-6 * from_source:
        raise ValueError("internal check failed: the stepped RC circuit disagrees with the closed form or with the energy balance")
    i_end = step_rl(v, r, l, 5 * tau_rl)
    if abs(i_end - rl_current(5 * tau_rl, v, r, l)) > 1e-6 * v / r:
        raise ValueError("internal check failed: the stepped RL circuit disagrees with the closed form")
    t_on, t_off = share * period, (1.0 - share) * period
    up, down = v * t_on / l, -v * t_off / l
    ripple = v * min(t_on, t_off) / l  # the triangle that repeats when the two parts cancel
    balanced = abs(up + down) < 1e-12 * max(abs(up), 1.0)
    half = 0.5 * period
    charge = 0.5 * (0.5 * ripple) * half  # area of one half-wave of a triangular current of that peak-to-peak value
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"capacitance": fc.q(c, "F"), "inductance": fc.q(l, "H"), "resistance": fc.q(r, "Ohm"), "voltage": fc.q(v, "V"),
                   "current": fc.q(i, "A"), "period": fc.q(period, "s"), "positive_share": fc.q(share, "1")},
        "capacitor": {
            "slope_for_the_current": fc.q(i / c, "V/s"), "rise_in_one_millisecond": fc.q(i / c * 1e-3, "V"),
            "energy_at_the_voltage": fc.q(0.5 * c * v * v, "J"),
        },
        "inductor": {
            "slope_for_the_voltage": fc.q(v / l, "A/s"), "rise_in_the_positive_part": fc.q(up, "A"),
            "energy_at_the_final_current": fc.q(0.5 * l * (v / r) ** 2, "J"),
        },
        "rc_step": {
            "time_constant": fc.q(tau_rc, "s"), "current_at_start": fc.q(v / r, "A"),
            "after_one_time_constant": fc.q(rc_voltage(tau_rc, v, r, c), "V"),
            "after_five_time_constants": fc.q(rc_voltage(5 * tau_rc, v, r, c), "V"), "five_time_constants": fc.q(5 * tau_rc, "s"),
            "stepped_after_five_time_constants": fc.q(v_end, "V"),
            "energy_after_five_time_constants": {
                "from_source": fc.q(from_source, "J"), "stored": fc.q(stored, "J"), "heat": fc.q(heat, "J"),
                "note": "Taken where the stepping stops, at five time constants: the two parts become equal only in the limit.",
            },
            "curve": [{"time": fc.q(5 * tau_rc * k / 100, "s"), "voltage": fc.q(rc_voltage(5 * tau_rc * k / 100, v, r, c), "V"),
                       "current": fc.q(v / r * math.exp(-5 * k / 100), "A")} for k in range(101)],
        },
        "rl_step": {
            "time_constant": fc.q(tau_rl, "s"), "slope_at_start": fc.q(v / l, "A/s"), "final_current": fc.q(v / r, "A"),
            "after_one_time_constant": fc.q(rl_current(tau_rl, v, r, l), "A"),
            "after_five_time_constants": fc.q(rl_current(5 * tau_rl, v, r, l), "A"), "five_time_constants": fc.q(5 * tau_rl, "s"),
            "stepped_after_five_time_constants": fc.q(i_end, "A"),
            "curve": [{"time": fc.q(5 * tau_rl * k / 100, "s"), "current": fc.q(rl_current(5 * tau_rl * k / 100, v, r, l), "A"),
                       "inductor_voltage": fc.q(v * math.exp(-5 * k / 100), "V")} for k in range(101)],
        },
        "balance": {
            "positive_part": {"duration": fc.q(t_on, "s"), "volt_seconds": fc.q(v * t_on, "V s"), "change_of_current": fc.q(up, "A")},
            "negative_part": {"duration": fc.q(t_off, "s"), "volt_seconds": fc.q(-v * t_off, "V s"), "change_of_current": fc.q(down, "A")},
            "net_volt_seconds": fc.q(v * (t_on - t_off), "V s"), "change_of_current_per_period": fc.q(up + down, "A"),
            "periodic": balanced,
            "note": "The current repeats only if the net volt-seconds of a period are zero." if balanced else
                    "The net volt-seconds are not zero: the current is higher after every period and never settles.",
            **({"capacitor_taking_the_ripple": {
                "ripple_current_peak_to_peak": fc.q(ripple, "A"), "charge_of_one_half_wave": fc.q(charge, "C"),
                "voltage_ripple_peak_to_peak": fc.q(charge / c, "V"),
                "note": "A triangular current around zero, whose half-wave charges the capacitor.",
            }} if balanced else {}),
            "against_positive_share": [balance_row(v, l, period, s) for s in POSITIVE_SHARES],
        },
        "assumptions": ["Ideal capacitor, inductor, resistor and source."],
        "limitations": fc.LIMITATIONS,
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--capacitance", type=float, default=100e-6, help="C in F (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=150e-6, help="L in H (default: %(default)s)")
    parser.add_argument("--resistance", type=float, default=4.8, help="R in Ohm (default: %(default)s)")
    parser.add_argument("--voltage", type=float, default=12.0, help="source voltage in V (default: %(default)s)")
    parser.add_argument("--current", type=float, default=0.5, help="constant current into the capacitor in A (default: %(default)s)")
    parser.add_argument("--period", type=float, default=10e-6, help="period of the repeating drive in s (default: %(default)s)")
    parser.add_argument("--positive-share", type=float, default=0.5, help="share of the period with +V (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.capacitance, args.inductance, args.resistance, args.voltage, args.current, args.period, args.positive_share)


if __name__ == "__main__":
    fc.run_cli(main)
