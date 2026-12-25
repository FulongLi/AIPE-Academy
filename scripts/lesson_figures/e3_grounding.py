"""Figures of the lesson "Grounding and shielding" (practice lesson E3), drawn from labs/power-electronics/
emi_grounding.py. Every curve and bar is a calculation on lumped elements with assumed geometry: none is a
measurement and none imitates an instrument. The key picture is a schematic drawn with the schematic kit."""
from __future__ import annotations

import functools
import math

import emi_grounding as lab
from figure_tools import MU, OMEGA, Figure, Plot, Schematic, T, both, log_ticks, narrow, size, sym, unit, units, v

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
                   "一幅电路图。由两只 MOSFET 组成的半桥桥臂接在直流母线的两条母排之间，左边是直流母线电容。开关节点引出两只虚线电容："
                   "一只向上跨过栅极驱动的隔离屏障到控制侧，控制侧画有信号参考点符号；另一只向右接到机壳。从机壳出发，一只突出显示的电容直接回到下母排："
                   "这是就近返回的路径。另一条路向右经过保护接地符号，穿过代表电源的电阻，再从电路下方绕一大圈回到下母排。"))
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
    sch.box(10, 0, 7, 3, [T("control side", "控制侧")])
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
    sch.part("ground_earth", (25.5, node_y), label="PE", side="below")
    sch.wire(supply.pin("b"), (29, 20.5), (0, 20.5), (0, low), (2, low))
    sch.arrow((21.5, 12), (21.5, 15), T("local", "就近"), cls="s1", side="left")
    sch.arrow((23, 10.5), (28, 10.5), T("through earth", "经大地"), cls="s2", side="above")
    sch.draw()
    fig.note(T("PE: protective earth. R: the supply as the earth conductor sees it. The connection of the signal reference to the power circuit is not drawn.",
               "PE：保护接地。R：从保护接地导体看到的电源。信号参考点与功率电路的连接没有画出。"))
    return fig


# ----------------------------------------------------------------------------- the current of each capacitance

