"""Figures of the lesson "DC networks: from the DC link to HVDC" (Power Systems, lesson 19), drawn from
labs/power-systems/ps_dc_network.py. The feeder and the two sources are the DC variant of feeder B of the course
network, an assumed design that describes no real site; every figure is a calculation on it, none is a measurement.
The two feeders and the DC link are drawn with the schematic kit; the link describes no real project."""
from __future__ import annotations

import functools

import network_design as nd
import ps_dc_network as lab
from figure_tools import OMEGA, Figure, Plot, Schematic, T, both, narrow, size, sym, unit, units, v

OUT = "assets/power-systems/modern-grids"
PREFIX = "ps19-"
DROOP_RANGE = (0.5, 10.5)      # per cent, in every frame of the interactive figure
CURRENT_RANGE = (5.6, 7.0)     # A, in every frame of the interactive figure
VOLTAGE_RANGE = (750.0, 802.0) # V, in every frame of the interactive figure
ZOOM = ((6.2, 6.7), (777.6, 780.4))   # A and V: the window of the lower plot of the droop figure


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


@functools.lru_cache(maxsize=None)
def row(droop: float) -> dict:
    return next(item for item in result()["against_droop"] if v(item["droop"]) == droop)


def kw(value: float) -> str:
    return f"{value / 1e3:.0f} kW"


def pct(value: float, digits: int = 2) -> str:
    return f"{100.0 * value:.{digits}f} %"


def droop_name(droop: float) -> str:
    return f"{100.0 * droop:.0f} %"


# ----------------------------------------------------------------------------- key picture: the two feeders

def fig_feeders() -> Figure:
    r = result()
    ac, dc = r["ac"], r["dc"]
    power = kw(v(r["inputs"]["power"]))
    z = f"{v(ac['conductor_resistance']):.3f} + j{v(ac['conductor_reactance']):.3f} {OMEGA}"
    ohm = f"{v(dc['conductor_resistance']):.3f} {OMEGA}"
    fig = Figure(380, T("The same cable carries the same power with three conductors of AC or with two conductors of DC",
                        "同一种电缆输送同样的功率：交流用三根导体，直流用两根导体"),
                 T(f"Two circuits: {power} over the {v(r['inputs']['length']):.0f} m of cable B, above with three-phase AC at {v(ac['voltage']):.0f} V between "
                   f"lines (RMS), below with DC at {v(dc['voltage']):.0f} V between the poles. Assumed data, not a measurement",
                   f"两个电路：经 {v(r['inputs']['length']):.0f} m 的电缆 B 输送 {power}，上面是线电压 {v(ac['voltage']):.0f} V（有效值）的三相交流，"
                   f"下面是两极之间 {v(dc['voltage']):.0f} V 的直流。假设数据，不是测量值"),
                 T(f"Two circuits one above the other. Above, a three-phase source of {v(ac['voltage']):.0f} volts feeds a load of {power} through three "
                   f"conductors, each an impedance of {v(ac['conductor_resistance']):.3f} ohms of resistance and {v(ac['conductor_reactance']):.3f} ohms of "
                   f"reactance; each carries {v(ac['current']):.2f} amperes. Below, a DC source of {v(dc['voltage']):.0f} volts feeds the same load through "
                   f"two conductors, each a resistance of {v(dc['conductor_resistance']):.3f} ohms; they carry {v(dc['current']):.1f} amperes.",
                   f"上下两个电路。上面，{v(ac['voltage']):.0f} 伏的三相电源经三根导体向 {power} 的负载供电，每根导体是电阻 {v(ac['conductor_resistance']):.3f} 欧、"
                   f"电抗 {v(ac['conductor_reactance']):.3f} 欧的阻抗，各流过 {v(ac['current']):.2f} 安。下面，{v(dc['voltage']):.0f} 伏的直流电源经两根导体向同样的负载供电，"
                   f"每根导体是 {v(dc['conductor_resistance']):.3f} 欧的电阻，流过 {v(dc['current']):.1f} 安。"))
    sch = Schematic(fig, y=30)
    sch.box(0, 0, 8, 8, [T("AC source", "交流电源"), f"{v(ac['voltage']):.0f} V"])
    sch.box(22, 0, 8, 8, [T("load", "负载"), power])
    for k, y in enumerate((2, 4, 6)):
        part = sch.part("impedance", (15, y), "left", label=z if k == 2 else None, side="below")
        sch.wire((8, y), part.pin("a"))
        sch.wire(part.pin("b"), (22, y))
    sch.arrow((9, 1.2), (12, 1.2), f"{v(ac['current']):.2f} A", cls="sec", side="above")
    sch.box(0, 13, 8, 6, [T("DC source", "直流电源"), f"{v(dc['voltage']):.0f} V"])
    sch.box(22, 13, 8, 6, [T("load", "负载"), power])
    for k, y in enumerate((14, 18)):
        part = sch.part("resistor", (15, y), "left", label=ohm, side="below")
        sch.wire((8, y), part.pin("a"))
        sch.wire(part.pin("b"), (22, y))
    sch.arrow((9, 13.2), (12, 13.2), f"{v(dc['current']):.1f} A", cls="sec", side="above")
    sch.draw()
    fig.cursor = size("small") * 0.4
    fig.note(T(f"AC: unity power factor, RMS current in each line. Loss in the cable: {v(ac['loss']):.0f} W with AC, {v(dc['loss']):.0f} W with DC. "
               f"The converters that a DC feeder needs at its ends are not drawn and not counted.",
               f"交流：功率因数为 1，图中为每根线的电流有效值。电缆损耗：交流 {v(ac['loss']):.0f} W，直流 {v(dc['loss']):.0f} W。"
               f"直流馈线两端需要的变换器没有画出，也没有计入。"))
    return fig


