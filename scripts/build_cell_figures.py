"""Draw the figures of the lesson on the switching cell as SVG, from the numbers its lab computes.

    switching-cells-and-steady-state-balance    c1-*   labs/power-electronics/switching_cell.py

Every figure is written in English and Chinese, wide (720 px) and narrow (290 px), in the shared AIPE figure style
(scripts/figure_style.py). Two figures are interactive: beside the plain figure lie the frames of its other steps
(c1-states.f02.svg, c1-duty.f01.svg ...) and a manifest (c1-states.interactive.json), as docs/website-integration.md
describes. A frame is a complete static figure on the same canvas as the plain one. Original drawings: nothing here
is traced or redrawn from a book, paper or website.

    python scripts/build_cell_figures.py           write the figures
    python scripts/build_cell_figures.py --check   fail if a committed file differs from the drawing code
"""
from __future__ import annotations

import argparse
import functools
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import switching_cell as cell_lab  # noqa: E402
import figure_style as lib  # noqa: E402
import interactive_figures as interactive  # noqa: E402
from build_foundation_figures import capacitor_v, inductor_h  # noqa: E402
from figure_style import Figure, Plot, size, sym, units  # noqa: E402

OUT = "assets/power-electronics/switching-cell"
LANG = "en"
MINUS = "\u2212"
MU = "\u03bc"


def T(en: str, zh: str) -> str:
    return zh if LANG == "zh-CN" else en


def v(quantity: dict) -> float:
    return quantity["value"]


@functools.lru_cache(maxsize=None)
def cell() -> dict:
    return cell_lab.analyse()


def unit(text: str, name: str) -> str:
    return text if lib.EDITION == "narrow" and len(text) + 1 + len(name) > 4 else f"{text} {name}"


def switch(fig: Figure, x: float, y_top: float, y_bottom: float, closed: bool, cls: str = "s1") -> None:
    """A switch as two terminals and a blade; a closed switch is drawn thick in the given colour."""
    a, b = y_top + 0.3 * (y_bottom - y_top), y_bottom - 0.3 * (y_bottom - y_top)
    live = cls if closed else "ink"
    fig.line(x, y_top, x, a, live + (" thick" if closed else ""))
    fig.line(x, b, x, y_bottom, live + (" thick" if closed else ""))
    if closed:
        fig.line(x, a, x, b, live + " thick")
    else:
        fig.line(x, b, x + 0.5 * (b - a), a + 2, "ink")
    fig.node(x, a, (cls + "f") if closed else "inkf")
    fig.node(x, b, (cls + "f") if closed else "inkf")


def dc_source(fig: Figure, x: float, y_plus: float, y_minus: float, cls: str = "ink") -> None:
    mid = (y_plus + y_minus) / 2.0
    fig.line(x, y_plus, x, mid - 4, cls)
    fig.line(x, mid + 4, x, y_minus, cls)
    fig.line(x - 10, mid - 4, x + 10, mid - 4, cls)
    fig.line(x - 5, mid + 4, x + 5, mid + 4, cls + " thick")


def resistor_v(fig: Figure, x: float, y0: float, y1: float, cls: str = "ink", h: float = 26.0) -> None:
    mid = (y0 + y1) / 2.0
    fig.line(x, y0, x, mid - h / 2, cls)
    fig.line(x, mid + h / 2, x, y1, cls)
    fig.rect(x - 6, mid - h / 2, 12, h, "neutral f", 2)


TOP, NODE, BOTTOM = 26.0, 92.0, 158.0
X_SRC, X_LEG, X_CAP, X_LOAD = 54.0, 168.0, 306.0, 380.0


