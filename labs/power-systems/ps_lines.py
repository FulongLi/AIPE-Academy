"""Lab - Lines and cables: the voltage drop and the loss of a feeder from the power it carries.

Purpose
    Take cable A of the course network (labs/power-systems/network_design.py) and the load at its end, and compute
    what the cable costs: the drop between the voltage phasors of its two ends, the loss of voltage magnitude, the
    loss of power, and the charging power of its capacitance. The drop is computed exactly, from the short-line model
    (series resistance and reactance), and by the approximation r p + x q, whose two terms show whether active or
    reactive power moves the voltage. The same is done for a line with the two per-kilometre values exchanged, so
    that the ratio of resistance to reactance can be seen at work, and for twelve lengths of the cable, checked
    against the current rating and the voltage band of the design.

Inputs (SI units)
    --length         length of the cable in m (default: cable A of the design)
    --power          active power of the load in W (default: the load of the design)
    --power-factor   power factor of the load, lagging (default: that of the design)
    --r-per-km       resistance in Ohm/km (default: the cable of the design); a variation, said to be one
    --x-per-km       reactance in Ohm/km (default: the cable of the design); a variation, said to be one
    --hold           which end stands at nominal voltage: "load" (default) or "source"
    --no-sweep       skip the rows against the length

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value and none describes a
    real site. The voltage band of 5 % is the design's own and no standard's. Balanced three-phase steady state, one
    phase of the star equivalent, per unit on 100 kVA and 400 V. Short-line model: the capacitance carries no current
    in the voltage calculation; its charging power is computed separately at nominal voltage. The load draws constant
    power. With --hold load the far end stands at 1.0 pu and the sending end is computed; with --hold source the
    sending end stands at 1.0 pu and the far end is the higher of the two solutions.

Outputs (JSON)
    cable             impedance in Ohm and per unit, ratio of resistance to reactance
    load              power in per unit, current
    ends              the two voltages, the drop of the phasors, the loss of magnitude, the angle between the ends
    approximation     r p, x q, their sum, the part across the voltage, the error against the exact loss of magnitude
    power             loss, reactive loss, what the sending end delivers
    charging          charging power at 400 V, against the reactive power of the load, and at 11 kV for comparison
    checks_of_feeder  current against the rating, the voltage of the far end against the band
    at_unity_power_factor   the same cable with the reactive power of the load compensated
    exchanged         the same length with resistance and reactance per kilometre exchanged, at both power factors
    against_length    the rows of the interactive figure (sending end at nominal voltage)
    longest_in_band   the longest cable that keeps the far end inside the band, sending end at nominal voltage

Validation performed by the script
    The sending end delivers the load and the loss, active and reactive. With the sending end held, the far-end
    voltage put back into the circuit gives 1.0 pu at the sending end. The approximation differs from the exact
    loss of magnitude by less than the square of the part across the voltage. The lab raises an error otherwise.

Limits
    A short cable in balanced steady state: no capacitance in the voltage calculation, no temperature dependence of
    the resistance, no skin effect, no unbalance. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_lines.py
    python labs/power-systems/ps_lines.py --length 800 --hold source
    python labs/power-systems/ps_lines.py --r-per-km 0.08 --x-per-km 0.32 --no-sweep
"""
from __future__ import annotations

import argparse
import math

import network_design as nd
from ps_network import cq, finite, header, q, require, run_cli

MODEL = "aipe-academy-ps-lines-1"
LENGTHS = tuple(100.0 * k for k in range(1, 13))   # m: the steps of the interactive figure
ASSUMED = list(nd.ASSUMED)
LIMITATIONS = [
    "Short-line model in balanced steady state: series resistance and reactance; the capacitance carries no current in the voltage calculation.",
    "Constant-power load; no temperature dependence of the resistance, no unbalance.",
    "A model result, not a measurement.",
]


def demand(power: float, power_factor: float) -> complex:
    """P + jQ of a lagging load, per unit."""
    return complex(power, power * math.tan(math.acos(power_factor))) / nd.S_BASE


def impedance(length: float, r_per_km: float, x_per_km: float) -> complex:
    """Series impedance of the feeder, per unit at 400 V."""
    return complex(r_per_km, x_per_km) * length / 1000.0 / nd.z_base(nd.V_BASE_LV)


