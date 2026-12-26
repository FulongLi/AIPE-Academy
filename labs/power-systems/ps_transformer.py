"""Lab - The transformer T1 in the course network: connection, phase shift, voltage cost and taps.

Purpose
    Take the transformer T1 of labs/power-systems/network_design.py (100 kVA, 11 kV / 400 V, Dyn11, 4 % impedance,
    five tap positions on the 11 kV winding) and answer four questions. What do a delta on one side and an earthed
    star on the other do to the ratio and to the phase of the voltages? What voltage does the transformer cost at the
    load it carries? What does a load on one phase of the star look like from the delta side? And which tap position
    keeps the busbars behind it inside the voltage band?

Inputs (SI units)
    --tap          tap position of T1, -2 to 2 (default 0, the nominal ratio); a negative position has fewer turns on
                   the 11 kV winding and raises the low voltage
    --load-power   active power of the load at bus 3 in W (default: the design's 40e3), at the design's power factor

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value and none describes a
    real site. The voltage band of 5 % is assumed and is no standard's number. Balanced three-phase steady state for
    the voltages and the flow; ideal windings for the connection (no magnetising current); the transformer is its
    series impedance behind an ideal ratio. The voltages come from the solver of ps_network.py.

Outputs (JSON)
    connection      the vector group, the voltage of each winding, the turns ratio, the phase shift and the clock number
    per_unit        r + jx of T1, the flow it carries in the case, its loading, its loss, and the voltage it costs:
                    by r p + x q and from the solver; the same for cable A, for comparison
    single_phase    a load on phase a of the star alone: the currents in the 11 kV lines and their sequence components
    zero_sequence   which connections let zero-sequence current pass
    taps            for every position: the ratio, the voltages of the four buses, which are inside the band
    choice          the positions that keep every bus inside the band, and the one that leaves the smallest deviation

Validation performed by the script
    The phase shift found from the winding connection is 30 degrees and the ratio of the line voltages is the ratio
    of the two base voltages. The currents of the single-phase load add up to zero on the delta side and carry no
    zero-sequence component there, and the ampere-turns of every limb balance. Without load, bus 2 stands at one over
    the tap ratio. The lab raises an error if one of these fails.

Limits
    No magnetising branch, no saturation, no inrush, no losses beyond the series resistance; the taps are off-load
    positions, not a controller. Positive-sequence voltages only in the flow. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_transformer.py
    python labs/power-systems/ps_transformer.py --tap -1
    python labs/power-systems/ps_transformer.py --load-power 50e3
"""
from __future__ import annotations

import argparse
import cmath
import math

import network_design as nd
from ps_network import Case, cq, finite, header, q, require, run_cli, solve

MODEL = "aipe-academy-ps-transformer-1"
TAPS = nd.T1_TAPS                                   # the steps of the interactive figure
ASSUMED = list(nd.ASSUMED)
LIMITATIONS = [
    "Ideal windings for the connection; the transformer in the network is its series impedance behind an ideal ratio, without a magnetising branch.",
    "Off-load tap positions, each solved as a steady state; no tap-changer control.",
    "A model result, not a measurement.",
]
A = cmath.rect(1.0, 2.0 * math.pi / 3.0)            # the operator that turns a phasor by 120 degrees
ABOVE, INSIDE = "a bus above the band", "all inside the band"   # verdicts are read-outs: 24 characters at most


def verdict_of(below: list[int], above: bool) -> str:
    """The band verdict in words: every bus below the band is named."""
    if above:
        return ABOVE
    if not below:
        return INSIDE
    if len(below) == 1:
        return f"bus {below[0]} below the band"
    if len(below) == 2:
        return f"bus {below[0]} and {below[1]} below band"
    return "bus " + ", ".join(str(bus) for bus in below) + " below band"


