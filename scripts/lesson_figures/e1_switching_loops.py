"""Figures of the lesson "Switching loops and PCB layout" (practice lesson E1), drawn from labs/power-electronics/
layout_commutation_loop.py. Every curve is a result of the circuit model of the device lessons and every bar a
calculation on an assumed layout: none is a measurement and none imitates an instrument. The key picture is a
schematic drawn with the schematic kit."""
from __future__ import annotations

import functools

import device_core as dev
import layout_commutation_loop as lab
from figure_tools import MU, OMEGA, Figure, Plot, Schematic, T, both, narrow, size, sym, unit, units, v

OUT = "assets/power-electronics/layout-and-emi"
PREFIX = "e1-"
MM = 14.0  # canvas units per millimetre in the cross-sections


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


def nh(quantity: dict) -> str:
    return f"{1e9 * v(quantity):.1f} nH"


def volts(quantity: dict) -> str:
    return f"{v(quantity):.0f} V"


def mhz(quantity: dict) -> str:
    return f"{v(quantity) / 1e6:.0f} MHz"


# ----------------------------------------------------------------------------- key picture

def fig_loop() -> Figure:
    fig = Figure(250, T("At every edge the load current changes over between the two devices: only the loop through the capacitor beside them sees it",
                        "每次开关，负载电流都在两只器件之间换流：只有经过器件旁电容的那个回路感受到它"),
                 T("One leg with its capacitors and its load; the commutation loop is drawn thick, the stray inductance of the long path dashed",
                   "一个桥臂及其电容和负载；换流回路用粗线画出，长路径的杂散电感用虚线画出"),
                 T("A circuit. At the left a DC-link capacitor between two rails; the upper rail leads through a dashed inductor, the stray "
                   "inductance of the long connection, to a decoupling capacitor and then to a half-bridge leg of two MOSFETs. A thick "
                   "line runs from the decoupling capacitor along the upper rail to the leg and from the leg along the lower rail back "
                   "to the capacitor: the commutation loop. From the node between the two devices the load inductor leads away.",
                   "一幅电路图。左边是接在两条母线之间的直流母线电容；上母线经过一只用虚线画出的电感（长连线的杂散电感）通到去耦电容，"
                   "再通到由两只 MOSFET 组成的半桥桥臂。粗线从去耦电容沿上母线到桥臂，再从桥臂沿下母线回到电容：这就是换流回路。"
                   "负载电感从两只器件之间的节点引出。"))
    sch = Schematic(fig, y=44 if narrow() else 24)
    link = sch.part("capacitor", (0, 5), label=sym("C", "dc"), side="left")
    stray = sch.part("inductor", (5, 0), "left", label=sym("L", "dc"), cls="sec dash")
    dec = sch.part("capacitor", (11, 5), label=sym("C", "dec"), side="left")
    upper, lower, mid = sch.leg(18, 0, labels=(sym("Q", "1"), sym("Q", "2")))
    load = sch.part("inductor", (23, 5), "left", label=sym("L"))
    sch.wire(link.pin("a"), (0, 0), stray.pin("a"), cls="sec dash")
    sch.wire(stray.pin("b"), (11, 0), cls="sec dash")
    sch.wire(link.pin("b"), (0, 10), (11, 10), cls="sec dash")
    sch.wire(dec.pin("a"), (11, 0), upper.pin("d"), cls="s2 thick")
    sch.wire(lower.pin("s"), (11, 10), dec.pin("b"), cls="s2 thick")
    sch.wire(mid, load.pin("a"))
    sch.wire(load.pin("b"), sch.terminal((27, 5), T("load", "负载")))
    sch.draw()
    fig.legend([("line", "s2", T("commutation loop, inductance ", "换流回路，电感 ") + sym("L", "\u03c3")),
                ("dash", "sec", T("long path to the DC-link capacitor, with its stray inductance", "通往直流母线电容的长路径及其杂散电感"))])
    return fig


# ----------------------------------------------------------------------------- what the loop costs

