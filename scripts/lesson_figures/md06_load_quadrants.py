"""Figures of the lesson mechanical-load-and-four-quadrant-operation (md06-*), drawn from labs/machines-and-drives/md_load_quadrants.py.

The drive as machine, shaft and load (a diagram through the schematic kit), the start under a current limit
(md06-start, which can be stepped through on the website), three shapes of load torque, the point where the line of
the machine meets the load, the four quadrants of torque and speed, the powers during a stop by braking, and a gear
(a sketch of two wheels in plain geometry). Original drawings; nothing here is traced or redrawn from a book, paper,
datasheet, standard or website. Every number is computed by the lab.
"""
from __future__ import annotations

import functools
import math

import md_load_quadrants as lab
from figure_tools import MINUS, Figure, Plot, Schematic, T, both, narrow, num, size, sym, unit, units, v

OUT = "assets/machines-and-drives/drives-and-control"
PREFIX = "md06-"
ARROW = "\u2192"


@functools.lru_cache(maxsize=None)
def R() -> dict:
    return lab.analyse()


def line(factor: float = 1.5) -> float:
    return size("text") * factor


def tall() -> float:
    """Height of a plot: the narrow edition is shown smaller, so its plots are drawn taller."""
    return 190.0 if narrow() else 150.0


def nm(torque: float, digits: int = 1) -> str:
    return num(torque, digits, "N m")


def rpm(speed: float) -> str:
    return num(speed, 0, "rpm")


def kj(energy: float) -> str:
    return num(energy / 1e3, 2, "kJ")


def seconds(time: float) -> str:
    return num(time, 2, "s")


# ---- figure 1: the key picture, the drive as machine, shaft and load
def fig_drive() -> Figure:
    m, load = R()["machine"], R()["load"]
    fig = Figure(150.0 if not narrow() else 200.0,
                 T("The speed of a drive changes only while the torque of the machine and the torque of the load differ",
                   "只有电机转矩与负载转矩不相等时，传动系统的转速才会变化"),
                 T("The course drive seen from its shaft: the drive holds the current, the machine makes torque from it, the fan asks for torque; "
                   "the double line is the shaft; all values assumed",
                   "从转轴看课程传动系统：驱动器控制电流，电机把电流变成转矩，风机需要转矩；双线表示转轴；全部为假设值"),
                 T(f"A diagram from left to right. A block for the drive, which holds the armature current at up to {num(v(m['rated_current']), 0, 'A')}, "
                   f"is joined by two wires to the armature of a DC machine, a circle with two brushes. The machine turns its current into the torque "
                   f"T, up to {nm(v(m['rated_torque']))}. A shaft, drawn as a double line and carrying the moment of inertia J, joins the machine to "
                   f"a block for the fan load, which asks for {nm(v(load['torque_at_rated_speed']), 2)} at the rated speed.",
                   f"一幅自左向右的示意图。驱动器方框把电枢电流控制在不超过 {num(v(m['rated_current']), 0, 'A')}，用两根导线接到直流电机的电枢"
                   f"（带两个电刷的圆）。电机把电流变成转矩 T，最大 {nm(v(m['rated_torque']))}。转轴用双线表示，带有转动惯量 J，"
                   f"把电机连到风机负载方框；风机在额定转速下需要 {nm(v(load['torque_at_rated_speed']), 2)}。"))
    sch = Schematic(fig, y=22)
    sch.box(0, 1, 7, 6, [T("drive", "驱动器")])
    machine = sch.part("machine_dc", (12, 4), inside="M", label=sym("T") + " = " + sym("k") + "\u2009" + sym("i"), side="below")
    sch.wire((7, 2), machine.pin("a"))
    sch.wire(machine.pin("b"), (7, 6))
    sch.arrow((8, 1.2), (11, 1.2), label=sym("i"), side="above")
    sch.box(19, 2.5, 7, 3, [T("fan load", "风机负载"), sym("T", "L") + "(" + sym("\u03c9") + ")"])
    sch.shaft(machine, (19, 4), label=sym("J") + ", " + sym("\u03c9"))
    sch.draw()
    fig.note(T(f"Here: k = {num(v(m['constant']), 1, 'N m/A')}, a current of up to {num(v(m['rated_current']), 0, 'A')}, "
               f"J = {num(v(R()['inputs']['inertia']), 2, 'kg m\u00b2')}; fan and friction ask for {nm(v(load['torque_at_rated_speed']), 2)} at "
               f"{rpm(v(m['rated_speed_rpm']))}.",
               f"这里：k = {num(v(m['constant']), 1, 'N m/A')}，电流不超过 {num(v(m['rated_current']), 0, 'A')}，"
               f"J = {num(v(R()['inputs']['inertia']), 2, 'kg m\u00b2')}；风机和摩擦在 {rpm(v(m['rated_speed_rpm']))} 时需要 {nm(v(load['torque_at_rated_speed']), 2)}。"))
    return fig


