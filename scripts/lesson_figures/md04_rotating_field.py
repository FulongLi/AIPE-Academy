"""Figures of the lesson windings-mmf-and-the-rotating-field (md04-*), drawn from labs/machines-and-drives/md_rotating_field.py.

Sketches of a stator seen along the shaft with its three windings (plain geometry), curves against the angle round the
air gap (the MMF of one coil and of one phase; the three contributions and their sum, md04-field, which can be stepped
through on the website), the poles of the two AC machines of the course drive, the field with two phases swapped, and
one diagram of the contributions as arrows that add up (the phasor kit). Original drawings: nothing here is traced or
redrawn from a book, paper, datasheet or website. Every number is computed by the lab.
"""
from __future__ import annotations

import cmath
import functools
import math

import md_rotating_field as lab
from _md_sketches import arc, conductor
from figure_tools import DEGREE, MINUS, Figure, PhasorDiagram, Plot, T, both, narrow, num, size, sym, units, v

OUT = "assets/machines-and-drives/machine-fundamentals"
PREFIX = "md04-"
PHASES = ("a", "b", "c")
COLOURS = ("s1", "s2", "s3")
OMEGA_T = sym("ω") + sym("t")


@functools.lru_cache(maxsize=None)
def R() -> dict:
    return lab.analyse()


def line(factor: float = 1.5) -> float:
    return size("text") * factor


def deg(value: float) -> str:
    return f"{value + 0.0:.0f}{DEGREE}"


def rel(value: float, sign: bool = True) -> str:
    """A relative size with two decimals; a value that rounds to zero carries no sign."""
    return num(value + 0.0 if abs(value) >= 0.005 else 0.0, 2, sign=sign and abs(value) >= 0.005)


def at(cx: float, cy: float, radius: float, angle_deg: float) -> tuple[float, float]:
    """A point on the page at an angle counted anticlockwise from the right (y on the page runs downwards)."""
    return cx + radius * math.cos(math.radians(angle_deg)), cy - radius * math.sin(math.radians(angle_deg))


def turning(fig: Figure, cx: float, cy: float, radius: float, start: float, end: float, cls: str = "s4", fill: str = "s4f") -> None:
    """An arc with an arrow head at its end: the direction in which something turns."""
    arc(fig, cx, cy, radius, start, end - (4.0 if end > start else -4.0), f"{cls} thin")
    x1, y1 = at(cx, cy, radius, end - (5.0 if end > start else -5.0))
    x2, y2 = at(cx, cy, radius, end)
    fig.arrow(x1, y1, x2, y2, f"{cls} thin", fill, units(6))


def stator(fig: Figure, cx: float, cy: float, radius: float, three: tuple[float, float, float] | None = None, field: float | None = None,
           names: bool = True, turn: int = 0, ghosts: tuple[float, ...] = ()) -> None:
    """A stator seen along the shaft with one coil for each of its three windings.

    The axis of phase a points to the right, those of b and c lie 120 and 240 degrees further anticlockwise. A coil
    whose current is positive carries it towards the viewer in the side a quarter turn ahead of its axis and away in
    the opposite side, so that its field points along its axis. `three` gives the currents at an instant (a side
    without current is an empty circle); without it every current is drawn positive. `field` is the angle at which
    the arrow of the field is drawn, `turn` the direction of the arrow outside the stator that says which way the
    field turns, `ghosts` earlier places of the field."""
    fig.circle(cx, cy, radius, "ink thin")
    fig.circle(cx, cy, radius * 0.72, "ink thin")
    fig.circle(cx, cy, radius * 0.64, "neutral f")
    small = max(radius * 0.085, units(4.5))
    for k, (name, colour) in enumerate(zip(PHASES, COLOURS)):
        axis = k * lab.SPACING
        x, y = at(cx, cy, radius * 1.1, axis)
        fig.line(cx, cy, x, y, f"{colour} thin dash")
        if names:
            x, y = at(cx, cy, radius * 1.1 + size("small") * 0.75, axis)
            fig.text(x, y + size("small") * 0.35, name, "s", "middle")
        current = 1.0 if three is None else three[k]
        for side, towards in ((axis + 90.0, current > 0.0), (axis - 90.0, current < 0.0)):
            x, y = at(cx, cy, radius * 0.86, side)
            if abs(current) < 1e-9:
                fig.circle(x, y, small, f"{colour} white")
            else:
                conductor(fig, x, y, small, towards, colour)
    for ghost in ghosts:
        x, y = at(cx, cy, radius * 0.52, ghost)
        fig.arrow(cx, cy, x, y, "sec thin dash", "secf", units(6))
    if field is not None:
        x1, y1 = at(cx, cy, radius * 0.3, field + 180.0)
        x2, y2 = at(cx, cy, radius * 0.56, field)
        fig.arrow(x1, y1, x2, y2, "s4 thick", "s4f")
    if turn:
        turning(fig, cx, cy, radius * 1.2, turn * 14.0, turn * 104.0)


