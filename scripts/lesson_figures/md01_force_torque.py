"""Figures of the lesson force-torque-and-back-emf (md01-*), drawn from labs/machines-and-drives/md_force_torque.py.

One circuit (the machine between its electrical and its mechanical side), a sketch of one coil in a field, and curves:
the flux linkage of the coil and its slope, the coil against its angle with what a commutator makes of it (md01-angle,
which can be stepped through on the website), torque and power against the current, and the torque of an inductance
that changes with angle. Original drawings: the sketch of the coil is plain geometry, and nothing here is traced or
redrawn from a book, paper, datasheet or website. Every number is computed by the lab.
"""
from __future__ import annotations

import functools
import math

import md_force_torque as lab
from _md_sketches import coil_in_field
from figure_tools import DEGREE, MINUS, Figure, Plot, Schematic, T, both, narrow, num, size, sym, unit, units, v

OUT = "assets/machines-and-drives/machine-fundamentals"
PREFIX = "md01-"
DOT = "\u00b7"


@functools.lru_cache(maxsize=None)
def R() -> dict:
    return lab.analyse()


def line(factor: float = 1.5) -> float:
    return size("text") * factor


def kw(power: float) -> str:
    return num(power / 1e3, 1, "kW")


def angle_ticks(plot: Plot, values: list, last: float) -> None:
    for x in values:
        plot.fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    plot.xticks(values, [f"{x:.0f}{DEGREE}" for x in values])


# ---- figure 1: the key picture
def fig_machine() -> Figure:
    m, i = R()["machine"], R()["inputs"]
    k, current, omega = v(m["constant"]), v(i["current"]), v(i["speed"])
    fig = Figure(230.0, T("One constant does both jobs: it turns current into torque and speed into voltage",
                          "一个常数管两件事：把电流变成转矩，把转速变成电压"),
                 T(f"The DC machine of the course drive between its two sides, at {current:.0f} A and {omega:.1f} rad/s; all values assumed",
                   f"课程传动系统的直流电机及其电、机两侧，电流 {current:.0f} A、角速度 {omega:.1f} rad/s；全部为假设值"),
                 T(f"A circuit: a DC source at the left feeds the armature of a DC machine, drawn as a circle with two brushes; an arrow shows the "
                   f"current that flows into the upper brush and an arrow beside the machine the back-EMF across it. A shaft, drawn as a double "
                   f"line, joins the machine to a block for the load. Two lines of text below give the power on each side: {v(m['emf']):.0f} V "
                   f"times {current:.0f} A on the electrical side and {v(m['torque']):.1f} N m times {omega:.1f} rad/s on the mechanical side, "
                   f"both {kw(v(m['electrical_power']))}.",
                   f"一幅电路图：左侧的直流电源给直流电机的电枢供电，电机画成带两个电刷的圆；一个箭头表示流入上电刷的电流，电机旁的箭头表示它两端的反电动势。"
                   f"画成双线的转轴把电机与代表负载的方框连在一起。下方两行文字给出两侧的功率：电气侧 {v(m['emf']):.0f} V 乘以 {current:.0f} A，"
                   f"机械侧 {v(m['torque']):.1f} N m 乘以 {omega:.1f} rad/s，都是 {kw(v(m['electrical_power']))}。"))
    sch = Schematic(fig, y=20)
    source = sch.part("source_dc", (2, 5), label=sym("v"), side="left")
    machine = sch.part("machine_dc", (11, 5), inside="M")
    sch.wire(source.pin("p"), (2, 1), (11, 1), machine.pin("a"))
    sch.wire(source.pin("n"), (2, 9), (11, 9), machine.pin("b"))
    sch.arrow((5, 0), (8, 0), label=sym("i"), side="above")
    sch.measure(machine.pin("b"), machine.pin("a"), sym("e") + " = " + sym("k") + sym("ω"), side="left", offset=(-3.0, 0.0))
    sch.box(17, 4, 5, 2, [T("load", "负载")])
    sch.shaft(machine, (17, 5), label=sym("T") + " = " + sym("k") + sym("i"))
    sch.draw()
    y = fig.bottom + line(1.7)
    rows = [(T("Electrical side: ", "电气侧：") + sym("e") + sym("i"), f" = {v(m['emf']):.0f} V × {current:.0f} A = {kw(v(m['electrical_power']))}"),
            (T("Mechanical side: ", "机械侧：") + sym("T") + sym("ω"), f" = {v(m['torque']):.1f} N m × {omega:.1f} rad/s = {kw(v(m['mechanical_power']))}")]
    for head, tail in rows:
        if narrow():                      # two lines on a phone: the name of the side, then its product
            fig.text(6, y, head, "", raw=True)
            y += line(1.4)
            fig.text(14, y, tail.strip(), "", raw=True)
        else:
            fig.text(6, y, head + tail, "", raw=True)
        y += line(1.6)
    fig.note(T(f"The constant {"k"} = {k:.1f} V s/rad = {k:.1f} N m/A. No loss is drawn: these are the powers on the two sides of the air gap.",
               f"常数 {"k"} = {k:.1f} V s/rad = {k:.1f} N m/A。图中不计损耗：这是气隙两侧的功率。"))
    return fig