def draw_cell(fig: Figure, state: str | None, boost: bool = False) -> None:
    """The cell with its two ports. state: 'upper', 'lower' or None (both switches drawn open).

    As a buck stage the source is at the left (high-voltage port) and capacitor and load at the right. With
    ``boost`` the source is at the right and capacitor and load at the left: the same cell read the other way.
    """
    path = "s1 thick"
    upper, lower = state == "upper", state == "lower"
    # Rails and the leg.
    fig.line(X_SRC, TOP, X_LEG, TOP, path if upper else "ink")
    fig.line(X_SRC, BOTTOM, X_LEG, BOTTOM, path if upper else "ink")
    fig.line(X_LEG, BOTTOM, X_LOAD, BOTTOM, path if (upper or lower) else "ink")
    switch(fig, X_LEG, TOP, NODE, upper)
    switch(fig, X_LEG, NODE, BOTTOM, lower)
    inductor_h(fig, X_LEG, X_CAP, NODE, "s1 thick" if (upper or lower) else "ink")
    fig.line(X_CAP, NODE, X_LOAD, NODE, path if (upper or lower) else "ink")
    fig.disc(X_LEG, NODE, units(4.2), "s2f")
    if not boost:
        fig.node(X_CAP, NODE)
        fig.node(X_CAP, BOTTOM)
    left_live = "s1" if upper else "ink"
    right_live = "s1" if (upper or lower) else "ink"
    if boost:
        capacitor_v(fig, X_SRC + 38, TOP, BOTTOM)
        fig.node(X_SRC + 38, TOP)
        fig.node(X_SRC + 38, BOTTOM)
        resistor_v(fig, X_SRC, TOP, BOTTOM, left_live)
        dc_source(fig, X_LOAD, NODE, BOTTOM, right_live)
    else:
        dc_source(fig, X_SRC, TOP, BOTTOM, left_live)
        capacitor_v(fig, X_CAP, NODE, BOTTOM)
        resistor_v(fig, X_LOAD, NODE, BOTTOM, right_live)
    # Names: the switches at their left, where the drawing is empty in both editions.
    fig.text(X_LEG - 10, (TOP + NODE) / 2 + 4, T("upper", "上管"), "s secf", "end")
    fig.text(X_LEG - 10, (NODE + BOTTOM) / 2 + 4, T("lower", "下管"), "s secf", "end")
    fig.text((X_LEG + X_CAP) / 2, NODE - 14, sym("L"), "", "middle", raw=True)


def node_legend(fig: Figure, extra: list | None = None) -> None:
    fig.cursor = size("small") * 0.5
    fig.legend([("dot", "s2f", T("switch node", "开关节点"))] + (extra or []))


def port_labels(fig: Figure, high: str, low: str, boost: bool = False) -> None:
    fig.text(X_SRC - 15, (TOP + BOTTOM) / 2 + 4, high, "", "end", raw=True)
    fig.text(X_LOAD + 16, (NODE + BOTTOM) / 2 + 4, low, "", raw=True)


def fig_cell() -> Figure:
    fig = Figure(184, T("Two switches, never on together, and an inductor at the node between them",
                        "两只开关，从不同时导通；它们之间的节点上接一只电感"),
                 T("A port of higher voltage at the left, a port of lower voltage at the right", "左边是电压较高的端口，右边是电压较低的端口"),
                 T("A circuit. At the left, a voltage source between an upper and a lower rail. In the middle, two switches in "
                   "series between the rails; the point between them is the switch node. From the switch node an inductor leads to "
                   "the right, to a capacitor and a load resistor that return to the lower rail.",
                   "一个电路。左边是接在上下两条母线之间的电压源。中间是串联在两条母线之间的两只开关，它们之间的点叫开关节点。"
                   "从开关节点引出一只电感通向右边，接到电容和负载电阻，电容和负载的另一端接回下母线。"))
    draw_cell(fig, None)
    port_labels(fig, sym("V", "high"), sym("V", "low"))
    fig.text(X_CAP + 14, (NODE + BOTTOM) / 2 + 4, sym("C"), "", raw=True)
    node_legend(fig)
    return fig


STATE_STEPS = ("upper", "lower")


