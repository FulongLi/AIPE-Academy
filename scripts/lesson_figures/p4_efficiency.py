"""Figures of the lesson "Measuring efficiency and loss" (standard library only).

Every figure is a calculation of labs/power-electronics/practice_efficiency.py: a model of a measurement on the
10 kW inverter of the loss lessons. Nothing was measured, no instrument's screen is imitated and nothing is traced.
"""
from __future__ import annotations

import math
from functools import lru_cache

import practice_efficiency as pe
from figure_tools import MU, Figure, Plot, T, both, size, unit, units, v

OUT = "assets/power-electronics/prototype-and-measurement"
PREFIX = "p4-"
PM = "\u00b1"
ETA = "\u03b7"


@lru_cache(maxsize=None)
def lab() -> dict:
    return pe.analyse()


def watts(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f} W"


def percent(value: float, digits: int = 0) -> str:
    return f"{100 * value:.{digits}f} %"


def whisker(fig: Figure, x0: float, x1: float, y: float, cls: str = "ink") -> None:
    """An interval: a line with a cap at each end."""
    cap = units(4.0)
    fig.line(x0, y, x1, y, cls)
    fig.line(x0, y - cap, x0, y + cap, cls)
    fig.line(x1, y - cap, x1, y + cap, cls)


# ----------------------------------------------------------------------------- 1 the key picture