def connection() -> dict:
    """Dyn11 from its windings: each low-voltage winding shares a limb with the delta winding between two 11 kV lines."""
    v_hv_phase = nd.V_BASE_HV / math.sqrt(3.0)
    hv = [v_hv_phase * A ** (-k) for k in range(3)]                  # line-to-neutral voltages of the 11 kV side, A, B, C
    delta = [hv[k] - hv[(k + 1) % 3] for k in range(3)]              # voltages of the delta windings: A to B, B to C, C to A
    v_lv_winding = nd.V_BASE_LV / math.sqrt(3.0)                     # a star winding carries the phase voltage
    turns = abs(delta[0]) / v_lv_winding
    lv = [x / turns for x in delta]                                  # the low-voltage phase voltages a, b, c
    shift = math.degrees(cmath.phase(lv[0] / hv[0]))
    return {
        "vector_group": nd.T1_VECTOR_GROUP,
        "hv_winding_voltage": q(abs(delta[0]), "V"), "lv_winding_voltage": q(v_lv_winding, "V"),
        "turns_ratio": q(turns, "1"), "line_voltage_ratio": q(nd.V_BASE_HV / nd.V_BASE_LV, "1"),
        "turns_over_line_ratio": q(turns / (nd.V_BASE_HV / nd.V_BASE_LV), "1"),
        "phase_shift": q(shift, "deg"), "low_voltage_leads": shift > 0.0,
        "clock": int(round((360.0 - shift) / 30.0)) % 12,
        "hv_phase_voltages": [cq(x, "V") for x in hv], "hv_line_voltages": [cq(x, "V") for x in delta], "lv_phase_voltages": [cq(x, "V") for x in lv],
    }


def single_phase(current: float) -> dict:
    """A load between line a and the neutral alone, returning in the neutral conductor to the star point: what the 11 kV lines carry."""
    turns = connection()["turns_ratio"]["value"]
    lv = [complex(current), 0j, 0j]
    winding = [x / turns for x in lv]                                # ampere-turns balance limb by limb
    lines = [winding[k] - winding[(k + 2) % 3] for k in range(3)]    # line A feeds winding AB and takes back from winding CA
    sequence = lambda x: {"zero": abs(sum(x) / 3.0), "positive": abs((x[0] + A * x[1] + A ** 2 * x[2]) / 3.0),
                          "negative": abs((x[0] + A ** 2 * x[1] + A * x[2]) / 3.0)}
    s_lv, s_hv = sequence(lv), sequence(lines)
    return {
        "load_current": q(current, "A"), "neutral_current": q(abs(sum(lv)), "A"),
        "delta_winding_current": q(abs(winding[0]), "A"),
        "hv_line_currents": [q(abs(x), "A") for x in lines], "hv_sum": q(abs(sum(lines)), "A"),
        "lv_sequence": {name: q(value, "A") for name, value in s_lv.items()},
        "hv_sequence": {name: q(value, "A") for name, value in s_hv.items()},
    }


ZERO_SEQUENCE = [
    {"connection": "Dyn", "from_star_side": "passes: the earthed star point is the return, the delta lets the balancing current circulate",
     "from_delta_side": "blocked: three wires without a return", "through": False},
    {"connection": "YNyn", "from_star_side": "passes when both star points are earthed", "from_delta_side": "", "through": True},
    {"connection": "Yyn", "from_star_side": "blocked: no winding can balance the ampere-turns", "from_delta_side": "", "through": False},
    {"connection": "Dy", "from_star_side": "blocked: the star point is not earthed", "from_delta_side": "blocked", "through": False},
]


def cost(z: complex, received: complex, v_receiving: float, v_sending: float) -> dict:
    """The voltage a series impedance costs at the power it delivers: r p + x q over the voltage, and the solver's value."""
    active, reactive = z.real * received.real / v_receiving, z.imag * received.imag / v_receiving
    return {"r_p": q(active, "pu"), "x_q": q(reactive, "pu"), "approximation": q(active + reactive, "pu"), "solved": q(v_sending - v_receiving, "pu"),
            "share_of_reactive_power": q(reactive / (active + reactive), "1")}


def tap_row(tap: int, load_power: float) -> dict:
    s = solve(Case(tap=tap, load_power=load_power))
    v = {bus: abs(x) for bus, x in s["voltage"].items()}
    low, high = 1.0 - nd.VOLTAGE_BAND, 1.0 + nd.VOLTAGE_BAND
    inside = {bus: low <= x <= high for bus, x in v.items()}
    below = [bus for bus, x in sorted(v.items()) if x < low]
    verdict = verdict_of(below, any(x > high for x in v.values()))
    return {"tap": tap, "ratio": q(1.0 + tap * nd.T1_TAP_STEP, "pu"), "voltage": {str(bus): q(x, "pu") for bus, x in v.items()},
            "inside": {str(bus): ok for bus, ok in inside.items()}, "below": below, "all_inside": all(inside.values()), "verdict": verdict,
            "largest_deviation": q(max(abs(x - 1.0) for bus, x in v.items() if bus != 1), "pu"), "loss": q(s["loss"] * nd.S_BASE, "W")}


