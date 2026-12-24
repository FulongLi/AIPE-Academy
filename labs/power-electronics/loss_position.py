"""Lab 1 - Conduction and switching loss of one switch position.

Purpose
    Estimate what one switch position of the 10 kW inverter dissipates: conduction, switching
    and dead-time loss for a sinusoidal phase current, at a given junction temperature and
    switching frequency. The switching energy against current is taken from the circuit model
    of the device module and reduced to three coefficients, as one would do with the energy
    curves of a datasheet.

Inputs (SI units)
    --load          share of the rated 10 kW, which scales the phase current (default 1.0)
    --t-j           junction temperature in degC (default 150)
    --f-sw          switching frequency in Hz (default 10050)
    --no-fit        use the stored coefficients without repeating the fit (faster)
    --no-chain      skip the run through the AIPE tools
    --trace         also print the loss over one fundamental period

Assumptions
    See loss_core.py: representative MOSFET with assumed figures, sinusoidal phase current,
    the channel conducts in both directions, hard switching in the half period in which the
    position's own switch carries the current. Phase-current ripple is neglected.

Outputs (JSON)
    fit             switching energy at six currents from the circuit model, the fitted
                    coefficients and how far the stored ones are from them
    loss            conduction, switching, dead-time and total loss of the position, cold and
                    at --t-j, with the share of each
    against_temperature, against_frequency
                    the same against junction temperature and switching frequency, and the
                    frequency at which switching loss equals conduction loss
    igbt            the representative IGBT with diode in the same position
    aipe_chain      the same position computed by the AIPE tools for a device record of the
                    AIPE Semiconductor Database, if those tools are installed

Validation performed by the script
    The closed forms equal the numerical mean of the loss over the fundamental period; the
    switching loss from the fitted coefficients equals the direct average over the circuit
    model within 1 %.

Limits
    A model result, not a measurement. The device record used in aipe_chain is a different
    device from the representative one: the two results are shown side by side, not compared.

Reproduce
    python labs/power-electronics/loss_position.py
    python labs/power-electronics/loss_position.py --t-j 25 --no-chain
    python labs/power-electronics/loss_position.py --f-sw 30000 --no-fit --no-chain
"""
from __future__ import annotations

import argparse
import math

import device_core as dev
import loss_core as lc

MODEL = "loss-position-v1"
RECORD = "wolfspeed_c3m0040120k"
RECORD_TAG = "v3.6.0"


def block(i_peak: float, t_j: float, f_sw: float) -> dict:
    parts = lc.position_loss(i_peak, t_j, f_sw)
    return {
        "junction_temperature": lc.q(t_j, "degC"),
        "conduction": lc.q(parts["conduction"], "W"), "switching": lc.q(parts["switching"], "W"),
        "dead_time": lc.q(parts["dead_time"], "W"), "total": lc.q(parts["total"], "W"),
        "conduction_share": lc.q(parts["conduction"] / parts["total"], "1"),
        "switching_share": lc.q(parts["switching"] / parts["total"], "1"),
    }


def fit_section() -> dict:
    rows, worst = {}, 0.0
    for t_j, stored in lc.E_COEFFICIENTS.items():
        points = lc.switching_energy_points(t_j)
        fresh = lc.fit_quadratic(points)
        loss = lambda c: lc.F_SW * (c[0] / 2.0 + c[1] * lc.I_RATED / math.pi + c[2] * lc.I_RATED ** 2 / 4.0)
        direct = dev.average_switching_energy(dev.R_G_ON_EXT, dev.R_G_OFF_EXT, t_j)["loss"]
        if abs(loss(stored) - direct) > 0.01 * direct:
            raise ValueError("internal check failed: switching loss from the stored coefficients differs from the circuit model")
        worst = max(worst, abs(loss(stored) / loss(fresh) - 1.0))
        rows[f"{t_j:.0f}C"] = {
            "points": [{"current": lc.q(i, "A"), "energy_from_circuit_model": lc.q(e, "J"),
                        "energy_from_fit": lc.q(fresh[0] + fresh[1] * i + fresh[2] * i * i, "J")} for i, e in points],
            "e0": lc.q(fresh[0], "J"), "e1": lc.q(fresh[1], "J/A"), "e2": lc.q(fresh[2], "J/A^2"),
            "stored_e0": lc.q(stored[0], "J"), "stored_e1": lc.q(stored[1], "J/A"), "stored_e2": lc.q(stored[2], "J/A^2"),
            "switching_loss_from_fit": lc.q(loss(fresh), "W"), "switching_loss_averaged_over_circuit_model": lc.q(direct, "W"),
        }
    rows["largest_difference_of_stored_coefficients_in_loss"] = lc.q(worst, "1")
    return rows