# ---- figure 2 (interactive): the start under a current limit
def start_row(limit: float) -> dict:
    return next(row for row in R()["steps"] if abs(v(row["limit"]) - limit) < 1e-9)


def reach(row: dict) -> str:
    return seconds(v(row["time_to_rated_speed"])) if row["reaches_rated_speed"] else T("never", "达不到")


def amps(limit: float) -> str:
    return num(limit, 0, "A")


def fig_start(limit: float = lab.drive.DC_CURRENT) -> Figure:
    row, m, load = start_row(limit), R()["machine"], R()["load"]
    rated, settles = v(m["rated_speed_rpm"]), v(row["settles_at_rpm"])
    least = v(R()["least_limit_that_reaches_rated_speed"])
    rows = 3 * line() + size("small") * 0.6
    deep = 230.0 if narrow() else 150.0
    reaches = row["reaches_rated_speed"]
    fig = Figure(rows + deep + 6.0 + size("small") * 2.2,
                 T("A lower current limit leaves less torque to accelerate with; below the torque of the load at rated speed the drive never gets there",
                   "电流限值越低，用来加速的转矩越少；低于额定转速下的负载转矩时，传动系统永远到不了额定转速"),
                 T(f"Speed in rpm against time in s during a start from standstill with the current at its limit; the fan load asks for "
                   f"{nm(v(load['torque_at_rated_speed']), 2)} at the rated speed, which needs {num(least, 1, 'A')}",
                   f"电流保持在限值、从静止起动时的转速（rpm），横轴为时间（s）；风机负载在额定转速下需要 "
                   f"{nm(v(load['torque_at_rated_speed']), 2)}，即 {num(least, 1, 'A')}"),
                 T(f"Drawn for a current limit of {amps(limit)}, which gives a torque of {nm(v(row['torque']))}. Three lines of text give the torque, "
                   f"the speed the drive settles at, {rpm(settles)}, and the time to the rated speed: {reach(row)}. Below, a plot of the speed "
                   f"over two seconds: it rises steeply from standstill and bends over as the load torque grows. "
                   + (f"A dot marks where it reaches the dashed line of the rated speed, {rpm(rated)}, after {reach(row)}; from there the speed is held."
                      if reaches else
                      f"It levels off towards {rpm(settles)}, below the dashed line of the rated speed, {rpm(rated)}; there the load torque equals the torque of the "
                      f"machine. A dot at the end of the two seconds, just below that speed, is labelled with the speed the drive settles at."),
                   f"图中电流限值为 {amps(limit)}，对应转矩 {nm(v(row['torque']))}。三行文字给出转矩、最终稳定的转速 {rpm(settles)}，"
                   f"以及到达额定转速的时间：{reach(row)}。下方是两秒内的转速曲线：从静止迅速上升，随着负载转矩增大而变平。"
                   + (f"圆点标出它在 {reach(row)} 后到达额定转速 {rpm(rated)} 的虚线，此后转速保持不变。"
                      if reaches else
                      f"它趋向 {rpm(settles)}，低于额定转速 {rpm(rated)} 的虚线；在那里负载转矩等于电机转矩。两秒末的圆点略低于这个转速，旁边标出最终稳定的转速。")),
                 fixed=True)
    y = line(0.9)
    fig.text(6, y, T(f"Torque at {amps(limit)}: ", f"{amps(limit)} 时的转矩：") + nm(v(row["torque"])))
    fig.text(6, y + line(), T("Settles at: ", "稳定在：") + rpm(settles))
    fig.text(6, y + 2 * line(), T("Reaches rated speed after: ", "到达额定转速用时：") + reach(row))
    plot = Plot(fig, 46, rows + 6.0, 372, deep, (0.0, lab.TIME_AXIS), (0.0, 1800.0))
    plot.grid([0.0, 500.0, 1000.0, rated], ["0", "500", "1000", unit(f"{rated:.0f}", "rpm")])
    ticks = [0.0, 0.5, 1.0, 1.5, 2.0]
    for x in ticks[1:]:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, ["0", "0.5", "1", "1.5", "2 s"])
    fig.line(plot.x, plot.py(rated), plot.x + plot.w, plot.py(rated), "sec dash")
    points = list(zip(row["time"]["values"], row["speed_rpm"]["values"]))
    if reaches:
        time = v(row["time_to_rated_speed"])
        points = [p for p in points if p[0] < time] + [(time, rated)] + [p for p in points if p[0] > time]
        fig.line(plot.px(time), plot.py(rated), plot.px(time), plot.py(0.0), "sec dash thin")
    plot.curve(points, "s1 thick")
    if reaches:
        plot.marker(time, rated, "s1f")
        plot.label(time, 0.0, reach(row), "start", units(6), -units(8), "s num")
    else:
        plot.marker(lab.TIME_AXIS, v(row["speed_at_the_end_of_the_axis_rpm"]), "s1f")
        plot.label(lab.TIME_AXIS, settles, T("settles at ", "稳定在 ") + rpm(settles), "end", -units(8), size("small") * 1.6, "s num")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("speed", "转速")), ("dash", "sec", T("rated speed", "额定转速"))])
    return fig


