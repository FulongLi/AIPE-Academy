"""Figures of the lesson losses-efficiency-and-ratings-of-machines (md02-*), drawn from labs/machines-and-drives/md_losses_ratings.py.

The flow of power from the terminals to the shaft of the DC machine of the course drive, its losses against the
current and against the speed, its efficiency against the load, the region its rated values fence in, and the rise of
its winding during an overload (md02-overload, which can be stepped through on the website). Original drawings: the
flow of power is plain geometry and the rest are plots; nothing here is traced or redrawn from a book, paper,
datasheet, standard or website. Every number is computed by the lab.
"""
from __future__ import annotations

import functools
import math

import md_losses_ratings as lab
from figure_tools import Figure, Plot, T, both, narrow, num, size, sym, unit, units, v

OUT = "assets/machines-and-drives/machine-fundamentals"
PREFIX = "md02-"
TIMES = "\u00d7"

# One colour for each loss, in every figure of the lesson.
FIELD, COPPER, FRICTION, IRON = "s1f", "s2f", "s3f", "s4f"


@functools.lru_cache(maxsize=None)
def R() -> dict:
    return lab.analyse()


def line(factor: float = 1.5) -> float:
    return size("text") * factor


def tall() -> float:
    """Height of a plot: the narrow edition is shown smaller, so its plots are drawn taller."""
    return 190.0 if narrow() else 150.0


def kw(power: float) -> str:
    return num(power / 1e3, 2, "kW")


def watts(power: float) -> str:
    return num(power, 0, "W")


def percent(share: float, digits: int = 1) -> str:
    return num(100.0 * share, digits, "%")


def names() -> dict:
    return {"field": T("field", "励磁"), "copper": T("armature copper", "电枢铜耗"), "iron": T("iron", "铁耗"), "friction": T("friction", "摩擦")}


def loss_legend(fig: Figure, order: tuple) -> None:
    colours = {"field": FIELD, "copper": COPPER, "friction": FRICTION, "iron": IRON}
    fig.legend([("box", colours[key], names()[key]) for key in order])


