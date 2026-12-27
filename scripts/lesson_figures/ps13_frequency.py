"""Figures of the lesson "Frequency control: inertia, droop and bringing the frequency back" (Power Systems, lesson
13), drawn from labs/power-systems/ps_frequency.py. The generator set and its island are those of the course network,
an assumed design that describes no real site; every plot is a calculation on it, none is a measurement. The two
control loops are drawn with the block-diagram kit."""
from __future__ import annotations

import functools

import network_design as nd
import ps_frequency as lab
from figure_tools import MINUS, BlockDiagram, Figure, Plot, T, both, num, size, sym, unit, units, v

OUT = "assets/power-systems/dynamics-and-stability"
PREFIX = "ps13-"
WINDOW = (-0.4, 4.0)             # s shown in the plots against time
FREQUENCY_RANGE = (48.4, 50.15)  # Hz, in every frame of the interactive figure
DELTA_F = "\u0394" + sym("f")


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


@functools.lru_cache(maxsize=None)
def trace(inertia_constant: float) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    """(time, frequency) and (time, mechanical power in kW) of the load step, from just before it to the end of the window."""
    run = lab.simulate(inertia_constant)
    keep = [k for k, t in enumerate(run["time"]) if t <= WINDOW[1] + 1e-9][::5]
    before = [(WINDOW[0], nd.FREQUENCY)], [(WINDOW[0], nd.ISLAND_LOAD / 1e3)]
    return (before[0] + [(run["time"][k], run["frequency"][k]) for k in keep],
            before[1] + [(run["time"][k], run["mechanical_power"][k] / 1e3) for k in keep])


@functools.lru_cache(maxsize=None)
def row(inertia_constant: float) -> dict:
    return next(item for item in result()["against_inertia"] if v(item["inertia_constant"]) == inertia_constant)


def hz(value: float, digits: int = 2) -> str:
    return num(value, digits, "Hz")


def time_ticks(plot: Plot) -> None:
    plot.xticks([0, 1, 2, 3, 4], ["0", "1", "2", "3", unit("4", "s")])
    plot.xaxis()


def frequency_curve(fig: Figure, plot: Plot, item: dict) -> None:
    """The frequency after the step with its three marks: the first slope, the steady value and the lowest point."""
    steady = v(item["steady_frequency"])
    fig.line(plot.px(0.0), plot.py(steady), plot.x + plot.w, plot.py(steady), "s3 dash")
    plot.curve(trace(v(item["inertia_constant"]))[0], "s1 thick")
    # The tangent at the moment of the step, drawn until it reaches the steady value.
    fig.line(plot.px(0.0), plot.py(nd.FREQUENCY), plot.px(v(item["time_at_first_rate_to_steady"])), plot.py(steady), "s2 thick")
    plot.marker(v(item["time_of_lowest"]), v(item["lowest_frequency"]), "s1f")


# ----------------------------------------------------------------------------- key picture: the frequency after the step

