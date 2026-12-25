"""Lab - The commutation loop of a half-bridge leg: inductance from geometry, overshoot and ringing.

Purpose
    Take the loop whose current is switched at every edge of a leg (decoupling capacitor, upper
    device, lower device), find the inductance of its board conductors from their geometry, add
    the assumed inductance of the device packages and of the capacitor, and let the circuit
    model of the device lessons (device_core.simulate) say what that inductance costs at
    turn-off: the peak voltage across the device and the ringing after it. Then compare
    layouts: forward and return conductor on two layers against side by side on one layer, a
    leg with and without a decoupling capacitor at the devices, and a fast against a slow
    gate resistor.

    The running design is the 10 kW, 800 V inverter of the device and gate-drive lessons. Its
    loop inductance of 20 nH (device_core.L_LOOP) is not replaced by a second number: the
    default geometry of this lab is one layout that gives it.

Inputs (SI units)
    --spacing                 distance between forward and return conductor in m (default 1.6e-3)
    --width                   width of each conductor in m (default 10e-3)
    --length                  length of the conductor pair in m (default 36e-3)
    --gap                     gap between the conductors when they lie side by side, in m (default 2e-3)
    --dc-link-inductance      inductance of the DC-link capacitor and its connection in H (default 80e-9)
    --decoupling-capacitance  capacitance of the decoupling capacitor in F (default 100e-9)
    --no-sweep                skip the rows against spacing and against loop inductance

Assumptions
    Every layout dimension and every inductance that is not computed is an assumed value and
    describes no product; they are listed in ASSUMED. The conductors are two flat sheets of
    equal width and negligible thickness that carry equal and opposite current, spread evenly
    over the width. The field is taken per unit length (two-dimensional). Device, gate drive and
    switching circuit are those of device_core.py, with the turn-off gate resistance sized in
    gate_drive_sizing.py.

Outputs (JSON)
    running_design   what is taken from the device and gate-drive labs
    geometry         inductance of the conductor pair on two layers and side by side, and the
                     plane formula mu0 h l / w with its error
    budget           the parts of the loop inductance
    turn_off         peak voltage, overshoot, the slope of the loop current at the peak, the
                     ringing frequency, with the default layout
    side_by_side     the same for the conductors on one layer
    decoupling       the loop with and without the capacitor at the devices, and the slow
                     oscillation between that capacitor and the DC-link path
    against_spacing  loop inductance, peak voltage and ringing frequency for a row of spacings
    speed            peak voltage against loop inductance for a fast and for the sized gate
                     resistance, with the turn-off energy of each

Validation performed by the script
    The closed form of the mean logarithmic distance between the two sheets equals a numerical
    double sum. For a spacing far smaller than the width the result equals mu0 h / w. With the
    default geometry the loop inductance equals device_core.L_LOOP and the peak voltage equals
    that of the turn-off of the design (device_core.design_event). The ringing frequency read
    from the trace of the circuit model agrees with 1 / (2 pi sqrt(L C_oss)). The peak voltage
    rises with the spacing. The lab raises an error if one of these fails.

Limits
    A model of a layout, not a measurement and not a field solution. External inductance only:
    the field inside the copper is left out. The two-dimensional formula has no ends: vias, the
    turns at the capacitor and at the devices, and the partial inductances of structures that
    are as wide as they are long are not captured. Evenly spread current is exact for wide
    sheets on two layers; side by side the current crowds towards the facing edges at high
    frequency, so that value is an upper estimate. The fast loop is modelled with a stiff
    voltage behind it; the slow oscillation of the decoupling capacitor against the DC-link
    path is an undamped estimate and is not simulated together with the edge. No
    common-source inductance, no reverse recovery (device_core.py). The overshoot of a real
    board is measured. Nothing here is guidance on insulation distances or on EMC compliance.

Reproduce
    python labs/power-electronics/layout_commutation_loop.py
    python labs/power-electronics/layout_commutation_loop.py --spacing 0.2e-3
    python labs/power-electronics/layout_commutation_loop.py --dc-link-inductance 150e-9 --no-sweep
"""
from __future__ import annotations

