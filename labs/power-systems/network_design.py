"""The course network: the one small network that every lesson of Power Systems computes with.

Purpose
-------
The lessons of Power Systems share one network, as the lessons of Power Electronics share one inverter. This module
holds every number of it once, so that no two lessons can disagree: a lab of a lesson imports the network from here and
never restates it. It is a library with a table: `python labs/power-systems/network_design.py` prints the design,
`--json` prints it as data. The same table stands in docs/course-plans/power-systems.md, and a test holds the two equal.

The network (single-line, all of it assumed and describing no real site)
------------------------------------------------------------------------
    grid, 11 kV ── bus 1 ──[ T1 ]── bus 2 ──── cable A, 400 m ──── bus 3   load, 40 kW at power factor 0.9 lagging
                  (slack)  Dyn11    400 V  ─── cable B, 200 m ──── bus 4   converter: the 10 kW inverter of the course
                                    busbar
                                      └── G: synchronous generator set, 60 kVA (standby; off in the base case)

    bus 1   the 11 kV busbar; the grid behind it is a source behind a reactance (fault level 20 MVA)
    T1      100 kVA, 11 kV / 400 V, Dyn11, 4 % impedance, taps on the high-voltage side
    bus 2   the 400 V busbar of the substation
    bus 3   the load, at the end of cable A
    bus 4   the converter-interfaced source: the three-phase inverter of the course (labs/power-electronics/inverter_core.py),
            behind which the plant of Renewable Energy stands (labs/renewable-energy/plant_design.py)

One per-unit base: 100 kVA; 11 kV on the high-voltage side, 400 V on the low-voltage side. In a power flow bus 1 is the
slack bus at 1.0 pu; the reactance of the grid behind it is used in fault studies only.

Two cases and one variant
-------------------------
    base case        the generator set is off; the converter injects 10 kW at unity power factor
    generator on     G delivers 30 kW at bus 2 and holds its voltage at 1.0 pu (a bus that holds P and V)
    island           the breaker at bus 1 is open; G forms the island, alone or beside the converter
    weak connection  the converter alone behind a pure reactance, sized for a short-circuit ratio from 20 down to 1.5 on
                     the converter's own rating. At bus 4 the ratio is about 123: the converter is small against this
                     network, so the lessons on the converter in the grid compute with this variant as well.

What is assumed
---------------
Every parameter is representative and assumed. None is a manufacturer's value, none is taken from a standard, and the
voltage band, the relay law, the fault-current limit of the converter and its behaviour in a voltage dip are no
standard's and no grid code's numbers.
Nothing here is a measurement.

Conventions
-----------
SI units. Voltages are line-to-line RMS, powers are three-phase, impedances are per phase (star equivalent).
Per-unit impedances are r + jx on the common base. A load draws P + jQ; a source injects it.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "power-electronics"))
import inverter_core  # noqa: E402  (the inverter of the course: the converter at bus 4)

MODEL = "aipe-academy-course-network-1"
FREQUENCY = 50.0                 # Hz

# ----------------------------------------------------------------------------- the per-unit base
S_BASE = 100e3                   # VA, three-phase
V_BASE_HV = 11e3                 # V, line-to-line, at bus 1
V_BASE_LV = 400.0                # V, line-to-line, at buses 2, 3 and 4

# ----------------------------------------------------------------------------- the grid behind bus 1
GRID_FAULT_LEVEL = 20e6          # VA, three-phase short-circuit power at bus 1; the grid is a source behind a reactance

# ----------------------------------------------------------------------------- transformer T1, bus 1 to bus 2
T1_RATING = 100e3                # VA
T1_VECTOR_GROUP = "Dyn11"        # delta on 11 kV, star with earthed star point on 400 V, low voltage leads by 30 degrees
T1_IMPEDANCE = 0.04              # per unit on its rating: the short-circuit impedance
T1_RESISTANCE = 0.01             # per unit on its rating: the load loss at rated current is 1 % of the rating
T1_NO_LOAD_LOSS = 200.0          # W
T1_NO_LOAD_CURRENT = 0.015       # per unit of rated current
T1_TAP_STEP = 0.025              # per unit of the high-voltage turns per tap
T1_TAPS = (-2, -1, 0, 1, 2)      # off-load taps on the high-voltage winding; 0 is the nominal ratio

# ----------------------------------------------------------------------------- the 400 V cable (both feeders)
CABLE_R_PER_KM = 0.32            # Ohm/km per phase, positive sequence
CABLE_X_PER_KM = 0.08            # Ohm/km per phase, positive sequence
CABLE_C_PER_KM = 0.30e-6         # F/km per phase to neutral
CABLE_ZERO_SEQUENCE_RATIO = 4.0  # zero-sequence impedance / positive-sequence impedance
CABLE_AMPACITY = 200.0           # A
CABLE_A_LENGTH = 400.0           # m, bus 2 to bus 3
CABLE_B_LENGTH = 200.0           # m, bus 2 to bus 4

# ----------------------------------------------------------------------------- the load at bus 3
LOAD_POWER = 40e3                # W
LOAD_POWER_FACTOR = 0.9          # lagging; a constant-power load

# ----------------------------------------------------------------------------- the converter at bus 4
INVERTER = inverter_core.OperatingPoint()       # 800 V DC link, 400 V, 50 Hz, 10 kW at power factor 0.9
CONVERTER_POWER = INVERTER.power                # W, injected at unity power factor in the base case
CONVERTER_CURRENT_LIMIT = 1.2    # per unit of its rated current: what it can feed into a fault
PLL_BANDWIDTH = 20.0             # Hz, of the phase-locked loop of the converter: the natural frequency of its second-order loop
PLL_DAMPING = 0.707              # damping ratio of that loop
DIP_THRESHOLD = 0.9              # per unit: below this voltage the converter gives reactive current
DIP_GAIN = 2.0                   # per unit of reactive current for each per unit of voltage below nominal
VOLT_VAR_DEADBAND = 0.02         # per unit either side of nominal without reactive power
VOLT_VAR_FULL = 0.05             # per unit of deviation at which the converter gives all the reactive power it has
VIRTUAL_INERTIA = 2.0            # s on its rating, when the converter forms a grid
WEAK_GRID_RATIOS = (20.0, 10.0, 5.0, 3.0, 2.0, 1.5)   # short-circuit ratios of the weak connection

# ----------------------------------------------------------------------------- generator set G at bus 2
G_RATING = 60e3                  # VA
G_POWER_FACTOR = 0.8             # rated, lagging: 48 kW
G_XD = 1.8                       # per unit on its rating: synchronous reactance (round rotor)
G_XD_TRANSIENT = 0.25            # per unit on its rating
G_XD_SUBTRANSIENT = 0.15         # per unit on its rating
G_INERTIA_CONSTANT = 1.0         # s on its rating: kinetic energy at rated speed / rated apparent power
G_DROOP = 0.04                   # per unit of frequency for rated power
G_GOVERNOR_LAG = 0.5             # s, first-order lag between the frequency and the power of the prime mover
G_VOLTAGE = 1.0                  # per unit: the voltage G holds at its terminals, bus 2
G_DISPATCH = 30e3                # W that G delivers in the case "generator on", holding bus 2 at G_VOLTAGE
ISLAND_LOAD = 30e3               # W that G carries alone on the island before a load step
ISLAND_STEP = 10e3               # W, the load step on the island
CONVERTER_DROOP = 0.04           # the same droop for the converter when it forms the grid of the island
CONVERTER_ISLAND_LOAD = 5e3      # W that the converter carries when it forms an island alone, before a load step
CONVERTER_ISLAND_STEP = 3e3      # W, the load step on that island

# ----------------------------------------------------------------------------- limits the lessons judge by
VOLTAGE_BAND = 0.05              # per unit either side of nominal: the planning band of this network
RELAY_LAW = "t = TMS * A / (M ** B - 1), M = current / pick-up current"
RELAY_A = 10.0                   # s
RELAY_B = 1.0
GRADING_MARGIN = 0.3             # s between two relays in series
FEEDER_PICKUP = 100.0            # A, pick-up current of the relay of cable A at bus 2
INCOMER_PICKUP = 180.0           # A, pick-up current of the relay of the incomer of bus 2
FEEDER_OPERATING_TIME = 0.3      # s, the time the relay of cable A is set to for a three-phase fault at bus 3

# ----------------------------------------------------------------------------- the DC variant of feeder B
DC_VOLTAGE = INVERTER.v_dc       # V between the two poles: the DC link of the inverter
DC_DROOP = 0.05                  # per unit of the DC voltage for rated current, for two sources sharing a DC bus
DC_SOURCE_POWER = CONVERTER_POWER                      # W, rating of each of the two sources: its rated current follows
DC_SOURCE_LENGTHS = (CABLE_B_LENGTH, CABLE_A_LENGTH)   # m of cable between each of the two sources and the DC bus
DC_CABLE_R_PER_KM = CABLE_R_PER_KM                     # Ohm/km of one conductor: the same cable carrying DC
DC_CONDUCTORS = 2                # conductors in the loop, one for each pole

ASSUMED = [
    "Every parameter is representative and assumed; none is a manufacturer's value and none describes a real site.",
    "The voltage band of 5 %, the relay law with its constants, pick-up currents and the time setting of the feeder "
    "relay, the converter's fault current of 1.2 times rated current, its reactive current in a voltage dip and the "
    "bandwidth and damping of its PLL are assumed; they are no standard's and no grid code's numbers.",
    "The grid behind bus 1 is a source behind a pure reactance; zero-sequence impedance equals positive-sequence "
    "impedance in T1 and is four times it in the cable.",
]
BUSES = {1: "11 kV busbar (slack)", 2: "400 V busbar", 3: "load", 4: "converter"}


def q(value: float, unit: str) -> dict:
    return {"value": value, "unit": unit}


# ----------------------------------------------------------------------------- base quantities
def z_base(v_base: float) -> float:
    """Base impedance in Ohm at a voltage level."""
    return v_base ** 2 / S_BASE


def i_base(v_base: float) -> float:
    """Base current in A at a voltage level."""
    return S_BASE / (math.sqrt(3.0) * v_base)


# ----------------------------------------------------------------------------- the elements in per unit
def grid_impedance() -> complex:
    return complex(0.0, S_BASE / GRID_FAULT_LEVEL)


def transformer_impedance() -> complex:
    scale = S_BASE / T1_RATING
    return complex(T1_RESISTANCE, math.sqrt(T1_IMPEDANCE ** 2 - T1_RESISTANCE ** 2)) * scale


def cable_ohms(length_m: float) -> complex:
    return complex(CABLE_R_PER_KM, CABLE_X_PER_KM) * length_m / 1000.0


def cable_impedance(length_m: float) -> complex:
    return cable_ohms(length_m) / z_base(V_BASE_LV)


def cable_charging(length_m: float) -> float:
    """Reactive power in var that the cable capacitance produces at nominal voltage (three-phase)."""
    return 2.0 * math.pi * FREQUENCY * CABLE_C_PER_KM * length_m / 1000.0 * V_BASE_LV ** 2


def load() -> complex:
    """P + jQ of the load in per unit (drawn from bus 3)."""
    reactive = LOAD_POWER * math.tan(math.acos(LOAD_POWER_FACTOR))
    return complex(LOAD_POWER, reactive) / S_BASE


def converter_rating() -> float:
    """Apparent power of the converter in VA: 10 kW at the power factor of the inverter lessons."""
    return INVERTER.power / INVERTER.power_factor


def converter_rated_current() -> float:
    return converter_rating() / (math.sqrt(3.0) * INVERTER.v_ll_rms)


def converter_base_impedance() -> float:
    """Base impedance in Ohm on the converter's own rating at 400 V."""
    return INVERTER.v_ll_rms ** 2 / converter_rating()


