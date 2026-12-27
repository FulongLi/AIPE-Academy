"""Figures of the lesson "The network in per unit: from single-line diagram to impedance diagram" (Power Systems,
lesson 1), drawn from labs/power-systems/ps_per_unit.py. The course network is an assumed design that describes no
real site; every figure is a calculation on it, none is a measurement. The single-line diagram and the impedance
diagrams are drawn with the schematic kit."""
from __future__ import annotations

import functools
import math

import network_design as nd
import ps_per_unit as lab
from figure_tools import OMEGA, Figure, Plot, Schematic, T, both, narrow, size, sym, unit, units, v

OUT = "assets/power-systems/ac-power-networks"
PREFIX = "ps01-"


@functools.lru_cache(maxsize=None)
def result(fault_level: float = nd.GRID_FAULT_LEVEL) -> dict:
    return lab.analyse(fault_level)


def bus(k: int) -> str:
    return T(f"bus {k}", f"母线 {k}")


def pu(value: float, digits: int = 4) -> str:
    return f"{value:.{digits}f}".rstrip("0").rstrip(".") if digits > 4 else f"{value:.{digits}f}"


def z_text(r: float, x: float, digits: int = 4) -> str:
    """r + jx as the lesson prints it: the resistance with two decimals, the reactance with `digits`."""
    return f"{r:.2f} + j{x:.{digits}f}" if r else f"j{x:.{digits}f}"


def mva(value: float) -> str:
    return f"{value / 1e6:g} MVA"


def lg(value: float) -> float:
    return math.log10(value)


# ----------------------------------------------------------------------------- key picture: the single-line diagram

def fig_single_line() -> Figure:
    r = result()
    e = r["elements"]
    fig = Figure(520, T("The course network on one line: a grid, a transformer, a busbar with two cables, a load, a converter and a standby generator set",
                        "课程网络的单线图：电网、变压器、带两条电缆的母线、负载、变换器和备用发电机组"),
                 T("Single-line diagram: one line stands for three phases; a thick bar is a busbar, a small square a circuit breaker, open where its "
                   "contact stands aside. All values assumed",
                   "单线图：一条线代表三相；粗线是母线，小方框是断路器，触头甩向一侧表示断开。全部数值为假设值"),
                 T("A single-line diagram from top to bottom. The grid, with a fault level of 20 MVA, feeds bus 1 at 11 kV. Through a breaker and "
                   "the transformer T1 of 100 kVA, connected delta to earthed star, it feeds bus 2 at 400 V. From bus 2 hang a generator set of "
                   "60 kVA behind an open breaker, cable A of 400 m leading to bus 3 with a load of 40 kW, and cable B of 200 m leading to bus 4 with a "
                   "converter of 10 kW.",
                   "一幅自上而下的单线图。短路容量为 20 MVA 的电网接到 11 kV 的母线 1，经断路器和三角形—接地星形联结的 100 kVA 变压器 T1 接到 400 V 的母线 2。"
                   "母线 2 下面挂着经一台断开的断路器接入的 60 kVA 发电机组、通向母线 3 和 40 kW 负载的 400 m 电缆 A，以及通向母线 4 和 10 kW 变换器的 200 m 电缆 B。"))
    sch = Schematic(fig, y=22)
    sch.part("grid", (10, 3), "down", label=T("grid", "电网"), value=mva(v(e["grid"]["given"]["fault_level"])), side="left")
    sch.bus((7, 3), 6, label=bus(1), value="11 kV")
    q1 = sch.part("breaker", (10, 6))
    t1 = sch.part("transformer_2w", (10, 11), inside=("delta", "star_earthed"), label=sym("T", "1"),
                  value=f"{v(e['transformer']['given']['rating']) / 1e3:.0f} kVA, {100 * v(e['transformer']['given']['impedance']):.0f} %")
    q2 = sch.part("breaker", (10, 16))
    bus2 = sch.bus((2, 19), 20, label=bus(2), value="400 V")
    sch.wire((10, 3), q1.pin("a"))
    sch.wire(q1.pin("b"), t1.pin("p"))
    sch.wire(t1.pin("s"), q2.pin("a"))
    sch.wire(q2.pin("b"), bus2.point(8))
    q3 = sch.part("breaker_open", (4, 22))
    set_ = sch.part("machine", (4, 25), inside="G", label=T("generator set", "发电机组"), value=f"{v(e['generator']['given']['rating']) / 1e3:.0f} kVA", side="below")
    sch.wire(bus2.point(2), q3.pin("a"))
    sch.wire(q3.pin("b"), set_.pin("t"))
    cable_a = sch.part("impedance", (12, 23), label=T("cable A", "电缆 A"), value=f"{v(e['cable_a']['given']['length']):.0f} m")
    bus3 = sch.bus((10, 26), 4, label=bus(3), side="left")
    sch.part("load", bus3.point(2), label=T("load", "负载"), value=f"{v(e['load']['given']['power']) / 1e3:.0f} kW")
    sch.wire(bus2.point(10), cable_a.pin("a"))
    sch.wire(cable_a.pin("b"), bus3.point(2))
    cable_b = sch.part("impedance", (20, 23), label=T("cable B", "电缆 B"), value=f"{v(e['cable_b']['given']['length']):.0f} m")
    bus4 = sch.bus((18, 26), 4, label=bus(4))
    conv = sch.part("converter", (20, 29), inside=("3~", "="), open_pins=("b",), label=T("converter", "变换器"), value=f"{v(e['converter']['given']['power']) / 1e3:.0f} kW")
    sch.wire(bus2.point(18), cable_b.pin("a"))
    sch.wire(cable_b.pin("b"), bus4.point(2))
    sch.wire(bus4.point(2), conv.pin("a"))
    sch.draw()
    fig.note(T("An assumed network that describes no real site. The generator set is on standby: it is off in the base case.",
               "这是一个假设的网络，不代表任何实际场站。发电机组处于备用状态：基本工况下它不运行。"))
    return fig


