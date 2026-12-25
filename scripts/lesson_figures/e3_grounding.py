"""Figures of the lesson "Grounding and shielding" (practice lesson E3), drawn from labs/power-electronics/
emi_grounding.py. Every curve and bar is a calculation on lumped elements with assumed geometry: none is a
measurement and none imitates an instrument. The key picture is a schematic drawn with the schematic kit."""
from __future__ import annotations

import functools
import math

import emi_grounding as lab
from figure_tools import MINUS, MU, OMEGA, Figure, Plot, Schematic, T, both, log_ticks, narrow, size, sym, unit, units, v

OUT = "assets/power-electronics/layout-and-emi"
PREFIX = "e3-"


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


def amps(quantity: dict, digits: int = 2) -> str:
    return f"{v(quantity):.{digits}f} A"


def pf(quantity: dict, digits: int = 0) -> str:
    return f"{1e12 * v(quantity):.{digits}f} pF"


def nf(value: float) -> str:
    return f"{1e9 * value:g} nF"


# ----------------------------------------------------------------------------- key picture

def fig_paths() -> Figure:
    fig = Figure(330, T("Current pushed through a stray capacitance returns to the leg: through a capacitor beside it, or out through earth and the supply",
                        "经寄生电容流出的电流总要回到桥臂：要么经它旁边的电容，要么绕道大地和电源"),
                 T("One half-bridge leg, the stray capacitances of its switch node (dashed) and the two ways the chassis current returns; a circuit model, not to scale",
                   "一个半桥桥臂、开关节点的寄生电容（虚线）以及机壳电流返回的两条路径；电路模型，不按比例"),
                 T("A circuit. A half-bridge leg of two MOSFETs stands between the rails of the DC link, with the DC-link capacitor at its left. "
                   "From the switch node two dashed capacitors lead away: one upwards across the barrier of the gate driver to the control side, which "
                   "carries the signal-reference symbol, and one to the right to the chassis. From the chassis one capacitor, highlighted, leads "
                   "straight back to the lower rail: the local return. The other way leads to the right past the protective-earth symbol, "
                   "through a resistor that stands for the supply, and all the way round below the circuit back to the lower rail.",
                   "一幅电路图。由两只 MOSFET 组成的半桥桥臂接在直流母线的正、负母线之间，左边是直流母线电容。开关节点引出两只虚线电容："
                   "一只向上跨过栅极驱动的隔离栅到控制侧，控制侧画有信号参考点符号；另一只向右接到机壳。从机壳出发，一只突出显示的电容直接回到负母线："
                   "这是就近返回的路径。另一条路向右经过保护接地符号，穿过代表电源的电阻，再从电路下方绕一大圈回到负母线。"))
    sch = Schematic(fig, y=24)
    top, low, node_y = 6, 16, 11
    link = sch.part("capacitor", (2, node_y), label=sym("C", "dc"), side="left")
    upper, lower, mid = sch.leg(8, top, "mosfet", gap=2)
    sch.wire(link.pin("a"), (2, top), upper.pin("d"))
    sch.wire(link.pin("b"), (2, low), lower.pin("s"))
    sch.node(mid)
    # the stray capacitances of the switch node
    stray = sch.part("capacitor", (18, node_y), "left", label=sym("C", "s"), cls="sec dash")
    sch.wire(mid, (13, node_y), stray.pin("a"), cls="sec dash")
    barrier = sch.part("capacitor", (13, 7), label=sym("C", "iso"), cls="sec dash", side="right")
    sch.wire((13, node_y), barrier.pin("b"), cls="sec dash")
    sch.box(10, 0, 7, 3, [T("control" if narrow() else "control side", "控制侧")])
    sch.wire(barrier.pin("a"), (13, 3), cls="sec dash")
    sch.wire((17, 1.5), (19, 1.5))
    sch.part("ground_signal", (19, 1.5), label=T("signal ref.", "信号参考"), side="right")
    # the chassis and the two ways back
    sch.wire(stray.pin("b"), (22, node_y), cls="sec dash")
    ret = sch.part("capacitor", (18, low), "left", label=sym("C", "ret"), accent=True, side="below")
    sch.wire(lower.pin("s"), ret.pin("a"))
    sch.wire(ret.pin("b"), (22, low), (22, node_y))
    sch.wire((22, low), (22, 17.5))
    sch.part("ground_chassis", (22, 17.5), label=T("chassis", "机壳"), side="right")
    supply = sch.part("resistor", (29, 13.5), label=sym("R"), side="right")
    sch.wire((22, node_y), (29, node_y), supply.pin("a"))
    sch.part("ground_earth", (24.5, node_y), label="PE", side="below")
    sch.wire(supply.pin("b"), (29, 20.5), (0, 20.5), (0, low), (2, low))
    sch.arrow((21.5, 12), (21.5, 15), T("local", "就近"), cls="s1", side="left")
    sch.arrow((23, 10.5), (28, 10.5), T("through earth", "经大地"), cls="s2", side="above")
    sch.draw()
    fig.note(T("PE: protective earth. R: the supply as the earth conductor sees it. Only the chassis current is followed; the connection of the signal reference to the power circuit is not drawn.",
               "PE：保护接地。R：从保护接地导体看到的电源。图中只追踪机壳电流；信号参考点与功率电路的连接没有画出。"))
    return fig


