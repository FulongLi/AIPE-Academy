"""Lab - Overcurrent protection of the course network: pick-up currents and the grading of two relays in series.

Purpose
    Two overcurrent relays stand in series on the 400 V side of the course network of
    labs/power-systems/network_design.py: the relay of the incomer of bus 2 (behind transformer T1) and the relay of
    cable A at bus 2. The lab checks their pick-up currents against the largest load current and the smallest fault
    current, finds the time settings that keep the grading margin between the two relays for a three-phase fault at
    bus 3, checks that margin at every fault current the two relays can share, and finds the setting of the incomer
    relay that keeps the margin at the largest of them. It then takes the island in which the converter alone feeds a
    fault and shows that neither relay picks up.

Inputs (SI units)
    --feeder-time      operating time in s that the relay of cable A is to have for a three-phase fault at bus 3, the
                       far end of its cable. The design holds no time setting for this relay, so the lab derives it
                       from this aim. Default: one grading margin of the design (0.3 s), so that a faster device
                       further down, such as a fuse at the load, could be graded below the relay by the same rule.
    --cable-a-length   length of cable A in m (default: the design's 400 m); another length is a variation
    --no-sweep         skip the rows against the fault current

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value and none describes a
    real site. The relay law t = TMS * A / (M ** B - 1) with A = 10 s and B = 1, the two pick-up currents and the
    grading margin are the design's own and are taken from no standard. Fault currents are steady RMS values at
    nominal voltage before the fault, fed by the grid alone, into a fault without impedance. Both relays measure the
    phase currents on the 400 V side, so a fault on cable A puts the same current through both; the 19 A that the
    converter adds to the feeder relay's current is left out. In the earth fault the zero-sequence path is T1 and the
    cable: it ends at the delta winding of T1, and the cable has four times its positive-sequence impedance there.
    In the island the converter alone feeds the fault and limits its current to 1.2 times its rated current.

Outputs (JSON)
    relay           the law, its constants, the pick-up currents and the margin, as the design holds them
    load            the largest load currents: cable A at nominal voltage, the incomer at the rating of T1
    faults          fault currents at bus 2 (three-phase) and at bus 3 (three-phase, two phases, one phase to earth)
    pickup_window   for each relay: load, pick-up and smallest fault current, and whether the pick-up lies between
    settings        the two time settings (TMS) graded for the three-phase fault at bus 3
    checks_at       operating times and margin at the largest, the grading and the smallest fault current
    smallest_margin the fault current in that range at which the margin is smallest
    regraded        the incomer's time setting that keeps the margin at the largest shared fault current
    island          the converter's fault current against the two pick-up currents and against the load current
    against_current the rows of the interactive figure

Validation performed by the script
    At the design's cable length the three-phase fault currents equal those of network_design. The fault between two
    phases is sqrt(3)/2 of the three-phase fault. The earth-fault current of the sequence networks equals the one of
    the loop of the faulted phase with its earth return. A time setting found from a time gives that time back. The
    margin at the grading point equals the design's margin; after regrading it is kept over the whole range. The lab
    raises an error if one of these fails.

Limits
    Steady fault currents and ideal relays: no decaying DC component, no saturation of a current transformer, no
    breaker time, no arc resistance, no contribution of the generator set. One law for both relays. Voltage-based,
    directional and differential protection are named in the lesson and not computed. A model result, not a
    measurement.

Reproduce
    python labs/power-systems/ps_protection.py
    python labs/power-systems/ps_protection.py --feeder-time 0.2
    python labs/power-systems/ps_protection.py --cable-a-length 800 --no-sweep
"""
from __future__ import annotations

import argparse
import math

import network_design as nd
from ps_network import finite, header, q, require, run_cli