# ---- figure 1: the key picture
def fig_stator() -> Figure:
    d = R()
    row, spacing = d["instant"], v(d["inputs"]["spacing_of_the_windings"])
    three = (v(row["current_a"]), v(row["current_b"]), v(row["current_c"]))
    fig = Figure(214.0 if not narrow() else 500.0,
                 T("Three windings that stand still and three currents out of step make one field that turns",
                   "三个静止的绕组通入三个依次错开的电流，合成一个旋转的磁场"),
                 T(f"A stator seen along the shaft, each winding drawn as one coil, at the instant {"ωt"} = {deg(v(row['angle']))}; "
                   f"a dot is current towards the viewer at this instant, a cross current away: they show the current, not the sense of the winding",
                   f"沿转轴方向看定子，每个绕组画成一个线圈，时刻 {"ωt"} = {deg(v(row['angle']))}；圆点表示此刻电流流向读者，叉号表示流离读者："
                   f"它们表示的是电流的方向，不是绕组的绕向"),
                 T(f"A sketch seen along the shaft: a ring for the stator round a rotor. Three dashed lines from the centre are the axes of "
                   f"the windings a, b and c, {spacing:.0f} degrees apart. Each winding is drawn as one coil with its two sides in the stator, "
                   f"a quarter turn from its axis. At this instant the currents are {rel(three[0])}, {rel(three[1])} and {rel(three[2])} of their peak, "
                   f"so the sides that carry current towards the viewer lie together on one half of the stator and those that carry it away on "
                   f"the other. A thick arrow through the centre is the field they make together; it points at {deg(v(row['peak_at']))} and a "
                   f"curved arrow outside the stator shows that it turns anticlockwise.",
                   f"沿转轴方向看的示意图：定子画成包着转子的圆环。从圆心出发的三条虚线是 a、b、c 三个绕组的轴线，彼此相隔 {spacing:.0f}°。"
                   f"每个绕组画成一个线圈，它的两条边在定子上，与轴线相差四分之一周。此刻三相电流分别是峰值的 {rel(three[0])}、{rel(three[1])} 和 {rel(three[2])}，"
                   f"因此电流流向读者的各边聚在定子的一侧，流离读者的各边聚在另一侧。穿过圆心的粗箭头是它们合成的磁场，指向 {deg(v(row['peak_at']))}，"
                   f"定子外侧的弯箭头表示它逆时针旋转。"))
    cx, cy, radius = (112.0, 108.0, 74.0) if not narrow() else (220.0, 152.0, 118.0)
    stator(fig, cx, cy, radius, three, v(row["peak_at"]), turn=1)
    x, y = (236.0, 50.0) if not narrow() else (8.0, 318.0)
    rows = [(T("Windings: fixed in the stator,", "绕组：固定在定子上，"), ""),
            (T(f"their axes {spacing:.0f}{DEGREE} apart", f"轴线彼此相隔 {spacing:.0f}{DEGREE}"), "s secf"),
            (T("Currents now, of their peak:", "此刻各相电流与峰值之比："), ""),
            (f"a {rel(three[0])},  b {rel(three[1])},  c {rel(three[2])}", "s secf"),
            (T(f"Field: points at {deg(v(row['peak_at']))} now", f"磁场：此刻指向 {deg(v(row['peak_at']))}"), ""),
            (T("and turns with the currents", "并随电流一起旋转"), "s secf")]
    for k, (text, cls) in enumerate(rows):
        fig.text(x, y, text, cls)
        y += line(1.3 if k % 2 == 0 else 2.0)
    return fig


