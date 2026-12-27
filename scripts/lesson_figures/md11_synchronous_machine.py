"""Figures of the lesson synchronous-machine-field-and-reluctance-torque (md11-*), drawn from labs/machines-and-drives/md_synchronous_machine.py.

A machine seen along the shaft with the field of its rotor, the field of its stator currents and their sum (the key
picture), the pull between two fields in step and out of step, one phase as a circuit through the schematic kit,
three kinds of rotor with their two axes (plain geometry), the two torques and their sum against the load angle
(md11-load-angle, which can be stepped through on the website) and the two-axis diagram of the rated point through
the phasor kit. Original drawings; nothing here is traced or redrawn from a book, paper, datasheet or website. Every
number is computed by the lab.
"""
from __future__ import annotations

import functools
import math

import md_synchronous_machine as lab
from _md_sketches import arc, conductor
from figure_tools import DEGREE, OMEGA, Figure, PhasorDiagram, Plot, Schematic, T, both, narrow, num, size, sym, unit, units, v
from md04_rotating_field import at, turning

OUT = "assets/machines-and-drives/dc-and-ac-machines"
PREFIX = "md11-"
drive = lab.drive
DELTA = sym("δ")
ROTOR_AT = 20.0                # degrees: where the rotor stands in the key picture (a choice of the drawing)
TORQUE_AXIS = (-30.0, 100.0)   # N m: the torque axis, the same in every frame


@functools.lru_cache(maxsize=None)
def R() -> dict:
    return lab.analyse()


def line(factor: float = 1.5) -> float:
    return size("text") * factor


def nm(value: float, digits: int = 1) -> str:
    return num(value + 0.0, digits, "N m")


def ohm(value: float, digits: int = 1) -> str:
    return num(value, digits, OMEGA)


def volt(value: float, digits: int = 0) -> str:
    return num(value, digits, "V")


def amp(value: float, digits: int = 1) -> str:
    return num(value, digits, "A")


def deg(value: float, digits: int = 0) -> str:
    return num(value + 0.0, digits) + DEGREE


def x_d() -> str:
    return sym("X", "d")


def x_q() -> str:
    return sym("X", "q")


def rows_of_text(fig: Figure, x: float, y: float, rows: list[tuple[str, str]], pairs: bool = True) -> float:
    """Lines of text, a heading and what belongs to it in pairs; returns the height below the last line."""
    for k, (text, cls) in enumerate(rows):
        fig.text(x, y, text, cls, raw=True)
        y += line(1.3 if pairs and k % 2 == 0 else 2.0 if pairs else 1.5)
    return y


# ---- the sketches: a machine seen along the shaft, drawn with one pair of poles
def stator_ring(fig: Figure, cx: float, cy: float, radius: float) -> None:
    fig.circle(cx, cy, radius, "ink thin")
    fig.circle(cx, cy, radius * 0.8, "ink thin")


def axes(fig: Figure, cx: float, cy: float, radius: float) -> None:
    """The d axis (along the field of the rotor) and the q axis (a quarter turn ahead), named at their ends."""
    reach = radius * 1.1
    fig.line(cx - reach, cy, cx + reach, cy, "sec thin dash")
    fig.line(cx, cy - reach, cx, cy + reach, "sec thin dash")
    fig.text(cx + reach + units(4), cy + size("small") * 0.35, "d", "s", "start")
    fig.text(cx, cy - reach - units(4), "q", "s", "middle")


