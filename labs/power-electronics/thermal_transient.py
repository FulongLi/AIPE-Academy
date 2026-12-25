"""Lab 4 - Junction temperature in time: thermal impedance, ripple, standstill and overload.

Purpose
    A thermal resistance says where the junction temperature settles. A thermal impedance says
    how it gets there. Use it to find the temperature ripple at the output frequency of the
    inverter, the temperature at standstill, where one device carries the peak current without
    pause, and the rise during a short overload.

Inputs (SI units)
    --f-out         output frequency in Hz (default 50)
    --load          share of the rated 10 kW (default 1.0)
    --overload      load share during the overload (default 1.25)
    --overload-time duration of the overload in s (default 10)
    --trace         also print the junction temperature over one period

Assumptions
    See loss_core.py. The junction-to-case path is a Foster network of four stages; the case with
    its pad and the heat sink follow as two more Foster pairs (all assumed). Chaining them is
    an approximation that lets pad and sink warm from the first instant. The loss over the
    period is that of loss_core.position_power at 150 degC, averaged in 144 windows; at other
    output frequencies the same loss waveform is kept. The sink carries the six devices, whose
    losses are shifted in time against each other. At standstill the output voltage is zero,
    each device of a leg is on for half of the time, and the phase currents are frozen at the
    angle that loads one device most.

Outputs (JSON)
    impedance       thermal impedance against time for junction to case, junction to sink and
                    junction to ambient
    ripple          mean, peak and peak-to-peak junction temperature over one output period,
                    and the same for other output frequencies
    standstill      loss and junction temperature of the most loaded device at 0 Hz, and the
                    current at which it reaches the design limit
    overload        mean junction temperature at the end of the overload, the peak of the
                    ripple on top of it, the time to the design limit for both, the mean
                    if the overload lasted, and mean and peak for overloads of 1 s to
                    1000 s, in the steps of the lesson's figure
    aipe_thermal    comparison of the ripple with AIPE Thermal Design, if installed

Validation performed by the script
    The mean of the junction temperature over the period equals the steady-state value from the
    thermal resistances; the ripple falls as the output frequency rises; the impedances tend to
    the thermal resistances.

Limits
    A model result, not a measurement. Loss evaluated at a fixed junction temperature; no
    feedback of the ripple on the loss.

Reproduce
    python labs/power-electronics/thermal_transient.py
    python labs/power-electronics/thermal_transient.py --f-out 5
    python labs/power-electronics/thermal_transient.py --overload 1.2 --overload-time 60
"""
from __future__ import annotations

import argparse
import math

import loss_core as lc

