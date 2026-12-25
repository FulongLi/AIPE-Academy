"""Draw the figures of the lesson on complex numbers as SVG, from the numbers its lab computes.

    complex-numbers-for-ac-circuits    k1-*   labs/foundations/complex_numbers.py

Every figure is written in English and Chinese, wide (720 px) and narrow (290 px), in the shared AIPE figure style
(scripts/figure_style.py). The figure of the turning arrow is interactive: one frame for every 30 degrees of a turn
and a manifest (docs/website-integration.md). Original drawings: arrows in a plane and curves, nothing traced or
redrawn from a book, paper or website.

    python scripts/build_complex_figures.py           write the figures, the frames and the manifest
    python scripts/build_complex_figures.py --check   fail if a committed file differs from the drawing code
"""
from __future__ import annotations

import functools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/foundations"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import complex_numbers as complex_lab  # noqa: E402
import lesson_figures as kit  # noqa: E402
from figure_style import Figure, size, sym, units  # noqa: E402
from lesson_figures import DEG, MINUS, T, v  # noqa: E402

OUT = "assets/foundations/complex-numbers"
DEFAULT_ANGLE = 60.0
UV = "V\u0332"  # the underlined V of a complex quantity, as the lesson writes it


@functools.lru_cache(maxsize=None)
def lab() -> dict:
    return complex_lab.analyse()


def num(value: float, digits: int) -> str:
    """A number as the lesson prints it, with a real minus sign."""
    return f"{value:.{digits}f}".replace("-", MINUS)


def polar(form: dict) -> tuple[float, float]:
    return v(form["polar"]["magnitude"]), v(form["polar"]["angle"])


def rect(form: dict) -> tuple[float, float]:
    return v(form["rectangular"]["horizontal"]), v(form["rectangular"]["vertical"])


def axes(fig: Figure, cx: float, cy: float, left: float, right: float, up: float, down: float) -> None:
    fig.line(cx - left, cy, cx + right, cy, "zero thin")
    fig.line(cx, cy - up, cx, cy + down, "zero thin")


def arc(fig: Figure, cx: float, cy: float, radius: float, start: float, end: float, cls: str = "sec thin") -> None:
    """A piece of a circle between two angles in degrees, counted anticlockwise from the right."""
    count = max(int(abs(end - start) / 3.0), 2)
    fig.polyline([(cx + radius * math.cos(math.radians(start + (end - start) * k / count)),
                   cy - radius * math.sin(math.radians(start + (end - start) * k / count))) for k in range(count + 1)], cls)


def at(cx: float, cy: float, scale: float, x: float, y: float) -> tuple[float, float]:
    """Canvas point of a number: the vertical part is drawn upwards."""
    return cx + scale * x, cy - scale * y


# ----------------------------------------------------------------------------- figure 1: one arrow, two descriptions