# ---- figure 2: force on the two sides of a coil
def fig_force() -> Figure:
    angle = v(R()["inputs"]["angle"])
    fig = Figure(190.0 if not narrow() else 420.0,
                 T("Each side of the coil is pushed across the field; the two forces together turn the coil",
                   "线圈的每一边都受到横穿磁场方向的力；两个力合起来使线圈转动"),
                 T(f"One coil seen along the shaft, {angle:.0f}{DEGREE} from the direction of the field; the dot is current towards the viewer, the cross current away",
                   f"沿转轴方向看一个线圈，线圈平面与磁场方向成 {angle:.0f}{DEGREE}；圆点表示电流流向读者，叉号表示电流流离读者"),
                 T(f"A sketch seen along the shaft. Two pole pieces, north at the left and south at the right, make a field that runs from left to "
                   f"right through a round rotor. One coil lies across the rotor, its plane turned {angle:.0f} degrees from the field. Its right side, "
                   f"marked a and drawn thicker, carries current towards the viewer and is pushed upwards; its left side carries current away and is pushed downwards. The two "
                   f"forces turn the rotor anticlockwise. Their lever arm is the radius times the cosine of the angle.",
                   f"沿转轴方向看的示意图。左侧的北极和右侧的南极产生自左向右穿过圆形转子的磁场。一个线圈横跨转子，线圈平面相对磁场方向转过 {angle:.0f}°。"
                   f"线圈右边（标为 a，画得较粗）的电流流向读者，受力向上；左边的电流流离读者，受力向下。两个力使转子逆时针转动，力臂等于半径乘以该角度的余弦。"))
    cx, cy, radius = (118.0, 92.0, 56.0) if not narrow() else (220.0, 122.0, 84.0)
    coil_in_field(fig, cx, cy, radius, angle, forces=True, arm=True, names=True, mark=True)
    column, y = (252.0, 30.0) if not narrow() else (8.0, 262.0)
    rows = [T("Force on one side of " + sym("N") + " turns:", sym("N") + " 匝线圈一边受到的力："), "  " + sym("F") + " = " + sym("N") + sym("B") + sym("i") + sym("l"),
            T("Torque of the coil:", "线圈的转矩："), "  " + sym("T") + " = 2" + sym("F") + sym("r") + " cos " + sym("θ"),
            T("Largest where the plane lies along the field,", "线圈平面顺着磁场方向时最大，"), T("zero where it stands across it.", "与磁场垂直时为零。")]
    for k, row in enumerate(rows):
        fig.text(column, y, row, "" if k in (1, 3) else "s secf" if k < 4 else "s", raw=True)
        y += line(1.45 if k in (0, 2, 4) else 1.9)
    return fig