def start_step(limit: float) -> dict:
    row, m = start_row(limit), R()["machine"]
    reaches = row["reaches_rated_speed"]
    return {
        "number": limit,
        "value": both(lambda: amps(limit)),
        "alt": both(lambda: T(
            f"With the current limited to {amps(limit)} the machine gives {nm(v(row['torque']))}. "
            + (f"The drive reaches its rated speed of {rpm(v(m['rated_speed_rpm']))} after {reach(row)} and holds it."
               if reaches else
               f"The drive settles at {rpm(v(row['settles_at_rpm']))} and never reaches its rated speed of {rpm(v(m['rated_speed_rpm']))}: "
               f"there the fan would ask for more torque than the limit allows."),
            f"电流限制在 {amps(limit)} 时，电机给出 {nm(v(row['torque']))}。"
            + (f"传动系统经过 {reach(row)} 到达额定转速 {rpm(v(m['rated_speed_rpm']))} 并保持。"
               if reaches else
               f"传动系统稳定在 {rpm(v(row['settles_at_rpm']))}，永远到不了额定转速 {rpm(v(m['rated_speed_rpm']))}：在那里风机需要的转矩超过限值所允许的转矩。"))),
        "readouts": [
            {"label": both(lambda: T("Torque at the current limit", "电流限值下的转矩")), "value": both(lambda: nm(v(row["torque"])))},
            {"label": both(lambda: T("Speed the drive settles at", "最终稳定的转速")), "value": both(lambda: rpm(v(row["settles_at_rpm"])))},
            {"label": both(lambda: T("Time to the rated speed", "到达额定转速的时间")), "value": both(lambda: reach(row))},
        ],
    }


