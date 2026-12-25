"""Lab - Conducted noise of the 24 V buck cell: two modes, one assumed limit, a first filter.

Purpose
    Take the 24 V -> 12 V, 2.5 A, 100 kHz cell of labs/power-electronics/switching_cell.py and
    ask what it sends back into its supply lines. Two sources are modelled. The current of the
    upper switch is a train of pulses: what the input capacitor does not absorb flows out on
    one supply line and back on the other (differential mode). The switch node jumps by the
    input voltage at every edge and drives a current through a stray capacitance to the
    chassis: it flows out on both lines and back through the chassis (common mode). Both are
    read as a voltage across a measuring impedance on each supply line, harmonic by harmonic,
    compared with one assumed limit line, and a filter is sized for the attenuation that is
    missing: an inductor and a capacitor for the differential mode, a common-mode choke with
    two small capacitors to chassis for the common mode. Then the same filters are computed
    with the parasitic capacitance of the inductors and the inductance of the capacitors.

Inputs (SI units)
    --v-high             input voltage in V (default 24)
    --duty               share of the period with the upper switch on (default 0.5)
    --load               load resistance in Ohm (default 4.8)
    --frequency          switching frequency in Hz (default 100e3)
    --inductance         inductance of the cell in H (default 150e-6)
    --edge-time          time the switch-node voltage and the switch current take for an edge, in s (default 40e-9)
    --stray-capacitance  capacitance from the switch node to chassis in F (default 20e-12)
    --limit              the assumed limit in dB(uV) (default 52)
    --margin             the margin kept below the limit in dB (default 6)
    --dm-inductance      inductance of the differential-mode filter in H (default: sized by the lab)
    --cm-inductance      inductance of the common-mode choke in H (default: sized by the lab)
    --no-sweep           skip the rows against the differential-mode inductance

Assumptions
    Every value that is not taken from switching_cell.py is assumed and describes no product,
    no measurement set-up and no standard; they are listed in ASSUMED. The measuring impedance
    is a pure resistance on each supply line, towards the chassis, at every frequency, and the
    supply behind it carries no noise. The limit is one flat line over one frequency range,
    taken from no standard. The level of a harmonic is the RMS value of its sinusoid in
    dB(uV) = 20 log10(V / 1 uV). The switch current follows the inductor current during the
    on-time and has straight edges; the switch-node voltage is a trapezoid with the same
    edges. Linear circuit, each harmonic on its own.

Outputs (JSON)
    running_design    what is taken from switching_cell.py and how the pulse train agrees with it
    differential_mode the harmonics of the switch current, the envelope and its two corners, the
                      impedance of the input capacitor, the level on a supply line
    common_mode       the harmonics of the switch-node voltage, the current through the stray
                      capacitance, the level on a supply line
    limit             the assumed line, and for each mode the deciding harmonic, the attenuation
                      it needs and the filter corner that gives it
    parasitics        the assumed parasitics of the filter parts
    filter            the chosen parts, their corner frequencies, the attenuation with ideal parts
                      and with parasitics at named frequencies, the self-resonances
    after             levels and margins after filtering, per mode and for both modes adding in phase
    against_dm_inductance   the rows of the interactive figure
    spectrum          every harmonic up to the end of the assumed range, before and after
    waveforms         the corner points of the switch current and of the switch-node voltage

Validation performed by the script
    The Fourier coefficients, derived from the kinks of the straight-line waveforms, equal a
    discrete Fourier sum over the sampled waveforms. Without edges the average and the RMS of
    the pulse train equal those of the upper position in switching_cell.py, and the ripple is
    that of the cell. The harmonics add up to the RMS value (Parseval). No harmonic exceeds its
    envelope. With ideal parts the attenuation far above the corner approaches 40 dB per
    decade. The lab raises an error if one of these fails.

Limits
    A model for sizing a first filter, not a prediction of a measured spectrum and not
    compliance guidance. A real measurement set-up, its detectors and its limits are defined by
    the EMC standards (the CISPR publications among them); nothing of them is reproduced here.
    The inductance of the input capacitor and of the layout, ringing at the edges, reverse
    recovery, coupling between filter parts, saturation and the loss of the cores, the leakage
    inductance of the choke and other stray capacitances are left out; each of them changes a
    real spectrum, mostly at high frequencies. The filters are not damped and their effect on
    the control loop is not examined.

Reproduce
    python labs/power-electronics/emi_conducted.py
    python labs/power-electronics/emi_conducted.py --edge-time 10e-9
    python labs/power-electronics/emi_conducted.py --dm-inductance 2.2e-6 --no-sweep
"""
from __future__ import annotations

import argparse
import cmath
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import inverter_core as core  # noqa: E402
import switching_cell  # noqa: E402

MODEL = "aipe-academy-conducted-emi-1"
q = core.q

