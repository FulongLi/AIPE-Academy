"""Figures of the lesson "Three-phase faults and the short-circuit level" (Power Systems, lesson 7), drawn from
labs/power-systems/ps_faults.py. The course network is an assumed design that describes no real site; every figure is
a calculation on it, none is a measurement. The circuits are drawn with the schematic kit."""
from __future__ import annotations

import functools
import math

import network_design as nd
import ps_faults as lab
from figure_tools import Figure, Plot, Schematic, T, both, narrow, size, sym, unit, units, v

OUT = "assets/power-systems/network-analysis"
PREFIX = "ps07-"
IK = sym("I", "sc")
SQRT2 = "\u221a2"


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


def bus(k: int) -> str:
    return T(f"bus {k}", f"母线 {k}")


def ka(quantity: dict) -> str:
    return f"{v(quantity) / 1e3:.2f} kA"


def amp(quantity: dict) -> str:
    return f"{v(quantity):.0f} A"


def mva(quantity: dict) -> str:
    return f"{v(quantity) / 1e6:.3f} MVA"


def z_text(part: dict, digits: int = 4) -> str:
    """r + jx as the lessons print it."""
    r, x = part["re"], part["im"]
    return f"{r:.2f} + j{x:.{digits}f}" if r else f"j{x:.{digits}f}"


# ----------------------------------------------------------------------------- key picture: one source behind one impedance

def fig_equivalent() -> Figure:
    r = result()
    p, at3 = r["parts"], r["buses"]["3"]
    total = z_text(at3["impedance"])
    fig = Figure(400, T("Seen from the fault, the whole network is one source behind one impedance",
                        "从故障点看进去，整个电网就是一个阻抗后面的一个电源"),
                 T("Three-phase fault at bus 3: left, the impedance diagram of the path, per unit on 100 kVA; right, the same reduced to one impedance. "
                   "One phase, load neglected, 1 pu before the fault. Calculated from assumed data",
                   "母线 3 三相短路：左边是这条路径的阻抗图，以 100 kVA 为基准的标幺值；右边是化简成一个阻抗后的电路。取一相，忽略负载，故障前为 1 pu。由假设数据计算"),
                 T(f"Two circuits side by side. On the left a voltage source of 1 per unit feeds, from top to bottom, the reactance of the grid "
                   f"{z_text(p['grid'], 3)}, bus 1, the transformer impedance {z_text(p['transformer'])}, bus 2, the impedance of cable A "
                   f"{z_text(p['cable_a'], 2)} and bus 3, which the fault joins to the reference. On the right the same source feeds one impedance of "
                   f"{total} per unit, the sum of the three, and the fault at bus 3. The fault current is {ka(at3['current'])}.",
                   f"左右并排的两个电路。左边，1 标幺值的电压源自上而下经过电网电抗 {z_text(p['grid'], 3)}、母线 1、变压器阻抗 {z_text(p['transformer'])}、"
                   f"母线 2、电缆 A 的阻抗 {z_text(p['cable_a'], 2)} 到母线 3，短路把母线 3 接到参考点。右边，同一个电源经过一个 {total} 标幺值的阻抗"
                   f"（三者之和）接到母线 3 的短路点。短路电流为 {ka(at3['current'])}。"))
    sch = Schematic(fig, y=24)
    source = sch.part("source_ac", (2, 3), label="1 pu", side="left")
    sch.part("ground", source.pin("n"))
    zg = sch.part("impedance", (7, 4), label=T("grid", "电网"), value=z_text(p["grid"], 3))
    bus1 = sch.bus((5, 7), 4, label=bus(1), side="left")
    zt = sch.part("impedance", (7, 10), label=sym("T", "1"), value=z_text(p["transformer"]))
    bus2 = sch.bus((5, 13), 4, label=bus(2), side="left")
    za = sch.part("impedance", (7, 16), label=T("cable A", "电缆 A"), value=z_text(p["cable_a"], 2))
    bus3 = sch.bus((5, 19), 4, label=bus(3), side="left")
    sch.wire(source.pin("p"), (7, 1), zg.pin("a"))
    sch.wire(zg.pin("b"), bus1.point(2))
    sch.wire(bus1.point(2), zt.pin("a"))
    sch.wire(zt.pin("b"), bus2.point(2))
    sch.wire(bus2.point(2), za.pin("a"))
    sch.wire(za.pin("b"), bus3.point(2))
    sch.wire(bus3.point(2), (7, 21))
    sch.part("ground", (7, 21), label=T("fault", "短路"), side="right")

    one = sch.part("source_ac", (19, 9), label="1 pu", side="left")
    sch.part("ground", one.pin("n"))
    z = sch.part("impedance", (24, 10), label=sym("z"), value=total, accent=True)
    bar = sch.bus((22, 13), 4, label=bus(3), side="left")
    sch.wire(one.pin("p"), (24, 7), z.pin("a"))
    sch.wire(z.pin("b"), bar.point(2))
    sch.wire(bar.point(2), (24, 15))
    sch.part("ground", (24, 15), label=T("fault", "短路"), value=ka(at3["current"]), side="right")
    sch.draw()
    fig.note(T(f"Impedances in series add: {total} pu, a magnitude of {v(at3['magnitude']):.4f} pu. The fault current is 1 pu divided by it: "
               f"{v(at3['current_pu']):.2f} pu, {ka(at3['current'])} at 400 V (RMS, symmetrical).",
               f"串联阻抗相加：{total} pu，模为 {v(at3['magnitude']):.4f} pu。短路电流等于 1 pu 除以它：{v(at3['current_pu']):.2f} pu，"
               f"在 400 V 下为 {ka(at3['current'])}（有效值，周期分量）。"))
    return fig