def rotor(fig: Figure, cx: float, cy: float, radius: float, kind: str, turned: float = 0.0) -> None:
    """A rotor inside a stator of the given radius; its field points along the d axis, which lies `turned` degrees round.

    kind: "round" (a cylinder with the field winding in slots), "salient" (two poles with a coil round each) or
    "magnets" (a cylinder with two magnets buried across the d axis)."""
    def spot(x: float, y: float) -> tuple[float, float]:
        """A point given along d (x) and along q (y), in units of the stator radius."""
        a = math.radians(turned)
        return cx + radius * (x * math.cos(a) - y * math.sin(a)), cy - radius * (x * math.sin(a) + y * math.cos(a))

    small = max(radius * 0.07, units(6.5))
    if kind == "salient":
        half, back, body, face = 38.0, 0.45, 0.24, 0.74
        edge = face * math.sin(math.radians(half))
        outline = [spot(face * math.cos(math.radians(a)), face * math.sin(math.radians(a))) for a in range(-38, 39, 4)]
        outline += [spot(back, edge), spot(back, body), spot(-back, body), spot(-back, edge)]
        outline += [spot(face * math.cos(math.radians(a)), face * math.sin(math.radians(a))) for a in range(142, 219, 4)]
        outline += [spot(-back, -edge), spot(-back, -body), spot(back, -body), spot(back, -edge)]
        fig.polygon(outline, "neutral f")
        fig.polyline(outline + outline[:1], "ink thin")
        for x in (-0.2, 0.2):
            conductor(fig, *spot(x, body + small / radius + 0.03), small, True, "s2")
            conductor(fig, *spot(x, -body - small / radius - 0.03), small, False, "s2")
        return
    fig.circle(cx, cy, radius * 0.74, "neutral f")
    fig.circle(cx, cy, radius * 0.74, "ink thin")
    if kind == "round":
        for a in (62.0, 90.0, 118.0):
            conductor(fig, *spot(0.58 * math.cos(math.radians(a)), 0.58 * math.sin(math.radians(a))), small, True, "s2")
            conductor(fig, *spot(0.58 * math.cos(math.radians(a)), -0.58 * math.sin(math.radians(a))), small, False, "s2")
    else:
        for x in (-0.4, 0.4):
            corners = [spot(x - 0.06, -0.36), spot(x + 0.06, -0.36), spot(x + 0.06, 0.36), spot(x - 0.06, 0.36)]
            fig.polygon(corners, "t2")
            fig.polyline(corners + corners[:1], "s2 thin")


def field_arrow(fig: Figure, cx: float, cy: float, length: float, angle: float, cls: str) -> None:
    x, y = at(cx, cy, length, angle)
    fig.arrow(cx, cy, x, y, f"{cls} thick", f"{cls}f")


# ---- figure 1: the key picture
def fig_fields() -> Figure:
    d = R()
    rated, inputs = d["rated_point"], d["inputs"]
    speed, frequency = num(v(inputs["speed"]), 0, "rpm"), num(v(inputs["frequency"]), 0, "Hz")
    torque = nm(v(rated["torque"]), 0)
    ahead = v(rated["angle_of_stator_field_ahead_of_rotor"])
    fig = Figure(214.0 if not narrow() else 580.0,
                 T("The rotor has a field of its own and turns in step with the field of the stator currents",
                   "转子有自己的磁场，并与定子电流的磁场同步旋转"),
                 T("The permanent-magnet machine of the course drive at its rated point, seen along the shaft and drawn with one pair of poles; "
                   "the arrows are the flux linkages with a stator winding, to one scale",
                   "课程传动系统的永磁同步电机在额定点，沿转轴方向看，按一对极画出；箭头是各磁场与定子绕组交链的磁链，比例相同"),
                 T(f"A sketch seen along the shaft: a ring for the stator and inside it a round rotor with two magnets buried in it. Three arrows "
                   f"start at the centre. One lies along the axis of the magnets: the field of the rotor, {num(v(rated['flux_linkage_rotor']), 2, 'Wb')}. "
                   f"One stands {ahead:.0f} degrees ahead of it: the field of the stator currents, {num(v(rated['flux_linkage_stator_current']), 2, 'Wb')}. "
                   f"The third is their sum, {num(v(rated['flux_linkage_total']), 2, 'Wb')}, between the two. A curved arrow outside the stator shows "
                   f"that all three turn anticlockwise together. Text beside the sketch says that the stator field turns at {speed} for a supply of "
                   f"{frequency}, that the rotor keeps its angle to it, and that the torque is then steady, {torque} here.",
                   f"沿转轴方向看的示意图：圆环是定子，里面是埋有两块永磁体的圆形转子。三个箭头从圆心出发。一个沿永磁体的轴线，是转子的磁场，"
                   f"{num(v(rated['flux_linkage_rotor']), 2, 'Wb')}。一个超前它 {ahead:.0f}°，是定子电流的磁场，{num(v(rated['flux_linkage_stator_current']), 2, 'Wb')}。"
                   f"第三个是两者之和，{num(v(rated['flux_linkage_total']), 2, 'Wb')}，位于两者之间。定子外侧的弯箭头表示三者一起逆时针旋转。"
                   f"旁边的文字说明：电源频率为 {frequency} 时定子磁场以 {speed} 旋转，转子与它保持固定的夹角，转矩因而恒定，这里是 {torque}。"))
    cx, cy, radius = (112.0, 108.0, 76.0) if not narrow() else (220.0, 182.0, 150.0)
    stator_ring(fig, cx, cy, radius)
    rotor(fig, cx, cy, radius, "magnets", ROTOR_AT)
    scale = radius * 0.66 / v(rated["flux_linkage_total"])
    own, magnets, total = v(rated["flux_linkage_stator_current"]) * scale, v(rated["flux_linkage_rotor"]) * scale, v(rated["flux_linkage_total"]) * scale
    tip_rotor, tip_stator = at(cx, cy, magnets, ROTOR_AT), at(cx, cy, own, ROTOR_AT + ahead)
    tip_total = at(cx, cy, total, ROTOR_AT + v(rated["flux_angle"]))
    fig.line(*tip_rotor, *tip_total, "sec thin dash")
    fig.line(*tip_stator, *tip_total, "sec thin dash")
    field_arrow(fig, cx, cy, total, ROTOR_AT + v(rated["flux_angle"]), "s4")
    field_arrow(fig, cx, cy, own, ROTOR_AT + ahead, "s1")
    field_arrow(fig, cx, cy, magnets, ROTOR_AT, "s2")
    turning(fig, cx, cy, radius * 1.12, ROTOR_AT + 20.0, ROTOR_AT + 110.0)
    x, y = (232.0, 44.0) if not narrow() else (8.0, 384.0)
    rows_of_text(fig, x, y, [
        (T("Stator: three currents make a field", "定子：三相电流产生一个磁场，"), ""),
        (T(f"that turns at {speed} ({frequency})", f"它以 {speed} 旋转（{frequency}）"), "s secf"),
        (T("Rotor: its magnets make a field", "转子：永磁体产生的磁场"), ""),
        (T("that is fixed to it", "固定在转子上"), "s secf"),
        (T("In step: the angle between them", "同步运行：两者的夹角不变，"), ""),
        (T(f"stays, and so does the torque: {torque}", f"转矩也不变：{torque}"), "s secf"),
    ])
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s2", T("field of the rotor", "转子磁场")), ("line", "s1", T("field of the stator currents", "定子电流的磁场")),
                ("line", "s4", T("their sum", "两者之和"))])
    return fig


