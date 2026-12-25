"""Practice lab 1 - A bring-up plan: what should be seen at each step of the first power-up, and what stops it.

Purpose
    A prototype is powered for the first time in steps, and before each step the expected
    observation is written down as a number with a tolerance, together with the condition that
    stops the test. This lab computes those expectations for the 10 kW, 800 V inverter of the
    earlier modules, from the models of its gate drive, its losses and its cooling path:

        stage 0   unpowered checks (not computed)
        stage 1   auxiliary supply and gate drivers only, no DC-link voltage
        stage 2   an extra-low DC-link voltage from a current-limited supply, the three phase
                  inductors short-circuited at their far ends, a reduced current circulating
        stage 3   the DC-link voltage raised in steps at that current
        stage 4   the power raised in steps at the full voltage

    AIPE has no laboratory. Every value is a model result to be compared with a measurement;
    the plan prepares for the laboratory and replaces neither it nor its safety instruction.

Inputs (SI units)
    --c-link        DC-link capacitance in F (default 470e-6, assumed)
    --v-start       DC-link voltage of stage 2 in V (default 48, assumed; below 100 V)
    --test-current  current of stages 2 and 3 as a share of the rated peak phase current (default 0.25)
    --tolerance     half width of the tolerance band as a share of the expected value (default 0.2)
    --margin        current limit of the supply as a multiple of the expected current (default 1.5)
    --t-ambient     temperature of the laboratory in degC (default 25)

Assumptions
    See device_core.py and loss_core.py for the device, the gate drive, the losses and the
    cooling path; they describe no product. Assumed here: the capacitance, the starting voltage,
    the voltage and power steps, the test current, the tolerance band, the margin of the current
    limit, the auxiliary voltage, the laboratory temperature, the settling share of a temperature
    reading, and a core loss of the inductors that follows the square of the DC-link voltage.
    None of these values is taken from a standard, and none is a safety limit: the applicable
    safety rules and the rules of the laboratory decide what may be touched and how.

    In stages 2 and 3 the auxiliary supply is separate, so the DC supply delivers only the loss
    of the power stage. The switching energy at a voltage other than 800 V comes from the circuit
    model of device_core.py at the test current, and is taken as a straight line in the current
    from the energy of a purely capacitive commutation, Q_oss V, to that value.

Outputs (JSON)
    auxiliary       stage 1: gate levels, dead time, gate charge and the expected supply currents
    voltage_stages  stages 2 and 3: stored energy, modulation index, loss, expected supply current
                    with its band and the current limit, and the peak voltage across a device;
                    the overshoot of the rated current at the starting voltage, where it can be driven
    energy          the stored energy against what a device withstands in a short circuit
    overshoot       turn-off overshoot at the four currents of the power steps (and the test current),
                    at the lowest and the full voltage
    power_stages    stage 4: loss, sink, case and junction temperature, the band of the sink
                    temperature, the DC supply current and the time to wait before a reading
    plan            the stages in words: what is energised, what is observed, what stops the test
    cross_check     the two-point rule of the switching energy against the fit of the loss lessons

Validation performed by the script
    The parts of every loss add up to its total; the current limit lies above the tolerance band;
    the stored energy rises with every voltage step; the junction temperature of every power
    stage reproduces the loss it was computed with; the two-point rule of the switching energy
    agrees with the fit of the loss lessons at 800 V within 15 %.

Limits
    Model results, not measurements. Nothing else is connected across the DC link: a discharge
    resistor or a voltage divider adds its own current to the expectation. One hard-switching
    position per leg, as in the loss lessons, also at currents too small to recharge the switch
    node within the dead time. No common-source or gate-loop inductance, so the overshoot of a
    real layout differs. The temperatures hold for equal devices on one sink of uniform temperature.

Reproduce
    python labs/power-electronics/practice_bring_up.py
    python labs/power-electronics/practice_bring_up.py --v-start 24
    python labs/power-electronics/practice_bring_up.py --test-current 0.5
    python labs/power-electronics/practice_bring_up.py --c-link 1e-3
"""
from __future__ import annotations