# ----------------------------------------------------------------------------- one base power, one base impedance per level

def fig_bases() -> Figure:
    r = result()
    base, e = r["base"], r["elements"]
    zb_lv, zb_hv = v(base["lv"]["impedance"]), v(base["hv"]["impedance"])
    two = r["two_sides"]
    s = size("small")
    fig = Figure(212, T("One per-unit value, two values in ohms: each voltage level has its own base impedance",
                        "一个标幺值，两个欧姆值：每个电压等级有自己的基准阻抗"),
                 T(f"Three logarithmic scales of impedance that share one position: per unit on {v(base['power']) / 1e3:.0f} kVA, ohms at 400 V "
                   f"(base {zb_lv:.2f} {OMEGA}) and ohms at 11 kV (base {zb_hv:.0f} {OMEGA}). A calculation, not a measurement",
                   f"三条位置对齐的阻抗对数刻度：以 {v(base['power']) / 1e3:.0f} kVA 为基准的标幺值、400 V 侧的欧姆值（基准 {zb_lv:.2f} {OMEGA}）"
                   f"和 11 kV 侧的欧姆值（基准 {zb_hv:.0f} {OMEGA}）。计算结果，不是测量值"),
                 T(f"Three horizontal logarithmic scales, one above the other. The upper one is in per unit from 0.001 to 10. The middle one is in "
                   f"ohms at 400 V, where 1 per unit is {zb_lv:.2f} ohms; the lower one is in ohms at 11 kV, where 1 per unit is {zb_hv:.0f} ohms. "
                   f"The transformer stands at {v(two['per_unit']):.2f} per unit, which is {v(two['ohm_at_400v']):.3f} ohms on the 400 V scale and "
                   f"{v(two['ohm_at_11kv']):.1f} ohms on the 11 kV scale. The grid, cable A and the generator set are marked at their per-unit values.",
                   f"三条上下排列的水平对数刻度。上面一条是标幺值，从 0.001 到 10。中间一条是 400 V 侧的欧姆值，1 个标幺值等于 {zb_lv:.2f} 欧；"
                   f"下面一条是 11 kV 侧的欧姆值，1 个标幺值等于 {zb_hv:.0f} 欧。变压器位于 {v(two['per_unit']):.2f} 标幺值处，"
                   f"在 400 V 刻度上是 {v(two['ohm_at_400v']):.3f} 欧，在 11 kV 刻度上是 {v(two['ohm_at_11kv']):.1f} 欧。电网、电缆 A 和发电机组标在各自的标幺值处。"))
    x0, w = (58.0 if narrow() else 64.0), (370.0 if narrow() else 366.0)
    top = s * 1.4
    rows = [top + 40.0, top + 100.0, top + 160.0]
    plot = Plot(fig, x0, top, w, 160.0, (-3.0, 1.0), (0.0, 1.0))
    px = plot.px
    marks = [("s1", v(e["grid"]["x"]), 2), ("s2", v(two["per_unit"]), 1), ("s2", v(two["per_unit"]), 2),
             ("s3", abs(complex(v(e["cable_a"]["r"]), v(e["cable_a"]["x"]))), 1), ("s4", v(e["generator"]["xd_transient"]), 1)]
    for cls, value, row in marks:
        fig.line(px(lg(value)), rows[0], px(lg(value)), rows[row], cls + " thin dash")
    names = [T("per unit", "标幺值"), T(f"{OMEGA} at 400 V", f"400 V 侧 {OMEGA}"), T(f"{OMEGA} at 11 kV", f"11 kV 侧 {OMEGA}")]
    scales = [[(k, f"{10.0 ** k:g}") for k in (-3, -2, -1, 0, 1)],
              [(lg(value / zb_lv), f"{value:g}") for value in (0.1, 1.0, 10.0)],
              [(lg(value / zb_hv), f"{value:g}") for value in (10.0, 100.0, 1000.0)]]
    for y, name, ticks in zip(rows, names, scales):
        fig.line(x0, y, x0 + w, y, "zero thin")
        fig.text(x0 + w, y - (s * 2.0 if y == rows[0] else 14.0 + s * 0.2), name, "s secf", "end")
        for position, label in ticks + ([(lg(0.01 / zb_lv), "")] if y == rows[1] else [(lg(10000.0 / zb_hv), "")] if y == rows[2] else []):
            fig.line(px(position), y - 3.0, px(position), y + 3.0, "sec thin")
            if not label:
                continue
            fig.text(px(position), y - s * 0.6 if y == rows[0] else y + s * 1.25, label, "s secf num", "middle")
    for cls, value, row in marks:
        for y in (rows[0], rows[row]):
            fig.dot(px(lg(value)), y, cls + "f")
    fig.text(px(lg(v(two["per_unit"]))) - units(7), rows[1] - units(8), f"{v(two['ohm_at_400v']):.3f} {OMEGA}", "s num", "end")
    fig.text(px(lg(v(two["per_unit"]))) - units(7), rows[2] - units(8), f"{v(two['ohm_at_11kv']):.1f} {OMEGA}", "s num", "end")
    fig.see(rows[2] + s * 1.7)
    fig.cursor = s * 0.6
    fig.legend([("dot", "s1f", T(f"grid: {v(e['grid']['x']):.3f} pu", f"电网：{v(e['grid']['x']):.3f} pu")),
                ("dot", "s2f", T(f"transformer T1: {v(two['per_unit']):.2f} pu", f"变压器 T1：{v(two['per_unit']):.2f} pu")),
                ("dot", "s3f", T(f"cable A: {abs(complex(v(e['cable_a']['r']), v(e['cable_a']['x']))):.4f} pu", f"电缆 A：{abs(complex(v(e['cable_a']['r']), v(e['cable_a']['x']))):.4f} pu")),
                ("dot", "s4f", T(f"generator set, transient: {v(e['generator']['xd_transient']):.4f} pu", f"发电机组，暂态：{v(e['generator']['xd_transient']):.4f} pu"))])
    fig.note(T("Magnitudes of the impedances on the common base. A dashed line joins each element to the scale of the level it is connected at; the transformer belongs to both.",
               "公共基准下各阻抗的模。虚线把每个元件连到它所接电压等级的刻度上；变压器同时属于两个等级。"))
    return fig


