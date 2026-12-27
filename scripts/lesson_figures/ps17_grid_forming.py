"""Figures of the lesson "Grid-forming converters: droop and virtual inertia" (Power Systems, lesson 17), drawn from
labs/power-systems/ps_grid_forming.py. The converter is the assumed inverter of the course, alone on an island of the
course network; every plot is a calculation on that assumed design, none is a measurement. The two circuits are drawn
with the schematic kit and the control with the block-diagram kit."""
from __future__ import annotations

import functools
import math

import network_design as nd
import ps_frequency as freq
import ps_grid_forming as lab
from figure_tools import MINUS, BlockDiagram, Figure, Plot, Schematic, T, both, num, size, sym, unit, units, v

OUT = "assets/power-systems/modern-grids"
PREFIX = "ps17-"
WINDOW = (-0.2, 2.0)             # s shown in the plot of the interactive figure
FREQUENCY_RANGE = (49.3, 50.1)   # Hz, in every frame of the interactive figure
SET_WINDOW = (-0.3, 4.0)         # s shown in the comparison with the generator set
DELTA_F = "\u0394" + sym("f")
THETA = "\u03b8"
TAU = "\u03c4"
ANGLE = "\u2220"
OHM = "\u03a9"


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


@functools.lru_cache(maxsize=None)
def row(inertia_constant: float) -> dict:
    return next(item for item in result()["against_inertia"] if v(item["inertia_constant"]) == inertia_constant)


def hz(value: float, digits: int = 2) -> str:
    return num(value, digits, "Hz")


def ms(seconds: float) -> str:
    return f"{1e3 * seconds:.0f} ms"


def kw(power: float) -> str:
    return f"{power / 1e3:.0f} kW"


def amps(current: float) -> str:
    return f"{current:.1f} A"


# ----------------------------------------------------------------------------- key picture: two kinds of source

def fig_sources() -> Figure:
    s = result()["sources"]
    fig = Figure(170, T("A grid-forming converter is a voltage source behind a reactance; a grid-following converter is a current source",
                        "构网型变换器是电抗后面的电压源；跟网型变换器是电流源"),
                 T("Circuits of one phase of the same converter under the two kinds of control: left, it sets voltage and frequency and the load decides "
                   "the current; right, it sets the current and others must hold the voltage. The assumed inverter of the course, not a measured device",
                   "同一台变换器在两种控制下的单相电路：左边，它决定电压和频率，电流由负载决定；右边，它决定电流，电压必须由别的电源维持。"
                   "这是课程中假设的逆变器，不是实测的装置"),
                 T("Two small circuits side by side. On the left an alternating voltage source feeds a load resistance through an inductor. On the right a "
                   "current source feeds two open terminals; an arrow between them names the voltage there, which other sources hold.",
                   "并排的两个小电路。左边是一个交流电压源经过一个电感向负载电阻供电。右边是一个电流源接到两个开放的端子上；端子之间的箭头标出那里的电压，它由别的电源维持。"))
    sch = Schematic(fig, y=30)
    source = sch.part("source_ac", (2, 4), label=sym("E") + ANGLE + THETA, value=T("forming", "构网型"), side="left", accent=True)
    coil = sch.part("inductor", (6, 2), "left", label=sym("x"), value=f"{v(s['reactance']):.3f} {OHM}")
    load = sch.part("resistor", (10, 4), label=T("load", "负载"))
    sch.wire(source.pin("p"), coil.pin("a"))
    sch.wire(coil.pin("b"), load.pin("a"))
    sch.wire(source.pin("n"), load.pin("b"))
    current = sch.part("source_current", (17, 4), label=sym("I"), value=T("following", "跟网型"), side="left")
    top = sch.terminal((21, 2))
    bottom = sch.terminal((21, 6))
    sch.measure(bottom, top, sym("v") + T(": others hold it", "：由别的电源维持"), side="right", offset=(1.5, 0.0))
    sch.wire(current.pin("p"), top)
    sch.wire(current.pin("n"), bottom)
    sch.draw()
    fig.note(T(f"x is the reactance of the inverter's own inductor of {v(s['inductance']) * 1e3:.1f} mH at {nd.FREQUENCY:.0f} Hz. The same bridge and the same "
               "inductor serve both: only the control differs.",
               f"x 是逆变器自身 {v(s['inductance']) * 1e3:.1f} mH 电感在 {nd.FREQUENCY:.0f} Hz 下的电抗。两种情况用的是同一个逆变桥、同一个电感：不同的只是控制。"))
    return fig