# ---- figure 2: in step and out of step
def fig_in_step() -> Figure:
    d = R()
    out, rated = d["out_of_step"], d["rated_point"]
    period = 1e3 * v(out["period"])
    frequency = num(v(out["frequency"]), 0, "Hz")
    held = v(rated["angle_of_stator_field_ahead_of_rotor"])
    level = math.sin(math.radians(held))
    fig = Figure(206.0 if not narrow() else 246.0,
                 T("Out of step the pull changes its sign again and again and averages to zero",
                   "失步时，拉力不断改变方向，平均值为零"),
                 T(f"The pull between two fields of fixed size, as a share of its largest value, against time in ms; the stator field turns at {frequency}",
                   f"两个大小不变的磁场之间的拉力（以最大值为 1）随时间（ms）的变化；定子磁场以 {frequency} 旋转"),
                 T(f"A plot over {2 * period:.0f} ms. A level line at {level:.0f}: the rotor turns in step, {held:.0f} degrees behind the stator field, "
                   f"and the pull stays at its largest value. A sine wave between plus 1 and minus 1 with a period of {period:.0f} ms: the rotor stands "
                   f"still, the stator field passes it {v(out['frequency']):.0f} times a second, and the pull is forwards for {period / 2:.1f} ms and "
                   f"backwards for the next {period / 2:.1f} ms. Its mean is zero.",
                   f"{2 * period:.0f} ms 内的曲线。一条位于 {level:.0f} 的水平线：转子同步旋转，落后定子磁场 {held:.0f}°，拉力保持最大值。"
                   f"一条在 +1 与 −1 之间、周期为 {period:.0f} ms 的正弦曲线：转子静止，定子磁场每秒从它旁边转过 {v(out['frequency']):.0f} 次，"
                   f"拉力向前 {period / 2:.1f} ms，接着向后 {period / 2:.1f} ms，平均值为零。"))
    plot = Plot(fig, 46, 14, 372, 150.0 if not narrow() else 180.0, (0.0, 2.0 * period), (-1.25, 1.25))
    plot.grid([-1.0, 0.0, 1.0], [num(-1.0, 0), "0", "1"])
    ticks = [k * period / 2.0 for k in range(5)]
    for t in ticks:
        fig.line(plot.px(t), plot.y, plot.px(t), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, [num(t, 1 if t % 1 else 0) + (" ms" if k == 4 else "") for k, t in enumerate(ticks)])
    plot.curve([(2.0 * period * k / 240.0, math.sin(2.0 * math.pi * 2.0 * k / 240.0)) for k in range(241)], "s2 thick")
    plot.curve([(0.0, level), (2.0 * period, level)], "s1 thick")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("in step", "同步")), ("line", "s2", T("rotor at standstill", "转子静止"))])
    fig.note(T(f"In step the angle between the fields stays, here at {deg(held)}. At standstill it runs through a whole turn every {num(period, 0, 'ms')}, "
               f"and the pull follows its sine.",
               f"同步时两个磁场的夹角保持不变，这里是 {deg(held)}。转子静止时，夹角每 {num(period, 0, 'ms')} 转过一整周，拉力随它的正弦变化。"))
    return fig


