"""Practice lab - Current and voltage sensing: what a shunt, a current transformer, a Hall sensor and a divider report.

Purpose
    A converter is controlled and protected on what its own sensors report, all the time. For the signals of the
    10 kW inverter of the course (a phase current, the DC-link voltage) this lab computes what each of four ways of
    sensing gives and what it costs: the signal, the loss, the error at the operating point and the band it passes.

Inputs (SI units)
    --shunt-resistance      shunt in the phase output, Ohm (default 1e-3)
    --shunt-inductance      its parasitic series inductance, H (default 5e-9, assumed)
    --ct-turns              secondary turns of the current transformer, one primary turn (default 100, assumed)
    --ct-burden             its burden resistor, Ohm (default 10, assumed)
    --hall-offset           offset of the Hall sensor as a share of its full scale (default 0.005, assumed)
    --hall-bandwidth        its bandwidth, Hz, taken as one pole (default 50e3, assumed)
    --divider-top           the upper string of the DC-link divider, Ohm (default 2e6)
    --tolerance             tolerance of every divider resistor as a share (default 0.01, assumed)
    --adc-bits              resolution of the converter that reads the signals (default 12, assumed)
    The inverter is the operating point of labs/power-electronics/inverter_core.py; its phase current comes from
    the switched model of that library, the slope of its switch node from gate_drive_high_side.py and its current
    loop from inverter_dq_current_loop.py. The buck cell of switching_cell.py serves as a contrast.

Assumptions
    Every sensor, amplifier and converter figure is assumed, of usual size, and describes no product: see ASSUMED.
    The shunt is a resistance in series with a constant inductance; the current transformer a one-pole high-pass
    with a core that saturates abruptly at a flux density; the Hall sensor an offset, a gain error and one pole;
    the divider ideal resistors with a tolerance, a leakage current into what follows and one filter capacitor.

Outputs (JSON)
    signals                 what is to be sensed, taken from the other labs of the running design
    shunt                   signal, loss, corner of its inductance, the reading at an edge with and without a matched
                            RC filter, gain errors, the common-mode error of a plain difference amplifier, a sweep
    current_transformer     gain, high-pass corner, droop of a pulse, time to saturation with a DC part and on the
                            50 Hz current, and a train of switch-current pulses with the burden alone and with a
                            diode and a clamp that reset the core
    hall                    offset as a current, the DC current a current loop then makes, delay and phase lost
    divider                 ratio, resistors, power, ratio error from tolerances, loading error, RC corner, a sweep
    adc                     volts and amperes per count, and what one sample per switching period reads of the ripple
    comparison              band, error at the operating point, loss and isolation of the four, side by side
    buck                    the same sums for the 2.5 A inductor current of the 24 V cell

Validation performed by the script
    The reading of the shunt behind an RC filter with the time constant L/R is integrated exactly over the
    piecewise-linear current of the switched inverter model and must equal R times the current; the root-sum-square
    error of the divider must not exceed the worst case; the ratio of the divider must return the chosen full
    scale; the flux of the current transformer at the returned saturation time must equal its limit; with the
    clamp the simulated pulse train must return to zero flux in every period.

Limits
    Model values of assumed parts, not measurements. No noise, no thermal model of the shunt, no hysteresis or
    remanence of a core, no frequency dependence of a common-mode rejection, no layout. Calibration against a
    reference is how the errors of a real sensor are found; this lab prepares for the laboratory and does not
    replace it.

Reproduce
    python labs/power-electronics/practice_sensing.py
    python labs/power-electronics/practice_sensing.py --shunt-resistance 0.5e-3
    python labs/power-electronics/practice_sensing.py --divider-top 20e6 --tolerance 0.001
"""
from __future__ import annotations

import argparse
import math

import gate_drive_high_side as high_side
import inverter_core as core
import inverter_dq_current_loop as current_loop
import switching_cell as cell_lab

MODEL = "practice-sensing-v1"
q = core.q

# Assumed figures of usual size; none describes a product.
FULL_SCALE_CURRENT = 50.0        # A, the range of every current channel, either sign
SHUNT_TOLERANCE = 0.005          # share
SHUNT_TEMPERATURE_COEFFICIENT = 50e-6   # 1/K
SHUNT_TEMPERATURE_RISE = 40.0    # K above the temperature at which the channel was calibrated
AMPLIFIER_GAIN_ERROR = 0.005     # share, the isolated amplifier behind the shunt
AMPLIFIER_OFFSET = 50e-6         # V at its input
AMPLIFIER_BANDWIDTH = 200e3      # Hz
DIFFERENCE_AMPLIFIER_CMRR_DB = 80.0   # dB, a plain difference amplifier, for comparison
CT_MAGNETISING_INDUCTANCE = 20e-3     # H, seen from the secondary
CT_LEAKAGE_INDUCTANCE = 0.5e-6        # H, seen from the secondary
CT_CORE_AREA = 20e-6             # m2
CT_SATURATION_FLUX_DENSITY = 0.3      # T
CT_CLAMP_VOLTAGE = 6.0           # V across the secondary while the core resets behind a diode
CT_PULSE_DUTY = 0.5              # duty cycle of the train of switch-current pulses that is simulated
HALL_GAIN_ERROR = 0.01           # share
HALL_SUPPLY_POWER = 0.075        # W
DIVIDER_FULL_SCALE = 1000.0      # V, the DC-link voltage that fills the converter's range
ADC_REFERENCE = 3.3              # V
RESISTOR_WORKING_VOLTAGE = 200.0      # V each resistor of the upper string may carry
LEAKAGE_CURRENT = 100e-9         # A drawn from the tap by what follows
FILTER_CAPACITANCE = 10e-9       # F from the tap to the lower rail
SHUNTS = (0.2e-3, 0.5e-3, 1e-3, 2e-3, 5e-3, 10e-3)        # Ohm, the sweep of the shunt
DIVIDER_STRINGS = tuple(10.0 ** (5.0 + k / 4.0) for k in range(13))   # Ohm, 100 kOhm to 100 MOhm