def fig_step() -> Figure:
    r = result()
    sim, steady = r["simulation"], r["steady"]
    rate = num(v(r["first_rate"]), 2, "Hz/s")
    fig = Figure(200, T("After a load step the frequency falls at a rate set by the inertia, passes a lowest point and settles where the droop puts it",
                        "负载阶跃之后，频率以惯量决定的速率下降，经过最低点，最后停在下垂决定的数值上"),
                 T(f"Frequency in Hz against time in s: the generator set alone on the island, carrying {nd.ISLAND_LOAD / 1e3:.0f} kW, with a load step of "
                   f"{nd.ISLAND_STEP / 1e3:.0f} kW at time zero. A simulation on assumed data, not a measurement",
                   f"频率（Hz）随时间（s）的变化：发电机组单独带孤岛运行，原来带 {nd.ISLAND_LOAD / 1e3:.0f} kW，在零时刻负载阶跃 "
                   f"{nd.ISLAND_STEP / 1e3:.0f} kW。基于假设数据的仿真结果，不是测量值"),
                 T(f"A curve of frequency against time. It is level at 50 hertz until the step, then falls steeply, at first along a straight line of "
                   f"{abs(v(r['first_rate'])):.1f} hertz per second, reaches its lowest point of {v(sim['lowest_frequency']):.2f} hertz after "
                   f"{v(sim['time_of_lowest']):.2f} seconds, swings back above and below a dashed line and settles on it at {v(steady['frequency']):.2f} hertz.",
                   f"一条频率随时间变化的曲线。阶跃之前它保持在 50 赫兹，随后陡降，起初沿着每秒 {abs(v(r['first_rate'])):.1f} 赫兹的直线下降，"
                   f"{v(sim['time_of_lowest']):.2f} 秒后到达最低点 {v(sim['lowest_frequency']):.2f} 赫兹，然后在一条虚线上下摆动，最后停在这条虚线上，即 {v(steady['frequency']):.2f} 赫兹。"))
    plot = Plot(fig, 44, 8, 384, 170, WINDOW, (48.8, 50.1))
    plot.grid([49.0, 49.5, 50.0], ["49.0", "49.5", unit("50.0", "Hz")], zero=False)
    frequency_curve(fig, plot, row(nd.G_INERTIA_CONSTANT))
    time_ticks(plot)
    fig.cursor = size("small") * 0.4
    fig.legend([("line", "s2", T(f"first slope, from the inertia: {rate}", f"初始斜率，由惯量决定：{rate}")),
                ("dot", "s1f", T(f"lowest point: {hz(v(sim['lowest_frequency']))} after {v(sim['time_of_lowest']):.2f} s",
                                 f"最低点：{v(sim['time_of_lowest']):.2f} s 后为 {hz(v(sim['lowest_frequency']))}")),
                ("dash", "s3", T(f"steady value, from the droop: {hz(v(steady['frequency']))}, {abs(v(steady['deviation'])):.2f} Hz low",
                                 f"稳态值，由下垂决定：{hz(v(steady['frequency']))}，低 {abs(v(steady['deviation'])):.2f} Hz"))])
    return fig


# ----------------------------------------------------------------------------- the balance of power and the rotor

def fig_balance() -> Figure:
    r = result()
    sim = r["simulation"]
    after = v(r["unit"]["load_after_step"]) / 1e3
    energy, kinetic = v(sim["energy_from_rotor"]) / 1e3, v(r["unit"]["kinetic_energy"]) / 1e3
    lowest = v(sim["time_of_lowest"])
    fig = Figure(200, T("Until the prime mover has caught up, the missing power comes out of the rotor, and the rotor slows down",
                        "在原动机跟上之前，缺少的功率取自转子，转子因此减速"),
                 T("Load and mechanical power of the prime mover in kW against time in s, for the same load step; shaded: the energy the rotor gives up "
                   "until the frequency is lowest. A simulation on assumed data, not a measurement",
                   "同一次负载阶跃下，负载功率和原动机机械功率（kW）随时间（s）的变化；阴影：到频率最低时为止转子放出的能量。基于假设数据的仿真结果，不是测量值"),
                 T(f"Two curves of power against time. The load jumps from {nd.ISLAND_LOAD / 1e3:.0f} to {after:.0f} kilowatts at time zero and stays there. "
                   f"The mechanical power starts at {nd.ISLAND_LOAD / 1e3:.0f} kilowatts, rises with a delay, crosses the load after {lowest:.2f} seconds, overshoots to "
                   f"{v(sim['highest_power']) / 1e3:.1f} kilowatts and settles on the load. The area between the two up to the crossing is shaded: "
                   f"{energy:.2f} kilojoules out of the {kinetic:.0f} kilojoules the rotor holds.",
                   f"两条功率随时间变化的曲线。负载在零时刻从 {nd.ISLAND_LOAD / 1e3:.0f} 千瓦跳到 {after:.0f} 千瓦并保持不变。机械功率从 {nd.ISLAND_LOAD / 1e3:.0f} 千瓦开始，"
                   f"滞后一段时间才上升，{lowest:.2f} 秒后与负载相交，冲高到 {v(sim['highest_power']) / 1e3:.1f} 千瓦，最后停在负载值上。"
                   f"两条曲线之间到交点为止的面积画成阴影：转子储存的 {kinetic:.0f} 千焦中放出了 {energy:.2f} 千焦。"))
    plot = Plot(fig, 44, 8, 384, 170, WINDOW, (27.0, 47.0))
    plot.grid([30, 35, 40, 45], ["30", "35", "40", unit("45", "kW")], zero=False)
    power = trace(nd.G_INERTIA_CONSTANT)[1]
    plot.area([(t, p) for t, p in power if 0.0 <= t <= lowest] + [(lowest, after)], "t2", base=after)
    plot.steps([(WINDOW[0], nd.ISLAND_LOAD / 1e3), (0.0, after), (WINDOW[1], after)], "s2 thick")
    fig.line(plot.px(0.0), plot.py(nd.ISLAND_LOAD / 1e3), plot.px(0.0), plot.py(after), "s2 thick")
    plot.curve(power, "s3 thick")
    plot.marker(lowest, after, "s3f")
    time_ticks(plot)
    fig.cursor = size("small") * 0.4
    fig.legend([("line", "s2", T("load", "负载")), ("line", "s3", T("mechanical power of the prime mover", "原动机的机械功率")),
                ("box", "t2", T(f"from the rotor: {energy:.2f} kJ of its {kinetic:.0f} kJ", f"取自转子：{kinetic:.0f} kJ 中的 {energy:.2f} kJ")),
                ("dot", "s3f", T(f"power meets load after {lowest:.2f} s: the frequency is lowest", f"{lowest:.2f} s 后功率等于负载：频率最低"))])
    return fig


