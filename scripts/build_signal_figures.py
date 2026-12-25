"""Draw the figures of the two lessons of the module "Signals and feedback" as SVG, from the numbers their labs compute.

    transfer-functions-and-bode-plots            s1-*   labs/foundations/transfer_functions.py
    feedback-loop-gain-and-stability-margins     s2-*   labs/foundations/feedback_margins.py

Every figure is written in English and Chinese, wide (720 px) and narrow (290 px), in the shared AIPE figure style
(scripts/figure_style.py). Three figures can be stepped through on the website: s1-corner (the resistance of the RC
low-pass), s1-damping (the load of the LC filter) and s2-step (the gain of the loop); their frames and manifests are
written here too. The block diagram of the loop is held as a placeholder until it is drawn with the drawing kit.
Original drawings: nothing here is traced or redrawn from a book, paper or website.

    python scripts/build_signal_figures.py           write the figures
    python scripts/build_signal_figures.py --check   fail if a committed file differs from the drawing code
"""
from __future__ import annotations

import functools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/foundations"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import feedback_margins as loop_lab  # noqa: E402
import transfer_functions as tf_lab  # noqa: E402
import lesson_figures as kit  # noqa: E402
from figure_style import Figure, Plot, size, units  # noqa: E402
from lesson_figures import DEG, MINUS, MU, OMEGA, T, both, unit, v  # noqa: E402

OUT = "assets/foundations/signals-and-feedback"
PER_SECOND = "s\u207b\u00b9"


@functools.lru_cache(maxsize=None)
def tf() -> dict:
    return tf_lab.analyse()


@functools.lru_cache(maxsize=None)
def loop() -> dict:
    return loop_lab.analyse()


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


def clipped(points: list[tuple[float, float]], low: float) -> list[tuple[float, float]]:
    """The part of a falling curve that lies above the lower edge of its plot."""
    return [p for p in points if p[1] >= low]


