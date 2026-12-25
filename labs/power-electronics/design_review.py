"""Lab - From specification to design review: the 10 kW inverter of the course against its requirements.

Purpose
    The written lessons carried one design from the switch states to the junction temperature:
    a 10 kW three-phase inverter on an 800 V DC link, 400 V line-to-line, switching at
    10.05 kHz. This lab turns an application statement into specification rows and reviews
    the design against them. It computes nothing about the converter itself: every design
    value is what the lab that owns it returns (inverter_currents.py, device_datasheet.py,
    device_core.py, gate_drive_dead_time.py, loss_budget.py, thermal_chain.py,
    thermal_transient.py, thermal_electro.py). What this lab adds is the review: limit, value,
    margin, verdict and the class of evidence for each row, the same rows at a stated worst
    case, and how far each input moves the tightest margin.

Inputs (SI units)
    --t-ambient-max             highest ambient temperature of the worst case, in degC (default 55, assumed)
    --dc-link-tolerance         tolerance of the DC-link voltage as a share of 800 V (default 0.05, assumed)
    --efficiency-min            required efficiency at rated power, as a share (default 0.988, assumed requirement)
    --capacitor-current-rating  RMS current rating of the DC-link capacitor, in A (default 12, assumed requirement)
    --step                      relative change of each input in the sensitivity study (default 0.10)

Assumptions
    Those of the owning labs: a representative device that describes no product, assumed
    cooling figures, 20 nH of commutation loop, ideal DC link. The requirements that no lab
    holds are assumed and listed under "assumed". A temperature is compared with its limit as
    a rise above ambient, because a share of a Celsius value has no meaning. The transient lab
    takes its loss at a fixed 150 degC, so its rise above ambient does not depend on the
    ambient temperature: for another ambient the lab shifts that result, and checks the shift
    against the transient lab's own network.

Outputs (JSON)
    application     the application statement in words and which rows each of its words became
    review          the rows, sorted by margin: requirement, condition, limit, value, margin (absolute
                    and as a share of the limit), verdict, evidence class, owning lab; the tightest
                    row; the number of rows per evidence class (measured: none)
    efficiency_condition
                    the efficiency over the load from the loss-budget lab against the required
                    minimum: where the requirement holds and where it does not
    ambient         the thermal rows and the tightest row at four ambient temperatures
    corner          three rows recomputed at the worst case: DC link at its upper and lower
                    tolerance, highest ambient, on-resistance at its maximum
    sensitivity     the margin of the turn-off voltage peak with each input moved by the step
    findings        three findings written as requirement, evidence, gap, action, owner
    not_reviewed    what this review did not look at
    aipe            that no AIPE tool is compared with, and why

Validation performed by the script
    Every row is recomputed from the limit and the value it prints; the rows are in the order
    of their margins; the evidence classes add up to the number of rows; the ambient study at
    the nominal ambient reproduces the review; the shift of the overload row agrees with the
    transient lab's network; each sensitivity brackets the nominal margin.

Limits
    A review of calculated values, not a measurement: every row rests on analysis or on a
    simulation of an assumed circuit, none on hardware. EMC, insulation distances, the
    grid-side control loops, pulsed-current ratings, mechanics and lifetime are not reviewed.
    A design review does not replace testing, and this lab is not compliance guidance.

Reproduce
    python labs/power-electronics/design_review.py
    python labs/power-electronics/design_review.py --t-ambient-max 70
    python labs/power-electronics/design_review.py --dc-link-tolerance 0.1 --efficiency-min 0.99
"""
from __future__ import annotations

import argparse
import dataclasses
import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import device_core as dev  # noqa: E402
import device_datasheet  # noqa: E402
import gate_drive_dead_time  # noqa: E402
import inverter_core as core  # noqa: E402
import inverter_currents  # noqa: E402
import loss_budget  # noqa: E402
import loss_core as lc  # noqa: E402
import thermal_chain  # noqa: E402
import thermal_electro  # noqa: E402
import thermal_transient  # noqa: E402