# ----------------------------------------------------------------------------- the droop characteristic

def fig_droop() -> Figure:
    r = result()
    rated = v(r["unit"]["rated_power"]) / 1e3
    gain = v(r["unit"]["droop_gain"]) / 1e3                     # kW per Hz
    before, after = nd.ISLAND_LOAD / 1e3, v(r["unit"]["load_after_step"]) / 1e3
    steady = v(r["steady"]["frequency"])
    line = lambda power: nd.FREQUENCY - (power - before) / gain
    fig = Figure(190, T("Droop ties the power of the unit to the frequency: more load, held steadily, means a lower frequency",
                        "下垂把机组的功率与频率联系起来：长期多带负载，频率就要低一些"),
                 T(f"Steady frequency in Hz against the power of the generator set in kW, for a droop of {nd.G_DROOP * 100:.0f} %: "
                   f"{v(r['unit']['droop_in_hertz']):.0f} Hz over the rated {rated:.0f} kW. Calculated from assumed data, not measured",
                   f"下垂为 {nd.G_DROOP * 100:.0f} % 时，稳态频率（Hz）与发电机组功率（kW）的关系：额定的 {rated:.0f} kW 对应 "
                   f"{v(r['unit']['droop_in_hertz']):.0f} Hz。由假设数据计算，不是测量值"),
                 T(f"A straight line that falls from {line(0.0):.2f} hertz at no load to {line(rated):.2f} hertz at the rated {rated:.0f} kilowatts. Two points are "
                   f"marked on it: {before:.0f} kilowatts at 50 hertz before the step and {after:.0f} kilowatts at {steady:.2f} hertz after it.",
                   f"一条下降的直线，从空载时的 {line(0.0):.2f} 赫兹降到额定 {rated:.0f} 千瓦时的 {line(rated):.2f} 赫兹。线上标出两个点："
                   f"阶跃前 {before:.0f} 千瓦、50 赫兹，阶跃后 {after:.0f} 千瓦、{steady:.2f} 赫兹。"))
    plot = Plot(fig, 44, 8, 384, 160, (0.0, 50.0), (49.0, 51.5))
    plot.grid([49.0, 49.5, 50.0, 50.5, 51.0], ["49.0", "49.5", "50.0", "50.5", unit("51.0", "Hz")], zero=False)
    for power, frequency in ((before, nd.FREQUENCY), (after, steady)):
        fig.line(plot.px(power), plot.py(frequency), plot.px(power), plot.y + plot.h, "sec dash thin")
    plot.curve([(0.0, line(0.0)), (rated, line(rated))], "s1 thick")
    plot.marker(before, nd.FREQUENCY, "s1f")
    plot.marker(after, steady, "s1f")
    plot.label(before, nd.FREQUENCY, T("before", "阶跃前"), "end", dx=-units(8), dy=units(16))
    plot.label(after, steady, T("after", "阶跃后"), "start", dx=units(8), dy=-units(5))
    plot.xticks([0, 10, 20, 30, 40, rated], ["0", "10", "20", "30", "40", unit(f"{rated:.0f}", "kW")])
    plot.xaxis()
    fig.cursor = size("small") * 0.4
    fig.note(T(f"The slope is {gain:.0f} kW for each Hz. The step of {nd.ISLAND_STEP / 1e3:.0f} kW moves the unit along the line by "
               f"{abs(v(r['steady']['deviation'])):.2f} Hz, from 50 Hz to {hz(steady)}. The set-point places the line: here it passes through {before:.0f} kW at 50 Hz.",
               f"斜率为每 Hz {gain:.0f} kW。{nd.ISLAND_STEP / 1e3:.0f} kW 的阶跃使机组沿直线移动 {abs(v(r['steady']['deviation'])):.2f} Hz，"
               f"从 50 Hz 到 {hz(steady)}。给定值决定直线的位置：这里它经过 {before:.0f} kW、50 Hz 这一点。"))
    return fig


