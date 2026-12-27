"""Figures of the lesson "Newton-Raphson power flow: voltages, flows and losses" (Power Systems, lesson 6), drawn from
labs/power-systems/ps_power_flow.py. The course network is an assumed design that describes no real site; every
figure is a calculation on it, none is a measurement. The single-line diagram is drawn with the schematic kit and the
loop of the iteration with the block kit."""
from __future__ import annotations

import functools
import math

import network_design as nd
import ps_power_flow as lab
from block_kit import MINUS as BLOCK_MINUS
from figure_tools import MINUS, BlockDiagram, Figure, Plot, Schematic, T, both, narrow, size, sym, unit, units, v

OUT = "assets/power-systems/network-analysis"
PREFIX = "ps06-"
DELTA = "\u0394"
THETA = "\u03b8"
POWERS = {0: "1", -3: "10\u207b\u00b3", -6: "10\u207b\u2076", -9: "10\u207b\u2079", -12: "10\u207b\u00b9\u00b2", -15: "10\u207b\u00b9\u2075"}
BUS_CLASS = {1: "s1", 2: "s2", 3: "s3", 4: "s4"}


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


def bus(k: int) -> str:
    return T(f"bus {k}", f"母线 {k}")


def pu(value: float) -> str:
    return f"{value:.3f} pu"


def kw(value: float, digits: int = 2) -> str:
    return f"{value / 1e3:.{digits}f} kW"


def kvar(value: float, digits: int = 2) -> str:
    return f"{value / 1e3:.{digits}f} kvar".replace("-", MINUS)


def amps(value: float) -> str:
    return f"{value:.1f} A"


# ----------------------------------------------------------------------------- key picture: the solved network

