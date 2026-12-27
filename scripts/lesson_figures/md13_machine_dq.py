"""Figures of the lesson space-vectors-and-machine-dq-equations (md13-*), drawn from labs/machines-and-drives/md_machine_dq.py.

Two circuits through the schematic kit (one for each axis: a resistance, an inductance and a voltage that depends on
the speed), a sketch of the axes on a stator seen along the shaft (plain geometry; the stator is the sketch of the
lesson on the rotating field, the rotor with its magnets is drawn here), the phase voltages against time above their
two dq values, the voltage in the dq plane built from its terms against the circle of the inverter (md13-plane, which
can be stepped through on the website), the two parts of the torque against the d-axis current, and the rotor flux of
the induction machine following its current. The dq plane is a plot of two quantities with equal scales, not a phasor
diagram of sinusoids: it holds a circle and, at standstill, terms of zero length, which the phasor kit does not draw.
Original drawings; nothing here is traced or redrawn from a book, paper, datasheet or website. Every number is
computed by the lab.
"""
from __future__ import annotations

import functools
import math

import md_machine_dq as lab
from _md_sketches import arc
from figure_tools import DEGREE, MINUS, OMEGA, Figure, Plot, Schematic, T, both, narrow, num, size, sym, unit, units, v
from md04_rotating_field import at, stator, turning

OUT = "assets/machines-and-drives/drives-and-control"
PREFIX = "md13-"
D_AXIS, Q_AXIS = "s4", "ink"            # the d axis wears the colour of the field (the flux lies on it), the q axis is ink
RESISTIVE, BACK_EMF, COUPLING = "s1", "s2", "s3"

V_D, V_Q, I_D, I_Q = sym("v", "d"), sym("v", "q"), sym("i", "d"), sym("i", "q")
L_D, L_Q, R_S, PSI, W = sym("L", "d"), sym("L", "q"), sym("R"), sym("ψ"), sym("ω")
THETA = sym("θ")
D_SPEED_VOLTAGE = W + L_Q + I_Q                       # the size of the cross-coupling in the d circuit
Q_SPEED_VOLTAGE = W + "(" + L_D + I_D + " + " + PSI + ")"
R_IQ, W_PSI, COUPLING_TERM = R_S + I_Q, W + PSI, MINUS + W + L_Q + I_Q


@functools.lru_cache(maxsize=None)
def R() -> dict:
    return lab.analyse()


def line(factor: float = 1.5) -> float:
    return size("text") * factor


def volts(value: float, digits: int = 0) -> str:
    return num(value + 0.0, digits, "V")


def amps(value: float, digits: int = 0, sign: bool = False) -> str:
    return num(value + 0.0, digits, "A", sign=sign)


def nm(value: float, digits: int = 1) -> str:
    return num(value + 0.0, digits, "N m")


def rpm(value: float) -> str:
    return num(value, 0, "rpm")


def pct(share: float, digits: int = 1) -> str:
    return num(100.0 * share, digits, "%")


def deg(value: float) -> str:
    return f"{value:.0f}{DEGREE}"


def lines_below(fig: Figure, rows: list[str], gap: float = 1.7) -> None:
    """Lines of text under a drawing, each short enough for the narrow edition."""
    y = fig.bottom + line(gap)
    for row in rows:
        fig.text(6, y, row, "", raw=True)
        y += line(1.5)


def machine_line() -> str:
    m = R()["machine"]
    return T(f"The permanent-magnet machine of the course drive at {nm(v(m['rated_torque']), 0)} and {rpm(v(m['rated_speed']))}",
             f"课程传动系统的永磁同步电机，{nm(v(m['rated_torque']), 0)}、{rpm(v(m['rated_speed']))}")