def fig_difference() -> Figure:
    r = lab()
    p_in, p_out, loss = v(r["inverter"]["input_power"]), v(r["inverter"]["output_power"]), v(r["inverter"]["loss"])
    e = r["electrical"]
    u = percent(v(r["inputs"]["u_power"]), 1)
    fig = Figure(420.0, T("The loss is the small difference of two large readings, and their uncertainties do not shrink with it",
                          "损耗是两个大读数之间的小差值，而读数的不确定度并不随之变小"),
                 T(f"Model of a measurement, to scale: input and output power of the inverter in W, each read to {PM} {u}; below, their ends magnified",
                   f"测量的模型，按比例绘制：逆变器的输入功率和输出功率，单位 W，每个读数为 {PM} {u}；下方为两条末端的放大图"),
                 T("Two long horizontal bars of almost equal length, input power and output power, with the loss as a sliver between "
                   "their ends. Below, the ends of the bars are magnified: each carries an uncertainty interval about as wide as "
                   "the gap between them, and the interval of the loss is wider than the loss bar is long on one side.",
                   "两根几乎等长的横条，分别是输入功率和输出功率，损耗只是两条末端之间的一条细缝。下方把末端放大："
                   "每个读数的不确定区间与两者的间隔差不多宽，损耗的不确定区间在一侧比损耗条本身还长。"))
    s = size("small")
    # to scale
    scale = 420.0 / p_in
    y = s * 1.1
    fig.text(6.0, y, T(f"input power {watts(p_in)}", f"输入功率 {watts(p_in)}"), "s")
    fig.fill_rect(6.0, y + s * 0.45, scale * p_in, 9.0, "s1f", 1.0)
    y += s * 1.5 + 9.0 + s * 1.0
    fig.text(6.0, y, T(f"output power {watts(p_out)}", f"输出功率 {watts(p_out)}"), "s")
    fig.text(426.0, y, T(f"loss {watts(loss)}", f"损耗 {watts(loss)}"), "s", "end")
    fig.fill_rect(6.0, y + s * 0.45, scale * p_out, 9.0, "s2f", 1.0)
    fig.rect(6.0 + scale * p_out, y + s * 0.45, scale * loss, 9.0, "accent f")
    y += s * 1.5 + 9.0 + s * 1.6
    # magnified: the last few hundred watts
    fig.text(6.0, y, T("The ends of the bars, magnified", "两条末端的放大图"), "s secf")
    y += s * 1.5
    low, high = p_out - 200.0, p_out + 300.0
    rows = (
        (T(f"input {watts(p_in)} {PM} {watts(v(e['u_input_power']))}", f"输入 {watts(p_in)} {PM} {watts(v(e['u_input_power']))}"), low, p_in, v(e["u_input_power"]), "s1f"),
        (T(f"output {watts(p_out)} {PM} {watts(v(e['u_output_power']))}", f"输出 {watts(p_out)} {PM} {watts(v(e['u_output_power']))}"), low, p_out, v(e["u_output_power"]), "s2f"),
        (T(f"loss {watts(loss)} {PM} {watts(v(e['u_loss']))}", f"损耗 {watts(loss)} {PM} {watts(v(e['u_loss']))}"), p_out, p_in, v(e["u_loss"]), "accent f"),
    )
    top = y
    height = 3 * (s * 1.5 + 9.0 + s * 1.2)
    plot = Plot(fig, 20.0, top, 400.0, height, (low, high), (0.0, 1.0))
    ticks = [p_out - 100.0, p_out, p_out + 100.0, p_out + 200.0]
    for value in ticks:
        fig.line(plot.px(value), top, plot.px(value), top + height, "grid thin")
    y = top + s * 1.2
    for name, start, end, uncertainty, cls in rows:
        fig.text(plot.px(low), y, name, "s")
        if cls.startswith("accent"):
            fig.rect(plot.px(start), y + s * 0.45, plot.px(end) - plot.px(start), 9.0, cls)
        else:
            fig.fill_rect(plot.px(start), y + s * 0.45, plot.px(end) - plot.px(start), 9.0, cls)
        whisker(fig, plot.px(end - uncertainty), plot.px(end + uncertainty), y + s * 0.45 + 4.5)
        y += s * 1.5 + 9.0 + s * 1.2
    plot.xaxis()
    plot.xticks(ticks, [f"{value:.0f}" for value in ticks[:-1]] + [unit(f"{ticks[-1]:.0f}", "W")])
    fig.cursor = s * 1.7
    fig.legend([("box", "s1f", T("input power", "输入功率")), ("box", "s2f", T("output power", "输出功率")), ("box", "accent", T("loss", "损耗")),
                ("line", "ink", T("standard uncertainty", "标准不确定度"))])
    fig.note(T("A calculation with assumed instrument uncertainties that describe no product, not a measurement.",
               "用假设的仪器不确定度算出的结果，不对应任何产品，不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- 2 the instrument (interactive)

EFFICIENCY_TICKS = (0.90, 0.95, 0.98, 0.99, 0.995, 0.999)


def axis_of(efficiency: float) -> float:
    """Place on the efficiency axis: logarithmic in the share that is lost."""
    return -math.log10(1.0 - efficiency)


def instrument_row(u: float) -> dict:
    return next(row for row in lab()["against_instrument"]["rows"] if abs(v(row["u_power"]) - u) < 1e-12)


def instrument_texts(u: float) -> tuple[str, str, str]:
    row = instrument_row(u)
    return (watts(v(row["u_loss"])), percent(v(row["u_loss_relative"])),
            f"{v(lab()['inverter']['efficiency']):.4f} {PM} {v(row['u_efficiency']):.4f}")


def instrument_value(u: float) -> str:
    return f"{100 * u:.2f} %" if u < 0.001 else f"{100 * u:.1f} %"


def fig_instrument(u: float = pe.U_ORDINARY) -> Figure:
    r = lab()
    p_out, efficiency = v(r["inverter"]["output_power"]), v(r["inverter"]["efficiency"])
    heat = v(r["calorimeter"]["u_loss_relative"])
    u_loss, share, eta = instrument_texts(u)
    s = size("small")
    fig = Figure(s * 3.4 + 160.0 + s * 2.0, T("The higher the efficiency, the less two power readings say about the loss",
                                              "效率越高，两个功率读数对损耗能说明的就越少"),
                 T("Model of a measurement: standard uncertainty of the loss in % of the loss, against the efficiency of a 10 kW converter; both axes logarithmic",
                   "测量的模型：损耗的标准不确定度（占损耗的百分比）与 10 kW 变换器效率的关系；两轴均为对数坐标"),
                 T("A straight rising line of the relative uncertainty of the loss against efficiency from 90 to 99.9 percent, for one "
                   "instrument uncertainty. The inverter of the course is marked on it near 99 percent. A dashed horizontal line near "
                   "2 percent shows the loss measured as heat, which does not depend on the efficiency.",
                   "在一种仪器不确定度下，损耗的相对不确定度随效率（90% 到 99.9%）上升的一条直线，上面标出本课程的逆变器（效率约 99%）。"
                   "约 2% 处的水平虚线是用热量测得的损耗，它与效率无关。"), fixed=True)
    plot = Plot(fig, 44, s * 3.4, 380, 160, (1.0, 3.0), (math.log10(0.2), math.log10(2500.0)))
    values = (1.0, 10.0, 100.0, 1000.0)
    plot.grid([math.log10(value) for value in values], ["1", "10", "100", unit("1000", "%")], zero=False)
    for tick in EFFICIENCY_TICKS:
        fig.line(plot.px(axis_of(tick)), plot.y, plot.px(axis_of(tick)), plot.y + plot.h, "grid thin")
    labels = [f"{100 * tick:g}" for tick in EFFICIENCY_TICKS]
    labels[-1] = unit(labels[-1], "%")
    plot.xticks([axis_of(tick) for tick in EFFICIENCY_TICKS], labels)
    plot.xaxis()
    plot.reference(math.log10(100 * heat), None)
    plot.label(3.0, math.log10(100 * heat), T(f"as heat: {percent(heat, 1)}", f"按热量测：{percent(heat, 1)}"), "end", dy=s * 1.1, cls="s secf")
    curve = []
    for k in range(61):
        x = 1.0 + 2.0 * k / 60
        curve.append((x, math.log10(100 * pe.electrical(p_out, 1.0 - 10.0 ** (-x), u)["u_loss_relative"])))
    plot.curve(curve, "s1 thick")
    row = instrument_row(u)
    plot.marker(axis_of(efficiency), math.log10(100 * v(row["u_loss_relative"])), "s1f")
    plot.label(axis_of(efficiency), math.log10(100 * v(row["u_loss_relative"])), T("the inverter", "本逆变器"), "end", dx=-units(7), dy=-s * 0.55)
    fig.text(6.0, s * 1.0, T(f"each reading {PM} {instrument_value(u)}: loss {PM} {u_loss} ({share})",
                             f"每个读数 {PM} {instrument_value(u)}：损耗 {PM} {u_loss}（{share}）"), "s")
    fig.text(6.0, s * 2.35, T(f"efficiency {eta}", f"效率 {eta}"), "s secf")
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("input minus output power", "输入功率减输出功率")), ("dash", "sec", T("the loss measured as heat", "用热量测得的损耗"))])
    return fig


