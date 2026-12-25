"""Figures of the lesson "Digital control: sampling, delay and discrete compensators", drawn from labs/power-electronics/control_digital.py.

Original drawings in the shared AIPE figure style, all of them curves the lab computes. One figure can be stepped
through on the website: the phase of the loop for a delay of 0 to 2.5 switching periods.
"""
from __future__ import annotations

import cmath
import functools
import math

import control_core as cc
import control_digital as lab
import figure_style as style
from figure_tools import DEGREE, MINUS, MU, Figure, Plot, T, both, log_ticks, narrow, num, size, unit, units, v

OUT = "assets/power-electronics/modelling-and-control"
PREFIX = "k5-"
PERIOD_US = 1e6 * lab.PLANT.period


@functools.lru_cache(maxsize=None)
def result() -> dict:
    return lab.analyse()


def deg(value: float, digits: int = 1) -> str:
    return num(value, digits) + DEGREE


def mv(value: float, digits: int = 1) -> str:
    return f"{num(1e3 * value, digits)} mV"


def lx(frequency: float) -> float:
    return math.log10(frequency)


def head(fig: Figure, phrases: list[str], rows: int) -> float:
    """Short phrases above a plot, packed into at most `rows` lines; returns the height they take."""
    s = size("small")
    lines, line = [], ""
    for phrase in phrases:
        joined = phrase if not line else line + T("; ", "；") + phrase
        if line and style.text_width(joined, "small") > 428.0:
            lines.append(line)
            line = phrase
        else:
            line = joined
    lines.append(line)
    if len(lines) > rows:
        raise ValueError(f"the phrases above a plot need {len(lines)} lines, {rows} are planned: {phrases}")
    for k, text in enumerate(lines):
        fig.text(6.0, s * (1.0 + 1.4 * k), text, "s")
    return s * (0.5 + 1.4 * rows)