# ----------------------------------------------------------------------------- fault current and short-circuit power at each bus

def fig_buses() -> Figure:
    r = result()
    rows = [(k, r["buses"][str(k)]) for k in (2, 4, 3)]
    s = size("small")
    bar = 18.0
    pitch = s * 1.5 + bar + 12.0
    top = s * 3.2
    fig = Figure(top + pitch * len(rows) + s * 2.2, T("The further from the transformer, the smaller the fault current and the weaker the bus",
                                                       "离变压器越远，短路电流越小，母线越弱"),
                 T("Three-phase fault current from the grid at each 400 V bus in kA (RMS, symmetrical; lower scale) and the same as a short-circuit power in MVA "
                   "(upper scale). Nominal voltage before the fault, load neglected. A calculation on assumed data, not a measurement",
                   "各 400 V 母线上由电网提供的三相短路电流的周期分量有效值，下方刻度，单位 kA；上方刻度是同一个量表示成的短路容量，单位 MVA。"
                   "故障前为额定电压，忽略负载。基于假设数据的计算结果，不是测量值"),
                 T("Three horizontal bars with two scales, kiloamperes below and megavolt-amperes above. " + " ".join(
                     f"Bus {k}: an impedance of {v(row['magnitude']):.4f} per unit gives {ka(row['current'])} and {mva(row['short_circuit_power'])}." for k, row in rows),
                   "三条水平条形，带两条刻度：下方是千安，上方是兆伏安。" + "".join(
                     f"母线 {k}：{v(row['magnitude']):.4f} 标幺值的阻抗给出 {ka(row['current'])} 和 {mva(row['short_circuit_power'])}。" for k, row in rows)))
    plot = Plot(fig, 58.0, top, 372.0, pitch * len(rows), (0.0, 3.5), (0.0, 1.0))
    per_mva = 1e6 / (math.sqrt(3.0) * nd.V_BASE_LV) / 1e3   # kA for one MVA at 400 V
    for value in (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5):
        fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
    if narrow():      # whole kiloamperes only, so that the last tick keeps its unit and stands clear of the edge
        plot.xticks([0.0, 1.0, 2.0, 3.0], ["0", "1", "2", "3 kA"])
    else:
        plot.xticks([0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5], ["0", "0.5", "1", "1.5", "2", "2.5", "3", unit("3.5", "kA")])
    plot.xaxis()
    fig.line(plot.x, plot.y, plot.x + plot.w, plot.y, "zero thin")
    for level in (0.0, 0.5, 1.0, 1.5, 2.0):
        x = plot.px(level * per_mva)
        fig.line(x, plot.y - 3.0, x, plot.y, "sec thin")
        fig.text(x, plot.y - s * 0.6, f"{level:g} MVA" if level == 2.0 else f"{level:g}", "s secf num", "middle")
    for k, (number, row) in enumerate(rows):
        y = top + k * pitch + 4.0
        fig.text(plot.x + units(4), y + s * 1.0, T(f"bus {number}: {v(row['magnitude']):.4f} pu → {ka(row['current'])}, {mva(row['short_circuit_power'])}",
                                                   f"母线 {number}：{v(row['magnitude']):.4f} pu → {ka(row['current'])}，{mva(row['short_circuit_power'])}"), "s num")
        fig.add(f'<rect x="{plot.px(0.0):.2f}" y="{y + s * 1.5:.2f}" width="{plot.px(v(row["current"]) / 1e3) - plot.px(0.0):.2f}" height="{bar:.2f}" class="s1f" style="stroke:none"/>')
    fig.cursor = s * 1.6
    fig.note(T("Impedance seen from the fault, per unit on 100 kVA: " + "; ".join(f"bus {k} {z_text(row['impedance'])}" for k, row in rows) + ". Generator set off.",
               "从故障点看进去的阻抗，以 100 kVA 为基准的标幺值：" + "；".join(f"母线 {k} {z_text(row['impedance'])}" for k, row in rows) + "。发电机组断开。"))
    return fig