MODEL = "aipe-academy-ps-protection-1"
CURRENTS = (150.0, 200.0, 300.0, 450.0, 650.0, 900.0, 1300.0, 1800.0, 2400.0, 3200.0)   # A: the steps of the interactive figure
ASSUMED = list(nd.ASSUMED)
LIMITATIONS = [
    "Steady RMS fault currents at nominal voltage, fed by the grid alone into a fault without impedance; the generator set is off.",
    "Ideal relays that follow the design's law exactly; no breaker time, no saturation of a current transformer.",
    "The converter's own fault current is left out of the current of the feeder relay while the grid is connected.",
    "A model result, not a measurement.",
]


def operating_time(current: float, pickup: float, tms: float) -> float | None:
    """Time in s after which a relay of the design's law operates; None at or below the pick-up current."""
    multiple = current / pickup
    if multiple <= 1.0:
        return None
    return tms * nd.RELAY_A / (multiple ** nd.RELAY_B - 1.0)


def time_setting(current: float, pickup: float, time: float) -> float:
    """The time setting (TMS) with which a relay operates after `time` seconds at a current above its pick-up."""
    multiple = current / pickup
    require(multiple > 1.0, "a time setting can only be found at a current above the pick-up current")
    return time * (multiple ** nd.RELAY_B - 1.0) / nd.RELAY_A


def margin(current: float, feeder_tms: float, incomer_tms: float) -> float | None:
    """Time in s by which the incomer relay operates after the feeder relay; None where one of them does not operate."""
    first = operating_time(current, nd.FEEDER_PICKUP, feeder_tms)
    second = operating_time(current, nd.INCOMER_PICKUP, incomer_tms)
    return None if first is None or second is None else second - first


def sequence_impedances(cable_a_length: float = nd.CABLE_A_LENGTH) -> dict[str, complex]:
    """Positive- and zero-sequence impedance in per unit seen by a fault at bus 3 (negative equals positive)."""
    cable = nd.cable_impedance(cable_a_length)
    return {"positive": nd.grid_impedance() + nd.transformer_impedance() + cable,
            "zero": nd.transformer_impedance() + nd.CABLE_ZERO_SEQUENCE_RATIO * cable}   # the delta of T1 ends the path


def fault_currents(cable_a_length: float = nd.CABLE_A_LENGTH) -> dict[str, float]:
    """RMS fault currents in A on the 400 V side, fed by the grid alone at nominal voltage."""
    z = sequence_impedances(cable_a_length)
    base = nd.i_base(nd.V_BASE_LV)
    return {"bus_2_three_phase": base / abs(nd.grid_impedance() + nd.transformer_impedance()),
            "bus_3_three_phase": base / abs(z["positive"]),
            "bus_3_two_phase": math.sqrt(3.0) * base / abs(2.0 * z["positive"]),
            "bus_3_earth": 3.0 * base / abs(2.0 * z["positive"] + z["zero"])}


def at_current(current: float, feeder_tms: float, incomer_tms: float) -> dict:
    """What the two relays do at one fault current."""
    first = operating_time(current, nd.FEEDER_PICKUP, feeder_tms)
    second = operating_time(current, nd.INCOMER_PICKUP, incomer_tms)
    gap = margin(current, feeder_tms, incomer_tms)
    row = {"current": q(current, "A"),
           "feeder_multiple": q(current / nd.FEEDER_PICKUP, "1"), "incomer_multiple": q(current / nd.INCOMER_PICKUP, "1"),
           "feeder_operates": first is not None, "incomer_operates": second is not None}
    if first is not None:
        row["feeder_time"] = q(first, "s")
    if second is not None:
        row["incomer_time"] = q(second, "s")
    if gap is not None:
        row["margin"] = q(gap, "s")
        row["keeps_margin"] = gap >= nd.GRADING_MARGIN - 1e-9
    return row


def scan(low: float, high: float, feeder_tms: float, incomer_tms: float, points: int = 400) -> tuple[float, float]:
    """The fault current between two currents at which the margin is smallest, and that margin."""
    best = (high, margin(high, feeder_tms, incomer_tms))
    for k in range(points + 1):
        current = low * (high / low) ** (k / points)
        gap = margin(current, feeder_tms, incomer_tms)
        if gap < best[1] - 1e-12:
            best = (current, gap)
    return best