# ---- the key picture: the timing of one period
def fig_timing() -> Figure:
    data, timing = lab.timing_example(), result()["timing"]
    computation, modulator, total = (1e6 * v(timing[key]) for key in ("computation", "modulator", "total"))
    level = data["level"]
    edge = 1e6 * data["edges"][2]            # the first falling edge that the sample at the load step moves
    s = size("small")
    rows = 3 if narrow() else 2
    fig = Figure(250.0 + s * 14, T(f"From a sample to the edge it moves: {num(total, 0)} {MU}s, one and a half switching periods",
                                   f"从一次采样到它所移动的开关边沿：{num(total, 0)} {MU}s，即一个半开关周期"),
                 T(f"The first periods after a load step in the simulated digital loop: output voltage in mV from its mean before the step, "
                   f"control value and sawtooth in V, state of the upper switch; time in {MU}s",
                   f"仿真数字环路在负载阶跃后的最初几个周期：输出电压偏差（mV）、控制值与锯齿波（V）、上管状态；时间：{MU}s"),
                 T("Three plots over four switching periods on one time axis. Above, the output voltage, which starts to fall when the load "
                   "steps at time zero; dots mark the samples at the start of each period. In the middle, the sawtooth of the modulator and "
                   "the control value it holds, which changes only at the start of the period after the sample. Below, the state of the "
                   "upper switch. A highlighted band runs from the sample at time zero to the falling edge one and a half periods later, "
                   "the first edge that this sample can move.",
                   "同一时间轴上四个开关周期内的三幅图。上图是输出电压，负载在零时刻阶跃后开始下降；圆点是每个周期开始时的采样。"
                   "中图是调制器的锯齿波和它保持的控制值，控制值只在采样之后那个周期开始时改变。下图是上管的状态。"
                   "高亮色带从零时刻的采样延伸到一个半周期之后的下降沿，这是该采样最早能移动的开关边沿。"))
    top_y = head(fig, [T(f"compute: {num(computation, 0)} {MU}s", f"计算：{num(computation, 0)} {MU}s"),
                       T(f"modulator: {num(modulator, 0)} {MU}s", f"调制器：{num(modulator, 0)} {MU}s"),
                       T(f"the edge moves from {num(total, 1)} {MU}s to {num(edge, 1)} {MU}s", f"开关边沿由 {num(total, 1)} {MU}s 移到 {num(edge, 1)} {MU}s")], rows)
    xr = (-PERIOD_US, 3.0 * PERIOD_US)
    top = Plot(fig, 40, top_y + s * 0.6, 380, 74, xr, (-140.0, 25.0))
    middle = Plot(fig, 40, top.y + top.h + s * 2.3, 380, 62, xr, (0.0, 2.3))
    low = Plot(fig, 40, middle.y + middle.h + s * 2.6, 380, 26, xr, (-0.15, 1.3))
    for plot in (top, middle, low):
        plot.band(0.0, total)
        for k in range(-1, 4):
            fig.line(plot.px(k * PERIOD_US), plot.y, plot.px(k * PERIOD_US), plot.y + plot.h, "grid thin")
    top.grid([-100.0, -50.0, 0.0], [f"{MINUS}100", f"{MINUS}50", unit("0", "mV")])
    top.curve([(1e6 * t, 1e3 * (value - level)) for t, value in zip(data["time"], data["v_out"])], "s1 thick")
    for k, (t, value) in enumerate(data["samples"]):
        top.marker(1e6 * t, 1e3 * (value - level), "inkf" if k == 1 else "s1f")
    fig.text(6.0, top.y - s * 0.5, T("output voltage; dots: samples", "输出电压；圆点：采样"), "s")
    middle.grid([0.0, 1.0, 2.0], ["0", "1", unit("2", "V")], zero=False)
    saw = []
    for k in range(-1, 3):
        saw += [(k * PERIOD_US, 0.0), ((k + 1) * PERIOD_US, cc.V_RAMP), ((k + 1) * PERIOD_US, 0.0)]
    middle.curve(saw, "sec thin")
    middle.steps([((k - 1) * PERIOD_US, value) for k, value in enumerate(data["control"])] + [(3.0 * PERIOD_US, 0.0)], "s2 thick")
    fig.text(6.0, middle.y - s * 0.5, T("control value held by the modulator", "调制器保持的控制值"), "s")
    states = []
    for k, edge_time in enumerate(data["edges"]):
        states += [((k - 1) * PERIOD_US, 1.0), (1e6 * edge_time, 0.0)]
    low.steps(states + [(3.0 * PERIOD_US, 0.0)], "s3 thick")
    low.xaxis()
    low.xticks([-10.0, 0.0, 10.0, 20.0, 30.0], [f"{MINUS}10", "0", "10", "20", f"30 {MU}s"])
    fig.text(6.0, low.y - s * 0.5, T("upper switch on", "上管导通"), "s")
    fig.cursor = s * 0.4
    fig.legend([("box", "accent", T("sample to edge", "从采样到开关边沿")), ("dot", "inkf", T("the sample followed", "被跟踪的那次采样")),
                ("line", "s1", T("output voltage", "输出电压")),
                ("line", "s2", T("control value", "控制值")), ("line", "sec", T("sawtooth", "锯齿波")), ("line", "s3", T("switch", "上管"))])
    return fig


# ---- delay costs phase (interactive)
LOW, HIGH = 2e3, cc.FREQUENCY / 2.0


def delay_row(periods: float) -> dict:
    return next(row for row in result()["against_delay"] if row["delay_periods"] == periods)


def periods_name(periods: float) -> str:
    return T(f"{num(periods, 1)} periods", f"{num(periods, 1)} 个周期")


def verdict_name(verdict: str) -> str:
    return T(verdict, "稳定" if verdict == "stable" else "不稳定")