MODEL = "thermal-transient-v1"
WINDOWS = 144
SAMPLES = 8          # samples inside each window
T_LOSS = lc.T_J_DESIGN
DEVICE_STAGES = lc.FOSTER_JC + ((lc.R_CS, lc.TAU_CS),)
OVERLOAD_TIMES = (1.0, 3.0, 10.0, 30.0, 60.0, 100.0, 300.0, 1000.0)   # s, the sweep of the duration of the overload
SHIFTS = (0, WINDOWS // 3, 2 * WINDOWS // 3, WINDOWS // 2, WINDOWS // 3 + WINDOWS // 2, 2 * WINDOWS // 3 + WINDOWS // 2)


def periodic_response(stages, profile: list[float], period: float) -> list[float]:
    """Steady periodic temperature rise of a Foster network under a piecewise-constant periodic power.

    Exact per stage: within a window x(t) = x_k e^(-t/tau) + R p_k (1 - e^(-t/tau)); the start value follows from
    the condition that the rise repeats after one period. Returns SAMPLES values per window.
    """
    n, dt = len(profile), period / len(profile)
    out = [0.0] * (n * SAMPLES)
    for r, tau in stages:
        a = math.exp(-dt / tau)
        x = sum(r * (1.0 - a) * p * a ** (n - 1 - k) for k, p in enumerate(profile)) / (1.0 - a ** n)
        for k, p in enumerate(profile):
            for j in range(SAMPLES):
                e = math.exp(-(j * dt / SAMPLES) / tau)
                out[k * SAMPLES + j] += x * e + r * p * (1.0 - e)
            x = a * x + r * (1.0 - a) * p
    return out


def junction_over_period(profile: list[float], f_out: float, r_sa: float = lc.R_SA, t_ambient: float = lc.T_AMBIENT) -> dict:
    period = 1.0 / f_out
    total = [sum(profile[(k - s) % WINDOWS] for s in SHIFTS) for k in range(WINDOWS)]
    device = periodic_response(DEVICE_STAGES, profile, period)
    sink = periodic_response(((r_sa, lc.TAU_SA),), total, period)
    trace = [t_ambient + d + s for d, s in zip(device, sink)]
    jc_only = periodic_response(lc.FOSTER_JC, profile, period)
    mean = sum(trace) / len(trace)
    return {"trace": trace, "mean": mean, "peak": max(trace), "minimum": min(trace), "jc_ripple": max(jc_only) - min(jc_only),
            "jc_peak_above_mean": max(jc_only) - sum(jc_only) / len(jc_only), "sink_ripple": max(sink) - min(sink)}


STANDSTILL_MODULATION = 0.0   # no output voltage at standstill: each position of a leg is on for half of the time


def standstill_powers(angle: float, i_peak: float) -> list[float]:
    """Loss of the six devices with the currents frozen at an angle: upper and lower device of the legs a, b, c."""
    offsets = (0.0, -2.0 * math.pi / 3.0, -4.0 * math.pi / 3.0)
    return [lc.position_power(angle + o + half, i_peak, T_LOSS, modulation=STANDSTILL_MODULATION) for o in offsets for half in (0.0, math.pi)]


def standstill(load: float, r_sa: float = lc.R_SA, t_ambient: float = lc.T_AMBIENT) -> dict:
    i_peak = lc.peak_current(load)
    angles = [2.0 * math.pi * k / 720.0 for k in range(720)]
    worst = max(angles, key=lambda th: lc.position_power(th, i_peak, T_LOSS, modulation=STANDSTILL_MODULATION))
    powers = standstill_powers(worst, i_peak)
    hottest, total = max(powers), sum(powers)
    return {"angle": worst, "hottest": hottest, "total": total,
            "junction": t_ambient + total * r_sa + hottest * (lc.R_JC + lc.R_CS)}


def aipe_comparison(profile: list[float], f_out: float, own: dict) -> dict:
    try:
        from aipe_thermal import network as net, system as sy
    except ImportError:
        return {"status": "skipped", "reason": "aipe_thermal is not installed; see requirements-labs.txt"}
    mean = sum(profile) / len(profile)
    zth = net.FosterNetwork.from_pairs([list(stage) for stage in lc.FOSTER_JC])
    first = sy.SwitchPosition("switch.0", sink="sink", loss=sy.DeviceLoss.from_profile(sy.LossProfile(period_s=1.0 / f_out, power_W=tuple(profile))),
                              r_jc=lc.R_JC, r_cs=lc.R_CS, zth_jc=zth)
    others = [sy.SwitchPosition(f"switch.{k}", sink="sink", loss=sy.DeviceLoss.constant(mean), r_jc=lc.R_JC, r_cs=lc.R_CS) for k in range(1, lc.POSITIONS)]
    result = sy.evaluate_system([first] + others, {"sink": net.SharedHeatSink(r_sa=lc.R_SA, t_ambient_C=lc.T_AMBIENT)}, t_ambient_C=lc.T_AMBIENT,
                                electrothermal=False, samples_per_window=SAMPLES)
    ripple = result["sinks"]["sink"]["devices"][0]["ripple"]
    theirs = ripple["ripple_peak_to_peak_K"]
    return {"status": "executed", "what": "peak-to-peak ripple of the junction against the case over one output period, same loss profile and Foster network",
            "aipe_thermal": lc.q(theirs, "K"), "this_lab": lc.q(own["jc_ripple"], "K"),
            "relative_difference": lc.q(lc.core.relative_difference(own["jc_ripple"], theirs), "1"),
            "mean_junction_aipe_thermal": lc.q(ripple["tj_mean_C"], "degC"), "mean_junction_this_lab": lc.q(own["mean"], "degC")}


def analyse(f_out: float = lc.OP.f_out, load: float = 1.0, overload: float = 1.25, overload_time: float = 10.0, trace: bool = False) -> dict:
    f_out, load, overload = lc.positive("f_out", f_out), lc.positive("load", load), lc.positive("overload", overload)
    overload_time = lc.positive("overload_time", overload_time)
    if load > 1.25 or overload > 1.25:
        raise ValueError("loads above 1.25 lie outside the currents the switching energy was checked at")
    if overload < load:
        raise ValueError("the overload must not be smaller than the load it starts from")
    i_peak = lc.peak_current(load)
    profile = lc.loss_profile(i_peak, T_LOSS, WINDOWS)
    mean_loss = sum(profile) / len(profile)
    own = junction_over_period(profile, f_out)
    steady = lc.junction_steady(mean_loss)["junction"]
    if abs(own["mean"] - steady) > 0.02:
        raise ValueError("internal check failed: the mean over the period differs from the steady-state junction temperature")
    rows = []
    for f in (200.0, 50.0, 10.0, 5.0, 1.0, 0.5):
        r = junction_over_period(profile, f)
        ripple = r["peak"] - r["minimum"]
        rows.append({"output_frequency": lc.q(f, "Hz"), "peak_to_peak": lc.q(ripple, "K"), "peak": lc.q(r["peak"], "degC"),
                     "peak_above_mean": lc.q(r["peak"] - r["mean"], "K")})
    ripples = [row["peak_to_peak"]["value"] for row in rows]
    if ripples != sorted(ripples):
        raise ValueError("internal check failed: the ripple does not grow as the output frequency falls")
    still = standstill(load)

    def still_at_limit() -> float:
        low, high = 0.05, 1.25
        if standstill(high)["junction"] <= lc.T_J_DESIGN:
            return high
        for _ in range(50):
            mid = 0.5 * (low + high)
            if standstill(mid)["junction"] <= lc.T_J_DESIGN:
                low = mid
            else:
                high = mid
        return low

    extra = lc.position_loss(lc.peak_current(overload), T_LOSS)["total"] - lc.position_loss(i_peak, T_LOSS)["total"]
    during = junction_over_period(lc.loss_profile(lc.peak_current(overload), T_LOSS, WINDOWS), f_out)
    swing_up = during["peak"] - during["mean"]      # how far the peak of the ripple lies above the mean during the overload

    def overload_junction(t: float) -> float:
        return steady + extra * (lc.foster_impedance(DEVICE_STAGES, t) + lc.POSITIONS * lc.foster_impedance(((lc.R_SA, lc.TAU_SA),), t))

    final = steady + extra * lc.effective_resistance()
    time_to_limit = None
    if final > lc.T_J_DESIGN:
        low, high = 0.0, 100.0 * lc.TAU_SA
        for _ in range(80):
            mid = 0.5 * (low + high)
            if overload_junction(mid) < lc.T_J_DESIGN:
                low = mid
            else:
                high = mid
        time_to_limit = 0.5 * (low + high)
    peak_to_limit = None
    if final + swing_up > lc.T_J_DESIGN and steady + swing_up < lc.T_J_DESIGN:
        low, high = 0.0, 100.0 * lc.TAU_SA
        for _ in range(80):
            mid = 0.5 * (low + high)
            if overload_junction(mid) + swing_up < lc.T_J_DESIGN:
                low = mid
            else:
                high = mid
        peak_to_limit = 0.5 * (low + high)
    times = (1e-3, 1e-2, 0.1, 1.0, 10.0, 100.0, 1000.0)
    result = {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"output_frequency": lc.q(f_out, "Hz"), "load_share": lc.q(load, "1"), "overload_share": lc.q(overload, "1"),
                   "overload_time": lc.q(overload_time, "s"), "junction_temperature_of_the_loss": lc.q(T_LOSS, "degC")},
        "cooling": lc.cooling_inputs(),
        "foster_network_junction_to_case": [{"resistance": lc.q(r, "K/W"), "time_constant": lc.q(tau, "s")} for r, tau in lc.FOSTER_JC],
        "time_constants": {"case_to_sink": lc.q(lc.TAU_CS, "s"), "sink_to_ambient": lc.q(lc.TAU_SA, "s")},
        "impedance": [{"time": lc.q(t, "s"), "junction_to_case": lc.q(lc.foster_impedance(lc.FOSTER_JC, t), "K/W"),
                       "junction_to_sink": lc.q(lc.foster_impedance(DEVICE_STAGES, t), "K/W"),
                       "junction_to_ambient_six_devices": lc.q(lc.foster_impedance(DEVICE_STAGES, t)
                                                             + lc.POSITIONS * lc.foster_impedance(((lc.R_SA, lc.TAU_SA),), t), "K/W")} for t in times],
        "loss_over_the_period": {"mean": lc.q(mean_loss, "W"), "peak": lc.q(max(profile), "W"), "minimum": lc.q(min(profile), "W"),
                                 "peak_over_mean": lc.q(max(profile) / mean_loss, "1"), "windows": WINDOWS},
        "ripple": {
            "mean": lc.q(own["mean"], "degC"), "peak": lc.q(own["peak"], "degC"), "minimum": lc.q(own["minimum"], "degC"),
            "peak_to_peak": lc.q(own["peak"] - own["minimum"], "K"), "peak_above_mean": lc.q(own["peak"] - own["mean"], "K"),
            "of_the_junction_against_the_case": lc.q(own["jc_ripple"], "K"), "of_the_sink": lc.q(own["sink_ripple"], "K"),
            "steady_state_from_resistances": lc.q(steady, "degC"),
            "against_output_frequency": rows,
        },
        "standstill": {
            "duty_cycle": lc.q(0.5 * (1.0 + STANDSTILL_MODULATION), "1"),
            "loss_of_the_most_loaded_device": lc.q(still["hottest"], "W"), "ratio_to_mean_loss": lc.q(still["hottest"] / mean_loss, "1"),
            "loss_on_the_sink": lc.q(still["total"], "W"), "junction": lc.q(still["junction"], "degC"),
            "above_rotating_mean": lc.q(still["junction"] - steady, "K"), "within_design_limit": still["junction"] <= lc.T_J_DESIGN,
            "load_share_at_design_limit": lc.q(still_at_limit(), "1"),
        },
        "overload": {
            "extra_loss_per_device": lc.q(extra, "W"), "junction_before": lc.q(steady, "degC"),
            "junction_at_end": lc.q(overload_junction(overload_time), "degC"), "rise": lc.q(overload_junction(overload_time) - steady, "K"),
            "junction_if_it_lasted": lc.q(final, "degC"),
            "time_to_design_limit": lc.q(time_to_limit, "s") if time_to_limit is not None else None,
            "rise_after_one_second": lc.q(overload_junction(1.0) - steady, "K"),
            "peak_above_mean_during_overload": lc.q(swing_up, "K"),
            "peak_at_end": lc.q(overload_junction(overload_time) + swing_up, "degC"),
            "time_until_the_peak_reaches_the_design_limit": lc.q(peak_to_limit, "s") if peak_to_limit is not None else None,
            "note": "junction_before, junction_at_end and junction_if_it_lasted are means over the output period.",
            "against_duration": [{
                "time": lc.q(t, "s"), "junction": lc.q(overload_junction(t), "degC"), "rise": lc.q(overload_junction(t) - steady, "K"),
                "peak": lc.q(overload_junction(t) + swing_up, "degC"),
                "peak_margin_to_design_limit": lc.q(lc.T_J_DESIGN - overload_junction(t) - swing_up, "K"),
                "peak_within_design_limit": overload_junction(t) + swing_up <= lc.T_J_DESIGN} for t in OVERLOAD_TIMES],
        },
        "aipe_thermal": aipe_comparison(profile, f_out, own),
        "assumptions": [lc.DEVICE_NOTE, lc.COOLING_NOTE,
                        "Loss over the period evaluated at 150 degC. The loss waveform of the rated point is kept at every output "
                        "frequency, to show the effect of the frequency alone; a drive at low speed has a lower voltage.",
                        "At standstill the output voltage is taken as zero, so each device of a leg is on for half of the time, and "
                        "the currents are frozen at the angle that loads one device most.",
                        "Pad and heat sink follow the junction-to-case network as further Foster pairs. That is an approximation: it "
                        "lets them warm from the first instant, so a rise over seconds to minutes comes out too fast."],
        "limitations": ["No feedback of temperature on loss; one time constant for pad and sink. " + lc.LIMITATIONS[0]],
    }
    if trace:
        result["trace"] = {"angle": lc.q([360.0 * k / len(own["trace"]) for k in range(len(own["trace"]))], "deg"),
                           "junction": lc.q(own["trace"], "degC"), "loss": lc.q(profile, "W")}
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--f-out", type=float, default=lc.OP.f_out, help="output frequency in Hz (default: %(default)s)")
    parser.add_argument("--load", type=float, default=1.0, help="share of rated power (default: %(default)s)")
    parser.add_argument("--overload", type=float, default=1.25, help="load share during the overload (default: %(default)s)")
    parser.add_argument("--overload-time", type=float, default=10.0, help="duration of the overload in s (default: %(default)s)")
    parser.add_argument("--trace", action="store_true", help="also print the junction temperature over one period")
    args = parser.parse_args()
    return analyse(args.f_out, args.load, args.overload, args.overload_time, args.trace)


if __name__ == "__main__":
    lc.run_cli(main)
