#!/usr/bin/env python3
"""Maximum power point tracking on the array of the course plant: perturb and observe, incremental conductance,
and the two ways in which a tracker fails.

Purpose
-------
The boost converter of the plant sets the voltage of the array by its duty cycle. This lab follows a tracker that
perturbs that voltage in steps: how it climbs to the maximum power point, what its steady oscillation gives away,
where it settles when shade gives the array two maxima, and how far it strays while a cloud uncovers the array.

Inputs
------
    --step  V  size of the perturbation of the array voltage, 0.5 ... 50 (default: the 4 V of the design)

The array, the converter, the tracking period and the cloud are those of plant_design.py; the module is that of
pv_model.py; the shaded string is that of re_pv_string_shading.py. This lab restates none of their parameters.

Model
-----
    converter   ideal boost on a stiff bus: V_array = (1 - D) V_bus; it imposes each commanded voltage at once
    tracker     every period it changes the voltage by one step and measures voltage and current, without noise
    perturb and observe      keep the direction if the power rose, reverse it if the power fell
    incremental conductance  raise the voltage if dI/dV > -I/V, lower it otherwise (the same step and period)
    cloud       the going of the cloud of the synthetic day: the irradiance rises in a straight line over the edge,
                and the cell temperature follows the irradiance at once, as in plant_design.py; the tracker is
                started five times in different places of its oscillation, and the start that strays farthest counts

Assumptions
-----------
All parameters are representative and assumed, and the day is synthetic. The array responds instantly and the
converter has no dynamics, no ripple and no loss here. In the shade case one module of each string is at 500 W/m2.

Outputs
-------
JSON: the array at its maximum power point and the duty cycle; what a fixed resistance loses at half the light;
the climb from open circuit and the steady oscillation; conductance and incremental conductance; the shade case;
the cloud case; and all of these against the size of the step.

Validation
----------
The steady oscillation visits three voltages one step apart round the maximum; its loss grows with the square of
the step; incremental conductance takes the decisions of perturb and observe in steady light.

    python labs/renewable-energy/re_mppt_tracking.py
    python labs/renewable-energy/re_mppt_tracking.py --step 1
    python labs/renewable-energy/re_mppt_tracking.py --step 32

Standard library only. A simulation of an idealised tracker on an assumed array, not a measurement.
"""
from __future__ import annotations

import argparse
import bisect
import functools
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import pv_model  # noqa: E402
import re_pv_string_shading as strings  # noqa: E402
import inverter_core as core  # noqa: E402

q, positive = core.q, core.positive
MODEL = "aipe-academy-mppt-tracking-1"
STEPS = (1.0, 2.0, 4.0, 8.0, 16.0, 32.0)        # V: the steps of the interactive figure
STC_G, STC_T = pv_model.IRRADIANCE_STC, pv_model.TEMPERATURE_STC_C
N, STRINGS = plant.PV_MODULES_PER_STRING, plant.PV_STRINGS
PERIOD = plant.MPPT_PERIOD
EDGE = plant.CLOUD_EDGE                          # s
SHADE = strings.analyse()["inputs"]["shade"]["value"]   # W/m2 on the shaded module of each string: the case of that lesson
CLIMB_SECONDS = 12.0                             # s simulated from open circuit
CLOUD_WINDOW = (-10.0, 60.0)                     # s before and after the edge of the cloud begins to pass
SETTLED = 1.5                                    # steps: a steady oscillation stays within this of the maximum


def array_current(voltage: float, irradiance: float = STC_G, temperature: float = STC_T) -> float:
    """Current of the evenly lit array in A at an array voltage in V."""
    return STRINGS * pv_model.current_at_voltage(voltage / N, plant.PV_MODULE, irradiance, temperature)


@functools.lru_cache(maxsize=None)
def shaded_table() -> tuple[tuple[float, ...], tuple[float, ...]]:
    rows = sorted((voltage, current) for voltage, current, _ in strings.string_curve(SHADE, True))
    return tuple(row[0] for row in rows), tuple(row[1] for row in rows)