# ---- figure 2: the MMF of one coil and of one phase
def staircase(coils: int) -> list[tuple[float, float]]:
    """The MMF of `coils` coils side by side from -180 to 180 degrees, with upright edges."""
    edges = sorted({-180.0, 180.0} | {side + offset for offset in lab.coil_offsets(coils) for side in (-90.0, 90.0)})
    points = []
    for left, right in zip(edges, edges[1:]):
        value = lab.winding_wave((left + right) / 2.0, coils)
        points += [(left, value), (right, value)]
    return points


def fig_mmf() -> Figure:
    d = R()
    one, many = d["coil"], d["winding"]
    coils = many["coils"]
    share = lambda block, h: 100.0 * v(next(row for row in block["harmonics"] if row["harmonic"] == h)["share_of_fundamental"])
    fifth, third = (lambda block: share(block, 5)), (lambda block: share(block, 3))
    step = deg(v(many["step"]))
    fig = Figure(320.0, T("One coil makes a square wave round the air gap; a few coils side by side come closer to a sine",
                          "一个线圈沿气隙产生方波；几个线圈并排，就更接近正弦"),
                 T(f"MMF against the angle round the air gap, counted from the axis of the winding, in units of the height of the wave. "
                   f"Above: one coil. Below: {coils} coils side by side, {step} apart",
                   f"磁动势随气隙圆周角度的变化，角度从绕组轴线算起，磁动势以波的高度为 1。上：一个线圈。下：{coils} 个线圈并排，彼此相隔 {step}"),
                 T(f"Two plots over one turn of the air gap, from minus 180 to plus 180 degrees. Above, the MMF of one coil: plus 1 within 90 "
                   f"degrees of its axis and minus 1 elsewhere, a square wave. A dashed cosine is its fundamental, with a peak of "
                   f"{v(one['fundamental']):.2f}. Below, {coils} coils side by side, {v(many['step']):.0f} degrees apart: the wave climbs in "
                   f"{coils} steps on each side and lies closer to its dashed fundamental, whose peak is {v(many['fundamental']):.2f}. The "
                   f"fifth harmonic is {fifth(one):.0f} % of the fundamental for one coil and {fifth(many):.1f} % for {coils} coils, the third "
                   f"harmonic {third(one):.0f} % and {third(many):.0f} %. A note says that with balanced currents the third harmonics of the "
                   f"three phases cancel in their sum.",
                   f"气隙一周（{MINUS}180° 到 +180°）内的两幅曲线。上图是一个线圈的磁动势：在轴线两侧 90° 以内为 +1，其余为 {MINUS}1，是方波；"
                   f"虚线余弦是它的基波，峰值 {v(one['fundamental']):.2f}。下图是 {coils} 个线圈并排，彼此相隔 {v(many['step']):.0f}°："
                   f"波形每侧分 {coils} 级上升，更贴近虚线所示的基波，基波峰值 {v(many['fundamental']):.2f}。"
                   f"五次谐波占基波的比例，一个线圈时为 {fifth(one):.0f} %，{coils} 个线圈时为 {fifth(many):.1f} %；三次谐波分别为 {third(one):.0f} % 和 {third(many):.0f} %。"
                   f"图下的说明指出：电流对称时，三相的三次谐波在合成中互相抵消。"))
    ticks = [-180.0, -90.0, 0.0, 90.0, 180.0]
    labels = [num(x, 0) + DEGREE for x in ticks]
    for k, (block, count) in enumerate(((one, 1), (many, coils))):
        plot = Plot(fig, 46, 22 + k * (154 if narrow() else 140), 372, 100, (-180.0, 180.0), (-1.5, 1.5))
        plot.grid([-1.0, 0.0, 1.0], [num(-1.0, 0), "0", "1"])
        for x in ticks:
            fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
        peak = v(block["fundamental"])
        plot.curve([(a, peak * math.cos(math.radians(a))) for a in range(-180, 181, 3)], "sec dash")
        plot.curve(staircase(count), "s1 thick")
        plot.marker(0.0, peak, "secf")
        plot.label(0.0, peak, num(peak, 2), "start", units(8), -units(3))
        fig.text(plot.x, plot.y - units(5), T("one coil", "一个线圈") if count == 1 else T(f"{count} coils side by side", f"{count} 个线圈并排"), "s secf")
        if k == 1:
            plot.xticks(ticks, labels)
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("MMF of the winding", "绕组的磁动势")), ("dash", "sec", T("its fundamental", "它的基波"))])
    fig.note(T(f"The {coils} coils are {step} apart. Share of the fundamental, one coil and {coils} coils: "
               f"third harmonic {third(one):.0f} % and {third(many):.0f} %, fifth harmonic {fifth(one):.0f} % and {fifth(many):.1f} %.",
               f"{coils} 个线圈彼此相隔 {step}。占基波的比例，一个线圈和 {coils} 个线圈依次为："
               f"三次谐波 {third(one):.0f} % 和 {third(many):.0f} %，五次谐波 {fifth(one):.0f} % 和 {fifth(many):.1f} %。"))
    fig.note(T("The third harmonic remains in one phase; with balanced currents those of the three phases cancel in their sum.",
               "三次谐波在一相中仍然存在；电流对称时，三相的三次谐波在合成中互相抵消。"))
    return fig


