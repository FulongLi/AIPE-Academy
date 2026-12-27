"""Lab - The converter in a voltage dip and in normal operation: the dip a fault leaves, the currents inside the
current limit, and reactive power against voltage in a strong and in a weak connection.

Purpose
    A three-phase fault on cable A of the course network of labs/power-systems/network_design.py leaves a part of
    the voltage at bus 2 and at bus 4, where the converter stands. The lab computes that dip, the reactive current
    the assumed dip characteristic of the design asks for, the active current that the current limit leaves room
    for, and what the converter's own current changes at its bus. It then applies the design's assumed
    characteristic of reactive power against voltage: how far all the reactive power of the converter moves its
    bus in the course network (a strong connection) and behind the pure reactance of the weak connection, and
    where characteristic and network settle together when the converter keeps within its rated current at the
    voltage it then has.

Inputs (SI units)
    --place                 place of the fault on cable A in m from bus 2, up to the length of the cable (default:
                            its far end, bus 3). A place between the buses is a variation. A fault at bus 2 itself
                            is refused: the grid leaves the converter no voltage to lock to.
    --active-power          active power of the converter before the fault in W, 0 to its rating (default: the
                            design's 10e3). It sets the active current before the fault and the reactive power the
                            rating leaves beside it; another value is a variation.
    --undisturbed-voltage   voltage of the converter's bus without its reactive power, per unit, for the
                            characteristic of reactive power against voltage (default: the low edge of the assumed
                            voltage band of the design); another value is a variation. Not below the assumed dip
                            threshold: there the dip characteristic applies.

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value and none describes a
    real site. The dip characteristic (below a threshold the converter gives reactive current in proportion to the
    missing voltage, within its current limit), the current limit, the characteristic of reactive power against
    voltage and the voltage band are assumed: they are no standard's and no grid code's numbers, and the design
    holds no times. A bolted, balanced three-phase fault in steady state: one phase, positive sequence, per unit.
    Before the fault every bus is at nominal voltage and the load is neglected, so the grid is 1 pu behind its
    impedance. During the dip the converter is a current source locked to the voltage of its own bus: reactive
    current first, active current with what the limit leaves, never more than before the fault. Currents are RMS
    and per unit of the converter's rated current; "reactive current" is counted positive when the converter
    supplies reactive power. In normal operation the limit is the rated current, 1 pu: at a voltage v the rating
    leaves sqrt((v S)^2 - P^2) of reactive power beside the active power P. The assumed, larger current limit applies
    in a dip only, below the dip threshold.

Outputs (JSON)
    dip              the fault at --place: the voltage the grid alone leaves at bus 2 and bus 4, the currents of the
                     converter there, the voltage of bus 4 with those currents, and the point where voltage and
                     characteristic settle together
    currents         one row per step of the voltage that remains (the interactive figure): reactive and active
                     current, their sum, the power delivered
    reactive_power   what the rating leaves beside the active power, at nominal voltage and at the undisturbed voltage
    strong           all that reactive power at bus 4 of the course network: by the first-order rule, by the
                     source behind the Thevenin impedance, and by the power flow with the load
    weak             the same behind the pure reactance of each short-circuit ratio of the design
    characteristic   reactive power against voltage: its corners; where it settles with each connection (the
                     voltage, the reactive power, the current and whether the rated current limits it) stands under
                     strong and weak

Validation performed by the script
    The voltage the grid alone leaves at bus 2 equals that of labs/power-systems/ps_faults.py. The voltage of bus 4
    during the fault is computed twice, in closed form and by the nodal equation. In every row the current stays
    within the limit and the active current within its value before the fault. The reactive power and the active
    power together give the rating. The settled point lies on the line of the network, gives no more reactive power
    than the characteristic asks for, and keeps the current within the rated current at the settled voltage. At a
    short-circuit ratio of 5 or more, where the first-order rule gives a change of at most 0.1 pu, the rule stays
    within 15 % of the exact change. The lab raises an error if one of these fails.

Limits
    Steady values during the dip, no course over time: no phase-locked loop, no current loop, no recovery ramp and
    no unbalanced fault. The first-order rule for the voltage change holds for a small change and is taken at
    nominal voltage. The weak connection is a pure reactance. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_ride_through.py
    python labs/power-systems/ps_ride_through.py --place 200
    python labs/power-systems/ps_ride_through.py --active-power 0
"""
from __future__ import annotations