# ----------------------------------------------------------------------------- current, loss and voltage drop compared

def fig_compare() -> Figure:
    r = result()
    ac, dc, peak = r["ac"], r["dc"], r["dc_at_equal_peak"]
    s = size("small")
    rows = [
        ("s1f", T(f"AC {v(ac['voltage']):.0f} V, 3 conductors", f"交流 {v(ac['voltage']):.0f} V，3 根导体"), ac),
        ("s2f", T(f"DC {v(peak['voltage']):.0f} V, 2 conductors", f"直流 {v(peak['voltage']):.0f} V，2 根导体"), peak),
        ("s2f", T(f"DC {v(dc['voltage']):.0f} V, 2 conductors", f"直流 {v(dc['voltage']):.0f} V，2 根导体"), dc),
    ]
    bar = 14.0
    pitch = s * 1.9 + bar + 12.0
    top = s * 1.4
    fig = Figure(top + pitch * len(rows) + s * 2.2, T("At the peak of the AC voltage, DC loses as much in two conductors as AC in three; at twice the AC voltage it loses half",
                                                      "直流电压等于交流电压峰值时，两根导体的损耗与交流三根导体相同；等于交流电压的两倍时，损耗减半"),
                 T(f"Loss in W in the {v(r['inputs']['length']):.0f} m of cable B for {kw(v(r['inputs']['power']))}; each row also gives the current in a "
                   f"conductor and the voltage drop in per cent of the nominal voltage. Calculated from assumed data, not measured",
                   f"经 {v(r['inputs']['length']):.0f} m 的电缆 B 输送 {kw(v(r['inputs']['power']))} 时的损耗（W）；每行还给出每根导体的电流和电压损耗占额定电压的百分数。"
                   f"由假设数据计算，不是测量值"),
                 T(f"Three horizontal bars on a scale from 0 to 50 watts. Three-phase AC at {v(ac['voltage']):.0f} volts: {v(ac['current']):.2f} amperes in each "
                   f"of three conductors, {v(ac['loss']):.0f} watts, a drop of {pct(v(ac['drop_relative']))}. DC at {v(peak['voltage']):.0f} volts, the peak "
                   f"of the AC voltage between two lines: {v(peak['current']):.2f} amperes in two conductors, {v(peak['loss']):.0f} watts, "
                   f"{pct(v(peak['drop_relative']))}. DC at {v(dc['voltage']):.0f} volts: {v(dc['current']):.1f} amperes, {v(dc['loss']):.0f} watts, "
                   f"{pct(v(dc['drop_relative']))}.",
                   f"同一刻度（0 到 50 瓦）上的三条水平条形。{v(ac['voltage']):.0f} 伏三相交流：三根导体各流过 {v(ac['current']):.2f} 安，损耗 {v(ac['loss']):.0f} 瓦，"
                   f"电压损耗 {pct(v(ac['drop_relative']))}。{v(peak['voltage']):.0f} 伏直流（交流线电压的峰值）：两根导体流过 {v(peak['current']):.2f} 安，"
                   f"损耗 {v(peak['loss']):.0f} 瓦，{pct(v(peak['drop_relative']))}。{v(dc['voltage']):.0f} 伏直流：{v(dc['current']):.1f} 安，"
                   f"{v(dc['loss']):.0f} 瓦，{pct(v(dc['drop_relative']))}。"))
    plot = Plot(fig, 58.0, top, 372.0, pitch * len(rows), (0.0, 50.0), (0.0, float(len(rows))))
    for value in (0, 10, 20, 30, 40, 50):
        fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
    plot.xticks([0, 10, 20, 30, 40, 50], ["0", "10", "20", "30", "40", unit("50", "W")])
    plot.xaxis()
    for k, (cls, name, case) in enumerate(rows):
        y = plot.y + k * pitch
        digits = 1 if case is dc else 2
        fig.text(plot.x + units(4), y + s * 1.25, T(f"{name}: {v(case['current']):.{digits}f} A, {pct(v(case['drop_relative']))}",
                                                   f"{name}：{v(case['current']):.{digits}f} A，{pct(v(case['drop_relative']))}"), "s num")
        fig.fill_rect(plot.x, y + s * 1.7, plot.px(v(case["loss"])) - plot.x, bar, cls)
        fig.text(plot.px(v(case["loss"])) + units(6), y + s * 1.7 + bar / 2 + s * 0.35, f"{v(case['loss']):.0f} W", "s num")
    fig.cursor = s * 1.6
    fig.note(T(f"{v(peak['voltage']):.0f} V is the peak of {v(ac['voltage']):.0f} V RMS between two lines; {v(dc['voltage']):.0f} V is the DC link voltage "
               f"of the design. The percentage is the drop along the cable against the nominal voltage: phase voltage for AC, pole-to-pole for DC. "
               f"At unity power factor the cable's reactance does not enter the AC figure to first order.",
               f"{v(peak['voltage']):.0f} V 是两线之间 {v(ac['voltage']):.0f} V 有效值的峰值；{v(dc['voltage']):.0f} V 是课程设计的直流母线电压。"
               f"百分数是电缆上的电压损耗与额定电压之比：交流取相电压，直流取两极之间的电压。功率因数为 1 时，电缆的电抗在一阶近似下不进入交流的这个数值。"))
    return fig