def fig_solution() -> Figure:
    r = result()
    b, br = r["buses"], r["branches"]
    grid = r["from_grid"]
    fig = Figure(470, T("The power flow solved: a voltage at every bus, a current in each cable, a loss in every branch, and the grid supplying the rest",
                        "潮流解出之后：每条母线有电压，每条电缆有电流，每条支路有损耗，其余功率由电网补足"),
                 T("Single-line diagram of the course network with the result of the base case: voltages in per unit, bus 1 as the slack bus; "
                   "generator set off and not drawn. Calculated from assumed data, not measured",
                   "课程网络的单线图，标出基本工况的结果：电压为标幺值，母线 1 是平衡节点；发电机组断开，图中未画。由假设数据计算，不是测量值"),
                 T(f"A single-line diagram from top to bottom with the result written on it. The grid supplies {kw(v(grid['power']))} and "
                   f"{kvar(v(grid['reactive_power']))} at bus 1, which is held at 1.000 per unit. Behind the transformer T1 bus 2 stands at "
                   f"{b['2']['voltage']['abs']:.3f} per unit. Cable A carries {amps(v(br['2-3']['current']))} to bus 3, where the load of 40 kW finds "
                   f"{b['3']['voltage']['abs']:.3f} per unit. Cable B brings the 10 kW of the converter from bus 4, at {b['4']['voltage']['abs']:.3f} per unit.",
                   f"一幅自上而下的单线图，结果直接标在图上。电网在母线 1 送入 {kw(v(grid['power']))} 和 {kvar(v(grid['reactive_power']))}，母线 1 保持 1.000 标幺值。"
                   f"变压器 T1 后面的母线 2 为 {b['2']['voltage']['abs']:.3f} 标幺值。电缆 A 以 {amps(v(br['2-3']['current']))} 送电到母线 3，"
                   f"40 kW 的负载在那里得到 {b['3']['voltage']['abs']:.3f} 标幺值。电缆 B 把变换器的 10 kW 从母线 4 送来，母线 4 为 {b['4']['voltage']['abs']:.3f} 标幺值。"))
    sch = Schematic(fig, y=22)
    sch.part("grid", (11, 3), "down", label=kw(v(grid["power"])), value=kvar(v(grid["reactive_power"])), side="left")
    sch.bus((9, 3), 4, label=bus(1), value=pu(b["1"]["voltage"]["abs"]))
    t1 = sch.part("transformer_2w", (11, 9), inside=("delta", "star_earthed"), label=sym("T", "1"), value=kw(v(br["1-2"]["loss"])))
    bus2 = sch.bus((6, 14), 10, label=bus(2), value=pu(b["2"]["voltage"]["abs"]))
    sch.wire((11, 3), t1.pin("p"))
    sch.wire(t1.pin("s"), bus2.point(5))
    cable_a = sch.part("impedance", (8, 18), label=amps(v(br["2-3"]["current"])), value=kw(v(br["2-3"]["loss"])), side="left", accent=True)
    bus3 = sch.bus((6, 22), 4, label=bus(3), value=pu(b["3"]["voltage"]["abs"]), side="left")
    sch.part("load", bus3.point(2), label=T("load", "负载"), value=kw(v(r["inputs"]["load_power"]), 0))
    sch.wire(bus2.point(2), cable_a.pin("a"))
    sch.wire(cable_a.pin("b"), bus3.point(2))
    cable_b = sch.part("impedance", (14, 18), label=amps(v(br["2-4"]["current"])), value=kw(v(br["2-4"]["loss"])))
    bus4 = sch.bus((12, 22), 4, label=bus(4), value=pu(b["4"]["voltage"]["abs"]))
    conv = sch.part("converter", (14, 25), inside=("3~", "="), open_pins=("b",), label=T("converter", "变换器"), value=kw(v(r["inputs"]["converter_power"]), 0))
    sch.wire(bus2.point(8), cable_b.pin("a"))
    sch.wire(cable_b.pin("b"), bus4.point(2))
    sch.wire(bus4.point(2), conv.pin("a"))
    sch.draw()
    fig.note(T(f"Beside the grid: what it supplies at bus 1. Beside T1 and the cables (A on the left, B on the right): the loss, and for a cable its current above it. "
               f"Loss of the whole network: {kw(v(r['loss']))}. Bus 3 is the lowest, just inside the assumed band of {100 * nd.VOLTAGE_BAND:.0f} %.",
               f"电网旁边：它在母线 1 送入的功率。T1 和两条电缆（左边是 A，右边是 B）旁边：损耗；电缆的损耗上方是它的电流。全网损耗：{kw(v(r['loss']))}。"
               f"母线 3 电压最低，刚好在假设的 {100 * nd.VOLTAGE_BAND:.0f} % 允许范围之内。"))
    return fig


# ----------------------------------------------------------------------------- one Newton step as a loop

