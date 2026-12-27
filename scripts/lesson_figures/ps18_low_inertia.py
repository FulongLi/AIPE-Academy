"""Figures of the lesson "Converter-dominated grids: less inertia, less fault current" (Power Systems, lesson 18),
drawn from labs/power-systems/ps_low_inertia.py. The island is that of the course network, an assumed design that
describes no real site; every plot is a calculation on it, none is a measurement. The single-line diagram is drawn
with the schematic kit, the loop of converter and grid impedance with the block-diagram kit."""
from __future__ import annotations

import functools
import math

import network_design as nd
import ps_low_inertia as lab
from figure_tools import MINUS, OMEGA, BlockDiagram, Figure, Plot, Schematic, T, both, num, size, sym, unit, units, v
from figure_style import text_width

OUT = "assets/power-systems/modern-grids"
PREFIX = "ps18-"
DEFAULT_SHARE = 0.5                # the step the plain interactive figure shows
WINDOW = (-0.3, 3.0)               # s shown in the plot against time
SHOWN = (0.0, 0.5, 0.8)            # shares whose curves the key picture draws
SHARE_RANGE = (-5.0, 95.0)         # per cent, in every plot against the share
RATE_TICKS = (5.0, 15.0, 45.0)   # Hz/s, on the logarithmic axis of the interactive figure
KVA = nd.G_RATING / 1e3


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


def row(share: float) -> dict:
    return next(item for item in result()["rows"] if v(item["share"]) == share)


@functools.lru_cache(maxsize=None)
def trace(share: float, fast: bool = False) -> list[tuple[float, float]]:
    """(time, frequency) of the load step, from just before it to the end of the window."""
    run = lab.simulate(share, fast=fast)
    keep = [k for k, t in enumerate(run["time"]) if t <= WINDOW[1] + 1e-9][::5]
    return [(WINDOW[0], nd.FREQUENCY)] + [(run["time"][k], run["frequency"][k]) for k in keep]


def pct(share: float) -> str:
    return f"{share * 100:.0f} %"


def hz(value: float, digits: int = 2) -> str:
    return num(value, digits, "Hz")


def share_ticks(plot: Plot, labels: bool = True) -> None:
    if labels:
        plot.xticks([0, 30, 60, 90], ["0", "30", "60", unit("90", "%")])
    plot.xaxis()


def kw(value: float) -> str:
    return f"{value / 1e3:.0f} kW"


def beyond_the_machines(item: dict) -> str:
    """What a figure says of the results with governors alone at high shares: the linear model asks the machines for
    more than their rated power, so these are no states the island could reach."""
    case, share = item["machines_only"], pct(v(item["share"]))
    rated, settled, peak = (f"{v(case[key]) / 1e3:.{digits}f}" for key, digits in (("machine_rated_power", 0), ("settled_machine_power", 0), ("highest_machine_power", 1)))
    return T(f"With governors alone, from {share} upwards the lowest points are what the linear model gives, not states this island could reach: its machines would be "
             f"at their limit first. At {share} they are rated {rated} kW and would be asked for {settled} kW settled and {peak} kW at the peak.",
             f"只靠调速器时，占比 {share} 及以上的最低点是线性模型给出的数值，不是这个孤岛能够到达的状态：它的同步电机会先到达出力极限。"
             f"占比 {share} 时它们的额定功率为 {rated} kW，稳态却要出 {settled} kW，峰值要出 {peak} kW。")


# ----------------------------------------------------------------------------- key picture: the same step, fewer machines

