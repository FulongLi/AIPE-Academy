"""Lab - DC networks: the same power over the same cable with AC and with DC, and two sources sharing a DC bus by droop.

Purpose
    Two calculations on the DC variant of feeder B of the course network (labs/power-systems/network_design.py).
    First, carry the same power over the same cable with three-phase AC at 400 V (three conductors) and with DC at
    the 800 V of the inverter's DC link (two conductors), and compare current, loss and voltage drop; the lab adds
    the comparison at equal peak voltage between two conductors. Second, let two sources hold a DC bus by voltage
    droop, each behind its own length of cable, and find the two currents, the sharing error and the bus voltage
    for a constant-power load at the bus; a sweep of the droop gives the rows of the interactive figure.

Inputs (SI units)
    --power            power carried, and drawn by the load at the DC bus, in W (default: the design's 10e3)
    --length           length of the feeder in m for the comparison of AC and DC (default: cable B, 200)
    --droop            droop of each source: fall of its voltage at rated current, per unit of the no-load voltage
                       (default: the design's 0.05; 0 gives two stiff sources)
    --source-lengths   metres of cable between each of the two sources and the bus (default: the design's 200 400)
    --no-sweep         skip the rows against the droop

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value and none describes a
    real site. AC: balanced three-phase steady state at unity power factor, the receiving end at nominal voltage,
    the current that of the power at nominal voltage. DC: steady state, the receiving end at nominal voltage for the
    comparison; a conductor has for DC the resistance it has for AC at 50 Hz (the design gives one value). The two
    sources have the same no-load voltage, the nominal DC voltage, and the same droop; a source is an ideal voltage
    behind its droop resistance. The load draws constant power at the bus whatever the bus voltage.

Outputs (JSON)
    ac, dc                   current, loss and voltage drop of the feeder with AC and with DC
    dc_at_equal_peak         the same for a DC voltage equal to the peak of the AC voltage between two conductors
    comparison               the ratios of the two
    sharing                  droop resistance, currents, sharing error, bus voltage, terminal voltages, losses
    without_droop            the same for two stiff sources
    against_droop            the rows of the interactive figure

Validation performed by the script
    The AC loss equals r p^2 of the per-unit cable of the design; the ratio of the DC to the AC loss is
    2 V^2 / V_dc^2. On the DC bus the currents add up to the load current, each source's voltage less its two drops
    is the bus voltage, the power of the sources is the load plus the cable losses, and the sharing error equals the
    closed form (R2 - R1) / (2 Rd + R1 + R2). The lab raises an error if one of these fails.

Limits
    Steady state only: no control dynamics, no current limit of a source, no capacitance of the DC bus, no fault.
    The comparison of AC and DC leaves out the converters at the ends of a DC feeder and their losses. A model
    result, not a measurement.

Reproduce
    python labs/power-systems/ps_dc_network.py
    python labs/power-systems/ps_dc_network.py --droop 0.01 --no-sweep
    python labs/power-systems/ps_dc_network.py --source-lengths 200 200 --no-sweep
"""
from __future__ import annotations

import argparse
import math

import network_design as nd
from ps_network import finite, header, q, require, run_cli

MODEL = "aipe-academy-ps-dc-network-1"
DROOPS = (0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10)   # per unit: the steps of the interactive figure
ASSUMED = list(nd.ASSUMED) + [
    "The two sources on the DC bus have the same no-load voltage, the nominal DC voltage, and the same droop; the "
    "load at the bus draws constant power.",
]
LIMITATIONS = [
    "Steady state only: no control dynamics, no current limit of a source, no bus capacitance, no fault.",
    "The comparison of AC and DC leaves out the converters at the ends of a DC feeder and their losses.",
    "A model result, not a measurement.",
]