MODEL = "design-review-v1"
T_AMBIENT_MAX = 55.0          # degC, highest ambient of the worst case (assumed)
DC_LINK_TOLERANCE = 0.05      # share of the nominal DC-link voltage (assumed)
EFFICIENCY_MIN = 0.988        # required efficiency at rated power (assumed requirement)
CAPACITOR_RATING = 12.0       # A, RMS current rating of the DC-link capacitor (assumed requirement)
STEP = 0.10                   # relative change of an input in the sensitivity study
AMBIENTS = (25.0, 40.0, 55.0, 70.0)   # degC, the ambient temperatures of thermal_chain.py
DRIVER_MISMATCH = 25e-9      # s, the default of gate_drive_dead_time.py
BLANKING = 300e-9            # s, the default of gate_drive_dead_time.py
EVIDENCE = ("analytical", "simulated", "measured")
ASSUMED = [
    "Required efficiency at rated power: 98.8 % (assumed requirement, taken from no standard).",
    "RMS current rating of the DC-link capacitor: 12 A (assumed requirement, describes no product).",
    "Worst case: ambient up to 55 degC and a DC link within 5 % of 800 V (assumed).",
    "Sensitivity study: each input moved by 10 % either way, a step chosen for comparison and not a tolerance.",
    "From the owning labs: device voltage limit of 80 % of the blocking voltage, junction design limit of 150 degC, "
    "maximum on-resistance 1.3 times the typical value, overload of 125 % for 10 s, 20 nH of commutation loop, "
    "a representative device that describes no product.",
]
APPLICATION = ("Feed 10 kW into a 400 V three-phase source from an 800 V DC link, in a cabinet at 40 degC: "
               "efficient, reliable and compact.")
NOT_REVIEWED = [
    {"topic": "EMC", "why": "no lab computes an emission; the lessons on conducted EMI and on grounding and shielding are not written yet"},
    {"topic": "insulation, creepage and clearance", "why": "no distance is computed here; the lesson on insulation, creepage and clearance does it"},
    {"topic": "grid-side control", "why": "the current loop is designed in the lesson on the dq frame; synchronisation and the DC-link loop are not"},
    {"topic": "pulsed-current rating and safe operating area", "why": "the labs hold a continuous-current rating only"},
    {"topic": "pre-charge and protection thresholds other than the short circuit",
     "why": "the lesson on pre-charge and protection sets them; the worst case here is the highest normal link voltage, not a fault"},
    {"topic": "mechanics, volume and cost", "why": "the word 'compact' never became a quantity"},
    {"topic": "lifetime", "why": "no mission profile is stated; the website's article on mission profiles treats the method"},
]


def q(value: float, unit: str) -> dict:
    return {"value": value, "unit": unit}


def v(quantity: dict) -> float:
    return quantity["value"]


# ----------------------------------------------------------------------------- the owning labs, each called once

@functools.lru_cache(maxsize=1)
def owners() -> dict:
    """The results of the labs that own the design values, at the defaults of the running design."""
    chain = thermal_chain.analyse()
    return {
        "currents": inverter_currents.analyse(run_ngspice=False),
        # The three parts of the gate-drive lab the review needs, with that lab's default inputs (its whole run
        # also treats cases the design does not use).
        "timing": gate_drive_dead_time.timing(dev.T_HOT, DRIVER_MISMATCH),
        "clamp": gate_drive_dead_time.induced_gate_voltage(0.0, dev.MOSFET.v_gs_off, dev.T_HOT),
        "fault": gate_drive_dead_time.short_circuit(BLANKING, dev.T_HOT),
        "budget": loss_budget.analyse(),
        "chain": chain,
        "transient": thermal_transient.analyse(),
        "datasheet": device_datasheet.analyse(t_case=v(chain["temperatures"]["case"])),
    }