# ----------------------------------------------------------------------------- the current of each capacitance

T0, T1 = 30.0, 150.0   # ns after the gate command: the window of the edge that the figures show


def window(points):
    """Thin a trace of the lab to the window of the figures: (time in ns, value)."""
    return [(1e9 * t, y) for k, (t, y) in enumerate(points) if T0 <= 1e9 * t <= T1 and k % 3 == 0]


def fig_pulses() -> Figure:
    r = result()
    edge, caps = r["edge"], r["capacitances"]
    rise, swing, slope, peak = 1e9 * v(edge["rise_time_10_90"]), v(edge["swing"]), v(edge["steepest_dv_dt"]), v(edge["peak_voltage"])
    rows = [("load_cable_to_screen", "s4", T("load cable", "负载电缆")), ("tab_to_heat_sink", "ink", T("tab to heat sink", "器件底板到散热器")),
            ("isolation_barrier", "s3", T("driver barrier", "驱动隔离栅"))]
    fig = Figure(250, T("While the switch node jumps, every capacitance on it carries a pulse of current, and the ringing after the jump keeps it going",
                        "开关节点跳变期间，接在它上面的每个电容都流过一个电流脉冲；跳变后的振荡让电流继续流动"),
                 T("Switch node in V and the current through three stray capacitances in A, against time after the gate command in ns; "
                   "the turn-off of the circuit model, not a measurement",
                   "开关节点电压（V）和三个寄生电容中的电流（A）随栅极指令之后时间（ns）的变化；电路模型的关断过程，不是测量值"),
                 T(f"Two plots over 120 nanoseconds. Above, the switch node rises from zero to {swing:.0f} V, from 10 to 90 percent in {rise:.1f} ns "
                   f"and at up to {slope / 1e9:.1f} V/ns, overshoots to {peak:.0f} V and rings. Below, three current pulses of the same shape "
                   f"that grow with the edge, drop steeply at its end and then swing about zero: "
                   f"{amps(caps['load_cable_to_screen']['peak_current'])} through {pf(caps['load_cable_to_screen']['capacitance'])} of load cable, "
                   f"{amps(caps['tab_to_heat_sink']['peak_current'])} through {pf(caps['tab_to_heat_sink']['capacitance'], 1)} from tab to heat sink and "
                   f"{amps(caps['isolation_barrier']['peak_current'])} through {pf(caps['isolation_barrier']['capacitance'])} of the gate driver's barrier.",
                   f"120 纳秒内的两幅曲线。上面是开关节点从零升到 {swing:.0f} V：从 10 % 到 90 % 用时 {rise:.1f} ns，最陡处 {slope / 1e9:.1f} V/ns，"
                   f"过冲到 {peak:.0f} V 后振荡。下面是形状相同的三个电流脉冲，随跳变沿增大，在跳变结束时陡降，然后围绕零摆动：负载电缆的 "
                   f"{pf(caps['load_cable_to_screen']['capacitance'])} 中流过 {amps(caps['load_cable_to_screen']['peak_current'])}，器件底板到散热器的 "
                   f"{pf(caps['tab_to_heat_sink']['capacitance'], 1)} 中流过 {amps(caps['tab_to_heat_sink']['peak_current'])}，栅极驱动隔离栅的 "
                   f"{pf(caps['isolation_barrier']['capacitance'])} 中流过 {amps(caps['isolation_barrier']['peak_current'])}。"))
    s = size("small")
    trace = lab.edge_of("off")
    top = Plot(fig, 44, s * 1.3, 380, 70, (T0, T1), (0.0, 900.0))
    top.grid([0.0, 400.0, 800.0], ["0", "400", unit("800", "V")])
    top.curve(window(zip(trace.time, trace.volts)), "sec thick")
    low = Plot(fig, 44, top.y + top.h + s * 1.6, 380, 110, (T0, T1), (-1.2, 2.8))
    low.grid([-1.0, 0.0, 1.0, 2.0], [f"{MINUS}1", "0", "1", unit("2", "A")])
    for key, cls, _ in rows:
        c = v(caps[key]["capacitance"])
        low.curve(window(zip(trace.time, [c * rate for rate in trace.rate_at])), cls + " thick")
    low.xaxis()
    low.xticks([40, 60, 80, 100, 120, 140], ["40", "60", "80", "100", "120", unit("140", "ns")])
    fig.cursor = s * 1.6
    fig.legend([("line", cls, f"{name}, {pf(caps[key]['capacitance'], 1 if key == 'tab_to_heat_sink' else 0)}: {amps(caps[key]['peak_current'])}")
                for key, cls, name in rows])
    fig.note(T(f"The edge is that of the circuit model of the device lessons, steepest slope {slope / 1e9:.1f} V/ns; the capacitances are assumed, the barrier's as in the gate-drive lesson.",
               f"跳变沿取自器件各课的电路模型，最陡斜率 {slope / 1e9:.1f} V/ns；电容均为假设值，隔离栅的电容与栅极驱动一课相同。"))
    return fig


