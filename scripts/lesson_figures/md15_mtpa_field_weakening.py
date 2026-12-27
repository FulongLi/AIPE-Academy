"""Figures of the lesson mtpa-and-field-weakening (md15-*), drawn from labs/machines-and-drives/md_mtpa_field_weakening.py.

The plane of the two currents of the permanent-magnet machine of the course drive with its current limit and its
voltage limit at several speeds (the key picture), the torque of the limit current against its angle, the lines of
constant torque with the MTPA curve, the voltage a pair of currents needs against the speed, the plane at one speed
with the point of largest torque (md15-speed, which can be stepped through on the website), the largest torque and
power against the speed, and the back-EMF against the DC link. All are plots: the plane has equal scales on both
axes, its curves are polylines computed by the lab. Original drawings; nothing here is traced or redrawn from a book,
paper, datasheet, standard or website. Every number is computed by the lab.
"""
from __future__ import annotations

import functools
import math

import md_mtpa_field_weakening as lab
from figure_tools import DEGREE, MINUS, Figure, Plot, T, both, narrow, num, size, sym, unit, units, v

OUT = "assets/machines-and-drives/drives-and-control"
PREFIX = "md15-"
drive = lab.drive
PLANE = ((-48.0, 24.0), (0.0, 40.0))       # A: the window of the plane of the currents, the same in every figure and frame
ZOOM = ((-30.0, 6.0), (0.0, 28.0))         # A: the window of the figure of the torque lines
KEY_SPEEDS = (3000.0, 4000.0, 5000.0, 8000.0)   # rpm: the voltage limits of the key picture
SPEED_TOP = 10000.0                        # rpm: the right end of the speed axes that reach the largest speed


@functools.lru_cache(maxsize=None)
def R() -> dict:
    return lab.analyse()


def line(factor: float = 1.5) -> float:
    return size("text") * factor


def nm(value: float, digits: int = 1) -> str:
    return num(value + 0.0, digits, "N m")


def amp(value: float, digits: int = 2) -> str:
    return num(value + 0.0, digits, "A")


def rpm(value: float) -> str:
    return num(value, 0, "rpm")


def kw(value: float) -> str:
    return num(value / 1e3, 1, "kW")


def volt(value: float, digits: int = 1) -> str:
    return num(value, digits, "V")


def i_d() -> str:
    return sym("i", "d")


def i_q() -> str:
    return sym("i", "q")


# ---- the plane of the two currents
def clipped(points: list[tuple[float, float]], window) -> list[list[tuple[float, float]]]:
    """The parts of a curve that lie inside a window, cut at its edge."""
    (x0, x1), (y0, y1) = window

    def inside(p) -> bool:
        return x0 <= p[0] <= x1 and y0 <= p[1] <= y1

    def edge(a, b):  # a inside, b outside: the point of the segment on the edge
        low, high = 0.0, 1.0
        for _ in range(40):
            middle = 0.5 * (low + high)
            low, high = (middle, high) if inside((a[0] + middle * (b[0] - a[0]), a[1] + middle * (b[1] - a[1]))) else (low, middle)
        return a[0] + low * (b[0] - a[0]), a[1] + low * (b[1] - a[1])

    runs, run = [], []
    for a, b in zip(points, points[1:]):
        if inside(a) and inside(b):
            run = run or [a]
            run.append(b)
        elif inside(a):
            run = (run or [a]) + [edge(a, b)]
            runs.append(run)
            run = []
        elif inside(b):
            run = [edge(b, a), b]
    if len(run) > 1:
        runs.append(run)
    return runs


def plane(fig: Figure, y: float, window=PLANE, ticks_d=(-40.0, -20.0, 0.0, 20.0), ticks_q=(0.0, 20.0, 40.0), name_left: bool = True) -> Plot:
    """The axes of the plane with equal scales: i_d to the right, i_q upwards, both in A.

    The d axis is named at its left end where the current circle ends at its right end."""
    xr, yr = window
    x0 = 58.0 if narrow() else 40.0
    w = 428.0 - x0
    plot = Plot(fig, x0, y, w, w * (yr[1] - yr[0]) / (xr[1] - xr[0]), xr, yr)
    plot.grid(list(ticks_q), [num(t, 0) for t in ticks_q[:-1]] + [unit(num(ticks_q[-1], 0), "A")])
    for x in ticks_d:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "zero thin" if x == 0.0 else "grid thin")
    plot.xticks(list(ticks_d), [num(t, 0) for t in ticks_d[:-1]] + [num(ticks_d[-1], 0, "A")])
    plot.label(0.0, yr[1], i_q(), "start", units(5), size("small") * 1.0)
    if name_left:
        plot.label(xr[0], 0.0, i_d(), "start", units(2), -size("small") * 0.5)
    else:
        plot.label(xr[1], 0.0, i_d(), "end", -units(3), -size("small") * 0.5)
    return plot