def fig_step() -> Figure:
    rows = [row(share) for share in SHOWN]
    last = rows[-1]
    fig = Figure(214, T("The same load step with fewer machines: the frequency falls faster and deeper, unless something else answers quickly",
                        "同样的负载阶跃，同步电机少了：频率下降得更快、更深，除非另有电源快速响应"),
                 T(f"Frequency in Hz against time in s after a load step of {kw(nd.ISLAND_STEP)} on the island, for three shares of its rating behind converters. "
                   "The model has no protection and no limits. A simulation on assumed data, not a measurement",
                   f"孤岛上 {kw(nd.ISLAND_STEP)} 负载阶跃之后，频率（Hz）随时间（s）的变化，对应三种变换器容量占比。模型中没有保护，也没有限幅。"
                   "基于假设数据的仿真结果，不是测量值"),
                 T("Three curves of frequency against time that leave 50 hertz at the load step, pass a lowest point at the same moment and settle below 50 hertz. "
                   + " ".join(f"With {pct(v(item['share']))} of the rating behind converters the frequency falls at first at {abs(v(item['first_rate'])):.2f} hertz per second "
                              f"and is lowest at {v(item['machines_only']['lowest_frequency']):.2f} hertz." for item in rows)
                   + f" A dashed curve for {pct(v(last['share']))} with a fast response of the converters leaves 50 hertz too: it falls to "
                     f"{v(last['fast_response']['lowest_frequency']):.2f} hertz and settles at {v(last['fast_response']['steady_frequency']):.2f} hertz.",
                   "三条频率随时间变化的曲线，在负载阶跃时离开 50 赫兹，在同一时刻经过最低点，最后稳定在 50 赫兹以下。"
                   + "".join(f"变换器占容量的 {pct(v(item['share']))} 时，频率起初以每秒 {abs(v(item['first_rate'])):.2f} 赫兹下降，最低为 "
                             f"{v(item['machines_only']['lowest_frequency']):.2f} 赫兹。" for item in rows)
                   + f"一条虚线表示占比 {pct(v(last['share']))} 且变换器快速响应的情形，它也离开 50 赫兹：降到 {v(last['fast_response']['lowest_frequency']):.2f} 赫兹，"
                     f"最后稳定在 {v(last['fast_response']['steady_frequency']):.2f} 赫兹。"))
    plot = Plot(fig, 44, 8, 384, 184, WINDOW, (44.5, 50.4))
    plot.grid([45, 46, 47, 48, 49, 50], ["45", "46", "47", "48", "49", unit("50", "Hz")], zero=False)
    plot.curve(trace(SHOWN[-1], True), "s3 dash")
    for share, cls in zip(SHOWN, ("s1", "s2", "s3")):
        plot.curve(trace(share), f"{cls} thick")
        item = row(share)["machines_only"]
        plot.marker(v(item["time_of_lowest"]), v(item["lowest_frequency"]), f"{cls}f")
    plot.xticks([0, 1, 2, 3], ["0", "1", "2", unit("3", "s")])
    plot.xaxis()
    fig.cursor = size("small") * 0.4
    entries = [("line", cls, T(f"{pct(v(item['share']))} converters: {num(v(item['first_rate']), 2, 'Hz/s')}, lowest {hz(v(item['machines_only']['lowest_frequency']))}",
                               f"变换器占 {pct(v(item['share']))}：{num(v(item['first_rate']), 2, 'Hz/s')}，最低 {hz(v(item['machines_only']['lowest_frequency']))}"))
               for item, cls in zip(rows, ("s1", "s2", "s3"))]
    entries.append(("dash", "s3", T(f"{pct(v(last['share']))}, the converters answer too: lowest {hz(v(last['fast_response']['lowest_frequency']))}",
                                    f"占 {pct(v(last['share']))}，变换器也参与响应：最低 {hz(v(last['fast_response']['lowest_frequency']))}")))
    fig.legend(entries)
    fig.note(beyond_the_machines(row(0.5)))
    return fig


# ----------------------------------------------------------------------------- the model: one rating, two kinds of source

