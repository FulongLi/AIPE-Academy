"""Shared model of the three-phase two-level inverter used by the five inverter labs.

Purpose
-------
One small, standard-library model that the labs ``inverter_switching_states.py``,
``inverter_spwm.py``, ``inverter_zero_sequence.py``, ``inverter_currents.py`` and
``inverter_dq_current_loop.py`` share, so that every lesson of the module
"Three-phase inverter and modulation" computes with the same circuit, the same
symbols and the same sign conventions. It is a library: run one of the labs.

Circuit
-------
A stiff DC link ``V_dc`` feeds three half-bridge legs a, b, c. ``O`` is the
midpoint of the DC link, ``N`` its negative rail. Each leg output drives one
inductor ``L`` into a balanced three-phase sinusoidal voltage source (a grid or
a machine back-EMF) connected in star with star point ``n``. The star point is
not connected to the DC link.

Conventions (SI units throughout)
---------------------------------
* Switch state ``s_x`` is 1 when the high-side switch of leg x is on, 0 when the
  low-side switch is on. Ideal switches, no dead time.
* Pole voltage      ``v_xO = (2 s_x - 1) V_dc / 2``
* Line voltage      ``v_ab = v_aO - v_bO = (s_a - s_b) V_dc``
* Phase voltage     ``v_xn = V_dc (3 s_x - s_a - s_b - s_c) / 3``  (leg output to star point)
* Common-mode       ``v_nO = (v_aO + v_bO + v_cO) / 3``
* Source            ``e_a = E cos(w t)``, b lags a by 120 degrees, c by 240 degrees;
  ``E = sqrt(2) V_ll / sqrt(3)`` is the PEAK of the phase voltage.
* Phase current     ``i_a = I cos(w t - phi)``, positive out of the bridge; ``phi > 0`` is lagging.
* Modulation index  ``M = (peak of the fundamental phase voltage of the bridge) / (V_dc / 2)``.
  Sine-triangle PWM is linear up to ``M = 1``; with a zero-sequence signal added
  to the three references the linear range ends at ``M = 2 / sqrt(3)``.
* Space vector and Clarke transform are amplitude-invariant (factor 2/3): a
  balanced set of peak X gives a vector of length X.

Model
-----
``gate_windows`` finds the instants at which each reference crosses the common
triangular carrier (natural sampling). ``solve`` then integrates the inductor
volt-seconds exactly at every switching instant and takes the current as linear
between two instants. That neglects the curvature of the source voltage inside
one interval, which is well below 0.1 % of the peak current at 201 pulses.

Limits
------
Ideal switches, no dead time, no losses, stiff DC link, balanced source,
synchronous pulse number, steady state. A model result, not a measurement.
"""
from __future__ import annotations

import cmath
import math
from dataclasses import dataclass

PHASE_LAGS = (0.0, 2.0 * math.pi / 3.0, 4.0 * math.pi / 3.0)
PHASES = ("a", "b", "c")
SCHEMES = ("spwm", "thi", "svm")
LINEAR_LIMIT = {"spwm": 1.0, "thi": 2.0 / math.sqrt(3.0), "svm": 2.0 / math.sqrt(3.0)}
SCHEME_NAMES = {
    "spwm": "sine-triangle PWM",
    "thi": "sine-triangle PWM with one-sixth third-harmonic injection",
    "svm": "carrier-based space-vector modulation (min-max zero-sequence injection)",
}


def q(value: float, unit: str) -> dict:
    """A physical quantity as the labs print it."""
    return {"value": value, "unit": unit}