def draw(plot: Plot, points, cls: str, window=PLANE) -> None:
    for run in clipped(list(points), window):
        plot.curve(run, cls)


def circle_points(radius: float, steps: int = 60) -> list[tuple[float, float]]:
    return [(radius * math.cos(math.pi * k / steps), radius * math.sin(math.pi * k / steps) + 0.0) for k in range(steps + 1)]


def mtpa_curve(steps: int = 24) -> list[tuple[float, float]]:
    limit = lab.limit_current()
    return [(0.0, 0.0)] + [drive.pm_mtpa(limit * k / steps) for k in range(1, steps + 1)]


def torque_line(torque: float, window, steps: int = 40) -> list[tuple[float, float]]:
    """i_q of a torque for i_d across the window."""
    (x0, x1), _ = window
    factor = 1.5 * drive.PM_POLE_PAIRS
    return [(x, torque / (factor * (drive.PM_FLUX + (drive.PM_LD - drive.PM_LQ) * x)))
            for x in (x0 + (x1 - x0) * k / steps for k in range(steps + 1))]


# ---- figure 1: the key picture
def fig_plane() -> Figure:
    d = R()
    p = d["plane"]
    limit, centre = v(p["current_limit_radius"]), v(p["centre_i_d"])
    speeds = ", ".join(num(s, 0) for s in KEY_SPEEDS[:-1])
    fig = Figure(300.0, T("The current limit is a circle; the voltage limit closes in as the speed rises",
                          "电流极限是一个圆；转速升高，电压极限向内收缩"),
                 T("Plane of the two currents of the permanent-magnet machine of the course drive: d-axis current to the right, q-axis current upwards, "
                   "peak values in A; all values assumed",
                   "课程传动系统永磁同步电机的电流平面：d 轴电流向右，q 轴电流向上，峰值，单位 A；全部为假设值"),
                 T(f"A plane with the d-axis current on the horizontal axis and the q-axis current on the vertical axis; only the upper half is drawn. A half "
                   f"circle of radius {amp(limit)} round the origin is the current limit. Four curves like half ellipses are the voltage limit at {speeds} and "
                   f"{rpm(KEY_SPEEDS[-1])}; each lies inside the one before. They all close round one point on the negative d axis, at {amp(centre, 1)}, which "
                   f"is marked by a dot and lies outside the circle. The curve of {rpm(KEY_SPEEDS[0])} runs outside most of the circle; that of "
                   f"{rpm(KEY_SPEEDS[-1])} leaves only a small part of the circle inside it.",
                   f"横轴为 d 轴电流、纵轴为 q 轴电流的平面，只画出上半部分。以原点为圆心、半径 {amp(limit)} 的半圆是电流极限。四条半椭圆形的曲线是 "
                   f"{speeds} 和 {rpm(KEY_SPEEDS[-1])} 时的电压极限，一条套在一条里面。它们都围绕负 d 轴上的同一点 {amp(centre, 1)}，该点用圆点标出，"
                   f"位于圆外。{rpm(KEY_SPEEDS[0])} 的曲线在圆的大部分之外；{rpm(KEY_SPEEDS[-1])} 的曲线只把圆的一小部分留在里面。"))
    plot = plane(fig, 12.0)
    for speed in KEY_SPEEDS:
        curve = lab.voltage_limit_curve(speed)
        draw(plot, curve, "s2 thick")
        top = max(curve, key=lambda point: point[1])
        plot.label(PLANE[0][0], top[1], rpm(speed), "start", units(4), size("small") * 1.3)
    draw(plot, circle_points(limit), "s1 thick")
    plot.marker(centre, 0.0, "s2f")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("current limit, ", "电流极限 ") + amp(limit)), ("line", "s2", T("voltage limit at a speed", "某一转速下的电压极限"))])
    fig.note(T(f"The voltage limits close round {amp(centre, 1)} on the d axis (dot), outside the circle.",
               f"各条电压极限都围绕 d 轴上的 {amp(centre, 1)}（圆点），该点在圆外。"))
    return fig


