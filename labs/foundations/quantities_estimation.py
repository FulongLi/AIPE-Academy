"""Lab - Quantities, units and estimation: numbers with units, prefixes, tolerances and a power budget.

Purpose
    The arithmetic every later lab of the course rests on. A quantity is a number times a unit;
    a prefix is a power of ten; the units of a formula can be checked before any number is put
    in; a result deserves only the digits its inputs support; an estimate with one figure per
    input comes before the exact value; and power is energy per time, so an efficiency says how
    much of the input leaves as heat.

Inputs (SI units, except the battery capacity)
    --input-voltage        input voltage of the small converter, in V (default 24)
    --output-voltage       its output voltage, in V (default 12)
    --inductance           its inductor, in H (default 150e-6)
    --capacitance          its output capacitor, in F (default 100e-6)
    --load-resistance      its load, in Ohm (default 4.8)
    --frequency            its switching frequency, in Hz (default 100e3)
    --efficiency           its assumed efficiency, between 0 and 1 (default 0.95)
    --inverter-power       output power of the inverter, in W (default 10e3)
    --inverter-efficiency  its assumed efficiency, between 0 and 1 (default 0.98)
    --battery-capacity     capacity of an assumed battery at the input voltage, in Ah (default 10)

Assumptions
    The efficiencies, the battery and the tolerances (resistor 10 %, inductor and capacitor 20 %)
    are assumed round figures and describe no product. The battery holds its voltage until it
    is empty. Worst-case tolerances: every part at the end of its range at once.

Outputs (JSON)
    units             the units of the course: what each measures and its SI base units
    unit_checks       formulas whose units are carried through: what comes out, and whether it is a time or an energy
    prefixes          the prefixes from pico to mega, and two slips of a prefix with what they cost
    scale             the quantities of the course's two running examples, with prefix and power of ten
    built_from_units  six small calculations, one for each derived unit
    tolerance         the range of three results when the parts are at the ends of their tolerance
    rounding          a loss found as a difference, with the input power rounded too early
    estimates         four results estimated with one significant figure per input, beside the exact value,
                      and the factor within which such an estimate is expected to lie
    converter, inverter   input power, loss and heat of the two examples at their assumed efficiency
    against_efficiency    the inverter's input power, loss and heat in one hour for a list of efficiencies
    battery           charge, energy and running time of the assumed battery

Validation performed by the script
    Every derived unit, built from the units it is defined by, has the base units of its
    definition. A value written with a prefix gives back the value. Input power is output power
    plus loss. The heat of one hour, summed second by second, is the loss times the time; the
    energy of the inductor, summed while its current rises at a constant voltage, is L I^2 / 2.
    The script raises if one of these fails.

Limits
    Arithmetic on stated and assumed figures, not a measurement.

Reproduce
    python labs/foundations/quantities_estimation.py
    python labs/foundations/quantities_estimation.py --efficiency 0.9
"""
from __future__ import annotations

import argparse
import math
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402

MODEL = "aipe-academy-quantities-estimation-1"
TOLERANCE = 1e-9
SECONDS_PER_HOUR = 3600.0
EFFICIENCIES = (0.80, 0.85, 0.90, 0.95, 0.97, 0.98, 0.99)  # the steps of the lesson's figure
RESISTOR_TOLERANCE = 0.10    # assumed, describes no product
STORAGE_TOLERANCE = 0.20     # inductor and capacitor; assumed, describes no product
RAMP_STEPS = 2000
ESTIMATE_BAND = 3.0          # an estimate with one figure per input is expected within this factor of the exact value

BASE = ("kg", "m", "s", "A", "K")
# symbol: (name, what it measures, built from, exponents of kg, m, s, A, K)
UNITS = {
    "s": ("second", "time", "base unit", (0, 0, 1, 0, 0)),
    "A": ("ampere", "current: charge passing per second", "base unit", (0, 0, 0, 1, 0)),
    "K": ("kelvin", "temperature, and a temperature difference", "base unit", (0, 0, 0, 0, 1)),
    "Hz": ("hertz", "frequency: repetitions per second", "1/s", (0, 0, -1, 0, 0)),
    "C": ("coulomb", "charge", "A*s", (0, 0, 1, 1, 0)),
    "W": ("watt", "power: energy per second", "J/s", (1, 2, -3, 0, 0)),
    "J": ("joule", "energy", "W*s", (1, 2, -2, 0, 0)),
    "V": ("volt", "voltage: energy per charge", "W/A", (1, 2, -3, -1, 0)),
    "Ohm": ("ohm", "resistance: voltage per current", "V/A", (1, 2, -3, -2, 0)),
    "F": ("farad", "capacitance: charge per voltage", "C/V", (-1, -2, 4, 2, 0)),
    "Wb": ("weber", "magnetic flux", "V*s", (1, 2, -2, -1, 0)),
    "H": ("henry", "inductance: flux per current", "V*s/A", (1, 2, -2, -2, 0)),
    "T": ("tesla", "magnetic flux density: flux per area", "Wb/m^2", (1, 0, -2, -1, 0)),
}
PREFIXES = (("p", "pico", -12), ("n", "nano", -9), ("\u03bc", "micro", -6), ("m", "milli", -3), ("", "", 0),
            ("k", "kilo", 3), ("M", "mega", 6))