# ----------------------------------------------------------------------------- the way back (interactive)

def return_case(c_return: float) -> lab.LocalReturn:
    return lab.LocalReturn(lab.edge_of("off"), v(result()["capacitances"]["into_chassis"]["capacitance"]), c_return)


def return_row(c_return: float) -> dict:
    return next(row for row in result()["local_return"]["steps"] if abs(v(row["return_capacitance"]) - c_return) < 1e-15)


def return_values(c_return: float) -> list[tuple[tuple[str, str], str]]:
    row = return_row(c_return)
    return [(("Peak through earth", "经大地的峰值"), amps(row["peak_earth_current"])),
            (("Kept local at the peak", "峰值时就近返回"), f"{100 * v(row['share_kept_local']):.0f} %"),
            (("Time constant", "时间常数"), f"{1e9 * v(row['time_constant']):.0f} ns")]


def fig_return(c_return: float = lab.C_RETURN) -> Figure:
    r = result()
    without, row = r["local_return"]["without_capacitor"], return_row(c_return)
    chassis = r["capacitances"]["into_chassis"]
    values = return_values(c_return)
    s = size("small")
    fig = Figure(s * 3.3 + 190, T("A capacitor beside the leg takes the fast part of the current; what still leaves through earth is slower and smaller",
                                  "桥臂旁的电容接走电流中快的部分；仍经大地流出的部分变慢、变小"),
                 T(f"Current into the chassis ({pf(chassis['capacitance'], 1)} of stray capacitance) on its two ways back, in A, against time after the "
                   f"gate command in ns; supply taken as {v(r['local_return']['supply_resistance_to_earth']):.0f} {OMEGA} to earth, assumed; a calculation",
                   f"流入机壳的电流（寄生电容 {pf(chassis['capacitance'], 1)}）沿两条返回路径的大小（A）随栅极指令之后时间（ns）的变化；"
                   f"电源对地按假设的 {v(r['local_return']['supply_resistance_to_earth']):.0f} {OMEGA} 计；计算结果"),
                 T(f"Three curves over 120 nanoseconds. Dashed, the current through the earth conductor without a return capacitor: a pulse of "
                   f"{amps(without['peak_earth_current'])} followed by ringing. With {nf(c_return)} from the DC link to the chassis, the current "
                   f"through that capacitor, and the current through the earth conductor, which peaks at {values[0][1]} and then decays with a time "
                   f"constant of {values[2][1]}, while the capacitor gives back what it took.",
                   f"120 纳秒内的三条曲线。虚线是没有返回电容时保护接地导体中的电流：峰值 {amps(without['peak_earth_current'])} 的脉冲，随后振荡。"
                   f"直流母线到机壳接 {nf(c_return)} 时，一条是流过这只电容的电流，另一条是保护接地导体中的电流：峰值 {values[0][1]}，"
                   f"随后以 {values[2][1]} 的时间常数衰减，电容则把它接走的电荷慢慢放回。"), fixed=True)
    plot = Plot(fig, 44, s * 1.3, 380, 190, (T0, T1), (-2.0, 7.5))
    plot.grid([-2.0, 0.0, 2.0, 4.0], [f"{MINUS}2", "0", "2", unit("4", "A")])
    reference, case = return_case(0.0), return_case(c_return)
    plot.curve(window(zip(reference.edge.time, reference.earth)), "sec dash")
    plot.curve(window(zip(case.edge.time, case.local)), "s1 thick")
    plot.curve(window(zip(case.edge.time, case.earth)), "s2 thick")
    plot.marker(1e9 * v(row["time_of_peak"]), max(case.earth, key=abs), "s2f")
    plot.xaxis()
    plot.xticks([40, 60, 80, 100, 120, 140], ["40", "60", "80", "100", "120", unit("140", "ns")])
    names = (T("through earth", "经大地"), T("kept local", "就近返回"), T("time constant", "时间常数"))
    lines = [sym("C", "ret", f" = {nf(c_return)}")] + [f"{name}: {value}" for name, (_, value) in zip(names, values)]
    for k, line in enumerate(lines):
        fig.text(plot.x + plot.w, plot.py(7.5) + s * (1.0 + 1.5 * k), line, "s num", "end", raw=True)
    fig.cursor = s * 0.8
    fig.legend([("line", "s2", T("through the earth conductor and the supply", "经保护接地导体和电源")),
                ("line", "s1", T("through the return capacitor", "经返回电容")),
                ("dash", "sec", T(f"earth conductor without a capacitor: {amps(without['peak_earth_current'])}",
                                  f"没有电容时的接地导体：{amps(without['peak_earth_current'])}"))])
    return fig