def shaded_array_current(voltage: float, irradiance: float = STC_G, temperature: float = STC_T) -> float:
    """Current in A of the array with one module of each string in shade: the string of the shading lab, read from its curve."""
    volts, amps = shaded_table()
    if voltage >= volts[-1]:
        return 0.0
    k = max(bisect.bisect_right(volts, voltage), 1)
    share = (voltage - volts[k - 1]) / (volts[k] - volts[k - 1])
    return STRINGS * (amps[k - 1] + share * (amps[k] - amps[k - 1]))


def cloud_conditions(seconds: float) -> tuple[float, float]:
    """Irradiance (W/m2) and cell temperature (degC) at a time counted from the moment the cloud begins to go."""
    hour = plant.CLOUD[1] + seconds / 3600.0
    sun = plant.irradiance(hour, cloud=True)
    return sun, plant.cell_temperature(sun, plant.ambient(hour))


def steady_conditions(seconds: float) -> tuple[float, float]:
    return STC_G, STC_T


def track(step: float, start: float, begin: float, seconds: float, conditions=steady_conditions, method: str = "perturb-and-observe",
          current=array_current, first: float | None = None) -> list[tuple[float, float, float]]:
    """The tracker's samples (time in s, array voltage in V, array power in W), one per period.

    `first` is the direction of the first step (+1 up, -1 down); left out, the tracker steps down from near open circuit and up otherwise."""
    voltage = start
    amps = current(voltage, *conditions(begin))
    power = voltage * amps
    direction = first if first is not None else (-1.0 if start > 0.9 * N * plant.PV_MODULE["v_oc_stc"] else 1.0)
    out = [(begin, voltage, power)]
    for k in range(1, round(seconds / PERIOD) + 1):
        time = begin + k * PERIOD
        new = voltage + direction * step
        new_amps = current(new, *conditions(time))
        new_power = new * new_amps
        if method == "perturb-and-observe":
            if new_power < power:
                direction = -direction
        else:   # incremental conductance: left of the maximum dI/dV > -I/V
            direction = 1.0 if (new_amps - amps) / (new - voltage) > -new_amps / new else -1.0
        voltage, amps, power = new, new_amps, new_power
        out.append((time, voltage, power))
    return out


@functools.lru_cache(maxsize=None)
def cloud_maximum() -> tuple[tuple[float, float, float], ...]:
    """The true maximum power point through the cloud window, once a second: (time, voltage, power)."""
    rows = []
    for second in range(round(CLOUD_WINDOW[0]), round(CLOUD_WINDOW[1]) + 2):
        point = plant.array_point(*cloud_conditions(float(second)))
        rows.append((float(second), point["v_mp"], point["p_mp"]))
    return tuple(rows)


def maximum_at(seconds: float) -> tuple[float, float]:
    rows = cloud_maximum()
    k = min(max(int(math.floor(seconds - rows[0][0])), 0), len(rows) - 2)
    share = seconds - rows[k][0]
    return rows[k][1] + share * (rows[k + 1][1] - rows[k][1]), rows[k][2] + share * (rows[k + 1][2] - rows[k][2])


def climb(step: float, current=array_current, method: str = "perturb-and-observe") -> dict:
    """From the open-circuit voltage at standard test conditions down to the maximum, and the steady oscillation there."""
    start = N * plant.PV_MODULE["v_oc_stc"]
    samples = track(step, start, 0.0, CLIMB_SECONDS, method=method, current=current)
    reversal = next(k for k in range(1, len(samples)) if samples[k][1] > samples[k - 1][1])   # the first step back up
    tail = samples[-round(2.0 / PERIOD):]
    mean = sum(power for _, _, power in tail) / len(tail)
    return {"start": q(start, "V"), "steps_to_the_first_reversal": reversal - 1, "time_to_the_first_reversal": q((reversal - 1) * PERIOD, "s"),
            "voltages_visited_in_steady_state": [q(x, "V") for x in sorted({round(voltage, 6) for _, voltage, _ in tail})],
            "mean_voltage": q(sum(voltage for _, voltage, _ in tail) / len(tail), "V"), "mean_power": q(mean, "W"), "samples": samples}


STARTS = ((0, 1.0), (1, 1.0), (2, 1.0), (3, 1.0), (0, -1.0))   # (periods later, direction of the first step)