def describe_instrument(u: float) -> dict:
    u_loss, share, eta = instrument_texts(u)
    row = instrument_row(u)
    larger = v(row["u_loss_relative"]) > 1.0
    return {
        "number": 100 * u,
        "value": both(lambda: instrument_value(u)),
        "alt": both(lambda: T(f"Each power reading uncertain by {instrument_value(u)}: the loss of the inverter is uncertain by {u_loss}, "
                              f"{share} of the loss" + (", more than the loss itself" if larger else "") + f". Efficiency {eta}.",
                              f"每个功率读数的不确定度为 {instrument_value(u)}：逆变器损耗的不确定度为 {u_loss}，占损耗的 {share}"
                              + ("，比损耗本身还大" if larger else "") + f"。效率 {eta}。")),
        "readouts": [
            {"label": both(lambda: T("Uncertainty of the loss", "损耗的不确定度")), "value": both(lambda: u_loss)},
            {"label": both(lambda: T("As a share of the loss", "占损耗的比例")), "value": both(lambda: share)},
            {"label": both(lambda: T("Efficiency", "效率")), "value": both(lambda: eta)},
        ],
    }


# ----------------------------------------------------------------------------- 3 the delay between the channels

def fig_phase() -> Figure:
    r = lab()["power_reading"]
    frequency = v(lab()["inverter"]["output_frequency"])
    delay = v(lab()["inputs"]["channel_delay"])
    cases = ((v(r["inductor"]["power_factor"]), v(r["inductor"]["power_error_relative"]), "s2",
              T(f"filter inductor, power factor {v(r['inductor']['power_factor']):.3f}", f"滤波电感，功率因数 {v(r['inductor']['power_factor']):.3f}")),
             (v(r["ac_side"]["power_factor"]), v(r["ac_side"]["power_error_relative"]), "s1",
              T(f"AC side, power factor {v(r['ac_side']['power_factor']):.1f}", f"交流侧，功率因数 {v(r['ac_side']['power_factor']):.1f}")))
    fig = Figure(230.0, T("A delay between the voltage and the current channel matters most where the power factor is low",
                          "电压通道与电流通道之间的延时，在功率因数低的地方影响最大"),
                 T(f"Calculation: error of the power read, in % of that power, against the delay between the channels in {MU}s at {frequency:.0f} Hz; both axes logarithmic",
                   f"计算结果：{frequency:.0f} Hz 下功率读数的误差（占该功率的百分比）与通道间延时（{MU}s）的关系；两轴均为对数坐标"),
                 T("Two parallel rising straight lines of the power error against the delay between the channels from 0.1 to 100 "
                   "microseconds. The line of the filter inductor, whose power factor is near zero, lies about fifty times above "
                   "the line of the inverter's AC side with a power factor of 0.9. Both are marked at 10 microseconds.",
                   "功率误差随通道间延时（0.1 到 100 微秒）上升的两条平行直线。滤波电感的功率因数接近零，它的直线比功率因数为 0.9 的"
                   "逆变器交流侧高出约五十倍。两条线都在 10 微秒处作了标记。"))
    s = size("small")
    plot = Plot(fig, 44, s * 1.0, 380, 160, (-1.0, 2.0), (-3.0, 2.2))
    values = (0.01, 0.1, 1.0, 10.0, 100.0)
    plot.grid([math.log10(value) for value in values], ["0.01", "0.1", "1", "10", unit("100", "%")], zero=False)
    ticks = (0.1, 1.0, 10.0, 100.0)
    for tick in ticks:
        fig.line(plot.px(math.log10(tick)), plot.y, plot.px(math.log10(tick)), plot.y + plot.h, "grid thin")
    plot.xticks([math.log10(tick) for tick in ticks], ["0.1", "1", "10", unit("100", MU + "s")])
    plot.xaxis()
    for factor, at_delay, cls, _ in cases:
        points = [(x, math.log10(100 * pe.power_error(factor, 1e-6 * 10.0 ** x, frequency))) for x in (-1.0, 2.0)]
        plot.curve(points, f"{cls} thick")
        plot.marker(math.log10(1e6 * delay), math.log10(100 * at_delay), f"{cls}f")
    plot.label(math.log10(1e6 * delay), math.log10(100 * cases[0][1]), percent(cases[0][1], 1), "end", dx=-units(7), dy=-s * 0.5, cls="s num")
    plot.label(math.log10(1e6 * delay), math.log10(100 * cases[1][1]), percent(cases[1][1], 2), dx=units(7), dy=s * 1.25, cls="s num")
    fig.cursor = s * 1.6
    fig.legend([("line", cls, name) for _, _, cls, name in cases])
    fig.note(T(f"Marked: a delay of {1e6 * delay:.0f} {MU}s, assumed. On the AC side it misreads {watts(v(r['ac_side']['power_error']))} of the 10 kW. "
               "A calculation at the fundamental, not a measurement.",
               f"标记处：假设的 {1e6 * delay:.0f} {MU}s 延时。在交流侧，它使 10 kW 的读数偏差 {watts(v(r['ac_side']['power_error']))}。"
               "这是基波下的计算结果，不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- 4 the loss as heat

def fig_heat() -> Figure:
    h = lab()["heat_sink"]
    resistance, loss, rise = v(h["resistance"]), v(h["loss"]), v(h["rise"])
    spread = v(h["u_resistance"])
    fig = Figure(230.0, T("A temperature rise measures the loss itself, so its uncertainty is a share of the loss",
                          "温升测量的是损耗本身，所以它的不确定度只是损耗的一个比例"),
                 T(f"Model of a measurement: rise of the heat sink above ambient in K against the loss it carries in W; {resistance:.1f} K/W known to {PM} {percent(spread)}",
                   f"测量的模型：散热器相对环境的温升（K）与它带走的损耗（W）的关系；热阻 {resistance:.1f} K/W，已知到 {PM} {percent(spread)}"),
                 T("A straight line through the origin of the heat sink's temperature rise against the loss it carries, with a narrow "
                   "band for the uncertainty of its thermal resistance. Dashed lines lead from the rise that is read, near 73 "
                   "kelvin, to the loss it stands for, near 61 watts.",
                   "散热器温升随所带损耗变化的一条过原点的直线，周围有一条窄带表示热阻的不确定度。虚线从读到的温升（约 73 K）引到它所对应的损耗（约 61 W）。"))
    s = size("small")
    plot = Plot(fig, 44, s * 1.0, 380, 160, (0.0, 80.0), (0.0, 100.0))
    upper = [(0.0, 0.0), (80.0, 80.0 * resistance * (1.0 + spread))]
    lower = [(80.0, 80.0 * resistance * (1.0 - spread)), (0.0, 0.0)]
    fig.polygon([(plot.px(a), plot.py(b)) for a, b in upper + lower], "t1")
    plot.grid([0.0, 25.0, 50.0, 75.0, 100.0], ["0", "25", "50", "75", unit("100", "K")])
    plot.xaxis()
    plot.xticks([0.0, 20.0, 40.0, 60.0, 80.0], ["0", "20", "40", "60", unit("80", "W")])
    fig.line(plot.px(0.0), plot.py(rise), plot.px(loss), plot.py(rise), "sec dash")
    fig.line(plot.px(loss), plot.py(rise), plot.px(loss), plot.py(0.0), "sec dash")
    plot.curve([(0.0, 0.0), (80.0, 80.0 * resistance)], "s1 thick")
    plot.marker(loss, rise, "s1f")
    plot.label(1.5, 90.0, T(f"{rise:.1f} K read: {watts(loss)} {PM} {watts(v(h['u_loss']))}", f"读到 {rise:.1f} K：{watts(loss)} {PM} {watts(v(h['u_loss']))}"), dy=s * 0.35)
    fig.cursor = s * 1.2
    fig.note(T(f"The heat sink carries the loss of the six switch positions only, {watts(loss)} of the {watts(v(lab()['inverter']['loss']))}. "
               f"The band of {PM} {percent(spread)} around the line is hardly wider than the line. Assumed calibration and sensors, not a measurement.",
               f"散热器只带走六个开关位置的损耗，即 {watts(v(lab()['inverter']['loss']))} 中的 {watts(loss)}。"
               f"直线周围 {PM} {percent(spread)} 的带几乎不比线本身宽。校准和传感器均为假设值，不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- 5 waiting

def fig_waiting() -> Figure:
    h = lab()["heat_sink"]
    tau, rise = v(h["waiting"]["time_constant"]), v(h["rise"])
    rows = h["read_too_early"]
    last = v(rows[-1]["time"])
    fig = Figure(230.0, T("Read too early, the heat sink reports too little loss", "读得太早，散热器报出的损耗偏小"),
                 T(f"Model: rise of the heat sink in K against the time in s after the loss is switched on; above, the loss in W that a reading at that time reports",
                   "模型：接通损耗后散热器温升（K）随时间（s）的变化；上方为在该时刻读数所报出的损耗（W）"),
                 T("A curve of the heat sink's temperature rise that climbs steeply at first and flattens towards a dashed final value "
                   "near 73 kelvin. It is marked at one to six time constants of 150 seconds; above the first five marks stands the loss "
                   "a reading at that time would report, from 38 watts after one time constant to 60 watts after five.",
                   "散热器温升曲线，起初上升很快，随后趋平，接近约 73 K 的最终值（虚线）。曲线在 150 秒时间常数的一到六倍处作了标记；"
                   "前五个标记上方是此时读数所报出的损耗，从一个时间常数后的 38 W 到五个时间常数后的 60 W。"))
    s = size("small")
    plot = Plot(fig, 44, s * 1.0, 380, 160, (0.0, last), (0.0, 105.0))
    plot.grid([0.0, 25.0, 50.0, 75.0], ["0", "25", "50", unit("75", "K")])
    plot.xaxis()
    times = [v(row["time"]) for row in rows]
    for time in times:
        fig.line(plot.px(time), plot.py(0.0), plot.px(time), plot.py(84.0), "grid thin")
    plot.xticks([0.0] + times, ["0"] + [f"{time:.0f}" for time in times[:-1]] + [unit(f"{times[-1]:.0f}", "s")])
    plot.reference(rise, None)
    plot.curve([(last * k / 120, rise * pe.settled_share(last * k / 120, tau)) for k in range(121)], "s1 thick")
    for row in rows:
        time = v(row["time"])
        plot.marker(time, v(row["rise"]), "s1f")
        if time < last:
            plot.label(time, 92.0, f"{v(row['apparent_loss']):.1f}", "middle", dy=s * 0.35, cls="s num")
        else:
            plot.label(time, 92.0, "W", "end", dy=s * 0.35, cls="s secf")
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T("rise of the heat sink", "散热器温升")), ("dash", "sec", T(f"final rise {rise:.1f} K, which stands for {watts(v(h['loss']))}", f"最终温升 {rise:.1f} K，对应 {watts(v(h['loss']))}"))])
    fig.note(T(f"One time constant of {tau:.0f} s from the thermal lessons, an assumed value. A model, not a measurement.",
               f"采用热设计各课中的单一时间常数 {tau:.0f} s（假设值）。这是模型，不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- 6 the methods side by side

def fig_compare() -> Figure:
    r = lab()
    loss, efficiency = v(r["inverter"]["loss"]), v(r["inverter"]["efficiency"])
    first, second, third = r["comparison"]
    names = (
        T(f"two readings of {PM} {percent(v(r['inputs']['u_power']), 1)}", f"两个 {PM} {percent(v(r['inputs']['u_power']), 1)} 的读数"),
        T(f"two readings of {PM} {percent(v(r['assumed']['u_precise']), 1)}", f"两个 {PM} {percent(v(r['assumed']['u_precise']), 1)} 的读数"),
        T("heat carried by the coolant", "冷却液带走的热量"),
    )
    fig = Figure(330.0, T(f"As a difference the loss is known to {percent(v(first['u_loss_relative']))} or {percent(v(second['u_loss_relative']))}; "
                          f"as heat, to {percent(v(third['u_loss_relative']))}",
                          f"按差值测，损耗的不确定度为 {percent(v(first['u_loss_relative']))} 或 {percent(v(second['u_loss_relative']))}；"
                          f"按热量测，为 {percent(v(third['u_loss_relative']))}"),
                 T("Model of three measurements of the same inverter: the loss in W with its standard uncertainty, and the efficiency that follows",
                   "同一台逆变器三种测量方式的模型：损耗（W）及其标准不确定度，以及由此得到的效率"),
                 T("Three intervals on an axis of loss in watts, all centred on about 96 watts. The interval of two ordinary power "
                   "readings reaches from about 25 to 167 watts, that of two precise readings from about 81 to 110 watts, and that "
                   "of the heat carried by a coolant is only a few watts wide.",
                   "损耗（W）坐标轴上的三个区间，中心都在约 96 W。两个普通功率读数的区间从约 25 W 到 167 W，两个精密读数的区间从约 81 W 到 110 W，"
                   "由冷却液带走的热量得到的区间只有几瓦宽。"))
    s = size("small")
    step = s * 3.9 + 8.0
    drop = s * 2.35 + 4.0                         # from the first label line down to the interval, clear of the second
    height = 3 * step + s * 0.4
    plot = Plot(fig, 20.0, s * 0.6, 400.0, height, (0.0, 200.0), (0.0, 1.0))
    ticks = [0.0, 50.0, 100.0, 150.0, 200.0]
    for value in ticks:
        fig.line(plot.px(value), plot.y, plot.px(value), plot.y + height, "grid thin")
    y = plot.y + s * 1.3
    for name, row, cls in zip(names, (first, second, third), ("s1", "s2", "s3")):
        u_loss, u_eta = v(row["u_loss"]), v(row["u_efficiency"])
        fig.text(plot.px(0.0) + units(3), y, T(f"{name}: {watts(loss)} {PM} {watts(u_loss)}", f"{name}：{watts(loss)} {PM} {watts(u_loss)}"), "s")
        fig.text(plot.px(0.0) + units(3), y + s * 1.35, T(f"efficiency {efficiency:.4f} {PM} {u_eta:.4f}", f"效率 {efficiency:.4f} {PM} {u_eta:.4f}"), "s secf")
        whisker(fig, plot.px(loss - u_loss), plot.px(loss + u_loss), y + drop, f"{cls} thick")
        fig.dot(plot.px(loss), y + drop, f"{cls}f")
        y += step
    plot.xaxis()
    plot.xticks(ticks, ["0", "50", "100", "150", unit("200", "W")])
    fig.cursor = s * 1.2
    fig.note(T(f"Each interval is centred on the loss of the model, {watts(loss)}. Assumed instruments, flow and sensors that describe no product; not a measurement.",
               f"每个区间都以模型中的损耗 {watts(loss)} 为中心。仪器、流量和传感器均为假设值，不对应任何产品；不是测量值。"))
    return fig


FIGURES = {
    "p4-difference": fig_difference,
    "p4-instrument": fig_instrument,
    "p4-phase": fig_phase,
    "p4-heat": fig_heat,
    "p4-waiting": fig_waiting,
    "p4-compare": fig_compare,
}

INTERACTIVE = {
    "p4-instrument": {
        "parameter": {"id": "instrument-uncertainty", "kind": "range", "label": lambda: T("Uncertainty of each power reading", "每个功率读数的不确定度")},
        "steps": pe.INSTRUMENT_STEPS,
        "default": pe.U_ORDINARY,
        "frame": fig_instrument,
        "describe": describe_instrument,
    },
}