ASSUMED = [
    "current channels: full scale 50 A of either sign",
    "shunt: series inductance 5 nH, tolerance 0.5 %, temperature coefficient 50 ppm/K, 40 K above the calibration temperature",
    "isolated amplifier behind the shunt: gain error 0.5 %, input offset 50 uV, bandwidth 200 kHz",
    "plain difference amplifier, for comparison: common-mode rejection 80 dB",
    "current transformer: 1:100, burden 10 Ohm, magnetising inductance 20 mH and leakage inductance 0.5 uH seen from the secondary, core 20 mm2 that saturates at 0.3 T; for the reset a diode and a clamp of 6 V; the pulse train has a duty cycle of 0.5",
    "Hall sensor: offset 0.5 % of full scale, gain error 1 %, one pole at 50 kHz, supply 75 mW",
    "divider: full scale 1000 V into 3.3 V, upper string 2 MOhm of resistors that carry 200 V each, tolerance 1 %, 100 nA into what follows, 10 nF at the tap",
    "analogue-to-digital converter: 12 bits",
]


def share(name: str, value: float) -> float:
    value = core.finite(name, value)
    if not 0.0 <= value < 1.0:
        raise ValueError(f"{name} must lie within [0, 1), got {value!r}")
    return value


# --------------------------------------------------------------------- the signals of the running design

def sampling_deviation(solution: core.Solution, offset: float) -> float:
    """Largest distance between the phase current and its fundamental at one sample per switching period, taken
    `offset` of a period after the carrier turns (0 and 0.5 are its two turning points)."""
    op, points = solution.op, solution.phase_current(0)
    worst, k = 0.0, 0
    for n in range(op.pulses):
        t = (n + offset) * op.t_sw
        while points[k + 1][0] < t:
            k += 1
        (t0, i0), (t1, i1) = points[k], points[k + 1]
        current = i0 + (i1 - i0) * (t - t0) / (t1 - t0) if t1 > t0 else i0
        worst = max(worst, abs(current - op.current_peak * math.cos(op.omega * t - op.phi)))
    return worst


def signals() -> dict:
    """What is to be sensed, from the other labs of the running design."""
    op = core.OperatingPoint()
    solution = core.solve(op)
    metrics = core.phase_current_metrics(solution)
    points = solution.phase_current(0)
    slopes = [(i1 - i0) / (t1 - t0) for (t0, i0), (t1, i1) in zip(points, points[1:]) if t1 > t0]
    loop = current_loop.analyse(op)
    drive = high_side.analyse()
    cell = cell_lab.analyse(simulate=False)
    buck = cell["buck"]
    return {
        "op": op, "solution": solution,
        "rms": metrics["rms"], "peak": metrics["peak"], "fundamental_peak": op.current_peak, "fundamental_rms": metrics["fundamental_rms"],
        "ripple_peak": metrics["ripple_peak"], "largest_slope": max(abs(s) for s in slopes),
        "crossover": loop["margins"]["gain_crossover"]["value"], "crossover_target": loop["inputs"]["crossover_target"]["value"], "phase_margin": loop["margins"]["phase_margin"]["value"],
        "sampling_period": loop["plant"]["sampling_period"]["value"], "loop_delay": loop["plant"]["loop_delay_estimate_1p5_Ts"]["value"],
        "dv_dt": drive["switch_node"]["steepest_dv_dt"]["value"],
        "barrier_capacitance": drive["isolated"]["barrier_capacitance_signal_isolator"]["value"],
        "barrier_current": drive["isolated"]["common_mode_current_signal_isolator"]["value"],
        "buck_current": buck["inductor_current"]["value"], "buck_ripple": buck["inductor_ripple"]["value"],
        "buck_power": buck["power_out"]["value"], "buck_switch_average": buck["upper_position"]["average"]["value"],
        "buck_on_time": cell["inputs"]["duty"]["value"] / cell["inputs"]["frequency"]["value"],
    }


# --------------------------------------------------------------------- shunt