import argparse
import cmath
import math

import network_design as nd
import ps_faults
from ps_network import Case, cq, finite, header, q, require, run_cli, solve

MODEL = "aipe-academy-ps-ride-through-1"
VOLTAGES = tuple(k / 10.0 for k in range(11))   # pu that remains at the converter: the steps of the interactive figure
ASSUMED = list(nd.ASSUMED) + [
    "The dip characteristic, the current limit, the characteristic of reactive power against voltage and the voltage band are assumed; no grid code is quoted.",
    "Before the fault every bus is at nominal voltage and the load is neglected; during the dip the converter is a current source locked to its own bus.",
    "In a dip the reactive current comes first; the active current takes what the limit leaves and never exceeds its value before the fault.",
    "In normal operation the converter keeps within its rated current; the larger current limit applies in a dip only.",
]
LIMITATIONS = [
    "Steady values during the dip: no course over time, no phase-locked loop, no recovery ramp, no unbalanced fault.",
    "The first-order rule for the voltage change holds for a small change; the weak connection is a pure reactance.",
    "In normal operation only the reactive power is cut back to the rated current; an active power that alone needs more at a low voltage is left as given.",
    "A model result, not a measurement.",
]


def v(quantity: dict) -> float:
    return quantity["value"]


# ----------------------------------------------------------------------------- the converter's own quantities
def active_before(active_power: float = nd.CONVERTER_POWER) -> float:
    """Active current before the fault in per unit of rated current, at nominal voltage."""
    return active_power / nd.converter_rating()


def reactive_available(active_power: float = nd.CONVERTER_POWER, voltage: float = 1.0) -> float:
    """Reactive power in var that the rated current leaves beside an active power at a voltage in per unit (default:
    nominal voltage): sqrt((v S)^2 - P^2). This is the limit of normal operation, not that of a dip."""
    return math.sqrt(max((voltage * nd.converter_rating()) ** 2 - active_power ** 2, 0.0))


def currents_in_dip(voltage: float, active_power: float = nd.CONVERTER_POWER) -> dict:
    """Reactive and active current at a voltage that remains (per unit), by the assumed characteristic and limit."""
    limit, rated = nd.CONVERTER_CURRENT_LIMIT, nd.converter_rated_current()
    reactive = nd.dip_reactive_current(voltage)
    room = math.sqrt(max(limit ** 2 - reactive ** 2, 0.0))
    active = min(active_before(active_power), room)
    return {
        "voltage": q(voltage, "pu"), "in_dip": voltage < nd.DIP_THRESHOLD,
        "reactive_current": q(reactive, "pu"), "reactive_current_a": q(reactive * rated, "A"),
        "room_for_active_current": q(room, "pu"),
        "active_current": q(active, "pu"), "active_current_a": q(active * rated, "A"),
        "current": q(math.hypot(active, reactive), "pu"), "current_a": q(math.hypot(active, reactive) * rated, "A"),
        "at_limit": math.hypot(active, reactive) >= limit - 1e-12,
        "active_power": q(voltage * active * nd.converter_rating(), "W"),
        "reactive_power": q(voltage * reactive * nd.converter_rating(), "var"),
    }


# ----------------------------------------------------------------------------- the dip a fault on cable A leaves
def fault_network(place: float) -> tuple[complex, complex]:
    """(voltage the grid alone leaves at bus 2, impedance seen from bus 4 during the fault), per unit on the common base."""
    behind = nd.thevenin(2)
    cable = nd.cable_impedance(place) if place else 0j
    return cable / (behind + cable), behind * cable / (behind + cable) + nd.cable_impedance(nd.CABLE_B_LENGTH)


def bus_4_with(open_voltage: complex, seen: complex, active: float, reactive: float) -> tuple[complex, complex]:
    """(voltage of bus 4, current of the converter) per unit on the common base, the current locked to that voltage:
    `active` in phase with it and `reactive` lagging it by a quarter cycle, both per unit of rated current."""
    w = seen * complex(active, -reactive) * nd.converter_rating() / nd.S_BASE
    require(abs(w.imag) < abs(open_voltage), "the fault is too close to bus 2: the grid leaves the converter no voltage to lock to")
    angle = cmath.phase(open_voltage) + math.asin(w.imag / abs(open_voltage))
    magnitude = w.real + abs(open_voltage) * math.cos(cmath.phase(open_voltage) - angle)
    turn = cmath.exp(1j * angle)
    return magnitude * turn, complex(active, -reactive) * nd.converter_rating() / nd.S_BASE * turn