def trace(l_loop: float, t0: float, floor: float, every: int = 1) -> list[tuple[float, float]]:
    """Drain voltage of the turn-off against time in ns, from where it enters the plot at its lower edge."""
    event = lab.turn_off(l_loop)["event"]
    points = []
    for k in range(1, len(event.time)):
        ta, tb, va, vb = 1e9 * event.time[k - 1], 1e9 * event.time[k], event.v_ds[k - 1], event.v_ds[k]
        if tb < t0:
            continue
        if not points:
            if vb < floor:
                continue
            points.append((ta + (tb - ta) * (floor - va) / (vb - va), floor) if va < floor else (ta, va))
        if k % every == 0 or k == len(event.time) - 1:
            points.append((tb, vb))
    return points


def fig_overshoot() -> Figure:
    r = result()
    design, without, run = r["turn_off"], r["decoupling"]["without"], r["running_design"]
    limit, rated, v_dc = v(run["design_limit"]), v(run["blocking_voltage"]), v(run["dc_link_voltage"])
    fig = Figure(250, T("The loop inductance adds to the DC-link voltage at turn-off, and then rings with the capacitance of the device",
                        "关断时回路电感在直流母线电压之上再加一段电压，随后与器件的电容一起振荡"),
                 T("Voltage across the lower device at turn-off, in V, against time after the gate command in ns; circuit model, not a measurement",
                   "关断时下管两端的电压（V）随栅极指令之后时间（ns）的变化；电路模型的结果，不是测量值"),
                 T(f"Two model curves of the drain voltage of a device that turns off {v(run['switched_current']):.1f} A on {v_dc:.0f} V. "
                   f"With a loop of {nh(design['loop_inductance'])} the voltage rises to {volts(design['peak_voltage'])} and settles with a small "
                   f"oscillation. With a loop of {nh(without['loop_inductance'])} it rises to {volts(without['peak_voltage'])} and keeps "
                   f"oscillating around the DC-link voltage. Dashed lines mark the DC-link voltage, the design limit of {limit:.0f} V and the "
                   f"blocking voltage of {rated:.0f} V.",
                   f"器件在 {v_dc:.0f} V 下关断 {v(run['switched_current']):.1f} A 时漏极电压的两条模型曲线。回路电感为 {nh(design['loop_inductance'])} 时，"
                   f"电压升到 {volts(design['peak_voltage'])}，随后小幅振荡并稳定下来；回路电感为 {nh(without['loop_inductance'])} 时，电压升到 "
                   f"{volts(without['peak_voltage'])}，并围绕直流母线电压持续振荡。虚线分别是直流母线电压、{limit:.0f} V 的设计限值和 {rated:.0f} V 的阻断电压。"))
    t0, t1, floor = 40.0, 170.0, 650.0
    plot = Plot(fig, 44, size("small") * 1.3, 380, 190, (t0, t1), (floor, 1250.0))
    plot.grid([700.0, 900.0, 1000.0, 1100.0], ["", "900", "", "1100"], zero=False)
    for value, label in ((v_dc, T(f"DC link {v_dc:.0f} V", f"直流母线 {v_dc:.0f} V")), (limit, T(f"design limit {limit:.0f} V", f"设计限值 {limit:.0f} V")),
                         (rated, T(f"blocking voltage {rated:.0f} V", f"阻断电压 {rated:.0f} V"))):
        plot.reference(value, label)
    for quantity, cls, every in ((without, "s2", 2), (design, "s1", 1)):
        loop = v(quantity["loop_inductance"])
        points = [(t, u) for t, u in trace(loop, t0, floor, every) if t <= t1]
        plot.curve(points, cls + " thick")
        peak = max(points, key=lambda p: p[1])
        plot.marker(peak[0], peak[1], cls + "f")
    plot.xaxis()
    plot.xticks([40, 80, 120, 160], ["40", "80", "120", unit("160", "ns")])
    fig.cursor = size("small") * 1.6
    fig.legend([("line", "s1", T(f"loop of {nh(design['loop_inductance'])}: peak {volts(design['peak_voltage'])}",
                                 f"回路电感 {nh(design['loop_inductance'])}：峰值 {volts(design['peak_voltage'])}")),
                ("line", "s2", T(f"loop of {nh(without['loop_inductance'])}: peak {volts(without['peak_voltage'])}",
                                 f"回路电感 {nh(without['loop_inductance'])}：峰值 {volts(without['peak_voltage'])}"))])
    fig.note(T(f"The model has {v(run['loop_resistance']):.1f} {OMEGA} of loop resistance, assumed, and no other damping: a real oscillation "
               "decays at a rate that has to be measured.",
               f"模型中回路电阻为假设的 {v(run['loop_resistance']):.1f} {OMEGA}，没有其他阻尼：实际振荡衰减的快慢需要测量。"))
    return fig