# ---- figure 3: one phase as a circuit
def fig_circuit() -> Figure:
    d = R()
    emf, x, frequency = v(d["emf"]["peak"]), d["reactances"], num(v(d["inputs"]["frequency"]), 0, "Hz")
    fig = Figure(330.0 if not narrow() else 420.0,
                 T("The EMF is the rotor's field seen from the stator winding; the reactance is the stator's own field",
                   "电动势是定子绕组感受到的转子磁场；电抗是定子自己的磁场"),
                 T("One phase of the star equivalent of a round-rotor machine, as a motor: peak values, the current counted into the machine",
                   "隐极电机星形等效的一相，按电动机惯例：各量为峰值，电流以流入电机为正"),
                 T(f"A circuit of one loop. At the left the two terminals with the voltage V between them and an arrow for the current I into the "
                   f"machine. Then in series the resistance of the winding, a reactance for the leakage field of the stator, a reactance for the "
                   f"field of the stator across the air gap, and at the right a source, the EMF E. Lines of text below say that E is the angular "
                   f"frequency times the flux linkage of the rotor, {volt(emf)} at {frequency}, that the two reactances together are the one reactance of a "
                   f"round rotor, and that a rotor with two different axes has one such relation per axis: {ohm(v(x['x_d']))} on the d axis and "
                   f"{ohm(v(x['x_q']))} on the q axis of this machine.",
                   f"一个单回路电路。左边是两个端子，端子之间是电压 V，箭头表示流入电机的电流 I。接着依次串联绕组电阻、代表定子漏磁场的电抗、"
                   f"代表定子穿过气隙的磁场的电抗，右边是电源，即电动势 E。下方的文字说明：E 等于角频率乘以转子的磁链，{frequency} 时为 {volt(emf)}；"
                   f"两个电抗之和是隐极转子的那一个电抗；两条轴线不同的转子，每条轴线各有一个这样的关系：这台电机在 d 轴上是 {ohm(v(x['x_d']))}，在 q 轴上是 {ohm(v(x['x_q']))}。"))
    sch = Schematic(fig, y=30.0)
    rs = sch.part("resistor", (8, 2), "left", label=sym("R", "s"))
    xl = sch.part("inductor", (14, 2), "left", label=sym("X", "l"))
    xm = sch.part("inductor", (20, 2), "left", label=sym("X", "m"))
    source = sch.part("source_ac", (26, 5), label=sym("E"), side="right")
    sch.terminal((3, 2))
    sch.terminal((3, 8))
    sch.wire((3, 2), rs.pin("a"))
    sch.wire(rs.pin("b"), xl.pin("a"))
    sch.wire(xl.pin("b"), xm.pin("a"))
    sch.wire(xm.pin("b"), (26, 2), source.pin("p"))
    sch.wire(source.pin("n"), (26, 8), (3, 8))
    sch.arrow((3.5, 1), (5.5, 1), label=sym("I"), side="above")
    sch.measure((3, 8), (3, 2), sym("V"), side="left", offset=(-1.5, 0.0))
    sch.draw()
    y = fig.bottom + line(1.7)
    for row in [
        sym("E") + " = " + sym("ω") + sym("ψ") + f" = {volt(emf)}" + T(f" at {frequency}:", f"（{frequency}）："),
        T("the rotor's field turning past the winding", "转子磁场转过绕组时感应的电压"),
        sym("X", "m") + T(": the stator's field across the air gap", "：定子穿过气隙的磁场"),
        sym("X", "l") + T(": its leakage field, which misses the rotor", "：定子的漏磁场，不经过转子"),
        T("One reactance ", "隐极转子只有一个电抗 ") + sym("X", "m") + " + " + sym("X", "l") + T(" for a round rotor;", "；"),
        T("with two different axes there is one such", "两条轴线不同时，每条轴线各有一个这样的关系："),
        T("relation per axis: ", "") + ohm(v(x["x_d"])) + T(" on d, ", "（d 轴），") + ohm(v(x["x_q"])) + T(" on q", "（q 轴，本课电机）"),
    ]:
        fig.text(6, y, row, "", raw=True)
        y += line(1.4)
    return fig