def weak_grid_reactance(ratio: float) -> float:
    """Reactance in Ohm per phase of the weak connection for a short-circuit ratio on the converter's rating."""
    return converter_base_impedance() / ratio


def dip_reactive_current(voltage: float) -> float:
    """Reactive current in per unit of rated current that the converter gives at a voltage in per unit (assumed)."""
    if voltage >= DIP_THRESHOLD:
        return 0.0
    return min(CONVERTER_CURRENT_LIMIT, DIP_GAIN * (1.0 - voltage))


def dc_cable_resistance(length_m: float) -> float:
    """Resistance in Ohm of the loop of a DC cable of a given length: both conductors."""
    return DC_CONDUCTORS * DC_CABLE_R_PER_KM * length_m / 1000.0


def dc_source_current() -> float:
    """Rated current in A of one source on the DC bus."""
    return DC_SOURCE_POWER / DC_VOLTAGE


def generator_reactance(own: float) -> float:
    """A reactance of G given on its own rating, on the common base."""
    return own * S_BASE / G_RATING


def branches() -> dict[tuple[int, int], complex]:
    """Series impedance of every branch in per unit, by the two buses it joins."""
    return {(1, 2): transformer_impedance(), (2, 3): cable_impedance(CABLE_A_LENGTH), (2, 4): cable_impedance(CABLE_B_LENGTH)}