def dip(place: float = nd.CABLE_A_LENGTH, active_power: float = nd.CONVERTER_POWER) -> dict:
    """The fault at a place on cable A: what the grid alone leaves, and what the converter's current changes."""
    open_voltage, seen = fault_network(place)
    alone = abs(open_voltage)
    first = currents_in_dip(alone, active_power)
    with_current, current = bus_4_with(open_voltage, seen, v(first["active_current"]), v(first["reactive_current"]))
    # Voltage and characteristic together: the characteristic reads the voltage that its own current helps to hold.
    settled = alone
    for _ in range(200):
        row = currents_in_dip(settled, active_power)
        after = abs(bus_4_with(open_voltage, seen, v(row["active_current"]), v(row["reactive_current"]))[0])
        if abs(after - settled) < 1e-13:
            break
        settled = 0.5 * (settled + after)
    row = currents_in_dip(settled, active_power)
    behind = nd.thevenin(2) * (nd.cable_impedance(place) if place else 0j) / (nd.thevenin(2) + (nd.cable_impedance(place) if place else 0j))
    return {
        "place": q(place, "m"),
        "grid_alone": {"voltage_bus_2": q(alone, "pu"), "voltage_bus_4": q(alone, "pu"), "missing": q(1.0 - alone, "pu")},
        "impedance_seen_from_bus_4": cq(seen, "pu"),
        "converter": first,
        "with_converter": {"voltage_bus_4": q(abs(with_current), "pu"), "voltage_bus_2": q(abs(open_voltage + behind * current), "pu"),
                           "rise_bus_4": q(abs(with_current) - alone, "pu"),
                           "rise_bus_4_first_order": q((seen * complex(v(first["active_current"]), -v(first["reactive_current"]))).real
                                                       * nd.converter_rating() / nd.S_BASE, "pu"),
                           "by_nodal_equation": q(abs(open_voltage + seen * current), "pu")},
        "settled": {"voltage_bus_4": q(settled, "pu"), "reactive_current": row["reactive_current"], "reactive_current_a": row["reactive_current_a"],
                    "active_current": row["active_current"]},
    }


# ----------------------------------------------------------------------------- reactive power and the voltage of the bus
def behind_impedance(z: complex, p: float, reactive: float, source: float = 1.0) -> float:
    """Voltage in per unit of a bus that injects p + j reactive (per unit) into a source behind the impedance z."""
    b = source ** 2 + 2.0 * (z.real * p + z.imag * reactive)
    c = abs(z) ** 2 * (p ** 2 + reactive ** 2)
    require(b * b >= 4.0 * c, "the connection cannot carry that power")
    return math.sqrt((b + math.sqrt(b * b - 4.0 * c)) / 2.0)


def volt_var(voltage: float) -> float:
    """Share of its reactive power that the assumed characteristic asks for at a voltage in per unit: +1 supplies all
    of it (low voltage), -1 absorbs all of it (high voltage), 0 inside the dead band."""
    deviation = 1.0 - voltage
    beyond = abs(deviation) - nd.VOLT_VAR_DEADBAND
    if beyond <= 0.0:
        return 0.0
    return math.copysign(min(1.0, beyond / (nd.VOLT_VAR_FULL - nd.VOLT_VAR_DEADBAND)), deviation)


def share_given(voltage: float, active_power: float = nd.CONVERTER_POWER) -> float:
    """Share of the reactive power of nominal voltage that the converter really gives at a voltage in per unit: what
    the characteristic asks for, cut back to what the rated current leaves beside the active power at that voltage."""
    full = reactive_available(active_power)
    if full <= 0.0:
        return 0.0
    asked = volt_var(voltage)
    return math.copysign(min(abs(asked), reactive_available(active_power, voltage) / full), asked)


