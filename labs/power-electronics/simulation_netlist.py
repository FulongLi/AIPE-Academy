"""Lab - Switching simulation: a netlist for ngspice, and the same circuit solved step by step.

Purpose
    Write the open-loop buck converter of the course (24 V to 12 V) as a netlist for ngspice, solve
    the same circuit here with a small fixed-step transient solver, and read the result as a
    simulation has to be read: has it reached steady state, does it depend on the time step, and
    does it agree with the analytical model. The numbers of the lesson come from the solver of
    this script, so they exist without ngspice. Where ngspice is installed, the netlist is run and
    its measurements are compared with the solver's.

Inputs (SI units)
    --v-in            input voltage, in V (default 24)
    --duty            share of the period for which the upper switch is on (default 0.5)
    --frequency       switching frequency, in Hz (default 100e3)
    --inductance      L in H (default 150e-6)
    --capacitance     C in F (default 100e-6)
    --load            load resistance, in Ohm (default 4.8)
    --on-resistance   resistance of a closed switch, in Ohm (assumed; default 0.02)
    --off-resistance  resistance of an open switch, in Ohm (assumed; default 1e6)
    --time-step       step of the solver and largest step of the netlist, in s (assumed; default 50e-9)
    --stop-time       simulated time, in s (assumed; default 20e-3)
    --no-ngspice      do not look for ngspice
    --netlist         print the netlist alone, as text, and stop

Assumptions
    Two ideal switches: each is a resistance, small when closed and large when open, and changes
    in no time. Both are driven by one gate pulse and its complement, so they are never closed
    together and never open together. No diode, no dead time, no parasitic element. Inductor and
    capacitor are ideal and start empty. The gate is a pulse with short edges; a switch changes
    when the pulse crosses the middle between its two levels.

Outputs (JSON)
    netlist            the netlist as text, and the record of its run with ngspice 42
    analytical         the steady state from the two balances: with ideal switches, and with the
                       resistance of the switches; resonance, Q and time constant of the filter
    startup            the transient from zero: peaks, and the mean of every other period
    steady_state       the last period (means, ripples, power), the change from the period before,
                       and after how long the largest change within half a ring stays below the
                       tolerance
    against_stop_time  what a shorter simulation would have read in its last period
    against_time_step  the result for coarser steps: where the solver's grid puts the switching
                       instants, and the output that follows from it
    against_on_resistance  simulated and predicted output for several switch resistances
    comparison         simulated against analytical values
    ideal_limit        the solver with negligible switch resistances against the ideal balances
    other_labs         agreement with labs/power-electronics/switching_cell.py and labs/buck_open.py
    waveforms, edge    the last two periods, and the steps around one switching instant
    ngspice            the measurements of ngspice and their differences, or why it was not run

Validation performed by the script
    In every period the solver's own sums must close: the change of the capacitor's charge equals
    the mean current into it, and the change of the inductor's flux equals the mean voltage across
    it (both exact for the trapezoidal rule). In steady state the simulated mean output equals the
    prediction of the balances with the switch resistance. With negligible switch resistances the
    solver returns the values of the ideal cell.

Limits
    A simulation of ideal elements, not a measurement. Ideal switches show no switching loss, no
    ringing, no dead time and no reverse recovery. The solver has a fixed step and moves every
    switching instant to its grid; ngspice chooses its own steps below the stated maximum. The
    netlist was run with ngspice 42 while the lesson was written and agreed with the solver of
    this script within 0.1 % (RECORDED_RUN). The numbers of the lesson still come from the solver
    here; the script and its tests run without ngspice and say that the cross-check was skipped
    when it is absent.

Reproduce
    python labs/power-electronics/simulation_netlist.py
    python labs/power-electronics/simulation_netlist.py --netlist
    python labs/power-electronics/simulation_netlist.py --time-step 400e-9 --no-ngspice
"""
from __future__ import annotations

import argparse
import functools
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MODEL = "aipe-academy-simulation-netlist-1"
ASSUMED = [
    "switch on-resistance 0.02 Ohm and off-resistance 1 MOhm (describe no product)",
    "gate pulse between 0 V and 1 V with edges of 20 ns and a threshold of 0.5 V",
    "time step 50 ns (a two-hundredth of the period) and stop time 20 ms",
    "steady state: the largest change of the period mean within half a ring below 1 uV",
    "inductor and capacitor start empty",
]
GATE_LOW, GATE_HIGH, GATE_THRESHOLD = 0.0, 1.0, 0.5   # V
GATE_EDGE = 20e-9                                     # s: rise and fall time of the gate pulse
TOLERANCE = 1e-6                                      # V: change of the period mean that counts as settled
STOP_SHARES = (0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 1.0)    # shares of the stop time read as shorter simulations
STEPS_PER_PERIOD = (125, 50, 25, 10, 5)               # coarser grids of the time-step study
RESISTANCE_FACTORS = (0.5, 2.5, 5.0)                  # further on-resistances, as multiples of the stated one
NEGLIGIBLE_ON, NEGLIGIBLE_OFF = 1e-9, 1e12            # Ohm: switch resistances that leave the ideal cell
NGSPICE_TIMEOUT = 300.0                               # s
# What ngspice printed for the default netlist when the lesson was written (a record, not computed here; the test
# tests/test_lab_simulation_netlist.py repeats the run where ngspice is installed).
RECORDED_RUN = {"program": "ngspice 42", "vout_mean": 11.95045, "vout_pp": 4.997562e-3, "il_mean": 2.489614, "il_pp": 0.3998926,
                "largest_relative_difference": 6.5e-4}