def far_end(z: complex, s: complex) -> float:
    """Voltage magnitude of the far end, per unit, with 1.0 pu at the sending end and a constant-power load."""
    along, across = z.real * s.real + z.imag * s.imag, z.imag * s.real - z.real * s.imag
    root = (1.0 - 2.0 * along) ** 2 - 4.0 * (along ** 2 + across ** 2)
    require(root >= 0.0, "this feeder cannot deliver that power: the far-end voltage has no solution")
    return math.sqrt(((1.0 - 2.0 * along) + math.sqrt(root)) / 2.0)


def feeder(length: float, power: float, power_factor: float, r_per_km: float, x_per_km: float, hold: str) -> dict:
    """One feeder and one load: voltages of the two ends (the far end as angle reference), drop and loss."""
    z, s = impedance(length, r_per_km, x_per_km), demand(power, power_factor)
    v2 = 1.0 if hold == "load" else far_end(z, s)
    current = (s / v2).conjugate()
    v1 = v2 + z * current
    drop = z * current
    along, across = (z.real * s.real + z.imag * s.imag) / v2, (z.imag * s.real - z.real * s.imag) / v2
    loss = abs(current) ** 2 * z
    sent = v1 * current.conjugate()
    amps = abs(current) * nd.i_base(nd.V_BASE_LV)
    require(abs(sent - s - loss) < 1e-12, "validation failed: the sending end does not deliver the load and the loss")
    require(hold == "load" or abs(abs(v1) - 1.0) < 1e-12, "validation failed: the sending end is not at nominal voltage")
    exact = abs(v1) - v2
    require(abs(exact - along) <= across ** 2 + 1e-15, "validation failed: the approximation is further from the exact value than its bound")
    return {
        "length": q(length, "m"),
        "cable": {"r_ohm": q(z.real * nd.z_base(nd.V_BASE_LV), "Ohm"), "x_ohm": q(z.imag * nd.z_base(nd.V_BASE_LV), "Ohm"),
                  "r": q(z.real, "pu"), "x": q(z.imag, "pu"), "magnitude": q(abs(z), "pu"), "r_over_x": q(z.real / z.imag, "1")},
        "load": {"p": q(s.real, "pu"), "q": q(s.imag, "pu"), "power": q(power, "W"), "reactive_power": q(s.imag * nd.S_BASE, "var"),
                 "current": q(amps, "A"), "current_pu": cq(current, "pu")},
        "ends": {"sending": cq(v1, "pu"), "far": cq(complex(v2), "pu"), "drop": cq(drop, "pu"),
                 "drop_of_phasors": q(abs(drop), "pu"), "loss_of_magnitude": q(exact, "pu"),
                 "angle": q(math.degrees(math.atan2(v1.imag, v1.real)), "deg"),
                 "r_i": cq(z.real * current, "pu"), "x_i": cq(1j * z.imag * current, "pu")},
        "approximation": {"r_p": q(z.real * s.real / v2, "pu"), "x_q": q(z.imag * s.imag / v2, "pu"), "sum": q(along, "pu"),
                          "across": q(across, "pu"), "error": q(exact - along, "pu")},
        "power": {"loss": q(loss.real * nd.S_BASE, "W"), "loss_share": q(loss.real / s.real, "1"),
                  "reactive_loss": q(loss.imag * nd.S_BASE, "var"), "sent": q(sent.real * nd.S_BASE, "W"),
                  "sent_reactive": q(sent.imag * nd.S_BASE, "var")},
        "checks_of_feeder": {"rating": q(nd.CABLE_AMPACITY, "A"), "current_share_of_rating": q(amps / nd.CABLE_AMPACITY, "1"),
                             "within_rating": amps <= nd.CABLE_AMPACITY, "band": q(nd.VOLTAGE_BAND, "pu"),
                             "far_end_within_band": abs(v2 - 1.0) <= nd.VOLTAGE_BAND, "sending_end_within_band": abs(abs(v1) - 1.0) <= nd.VOLTAGE_BAND},
    }


def longest_in_band(power: float, power_factor: float, r_per_km: float, x_per_km: float) -> float:
    """The length in m at which the far end stands at the lower edge of the band, the sending end at nominal voltage."""
    s, low, high = demand(power, power_factor), 1.0, 1.0
    edge = 1.0 - nd.VOLTAGE_BAND
    while far_end(impedance(high, r_per_km, x_per_km), s) > edge:
        high *= 2.0
        require(high < 1e7, "the far end never reaches the edge of the band with this load")
    for _ in range(80):
        middle = (low + high) / 2.0
        low, high = (middle, high) if far_end(impedance(middle, r_per_km, x_per_km), s) > edge else (low, middle)
    return (low + high) / 2.0