# ---- figure 1: the key picture, the flow of power from the terminals to the shaft
def fig_flow() -> Figure:
    p = R()["point"]
    power_in, gap, shaft = v(p["input_power"]), v(p["air_gap_power"]), v(p["shaft_power"])
    losses = [("field", v(p["field_power"]), FIELD), ("copper", v(p["copper_loss"]), COPPER), None,
              ("iron", v(p["iron_loss"]), IRON), ("friction", v(p["friction_loss"]), FRICTION)]
    fig = Figure(196.0 if not narrow() else 402.0,
                 T(f"Of {kw(power_in)} at the terminals, {kw(shaft)} arrive at the shaft: an efficiency of {percent(v(p['efficiency']))}",
                   f"端子输入 {kw(power_in)}，到达转轴 {kw(shaft)}：效率 {percent(v(p['efficiency']))}"),
                 T("The DC machine of the course drive at its rated point: the flow of power, with each loss drawn to scale; all values assumed",
                   "课程传动系统的直流电机在额定点：功率的流向，各项损耗按比例画出；全部为假设值"),
                 T(f"A band that narrows from the terminals to the shaft. It starts with {kw(power_in)}: the armature and the field supply together. "
                   f"Four thin strips leave it in turn: {watts(v(p['field_power']))} for the field, {watts(v(p['copper_loss']))} in the copper of the "
                   f"armature, then, after the air gap where {kw(gap)} remain, {watts(v(p['iron_loss']))} in the iron and "
                   f"{watts(v(p['friction_loss']))} of friction. {kw(shaft)} are left at the shaft.",
                   f"一条从端子到转轴逐渐变窄的功率带。起点为 {kw(power_in)}：电枢电源与励磁电源之和。四条细带依次分出："
                   f"励磁 {watts(v(p['field_power']))}，电枢铜耗 {watts(v(p['copper_loss']))}；过气隙时还剩 {kw(gap)}，"
                   f"之后是铁耗 {watts(v(p['iron_loss']))} 和摩擦 {watts(v(p['friction_loss']))}。到达转轴的是 {kw(shaft)}。"))
    wide = not narrow()
    start, length, edge, thick = (30.0, 366.0, 32.0, 92.0) if wide else (36.0, 352.0, 18.0, 104.0)
    scale = thick / power_in
    spots = [0.16, 0.34, 0.52, 0.68, 0.85]          # along the band: field, copper, air gap, iron, friction
    place = (lambda along, across: (along, across)) if wide else (lambda along, across: (across, along))
    # The band: its far edge stays straight, its near edge steps in where a loss leaves.
    outline, width = [place(start, edge)], power_in
    outline.append(place(start, edge + width * scale))
    for spot, loss in zip(spots, losses):
        if loss is None:
            continue
        at = start + spot * length
        outline.append(place(at, edge + width * scale))
        width -= loss[1]
        outline.append(place(at, edge + width * scale))
    tip = start + length
    outline += [place(tip - 14.0, edge + width * scale), place(tip, edge + 0.5 * width * scale), place(tip - 14.0, edge)]
    fig.polygon(outline, "neutral f")
    # The strips of loss, to scale, and their names.
    width, reach = power_in, edge + thick + (26.0 if wide else 30.0)
    for spot, loss in zip(spots, losses):
        at = start + spot * length
        if loss is None:
            a, b = place(at, edge), place(at, edge + width * scale)
            fig.line(a[0], a[1], b[0], b[1], "sec dash thin")
            continue
        key, value, colour = loss
        span = value * scale
        corner = place(at - span, edge + (width - value) * scale)
        if wide:
            fig.fill_rect(corner[0], corner[1], span, reach - corner[1], colour)
            fig.text(at - span / 2.0, reach + line(1.0), names()[key], "s", "middle")
            fig.text(at - span / 2.0, reach + line(2.0), watts(value), "s num", "middle")
        else:
            fig.fill_rect(corner[0], corner[1], reach - corner[0], span, colour)
            fig.text(reach + 6.0, at - span / 2.0 + size("small") * 0.35, f"{names()[key]} {watts(value)}", "s")
        width -= value
    # The power that is left, at the three places a reader asks for it.
    marks = [(0.04, T("in", "输入"), power_in), (0.52, T("air gap", "气隙"), gap), (1.0, T("shaft", "转轴"), shaft)]
    for spot, name, value in marks:
        at = start + spot * length
        if wide:
            anchor = "start" if spot < 0.1 else "end" if spot > 0.9 else "middle"
            fig.text(at - (30.0 if spot < 0.1 else 0.0), edge - size("small") * 0.7, f"{name} {kw(value)}", "s num", anchor)
        else:
            y = at + (size("small") * 0.9 if spot < 0.9 else -size("small") * 0.4) if spot != 0.52 else at + size("small") * 0.35
            fig.text(reach + 6.0, y, f"{name} {kw(value)}", "s num")
    fig.note(T(f"The losses together: {watts(v(p['total_loss']))}. The power across the air gap is the product of back-EMF and current.",
               f"损耗合计 {watts(v(p['total_loss']))}。穿过气隙的功率等于反电动势与电流的乘积。"))
    return fig


# ---- figures 2 and 3: the losses against the current and against the speed
def stacked(plot: Plot, rows: list, x_of, order: tuple) -> None:
    keys = {"field": "field_power", "copper": "copper_loss", "friction": "friction_loss", "iron": "iron_loss"}
    colours = {"field": FIELD, "copper": COPPER, "friction": FRICTION, "iron": IRON}
    for top in range(len(order), 0, -1):            # the tallest sum first, so that each layer covers the one above it
        plot.area([(x_of(row), sum(v(row[keys[key]]) for key in order[:top])) for row in rows], colours[order[top - 1]])
    plot.curve([(x_of(row), v(row["total_loss"])) for row in rows], "ink")