def dimension(expression: str) -> tuple[int, ...]:
    """Exponents of the base units of a product or quotient of units such as 'V*s/A' or 'Wb/m^2'."""
    total = [0] * len(BASE)
    sign = 1
    for token in expression.replace("*", " * ").replace("/", " / ").split():
        if token == "*":
            continue
        if token == "/":
            sign = -1
            continue
        name, _, power = token.partition("^")
        if name == "1":
            continue
        exponents = UNITS[name][3] if name in UNITS else tuple(int(name == base) for base in BASE)
        if not any(exponents):
            raise ValueError(f"unknown unit {name!r}")
        for k, exponent in enumerate(exponents):
            total[k] += sign * int(power or 1) * exponent
    return tuple(total)


def base_text(exponents: tuple[int, ...]) -> str:
    """Base units with their exponents: 'kg m^2 s^-3 A^-1'."""
    return " ".join(base if e == 1 else f"{base}^{e}" for base, e in zip(BASE, exponents) if e) or "1"


def name_of(exponents: tuple[int, ...]) -> str:
    """The unit of the course that has these base units, or the base units themselves."""
    return next((symbol for symbol, row in UNITS.items() if row[3] == exponents), base_text(exponents))


def round_figures(value: float, figures: int) -> float:
    """A value rounded to so many significant figures, a five rounded up as at school."""
    number = Decimal(repr(value))
    step = Decimal(1).scaleb(number.adjusted() - (figures - 1))
    return float(number.quantize(step, rounding=ROUND_HALF_UP))


def engineering(value: float) -> dict:
    """A positive value as a number from 1 to 1000 and a prefix: 0.00015 -> 150 and the prefix for 10^-6."""
    exponent = min(max(3 * math.floor(math.log10(value) / 3.0 + 1e-12), PREFIXES[0][2]), PREFIXES[-1][2])
    symbol, name, _ = next(row for row in PREFIXES if row[2] == exponent)
    mantissa = value / 10.0 ** exponent
    if abs(mantissa * 10.0 ** exponent - value) > TOLERANCE * value:
        raise ValueError("validation failed: a value written with a prefix does not give back the value")
    return {"mantissa": mantissa, "prefix": symbol, "prefix_name": name, "power_of_ten": exponent}


def quantity(name: str, value: float, unit: str, group: str) -> dict:
    return {"name": name, "group": group, "quantity": fc.q(value, unit), "written_with_a_prefix": engineering(value),
            "decades_from_one": fc.q(math.log10(value), "1")}


def budget(output_power: float, efficiency: float) -> dict:
    """Input power and loss for an output power and an efficiency; the loss leaves as heat."""
    input_power = output_power / efficiency
    loss = input_power - output_power
    if abs(input_power * efficiency - output_power) > TOLERANCE * output_power or loss < 0.0:
        raise ValueError("validation failed: input power is not output power plus loss")
    heat = sum(loss * 1.0 for _ in range(int(SECONDS_PER_HOUR)))  # second by second
    if abs(heat - loss * SECONDS_PER_HOUR) > 1e-6 * max(heat, 1.0):
        raise ValueError("validation failed: the heat of one hour is not the loss times the time")
    return {
        "efficiency": fc.q(efficiency, "1"), "output_power": fc.q(output_power, "W"), "input_power": fc.q(input_power, "W"),
        "loss": fc.q(loss, "W"), "loss_relative_to_output": fc.q(loss / output_power, "1"),
        "heat_in_one_hour": fc.q(heat, "J"), "heat_in_one_hour_in_kilowatt_hours": fc.q(heat / (1e3 * SECONDS_PER_HOUR), "kWh"),
    }