# ---- figure 1: the key picture
def fig_circuits() -> Figure:
    m, r = R()["machine"], R()["rated"]
    ohms, l_d, l_q = num(v(m["resistance"]), 2, OMEGA), num(1e3 * v(m["l_d"]), 0, "mH"), num(1e3 * v(m["l_q"]), 0, "mH")
    psi = num(v(m["flux_linkage"]), 2, "Wb")
    coupling, back = volts(abs(v(r["d_coupling"]))), volts(v(r["q_back_emf"]))
    fig = Figure(380.0, T("Seen from the rotor, the machine is two circuits with steady voltages and currents, tied together by the speed",
                          "从转子上看，电机是两个电压、电流都恒定的回路，由转速把它们联系在一起"),
                 T(f"{machine_line()}: the circuit of the d axis above, that of the q axis below; peak values, all assumed",
                   f"{machine_line()}：上为 d 轴回路，下为 q 轴回路；数值为峰值，全部为假设值"),
                 T(f"Two circuits, one above the other. Above, the d axis: from two terminals with the voltage v d across them, a resistor R and an "
                   f"inductor L d in series lead to a controlled voltage source that closes the circuit. Its voltage is omega times L q times i q, "
                   f"{coupling} at the rated point, and its plus sign is at the bottom: it acts with the current. Below, the q axis: a resistor R "
                   f"and an inductor L q in series lead to a controlled voltage source with its plus sign at the top; its voltage is omega times "
                   f"the sum of L d times i d and the flux linkage of the magnets, which is the back-EMF of {back} at the rated point. Lines of "
                   f"text give R as {ohms}, L d as {l_d}, L q as {l_q} and the flux linkage as {psi}.",
                   f"上下两个电路。上面是 d 轴：两个端子之间的电压为 v d，其后串联电阻 R 和电感 L d，再接一只把回路闭合的受控电压源。"
                   f"它的电压是 ω 乘 L q 乘 i q，额定点为 {coupling}，正号在下端：它与电流同向。下面是 q 轴：电阻 R 和电感 L q 串联后接一只正号在上端的受控电压源，"
                   f"其电压是 ω 乘以 L d i d 与永磁体磁链之和，额定点就是 {back} 的反电动势。几行文字给出 R 为 {ohms}，L d 为 {l_d}，L q 为 {l_q}，磁链为 {psi}。"))
    sch = Schematic(fig, y=30.0)
    for top, v_name, i_name, coil, source, orient in ((2, V_D, I_D, L_D, D_SPEED_VOLTAGE, "down"), (13, V_Q, I_Q, L_Q, Q_SPEED_VOLTAGE, "up")):
        res = sch.part("resistor", (8, top), "left", label=R_S)
        ind = sch.part("inductor", (14, top), "left", label=coil)
        src = sch.part("source_controlled_v", (20, top + 3), orient, label=source, side="right", accent=True)
        upper, lower = (src.pin("n"), src.pin("p")) if orient == "down" else (src.pin("p"), src.pin("n"))
        sch.terminal((2, top), side="left")
        sch.terminal((2, top + 6), side="left")
        sch.wire((2, top), res.pin("a"))
        sch.wire(res.pin("b"), ind.pin("a"))
        sch.wire(ind.pin("b"), (20, top), upper)
        sch.wire(lower, (20, top + 6), (2, top + 6))
        sch.arrow((3, top - 1), (5.5, top - 1), label=i_name, side="above")
        sch.measure((2, top + 6), (2, top), v_name, side="left", offset=(-1.5, 0.0))
    sch.draw()
    lines_below(fig, [
        R_S + f" = {ohms}, " + L_D + f" = {l_d}, " + L_Q + f" = {l_q}, " + PSI + f" = {psi}",
        T("At the rated point: ", "额定点：") + D_SPEED_VOLTAGE + f" = {coupling}, " + W + PSI + f" = {back}",
    ])
    fig.note(T("Motor convention. The plus sign of the source of the d axis is at the bottom: there the speed voltage acts with the current.",
               "电动机惯例。d 轴回路中电源的正号在下端：这里的速度电压与电流同向。"))
    return fig


# ---- figure 2: the axes
def sector(fig: Figure, cx: float, cy: float, inner: float, outer: float, start: float, end: float, cls: str) -> None:
    """A piece of a ring between two angles: a magnet on the rotor."""
    steps = 16
    angles = [start + (end - start) * k / steps for k in range(steps + 1)]
    fig.polygon([at(cx, cy, outer, a) for a in angles] + [at(cx, cy, inner, a) for a in reversed(angles)], cls)