# ---- figure 2: the torque of the limit current against its angle
def fig_angle() -> Figure:
    d = R()
    m = d["mtpa"]["at_limit"]
    limit, best, angle = v(m["current"]), v(m["torque"]), v(m["angle"])
    deg = lambda value, digits=1: num(value, digits) + DEGREE
    fig = Figure(232.0, T("Turned a little ahead of the q axis, the same current gives more torque",
                          "同样大小的电流，略微超前于 q 轴时转矩更大"),
                 T(f"Torque in N m of a current of {amp(limit)} peak against its angle ahead of the q axis: the magnet part, the reluctance part and their sum",
                   f"峰值 {amp(limit)} 的电流产生的转矩（N m）随其超前 q 轴的角度的变化：永磁转矩、磁阻转矩及两者之和"),
                 T(f"Three curves against the angle of the current from 0 to 90 degrees. The magnet torque starts at {nm(v(m['torque_q_axis_alone']))} and "
                   f"falls as the cosine of the angle. The reluctance torque starts at zero, rises to a low hump at 45 degrees and returns to zero. Their sum "
                   f"rises from {nm(v(m['torque_q_axis_alone']))} to a flat peak of {nm(best)} at {deg(angle)}, marked by a dot, and then falls to zero at 90 "
                   f"degrees.",
                   f"三条随电流角（0 到 90 度）变化的曲线。永磁转矩从 {nm(v(m['torque_q_axis_alone']))} 开始，按角度的余弦下降。磁阻转矩从零开始，在 45 度处"
                   f"升到一个低矮的峰，再回到零。两者之和从 {nm(v(m['torque_q_axis_alone']))} 升到 {deg(angle)} 处平缓的峰值 {nm(best)}（用圆点标出），"
                   f"随后在 90 度处降到零。"))
    plot = Plot(fig, 46, 12, 372, 185.0 if narrow() else 150.0, (0.0, 90.0), (0.0, 40.0))
    plot.grid([0.0, 10.0, 20.0, 30.0, 40.0], ["0", "10", "20", "30", unit("40", "N m")])
    ticks = [0.0, 30.0, 60.0, 90.0]
    for x in ticks:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, [num(t, 0) + DEGREE for t in ticks])
    angles = [90.0 * k / 90 for k in range(91)]
    parts = [lab.torque_parts(*lab.on_circle(math.radians(a), limit)) for a in angles]
    plot.curve([(a, part[0]) for a, part in zip(angles, parts)], "s2")
    plot.curve([(a, part[1]) for a, part in zip(angles, parts)], "s3")
    plot.curve([(a, part[0] + part[1]) for a, part in zip(angles, parts)], "s1 thick")
    fig.line(plot.px(angle), plot.py(best), plot.px(angle), plot.py(0.0), "sec dash")
    plot.marker(angle, best, "s1f")
    plot.label(angle, best, f"{nm(best)}, {deg(angle)}", "start", units(7), -size("small") * 0.7)
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("torque", "总转矩")), ("line", "s2", T("magnet torque", "永磁转矩")), ("line", "s3", T("reluctance torque", "磁阻转矩"))])
    fig.note(T(f"On the q axis (0{DEGREE}): {nm(v(m['torque_q_axis_alone']))}. At {deg(angle)}: {nm(v(m['magnet_torque']))} + {nm(v(m['reluctance_torque']))}.",
               f"在 q 轴上（0{DEGREE}）：{nm(v(m['torque_q_axis_alone']))}。在 {deg(angle)}：{nm(v(m['magnet_torque']))} + {nm(v(m['reluctance_torque']))}。"))
    return fig


