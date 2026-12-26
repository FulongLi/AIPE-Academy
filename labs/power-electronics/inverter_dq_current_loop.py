"""Lab 5 - The dq frame and the current loop.

Purpose
    Transform the three phase quantities of the inverter into two constant quantities, derive the
    per-axis current plant, design a PI current controller for a chosen crossover frequency, read
    its stability margins on the sampled loop and step the current reference in a simulation of the
    two coupled axes. Then show what limits the bandwidth: the delay of sampling and PWM.

Conventions (the same as the AIPE article on dq modelling)
    Amplitude-invariant Clarke transform (factor 2/3); Park transform
        x_d =  x_alpha cos(theta) + x_beta sin(theta),   x_q = -x_alpha sin(theta) + x_beta cos(theta)
    d axis aligned with the source voltage vector, so v_d = E (the PEAK phase voltage) and v_q = 0.
    Current positive out of the bridge. Per axis, with u the bridge voltage and v the source voltage:
        L di_d/dt = u_d - R i_d - v_d + w L i_q
        L di_q/dt = u_q - R i_q - v_q - w L i_d
    P = (3/2)(v_d i_d + v_q i_q),  Q = (3/2)(v_q i_d - v_d i_q).

Inputs (SI units; defaults are the 10 kW reference point of the module)
    --v-dc 800  --v-ll-rms 400  --f-out 50  --pulses 201  --power 10000  --power-factor 0.9
    --l-phase 2.5e-3  [--leading]
    --r-phase 0.02          ASSUMED series resistance per phase in Ohm
    --crossover-hz F        wanted crossover; default: switching frequency / 20
    --step-fraction 0.1     size of the i_d reference step, as a fraction of the rated i_d

Model
    Averaged plant (switching ripple neglected). One current sample and one controller update per
    switching period; the computed voltage is applied one period later (one sample of computation
    delay) and held for a period (zero-order hold). Cross-coupling and source voltage are fed
    forward from the sampled currents. The time simulation integrates the two coupled axes with a
    fourth-order Runge-Kutta step; it does not limit the voltage.

Outputs (JSON)
    transform, steady_state, plant, controller, margins, step_response, bandwidth_sweep, step_response_sweep,
    aipe_electrical (the same design by AIPE-Electrical-Design v0.6.0, if installed)

Validation performed by the script
    abc -> dq -> abc returns the input; abc power equals dq power; the closed loop of the default
    design is stable with a phase margin above 45 degrees.

Limits
    No switching, no PLL, no DC-link voltage loop, no anti-windup, no dead-time effect, exact
    knowledge of L for the decoupling. Margins are model margins; nothing was measured.

Reproduce
    python labs/power-electronics/inverter_dq_current_loop.py
    python labs/power-electronics/inverter_dq_current_loop.py --crossover-hz 1500
"""
from __future__ import annotations

import argparse
import cmath
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inverter_core as core  # noqa: E402

MODEL = "three-phase-inverter-dq-current-loop-averaged"
STEP_DIVISORS = (40.0, 30.0, 20.0, 15.0, 10.0, 8.0)  # crossover targets f_sw / n whose step response is tabulated


def park(alpha: float, beta: float, theta: float) -> tuple[float, float]:
    return (alpha * math.cos(theta) + beta * math.sin(theta), -alpha * math.sin(theta) + beta * math.cos(theta))


def inverse_park(d: float, q_: float, theta: float) -> tuple[float, float]:
    return (d * math.cos(theta) - q_ * math.sin(theta), d * math.sin(theta) + q_ * math.cos(theta))


def inverse_clarke(alpha: float, beta: float) -> tuple[float, float, float]:
    return (alpha, -alpha / 2.0 + math.sqrt(3.0) * beta / 2.0, -alpha / 2.0 - math.sqrt(3.0) * beta / 2.0)


def abc_to_dq(abc: tuple[float, float, float], theta: float) -> tuple[float, float]:
    return park(*core.clarke(*abc), theta)


