"""Draw the figures of three lessons on what is inside a power device as SVG, from the numbers their labs compute.

    power-diodes-and-reverse-recovery   d4-*   labs/power-electronics/diode_recovery.py
    mosfet-and-igbt-structure           s4-*   labs/power-electronics/device_structure.py
    safe-operating-area                 a4-*   labs/power-electronics/device_soa.py

Every figure is written in English and Chinese, wide (720 px) and narrow (290 px), in the shared AIPE figure style
(scripts/figure_style.py); interactive figures have their frames and a manifest beside them
(docs/website-integration.md). The two cross-sections of a device cell are schematic drawings of layers, not to
scale and not the layout of any product. Original drawings: nothing here is traced or redrawn from a book, paper,
datasheet or website, and no curve is a maker's curve.

    python scripts/build_semiconductor_figures.py           write the figures
    python scripts/build_semiconductor_figures.py --check   fail if a committed file differs from the drawing code
"""
from __future__ import annotations

import functools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import device_soa as soa_lab  # noqa: E402
import device_structure as structure_lab  # noqa: E402
import diode_recovery as diode_lab  # noqa: E402
import lesson_figures as kit  # noqa: E402
from figure_style import Figure, Plot, size, units  # noqa: E402
from lesson_figures import MINUS, MU, OHM, T, both, unit, v  # noqa: E402

OUT = "assets/power-electronics/devices-inside"


def log_grid(plot: Plot, xs, x_labels, ys, y_labels) -> None:
    """Hairlines and labels of a plot whose ranges are given in decades."""
    s = size("small")
    for value in xs:
        plot.fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
    for value, label in zip(ys, y_labels):
        plot.fig.line(plot.x, plot.py(value), plot.x + plot.w, plot.py(value), "grid thin")
        plot.fig.text(plot.x - units(6), plot.py(value) + s * 0.35, label, "s secf num", "end")
    plot.xticks(xs, x_labels)


# ------------------------------------------------------------------------------------------- diodes and recovery

@functools.lru_cache(maxsize=None)
def diode() -> dict:
    return diode_lab.analyse()


def ns(rows: list[dict], key: str) -> list[tuple[float, float]]:
    return [(1e9 * v(r["time"]), v(r[key])) for r in rows]


def fig_diode_recovery() -> Figure:
    d = diode()
    pin = d["diodes"]["pin"]
    t_a, t_rr, i_rm, load = 1e9 * v(pin["t_a"]), 1e9 * v(pin["recovery_time"]), v(pin["peak_recovery_current"]), v(d["inputs"]["load_current"])
    fig = Figure(246, T("A diode that has carried current keeps conducting backwards until its stored charge is gone",
                        "导通过的二极管要等存储电荷被抽走，才停止反向导电"),
                 T(f"Current of the silicon PiN diode while the switch below it turns on; {load:.1f} A, {v(d['inputs']['di_dt']) / 1e9:.2f} kA/{MU}s, assumed diode",
                   f"下方开关开通时硅 PiN 二极管的电流；{load:.1f} A，{v(d['inputs']['di_dt']) / 1e9:.2f} kA/{MU}s，假设的二极管"),
                 T(f"The diode current against time. It starts at the load current of {load:.1f} A, falls in a straight line through zero, and goes on "
                   f"falling to minus {i_rm:.1f} A, {t_a:.0f} ns after the zero crossing. Then it returns to zero in a straight line, "
                   f"{t_rr:.0f} ns after the zero crossing. The triangle below zero is shaded: its area is the recovery charge of "
                   f"{1e6 * v(pin['recovery_charge']):.1f} microcoulombs.",
                   f"二极管电流随时间的变化。电流从 {load:.1f} A 的负载电流开始，沿直线下降并过零，过零后 {t_a:.0f} ns 降到 {MINUS}{i_rm:.1f} A。"
                   f"随后沿直线回到零，此时距过零 {t_rr:.0f} ns。零线以下的三角形画了阴影：它的面积就是 {1e6 * v(pin['recovery_charge']):.1f} 微库的反向恢复电荷。"))
    plot = Plot(fig, 40, 10, 380, 190, (-25.0, 65.0), (-70.0, 32.0))
    plot.grid([-60.0, -40.0, -20.0, 20.0], [f"{MINUS}60", f"{MINUS}40", f"{MINUS}20", unit("20", "A")])
    wave = ns(d["waveforms"], "diode_current")
    plot.area([p for p in wave if p[0] >= 0.0 and p[0] <= t_rr], "t2")
    plot.curve(wave, "s1 thick")
    plot.fig.line(plot.px(t_a), plot.py(0.0), plot.px(t_a), plot.py(-i_rm), "sec dot")
    plot.label(t_a / 2.0, 0.0, kit.lib.sym("t", "a"), "middle", dy=-6)
    plot.label((t_a + t_rr) / 2.0, 0.0, kit.lib.sym("t", "b"), "middle", dy=-6)
    plot.label(t_a, -i_rm, f"{MINUS}{i_rm:.1f} A", "start", dx=8, dy=4)
    plot.label(t_a * 0.72, -i_rm * 0.42, kit.lib.sym("Q", "rr"), "middle")
    plot.xticks([-20, 0, 20, 40, 60], ["\u221220", "0", "20", "40", "60 ns"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("diode current", "二极管电流")), ("box", "t2", T(f"recovery charge, {1e6 * v(pin['recovery_charge']):.1f} {MU}C", f"反向恢复电荷，{1e6 * v(pin['recovery_charge']):.1f} {MU}C"))])
    return fig


