"""Lab 2 - Reading a power-device datasheet.

Purpose
    Take the figures a datasheet states for a power MOSFET - on-resistance, capacitances, gate
    charge, thermal resistance - together with their test conditions, and turn them into the
    figures a design needs: resistance when hot, charge and energy of the output capacitance,
    the current the package can really carry, and the junction temperature at a given loss.

Inputs (SI units)
    --v-ds          drain-source voltage of the charge and energy figures in V (default 800)
    --current       load current of the gate-charge figures in A (default 22.68)
    --t-case        case temperature of the "in use" column in degC (default 100)
    --loss          loss in the device for the junction-temperature estimate in W (default 12)
    --spread        ratio of maximum to typical on-resistance (default 1.3, assumed)

Assumptions
    The datasheet is that of the representative device of device_core.py: its curves are the
    model equations stated there, not a product's. Capacitances are small-signal values at
    zero gate voltage, as datasheets state them.

Outputs (JSON)
    on_resistance       typical and maximum against junction temperature
    on_resistance_against_temperature   the same in even steps of temperature, for the figure of the lesson
    capacitances        C_iss, C_oss, C_rss against drain-source voltage
    output_charge       Q_oss, E_oss and the two equivalent capacitances at --v-ds
    gate_charge         Q_GS, Q_GD, Q_G and the plateau voltage at --v-ds and --current
    current_rating      the current that heats the junction to its limit, at 25 degC case and
                        at --t-case
    in_use              junction temperature and margin at --loss and --t-case

Validation performed by the script
    Q_oss and E_oss obtained by numerical integration of C_oss agree with the closed forms;
    the three parts of the gate charge add up to the total.

Limits
    A model result, not a measurement. Typical figures unless stated otherwise.

Reproduce
    python labs/power-electronics/device_datasheet.py
    python labs/power-electronics/device_datasheet.py --v-ds 400
    python labs/power-electronics/device_datasheet.py --t-case 80 --loss 20
"""
from __future__ import annotations

import argparse
import math

import device_core as dev

MODEL = "device-datasheet-v1"
TEMPERATURES = (25.0, 100.0, 150.0, 175.0)
STEP_TEMPERATURES = (25.0, 50.0, 75.0, 100.0, 125.0, 150.0, 175.0)  # junction temperatures the figure of the lesson steps through
VOLTAGES = (0.0, 1.0, 10.0, 100.0, 400.0, 800.0)


def integrate(function, upper: float, steps: int = 20000) -> float:
    """Composite Simpson rule on a grid that is fine where the capacitance changes fastest (x = v^(1/2))."""
    root = math.sqrt(upper)
    h = root / steps
    total = 0.0
    for k in range(steps + 1):
        x = k * h
        weight = 1 if k in (0, steps) else (4 if k % 2 else 2)
        total += weight * function(x * x) * 2.0 * x
    return total * h / 3.0