def shunt_trace(solution: core.Solution, resistance: float, inductance: float, filter_time: float | None = None,
                periods: float = 1.0) -> dict:
    """The phase current round its positive peak and what a shunt reports of it, as currents (reading / R).

    The current of the switched model is linear between two switching instants, so the voltage of the series
    inductance is constant there: the reading is the current plus (L/R) times its slope, with a step at every
    instant. Behind an RC filter of time constant `filter_time` the reading follows tau y' + y = v exactly."""
    op = solution.op
    centre = op.phi / op.omega                       # the peak of the fundamental of phase a
    start, stop = centre - periods * op.t_sw, centre + periods * op.t_sw
    points = solution.phase_current(0)
    ratio = inductance / resistance
    true, raw, filtered = [], [], []
    y = None
    for (t0, i0), (t1, i1) in zip(points, points[1:]):
        if t1 <= start or t0 >= stop or t1 <= t0:
            continue
        slope = (i1 - i0) / (t1 - t0)
        a, b = max(t0, start), min(t1, stop)
        ia, ib = i0 + slope * (a - t0), i0 + slope * (b - t0)
        true += [(a - centre, ia), (b - centre, ib)]
        raw += [(a - centre, ia + ratio * slope), (b - centre, ib + ratio * slope)]
        if filter_time is not None:
            # Input, as a current: (ia + ratio * slope) + slope * (t - a); the filter starts on the true current.
            y = ia if y is None else y
            steady = ia + ratio * slope - slope * filter_time
            pieces = 12
            for k in range(pieces + 1):
                t = a + (b - a) * k / pieces
                filtered.append((t - centre, steady + slope * (t - a) + (y - steady) * math.exp(-(t - a) / filter_time)))
            y = filtered[-1][1]
    worst = max(abs(r - i) for (_, r), (_, i) in zip(raw, true))
    # The reading jumps where one linear piece ends and the next begins.
    step = max((abs(raw[k + 1][1] - raw[k][1]) for k in range(1, len(raw) - 1, 2)), default=0.0)
    residual, k = 0.0, 0
    if filter_time is not None:
        # Compare the filtered reading with the true current at the same instants.
        for index in range(0, len(true), 2):
            (ta, ia), (tb, ib) = true[index], true[index + 1]
            for j in range(13):
                t = ta + (tb - ta) * j / 12
                residual = max(residual, abs(filtered[k][1] - (ia + (ib - ia) * j / 12)))
                k += 1
    return {"true": true, "raw": raw, "filtered": filtered, "largest_error": worst, "largest_step": step, "filter_residual": residual}


def shunt_row(s: dict, resistance: float, inductance: float) -> dict:
    ratio = inductance / resistance
    gain_error = SHUNT_TOLERANCE + SHUNT_TEMPERATURE_COEFFICIENT * SHUNT_TEMPERATURE_RISE + AMPLIFIER_GAIN_ERROR
    offset_current = AMPLIFIER_OFFSET / resistance
    return {
        "resistance": q(resistance, "Ohm"),
        "signal_at_peak_current": q(resistance * s["peak"], "V"),
        "signal_at_full_scale": q(resistance * FULL_SCALE_CURRENT, "V"),
        "loss_at_rated_current": q(resistance * s["rms"] ** 2, "W"),
        "loss_of_three_shunts": q(3.0 * resistance * s["rms"] ** 2, "W"),
        "loss_as_share_of_power": q(3.0 * resistance * s["rms"] ** 2 / s["op"].power, "1"),
        "time_constant_L_over_R": q(ratio, "s"),
        "corner_frequency": q(resistance / (2.0 * math.pi * inductance), "Hz"),
        "corner_over_switching_frequency": q(resistance / (2.0 * math.pi * inductance) / s["op"].f_sw, "1"),
        "reading_error_at_largest_slope": q(ratio * s["largest_slope"], "A"),
        "reading_error_at_largest_slope_as_voltage": q(inductance * s["largest_slope"], "V"),
        "amplifier_offset_as_current": q(offset_current, "A"),
        "error_at_operating_point": q(gain_error + offset_current / s["fundamental_peak"], "1"),
    }


def shunt(s: dict, resistance: float, inductance: float) -> dict:
    row = shunt_row(s, resistance, inductance)
    ratio = inductance / resistance
    trace = shunt_trace(s["solution"], resistance, inductance, ratio)
    if trace["filter_residual"] > 1e-9 * s["peak"]:
        raise ValueError("internal check failed: the matched RC filter does not return the current")
    mismatched = shunt_trace(s["solution"], resistance, inductance, 2.0 * ratio)
    cmrr = 10.0 ** (DIFFERENCE_AMPLIFIER_CMRR_DB / 20.0)
    common_mode_error = s["op"].v_dc / cmrr
    return {
        **row,
        "inductance_assumed": q(inductance, "H"),
        "full_scale_current": q(FULL_SCALE_CURRENT, "A"),
        "gain_error_tolerance": q(SHUNT_TOLERANCE, "1"),
        "gain_error_temperature": q(SHUNT_TEMPERATURE_COEFFICIENT * SHUNT_TEMPERATURE_RISE, "1"),
        "gain_error_amplifier": q(AMPLIFIER_GAIN_ERROR, "1"),
        "edge": {
            "window": "one switching period either side of the peak of the phase current",
            "largest_error_without_filter": q(trace["largest_error"], "A"),
            "largest_step_without_filter": q(trace["largest_step"], "A"),
            "matched_filter_time_constant": q(ratio, "s"),
            "largest_error_with_matched_filter": q(trace["filter_residual"], "A"),
            "largest_error_with_twice_the_time_constant": q(mismatched["filter_residual"], "A"),
        },
        "common_mode": {
            "jump_of_the_phase_node": q(s["op"].v_dc, "V"),
            "slope_of_the_phase_node": q(s["dv_dt"], "V/s"),
            "difference_amplifier_rejection": q(DIFFERENCE_AMPLIFIER_CMRR_DB, "dB"),
            "difference_amplifier_error_at_input": q(common_mode_error, "V"),
            "difference_amplifier_error_as_current": q(common_mode_error / resistance, "A"),
            "error_over_signal_at_peak_current": q(common_mode_error / (resistance * s["peak"]), "1"),
            "barrier_capacitance_of_isolated_amplifier": q(s["barrier_capacitance"], "F"),
            "current_through_the_barrier_at_an_edge": q(s["barrier_capacitance"] * s["dv_dt"], "A"),
        },
        "sweep": [shunt_row(s, r, inductance) for r in SHUNTS],
    }