def fig_arrow() -> Figure:
    magnitude, angle = polar(lab()["second"])
    horizontal, vertical = rect(lab()["second"])
    fig = Figure(196, T("One arrow, two descriptions: a length and an angle, or two parts at right angles",
                        "一根箭头，两种描述：长度和角度，或者互相垂直的两个分量"),
                 T(f"The same arrow drawn twice: a voltage of {magnitude:.0f} V at {angle:.0f}{DEG}",
                   f"同一根箭头画了两次：{magnitude:.0f} V、角度 {angle:.0f}{DEG} 的电压"),
                 T(f"Two drawings of the same arrow from the origin of a plane. Left, it is described by its length of {magnitude:.0f} V "
                   f"and by the angle of {angle:.0f} degrees it makes with the horizontal axis. Right, it is described by a horizontal "
                   f"part of {horizontal:.1f} V and a vertical part of {vertical:.1f} V, which form a right triangle with the arrow.",
                   f"同一根从平面原点出发的箭头画了两次。左图用它的长度 {magnitude:.0f} V 和它与横轴的夹角 {angle:.0f}{DEG} 来描述。"
                   f"右图用水平分量 {horizontal:.1f} V 和垂直分量 {vertical:.1f} V 来描述，两个分量与箭头构成直角三角形。"))
    scale, base = 1.32, 150.0
    for k, cx in enumerate((48.0, 268.0)):
        axes(fig, cx, base, 12, 150, 132, 10)
        tip = at(cx, base, scale, horizontal, vertical)
        if k == 0:
            arc(fig, cx, base, 30, 0, angle)
            fig.text(cx + 36, base - 12, f"{angle:.0f}{DEG}", "s")
            fig.text((cx + tip[0]) / 2 + units(14), (base + tip[1]) / 2 + 6, f"{magnitude:.0f} V", "s")
        else:
            foot = at(cx, base, scale, horizontal, 0.0)
            fig.line(cx, base, foot[0], foot[1], "s2 thick")
            fig.line(foot[0], foot[1], tip[0], tip[1], "s3 thick")
            fig.text((cx + foot[0]) / 2, base + size("small") * 1.25, f"{horizontal:.1f} V", "s", "middle")
            fig.text(foot[0] + units(8), (base + tip[1]) / 2 + 4, f"{vertical:.1f} V", "s")
        fig.arrow(cx, base, tip[0], tip[1], "s1 thick", "s1f")
    fig.text(48 + 75, base + size("small") * 2.9, T("length and angle", "长度和角度"), "s secf", "middle")
    fig.text(268 + 75, base + size("small") * 2.9, T("two parts", "两个分量"), "s secf", "middle")
    return fig


# ----------------------------------------------------------------------------- figure 2: the quadrant of the arctangent

def fig_quadrants() -> Figure:
    q = lab()["quadrant"]
    x, y = v(q["number"]["horizontal"]), v(q["number"]["vertical"])
    length, wrong, right, mirror = v(q["magnitude"]), v(q["arctangent_of_the_ratio"]), v(q["angle"]), v(q["mirror_number_angle"])
    fig = Figure(196, T("The ratio of the two parts alone cannot tell an arrow from the opposite arrow",
                        "只看两个分量的比值，分不清一根箭头和与它反向的箭头"),
                 T(f"Three numbers of length {length:.0f} with their angles; plain numbers without a unit",
                   f"三个长度为 {length:.0f} 的数及其角度；纯数，没有单位"),
                 T(f"A plane with three arrows of length {length:.0f} from the origin. The arrow to 3 + j4 points up and to the right, at "
                   f"{mirror:.1f} degrees. The arrow to {MINUS}3 + j4 points up and to the left, at {right:.1f} degrees. A dashed arrow to "
                   f"3 {MINUS} j4 points down and to the right, at {num(wrong, 1)} degrees: it is the opposite of the second arrow, and its "
                   f"angle is what the arctangent of 4 divided by {MINUS}3 returns.",
                   f"平面上有三根从原点出发、长度为 {length:.0f} 的箭头。指向 3 + j4 的箭头朝右上方，角度 {mirror:.1f}{DEG}。指向 {MINUS}3 + j4 "
                   f"的箭头朝左上方，角度 {right:.1f}{DEG}。指向 3 {MINUS} j4 的虚线箭头朝右下方，角度 {num(wrong, 1)}{DEG}：它与第二根箭头方向相反，"
                   f"而 4 除以 {MINUS}3 的反正切给出的正是它的角度。"))
    cx, cy, scale = 220.0, 96.0, 16.0
    axes(fig, cx, cy, 110, 110, 84, 84)
    first, second, opposite = at(cx, cy, scale, -x, y), at(cx, cy, scale, x, y), at(cx, cy, scale, -x, -y)
    for tip in (first, second, opposite):
        fig.line(tip[0], tip[1], tip[0], cy, "sec dot")
    fig.arrow(cx, cy, opposite[0], opposite[1], "sec dash", "secf")
    fig.arrow(cx, cy, first[0], first[1], "s1 thick", "s1f")
    fig.arrow(cx, cy, second[0], second[1], "s2 thick", "s2f")
    line = size("small") * 1.3
    fig.text(first[0] + units(8), first[1] + 2, "3 + j4", "s")
    fig.text(first[0] + units(8), first[1] + 2 + line, T(f"{length:.0f} at {mirror:.1f}{DEG}", f"长度 {length:.0f}，{mirror:.1f}{DEG}"), "s secf")
    fig.text(second[0] - units(8), second[1] + 2, f"{MINUS}3 + j4", "s", "end")
    fig.text(second[0] - units(8), second[1] + 2 + line, T(f"{length:.0f} at {right:.1f}{DEG}", f"长度 {length:.0f}，{right:.1f}{DEG}"), "s secf", "end")
    fig.text(opposite[0] + units(8), opposite[1] - line + 4, f"3 {MINUS} j4", "s")
    fig.text(opposite[0] + units(8), opposite[1] + 4, T(f"{length:.0f} at {num(wrong, 1)}{DEG}", f"长度 {length:.0f}，{num(wrong, 1)}{DEG}"), "s secf")
    fig.note(T(f"The arctangent of 4/({MINUS}3) is {num(wrong, 1)}{DEG}, the angle of the dashed arrow. The arrow to {MINUS}3 + j4 is at {right:.1f}{DEG}.",
               f"4/({MINUS}3) 的反正切是 {num(wrong, 1)}{DEG}，即虚线箭头的角度。指向 {MINUS}3 + j4 的箭头在 {right:.1f}{DEG}。"))
    return fig


