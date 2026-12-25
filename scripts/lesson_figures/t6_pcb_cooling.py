"""Figures of the lesson "Cooling surface-mount devices through the board" (standard library only).

Every figure is a calculation of labs/power-electronics/thermal_board.py: the cross-section is drawn from the lab's
assumed dimensions, the curves from its ring model of the board. Nothing is measured and nothing is traced.
"""
from __future__ import annotations

import math
from functools import lru_cache

import thermal_board as tb
from figure_tools import DEGREE, MU, Figure, Plot, T, both, size, unit, units, v

OUT = "assets/power-electronics/board-cooling"
PREFIX = "t6-"
SQ = "cm\u00b2"
AREA_TICKS = (1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0)
AREA_RANGE = (math.log10(1.0), math.log10(64.0))


@lru_cache(maxsize=None)
def lab() -> dict:
    return tb.analyse()


def loss() -> float:
    return v(lab()["loss"]["small_switch"]["total"])


def ambient() -> float:
    return v(lab()["inputs"]["ambient_temperature"])


def area_curve(function, low: float = 1.0, high: float = 64.0, points: int = 49) -> list[tuple[float, float]]:
    """A quantity against copper area on a logarithmic axis: (log10 of the area in cm2, value)."""
    out = []
    for k in range(points):
        area = low * (high / low) ** (k / (points - 1))
        out.append((math.log10(area), function(area)))
    return out


def area_axis(plot: Plot) -> None:
    for area in AREA_TICKS:
        plot.fig.line(plot.px(math.log10(area)), plot.y, plot.px(math.log10(area)), plot.y + plot.h, "grid thin")
    labels = [f"{area:.0f}" for area in AREA_TICKS]
    labels[-1] = unit(labels[-1], SQ)
    plot.xticks([math.log10(area) for area in AREA_TICKS], labels)
    plot.xaxis()


def log_grid(plot: Plot, values: tuple[float, ...], name: str) -> None:
    labels = [f"{value:.0f}" for value in values]
    labels[-1] = unit(labels[-1], name)
    plot.grid([math.log10(value) for value in values], labels, zero=False)


# ----------------------------------------------------------------------------- 1 the key picture