def fig_current() -> Figure:
    rows, p = R()["against_current"]["at_the_speed"], R()["point"]
    first, last = rows[0], rows[-1]
    rated = v(last["current"])
    fig = Figure(tall() + 64.0, T("Only the copper loss follows the load: it grows with the square of the current, on top of losses that stay",
                          "只有铜耗随负载变化：它随电流的平方增大，其余损耗保持不变"),
                 T(f"Losses in W, stacked, against the armature current in A at the rated speed of {v(p['speed_rpm']):.0f} rpm",
                   f"额定转速 {v(p['speed_rpm']):.0f} rpm 下，各项损耗（W）叠加后随电枢电流（A）的变化"),
                 T(f"Four layers stacked over the armature current from zero to {rated:.0f} A. The field, {watts(v(last['field_power']))}, the friction, "
                   f"{watts(v(last['friction_loss']))}, and the iron loss, {watts(v(last['iron_loss']))}, are bands of constant height: together "
                   f"{watts(v(first['total_loss']))} even without current. On top lies the copper loss of the armature, a parabola that reaches "
                   f"{watts(v(last['copper_loss']))} at {rated:.0f} A, so that the losses add up to {watts(v(last['total_loss']))} there.",
                   f"四层损耗叠加，横轴为电枢电流，从零到 {rated:.0f} A。励磁 {watts(v(last['field_power']))}、摩擦 {watts(v(last['friction_loss']))} 和"
                   f"铁耗 {watts(v(last['iron_loss']))} 是高度不变的带：即使没有电流，合计也有 {watts(v(first['total_loss']))}。"
                   f"最上面是电枢铜耗，一条抛物线，{rated:.0f} A 时达到 {watts(v(last['copper_loss']))}，此时损耗合计 {watts(v(last['total_loss']))}。"))
    plot = Plot(fig, 46, 12, 360, tall(), (0.0, rated), (0.0, 1000.0))
    plot.grid([0.0, 500.0, 1000.0], ["0", "500", unit("1000", "W")])    # below the layers: no line shows through a band
    stacked(plot, rows, lambda row: v(row["current"]), ("field", "friction", "iron", "copper"))
    plot.xaxis()
    ticks = [0.0, 0.25 * rated, 0.5 * rated, 0.75 * rated, rated]
    plot.xticks(ticks, [f"{x:.0f}" for x in ticks[:-1]] + [f"{rated:.0f} A"])
    plot.marker(0.0, v(first["total_loss"]), "inkf")
    plot.marker(rated, v(last["total_loss"]), "inkf")
    plot.label(0.0, v(first["total_loss"]), watts(v(first["total_loss"])), "start", units(8), -units(8), "s num")
    plot.label(rated, v(last["total_loss"]), watts(v(last["total_loss"])), "end", -units(8), -units(8), "s num")
    fig.cursor = size("small") * 0.9
    loss_legend(fig, ("copper", "iron", "friction", "field"))
    return fig


def fig_speed() -> Figure:
    rows, p = R()["against_speed"], R()["point"]
    first, last = rows[0], rows[-1]
    rated = v(last["speed_rpm"])
    fig = Figure(tall() + 64.0, T("Friction and iron loss follow the speed; at standstill the copper and the field still take their power",
                          "摩擦和铁耗随转速变化；静止时铜耗和励磁照样消耗功率"),
                 T(f"Losses in W, stacked, against the speed in rpm at the rated current of {v(p['current']):.0f} A",
                   f"额定电流 {v(p['current']):.0f} A 下，各项损耗（W）叠加后随转速（rpm）的变化"),
                 T(f"Four layers stacked over the speed from standstill to {rated:.0f} rpm. The field, {watts(v(last['field_power']))}, and the copper "
                   f"loss of the armature, {watts(v(last['copper_loss']))}, are bands of constant height: {watts(v(first['total_loss']))} at standstill, "
                   f"where the shaft delivers nothing. Above them the friction grows in proportion to the speed, to {watts(v(last['friction_loss']))}, "
                   f"and the iron loss with its square, to {watts(v(last['iron_loss']))}. The total at {rated:.0f} rpm is {watts(v(last['total_loss']))}.",
                   f"四层损耗叠加，横轴为转速，从静止到 {rated:.0f} rpm。励磁 {watts(v(last['field_power']))} 和电枢铜耗 {watts(v(last['copper_loss']))} "
                   f"是高度不变的带：静止时合计 {watts(v(first['total_loss']))}，而此时转轴没有任何输出。其上，摩擦损耗与转速成正比，增至 "
                   f"{watts(v(last['friction_loss']))}；铁耗随转速的平方增大，增至 {watts(v(last['iron_loss']))}。{rated:.0f} rpm 时合计 {watts(v(last['total_loss']))}。"))
    plot = Plot(fig, 46, 12, 360, tall(), (0.0, rated), (0.0, 1000.0))
    plot.grid([0.0, 500.0, 1000.0], ["0", "500", unit("1000", "W")])    # below the layers: no line shows through a band
    stacked(plot, rows, lambda row: v(row["speed_rpm"]), ("field", "copper", "friction", "iron"))
    plot.xaxis()
    plot.xticks([0.0, 0.5 * rated, rated], ["0", f"{0.5 * rated:.0f}", f"{rated:.0f} rpm"])
    plot.marker(0.0, v(first["total_loss"]), "inkf")
    plot.marker(rated, v(last["total_loss"]), "inkf")
    plot.label(0.0, v(first["total_loss"]), watts(v(first["total_loss"])), "start", units(8), -units(8), "s num")
    plot.label(rated, v(last["total_loss"]), watts(v(last["total_loss"])), "end", -units(8), -units(8), "s num")
    fig.cursor = size("small") * 0.9
    loss_legend(fig, ("iron", "friction", "copper", "field"))
    return fig


