"""Lab - Output filters of an inverter: an inductor, an LC filter and an LCL filter.

Purpose
    The 10 kW inverter of the earlier lessons (800 V link, 400 V grid, 50 Hz, 10.05 kHz) makes a voltage that holds
    large harmonics around its switching frequency. A filter must keep them out of the grid current. Compare three
    filters on the same harmonics: the 2.5 mH inductor of the earlier lessons, an LCL filter with less inductance in
    all, and an LC filter for a load without a grid. Size the LCL filter step by step, find its resonance, and see
    what a damping resistor in series with the capacitor does to the resonance, to the attenuation and to the loss.

Inputs (SI units)
    --l-converter   inductor on the converter side of the LCL filter in H (default 1.5e-3)
    --capacitance   filter capacitor per phase, star connected, in F (default 10e-6)
    --l-grid        inductor on the grid side in H (default 0.5e-3)
    --damping       resistor in series with each capacitor in Ohm (default 2.0, about a third of the capacitor's
                    reactance at the resonance)
    The operating point of the inverter: --v-dc, --v-ll-rms, --f-out, --pulses, --power, --power-factor, --l-phase

Assumptions
    Ideal switches and sine-triangle PWM as in the inverter lessons; the harmonics of the phase voltage come from
    the exact switching instants. For harmonics the grid is a short circuit and the DC link is stiff; components are
    linear and lossless except for the damping resistor. Filter values are assumed, of ordinary size for this power.

Outputs (JSON)
    harmonics      the largest harmonics of the bridge phase voltage, with order and frequency
    inductor       ripple of the grid current with the single inductor: RMS, largest harmonic, distortion
    lcl            the sizing steps (ripple on the converter side, reactive power of the capacitor, resonance and
                   the band it must lie in), the grid current harmonics, the damping resistor and its loss
    lc             corner frequency and voltage distortion of the LC filter at a resistive load, and at no load
    comparison     grid-current distortion, total inductance and stored energy of inductor and LCL filter
    against_damping  resonance peak, attenuation at the switching frequency and loss for a range of resistors
    response       magnitude of grid current per volt of bridge voltage against frequency, for the inductor and the
                   LCL filter, undamped and damped

Validation performed by the script
    At low frequency the LCL filter behaves as the sum of its two inductors; far above the resonance the undamped
    filter falls with the third power of the frequency; the largest response of the undamped filter lies at the
    resonance frequency of the formula.

Limits
    A calculation on ideal elements, not a measurement. The grid has an inductance of its own, which moves the
    resonance; a controller interacts with the resonance; neither is modelled. No harmonic limit of a standard is
    applied here.

Reproduce
    python labs/power-electronics/inverter_output_filter.py
    python labs/power-electronics/inverter_output_filter.py --damping 0
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import inverter_core as core  # noqa: E402

MODEL = "aipe-academy-inverter-output-filter-1"
DAMPING = (0.0, 0.5, 1.0, 2.0, 4.0, 8.0)
q = core.q


def phase_harmonics(op: core.OperatingPoint, top: int) -> dict[int, float]:
    """Peak of each harmonic of the phase voltage across a balanced three-wire load: the pole-voltage harmonics
    without the orders that are multiples of three, which are common to the three legs."""
    if op.pulses % 3:
        raise ValueError("f-sw over f-out must be a multiple of three: only then are the harmonics common to the three legs exactly those of orders that are multiples of three")
    windows = core.gate_windows(op.modulation_index, 0.0, op.pulses, 0, "spwm")
    return {n: abs(core.pole_harmonic(windows, op.v_dc, n)) for n in range(2, top + 1) if n % 3}


def lcl_admittance(w: float, l1: float, c: float, l2: float, r: float) -> tuple[complex, complex, complex]:
    """Per volt of bridge voltage at the angular frequency w: converter current, grid current, capacitor current."""
    z_c = r + 1.0 / (1j * w * c)
    z_2 = 1j * w * l2
    parallel = z_c * z_2 / (z_c + z_2)
    i_1 = 1.0 / (1j * w * l1 + parallel)
    i_g = i_1 * z_c / (z_c + z_2)
    return i_1, i_g, i_1 - i_g


def analyse(l_converter: float = 1.5e-3, capacitance: float = 10e-6, l_grid: float = 0.5e-3, damping: float = 2.0,
            op: core.OperatingPoint | None = None) -> dict:
    op = op or core.OperatingPoint()
    for name, value in (("l-converter", l_converter), ("capacitance", capacitance), ("l-grid", l_grid)):
        core.positive(name, value)
    core.check_linear(op, "spwm")
    w1 = op.omega
    f_sw = op.f_sw
    w_res = math.sqrt((l_converter + l_grid) / (l_converter * l_grid * capacitance))
    f_res = w_res / (2.0 * math.pi)
    if damping < 0.0 or not math.isfinite(damping):
        raise ValueError("damping must be zero or positive")
    if not 10.0 * op.f_out < f_res < 0.5 * f_sw:
        raise ValueError(f"the resonance lies at {f_res:.0f} Hz: it must lie between ten times the output frequency, {10 * op.f_out:.0f} Hz, "
                         f"and half the switching frequency, {0.5 * f_sw:.0f} Hz")
    top = 12 * op.pulses + 20          # far enough that the ripple agrees with the time-domain value of the sine-triangle lab
    volts = phase_harmonics(op, top)
    i_fund = op.current_peak / math.sqrt(2.0)
    order = max(volts, key=volts.get)
    largest = sorted(volts, key=volts.get, reverse=True)[:6]

    def ripple(admittance) -> tuple[float, int, float]:
        currents = {n: volts[n] * abs(admittance(n * w1)) / math.sqrt(2.0) for n in volts}
        worst = max(currents, key=currents.get)
        return math.sqrt(sum(x * x for x in currents.values())), worst, currents[worst]

    single = ripple(lambda w: 1.0 / (1j * w * op.l_phase))
    same_total = ripple(lambda w: 1.0 / (1j * w * (l_converter + l_grid)))
    grid = ripple(lambda w: lcl_admittance(w, l_converter, capacitance, l_grid, damping)[1])
    grid_undamped = ripple(lambda w: lcl_admittance(w, l_converter, capacitance, l_grid, 0.0)[1])
    converter = ripple(lambda w: lcl_admittance(w, l_converter, capacitance, l_grid, damping)[0])
    # The capacitor: reactive power at the grid voltage, and the loss of the resistor in series with it.
    v_phase = op.v_ll_rms / math.sqrt(3.0)
    c_base = op.power / (w1 * op.v_ll_rms ** 2)
    i_c_fund = w1 * capacitance * v_phase

    def damping_loss(r: float) -> float:
        harmonic = sum((volts[n] * abs(lcl_admittance(n * w1, l_converter, capacitance, l_grid, r)[2])) ** 2 / 2.0 for n in volts)
        return 3.0 * r * (i_c_fund * i_c_fund + harmonic)

    def peak(r: float) -> float:        # largest grid current per volt near the resonance, against the single inductor at that frequency
        best = max(abs(lcl_admittance(2.0 * math.pi * f, l_converter, capacitance, l_grid, r)[1]) for f in
                   [f_res * (0.9 + 0.2 * k / 400) for k in range(401)]) if r > 0.0 else math.inf
        return best * w_res * (l_converter + l_grid)

    # Checks on the model.
    low = abs(lcl_admittance(2.0 * math.pi * 5.0, l_converter, capacitance, l_grid, 0.0)[1]) * 2.0 * math.pi * 5.0 * (l_converter + l_grid)
    w_high = 40.0 * w_res
    high = abs(lcl_admittance(w_high, l_converter, capacitance, l_grid, 0.0)[1]) * w_high ** 3 * l_converter * l_grid * capacitance
    if abs(low - 1.0) > 1e-3 or abs(high - 1.0) > 1e-2:
        raise ValueError("internal check failed: the LCL filter does not have its low- or high-frequency limit")
    scan = max(range(2001), key=lambda k: abs(lcl_admittance(2.0 * math.pi * f_res * (0.5 + k / 2000.0), l_converter, capacitance, l_grid, 1e-3)[1]))
    if abs((0.5 + scan / 2000.0) - 1.0) > 2e-3:
        raise ValueError("internal check failed: the largest response is not at the resonance frequency")
    # The LC filter for a load without a grid: the same inductor and capacitor values as the first branch of the LCL filter.
    w_c = 1.0 / math.sqrt(op.l_phase * capacitance)
    r_load = op.v_ll_rms ** 2 / op.power
    def lc_gain(w: float, load: float | None) -> float:
        z_c = 1.0 / (1j * w * capacitance)
        z = z_c if load is None else z_c * load / (z_c + load)
        return abs(z / (z + 1j * w * op.l_phase))
    lc_ripple = math.sqrt(sum((volts[n] * lc_gain(n * w1, r_load)) ** 2 / 2.0 for n in volts))
    rows = []
    for r in DAMPING:
        g = ripple(lambda w, r=r: lcl_admittance(w, l_converter, capacitance, l_grid, r)[1])
        rows.append({"damping": q(r, "Ohm"), "resonance_peak_over_plain_inductance": q(peak(r), "1") if r > 0.0 else "unbounded",
                     "grid_current_ripple_rms": q(g[0], "A"), "grid_current_distortion": q(g[0] / i_fund, "1"),
                     "attenuation_at_the_switching_frequency": q(abs(lcl_admittance(2.0 * math.pi * f_sw, l_converter, capacitance, l_grid, r)[1])
                                                                 * 2.0 * math.pi * f_sw * (l_converter + l_grid), "1"),
                     "loss": q(damping_loss(r), "W")})
    freqs = [10.0 ** (2.0 + 3.0 * k / 240.0) for k in range(241)]
    response = [{"frequency": q(f, "Hz"), "inductor": q(1.0 / (2.0 * math.pi * f * op.l_phase), "A/V"),
                 "lcl_undamped": q(min(abs(lcl_admittance(2.0 * math.pi * f, l_converter, capacitance, l_grid, 0.0)[1]), 1e3), "A/V"),
                 "lcl_damped": q(abs(lcl_admittance(2.0 * math.pi * f, l_converter, capacitance, l_grid, damping)[1]), "A/V")} for f in freqs]
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {**core.operating_point_inputs(op), "l_converter": q(l_converter, "H"), "capacitance": q(capacitance, "F"), "l_grid": q(l_grid, "H"),
                   "damping": q(damping, "Ohm"), "note": "Filter values are assumed and describe no product."},
        "operating_point": {"modulation_index": q(op.modulation_index, "1"), "switching_frequency": q(f_sw, "Hz"),
                            "phase_current_rms": q(i_fund, "A"), "phase_voltage_rms": q(v_phase, "V"), "base_impedance": q(r_load, "Ohm")},
        "harmonics": [{"order": n, "frequency": q(n * op.f_out, "Hz"), "peak": q(volts[n], "V")} for n in sorted(largest)],
        "largest_harmonic": {"order": order, "frequency": q(order * op.f_out, "Hz"), "peak": q(volts[order], "V"), "rms": q(volts[order] / math.sqrt(2.0), "V")},
        "inductor": {"inductance": q(op.l_phase, "H"), "ripple_rms": q(single[0], "A"), "distortion": q(single[0] / i_fund, "1"),
                     "largest_harmonic_order": single[1], "largest_harmonic_rms": q(single[2], "A"),
                     "impedance_at_the_switching_frequency": q(2.0 * math.pi * f_sw * op.l_phase, "Ohm"),
                     "fundamental_voltage_drop": q(w1 * op.l_phase * i_fund, "V")},
        "lcl": {
            "converter_side_ripple_rms": q(converter[0], "A"), "converter_side_ripple_share": q(converter[0] / i_fund, "1"),
            "base_capacitance": q(c_base, "F"), "capacitor_reactive_share": q(capacitance / c_base, "1"),
            "capacitor_current_fundamental": q(i_c_fund, "A"), "capacitor_reactive_power": q(3.0 * v_phase * i_c_fund, "var"),
            "resonance_frequency": q(f_res, "Hz"), "resonance_lower_limit": q(10.0 * op.f_out, "Hz"), "resonance_upper_limit": q(0.5 * f_sw, "Hz"),
            "total_inductance": q(l_converter + l_grid, "H"),
            "grid_ripple_rms": q(grid[0], "A"), "grid_distortion": q(grid[0] / i_fund, "1"),
            "grid_ripple_rms_undamped": q(grid_undamped[0], "A"), "grid_distortion_undamped": q(grid_undamped[0] / i_fund, "1"),
            "largest_harmonic_order": grid[1], "largest_harmonic_rms": q(grid[2], "A"),
            "damping_resistor": q(damping, "Ohm"), "damping_over_capacitor_reactance": q(damping * w_res * capacitance, "1"), "capacitor_reactance_at_resonance": q(1.0 / (w_res * capacitance), "Ohm"),
            "damping_loss": q(damping_loss(damping), "W"), "damping_loss_share": q(damping_loss(damping) / op.power, "1"),
            "resonance_peak_over_plain_inductance": q(peak(damping), "1") if damping > 0.0 else "unbounded",
            "fundamental_voltage_drop": q(w1 * (l_converter + l_grid) * i_fund, "V"),
        },
        "lc": {"inductance": q(op.l_phase, "H"), "capacitance": q(capacitance, "F"), "corner_frequency": q(w_c / (2.0 * math.pi), "Hz"),
               "load_resistance": q(r_load, "Ohm"), "gain_at_the_switching_frequency": q(lc_gain(2.0 * math.pi * f_sw, r_load), "1"),
               "voltage_ripple_rms": q(lc_ripple, "V"), "voltage_distortion": q(lc_ripple / v_phase, "1"),
               "gain_at_the_corner_without_load": "unbounded", "gain_at_the_corner_with_load": q(lc_gain(w_c, r_load), "1")},
        "comparison": {"distortion_inductor": q(single[0] / i_fund, "1"), "distortion_lcl": q(grid[0] / i_fund, "1"),
                       "ripple_inductor_over_lcl": q(single[0] / grid[0], "1"),
                       "distortion_plain_inductor_of_the_same_total": q(same_total[0] / i_fund, "1"),
                       "inductance_inductor": q(op.l_phase, "H"), "inductance_lcl": q(l_converter + l_grid, "H"),
                       "inductance_lcl_over_inductor": q((l_converter + l_grid) / op.l_phase, "1")},
        "against_damping": rows,
        "response": response,
        "assumptions": core.COMMON_ASSUMPTIONS + ["For harmonics the grid is a short circuit; linear, lossless components except the damping resistor.",
                                                  "Filter values are assumed and describe no product."],
        "limitations": ["A calculation on ideal elements, not a measurement; grid inductance and the controller move and excite the resonance."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--l-converter", type=float, default=1.5e-3, help="converter-side inductor in H (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=10e-6, help="filter capacitor per phase in F (default: %(default)s)")
    parser.add_argument("--l-grid", type=float, default=0.5e-3, help="grid-side inductor in H (default: %(default)s)")
    parser.add_argument("--damping", type=float, default=2.0, help="damping resistor in Ohm (default: %(default)s)")
    core.add_operating_point_arguments(parser)
    args = parser.parse_args()
    return analyse(args.l_converter, args.capacitance, args.l_grid, args.damping, core.operating_point_from(args))


if __name__ == "__main__":
    core.run_cli(main)