# --------------------------------------------------------------------- current transformer

def ct_saturation_time(current: float, turns: float, burden: float, l_m: float, flux_limit: float) -> float | None:
    """Time after a step of the primary current at which the flux linkage of the secondary reaches its limit.

    The magnetising current rises as (I/N)(1 - exp(-t R/L_m)); the flux linkage is L_m times it."""
    final = l_m * current / turns
    if final <= flux_limit:
        return None
    return -(l_m / burden) * math.log(1.0 - flux_limit / final)


def ct_pulse_train(amplitude: float, frequency: float, duty: float, turns: float, burden: float, l_m: float, flux_limit: float,
                   clamp: float | None, stop: float) -> dict:
    """Flux linkage of the secondary while the primary carries rectangular current pulses, stepped exactly.

    On-time: the secondary current I/N divides between burden and magnetising inductance, L_m di_m/dt = R_b (I/N - i_m).
    Off-time with the burden alone (`clamp` None): the magnetising current goes on through the burden and decays with
    L_m/R_b, so the secondary sees only i_m R_b in reverse. Off-time with a diode and a clamp: the burden is cut off
    and the magnetising current falls against the clamp voltage, L_m di_m/dt = -V_clamp, until it is zero."""
    tau, period, target = l_m / burden, 1.0 / frequency, amplitude / turns
    limit = flux_limit / l_m
    i_m, t, points, saturated, peak = 0.0, 0.0, [(0.0, 0.0)], None, 0.0
    while t < stop - 1e-15 and saturated is None:
        on = duty * period
        end = target + (i_m - target) * math.exp(-on / tau)
        if end >= limit:
            saturated = t - tau * math.log((target - limit) / (target - i_m))
            points.append((saturated, flux_limit))
            break
        pieces = 8
        points += [(t + on * k / pieces, l_m * (target + (i_m - target) * math.exp(-on * k / pieces / tau))) for k in range(1, pieces + 1)]
        i_m, peak = end, max(peak, end)
        off = period - on
        if clamp is None:
            i_m *= math.exp(-off / tau)
            points.append((t + period, l_m * i_m))
        else:
            fall = l_m * i_m / clamp
            if fall < off:
                points += [(t + on + fall, 0.0), (t + period, 0.0)]
                i_m = 0.0
            else:
                i_m -= clamp * off / l_m
                points.append((t + period, l_m * i_m))
        t += period
    return {"points": points, "time_to_saturation": saturated, "peak_flux_linkage": l_m * peak if saturated is None else flux_limit}


def ct_sine_saturation(peak_secondary: float, omega: float, tau: float, limit: float) -> float | None:
    """Time after a zero crossing of a sinusoidal current at which the magnetising current first reaches `limit`.

    tau i_m' + i_m = I sin(w t) with i_m(0) = 0 gives i_m = I (sin wt - x cos wt + x exp(-t/tau)) / (1 + x^2), x = w tau."""
    x = omega * tau
    i_m = lambda t: peak_secondary * (math.sin(omega * t) - x * math.cos(omega * t) + x * math.exp(-t / tau)) / (1.0 + x * x)
    steps = 2000
    for k in range(steps):
        t0, t1 = math.pi / omega * k / steps, math.pi / omega * (k + 1) / steps
        if i_m(t1) >= limit:
            for _ in range(60):
                mid = 0.5 * (t0 + t1)
                t0, t1 = (mid, t1) if i_m(mid) < limit else (t0, mid)
            return 0.5 * (t0 + t1)
    return None


