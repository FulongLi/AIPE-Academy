"""Lab 4 - What the switches and the DC link carry.

Purpose
    From the switched model of the three-phase two-level inverter, find the average and RMS
    current of a switch position, split into the part the switch conducts (forward) and the part
    its anti-parallel diode conducts (reverse), and the current the DC-link capacitor must absorb.
    Compare them with the classical closed forms, with AIPE-Electrical-Design and, where ngspice
    is installed, with an executed circuit simulation. Then turn the currents into the stress a
    device is chosen on.

Inputs (SI units; defaults are the 10 kW reference point of the module)
    --v-dc 800  --v-ll-rms 400  --f-out 50  --pulses 201  --power 10000  --power-factor 0.9
    --l-phase 2.5e-3  [--leading]
    --scheme spwm|thi|svm     modulation (default spwm)
    --r-on 0.040              ASSUMED on-resistance of a MOSFET position in Ohm, for the loss example
    --v-ce0 1.0 --r-ce 0.030  ASSUMED IGBT threshold voltage (V) and slope resistance (Ohm)
    --v-f0 1.2 --r-f 0.025    ASSUMED diode threshold voltage (V) and slope resistance (Ohm)
    --no-ngspice              do not run the circuit simulation even if ngspice is installed

Outputs (JSON)
    switched_model     phase current, one switch position (forward, reverse, total), DC link
    closed_forms       the same quantities for a sinusoidal current and a continuous duty cycle
    difference         closed form against switched model: the switching ripple the closed forms leave out
    device_stress      blocking voltage, peak, average and RMS current, and the conduction-loss example
    against_current_angle   switch and diode current of the upper position for the same current amplitude at other
                       angles of lag behind the source voltage, and at that of the operating point
    aipe_electrical    cross-check against AIPE-Electrical-Design v0.6.0 (sine-triangle PWM only)
    ngspice            cross-check against the executed ideal-element circuit, or why it was skipped

Validation performed by the script
    Forward minus reverse average equals a third of the DC-link current; forward and reverse RMS
    add up to the position RMS; the power drawn from the DC link equals the power delivered within
    0.1 %; closed forms within 1 % of the switched model.

Limits
    Conduction only: no switching loss, no dead time, no temperature dependence. The device
    parameters of the loss example are assumptions for illustration, not values of any product.
    The cosine in the closed forms is the displacement factor at the BRIDGE terminals, not at the
    source. A model result, not a measurement.

Reproduce
    python labs/power-electronics/inverter_currents.py
    python labs/power-electronics/inverter_currents.py --no-ngspice --power-factor 0.5
"""
from __future__ import annotations

import argparse
import dataclasses
import math
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inverter_core as core  # noqa: E402

MODEL = "three-phase-two-level-switch-and-dc-link-currents"
LAG_ANGLES_DEG = (0.0, 45.0, 60.0, 75.0, 85.0)  # angles of lag tabulated beside that of the operating point


def tool_comparison(op: core.OperatingPoint, scheme: str, position: dict, link: dict) -> dict:
    if scheme != "spwm":
        return {"available": False, "skipped": "AIPE-Electrical-Design v0.6.0 implements sine-triangle PWM only; run with --scheme spwm to compare."}
    tool, tool_op, reason = core.aipe_operating_point(op)
    if tool is None:
        return {"available": False, "skipped": reason}
    analysis = tool.analyse(tool_op)
    switch = analysis["switched_model"]["high_side_switch"]
    rows = {
        "forward_current_avg": (position["forward_avg"], switch["forward_current_avg"]["value"]),
        "forward_current_rms": (position["forward_rms"], switch["forward_current_rms"]["value"]),
        "reverse_current_avg": (position["reverse_avg"], switch["reverse_current_avg"]["value"]),
        "reverse_current_rms": (position["reverse_rms"], switch["reverse_current_rms"]["value"]),
        "dc_link_current_avg": (link["avg"], analysis["switched_model"]["dc_link_current_avg"]["value"]),
        "dc_link_capacitor_current_rms": (link["capacitor_rms"], analysis["switched_model"]["dc_link_capacitor_current_rms"]["value"]),
    }
    return {
        "available": True, "package": "aipe-electrical", "model": analysis["model"], "model_version": analysis["model_version"],
        "comparison": {name: {"lab": lab, "aipe_electrical": ref, "relative_difference": core.relative_difference(lab, ref)}
                       for name, (lab, ref) in rows.items()},
    }