def fig_delay(periods: float = 1.5) -> Figure:
    row = delay_row(periods)
    lost, margin = v(row["phase_lost"]), v(row["phase_margin"])
    crossover = v(result()["analogue"]["crossover"])
    delay = v(row["delay"])
    s = size("small")
    rows = 3 if narrow() else 2
    fig = Figure(s * (0.5 + 1.4 * rows) + s * 0.6 + 170.0 + s * 1.8,
                 T("A delay costs phase in proportion to frequency, and so costs margin",
                   "延迟损失的相位与频率成正比，相位裕度随之减少"),
                 T("Phase of the loop gain of the analogue design in degrees, with and without a delay, against frequency",
                   "模拟设计的环路增益相位（度）随频率的变化，有延迟与无延迟"),
                 T("One plot of phase against frequency from 2 kHz to 50 kHz. A dashed curve is the phase of the loop without delay. A "
                   "solid curve is the phase with the delay, which leaves the dashed one more and more as frequency rises. A dashed "
                   "horizontal line marks minus 180 degrees and a dashed vertical line the crossover frequency; a highlighted bar "
                   "there shows the phase margin that is left.",
                   "相位随频率（2 kHz 到 50 kHz）变化的一幅图。虚线是无延迟时环路的相位，实线是有延迟时的相位，"
                   "频率越高两者相差越大。水平虚线为 −180°，竖直虚线为穿越频率；该处的高亮竖条表示剩下的相位裕度。"), fixed=True)
    sep = T("; ", "；")
    phrases = [T(f"delay {periods_name(periods)} ({num(1e6 * delay, 0)} {MU}s)", f"延迟 {periods_name(periods)}（{num(1e6 * delay, 0)} {MU}s）"),
               T(f"phase lost at {crossover / 1e3:.0f} kHz: {deg(lost)}", f"{crossover / 1e3:.0f} kHz 处损失相位 {deg(lost)}"),
               T(f"phase margin {deg(margin)}", f"相位裕度 {deg(margin)}") + sep + verdict_name(row["verdict"])]
    # The lines are fixed, not packed, so that every frame has the same layout.
    for k, text in enumerate(phrases if narrow() else [phrases[0] + sep + phrases[1], phrases[2]]):
        fig.text(6.0, s * (1.0 + 1.4 * k), text, "s")
    top_y = s * (0.5 + 1.4 * rows)
    plot = Plot(fig, 40, top_y + s * 0.6, 380, 170, (lx(LOW), lx(HIGH)), (-300.0, -90.0))
    plot.grid([-90.0, -180.0, -270.0], [f"{MINUS}90", f"{MINUS}180", f"{MINUS}270" + ("" if narrow() else DEGREE)], zero=False)
    log_ticks(plot, [lx(2e3), lx(5e3), 4.0, lx(2e4), lx(5e4)], ["2 kHz", "5 kHz", "10 kHz", "20 kHz", "50 kHz"])
    x = plot.px(lx(crossover))
    fig.line(x, plot.y, x, plot.y + plot.h, "sec dash")
    fig.line(plot.x, plot.py(-180.0), plot.x + plot.w, plot.py(-180.0), "sec dash")
    upper, lower = max(-180.0, margin - 180.0), min(-180.0, margin - 180.0)
    fig.rect(x - units(4), plot.py(upper), units(8), max(plot.py(lower) - plot.py(upper), 0.5), "accent f", units(2))
    curve = cc.sweep(lab.simple_loop(lab.shape_of(lab.analogue_design(crossover)), 0.0), cc.log_frequencies(LOW, HIGH, 60))
    plot.curve([(lx(r["frequency"]), r["phase_deg"]) for r in curve], "s1 dash")
    delayed = [(lx(r["frequency"]), r["phase_deg"] - lab.phase_lost(r["frequency"], delay)) for r in curve]
    plot.curve([point for point in delayed if point[1] >= -300.0], "s2 thick")   # the curve ends where it leaves the plot
    plot.marker(lx(crossover), margin - 180.0, "s2f")
    plot.xaxis()
    fig.cursor = s * 0.4
    fig.legend([("dash", "s1", T("no delay", "无延迟")), ("line", "s2", T("with the delay", "有延迟")),
                ("box", "accent", T("phase margin", "相位裕度")), ("dash", "sec", T("crossover", "穿越频率"))])
    return fig


