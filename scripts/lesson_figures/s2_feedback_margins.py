"""Figures of the lesson "Feedback, loop gain and stability margins" (curriculum/foundations/signals/feedback-loop-gain-and-stability-margins.md), drawn from the numbers its lab computes.

One figure can be stepped through on the AIPE website: s2-step (the gain of the controller). The loop of the lesson is
drawn with the block-diagram kit.
Original drawings: nothing here is traced or redrawn from a book, paper or website.
"""
from __future__ import annotations

import functools
import math

import feedback_margins as loop_lab
import transfer_functions as tf_lab
from figure_tools import DEGREE, MINUS, MU, OMEGA, BlockDiagram, Figure, Plot, T, both, narrow, size, sym, unit, units, v  # noqa: F401

OUT = "assets/foundations/signals-and-feedback"
PREFIX = "s2-"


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
    fig.legend([("line", cls, T(f"phase margin {margin:.0f}{DEGREE}: {word}, overshoot {100 * v(row['overshoot']):.0f} %",
                                f"相位裕度 {margin:.0f}{DEGREE}：{word}，超调量 {100 * v(row['overshoot']):.0f} %"))
                for row, margin, (word, cls) in zip(rows, margins, words)])
    return fig


def fig_loop() -> Figure:
    fig = Figure(120, T("A loop acts on the difference between what it wants and what it has", "环路对“想要的”和“实际的”之差做出反应"),
                 T("The loop of this lesson: the output is fed back directly, without a gain in the return path",
                   "本课的环路：输出直接反馈回来，反馈通道中没有增益"),
                 T("Block diagram. The reference r enters a comparison, where the output y is subtracted from it. The difference, "
                   "the error e, passes through the integrating controller, the delay and the plant with one pole, and leaves as the "
                   "output y. A line takes y from the output back to the comparison.",
                   "方框图。参考值 r 进入比较点，在那里减去输出 y。差值即误差 e，依次经过积分控制器、延迟和只有一个极点的被控对象，"
                   "成为输出 y。一条线把 y 从输出端引回比较点。"))
    bd = BlockDiagram(fig, y=40.0)
    bd.signal(sym("r"))
    error = bd.sum(below=MINUS)
    bd.signal(sym("e"))
    bd.block(sym("\u03c9", "i", "/") + sym("s"), T("controller", "控制器"))
    bd.block(glyph="delay")
    bd.block("1/(1 + " + sym("s") + "/" + sym("\u03c9", "p", ")"), T("plant", "被控对象"))
    bd.signal(sym("y"))
    bd.feedback(to=error)
    bd.draw()
    fig.cursor = size("small") * 0.6
    fig.note(T("The block in the middle is the pure delay: what enters it leaves unchanged, one delay time later.",
               "中间的方框是纯延迟：进入它的信号原样输出，只是晚了一个延迟时间。"))
    return fig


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
    fig = Figure(280, T(f"Both margins are read on the loop gain: {pm:.1f}{DEGREE} of phase at crossover, {gm:.1f} dB of gain at {MINUS}180{DEGREE}",
                        f"两个裕度都从环路增益上读：穿越频率处有 {pm:.1f}{DEGREE} 的相位裕度，{MINUS}180{DEGREE} 处有 {gm:.1f} dB 的增益裕度"),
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
    low.grid([-90.0, -180.0, -270.0], [f"{MINUS}90" + DEGREE, f"{MINUS}180" + DEGREE, f"{MINUS}270" + DEGREE], zero=False)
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
                ("line", "s2", T(f"phase margin {pm:.1f}{DEGREE}, at the crossover frequency {f_c / 1e3:.2f} kHz", f"相位裕度 {pm:.1f}{DEGREE}，在穿越频率 {f_c / 1e3:.2f} kHz 处")),
                ("line", "s3", T(f"gain margin {gm:.1f} dB, at {f_180 / 1e3:.1f} kHz where the phase is {MINUS}180{DEGREE}",
                                 f"增益裕度 {gm:.1f} dB，在相位为 {MINUS}180{DEGREE} 的 {f_180 / 1e3:.1f} kHz 处"))])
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
    fig.text(6.0, s * 2.4, T(f"crossover {f_c / 1e3:.2f} kHz, phase margin {pm:.1f}{DEGREE}", f"穿越频率 {f_c / 1e3:.2f} kHz，相位裕度 {pm:.1f}{DEGREE}"), "s")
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
                              f"积分增益为 {krad(gain)} 时，环路的穿越频率为 {f_c / 1e3:.2f} kHz，相位裕度 {pm:.1f}{DEGREE}，"
                              + (f"阶跃响应的超调量为 {100 * over:.1f} %。" if over > 0.0005 else "阶跃响应没有超调。"))),
        "readouts": [
            {"label": both(lambda: T("Crossover frequency", "穿越频率")), "value": both(lambda: f"{f_c / 1e3:.2f} kHz")},
            {"label": both(lambda: T("Phase margin", "相位裕度")), "value": both(lambda: f"{pm:.1f}{DEGREE}")},
            {"label": both(lambda: T("Overshoot", "超调量")), "value": both(lambda: f"{100 * over:.1f} %")},
        ],
    }


FIGURES = {
    "s2-three": fig_three,
    "s2-loop": fig_loop,
    "s2-error": fig_error,
    "s2-return": fig_return,
    "s2-margins": fig_margins,
    "s2-step": fig_step,
}

INTERACTIVE = {
    "s2-step": {
        "parameter": {"id": "gain", "kind": "range", "label": lambda: T("Integrator gain", "积分增益")},
        "steps": loop_lab.GAINS, "default": 20e3, "frame": fig_step, "describe": step_step,
    },
}