MEASUREMENTS = ("vout_mean", "vout_prev", "vout_pp", "il_mean", "il_pp")
SNAP = 1e-9                                           # tolerance, in steps, when a time is placed on the grid


def q(value: float, unit: str) -> dict:
    """A physical quantity as the labs print it."""
    return {"value": value, "unit": unit}


def positive(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a finite positive number, got {value!r}")
    return float(value)


def whole(name: str, ratio: float, least: int) -> int:
    """A ratio that must be a whole number of at least `least`."""
    count = round(ratio)
    if abs(ratio - count) > 1e-6 * max(1.0, ratio) or count < least:
        raise ValueError(f"{name} (found {ratio:.6g}; at least {least})")
    return count


# ---------------------------------------------------------------- the netlist
def spice_number(value: float) -> str:
    """A value with the scale letter of SPICE (20m, 150u, 1Meg)."""
    if value == 0.0:
        return "0"
    for scale, letter in ((1e6, "Meg"), (1e3, "k"), (1.0, ""), (1e-3, "m"), (1e-6, "u"), (1e-9, "n"), (1e-12, "p")):
        if abs(value) >= scale * (0.09999999 if scale == 1.0 else 0.9999999):
            return f"{value / scale:.9g}{letter}"
    return f"{value:.9g}"


def netlist(v_in: float = 24.0, duty: float = 0.5, frequency: float = 100e3, inductance: float = 150e-6, capacitance: float = 100e-6,
            load: float = 4.8, on_resistance: float = 0.02, off_resistance: float = 1e6, time_step: float = 50e-9,
            stop_time: float = 20e-3) -> str:
    """The circuit as a netlist for ngspice: one element per line, node names between the element and its value."""
    period = 1.0 / frequency
    width = duty * period - GATE_EDGE   # flat top of the pulse: from crossing to crossing the gate is high for duty * period
    s = spice_number
    last, before = stop_time - period, stop_time - 2.0 * period
    return "\n".join([
        f"* Open-loop buck converter, {s(v_in)} V in, duty cycle {duty:g}, ideal switches",
        "* AIPE Academy, lesson 'Switching simulation with ngspice'",
        f"Vin   in  0   DC {s(v_in)}",
        "* gate pulse: low, high, delay, rise, fall, width, period",
        f"Vg    g   0   PULSE({s(GATE_LOW)} {s(GATE_HIGH)} 0 {s(GATE_EDGE)} {s(GATE_EDGE)} {s(width)} {s(period)})",
        f"Vhi   hi  0   DC {s(GATE_HIGH)}",
        "* a switch: its two nodes, the two nodes of its control voltage, its model",
        "S1    in  sw  g   0   ideal",
        "S2    sw  0   hi  g   ideal",
        f".model ideal SW(VT={s(GATE_THRESHOLD)} VH=0 RON={s(on_resistance)} ROFF={s(off_resistance)})",
        "* a source of 0 V reads the inductor current as i(Vil)",
        "Vil   sw  lx  DC 0",
        f"L1    lx  out {s(inductance)} IC=0",
        f"C1    out 0   {s(capacitance)} IC=0",
        f"Rload out 0   {s(load)}",
        "* print step, stop time, start of saving, largest step; UIC: start from the IC values",
        f".tran {s(time_step)} {s(stop_time)} 0 {s(time_step)} UIC",
        "* the last period, and the one before it",
        f".meas tran vout_mean AVG v(out)  FROM={s(last)} TO={s(stop_time)}",
        f".meas tran vout_prev AVG v(out)  FROM={s(before)} TO={s(last)}",
        f".meas tran vout_pp   PP  v(out)  FROM={s(last)} TO={s(stop_time)}",
        f".meas tran il_mean   AVG i(Vil)  FROM={s(last)} TO={s(stop_time)}",
        f".meas tran il_pp     PP  i(Vil)  FROM={s(last)} TO={s(stop_time)}",
        ".end",
    ]) + "\n"


def gate_voltage(time_in_period: float, duty: float, period: float) -> float:
    """The gate pulse of the netlist at a time counted from the start of its period."""
    width = duty * period - GATE_EDGE
    t = time_in_period
    if t < GATE_EDGE:
        return GATE_LOW + (GATE_HIGH - GATE_LOW) * t / GATE_EDGE
    if t < GATE_EDGE + width:
        return GATE_HIGH
    if t < 2.0 * GATE_EDGE + width:
        return GATE_HIGH - (GATE_HIGH - GATE_LOW) * (t - GATE_EDGE - width) / GATE_EDGE
    return GATE_LOW


def crossings(duty: float, period: float) -> tuple[float, float]:
    """When the gate pulse crosses its threshold upwards and downwards, counted from the start of the period."""
    share = (GATE_THRESHOLD - GATE_LOW) / (GATE_HIGH - GATE_LOW)
    return GATE_EDGE * share, GATE_EDGE + (duty * period - GATE_EDGE) + GATE_EDGE * (1.0 - share)


# ---------------------------------------------------------------- the analytical model
def thevenin(v_in: float, on_resistance: float, off_resistance: float) -> tuple[float, float, float]:
    """The pair of switches seen from the switch node: voltage with the upper switch closed, with the lower one
    closed, and the resistance, which is the same in both states."""
    total = on_resistance + off_resistance
    return v_in * off_resistance / total, v_in * on_resistance / total, on_resistance * off_resistance / total


def balances(v_in: float, duty: float, frequency: float, inductance: float, capacitance: float, load: float,
             on_resistance: float, off_resistance: float) -> dict:
    """Steady state from volt-second and charge balance, with the resistance of the switches (plain numbers)."""
    high, low, source = thevenin(v_in, on_resistance, off_resistance)
    node_mean = duty * high + (1.0 - duty) * low
    output = node_mean * load / (load + source)
    ripple = (high - low) * duty * (1.0 - duty) / (inductance * frequency)
    damping = inductance / load + source * capacitance
    stiffness = 1.0 + source / load
    natural = math.sqrt(stiffness / (inductance * capacitance))               # rad/s
    quality = math.sqrt(inductance * capacitance * stiffness) / damping
    time_constant = 2.0 * inductance * capacitance / damping
    ring = natural * math.sqrt(max(1.0 - 1.0 / (4.0 * quality * quality), 0.0))  # rad/s, zero when the filter does not ring
    return {"source_resistance": source, "node_mean": node_mean, "output": output, "current": output / load, "ripple": ripple,
            "capacitor_ripple": ripple / (8.0 * frequency * capacitance), "resonance": natural / (2.0 * math.pi), "quality": quality,
            "time_constant": time_constant, "ring_frequency": ring / (2.0 * math.pi)}


# ---------------------------------------------------------------- the solver
def grid(duty: float, period: float, steps: int) -> tuple[int, int]:
    """The steps of a period at which the upper switch closes and opens: the first grid point at or after each
    crossing of the gate. The solver looks at the gate only at its own steps."""
    h = period / steps
    up, down = crossings(duty, period)
    return math.ceil(up / h - SNAP), math.ceil(down / h - SNAP)


def transient(v_in: float, duty: float, frequency: float, inductance: float, capacitance: float, load: float, on_resistance: float,
              off_resistance: float, steps: int, periods: int, detail: bool = False) -> dict:
    """The circuit of the netlist from empty inductor and capacitor, by the trapezoidal rule with a fixed step.

    steps is the number of steps in a period, periods the number of periods. In either state the circuit is linear:
    a source behind the resistance of the switches, the inductor, and the capacitor with the load. Returns the mean
    of the output voltage and of the inductor current for every period, the samples of the last two periods and,
    with detail, the extremes of every period.
    """
    period = 1.0 / frequency
    h = period / steps
    high, low, source = thevenin(v_in, on_resistance, off_resistance)
    close, open_ = grid(duty, period, steps)
    on_steps = open_ - close
    if not 0 < on_steps < steps:
        raise ValueError(f"time-step {h:.3g} s is too coarse: the upper switch would be closed for {max(on_steps, 0)} of {steps} steps")
    # dx/dt = M x + u for x = (inductor current, capacitor voltage); trapezoidal rule: x' = A x + b.
    m11, m12, m21, m22 = -source / inductance, -1.0 / inductance, 1.0 / capacitance, -1.0 / (load * capacitance)
    k = h / 2.0
    p11, p12, p21, p22 = 1.0 - k * m11, -k * m12, -k * m21, 1.0 - k * m22
    det = p11 * p22 - p12 * p21
    i11, i12, i21, i22 = p22 / det, -p12 / det, -p21 / det, p11 / det
    r11, r12, r21, r22 = 1.0 + k * m11, k * m12, k * m21, 1.0 + k * m22
    a11, a12 = i11 * r11 + i12 * r21, i11 * r12 + i12 * r22
    a21, a22 = i21 * r11 + i22 * r21, i21 * r12 + i22 * r22
    drive = {True: (i11 * h * high / inductance, i21 * h * high / inductance), False: (i11 * h * low / inductance, i21 * h * low / inductance)}
    # The states of one period in order: (number of steps, upper switch closed).
    if open_ <= steps:
        segments = [(close, False), (on_steps, True), (steps - open_, False)]
    else:  # the switch opens only in the next period
        segments = [(open_ - steps, True), (close - (open_ - steps), False), (steps - close, True)]
    segments = [(count, on) for count, on in segments if count]
    mean_v, mean_i, extremes, samples = [], [], [], []
    current = voltage = 0.0
    for number in range(periods):
        keep = number >= periods - 2
        start_i, start_v = current, voltage
        sum_i = sum_v = volt_sum = 0.0
        low_i = high_i = current
        low_v = high_v = voltage
        for count, on in segments:
            b1, b2 = drive[on]
            volt_sum += count * (high if on else low)
            if keep or detail:
                for _ in range(count):
                    if keep:
                        samples.append((current, voltage, on))
                    sum_i += current
                    sum_v += voltage
                    current, voltage = a11 * current + a12 * voltage + b1, a21 * current + a22 * voltage + b2
                    if current > high_i:
                        high_i = current
                    elif current < low_i:
                        low_i = current
                    if voltage > high_v:
                        high_v = voltage
                    elif voltage < low_v:
                        low_v = voltage
            else:
                for _ in range(count):
                    sum_i += current
                    sum_v += voltage
                    current, voltage = a11 * current + a12 * voltage + b1, a21 * current + a22 * voltage + b2
        if not (math.isfinite(current) and math.isfinite(voltage)):
            raise ValueError("internal check failed: the solver left the finite numbers")
        average_i = (sum_i + (current - start_i) / 2.0) / steps
        average_v = (sum_v + (voltage - start_v) / 2.0) / steps
        # The sums of the trapezoidal rule close exactly: charge of the capacitor and flux of the inductor.
        scale_i, scale_v = max(abs(average_i), v_in / load), v_in
        if abs(capacitance * (voltage - start_v) / period - (average_i - average_v / load)) > 1e-7 * scale_i:
            raise ValueError("internal check failed: the charge of the capacitor does not add up over a period")
        if abs(inductance * (current - start_i) / period - (volt_sum / steps - source * average_i - average_v)) > 1e-7 * scale_v:
            raise ValueError("internal check failed: the volt-seconds of the inductor do not add up over a period")
        mean_i.append(average_i)
        mean_v.append(average_v)
        if detail or keep:
            extremes.append((low_i, high_i, low_v, high_v))
    samples.append((current, voltage, segments[0][1]))
    return {"mean_v": mean_v, "mean_i": mean_i, "extremes": extremes, "samples": samples, "step": h, "close": close, "open": open_,
            "on_steps": on_steps, "high": high, "low": low, "source": source}


def last_period(run: dict, steps: int, v_in: float, load: float, on_resistance: float, off_resistance: float) -> dict:
    """What the last period of a run shows (plain numbers)."""
    low_i, high_i, low_v, high_v = run["extremes"][-1]
    rows = run["samples"][-steps - 1:]
    # Power over the last period, step by step with the mean current of the step.
    energy_in = energy_switch = 0.0
    for (i0, _, on), (i1, _, _) in zip(rows, rows[1:]):
        middle = (i0 + i1) / 2.0
        node = (run["high"] if on else run["low"]) - run["source"] * middle
        upper = on_resistance if on else off_resistance
        lower = off_resistance if on else on_resistance
        energy_in += v_in * (v_in - node) / upper
        energy_switch += (v_in - node) ** 2 / upper + node * node / lower
    mean_square_v = sum((a[1] ** 2 + b[1] ** 2) / 2.0 for a, b in zip(rows, rows[1:])) / steps
    return {"output": run["mean_v"][-1], "change": run["mean_v"][-1] - run["mean_v"][-2], "current": run["mean_i"][-1],
            "ripple": high_i - low_i, "current_min": low_i, "current_max": high_i, "capacitor_ripple": high_v - low_v,
            "power_in": energy_in / steps, "power_out": mean_square_v / load, "power_switches": energy_switch / steps}


# ---------------------------------------------------------------- ngspice, where it is installed
def parse_measurements(text: str) -> dict[str, float]:
    """The values that ngspice prints for the .meas lines of the netlist: name -> value. Lines that are not a
    measurement of the netlist are passed over; a name printed twice keeps its last value."""
    found = {}
    for line in text.splitlines():
        match = re.match(r"^\s*([a-z_][a-z0-9_]*)\s*=\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)(?:\s|$)", line)
        if match and match.group(1) in MEASUREMENTS:
            value = float(match.group(2))
            if math.isfinite(value):
                found[match.group(1)] = value
    return found


def ngspice_check(text: str, solver: dict, enabled: bool = True, program: str = "ngspice") -> dict:
    """Run the netlist with ngspice in batch mode, if it is installed, and compare its measurements with the solver's."""
    if not enabled:
        return {"executed": False, "skipped": "switched off with --no-ngspice"}
    path = shutil.which(program)
    if path is None:
        return {"executed": False, "skipped": f"{program} is not installed (not found on PATH); the numbers of this lab come from its own solver"}
    try:
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "buck_open_loop.cir").write_text(text, encoding="utf-8")
            done = subprocess.run([path, "-b", "buck_open_loop.cir"], cwd=folder, capture_output=True, text=True, timeout=NGSPICE_TIMEOUT)
    except (OSError, subprocess.SubprocessError) as error:
        return {"executed": False, "skipped": f"{program} could not be run: {type(error).__name__}: {error}"}
    found = parse_measurements(done.stdout)
    missing = [name for name in MEASUREMENTS if name not in found]
    if missing:
        tail = " / ".join((done.stdout + done.stderr).strip().splitlines()[-3:])
        return {"executed": False, "skipped": f"{program} ran (exit code {done.returncode}) but did not print {', '.join(missing)}: {tail}"}
    units = {"vout_mean": "V", "vout_prev": "V", "vout_pp": "V", "il_mean": "A", "il_pp": "A"}
    comparison = {name: {"solver": q(solver[name], units[name]), "ngspice": q(found[name], units[name]),
                         "relative_difference": q(found[name] / solver[name] - 1.0, "1")} for name in MEASUREMENTS if name != "vout_prev"}
    worst = max(abs(row["relative_difference"]["value"]) for row in comparison.values())
    return {"executed": True, "program": path, "exit_code": done.returncode, "comparison": comparison,
            "change_from_the_period_before": q(found["vout_mean"] - found["vout_prev"], "V"),
            "largest_relative_difference": q(worst, "1"), "agree_within_one_per_cent": worst < 0.01}