def di_dt_row(rate: float) -> dict:
    return next(r for r in diode()["against_di_dt"] if abs(v(r["di_dt"]) - rate) < 1.0)


def fig_diode_switch(rate: float = 1.0e9) -> Figure:
    d, row = diode(), di_dt_row(rate)
    load = v(d["inputs"]["load_current"])
    s = size("small")
    fig = Figure(s * 3.4 + 176.0 + s * 3.6,
                 T("The switch that turns on carries the load current and the recovery current together",
                   "正在开通的开关要同时承载负载电流和反向恢复电流"),
                 T(f"Current of the switch at turn-on against a silicon PiN diode with {1e6 * v(d['diodes']['pin']['recovery_charge']):.1f} {MU}C; load {load:.1f} A, assumed diode",
                   f"续流管为存有 {1e6 * v(d['diodes']['pin']['recovery_charge']):.1f} {MU}C 电荷的硅 PiN 二极管时，开关开通过程中的电流；负载 {load:.1f} A，假设的二极管"),
                 T("Two curves of the switch current against time. The dashed one, without recovery, rises in a straight line to the load "
                   "current and stays there. The solid one goes on rising beyond the load current to a peak, then falls back to the load "
                   "current. The faster the current rises, the higher and the narrower the peak.",
                   "开关电流随时间变化的两条曲线。虚线是没有反向恢复的情况：沿直线升到负载电流后保持不变。实线越过负载电流继续上升到一个峰值，"
                   "然后回落到负载电流。电流上升得越快，峰越高、越窄。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 176, (-130.0, 170.0), (0.0, 130.0))
    plot.grid([25.0, 50.0, 75.0, 100.0, 125.0], ["25", "50", "75", "100", unit("125", "A")])
    plot.xaxis()
    wave = ns(row["waveform"], "switch_current")
    t0 = wave[1][0]
    plot.curve([(-130.0, 0.0)] + [p for p in wave[1:3]] + [(170.0, load)], "sec dash")
    plot.curve([(-130.0, 0.0)] + wave[1:5] + [(170.0, load)], "s1 thick")
    plot.marker(wave[3][0], wave[3][1], "s2f")
    plot.xticks([-100, -50, 0, 50, 100, 150], ["\u2212100", "\u221250", "0", "50", "100", "150 ns"])
    fig.text(6.0, s * 1.0, T(f"rise at {rate / 1e9:.1f} kA/{MU}s: recovery peak {v(row['peak_recovery_current']):.1f} A",
                             f"电流上升率 {rate / 1e9:.1f} kA/{MU}s：恢复电流峰值 {v(row['peak_recovery_current']):.1f} A"), "s")
    fig.text(6.0, s * 2.4, T(f"switch peak {v(row['peak_switch_current']):.1f} A, extra {1e3 * v(row['energy_of_the_event']):.2f} mJ",
                             f"开关电流峰值 {v(row['peak_switch_current']):.1f} A，额外能量 {1e3 * v(row['energy_of_the_event']):.2f} mJ"), "s secf")
    fig.cursor = s * 1.4
    fig.legend([("line", "s1", T("with recovery", "有反向恢复")), ("dash", "sec", T("without", "无反向恢复")), ("dot", "s2f", T("peak", "峰值"))])
    return fig


def diode_switch_step(rate: float) -> dict:
    row = di_dt_row(rate)
    i_rm, peak, energy = v(row["peak_recovery_current"]), v(row["peak_switch_current"]), 1e3 * v(row["energy_of_the_event"])
    return {
        "number": rate,
        "value": both(lambda: f"{rate / 1e9:.1f} kA/{MU}s"),
        "alt": both(lambda: T(f"Current rising at {rate / 1e9:.1f} kiloamperes per microsecond: the recovery current peaks at {i_rm:.1f} A, the switch "
                              f"carries {peak:.1f} A at the peak, and the event costs {energy:.2f} mJ more than without recovery.",
                              f"电流上升率 {rate / 1e9:.1f} kA/{MU}s：恢复电流峰值 {i_rm:.1f} A，开关的峰值电流 {peak:.1f} A，"
                              f"这次开通比没有反向恢复时多消耗 {energy:.2f} mJ。")),
        "readouts": [
            {"label": both(lambda: T("Recovery peak", "恢复电流峰值")), "value": both(lambda: f"{i_rm:.1f} A")},
            {"label": both(lambda: T("Switch peak", "开关电流峰值")), "value": both(lambda: f"{peak:.1f} A")},
            {"label": both(lambda: T("Extra energy", "额外能量")), "value": both(lambda: f"{energy:.2f} mJ")},
        ],
    }


def fig_diode_energy() -> Figure:
    d = diode()
    base = 1e3 * v(d["reference"]["turn_on_energy_without_recovery"])
    rows = (("schottky", T("Schottky", "肖特基")), ("body", T("body diode", "体二极管")), ("pin", T("PiN", "PiN")))
    fig = Figure(214, T("The recovery charge is paid for at the full DC-link voltage, mostly in the switch",
                        "反向恢复电荷要按全部母线电压付出能量，而且大部分耗在开关里"),
                 T(f"Energy of one turn-on at {v(d['inputs']['dc_link_voltage']):.0f} V and {v(d['inputs']['load_current']):.1f} A against three assumed diodes",
                   f"{v(d['inputs']['dc_link_voltage']):.0f} V、{v(d['inputs']['load_current']):.1f} A 下，续流管分别为三种假设的二极管时开通一次的能量"),
                 T(f"Three stacked bars. Each starts with the same {base:.2f} mJ that the turn-on costs without recovery. On top of it: "
                   f"{1e3 * v(d['diodes']['schottky']['energy_of_the_event']):.2f} mJ for the charge of the Schottky diode's capacitance, {1e3 * v(d['diodes']['body']['energy_of_the_event']):.2f} mJ for the body diode and "
                   f"{1e3 * v(d['diodes']['pin']['energy_of_the_event']):.2f} mJ for the PiN diode; a thin top slice of the added part is the "
                   "share lost in the diode itself.",
                   f"三根堆叠柱。每根的底部都是没有反向恢复时开通一次的 {base:.2f} mJ。其上：肖特基二极管因电容充电增加 "
                   f"{1e3 * v(d['diodes']['schottky']['energy_of_the_event']):.2f} mJ，体二极管增加 "
                   f"{1e3 * v(d['diodes']['body']['energy_of_the_event']):.2f} mJ，PiN 二极管增加 {1e3 * v(d['diodes']['pin']['energy_of_the_event']):.2f} mJ；"
                   "增加部分顶上的一小段是耗在二极管自身的那一份。"))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, 3.0), (0.0, 2.75))
    plot.grid([1.0, 2.0], ["1", unit("2", "mJ")])
    plot.xaxis()
    for k, (key, name) in enumerate(rows):
        x = k + 0.5
        switch, own = 1e3 * v(d["diodes"][key]["extra_energy_in_the_switch"]), 1e3 * v(d["diodes"][key]["energy_in_the_diode"])
        plot.bar(x, base, 56.0, "s1f")
        if switch + own > 0.0:
            fig.fill_rect(plot.px(x) - 28.0, plot.py(base + switch), 56.0, plot.py(base) - plot.py(base + switch), "s2f")
            fig.fill_rect(plot.px(x) - 28.0, plot.py(base + switch + own), 56.0, max(plot.py(base + switch) - plot.py(base + switch + own), 1.0), "s4f")
        fig.text(plot.px(x), plot.py(base + switch + own) - 5, f"{base + switch + own:.2f} mJ", "s num", "middle")
        fig.text(plot.px(x), plot.y + plot.h + size("small") * 1.25, name, "s secf", "middle")
    fig.cursor = size("small") * 1.6
    fig.legend([("box", "s1f", T("turn-on without recovery", "无反向恢复时的开通能量")), ("box", "s2f", T("added in the switch", "开关中增加的部分")),
                ("box", "s4f", T("lost in the diode", "耗在二极管中的部分"))])
    return fig


