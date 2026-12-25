#!/usr/bin/env python3
"""LLC resonant tank: its gain against frequency by the fundamental approximation.

A half bridge puts a square wave on a series capacitor Cr and a series inductor Lr; the transformer, with its
magnetising inductance Lm, follows, and behind it a rectifier and the load. Only the fundamental of the square wave
is kept (the tank is tuned near it and passes little else), and the rectifier with its load is replaced by the
resistor that takes the same power from a sinusoidal voltage:

    Rac = 8 n^2 R / pi^2              load seen by the tank, n = Np / Ns
    fr  = 1 / (2 pi sqrt(Lr Cr))      series resonance; the gain is 1 there at every load
    fm  = fr / sqrt(1 + Lm / Lr)      resonance of Cr with Lr + Lm, which the tank approaches at no load
    Q   = sqrt(Lr / Cr) / Rac         a heavy load gives a large Q
    M(f) = | Zp / (Zs + Zp) |         Zs = j w Lr + 1 / (j w Cr),  Zp = j w Lm in parallel with Rac
    Vout = M Vin / (2 n)

The same network gives the input impedance. Where its angle is positive, the tank current lags the bridge voltage
and the bridge can switch at zero voltage; where it is negative it cannot. The lab finds the frequency at which
the angle is zero for each load, the peak of the gain, and the frequency that holds the output voltage over a
range of the input voltage. At the series resonance the output is Vin / (2 n) and the magnetising current at the
switching instant is Vin / (8 Lm f); the lab compares the time it needs to move the charge of the bridge with the charge of the
representative MOSFET of the soft-switching lesson at this link voltage.

The default values are assumed (400 V in, 48 V and 1 kW out, turns ratio 4, 20 uH, 120 nF, 100 uH) and describe no
product. The fundamental approximation is exact only at the series resonance. Near it the real converter deviates
by a few per cent (a test steps the circuit through time at two operating points). Towards the peak, far below
the resonance, it is poor: the rectifier stops conducting for part of each half period and the real gain is
clearly higher, so the peak and the boundary printed here are on the safe side.

    python labs/power-electronics/llc_gain_curve.py
    python labs/power-electronics/llc_gain_curve.py --power 200
    python labs/power-electronics/llc_gain_curve.py --lm 60e-6

Standard library only. A calculation, not a measurement.
"""
from __future__ import annotations

import argparse
import cmath
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import device_core as dev  # noqa: E402
import inverter_core as core  # noqa: E402

q, positive = core.q, core.positive
MODEL = "aipe-academy-llc-gain-1"
LOADS = (0.1, 0.2, 0.5, 1.0, 1.5)                 # share of the rated power
INPUT_VOLTAGES = (360.0, 380.0, 400.0, 420.0)


def tank(f: float, lr: float, cr: float, lm: float, r_ac: float) -> tuple[float, complex]:
    """Gain and input impedance of the tank at the frequency f."""
    w = 2.0 * math.pi * f
    z_s = 1j * w * lr + 1.0 / (1j * w * cr)
    z_p = 1j * w * lm * r_ac / (1j * w * lm + r_ac)
    return abs(z_p / (z_s + z_p)), z_s + z_p


def zero_angle(lr: float, cr: float, lm: float, r_ac: float, f_m: float, f_r: float) -> float:
    """The frequency between the two resonances at which the input impedance is resistive: below it the tank is
    capacitive, above it inductive. Found by bisection on the angle."""
    low, high = f_m, f_r
    if cmath.phase(tank(low * 1.0000001, lr, cr, lm, r_ac)[1]) >= 0.0:
        return f_m                                  # so light a load that the boundary cannot be told from the lower resonance
    for _ in range(80):
        mid = 0.5 * (low + high)
        if cmath.phase(tank(mid, lr, cr, lm, r_ac)[1]) < 0.0:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


def peak(lr: float, cr: float, lm: float, r_ac: float, f_m: float, f_r: float) -> tuple[float, float]:
    """Frequency and value of the largest gain between the lower resonance and the series resonance."""
    best = max((tank(f_m + (f_r - f_m) * k / 4000.0, lr, cr, lm, r_ac)[0], f_m + (f_r - f_m) * k / 4000.0) for k in range(1, 4001))
    return best[1], best[0]


def frequency_for_gain(wanted: float, lr: float, cr: float, lm: float, r_ac: float, f_edge: float, top: float) -> float | None:
    """The frequency on the inductive side, above the boundary f_edge, at which the gain has the wanted value (the
    gain falls there). None if the inductive side does not offer that gain."""
    low, high = f_edge, top
    if not tank(high, lr, cr, lm, r_ac)[0] <= wanted <= tank(low, lr, cr, lm, r_ac)[0]:
        return None
    for _ in range(80):
        mid = 0.5 * (low + high)
        if tank(mid, lr, cr, lm, r_ac)[0] > wanted:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