# ---------------------------------------------------------------- comparison with the other labs of the design
def other_labs(v_in: float, duty: float, frequency: float, inductance: float, capacitance: float, load: float, ideal: dict) -> dict:
    """The ideal balances of this lab against the two labs that hold the same converter."""
    here = Path(__file__).resolve().parent
    for folder in (here, here.parent):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
    try:
        import buck_open
        import switching_cell
        cell = switching_cell.analyse(v_in, duty, load, frequency, inductance, capacitance, simulate=False)["buck"]
        first = buck_open.calculate(v_in=v_in, v_out=ideal["output"], power=ideal["output"] * ideal["current"], frequency=frequency, inductance=inductance)
    except Exception as error:  # the other labs are not part of this one: report, do not fail
        return {"executed": False, "skipped": f"the other labs could not be used: {type(error).__name__}: {error}"}
    rows = {
        "output_voltage_against_switching_cell": (ideal["output"], cell["output_voltage"]["value"], "V"),
        "inductor_current_against_switching_cell": (ideal["current"], cell["inductor_current"]["value"], "A"),
        "inductor_ripple_against_switching_cell": (ideal["ripple"], cell["inductor_ripple"]["value"], "A"),
        "capacitor_ripple_against_switching_cell": (ideal["capacitor_ripple"], cell["capacitor_ripple"]["value"], "V"),
        "output_current_against_buck_open": (ideal["current"], first["output_current"]["value"], "A"),
        "inductor_ripple_against_buck_open": (ideal["ripple"], first["inductor_ripple_pp"]["value"], "A"),
    }
    worst = max(abs(b / a - 1.0) for a, b, _ in rows.values())
    if worst > 1e-9:
        raise ValueError("internal check failed: the ideal balances differ from those of the other labs of this converter")
    return {"executed": True, "comparison": {name: {"this_lab": q(a, unit), "other_lab": q(b, unit)} for name, (a, b, unit) in rows.items()},
            "largest_relative_difference": q(worst, "1")}