def fig_step() -> Figure:
    n = result()["newton"]
    fig = Figure(190, T("One Newton step: from the mismatch, through the Jacobian matrix, to a correction of the voltages",
                        "牛顿法的一步：由不平衡量，经雅可比矩阵，得到电压的修正量"),
                 T("Block diagram of the iteration. The powers of the buses are computed from the present voltages and compared with the given ones. "
                   "A method, drawn for the assumed network; not a measurement",
                   "迭代过程的框图。由当前电压算出各母线的功率，再与给定功率比较。这是一种算法，按假设的电网画出；不是测量值"),
                 T(f"A loop of blocks. The given powers P and Q enter a summing point, where the powers computed from the present voltages are "
                   f"subtracted: the result is the mismatch. A block solves the linear equations of the Jacobian matrix for the correction, the next "
                   f"block adds the correction to the voltage magnitudes and angles, and a return path computes the powers again. For the course "
                   f"network the loop is passed {n['iterations']} times.",
                   f"由方框组成的一个环路。给定功率 P 和 Q 进入求和点，减去由当前电压算出的功率，得到不平衡量。一个方框解雅可比矩阵的线性方程组，求出修正量；"
                   f"下一个方框把修正量加到电压幅值和相角上；返回支路再次计算功率。对课程网络，这个环路走 {n['iterations']} 遍。"))
    bd = BlockDiagram(fig, y=58)
    bd.signal(T("given ", "给定 ") + sym("P") + ", " + sym("Q"))
    error = bd.sum(below=BLOCK_MINUS)
    bd.signal(DELTA + sym("P") + ", " + DELTA + sym("Q"))
    bd.block(sym("J") + "\u00b7" + DELTA + sym("x") + " = " + DELTA + sym("P") + ", " + DELTA + sym("Q"), T("solve", "求解"), accent=True)
    bd.signal(DELTA + sym("x"))
    bd.block(sym("x") + " + " + DELTA + sym("x"), T("correct", "修正"))
    bd.signal(sym("V") + ", " + THETA)
    bd.feedback(to=error, via=[(sym("P") + ", " + sym("Q"), T("from Y and V", "由 Y 和 V 计算"))],
                label=T("repeat until the mismatch is small", "重复，直到不平衡量足够小"))
    bd.draw()
    fig.note(T(f"x: the unknown angles {THETA} and voltage magnitudes V. J: the Jacobian matrix. {DELTA}P, {DELTA}Q: the mismatch, given minus computed.",
               f"x：未知的相角 {THETA} 和电压幅值 V。J：雅可比矩阵。{DELTA}P、{DELTA}Q：不平衡量，即给定值减去计算值。"))
    return fig


# ----------------------------------------------------------------------------- the mismatch round by round

def fig_convergence() -> Figure:
    r = result()
    newton = [v(x) for x in r["newton"]["largest_mismatch"]]
    other = [v(x) for x in r["substitution"]["largest_mismatch"]]
    s = size("small")
    top = s * 1.2
    fig = Figure(top + 190 + s * 2.2, T("Newton-Raphson roughly squares its error at every step; substitution only shrinks it by much the same factor each sweep",
                                        "牛顿-拉夫逊法每一步大致把误差平方；反复代入每一轮只缩小大致相同的比例"),
                 T("Largest mismatch of the power balance (the larger of the mismatches of P and Q, for both methods), in per unit on 100 kVA, logarithmic scale, against the number of rounds, for the base case. "
                   "A calculation on assumed data, not a measurement",
                   "基本工况下功率平衡的最大不平衡量（两种方法都取 P 和 Q 的不平衡量中较大的一个；以 100 kVA 为基准的标幺值，对数刻度）随迭代轮数的变化。基于假设数据的计算结果，不是测量值"),
                 T(f"Two falling curves on a logarithmic scale from 1 down to ten to the minus fifteen per unit, against the number of rounds from 0 to "
                   f"{len(other) - 1}. The Newton-Raphson curve starts at {newton[0]:.1f} and drops ever more steeply, to {newton[1]:.3f} after the first step, "
                   f"and reaches the rounding error of the computer after {len(newton) - 1} iterations. The curve "
                   f"of repeated substitution is nearly a straight line with small ripples on this scale and needs {len(other) - 1} sweeps.",
                   f"对数刻度上两条下降的曲线，纵轴从 1 到 10 的负 15 次方标幺值，横轴是迭代轮数，从 0 到 {len(other) - 1}。牛顿-拉夫逊法的曲线从 {newton[0]:.1f} 开始，"
                   f"下降得越来越陡，第一步后为 {newton[1]:.3f}，{len(newton) - 1} 次迭代后就到达计算机的舍入误差。反复代入的曲线在这个刻度上近似一条略有起伏的直线，需要 {len(other) - 1} 轮。"))
    plot = Plot(fig, 44, top, 384, 190, (0.0, 66.0), (-15.5, 0.5))
    plot.grid(list(POWERS), [unit(POWERS[k], "pu") if k == 0 else POWERS[k] for k in POWERS], zero=False)
    plot.xticks([0, 10, 20, 30, 40, 50, 60], ["0", "10", "20", "30", "40", "50", "60"])
    lg = lambda value: math.log10(max(value, 1e-15))
    plot.curve([(k, lg(value)) for k, value in enumerate(other)], "s2 thick")
    plot.curve([(k, lg(value)) for k, value in enumerate(newton)], "s1 thick")
    for k, value in enumerate(newton):
        plot.marker(k, lg(value), "s1f")
    plot.marker(len(other) - 1, lg(other[-1]), "s2f")
    plot.xaxis()
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T(f"Newton-Raphson: {len(newton) - 1} iterations", f"牛顿-拉夫逊法：{len(newton) - 1} 次迭代")),
                ("line", "s2", T(f"repeated substitution: {len(other) - 1} sweeps", f"反复代入：{len(other) - 1} 轮"))])
    fig.note(T(f"Newton-Raphson, round by round: {', '.join(f'{value:.1e}'.replace('e-0', 'e' + MINUS).replace('e-', 'e' + MINUS) for value in newton)} pu. "
               f"The last value is the rounding error of the arithmetic.",
               f"牛顿-拉夫逊法逐轮的值：{'、'.join(f'{value:.1e}'.replace('e-0', 'e' + MINUS).replace('e-', 'e' + MINUS) for value in newton)} pu。最后一个值是运算的舍入误差。"))
    return fig