# ----------------------------------------------------------------------------- figure 3: adding head to tail

def fig_adding() -> Figure:
    d = lab()
    a, b, total = rect(d["first"]), rect(d["second"]), rect(d["sum"])
    (a_len, _), (b_len, b_angle), (sum_len, sum_angle) = polar(d["first"]), polar(d["second"]), polar(d["sum"])
    plain = v(d["sum"]["plain_sum_of_the_magnitudes"])
    fig = Figure(170, T("Arrows add head to tail: the horizontal parts add, and the vertical parts add",
                        "箭头首尾相接地相加：水平分量相加，垂直分量相加"),
                 T("Two voltages of one frequency and their sum, as RMS values in V", "两个同频率的电压及其和，有效值，单位 V"),
                 T(f"An arrow of {a_len:.1f} V lies along the horizontal axis. From its tip a second arrow of {b_len:.0f} V rises at "
                   f"{b_angle:.0f} degrees. A third arrow from the origin to the tip of the second is their sum: {sum_len:.0f} V at "
                   f"{sum_angle:.1f} degrees. Dashed lines show the parts of the sum, {total[0]:.1f} V horizontal and {total[1]:.1f} V vertical.",
                   f"一根 {a_len:.1f} V 的箭头沿横轴放置。从它的顶端出发，第二根 {b_len:.0f} V 的箭头以 {b_angle:.0f}{DEG} 向上。"
                   f"从原点到第二根箭头顶端的第三根箭头就是两者之和：{sum_len:.0f} V，角度 {sum_angle:.1f}{DEG}。"
                   f"虚线标出和的两个分量：水平 {total[0]:.1f} V，垂直 {total[1]:.1f} V。"))
    ox, oy, scale = 26.0, 132.0, 1.12
    p_a, p_sum, foot = at(ox, oy, scale, *a), at(ox, oy, scale, *total), at(ox, oy, scale, total[0], 0.0)
    fig.line(ox - 8, oy, foot[0] + 14, oy, "zero thin")
    fig.line(ox, oy + 8, ox, oy - 118, "zero thin")
    fig.line(p_a[0], oy, foot[0], oy, "sec dash")
    fig.line(foot[0], oy, p_sum[0], p_sum[1], "sec dash")
    fig.arrow(ox, oy, p_sum[0], p_sum[1], "s3 thick", "s3f")
    fig.arrow(ox, oy, p_a[0], p_a[1], "s1 thick", "s1f")
    fig.arrow(p_a[0], p_a[1], p_sum[0], p_sum[1], "s2 thick", "s2f")
    below = oy + size("small") * 1.25
    fig.text((ox + p_a[0]) / 2, below, f"{a_len:.1f} V", "s", "middle")
    fig.text((p_a[0] + foot[0]) / 2, below, f"{b[0]:.1f} V", "s", "middle")
    fig.text(foot[0] + units(8), (oy + p_sum[1]) / 2 + 4, f"{b[1]:.1f} V", "s")
    fig.text((ox + p_sum[0]) / 2 - 6, (oy + p_sum[1]) / 2 - units(9), f"{sum_len:.0f} V", "s", "end")
    fig.cursor = size("small") * 1.5
    fig.legend([("line", "s1", sym(UV, "1", T(f" = {a_len:.1f} V at 0{DEG}", f" = {a_len:.1f} V，0{DEG}"))),
                ("line", "s2", sym(UV, "2", T(f" = {b_len:.0f} V at {b_angle:.0f}{DEG}", f" = {b_len:.0f} V，{b_angle:.0f}{DEG}"))),
                ("line", "s3", T(f"sum = {sum_len:.0f} V at {sum_angle:.1f}{DEG}", f"和 = {sum_len:.0f} V，{sum_angle:.1f}{DEG}"))])
    fig.note(T(f"The lengths alone would add to {plain:.1f} V; the sum is shorter because the arrows point in different directions.",
               f"只把长度相加会得到 {plain:.1f} V；两根箭头方向不同，所以和要短一些。"))
    return fig