# ---- figure 3: three shapes of load torque
def fig_loads() -> Figure:
    shapes, load, m = R()["load"]["shapes"], R()["load"], R()["machine"]
    rated, asked, friction = v(m["rated_speed_rpm"]), v(load["torque_at_rated_speed"]), v(load["friction"])
    fig = Figure(tall() + 64.0, T("Loads differ in how their torque follows the speed: constant, in proportion, or with the square",
                                  "负载的区别在于转矩怎样随转速变化：恒定、成正比，或随平方增大"),
                 T("Load torque in N m against speed in rpm, three curves that end in one point: a constant torque, one in proportion to the speed, "
                   "and the fan load of the course drive, a square law on top of its friction",
                   "负载转矩（N m）随转速（rpm）的变化，三条曲线终点相同：恒定转矩、与转速成正比的转矩，以及课程传动系统的风机负载（摩擦加平方律）"),
                 T(f"Three curves over the speed from standstill to {rpm(rated)}, all ending at {nm(asked, 2)}. A constant torque is a level "
                   f"line. A torque in proportion to the speed is a straight line from zero. The fan load of the course drive starts at its "
                   f"friction torque of {nm(friction)} and rises with the square of the speed, slowly at first and steeply at the end.",
                   f"三条曲线，横轴为转速，从静止到 {rpm(rated)}，终点都是 {nm(asked, 2)}。恒定转矩是一条水平线。与转速成正比的转矩是从零出发的直线。"
                   f"课程传动系统的风机负载从摩擦转矩 {nm(friction)} 出发，随转速的平方增大，起初缓慢，最后陡峭。"))
    plot = Plot(fig, 46, 12, 360, tall(), (0.0, rated), (0.0, 40.0))
    plot.grid([0.0, 10.0, 20.0, 30.0, 40.0], ["0", "10", "20", "30", unit("40", "N m")])
    plot.xticks([0.0, 0.5 * rated, rated], ["0", f"{0.5 * rated:.0f}", f"{rated:.0f} rpm"])
    x = lambda row: v(row["speed_rpm"])
    plot.curve([(x(row), v(row["constant"])) for row in shapes], "s3 thick")
    plot.curve([(x(row), v(row["proportional"])) for row in shapes], "s4 thick")
    plot.curve([(x(row), v(row["fan_load"])) for row in shapes], "s2 thick")        # the load of the course drive is orange in every figure
    plot.marker(0.0, friction, "s2f")
    plot.marker(rated, asked, "inkf")
    plot.label(0.0, friction, nm(friction), "start", units(8), -units(26 if narrow() else 14), "s num")
    plot.label(rated, asked, nm(asked, 2), "end", -units(8), -units(8), "s num")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s3", T("constant: a hoist, dry friction", "恒定：提升机、干摩擦")), ("line", "s4", T("in proportion to the speed", "与转速成正比")),
                ("line", "s2", T("fan of the course drive: friction and a square law", "课程传动系统的风机：摩擦加平方律"))])
    return fig