# ---- figure 3: lines of constant torque and the MTPA curve
def fig_torque_lines() -> Figure:
    d = R()
    top, at = d["mtpa"]["at_limit"], d["mtpa"]["at_torque"]
    limit = v(top["current"])
    fig = Figure(330.0, T("On the MTPA curve a line of constant torque comes closest to the origin",
                          "在 MTPA 曲线上，恒转矩曲线离原点最近"),
                 T("Plane of the two currents, peak values in A: the current limit, two lines of constant torque and the curve of most torque per ampere (MTPA)",
                   "电流平面，峰值，单位 A：电流极限、两条恒转矩曲线和最大转矩电流比（MTPA）曲线"),
                 T(f"The upper half of the current plane, enlarged. A half circle of radius {amp(limit)} is the current limit. Two lines of constant torque run "
                   f"from the upper right down to the left: one for {nm(v(at['torque']), 0)} and one for {nm(v(top['torque']))}, which touches the circle in one "
                   f"point. A curve starts at the origin, leaves the q axis to the left as it rises and ends in that point: the MTPA curve. Dots mark where it "
                   f"crosses the line of {nm(v(at['torque']), 0)}, at a current of {amp(v(at['current']))}, and the two points on the q axis that the lines pass "
                   f"through: {amp(v(at['current_q_axis_alone']))} for {nm(v(at['torque']), 0)} and the limit of {amp(limit)}, which gives only "
                   f"{nm(v(top['torque_q_axis_alone']))}.",
                   f"电流平面的上半部分，放大显示。半径 {amp(limit)} 的半圆是电流极限。两条恒转矩曲线从右上向左下延伸：一条对应 {nm(v(at['torque']), 0)}，"
                   f"另一条对应 {nm(v(top['torque']))}，后者与圆只相切于一点。一条曲线从原点出发，上升时向左偏离 q 轴，终止于该切点：这就是 MTPA 曲线。"
                   f"圆点标出它与 {nm(v(at['torque']), 0)} 曲线的交点（电流为 {amp(v(at['current']))}），以及 q 轴上的两个点：{nm(v(at['torque']), 0)} 对应的 "
                   f"{amp(v(at['current_q_axis_alone']))}，和只能给出 {nm(v(top['torque_q_axis_alone']))} 的极限电流 {amp(limit)}。"))
    plot = plane(fig, 12.0, ZOOM, (-30.0, -20.0, -10.0, 0.0), (0.0, 10.0, 20.0), name_left=False)
    draw(plot, circle_points(limit), "s1 thick", ZOOM)
    for torque, text, dy in ((v(at["torque"]), nm(v(at["torque"]), 0), size("small") * 1.3), (v(top["torque"]), nm(v(top["torque"])), -size("small") * 1.0)):
        points = torque_line(torque, ZOOM)
        draw(plot, points, "s3", ZOOM)
        plot.label(points[0][0], points[0][1], text, "start", units(3), dy)
    draw(plot, mtpa_curve(), "s4 thick", ZOOM)
    plot.marker(0.0, v(at["current_q_axis_alone"]), "inkf")
    plot.marker(0.0, limit, "inkf")
    plot.marker(v(at["i_d"]), v(at["i_q"]), "s4f")
    plot.marker(v(top["i_d"]), v(top["i_q"]), "s4f")
    plot.label(-2.0, 9.0, "MTPA", "end", -units(4), 0.0)
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("current limit", "电流极限")), ("line", "s3", T("constant torque", "恒转矩")), ("line", "s4", "MTPA")])
    fig.note(T(f"{nm(v(at['torque']), 0)}: {amp(v(at['current_q_axis_alone']))} on the q axis, {amp(v(at['current']))} on the MTPA curve.",
               f"{nm(v(at['torque']), 0)}：在 q 轴上需要 {amp(v(at['current_q_axis_alone']))}，在 MTPA 曲线上需要 {amp(v(at['current']))}。"))
    fig.note(T(f"At {amp(limit)}: {nm(v(top['torque_q_axis_alone']))} on the q axis, {nm(v(top['torque']))} on the MTPA curve.",
               f"{amp(limit)} 时：在 q 轴上为 {nm(v(top['torque_q_axis_alone']))}，在 MTPA 曲线上为 {nm(v(top['torque']))}。"))
    return fig