@functools.lru_cache(maxsize=None)
def cloud(step: float, method: str = "perturb-and-observe") -> dict:
    """The tracker while the cloud of the synthetic day uncovers the array.

    Where the tracker stands in its oscillation when the edge arrives is chance, and how far it strays depends on
    it. The tracker is therefore started five times, each from the true maximum under the cloud: one to three
    periods later, and with its first step down instead of up. The start that strays farthest is the one reported."""
    worst = None
    for later, first in STARTS:
        begin = CLOUD_WINDOW[0] + later * PERIOD
        samples = track(step, maximum_at(begin)[0], begin, CLOUD_WINDOW[1] - begin, cloud_conditions, method, first=first)
        stray = max(abs(voltage - maximum_at(time)[0]) for time, voltage, _ in samples if 0.0 <= time <= EDGE)
        if worst is None or stray > worst[0]:
            worst = (stray, samples)
    stray, samples = worst
    late = [time for time, voltage, _ in samples if time >= EDGE and abs(voltage - maximum_at(time)[0]) > SETTLED * step]
    tail = [maximum_at(time)[1] - power for time, _, power in samples if time >= CLOUD_WINDOW[1] - 10.0]
    missed = sum((maximum_at(time)[1] - power) * PERIOD for time, _, power in samples if 0.0 <= time <= EDGE)
    return {"largest_distance_from_the_maximum_during_the_edge": q(stray, "V"), "largest_distance_in_steps": q(stray / step, "1"),
            "time_to_find_the_maximum_after_the_edge": q(late[-1] + PERIOD - EDGE if late else 0.0, "s"),
            "power_lost_in_steady_state": q(sum(tail) / len(tail), "W"), "energy_missed_during_the_edge": q(missed, "J"), "samples": samples}


def fixed_load() -> dict:
    """A resistance chosen for the maximum power point at standard test conditions, left in place at half the light."""
    full = plant.array_point()
    resistance = full["v_mp"] / full["i_mp"]
    half = 0.5 * STC_G
    low, high = 0.0, N * plant.PV_MODULE["v_oc_stc"]
    for _ in range(80):
        middle = 0.5 * (low + high)
        low, high = (middle, high) if array_current(middle, half) > middle / resistance else (low, middle)
    voltage = 0.5 * (low + high)
    best = plant.array_point(half)
    return {"resistance": q(resistance, "Ohm"), "irradiance": q(half, "W/m2"), "voltage": q(voltage, "V"), "power": q(voltage ** 2 / resistance, "W"),
            "maximum_power_there": q(best["p_mp"], "W"), "voltage_of_that_maximum": q(best["v_mp"], "V"),
            "share_of_the_maximum": q(voltage ** 2 / resistance / best["p_mp"], "1")}


def conductances(voltage: float) -> tuple[float, float]:
    """Conductance I/V and incremental conductance -dI/dV of the array in S at standard test conditions."""
    delta = 0.01
    return array_current(voltage) / voltage, -(array_current(voltage + delta) - array_current(voltage - delta)) / (2.0 * delta)


def row_for(step: float) -> dict:
    full = plant.array_point()
    steady = climb(step)
    passing = cloud(step)
    return {"step": q(step, "V"), "duty_cycle_step": q(step / plant.DC_BUS, "1"),
            "time_from_open_circuit": steady["time_to_the_first_reversal"],
            "power_lost_at_standard_test_conditions": q(full["p_mp"] - steady["mean_power"]["value"], "W"),
            "share_lost_at_standard_test_conditions": q(1.0 - steady["mean_power"]["value"] / full["p_mp"], "1"),
            **{name: passing[name] for name in passing if name != "samples"}}