def fig_states(state: str = "upper") -> Figure:
    states = {s["name"].split()[0]: s for s in cell()["states"]}
    row = states[state]
    line_step = size("small") * 1.5
    fig = Figure(176.0 + 3.2 * line_step, T("In each state one switch joins the inductor to a rail", "每个状态下，都有一只开关把电感接到一条母线上"),
                 T("The conducting path is drawn thick", "导通的路径用粗线画出"),
                 T("The cell in its two states. With the upper switch on, the switch node is at the upper rail: the source, the "
                   "upper switch, the inductor and the load form one loop, and the inductor current rises. With the lower switch on, "
                   "the switch node is at the lower rail: the inductor current circulates through the lower switch and the load, "
                   "and falls.",
                   "开关单元的两个状态。上管导通时，开关节点接到上母线：电源、上管、电感和负载构成一个回路，电感电流上升。"
                   "下管导通时，开关节点接到下母线：电感电流经下管和负载续流，并逐渐下降。"), fixed=True)
    draw_cell(fig, state)
    port_labels(fig, f"{v(cell()['inputs']['v_high']):.0f} V", f"{v(cell()['buck']['output_voltage']):.0f} V")
    node, across = v(row["switch_node"]), v(row["inductor_voltage"])
    sign = "+" if across > 0 else MINUS
    lines = (
        T("Upper switch on", "上管导通") if state == "upper" else T("Lower switch on", "下管导通"),
        T(f"switch node at {node:.0f} V", f"开关节点为 {node:.0f} V"),
        T(f"inductor voltage {sign}{abs(across):.0f} V: the current ", f"电感电压 {sign}{abs(across):.0f} V：电流") + (T("rises", "上升") if across > 0 else T("falls", "下降")),
    )
    for k, line in enumerate(lines):
        fig.text(6.0, 176.0 + (k + 0.9) * line_step, line, "s" if k == 0 else "s secf")
    node_legend(fig, [("line", "s1", T("conducting path", "导通的路径"))])
    return fig


def duty_row(duty: float) -> dict:
    return next(r for r in cell()["against_duty"] if abs(v(r["duty"]) - duty) < 1e-9)


def fig_duty(duty: float = 0.5) -> Figure:
    row = duty_row(duty)
    high = v(cell()["inputs"]["v_high"])
    out, current, ripple = v(row["output_voltage"]), v(row["inductor_current"]), v(row["inductor_ripple"])
    fig = Figure(80.0 + 88.0 + size("small") * 6.4, T("The duty cycle sets the average of the switch-node voltage; the filter keeps the average",
                        "占空比决定开关节点电压的平均值；滤波器只留下平均值"),
                 T(f"Switch-node voltage and inductor current over two periods of 10 {MU}s; load 4.8 \u03a9",
                   f"两个 10 {MU}s 周期内的开关节点电压和电感电流；负载 4.8 \u03a9"),
                 T("Two curves over two switching periods. Above, the voltage of the switch node: a rectangle that is at the "
                   "input voltage while the upper switch is on and at zero otherwise, with a dashed line at its average. Below, the "
                   "inductor current: a triangle that rises while the upper switch is on and falls while the lower one is on, "
                   "around the current the load takes at the average voltage.",
                   "两个开关周期内的两条曲线。上面是开关节点的电压：上管导通时等于输入电压、其余时间为零的矩形波，虚线是它的平均值。"
                   "下面是电感电流：上管导通时上升、下管导通时下降的三角波，围绕着负载在平均电压下所取的电流。"), fixed=True)
    s = size("small")
    top = Plot(fig, 40, s * 1.7, 380, 80, (0.0, 20.0), (0.0, 27.0))
    top.grid([12.0, 24.0], ["12", unit("24", "V")])
    steps = []
    for k in range(2):
        top.area([(10 * k, high), (10 * (k + duty), high)], "t1")
        steps += [(10 * k, high), (10 * (k + duty), 0.0)]
    top.steps(steps + [(20.0, 0.0)], "s1 thick")
    fig.line(top.x, top.py(out), top.x + top.w, top.py(out), "s2 dash thick")
    top.xaxis()
    second = top.y + top.h + s * 1.9
    low = Plot(fig, 40, second + s * 0.7, 380, 88, (0.0, 20.0), (0.0, 5.2))
    low.grid([1.0, 2.0, 3.0, 4.0, 5.0], ["1", "", "3", "", unit("5", "A")])
    points = []
    for k in range(2):
        points += [(10 * k, current - ripple / 2), (10 * (k + duty), current + ripple / 2)]
    low.curve(points + [(20.0, current - ripple / 2)], "s3 thick")
    low.xaxis()
    low.xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", f"20 {MU}s"])
    fig.text(6.0, s * 1.0, T(f"duty cycle {100 * duty:.0f} %: average {out:.1f} V", f"占空比 {100 * duty:.0f} %：平均值 {out:.1f} V"), "s")
    fig.text(6.0, second, T(f"inductor current {current:.1f} A, ripple {ripple:.2f} A", f"电感电流 {current:.1f} A，纹波 {ripple:.2f} A"), "s")
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("switch node", "开关节点电压")), ("dash", "s2", T("its average", "其平均值")),
                ("line", "s3", T("inductor current", "电感电流"))])
    return fig