def ngspice_comparison(op: core.OperatingPoint, scheme: str, enabled: bool) -> dict:
    """Run the ideal-element circuit of AIPE-Electrical-Design in ngspice and report its cross-check."""
    if not enabled:
        return {"executed": False, "skipped": "switched off with --no-ngspice"}
    if scheme != "spwm":
        return {"executed": False, "skipped": "the circuit generator of AIPE-Electrical-Design v0.6.0 produces sine-triangle PWM only"}
    tool, tool_op, reason = core.aipe_operating_point(op)
    if tool is None:
        return {"executed": False, "skipped": reason}
    try:
        from aipe_electrical.ngspice.locate import locate_ngspice
        from aipe_electrical.topologies.three_phase_inverter import crosscheck
        from aipe_electrical.topologies.three_phase_inverter.spec import InverterCircuitSpec
    except Exception as error:
        return {"executed": False, "skipped": f"the simulation part of aipe_electrical is not installed ({type(error).__name__}); install the 'sim' extra"}
    if locate_ngspice() is None:
        return {"executed": False, "skipped": "ngspice was not found on this computer; the analytical parts of this lab do not need it"}
    reference = crosscheck.reference_spec(10e3).to_dict()
    reference.update(name="academy-inverter-lab", v_dc=op.v_dc, v_ll_rms=op.v_ll_rms, f_out=op.f_out, pulses=op.pulses,
                     power=op.power, displacement_angle_deg=math.degrees(op.phi), l_phase=op.l_phase)
    try:
        with tempfile.TemporaryDirectory() as folder:
            report = crosscheck.crosscheck_operating_point(InverterCircuitSpec.from_dict(reference), out_dir=folder)
    except Exception as error:
        return {"executed": False, "skipped": f"the ngspice run failed: {type(error).__name__}: {error}"}
    wanted = {"phase_current_rms", "phase_current_peak", "switch_current_avg", "switch_current_rms",
              "dc_link_current_avg", "dc_link_capacitor_current_rms"}
    rows = {row["quantity"]: {"switched_model": row["analytical"], "ngspice": row["simulated"], "unit": row["unit"],
                              "relative_difference": row["relative_difference"]}
            for row in report["rows"] if row["quantity"] in wanted}
    return {
        "executed": True, "ngspice_version": report["simulation"]["ngspice_version"],
        "steady_state": report["simulation"]["valid"], "samples": report["simulation"]["samples"],
        "all_within_tolerance": report["all_within_tolerance"],
        "largest_relative_difference": report["max_abs_relative_difference"],
        "comparison": rows,
        "note": "Circuit of ideal elements generated and reduced by AIPE-Electrical-Design v0.6.0 (nearly lossless on purpose); "
                "the 'switched_model' column is that package's own analytical model. A simulation, not a measurement.",
    }


def at_lag_angle(op: core.OperatingPoint, degrees: float) -> core.OperatingPoint:
    """The operating point with the same current amplitude lagging the source voltage by another angle: the active
    power follows the cosine of the angle."""
    factor = math.cos(math.radians(degrees))
    return dataclasses.replace(op, power_factor=factor, power=op.power * factor / op.power_factor, leading=False)


def angle_sweep(op: core.OperatingPoint, scheme: str = "spwm") -> list[dict]:
    """How switch and diode of the upper position share the same current amplitude as the current falls behind the
    source voltage. One row per angle, ascending; the angle of the operating point is one of them. Switched model."""
    own = math.degrees(op.phi)
    rows = []
    for degrees in sorted({*LAG_ANGLES_DEG, own}):
        point = op if degrees == own else at_lag_angle(op, degrees)
        row = {
            "current_lag_angle": core.q(degrees, "deg"), "is_the_operating_point": degrees == own,
            "power_factor_at_source": core.q(point.power_factor, "1"), "power": core.q(point.power, "W"),
            "phase_current_peak_fundamental": core.q(point.current_peak, "A"),
            "modulation_index": core.q(point.modulation_index, "1"),
            "bridge_voltage_lead_angle": core.q(math.degrees(point.bridge_angle), "deg"),
            "displacement_factor_at_bridge": core.q(point.bridge_displacement_factor, "1"),
            "modulation_index_times_displacement_factor": core.q(point.modulation_index * point.bridge_displacement_factor, "1"),
        }
        if point.modulation_index > core.LINEAR_LIMIT[scheme] + 1e-12:
            row["skipped"] = "switching pattern not computed: at this angle the bridge voltage is outside the linear range of the scheme"
        else:
            position = core.position_currents(core.solve(point, scheme), phase=0, high_side=True)
            row.update({
                "forward_current_avg": core.q(position["forward_avg"], "A"), "forward_current_rms": core.q(position["forward_rms"], "A"),
                "reverse_current_avg": core.q(position["reverse_avg"], "A"), "reverse_current_rms": core.q(position["reverse_rms"], "A"),
            })
        rows.append(row)
    return rows