# ----------------------------------------------------------------------------- a DC link between two AC networks

def fig_link() -> Figure:
    fig = Figure(470, T("In a DC link one station holds the DC voltage and the other sets the power; a voltage-source station also sets the reactive power of its own AC side",
                        "直流联络中，一端换流站控制直流电压，另一端控制功率；电压源型换流站还设定本侧交流电网的无功功率"),
                 T("Single-line diagram of a DC link between two AC networks. A drawing of the principle: no number and no real link; not a measurement",
                   "连接两个交流电网的直流联络的单线图。原理示意图：不含数值，也不代表任何实际工程；不是测量值"),
                 T("A single-line diagram from top to bottom: AC network 1, a busbar, converter station 1, the DC line, converter station 2, a busbar, "
                   "AC network 2. Station 1 holds the DC voltage and station 2 sets the power. An arrow beside the DC line shows the active power going "
                   "from station 1 to station 2; an arrow at each station points to its own busbar and shows reactive power, which each station sets "
                   "by itself.",
                   "一幅自上而下的单线图：交流电网 1、母线、换流站 1、直流线路、换流站 2、母线、交流电网 2。换流站 1 控制直流电压，换流站 2 控制功率。"
                   "直流线路旁的箭头表示有功功率从换流站 1 送往换流站 2；每个换流站旁各有一个指向本侧母线的箭头，表示无功功率，由各站自行设定。"))
    sch = Schematic(fig, y=24)
    sch.part("grid", (8, 3), "down", label=T("AC network 1", "交流电网 1"), side="right")
    bus1 = sch.bus((5, 3), 6)
    one = sch.part("converter", (8, 7), inside=("3~", "="), label=T("station 1", "换流站 1"), value=T("holds the DC voltage", "控制直流电压"), accent=True)
    line = sch.part("impedance", (8, 13), label=T("DC line", "直流线路"))
    two = sch.part("converter", (8, 19), inside=("=", "3~"), label=T("station 2", "换流站 2"), value=T("sets the power", "控制功率"), accent=True)
    bus2 = sch.bus((5, 23), 6)
    sch.part("grid", (8, 23), label=T("AC network 2", "交流电网 2"), side="right")
    sch.wire(bus1.point(3), one.pin("a"))
    sch.wire(one.pin("b"), line.pin("a"))
    sch.wire(line.pin("b"), two.pin("a"))
    sch.wire(two.pin("b"), bus2.point(3))
    sch.arrow((6.5, 11.5), (6.5, 14.5), sym("P"), side="left")
    sch.arrow((5, 7.5), (5, 4.5), sym("Q", "1"), cls="s1", side="left")
    sch.arrow((5, 18.5), (5, 21.5), sym("Q", "2"), cls="s1", side="left")
    sch.draw()
    fig.cursor = size("small") * 0.4
    fig.note(T("P: active power through the link, here from network 1 to network 2. Q1, Q2: the reactive power each station exchanges with its own "
               "network; none passes through the DC line. The two networks need not be in step. A station sets its reactive power when it is built from "
               "voltage-source converters, such as those of the multilevel lesson; a station with thyristors absorbs reactive power and cannot set it freely.",
               "P：经直流联络输送的有功功率，这里从电网 1 送往电网 2。Q1、Q2：各换流站与本侧电网交换的无功功率；无功功率不经过直流线路。两个电网不必同步。由电压源型变换器（如多电平逆变器一课中的变换器）构成的换流站才能设定自己的无功功率；"
               "由晶闸管构成的换流站要吸收无功功率，不能自由设定。"))
    return fig


