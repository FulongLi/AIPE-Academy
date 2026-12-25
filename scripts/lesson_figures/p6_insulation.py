"""Figures of the lesson "Insulation, creepage and clearance" (standard library only).

Every figure is a geometric drawing or a calculated picture of labs/power-electronics/practice_insulation.py: the
paths are the ones its search finds, the distances the ones it measures, on assumed dimensions. Nothing is measured,
nothing is traced, and no distance is taken from a standard.
"""
from __future__ import annotations

from functools import lru_cache

import practice_insulation as pi
from figure_tools import Figure, Plot, T, both, size, unit, units, v

OUT = "assets/power-electronics/prototype-and-measurement"
PREFIX = "p6-"
MM = pi.MM
COPPER, BOARD, AIR, SURFACE = "secf", "neutral f", "s1 thick", "s2 thick"


@lru_cache(maxsize=None)
def lab() -> dict:
    return pi.analyse()


def mm(quantity: dict) -> str:
    return f"{v(quantity) / MM:.1f} mm"


def kv(volts: float) -> str:
    return f"{volts / 1e3:.1f} kV"


def given(which: str) -> tuple[str, str]:
    return mm(lab()["given"][which]["clearance"]), mm(lab()["given"][which]["creepage"])


def path(fig: Figure, points: list, x0: float, y0: float, scale: float, cls: str, shift: float = 0.0, flip: float = -1.0) -> None:
    """A path of the lab (metres) on the canvas; shift moves it sideways by canvas units so that two paths that
    coincide can both be seen."""
    fig.polyline([(x0 + p[0] / MM * scale, y0 + flip * p[1] / MM * scale + shift) for p in points], cls)


def legend_paths() -> list:
    return [("line", "s1", T("clearance: the shortest way through the air", "电气间隙：穿过空气的最短路径")),
            ("line", "s2", T("creepage: the shortest way along the surface", "爬电距离：沿绝缘表面的最短路径"))]


# ----------------------------------------------------------------------------- 1 the key picture