# ---- figure 4: three rotors and their two axes
def fig_rotors() -> Figure:
    x = R()["reactances"]
    kinds = (
        ("round", T("Round rotor, field winding", "隐极转子，励磁绕组"), T("The air gap is the same all round", "气隙处处相同"), x_d() + " = " + x_q()),
        ("salient", T("Salient poles, field winding", "凸极转子，励磁绕组"), T("A wide gap between the poles", "两极之间气隙很大"), x_d() + " &gt; " + x_q()),
        ("magnets", T("Buried magnets", "内置式永磁体"), T("The magnets lie in the path of d", "永磁体挡在 d 轴磁路上"),
         x_d() + " &lt; " + x_q() + f": {ohm(v(x['x_d']))}, {ohm(v(x['x_q']))}"),
    )
    fig = Figure(250.0 if not narrow() else 1240.0,
                 T("The stator's field finds more iron along one axis of the rotor than along the other",
                   "定子磁场沿转子的一条轴线遇到的铁，比沿另一条轴线多"),
                 T("Three rotors seen along the shaft, drawn with one pair of poles; the d axis lies along the field of the rotor, the q axis a "
                   "quarter turn ahead; dots and crosses are the field winding",
                   "沿转轴方向看的三种转子，按一对极画出；d 轴沿转子磁场，q 轴超前四分之一周；圆点和叉号是励磁绕组"),
                 T(f"Three sketches, each a rotor inside a stator ring with a dashed d axis to the right and a dashed q axis upwards. First a round "
                   f"rotor with its field winding in slots: the air gap is the same all round and the two reactances are equal. Second a rotor "
                   f"with two salient poles and a coil round each: the gap is narrow under the poles and wide between them, so the reactance of "
                   f"the d axis is the larger one. Third a round rotor with two magnets buried across the d axis: the magnets lie in the path of "
                   f"the d axis like an air gap, so the reactance of the d axis is the smaller one, {ohm(v(x['x_d']))} against {ohm(v(x['x_q']))} "
                   f"for the machine of the course drive.",
                   f"三幅示意图，每幅都是定子圆环里的一个转子，向右的虚线是 d 轴，向上的虚线是 q 轴。第一幅是隐极转子，励磁绕组嵌在槽里：气隙处处相同，"
                   f"两个电抗相等。第二幅是有两个凸极的转子，每个极上绕着一个线圈：极下气隙小，两极之间气隙大，所以 d 轴电抗较大。"
                   f"第三幅是圆形转子，两块永磁体横着埋在 d 轴上：永磁体对磁场来说相当于气隙，所以 d 轴电抗较小，"
                   f"课程传动系统的电机是 {ohm(v(x['x_d']))} 对 {ohm(v(x['x_q']))}。"))
    radius = 50.0 if not narrow() else 128.0
    for k, (kind, name, why, relation) in enumerate(kinds):
        cx, cy = (72.0 + k * 146.0, 86.0) if not narrow() else (212.0, 168.0 + k * 410.0)
        stator_ring(fig, cx, cy, radius)
        rotor(fig, cx, cy, radius, kind)
        axes(fig, cx, cy, radius)
        x0 = cx - radius - 14.0 if not narrow() else 8.0
        y = cy + radius * 1.1 + line(1.6)
        for text, cls in ((name, ""), (why, "s secf"), (relation, "")):
            fig.text(x0, y, text, cls, raw=True)
            y += line(1.35)
    return fig


# ---- figure 5 (interactive): the two torques against the load angle
def angle_row(angle: float) -> dict:
    return next(row for row in R()["against_load_angle"] if abs(v(row["load_angle"]) - angle) < 1e-9)