# ---------------------------------------------------------------- the lab
def analyse(v_in: float = 24.0, duty: float = 0.5, frequency: float = 100e3, inductance: float = 150e-6, capacitance: float = 100e-6,
            load: float = 4.8, on_resistance: float = 0.02, off_resistance: float = 1e6, time_step: float = 50e-9,
            stop_time: float = 20e-3, ngspice: bool = True) -> dict:
    for name, value in (("v-in", v_in), ("frequency", frequency), ("inductance", inductance), ("capacitance", capacitance), ("load", load),
                        ("on-resistance", on_resistance), ("off-resistance", off_resistance), ("time-step", time_step), ("stop-time", stop_time)):
        positive(name, value)
    if isinstance(duty, bool) or not isinstance(duty, (int, float)) or not 0.0 < duty < 1.0:
        raise ValueError("duty must lie between 0 and 1")
    if off_resistance < 1000.0 * on_resistance:
        raise ValueError("off-resistance must be at least a thousand times the on-resistance, or the switch is no switch")
    period = 1.0 / frequency
    if duty * period <= GATE_EDGE or (1.0 - duty) * period <= GATE_EDGE:
        raise ValueError(f"duty leaves a pulse or a gap shorter than the edge of the gate pulse ({GATE_EDGE:g} s)")
    steps = whole("the period must be a whole number of time steps", period / time_step, 2)
    periods = whole("stop-time must be a whole number of periods", stop_time / period, 40)
    circuit = (v_in, duty, frequency, inductance, capacitance, load)
    ideal = balances(*circuit, 0.0, 1.0)   # no resistance when closed: what the open switch is does not matter
    model = balances(*circuit, on_resistance, off_resistance)

    run = transient(*circuit, on_resistance, off_resistance, steps, periods, detail=True)
    last = last_period(run, steps, v_in, load, on_resistance, off_resistance)
    mean_v, mean_i = run["mean_v"], run["mean_i"]
    change = [mean_v[0]] + [b - a for a, b in zip(mean_v, mean_v[1:])]

    # Start-up: the peaks, and the mean of every other period for the first part of the run.
    peak_v = max(range(periods), key=lambda n: run["extremes"][n][3])
    peak_i = max(range(periods), key=lambda n: run["extremes"][n][1])
    shown = min(periods, max(40, round(9.0 * model["time_constant"] / period)))
    startup_rows = [{"time": q((n + 0.5) * period, "s"), "output_mean": q(mean_v[n], "V"), "inductor_current_mean": q(mean_i[n], "A")}
                    for n in range(0, shown, 2)]

    # Steady state: the largest change of the period mean within half a ring of the filter.
    rings = model["ring_frequency"] > 0.0
    window = max(2, math.ceil(frequency / (2.0 * model["ring_frequency"]))) if rings else max(2, math.ceil(model["time_constant"] / period))
    window = min(window, periods // 4)
    windows = [(start, max(abs(x) for x in change[start:start + window])) for start in range(0, periods - window + 1, window)]
    loud = [k for k, (_, largest) in enumerate(windows) if largest >= TOLERANCE]
    settled = not loud or loud[-1] < len(windows) - 1
    settled_periods = 0 if not loud else (windows[loud[-1]][0] + window)
    # The envelope of the change that the filter predicts: the ring of a step of the mean switch-node voltage.
    natural = 2.0 * math.pi * model["resonance"]
    envelope_start = period * model["output"] * natural * natural / (2.0 * math.pi * model["ring_frequency"]) if rings else None

    def stopped(count: int) -> dict:
        return {"stop_time": q(count * period, "s"), "periods": count, "output_mean": q(mean_v[count - 1], "V"),
                "change_from_the_period_before": q(mean_v[count - 1] - mean_v[count - 2], "V"),
                "difference_from_the_analytical_value": q(mean_v[count - 1] - model["output"], "V")}

    stops = sorted({max(2, round(share * periods)) for share in STOP_SHARES})

    # The time step: coarser grids move the switching instants.
    def step_row(count: int, result: dict, reading: dict) -> dict:
        on_time = result["on_steps"] * result["step"]
        seen = balances(v_in, on_time / period, frequency, inductance, capacitance, load, on_resistance, off_resistance)
        return {"time_step": q(result["step"], "s"), "steps_per_period": count, "closes_at": q(result["close"] * result["step"], "s"),
                "opens_at": q(result["open"] * result["step"], "s"), "on_time": q(on_time, "s"), "duty_seen": q(on_time / period, "1"),
                "output_mean": q(reading["output"], "V"), "difference_from_the_analytical_value": q(reading["output"] - model["output"], "V"),
                "analytical_value_for_the_duty_seen": q(seen["output"], "V"),
                "largest_error_a_step_can_cause": q(v_in * result["step"] / period * load / (load + model["source_resistance"]), "V"),
                "inductor_ripple": q(reading["ripple"], "A"), "capacitor_ripple": q(reading["capacitor_ripple"], "V")}

    step_rows = [step_row(steps, run, last)]
    for count in STEPS_PER_PERIOD:
        if count >= steps:
            continue
        try:
            coarse = transient(*circuit, on_resistance, off_resistance, count, periods)
        except ValueError:
            continue  # the pulse does not fit this grid
        step_rows.append(step_row(count, coarse, last_period(coarse, count, v_in, load, on_resistance, off_resistance)))

    # The switch resistance: simulated and predicted output.
    def resistance_row(resistance: float, off: float, reading: dict) -> dict:
        predicted = balances(*circuit, resistance, off)
        return {"on_resistance": q(resistance, "Ohm"), "predicted_output": q(predicted["output"], "V"), "simulated_output": q(reading["output"], "V"),
                "difference": q(reading["output"] - predicted["output"], "V"), "below_the_ideal_output": q(ideal["output"] - reading["output"], "V")}

    limit_run = transient(*circuit, NEGLIGIBLE_ON, NEGLIGIBLE_OFF, steps, periods)
    limit = last_period(limit_run, steps, v_in, load, NEGLIGIBLE_ON, NEGLIGIBLE_OFF)
    resistance_rows = [resistance_row(0.0, NEGLIGIBLE_OFF, limit), resistance_row(on_resistance, off_resistance, last)]
    for factor in RESISTANCE_FACTORS:
        other = transient(*circuit, factor * on_resistance, off_resistance, steps, periods)
        resistance_rows.append(resistance_row(factor * on_resistance, off_resistance, last_period(other, steps, v_in, load, factor * on_resistance, off_resistance)))
    resistance_rows.sort(key=lambda row: row["on_resistance"]["value"])

    def against(simulated: dict, reference: dict) -> dict:
        rows = {"output_voltage": ("output", "V"), "inductor_current": ("current", "A"), "inductor_ripple": ("ripple", "A"),
                "capacitor_ripple": ("capacitor_ripple", "V")}
        out = {name: {"analytical": q(reference[key], unit), "simulated": q(simulated[key], unit),
                      "relative_difference": q(simulated[key] / reference[key] - 1.0, "1")} for name, (key, unit) in rows.items()}
        out["largest_relative_difference"] = q(max(abs(row["relative_difference"]["value"]) for row in out.values()), "1")
        return out

    comparison = against(last, model)
    limit_comparison = against(limit, ideal)
    exact_grid = abs(run["on_steps"] * run["step"] - duty * period) < 1e-9 * period
    if settled and exact_grid and abs(last["output"] - model["output"]) > 1e-6 * model["output"] + 20.0 * TOLERANCE:
        raise ValueError("internal check failed: in steady state the simulated mean output differs from the balances")
    if settled and abs(last["power_in"] - last["power_out"] - last["power_switches"]) > 1e-3 * last["power_in"]:
        raise ValueError("internal check failed: input power, load power and the loss in the switches do not add up")

    # The last two periods, and the steps around the instant at which the upper switch opens.
    rows = run["samples"]
    offset = len(rows) - 1 - 2 * steps

    def sample(index: int) -> dict:
        current, voltage, on = rows[index]
        place = (index - offset) % steps
        return {"time": q((index - offset) * run["step"], "s"), "gate": q(gate_voltage(place * run["step"], duty, period), "V"),
                "upper_switch_closed": on, "switch_node": q((run["high"] if on else run["low"]) - run["source"] * current, "V"),
                "inductor_current": q(current, "A"), "output_voltage": q(voltage, "V")}

    thin = max(1, steps // 100)
    marks = {offset + n * steps + j for n in (0, 1) for j in (run["close"] - 1, run["close"], run["open"] % steps - 1, run["open"] % steps)}
    waveform = [sample(index) for index in range(offset, len(rows)) if (index - offset) % thin == 0 or index in marks]
    opening = offset + run["open"] if run["open"] <= steps else offset + run["open"] - steps
    reach = min(4, run["on_steps"] - 1, steps - run["on_steps"] - 1)
    edge = [sample(index) for index in range(opening - reach, opening + reach + 1) if offset <= index < len(rows)]

    text = netlist(*circuit, on_resistance, off_resistance, time_step, stop_time)
    solver_measurements = {"vout_mean": last["output"], "vout_prev": mean_v[-2], "vout_pp": last["capacitor_ripple"],
                           "il_mean": last["current"], "il_pp": last["ripple"]}

    def state(point: dict) -> dict:
        return {"output_voltage": q(point["output"], "V"), "inductor_current": q(point["current"], "A"),
                "inductor_ripple": q(point["ripple"], "A"), "capacitor_ripple": q(point["capacitor_ripple"], "V")}

    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"v_in": q(v_in, "V"), "duty": q(duty, "1"), "frequency": q(frequency, "Hz"), "period": q(period, "s"),
                   "inductance": q(inductance, "H"), "capacitance": q(capacitance, "F"), "load": q(load, "Ohm"),
                   "on_resistance": q(on_resistance, "Ohm"), "off_resistance": q(off_resistance, "Ohm"),
                   "time_step": q(time_step, "s"), "steps_per_period": steps, "stop_time": q(stop_time, "s"), "periods": periods,
                   "gate": {"low": q(GATE_LOW, "V"), "high": q(GATE_HIGH, "V"), "threshold": q(GATE_THRESHOLD, "V"), "edge": q(GATE_EDGE, "s"),
                            "crosses_upwards_at": q(crossings(duty, period)[0], "s"), "crosses_downwards_at": q(crossings(duty, period)[1], "s")}},
        "assumed": ASSUMED,
        "netlist": {"text": text, "lines": text.count("\n"), "file_name": "buck_open_loop.cir", "run_with": "ngspice -b buck_open_loop.cir",
                    "status": "run with ngspice 42 at its default values while the lesson was written, where it agreed with the solver of this "
                              "lab within 0.1 %; whether it was run now is stated under 'ngspice'",
                    "recorded_run": {"program": RECORDED_RUN["program"], "output_voltage": q(RECORDED_RUN["vout_mean"], "V"),
                                     "capacitor_ripple": q(RECORDED_RUN["vout_pp"], "V"), "inductor_current": q(RECORDED_RUN["il_mean"], "A"),
                                     "inductor_ripple": q(RECORDED_RUN["il_pp"], "A"),
                                     "largest_relative_difference_from_the_solver": q(RECORDED_RUN["largest_relative_difference"], "1")}},
        "analytical": {
            "ideal_switches": state(ideal),
            "with_switch_resistance": {
                **state(model), "resistance_in_series_with_the_inductor": q(model["source_resistance"], "Ohm"),
                "mean_switch_node_voltage_unloaded": q(model["node_mean"], "V"),
                "output_below_the_ideal_value": q(ideal["output"] - model["output"], "V"),
                "drop_across_the_on_resistance": q(model["source_resistance"] * model["current"], "V")},
            "filter": {"resonance": q(model["resonance"], "Hz"), "quality": q(model["quality"], "1"), "ring_frequency": q(model["ring_frequency"], "Hz"),
                       "time_constant_of_the_ring": q(model["time_constant"], "s"),
                       "periods_per_ring": q(frequency / model["ring_frequency"], "1") if rings else None},
        },
        "startup": {
            "peak_output_voltage": q(run["extremes"][peak_v][3], "V"), "peak_output_voltage_in_period": peak_v + 1,
            "time_of_peak_output_voltage": q((peak_v + 0.5) * period, "s"),
            "peak_inductor_current": q(run["extremes"][peak_i][1], "A"), "peak_inductor_current_in_period": peak_i + 1,
            "time_of_peak_inductor_current": q((peak_i + 0.5) * period, "s"),
            "peak_output_over_steady_output": q(run["extremes"][peak_v][3] / model["output"], "1"),
            "peak_current_over_steady_current": q(run["extremes"][peak_i][1] / model["current"], "1"),
            "rows": startup_rows,
        },
        "steady_state": {
            "criterion": "the largest change of the period mean of the output voltage within half a ring of the filter stays below the tolerance",
            "tolerance": q(TOLERANCE, "V"), "window_periods": window, "reached": settled,
            "settled_after_periods": settled_periods if settled else None,
            "settled_after": q(settled_periods * period, "s") if settled else None,
            "settled_after_time_constants": q(settled_periods * period / model["time_constant"], "1") if settled else None,
            "simulated_time_constants": q(stop_time / model["time_constant"], "1"),
            "largest_change_in_the_last_window": q(windows[-1][1], "V"),
            "predicted_envelope_of_the_change_at_time_zero": q(envelope_start, "V") if rings else None,
            "envelope": [{"time": q((start + window / 2.0) * period, "s"), "largest_change": q(largest, "V")} for start, largest in windows],
            "last_period": {
                "output_voltage": q(last["output"], "V"), "change_from_the_period_before": q(last["change"], "V"),
                "inductor_current": q(last["current"], "A"), "inductor_current_min": q(last["current_min"], "A"),
                "inductor_current_max": q(last["current_max"], "A"), "inductor_ripple": q(last["ripple"], "A"),
                "capacitor_ripple": q(last["capacitor_ripple"], "V"), "input_power": q(last["power_in"], "W"),
                "load_power": q(last["power_out"], "W"), "loss_in_the_switches": q(last["power_switches"], "W"),
                "switching_loss": q(0.0, "W"),
            },
        },
        "against_stop_time": [stopped(count) for count in stops],
        "against_time_step": step_rows,
        "against_on_resistance": resistance_rows,
        "comparison": {**comparison, "the_time_step_keeps_the_duty_cycle": exact_grid,
                       "agree_within_one_per_mille": settled and comparison["largest_relative_difference"]["value"] < 1e-3},
        "ideal_limit": {"on_resistance": q(NEGLIGIBLE_ON, "Ohm"), "off_resistance": q(NEGLIGIBLE_OFF, "Ohm"), **limit_comparison,
                        "agree_within_one_per_mille": settled and limit_comparison["largest_relative_difference"]["value"] < 1e-3},
        "other_labs": other_labs(*circuit, ideal),
        "waveforms": waveform,
        "edge": {"upper_switch_opens_at_step": run["open"] % steps, "rows": edge},
        "ngspice": ngspice_check(text, solver_measurements, ngspice),
        "not_modelled": ["switching loss", "ringing of the switch node", "dead time and the conduction of a diode", "reverse recovery",
                         "series resistance of inductor and capacitor", "any control loop"],
        "assumptions": ["Two ideal switches, each a small resistance when closed and a large one when open, that change in no time and are never "
                        "closed together or open together.", "Ideal inductor and capacitor that start empty; a resistive load; no control loop."],
        "limitations": ["A simulation of ideal elements, not a measurement.",
                        "The solver has a fixed step and moves every switching instant to its grid; ngspice chooses its own steps.",
                        "The numbers come from the solver of this lab; ngspice is a cross-check that is skipped, and reported as skipped, where it is absent."],
    }