# ----------------------------------------------------------------------------- what each source gives into a fault at bus 2

def fig_sources() -> Figure:
    r = result()
    a = r["at_bus_2"]
    g, c = a["generator"], a["converter"]
    levels = g["levels"]
    limit = f"{v(c['limit']):.1f} × {v(c['rated_current']):.2f} A"
    fig = Figure(340, T("Into a fault at bus 2 the generator set adds several times its rated current, the converter hardly more than its own",
                        "母线 2 短路时，发电机组提供数倍于额定值的电流，变换器只比自身额定电流略多"),
                 T("A fault at bus 2 and the three sources that feed it, one phase, per unit on 100 kVA: two voltage sources behind impedances and one current source at "
                   "its limit. Currents RMS, symmetrical, first cycles. Calculated from assumed data; the converter's limit is assumed",
                   "母线 2 的短路和向它供电的三个电源，取一相，以 100 kVA 为基准的标幺值：两个阻抗后面的电压源和一个处于限值的电流源。"
                   "电流为有效值、周期分量、最初几个周波。由假设数据计算；变换器的电流限值是假设值"),
                 T(f"A circuit with an upright busbar, bus 2, and a fault from it to the reference at the right. Three branches reach the busbar from the left. "
                   f"The first is the grid with the transformer: a source of 1 per unit behind {z_text(r['buses']['2']['impedance'])} per unit, giving "
                   f"{ka(a['grid']['current'])}. The second is the generator set: a source of 1 per unit behind its subtransient reactance of "
                   f"j{v(g['reactance']):.2f} per unit, giving {amp(g['current'])}. The third is the converter behind cable B: a current source limited to "
                   f"{limit}, giving {amp(c['current'])}.",
                   f"一个电路：竖直的母线 2，右边是从母线到参考点的短路。三条支路从左边接到母线上。第一条是电网和变压器：{z_text(r['buses']['2']['impedance'])} 标幺值后面的 "
                   f"1 标幺值电源，提供 {ka(a['grid']['current'])}。第二条是发电机组：次暂态电抗 j{v(g['reactance']):.2f} 标幺值后面的 1 标幺值电源，"
                   f"提供 {amp(g['current'])}。第三条是电缆 B 后面的变换器：限制在 {limit} 的电流源，提供 {amp(c['current'])}。"))
    sch = Schematic(fig, y=30)
    bar = sch.bus((16, 0), 14, "v", label=bus(2), side="above")
    for y, name, value, current, kind in ((1, T("grid, ", "电网、") + sym("T", "1"), z_text(r["buses"]["2"]["impedance"]), ka(a["grid"]["current"]), "source_ac"),
                                          (7, T("generator set", "发电机组"), f"j{v(g['reactance']):.2f}", amp(g["current"]), "source_ac"),
                                          (13, T("cable B", "电缆 B"), "", amp(c["current"]), "source_current")):
        z = sch.part("impedance", (10, y), "left", label=name, value=value or None, side="below")
        source = sch.part(kind, (3, y + 2), label="1 pu" if kind == "source_ac" else T("limit", "限值"), value=current, side="left", accent=kind == "source_current")
        sch.part("ground", source.pin("n"))
        sch.wire(source.pin("p"), z.pin("a"))
        sch.wire(z.pin("b"), bar.point(y))
    sch.wire(bar.point(7), (21, 7), (21, 9))
    sch.part("ground", (21, 9), label=T("fault", "短路"), side="right")
    sch.draw()
    fig.note(T(f"Each source carries the current it gives. The converter: {limit} = {amp(c['current'])}, its assumed limit. The generator set: "
               f"{amp(levels['subtransient']['current'])} at first, {amp(levels['transient']['current'])} behind its transient and "
               f"{amp(levels['synchronous']['current'])} behind its synchronous reactance.",
               f"每个电源旁标出它提供的电流。变换器：{limit} = {amp(c['current'])}，这是假设的限值。发电机组：起初为 {amp(levels['subtransient']['current'])}，"
               f"按暂态电抗为 {amp(levels['transient']['current'])}，按同步电抗为 {amp(levels['synchronous']['current'])}。"))
    return fig


