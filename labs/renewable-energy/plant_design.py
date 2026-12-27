"""The course plant: the photovoltaic array, the battery and the small wind turbine that every lesson of Renewable
Energy computes with, around the inverter of the course.

Purpose
-------
The lessons of Renewable Energy share one plant. This module holds every number of it once, so that no two lessons can
disagree: a lab of a lesson imports the plant from here and never restates it. It is a library with a table:
`python labs/renewable-energy/plant_design.py` prints the design, `--json` prints it as data. The same table stands in
docs/course-plans/renewable-energy.md, and a test holds the two equal.

The plant (all of it assumed and describing no product and no site)
-------------------------------------------------------------------
    PV array      2 strings of 18 modules; the module is the synthetic 60-cell module of labs/renewable-energy/pv_model.py
    PV converter  a boost converter from the array to the DC bus; it tracks the maximum power point
    battery       128 cells in series, 50 Ah, on the DC bus through a bidirectional converter
    wind turbine  4.6 m rotor, 5 kW, a permanent-magnet generator with an active rectifier on the DC bus (a three-phase
                  bridge like the inverter's, which sets the torque of the generator and so the speed of the rotor)
    DC bus        800 V: the DC link of the three-phase inverter of the course (labs/power-electronics/inverter_core.py)
    inverter      10 kW to the 400 V network; it stands at bus 4 of the course network (labs/power-systems/network_design.py)
    site load     a daily profile on the AC side of the inverter

The day (synthetic)
-------------------
Irradiance, ambient temperature, wind speed, load and tariff over one day are formulas of the hour, written here. They
are synthetic: no measured series and no data set stand behind them, and they describe no place and no date. The day
is one of many alike: the battery ends it at the state of charge it began with.

What is assumed
---------------
Every parameter is representative and assumed. None is a manufacturer's value, none is taken from a standard, and the
cell voltages and the power-coefficient curve are shapes typical of their kind with assumed numbers.
Nothing here is a measurement.

Conventions
-----------
SI units, hours for the time of day. Power is positive from a source to the DC bus; the battery power is positive when
it discharges. State of charge is a share of the capacity between 0 and 1.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "power-systems"))
import inverter_core  # noqa: E402  (the inverter of the course)
import network_design  # noqa: E402  (the network the plant feeds: bus 4, cable B)
import pv_model  # noqa: E402  (the PV module of the existing lesson)

MODEL = "aipe-academy-course-plant-1"

# ----------------------------------------------------------------------------- the inverter and the DC bus
INVERTER = inverter_core.OperatingPoint()   # 800 V DC link, 400 V, 50 Hz, 10 kW
DC_BUS = INVERTER.v_dc                       # V
INVERTER_EFFICIENCY = 0.988                  # at rated power: the requirement of the design review of the course
DC_LINK_CAPACITANCE = 1.0e-3                 # F, the capacitor of the DC bus that the voltage loop of the inverter holds
DC_LINK_LOOP_CROSSOVER = INVERTER.f_sw / 200.0   # Hz, crossover of that voltage loop: one decade below the current loop

# ----------------------------------------------------------------------------- the PV array
PV_MODULE = pv_model.default_parameters()    # 60 cells, 9.0 A, 37.5 V at standard test conditions
PV_MODULES_PER_STRING = 18
PV_STRINGS = 2
PV_COLD_CELL = -10.0             # degC, the coldest cell temperature the string voltage is checked at
PV_CELL_RISE = 0.030             # K per W/m^2: cell temperature above ambient
PV_CONVERTER_EFFICIENCY = 0.98   # boost converter, taken as constant
PV_CONVERTER_FREQUENCY = 20e3    # Hz
PV_CONVERTER_INDUCTANCE = 2.0e-3 # H
MPPT_STEP = 4.0                  # V, perturbation of the array voltage
MPPT_PERIOD = 0.05               # s between two perturbations

# ----------------------------------------------------------------------------- the battery
CELLS = 128                      # in series
CELL_CAPACITY = 50.0             # Ah
CELL_NOMINAL = 3.2               # V
CELL_MAX = 3.65                  # V, end of charge
CELL_MIN = 2.50                  # V, end of discharge
CELL_R0 = 3.0e-3                 # Ohm, series resistance
CELL_R1 = 2.0e-3                 # Ohm, of the one RC pair
CELL_TAU = 30.0                  # s, of the one RC pair
OCV_CURVE = ((0.0, 2.80), (0.1, 3.20), (0.2, 3.25), (0.5, 3.30), (0.8, 3.33), (0.9, 3.35), (1.0, 3.65))  # (state of charge, V per cell)
SOC_WINDOW = (0.10, 0.90)        # the state of charge the plant keeps the battery within
SOC_START = 0.50                 # at midnight; the day ends where it began
CHARGE_CUT_OFF = 0.05            # 1/h: a full charge ends when the current has fallen to this share of the capacity
BATTERY_C_RATE = 0.5             # 1/h: largest charge and discharge current over the capacity
BATTERY_CONVERTER_EFFICIENCY = 0.98   # each way, taken as constant
COULOMBIC_EFFICIENCY = 0.995     # charge returned over charge stored
BALANCING_CURRENT = 0.1          # A, passive balancing
CURRENT_SENSOR_OFFSET = 0.1      # A, error of the measured pack current: what makes counted charge drift
CELL_VOLTAGE_ERROR = 5.0e-3      # V, error of a measured cell voltage: what limits a correction by the open-circuit voltage

# ----------------------------------------------------------------------------- kinds of storage, by orders of magnitude
# For a map of power against duration: (kind, shortest and longest duration in s, smallest and largest power in W), each a
# power of ten. Orders of magnitude for a picture of the kinds; no product, no survey and no source stand behind them.
STORAGE_KINDS = (
    ("capacitor", 1e0, 1e2, 1e3, 1e6),
    ("flywheel", 1e1, 1e3, 1e4, 1e7),
    ("battery", 1e3, 1e5, 1e3, 1e8),
    ("pumped hydro", 1e4, 1e5, 1e7, 1e9),
    ("hydrogen", 1e5, 1e7, 1e6, 1e9),
)

# ----------------------------------------------------------------------------- the wind turbine
ROTOR_DIAMETER = 4.6             # m
WIND_RATED_POWER = 5.0e3         # W, electrical, at the DC bus
CP_MAX = 0.42                    # largest power coefficient
TIP_SPEED_RATIO = 7.0            # at which the power coefficient is largest
WIND_EFFICIENCY = 0.90           # generator and active rectifier, taken as constant
DFIG_SPEED_RANGE = 0.30          # largest slip either side of synchronous speed of a doubly-fed generator of the same
#                                  rating, which the lesson on generator concepts sets beside the turbine of the plant
CUT_IN = 3.0                     # m/s
CUT_OUT = 20.0                   # m/s
AIR_DENSITY = 1.225              # kg/m^3
WEIBULL_SHAPE = 2.0              # of the wind-speed distribution of the site
WIND_MEAN = 6.0                  # m/s, mean of that distribution

# ----------------------------------------------------------------------------- the synthetic day
DAY_STEP = 0.25                  # h between two samples: 96 samples a day
SUNRISE, SUNSET = 6.0, 18.0      # h
IRRADIANCE_PEAK = 1000.0         # W/m^2 in the plane of the array, at noon
IRRADIANCE_EXPONENT = 1.5        # of the sine that shapes the clear day
CLOUD = (13.0, 14.5, 0.35)       # from, to (h) and the share of the clear-day irradiance that remains under the cloud
CLOUD_EDGE = 30.0                # s that the edge of the cloud takes to cross the array, at its coming and at its going
RAMP_LIMIT = 0.10                # of the inverter rating per minute: the ramp the plant holds its output to
AMBIENT_MEAN, AMBIENT_SWING, AMBIENT_WARMEST = 15.0, 7.0, 15.0   # degC, K, h
WIND_DAY = (6.0, 2.0, 21.0, 1.0, 4.8)   # mean (m/s), daily swing (m/s), hour of its peak, gust swing (m/s), gust period (h)
LOAD_BASE = 2.4e3                # W
LOAD_BUMPS = ((7.5, 1.2, 4.0e3), (19.0, 1.8, 7.0e3))   # (hour of the peak, width in h, height in W)
TARIFF_PEAK = (17.0, 21.0)       # h: the hours of the high price
TARIFF = {"peak": 0.30, "off_peak": 0.15, "export": 0.05}   # money per kWh; a made-up tariff in no currency

ASSUMED = [
    "Every parameter is representative and assumed; none is a manufacturer's value and none describes a real site.",
    "The day is synthetic: irradiance, temperature, wind speed, load and tariff are formulas of the hour written in "
    "this module; no measured series and no data set stand behind them.",
    "The open-circuit voltage of the cell against state of charge and the power coefficient against tip-speed ratio "
    "are shapes typical of their kind with assumed numbers.",
    "Converter efficiencies are constants; the cell temperature is the ambient temperature plus a rise proportional "
    "to irradiance.",
    "The kinds of storage are placed by orders of magnitude of duration and power, assumed for a picture of the kinds; "
    "the errors of the current sensor and of the cell-voltage measurement are assumed, and so is the speed range of "
    "the doubly-fed generator that one lesson compares the turbine with.",
]


def q(value: float, unit: str) -> dict:
    return {"value": value, "unit": unit}


# ----------------------------------------------------------------------------- the PV array
def module_point(irradiance: float = pv_model.IRRADIANCE_STC, cell_temperature: float = pv_model.TEMPERATURE_STC_C) -> dict:
    """Maximum power point and open-circuit voltage of one module (V, A, W)."""
    point = pv_model.maximum_power_point(PV_MODULE, irradiance, cell_temperature)
    return {name: point[name]["value"] for name in ("v_mp", "i_mp", "p_mp", "v_oc")}


def array_point(irradiance: float = pv_model.IRRADIANCE_STC, cell_temperature: float = pv_model.TEMPERATURE_STC_C) -> dict:
    """The same for the array: strings in parallel, modules in series, all alike and evenly lit."""
    module = module_point(irradiance, cell_temperature)
    return {"v_mp": module["v_mp"] * PV_MODULES_PER_STRING, "i_mp": module["i_mp"] * PV_STRINGS,
            "p_mp": module["p_mp"] * PV_MODULES_PER_STRING * PV_STRINGS, "v_oc": module["v_oc"] * PV_MODULES_PER_STRING,
            "i_sc": PV_MODULE["i_sc_stc"] * PV_STRINGS * irradiance / pv_model.IRRADIANCE_STC}


def cell_temperature(irradiance: float, ambient: float) -> float:
    return ambient + PV_CELL_RISE * irradiance


# ----------------------------------------------------------------------------- the battery
def open_circuit_voltage(soc: float) -> float:
    """Open-circuit voltage of one cell in V at a state of charge, straight lines between the points of OCV_CURVE."""
    if not 0.0 <= soc <= 1.0:
        raise ValueError(f"state of charge must lie within 0 and 1, got {soc!r}")
    for (s0, v0), (s1, v1) in zip(OCV_CURVE, OCV_CURVE[1:]):
        if soc <= s1:
            return v0 + (v1 - v0) * (soc - s0) / (s1 - s0)
    return OCV_CURVE[-1][1]


def battery() -> dict:
    current = BATTERY_C_RATE * CELL_CAPACITY
    return {"nominal_voltage": CELLS * CELL_NOMINAL, "max_voltage": CELLS * CELL_MAX, "min_voltage": CELLS * CELL_MIN,
            "energy": CELLS * CELL_NOMINAL * CELL_CAPACITY, "usable_energy": CELLS * CELL_NOMINAL * CELL_CAPACITY * (SOC_WINDOW[1] - SOC_WINDOW[0]),
            "current": current, "power": CELLS * CELL_NOMINAL * current, "r0": CELLS * CELL_R0, "r1": CELLS * CELL_R1,
            "c1": CELL_TAU / CELL_R1 / CELLS}


# ----------------------------------------------------------------------------- the wind turbine
def swept_area() -> float:
    return math.pi * ROTOR_DIAMETER ** 2 / 4.0


def power_coefficient(tip_speed_ratio: float) -> float:
    """A synthetic power-coefficient curve: zero at standstill, CP_MAX at TIP_SPEED_RATIO, falling beyond it."""
    if tip_speed_ratio <= 0.0:
        return 0.0
    x = tip_speed_ratio / TIP_SPEED_RATIO
    return CP_MAX * (x * math.exp(1.0 - x)) ** 3


def dfig_converter_power() -> float:
    """Active power in W through the rotor converter of the doubly-fed variant at the top of its speed range.

    At slip -s the stator gives the rated power / (1 + s) and the rotor s times that; losses are left out.
    """
    return WIND_RATED_POWER * DFIG_SPEED_RANGE / (1.0 + DFIG_SPEED_RANGE)


def rated_wind_speed() -> float:
    """Wind speed in m/s at which the turbine reaches its rated power at the best tip-speed ratio."""
    return (WIND_RATED_POWER / (WIND_EFFICIENCY * 0.5 * AIR_DENSITY * swept_area() * CP_MAX)) ** (1.0 / 3.0)


def wind_power(speed: float) -> float:
    """Electrical power in W at the DC bus: the cube law at the best tip-speed ratio, held at rated power above the rated speed."""
    if speed < CUT_IN or speed > CUT_OUT:
        return 0.0
    return min(WIND_RATED_POWER, WIND_EFFICIENCY * 0.5 * AIR_DENSITY * swept_area() * CP_MAX * speed ** 3)


def weibull_scale() -> float:
    """Scale parameter in m/s of the wind-speed distribution with the mean WIND_MEAN."""
    return WIND_MEAN / math.gamma(1.0 + 1.0 / WEIBULL_SHAPE)


# ----------------------------------------------------------------------------- the synthetic day
def hours() -> list[float]:
    return [k * DAY_STEP for k in range(round(24.0 / DAY_STEP))]


def irradiance(hour: float, cloud: bool = False) -> float:
    """W/m^2 in the plane of the array on the clear day; with `cloud`, the same day with one passing cloud.

    The cloud comes at CLOUD[0] and goes at CLOUD[1]; each edge takes CLOUD_EDGE seconds, over which the irradiance
    changes in a straight line. The 15-minute samples of `day` fall beside the edges; a lesson on ramps samples finer."""
    if not SUNRISE < hour < SUNSET:
        return 0.0
    clear = IRRADIANCE_PEAK * math.sin(math.pi * (hour - SUNRISE) / (SUNSET - SUNRISE)) ** IRRADIANCE_EXPONENT
    if not cloud:
        return clear
    edge = CLOUD_EDGE / 3600.0
    depth = min(1.0, max(0.0, (hour - CLOUD[0]) / edge)) - min(1.0, max(0.0, (hour - CLOUD[1]) / edge))
    return clear * (1.0 - (1.0 - CLOUD[2]) * depth)


def ambient(hour: float) -> float:
    return AMBIENT_MEAN + AMBIENT_SWING * math.cos(2.0 * math.pi * (hour - AMBIENT_WARMEST) / 24.0)


def wind_speed(hour: float) -> float:
    mean, swing, peak, gust, period = WIND_DAY
    return mean + swing * math.cos(2.0 * math.pi * (hour - peak) / 24.0) + gust * math.sin(2.0 * math.pi * hour / period)


def site_load(hour: float) -> float:
    """W drawn on the AC side: a base and two bumps, each counted by its distance round the clock so that the day closes."""
    def distance(centre: float) -> float:
        return min(abs(hour - centre), 24.0 - abs(hour - centre))
    return LOAD_BASE + sum(height * math.exp(-0.5 * (distance(centre) / width) ** 2) for centre, width, height in LOAD_BUMPS)


def tariff(hour: float) -> float:
    return TARIFF["peak"] if TARIFF_PEAK[0] <= hour < TARIFF_PEAK[1] else TARIFF["off_peak"]


def pv_power(hour: float, cloud: bool = False) -> float:
    """Power of the array in W at the DC bus at its maximum power point, at the cell temperature of that hour."""
    sun = irradiance(hour, cloud)
    if sun <= 0.0:
        return 0.0
    return array_point(sun, cell_temperature(sun, ambient(hour)))["p_mp"] * PV_CONVERTER_EFFICIENCY


def day(cloud: bool = False) -> dict:
    """The synthetic day sampled every DAY_STEP: lists of equal length, and the energies of the day in Wh."""
    time = hours()
    series = {"hour": time, "irradiance": [irradiance(t, cloud) for t in time], "ambient": [ambient(t) for t in time],
              "wind_speed": [wind_speed(t) for t in time], "pv_power": [pv_power(t, cloud) for t in time],
              "wind_power": [wind_power(wind_speed(t)) for t in time], "load": [site_load(t) for t in time],
              "tariff": [tariff(t) for t in time]}
    series["energy"] = {name: sum(series[name]) * DAY_STEP for name in ("irradiance", "pv_power", "wind_power", "load")}
    return series


def decade(value: float, unit: str) -> str:
    """A power of ten as the table prints it: 1 kW, 100 MW, 1000 s, 10^5 s."""
    exponent = round(math.log10(value))
    if unit == "W":
        prefix = {0: "", 3: "k", 6: "M", 9: "G"}[3 * (exponent // 3)]
        return f"{10 ** (exponent % 3)} {prefix}W"
    return f"{10 ** exponent} {unit}" if exponent <= 3 else f"10^{exponent} {unit}"


# ----------------------------------------------------------------------------- the design as data and as a table
def design() -> dict:
    stc, cold, pack, clear, cloudy = array_point(), array_point(cell_temperature=PV_COLD_CELL), battery(), day(), day(cloud=True)
    module = module_point()
    return {
        "model": MODEL,
        "validation_status": "assumed design data and a synthetic day; not a measurement",
        "dc_bus": q(DC_BUS, "V"), "dc_link_capacitance": q(DC_LINK_CAPACITANCE, "F"), "dc_link_loop_crossover": q(DC_LINK_LOOP_CROSSOVER, "Hz"),
        "inverter": {"power": q(INVERTER.power, "W"), "efficiency": q(INVERTER_EFFICIENCY, "1"), "network_bus": 4,
                     "cable_r": q(network_design.cable_ohms(network_design.CABLE_B_LENGTH).real, "Ohm"),
                     "cable_x": q(network_design.cable_ohms(network_design.CABLE_B_LENGTH).imag, "Ohm")},
        "pv": {"modules_per_string": PV_MODULES_PER_STRING, "strings": PV_STRINGS,
               "module": {"v_mp": q(module["v_mp"], "V"), "i_mp": q(module["i_mp"], "A"), "p_mp": q(module["p_mp"], "W"), "v_oc": q(module["v_oc"], "V")},
               "power": q(stc["p_mp"], "W"), "v_mp": q(stc["v_mp"], "V"), "i_mp": q(stc["i_mp"], "A"), "v_oc": q(stc["v_oc"], "V"),
               "i_sc": q(stc["i_sc"], "A"), "cold_cell": q(PV_COLD_CELL, "degC"), "v_oc_cold": q(cold["v_oc"], "V"),
               "cell_rise": q(PV_CELL_RISE, "K m2/W"), "converter_efficiency": q(PV_CONVERTER_EFFICIENCY, "1"),
               "converter_frequency": q(PV_CONVERTER_FREQUENCY, "Hz"), "converter_inductance": q(PV_CONVERTER_INDUCTANCE, "H"),
               "duty_at_mpp": q(1.0 - stc["v_mp"] / DC_BUS, "1"), "mppt_step": q(MPPT_STEP, "V"), "mppt_period": q(MPPT_PERIOD, "s")},
        "battery": {"cells": CELLS, "capacity": q(CELL_CAPACITY, "Ah"), "cell_nominal": q(CELL_NOMINAL, "V"), "cell_max": q(CELL_MAX, "V"),
                    "cell_min": q(CELL_MIN, "V"), "cell_r0": q(CELL_R0, "Ohm"), "cell_r1": q(CELL_R1, "Ohm"), "cell_tau": q(CELL_TAU, "s"),
                    "ocv_curve": [list(point) for point in OCV_CURVE], "soc_window": list(SOC_WINDOW), "soc_start": q(SOC_START, "1"),
                    "charge_cut_off_current": q(CHARGE_CUT_OFF * CELL_CAPACITY, "A"),
                    "nominal_voltage": q(pack["nominal_voltage"], "V"), "max_voltage": q(pack["max_voltage"], "V"),
                    "min_voltage": q(pack["min_voltage"], "V"), "energy": q(pack["energy"], "Wh"), "usable_energy": q(pack["usable_energy"], "Wh"),
                    "current": q(pack["current"], "A"), "power": q(pack["power"], "W"), "r0": q(pack["r0"], "Ohm"), "r1": q(pack["r1"], "Ohm"),
                    "c1": q(pack["c1"], "F"), "converter_efficiency": q(BATTERY_CONVERTER_EFFICIENCY, "1"),
                    "coulombic_efficiency": q(COULOMBIC_EFFICIENCY, "1"), "balancing_current": q(BALANCING_CURRENT, "A"),
                    "current_sensor_offset": q(CURRENT_SENSOR_OFFSET, "A"), "cell_voltage_error": q(CELL_VOLTAGE_ERROR, "V")},
        "storage_kinds": [{"kind": kind, "duration": [q(shortest, "s"), q(longest, "s")], "power": [q(smallest, "W"), q(largest, "W")]}
                          for kind, shortest, longest, smallest, largest in STORAGE_KINDS],
        "wind": {"rotor_diameter": q(ROTOR_DIAMETER, "m"), "swept_area": q(swept_area(), "m2"), "rated_power": q(WIND_RATED_POWER, "W"),
                 "cp_max": q(CP_MAX, "1"), "tip_speed_ratio": q(TIP_SPEED_RATIO, "1"), "efficiency": q(WIND_EFFICIENCY, "1"),
                 "cut_in": q(CUT_IN, "m/s"), "rated_wind_speed": q(rated_wind_speed(), "m/s"), "cut_out": q(CUT_OUT, "m/s"),
                 "rated_rotor_speed": q(TIP_SPEED_RATIO * rated_wind_speed() / (ROTOR_DIAMETER / 2.0) * 30.0 / math.pi, "rpm"),
                 "air_density": q(AIR_DENSITY, "kg/m3"), "weibull_shape": q(WEIBULL_SHAPE, "1"), "weibull_scale": q(weibull_scale(), "m/s"),
                 "mean_wind_speed": q(WIND_MEAN, "m/s"), "dfig_speed_range": q(DFIG_SPEED_RANGE, "1"),
                 "dfig_converter_power": q(dfig_converter_power(), "W")},
        "day": {"step": q(DAY_STEP, "h"), "samples": len(hours()),
                "clear": {name: q(value, "Wh/m2" if name == "irradiance" else "Wh") for name, value in clear["energy"].items()},
                "with_cloud": {name: q(value, "Wh/m2" if name == "irradiance" else "Wh") for name, value in cloudy["energy"].items()},
                "load_peak": q(max(clear["load"]), "W"), "pv_peak": q(max(clear["pv_power"]), "W"),
                "wind_speed_range": [q(min(clear["wind_speed"]), "m/s"), q(max(clear["wind_speed"]), "m/s")],
                "cloud_edge": q(CLOUD_EDGE, "s"), "ramp_limit": q(RAMP_LIMIT, "1/min"),
                "tariff": dict(TARIFF), "tariff_peak_hours": list(TARIFF_PEAK)},
        "assumed": ASSUMED,
    }


def table() -> list[str]:
    """The design as the lines of a table; docs/course-plans/renewable-energy.md holds the same lines."""
    stc, cold, pack, clear, cloudy = array_point(), array_point(cell_temperature=PV_COLD_CELL), battery(), day(), day(cloud=True)
    module = module_point()
    rows = [
        ("DC bus and inverter", f"{DC_BUS:.0f} V, {DC_LINK_CAPACITANCE * 1e3:.0f} mF, voltage loop at {DC_LINK_LOOP_CROSSOVER:.2f} Hz; {INVERTER.power / 1e3:.0f} kW to the 400 V network at bus 4 of the course network, "
                                f"efficiency {INVERTER_EFFICIENCY * 100:.1f} %"),
        ("PV module", f"60 cells, {module['p_mp']:.1f} W at {module['v_mp']:.2f} V and {module['i_mp']:.3f} A, open circuit {module['v_oc']:.1f} V (standard test conditions)"),
        ("PV array", f"{PV_STRINGS} strings of {PV_MODULES_PER_STRING} modules: {stc['p_mp'] / 1e3:.2f} kW at {stc['v_mp']:.1f} V and {stc['i_mp']:.2f} A; "
                     f"open circuit {stc['v_oc']:.0f} V, short circuit {stc['i_sc']:.0f} A"),
        ("PV array, cold", f"open circuit {cold['v_oc']:.0f} V at a cell temperature of {PV_COLD_CELL:.0f} degC: below the {DC_BUS:.0f} V bus"),
        ("PV cell temperature", f"ambient + {PV_CELL_RISE * 1000:.0f} K per 1000 W/m2"),
        ("PV converter", f"boost, {PV_CONVERTER_FREQUENCY / 1e3:.0f} kHz, {PV_CONVERTER_INDUCTANCE * 1e3:.0f} mH, efficiency {PV_CONVERTER_EFFICIENCY * 100:.0f} %; "
                         f"duty cycle {1.0 - stc['v_mp'] / DC_BUS:.3f} at the maximum power point"),
        ("Tracking", f"perturb the array voltage by {MPPT_STEP:.0f} V every {MPPT_PERIOD * 1e3:.0f} ms"),
        ("Battery", f"{CELLS} cells in series, {CELL_CAPACITY:.0f} Ah: {pack['nominal_voltage']:.1f} V nominal, {pack['energy'] / 1e3:.2f} kWh"),
        ("Battery cell", f"{CELL_MIN:.2f} V to {CELL_MAX:.2f} V, {CELL_NOMINAL:.1f} V nominal; {CELL_R0 * 1e3:.0f} mOhm in series, "
                         f"{CELL_R1 * 1e3:.0f} mOhm with {CELL_TAU:.0f} s in the RC pair"),
        ("Battery cell, open circuit", ", ".join(f"{v:.2f} V at {s * 100:.0f} %" for s, v in OCV_CURVE)),
        ("Battery pack", f"{pack['min_voltage']:.0f} V to {pack['max_voltage']:.1f} V; {pack['r0'] * 1e3:.0f} mOhm in series, {pack['r1'] * 1e3:.0f} mOhm with {pack['c1']:.0f} F"),
        ("Battery limits", f"{pack['current']:.0f} A ({BATTERY_C_RATE:.1f} C), {pack['power'] / 1e3:.2f} kW at nominal voltage; "
                           f"state of charge {SOC_WINDOW[0] * 100:.0f} % to {SOC_WINDOW[1] * 100:.0f} %: {pack['usable_energy'] / 1e3:.2f} kWh; "
                           f"{SOC_START * 100:.0f} % at midnight, at the start and at the end of the day"),
        ("Battery, full charge", f"at {pack['current']:.0f} A up to {CELL_MAX:.2f} V per cell, then at that voltage until the current has fallen to {CHARGE_CUT_OFF * CELL_CAPACITY:.1f} A"),
        ("Battery efficiencies", f"converter {BATTERY_CONVERTER_EFFICIENCY * 100:.0f} % each way, coulombic {COULOMBIC_EFFICIENCY * 100:.1f} %; balancing current {BALANCING_CURRENT:.1f} A"),
        ("Battery, measurement errors", f"pack current {CURRENT_SENSOR_OFFSET:.1f} A, cell voltage {CELL_VOLTAGE_ERROR * 1e3:.0f} mV"),
        ("Kinds of storage (orders of magnitude)", "; ".join(f"{kind} {decade(shortest, 's')} to {decade(longest, 's')}, {decade(smallest, 'W')} to {decade(largest, 'W')}"
                                                             for kind, shortest, longest, smallest, largest in STORAGE_KINDS)),
        ("Wind turbine", f"{ROTOR_DIAMETER:.1f} m rotor ({swept_area():.2f} m2), {WIND_RATED_POWER / 1e3:.0f} kW at the DC bus; "
                         f"power coefficient {CP_MAX:.2f} at tip-speed ratio {TIP_SPEED_RATIO:.0f}; generator and active rectifier {WIND_EFFICIENCY * 100:.0f} %"),
        ("Wind turbine, speeds", f"cut-in {CUT_IN:.0f} m/s, rated {rated_wind_speed():.2f} m/s "
                                 f"({TIP_SPEED_RATIO * rated_wind_speed() / (ROTOR_DIAMETER / 2.0) * 30.0 / math.pi:.0f} rpm), cut-out {CUT_OUT:.0f} m/s; air {AIR_DENSITY:.3f} kg/m3"),
        ("Wind turbine, doubly-fed variant", f"the same rating with a slip of {DFIG_SPEED_RANGE * 100:.0f} % either side of synchronous speed: "
                                             f"{dfig_converter_power() / 1e3:.2f} kW through the rotor converter at the top of the range, "
                                             f"{dfig_converter_power() / WIND_RATED_POWER * 100:.0f} % of the rating"),
        ("Wind at the site", f"Weibull distribution, shape {WEIBULL_SHAPE:.0f}, scale {weibull_scale():.2f} m/s, mean {WIND_MEAN:.0f} m/s"),
        ("Synthetic day", f"{len(hours())} samples of {DAY_STEP * 60:.0f} min; sun from {SUNRISE:.0f} h to {SUNSET:.0f} h, {IRRADIANCE_PEAK:.0f} W/m2 at noon; "
                          f"cloud from {CLOUD[0]:.0f} h to {CLOUD[1]:.1f} h leaves {CLOUD[2] * 100:.0f} %, each edge in {CLOUD_EDGE:.0f} s"),
        ("Ramp limit", f"{RAMP_LIMIT * 100:.0f} % of the inverter rating per minute"),
        ("Synthetic day, energies", f"sun {clear['energy']['irradiance'] / 1e3:.2f} kWh/m2, PV {clear['energy']['pv_power'] / 1e3:.1f} kWh "
                                    f"({cloudy['energy']['pv_power'] / 1e3:.1f} kWh with the cloud), wind {clear['energy']['wind_power'] / 1e3:.1f} kWh, "
                                    f"load {clear['energy']['load'] / 1e3:.1f} kWh"),
        ("Synthetic day, extremes", f"PV peak {max(clear['pv_power']) / 1e3:.2f} kW, load peak {max(clear['load']) / 1e3:.2f} kW, "
                                    f"wind {min(clear['wind_speed']):.1f} to {max(clear['wind_speed']):.1f} m/s, ambient {AMBIENT_MEAN - AMBIENT_SWING:.0f} to {AMBIENT_MEAN + AMBIENT_SWING:.0f} degC"),
        ("Tariff (made up)", f"{TARIFF['peak']:.2f} per kWh from {TARIFF_PEAK[0]:.0f} h to {TARIFF_PEAK[1]:.0f} h, {TARIFF['off_peak']:.2f} otherwise; {TARIFF['export']:.2f} for export"),
    ]
    width = max(len(name) for name, _ in rows)
    return [f"{name:<{width}}  {value}" for name, value in rows]


def main() -> None:
    parser = argparse.ArgumentParser(description="The course plant of Renewable Energy: every number of the running design.")
    parser.add_argument("--json", action="store_true", help="print the design as JSON instead of the table")
    arguments = parser.parse_args()
    print(json.dumps(design(), indent=2) if arguments.json else "\n".join(table()))


if __name__ == "__main__":
    main()