import argparse
import math

import device_core as dev
import gate_drive_dead_time as protection

MODEL = "layout-commutation-loop-v1"
MU0 = 4.0e-7 * math.pi                      # H/m

# Assumed layout of the leg (no product, no standard): see ASSUMED.
WIDTH = 10e-3                               # m, width of the forward and of the return conductor
SPACING = 1.6e-3                            # m, between the two conductors when they lie on two layers
LENGTH = 36e-3                              # m, length of the conductor pair from the capacitor to the devices
GAP = 2e-3                                  # m, between the conductors when they lie side by side on one layer
PACKAGE_INDUCTANCE = 5e-9                   # H, inside each of the two device packages
DC_LINK_PATH_INDUCTANCE = 80e-9             # H, DC-link capacitor and its connection to the leg
DECOUPLING_CAPACITANCE = 100e-9             # F
FAST_R_G = 5.0                              # Ohm, the fast turn-off of the gate-drive lesson (external)
SPACINGS = (0.2e-3, 0.4e-3, 0.8e-3, 1.2e-3, 1.6e-3, 2.4e-3, 3.2e-3)
LOOP_INDUCTANCES = (5e-9, 10e-9, 20e-9, 40e-9, 80e-9, 120e-9)
MAX_LOOP_INDUCTANCE = 400e-9                # H, beyond this the window of the circuit model is too short for the ringing

ASSUMED = [
    "Conductor pair: each conductor 10 mm wide, 36 mm long; 1.6 mm apart on two layers, or side by side with a gap of 2 mm.",
    "Inductance inside each device package: 5 nH.",
    "Inductance of the decoupling capacitor: what remains of the 20 nH of device_core.L_LOOP with the default geometry, 4.0 nH.",
    "DC-link capacitor and its connection to the leg: 80 nH; decoupling capacitor: 100 nF.",
    "Fast gate resistance for comparison: 5 Ohm external, a value of the sweep of gate_drive_sizing.py.",
    "Loop resistance 0.1 Ohm, device figures, gate voltages and the sized gate resistance: device_core.py.",
    "Design limit of the device voltage: 80 % of the blocking voltage, as in the gate-drive labs; taken from no standard.",
]


# ----------------------------------------------------------------------------- inductance from geometry

def _second_antiderivative(u: float, h: float) -> float:
    """Second antiderivative in u of 1/2 ln(u^2 + h^2), without the terms that cancel in a second difference."""
    s = u * u + h * h
    if s == 0.0:
        return 0.0
    return 0.25 * (u * u - h * h) * math.log(s) - 0.75 * u * u + (h * u * math.atan(u / h) if h > 0.0 else 0.0)


def mean_log_distance(width: float, dx: float, dy: float) -> float:
    """Mean of ln(distance) between a point of one sheet and a point of the other.

    Both sheets are `width` wide and lie flat; their centres are dx apart along the width and dy apart across it.
    """
    g = _second_antiderivative
    return (g(dx + width, dy) + g(dx - width, dy) - 2.0 * g(dx, dy)) / (width * width)


def mean_log_distance_numerical(width: float, dx: float, dy: float, n: int = 120) -> float:
    """The same by a double midpoint sum; used only to check the closed form."""
    total = 0.0
    for i in range(n):
        a = (i + 0.5) / n * width
        for j in range(n):
            b = dx + (j + 0.5) / n * width
            total += 0.5 * math.log((a - b) ** 2 + dy * dy)
    return total / (n * n)