# ---- figure 4: where the two curves meet
def fig_point() -> Figure:
    p, shapes, m = R()["operating_point"], R()["load"]["shapes"], R()["machine"]
    speed, torque, free = v(p["speed_rpm"]), v(p["torque"]), v(p["no_load_speed_rpm"])
    top = 60.0
    fig = Figure(tall() + 64.0, T("The drive runs where the two curves cross, and stays there: just above that speed the load asks for more than the machine gives",
                                  "传动系统运行在两条曲线的交点并停留在那里：转速稍高一点，负载需要的转矩就超过电机给出的转矩"),
                 T(f"Torque in N m against speed in rpm: the fan load and the torque-speed line of the DC machine at {num(lab.drive.DC_VOLTAGE, 0, 'V')}",
                   f"转矩（N m）随转速（rpm）的变化：风机负载与直流电机在 {num(lab.drive.DC_VOLTAGE, 0, 'V')} 下的机械特性"),
                 T(f"Two curves. The fan load rises with the square of the speed. The line of the machine at {num(lab.drive.DC_VOLTAGE, 0, 'V')} "
                   f"falls steeply from far above the plot to zero torque at {rpm(free)}. They cross at {rpm(speed)} and {nm(torque)}, marked "
                   f"by a dot. There the line of the machine falls by {num(-v(p['slope_of_the_motor_torque']), 2, 'N m')} for each rad/s, while "
                   f"the load rises by {num(v(p['slope_of_the_load_torque']), 2, 'N m')}.",
                   f"两条曲线。风机负载随转速的平方上升。电机在 {num(lab.drive.DC_VOLTAGE, 0, 'V')} 下的特性从图的上方很高处陡降，"
                   f"在 {rpm(free)} 降到零转矩。两者交于 {rpm(speed)}、{nm(torque)}，用圆点标出。在交点处，转速每增加 1 rad/s，"
                   f"电机转矩下降 {num(-v(p['slope_of_the_motor_torque']), 2, 'N m')}，负载转矩上升 {num(v(p['slope_of_the_load_torque']), 2, 'N m')}。"))
    plot = Plot(fig, 46, 12, 372, tall(), (0.0, 1700.0), (0.0, top))
    plot.grid([0.0, 20.0, 40.0, 60.0], ["0", "20", "40", unit("60", "N m")])
    plot.xticks([0.0, 500.0, 1000.0, speed], ["0", "500", "1000", f"{speed:.0f} rpm"])
    k, r = lab.drive.DC_CONSTANT, lab.drive.DC_RESISTANCE
    start = lab.drive.rpm((lab.drive.DC_VOLTAGE - top * r / k) / k)          # where the line leaves the plot at its top
    extended = [(v(row["speed_rpm"]), v(row["fan_load"])) for row in shapes] + [(speed, torque)]
    plot.curve(extended, "s2 thick")
    plot.curve([(start, top), (free, 0.0)], "s1 thick")
    fig.line(plot.px(speed), plot.py(torque), plot.px(speed), plot.py(0.0), "sec dash thin")
    plot.marker(speed, torque, "inkf")
    plot.label(speed, torque, nm(torque), "end", -units(10), -units(8), "s num")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T(f"machine at {num(lab.drive.DC_VOLTAGE, 0, 'V')}", f"电机，{num(lab.drive.DC_VOLTAGE, 0, 'V')}")), ("line", "s2", T("fan load", "风机负载"))])
    fig.note(T(f"At the crossing the machine loses {num(-v(p['slope_of_the_motor_torque']), 2, 'N m')} for each rad/s and the load gains "
               f"{num(v(p['slope_of_the_load_torque']), 2, 'N m')}: a speed that is too high is pulled back.",
               f"在交点处，转速每增加 1 rad/s，电机转矩就减少 {num(-v(p['slope_of_the_motor_torque']), 2, 'N m')}，而负载转矩增加 "
               f"{num(v(p['slope_of_the_load_torque']), 2, 'N m')}：偏高的转速会被拉回来。"))
    return fig