def fig_diode_snap() -> Figure:
    d = diode()
    rows = d["against_softness"]
    fig = Figure(214, T("The same charge can leave gently or abruptly, and an abrupt end raises a voltage spike in the loop inductance",
                        "同样的电荷可以缓慢抽走，也可以突然截止；突然截止会在回路电感上激起电压尖峰"),
                 T(f"Recovery current of the PiN diode for three values of the softness; loop inductance {1e9 * v(d['inputs']['loop_inductance']):.0f} nH, assumed",
                   f"三种软度下 PiN 二极管的反向恢复电流；回路电感 {1e9 * v(d['inputs']['loop_inductance']):.0f} nH，假设值"),
                 T("Three triangles of recovery current below zero, all falling at the same rate from the zero crossing and all with the same "
                   "area. The snappy one reaches the deepest peak and returns to zero almost at once; the soft one has a shallower peak "
                   "and returns slowly. The steeper the return, the larger the voltage across the loop inductance.",
                   "零线以下的三个反向恢复电流三角形，过零后的下降速率相同，面积也相同。硬恢复的那个峰最深，几乎立刻回到零；"
                   "软恢复的那个峰较浅，回零也慢。回零越陡，回路电感上的电压越大。"))
    plot = Plot(fig, 40, 10, 380, 150, (-5.0, 70.0), (-72.0, 10.0))
    plot.grid([-60.0, -40.0, -20.0], [f"{MINUS}60", f"{MINUS}40", unit(f"{MINUS}20", "A")])
    for row, cls in zip(rows, ("s2", "s1", "s3")):
        wave = [p for p in ns(row["waveform"], "diode_current") if p[0] >= -5.0]
        plot.curve([(-5.0, 5.0 * v(d["inputs"]["di_dt"]) / 1e9)] + wave[1:], cls + " thick")
    plot.xticks([0, 20, 40, 60], ["0", "20", "40", "60 ns"])
    fig.cursor = size("small") * 0.8
    names = (T("snappy", "硬恢复"), T("as assumed", "假设值"), T("soft", "软恢复"))
    fig.legend([("line", cls, T(f"{name}, softness {v(row['softness']):.1f}: spike {v(row['overvoltage_at_snap_off']):.0f} V",
                                f"{name}，软度 {v(row['softness']):.1f}：尖峰 {v(row['overvoltage_at_snap_off']):.0f} V"))
                for row, cls, name in zip(rows, ("s2", "s1", "s3"), names)])
    return fig