def aipe_chain(t_j: float) -> dict:
    """The rated operating point through AIPE Electrical Design (stress) and the AIPE Semiconductor Database (loss)."""
    try:
        import os

        import aipe_devices
        from aipe_devices.repository.json_repository import JsonDeviceRepository
        from aipe_devices.services.loss.switch import SwitchLossEvaluator, operating_point
        from aipe_electrical.topologies.three_phase_inverter import stress as stress_module
    except ImportError as error:
        return {"status": "skipped", "reason": f"needs aipe_electrical with aipe_core, and aipe_devices ({error.name} is not installed); see requirements-labs.txt"}
    _, tool_op, reason = lc.core.aipe_operating_point(lc.OP)
    if tool_op is None:
        return {"status": "skipped", "reason": reason}
    document = stress_module.analytical_stress(tool_op)
    stress = document.switch_classes["class.bridge-switch"]
    device = JsonDeviceRepository(os.path.join(os.path.dirname(aipe_devices.__file__), "_bundled", "canonical")).get(RECORD)
    rows = {}
    for label, temperature in (("25C", 25.0), ("at_junction_temperature", t_j)):
        result = SwitchLossEvaluator(stress, n_parallel=1).evaluate_detailed(
            device=device, operating_point=operating_point(junction_temperature=temperature + 273.15, gate_resistance_on=dev.R_G_ON_EXT,
                                                           gate_resistance_off=dev.R_G_OFF_EXT))
        parts = result.breakdown()
        rows[label] = {"junction_temperature": lc.q(temperature, "degC"), "conduction": lc.q(parts["conduction_loss"], "W"),
                       "switching": lc.q(parts["switching_loss"], "W"), "total": lc.q(parts["total_loss"], "W"),
                       "reverse_recovery": "not evaluated: the record carries no recovery energy" if parts["reverse_recovery_loss"] is None
                       else lc.q(parts["reverse_recovery_loss"], "W"),
                       "coverage_notes": len(result.coverage)}
    return {
        "status": "executed",
        "what": "Component Stress of the rated point from aipe_electrical 0.6.0, loss of the bridge switch from aipe_devices",
        "device_record": RECORD, "part_number": device.part_number if hasattr(device, "part_number") else "C3M0040120K",
        "database_tag": RECORD_TAG, "record_kind": "manufacturer simulation-model values, not measurements",
        "gate_resistance_on": lc.q(dev.R_G_ON_EXT, "Ohm"), "gate_resistance_off": lc.q(dev.R_G_OFF_EXT, "Ohm"),
        "loss": rows,
        "note": "A different device from the representative one of this lab: shown side by side, not as a check of the numbers.",
    }