def fig_pulses() -> Figure:
    r = result()
    edge, caps = r["edge"], r["capacitances"]
    duration, swing, slope = 1e9 * v(edge["duration"]), v(edge["swing"]), v(edge["steepest_dv_dt"])
    rows = [("load_cable_to_screen", "s1", T("load cable", "负载电缆")), ("tab_to_heat_sink", "s2", T("tab to heat sink", "散热片到散热器")),
            ("isolation_barrier", "s3", T("driver barrier", "驱动隔离屏障"))]
    fig = Figure(250, T("While the switch node jumps, every capacitance on it carries a pulse of current",
                        "开关节点跳变期间，接在它上面的每个电容都流过一个电流脉冲"),
                 T("Modelled edge of the switch node in V, and the current through three stray capacitances in A, against time; a calculation, not a measurement",
                   "开关节点的模型跳变沿（V）和三个寄生电容中的电流（A）随时间的变化；计算结果，不是测量值"),
                 T(f"Two plots over 40 nanoseconds. Above, the switch node rises smoothly from zero to {swing:.0f} V in {duration:.1f} ns, with a "
                   f"steepest slope of {slope / 1e9:.1f} V/ns. Below, three half-sine pulses of current during the edge: "
                   f"{amps(caps['load_cable_to_screen']['peak_current'])} through {pf(caps['load_cable_to_screen']['capacitance'])} of load cable, "
                   f"{amps(caps['tab_to_heat_sink']['peak_current'])} through {pf(caps['tab_to_heat_sink']['capacitance'], 1)} from tab to heat sink and "
                   f"{amps(caps['isolation_barrier']['peak_current'])} through {pf(caps['isolation_barrier']['capacitance'])} of the gate driver's barrier.",
                   f"40 纳秒内的两幅曲线。上面是开关节点在 {duration:.1f} ns 内从零平滑上升到 {swing:.0f} V，最陡处为 {slope / 1e9:.1f} V/ns。"
                   f"下面是跳变期间的三个半正弦电流脉冲：负载电缆的 {pf(caps['load_cable_to_screen']['capacitance'])} 中流过 "
                   f"{amps(caps['load_cable_to_screen']['peak_current'])}，散热片到散热器的 {pf(caps['tab_to_heat_sink']['capacitance'], 1)} 中流过 "
                   f"{amps(caps['tab_to_heat_sink']['peak_current'])}，栅极驱动隔离屏障的 {pf(caps['isolation_barrier']['capacitance'])} 中流过 "
                   f"{amps(caps['isolation_barrier']['peak_current'])}。"))
    s = size("small")
    edge_model = lab.Edge(swing, slope)
    times = [40.0 * k / 160 for k in range(161)]
    top = Plot(fig, 44, s * 1.3, 380, 70, (0.0, 40.0), (0.0, 900.0))
    top.grid([0.0, 400.0, 800.0], ["0", "400", unit("800", "V")])
    top.band(0.0, duration, "accent")
    top.curve([(t, edge_model.voltage(1e-9 * t)) for t in times], "ink thick")
    top.label(1.0, 690.0, T(f"steepest {slope / 1e9:.1f} V/ns", f"最陡 {slope / 1e9:.1f} V/ns"))
    low = Plot(fig, 44, top.y + top.h + s * 1.6, 380, 110, (0.0, 40.0), (0.0, 4.6))
    low.grid([0.0, 1.0, 2.0, 3.0, 4.0], ["0", "1", "2", "3", unit("4", "A")])
    low.band(0.0, duration, "accent")
    for key, cls, _ in rows:
        c = v(caps[key]["capacitance"])
        low.curve([(t, c * edge_model.rate(1e-9 * t)) for t in times], cls + " thick")
        low.marker(duration / 2, v(caps[key]["peak_current"]), cls + "f")
    low.xaxis()
    low.xticks([0, 10, 20, 30, 40], ["0", "10", "20", "30", unit("40", "ns")])
    fig.cursor = s * 1.6
    fig.legend([("line", cls, f"{name}, {pf(caps[key]['capacitance'], 1 if key == 'tab_to_heat_sink' else 0)}: {amps(caps[key]['peak_current'])}")
                for key, cls, name in rows] + [("box", "accent", T(f"the edge, {duration:.1f} ns", f"跳变沿，{duration:.1f} ns"))])
    fig.note(T("The edge is modelled as half a period of a cosine with the steepest slope of the circuit model; the capacitances are assumed, the barrier's as in the gate-drive lesson.",
               "跳变沿按半个余弦周期建模，最陡斜率取自电路模型；电容均为假设值，隔离屏障的电容与栅极驱动一课相同。"))
    return fig


# ----------------------------------------------------------------------------- the way back (interactive)

