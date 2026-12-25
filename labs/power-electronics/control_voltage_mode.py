"""Lab - Voltage-mode control: closing the voltage loop of the 24 V to 12 V converter with a type-3 compensator.

Purpose
    Read what the converter asks of a compensator at a wanted crossover frequency, design an integrator, a type 2
    and a type 3 for that crossover, read their stability margins, and watch the closed loop answer a load step,
    as a switched circuit and as its average. Compare the output impedance with and without the loop.

Inputs (SI units)
    --crossover       wanted crossover frequency of the loop gain, in Hz (default 10e3)
    --wanted-margin   wanted phase margin, in degrees (default 60)
    --step-load       load resistance after the load step, in Ohm (default 4.0; before the step 4.8)
    --no-simulation   do not run the time simulations

    The converter is the one of labs/power-electronics/control_core.py and is not an input: 24 V in, duty cycle
    0.5, 150 uH, 100 uF, 4.8 Ohm, 100 kHz, with a capacitor series resistance of 0.05 Ohm, a modulator ramp of
    2 V and a sensing gain of one (these three assumed, describing no product).

Assumptions
    Ideal switches conducting both ways, a lossless inductor, a resistive load. The modulator compares the control
    voltage with a sawtooth once per period (trailing edge) and adds no delay of its own in the averaged model.
    The compensator is ideal: no amplifier limits other than a control voltage held between zero and the ramp peak.

Outputs (JSON)
    plant             the corners of the converter and its gain and phase at the wanted crossover
    modulator         ramp, gain and the control voltage of the operating point
    requirement       the phase an integrator leaves, the boost the wanted margin asks for, what each kind can add
    designs           integrator, type 2 and type 3 for the wanted crossover: corner frequencies, integrator gain,
                      crossover, phase margin, gain margin (or that the phase never reaches minus 180 degrees
                      below half the switching frequency), the verdict read from the margins and what the time
                      simulation of the switched circuit shows
    load_step         the type-3 loop answering a step of the load: dip, time of the dip, overshoot and recovery
                      for the switched circuit and for the averaged model, and their difference
    large_step        the same loop with the load current doubled: whether the control voltage reaches its limit
    output_impedance  open-loop and closed-loop output impedance at a few frequencies, and the peak of each
    against_kind      the rows of the interactive figure on the kind of compensator
    against_crossover the rows of the interactive figure on the crossover frequency (type 3)

    Dip, overshoot and recovery are read on the means of the output voltage over each switching period, as
    control_core.simulate records them, so the switching ripple is not in them. The recovery is the time after
    which that mean stays within the band (5 mV) around the reference. The load steps at the start of a switching
    period; a step at another instant of the period gives a somewhat different dip. The control voltage is held
    between zero and the peak of the sawtooth: this limit is part of the model, and the dip of a step that reaches
    it (large_step) belongs to that limit, not to the converter alone.

Validation performed by the script
    The loop gain of every design has magnitude one at the wanted crossover. The phase margin equals 180 degrees
    less the integrator's 90, plus the plant's phase, plus the compensator's boost. The factored plant equals the
    circuit's transfer function. The operating point equals that of labs/power-electronics/switching_cell.py. The
    verdict read from the margins equals what the switched circuit does in time. Around a small step the switched
    circuit and the averaged model agree within a tenth of the dip. Convergence in the time step: the test of this
    lab runs the default load step with 200 and with 1000 steps per period (step_response(..., steps_per_period=))
    and finds the same dip within 0.5 % and the same recovery time.

Limits
    A model result, not a measurement: an averaged small-signal model and a time-stepping simulation of ideal
    elements. The averaged model holds well below half the switching frequency only. No AIPE tool and no circuit
    solver is used.

Reproduce
    python labs/power-electronics/control_voltage_mode.py
    python labs/power-electronics/control_voltage_mode.py --crossover 5e3
    python labs/power-electronics/control_voltage_mode.py --step-load 2.4
"""
from __future__ import annotations

import argparse
import cmath
import functools
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import control_core as cc  # noqa: E402
import switching_cell  # noqa: E402