def fig_diode_forward() -> Figure:
    d = diode()
    load = v(d["inputs"]["load_current"])
    kinds = (("pin", "s1", T("silicon PiN", "硅 PiN")), ("schottky", "s3", T("SiC Schottky", "SiC 肖特基")), ("body", "s2", T("MOSFET body diode", "MOSFET 体二极管")))
    fig = Figure(214, T("At the load current the PiN and the Schottky diode drop about the same, and the body diode about twice as much",
                        "在负载电流下，PiN 二极管和肖特基二极管的压降相近，体二极管的压降约为它们的两倍"),
                 T("Forward voltage against current of three assumed diodes; straight-line models", "三种假设二极管的正向电压随电流的变化；直线模型"),
                 T(f"Three straight lines of forward voltage against current from 0 to 40 A. At the load current of {load:.1f} A the silicon PiN "
                   f"diode drops {v(d['diodes']['pin']['forward_drop']):.2f} V, the silicon-carbide Schottky diode "
                   f"{v(d['diodes']['schottky']['forward_drop']):.2f} V and the body diode of the MOSFET {v(d['diodes']['body']['forward_drop']):.2f} V.",
                   f"电流从 0 到 40 A 时正向电压的三条直线。在 {load:.1f} A 的负载电流下，硅 PiN 二极管压降 {v(d['diodes']['pin']['forward_drop']):.2f} V，"
                   f"碳化硅肖特基二极管 {v(d['diodes']['schottky']['forward_drop']):.2f} V，MOSFET 体二极管 {v(d['diodes']['body']['forward_drop']):.2f} V。"))
    plot = Plot(fig, 40, 10, 380, 150, (0.0, 40.0), (0.0, 4.6))
    plot.grid([1.0, 2.0, 3.0, 4.0], ["1", "2", "3", unit("4", "V")])
    plot.xaxis()
    plot.fig.line(plot.px(load), plot.y, plot.px(load), plot.y + plot.h, "sec dot")
    plot.label(load, 4.6, T(f"load current {load:.1f} A", f"负载电流 {load:.1f} A"), "start", dx=6, dy=12, cls="s secf")
    for key, cls, _ in kinds:
        plot.curve([(v(r["current"]), v(r[key])) for r in d["forward"]], cls + " thick")
        plot.marker(load, v(d["diodes"][key]["forward_drop"]), cls + "f")
    plot.xticks([0, 10, 20, 30, 40], ["0", "10", "20", "30", "40 A"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", cls, f"{name}: {v(d['diodes'][key]['forward_drop']):.2f} V") for key, cls, name in kinds])
    return fig


# ------------------------------------------------------------------------------------------- structure of a device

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
                 T(f"Resistance times area of the drift region against rated voltage, both on logarithmic scales, in m{OHM}\u00b7cm\u00b2",
                   f"漂移区的电阻与面积之积随额定电压的变化，双对数坐标，单位 m{OHM}\u00b7cm\u00b2"),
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
    fig.text(6.0, s * 1.0, T(f"{u:.0f} V: silicon {si:.1f} m{OHM}\u00b7cm\u00b2, {1e6 * v(row['silicon']['thickness']):.0f} {MU}m thick",
                             f"额定 {u:.0f} V：硅 {si:.1f} m{OHM}\u00b7cm\u00b2，厚 {1e6 * v(row['silicon']['thickness']):.0f} {MU}m"), "s")
    fig.text(6.0, s * 2.4, T(f"silicon carbide {sic:.3f} m{OHM}\u00b7cm\u00b2, {1e6 * v(row['silicon_carbide']['thickness']):.1f} {MU}m thick",
                             f"碳化硅 {sic:.3f} m{OHM}\u00b7cm\u00b2，厚 {1e6 * v(row['silicon_carbide']['thickness']):.1f} {MU}m"), "s secf")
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
                              f"额定电压 {u:.0f} V：硅漂移区为 {si:.1f} m{OHM}\u00b7cm\u00b2，碳化硅漂移区为 {sic:.3f} m{OHM}\u00b7cm\u00b2，其漂移层厚 {thick:.1f} 微米。")),
        "readouts": [
            {"label": both(lambda: T("Silicon", "硅")), "value": both(lambda: f"{si:.1f} m{OHM}\u00b7cm\u00b2")},
            {"label": both(lambda: T("Silicon carbide", "碳化硅")), "value": both(lambda: f"{sic:.3f} m{OHM}\u00b7cm\u00b2")},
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
                   "the capacitance per area: very large at low voltage, it falls steeply at first and then ever more slowly.",
                   f"电压从零到 {u:.0f} V 的两条曲线。上面是耗尽层宽度：随电压的平方根增大，到 {u:.0f} V 时达到整个漂移层的 "
                   f"{1e6 * v(d['drift']['silicon_carbide']['thickness']):.1f} 微米。下面是单位面积电容：低电压时很大，先急剧下降，然后越来越慢。"))
    top = Plot(fig, 40, 8, 380, 86, (0.0, u), (0.0, 11.0))
    top.grid([5.0, 10.0], ["5", unit("10", f"{MU}m")])
    top.curve([(0.0, 0.0)] + [(v(r["voltage"]), 1e6 * v(r["depletion_width"])) for r in curve], "s1 thick")
    top.xaxis()
    low = Plot(fig, 40, 122, 380, 86, (0.0, u), (0.0, 6.4))
    low.grid([2.0, 4.0, 6.0], ["2", "4", "6"])
    low.curve([(v(r["voltage"]), 1e5 * v(r["capacitance_per_area"])) for r in curve], "s2 thick")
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