def delay_step(periods: float) -> dict:
    row = delay_row(periods)
    lost, margin, delay = v(row["phase_lost"]), v(row["phase_margin"]), 1e6 * v(row["delay"])
    return {
        "number": periods,
        "value": both(lambda: periods_name(periods)),
        "alt": both(lambda: T(f"Phase of the loop with a delay of {num(periods, 1)} switching periods, {delay:.0f} microseconds. At the crossover the delay "
                              f"takes {lost:.1f} degrees, the phase margin is {num(margin, 1).replace(MINUS, 'minus ')} degrees and the loop is {row['verdict']}.",
                              f"延迟为 {num(periods, 1)} 个开关周期（{delay:.0f} {MU}s）时环路的相位。在穿越频率处延迟使相位损失 {lost:.1f}°，"
                              f"相位裕度为 {num(margin, 1)}°，环路{verdict_name(row['verdict'])}。")),
        "readouts": [
            {"label": both(lambda: T("Phase lost at the crossover", "穿越频率处损失的相位")), "value": both(lambda: deg(lost))},
            {"label": both(lambda: T("Phase margin", "相位裕度")), "value": both(lambda: deg(margin))},
            {"label": both(lambda: T("Loop", "环路")), "value": both(lambda: verdict_name(row["verdict"]))},
        ],
    }


# ---- where to sample
def fig_sampling() -> Figure:
    data = result()["sampling"]
    reads = {row["instant"]: v(row["reads"]) for row in data["readings"]}
    start, mid = reads["start of the period"], reads["middle of the on-time"]
    ratio = data["not_locked"]["sampling_period_in_switching_periods"]
    alias = v(data["not_locked"]["alias_frequency"])
    wave = lab.ripple_wave(100)
    mid_share = lab.sample_instants()[1][1]
    s = size("small")
    rows = 2 if narrow() else 1
    fig = Figure(230.0 + s * 12, T("A sample locked to the switching period reads the ripple as a constant; one that is not reads it as a slow wave",
                                   "与开关周期同步的采样把纹波读成常数；不同步的采样把它读成一个慢波"),
                 T(f"Ripple of the output voltage in mV about its mean, time in {MU}s. Above: samples at two fixed instants. "
                   f"Below: a sampler running at {num(ratio, 1)} switching periods",
                   f"输出电压纹波相对平均值的偏差（mV），时间单位 {MU}s。上：两个固定时刻的采样。下：采样周期为 {num(ratio, 1)} 个开关周期的采样器"),
                 T("Two plots of the output ripple against time. Above, three switching periods: the ripple is nearly a triangle; dots at the "
                   "start of each period sit in its valley, dots in the middle of the on-time sit close to its mean, and both rows of dots "
                   "are level. Below, twenty-two periods: dots taken every 1.1 periods fall on a different point of the ripple each time "
                   "and trace a slow wave as high as the ripple itself.",
                   "输出纹波随时间变化的两幅图。上图为三个开关周期：纹波近似三角波；每周期开始处的圆点落在谷底，导通时间中点的圆点接近平均值，"
                   "两排圆点各自在同一高度。下图为二十二个周期：每隔 1.1 个周期采一次，每次落在纹波的不同位置，连成一个与纹波等高的慢波。"))
    top_y = head(fig, [T(f"start of the period reads {mv(start)}", f"周期开始处读得 {mv(start)}"),
                       T(f"middle of the on-time {mv(mid)}", f"导通时间中点 {mv(mid)}")], rows)
    top = Plot(fig, 40, top_y + s * 0.6, 380, 84, (0.0, 3.0 * PERIOD_US), (-13.0, 13.0))
    top.grid([-10.0, 0.0, 10.0], [f"{MINUS}10", "0", unit("10", "mV")])
    top.curve([((k + share) * PERIOD_US, 1e3 * value) for k in range(3) for share, value in wave], "s1 thick")
    for k in range(3):
        top.marker(k * PERIOD_US, 1e3 * start, "s2f")
        top.marker((k + mid_share) * PERIOD_US, 1e3 * mid, "s3f")
    top.xticks([0.0, 10.0, 20.0, 30.0], ["0", "10", "20", f"30 {MU}s"])
    count = 22
    second = top.y + top.h + s * 3.4
    fig.text(6.0, second - s * 0.6, T(f"not locked: a wave at {num(alias / 1e3, 1)} kHz", f"不同步：{num(alias / 1e3, 1)} kHz 的慢波"), "s")
    low = Plot(fig, 40, second, 380, 84, (0.0, count * PERIOD_US), (-13.0, 13.0))
    low.grid([-10.0, 0.0, 10.0], [f"{MINUS}10", "0", unit("10", "mV")])
    low.curve([((k + share) * PERIOD_US, 1e3 * value) for k in range(count) for share, value in wave[::5]], "s1 thin")
    taken = [(k * ratio * PERIOD_US, 1e3 * lab.reading(k * ratio, wave)) for k in range(int(count / ratio) + 1)]
    low.curve(taken, "s4 thick")
    for t, value in taken:
        low.marker(t, value, "s4f")
    low.xticks([0.0, 50.0, 100.0, 150.0, 200.0], ["0", "50", "100", "150", f"200 {MU}s"])
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("ripple", "纹波")), ("dot", "s2f", T("start of the period", "周期开始处")),
                ("dot", "s3f", T("middle of the on-time", "导通时间中点")), ("dot", "s4f", T("not locked", "不同步"))])
    return fig


