"""Figures of the lesson "Transfer functions and Bode plots" (curriculum/foundations/signals/transfer-functions-and-bode-plots.md), drawn from the numbers its lab computes.

Two figures can be stepped through on the AIPE website: s1-corner (the resistance of the RC low-pass) and s1-damping
(the load of the LC filter).
Original drawings: nothing here is traced or redrawn from a book, paper or website.
"""
from __future__ import annotations

import functools
import math

import transfer_functions as tf_lab
from figure_tools import DEGREE, MINUS, MU, OMEGA, BlockDiagram, Figure, Plot, T, both, narrow, size, sym, unit, units, v  # noqa: F401

OUT = "assets/foundations/signals-and-feedback"
PREFIX = "s1-"
PER_SECOND = "s\u207b\u00b9"


@functools.lru_cache(maxsize=None)
def tf() -> dict:
    return tf_lab.analyse()


def m(value: float, digits: int = 0) -> str:
    """A number with a real minus sign."""
    return f"{value:.{digits}f}".replace("-", MINUS)


def hz(f: float, last: bool = False) -> str:
    """A tick label of a logarithmic frequency axis; only the last carries the unit."""
    if f >= 1e6:
        return f"{f / 1e6:g} MHz" if last else f"{f / 1e6:g} M"
    if f >= 1e3:
        return f"{f / 1e3:g} kHz" if last else f"{f / 1e3:g} k"
    return f"{f:g} Hz" if last else f"{f:g}"


def decades(plot: Plot, low: int, high: int) -> None:
    """Vertical hairlines and tick labels at the decades of a logarithmic frequency axis (the axis holds log10 f)."""
    for k in range(low, high + 1):
        plot.fig.line(plot.px(k), plot.y, plot.px(k), plot.y + plot.h, "grid thin")


def decade_ticks(plot: Plot, low: int, high: int) -> None:
    plot.xticks(list(range(low, high + 1)), [hz(10.0 ** k, k == high) for k in range(low, high + 1)])



def fig_sine() -> Figure:
    one = tf()["one_pole"]
    rows = one["sine_at_the_corner"]
    period, delay = 1e3 * v(one["period_at_the_corner"]), 1e3 * v(one["delay_at_the_corner"])
    corner, gain, lag = v(one["corner_frequency"]), v(one["at_the_corner"]["gain"]), -v(one["at_the_corner"]["phase"])
    r, c = v(tf()["inputs"]["resistance"]), 1e6 * v(tf()["inputs"]["capacitance"])
    fig = Figure(214, T("A sine goes in, a sine of the same frequency comes out: smaller and later",
                        "输入一个正弦，输出还是同频率的正弦：幅值变小，时间滞后"),
                 T(f"Input and output voltage of an RC low-pass of {r:.1f} {OMEGA} and {c:.0f} {MU}F at its corner frequency, in volts",
                   f"{r:.1f} {OMEGA} 和 {c:.0f} {MU}F 组成的 RC 低通在转折频率下的输入、输出电压（伏）"),
                 T(f"Two sine curves over two periods of {period:.2f} milliseconds. The input has a peak of 1 volt. The output has the "
                   f"same frequency, {corner:.0f} hertz, a peak of {gain:.2f} volts and reaches each peak {delay:.2f} milliseconds after "
                   f"the input, which is {lag:.0f} degrees of the period.",
                   f"两个周期（每个 {period:.2f} 毫秒）内的两条正弦曲线。输入的峰值为 1 伏；输出的频率相同，为 {corner:.0f} 赫，"
                   f"峰值 {gain:.2f} 伏，每个峰值都比输入晚 {delay:.2f} 毫秒，相当于周期的 {lag:.0f} 度。"))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, 2 * period), (-1.25, 1.45))
    plot.grid([-1.0, 0.0, 1.0], [f"{MINUS}1", "0", unit("1", "V")])
    two = [(1e3 * v(row["time"]) + k * period, v(row["input"]), v(row["output"])) for k in (0, 1) for row in rows]
    two.append((2 * period, two[0][1], two[0][2]))
    plot.curve([(t, a) for t, a, _ in two], "s1 thick")
    plot.curve([(t, b) for t, _, b in two], "s2 thick")
    first, second = period / 4, period / 4 + delay
    level = 1.22
    fig.line(plot.px(first), plot.py(1.0), plot.px(first), plot.py(level), "sec dot")
    fig.line(plot.px(second), plot.py(gain), plot.px(second), plot.py(level), "sec dot")
    fig.line(plot.px(first), plot.py(level), plot.px(second), plot.py(level), "ink")
    plot.marker(first, 1.0, "s1f")
    plot.marker(second, gain, "s2f")
    plot.label(second, level, f"{delay:.2f} ms", "start", dx=units(6), dy=size("small") * 0.35)
    plot.xticks([0, 2, 4, 6], ["0", "2", "4", "6 ms"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"input: 1 V at {corner:.0f} Hz", f"输入：1 V，{corner:.0f} Hz")),
                ("line", "s2", T(f"output: {gain:.2f} V, {lag:.0f}{DEGREE} later", f"输出：{gain:.2f} V，滞后 {lag:.0f}{DEGREE}"))])
    return fig