# ----------------------------------------------------------------------------- figure 4: multiplying by j

def fig_multiplying() -> Figure:
    d = lab()
    turned, twice = d["turned"]["by_j"], d["turned"]["by_j_twice"]
    (b_len, b_angle), (t_len, t_angle), (w_len, w_angle) = polar(d["second"]), polar(turned), polar(twice)
    quarter = v(turned["angle_added"])
    fig = Figure(200, T(f"Multiplying by j turns an arrow by {quarter:.0f}{DEG} and leaves its length alone",
                        f"乘以 j 就是把箭头转过 {quarter:.0f}{DEG}，长度不变"),
                 T(f"The voltage of {b_len:.0f} V at {b_angle:.0f}{DEG}, multiplied by j once and twice",
                   f"{b_len:.0f} V、{b_angle:.0f}{DEG} 的电压，乘以 j 一次和两次"),
                 T(f"Three arrows of the same length of {b_len:.0f} V from the origin, on a circle. The first is at {b_angle:.0f} degrees. "
                   f"The second, the first times j, is at {t_angle:.0f} degrees, a turn of {quarter:.0f} degrees anticlockwise. The third, "
                   f"the first times j twice, is at {num(w_angle, 0)} degrees and points exactly opposite to the first.",
                   f"圆上三根从原点出发、长度同为 {b_len:.0f} V 的箭头。第一根在 {b_angle:.0f}{DEG}。第二根是第一根乘以 j，在 {t_angle:.0f}{DEG}，"
                   f"逆时针转过了 {quarter:.0f}{DEG}。第三根是第一根乘以 j 两次，在 {num(w_angle, 0)}{DEG}，与第一根正好反向。"))
    cx, cy, scale = 220.0, 100.0, 0.8
    radius = scale * b_len
    fig.circle(cx, cy, radius, "grid thin")
    axes(fig, cx, cy, 104, 104, 92, 92)
    tips = [at(cx, cy, scale, *rect(form)) for form in (d["second"], turned, twice)]
    for start, cls, fill in ((b_angle, "s2", "s2f"), (t_angle, "s3", "s3f")):
        arc(fig, cx, cy, 32, start + 8, start + quarter - 14, f"{cls} thin")
        end = math.radians(start + quarter - 6)
        back = math.radians(start + quarter - 20)
        fig.arrow(cx + 32 * math.cos(back), cy - 32 * math.sin(back), cx + 32 * math.cos(end), cy - 32 * math.sin(end), f"{cls} thin", fill, units(6))
    for tip, cls in zip(tips, ("s1", "s2", "s3")):
        fig.arrow(cx, cy, tip[0], tip[1], f"{cls} thick", f"{cls}f")
    line = size("small") * 1.3
    fig.text(tips[0][0] + units(8), tips[0][1] + 2, sym(UV, "2"), "s", raw=True)
    fig.text(tips[0][0] + units(8), tips[0][1] + 2 + line, T(f"{b_len:.0f} V, {b_angle:.0f}{DEG}", f"{b_len:.0f} V，{b_angle:.0f}{DEG}"), "s secf")
    fig.text(tips[1][0] - units(8), tips[1][1] - line + 2, "j\u00b7" + sym(UV, "2"), "s", "end", raw=True)
    fig.text(tips[1][0] - units(8), tips[1][1] + 2, T(f"{t_len:.0f} V, {t_angle:.0f}{DEG}", f"{t_len:.0f} V，{t_angle:.0f}{DEG}"), "s secf", "end")
    fig.text(tips[2][0] - units(10), tips[2][1] - line + 2, "j\u00b7j\u00b7" + sym(UV, "2", f" = {MINUS}") + sym(UV, "2"), "s", "end", raw=True)
    fig.text(tips[2][0] - units(10), tips[2][1] + 2, T(f"{w_len:.0f} V, {num(w_angle, 0)}{DEG}", f"{w_len:.0f} V，{num(w_angle, 0)}{DEG}"), "s secf", "end")
    return fig