def current_transformer(s: dict, turns: float, burden: float) -> dict:
    l_m, op = CT_MAGNETISING_INDUCTANCE, s["op"]
    tau = l_m / burden
    corner = burden / (2.0 * math.pi * l_m)
    flux_limit = turns * CT_CORE_AREA * CT_SATURATION_FLUX_DENSITY          # V s, linked with the secondary
    saturation_current = flux_limit / l_m                                   # A of magnetising current, secondary
    step = s["fundamental_peak"]
    t_sat = ct_saturation_time(step, turns, burden, l_m, flux_limit)
    if t_sat is not None:
        linkage = l_m * step / turns * (1.0 - math.exp(-t_sat / tau))
        if abs(linkage - flux_limit) > 1e-9 * flux_limit:
            raise ValueError("internal check failed: the flux at the saturation time is not the limit")
    x = 2.0 * math.pi * op.f_out * tau
    magnetising_at_fundamental = step / turns / math.sqrt(1.0 + x * x)
    buck_on_time = s["buck_on_time"]
    reported = x / math.sqrt(1.0 + x * x)
    sine_saturation = ct_sine_saturation(step / turns, 2.0 * math.pi * op.f_out, tau, saturation_current)
    train = lambda clamp: ct_pulse_train(step, op.f_sw, CT_PULSE_DUTY, turns, burden, l_m, flux_limit, clamp, 0.05)
    alone, clamped = train(None), train(CT_CLAMP_VOLTAGE)
    on_voltage = burden * step / turns
    if not clamped["time_to_saturation"] and CT_CLAMP_VOLTAGE * (1.0 - CT_PULSE_DUTY) > on_voltage * CT_PULSE_DUTY and clamped["points"][-1][1] != 0.0:
        raise ValueError("internal check failed: the clamp does not reset the core although its volt-seconds suffice")
    return {
        "turns": q(turns, "1"), "burden": q(burden, "Ohm"),
        "magnetising_inductance_assumed": q(l_m, "H"),
        "gain": q(burden / turns, "V/A"),
        "signal_at_peak_current": q(burden * s["peak"] / turns, "V"),
        "resistance_seen_by_the_primary": q(burden / turns ** 2, "Ohm"),
        "loss_at_rated_current": q(burden * (s["rms"] / turns) ** 2, "W"),
        "time_constant": q(tau, "s"),
        "high_pass_corner": q(corner, "Hz"),
        "upper_corner_from_leakage": q(burden / (2.0 * math.pi * CT_LEAKAGE_INDUCTANCE), "Hz"),
        "at_the_fundamental": {
            "frequency": q(op.f_out, "Hz"),
            "share_of_the_current_reported": q(x / math.sqrt(1.0 + x * x), "1"),
            "error": q(x / math.sqrt(1.0 + x * x) - 1.0, "1"),
            "phase_lead": q(math.degrees(math.atan(1.0 / x)), "deg"),
            "saturates": magnetising_at_fundamental > saturation_current,
            "time_to_saturation_from_a_zero_crossing": q(sine_saturation, "s"),
            "burden_loss_at_what_it_reports": q(burden * (reported * s["fundamental_rms"] / turns) ** 2, "W"),
        },
        "pulse_train": {
            "amplitude": q(step, "A"), "frequency": q(op.f_sw, "Hz"), "duty": q(CT_PULSE_DUTY, "1"),
            "volt_seconds_of_one_pulse": q(on_voltage * CT_PULSE_DUTY * op.t_sw, "V s"),
            "burden_alone": {
                "reset_voltage_at_most": q(saturation_current * burden, "V"),
                "magnetising_current_it_would_settle_near": q(CT_PULSE_DUTY * step / turns, "A"),
                "time_to_saturation": q(alone["time_to_saturation"], "s"),
                "saturates": alone["time_to_saturation"] is not None,
            },
            "reset_voltage_needed": q(on_voltage * CT_PULSE_DUTY / (1.0 - CT_PULSE_DUTY), "V"),
            "with_diode_and_clamp": {
                "clamp_voltage_assumed": q(CT_CLAMP_VOLTAGE, "V"),
                "saturates": clamped["time_to_saturation"] is not None,
                "largest_flux_linkage": q(clamped["peak_flux_linkage"], "V s"),
                "largest_duty_cycle_that_resets": q(CT_CLAMP_VOLTAGE / (CT_CLAMP_VOLTAGE + on_voltage), "1"),
            },
        },
        "droop": {
            "over_one_switching_period": q(1.0 - math.exp(-op.t_sw / tau), "1"),
            "over_the_on_time_of_the_buck_cell": q(1.0 - math.exp(-buck_on_time / tau), "1"),
        },
        "saturation": {
            "flux_linkage_limit": q(flux_limit, "V s"),
            "magnetising_current_at_the_limit": q(saturation_current, "A"),
            "smallest_dc_primary_current_that_saturates": q(saturation_current * turns, "A"),
            "step_of_primary_current": q(step, "A"),
            "time_to_saturation": q(t_sat, "s"),
            "time_to_saturation_without_droop": q(flux_limit / (burden * step / turns), "s"),
            "reading_at_saturation": q(step * math.exp(-t_sat / tau) if t_sat is not None else None, "A"),
        },
    }


def ct_step_response(result: dict, stop: float, points: int = 200) -> dict:
    """What the transformer reports of a current step, as a primary current: with a core that never saturates and
    with the assumed core, whose reading collapses when it saturates."""
    ct = result["current_transformer"]
    tau, step, t_sat = ct["time_constant"]["value"], ct["saturation"]["step_of_primary_current"]["value"], ct["saturation"]["time_to_saturation"]["value"]
    ideal = [(stop * k / points, step * math.exp(-stop * k / points / tau)) for k in range(points + 1)]
    if t_sat is None or t_sat >= stop:
        return {"ideal": ideal, "saturating": ideal}
    before = [(t_sat * k / 40, step * math.exp(-t_sat * k / 40 / tau)) for k in range(41)]
    return {"ideal": ideal, "saturating": before + [(t_sat, 0.0), (stop, 0.0)]}