def fig_pole() -> Figure:
    rows = {round(v(row["resistance"]), 3): row for row in tf()["against_resistance"]}
    slow, fast = rows[4.8], rows[1.2]
    c = v(tf()["inputs"]["capacitance"])
    fig = Figure(236, T("The pole is the decay rate of the transient: the farther left, the faster it dies",
                        "极点就是暂态的衰减速率：越靠左，衰减越快"),
                 T(f"Left: the poles of two RC circuits on the s-plane, in {PER_SECOND}. Right: the part of their step response that has not yet settled",
                   f"左：两个 RC 电路的极点在 s 平面上的位置（{PER_SECOND}）。右：它们的阶跃响应中尚未到位的部分"),
                 T(f"Two panels. Left, a plane with a horizontal real axis and a vertical imaginary axis; two crosses on the negative "
                   f"real axis mark the poles at minus {-v(slow['pole']):.0f} and minus {-v(fast['pole']):.0f} per second. Right, two "
                   f"exponential curves that fall from 1 towards zero: the one that belongs to the pole farther left falls {v(fast['pole']) / v(slow['pole']):.0f} times as fast.",
                   f"两幅小图。左图是一个平面，横轴为实轴，纵轴为虚轴；负实轴上的两个叉号标出位于 {MINUS}{-v(slow['pole']):.0f} 和 "
                   f"{MINUS}{-v(fast['pole']):.0f} 每秒的极点。右图是两条从 1 向零下降的指数曲线：极点更靠左的那条，下降速度是另一条的 {v(fast['pole']) / v(slow['pole']):.0f} 倍。"))
    x0, x1, axis_y, zero_x = 24.0, 196.0, 90.0, 172.0
    fig.line(x0, axis_y, x1, axis_y, "zero thin")
    fig.line(zero_x, 30.0, zero_x, 150.0, "zero thin")
    s = size("small")
    fig.text(x0, 30.0 + s * 0.8, T("s-plane", "s 平面"), "s secf")
    fig.text(zero_x + units(5), 30.0 + s * 0.8, T("imaginary", "虚轴") if not narrow() else T("imag.", "虚轴"), "s secf")
    fig.text(x0, axis_y + s * 1.9, T("real axis", "实轴"), "s secf")
    fig.text(zero_x + units(5), axis_y + s * 1.25, "0", "s secf num")
    span = 148.0 / 10000.0  # canvas units per 1/s
    for row, cls, above in ((slow, "s1", False), (fast, "s2", True)):
        x = zero_x + v(row["pole"]) * span
        arm = units(5.5)
        fig.line(x - arm, axis_y - arm, x + arm, axis_y + arm, cls + " thick")
        fig.line(x - arm, axis_y + arm, x + arm, axis_y - arm, cls + " thick")
        label = unit(m(v(row["pole"])), PER_SECOND)
        fig.text(x, axis_y - s * 1.2 if above else axis_y + s * 1.9, label, "s num", "middle")
    plot = Plot(fig, 252, 22, 168, 136, (0.0, 2.4), (0.0, 1.08))
    plot.grid([0.5, 1.0], ["0.5", "1"])
    for row, cls in ((slow, "s1 thick"), (fast, "s2 thick")):
        tau = 1e3 * v(row["time_constant"])
        plot.curve([(2.4 * k / 120, math.exp(-2.4 * k / 120 / tau)) for k in range(121)], cls)
        plot.marker(tau, math.exp(-1.0), cls.split()[0] + "f")
    plot.xaxis()
    plot.xticks([0, 1, 2], ["0", "1", "2 ms"])
    fig.cursor = size("small") * 0.8
    entries = []
    for row, cls in ((slow, "s1"), (fast, "s2")):
        r, tau = v(row["resistance"]), 1e3 * v(row["time_constant"])
        entries.append(("line", cls, T(f"{r:.1f} {OMEGA} and {1e6 * c:.0f} {MU}F: pole at {m(v(row['pole']))} {PER_SECOND}, time constant {tau:.2f} ms",
                                       f"{r:.1f} {OMEGA} 和 {1e6 * c:.0f} {MU}F：极点 {m(v(row['pole']))} {PER_SECOND}，时间常数 {tau:.2f} ms")))
    fig.legend(entries)
    fig.note(T(f"The dots mark one time constant: {100 * math.exp(-1.0):.0f} % of the way is left.", f"圆点标出一个时间常数处：还剩全程的 {100 * math.exp(-1.0):.0f} %。"))
    return fig