# ---- figure 3 (interactive): the three contributions and their sum at an instant
def time_row(angle: float) -> dict:
    return next(row for row in R()["against_time"] if abs(v(row["angle"]) - angle) < 1e-9)


def fig_field(angle: float = lab.DEFAULT_ANGLE) -> Figure:
    row = time_row(angle)
    three = (v(row["current_a"]), v(row["current_b"]), v(row["current_c"]))
    amplitude, place = v(row["size"]), v(row["peak_at"])
    x, y = (186.0, 34.0) if not narrow() else (8.0, 272.0)
    top = 156.0 if not narrow() else y + 4 * line() + size("small") * 2.6
    tall = 118.0 if not narrow() else 190.0
    fig = Figure(top + tall + line(1.0) + size("small") * 2.2,
                 T("Each phase makes a wave that stands still and pulsates; their sum keeps its size and moves round the air gap",
                   "每一相的磁动势原地脉振；三相之和大小不变，沿气隙移动"),
                 T("Fundamental of the MMF of each phase and their sum against the angle round the air gap, in electrical degrees from "
                   "the axis of phase a; the peak of one phase is 1",
                   "各相磁动势的基波及其合成随气隙圆周角度的变化，角度为电角度，从 a 相轴线算起；一相的峰值为 1"),
                 T(f"Drawn at the instant omega t = {deg(angle)}. Above, a sketch of the stator with its three windings: the currents are "
                   f"{rel(three[0])}, {rel(three[1])} and {rel(three[2])} of their peak, and a thick arrow shows the field pointing at {deg(place)}. "
                   f"A side without current is an empty circle. Lines of text give these values. Below, a plot over one turn of the air gap: three cosines that stand at the axes of their "
                   f"windings, 0, 120 and 240 degrees, each as large as the current of its phase is now, and their sum, a cosine of size "
                   f"{rel(amplitude, False)} whose peak is marked at {deg(place)}.",
                   f"图中时刻为 ωt = {deg(angle)}。上方是定子及三个绕组的示意图：三相电流分别是峰值的 {rel(three[0])}、{rel(three[1])} 和 {rel(three[2])}，"
                   f"粗箭头表示磁场指向 {deg(place)}，没有电流的线圈边画成空心圆，旁边的文字给出这些数值。下方是气隙一周内的曲线：三条余弦分别固定在各自绕组的轴线 0°、120° 和 240° 上，"
                   f"大小等于该相此刻的电流；它们的和是幅值 {rel(amplitude, False)} 的余弦，峰值标在 {deg(place)} 处。"),
                 fixed=True)
    cx, cy, radius = (84.0, 78.0, 58.0) if not narrow() else (220.0, 126.0, 104.0)
    stator(fig, cx, cy, radius, three, place)
    fig.text(x, y, T("Instant: ", "时刻：") + OMEGA_T + f" = {deg(angle)}", raw=True)
    for k, name in enumerate(PHASES):
        fig.text(x, y + (k + 1) * line(), T(f"Current of phase {name}: ", f"{name} 相电流：") + rel(three[k]))
    fig.text(x, y + 4 * line(), T("Sum: size ", "合成：幅值 ") + rel(amplitude, False))
    fig.text(x, y + 5 * line(), T("Its peak is at ", "峰值位于 ") + deg(place))
    plot = Plot(fig, 46, top + line(1.0), 372, tall, (0.0, 360.0), (-1.75, 1.75))
    plot.grid([-1.5, -1.0, 0.0, 1.0, 1.5], [num(-1.5, 1), num(-1.0, 0), "0", "1", "1.5"])
    ticks = [0.0, 90.0, 180.0, 270.0, 360.0]
    for t in ticks:
        fig.line(plot.px(t), plot.y, plot.px(t), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, [deg(t) for t in ticks])
    thetas = range(0, 361, 3)
    for k, colour in enumerate(COLOURS):
        plot.curve([(t, lab.contribution(k, three[k], t)) for t in thetas], colour)
    plot.curve([(t, lab.total(three, t)) for t in thetas], "s4 thick")
    fig.line(plot.px(place), plot.py(0.0), plot.px(place), plot.py(amplitude), "s4 thin dash")
    plot.marker(place, amplitude, "s4f")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", colour, T(f"phase {name}", f"{name} 相")) for name, colour in zip(PHASES, COLOURS)] + [("line", "s4", T("sum", "合成"))])
    fig.note(T("In the sketch a dot is current towards the viewer at this instant, a cross current away, an empty circle no current: "
               "the marks show the current, not the sense of the winding.",
               "示意图中，圆点表示此刻电流流向读者，叉号表示流离读者，空心圆表示此刻该相电流为零：这些标记表示电流的方向，不是绕组的绕向。"))
    return fig