# ------------------------------------------------------------------------------------------- safe operating area

@functools.lru_cache(maxsize=None)
def soa(case: float = 25.0) -> dict:
    return soa_lab.analyse(case_temperature=case)


SOA_X, SOA_Y = (0.0, math.log10(1500.0)), (-1.0, math.log10(250.0))
LINE_CLASSES = ("s1 thick", "s2", "s3")


def soa_plot(fig: Figure, y: float, h: float) -> Plot:
    plot = Plot(fig, 40, y, 380, h, SOA_X, SOA_Y)
    log_grid(plot, [0.0, 1.0, 2.0, 3.0], ["1", "10", "100", "1000 V"], [-1.0, 0.0, 1.0, 2.0], ["0.1", "1", "10", unit("100", "A")])
    return plot


def clipped(points: list[tuple[float, float]], x_min: float, y_min: float) -> list[tuple[float, float]]:
    """A polyline cut where it leaves the plot at the left or at the bottom (coordinates in decades)."""
    out = []
    for a, b in zip(points, points[1:]):
        inside_a, inside_b = a[0] >= x_min and a[1] >= y_min, b[0] >= x_min and b[1] >= y_min
        if not inside_a and not inside_b:
            continue
        ends = []
        for p, q_, inside in ((a, b, inside_a), (b, a, inside_b)):
            if inside:
                ends.append(p)
                continue
            share = max((x_min - p[0]) / (q_[0] - p[0]) if p[0] < x_min else 0.0, (y_min - p[1]) / (q_[1] - p[1]) if p[1] < y_min else 0.0)
            ends.append((p[0] + share * (q_[0] - p[0]), p[1] + share * (q_[1] - p[1])))
        if not out or out[-1] != ends[0]:
            out.append(ends[0])
        out.append(ends[1])
    return out


def soa_lines(plot: Plot, data: dict, only=None) -> None:
    for line, cls in zip(data["lines"], LINE_CLASSES):
        if only is not None and line["pulse"] not in only:
            continue
        points = [(math.log10(v(p["voltage"])), math.log10(v(p["current"]))) for p in line["boundary"]]
        plot.curve(clipped(points, SOA_X[0], SOA_Y[0]), cls)


def pulse_name(line: dict) -> str:
    name = line["pulse"]
    return T("continuous", "连续") if name == "continuous" else name.replace("us", f"{MU}s")


def fig_soa_area() -> Figure:
    data = soa()
    lim = data["limits"]
    fig = Figure(246, T("Four limits enclose the safe operating area, and the limit of power moves out as the pulse gets shorter",
                        "四条界限围成安全工作区；脉冲越短，功率界限越向外移"),
                 T(f"Current against voltage of the representative MOSFET, both on logarithmic scales; case at {v(data['inputs']['case_temperature']):.0f} \u00b0C, "
                   "model lines with assumed figures",
                   f"代表性 MOSFET 的电流与电压，双对数坐标；壳温 {v(data['inputs']['case_temperature']):.0f} \u00b0C，采用假设参数的模型曲线"),
                 T(f"A closed area on logarithmic axes of voltage and current. At the left it is bounded by a rising straight line, the "
                   f"on-resistance. At the top by a horizontal line at {v(lim['largest_pulse_current']):.0f} A, the largest pulse current. At the "
                   f"right by a vertical line at {v(lim['rated_voltage']):.0f} V. Between them run three falling straight lines of constant power, "
                   "one for continuous operation and one each for pulses of 10 milliseconds and 1 millisecond, each further out than "
                   "the one before.",
                   f"电压和电流双对数坐标上的一块封闭区域。左边的界限是一条上升的直线，即导通电阻。上边是 {v(lim['largest_pulse_current']):.0f} A 处的水平线，"
                   f"即最大脉冲电流。右边是 {v(lim['rated_voltage']):.0f} V 处的竖线。它们之间有三条下降的等功率直线：一条对应连续工作，"
                   "另外两条分别对应 10 毫秒和 1 毫秒的脉冲，每一条都比前一条更靠外。"))
    plot = soa_plot(fig, 10, 190)
    soa_lines(plot, data)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", cls.split()[0], f"{pulse_name(line)}: {v(line['allowed_power']):.0f} W") for line, cls in zip(data["lines"], LINE_CLASSES)])
    return fig