# ----------------------------------------------------------------------------- a load step and a fault

def fig_characteristic() -> Figure:
    r = result()
    s, fault = r["sources"], r["sources"]["fault"]
    before, after = v(s["current_before"]), v(s["current_after"])
    limit, phase, x = v(fault["limited_current"]), v(s["phase_voltage"]), v(s["reactance"])
    left = v(s["current_source_voltage_after"])
    load, step = v(r["inputs"]["load"]), v(r["inputs"]["step"])
    fig = Figure(215, T("A voltage source answers a larger load with more current; a current source answers it with less voltage",
                        "负载增大时，电压源多给电流；电流源则让电压降下去"),
                 T(f"Terminal voltage in pu of nominal against phase current in A (RMS) for the converter as a voltage source and as a current source, with the "
                   f"load as a resistance before and after the step from {kw(load)} to {kw(load + step)}. Calculated from assumed data, not measured",
                   f"变换器分别作为电压源和电流源时，端电压（以额定电压为基准的标幺值）与相电流（A，有效值）的关系；负载取为电阻，"
                   f"画出从 {kw(load)} 阶跃到 {kw(load + step)} 前后的两条负载线。由假设数据计算，不是测量值"),
                 T(f"A plot of voltage against current. The voltage source is a nearly level line at 1 per unit that turns straight down at the current limit "
                   f"of {limit:.1f} amperes. The current source is an upright line at {before:.1f} amperes. Two rays from the origin are the load before and "
                   f"after the step. The voltage source moves along its level line from {before:.1f} to {after:.1f} amperes; the current source moves down "
                   f"its upright line to {left:.3f} per unit.",
                   f"一幅电压随电流变化的图。电压源是一条几乎水平、位于 1 标幺值的线，在 {limit:.1f} 安的电流限值处垂直向下。电流源是 {before:.1f} 安处的一条竖线。"
                   f"从原点出发的两条射线是阶跃前后的负载。电压源沿水平线从 {before:.1f} 安移到 {after:.1f} 安；电流源沿竖线下降到 {left:.3f} 标幺值。"))
    plot = Plot(fig, 44, 10, 384, 170, (0.0, 24.0), (0.0, 1.15))
    plot.grid([0.0, 0.25, 0.5, 0.75, 1.0], ["0", "0.25", "0.5", "0.75", unit("1.0", "pu")], zero=False)
    top = 1.1
    for current in (before, after):                                      # the load lines: a resistance is a ray from the origin
        plot.curve([(0.0, 0.0), (current * top, top)], "sec thin")
    held = lambda current: math.sqrt(1.0 - (x * current / phase) ** 2)   # the terminal voltage of the source behind its reactance
    plot.curve([(0.24 * k, held(0.24 * k)) for k in range(int(limit / 0.24) + 1)] + [(limit, held(limit)), (limit, 0.0)], "s1 thick")
    plot.curve([(before, 0.0), (before, top)], "s2 thick")
    plot.marker(before, held(before), "inkf")
    plot.marker(after, held(after), "s1f")
    plot.marker(before, left, "s2f")
    plot.marker(limit, 0.0, "s1f")
    plot.label(before * top, top, kw(load), "middle", dy=-units(5), cls="s secf")
    plot.label(after * top, top, kw(load + step), "middle", dy=-units(5), cls="s secf")
    plot.label(after, held(after), amps(after), "start", dx=units(6), dy=units(16))
    plot.label(before, left, f"{left:.3f} pu", "start", dx=units(8), dy=units(4))
    plot.label(limit, 0.5, amps(limit), "start", dx=units(6))
    plot.xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", unit("20", "A")])
    plot.xaxis()
    fig.cursor = size("small") * 0.4
    fig.legend([("line", "s1", T("voltage source, to its current limit", "电压源，直到电流限值")),
                ("line", "s2", T(f"current source at {amps(before)}", f"电流源，{amps(before)}")),
                ("line", "sec", T("load: a resistance", "负载：电阻"))])
    fig.note(T(f"Before the step both stand at {amps(before)} and 1 pu. The voltage source holds E at nominal; its terminal voltage follows, "
               f"{v(s['terminal_voltage_after']):.3f} pu after the step. Into a short circuit at its terminals the voltage source would give "
               f"{v(fault['prospective_current']):.0f} A, {v(fault['prospective_on_rating']):.1f} times its rated current, far off this plot; the assumed limit "
               f"of {v(fault['current_limit']):.1f} pu holds it at {amps(limit)}, and there it is a current source too.",
               f"阶跃之前，两者都在 {amps(before)}、1 pu。电压源把 E 维持在额定值，端电压随之而定，阶跃后为 {v(s['terminal_voltage_after']):.3f} pu。端口短路时，电压源本来会给出 {v(fault['prospective_current']):.0f} A，是额定电流的 "
               f"{v(fault['prospective_on_rating']):.1f} 倍，远在图外；假设的 {v(fault['current_limit']):.1f} pu 限值把它限制在 {amps(limit)}，这时它也成了电流源。"))
    return fig


