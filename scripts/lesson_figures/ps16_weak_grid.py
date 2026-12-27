"""Figures of the lesson "Weak grids and the short-circuit ratio" (Power Systems, lesson 16), drawn from
labs/power-systems/ps_weak_grid.py. The weak connection is an assumed variant of the course network that describes no
real site, and the loop of the PLL is a stated model: no figure is a measurement. The circuit is drawn with the
schematic kit and the loop with the block-diagram kit."""
from __future__ import annotations

import functools
import math

import network_design as nd
import ps_weak_grid as lab
from figure_tools import MINUS, OMEGA, BlockDiagram, Figure, Plot, Schematic, T, both, narrow, size, sym, units, v

OUT = "assets/power-systems/modern-grids"
PREFIX = "ps16-"
DEFAULT = 1.5        # the short-circuit ratio the worked example computes with: the weakest connection of the design
POWER_AXIS = 3.0     # pu: the right edge of the plots of voltage against power; a presentation choice
THETA, OMEGA_SMALL, DELTA, DELTA_SMALL = "\u03b8", "\u03c9", "\u0394", "\u03b4"


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


@functools.lru_cache(maxsize=None)
def row(ratio: float) -> dict:
    return next(item for item in result()["weak"] if v(item["short_circuit_ratio"]) == ratio)


def pu(quantity: dict, digits: int = 3) -> str:
    return f"{v(quantity):.{digits}f} pu"


def kw(quantity: dict) -> str:
    return f"{v(quantity) / 1e3:.2f} kW"


def clipped(points: list[tuple[float, float]], edge: float) -> list[list[tuple[float, float]]]:
    """The pieces of a curve that lie left of `edge`, each ended on the edge by a straight line between two points."""
    pieces, piece = [], []
    for a, b in zip(points, points[1:]):
        if a[0] <= edge:
            piece = piece or [a]
            if b[0] <= edge:
                piece.append(b)
            else:
                share = (edge - a[0]) / (b[0] - a[0])
                piece.append((edge, a[1] + share * (b[1] - a[1])))
                pieces.append(piece)
                piece = []
        elif b[0] <= edge:
            share = (edge - a[0]) / (b[0] - a[0])
            piece = [(edge, a[1] + share * (b[1] - a[1])), b]
    return pieces + ([piece] if piece else [])


# ----------------------------------------------------------------------------- key picture: the weak connection

def fig_connection() -> Figure:
    r, item = result(), row(DEFAULT)
    point = item["at_reference"]
    x = f"{pu(item['reactance'])}, {v(item['reactance_ohm']):.1f} {OMEGA}"
    current = f"{v(point['current']):.1f} pu"
    fig = Figure(330, T("On a weak connection the converter's own current moves the voltage it measures",
                        "在弱连接上，变换器自身的电流会改变它测得的电压"),
                 T(f"The weak connection of the course network, one phase, per unit on the converter's rating of {v(r['converter']['rating']) / 1e3:.2f} kVA: "
                   f"shown for a short-circuit ratio of {DEFAULT:g}. Calculated from assumed data, not measured",
                   f"课程网络的弱连接，取一相，以变换器额定容量 {v(r['converter']['rating']) / 1e3:.2f} kVA 为基准的标幺值：图示为短路比 {DEFAULT:g}。由假设数据计算，不是测量值"),
                 T(f"A circuit from top to bottom. A stiff source of 1 per unit feeds, through a reactance of {x.replace(OMEGA, 'ohm')}, the connection point. "
                   f"There the converter stands as a current source that injects {current} of active current. The voltage at the connection point is "
                   f"{pu(point['voltage'])}, less than that of the source.",
                   f"一个自上而下的电路。1 标幺值的刚性电源经 {x.replace(OMEGA, '欧')} 的电抗接到并网点。变换器在并网点处是一个电流源，注入 {current} 的有功电流。"
                   f"并网点电压为 {pu(point['voltage'])}，低于电源电压。"))
    sch = Schematic(fig, y=24)
    source = sch.part("source_ac", (2, 3), label=T("stiff source", "刚性电源"), value="1 pu", side="left")
    sch.part("ground", source.pin("n"))
    grid = sch.part("inductor", (8, 4), label=T("grid reactance", "电网电抗"), value=x)
    bus = sch.bus((5, 7), 6, label=T("connection point", "并网点"), value=pu(point["voltage"]))
    conv = sch.part("source_current", (8, 10), label=T("converter", "变换器"), value=current, accent=True)
    sch.wire(source.pin("p"), (8, 1), grid.pin("a"))
    sch.wire(grid.pin("b"), bus.point(3))
    sch.wire(bus.point(3), conv.pin("p"))
    sch.part("ground", conv.pin("n"))
    sch.draw()
    fig.note(T(f"Reactance in per unit on the converter's rating: one over the short-circuit ratio. The converter's {current} of active current, "
               f"{v(point['current_a']):.1f} A RMS, is the current that gives {nd.CONVERTER_POWER / 1e3:.0f} kW at nominal voltage; here it gives {kw(point['power_w'])}.",
               f"以变换器额定容量为基准的电抗标幺值：短路比的倒数。变换器 {current} 的有功电流（有效值 {v(point['current_a']):.1f} A）在额定电压下对应 "
               f"{nd.CONVERTER_POWER / 1e3:.0f} kW；在这里只送出 {kw(point['power_w'])}。"))
    return fig