# ----------------------------------------------------------------------------- the loop that is simulated

def loop(fig: Figure, y: float, secondary: bool) -> None:
    bd = BlockDiagram(fig, y=y)
    bd.signal(sym("P", "set"))
    outer = bd.sum(below=MINUS) if secondary else None
    inner = bd.sum(below=MINUS)
    # The second diagram names the two blocks only: their formulas stand in the first, and the line has two junctions more.
    if secondary:
        bd.block(T("governor", "调速器"), T("lag", "滞后"))
    else:
        bd.block("1/(1+s" + sym("T") + ")", T("governor lag", "调速器滞后"))
    bd.signal(sym("P", "m"))
    balance = bd.sum(above=MINUS)
    if secondary:
        bd.block(T("rotor", "转子"), T("inertia", "惯量"))
    else:
        bd.block(sym("f", "0") + "/(2" + sym("H") + sym("S", "r") + "s)", T("inertia", "惯量"), accent=True)
    bd.signal(DELTA_F)
    bd.inject(balance, sym("P", "L"))
    bd.feedback(to=inner, via=[(sym("K"), T("droop", "下垂"))], label=None if secondary else T("primary control", "一次调频"))
    if secondary:
        bd.feedback(to=outer, via=[("\u222b", T("secondary", "二次调频"))], level=2)
    bd.draw()