def analyse(load: float = 1.0, t_j: float = 150.0, f_sw: float = lc.F_SW, fit: bool = True, chain: bool = True, trace: bool = False) -> dict:
    load, f_sw, t_j = lc.positive("load", load), lc.positive("f_sw", f_sw), lc.finite("t_j", t_j)
    if not 25.0 <= t_j <= lc.MOSFET.t_j_max:
        raise ValueError(f"t_j must lie between 25 and {lc.MOSFET.t_j_max:.0f} degC")
    if load > 1.25:
        raise ValueError("load above 1.25 lies outside the currents the switching energy was fitted at")
    i_peak = lc.peak_current(load)
    hot = lc.position_loss(i_peak, t_j, f_sw)
    profile = lc.loss_profile(i_peak, t_j, 48, f_sw)
    if abs(sum(profile) / len(profile) - hot["total"]) > 1e-6 * hot["total"]:
        raise ValueError("internal check failed: closed forms differ from the mean of the loss over the period")
    energy_term = hot["switching"] / f_sw
    e0, e1, e2 = lc.energy_coefficients(t_j)
    peak = max(lc.position_power(2.0 * math.pi * k / 720.0, i_peak, t_j, f_sw) for k in range(720))
    igbt_on, igbt_off = dev.IGBT.switching_energy(lc.V_DC, i_peak)
    closed = lc.core.closed_form_currents(i_peak, lc.OP.modulation_index, lc.OP.bridge_displacement_factor)
    igbt_conduction = (dev.IGBT.v_ce0 * closed["forward_avg"] + dev.IGBT.r_ce * closed["forward_rms"] ** 2
                       + dev.IGBT.diode_v0 * closed["reverse_avg"] + dev.IGBT.diode_r * closed["reverse_rms"] ** 2)
    igbt_switching = (igbt_on + igbt_off) / math.pi * f_sw
    result = {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"load_share": lc.q(load, "1"), "peak_phase_current": lc.q(i_peak, "A"), "junction_temperature": lc.q(t_j, "degC"),
                   "switching_frequency": lc.q(f_sw, "Hz")},
        "design": lc.design_inputs(),
        "energy_coefficients": {"e0": lc.q(lc.energy_coefficients(t_j)[0], "J"), "e1": lc.q(lc.energy_coefficients(t_j)[1], "J/A"),
                                "e2": lc.q(lc.energy_coefficients(t_j)[2], "J/A^2"),
                                "energy_per_period_at_peak_current": lc.q(lc.switching_energy(i_peak, t_j), "J")},
        "loss": {"cold_25C": block(i_peak, 25.0, f_sw), "at_junction_temperature": block(i_peak, t_j, f_sw),
                 "hot_over_cold": lc.q(hot["total"] / lc.position_loss(i_peak, 25.0, f_sw)["total"], "1"),
                 "peak_of_the_loss_over_the_period": lc.q(peak, "W"), "peak_over_mean": lc.q(peak / hot["total"], "1")},
        "switching_terms": {"from_e0": lc.q(f_sw * e0 / 2.0, "W"), "from_e1": lc.q(f_sw * e1 * i_peak / math.pi, "W"),
                            "from_e2": lc.q(f_sw * e2 * i_peak * i_peak / 4.0, "W")},
        "against_temperature": [block(i_peak, t, f_sw) for t in (25.0, 75.0, 125.0, 150.0, 175.0)],
        "against_frequency": {
            "rows": [dict(block(i_peak, t_j, f), switching_frequency=lc.q(f, "Hz")) for f in (2e3, 5e3, lc.F_SW, 20e3, 30e3, 50e3)],
            "frequency_where_switching_equals_conduction": lc.q(hot["conduction"] / energy_term, "Hz"),
            "loss_per_kilohertz": lc.q(1e3 * energy_term, "W"),
        },
        "igbt": {"conduction_with_diode": lc.q(igbt_conduction, "W"), "switching": lc.q(igbt_switching, "W"),
                 "total": lc.q(igbt_conduction + igbt_switching, "W"),
                 "ratio_to_mosfet": lc.q((igbt_conduction + igbt_switching) / hot["total"], "1"),
                 "note": "Reference energies scaled in proportion to voltage and current; taken as constant with temperature."},
        "assumptions": [lc.DEVICE_NOTE, "Sinusoidal phase current without ripple; the channel conducts in both directions.",
                        "Switching energy per period as a quadratic in the current, fitted to the circuit model of device_core.py."],
        "limitations": ["No reverse recovery; switching energy at 800 V only. " + lc.LIMITATIONS[0]],
    }
    if fit:
        result["fit"] = fit_section()
    result["aipe_chain"] = aipe_chain(t_j) if chain else {"status": "skipped", "reason": "--no-chain was given"}
    if trace:
        result["trace"] = {"angle": lc.q([360.0 * k / 144 for k in range(145)], "deg"),
                           "loss": lc.q([lc.position_power(2.0 * math.pi * k / 144, i_peak, t_j, f_sw) for k in range(145)], "W")}
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--load", type=float, default=1.0, help="share of rated power (default: %(default)s)")
    parser.add_argument("--t-j", type=float, default=150.0, help="junction temperature in degC (default: %(default)s)")
    parser.add_argument("--f-sw", type=float, default=lc.F_SW, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--no-fit", action="store_true", help="do not repeat the fit of the switching energy")
    parser.add_argument("--no-chain", action="store_true", help="skip the run through the AIPE tools")
    parser.add_argument("--trace", action="store_true", help="also print the loss over one fundamental period")
    args = parser.parse_args()
    return analyse(args.load, args.t_j, args.f_sw, not args.no_fit, not args.no_chain, args.trace)


if __name__ == "__main__":
    lc.run_cli(main)