def analyse(op: core.OperatingPoint | None = None, scheme: str = "spwm", r_on: float = 0.040, v_ce0: float = 1.0,
            r_ce: float = 0.030, v_f0: float = 1.2, r_f: float = 0.025, run_ngspice: bool = True) -> dict:
    op = op or core.OperatingPoint()
    for name, value in (("r_on", r_on), ("v_ce0", v_ce0), ("r_ce", r_ce), ("v_f0", v_f0), ("r_f", r_f)):
        core.positive(name, value)
    solution = core.solve(op, scheme)
    metrics = core.phase_current_metrics(solution)
    position = core.position_currents(solution, phase=0, high_side=True)
    low = core.position_currents(solution, phase=0, high_side=False)
    link = core.dc_link(solution)
    closed = core.closed_form_currents(op.current_peak, op.modulation_index, op.bridge_displacement_factor)
    if abs(3.0 * position["position_avg"] - link["avg"]) > 1e-6 * op.current_peak:
        raise ValueError("internal check failed: three high-side positions do not carry the DC-link current")
    if abs(link["avg"] * op.v_dc - op.power) > 1e-3 * op.power:
        raise ValueError("internal check failed: DC-link power differs from the delivered power")
    pairs = {
        "forward_current_avg": (closed["forward_avg"], position["forward_avg"]),
        "forward_current_rms": (closed["forward_rms"], position["forward_rms"]),
        "reverse_current_avg": (closed["reverse_avg"], position["reverse_avg"]),
        "reverse_current_rms": (closed["reverse_rms"], position["reverse_rms"]),
        "dc_link_capacitor_current_rms": (closed["capacitor_rms"], link["capacitor_rms"]),
    }
    difference = {name: core.q(core.relative_difference(a, b), "1") for name, (a, b) in pairs.items()}
    if max(abs(v["value"]) for v in difference.values()) > 0.01 and op.pulses >= 99:
        raise ValueError("internal check failed: closed forms differ from the switched model by more than 1 %")
    mosfet = r_on * position["position_rms"] ** 2
    igbt = v_ce0 * position["forward_avg"] + r_ce * position["forward_rms"] ** 2
    diode = v_f0 * position["reverse_avg"] + r_f * position["reverse_rms"] ** 2
    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {**core.operating_point_inputs(op), "scheme": scheme},
        "operating_point": {
            "modulation_index": core.q(op.modulation_index, "1"),
            "phase_current_peak_fundamental": core.q(op.current_peak, "A"),
            "displacement_factor_at_source": core.q(op.power_factor, "1"),
            "displacement_factor_at_bridge": core.q(op.bridge_displacement_factor, "1"),
        },
        "switched_model": {
            "phase_current_rms": core.q(metrics["rms"], "A"),
            "phase_current_peak": core.q(metrics["peak"], "A"),
            "high_side_position": {
                "forward_current_avg": core.q(position["forward_avg"], "A"), "forward_current_rms": core.q(position["forward_rms"], "A"),
                "reverse_current_avg": core.q(position["reverse_avg"], "A"), "reverse_current_rms": core.q(position["reverse_rms"], "A"),
                "position_current_rms": core.q(position["position_rms"], "A"),
            },
            "low_side_position_forward_current_rms": core.q(low["forward_rms"], "A"),
            "dc_link_current_avg": core.q(link["avg"], "A"),
            "dc_link_current_rms": core.q(link["rms"], "A"),
            "dc_link_capacitor_current_rms": core.q(link["capacitor_rms"], "A"),
            "dc_link_capacitor_current_rms_over_phase_rms": core.q(link["capacitor_rms"] / metrics["fundamental_rms"], "1"),
        },
        "closed_forms": {
            "forward_current_avg": core.q(closed["forward_avg"], "A"), "forward_current_rms": core.q(closed["forward_rms"], "A"),
            "reverse_current_avg": core.q(closed["reverse_avg"], "A"), "reverse_current_rms": core.q(closed["reverse_rms"], "A"),
            "position_current_rms": core.q(closed["position_rms"], "A"),
            "dc_link_current_avg": core.q(closed["dc_link_avg"], "A"),
            "dc_link_capacitor_current_rms": core.q(closed["capacitor_rms"], "A"),
        },
        "difference_closed_form_vs_switched_model": difference,
        "device_stress": {
            "blocking_voltage": core.q(op.v_dc, "V"),
            "peak_current": core.q(metrics["peak"], "A"),
            "switch_average_current": core.q(position["forward_avg"], "A"),
            "switch_rms_current": core.q(position["forward_rms"], "A"),
            "diode_average_current": core.q(position["reverse_avg"], "A"),
            "diode_rms_current": core.q(position["reverse_rms"], "A"),
            "conduction_loss_example": {
                "parameters_are_assumptions": True,
                "mosfet_position": {"r_on": core.q(r_on, "Ohm"), "loss": core.q(mosfet, "W"),
                                    "formula": "r_on * I_position_rms^2 (the channel conducts in both directions)"},
                "igbt_with_diode_position": {
                    "v_ce0": core.q(v_ce0, "V"), "r_ce": core.q(r_ce, "Ohm"), "v_f0": core.q(v_f0, "V"), "r_f": core.q(r_f, "Ohm"),
                    "igbt_loss": core.q(igbt, "W"), "diode_loss": core.q(diode, "W"), "loss": core.q(igbt + diode, "W"),
                    "formula": "v_ce0 * I_fwd_avg + r_ce * I_fwd_rms^2 + v_f0 * I_rev_avg + r_f * I_rev_rms^2",
                },
                "six_positions_mosfet": core.q(6.0 * mosfet, "W"),
                "six_positions_igbt_with_diode": core.q(6.0 * (igbt + diode), "W"),
            },
        },
        "against_current_angle": angle_sweep(op, scheme),
        "aipe_electrical": tool_comparison(op, scheme, position, link),
        "ngspice": ngspice_comparison(op, scheme, run_ngspice),
        "assumptions": core.COMMON_ASSUMPTIONS + [
            "Stiff DC link: the capacitor carries the whole alternating part of the bridge input current.",
            "The current is taken as linear between switching instants.",
            "Loss example: constant, assumed device parameters; conduction loss only.",
        ],
        "limitations": [
            "No switching loss, no dead time, no temperature dependence, no DC-link source impedance.",
            "A model result, not a measurement; the loss example does not describe any product.",
        ],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    core.add_operating_point_arguments(parser)
    parser.add_argument("--scheme", choices=core.SCHEMES, default="spwm", help="modulation scheme (default: %(default)s)")
    parser.add_argument("--r-on", type=float, default=0.040, help="assumed MOSFET on-resistance in Ohm (default: %(default)s)")
    parser.add_argument("--v-ce0", type=float, default=1.0, help="assumed IGBT threshold voltage in V (default: %(default)s)")
    parser.add_argument("--r-ce", type=float, default=0.030, help="assumed IGBT slope resistance in Ohm (default: %(default)s)")
    parser.add_argument("--v-f0", type=float, default=1.2, help="assumed diode threshold voltage in V (default: %(default)s)")
    parser.add_argument("--r-f", type=float, default=0.025, help="assumed diode slope resistance in Ohm (default: %(default)s)")
    parser.add_argument("--no-ngspice", action="store_true", help="skip the circuit simulation")
    args = parser.parse_args()
    return analyse(core.operating_point_from(args), args.scheme, args.r_on, args.v_ce0, args.r_ce, args.v_f0, args.r_f,
                   run_ngspice=not args.no_ngspice)


if __name__ == "__main__":
    core.run_cli(main)