# ----------------------------------------------------------------------------- the control that forms the grid

def fig_control() -> Figure:
    r = result()
    fig = Figure(210, T("The control turns measured power into a frequency, and the frequency into the angle of the voltage source",
                        "控制把测得的功率变成频率，再把频率变成电压源的相角"),
                 T("Block diagram of grid-forming control: droop, virtual inertia as a first-order path, the integrator to the angle, the voltage source, and "
                   "the measured power on the way back. Powers in W, frequency in Hz. A model with assumed parameters, not a measured system",
                   "构网型控制的框图：下垂、作为一阶环节的虚拟惯量、得到相角的积分器、电压源，以及反馈通道上测得的功率。功率单位为 W，频率单位为 Hz。"
                   "参数为假设值的模型，不是实测的系统"),
                 T("A block diagram from left to right. The power set-point enters a summing junction where the measured power is subtracted. A block for the "
                   "droop and a block for the virtual inertia give the frequency deviation. An integrator turns it into the angle. On the way back "
                   "a block is the voltage source with that angle feeding the load, and a block measures the power, which returns to the first junction.",
                   "一幅从左到右的框图。功率给定值进入一个求和点，在那里减去测得的功率。表示下垂的方框和表示虚拟惯量的方框给出频率偏差。"
                   "积分器把它变成相角。在返回的通道上，一个方框是具有这个相角、向负载供电的电压源，另一个方框测量功率，功率返回到第一个求和点。"))
    bd = BlockDiagram(fig, y=84)
    bd.signal(sym("P", "set"))
    error = bd.sum(below=MINUS)
    bd.block("1/" + sym("K"), T("droop", "下垂"))
    bd.block("1/(1+s" + TAU + ")", T("inertia", "虚拟惯量"), accent=True)
    bd.signal(DELTA_F)
    bd.block(glyph="integrator", sub=T("to angle", "积分成相角"))
    bd.signal(THETA)
    bd.feedback(to=error, via=[(sym("E") + ANGLE + THETA, T("source", "电压源")), (sym("P"), T("measured", "测得"))],
                label=T("the load decides the power", "功率由负载决定"))
    bd.draw()
    fig.note(T(f"K = {v(r['droop']['gain']) / 1e3:.0f} kW/Hz from the droop of {nd.CONVERTER_DROOP * 100:.0f} %; {TAU} = 2HS/(f0 K) = {ms(v(r['fall']['time_constant']))} "
               f"for H = {nd.VIRTUAL_INERTIA:.0f} s on {v(r['converter']['rating']) / 1e3:.2f} kVA. Without virtual inertia {TAU} is zero and the block passes "
               f"its input unchanged. {THETA} is the angle against an axis that turns at {nd.FREQUENCY:.0f} Hz. No current limit in this model.",
               f"K = {v(r['droop']['gain']) / 1e3:.0f} kW/Hz，来自 {nd.CONVERTER_DROOP * 100:.0f} % 的下垂；H = {nd.VIRTUAL_INERTIA:.0f} s（以 "
               f"{v(r['converter']['rating']) / 1e3:.2f} kVA 为基准）时，{TAU} = 2HS/(f0 K) = {ms(v(r['fall']['time_constant']))}。"
               f"没有虚拟惯量时 {TAU} 为零，这个方框把输入原样送出。{THETA} 是相对于以 {nd.FREQUENCY:.0f} Hz 旋转的坐标轴的相角。这个模型中没有电流限制。"))
    return fig


