#!/usr/bin/env python3
"""Variability of the course plant under the cloud of its synthetic day: ramps, smoothing by the battery, curtailment.

Purpose
-------
Measure the ramp that the passing cloud causes in the power of the array, find the battery power and energy that
hold the output of the plant to a ramp limit, compare that with curtailment, and count what a headroom costs.

Inputs
------
    --ramp-limit  allowed ramp of the plant's output as a share of the inverter rating per minute, 0.05 ... 1
                  (default: the 0.10 of the design)

The array, the cloud with its edges, the inverter, the battery and the ramp limit are those of plant_design.py.
This lab restates none of their parameters.

Model
-----
    array     power at the DC bus at its maximum power point, from plant_design.pv_power on the day with the cloud;
              through an edge it is evaluated every second
    ramp      change of power over a window, divided by the window; as a share of the inverter rating per minute
    output    follows the array, but changes by no more than the ramp limit; the battery supplies the difference
              when the array falls (the cloud comes) and takes it when the array rises (the cloud goes)
    curtail   when the array rises, the tracker can instead hold the array back: the difference is not harvested;
              when the array falls, curtailment cannot help unless power was held back before
    headroom  an array held one kilowatt below what it could give has one kilowatt to offer upwards

Assumptions
-----------
All parameters are representative and assumed, and the day with its cloud is synthetic. The cell temperature
follows the irradiance at once, the tracker stays on the maximum, and the battery and its converter follow their
reference at once; their losses are left out of the smoothing itself.

Outputs
-------
JSON: the two edges of the cloud; the ramp measured over windows of different length; smoothing at the ramp limit
asked for (battery power, energy, time) for both edges, with traces; the same against the ramp limit; curtailment
at the going edge; what a kilowatt of headroom costs over the day.

Validation
----------
The output never changes faster than the limit; the battery energy is the area between array and output; with a
limit as steep as the cloud itself the battery has nothing to do.

    python labs/renewable-energy/re_ramps_smoothing.py
    python labs/renewable-energy/re_ramps_smoothing.py --ramp-limit 0.05
    python labs/renewable-energy/re_ramps_smoothing.py --ramp-limit 0.4

Standard library only. A calculation on an assumed plant and a synthetic cloud, not a measurement.
"""
from __future__ import annotations

import argparse
import bisect
import functools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import inverter_core as core  # noqa: E402

q, positive = core.q, core.positive
MODEL = "aipe-academy-ramps-smoothing-1"
RAMPS = (0.05, 0.10, 0.20, 0.30, 0.40, 0.60, 0.80, 1.00)      # of the inverter rating per minute: the steps of the interactive figure
RATING = plant.INVERTER.power                                  # W
EDGE = plant.CLOUD_EDGE                                        # s
WINDOW = 1200                                                  # s followed after an edge begins
WINDOWS = (30.0, 60.0, 300.0, 900.0)                           # s over which a ramp is measured
EDGES = {"coming": plant.CLOUD[0], "going": plant.CLOUD[1]}    # hour at which each edge begins


@functools.lru_cache(maxsize=None)
def array_through(edge: str) -> tuple[float, ...]:
    """Power of the array at the DC bus in W for every second from 60 s before an edge begins to WINDOW seconds after it."""
    start = EDGES[edge]
    knots = [float(t) for t in range(-60, 0, 10)] + [float(t) for t in range(0, int(EDGE) + 1)] + [float(t) for t in range(int(EDGE) + 10, WINDOW + 1, 10)]
    values = [plant.pv_power(start + t / 3600.0, cloud=True) for t in knots]
    out = []
    for second in range(-60, WINDOW + 1):
        k = min(max(bisect.bisect_right(knots, second) - 1, 0), len(knots) - 2)
        share = (second - knots[k]) / (knots[k + 1] - knots[k])
        out.append(values[k] + share * (values[k + 1] - values[k]))
    return tuple(out)


def at(edge: str, second: float) -> float:
    return array_through(edge)[int(round(second)) + 60]


@functools.lru_cache(maxsize=None)
def smooth(edge: str, limit: float) -> dict:
    """The output held to a ramp limit through an edge, and what the battery does: power positive when it discharges."""
    rate = limit * RATING / 60.0                              # W per second
    output = at(edge, 0)
    rows = [(float(t), at(edge, t), at(edge, t), 0.0) for t in range(-60, 1)]
    peak = energy = 0.0
    until = 0
    for second in range(1, WINDOW + 1):
        array = at(edge, second)
        output += max(-rate, min(rate, array - output))
        battery = output - array
        if abs(battery) > abs(peak):
            peak = battery
        energy += battery / 3600.0
        if abs(battery) > 1.0:
            until = second
        rows.append((float(second), array, output, battery))
    return {"peak": peak, "energy": energy, "until": until, "rows": rows}


