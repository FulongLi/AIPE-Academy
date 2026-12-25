"""Lab - Probing a switching waveform: what the measuring chain adds to it and hides of it.

Purpose
    Take the turn-off and the turn-on of one leg of the 10 kW, 800 V inverter as the circuit
    model of the device lessons computes them (device_core.design_event), call them the true
    waveforms, and pass them through simple models of a measurement:

    bandwidth      the measuring chain (probe and instrument) as a first-order low-pass: the
                   rise time, the peak and the ringing it displays, for a row of bandwidths;
                   the rule that rise times add in quadrature against the exact cascade
    ground lead    the input capacitance of a passive probe with the inductance of its ground
                   lead, found from the geometry of the loop the lead closes, as a resonant
                   circuit: a long lead against a short spring tip
    loading        the probe's capacitance added to the node, and its resistance against the
                   gate-drive resistance
    reference      the gate voltage of the upper switch rides on a switch node that jumps by
                   the DC-link voltage: the common-mode error of a differential probe, of an
                   optically isolated probe and of the difference of two single-ended channels
    skew           a delay between the voltage and the current channel, and the error it
                   makes in the switching energy found from their product

Inputs (SI units)
    --bandwidth          bandwidth of the measuring chain in Hz (default 50e6)
    --lead-loop          circumference of the loop the long ground lead closes, in m (default 0.15)
    --probe-capacitance  input capacitance of the passive probe in F (default 10e-12)
    --skew               delay of the current channel behind the voltage channel in s (default 1e-9)
    --no-sweep           skip the rows against bandwidth and against skew

Assumptions
    Every figure of a probe or an instrument is assumed and describes no product; they are
    listed in ASSUMED. Device, gate drive and circuit are those of device_core.py with the gate
    resistances sized in gate_drive_sizing.py. A probe and an instrument are first-order
    low-passes; the ground lead and the probe's input capacitance are a series resonant circuit
    with an assumed damping resistance; the common-mode rejection of a probe is constant up to
    a corner frequency and falls in proportion to frequency above it. The gate of the upper
    switch is taken as held at its off level during the edge.

Outputs (JSON)
    running_design   what is taken from the device and gate-drive labs: the true edge
    bandwidth        the single-pole relation, the chain of an assumed probe and instrument
                     (quadrature rule against the exact cascade), what the default chain shows
    against_bandwidth  displayed rise time, peak and share of the ringing for each bandwidth
                     (the rows of the interactive figure)
    ground_lead      inductance and resonance of the long lead and of the spring tip, the peak
                     and the first swing of the ringing each displays
    loading          shift of the circuit's own ringing by the probe capacitance; resistance
                     and capacitance of the probe against those of the gate circuit
    reference        common-mode error of each kind of probe against the gate signal
    skew             switching energies from the product of voltage and current, and their
                     error for the given skew and per nanosecond
    ratings          peak voltage at the tip against the assumed rating of the probe

Validation performed by the script
    The true edge is that of device_core.design_event (peak, 10 to 90 % time). The first-order
    filter reproduces the analytic step response and gives a 10 to 90 % rise time of
    ln(9)/(2 pi B). The resonant-circuit integration reproduces the analytic step response.
    The loop formula agrees with a numerical Neumann integral for the long lead. The energy
    found from the stored traces equals the energy the circuit model reports at the terminals.
    A wider chain never shows a lower peak. The lab raises an error if one of these fails.

Limits
    Models of a measurement, not a measurement: nothing here was measured and no instrument is
    described. A real probe is not a first-order system, its capacitance, rejection and voltage
    rating depend on frequency, and the loop of a ground lead is not a circle in free space.
    Noise, quantisation, the delay of each probe, cable reflections and the field the probe
    loop picks up from the commutation loop are not modelled. No reverse recovery and no
    common-source inductance (device_core.py). This lab prepares for the laboratory and does
    not replace it; it is no safety instruction.

Reproduce
    python labs/power-electronics/practice_probing.py
    python labs/power-electronics/practice_probing.py --bandwidth 20e6
    python labs/power-electronics/practice_probing.py --lead-loop 0.05 --no-sweep
"""
from __future__ import annotations

import argparse
import functools
import math

import device_core as dev

MODEL = "practice-probing-v1"
MU0 = 4.0e-7 * math.pi                      # H/m
RISE_FACTOR = math.log(9.0) / (2.0 * math.pi)   # 10 to 90 % rise time of a first-order low-pass, times its bandwidth