def fig_decibels() -> Figure:
    one = tf()["one_pole"]
    r, c = v(tf()["inputs"]["resistance"]), v(tf()["inputs"]["capacitance"])
    corner = v(one["corner_frequency"])
    top = 100.0 * corner
    fig = Figure(214, T("On logarithmic axes the same curve becomes two straight lines", "换成对数坐标，同一条曲线变成两段直线"),
                 T("Gain of the RC low-pass against frequency. Left: as a ratio, on linear axes. Right: in decibels, on a logarithmic frequency axis",
                   "RC 低通的增益随频率的变化。左：线性坐标，增益用比值表示。右：频率用对数坐标，增益用分贝表示"),
                 T(f"Two panels show the same gain from zero to {top / 1e3:.0f} kilohertz. Left, on linear axes, the curve drops at once and "
                   f"then lies flat near zero: almost nothing can be read. Right, in decibels over a logarithmic frequency axis, it is flat "
                   f"up to the corner frequency of {corner:.0f} hertz and then falls in a straight line, 20 decibels for every tenfold frequency.",
                   f"两幅小图画的是同一个增益，频率从零到 {top / 1e3:.0f} 千赫。左图用线性坐标，曲线一开始就掉下来，然后贴着零：几乎读不出什么。"
                   f"右图用分贝和对数频率坐标：在转折频率 {corner:.0f} 赫以下是平的，之后沿直线下降，频率每增大到十倍下降 20 分贝。"))
    s = size("small")
    left = Plot(fig, 40, 26, 158, 130, (0.0, top), (0.0, 1.08))
    left.grid([0.5, 1.0], ["0.5", "1"])
    left.curve([(top * k / 400, abs(tf_lab.h_rc(top * k / 400, r, c))) for k in range(401)], "s1 thick")
    left.xaxis()
    fig.text(left.x, left.y + left.h + s * 1.25, "0", "s secf num", "middle")
    fig.text(left.x + left.w, left.y + left.h + s * 1.25, f"{top / 1e3:.0f} kHz", "s secf num", "end")
    fig.text(left.x, 26 - s * 0.9, T("as a ratio", "用比值表示"), "s")
    lo, hi = math.log10(corner / 100.0), math.log10(top)
    right = Plot(fig, 262, 26, 158, 130, (lo, hi), (-45.0, 5.0))
    right.grid([0.0, -20.0, -40.0], ["0", f"{MINUS}20", unit(f"{MINUS}40", "dB")], zero=False)
    right.curve([(x, tf_lab.gain_db(tf_lab.h_rc(10.0 ** x, r, c))) for x in (lo + (hi - lo) * k / 200 for k in range(201))], "s1 thick")
    right.marker(math.log10(corner), v(one["at_the_corner"]["gain_db"]), "s1f")
    right.xaxis()
    if not narrow():
        right.xticks([lo, math.log10(corner), hi], [f"{corner / 100:.1f} Hz", f"{corner:.0f} Hz", f"{top / 1e3:.0f} kHz"])
    else:  # no room for three labels with their units: the corner is named by the note below
        fig.text(right.x, right.y + right.h + s * 1.25, f"{corner / 100:.1f} Hz", "s secf num")
        fig.text(right.x + right.w, right.y + right.h + s * 1.25, f"{top / 1e3:.0f} kHz", "s secf num", "end")
    fig.text(right.x, 26 - s * 0.9, T("in decibels", "用分贝表示"), "s")
    fig.note(T(f"The dot is the corner frequency, {corner:.0f} Hz, where the gain is {m(v(one['at_the_corner']['gain_db']), 1)} dB.",
               f"圆点是转折频率 {corner:.0f} Hz，该处增益为 {m(v(one['at_the_corner']['gain_db']), 1)} dB。"))
    return fig