def fig_balance() -> Figure:
    b, buck = cell()["balance"], cell()["buck"]
    states = cell()["states"]
    up, down = v(states[0]["inductor_voltage"]), v(states[1]["inductor_voltage"])
    lo, hi, ripple = v(buck["inductor_current_min"]), v(buck["inductor_current_max"]), v(buck["inductor_ripple"])
    vs = 1e6 * v(b["volt_seconds_upper_on"])
    fig = Figure(252, T("In steady state the two areas of the inductor voltage are equal, and that fixes the output voltage",
                        "稳态时电感电压的两块面积相等，输出电压由此确定"),
                 T(f"One period of 10 {MU}s at a duty cycle of 50 %: {vs:.0f} {MU}V\u00b7s up and {vs:.0f} {MU}V\u00b7s down",
                   f"占空比 50 % 时的一个 10 {MU}s 周期：正 {vs:.0f} {MU}V\u00b7s，负 {vs:.0f} {MU}V\u00b7s"),
                 T(f"Two curves over one period. Above, the voltage across the inductor: plus {up:.0f} V while the upper switch is on "
                   f"and minus {abs(down):.0f} V while the lower switch is on; the two shaded rectangles have the same area. Below, the "
                   f"inductor current: it rises from {lo:.1f} A to {hi:.1f} A and falls back, a ripple of {ripple:.1f} A.",
                   f"一个周期内的两条曲线。上面是电感两端的电压：上管导通时为 +{up:.0f} V，下管导通时为 {MINUS}{abs(down):.0f} V，两块阴影矩形面积相等。"
                   f"下面是电感电流：从 {lo:.1f} A 升到 {hi:.1f} A，再降回来，纹波为 {ripple:.1f} A。"))
    top = Plot(fig, 40, 8, 380, 84, (0.0, 10.0), (-15.0, 15.0))
    top.grid([-12.0, 12.0], [f"{MINUS}12", unit("12", "V")])
    top.area([(0.0, up), (5.0, up)], "t1")
    top.area([(5.0, down), (10.0, down)], "t2")
    top.steps([(0.0, up), (5.0, down), (10.0, down)], "s1 thick")
    low = Plot(fig, 40, 122, 380, 84, (0.0, 10.0), (2.1, 2.9))
    low.grid([2.3, 2.5, 2.7], ["2.3", "2.5", unit("2.7", "A")], zero=False)
    low.curve([(0.0, lo), (5.0, hi), (10.0, lo)], "s3 thick")
    low.xaxis()
    low.xticks([0, 5, 10], ["0", "5", f"10 {MU}s"])
    fig.line(top.px(5.0), top.y, top.px(5.0), low.y + low.h, "sec dot")
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("inductor voltage", "电感电压")), ("line", "s3", T("inductor current, in A", "电感电流（A）")),
                ("box", "t1", T("volt-seconds up", "正伏秒")), ("box", "t2", T("volt-seconds down", "负伏秒"))])
    return fig