def fig_island() -> Figure:
    island = result()["island"]
    machine, converter = v(island["machine_fault_current"]), v(island["converter_fault_current"])
    s = sym("s")
    fig = Figure(230, T("The island keeps its rating and its load; a share of the rating moves from the machine to converters",
                        "孤岛的容量和负载不变；其中一部分容量从同步电机换成变换器"),
                 T(f"Single-line diagram of the island at bus 2: the rating of {KVA:.0f} kVA divided between synchronous machine and grid-following converters "
                   "by the share s. A model with assumed parameters; it describes no real system",
                   f"母线 2 处孤岛的单线图：{KVA:.0f} kVA 的容量按占比 s 分给同步电机和跟网型变换器。参数为假设值的模型，不代表任何实际系统"),
                 T(f"A single-line diagram. From the busbar of bus 2 at 400 volts hang three things: a synchronous machine with the share one minus s of the "
                   f"{KVA:.0f} kilovolt-amperes, a converter with the share s, and the load of {kw(nd.ISLAND_LOAD)} with its step of {kw(nd.ISLAND_STEP)}.",
                   f"一幅单线图。400 伏的母线 2 下面挂着三样东西：占 {KVA:.0f} 千伏安中 1 减 s 份额的同步电机、占份额 s 的变换器，"
                   f"以及 {kw(nd.ISLAND_LOAD)} 的负载和它 {kw(nd.ISLAND_STEP)} 的阶跃。"))
    sch = Schematic(fig, y=24)
    bar = sch.bus((2, 2), 22, label=T("bus 2", "母线 2"), value="400 V")
    machine_part = sch.part("machine", (6, 5), inside="G", label=T("machines", "同步电机"), value=f"(1 {MINUS} " + s + f") × {KVA:.0f} kVA", side="below")
    sch.wire(bar.point(4), machine_part.pin("t"))
    conv = sch.part("converter", (13, 6), inside=("3~", "="), open_pins=("b",), label=T("converters", "变换器"), value=s + f" × {KVA:.0f} kVA", side="below")
    sch.wire(bar.point(11), conv.pin("a"))
    sch.part("load", bar.point(18), label=T("load", "负载"), value=f"{kw(nd.ISLAND_LOAD)} + {kw(nd.ISLAND_STEP)}", side="below")
    sch.draw()
    fig.note(T(f"For the whole {KVA:.0f} kVA: as machine an inertia constant of {nd.G_INERTIA_CONSTANT:.1f} s and {machine:.0f} A into a fault at bus 2; as converters "
               f"no inertia and {converter:.1f} A, the assumed limit of {nd.CONVERTER_CURRENT_LIMIT:.1f} times the rated {v(island['rated_current']):.1f} A. "
               "Each kind gives its share of these.",
               f"按全部 {KVA:.0f} kVA 计：作为同步电机，惯性常数为 {nd.G_INERTIA_CONSTANT:.1f} s，母线 2 短路时提供 {machine:.0f} A；作为变换器，没有惯量，"
               f"提供 {converter:.1f} A，即假设的限值：额定电流 {v(island['rated_current']):.1f} A 的 {nd.CONVERTER_CURRENT_LIMIT:.1f} 倍。两类电源各按自己的份额提供。"))
    return fig


# ----------------------------------------------------------------------------- the share of converters (interactive)

def readouts(share: float) -> list[tuple[tuple[str, str], str]]:
    item = row(share)
    return [(("Inertia constant", "惯性常数"), f"{v(item['inertia_constant']):.2f} s"),
            (("First rate of change", "初始频率变化率"), num(v(item["first_rate"]), 2, "Hz/s")),
            (("Fault current at bus 2", "母线 2 的短路电流"), f"{v(item['fault_current']):.0f} A")]