import argparse
import math

import device_core as dev
import gate_drive_dead_time as gdt
import inverter_core as core
import loss_budget as lb
import loss_core as lc
import thermal_electro as te

MODEL = "practice-bring-up-v1"

# Assumed values of this lab; none is taken from a standard and none describes a product.
C_LINK = 470e-6                 # F, DC-link capacitance
V_START = 48.0                  # V, the extra-low DC-link voltage of stage 2
VOLTAGE_STEPS = (100.0, 200.0, 400.0, 600.0, 800.0)   # V, stage 3; the last one is the DC-link voltage of the design
POWER_STEPS = (0.25, 0.5, 0.75, 1.0)                  # shares of the rated power, stage 4
TEST_CURRENT_SHARE = 0.25       # current of stages 2 and 3 as a share of the rated peak phase current
TOLERANCE = 0.20                # half width of the tolerance band as a share of the expected value
LIMIT_MARGIN = 1.5              # current limit of a supply as a multiple of the expected current
V_AUXILIARY = 24.0              # V, auxiliary supply
T_LABORATORY = 25.0             # degC
SETTLE_SHARE = 0.05             # a temperature is read when 5 % of its step is still to come
EARLY_READING = 60.0            # s, a reading taken too early, for comparison
CORE_LOSS_EXPONENT = 2.0        # core loss of the inductors against the DC-link voltage

ASSUMED = [
    "DC-link capacitance of 470 uF.",
    "Stage 2 at 48 V; stage 3 at 100, 200, 400, 600 and 800 V; stage 4 at 25, 50, 75 and 100 % of the rated power.",
    "Stages 2 and 3 with a quarter of the rated peak phase current circulating in the short-circuited phase inductors.",
    "Tolerance band of 20 % either side of an expected value; current limit of a supply at 1.5 times the expected current.",
    "Auxiliary supply of 24 V, separate from the DC supply; laboratory at 25 degC.",
    "A temperature is read when 5 % of its step is still to come.",
    "Core loss of the inductors proportional to the square of the DC-link voltage, 10 W at 800 V.",
]


def q(value: float, unit: str) -> dict:
    return lc.q(value, unit)


def expectation(value: float, unit: str, tolerance: float, margin: float | None = None) -> dict:
    """An expected value with its tolerance band and, for a supply current, the current limit to set."""
    out = {"expected": q(value, unit), "low": q(value * (1.0 - tolerance), unit), "high": q(value * (1.0 + tolerance), unit)}
    if margin is not None:
        out["limit"] = q(value * margin, unit)
    return out


# ----------------------------------------------------------------------------- stage 1

def auxiliary(tolerance: float, margin: float) -> dict:
    """Auxiliary supply and gate drivers with no DC-link voltage."""
    device = lc.MOSFET
    swing = device.v_gs_on - device.v_gs_off
    charge_idle = dev.gate_charge(device, 0.0, 0.0)["q_g"]          # no DC-link voltage, no load current
    charge_running = dev.gate_charge()["q_g"]                       # the design point of the gate-drive lessons
    quiescent = lc.P_DRIVER_QUIESCENT / swing
    gate_current = charge_idle * lc.F_SW
    driver_power = lc.P_DRIVER_QUIESCENT + charge_idle * swing * lc.F_SW
    power = lc.P_AUXILIARY + lc.POSITIONS * driver_power
    return {
        "gate_voltage_on": q(device.v_gs_on, "V"), "gate_voltage_off": q(device.v_gs_off, "V"),
        "dead_time": q(lc.T_DEAD, "s"), "switching_frequency": q(lc.F_SW, "Hz"),
        "gate_charge_without_dc_link": q(charge_idle, "C"), "gate_charge_at_the_design_point": q(charge_running, "C"),
        "driver_quiescent_current": q(quiescent, "A"), "driver_gate_charge_current": q(gate_current, "A"),
        "driver_supply_current": expectation(quiescent + gate_current, "A", tolerance),
        "driver_supply_power": q(driver_power, "W"),
        "auxiliary_voltage": q(V_AUXILIARY, "V"), "auxiliary_power": q(power, "W"),
        "auxiliary_current": expectation(power / V_AUXILIARY, "A", tolerance, margin),
    }