def fig_cross_section() -> Figure:
    a = lab()["assumed"]
    fig = Figure(214.0, T("The heat leaves through the pad, spreads in the copper, crosses the board and goes to the air from both faces",
                          "热量经散热焊盘进入铜箔，横向扩散，穿过电路板，再从两面散到空气中"),
                 T("Cross-section of the assumed board under the device, a drawing of the model; widths to scale, thicknesses enlarged",
                   "器件下方假设电路板的剖面，模型示意图；宽度按比例，厚度放大"),
                 T("Cross-section of a two-layer board. A surface-mount device sits on a thermal pad on the upper copper layer. "
                   "Copper tubes, the thermal vias, run under the pad through the laminate to the lower copper layer. Arrows show the "
                   "heat going from the junction down into the pad, sideways in both copper layers, down through the vias, and from "
                   "both faces of the board into the air.",
                   "双层电路板的剖面。贴片器件坐在上层铜箔的散热焊盘上。焊盘下方有铜管状的导热过孔，穿过基材通到下层铜箔。"
                   "箭头表示热量从结向下进入焊盘，在两层铜箔中横向扩散，经过孔向下，再从电路板的两面散到空气中。"))
    scale = 20.0                                   # canvas units per millimetre of width
    left, right, centre = 30.0, 410.0, 220.0
    pad = v(a["pad_side"]) * 1e3 * scale
    top, lam, foil = 84.0, 60.0, 6.0               # thicknesses are enlarged, the copper more than the laminate
    body = pad + 20.0
    # the device: body, junction, pad
    fig.rect(centre - body / 2, top - foil - 30.0, body, 30.0, "white ink f", 2)
    fig.rect(centre - 22.0, top - foil - 21.0, 44.0, 9.0, "accent f", 1.5)
    fig.fill_rect(centre - pad / 2, top - foil, pad, foil, "s2f")
    # the board: two copper layers and the laminate between them
    fig.fill_rect(left, top, right - left, foil, "s2f")
    fig.rect(left, top + foil, right - left, lam, "neutral f")
    fig.fill_rect(left, top + foil + lam, right - left, foil, "s2f")
    pitch, bore = v(a["via_pitch"]) * 1e3 * scale, v(a["via_outer_diameter"]) * 1e3 * scale
    for k in (-1, 0, 1):
        x = centre + k * pitch
        fig.fill_rect(x - bore / 2, top + foil, bore, lam, "s2f")
        fig.fill_rect(x - bore / 4, top + foil, bore / 2, lam, "white")
    # heat flow: into the pad, down the middle barrel, sideways in both layers, and from both faces to the air
    fig.arrow(centre, top + foil + 8.0, centre, top + foil + lam - 4.0, "ink thick")
    fig.arrow(centre, top - foil - 12.0, centre, top - 1.0, "ink thick")
    for side in (-1, 1):
        fig.arrow(centre + side * (body / 2 + 6.0), top - 6.0, centre + side * (body / 2 + 62.0), top - 6.0, "ink thick")
        fig.arrow(centre + side * 48.0, top + 2 * foil + lam + 7.0, centre + side * 112.0, top + 2 * foil + lam + 7.0, "ink thick")
        for x in (112.0, 160.0):
            fig.arrow(centre + side * x, top - 14.0, centre + side * x, top - 44.0, "sec", "secf")
            fig.arrow(centre + side * x, top + 2 * foil + lam + 16.0, centre + side * x, top + 2 * foil + lam + 46.0, "sec", "secf")
    s = size("small")
    fig.text(centre, top - foil - 34.0, T("junction", "结"), "s", "middle")
    fig.text(left + 4.0, top + foil + lam / 2 + s * 0.35, T(f"laminate {v(a['board_thickness']) * 1e3:.1f} mm", f"基材 {v(a['board_thickness']) * 1e3:.1f} mm"), "s secf")
    fig.text(centre + pitch + bore / 2 + units(8), top + foil + lam / 2 + s * 0.35, T("thermal vias", "导热过孔"), "s secf")
    fig.text(left, top - 52.0, T("to the air", "散到空气"), "s secf")
    fig.text(centre, top + 2 * foil + lam + 34.0 + s * 0.35, T("to the air", "散到空气"), "s secf", "middle")
    fig.cursor = s * 0.2
    fig.legend([("box", "s2f", T("copper: pad, two layers, via barrels", "铜：焊盘、两层铜箔、过孔壁")), ("box", "neutral", T("laminate", "基材")),
                ("box", "accent", T("junction", "结")), ("line", "ink", T("heat in the solid", "固体中的热流")), ("line", "sec", T("heat to the air", "散到空气的热流"))])
    fig.note(T(f"Assumed, describes no product: pad {v(a['pad_side']) * 1e3:.0f} mm wide, copper {v(a['copper_thickness']) * 1e6:.0f} {MU}m, "
               f"{lab()['inputs']['vias']} vias of {v(a['via_outer_diameter']) * 1e3:.1f} mm on a {v(a['via_pitch']) * 1e3:.0f} mm grid, of which the section cuts three.",
               f"假设值，不对应任何产品：焊盘宽 {v(a['pad_side']) * 1e3:.0f} mm，铜厚 {v(a['copper_thickness']) * 1e6:.0f} {MU}m，"
               f"{lab()['inputs']['vias']} 个直径 {v(a['via_outer_diameter']) * 1e3:.1f} mm 的过孔按 {v(a['via_pitch']) * 1e3:.0f} mm 间距排列，剖面切到其中三个。"))
    return fig


# ----------------------------------------------------------------------------- 2 where the rise occurs