# ----------------------------------------------------------------------------- the power balance

def bar_rows(fig: Figure, rows: list[tuple[str, list[tuple[float, str]], str]], top: float, pitch: float, most: float, ticks: list[float], name: str) -> Plot:
    """Rows of stacked bars on one scale: (text above the bar, [(value, fill class)], text at the end of the bar)."""
    s = size("small")
    plot = Plot(fig, 58.0, top, 372.0, pitch * len(rows), (0.0, most), (0.0, 1.0))
    for value in ticks:
        fig.line(plot.px(value), plot.y - 4.0, plot.px(value), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, [unit(f"{value:g}", name) if value == ticks[-1] else f"{value:g}" for value in ticks])
    plot.xaxis()
    bar = pitch - s * 1.5 - 8.0
    for k, (text, parts, tail) in enumerate(rows):
        y = top + k * pitch
        fig.text(plot.x, y + s * 1.0, text, "s num")
        start = 0.0
        for value, cls in parts:
            if value <= 0.0:
                continue
            fig.fill_rect(plot.px(start), y + s * 1.5, max(plot.px(start + value) - plot.px(start) - 1.0, 0.6), bar, cls)
            start += value
        fig.text(plot.px(start) + units(6), y + s * 1.5 + bar / 2 + s * 0.35, tail, "s num")
    return plot