# ----------------------------------------------------------------------------- the fault current over time

def fig_offset() -> Figure:
    r = result()
    s = size("small")
    panel, gap = 118.0, s * 4.4
    top = s * 2.4
    rows = [(2, r["buses"]["2"]), (3, r["buses"]["3"])]
    fig = Figure(top + 2 * panel + gap + s * 2.2, T("The current cannot jump: a decaying offset joins the symmetrical current, and lasts longer where the path is reactive",
                                                    "电流不能突变：周期分量上叠加一个衰减的非周期分量（直流分量），路径的电抗成分越大，它持续得越久"),
                 T(f"Instantaneous fault current of one phase against time in ms, in units of the peak of the symmetrical current, {SQRT2} times its RMS value, for the instant of the "
                   "largest offset; fault at bus 2 above, at bus 3 below. Calculated from assumed data, not measured".replace("{I}", " I"),
                   f"一相短路电流的瞬时值随时间（ms）的变化，以周期分量的峰值、即其有效值的 {SQRT2} 倍为单位，对应非周期分量最大的短路时刻；上图为母线 2 短路，下图为母线 3 短路。"
                   "由假设数据计算，不是测量值"),
                 T(f"Two plots over 60 milliseconds, three cycles. In each a sine wave of amplitude 1, the symmetrical current, starts at its negative peak; a "
                   f"dashed curve, the offset, starts at plus 1 and decays; their sum, the fault current, starts at zero. For the fault at bus 2 the offset "
                   f"decays with a time constant of {1e3 * v(rows[0][1]['time_constant']):.1f} milliseconds and the first peak reaches "
                   f"{v(rows[0][1]['peak_factor']):.3f}. For the fault at bus 3 the time constant is {1e3 * v(rows[1][1]['time_constant']):.1f} milliseconds, "
                   f"the offset is gone within the first half cycle and the first peak is {v(rows[1][1]['peak_factor']):.3f}.",
                   f"两幅 60 毫秒（三个周波）的曲线图。每幅图中，幅值为 1 的正弦波是周期分量，从负峰值开始；虚线是非周期分量，从正 1 开始衰减；两者之和是短路电流，"
                   f"从零开始。母线 2 短路时，非周期分量的时间常数为 {1e3 * v(rows[0][1]['time_constant']):.1f} 毫秒，第一个峰值达到 "
                   f"{v(rows[0][1]['peak_factor']):.3f}。母线 3 短路时，时间常数为 {1e3 * v(rows[1][1]['time_constant']):.1f} 毫秒，非周期分量在前半个周波内就已消失，"
                   f"第一个峰值为 {v(rows[1][1]['peak_factor']):.3f}。"))
    for k, (number, row) in enumerate(rows):
        y = top + k * (panel + gap)
        z = complex(v(row["r"]), v(row["x"]))
        plot = Plot(fig, 44.0, y, 386.0, panel, (0.0, 60.0), (-1.25, 2.0))
        plot.grid([-1.0, 0.0, 1.0], ["\u22121", "0", "1"])
        times = [0.06 * j / 600 for j in range(601)]
        parts = [lab.offset_current(z, -math.pi / 2.0, t) for t in times]
        plot.curve([(1e3 * t, a) for t, (a, _) in zip(times, parts)], "s3 thin")
        plot.curve([(1e3 * t, b) for t, (_, b) in zip(times, parts)], "s2 dash")
        plot.curve([(1e3 * t, a + b) for t, (a, b) in zip(times, parts)], "s1 thick")
        peak_at = max(range(len(times)), key=lambda j: abs(sum(parts[j])) if times[j] <= 0.02 else 0.0)
        plot.marker(1e3 * times[peak_at], sum(parts[peak_at]), "s1f")
        fig.text(plot.px(1e3 * times[peak_at]) - units(4), plot.py(sum(parts[peak_at])) - units(9),
                 T(f"{v(row['peak_factor']):.3f}: {ka(row['first_peak'])} peak", f"{v(row['peak_factor']):.3f}：峰值 {ka(row['first_peak'])}"), "s num")
        fig.text(plot.x, y - s * 0.9, T(f"fault at bus {number}: time constant {1e3 * v(row['time_constant']):.1f} ms",
                                                 f"母线 {number} 短路：时间常数 {1e3 * v(row['time_constant']):.1f} ms"), "s num")
        plot.xticks([0, 10, 20, 30, 40, 50, 60], ["0", "10", "20", "30", "40", "50", "60 ms"])
    fig.cursor = s * 1.4
    fig.legend([("line", "s1", T("fault current", "短路电流")), ("line", "s3", T("symmetrical current", "周期分量")), ("dash", "s2", T("decaying offset", "衰减的非周期分量"))])
    fig.note(T(f"One unit is {SQRT2} times the RMS fault current of the bus: {ka(rows[0][1]['symmetrical_peak'])} at bus 2, {ka(rows[1][1]['symmetrical_peak'])} at bus 3. "
               "The grid's part only; the generator set is off.",
               f"一个单位等于该母线短路电流有效值的 {SQRT2} 倍：母线 2 为 {ka(rows[0][1]['symmetrical_peak'])}，母线 3 为 {ka(rows[1][1]['symmetrical_peak'])}。"
               "只含电网提供的部分；发电机组断开。"))
    return fig