def edge_summary(edge: str) -> dict:
    before, after = at(edge, 0), at(edge, EDGE)
    change = after - before
    return {"begins_at": q(EDGES[edge], "h"), "lasts": q(EDGE, "s"), "array_before": q(before, "W"), "array_after": q(after, "W"),
            "change": q(change, "W"), "ramp": q(change / (EDGE / 60.0), "W/min"),
            "ramp_over_the_inverter_rating": q(abs(change) / (EDGE / 60.0) / RATING, "1/min")}


def measured() -> list[dict]:
    """The largest ramp of the array through the coming edge, as it appears over windows of different length."""
    rows = []
    for window in WINDOWS:
        steps = int(window)
        largest = max(abs(at("coming", t + steps) - at("coming", t)) for t in range(-60, WINDOW - steps + 1))
        rows.append({"window": q(window, "s"), "largest_change": q(largest, "W"),
                     "ramp_over_the_inverter_rating": q(largest / (window / 60.0) / RATING, "1/min")})
    return rows


def smoothing(limit: float) -> dict:
    out = {"ramp_limit": q(limit, "1/min"), "ramp_limit_in_power": q(limit * RATING, "W/min")}
    pack = plant.battery()
    for edge in EDGES:
        run = smooth(edge, limit)
        out[edge] = {"battery_peak_power": q(abs(run["peak"]), "W"), "battery_energy": q(abs(run["energy"]), "Wh"),
                     "battery": "discharges" if run["peak"] > 0.0 else "charges" if run["peak"] < 0.0 else "idle",
                     "time_until_the_output_meets_the_array": q(float(run["until"]), "s"),
                     "share_of_the_battery_power": q(abs(run["peak"]) / pack["power"], "1"),
                     "share_of_the_usable_energy": q(abs(run["energy"]) / pack["usable_energy"], "1")}
    return out


def headroom() -> dict:
    """What it costs over the clear synthetic day to hold the array one kilowatt below what it could give."""
    day = plant.day()
    held = sum(min(1e3, power) for power in day["pv_power"]) * plant.DAY_STEP
    return {"held_back": q(1e3, "W"), "energy_given_up": q(held, "Wh"), "energy_of_the_day": q(day["energy"]["pv_power"], "Wh"),
            "share_of_the_day": q(held / day["energy"]["pv_power"], "1")}


def analyse(ramp_limit: float = plant.RAMP_LIMIT) -> dict:
    positive("ramp-limit", ramp_limit)
    if not 0.05 <= ramp_limit <= 1.0:
        raise ValueError(f"ramp-limit must lie between 0.05 and 1 of the inverter rating per minute, got {ramp_limit!r}")
    coming = smooth("coming", ramp_limit)
    rate = ramp_limit * RATING / 60.0
    steepest = max(abs(b[2] - a[2]) for a, b in zip(coming["rows"], coming["rows"][1:]))
    if steepest > rate * (1.0 + 1e-9) + 1e-9:
        raise ValueError("internal check failed: the output changes faster than the ramp limit")
    going = smooth("going", ramp_limit)

    def trace(run: dict) -> list[dict]:
        return [{"time": q(t, "s"), "array": q(a, "W"), "output": q(o, "W"), "battery": q(b, "W")} for t, a, o, b in run["rows"][::5] if t <= 600.0]

    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"ramp_limit": q(ramp_limit, "1/min"), "inverter_rating": q(RATING, "W"), "cloud_share": q(plant.CLOUD[2], "1"),
                   "note": "The array, the cloud and the battery of plant_design.py; every parameter is assumed and the day is synthetic."},
        "cloud": {edge: edge_summary(edge) for edge in EDGES},
        "ramp_against_the_window": measured(),
        "smoothing": {**smoothing(ramp_limit), "trace_coming": trace(coming), "trace_going": trace(going)},
        "against_ramp_limit": [smoothing(value) for value in RAMPS],
        "curtailment": {"energy_not_harvested_at_the_going_edge": q(abs(going["energy"]), "Wh"),
                        "at_the_coming_edge": "no help: the power that falls away cannot be held back afterwards"},
        "headroom": headroom(),
        "assumptions": ["Every parameter is representative and assumed; the day and its cloud are synthetic.",
                        "The cell temperature follows the irradiance at once; the tracker stays on the maximum power point.",
                        "Battery and converter follow their reference at once; their losses are left out of the smoothing."],
        "limitations": ["A calculation on an assumed plant and a synthetic cloud, not a measurement.",
                        "One cloud with straight edges; real irradiance varies on every time scale, and a large plant averages over its area."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ramp-limit", type=float, default=plant.RAMP_LIMIT, help="allowed ramp, share of the inverter rating per minute (default: %(default)s)")
    return analyse(parser.parse_args().ramp_limit)


if __name__ == "__main__":
    core.run_cli(main)