def fig_two_distances() -> Figure:
    s = lab()["cross_sections"]
    case = s["counted_groove"]
    width, depth = pi.GROOVE_COUNTED
    fig = Figure(190.0, T("Two conductors keep two distances: one through the air, one along the surface",
                          "两个导体之间要保持两个距离：一个穿过空气，一个沿着表面"),
                 T(f"Cross-section of a board, a model drawing to scale (copper thickness enlarged): two conductors {mm(s['spacing'])} apart, a groove between them",
                   f"电路板剖面，按比例绘制的模型图（铜厚放大）：两个导体相距 {mm(s['spacing'])}，中间有一道槽"),
                 T("Cross-section of a circuit board with two copper conductors on its upper face and a rectangular groove cut into the "
                   "board between them. A straight line through the air joins the two conductors over the groove: the clearance. A "
                   "second line follows the surface down into the groove, along its bottom and up again: the creepage, which is longer.",
                   "电路板剖面：上表面有两个铜导体，两者之间的板面上开有一道矩形槽。一条直线越过槽口、穿过空气连接两个导体，这是电气间隙。"
                   "另一条线沿表面下到槽里、经过槽底再上来，这是爬电距离，它更长。"))
    sm = size("small")
    scale, x0, y0 = 44.0, 110.0, sm * 2.3 + 8.0
    span, thick = v(s["spacing"]) / MM * scale, v(s["board_thickness"]) / MM * scale
    gx, gw, gd = x0 + (span - width / MM * scale) / 2, width / MM * scale, depth / MM * scale
    fig.rect(x0 - 70.0, y0, span + 140.0, thick, BOARD)
    fig.fill_rect(gx, y0 - 1.0, gw, gd + 1.0, "white")
    for side in (x0 - 70.0, x0 + span):
        fig.fill_rect(side, y0 - 6.0, 70.0, 6.0, COPPER)
        fig.text(side + 35.0, y0 - 6.0 - sm * 0.5, T("copper", "铜"), "s secf", "middle")
    path(fig, case["surface_path"], x0, y0, scale, SURFACE)
    path(fig, case["air_path"], x0, y0, scale, AIR, shift=-3.0)
    fig.text(x0 + span / 2, y0 - 3.0 - sm * 0.6, mm(case["clearance"]), "s num", "middle")
    fig.text(x0 + span / 2, y0 + gd + sm * 1.15, mm(case["creepage"]), "s num", "middle")
    fig.text(x0 - 64.0, y0 + thick - sm * 0.5, T("board", "电路板"), "s secf")
    fig.cursor = sm * 0.3
    fig.legend(legend_paths())
    fig.note(T(f"Assumed dimensions: groove {width / MM:.1f} mm wide and {depth / MM:.1f} mm deep in a board of {mm(s['board_thickness'])}. Not a measurement.",
               f"假设尺寸：槽宽 {width / MM:.1f} mm、深 {depth / MM:.1f} mm，板厚 {mm(s['board_thickness'])}。不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- 2 what each distance guards against

def fig_voltages() -> Figure:
    volts = lab()["voltages"]
    working, peak, transient = v(volts["working"]), v(volts["repetitive_peak"]), v(volts["assumed_transient"])
    fig = Figure(214.0, T("The steady voltage works on the surface; the rare peak has to be stopped by the air",
                          "持续的电压作用在表面上；偶发的尖峰要靠空气挡住"),
                 T("Model sketch, time not to scale: voltage across the gate-driver barrier in kV",
                   "模型示意，时间不按比例：栅极驱动隔离带两侧的电压，单位 kV"),
                 T("A rectangular voltage that jumps between zero and the DC-link voltage, with a small peak on every rising edge. "
                   "A dashed line marks the working voltage, which is there all the time. Once, a narrow spike rises to several "
                   "times that level: an assumed transient, short and rare.",
                   "在零与直流母线电压之间跳变的矩形电压，每个上升沿带一个小尖峰。虚线标出一直存在的工作电压。"
                   "其中有一次，一个很窄的尖峰升到该电平的数倍：这是假设的瞬态过电压，短暂而少见。"))
    sm = size("small")
    plot = Plot(fig, 44, sm * 1.0, 380, 150, (0.0, 10.0), (0.0, 3400.0))
    plot.grid([0.0, 1000.0, 2000.0, 3000.0], ["0", "1", "2", unit("3", "kV")])
    plot.xaxis()
    plot.reference(working)
    wave, at = [(0.0, 0.0)], 7.5
    for k in range(5):
        rise = 2.0 * k + 1.0
        wave += [(rise, 0.0), (rise, peak), (rise + 0.07, working)]
        if rise < at < rise + 1.0:
            wave += [(at - 0.06, working), (at, transient), (at + 0.1, working)]
        wave += [(rise + 1.0, working), (rise + 1.0, 0.0)]
    plot.curve(wave, "s1 thick")
    plot.marker(at, transient, "s2f")
    plot.label(at, transient, T(f"transient {kv(transient)}", f"瞬态 {kv(transient)}"), "end", dx=-units(9), dy=sm * 0.35)
    fig.cursor = sm * 0.6
    fig.legend([("line", "s1", T(f"voltage across the barrier, {peak:.0f} V at every turn-off", f"隔离带两侧的电压，每次关断达到 {peak:.0f} V")),
                ("dash", "sec", T(f"working voltage {working:.0f} V: it decides the creepage", f"工作电压 {working:.0f} V：决定爬电距离")),
                ("dot", "s2f", T("assumed transient: it decides the clearance", "假设的瞬态过电压：决定电气间隙"))])
    fig.note(T(f"{working:.0f} V and {peak:.0f} V are model results of the inverter; the transient is assumed, taken from no standard. Not a measurement.",
               f"{working:.0f} V 和 {peak:.0f} V 是逆变器的模型结果；瞬态过电压为假设值，不取自任何标准。不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- 3 the margin

def fig_field() -> Figure:
    fld = lab()["field"]
    air = v(fld["air_round_figure"]) / 1e6
    barrier, link = fld["barrier_transient_at_given_clearance"], fld["link_peak_at_given_clearance"]
    rows = (
        (T("air breaks down", "空气击穿"), air, T(f"about {air:.0f} kV/mm", f"约 {air:.0f} kV/mm"), "secf"),
        (T(f"barrier: {kv(v(barrier['voltage']))} over {mm(barrier['distance'])}", f"隔离带：{kv(v(barrier['voltage']))} 加在 {mm(barrier['distance'])} 上"),
         v(barrier["uniform_field"]) / 1e6, f"{v(barrier['uniform_field']) / 1e6:.2f} kV/mm", "s1f"),
        (T(f"DC link: {v(link['voltage']):.0f} V over {mm(link['distance'])}", f"直流母线：{v(link['voltage']):.0f} V 加在 {mm(link['distance'])} 上"),
         v(link["uniform_field"]) / 1e6, f"{v(link['uniform_field']) / 1e6:.2f} kV/mm", "s1f"),
    )
    fig = Figure(170.0, T("At the given clearances the field stays far below what air can stand",
                          "在给定的电气间隙下，场强远低于空气能承受的值"),
                 T("Calculation: uniform field in kV/mm between flat conductors at the given clearance, against a round figure for air at sea level",
                   "计算结果：给定电气间隙下平板导体之间的均匀场强，单位 kV/mm，与海平面空气的粗略击穿值比较"),
                 T("Three horizontal bars. The longest is the field at which air breaks down between flat conductors. The field of the "
                   "assumed transient across the given clearance of the barrier is a small fraction of it, and the field of the turn-off peak "
                   "across the given clearance of the DC link is smaller still.",
                   "三根横条。最长的一根是平板导体之间空气击穿的场强。假设的瞬态过电压加在隔离带给定间隙上的场强只是它的一小部分，"
                   "关断尖峰加在直流母线给定间隙上的场强更小。"))
    sm = size("small")
    y = sm * 1.2
    for name, value, label, cls in rows:
        fig.text(6.0, y, name, "s")
        width = max(300.0 * value / air, 1.5)
        fig.fill_rect(6.0, y + sm * 0.45, width, 11.0, cls, 1.5)
        fig.text(6.0 + width + units(6), y + sm * 0.45 + 5.5 + sm * 0.35, label, "s num")
        y += sm * 1.5 + 11.0 + sm * 1.1
    fig.note(T("Sharp edges concentrate the field and thin air at altitude breaks down earlier, so real distances cannot be computed from this figure. "
               "The clearances and the transient are assumed, taken from no standard. A calculation, not a measurement.",
               "尖锐的边缘会使电场集中，高海拔的稀薄空气更早击穿，所以实际距离不能由这个数值算出。图中的电气间隙和瞬态过电压为假设值，不取自任何标准。计算结果，不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- 4 grooves and ribs

def fig_sections() -> Figure:
    s = lab()["cross_sections"]
    panels = (
        ("plain", T("plain surface", "平整表面"), None),
        ("narrow_groove", T("narrow groove", "窄槽"), ("groove", *pi.GROOVE_NARROW)),
        ("counted_groove", T("wide groove", "宽槽"), ("groove", *pi.GROOVE_COUNTED)),
        ("rib", T("bonded rib", "粘接的凸筋"), ("rib", *pi.RIB)),
    )
    fig = Figure(380.0, T("A groove wide enough lengthens the creepage; a rib lengthens both distances",
                          "足够宽的槽加长爬电距离；凸筋把两个距离都加长"),
                 T(f"Cross-sections of a board, model drawings to scale (copper thickness enlarged): two conductors {mm(s['spacing'])} apart",
                   f"电路板剖面，按比例绘制的模型图（铜厚放大）：两个导体相距 {mm(s['spacing'])}"),
                 T("Four cross-sections of two conductors on a board. On a plain surface clearance and creepage are the same straight "
                   "line. A narrow groove changes neither. A wide groove leaves the clearance straight and takes the creepage down and "
                   "up its walls. A rib standing between the conductors lifts the air path over its top and the surface path over its "
                   "whole outline.",
                   "板上两个导体的四个剖面。表面平整时，电气间隙与爬电距离是同一条直线。窄槽对两者都没有影响。宽槽让电气间隙仍是直线，"
                   "而爬电距离要沿槽壁下去再上来。立在导体之间的凸筋使空气路径从其顶部越过，表面路径则沿其整个轮廓走。"))
    sm = size("small")
    scale = 20.0
    span, thick = v(s["spacing"]) / MM * scale, v(s["board_thickness"]) / MM * scale
    row_top = 0.0
    for k, (key, name, feature) in enumerate(panels):
        if k == 2:
            row_top += sm * 1.4 + 12.0 + thick + sm * 3.4 + 8.0
        left = 30.0 + 218.0 * (k % 2)
        head = sm * 1.4 + (12.0 if k < 2 else pi.RIB[1] / MM * scale + 8.0)
        x0, y0 = left + 30.0, row_top + head
        above = feature[2] / MM * scale if feature and feature[0] == "rib" else 0.0
        fig.text(left, y0 - above - 5.0 - sm * 0.75, name, "s")
        fig.rect(left, y0, span + 60.0, thick, BOARD)
        if feature:
            kind, w, d = feature
            fx = x0 + (span - w / MM * scale) / 2
            if kind == "groove":
                fig.fill_rect(fx, y0 - 1.0, w / MM * scale, d / MM * scale + 1.0, "white")
                fig.polyline([(fx, y0), (fx, y0 + d / MM * scale), (fx + w / MM * scale, y0 + d / MM * scale), (fx + w / MM * scale, y0)], "sec thin")
            else:
                fig.rect(fx, y0 - d / MM * scale, w / MM * scale, d / MM * scale + 0.5, BOARD)
        for side in (left, x0 + span):
            fig.fill_rect(side, y0 - 5.0, 30.0, 5.0, COPPER)
        path(fig, s[key]["surface_path"], x0, y0, scale, SURFACE)
        path(fig, s[key]["air_path"], x0, y0, scale, AIR, shift=-3.0)
        fig.text(left, y0 + thick + sm * 1.3, T("clearance ", "电气间隙 ") + mm(s[key]["clearance"]), "s num")
        fig.text(left, y0 + thick + sm * 2.65, T("creepage ", "爬电距离 ") + mm(s[key]["creepage"]), "s num")
    fig.cursor = sm * 0.3
    fig.legend(legend_paths())
    narrow, wide, rib = pi.GROOVE_NARROW, pi.GROOVE_COUNTED, pi.RIB
    least = v(lab()["inputs"]["min_counted_width"]) / MM
    fig.note(T(f"Assumed: grooves {narrow[0] / MM:.1f} mm and {wide[0] / MM:.1f} mm wide, {wide[1] / MM:.1f} mm deep; rib {rib[0] / MM:.1f} mm wide, {rib[1] / MM:.1f} mm high; "
               f"a groove counts from {least:.1f} mm of width (assumed, taken from no standard). Not a measurement.",
               f"假设：槽宽 {narrow[0] / MM:.1f} mm 和 {wide[0] / MM:.1f} mm，深 {wide[1] / MM:.1f} mm；凸筋宽 {rib[0] / MM:.1f} mm、高 {rib[1] / MM:.1f} mm；"
               f"槽宽达到 {least:.1f} mm 才计入（假设值，不取自任何标准）。不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- 5 a slot between the DC-link pads

def slot_row(slot_length: float) -> dict:
    return next(row for row in lab()["link"]["against_slot_length"] if abs(v(row["slot_length"]) - slot_length) < 1e-12)


def slot_texts(slot_length: float) -> tuple[str, str, str]:
    row = slot_row(slot_length)
    short = f"{-v(row['check']['creepage_margin']) / MM:.1f} mm"
    kept = row["check"]["passes"]
    return (mm(row["clearance"]), mm(row["creepage"]),
            T("both distances kept", "两个给定距离都满足") if kept else T(f"creepage short by {short}", f"爬电距离还差 {short}"))


def slot_value(slot_length: float) -> str:
    return T("no slot", "不开槽") if slot_length == 0.0 else f"{slot_length / MM:.0f} mm"


def fig_slot(slot_length: float = pi.SLOT_LENGTH) -> Figure:
    link = lab()["link"]
    row = slot_row(slot_length)
    clearance, creepage, result = slot_texts(slot_length)
    sm = size("small")
    scale = 13.0
    tallest = max(pi.SLOT_LENGTHS) / MM * scale
    top = sm * 5.9
    fig = Figure(top + tallest + 40.0, T("A slot lengthens the creepage only where it outruns the copper",
                                          "槽只有伸出铜箔之外，才能加长爬电距离"),
                 T(f"Plan view of the two DC-link pads, a model drawing to scale: slot {mm(row['slot_width'])} wide with round ends, milled through the board",
                   f"直流母线两个焊盘的俯视图，按比例绘制的模型图：槽宽 {mm(row['slot_width'])}，两端为圆弧，铣穿电路板"),
                 T("Two copper pads seen from above with a slot with round ends milled through the board between them. The clearance "
                   "is a straight line from pad to pad across the slot. The creepage path leaves the corner of one pad, hugs the round "
                   "end of the slot and arrives at the corner of the other pad; the longer the slot, the longer this way round.",
                   "从上方看两个铜焊盘，两者之间有一道两端为圆弧、铣穿电路板的槽。电气间隙是越过槽、从焊盘到焊盘的直线。"
                   "爬电路径从一个焊盘的角出发，贴着槽的圆弧端头绕过去，到达另一个焊盘的角；槽越长，这条绕行的路越长。"), fixed=True)
    g_clear, g_creep = given("link")
    fig.text(6.0, sm * 1.0, slot_value(slot_length) if slot_length == 0.0 else T(f"slot {slot_value(slot_length)} long", f"槽长 {slot_value(slot_length)}"), "s")
    fig.text(6.0, sm * 2.3, T(f"clearance {clearance} (given {g_clear})", f"电气间隙 {clearance}（给定 {g_clear}）"), "s num")
    fig.text(6.0, sm * 3.6, T(f"creepage {creepage} (given {g_creep})", f"爬电距离 {creepage}（给定 {g_creep}）"), "s num")
    fig.text(6.0, sm * 4.9, result, "s")
    gap, pad_l, pad_w = v(link["pad_gap"]) / MM * scale, v(link["pad_length"]) / MM * scale, v(link["pad_width"]) / MM * scale
    x0, yc = 220.0 - gap / 2, top + tallest / 2 + 18.0
    fig.rect(x0 - pad_w - 60.0, yc - tallest / 2 - 18.0, gap + 2 * pad_w + 120.0, tallest + 36.0, BOARD, 3)
    for side in (x0 - pad_w, x0 + gap):
        fig.fill_rect(side, yc - pad_l / 2, pad_w, pad_l, COPPER)
    if slot_length > 0.0:
        w = v(row["slot_width"]) / MM * scale
        fig.rect(x0 + (gap - w) / 2, yc - slot_length / MM * scale / 2, w, slot_length / MM * scale, "accent f", w / 2)
    path(fig, row["surface_path"], x0, yc, scale, SURFACE, flip=1.0)
    path(fig, row["air_path"], x0, yc, scale, AIR, shift=-pad_l / 4, flip=1.0)       # any straight crossing is as short: drawn off the middle
    fig.text(x0 - pad_w - 6.0, yc + sm * 0.35, "+", "", "end")
    fig.text(x0 + gap + pad_w + 6.0, yc + sm * 0.35, "\u2212")
    fig.cursor = sm * 0.3
    fig.legend(legend_paths() + [("box", "accent", T("slot", "槽"))])
    fig.note(T(f"Pads {mm(link['pad_length'])} long and {mm(link['pad_gap'])} apart; the slot's length counts its round ends. "
               "The given distances are assumed, taken from no standard. A model geometry, not a measurement.",
               f"焊盘长 {mm(link['pad_length'])}、相距 {mm(link['pad_gap'])}；槽长包括两端的圆弧。给定距离为假设值，不取自任何标准。模型几何，不是测量值。"))
    return fig


def describe_slot(slot_length: float) -> dict:
    row = slot_row(slot_length)
    clearance, creepage, _ = slot_texts(slot_length)
    kept = row["check"]["passes"]
    return {
        "number": round(slot_length / MM, 6),
        "value": both(lambda: slot_value(slot_length)),
        "alt": both(lambda: T(
            ("No slot between the pads" if slot_length == 0.0 else f"A slot {slot_length / MM:.0f} millimetres long between the pads")
            + f": clearance {v(row['clearance']) / MM:.1f} millimetres, creepage {v(row['creepage']) / MM:.1f} millimetres; "
            + ("both given distances are kept." if kept else "the given creepage is not reached."),
            ("焊盘之间不开槽" if slot_length == 0.0 else f"焊盘之间开一道长 {slot_length / MM:.0f} 毫米的槽")
            + f"：电气间隙 {v(row['clearance']) / MM:.1f} 毫米，爬电距离 {v(row['creepage']) / MM:.1f} 毫米；"
            + ("两个给定距离都满足。" if kept else "达不到给定的爬电距离。"))),
        "readouts": [
            {"label": both(lambda: T("Clearance", "电气间隙")), "value": both(lambda: clearance)},
            {"label": both(lambda: T("Creepage", "爬电距离")), "value": both(lambda: creepage)},
            {"label": both(lambda: T("Against the given distances", "对照给定距离")), "value": both(lambda: slot_texts(slot_length)[2])},
        ],
    }


# ----------------------------------------------------------------------------- 6 the isolator and the copper under it

def fig_isolator() -> Figure:
    barrier = lab()["barrier"]
    clear, careless = barrier["variants"][2], barrier["variants"][3]
    package = barrier["packages"]["wide"]
    g_clear, g_creep = given("barrier")
    fig = Figure(230.0, T("One trace under the isolator takes away the distance its package was chosen for",
                          "隔离器下方的一条走线，就抵消了为之选定封装的那段距离"),
                 T(f"Plan view of the isolator's footprint, a model drawing to scale: pad rows {mm(package['pad_gap'])} apart, body outline dashed",
                   f"隔离器焊盘图形的俯视图，按比例绘制的模型图：两排焊盘相距 {mm(package['pad_gap'])}，虚线为器件本体轮廓"),
                 T("Two layouts of the same isolator seen from above, each with a row of pads at the left and at the right of its body. "
                   "In the first the board under the body is free of copper, and both paths run from row to row. In the second a trace "
                   "runs from the left row under the body; both paths now start at its tip and are shorter.",
                   "同一个隔离器的两种布局俯视图，器件本体左右各有一排焊盘。第一种布局中本体下方的板面没有铜，两条路径都从一排焊盘到另一排。"
                   "第二种布局中一条走线从左排焊盘伸到本体下方，两条路径都改从走线末端出发，变短了。"))
    sm = size("small")
    scale = 12.0
    gap, row, reach = v(package["pad_gap"]) / MM * scale, v(barrier["row_length"]) / MM * scale, pi.PAD_REACH / MM * scale
    top = sm * 1.6
    for k, (case, name) in enumerate(((clear, T("body kept clear", "本体下方无铜")), (careless, T("trace under body", "本体下方有走线")))):
        left = 24.0 + 218.0 * k
        x0, yc = left + reach, top + row / 2 + 8.0
        fig.text(left - 14.0, sm * 1.0, name, "s")
        fig.rect(left - 14.0, top, gap + 2 * reach + 28.0, row + 16.0, BOARD, 3)
        for side in (left, x0 + gap):
            fig.fill_rect(side, yc - row / 2, reach, row, COPPER)
        if case["trace_under_the_body"]:
            fig.fill_rect(x0, yc - pi.TRACE_WIDTH / MM * scale / 2, pi.TRACE_REACH / MM * scale, pi.TRACE_WIDTH / MM * scale, COPPER)
        fig.rect(x0 - 3.0, yc - row / 2 - 4.0, gap + 6.0, row + 8.0, "sec dash o", 3)
        offset = pi.TRACE_WIDTH / MM * scale / 2 if case["trace_under_the_body"] else row / 4
        path(fig, case["board"]["surface_path"], x0, yc, scale, SURFACE, shift=offset, flip=1.0)
        path(fig, case["board"]["air_path"], x0, yc, scale, AIR, shift=-offset, flip=1.0)
        base = top + row + 16.0
        short = f"{-v(case['check']['creepage_margin']) / MM:.1f} mm"
        fig.text(left - 14.0, base + sm * 1.3, T("clearance ", "电气间隙 ") + mm(case["clearance"]), "s num")
        fig.text(left - 14.0, base + sm * 2.65, T("creepage ", "爬电距离 ") + mm(case["creepage"]), "s num")
        fig.text(left - 14.0, base + sm * 4.0, T("both kept", "两者都满足") if case["check"]["passes"] else T(f"creepage {short} short", f"爬电距离差 {short}"), "s")
    fig.cursor = sm * 0.3
    fig.legend(legend_paths())
    fig.note(T(f"Given for this barrier: clearance {g_clear}, creepage {g_creep} (assumed, taken from no standard). The package is assumed and describes no product. Not a measurement.",
               f"此隔离带的给定值：电气间隙 {g_clear}，爬电距离 {g_creep}（假设值，不取自任何标准）。封装为假设，不对应任何产品。不是测量值。"))
    return fig


FIGURES = {
    "p6-two-distances": fig_two_distances,
    "p6-voltages": fig_voltages,
    "p6-field": fig_field,
    "p6-sections": fig_sections,
    "p6-slot": fig_slot,
    "p6-isolator": fig_isolator,
}

INTERACTIVE = {
    "p6-slot": {
        "parameter": {"id": "slot-length", "kind": "range", "label": lambda: T("Length of the slot", "槽的长度")},
        "steps": pi.SLOT_LENGTHS,
        "default": pi.SLOT_LENGTH,
        "frame": fig_slot,
        "describe": describe_slot,
    },
}