# ----------------------------------------------------------------------------- from each element's own base to the common base

def fig_common_base() -> Figure:
    r = result()
    e = r["elements"]
    g = e["generator"]
    s = size("small")
    rows = [
        (T("grid", "电网"), mva(v(e["grid"]["given"]["fault_level"])), 1.0, v(e["grid"]["x"]), "s1"),
        (T("transformer T1", "变压器 T1"), f"{v(e['transformer']['given']['rating']) / 1e3:.0f} kVA", v(e["transformer"]["given"]["impedance"]), v(e["transformer"]["magnitude"]), "s2"),
        (T("G, subtransient", "发电机组，次暂态"), f"{v(g['given']['rating']) / 1e3:.0f} kVA", v(g["given"]["xd_subtransient"]), v(g["xd_subtransient"]), "s4"),
        (T("G, transient", "发电机组，暂态"), f"{v(g['given']['rating']) / 1e3:.0f} kVA", v(g["given"]["xd_transient"]), v(g["xd_transient"]), "s4"),
        (T("G, synchronous", "发电机组，同步"), f"{v(g['given']['rating']) / 1e3:.0f} kVA", v(g["given"]["xd"]), v(g["xd"]), "s4"),
    ]
    pitch = 44.0
    height = s * 1.4 + pitch * len(rows) + 6.0
    fig = Figure(height + s * 2.0, T("A value given on a rating moves to the common base by the ratio of the two powers",
                                     "按额定容量给出的值，乘以两个容量之比就换到公共基准"),
                 T("Per-unit impedance of each element on its own rating (open dot) and on the common base of 100 kVA (filled dot), logarithmic scale. "
                   "A calculation on assumed data, not a measurement",
                   "各元件的标幺阻抗：按自身额定容量（空心点）和按 100 kVA 公共基准（实心点），对数刻度。基于假设数据的计算结果，不是测量值"),
                 T(f"Five rows on a logarithmic scale from 0.001 to 10 per unit, each with an arrow from the value on the element's own rating to the "
                   f"value on 100 kVA. The grid, 1 per unit on its fault level of 20 MVA, moves far to the left, to {v(e['grid']['x']):.3f}. The "
                   f"transformer, rated 100 kVA, stays at {v(e['transformer']['magnitude']):.2f}. The three reactances of the 60 kVA generator set move "
                   f"a little to the right: {v(g['given']['xd_subtransient']):.2f} to {v(g['xd_subtransient']):.2f}, {v(g['given']['xd_transient']):.2f} "
                   f"to {v(g['xd_transient']):.3f} and {v(g['given']['xd']):.1f} to {v(g['xd']):.1f}.",
                   f"五行，对数刻度从 0.001 到 10 标幺值，每行有一个箭头，从按元件自身额定容量的值指向按 100 kVA 的值。电网按其 20 MVA 短路容量为 1 标幺值，"
                   f"向左移动很远，到 {v(e['grid']['x']):.3f}。额定容量为 100 kVA 的变压器停在 {v(e['transformer']['magnitude']):.2f} 不动。"
                   f"60 kVA 发电机组的三个电抗略向右移：{v(g['given']['xd_subtransient']):.2f} 到 {v(g['xd_subtransient']):.2f}，"
                   f"{v(g['given']['xd_transient']):.2f} 到 {v(g['xd_transient']):.3f}，{v(g['given']['xd']):.1f} 到 {v(g['xd']):.1f}。"))
    top = s * 1.4
    plot = Plot(fig, 58.0, top, 372.0, pitch * len(rows), (-3.0, 1.0), (0.0, float(len(rows))))
    for k in (-3, -2, -1, 0, 1):
        fig.line(plot.px(k), plot.y, plot.px(k), plot.y + plot.h, "grid thin")
    plot.xticks([-3, -2, -1, 0, 1], ["0.001", "0.01", "0.1", "1", unit("10", "pu")])
    plot.xaxis()
    for k, (name, rating, own, common, cls) in enumerate(rows):
        y = plot.py(len(rows) - k - 0.7)
        fig.text(plot.x + units(4), y - pitch * 0.36, T(f"{name}, {rating}: {own:g} → {common:.4g} pu", f"{name}，{rating}：{own:g} → {common:.4g} pu"), "s")
        a, b = plot.px(lg(own)), plot.px(lg(common))
        if abs(a - b) > units(12):
            fig.arrow(a, y, b - math.copysign(units(5), b - a), y, cls, cls + "f")
        fig.circle(a, y, units(4), cls + " white")
        fig.dot(b, y, cls + "f")
    fig.cursor = s * 1.6
    fig.note(T("Each row names the element's own base power. G is the generator set. The transformer does not move: its rating is the common base. The grid's own base is its fault level, on which its impedance is 1 pu.",
               "每行标出元件自身的基准容量。变压器不动：它的额定容量就是公共基准。电网自身的基准是它的短路容量，在这个基准下它的阻抗为 1 pu。"))
    return fig