# ---- figure 3: the flux linkage of the coil and its slope
def fig_linkage() -> Figure:
    c = R()["coil"]
    peak, angle = v(c["peak_constant"]), v(R()["inputs"]["angle"])
    here = c["at_the_angle"]
    fig = Figure(292.0, T("The voltage per unit of speed is the slope of the flux linkage, and it is the torque per ampere",
                          "单位角速度的电压是磁链的斜率，也就是单位电流的转矩"),
                 T("Above: flux linkage of the coil in Wb against its angle. Below: its slope in Wb/rad, which is V s/rad and N m/A",
                   "上：线圈的磁链（Wb）随角度的变化。下：它的斜率（Wb/rad），也就是 V s/rad 和 N m/A"),
                 T(f"Two curves over one turn of the coil. Above, the flux linkage: a sine of {peak:.2f} Wb, zero where the plane of the coil lies "
                   f"along the field and largest a quarter turn later. Below, its slope against the angle: a cosine of {peak:.2f} Wb per radian, "
                   f"largest where the flux linkage is zero. A dot marks {angle:.0f} degrees, where the slope is {v(here['constant']):.2f}.",
                   f"线圈转一圈内的两条曲线。上面是磁链：幅值 {peak:.2f} Wb 的正弦，线圈平面顺着磁场方向时为零，再转四分之一圈时最大。"
                   f"下面是磁链对角度的斜率：幅值 {peak:.2f} Wb/rad 的余弦，磁链为零处最大。圆点标出 {angle:.0f}°，此处斜率为 {v(here['constant']):.2f}。"))
    points = [(a, peak * math.sin(math.radians(a)), peak * math.cos(math.radians(a))) for a in range(0, 361, 5)]
    ticks = [0.0, 90.0, 180.0, 270.0, 360.0]
    top = Plot(fig, 46, 10, 372, 96, (0.0, 360.0), (-4.6, 4.6))
    top.grid([-peak, 0.0, peak], [num(-peak, 2), "0", unit(num(peak, 2), "Wb")])
    for x in ticks:
        fig.line(top.px(x), top.y, top.px(x), top.y + top.h, "grid thin")
    top.curve([(a, s) for a, s, _ in points], "s2 thick")
    top.marker(angle, v(here["flux_linkage"]), "s2f")
    low = Plot(fig, 46, 142 if narrow() else 132, 372, 96, (0.0, 360.0), (-4.6, 4.6))
    low.grid([-peak, 0.0, peak], [num(-peak, 2), "0", num(peak, 2)])
    angle_ticks(low, ticks, 360.0)
    low.curve([(a, c_) for a, _, c_ in points], "s1 thick")
    low.marker(angle, v(here["constant"]), "s1f")
    low.label(angle, v(here["constant"]), f"{angle:.0f}{DEGREE}: {num(v(here['constant']), 2)}", "start", units(8), -units(6))
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s2", T("flux linkage ", "磁链 ") + sym("λ") + " = " + sym("K") + " sin " + sym("θ")),
                ("line", "s1", T("its slope ", "斜率 ") + sym("K") + " cos " + sym("θ"))])
    fig.note(T("The slope is the voltage of the coil per rad/s and its torque per ampere.", "这个斜率就是线圈每 rad/s 的电压，也是每安培的转矩。"))
    return fig


# ---- figure 4 (interactive): the coil against its angle, and what the commutator makes of it
def angle_row(angle: float) -> dict:
    return next(row for row in R()["coil"]["against_angle"] if abs(v(row["angle"]) - angle) < 1e-9)


def torque_text(value: float, sign: bool = False) -> str:
    return num(value + 0.0, 1, "N m", sign=sign and abs(value) >= 0.05)


def volts_text(value: float, sign: bool = False) -> str:
    return num(value + 0.0, 0, "V", sign=sign and abs(value) >= 0.5)


def is_reversed(angle: float) -> bool:
    """Whether the commutator has turned the current of the coil round: in the half turn where the cosine is negative."""
    constant = v(angle_row(angle)["constant"])
    return constant < -1e-9 or (abs(constant) <= 1e-9 and angle > 180.0)


def is_changing(angle: float) -> bool:
    """Whether the coil stands across the field, where the commutator changes over."""
    return abs(v(angle_row(angle)["constant"])) <= 1e-9