def field_step(angle: float) -> dict:
    row = time_row(angle)
    three = (v(row["current_a"]), v(row["current_b"]), v(row["current_c"]))
    return {
        "number": angle,
        "value": both(lambda: deg(angle)),
        "alt": both(lambda: T(
            f"At omega t = {deg(angle)} the currents of the three phases are {rel(three[0])}, {rel(three[1])} and {rel(three[2])} of their peak. "
            f"The sum of the three waves has the size {rel(v(row['size']), False)} and its peak is at {deg(v(row['peak_at']))} round the air gap.",
            f"ωt = {deg(angle)} 时，三相电流分别是峰值的 {rel(three[0])}、{rel(three[1])} 和 {rel(three[2])}。"
            f"三个波之和的幅值为 {rel(v(row['size']), False)}，峰值位于气隙圆周的 {deg(v(row['peak_at']))} 处。")),
        "readouts": [
            {"label": both(lambda: T("Current of phase a, of its peak", "a 相电流（以峰值为 1）")), "value": both(lambda: rel(three[0]))},
            {"label": both(lambda: T("Size of the sum", "合成磁动势的幅值")), "value": both(lambda: rel(v(row["size"]), False))},
            {"label": both(lambda: T("Peak of the sum at", "合成磁动势峰值的位置")), "value": both(lambda: deg(v(row["peak_at"])))},
        ],
    }


# ---- figure 4: pole pairs and synchronous speed
def poles(fig: Figure, cx: float, cy: float, radius: float, pairs: int) -> None:
    """The field round the air gap as a ring of alternating poles, with the arc it moves through in one period."""
    inner, pitch = radius * 0.62, 180.0 / pairs
    for k in range(2 * pairs):
        start = k * pitch - pitch / 2.0
        outer_arc = [at(cx, cy, radius, start + pitch * s / 12.0) for s in range(13)]
        inner_arc = [at(cx, cy, inner, start + pitch * (12 - s) / 12.0) for s in range(13)]
        fig.polygon(outer_arc + inner_arc, "t1" if k % 2 == 0 else "t2")
        x, y = at(cx, cy, (radius + inner) / 2.0, k * pitch)
        fig.text(x, y + size("small") * 0.35, "N" if k % 2 == 0 else "S", "s", "middle")
    fig.circle(cx, cy, radius, "ink thin")
    fig.circle(cx, cy, inner, "ink thin")
    turning(fig, cx, cy, radius + units(9), 0.0, 2.0 * pitch)
    for angle in (0.0, 2.0 * pitch):
        x1, y1 = at(cx, cy, radius + units(3), angle)
        x2, y2 = at(cx, cy, radius + units(15), angle)
        fig.line(x1, y1, x2, y2, "s4 thin")
    x, y = at(cx, cy, radius + units(14), pitch)
    fig.see(y - size("text") * 3.0)   # room between the subtitle and the label of the arc
    if pairs == 2:      # the middle of the arc is at the top
        fig.text(x, y - units(2), deg(2.0 * pitch), "s", "middle")
    else:
        fig.text(x + units(2), y, deg(2.0 * pitch), "s", "start")