# ---- figure 4: the voltage a pair of currents needs, against the speed
def fig_base_speed() -> Figure:
    d = R()
    top, at, base, limit_v = d["mtpa"]["at_limit"], d["mtpa"]["at_torque"], d["base_speed"], v(d["inputs"]["voltage_limit"])
    pairs = [((0.0, v(at["current_q_axis_alone"])), v(base["at_torque_q_axis_alone"]), "s1"),
             ((v(top["i_d"]), v(top["i_q"])), v(base["at_current_limit_mtpa"]), "s4")]
    idle = v(base["with_no_current"])
    fig = Figure(232.0, T("The voltage a pair of currents needs rises with the speed until the inverter has no more",
                          "一对电流所需的电压随转速上升，直到逆变器再也给不出"),
                 T("Peak phase voltage in V against the speed in rpm for three pairs of currents; dashed: the voltage limit of the inverter",
                   "三对电流所需的相电压峰值（V）随转速（rpm）的变化；虚线：逆变器的电压极限"),
                 T(f"Three nearly straight lines of voltage against speed from 0 to 5000 rpm, and a dashed level line at the voltage limit of {volt(limit_v)}. The "
                   f"steepest line is {amp(v(at['current_q_axis_alone']))} on the q axis, the rated torque; it reaches the limit at "
                   f"{rpm(v(base['at_torque_q_axis_alone']))}. The line of the MTPA pair of the current limit reaches it at {rpm(v(base['at_current_limit_mtpa']))}. "
                   f"The flattest line is the machine without current, its back-EMF alone; it reaches the limit at {rpm(idle)}. Dots mark the three crossings.",
                   f"三条近似直线的电压—转速曲线，转速从 0 到 5000 rpm，另有一条水平虚线表示电压极限 {volt(limit_v)}。最陡的一条是 q 轴上的 "
                   f"{amp(v(at['current_q_axis_alone']))}，即额定转矩，它在 {rpm(v(base['at_torque_q_axis_alone']))} 达到极限。电流极限下 MTPA 电流组合的那条线在 "
                   f"{rpm(v(base['at_current_limit_mtpa']))} 达到极限。最平的一条是电机不通电流时的反电动势，它在 {rpm(idle)} 达到极限。圆点标出三个交点。"))
    plot = Plot(fig, 46, 12, 372, 185.0 if narrow() else 150.0, (0.0, 5000.0), (0.0, 800.0))
    plot.grid([0.0, 200.0, 400.0, 600.0, 800.0], ["0", "200", "400", "600", unit("800", "V")])
    ticks = [0.0, 1000.0, 2000.0, 3000.0, 4000.0, 5000.0]
    for x in ticks:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, ["0", "1000", "2000", "3000", "4000", "" if narrow() else "5000 rpm"])
    plot.reference(limit_v, volt(limit_v))
    speeds = [5000.0 * k / 50 for k in range(51)]

    def needed(pair, speed: float) -> float:
        return drive.pm_voltage(pair[0], pair[1], drive.pm_omega(speed))

    plot.curve([(s, needed((0.0, 0.0), s)) for s in speeds], "sec")
    for pair, _, cls in pairs:
        plot.curve([(s, needed(pair, s)) for s in speeds], cls + " thick")
    plot.marker(idle, limit_v, "secf")
    for _, speed, cls in pairs:
        plot.marker(speed, limit_v, cls + "f")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", amp(v(at["current_q_axis_alone"])) + T(" on the q axis", "，在 q 轴上")),
                ("line", "s4", T("MTPA pair of ", "MTPA 电流组合，") + amp(v(top["current"]))),
                ("line", "sec", T("no current", "无电流"))])
    fig.note(T(f"The limit is reached at {rpm(v(base['at_torque_q_axis_alone']))}, at {rpm(v(base['at_current_limit_mtpa']))} and at {rpm(idle)}.",
               f"达到电压极限的转速依次为 {rpm(v(base['at_torque_q_axis_alone']))}、{rpm(v(base['at_current_limit_mtpa']))} 和 {rpm(idle)}。"))
    return fig


# ---- figure 5 (interactive): the plane at one speed
def speed_row(speed: float) -> dict:
    return next(row for row in R()["against_speed"] if abs(v(row["speed"]) - speed) < 1e-9)


def currents(row: dict) -> str:
    return f"{amp(v(row['i_d']))}, {amp(v(row['i_q']))}"