# ----------------------------------------------------------------------------- figure 5: the unit arrow

def fig_unit_arrow() -> Figure:
    u = lab()["unit_arrow"]
    angle, radians, cosine, sine = v(u["angle"]), v(u["angle_in_radians"]), v(u["cosine"]), v(u["sine"])
    sums = [(v(s["horizontal"]), v(s["vertical"])) for s in u["partial_sums"]]
    fig = Figure(200, T("Summed term by term, the series walks to the tip of the arrow of length 1",
                        "把级数一项一项加起来，就走到了长度为 1 的箭头的顶端"),
                 T(f"The circle of radius 1, the arrow at {angle:.0f}{DEG} ({radians:.3f} rad) and the first sums of the series",
                   f"半径为 1 的圆、{angle:.0f}{DEG}（{radians:.3f} rad）处的箭头，以及级数的前几个部分和"),
                 T(f"A circle of radius 1 around the origin with an arrow from the centre to the circle at {angle:.0f} degrees. Its "
                   f"horizontal part is {cosine:.3f}, the cosine of the angle, and its vertical part {sine:.3f}, the sine. A path of "
                   f"straight pieces starts at 1 on the horizontal axis, goes up, left, down and right in ever shorter steps, each at "
                   f"a right angle to the last, and ends at the tip of the arrow.",
                   f"以原点为圆心、半径为 1 的圆，一根箭头从圆心指向圆上 {angle:.0f}{DEG} 处。它的水平分量是 {cosine:.3f}，即该角的余弦；"
                   f"垂直分量是 {sine:.3f}，即正弦。一条折线从横轴上的 1 出发，依次向上、向左、向下、向右，每一步都与上一步垂直，而且越来越短，"
                   f"最后停在箭头的顶端。"))
    cx, cy, scale = 200.0, 104.0, 80.0
    fig.circle(cx, cy, scale, "zero thin")
    axes(fig, cx, cy, 96, 122, 98, 88)
    tip, foot = at(cx, cy, scale, cosine, sine), at(cx, cy, scale, cosine, 0.0)
    fig.line(cx, cy, foot[0], foot[1], "s2 thick")
    fig.line(foot[0], foot[1], tip[0], tip[1], "s3 thick")
    path = [at(cx, cy, scale, *s) for s in sums]
    fig.polyline(path, "s4")
    for point in path[:4]:
        fig.node(point[0], point[1], "s4f")
    fig.arrow(cx, cy, tip[0], tip[1], "s1 thick", "s1f")
    fig.text(path[0][0] + units(6), path[0][1] + size("small") * 1.2, "1", "s")
    fig.text(path[1][0] + units(8), path[1][1] + 4, "1 + j" + sym("\u03b8"), "s", raw=True)
    arc(fig, cx, cy, 24, 0, angle)
    fig.text(cx + 27, cy - 9, sym("\u03b8"), "s", raw=True)
    fig.cursor = size("small") * 0.6
    fig.legend([("line", "s1", T(f"arrow of length 1 at {angle:.0f}{DEG}", f"{angle:.0f}{DEG} 处长度为 1 的箭头")),
                ("line", "s2", f"cos {angle:.0f}{DEG} = {cosine:.3f}"), ("line", "s3", f"sin {angle:.0f}{DEG} = {sine:.3f}"),
                ("line", "s4", T("sums of the series, term by term", "级数逐项相加的部分和"))])
    return fig