# ---- figure 4: the efficiency against the load
def fig_efficiency() -> Figure:
    full, half = R()["against_current"]["at_the_speed"], R()["against_current"]["at_half_the_speed"]
    rated = v(full[-1]["current"])
    marks = [full[25], full[50], full[-1]]
    fig = Figure(tall() + 64.0, T("The efficiency is flat near the rated load and collapses at light load, where the constant losses are all that is left",
                          "效率在额定负载附近变化平缓，轻载时急剧下降：这时只剩下不变的损耗"),
                 T("Efficiency in % against the armature current in A, at the rated speed and at half of it",
                   "效率（%）随电枢电流（A）的变化，分别在额定转速和一半额定转速下"),
                 T(f"Two curves over the armature current from zero to {rated:.0f} A. Each curve starts where the machine first delivers power to the shaft; below that current "
                   f"the efficiency is drawn as zero. At the rated speed it rises steeply from there, is "
                   f"{percent(v(marks[0]['efficiency']))} at {v(marks[0]['current']):.0f} A and {percent(v(marks[1]['efficiency']))} at "
                   f"{v(marks[1]['current']):.0f} A, and flattens towards {percent(v(marks[2]['efficiency']))} at {rated:.0f} A. At half the speed the "
                   f"curve has the same shape and, at all but the smallest currents, lies lower: {percent(v(half[-1]['efficiency']))} at {rated:.0f} A.",
                   f"两条曲线，横轴为电枢电流，从零到 {rated:.0f} A。每条曲线从电机开始向转轴输出功率的电流处起始，小于这个电流时效率按零画出。额定转速下效率从那里迅速上升，{v(marks[0]['current']):.0f} A 时为 "
                   f"{percent(v(marks[0]['efficiency']))}，{v(marks[1]['current']):.0f} A 时为 {percent(v(marks[1]['efficiency']))}，"
                   f"到 {rated:.0f} A 时趋于平缓，为 {percent(v(marks[2]['efficiency']))}。一半转速下曲线形状相同，除了电流极小的一段以外位置更低："
                   f"{rated:.0f} A 时为 {percent(v(half[-1]['efficiency']))}。"))
    plot = Plot(fig, 46, 12, 360, tall(), (0.0, rated), (0.0, 100.0))
    plot.grid([0.0, 50.0, 100.0], ["0", "50", unit("100", "%")])
    ticks = [0.0, 0.25 * rated, 0.5 * rated, 0.75 * rated, rated]
    for x in ticks[1:]:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, [f"{x:.0f}" for x in ticks[:-1]] + [f"{rated:.0f} A"])
    plot.curve([(v(row["current"]), 100.0 * v(row["efficiency"])) for row in half], "s2 thick")
    plot.curve([(v(row["current"]), 100.0 * v(row["efficiency"])) for row in full], "s1 thick")
    for k, row in enumerate(marks):
        plot.marker(v(row["current"]), 100.0 * v(row["efficiency"]), "s1f")
        if k == 2:
            plot.label(v(row["current"]), 100.0 * v(row["efficiency"]), percent(v(row["efficiency"])), "end", -units(4), -units(9), "s num")
        else:                             # below the two curves, where nothing else is drawn
            plot.label(v(row["current"]), 100.0 * v(row["efficiency"]), percent(v(row["efficiency"])), "start", units(4), size("small") * 1.9, "s num")
    plot.marker(rated, 100.0 * v(half[-1]["efficiency"]), "s2f")
    plot.label(rated, 100.0 * v(half[-1]["efficiency"]), percent(v(half[-1]["efficiency"])), "end", -units(8), size("small") * 1.3, "s num")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("at the rated speed", "额定转速")), ("line", "s2", T("at half the rated speed", "一半额定转速"))])
    fig.note(T("Below the current that only covers the machine's own losses the shaft delivers nothing: the efficiency is drawn as zero there.",
               "电流小到只够抵偿电机自身的损耗时，转轴没有输出：这一段的效率按零画出。"))
    return fig


