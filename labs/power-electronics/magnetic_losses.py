"""Lab - Core loss and winding loss of a magnetic component.

Purpose
    Estimate what the inductor of the lesson before loses, and why. Core loss from a Steinmetz model: how it rises
    with frequency and flux density, and how a triangular flux differs from a sinusoidal one. Winding loss: the DC
    resistance for the average current, and for the alternating part a resistance raised by skin effect and by
    the proximity of the other layers. See that a thicker wire does not always lose less, and add the losses up to
    a temperature rise.

Inputs (SI units)
    --frequency       switching frequency in Hz (default 100e3)
    --wire-diameter   wire diameter in m (default: the wire of inductor_design.py)
    --ac-current      RMS value of a purely alternating current for the comparison of wire diameters, in A (default 2.5)

Assumptions
    The core, material and inductor of magnetics_core.py and inductor_design.py (assumed, no product). Core loss by
    the Steinmetz form and, for a triangular flux, by the improved generalised Steinmetz equation; the average
    flux density (the DC bias) is taken to have no effect. Winding loss by Dowell's one-dimensional solution at the
    switching frequency, the harmonics of the triangle left out. The flux swing follows from the ripple, so it
    falls as the frequency rises. The flux of the inductor is a symmetrical triangle, as at the cell's duty cycle of
    one half. The layers of a winding share its turns evenly.

Outputs (JSON)
    core_loss     flux swing, loss density and loss of the inductor; the same core with a flux swing of 100 mT, as a
                  transformer uses it; loss density against flux density for three frequencies; triangle against sine
    winding       skin depth, layer thickness in skin depths, AC over DC resistance, DC and AC loss of the inductor
    against_diameter  DC resistance, AC factor and loss for a range of wire diameters, with a purely alternating current
    against_frequency core and winding loss of the inductor for a range of switching frequencies
    budget        copper loss of the average current, of the ripple, core loss, their sum and the temperature rise
    aipe_magnetics_design  the loss density of a triangular flux from AIPE Magnetics Design v0.8.0 with this lab's assumed
                  material parameters, if the package is installed; otherwise the reason it was skipped

Validation performed by the script
    The improved generalised Steinmetz equation reproduces the Steinmetz loss for a sine, evaluated numerically.
    The AC factor tends to one for a thin wire. The copper loss of the average current equals the one of
    inductor_design.py.

Limits
    Model results with assumed parameters, not measurements. Real ferrites lose more with a DC bias; a gap adds
    loss in nearby turns; the Steinmetz exponents hold only near the point they were fitted at.

Reproduce
    python labs/power-electronics/magnetic_losses.py
    python labs/power-electronics/magnetic_losses.py --wire-diameter 0.4e-3
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import inductor_design  # noqa: E402
import magnetics_core as mag  # noqa: E402

MODEL = "aipe-academy-magnetic-losses-1"
DIAMETERS = (0.2e-3, 0.3e-3, 0.4e-3, 0.5e-3, 0.6e-3, 0.8e-3, 1.0e-3)
FREQUENCIES = (25e3, 50e3, 100e3, 200e3, 400e3)
q = mag.q


def sine_by_igse(core: mag.Core, frequency: float, amplitude: float, steps: int = 4000) -> float:
    """The improved generalised Steinmetz equation evaluated numerically for a sinusoidal flux density."""
    w = 2.0 * math.pi * frequency
    total = sum(abs(w * amplitude * math.cos(2.0 * math.pi * (k + 0.5) / steps)) ** core.alpha for k in range(steps)) / steps
    return core.igse_k() * total * (2.0 * amplitude) ** (core.beta - core.alpha)


def tool_check(core: mag.Core, frequency: float, swing: float) -> dict:
    """AIPE Magnetics Design holds the same equation for a triangular flux in closed form. Given this lab's assumed
    material parameters it must return this lab's loss densities; its catalogue materials are not used."""
    try:
        from aipe_magnetics_design.models.empirical.igse import igse_triangular_closed_form as closed_form
    except Exception as error:
        return {"available": False, "skipped": f"aipe_magnetics_design is not installed ({type(error).__name__}); see requirements-labs.txt"}
    try:
        k = core.steinmetz_k()
        cases = {"inductor": (swing, 0.5), "swing_of_100_mT": (0.1, 0.5), "swing_of_100_mT_rising_for_a_tenth": (0.1, 0.1)}
        rows = {name: (core.loss_density_triangle(frequency, peak, duty),
                       float(closed_form(k, core.alpha, core.beta, peak=peak, frequency=frequency, duty=duty))) for name, (peak, duty) in cases.items()}
    except Exception as error:
        return {"available": False, "skipped": f"aipe_magnetics_design could not evaluate the equation: {type(error).__name__}: {error}"}
    worst = max(abs(b / a - 1.0) for a, b in rows.values())
    return {"available": True, "package": "aipe-magnetics-design",
            "function": "aipe_magnetics_design.models.empirical.igse.igse_triangular_closed_form",
            "comparison": {name: {"lab": a, "aipe_magnetics_design": b, "relative_difference": b / a - 1.0} for name, (a, b) in rows.items()},
            "largest_relative_difference": q(worst, "1"), "agree": worst < 1e-6}