# ----------------------------------------------------------------------------- stages 2 and 3

def phase_impedance(t_j: float) -> tuple[float, float]:
    """Resistance and impedance of one phase with the inductors short-circuited at their far ends, in Ohm."""
    resistance = lc.R_INDUCTOR + lc.MOSFET.r_on(t_j)       # one channel conducts in each leg at any time
    return resistance, math.hypot(resistance, lc.OP.omega * lc.OP.l_phase)


def turn_off(v_dc: float, current: float, t_j: float) -> dict:
    """Peak voltage across the device at a turn-off of the sized design, from the circuit model."""
    metrics = dev.simulate("off", lc.MOSFET, v_dc, current, dev.R_G_OFF_EXT, t_j).metrics
    return {"peak": metrics["v_ds_peak"], "overshoot": metrics["v_ds_peak"] - v_dc}


def switching_loss_of_a_position(v_dc: float, i_peak: float, t_j: float) -> dict:
    """Mean switching loss of one position at a DC-link voltage, by the two-point rule.

    E(i) = e0 + (E(I) - e0) i / I, with e0 = Q_oss V the energy of a purely capacitive commutation and E(I) the
    energy of one switching period at the peak current from the circuit model. Averaged over the half period in
    which the position's own switch commutates the sinusoidal current: f_sw (e0 / 2 + (E(I) - e0) / pi).
    """
    e0 = lc.MOSFET.q_oss(v_dc) * v_dc
    at_peak = (dev.simulate("on", lc.MOSFET, v_dc, i_peak, dev.R_G_ON_EXT, t_j).metrics["e_channel"]
               + dev.simulate("off", lc.MOSFET, v_dc, i_peak, dev.R_G_OFF_EXT, t_j).metrics["e_channel"])
    return {"e0": e0, "at_peak": at_peak, "loss": lc.F_SW * (e0 / 2.0 + (at_peak - e0) / math.pi)}


def voltage_stage(v_dc: float, i_peak: float, c_link: float, t_j: float, tolerance: float, margin: float) -> dict:
    """One DC-link voltage of stages 2 and 3: the test current circulates, the supply delivers the loss."""
    resistance, impedance = phase_impedance(t_j)
    modulation = i_peak * impedance / (v_dc / 2.0)
    switching = switching_loss_of_a_position(v_dc, i_peak, t_j)
    capacitor_rms = core.closed_form_currents(i_peak, modulation, resistance / impedance)["capacitor_rms"]
    parts = {
        "semiconductor_conduction": lc.POSITIONS * lc.conduction_loss(i_peak, t_j),
        "semiconductor_switching": lc.POSITIONS * switching["loss"],
        "semiconductor_dead_time": lc.POSITIONS * lc.dead_time_loss(i_peak, t_j),
        "inductor_winding": 3.0 * lc.R_INDUCTOR * i_peak * i_peak / 2.0,
        "inductor_core": lc.P_CORE * (v_dc / lc.V_DC) ** CORE_LOSS_EXPONENT,
        "dc_link_capacitor": lc.ESR_DC_LINK * capacitor_rms ** 2,
    }
    power = sum(parts.values())
    current = power / v_dc
    off = turn_off(v_dc, i_peak, t_j)
    limit = gdt.VOLTAGE_LIMIT_SHARE * lc.MOSFET.v_rated
    return {
        "dc_link_voltage": q(v_dc, "V"), "stored_energy": q(0.5 * c_link * v_dc * v_dc, "J"),
        "modulation_index": q(modulation, "1"), "phase_current_peak": expectation(i_peak, "A", tolerance),
        "loss_parts": {name: q(value, "W") for name, value in parts.items()}, "supply_power": q(power, "W"),
        "supply_current": expectation(current, "A", tolerance, margin),
        "power_the_supply_can_feed_into_a_fault": q(v_dc * current * margin, "W"),
        "switching_energy_at_peak_current": q(switching["at_peak"], "J"), "capacitive_switching_energy": q(switching["e0"], "J"),
        "turn_off_overshoot": q(off["overshoot"], "V"), "device_peak_voltage": q(off["peak"], "V"),
        "device_voltage_limit": q(limit, "V"), "margin_to_voltage_limit": q(limit - off["peak"], "V"),
        "within_voltage_limit": off["peak"] <= limit,
    }