def fig_axes() -> Figure:
    d = R()
    now, m = d["instant"], d["machine"]
    theta = v(now["rotor_angle"])
    peak = v(d["rated"]["current_peak"])
    three = tuple(v(now[key]) / peak for key in ("i_a", "i_b", "i_c"))
    currents = ",  ".join(f"{name} {amps(v(now[key]), 1, sign=True)}" for name, key in (("a", "i_a"), ("b", "i_b"), ("c", "i_c")))
    fig = Figure(226.0 if not narrow() else 660.0,
                 T("The windings stand still; the d and q axes sit on the rotor and turn with its magnets",
                   "绕组静止不动；d、q 轴固定在转子上，随永磁体一起旋转"),
                 T(f"Stator and rotor seen along the shaft at the rotor angle {deg(theta)}, at the rated point; a dot is current towards the viewer at this instant, a cross current away",
                   f"沿转轴方向看定子和转子，转子角 {deg(theta)}，额定点；圆点表示此刻电流流向读者，叉号表示流离读者"),
                 T(f"A sketch seen along the shaft: a ring for the stator with its three windings, whose axes a, b and c are dashed lines from "
                   f"the centre, a third of a turn apart. The axis alpha lies on a, the axis beta a quarter turn ahead of it. Inside, the rotor "
                   f"carries two highlighted magnets, a north pole and a south pole. A violet arrow from the centre through the north pole is the "
                   f"d axis; an arc marks the rotor angle of {deg(theta)} between the axis a and the d axis. A dark arrow a quarter turn ahead of "
                   f"the d axis is the q axis. A curved arrow shows that the rotor turns anticlockwise. At this instant the phase currents are "
                   f"{currents}: the sides of the windings that carry current towards the viewer lie together, so that the field of the stator "
                   f"currents points along the q axis, at {deg(v(now['current_vector_angle']))}.",
                   f"沿转轴方向看的示意图：定子画成圆环，上面有三个绕组，它们的轴线 a、b、c 是从圆心出发的虚线，彼此相隔三分之一周。α 轴与 a 重合，"
                   f"β 轴超前它四分之一周。里面的转子上有两块突出显示的永磁体，一个 N 极，一个 S 极。从圆心穿过 N 极的紫色箭头是 d 轴；"
                   f"一段圆弧标出 a 轴与 d 轴之间 {deg(theta)} 的转子角。超前 d 轴四分之一周的深色箭头是 q 轴。弯箭头表示转子逆时针旋转。"
                   f"此刻三相电流为 {currents}：电流流向读者的各边聚在一起，定子电流的磁场因此指向 q 轴，即 {deg(v(now['current_vector_angle']))}。"))
    cx, cy, radius = (116.0, 114.0, 74.0) if not narrow() else (220.0, 166.0, 118.0)
    stator(fig, cx, cy, radius, three, None, names=False)
    for angle, cls in ((theta, "accent f"), (theta + 180.0, "accent f")):
        sector(fig, cx, cy, radius * 0.44, radius * 0.6, angle - 52.0, angle + 52.0, cls)
    for angle, name in ((theta - 30.0, "N"), (theta + 150.0, "S")):
        x, y = at(cx, cy, radius * 0.52, angle)
        fig.text(x, y + size("small") * 0.35, name, "s", "middle")
    x, y = at(cx, cy, radius * 1.1, 90.0)
    fig.line(cx, cy, x, y, "sec thin dash")
    gap = size("small") * 0.75
    for angle, name, anchor in ((0.0, "a, α", "start"), (120.0, "b", "middle"), (240.0, "c", "middle"), (90.0, "β", "middle")):
        x, y = at(cx, cy, radius * 1.1 + (units(4) if anchor == "start" else gap), angle)
        fig.text(x, y + size("small") * 0.35, name, "s", anchor)
    arc(fig, cx, cy, radius * 0.24, 0.0, theta, "ink thin")
    x, y = at(cx, cy, radius * 0.33, theta / 2.0)
    fig.text(x, y + size("small") * 0.35, THETA, "s", "middle", raw=True)
    # Each arrow ends inside the rotor and carries its name just beyond its tip, on its own line: clear of the
    # conductors, which lie on the stator ring, and of the names of the poles.
    tip = radius * 0.64 - size("small") * 1.45
    for angle, name, colour in ((theta, "d", D_AXIS), (theta + 90.0, "q", Q_AXIS)):
        x, y = at(cx, cy, tip, angle)
        fig.arrow(cx, cy, x, y, f"{colour} thick", f"{colour}f")
        x, y = at(cx, cy, tip + size("small") * 0.7, angle)
        fig.text(x, y + size("small") * 0.35, name, "s", "middle")
    turning(fig, cx, cy, radius * 1.22, 150.0, 216.0, "ink", "inkf")
    x, y = (244.0, 40.0) if not narrow() else (8.0, 346.0)
    rows = [(T("a, b, c: the axes of the windings", "a、b、c：绕组的轴线"), ""),
            (T("α lies on a, β a quarter turn ahead", "α 与 a 重合，β 超前四分之一周"), "s secf"),
            (T("d: on the flux of the magnets", "d：在永磁体的磁链方向上"), ""),
            (T("q: a quarter turn ahead of d", "q：超前 d 四分之一周"), "s secf"),
            (T(f"Rotor angle, a to d: {deg(theta)} here", f"转子角（a 到 d）：此处为 {deg(theta)}"), ""),
            (T(f"electrical: {m['pole_pairs']} × the mechanical angle", f"电角度：机械角度的 {m['pole_pairs']} 倍"), "s secf"),
            (T("Phase currents at this instant:", "此刻各相电流："), ""),
            (currents, "s secf"),
            (T("Their field points along q", "它们的磁场指向 q 轴"), ""),
            (T(f"at {deg(v(now['current_vector_angle']))}: all the current is {amps(v(d['rated']['i_q']))} on q", f"即 {deg(v(now['current_vector_angle']))}：电流全在 q 轴上，{amps(v(d['rated']['i_q']))}"), "s secf")]
    for k, (text, cls) in enumerate(rows):
        fig.text(x, y, text, cls)
        y += line(1.3 if k % 2 == 0 else 1.9)
    fig.cursor = size("small") * 0.6
    fig.legend([("line", D_AXIS, T("d axis", "d 轴")), ("line", Q_AXIS, T("q axis", "q 轴")), ("box", "accent", T("magnets", "永磁体"))])
    fig.note(T(f"Drawn with one pair of poles; the machine has {m['pole_pairs']}, so every angle here is an electrical angle. The curved arrow shows the way the rotor turns.",
               f"图中按一对极画出；电机有 {m['pole_pairs']} 对极，因此图中的角度都是电角度。弯箭头表示转子的转向。"))
    return fig