# ----------------------------------------------------------------------------- the impedance diagram

def fig_impedance_diagram() -> Figure:
    r = result()
    e, paths = r["elements"], r["paths"]
    to3 = paths["3"]
    fig = Figure(420, T("In per unit the transformer is one more series impedance, and the whole network is one circuit",
                        "在标幺制下，变压器只是又一个串联阻抗，整个网络成为一个电路"),
                 T("Impedance diagram of the course network, per unit on 100 kVA, one phase of the star equivalent; generator set off. Calculated from assumed data",
                   "课程网络的阻抗图，以 100 kVA 为基准的标幺值，星形等效的一相；发电机组断开。由假设数据计算"),
                 T(f"A circuit from top to bottom: a voltage source of 1 per unit, the reactance of the grid j{v(e['grid']['x']):.3f}, bus 1, the "
                   f"transformer impedance {z_text(v(e['transformer']['r']), v(e['transformer']['x']))}, bus 2. From bus 2 cable A, "
                   f"{z_text(v(e['cable_a']['r']), v(e['cable_a']['x']), 2)}, leads to bus 3 and the load, and cable B, "
                   f"{z_text(v(e['cable_b']['r']), v(e['cable_b']['x']), 2)}, leads to bus 4 and the converter. No transformer symbol is left. "
                   f"From the source to bus 3 the impedances add up to {z_text(v(to3['r']), v(to3['x']))} per unit.",
                   f"一个自上而下的电路：1 标幺值的电压源、电网电抗 j{v(e['grid']['x']):.3f}、母线 1、变压器阻抗 "
                   f"{z_text(v(e['transformer']['r']), v(e['transformer']['x']))}、母线 2。从母线 2 出发，电缆 A（"
                   f"{z_text(v(e['cable_a']['r']), v(e['cable_a']['x']), 2)}）通向母线 3 和负载，电缆 B（{z_text(v(e['cable_b']['r']), v(e['cable_b']['x']), 2)}）"
                   f"通向母线 4 和变换器。图中不再有变压器符号。从电源到母线 3，阻抗之和为 {z_text(v(to3['r']), v(to3['x']))} 标幺值。"))
    sch = Schematic(fig, y=24)
    source = sch.part("source_ac", (4, 3), label="1.0 pu", side="left")
    sch.part("ground", source.pin("n"))
    zg = sch.part("impedance", (10, 4), label=T("grid", "电网"), value=f"j{v(e['grid']['x']):.3f}")
    bus1 = sch.bus((7, 7), 6, label=bus(1))
    zt = sch.part("impedance", (10, 10), label=sym("T", "1"), value=z_text(v(e["transformer"]["r"]), v(e["transformer"]["x"])), accent=True)
    bus2 = sch.bus((4, 13), 16, label=bus(2))
    za = sch.part("impedance", (8, 16), label=T("cable A", "电缆 A"), value=z_text(v(e["cable_a"]["r"]), v(e["cable_a"]["x"]), 2))
    bus3 = sch.bus((6, 19), 4, label=bus(3), side="left")
    sch.part("load", bus3.point(2), label=T("load", "负载"))
    zb = sch.part("impedance", (16, 16), label=T("cable B", "电缆 B"), value=z_text(v(e["cable_b"]["r"]), v(e["cable_b"]["x"]), 2))
    bus4 = sch.bus((14, 19), 4, label=bus(4))
    conv = sch.part("converter", (16, 22), inside=("~", "="), open_pins=("b",), label=T("converter", "变换器"))
    sch.wire(source.pin("p"), (10, 1), zg.pin("a"))
    sch.wire(zg.pin("b"), bus1.point(3))
    sch.wire(bus1.point(3), zt.pin("a"))
    sch.wire(zt.pin("b"), bus2.point(6))
    sch.wire(bus2.point(4), za.pin("a"))
    sch.wire(za.pin("b"), bus3.point(2))
    sch.wire(bus2.point(12), zb.pin("a"))
    sch.wire(zb.pin("b"), bus4.point(2))
    sch.wire(bus4.point(2), conv.pin("a"))
    sch.draw()
    fig.note(T(f"From the source to bus 3: {z_text(v(to3['r']), v(to3['x']))} pu, a magnitude of {v(to3['magnitude']):.3f} pu. "
               f"The cable gives most of the resistance, the transformer most of the reactance.",
               f"从电源到母线 3：{z_text(v(to3['r']), v(to3['x']))} pu，模为 {v(to3['magnitude']):.3f} pu。电阻主要来自电缆，电抗主要来自变压器。"))
    return fig