# ----------------------------------------------------------------------------- stage 4

def power_stage(share: float, t_ambient: float, tolerance: float) -> dict:
    """One power step at the full DC-link voltage: loss and temperatures where loss and temperature agree."""
    point = te.solve(share, lc.R_SA, t_ambient, lc.MOSFET)
    if not point["exists"]:
        raise ValueError(f"no thermal operating point exists at {share:.2f} of the rated power")
    loss, t_j = point["loss"], point["t_j"]
    t = lc.junction_steady(loss, lc.R_SA, t_ambient)
    if abs(t["junction"] - t_j) > 1e-6:
        raise ValueError("internal check failed: the junction temperature does not reproduce the loss it was computed with")
    i_peak = lc.peak_current(share)
    budget = lb.budget(share, t_j, lc.F_SW, 1)
    power_stage_loss = budget["total"] - budget["parts"]["gate_drivers"] - budget["parts"]["control_and_auxiliary"]
    off = turn_off(lc.V_DC, i_peak, t_ambient)   # the events are computed cold, as in the gate-drive lessons
    rise = t["sink"] - t_ambient
    return {
        "share_of_rated_power": q(share, "1"), "output_power": q(budget["output"], "W"), "phase_current_peak": q(i_peak, "A"),
        "loss_per_device": q(loss, "W"), "loss_on_the_sink": q(lc.POSITIONS * loss, "W"), "loss_of_the_power_stage": q(power_stage_loss, "W"),
        "dc_supply_current": q((budget["output"] + power_stage_loss) / lc.V_DC, "A"),
        "sink_temperature": q(t["sink"], "degC"), "sink_rise": q(rise, "K"),
        "sink_temperature_low": q(t_ambient + rise * (1.0 - tolerance), "degC"),
        "sink_temperature_high": q(t_ambient + rise * (1.0 + tolerance), "degC"),
        "case_temperature": q(t["case"], "degC"), "junction_temperature": q(t_j, "degC"),
        "junction_above_sink": q(t_j - t["sink"], "K"), "margin_to_design_limit": q(lc.T_J_DESIGN - t_j, "K"),
        "within_design_limit": t_j <= lc.T_J_DESIGN,
        "turn_off_overshoot": q(off["overshoot"], "V"), "device_peak_voltage": q(off["peak"], "V"),
    }


def waiting(rows: list[dict], t_ambient: float) -> dict:
    """How long to wait after a power step before the sink temperature is read."""
    wait = -lc.TAU_SA * math.log(SETTLE_SHARE)
    early = 1.0 - math.exp(-EARLY_READING / lc.TAU_SA)
    readings, start = [], t_ambient
    for row in rows:
        final = row["sink_temperature"]["value"]
        reading = final - (final - start) * SETTLE_SHARE
        readings.append({"share_of_rated_power": row["share_of_rated_power"], "settled": q(final, "degC"), "reading": q(reading, "degC"),
                         "junction_estimate_from_the_reading": q(reading + row["junction_above_sink"]["value"], "degC"),
                         "still_to_come": q(final - reading, "K"),
                         "reading_after_one_minute": q(start + (final - start) * early, "degC")})
        start = reading
    return {
        "sink_time_constant": q(lc.TAU_SA, "s"), "case_to_sink_time_constant": q(lc.TAU_CS, "s"),
        "settle_share": q(SETTLE_SHARE, "1"), "wait_time": q(wait, "s"), "wait_time_in_time_constants": q(wait / lc.TAU_SA, "1"),
        "early_reading_time": q(EARLY_READING, "s"), "share_of_the_step_seen_at_the_early_reading": q(early, "1"),
        "whole_test": q(wait * len(rows), "s"), "readings": readings,
    }