# --------------------------------------------------------------------- Hall sensor

def phase_lost(crossover: float, bandwidth: float) -> float:
    """Phase a one-pole sensor of the given bandwidth takes from a loop at its crossover, in degrees."""
    return math.degrees(math.atan(crossover / bandwidth))


def hall(s: dict, offset_share: float, bandwidth: float) -> dict:
    offset = offset_share * FULL_SCALE_CURRENT
    delay = 1.0 / (2.0 * math.pi * bandwidth)
    lost = phase_lost(s["crossover"], bandwidth)
    loop_delay_phase = 360.0 * s["crossover"] * s["loop_delay"]
    return {
        "full_scale_current": q(FULL_SCALE_CURRENT, "A"),
        "offset_as_share_of_full_scale": q(offset_share, "1"),
        "offset_as_current": q(offset, "A"),
        "dc_current_in_the_output": q(offset, "A"),
        "dc_current_over_rated_rms": q(offset / s["fundamental_rms"], "1"),
        "gain_error": q(HALL_GAIN_ERROR, "1"),
        "error_at_operating_point": q(HALL_GAIN_ERROR + offset / s["fundamental_peak"], "1"),
        "bandwidth": q(bandwidth, "Hz"),
        "delay": q(delay, "s"),
        "loop_crossover": q(s["crossover"], "Hz"), "loop_crossover_target": q(s["crossover_target"], "Hz"),
        "phase_lost_at_crossover": q(lost, "deg"),
        "phase_lost_delay_estimate": q(360.0 * s["crossover"] * delay, "deg"),
        "phase_margin_of_the_loop": q(s["phase_margin"], "deg"),
        "phase_margin_with_the_sensor": q(s["phase_margin"] - lost, "deg"),
        "phase_the_sampling_delay_costs": q(loop_delay_phase, "deg"),
        "bandwidth_that_costs_five_degrees": q(s["crossover"] / math.tan(math.radians(5.0)), "Hz"),
        "supply_power_assumed": q(HALL_SUPPLY_POWER, "W"),
    }


# --------------------------------------------------------------------- divider

def divider_row(v_dc: float, ratio: float, top: float) -> dict:
    """Power of the whole divider, V^2 / (R_t + R_b), and loading error, for the given ratio and upper string `top`."""
    source = ratio * top                                   # the two arms in parallel: R_t R_b / (R_t + R_b) = k R_t
    loading = LEAKAGE_CURRENT * source                     # V at the tap
    return {
        "upper_string": q(top, "Ohm"),
        "power": q(v_dc ** 2 * (1.0 - ratio) / top, "W"),
        "loading_error_at_the_link": q(loading / ratio, "V"),
        "loading_error": q(loading / ratio / v_dc, "1"),
    }


def divider(s: dict, top: float, tolerance: float) -> dict:
    v_dc = s["op"].v_dc
    ratio = ADC_REFERENCE / DIVIDER_FULL_SCALE
    bottom = ratio * top / (1.0 - ratio)
    if abs(bottom / (top + bottom) * DIVIDER_FULL_SCALE - ADC_REFERENCE) > 1e-12 * ADC_REFERENCE:
        raise ValueError("internal check failed: the divider does not return the full scale")
    count = math.ceil(DIVIDER_FULL_SCALE * (1.0 - ratio) / RESISTOR_WORKING_VOLTAGE - 1e-12)
    sensitivity = 1.0 - ratio                              # d(ratio)/ratio per relative change of either arm
    worst = sensitivity * 2.0 * tolerance
    rss = sensitivity * tolerance * math.sqrt(1.0 + 1.0 / count)
    if rss > worst + 1e-15:
        raise ValueError("internal check failed: the root-sum-square error exceeds the worst case")
    exact = max(abs((bottom * (1.0 + a * tolerance)) / (top * (1.0 - a * tolerance) + bottom * (1.0 + a * tolerance)) / ratio - 1.0) for a in (1.0, -1.0))
    source = ratio * top
    tau = source * FILTER_CAPACITANCE
    corner = 1.0 / (2.0 * math.pi * tau)
    row = divider_row(v_dc, ratio, top)
    return {
        "full_scale_voltage": q(DIVIDER_FULL_SCALE, "V"), "converter_range": q(ADC_REFERENCE, "V"),
        "ratio": q(ratio, "1"),
        "upper_string": q(top, "Ohm"), "lower_resistor": q(bottom, "Ohm"),
        "resistors_in_the_upper_string": count,
        "each_upper_resistor": q(top / count, "Ohm"),
        "voltage_per_upper_resistor_at_full_scale": q(DIVIDER_FULL_SCALE * (1.0 - ratio) / count, "V"),
        "output_at_the_operating_point": q(ratio * v_dc, "V"),
        "current": q(v_dc / (top + bottom), "A"),
        "power": row["power"],
        "power_of_the_upper_string": q((v_dc * (1.0 - ratio)) ** 2 / top, "W"),
        "power_per_upper_resistor": q((v_dc * (1.0 - ratio)) ** 2 / top / count, "W"),
        "tolerance": q(tolerance, "1"),
        "sensitivity_of_the_ratio": q(sensitivity, "1"),
        "ratio_error_worst_case": q(worst, "1"), "ratio_error_root_sum_square": q(rss, "1"),
        "ratio_error_worst_case_exact": q(exact, "1"), "error_worst_case_exact_at_the_link": q(exact * v_dc, "V"),
        "root_sum_square_takes_as_independent": count + 1,
        "error_worst_case_at_the_link": q(worst * v_dc, "V"), "error_root_sum_square_at_the_link": q(rss * v_dc, "V"),
        "source_resistance_at_the_tap": q(source, "Ohm"),
        "leakage_current_assumed": q(LEAKAGE_CURRENT, "A"),
        "loading_error_at_the_link": row["loading_error_at_the_link"], "loading_error": row["loading_error"],
        "error_at_operating_point": q(worst + row["loading_error"]["value"], "1"),
        "filter_time_constant": q(tau, "s"), "filter_corner": q(corner, "Hz"),
        "share_of_switching_ripple_passed": q(1.0 / math.sqrt(1.0 + (s["op"].f_sw / corner) ** 2), "1"),
        "sweep": [divider_row(v_dc, ratio, r) for r in DIVIDER_STRINGS],
    }