def ac_transfer(power: float, length: float) -> dict:
    """Three-phase AC at nominal voltage and unity power factor over the cable: three conductors."""
    z = nd.cable_ohms(length)
    phase = nd.V_BASE_LV / math.sqrt(3.0)
    current = power / (math.sqrt(3.0) * nd.V_BASE_LV)
    sending = abs(complex(phase + current * z.real, current * z.imag))
    return {
        "voltage": q(nd.V_BASE_LV, "V"), "peak_between_conductors": q(math.sqrt(2.0) * nd.V_BASE_LV, "V"), "conductors": 3,
        "conductor_resistance": q(z.real, "Ohm"), "conductor_reactance": q(z.imag, "Ohm"),
        "current": q(current, "A"), "loss": q(3.0 * current ** 2 * z.real, "W"),
        "drop": q(current * z.real, "V"), "drop_relative": q(current * z.real / phase, "1"),
        "drop_exact": q(sending - phase, "V"),
        "reactive_in_reactance": q(3.0 * current ** 2 * z.imag, "var"), "charging": q(nd.cable_charging(length), "var"),
    }


def dc_transfer(power: float, length: float, voltage: float = nd.DC_VOLTAGE) -> dict:
    """DC at a voltage between the poles over the same cable: two conductors in the loop."""
    loop = nd.dc_cable_resistance(length)
    current = power / voltage
    return {
        "voltage": q(voltage, "V"), "conductors": nd.DC_CONDUCTORS,
        "conductor_resistance": q(loop / nd.DC_CONDUCTORS, "Ohm"), "loop_resistance": q(loop, "Ohm"),
        "current": q(current, "A"), "loss": q(current ** 2 * loop, "W"),
        "drop": q(current * loop, "V"), "drop_relative": q(current * loop / voltage, "1"),
    }


def share(droop: float, power: float, lengths: tuple[float, float]) -> dict:
    """Two sources with the same droop behind their cables, and a constant-power load at the bus.

    Each source: v = V0 - Rd i at its terminals, and V_bus = v - R_cable i. So i = (V0 - V_bus) / (Rd + R_cable), and
    the load asks V_bus (i1 + i2) = P: a quadratic for V_bus, of which the upper root is the operating point."""
    v0, rated = nd.DC_VOLTAGE, nd.dc_source_current()
    rd = droop * v0 / rated
    cables = [nd.dc_cable_resistance(length) for length in lengths]
    conductance = sum(1.0 / (rd + r) for r in cables)
    root = v0 ** 2 / 4.0 - power / conductance
    require(root >= 0.0, "the two sources cannot supply this power through these resistances: there is no operating point")
    bus = v0 / 2.0 + math.sqrt(root)
    currents = [(v0 - bus) / (rd + r) for r in cables]
    terminals = [v0 - rd * i for i in currents]
    total = sum(currents)
    return {
        "droop": q(droop, "1"), "droop_resistance": q(rd, "Ohm"), "no_load_voltage": q(v0, "V"),
        "cable_resistance": [q(r, "Ohm") for r in cables],
        "bus_voltage": q(bus, "V"), "sag": q(v0 - bus, "V"), "sag_relative": q((v0 - bus) / v0, "1"),
        "current": [q(i, "A") for i in currents], "load_current": q(total, "A"), "equal_share": q(total / 2.0, "A"),
        "sharing_error": q((currents[0] - currents[1]) / total, "1"),
        "loading": [q(i / rated, "1") for i in currents],
        "terminal_voltage": [q(u, "V") for u in terminals],
        "cable_drop": [q(r * i, "V") for r, i in zip(cables, currents)],
        "cable_loss": [q(r * i ** 2, "W") for r, i in zip(cables, currents)],
        "source_power": [q(u * i, "W") for u, i in zip(terminals, currents)],
    }