# ----------------------------------------------------------------------------- the droop line and the cable drops

def fig_droop_lines() -> Figure:
    r = result()
    sh = r["sharing"]
    v0, rd, rated = v(sh["no_load_voltage"]), v(sh["droop_resistance"]), v(r["inputs"]["source_rated_current"])
    bus = v(sh["bus_voltage"])
    points = [(v(i), v(u)) for i, u in zip(sh["current"], sh["terminal_voltage"])]
    drops = [v(item) for item in sh["cable_drop"]]
    lengths = [v(item) for item in r["inputs"]["source_lengths"]]
    line = lambda current: v0 - rd * current
    s = size("small")
    top, h1, gap, h2 = 8.0, 80.0, s * 3.4, 170.0
    fig = Figure(top + h1 + gap + h2 + s * 2.0, T("Both sources sit on the same droop line; the one behind the longer cable must sit higher on it, at a smaller current",
                                                   "两个电源在同一条下垂线上；电缆较长的那个必须位于线上更高的位置，电流也就更小"),
                 T(f"Voltage at the terminals of a source in V against its current in A, droop {droop_name(v(sh['droop']))}: above, the whole line up to the "
                   f"rated {rated:.1f} A; below, the shaded window enlarged, with the drop along each cable down to the bus. Calculated from assumed data, not measured",
                   f"电源端电压（V）与其电流（A）的关系，下垂 {droop_name(v(sh['droop']))}：上图是到额定 {rated:.1f} A 为止的整条下垂线；"
                   f"下图是阴影窗口的放大，并画出每条电缆上直到母线的电压降落。由假设数据计算，不是测量值"),
                 T(f"Two plots. The upper one shows a straight line falling from {v0:.0f} volts at no current to {line(rated):.0f} volts at {rated:.1f} amperes, "
                   f"with a small shaded window near the middle. The lower one enlarges the window: two points on the line, source 1 at "
                   f"{points[0][0]:.2f} amperes and {points[0][1]:.2f} volts, source 2 at {points[1][0]:.2f} amperes and {points[1][1]:.2f} volts. From each "
                   f"point a vertical bar goes down to a dashed level at {bus:.1f} volts, the bus voltage: {drops[0]:.2f} volts for source 1 and "
                   f"{drops[1]:.2f} volts for source 2.",
                   f"两幅图。上图是一条直线，从零电流时的 {v0:.0f} 伏降到 {rated:.1f} 安时的 {line(rated):.0f} 伏，中部附近有一个小的阴影窗口。下图把窗口放大："
                   f"线上有两个点，电源 1 在 {points[0][0]:.2f} 安、{points[0][1]:.2f} 伏，电源 2 在 {points[1][0]:.2f} 安、{points[1][1]:.2f} 伏。"
                   f"从每个点向下各有一条竖线，到达 {bus:.1f} 伏的虚线，即母线电压：电源 1 为 {drops[0]:.2f} 伏，电源 2 为 {drops[1]:.2f} 伏。"))
    whole = Plot(fig, 44, top, 384, h1, (0.0, rated), (750.0, 805.0))
    whole.grid([760, 780, 800], ["760", "780", unit("800", "V")], zero=False)
    (x0, x1), (y0, y1) = ZOOM
    fig.rect(whole.px(x0) - units(3), whole.py(y1) - units(3), whole.px(x1) - whole.px(x0) + units(6), whole.py(y0) - whole.py(y1) + units(6), "accent f")
    whole.curve([(0.0, v0), (rated, line(rated))], "ink thick")
    whole.xticks([0, 2.5, 5, 7.5, 10, rated], ["0", "2.5", "5", "7.5", "10", unit(f"{rated:.1f}", "A")])
    whole.xaxis()
    zoom = Plot(fig, 44, top + h1 + gap, 384, h2, ZOOM[0], ZOOM[1])
    zoom.grid([778, 779, 780], ["778", "779", unit("780", "V")], zero=False)
    fig.line(zoom.x, zoom.py(bus), zoom.x + zoom.w, zoom.py(bus), "sec dash")
    zoom.label(x0, bus, T(f"bus: {bus:.1f} V", f"母线：{bus:.1f} V"), dx=units(4), dy=s * 1.2, cls="s secf")
    zoom.curve([(x0, line(x0)), (x1, line(x1))], "ink thick")
    for (current, voltage), cls in zip(points, ("s1", "s2")):
        fig.line(zoom.px(current), zoom.py(voltage), zoom.px(current), zoom.py(bus), cls + " thick")
        fig.dot(zoom.px(current), zoom.py(voltage), cls + "f")
    zoom.xticks([6.2, 6.3, 6.4, 6.5, 6.6, 6.7], ["6.2", "6.3", "6.4", "6.5", "6.6", unit("6.7", "A")])
    zoom.xaxis()
    fig.cursor = s * 1.6
    fig.legend([("line", "ink", T(f"droop line: {v0:.0f} V less {rd:.1f} {OMEGA} times the current", f"下垂线：{v0:.0f} V 减去 {rd:.1f} {OMEGA} 乘以电流")),
                ("line", "s1", T(f"source 1, {lengths[0]:.0f} m: {points[0][0]:.2f} A, cable drop {drops[0]:.2f} V",
                                 f"电源 1，{lengths[0]:.0f} m：{points[0][0]:.2f} A，电缆电压降落 {drops[0]:.2f} V")),
                ("line", "s2", T(f"source 2, {lengths[1]:.0f} m: {points[1][0]:.2f} A, cable drop {drops[1]:.2f} V",
                                 f"电源 2，{lengths[1]:.0f} m：{points[1][0]:.2f} A，电缆电压降落 {drops[1]:.2f} V"))])
    return fig