def sheet_pair_inductance(width: float, dx: float, dy: float) -> float:
    """External inductance per metre of two flat sheets with equal and opposite, evenly spread current.

    From the energy of the field: a filament carries the vector potential -mu0 I ln(r) / (2 pi), and the energy
    1/2 L' I^2 is half the sum of current times potential over both sheets. The self term of a sheet of width w
    is ln(w) - 3/2, the mutual term is the mean logarithmic distance between the sheets.
    """
    dev.positive("width", width)
    if dy == 0.0 and abs(dx) < width:
        raise ValueError("the two conductors overlap: with no spacing between layers the gap must be positive")
    return MU0 / math.pi * (mean_log_distance(width, dx, dy) - (math.log(width) - 1.5))


def on_two_layers(width: float, spacing: float, length: float) -> float:
    """Forward and return conductor one above the other, `spacing` apart: inductance in H."""
    return sheet_pair_inductance(width, 0.0, spacing) * length


def side_by_side(width: float, gap: float, length: float) -> float:
    """Forward and return conductor on one layer with `gap` between their edges: inductance in H."""
    return sheet_pair_inductance(width, width + gap, 0.0) * length


def plane_formula(width: float, spacing: float, length: float) -> float:
    """mu0 h l / w: the field I / w between two wide planes, and none outside."""
    return MU0 * spacing * length / width


BOARD_DEFAULT = on_two_layers(WIDTH, SPACING, LENGTH)
CAPACITOR_INDUCTANCE = dev.L_LOOP - 2.0 * PACKAGE_INDUCTANCE - BOARD_DEFAULT   # H, the remainder of the 20 nH


def loop_inductance(board: float) -> float:
    """Loop of the leg with the decoupling capacitor: device_core.L_LOOP with the default board, exactly."""
    return dev.L_LOOP + (board - BOARD_DEFAULT)


# ----------------------------------------------------------------------------- what the inductance costs

def ringing_frequency(l_loop: float, v_dc: float = dev.V_DC) -> float:
    """Loop inductance against the output capacitance of the device that has turned off, at the DC-link voltage."""
    return 1.0 / (2.0 * math.pi * math.sqrt(l_loop * dev.MOSFET.c_oss(v_dc)))


def ringing_from_trace(event: dev.Event) -> float:
    """Frequency of the oscillation after the peak, from the spacing of the last maxima of the drain voltage."""
    v, t = event.v_ds, event.time
    first = max(range(len(v)), key=lambda k: v[k])
    maxima = [k for k in range(first + 1, len(v) - 1) if v[k] > v[k - 1] and v[k] >= v[k + 1]]
    if len(maxima) < 4:
        raise ValueError("internal check failed: the trace of the circuit model holds too few periods of the ringing")
    last = maxima[-4:]
    return (len(last) - 1) / (t[last[-1]] - t[last[0]])


def turn_off(l_loop: float, r_g: float = dev.R_G_OFF_EXT) -> dict:
    """One turn-off of the lower device at the peak load current, with the given loop inductance (plain numbers)."""
    dev.positive("loop inductance", l_loop)
    if l_loop > MAX_LOOP_INDUCTANCE:
        raise ValueError(f"the loop inductance of {l_loop * 1e9:.0f} nH is beyond the {MAX_LOOP_INDUCTANCE * 1e9:.0f} nH this lab models")
    event = dev.simulate("off", dev.MOSFET, dev.V_DC, dev.I_LOAD, r_g, 25.0, l_loop)
    k = max(range(len(event.v_ds)), key=lambda j: event.v_ds[j])
    peak = event.v_ds[k]
    loop_current = dev.I_LOAD - event.i_drain[k]            # A, what the loop carries towards the DC link at the peak
    # Kirchhoff round the loop at the instant of the peak: what stands across the inductance.
    inductive = peak + event.v_top[k] - dev.V_DC - dev.R_LOOP * loop_current
    c_oss = dev.MOSFET.c_oss(dev.V_DC)
    return {
        "event": event, "peak": peak, "overshoot": peak - dev.V_DC, "inductive": inductive, "resistive": dev.R_LOOP * loop_current,
        "slope_at_peak": inductive / l_loop, "slope_10_90": event.metrics["di_dt"], "dv_dt": event.metrics["dv_dt"],
        "energy": event.metrics["e_channel"], "ringing": ringing_frequency(l_loop),
        "impedance": math.sqrt(l_loop / c_oss),
    }