def thevenin(bus: int) -> complex:
    """Impedance in per unit from the grid source to a bus, the generator set off: what a three-phase fault there sees."""
    path = {1: (), 2: ((1, 2),), 3: ((1, 2), (2, 3)), 4: ((1, 2), (2, 4))}[bus]
    return grid_impedance() + sum(branches()[branch] for branch in path)


def fault_level(bus: int) -> float:
    """Three-phase short-circuit power in VA at a bus, fed by the grid alone at nominal voltage."""
    return S_BASE / abs(thevenin(bus))


def fault_current(bus: int) -> float:
    """Three-phase fault current in A at a bus, fed by the grid alone at nominal voltage."""
    return i_base(V_BASE_HV if bus == 1 else V_BASE_LV) / abs(thevenin(bus))


def short_circuit_ratio(bus: int = 4) -> float:
    """Fault level at the bus over the rating of the converter."""
    return fault_level(bus) / converter_rating()


# ----------------------------------------------------------------------------- the design as data and as a table
def design() -> dict:
    zt, za, zb, zg = transformer_impedance(), cable_impedance(CABLE_A_LENGTH), cable_impedance(CABLE_B_LENGTH), grid_impedance()
    demand = load()
    return {
        "model": MODEL,
        "validation_status": "assumed design data; not a measurement",
        "base": {
            "frequency": q(FREQUENCY, "Hz"), "apparent_power": q(S_BASE, "VA"),
            "voltage_hv": q(V_BASE_HV, "V"), "voltage_lv": q(V_BASE_LV, "V"),
            "impedance_hv": q(z_base(V_BASE_HV), "Ohm"), "impedance_lv": q(z_base(V_BASE_LV), "Ohm"),
            "current_hv": q(i_base(V_BASE_HV), "A"), "current_lv": q(i_base(V_BASE_LV), "A"),
        },
        "grid": {"fault_level": q(GRID_FAULT_LEVEL, "VA"), "x": q(zg.imag, "pu")},
        "transformer": {
            "rating": q(T1_RATING, "VA"), "vector_group": T1_VECTOR_GROUP, "impedance": q(T1_IMPEDANCE, "pu"),
            "r": q(zt.real, "pu"), "x": q(zt.imag, "pu"), "no_load_loss": q(T1_NO_LOAD_LOSS, "W"),
            "load_loss": q(T1_RESISTANCE * T1_RATING, "W"), "no_load_current": q(T1_NO_LOAD_CURRENT, "pu"),
            "tap_step": q(T1_TAP_STEP, "pu"), "taps": list(T1_TAPS),
        },
        "cable": {
            "r_per_km": q(CABLE_R_PER_KM, "Ohm/km"), "x_per_km": q(CABLE_X_PER_KM, "Ohm/km"),
            "c_per_km": q(CABLE_C_PER_KM, "F/km"), "zero_sequence_ratio": q(CABLE_ZERO_SEQUENCE_RATIO, "1"),
            "ampacity": q(CABLE_AMPACITY, "A"),
            "a": {"length": q(CABLE_A_LENGTH, "m"), "r_ohm": q(cable_ohms(CABLE_A_LENGTH).real, "Ohm"),
                  "x_ohm": q(cable_ohms(CABLE_A_LENGTH).imag, "Ohm"), "r": q(za.real, "pu"), "x": q(za.imag, "pu"),
                  "charging": q(cable_charging(CABLE_A_LENGTH), "var")},
            "b": {"length": q(CABLE_B_LENGTH, "m"), "r_ohm": q(cable_ohms(CABLE_B_LENGTH).real, "Ohm"),
                  "x_ohm": q(cable_ohms(CABLE_B_LENGTH).imag, "Ohm"), "r": q(zb.real, "pu"), "x": q(zb.imag, "pu"),
                  "charging": q(cable_charging(CABLE_B_LENGTH), "var")},
        },
        "load": {"bus": 3, "power": q(LOAD_POWER, "W"), "power_factor": q(LOAD_POWER_FACTOR, "1"),
                 "reactive_power": q(demand.imag * S_BASE, "var"), "p": q(demand.real, "pu"), "q": q(demand.imag, "pu"),
                 "current": q(abs(demand) * i_base(V_BASE_LV), "A")},
        "converter": {"bus": 4, "power": q(CONVERTER_POWER, "W"), "rating": q(converter_rating(), "VA"),
                      "rated_current": q(converter_rated_current(), "A"), "p": q(CONVERTER_POWER / S_BASE, "pu"),
                      "current_limit": q(CONVERTER_CURRENT_LIMIT, "pu"),
                      "fault_current": q(CONVERTER_CURRENT_LIMIT * converter_rated_current(), "A"),
                      "dc_link_voltage": q(INVERTER.v_dc, "V"), "droop": q(CONVERTER_DROOP, "pu"),
                      "pll_bandwidth": q(PLL_BANDWIDTH, "Hz"), "pll_damping": q(PLL_DAMPING, "1"), "dip_threshold": q(DIP_THRESHOLD, "pu"), "dip_gain": q(DIP_GAIN, "pu/pu"),
                      "volt_var_deadband": q(VOLT_VAR_DEADBAND, "pu"), "volt_var_full": q(VOLT_VAR_FULL, "pu"),
                      "virtual_inertia": q(VIRTUAL_INERTIA, "s"), "island_load": q(CONVERTER_ISLAND_LOAD, "W"), "island_step": q(CONVERTER_ISLAND_STEP, "W"),
                      "base_impedance": q(converter_base_impedance(), "Ohm")},
        "weak_connection": [{"short_circuit_ratio": q(ratio, "1"), "reactance": q(weak_grid_reactance(ratio), "Ohm"),
                             "inductance": q(weak_grid_reactance(ratio) / (2.0 * math.pi * FREQUENCY), "H")} for ratio in WEAK_GRID_RATIOS],
        "generator": {"bus": 2, "rating": q(G_RATING, "VA"), "power_factor": q(G_POWER_FACTOR, "1"),
                      "rated_power": q(G_RATING * G_POWER_FACTOR, "W"),
                      "xd": q(G_XD, "pu"), "xd_transient": q(G_XD_TRANSIENT, "pu"), "xd_subtransient": q(G_XD_SUBTRANSIENT, "pu"),
                      "xd_common_base": q(generator_reactance(G_XD), "pu"),
                      "xd_transient_common_base": q(generator_reactance(G_XD_TRANSIENT), "pu"),
                      "xd_subtransient_common_base": q(generator_reactance(G_XD_SUBTRANSIENT), "pu"),
                      "inertia_constant": q(G_INERTIA_CONSTANT, "s"), "droop": q(G_DROOP, "pu"), "governor_lag": q(G_GOVERNOR_LAG, "s"),
                      "voltage": q(G_VOLTAGE, "pu"), "dispatch": q(G_DISPATCH, "W"), "island_load": q(ISLAND_LOAD, "W"), "island_step": q(ISLAND_STEP, "W")},
        "faults": {str(bus): {"thevenin_r": q(thevenin(bus).real, "pu"), "thevenin_x": q(thevenin(bus).imag, "pu"),
                              "fault_level": q(fault_level(bus), "VA"), "fault_current": q(fault_current(bus), "A")}
                   for bus in BUSES},
        "short_circuit_ratio_at_converter": q(short_circuit_ratio(), "1"),
        "limits": {"voltage_band": q(VOLTAGE_BAND, "pu"), "relay_law": RELAY_LAW, "relay_a": q(RELAY_A, "s"),
                   "relay_b": q(RELAY_B, "1"), "grading_margin": q(GRADING_MARGIN, "s"),
                   "feeder_pickup": q(FEEDER_PICKUP, "A"), "incomer_pickup": q(INCOMER_PICKUP, "A"),
                   "feeder_operating_time": q(FEEDER_OPERATING_TIME, "s")},
        "dc_variant": {"voltage": q(DC_VOLTAGE, "V"), "droop": q(DC_DROOP, "pu"), "source_power": q(DC_SOURCE_POWER, "W"),
                       "source_current": q(dc_source_current(), "A"), "conductors": q(DC_CONDUCTORS, "1"),
                       "r_per_km": q(DC_CABLE_R_PER_KM, "Ohm/km"),
                       "sources": [{"length": q(length, "m"), "loop_resistance": q(dc_cable_resistance(length), "Ohm")} for length in DC_SOURCE_LENGTHS]},
        "assumed": ASSUMED,
    }