q = cc.q
PLANT = cc.Plant()
CROSSOVER = 10e3        # Hz, wanted crossover of the worked example
WANTED_MARGIN = 60.0    # degrees
STEP_LOAD = 4.0         # Ohm after the load step: 2.5 A becomes 3 A
LARGE_STEP_LOAD = 2.4   # Ohm: the load current doubles
BAND = 5e-3             # V around the reference, for the recovery time
SETTLE = 1.5e-3         # s the switched circuit runs before the step (its start-up transient dies out)
AFTER = 1.5e-3          # s recorded after the step
VERDICT_TIME = 2.0e-3   # s of the switched circuit without a step, for the verdict of a design
CROSSOVERS = (3e3, 5e3, 7e3, 10e3, 15e3, 20e3)  # Hz, the steps of the interactive figure
KINDS = ("integrator", "type 2", "type 3")
IMPEDANCE_AT = (100.0, 1e3, 1e4, 3e4)  # Hz
ASSUMED = cc.ASSUMED + [
    "A wanted crossover of 10 kHz, a wanted phase margin of 60 degrees and a load step from 2.5 A to 3 A (4.8 Ohm to 4.0 Ohm): assumed, taken from no specification.",
    "A band of 5 mV around the reference for the recovery time: assumed, taken from no standard.",
]
DESIGNERS = {"integrator": cc.design_integrator, "type 2": cc.design_type2, "type 3": cc.design_type3}


def design(kind: str, crossover: float = CROSSOVER) -> cc.Compensator:
    return DESIGNERS[kind](PLANT, crossover)


def loop(compensator: cc.Compensator):
    return lambda s: cc.loop_gain(PLANT, compensator, s)


@functools.lru_cache(maxsize=None)
def read_margins(kind: str, crossover: float = CROSSOVER) -> dict:
    return cc.margins(loop(design(kind, crossover)))


def plant_at(frequency: float) -> tuple[float, float]:
    """Magnitude (V) and phase (degrees, counted down from zero) of the control-to-output response."""
    value = PLANT.control_to_output(2j * math.pi * frequency)
    return abs(value), math.degrees(cmath.phase(value))


def bode(function, start: float = 100.0, stop: float = PLANT.frequency / 2.0, per_decade: int = 60) -> list[dict]:
    """Magnitude and phase of a transfer function for a figure; the phase starts where it does at low frequency."""
    return cc.sweep(function, cc.log_frequencies(start, stop, per_decade))


@functools.lru_cache(maxsize=None)
def step_response(crossover: float, switched: bool, load: float = STEP_LOAD, steps_per_period: int = 200) -> dict:
    """The type-3 loop answering a load step: time from the step (s), the per-period means of the output voltage
    (V) and the control voltage at the end of each period (V)."""
    compensator, period = design("type 3", crossover), PLANT.period
    before = SETTLE if switched else period  # the averaged model starts in its steady state and needs no settling
    trace = cc.simulate(PLANT, compensator, before + AFTER, (cc.Event(before, "load", load),), switched=switched, steps_per_period=steps_per_period)
    first = int(round(before / period))
    return {"time": [(k + 1) * period for k in range(len(trace.v_out) - first)], "v_out": trace.v_out[first:],
            "control": trace.control[first:], "start": trace.v_out[first - 1]}


def step_metrics(crossover: float, switched: bool, load: float = STEP_LOAD, steps_per_period: int = 200) -> dict:
    response = step_response(crossover, switched, load, steps_per_period)
    reference = PLANT.v_out * cc.SENSE_GAIN
    lowest = min(response["v_out"])
    outside = [k for k, value in enumerate(response["v_out"]) if abs(value - reference) > BAND]
    recovered = bool(outside) and outside[-1] < len(response["v_out"]) - 1
    return {"dip": q(reference - lowest, "V"),
            "time_of_dip": q(response["time"][response["v_out"].index(lowest)], "s"),
            "overshoot": q(max(max(response["v_out"]) - reference, 0.0), "V"),
            "recovery": q(response["time"][outside[-1]] + PLANT.period if outside else 0.0, "s"),
            "recovered_within_the_run": recovered or not outside,
            "control_peak": q(max(response["control"]), "V"),
            "control_reaches_limit": max(response["control"]) > 0.99 * cc.V_RAMP or min(response["control"]) < 0.01 * cc.V_RAMP}