def fig_soa_impedance() -> Figure:
    data = soa()
    stages = soa_lab.STAGES
    fig = Figure(214, T("A short pulse heats only the chip and what lies next to it, so the junction sees a small thermal impedance",
                        "短脉冲只来得及加热芯片及其紧邻的部分，所以结看到的热阻抗很小"),
                 T("Thermal impedance from junction to case against the length of a single pulse, both on logarithmic scales; assumed network",
                   "结到壳的热阻抗随单个脉冲长度的变化，双对数坐标；假设的热网络"),
                 T(f"A curve on logarithmic axes that rises from the lower left and flattens at the right, at the thermal resistance of "
                   f"{v(data['limits']['thermal_resistance_junction_to_case']):.1f} kelvin per watt. Two points are marked on it, at pulse lengths of "
                   "1 millisecond and 10 milliseconds.",
                   f"双对数坐标上的一条曲线，从左下方上升，到右边在 {v(data['limits']['thermal_resistance_junction_to_case']):.1f} K/W 的热阻处变平。"
                   "曲线上标出了两个点，脉冲长度分别为 1 毫秒和 10 毫秒。"))
    plot = Plot(fig, 40, 10, 380, 150, (-3.4, 1.0), (-1.6, 0.0))
    log_grid(plot, [-3.0, -2.0, -1.0, 0.0, 1.0], ["1 ms", "10 ms", "100 ms", "1 s", "10 s"], [-1.0, math.log10(0.5)], ["0.1", unit("0.5", "K/W")])
    plot.curve([(x / 20.0, math.log10(soa_lab.loss_core.foster_impedance(stages, 10.0 ** (x / 20.0)))) for x in range(-68, 21)], "s1 thick")
    for line, cls in list(zip(data["lines"], LINE_CLASSES))[1:]:
        t = v(line["duration"])
        plot.marker(math.log10(t), math.log10(v(line["thermal_impedance"])), cls.split()[0] + "f")
        plot.label(math.log10(t), math.log10(v(line["thermal_impedance"])), f"{v(line['thermal_impedance']):.3f} K/W", "start", dx=8, dy=10)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("thermal impedance, junction to case", "结到壳的热阻抗"))])
    return fig


def case_row(case: float) -> dict:
    return next(r for r in soa()["against_case"] if abs(v(r["case_temperature"]) - case) < 1e-9)


def fig_soa_derating(case: float = 25.0) -> Figure:
    data, row = soa(case), case_row(case)
    pulse = data["inputs"]
    ok = row["allowed"]
    s = size("small")
    fig = Figure(s * 3.4 + 176.0 + s * 3.6,
                 T("A hot case leaves less room for heating, so every power line moves inwards",
                   "壳温越高，留给温升的余量越小，所有功率界限都向内移"),
                 T(f"The area of the representative MOSFET with a single pulse of {v(pulse['pulse_voltage']):.0f} V and {v(pulse['pulse_current']):.0f} A for "
                   f"{1e3 * v(pulse['pulse_duration']):.0f} ms marked in it; model lines",
                   f"代表性 MOSFET 的安全工作区，其中标出了 {v(pulse['pulse_voltage']):.0f} V、{v(pulse['pulse_current']):.0f} A、持续 "
                   f"{1e3 * v(pulse['pulse_duration']):.0f} ms 的单个脉冲；模型曲线"),
                 T("The safe operating area on logarithmic axes with two of its power lines, the one for continuous operation and the one "
                   "for a pulse of one millisecond, and one marked point for the pulse. With a cool case the point lies inside the "
                   "one-millisecond line; as the case gets hotter, both lines move down and the point comes to lie outside.",
                   "双对数坐标上的安全工作区，画出其中两条功率界限：连续工作的一条和 1 毫秒脉冲的一条，另有一个代表该脉冲的标记点。"
                   "壳温低时，这个点位于 1 毫秒界限之内；壳温升高后，两条界限都向下移动，这个点落到界限之外。"), fixed=True)
    plot = soa_plot(fig, s * 3.4, 176.0)
    soa_lines(plot, data, only=("continuous", "1 ms"))
    plot.marker(math.log10(v(pulse["pulse_voltage"])), math.log10(v(pulse["pulse_current"])), "s2f")
    fig.text(6.0, s * 1.0, T(f"case {case:.0f} \u00b0C: {v(row['allowed_power_for_this_duration']):.0f} W for 1 ms, {v(row['allowed_power_continuous']):.0f} W continuous",
                             f"壳温 {case:.0f} \u00b0C：1 ms 内允许 {v(row['allowed_power_for_this_duration']):.0f} W，连续允许 {v(row['allowed_power_continuous']):.0f} W"), "s")
    fig.text(6.0, s * 2.4, T(f"the pulse of {v(row['power']):.0f} W ends at {v(row['junction_at_the_end']):.0f} \u00b0C: ", f"{v(row['power']):.0f} W 的脉冲结束时结温 {v(row['junction_at_the_end']):.0f} \u00b0C：")
             + (T("inside", "在安全工作区内") if ok else T("outside", "超出安全工作区")), "s secf")
    fig.cursor = s * 1.4
    fig.legend([("line", "s1", T("continuous", "连续")), ("line", "s3", T("pulse of 1 ms", "1 ms 脉冲")), ("dot", "s2f", T("the pulse", "该脉冲"))])
    return fig