def return_step(c_return: float) -> dict:
    values = return_values(c_return)
    return {
        "number": round(1e9 * c_return, 3),
        "value": both(lambda: nf(c_return)),
        "alt": both(lambda: T(f"With {nf(c_return)} from the DC link to the chassis the current through the earth conductor peaks at {values[0][1]}; "
                              f"{values[1][1]} of the edge current returns through the capacitor at that moment, and the chassis discharges with a "
                              f"time constant of {values[2][1]}.",
                              f"直流母线到机壳接 {nf(c_return)} 时，保护接地导体中的电流峰值为 {values[0][1]}；此刻跳变电流的 {values[1][1]} 经电容返回，"
                              f"机壳以 {values[2][1]} 的时间常数放电。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: value)} for label, value in values],
    }


# ----------------------------------------------------------------------------- a shared conductor

def fig_shared() -> Figure:
    r = result()["shared_conductor"]
    at, signal, equal = r["at_shared_length"], v(r["shunt_signal"]), r["length_at_which_error_equals_signal"]
    width = 1e3 * lab.TRACE_WIDTH
    mv = f"{1e3 * signal:.1f} mV"
    fig = Figure(230, T("A millimetre or two of shared trace turn the barrier current into more voltage than the signal itself",
                        "只要共用一两毫米走线，隔离栅电流产生的电压就超过信号本身"),
                 T(f"Peak voltage along a trace {width:.1f} mm wide that carries the barrier current of {amps(r['disturbing_current_peak'])}, in V, "
                   "against its length in mm; calculated, not measured",
                   f"宽 {width:.1f} mm 的走线流过 {amps(r['disturbing_current_peak'])} 的隔离栅电流时，沿线峰值电压（V）随长度（mm）的变化；计算结果，不是测量值"),
                 T(f"A curve that rises with the shared length from 1 to 30 millimetres, a little faster than in proportion. At "
                   f"{1e3 * v(at['length']):.0f} mm it reads {v(at['error_voltage']):.2f} V. A dashed line near the bottom marks the signal of the "
                   f"current-sense shunt at peak load current, {mv}; the curve passes it at {1e3 * v(equal):.1f} mm.",
                   f"一条随共用长度（1 到 30 毫米）上升、略快于正比的曲线。{1e3 * v(at['length']):.0f} mm 处为 {v(at['error_voltage']):.2f} V。"
                   f"靠近底部的虚线是峰值负载电流下电流检测分流器的信号 {mv}；曲线在 {1e3 * v(equal):.1f} mm 处越过它。"))
    s = size("small")
    plot = Plot(fig, 44, s * 1.3, 380, 180, (0.0, 30.0), (0.0, 3.0))
    plot.grid([0.0, 1.0, 2.0, 3.0], ["0", "1", "2", unit("3", "V")])
    plot.reference(signal)
    plot.curve([(1e3 * v(row["length"]), v(row["error_voltage"])) for row in r["against_length"]], "s3 thick")
    plot.marker(1e3 * v(equal), signal, "inkf")
    plot.marker(1e3 * v(at["length"]), v(at["error_voltage"]), "s3f")
    plot.label(1e3 * v(at["length"]), v(at["error_voltage"]), f"{v(at['error_voltage']):.2f} V", "end", dx=-units(7), dy=-s * 0.5)
    plot.xaxis()
    plot.xticks([0, 10, 20, 30], ["0", "10", "20", unit("30", "mm")])
    fig.cursor = s * 1.6
    fig.legend([("line", "s3", T("voltage along the shared trace", "共用走线上的电压")),
                ("dash", "sec", T(f"signal of the shunt at peak load current, {mv}: passed at {1e3 * v(equal):.1f} mm",
                                  f"峰值负载电流下分流器的信号 {mv}：在 {1e3 * v(equal):.1f} mm 处被越过"))])
    fig.note(T("Inductance of a flat conductor taken on its own, with assumed dimensions: an estimate for a length of several widths.",
               "按单独一条扁平导体自身的电感、用假设尺寸计算：适用于长度为宽度数倍的估算。"))
    return fig


# ----------------------------------------------------------------------------- star lead and plane

def ohms(value: float) -> str:
    return f"{value:.1f} {OMEGA}" if value >= 1.0 else f"{value:.2f} {OMEGA}"


def fig_star_plane() -> Figure:
    r = result()
    sp, edge = r["star_and_plane"], r["edge"]
    star, plane = sp["star_lead"], sp["plane_path"]
    f_sw, f_edge = v(edge["switching_frequency"]), v(edge["equivalent_frequency"])
    length = 1e3 * v(sp["length"])
    khz = f"{v(star['inductive_above']) / 1e3:.0f} kHz"
    fig = Figure(240, T("A lead is a resistor at the switching frequency and an inductor at the frequencies of the edge; a path in a plane is far lower at both",
                        "一段引线在开关频率下是电阻，在跳变沿的频率下是电感；平面中的路径在两处都低得多"),
                 T(f"Impedance in {OMEGA} of a return {length:.0f} mm long, as a trace {1e3 * lab.TRACE_WIDTH:.1f} mm wide on its own and as a path "
                   f"{1e3 * lab.PLANE_WIDTH:.0f} mm wide in a plane under its conductor, against frequency in Hz; both axes logarithmic; calculated",
                   f"长 {length:.0f} mm 的回流路径的阻抗（{OMEGA}）随频率的变化：一条宽 {1e3 * lab.TRACE_WIDTH:.1f} mm 的单独走线，"
                   f"以及导体正下方平面中宽 {1e3 * lab.PLANE_WIDTH:.0f} mm 的路径，横轴为频率（Hz）；双对数坐标；计算结果"),
                 T(f"Two curves from 1 kHz to 100 MHz, each flat at its resistance and then rising in proportion to frequency. The lead has "
                   f"{1e3 * v(star['resistance']):.0f} milliohms and turns inductive above {khz}; at {f_edge / 1e6:.1f} MHz, the bandwidth the edge needs, it reaches "
                   f"{ohms(v(star['impedance_at_edge_frequency']))}. The plane path has {1e3 * v(plane['resistance']):.1f} milliohms and reaches "
                   f"{ohms(v(plane['impedance_at_edge_frequency']))} there.",
                   f"1 kHz 到 100 MHz 的两条曲线，各自先平直（等于其电阻），随后与频率成正比上升。引线电阻 {1e3 * v(star['resistance']):.0f} 毫欧，"
                   f"高于 {khz} 后呈感性；在跳变沿所需的带宽 {f_edge / 1e6:.1f} MHz 处达到 {ohms(v(star['impedance_at_edge_frequency']))}。平面路径电阻 "
                   f"{1e3 * v(plane['resistance']):.1f} 毫欧，在该频率处为 {ohms(v(plane['impedance_at_edge_frequency']))}。"))
    s = size("small")
    plot = Plot(fig, 44, s * 2.6, 380, 180, (3.0, 8.0), (-3.0, 2.0))
    plot.grid([-3.0, -2.0, -1.0, 0.0, 1.0, 2.0], ["", "0.01", "0.1", "1", "10", unit("100", OMEGA)], zero=False)
    log_ticks(plot, [3.0, 4.0, 5.0, 6.0, 7.0, 8.0], ["1 k", "10 k", "100 k", "1 M", "10 M", "100 M"] if narrow() else ["1 kHz", "10 kHz", "100 kHz", "1 MHz", "10 MHz", "100 MHz"])
    for value, label in ((f_sw, T("switching", "开关频率")), (f_edge, T("edge", "跳变沿"))):
        x = plot.px(math.log10(value))
        fig.line(x, plot.y, x, plot.y + plot.h, "sec dash")
        fig.text(x, plot.y - s * 0.5, label, "s secf", "middle")
    for key, cls in (("star_lead", "s4"), ("plane_path", "ink")):
        plot.curve([(math.log10(v(row["frequency"])), math.log10(v(row[key]))) for row in sp["against_frequency"]], cls + " thick")
    for quantity, cls in ((star, "s4f"), (plane, "inkf")):
        z = v(quantity["impedance_at_edge_frequency"])
        plot.marker(math.log10(f_edge), math.log10(z), cls)
        plot.label(math.log10(f_edge), math.log10(z), ohms(z), "end", dx=-units(7), dy=-s * 0.5)
    plot.xaxis()
    fig.cursor = s * 1.6
    fig.legend([("line", "s4", T(f"lead on its own: inductive above {khz}", f"单独的引线：高于 {khz} 后呈感性")),
                ("line", "ink", T("path in a plane", "平面中的路径"))])
    fig.note(T("Assumed dimensions; resistance at DC without skin effect. Not a measurement.", "尺寸为假设值；电阻按直流计，不含趋肤效应。不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- the shield

def fig_shield() -> Figure:
    r = result()["shield"]
    full = v(r["no_shield"]["earth_current_peak"])
    right = r["shield_to_dc_link"]
    kept = amps(right["earth_current_peak"])
    mhz = f"{v(r['resonance_of_lead_and_layers']) / 1e6:.0f} MHz"
    rows = [(T("No shield in the insulator", "绝缘垫中没有屏蔽层"), full, amps(r["no_shield"]["earth_current_peak"]), False),
            (T("Shield tied to the DC link, the source's side", "屏蔽层接直流母线，即源头一侧"), v(right["earth_current_peak"]), kept, True),
            (T("Shield tied to the heat sink", "屏蔽层接散热器"), v(r["shield_to_heat_sink"]["earth_current_peak"]),
             amps(r["shield_to_heat_sink"]["earth_current_peak"]), False)]
    st, s = size("text"), size("small")
    fig = Figure(st * 8.0 + 70.0, T("A shield works when it leads the current back to its source, and does nothing when tied to the side it should protect",
                                    "屏蔽层把电流引回源头才起作用；接到它本该保护的一侧则毫无用处"),
                 T("Peak current into the earthed heat sink from one device tab, in A, for three ways of building the insulator; calculated, not measured",
                   "一只器件的底板注入接地散热器的峰值电流（A），绝缘垫的三种做法；计算结果，不是测量值"),
                 T(f"Three horizontal bars. Without a shield {amps(r['no_shield']['earth_current_peak'])} flows into the heat sink. With a foil in "
                   f"the insulator tied to the DC link the foil carries most of that current back and {kept} still reaches the heat sink. With the "
                   f"foil tied to the heat sink the current is {amps(r['shield_to_heat_sink']['earth_current_peak'])} again.",
                   f"三条水平条形。没有屏蔽层时，{amps(r['no_shield']['earth_current_peak'])} 流入散热器。绝缘垫中的铜箔接直流母线时，"
                   f"铜箔把这部分电流的大部分送回，仍有 {kept} 到达散热器。铜箔接散热器时，电流又是 {amps(r['shield_to_heat_sink']['earth_current_peak'])}。"))
    x0, bar, scale = 8.0, 12.0, 330.0 / full
    y = 0.0
    for label, value, shown, accent in rows:
        y += st * 1.2
        if accent:
            fig.rect(2.0, y - st * 1.05, 436.0, st * 1.5 + bar + 6.0, "accent f", 4)
        fig.text(x0, y, label)
        y += st * 0.5
        fig.fill_rect(x0, y, max(scale * value, 1.5), bar, "s2f")
        fig.text(x0 + max(scale * value, 1.5) + units(6), y + bar / 2 + st * 0.35, shown, "num")
        y += bar + st * 0.8
    fig.cursor = s * 0.4
    fig.note(T(f"Each insulating layer as thick as the single one; the shield's lead to the DC link has {1e9 * lab.SHIELD_LEAD:.0f} nH, assumed. "
               f"The lead and the two layers ring at {mhz} when the edge strikes them, without damping in this model: that is what lets {kept} through.",
               f"每层绝缘与单层时同样厚；屏蔽层到直流母线的引线电感为假设的 {1e9 * lab.SHIELD_LEAD:.0f} nH。引线与两层绝缘的电容在跳变沿激励下以 "
               f"{mhz} 振荡，模型中没有阻尼：正是这一振荡放过了 {kept}。"))
    return fig


FIGURES = {
    "e3-paths": fig_paths,
    "e3-pulses": fig_pulses,
    "e3-return": fig_return,
    "e3-shared": fig_shared,
    "e3-star-plane": fig_star_plane,
    "e3-shield": fig_shield,
}

INTERACTIVE = {
    "e3-return": {
        "parameter": {"id": "return-capacitance", "kind": "range", "label": lambda: T("Capacitance from the DC link to the chassis", "直流母线到机壳的电容")},
        "steps": lab.C_RETURN_STEPS, "default": lab.C_RETURN, "frame": fig_return, "describe": return_step,
    },
}