def settle(undisturbed: float, change_at_full: float, active_power: float = nd.CONVERTER_POWER) -> dict:
    """Where the converter and the line of the network meet. The network: the voltage is `undisturbed` without
    reactive power and rises by `change_at_full` per unit when the converter supplies all the reactive power that its
    rating leaves at nominal voltage (first-order rule). The converter: the characteristic, within the rated current
    at the voltage it has."""
    low, high = min(undisturbed, 1.0) - abs(change_at_full) - 1e-9, max(undisturbed, 1.0) + abs(change_at_full) + 1e-9
    for _ in range(200):   # v - undisturbed - change * share(v) is negative at the low end and positive at the high end: bisection
        mid = 0.5 * (low + high)
        if mid - undisturbed - change_at_full * share_given(mid, active_power) < 0.0:
            low = mid
        else:
            high = mid
    voltage = 0.5 * (low + high)
    share, asked = share_given(voltage, active_power), volt_var(voltage)
    reactive = share * reactive_available(active_power)
    current = math.hypot(active_power, reactive) / (voltage * nd.converter_rating())
    return {"undisturbed": q(undisturbed, "pu"), "voltage": q(voltage, "pu"), "share": q(share, "1"), "share_asked": q(asked, "1"),
            "reactive_power": q(reactive, "var"), "reactive_power_available": q(reactive_available(active_power, voltage), "var"),
            "current": q(current, "pu"), "at_rated_current": abs(share) < abs(asked) - 1e-12,
            "raised_by": q(voltage - undisturbed, "pu"), "deviation_left": q(1.0 - voltage, "pu"),
            "within_band": abs(1.0 - voltage) <= nd.VOLTAGE_BAND}