def fig_speed() -> Figure:
    m = R()["machines"]
    rows = (m["induction"], m["permanent_magnet"])
    names = (T("Induction machine", "感应电机"), T("Permanent-magnet machine", "永磁电机"))
    fig = Figure(262.0 if not narrow() else 800.0,
                 T("In one period the field moves on by one pair of poles: at the same frequency, more poles mean a slower field",
                   "每个周期磁场前进一对极：频率相同时，极数越多，磁场转得越慢"),
                 T("The poles of the field round the air gap of the two AC machines of the course drive, and the arc the field moves through in one period",
                   "课程传动系统两台交流电机气隙圆周上的磁极，以及磁场在一个周期内转过的弧"),
                 T(f"Two rings seen along the shaft, each divided into poles marked N and S in turn. The left ring has {rows[0]['poles']} poles, "
                   f"the right ring {rows[1]['poles']}. An arrow round each ring shows how far the field moves in one period: from one north "
                   f"pole to the next, {v(rows[0]['stator_angle_per_period']):.0f} degrees of the stator at the left and "
                   f"{v(rows[1]['stator_angle_per_period']):.0f} degrees at the right. Text below gives the supply frequency and the synchronous "
                   f"speed: {v(rows[0]['frequency']):.0f} Hz and {v(rows[0]['synchronous_speed']):.0f} rpm at the left, "
                   f"{v(rows[1]['frequency']):.0f} Hz and {v(rows[1]['synchronous_speed']):.0f} rpm at the right. A note says that the machine "
                   f"at the right is fed with {v(rows[1]['frequency']) / v(rows[0]['frequency']):.0f} times the frequency.",
                   f"沿转轴方向看的两个圆环，各自分成依次标着 N 和 S 的磁极。左环有 {rows[0]['poles']} 个极，右环有 {rows[1]['poles']} 个极。"
                   f"环外的箭头表示磁场在一个周期内转过多远：从一个 N 极到下一个 N 极，左边是定子圆周的 {v(rows[0]['stator_angle_per_period']):.0f}°，"
                   f"右边是 {v(rows[1]['stator_angle_per_period']):.0f}°。下方的文字给出电源频率和同步转速："
                   f"左边 {v(rows[0]['frequency']):.0f} Hz、{v(rows[0]['synchronous_speed']):.0f} rpm，右边 {v(rows[1]['frequency']):.0f} Hz、{v(rows[1]['synchronous_speed']):.0f} rpm。"
                   f"图下的说明指出：右边电机的供电频率是左边的 {v(rows[1]['frequency']) / v(rows[0]['frequency']):.0f} 倍。"))
    ratio = v(rows[1]["frequency"]) / v(rows[0]["frequency"])
    radius = 58.0 if not narrow() else 96.0
    for k, (row, name) in enumerate(zip(rows, names)):
        cx, cy = (112.0 + k * 216.0, 92.0) if not narrow() else (220.0, 160.0 + k * 370.0)
        poles(fig, cx, cy, radius, row["pole_pairs"])
        x, y = (cx - 96.0, cy + radius + units(15) + line(1.5)) if not narrow() else (8.0, cy + radius + units(15) + line(1.4))
        texts = [(name, ""),
                 (T(f"{row['pole_pairs']} pole pairs ({row['poles']} poles), {v(row['frequency']):.0f} Hz",
                    f"{row['pole_pairs']} 对极，即 {row['poles']} 个极，{v(row['frequency']):.0f} Hz"), "s secf"),
                 (T(f"One period, {1e3 * v(row['period']):.0f} ms: {deg(v(row['stator_angle_per_period']))} of the stator",
                    f"一个周期 {1e3 * v(row['period']):.0f} ms：转过定子的 {deg(v(row['stator_angle_per_period']))}"), "s secf"),
                 (T(f"Synchronous speed: {v(row['synchronous_speed']):.0f} rpm", f"同步转速：{v(row['synchronous_speed']):.0f} rpm"), "")]
        for text, cls in texts:
            fig.text(x, y, text, cls)
            y += line(1.35)
    fig.cursor = size("small") * 0.5
    fig.note(T(f"The permanent-magnet machine has twice the poles but is fed with {ratio:.0f} times the frequency, "
               f"so its field turns faster, not slower.",
               f"永磁电机的极数是感应电机的两倍，但供电频率是它的 {ratio:.0f} 倍，所以磁场反而转得更快。"))
    return fig