def fig_shares() -> Figure:
    c = lab()["chain"]
    rows = (
        (T("junction to pad", "结到焊盘"), v(c["junction_to_pad"]), v(c["rise_junction_to_pad"])),
        (T("spreading in the board", "在板内扩散"), v(c["spreading"]), v(c["rise_spreading"])),
        (T("board surface to air", "板面到空气"), v(c["copper_to_air"]), v(c["rise_copper_to_air"])),
    )
    fig = Figure(150.0, T("Most of the temperature rise lies between the board's surface and the air",
                          "温升的大部分落在板面与空气之间"),
                 T(f"Model result: temperature rise in K across each part of the path at {loss():.2f} W, copper {v(lab()['inputs']['copper_area_per_face']):.0f} {SQ} per face",
                   f"模型结果：损耗 {loss():.2f} W、每面铜 {v(lab()['inputs']['copper_area_per_face']):.0f} {SQ} 时，路径各段上的温升（K）"),
                 T("Three horizontal bars of the temperature rise along the heat path of the small switch: a short bar from junction "
                   "to pad, a longer one for the spreading in the board, and by far the longest from the board's surface to the air.",
                   "小开关管热路径上温升的三根横条：结到焊盘的一根很短，板内扩散的一根稍长，板面到空气的一根最长。"))
    s = size("small")
    longest, room = max(r[2] for r in rows), 300.0
    y = s * 1.2
    for name, resistance, rise in rows:
        fig.text(6.0, y, f"{name}: {resistance:.1f} K/W", "s")
        width = max(room * rise / longest, 1.5)
        fig.fill_rect(6.0, y + s * 0.45, width, 11.0, "s1f", 1.5)
        fig.text(6.0 + width + units(6), y + s * 0.45 + 5.5 + s * 0.35, f"{rise:.1f} K", "s num")
        y += s * 1.5 + 11.0 + s * 1.1
    fig.note(T(f"Together {v(c['rise_total']):.1f} K above the ambient of {ambient():.0f} {DEGREE}C: the junction is at {v(c['junction']):.1f} {DEGREE}C. "
               "A calculation with assumed values, not a measurement.",
               f"合计比 {ambient():.0f} {DEGREE}C 的环境温度高 {v(c['rise_total']):.1f} K：结温为 {v(c['junction']):.1f} {DEGREE}C。"
               "这是用假设值算出的结果，不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- 3 copper area (interactive)

def area_row(area: float) -> dict:
    return next(r for r in lab()["against_area"]["rows"] if abs(v(r["copper_area_per_face"]) - area) < 1e-9)


def area_texts(area: float) -> tuple[str, str, str]:
    row = area_row(area)
    flag = "" if row["within_design_limit"] else T(", over limit", "（超过上限）")
    return (f"{v(row['junction_to_ambient']):.1f} K/W", f"{v(row['junction_temperature']):.1f} {DEGREE}C{flag}", f"{100 * v(row['fin_efficiency']):.0f} %")


def fig_area(area: float = tb.COPPER_AREA_CM2) -> Figure:
    vias, h = lab()["inputs"]["vias"], v(lab()["inputs"]["heat_transfer_coefficient"])
    resistance, junction, efficiency = area_texts(area)
    s = size("small")
    head = s * 4.75
    fig = Figure(head + 150.0 + s * 2.0, T("A large copper area gains less than its size: the far copper is cooler and does less",
                                              "铜面积越大，收益越不成比例：远处的铜温度较低，作用较小"),
                 T(f"Model result: junction to ambient in K/W against copper area per face in {SQ}, both axes logarithmic",
                   f"模型结果：结到环境热阻（K/W）与每面铜面积（{SQ}）的关系，两轴均为对数坐标"),
                 T("A falling curve of the resistance from junction to ambient against copper area. A dashed straight line shows a board "
                   "that would be at one temperature everywhere. The real curve follows it for small areas and bends away above it "
                   "as the area grows, towards a floor that no area gets below.",
                   "结到环境热阻随铜面积下降的曲线。虚线是整块板处处同温时的直线。面积小时实际曲线贴着它，面积增大后逐渐向上偏离，"
                   "趋向一个再大的面积也降不下去的下限。"), fixed=True)
    plot = Plot(fig, 44, head, 380, 150, AREA_RANGE, (math.log10(8.0), math.log10(700.0)))
    log_grid(plot, (20.0, 50.0, 100.0, 200.0, 500.0), "K/W")
    area_axis(plot)
    floor = v(lab()["against_area"]["floor"]["junction_to_ambient"])
    plot.reference(math.log10(floor), T(f"floor {floor:.1f} K/W", f"下限 {floor:.1f} K/W"), above=False)
    ideal = area_curve(lambda a: tb.R_JUNCTION_PAD + tb.board(a, vias, h)["film"])
    plot.curve([p for p in ((x, math.log10(y)) for x, y in ideal)], "s2 dash thick")
    real = area_curve(lambda a: tb.R_JUNCTION_PAD + tb.board(a, vias, h)["board"])
    plot.curve([(x, math.log10(y)) for x, y in real], "s1 thick")
    plot.marker(math.log10(area), math.log10(v(area_row(area)["junction_to_ambient"])), "s1f")
    fig.text(6.0, s * 1.0, T(f"copper {area:.0f} {SQ} per face: {resistance}", f"每面铜 {area:.0f} {SQ}：{resistance}"), "s")
    fig.text(6.0, s * 2.35, T(f"junction {junction}", f"结温 {junction}"), "s secf")
    fig.text(6.0, s * 3.7, T(f"fin efficiency {efficiency}", f"翅片效率 {efficiency}"), "s secf")
    if not area_row(area)["within_design_limit"]:
        # A step beyond the limit is arithmetic: the frame says so where the curve leaves room, at the upper right.
        for k, line in enumerate((T("no device survives this:", "任何器件都承受不了："), T("the model is only arithmetic", "模型在这里只是算术"))):
            fig.text(plot.x + plot.w - units(4), plot.y + s * (2.0 + 1.35 * k), line, "s secf", "end")
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T("the board", "实际电路板")), ("dash", "s2", T("a board at one temperature", "处处同温的板"))])
    return fig