def fig_currents() -> Figure:
    buck = cell()["buck"]
    lo, hi = v(buck["inductor_current_min"]), v(buck["inductor_current_max"])
    upper, lower = buck["upper_position"], buck["lower_position"]
    fig = Figure(262, T("Each switch carries the inductor current while it is on, and nothing otherwise",
                        "每只开关在导通时承载电感电流，其余时间电流为零"),
                 T("Currents of the two positions over two periods; the upper one is also the current drawn from the source",
                   "两个周期内两个开关位置的电流；上管电流同时也是从电源取出的电流"),
                 T(f"Two curves over two periods. Above, the current of the upper switch: a piece of the rising inductor current "
                   f"during the first half of each period, zero in the second half; its average is {v(upper['average']):.2f} A. "
                   f"Below, the current of the lower switch: the falling piece during the second half, with the same average at this "
                   f"duty cycle. Their sum is the inductor current.",
                   f"两个周期内的两条曲线。上面是上管电流：每个周期的前一半是一段上升的电感电流，后一半为零，平均值 {v(upper['average']):.2f} A。"
                   f"下面是下管电流：每个周期后一半那段下降的电流，在这个占空比下平均值相同。两者之和就是电感电流。"))
    for y, first, cls, fill, data in ((8.0, True, "s1", "t1", upper), (124.0, False, "s2", "t2", lower)):
        plot = Plot(fig, 40, y, 380, 86, (0.0, 20.0), (0.0, 3.2))
        plot.grid([1.25, 2.5], ["1.25", unit("2.5", "A")])
        for k in range(2):
            piece = [(10 * k, lo), (10 * k + 5, hi)] if first else [(10 * k + 5, hi), (10 * k + 10, lo)]
            plot.area(piece, fill)
            start = [(10 * k, 0.0)] if first else [(10 * k, 0.0), (10 * k + 5, 0.0)]
            end = [(10 * k + 5, 0.0), (10 * k + 10, 0.0)] if first else [(10 * k + 10, 0.0)]
            plot.curve(start + piece + end, cls + " thick")
        fig.line(plot.x, plot.py(v(data["average"])), plot.x + plot.w, plot.py(v(data["average"])), "sec dash")
        plot.xaxis()
        if not first:
            plot.xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", f"20 {MU}s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"upper switch: average {v(upper['average']):.2f} A, RMS {v(upper['rms']):.2f} A",
                                 f"上管：平均 {v(upper['average']):.2f} A，有效值 {v(upper['rms']):.2f} A")),
                ("line", "s2", T(f"lower switch: average {v(lower['average']):.2f} A, RMS {v(lower['rms']):.2f} A",
                                 f"下管：平均 {v(lower['average']):.2f} A，有效值 {v(lower['rms']):.2f} A"))])
    return fig


def fig_boost() -> Figure:
    boost = cell()["boost"]
    src, out = v(boost["source_voltage"]), v(boost["output_voltage"])
    fig = Figure(196, T("The same cell with the source at the low-voltage port: power flows to the higher voltage",
                        "同一个开关单元，把电源接在低压端口：功率流向电压更高的一侧"),
                 T(f"{src:.0f} V in at the right, {out:.0f} V out at the left; the lower switch is the one that is controlled",
                   f"右边输入 {src:.0f} V，左边输出 {out:.0f} V；受控的是下管"),
                 T(f"The circuit of Figure 1 with source and load exchanged. A source of {src:.0f} V stands at the right, behind the "
                   f"inductor. A capacitor and a load resistor stand at the left, between the rails, at {out:.0f} V. An arrow below the "
                   f"wire, to the right of the inductor, points from right to left: the current, and the power, now flow towards the higher voltage.",
                   f"图 1 的电路，把电源和负载对调。{src:.0f} V 的电源在右边、电感之后；电容和负载电阻在左边、两条母线之间，电压为 {out:.0f} V。"
                   f"导线下方、电感右侧的箭头从右指向左：电流和功率现在流向电压更高的一侧。"))
    draw_cell(fig, None, boost=True)
    fig.text(X_SRC - 15, (TOP + BOTTOM) / 2 + 4, f"{out:.0f} V", "", "end")
    fig.text(X_LOAD + 16, (NODE + BOTTOM) / 2 + 4, f"{src:.0f} V", "")
    fig.arrow(X_LOAD - 14, NODE + 20, X_CAP - 24, NODE + 20, "s2 thick", "s2f")
    fig.text((X_CAP - 24 + X_LOAD - 14) / 2, NODE + 20 + size("small") * 1.3, T("power flow", "功率流向"), "s secf", "middle")
    node_legend(fig)
    return fig