def transform_check(op: core.OperatingPoint, samples: int = 24) -> dict:
    """Transform the balanced phase voltages and currents of the operating point at several instants."""
    worst_reconstruction = worst_power = 0.0
    values = None
    for k in range(samples):
        theta = 2.0 * math.pi * k / samples
        v_abc = tuple(op.source_peak * math.cos(theta - lag) for lag in core.PHASE_LAGS)
        i_abc = tuple(op.current_peak * math.cos(theta - lag - op.phi) for lag in core.PHASE_LAGS)
        v_d, v_q = abc_to_dq(v_abc, theta)
        i_d, i_q = abc_to_dq(i_abc, theta)
        back = inverse_clarke(*inverse_park(i_d, i_q, theta))
        worst_reconstruction = max(worst_reconstruction, max(abs(a - b) for a, b in zip(back, i_abc)))
        p_abc = sum(v * i for v, i in zip(v_abc, i_abc))
        worst_power = max(worst_power, abs(p_abc - 1.5 * (v_d * i_d + v_q * i_q)))
        values = (v_d, v_q, i_d, i_q)
    if worst_reconstruction > 1e-9 * op.current_peak or worst_power > 1e-9 * op.power:
        raise ValueError("internal check failed: the dq transform does not preserve the signals or the power")
    v_d, v_q, i_d, i_q = values
    scale = math.sqrt(1.5)
    return {
        "v_d": core.q(v_d, "V"), "v_q": core.q(0.0 if abs(v_q) < 1e-9 * v_d else v_q, "V"),
        "i_d": core.q(i_d, "A"), "i_q": core.q(i_q, "A"),
        "active_power": core.q(1.5 * (v_d * i_d + v_q * i_q), "W"),
        "reactive_power": core.q(1.5 * (v_q * i_d - v_d * i_q), "var"),
        "largest_reconstruction_error": core.q(worst_reconstruction, "A"),
        "largest_power_difference_abc_vs_dq": core.q(worst_power, "W"),
        "power_invariant_convention_for_comparison": {
            "v_d": core.q(scale * v_d, "V"), "i_d": core.q(scale * i_d, "A"),
            "note": "With the power-invariant transform (factor sqrt(2/3)) every dq value is sqrt(3/2) times larger and "
                    "P = v_d i_d + v_q i_q without the factor 3/2. Never mix the two conventions.",
        },
    }


def steady_state(op: core.OperatingPoint, r_phase: float) -> dict:
    w_l = op.omega * op.l_phase
    v_d, i_d, i_q = op.source_peak, op.current_peak * math.cos(op.phi), -op.current_peak * math.sin(op.phi)
    u_d = v_d + r_phase * i_d - w_l * i_q
    u_q = r_phase * i_q + w_l * i_d
    magnitude = math.hypot(u_d, u_q)
    return {
        "i_d": i_d, "i_q": i_q, "v_d": v_d, "u_d": u_d, "u_q": u_q, "u_magnitude": magnitude,
        "modulation_index": magnitude / (op.v_dc / 2.0), "coupling_voltage": w_l * op.current_peak,
    }


def loop_gain(frequency: float, kp: float, ki: float, l_phase: float, r_phase: float, ts: float, delay_samples: int = 1) -> complex:
    """Open-loop gain of the sampled current loop at a frequency in Hz (PI x delay x zero-order-hold plant)."""
    z = cmath.exp(2j * math.pi * frequency * ts)
    a = math.exp(-r_phase * ts / l_phase)
    controller = kp + ki * ts / (1.0 - 1.0 / z)
    plant = ((1.0 - a) / r_phase) / (z - a)
    return controller * z ** (-delay_samples) * plant