def spread(name: str, formula: str, nominal: float, low: float, high: float, unit: str) -> dict:
    return {"name": name, "formula": formula, "nominal": fc.q(nominal, unit), "lowest": fc.q(low, unit), "highest": fc.q(high, unit),
            "lowest_relative": fc.q(low / nominal, "1"), "highest_relative": fc.q(high / nominal, "1"),
            # The first figure that the tolerance leaves open, counted from the left: a spread of 30 % opens the first
            # figure itself, so a second one is all a result can carry.
            "figures_that_mean_something": 2 if (high - low) / nominal > 0.1 else 3}


def estimate(name: str, formula: str, rough: float, exact: float, unit: str, rounded_inputs: dict) -> dict:
    return {"name": name, "formula": formula, "inputs_rounded_to_one_figure": rounded_inputs, "estimate": fc.q(rough, unit),
            "exact": fc.q(exact, unit), "estimate_over_exact": fc.q(rough / exact, "1"),
            "within_the_band": 1.0 / ESTIMATE_BAND <= rough / exact <= ESTIMATE_BAND}


def analyse(input_voltage: float = 24.0, output_voltage: float = 12.0, inductance: float = 150e-6, capacitance: float = 100e-6,
            load_resistance: float = 4.8, frequency: float = 100e3, efficiency: float = 0.95, inverter_power: float = 10e3,
            inverter_efficiency: float = 0.98, battery_capacity: float = 10.0) -> dict:
    vin = fc.positive("input voltage", input_voltage)
    vout = fc.positive("output voltage", output_voltage)
    l = fc.positive("inductance", inductance)
    c = fc.positive("capacitance", capacitance)
    r = fc.positive("load resistance", load_resistance)
    f = fc.positive("frequency", frequency)
    eta = fc.positive("efficiency", efficiency)
    p_inverter = fc.positive("inverter power", inverter_power)
    eta_inverter = fc.positive("inverter efficiency", inverter_efficiency)
    capacity = fc.positive("battery capacity", battery_capacity)
    if vout >= vin:
        raise ValueError(f"the output voltage must be below the input voltage, got {vout!r} and {vin!r}")
    for name, value in (("efficiency", eta), ("inverter efficiency", eta_inverter)):
        if value >= 1.0:
            raise ValueError(f"{name} must be below 1, got {value!r}")

    period = 1.0 / f
    current = vout / r
    power = vout * current
    duty = vout / vin
    ripple = (vin - vout) * duty * period / l

    # ---- units: a derived unit built from the units of its definition has the base units of the table
    units = []
    for symbol, (name, measures, built, exponents) in UNITS.items():
        if built != "base unit" and dimension(built) != exponents:
            raise ValueError(f"validation failed: {symbol} is not {built}")
        units.append({"symbol": symbol, "name": name, "measures": measures, "built_from": built, "base_units": base_text(exponents)})
    checks = []
    for name, expression, value, wanted in (
            ("time constant R C", "Ohm*F", r * c, "s"), ("time constant L / R", "H/Ohm", l / r, "s"),
            ("R / L, a formula with the wrong units for a time", "Ohm/H", r / l, "s"),
            ("energy of an inductor, L I^2 / 2", "H*A^2", 0.5 * l * current ** 2, "J"),
            ("energy of a capacitor, C V^2 / 2", "F*V^2", 0.5 * c * vout ** 2, "J"),
            ("power times time", "W*s", power * period, "J"), ("current times time", "A*s", current * period, "C")):
        found = dimension(expression)
        checks.append({"name": name, "units_put_in": expression, "base_units": base_text(found), "comes_out_in": name_of(found),
                       "wanted": wanted, "units_agree": found == UNITS[wanted][3], "value": fc.q(value, name_of(found))})
    if [row["units_agree"] for row in checks] != [True, True, False, True, True, True, True]:
        raise ValueError("validation failed: a unit check does not come out as expected")

    # ---- energy of the inductor, summed while its current rises at a constant voltage
    inductor_energy = 0.5 * l * current ** 2
    rise = l * current / vout  # time in which the output voltage would raise the current from zero
    summed = sum(vout * (current * (k + 0.5) / RAMP_STEPS) * (rise / RAMP_STEPS) for k in range(RAMP_STEPS))
    if abs(summed - inductor_energy) > 1e-9 * inductor_energy:
        raise ValueError("validation failed: the energy fed into the inductor is not L I^2 / 2")
    capacitor_energy = 0.5 * c * vout ** 2

    # ---- prefixes and what a slip costs
    slips = [
        {"name": "capacitor energy with the capacitance read as millifarads", "prefix_meant": "\u03bc", "prefix_read": "m",
         "right": fc.q(capacitor_energy, "J"), "wrong": fc.q(0.5 * (c * 1e3) * vout ** 2, "J")},
        {"name": "switching period with the frequency read as megahertz", "prefix_meant": "k", "prefix_read": "M",
         "right": fc.q(period, "s"), "wrong": fc.q(1.0 / (f * 1e3), "s")},
    ]
    for slip in slips:
        slip["wrong_over_right"] = fc.q(slip["wrong"]["value"] / slip["right"]["value"], "1")

    # ---- the scale of the course
    scale = [
        quantity("switching period", period, "s", "converter"), quantity("capacitance", c, "F", "converter"),
        quantity("inductance", l, "H", "converter"), quantity("load current", current, "A", "converter"),
        quantity("load resistance", r, "Ohm", "converter"), quantity("output voltage", vout, "V", "converter"),
        quantity("input voltage", vin, "V", "converter"), quantity("output power", power, "W", "converter"),
        quantity("switching frequency", f, "Hz", "converter"),
        quantity("output frequency", 50.0, "Hz", "inverter"), quantity("line-to-line voltage", 400.0, "V", "inverter"),
        quantity("DC-link voltage", 800.0, "V", "inverter"), quantity("output power", p_inverter, "W", "inverter"),
    ]
    values = [row["quantity"]["value"] for row in scale]

    # ---- tolerances, worst case
    lo_r, hi_r = 1.0 - RESISTOR_TOLERANCE, 1.0 + RESISTOR_TOLERANCE
    lo_s, hi_s = 1.0 - STORAGE_TOLERANCE, 1.0 + STORAGE_TOLERANCE
    tolerance = [
        spread("time constant R C", "R*C", r * c, r * c * lo_r * lo_s, r * c * hi_r * hi_s, "s"),
        spread("time constant L / R", "L/R", l / r, l / r * lo_s / hi_r, l / r * hi_s / lo_r, "s"),
        spread("energy of the capacitor", "C*V^2/2", capacitor_energy, capacitor_energy * lo_s, capacitor_energy * hi_s, "J"),
    ]

    # ---- the power budgets
    converter = budget(power, eta)
    converter["input_current"] = fc.q(converter["input_power"]["value"] / vin, "A")
    inverter = budget(p_inverter, eta_inverter)
    against = [budget(p_inverter, value) for value in EFFICIENCIES]

    # ---- rounding too early: a loss is a small difference of two large numbers
    p_in = converter["input_power"]["value"]
    early = round_figures(p_in, 2) - power
    rounding = {
        "input_power": fc.q(p_in, "W"), "input_power_rounded_to_two_figures": fc.q(round_figures(p_in, 2), "W"),
        "loss": converter["loss"], "loss_from_the_rounded_input_power": fc.q(early, "W"),
        "error_of_that_loss": fc.q(early / converter["loss"]["value"] - 1.0, "1"),
    }

    # ---- the battery and the running time
    charge = capacity * SECONDS_PER_HOUR
    energy = vin * charge
    run_time = energy / p_in
    if abs(run_time * p_in - energy) > TOLERANCE * energy:
        raise ValueError("validation failed: running time times input power is not the energy of the battery")
    battery = {
        "voltage": fc.q(vin, "V"), "capacity": fc.q(capacity, "Ah"), "charge": fc.q(charge, "C"),
        "energy": fc.q(energy, "J"), "energy_in_watt_hours": fc.q(energy / SECONDS_PER_HOUR, "Wh"),
        "running_time": fc.q(run_time, "s"), "running_time_in_hours": fc.q(run_time / SECONDS_PER_HOUR, "h"),
    }

    # ---- estimates: every input rounded to one significant figure
    one = lambda value: round_figures(value, 1)
    rough_energy_wh = one(vin) * one(capacity)
    estimates = [
        estimate("energy of the inductor", "L*I^2/2", 0.5 * one(l) * one(current) ** 2, inductor_energy, "J",
                 {"inductance": fc.q(one(l), "H"), "current": fc.q(one(current), "A")}),
        estimate("energy of the capacitor", "C*V^2/2", 0.5 * one(c) * one(vout) ** 2, capacitor_energy, "J",
                 {"capacitance": fc.q(one(c), "F"), "voltage": fc.q(one(vout), "V")}),
        estimate("charge passed in one switching period", "I*T", one(current) * one(period), current * period, "C",
                 {"current": fc.q(one(current), "A"), "period": fc.q(one(period), "s")}),
        estimate("running time from the battery, loss left out", "V*capacity/P", rough_energy_wh / one(power), run_time / SECONDS_PER_HOUR, "h",
                 {"voltage": fc.q(one(vin), "V"), "capacity": fc.q(one(capacity), "Ah"), "energy": fc.q(rough_energy_wh, "Wh"),
                  "power": fc.q(one(power), "W")}),
    ]

    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"input_voltage": fc.q(vin, "V"), "output_voltage": fc.q(vout, "V"), "inductance": fc.q(l, "H"),
                   "capacitance": fc.q(c, "F"), "load_resistance": fc.q(r, "Ohm"), "frequency": fc.q(f, "Hz"),
                   "efficiency": fc.q(eta, "1"), "inverter_power": fc.q(p_inverter, "W"),
                   "inverter_efficiency": fc.q(eta_inverter, "1"), "battery_capacity": fc.q(capacity, "Ah"),
                   "resistor_tolerance": fc.q(RESISTOR_TOLERANCE, "1"), "storage_tolerance": fc.q(STORAGE_TOLERANCE, "1")},
        "units": units,
        "unit_checks": checks,
        "prefixes": {"table": [{"symbol": symbol, "name": name, "power_of_ten": exponent} for symbol, name, exponent in PREFIXES],
                     "slips": slips},
        "scale": {"quantities": scale, "smallest": fc.q(min(values), "1"), "largest": fc.q(max(values), "1"),
                  "decades_spanned": fc.q(math.log10(max(values) / min(values)), "1")},
        "built_from_units": {
            "power": fc.q(power, "W"), "resistance": fc.q(vout / current, "Ohm"), "period": fc.q(period, "s"),
            "current": fc.q(current, "A"), "energy_to_the_load_in_one_period": fc.q(power * period, "J"),
            "charge_in_one_period": fc.q(current * period, "C"), "charge_of_the_capacitor": fc.q(c * vout, "C"),
            "duty_cycle": fc.q(duty, "1"), "on_time": fc.q(duty * period, "s"),
            "voltage_across_the_inductor_while_on": fc.q(vin - vout, "V"), "current_ripple": fc.q(ripple, "A"),
            "energy_of_the_inductor": fc.q(inductor_energy, "J"), "energy_of_the_capacitor": fc.q(capacitor_energy, "J"),
        },
        "tolerance": tolerance,
        "rounding": rounding,
        "estimates": {"band": fc.q(ESTIMATE_BAND, "1"), "results": estimates},
        "energy_units": {"joules_in_a_watt_hour": fc.q(SECONDS_PER_HOUR, "J"), "joules_in_a_kilowatt_hour": fc.q(1e3 * SECONDS_PER_HOUR, "J"),
                         "coulombs_in_an_ampere_hour": fc.q(SECONDS_PER_HOUR, "C")},
        "converter": converter,
        "inverter": inverter,
        "against_efficiency": against,
        "battery": battery,
        "assumptions": ["The efficiencies, the battery and the tolerances are assumed round figures and describe no product.",
                        "The battery holds its voltage until it is empty; tolerances are taken at their worst at once."],
        "limitations": ["Arithmetic on stated and assumed figures: a calculation, not a measurement."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input-voltage", type=float, default=24.0, help="in V (default: %(default)s)")
    parser.add_argument("--output-voltage", type=float, default=12.0, help="in V (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=150e-6, help="in H (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=100e-6, help="in F (default: %(default)s)")
    parser.add_argument("--load-resistance", type=float, default=4.8, help="in Ohm (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=100e3, help="in Hz (default: %(default)s)")
    parser.add_argument("--efficiency", type=float, default=0.95, help="of the small converter (default: %(default)s)")
    parser.add_argument("--inverter-power", type=float, default=10e3, help="in W (default: %(default)s)")
    parser.add_argument("--inverter-efficiency", type=float, default=0.98, help="(default: %(default)s)")
    parser.add_argument("--battery-capacity", type=float, default=10.0, help="in Ah (default: %(default)s)")
    a = parser.parse_args()
    return analyse(a.input_voltage, a.output_voltage, a.inductance, a.capacitance, a.load_resistance, a.frequency, a.efficiency,
                   a.inverter_power, a.inverter_efficiency, a.battery_capacity)


if __name__ == "__main__":
    fc.run_cli(main)