def describe_area(area: float) -> dict:
    row = area_row(area)
    inside = row["within_design_limit"]
    return {
        "number": area,
        "value": both(lambda: f"{area:.0f} {SQ}"),
        "alt": both(lambda: T(f"Copper {area:.0f} square centimetres per face: junction to ambient {v(row['junction_to_ambient']):.1f} kelvin per watt, "
                              f"junction at {v(row['junction_temperature']):.1f} degrees Celsius, "
                              + ("within the limit" if inside else "above the limit; no device survives this, the model is only arithmetic here")
                              + f"; fin efficiency {100 * v(row['fin_efficiency']):.0f} percent.",
                              f"每面铜面积 {area:.0f} 平方厘米：结到环境热阻 {v(row['junction_to_ambient']):.1f} K/W，小开关管结温 {v(row['junction_temperature']):.1f} 摄氏度，"
                              + ("在设计上限以内" if inside else "超过设计上限，任何器件都承受不了，模型在这里只是算术") + f"；翅片效率 {100 * v(row['fin_efficiency']):.0f}%。")),
        "readouts": [
            {"label": both(lambda: T("Junction to ambient", "结到环境热阻")), "value": both(lambda: area_texts(area)[0])},
            {"label": both(lambda: T("Junction temperature", "结温")), "value": both(lambda: area_texts(area)[1])},
            {"label": both(lambda: T("Fin efficiency", "翅片效率")), "value": both(lambda: area_texts(area)[2])},
        ],
    }


# ----------------------------------------------------------------------------- 4 thermal vias