def analyse(feeder_time: float = nd.FEEDER_OPERATING_TIME, cable_a_length: float = nd.CABLE_A_LENGTH, sweep: bool = True) -> dict:
    finite("the operating time of the feeder relay", feeder_time, positive=True, most=10.0)
    finite("the length of cable A", cable_a_length, positive=True)
    amp = nd.i_base(nd.V_BASE_LV)
    faults = fault_currents(cable_a_length)
    largest, grading = faults["bus_2_three_phase"], faults["bus_3_three_phase"]
    smallest_name = min(("bus_3_three_phase", "bus_3_two_phase", "bus_3_earth"), key=faults.get)
    smallest = faults[smallest_name]
    require(smallest > nd.INCOMER_PICKUP, "the smallest fault current at bus 3 must exceed the pick-up current of the incomer relay "
                                          f"({nd.INCOMER_PICKUP:.0f} A): the cable is too long for these relays")

    feeder_load = abs(nd.load()) * amp                                   # at nominal voltage
    incomer_load = nd.T1_RATING / (math.sqrt(3.0) * nd.V_BASE_LV)        # the rated current of T1 at 400 V
    window = {}
    for name, pickup, load in (("feeder", nd.FEEDER_PICKUP, feeder_load), ("incomer", nd.INCOMER_PICKUP, incomer_load)):
        window[name] = {"largest_load": q(load, "A"), "pickup": q(pickup, "A"), "smallest_fault": q(smallest, "A"),
                        "pickup_over_load": q(pickup / load, "1"), "fault_over_pickup": q(smallest / pickup, "1"),
                        "pickup_between": load < pickup < smallest}

    # ---- grading for the three-phase fault at bus 3
    feeder_tms = time_setting(grading, nd.FEEDER_PICKUP, feeder_time)
    incomer_tms = time_setting(grading, nd.INCOMER_PICKUP, feeder_time + nd.GRADING_MARGIN)
    places = (("largest", "three-phase fault at bus 2, just behind the feeder relay", largest),
              ("grading", "three-phase fault at bus 3", grading),
              ("two_phase", "fault between two phases at bus 3", faults["bus_3_two_phase"]),
              ("earth", "one phase to earth at bus 3", faults["bus_3_earth"]))
    checks_at = {key: {"fault": name, **at_current(current, feeder_tms, incomer_tms)} for key, name, current in places}
    where, least = scan(smallest, largest, feeder_tms, incomer_tms)

    # ---- grading again, at the largest fault current the two relays share
    regraded_tms = time_setting(largest, nd.INCOMER_PICKUP, operating_time(largest, nd.FEEDER_PICKUP, feeder_tms) + nd.GRADING_MARGIN)
    regraded_at = {key: {"fault": name, **at_current(current, feeder_tms, regraded_tms)} for key, name, current in places}
    regraded_where, regraded_least = scan(smallest, largest, feeder_tms, regraded_tms)

    # ---- the island: the converter alone feeds the fault
    converter = nd.CONVERTER_CURRENT_LIMIT * nd.converter_rated_current()
    island = {"converter_rated_current": q(nd.converter_rated_current(), "A"), "current_limit": q(nd.CONVERTER_CURRENT_LIMIT, "pu"),
              "fault_current": q(converter, "A"),
              "feeder_multiple": q(converter / nd.FEEDER_PICKUP, "1"), "incomer_multiple": q(converter / nd.INCOMER_PICKUP, "1"),
              "over_load_current": q(converter / feeder_load, "1"),
              "grid_fault_over_converter_fault": q(smallest / converter, "1"),
              "feeder_operates": operating_time(converter, nd.FEEDER_PICKUP, feeder_tms) is not None,
              "incomer_operates": operating_time(converter, nd.INCOMER_PICKUP, incomer_tms) is not None,
              "used_instead": ["protection that measures voltage", "directional protection", "differential protection",
                               "communication between the devices"]}

    result = {
        **header(MODEL, "analytical-example", ASSUMED, LIMITATIONS),
        "inputs": {"feeder_time": q(feeder_time, "s"), "cable_a_length": q(cable_a_length, "m")},
        "relay": {"law": nd.RELAY_LAW, "a": q(nd.RELAY_A, "s"), "b": q(nd.RELAY_B, "1"), "grading_margin": q(nd.GRADING_MARGIN, "s"),
                  "feeder_pickup": q(nd.FEEDER_PICKUP, "A"), "incomer_pickup": q(nd.INCOMER_PICKUP, "A"),
                  "origin": "the design's own assumed law and settings; taken from no standard"},
        "load": {"feeder": q(feeder_load, "A"), "incomer": q(incomer_load, "A")},
        "faults": {**{name: q(value, "A") for name, value in faults.items()}, "smallest": smallest_name, "largest": "bus_2_three_phase",
                   "earth_over_three_phase": q(faults["bus_3_earth"] / grading, "1")},
        "pickup_window": window,
        "settings": {"graded_at": q(grading, "A"), "feeder_tms": q(feeder_tms, "1"), "incomer_tms": q(incomer_tms, "1"),
                     "feeder_time": q(feeder_time, "s"), "incomer_time": q(feeder_time + nd.GRADING_MARGIN, "s")},
        "checks_at": checks_at,
        "smallest_margin": {"current": q(where, "A"), "margin": q(least, "s"), "at_largest_current": math.isclose(where, largest, rel_tol=1e-9),
                            "kept_everywhere": least >= nd.GRADING_MARGIN - 1e-9},
        "regraded": {"graded_at": q(largest, "A"), "feeder_tms": q(feeder_tms, "1"), "incomer_tms": q(regraded_tms, "1"), "checks_at": regraded_at,
                     "smallest_margin": {"current": q(regraded_where, "A"), "margin": q(regraded_least, "s")}},
        "island": island,
    }
    if sweep:
        result["against_current"] = [at_current(current, feeder_tms, incomer_tms) for current in CURRENTS]

    # ---- validation
    z = sequence_impedances(cable_a_length)
    loop = z["positive"] + (z["zero"] - z["positive"]) / 3.0            # the faulted phase with its earth return
    checks = {
        "two_phase_is_0.866_of_three_phase": math.isclose(faults["bus_3_two_phase"], math.sqrt(3.0) / 2.0 * grading, rel_tol=1e-12),
        "earth_fault_equals_loop": math.isclose(faults["bus_3_earth"], amp / abs(loop), rel_tol=1e-12),
        "setting_gives_its_time": math.isclose(operating_time(grading, nd.FEEDER_PICKUP, feeder_tms), feeder_time, rel_tol=1e-12),
        "margin_at_grading_point": math.isclose(checks_at["grading"]["margin"]["value"], nd.GRADING_MARGIN, rel_tol=1e-9),
        "margin_kept_after_regrading": regraded_least >= nd.GRADING_MARGIN - 1e-9,
    }
    if cable_a_length == nd.CABLE_A_LENGTH:
        checks["fault_currents_equal_design"] = (math.isclose(largest, nd.fault_current(2), rel_tol=1e-12)
                                                 and math.isclose(grading, nd.fault_current(3), rel_tol=1e-12))
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")
    result["checks"] = checks
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--feeder-time", type=float, default=nd.GRADING_MARGIN,
                        help="operating time in s of the feeder relay for a three-phase fault at bus 3 (default: %(default)s, one grading margin)")
    parser.add_argument("--cable-a-length", type=float, default=nd.CABLE_A_LENGTH, help="length of cable A in m (default: %(default)s)")
    parser.add_argument("--no-sweep", action="store_true", help="skip the rows against the fault current")
    args = parser.parse_args()
    return analyse(args.feeder_time, args.cable_a_length, sweep=not args.no_sweep)


if __name__ == "__main__":
    run_cli(main)