@functools.lru_cache(maxsize=64)
def turn_off_peak(v_dc: float = dev.V_DC, current: float = dev.I_LOAD, r_off: float = dev.R_G_OFF_EXT, l_loop: float = dev.L_LOOP) -> float:
    """Peak drain-source voltage at turn-off from the circuit model of device_core.py, at 25 degC."""
    if (v_dc, current, r_off, l_loop) == (dev.V_DC, dev.I_LOAD, dev.R_G_OFF_EXT, dev.L_LOOP):
        return dev.design_event("off").metrics["v_ds_peak"]
    return dev.simulate("off", dev.MOSFET, v_dc, current, r_off, 25.0, l_loop).metrics["v_ds_peak"]


@functools.lru_cache(maxsize=64)
def junction_steady(t_ambient: float, spread: float = 1.0) -> float:
    """Junction temperature with the electro-thermal loop closed (thermal_electro.py); spread scales the on-resistance."""
    device = lc.MOSFET if spread == 1.0 else dataclasses.replace(lc.MOSFET, r_on_25=spread * lc.MOSFET.r_on_25)
    point = thermal_electro.solve(1.0, lc.R_SA, t_ambient, device)
    if not point["exists"]:
        raise ValueError(f"no thermal operating point exists at an ambient of {t_ambient:g} degC: the loss outruns the cooling")
    return point["t_j"]


def junction_overload(t_ambient: float) -> float:
    """Peak of the junction temperature at the end of the overload of thermal_transient.py, moved to another ambient."""
    return v(owners()["transient"]["overload"]["peak_at_end"]) + (t_ambient - lc.T_AMBIENT)


def modulation_index(v_dc: float = dev.V_DC) -> float:
    return dataclasses.replace(lc.OP, v_dc=v_dc).modulation_index


# ----------------------------------------------------------------------------- the rows

def row(key: str, name: str, requirement: str, condition: str, verification: str, owner: str, evidence: str, basis: str,
        value: float, limit: float, unit: str, zero: float = 0.0) -> dict:
    """One row of the review. The share of the limit is counted from zero, which is the ambient for a temperature."""
    if limit <= zero:
        raise ValueError(f"the limit of the row '{name}' does not lie above its reference")
    used = (value - zero) / (limit - zero)
    return {
        "id": key, "name": name, "requirement": requirement, "condition": condition, "verification": verification,
        "owning_lab": owner, "limit_basis": basis,
        "limit": q(limit, unit), "value": q(value, unit), "counted_from": q(zero, unit),
        "margin": q(limit - value, "K" if unit == "degC" else unit),
        "share_of_limit": q(used, "1"), "margin_share": q(1.0 - used, "1"),
        "verdict": "meets" if value <= limit else "does not meet",
        "evidence": evidence, "measured": "none",
    }