def turn_off_block(l_loop: float, r_g: float = dev.R_G_OFF_EXT) -> dict:
    t = turn_off(l_loop, r_g)
    return {
        "loop_inductance": dev.q(l_loop, "H"), "external_gate_resistance": dev.q(r_g, "Ohm"),
        "peak_voltage": dev.q(t["peak"], "V"), "overshoot": dev.q(t["overshoot"], "V"),
        "loop_current_slope_at_peak": dev.q(t["slope_at_peak"], "A/s"),
        "inductive_part_of_overshoot": dev.q(t["inductive"], "V"), "resistive_part_of_overshoot": dev.q(t["resistive"], "V"),
        "current_slope_10_90": dev.q(t["slope_10_90"], "A/s"),
        "inductance_times_10_90_slope": dev.q(l_loop * t["slope_10_90"], "V"),
        "voltage_slope_10_90": dev.q(t["dv_dt"], "V/s"),
        "ringing_frequency": dev.q(t["ringing"], "Hz"),
        "characteristic_impedance": dev.q(t["impedance"], "Ohm"),
        "turn_off_energy": dev.q(t["energy"], "J"),
    }


def spacing_row(spacing: float, width: float = WIDTH, length: float = LENGTH) -> dict:
    board = on_two_layers(width, spacing, length)
    loop = loop_inductance(board)
    t = turn_off(loop)
    return {"spacing": dev.q(spacing, "m"), "board_inductance": dev.q(board, "H"), "loop_inductance": dev.q(loop, "H"),
            "peak_voltage": dev.q(t["peak"], "V"), "overshoot": dev.q(t["overshoot"], "V"),
            "ringing_frequency": dev.q(t["ringing"], "Hz")}


def speed_row(r_g: float, inductances=LOOP_INDUCTANCES) -> dict:
    points = [turn_off(l, r_g) for l in inductances]
    return {"external_gate_resistance": dev.q(r_g, "Ohm"),
            "against_loop_inductance": [{"loop_inductance": dev.q(l, "H"), "peak_voltage": dev.q(p["peak"], "V")}
                                        for l, p in zip(inductances, points)]}


def check(condition: bool, what: str) -> None:
    if not condition:
        raise ValueError(f"internal check failed: {what}")