def corner_row(resistance: float) -> dict:
    return {round(v(row["resistance"]), 3): row for row in tf()["against_resistance"]}[round(resistance, 3)]


def fig_corner(resistance: float = 4.8) -> Figure:
    row, c = corner_row(resistance), v(tf()["inputs"]["capacitance"])
    corner, tau = v(row["corner_frequency"]), 1e3 * v(row["time_constant"])
    errors = tf()["one_pole"]["largest_error_of_the_asymptotes"]
    s = size("small")
    y1 = s * 1.7
    y2 = y1 + 100 + s * 1.2
    fig = Figure(y2 + 78 + s * 2.0, T("One pole: flat, then 20 dB down per decade; the phase turns from 0° to −90°",
                                      "一个极点：先平，到转折点，然后每十倍频程下降 20 dB；相位从 0° 变到 −90°"),
                 T(f"Gain in decibels and phase in degrees of the RC low-pass with {1e6 * c:.0f} {MU}F, against frequency",
                   f"电容为 {1e6 * c:.0f} {MU}F 的 RC 低通的增益和相位随频率的变化，单位分别为分贝和度"),
                 T(f"Two plots over a logarithmic frequency axis from 10 hertz to 100 kilohertz. Above, the gain: flat at 0 decibels, "
                   f"then falling by 20 decibels per decade; dashed straight lines meet at the corner frequency, where the exact curve "
                   f"is {v(errors['magnitude']):.1f} decibels below them. Below, the phase: from 0 to minus 90 degrees, minus 45 degrees at the corner.",
                   f"两幅图共用对数频率轴，从 10 赫到 100 千赫。上图是增益：先平在 0 分贝，然后每十倍频程下降 20 分贝；两条虚线在转折频率相交，"
                   f"精确曲线在该处比虚线低 {v(errors['magnitude']):.1f} 分贝。下图是相位：从 0 度变到 −90 度，转折频率处为 −45 度。"), fixed=True)
    grid = tf_lab.log_grid(10.0, 1e5, 40)
    top = Plot(fig, 40, y1, 380, 100, (1.0, 5.0), (-60.0, 10.0))
    decades(top, 1, 5)
    top.grid([0.0, -20.0, -40.0, -60.0], ["0", f"{MINUS}20", f"{MINUS}40", unit(f"{MINUS}60", "dB")], zero=False)
    top.curve([(math.log10(f), max(tf_lab.asymptote_db(f, corner), -60.0)) for f in [10.0, corner, min(1e5, corner * 1000.0)]], "sec dash")
    top.curve([(math.log10(f), tf_lab.gain_db(tf_lab.h_rc(f, resistance, c))) for f in grid], "s1 thick")
    low = Plot(fig, 40, y2, 380, 78, (1.0, 5.0), (-100.0, 10.0))
    decades(low, 1, 5)
    low.grid([0.0, -45.0, -90.0], ["0" + DEGREE, f"{MINUS}45" + DEGREE, f"{MINUS}90" + DEGREE], zero=False)
    low.curve([(math.log10(f), tf_lab.asymptote_phase(f, corner)) for f in [10.0, corner / 10.0, corner * 10.0, 1e5] if 10.0 <= f <= 1e5], "sec dash")
    low.curve([(math.log10(f), tf_lab.phase_rc(f, resistance, c)) for f in grid], "s1 thick")
    fig.line(top.px(math.log10(corner)), top.y, top.px(math.log10(corner)), low.y + low.h, "sec dot")
    top.marker(math.log10(corner), tf_lab.gain_db(tf_lab.h_rc(corner, resistance, c)), "s1f")
    low.marker(math.log10(corner), tf_lab.phase_rc(corner, resistance, c), "s1f")
    decade_ticks(low, 1, 5)
    fig.text(6.0, s * 1.0, T(f"{resistance:.1f} {OMEGA}: time constant {tau:.2f} ms, corner {corner:.0f} Hz",
                             f"{resistance:.1f} {OMEGA}：时间常数 {tau:.2f} ms，转折频率 {corner:.0f} Hz"), "s")
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("exact curve", "精确曲线")), ("dash", "sec", T("straight-line asymptotes", "直线渐近线"))])
    return fig