# Assumed values (no product, no measurement set-up, no standard): see ASSUMED.
EDGE_TIME = 40e-9                 # s, of the switch-node voltage and of the switch current
STRAY_CAPACITANCE = 20e-12        # F, switch node to chassis
INPUT_CAPACITANCE = 10e-6         # F, at the input of the cell
INPUT_ESR = 0.05                  # Ohm, of that capacitor
LINE_IMPEDANCE = 50.0             # Ohm, measuring impedance on each supply line
LIMIT = 52.0                      # dB(uV), the assumed flat limit
RANGE_START = 250e3               # Hz, where the assumed limit begins
RANGE_STOP = 20e6                 # Hz, where it ends
MARGIN = 6.0                      # dB, kept below the limit
DM_CAPACITANCE = 2.2e-6           # F, capacitor of the differential-mode filter
DM_INDUCTANCES = (1e-6, 1.5e-6, 2.2e-6, 3.3e-6, 4.7e-6, 6.8e-6, 10e-6, 15e-6, 22e-6, 33e-6, 47e-6)   # H, available
CM_INDUCTANCES = (0.47e-3, 0.68e-3, 1e-3, 1.5e-3, 2.2e-3, 3.3e-3, 4.7e-3, 6.8e-3, 10e-3)              # H, available
CHASSIS_CAPACITANCES = (0.22e-9, 0.33e-9, 0.47e-9, 0.68e-9, 1e-9, 1.5e-9, 2.2e-9, 3.3e-9, 4.7e-9)       # F, available
CHASSIS_ALLOWANCE = 2.4e-9        # F, capacitance from the supply lines to chassis that the equipment allows this converter in all
INDUCTOR_CAPACITANCE = 10e-12     # F, parasitic, across the differential-mode inductor
CHOKE_CAPACITANCE = 10e-12        # F, parasitic, across the common-mode choke
INDUCTOR_LOSS = 10e3              # Ohm, across the differential-mode inductor: its loss at self-resonance
CHOKE_LOSS = 30e3                 # Ohm, across the common-mode choke: its loss at self-resonance
CAPACITOR_INDUCTANCE = 5e-9       # H, parasitic, in series with each filter capacitor
CAPACITOR_ESR = 0.01              # Ohm, of the differential-mode filter capacitor
NAMED = (1e6, 3e6, 10e6, 20e6)    # Hz, where the attenuation is printed beside the deciding harmonic
SAMPLES = 20000                   # samples per period of the numerical check
FLOOR = 1e-12                     # V, a level below this is printed as this

ASSUMED = [
    "Edge time of the switch-node voltage and of the switch current: 40 ns, straight edges.",
    "Stray capacitance from the switch node to chassis: 20 pF.",
    "Input capacitor of the cell: 10 uF with 0.05 Ohm of series resistance, no inductance.",
    "Measuring impedance: a resistance of 50 Ohm from each supply line to chassis at every frequency; a supply without noise behind it.",
    "Limit: 52 dB(uV), flat, from 250 kHz to 20 MHz; margin kept below it: 6 dB. Taken from no standard.",
    "Differential-mode filter: a capacitor of 2.2 uF; inductances available: 1, 1.5, 2.2, 3.3, 4.7, 6.8, 10, 15, 22, 33, 47 uH.",
    "Common-mode filter: chokes available from 0.47 mH to 10 mH and capacitors to chassis from 0.22 nF to 4.7 nF, in the same steps.",
    "Capacitance from the supply lines to chassis: at most 2.4 nF in all, an allowance of the equipment the converter is built into. "
    "Taken from no standard. (In mains-fed equipment the mains voltage drives a current through such capacitors, which safety standards "
    "limit; at 24 V that is not what limits them.)",
    "Parasitics: 10 pF across the differential-mode inductor and across the choke, with 10 kOhm and 30 kOhm across them for their loss at "
    "self-resonance; 5 nH in series with each filter capacitor, 0.01 Ohm in series with the differential-mode capacitor.",
]


# ----------------------------------------------------------------------------- straight-line waveforms and their series

def pulse_knots(point: dict, duty: float, period: float, edge: float) -> list[tuple[float, float]]:
    """Current of the upper switch over one period: up in `edge`, along the inductor current, down in `edge`."""
    on = duty * period
    slope = point["ripple"] / on
    return [(0.0, 0.0), (edge, point["minimum"] + slope * edge), (on, point["maximum"]), (on + edge, 0.0), (period, 0.0)]


def node_knots(v_high: float, duty: float, period: float, edge: float) -> list[tuple[float, float]]:
    """Switch-node voltage over one period: a trapezoid with the edges of the current."""
    on = duty * period
    return [(0.0, 0.0), (edge, v_high), (on, v_high), (on + edge, 0.0), (period, 0.0)]