def rows(t_ambient: float = lc.T_AMBIENT, efficiency_min: float = EFFICIENCY_MIN, capacitor_rating: float = CAPACITOR_RATING) -> list[dict]:
    """The rows of the review at an ambient temperature, sorted by margin: the tightest first."""
    o = owners()
    currents, budget, datasheet = o["currents"], o["budget"], o["datasheet"]
    timing, clamp, fault = o["timing"], o["clamp"], o["fault"]
    output = v(budget["budget"]["output_power"])
    limit_t = lc.T_J_DESIGN
    lab = "labs/power-electronics/"
    out = [
        row("modulation_index", "Modulation index", "the bridge voltage stays in the linear range of sine-triangle PWM",
            "rated power at a power factor of 0.9, DC link at 800 V", "analysis; later a spectrum of the line voltage",
            lab + "inverter_currents.py", "analytical", "property of the modulator",
            v(currents["operating_point"]["modulation_index"]), core.LINEAR_LIMIT["spwm"], "1"),
        row("voltage_peak", "Turn-off voltage peak", "the device voltage stays below 80 % of its blocking voltage",
            "turn-off of the peak phase current at 800 V, 25 degC, 20 nH of loop", "circuit simulation; later a double-pulse measurement",
            lab + "device_core.py", "simulated", "derating held by the labs",
            turn_off_peak(), v(fault["soft_turn_off"]["voltage_limit"]), "V"),
        row("device_current", "Device RMS current", "the RMS current of a position stays below the continuous rating",
            "rated power; rating at the case temperature of the thermal chain", "switched model; later a current measurement",
            lab + "inverter_currents.py", "simulated", "device figure of the labs",
            v(currents["switched_model"]["high_side_position"]["position_current_rms"]),
            v(datasheet["current_rating"]["at_case_temperature"]["continuous_current"]), "A"),
        row("induced_gate", "Induced gate voltage", "the gate of the off switch stays below its threshold",
            "junction at 150 degC, off-state voltage of -4 V with an active clamp", "circuit simulation; later a gate measurement",
            lab + "gate_drive_dead_time.py", "simulated", "device figure of the labs",
            v(clamp["rise_above_off_level"]), v(clamp["threshold_when_hot"]) - v(clamp["off_voltage"]), "V"),
        row("dead_time", "Dead time needed", "the chosen dead time covers the smallest safe one",
            "worst case over 25 and 150 degC and over load, 25 ns of driver mismatch", "circuit simulation; later a shoot-through test",
            lab + "gate_drive_dead_time.py", "simulated", "design choice of the labs",
            timing["minimum"], lc.T_DEAD, "s"),
        row("short_circuit", "Short-circuit time", "a short circuit is turned off within the withstand time",
            "junction at 150 degC, 800 V, soft turn-off", "analysis; later a short-circuit test",
            lab + "gate_drive_dead_time.py", "analytical", "device figure of the labs",
            v(fault["time_from_fault_to_off"]), v(fault["withstand_time"]), "s"),
        row("loss", "Loss at rated power", f"the efficiency is at least {100.0 * efficiency_min:g} %",
            "rated power, 800 V, loss taken with the junction at 150 degC", "analysis; later a loss measurement",
            lab + "loss_budget.py", "analytical", "assumed requirement",
            v(budget["budget"]["total_loss"]), output * (1.0 / efficiency_min - 1.0), "W"),
        row("junction_steady", "Junction, steady", "the junction stays below its design limit",
            f"rated power, ambient of {t_ambient:g} degC, typical on-resistance, loss and temperature solved together",
            "analysis; later a temperature measurement", lab + "thermal_electro.py", "analytical", "design limit of the labs",
            junction_steady(t_ambient), limit_t, "degC", t_ambient),
        row("junction_overload", "Junction, overload", "the junction stays below its design limit in an overload",
            f"125 % load for 10 s from rated power, ambient of {t_ambient:g} degC, loss taken at 150 degC",
            "analysis; later a temperature measurement", lab + "thermal_transient.py", "analytical", "design limit of the labs",
            junction_overload(t_ambient), limit_t, "degC", t_ambient),
        row("capacitor_current", "Capacitor RMS current", "the DC-link capacitor current stays below its rating",
            "rated power at a power factor of 0.9", "switched model; later a current measurement",
            lab + "inverter_currents.py", "simulated", "assumed requirement",
            v(currents["switched_model"]["dc_link_capacitor_current_rms"]), capacitor_rating, "A"),
    ]
    return sorted(out, key=lambda r: v(r["margin_share"]))


def summary(table: list[dict]) -> dict:
    counts = {name: sum(r["evidence"] == name for r in table) for name in EVIDENCE}
    return {"tightest": table[0]["id"], "tightest_margin_share": table[0]["margin_share"],
            "all_rows_meet": all(r["verdict"] == "meets" for r in table),
            "rows_that_do_not_meet": [r["id"] for r in table if r["verdict"] != "meets"],
            "evidence": counts}


def by_id(table: list[dict]) -> dict:
    return {r["id"]: r for r in table}