# ----------------------------------------------------------------------------- figure 6: the turning arrow (interactive)

def angle_row(angle: float) -> dict:
    return next(row for row in lab()["against_angle"] if abs(v(row["angle"]) - angle) < 1e-9)


def readout(angle: float) -> tuple[str, str, str]:
    row = angle_row(angle)
    return f"{angle:.0f}{DEG}", f"{1e3 * v(row['time']):.2f} ms", f"{num(v(row['horizontal']), 1)} V"


def fig_rotating(angle: float = DEFAULT_ANGLE) -> Figure:
    d = lab()
    peak, period, frequency = v(d["rotating"]["peak"]), 1e3 * v(d["rotating"]["period"]), v(d["inputs"]["frequency"])
    row = angle_row(angle)
    horizontal, vertical = v(row["horizontal"]), v(row["vertical"])
    shown_angle, shown_time, shown_value = readout(angle)
    fig = Figure(310, T("The horizontal part of an arrow that turns at constant speed is a cosine",
                        "匀速旋转的箭头，其水平分量是一条余弦曲线"),
                 T(f"Above, an arrow {peak:.1f} V long that turns once in {period:.0f} ms ({frequency:.0f} Hz); below, its horizontal part "
                   f"in V against time, with time running downwards",
                   f"上：长 {peak:.1f} V 的箭头，频率 {frequency:.0f} Hz，每 {period:.0f} ms 转一圈；下：它的水平分量随时间的变化，单位 V，时间轴向下"),
                 T(f"Above, a circle with an arrow from its centre, {peak:.1f} V long, turned {DEFAULT_ANGLE:.0f} degrees anticlockwise from the "
                   f"horizontal axis; a thick line along the axis marks its horizontal part. Below, a cosine curve drawn sideways: the "
                   f"value runs left and right, time runs down from 0 to {period:.0f} ms. A dotted vertical line joins the tip of the arrow to "
                   f"the point the curve has reached: both have the same horizontal position.",
                   f"上方是一个圆，从圆心出发的箭头长 {peak:.1f} V，从横轴逆时针转过 {DEFAULT_ANGLE:.0f}{DEG}；沿横轴的粗线标出它的水平分量。"
                   f"下方是一条横着画的余弦曲线：数值沿左右方向，时间从 0 到 {period:.0f} ms 向下。一条竖直虚线把箭头顶端与曲线此刻到达的点连起来："
                   f"两者的水平位置相同。"), fixed=True)
    cx, cy, radius = 132.0, 66.0, 58.0
    top, bottom = 148.0, 268.0
    scale = radius / peak

    def wave(degrees: float) -> tuple[float, float]:
        return cx + radius * math.cos(math.radians(degrees)), top + (bottom - top) * degrees / 360.0

    fig.circle(cx, cy, radius, "grid thin")
    axes(fig, cx, cy, 70, 70, 62, 62)
    for k in range(5):
        y = top + (bottom - top) * k / 4.0
        fig.line(cx - radius - 6, y, cx + radius + 6, y, "grid thin")
        fig.text(cx - radius - 12, y + size("small") * 0.35, kit.unit(f"{period * k / 4.0:.0f}", "ms") if k == 4 else f"{period * k / 4.0:.0f}", "s secf num", "end")
    for x in (cx - radius, cx + radius):
        fig.line(x, top, x, bottom, "grid thin")
    fig.line(cx, top, cx, bottom, "zero thin")
    fig.polyline([wave(a) for a in range(0, 361, 3)], "zero thin")
    if angle > 0.0:
        fig.polyline([wave(a) for a in range(0, int(angle) + 1, 3)], "s2 thick")
    tip = (cx + scale * horizontal, cy - scale * vertical)
    point = wave(angle)
    fig.line(tip[0], tip[1], point[0], point[1], "sec dot")
    if abs(horizontal) > 1e-9:
        fig.line(cx, cy, tip[0], cy, "s2 thick")
    fig.arrow(cx, cy, tip[0], tip[1], "s1 thick", "s1f")
    fig.dot(point[0], point[1], "s2f")
    below = bottom + size("small") * 1.9
    fig.text(cx - radius, below, f"{MINUS}{peak:.1f}", "s secf num", "middle")
    fig.text(cx, below, "0", "s secf num", "middle")
    fig.text(cx + radius, below, f"{peak:.1f} V", "s secf num", "middle")
    x, y, line = 232.0, 50.0, size("text") * 1.7
    fig.text(x, y, T("angle", "角度") + " " + sym("\u03c9t", "", f" = {shown_angle}"), "num", raw=True)
    fig.text(x, y + line, T("time", "时间") + " " + sym("t", "", f" = {shown_time}"), "num", raw=True)
    fig.text(x, y + 2 * line, T("horizontal part", "水平分量"), "num")
    fig.text(x, y + 3 * line, sym("v", "", f" = {shown_value}"), "num", raw=True)
    fig.text(x, (top + bottom) / 2, T("time, downwards", "时间，向下"), "s secf")
    fig.legend([("line", "s1", T("the turning arrow", "旋转的箭头")), ("line", "s2", T("its horizontal part", "它的水平分量"))])
    return fig