# Assumed figures of the measuring equipment (no product): see ASSUMED.
CHAIN_BANDWIDTHS = (20e6, 50e6, 100e6, 200e6, 350e6, 500e6, 1000e6)   # Hz, steps of the interactive figure
CHAIN_BANDWIDTH = 50e6                      # Hz, default step
PROBE_BANDWIDTH = 200e6                     # Hz, the passive probe of the worked chain
INSTRUMENT_BANDWIDTH = 500e6                # Hz, the instrument of the worked chain
PROBE_CAPACITANCE = 10e-12                  # F, input capacitance of the passive probe
PROBE_RESISTANCE = 10e6                     # Ohm, input resistance of the passive probe
PROBE_RATING = 1000.0                       # V, peak voltage the passive probe is rated for
DAMPING_RESISTANCE = 40.0                   # Ohm, in series with the lead: source, tip and lead together
LONG_LOOP, LONG_WIRE = 0.15, 0.5e-3         # m, circumference of the loop of the long ground lead; radius of its wire
SHORT_LOOP, SHORT_WIRE = 0.015, 0.25e-3     # m, the same for the spring tip
DIFFERENTIAL = {"cmrr_dc": 1.0e4, "corner": 100e3, "bandwidth": 100e6}     # 80 dB up to 100 kHz
ISOLATED = {"cmrr_dc": 1.0e6, "corner": 10e6, "bandwidth": 500e6}          # 120 dB up to 10 MHz
CHANNEL_MISMATCH = 0.01                     # 1, gain mismatch of two single-ended channels
SKEW = 1e-9                                 # s, default delay of the current channel
SKEWS = tuple(1e-9 * n for n in range(-5, 6))
RINGING_TOLERANCE = 0.05                    # 1, share of the ringing a chain may hide in the bandwidth rule

ASSUMED = [
    "Measuring chains of 20 MHz to 1 GHz, each a first-order low-pass; worked chain: a passive probe of 200 MHz on an instrument of 500 MHz.",
    "Passive voltage probe: input capacitance 10 pF, input resistance 10 MOhm, rated for 1000 V peak.",
    "Long ground lead: closes a loop of 150 mm circumference, taken as a circle, wire radius 0.5 mm; "
    "spring tip: loop of 15 mm circumference, wire radius 0.25 mm.",
    "Damping resistance in series with the ground lead (source, tip and lead together): 40 Ohm.",
    "High-voltage differential probe: common-mode rejection 80 dB up to 100 kHz, falling in proportion to frequency above; bandwidth 100 MHz.",
    "Optically isolated probe: common-mode rejection 120 dB up to 10 MHz, falling in proportion to frequency above; bandwidth 500 MHz.",
    "Two single-ended channels subtracted: gains matched to 1 %.",
    "Device, gate voltages, gate resistances, loop inductance and loop resistance: device_core.py.",
    "All of these describe no product and are taken from no datasheet and no standard.",
]


def check(condition: bool, what: str) -> None:
    if not condition:
        raise ValueError(f"internal check failed: {what}")


# ----------------------------------------------------------------------------- the true waveforms

@functools.lru_cache(maxsize=2)
def true_event(kind: str) -> dev.Event:
    """The turn-off or turn-on of the lower device with the sized gate resistance, from the circuit model."""
    return dev.design_event(kind)


def circuit_ringing(extra_capacitance: float = 0.0) -> float:
    """Loop inductance against the output capacitance of the device that is off, plus what is added to the node."""
    return 1.0 / (2.0 * math.pi * math.sqrt(dev.L_LOOP * (dev.MOSFET.c_oss(dev.V_DC) + extra_capacitance)))


def rise_time(time, values, swing: float = dev.V_DC) -> float:
    """10 to 90 % time of a rising trace, against the given swing."""
    return dev._crossing(time, values, 0.9 * swing, True) - dev._crossing(time, values, 0.1 * swing, True)


def first_swing(values) -> float:
    """Half of the fall from the highest point of a trace to the first minimum after it: the size of the ringing."""
    top = max(range(len(values)), key=lambda k: values[k])
    for k in range(top + 1, len(values) - 1):
        if values[k] <= values[k - 1] and values[k] < values[k + 1]:
            return 0.5 * (values[top] - values[k])
    return 0.0


# ----------------------------------------------------------------------------- bandwidth