# ----------------------------------------------------------------------------- inductance from geometry (interactive)

def spacing_row(spacing: float) -> dict:
    return lab.spacing_row(spacing)


def readouts(spacing: float) -> list[tuple[tuple[str, str], str]]:
    row = spacing_row(spacing)
    return [(("Loop inductance", "回路电感"), nh(row["loop_inductance"])),
            (("Peak voltage", "峰值电压"), volts(row["peak_voltage"])),
            (("Ringing frequency", "振荡频率"), mhz(row["ringing_frequency"]))]


def fig_geometry(spacing: float = lab.SPACING) -> Figure:
    r, row = result(), spacing_row(spacing)
    side = r["geometry"]["side_by_side"]
    width, gap = 1e3 * v(r["inputs"]["width"]), 1e3 * v(r["inputs"]["gap"])
    st = size("text")
    mm = f"{1e3 * spacing:.1f} mm"
    lines = 5.9 * st
    height = st * 4.9 + 34.0 + max(MM * 1e3 * max(lab.SPACINGS) + 12.0, lines)
    fig = Figure(height, T("The same two conductors enclose far less field on two layers than side by side",
                           "同样两条导体，上下叠放时包围的磁场远小于并排放置"),
                 T(f"Cross-sections to scale of a forward and a return conductor, each {width:.0f} mm wide and {1e3 * v(r['inputs']['length']):.0f} mm long; "
                   "inductance of the pair calculated for flat sheets",
                   f"去、回两条导体的截面，按比例绘制，每条宽 {width:.0f} mm、长 {1e3 * v(r['inputs']['length']):.0f} mm；按薄片导体计算的这对导体的电感"),
                 T(f"Two cross-sections drawn to scale. Above, two flat conductors side by side on one layer with a gap of {gap:.0f} mm: "
                   f"together they have {nh(side['board_inductance'])}. Below, the same two conductors one above the other on two layers; "
                   f"at a spacing of {mm} they have {nh(row['board_inductance'])}. "
                   f"Beside it the values of the leg with that spacing: loop inductance {nh(row['loop_inductance'])}, peak voltage "
                   f"{volts(row['peak_voltage'])}, ringing frequency {mhz(row['ringing_frequency'])}.",
                   f"两幅按比例绘制的截面。上面是同一层上并排的两条扁平导体，间隙 {gap:.0f} mm，合计 {nh(side['board_inductance'])}。"
                   f"下面是同样两条导体分在两层、上下叠放；间距 {mm} 时为 {nh(row['board_inductance'])}。"
                   f"旁边是该间距下桥臂的数值：回路电感 {nh(row['loop_inductance'])}，峰值电压 {volts(row['peak_voltage'])}，"
                   f"振荡频率 {mhz(row['ringing_frequency'])}。"), fixed=True)
    x0, bar = 14.0, 4.0
    w = MM * width
    # side by side
    y = st
    fig.text(6.0, y, T(f"Side by side, gap {gap:.0f} mm", f"并排，间隙 {gap:.0f} mm"))
    y += 9.0
    fig.fill_rect(x0, y, w, bar, "s1f")
    fig.fill_rect(x0 + w + MM * gap, y, w, bar, "s2f")
    fig.text(x0 + 2 * MM * width + MM * gap + 10.0, y + bar + st * 0.2, nh(side["board_inductance"]), "num")
    centre = y + bar + 7.0
    fig.line(x0 + w / 2, centre, x0 + 1.5 * w + MM * gap, centre, "sec thin")
    for x in (x0 + w / 2, x0 + 1.5 * w + MM * gap):
        fig.line(x, centre - 3.0, x, centre + 3.0, "sec thin")
    fig.text(x0 + w + MM * gap / 2, centre + st * 1.3, T(f"{1e3 * v(side['centre_distance']):.0f} mm between centres",
                                                           f"中心相距 {1e3 * v(side['centre_distance']):.0f} mm"), "s secf", "middle")
    # on two layers
    y = centre + st * 3.3
    fig.text(6.0, y, T(f"On two layers, {mm} apart", f"分在两层，相距 {mm}"))
    y += 9.0
    h = MM * 1e3 * spacing
    fig.rect(x0, y + bar, w, h, "accent f")
    fig.fill_rect(x0, y, w, bar, "s1f")
    fig.fill_rect(x0, y + bar + h, w, bar, "s2f")
    column = x0 + w + (22.0 if narrow() else 60.0)
    texts = [T(f"board {nh(row['board_inductance'])}", f"电路板 {nh(row['board_inductance'])}"),
             T(f"loop {nh(row['loop_inductance'])}", f"回路 {nh(row['loop_inductance'])}"),
             T(f"peak {volts(row['peak_voltage'])}", f"峰值 {volts(row['peak_voltage'])}"),
             T(f"ringing {mhz(row['ringing_frequency'])}", f"振荡 {mhz(row['ringing_frequency'])}")]
    for k, line in enumerate(texts):
        fig.text(column, y + st * (0.8 + 1.45 * k), line, "num")
    fig.see(height - units(6))
    fig.cursor = size("small") * 0.4
    fig.legend([("box", "s1f", T("forward conductor", "去程导体")), ("box", "s2f", T("return conductor", "回程导体")),
                ("box", "accent", T("space between them, which the field fills", "两者之间被磁场充满的空间"))])
    fig.note(T("A calculation on assumed dimensions, not a measurement; copper thickness is not to scale and not modelled.",
               "按假设尺寸所做的计算，不是测量值；铜厚未按比例绘制，也未计入模型。"))
    return fig