def rotating_step(angle: float) -> dict:
    shown_angle, shown_time, shown_value = readout(angle)
    peak = v(lab()["rotating"]["peak"])
    return {
        "number": angle,
        "value": kit.both(lambda: shown_angle),
        "alt": kit.both(lambda: T(f"The arrow, {peak:.1f} V long, has turned {angle:.0f} degrees, which takes {shown_time}. Its horizontal part, "
                                  f"and the point reached on the cosine curve below it, is {shown_value}.",
                                  f"长 {peak:.1f} V 的箭头已转过 {angle:.0f}{DEG}，用时 {shown_time}。它的水平分量，也就是下方余弦曲线此刻到达的点，为 {shown_value}。")),
        "readouts": [
            {"label": kit.both(lambda: T("Angle", "角度")), "value": kit.both(lambda: shown_angle)},
            {"label": kit.both(lambda: T("Time", "时间")), "value": kit.both(lambda: shown_time)},
            {"label": kit.both(lambda: T("Horizontal part", "水平分量")), "value": kit.both(lambda: shown_value)},
        ],
    }


FIGURES = {
    "k1-arrow": fig_arrow,
    "k1-quadrants": fig_quadrants,
    "k1-adding": fig_adding,
    "k1-multiplying": fig_multiplying,
    "k1-unit-arrow": fig_unit_arrow,
}

INTERACTIVE = {
    "k1-rotating": {
        "parameter": {"id": "angle", "kind": "range", "label": lambda: T("Angle the arrow has turned", "箭头转过的角度")},
        "steps": complex_lab.ANGLES, "default": DEFAULT_ANGLE, "frame": fig_rotating, "describe": rotating_step,
    },
}


def build() -> dict[str, str]:
    """Every file of the folder: relative path -> text (figures, frames and the manifest)."""
    return kit.build(OUT, FIGURES, INTERACTIVE)


if __name__ == "__main__":
    kit.main(__doc__, OUT, FIGURES, INTERACTIVE, "scripts/build_complex_figures.py")