# --------------------------------------------------------------------- the lab

def analyse(shunt_resistance: float = 1e-3, shunt_inductance: float = 5e-9, ct_turns: float = 100.0, ct_burden: float = 10.0,
            hall_offset: float = 0.005, hall_bandwidth: float = 50e3, divider_top: float = 2e6, tolerance: float = 0.01,
            adc_bits: int = 12) -> dict:
    for name, value in (("shunt_resistance", shunt_resistance), ("shunt_inductance", shunt_inductance), ("ct_turns", ct_turns),
                        ("ct_burden", ct_burden), ("hall_bandwidth", hall_bandwidth), ("divider_top", divider_top)):
        core.positive(name, value)
    hall_offset, tolerance = share("hall_offset", hall_offset), share("tolerance", tolerance)
    if ct_turns < 1.0:
        raise ValueError("ct_turns must be at least 1")
    if isinstance(adc_bits, bool) or not isinstance(adc_bits, int) or not 6 <= adc_bits <= 24:
        raise ValueError(f"adc_bits must be an integer from 6 to 24, got {adc_bits!r}")
    s = signals()
    op = s["op"]
    if shunt_resistance * FULL_SCALE_CURRENT ** 2 > 0.01 * op.power:
        raise ValueError("shunt_resistance is too large: at full scale one shunt would dissipate more than 1 % of the rated power")
    sh, ct = shunt(s, shunt_resistance, shunt_inductance), current_transformer(s, ct_turns, ct_burden)
    ha, dv = hall(s, hall_offset, hall_bandwidth), divider(s, divider_top, tolerance)
    counts = 2 ** adc_bits
    buck_shunt = 0.05 / s["buck_current"]                   # a shunt that gives 50 mV at the 2.5 A of the cell
    result = {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {
            "shunt_resistance": q(shunt_resistance, "Ohm"), "shunt_inductance": q(shunt_inductance, "H"),
            "ct_turns": q(ct_turns, "1"), "ct_burden": q(ct_burden, "Ohm"),
            "hall_offset": q(hall_offset, "1"), "hall_bandwidth": q(hall_bandwidth, "Hz"),
            "divider_top": q(divider_top, "Ohm"), "tolerance": q(tolerance, "1"), "adc_bits": adc_bits,
        },
        "signals": {
            "phase_current_rms": q(s["rms"], "A"), "phase_current_peak": q(s["peak"], "A"),
            "phase_current_fundamental_peak": q(s["fundamental_peak"], "A"),
            "phase_current_fundamental_rms": q(s["fundamental_rms"], "A"),
            "phase_current_ripple_peak": q(s["ripple_peak"], "A"),
            "phase_current_largest_slope": q(s["largest_slope"], "A/s"),
            "dc_link_voltage": q(op.v_dc, "V"), "switching_frequency": q(op.f_sw, "Hz"), "output_frequency": q(op.f_out, "Hz"),
            "rated_power": q(op.power, "W"), "phase_inductance": q(op.l_phase, "H"),
            "switch_node_steepest_dv_dt": q(s["dv_dt"], "V/s"),
            "current_loop_crossover": q(s["crossover"], "Hz"), "current_loop_phase_margin": q(s["phase_margin"], "deg"),
            "current_loop_sampling_period": q(s["sampling_period"], "s"),
            "buck_inductor_current": q(s["buck_current"], "A"), "buck_inductor_ripple": q(s["buck_ripple"], "A"),
        },
        "shunt": sh,
        "current_transformer": ct,
        "hall": ha,
        "divider": dv,
        "adc": {
            "bits": adc_bits, "counts": counts,
            "current_per_count": q(2.0 * FULL_SCALE_CURRENT / counts, "A"),
            "voltage_per_count": q(DIVIDER_FULL_SCALE / counts, "V"),
            "counts_across_the_ripple": q(2.0 * s["ripple_peak"] / (2.0 * FULL_SCALE_CURRENT / counts), "1"),
            "sample_where_the_carrier_turns_differs_from_the_fundamental_by": q(max(sampling_deviation(s["solution"], 0.0), sampling_deviation(s["solution"], 0.5)), "A"),
            "sample_a_quarter_period_later_differs_by": q(sampling_deviation(s["solution"], 0.25), "A"),
        },
        "comparison": [
            {"sensor": "shunt with a matched filter and an isolated amplifier", "passes_dc": True, "lower_corner": q(0.0, "Hz"),
             "upper_corner": q(AMPLIFIER_BANDWIDTH, "Hz"), "upper_corner_set_by": "the amplifier (assumed)",
             "error_at_operating_point": sh["error_at_operating_point"], "loss": sh["loss_at_rated_current"],
             "isolates": "only with its amplifier"},
            {"sensor": "current transformer", "passes_dc": False, "lower_corner": ct["high_pass_corner"],
             "upper_corner": ct["upper_corner_from_leakage"], "upper_corner_set_by": "leakage inductance and burden (assumed)",
             "error_at_operating_point": ct["at_the_fundamental"]["error"], "loss": ct["at_the_fundamental"]["burden_loss_at_what_it_reports"],
             "isolates": "yes"},
            {"sensor": "Hall sensor", "passes_dc": True, "lower_corner": q(0.0, "Hz"), "upper_corner": ha["bandwidth"],
             "upper_corner_set_by": "the sensor (assumed)", "error_at_operating_point": ha["error_at_operating_point"],
             "loss": ha["supply_power_assumed"], "isolates": "yes"},
            {"sensor": "divider on the DC link", "passes_dc": True, "lower_corner": q(0.0, "Hz"), "upper_corner": dv["filter_corner"],
             "upper_corner_set_by": "its filter capacitor", "error_at_operating_point": dv["error_at_operating_point"],
             "loss": dv["power"], "isolates": "no"},
        ],
        "buck": {
            "inductor_current": q(s["buck_current"], "A"),
            "shunt_for_50_mV": q(buck_shunt, "Ohm"),
            "shunt_loss": q(buck_shunt * s["buck_current"] ** 2, "W"),
            "shunt_loss_as_share_of_power": q(buck_shunt * s["buck_current"] ** 2 / s["buck_power"], "1"),
            "current_transformer_reports_of_the_inductor_current": "only the ripple: the average is a direct current",
            "ripple_a_current_transformer_could_report": q(s["buck_ripple"], "A"),
        },
        "assumed": ASSUMED,
        "assumptions": [
            "Every sensor, amplifier and converter figure is assumed, of usual size; none describes a product.",
            "The phase current is that of the switched inverter model with ideal switches: linear between two switching instants.",
            "Shunt: a resistance in series with a constant inductance. Current transformer: one-pole high-pass, abrupt saturation, no remanence.",
            "Hall sensor: offset, gain error and one pole. Divider: ideal resistors with a tolerance, a constant leakage current, one capacitor.",
            "Errors at the operating point are worst-case sums before any calibration, as a share of the peak of the fundamental current or of the DC-link voltage.",
        ],
        "limitations": [
            "Model values of assumed parts, not measurements: no noise, no drift with age, no layout, no thermal model of the shunt.",
            "The common-mode rejection of a real amplifier falls with frequency; the single figure used here flatters it.",
            "Calibration against a reference is how the errors of a real sensor are found. The lab prepares for the laboratory and does not replace it.",
        ],
    }
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--shunt-resistance", type=float, default=1e-3, help="shunt in the phase output in Ohm (default: %(default)s)")
    parser.add_argument("--shunt-inductance", type=float, default=5e-9, help="its series inductance in H (default: %(default)s, assumed)")
    parser.add_argument("--ct-turns", type=float, default=100.0, help="secondary turns of the current transformer (default: %(default)s)")
    parser.add_argument("--ct-burden", type=float, default=10.0, help="burden resistor in Ohm (default: %(default)s)")
    parser.add_argument("--hall-offset", type=float, default=0.005, help="offset of the Hall sensor as a share of full scale (default: %(default)s)")
    parser.add_argument("--hall-bandwidth", type=float, default=50e3, help="bandwidth of the Hall sensor in Hz (default: %(default)s)")
    parser.add_argument("--divider-top", type=float, default=2e6, help="upper string of the divider in Ohm (default: %(default)s)")
    parser.add_argument("--tolerance", type=float, default=0.01, help="tolerance of the divider resistors as a share (default: %(default)s)")
    parser.add_argument("--adc-bits", type=int, default=12, help="resolution of the converter in bits (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.shunt_resistance, args.shunt_inductance, args.ct_turns, args.ct_burden, args.hall_offset, args.hall_bandwidth,
                   args.divider_top, args.tolerance, args.adc_bits)


if __name__ == "__main__":
    core.run_cli(main)