@functools.lru_cache(maxsize=None)
def time_check(kind: str, crossover: float = CROSSOVER) -> dict:
    """What the switched circuit does with this compensator in the loop, from its steady state and with no step.

    The ripple is disturbance enough: an unstable loop leaves the operating point and ends between the limits of the
    control voltage; a stable one stays."""
    trace = cc.simulate(PLANT, design(kind, crossover), VERDICT_TIME, switched=True)
    tail = trace.v_out[-len(trace.v_out) // 4:]
    swing = max(tail) - min(tail)
    limits = min(trace.control) < 0.01 * cc.V_RAMP or max(trace.control) > 0.99 * cc.V_RAMP
    return {"duration": q(VERDICT_TIME, "s"), "output_swing_at_the_end": q(swing, "V"), "control_reaches_limit": limits,
            "verdict": "unstable" if limits or swing > 2.0 * BAND else "stable"}


def describe_design(kind: str, crossover: float, simulate: bool) -> dict:
    compensator, found = design(kind, crossover), read_margins(kind, crossover)
    s = 2j * math.pi * crossover
    if abs(abs(cc.loop_gain(PLANT, compensator, s)) - 1.0) > 1e-9:
        raise ValueError("internal check failed: the loop gain is not one at the wanted crossover")
    boost, (_, plant_phase) = compensator.phase_boost(crossover), plant_at(crossover)
    margin = 180.0 - 90.0 + plant_phase + boost
    if abs(margin - found["phase_margin"]) > 0.05:
        raise ValueError("internal check failed: the phase margin is not the sum of its parts")
    lowest = min(found["rows"], key=lambda row: row["phase_deg"])
    verdict = "stable" if found["phase_margin"] > 0.0 and (found["gain_margin_db"] is None or found["gain_margin_db"] > 0.0) else "unstable"
    out = {"kind": kind,
           "integrator_frequency": q(compensator.integrator, "Hz"),
           "integrator_gain": q(2.0 * math.pi * compensator.integrator, "1/s"),
           "zeros": [q(value, "Hz") for value in compensator.zeros],
           "poles": [q(value, "Hz") for value in compensator.poles],
           "boost_at_crossover": q(boost, "deg"),
           "crossover": q(found["crossover"], "Hz"),
           "unity_crossings": found["crossings"],
           "phase_margin": q(margin, "deg"),
           "lowest_phase": {"phase": q(lowest["phase_deg"], "deg"), "frequency": q(lowest["frequency"], "Hz")},
           "gain_margin": (None if found["gain_margin_db"] is None else
                           {"margin": q(found["gain_margin_db"], "dB"), "frequency": q(found["gain_margin_frequency"], "Hz")}),
           "gain_margin_note": ("the phase never reaches minus 180 degrees below half the switching frequency: the averaged model gives no gain margin"
                                if found["gain_margin_db"] is None else "read where the phase passes minus 180 degrees"),
           "verdict": verdict}
    if simulate:
        out["time_simulation"] = time_check(kind, crossover)
        if out["time_simulation"]["verdict"] != verdict:
            raise ValueError(f"internal check failed: the margins call the {kind} loop {verdict}, the switched circuit does not")
    else:
        out["time_simulation"] = {"executed": False, "reason": "--no-simulation"}
    return out


def impedance(frequency: float, compensator: cc.Compensator) -> tuple[float, float, float]:
    """Open-loop and closed-loop output impedance (Ohm) and the magnitude of the loop gain at a frequency."""
    s = 2j * math.pi * frequency
    opened, gain = PLANT.output_impedance(s), cc.loop_gain(PLANT, compensator, s)
    return abs(opened), abs(opened / (1.0 + gain)), abs(gain)


def impedance_peaks(compensator: cc.Compensator) -> dict:
    """The largest open-loop and closed-loop output impedance below half the switching frequency, and where."""
    def peak(column: int) -> tuple[float, float]:
        grid = cc.log_frequencies(10.0, PLANT.frequency / 2.0, 400)
        k = max(range(len(grid)), key=lambda index: impedance(grid[index], compensator)[column])
        low, high = grid[max(k - 1, 0)], grid[min(k + 1, len(grid) - 1)]
        for _ in range(60):  # the peak lies between the neighbours of the largest grid point: narrow the bracket
            a, b = low * (high / low) ** (1.0 / 3.0), low * (high / low) ** (2.0 / 3.0)
            if impedance(a, compensator)[column] < impedance(b, compensator)[column]:
                low = a
            else:
                high = b
        frequency = math.sqrt(low * high)
        return impedance(frequency, compensator)[column], frequency
    opened, closed = peak(0), peak(1)
    return {"open_loop": {"impedance": q(opened[0], "Ohm"), "frequency": q(opened[1], "Hz")},
            "closed_loop": {"impedance": q(closed[0], "Ohm"), "frequency": q(closed[1], "Hz")}}


def kind_row(kind: str, crossover: float) -> dict:
    found = read_margins(kind, crossover)
    return {"kind": kind, "boost_at_crossover": q(design(kind, crossover).phase_boost(crossover), "deg"),
            "phase_margin": q(found["phase_margin"], "deg"), "verdict": "stable" if found["phase_margin"] > 0.0 else "unstable"}


def crossover_row(crossover: float, simulate: bool) -> dict:
    found = read_margins("type 3", crossover)
    row = {"crossover": q(crossover, "Hz"), "phase_margin": q(found["phase_margin"], "deg"), "unity_crossings": found["crossings"]}
    if simulate:
        switched, averaged = step_metrics(crossover, True), step_metrics(crossover, False)
        row.update({"dip": switched["dip"], "recovery": switched["recovery"], "dip_averaged": averaged["dip"],
                    "recovery_averaged": averaged["recovery"], "control_reaches_limit": switched["control_reaches_limit"]})
    return row


def analyse(crossover: float = CROSSOVER, wanted_margin: float = WANTED_MARGIN, step_load: float = STEP_LOAD, simulate: bool = True) -> dict:
    crossover = cc.positive("crossover", crossover)
    wanted_margin = cc.finite("wanted-margin", wanted_margin)
    step_load = cc.positive("step-load", step_load)
    if not 0.0 < wanted_margin < 90.0:
        raise ValueError("wanted-margin must lie between 0 and 90 degrees")
    if crossover >= PLANT.frequency / 4.0:
        raise ValueError("crossover must lie below a quarter of the switching frequency: the averaged model does not hold above it")
    if read_margins("type 3", crossover)["crossings"] != 1:
        raise ValueError("crossover is too close to the resonance: the loop gain of the type 3 passes through one more than once; choose 3 kHz or more")
    if not 0.5 * PLANT.load <= step_load < PLANT.load:
        raise ValueError("step-load must lie between half the load resistance and the load resistance (a step up of the load current, to twice at most)")

    # The operating point is that of the switching cell, and the factored plant is the circuit's.
    cell = switching_cell.analyse(simulate=False)["buck"]
    if abs(cell["output_voltage"]["value"] - PLANT.v_out) > 1e-12 or abs(cell["inductor_current"]["value"] - PLANT.current) > 1e-12:
        raise ValueError("internal check failed: the operating point differs from that of the switching cell")
    for f in (100.0, PLANT.resonance, crossover):
        s = 2j * math.pi * f
        if abs(PLANT.factored_control_to_output(s) - PLANT.control_to_output(s)) > 1e-9 * abs(PLANT.control_to_output(s)):
            raise ValueError("internal check failed: the factored plant differs from the circuit's transfer function")

    gain, phase = plant_at(crossover)
    left = 180.0 - 90.0 + phase  # the margin an integrator alone would leave
    type2, type3 = design("type 2", crossover), design("type 3", crossover)
    best2 = math.degrees(math.atan(math.sqrt(type2.poles[0] / type2.zeros[0])) - math.atan(math.sqrt(type2.zeros[0] / type2.poles[0])))
    designs = [describe_design(kind, crossover, simulate) for kind in KINDS]

    result = {
        "model": "voltage-mode control of the 24 V to 12 V converter: averaged small-signal loop gain and a time simulation of the closed loop",
        "validation_status": "numerical-simulation",
        "assumptions": ASSUMED,
        "limitations": cc.LIMITATIONS + ["The averaged model holds well below half the switching frequency only; the modulator's sampling and any delay are not in the loop gain.",
                                         "No AIPE tool and no circuit solver is used."],
        "inputs": {"crossover": q(crossover, "Hz"), "wanted_margin": q(wanted_margin, "deg"), "step_load": q(step_load, "Ohm")},
        "plant": {"v_in": q(PLANT.v_in, "V"), "v_out": q(PLANT.v_out, "V"), "switching_frequency": q(PLANT.frequency, "Hz"),
                  "resonance": q(PLANT.resonance, "Hz"), "quality": q(PLANT.quality, ""), "esr_zero": q(PLANT.esr_zero, "Hz"),
                  "at_crossover": {"gain": q(gain, "V"), "gain_db": q(cc.db(gain), "dB"), "phase": q(phase, "deg")}},
        "modulator": {"ramp": q(cc.V_RAMP, "V"), "gain": q(1.0 / cc.V_RAMP, "1/V"), "control_voltage": q(PLANT.duty * cc.V_RAMP, "V"),
                      "sense_gain": q(cc.SENSE_GAIN, "")},
        "requirement": {"margin_with_integrator_alone": q(left, "deg"), "boost_needed": q(wanted_margin - left, "deg"),
                        "boost_available": {"integrator": q(0.0, "deg"), "type 2": q(type2.phase_boost(crossover), "deg"),
                                            "type 2 at its best frequency": q(best2, "deg"), "type 3": q(type3.phase_boost(crossover), "deg")},
                        "upper_bounds": {"integrator": q(0.0, "deg"), "type 2": q(90.0, "deg"), "type 3": q(180.0, "deg")},
                        "met_by_type_3": type3.phase_boost(crossover) >= wanted_margin - left},
        "designs": designs,
        "against_kind": [kind_row(kind, crossover) for kind in KINDS],
        "against_crossover": [crossover_row(value, simulate) for value in CROSSOVERS],
    }
    rows = [dict(zip(("frequency", "open_loop", "closed_loop", "loop_gain"), (f, *impedance(f, type3)))) for f in IMPEDANCE_AT]
    result["output_impedance"] = {"at": [{"frequency": q(row["frequency"], "Hz"), "open_loop": q(row["open_loop"], "Ohm"),
                                          "closed_loop": q(row["closed_loop"], "Ohm"), "loop_gain": q(row["loop_gain"], "")} for row in rows],
                                  "peak": impedance_peaks(type3)}
    if simulate:
        switched, averaged = step_metrics(crossover, True, step_load), step_metrics(crossover, False, step_load)
        difference = abs(switched["dip"]["value"] - averaged["dip"]["value"])
        linear = not switched["control_reaches_limit"]
        if linear and difference > 0.1 * switched["dip"]["value"]:
            raise ValueError("internal check failed: the switched circuit and the averaged model disagree about the dip")
        result["load_step"] = {"current_before": q(PLANT.current, "A"), "current_after": q(PLANT.v_out / step_load, "A"), "band": q(BAND, "V"),
                               "switched": switched, "averaged": averaged, "dip_difference": q(difference, "V"),
                               "read_on": "means of the output voltage over each switching period",
                               "step_instant": "start of a switching period"}
        large = step_metrics(crossover, True, LARGE_STEP_LOAD)
        result["large_step"] = {"current_after": q(PLANT.v_out / LARGE_STEP_LOAD, "A"), "switched": large,
                                "note": "the control voltage is held between zero and the peak of the sawtooth: a limit of this model, on which the dip depends",
                                "dip_if_the_loop_stayed_linear": q(switched["dip"]["value"] * (PLANT.v_out / LARGE_STEP_LOAD - PLANT.current)
                                                                   / (PLANT.v_out / step_load - PLANT.current), "V")}
    else:
        result["load_step"] = result["large_step"] = {"executed": False, "reason": "--no-simulation"}
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--crossover", type=float, default=CROSSOVER, help="wanted crossover frequency in Hz")
    parser.add_argument("--wanted-margin", type=float, default=WANTED_MARGIN, help="wanted phase margin in degrees")
    parser.add_argument("--step-load", type=float, default=STEP_LOAD, help="load resistance after the step in Ohm")
    parser.add_argument("--no-simulation", action="store_true", help="do not run the time simulations")
    args = parser.parse_args()
    return analyse(args.crossover, args.wanted_margin, args.step_load, simulate=not args.no_simulation)


if __name__ == "__main__":
    cc.run_cli(main)