def low_pass(time, values, bandwidth: float) -> tuple[float, ...]:
    """A first-order low-pass of the given -3 dB bandwidth, exact for a trace that is linear between its samples."""
    tau = 1.0 / (2.0 * math.pi * dev.positive("bandwidth", bandwidth))
    out = [values[0]]
    for k in range(1, len(values)):
        dt = time[k] - time[k - 1]
        slope = (values[k] - values[k - 1]) / dt
        out.append(values[k] - slope * tau + (out[-1] - values[k - 1] + slope * tau) * math.exp(-dt / tau))
    return tuple(out)


def cascade_rise_time(first: float, second: float) -> float:
    """Exact 10 to 90 % rise time of the step response of two first-order low-passes in a row (bandwidths in Hz)."""
    t1, t2 = 1.0 / (2.0 * math.pi * first), 1.0 / (2.0 * math.pi * second)

    def step(t: float) -> float:
        if abs(t1 - t2) < 1e-9 * t1:
            return 1.0 - (1.0 + t / t1) * math.exp(-t / t1)
        return 1.0 - (t1 * math.exp(-t / t1) - t2 * math.exp(-t / t2)) / (t1 - t2)

    def crossing(level: float) -> float:
        low, high = 0.0, 20.0 * (t1 + t2)
        for _ in range(80):
            mid = 0.5 * (low + high)
            low, high = (mid, high) if step(mid) < level else (low, mid)
        return 0.5 * (low + high)

    return crossing(0.9) - crossing(0.1)


def quadrature(*times: float) -> float:
    return math.sqrt(sum(t * t for t in times))


def ringing_share(bandwidth: float, frequency: float) -> float:
    """Share of a sinusoid of the given frequency that a first-order low-pass lets through."""
    return 1.0 / math.sqrt(1.0 + (frequency / bandwidth) ** 2)


@functools.lru_cache(maxsize=32)
def displayed_edge(bandwidth: float) -> tuple[float, ...]:
    """The drain voltage of the turn-off as a chain of the given bandwidth displays it."""
    event = true_event("off")
    return low_pass(event.time, event.v_ds, bandwidth)


def bandwidth_row(bandwidth: float) -> dict:
    """What a measuring chain of the given bandwidth shows of the turn-off edge."""
    event = true_event("off")
    shown = displayed_edge(bandwidth)
    true_rise, own_rise = event.metrics["voltage_time_10_90"], RISE_FACTOR / bandwidth
    peak = max(shown)
    return {
        "bandwidth": dev.q(bandwidth, "Hz"), "rise_time_of_the_chain": dev.q(own_rise, "s"),
        "displayed_rise_time": dev.q(rise_time(event.time, shown), "s"),
        "rise_time_by_quadrature": dev.q(quadrature(true_rise, own_rise), "s"),
        "displayed_peak": dev.q(peak, "V"), "peak_error": dev.q(peak - event.metrics["v_ds_peak"], "V"),
        "displayed_overshoot": dev.q(peak - dev.V_DC, "V"),
        "share_of_ringing_shown": dev.q(ringing_share(bandwidth, circuit_ringing()), "1"),
        "first_swing_displayed": dev.q(first_swing(shown), "V"),
    }


# ----------------------------------------------------------------------------- the ground lead

def loop_inductance(circumference: float, wire_radius: float) -> float:
    """Inductance of a circular loop of thin wire with the current on its surface: mu0 R (ln(8R/a) - 2).

    The flux of a filament on the centre line of the wire through the circle that the inner edge of the wire
    bounds, for a wire radius far smaller than the loop radius.
    """
    radius = dev.positive("loop circumference", circumference) / (2.0 * math.pi)
    dev.positive("wire radius", wire_radius)
    if radius < 4.0 * wire_radius:
        raise ValueError("the loop is too small against its wire for the thin-wire formula (loop radius below 4 wire radii)")
    return MU0 * radius * (math.log(8.0 * radius / wire_radius) - 2.0)


def loop_inductance_numerical(circumference: float, wire_radius: float, n: int = 4000) -> float:
    """The same flux from Neumann's integral between the centre line and the inner edge; used to check the formula."""
    r1 = circumference / (2.0 * math.pi)
    r2 = r1 - wire_radius
    total = 0.0
    # The integrand is steep near phi = 0: sample phi = pi u^3, which is dense there.
    for k in range(n):
        u = (k + 0.5) / n
        phi = math.pi * u ** 3
        total += math.cos(phi) / math.sqrt(r1 * r1 + r2 * r2 - 2.0 * r1 * r2 * math.cos(phi)) * 3.0 * math.pi * u * u / n
    return MU0 * r1 * r2 * total


