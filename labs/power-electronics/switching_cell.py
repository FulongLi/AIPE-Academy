"""Lab - The switching cell: one pair of switches as buck, boost and half-bridge.

Purpose
    Two switches that are never on together, and an inductor at the node between them. Find
    what the cell does in steady state from two balances: the inductor's volt-seconds and the
    capacitor's charge. Read the same cell three ways: power from the high-voltage side to the
    low one (buck), the other way (boost), and with a duty cycle that follows a sine
    (half-bridge leg of an inverter).

Inputs (SI units)
    --v-high        voltage of the high-voltage port, in V (default 24)
    --duty          share of the period for which the upper switch is on (default 0.5)
    --load          load resistance at the low-voltage port, in Ohm (default 4.8)
    --frequency     switching frequency, in Hz (default 100e3)
    --inductance    L in H (default 150e-6)
    --capacitance   C at the low-voltage port, in F (default 100e-6)
    --no-simulation do not run the time-stepping check

Assumptions
    Ideal switches that conduct in both directions when on, so the inductor current never
    stops (a cell with a diode in one position stops conducting at light load, which the lesson
    on the buck converter treats). No loss, no dead time. The voltages at both ports are
    smooth compared with their mean: the small-ripple approximation.

Outputs (JSON)
    states          the two states: which switch is on, the switch-node and inductor voltage
    balance         volt-seconds of the two states and the conversion ratio they give
    buck            output voltage, inductor current and ripple, capacitor ripple, the average
                    and RMS current of each switch position, power at both ports
    boost           the same cell read from the low-voltage side: its conversion ratio and the
                    port quantities for the same power flowing the other way
    half_bridge     the local average of the switch-node voltage of the inverter leg of the
                    later modules, for the duty cycle range its modulation index asks for
    against_duty    the buck quantities for duty cycles from 0.1 to 0.9
    simulation      comparison with the time-stepping simulation of labs/power-electronics/
                    buck_switching.py, or why it was skipped

Validation performed by the script
    The currents of the two positions add up to the inductor current, in average and in mean
    square. Power into the cell equals power out. The time-stepping simulation of the same
    circuit, which uses neither balance, agrees with the balances.

Limits
    A calculation on ideal elements, not a measurement.

Reproduce
    python labs/power-electronics/switching_cell.py
    python labs/power-electronics/switching_cell.py --duty 0.25
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import inverter_core as core  # noqa: E402

MODEL = "aipe-academy-switching-cell-1"
SMALL_RIPPLE = 0.05  # share of the output voltage up to which the output is taken as constant
DUTIES = (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)
q = core.q


def cell(v_high: float, duty: float, load: float, frequency: float, inductance: float, capacitance: float) -> dict:
    """Steady state of the cell with the load at the low-voltage port, from the two balances (plain numbers)."""
    v_low = duty * v_high                                   # volt-second balance: (v_high - v_low) d = v_low (1 - d)
    current = v_low / load                                  # charge balance: the capacitor takes no average current
    ripple = (v_high - v_low) * duty / (inductance * frequency)
    mean_square = current * current + ripple * ripple / 12.0
    return {
        "v_low": v_low, "current": current, "ripple": ripple, "minimum": current - ripple / 2.0, "maximum": current + ripple / 2.0,
        "capacitor_ripple": ripple / (8.0 * frequency * capacitance),
        "upper_avg": duty * current, "upper_rms": math.sqrt(duty * mean_square),
        "lower_avg": (1.0 - duty) * current, "lower_rms": math.sqrt((1.0 - duty) * mean_square),
        "inductor_rms": math.sqrt(mean_square), "power_out": v_low * current, "power_in": v_high * duty * current,
    }


def waveforms(v_high: float, duty: float, point: dict, periods: int = 2, per_period: int = 200) -> list[dict]:
    """Switch-node voltage and inductor current over a few periods, in shares of the period."""
    rows = []
    for k in range(periods * per_period + 1):
        x = k / per_period
        phase = x - math.floor(x) if k < periods * per_period else 1.0
        on = phase < duty
        current = point["minimum"] + point["ripple"] * (phase / duty if on else 1.0 - (phase - duty) / (1.0 - duty))
        rows.append({"period": x, "switch_node": q(v_high if on else 0.0, "V"), "inductor_current": q(current, "A")})
    return rows


def simulation_check(v_high: float, duty: float, load: float, frequency: float, inductance: float, capacitance: float,
                     point: dict, enabled: bool) -> dict:
    if not enabled:
        return {"executed": False, "skipped": "switched off with --no-simulation"}
    if point["minimum"] <= 0.0:
        return {"executed": False, "skipped": "the simulation models a diode in the lower position, which stops conducting at this load; "
                                              "the cell of this lab has two switches and keeps conducting"}
    try:
        import buck_switching
        steady = buck_switching.simulate(v_in=v_high, duty=duty, load_resistance=load, frequency=frequency,
                                         inductance=inductance, capacitance=capacitance)["steady_state"]
    except Exception as error:  # the other lab is not part of this one: report, do not fail
        return {"executed": False, "skipped": f"the time-stepping simulation could not be run: {type(error).__name__}: {error}"}
    rows = {
        "output_voltage": (point["v_low"], steady["output_voltage_mean"]["value"], "V"),
        "inductor_current": (point["current"], steady["inductor_current_mean"]["value"], "A"),
        "inductor_ripple": (point["ripple"], steady["inductor_ripple_pp"]["value"], "A"),
        "capacitor_ripple": (point["capacitor_ripple"], steady["output_voltage_ripple_pp"]["value"], "V"),
        "input_current": (point["upper_avg"], steady["input_current_mean"]["value"], "A"),
    }
    comparison = {name: {"balances": q(a, unit), "simulated": q(b, unit), "relative_difference": q(b / a - 1.0, "1")} for name, (a, b, unit) in rows.items()}
    worst = max(abs(row["relative_difference"]["value"]) for row in comparison.values())
    return {"executed": True, "method": "time stepping of the switched circuit to periodic steady state (labs/power-electronics/buck_switching.py)",
            "comparison": comparison, "largest_relative_difference": q(worst, "1"), "agree_within_one_per_mille": worst < 1e-3}


def analyse(v_high: float = 24.0, duty: float = 0.5, load: float = 4.8, frequency: float = 100e3, inductance: float = 150e-6,
            capacitance: float = 100e-6, simulate: bool = True) -> dict:
    for name, value in (("v-high", v_high), ("load", load), ("frequency", frequency), ("inductance", inductance), ("capacitance", capacitance)):
        core.positive(name, value)
    if isinstance(duty, bool) or not isinstance(duty, (int, float)) or not 0.0 < duty < 1.0:
        raise ValueError("duty must lie between 0 and 1")
    period = 1.0 / frequency
    point = cell(v_high, duty, load, frequency, inductance, capacitance)
    if abs(point["upper_avg"] + point["lower_avg"] - point["current"]) > 1e-12 * point["current"]:
        raise ValueError("internal check failed: the two positions do not share the inductor current")
    if abs(point["upper_rms"] ** 2 + point["lower_rms"] ** 2 - point["inductor_rms"] ** 2) > 1e-12 * point["inductor_rms"] ** 2:
        raise ValueError("internal check failed: the mean squares of the two positions do not add up")
    if abs(point["power_in"] - point["power_out"]) > 1e-12 * point["power_out"]:
        raise ValueError("internal check failed: power in and power out differ")
    on_vs, off_vs = (v_high - point["v_low"]) * duty * period, -point["v_low"] * (1.0 - duty) * period
    # The same cell read from the low-voltage side: the lower switch is the controlled one.
    lower_duty = 1.0 - duty
    op = core.OperatingPoint()
    m = op.modulation_index
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"v_high": q(v_high, "V"), "duty": q(duty, "1"), "load": q(load, "Ohm"), "frequency": q(frequency, "Hz"),
                   "period": q(period, "s"), "inductance": q(inductance, "H"), "capacitance": q(capacitance, "F")},
        "states": [
            {"name": "upper switch on", "share_of_period": q(duty, "1"), "duration": q(duty * period, "s"),
             "switch_node": q(v_high, "V"), "inductor_voltage": q(v_high - point["v_low"], "V"),
             "current_slope": q((v_high - point["v_low"]) / inductance, "A/s")},
            {"name": "lower switch on", "share_of_period": q(1.0 - duty, "1"), "duration": q((1.0 - duty) * period, "s"),
             "switch_node": q(0.0, "V"), "inductor_voltage": q(-point["v_low"], "V"),
             "current_slope": q(-point["v_low"] / inductance, "A/s")},
        ],
        "balance": {
            "volt_seconds_upper_on": q(on_vs, "V s"), "volt_seconds_lower_on": q(off_vs, "V s"), "net": q(on_vs + off_vs, "V s"),
            "switch_node_average": q(duty * v_high, "V"), "conversion_ratio": q(point["v_low"] / v_high, "1"),
        },
        "buck": {
            "output_voltage": q(point["v_low"], "V"), "inductor_current": q(point["current"], "A"),
            "inductor_ripple": q(point["ripple"], "A"), "inductor_current_min": q(point["minimum"], "A"),
            "inductor_current_max": q(point["maximum"], "A"), "inductor_current_rms": q(point["inductor_rms"], "A"),
            "capacitor_ripple": q(point["capacitor_ripple"], "V"),
            "capacitor_ripple_share_of_output": q(point["capacitor_ripple"] / point["v_low"], "1"),
            # The balance takes the output voltage as constant; beyond a few per cent of ripple its numbers are no longer good.
            "small_ripple_assumption_holds": point["capacitor_ripple"] <= SMALL_RIPPLE * point["v_low"],
            "upper_position": {"average": q(point["upper_avg"], "A"), "rms": q(point["upper_rms"], "A")},
            "lower_position": {"average": q(point["lower_avg"], "A"), "rms": q(point["lower_rms"], "A")},
            "input_current": q(point["upper_avg"], "A"), "power_in": q(point["power_in"], "W"), "power_out": q(point["power_out"], "W"),
            "current_stays_positive": point["minimum"] > 0.0,
        },
        "boost": {
            "note": "The same cell and the same state of the switches, with the source at the low-voltage port and the load at the high-voltage port.",
            "lower_switch_duty": q(lower_duty, "1"), "source_voltage": q(point["v_low"], "V"),
            "output_voltage": q(point["v_low"] / (1.0 - lower_duty), "V"), "conversion_ratio": q(1.0 / (1.0 - lower_duty), "1"),
            "source_current": q(point["current"], "A"), "output_current": q(point["upper_avg"], "A"),
            "load_for_the_same_power": q(v_high * v_high / point["power_out"], "Ohm"), "power": q(point["power_out"], "W"),
            "inductor_current_in_the_buck_direction": q(-point["current"], "A"), "inductor_ripple": q(point["ripple"], "A"),
        },
        "half_bridge": {
            "note": "The leg of the three-phase inverter of the later modules: the duty cycle follows a sine around one half, "
                    "and the local average of the switch-node voltage, counted from the middle of the DC link, follows it.",
            "dc_link": q(op.v_dc, "V"), "modulation_index": q(m, "1"),
            "duty_min": q(0.5 - m / 2.0, "1"), "duty_max": q(0.5 + m / 2.0, "1"),
            "average_at_duty_max_from_midpoint": q(m * op.v_dc / 2.0, "V"),
            "average_at_duty_max_from_lower_rail": q((0.5 + m / 2.0) * op.v_dc, "V"),
            "rows": [{"angle": q(a, "deg"), "duty": q(0.5 + m / 2.0 * math.sin(math.radians(a)), "1"),
                      "local_average_from_midpoint": q(m * op.v_dc / 2.0 * math.sin(math.radians(a)), "V")} for a in range(0, 361, 5)],
        },
        "against_duty": [
            {"duty": q(d, "1"), "output_voltage": q(p["v_low"], "V"), "inductor_current": q(p["current"], "A"), "inductor_ripple": q(p["ripple"], "A"),
             "inductor_current_min": q(p["minimum"], "A"), "inductor_current_max": q(p["maximum"], "A"),
             "upper_average": q(p["upper_avg"], "A"), "lower_average": q(p["lower_avg"], "A"), "power": q(p["power_out"], "W")}
            for d in DUTIES for p in [cell(v_high, d, load, frequency, inductance, capacitance)]
        ],
        "waveforms": waveforms(v_high, duty, point),
        "simulation": simulation_check(v_high, duty, load, frequency, inductance, capacitance, point, simulate),
        "assumptions": ["Ideal switches that conduct both ways when on; no loss, no dead time; small ripple at both ports."],
        "limitations": ["A calculation on ideal elements, not a measurement."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v-high", type=float, default=24.0, help="voltage of the high-voltage port in V (default: %(default)s)")
    parser.add_argument("--duty", type=float, default=0.5, help="share of the period with the upper switch on (default: %(default)s)")
    parser.add_argument("--load", type=float, default=4.8, help="load resistance in Ohm (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=100e3, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=150e-6, help="L in H (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=100e-6, help="C in F (default: %(default)s)")
    parser.add_argument("--no-simulation", action="store_true", help="skip the time-stepping check")
    args = parser.parse_args()
    return analyse(args.v_high, args.duty, args.load, args.frequency, args.inductance, args.capacitance, simulate=not args.no_simulation)


if __name__ == "__main__":
    core.run_cli(main)