# ---- figure 3: three sines become two constants
def fig_waves() -> Figure:
    d = R()
    r, w = d["rated"], d["waves"]
    period_ms = 1e3 * v(w["period"])
    peak = v(w["phase_voltage_peak"])
    tall = 118.0 if narrow() else 92.0
    gap = size("small") * 2.6
    top = size("small") * 1.7 + 4.0
    fig = Figure(top + tall + gap + tall + size("small") * 2.0,
                 T("Three phase voltages that alternate become two voltages that stand still",
                   "三个交变的相电压，变成两个静止不动的电压"),
                 T(f"{machine_line()}, over one period of {num(v(w['frequency']), 0, 'Hz')}. Above: the three phase voltages in V. Below: the same voltages seen from the rotor",
                   f"{machine_line()}，{num(v(w['frequency']), 0, 'Hz')} 的一个周期。上：三个相电压（V）。下：从转子上看同样的电压"),
                 T(f"Two plots against time over one period of {num(period_ms, 0, 'ms')}. Above, the three phase voltages: sines with a peak of "
                   f"{volts(peak, 1)}, a third of a period apart. Below, the same three voltages transformed with the rotor angle: two level "
                   f"lines, the d-axis voltage at {volts(v(r['v_d']))} and the q-axis voltage at {volts(v(r['v_q']))}. A note says that the phase "
                   f"currents, sines with a peak of {amps(v(r['current_peak']))}, become a d-axis current of zero and a q-axis current of "
                   f"{amps(v(r['i_q']))} in the same way.",
                   f"一个周期（{num(period_ms, 0, 'ms')}）内随时间变化的两幅曲线。上图是三个相电压：峰值 {volts(peak, 1)} 的正弦，彼此相差三分之一周期。"
                   f"下图是同样三个电压按转子角变换的结果：两条水平线，d 轴电压为 {volts(v(r['v_d']))}，q 轴电压为 {volts(v(r['v_q']))}。"
                   f"图下的说明指出：相电流是峰值 {amps(v(r['current_peak']))} 的正弦，同样变成 d 轴电流为零、q 轴电流 {amps(v(r['i_q']))}。"))
    upper = Plot(fig, 46, top, 372, tall, (0.0, period_ms), (-500.0, 500.0))
    upper.grid([-400.0, 0.0, 400.0], [num(-400, 0), "0", unit("400", "V")])
    lower = Plot(fig, 46, top + tall + gap, 372, tall, (0.0, period_ms), (-500.0, 500.0))
    lower.grid([-400.0, 0.0, 400.0], [num(-400, 0), "0", unit("400", "V")])
    ticks = [period_ms * k / 5.0 for k in range(6)]
    for plot in (upper, lower):
        for x in ticks:
            fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    lower.xticks(ticks, [num(x, 0) for x in ticks[:-1]] + [num(ticks[-1], 0, "ms")])
    samples = 180
    for phase, colour in enumerate(("s1", "s2", "s3")):
        points = []
        for k in range(samples + 1):
            theta = 2.0 * math.pi * k / samples
            points.append((period_ms * k / samples, lab.phase_values(r, theta)["voltages"][phase]))
        upper.curve(points, f"{colour} thick")
    lower.curve([(0.0, v(r["v_d"])), (period_ms, v(r["v_d"]))], f"{D_AXIS} thick")
    lower.curve([(0.0, v(r["v_q"])), (period_ms, v(r["v_q"]))], f"{Q_AXIS} thick")
    lower.label(period_ms * 0.04, v(r["v_q"]), V_Q + f" = {volts(v(r['v_q']))}", "start", 0.0, -units(6))
    lower.label(period_ms * 0.04, v(r["v_d"]), V_D + f" = {volts(v(r['v_d']))}", "start", 0.0, -units(6))
    fig.text(upper.x, upper.y - units(5), T(f"phase voltages, peak {volts(peak, 1)}", f"相电压，峰值 {volts(peak, 1)}"), "s secf")
    fig.text(lower.x, lower.y - units(5), T("seen from the rotor", "从转子上看"), "s secf")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", "a"), ("line", "s2", "b"), ("line", "s3", "c"), ("line", D_AXIS, V_D), ("line", Q_AXIS, V_Q)])
    fig.note(T(f"The phase currents, sines with a peak of {amps(v(r['current_peak']))}, become two constants in the same way: none on d, {amps(v(r['i_q']))} on q.",
               f"相电流是峰值 {amps(v(r['current_peak']))} 的正弦，同样变成两个常数：d 轴上为零，q 轴上为 {amps(v(r['i_q']))}。"))
    return fig