def resonant_probe(time, values, inductance: float, capacitance: float, resistance: float, substeps: int = 6) -> tuple[float, ...]:
    """Voltage at the probe's input capacitance behind the ground-lead inductance and the damping resistance."""
    i, u, out = 0.0, values[0], [values[0]]

    def slope(i_, u_, x):
        return (x - resistance * i_ - u_) / inductance, i_ / capacitance

    for k in range(1, len(values)):
        h = (time[k] - time[k - 1]) / substeps
        for j in range(substeps):
            x0 = values[k - 1] + (values[k] - values[k - 1]) * j / substeps
            x1 = values[k - 1] + (values[k] - values[k - 1]) * (j + 1) / substeps
            xm = 0.5 * (x0 + x1)
            a1, b1 = slope(i, u, x0)
            a2, b2 = slope(i + 0.5 * h * a1, u + 0.5 * h * b1, xm)
            a3, b3 = slope(i + 0.5 * h * a2, u + 0.5 * h * b2, xm)
            a4, b4 = slope(i + h * a3, u + h * b3, x1)
            i += h * (a1 + 2.0 * a2 + 2.0 * a3 + a4) / 6.0
            u += h * (b1 + 2.0 * b2 + 2.0 * b3 + b4) / 6.0
        out.append(u)
    return tuple(out)


def resonant_step(t: float, inductance: float, capacitance: float, resistance: float) -> float:
    """Analytic step response of the same circuit (underdamped or overdamped)."""
    w0, alpha = 1.0 / math.sqrt(inductance * capacitance), resistance / (2.0 * inductance)
    if alpha < w0:
        wd = math.sqrt(w0 * w0 - alpha * alpha)
        return 1.0 - math.exp(-alpha * t) * (math.cos(wd * t) + alpha / wd * math.sin(wd * t))
    root = math.sqrt(alpha * alpha - w0 * w0)
    s1, s2 = -alpha + root, -alpha - root
    return 1.0 - (s2 * math.exp(s1 * t) - s1 * math.exp(s2 * t)) / (s2 - s1)


def resonant_gain(frequency: float, inductance: float, capacitance: float, resistance: float) -> float:
    """Displayed over true amplitude of a sinusoid of the given frequency."""
    w = 2.0 * math.pi * frequency
    return 1.0 / math.hypot(1.0 - w * w * inductance * capacitance, w * resistance * capacitance)


@functools.lru_cache(maxsize=16)
def displayed_with_lead(circumference: float, wire_radius: float, capacitance: float = PROBE_CAPACITANCE) -> tuple[float, ...]:
    event = true_event("off")
    return resonant_probe(event.time, event.v_ds, loop_inductance(circumference, wire_radius), capacitance, DAMPING_RESISTANCE)


def lead_block(circumference: float, wire_radius: float, capacitance: float = PROBE_CAPACITANCE) -> dict:
    event = true_event("off")
    inductance = loop_inductance(circumference, wire_radius)
    shown = displayed_with_lead(circumference, wire_radius, capacitance)
    resonance = 1.0 / (2.0 * math.pi * math.sqrt(inductance * capacitance))
    peak = max(shown)
    return {
        "loop_circumference": dev.q(circumference, "m"), "loop_radius": dev.q(circumference / (2.0 * math.pi), "m"),
        "wire_radius": dev.q(wire_radius, "m"), "inductance": dev.q(inductance, "H"),
        "inductance_per_length": dev.q(inductance / circumference, "H/m"),
        "resonance": dev.q(resonance, "Hz"),
        "characteristic_impedance": dev.q(math.sqrt(inductance / capacitance), "Ohm"),
        "quality_factor": dev.q(math.sqrt(inductance / capacitance) / DAMPING_RESISTANCE, "1"),
        "gain_at_circuit_ringing": dev.q(resonant_gain(circuit_ringing(), inductance, capacitance, DAMPING_RESISTANCE), "1"),
        "displayed_peak": dev.q(peak, "V"), "peak_error": dev.q(peak - event.metrics["v_ds_peak"], "V"),
        "displayed_overshoot": dev.q(peak - dev.V_DC, "V"),
        "first_swing_displayed": dev.q(first_swing(shown), "V"),
        "exceeds_probe_rating": peak > PROBE_RATING,
    }


# ----------------------------------------------------------------------------- the reference point