# ----------------------------------------------------------------------------- the droop (interactive)

def readouts(droop: float) -> list[tuple[tuple[str, str], str]]:
    item = row(droop)
    return [(("Sharing error", "分担误差"), pct(v(item["sharing_error"]))),
            (("Bus voltage", "母线电压"), f"{v(item['bus_voltage']):.1f} V"),
            (("Currents of the two sources", "两个电源的电流"), f"{v(item['current'][0]):.2f} A / {v(item['current'][1]):.2f} A")]


@functools.lru_cache(maxsize=1)
def sweep() -> list[tuple[float, float, float, float]]:
    """(droop in per cent, current of source 1, current of source 2, bus voltage) along the range of the figure."""
    r = result()
    power, lengths = v(r["inputs"]["power"]), tuple(v(item) for item in r["inputs"]["source_lengths"])
    out = []
    first, last = 100.0 * lab.DROOPS[0], 100.0 * lab.DROOPS[-1]
    for k in range(int(round((last - first) * 10)) + 1):
        percent = first + 0.1 * k
        item = lab.share(percent / 100.0, power, lengths)
        out.append((percent, v(item["current"][0]), v(item["current"][1]), v(item["bus_voltage"])))
    return out


def fig_sharing(droop: float | None = None) -> Figure:
    droop = nd.DC_DROOP if droop is None else droop
    item = row(droop)
    values = [value for _, value in readouts(droop)]
    power = v(result()["inputs"]["power"])
    bus, currents = v(item["bus_voltage"]), [v(c) for c in item["current"]]
    st, s = size("text"), size("small")
    h1, gap, h2 = 110.0, s * 1.2, 90.0
    height = 8.0 + h1 + gap + h2 + s * 1.9 + st * 1.5 * 2 + 4.0
    name = droop_name(droop)
    percent = 100.0 * droop
    fig = Figure(height, T("More droop brings the two currents together and lets the bus voltage sag: sharing is bought with voltage",
                           "下垂越大，两个电流越接近，母线电压也跌得越多：均流是用电压换来的"),
                 T(f"Above: current of each source in A; below: bus voltage in V; both against the droop in per cent, from {100 * lab.DROOPS[0]:.0f} to "
                   f"{100 * lab.DROOPS[-1]:.0f}: a variation, the design has {100 * nd.DC_DROOP:.0f}. A constant-power load of {kw(power)}. "
                   f"Calculated from assumed data, not measured",
                   f"上图：每个电源的电流（A）；下图：母线电压（V）；横轴都是下垂的百分数，从 {100 * lab.DROOPS[0]:.0f} 到 {100 * lab.DROOPS[-1]:.0f}："
                   f"这是一种变化，课程设计取 {100 * nd.DC_DROOP:.0f}。恒功率负载 {kw(power)}。由假设数据计算，不是测量值"),
                 T(f"Two plots against the droop, one above the other, with a vertical marker at a droop of {name}. Above, the currents of the two "
                   f"sources: far apart at a small droop and closer as the droop grows; at the marker they are {currents[0]:.2f} amperes for source 1 and "
                   f"{currents[1]:.2f} amperes for source 2, a sharing error of {values[0]}. Below, the bus voltage falls almost in a straight line as "
                   f"the droop grows; at the marker it is {values[1]}.",
                   f"上下两幅以下垂为横轴的图，在下垂 {name} 处有一条竖直标记线。上图是两个电源的电流：下垂小时相差很大，下垂增大时逐渐接近；"
                   f"在标记处电源 1 为 {currents[0]:.2f} 安，电源 2 为 {currents[1]:.2f} 安，分担误差为 {values[0]}。下图中母线电压随下垂增大几乎沿直线下降；"
                   f"在标记处为 {values[1]}。"), fixed=True)
    points = sweep()
    upper = Plot(fig, 44, 8, 384, h1, DROOP_RANGE, CURRENT_RANGE)
    upper.grid([5.8, 6.2, 6.6, 7.0], ["5.8", "6.2", "6.6", unit("7.0", "A")], zero=False)
    lower = Plot(fig, 44, 8 + h1 + gap, 384, h2, DROOP_RANGE, VOLTAGE_RANGE)
    lower.grid([760, 780, 800], ["760", "780", unit("800", "V")], zero=False)
    fig.line(upper.px(percent), upper.y, upper.px(percent), lower.y + lower.h, "sec dash thin")
    upper.curve([(d, (a + b) / 2.0) for d, a, b, _ in points], "s3")
    upper.curve([(d, a) for d, a, _, _ in points], "s1 thick")
    upper.curve([(d, b) for d, _, b, _ in points], "s2 thick")
    upper.marker(percent, currents[0], "s1f")
    upper.marker(percent, currents[1], "s2f")
    lower.curve([(d, u) for d, _, _, u in points], "s4 thick")
    lower.marker(percent, bus, "s4f")
    ticks = [100.0 * value for value in lab.DROOPS]
    lower.xticks(ticks, [f"{tick:.0f}" for tick in ticks[:-1]] + [unit(f"{ticks[-1]:.0f}", "%")])
    lower.xaxis()
    lines = [T(f"droop {name}: bus voltage {values[1]}", f"下垂 {name}：母线电压 {values[1]}"),
             T(f"currents {values[2]}: sharing error {values[0]}", f"电流 {values[2]}：分担误差 {values[0]}")]
    y = 8.0 + h1 + gap + h2 + s * 1.9
    for text in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, text, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", "s1", T("source 1, 200 m of cable", "电源 1，电缆 200 m")), ("line", "s2", T("source 2, 400 m of cable", "电源 2，电缆 400 m")),
                ("line", "s3", T("equal share", "平均分担")), ("line", "s4", T("bus voltage", "母线电压"))])
    return fig