# ---- figure 5: the four quadrants
def fig_quadrants() -> Figure:
    power = v(R()["quadrants"]["power_at_rated_torque_and_speed"])
    kw = num(power / 1e3, 2, "kW")
    fig = Figure(236.0 if not narrow() else 330.0,
                 T("Torque and speed of the same sign: the machine drives. Of opposite sign: it brakes, and power comes back from the shaft",
                   "转矩与转速同号：电机驱动负载。异号：电机制动，功率从转轴往回送"),
                 T("The plane of torque (upwards) and speed (to the right) with its four quadrants; the power is the product of the two",
                   "转矩（向上为正）与转速（向右为正）的平面及其四个象限；功率是两者的乘积"),
                 T(f"A plane with the speed on the horizontal axis and the torque on the vertical axis, divided into four quadrants. Upper right: "
                   f"motoring forwards, torque and speed positive, power from the supply to the load. Lower right: braking forwards, speed positive "
                   f"and torque negative, power from the load back to the supply. Lower left: motoring backwards, both negative, power to the "
                   f"load. Upper left: braking backwards, speed negative and torque positive, power back to the supply. At the rated torque and "
                   f"speed of the course drive the power is {kw} in either direction.",
                   f"横轴为转速、纵轴为转矩的平面，分成四个象限。右上：正向电动，转矩和转速都为正，功率从电源流向负载。右下：正向制动，"
                   f"转速为正、转矩为负，功率从负载回到电源。左下：反向电动，两者都为负，功率流向负载。左上：反向制动，转速为负、转矩为正，"
                   f"功率回到电源。在课程传动系统的额定转矩和额定转速下，两个方向的功率都是 {kw}。"))
    left, right, top = 8.0, 432.0, 10.0
    bottom = top + (200.0 if not narrow() else 296.0)
    cx, cy = (left + right) / 2.0, (top + bottom) / 2.0
    gap = 3.0
    for (x0, x1), (y0, y1), cls in (((cx + gap, right), (top, cy - gap), "t1"), ((cx + gap, right), (cy + gap, bottom), "t2"),
                                    ((left, cx - gap), (cy + gap, bottom), "t1"), ((left, cx - gap), (top, cy - gap), "t2")):
        fig.fill_rect(x0, y0, x1 - x0, y1 - y0, cls, 4.0)
    fig.arrow(left, cy, right + 2.0, cy, "ink", "inkf")
    fig.arrow(cx, bottom, cx, top - 4.0, "ink", "inkf")
    fig.text(right - 2.0, cy - size("small") * 0.6, sym("\u03c9"), "s", "end", raw=True)
    fig.text(cx + units(8), top + size("small") * 0.9, sym("T"), "s", raw=True)
    step = size("text") * 1.45
    words = {
        "mf": (T("motoring forwards", "正向电动"), f"{sym('T')} &gt; 0, {sym('\u03c9')} &gt; 0", T(f"supply {ARROW} load", f"电源 {ARROW} 负载")),
        "bf": (T("braking forwards", "正向制动"), f"{sym('T')} &lt; 0, {sym('\u03c9')} &gt; 0", T(f"load {ARROW} supply", f"负载 {ARROW} 电源")),
        "mb": (T("motoring backwards", "反向电动"), f"{sym('T')} &lt; 0, {sym('\u03c9')} &lt; 0", T(f"supply {ARROW} load", f"电源 {ARROW} 负载")),
        "bb": (T("braking backwards", "反向制动"), f"{sym('T')} &gt; 0, {sym('\u03c9')} &lt; 0", T(f"load {ARROW} supply", f"负载 {ARROW} 电源")),
    }
    for key, x, y in (("mf", (cx + right) / 2.0, (top + cy) / 2.0), ("bf", (cx + right) / 2.0, (cy + bottom) / 2.0),
                      ("mb", (left + cx) / 2.0, (cy + bottom) / 2.0), ("bb", (left + cx) / 2.0, (top + cy) / 2.0)):
        name, signs, flow = words[key]
        fig.text(x, y - step * 0.75, name, "", "middle")
        fig.text(x, y + step * 0.25, signs, "s", "middle", raw=True)
        fig.text(x, y + step * 1.25, flow, "s secf", "middle")
    fig.note(T(f"At the rated torque and the rated speed of the course drive {kw} cross the air gap, to the load when motoring and back when braking.",
               f"在课程传动系统的额定转矩和额定转速下，有 {kw} 穿过气隙：电动时流向负载，制动时往回流。"))
    return fig