# ----------------------------------------------------------------------------- the virtual inertia constant (interactive)

def slope_text(item: dict) -> str:
    return T("none: a step", "没有：直接阶跃") if item["steps_at_once"] else num(v(item["first_rate"]), 2, "Hz/s")


def readouts(inertia_constant: float) -> list[tuple[tuple[str, str], dict[str, str]]]:
    item = row(inertia_constant)
    same = lambda text: {"en": text, "zh-CN": text}
    return [(("First slope", "初始斜率"), both(lambda: slope_text(item))),
            (("Time constant", "时间常数"), same(ms(v(item["time_constant"])))),
            (("Lowest frequency", "最低频率"), same(hz(v(item["lowest_frequency"]))))]


def fig_inertia(inertia_constant: float | None = None) -> Figure:
    inertia_constant = nd.VIRTUAL_INERTIA if inertia_constant is None else inertia_constant
    item = row(inertia_constant)
    r = result()
    step, steady, tau = v(r["inputs"]["step"]), v(item["steady_frequency"]), v(item["time_constant"])
    st, s = size("text"), size("small")
    plot_h = 150.0
    height = 8.0 + plot_h + s * 1.9 + st * 1.5 * 2 + 4.0
    fig = Figure(height, T("The larger the virtual inertia, the slower the frequency falls; without it the frequency steps. It settles where the droop puts it, never lower",
                           "虚拟惯量越大，频率下降得越慢；没有它，频率直接跳变。频率停在下垂决定的数值上，不会更低"),
                 T(f"Frequency in Hz against time in s after the load step of {kw(step)}, the converter alone on the island, for a virtual inertia constant "
                   f"from {lab.INERTIA_CONSTANTS[0]:g} to {lab.INERTIA_CONSTANTS[-1]:g} s: a variation, the design has {nd.VIRTUAL_INERTIA:.0f} s. "
                   "The model has no current limit. Calculated from assumed data, not measured",
                   f"变换器单独带孤岛运行，{kw(step)} 负载阶跃之后频率（Hz）随时间（s）的变化，虚拟惯性常数从 {lab.INERTIA_CONSTANTS[0]:g} 到 "
                   f"{lab.INERTIA_CONSTANTS[-1]:g} s：这是一种变化，课程设计取 {nd.VIRTUAL_INERTIA:.0f} s。模型中没有电流限制。由假设数据计算，不是测量值"),
                 T(f"A curve of frequency against time for a virtual inertia constant of {inertia_constant:.1f} seconds. From 50 hertz it "
                   + ("drops at once" if item["steps_at_once"] else f"falls along a curve that flattens, with a time constant of {ms(tau)},")
                   + f" to a dashed line at {hz(steady)} and stays on it; it does not go below.",
                   f"虚拟惯性常数为 {inertia_constant:.1f} 秒时频率随时间变化的曲线。它从 50 赫兹"
                   + ("直接跳" if item["steps_at_once"] else f"沿一条逐渐变平的曲线下降，时间常数为 {ms(tau)}，")
                   + f"到 {hz(steady)} 的虚线上并停在那里；不会降到虚线以下。"), fixed=True)
    plot = Plot(fig, 44, 8, 384, plot_h, WINDOW, FREQUENCY_RANGE)
    plot.grid([49.4, 49.6, 49.8, 50.0], ["49.4", "49.6", "49.8", unit("50.0", "Hz")], zero=False)
    fig.line(plot.px(0.0), plot.py(steady), plot.x + plot.w, plot.py(steady), "s3 dash")
    times = [WINDOW[1] * k / 400.0 for k in range(401)]
    plot.curve([(WINDOW[0], nd.FREQUENCY), (0.0, nd.FREQUENCY)]
               + [(t, nd.FREQUENCY + (v(item["steady_deviation"]) if item["steps_at_once"] else lab.deviation(t, step, inertia_constant))) for t in times], "s1 thick")
    # The tangent at the moment of the step: it reaches the steady value after one time constant (upright when there is no inertia).
    fig.line(plot.px(0.0), plot.py(nd.FREQUENCY), plot.px(tau), plot.py(steady), "s2 thick")
    plot.xticks([0, 0.5, 1.0, 1.5, 2.0], ["0", "0.5", "1.0", "1.5", unit("2.0", "s")])
    plot.xaxis()
    lines = [T(f"H = {inertia_constant:.1f} s: first slope {slope_text(item)}", f"H = {inertia_constant:.1f} s：初始斜率 {slope_text(item)}"),
             T(f"time constant {ms(tau)}; lowest {hz(steady)}", f"时间常数 {ms(tau)}；最低频率 {hz(steady)}")]
    y = 8.0 + plot_h + s * 1.9
    for text in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, text, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", "s1", T("frequency", "频率")), ("line", "s2", T("tangent at the step; upright without inertia", "阶跃时刻的切线；无惯量时竖直")),
                ("dash", "s3", T("steady value, from the droop", "稳态值，由下垂决定"))])
    return fig