# ----------------------------------------------------------------------------- voltage against injected power (interactive)

def voltage_readouts(ratio: float) -> list[tuple[tuple[str, str], str]]:
    item = row(ratio)
    point = item["at_reference"]
    return [(("Reactance", "电抗"), f"{pu(item['reactance'])}, {v(item['reactance_ohm']):.2f} {OMEGA}"),
            (("Power limit", "功率极限"), f"{v(item['power_limit']):.2f} pu, {kw(item['power_limit_w'])}"),
            ((f"At {v(point['current']):.1f} pu of current", f"电流为 {v(point['current']):.1f} pu 时"), f"{pu(point['voltage'])}, {kw(point['power_w'])}")]


def fig_voltage(ratio: float | None = None) -> Figure:
    ratio = DEFAULT if ratio is None else ratio
    item = row(ratio)
    point = item["at_reference"]
    st, s = size("text"), size("small")
    top, tall = s * 1.2, 180.0
    height = top + tall + s * 3.2 + st * 1.5 * 3 + 4.0
    values = voltage_readouts(ratio)
    limit = v(item["power_limit"])
    current = f"{v(point['current']):.1f} pu"
    fig = Figure(height, T("The weaker the connection, the sooner the voltage gives way: the limit is half the short-circuit ratio",
                           "连接越弱，电压垮得越早：功率极限是短路比的一半"),
                 T(f"Voltage at the connection point in pu of nominal against the active power the converter injects there at unity power factor, in pu of its "
                   f"rating; stiff source of 1 pu behind a pure reactance. The plot ends at {POWER_AXIS:g} pu; curves that go on are cut there. Calculated from "
                   f"assumed data, not measured",
                   f"并网点电压（以额定电压为基准的标幺值）随变换器在该点以单位功率因数注入的有功功率（以其额定容量为基准的标幺值）的变化；纯电抗后面是 1 pu 的刚性电源。"
                   f"图到 {POWER_AXIS:g} pu 为止，超出的曲线在此截断。由假设数据计算，不是测量值"),
                 T(f"A plot of voltage against injected power with six curves, one for each short-circuit ratio from 1.5 to 20. Each starts at 1 per unit, "
                   f"falls as the power rises, turns back at its limit at a voltage of 0.707 per unit and returns to zero along a lower branch. The curve for a "
                   f"ratio of {ratio:g} is drawn strongly: its limit is {limit:.2f} per unit of power. A dot on it marks the converter with {current} of "
                   f"active current: {pu(point['voltage'])} and {v(point['power']):.3f} per unit of power. A dashed vertical line marks the rating.",
                   f"一幅电压随注入功率变化的图，共六条曲线，对应短路比 1.5 到 20。每条曲线从 1 标幺值出发，随功率增大而下降，在功率极限处（电压 0.707 标幺值）折回，"
                   f"沿下半支回到零。短路比为 {ratio:g} 的曲线用粗线画出：功率极限为 {limit:.2f} 标幺值。曲线上的圆点是有功电流为 {current} 的变换器："
                   f"电压 {pu(point['voltage'])}，功率 {v(point['power']):.3f} 标幺值。竖直虚线是额定容量。"),
                 fixed=True)
    plot = Plot(fig, 44.0, top, 386.0, tall, (0.0, POWER_AXIS), (0.0, 1.1))
    plot.grid([0.0, 0.5, 1.0], ["0", "0.5", "1.0"], zero=False)
    for value in (1.0, 2.0, 3.0):
        fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
    plot.xaxis()
    plot.xticks([0.0, 1.0, 2.0, 3.0], ["0", "1", "2", "3 pu"])
    fig.line(plot.px(1.0), plot.y, plot.px(1.0), plot.y + plot.h, "sec dash")
    for other in lab.RATIOS:
        if other != ratio:
            for piece in clipped(lab.curve(lab.reactance(other)), POWER_AXIS):
                plot.curve(piece, "sec thin")
    for piece in clipped(lab.curve(lab.reactance(ratio)), POWER_AXIS):
        plot.curve(piece, "s1 thick")
    if limit <= POWER_AXIS:
        fig.circle(plot.px(limit), plot.py(v(item["voltage_at_limit"])), units(4.5), "s1")
    plot.marker(v(point["power"]), v(point["voltage"]), "s1f")
    fig.text(plot.x, top - s * 0.5, T("voltage at the connection point", "并网点电压"), "s secf")
    fig.text(plot.x + plot.w / 2.0, plot.y + plot.h + s * 2.6, T("injected active power", "注入的有功功率"), "s secf", "middle")
    where = (T(f"limit {values[1][1]}, beyond the plot", f"功率极限 {values[1][1]}，在图外") if limit > POWER_AXIS
             else T(f"limit {values[1][1]}, at the ring", f"功率极限 {values[1][1]}，见圆环"))
    lines = [T(f"ratio {ratio:g}: reactance {values[0][1]}", f"短路比 {ratio:g}：电抗 {values[0][1]}"), where,
             T(f"with {current} of current: {values[2][1]}", f"电流为 {current} 时：{values[2][1]}")]
    y = top + tall + s * 3.2
    for line in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, line, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", "s1", T("the chosen ratio", "所选的短路比")), ("line", "sec", T("the other ratios of the design", "设计中的其余短路比")),
                ("dot", "s1f", T(f"converter with {current} of active current", f"有功电流为 {current} 的变换器")),
                ("dash", "sec", T("rating of the converter", "变换器的额定容量"))])
    return fig