# ---- figure 4 (interactive): the voltage in the dq plane against the circle of the inverter
def speed_row(speed: float) -> dict:
    return next(row for row in R()["against_speed"] if abs(v(row["speed"]) - speed) < 1e-9)


PLANE = (-500.0, 100.0, -50.0, 500.0)        # V: the corner of the dq plane that is drawn (d from, d to, q from, q to)


def short_arrow(fig: Figure, x1: float, y1: float, x2: float, y2: float, cls: str, fill: str) -> None:
    """An arrow whose head shrinks with it; a term of no length is not drawn."""
    length = math.hypot(x2 - x1, y2 - y1)
    if length < units(1.0):
        return
    fig.arrow(x1, y1, x2, y2, cls, fill, min(units(7.0), 0.7 * length))


def fig_plane(speed: float | None = None) -> Figure:
    speed = lab.speeds()[-1] if speed is None else speed
    row = speed_row(speed)
    limit = v(row["voltage_limit"])
    scale = 0.4 if not narrow() else 0.62            # canvas units for one volt, the same on both axes
    d0, d1, q0, q1 = PLANE
    width, tall = (d1 - d0) * scale, (q1 - q0) * scale
    head = 12.0
    foot = size("small") * 2.2 + (0.0 if not narrow() else 3 * line(1.5) + 4.0)
    v_d, v_q, total, share = volts(v(row["v_d"])), volts(v(row["v_q"])), volts(v(row["voltage_peak"]), 1), pct(v(row["share_of_limit"]))
    hertz = num(v(row["frequency"]), 1, "Hz")
    fig = Figure(head + tall + foot,
                 T("The speed terms grow with the speed and carry the voltage towards the circle of the inverter",
                   "两个速度项随转速增大，把电压推向逆变器的限值圆"),
                 T(f"The permanent-magnet machine of the course drive at {nm(v(row['torque']), 0)} with no d-axis current: the voltage in the dq plane, in V peak, built from its terms; all values assumed",
                   f"课程传动系统的永磁同步电机，{nm(v(row['torque']), 0)}，d 轴电流为零：dq 平面上的电压（V，峰值）由各项依次相加而成；全部为假设值"),
                 T(f"Drawn at {rpm(speed)}, {hertz}. A plane with the d-axis voltage to the right and the q-axis voltage upwards, to one scale. "
                   f"From the origin three arrows follow one another: the resistive drop of {volts(v(row['q_resistive']))} up the q axis, the "
                   f"back-EMF of {volts(v(row['q_back_emf']))} further up, and the cross-coupling of {volts(v(row['d_coupling']))} to the left. "
                   f"A dark arrow from the origin to the end of the chain is the voltage: {v_d} on d and {v_q} on q, {total} in all. A dashed "
                   f"quarter circle of radius {volts(limit, 1)} is the largest voltage the inverter can give; the voltage is {share} of it.",
                   f"图中转速为 {rpm(speed)}，{hertz}。平面上 d 轴电压向右、q 轴电压向上，两轴比例相同。从原点出发，三个箭头首尾相接："
                   f"{volts(v(row['q_resistive']))} 的电阻压降沿 q 轴向上，{volts(v(row['q_back_emf']))} 的反电动势继续向上，"
                   f"{volts(v(row['d_coupling']))} 的交叉耦合项向左。从原点到末端的深色箭头就是电压：d 轴 {v_d}，q 轴 {v_q}，合计 {total}。"
                   f"半径 {volts(limit, 1)} 的虚线四分之一圆是逆变器能给出的最大电压；此时电压为它的 {share}。"),
                 fixed=True)
    plot = Plot(fig, 58.0, head, width, tall, (d0, d1), (q0, q1))
    plot.grid([0.0, 200.0, 400.0], ["0", "200", unit("400", "V")])
    for x in (-400.0, -200.0, 0.0):
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "zero thin" if x == 0.0 else "grid thin")
    plot.xticks([-400.0, -200.0, 0.0], [num(-400, 0), num(-200, 0), "0"])
    fig.text(plot.px(d1) - units(3), plot.py(0.0) + size("small") * 1.0, "d", "s secf", "end")
    fig.text(plot.px(0.0) + units(5), plot.y + size("small") * 0.9, "q", "s secf")
    plot.curve([(limit * math.cos(math.radians(a)), limit * math.sin(math.radians(a))) for a in range(90, 181, 2)], "sec dash")
    fig.text(plot.px(d0) + units(3), plot.y + size("small") * 0.9, T("limit: ", "限值：") + volts(limit, 1), "s secf")
    resistive, back, coupling = v(row["q_resistive"]), v(row["q_back_emf"]), v(row["d_coupling"])
    ox, oy = plot.px(0.0), plot.py(0.0)
    short_arrow(fig, ox, oy, plot.px(v(row["v_d"])), plot.py(v(row["v_q"])), "ink thick", "inkf")
    short_arrow(fig, ox, oy, ox, plot.py(resistive), f"{RESISTIVE} thick", f"{RESISTIVE}f")
    short_arrow(fig, ox, plot.py(resistive), ox, plot.py(resistive + back), f"{BACK_EMF} thick", f"{BACK_EMF}f")
    short_arrow(fig, ox, plot.py(resistive + back), plot.px(coupling), plot.py(resistive + back), f"{COUPLING} thick", f"{COUPLING}f")
    # The size of each term beside its arrow; a term of no length has no arrow and no size.
    fig.text(ox + units(6), oy - units(2), volts(resistive), "s")
    if back > 0.0:
        fig.text(ox + units(6), plot.py(resistive + back) + size("small") * 0.9, volts(back), "s")
    if coupling < 0.0:
        fig.text(ox - units(6), plot.py(resistive + back) - units(6), volts(coupling), "s", "end")
    rows = [T("Speed: ", "转速：") + rpm(speed), T("Frequency: ", "频率：") + hertz, V_D + f" = {v_d}", V_Q + f" = {v_q}",
            T("In all: ", "合计：") + total, T(f"{share} of the limit", f"为限值的 {share}")]
    if not narrow():
        x, y = plot.x + plot.w + 16.0, head + line(1.2)
        for text in rows:
            fig.text(x, y, text, "", raw=True)
            y += line(1.5)
    else:
        y = head + tall + size("small") * 2.2 + line(1.0)
        for k, text in enumerate(rows):
            fig.text(8.0 if k % 2 == 0 else 228.0, y + (k // 2) * line(1.5), text, "", raw=True)
    fig.legend([("line", RESISTIVE, R_IQ), ("line", BACK_EMF, W_PSI), ("line", COUPLING, COUPLING_TERM),
                ("line", "ink", T("voltage", "电压")), ("dash", "sec", T("limit of the inverter", "逆变器的限值"))])
    fig.note(T(f"At every speed the resistive drop is {volts(resistive)}: the torque, and with it the current, is the same.",
               f"各个转速下电阻压降都是 {volts(resistive)}：转矩不变，电流也就不变。"))
    return fig


def plane_step(speed: float) -> dict:
    row = speed_row(speed)
    v_d, v_q, total = volts(v(row["v_d"])), volts(v(row["v_q"])), volts(v(row["voltage_peak"]), 1)
    return {
        "number": speed,
        "value": both(lambda: rpm(speed)),
        "alt": both(lambda: T(
            f"At {rpm(speed)} the resistive drop is {volts(v(row['q_resistive']))}, the back-EMF {volts(v(row['q_back_emf']))} and the "
            f"cross-coupling {volts(v(row['d_coupling']))}. The voltage is {v_d} on the d axis and {v_q} on the q axis, {total} in all, "
            f"which is {pct(v(row['share_of_limit']))} of the {volts(v(row['voltage_limit']), 1)} the inverter can give.",
            f"转速为 {rpm(speed)} 时，电阻压降为 {volts(v(row['q_resistive']))}，反电动势为 {volts(v(row['q_back_emf']))}，交叉耦合项为 "
            f"{volts(v(row['d_coupling']))}。电压在 d 轴上为 {v_d}，在 q 轴上为 {v_q}，合计 {total}，是逆变器所能给出的 "
            f"{volts(v(row['voltage_limit']), 1)} 的 {pct(v(row['share_of_limit']))}。")),
        "readouts": [
            {"label": both(lambda: T("Voltage on the d axis", "d 轴电压")), "value": both(lambda: v_d)},
            {"label": both(lambda: T("Voltage on the q axis", "q 轴电压")), "value": both(lambda: v_q)},
            {"label": both(lambda: T("Voltage in all", "合计电压")), "value": both(lambda: total)},
        ],
    }


# ---- figure 5: the two parts of the torque
def fig_torque() -> Figure:
    t = R()["torque"]
    here, there, rows = t["at_the_rated_point"], t["with_a_negative_d_current"], t["against_d_current"]
    low, high = v(rows[0]["i_d"]), v(rows[-1]["i_d"])
    fig = Figure(232.0, T("The magnets give a torque that depends on the q-axis current alone; a d-axis current against them adds a reluctance torque",
                          "永磁转矩只取决于 q 轴电流；与永磁体方向相反的 d 轴电流再添上一份磁阻转矩"),
                 T(f"The permanent-magnet machine of the course drive at a q-axis current of {amps(v(here['i_q']))} peak: torque in N m against the d-axis current in A peak; all values assumed",
                   f"课程传动系统的永磁同步电机，q 轴电流 {amps(v(here['i_q']))}（峰值）：转矩（N m）随 d 轴电流（A，峰值）的变化；全部为假设值"),
                 T(f"Three lines against the d-axis current from {amps(low)} to {amps(high)}. The torque of the magnets is level at "
                   f"{nm(v(here['magnet_torque']))}. The reluctance torque is a straight line through zero: {nm(v(there['reluctance_torque']))} at "
                   f"{amps(v(there['i_d']))} and the same size with the other sign at the other end. Their sum falls from "
                   f"{nm(v(there['torque']))} at {amps(v(there['i_d']))} through {nm(v(here['torque']))} at zero. Dots mark those two points.",
                   f"随 d 轴电流（从 {amps(low)} 到 {amps(high)}）变化的三条线。永磁转矩是 {nm(v(here['magnet_torque']))} 的水平线。"
                   f"磁阻转矩是过零点的直线：{amps(v(there['i_d']))} 处为 {nm(v(there['reluctance_torque']))}，另一端大小相同、符号相反。"
                   f"两者之和从 {amps(v(there['i_d']))} 处的 {nm(v(there['torque']))} 下降，经过零电流处的 {nm(v(here['torque']))}。圆点标出这两个点。"))
    plot = Plot(fig, 46, 14, 372, 190.0 if narrow() else 156.0, (low, high), (-10.0, 40.0))
    plot.grid([-10.0, 0.0, 10.0, 20.0, 30.0, 40.0], [num(-10, 0), "0", "10", "20", "30", unit("40", "N m")])
    ticks = [low, low / 2.0, 0.0, high / 2.0, high]
    for x in ticks:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "zero thin" if x == 0.0 else "grid thin")
    plot.xticks(ticks, [num(x, 0) for x in ticks[:-1]] + [num(high, 0, "A")])
    xs = [v(row["i_d"]) for row in rows]
    plot.curve(list(zip(xs, (v(row["magnet_torque"]) for row in rows))), f"{RESISTIVE} thick")
    plot.curve(list(zip(xs, (v(row["reluctance_torque"]) for row in rows))), f"{BACK_EMF} thick")
    plot.curve(list(zip(xs, (v(row["torque"]) for row in rows))), "ink thick")
    plot.marker(0.0, v(here["torque"]), "inkf")
    plot.marker(v(there["i_d"]), v(there["torque"]), "inkf")
    plot.marker(v(there["i_d"]), v(there["reluctance_torque"]), f"{BACK_EMF}f")
    plot.label(0.0, v(here["torque"]), nm(v(here["torque"])), "start", units(8), -units(8))
    plot.label(v(there["i_d"]), v(there["torque"]), nm(v(there["torque"])), "start", units(9), -units(5))
    plot.label(v(there["i_d"]), v(there["reluctance_torque"]), nm(v(there["reluctance_torque"])), "start", units(9), -units(7))
    fig.cursor = size("small") * 0.9
    fig.legend([("line", RESISTIVE, T("torque of the magnets", "永磁转矩")), ("line", BACK_EMF, T("reluctance torque", "磁阻转矩")),
                ("line", "ink", T("their sum", "两者之和"))])
    fig.note(T(f"At {amps(v(there['i_d']))} on d and {amps(v(there['i_q']))} on q the machine carries {amps(v(there['current_peak']), 1)} peak.",
               f"d 轴 {amps(v(there['i_d']))}、q 轴 {amps(v(there['i_q']))} 时，电机的电流峰值为 {amps(v(there['current_peak']), 1)}。"))
    return fig


# ---- figure 6: the induction machine: the flux follows the current
def fig_flux() -> Figure:
    im = R()["induction_machine"]
    tau = v(im["rotor_time_constant"])
    first, last = im["flux_after_a_step"][0], im["flux_after_a_step"][-1]
    end = v(im["flux_curve"][-1]["time"])
    sec = lambda value: num(value, 3, "s")
    hz = lambda key, digits: num(v(im[key]), digits, "Hz")
    fig = Figure(226.0, T("In the induction machine no magnet holds the flux: a current builds it, and the flux follows slowly",
                          "感应电机里没有永磁体维持磁链：磁链由电流建立，而且跟得很慢"),
                 T(f"The induction machine of the course drive: its rotor flux linkage after a step of the d-axis current, as a share of the final value, against time in s; all values assumed",
                   f"课程传动系统的感应电机：d 轴电流阶跃之后的转子磁链，以终值为 1，随时间（s）的变化；全部为假设值"),
                 T(f"A plot over {num(end, 2, 's')}. A dashed line steps from zero to 1 at time zero: the d-axis current of the stator. A curve, "
                   f"the rotor flux linkage, rises from zero and bends towards 1: it has reached {pct(v(first['share']))} after "
                   f"{sec(v(first['time']))}, one rotor time constant, and {pct(v(last['share']))} after {sec(v(last['time']))}. Dots mark those "
                   f"two instants. Notes give the rated point in this frame, a d-axis current of {amps(v(im['i_d']), 1)} and a q-axis current of "
                   f"{amps(v(im['i_q']), 1)} peak for a flux linkage of {num(v(im['rotor_flux_linkage']), 3, 'Wb')} and a torque of "
                   f"{nm(v(im['torque_from_dq']))}, and the frequencies: {hz('stator_frequency', 0)} for the frame, of which "
                   f"{hz('rotor_electrical_frequency', 2)} are the rotor and {hz('slip_frequency', 2)} the slip.",
                   f"时间跨度为 {num(end, 2, 's')} 的曲线图。虚线在零时刻从 0 跳到 1：这是定子的 d 轴电流。曲线是转子磁链，从零上升并逐渐贴近 1："
                   f"经过一个转子时间常数 {sec(v(first['time']))} 时达到 {pct(v(first['share']))}，{sec(v(last['time']))} 时达到 {pct(v(last['share']))}。"
                   f"圆点标出这两个时刻。图下的说明给出这个坐标系中的额定点：d 轴电流 {amps(v(im['i_d']), 1)}、q 轴电流 {amps(v(im['i_q']), 1)}（峰值），"
                   f"对应磁链 {num(v(im['rotor_flux_linkage']), 3, 'Wb')}、转矩 {nm(v(im['torque_from_dq']))}；以及各个频率：坐标系 {hz('stator_frequency', 0)}，"
                   f"其中转子 {hz('rotor_electrical_frequency', 2)}，转差 {hz('slip_frequency', 2)}。"))
    plot = Plot(fig, 46, 14, 372, 170.0 if narrow() else 140.0, (-0.1 * tau, end), (0.0, 1.2))
    plot.grid([0.0, 0.5, 1.0], ["0", "0.5", "1"])
    ticks = [k * tau for k in range(6)]
    for x in ticks:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    shown = [0, 1, 3, 5] if narrow() else list(range(6))       # the narrow edition has room for four labels
    plot.xticks([ticks[k] for k in shown], ["0"] + [num(ticks[k], 3) for k in shown[1:-1]] + [num(ticks[-1], 2, "s")])
    plot.curve([(-0.1 * tau, 0.0), (0.0, 0.0), (0.0, 1.0), (end, 1.0)], "sec dash")
    plot.curve([(v(p["time"]), v(p["share"])) for p in im["flux_curve"]], f"{D_AXIS} thick")
    for step, dy in ((first, size("small") * 1.3), (last, size("small") * 1.3)):
        plot.marker(v(step["time"]), v(step["share"]), f"{D_AXIS}f")
        plot.label(v(step["time"]), v(step["share"]), pct(v(step["share"])), "start", units(8), dy)
    fig.cursor = size("small") * 0.9
    fig.legend([("dash", "sec", T("d-axis current of the stator", "定子的 d 轴电流")), ("line", D_AXIS, T("rotor flux linkage", "转子磁链"))])
    fig.note(T(f"Rotor time constant: {sec(tau)}. Rated point in this frame, peak values: {amps(v(im['i_d']), 1)} on d, {amps(v(im['i_q']), 1)} on q, "
               f"{num(v(im['rotor_flux_linkage']), 3, 'Wb')}, {nm(v(im['torque_from_dq']))}.",
               f"转子时间常数：{sec(tau)}。这个坐标系中的额定点（峰值）：d 轴 {amps(v(im['i_d']), 1)}，q 轴 {amps(v(im['i_q']), 1)}，"
               f"{num(v(im['rotor_flux_linkage']), 3, 'Wb')}，{nm(v(im['torque_from_dq']))}。"))
    fig.note(T(f"The frame turns at {hz('stator_frequency', 0)}: {hz('rotor_electrical_frequency', 2)} of the rotor plus {hz('slip_frequency', 2)} of slip.",
               f"坐标系以 {hz('stator_frequency', 0)} 旋转：转子的 {hz('rotor_electrical_frequency', 2)} 加上转差的 {hz('slip_frequency', 2)}。"))
    return fig


FIGURES = {
    "md13-circuits": fig_circuits,
    "md13-axes": fig_axes,
    "md13-waves": fig_waves,
    "md13-plane": fig_plane,
    "md13-torque": fig_torque,
    "md13-flux": fig_flux,
}

INTERACTIVE = {
    "md13-plane": {
        "parameter": {"id": "speed", "kind": "range", "label": lambda: T("Speed", "转速")},
        "steps": lab.speeds(), "default": lab.speeds()[-1], "frame": fig_plane, "describe": plane_step,
    },
}