def fig_angle(angle: float = lab.DEFAULT_ANGLE) -> Figure:
    c, row = R()["coil"], angle_row(angle)
    peak, k = v(c["peak_constant"]), v(R()["machine"]["constant"])
    current, omega = v(R()["inputs"]["current"]), v(R()["inputs"]["speed"])
    reversed_, changing = is_reversed(angle), is_changing(angle)
    x, y = (196.0, 32.0) if not narrow() else (8.0, 228.0)
    top = 132.0 if not narrow() else y + 4 * line() + size("small") * 2.4
    fig = Figure(top + 112.0 + size("small") * 2.2,
                 T("A coil alone gives a torque that changes sign every half turn; the commutator turns the current round and keeps the sign",
                   "单个线圈的转矩每转半圈变一次号；换向器把电流反过来，使转矩不变号"),
                 T(f"One coil at {current:.0f} A and {omega:.1f} rad/s: its constant in N m/A (which is V s/rad) against the angle, without and with a commutator",
                   f"电流 {current:.0f} A、角速度 {omega:.1f} rad/s 下的一个线圈：线圈的常数（N m/A，也就是 V s/rad）随角度的变化，无换向器与有换向器"),
                 T(f"Drawn with the side marked a at {angle:.0f} degrees. Above, a sketch of the coil between two poles with the forces on its sides "
                   f"and lines of text: the coil alone gives {torque_text(v(row['torque']), True)} and {volts_text(v(row['emf']), True)}, and at the brushes "
                   f"{torque_text(v(row['commutated_torque']))} and {volts_text(v(row['commutated_emf']))}. Below, a plot over one turn: the constant "
                   f"of the coil alone is a cosine of {peak:.2f} N m/A that goes negative for half the turn; with the commutator it is the same "
                   f"curve folded upwards, with a mean of {k:.1f} N m/A drawn as a dashed line. A dot marks the angle.",
                   f"图中标为 a 的一边位于 {angle:.0f}°。上方是两个磁极之间线圈的示意图和两边受到的力，旁边的文字给出：单个线圈为 {torque_text(v(row['torque']), True)} 和 "
                   f"{volts_text(v(row['emf']), True)}，电刷上为 {torque_text(v(row['commutated_torque']))} 和 {volts_text(v(row['commutated_emf']))}。"
                   f"下方是一圈内的曲线：单个线圈的常数是幅值 {peak:.2f} N m/A 的余弦，有半圈为负；有换向器时是同一条曲线向上翻折，"
                   f"平均值 {k:.1f} N m/A 用虚线画出。圆点标出当前角度。"),
                 fixed=True)
    cx, cy, radius = (86.0, 64.0, 36.0) if not narrow() else (220.0, 104.0, 60.0)
    coil_in_field(fig, cx, cy, radius, angle, forces=True, reverse=reversed_, mark=True)
    fig.text(x, y, T("Angle of side a: ", "a 边的角度：") + f"{angle:.0f}{DEGREE}")
    fig.text(x, y + line(), T("Coil alone: ", "单个线圈：") + torque_text(v(row["torque"]), True))
    fig.text(x, y + 2 * line(), T("Its voltage: ", "线圈电压：") + volts_text(v(row["emf"]), True))
    fig.text(x, y + 3 * line(), T("With commutator: ", "经换向器：") + torque_text(v(row["commutated_torque"])) + T(" and ", "，") + volts_text(v(row["commutated_emf"])))
    status = (T("Commutator: changing over now", "换向器：此刻正在换接") if changing else
              T("Current in the coil: ", "线圈中的电流：") + (T("reversed", "已反向") if reversed_ else T("as supplied", "未反向")))
    fig.text(x, y + 4 * line(), status, "s secf")
    plot = Plot(fig, 46, top, 372, 112, (0.0, 360.0), (-4.4, 4.4))
    plot.grid([-peak, 0.0, k, peak], [num(-peak, 2), "0", "" if narrow() else num(k, 1), num(peak, 2)])
    angle_ticks(plot, [0.0, 90.0, 180.0, 270.0, 360.0], 360.0)
    raw = [(a, peak * math.cos(math.radians(a))) for a in range(0, 361, 3)]
    plot.curve(raw, "sec thin dash")
    plot.curve([(a, abs(y_)) for a, y_ in raw], "s1 thick")
    fig.line(plot.x, plot.py(k), plot.x + plot.w, plot.py(k), "s2 dash")
    plot.marker(angle, v(row["constant"]), "secf")
    plot.marker(angle, abs(v(row["constant"])), "s1f")
    fig.cursor = size("small") * 0.9
    fig.legend([("dash", "sec", T("coil alone", "单个线圈")), ("line", "s1", T("with commutator", "经换向器")),
                ("dash", "s2", T(f"mean {k:.1f} N m/A", f"平均值 {k:.1f} N m/A"))])
    return fig