def thermal_trace(result: dict, points_per_stage: int = 60) -> list[tuple[float, float, float]]:
    """Sink and junction temperature against time through the power steps, each held for the waiting time.

    (time in s, sink in degC, junction in degC). The sink follows each step with its one time constant; the
    junction lies above it by the settled difference of the step, which it reaches within seconds.
    """
    stages = result["power_stages"]
    wait, tau = stages["wait"]["wait_time"]["value"], stages["wait"]["sink_time_constant"]["value"]
    out, start, t0 = [], result["inputs"]["laboratory_temperature"]["value"], 0.0
    for row in stages["rows"]:
        final, above = row["sink_temperature"]["value"], row["junction_above_sink"]["value"]
        for k in range(points_per_stage + 1):
            t = wait * k / points_per_stage
            sink = final - (final - start) * math.exp(-t / tau)
            out.append((t0 + t, sink, sink + above))
        start, t0 = out[-1][1], t0 + wait
    return out


# ----------------------------------------------------------------------------- the plan in words

def plan(v_start: float) -> list[dict]:
    return [
        {"stage": 0, "energised": "nothing",
         "observe": "polarity, short circuits between the rails and at every gate, the values of fitted parts, tightened connections",
         "stop": "any finding"},
        {"stage": 1, "energised": "auxiliary supply and gate drivers; the DC supply is not connected and the DC link is discharged",
         "observe": "auxiliary current, gate voltage levels of every position, dead time and switching frequency at every leg, a fault input that blocks all gates",
         "stop": "auxiliary current at its limit, a gate level or a dead time outside its band, a gate that is not blocked by the fault input"},
        {"stage": 2, "energised": f"DC link at {v_start:.0f} V from a current-limited supply, phase inductors short-circuited at their far ends",
         "observe": "supply current, the three phase currents against the commanded modulation index, the voltage across a device at turn-off; "
                    "then the same with the rated current, where the starting voltage can drive it",
         "stop": "supply current at its limit, a phase current outside its band, a peak voltage above its expectation"},
        {"stage": 3, "energised": "DC link raised in steps to the full voltage, the same current circulating under current control",
         "observe": "supply current and the peak voltage across a device at every step",
         "stop": "supply current at its limit, a peak voltage outside its band or above the voltage limit of the device"},
        {"stage": 4, "energised": "full DC-link voltage, the load connected, the power raised in steps",
         "observe": "DC supply current, heat-sink temperature after the waiting time, the junction estimate, the peak voltage across a device",
         "stop": "a sink temperature above its band, a junction estimate above the design limit, a peak voltage above the voltage limit"},
    ]


# ----------------------------------------------------------------------------- the lab

