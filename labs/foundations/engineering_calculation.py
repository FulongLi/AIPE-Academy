"""Lab - Python for engineering calculations: one calculation written so that it can be trusted.

Purpose
    The calculation of this lab is small on purpose: the ripple of the inductor current and of
    the capacitor voltage of a step-down converter. What the lab shows is the form every lab
    of this course has: givens in SI units, a function with named arguments, a result that
    names its units, and checks that stop a wrong result. The function `ripple` below is the
    whole calculation; the rest of the file looks at it from several sides.

Inputs (SI units)
    --v-in          input voltage in V (default 24)
    --v-out         output voltage in V, below the input voltage (default 12)
    --inductance    L in H (default 150e-6)
    --capacitance   C in F (default 100e-6)
    --resistance    load resistor in Ohm (default 4.8)
    --frequency     switching frequency in Hz (default 100e3)
    --plot          also draw the ripple against the switching frequency with matplotlib,
                    if it is installed; --out FILE saves the drawing instead of showing it

Assumptions
    Ideal switches that conduct both ways, ideal inductor and capacitor, a steady state that
    repeats every period, and a capacitor voltage that changes little within a period.

Outputs (JSON)
    operating_point   duty cycle, period, output current and power
    ripple            current ripple, voltage ripple, peak and valley of the inductor current
    checks            volt-second balance, charge balance, power balance and a limiting case
    wrong_formula     a variant with one mistake, and the message of the check that refuses it
    prefix_mistake    the ripple with the inductance entered a thousand times too large or small
    calls             the function called with other arguments
    floating_point    0.1 + 0.2, and the error of adding one period many times
    against_frequency the ripple and the current waveform for a list of switching frequencies
                      (the steps of the lesson's figure)

Validation performed by the script
    The rise and the fall of the current in one period must be equal; the charge found by
    summing the capacitor current numerically must give the closed-form voltage ripple; the
    power from the source must equal the power in the load; at a thousand times the switching
    frequency the ripple must be a thousandth. The script raises if one of them fails.

Limits
    A calculation on ideal elements, not a measurement.

Reproduce
    python labs/foundations/engineering_calculation.py
    python labs/foundations/engineering_calculation.py --frequency 200e3
    python labs/foundations/engineering_calculation.py --inductance 150e-3
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402

MODEL = "aipe-academy-engineering-calculation-1"
MILLI, MICRO, KILO = 1e-3, 1e-6, 1e3
FREQUENCIES = (25e3, 50e3, 75e3, 100e3, 150e3, 200e3, 300e3, 400e3)  # Hz: the steps of the lesson's figure
WINDOW = 1.0 / min(FREQUENCIES)   # seconds of the current waveform given for every frequency
ADDITIONS = (100, 1000, 10000, 100000, 1000000)
SAMPLES_PER_SLOPE = 200           # even: the zero crossings of the capacitor current fall on samples
TOLERANCE = 1e-9


def ripple(v_in=24.0, v_out=12.0, inductance=150e-6, capacitance=100e-6, frequency=100e3):
    """Peak-to-peak ripple of the inductor current and of the capacitor voltage."""
    if not all(math.isfinite(x) and x > 0 for x in (v_in, v_out, inductance, capacitance, frequency)):
        raise ValueError("every input must be positive and finite")
    if v_out >= v_in:
        raise ValueError("the output voltage must be below the input voltage")
    duty = v_out / v_in
    rise = (v_in - v_out) * duty / (inductance * frequency)
    fall = v_out * (1.0 - duty) / (inductance * frequency)
    assert math.isclose(rise, fall), f"balance broken: up {rise:.3g} A, down {fall:.3g} A"
    return {"current_ripple": {"value": rise, "unit": "A"},
            "voltage_ripple": {"value": rise / (8.0 * frequency * capacitance), "unit": "V"}}


def ripple_with_a_mistake(v_in=24.0, v_out=12.0, inductance=150e-6, capacitance=100e-6, frequency=100e3):
    """The same calculation with one mistake: the rise is taken over the whole period, not over the on-time."""
    duty = v_out / v_in
    rise = (v_in - v_out) / (inductance * frequency)
    fall = v_out * (1.0 - duty) / (inductance * frequency)
    assert math.isclose(rise, fall), f"balance broken: up {rise:.3g} A, down {fall:.3g} A"
    return {"current_ripple": {"value": rise, "unit": "A"},
            "voltage_ripple": {"value": rise / (8.0 * frequency * capacitance), "unit": "V"}}


def capacitor_charge(swing: float, duty: float, period: float) -> float:
    """Charge in C that the ripple current puts on the capacitor and takes off again, found by summing.

    The capacitor carries the inductor current less its average: a triangle of the given swing around zero. The
    trapezoidal sum over the samples is exact for straight pieces; the result is the largest less the smallest
    accumulated charge."""
    charge, low, high = 0.0, 0.0, 0.0
    for start, end, span in ((-swing / 2.0, swing / 2.0, duty * period), (swing / 2.0, -swing / 2.0, (1.0 - duty) * period)):
        step = span / SAMPLES_PER_SLOPE
        for k in range(SAMPLES_PER_SLOPE):
            a = start + (end - start) * k / SAMPLES_PER_SLOPE
            b = start + (end - start) * (k + 1) / SAMPLES_PER_SLOPE
            charge += 0.5 * (a + b) * step
            low, high = min(low, charge), max(high, charge)
    if abs(charge) > TOLERANCE * swing * period:
        raise ArithmeticError("the capacitor current does not average to zero over a period")
    return high - low


def waveform(valley: float, swing: float, duty: float, period: float) -> list[dict]:
    """The corners of the inductor current from a valley at time zero to the end of the window.

    The time of a corner is a product, a whole number of periods plus the on-time, never a sum of many pieces."""
    points, k = [(0.0, valley)], 1
    while points[-1][0] < WINDOW * (1.0 - 1e-12):
        time = (k // 2) * period + (duty * period if k % 2 else 0.0)
        target = valley + swing if k % 2 else valley
        if time > WINDOW * (1.0 + 1e-12):  # the window ends inside this piece
            share = (WINDOW - points[-1][0]) / (time - points[-1][0])
            time, target = WINDOW, points[-1][1] + (target - points[-1][1]) * share
        points.append((time, target))
        k += 1
    return [{"time": fc.q(t, "s"), "current": fc.q(i, "A")} for t, i in points]


def accumulation(step: float) -> list[dict]:
    """Add one step again and again, and compare the sum with the product it should be."""
    rows, total, done = [], 0.0, 0
    for additions in ADDITIONS:
        while done < additions:
            total += step
            done += 1
        exact = additions * step
        rows.append({"additions": additions, "accumulated": fc.q(total, "s"), "product": fc.q(exact, "s"),
                     "relative_error": fc.q(abs(total - exact) / exact, "1")})
    return rows


def analyse(v_in: float = 24.0, v_out: float = 12.0, inductance: float = 150e-6, capacitance: float = 100e-6,
            resistance: float = 4.8, frequency: float = 100e3) -> dict:
    v_in, v_out = fc.positive("v_in", v_in), fc.positive("v_out", v_out)
    inductance, capacitance = fc.positive("inductance", inductance), fc.positive("capacitance", capacitance)
    resistance, frequency = fc.positive("resistance", resistance), fc.positive("frequency", frequency)
    if v_out >= v_in:
        raise ValueError(f"v_out must be below v_in ({v_in!r} V), got {v_out!r}")

    def swings(**changed) -> tuple[float, float]:
        given = {"v_in": v_in, "v_out": v_out, "inductance": inductance, "capacitance": capacitance, "frequency": frequency}
        result = ripple(**{**given, **changed})
        return result["current_ripple"]["value"], result["voltage_ripple"]["value"]

    duty, period, load_current = v_out / v_in, 1.0 / frequency, v_out / resistance
    current_ripple, voltage_ripple = swings()

    # Checks. Each compares two routes to the same quantity and stops the script when they part.
    fall = v_out * (1.0 - duty) * period / inductance
    charge = capacitor_charge(current_ripple, duty, period)
    if not math.isclose(charge / capacitance, voltage_ripple, rel_tol=TOLERANCE):
        raise ArithmeticError("the summed capacitor charge does not give the closed-form voltage ripple")
    power_in, power_out = v_in * duty * load_current, v_out * v_out / resistance
    if not math.isclose(power_in, power_out, rel_tol=TOLERANCE):
        raise ArithmeticError("the power from the source is not the power in the load")
    far_faster = swings(frequency=1000.0 * frequency)[0]
    if not math.isclose(1000.0 * far_faster, current_ripple, rel_tol=TOLERANCE):
        raise ArithmeticError("the ripple does not fall in proportion as the switching frequency rises")

    try:
        ripple_with_a_mistake(v_in, v_out, inductance, capacitance, frequency)
        refused, message = False, ""
    except AssertionError as error:
        refused, message = True, f"AssertionError: {error}"
    if not refused:
        raise ArithmeticError("the balance did not refuse the wrong formula")

    against = []
    for f in sorted(set(FREQUENCIES) | {frequency}):
        di, dv = swings(frequency=f)
        against.append({
            "frequency": fc.q(f, "Hz"), "period": fc.q(1.0 / f, "s"), "current_ripple": fc.q(di, "A"),
            "peak_current": fc.q(load_current + di / 2.0, "A"), "valley_current": fc.q(load_current - di / 2.0, "A"),
            "ripple_share": fc.q(di / load_current, "1"), "voltage_ripple": fc.q(dv, "V"),
            "waveform": waveform(load_current - di / 2.0, di, duty, 1.0 / f),
        })

    calls = []
    for text, changed in (("ripple()", {}), ("ripple(frequency=200e3)", {"frequency": 200e3}),
                          ("ripple(inductance=47e-6)", {"inductance": 47e-6})):
        di, dv = swings(**changed)
        calls.append({"call": text, "current_ripple": fc.q(di, "A"), "voltage_ripple": fc.q(dv, "V")})

    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"v_in": fc.q(v_in, "V"), "v_out": fc.q(v_out, "V"), "inductance": fc.q(inductance, "H"),
                   "capacitance": fc.q(capacitance, "F"), "resistance": fc.q(resistance, "Ohm"), "frequency": fc.q(frequency, "Hz")},
        "operating_point": {"duty": fc.q(duty, "1"), "period": fc.q(period, "s"), "on_time": fc.q(duty * period, "s"),
                            "output_current": fc.q(load_current, "A"), "power": fc.q(power_out, "W")},
        "ripple": {"current_ripple": fc.q(current_ripple, "A"), "voltage_ripple": fc.q(voltage_ripple, "V"),
                   "peak_current": fc.q(load_current + current_ripple / 2.0, "A"),
                   "valley_current": fc.q(load_current - current_ripple / 2.0, "A"),
                   "ripple_share": fc.q(current_ripple / load_current, "1")},
        "checks": {
            "volt_second_balance": {"rise": fc.q(current_ripple, "A"), "fall": fc.q(fall, "A"),
                                    "residual": fc.q(abs(current_ripple - fall), "A")},
            "charge_balance": {"charge_summed": fc.q(charge, "C"), "voltage_ripple_from_the_sum": fc.q(charge / capacitance, "V"),
                               "residual": fc.q(abs(charge / capacitance - voltage_ripple), "V")},
            "power_balance": {"from_the_source": fc.q(power_in, "W"), "in_the_load": fc.q(power_out, "W"),
                              "residual": fc.q(abs(power_in - power_out), "W")},
            "limiting_case": {"frequency": fc.q(1000.0 * frequency, "Hz"), "current_ripple": fc.q(far_faster, "A")},
        },
        "wrong_formula": {"mistake": "the rise of the current is taken over the whole period, not over the on-time",
                          "rise": fc.q((v_in - v_out) * period / inductance, "A"), "fall": fc.q(fall, "A"),
                          "refused": refused, "message": message},
        "prefix_mistake": [{"factor": factor, "inductance": fc.q(inductance * factor, "H"),
                            "current_ripple": fc.q(swings(inductance=inductance * factor)[0], "A")}
                           for factor in (1000.0, 1.0, 0.001)],
        "calls": calls,
        "floating_point": {
            "sum": {"expression": "0.1 + 0.2", "printed": repr(0.1 + 0.2), "equal_to_0.3": 0.1 + 0.2 == 0.3,
                    "close_to_0.3": math.isclose(0.1 + 0.2, 0.3)},
            "significant_digits": fc.q(sys.float_info.mant_dig * math.log10(2.0), "1"),
            "relative_rounding_of_one_operation": fc.q(sys.float_info.epsilon / 2.0, "1"),
            "accumulation": {"step": fc.q(period, "s"), "rows": accumulation(period)},
        },
        "against_frequency": against,
        "window": fc.q(WINDOW, "s"),
        "assumptions": ["Ideal switches that conduct both ways, ideal inductor and capacitor, a steady state that repeats "
                        "every period, and a capacitor voltage that changes little within a period."],
        "limitations": fc.LIMITATIONS,
    }


def plot(result: dict, out: str | None) -> None:
    """Draw the ripple against the switching frequency; without matplotlib say so and leave the numbers as they are."""
    try:
        import matplotlib
        if out:
            matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed: the numbers printed are the result. "
              "Install it with 'python -m pip install matplotlib' to use --plot.", file=sys.stderr)
        return
    rows = result["against_frequency"]
    fig, axis = plt.subplots(figsize=(7, 4), constrained_layout=True)
    axis.plot([row["frequency"]["value"] / KILO for row in rows], [row["current_ripple"]["value"] for row in rows], marker="o")
    axis.set_xlabel("switching frequency (kHz)")
    axis.set_ylabel("ripple of the inductor current (A)")
    axis.grid(True, linewidth=0.5)
    if out:
        fig.savefig(out, dpi=150)
        print(f"figure saved to {out}", file=sys.stderr)
    else:
        plt.show()


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v-in", type=float, default=24.0, help="input voltage in V (default: %(default)s)")
    parser.add_argument("--v-out", type=float, default=12.0, help="output voltage in V (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=150e-6, help="L in H (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=100e-6, help="C in F (default: %(default)s)")
    parser.add_argument("--resistance", type=float, default=4.8, help="load resistor in Ohm (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=100e3, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--plot", action="store_true", help="draw the ripple against frequency with matplotlib, if installed")
    parser.add_argument("--out", default=None, help="with --plot: save the drawing to this file instead of opening a window")
    args = parser.parse_args()
    result = analyse(args.v_in, args.v_out, args.inductance, args.capacitance, args.resistance, args.frequency)
    if args.plot:
        plot(result, args.out)
    return result


if __name__ == "__main__":
    fc.run_cli(main)