# ---- figure 5: what the rated values fence in
def fig_ratings() -> Figure:
    r = R()["ratings"]
    current, voltage, speed, free = v(r["current"]), v(r["voltage"]), v(r["speed_rpm"]), v(r["speed_at_rated_voltage_without_current_rpm"])
    fig = Figure(226.0 if not narrow() else 250.0,
                 T("The rated values fence in where the machine may work without end: each stands for a different limit",
                   "额定值圈出电机可以长期工作的范围：每个额定值对应一种不同的限制"),
                 T("Armature current in A against speed in rpm: the region of continuous operation of the DC machine of the course drive; assumed values",
                   "电枢电流（A）与转速（rpm）：课程传动系统直流电机可以连续运行的区域；假设值"),
                 T(f"A plane of armature current against speed. A shaded region reaches from standstill to the right and from zero current upwards. "
                   f"Its upper edge is the rated current of {current:.0f} A, which stands for the temperature of the winding. Its right edge leans "
                   f"slightly to the left: it is where the rated voltage of {voltage:.0f} V is used up, at {free:.0f} rpm without current and at "
                   f"{speed:.0f} rpm, the rated speed, with the rated current; the voltage stands for the insulation. The corner of the two edges is the rated point, "
                   f"{kw(v(r['shaft_power']))} at the shaft. Above the upper edge a band is marked as overload, allowed for a limited time only.",
                   f"电枢电流与转速的平面。阴影区域从静止向右、从零电流向上展开。上边界是额定电流 {current:.0f} A，它对应绕组的温度。"
                   f"右边界略向左倾斜：这是额定电压 {voltage:.0f} V 用尽的地方，无电流时为 {free:.0f} rpm，额定电流时为 {speed:.0f} rpm，即额定转速；"
                   f"电压对应绝缘。两条边界的交点是额定点，转轴功率 {kw(v(r['shaft_power']))}。上边界以上的一条带标为过载，只允许有限的时间。"))
    height = 160.0 if not narrow() else 184.0
    plot = Plot(fig, 46, 12, 372, height, (0.0, 1800.0), (0.0, 26.0))
    top = 26.0
    fig.polygon([(plot.px(0.0), plot.py(current)), (plot.px(speed), plot.py(current)),
                 (plot.px(lab.drive.rpm((voltage - lab.drive.DC_RESISTANCE * top) / lab.drive.DC_CONSTANT)), plot.py(top)), (plot.px(0.0), plot.py(top))], "t2")
    fig.polygon([(plot.px(0.0), plot.py(0.0)), (plot.px(free), plot.py(0.0)), (plot.px(speed), plot.py(current)), (plot.px(0.0), plot.py(current))], "t1")
    plot.grid([0.0, current], ["0", f"{current:.0f} A"])
    plot.xaxis()
    plot.xticks([0.0, speed], ["0", f"{speed:.0f} rpm"])
    plot.curve([(0.0, current), (speed, current)], "s2 thick")
    plot.curve([(free, 0.0), (speed, current)], "s1 thick")
    plot.marker(speed, current, "inkf")
    step = size("small") * 1.3
    plot.label(0.0, current, T(f"rated current {current:.0f} A:", f"额定电流 {current:.0f} A："), "start", units(8), step * 1.1, "s")
    plot.label(0.0, current, T("temperature", "温度"), "start", units(8), step * 2.1, "s secf")
    plot.label(speed, 0.0, T(f"rated voltage {voltage:.0f} V:", f"额定电压 {voltage:.0f} V："), "end", -units(14), -step * 1.6, "s")
    plot.label(speed, 0.0, T("insulation", "绝缘"), "end", -units(14), -step * 0.6, "s secf")
    plot.label(0.0, top, T("overload: for a limited time", "过载：只能持续有限时间"), "start", units(8), step * 1.2, "s secf")
    plot.label(speed, current, kw(v(r["shaft_power"])), "start", units(10), step * 0.3, "s num")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s2", T("limit of the current", "电流的限制")), ("line", "s1", T("limit of the voltage", "电压的限制"))])
    fig.note(T(f"Without current the rated voltage is used up at {free:.0f} rpm; the rated speed, {speed:.0f} rpm, is where rated voltage and rated "
               f"current meet. Two more limits are not lines in this plane: the rated field is the flux the iron carries before it saturates, and the "
               f"largest speed the rotor may turn at is a mechanical limit, which this design does not state.",
               f"无电流时，额定电压在 {free:.0f} rpm 用尽；额定转速 {speed:.0f} rpm 是额定电压与额定电流同时达到的转速。还有两种限制不是这个平面上的线："
               f"额定励磁是铁心饱和之前所能承载的磁通；转子允许的最高转速是机械上的限制，本设计没有给出。"))
    return fig