def fig_speed(speed: float = lab.DEFAULT_SPEED) -> Figure:
    d, row = R(), speed_row(speed)
    limit, centre = v(d["plane"]["current_limit_radius"]), v(d["plane"]["centre_i_d"])
    weak = row["field_weakening"]
    head = 4 * line() if narrow() else 2 * line()
    y0 = 8.0 + head + size("small") * 1.2
    width = 428.0 - (58.0 if narrow() else 40.0)
    tall = width * (PLANE[1][1] - PLANE[1][0]) / (PLANE[0][1] - PLANE[0][0])
    fig = Figure(y0 + tall + size("small") * 2.0,
                 T("As the speed rises, the voltage limit closes in and cuts into the current limit",
                   "转速升高，电压极限向内收缩，切入电流极限圆"),
                 T("Plane of the two currents at one speed, peak values in A: the current limit, the voltage limit of that speed and the pair with the largest torque",
                   "某一转速下的电流平面，峰值，单位 A：电流极限、该转速下的电压极限和转矩最大的电流组合"),
                 T(f"Drawn for {rpm(speed)}. Lines of text give the largest torque, {nm(v(row['torque']))}, the power, {kw(v(row['power']))}, and the two currents, "
                   f"{currents(row)}. In the plane a half circle of radius {amp(limit)} is the current limit and a curve round {amp(centre, 1)} on the d axis is the "
                   f"voltage limit of this speed. A dashed curve from the origin to the circle is the MTPA curve. A dot on the circle marks the pair with the "
                   f"largest torque: " + ("it lies where the voltage limit crosses the circle, to the left of the end of the MTPA curve."
                                          if weak else "it is the end of the MTPA curve, and the voltage limit passes outside it."),
                   f"图中转速为 {rpm(speed)}。几行文字给出可达最大转矩 {nm(v(row['torque']))}、功率 {kw(v(row['power']))} 和两个电流 {currents(row)}。"
                   f"平面中半径 {amp(limit)} 的半圆是电流极限，围绕 d 轴上 {amp(centre, 1)} 的曲线是该转速下的电压极限。从原点到圆的虚线是 MTPA 曲线。"
                   f"圆上的圆点标出转矩最大的电流组合：" + ("它位于电压极限与圆的交点，在 MTPA 曲线终点的左侧。" if weak else "它就是 MTPA 曲线的终点，电压极限从它外侧经过。")),
                 fixed=True)
    rows = [T("Speed: ", "转速：") + rpm(speed), T("Largest torque: ", "可达最大转矩：") + nm(v(row["torque"])),
            T("Power: ", "功率：") + kw(v(row["power"])), T("Currents (d, q): ", "电流（d、q）：") + currents(row)]
    for k, text in enumerate(rows):
        if narrow():
            fig.text(8, 8.0 + (k + 0.8) * line(), text)
        else:
            fig.text(40 if k % 2 == 0 else 236, 8.0 + (k // 2 + 0.8) * line(), text)
    plot = plane(fig, y0)
    draw(plot, lab.voltage_limit_curve(speed), "s2 thick")
    draw(plot, circle_points(limit), "s1 thick")
    draw(plot, mtpa_curve(), "s4 dash")
    plot.marker(centre, 0.0, "s2f")
    plot.marker(v(row["i_d"]), v(row["i_q"]), "inkf")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("current limit", "电流极限")), ("line", "s2", T("voltage limit", "电压极限")), ("dash", "s4", "MTPA"),
                ("dot", "inkf", T("largest torque", "可达最大转矩"))])
    return fig


def speed_step(speed: float) -> dict:
    row = speed_row(speed)
    weak = row["field_weakening"]
    return {
        "number": speed,
        "value": both(lambda: rpm(speed)),
        "alt": both(lambda: T(
            f"At {rpm(speed)} the largest torque is {nm(v(row['torque']))}, a power of {kw(v(row['power']))}, with a d-axis current of {amp(v(row['i_d']))} and "
            f"a q-axis current of {amp(v(row['i_q']))}. " + ("The voltage limit crosses the current circle and the point lies at the crossing."
                                                             if weak else "The voltage limit passes outside the point, which is the MTPA pair of the current limit."),
            f"{rpm(speed)} 时，可达最大转矩为 {nm(v(row['torque']))}，功率为 {kw(v(row['power']))}，d 轴电流为 {amp(v(row['i_d']))}，q 轴电流为 {amp(v(row['i_q']))}。"
            + ("电压极限与电流极限圆相交，可达最大转矩点位于交点。" if weak else "电压极限从该点外侧经过，该点就是电流极限下的 MTPA 电流组合。"))),
        "readouts": [
            {"label": both(lambda: T("Largest torque", "可达最大转矩")), "value": both(lambda: nm(v(row["torque"])))},
            {"label": both(lambda: T("Power", "功率")), "value": both(lambda: kw(v(row["power"])))},
            {"label": both(lambda: T("Currents (d, q)", "电流（d、q）")), "value": both(lambda: currents(row))},
        ],
    }


# ---- figure 6: the largest torque and power against the speed
@functools.lru_cache(maxsize=None)
def capability_curve(steps: int = 200) -> tuple:
    """(speed in rpm, torque in N m) of the point where the limits meet, from standstill to the largest speed."""
    top = v(R()["high_speed"]["largest_speed"])
    out = []
    for k in range(steps + 1):
        speed = max(top * k / steps, 1.0) if k < steps else top * (1.0 - 1e-9)
        out.append((speed, lab.largest_torque(speed)["torque"]))
    return tuple(out)


def speed_axis(fig: Figure, plot: Plot, labels: bool = True) -> None:
    ticks = [0.0, 2500.0, 5000.0, 7500.0, SPEED_TOP]
    for x in ticks:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    if labels:
        plot.xticks(ticks, ["0", "" if narrow() else "2500", "5000", "" if narrow() else "7500", "10000 rpm"])