def fig_share(share: float | None = None) -> Figure:
    share = DEFAULT_SHARE if share is None else share
    rows = result()["rows"]
    values = [value for _, value in readouts(share)]
    st, s = size("text"), size("small")
    panel, gap, top = 62.0, 22.0, 8.0
    plots_end = top + 3 * panel + 2 * gap
    height = plots_end + s * 1.9 + st * 1.5 * 3 + 4.0
    fig = Figure(height, T("Inertia and fault current fall in a straight line with the share of converters; the first rate of change of frequency grows ever faster",
                           "惯量和短路电流随变换器占比沿直线下降；初始频率变化率则越来越快地增大"),
                 T(f"Against the share of the rating behind converters in %: the inertia constant in s on {KVA:.0f} kVA, the first rate of change of frequency after a step of "
                   f"{kw(nd.ISLAND_STEP)} in Hz/s as a magnitude on a logarithmic scale, and the fault current at bus 2 in A (RMS, first cycles). "
                   "Calculated from assumed data, not measured",
                   f"横轴为变换器占容量的百分比。自上而下：以 {KVA:.0f} kVA 为基准的惯性常数，单位 s；{kw(nd.ISLAND_STEP)} 阶跃后初始频率变化率的大小，单位 Hz/s，对数坐标；"
                   "母线 2 的短路电流，单位 A，有效值，最初几个周波。由假设数据计算，不是测量值"),
                 T(f"Three plots one above the other against the share of converters, each with a marker at {pct(share)}. The inertia constant falls in a straight line; "
                   f"at the marker it is {values[0]}. The first rate of change of frequency rises along a curve that grows steeper; at the marker it is {values[1]}. "
                   f"The fault current falls in a straight line; at the marker it is {values[2]}.",
                   f"三幅上下排列的图，横轴都是变换器占比，在 {pct(share)} 处各有一个标记。惯性常数沿直线下降，标记处为 {values[0]}。"
                   f"初始频率变化率沿一条越来越陡的曲线上升，标记处为 {values[1]}。短路电流沿直线下降，标记处为 {values[2]}。"), fixed=True)
    item = row(share)
    points = lambda key, scale=lambda x: x: [(v(r["share"]) * 100.0, scale(v(r[key]))) for r in rows]
    log = lambda x: math.log10(abs(x))
    panels = [
        ((0.0, 1.1), [0.0, 0.5, 1.0], ["0", "0.5", unit("1.0", "s")], "inertia_constant", lambda x: x, "s1"),
        ((log(3.5), log(62.0)), [log(x) for x in RATE_TICKS], [f"{x:.0f}" for x in RATE_TICKS[:-1]] + [unit(f"{RATE_TICKS[-1]:.0f}", "Hz/s")], "first_rate", log, "s2"),
        ((0.0, 700.0), [0.0, 300.0, 600.0], ["0", "300", unit("600", "A")], "fault_current", lambda x: x, "s3"),
    ]
    for k, (yr, ticks, labels, key, scale, cls) in enumerate(panels):
        plot = Plot(fig, 44, top + k * (panel + gap), 384, panel, SHARE_RANGE, yr)
        plot.grid(ticks, labels, zero=False)
        fig.line(plot.px(share * 100.0), plot.y, plot.px(share * 100.0), plot.y + plot.h, "sec dash thin")
        plot.curve(points(key, scale), f"{cls} thick")
        plot.marker(share * 100.0, scale(v(item[key])), f"{cls}f")
        share_ticks(plot, labels=k == 2)
    lines = [T(f"converters {pct(share)}: inertia constant {values[0]}", f"变换器占 {pct(share)}：惯性常数 {values[0]}"),
             T(f"first rate of change: {values[1]}", f"初始频率变化率：{values[1]}"),
             T(f"fault current at bus 2: {values[2]}", f"母线 2 的短路电流：{values[2]}")]
    y = plots_end + s * 1.9
    for text in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, text, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", "s1", T("inertia constant", "惯性常数")), ("line", "s2", T("first rate of change of frequency", "初始频率变化率")),
                ("line", "s3", T("fault current", "短路电流"))])
    return fig


