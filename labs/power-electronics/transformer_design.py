"""Lab - The transformer in a converter: model, volt-seconds, turns, window and leakage.

Purpose
    A transformer fed by a full bridge from 24 V at 100 kHz, delivering 30 W at 12 V: the switching cell's power
    level, now through an isolating transformer on the core of the inductor lessons. Model it by three elements: an
    ideal transformer with the turns ratio, a magnetising inductance and a leakage inductance. Choose the primary
    turns from the volt-seconds and the flux density, see how core loss and copper loss trade against each other
    as the turns change, fill the window, and find the leakage inductance from the geometry of the windings.

Inputs (SI units)
    --primary-turns   number of primary turns, an even number so that the secondary has half of them (default 12)
    --spacing         distance between primary and secondary winding, in m (default 0.3e-3)
    --fill            share of the window that is copper (default 0.3)

Assumptions
    The core and material of magnetics_core.py (assumed, no product), without air gap. A square-wave primary voltage
    of +24 V and -24 V for half a period each, so that the flux density is a triangle between minus and plus its
    peak. Primary and secondary are one layer each, one above the other over the full window height, and each takes
    half of the copper. The load current is a square wave in phase with the voltage. Core loss by the improved
    generalised Steinmetz equation, copper loss with Dowell's factor for one layer, summed over the harmonics of the square-wave current.
    The magnetic field in the window is taken as one-dimensional.

Outputs (JSON)
    model          turns ratio, magnetising and leakage inductance (seen from the primary), their ratio
    design         volt-seconds, peak flux density, wire of both windings, resistances, core loss, copper loss, total
                   loss, temperature rise
    currents       magnetising current (peak), load current seen from the primary, primary RMS current
    against_turns  the design for a range of primary turns
    against_spacing leakage inductance for a range of distances between the windings
    waveforms      primary voltage, flux density, magnetising current and primary current over two periods
    window         the field between the windings and the positions of the layers, for the figure

Validation performed by the script
    The flux density from the volt-seconds equals the one from the magnetising current and the magnetic circuit.
    The energy of the leakage field, integrated over the window, gives the same leakage inductance as the formula.

Limits
    Model results with an assumed core and material, not measurements. Real leakage also has a part outside the
    window and in the ends of the winding; real windings need creepage and clearance that this lab does not design.

Reproduce
    python labs/power-electronics/transformer_design.py
    python labs/power-electronics/transformer_design.py --primary-turns 14
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import magnetics_core as mag  # noqa: E402

MODEL = "aipe-academy-transformer-design-1"
V_PRIMARY, V_SECONDARY, POWER, FREQUENCY = 24.0, 12.0, 30.0, 100e3
TURNS = (8, 10, 12, 14, 16, 20)
SPACINGS = (0.1e-3, 0.2e-3, 0.3e-3, 0.5e-3, 0.8e-3)
q = mag.q


def design(n1: int, spacing: float, fill: float, core: mag.Core = mag.CORE) -> dict:
    n2 = n1 // 2
    volt_seconds = V_PRIMARY / (2.0 * FREQUENCY)                 # one half period
    b_peak = volt_seconds / (2.0 * n1 * core.area)               # the flux swings from -B to +B
    l_m = n1 * n1 / core.reluctance()
    i_m = volt_seconds / (2.0 * l_m)                             # peak of the magnetising triangle
    i_load = POWER / V_PRIMARY                                   # seen from the primary
    copper = fill * core.window_area / 2.0                       # copper area of each winding
    wires = {}
    for name, turns, current in (("primary", n1, math.sqrt(i_load * i_load + i_m * i_m / 3.0)), ("secondary", n2, POWER / V_SECONDARY)):
        area = copper / turns
        diameter = math.sqrt(4.0 * area / math.pi)
        side = diameter * math.sqrt(math.pi / 4.0)
        porosity = min(turns * side / core.window_height, 1.0)
        ratio = side * math.sqrt(porosity) / mag.skin_depth(FREQUENCY)
        r_dc = mag.RHO_COPPER * turns * core.mean_turn / area
        factor = mag.dowell_square(ratio, 1.0)                   # the load current is a square wave: its harmonics count
        wires[name] = {"turns": turns, "diameter": diameter, "r_dc": r_dc, "factor": factor, "current_rms": current,
                       "loss": current * current * r_dc * factor, "fits_in_one_layer": turns * diameter <= core.window_height}
    d1, d2 = wires["primary"]["diameter"], wires["secondary"]["diameter"]
    leakage = mag.MU0 * n1 * n1 * core.mean_turn * (d1 / 3.0 + d2 / 3.0 + spacing) / core.window_height
    p_core = core.loss_density_triangle(FREQUENCY, b_peak) * core.volume
    p_copper = wires["primary"]["loss"] + wires["secondary"]["loss"]
    return {"n1": n1, "n2": n2, "volt_seconds": volt_seconds, "b_peak": b_peak, "l_m": l_m, "i_m": i_m, "i_load": i_load, "wires": wires,
            "leakage": leakage, "p_core": p_core, "p_copper": p_copper, "total": p_core + p_copper, "build": d1 + d2 + spacing,
            "saturates": b_peak > core.b_sat}


def leakage_by_energy(d: dict, spacing: float, core: mag.Core = mag.CORE, steps: int = 3000) -> float:
    """Leakage inductance from the energy of the field in the window, for a current of 1 A in the primary: the field
    rises across the primary layer, is constant between the layers and falls across the secondary."""
    d1, d2 = d["wires"]["primary"]["diameter"], d["wires"]["secondary"]["diameter"]
    peak = d["n1"] * 1.0 / core.window_height                    # A/m
    total, width = 0.0, d1 + spacing + d2
    for k in range(steps):
        x = (k + 0.5) * width / steps
        h = peak * (x / d1 if x < d1 else 1.0 if x < d1 + spacing else (width - x) / d2)
        total += 0.5 * mag.MU0 * h * h * (width / steps)
    return 2.0 * total * core.window_height * core.mean_turn     # W = L i^2 / 2 with i = 1 A


def row(d: dict, core: mag.Core = mag.CORE) -> dict:
    return {"primary_turns": d["n1"], "secondary_turns": d["n2"], "peak_flux_density": q(d["b_peak"], "T"),
            "magnetising_inductance": q(d["l_m"], "H"), "leakage_inductance": q(d["leakage"], "H"), "core_loss": q(d["p_core"], "W"),
            "copper_loss": q(d["p_copper"], "W"), "total_loss": q(d["total"], "W"), "temperature_rise": q(d["total"] * core.r_thermal, "K"),
            "efficiency": q(POWER / (POWER + d["total"]), "1"), "saturates": d["saturates"]}


def waveforms(d: dict) -> list[dict]:
    """Corner points over two periods: the voltage is a square wave, flux and magnetising current are triangles."""
    rows = []
    for k in range(2):
        for x, sign in ((0.0, 1.0), (0.5, -1.0)):
            for edge, level in ((x, -sign), (x + 0.5, sign)):
                rows.append({"period": q(k + edge, "1"), "primary_voltage": q(sign * V_PRIMARY, "V"), "flux_density": q(level * d["b_peak"], "T"),
                             "magnetising_current": q(level * d["i_m"], "A"), "primary_current": q(sign * d["i_load"] + level * d["i_m"], "A")})
    return rows


def analyse(primary_turns: int = 12, spacing: float = 0.3e-3, fill: float = 0.3) -> dict:
    if isinstance(primary_turns, bool) or not isinstance(primary_turns, int) or primary_turns < 2 or primary_turns % 2:
        raise ValueError("primary-turns must be an even whole number of at least 2")
    mag.positive("spacing", spacing)
    mag.positive("fill", fill)
    if fill > 0.6:
        raise ValueError("fill must not exceed 0.6: round wire, insulation and the coil former take the rest of the window")
    core = mag.CORE
    d = design(primary_turns, spacing, fill, core)
    for name, wire in d["wires"].items():
        if not wire["fits_in_one_layer"]:
            raise ValueError(f"the {name} winding does not fit into one layer: {wire['turns']} turns of {1e3 * wire['diameter']:.2f} mm "
                             f"in a window {1e3 * core.window_height:.0f} mm high")
    if d["build"] > core.window_width:
        raise ValueError(f"the windings and their spacing are {1e3 * d['build']:.1f} mm thick and the window {1e3 * core.window_width:.1f} mm wide")
    flux_from_current = primary_turns * d["i_m"] / core.reluctance() / core.area
    if abs(flux_from_current - d["b_peak"]) > 1e-9 * d["b_peak"]:
        raise ValueError("internal check failed: volt-seconds and magnetising current give different flux densities")
    by_energy = leakage_by_energy(d, spacing, core)
    if abs(by_energy - d["leakage"]) > 1e-3 * d["leakage"]:
        raise ValueError("internal check failed: the energy of the leakage field does not give the leakage inductance")
    w1, w2 = d["wires"]["primary"], d["wires"]["secondary"]
    drop = d["i_load"] * (w1["r_dc"] * w1["factor"] + 4.0 * w2["r_dc"] * w2["factor"])   # secondary resistance seen from the primary
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"primary_voltage": q(V_PRIMARY, "V"), "secondary_voltage": q(V_SECONDARY, "V"), "power": q(POWER, "W"), "frequency": q(FREQUENCY, "Hz"),
                   "primary_turns": primary_turns, "spacing": q(spacing, "m"), "fill": q(fill, "1"), "note": mag.NOTE},
        "model_elements": {"turns_ratio": q(primary_turns / d["n2"], "1"), "magnetising_inductance": q(d["l_m"], "H"),
                           "leakage_inductance": q(d["leakage"], "H"), "leakage_over_magnetising": q(d["leakage"] / d["l_m"], "1"),
                           "leakage_by_field_energy": q(by_energy, "H"),
                           "winding_resistance_seen_from_the_primary": q(w1["r_dc"] * w1["factor"] + 4.0 * w2["r_dc"] * w2["factor"], "Ohm")},
        "design": {
            **row(d, core), "volt_seconds_per_half_period": q(d["volt_seconds"], "V s"),
            "windings": {name: {"turns": w["turns"], "wire_diameter": q(w["diameter"], "m"), "dc_resistance": q(w["r_dc"], "Ohm"),
                                "ac_factor": q(w["factor"], "1"), "current_rms": q(w["current_rms"], "A"), "loss": q(w["loss"], "W"),
                                "fits_in_one_layer": w["fits_in_one_layer"]} for name, w in d["wires"].items()},
            "winding_build": q(d["build"], "m"), "secondary_voltage_under_load": q((V_PRIMARY - drop) / 2.0, "V"),
        },
        "currents": {"magnetising_peak": q(d["i_m"], "A"), "load_seen_from_the_primary": q(d["i_load"], "A"), "primary_peak": q(d["i_load"] + d["i_m"], "A"),
                     "primary_rms": q(w1["current_rms"], "A"), "secondary": q(POWER / V_SECONDARY, "A")},
        "against_turns": [row(design(n, spacing, fill, core), core) for n in TURNS],
        "against_spacing": [{"spacing": q(s, "m"), "leakage_inductance": q(design(primary_turns, s, fill, core)["leakage"], "H")} for s in SPACINGS],
        "waveforms": waveforms(d),
        "window": {"primary_thickness": q(w1["diameter"], "m"), "spacing": q(spacing, "m"), "secondary_thickness": q(w2["diameter"], "m"),
                   "field_between_the_windings_per_ampere": q(primary_turns / core.window_height, "1/m"), "window_height": q(core.window_height, "m")},
        "assumptions": ["Square-wave voltage, triangular flux; one layer per winding; one-dimensional field in the window; no air gap.", mag.NOTE],
        "limitations": ["Model results with an assumed core and material, not measurements; insulation distances are not designed."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--primary-turns", type=int, default=12, help="even number of primary turns (default: %(default)s)")
    parser.add_argument("--spacing", type=float, default=0.3e-3, help="distance between the windings in m (default: %(default)s)")
    parser.add_argument("--fill", type=float, default=0.3, help="share of the window that is copper (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.primary_turns, args.spacing, args.fill)


if __name__ == "__main__":
    mag.run_cli(main)
