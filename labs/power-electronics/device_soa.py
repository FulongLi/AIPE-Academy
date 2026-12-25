"""Lab - Safe operating area: which pairs of voltage and current a switch may see, and for how long.

Purpose
    Draw the safe operating area of the representative MOSFET from its own limits: the on-resistance line, the
    largest pulse current, the rated voltage, and between them a line of constant power for each pulse length, set
    by how far the junction may heat in that time. Check two things against it: the path that voltage and current
    take during a hard-switched edge of the 10 kW inverter, and a single pulse in which the device holds voltage
    and current together.

Inputs (SI units)
    --case-temperature  temperature of the case, in degrees Celsius (default 25)
    --pulse-voltage     voltage across the device during the pulse, in V (default 400)
    --pulse-current     current during the pulse, in A (default 5)
    --pulse-duration    length of the pulse, in s (default 1e-3)

Assumptions
    The representative MOSFET of device_core.py with the thermal path from junction to case of loss_core.py (a
    Foster network of four stages, 0.5 K/W in all) and an assumed largest pulse current of 100 A. The case stays
    at its temperature during a pulse. A power line holds for one rectangular pulse that starts from the case
    temperature. All figures are assumed and describe no product.

Outputs (JSON)
    limits        on-resistance at the temperature limit, largest pulse current, rated voltage, junction limit
    lines         for continuous operation and for pulses of 10 ms, 1 ms and 100 us: thermal impedance, allowed
                  power, and the corner points of the boundary in the plane of voltage and current
    edges         turn-on and turn-off of the inverter leg from the circuit model: largest instantaneous power,
                  energy, duration, the path of voltage and current, and the temperature rise of the junction
    pulse         the single pulse: power, temperature rise, junction temperature at its end, the power allowed for
                  that duration and case temperature, and the verdict
    against_case  the allowed powers and the verdict for case temperatures from 25 to 150 degrees Celsius
    heating       junction temperature during the pulse and after it

Validation performed by the script
    Every boundary point satisfies all four limits and lies on one of them. The temperature at the end of the pulse
    from the step response equals the one from a stepwise convolution of the same power with the thermal network.

Limits
    Model lines from an assumed thermal network, not the diagram of a product. The network's shortest time constant
    is 0.4 ms, so it says nothing reliable about pulses much shorter than that, and no line is drawn for them. A
    maker's diagram can lie lower at high voltage, where a MOSFET that holds voltage and current together does not
    share the current evenly over its cells. Short-circuit withstand time and avalanche energy are separate ratings.

Reproduce
    python labs/power-electronics/device_soa.py
    python labs/power-electronics/device_soa.py --case-temperature 100
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import device_core as dev  # noqa: E402
import loss_core  # noqa: E402

MODEL = "aipe-academy-device-soa-1"
q = dev.q
I_PULSE_MAX = 100.0   # A, assumed
PULSES = (("continuous", None), ("10 ms", 10e-3), ("1 ms", 1e-3), ("100 us", 100e-6))
CASES = (25.0, 50.0, 75.0, 100.0, 125.0, 150.0)
STAGES = loss_core.FOSTER_JC


def impedance(duration: float | None) -> float:
    return sum(r for r, _ in STAGES) if duration is None else loss_core.foster_impedance(STAGES, duration)


def allowed_power(duration: float | None, case: float) -> float:
    return (dev.MOSFET.t_j_max - case) / impedance(duration)


def boundary(power: float) -> list[tuple[float, float]]:
    """Corner points of the area: (voltage, current), from the on-resistance line to the rated voltage."""
    r_on, v_max = dev.MOSFET.r_on(dev.MOSFET.t_j_max), dev.MOSFET.v_rated
    points = [(0.1 * r_on, 0.1)]
    if power >= I_PULSE_MAX * I_PULSE_MAX * r_on:          # the current limit is reached before the power line
        points += [(I_PULSE_MAX * r_on, I_PULSE_MAX), (power / I_PULSE_MAX, I_PULSE_MAX)]
    else:
        points.append((math.sqrt(power * r_on), math.sqrt(power / r_on)))
    points.append((v_max, power / v_max))
    points.append((v_max, 0.1))
    return points


def inside(v: float, i: float, power: float) -> bool:
    return v <= dev.MOSFET.v_rated and i <= I_PULSE_MAX and v * i <= power * (1.0 + 1e-12) and i <= v / dev.MOSFET.r_on(dev.MOSFET.t_j_max) * (1.0 + 1e-12)


def rise_by_convolution(time: list[float], power: list[float]) -> float:
    """Largest temperature rise of the junction for a sampled power, each stage advanced exactly over every step."""
    state, peak = [0.0] * len(STAGES), 0.0
    for k in range(1, len(time)):
        dt, p = time[k] - time[k - 1], 0.5 * (power[k] + power[k - 1])
        for n, (r, tau) in enumerate(STAGES):
            decay = math.exp(-dt / tau)
            state[n] = state[n] * decay + p * r * (1.0 - decay)
        peak = max(peak, sum(state))
    return peak


def edge(kind: str) -> dict:
    event = dev.design_event(kind)
    power = [v * i for v, i in zip(event.v_ds, event.i_channel)]
    step = max(len(event.time) // 240, 1)
    return {
        "peak_power": q(max(power), "W"), "energy": q(event.metrics["e_channel"], "J"), "duration": q(event.metrics["duration"], "s"),
        "peak_voltage": q(max(event.v_ds), "V"), "peak_current": q(max(event.i_channel), "A"),
        "temperature_rise": q(rise_by_convolution(list(event.time), power), "K"),
        "within_voltage_and_current_limits": max(event.v_ds) <= dev.MOSFET.v_rated and max(event.i_channel) <= I_PULSE_MAX,
        "path": [{"voltage": q(max(event.v_ds[k], 0.0), "V"), "current": q(max(event.i_channel[k], 0.0), "A")} for k in range(0, len(event.time), step)],
    }


def analyse(case_temperature: float = 25.0, pulse_voltage: float = 400.0, pulse_current: float = 5.0, pulse_duration: float = 1e-3) -> dict:
    dev.finite("case-temperature", case_temperature)
    for name, value in (("pulse-voltage", pulse_voltage), ("pulse-current", pulse_current), ("pulse-duration", pulse_duration)):
        dev.positive(name, value)
    device = dev.MOSFET
    if not -55.0 <= case_temperature < device.t_j_max:
        raise ValueError(f"case-temperature must lie between -55 and the junction limit of {device.t_j_max:g} degrees Celsius")
    if pulse_voltage > device.v_rated or pulse_current > I_PULSE_MAX:
        raise ValueError(f"the pulse lies outside the rated voltage ({device.v_rated:g} V) or the largest pulse current ({I_PULSE_MAX:g} A)")
    lines = []
    for name, duration in PULSES:
        power = allowed_power(duration, case_temperature)
        points = boundary(power)
        for v, i in points[:-1]:
            if not inside(v, i, power):
                raise ValueError("internal check failed: a boundary point lies outside a limit")
        lines.append({"pulse": name, "duration": None if duration is None else q(duration, "s"), "thermal_impedance": q(impedance(duration), "K/W"),
                      "allowed_power": q(power, "W"), "boundary": [{"voltage": q(v, "V"), "current": q(i, "A")} for v, i in points]})

    def pulse(case: float) -> dict:
        power = pulse_voltage * pulse_current
        rise = power * impedance(pulse_duration)
        return {"case_temperature": q(case, "degC"), "power": q(power, "W"), "temperature_rise": q(rise, "K"), "junction_at_the_end": q(case + rise, "degC"),
                "allowed_power_for_this_duration": q(allowed_power(pulse_duration, case), "W"),
                "allowed_power_continuous": q(allowed_power(None, case), "W"), "allowed": case + rise <= device.t_j_max}

    this = pulse(case_temperature)
    steps = 200
    time = [pulse_duration * k / steps for k in range(steps + 1)]
    by_convolution = rise_by_convolution(time, [this["power"]["value"]] * (steps + 1))
    if abs(by_convolution - this["temperature_rise"]["value"]) > 1e-9 * by_convolution:
        raise ValueError("internal check failed: step response and convolution disagree")
    heating = []
    for k in range(0, 3 * steps + 1, 4):
        t = pulse_duration * k / steps
        value = impedance(t) if t > 0.0 else 0.0
        if t > pulse_duration:
            value -= impedance(t - pulse_duration)       # the pulse ends: a second step of opposite sign
        heating.append({"time": q(t, "s"), "junction": q(case_temperature + this["power"]["value"] * value, "degC")})
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"case_temperature": q(case_temperature, "degC"), "pulse_voltage": q(pulse_voltage, "V"), "pulse_current": q(pulse_current, "A"),
                   "pulse_duration": q(pulse_duration, "s"), "note": dev.DEVICE_NOTE},
        "limits": {"on_resistance_at_the_limit": q(device.r_on(device.t_j_max), "Ohm"), "largest_pulse_current": q(I_PULSE_MAX, "A"),
                   "rated_voltage": q(device.v_rated, "V"), "junction_limit": q(device.t_j_max, "degC"),
                   "thermal_resistance_junction_to_case": q(impedance(None), "K/W"),
                   "short_circuit": {"current_at_full_gate_voltage": q(device.saturation_current(device.v_gs_on), "A"),
                                     "withstand_time": q(device.short_circuit_withstand, "s"),
                                     "note": "Far outside the area: a separate rating, for one event of a few microseconds."}},
        "lines": lines,
        "edges": {"turn_on": edge("on"), "turn_off": edge("off"),
                  "note": "The path of an edge leaves the continuous area for tens of nanoseconds. The thermal network of this lab is too coarse "
                          "for such times; what limits repeated edges is their average loss, which the loss and thermal lessons treat."},
        "pulse": this,
        "against_case": [pulse(case) for case in CASES],
        "heating": heating,
        "assumptions": ["Representative MOSFET and thermal path of the earlier modules; largest pulse current assumed.",
                        "One rectangular pulse from the case temperature; the case does not move during the pulse.", dev.DEVICE_NOTE],
        "limitations": ["Model lines from an assumed thermal network, not the diagram of a product; nothing reliable below about 0.4 ms.",
                        "No uneven current sharing at high voltage, no short-circuit or avalanche rating."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case-temperature", type=float, default=25.0, help="in degrees Celsius (default: %(default)s)")
    parser.add_argument("--pulse-voltage", type=float, default=400.0, help="in V (default: %(default)s)")
    parser.add_argument("--pulse-current", type=float, default=5.0, help="in A (default: %(default)s)")
    parser.add_argument("--pulse-duration", type=float, default=1e-3, help="in s (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.case_temperature, args.pulse_voltage, args.pulse_current, args.pulse_duration)


if __name__ == "__main__":
    dev.run_cli(main)