def analyse(v_in: float = 400.0, v_out: float = 48.0, power: float = 1000.0, turns_ratio: float = 4.0, lr: float = 20e-6, cr: float = 120e-9,
            lm: float = 100e-6) -> dict:
    for name, value in (("v-in", v_in), ("v-out", v_out), ("power", power), ("turns-ratio", turns_ratio), ("lr", lr), ("cr", cr), ("lm", lm)):
        positive(name, value)
    n = turns_ratio
    f_r = 1.0 / (2.0 * math.pi * math.sqrt(lr * cr))
    f_m = f_r / math.sqrt(1.0 + lm / lr)
    z_0 = math.sqrt(lr / cr)
    load = v_out * v_out / power
    r_ac = 8.0 * n * n * load / math.pi ** 2
    if abs(tank(f_r, lr, cr, lm, r_ac)[0] - 1.0) > 1e-9:
        raise ValueError("internal check failed: the gain at the series resonance is not one")
    top = 3.0 * f_r

    def at_load(share: float) -> dict:
        r = r_ac / share
        f_peak, m_peak = peak(lr, cr, lm, r, f_m, f_r)
        f_zero = zero_angle(lr, cr, lm, r, f_m, f_r)
        return {"load_share": q(share, "1"), "power": q(share * power, "W"), "quality_factor": q(z_0 / r, "1"),
                "peak_gain": q(m_peak, "1"), "peak_gain_frequency": q(f_peak, "Hz"), "resistive_at": q(f_zero, "Hz"),
                "gain_where_resistive": q(tank(f_zero, lr, cr, lm, r)[0], "1"),
                "curve": [{"frequency": q(f, "Hz"), "gain": q(tank(f, lr, cr, lm, r)[0], "1")}
                          for f in [f_m * 0.8 + (2.2 * f_r - f_m * 0.8) * k / 160.0 for k in range(161)]]}

    rated = at_load(1.0)
    f_peak = rated["resistive_at"]["value"]            # the search stays on the inductive side
    wanted = 2.0 * n * v_out / v_in
    f_op = frequency_for_gain(wanted, lr, cr, lm, r_ac, f_peak, top)
    if f_op is None:
        raise ValueError(f"the tank cannot make {v_out:g} V from {v_in:g} V at this load: it needs a gain of {wanted:.2f}, "
                         f"and on its inductive side up to {top / 1e3:.0f} kHz it offers {tank(top, lr, cr, lm, r_ac)[0]:.2f} to {rated['gain_where_resistive']['value']:.2f}")
    angle = math.degrees(cmath.phase(tank(f_op, lr, cr, lm, r_ac)[1]))
    voltages = []
    for value in sorted(set(INPUT_VOLTAGES) | {v_in}):
        gain = 2.0 * n * v_out / value
        f = frequency_for_gain(gain, lr, cr, lm, r_ac, f_peak, top)
        voltages.append({"v_in": q(value, "V"), "design_point": abs(value - v_in) < 1e-9, "gain_needed": q(gain, "1"),
                         "frequency": q(f, "Hz") if f is not None else None, "above_the_series_resonance": f is not None and f > f_r})
    # Magnetising current at the switching instant at the series resonance, and the charge of the bridge.
    i_m = v_in / (8.0 * lm * f_r)                       # the primary is held at Vin / 2 for the whole half period
    charge = 2.0 * dev.MOSFET.q_oss(v_in)
    rows = [at_load(share) for share in LOADS]
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"v_in": q(v_in, "V"), "v_out": q(v_out, "V"), "power": q(power, "W"), "turns_ratio": q(n, "1"), "lr": q(lr, "H"), "cr": q(cr, "F"),
                   "lm": q(lm, "H"), "note": "All values are assumed and describe no product."},
        "tank": {"series_resonance": q(f_r, "Hz"), "lower_resonance": q(f_m, "Hz"), "inductance_ratio": q(lm / lr, "1"),
                 "characteristic_impedance": q(z_0, "ohm"), "load_resistance": q(load, "ohm"), "load_seen_by_the_tank": q(r_ac, "ohm"),
                 "quality_factor": q(z_0 / r_ac, "1"), "gain_at_no_load_far_above_resonance": q(lm / (lm + lr), "1")},
        "operating_point": {"gain_needed": q(wanted, "1"), "frequency": q(f_op, "Hz"), "frequency_over_series_resonance": q(f_op / f_r, "1"),
                            "input_impedance_angle": q(angle, "deg"), "inductive": angle > 0.0,
                            "output_voltage_at_the_series_resonance": q(v_in / (2.0 * n), "V")},
        "rated_load": {k: x for k, x in rated.items() if k != "curve"},
        "against_input_voltage": voltages,
        "against_load": rows,
        "soft_switching": {"magnetising_current_at_the_switching_instant": q(i_m, "A"), "charge_the_bridge_must_move": q(charge, "C"),
                           "time_to_move_it": q(charge / i_m, "s"),
                           "note": "At the series resonance, where the output is Vin / (2 n); a constant current is assumed and no dead time is judged; output charge of the representative MOSFET of the soft-switching lesson at this link voltage."},
        "assumptions": ["Fundamental approximation: only the fundamental of the bridge voltage and of the tank current is kept.",
                        "Ideal switches, rectifier and transformer; the magnetising inductance is the only parallel element.",
                        "All component values are assumed."],
        "limitations": ["A calculation, not a measurement. Exact only at the series resonance; a few per cent off near it.",
                        "Towards the peak the approximation is poor: the real gain is clearly higher there, so peak and boundary are on the safe side."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v-in", type=float, default=400.0, help="input voltage in V (default: %(default)s)")
    parser.add_argument("--v-out", type=float, default=48.0, help="output voltage in V (default: %(default)s)")
    parser.add_argument("--power", type=float, default=1000.0, help="rated output power in W (default: %(default)s)")
    parser.add_argument("--turns-ratio", type=float, default=4.0, help="primary turns over secondary turns (default: %(default)s)")
    parser.add_argument("--lr", type=float, default=20e-6, help="series inductance in H (default: %(default)s)")
    parser.add_argument("--cr", type=float, default=120e-9, help="series capacitance in F (default: %(default)s)")
    parser.add_argument("--lm", type=float, default=100e-6, help="magnetising inductance in H (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.v_in, args.v_out, args.power, args.turns_ratio, args.lr, args.cr, args.lm)


if __name__ == "__main__":
    core.run_cli(main)