def corner_step(resistance: float) -> dict:
    row = corner_row(resistance)
    corner, tau = v(row["corner_frequency"]), 1e3 * v(row["time_constant"])
    return {
        "number": resistance,
        "value": both(lambda: f"{resistance:.1f} {OMEGA}"),
        "alt": both(lambda: T(f"With {resistance:.1f} ohms the time constant is {tau:.2f} milliseconds and the corner stands at {corner:.0f} hertz: "
                              f"the gain is flat below it and falls by 20 decibels per decade above it; the phase is minus 45 degrees there.",
                              f"电阻为 {resistance:.1f} {OMEGA} 时，时间常数为 {tau:.2f} ms，转折频率在 {corner:.0f} Hz：低于它增益是平的，"
                              f"高于它每十倍频程下降 20 dB；该处相位为 −45{DEGREE}。")),
        "readouts": [
            {"label": both(lambda: T("Time constant", "时间常数")), "value": both(lambda: f"{tau:.2f} ms")},
            {"label": both(lambda: T("Corner frequency", "转折频率")), "value": both(lambda: f"{corner:.0f} Hz")},
        ],
    }


def load_row(load: float) -> dict:
    return {round(v(row["load"]), 3): row for row in tf()["against_load"]}[round(load, 3)]


def fig_damping(load: float = 4.8) -> Figure:
    row, l, c = load_row(load), v(tf()["inputs"]["inductance"]), v(tf()["inputs"]["capacitance"])
    q, at_f0 = v(row["quality_factor"]), v(row["gain_at_the_resonant_frequency_db"])
    f0 = v(tf()["two_poles"]["resonant_frequency"])
    s = size("small")
    y1 = s * 1.7
    y2 = y1 + 110 + s * 1.2
    fig = Figure(y2 + 72 + s * 2.0, T("Two poles: at the resonant frequency the gain is the quality factor, then it falls by 40 dB per decade",
                                      "两个极点：谐振频率处的增益等于品质因数，之后每十倍频程下降 40 dB"),
                 T(f"Gain in decibels and phase in degrees of the filter of {1e6 * l:.0f} {MU}H and {1e6 * c:.0f} {MU}F with its load, against frequency",
                   f"{1e6 * l:.0f} {MU}H 和 {1e6 * c:.0f} {MU}F 组成的滤波器带负载时的增益和相位随频率的变化，单位分别为分贝和度"),
                 T(f"Two plots over a logarithmic frequency axis from 100 hertz to 100 kilohertz. Above, the gain: flat at 0 decibels, a "
                   f"peak near the resonant frequency of {f0 / 1e3:.2f} kilohertz, where a dot marks the gain at that frequency, then a "
                   f"straight fall of 40 decibels per decade along a dashed line. Below, the phase: it turns from 0 to minus 180 degrees around the resonant frequency, the more abruptly the higher the peak.",
                   f"两幅图共用对数频率轴，从 100 赫到 100 千赫。上图是增益：先平在 0 分贝，在谐振频率 {f0 / 1e3:.2f} 千赫附近出现尖峰，圆点标出该频率处的增益，"
                   f"然后沿虚线每十倍频程下降 40 分贝。下图是相位：在谐振频率附近从 0 度转到 −180 度，尖峰越高转得越急。"), fixed=True)
    grid = sorted(set(tf_lab.log_grid(100.0, 1e5, 60)) | set(tf_lab.log_grid(f0 / 1.5, f0 * 1.5, 400)) | {f0})
    top = Plot(fig, 40, y1, 380, 110, (2.0, 5.0), (-80.0, 30.0))
    decades(top, 2, 5)
    top.grid([20.0, 0.0, -20.0, -40.0, -60.0, -80.0], ["20" if not narrow() else "", "0", "", f"{MINUS}40", "", unit(f"{MINUS}80", "dB")], zero=False)
    top.curve([(2.0, 0.0), (math.log10(f0), 0.0), (5.0, -40.0 * math.log10(1e5 / f0))], "sec dash")
    top.curve([(math.log10(f), tf_lab.gain_db(tf_lab.h_lc(f, l, c, load))) for f in grid], "s1 thick")
    low = Plot(fig, 40, y2, 380, 72, (2.0, 5.0), (-195.0, 15.0))
    decades(low, 2, 5)
    low.grid([0.0, -90.0, -180.0], ["0" + DEGREE, f"{MINUS}90" + DEGREE, f"{MINUS}180" + DEGREE], zero=False)
    low.curve([(math.log10(f), tf_lab.phase_lc(f, l, c, load)) for f in grid], "s1 thick")
    fig.line(top.px(math.log10(f0)), top.y, top.px(math.log10(f0)), low.y + low.h, "sec dot")
    top.marker(math.log10(f0), at_f0, "s1f")
    low.marker(math.log10(f0), -90.0, "s1f")
    decade_ticks(low, 2, 5)
    fig.text(6.0, s * 1.0, T(f"{load:.1f} {OMEGA}: Q = {q:.2f}, gain at resonance {m(at_f0, 1)} dB" if narrow() else
                             f"load {load:.1f} {OMEGA}: quality factor {q:.2f}, gain at resonance {m(at_f0, 1)} dB",
                             f"{load:.1f} {OMEGA}：品质因数 {q:.2f}，谐振处增益 {m(at_f0, 1)} dB" if narrow() else
                             f"负载 {load:.1f} {OMEGA}：品质因数 {q:.2f}，谐振频率处增益 {m(at_f0, 1)} dB"), "s")
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("exact curve", "精确曲线")), ("dash", "sec", T(f"asymptotes: 0 dB, then {MINUS}40 dB per decade", f"渐近线：0 dB，之后每十倍频程 {MINUS}40 dB"))])
    return fig