def analyse(step: float = plant.MPPT_STEP) -> dict:
    positive("step", step)
    if not 0.5 <= step <= 50.0:
        raise ValueError(f"step must lie between 0.5 V and 50 V, got {step!r}")
    full = plant.array_point()
    steady = climb(step)
    other = climb(step, method="incremental-conductance")
    passing, passing_other = cloud(step), cloud(step, method="incremental-conductance")
    lost = full["p_mp"] - steady["mean_power"]["value"]
    # Shade: one module of each string at 500 W/m2, so the array is twice the string of the shading lab.
    shaded = strings.shaded_string(SHADE)["with_bypass_diodes"]
    trapped = climb(step, current=shaded_array_current)
    g, dg = conductances(full["v_mp"])
    if abs(g / dg - 1.0) > 1e-3:
        raise ValueError("internal check failed: at the maximum power point the incremental conductance is not the conductance")
    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"step": q(step, "V"), "period": q(PERIOD, "s"),
                   "note": "The array, the converter and the cloud of plant_design.py; every parameter is assumed and the day is synthetic."},
        "array": {"v_mp": q(full["v_mp"], "V"), "i_mp": q(full["i_mp"], "A"), "p_mp": q(full["p_mp"], "W"), "v_oc": q(full["v_oc"], "V"),
                  "dc_bus": q(plant.DC_BUS, "V"), "duty_cycle": q(1.0 - full["v_mp"] / plant.DC_BUS, "1"),
                  "duty_cycle_step": q(step / plant.DC_BUS, "1")},
        "fixed_load": fixed_load(),
        "climb": {**{name: value for name, value in steady.items() if name != "samples"},
                  "power_lost": q(lost, "W"), "share_lost": q(lost / full["p_mp"], "1"),
                  "trajectory": [{"time": q(time, "s"), "voltage": q(voltage, "V"), "power": q(power, "W")} for time, voltage, power in steady["samples"][:120]]},
        "incremental_conductance": {"conductance_at_the_maximum": q(g, "S"), "incremental_conductance_at_the_maximum": q(dg, "S"),
                                    "same_voltages_as_perturb_and_observe_in_steady_light":
                                        [x[1] for x in steady["samples"]] == [x[1] for x in other["samples"]],
                                    "largest_distance_from_the_maximum_during_the_edge":
                                        passing_other["largest_distance_from_the_maximum_during_the_edge"]},
        "shade": {"irradiance_on_one_module_of_each_string": q(SHADE, "W/m2"),
                  "largest_maximum": {"voltage": shaded["largest"]["voltage"], "power": q(STRINGS * shaded["largest"]["power"]["value"], "W")},
                  "second_maximum": {"voltage": shaded["second"]["voltage"], "power": q(STRINGS * shaded["second"]["power"]["value"], "W")},
                  "tracker_from_open_circuit": {"mean_voltage": trapped["mean_voltage"], "mean_power": trapped["mean_power"],
                                                "on_the_largest_maximum": abs(trapped["mean_voltage"]["value"] - shaded["largest"]["voltage"]["value"])
                                                < abs(trapped["mean_voltage"]["value"] - shaded["second"]["voltage"]["value"]),
                                                "power_left_unused": q(STRINGS * shaded["largest"]["power"]["value"] - trapped["mean_power"]["value"], "W")}},
        "cloud": {"edge": q(EDGE, "s"), "irradiance_before": q(cloud_conditions(CLOUD_WINDOW[0])[0], "W/m2"),
                  "irradiance_after": q(cloud_conditions(EDGE + 1.0)[0], "W/m2"),
                  "maximum_before": q(maximum_at(CLOUD_WINDOW[0])[0], "V"), "maximum_after": q(maximum_at(EDGE + 1.0)[0], "V"),
                  **{name: value for name, value in passing.items() if name != "samples"},
                  "trajectory": [{"time": q(time, "s"), "voltage": q(voltage, "V")} for time, voltage, _ in passing["samples"][::4]]},
        "against_step": [row_for(value) for value in STEPS],
        "assumptions": ["Every parameter is representative and assumed; the cloud is that of the synthetic day.",
                        "The converter imposes each commanded voltage at once; the tracker measures without noise.",
                        "The cell temperature follows the irradiance at once, so the voltage of the maximum moves little under the cloud."],
        "limitations": ["A simulation of an idealised tracker on an assumed array, not a measurement.",
                        "A real tracker sees ripple and noise, which set a lower bound on a useful step; converter dynamics set its period."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--step", type=float, default=plant.MPPT_STEP, help="perturbation of the array voltage in V (default: %(default)s)")
    return analyse(parser.parse_args().step)


if __name__ == "__main__":
    core.run_cli(main)