def margins(kp: float, ki: float, l_phase: float, r_phase: float, ts: float, delay_samples: int = 1) -> dict:
    """Gain crossover with phase margin and the first phase crossover with gain margin."""
    nyquist = 0.5 / ts
    gain = lambda f: abs(loop_gain(f, kp, ki, l_phase, r_phase, ts, delay_samples))

    def phase_deg(f: float) -> float:
        # The loop phase starts near -90 degrees and only falls; unwrap into (-360, 0].
        angle = math.degrees(cmath.phase(loop_gain(f, kp, ki, l_phase, r_phase, ts, delay_samples)))
        return angle if angle <= 0.0 else angle - 360.0

    def bisect(func, lo: float, hi: float) -> float:
        for _ in range(80):
            mid = math.sqrt(lo * hi)
            if (func(mid) > 0) == (func(lo) > 0):
                lo = mid
            else:
                hi = mid
        return math.sqrt(lo * hi)

    grid = [nyquist * 10 ** (-4.0 + 4.0 * k / 4000) for k in range(4001)]
    crossover = phase_cross = None
    for f0, f1 in zip(grid, grid[1:]):
        if crossover is None and gain(f0) >= 1.0 > gain(f1):
            crossover = bisect(lambda f: gain(f) - 1.0, f0, f1)
        if phase_cross is None and phase_deg(f0) > -180.0 >= phase_deg(f1):
            phase_cross = bisect(lambda f: phase_deg(f) + 180.0, f0, f1)
    if crossover is None:
        raise ValueError("the loop gain never crosses 1 below the Nyquist frequency; lower the crossover frequency")
    result = {"gain_crossover_hz": crossover, "phase_margin_deg": 180.0 + phase_deg(crossover)}
    if phase_cross is not None:
        result.update(phase_crossover_hz=phase_cross, gain_margin_db=-20.0 * math.log10(gain(phase_cross)))
    return result


def simulate_step(op: core.OperatingPoint, r_phase: float, kp: float, ki: float, step_fraction: float,
                  decoupling: bool = True, periods: int = 120, delay_samples: int = 1, substeps: int = 8) -> dict:
    """Step of the i_d reference from (1 - step_fraction) to 1 times its rated value; i_q reference constant."""
    ts, inductance, w = op.t_sw, op.l_phase, op.omega
    target = steady_state(op, r_phase)
    v_d = target["v_d"]
    i_d_start = (1.0 - step_fraction) * target["i_d"]
    i_d, i_q = i_d_start, target["i_q"]
    # Integrator states that hold the starting point in steady state (the feed-forward supplies the rest).
    x_d = r_phase * i_d - (0.0 if decoupling else w * inductance * i_q)
    x_q = r_phase * i_q + (0.0 if decoupling else w * inductance * i_d)
    pipeline = [(v_d + r_phase * i_d - w * inductance * i_q, r_phase * i_q + w * inductance * i_d)] * delay_samples
    trace = []

    def derivative(state, u):
        d, q_ = state
        return ((u[0] - r_phase * d - v_d + w * inductance * q_) / inductance, (u[1] - r_phase * q_ - w * inductance * d) / inductance)

    for k in range(periods):
        reference_d = target["i_d"]  # the step is applied at k = 0
        e_d, e_q = reference_d - i_d, target["i_q"] - i_q
        x_d += ki * ts * e_d
        x_q += ki * ts * e_q
        u_d = kp * e_d + x_d + v_d - (w * inductance * i_q if decoupling else 0.0)
        u_q = kp * e_q + x_q + (w * inductance * i_d if decoupling else 0.0)
        pipeline.append((u_d, u_q))
        applied = pipeline.pop(0)
        trace.append((k * ts, i_d, i_q, applied[0], applied[1]))
        h = ts / substeps
        for _ in range(substeps):
            s = (i_d, i_q)
            k1 = derivative(s, applied)
            k2 = derivative((s[0] + h / 2 * k1[0], s[1] + h / 2 * k1[1]), applied)
            k3 = derivative((s[0] + h / 2 * k2[0], s[1] + h / 2 * k2[1]), applied)
            k4 = derivative((s[0] + h * k3[0], s[1] + h * k3[1]), applied)
            i_d += h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
            i_q += h / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
    trace.append((periods * ts, i_d, i_q, pipeline[0][0], pipeline[0][1]))
    step = target["i_d"] - i_d_start
    normalised = [(t, (d - i_d_start) / step) for t, d, *_ in trace]
    t10 = next(t for t, y in normalised if y >= 0.1)
    t90 = next(t for t, y in normalised if y >= 0.9)
    settled = next((normalised[k][0] for k in range(len(normalised)) if all(abs(y - 1.0) <= 0.02 for _, y in normalised[k:])), None)
    if not all(math.isfinite(v) and abs(v) < 1e6 for row in trace for v in row[1:]):
        raise ValueError("the simulated loop diverges: lower the crossover frequency")
    return {
        "trace": trace, "step": step, "i_d_start": i_d_start, "i_d_final": target["i_d"],
        "rise_time_10_90": t90 - t10, "overshoot": max(y for _, y in normalised) - 1.0, "settling_time_2_percent": settled,
        "i_q_peak_deviation": max(abs(q_ - target["i_q"]) for _, _, q_, _, _ in trace),
        "bridge_voltage_peak": max(math.hypot(a, b) for *_, a, b in trace),
    }