# ---- figure 6 (interactive): the rise of the winding during an overload
def overload_row(overload: float) -> dict:
    return next(row for row in R()["thermal"]["steps"] if abs(v(row["overload"]) - overload) < 1e-9)


def minutes(row: dict) -> str:
    return num(v(row["allowed_time_min"]), 1, "min")


def multiple(overload: float) -> str:
    return T(f"{overload:.1f} {TIMES} rated", f"额定值的 {overload:.1f} 倍")


def fig_overload(overload: float = lab.DEFAULT_OVERLOAD) -> Figure:
    t, row = R()["thermal"], overload_row(overload)
    preload = v(R()["inputs"]["preload"])
    tau, start, allowed = v(t["time_constant_min"]), v(t["rise_before_the_overload"]), v(t["allowed_rise"])
    time, steady = v(row["allowed_time_min"]), v(row["steady_rise"])
    top, last = 180.0, 24.0
    rows = 4 * line() + size("small") * 0.6
    deep = 230.0 if narrow() else 144.0
    fig = Figure(rows + deep + 6.0 + size("small") * 2.2,
                 T("The harder the overload, the sooner the winding is as warm as the rating allows: the copper loss grows with the square of the current",
                   "过载越重，绕组越快达到额定值允许的温升：铜耗随电流的平方增大"),
                 T(f"Temperature rise of the winding in % of the rise of continuous rated operation, against time in min; before the overload the "
                   f"machine carried {v(t['preload_share']):.0f} % of its rated current; time constant {tau:.0f} min",
                   f"绕组温升（以额定连续运行时的温升为 100 %）随时间（min）的变化；过载前电机带 {v(t['preload_share']):.0f} % 的额定电流；时间常数 {tau:.0f} min"),
                 T(f"Drawn for an overload of {overload:.1f} times the rated current, {num(v(row['current']), 1, 'A')}. Four lines of text give the "
                   f"current, the copper loss of {watts(v(row['copper_loss']))}, the rise the winding would settle at, {num(steady, 0, '%')}, and the "
                   f"time the overload may last, {minutes(row)}. Below, a plot: the rise starts at {num(start, 0, '%')} and climbs along an exponential "
                   f"curve; a dot marks where it crosses the dashed line of {num(allowed, 0, '%')}, after {minutes(row)}. Beyond the dot the curve "
                   f"continues dashed, as it would if the overload went on; the plot ends at {num(top, 0, '%')}, and a dashed curve that climbs "
                   f"higher leaves it at the top.",
                   f"图中过载为额定电流的 {overload:.1f} 倍，即 {num(v(row['current']), 1, 'A')}。四行文字给出电流、铜耗 {watts(v(row['copper_loss']))}、"
                   f"绕组最终会稳定到的温升 {num(steady, 0, '%')}，以及过载可以持续的时间 {minutes(row)}。下方的曲线：温升从 {num(start, 0, '%')} 开始，"
                   f"沿指数曲线上升；圆点标出它在 {minutes(row)} 后越过 {num(allowed, 0, '%')} 虚线的位置。圆点之后曲线用虚线延续，表示过载继续下去的情形；"
                   f"图框上端为 {num(top, 0, '%')}，升得更高的虚线从上端离开图框。"),
                 fixed=True)
    y = line(0.9)
    fig.text(6, y, T("Current: ", "电流：") + multiple(overload) + f" = {num(v(row['current']), 1, 'A')}")
    fig.text(6, y + line(), T("Copper loss: ", "铜耗：") + watts(v(row["copper_loss"])))
    fig.text(6, y + 2 * line(), T("Would settle at: ", "最终会稳定在：") + num(steady, 0, "%"))
    fig.text(6, y + 3 * line(), T("May last: ", "可以持续：") + minutes(row))
    plot = Plot(fig, 46, rows + 6.0, 372, deep, (0.0, last), (0.0, top))
    sign = "" if narrow() else "%"            # the narrow margin has no room for "100 %"
    plot.grid([0.0, start, allowed, top], ["0", num(start, 0, sign), num(allowed, 0, sign), num(top, 0, sign)])
    ticks = [0.0, 5.0, 10.0, 15.0, 20.0]
    for x in ticks[1:]:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, ["0", "5", "10", "15", "20 min"])
    fig.line(plot.x, plot.py(allowed), plot.x + plot.w, plot.py(allowed), "sec dash")
    rise = lambda minute: 100.0 * lab.rise(60.0 * minute, overload, preload)
    before = [(time * k / 60.0, rise(time * k / 60.0)) for k in range(61)]
    end = last if steady <= top else min(last, tau * math.log((steady - start) / (steady - top)))
    after = [(time + (end - time) * k / 60.0, rise(time + (end - time) * k / 60.0)) for k in range(61)]
    plot.curve(after, "s2 dash")
    plot.curve(before, "s1 thick")
    fig.line(plot.px(time), plot.py(allowed), plot.px(time), plot.py(0.0), "sec dash thin")
    plot.marker(0.0, start, "s1f")
    plot.marker(time, allowed, "s1f")
    if time < 12.0:
        plot.label(time, allowed, minutes(row), "start", units(8), size("small") * 1.5, "s num")
    else:
        plot.label(time, allowed, minutes(row), "end", -units(8), -units(8), "s num")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("during the overload", "过载期间")), ("dash", "s2", T("if it went on", "若继续过载")),
                ("dash", "sec", T("the rating allows", "额定值允许"))])
    fig.note(T(f"The plot ends at {num(top, 0, '%')}: a dashed curve that climbs higher leaves it at the top.",
               f"图框上端为 {num(top, 0, '%')}：升得更高的虚线从上端离开图框。"))
    return fig