def fig_vias() -> Figure:
    data = lab()["against_vias"]
    area, h = v(lab()["inputs"]["copper_area_per_face"]), v(lab()["inputs"]["heat_transfer_coefficient"])
    near = v(data["small_near_copper"]["copper_area_near_face"])
    fig = Figure(190.0, T("The first few vias pay; after nine there is little left to gain", "头几个过孔很有用；过了九个就所剩无几"),
                 T(f"Model result: junction to ambient in K/W against the number of thermal vias; {area:.0f} {SQ} of copper on the far face",
                   f"模型结果：结到环境热阻（K/W）与导热过孔数的关系；背面铜 {area:.0f} {SQ}"),
                 T("Two curves of the resistance from junction to ambient against the number of thermal vias from 0 to 25. With the same "
                   "copper on both faces the curve is nearly flat. With only one square centimetre of copper on the device's face it "
                   "falls steeply over the first vias and flattens after about nine.",
                   "结到环境热阻随导热过孔数（0 到 25）变化的两条曲线。两面铜面积相同时曲线几乎是平的。器件一面只有 1 平方厘米铜时，"
                   "曲线在头几个过孔处陡降，大约九个以后变平。"))
    s = size("small")
    plot = Plot(fig, 44, s * 1.0, 380, 150, (0.0, 25.0), (60.0, 130.0))
    plot.grid([60.0, 80.0, 100.0, 120.0], ["60", "80", "100", unit("120", "K/W")], zero=False)
    plot.xaxis()
    plot.xticks(list(tb.VIA_COUNTS), ["0", ""] + [str(count) for count in tb.VIA_COUNTS[2:-1]] + [T("25 vias", "25 个")])
    for key, cls, top in (("same_copper_on_both_faces", "s1", None), ("small_near_copper", "s2", near)):
        plot.curve([(count, tb.R_JUNCTION_PAD + tb.board(area, count, h, top)["board"]) for count in range(0, tb.MOST_VIAS + 1)], f"{cls} thick")
        for row in data[key]["rows"]:
            plot.marker(row["vias"], v(row["junction_to_ambient"]), f"{cls}f")
    rows = data["small_near_copper"]["rows"]
    plot.label(0.0, v(rows[0]["junction_to_ambient"]), f"{v(rows[0]['junction_to_ambient']):.1f}", dx=units(8), dy=s * 0.35, cls="s num")
    plot.label(25.0, v(rows[-1]["junction_to_ambient"]), f"{v(rows[-1]['junction_to_ambient']):.1f}", "end", dy=-s * 0.6, cls="s num")
    same = data["same_copper_on_both_faces"]["rows"]
    plot.label(25.0, v(same[-1]["junction_to_ambient"]), f"{v(same[-1]['junction_to_ambient']):.1f}", "end", dy=s * 1.3, cls="s num")
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T(f"{area:.0f} {SQ} on both faces", f"两面各 {area:.0f} {SQ}")),
                ("line", "s2", T(f"only {near:.0f} {SQ} on the device's face", f"器件一面只有 {near:.0f} {SQ}"))])
    fig.note(T(f"The copper wall of one via: {v(lab()['elements']['one_via']):.0f} K/W from face to face (assumed geometry). A calculation, not a measurement.",
               f"单个过孔的铜壁：两面之间 {v(lab()['elements']['one_via']):.0f} K/W（假设的几何尺寸）。计算结果，不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- 5 the least certain number

def fig_air() -> Figure:
    vias = lab()["inputs"]["vias"]
    area = v(lab()["inputs"]["copper_area_per_face"])
    rows = lab()["sensitivity"]["rows"]
    fig = Figure(196.0, T("Halve the heat-transfer coefficient and the resistance nearly doubles",
                          "传热系数减半，热阻几乎加倍"),
                 T(f"Model result: junction to ambient in K/W against copper area per face in {SQ} for three coefficients of the air, both axes logarithmic",
                   f"模型结果：三种空气传热系数下，结到环境热阻（K/W）与每面铜面积（{SQ}）的关系，两轴均为对数坐标"),
                 T("Three falling curves of the resistance from junction to ambient against copper area, for heat-transfer coefficients of "
                   "5, 10 and 20 watts per square metre and kelvin. The curve for 5 lies highest and the curve for 20 lowest; at the "
                   "copper area of the design the three values are marked.",
                   "结到环境热阻随铜面积下降的三条曲线，传热系数分别为 5、10 和 20 W/(m²·K)。系数为 5 的曲线最高，20 的最低；"
                   "在设计所用的铜面积处标出了三个数值。"))
    s = size("small")
    plot = Plot(fig, 44, s * 1.0, 380, 150, AREA_RANGE, (math.log10(15.0), math.log10(1300.0)))
    log_grid(plot, (20.0, 50.0, 100.0, 200.0, 500.0, 1000.0), "K/W")
    area_axis(plot)
    entries = []
    for row, cls in zip(rows, ("s1", "s2", "s3")):
        h = v(row["heat_transfer_coefficient"])
        curve = area_curve(lambda a: tb.R_JUNCTION_PAD + tb.board(a, vias, h)["board"])
        plot.curve([(x, math.log10(y)) for x, y in curve], f"{cls} thick")
        plot.marker(math.log10(area), math.log10(v(row["junction_to_ambient"])), f"{cls}f")
        entries.append(("line", cls, f"{h:.0f} W/(m\u00b2\u00b7K): {v(row['junction_to_ambient']):.1f} K/W"))
    fig.cursor = s * 1.6
    fig.legend(entries)
    fig.note(T(f"The values are those at {area:.0f} {SQ} per face. The coefficient stands for convection and radiation in still air and is the least certain number of the model.",
               f"图例中的数值对应每面 {area:.0f} {SQ}。该系数合并了静止空气中的对流和辐射，是模型中最不确定的数。"))
    return fig


# ----------------------------------------------------------------------------- 6 the decision

def fig_decision() -> Figure:
    vias, h = lab()["inputs"]["vias"], v(lab()["inputs"]["heat_transfer_coefficient"])
    area = v(lab()["inputs"]["copper_area_per_face"])
    d = lab()["decision"]
    big = v(d["inverter_position"]["loss"])
    floor = v(lab()["against_area"]["floor"]["allowable_loss"])
    fig = Figure(206.0, T(f"The board can carry {loss():.1f} W; it cannot carry {big:.1f} W with any copper area",
                          f"电路板带得走 {loss():.1f} W；{big:.1f} W 用多大的铜面积也带不走"),
                 T(f"Model result: loss in W that puts the junction at {v(d['design_limit']):.0f} {DEGREE}C in {ambient():.0f} {DEGREE}C air, against copper area per face in {SQ} (logarithmic)",
                   f"模型结果：{ambient():.0f} {DEGREE}C 空气中使结温达到 {v(d['design_limit']):.0f} {DEGREE}C 的损耗，单位 W，与每面铜面积（{SQ}，对数坐标）的关系"),
                 T("A rising curve of the allowable loss against copper area, with the region below it shaded. It flattens towards a "
                   "dashed ceiling. The small switch of the buck cell lies well inside the shaded region. The loss of one position of "
                   "the inverter is a dashed line far above the curve and above the ceiling.",
                   "允许损耗随铜面积上升的曲线，曲线下方涂有底色。曲线逐渐变平，趋向一条虚线上限。Buck 开关单元的小开关管落在底色区域之内。"
                   "逆变器一个开关位置的损耗是一条远在曲线和上限之上的虚线。"))
    s = size("small")
    plot = Plot(fig, 44, s * 1.0, 380, 166, AREA_RANGE, (0.0, 11.5))
    curve = area_curve(lambda a: tb.allowable_loss(a, vias, h, ambient()))
    plot.area(curve, "t1")
    plot.grid([0.0, 2.0, 4.0, 6.0, 8.0, 10.0], ["0", "2", "4", "6", "8", unit("10", "W")])
    area_axis(plot)
    plot.reference(big, T(f"one inverter position: {big:.1f} W", f"逆变器一个开关位置：{big:.1f} W"))
    plot.reference(floor, T(f"ceiling with any area: {floor:.1f} W", f"面积再大的上限：{floor:.1f} W"))
    plot.curve(curve, "s1 thick")
    plot.marker(math.log10(area), loss(), "s2f")
    plot.label(math.log10(area), loss(), f"{loss():.2f} W", dx=units(9), dy=s * 0.3, cls="s num")
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T("allowable loss of the board", "电路板的允许损耗")), ("dot", "s2f", T("buck switch", "Buck 开关管"))])
    fig.note(T("Below the curve the board alone keeps the junction within its design limit; above it a heat sink is needed. Assumed values, not a measurement.",
               "曲线以下，仅靠电路板就能把结温保持在设计上限以内；曲线以上需要散热器。假设值，不是测量值。"))
    return fig


FIGURES = {
    "t6-cross-section": fig_cross_section,
    "t6-shares": fig_shares,
    "t6-area": fig_area,
    "t6-vias": fig_vias,
    "t6-air": fig_air,
    "t6-decision": fig_decision,
}

INTERACTIVE = {
    "t6-area": {
        "parameter": {"id": "copper-area", "kind": "range", "label": lambda: T("Copper area per face", "每面铜面积")},
        "steps": tb.AREAS_CM2,
        "default": tb.COPPER_AREA_CM2,
        "frame": fig_area,
        "describe": describe_area,
    },
}