# ----------------------------------------------------------------------------- a requirement and its condition

def efficiency_condition(efficiency_min: float) -> dict:
    """The efficiency curve of the loss-budget lab against the required minimum: where the requirement holds."""
    budget = owners()["budget"]
    curve = [{"load_share": point["load_share"], "efficiency": point["efficiency"]} for point in budget["curve"]]
    efficiency = lambda load: loss_budget.budget(load, 150.0, lc.F_SW, 1)["efficiency"]
    low, high = v(curve[0]["load_share"]), v(budget["shape"]["load_of_best_efficiency_on_curve"])
    holds_from = None
    if efficiency(low) < efficiency_min <= efficiency(high):
        for _ in range(50):
            mid = 0.5 * (low + high)
            if efficiency(mid) < efficiency_min:
                low = mid
            else:
                high = mid
        holds_from = high
    fine = [0.05 + 0.025 * k for k in range(47)]      # the loads the loss-budget lab accepts, 5 % to 120 %
    return {
        "required_efficiency": q(efficiency_min, "1"), "curve": curve,
        "curve_fine": [{"load_share": q(load, "1"), "efficiency": q(efficiency(load), "1")} for load in fine],
        "at_rated_power": budget["budget"]["efficiency"], "at_the_lowest_load": curve[0]["efficiency"],
        "lowest_load": curve[0]["load_share"], "best": budget["shape"]["best_efficiency_on_curve"],
        "holds_from_load_share": None if holds_from is None else q(holds_from, "1"),
        "holds_at_rated_power": v(budget["budget"]["efficiency"]) >= efficiency_min,
        "holds_at_the_lowest_load": v(curve[0]["efficiency"]) >= efficiency_min,
    }


# ----------------------------------------------------------------------------- ambient, corner, sensitivity

def ambient_step(t_ambient: float, efficiency_min: float, capacitor_rating: float) -> dict:
    table = rows(t_ambient, efficiency_min, capacitor_rating)
    steady = by_id(table)["junction_steady"]
    return {"ambient": q(t_ambient, "degC"), "junction": steady["value"], "junction_margin": steady["margin"],
            "junction_overload": by_id(table)["junction_overload"]["value"],
            "tightest": table[0]["id"], "tightest_name": table[0]["name"], "tightest_margin_share": table[0]["margin_share"],
            "rows_that_do_not_meet": [r["id"] for r in table if r["verdict"] != "meets"],
            "share_of_limit": {r["id"]: r["share_of_limit"] for r in table}}


def corner(t_ambient_max: float, tolerance: float) -> dict:
    """Three rows at the worst case the labs can express, beside their nominal values."""
    nominal = by_id(rows())
    spread = v(owners()["datasheet"]["inputs"]["maximum_over_typical_on_resistance"])
    high, low = dev.V_DC * (1.0 + tolerance), dev.V_DC * (1.0 - tolerance)

    def at(key: str, condition: str, value: float, zero: float = 0.0) -> dict:
        base = nominal[key]
        moved = row(key, base["name"], base["requirement"], condition, base["verification"], base["owning_lab"], base["evidence"],
                    base["limit_basis"], value, v(base["limit"]), base["limit"]["unit"], zero)
        return {"id": key, "name": base["name"], "condition": condition, "limit": base["limit"],
                "nominal": {k: base[k] for k in ("value", "margin", "share_of_limit", "margin_share", "verdict")},
                "corner": {k: moved[k] for k in ("value", "margin", "share_of_limit", "margin_share", "verdict")}}

    return {
        "dc_link_high": q(high, "V"), "dc_link_low": q(low, "V"), "ambient": q(t_ambient_max, "degC"),
        "on_resistance_over_typical": q(spread, "1"),
        "rows": [
            at("voltage_peak", f"DC link at its upper tolerance of {high:g} V", turn_off_peak(v_dc=high)),
            at("modulation_index", f"DC link at its lower tolerance of {low:g} V", modulation_index(low)),
            at("junction_steady", f"ambient of {t_ambient_max:g} degC and the on-resistance at {spread:g} times its typical value",
               junction_steady(t_ambient_max, spread), t_ambient_max),
        ],
    }