def fig_half_bridge() -> Figure:
    hb = cell()["half_bridge"]
    m, v_dc, peak = v(hb["modulation_index"]), v(hb["dc_link"]), v(hb["average_at_duty_max_from_midpoint"])
    pulses = 15
    fig = Figure(246, T("Let the duty cycle follow a sine, and the average of the switch node follows it: an inverter leg",
                        "让占空比按正弦变化，开关节点电压的平均值就跟着变化：这就是逆变器的一个桥臂"),
                 T(f"Switch-node voltage counted from the middle of an {v_dc:.0f} V link, over one output period; drawn with {pulses} "
                   f"switching periods for clarity",
                   f"以 {v_dc:.0f} V 母线的中点为参考的开关节点电压，画了一个输出周期；为便于看清，只画了 {pulses} 个开关周期"),
                 T(f"One output period. A rectangular voltage jumps between plus and minus {v_dc / 2:.0f} V; its pulses are wide in "
                   f"the first half of the period and narrow in the second. A smooth sine through it is its average over each switching "
                   f"period, with a peak of {peak:.1f} V.",
                   f"一个输出周期。矩形电压在 +{v_dc / 2:.0f} V 和 {MINUS}{v_dc / 2:.0f} V 之间跳变，前半个周期脉冲宽，后半个周期脉冲窄。"
                   f"穿过它的光滑正弦曲线是它在每个开关周期内的平均值，峰值为 {peak:.1f} V。"))
    plot = Plot(fig, 40, 10, 380, 172, (0.0, 360.0), (-470.0, 470.0))
    plot.grid([-400.0, 400.0], [f"{MINUS}400", unit("400", "V")])
    steps = []
    for k in range(pulses):
        centre = 360.0 * (k + 0.5) / pulses
        duty = 0.5 + m / 2.0 * math.sin(math.radians(centre))
        half = 360.0 / pulses * duty / 2.0
        steps += [(360.0 * k / pulses, -v_dc / 2), (centre - half, v_dc / 2), (centre + half, -v_dc / 2)]
    plot.steps(steps + [(360.0, -v_dc / 2)], "s1")
    plot.curve([(a, peak * math.sin(math.radians(a))) for a in range(361)], "s2 thick")
    plot.xticks([0, 90, 180, 270, 360], ["0\u00b0", "90\u00b0", "180\u00b0", "270\u00b0", "360\u00b0"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("switch node, in V", "开关节点电压（V）")), ("line", "s2", T(f"its average over each switching period, {peak:.1f} V peak", f"开关周期平均值，峰值 {peak:.1f} V"))])
    return fig


FIGURES = {
    "c1-cell": fig_cell,
    "c1-states": fig_states,
    "c1-duty": fig_duty,
    "c1-balance": fig_balance,
    "c1-currents": fig_currents,
    "c1-boost": fig_boost,
    "c1-half-bridge": fig_half_bridge,
}


def both(function) -> dict[str, str]:
    """The value a function returns in each language."""
    global LANG
    kept, out = LANG, {}
    for language in ("en", "zh-CN"):
        LANG = language
        out[language] = function()
    LANG = kept
    return out


def state_step(state: str) -> dict:
    row = {s["name"].split()[0]: s for s in cell()["states"]}[state]
    across = v(row["inductor_voltage"])
    sign = "+" if across > 0 else MINUS
    return {
        "value": both(lambda: T("Upper switch on", "上管导通") if state == "upper" else T("Lower switch on", "下管导通")),
        "alt": both(lambda: (T("The upper switch is closed. A thick line runs from the source through the upper switch and the inductor to the "
                               "load and back: the switch node is at the upper rail and the inductor current rises.",
                               "上管闭合。粗线从电源经上管和电感到负载再返回：开关节点接到上母线，电感电流上升。") if state == "upper" else
                             T("The lower switch is closed. A thick line runs round the lower switch, the inductor and the load: the switch "
                               "node is at the lower rail, the source is disconnected and the inductor current falls.",
                               "下管闭合。粗线绕下管、电感和负载一圈：开关节点接到下母线，电源被断开，电感电流下降。"))),
        "readouts": [
            {"label": both(lambda: T("Switch node", "开关节点")), "value": both(lambda: f"{v(row['switch_node']):.0f} V")},
            {"label": both(lambda: T("Inductor voltage", "电感电压")), "value": both(lambda: f"{sign}{abs(across):.0f} V")},
            {"label": both(lambda: T("Inductor current", "电感电流")), "value": both(lambda: T("rising", "上升") if across > 0 else T("falling", "下降"))},
        ],
    }