def fig_balance() -> Figure:
    r = result()
    br = r["branches"]
    from_t1, from_b, into_a = v(br["1-2"]["received"]["power"]), -v(br["2-4"]["sent"]["power"]), v(br["2-3"]["sent"]["power"])
    grid, conv, load, loss = v(r["from_grid"]["power"]), v(r["inputs"]["converter_power"]), v(r["inputs"]["load_power"]), v(r["loss"])
    s = size("small")
    pitch = 58.0 if narrow() else 44.0
    fig = Figure(s * 1.4 + pitch * 4 + s * 2.2, T("A solution balances: what enters a bus leaves it, and what enters the network is used or lost",
                                                    "正确的解是平衡的：流入母线的功率等于流出的功率，送入电网的功率不是被用掉就是被损耗"),
                 T("Active power in kW of the base case: into and out of bus 2, and into and out of the whole network. A calculation on assumed data, not a measurement",
                   "基本工况的有功功率（kW）：流入和流出母线 2 的功率，以及送入和离开整个电网的功率。基于假设数据的计算结果，不是测量值"),
                 T(f"Four horizontal bars on a scale from 0 to 50 kW. Into bus 2 come {kw(from_t1)} from the transformer and {kw(from_b)} from cable B, "
                   f"{kw(from_t1 + from_b)} together; out of bus 2 go {kw(into_a)} into cable A, the same. Into the network come {kw(grid)} from the grid "
                   f"and {kw(conv)} from the converter, {kw(grid + conv)} together; out of it go {kw(load)} to the load and {kw(loss)} of losses, the same.",
                   f"0 到 50 kW 刻度上的四条水平条形。流入母线 2 的有：变压器送来的 {kw(from_t1)} 和电缆 B 送来的 {kw(from_b)}，合计 {kw(from_t1 + from_b)}；"
                   f"流出母线 2 进入电缆 A 的是 {kw(into_a)}，两者相等。送入电网的有：电网的 {kw(grid)} 和变换器的 {kw(conv)}，合计 {kw(grid + conv)}；"
                   f"离开电网的有：负载的 {kw(load)} 和损耗 {kw(loss)}，两者相等。"))
    rows = [(T(f"into bus 2: {kw(from_t1)} + {kw(from_b)}", f"流入母线 2：{kw(from_t1)} + {kw(from_b)}"), [(from_t1 / 1e3, "s1f"), (from_b / 1e3, "s2f")], kw(from_t1 + from_b)),
            (T("out of bus 2, into cable A", "流出母线 2，进入电缆 A"), [(into_a / 1e3, "s3f")], kw(into_a)),
            (T(f"into the network: {kw(grid)} + {kw(conv)}", f"送入电网：{kw(grid)} + {kw(conv)}"), [(grid / 1e3, "s1f"), (conv / 1e3, "s2f")], kw(grid + conv)),
            (T(f"out: load {kw(load)} + losses {kw(loss)}", f"离开电网：负载 {kw(load)} + 损耗 {kw(loss)}"), [(load / 1e3, "s3f"), (loss / 1e3, "s4f")], kw(load + loss))]
    bar_rows(fig, rows, s * 1.4, pitch, 55.0, [0.0, 10.0, 20.0, 30.0, 40.0, 50.0], "kW")
    fig.cursor = s * 1.6
    fig.legend([("box", "s1f", T("from the grid, through T1", "来自电网，经 T1")), ("box", "s2f", T("from the converter", "来自变换器")),
                ("box", "s3f", T("towards the load", "送往负载")), ("box", "s4f", T("losses", "损耗"))])
    fig.note(T(f"Reactive power balances in the same way: {kvar(v(r['from_grid']['reactive_power']))} from the grid is {kvar(v(r['inputs']['load_reactive_power']))} "
               f"of the load and {kvar(v(r['reactive_loss']))} taken by the reactances.",
               f"无功功率同样平衡：电网送入的 {kvar(v(r['from_grid']['reactive_power']))} 等于负载的 {kvar(v(r['inputs']['load_reactive_power']))} "
               f"加上各电抗消耗的 {kvar(v(r['reactive_loss']))}。"))
    return fig


# ----------------------------------------------------------------------------- the load at bus 3 (interactive)

@functools.lru_cache(maxsize=None)
def load_row(power: float) -> dict:
    return next(row for row in result()["against_load"] if v(row["load_power"]) == power)


def verdict(row: dict) -> tuple[str, str]:
    return ("bus 3 inside the band", "母线 3 在允许范围内") if row["within_band"]["3"] else ("bus 3 below the band", "母线 3 低于允许范围")


def load_readouts(power: float) -> list[tuple[tuple[str, str], tuple[str, str]]]:
    row = load_row(power)
    voltage, loss = pu(v(row["voltage"]["3"])), kw(v(row["loss"]))
    return [(("Voltage of bus 3", "母线 3 的电压"), (voltage, voltage)), (("Loss of the network", "电网损耗"), (loss, loss)),
            (("Against the voltage band", "对照电压允许范围"), verdict(row))]