def geometry_step(spacing: float) -> dict:
    row = spacing_row(spacing)
    mm = f"{1e3 * spacing:.1f} mm"
    values = readouts(spacing)
    return {
        "number": round(1e3 * spacing, 3),
        "value": both(lambda: mm),
        "alt": both(lambda: T(f"Forward and return conductor on two layers, {mm} apart: the pair has {nh(row['board_inductance'])}, the loop "
                              f"{values[0][1]}, the peak voltage at turn-off is {values[1][1]} and the ringing frequency {values[2][1]}. "
                              f"Side by side the same pair has {nh(result()['geometry']['side_by_side']['board_inductance'])}.",
                              f"去、回导体分在两层，相距 {mm}：这对导体的电感为 {nh(row['board_inductance'])}，回路电感 {values[0][1]}，"
                              f"关断峰值电压 {values[1][1]}，振荡频率 {values[2][1]}。并排放置时同一对导体为 "
                              f"{nh(result()['geometry']['side_by_side']['board_inductance'])}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: value)} for label, value in values],
    }


# ----------------------------------------------------------------------------- the decoupling capacitor

def fig_decoupling() -> Figure:
    r = result()
    budget, without = r["budget"], r["decoupling"]["without"]
    packages, board = 1e9 * v(budget["device_packages"]), 1e9 * v(budget["board"])
    rows = [
        (T(f"DC-link capacitor only: peak {volts(without['peak_voltage'])}", f"只有直流母线电容：峰值 {volts(without['peak_voltage'])}"),
         [(packages, "s1f"), (board, "s2f"), (1e9 * v(without["dc_link_path"]), "s4f")], nh(without["loop_inductance"]), False),
        (T(f"With a capacitor at the devices: peak {volts(r['turn_off']['peak_voltage'])}", f"器件旁加电容：峰值 {volts(r['turn_off']['peak_voltage'])}"),
         [(packages, "s1f"), (board, "s2f"), (1e9 * v(budget["decoupling_capacitor"]), "s3f")], nh(budget["loop"]), True),
    ]
    st, s = size("text"), size("small")
    fig = Figure(st * 5.0 + 80.0, T("A capacitor beside the devices closes the loop before the long path to the DC link",
                                    "器件旁的电容让回路提前闭合，不再绕过通往直流母线的长路径"),
                 T("Inductance of the loop that sees the edge, in nH, by its parts; calculated on an assumed layout",
                   "感受到开关沿的回路的电感（nH），按组成部分列出；按假设的布局计算"),
                 T(f"Two stacked bars. Without a capacitor at the devices the loop holds the two device packages, the board conductors and "
                   f"the DC-link capacitor with its connection, {nh(without['loop_inductance'])} in all, and the model peaks at "
                   f"{volts(without['peak_voltage'])}. With a decoupling capacitor the long path is replaced by the capacitor's own inductance: "
                   f"{nh(budget['loop'])} and a peak of {volts(r['turn_off']['peak_voltage'])}.",
                   f"两条堆叠条形。器件旁没有电容时，回路包含两只器件的封装、电路板导体以及直流母线电容及其连线，合计 {nh(without['loop_inductance'])}，"
                   f"模型峰值为 {volts(without['peak_voltage'])}。加上去耦电容后，长路径被电容自身的电感取代：{nh(budget['loop'])}，峰值 "
                   f"{volts(r['turn_off']['peak_voltage'])}。"))
    x0, scale, bar = 8.0, 3.4, 14.0
    y = 0.0
    for label, parts, total, accent in rows:
        y += st * 1.35
        if accent:
            fig.rect(2.0, y - st * 1.25, 436.0, st * 1.65 + bar + 6.0, "accent f", 4)
        fig.text(x0, y, label)
        y += st * 0.5
        x = x0
        for value, cls in parts:
            fig.fill_rect(x, y, scale * value, bar, cls)
            x += scale * value
        fig.text(x + units(6), y + bar / 2 + st * 0.35, total, "num")
        y += bar + st * 0.9
    base = y - st * 0.3
    fig.line(x0, base, x0 + scale * 100.0, base, "zero thin")
    for tick in (0, 20, 40, 60, 80, 100):
        fig.line(x0 + scale * tick, base, x0 + scale * tick, base + 3.0, "zero thin")
        fig.text(x0 + scale * tick, base + 3.0 + s * 1.0, unit(str(tick), "nH") if tick == 100 else str(tick), "s secf num",
                 "start" if tick == 0 else "middle")
    fig.cursor = s * 0.6
    fig.legend([("box", "s1f", T("two device packages", "两只器件的封装")), ("box", "s2f", T("board conductors", "电路板导体")),
                ("box", "s3f", T("decoupling capacitor", "去耦电容")),
                ("box", "s4f", T("DC-link capacitor and its connection", "直流母线电容及其连线"))])
    fig.note(T("All inductances are assumed or calculated from assumed dimensions; peaks from the circuit model, not measured.",
               "所有电感均为假设值或按假设尺寸计算；峰值来自电路模型，不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- the trade against speed

SPEED_GRID = tuple(1e-9 * n for n in (5, 10, 15, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120))


def fig_speed() -> Figure:
    r = result()
    run, speed = r["running_design"], r["speed"]
    limit, v_dc = v(run["design_limit"]), v(run["dc_link_voltage"])
    short, long = v(r["budget"]["loop"]), v(r["decoupling"]["without"]["loop_inductance"])
    fast_r, sized_r = v(speed["fast"]["external_gate_resistance"]), v(speed["sized"]["external_gate_resistance"])
    fig = Figure(250, T("A short loop leaves room for a fast edge; a long loop forces a slow one",
                        "回路短，开关沿才可以快；回路长，就只能放慢"),
                 T("Peak voltage across the device at turn-off, in V, against loop inductance in nH, for two gate resistances; circuit model",
                   "关断时器件两端的峰值电压（V）随回路电感（nH）的变化，两种栅极电阻；电路模型"),
                 T(f"Two rising curves of the peak voltage against loop inductance from 5 to 120 nH. With {fast_r:.0f} ohms at the gate the peak "
                   f"is {volts(speed['fast']['peak_voltage'])} at {nh(r['budget']['loop'])} and {volts(speed['fast_without_decoupling']['peak_voltage'])} "
                   f"at {nh(r['decoupling']['without']['loop_inductance'])}, above the design limit of {limit:.0f} V. With the sized resistance of "
                   f"{sized_r:.1f} ohms it is {volts(speed['sized']['peak_voltage'])} and {volts(r['decoupling']['without']['peak_voltage'])}, "
                   "both below the limit.",
                   f"峰值电压随回路电感（5 到 120 nH）上升的两条曲线。栅极电阻为 {fast_r:.0f} 欧时，回路电感 {nh(r['budget']['loop'])} 下峰值为 "
                   f"{volts(speed['fast']['peak_voltage'])}，{nh(r['decoupling']['without']['loop_inductance'])} 下为 "
                   f"{volts(speed['fast_without_decoupling']['peak_voltage'])}，超过 {limit:.0f} V 的设计限值。采用选定的 {sized_r:.1f} 欧时，"
                   f"分别为 {volts(speed['sized']['peak_voltage'])} 和 {volts(r['decoupling']['without']['peak_voltage'])}，都低于限值。"))
    plot = Plot(fig, 44, size("small") * 1.3, 380, 190, (0.0, 125.0), (v_dc, 1100.0))
    for value in (short, long):
        plot.band(1e9 * value - 2.0, 1e9 * value + 2.0, "accent")
    plot.grid([800.0, 900.0, 1000.0, 1100.0], ["800", "900", "1000", unit("1100", "V")], zero=False)
    plot.reference(limit, T(f"design limit {limit:.0f} V", f"设计限值 {limit:.0f} V"))
    for r_g, cls in ((fast_r, "s2"), (sized_r, "s1")):
        points = sorted({l: lab.turn_off(l, r_g)["peak"] for l in SPEED_GRID + (short, long)}.items())
        plot.curve([(1e9 * l, p) for l, p in points], cls + " thick")
        for l in (short, long):
            plot.marker(1e9 * l, lab.turn_off(l, r_g)["peak"], cls + "f")
    plot.xaxis()
    plot.xticks([0, 20, 40, 60, 80, 100, 120], ["0", "20", "40", "60", "80", "100", unit("120", "nH")])
    fig.cursor = size("small") * 1.6
    uj = lambda q: f"{1e6 * v(q):.0f} {MU}J"
    fig.legend([("line", "s1", T(f"{sized_r:.1f} {OMEGA}, sized for {v(speed['sized']['voltage_slope_10_90']) / 1e9:.0f} V/ns: "
                                 f"{uj(speed['sized']['turn_off_energy'])} in the channel per turn-off",
                                 f"{sized_r:.1f} {OMEGA}（按 {v(speed['sized']['voltage_slope_10_90']) / 1e9:.0f} V/ns 选定）：每次关断沟道耗能 "
                                 f"{uj(speed['sized']['turn_off_energy'])}")),
                ("line", "s2", T(f"{fast_r:.0f} {OMEGA} at the gate: {uj(speed['fast']['turn_off_energy'])} in the channel per turn-off",
                                 f"栅极电阻 {fast_r:.0f} {OMEGA}：每次关断沟道耗能 {uj(speed['fast']['turn_off_energy'])}")),
                ("box", "accent", T(f"the loop with its decoupling capacitor ({nh(r['budget']['loop'])}) and without it "
                                    f"({nh(r['decoupling']['without']['loop_inductance'])})",
                                    f"有去耦电容的回路（{nh(r['budget']['loop'])}）和没有去耦电容的回路（{nh(r['decoupling']['without']['loop_inductance'])}）"))])
    fig.note(T("Model results for an assumed device and layout, not measurements; turn-off energy at the loop with the decoupling capacitor.",
               "针对假设的器件和布局的模型结果，不是测量值；关断能量取自带去耦电容的回路。"))
    return fig


FIGURES = {
    "e1-loop": fig_loop,
    "e1-overshoot": fig_overshoot,
    "e1-geometry": fig_geometry,
    "e1-decoupling": fig_decoupling,
    "e1-speed": fig_speed,
}

INTERACTIVE = {
    "e1-geometry": {
        "parameter": {"id": "spacing", "kind": "range", "label": lambda: T("Spacing between forward and return conductor", "去、回导体之间的间距")},
        "steps": lab.SPACINGS, "default": lab.SPACING, "frame": fig_geometry, "describe": geometry_step,
    },
}