def fig_load_angle(angle: float = lab.DEFAULT_ANGLE) -> Figure:
    d, row = R(), angle_row(angle)
    voltage, omega = v(d["inputs"]["voltage"]), v(d["inputs"]["omega_electrical"])
    peak, allowed = d["peak"], d["within_current_limit"]
    limit = amp(v(d["inputs"]["current_limit_peak"]))
    x, y = (186.0, 30.0) if not narrow() else (8.0, 262.0)
    top = 150.0 if not narrow() else y + 6 * line() + size("small") * 0.6
    beyond = angle > v(peak["load_angle"])
    tall = 128.0 if not narrow() else 200.0
    fig = Figure(top + tall + line(1.0) + size("small") * 2.2,
                 T("The reluctance torque of buried magnets takes away below 90° and adds beyond: the sum peaks past 90°",
                   "内置式永磁体的磁阻转矩在 90° 以下起减小作用，90° 以上起增大作用：合成转矩的峰值出现在 90° 之后"),
                 T(f"Air-gap torque in N m against the load angle in electrical degrees, at {volt(voltage, 1)} peak per phase and "
                   f"{num(v(d['inputs']['frequency']), 0, 'Hz')}, without the resistance of the winding",
                   f"气隙转矩（N m）随功角（电角度）的变化，相电压峰值 {volt(voltage, 1)}，{num(v(d['inputs']['frequency']), 0, 'Hz')}，不计绕组电阻"),
                 T(f"Drawn for a load angle of {deg(angle)}. Above, a sketch of the rotor with its buried magnets: one arrow along the axis of the "
                   f"magnets is the field of the rotor, a second arrow {deg(angle)} ahead of it is the sum of the fields of rotor and stator. Lines "
                   f"of text give the torque of the excitation, {nm(v(row['excitation_torque']))}, the reluctance torque, "
                   f"{nm(v(row['reluctance_torque']))}, their sum, {nm(v(row['torque']))}, and the current this point takes, "
                   f"{amp(v(row['current_peak']))} peak, beside the {limit} the drive allows, and whether a machine on a supply of fixed voltage and "
                   f"frequency could stay at this point: {'no, it lies beyond the peak of the sum' if beyond else 'yes, it lies before the peak of the sum'}. Below, three curves from 0 to 180 degrees: the torque "
                   f"of the excitation, a half sine wave with its peak of {nm(v(d['torque_terms']['excitation_peak']))} at 90 degrees; the reluctance "
                   f"torque, a full sine wave of twice the angle that is negative below 90 degrees and positive beyond; and their sum, which peaks "
                   f"at {nm(v(peak['torque']))} at {deg(v(peak['load_angle']), 1)}. A dashed line and three dots mark the load angle. A shaded band "
                   f"from 0 to {deg(v(allowed['load_angle']), 1)} marks where the current stays within the limit of the drive.",
                   f"图中功角为 {deg(angle)}。上方是埋有永磁体的转子示意图：沿永磁体轴线的箭头是转子磁场，超前它 {deg(angle)} 的第二个箭头是转子磁场与定子磁场之和。"
                   f"几行文字给出励磁转矩 {nm(v(row['excitation_torque']))}、磁阻转矩 {nm(v(row['reluctance_torque']))}、两者之和 {nm(v(row['torque']))}，"
                   f"以及这一点所需的电流峰值 {amp(v(row['current_peak']))}，驱动器允许的是 {limit}；还说明接在电压和频率固定的电源上时电机能否停留在这一点："
                   f"{'不能，它在合成转矩峰值之后' if beyond else '能，它在合成转矩峰值之前'}。下方是 0° 到 180° 的三条曲线：励磁转矩是半个正弦波，"
                   f"峰值 {nm(v(d['torque_terms']['excitation_peak']))} 在 90°；磁阻转矩是二倍角的一个完整正弦波，90° 以下为负，90° 以上为正；"
                   f"两者之和在 {deg(v(peak['load_angle']), 1)} 达到峰值 {nm(v(peak['torque']))}。虚线和三个圆点标出当前功角。"
                   f"0° 到 {deg(v(allowed['load_angle']), 1)} 的浅色带表示电流不超过驱动器限值的范围。"),
                 fixed=True)
    cx, cy, radius = (84.0, 76.0, 60.0) if not narrow() else (220.0, 124.0, 104.0)
    stator_ring(fig, cx, cy, radius)
    rotor(fig, cx, cy, radius, "magnets")
    fig.line(cx, cy, cx + radius * 1.1, cy, "sec thin dash")
    if angle >= 15.0:
        # The arc passes outside the magnets, and the name of the angle stands beyond the long arrow, clear of the magnets and of both arrows.
        arc(fig, cx, cy, radius * 0.6, 0.0, angle)
        ax, ay = at(cx, cy, radius * 0.66, angle + 16.0)
        fig.text(ax, ay + size("small") * 0.35, DELTA, "s", "middle", raw=True)
        field_arrow(fig, cx, cy, radius * 0.74, angle, "s4")
        field_arrow(fig, cx, cy, radius * 0.5, 0.0, "s2")
    else:
        # At no load the two arrows have one direction: they are drawn side by side, the sum above the field of the rotor.
        apart = units(5)
        field_arrow(fig, cx, cy - apart, radius * 0.74, angle, "s4")
        field_arrow(fig, cx, cy + apart, radius * 0.5, 0.0, "s2")
    fig.text(x, y, T("Load angle: ", "功角：") + DELTA + f" = {deg(angle)}", raw=True)
    fig.text(x, y + line(), T("Torque of the excitation: ", "励磁转矩：") + nm(v(row["excitation_torque"])))
    fig.text(x, y + 2 * line(), T("Reluctance torque: ", "磁阻转矩：") + nm(v(row["reluctance_torque"])))
    fig.text(x, y + 3 * line(), T("Sum: ", "合成转矩：") + nm(v(row["torque"])))
    fig.text(x, y + 4 * line(), T("Current: ", "电流：") + amp(v(row["current_peak"])) + T(f" peak (limit {limit})", f"（峰值；限值 {limit}）"), "s secf")
    fig.text(x, y + 5 * line(), T("Not a stable point on a fixed supply" if beyond else "A stable point on a fixed supply",
                                  "接固定电源时不是稳定工作点" if beyond else "接固定电源时是稳定工作点"), "s secf")
    plot = Plot(fig, 46, top + line(1.0), 372, tall, (0.0, 180.0), TORQUE_AXIS)
    plot.band(0.0, v(allowed["load_angle"]), "t1")
    plot.grid([-25.0, 0.0, 25.0, 50.0, 75.0, 100.0], [num(-25.0, 0), "0", "25", "50", "75", unit("100", "N m")])
    ticks = [0.0, 45.0, 90.0, 135.0, 180.0]
    for t in ticks:
        fig.line(plot.px(t), plot.y, plot.px(t), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, [deg(t) for t in ticks])
    points = [k * 1.5 for k in range(121)]
    curves = [[(a, lab.torques(a, voltage, omega)[k]) for a in points] for k in (0, 1)]
    plot.curve(curves[0], "s2")
    plot.curve(curves[1], "s3")
    plot.curve([(a, e + r) for (a, e), (_, r) in zip(*curves)], "s4 thick")
    fig.line(plot.px(angle), plot.y, plot.px(angle), plot.y + plot.h, "sec thin dash")
    plot.marker(angle, v(row["excitation_torque"]), "s2f")
    plot.marker(angle, v(row["reluctance_torque"]), "s3f")
    plot.marker(angle, v(row["torque"]), "s4f")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s2", T("excitation", "励磁转矩")), ("line", "s3", T("reluctance", "磁阻转矩")), ("line", "s4", T("sum", "合成转矩")),
                ("box", "t1", T("current within the limit", "电流不超过限值"))])
    fig.note(T(f"The sum is largest at {deg(v(peak['load_angle']), 1)}: {nm(v(peak['torque']))}. Beyond that angle a machine on a supply of fixed voltage and "
               f"frequency falls out of step. In the sketch the short arrow is the field of the rotor, the long one the sum of the fields of rotor and stator.",
               f"合成转矩在 {deg(v(peak['load_angle']), 1)} 最大：{nm(v(peak['torque']))}。超过这个角度，接在电压和频率固定的电源上的电机就会失步。"
               f"示意图中短箭头是转子磁场，长箭头是转子磁场与定子磁场之和。"))
    return fig