def table() -> list[str]:
    """The design as the lines of a table; docs/course-plans/power-systems.md holds the same lines."""
    zt, za, zb, zg = transformer_impedance(), cable_impedance(CABLE_A_LENGTH), cable_impedance(CABLE_B_LENGTH), grid_impedance()
    demand = load()

    def pu(z: complex) -> str:
        return f"{z.real:.4f} + j{z.imag:.4f} pu"

    rows = [
        ("Base", f"{S_BASE / 1e3:.0f} kVA; {V_BASE_HV / 1e3:.0f} kV and {V_BASE_LV:.0f} V; {FREQUENCY:.0f} Hz"),
        ("Base impedance", f"{z_base(V_BASE_HV):.0f} Ohm at 11 kV, {z_base(V_BASE_LV):.2f} Ohm at 400 V"),
        ("Base current", f"{i_base(V_BASE_HV):.3f} A at 11 kV, {i_base(V_BASE_LV):.2f} A at 400 V"),
        ("Grid behind bus 1", f"fault level {GRID_FAULT_LEVEL / 1e6:.0f} MVA, reactance {zg.imag:.4f} pu"),
        ("Transformer T1", f"{T1_RATING / 1e3:.0f} kVA, 11 kV / 400 V, {T1_VECTOR_GROUP}, {T1_IMPEDANCE * 100:.0f} % impedance: {pu(zt)}"),
        ("T1 losses", f"{T1_NO_LOAD_LOSS:.0f} W no load, {T1_RESISTANCE * T1_RATING:.0f} W at rated current; no-load current {T1_NO_LOAD_CURRENT * 100:.1f} %"),
        ("T1 taps", f"{len(T1_TAPS)} positions of {T1_TAP_STEP * 100:.1f} % on the 11 kV winding"),
        ("Cable", f"{CABLE_R_PER_KM:.2f} + j{CABLE_X_PER_KM:.2f} Ohm/km, {CABLE_C_PER_KM * 1e6:.2f} uF/km, {CABLE_AMPACITY:.0f} A; "
                  f"zero sequence {CABLE_ZERO_SEQUENCE_RATIO:.0f} times positive sequence"),
        ("Cable A, bus 2 to 3", f"{CABLE_A_LENGTH:.0f} m: {cable_ohms(CABLE_A_LENGTH).real:.3f} + j{cable_ohms(CABLE_A_LENGTH).imag:.3f} Ohm = {pu(za)}"),
        ("Cable B, bus 2 to 4", f"{CABLE_B_LENGTH:.0f} m: {cable_ohms(CABLE_B_LENGTH).real:.3f} + j{cable_ohms(CABLE_B_LENGTH).imag:.3f} Ohm = {pu(zb)}"),
        ("Load at bus 3", f"{LOAD_POWER / 1e3:.0f} kW at power factor {LOAD_POWER_FACTOR:.1f} lagging: {demand.real:.3f} + j{demand.imag:.4f} pu, "
                          f"{abs(demand) * i_base(V_BASE_LV):.1f} A"),
        ("Converter at bus 4", f"{CONVERTER_POWER / 1e3:.0f} kW ({CONVERTER_POWER / S_BASE:.1f} pu), rating {converter_rating() / 1e3:.2f} kVA, "
                               f"{converter_rated_current():.2f} A; into a fault {CONVERTER_CURRENT_LIMIT:.1f} times that: "
                               f"{CONVERTER_CURRENT_LIMIT * converter_rated_current():.1f} A"),
        ("Generator set G at bus 2", f"{G_RATING / 1e3:.0f} kVA, {G_RATING * G_POWER_FACTOR / 1e3:.0f} kW; x_d {G_XD:.2f}, x_d' {G_XD_TRANSIENT:.2f}, "
                                     f"x_d'' {G_XD_SUBTRANSIENT:.2f} pu on its rating"),
        ("G on the common base", f"x_d {generator_reactance(G_XD):.3f}, x_d' {generator_reactance(G_XD_TRANSIENT):.4f}, "
                                 f"x_d'' {generator_reactance(G_XD_SUBTRANSIENT):.3f} pu"),
        ("G dynamics", f"inertia constant {G_INERTIA_CONSTANT:.1f} s on its rating; droop {G_DROOP * 100:.0f} %, governor lag {G_GOVERNOR_LAG:.1f} s; "
                       f"converter droop {CONVERTER_DROOP * 100:.0f} %, virtual inertia {VIRTUAL_INERTIA:.0f} s"),
        ("Case: generator on", f"G delivers {G_DISPATCH / 1e3:.0f} kW and holds bus 2 at {G_VOLTAGE:.1f} pu"),
        ("Case: island", f"G carries {ISLAND_LOAD / 1e3:.0f} kW alone; load step {ISLAND_STEP / 1e3:.0f} kW"),
        ("Case: converter alone", f"the converter forms an island with {CONVERTER_ISLAND_LOAD / 1e3:.0f} kW of load; load step {CONVERTER_ISLAND_STEP / 1e3:.0f} kW"),
        ("Converter in a dip", f"below {DIP_THRESHOLD:.1f} pu: {DIP_GAIN:.0f} pu of reactive current per pu of missing voltage, within {CONVERTER_CURRENT_LIMIT:.1f} pu in all"),
        ("Converter, voltage support", f"no reactive power within {VOLT_VAR_DEADBAND * 100:.0f} % of nominal, all of it at {VOLT_VAR_FULL * 100:.0f} %"),
        ("Converter, PLL", f"second-order loop, natural frequency {PLL_BANDWIDTH:.0f} Hz (taken as its bandwidth), damping ratio {PLL_DAMPING:.3f}"),
    ]
    for bus in (2, 3, 4):
        rows.append((f"Three-phase fault at bus {bus}", f"{pu(thevenin(bus))}; {fault_level(bus) / 1e6:.3f} MVA, {fault_current(bus) / 1e3:.2f} kA from the grid"))
    rows += [
        ("Short-circuit ratio at bus 4", f"{short_circuit_ratio():.0f} for the one converter"),
        ("Weak connection", "pure reactance for a ratio of " + ", ".join(f"{ratio:g}" for ratio in WEAK_GRID_RATIOS)
                            + f": {weak_grid_reactance(WEAK_GRID_RATIOS[0]):.2f} to {weak_grid_reactance(WEAK_GRID_RATIOS[-1]):.1f} Ohm "
                              f"on the converter's base of {converter_base_impedance():.1f} Ohm"),
        ("Voltage band", f"{VOLTAGE_BAND * 100:.0f} % either side of nominal"),
        ("Relay law", f"{RELAY_LAW}; A = {RELAY_A:.0f} s, B = {RELAY_B:.0f}; grading margin {GRADING_MARGIN:.1f} s"),
        ("Relay pick-up", f"{FEEDER_PICKUP:.0f} A on cable A, {INCOMER_PICKUP:.0f} A on the incomer of bus 2; "
                          f"the relay of cable A set to {FEEDER_OPERATING_TIME:.1f} s for a three-phase fault at bus 3"),
        ("DC variant of feeder B", f"{DC_VOLTAGE:.0f} V between the poles; droop {DC_DROOP * 100:.0f} % of that at rated current"),
        ("DC variant, two sources", f"each {DC_SOURCE_POWER / 1e3:.0f} kW ({dc_source_current():.1f} A), behind "
                                    + " and ".join(f"{length:.0f} m" for length in DC_SOURCE_LENGTHS)
                                    + f" of the same cable: {DC_CONDUCTORS} conductors of {DC_CABLE_R_PER_KM:.2f} Ohm/km in the loop, "
                                    + " and ".join(f"{dc_cable_resistance(length):.3f}" for length in DC_SOURCE_LENGTHS) + " Ohm"),
    ]
    width = max(len(name) for name, _ in rows)
    return [f"{name:<{width}}  {value}" for name, value in rows]


def main() -> None:
    parser = argparse.ArgumentParser(description="The course network of Power Systems: every number of the running design.")
    parser.add_argument("--json", action="store_true", help="print the design as JSON instead of the table")
    arguments = parser.parse_args()
    print(json.dumps(design(), indent=2) if arguments.json else "\n".join(table()))


if __name__ == "__main__":
    main()