def fig_load(power: float | None = None) -> Figure:
    power = nd.LOAD_POWER if power is None else power
    r, row = result(), load_row(power)
    rows = r["against_load"]
    edge = 1.0 - nd.VOLTAGE_BAND
    st, s = size("text"), size("small")
    top, upper_h, lower_h = s * 1.2, 130.0, 66.0
    lower_top = top + upper_h + s * 1.6
    height = lower_top + lower_h + s * 2.4 + st * 1.5 * 4 + 4.0
    values = load_readouts(power)
    current = amps(v(row["cable_a_current"]))
    name = f"{power / 1e3:.0f} kW"
    fig = Figure(height, T("A heavier load pulls bus 3 down towards the edge of the band and beyond, and the loss grows faster than the load",
                           "负载越重，母线 3 的电压越低，直至跌出允许范围；损耗比负载增长得更快"),
                 T("Above: voltage of the four buses in per unit. Below: loss of the network in kW. Both against the load at bus 3 at power factor 0.9 lagging; "
                   "loads other than 40 kW are a variation. Calculated from assumed data, not measured",
                   "上：四条母线的电压（标幺值）。下：电网损耗（kW）。横轴都是母线 3 的负载，功率因数 0.9 滞后；40 kW 以外的负载是对设计的变化。由假设数据计算，不是测量值"),
                 T(f"Two plots against the load at bus 3, from 5 kW to 60 kW. Above, the voltages of the four buses: bus 1 stays at 1 per unit, buses 2 "
                   f"and 4 fall a little, bus 3 falls steeply and crosses the dashed lower edge of the band, {edge:.2f} per unit, between 40 kW and 45 kW. "
                   f"Below, the loss of the network rises along a curve that bends upwards. At {name} bus 3 stands at {values[0][1][0]}, the loss "
                   f"is {values[1][1][0]} and cable A carries {current}.",
                   f"两幅以母线 3 的负载为横轴的曲线图，负载从 5 kW 到 60 kW。上图是四条母线的电压：母线 1 保持 1 标幺值，母线 2 和母线 4 略有下降，"
                   f"母线 3 下降很快，在 40 kW 与 45 kW 之间穿过用虚线画出的允许范围下限 {edge:.2f} 标幺值。下图是电网损耗，曲线向上弯曲。"
                   f"负载为 {name} 时，母线 3 为 {values[0][1][1]}，损耗为 {values[1][1][1]}，电缆 A 的电流为 {current}。"), fixed=True)
    kws = [v(item["load_power"]) / 1e3 for item in rows]
    upper = Plot(fig, 44, top, 384, upper_h, (0.0, 63.0), (0.915, 1.01))
    upper.grid([0.92, 0.96, 1.0], ["0.92", "0.96", unit("1.00", "pu")], zero=False)
    fig.line(upper.x, upper.py(edge), upper.x + upper.w, upper.py(edge), "sec dash")
    lower = Plot(fig, 44, lower_top, 384, lower_h, (0.0, 63.0), (0.0, 5.0))
    lower.grid([0.0, 2.0, 4.0], ["0", "2", unit("4", "kW")], zero=False)
    lower.xticks([0, 10, 20, 30, 40, 50, 60], ["0", "10", "20", "30", "40", "50", unit("60", "kW")])
    x = upper.px(power / 1e3)
    fig.line(x, upper.y, x, lower.y + lower.h, "zero thin")
    for k in (1, 2, 4, 3):
        upper.curve([(a, v(item["voltage"][str(k)])) for a, item in zip(kws, rows)], f"{BUS_CLASS[k]} thick")
    lower.curve([(a, v(item["loss"]) / 1e3) for a, item in zip(kws, rows)], "ink thick")
    for k in (1, 2, 4, 3):
        upper.marker(power / 1e3, v(row["voltage"][str(k)]), f"{BUS_CLASS[k]}f")
    lower.marker(power / 1e3, v(row["loss"]) / 1e3, "inkf")
    lower.xaxis()
    lines = [T(f"load {name}: bus 3 at {values[0][1][0]}", f"负载 {name}：母线 3 电压 {values[0][1][1]}"),
             T(*values[2][1]),
             T(f"loss of the network: {values[1][1][0]}", f"电网损耗：{values[1][1][1]}"),
             T(f"cable A: {current} of {nd.CABLE_AMPACITY:.0f} A", f"电缆 A：{current}，载流量 {nd.CABLE_AMPACITY:.0f} A")]
    y = lower_top + lower_h + s * 2.4
    for line in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, line, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", BUS_CLASS[k], bus(k)) for k in (1, 2, 3, 4)]
               + [("line", "ink", T("loss", "损耗")), ("dash", "sec", T(f"lower edge of the assumed band, {edge:.2f} pu", f"假设的允许范围下限 {edge:.2f} pu"))])
    return fig