def angle_step(angle: float) -> dict:
    row = angle_row(angle)
    beyond = angle > v(R()["peak"]["load_angle"])
    return {
        "number": angle,
        "value": both(lambda: deg(angle)),
        "alt": both(lambda: T(
            f"At a load angle of {deg(angle)} the torque of the excitation is {nm(v(row['excitation_torque']))} and the reluctance torque "
            f"{nm(v(row['reluctance_torque']))}: {nm(v(row['torque']))} in all. The point takes {amp(v(row['current_peak']))} peak."
            + (" Beyond the peak: not a stable point on a fixed supply." if beyond else ""),
            f"功角为 {deg(angle)} 时，励磁转矩为 {nm(v(row['excitation_torque']))}，磁阻转矩为 {nm(v(row['reluctance_torque']))}，"
            f"合计 {nm(v(row['torque']))}。这一点所需的电流峰值为 {amp(v(row['current_peak']))}。"
            + ("在峰值之后：接固定电源时不是稳定工作点。" if beyond else ""))),
        "readouts": [
            {"label": both(lambda: T("Torque of the excitation", "励磁转矩")), "value": both(lambda: nm(v(row["excitation_torque"])))},
            {"label": both(lambda: T("Reluctance torque", "磁阻转矩")), "value": both(lambda: nm(v(row["reluctance_torque"])))},
            {"label": both(lambda: T("Sum", "合成转矩")), "value": both(lambda: nm(v(row["torque"])))},
        ],
    }