# ----------------------------------------------------------------------------- shares against the fault level of the grid (interactive)

@functools.lru_cache(maxsize=None)
def share_row(fault_level: float) -> dict:
    return next(row for row in result()["against_fault_level"] if v(row["fault_level"]) == fault_level)


def share_readouts(fault_level: float) -> list[tuple[tuple[str, str], str]]:
    row = share_row(fault_level)
    return [(("Reactance of the grid", "电网电抗"), f"{v(row['grid_x']):.4f} pu"),
            (("Source to bus 3", "电源到母线 3"), f"{v(row['magnitude']):.4f} pu"),
            (("Fault level at bus 3", "母线 3 的短路容量"), f"{v(row['fault_level_at_bus']) / 1e6:.3f} MVA")]


def fig_shares(fault_level: float | None = None) -> Figure:
    fault_level = nd.GRID_FAULT_LEVEL if fault_level is None else fault_level
    row = share_row(fault_level)
    parts = row["parts"]
    st, s = size("text"), size("small")
    bar_h, gap = 30.0, 34.0
    top = s * 2.6
    height = top + 2 * bar_h + gap + s * 2.2 + st * 1.5 * 3 + 6.0
    fig = Figure(height, T("Seen from the load, the grid is a small part of the impedance: the transformer and the cable decide",
                           "从负载看过去，电网只占阻抗的一小部分：起决定作用的是变压器和电缆"),
                 T("Resistance and reactance from the source to bus 3, per unit on 100 kVA, by element, for a fault level of the grid. Calculated from assumed data, not measured",
                   "从电源到母线 3 的电阻和电抗，以 100 kVA 为基准的标幺值，按元件分段，对应一个电网短路容量。由假设数据计算，不是测量值"),
                 T(f"Two stacked bars on one scale from 0 to 0.1 per unit, for a grid with a fault level of {mva(fault_level)}. The upper bar is the "
                   f"resistance from the source to bus 3: {v(parts['transformer']['r']):.2f} from the transformer and {v(parts['cable']['r']):.2f} from "
                   f"cable A. The lower bar is the reactance: {v(parts['grid']['x']):.4f} from the grid, {v(parts['transformer']['x']):.4f} from the "
                   f"transformer and {v(parts['cable']['x']):.2f} from the cable. The impedance from the source to bus 3 has a magnitude of "
                   f"{v(row['magnitude']):.4f} per unit, a fault level of {v(row['fault_level_at_bus']) / 1e6:.3f} MVA at bus 3.",
                   f"同一刻度（0 到 0.1 标幺值）上的两条分段条形，对应短路容量为 {mva(fault_level)} 的电网。上面一条是从电源到母线 3 的电阻："
                   f"变压器 {v(parts['transformer']['r']):.2f}，电缆 A {v(parts['cable']['r']):.2f}。下面一条是电抗：电网 {v(parts['grid']['x']):.4f}，"
                   f"变压器 {v(parts['transformer']['x']):.4f}，电缆 {v(parts['cable']['x']):.2f}。从电源到母线 3 的阻抗的模为 {v(row['magnitude']):.4f} 标幺值，"
                   f"相当于母线 3 的短路容量为 {v(row['fault_level_at_bus']) / 1e6:.3f} MVA。"), fixed=True)
    plot = Plot(fig, 58.0, top, 372.0, 2 * bar_h + gap, (0.0, 0.1), (0.0, 1.0))
    for value in (0.0, 0.02, 0.04, 0.06, 0.08, 0.1):
        fig.line(plot.px(value), plot.y - 4.0, plot.px(value), plot.y + plot.h, "grid thin")
    plot.xticks([0.0, 0.02, 0.04, 0.06, 0.08, 0.1], ["0", "0.02", "0.04", "0.06", "0.08", unit("0.1", "pu")])
    plot.xaxis()
    for k, (key, name) in enumerate((("r", T("resistance", "电阻")), ("x", T("reactance", "电抗")))):
        y = top + k * (bar_h + gap)
        fig.text(plot.x, y - s * 0.5, T(f"{name}: {v(row[key]):.4f} pu", f"{name}：{v(row[key]):.4f} pu"), "s num")
        start = 0.0
        for part, cls in (("grid", "s1f"), ("transformer", "s2f"), ("cable", "s3f")):
            value = v(parts[part][key])
            if value > 0.0:
                fig.add(f'<rect x="{plot.px(start):.2f}" y="{y + 4.0:.2f}" width="{max(plot.px(start + value) - plot.px(start) - 1.0, 0.6):.2f}" height="{bar_h - 8.0:.2f}" class="{cls}" style="stroke:none"/>')
            start += value
    values = share_readouts(fault_level)
    lines = [T(f"grid of {mva(fault_level)}: {values[0][1]}", f"电网 {mva(fault_level)}：{values[0][1]}"),
             T(f"source to bus 3: {values[1][1]}", f"电源到母线 3：{values[1][1]}"),
             T(f"fault level at bus 3: {values[2][1]}", f"母线 3 的短路容量：{values[2][1]}")]
    y = top + 2 * bar_h + gap + s * 2.2
    for line in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, line, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("box", "s1f", T("grid", "电网")), ("box", "s2f", T("transformer T1", "变压器 T1")), ("box", "s3f", T("cable A", "电缆 A"))])
    return fig