# ----------------------------------------------------------------------------- the place of the fault along cable A (interactive)

@functools.lru_cache(maxsize=None)
def place_row(distance: float) -> dict:
    return next(row for row in result()["along_cable_a"] if v(row["distance"]) == distance)


@functools.lru_cache(maxsize=1)
def place_curve() -> list[dict]:
    return [lab.at_place(10.0 * k) for k in range(41)]


def place_readouts(distance: float) -> list[tuple[tuple[str, str], str]]:
    row = place_row(distance)
    return [(("Fault current from the grid", "电网提供的短路电流"), ka(row["current"])),
            (("Voltage that remains at bus 2", "母线 2 的残余电压"), f"{v(row['voltage_bus_2']):.3f} pu"),
            (("Impedance up to the fault", "到故障点的阻抗"), f"{v(row['magnitude']):.4f} pu")]


def fig_place(distance: float | None = None) -> Figure:
    distance = nd.CABLE_A_LENGTH if distance is None else distance
    row = place_row(distance)
    st, s = size("text"), size("small")
    panel, gap = 96.0, s * 3.0
    top = s * 1.6
    height = top + 2 * panel + gap + s * 2.4 + st * 1.5 * 3 + 4.0
    values = place_readouts(distance)
    fig = Figure(height, T("A fault further along the cable draws less current and leaves more voltage at the busbar behind it",
                           "故障点沿电缆越远，短路电流越小，它后面母线上剩下的电压越高"),
                 T("Three-phase fault on cable A against its distance from bus 2 in m: above, the fault current from the grid in kA (RMS, symmetrical); below, the "
                   "voltage that remains at bus 2 during the fault, per unit. Load neglected. Calculated from assumed data, not measured",
                   "电缆 A 上的三相短路，横轴是故障点到母线 2 的距离，单位 m。上图是电网提供的短路电流的周期分量有效值，单位 kA；"
                   "下图是故障期间母线 2 的残余电压，标幺值。忽略负载。由假设数据计算，不是测量值"),
                 T(f"Two curves over the 400 metres of cable A, from bus 2 on the left to bus 3 on the right. The upper one, the fault current, falls from "
                   f"{ka(place_row(0.0)['current'])} to {ka(place_row(nd.CABLE_A_LENGTH)['current'])}. The lower one, the voltage that remains at bus 2, rises from zero to "
                   f"{v(place_row(nd.CABLE_A_LENGTH)['voltage_bus_2']):.3f} per unit. A marker stands at {distance:.0f} metres: {values[0][1]}, {values[1][1]}, with "
                   f"{values[2][1]} between the source and the fault.",
                   f"电缆 A 全长 400 米上的两条曲线，左端是母线 2，右端是母线 3。上面一条是短路电流，从 {ka(place_row(0.0)['current'])} 降到 "
                   f"{ka(place_row(nd.CABLE_A_LENGTH)['current'])}。下面一条是母线 2 的残余电压，从零升到 {v(place_row(nd.CABLE_A_LENGTH)['voltage_bus_2']):.3f} 标幺值。"
                   f"标记点位于 {distance:.0f} 米处：{values[0][1]}，{values[1][1]}，电源到故障点之间的阻抗为 {values[2][1]}。"), fixed=True)
    curve = place_curve()
    upper = Plot(fig, 44.0, top, 386.0, panel, (0.0, 400.0), (0.0, 3.5))
    upper.grid([0.0, 1.0, 2.0, 3.0], ["0", "1", "2", unit("3", "kA")], zero=False)
    upper.curve([(v(item["distance"]), v(item["current"]) / 1e3) for item in curve], "s1 thick")
    lower = Plot(fig, 44.0, top + panel + gap, 386.0, panel, (0.0, 400.0), (0.0, 1.0))
    lower.grid([0.0, 0.25, 0.5, 0.75, 1.0], ["0", "0.25", "0.50", "0.75", unit("1.00", "pu")], zero=False)
    lower.curve([(v(item["distance"]), v(item["voltage_bus_2"])) for item in curve], "s2 thick")
    for item in result()["along_cable_a"]:
        fig.disc(upper.px(v(item["distance"])), upper.py(v(item["current"]) / 1e3), units(2.2), "s1f")
        fig.disc(lower.px(v(item["distance"])), lower.py(v(item["voltage_bus_2"])), units(2.2), "s2f")
    for plot in (upper, lower):
        fig.line(plot.px(distance), plot.y, plot.px(distance), plot.y + plot.h, "sec thin dash")
        plot.xaxis()
    upper.xticks([0, 400], [bus(2), bus(3)])
    lower.xticks([0, 100, 200, 300, 400], ["0", "100", "200", "300", "400 m"])
    upper.marker(distance, v(row["current"]) / 1e3, "s1f")
    lower.marker(distance, v(row["voltage_bus_2"]), "s2f")
    lines = [T(f"fault {distance:.0f} m from bus 2: {values[0][1]} from the grid", f"故障点距母线 2 {distance:.0f} m：电网提供 {values[0][1]}"),
             T(f"voltage that remains at bus 2: {values[1][1]}", f"母线 2 的残余电压：{values[1][1]}"),
             T(f"impedance up to the fault: {values[2][1]}", f"电源到故障点的阻抗：{values[2][1]}")]
    y = top + 2 * panel + gap + s * 2.4
    for line in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, line, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", "s1", T("fault current from the grid", "电网提供的短路电流")), ("line", "s2", T("voltage that remains at bus 2", "母线 2 的残余电压"))])
    return fig


def place_step(distance: float) -> dict:
    values = place_readouts(distance)
    name = f"{distance:.0f} m"
    return {
        "number": distance,
        "value": both(lambda: name),
        "alt": both(lambda: T(f"Three-phase fault on cable A, {name} from bus 2: the grid gives {values[0][1]} through {values[2][1]}, and {values[1][1]} of the "
                              f"voltage remains at bus 2.",
                              f"电缆 A 上距母线 2 {name} 处三相短路：电网经 {values[2][1]} 的阻抗提供 {values[0][1]}，母线 2 的残余电压为 {values[1][1]}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: value)} for label, value in values],
    }


FIGURES = {
    "ps07-equivalent": fig_equivalent,
    "ps07-buses": fig_buses,
    "ps07-sources": fig_sources,
    "ps07-offset": fig_offset,
    "ps07-place": fig_place,
}

INTERACTIVE = {
    "ps07-place": {
        "parameter": {"id": "fault-place", "kind": "range", "label": lambda: T("Place of the fault on cable A, from bus 2", "故障点在电缆 A 上的位置（距母线 2）")},
        "steps": lab.PLACES, "default": nd.CABLE_A_LENGTH,
        "frame": fig_place, "describe": place_step,
    },
}