# ---- figure 6: the two-axis diagram of the rated point
def fig_rated() -> Figure:
    rated = R()["rated_point"]
    emf = v(R()["emf"]["peak"])
    current, angle = v(rated["i_q"]), v(rated["load_angle"])
    drop_r, drop_x = v(rated["resistance_drop"]), v(rated["reactance_drop"])
    factor = num(v(rated["power_factor"]), 3)
    fig = Figure(214.0 if not narrow() else 430.0,
                 T("At the rated point the voltage leads the EMF by the load angle, and the current lags the voltage by the same angle",
                   "在额定点，电压超前电动势一个功角，电流滞后电压同样的角度"),
                 T("The voltages of one phase in the plane of the two axes, as peak values: the d axis to the right, the q axis upwards; "
                   "the current lies along the q axis",
                   "一相的各电压画在两轴平面上，均为峰值：d 轴向右，q 轴向上；电流沿 q 轴"),
                 T(f"A phasor diagram. An arrow up the q axis is the EMF with the small drop in the resistance, {volt(emf)} and {volt(drop_r)}. On "
                   f"its tip stands the drop in the reactance of the q axis, {volt(drop_x)}, pointing to the left, against the d axis, at right "
                   f"angles to the current. An arrow from the origin to the end of that chain is the terminal voltage, {volt(v(rated['voltage']), 1)}. "
                   f"The angle between the EMF and the terminal voltage is the load angle, {deg(angle, 1)}. Text beside the diagram gives these "
                   f"values, the current of {amp(current)} peak along the q axis, and the power factor, {factor} lagging.",
                   f"相量图。沿 q 轴向上的箭头是电动势加上很小的电阻压降，分别为 {volt(emf)} 和 {volt(drop_r)}。它的末端接着 q 轴电抗上的压降 {volt(drop_x)}，"
                   f"指向左方，与 d 轴反向，与电流垂直。从原点指向这条折线终点的箭头是端电压 {volt(v(rated['voltage']), 1)}。"
                   f"电动势与端电压之间的夹角就是功角 {deg(angle, 1)}。图旁的文字给出这些数值、沿 q 轴的电流峰值 {amp(current)}，以及功率因数 {factor}（滞后）。"))
    box = (16.0, 8.0, 236.0, 196.0) if not narrow() else (16.0, 8.0, 408.0, 250.0)
    diagram = PhasorDiagram(fig, *box)
    e = diagram.phasor(1j * (emf + drop_r), sym("E") + " + " + sym("R", "s") + sym("I"), "voltage", cls="s2")
    diagram.phasor(-drop_x, "j" + x_q() + sym("I"), "voltage", cls="s1", on=e)
    total = diagram.phasor(complex(v(rated["v_d"]), v(rated["v_q"])), sym("V"), "voltage", cls="s4")
    diagram.axis(T("d axis", "d 轴"))
    diagram.angle(e, total, DELTA)
    diagram.draw()
    x, y = (268.0, 40.0) if not narrow() else (8.0, 280.0)
    rows_of_text(fig, x, y, [
        (sym("I") + f" = {amp(current)}" + T(", along the q axis", "，沿 q 轴"), ""),
        (sym("E") + f" = {volt(emf)}, " + sym("R", "s") + sym("I") + f" = {volt(drop_r)}", ""),
        (x_q() + sym("I") + f" = {volt(drop_x)}", ""),
        (sym("V") + f" = {volt(v(rated['voltage']), 1)}, " + DELTA + f" = {deg(angle, 1)}", ""),
        (T("Power factor: ", "功率因数：") + factor + T(" lagging", "（滞后）"), ""),
    ], pairs=False)
    fig.cursor = size("small") * 0.9
    fig.note(T(f"The drop of {volt(drop_r)} in the resistance lies along the EMF and is too short to draw apart from it.",
               f"电阻上 {volt(drop_r)} 的压降与电动势同方向，太短，无法单独画出。"))
    return fig


FIGURES = {
    "md11-fields": fig_fields,
    "md11-in-step": fig_in_step,
    "md11-circuit": fig_circuit,
    "md11-rotors": fig_rotors,
    "md11-load-angle": fig_load_angle,
    "md11-rated": fig_rated,
}

INTERACTIVE = {
    "md11-load-angle": {
        "parameter": {"id": "load-angle", "kind": "range", "label": lambda: T("Load angle", "功角")},
        "steps": tuple(lab.STEPS), "default": lab.DEFAULT_ANGLE, "frame": fig_load_angle, "describe": angle_step,
    },
}