def fig_loop() -> Figure:
    r = result()
    sim = r["simulation"]
    fig = Figure(190, T("The model that is simulated: the power balance turns the rotor, the droop answers the frequency, the governor answers late",
                        "仿真所用的模型：功率差改变转子的转速，下垂对频率作出响应，调速器的响应有滞后"),
                 T("Block diagram of the load step: set-point, governor lag, load, inertia, and the droop on the way back. Powers in W, frequency deviation in Hz. "
                   "A model with assumed parameters, not a measured system",
                   "负载阶跃的框图：给定值、调速器滞后、负载、惯量，以及反馈通道上的下垂。功率单位为 W，频率偏差单位为 Hz。参数为假设值的模型，不是实测的系统"),
                 T("A block diagram from left to right. The power set-point enters a summing junction; a block for the governor lag follows and gives the "
                   "mechanical power. At a second junction the load is subtracted. A block for the inertia turns the difference into the frequency "
                   "deviation. The deviation returns through a block for the droop and is subtracted at the first junction.",
                   "一幅从左到右的框图。功率给定值进入一个求和点；后面是表示调速器滞后的方框，输出机械功率。在第二个求和点减去负载。"
                   "表示惯量的方框把功率差变成频率偏差。频率偏差经过表示下垂的方框返回，在第一个求和点被减去。"))
    loop(fig, 72, secondary=False)
    fig.note(T(f"K = {v(r['unit']['droop_gain']) / 1e3:.0f} kW/Hz, T = {nd.G_GOVERNOR_LAG:.1f} s, H = {nd.G_INERTIA_CONSTANT:.1f} s on {nd.G_RATING / 1e3:.0f} kVA. "
               f"Integrated by the fourth-order Runge-Kutta method with a fixed step of {v(sim['time_step']) * 1e3:.0f} ms. No load damping, no limits.",
               f"K = {v(r['unit']['droop_gain']) / 1e3:.0f} kW/Hz，T = {nd.G_GOVERNOR_LAG:.1f} s，H = {nd.G_INERTIA_CONSTANT:.1f} s（以 {nd.G_RATING / 1e3:.0f} kVA 为基准）。"
               f"用四阶龙格-库塔法、{v(sim['time_step']) * 1e3:.0f} ms 的固定步长积分。没有负载阻尼，没有限幅。"))
    return fig


# ----------------------------------------------------------------------------- the inertia constant (interactive)

def readouts(inertia_constant: float) -> list[tuple[tuple[str, str], str]]:
    item = row(inertia_constant)
    return [(("First slope", "初始斜率"), num(v(item["first_rate"]), 2, "Hz/s")),
            (("Lowest frequency", "最低频率"), hz(v(item["lowest_frequency"]))),
            (("Reached after", "到达最低点的时间"), f"{v(item['time_of_lowest']):.2f} s")]


def fig_inertia(inertia_constant: float | None = None) -> Figure:
    inertia_constant = nd.G_INERTIA_CONSTANT if inertia_constant is None else inertia_constant
    item = row(inertia_constant)
    values = [value for _, value in readouts(inertia_constant)]
    st, s = size("text"), size("small")
    plot_h = 160.0
    height = 8.0 + plot_h + s * 1.9 + st * 1.5 * 2 + 4.0
    steady = hz(v(item["steady_frequency"]))
    fig = Figure(height, T("More inertia makes the fall slower and the lowest point shallower; where the frequency settles is the droop's business alone",
                           "惯量越大，下降越慢，最低点越浅；频率最后停在哪里，只由下垂决定"),
                 T(f"Frequency in Hz against time in s after the same load step of {nd.ISLAND_STEP / 1e3:.0f} kW, for an inertia constant from "
                   f"{lab.INERTIA_CONSTANTS[0]:g} s to {lab.INERTIA_CONSTANTS[-1]:g} s: a variation, the design has {nd.G_INERTIA_CONSTANT:.1f} s. "
                   "The model has no protection and no limits. Simulated on assumed data, not measured",
                   f"同样的 {nd.ISLAND_STEP / 1e3:.0f} kW 负载阶跃之后，频率（Hz）随时间（s）的变化，惯性常数从 {lab.INERTIA_CONSTANTS[0]:g} s 到 "
                   f"{lab.INERTIA_CONSTANTS[-1]:g} s：这是一种变化，课程设计取 {nd.G_INERTIA_CONSTANT:.1f} s。模型中没有保护，也没有限幅。由假设数据仿真，不是测量值"),
                 T(f"A curve of frequency against time for an inertia constant of {inertia_constant:.1f} seconds. From 50 hertz it falls at first along a "
                   f"straight line of {values[0]}, reaches its lowest point of {values[1]} after {values[2]} and settles on a dashed line at {steady}.",
                   f"惯性常数为 {inertia_constant:.1f} 秒时频率随时间变化的曲线。它从 50 赫兹开始，起初沿斜率为 {values[0]} 的直线下降，"
                   f"{values[2]} 后到达最低点 {values[1]}，最后停在 {steady} 的虚线上。"), fixed=True)
    plot = Plot(fig, 44, 8, 384, plot_h, WINDOW, FREQUENCY_RANGE)
    plot.grid([48.5, 49.0, 49.5, 50.0], ["48.5", "49.0", "49.5", unit("50.0", "Hz")], zero=False)
    frequency_curve(fig, plot, item)
    time_ticks(plot)
    lines = [T(f"H = {inertia_constant:.1f} s: first slope {values[0]}", f"H = {inertia_constant:.1f} s：初始斜率 {values[0]}"),
             T(f"lowest point: {values[1]} after {values[2]}", f"最低点：{values[2]} 后为 {values[1]}")]
    y = 8.0 + plot_h + s * 1.9
    for text in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, text, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", "s1", T("frequency", "频率")), ("line", "s2", T("first slope", "初始斜率")),
                ("dash", "s3", T(f"steady value {steady}, for every inertia", f"稳态值 {steady}，与惯量无关"))])
    return fig