def angle_step(angle: float) -> dict:
    row = angle_row(angle)
    reversed_, changing = is_reversed(angle), is_changing(angle)
    en = ("the commutator is changing over at this instant, and at the brushes it gives" if changing else
          f"at the brushes, where the commutator has {'reversed' if reversed_ else 'not reversed'} the current, it gives")
    zh = "此刻换向器正在换接，电刷上为" if changing else f"换向器{'已' if reversed_ else '没有'}把电流反向，电刷上为"
    return {
        "number": angle,
        "value": both(lambda: f"{angle:.0f}{DEGREE}"),
        "alt": both(lambda: T(
            f"At {angle:.0f} degrees the coil alone gives {torque_text(v(row['torque']), True)} and {volts_text(v(row['emf']), True)}; "
            f"{en} {torque_text(v(row['commutated_torque']))} and {volts_text(v(row['commutated_emf']))}.",
            f"{angle:.0f}° 时单个线圈给出 {torque_text(v(row['torque']), True)} 和 {volts_text(v(row['emf']), True)}；"
            f"{zh} {torque_text(v(row['commutated_torque']))} 和 {volts_text(v(row['commutated_emf']))}。")),
        "readouts": [
            {"label": both(lambda: T("Torque of the coil alone", "单个线圈的转矩")), "value": both(lambda: torque_text(v(row["torque"]), True))},
            {"label": both(lambda: T("Voltage of the coil alone", "单个线圈的电压")), "value": both(lambda: volts_text(v(row["emf"]), True))},
            {"label": both(lambda: T("Torque with the commutator", "有换向器时的转矩")), "value": both(lambda: torque_text(v(row["commutated_torque"])))},
        ],
    }


# ---- figure 5: motor and generator
def fig_power() -> Figure:
    m, i = R()["machine"], R()["inputs"]
    k, current, omega = v(m["constant"]), abs(v(i["current"])), v(i["speed"])
    torque, power = k * current, k * current * omega
    fig = Figure(214.0, T("The sign of the current decides: power to the shaft is a motor, power from the shaft a generator",
                          "电流的正负决定一切：功率送往转轴是电动机，功率来自转轴是发电机"),
                 T(f"Power that crosses the air gap, in kW, against the armature current in A, at {omega:.1f} rad/s in one direction; the torque follows the same line",
                   f"穿过气隙的功率（kW）随电枢电流（A）的变化，转向不变，角速度 {omega:.1f} rad/s；转矩沿同一条直线变化"),
                 T(f"A straight line through the origin: power from the electrical side to the shaft against the armature current, from minus "
                   f"{current:.0f} A to plus {current:.0f} A at a fixed speed. At plus {current:.0f} A the machine is a motor: {num(torque, 1)} N m "
                   f"and {kw(power)} to the shaft. At minus {current:.0f} A the torque is reversed and {kw(power)} comes back from the shaft: a generator.",
                   f"一条过原点的直线：转速不变时，由电气侧送往转轴的功率随电枢电流的变化，电流从 {MINUS}{current:.0f} A 到 +{current:.0f} A。"
                   f"+{current:.0f} A 时电机是电动机：{num(torque, 1)} N m，{kw(power)} 送往转轴。{MINUS}{current:.0f} A 时转矩反向，{kw(power)} 由转轴送回：是发电机。"))
    span = current * 1.25
    plot = Plot(fig, 46, 12, 372, 150, (-span, span), (-power * 1.35 / 1e3, power * 1.35 / 1e3))
    plot.band(0.0, span, "t1")
    plot.band(-span, 0.0, "t2")
    plot.grid([-power / 1e3, 0.0, power / 1e3], [num(-power / 1e3, 1), "0", unit(num(power / 1e3, 1), "kW")])
    for x in (-current, 0.0, current):
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    plot.xticks([-current, 0.0, current], [num(-current, 0), "0", f"{current:.0f} A"])
    plot.curve([(-span, -k * span * omega / 1e3), (span, k * span * omega / 1e3)], "s1 thick")
    plot.marker(current, power / 1e3, "s1f")
    plot.marker(-current, -power / 1e3, "s1f")
    plot.label(current, power / 1e3, num(torque, 1, "N m", sign=True), "end", -units(9), -units(4))
    plot.label(-current, -power / 1e3, num(-torque, 1, "N m"), "start", units(9), size("small") * 1.1)
    plot.label(span, power * 0.5 / 1e3, T("motor", "电动机"), "end", -units(6), 0.0, "s secf")
    plot.label(-span, -power * 0.42 / 1e3, T("generator", "发电机"), "start", units(6), 0.0, "s secf")
    return fig