def analyse(length: float = nd.CABLE_A_LENGTH, power: float = nd.LOAD_POWER, power_factor: float = nd.LOAD_POWER_FACTOR,
            r_per_km: float = nd.CABLE_R_PER_KM, x_per_km: float = nd.CABLE_X_PER_KM, hold: str = "load", sweep: bool = True) -> dict:
    finite("the length", length, positive=True)
    finite("the power of the load", power, positive=True)
    finite("the power factor", power_factor, positive=True, most=1.0)
    finite("the resistance per kilometre", r_per_km, positive=True)
    finite("the reactance per kilometre", x_per_km, positive=True)
    require(hold in ("load", "source"), 'the end at nominal voltage is "load" or "source"')
    charging = nd.cable_charging(length)
    row = feeder(length, power, power_factor, r_per_km, x_per_km, hold)
    result = {
        **header(MODEL, "analytical-example", ASSUMED, LIMITATIONS),
        "inputs": {"length": q(length, "m"), "power": q(power, "W"), "power_factor": q(power_factor, "1"),
                   "r_per_km": q(r_per_km, "Ohm/km"), "x_per_km": q(x_per_km, "Ohm/km"), "hold": hold,
                   "varied_from_the_design": (r_per_km, x_per_km) != (nd.CABLE_R_PER_KM, nd.CABLE_X_PER_KM)},
        **{key: row[key] for key in ("cable", "load", "ends", "approximation", "power", "checks_of_feeder")},
        "charging": {"capacitance": q(nd.CABLE_C_PER_KM * length / 1000.0, "F"), "at_400v": q(charging, "var"),
                     "share_of_load_reactive": q(charging / row["load"]["reactive_power"]["value"] if row["load"]["reactive_power"]["value"] else 0.0, "1"),
                     "at_11kv": q(charging * (nd.V_BASE_HV / nd.V_BASE_LV) ** 2, "var"),
                     "may_be_left_out": charging < 0.01 * abs(demand(power, power_factor)) * nd.S_BASE},
        "at_unity_power_factor": {key: feeder(length, power, 1.0, r_per_km, x_per_km, hold)[key] for key in ("ends", "approximation", "power")},
        "exchanged": {"note": "a variation, not a parameter of the design: the same length with resistance and reactance per kilometre exchanged",
                      "r_per_km": q(x_per_km, "Ohm/km"), "x_per_km": q(r_per_km, "Ohm/km"),
                      "as_given": {key: feeder(length, power, power_factor, x_per_km, r_per_km, hold)[key] for key in ("cable", "ends", "approximation", "power")},
                      "at_unity_power_factor": {key: feeder(length, power, 1.0, x_per_km, r_per_km, hold)[key] for key in ("ends", "approximation", "power")}},
        "longest_in_band": q(longest_in_band(power, power_factor, r_per_km, x_per_km), "m"),
    }
    if sweep:
        result["against_length"] = [feeder(step, power, power_factor, r_per_km, x_per_km, "source") for step in LENGTHS]
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--length", type=float, default=nd.CABLE_A_LENGTH, help="length in m (default: %(default)s)")
    parser.add_argument("--power", type=float, default=nd.LOAD_POWER, help="load in W (default: %(default)s)")
    parser.add_argument("--power-factor", type=float, default=nd.LOAD_POWER_FACTOR, help="power factor, lagging (default: %(default)s)")
    parser.add_argument("--r-per-km", type=float, default=nd.CABLE_R_PER_KM, help="resistance in Ohm/km (default: %(default)s)")
    parser.add_argument("--x-per-km", type=float, default=nd.CABLE_X_PER_KM, help="reactance in Ohm/km (default: %(default)s)")
    parser.add_argument("--hold", default="load", help='the end at nominal voltage, "load" or "source" (default: %(default)s)')
    parser.add_argument("--no-sweep", action="store_true", help="skip the rows against the length")
    args = parser.parse_args()
    return analyse(args.length, args.power, args.power_factor, args.r_per_km, args.x_per_km, args.hold, sweep=not args.no_sweep)


if __name__ == "__main__":
    run_cli(main)