def duty_step(duty: float) -> dict:
    row = duty_row(duty)
    out, current, ripple = v(row["output_voltage"]), v(row["inductor_current"]), v(row["inductor_ripple"])
    return {
        "number": duty,
        "value": both(lambda: f"{100 * duty:.0f} %"),
        "alt": both(lambda: T(f"Duty cycle {100 * duty:.0f} percent: the switch node is at 24 V for {10 * duty:.0f} of every 10 microseconds, "
                              f"its average, the output voltage, is {out:.1f} V, and the inductor current is {current:.1f} A with a ripple of {ripple:.2f} A.",
                              f"占空比 {100 * duty:.0f} %：每 10 微秒中开关节点有 {10 * duty:.0f} 微秒为 24 V，平均值即输出电压为 {out:.1f} V；"
                              f"电感电流 {current:.1f} A，纹波 {ripple:.2f} A。")),
        "readouts": [
            {"label": both(lambda: T("Output voltage", "输出电压")), "value": both(lambda: f"{out:.1f} V")},
            {"label": both(lambda: T("Inductor current", "电感电流")), "value": both(lambda: f"{current:.1f} A")},
            {"label": both(lambda: T("Current ripple", "电流纹波")), "value": both(lambda: f"{ripple:.2f} A")},
        ],
    }


INTERACTIVE = {
    "c1-states": {
        "parameter": {"id": "state", "kind": "steps", "label": lambda: T("State of the cell", "开关单元的状态")},
        "steps": STATE_STEPS, "default": "upper", "frame": fig_states, "describe": state_step,
    },
    "c1-duty": {
        "parameter": {"id": "duty", "kind": "range", "label": lambda: T("Duty cycle of the upper switch", "上管的占空比")},
        "steps": cell_lab.DUTIES, "default": 0.5, "frame": fig_duty, "describe": duty_step,
    },
}


def render_all(draw) -> dict[str, str]:
    """One drawing in both languages and both editions: file-name suffix -> SVG text."""
    global LANG
    out = {}
    for language, suffix in (("en", ""), ("zh-CN", ".zh-CN")):
        LANG = language
        for edition, tail in (("wide", ""), ("narrow", ".narrow")):
            lib.set_edition(edition)
            out[f"{suffix}{tail}.svg"] = draw().render()
    LANG = "en"
    lib.set_edition("wide")
    return out


def build() -> dict[str, str]:
    """Every file of the folder: relative path -> text (figures, frames and manifests)."""
    outputs = {}
    for name, function in FIGURES.items():
        for tail, text in render_all(function).items():
            outputs[f"{OUT}/{name}{tail}"] = text
    for name, spec in INTERACTIVE.items():
        steps = []
        for index, value in enumerate(spec["steps"]):
            frame = name if value == spec["default"] else interactive.frame_name(name, index)
            if value != spec["default"]:
                for tail, text in render_all(lambda: spec["frame"](value)).items():
                    outputs[f"{OUT}/{frame}{tail}"] = text
            steps.append({"frame": frame, **spec["describe"](value)})
        manifest = interactive.manifest(name, {"id": spec["parameter"]["id"], "kind": spec["parameter"]["kind"],
                                               "label": both(spec["parameter"]["label"])},
                                        steps, list(spec["steps"]).index(spec["default"]), ["en", "zh-CN"])
        outputs[f"{OUT}/{name}.interactive.json"] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="fail if a committed file differs from the drawing code")
    args = parser.parse_args()
    outputs = build()
    stale = []
    for relative, text in outputs.items():
        target = ROOT / relative
        if args.check:
            if not target.exists() or target.read_text(encoding="utf-8") != text:
                stale.append(relative)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8", newline="\n")
    expected = {Path(r).name for r in outputs}
    extra = sorted(p.name for p in (ROOT / OUT).glob("*") if p.is_file() and p.name not in expected)
    if args.check and (stale or extra):
        parser.error(f"Stale or unexpected files: {', '.join(stale + extra)}; run python scripts/build_cell_figures.py")
    count = sum(1 for r in outputs if r.endswith(".svg"))
    print(f"{count} figures and {len(outputs) - count} manifests in {OUT}")


if __name__ == "__main__":
    main()