def analyse(spacing: float = SPACING, width: float = WIDTH, length: float = LENGTH, gap: float = GAP,
            dc_link_inductance: float = DC_LINK_PATH_INDUCTANCE, decoupling_capacitance: float = DECOUPLING_CAPACITANCE,
            sweep: bool = True) -> dict:
    spacing, width, length = dev.positive("spacing", spacing), dev.positive("width", width), dev.positive("length", length)
    gap = dev.positive("gap", gap)
    dc_link_inductance = dev.positive("dc_link_inductance", dc_link_inductance)
    decoupling_capacitance = dev.positive("decoupling_capacitance", decoupling_capacitance)
    device = dev.MOSFET
    limit = protection.VOLTAGE_LIMIT_SHARE * device.v_rated

    board = on_two_layers(width, spacing, length)
    board_side = side_by_side(width, gap, length)
    plane = plane_formula(width, spacing, length)
    fixed = 2.0 * PACKAGE_INDUCTANCE + CAPACITOR_INDUCTANCE
    loop = loop_inductance(board)
    loop_side = loop_inductance(board_side)
    loop_without = 2.0 * PACKAGE_INDUCTANCE + board + dc_link_inductance
    check(loop > 0.0, "the loop inductance is not positive")

    # ---- validation
    for dx, dy in ((0.0, SPACING), (WIDTH + GAP, 0.0)):
        closed, summed = mean_log_distance(WIDTH, dx, dy), mean_log_distance_numerical(WIDTH, dx, dy)
        check(abs(closed - summed) < 2e-4, "the closed form of the mean logarithmic distance differs from the double sum")
    thin = sheet_pair_inductance(WIDTH, 0.0, 1e-4 * WIDTH)
    check(abs(thin / (MU0 * 1e-4) - 1.0) < 1e-3, "two close sheets do not give mu0 h / w")
    check(board < plane, "the sheet pair must lie below the plane formula, which has no field outside the pair")
    check(loop_inductance(BOARD_DEFAULT) == dev.L_LOOP, "the default geometry does not give the loop inductance of device_core")
    check(CAPACITOR_INDUCTANCE > 0.0, "the default board alone exceeds the loop inductance of device_core")
    design = dev.design_event("off").metrics["v_ds_peak"]
    check(abs(turn_off(dev.L_LOOP)["peak"] - design) < 1e-9, "the default loop does not reproduce the turn-off of the design")

    now = turn_off(loop)
    ringing_trace = ringing_from_trace(now["event"])
    check(abs(ringing_trace / now["ringing"] - 1.0) < 0.05, "the ringing of the circuit model is not that of L and C_oss")
    without = turn_off(loop_without)
    slow_l = dc_link_inductance + CAPACITOR_INDUCTANCE
    fast = turn_off(loop, FAST_R_G)

    result = {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"spacing": dev.q(spacing, "m"), "width": dev.q(width, "m"), "length": dev.q(length, "m"), "gap": dev.q(gap, "m"),
                   "dc_link_path_inductance": dev.q(dc_link_inductance, "H"),
                   "decoupling_capacitance": dev.q(decoupling_capacitance, "F"),
                   "package_inductance_each": dev.q(PACKAGE_INDUCTANCE, "H")},
        "running_design": {
            "dc_link_voltage": dev.q(dev.V_DC, "V"), "switched_current": dev.q(dev.I_LOAD, "A"),
            "switching_frequency": dev.q(dev.F_SW, "Hz"),
            "loop_inductance_of_the_device_lessons": dev.q(dev.L_LOOP, "H"), "loop_resistance": dev.q(dev.R_LOOP, "Ohm"),
            "external_gate_resistance_turn_off": dev.q(dev.R_G_OFF_EXT, "Ohm"),
            "blocking_voltage": dev.q(device.v_rated, "V"), "design_limit": dev.q(limit, "V"),
            "output_capacitance_at_dc_link_voltage": dev.q(device.c_oss(dev.V_DC), "F"),
        },
        "geometry": {
            "on_two_layers": {"inductance_per_length": dev.q(board / length, "H/m"), "board_inductance": dev.q(board, "H"),
                              "enclosed_area": dev.q(spacing * length, "m^2")},
            "plane_formula": {"board_inductance": dev.q(plane, "H"), "error_against_sheet_pair": dev.q(plane / board - 1.0, "1"),
                              "spacing_over_width": dev.q(spacing / width, "1")},
            "side_by_side": {"centre_distance": dev.q(width + gap, "m"), "inductance_per_length": dev.q(board_side / length, "H/m"),
                             "board_inductance": dev.q(board_side, "H"), "enclosed_area": dev.q((width + gap) * length, "m^2"),
                             "ratio_to_two_layers": dev.q(board_side / board, "1")},
        },
        "budget": {
            "device_packages": dev.q(2.0 * PACKAGE_INDUCTANCE, "H"), "decoupling_capacitor": dev.q(CAPACITOR_INDUCTANCE, "H"),
            "board": dev.q(board, "H"), "loop": dev.q(loop, "H"), "fixed_part": dev.q(fixed, "H"),
            "board_share": dev.q(board / loop, "1"),
        },
        "turn_off": {**turn_off_block(loop), "ringing_frequency_from_trace": dev.q(ringing_trace, "Hz"),
                     "margin_to_design_limit": dev.q(limit - now["peak"], "V")},
        "side_by_side": {**turn_off_block(loop_side), "board_inductance": dev.q(board_side, "H")},
        "decoupling": {
            "without": {**turn_off_block(loop_without), "dc_link_path": dev.q(dc_link_inductance, "H"),
                        "exceeds_design_limit": without["peak"] > limit},
            "with": {"loop_inductance": dev.q(loop, "H"), "peak_voltage": dev.q(now["peak"], "V"),
                     "overshoot": dev.q(now["overshoot"], "V")},
            "slow_oscillation": {
                "inductance": dev.q(slow_l, "H"), "capacitance": dev.q(decoupling_capacitance, "F"),
                "frequency": dev.q(1.0 / (2.0 * math.pi * math.sqrt(slow_l * decoupling_capacitance)), "Hz"),
                "voltage_swing_bound": dev.q(dev.I_LOAD * math.sqrt(slow_l / decoupling_capacitance), "V"),
                "note": "Undamped estimate: the capacitor takes the step of the load current until the DC-link path has followed.",
            },
        },
        "speed": {
            "fast": {**turn_off_block(loop, FAST_R_G), "exceeds_design_limit": fast["peak"] > limit},
            "sized": {"external_gate_resistance": dev.q(dev.R_G_OFF_EXT, "Ohm"), "peak_voltage": dev.q(now["peak"], "V"),
                      "turn_off_energy": dev.q(now["energy"], "J"), "voltage_slope_10_90": dev.q(now["dv_dt"], "V/s")},
            "fast_without_decoupling": {"peak_voltage": dev.q(turn_off(loop_without, FAST_R_G)["peak"], "V"),
                                        "exceeds_design_limit": turn_off(loop_without, FAST_R_G)["peak"] > limit},
        },
        "assumptions": ASSUMED + ["Two flat sheets of negligible thickness with evenly spread, equal and opposite current; field per unit length."],
        "limitations": [
            "A model of a layout, not a measurement and not a field solution; the overshoot of a real board is measured.",
            "External inductance only; no ends, vias or connections; partial inductances of wide, short structures are not captured.",
            "Side by side the current crowds towards the facing edges at high frequency, so that value is an upper estimate.",
            "The slow oscillation of the decoupling capacitor is an undamped estimate, not simulated together with the edge.",
            "No common-source inductance and no reverse recovery. " + dev.COMMON_LIMITATIONS[0],
            "Not guidance on insulation distances or on EMC compliance.",
        ],
    }
    if sweep:
        rows = [spacing_row(s, width, length) for s in SPACINGS]
        peaks = [r["peak_voltage"]["value"] for r in rows]
        check(all(b > a for a, b in zip(peaks, peaks[1:])), "the peak voltage does not rise with the spacing")
        result["against_spacing"] = rows
        result["speed"]["rows"] = [speed_row(FAST_R_G), speed_row(dev.R_G_OFF_EXT)]
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--spacing", type=float, default=SPACING, help="distance between forward and return conductor in m (default: %(default)s)")
    parser.add_argument("--width", type=float, default=WIDTH, help="width of each conductor in m (default: %(default)s)")
    parser.add_argument("--length", type=float, default=LENGTH, help="length of the conductor pair in m (default: %(default)s)")
    parser.add_argument("--gap", type=float, default=GAP, help="gap between the conductors side by side in m (default: %(default)s)")
    parser.add_argument("--dc-link-inductance", type=float, default=DC_LINK_PATH_INDUCTANCE,
                        help="inductance of the DC-link capacitor and its connection in H (default: %(default)s)")
    parser.add_argument("--decoupling-capacitance", type=float, default=DECOUPLING_CAPACITANCE,
                        help="capacitance of the decoupling capacitor in F (default: %(default)s)")
    parser.add_argument("--no-sweep", action="store_true", help="skip the rows against spacing and against loop inductance")
    args = parser.parse_args()
    return analyse(args.spacing, args.width, args.length, args.gap, args.dc_link_inductance, args.decoupling_capacitance,
                   not args.no_sweep)


if __name__ == "__main__":
    dev.run_cli(main)