# ---- figure 5: two phases swapped
def fig_reversal() -> Figure:
    d = R()
    row, machine = d["instant"], d["machines"]["induction"]
    angle = v(row["angle"])
    cases = ((lab.currents(angle), v(row["peak_at"]), 1, T("Supply a, b, c", "电源按 a、b、c 接入"), v(machine["synchronous_speed"])),
             (lab.currents(angle, swapped=True), v(row["peak_at_swapped"]), -1, T("b and c swapped", "b、c 两相对调"), v(machine["synchronous_speed_swapped"])))
    fig = Figure(262.0 if not narrow() else 800.0,
                 T("Swap any two of the three supply leads and the field turns the other way",
                   "把三根电源线中的任意两根对调，磁场就反向旋转"),
                 T(f"The stator at the instant {"ωt"} = {deg(angle)} with the supply as it was and with the currents of b and c exchanged; "
                   f"dashed arrows show where the field was at {deg(0.0)} and at {deg(angle / 2.0)}",
                   f"时刻 {"ωt"} = {deg(angle)} 的定子：电源接法不变，以及 b、c 两相电流对调；虚线箭头表示 {deg(0.0)} 和 {deg(angle / 2.0)} 时磁场的位置"),
                 T(f"Two sketches of the same stator at the same instant. At the left the windings a, b and c carry the currents "
                   f"{rel(cases[0][0][0])}, {rel(cases[0][0][1])} and {rel(cases[0][0][2])}: the field points at {deg(cases[0][1])} and has come there "
                   f"anticlockwise from 0 degrees. At the right the currents of b and c are exchanged, {rel(cases[1][0][1])} and {rel(cases[1][0][2])}: "
                   f"the field points at {deg(cases[1][1])} and has come there clockwise. Text below gives the speed of the field of the induction "
                   f"machine of the course drive: {num(cases[0][4], 0, sign=True)} rpm and {num(cases[1][4], 0, sign=True)} rpm.",
                   f"同一定子在同一时刻的两幅示意图。左图中 a、b、c 三个绕组的电流分别为 {rel(cases[0][0][0])}、{rel(cases[0][0][1])} 和 {rel(cases[0][0][2])}："
                   f"磁场指向 {deg(cases[0][1])}，是从 0° 逆时针转过来的。右图中 b、c 两相的电流对调，分别为 {rel(cases[1][0][1])} 和 {rel(cases[1][0][2])}："
                   f"磁场指向 {deg(cases[1][1])}，是顺时针转过来的。下方的文字给出课程传动系统感应电机的磁场转速："
                   f"{num(cases[0][4], 0, sign=True)} rpm 和 {num(cases[1][4], 0, sign=True)} rpm。"))
    radius = 62.0 if not narrow() else 104.0
    for k, (three, place, turn, name, speed) in enumerate(cases):
        cx, cy = (112.0 + k * 216.0, 92.0) if not narrow() else (220.0, 136.0 + k * 384.0)
        stator(fig, cx, cy, radius, three, place, turn=turn, ghosts=(0.0, turn * angle / 2.0))
        x, y = (cx - 96.0, cy + radius * 1.2 + line(1.5)) if not narrow() else (8.0, cy + radius * 1.2 + line(1.5))
        texts = [(name, ""),
                 (f"a {rel(three[0])},  b {rel(three[1])},  c {rel(three[2])}", "s secf"),
                 (T(f"Field at {deg(place)}, turning ", f"磁场位于 {deg(place)}，") + (T("anticlockwise", "逆时针旋转") if turn > 0 else T("clockwise", "顺时针旋转")), "s secf"),
                 (T("Induction machine: ", "感应电机：") + num(speed, 0, "rpm", sign=True), "")]
        for text, cls in texts:
            fig.text(x, y, text, cls)
            y += line(1.35)
    return fig


