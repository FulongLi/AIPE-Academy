"""Figures of the lesson mosfet-and-igbt-structure, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools
import math

import device_structure as structure_lab  # noqa: E402
from figure_tools import Figure, Plot, size, units, T, both, v, unit, MU, OMEGA
from _semiconductor import log_grid

OUT = "assets/power-electronics/devices-inside"
PREFIX = "s4-"


@functools.lru_cache(maxsize=None)
def structure() -> dict:
    return structure_lab.analyse()


def cell(fig: Figure, igbt: bool) -> None:
    """One cell of a vertical device as layers (not to scale): source metal, gate on its oxide, p wells with n+ regions,
    drift region, back layer, drain metal. Every name stands inside its layer, so that nothing leaves the canvas."""
    x0, x1, top = 70.0, 370.0, 30.0
    mid = (x0 + x1) / 2.0
    fig.rect(x0, top + 18.0, x1 - x0, 114.0, "neutral f")                       # drift region
    fig.fill_rect(x0, top + 132.0, x1 - x0, 22.0, "white")                       # back layer: heavily doped, drawn darker
    for _ in range(2):
        fig.fill_rect(x0, top + 132.0, x1 - x0, 22.0, "t2" if igbt else "t1")
    fig.rect(x0, top + 132.0, x1 - x0, 22.0, "ink o thin")
    fig.fill_rect(x0, top + 154.0, x1 - x0, 8.0, "inkf")                         # drain or collector metal
    wells = ((x0, x0 + 38.0), (x1 - 96.0, x1 - 86.0))                            # (left edge of the well, left edge of its n+ region)
    for left, inner in wells:
        fig.fill_rect(left, top + 18.0, 96.0, 46.0, "white")
        fig.fill_rect(left, top + 18.0, 96.0, 46.0, "t2")
        fig.rect(left, top + 18.0, 96.0, 46.0, "ink o thin")
        for _ in range(2):
            fig.fill_rect(inner, top + 18.0, 48.0, 20.0, "t1")
        fig.rect(inner, top + 18.0, 48.0, 20.0, "ink o thin")
        fig.text(inner + 24.0, top + 35.0, "n+", "s secf", "middle")
        fig.text(left + 48.0, top + 58.0, T("p body", "p 体区"), "s secf", "middle")
    fig.fill_rect(x0, top + 10.0, 62.0, 8.0, "inkf")                             # source metal, left and right
    fig.fill_rect(x1 - 62.0, top + 10.0, 62.0, 8.0, "inkf")
    fig.rect(mid - 70.0, top, 140.0, 14.0, "accent f")                           # the gate reaches over the edge of the n+ regions
    fig.line(mid - 70.0, top + 16.0, mid + 70.0, top + 16.0, "sec thin")         # the oxide under it
    # Electrons: out of the n+ region, along the surface under the gate (the channel), then down through the drift region.
    for sign in (-1.0, 1.0):
        fig.polyline([(mid + sign * 78.0, top + 20.5), (mid + sign * 50.0, top + 20.5), (mid + sign * 42.0, top + 40.0)], "s1 thick")
        fig.arrow(mid + sign * 42.0, top + 40.0, mid + sign * 42.0, top + 104.0, "s1 thick", "s1f")
    if igbt:                                                                     # holes: from the p+ layer up to the p body
        for dx in (-112.0, 112.0):
            fig.arrow(mid + dx, top + 128.0, mid + dx, top + 70.0, "s2 thick", "s2f")
    fig.text(mid, top + 11.0, T("gate", "栅极"), "s", "middle")
    fig.text(mid, top + 40.0, T("channel", "沟道"), "s secf", "middle")
    fig.text(x0 + 31.0, top + 5.0, T("emitter", "发射极") if igbt else T("source", "源极"), "s secf", "middle")
    fig.text(x1 - 31.0, top + 5.0, T("emitter", "发射极") if igbt else T("source", "源极"), "s secf", "middle")
    fig.text(mid, top + 124.0, T("n\u2212 drift region", "n\u2212 漂移区"), "s secf", "middle")
    fig.text(mid, top + 148.0, T("p+ layer", "p+ 层") if igbt else T("n+ substrate", "n+ 衬底"), "s secf", "middle")
    fig.text(mid, top + 178.0, T("collector", "集电极") if igbt else T("drain", "漏极"), "s secf", "middle")


def fig_structure_cell() -> Figure:
    d = structure()
    fig = Figure(224, T("A power MOSFET conducts from top to bottom, and one thick, lightly doped layer blocks the voltage",
                        "功率 MOSFET 自上而下导电，电压由一层较厚的轻掺杂层来承受"),
                 T("One cell of a vertical MOSFET in cross-section; a schematic drawing, not to scale", "垂直型 MOSFET 一个元胞的剖面；示意图，未按比例"),
                 T("A cross-section drawn as layers. At the top, source metal at the left and right and the gate in the middle, lying on a thin "
                   "oxide. Under the source, two wells of p-type material, each with a small n-plus region inside. Below them the thick "
                   "n-minus drift region, then the n-plus substrate and the drain metal at the bottom. Arrows show the electrons going from "
                   "the n-plus regions sideways along the surface under the gate, the channel, and then straight down through the drift region.",
                   "用分层方式画出的剖面。顶部左右两侧是源极金属，中间是栅极，栅极下面有一层薄氧化层。源极下面是两个 p 型阱，"
                   "每个阱里有一小块 n+ 区。再往下是较厚的 n\u2212 漂移区，然后是 n+ 衬底，最底下是漏极金属。箭头表示电子从 n+ 区出发，"
                   "沿栅极下方的表面（沟道）横向流动，再垂直向下穿过漂移区。"))
    cell(fig, igbt=False)
    fig.cursor = size("small") * 0.6
    fig.legend([("line", "s1", T("electrons, with the gate on", "栅极开通时的电子流")), ("box", "accent", T("gate", "栅极")),
                ("box", "t2", T("p-type", "p 型")), ("box", "t1", T("heavily doped n-type", "重掺杂 n 型"))])
    return fig


def fig_structure_field() -> Figure:
    d = structure()
    si, sic = d["drift"]["silicon"], d["drift"]["silicon_carbide"]
    u = v(d["inputs"]["blocking_voltage"])
    fig = Figure(214, T("The blocking voltage is the area under the field, so a material that stands more field needs a thinner layer",
                        "阻断电压等于电场曲线下的面积，所以能承受更强电场的材料只需要更薄的一层"),
                 T(f"Electric field through the drift region at {u:.0f} V; one-dimensional sketch with round material constants",
                   f"{u:.0f} V 时漂移区内的电场；采用近似材料常数的一维示意"),
                 T(f"Two triangles of electric field against depth. Silicon: from 0.3 megavolts per centimetre at the junction down to zero "
                   f"at a depth of {1e6 * v(si['thickness']):.0f} micrometres. Silicon carbide: from 2.5 megavolts per centimetre down to zero at "
                   f"{1e6 * v(sic['thickness']):.1f} micrometres. Both triangles have the same area, {u:.0f} V.",
                   f"电场随深度变化的两个三角形。硅：结处为 0.3 MV/cm，到 {1e6 * v(si['thickness']):.0f} 微米深处降为零。"
                   f"碳化硅：从 2.5 MV/cm 降到 {1e6 * v(sic['thickness']):.1f} 微米处为零。两个三角形面积相同，都是 {u:.0f} V。"))
    plot = Plot(fig, 40, 10, 380, 150, (0.0, 90.0), (0.0, 2.75))
    plot.grid([0.3, 1.0, 2.0, 2.5], ["0.3", "1", "2", "2.5"])
    plot.xaxis()
    for key, cls, fill in (("silicon", "s1", "t1"), ("silicon_carbide", "s2", "t2")):
        points = [(1e6 * v(r["depth"]), v(r["field"]) / 1e8) for r in d["field"][key]]
        plot.area(points, fill)
        plot.curve(points, cls + " thick")
    plot.xticks([0, 20, 40, 60, 80], ["0", "20", "40", "60", f"80 {MU}m"])
    fig.text(plot.x + units(4), plot.y - units(2), T("field, in MV/cm", "电场（MV/cm）"), "s secf")
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"silicon: {1e6 * v(si['thickness']):.0f} {MU}m", f"硅：{1e6 * v(si['thickness']):.0f} {MU}m")),
                ("line", "s2", T(f"silicon carbide: {1e6 * v(sic['thickness']):.1f} {MU}m", f"碳化硅：{1e6 * v(sic['thickness']):.1f} {MU}m"))])
    return fig


def voltage_row(u: float) -> dict:
    return next(r for r in structure()["against_voltage"] if abs(v(r["blocking_voltage"]) - u) < 1e-6)


def milliohm_cm2(quantity: dict) -> float:
    return 1e7 * v(quantity)   # Ohm m^2 -> mOhm cm^2


def fig_structure_resistance(u: float = 1200.0) -> Figure:
    row = voltage_row(u)
    si, sic = milliohm_cm2(row["silicon"]["specific_resistance"]), milliohm_cm2(row["silicon_carbide"]["specific_resistance"])
    s = size("small")
    fig = Figure(s * 3.4 + 176.0 + s * 3.6,
                 T("Blocking more voltage costs resistance with the square of the voltage", "要阻断更高的电压，电阻按电压的平方增加"),
                 T(f"Resistance times area of the drift region against rated voltage, both on logarithmic scales, in m{OMEGA}\u00b7cm\u00b2",
                   f"漂移区的电阻与面积之积随额定电压的变化，双对数坐标，单位 m{OMEGA}\u00b7cm\u00b2"),
                 T("Two parallel straight lines on logarithmic axes that rise from the lower left to the upper right: resistance times area "
                   "of the drift region against the rated voltage from 300 V to 5000 V. The line of silicon lies more than two decades "
                   "above the line of silicon carbide. A marked point on each line shows the rated voltage that is selected.",
                   "双对数坐标上两条平行的直线，从左下升到右上：额定电压从 300 V 到 5000 V 时漂移区的电阻与面积之积。"
                   "硅的直线比碳化硅的直线高出两个数量级以上。两条线上各有一个标记点，表示所选的额定电压。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 176, (math.log10(300.0), math.log10(5000.0)), (-2.0, 3.6))
    log_grid(plot, [math.log10(x) for x in (600, 900, 1200, 1700, 3300)], ["600", "", "1200", "", "3300 V"], [-1.0, 0.0, 1.0, 2.0, 3.0], ["0.1", "1", "10", "100", "1000"])
    for key, cls in (("silicon", "s1"), ("silicon_carbide", "s2")):
        ends = [structure_lab.drift(structure_lab.MATERIALS[key], x)["specific_resistance"] * 1e7 for x in (300.0, 5000.0)]
        plot.curve([(math.log10(300.0), math.log10(ends[0])), (math.log10(5000.0), math.log10(ends[1]))], cls + " thick")
    plot.fig.line(plot.px(math.log10(u)), plot.y, plot.px(math.log10(u)), plot.y + plot.h, "sec dot")
    plot.marker(math.log10(u), math.log10(si), "s1f")
    plot.marker(math.log10(u), math.log10(sic), "s2f")
    fig.text(6.0, s * 1.0, T(f"{u:.0f} V: silicon {si:.1f} m{OMEGA}\u00b7cm\u00b2, {1e6 * v(row['silicon']['thickness']):.0f} {MU}m thick",
                             f"额定 {u:.0f} V：硅 {si:.1f} m{OMEGA}\u00b7cm\u00b2，厚 {1e6 * v(row['silicon']['thickness']):.0f} {MU}m"), "s")
    fig.text(6.0, s * 2.4, T(f"silicon carbide {sic:.3f} m{OMEGA}\u00b7cm\u00b2, {1e6 * v(row['silicon_carbide']['thickness']):.1f} {MU}m thick",
                             f"碳化硅 {sic:.3f} m{OMEGA}\u00b7cm\u00b2，厚 {1e6 * v(row['silicon_carbide']['thickness']):.1f} {MU}m"), "s secf")
    fig.cursor = s * 1.4
    fig.legend([("line", "s1", T("silicon", "硅")), ("line", "s2", T("silicon carbide", "碳化硅"))])
    return fig


def structure_resistance_step(u: float) -> dict:
    row = voltage_row(u)
    si, sic = milliohm_cm2(row["silicon"]["specific_resistance"]), milliohm_cm2(row["silicon_carbide"]["specific_resistance"])
    thick = 1e6 * v(row["silicon_carbide"]["thickness"])
    return {
        "number": u,
        "value": both(lambda: f"{u:.0f} V"),
        "alt": both(lambda: T(f"Rated voltage {u:.0f} V: the drift region of silicon has {si:.1f} milliohm square centimetres, that of silicon carbide "
                              f"{sic:.3f}, with a layer {thick:.1f} micrometres thick.",
                              f"额定电压 {u:.0f} V：硅漂移区为 {si:.1f} m{OMEGA}\u00b7cm\u00b2，碳化硅漂移区为 {sic:.3f} m{OMEGA}\u00b7cm\u00b2，其漂移层厚 {thick:.1f} 微米。")),
        "readouts": [
            {"label": both(lambda: T("Silicon", "硅")), "value": both(lambda: f"{si:.1f} m{OMEGA}\u00b7cm\u00b2")},
            {"label": both(lambda: T("Silicon carbide", "碳化硅")), "value": both(lambda: f"{sic:.3f} m{OMEGA}\u00b7cm\u00b2")},
            {"label": both(lambda: T("Silicon-carbide layer", "碳化硅漂移层")), "value": both(lambda: f"{thick:.1f} {MU}m")},
        ],
    }


def fig_structure_capacitance() -> Figure:
    d = structure()
    curve = d["capacitance"]["curve"]
    u = v(d["inputs"]["blocking_voltage"])
    fig = Figure(262, T("As the voltage rises the depletion layer widens, and the capacitance across it shrinks",
                        "电压升高时耗尽层变宽，跨在它上面的电容随之减小"),
                 T(f"Depletion width and capacitance per area of the silicon-carbide drift region against voltage; one-dimensional sketch",
                   "碳化硅漂移区的耗尽层宽度和单位面积电容随电压的变化；一维示意"),
                 T(f"Two curves against the voltage from zero to {u:.0f} V. Above, the width of the depletion layer: it grows with the square "
                   f"root of the voltage and reaches the full {1e6 * v(d['drift']['silicon_carbide']['thickness']):.1f} micrometres at {u:.0f} V. Below, "
                   "the capacitance per area: very large at low voltage, where the curve enters the panel from its upper edge, it falls steeply at first and then ever more slowly.",
                   f"电压从零到 {u:.0f} V 的两条曲线。上面是耗尽层宽度：随电压的平方根增大，到 {u:.0f} V 时达到整个漂移层的 "
                   f"{1e6 * v(d['drift']['silicon_carbide']['thickness']):.1f} 微米。下面是单位面积电容：低电压时很大，曲线从图的上边缘进入，先急剧下降，然后越来越慢。"))
    top = Plot(fig, 40, 8, 380, 86, (0.0, u), (0.0, 11.0))
    top.grid([5.0, 10.0], ["5", unit("10", f"{MU}m")])
    top.curve([(0.0, 0.0)] + [(v(r["voltage"]), 1e6 * v(r["depletion_width"])) for r in curve], "s1 thick")
    top.xaxis()
    low = Plot(fig, 40, 122, 380, 86, (0.0, u), (0.0, 6.4))
    low.grid([2.0, 4.0, 6.0], ["2", "4", "6"])
    points, top_of_panel = [(v(r["voltage"]), 1e5 * v(r["capacitance_per_area"])) for r in curve], 6.4
    inside = [p for p in points if p[1] <= top_of_panel]
    before = [p for p in points if p[1] > top_of_panel]
    if before:   # the curve enters the panel from above: start it on the upper edge, between the two points beside it
        (x0, y0), (x1, y1) = before[-1], inside[0]
        inside.insert(0, (x0 + (x1 - x0) * (y0 - top_of_panel) / (y0 - y1), top_of_panel))
    low.curve(inside, "s2 thick")
    low.xaxis()
    low.xticks([0, 400, 800, 1200], ["0", "400", "800", "1200 V"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("depletion width", "耗尽层宽度")), ("line", "s2", T("capacitance per area, in nF/cm\u00b2", "单位面积电容（nF/cm\u00b2）"))])
    return fig


def fig_structure_igbt() -> Figure:
    fig = Figure(224, T("In an IGBT the bottom layer is p-plus, and it floods the drift region with holes while the device is on",
                        "IGBT 的底层是 p+，器件导通时它向漂移区注入大量空穴"),
                 T("One cell of an IGBT in cross-section; a schematic drawing, not to scale", "IGBT 一个元胞的剖面；示意图，未按比例"),
                 T("The cross-section of the MOSFET with one change: the bottom layer is p-plus instead of n-plus, and the terminals are "
                   "called emitter and collector. Besides the arrows of the electrons, which go down from the gate region, a second set "
                   "of arrows points upwards from the bottom layer through the drift region to the p body: holes that the p-plus layer injects.",
                   "与 MOSFET 的剖面只有一处不同：底层是 p+ 而不是 n+，端子改称发射极和集电极。除了从栅极区域向下的电子箭头之外，"
                   "还有一组箭头从底层向上穿过漂移区指向 p 体区：这是 p+ 层注入的空穴。"))
    cell(fig, igbt=True)
    fig.cursor = size("small") * 0.6
    fig.legend([("line", "s1", T("electrons", "电子")), ("line", "s2", T("holes from the p+ layer", "p+ 层注入的空穴")),
                ("box", "accent", T("gate", "栅极")), ("box", "t2", T("p-type", "p 型")), ("box", "t1", T("n-plus", "n+"))])
    return fig


def fig_structure_tail() -> Figure:
    d = structure()
    g = d["igbt"]
    load, tail0 = v(d["inputs"]["load_current"]), v(g["tail_current_at_start"])
    fig = Figure(214, T("The holes that helped the IGBT conduct must disappear before it blocks: the current ends in a tail",
                        "帮助 IGBT 导通的空穴必须先消失，它才能阻断：电流拖着一条尾巴结束"),
                 T(f"Current at turn-off, {load:.1f} A; the tail is one exponential of assumed size, with the full voltage already across the device",
                   f"关断时的电流，{load:.1f} A；拖尾为一个假设大小的指数函数，此时器件已承受全部电压"),
                 T(f"Two curves of current against time at turn-off. The dashed one, a MOSFET, falls from {load:.1f} A to zero and stays there. "
                   f"The solid one, an IGBT, falls quickly to {tail0:.1f} A and then decays slowly towards zero over about a microsecond; the "
                   f"area under this tail is shaded and holds {1e6 * v(g['tail_charge']):.2f} microcoulombs.",
                   f"关断时电流随时间变化的两条曲线。虚线是 MOSFET：从 {load:.1f} A 降到零并保持为零。实线是 IGBT：先迅速降到 {tail0:.1f} A，"
                   f"然后在约一微秒内缓慢衰减到零；这条尾巴下面的面积画了阴影，对应 {1e6 * v(g['tail_charge']):.2f} 微库。"))
    plot = Plot(fig, 40, 10, 380, 150, (-100.0, 1050.0), (0.0, 26.0))
    plot.grid([10.0, 20.0], ["10", unit("20", "A")])
    plot.xaxis()
    tail = [(40.0 + 1e9 * v(r["time"]), v(r["current"])) for r in g["tail"]]
    plot.area(tail, "t2")
    plot.curve([(-100.0, load), (0.0, load), (40.0, 0.0), (1050.0, 0.0)], "sec dash")
    plot.curve([(-100.0, load), (0.0, load), (40.0, tail0)] + tail, "s2 thick")
    plot.xticks([0, 250, 500, 750], ["0", "250", "500", "750 ns"])
    fig.cursor = size("small") * 0.8
    fig.legend([("box", "t2", T(f"tail charge {1e6 * v(g['tail_charge']):.2f} {MU}C", f"拖尾电荷 {1e6 * v(g['tail_charge']):.2f} {MU}C")),
                ("line", "s2", T("IGBT", "IGBT")), ("dash", "sec", T("MOSFET", "MOSFET"))])
    return fig


FIGURES = {
    "s4-cell": fig_structure_cell,
    "s4-field": fig_structure_field,
    "s4-resistance": fig_structure_resistance,
    "s4-capacitance": fig_structure_capacitance,
    "s4-igbt": fig_structure_igbt,
    "s4-tail": fig_structure_tail,
}

INTERACTIVE = {
    "s4-resistance": {
        "parameter": {"id": "voltage", "kind": "range", "label": lambda: T("Rated blocking voltage", "额定阻断电压")},
        "steps": structure_lab.VOLTAGES, "default": 1200.0, "frame": fig_structure_resistance, "describe": structure_resistance_step,
    },
}