def analyse(power: float = nd.DC_SOURCE_POWER, length: float = nd.CABLE_B_LENGTH, droop: float = nd.DC_DROOP,
            source_lengths: tuple[float, float] = nd.DC_SOURCE_LENGTHS, sweep: bool = True) -> dict:
    finite("the power", power, positive=True)
    finite("the length of the feeder", length, positive=True)
    finite("the droop", droop, least=0.0, most=0.2)
    require(len(source_lengths) == 2, "two lengths are needed, one for each source")
    source_lengths = tuple(finite("the length of cable in front of a source", value, positive=True) for value in source_lengths)
    require(power <= 2.0 * nd.DC_SOURCE_POWER, "the load must be at most the rating of the two sources together (20 kW)")

    ac = ac_transfer(power, length)
    dc = dc_transfer(power, length)
    peak = dc_transfer(power, length, ac["peak_between_conductors"]["value"])
    sharing = share(droop, power, source_lengths)
    stiff = share(0.0, power, source_lengths)
    result = {
        **header(MODEL, "analytical-example", ASSUMED, LIMITATIONS),
        "inputs": {"power": q(power, "W"), "length": q(length, "m"), "droop": q(droop, "1"),
                   "source_lengths": [q(value, "m") for value in source_lengths],
                   "source_rating": q(nd.DC_SOURCE_POWER, "W"), "source_rated_current": q(nd.dc_source_current(), "A")},
        "ac": ac, "dc": dc, "dc_at_equal_peak": peak,
        "comparison": {"loss_dc_over_ac": q(dc["loss"]["value"] / ac["loss"]["value"], "1"),
                       "current_dc_over_ac": q(dc["current"]["value"] / ac["current"]["value"], "1"),
                       "conductors_dc_over_ac": q(dc["conductors"] / ac["conductors"], "1"),
                       "loss_at_equal_peak_over_ac": q(peak["loss"]["value"] / ac["loss"]["value"], "1"),
                       "what_is_compared": "the design's DC link voltage against the nominal AC voltage, and a DC voltage equal "
                                           "to the peak of the AC voltage between two conductors; converters are left out"},
        "sharing": sharing, "without_droop": stiff,
    }
    if sweep:
        result["against_droop"] = [share(value, power, source_lengths) for value in DROOPS]

    # ---- validation
    r1, r2 = (item["value"] for item in sharing["cable_resistance"])
    rd = sharing["droop_resistance"]["value"]
    i1, i2 = (item["value"] for item in sharing["current"])
    bus = sharing["bus_voltage"]["value"]
    per_unit = nd.cable_impedance(length).real * (power / nd.S_BASE) ** 2 * nd.S_BASE
    checks = {
        "ac_loss_is_r_p_squared": math.isclose(ac["loss"]["value"], per_unit, rel_tol=1e-12),
        "loss_ratio_is_two_v_squared_over_vdc_squared": math.isclose(result["comparison"]["loss_dc_over_ac"]["value"],
                                                                     nd.DC_CONDUCTORS * nd.V_BASE_LV ** 2 / nd.DC_VOLTAGE ** 2, rel_tol=1e-12),
        "currents_add_up_to_the_load": math.isclose((i1 + i2) * bus, power, rel_tol=1e-10),
        "each_source_reaches_the_bus_voltage": all(math.isclose(nd.DC_VOLTAGE - (rd + r) * i, bus, rel_tol=1e-12) for r, i in ((r1, i1), (r2, i2))),
        "sources_give_load_and_losses": math.isclose(sum(item["value"] for item in sharing["source_power"]),
                                                     power + sum(item["value"] for item in sharing["cable_loss"]), rel_tol=1e-10),
        "sharing_error_is_the_closed_form": math.isclose(sharing["sharing_error"]["value"], (r2 - r1) / (2.0 * rd + r1 + r2), rel_tol=1e-9, abs_tol=1e-15),
    }
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")
    result["checks"] = checks
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--power", type=float, default=nd.DC_SOURCE_POWER, help="power carried and drawn by the load in W (default: %(default)s)")
    parser.add_argument("--length", type=float, default=nd.CABLE_B_LENGTH, help="length of the feeder in m (default: %(default)s)")
    parser.add_argument("--droop", type=float, default=nd.DC_DROOP, help="droop of each source, per unit (default: %(default)s)")
    parser.add_argument("--source-lengths", type=float, nargs=2, default=nd.DC_SOURCE_LENGTHS, metavar=("M1", "M2"),
                        help="metres of cable in front of each of the two sources (default: the design's 200 400)")
    parser.add_argument("--no-sweep", action="store_true", help="skip the rows against the droop")
    args = parser.parse_args()
    return analyse(args.power, args.length, args.droop, tuple(args.source_lengths), sweep=not args.no_sweep)


if __name__ == "__main__":
    run_cli(main)