def sensitivity(step: float) -> dict:
    """The margin of the turn-off voltage peak with each input of the circuit model moved by the step, largest effect first."""
    limit = v(by_id(rows())["voltage_peak"]["limit"])
    nominal = limit - turn_off_peak()
    inputs = [
        ("dc_link_voltage", "DC-link voltage", lambda k: turn_off_peak(v_dc=dev.V_DC * k)),
        ("loop_inductance", "Loop inductance", lambda k: turn_off_peak(l_loop=dev.L_LOOP * k)),
        ("load_current", "Load current", lambda k: turn_off_peak(current=dev.I_LOAD * k)),
        ("gate_resistance", "Turn-off gate resistance", lambda k: turn_off_peak(r_off=dev.R_G_OFF_EXT * k)),
    ]
    out = []
    for key, name, peak in inputs:
        minus, plus = limit - peak(1.0 - step), limit - peak(1.0 + step)
        if not min(minus, plus) <= nominal <= max(minus, plus):
            raise ValueError(f"internal check failed: the margins for the {name.lower()} do not bracket the nominal margin")
        out.append({"id": key, "name": name, "margin_at_minus": q(minus, "V"), "margin_at_plus": q(plus, "V"),
                    "span": q(abs(plus - minus), "V"), "smallest_margin": q(min(minus, plus), "V")})
    out.sort(key=lambda item: -v(item["span"]))
    doubled = limit - turn_off_peak(l_loop=2.0 * dev.L_LOOP)
    return {"row": "voltage_peak", "step": q(step, "1"), "limit": q(limit, "V"), "nominal_margin": q(nominal, "V"), "inputs": out,
            "loop_inductance_doubled": {"loop_inductance": q(2.0 * dev.L_LOOP, "H"), "margin": q(doubled, "V"),
                                        "note": "The step ranks the inputs; it is not their uncertainty. The loop inductance is assumed."}}


# ----------------------------------------------------------------------------- findings

def findings(table: list[dict], at_corner: dict, study: dict) -> list[dict]:
    peak = by_id(table)["voltage_peak"]
    hot = next(r for r in at_corner["rows"] if r["id"] == "junction_steady")
    return [
        {"requirement": f"{peak['name']}: at most {v(peak['limit']):.0f} V, {peak['condition']}.",
         "evidence": f"Simulated: {v(peak['value']):.0f} V. Measured: none.",
         "gap": f"The loop inductance is assumed. With twice the assumed value the margin falls from {v(study['nominal_margin']):.1f} V "
                f"to {v(study['loop_inductance_doubled']['margin']):.1f} V, and the DC-link tolerance takes more than that.",
         "action": "Measure the turn-off peak in a double-pulse test on the first board, at the highest DC-link voltage.",
         "owner": "power-stage designer"},
        {"requirement": f"{hot['name']}: at most {v(hot['limit']):.0f} degC.",
         "evidence": f"Analytical: {v(hot['nominal']['value']):.1f} degC at the nominal ambient with the typical on-resistance. Measured: none.",
         "gap": f"The requirement names no ambient range and no device tolerance. With an {hot['condition']} the junction reaches "
                f"{v(hot['corner']['value']):.1f} degC: {hot['corner']['verdict']}.",
         "action": "State the ambient range in the specification; then lower the sink resistance or limit the power at high ambient.",
         "owner": "system engineer, then thermal designer"},
        {"requirement": "Every row of the specification names how it is verified.",
         "evidence": f"{summary(table)['evidence']['analytical']} rows rest on analysis, {summary(table)['evidence']['simulated']} on simulation. "
                     "Measured: none.",
         "gap": "No row is closed by a measurement, and several rows rest on assumed figures.",
         "action": "Write the test plan that names, for each row, the measurement that closes it.",
         "owner": "test engineer"},
    ]