def shares_step(fault_level: float) -> dict:
    row = share_row(fault_level)
    values = share_readouts(fault_level)
    name = mva(fault_level)
    return {
        "number": fault_level / 1e6,
        "value": both(lambda: name),
        "alt": both(lambda: T(f"Grid with a fault level of {name}: its reactance is {values[0][1]}, {100 * v(row['share_of_x']['grid']):.1f} % of the reactance "
                              f"from the source to bus 3. The impedance to bus 3 is {values[1][1]}, a fault level of {values[2][1]} there.",
                              f"电网短路容量为 {name}：它的电抗为 {values[0][1]}，占电源到母线 3 的电抗的 {100 * v(row['share_of_x']['grid']):.1f} %。"
                              f"到母线 3 的阻抗为 {values[1][1]}，该处短路容量为 {values[2][1]}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: value)} for label, value in values],
    }


# ----------------------------------------------------------------------------- what a tap leaves in the diagram

def fig_tap() -> Figure:
    tap = lab.analyse(tap=-1, sweep=False)["tap"]
    zt = result()["elements"]["transformer"]
    ratio = f"{v(tap['ratio']):.3f} : 1"
    fig = Figure(170, T("Away from the nominal ratio an ideal transformer stays in the diagram, with a ratio close to one",
                        "偏离额定变比时，图中留下一个变比接近 1 的理想变压器"),
                 T("Per-unit model of T1 one tap step below the nominal ratio on the 11 kV winding: an ideal ratio in front of the transformer impedance. Assumed data",
                   "T1 在 11 kV 绕组比额定变比低一档时的标幺值模型：变压器阻抗前面有一个理想变比。假设数据"),
                 T(f"A circuit from left to right: bus 1, an ideal transformer with the ratio {ratio}, the transformer impedance "
                   f"{z_text(v(zt['r']), v(zt['x']))} per unit, bus 2. With {v(tap['ratio']):.3f} per unit of turns on the 11 kV side, 1 per unit at "
                   f"bus 1 gives {v(tap['no_load_voltage_bus_2']):.4f} per unit at bus 2 without load.",
                   f"一个自左向右的电路：母线 1、变比为 {ratio} 的理想变压器、{z_text(v(zt['r']), v(zt['x']))} 标幺值的变压器阻抗、母线 2。"
                   f"11 kV 侧的匝数为 {v(tap['ratio']):.3f} 标幺值时，母线 1 的 1 标幺值在空载时使母线 2 为 {v(tap['no_load_voltage_bus_2']):.4f} 标幺值。"))
    sch = Schematic(fig, y=30)
    bus1 = sch.bus((2, 0), 6, "v", label=bus(1), side="above")
    ideal = sch.part("transformer_ideal", (8.25, 3), label=ratio, side="above", accent=True)
    z = sch.part("impedance", (15, 1), "left", label=sym("T", "1"), value=z_text(v(zt["r"]), v(zt["x"])))
    bus2 = sch.bus((20, 0), 6, "v", label=bus(2), side="above")
    sch.wire(bus1.point(1), ideal.pin("p1"))
    sch.wire(ideal.pin("p2"), bus1.point(5))
    sch.wire(ideal.pin("s1"), z.pin("a"))
    sch.wire(z.pin("b"), bus2.point(1))
    sch.wire(ideal.pin("s2"), bus2.point(5))
    sch.draw()
    fig.note(T(f"Without load, 1 pu at bus 1 gives 1 / {v(tap['ratio']):.3f} = {v(tap['no_load_voltage_bus_2']):.4f} pu at bus 2. At the nominal ratio the ideal transformer is 1 : 1 and vanishes.",
               f"空载时，母线 1 的 1 pu 在母线 2 给出 1 / {v(tap['ratio']):.3f} = {v(tap['no_load_voltage_bus_2']):.4f} pu。在额定变比下，理想变压器为 1 : 1，从图中消失。"))
    return fig


FIGURES = {
    "ps01-single-line": fig_single_line,
    "ps01-bases": fig_bases,
    "ps01-common-base": fig_common_base,
    "ps01-impedance-diagram": fig_impedance_diagram,
    "ps01-shares": fig_shares,
    "ps01-tap": fig_tap,
}

INTERACTIVE = {
    "ps01-shares": {
        "parameter": {"id": "grid-fault-level", "kind": "range", "label": lambda: T("Fault level of the grid behind bus 1", "母线 1 后面电网的短路容量")},
        "steps": lab.FAULT_LEVELS, "default": nd.GRID_FAULT_LEVEL,
        "frame": fig_shares, "describe": shares_step,
    },
}