# ---- figure 6: the space vector
def fig_vector() -> Figure:
    s = R()["space_vector"]
    three = (v(s["current_a"]), v(s["current_b"]), v(s["current_c"]))
    angle, amplitude, length = v(s["angle"]), v(s["size"]), v(s["vector_length"])
    fig = Figure(214.0 if not narrow() else 430.0,
                 T("The space vector of the three currents points where the peak of the field is",
                   "三相电流的空间矢量，指向磁场峰值所在的位置"),
                 T(f"The contribution of each phase as an arrow along the axis of its winding, at the instant {"ωt"} = {deg(angle)}; "
                   f"the peak of one phase is 1",
                   f"时刻 {"ωt"} = {deg(angle)}：每一相的贡献画成沿其绕组轴线的箭头；一相的峰值为 1"),
                 T(f"A diagram of arrows that add up, at the instant omega t = {deg(angle)}. The contribution of phase a, {rel(three[0])}, lies "
                   f"along the axis of winding a, to the right. On its tip stands that of phase b, {rel(three[1])} along an axis 120 degrees "
                   f"further round, and on that the contribution of phase c: its current is {rel(three[2])}, so its arrow points against the axis "
                   f"of winding c. A fourth arrow from the origin closes the chain: the sum, of length {rel(amplitude, False)} at {deg(v(s['peak_at']))} "
                   f"from the axis of phase a. Text beside the diagram says that the space vector of the currents has the length "
                   f"{rel(length, False)} and the same angle.",
                   f"时刻 ωt = {deg(angle)} 的箭头相加图。a 相的贡献 {rel(three[0])} 沿 a 相绕组的轴线，指向右方。它的箭头尖上接着 b 相的贡献 {rel(three[1])}，"
                   f"方向沿再转过 120° 的轴线；其后是 c 相的贡献：c 相电流为 {rel(three[2])}，所以箭头与 c 相绕组的轴线反向。"
                   f"从原点出发的第四个箭头把这条链闭合：它是三者之和，长度 {rel(amplitude, False)}，与 a 相轴线成 {deg(v(s['peak_at']))}。"
                   f"图旁的文字说明：电流空间矢量的长度为 {rel(length, False)}，角度相同。"))
    box = (16.0, 8.0, 236.0, 196.0) if not narrow() else (16.0, 8.0, 408.0, 250.0)
    diagram = PhasorDiagram(fig, *box)
    a = diagram.phasor(cmath.rect(three[0], 0.0), sym("F", "a"), "field", cls="s1")
    b = diagram.phasor(cmath.rect(three[1], math.radians(lab.SPACING)), sym("F", "b"), "field", cls="s2", on=a)
    diagram.phasor(cmath.rect(three[2], math.radians(2.0 * lab.SPACING)), sym("F", "c"), "field", cls="s3", on=b)
    total = diagram.phasor(cmath.rect(amplitude, math.radians(v(s["peak_at"]))), sym("F"), "field", cls="s4")
    diagram.axis(T("axis of phase a", "a 相轴线"))
    diagram.angle(a, total, OMEGA_T)
    diagram.draw()
    x, y = (268.0, 40.0) if not narrow() else (8.0, 278.0)
    rows = [(T("Currents, of their peak:", "各相电流与峰值之比："), ""),
            (f"a {rel(three[0])},  b {rel(three[1])},  c {rel(three[2])}", "s secf"),
            (T("Sum of the three arrows:", "三个箭头之和："), ""),
            (T(f"length {rel(amplitude, False)}, at {deg(v(s['peak_at']))}", f"长度 {rel(amplitude, False)}，位于 {deg(v(s['peak_at']))}"), "s secf"),
            (T("Space vector of the currents:", "电流的空间矢量："), ""),
            (T(f"length {rel(length, False)}, at {deg(v(s['vector_angle']))}", f"长度 {rel(length, False)}，位于 {deg(v(s['vector_angle']))}"), "s secf")]
    for k, (text, cls) in enumerate(rows):
        fig.text(x, y, text, cls)
        y += line(1.3 if k % 2 == 0 else 2.0)
    return fig


FIGURES = {
    "md04-stator": fig_stator,
    "md04-mmf": fig_mmf,
    "md04-field": fig_field,
    "md04-speed": fig_speed,
    "md04-reversal": fig_reversal,
    "md04-vector": fig_vector,
}

INTERACTIVE = {
    "md04-field": {
        "parameter": {"id": "electrical-angle", "kind": "range", "label": lambda: T("Instant within one period", "一个周期内的时刻")},
        "steps": lab.STEPS, "default": lab.DEFAULT_ANGLE, "frame": fig_field, "describe": field_step,
    },
}