def damping_step(load: float) -> dict:
    row = load_row(load)
    q, at_f0 = v(row["quality_factor"]), v(row["gain_at_the_resonant_frequency_db"])
    return {
        "number": load,
        "value": both(lambda: f"{load:.1f} {OMEGA}"),
        "alt": both(lambda: (T(f"With a load of {load:.1f} ohms the quality factor is {q:.2f}: at the resonant frequency the gain is {m(at_f0, 1)} decibels, "
                               f"close to the top of a peak, before it falls by 40 decibels per decade.",
                               f"负载为 {load:.1f} {OMEGA} 时，品质因数为 {q:.2f}：谐振频率处的增益为 {m(at_f0, 1)} dB，接近尖峰的顶点，之后每十倍频程下降 40 dB。")
                             if v(row["peak_frequency"]) > 0.0 else
                             T(f"With a load of {load:.1f} ohms the quality factor is {q:.2f}: the filter is so heavily damped that the gain has "
                               f"no peak and never rises above 0 decibels; at the resonant frequency it is {m(at_f0, 1)} decibels.",
                               f"负载为 {load:.1f} {OMEGA} 时，品质因数为 {q:.2f}：滤波器阻尼很大，增益没有尖峰，始终不超过 0 dB；谐振频率处为 {m(at_f0, 1)} dB。"))),
        "readouts": [
            {"label": both(lambda: T("Quality factor", "品质因数")), "value": both(lambda: f"{q:.2f}")},
            {"label": both(lambda: T("Gain at resonance", "谐振频率处增益")), "value": both(lambda: f"{m(at_f0, 1)} dB")},
        ],
    }


