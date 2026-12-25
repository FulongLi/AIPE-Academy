"""Lab - Inside a power MOSFET and an IGBT: what the drift region decides.

Purpose
    A vertical power device blocks its voltage in one lightly doped layer, the drift region. This lab works that
    layer out in one dimension: the doping and the thickness that just block a rated voltage, the resistance those
    leave for the on-state, how the depletion layer and with it the capacitance move with voltage, and what a
    bipolar device (the IGBT) buys and pays by flooding the same layer with charge.

Inputs (SI units)
    --blocking-voltage   voltage the drift region is designed to block, in V (default 1200)
    --resistance         on-resistance asked of the device, in Ohm (default 0.04, the representative MOSFET)
    --tail-share         share of the load current that remains as tail current when an IGBT turns off (default 0.15)
    --tail-time          time constant with which the tail decays, in s (default 250e-9)

Assumptions
    A one-sided abrupt junction that reaches its critical field exactly at the rated voltage, with the drift region
    just as thick as the depletion layer at that voltage (no punch-through design, no field plates, no super-junction).
    Round material constants, taken as independent of doping and temperature:

        silicon              critical field 0.3 MV/cm, electron mobility 1350 cm^2/(V s), relative permittivity 11.7
        silicon carbide (4H) critical field 2.5 MV/cm, electron mobility  950 cm^2/(V s), relative permittivity  9.7

    The drift region alone is counted: channel, substrate, contacts and package add to the resistance of a real
    device, so the areas found here are a lower bound. The tail of the IGBT is one exponential of assumed size.

Outputs (JSON)
    drift          for silicon and silicon carbide at the blocking voltage: thickness, doping, resistance times area
                   of the drift region, and the chip area the asked on-resistance would need
    against_voltage  the same for rated voltages from 600 V to 3300 V
    field          the triangle of the electric field in both materials at the blocking voltage
    capacitance    depletion width and junction capacitance per area against voltage, and the comparison with the
                   capacitance law of the representative MOSFET in device_core.py
    igbt           the tail at turn-off: charge, energy at the DC-link voltage, its share of the turn-off energy of
                   the representative IGBT, and the on-state drops of both representative devices at the peak current

Validation performed by the script
    The area under the field triangle is the blocking voltage. The resistance times area equals
    4 V^2 / (permittivity x mobility x critical field^3). The depletion capacitance falls with the root of the
    voltage, as the capacitance law of device_core.py does once the voltage is large against its knee.

Limits
    A one-dimensional sketch with round constants, not a device simulation and not the data of any product.

Reproduce
    python labs/power-electronics/device_structure.py
    python labs/power-electronics/device_structure.py --blocking-voltage 650
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import device_core as dev  # noqa: E402

MODEL = "aipe-academy-device-structure-1"
q = dev.q
ELEMENTARY_CHARGE = 1.602176634e-19   # C
EPSILON_0 = 8.8541878128e-12          # F/m
MATERIALS = {
    "silicon": {"name": "silicon", "critical_field": 0.3e8, "mobility": 0.1350, "permittivity": 11.7},
    "silicon_carbide": {"name": "silicon carbide (4H)", "critical_field": 2.5e8, "mobility": 0.0950, "permittivity": 9.7},
}
VOLTAGES = (600.0, 900.0, 1200.0, 1700.0, 3300.0)


def drift(material: dict, voltage: float) -> dict:
    """Thickness, doping and specific resistance of a drift region that reaches the critical field at `voltage`."""
    e_c, eps = material["critical_field"], material["permittivity"] * EPSILON_0
    thickness = 2.0 * voltage / e_c                       # the field is a triangle: V = E_c W / 2
    doping = eps * e_c / (ELEMENTARY_CHARGE * thickness)  # Gauss: the field falls by q N / eps per metre
    specific = thickness / (ELEMENTARY_CHARGE * material["mobility"] * doping)   # Ohm m^2
    return {"thickness": thickness, "doping": doping, "specific_resistance": specific, "permittivity": eps}


def describe(material: dict, voltage: float, resistance: float) -> dict:
    d = drift(material, voltage)
    return {"name": material["name"], "thickness": q(d["thickness"], "m"), "doping": q(d["doping"], "1/m^3"),
            "specific_resistance": q(d["specific_resistance"], "Ohm m^2"), "area_for_the_resistance": q(d["specific_resistance"] / resistance, "m^2")}


def analyse(blocking_voltage: float = 1200.0, resistance: float = dev.MOSFET.r_on_25, tail_share: float = 0.15, tail_time: float = 250e-9) -> dict:
    for name, value in (("blocking-voltage", blocking_voltage), ("resistance", resistance), ("tail-share", tail_share), ("tail-time", tail_time)):
        dev.positive(name, value)
    if tail_share >= 1.0:
        raise ValueError("tail-share must be below 1")
    if blocking_voltage > 10e3:
        raise ValueError("blocking-voltage must not exceed 10 kV: the sketch holds for the voltage classes of converter devices")
    rows = {key: drift(m, blocking_voltage) for key, m in MATERIALS.items()}
    for key, m in MATERIALS.items():
        d = rows[key]
        if abs(0.5 * m["critical_field"] * d["thickness"] - blocking_voltage) > 1e-9 * blocking_voltage:
            raise ValueError("internal check failed: the field triangle does not hold the blocking voltage")
        closed = 4.0 * blocking_voltage ** 2 / (d["permittivity"] * m["mobility"] * m["critical_field"] ** 3)
        if abs(closed - d["specific_resistance"]) > 1e-9 * closed:
            raise ValueError("internal check failed: the specific resistance differs from its closed form")
    sic = rows["silicon_carbide"]
    # Depletion layer of the silicon-carbide drift region against voltage: W(v) = W sqrt(v / V_B), C/A = eps / W(v).
    shares = [(k / 80.0) ** 2 for k in range(1, 81)]     # closer together at low voltage, where the curves bend
    capacitance = [{"voltage": q(s * blocking_voltage, "V"), "depletion_width": q(sic["thickness"] * math.sqrt(s), "m"),
                    "capacitance_per_area": q(sic["permittivity"] / (sic["thickness"] * math.sqrt(s)), "F/m^2")} for s in shares]
    # The capacitance law of the representative MOSFET, C0 / sqrt(1 + v / V0): between 400 V and 800 V both fall by the root of two.
    law = dev.MOSFET.c_ds(400.0) / dev.MOSFET.c_ds(800.0)
    if abs(law / math.sqrt(2.0) - 1.0) > 0.02:
        raise ValueError("internal check failed: the capacitance law of the representative MOSFET does not fall with the root of the voltage")
    # IGBT: the tail.
    current, v_dc = dev.I_LOAD, dev.V_DC
    tail_charge = tail_share * current * tail_time
    tail_energy = v_dc * tail_charge
    _, e_off = dev.IGBT.switching_energy(v_dc, current)
    t_hot = dev.T_HOT
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"blocking_voltage": q(blocking_voltage, "V"), "resistance": q(resistance, "Ohm"), "tail_share": q(tail_share, "1"),
                   "tail_time": q(tail_time, "s"), "load_current": q(current, "A"), "dc_link_voltage": q(v_dc, "V"),
                   "note": "Round material constants and assumed tail figures; nothing here is the data of a product."},
        "materials": {key: {"name": m["name"], "critical_field": q(m["critical_field"], "V/m"), "mobility": q(m["mobility"], "m^2/(V s)"),
                            "relative_permittivity": q(m["permittivity"], "1")} for key, m in MATERIALS.items()},
        "drift": {key: describe(m, blocking_voltage, resistance) for key, m in MATERIALS.items()},
        "silicon_over_silicon_carbide": {"thickness": q(rows["silicon"]["thickness"] / sic["thickness"], "1"),
                                         "specific_resistance": q(rows["silicon"]["specific_resistance"] / sic["specific_resistance"], "1")},
        "against_voltage": [{"blocking_voltage": q(u, "V"), **{key: describe(m, u, resistance) for key, m in MATERIALS.items()}} for u in VOLTAGES],
        "field": {key: [{"depth": q(0.0, "m"), "field": q(m["critical_field"], "V/m")}, {"depth": q(rows[key]["thickness"], "m"), "field": q(0.0, "V/m")}]
                  for key, m in MATERIALS.items()},
        "capacitance": {"material": "silicon carbide (4H)", "curve": capacitance,
                        "ratio_400_V_over_800_V": q(math.sqrt(2.0), "1"), "ratio_of_the_representative_mosfet": q(law, "1")},
        "igbt": {
            "tail_current_at_start": q(tail_share * current, "A"), "tail_charge": q(tail_charge, "C"), "tail_energy": q(tail_energy, "J"),
            "turn_off_energy_of_the_representative_igbt": q(e_off, "J"), "tail_share_of_turn_off_energy": q(tail_energy / e_off, "1"),
            "turn_off_energy_of_the_representative_mosfet": q(dev.design_event("off").metrics["e_channel"], "J"),
            "on_state_drop_igbt": q(dev.IGBT.drop(current), "V"), "on_state_drop_mosfet_hot": q(dev.MOSFET.r_on(t_hot) * current, "V"),
            "tail": [{"time": q(k * tail_time / 10.0, "s"), "current": q(tail_share * current * math.exp(-k / 10.0), "A")} for k in range(0, 41)],
        },
        "assumptions": ["One-sided abrupt junction at its critical field, drift region as thick as the depletion layer at the rated voltage.",
                        "Round material constants, independent of doping and temperature; the drift region alone is counted.",
                        "The tail of the IGBT is one exponential of assumed size; the representative devices describe no product."],
        "limitations": ["A one-dimensional sketch, not a device simulation and not the data of any product."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--blocking-voltage", type=float, default=1200.0, help="voltage the drift region blocks, in V (default: %(default)s)")
    parser.add_argument("--resistance", type=float, default=dev.MOSFET.r_on_25, help="on-resistance asked of the device, in Ohm (default: %(default)s)")
    parser.add_argument("--tail-share", type=float, default=0.15, help="share of the load current left as tail current (default: %(default)s)")
    parser.add_argument("--tail-time", type=float, default=250e-9, help="time constant of the tail in s (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.blocking_voltage, args.resistance, args.tail_share, args.tail_time)


if __name__ == "__main__":
    dev.run_cli(main)