@functools.lru_cache(maxsize=1)
def default() -> dict:
    """The lab at its default values, computed once (for the figures and the tests); ngspice is not looked for."""
    return analyse(ngspice=False)


def main() -> dict | None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v-in", type=float, default=24.0, help="input voltage in V (default: %(default)s)")
    parser.add_argument("--duty", type=float, default=0.5, help="share of the period with the upper switch on (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=100e3, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=150e-6, help="L in H (default: %(default)s)")
    parser.add_argument("--capacitance", type=float, default=100e-6, help="C in F (default: %(default)s)")
    parser.add_argument("--load", type=float, default=4.8, help="load resistance in Ohm (default: %(default)s)")
    parser.add_argument("--on-resistance", type=float, default=0.02, help="resistance of a closed switch in Ohm, assumed (default: %(default)s)")
    parser.add_argument("--off-resistance", type=float, default=1e6, help="resistance of an open switch in Ohm, assumed (default: %(default)s)")
    parser.add_argument("--time-step", type=float, default=50e-9, help="time step in s, assumed (default: %(default)s)")
    parser.add_argument("--stop-time", type=float, default=20e-3, help="simulated time in s, assumed (default: %(default)s)")
    parser.add_argument("--no-ngspice", action="store_true", help="do not look for ngspice")
    parser.add_argument("--netlist", action="store_true", help="print the netlist alone, as text")
    args = parser.parse_args()
    values = (args.v_in, args.duty, args.frequency, args.inductance, args.capacitance, args.load, args.on_resistance, args.off_resistance,
              args.time_step, args.stop_time)
    if args.netlist:
        analyse_inputs_only(*values)
        sys.stdout.write(netlist(*values))
        return None
    return analyse(*values, ngspice=not args.no_ngspice)


def analyse_inputs_only(v_in, duty, frequency, inductance, capacitance, load, on_resistance, off_resistance, time_step, stop_time) -> None:
    """Refuse what analyse() refuses, without running the solver (for --netlist)."""
    for name, value in (("v-in", v_in), ("frequency", frequency), ("inductance", inductance), ("capacitance", capacitance), ("load", load),
                        ("on-resistance", on_resistance), ("off-resistance", off_resistance), ("time-step", time_step), ("stop-time", stop_time)):
        positive(name, value)
    if not 0.0 < duty < 1.0:
        raise ValueError("duty must lie between 0 and 1")
    period = 1.0 / frequency
    if duty * period <= GATE_EDGE or (1.0 - duty) * period <= GATE_EDGE:
        raise ValueError(f"duty leaves a pulse or a gap shorter than the edge of the gate pulse ({GATE_EDGE:g} s)")
    whole("stop-time must be a whole number of periods", stop_time / period, 40)


def run_cli(main_function) -> None:
    """Print the lab result as JSON; on invalid input print 'error: ...' to stderr and exit with code 2."""
    try:
        result = main_function()
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(2)
    if result is not None:
        json.dump(result, sys.stdout, indent=2, ensure_ascii=False, allow_nan=False)
        sys.stdout.write("\n")


if __name__ == "__main__":
    run_cli(main)