def fig_zero() -> Figure:
    d = tf()
    l, c, r, esr = (v(d["inputs"][k]) for k in ("inductance", "capacitance", "resistance", "esr"))
    f_zero = v(d["zero"]["frequency"])
    slope, back = v(d["zero"]["slope_far_above_the_zero"]), v(d["zero"]["phase_far_above_the_zero"])
    fig = Figure(262, T(f"A zero undoes a pole: above {f_zero / 1e3:.1f} kHz the slope is back to {m(slope)} dB per decade and the phase returns to {m(back)}{DEGREE}",
                        f"零点抵消一个极点：高于 {f_zero / 1e3:.1f} kHz 后，斜率回到每十倍频程 {m(slope)} dB，相位回到 {m(back)}{DEGREE}"),
                 T(f"Gain in decibels and phase in degrees of the loaded LC filter, with an ideal capacitor and with {1e3 * esr:.0f} m{OMEGA} in series with it",
                   f"带负载 LC 滤波器的增益和相位，单位分别为分贝和度：电容为理想电容，以及电容串联 {1e3 * esr:.0f} m{OMEGA} 两种情况"),
                 T(f"Two plots over a logarithmic frequency axis from 1 kilohertz to 10 megahertz, each with two curves that agree up to "
                   f"about 20 kilohertz. With the ideal capacitor the gain keeps falling by 40 decibels per decade and the phase stays at minus "
                   f"180 degrees. With the series resistance the fall becomes half as steep above the zero at {f_zero / 1e3:.1f} kilohertz, "
                   f"and the phase climbs back to minus 90 degrees.",
                   f"两幅图共用对数频率轴，从 1 千赫到 10 兆赫，每幅有两条曲线，在大约 20 千赫以下重合。电容为理想电容时，增益一直按每十倍频程 40 分贝下降，"
                   f"相位停在 −180 度。计入串联电阻后，在零点 {f_zero / 1e3:.1f} 千赫以上下降的陡度减半，相位回升到 −90 度。"))
    grid = tf_lab.log_grid(1e3, 1e7, 60)
    top = Plot(fig, 40, 10, 380, 112, (3.0, 7.0), (-165.0, 25.0))
    decades(top, 3, 7)
    top.grid([0.0, -40.0, -80.0, -120.0, -160.0], ["0", f"{MINUS}40", f"{MINUS}80", f"{MINUS}120", unit(f"{MINUS}160", "dB")], zero=False)
    top.curve([(math.log10(f), tf_lab.gain_db(tf_lab.h_lc(f, l, c, r))) for f in grid], "s1 thick")
    top.curve([(math.log10(f), tf_lab.gain_db(tf_lab.h_lc(f, l, c, r, esr))) for f in grid], "s2 thick")
    low = Plot(fig, 40, 10 + 112 + size("small") * 1.2, 380, 72, (3.0, 7.0), (-195.0, 15.0))
    decades(low, 3, 7)
    low.grid([0.0, -90.0, -180.0], ["0" + DEGREE, f"{MINUS}90" + DEGREE, f"{MINUS}180" + DEGREE], zero=False)
    low.curve([(math.log10(f), tf_lab.phase_lc(f, l, c, r)) for f in grid], "s1 thick")
    low.curve([(math.log10(f), tf_lab.phase_lc(f, l, c, r, esr)) for f in grid], "s2 thick")
    x = math.log10(f_zero)
    fig.line(top.px(x), top.y, top.px(x), low.y + low.h, "sec dot")
    top.marker(x, tf_lab.gain_db(tf_lab.h_lc(f_zero, l, c, r, esr)), "s2f")
    low.marker(x, tf_lab.phase_lc(f_zero, l, c, r, esr), "s2f")
    top.label(x, 25.0, T(f"zero, {f_zero / 1e3:.1f} kHz", f"零点 {f_zero / 1e3:.1f} kHz"), "start", dx=units(6), dy=size("small") * 1.0)
    decade_ticks(low, 3, 7)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("ideal capacitor", "理想电容")),
                ("line", "s2", T(f"capacitor with {1e3 * esr:.0f} m{OMEGA} in series (assumed)", f"电容串联 {1e3 * esr:.0f} m{OMEGA}（假设值）"))])
    return fig


FIGURES = {
    "s1-sine": fig_sine,
    "s1-pole": fig_pole,
    "s1-decibels": fig_decibels,
    "s1-corner": fig_corner,
    "s1-damping": fig_damping,
    "s1-zero": fig_zero,
}

INTERACTIVE = {
    "s1-corner": {
        "parameter": {"id": "resistance", "kind": "range", "label": lambda: T("Resistance", "电阻")},
        "steps": tf_lab.RESISTANCES, "default": 4.8, "frame": fig_corner, "describe": corner_step,
    },
    "s1-damping": {
        "parameter": {"id": "load", "kind": "range", "label": lambda: T("Load resistance", "负载电阻")},
        "steps": tf_lab.LOADS, "default": 4.8, "frame": fig_damping, "describe": damping_step,
    },
}