# ---- figure 6: reluctance torque
def fig_reluctance() -> Figure:
    r = R()["reluctance"]
    low_l, high_l, current, peak = 1e3 * v(r["smallest_inductance"]), 1e3 * v(r["largest_inductance"]), v(r["current"]), v(r["peak_torque"])
    fig = Figure(292.0, T("Where the inductance of a coil depends on the angle, the current alone makes a torque: towards the larger inductance",
                          "线圈电感随角度变化时，单靠电流就能产生转矩：指向电感较大的位置"),
                 T(f"Above: inductance in mH against the angle of the rotor's long axis from the axis of the coil. Below: torque in N m at {current:.0f} A",
                   f"上：电感（mH）随转子长轴与线圈轴线夹角的变化。下：电流 {current:.0f} A 时的转矩（N m）"),
                 T(f"Two curves over half a turn of a rotor that is longer in one direction than in the other. Above, the inductance of the coil: "
                   f"{high_l:.0f} mH when the long axis lies along the coil's axis, {low_l:.0f} mH a quarter turn later, and back. Below, the torque "
                   f"at {current:.0f} A: zero at both of these positions, {num(-peak, 1)} N m at 45 degrees and plus {num(peak, 1)} N m at 135 degrees. "
                   f"It always pushes the rotor towards the position of the larger inductance.",
                   f"转子在一个方向比另一个方向长，图为它转半圈内的两条曲线。上面是线圈的电感：长轴与线圈轴线一致时为 {high_l:.0f} mH，再转四分之一圈为 {low_l:.0f} mH，"
                   f"然后回升。下面是 {current:.0f} A 时的转矩：在这两个位置都为零，45° 时为 {num(-peak, 1)} N m，135° 时为 +{num(peak, 1)} N m。"
                   f"转矩总是把转子推向电感较大的位置。"))
    curve = r["curve"]
    ticks = [0.0, 45.0, 90.0, 135.0, 180.0]
    top = Plot(fig, 46, 10, 372, 96, (0.0, 180.0), (0.0, high_l * 1.25))
    top.grid([0.0, low_l, high_l], ["0", num(low_l, 0), unit(num(high_l, 0), "mH")])
    for x in ticks:
        fig.line(top.px(x), top.y, top.px(x), top.y + top.h, "grid thin")
    top.curve([(v(p["angle"]), 1e3 * v(p["inductance"])) for p in curve], "s2 thick")
    bottom = Plot(fig, 46, 142 if narrow() else 132, 372, 96, (0.0, 180.0), (-peak * 1.5, peak * 1.5))
    bottom.grid([-peak, 0.0, peak], [num(-peak, 1), "0", unit(num(peak, 1), "N m")])
    angle_ticks(bottom, ticks, 180.0)
    bottom.curve([(v(p["angle"]), v(p["torque"])) for p in curve], "s1 thick")
    bottom.marker(45.0, -peak, "s1f")
    bottom.marker(135.0, peak, "s1f")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s2", T("inductance of the coil", "线圈的电感")),
                ("line", "s1", T("torque ", "转矩 ") + sym("T") + " = \u00bd" + sym("i") + "\u00b2 d" + sym("L") + "/d" + sym("θ"))])
    fig.note(T("The two inductances are those of the permanent-magnet machine of the course drive, used here on one coil; assumed values.",
               "两个电感取自课程传动系统的永磁电机，这里用在一个线圈上；均为假设值。"))
    return fig


FIGURES = {
    "md01-machine": fig_machine,
    "md01-force": fig_force,
    "md01-linkage": fig_linkage,
    "md01-angle": fig_angle,
    "md01-power": fig_power,
    "md01-reluctance": fig_reluctance,
}

INTERACTIVE = {
    "md01-angle": {
        "parameter": {"id": "rotor-angle", "kind": "range", "label": lambda: T("Angle of the coil", "线圈的角度")},
        "steps": tuple(float(a) for a in lab.ANGLES), "default": lab.DEFAULT_ANGLE, "frame": fig_angle, "describe": angle_step,
    },
}