def overload_step(overload: float) -> dict:
    row, t = overload_row(overload), R()["thermal"]
    return {
        "number": overload,
        "value": both(lambda: multiple(overload)),
        "alt": both(lambda: T(
            f"At {overload:.1f} times the rated current, {num(v(row['current']), 1, 'A')}, the armature copper loss is {watts(v(row['copper_loss']))}. "
            f"The winding would settle at {num(v(row['steady_rise']), 0, '%')} of the rise the rating allows; starting from "
            f"{num(v(t['rise_before_the_overload']), 0, '%')}, it reaches {num(v(t['allowed_rise']), 0, '%')} after {minutes(row)}.",
            f"电流为额定值的 {overload:.1f} 倍，即 {num(v(row['current']), 1, 'A')} 时，电枢铜耗为 {watts(v(row['copper_loss']))}。"
            f"绕组最终会稳定在额定值允许温升的 {num(v(row['steady_rise']), 0, '%')}；从 {num(v(t['rise_before_the_overload']), 0, '%')} 开始，"
            f"经过 {minutes(row)} 达到 {num(v(t['allowed_rise']), 0, '%')}。")),
        "readouts": [
            {"label": both(lambda: T("Copper loss in the armature", "电枢铜耗")), "value": both(lambda: watts(v(row["copper_loss"])))},
            {"label": both(lambda: T("Rise the winding would settle at", "绕组最终会稳定到的温升")), "value": both(lambda: num(v(row["steady_rise"]), 0, "%"))},
            {"label": both(lambda: T("Time the overload may last", "过载可以持续的时间")), "value": both(lambda: minutes(row))},
        ],
    }


FIGURES = {
    "md02-flow": fig_flow,
    "md02-current": fig_current,
    "md02-speed": fig_speed,
    "md02-efficiency": fig_efficiency,
    "md02-ratings": fig_ratings,
    "md02-overload": fig_overload,
}

INTERACTIVE = {
    "md02-overload": {
        "parameter": {"id": "overload-current", "kind": "range", "label": lambda: T("Overload current", "过载电流")},
        "steps": tuple(float(x) for x in lab.OVERLOADS), "default": lab.DEFAULT_OVERLOAD, "frame": fig_overload, "describe": overload_step,
    },
}