def common_mode_error(probe: dict) -> tuple[float, ...]:
    """What a probe adds to its reading while the node it rides on makes the turn-off edge.

    Rejection CMRR(f) = cmrr_dc / sqrt(1 + (f / corner)^2): in time, (v + tau dv/dt) / cmrr_dc with tau = 1 / (2 pi corner),
    seen through the probe's own bandwidth.
    """
    event = true_event("off")
    t, v = event.time, event.v_ds
    tau = 1.0 / (2.0 * math.pi * probe["corner"])
    raw = []
    for k in range(len(v)):
        a, b = max(k - 1, 0), min(k + 1, len(v) - 1)
        raw.append((v[k] - v[0] + tau * (v[b] - v[a]) / (t[b] - t[a])) / probe["cmrr_dc"])
    return low_pass(t, raw, probe["bandwidth"])


def rejection(probe: dict, frequency: float) -> float:
    return probe["cmrr_dc"] / math.sqrt(1.0 + (frequency / probe["corner"]) ** 2)


def decibel(ratio: float) -> float:
    return 20.0 * math.log10(ratio)


def reference_block(name: str, error, probe: dict | None = None) -> dict:
    device = dev.MOSFET
    level, swing = device.v_gs_off, device.v_gs_on - device.v_gs_off
    k = max(range(len(error)), key=lambda j: abs(error[j]))
    worst = error[k]
    block = {
        "kind": name, "largest_error": dev.q(worst, "V"), "error_after_the_edge": dev.q(error[-1], "V"),
        "largest_error_over_gate_swing": dev.q(abs(worst) / swing, "1"),
        "displayed_gate_voltage_at_largest_error": dev.q(level + worst, "V"),
        "displayed_above_threshold": level + max(error) > device.v_th(25.0),
    }
    if probe is not None:
        slope = dev.steepest_slope(true_event("off"))
        block.update({
            "rejection_at_dc": dev.q(decibel(probe["cmrr_dc"]), "dB"), "corner_frequency": dev.q(probe["corner"], "Hz"),
            "rejection_at_circuit_ringing": dev.q(decibel(rejection(probe, circuit_ringing())), "dB"),
            # Above the corner the error follows the slope of the node: dv/dt / (2 pi f_c CMRR_dc).
            "error_per_slope": dev.q(1.0 / (2.0 * math.pi * probe["corner"] * probe["cmrr_dc"]), "V/(V/s)"),
            "error_at_steepest_slope": dev.q(slope / (2.0 * math.pi * probe["corner"] * probe["cmrr_dc"]), "V"),
            "error_at_10_90_slope": dev.q(true_event("off").metrics["dv_dt"] / (2.0 * math.pi * probe["corner"] * probe["cmrr_dc"]), "V"),
        })
    return block


def two_channel_error() -> tuple[float, ...]:
    event = true_event("off")
    return tuple(CHANNEL_MISMATCH * (v - event.v_ds[0]) for v in event.v_ds)


# ----------------------------------------------------------------------------- skew of voltage against current

def product_energy(kind: str, skew: float = 0.0) -> float:
    """Integral of drain voltage times drain current over the event, the current read `skew` seconds late."""
    event = true_event(kind)
    t, v, i = event.time, event.v_ds, event.i_drain
    step = t[1] - t[0]

    def current(at: float) -> float:
        x = at / step
        if x <= 0.0:
            return i[0]
        if x >= len(i) - 1:
            return i[-1]
        k = int(x)
        return i[k] + (i[k + 1] - i[k]) * (x - k)

    power = [v[k] * current(t[k] - skew) for k in range(len(t))]
    return sum(0.5 * (power[k] + power[k - 1]) * (t[k] - t[k - 1]) for k in range(1, len(t)))


def skew_row(skew: float) -> dict:
    off0, on0 = product_energy("off"), product_energy("on")
    off, on = product_energy("off", skew), product_energy("on", skew)
    return {
        "skew": dev.q(skew, "s"), "turn_off_energy": dev.q(off, "J"), "turn_on_energy": dev.q(on, "J"),
        "turn_off_error": dev.q(off - off0, "J"), "turn_on_error": dev.q(on - on0, "J"),
        "turn_off_error_relative": dev.q(off / off0 - 1.0, "1"), "turn_on_error_relative": dev.q(on / on0 - 1.0, "1"),
        "sum_error": dev.q(off + on - off0 - on0, "J"), "sum_error_relative": dev.q((off + on) / (off0 + on0) - 1.0, "1"),
    }