# ----------------------------------------------------------------------------- the lab

def analyse(t_ambient_max: float = T_AMBIENT_MAX, dc_link_tolerance: float = DC_LINK_TOLERANCE, efficiency_min: float = EFFICIENCY_MIN,
            capacitor_rating: float = CAPACITOR_RATING, step: float = STEP) -> dict:
    t_ambient_max, dc_link_tolerance = core.finite("t_ambient_max", t_ambient_max), core.finite("dc_link_tolerance", dc_link_tolerance)
    efficiency_min, step = core.finite("efficiency_min", efficiency_min), core.finite("step", step)
    capacitor_rating = core.positive("capacitor_rating", capacitor_rating)
    if not lc.T_AMBIENT <= t_ambient_max < lc.T_J_DESIGN:
        raise ValueError(f"t_ambient_max must lie between the nominal ambient of {lc.T_AMBIENT:g} degC and the junction design limit")
    if not 0.0 <= dc_link_tolerance <= 0.2:
        raise ValueError("dc_link_tolerance must lie between 0 and 0.2")
    if not 0.9 <= efficiency_min < 1.0:
        raise ValueError("efficiency_min must lie between 0.9 and 1, as a share and not in per cent")
    if not 0.01 <= step <= 0.25:
        raise ValueError("step must lie between 0.01 and 0.25")
    table = rows(lc.T_AMBIENT, efficiency_min, capacitor_rating)
    # The review checks itself: every row follows from the limit and the value it prints, and the order is that of the margins.
    for r in table:
        zero = v(r["counted_from"])
        if abs(v(r["margin"]) - (v(r["limit"]) - v(r["value"]))) > 1e-12 * max(1.0, abs(v(r["limit"]))):
            raise ValueError(f"internal check failed: the margin of the row '{r['name']}' is not its limit less its value")
        if abs(v(r["share_of_limit"]) + v(r["margin_share"]) - 1.0) > 1e-12 or abs(v(r["margin_share"]) * (v(r["limit"]) - zero) - v(r["margin"])) > 1e-9 * (v(r["limit"]) - zero):
            raise ValueError(f"internal check failed: the shares of the row '{r['name']}' do not follow from its margin")
        if (r["verdict"] == "meets") != (v(r["margin"]) >= 0.0):
            raise ValueError(f"internal check failed: the verdict of the row '{r['name']}' contradicts its margin")
    shares = [v(r["margin_share"]) for r in table]
    if shares != sorted(shares):
        raise ValueError("internal check failed: the rows are not in the order of their margins")
    review = summary(table)
    if sum(review["evidence"].values()) != len(table) or review["evidence"]["measured"] != 0:
        raise ValueError("internal check failed: the evidence classes do not add up, or a row claims a measurement")
    steps = [ambient_step(t, efficiency_min, capacitor_rating) for t in AMBIENTS]
    at_nominal = next(s for s in steps if v(s["ambient"]) == lc.T_AMBIENT)
    if at_nominal["tightest"] != review["tightest"] or v(at_nominal["junction"]) != v(by_id(table)["junction_steady"]["value"]):
        raise ValueError("internal check failed: the ambient study does not reproduce the review at the nominal ambient")
    # The shift of the overload row: the transient lab's own network, at the highest ambient, moves by the same amount.
    profile = lc.loss_profile(lc.peak_current(1.0), thermal_transient.T_LOSS, thermal_transient.WINDOWS)
    there = thermal_transient.junction_over_period(profile, lc.OP.f_out, t_ambient=AMBIENTS[-1])["mean"]
    here = thermal_transient.junction_over_period(profile, lc.OP.f_out)["mean"]
    if abs((there - here) - (AMBIENTS[-1] - lc.T_AMBIENT)) > 1e-9:
        raise ValueError("internal check failed: the transient network does not move with the ambient temperature")
    at_corner = corner(t_ambient_max, dc_link_tolerance)
    study = sensitivity(step)
    o = owners()
    words = {"efficient": ["loss"],
             "reliable": ["voltage_peak", "device_current", "induced_gate", "dead_time", "short_circuit", "junction_steady",
                          "junction_overload", "capacitor_current"],
             "feed 10 kW into 400 V from 800 V": ["modulation_index"],
             "compact": []}
    if sorted(key for keys in words.values() for key in keys) != sorted(r["id"] for r in table):
        raise ValueError("internal check failed: a row belongs to no word of the application statement, or to two")
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"highest_ambient_temperature": q(t_ambient_max, "degC"), "dc_link_tolerance": q(dc_link_tolerance, "1"),
                   "required_efficiency": q(efficiency_min, "1"), "capacitor_current_rating": q(capacitor_rating, "A"),
                   "sensitivity_step": q(step, "1")},
        "design": {"power": o["budget"]["budget"]["output_power"], "dc_link_voltage": q(dev.V_DC, "V"),
                   "line_to_line_voltage_rms": q(lc.OP.v_ll_rms, "V"), "switching_frequency": q(lc.F_SW, "Hz"),
                   "ambient_temperature": q(lc.T_AMBIENT, "degC"), "blocking_voltage": q(dev.MOSFET.v_rated, "V"),
                   "junction_design_limit": q(lc.T_J_DESIGN, "degC"),
                   "modulation_index_limit_with_third_harmonic_injection": q(core.LINEAR_LIMIT["thi"], "1")},
        "application": {"statement": APPLICATION, "rows_of_each_word": words,
                        "note": "A word without a row is not yet a requirement: 'compact' needs a volume and a way to measure it."},
        "review": {"rows": table, **review,
                   "note": "Sorted by margin as a share of the limit, the tightest first. A temperature is counted from the ambient."},
        "efficiency_condition": efficiency_condition(efficiency_min),
        "ambient": steps,
        "corner": at_corner,
        "sensitivity": study,
        "findings": findings(table, at_corner, study),
        "not_reviewed": NOT_REVIEWED,
        "aipe": {"executed": False,
                 "skipped": "No AIPE tool reviews this inverter: AIPE Workflows keeps such a record for its 10 kW dual active bridge only, "
                            "so there is nothing to compare this table with."},
        "assumed": ASSUMED,
        "assumptions": [lc.DEVICE_NOTE, lc.COOLING_NOTE,
                        "Every design value is the result of the lab that owns it; this lab adds limits, margins and verdicts.",
                        "A temperature is compared with its limit as a rise above ambient.",
                        "The overload row is moved to another ambient by the difference of the ambients: the transient lab takes its loss at 150 degC."],
        "limitations": ["A review of calculated values, not a measurement: no row rests on hardware. A design review does not replace testing.",
                        "The corner moves three rows only: the loss labs are computed at 800 V and do not take a device tolerance or an ambient.",
                        "Not compliance guidance: no limit here is taken from a standard."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--t-ambient-max", type=float, default=T_AMBIENT_MAX, help="highest ambient temperature in degC (default: %(default)s)")
    parser.add_argument("--dc-link-tolerance", type=float, default=DC_LINK_TOLERANCE, help="tolerance of the DC-link voltage as a share (default: %(default)s)")
    parser.add_argument("--efficiency-min", type=float, default=EFFICIENCY_MIN, help="required efficiency at rated power as a share (default: %(default)s)")
    parser.add_argument("--capacitor-current-rating", type=float, default=CAPACITOR_RATING, help="RMS current rating of the DC-link capacitor in A (default: %(default)s)")
    parser.add_argument("--step", type=float, default=STEP, help="relative change of each input in the sensitivity study (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.t_ambient_max, args.dc_link_tolerance, args.efficiency_min, args.capacitor_current_rating, args.step)


if __name__ == "__main__":
    core.run_cli(main)