def kinks(knots: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Where the slope of a periodic straight-line waveform changes, and by how much: (time, change of slope)."""
    slopes = [(b[1] - a[1]) / (b[0] - a[0]) if b[0] > a[0] else 0.0 for a, b in zip(knots, knots[1:])]
    return [(knots[k][0], slopes[k] - slopes[k - 1]) for k in range(len(slopes))]


def coefficient(knots: list[tuple[float, float]], period: float, order: int) -> complex:
    """Complex Fourier coefficient c_n of a continuous straight-line waveform, n >= 1.

    The second derivative of such a waveform is a row of impulses, one at each kink, of the size of the change of
    slope. Differentiating twice multiplies c_n by (j n w0)^2, so c_n = -sum(change * exp(-j n w0 t)) / (T (n w0)^2).
    """
    w = 2.0 * math.pi * order / period
    return -sum(change * cmath.exp(-1j * w * t) for t, change in kinks(knots)) / (period * w * w)


def amplitude(knots: list[tuple[float, float]], period: float, order: int) -> float:
    return 2.0 * abs(coefficient(knots, period, order))


def value_at(knots: list[tuple[float, float]], t: float) -> float:
    for (t0, x0), (t1, x1) in zip(knots, knots[1:]):
        if t <= t1:
            return x0 if t1 == t0 else x0 + (x1 - x0) * (t - t0) / (t1 - t0)
    return knots[-1][1]


def sampled_amplitude(knots: list[tuple[float, float]], period: float, order: int, samples: int = SAMPLES) -> float:
    """Amplitude of one harmonic by a discrete Fourier sum over samples at the middle of each step."""
    values = [value_at(knots, (k + 0.5) * period / samples) for k in range(samples)]
    a = math.fsum(x * math.cos(2.0 * math.pi * order * (k + 0.5) / samples) for k, x in enumerate(values)) * 2.0 / samples
    b = math.fsum(x * math.sin(2.0 * math.pi * order * (k + 0.5) / samples) for k, x in enumerate(values)) * 2.0 / samples
    return math.hypot(a, b)


def mean_and_rms(knots: list[tuple[float, float]], period: float) -> tuple[float, float]:
    """Average and RMS of a straight-line waveform, exactly."""
    area = square = 0.0
    for (t0, x0), (t1, x1) in zip(knots, knots[1:]):
        area += (t1 - t0) * (x0 + x1) / 2.0
        square += (t1 - t0) * (x0 * x0 + x0 * x1 + x1 * x1) / 3.0
    return area / period, math.sqrt(square / period)


def envelope(height: float, on: float, edge: float, period: float, frequency: float) -> float:
    """Upper bound of the harmonic amplitude of a pulse of the given height: flat, then 1/f, then 1/f^2."""
    return 2.0 * height * on / period * min(1.0, 1.0 / (math.pi * frequency * on)) * min(1.0, 1.0 / (math.pi * frequency * edge))


def cm_current_envelope(v_high: float, on: float, edge: float, period: float, stray: float, frequency: float) -> float:
    """Upper bound of the harmonic amplitude of the current through the stray capacitance (its own impedance alone)."""
    return 2.0 * math.pi * frequency * stray * envelope(v_high, on, edge, period, frequency)


# ----------------------------------------------------------------------------- impedances and the two noise paths

def z_capacitor(f: float, c: float, esr: float = 0.0, esl: float = 0.0) -> complex:
    w = 2.0 * math.pi * f
    return esr + 1j * w * esl + 1.0 / (1j * w * c)


def z_inductor(f: float, inductance: float, parallel_capacitance: float = 0.0, parallel_resistance: float = 0.0) -> complex:
    """An inductor; with parasitics, a capacitance and a loss resistance lie across it."""
    w = 2.0 * math.pi * f
    z = 1j * w * inductance
    return z if parallel_capacitance == 0.0 else z / (1.0 + z * (1j * w * parallel_capacitance + 1.0 / parallel_resistance))


def parallel(a: complex, b: complex) -> complex:
    return a * b / (a + b)


def dbuv(volts_rms: float) -> float:
    """Level of an RMS voltage in dB(uV)."""
    return 20.0 * math.log10(max(volts_rms, FLOOR) / 1e-6)


def dm_line_voltage(f: float, current: float, z_in: complex, parts: dict | None = None, real: bool = False) -> float:
    """Amplitude of the voltage that a harmonic of the switch current puts across the measuring impedance of one line.

    The two measuring impedances lie in series across the lines, so each sees half of the voltage between the lines.
    Without a filter that is the voltage across the input capacitor; with one, an inductor follows the capacitor and
    a second capacitor lies across the lines at the side of the measuring impedances.
    """
    both = 2.0 * LINE_IMPEDANCE
    if parts is None:
        return abs(current * parallel(z_in, both)) / 2.0
    z_l = z_inductor(f, parts["dm_inductance"], INDUCTOR_CAPACITANCE if real else 0.0, INDUCTOR_LOSS)
    z_c = z_capacitor(f, parts["dm_capacitance"], CAPACITOR_ESR if real else 0.0, CAPACITOR_INDUCTANCE if real else 0.0)
    shunt = parallel(z_c, both)
    return abs(current * z_in / (z_in + z_l + shunt) * shunt) / 2.0


def cm_line_voltage(f: float, voltage: float, stray: float, parts: dict | None = None, real: bool = False) -> float:
    """Amplitude of the voltage that a harmonic of the switch-node voltage puts across the measuring impedance of one line.

    The current through the stray capacitance returns over both lines, so the two measuring impedances lie in
    parallel. With a filter, two capacitors from the lines to chassis close the path at the converter and the choke
    stands between them and the measuring impedances.
    """
    both = LINE_IMPEDANCE / 2.0
    z_s = z_capacitor(f, stray)
    if parts is None:
        return abs(voltage / (z_s + both)) * both
    z_l = z_inductor(f, parts["cm_inductance"], CHOKE_CAPACITANCE if real else 0.0, CHOKE_LOSS)
    z_y = z_capacitor(f, 2.0 * parts["chassis_capacitance"], 0.0, CAPACITOR_INDUCTANCE / 2.0 if real else 0.0)
    source = voltage / (z_s + parallel(z_y, z_l + both))
    return abs(source * z_y / (z_y + z_l + both)) * both


def corner(inductance: float, capacitance: float) -> float:
    return 1.0 / (2.0 * math.pi * math.sqrt(inductance * capacitance))


# ----------------------------------------------------------------------------- the limit and what it asks of a filter

def requirement(rows: list[dict], key: str, limit: float, margin: float) -> dict:
    """The harmonic inside the assumed range that asks for the lowest filter corner, with a filter of 40 dB per decade."""
    inside = [row for row in rows if RANGE_START <= row["frequency"] <= RANGE_STOP]
    lowest = inside[0]
    needs = [(row["frequency"] / 10.0 ** (max(row[key] - limit + margin, 0.0) / 40.0), row) for row in inside if row[key] - limit + margin > 0.0]
    if not needs:
        return {"needed": False, "row": lowest, "attenuation": 0.0, "corner": lowest["frequency"], "lowest_decides": True, "first": []}
    wanted, row = min(needs, key=lambda item: item[0])
    return {"needed": True, "row": row, "attenuation": row[key] - limit + margin, "corner": wanted, "lowest_decides": row is lowest,
            "first": [(item[1], item[1][key] - limit + margin, item[0]) for item in needs[:4]]}


def choose(available: tuple[float, ...], least: float) -> float:
    """The smallest available value that is not below what is needed; the largest one if none reaches it."""
    return next((value for value in available if value >= least * (1.0 - 1e-12)), available[-1])


def margins(rows: list[dict], key: str, limit: float) -> dict:
    inside = [row for row in rows if RANGE_START <= row["frequency"] <= RANGE_STOP]
    worst = min(inside, key=lambda row: limit - row[key])
    return {"smallest_margin": q(limit - worst[key], "dB"), "at": q(worst["frequency"], "Hz"),
            "margin_at_lowest_harmonic": q(limit - inside[0][key], "dB")}


def verdict(margin_db: float, wanted: float) -> str:
    if margin_db >= wanted:
        return "limit and margin met"
    return "limit met, margin not" if margin_db >= 0.0 else "above the assumed limit"


# ----------------------------------------------------------------------------- the lab

def spectrum(point: dict, v_high: float, duty: float, frequency: float, edge: float, stray: float, parts: dict) -> list[dict]:
    """Every harmonic up to the end of the assumed range: sources, and the levels on a line before and after (plain numbers)."""
    period = 1.0 / frequency
    current, node = pulse_knots(point, duty, period, edge), node_knots(v_high, duty, period, edge)
    rows = []
    for order in range(1, int(RANGE_STOP / frequency + 1e-9) + 1):
        f = order * frequency
        i_n, v_n = amplitude(current, period, order), amplitude(node, period, order)
        z_in = z_capacitor(f, INPUT_CAPACITANCE, INPUT_ESR)
        row = {"order": order, "frequency": f, "switch_current": i_n, "node_voltage": v_n,
               "cm_current": cm_line_voltage(f, v_n, stray) / (LINE_IMPEDANCE / 2.0)}
        for name, filt, real in (("before", None, False), ("ideal", parts, False), ("real", parts, True)):
            dm = dm_line_voltage(f, i_n, z_in, filt, real) / math.sqrt(2.0)
            cm = cm_line_voltage(f, v_n, stray, filt, real) / math.sqrt(2.0)
            row[f"dm_{name}"], row[f"cm_{name}"], row[f"sum_{name}"] = dbuv(dm), dbuv(cm), dbuv(dm + cm)
        rows.append(row)
    return rows


def dm_row(point: dict, v_high: float, duty: float, frequency: float, edge: float, stray: float, parts: dict, inductance: float,
           limit: float, margin: float, deciding: float) -> dict:
    """One differential-mode inductance: corner, attenuation at the deciding harmonic and the smallest margin, with parasitics."""
    rows = spectrum(point, v_high, duty, frequency, edge, stray, {**parts, "dm_inductance": inductance})
    at = next(row for row in rows if row["frequency"] == deciding)
    real, ideal = margins(rows, "dm_real", limit), margins(rows, "dm_ideal", limit)
    return {
        "dm_inductance": q(inductance, "H"), "corner_frequency": q(corner(inductance, parts["dm_capacitance"]), "Hz"),
        "attenuation_at_deciding_harmonic": q(at["dm_before"] - at["dm_real"], "dB"),
        "attenuation_at_deciding_harmonic_ideal_parts": q(at["dm_before"] - at["dm_ideal"], "dB"),
        "smallest_margin": real["smallest_margin"], "smallest_margin_at": real["at"],
        "smallest_margin_ideal_parts": ideal["smallest_margin"],
        "verdict": verdict(real["smallest_margin"]["value"], margin),
        "inductor_self_resonance": q(corner(inductance, INDUCTOR_CAPACITANCE), "Hz"),
    }


def parts_of(result: dict) -> dict:
    """The filter parts of a result, as the functions of this lab take them."""
    f = result["filter"]
    return {"dm_capacitance": f["differential_mode"]["capacitance"]["value"], "dm_inductance": f["differential_mode"]["inductance"]["value"],
            "cm_inductance": f["common_mode"]["inductance"]["value"], "chassis_capacitance": f["common_mode"]["capacitance_per_line"]["value"],
            "stray_capacitance": result["inputs"]["stray_capacitance"]["value"]}


def attenuation_curve(parts: dict, mode: str, real: bool, frequencies: list[float]) -> list[tuple[float, float]]:
    """Attenuation of one filter in dB against frequency: level without it less level with it, for the same source."""
    out = []
    for f in frequencies:
        if mode == "dm":
            z_in = z_capacitor(f, INPUT_CAPACITANCE, INPUT_ESR)
            ratio = dm_line_voltage(f, 1.0, z_in) / dm_line_voltage(f, 1.0, z_in, parts, real)
        else:
            ratio = cm_line_voltage(f, 1.0, parts["stray_capacitance"]) / cm_line_voltage(f, 1.0, parts["stray_capacitance"], parts, real)
        out.append((f, 20.0 * math.log10(ratio)))
    return out


def analyse(v_high: float = 24.0, duty: float = 0.5, load: float = 4.8, frequency: float = 100e3, inductance: float = 150e-6,
            edge_time: float = EDGE_TIME, stray_capacitance: float = STRAY_CAPACITANCE, limit: float = LIMIT, margin: float = MARGIN,
            dm_inductance: float | None = None, cm_inductance: float | None = None, sweep: bool = True) -> dict:
    for name, value in (("v-high", v_high), ("load", load), ("frequency", frequency), ("inductance", inductance),
                        ("edge-time", edge_time), ("stray-capacitance", stray_capacitance)):
        core.positive(name, value)
    core.finite("limit", limit)
    if isinstance(duty, bool) or not isinstance(duty, (int, float)) or not 0.0 < duty < 1.0:
        raise ValueError("duty must lie between 0 and 1")
    if isinstance(margin, bool) or not isinstance(margin, (int, float)) or not math.isfinite(margin) or margin < 0.0:
        raise ValueError(f"margin must be a finite number that is not negative, got {margin!r}")
    for name, value in (("dm-inductance", dm_inductance), ("cm-inductance", cm_inductance)):
        if value is not None:
            core.positive(name, value)
    period = 1.0 / frequency
    on = duty * period
    if edge_time > 0.2 * min(on, period - on):
        raise ValueError("edge-time must be at most a fifth of the shorter of the on-time and the off-time")
    if 3.0 * frequency > RANGE_STOP:
        raise ValueError(f"frequency must be at most a third of {RANGE_STOP:.0f} Hz, the end of the assumed range of the limit")
    point = switching_cell.cell(v_high, duty, load, frequency, inductance, 100e-6)
    if point["minimum"] <= 0.0:
        raise ValueError("the inductor current must stay positive: with this load and inductance it reaches zero and the pulse is no longer the one modelled")
    current, node = pulse_knots(point, duty, period, edge_time), node_knots(v_high, duty, period, edge_time)

    # ---- the pulse train is the upper position of the cell
    sharp_mean, sharp_rms = mean_and_rms(pulse_knots(point, duty, period, 0.0), period)
    if abs(sharp_mean - point["upper_avg"]) > 1e-12 * point["upper_avg"] or abs(sharp_rms - point["upper_rms"]) > 1e-12 * point["upper_rms"]:
        raise ValueError("internal check failed: without edges the pulse train is not the current of the upper position of the cell")
    mean, rms = mean_and_rms(current, period)
    harmonic_square = math.fsum(amplitude(current, period, n) ** 2 / 2.0 for n in range(1, 4001))
    if abs(mean * mean + harmonic_square - rms * rms) > 1e-4 * rms * rms:
        raise ValueError("internal check failed: the harmonics of the pulse train do not add up to its RMS value")

    # ---- the series against a sampled waveform
    checks = []
    top = int(RANGE_STOP / frequency + 1e-9)
    for order in sorted({1, 2, 3, 4, 5, 7, 10, 31, top}):
        for name, knots, scale in (("switch_current", current, point["maximum"]), ("node_voltage", node, v_high)):
            a, b = amplitude(knots, period, order), sampled_amplitude(knots, period, order)
            checks.append({"order": order, "waveform": name, "series": a, "sampled": b, "difference_over_height": abs(a - b) / scale})
    worst_check = max(row["difference_over_height"] for row in checks)
    if worst_check > 1e-6:
        raise ValueError("internal check failed: the Fourier series and the sampled waveform differ")

    # ---- capacitors to chassis: capped by the assumed allowance of the equipment
    chassis_total = CHASSIS_ALLOWANCE
    fitting = [value for value in CHASSIS_CAPACITANCES if value <= chassis_total / 2.0]
    if not fitting:
        raise ValueError("internal check failed: no available capacitor to chassis stays within the allowance")
    chassis_capacitance = fitting[-1]

    # ---- before the filter, and what the limit asks for
    parts = {"dm_capacitance": DM_CAPACITANCE, "dm_inductance": DM_INDUCTANCES[0], "cm_inductance": CM_INDUCTANCES[0],
             "chassis_capacitance": chassis_capacitance, "stray_capacitance": stray_capacitance}
    before = spectrum(point, v_high, duty, frequency, edge_time, stray_capacitance, parts)
    for row in before:
        if row["switch_current"] > envelope(point["maximum"], on, edge_time, period, row["frequency"]) * (1.0 + 1e-9) \
                or row["node_voltage"] > envelope(v_high, on, edge_time, period, row["frequency"]) * (1.0 + 1e-9) \
                or row["cm_current"] > cm_current_envelope(v_high, on, edge_time, period, stray_capacitance, row["frequency"]) * (1.0 + 1e-9):
            raise ValueError("internal check failed: a harmonic exceeds its envelope")
    need_dm, need_cm = requirement(before, "dm_before", limit, margin), requirement(before, "cm_before", limit, margin)
    dm_least = 1.0 / ((2.0 * math.pi * need_dm["corner"]) ** 2 * DM_CAPACITANCE)
    cm_least = 1.0 / ((2.0 * math.pi * need_cm["corner"]) ** 2 * 2.0 * chassis_capacitance)
    parts["dm_inductance"] = dm_inductance if dm_inductance is not None else choose(DM_INDUCTANCES, dm_least)
    parts["cm_inductance"] = cm_inductance if cm_inductance is not None else choose(CM_INDUCTANCES, cm_least)
    dm_corner = corner(parts["dm_inductance"], DM_CAPACITANCE)
    cm_corner = corner(parts["cm_inductance"], 2.0 * chassis_capacitance)

    # ---- after the filter
    rows = spectrum(point, v_high, duty, frequency, edge_time, stray_capacitance, parts)
    for mode, fc in (("dm", dm_corner), ("cm", cm_corner)):
        far = 30.0 * fc
        slope = attenuation_curve(parts, mode, False, [far, 10.0 * far])
        if abs(slope[1][1] - slope[0][1] - 40.0) > 0.5:
            raise ValueError("internal check failed: with ideal parts the attenuation does not rise by 40 dB per decade")

    def named(mode: str) -> list[dict]:
        need = need_dm if mode == "dm" else need_cm
        fc = dm_corner if mode == "dm" else cm_corner
        frequencies = sorted({need["row"]["frequency"], *(f for f in NAMED if frequency <= f <= RANGE_STOP and abs(f / frequency - round(f / frequency)) < 1e-9)})
        ideal, real = attenuation_curve(parts, mode, False, frequencies), attenuation_curve(parts, mode, True, frequencies)
        return [{"frequency": q(f, "Hz"), "asymptote": q(40.0 * math.log10(f / fc), "dB"), "ideal_parts": q(a, "dB"), "with_parasitics": q(b, "dB")}
                for (f, a), (_, b) in zip(ideal, real)]

    def source_row(row: dict) -> dict:
        return {"order": row["order"], "frequency": q(row["frequency"], "Hz")}

    def need_block(need: dict, key: str) -> dict:
        row = need["row"]
        return {"filter_needed": need["needed"], "deciding_harmonic": source_row(row), "level": q(row[key], "dB(uV)"),
                "required_attenuation": q(need["attenuation"], "dB"), "required_corner": q(need["corner"], "Hz"),
                "the_lowest_harmonic_in_the_range_decides": need["lowest_decides"],
                "first_harmonics_that_need_a_filter": [{"order": r["order"], "frequency": q(r["frequency"], "Hz"), "level": q(r[key], "dB(uV)"),
                                                        "required_attenuation": q(a, "dB"), "required_corner": q(c, "Hz")} for r, a, c in need["first"]]}

    z_first = z_capacitor(need_dm["row"]["frequency"], INPUT_CAPACITANCE, INPUT_ESR)
    after = {name: {mode: margins(rows, f"{mode}_{name}", limit) for mode in ("dm", "cm", "sum")} for name in ("before", "ideal", "real")}
    worst_real = min(after["real"]["dm"]["smallest_margin"]["value"], after["real"]["cm"]["smallest_margin"]["value"])
    result = {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"v_high": q(v_high, "V"), "duty": q(duty, "1"), "load": q(load, "Ohm"), "frequency": q(frequency, "Hz"),
                   "inductance": q(inductance, "H"), "edge_time": q(edge_time, "s"), "stray_capacitance": q(stray_capacitance, "F"),
                   "input_capacitance": q(INPUT_CAPACITANCE, "F"), "input_esr": q(INPUT_ESR, "Ohm"),
                   "line_impedance": q(LINE_IMPEDANCE, "Ohm"), "limit": q(limit, "dB(uV)"), "margin": q(margin, "dB")},
        "running_design": {
            "source": "labs/power-electronics/switching_cell.py",
            "output_voltage": q(point["v_low"], "V"), "inductor_current": q(point["current"], "A"), "inductor_ripple": q(point["ripple"], "A"),
            "pulse_from": q(point["minimum"], "A"), "pulse_to": q(point["maximum"], "A"), "on_time": q(on, "s"),
            "input_current_average_without_edges": q(sharp_mean, "A"), "input_current_rms_without_edges": q(sharp_rms, "A"),
            "input_current_average": q(mean, "A"), "input_current_rms": q(rms, "A"),
            "agrees_with_the_upper_position_of_the_cell": True,
        },
        "differential_mode": {
            "source": "the current of the upper switch that the input capacitor does not absorb",
            "path_impedance": q(2.0 * LINE_IMPEDANCE, "Ohm"),
            "envelope": {"height": q(point["maximum"], "A"), "flat_level": q(2.0 * point["maximum"] * duty, "A"),
                         "first_corner": q(1.0 / (math.pi * on), "Hz"), "second_corner": q(1.0 / (math.pi * edge_time), "Hz")},
            "input_capacitor_impedance_at_deciding_harmonic": q(abs(z_first), "Ohm"),
            "input_capacitor_corner": q(1.0 / (2.0 * math.pi * INPUT_ESR * INPUT_CAPACITANCE), "Hz"),
            "harmonics": [{"order": row["order"], "frequency": q(row["frequency"], "Hz"), "current_amplitude": q(row["switch_current"], "A"),
                           "current_rms": q(row["switch_current"] / math.sqrt(2.0), "A"), "line_level": q(row["dm_before"], "dB(uV)")} for row in before[:15]],
        },
        "common_mode": {
            "source": "the switch-node voltage across the stray capacitance to chassis",
            "path_impedance": q(LINE_IMPEDANCE / 2.0, "Ohm"),
            "voltage_slope": q(v_high / edge_time, "V/s"), "current_pulse": q(stray_capacitance * v_high / edge_time, "A"),
            "envelope": {"height": q(v_high, "V"), "first_corner": q(1.0 / (math.pi * on), "Hz"), "second_corner": q(1.0 / (math.pi * edge_time), "Hz"),
                         "flat_current_between_the_corners": q(4.0 * v_high * stray_capacitance * frequency, "A")},
            "stray_impedance_at_deciding_harmonic": q(abs(z_capacitor(need_cm["row"]["frequency"], stray_capacitance)), "Ohm"),
            "harmonics": [{"order": row["order"], "frequency": q(row["frequency"], "Hz"), "node_voltage_amplitude": q(row["node_voltage"], "V"),
                           "current_amplitude": q(row["cm_current"], "A"), "current_rms": q(row["cm_current"] / math.sqrt(2.0), "A"),
                           "line_level": q(row["cm_before"], "dB(uV)")} for row in before[:15]],
        },
        "limit": {
            "note": "One assumed line, taken from no standard.",
            "level": q(limit, "dB(uV)"), "from": q(RANGE_START, "Hz"), "to": q(RANGE_STOP, "Hz"), "margin": q(margin, "dB"),
            "differential_mode": need_block(need_dm, "dm_before"), "common_mode": need_block(need_cm, "cm_before"),
        },
        "filter": {
            "differential_mode": {
                "capacitance": q(DM_CAPACITANCE, "F"), "least_inductance": q(dm_least, "H"), "inductance": q(parts["dm_inductance"], "H"),
                "corner_frequency": q(dm_corner, "Hz"), "inductor_self_resonance": q(corner(parts["dm_inductance"], INDUCTOR_CAPACITANCE), "Hz"),
                "capacitor_self_resonance": q(corner(CAPACITOR_INDUCTANCE, DM_CAPACITANCE), "Hz"), "attenuation": named("dm"),
            },
            "common_mode": {
                "largest_total_capacitance_to_chassis": q(chassis_total, "F"), "capacitance_per_line": q(chassis_capacitance, "F"),
                "total_capacitance_to_chassis": q(2.0 * chassis_capacitance, "F"),
                "least_inductance": q(cm_least, "H"), "inductance": q(parts["cm_inductance"], "H"), "corner_frequency": q(cm_corner, "Hz"),
                "choke_self_resonance": q(corner(parts["cm_inductance"], CHOKE_CAPACITANCE), "Hz"),
                "capacitor_self_resonance": q(corner(CAPACITOR_INDUCTANCE / 2.0, 2.0 * chassis_capacitance), "Hz"), "attenuation": named("cm"),
            },
        },
        "parasitics": {
            "note": "Assumed; used where a result says 'with parasitics'.",
            "capacitance_across_the_dm_inductor": q(INDUCTOR_CAPACITANCE, "F"), "capacitance_across_the_choke": q(CHOKE_CAPACITANCE, "F"),
            "loss_resistance_across_the_dm_inductor": q(INDUCTOR_LOSS, "Ohm"), "loss_resistance_across_the_choke": q(CHOKE_LOSS, "Ohm"),
            "inductance_in_series_with_each_capacitor": q(CAPACITOR_INDUCTANCE, "H"), "resistance_in_series_with_the_dm_capacitor": q(CAPACITOR_ESR, "Ohm"),
        },
        "after": {
            "before_filtering": after["before"], "ideal_parts": after["ideal"], "with_parasitics": after["real"],
            "note": "sum: both modes adding in phase on one line, the worst case.",
            "verdict": verdict(worst_real, margin),
            "the_sum_stays_below_the_limit": after["real"]["sum"]["smallest_margin"]["value"] >= 0.0,
        },
        "numerical_check": {"samples_per_period": SAMPLES, "rows": checks, "largest_difference_over_height": q(worst_check, "1"),
                            "parseval_relative_difference": q(abs(mean * mean + harmonic_square - rms * rms) / (rms * rms), "1")},
        "spectrum": [{"order": row["order"], "frequency": q(row["frequency"], "Hz"),
                      **{key: q(row[key], "dB(uV)") for key in ("dm_before", "dm_ideal", "dm_real", "cm_before", "cm_ideal", "cm_real", "sum_before", "sum_real")}}
                     for row in rows],
        "waveforms": {
            "note": "One period as straight lines between these points.",
            "switch_current": [{"time": q(t, "s"), "value": q(x, "A")} for t, x in current],
            "node_voltage": [{"time": q(t, "s"), "value": q(x, "V")} for t, x in node],
        },
        "aipe_tool": {"executed": False, "skipped": "no AIPE tool models conducted noise or sizes an EMI filter, so there is nothing to compare with"},
        "assumptions": ASSUMED + ["A linear circuit, each harmonic on its own; the level of a harmonic is the RMS value of its sinusoid."],
        "limitations": [
            "A model for sizing a first filter, not a prediction of a measured spectrum and not compliance guidance.",
            "Measurement set-up, detectors and limits are defined by the EMC standards; nothing of them is reproduced here.",
            "The inductance of the input capacitor and of the layout, ringing at the edges and reverse recovery are left out; they raise a real spectrum at high frequencies.",
            "Coupling between filter parts, saturation and core loss, the leakage inductance of the choke and further stray capacitances are left out.",
            "The filters are not damped, and their effect on the control loop is not examined.",
            "With a duty cycle of one half the even harmonics of the switch-node voltage vanish; at other duty cycles they do not.",
        ],
    }
    if sweep:
        deciding = need_dm["row"]["frequency"]
        result["against_dm_inductance"] = [dm_row(point, v_high, duty, frequency, edge_time, stray_capacitance, parts, value, limit, margin, deciding)
                                           for value in DM_INDUCTANCES]
        attenuations = [row["attenuation_at_deciding_harmonic_ideal_parts"]["value"] for row in result["against_dm_inductance"]]
        if any(b <= a for a, b in zip(attenuations, attenuations[1:])) and deciding > 3.0 * corner(DM_INDUCTANCES[0], DM_CAPACITANCE):
            raise ValueError("internal check failed: with ideal parts a larger inductance does not attenuate more")
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--v-high", type=float, default=24.0, help="input voltage in V (default: %(default)s)")
    parser.add_argument("--duty", type=float, default=0.5, help="share of the period with the upper switch on (default: %(default)s)")
    parser.add_argument("--load", type=float, default=4.8, help="load resistance in Ohm (default: %(default)s)")
    parser.add_argument("--frequency", type=float, default=100e3, help="switching frequency in Hz (default: %(default)s)")
    parser.add_argument("--inductance", type=float, default=150e-6, help="inductance of the cell in H (default: %(default)s)")
    parser.add_argument("--edge-time", type=float, default=EDGE_TIME, help="edge time in s (default: %(default)s)")
    parser.add_argument("--stray-capacitance", type=float, default=STRAY_CAPACITANCE, help="switch node to chassis, in F (default: %(default)s)")
    parser.add_argument("--limit", type=float, default=LIMIT, help="the assumed limit in dB(uV) (default: %(default)s)")
    parser.add_argument("--margin", type=float, default=MARGIN, help="margin kept below the limit in dB (default: %(default)s)")
    parser.add_argument("--dm-inductance", type=float, default=None, help="differential-mode inductance in H (default: sized by the lab)")
    parser.add_argument("--cm-inductance", type=float, default=None, help="common-mode inductance in H (default: sized by the lab)")
    parser.add_argument("--no-sweep", action="store_true", help="skip the rows against the differential-mode inductance")
    args = parser.parse_args()
    return analyse(args.v_high, args.duty, args.load, args.frequency, args.inductance, args.edge_time, args.stray_capacitance,
                   args.limit, args.margin, args.dm_inductance, args.cm_inductance, sweep=not args.no_sweep)


if __name__ == "__main__":
    core.run_cli(main)