# ---- from the compensator to the difference equation
def fig_discrete() -> Figure:
    data = result()
    shape = lab.digital_design(v(data["inputs"]["digital_crossover"]), v(data["inputs"]["wanted_margin"]), v(data["timing"]["total"]))
    difference = lab.bilinear(shape, lab.PLANT.period)
    at = {v(row["frequency"]): row for row in data["discretisation"]["at"]}
    near, far = at[10e3], at[40e3]
    low_f, high_f = 100.0, lab.EXACT_STOP
    xr = (lx(low_f), lx(cc.FREQUENCY / 2.0))
    s = size("small")
    rows = 2 if narrow() else 1
    fig = Figure(230.0 + s * 12, T("The difference equation follows the analogue compensator up to a tenth of the sampling frequency and leaves it towards half of it",
                                   "差分方程在采样频率的十分之一以下与模拟补偿器一致，接近采样频率的一半时才偏离"),
                 T("Compensator designed for the digital loop: magnitude in dB above, phase in degrees below, as an analogue transfer function and as its difference equation",
                   "为数字环路设计的补偿器：上为幅值（dB），下为相位（度），分别按模拟传递函数和按差分方程计算"),
                 T("Two plots against frequency from 100 Hz to 50 kHz, half the sampling frequency. Above, the magnitude of the compensator, "
                   "which rises with frequency above its two zeros. Below, its phase, which climbs from minus 90 degrees towards plus 90 "
                   "and falls again. In both plots the curve of the difference equation lies on the analogue curve up to about 10 kHz and "
                   "parts from it above, most of all in phase.",
                   "两幅随频率（100 Hz 到采样频率的一半 50 kHz）变化的图。上图是补偿器的幅值，在两个零点以上随频率上升。"
                   "下图是相位，从 −90° 升向 +90° 再回落。两幅图中差分方程的曲线在约 10 kHz 以下与模拟曲线重合，再往上才分开，相位上最明显。"))
    def differ(row: dict, name: str) -> str:
        return T(f"at {name}: {num(v(row['magnitude_difference']), 1)} dB, {deg(v(row['phase_difference']))}",
                 f"{name} 处相差 {num(v(row['magnitude_difference']), 1)} dB、{deg(v(row['phase_difference']))}")
    top_y = head(fig, [differ(near, "10 kHz"), differ(far, "40 kHz")], rows)
    grid = cc.log_frequencies(low_f, high_f, 60)
    analogue = cc.sweep(shape, grid)
    discrete = cc.sweep(lambda s_: difference(cmath.exp(s_ * lab.PLANT.period)), grid)
    top = Plot(fig, 40, top_y + s * 0.6, 380, 84, xr, (-20.0, 25.0))
    top.grid([-20.0, 0.0, 20.0], [f"{MINUS}20", "0", unit("20", "dB")])
    log_ticks(top, [2.0, 3.0, 4.0], ["", "", ""])
    low = Plot(fig, 40, top.y + top.h + s * 2.2, 380, 96, xr, (-100.0, 100.0))
    low.grid([-90.0, 0.0, 90.0], ["" if narrow() else f"{MINUS}90", "0", "90" + ("" if narrow() else DEGREE)])
    log_ticks(low, [2.0, 3.0, 4.0], ["100 Hz", "1 kHz", "10 kHz"])
    for plot, key in ((top, "magnitude_db"), (low, "phase_deg")):
        plot.curve([(lx(r["frequency"]), r[key]) for r in analogue], "s1 thick")
        plot.curve([(lx(r["frequency"]), r[key]) for r in discrete], "s2 dash thick")
        for frequency in (10e3, 40e3):
            fig.line(plot.px(lx(frequency)), plot.y, plot.px(lx(frequency)), plot.y + plot.h, "sec dash")
    low.xaxis()
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("analogue compensator", "模拟补偿器")), ("dash", "s2", T("difference equation", "差分方程")),
                ("dash", "sec", T("10 kHz and 40 kHz", "10 kHz 与 40 kHz"))])
    return fig