# ---- figure 6: the powers during a stop by braking
def fig_stop() -> Figure:
    s = R()["stop"]
    b, coast = s["braking"], s["coasting"]
    time, kinetic = v(b["time"]), v(s["kinetic_energy"])
    samples = b["samples"]
    machine = [p / 1e3 for p in samples["power_into_the_machine"]["values"]]
    load = [p / 1e3 for p in samples["power_into_the_load"]["values"]]
    times = samples["time"]["values"]
    terminals, current = kj(v(b["energy_at_the_terminals"])), num(-v(b["current"]), 0, "A")
    fig = Figure(tall() + 64.0, T(f"Braking at the current limit stops the drive in {seconds(time)}; of its {kj(kinetic)}, {kj(v(b['energy_into_the_machine']))} enter the machine and {terminals} reach its terminals",
                                  f"在电流限值下制动，传动系统在 {seconds(time)} 内停下；{kj(kinetic)} 的动能中有 {kj(v(b['energy_into_the_machine']))} 进入电机，{terminals} 到达电机端子"),
                 T(f"Power in kW taken out of the rotating masses against time in s, in a stop from the rated speed; braking torque "
                   f"{nm(v(b['braking_torque']))}; the areas are energies",
                   f"从额定转速制动停车时，从旋转质量中取出的功率（kW）随时间（s）的变化；制动转矩 {nm(v(b['braking_torque']))}；面积就是能量"),
                 T(f"Two areas stacked over the time of the stop, {seconds(time)}. The lower area is the power the machine takes: it starts at "
                   f"{num(machine[0], 2, 'kW')} and falls in proportion to the speed, and its area is {kj(v(b['energy_into_the_machine']))}. The "
                   f"upper area is the power that the fan and the friction take: it starts at {num(load[0], 2, 'kW')}, falls faster, and its area is "
                   f"{kj(v(b['energy_into_the_load']))}. Together the areas are the kinetic energy of {kj(kinetic)}. A note says that of the energy that enters the "
                   f"machine through the air gap {terminals} reach its terminals, the armature resistance turning the rest into heat at {current}, and "
                   f"that without a braking torque the stop takes {num(v(coast['time']), 1, 's')} at most.",
                   f"两块面积叠加，横轴为停车所用的时间 {seconds(time)}。下面一块是电机吸收的功率：从 {num(machine[0], 2, 'kW')} 开始，与转速成正比地下降，"
                   f"面积为 {kj(v(b['energy_into_the_machine']))}。上面一块是风机和摩擦吸收的功率：从 {num(load[0], 2, 'kW')} 开始，下降得更快，"
                   f"面积为 {kj(v(b['energy_into_the_load']))}。两块面积之和就是动能 {kj(kinetic)}。注释说明：经气隙进入电机的能量中有 {terminals} 到达电机端子，"
                   f"其余在 {current} 下被电枢电阻变成热；没有制动转矩时，停车最多需要 {num(v(coast['time']), 1, 's')}。"))
    plot = Plot(fig, 46, 12, 372, tall(), (0.0, 0.4), (0.0, 12.0))
    total = [(t, a + c) for t, a, c in zip(times, machine, load)]
    plot.area(total, "s2f")
    plot.area(list(zip(times, machine)), "s1f")
    plot.curve(total, "ink")
    plot.grid([0.0, 4.0, 8.0, 12.0], ["0", "4", "8", unit("12", "kW")])
    plot.xticks([0.0, 0.1, 0.2, time], ["0", "0.1", "0.2", seconds(time)])
    plot.marker(time, 0.0, "inkf")
    fig.cursor = size("small") * 0.9
    fig.legend([("box", "s1f", T(f"into the machine, through the air gap: {kj(v(b['energy_into_the_machine']))}", f"经气隙进入电机：{kj(v(b['energy_into_the_machine']))}")),
                ("box", "s2f", T(f"fan and friction: {kj(v(b['energy_into_the_load']))}", f"风机和摩擦：{kj(v(b['energy_into_the_load']))}"))])
    fig.note(T(f"Of the {kj(v(b['energy_into_the_machine']))} that enter the machine, {terminals} reach its terminals; at {current} the armature "
               f"resistance turns the rest into heat. Without a braking torque the fan and the friction alone stop the drive in "
               f"{num(v(coast['time']), 1, 's')} at most: the iron loss, left out here, brakes as well.",
               f"进入电机的 {kj(v(b['energy_into_the_machine']))} 中，有 {terminals} 到达电机端子；其余在 {current} 下被电枢电阻变成热。"
               f"没有制动转矩时，只靠风机和摩擦，传动系统最多要 {num(v(coast['time']), 1, 's')} 才停下：这里没有计入的铁耗也在制动。"))
    return fig


# ---- figure 7: a gear (a sketch of two wheels: plain geometry, not a circuit)
def turn(fig: Figure, x: float, y: float, r: float, start: float, end: float, cls: str) -> None:
    """An arc with an arrow head at its end: the sense of rotation of a wheel (angles in degrees, anticlockwise from the right)."""
    count = 24
    points = [(x + r * math.cos(math.radians(start + (end - start) * k / count)), y - r * math.sin(math.radians(start + (end - start) * k / count)))
              for k in range(count + 1)]
    fig.polyline(points[:-2], cls)
    fig.arrow(points[-3][0], points[-3][1], points[-1][0], points[-1][1], cls, cls.split()[0] + "f")