def analyse(frequency: float = 100e3, wire_diameter: float | None = None, ac_current: float = 2.5) -> dict:
    mag.positive("frequency", frequency)
    mag.positive("ac-current", ac_current)
    core = mag.CORE
    design = inductor_design.analyse()      # the inductor stays the one designed for 100 kHz
    turns = design["steps"]["turns"]["value"]
    diameter = design["steps"]["wire"]["diameter"]["value"] if wire_diameter is None else mag.positive("wire-diameter", wire_diameter)
    if diameter > core.window_width / 2.0:
        raise ValueError(f"wire-diameter must not exceed {1e3 * core.window_width / 2.0:.1f} mm: two layers have to fit into the window")
    current, ripple = design["inputs"]["current"]["value"], design["inputs"]["ripple"]["value"] * 100e3 / frequency
    # The ripple of the cell is set by voltage, inductance and frequency: it falls as the frequency rises.
    swing = design["inputs"]["inductance"]["value"] * ripple / (2.0 * turns * core.area)      # amplitude, T
    density = core.loss_density_triangle(frequency, swing)
    reference = 0.1
    if abs(sine_by_igse(core, frequency, reference) / core.loss_density_sine(frequency, reference) - 1.0) > 1e-4:
        raise ValueError("internal check failed: the generalised equation does not reproduce Steinmetz for a sine")
    winding = mag.round_wire(diameter, turns, frequency, core)
    if winding["layers"] * diameter > core.window_width:
        raise ValueError("the winding does not fit into the window with this wire")
    ripple_rms = ripple / math.sqrt(12.0)
    p_dc = current * current * winding["r_dc"]
    p_ac = ripple_rms * ripple_rms * winding["r_dc"] * winding["factor"]
    p_core = density * core.volume
    total = p_dc + p_ac + p_core
    if wire_diameter is None and frequency == 100e3 and abs(p_dc + ripple_rms ** 2 * winding["r_dc"] - design["checks"]["copper_loss"]["value"]) > 1e-9:
        raise ValueError("internal check failed: the copper loss differs from the design lab's")

    def diameter_row(d: float) -> dict:
        w = mag.round_wire(d, turns, frequency, core, layers=2)
        return {"diameter": q(d, "m"), "thickness_in_skin_depths": q(w["thickness_in_skin_depths"], "1"), "dc_resistance": q(w["r_dc"], "Ohm"),
                "ac_factor": q(w["factor"], "1"), "ac_resistance": q(w["r_dc"] * w["factor"], "Ohm"),
                "loss": q(ac_current * ac_current * w["r_dc"] * w["factor"], "W"), "loss_at_dc": q(ac_current * ac_current * w["r_dc"], "W")}

    def frequency_row(f: float) -> dict:
        r = ripple * frequency / f
        b = design["inputs"]["inductance"]["value"] * r / (2.0 * turns * core.area)
        w = mag.round_wire(diameter, turns, f, core)
        return {"frequency": q(f, "Hz"), "ripple": q(r, "A"), "flux_swing_amplitude": q(b, "T"),
                "core_loss": q(core.loss_density_triangle(f, b) * core.volume, "W"),
                "winding_loss_of_the_ripple": q(r * r / 12.0 * w["r_dc"] * w["factor"], "W"), "ac_factor": q(w["factor"], "1")}

    rows = [diameter_row(d) for d in DIAMETERS]
    best = min(rows, key=lambda r: r["loss"]["value"])
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"frequency": q(frequency, "Hz"), "wire_diameter": q(diameter, "m"), "ac_current": q(ac_current, "A"), "turns": turns,
                   "average_current": q(current, "A"), "ripple": q(ripple, "A"), "note": mag.NOTE},
        "material": {"loss_density_at_the_reference": q(core.loss_reference, "W/m^3"), "reference_frequency": q(core.f_reference, "Hz"),
                     "reference_flux_density": q(core.b_reference, "T"), "alpha": q(core.alpha, "1"), "beta": q(core.beta, "1")},
        "core_loss": {
            "flux_swing_amplitude": q(swing, "T"), "loss_density": q(density, "W/m^3"), "loss": q(p_core, "W"), "volume": q(core.volume, "m^3"),
            "with_a_swing_of_100_mT": {"loss_density_sine": q(core.loss_density_sine(frequency, reference), "W/m^3"),
                                       "loss_density_triangle": q(core.loss_density_triangle(frequency, reference), "W/m^3"),
                                       "loss_sine": q(core.loss_density_sine(frequency, reference) * core.volume, "W"),
                                       "loss_triangle": q(core.loss_density_triangle(frequency, reference) * core.volume, "W")},
            "triangle_over_sine": q(core.loss_density_triangle(frequency, reference) / core.loss_density_sine(frequency, reference), "1"),
            "doubling_the_flux_density_multiplies_by": q(2.0 ** core.beta, "1"), "doubling_the_frequency_multiplies_by": q(2.0 ** core.alpha, "1"),
            "curves": [{"frequency": q(f, "Hz"), "points": [{"flux_density": q(b, "T"), "loss_density": q(core.loss_density_sine(f, b), "W/m^3")}
                                                            for b in (0.015, 0.02, 0.05, 0.1, 0.2, 0.3)]} for f in (50e3, 100e3, 200e3)],
            "against_duty": [{"duty": q(d, "1"), "triangle_over_sine": q(core.loss_density_triangle(frequency, reference, d) / core.loss_density_sine(frequency, reference), "1")}
                             for d in (0.1, 0.2, 0.3, 0.4, 0.5)],
        },
        "winding": {
            "skin_depth": q(mag.skin_depth(frequency), "m"), "wire_diameter": q(diameter, "m"), "layers": winding["layers"],
            "thickness_in_skin_depths": q(winding["thickness_in_skin_depths"], "1"), "dc_resistance": q(winding["r_dc"], "Ohm"),
            "ac_factor": q(winding["factor"], "1"), "ac_resistance": q(winding["r_dc"] * winding["factor"], "Ohm"),
            "ripple_rms": q(ripple_rms, "A"), "loss_of_the_average_current": q(p_dc, "W"), "loss_of_the_ripple": q(p_ac, "W"),
        },
        "against_diameter": rows,
        "best_diameter": best["diameter"],
        "against_frequency": [frequency_row(f) for f in FREQUENCIES],
        "budget": {"copper_average_current": q(p_dc, "W"), "copper_ripple": q(p_ac, "W"), "core": q(p_core, "W"), "total": q(total, "W"),
                   "temperature_rise": q(total * core.r_thermal, "K"), "thermal_resistance": q(core.r_thermal, "K/W")},
        "aipe_magnetics_design": tool_check(core, frequency, swing),
        "assumptions": ["Steinmetz and the improved generalised Steinmetz equation without DC bias; Dowell at the switching frequency only.", mag.NOTE],
        "limitations": ["Model results with assumed parameters, not measurements."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--frequency", type=float, default=100e3, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--wire-diameter", type=float, default=None, help="wire diameter in m (default: the designed wire)")
    parser.add_argument("--ac-current", type=float, default=2.5, help="RMS alternating current for the comparison of diameters, in A (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.frequency, args.wire_diameter, args.ac_current)


if __name__ == "__main__":
    mag.run_cli(main)