def soa_derating_step(case: float) -> dict:
    row = case_row(case)
    allowed, continuous, end = v(row["allowed_power_for_this_duration"]), v(row["allowed_power_continuous"]), v(row["junction_at_the_end"])
    ok = row["allowed"]
    return {
        "number": case,
        "value": both(lambda: f"{case:.0f} \u00b0C"),
        "alt": both(lambda: T(f"Case at {case:.0f} degrees Celsius: {allowed:.0f} W are allowed for one millisecond and {continuous:.0f} W continuously. "
                              f"The pulse of {v(row['power']):.0f} W would end at a junction temperature of {end:.0f} degrees, "
                              + ("inside the area." if ok else "outside the area."),
                              f"壳温 {case:.0f} 摄氏度：1 毫秒内允许 {allowed:.0f} W，连续允许 {continuous:.0f} W。{v(row['power']):.0f} W 的脉冲结束时结温为 {end:.0f} \u00b0C，"
                              + ("在安全工作区内。" if ok else "超出安全工作区。"))),
        "readouts": [
            {"label": both(lambda: T("Allowed for 1 ms", "1 ms 内允许")), "value": both(lambda: f"{allowed:.0f} W")},
            {"label": both(lambda: T("Allowed continuously", "连续允许")), "value": both(lambda: f"{continuous:.0f} W")},
            {"label": both(lambda: T("Junction at the end of the pulse", "脉冲结束时的结温")), "value": both(lambda: f"{end:.0f} \u00b0C")},
        ],
    }


def fig_soa_edges() -> Figure:
    data = soa()
    on, off = data["edges"]["turn_on"], data["edges"]["turn_off"]
    fig = Figure(246, T("A hard-switched edge crosses far outside the continuous area, for some tens of nanoseconds",
                        "硬开关的一次换流会远远越出连续工作区，但只持续几十纳秒"),
                 T("Paths of voltage and current during turn-on and turn-off of the inverter leg, from the circuit model, over the area",
                   "逆变器桥臂开通和关断过程中电压与电流走过的路径（电路模型），叠画在安全工作区上"),
                 T(f"The safe operating area with two paths drawn over it. Both join the on-state at the left, a few volts and about 20 A, to the "
                   f"off-state at the right, 800 V and almost no current. The path of the turn-on bulges upwards and reaches "
                   f"{v(on['peak_current']):.1f} A at 800 V; the path of the turn-off stays lower. Both pass well outside the line of continuous "
                   "power and inside the rated voltage and the largest pulse current.",
                   f"安全工作区上叠画了两条路径。两条路径都连接左边的导通状态（几伏、约 20 A）和右边的关断状态（800 V、电流几乎为零）。"
                   f"开通路径向上鼓起，在 800 V 下达到 {v(on['peak_current']):.1f} A；关断路径位置较低。两者都远在连续功率界限之外，"
                   "但都在额定电压和最大脉冲电流之内。"))
    plot = soa_plot(fig, 10, 190)
    soa_lines(plot, data, only=("continuous",))
    lim = data["limits"]
    top_x = math.log10(v(lim["largest_pulse_current"]) * v(lim["on_resistance_at_the_limit"]))
    plot.curve([(top_x, math.log10(v(lim["largest_pulse_current"]))), (math.log10(v(lim["rated_voltage"])), math.log10(v(lim["largest_pulse_current"]))),
                (math.log10(v(lim["rated_voltage"])), SOA_Y[0])], "sec dash")
    for edge, cls in ((on, "s2 thick"), (off, "s3 thick")):
        plot.curve([(math.log10(max(v(p["voltage"]), 1.0)), math.log10(max(v(p["current"]), 0.1))) for p in edge["path"]], cls)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("limits, continuous", "界限（连续）")),
                ("dash", "sec", T("rated voltage and largest pulse current", "额定电压和最大脉冲电流")),
                ("line", "s2", T(f"turn-on: up to {v(on['peak_power']) / 1e3:.1f} kW, {1e9 * v(on['duration']):.0f} ns", f"开通：最高 {v(on['peak_power']) / 1e3:.1f} kW，{1e9 * v(on['duration']):.0f} ns")),
                ("line", "s3", T(f"turn-off: up to {v(off['peak_power']) / 1e3:.1f} kW", f"关断：最高 {v(off['peak_power']) / 1e3:.1f} kW"))])
    return fig