def inertia_step(inertia_constant: float) -> dict:
    values = readouts(inertia_constant)
    item = row(inertia_constant)
    name = f"{inertia_constant:.1f} s"
    steady = hz(v(item["steady_frequency"]))
    return {
        "number": inertia_constant,
        "value": both(lambda: name),
        "alt": both(lambda: (T(f"Virtual inertia constant {name}: after the load step the frequency drops at once to {steady} and stays there.",
                               f"虚拟惯性常数 {name}：负载阶跃之后，频率直接跳到 {steady} 并停在那里。") if item["steps_at_once"] else
                             T(f"Virtual inertia constant {name}: after the load step the frequency falls at first at {slope_text(item)}, with a time constant of "
                               f"{ms(v(item['time_constant']))}, and settles at {steady} without going lower.",
                               f"虚拟惯性常数 {name}：负载阶跃之后，频率起初以 {slope_text(item)} 的速率下降，时间常数为 {ms(v(item['time_constant']))}，"
                               f"最后稳定在 {steady}，不会更低。"))),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": value} for label, value in values],
    }


# ----------------------------------------------------------------------------- against the generator set

@functools.lru_cache(maxsize=1)
def set_trace() -> list[tuple[float, float]]:
    """(time, deviation over the size of the steady deviation) of the generator set of the frequency lesson."""
    g = result()["generator_set"]
    run = freq.simulate()
    keep = [k for k, t in enumerate(run["time"]) if t <= SET_WINDOW[1] + 1e-9][::5]
    return [(SET_WINDOW[0], 0.0)] + [(run["time"][k], (run["frequency"][k] - nd.FREQUENCY) / abs(v(g["steady_deviation"]))) for k in keep]