def load_step(power: float) -> dict:
    row = load_row(power)
    values = load_readouts(power)
    name = f"{power / 1e3:.0f} kW"
    current = amps(v(row["cable_a_current"]))
    return {
        "number": power / 1e3,
        "value": both(lambda: name),
        "alt": both(lambda: T(f"Load of {name} at bus 3: bus 2 at {pu(v(row['voltage']['2']))}, bus 3 at {values[0][1][0]}, bus 4 at {pu(v(row['voltage']['4']))}; "
                              f"{values[2][1][0]}. Loss of the network {values[1][1][0]}; cable A carries {current} of a rating of {nd.CABLE_AMPACITY:.0f} A.",
                              f"母线 3 的负载为 {name}：母线 2 为 {pu(v(row['voltage']['2']))}，母线 3 为 {values[0][1][1]}，母线 4 为 {pu(v(row['voltage']['4']))}；"
                              f"{values[2][1][1]}。电网损耗 {values[1][1][1]}；电缆 A 的电流为 {current}，载流量为 {nd.CABLE_AMPACITY:.0f} A。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: T(*value))} for label, value in values],
    }


# ----------------------------------------------------------------------------- three changed cases, solved again

def fig_cases() -> Figure:
    cases = result()["cases"]
    s = size("small")
    pitch = 58.0 + s * 1.3 if narrow() else 46.0      # the narrow edition names bus 3 on a second line
    low, high = 1.0 - nd.VOLTAGE_BAND, 1.0 + nd.VOLTAGE_BAND
    order = [("base", T("base case", "基本工况")), ("tap_down", T(f"tap {MINUS}1", "分接头降一档")),
             ("converter_off", T("converter 0 kW", "变换器注入 0 kW")), ("generator_on", T("generator on", "发电机组运行"))]
    volts = {key: {k: v(cases[key]["voltage"][str(k)]) for k in (2, 3, 4)} for key, _ in order}
    fig = Figure(s * 1.4 + pitch * 4 + s * 2.2, T("A tap moves every low-voltage bus, a generator pins its own bus, the small converter moves little",
                                                    "分接头移动所有低压母线，发电机钉住自己的母线，小容量的变换器影响很小"),
                 T("Voltage of buses 2, 3 and 4 in per unit for the base case and three changed cases, each solved again; dashed: the assumed band. "
                   "Calculated from assumed data, not measured",
                   "基本工况和三种改变后的工况（各自重新求解）下母线 2、3、4 的电压（标幺值）；虚线是假设的允许范围。由假设数据计算，不是测量值"),
                 T(f"Four rows of three dots on a scale from 0.94 to 1.06 per unit, with dashed lines at {low:.2f} and {high:.2f}. Base case: bus 3 at "
                   f"{volts['base'][3]:.3f}, buses 2 and 4 near 0.99. One tap step down: all three dots move right by about 0.027, bus 3 to "
                   f"{volts['tap_down'][3]:.3f}. Converter at 0 kW: bus 4 falls onto bus 2 at {volts['converter_off'][2]:.3f} and bus 3 hardly moves. "
                   f"Generator set on: bus 2 at exactly 1.000 and bus 3 at {volts['generator_on'][3]:.3f}.",
                   f"四行，每行三个点，刻度从 0.94 到 1.06 标幺值，在 {low:.2f} 和 {high:.2f} 处有虚线。基本工况：母线 3 为 {volts['base'][3]:.3f}，母线 2 和母线 4 在 0.99 附近。"
                   f"分接头降一档：三个点都向右移动约 0.027，母线 3 到 {volts['tap_down'][3]:.3f}。变换器注入 0 kW：母线 4 落到母线 2 上，为 {volts['converter_off'][2]:.3f}，"
                   f"母线 3 几乎不动。发电机组运行：母线 2 正好是 1.000，母线 3 为 {volts['generator_on'][3]:.3f}。"))
    top = s * 1.4
    plot = Plot(fig, 58.0, top, 372.0, pitch * 4, (0.94, 1.06), (0.0, 1.0))
    ticks = [0.94, 0.96, 0.98, 1.0, 1.02, 1.04, 1.06]
    plot.xticks(ticks[::2], ["0.94", "0.98", "1.02", unit("1.06", "pu")])
    plot.xaxis()
    for k, (key, name) in enumerate(order):
        y = top + k * pitch
        grid = kw(v(cases[key]["from_grid"]["power"]))
        third = T(f"bus 3 at {pu(volts[key][3])}", f"母线 3 为 {pu(volts[key][3])}")
        if narrow():
            fig.text(plot.x, y + s * 1.0, T(f"{name}: grid {grid},", f"{name}：电网 {grid}，"), "s num")
            fig.text(plot.x, y + s * 2.3, third, "s num")
        else:
            fig.text(plot.x, y + s * 1.0, T(f"{name}: grid {grid}, {third}", f"{name}：电网 {grid}，{third}"), "s num")
        strip_top, strip_bottom = y + s * (2.8 if narrow() else 1.5), y + pitch - 3.0
        mid = (strip_top + strip_bottom) / 2
        for value in ticks:
            fig.line(plot.px(value), strip_top, plot.px(value), strip_bottom, "grid thin")
        for value in (low, high):
            fig.line(plot.px(value), strip_top, plot.px(value), strip_bottom, "sec dash")
        fig.line(plot.px(volts[key][3]), mid, plot.px(max(volts[key][2], volts[key][4])), mid, "zero thin")
        for b in (2, 4, 3):
            fig.dot(plot.px(volts[key][b]), mid, f"{BUS_CLASS[b]}f")
    fig.cursor = s * 1.6
    fig.legend([("dot", f"{BUS_CLASS[b]}f", bus(b)) for b in (2, 3, 4)] + [("dash", "sec", T("edges of the assumed band", "假设的允许范围上下限"))])
    fig.note(T(f"Each row names what the grid supplies at bus 1 and the voltage of bus 3. Tap {MINUS}1: one step down on the 11 kV winding. With the converter at 0 kW no current flows in "
               "cable B, so bus 4 has the voltage of bus 2 and its dot covers that of bus 2.",
               "每行标出电网在母线 1 送入的功率和母线 3 的电压。分接头降一档：11 kV 绕组少一档匝数。变换器注入 0 kW 时电缆 B 中没有电流，所以母线 4 的电压等于母线 2 的电压，它的点盖住了母线 2 的点。"))
    return fig


FIGURES = {
    "ps06-solution": fig_solution,
    "ps06-step": fig_step,
    "ps06-convergence": fig_convergence,
    "ps06-balance": fig_balance,
    "ps06-load": fig_load,
    "ps06-cases": fig_cases,
}

INTERACTIVE = {
    "ps06-load": {
        "parameter": {"id": "load-power", "kind": "range", "label": lambda: T("Load at bus 3", "母线 3 的负载")},
        "steps": lab.LOAD_STEPS, "default": nd.LOAD_POWER,
        "frame": fig_load, "describe": load_step,
    },
}