def analyse(place: float = nd.CABLE_A_LENGTH, active_power: float = nd.CONVERTER_POWER, undisturbed: float = 1.0 - nd.VOLTAGE_BAND) -> dict:
    finite("the place of the fault", place, least=0.0, most=nd.CABLE_A_LENGTH)
    finite("the active power of the converter", active_power, least=0.0, most=nd.converter_rating())
    finite("the undisturbed voltage", undisturbed, least=nd.DIP_THRESHOLD, most=1.2)
    rating = nd.converter_rating()
    reactive = reactive_available(active_power)
    own = reactive / rating                      # per unit of the converter's rating
    common = reactive / nd.S_BASE                # per unit on the common base
    z4 = nd.thevenin(4)

    # ---- strong connection: bus 4 of the course network
    flow = [abs(solve(Case(converter_power=active_power, converter_reactive=value))["voltage"][4]) for value in (0.0, reactive)]
    source = [behind_impedance(z4, active_power / nd.S_BASE, value) for value in (0.0, common)]
    strong = {
        "short_circuit_ratio": q(nd.short_circuit_ratio(), "1"), "thevenin": cq(z4, "pu"), "reactance": q(z4.imag, "pu"),
        "reactive_power_common_base": q(common, "pu"),
        "change_first_order": q(z4.imag * common, "pu"),
        "change_behind_thevenin": q(source[1] - source[0], "pu"),
        "change_by_power_flow": q(flow[1] - flow[0], "pu"),
        "voltage_by_power_flow": {"without": q(flow[0], "pu"), "with": q(flow[1], "pu")},
        "settled": settle(undisturbed, z4.imag * common, active_power),
    }

    # ---- weak connection: the converter alone behind a pure reactance
    weak = []
    for ratio in nd.WEAK_GRID_RATIOS:
        x = nd.weak_grid_reactance(ratio) / nd.converter_base_impedance()
        row = {"short_circuit_ratio": q(ratio, "1"), "reactance": q(x, "pu"), "reactance_ohm": q(nd.weak_grid_reactance(ratio), "Ohm"),
               "change_first_order": q(x * own, "pu"), "settled": settle(undisturbed, x * own, active_power)}
        p = active_power / rating
        if p ** 2 + own ** 2 <= (1.0 + 2.0 * x * own) ** 2 / (4.0 * x * x) and p <= 1.0 / (2.0 * x):
            row["change_exact"] = q(behind_impedance(complex(0.0, x), p, own) - behind_impedance(complex(0.0, x), p, 0.0), "pu")
        weak.append(row)

    result = {
        **header(MODEL, "analytical-example", ASSUMED, LIMITATIONS),
        "inputs": {"place": q(place, "m"), "active_power": q(active_power, "W"), "undisturbed_voltage": q(undisturbed, "pu"),
                   "voltage_before_fault": q(1.0, "pu")},
        "converter": {"rating": q(rating, "VA"), "rated_current": q(nd.converter_rated_current(), "A"),
                      "current_limit": q(nd.CONVERTER_CURRENT_LIMIT, "pu"), "current_limit_a": q(nd.CONVERTER_CURRENT_LIMIT * nd.converter_rated_current(), "A"),
                      "active_current_before": q(active_before(active_power), "pu"),
                      "dip_threshold": q(nd.DIP_THRESHOLD, "pu"), "dip_gain": q(nd.DIP_GAIN, "pu/pu"),
                      "these_are": "assumed; no standard's and no grid code's numbers"},
        "dip": dip(place, active_power),
        "currents": [currents_in_dip(voltage, active_power) for voltage in VOLTAGES],
        "reactive_power": {"available": q(reactive, "var"), "own_base": q(own, "pu"), "common_base": q(common, "pu"),
                           "available_at_undisturbed_voltage": q(reactive_available(active_power, undisturbed), "var"),
                           "limit": "the rated current at the voltage of the bus: sqrt((v S)^2 - P^2); the larger current limit applies in a dip only"},
        "strong": strong,
        "weak": weak,
        "characteristic": {"dead_band": q(nd.VOLT_VAR_DEADBAND, "pu"), "full_at": q(nd.VOLT_VAR_FULL, "pu"), "voltage_band": q(nd.VOLTAGE_BAND, "pu"),
                           "share_at_undisturbed": q(volt_var(undisturbed), "1"),
                           "these_are": "assumed; no standard's and no grid code's numbers"},
    }

    # ---- validation
    d = result["dip"]
    limit = nd.CONVERTER_CURRENT_LIMIT
    checks = {
        "dip_equals_the_fault_lab": math.isclose(v(d["grid_alone"]["voltage_bus_2"]), v(ps_faults.at_place(place)["voltage_bus_2"]), rel_tol=1e-12, abs_tol=1e-15),
        "bus_4_two_ways": math.isclose(v(d["with_converter"]["voltage_bus_4"]), v(d["with_converter"]["by_nodal_equation"]), rel_tol=1e-12, abs_tol=1e-15),
        "within_the_limit": all(v(row["current"]) <= limit + 1e-12 and v(row["active_current"]) <= active_before(active_power) + 1e-12
                                for row in result["currents"] + [d["converter"]]),
        "reactive_first": all(v(row["reactive_current"]) == nd.dip_reactive_current(v(row["voltage"])) for row in result["currents"]),
        "rating": math.isclose(math.hypot(active_power, reactive), rating, rel_tol=1e-12),
        "settled_on_the_line_of_the_network": all(abs(v(s["voltage"]) - v(s["undisturbed"]) - change * v(s["share"])) < 1e-9
                                                  for s, change in [(strong["settled"], v(strong["change_first_order"]))]
                                                  + [(row["settled"], v(row["change_first_order"])) for row in weak]),
        "settled_within_characteristic_and_rated_current": all(
            abs(v(s["share"])) <= abs(v(s["share_asked"])) + 1e-12
            and v(s["current"]) <= max(1.0, active_power / (v(s["voltage"]) * rating)) + 1e-9      # the lab does not curtail active power
            and (s["at_rated_current"] or abs(v(s["share"]) - v(s["share_asked"])) < 1e-9)
            for s in [strong["settled"]] + [row["settled"] for row in weak]),
        "first_order_is_close": all(abs(v(row["change_first_order"]) - v(row["change_exact"])) <= 0.15 * v(row["change_exact"])
                                    for row in weak + [{**strong, "change_exact": strong["change_by_power_flow"]}]
                                    if "change_exact" in row and v(row["short_circuit_ratio"]) >= 5.0 and 0.0 < v(row["change_first_order"]) <= 0.1),
    }
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")
    result["checks"] = checks
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--place", type=float, default=nd.CABLE_A_LENGTH, help="place of the fault on cable A in m from bus 2 (default: %(default)s)")
    parser.add_argument("--active-power", type=float, default=nd.CONVERTER_POWER, help="active power of the converter before the fault in W (default: %(default)s)")
    parser.add_argument("--undisturbed-voltage", type=float, default=1.0 - nd.VOLTAGE_BAND,
                        help="voltage of the converter's bus without its reactive power, per unit (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.place, args.active_power, args.undisturbed_voltage)


if __name__ == "__main__":
    run_cli(main)