def return_case(c_return: float) -> lab.LocalReturn:
    r = result()
    edge = lab.Edge(v(r["edge"]["swing"]), v(r["edge"]["steepest_dv_dt"]))
    return lab.LocalReturn(edge, v(r["capacitances"]["into_chassis"]["capacitance"]), c_return)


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
                 T(f"Current into the chassis ({pf(chassis['capacitance'], 1)} of stray capacitance) on its two ways back, in A, against time; "
                   f"supply taken as {v(r['local_return']['supply_resistance_to_earth']):.0f} {OMEGA} to earth, assumed; a calculation",
                   f"流入机壳的电流（寄生电容 {pf(chassis['capacitance'], 1)}）沿两条返回路径的大小（A）随时间的变化；"
                   f"电源对地按假设的 {v(r['local_return']['supply_resistance_to_earth']):.0f} {OMEGA} 计；计算结果"),
                 T(f"Three curves over 100 nanoseconds. Dashed, the current through the earth conductor without a return capacitor: a pulse of "
                   f"{amps(without['peak_earth_current'])}. With {nf(lab.C_RETURN)} from the DC link to the chassis most of the pulse flows through "
                   f"that capacitor, and the current through the earth conductor rises only to {amps(r['local_return']['chosen']['peak_earth_current'])} "
                   "and then decays slowly, while the capacitor gives back what it took.",
                   f"100 纳秒内的三条曲线。虚线是没有返回电容时保护接地导体中的电流：峰值 {amps(without['peak_earth_current'])} 的脉冲。"
                   f"直流母线到机壳接 {nf(lab.C_RETURN)} 后，脉冲的大部分流过这只电容，接地导体中的电流只升到 "
                   f"{amps(r['local_return']['chosen']['peak_earth_current'])}，随后缓慢衰减，电容则把它接走的电荷慢慢放回。"), fixed=True)
    plot = Plot(fig, 44, s * 1.3, 380, 190, (0.0, 100.0), (-2.6, 6.0))
    plot.grid([-2.0, 0.0, 2.0, 4.0, 6.0], [f"\u22122", "0", "2", "4", unit("6", "A")])
    reference = return_case(0.0).waveform(100e-9)
    plot.curve([(1e9 * t, earth) for t, earth, _ in reference], "sec dash")
    wave = return_case(c_return).waveform(100e-9)
    plot.curve([(1e9 * t, local) for t, _, local in wave], "s2 thick")
    plot.curve([(1e9 * t, earth) for t, earth, _ in wave], "s1 thick")
    plot.marker(1e9 * v(row["time_of_peak"]), v(row["peak_earth_current"]), "s1f")
    plot.xaxis()
    plot.xticks([0, 20, 40, 60, 80, 100], ["0", "20", "40", "60", "80", unit("100", "ns")])
    right = plot.x + plot.w
    names = (T("through earth", "经大地"), T("kept local", "就近返回"), T("time constant", "时间常数"))
    lines = [sym("C", "ret", f" = {nf(c_return)}")] + [f"{name}: {value}" for name, (_, value) in zip(names, values)]
    for k, line in enumerate(lines):
        fig.text(right, plot.py(6.0) + s * (1.0 + 1.5 * k), line, "s num", "end", raw=True)
    fig.cursor = s * 0.8
    fig.legend([("line", "s1", T("through the earth conductor and the supply", "经保护接地导体和电源")),
                ("line", "s2", T("through the return capacitor", "经返回电容")),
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
    fig = Figure(230, T("A few millimetres of shared trace turn the barrier current into more voltage than the signal itself",
                        "只要共用几毫米走线，隔离屏障电流产生的电压就超过信号本身"),
                 T(f"Peak voltage along a trace {width:.1f} mm wide that carries the barrier current of {amps(r['disturbing_current_peak'])}, in V, "
                   "against its length; calculated, not measured",
                   f"宽 {width:.1f} mm 的走线流过 {amps(r['disturbing_current_peak'])} 的隔离屏障电流时，沿线峰值电压（V）随长度的变化；计算结果，不是测量值"),
                 T(f"A curve that rises with the shared length from 1 to 30 millimetres, a little faster than in proportion. At "
                   f"{1e3 * v(at['length']):.0f} mm it reads {v(at['error_voltage']):.2f} V. A dashed line near the bottom marks the signal of the "
                   f"current-sense shunt at peak load current, {mv}; the curve passes it at {1e3 * v(equal):.1f} mm.",
                   f"一条随共用长度（1 到 30 毫米）上升、略快于正比的曲线。{1e3 * v(at['length']):.0f} mm 处为 {v(at['error_voltage']):.2f} V。"
                   f"靠近底部的虚线是峰值负载电流下电流检测分流器的信号 {mv}；曲线在 {1e3 * v(equal):.1f} mm 处越过它。"))
    s = size("small")
    plot = Plot(fig, 44, s * 1.3, 380, 180, (0.0, 30.0), (0.0, 1.6))
    plot.grid([0.0, 0.4, 0.8, 1.2, 1.6], ["0", "0.4", "0.8", "1.2", unit("1.6", "V")])
    plot.reference(signal)
    plot.curve([(1e3 * v(row["length"]), v(row["error_voltage"])) for row in r["against_length"]], "s1 thick")
    plot.marker(1e3 * v(equal), signal, "inkf")
    plot.marker(1e3 * v(at["length"]), v(at["error_voltage"]), "s1f")
    plot.label(1e3 * v(at["length"]), v(at["error_voltage"]), f"{v(at['error_voltage']):.2f} V", "end", dx=-units(7), dy=-s * 0.5)
    plot.xaxis()
    plot.xticks([0, 10, 20, 30], ["0", "10", "20", unit("30", "mm")])
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T("voltage along the shared trace", "共用走线上的电压")),
                ("dash", "sec", T(f"signal of the shunt at peak load current, {mv}: passed at {1e3 * v(equal):.1f} mm",
                                  f"峰值负载电流下分流器的信号 {mv}：在 {1e3 * v(equal):.1f} mm 处被越过"))])
    fig.note(T("Partial inductance of a flat conductor on its own, with assumed dimensions: an estimate for a length of several widths.",
               "按单独一条扁平导体的部分电感、用假设尺寸计算：适用于长度为宽度数倍的估算。"))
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
    fig = Figure(240, T("A lead is a resistor at the switching frequency and an inductor at the frequency of the edge; a path in a plane is far lower at both",
                        "一段引线在开关频率下是电阻，在跳变沿的频率下是电感；平面中的路径在两处都低得多"),
                 T(f"Impedance in {OMEGA} of a return {length:.0f} mm long, as a trace {1e3 * lab.TRACE_WIDTH:.1f} mm wide on its own and as a path "
                   f"{1e3 * lab.PLANE_WIDTH:.0f} mm wide in a plane under its conductor, against frequency; both axes logarithmic; calculated",
                   f"长 {length:.0f} mm 的回流路径的阻抗（{OMEGA}）随频率的变化：一条宽 {1e3 * lab.TRACE_WIDTH:.1f} mm 的单独走线，"
                   f"以及导体正下方平面中宽 {1e3 * lab.PLANE_WIDTH:.0f} mm 的路径；双对数坐标；计算结果"),
                 T(f"Two curves from 1 kHz to 100 MHz, each flat at its resistance and then rising in proportion to frequency. The lead has "
                   f"{1e3 * v(star['resistance']):.0f} milliohms and turns inductive above {khz}; at the edge frequency of {f_edge / 1e6:.1f} MHz it reaches "
                   f"{ohms(v(star['impedance_at_edge_frequency']))}. The plane path has {1e3 * v(plane['resistance']):.1f} milliohms and reaches "
                   f"{ohms(v(plane['impedance_at_edge_frequency']))} there.",
                   f"1 kHz 到 100 MHz 的两条曲线，各自先平直（等于其电阻），随后与频率成正比上升。引线电阻 {1e3 * v(star['resistance']):.0f} 毫欧，"
                   f"高于 {khz} 后呈感性；在跳变沿频率 {f_edge / 1e6:.1f} MHz 处达到 {ohms(v(star['impedance_at_edge_frequency']))}。平面路径电阻 "
                   f"{1e3 * v(plane['resistance']):.1f} 毫欧，在该频率处为 {ohms(v(plane['impedance_at_edge_frequency']))}。"))
    s = size("small")
    plot = Plot(fig, 44, s * 2.6, 380, 180, (3.0, 8.0), (-3.0, 2.0))
    plot.grid([-3.0, -2.0, -1.0, 0.0, 1.0, 2.0], ["", "0.01", "0.1", "1", "10", unit("100", OMEGA)], zero=False)
    log_ticks(plot, [3.0, 4.0, 5.0, 6.0, 7.0, 8.0], ["1 k", "10 k", "100 k", "1 M", "10 M", unit("100", "MHz") if not narrow() else "100 M"])
    for value, label in ((f_sw, T("switching", "开关频率")), (f_edge, T("edge", "跳变沿"))):
        x = plot.px(math.log10(value))
        fig.line(x, plot.y, x, plot.y + plot.h, "sec dash")
        fig.text(x, plot.y - s * 0.5, label, "s secf", "middle")
    for key, cls in (("star_lead", "s2"), ("plane_path", "s1")):
        plot.curve([(math.log10(v(row["frequency"])), math.log10(v(row[key]))) for row in sp["against_frequency"]], cls + " thick")
    for quantity, cls in ((star, "s2f"), (plane, "s1f")):
        z = v(quantity["impedance_at_edge_frequency"])
        plot.marker(math.log10(f_edge), math.log10(z), cls)
        plot.label(math.log10(f_edge), math.log10(z), ohms(z), "end", dx=-units(7), dy=-s * 0.5)
    plot.xaxis()
    fig.cursor = s * 1.6
    fig.legend([("line", "s2", T(f"lead on its own: inductive above {khz}", f"单独的引线：高于 {khz} 后呈感性")),
                ("line", "s1", T("path in a plane", "平面中的路径"))])
    fig.note(T("Assumed dimensions; resistance at DC without skin effect. Not a measurement.", "尺寸为假设值；电阻按直流计，不含趋肤效应。不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- the shield

def fig_shield() -> Figure:
    r = result()["shield"]
    full = v(r["no_shield"]["earth_current_peak"])
    right = r["shield_to_dc_link"]
    ma = f"{1e3 * v(right['earth_current_peak']):.1f} mA"
    rows = [(T("No shield in the insulator", "绝缘垫中没有屏蔽层"), full, amps(r["no_shield"]["earth_current_peak"]), False),
            (T("Shield tied to the DC link, the source's side", "屏蔽层接直流母线，即源头一侧"), v(right["earth_current_peak"]), ma, True),
            (T("Shield tied to the heat sink", "屏蔽层接散热器"), v(r["shield_to_heat_sink"]["earth_current_peak"]),
             amps(r["shield_to_heat_sink"]["earth_current_peak"]), False)]
    st, s = size("text"), size("small")
    fig = Figure(st * 8.0 + 70.0, T("A shield works when it leads the current back to its source, and does nothing when tied to the side it should protect",
                                    "屏蔽层把电流引回源头才起作用；接到它本该保护的一侧则毫无用处"),
                 T("Peak current into the earthed heat sink from one device tab, in A, for three ways of building the insulator; calculated, not measured",
                   "一只器件的散热片注入接地散热器的峰值电流（A），绝缘垫的三种做法；计算结果，不是测量值"),
                 T(f"Three horizontal bars. Without a shield {amps(r['no_shield']['earth_current_peak'])} flows into the heat sink. With a foil in "
                   f"the insulator tied to the DC link the foil carries that current back and only {ma} reaches the heat sink. With the foil tied to "
                   f"the heat sink the current is {amps(r['shield_to_heat_sink']['earth_current_peak'])} again.",
                   f"三条水平条形。没有屏蔽层时，{amps(r['no_shield']['earth_current_peak'])} 流入散热器。绝缘垫中的铜箔接直流母线时，"
                   f"铜箔把这部分电流送回，只有 {ma} 到达散热器。铜箔接散热器时，电流又是 {amps(r['shield_to_heat_sink']['earth_current_peak'])}。"))
    x0, bar, scale = 8.0, 12.0, 330.0 / full
    y = 0.0
    for label, value, shown, accent in rows:
        y += st * 1.2
        if accent:
            fig.rect(2.0, y - st * 1.05, 436.0, st * 1.5 + bar + 6.0, "accent f", 4)
        fig.text(x0, y, label)
        y += st * 0.5
        fig.fill_rect(x0, y, max(scale * value, 1.5), bar, "s1f")
        fig.text(x0 + max(scale * value, 1.5) + units(6), y + bar / 2 + st * 0.35, shown, "num")
        y += bar + st * 0.8
    fig.cursor = s * 0.4
    fig.note(T(f"Each insulating layer as thick as the single one; the shield's lead to the DC link has {1e9 * lab.SHIELD_LEAD:.0f} nH, assumed, "
               f"and that inductance is what lets {ma} through.",
               f"每层绝缘与单层时同样厚；屏蔽层到直流母线的引线电感为假设的 {1e9 * lab.SHIELD_LEAD:.0f} nH，正是这个电感放过了 {ma}。"))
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
