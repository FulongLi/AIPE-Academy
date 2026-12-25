"""Lab - Measuring voltage, current and time: what a meter and an oscilloscope show of a signal, and why.

Purpose
    One waveform gives different numbers on different instruments, and each number is right
    for what the instrument does. The lab computes what a DC voltmeter, a true-RMS meter and an
    average-responding meter show, how much a meter's own resistance changes what it measures,
    what a shunt costs, what a sampling instrument makes of too few samples, and how the
    bandwidth of an instrument slows the edge it shows.

Inputs (SI units)
    --high               top level of the rectangular voltage, in V (default 24)
    --duty               share of the period at the top level (default 0.5)
    --frequency          its repetition frequency, and the frequency of the sampled sine, in Hz (default 100e3)
    --meter-resistance   input resistance of the voltmeter, in Ohm (default 10e6; assumed, describes no product)
    --shunt-resistance   resistance of the current shunt, in Ohm (default 10e-3; assumed, describes no product)
    --current            current through the shunt, in A (default 2.5)
    --ripple             peak-to-peak value of the triangular ripple the meters are tried on, in A (default 0.4)
    --sine-rms           RMS value of the sine the meters are tried on, in V (default 230)
    --edge               10 % to 90 % rise time of the edge shown to the instruments, in s (default 10e-9; assumed)

Assumptions
    Ideal rectangle, triangle and sine. The voltmeter is a resistance; the dividers are two
    equal resistors (1 MOhm each, and 1 kOhm each) on an ideal source. The average-responding
    meter removes the DC part, rectifies, averages and multiplies by the form factor of a sine.
    The instruments of 20 MHz and 200 MHz are first-order low-pass filters; the edge is a
    straight ramp. All of these are assumed figures and describe no product.

Outputs (JSON)
    readings             average, RMS and peak-to-peak value of the rectangle: three instruments, three numbers
    loading              the two dividers without and with the meter, and the error the meter makes
    shunt                voltage drop and dissipation of the shunt
    average_responding   what a rectify-and-average meter shows for a sine, a square wave and a triangle
    oscilloscope         the rectangle on a grid: divisions, and the period and amplitude read from them
    sampling             a sine sampled at a list of rates: samples per period, apparent frequency, the samples
    bandwidth            rise time and attenuation of a first-order instrument, and the edge as two instruments show it

Validation performed by the script
    Sampled averages and RMS values agree with the closed forms. The loaded divider computed
    directly agrees with its Thevenin equivalent. The samples of the sine are also samples of a
    sine at the apparent frequency. The 10 % to 90 % rise time found by stepping the low-pass
    filter agrees with tau ln 9, and the stepped answer to the ramp with its closed form. The
    script raises if one of these fails.

Limits
    A calculation on ideal shapes and assumed instruments, not a measurement.

Reproduce
    python labs/foundations/measurement_basics.py
    python labs/foundations/measurement_basics.py --meter-resistance 1e6
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402

MODEL = "aipe-academy-measurement-basics-1"
SAMPLES = 2000                       # points of one period of a waveform
TOLERANCE = 1e-6
DIVIDERS = (("high-resistance divider", 1e6), ("low-resistance divider", 1e3))  # two equal resistors of this value
FORM_FACTOR = math.pi / (2.0 * math.sqrt(2.0))   # RMS over the average of the magnitude, for a sine
SAMPLES_PER_PERIOD = (1.1, 1.25, 1.5, 2.5, 5.0, 10.0, 20.0)   # the steps of the lesson's figure, slowest sampling first
PERIODS_SHOWN = 10
CURVE_POINTS = 400
BANDWIDTHS = (20e6, 200e6)           # assumed instruments, in Hz
VOLTS_PER_DIVISION = 5.0
SECONDS_PER_DIVISION_IN_PERIODS = 0.2   # one division is this share of the period, so a period is five divisions
GRID = (10, 8)                       # divisions across and upwards
EDGE_POINTS = 240
FILTER_STEPS = 20000


def mean(values) -> float:
    return sum(values) / len(values)


def rms(values) -> float:
    return math.sqrt(sum(x * x for x in values) / len(values))


def agree(name: str, found: float, wanted: float, tolerance: float = TOLERANCE, scale: float | None = None) -> None:
    """Raise unless two values agree within the tolerance, relative to the wanted value or to a given scale."""
    if abs(found - wanted) > tolerance * (max(abs(wanted), 1e-12) if scale is None else scale):
        raise ValueError(f"validation failed: {name}: {found!r} against {wanted!r}")


def meter_reading(values) -> dict:
    """What an average-responding meter on its AC range shows, beside the true RMS value of the alternating part."""
    average = mean(values)
    alternating = [x - average for x in values]
    shown = FORM_FACTOR * mean([abs(x) for x in alternating])
    true = rms(alternating)
    return {"shown": shown, "true": true, "error": shown / true - 1.0}


def crossing(times: list[float], values: list[float], level: float) -> float:
    """The time at which a rising curve passes a level, between two points on a straight line."""
    for k in range(1, len(values)):
        if values[k - 1] < level <= values[k]:
            return times[k - 1] + (times[k] - times[k - 1]) * (level - values[k - 1]) / (values[k] - values[k - 1])
    raise ValueError("validation failed: the curve does not reach the level")


def ramp_response(t: float, tau: float, ramp: float) -> float:
    """A first-order low-pass filter answering a straight ramp from 0 to 1 that lasts `ramp` seconds."""
    if t <= 0.0:
        return 0.0
    if t <= ramp:
        return (t - tau * (1.0 - math.exp(-t / tau))) / ramp
    at_end = (ramp - tau * (1.0 - math.exp(-ramp / tau))) / ramp
    return 1.0 + (at_end - 1.0) * math.exp(-(t - ramp) / tau)


def instrument(bandwidth: float, edge: float, window: float) -> dict:
    tau = 1.0 / (2.0 * math.pi * bandwidth)
    # The step response, stepped (each step is exact for a constant input) and read at 10 % and 90 %.
    dt = 5.0 * tau / FILTER_STEPS
    decay = math.exp(-dt / tau)
    times, values, y = [0.0], [0.0], 0.0
    for k in range(1, FILTER_STEPS + 1):
        y = 1.0 + (y - 1.0) * decay
        times.append(k * dt)
        values.append(y)
    stepped = crossing(times, values, 0.9) - crossing(times, values, 0.1)
    own = tau * math.log(9.0)
    agree("rise time of the step response", stepped, own, 1e-4)
    # The ramp: the closed form against the same stepping with the ramp as input, then read at 10 % and 90 %.
    ramp = edge / 0.8
    span = ramp + 8.0 * tau
    dt = span / FILTER_STEPS
    times, values, y = [0.0], [0.0], 0.0
    for k in range(1, FILTER_STEPS + 1):
        u0, u1 = min((k - 1) * dt / ramp, 1.0), min(k * dt / ramp, 1.0)
        y = (y * (1.0 - 0.5 * dt / tau) + (dt / tau) * 0.5 * (u0 + u1)) / (1.0 + 0.5 * dt / tau)  # trapezoidal rule
        times.append(k * dt)
        values.append(y)
    for k in range(0, FILTER_STEPS + 1, FILTER_STEPS // 20):
        if abs(values[k] - ramp_response(times[k], tau, ramp)) > 1e-5:
            raise ValueError("validation failed: the stepped answer to the ramp leaves its closed form")
    closed = [ramp_response(t, tau, ramp) for t in times]
    shown = crossing(times, closed, 0.9) - crossing(times, closed, 0.1)
    rule = math.sqrt(edge * edge + own * own)
    gain = abs(1.0 / complex(1.0, 1.0))  # a sine at the bandwidth: f / B = 1
    return {
        "bandwidth": fc.q(bandwidth, "Hz"), "time_constant": fc.q(tau, "s"), "own_rise_time": fc.q(own, "s"),
        "rise_time_found_by_stepping": fc.q(stepped, "s"), "rise_time_times_bandwidth": fc.q(own * bandwidth, "1"),
        "gain_for_a_sine_at_the_bandwidth": fc.q(gain, "1"),
        "edge": fc.q(edge, "s"), "shown_rise_time_by_the_root_sum_of_squares": fc.q(rule, "s"),
        "shown_rise_time_of_the_straight_ramp": fc.q(shown, "s"),
        "rule_over_ramp": fc.q(rule / shown, "1"), "error_of_the_shown_rise_time": fc.q(rule / edge - 1.0, "1"),
        "curve": [{"time": fc.q(window * k / EDGE_POINTS, "s"), "shown": fc.q(ramp_response(window * k / EDGE_POINTS, tau, ramp), "1")}
                  for k in range(EDGE_POINTS + 1)],
    }


def analyse(high: float = 24.0, duty: float = 0.5, frequency: float = 100e3, meter_resistance: float = 10e6,
            shunt_resistance: float = 10e-3, current: float = 2.5, ripple: float = 0.4, sine_rms: float = 230.0,
            edge: float = 10e-9) -> dict:
    high = fc.positive("high", high)
    duty = fc.positive("duty", duty)
    if duty >= 1.0:
        raise ValueError(f"duty must be below 1, got {duty!r}")
    f = fc.positive("frequency", frequency)
    r_meter = fc.positive("meter resistance", meter_resistance)
    r_shunt = fc.positive("shunt resistance", shunt_resistance)
    current = fc.positive("current", current)
    ripple = fc.positive("ripple", ripple)
    sine_rms = fc.positive("sine RMS value", sine_rms)
    edge = fc.positive("edge", edge)
    period = 1.0 / f

    # ---- the rectangle: three instruments, three numbers
    rectangle = [high if (k + 0.5) / SAMPLES < duty else 0.0 for k in range(SAMPLES)]
    average, total_rms = mean(rectangle), rms(rectangle)
    agree("average of the rectangle", average, duty * high, 1e-3, high)
    agree("mean square of the rectangle", total_rms ** 2, duty * high * high, 1e-3, high * high)
    alternating_rms = high * math.sqrt(duty * (1.0 - duty))
    agree("mean squares", average ** 2 + alternating_rms ** 2, total_rms ** 2, 1e-3, high * high)
    average, total_rms = duty * high, math.sqrt(duty) * high

    # ---- loading: the meter is a resistance in parallel with what it measures
    loading = []
    for name, each in DIVIDERS:
        unloaded = high * each / (each + each)
        lower = each * r_meter / (each + r_meter)
        loaded = high * lower / (each + lower)
        thevenin = each * each / (each + each)
        agree("loaded divider", loaded, unloaded * r_meter / (r_meter + thevenin))
        loading.append({
            "name": name, "upper_resistor": fc.q(each, "Ohm"), "lower_resistor": fc.q(each, "Ohm"),
            "resistance_seen_by_the_meter": fc.q(thevenin, "Ohm"), "voltage_without_the_meter": fc.q(unloaded, "V"),
            "voltage_with_the_meter": fc.q(loaded, "V"), "error": fc.q(loaded / unloaded - 1.0, "1"),
        })

    # ---- the shunt: a small resistance in series
    drop = current * r_shunt
    shunt = {"resistance": fc.q(r_shunt, "Ohm"), "current": fc.q(current, "A"), "voltage_drop": fc.q(drop, "V"),
             "dissipation": fc.q(current * current * r_shunt, "W")}
    agree("dissipation of the shunt", drop * current, current * current * r_shunt)

    # ---- an average-responding meter on three waveforms
    sine_peak = sine_rms * math.sqrt(2.0)
    waves = {
        "sine": [sine_peak * math.sin(2.0 * math.pi * (k + 0.5) / SAMPLES) for k in range(SAMPLES)],
        "square wave": rectangle,
        "triangle": [ripple * (abs(2.0 * (k + 0.5) / SAMPLES - 1.0) - 0.5) for k in range(SAMPLES)],
    }
    closed = {
        "sine": (sine_rms, sine_rms * 2.0 * math.sqrt(2.0) / math.pi),
        "square wave": (alternating_rms, 2.0 * high * duty * (1.0 - duty)),
        "triangle": (ripple / (2.0 * math.sqrt(3.0)), ripple / 4.0),
    }
    units = {"sine": "V", "square wave": "V", "triangle": "A"}
    meters = []
    for name, values in waves.items():
        sampled = meter_reading(values)
        true, magnitude = closed[name]
        peak = max(abs(x) for x in values)
        agree(f"mean square of the alternating part of the {name}", sampled["true"] ** 2, true ** 2, 2e-3, peak * peak)
        agree(f"reading for the {name}", sampled["shown"], FORM_FACTOR * magnitude, 2e-3, peak)
        shown = FORM_FACTOR * magnitude
        centre = mean(values)
        meters.append({
            "name": name, "true_rms_of_the_alternating_part": fc.q(true, units[name]),
            "average_of_the_magnitude": fc.q(magnitude, units[name]), "shown": fc.q(shown, units[name]),
            "error": fc.q(shown / true - 1.0, "1"), "crest_factor": fc.q(max(abs(x - centre) for x in values) / true, "1"),
            "curve": [{"phase": fc.q((k + 0.5) / SAMPLES, "1"), "value": fc.q(values[k] - centre, units[name])}
                      for k in range(0, SAMPLES, SAMPLES // 100)],
        })

    # ---- the oscilloscope: the rectangle on a grid
    time_per_division = SECONDS_PER_DIVISION_IN_PERIODS * period
    divisions_high = high / VOLTS_PER_DIVISION
    divisions_per_period = period / time_per_division
    oscilloscope = {
        "volts_per_division": fc.q(VOLTS_PER_DIVISION, "V"), "time_per_division": fc.q(time_per_division, "s"),
        "divisions_across": GRID[0], "divisions_upwards": GRID[1],
        "divisions_from_bottom_to_top_of_the_waveform": fc.q(divisions_high, "1"),
        "divisions_from_one_rising_edge_to_the_next": fc.q(divisions_per_period, "1"),
        "amplitude_read": fc.q(divisions_high * VOLTS_PER_DIVISION, "V"),
        "period_read": fc.q(divisions_per_period * time_per_division, "s"),
        "frequency_read": fc.q(1.0 / (divisions_per_period * time_per_division), "Hz"),
        "trigger": {"edge": "rising", "level": fc.q(high / 2.0, "V"), "divisions_from_the_left": fc.q(1.0, "1")},
        "time_shown": fc.q(GRID[0] * time_per_division, "s"),
    }
    agree("period read from the grid", oscilloscope["period_read"]["value"], period)

    # ---- sampling: a sine at the frequency, sampled at a list of rates
    window = PERIODS_SHOWN * period
    steps = []
    for per_period in SAMPLES_PER_PERIOD:
        rate = per_period * f
        nearest = round(f / rate)
        offset = f - nearest * rate
        apparent, sign = abs(offset), (1.0 if offset > 0.0 else -1.0)
        count = int(math.floor(window * rate + 1e-9)) + 1
        samples = []
        for k in range(count):
            t = k / rate
            value = math.sin(2.0 * math.pi * f * t)
            if abs(value - sign * math.sin(2.0 * math.pi * apparent * t)) > 1e-7:
                raise ValueError("validation failed: the samples do not lie on a sine at the apparent frequency")
            samples.append({"time": fc.q(t, "s"), "value": fc.q(value, "1")})
        steps.append({
            "samples_per_period": fc.q(per_period, "1"), "sample_rate": fc.q(rate, "Hz"),
            "apparent_frequency": fc.q(apparent, "Hz"), "apparent_period": fc.q(1.0 / apparent, "s"),
            "frequency_is_shown_right": per_period > 2.0, "apparent_sine_is_inverted": sign < 0.0,
            "samples": samples,
        })
        if steps[-1]["frequency_is_shown_right"] != (abs(apparent - f) < 1e-6 * f):
            raise ValueError("validation failed: more than two samples per period must show the frequency right")
    sampling = {
        "signal_frequency": fc.q(f, "Hz"), "window": fc.q(window, "s"),
        "least_sample_rate_for_the_frequency": fc.q(2.0 * f, "Hz"),
        "signal": [{"time": fc.q(window * k / CURVE_POINTS, "s"), "value": fc.q(math.sin(2.0 * math.pi * f * window * k / CURVE_POINTS), "1")}
                   for k in range(CURVE_POINTS + 1)],
        "against_sample_rate": steps,
    }

    # ---- bandwidth and rise time
    edge_window = 6.0 * edge
    ramp = edge / 0.8
    bandwidth = {
        "rise_time_times_bandwidth": fc.q(math.log(9.0) / (2.0 * math.pi), "1"),
        "gain_for_a_sine_at_the_bandwidth": fc.q(1.0 / math.sqrt(2.0), "1"),
        "edge": fc.q(edge, "s"), "ramp_from_zero_to_full": fc.q(ramp, "s"),
        "edge_curve": [{"time": fc.q(edge_window * k / EDGE_POINTS, "s"), "value": fc.q(min(edge_window * k / EDGE_POINTS / ramp, 1.0), "1")}
                       for k in range(EDGE_POINTS + 1)],
        "instruments": [instrument(b, edge, edge_window) for b in BANDWIDTHS],
    }

    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"high": fc.q(high, "V"), "duty": fc.q(duty, "1"), "frequency": fc.q(f, "Hz"), "period": fc.q(period, "s"),
                   "meter_resistance": fc.q(r_meter, "Ohm"), "shunt_resistance": fc.q(r_shunt, "Ohm"), "current": fc.q(current, "A"),
                   "ripple_peak_to_peak": fc.q(ripple, "A"), "sine_rms": fc.q(sine_rms, "V"), "edge": fc.q(edge, "s")},
        "readings": {
            "dc_voltmeter": fc.q(average, "V"), "true_rms_meter_with_the_dc_part": fc.q(total_rms, "V"),
            "true_rms_meter_on_its_ac_range": fc.q(alternating_rms, "V"),
            "oscilloscope": {"low": fc.q(0.0, "V"), "high": fc.q(high, "V"), "peak_to_peak": fc.q(high, "V"),
                             "period": fc.q(period, "s"), "time_at_the_high_level": fc.q(duty * period, "s")},
        },
        "loading": loading,
        "shunt": shunt,
        "average_responding": {"form_factor_of_a_sine": fc.q(FORM_FACTOR, "1"), "waveforms": meters},
        "oscilloscope": oscilloscope,
        "sampling": sampling,
        "bandwidth": bandwidth,
        "assumptions": ["Ideal rectangle, triangle and sine; the meter is a resistance; the instruments are first-order low-pass "
                        "filters and the edge a straight ramp. The meter, the shunt, the instruments and the edge are assumed "
                        "figures and describe no product."],
        "limitations": ["Ideal shapes and assumed instruments: a calculation, not a measurement."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--high", type=float, default=24.0, help="top level of the rectangle in V (default: %(default)s)")
    parser.add_argument("--duty", type=float, default=0.5, help="share of the period at the top level (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=100e3, help="in Hz (default: %(default)s)")
    parser.add_argument("--meter-resistance", type=float, default=10e6, help="in Ohm (default: %(default)s)")
    parser.add_argument("--shunt-resistance", type=float, default=10e-3, help="in Ohm (default: %(default)s)")
    parser.add_argument("--current", type=float, default=2.5, help="through the shunt, in A (default: %(default)s)")
    parser.add_argument("--ripple", type=float, default=0.4, help="peak to peak, in A (default: %(default)s)")
    parser.add_argument("--sine-rms", type=float, default=230.0, help="in V (default: %(default)s)")
    parser.add_argument("--edge", type=float, default=10e-9, help="10 %% to 90 %% rise time in s (default: %(default)s)")
    a = parser.parse_args()
    return analyse(a.high, a.duty, a.frequency, a.meter_resistance, a.shunt_resistance, a.current, a.ripple, a.sine_rms, a.edge)


if __name__ == "__main__":
    fc.run_cli(main)