def analyse(v_ds: float = dev.V_DC, current: float = dev.I_LOAD, t_case: float = 100.0, loss: float = 12.0,
            spread: float = 1.3) -> dict:
    device = dev.MOSFET
    v_ds, current, loss = dev.positive("v_ds", v_ds), dev.positive("current", current), dev.positive("loss", loss)
    t_case, spread = dev.finite("t_case", t_case), dev.positive("spread", spread)
    if v_ds >= device.v_rated:
        raise ValueError(f"v_ds must be below the blocking voltage of {device.v_rated:.0f} V")
    if not -55.0 <= t_case < device.t_j_max:
        raise ValueError(f"t_case must lie below the junction limit of {device.t_j_max:.0f} degC")
    if spread < 1.0:
        raise ValueError("spread is the ratio of maximum to typical on-resistance and cannot be below 1")

    q_oss, e_oss = device.q_oss(v_ds), device.e_oss(v_ds)
    q_numeric = integrate(device.c_oss, v_ds)
    e_numeric = integrate(lambda v: device.c_oss(v) * v, v_ds)
    if abs(q_numeric - q_oss) > 1e-6 * q_oss or abs(e_numeric - e_oss) > 1e-6 * e_oss:
        raise ValueError("internal check failed: integrated output charge or energy differs from the closed form")
    charge = dev.gate_charge(device, v_ds, current)
    if abs(charge["q_gs"] + charge["q_gd"] + charge["q_overdrive"] - charge["q_g"]) > 1e-15:
        raise ValueError("internal check failed: gate charge parts do not add up")

    def rating(case: float) -> dict:
        power = (device.t_j_max - case) / device.r_th_jc
        return {"case_temperature": dev.q(case, "degC"), "power_limit": dev.q(power, "W"),
                "continuous_current": dev.q(math.sqrt(power / device.r_on(device.t_j_max)), "A")}

    t_junction = t_case + loss * device.r_th_jc
    if t_junction > device.t_j_max:
        raise ValueError(f"a loss of {loss} W at a case temperature of {t_case} degC exceeds the junction limit")
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"drain_source_voltage": dev.q(v_ds, "V"), "load_current": dev.q(current, "A"),
                   "case_temperature": dev.q(t_case, "degC"), "loss": dev.q(loss, "W"),
                   "maximum_over_typical_on_resistance": dev.q(spread, "1")},
        "device": dev.device_inputs(device),
        "on_resistance": [{"junction_temperature": dev.q(t, "degC"), "typical": dev.q(device.r_on(t), "Ohm"),
                           "maximum": dev.q(spread * device.r_on(t), "Ohm"),
                           "relative_to_25C": dev.q(device.r_on(t) / device.r_on_25, "1")} for t in TEMPERATURES],
        "on_resistance_against_temperature": [
            {"junction_temperature": dev.q(t, "degC"), "typical": dev.q(device.r_on(t), "Ohm"),
             "maximum": dev.q(spread * device.r_on(t), "Ohm"),
             "relative_to_25C": dev.q(device.r_on(t) / device.r_on_25, "1")} for t in STEP_TEMPERATURES],
        "threshold_voltage": [{"junction_temperature": dev.q(t, "degC"), "typical": dev.q(device.v_th(t), "V")} for t in TEMPERATURES],
        "capacitances": [{"drain_source_voltage": dev.q(v, "V"), "c_iss": dev.q(device.c_iss(v), "F"),
                          "c_oss": dev.q(device.c_oss(v), "F"), "c_rss": dev.q(device.c_rss(v), "F")} for v in VOLTAGES],
        "output_charge": {
            "q_oss": dev.q(q_oss, "C"), "e_oss": dev.q(e_oss, "J"),
            "c_oss_at_voltage": dev.q(device.c_oss(v_ds), "F"),
            "charge_equivalent_capacitance": dev.q(q_oss / v_ds, "F"),
            "energy_equivalent_capacitance": dev.q(2.0 * e_oss / (v_ds * v_ds), "F"),
            "energy_if_c_oss_at_voltage_were_constant": dev.q(0.5 * device.c_oss(v_ds) * v_ds * v_ds, "J"),
        },
        "gate_charge": {
            "conditions": {"drain_source_voltage": dev.q(v_ds, "V"), "current": dev.q(current, "A"),
                           "gate_voltage_from": dev.q(device.v_gs_off, "V"), "gate_voltage_to": dev.q(device.v_gs_on, "V")},
            "plateau_voltage": dev.q(charge["plateau"], "V"),
            "q_gs": dev.q(charge["q_gs"], "C"), "q_gd": dev.q(charge["q_gd"], "C"), "q_g": dev.q(charge["q_g"], "C"),
            "curve": [{"charge": dev.q(c, "C"), "gate_voltage": dev.q(v, "V")} for c, v in charge["curve"]],
        },
        "current_rating": {"headline_at_25C_case": rating(25.0), "at_case_temperature": rating(t_case),
                           "on_resistance_at_junction_limit": dev.q(device.r_on(device.t_j_max), "Ohm")},
        "in_use": {
            "junction_temperature": dev.q(t_junction, "degC"),
            "rise_above_case": dev.q(loss * device.r_th_jc, "K"),
            "margin_to_limit": dev.q(device.t_j_max - t_junction, "K"),
            "voltage_utilisation": dev.q(v_ds / device.v_rated, "1"),
        },
        "assumptions": [dev.DEVICE_NOTE, "Curves are the model equations of device_core.py; the ratio of maximum to typical on-resistance is assumed.",
                        "Thermal: steady state, the whole loss flows through the junction-to-case resistance."],
        "limitations": dev.COMMON_LIMITATIONS,
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v-ds", type=float, default=dev.V_DC, help="drain-source voltage in V (default: %(default)s)")
    parser.add_argument("--current", type=float, default=dev.I_LOAD, help="load current in A (default: 22.68)")
    parser.add_argument("--t-case", type=float, default=100.0, help="case temperature in degC (default: %(default)s)")
    parser.add_argument("--loss", type=float, default=12.0, help="device loss in W (default: %(default)s)")
    parser.add_argument("--spread", type=float, default=1.3, help="maximum over typical on-resistance (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.v_ds, args.current, args.t_case, args.loss, args.spread)


if __name__ == "__main__":
    dev.run_cli(main)