def fig_against_set() -> Figure:
    r = result()
    g = r["generator_set"]
    ratio, when = v(g["lowest_over_steady"]), v(g["time_of_lowest"])
    step, steady = v(r["inputs"]["step"]), abs(v(r["steady"]["deviation"]))
    fig = Figure(205, T("The generator set dips below where it settles because its governor answers late; the converter's droop has no lag, so it does not",
                        "发电机组的调速器响应有滞后，所以频率先跌到稳态值以下；变换器的下垂没有滞后，所以不会"),
                 T("Frequency deviation after a load step, as a multiple of the deviation at which each settles, against time in s: the converter with the "
                   f"design's virtual inertia, and the generator set of the frequency lesson. Calculations on assumed data, not a measurement",
                   "负载阶跃之后的频率偏差随时间（s）的变化，以各自稳态偏差的倍数表示：采用设计的虚拟惯量的变换器，以及频率控制一课中的发电机组。"
                   "基于假设数据的计算结果，不是测量值"),
                 T(f"Two curves that start at zero and fall. The curve of the converter falls smoothly to minus one, the steady deviation, and stays there. "
                   f"The curve of the generator set falls to minus {ratio:.2f} after {when:.2f} seconds, swings back and settles at minus one.",
                   f"两条从零开始下降的曲线。变换器的曲线平滑地降到负一，也就是稳态偏差，并停在那里。发电机组的曲线在 {when:.2f} 秒后降到负 {ratio:.2f}，"
                   "然后回摆，最后稳定在负一。"))
    plot = Plot(fig, 44, 8, 384, 170, SET_WINDOW, (-2.75, 0.3))
    plot.grid([-2.0, -1.0, 0.0], [MINUS + "2", MINUS + "1", "0"], zero=False)
    fig.line(plot.px(0.0), plot.py(-1.0), plot.x + plot.w, plot.py(-1.0), "s3 dash")
    plot.curve(set_trace(), "s2 thick")
    times = [SET_WINDOW[1] * k / 400.0 for k in range(401)]
    plot.curve([(SET_WINDOW[0], 0.0), (0.0, 0.0)] + [(t, lab.deviation(t, step) / steady) for t in times], "s1 thick")
    plot.marker(when, -ratio, "s2f")
    plot.label(when, -ratio, MINUS + f"{ratio:.2f}", "start", dx=units(8), dy=units(4))
    plot.xticks([0, 1, 2, 3, 4], ["0", "1", "2", "3", unit("4", "s")])
    plot.xaxis()
    fig.cursor = size("small") * 0.4
    fig.legend([("line", "s1", T(f"converter, H = {nd.VIRTUAL_INERTIA:.0f} s, droop without a lag", f"变换器，H = {nd.VIRTUAL_INERTIA:.0f} s，下垂没有滞后")),
                ("line", "s2", T(f"generator set, governor lag {v(g['governor_lag']):.1f} s", f"发电机组，调速器滞后 {v(g['governor_lag']):.1f} s")),
                ("dash", "s3", T("where each settles", "各自的稳态值"))])
    fig.note(T(f"One on this scale is {steady:.2f} Hz for the converter after its step of {kw(step)} and {abs(v(g['steady_deviation'])):.2f} Hz for the "
               f"generator set after its step of {kw(v(g['step']))}: the set is lowest at {hz(v(g['lowest_frequency']))} and settles at {hz(v(g['steady_frequency']))}.",
               f"这个刻度上的 1，对变换器是 {kw(step)} 阶跃之后的 {steady:.2f} Hz，对发电机组是 {kw(v(g['step']))} 阶跃之后的 "
               f"{abs(v(g['steady_deviation'])):.2f} Hz：发电机组最低到 {hz(v(g['lowest_frequency']))}，最后稳定在 {hz(v(g['steady_frequency']))}。"))
    return fig


FIGURES = {
    "ps17-sources": fig_sources,
    "ps17-characteristic": fig_characteristic,
    "ps17-control": fig_control,
    "ps17-inertia": fig_inertia,
    "ps17-against-set": fig_against_set,
}

INTERACTIVE = {
    "ps17-inertia": {
        "parameter": {"id": "virtual-inertia-constant", "kind": "range", "label": lambda: T("Virtual inertia constant", "虚拟惯性常数")},
        "steps": lab.INERTIA_CONSTANTS, "default": nd.VIRTUAL_INERTIA,
        "frame": fig_inertia, "describe": inertia_step,
    },
}