def fig_soa_heating() -> Figure:
    data = soa()
    pulse, limit = data["pulse"], v(data["limits"]["junction_limit"])
    length = 1e3 * v(data["inputs"]["pulse_duration"])
    fig = Figure(214, T("During the pulse the junction heats quickly at first; the limit is its temperature at the end",
                        "脉冲期间结温起初上升很快；要看的是脉冲结束时的结温"),
                 T(f"Junction temperature during and after a pulse of {v(pulse['power']):.0f} W for {length:.0f} ms, case at {v(data['inputs']['case_temperature']):.0f} \u00b0C",
                   f"{v(pulse['power']):.0f} W、{length:.0f} ms 的脉冲期间及之后的结温，壳温 {v(data['inputs']['case_temperature']):.0f} \u00b0C"),
                 T(f"The junction temperature against time. It starts at the case temperature, rises steeply and then more slowly during the "
                   f"pulse, and reaches {v(pulse['junction_at_the_end']):.1f} degrees Celsius when the pulse ends after {length:.0f} millisecond. Then it "
                   f"falls again. A dashed line at {limit:.0f} degrees marks the limit of the junction, just above the peak.",
                   f"结温随时间的变化。它从壳温开始，在脉冲期间先陡后缓地上升，{length:.0f} 毫秒后脉冲结束时达到 {v(pulse['junction_at_the_end']):.1f} 摄氏度，"
                   f"然后回落。{limit:.0f} 度处的虚线是结温上限，刚好在峰值之上。"))
    plot = Plot(fig, 40, 10, 380, 150, (0.0, 3.0 * length), (0.0, 195.0))
    plot.grid([50.0, 100.0, 150.0], ["50", "100", unit("150", "\u00b0C")])
    plot.xaxis()
    plot.band(0.0, length, "t2")
    plot.reference(limit)
    plot.label(2.95 * length, limit, T(f"limit {limit:.0f} \u00b0C", f"上限 {limit:.0f} \u00b0C"), "end", dy=-7, cls="s secf")
    plot.curve([(1e3 * v(r["time"]), v(r["junction"])) for r in data["heating"]], "s1 thick")
    plot.marker(length, v(pulse["junction_at_the_end"]), "s2f")
    plot.label(length, v(pulse["junction_at_the_end"]), f"{v(pulse['junction_at_the_end']):.1f} \u00b0C", "start", dx=12, dy=-2)
    plot.xticks([0, 1, 2, 3], ["0", "1", "2", "3 ms"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("junction temperature", "结温")), ("box", "t2", T("the pulse", "脉冲期间"))])
    return fig


FIGURES = {
    "d4-recovery": fig_diode_recovery,
    "d4-switch": fig_diode_switch,
    "d4-energy": fig_diode_energy,
    "d4-snap": fig_diode_snap,
    "d4-forward": fig_diode_forward,
    "s4-cell": fig_structure_cell,
    "s4-field": fig_structure_field,
    "s4-resistance": fig_structure_resistance,
    "s4-capacitance": fig_structure_capacitance,
    "s4-igbt": fig_structure_igbt,
    "s4-tail": fig_structure_tail,
    "a4-area": fig_soa_area,
    "a4-impedance": fig_soa_impedance,
    "a4-derating": fig_soa_derating,
    "a4-edges": fig_soa_edges,
    "a4-heating": fig_soa_heating,
}

INTERACTIVE = {
    "d4-switch": {
        "parameter": {"id": "di-dt", "kind": "range", "label": lambda: T("Rate of rise of the switch current", "开关电流的上升率")},
        "steps": diode_lab.DI_DT_STEPS, "default": 1.0e9, "frame": fig_diode_switch, "describe": diode_switch_step,
    },
    "s4-resistance": {
        "parameter": {"id": "voltage", "kind": "range", "label": lambda: T("Rated blocking voltage", "额定阻断电压")},
        "steps": structure_lab.VOLTAGES, "default": 1200.0, "frame": fig_structure_resistance, "describe": structure_resistance_step,
    },
    "a4-derating": {
        "parameter": {"id": "case", "kind": "range", "label": lambda: T("Case temperature", "壳温")},
        "steps": soa_lab.CASES, "default": 25.0, "frame": fig_soa_derating, "describe": soa_derating_step,
    },
}


def build() -> dict[str, str]:
    return kit.build(OUT, FIGURES, INTERACTIVE)


if __name__ == "__main__":
    kit.main(__doc__, OUT, "scripts/build_semiconductor_figures.py", build())