# ---- the load step for the three loops
def fig_load_step() -> Figure:
    step = result()["load_step"]
    names = {"analogue": T("analogue", "模拟"), "naive": T("discretised as it is", "直接离散化"), "redesigned": T("designed with the delay", "计入延迟后设计")}
    s = size("small")
    rows = 3 if narrow() else 2
    fig = Figure(190.0 + s * 12, T("Discretised as it is, the fast loop rings; designed with the delay it is calm, and slower",
                                   "直接离散化的快速环路出现振铃；计入延迟重新设计后平稳，但更慢"),
                 T("Deviation of the output voltage in mV after the load current steps from 2.5 A to 3 A, for three loops; means over each switching period, time in ms",
                   "负载电流由 2.5 A 阶跃到 3 A 后三种环路的输出电压偏差（mV）；每个开关周期的平均值，时间单位 ms"),
                 T("One plot against time for two and a half milliseconds after a load step, with three curves. The analogue loop dips least "
                   "and is back within half a millisecond. The same compensator turned into a difference equation dips about twice as far "
                   "and swings several times around its level before it settles. The loop designed with the delay counted dips furthest, "
                   "overshoots a little, and comes back from above over more than two milliseconds.",
                   "负载阶跃后 2.5 ms 内随时间变化的一幅图，有三条曲线。模拟环路跌落最小，半毫秒内恢复。同一补偿器变成差分方程后跌落约为两倍，"
                   "并在稳定值附近来回摆动数次。计入延迟后设计的环路跌落最深，没有摆动，用两毫秒以上缓慢回到稳定值。"))
    top_y = head(fig, [f"{names[name]}: {mv(v(step[name]['dip']))}" for name in lab.LOOPS], rows)
    plot = Plot(fig, 40, top_y + s * 0.6, 380, 170, (-0.1, 2.5), (-160.0, 60.0))
    plot.grid([-150.0, -100.0, -50.0, 0.0, 50.0], [f"{MINUS}150", f"{MINUS}100", f"{MINUS}50", "0", unit("50", "mV")])
    plot.xticks([0.0, 0.5, 1.0, 1.5, 2.0, 2.5], ["0", "0.5", "1", "1.5", "2", "2.5 ms"])
    for name, cls in (("redesigned", "s3 thick"), ("naive", "s2 thick"), ("analogue", "s1 thick")):
        response = lab.step_response(name)
        points = [(-0.1, 0.0), (0.0, 0.0)] + [(1e3 * t, 1e3 * (value - response["level"])) for t, value in zip(response["time"], response["v_out"]) if t <= 2.5e-3 + 1e-9]
        plot.curve(points, cls)
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", names["analogue"]), ("line", "s2", names["naive"]), ("line", "s3", names["redesigned"])])
    return fig


FIGURES = {
    "k5-timing": fig_timing,
    "k5-delay": fig_delay,
    "k5-sampling": fig_sampling,
    "k5-discrete": fig_discrete,
    "k5-load-step": fig_load_step,
}

INTERACTIVE = {
    "k5-delay": {
        "parameter": {"id": "delay", "kind": "range", "label": lambda: T("Delay in switching periods", "延迟（开关周期数）")},
        "steps": lab.DELAYS, "default": 1.5, "frame": fig_delay, "describe": delay_step,
    },
}