# ----------------------------------------------------------------------------- lesson 1: transfer functions and Bode plots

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
                ("line", "s2", T(f"output: {gain:.2f} V, {lag:.0f}{DEG} later", f"输出：{gain:.2f} V，滞后 {lag:.0f}{DEG}"))])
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
    fig.text(zero_x + units(5), 30.0 + s * 0.8, T("imaginary", "虚轴") if kit.lib.EDITION == "wide" else T("imag.", "虚轴"), "s secf")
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
    if kit.lib.EDITION == "wide":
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
    low.grid([0.0, -45.0, -90.0], ["0" + DEG, f"{MINUS}45" + DEG, f"{MINUS}90" + DEG], zero=False)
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
                              f"高于它每十倍频程下降 20 dB；该处相位为 −45{DEG}。")),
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
    top.grid([20.0, 0.0, -20.0, -40.0, -60.0, -80.0], ["20" if kit.lib.EDITION == "wide" else "", "0", "", f"{MINUS}40", "", unit(f"{MINUS}80", "dB")], zero=False)
    top.curve([(2.0, 0.0), (math.log10(f0), 0.0), (5.0, -40.0 * math.log10(1e5 / f0))], "sec dash")
    top.curve([(math.log10(f), tf_lab.gain_db(tf_lab.h_lc(f, l, c, load))) for f in grid], "s1 thick")
    low = Plot(fig, 40, y2, 380, 72, (2.0, 5.0), (-195.0, 15.0))
    decades(low, 2, 5)
    low.grid([0.0, -90.0, -180.0], ["0" + DEG, f"{MINUS}90" + DEG, f"{MINUS}180" + DEG], zero=False)
    low.curve([(math.log10(f), tf_lab.phase_lc(f, l, c, load)) for f in grid], "s1 thick")
    fig.line(top.px(math.log10(f0)), top.y, top.px(math.log10(f0)), low.y + low.h, "sec dot")
    top.marker(math.log10(f0), at_f0, "s1f")
    low.marker(math.log10(f0), -90.0, "s1f")
    decade_ticks(low, 2, 5)
    fig.text(6.0, s * 1.0, T(f"load {load:.1f} {OMEGA}: quality factor {q:.2f}, gain at resonance {m(at_f0, 1)} dB",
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
    fig = Figure(262, T(f"A zero undoes a pole: above {f_zero / 1e3:.1f} kHz the slope is back to {m(slope)} dB per decade and the phase returns to {m(back)}{DEG}",
                        f"零点抵消一个极点：高于 {f_zero / 1e3:.1f} kHz 后，斜率回到每十倍频程 {m(slope)} dB，相位回到 {m(back)}{DEG}"),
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
    low.grid([0.0, -90.0, -180.0], ["0" + DEG, f"{MINUS}90" + DEG, f"{MINUS}180" + DEG], zero=False)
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


# ----------------------------------------------------------------------------- lesson 2: feedback, loop gain and margins

def gain_row(gain: float) -> dict:
    return {round(v(row["integrator_gain"])): row for row in loop()["against_gain"]}[round(gain)]


@functools.lru_cache(maxsize=None)
def response(gain: float) -> list[tuple[float, float]]:
    """Closed-loop step response for an integrator gain, over the window of the lab: (time in ms, output)."""
    inputs = loop()["inputs"]
    dt, samples = loop_lab.step_response(gain, v(inputs["pole"]), v(inputs["delay"]), v(inputs["window"]))
    every = max(len(samples) // 600, 1)
    return [(1e3 * k * dt, samples[k]) for k in range(0, len(samples), every)]


def krad(gain: float) -> str:
    return f"{gain / 1e3:.0f} krad/s"


def fig_three() -> Figure:
    rows = [gain_row(g) for g in (10e3, 20e3, 60e3)]
    margins = [v(row["phase_margin"]) for row in rows]
    window = 1e3 * v(loop()["inputs"]["window"])
    fig = Figure(236, T("The phase margin decides how a loop settles: slowly, quickly, or ringing", "相位裕度决定环路怎样稳定下来：慢慢到位、很快到位，还是来回振荡"),
                 T("Output of one closed loop after a step of its reference from 0 to 1, for three gains of its controller",
                   "同一个闭环在参考值从 0 跳到 1 之后的输出，控制器取三种增益"),
                 T(f"Three step responses over {window:.1f} milliseconds. With a phase margin of {margins[0]:.0f} degrees the output creeps up to 1 "
                   f"without passing it. With {margins[1]:.0f} degrees it arrives quickly and passes 1 by a few percent. With {margins[2]:.0f} "
                   f"degrees it shoots to about {1.0 + v(rows[2]['overshoot']):.1f} and rings for many cycles before it settles.",
                   f"{window:.1f} 毫秒内的三条阶跃响应。相位裕度为 {margins[0]:.0f} 度时，输出慢慢爬到 1，不会超过；{margins[1]:.0f} 度时很快到位，"
                   f"只超过 1 百分之几；{margins[2]:.0f} 度时冲到约 {1.0 + v(rows[2]['overshoot']):.1f}，振荡许多个周期才稳定下来。"))
    plot = Plot(fig, 40, 10, 380, 172, (0.0, window), (0.0, 1.85))
    plot.grid([0.5, 1.0, 1.5], ["0.5", "1", "1.5"])
    plot.reference(1.0)
    for row, cls in zip(reversed(rows), ("s3", "s2 thick", "s1 thick")):
        plot.curve(response(v(row["integrator_gain"])), cls)
    plot.xaxis()
    plot.xticks([0, 0.5, 1.0, 1.5], ["0", "0.5", "1", "1.5 ms"])
    fig.cursor = size("small") * 0.8
    words = ((T("well damped", "阻尼充足"), "s1"), (T("the usual aim", "通常的设计目标"), "s2"), (T("nearly unstable", "接近失稳"), "s3"))
    fig.legend([("line", cls, T(f"phase margin {margin:.0f}{DEG}: {word}, overshoot {100 * v(row['overshoot']):.0f} %",
                                f"相位裕度 {margin:.0f}{DEG}：{word}，超调量 {100 * v(row['overshoot']):.0f} %"))
                for row, margin, (word, cls) in zip(rows, margins, words)])
    return fig


def fig_loop() -> Figure:
    return kit.placeholder(
        "s2-loop", T("A loop acts on the difference between what it wants and what it has", "环路对“想要的”和“实际的”之差做出反应"),
        T("Block diagram of the loop of this lesson", "本课环路的方框图"),
        T("Placeholder for a block diagram. The reference enters a subtraction; the measured output is taken away from it and the "
          "difference, the error, goes through the controller, the delay and the plant to the output, which is fed back to the subtraction.",
          "方框图的占位图。参考值进入一个比较点，减去测得的输出；差值即误差，依次经过控制器、延迟和被控对象得到输出，输出再反馈到比较点。"),
        [T("reference minus measured output", "参考值减去测得的输出"), T("= error: controller, delay, plant", "= 误差：控制器、延迟、被控对象"),
         T("output, fed back to the subtraction", "输出，反馈到比较点"), T("loop gain T: once round the loop", "环路增益 T：绕环路一圈")], height=46.0 + size("text") * 8.2)


def fig_error() -> Figure:
    rows = loop()["feedback"]["error_against_loop_gain"]
    shown = [row for row in rows if round(v(row["loop_gain"])) in (1, 10, 100, 1000)]
    fig = Figure(226, T("Each tenfold loop gain leaves about a tenth of the error", "环路增益每增大到十倍，误差大约只剩十分之一"),
                 T("Remaining error, as a percentage of the reference, against a constant loop gain; both axes logarithmic",
                   "剩余误差（占参考值的百分比）随恒定环路增益的变化；两个坐标轴都是对数坐标"),
                 T("A curve that falls from left to right on logarithmic axes. At a loop gain of 1 the error is "
                   f"{100 * v(shown[0]['error']):.0f} percent of the reference, at 10 it is {100 * v(shown[1]['error']):.1f} percent, at 100 "
                   f"{100 * v(shown[2]['error']):.2f} percent and at 1000 {100 * v(shown[3]['error']):.2f} percent.",
                   f"对数坐标上一条从左向右下降的曲线。环路增益为 1 时误差是参考值的 {100 * v(shown[0]['error']):.0f} %，为 10 时 "
                   f"{100 * v(shown[1]['error']):.1f} %，为 100 时 {100 * v(shown[2]['error']):.2f} %，为 1000 时 {100 * v(shown[3]['error']):.2f} %。"))
    plot = Plot(fig, 40, 14, 380, 160, (-0.15, 3.6), (-1.6, 2.2))
    for k in range(0, 4):
        fig.line(plot.px(k), plot.y, plot.px(k), plot.y + plot.h, "grid thin")
    plot.grid([2.0, 1.0, 0.0, -1.0], ["100", "10", "1", unit("0.1", "%")], zero=False)
    plot.curve([(x, math.log10(100.0 / (1.0 + 10.0 ** x))) for x in (-0.15 + 3.75 * k / 120 for k in range(121))], "s1 thick")
    digits = (0, 1, 2, 2)
    for row, digit in zip(shown, digits):
        x, y = math.log10(v(row["loop_gain"])), math.log10(100.0 * v(row["error"]))
        plot.marker(x, y, "s1f")
        plot.label(x, y, f"{100 * v(row['error']):.{digit}f} %", "start", dx=units(7), dy=-units(7))
    plot.xaxis()
    plot.xticks([0, 1, 2, 3], ["1", "10", "100", "1000"])
    fig.note(T("Horizontal: loop gain T. The error is the share 1/(1 + T) of the reference.", "横轴：环路增益 T。误差占参考值的 1/(1 + T)。"))
    return fig


def fig_return() -> Figure:
    d = loop()["loop"]
    f_180, back, factor = v(d["frequency_of_minus_180_degrees"]), v(d["gain_at_minus_180_degrees"]), v(d["gain_margin_as_a_factor"])
    period = 1e6 / f_180
    fig = Figure(226, T(f"At {f_180 / 1e3:.1f} kHz the loop returns a sine in step with itself; with {factor:.1f} times the gain it returns all of it",
                        f"在 {f_180 / 1e3:.1f} kHz，环路送回来的正弦与送出去的同相；增益增大到 {factor:.1f} 倍时，送回来的和送出去的一样大"),
                 T("A sine sent once round the loop at the frequency where the loop turns the phase by 180°, and what comes back after the subtraction",
                   "在环路相移为 180° 的频率下，让一个正弦绕环路一圈，再经过比较点之后回来的信号"),
                 T(f"Three sine curves over two periods of {period:.0f} microseconds, all in step. A dashed one of amplitude 1 is the "
                   f"signal sent round the loop. At the gain of the design, {back:.2f} of it returns. With {factor:.1f} times that gain the "
                   f"returning sine lies exactly on the one that was sent: the loop keeps it going without any input.",
                   f"两个周期（每个 {period:.0f} 微秒）内的三条同相正弦曲线。幅值为 1 的虚线是送入环路的信号。按设计增益，回来的是它的 {back:.2f}；"
                   f"增益增大到 {factor:.1f} 倍时，回来的正弦与送出去的完全重合：没有任何输入，环路也能把它维持下去。"))
    plot = Plot(fig, 40, 10, 380, 150, (0.0, 2 * period), (-1.25, 1.25))
    plot.grid([-1.0, 0.0, 1.0], [f"{MINUS}1", "0", "1"])
    wave = lambda size_: [(2 * period * k / 240, size_ * math.sin(2 * math.pi * 2 * k / 240)) for k in range(241)]
    plot.curve(wave(back * factor), "s2 thick")
    plot.curve(wave(1.0), "ink dash")
    plot.curve(wave(back), "s1 thick")
    plot.xticks([0, 50, 100, 150], ["0", "50", "100", f"150 {MU}s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("dash", "ink", T(f"sent round the loop, {f_180 / 1e3:.1f} kHz", f"送入环路的正弦，{f_180 / 1e3:.1f} kHz")),
                ("line", "s1", T(f"what returns at the design gain: {back:.2f} of it", f"按设计增益回来的：{back:.2f}")),
                ("line", "s2", T(f"with {factor:.1f} times the gain: all of it", f"增益增大到 {factor:.1f} 倍：全部回来"))])
    return fig


def fig_margins() -> Figure:
    d, inputs = loop()["loop"], loop()["inputs"]
    w_i, w_p, t_d = v(inputs["integrator_gain"]), v(inputs["pole"]), v(inputs["delay"])
    f_c, f_180 = v(d["crossover_frequency"]), v(d["frequency_of_minus_180_degrees"])
    pm, gm, at_c = v(d["phase_margin"]), v(d["gain_margin"]), v(d["phase_at_crossover"])
    fig = Figure(280, T(f"Both margins are read on the loop gain: {pm:.1f}{DEG} of phase at crossover, {gm:.1f} dB of gain at {MINUS}180{DEG}",
                        f"两个裕度都从环路增益上读：穿越频率处有 {pm:.1f}{DEG} 的相位裕度，{MINUS}180{DEG} 处有 {gm:.1f} dB 的增益裕度"),
                 T("Loop gain in decibels and its phase in degrees, against frequency", "环路增益及其相位随频率的变化，单位分别为分贝和度"),
                 T(f"Two plots over a logarithmic frequency axis from 100 hertz to 100 kilohertz. Above, the loop gain falls through 0 "
                   f"decibels at the crossover frequency, {f_c / 1e3:.2f} kilohertz. Below, the phase is minus {-at_c:.0f} degrees there: "
                   f"a bar from the line of minus 180 degrees up to the curve is the phase margin. The phase reaches minus 180 degrees at "
                   f"{f_180 / 1e3:.1f} kilohertz, where a bar from the gain curve up to 0 decibels is the gain margin.",
                   f"两幅图共用对数频率轴，从 100 赫到 100 千赫。上图中环路增益在穿越频率 {f_c / 1e3:.2f} 千赫处降到 0 分贝。下图中该处相位为 "
                   f"−{-at_c:.0f} 度：从 −180 度线向上到曲线的线段就是相位裕度。相位在 {f_180 / 1e3:.1f} 千赫到达 −180 度，"
                   f"上图中该处从增益曲线向上到 0 分贝的线段就是增益裕度。"))
    grid = tf_lab.log_grid(100.0, 1e5, 60)
    w = lambda f: 2.0 * math.pi * f
    top = Plot(fig, 40, 10, 380, 112, (2.0, 5.0), (-50.0, 40.0))
    decades(top, 2, 5)
    top.grid([40.0, 20.0, 0.0, -20.0, -40.0], ["40", "20", "0", f"{MINUS}20", unit(f"{MINUS}40", "dB")], zero=False)
    top.reference(0.0)
    top.curve([(math.log10(f), 20.0 * math.log10(loop_lab.magnitude(w(f), w_i, w_p))) for f in grid], "s1 thick")
    low = Plot(fig, 40, 10 + 112 + size("small") * 1.2, 380, 96, (2.0, 5.0), (-275.0, -75.0))
    decades(low, 2, 5)
    low.grid([-90.0, -180.0, -270.0], [f"{MINUS}90" + DEG, f"{MINUS}180" + DEG, f"{MINUS}270" + DEG], zero=False)
    low.reference(-180.0)
    low.curve(clipped([(math.log10(f), loop_lab.phase(w(f), w_p, t_d)) for f in tf_lab.log_grid(100.0, 1e5, 200)], -275.0), "s1 thick")
    xc, x180 = math.log10(f_c), math.log10(f_180)
    fig.line(top.px(xc), top.py(0.0), top.px(xc), low.py(at_c), "sec dot")
    fig.line(top.px(x180), top.py(-gm), top.px(x180), low.py(-180.0), "sec dot")
    fig.line(low.px(xc), low.py(-180.0), low.px(xc), low.py(at_c), "s2 thick")
    fig.line(top.px(x180), top.py(-gm), top.px(x180), top.py(0.0), "s3 thick")
    top.marker(xc, 0.0, "s1f")
    low.marker(xc, at_c, "s1f")
    top.marker(x180, -gm, "s1f")
    low.marker(x180, -180.0, "s1f")
    decade_ticks(low, 2, 5)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("loop gain and its phase", "环路增益及其相位")),
                ("line", "s2", T(f"phase margin {pm:.1f}{DEG}, at the crossover frequency {f_c / 1e3:.2f} kHz", f"相位裕度 {pm:.1f}{DEG}，在穿越频率 {f_c / 1e3:.2f} kHz 处")),
                ("line", "s3", T(f"gain margin {gm:.1f} dB, at {f_180 / 1e3:.1f} kHz where the phase is {MINUS}180{DEG}",
                                 f"增益裕度 {gm:.1f} dB，在相位为 {MINUS}180{DEG} 的 {f_180 / 1e3:.1f} kHz 处"))])
    return fig


def fig_step(gain: float = 20e3) -> Figure:
    row = gain_row(gain)
    f_c, pm, over = v(row["crossover_frequency"]), v(row["phase_margin"]), v(row["overshoot"])
    window = 1e3 * v(loop()["inputs"]["window"])
    s = size("small")
    y1 = s * 3.1
    fig = Figure(y1 + 160 + s * 2.0, T("More gain makes the loop faster and eats its phase margin: the overshoot grows", "增益越大环路越快，相位裕度却越小：超调量随之增大"),
                 T("Output of the closed loop after a step of its reference from 0 to 1, against time", "参考值从 0 跳到 1 之后闭环的输出随时间的变化"),
                 T(f"A step response over {window:.1f} milliseconds with a dashed line at the reference, 1. With the gain of the design the "
                   f"output reaches the reference quickly and passes it by a few percent; a dotted line marks the highest point. With "
                   f"less gain it creeps, with more it overshoots and rings.",
                   f"{window:.1f} 毫秒内的一条阶跃响应，虚线是参考值 1。按设计增益，输出很快到达参考值，只超过百分之几；点线标出最高点。"
                   f"增益更小时输出爬得慢，增益更大时超调并振荡。"), fixed=True)
    plot = Plot(fig, 40, y1, 380, 160, (0.0, window), (0.0, 1.85))
    plot.grid([0.5, 1.0, 1.5], ["0.5", "1", "1.5"])
    plot.reference(1.0)
    plot.curve(response(gain), "s1 thick")
    if over > 0.0005:
        t_peak = 1e3 * v(row["time_of_the_peak"])
        fig.line(plot.px(t_peak), plot.py(1.0 + over), plot.x + plot.w, plot.py(1.0 + over), "sec dot")
        plot.marker(t_peak, 1.0 + over, "s1f")
    plot.xaxis()
    plot.xticks([0, 0.5, 1.0, 1.5], ["0", "0.5", "1", "1.5 ms"])
    fig.text(6.0, s * 1.0, T(f"integrator gain {krad(gain)}: overshoot {100 * over:.1f} %", f"积分增益 {krad(gain)}：超调量 {100 * over:.1f} %"), "s")
    fig.text(6.0, s * 2.4, T(f"crossover {f_c / 1e3:.2f} kHz, phase margin {pm:.1f}{DEG}", f"穿越频率 {f_c / 1e3:.2f} kHz，相位裕度 {pm:.1f}{DEG}"), "s")
    return fig


def step_step(gain: float) -> dict:
    row = gain_row(gain)
    f_c, pm, over = v(row["crossover_frequency"]), v(row["phase_margin"]), v(row["overshoot"])
    return {
        "number": gain,
        "value": both(lambda: krad(gain)),
        "alt": both(lambda: T(f"With an integrator gain of {gain / 1e3:.0f} thousand radians per second the loop crosses over at {f_c / 1e3:.2f} "
                              f"kilohertz with a phase margin of {pm:.1f} degrees, and the step response "
                              + (f"passes the reference by {100 * over:.1f} percent." if over > 0.0005 else "reaches the reference with no overshoot."),
                              f"积分增益为 {krad(gain)} 时，环路的穿越频率为 {f_c / 1e3:.2f} kHz，相位裕度 {pm:.1f}{DEG}，"
                              + (f"阶跃响应的超调量为 {100 * over:.1f} %。" if over > 0.0005 else "阶跃响应没有超调。"))),
        "readouts": [
            {"label": both(lambda: T("Crossover frequency", "穿越频率")), "value": both(lambda: f"{f_c / 1e3:.2f} kHz")},
            {"label": both(lambda: T("Phase margin", "相位裕度")), "value": both(lambda: f"{pm:.1f}{DEG}")},
            {"label": both(lambda: T("Overshoot", "超调量")), "value": both(lambda: f"{100 * over:.1f} %")},
        ],
    }


FIGURES = {
    "s1-sine": fig_sine,
    "s1-pole": fig_pole,
    "s1-decibels": fig_decibels,
    "s1-zero": fig_zero,
    "s2-three": fig_three,
    "s2-loop": fig_loop,
    "s2-error": fig_error,
    "s2-return": fig_return,
    "s2-margins": fig_margins,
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
    "s2-step": {
        "parameter": {"id": "gain", "kind": "range", "label": lambda: T("Integrator gain", "积分增益")},
        "steps": loop_lab.GAINS, "default": 20e3, "frame": fig_step, "describe": step_step,
    },
}


def build() -> dict[str, str]:
    """Every file of the folder: relative path -> text (figures, frames and manifests)."""
    return kit.build(OUT, FIGURES, INTERACTIVE)


if __name__ == "__main__":
    kit.main(__doc__, OUT, FIGURES, INTERACTIVE, "scripts/build_signal_figures.py")