def voltage_step(ratio: float) -> dict:
    values = voltage_readouts(ratio)
    name = f"{ratio:g}"
    return {
        "number": ratio,
        "value": both(lambda: name),
        "alt": both(lambda: T(f"At a short-circuit ratio of {name} the reactance is {values[0][1]} and the power limit at unity power factor is {values[1][1]}. "
                              f"With {values[2][0][0][3:]} the converter sees {values[2][1].split(', ')[0]} and delivers {values[2][1].split(', ')[1]}.",
                              f"短路比为 {name} 时，电抗为 {values[0][1]}，单位功率因数下的功率极限为 {values[1][1]}。"
                              f"{values[2][0][1]}，变换器处的电压为 {values[2][1].split(', ')[0]}，送出 {values[2][1].split(', ')[1]}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: value)} for label, value in values],
    }


# ----------------------------------------------------------------------------- what reactive power does to the limit

def fig_reactive() -> Figure:
    r, item = result(), row(DEFAULT)
    s = size("small")
    x = v(item["reactance"])
    hold, room = item["holding_nominal_voltage"], item["with_reactive_power"]
    power = v(hold["power"])
    cases = [("s1", 0.0, T("no reactive power", "不发无功"), item["power_limit"]),
             ("s2", v(hold["reactive_power"]), T(f"supplies {v(hold['reactive_power_var']) / 1e3:.2f} kvar", f"发出 {v(hold['reactive_power_var']) / 1e3:.2f} kvar"), hold["power_limit"]),
             ("s3", v(room["reactive_power"]), T(f"supplies {v(r['converter']['reactive_room']) / 1e3:.2f} kvar", f"发出 {v(r['converter']['reactive_room']) / 1e3:.2f} kvar"),
              room["power_limit"])]
    top = s * 1.2
    fig = Figure(top + 180.0 + s * 4.0, T("Reactive power supplied at the connection point lifts the voltage and moves the limit out",
                                          "在并网点发出无功功率，能抬高电压，并把功率极限向外推"),
                 T(f"Voltage at the connection point in pu of nominal against the injected active power in pu of the converter's rating, at a short-circuit ratio of "
                   f"{DEFAULT:g}, for three values of the reactive power the converter supplies there. Calculated from assumed data, not measured",
                   f"短路比为 {DEFAULT:g} 时，并网点电压（以额定电压为基准的标幺值）随注入有功功率（以变换器额定容量为基准的标幺值）的变化，"
                   f"对应变换器在该点发出的三种无功功率。由假设数据计算，不是测量值"),
                 T(f"A plot with three curves of voltage against injected power at a short-circuit ratio of {DEFAULT:g}. Without reactive power the curve "
                   f"starts at 1 per unit and turns back at {v(item['power_limit']):.2f} per unit of power, left of a dashed line at {power:.1f}, the power "
                   f"of the design. With {v(hold['reactive_power']):.1f} per unit of reactive power the curve starts higher, passes through nominal voltage "
                   f"exactly on the dashed line and turns back at {v(hold['power_limit']):.2f}. With all the reactive power the rating leaves, "
                   f"{v(room['reactive_power']):.3f} per unit, it starts higher still and turns back at {v(room['power_limit']):.2f}.",
                   f"短路比为 {DEFAULT:g} 时电压随注入功率变化的三条曲线。不发无功时，曲线从 1 标幺值出发，在功率 {v(item['power_limit']):.2f} 标幺值处折回，"
                   f"位于 {power:.1f}（设计功率）处竖直虚线的左侧。发出 {v(hold['reactive_power']):.1f} 标幺值的无功时，曲线起点更高，恰好在虚线上经过额定电压，"
                   f"在 {v(hold['power_limit']):.2f} 处折回。发出额定容量剩下的全部无功 {v(room['reactive_power']):.3f} 标幺值时，起点更高，在 {v(room['power_limit']):.2f} 处折回。"))
    plot = Plot(fig, 44.0, top, 386.0, 180.0, (0.0, 1.25), (0.0, 1.4))
    plot.grid([0.0, 0.5, 1.0], ["0", "0.5", "1.0"], zero=False)
    for value in (0.5, 1.0):
        fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
    plot.xaxis()
    plot.xticks([0.0, 0.5, 1.0], ["0", "0.5", "1 pu"])
    fig.line(plot.px(power), plot.y, plot.px(power), plot.y + plot.h, "sec dash")
    for cls, reactive, _, limit in cases:
        plot.curve(lab.curve(x, reactive), f"{cls} thick")
        fig.circle(plot.px(v(limit)), plot.py(math.sqrt((1.0 + 2.0 * x * reactive) / 2.0)), units(4.5), cls)
    plot.marker(power, 1.0, "s2f")
    fig.text(plot.x, top - s * 0.5, T("voltage at the connection point", "并网点电压"), "s secf")
    fig.text(plot.x + plot.w / 2.0, plot.y + plot.h + s * 2.6, T("injected active power", "注入的有功功率"), "s secf", "middle")
    fig.cursor = s * 0.6
    fig.legend([("line", cls, name) for cls, _, name, _ in cases]
               + [("dash", "sec", T(f"{nd.CONVERTER_POWER / 1e3:.0f} kW, {power:.1f} pu", f"{nd.CONVERTER_POWER / 1e3:.0f} kW，{power:.1f} pu"))])
    fig.note(T(f"Rings: the limits, {v(item['power_limit']):.2f}, {v(hold['power_limit']):.2f} and {v(room['power_limit']):.2f} pu. Dot: with "
               f"{pu(hold['reactive_power'], 1)} of reactive power, {v(hold['reactive_power_var']) / 1e3:.2f} kvar, the converter delivers "
               f"{nd.CONVERTER_POWER / 1e3:.0f} kW at nominal voltage, with {pu(hold['current'])} of its rated current. The two rings with reactive power are limits "
               f"of the network equation, not powers this converter can give: its current there would be {v(hold['current_at_limit']):.2f} and "
               f"{pu(room['current_at_limit'], 2)}, above its assumed limit of {nd.CONVERTER_CURRENT_LIMIT:g} pu.",
               f"圆环：功率极限，分别为 {v(item['power_limit']):.2f}、{v(hold['power_limit']):.2f} 和 {v(room['power_limit']):.2f} pu。圆点：发出 "
               f"{pu(hold['reactive_power'], 1)}（{v(hold['reactive_power_var']) / 1e3:.2f} kvar）的无功功率时，变换器在额定电压下送出 "
               f"{nd.CONVERTER_POWER / 1e3:.0f} kW，电流为额定电流的 {pu(hold['current'])}。发无功时的两个圆环是网络方程的极限，不是这台变换器能送出的功率："
               f"那里的电流将是 {v(hold['current_at_limit']):.2f} 和 {pu(room['current_at_limit'], 2)}，超过它假设的限值 {nd.CONVERTER_CURRENT_LIMIT:g} pu。"))
    return fig


# ----------------------------------------------------------------------------- the loop of the PLL with the grid reactance

def fig_loop() -> Figure:
    r, item = result(), row(DEFAULT)
    p = item["pll"]
    fig = Figure(230, T("The grid reactance weakens the loop of the PLL and adds a second, positive feedback",
                        "电网电抗削弱锁相环的环路，并加进第二条正反馈"),
                 T("Block diagram of the PLL of a converter that injects the active current id through a grid inductance L, for small "
                   "changes about the operating point. A model with an ideal current source and an unfiltered measurement; assumed data, not a measurement",
                   "变换器经电网电感 L 注入有功电流 id 时锁相环的框图，针对工作点附近的小变化。模型采用理想电流源和未经滤波的测量；假设数据，不是测量值"),
                 T(f"A block diagram from left to right. The angle of the stiff source enters a summing junction, from which the angle of the PLL is subtracted. "
                   f"The difference passes a block with the gain cosine of delta zero and enters a second summing junction. A PI controller turns the sum into "
                   f"the frequency correction, which an integrator turns into the angle of the PLL. The angle returns to the first junction. The frequency "
                   f"correction also returns, through a block L times i d over V, to the second junction with a plus sign: a positive feedback.",
                   f"一幅自左向右的框图。刚性电源的相角进入求和点，在那里减去锁相环的相角。差值经过增益为 cos δ0 的方框，进入第二个求和点。"
                   f"PI 调节器把和变成频率修正量，积分器再把它变成锁相环的相角。相角回到第一个求和点。频率修正量还经过方框 L·i_d/V，以正号回到第二个求和点：这是一条正反馈。"))
    bd = BlockDiagram(fig, y=40)
    bd.signal(sym(THETA, "g"))
    error = bd.sum(below=MINUS)
    bd.block(sym("E") + " cos " + sym(DELTA_SMALL, "0"), T("what is left", "剩下的部分"))
    add = bd.sum(below="+")
    bd.signal(sym("v", "q"))
    bd.block("1/" + sym("V"), T("nominal", "额定值"))
    pi = bd.block(sym("K", "p") + " + " + sym("K", "i") + "/" + sym("s"), "PI", accent=True)
    bd.signal(DELTA + sym(OMEGA_SMALL))
    bd.block(glyph="integrator", sub=T("to angle", "积分成相角"))
    bd.signal(sym(THETA))
    bd.feedback(to=add, take=pi, via=[(sym("L") + sym("i", "d"), T("grid", "电网"))])
    bd.feedback(to=error, level=2, label=T("the angle of the PLL's axes", "锁相环坐标轴的相角"))
    bd.draw()
    fig.cursor = size("small") * 0.6
    fig.note(T(f"{THETA}g: angle of the stiff source, E its peak phase voltage. {THETA}: angle of the PLL. {DELTA_SMALL}0: angle of the connection-point voltage "
               f"ahead of the source. V: nominal peak phase voltage, {v(r['pll']['nominal_voltage_peak']):.1f} V, here equal to E; Kp and Ki act on vq / V. At a short-circuit ratio of {DEFAULT:g} with {pu(result()['converter']['active_current'], 1)} of active "
               f"current: cos {DELTA_SMALL}0 = {v(p['gain_left']):.3f}; Kp L id / V = {v(p['feedback']):.3f} with the design's Kp = {v(r['pll']['kp']):.1f} rad/s.",
               f"{THETA}g：刚性电源的相角，E 是它的相电压峰值。{THETA}：锁相环的相角。{DELTA_SMALL}0：并网点电压超前电源的角度。V：额定相电压峰值 {v(r['pll']['nominal_voltage_peak']):.1f} V，这里等于 E；Kp 和 Ki 作用在 vq / V 上。"
               f"短路比 {DEFAULT:g}、有功电流 {pu(result()['converter']['active_current'], 1)} 时：cos {DELTA_SMALL}0 = {v(p['gain_left']):.3f}；"
               f"按设计的 Kp = {v(r['pll']['kp']):.1f} rad/s，Kp L id / V = {v(p['feedback']):.3f}。"))
    return fig


# ----------------------------------------------------------------------------- the leading coefficient against the natural frequency of the PLL

MARGIN_AXIS = 120.0   # Hz: the right edge of the plot of the leading coefficient; a presentation choice


def fig_margin() -> Figure:
    r = result()
    s = size("small")
    design = v(r["pll"]["bandwidth"])
    weakest = row(lab.RATIOS[0])
    edge = v(weakest["pll"]["loses_stability_at"])
    shown = [(lab.RATIOS[0], "s1"), (lab.RATIOS[1], "s2"), (lab.RATIOS[2], "s3")]
    top = s * 1.2
    fig = Figure(top + 180.0 + s * 4.0, T(f"The design's PLL of {design:g} Hz keeps a positive leading coefficient at every ratio; a faster one loses it first on the weakest connection",
                                          f"设计的 {design:g} Hz 锁相环在各个短路比下首项系数都为正；更快的锁相环最先在最弱的连接上使它降到零"),
                 T(f"The leading coefficient of the loop, 1 {MINUS} Kp L id / V: what remains of the proportional path, against the natural frequency of the PLL, for the "
                   f"short-circuit ratios of the design with {pu(r['converter']['active_current'], 1)} of active current and a damping ratio of "
                   f"{v(r['pll']['damping']):g}. Below zero the modelled loop is unstable. A model without filter, delay or current loop on assumed data, not a measurement",
                   f"环路的首项系数 1 {MINUS} Kp L id / V，即比例通道还剩下的部分，随锁相环自然频率的变化；对应设计的各个短路比，有功电流 {pu(r['converter']['active_current'], 1)}，"
                   f"阻尼比 {v(r['pll']['damping']):g}。低于零时模型中的环路不稳定。模型没有滤波、延时和电流环，基于假设数据，不是测量值"),
                 T(f"A plot with six straight lines that start at one for a natural frequency of zero and fall as the frequency rises; the weaker the "
                   f"connection, the steeper the line. A dashed vertical line marks the design's {design:g} hertz, where every line is still well above zero: "
                   f"{v(weakest['pll']['margin']):.2f} for a ratio of {lab.RATIOS[0]:g}. The line for a ratio of {lab.RATIOS[0]:g} crosses zero at "
                   f"{edge:.1f} hertz, the line for {lab.RATIOS[1]:g} at {v(row(lab.RATIOS[1])['pll']['loses_stability_at']):.1f} hertz and the line for "
                   f"{lab.RATIOS[2]:g} at {v(row(lab.RATIOS[2])['pll']['loses_stability_at']):.1f} hertz. The region below zero is shaded.",
                   f"图中有六条直线，自然频率为零时都从一出发，随频率升高而下降；连接越弱，直线越陡。竖直虚线是设计的 {design:g} 赫兹，在那里每条直线都远高于零："
                   f"短路比 {lab.RATIOS[0]:g} 时为 {v(weakest['pll']['margin']):.2f}。短路比 {lab.RATIOS[0]:g} 的直线在 {edge:.1f} 赫兹处过零，"
                   f"{lab.RATIOS[1]:g} 的在 {v(row(lab.RATIOS[1])['pll']['loses_stability_at']):.1f} 赫兹，{lab.RATIOS[2]:g} 的在 "
                   f"{v(row(lab.RATIOS[2])['pll']['loses_stability_at']):.1f} 赫兹。零以下的区域涂了底色。"))
    low = -0.4
    plot = Plot(fig, 44.0, top, 386.0, 180.0, (0.0, MARGIN_AXIS), (low, 1.1))
    fig.fill_rect(plot.x, plot.py(0.0), plot.w, plot.py(low) - plot.py(0.0), "accent")
    plot.grid([0.0, 0.5, 1.0], ["0", "0.5", "1.0"])
    ticks = [20.0 * k for k in range(int(MARGIN_AXIS / 20.0) + 1)]      # even ticks: 0, 20, ... 120 Hz
    for value in ticks[1:]:
        fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, [f"{value:g}" for value in ticks])
    fig.line(plot.px(design), plot.y, plot.px(design), plot.y + plot.h, "sec dash")

    def line(ratio: float) -> list[tuple[float, float]]:
        cross = v(row(ratio)["pll"]["loses_stability_at"])
        end = min(MARGIN_AXIS, cross * (1.0 - low))
        return [(0.0, 1.0), (end, 1.0 - end / cross)]

    for ratio in lab.RATIOS[3:]:
        plot.curve(line(ratio), "sec thin")
    for ratio, cls in shown:
        plot.curve(line(ratio), f"{cls} thick")
        plot.marker(design, v(row(ratio)["pll"]["margin"]), f"{cls}f")
    fig.circle(plot.px(edge), plot.py(0.0), units(4.5), "s1")
    plot.label(design, low, T("unstable", "不稳定"), dx=units(8), dy=-units(6), cls="s secf")
    fig.text(plot.x, top - s * 0.5, f"1 {MINUS} " + sym("K", "p") + sym("L") + sym("i", "d") + "/" + sym("V"), "s secf", raw=True)
    fig.text(plot.x + plot.w / 2.0, plot.y + plot.h + s * 2.6, T("natural frequency of the PLL in Hz", "锁相环的自然频率（Hz）"), "s secf", "middle")
    fig.cursor = s * 0.6
    fig.legend([("line", cls, T(f"ratio {ratio:g}", f"短路比 {ratio:g}")) for ratio, cls in shown]
               + [("line", "sec", T("ratios " + ", ".join(f"{ratio:g}" for ratio in lab.RATIOS[3:]), "短路比 " + "、".join(f"{ratio:g}" for ratio in lab.RATIOS[3:]))),
                  ("dash", "sec", T(f"the design, {design:g} Hz", f"设计值 {design:g} Hz"))])
    fig.note(T(f"At {design:g} Hz: " + ", ".join(f"{v(row(ratio)['pll']['margin']):.3f}" for ratio, _ in shown) + " at ratios of "
               + ", ".join(f"{ratio:g}" for ratio, _ in shown) + f". Ring: at a ratio of {lab.RATIOS[0]:g} the coefficient reaches zero at {edge:.1f} Hz "
               "in this model, whose closed loop's own frequency runs away before that point: the real boundary lies lower and is not computed here. "
               "A natural frequency other than the design's is a variation.",
               f"{design:g} Hz 时：短路比 " + "、".join(f"{ratio:g}" for ratio, _ in shown) + " 对应 "
               + "、".join(f"{v(row(ratio)['pll']['margin']):.3f}" for ratio, _ in shown) + f"。圆环：短路比 {lab.RATIOS[0]:g} 时，在这个模型里系数于 {edge:.1f} Hz 处降到零；"
               "在此之前模型中闭环自身的频率就已失控：实际的边界更低，这里不计算。不同于设计值的自然频率是一种变化情形。"))
    return fig


FIGURES = {
    "ps16-connection": fig_connection,
    "ps16-voltage": fig_voltage,
    "ps16-reactive": fig_reactive,
    "ps16-loop": fig_loop,
    "ps16-margin": fig_margin,
}

INTERACTIVE = {
    "ps16-voltage": {
        "parameter": {"id": "short-circuit-ratio", "kind": "range", "label": lambda: T("Short-circuit ratio", "短路比")},
        "steps": lab.RATIOS, "default": DEFAULT,
        "frame": fig_voltage, "describe": voltage_step,
    },
}