def positive(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a finite positive number, got {value!r}")
    return float(value)


def finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number, got {value!r}")
    return float(value)


# --------------------------------------------------------------------- switching states

def pole_voltages(state: tuple[int, int, int], v_dc: float) -> tuple[float, float, float]:
    """Leg outputs against the DC-link midpoint O."""
    return tuple((2 * s - 1) * v_dc / 2.0 for s in state)


def line_voltages(state: tuple[int, int, int], v_dc: float) -> tuple[float, float, float]:
    """v_ab, v_bc, v_ca."""
    a, b, c = state
    return ((a - b) * v_dc, (b - c) * v_dc, (c - a) * v_dc)


def phase_voltages(state: tuple[int, int, int], v_dc: float) -> tuple[float, float, float]:
    """Leg outputs against the star point n of a balanced load without neutral connection."""
    total = sum(state)
    return tuple(v_dc * (3 * s - total) / 3.0 for s in state)


def common_mode_voltage(state: tuple[int, int, int], v_dc: float) -> float:
    """Star point against the DC-link midpoint, v_nO."""
    return sum(pole_voltages(state, v_dc)) / 3.0


def clarke(a: float, b: float, c: float) -> tuple[float, float]:
    """Amplitude-invariant Clarke transform: (alpha, beta)."""
    return ((2.0 * a - b - c) / 3.0, (b - c) / math.sqrt(3.0))


def space_vector(state: tuple[int, int, int], v_dc: float) -> complex:
    """Voltage space vector of a switching state (amplitude-invariant)."""
    alpha, beta = clarke(*pole_voltages(state, v_dc))
    return complex(alpha, beta)


# --------------------------------------------------------------------- operating point

@dataclass(frozen=True)
class OperatingPoint:
    """One steady operating point.

    v_dc          DC-link voltage (V)
    v_ll_rms      line-to-line RMS voltage of the source (V)
    f_out         fundamental frequency (Hz)
    pulses        carrier periods per fundamental period (integer >= 9, multiple of 3 and odd
                  for three identical phases and half-wave symmetry)
    power         active power delivered to the source (W), positive
    power_factor  displacement factor of the phase current against the SOURCE phase voltage, (0, 1]
    l_phase       inductance per phase (H)
    leading       True if the current leads the source voltage; default lagging
    """

    v_dc: float = 800.0
    v_ll_rms: float = 400.0
    f_out: float = 50.0
    pulses: int = 201
    power: float = 10_000.0
    power_factor: float = 0.9
    l_phase: float = 2.5e-3
    leading: bool = False

    def __post_init__(self) -> None:
        for name in ("v_dc", "v_ll_rms", "f_out", "power", "l_phase"):
            object.__setattr__(self, name, positive(name, getattr(self, name)))
        if isinstance(self.pulses, bool) or not isinstance(self.pulses, int) or self.pulses < 9:
            raise ValueError(f"pulses must be an integer >= 9, got {self.pulses!r}")
        pf = finite("power_factor", self.power_factor)
        if not 0.0 < pf <= 1.0:
            raise ValueError(f"power_factor must lie within (0, 1], got {self.power_factor!r}")
        object.__setattr__(self, "power_factor", pf)

    @property
    def omega(self) -> float:
        return 2.0 * math.pi * self.f_out

    @property
    def period(self) -> float:
        return 1.0 / self.f_out

    @property
    def f_sw(self) -> float:
        return self.pulses * self.f_out

    @property
    def t_sw(self) -> float:
        return self.period / self.pulses

    @property
    def phi(self) -> float:
        """Angle by which the current lags the source phase voltage (rad)."""
        angle = math.acos(self.power_factor)
        return -angle if self.leading else angle

    @property
    def source_peak(self) -> float:
        """E: peak of the source phase voltage."""
        return math.sqrt(2.0) * self.v_ll_rms / math.sqrt(3.0)

    @property
    def current_peak(self) -> float:
        """I: peak of the fundamental phase current, from P = (3/2) E I cos(phi)."""
        return 2.0 * self.power / (3.0 * self.source_peak * self.power_factor)

    @property
    def bridge_phasor(self) -> complex:
        """Peak phasor of the fundamental bridge phase voltage: U = E + j w L I."""
        current = cmath.rect(self.current_peak, -self.phi)
        return self.source_peak + 1j * self.omega * self.l_phase * current

    @property
    def modulation_index(self) -> float:
        return abs(self.bridge_phasor) / (self.v_dc / 2.0)

    @property
    def bridge_angle(self) -> float:
        """Angle by which the bridge voltage leads the source voltage (rad)."""
        return cmath.phase(self.bridge_phasor)

    @property
    def bridge_displacement_factor(self) -> float:
        """cos of the angle between the bridge fundamental voltage and the current."""
        return math.cos(self.phi + self.bridge_angle)


def check_linear(op: OperatingPoint, scheme: str) -> None:
    if scheme not in SCHEMES:
        raise ValueError(f"scheme must be one of {', '.join(SCHEMES)}, got {scheme!r}")
    if op.modulation_index > LINEAR_LIMIT[scheme] + 1e-12:
        raise ValueError(
            f"modulation index {op.modulation_index:.4f} is outside the linear range of {SCHEME_NAMES[scheme]} "
            f"({LINEAR_LIMIT[scheme]:.4f}); raise v_dc, lower v_ll_rms, or choose a scheme with zero-sequence injection"
        )


# --------------------------------------------------------------------- modulator

def zero_sequence(m_index: float, theta: float, scheme: str) -> float:
    """Signal added to all three sinusoidal references, in units of V_dc / 2."""
    if scheme == "spwm":
        return 0.0
    if scheme == "thi":
        return -m_index * math.cos(3.0 * theta) / 6.0
    if scheme == "svm":
        refs = [m_index * math.cos(theta - lag) for lag in PHASE_LAGS]
        return -(max(refs) + min(refs)) / 2.0
    raise ValueError(f"scheme must be one of {', '.join(SCHEMES)}, got {scheme!r}")


def references(m_index: float, theta: float, scheme: str = "spwm") -> tuple[float, float, float]:
    """The three modulating signals at fundamental angle theta, in units of V_dc / 2."""
    zero = zero_sequence(m_index, theta, scheme)
    return tuple(m_index * math.cos(theta - lag) + zero for lag in PHASE_LAGS)


def carrier(x: float) -> float:
    """Triangular carrier in [-1, 1] against the fraction x of the carrier period: +1 at x = 0, -1 at x = 0.5."""
    x = x % 1.0
    return 1.0 - 4.0 * x if x < 0.5 else 4.0 * x - 3.0


def _crossing(func, lo: float, hi: float) -> float:
    """Root of func in [lo, hi] by bisection; func(lo) and func(hi) have opposite signs, or func(lo) is the root."""
    f_lo = func(lo)
    if f_lo == 0.0:  # the reference touches the carrier at its vertex (M = 1 exactly): the crossing is there
        return lo
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        f_mid = func(mid)
        if (f_mid > 0) == (f_lo > 0):
            lo, f_lo = mid, f_mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def gate_windows(m_index: float, theta0: float, pulses: int, phase: int, scheme: str = "spwm") -> list[tuple[float, float]]:
    """High-side on-windows of one leg as fractions of the fundamental period, one per carrier period.

    The high-side switch is on while the reference is above the carrier (natural sampling).
    theta0 is the fundamental angle at t = 0; the carrier starts a period at t = 0.
    """
    if abs(m_index) * (1.0 if scheme == "spwm" else math.sqrt(3.0) / 2.0) > 1.0 + 1e-9:
        raise ValueError("reference exceeds the carrier: outside the linear range")
    windows = []
    for k in range(pulses):
        def difference(x: float) -> float:
            theta = theta0 + 2.0 * math.pi * (k + x) / pulses
            return references(m_index, theta, scheme)[phase] - carrier(x)
        on = _crossing(difference, 0.0, 0.5)
        off = _crossing(difference, 0.5, 1.0)
        windows.append(((k + on) / pulses, (k + off) / pulses))
    return windows


def duty_cycle(reference: float) -> float:
    """Average high-side on-fraction over one carrier period for a constant reference in [-1, 1]."""
    return 0.5 * (1.0 + reference)


# --------------------------------------------------------------------- Fourier analysis

def pole_harmonic(windows: list[tuple[float, float]], v_dc: float, n: int) -> complex:
    """Complex peak phasor of harmonic n (n >= 1) of the pole voltage v_xO, exact from the switching instants.

    v(t) = Re{ phasor * exp(j n w t) }. Windows are fractions of the fundamental period.
    """
    if n < 1:
        raise ValueError("harmonic order must be >= 1")
    total = 0j
    for on, off in windows:
        total += (cmath.exp(-2j * math.pi * n * off) - cmath.exp(-2j * math.pi * n * on)) / (-2j * math.pi * n)
    return 2.0 * v_dc * total


def bessel_j(order: int, x: float) -> float:
    """Bessel function of the first kind J_order(x) by its power series (adequate for |x| < 20)."""
    order = abs(order)
    term = (x / 2.0) ** order / math.factorial(order)
    total = term
    for k in range(1, 80):
        term *= -(x / 2.0) ** 2 / (k * (k + order))
        total += term
        if abs(term) < 1e-17 * max(1.0, abs(total)):
            break
    return total


def spwm_sideband_peak(v_dc: float, m_index: float, carrier_multiple: int, sideband: int) -> float:
    """Peak of the pole-voltage harmonic at carrier_multiple * f_sw + sideband * f_out for naturally
    sampled sine-triangle PWM (the classical Bessel-function result)."""
    m, n = carrier_multiple, sideband
    return abs((2.0 * v_dc / (math.pi * m)) * bessel_j(n, m * math.pi * m_index / 2.0) * math.sin((m + n) * math.pi / 2.0))


# --------------------------------------------------------------------- piecewise-linear helpers

def pl_mean(points: list[tuple[float, float]], period: float) -> float:
    return sum((t1 - t0) * (y0 + y1) / 2.0 for (t0, y0), (t1, y1) in zip(points, points[1:])) / period


def pl_mean_square(points: list[tuple[float, float]], period: float) -> float:
    return sum((t1 - t0) * (y0 * y0 + y0 * y1 + y1 * y1) / 3.0 for (t0, y0), (t1, y1) in zip(points, points[1:])) / period


def _segments_mean_and_square(segments, period: float) -> tuple[float, float]:
    mean = sum((t1 - t0) * (y0 + y1) / 2.0 for t0, t1, y0, y1 in segments) / period
    square = sum((t1 - t0) * (y0 * y0 + y0 * y1 + y1 * y1) / 3.0 for t0, t1, y0, y1 in segments) / period
    return mean, square


# --------------------------------------------------------------------- switched solution

@dataclass(frozen=True)
class Solution:
    op: OperatingPoint
    scheme: str
    times: tuple[float, ...]                      # switching instants incl. 0 and the period (s)
    states: tuple[tuple[int, int, int], ...]      # switch state in the interval starting at times[k]
    currents: tuple[tuple[float, float, float], ...]  # phase currents at times[k] (A)

    def phase_current(self, phase: int) -> list[tuple[float, float]]:
        return [(t, i[phase]) for t, i in zip(self.times, self.currents)]


def solve(op: OperatingPoint, scheme: str = "spwm") -> Solution:
    """Periodic steady state of the switched ideal circuit for one fundamental period."""
    check_linear(op, scheme)
    period, m_index, theta0 = op.period, op.modulation_index, op.bridge_angle
    windows = [gate_windows(m_index, theta0, op.pulses, phase, scheme) for phase in range(3)]
    events = sorted({0.0, 1.0} | {edge for leg in windows for window in leg for edge in window})
    times = [x * period for x in events]

    def state_at(x: float) -> tuple[int, int, int]:
        k = min(int(x * op.pulses), op.pulses - 1)
        return tuple(1 if windows[phase][k][0] <= x < windows[phase][k][1] else 0 for phase in range(3))

    states = [state_at(0.5 * (x0 + x1)) for x0, x1 in zip(events, events[1:])]
    e_peak, omega, inductance = op.source_peak, op.omega, op.l_phase
    currents = [[0.0, 0.0, 0.0]]
    for (t0, t1), state in zip(zip(times, times[1:]), states):
        voltages = phase_voltages(state, op.v_dc)
        step = []
        for phase in range(3):
            source_integral = e_peak / omega * (math.sin(omega * t1 - PHASE_LAGS[phase]) - math.sin(omega * t0 - PHASE_LAGS[phase]))
            step.append(currents[-1][phase] + (voltages[phase] * (t1 - t0) - source_integral) / inductance)
        currents.append(step)
    # No DC path and no DC source: each phase current has zero mean. That fixes the integration constant.
    for phase in range(3):
        mean = pl_mean([(t, i[phase]) for t, i in zip(times, currents)], period)
        for row in currents:
            row[phase] -= mean
    return Solution(op, scheme, tuple(times), tuple(states), tuple(tuple(row) for row in currents))


def _split_at_zero(t0: float, t1: float, y0: float, y1: float):
    """Split a linear segment where it changes sign."""
    if y0 * y1 < 0.0:
        tz = t0 + (t1 - t0) * y0 / (y0 - y1)
        return [(t0, tz, y0, 0.0), (tz, t1, 0.0, y1)]
    return [(t0, t1, y0, y1)]


def position_currents(solution: Solution, phase: int = 0, high_side: bool = True) -> dict[str, float]:
    """Average and RMS current of one switch position, split into forward (the switch conducts from the
    DC rail towards its natural direction) and reverse (the anti-parallel diode conducts)."""
    period = solution.op.period
    forward, reverse = [], []
    for k, state in enumerate(solution.states):
        if state[phase] != (1 if high_side else 0):
            continue
        sign = 1.0 if high_side else -1.0
        y0, y1 = sign * solution.currents[k][phase], sign * solution.currents[k + 1][phase]
        for t0, t1, a, b in _split_at_zero(solution.times[k], solution.times[k + 1], y0, y1):
            (forward if a + b > 0.0 else reverse).append((t0, t1, abs(a), abs(b)))
    f_mean, f_square = _segments_mean_and_square(forward, period)
    r_mean, r_square = _segments_mean_and_square(reverse, period)
    return {
        "forward_avg": f_mean, "forward_rms": math.sqrt(f_square),
        "reverse_avg": r_mean, "reverse_rms": math.sqrt(r_square),
        "position_avg": f_mean - r_mean, "position_rms": math.sqrt(f_square + r_square),
    }


def dc_link(solution: Solution) -> dict[str, float]:
    """Bridge input current i_dc = s_a i_a + s_b i_b + s_c i_c: average, RMS and the RMS of its alternating
    part, which a stiff DC link leaves to the capacitor."""
    period = solution.op.period
    segments = []
    for k, state in enumerate(solution.states):
        y0 = sum(s * i for s, i in zip(state, solution.currents[k]))
        y1 = sum(s * i for s, i in zip(state, solution.currents[k + 1]))
        segments.append((solution.times[k], solution.times[k + 1], y0, y1))
    mean, square = _segments_mean_and_square(segments, period)
    return {"avg": mean, "rms": math.sqrt(square), "capacitor_rms": math.sqrt(max(square - mean * mean, 0.0)),
            "peak": max(max(abs(y0), abs(y1)) for _, _, y0, y1 in segments)}


def dc_link_trace(solution: Solution) -> list[tuple[float, float]]:
    """i_dc as (time, value) pairs with both sides of every step, for plotting."""
    trace = []
    for k, state in enumerate(solution.states):
        trace.append((solution.times[k], sum(s * i for s, i in zip(state, solution.currents[k]))))
        trace.append((solution.times[k + 1], sum(s * i for s, i in zip(state, solution.currents[k + 1]))))
    return trace


def phase_current_metrics(solution: Solution, phase: int = 0) -> dict[str, float]:
    """RMS, peak and ripple of one phase current. The ripple is the current minus its fundamental,
    taken at the switching instants, where the model is exact."""
    op = solution.op
    points = solution.phase_current(phase)
    lag = PHASE_LAGS[phase]
    ripple = [(t, i - op.current_peak * math.cos(op.omega * t - lag - op.phi)) for t, i in points]
    return {
        "rms": math.sqrt(pl_mean_square(points, op.period)), "peak": max(abs(i) for _, i in points),
        "mean": pl_mean(points, op.period), "fundamental_rms": op.current_peak / math.sqrt(2.0),
        "ripple_rms": math.sqrt(pl_mean_square(ripple, op.period)), "ripple_peak": max(abs(y) for _, y in ripple),
    }


# --------------------------------------------------------------------- closed forms

def closed_form_currents(current_peak: float, m_index: float, cos_phi_bridge: float) -> dict[str, float]:
    """Classical results for a sinusoidal current and a continuous duty cycle (switching ripple neglected).

    cos_phi_bridge is the displacement factor between the BRIDGE fundamental voltage and the current.
    Valid for sine-triangle PWM and for the two zero-sequence schemes of this module.
    """
    i, mc = current_peak, m_index * cos_phi_bridge
    forward_avg = i * (1.0 / (2.0 * math.pi) + mc / 8.0)
    reverse_avg = i * (1.0 / (2.0 * math.pi) - mc / 8.0)
    forward_rms = i * math.sqrt(1.0 / 8.0 + mc / (3.0 * math.pi))
    reverse_rms = i * math.sqrt(max(1.0 / 8.0 - mc / (3.0 * math.pi), 0.0))
    phase_rms = i / math.sqrt(2.0)
    capacitor_rms = phase_rms * math.sqrt(2.0 * m_index * (
        math.sqrt(3.0) / (4.0 * math.pi) + cos_phi_bridge ** 2 * (math.sqrt(3.0) / math.pi - 9.0 * m_index / 16.0)))
    return {
        "forward_avg": forward_avg, "forward_rms": forward_rms, "reverse_avg": reverse_avg, "reverse_rms": reverse_rms,
        "position_rms": i / 2.0, "dc_link_avg": 0.75 * i * mc, "capacitor_rms": capacitor_rms, "phase_rms": phase_rms,
    }


# --------------------------------------------------------------------- optional AIPE tool

def aipe_operating_point(op: OperatingPoint):
    """The same operating point for aipe_electrical (AIPE-Electrical-Design), or None with the reason.

    Returns (module, tool_operating_point, None) or (None, None, reason).
    """
    try:
        from aipe_electrical.topologies.three_phase_inverter import spwm as tool
    except Exception as error:  # not installed, or an incompatible version
        return None, None, (
            "aipe_electrical is not installed "
            f"({type(error).__name__}); install it with: python -m pip install "
            "\"aipe-electrical[sim,core] @ git+https://github.com/AIPE-Labs/AIPE-Electrical-Design@v0.6.0\""
        )
    try:
        tool_op = tool.SpwmOperatingPoint.from_power_factor(
            v_dc=op.v_dc, v_ll_rms=op.v_ll_rms, f_out=op.f_out, pulses=op.pulses, power=op.power,
            power_factor=op.power_factor, l_phase=op.l_phase, leading=op.leading)
    except ValueError as error:
        return None, None, f"aipe_electrical refused the operating point: {error}"
    return tool, tool_op, None


def relative_difference(value: float, reference: float) -> float:
    return (value - reference) / reference if reference else float(value != reference)


# --------------------------------------------------------------------- command-line helpers

def add_operating_point_arguments(parser) -> None:
    defaults = OperatingPoint()
    parser.add_argument("--v-dc", type=float, default=defaults.v_dc, help="DC-link voltage in V (default: %(default)s)")
    parser.add_argument("--v-ll-rms", type=float, default=defaults.v_ll_rms, help="source line-to-line RMS voltage in V (default: %(default)s)")
    parser.add_argument("--f-out", type=float, default=defaults.f_out, help="fundamental frequency in Hz (default: %(default)s)")
    parser.add_argument("--pulses", type=int, default=defaults.pulses, help="carrier periods per fundamental period (default: %(default)s)")
    parser.add_argument("--power", type=float, default=defaults.power, help="active power delivered to the source in W (default: %(default)s)")
    parser.add_argument("--power-factor", type=float, default=defaults.power_factor, help="displacement factor at the source, lagging (default: %(default)s)")
    parser.add_argument("--l-phase", type=float, default=defaults.l_phase, help="inductance per phase in H (default: %(default)s)")
    parser.add_argument("--leading", action="store_true", help="the current leads the source voltage")


def operating_point_from(args) -> OperatingPoint:
    return OperatingPoint(v_dc=args.v_dc, v_ll_rms=args.v_ll_rms, f_out=args.f_out, pulses=args.pulses, power=args.power,
                          power_factor=args.power_factor, l_phase=args.l_phase, leading=args.leading)


def operating_point_inputs(op: OperatingPoint) -> dict:
    return {
        "dc_link_voltage": q(op.v_dc, "V"), "source_line_to_line_voltage_rms": q(op.v_ll_rms, "V"),
        "output_frequency": q(op.f_out, "Hz"), "pulses_per_fundamental_period": op.pulses,
        "switching_frequency": q(op.f_sw, "Hz"), "power": q(op.power, "W"),
        "power_factor_at_source": q(op.power_factor, "1"), "current": "leading" if op.leading else "lagging",
        "phase_inductance": q(op.l_phase, "H"),
    }


def run_cli(main_function) -> None:
    """Print the lab result as JSON; on invalid input print 'error: ...' to stderr and exit with code 2."""
    import json
    import sys
    try:
        result = main_function()
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(2)
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False, allow_nan=False)
    sys.stdout.write("\n")


COMMON_ASSUMPTIONS = [
    "Ideal switches, no dead time, no conduction or switching loss.",
    "Stiff DC link: the DC-link voltage is constant.",
    "Balanced star-connected load or source without a neutral connection.",
]