def fig_capability() -> Figure:
    d = R()
    base, top = v(d["base_speed"]["at_current_limit_mtpa"]), v(d["high_speed"]["largest_speed_without_resistance"])
    marked = [speed_row(s) for s in (5000.0, 6000.0)]
    best = v(d["mtpa"]["at_limit"]["torque"])
    inverter = drive.INVERTER.power
    tall = 120.0 if narrow() else 100.0
    fig = Figure(2 * tall + 70.0, T("Above the base speed the torque falls and the power stays nearly level for a while",
                                    "高于基速后转矩下降，功率在一段转速内基本持平"),
                 T(f"Largest torque in N m (above) and its power in kW (below) against the speed in rpm, within the current and the voltage of the inverter; "
                   f"dashed: the base speed at the current limit (above) and the {kw(inverter)} of the inverter's operating point (below)",
                   f"在逆变器的电流和电压范围内，可达最大转矩（N m，上）及其功率（kW，下）随转速（rpm）的变化；虚线：电流极限下的基速（上）和逆变器工作点的 {kw(inverter)}（下）"),
                 T(f"Two plots over the speed from 0 to 10000 rpm. Above, the largest torque: level at {nm(best)} up to the base speed of {rpm(base)}, then "
                   f"falling, through {nm(v(marked[0]['torque']))} at {rpm(v(marked[0]['speed']))} and {nm(v(marked[1]['torque']))} at "
                   f"{rpm(v(marked[1]['speed']))}, to zero at about {rpm(top)}. Below, the power: rising in a straight line up to the base speed, then bending "
                   f"over into a broad top with {kw(v(marked[0]['power']))} at {rpm(v(marked[0]['speed']))} and {kw(v(marked[1]['power']))} at "
                   f"{rpm(v(marked[1]['speed']))}, and falling to zero at the same largest speed. A dashed level line in the lower plot marks {kw(inverter)}.",
                   f"两幅转速从 0 到 10000 rpm 的曲线图。上图是可达最大转矩：在基速 {rpm(base)} 以下保持 {nm(best)}，之后下降，经过 {rpm(v(marked[0]['speed']))} 时的 "
                   f"{nm(v(marked[0]['torque']))} 和 {rpm(v(marked[1]['speed']))} 时的 {nm(v(marked[1]['torque']))}，在约 {rpm(top)} 处降到零。下图是功率："
                   f"在基速以下沿直线上升，之后弯成一个宽阔的顶部，{rpm(v(marked[0]['speed']))} 时为 {kw(v(marked[0]['power']))}，{rpm(v(marked[1]['speed']))} 时为 "
                   f"{kw(v(marked[1]['power']))}，并在同一最高转速处降到零。下图中的水平虚线标出 {kw(inverter)}。"))
    curve = capability_curve()
    upper = Plot(fig, 46, 12, 372, tall, (0.0, SPEED_TOP), (0.0, 40.0))
    upper.grid([0.0, 20.0, 40.0], ["0", "20", unit("40", "N m")])
    speed_axis(fig, upper, labels=False)
    fig.line(upper.px(base), upper.y, upper.px(base), upper.y + upper.h, "sec dash")
    upper.curve(list(curve), "s1 thick")
    lower = Plot(fig, 46, 12 + tall + (30.0 if narrow() else 22.0), 372, tall, (0.0, SPEED_TOP), (0.0, 20.0))
    lower.grid([0.0, 10.0, 20.0], ["0", "10", unit("20", "kW")])
    speed_axis(fig, lower)
    fig.line(lower.x, lower.py(inverter / 1e3), lower.x + lower.w, lower.py(inverter / 1e3), "sec dash")
    lower.curve([(speed, lab.power(torque, speed) / 1e3) for speed, torque in curve], "s2 thick")
    for row in marked:
        upper.marker(v(row["speed"]), v(row["torque"]), "s1f")
        lower.marker(v(row["speed"]), v(row["power"]) / 1e3, "s2f")
    upper.label(v(marked[0]["speed"]), v(marked[0]["torque"]), nm(v(marked[0]["torque"])), "start", units(7), -size("small") * 0.9)
    upper.label(v(marked[1]["speed"]), v(marked[1]["torque"]), nm(v(marked[1]["torque"])), "start", units(8), -size("small") * 0.3)
    lower.label(v(marked[0]["speed"]), v(marked[0]["power"]) / 1e3, kw(v(marked[0]["power"])), "end", units(8), -size("small") * 0.8)
    lower.label(v(marked[1]["speed"]), v(marked[1]["power"]) / 1e3, kw(v(marked[1]["power"])), "start", units(5), -size("small") * 0.8)
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("largest torque", "可达最大转矩")), ("line", "s2", T("its power", "对应的功率"))])
    fig.note(T(f"Base speed at the current limit: {rpm(base)}. Largest speed: about {rpm(top)}.",
               f"电流极限下的基速：{rpm(base)}。最高转速：约 {rpm(top)}。"))
    return fig