def inertia_step(inertia_constant: float) -> dict:
    values = readouts(inertia_constant)
    name = f"{inertia_constant:.1f} s"
    steady = hz(v(row(inertia_constant)["steady_frequency"]))
    return {
        "number": inertia_constant,
        "value": both(lambda: name),
        "alt": both(lambda: T(f"Inertia constant {name}: after the load step the frequency falls at first at {values[0][1]}, is lowest at {values[1][1]} "
                              f"after {values[2][1]} and settles at {steady}.",
                              f"惯性常数 {name}：负载阶跃之后，频率起初以 {values[0][1]} 的速率下降，{values[2][1]} 后降到最低的 {values[1][1]}，最后稳定在 {steady}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: value)} for label, value in values],
    }


# ----------------------------------------------------------------------------- three kinds of control

def fig_levels() -> Figure:
    fig = Figure(240, T("Primary control stops the fall, secondary control brings the frequency back, tertiary control decides who should carry the load",
                        "一次调频止住下降，二次调频把频率拉回来，三次调频决定由谁来带负载"),
                 T("Block diagram: the loop of the simulation with a slow integral of the frequency deviation added round it. A diagram of the principle "
                   "with no assumed gain; it is not simulated and not a measurement",
                   "框图：在仿真所用的环路外面再加一个对频率偏差缓慢积分的环节。这是原理图，没有假设增益；没有仿真，也不是测量值"),
                 T("The block diagram of the simulated loop with a second, outer loop. The frequency deviation returns twice: through the droop to the inner "
                   "summing junction, and through an integral, the secondary control, to a junction in front of it, where it is subtracted from the power "
                   "set-point. The set-point itself comes from outside: it is what tertiary control decides.",
                   "仿真环路的框图，外面多了第二个环路。频率偏差分两路返回：一路经过下垂回到内侧的求和点；另一路经过积分环节（二次调频）回到它前面的求和点，"
                   "在那里从功率给定值中减去。给定值本身来自外部：它由三次调频决定。"))
    loop(fig, 72, secondary=True)
    fig.note(T("Inner loop, primary control: fast and automatic in every unit, proportional, so a deviation stays. Outer loop, secondary control: slower, "
               "it integrates the deviation and moves the set-point until the deviation is zero. Tertiary control, slowest: it chooses the set-points "
               "from outside the loop.",
               "内环是一次调频：每台机组自动而快速地完成，是比例作用，所以留下偏差。外环是二次调频：较慢，对偏差积分并移动给定值，直到偏差为零。"
               "三次调频最慢：它在环路之外选定各个给定值。"))
    return fig


FIGURES = {
    "ps13-step": fig_step,
    "ps13-balance": fig_balance,
    "ps13-droop": fig_droop,
    "ps13-loop": fig_loop,
    "ps13-inertia": fig_inertia,
    "ps13-levels": fig_levels,
}

INTERACTIVE = {
    "ps13-inertia": {
        "parameter": {"id": "inertia-constant", "kind": "range", "label": lambda: T("Inertia constant", "惯性常数")},
        "steps": lab.INERTIA_CONSTANTS, "default": nd.G_INERTIA_CONSTANT,
        "frame": fig_inertia, "describe": inertia_step,
    },
}
