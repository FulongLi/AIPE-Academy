"""Lab - Inductor design step by step: turns, air gap, wire, and the checks for saturation and temperature.

Purpose
    Design the 150 uH inductor of the switching cell on a given core. The peak current and the flux density the
    material allows fix the number of turns. The air gap then sets the inductance. The window fixes how much copper
    fits, and the copper the winding resistance. Check the result: flux density at the peak current, the current at
    which the core saturates, the fill of the window, the loss and the temperature rise. See what the gap does to
    inductance and saturation current, and what the inductor current looks like when the core saturates.

Inputs (SI units)
    --inductance        L in H (default 150e-6)
    --current           average inductor current in A (default 2.5)
    --ripple            peak-to-peak ripple in A (default 0.4)
    --frequency         switching frequency in Hz (default 100e3)
    --current-density   RMS current density in the wire, in A/m^2 (default 5e6)
    --gap               air gap in m, to see what another gap does with the designed turns (default: the designed gap)
    --overload          load current, in A, for the picture of saturation (default 3.8)

Assumptions
    The core and material of magnetics_core.py (assumed, no product). The flux follows a magnetic circuit of two
    reluctances in series, core and gap, without fringing; the material is linear up to its saturation flux density
    and has the permeability of air beyond it. Round wire in layers; the DC resistance at about 100 degC.

Outputs (JSON)
    requirement    inductance, currents, stored energy
    steps          turns, gap, wire: each with the formula's inputs
    checks         peak flux density, saturation current and margin, AC flux swing, window fill, layers, winding
                   resistance, copper loss, temperature rise with the core loss of magnetic_losses.py left out
    against_gap    inductance, saturation current and stored energy at saturation for a range of gaps and for the
                   designed one, turns fixed
    saturation     the inductor current of the cell over one period at the overload current, with the designed
                   inductor and with an inductor that does not saturate
    switching_cell the currents of labs/power-electronics/switching_cell.py that this design starts from

Validation performed by the script
    The designed inductor has the asked inductance. The flux density at the peak current, computed from the magnetic
    circuit, equals the one from L I / (N A). The energy stored at the peak current is almost all in the gap.

Limits
    A reluctance model without fringing, with an assumed core and material; not a measurement. A real gap of this
    size raises the inductance by fringing, and its field heats nearby turns.

Reproduce
    python labs/power-electronics/inductor_design.py
    python labs/power-electronics/inductor_design.py --gap 0.6e-3
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import magnetics_core as mag  # noqa: E402
import switching_cell  # noqa: E402

MODEL = "aipe-academy-inductor-design-1"
GAPS = (0.1e-3, 0.2e-3, 0.3e-3, 0.4e-3, 0.6e-3, 0.8e-3, 1.0e-3)
q = mag.q


def inductance(turns: int, gap: float, core: mag.Core = mag.CORE) -> float:
    return turns * turns / (core.reluctance() + core.gap_reluctance(gap))


def gap_row(turns: int, gap: float, core: mag.Core = mag.CORE) -> dict:
    value = inductance(turns, gap, core)
    i_sat = core.b_sat * turns * core.area / value          # B = L i / (N A)
    return {"gap": q(gap, "m"), "inductance": q(value, "H"), "saturation_current": q(i_sat, "A"),
            "energy_at_saturation": q(0.5 * value * i_sat * i_sat, "J")}


def saturating_current(v_high: float, duty: float, frequency: float, l_linear: float, l_saturated: float, i_sat: float, average: float,
                       samples: int = 400) -> list[tuple[float, float]]:
    """Inductor current of the cell over one period for an inductor whose inductance drops to `l_saturated` above
    `i_sat`: the flux linkage is a triangle fixed by the voltage, and the current follows from it. The average
    current is set by the load, so the flux linkage is shifted until the current has that average."""
    period, v_low = 1.0 / frequency, duty * v_high
    swing = (v_high - v_low) * duty * period                 # V s, peak to peak

    def current(linkage: float) -> float:
        knee = l_linear * i_sat
        return linkage / l_linear if linkage <= knee else i_sat + (linkage - knee) / l_saturated

    def wave(low: float) -> list[tuple[float, float]]:
        rows = []
        for k in range(samples + 1):
            x = k / samples
            share = x / duty if x < duty else 1.0 - (x - duty) / (1.0 - duty)
            rows.append((x, current(low + swing * share)))
        return rows

    def mean(low: float) -> float:
        rows = wave(low)
        return sum(0.5 * (a[1] + b[1]) * (b[0] - a[0]) for a, b in zip(rows, rows[1:]))

    lo, hi = 0.0, l_linear * i_sat + l_saturated * 10.0 * average
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if mean(mid) < average else (lo, mid)
    return wave(0.5 * (lo + hi))


def analyse(inductance_asked: float = 150e-6, current: float = 2.5, ripple: float = 0.4, frequency: float = 100e3,
            current_density: float = 5e6, gap: float | None = None, overload: float = 3.8) -> dict:
    for name, value in (("inductance", inductance_asked), ("current", current), ("ripple", ripple), ("frequency", frequency),
                        ("current-density", current_density), ("overload", overload)):
        mag.positive(name, value)
    if gap is not None:
        mag.positive("gap", gap)
    core = mag.CORE
    peak = current + ripple / 2.0
    rms = math.sqrt(current * current + ripple * ripple / 12.0)
    # Step 1: turns, so that the flux density at the peak current stays at the design limit.
    turns = math.ceil(inductance_asked * peak / (core.b_design * core.area) - 1e-9)
    # Step 2: the gap that gives the inductance with these turns.
    needed = turns * turns / inductance_asked
    if needed <= core.reluctance():
        raise ValueError("the core alone has more reluctance than the inductance allows with these turns: no gap is needed, choose a smaller core")
    designed_gap = (needed - core.reluctance()) * mag.MU0 * core.area
    # Step 3: wire from the RMS current and the current density.
    diameter = math.sqrt(4.0 * rms / (current_density * math.pi))
    winding = mag.round_wire(diameter, turns, frequency, core)
    if winding["build"] > core.window_width:
        raise ValueError(f"the winding is {1e3 * winding['build']:.1f} mm thick and the window {1e3 * core.window_width:.1f} mm wide: "
                         "it does not fit; lower the current density only if the window allows it, or choose a larger core")
    if winding["fill"] > 0.6:
        raise ValueError(f"the copper would fill {100 * winding['fill']:.0f} % of the window: round wire, insulation and the coil former "
                         "leave room for 60 % at most; choose a larger core")
    value = inductance(turns, designed_gap, core)
    if abs(value - inductance_asked) > 1e-9 * inductance_asked:
        raise ValueError("internal check failed: the designed inductor does not have the asked inductance")
    b_peak = value * peak / (turns * core.area)
    flux = turns * peak / (core.reluctance() + core.gap_reluctance(designed_gap))
    if abs(flux / core.area - b_peak) > 1e-9 * b_peak:
        raise ValueError("internal check failed: the magnetic circuit and L i / (N A) give different flux densities")
    i_sat = core.b_sat * turns * core.area / value
    copper = rms * rms * winding["r_dc"]
    energy = 0.5 * value * peak * peak
    in_gap = 0.5 * flux * flux * core.gap_reluctance(designed_gap)
    cell = switching_cell.analyse(simulate=False)
    shown_gap = designed_gap if gap is None else gap
    shown = gap_row(turns, shown_gap, core)
    v_high, duty = cell["inputs"]["v_high"]["value"], cell["inputs"]["duty"]["value"]
    l_saturated = turns * turns * mag.MU0 * core.area / (core.path + designed_gap)   # the core has become air
    saturating = saturating_current(v_high, duty, frequency, value, l_saturated, i_sat, overload)
    ideal_ripple = (v_high - duty * v_high) * duty / (frequency * value)
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"inductance": q(inductance_asked, "H"), "current": q(current, "A"), "ripple": q(ripple, "A"), "frequency": q(frequency, "Hz"),
                   "current_density": q(current_density, "A/m^2"), "note": mag.NOTE},
        "core": {"area": q(core.area, "m^2"), "path": q(core.path, "m"), "window_area": q(core.window_area, "m^2"),
                 "window_height": q(core.window_height, "m"), "window_width": q(core.window_width, "m"), "mean_turn": q(core.mean_turn, "m"),
                 "volume": q(core.volume, "m^3"), "relative_permeability": q(core.mu_r, "1"), "saturation_flux_density": q(core.b_sat, "T"),
                 "design_flux_density": q(core.b_design, "T"), "reluctance": q(core.reluctance(), "1/H"),
                 "inductance_factor_without_gap": q(1.0 / core.reluctance(), "H")},
        "requirement": {"peak_current": q(peak, "A"), "rms_current": q(rms, "A"), "stored_energy_at_the_peak": q(energy, "J")},
        "steps": {
            "turns": {"value": turns, "exact": q(inductance_asked * peak / (core.b_design * core.area), "1"),
                      "formula": "N >= L I_peak / (B_design A_e), rounded up"},
            "gap": {"value": q(designed_gap, "m"), "total_reluctance": q(needed, "1/H"), "gap_reluctance": q(core.gap_reluctance(designed_gap), "1/H"),
                    "formula": "N^2 / L = R_core + l_g / (mu0 A_e)"},
            "wire": {"diameter": q(diameter, "m"), "copper_area": q(winding["area"], "m^2"), "formula": "A_wire = I_rms / J"},
        },
        "checks": {
            "inductance": q(value, "H"), "peak_flux_density": q(b_peak, "T"), "saturation_current": q(i_sat, "A"),
            "margin_to_saturation": q(i_sat / peak - 1.0, "1"), "flux_swing_amplitude": q(value * ripple / (2.0 * turns * core.area), "T"),
            "share_of_the_energy_in_the_gap": q(in_gap / energy, "1"),
            "turns_per_layer": winding["per_layer"], "layers": winding["layers"], "winding_build": q(winding["build"], "m"),
            "copper_area_in_the_window": q(turns * winding["area"], "m^2"), "window_fill": q(winding["fill"], "1"),
            "winding_resistance": q(winding["r_dc"], "Ohm"), "copper_loss": q(copper, "W"),
            "temperature_rise_from_copper_loss": q(copper * core.r_thermal, "K"), "thermal_resistance": q(core.r_thermal, "K/W"),
        },
        "selected_gap": shown,
        "against_gap": [gap_row(turns, g, core) for g in sorted(set(GAPS) | {designed_gap})],
        "flux_density_against_current": [{"current": q(i, "A"), "flux_density": q(min(value * i / (turns * core.area), core.b_sat), "T")}
                                         for i in [k * 0.1 for k in range(0, 51)]],
        "saturation": {
            "load_current": q(overload, "A"), "saturation_current": q(i_sat, "A"), "inductance_when_saturated": q(l_saturated, "H"),
            "peak_current": q(max(i for _, i in saturating), "A"), "peak_current_without_saturation": q(overload + ideal_ripple / 2.0, "A"),
            "ripple": q(max(i for _, i in saturating) - min(i for _, i in saturating), "A"), "ripple_without_saturation": q(ideal_ripple, "A"),
            "current": [{"period": q(x, "1"), "current": q(i, "A")} for x, i in saturating[::4]],
        },
        "switching_cell": {"inductor_current": cell["buck"]["inductor_current"], "inductor_ripple": cell["buck"]["inductor_ripple"],
                           "inductor_current_max": cell["buck"]["inductor_current_max"], "inductor_current_rms": cell["buck"]["inductor_current_rms"],
                           "inductance": cell["inputs"]["inductance"]},
        "assumptions": ["Magnetic circuit of core and gap in series, no fringing; linear material up to saturation, air beyond it.", mag.NOTE],
        "limitations": ["A reluctance model with an assumed core and material, not a measurement; fringing at the gap is left out."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inductance", type=float, default=150e-6, help="L in H (default: %(default)s)")
    parser.add_argument("--current", type=float, default=2.5, help="average current in A (default: %(default)s)")
    parser.add_argument("--ripple", type=float, default=0.4, help="peak-to-peak ripple in A (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=100e3, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--current-density", type=float, default=5e6, help="RMS current density in A/m^2 (default: %(default)s)")
    parser.add_argument("--gap", type=float, default=None, help="another air gap in m, with the designed turns")
    parser.add_argument("--overload", type=float, default=3.8, help="load current in A for the picture of saturation (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.inductance, args.current, args.ripple, args.frequency, args.current_density, args.gap, args.overload)


if __name__ == "__main__":
    mag.run_cli(main)