# ---- figure 7: the back-EMF against the DC link
def fig_back_emf() -> Figure:
    d = R()
    h = d["high_speed"]
    v_dc, emf, speed, safe = v(h["dc_link_voltage"]), v(h["back_emf_line_to_line_peak"]), v(h["speed"]), v(h["speed_at_which_back_emf_reaches_dc_link"])
    ratio = num(v(h["back_emf_over_dc_link"]), 2)
    slope = emf / speed
    fig = Figure(232.0, T("At high speed the d-axis current hides a back-EMF far above the DC link",
                          "高速时，d 轴电流掩盖了远高于直流母线电压的反电动势"),
                 T("Line-to-line peak of the back-EMF in V against the speed in rpm; dashed: the DC-link voltage, which is also the largest line-to-line peak "
                   "the inverter can set",
                   "反电动势线电压峰值（V）随转速（rpm）的变化；虚线：直流母线电压，它也是逆变器能给出的最大线电压峰值"),
                 T(f"A straight line through the origin: the line-to-line peak of the back-EMF against the speed from 0 to 10000 rpm. A dashed level line marks "
                   f"the DC-link voltage of {volt(v_dc, 0)}. The straight line crosses it at {rpm(safe)}, marked by a dot. A second dot at {rpm(speed)} lies at "
                   f"{volt(emf, 0)}, {ratio} times the DC-link voltage. The area between the straight line and the dashed line, right of the crossing, is shaded.",
                   f"一条过原点的直线：反电动势线电压峰值随转速的变化，转速从 0 到 10000 rpm。水平虚线标出直流母线电压 {volt(v_dc, 0)}。直线在 {rpm(safe)} 处"
                   f"与它相交，用圆点标出。{rpm(speed)} 处的第二个圆点位于 {volt(emf, 0)}，是直流母线电压的 {ratio} 倍。交点右侧、直线与虚线之间的区域涂有底色。"))
    plot = Plot(fig, 46, 12, 372, 185.0 if narrow() else 150.0, (0.0, SPEED_TOP), (0.0, 2000.0))
    plot.area([(safe, v_dc), (SPEED_TOP, slope * SPEED_TOP)], "t2", v_dc)
    plot.grid([0.0, 500.0, 1000.0, 1500.0, 2000.0], ["0", "500", "1000", "1500", unit("2000", "V")])
    speed_axis(fig, plot)
    plot.reference(v_dc, volt(v_dc, 0))
    plot.curve([(0.0, 0.0), (SPEED_TOP, slope * SPEED_TOP)], "s1 thick")
    plot.marker(safe, v_dc, "s1f")
    plot.marker(speed, emf, "s1f")
    plot.label(speed, emf, volt(emf, 0), "end", -units(8), -size("small") * 0.3)
    plot.label(safe, v_dc, rpm(safe), "start", units(6), size("small") * 1.4)
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("back-EMF, line-to-line peak", "反电动势线电压峰值")), ("dash", "sec", T("DC link, ", "直流母线 ") + volt(v_dc, 0))])
    fig.note(T(f"At {rpm(speed)}: {volt(emf, 0)}, {ratio} times the DC-link voltage.",
               f"{rpm(speed)} 时：{volt(emf, 0)}，是直流母线电压的 {ratio} 倍。"))
    return fig


FIGURES = {
    "md15-plane": fig_plane,
    "md15-angle": fig_angle,
    "md15-torque-lines": fig_torque_lines,
    "md15-base-speed": fig_base_speed,
    "md15-speed": fig_speed,
    "md15-capability": fig_capability,
    "md15-back-emf": fig_back_emf,
}

INTERACTIVE = {
    "md15-speed": {
        "parameter": {"id": "speed", "kind": "range", "label": lambda: T("Speed", "转速")},
        "steps": tuple(lab.STEP_SPEEDS), "default": lab.DEFAULT_SPEED, "frame": fig_speed, "describe": speed_step,
    },
}