# ----------------------------------------------------------------------------- the lab

def analyse(bandwidth: float = CHAIN_BANDWIDTH, lead_loop: float = LONG_LOOP, probe_capacitance: float = PROBE_CAPACITANCE,
            skew: float = SKEW, sweep: bool = True) -> dict:
    bandwidth = dev.positive("bandwidth", bandwidth)
    lead_loop = dev.positive("lead_loop", lead_loop)
    probe_capacitance = dev.positive("probe_capacitance", probe_capacitance)
    skew = dev.finite("skew", skew)
    if bandwidth < 1e6 or bandwidth > 1e10:
        raise ValueError("the bandwidth must lie between 1 MHz and 10 GHz for the trace of the circuit model to resolve it")
    if abs(skew) > 20e-9:
        raise ValueError("the skew must lie within 20 ns: beyond that the two traces no longer overlap in the window")
    device = dev.MOSFET
    off, on = true_event("off"), true_event("on")
    m = off.metrics
    ringing = circuit_ringing()
    true_rise = m["voltage_time_10_90"]

    # ---- validation
    check(off.metrics["v_ds_peak"] == dev.design_event("off").metrics["v_ds_peak"], "the true edge is not that of the design")
    check(abs(rise_time(off.time, off.v_ds) - true_rise) < 1e-15, "the rise time read here differs from that of the circuit model")
    step_time = tuple(k * 20e-12 for k in range(2001))
    unit_step = (0.0,) + (1.0,) * 2000
    probe_step = low_pass(step_time, unit_step, PROBE_BANDWIDTH)
    measured = dev._crossing(step_time, probe_step, 0.9, True) - dev._crossing(step_time, probe_step, 0.1, True)
    check(abs(measured / (RISE_FACTOR / PROBE_BANDWIDTH) - 1.0) < 0.02, "the low-pass does not rise in ln(9)/(2 pi B)")
    check(abs(cascade_rise_time(PROBE_BANDWIDTH, 1e15) / (RISE_FACTOR / PROBE_BANDWIDTH) - 1.0) < 1e-6,
          "the cascade with an unlimited second stage is not the single stage")
    long_l = loop_inductance(LONG_LOOP, LONG_WIRE)
    ideal = tuple(1.0 if k else 0.0 for k in range(len(step_time)))
    ring = resonant_probe(step_time, ideal, long_l, PROBE_CAPACITANCE, DAMPING_RESISTANCE)
    # The input rises within the first sample; the analytic response to that ramp lies between two shifted steps.
    for k in (150, 400, 900):
        low_t, high_t = step_time[k] - step_time[1], step_time[k]
        bounds = sorted((resonant_step(low_t, long_l, PROBE_CAPACITANCE, DAMPING_RESISTANCE),
                         resonant_step(high_t, long_l, PROBE_CAPACITANCE, DAMPING_RESISTANCE)))
        check(bounds[0] - 5e-3 <= ring[k] <= bounds[1] + 5e-3, "the resonant-circuit integration differs from the analytic step response")
    check(abs(loop_inductance_numerical(LONG_LOOP, LONG_WIRE) / long_l - 1.0) < 0.03, "the loop formula differs from Neumann's integral for the long lead")
    for kind, event in (("off", off), ("on", on)):
        check(abs(product_energy(kind) / event.metrics["e_terminal"] - 1.0) < 0.01,
              f"the energy from the stored traces of the turn-{kind} differs from the circuit model")

    chain_rise = quadrature(RISE_FACTOR / PROBE_BANDWIDTH, RISE_FACTOR / INSTRUMENT_BANDWIDTH)
    chain_exact = cascade_rise_time(PROBE_BANDWIDTH, INSTRUMENT_BANDWIDTH)
    cascade_shown = low_pass(off.time, low_pass(off.time, off.v_ds, PROBE_BANDWIDTH), INSTRUMENT_BANDWIDTH)
    stand_in = displayed_edge(RISE_FACTOR / chain_rise)
    now = bandwidth_row(bandwidth)
    long_lead = lead_block(lead_loop, LONG_WIRE, probe_capacitance)
    spring = lead_block(SHORT_LOOP, SHORT_WIRE, probe_capacitance)
    loaded = circuit_ringing(probe_capacitance)
    r_gate = dev.R_G_OFF_EXT + device.r_g_int
    differential, isolated = common_mode_error(DIFFERENTIAL), common_mode_error(ISOLATED)
    at_skew, per_ns = skew_row(skew), skew_row(1e-9)
    back = skew_row(-1e-9)

    result = {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"chain_bandwidth": dev.q(bandwidth, "Hz"), "lead_loop_circumference": dev.q(lead_loop, "m"),
                   "probe_capacitance": dev.q(probe_capacitance, "F"), "skew": dev.q(skew, "s")},
        "running_design": {
            "dc_link_voltage": dev.q(dev.V_DC, "V"), "switched_current": dev.q(dev.I_LOAD, "A"),
            "external_gate_resistance_turn_off": dev.q(dev.R_G_OFF_EXT, "Ohm"), "loop_inductance": dev.q(dev.L_LOOP, "H"),
            "output_capacitance_at_dc_link_voltage": dev.q(device.c_oss(dev.V_DC), "F"),
            "true_rise_time_10_90": dev.q(true_rise, "s"), "true_voltage_slope_10_90": dev.q(m["dv_dt"], "V/s"),
            "true_steepest_slope": dev.q(dev.steepest_slope(off), "V/s"),
            "true_peak_voltage": dev.q(m["v_ds_peak"], "V"), "true_overshoot": dev.q(m["v_ds_peak"] - dev.V_DC, "V"),
            "true_first_swing_of_ringing": dev.q(first_swing(off.v_ds), "V"),
            "circuit_ringing_frequency": dev.q(ringing, "Hz"),
            "gate_voltage_on": dev.q(device.v_gs_on, "V"), "gate_voltage_off": dev.q(device.v_gs_off, "V"),
            "gate_swing": dev.q(device.v_gs_on - device.v_gs_off, "V"), "threshold_voltage": dev.q(device.v_th(25.0), "V"),
        },
        "bandwidth": {
            "rise_time_times_bandwidth": dev.q(RISE_FACTOR, "1"),
            "edge_content_up_to": dev.q(RISE_FACTOR / true_rise, "Hz"),
            "bandwidth_for_ringing_within_tolerance": dev.q(ringing / math.sqrt(1.0 / (1.0 - RINGING_TOLERANCE) ** 2 - 1.0), "Hz"),
            "ringing_tolerance": dev.q(RINGING_TOLERANCE, "1"),
            "chain": {
                "probe_bandwidth": dev.q(PROBE_BANDWIDTH, "Hz"), "instrument_bandwidth": dev.q(INSTRUMENT_BANDWIDTH, "Hz"),
                "probe_rise_time": dev.q(RISE_FACTOR / PROBE_BANDWIDTH, "s"),
                "instrument_rise_time": dev.q(RISE_FACTOR / INSTRUMENT_BANDWIDTH, "s"),
                "rise_time_by_quadrature": dev.q(chain_rise, "s"), "rise_time_exact": dev.q(chain_exact, "s"),
                "quadrature_error": dev.q(chain_rise / chain_exact - 1.0, "1"),
                "bandwidth_by_quadrature": dev.q(RISE_FACTOR / chain_rise, "Hz"),
                "displayed_peak_exact_cascade": dev.q(max(cascade_shown), "V"),
                "displayed_peak_single_pole_stand_in": dev.q(max(stand_in), "V"),
            },
            "now": now,
        },
        "ground_lead": {
            "probe_capacitance": dev.q(probe_capacitance, "F"), "damping_resistance": dev.q(DAMPING_RESISTANCE, "Ohm"),
            "long_lead": long_lead, "spring_tip": spring,
            "formula_against_neumann_integral": {
                "long_lead": dev.q(loop_inductance(lead_loop, LONG_WIRE) / loop_inductance_numerical(lead_loop, LONG_WIRE) - 1.0, "1"),
                "spring_tip": dev.q(loop_inductance(SHORT_LOOP, SHORT_WIRE) / loop_inductance_numerical(SHORT_LOOP, SHORT_WIRE) - 1.0, "1"),
            },
        },
        "loading": {
            "probe_capacitance_over_output_capacitance": dev.q(probe_capacitance / device.c_oss(dev.V_DC), "1"),
            "circuit_ringing_with_probe": dev.q(loaded, "Hz"), "ringing_shift": dev.q(loaded - ringing, "Hz"),
            "ringing_shift_relative": dev.q(loaded / ringing - 1.0, "1"),
            "gate_resistance_total": dev.q(r_gate, "Ohm"), "probe_resistance": dev.q(PROBE_RESISTANCE, "Ohm"),
            "static_gate_voltage_error": dev.q(r_gate / (r_gate + PROBE_RESISTANCE), "1"),
            "probe_capacitance_over_gate_input_capacitance": dev.q(probe_capacitance / device.c_iss(dev.V_DC), "1"),
        },
        "reference": {
            "common_mode_swing": dev.q(off.v_ds[-1] - off.v_ds[0], "V"),
            "differential_probe": reference_block("high-voltage differential probe", differential, DIFFERENTIAL),
            "isolated_probe": reference_block("optically isolated probe", isolated, ISOLATED),
            "two_channels": {**reference_block("difference of two single-ended channels", two_channel_error()),
                             "gain_mismatch": dev.q(CHANNEL_MISMATCH, "1"), "rejection": dev.q(decibel(1.0 / CHANNEL_MISMATCH), "dB")},
            "ground_referenced_probe": "must not be connected: its reference clip is earthed through the instrument and would short the switch node to earth",
        },
        "skew": {
            "turn_off_energy_at_terminals": dev.q(product_energy("off"), "J"), "turn_on_energy_at_terminals": dev.q(product_energy("on"), "J"),
            # At the terminals the turn-off also counts the energy stored in the output capacitance; the channel dissipates less.
            "turn_off_energy_dissipated_in_channel": dev.q(off.metrics["e_channel"], "J"),
            "turn_on_energy_dissipated_in_channel": dev.q(on.metrics["e_channel"], "J"),
            "turn_off_energy_of_circuit_model": dev.q(off.metrics["e_terminal"], "J"),
            "turn_on_energy_of_circuit_model": dev.q(on.metrics["e_terminal"], "J"),
            "voltage_times_current": dev.q(dev.V_DC * dev.I_LOAD, "W"),
            "at_skew": at_skew, "per_nanosecond_current_late": per_ns, "per_nanosecond_current_early": back,
        },
        "ratings": {
            "probe_rating": dev.q(PROBE_RATING, "V"), "true_peak_at_the_tip": dev.q(m["v_ds_peak"], "V"),
            "margin": dev.q(PROBE_RATING - m["v_ds_peak"], "V"),
            "note": "An assumed rating at low frequency; the rating of a real probe falls with frequency and is read from its documentation.",
        },
        "assumptions": ASSUMED + ["The gate of the upper switch is held at its off level during the edge of the switch node."],
        "limitations": [
            "Models of a measurement, not a measurement; no instrument is described.",
            "A real probe is not a first-order system; its capacitance, rejection and voltage rating depend on frequency.",
            "The loop of a ground lead is not a circle in free space: the estimate is good to a few tens of per cent.",
            "Noise, quantisation, the delay of each probe, reflections and the field the probe loop picks up are not modelled.",
            "No reverse recovery and no common-source inductance. " + dev.COMMON_LIMITATIONS[0],
            "Prepares for the laboratory and does not replace it; not a safety instruction.",
        ],
    }
    if sweep:
        rows = [bandwidth_row(b) for b in CHAIN_BANDWIDTHS]
        peaks = [row["displayed_peak"]["value"] for row in rows]
        check(all(b >= a for a, b in zip(peaks, peaks[1:])), "a wider chain shows a lower peak")
        check(all(row["displayed_peak"]["value"] <= m["v_ds_peak"] + 1e-9 for row in rows), "a low-pass shows more than the true peak")
        result["against_bandwidth"] = rows
        result["skew"]["rows"] = [skew_row(s) for s in SKEWS]
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bandwidth", type=float, default=CHAIN_BANDWIDTH, help="bandwidth of the measuring chain in Hz (default: %(default)s)")
    parser.add_argument("--lead-loop", type=float, default=LONG_LOOP,
                        help="circumference of the loop the long ground lead closes, in m (default: %(default)s)")
    parser.add_argument("--probe-capacitance", type=float, default=PROBE_CAPACITANCE,
                        help="input capacitance of the passive probe in F (default: %(default)s)")
    parser.add_argument("--skew", type=float, default=SKEW, help="delay of the current channel behind the voltage channel in s (default: %(default)s)")
    parser.add_argument("--no-sweep", action="store_true", help="skip the rows against bandwidth and against skew")
    args = parser.parse_args()
    return analyse(args.bandwidth, args.lead_loop, args.probe_capacitance, args.skew, not args.no_sweep)


if __name__ == "__main__":
    dev.run_cli(main)