def fig_gear() -> Figure:
    g = R()["gear"]
    n = v(g["ratio"])
    wide = not narrow()
    small = 20.0 if wide else 34.0
    big = n * small
    fig = Figure(2.0 * big + 30.0 if wide else 2.0 * big + 30.0 + 7.6 * line(),
                 T(f"Behind a gear of ratio {n:.0f} the load turns at 1/{n:.0f} of the motor speed: at the motor its torque counts 1/{n:.0f} and its inertia 1/{n * n:.0f}",
                   f"经过传动比为 {n:.0f} 的齿轮，负载转速是电机转速的 1/{n:.0f}：折算到电机轴，转矩乘 1/{n:.0f}，转动惯量乘 1/{n * n:.0f}"),
                 T("Two gear wheels drawn as their pitch circles, seen along the shafts; the small wheel sits on the motor shaft, the large one on the load shaft",
                   "两个齿轮画成节圆，沿轴向看；小齿轮在电机轴上，大齿轮在负载轴上"),
                 T(f"Two circles that touch: a small wheel on the motor shaft and a wheel of {n:.0f} times its radius on the load shaft, turning in "
                   f"opposite senses. Beside them five lines of text: the load shaft turns at the motor speed divided by n; a load torque counts "
                   f"as the torque divided by n at the motor shaft; a load inertia counts as the inertia divided by n squared; the motor accelerates "
                   f"its own inertia plus that; here n is {n:.0f}.",
                   f"两个相切的圆：电机轴上的小齿轮，以及负载轴上半径为其 {n:.0f} 倍的大齿轮，两者转向相反。旁边有五行文字：负载轴的转速是电机转速除以 n；"
                   f"负载转矩折算到电机轴要除以 n；负载的转动惯量要除以 n 的平方；电机要加速的是自身的转动惯量加上这一项；这里 n 为 {n:.0f}。"))
    x0 = 40.0 + small if wide else 110.0
    y0 = 12.0 + big
    xb = x0 + small + big
    fig.circle(x0, y0, small, "s1 thick")
    fig.circle(xb, y0, big, "s2 thick")
    fig.node(x0, y0)
    fig.node(xb, y0)
    turn(fig, x0, y0, small * 0.62, 200.0, -20.0, "s1")
    turn(fig, xb, y0, big * 0.5, -20.0, 200.0, "s2")
    fig.text(x0, y0 - small - units(6), T("motor", "电机"), "s", "middle")
    fig.text(xb, y0 + big * 0.5 + size("small") * 1.6, T("load", "负载"), "s", "middle")
    omega, tl, jl, jm = sym("\u03c9"), sym("T", "L"), sym("J", "L"), sym("J", "M")
    rows = [T("Load shaft: speed ", "负载轴：转速 ") + f"{omega} / {sym('n')}",
            T("Load torque at the motor: ", "负载转矩折算到电机轴：") + f"{tl} / {sym('n')}",
            T("Load inertia at the motor: ", "负载转动惯量折算到电机轴：") + f"{jl} / {sym('n')}\u00b2",
            T("The motor accelerates: ", "电机要加速的转动惯量：") + f"{jm} + {jl} / {sym('n')}\u00b2",
            T("Here ", "这里 ") + f"{sym('n')} = {n:.0f}"]
    tx, ty = (xb + big + 16.0, y0 - 2.2 * line()) if wide else (6.0, y0 + big + 1.6 * line())
    for k, row in enumerate(rows):
        fig.text(tx, ty + k * line(1.4), row, "", raw=True)
    return fig


FIGURES = {
    "md06-drive": fig_drive,
    "md06-start": fig_start,
    "md06-loads": fig_loads,
    "md06-point": fig_point,
    "md06-quadrants": fig_quadrants,
    "md06-stop": fig_stop,
    "md06-gear": fig_gear,
}

INTERACTIVE = {
    "md06-start": {
        "parameter": {"id": "current-limit", "kind": "range", "label": lambda: T("Current limit of the drive", "驱动器的电流限值")},
        "steps": tuple(float(x) for x in lab.LIMITS), "default": lab.drive.DC_CURRENT, "frame": fig_start, "describe": start_step,
    },
}