def sharing_step(droop: float) -> dict:
    item = row(droop)
    values = readouts(droop)
    name = droop_name(droop)
    return {
        "number": round(100.0 * droop, 6),
        "value": both(lambda: name),
        "alt": both(lambda: T(f"Droop {name}: the bus stands at {values[1][1]}, {pct(v(item['sag_relative']))} below its no-load voltage. The two sources "
                              f"carry {values[2][1]}, a sharing error of {values[0][1]}.",
                              f"下垂 {name}：母线电压为 {values[1][1]}，比空载电压低 {pct(v(item['sag_relative']))}。两个电源的电流为 {values[2][1]}，"
                              f"分担误差为 {values[0][1]}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: value)} for label, value in values],
    }


FIGURES = {
    "ps19-feeders": fig_feeders,
    "ps19-compare": fig_compare,
    "ps19-link": fig_link,
    "ps19-droop-lines": fig_droop_lines,
    "ps19-sharing": fig_sharing,
}

INTERACTIVE = {
    "ps19-sharing": {
        "parameter": {"id": "droop", "kind": "range", "label": lambda: T("Droop of each source", "每个电源的下垂")},
        "steps": lab.DROOPS, "default": nd.DC_DROOP,
        "frame": fig_sharing, "describe": sharing_step,
    },
}