def analyse(tap: int = 0, load_power: float = nd.LOAD_POWER) -> dict:
    require(tap in nd.T1_TAPS, f"the tap position must be one of {', '.join(str(t) for t in nd.T1_TAPS)}")
    finite("the load power", load_power, least=0.0)
    zt, za = nd.transformer_impedance(), nd.cable_impedance(nd.CABLE_A_LENGTH)
    case = Case(tap=tap, load_power=load_power)
    s = solve(case)
    v = {bus: abs(x) for bus, x in s["voltage"].items()}
    through, cable = s["flows"][(1, 2)], s["flows"][(2, 3)]
    conn = connection()
    rows = [tap_row(t, load_power) for t in nd.T1_TAPS]
    allowed = [row["tap"] for row in rows if row["all_inside"]]
    best = min(rows, key=lambda row: row["largest_deviation"]["value"])
    idle = solve(Case(tap=tap, load_power=0.0, converter_power=0.0))
    one_phase = single_phase(abs(nd.load()) * nd.i_base(nd.V_BASE_LV))

    result = {
        **header(MODEL, "numerical-simulation", ASSUMED, LIMITATIONS),
        "inputs": {"tap": tap, "load_power": q(load_power, "W")},
        "connection": conn,
        "per_unit": {
            "r": q(zt.real, "pu"), "x": q(zt.imag, "pu"), "impedance": q(abs(zt), "pu"),
            "delivered": {"power": q(through["received"].real * nd.S_BASE, "W"), "reactive_power": q(through["received"].imag * nd.S_BASE, "var"),
                          "p": q(through["received"].real, "pu"), "q": q(through["received"].imag, "pu")},
            "loading": q(abs(through["current"]) / (nd.T1_RATING / nd.S_BASE), "1"),
            "current_lv": q(abs(through["current"]) * nd.i_base(nd.V_BASE_LV), "A"),
            "cable_losses": q((s["loss"] - through["loss"]) * nd.S_BASE, "W"), "converter_power": q(case.converter_power, "W"),
            "loss": q(through["loss"] * nd.S_BASE, "W"), "reactive_loss": q(through["reactive_loss"] * nd.S_BASE, "var"),
            "cost": cost(zt, through["received"], v[2], v[1] / case.ratio()),
            "cable_a_cost": cost(za, cable["received"], v[3], v[2]),
            "voltage": {str(bus): q(x, "pu") for bus, x in v.items()},
        },
        "single_phase": one_phase,
        "zero_sequence": ZERO_SEQUENCE,
        "taps": rows,
        "choice": {"band": q(nd.VOLTAGE_BAND, "pu"), "positions_inside_the_band": allowed, "smallest_deviation": best["tap"],
                   "step": q(nd.T1_TAP_STEP, "pu"),
                   "step_raises_bus_2_by": q(rows[1]["voltage"]["2"]["value"] - rows[2]["voltage"]["2"]["value"], "pu"),
                   "step_raises_bus_3_by": q(rows[1]["voltage"]["3"]["value"] - rows[2]["voltage"]["3"]["value"], "pu")},
    }

    checks = {
        "phase_shift_is_30_degrees": math.isclose(conn["phase_shift"]["value"], 30.0, abs_tol=1e-9),
        "clock_matches_vector_group": nd.T1_VECTOR_GROUP.endswith(str(conn["clock"])),
        "turns_ratio_is_sqrt3_times_line_ratio": math.isclose(conn["turns_over_line_ratio"]["value"], math.sqrt(3.0), rel_tol=1e-12),
        "no_zero_sequence_on_delta_side": one_phase["hv_sequence"]["zero"]["value"] < 1e-12 and one_phase["hv_sum"]["value"] < 1e-12,
        "no_load_voltage_is_one_over_ratio": math.isclose(abs(idle["voltage"][2]), 1.0 / case.ratio(), rel_tol=1e-9),
        "approximation_close_to_solver": abs(result["per_unit"]["cost"]["approximation"]["value"] - result["per_unit"]["cost"]["solved"]["value"]) < 5e-4,
    }
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")
    result["checks"] = checks
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tap", type=int, default=0, help="tap position of T1 (default: %(default)s)")
    parser.add_argument("--load-power", type=float, default=nd.LOAD_POWER, help="load at bus 3 in W (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.tap, args.load_power)


if __name__ == "__main__":
    run_cli(main)