def step_sweep(op: core.OperatingPoint, r_phase: float, step_fraction: float) -> list[dict]:
    """The simulated step of the i_d reference for several crossover targets, each designed by the rule of this lab.
    One row per target, ascending in crossover frequency."""
    rows = []
    for divisor in STEP_DIVISORS:
        f_c = op.f_sw / divisor
        kp, ki = 2.0 * math.pi * f_c * op.l_phase, 2.0 * math.pi * f_c * r_phase
        m = margins(kp, ki, op.l_phase, r_phase, op.t_sw)
        row = {
            "crossover_target": f"f_sw / {divisor:g}", "crossover_target_hz": core.q(f_c, "Hz"),
            "crossover_over_switching_frequency": core.q(1.0 / divisor, "1"),
            "kp": core.q(kp, "V/A"), "ki": core.q(ki, "V/(A s)"), "phase_margin": core.q(m["phase_margin_deg"], "deg"),
        }
        if m["phase_margin_deg"] <= 0.0 or m.get("gain_margin_db", 1.0) <= 0.0:
            row["skipped"] = "step not simulated: the loop is unstable at this crossover"
        else:
            step = simulate_step(op, r_phase, kp, ki, step_fraction, decoupling=True)
            coupled = simulate_step(op, r_phase, kp, ki, step_fraction, decoupling=False)
            row.update({
                "overshoot": core.q(step["overshoot"], "1"), "rise_time_10_90": core.q(step["rise_time_10_90"], "s"),
                "settling_time_2_percent": core.q(step["settling_time_2_percent"], "s"),
                "i_q_peak_deviation_with_decoupling": core.q(step["i_q_peak_deviation"], "A"),
                "i_q_peak_deviation_without_decoupling": core.q(coupled["i_q_peak_deviation"], "A"),
            })
        rows.append(row)
    return rows


def tool_comparison(op: core.OperatingPoint, r_phase: float, crossover_hz: float, kp: float, ki: float, own: dict) -> dict:
    try:
        from aipe_electrical.topologies.three_phase_inverter import control
    except Exception as error:
        return {"available": False, "skipped": f"aipe_electrical with its control part is not installed ({type(error).__name__}); "
                "install it with: python -m pip install \"aipe-electrical[sim,core] @ git+https://github.com/AIPE-Labs/AIPE-Electrical-Design@v0.6.0\""}
    design = control.design_dq_current_loop(l_phase=op.l_phase, r_phase=r_phase, f_sw=op.f_sw, v_dc=op.v_dc, crossover_hz=crossover_hz)
    tool_margins = design["margins"]
    rows = {"kp": (kp, design["kp_V_per_A"]), "ki": (ki, design["ki_V_per_As"])}
    for own_key, keys in (("gain_crossover_hz", ("gain_crossover_hz",)), ("phase_margin_deg", ("phase_margin_deg",)), ("gain_margin_db", ("gain_margin_db",))):
        value = next((tool_margins[k] for k in keys if isinstance(tool_margins.get(k), (int, float))), None)
        if value is not None and own_key in own:
            rows[own_key] = (own[own_key], value)
    return {
        "available": True, "package": "aipe-electrical", "function": "three_phase_inverter.control.design_dq_current_loop",
        "comparison": {name: {"lab": lab, "aipe_electrical": ref, "relative_difference": core.relative_difference(lab, ref)}
                       for name, (lab, ref) in rows.items()},
    }