def analyse(c_link: float = C_LINK, v_start: float = V_START, test_current: float = TEST_CURRENT_SHARE,
            tolerance: float = TOLERANCE, margin: float = LIMIT_MARGIN, t_ambient: float = T_LABORATORY) -> dict:
    c_link, v_start = lc.positive("c_link", c_link), lc.positive("v_start", v_start)
    test_current, tolerance = lc.positive("test_current", test_current), lc.positive("tolerance", tolerance)
    margin, t_ambient = lc.positive("margin", margin), lc.finite("t_ambient", t_ambient)
    if v_start >= VOLTAGE_STEPS[0]:
        raise ValueError(f"v_start must lie below the first voltage step of {VOLTAGE_STEPS[0]:.0f} V, got {v_start!r}")
    if test_current > 1.0:
        raise ValueError(f"test_current is a share of the rated peak current and must not exceed 1, got {test_current!r}")
    if tolerance >= 1.0:
        raise ValueError(f"tolerance is a share of the expected value and must lie below 1, got {tolerance!r}")
    if margin <= 1.0 + tolerance:
        raise ValueError("the current limit must lie above the tolerance band: margin must exceed 1 + tolerance")
    if not 0.0 <= t_ambient <= 50.0:
        raise ValueError(f"t_ambient must lie between 0 and 50 degC, got {t_ambient!r}")
    i_test = test_current * lc.I_RATED
    _, impedance = phase_impedance(t_ambient)
    if i_test * impedance > v_start / 2.0:
        raise ValueError(f"{v_start:.0f} V cannot drive {i_test:.2f} A through the phase inductors: raise v_start or lower test_current")

    rows = [voltage_stage(v, i_test, c_link, t_ambient, tolerance, margin) for v in (v_start, *VOLTAGE_STEPS)]
    for row in rows:
        if abs(sum(part["value"] for part in row["loss_parts"].values()) - row["supply_power"]["value"]) > 1e-9:
            raise ValueError("internal check failed: the parts of a loss do not add up to its total")
        if row["supply_current"]["limit"]["value"] <= row["supply_current"]["high"]["value"]:
            raise ValueError("internal check failed: a current limit lies inside the tolerance band")
    energies = [row["stored_energy"]["value"] for row in rows]
    if energies != sorted(energies):
        raise ValueError("internal check failed: the stored energy does not rise with the voltage")

    # The two-point rule of the switching energy against the fit of the loss lessons, at the voltage the fit holds for.
    own = switching_loss_of_a_position(lc.V_DC, i_test, t_ambient)["loss"]
    fitted = lc.switching_loss(i_test, t_ambient)
    if abs(own / fitted - 1.0) > 0.15:
        raise ValueError("internal check failed: the two-point rule of the switching energy differs from the fit of the loss lessons by more than 15 %")

    # The rated current at the starting voltage, where that voltage can drive it: the overshoot of the full current, seen early.
    if lc.I_RATED * impedance <= v_start / 2.0:
        off = turn_off(v_start, lc.I_RATED, t_ambient)
        full_current = {"modulation_index": q(lc.I_RATED * impedance / (v_start / 2.0), "1"),
                        "turn_off_overshoot": q(off["overshoot"], "V"), "device_peak_voltage": q(off["peak"], "V")}
    else:
        full_current = {"skipped": f"{v_start:.0f} V cannot drive the rated current through the phase inductors"}

    withstand = lc.MOSFET.saturation_current(lc.MOSFET.v_gs_on, dev.T_HOT) * lc.V_DC * lc.MOSFET.short_circuit_withstand
    start, full = rows[0], rows[-1]
    overshoot_rows = []
    for v_dc in (v_start, lc.V_DC):
        for share in sorted({test_current, *POWER_STEPS}):
            off = turn_off(v_dc, share * lc.I_RATED, t_ambient)
            overshoot_rows.append({"dc_link_voltage": q(v_dc, "V"), "switched_current": q(share * lc.I_RATED, "A"),
                                   "share_of_rated_current": q(share, "1"), "overshoot": q(off["overshoot"], "V"),
                                   "device_peak_voltage": q(off["peak"], "V")})

    stages = [power_stage(share, t_ambient, tolerance) for share in POWER_STEPS]
    sinks = [row["sink_temperature"]["value"] for row in stages]
    if sinks != sorted(sinks):
        raise ValueError("internal check failed: the sink temperature does not rise with the power")

    return {
        "model": MODEL, "validation_status": "analytical-example",
        "inputs": {
            "dc_link_capacitance": q(c_link, "F"), "starting_voltage": q(v_start, "V"), "test_current_share": q(test_current, "1"),
            "tolerance": q(tolerance, "1"), "current_limit_margin": q(margin, "1"), "laboratory_temperature": q(t_ambient, "degC"),
        },
        "design": {**lc.design_inputs(), "rated_power": q(lc.OP.power, "W"), "phase_inductance": q(lc.OP.l_phase, "H"),
                   "output_frequency": q(lc.OP.f_out, "Hz"), "blocking_voltage": q(lc.MOSFET.v_rated, "V"),
                   "device_voltage_limit": q(gdt.VOLTAGE_LIMIT_SHARE * lc.MOSFET.v_rated, "V"),
                   "junction_design_limit": q(lc.T_J_DESIGN, "degC")},
        "plan": plan(v_start),
        "auxiliary": auxiliary(tolerance, margin),
        "voltage_stages": {"test_current_peak": q(i_test, "A"), "test_current_rms": q(i_test / math.sqrt(2.0), "A"),
                           "junction_temperature_of_the_loss": q(t_ambient, "degC"), "rows": rows,
                           "rated_current_at_the_starting_voltage": full_current},
        "reference": {"ambient_temperature_of_the_design_lessons": q(lc.T_AMBIENT, "degC"),
                      "short_circuit_withstand_time": q(lc.MOSFET.short_circuit_withstand, "s")},
        "energy": {
            "at_the_starting_voltage": start["stored_energy"], "at_the_full_voltage": full["stored_energy"],
            "ratio": q(full["stored_energy"]["value"] / start["stored_energy"]["value"], "1"),
            "short_circuit_energy_a_device_withstands": q(withstand, "J"),
            "full_voltage_over_withstand": q(full["stored_energy"]["value"] / withstand, "1"),
            "voltage_at_which_the_capacitor_stores_it": q(math.sqrt(2.0 * withstand / c_link), "V"),
            "fault_power_at_the_starting_voltage": start["power_the_supply_can_feed_into_a_fault"],
        },
        "overshoot": {"rows": overshoot_rows, "loop_inductance": q(dev.L_LOOP, "H")},
        "power_stages": {"rows": stages, "wait": waiting(stages, t_ambient)},
        "cross_check": {
            "switching_loss_of_a_position_two_point_rule": q(own, "W"), "switching_loss_of_a_position_fit_of_the_loss_lessons": q(fitted, "W"),
            "difference": q(own / fitted - 1.0, "1"),
            "aipe_tools": {"executed": False, "skipped": "no AIPE tool computes the expectations of a bring-up plan; there is nothing to compare with"},
            "measurement": {"executed": False, "skipped": "AIPE has no laboratory; no value here has been measured"},
        },
        "assumptions": [lc.DEVICE_NOTE, lc.COOLING_NOTE, *ASSUMED,
                        "No value is taken from a standard, and none is a safety limit: the applicable safety rules and the rules of the laboratory decide."],
        "limitations": ["Nothing else is connected across the DC link; a discharge resistor or a divider adds its own current.",
                        "One hard-switching position per leg also at small currents; no common-source or gate-loop inductance.",
                        "Model results, not measurements. The plan prepares for the laboratory and replaces neither it nor its safety instruction."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--c-link", type=float, default=C_LINK, help="DC-link capacitance in F (default: %(default)s)")
    parser.add_argument("--v-start", type=float, default=V_START, help="DC-link voltage of stage 2 in V (default: %(default)s)")
    parser.add_argument("--test-current", type=float, default=TEST_CURRENT_SHARE, help="current of stages 2 and 3 as a share of the rated peak current (default: %(default)s)")
    parser.add_argument("--tolerance", type=float, default=TOLERANCE, help="half width of the tolerance band as a share (default: %(default)s)")
    parser.add_argument("--margin", type=float, default=LIMIT_MARGIN, help="current limit as a multiple of the expected current (default: %(default)s)")
    parser.add_argument("--t-ambient", type=float, default=T_LABORATORY, help="laboratory temperature in degC (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.c_link, args.v_start, args.test_current, args.tolerance, args.margin, args.t_ambient)


if __name__ == "__main__":
    lc.run_cli(main)