def share_step(share: float) -> dict:
    values = readouts(share)
    name = pct(share)
    return {
        "number": round(share * 100.0),
        "value": both(lambda: name),
        "alt": both(lambda: T(f"With {name} of the rating behind converters the inertia constant of the island is {values[0][1]}, the frequency starts to fall at "
                              f"{values[1][1]} after the load step, and a fault at bus 2 draws {values[2][1]}.",
                              f"变换器占容量的 {name} 时，孤岛的惯性常数为 {values[0][1]}，负载阶跃后频率起初以 {values[1][1]} 的速率下降，母线 2 短路时的电流为 {values[2][1]}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: value)} for label, value in values],
    }


# ----------------------------------------------------------------------------- the lowest point, with and without a fast response

def fig_lowest() -> Figure:
    rows = result()["rows"]
    first, half, last = rows[0], row(0.5), rows[-1]
    lag = nd.G_GOVERNOR_LAG
    fig = Figure(206, T("With governors alone the lowest point sinks ever faster as machines leave; a fast response of the converters holds it",
                        "只靠调速器时，同步电机越少，最低点下沉得越快；变换器的快速响应能把它托住"),
                 T(f"Lowest frequency in Hz after the load step of {kw(nd.ISLAND_STEP)} against the share of the rating behind converters, in per cent: the governors of the machines "
                   f"alone, and with the converters' droop of {nd.CONVERTER_DROOP * 100:.0f} % without a lag. A linear model without limits. Simulated on assumed data, not measured",
                   f"{kw(nd.ISLAND_STEP)} 负载阶跃后的最低频率（Hz）与变换器占容量比例（%）的关系：只有同步电机的调速器响应，以及变换器再加上 "
                   f"{nd.CONVERTER_DROOP * 100:.0f} % 的无滞后下垂。线性模型，没有限幅。由假设数据仿真，不是测量值"),
                 T(f"Two curves of the lowest frequency against the share of converters. With governors alone the curve falls from "
                   f"{v(first['machines_only']['lowest_frequency']):.2f} hertz without converters through {v(half['machines_only']['lowest_frequency']):.2f} hertz at 50 per cent to "
                   f"{v(last['machines_only']['lowest_frequency']):.2f} hertz at 90 per cent. With a fast response of the converters it rises slightly, from "
                   f"{v(first['fast_response']['lowest_frequency']):.2f} to {v(last['fast_response']['lowest_frequency']):.2f} hertz.",
                   f"两条最低频率随变换器占比变化的曲线。只靠调速器时，曲线从没有变换器时的 {v(first['machines_only']['lowest_frequency']):.2f} 赫兹，经过占比 50% 时的 "
                   f"{v(half['machines_only']['lowest_frequency']):.2f} 赫兹，降到占比 90% 时的 {v(last['machines_only']['lowest_frequency']):.2f} 赫兹。"
                   f"变换器快速响应时，曲线略有上升，从 {v(first['fast_response']['lowest_frequency']):.2f} 赫兹到 {v(last['fast_response']['lowest_frequency']):.2f} 赫兹。"))
    plot = Plot(fig, 44, 8, 384, 176, SHARE_RANGE, (38.5, 50.6))
    plot.grid([40, 42, 44, 46, 48, 50], ["40", "42", "44", "46", "48", unit("50", "Hz")], zero=False)
    for key, cls in (("machines_only", "s1"), ("fast_response", "s2")):
        points = [(v(r["share"]) * 100.0, v(r[key]["lowest_frequency"])) for r in rows]
        plot.curve(points, f"{cls} thick")
        for x, y in points:
            plot.marker(x, y, f"{cls}f")
    share_ticks(plot)
    fig.cursor = size("small") * 0.4
    fig.legend([("line", "s1", T(f"governors alone: {hz(v(first['machines_only']['lowest_frequency']))} to {hz(v(last['machines_only']['lowest_frequency']))}",
                                 f"只靠调速器：{hz(v(first['machines_only']['lowest_frequency']))} 到 {hz(v(last['machines_only']['lowest_frequency']))}")),
                ("line", "s2", T(f"converters answer too: {hz(v(first['fast_response']['lowest_frequency']))} to {hz(v(last['fast_response']['lowest_frequency']))}",
                                 f"变换器也参与响应：{hz(v(first['fast_response']['lowest_frequency']))} 到 {hz(v(last['fast_response']['lowest_frequency']))}"))])
    fig.note(T(f"At the first rate the frequency loses 1 Hz in {v(first['time_to_fall_at_first_rate']):.2f} s without converters, in "
               f"{v(half['time_to_fall_at_first_rate']):.2f} s at {pct(0.5)} and in {v(last['time_to_fall_at_first_rate']):.3f} s at {pct(0.9)}; the governor lag is {lag:.1f} s.",
               f"按初始变化率，频率下降 1 Hz 需要：没有变换器时 {v(first['time_to_fall_at_first_rate']):.2f} s，占比 {pct(0.5)} 时 "
               f"{v(half['time_to_fall_at_first_rate']):.2f} s，占比 {pct(0.9)} 时 {v(last['time_to_fall_at_first_rate']):.3f} s；调速器滞后为 {lag:.1f} s。"))
    fig.note(beyond_the_machines(half))
    return fig


# ----------------------------------------------------------------------------- a converter against the grid impedance

def fig_loop() -> Figure:
    first, half, last = result()["rows"][0], row(0.5), result()["rows"][-1]
    ohm = lambda item: f"{v(item['grid_reactance']):.2f} {OMEGA}"
    zg, zc = sym("Z", "g"), sym("Z", "c")
    fig = Figure(190, T("Converter and grid form a loop: the grid impedance turns current into voltage, and the converter's control answers that voltage with current",
                        "变换器与电网构成一个环路：电网阻抗把电流变成电压，变换器的控制又用电流回应这个电压"),
                 T("Block diagram for small changes at the terminals of a converter: its current, the grid impedance, the voltage, and the converter's own impedance on "
                   "the way back. A diagram of the principle; the reactances in the note are calculated from assumed data, not measured",
                   "变换器端口小信号变化的框图：变换器的电流、电网阻抗、端口电压，以及反馈通道上变换器自身的阻抗。这是原理图；图注中的电抗由假设数据计算，不是测量值"),
                 T("A block diagram from left to right. The current the converter is set to give enters a summing junction. A block for the grid impedance turns the "
                   "current into the voltage at the terminals. The voltage returns through a block for one over the impedance of the converter and is subtracted "
                   "at the junction. The gain round the loop is the grid impedance over the converter impedance.",
                   "一幅从左到右的框图。变换器按给定值输出的电流进入一个求和点。表示电网阻抗的方框把电流变成端口电压。"
                   "电压经过表示变换器阻抗倒数的方框返回，在求和点被减去。环路的增益等于电网阻抗除以变换器阻抗。"))
    bd = BlockDiagram(fig, y=70)
    bd.signal(sym("i", "set"))
    junction = bd.sum(below=MINUS)
    bd.block(zg, T("grid impedance", "电网阻抗"), accent=True)
    bd.signal(sym("v"))
    bd.feedback(to=junction, via=[("1/" + zc, T("converter", "变换器"))], label=T("loop gain: ", "环路增益：") + zg + "/" + zc)
    bd.draw()
    fig.note(T(f"What the machines leave behind bus 2 at {nd.FREQUENCY:.0f} Hz is their subtransient reactance: {ohm(first)} without converters, {ohm(half)} at "
               f"{pct(0.5)} and {ohm(last)} at {pct(0.9)}. The impedance of the converter is not computed: the design holds no filter and no controller for it.",
               f"同步电机在母线 2 后面留下的是它们在 {nd.FREQUENCY:.0f} Hz 下的次暂态电抗：没有变换器时 {ohm(first)}，占比 {pct(0.5)} 时 {ohm(half)}，"
               f"占比 {pct(0.9)} 时 {ohm(last)}。变换器的阻抗没有计算：课程设计中没有它的滤波器和控制器参数。"))
    return fig


# ----------------------------------------------------------------------------- what gives it back

def fig_remedies() -> Figure:
    columns = [T("grid-forming|converter", "构网型|变换器"), T("synchronous|condenser", "同步|调相机"), T("fast|reserve", "快速|备用")]
    # full: gives it; part: within a limit (the half mark); none: does not. A grid-forming converter is a voltage source
    # only up to its current limit, and a fast reserve gives power only as long as its energy lasts.
    table = [(T("inertia", "惯量"), ("part", "full", "none")),
             (T("fault|current", "短路电流"), ("part", "full", "none")),
             (T("voltage|source", "电压源"), ("part", "full", "none")),
             (T("lasting|power", "持续功率"), ("part", "none", "part"))]
    s = size("small")
    step = s * 1.3
    left = 6.0 + max(text_width(line, "small") for name, _ in table for line in name.split("|")) + units(10)
    width = (436.0 - left) / 3.0
    head = step * 2.4
    row_height = step * 2.5
    radius = units(6.5)
    height = head + 4 * row_height + step * 5.2
    fig = Figure(height, T("Three ways to give back what left with the machines, and none gives back all of it",
                           "补回随同步电机离开的东西有三种办法，没有哪一种能全部补回"),
                 T("What a grid-forming converter, a synchronous condenser and a fast reserve each give to the system. A chart of the principle with no assumed "
                   "values; it is not computed and not a measurement",
                   "构网型变换器、同步调相机和快速备用各自能给系统什么。这是原理图，没有假设数值；没有计算，也不是测量值"),
                 T("A chart with four rows and three columns. Inertia: a grid-forming converter gives it within its limits, a synchronous condenser gives it, a fast "
                   "reserve does not. Fault current: the same. A voltage source behind an impedance: the converter within its current limit, the condenser gives it, "
                   "the reserve does not. Lasting power: the converter within its limits, the condenser not, the reserve within its energy.",
                   "一张四行三列的图表。惯量：构网型变换器在自身限度内提供，同步调相机提供，快速备用不提供。短路电流：同上。"
                   "阻抗后面的电压源：变换器在电流限值以内提供，调相机提供，快速备用不提供。持续功率：变换器在自身限度内提供，调相机不提供，快速备用在自身能量的限度内提供。"))

    def mark(x: float, y: float, kind: str) -> None:
        if kind == "full":
            fig.disc(x, y, radius, "s1f")
        else:
            fig.circle(x, y, radius, "sec")
            if kind == "part":
                fig.disc(x, y, radius * 0.5, "s1f")

    for k, name in enumerate(columns):
        for j, line in enumerate(name.split("|")):
            fig.text(left + (k + 0.5) * width, step * (j + 1), line, "s", "middle")
    for j, (name, marks) in enumerate(table):
        top = head + j * row_height
        fig.line(6.0, top, 436.0, top, "grid thin")
        lines = name.split("|")
        for i, line in enumerate(lines):
            fig.text(6.0, top + row_height / 2 + s * 0.35 + (i - (len(lines) - 1) / 2) * step, line, "s")
        for k, kind in enumerate(marks):
            mark(left + (k + 0.5) * width, top + row_height / 2, kind)
    foot = head + 4 * row_height
    fig.line(6.0, foot, 436.0, foot, "grid thin")
    for i, (kind, text) in enumerate((("full", T("gives it", "能提供")),
                                      ("part", T("within a limit of current or energy", "在限度内提供：受电流或能量的限制")),
                                      ("none", T("does not give it", "不提供")))):
        y = foot + step * (1.25 * i + 1.3)
        mark(6.0 + radius, y - s * 0.32, kind)
        fig.text(6.0 + 2 * radius + units(6), y, text, "s secf")
    fig.note(T("A grid-forming converter is a voltage source only up to its current limit, and gives energy only if a store or spare power stands behind it. "
               "A synchronous condenser is a machine without a prime mover: its rotor gives energy for a moment, never lasting power. A fast reserve is "
               "power that follows a measured frequency: it comes after the first instant, and it lasts as long as its energy.",
               "构网型变换器只在电流限值以内才是电压源，而且背后要有储能或备用功率才能提供能量。同步调相机是没有原动机的同步电机："
               "它的转子只能短时放出能量，不能持续提供功率。快速备用是跟随所测频率的功率：它在最初一瞬之后才到，能持续多久取决于它的能量。"))
    return fig


FIGURES = {
    "ps18-step": fig_step,
    "ps18-island": fig_island,
    "ps18-share": fig_share,
    "ps18-lowest": fig_lowest,
    "ps18-loop": fig_loop,
    "ps18-remedies": fig_remedies,
}

INTERACTIVE = {
    "ps18-share": {
        "parameter": {"id": "converter-share", "kind": "range", "label": lambda: T("Share of the rating behind converters", "变换器占容量的比例")},
        "steps": lab.SHARES, "default": DEFAULT_SHARE,
        "frame": fig_share, "describe": share_step,
    },
}