def analyse(op: core.OperatingPoint | None = None, r_phase: float = 0.02, crossover_hz: float | None = None,
            step_fraction: float = 0.1, include_trace: bool = False) -> dict:
    op = op or core.OperatingPoint()
    r_phase = core.positive("r_phase", r_phase)
    step_fraction = core.positive("step_fraction", step_fraction)
    if step_fraction > 1.0:
        raise ValueError("step_fraction must not exceed 1")
    ts = op.t_sw
    crossover_hz = op.f_sw / 20.0 if crossover_hz is None else core.positive("crossover_hz", crossover_hz)
    if crossover_hz >= op.f_sw / 2.0:
        raise ValueError("crossover_hz must be below half the switching frequency")
    w_c = 2.0 * math.pi * crossover_hz
    kp, ki = w_c * op.l_phase, w_c * r_phase
    state = steady_state(op, r_phase)
    own = margins(kp, ki, op.l_phase, r_phase, ts)
    if crossover_hz <= op.f_sw / 20.0 + 1e-9 and own["phase_margin_deg"] < 45.0:
        raise ValueError("internal check failed: the default design has less than 45 degrees of phase margin")
    step = simulate_step(op, r_phase, kp, ki, step_fraction, decoupling=True)
    coupled = simulate_step(op, r_phase, kp, ki, step_fraction, decoupling=False)
    sweep = []
    for divisor in (40.0, 20.0, 10.0, 8.0, 6.0):
        f_c = op.f_sw / divisor
        k_p, k_i = 2.0 * math.pi * f_c * op.l_phase, 2.0 * math.pi * f_c * r_phase
        m = margins(k_p, k_i, op.l_phase, r_phase, ts)
        stable = m["phase_margin_deg"] > 0.0 and m.get("gain_margin_db", 1.0) > 0.0
        overshoot = simulate_step(op, r_phase, k_p, k_i, step_fraction)["overshoot"] if stable else None
        sweep.append({
            "crossover_target": f"f_sw / {divisor:g}", "crossover_target_hz": core.q(f_c, "Hz"), "kp": core.q(k_p, "V/A"),
            "phase_margin": core.q(m["phase_margin_deg"], "deg"),
            "phase_margin_delay_estimate": core.q(90.0 - 360.0 * f_c * 1.5 * ts, "deg"),
            "gain_margin": core.q(m.get("gain_margin_db"), "dB"),
            "stable": stable,
            "step_overshoot": core.q(overshoot, "1"),
        })
    limit_spwm, limit_svm = op.v_dc / 2.0, op.v_dc / math.sqrt(3.0)
    result = {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {**core.operating_point_inputs(op), "phase_resistance_assumed": core.q(r_phase, "Ohm"),
                   "crossover_target": core.q(crossover_hz, "Hz"), "step_fraction": core.q(step_fraction, "1")},
        "transform": transform_check(op),
        "steady_state": {
            "i_d": core.q(state["i_d"], "A"), "i_q": core.q(state["i_q"], "A"),
            "source_voltage_d": core.q(state["v_d"], "V"),
            "bridge_voltage_d": core.q(state["u_d"], "V"), "bridge_voltage_q": core.q(state["u_q"], "V"),
            "bridge_voltage_magnitude": core.q(state["u_magnitude"], "V"),
            "modulation_index": core.q(state["modulation_index"], "1"),
            "coupling_voltage_wLI": core.q(state["coupling_voltage"], "V"),
        },
        "plant": {
            "transfer_function": "i(s) / u(s) = 1 / (R + s L) per axis, after decoupling and feed-forward",
            "time_constant_L_over_R": core.q(op.l_phase / r_phase, "s"),
            "dc_gain": core.q(1.0 / r_phase, "A/V"),
            "sampling_period": core.q(ts, "s"),
            "loop_delay_estimate_1p5_Ts": core.q(1.5 * ts, "s"),
        },
        "controller": {
            "kp": core.q(kp, "V/A"), "ki": core.q(ki, "V/(A s)"), "pi_zero_equals_plant_pole": core.q(ki / kp, "rad/s"),
            "rule": "kp = 2 pi f_c L, ki = 2 pi f_c R: the PI zero cancels the plant pole and the loop gain is 2 pi f_c / s before the delay",
        },
        "margins": {
            "gain_crossover": core.q(own["gain_crossover_hz"], "Hz"), "phase_margin": core.q(own["phase_margin_deg"], "deg"),
            "gain_margin": core.q(own.get("gain_margin_db"), "dB"),
            "phase_margin_delay_estimate": core.q(90.0 - 360.0 * crossover_hz * 1.5 * ts, "deg"),
        },
        "step_response": {
            "i_d_from": core.q(step["i_d_start"], "A"), "i_d_to": core.q(step["i_d_final"], "A"),
            "rise_time_10_90": core.q(step["rise_time_10_90"], "s"), "overshoot": core.q(step["overshoot"], "1"),
            "settling_time_2_percent": core.q(step["settling_time_2_percent"], "s"),
            "i_q_peak_deviation_with_decoupling": core.q(step["i_q_peak_deviation"], "A"),
            "i_q_peak_deviation_without_decoupling": core.q(coupled["i_q_peak_deviation"], "A"),
            "bridge_voltage_peak": core.q(step["bridge_voltage_peak"], "V"),
            "voltage_limit_sine_triangle": core.q(limit_spwm, "V"), "voltage_limit_with_zero_sequence": core.q(limit_svm, "V"),
            "within_sine_triangle_limit": step["bridge_voltage_peak"] <= limit_spwm,
        },
        "bandwidth_sweep": sweep,
        "step_response_sweep": step_sweep(op, r_phase, step_fraction),
        "aipe_electrical": tool_comparison(op, r_phase, crossover_hz, kp, ki, own),
        "assumptions": [
            "Averaged plant: switching ripple neglected; valid well below the switching frequency.",
            "One sample and one update per switching period, one period of computation delay, zero-order hold.",
            "Cross-coupling and source voltage fed forward with exact parameters; d axis aligned with the source voltage (no PLL model).",
            "The series resistance per phase is an assumed value.",
        ],
        "limitations": [
            "No switching circuit in the loop, no voltage limit or anti-windup, no dead time, no DC-link dynamics.",
            "Margins and step response are model results; no loop gain was measured.",
        ],
    }
    if include_trace:
        result["step_response"]["trace"] = {"columns": ["t_s", "i_d_A", "i_q_A", "u_d_V", "u_q_V"], "rows": [list(r) for r in step["trace"]]}
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    core.add_operating_point_arguments(parser)
    parser.add_argument("--r-phase", type=float, default=0.02, help="assumed series resistance per phase in Ohm (default: %(default)s)")
    parser.add_argument("--crossover-hz", type=float, default=None, help="wanted crossover in Hz (default: switching frequency / 20)")
    parser.add_argument("--step-fraction", type=float, default=0.1, help="i_d reference step as a fraction of rated i_d (default: %(default)s)")
    parser.add_argument("--trace", action="store_true", help="include the simulated step response samples")
    args = parser.parse_args()
    return analyse(core.operating_point_from(args), args.r_phase, args.crossover_hz, args.step_fraction, args.trace)


if __name__ == "__main__":
    core.run_cli(main)
