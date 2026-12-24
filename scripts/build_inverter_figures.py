"""Draw the figures of the module "Three-phase inverter and modulation".

Every figure is drawn here, from the same lab code the lessons use, as an original vector image
(SVG) in an English and a Chinese edition:

    assets/power-electronics/three-phase-inverter/<name>.svg
    assets/power-electronics/three-phase-inverter/<name>.zh-CN.svg

    python scripts/build_inverter_figures.py          # redraw
    python scripts/build_inverter_figures.py --check  # fail if a committed figure is stale

Standard library only. Curves are computed by labs/power-electronics/inverter_*.py at the 10 kW
reference point of the module (800 V DC link, 400 V line-to-line, 50 Hz, 0.9 lagging, 2.5 mH);
where a figure uses a lower pulse number than the reference point so that single pulses stay
visible, its caption says so. Nothing is traced or redrawn from a book, paper, datasheet or site.
"""
from __future__ import annotations

import argparse
import dataclasses
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import inverter_core as core  # noqa: E402
import inverter_currents  # noqa: E402,F401
import inverter_dq_current_loop as dq_lab  # noqa: E402
import inverter_spwm as spwm_lab  # noqa: E402
import inverter_switching_states as states_lab  # noqa: E402
import inverter_zero_sequence as zero_lab  # noqa: E402
from inverter_figures_lib import Figure, Plot, sym  # noqa: E402

OUT = "assets/power-electronics/three-phase-inverter"
OP = core.OperatingPoint()
LANG = "en"
PI = math.pi
DEG = "\u00b0"


def T(en: str, zh: str) -> str:
    return zh if LANG == "zh-CN" else en


def volts(value: float) -> str:
    return f"{value:+.0f} V".replace("+0 V", "0 V").replace("-0 V", "0 V").replace("-", "\u2212")


def num(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}".replace("-", "\u2212")


# ----------------------------------------------------------------------------- schematic parts

def switch(fig: Figure, x: float, y_top: float, y_bottom: float, closed: bool, cls: str = "ink") -> None:
    """A switch drawn as two terminals and a blade: closed is a straight line, open is a tilted blade."""
    mid_top, mid_bottom = y_top + 0.28 * (y_bottom - y_top), y_bottom - 0.28 * (y_bottom - y_top)
    fig.line(x, y_top, x, mid_top, cls)
    fig.line(x, mid_bottom, x, y_bottom, cls)
    fig.dot(x, mid_top, cls.split()[0] + "f", 2.2)
    fig.dot(x, mid_bottom, cls.split()[0] + "f", 2.2)
    if closed:
        fig.line(x, mid_top, x, mid_bottom, cls + " thick")
    else:
        fig.line(x, mid_bottom, x + 0.42 * (mid_bottom - mid_top), mid_top + 2, cls)


def bridge(fig: Figure, state: tuple[int, int, int], y_top: float = 52.0, y_bottom: float = 176.0, legs=(150.0, 205.0, 260.0),
           load_x: float = 318.0) -> dict:
    """Three-leg bridge with a split DC link and a star-connected load. Returns key coordinates."""
    left, mid = 56.0, (y_top + y_bottom) / 2.0
    colours = ("a", "b", "c")
    fig.line(left, y_top, legs[2], y_top)
    fig.line(left, y_bottom, legs[2], y_bottom)
    # split DC link: two sources stacked, midpoint O
    for y0, y1 in ((y_top, mid), (mid, y_bottom)):
        centre = (y0 + y1) / 2.0
        fig.line(left, y0, left, centre - 4)
        fig.line(left, centre + 4, left, y1)
        fig.line(left - 10, centre - 4, left + 10, centre - 4)
        fig.line(left - 5, centre + 4, left + 5, centre + 4, "ink thick")
    fig.dot(left, mid)
    fig.text(left - 9, mid + 4, "O", "inkf", "end")
    fig.text(left + 15, (y_top + mid) / 2 + 4, sym("V", "dc", "/2"), "mutef s", raw=True)
    fig.text(left + 15, (mid + y_bottom) / 2 + 4, sym("V", "dc", "/2"), "mutef s", raw=True)
    fig.text(legs[2] + 8, y_top + 4, "+", "mutef")
    fig.text(legs[2] + 8, y_bottom + 4, "\u2212", "mutef")
    nodes = {}
    star_x = load_x + 86.0
    for k, (x, colour) in enumerate(zip(legs, colours)):
        node_y = mid - 14.0 + 14.0 * k
        switch(fig, x, y_top, node_y, bool(state[k]))
        switch(fig, x, node_y, y_bottom, not state[k])
        fig.dot(x, node_y, colour + "f", 3.0)
        fig.line(x, node_y, load_x, node_y, colour)
        fig.rect(load_x, node_y - 5.5, 46, 11, colour + " o", 2)
        fig.line(load_x + 46, node_y, star_x, node_y, colour)
        fig.text(x - 7, node_y - 5, "abc"[k], colour + "f", "end")
        nodes["abc"[k]] = (x, node_y)
    fig.line(star_x, mid - 14, star_x, mid + 14)
    fig.dot(star_x, mid)
    fig.text(star_x + 7, mid + 4, "n")
    fig.text(load_x + 23, mid - 26, T("load", "负载"), "mutef s", "middle")
    return {"mid": mid, "nodes": nodes, "star_x": star_x, "load_x": load_x}


# ----------------------------------------------------------------------------- lesson 1

def fig_bridge_state() -> Figure:
    state = (1, 0, 0)
    line, phase = core.line_voltages(state, OP.v_dc), core.phase_voltages(state, OP.v_dc)
    fig = Figure(262, T("Two-level bridge in switching state (1, 0, 0)", "两电平桥处于开关状态 (1, 0, 0)"),
                 T("Three half-bridge legs between the DC rails feed a star-connected load. Leg a is connected to the positive rail, "
                   "legs b and c to the negative rail. With an 800 V DC link the line voltage a to b is 800 V, the phase voltage of a "
                   "is 533 V and those of b and c are minus 267 V.",
                   "三个半桥桥臂接在直流母线之间，向星形联结的负载供电。a 相接正母线，b、c 相接负母线。直流母线 800 V 时，线电压 ab 为 800 V，"
                   "a 相相电压 533 V，b、c 相各为 −267 V。"))
    fig.heading(T("State (1, 0, 0): a to +, b and c to \u2212", "状态 (1, 0, 0)：a 接 +，b、c 接 \u2212"))
    bridge(fig, state)
    y = 214
    fig.text(14, y, sym("V", "dc", f" = {OP.v_dc:.0f} V"), "mutef", raw=True)
    fig.text(120, y, sym("v", "ab", f" = {volts(line[0])}"), "inkf", raw=True)
    fig.text(280, y, sym("v", "an", f" = {volts(phase[0])}"), "af", raw=True)
    fig.text(120, y + 22, sym("v", "bc", f" = {volts(line[1])}"), "inkf", raw=True)
    fig.text(280, y + 22, sym("v", "bn", " = ") + sym("v", "cn", f" = {volts(phase[1])}"), "bf", raw=True)
    return fig


def fig_pole_voltage() -> Figure:
    fig = Figure(232, T("One leg has two states", "一个桥臂只有两种状态"),
                 T("One half-bridge leg drawn twice. With the upper switch closed the output sits at plus half the DC-link voltage "
                   "against the midpoint O; with the lower switch closed it sits at minus half.",
                   "同一个半桥桥臂画了两次：上管闭合时，输出相对中点 O 为正的一半母线电压；下管闭合时为负的一半。"))
    fig.heading(T("One leg, two states", "一个桥臂，两种状态"))
    for k, (x0, s) in enumerate(((40.0, 1), (250.0, 0))):
        top, bottom, mid, leg = 50.0, 170.0, 110.0, x0 + 88.0
        fig.line(x0, top, leg, top)
        fig.line(x0, bottom, leg, bottom)
        for y0, y1 in ((top, mid), (mid, bottom)):
            centre = (y0 + y1) / 2.0
            fig.line(x0, y0, x0, centre - 4)
            fig.line(x0, centre + 4, x0, y1)
            fig.line(x0 - 9, centre - 4, x0 + 9, centre - 4)
            fig.line(x0 - 5, centre + 4, x0 + 5, centre + 4, "ink thick")
        fig.dot(x0, mid)
        fig.text(x0 - 8, mid + 4, "O", "inkf", "end")
        switch(fig, leg, top, mid, bool(s), "a")
        switch(fig, leg, mid, bottom, not s, "a")
        fig.dot(leg, mid, "af", 3.0)
        fig.line(leg, mid, leg + 40, mid, "a")
        fig.text(leg + 44, mid + 4, "a", "af")
        fig.text(x0 + 44, 194, sym("s", "a", f" = {s}"), "inkf", "middle", raw=True)
        value = sym("v", "aO", " = ") + ("+" if s else "\u2212") + sym("V", "dc", "/2")
        fig.text(x0 + 44, 216, value, "af", "middle", raw=True)
    return fig


def fig_voltage_definitions() -> Figure:
    fig = Figure(262, T("Where pole, line and phase voltage are measured", "桥臂电压、线电压、相电压各在哪里量"),
                 T("The three leg outputs a, b and c connect through the three load phases to the star point n; O is the DC-link "
                   "midpoint. The pole voltage is measured from a to O, the line voltage from a to b, the phase voltage from a to n, "
                   "and the common-mode voltage from n to O.",
                   "三个桥臂输出 a、b、c 经三相负载接到中性点 n；O 是直流母线中点。桥臂电压从 a 量到 O，线电压从 a 量到 b，相电压从 a 量到 n，"
                   "共模电压从 n 量到 O。"))
    fig.heading(T("Three voltages, three reference points", "三种电压，三个参考点"))
    ox, oy, nx = 58.0, 140.0, 372.0
    ys = (84.0, 140.0, 196.0)
    fig.dot(ox, oy, "inkf", 3.4)
    fig.text(ox - 10, oy + 4, "O", "inkf", "end")
    fig.text(ox, oy + 24, T("DC midpoint", "母线中点"), "mutef s", "middle")
    for y, cls, name in zip(ys, ("a", "b", "c"), "abc"):
        fig.dot(176, y, cls + "f", 3.4)
        fig.text(176, y - 9, name, cls + "f", "middle")
        fig.line(176, y, 262, y, cls)
        fig.rect(262, y - 6, 50, 12, cls + " o", 2)
        fig.line(312, y, nx, y, cls)
    fig.line(nx, ys[0], nx, ys[2])
    fig.dot(nx, oy, "inkf", 3.4)
    fig.text(nx + 9, oy + 4, "n")
    fig.text(287, ys[0] - 14, T("load", "负载"), "mutef s", "middle")
    fig.arrow(ox + 6, oy - 5, 170, ys[0] + 2, "hl", "hlf")
    fig.text(96, 100, sym("v", "aO"), "hlf", "middle", raw=True)
    fig.arrow(204, ys[1] - 6, 204, ys[0] + 7, "ink", "inkf")
    fig.text(212, 116, sym("v", "ab"), "inkf", raw=True)
    fig.arrow(nx - 4, 58, 182, 58, "a", "af")
    fig.line(nx, ys[0], nx, 58, "a dot")
    fig.line(176, ys[0] - 24, 176, 58, "a dot")
    fig.text(279, 52, sym("v", "an"), "af", "middle", raw=True)
    fig.arrow(ox, oy + 34, ox, 226, "mute thin", "mutef", 0.1)
    fig.line(ox, 226, nx, 226, "mute")
    fig.arrow(nx, 226, nx, ys[2] + 6, "mute", "mutef")
    fig.text(215, 244, sym("v", "nO", T(" (common mode)", "（共模）")), "mutef", "middle", raw=True)
    return fig


def fig_eight_states() -> Figure:
    table = states_lab.state_table(OP.v_dc)
    fig = Figure(232, T("The eight switching states", "八个开关状态"),
                 T("A grid with one column per switching state V0 to V7 and one row per leg; a filled square means the leg is "
                   "connected to the positive rail. Below each column: the line voltage a to b and the phase voltage of a for an "
                   "800 V DC link. V0 and V7 give zero output.",
                   "每个开关状态 V0–V7 占一列，每个桥臂占一行；实心方块表示该桥臂接正母线。每列下方给出 800 V 母线时的线电压 ab 和 a 相相电压。"
                   "V0 与 V7 输出为零。"))
    fig.heading(T("Eight states: three legs, two positions each", "八个状态：三个桥臂，各两个位置"))
    x0, dx, y0, dy = 92.0, 42.0, 52.0, 26.0
    for r, leg in enumerate("abc"):
        fig.text(x0 - 34, y0 + r * dy + 15, sym("s", leg), ("af", "bf", "cf")[r], raw=True)
    fig.text(14, y0 + 3 * dy + 26, sym("v", "ab", " / V"), "inkf s", raw=True)
    fig.text(14, y0 + 3 * dy + 50, sym("v", "an", " / V"), "inkf s", raw=True)
    for k, row in enumerate(table):
        cx = x0 + k * dx
        zero = row["kind"] == "zero"
        fig.text(cx + 9, y0 - 8, row["name"], "mutef s" if zero else "inkf s", "middle")
        for r, leg in enumerate("abc"):
            on = row["state"][leg]
            cls = ("af", "bf", "cf")[r] if on else "soft"
            fig.add(f'<rect x="{cx:.0f}" y="{y0 + r * dy:.0f}" width="18" height="18" rx="3" class="{cls}" style="stroke:none"/>')
        for j, value in enumerate((row["line_voltages"]["ab"]["value"], row["phase_voltages_vs_n"]["a"]["value"])):
            fig.text(cx + 9, y0 + 3 * dy + 26 + 24 * j, f"{value:+.0f}".replace("+0", "0").replace("-0", "0").replace("-", "\u2212"),
                     "mutef s" if zero else "inkf s", "middle")
    fig.text(14, 220, T("filled = leg connected to +; V0 and V7 are the zero states",
                        "实心 = 桥臂接 +；V0 与 V7 为零状态"), "mutef s")
    return fig


def fig_six_step() -> Figure:
    result = states_lab.six_step(OP.v_dc)
    fig = Figure(352, T("Six-step operation: pole, line and phase voltage", "六拍运行：桥臂、线、相电压"),
                 T("Three stacked waveforms over one period for an 800 V DC link. The pole voltage of leg a is a square wave of "
                   "plus and minus 400 V. The line voltage a to b has three levels: 800 V, zero and minus 800 V. The phase voltage "
                   "of a is a six-step staircase of 267 V and 533 V; its fundamental, shown dashed, has a peak of 509 V.",
                   "800 V 母线下一个周期内的三条波形。a 相桥臂电压是 ±400 V 方波；线电压 ab 有三个电平：800 V、0、−800 V；"
                   "a 相相电压是 267 V 与 533 V 的六拍阶梯波，其基波（虚线）峰值为 509 V。"))
    fig.heading(T("Six-step: the bridge without PWM", "六拍运行：不加 PWM 的逆变桥"))
    windows = [states_lab.six_step_windows(p) for p in range(3)]

    def leg_state(phase: int, x: float) -> int:
        return int(any(a <= x < b for a, b in windows[phase]))

    edges = sorted({0.0, 1.0} | {e for w in windows for seg in w for e in seg})
    rows = (
        (sym("v", "aO"), "a", lambda s: core.pole_voltages(s, OP.v_dc)[0], (-400.0, 400.0), 400.0),
        (sym("v", "ab"), "ink", lambda s: core.line_voltages(s, OP.v_dc)[0], (-800.0, 800.0), 800.0),
        (sym("v", "an"), "a", lambda s: core.phase_voltages(s, OP.v_dc)[0], (-533.0, 533.0), 2 * OP.v_dc / 3),
    )
    for k, (label, cls, func, ticks, span) in enumerate(rows):
        plot = Plot(fig, 62, 52 + 92 * k, 356, 66, (0.0, 1.0), (-1.15 * span, 1.15 * span))
        plot.hgrid(ticks, [volts(t) for t in ticks])
        plot.axes()
        points = [(x0, func(tuple(leg_state(p, 0.5 * (x0 + x1)) for p in range(3)))) for x0, x1 in zip(edges, edges[1:])] + [(1.0, 0.0)]
        plot.steps(points, cls + " thick")
        fig.text(62, 52 + 92 * k - 7, label, cls.split()[0] + "f" if cls != "ink" else "inkf", raw=True)
        if k == 2:
            peak = result["phase_voltage_fundamental_peak"]["value"]
            plot.curve([(x / 180.0, peak * math.cos(2 * PI * x / 180.0)) for x in range(181)], "hl dash")
            fig.line(62, 338, 84, 338, "hl dash")
            fig.text(90, 342, T(f"fundamental of the phase voltage, peak {peak:.0f} V", f"相电压基波，峰值 {peak:.0f} V"), "hlf s")
            plot.xticks([0, 0.25, 0.5, 0.75, 1.0], ["0" + DEG, "90" + DEG, "180" + DEG, "270" + DEG, "360" + DEG])
    return fig


def fig_hexagon(with_circles: bool = False) -> Figure:
    v_dc = OP.v_dc
    title = T("The eight states as space vectors", "八个状态对应的空间矢量")
    desc = T("Six active vectors of length two thirds of the DC-link voltage point to the corners of a regular hexagon, 60 degrees "
             "apart, labelled with their switching states; the two zero vectors sit at the centre.",
             "六个有效矢量长度为母线电压的三分之二，指向正六边形的六个顶点，相隔 60 度，并标出各自的开关状态；两个零矢量位于中心。")
    if with_circles:
        title = T("How far the voltage vector can reach", "电压矢量能到多远")
        desc = T("The hexagon of the six active vectors with two circles. The inner circle of radius half the DC-link voltage, 400 V, "
                 "is the limit of sine-triangle PWM. The larger circle that touches the hexagon sides, radius 462 V, is the limit "
                 "with zero-sequence injection or space-vector modulation. The reference vector of the 10 kW point, 335 V, lies inside both.",
                 "六个有效矢量构成的六边形和两个圆。内圆半径为母线电压的一半（400 V），是 SPWM 的极限；与六边形各边相切的外圆半径 462 V，"
                 "是零序注入或空间矢量调制的极限。10 kW 工作点的参考矢量长 335 V，在两个圆之内。")
    fig = Figure(332, title, desc)
    fig.heading(T("Reach of the voltage vector", "电压矢量的可达范围") if with_circles else T("Six active vectors and two zero vectors", "六个有效矢量与两个零矢量"))
    cx, cy, scale = 220.0, 160.0, 104.0 / (2.0 * v_dc / 3.0)
    fig.line(cx - 128, cy, cx + 128, cy, "grid thin")
    fig.line(cx, cy + 116, cx, cy - 116, "grid thin")
    fig.text(cx + 130, cy + 22, "\u03b1", "mutef s", "end")
    fig.text(cx + 6, cy - 110, "\u03b2", "mutef s")
    corners = []
    for state in states_lab.SIX_STEP_SEQUENCE:
        v = core.space_vector(state, v_dc)
        corners.append((cx + scale * v.real, cy - scale * v.imag))
    fig.polygon(corners, "softh" if not with_circles else "soft")
    fig.add(f'<polygon points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in corners)}" class="mute thin o"/>')
    if with_circles:
        r_in, r_spwm = scale * v_dc / math.sqrt(3.0), scale * v_dc / 2.0
        fig.add(f'<circle cx="{cx}" cy="{cy}" r="{r_in:.2f}" class="softb" style="stroke:none"/>')
        fig.circle(cx, cy, r_in, "b")
        fig.add(f'<circle cx="{cx}" cy="{cy}" r="{r_spwm:.2f}" class="softa" style="stroke:none"/>')
        fig.circle(cx, cy, r_spwm, "a")
    for state, (x, y) in zip(states_lab.SIX_STEP_SEQUENCE, corners):
        fig.arrow(cx, cy, x, y, "ink thin" if with_circles else "ink", "inkf")
        name = states_lab.STATE_NAMES[state]
        ux, uy = (x - cx) / 104.0, (y - cy) / 104.0
        anchor = "start" if ux > 0.9 else "end" if ux < -0.9 else "middle"
        fig.text(x + 8 * ux, y + 15 * uy + 4, f"{name} ({state[0]}{state[1]}{state[2]})", "inkf s", anchor)
    if with_circles:
        u = OP.bridge_phasor
        angle = math.radians(20.0)
        tip = (cx + scale * abs(u) * math.cos(angle), cy - scale * abs(u) * math.sin(angle))
        fig.arrow(cx, cy, tip[0], tip[1], "hl thick", "hlf", 7.0)
        fig.text(tip[0] - 4, tip[1] - 7, f"{abs(u):.0f} V", "hlf s", "end")
        y = 316
        fig.add(f'<rect x="14" y="{y - 10}" width="12" height="12" rx="2" class="softa a"/>')
        fig.text(31, y, T(f"sine-triangle: {v_dc / 2:.0f} V", f"SPWM：{v_dc / 2:.0f} V"), "inkf s")
        fig.add(f'<rect x="222" y="{y - 10}" width="12" height="12" rx="2" class="softb b"/>')
        fig.text(239, y, T(f"with injection / SVM: {v_dc / math.sqrt(3):.0f} V", f"零序注入 / SVM：{v_dc / math.sqrt(3):.0f} V"), "inkf s")
    else:
        fig.dot(cx, cy, "inkf", 3.2)
        fig.text(cx - 16, cy - 7, "V0 (000)", "mutef s", "end")
        fig.text(cx - 16, cy + 17, "V7 (111)", "mutef s", "end")
        fig.text(14, 318, T(f"length of an active vector: 2/3 of the DC-link voltage = {2 * v_dc / 3:.0f} V",
                            f"有效矢量长度：母线电压的 2/3 = {2 * v_dc / 3:.0f} V"), "mutef s")
    return fig


# ----------------------------------------------------------------------------- lesson 2

def carrier_points(pulses: int) -> list[tuple[float, float]]:
    points = []
    for k in range(pulses):
        points += [(k / pulses, 1.0), ((k + 0.5) / pulses, -1.0)]
    return points + [(1.0, 1.0)]


def pwm_steps(windows: list[tuple[float, float]], high: float, low: float) -> list[tuple[float, float]]:
    points = [(0.0, low)]
    for on, off in windows:
        points += [(on, high), (off, low)]
    return points + [(1.0, low)]


def fig_carrier_reference() -> Figure:
    pulses, m_index = 9, OP.modulation_index
    windows = core.gate_windows(m_index, 0.0, pulses, 0)
    fig = Figure(300, T("Sine-triangle PWM: reference, carrier and pole voltage", "SPWM：调制波、载波与桥臂电压"),
                 T("Top: a sinusoidal reference of amplitude 0.84 and a triangular carrier with nine periods per fundamental period. "
                   "Bottom: the pole voltage of leg a, plus 400 V while the reference is above the carrier and minus 400 V otherwise. "
                   "Its local average follows the reference, shown dashed.",
                   "上：幅值 0.84 的正弦调制波与每个基波周期九个周期的三角载波。下：a 相桥臂电压，调制波高于载波时为 +400 V，否则为 −400 V；"
                   "其局部平均值跟随调制波（虚线）。"))
    fig.heading(T("Compare a sine with a triangle", "把正弦波和三角波作比较"))
    top = Plot(fig, 62, 44, 356, 92, (0.0, 1.0), (-1.2, 1.2))
    top.hgrid([-1.0, 1.0], ["\u22121", "+1"])
    top.axes()
    top.curve(carrier_points(pulses), "mute thin")
    top.curve([(x / 360.0, m_index * math.cos(2 * PI * x / 360.0)) for x in range(361)], "a thick")
    fig.text(62, 37, T("reference ", "调制波 ") + sym("m", "a") + T(" and carrier", " 与载波"), "af", raw=True)
    bottom = Plot(fig, 62, 166, 356, 92, (0.0, 1.0), (-1.2, 1.2))
    bottom.hgrid([-1.0, 1.0], [volts(-OP.v_dc / 2), volts(OP.v_dc / 2)])
    bottom.axes()
    bottom.steps(pwm_steps(windows, 1.0, -1.0), "a")
    bottom.curve([(x / 360.0, m_index * math.cos(2 * PI * x / 360.0)) for x in range(361)], "hl dash")
    fig.text(62, 159, sym("v", "aO") + T(" and its local average (dashed)", " 及其局部平均值（虚线）"), "af", raw=True)
    bottom.xticks([0, 0.25, 0.5, 0.75, 1.0], ["0" + DEG, "90" + DEG, "180" + DEG, "270" + DEG, "360" + DEG])
    fig.text(14, 290, T(f"M = {m_index:.2f}; 9 carrier periods per cycle here, 201 in the example",
                        f"M = {m_index:.2f}；图中每周期 9 个载波周期，算例为 201 个"), "mutef s")
    return fig


def fig_duty_cycle() -> Figure:
    m_value = 0.4
    duty = core.duty_cycle(m_value)
    on, off = (1.0 - m_value) / 4.0, (3.0 + m_value) / 4.0
    fig = Figure(262, T("One carrier period: from reference to duty cycle", "一个载波周期：从调制波到占空比"),
                 T("One period of the triangular carrier with a constant reference of 0.4. The upper switch is on while the reference "
                   "is above the carrier, which is 70 percent of the period. The pole voltage averaged over the period is 0.4 times "
                   "half the DC-link voltage.",
                   "一个三角载波周期，调制波恒为 0.4。调制波高于载波时上管导通，占周期的 70%；桥臂电压在该周期内的平均值为 0.4 倍的半母线电压。"))
    fig.heading(T("Inside one carrier period", "一个载波周期之内"))
    top = Plot(fig, 62, 44, 300, 84, (0.0, 1.0), (-1.2, 1.2))
    top.fig.rect(top.px(on), top.y, top.px(off) - top.px(on), 84 + 96, "softa")
    top.hgrid([-1.0, 1.0], ["\u22121", "+1"])
    top.axes()
    top.curve([(0.0, 1.0), (0.5, -1.0), (1.0, 1.0)], "mute")
    top.curve([(0.0, m_value), (1.0, m_value)], "a thick")
    fig.text(368, top.py(m_value) + 4, sym("m", "", f" = {m_value}"), "af", raw=True)
    bottom = Plot(fig, 62, 150, 300, 74, (0.0, 1.0), (-1.3, 1.3))
    bottom.hgrid([-1.0, 1.0], [sym("\u2212V", "dc", "/2"), sym("+V", "dc", "/2")])
    bottom.axes()
    bottom.steps([(0.0, -1.0), (on, 1.0), (off, -1.0), (1.0, -1.0)], "a thick")
    bottom.curve([(0.0, m_value), (1.0, m_value)], "hl dash")
    fig.text(368, bottom.py(m_value) + 4, T("average", "平均值"), "hlf s")
    fig.text(top.px(0.5), 142, T(f"on for d = (1 + m)/2 = {duty:.2f}", f"导通 d = (1 + m)/2 = {duty:.2f}"), "inkf s", "middle")
    fig.line(62, 238, 362, 238, "mute thin")
    fig.text(212, 253, sym("T", "sw"), "mutef s", "middle", raw=True)
    return fig


def fig_linear_range() -> Figure:
    v_dc = OP.v_dc
    gain = math.sqrt(3.0) / (2.0 * math.sqrt(2.0)) * v_dc
    six = math.sqrt(6.0) / PI * v_dc
    m_op = OP.modulation_index
    fig = Figure(286, T("Fundamental line voltage against modulation index", "基波线电压与调制比"),
                 T("The fundamental line-to-line RMS voltage rises in proportion to the modulation index up to M = 1, where it reaches "
                   "490 V for an 800 V DC link. Beyond M = 1 the modulator saturates. Six-step operation gives 624 V. The 10 kW point "
                   "sits at M = 0.84 and 410 V.",
                   "基波线电压有效值随调制比线性上升，到 M = 1 时为 490 V（母线 800 V）。M 超过 1 后调制器饱和。六拍运行为 624 V。"
                   "10 kW 工作点位于 M = 0.84、410 V。"))
    fig.heading(T("Linear up to M = 1", "M = 1 以内是线性的"))
    plot = Plot(fig, 62, 48, 340, 182, (0.0, 1.3), (0.0, 700.0))
    fig.rect(plot.px(1.0), plot.y, plot.px(1.3) - plot.px(1.0), plot.h, "soft")
    plot.hgrid([200, 400, 600], ["200 V", "400 V", "600 V"])
    plot.axes(box=True)
    plot.curve([(0.0, six), (1.3, six)], "mute dash")
    plot.label(0.02, six, T(f"six-step: {six:.0f} V", f"六拍：{six:.0f} V"), "mutef s", dy=-5, raw=False)
    plot.curve([(0.0, 0.0), (1.0, gain)], "a thick")
    fig.dot(plot.px(1.0), plot.py(gain), "af", 3.4)
    plot.label(1.0, gain, f"{gain:.0f} V", "af s", "end", dx=-7, dy=-5, raw=False)
    fig.dot(plot.px(m_op), plot.py(gain * m_op), "hlf", 3.6)
    plot.label(0.04, 520.0, T(f"10 kW point: M = {m_op:.2f}, {gain * m_op:.0f} V", f"10 kW 工作点：M = {m_op:.2f}，{gain * m_op:.0f} V"),
               "hlf s", raw=False)
    fig.line(plot.px(0.5), plot.py(505.0), plot.px(m_op) - 4, plot.py(gain * m_op) - 4, "hl thin")
    plot.label(1.15, 90, T("not", "非线性"), "mutef s", "middle", raw=False)
    plot.label(1.15, 90, T("linear", "区"), "mutef s", "middle", dy=14, raw=False)
    plot.xticks([0, 0.25, 0.5, 0.75, 1.0, 1.25], ["0", "0.25", "0.5", "0.75", "1", "1.25"])
    fig.text(232, 268, T("modulation index M", "调制比 M"), "mutef s", "middle")
    fig.text(14, 39, sym("V", "ll,1", T(" (RMS)", "（有效值）")), "inkf s", raw=True)
    return fig


def fig_spectrum() -> Figure:
    rows = spwm_lab.harmonic_spectrum(OP)
    fig = Figure(292, T("Where the harmonics of sine-triangle PWM are", "SPWM 的谐波在哪里"),
                 T("Bar chart of the line-voltage harmonics against harmonic order for 201 carrier periods per cycle. Apart from the "
                   "fundamental of 410 V there is nothing at low orders. Groups of sidebands appear around order 201, at 199 and 203, "
                   "and around order 402, at 401 and 403. The carrier component at order 201 "
                   "and its sidebands offset by multiples of three, orders 399 and 405, exist in the pole voltage, shown grey, but cancel in the line voltage.",
                   "每周期 201 个载波周期时，线电压各次谐波的柱状图。除 410 V 的基波外，低次没有谐波。边带成组出现在 201 次附近（199、203 次）"
                   "和 402 次附近（401、403 次）。201 次的载波分量及其偏移为 3 的倍数的边带（399、405 次）只存在于桥臂电压中（灰色），在线电压中相互抵消。"))
    fig.heading(T("Harmonics move up to the carrier frequency", "谐波被推到载波频率附近"))
    plot = Plot(fig, 62, 44, 356, 180, (0.0, 430.0), (0.0, 440.0))
    plot.hgrid([100, 200, 300, 400], ["100 V", "200 V", "300 V", "400 V"])
    plot.axes(box=True)
    for row in rows:
        pole_rms = row["pole_peak"] / math.sqrt(2.0)
        if row["order"] > 1 and pole_rms > 3.0 and row["line_rms"] < 1.0:
            plot.bar(row["order"], pole_rms, 1.3, "mutef")
    for row in rows:
        if row["line_rms"] > 3.0:
            plot.bar(row["order"], row["line_rms"], 3.0 if row["order"] == 1 else 1.3, "af" if row["order"] == 1 else "hlf")
    plot.label(1, rows[0]["line_rms"], T(f"fundamental {rows[0]['line_rms']:.0f} V", f"基波 {rows[0]['line_rms']:.0f} V"), "af s", dx=6, dy=-4, raw=False)
    plot.label(201, 250, sym("f", "sw", " \u00b1 2f"), "hlf s", "middle")
    plot.label(402, 250, sym("2f", "sw", " \u00b1 f"), "hlf s", "middle")
    plot.xticks([1, 100, 201, 300, 402], ["1", "100", "201", "300", "402"])
    fig.text(240, 256, T("harmonic order (multiples of 50 Hz); bars in V RMS", "谐波次数（50 Hz 的倍数）；柱高为有效值"), "mutef s", "middle")
    fig.add('<rect x="14" y="268" width="10" height="10" class="hlf" style="stroke:none"/>')
    fig.text(29, 277, T("line voltage", "线电压"), "inkf s")
    fig.add('<rect x="182" y="268" width="10" height="10" class="mutef" style="stroke:none"/>')
    fig.text(197, 277, T("pole voltage only: cancels", "仅桥臂电压有：相间抵消"), "inkf s")
    return fig


def fig_current_ripple() -> Figure:
    solution = core.solve(OP)
    metrics = core.phase_current_metrics(solution)
    fig = Figure(280, T("Phase current with switching ripple", "带开关纹波的相电流"),
                 T("The phase current of the 10 kW point over one period: a 22.7 A peak sinusoid with a small switching ripple on top. "
                   "The ripple is 0.74 A RMS, 4.6 percent of the fundamental.",
                   "10 kW 工作点一个周期内的相电流：峰值 22.7 A 的正弦波叠加很小的开关纹波。纹波有效值 0.74 A，为基波的 4.6%。"))
    fig.heading(T("The inductor turns pulses into a near-sine current", "电感把脉冲电压变成近似正弦的电流"))
    plot = Plot(fig, 62, 44, 356, 160, (0.0, 1.0), (-28.0, 28.0))
    plot.hgrid([-20, 20], ["\u221220 A", "+20 A"])
    plot.axes()
    plot.curve([(t / OP.period, i) for t, i in solution.phase_current(0)], "a thin")
    plot.curve([(x / 360.0, OP.current_peak * math.cos(2 * PI * x / 360.0 - OP.phi)) for x in range(361)], "hl dash")
    plot.xticks([0, 0.25, 0.5, 0.75, 1.0], ["0" + DEG, "90" + DEG, "180" + DEG, "270" + DEG, "360" + DEG])
    fig.text(62, 37, sym("i", "a"), "af", raw=True)
    fig.text(14, 244, T(f"ripple {metrics['ripple_rms']:.2f} A RMS = {100 * metrics['ripple_rms'] / metrics['fundamental_rms']:.1f} % of the fundamental "
                        f"({metrics['fundamental_rms']:.1f} A RMS)",
                        f"纹波有效值 {metrics['ripple_rms']:.2f} A，为基波（{metrics['fundamental_rms']:.1f} A）的 "
                        f"{100 * metrics['ripple_rms'] / metrics['fundamental_rms']:.1f}%"), "mutef s")
    fig.text(14, 262, T(f"0{DEG} = peak of the source phase voltage", f"0{DEG} = 电源相电压的峰值"), "mutef s")
    return fig


# ----------------------------------------------------------------------------- lesson 3

SAG = dataclasses.replace(OP, v_dc=620.0)


def fig_references() -> Figure:
    m_index = SAG.modulation_index
    peak = zero_lab.reference_peak(m_index, "thi")
    fig = Figure(280, T("The same fundamental with and without third-harmonic injection", "加入三次谐波前后的同一个基波"),
                 T(f"Two modulating signals for a modulation index of {m_index:.2f}. The plain sine exceeds the carrier range of plus and "
                   f"minus one near its peaks. With one-sixth third harmonic added the signal is flattened to a peak of {peak:.2f} and stays inside.",
                   f"调制比 {m_index:.2f} 时的两条调制波。纯正弦在峰值附近超出载波范围 ±1；加入六分之一的三次谐波后波顶被压平，峰值为 {peak:.2f}，回到范围之内。"))
    fig.heading(T("Flatten the top, keep the fundamental", "压平波顶，基波不变"))
    plot = Plot(fig, 62, 44, 356, 170, (0.0, 1.0), (-1.3, 1.3))
    fig.rect(plot.x, plot.py(1.3), plot.w, plot.py(1.0) - plot.py(1.3), "soft")
    fig.rect(plot.x, plot.py(-1.0), plot.w, plot.py(-1.3) - plot.py(-1.0), "soft")
    plot.hgrid([-1.0, 1.0], ["\u22121", "+1"], "mute thin")
    plot.axes()
    xs = [x / 360.0 for x in range(361)]
    plot.curve([(x, core.references(m_index, 2 * PI * x, "spwm")[0]) for x in xs], "a dash")
    plot.curve([(x, core.references(m_index, 2 * PI * x, "thi")[0]) for x in xs], "b thick")
    plot.curve([(x, core.zero_sequence(m_index, 2 * PI * x, "thi")) for x in xs], "mute thin")
    plot.xticks([0, 0.25, 0.5, 0.75, 1.0], ["0" + DEG, "90" + DEG, "180" + DEG, "270" + DEG, "360" + DEG])
    plot.label(0.5, 1.15, T("outside the carrier range", "超出载波范围"), "mutef s", "middle", dy=4, raw=False)
    fig.line(14, 246, 36, 246, "a dash")
    fig.text(42, 250, T(f"sine, peak {m_index:.2f}", f"正弦，峰值 {m_index:.2f}"), "af s")
    fig.line(160, 246, 182, 246, "b thick")
    fig.text(188, 250, T(f"with injection, peak {peak:.2f}", f"注入后，峰值 {peak:.2f}"), "bf s")
    fig.line(14, 264, 36, 264, "mute thin")
    fig.text(42, 268, T("injected signal: three times the frequency, the same in all three legs", "注入信号：三倍频，三个桥臂相同"), "mutef s")
    return fig


def fig_zero_sequence() -> Figure:
    fig = Figure(250, T("Two zero-sequence signals", "两种零序信号"),
                 T("The signal added to all three references over one period for a modulation index of one: a sinusoid at three times "
                   "the fundamental frequency with amplitude one sixth, and a triangular wave at three times the fundamental frequency "
                   "with amplitude one quarter, which is the min-max signal of space-vector modulation.",
                   "调制比为 1 时一个周期内加到三相调制波上的信号：幅值六分之一的三倍频正弦，以及幅值四分之一的三倍频三角波（即空间矢量调制的 min-max 信号）。"))
    fig.heading(T("What is added to all three references", "加到三相调制波上的公共信号"))
    plot = Plot(fig, 62, 44, 356, 140, (0.0, 1.0), (-0.32, 0.32))
    plot.hgrid([-0.25, 0.25], ["\u22120.25", "+0.25"])
    plot.axes()
    xs = [x / 720.0 for x in range(721)]
    plot.curve([(x, core.zero_sequence(1.0, 2 * PI * x, "thi")) for x in xs], "b thick")
    plot.curve([(x, core.zero_sequence(1.0, 2 * PI * x, "svm")) for x in xs], "c thick")
    plot.xticks([0, 0.25, 0.5, 0.75, 1.0], ["0" + DEG, "90" + DEG, "180" + DEG, "270" + DEG, "360" + DEG])
    fig.line(14, 222, 36, 222, "b thick")
    fig.text(42, 226, T("one-sixth third harmonic", "六分之一三次谐波"), "bf s")
    fig.line(206, 222, 228, 222, "c thick")
    fig.text(234, 226, T("min-max (space-vector)", "min-max（空间矢量）"), "cf s")
    fig.text(14, 242, T("in units of M times half the DC-link voltage", "单位：M 乘以半母线电压"), "mutef s")
    return fig


def fig_line_unchanged() -> Figure:
    m_index = OP.modulation_index
    fig = Figure(300, T("The injected signal cancels in the line voltage", "注入信号在线电压中抵消"),
                 T("Top: the modulating signals of legs a and b with min-max injection; both are distorted in the same way. "
                   "Bottom: their difference, which sets the line voltage, is a pure sinusoid and equals the difference of the two "
                   "plain sines.",
                   "上：加入 min-max 注入后 a、b 两相的调制波，两者以相同方式畸变。下：两者之差决定线电压，它是纯正弦，与两条纯正弦调制波之差完全相同。"))
    fig.heading(T("Each leg changes, their difference does not", "每个桥臂都变了，它们的差没变"))
    xs = [x / 360.0 for x in range(361)]
    top = Plot(fig, 62, 44, 356, 92, (0.0, 1.0), (-1.1, 1.1))
    top.hgrid([-1.0, 1.0], ["\u22121", "+1"])
    top.axes()
    top.curve([(x, core.references(m_index, 2 * PI * x, "svm")[0]) for x in xs], "a thick")
    top.curve([(x, core.references(m_index, 2 * PI * x, "svm")[1]) for x in xs], "b thick")
    fig.text(62, 37, sym("m", "a"), "af", raw=True)
    fig.text(90, 37, sym("m", "b"), "bf", raw=True)
    bottom = Plot(fig, 62, 166, 356, 92, (0.0, 1.0), (-1.9, 1.9))
    bottom.hgrid([-math.sqrt(3.0) * m_index, math.sqrt(3.0) * m_index], [num(-math.sqrt(3.0) * m_index, 2), "+" + num(math.sqrt(3.0) * m_index, 2)])
    bottom.axes()
    bottom.curve([(x, core.references(m_index, 2 * PI * x, "svm")[0] - core.references(m_index, 2 * PI * x, "svm")[1]) for x in xs], "ink thick")
    bottom.curve([(x, core.references(m_index, 2 * PI * x, "spwm")[0] - core.references(m_index, 2 * PI * x, "spwm")[1]) for x in xs[::12]], "hl dot thick")
    bottom.xticks([0, 0.25, 0.5, 0.75, 1.0], ["0" + DEG, "90" + DEG, "180" + DEG, "270" + DEG, "360" + DEG])
    fig.text(62, 159, sym("m", "a", " \u2212 ") + sym("m", "b"), "inkf", raw=True)
    fig.text(14, 290, T("dots: the same difference without injection", "圆点：不注入时的同一差值"), "hlf s")
    return fig


def fig_dwell_times() -> Figure:
    theta = math.radians(20.0)
    m_index = OP.modulation_index
    refs = core.references(m_index, theta, "svm")
    vector = zero_lab.space_vector_dwell(m_index, theta)
    fig = Figure(300, T("One carrier period of space-vector modulation", "空间矢量调制的一个载波周期"),
                 T("Three constant references cross the triangular carrier at different instants, so the legs switch one after the "
                   "other. The resulting state sequence is 000, 100, 110, 111, 110, 100, 000: the two active vectors next to the "
                   "reference vector, with the zero time shared equally between the two zero states.",
                   "三条恒定的调制波在不同时刻与三角载波相交，三个桥臂依次动作。得到的状态序列为 000、100、110、111、110、100、000："
                   "即参考矢量相邻的两个有效矢量，零矢量时间在两个零状态之间平分。"))
    fig.heading(T("Carrier comparison builds the vector sequence", "载波比较得到矢量序列"))
    plot = Plot(fig, 62, 44, 340, 120, (0.0, 1.0), (-1.15, 1.15))
    plot.hgrid([-1.0, 1.0], ["\u22121", "+1"])
    plot.axes()
    plot.curve([(0.0, 1.0), (0.5, -1.0), (1.0, 1.0)], "mute")
    edges = {0.0, 1.0}
    for value, cls, name in zip(refs, ("a", "b", "c"), "abc"):
        plot.curve([(0.0, value), (1.0, value)], cls + " thick")
        fig.text(408, plot.py(value) + 4, sym("m", name), cls + "f", raw=True)
        edges |= {(1.0 - value) / 4.0, (3.0 + value) / 4.0}
    edges = sorted(edges)
    y = 186.0
    for x0, x1 in zip(edges, edges[1:]):
        mid = 0.5 * (x0 + x1)
        state = tuple(int((1.0 - v) / 4.0 <= mid < (3.0 + v) / 4.0) for v in refs)
        zero = sum(state) in (0, 3)
        fig.rect(plot.px(x0) + 0.75, y, plot.px(x1) - plot.px(x0) - 1.5, 26, "soft" if zero else ("softa" if sum(state) == 1 else "softb"), 3)
        fig.text(plot.px(mid), y + 17, "".join(map(str, state)), "inkf s", "middle")
        fig.line(plot.px(x0), plot.y, plot.px(x0), y + 26, "grid thin")
    fig.text(14, y + 17, T("state", "状态"), "mutef s")
    fig.text(14, 244, T(f"share of the period at 20{DEG} for M = {m_index:.2f}:", f"M = {m_index:.2f}、20{DEG} 处各矢量占周期的比例："), "mutef s")
    fig.text(14, 264, f"100: {vector['d1']:.3f}", "inkf s")
    fig.text(124, 264, f"110: {vector['d2']:.3f}", "inkf s")
    fig.text(234, 264, f"000 + 111: {vector['d0']:.3f}", "inkf s")
    fig.text(14, 284, T("the same values come from the space-vector triangle", "与空间矢量三角形算出的数值相同"), "mutef s")
    return fig


# ----------------------------------------------------------------------------- lesson 4

def half_bridge(fig: Figure, x: float, top: float, bottom: float, active: str, current_out: bool) -> None:
    """One leg with a switch (S) and an anti-parallel diode (D) per position; the conducting part is highlighted."""
    mid = (top + bottom) / 2.0
    fig.line(x - 46, top, x + 46, top)
    fig.line(x - 46, bottom, x + 46, bottom)
    fig.text(x - 50, top + 4, "+", "mutef", "end")
    fig.text(x - 50, bottom + 4, "\u2212", "mutef", "end")
    for position, (y0, y1) in (("1", (top, mid)), ("2", (mid, bottom))):
        for kind, dx in (("S", -22.0), ("D", 22.0)):
            name = kind + position
            on = name == active
            fig.line(x + dx, y0, x + dx, y0 + 12, "hl thick" if on else "mute")
            fig.line(x + dx, y1 - 12, x + dx, y1, "hl thick" if on else "mute")
            fig.rect(x + dx - 14, y0 + 12, 28, y1 - y0 - 24, ("softh hl" if on else "soft mute") + " o2", 4)
            fig.text(x + dx, (y0 + y1) / 2 + 4, name, "hlf" if on else "mutef", "middle")
    fig.line(x - 22, mid, x + 22, mid)
    fig.dot(x, mid, "af", 3.0)
    if current_out:
        fig.arrow(x, mid, x + 70, mid, "a", "af")
    else:
        fig.arrow(x + 70, mid, x + 8, mid, "a", "af")
    fig.text(x + 74, mid - 6, sym("i", "a", " > 0" if current_out else " < 0"), "af s", raw=True)


def fig_commutation() -> Figure:
    fig = Figure(330, T("Which part conducts: it depends on the current direction", "谁在导通：取决于电流方向"),
                 T("Four drawings of one leg with a switch and an anti-parallel diode in each position. With current flowing out of the "
                   "leg, the upper switch S1 conducts while the leg is high and the lower diode D2 while it is low. With current flowing "
                   "into the leg, the upper diode D1 conducts while the leg is high and the lower switch S2 while it is low.",
                   "同一个桥臂的四种情况，上下位置各有一个开关和一个反并联二极管。电流流出桥臂时：桥臂为高由上管 S1 导通，为低由下二极管 D2 导通；"
                   "电流流入桥臂时：桥臂为高由上二极管 D1 导通，为低由下管 S2 导通。"))
    fig.heading(T("Switch or diode? The current direction decides", "开关还是二极管？由电流方向决定"))
    cases = ((1, True, "S1"), (0, True, "D2"), (1, False, "D1"), (0, False, "S2"))
    for k, (s, out, active) in enumerate(cases):
        x, top = 82.0 + 220.0 * (k % 2), 58.0 + 142.0 * (k // 2)
        half_bridge(fig, x, top, top + 96.0, active, out)
        fig.text(x - 46, top - 10, sym("s", "a", f" = {s}: ") + active + T(" conducts", " 导通"), "inkf s", raw=True)
    return fig


def fig_who_conducts() -> Figure:
    solution = core.solve(OP)
    position = core.position_currents(solution)
    m_index, delta, phi, peak = OP.modulation_index, OP.bridge_angle, OP.phi, OP.current_peak
    fig = Figure(296, T("How the phase current is shared by the upper switch and its diode", "相电流在上管与其二极管之间的分配"),
                 T("Over one period, the phase current and the part of it that the upper position of leg a carries, averaged over each "
                   "carrier period. While the current is positive the upper switch carries it for the duty cycle; while it is negative "
                   "the upper diode does. At the 10 kW point the switch averages 5.7 A and the diode 1.5 A.",
                   "一个周期内的相电流，以及其中由 a 相上桥臂承担的部分（按载波周期平均）。电流为正时由上管按占空比承担，为负时由上二极管承担。"
                   "10 kW 工作点上，开关平均电流 5.7 A，二极管平均电流 1.5 A。"))
    fig.heading(T("The upper position carries current only part of the time", "上桥臂只在部分时间里承担电流"))
    plot = Plot(fig, 62, 44, 356, 170, (0.0, 1.0), (-26.0, 26.0))
    xs = [x / 360.0 for x in range(361)]
    current = lambda x: peak * math.cos(2 * PI * x - phi)
    duty = lambda x: 0.5 * (1.0 + m_index * math.cos(2 * PI * x + delta))
    share = [(x, duty(x) * current(x)) for x in xs]
    plot.area([(x, max(y, 0.0)) for x, y in share], "softa")
    plot.area([(x, min(y, 0.0)) for x, y in share], "softb")
    plot.hgrid([-20, 20], ["\u221220 A", "+20 A"])
    plot.axes()
    plot.curve([(x, current(x)) for x in xs], "mute dash")
    plot.curve([(x, max(y, 0.0)) for x, y in share], "a thick")
    plot.curve([(x, min(y, 0.0)) for x, y in share], "b thick")
    plot.xticks([0, 0.25, 0.5, 0.75, 1.0], ["0" + DEG, "90" + DEG, "180" + DEG, "270" + DEG, "360" + DEG])
    plot.label(0.17, 21.5, sym("i", "a"), "mutef s")
    fig.add('<rect x="14" y="246" width="12" height="12" rx="2" class="softa a"/>')
    fig.text(31, 256, T(f"upper switch: average {position['forward_avg']:.1f} A, RMS {position['forward_rms']:.1f} A",
                        f"上管：平均 {position['forward_avg']:.1f} A，有效值 {position['forward_rms']:.1f} A"), "inkf s")
    fig.add('<rect x="14" y="268" width="12" height="12" rx="2" class="softb b"/>')
    fig.text(31, 278, T(f"upper diode: average {position['reverse_avg']:.1f} A, RMS {position['reverse_rms']:.1f} A",
                        f"上二极管：平均 {position['reverse_avg']:.1f} A，有效值 {position['reverse_rms']:.1f} A"), "inkf s")
    return fig


def fig_currents_vs_mcos() -> Figure:
    x_op = OP.modulation_index * OP.bridge_displacement_factor
    fig = Figure(300, T("Switch and diode current against M cos(phi)", "开关与二极管电流随 M cos φ 的变化"),
                 T("Average and RMS current of the switch and of the diode, divided by the peak phase current, against the product of "
                   "modulation index and displacement factor at the bridge. The switch carries more as the product rises towards one; "
                   "the diode carries more as it falls towards minus one, which is rectifier operation. The 10 kW point is at 0.73.",
                   "开关与二极管的平均电流和有效值（除以相电流峰值）随“调制比 × 桥侧位移因数”的变化。该乘积趋向 1 时开关承担更多；"
                   "趋向 −1（整流运行）时二极管承担更多。10 kW 工作点位于 0.73。"))
    fig.heading(T("One number sets the split: M cos \u03c6", "一个数决定分配：M cos \u03c6"))
    plot = Plot(fig, 62, 44, 340, 170, (-1.0, 1.0), (0.0, 0.52))
    plot.hgrid([0.1, 0.2, 0.3, 0.4, 0.5], ["0.1", "0.2", "0.3", "0.4", "0.5"])
    plot.axes(box=True)
    fig.line(plot.px(0), plot.y, plot.px(0), plot.y + plot.h, "grid thin")
    xs = [-1.0 + k / 50.0 for k in range(101)]
    closed = lambda x: core.closed_form_currents(1.0, 1.0, x)
    plot.curve([(x, closed(x)["forward_rms"]) for x in xs], "a thick")
    plot.curve([(x, closed(x)["forward_avg"]) for x in xs], "a dash")
    plot.curve([(x, closed(x)["reverse_rms"]) for x in xs], "b thick")
    plot.curve([(x, closed(x)["reverse_avg"]) for x in xs], "b dash")
    fig.line(plot.px(x_op), plot.y, plot.px(x_op), plot.y + plot.h, "hl thin")
    for key, cls in (("forward_rms", "af"), ("forward_avg", "af"), ("reverse_rms", "bf"), ("reverse_avg", "bf")):
        fig.dot(plot.px(x_op), plot.py(closed(x_op)[key]), cls, 3.2)
    plot.label(x_op, 0.52, T("10 kW point", "10 kW 工作点"), "hlf s", "end", dx=-5, dy=12, raw=False)
    plot.xticks([-1, -0.5, 0, 0.5, 1], ["\u22121", "\u22120.5", "0", "0.5", "1"])
    fig.text(232, 246, T("M cos \u03c6 at the bridge (negative: rectifier operation)", "桥侧的 M cos \u03c6（为负：整流运行）"), "mutef s", "middle")
    fig.text(14, 37, T("current / peak phase current", "电流 / 相电流峰值"), "inkf s")
    fig.line(14, 268, 36, 268, "a thick")
    fig.text(42, 272, T("switch RMS", "开关有效值"), "af s")
    fig.line(124, 268, 146, 268, "a dash")
    fig.text(152, 272, T("switch average", "开关平均值"), "af s")
    fig.line(14, 286, 36, 286, "b thick")
    fig.text(42, 290, T("diode RMS", "二极管有效值"), "bf s")
    fig.line(124, 286, 146, 286, "b dash")
    fig.text(152, 290, T("diode average", "二极管平均值"), "bf s")
    return fig


def fig_dc_link_current() -> Figure:
    solution = core.solve(OP)
    link = core.dc_link(solution)
    trace = core.dc_link_trace(solution)
    t0, t1 = 0.0, 4.0 * OP.t_sw
    window = [(t, y) for t, y in trace if t0 <= t <= t1]
    fig = Figure(280, T("Current drawn from the DC link over four carrier periods", "四个载波周期内从直流母线取出的电流"),
                 T("The bridge input current jumps between zero, one phase current and the sum of two phase currents as the legs "
                   "switch. Its average is 12.5 A, which the source supplies; the rest, 9.3 A RMS, alternates at the switching "
                   "frequency and flows through the DC-link capacitor.",
                   "随着桥臂动作，逆变桥输入电流在零、某一相电流、两相电流之和之间跳变。其平均值 12.5 A 由电源提供；其余部分有效值 9.3 A，"
                   "以开关频率交变，流过直流母线电容。"))
    fig.heading(T("The DC link sees pulses, not a steady current", "直流母线看到的是脉冲，不是平稳电流"))
    plot = Plot(fig, 62, 44, 356, 160, (t0, t1), (-2.0, 27.0))
    plot.hgrid([0, 10, 20], ["0", "10 A", "20 A"])
    plot.axes(zero=False)
    plot.area(window, "softh", base=link["avg"])
    plot.curve(window, "ink")
    plot.curve([(t0, link["avg"]), (t1, link["avg"])], "hl dash")
    plot.xticks([k * OP.t_sw for k in range(5)], ["0"] + [sym(f"{k}T" if k > 1 else "T", "sw") for k in range(1, 5)])
    fig.text(62, 37, sym("i", "dc"), "inkf", raw=True)
    fig.line(14, 244, 36, 244, "hl dash")
    fig.text(42, 248, T(f"average {link['avg']:.1f} A: supplied by the source", f"平均值 {link['avg']:.1f} A：由电源提供"), "hlf s")
    fig.add('<rect x="14" y="258" width="12" height="12" rx="2" class="softh hl"/>')
    fig.text(31, 268, T(f"the difference, {link['capacitor_rms']:.1f} A RMS over a full cycle: through the capacitor",
                        f"差值部分，全周期有效值 {link['capacitor_rms']:.1f} A：流过电容"), "inkf s")
    return fig


def fig_capacitor_rms() -> Figure:
    m_op, cos_op = OP.modulation_index, OP.bridge_displacement_factor
    ratio = lambda m, c: core.closed_form_currents(1.0, m, c)["capacitor_rms"] / core.closed_form_currents(1.0, m, c)["phase_rms"]
    fig = Figure(300, T("DC-link capacitor RMS current against modulation index", "直流母线电容电流有效值随调制比的变化"),
                 T("The capacitor RMS current divided by the phase RMS current, against modulation index, for displacement factors of "
                   "1, 0.88 and 0 at the bridge. The curves peak near a modulation index of 0.6 and never exceed about 0.65. "
                   "The 10 kW point lies at 0.58.",
                   "电容电流有效值与相电流有效值之比随调制比的变化，桥侧位移因数分别为 1、0.88 和 0。曲线在调制比约 0.6 处最大，始终不超过约 0.65。"
                   "10 kW 工作点为 0.58。"))
    fig.heading(T("Capacitor current: up to about 0.65 of the phase current", "电容电流：最多约为相电流的 0.65 倍"))
    plot = Plot(fig, 62, 44, 340, 170, (0.0, 1.15), (0.0, 0.75))
    plot.hgrid([0.2, 0.4, 0.6], ["0.2", "0.4", "0.6"])
    plot.axes(box=True)
    ms = [k * 1.15 / 100.0 for k in range(101)]
    for cos_value, cls, label in ((1.0, "a thick", "cos \u03c6 = 1"), (cos_op, "hl thick", f"cos \u03c6 = {cos_op:.2f}"), (0.0, "b thick", "cos \u03c6 = 0")):
        plot.curve([(m, ratio(m, cos_value)) for m in ms], cls)
        column = (1.0, cos_op, 0.0).index(cos_value)
        fig.line(14 + 140 * column, 264, 36 + 140 * column, 264, cls)
        fig.text(42 + 140 * column, 268, label, cls.split()[0] + "f s")
    fig.dot(plot.px(m_op), plot.py(ratio(m_op, cos_op)), "hlf", 3.6)
    plot.label(m_op, ratio(m_op, cos_op), T(f"10 kW point: {ratio(m_op, cos_op):.2f}", f"10 kW 工作点：{ratio(m_op, cos_op):.2f}"),
               "hlf s", "middle", dx=-10, dy=92, raw=False)
    fig.line(plot.px(m_op), plot.py(ratio(m_op, cos_op)) + 5, plot.px(m_op) - 8, plot.py(ratio(m_op, cos_op)) + 78, "hl thin")
    plot.xticks([0, 0.25, 0.5, 0.75, 1.0], ["0", "0.25", "0.5", "0.75", "1"])
    fig.text(232, 246, T("modulation index M", "调制比 M"), "mutef s", "middle")
    fig.text(14, 37, T("capacitor RMS / phase RMS", "电容有效值 / 相电流有效值"), "inkf s")
    fig.text(14, 288, T("closed form (Kolar and Round, 2006), continuous modulation", "闭式解（Kolar 与 Round，2006），连续调制"), "mutef s")
    return fig


# ----------------------------------------------------------------------------- lesson 5

R_PHASE = 0.02


def fig_abc_to_dq() -> Figure:
    state = dq_lab.steady_state(OP, R_PHASE)
    peak, phi = OP.current_peak, OP.phi
    fig = Figure(300, T("Three alternating currents become two constants", "三个交流电流变成两个恒定量"),
                 T("Top: the three phase currents of the 10 kW point, sinusoids of 22.7 A peak, 120 degrees apart. Bottom: the same "
                   "currents in the dq frame aligned with the source voltage are two constants, i d of 20.4 A and i q of minus 9.9 A.",
                   "上：10 kW 工作点的三相电流，峰值 22.7 A、互差 120 度的正弦波。下：在与电源电压对齐的 dq 坐标系中，同样的电流是两个恒定量："
                   "i d 为 20.4 A，i q 为 −9.9 A。"))
    fig.heading(T("Same currents, seen from a rotating frame", "同样的电流，换到旋转坐标系里看"))
    xs = [x / 360.0 for x in range(361)]
    top = Plot(fig, 62, 44, 356, 92, (0.0, 1.0), (-27.0, 27.0))
    top.hgrid([-20, 20], ["\u221220 A", "+20 A"])
    top.axes()
    for lag, cls, name in zip(core.PHASE_LAGS, ("a", "b", "c"), "abc"):
        top.curve([(x, peak * math.cos(2 * PI * x - lag - phi)) for x in xs], cls + " thick")
    fig.text(62, 37, sym("i", "a") + ", " + sym("i", "b") + ", " + sym("i", "c"), "inkf", raw=True)
    bottom = Plot(fig, 62, 172, 356, 92, (0.0, 1.0), (-27.0, 27.0))
    bottom.hgrid([-20, 20], ["\u221220 A", "+20 A"])
    bottom.axes()
    bottom.curve([(0.0, state["i_d"]), (1.0, state["i_d"])], "hl thick")
    bottom.curve([(0.0, state["i_q"]), (1.0, state["i_q"])], "c thick")
    bottom.label(0.5, state["i_d"], sym("i", "d", f" = {state['i_d']:.1f} A"), "hlf s", "middle", dy=-6)
    bottom.label(0.5, state["i_q"], sym("i", "q", f" = {num(state['i_q'])} A"), "cf s", "middle", dy=15)
    bottom.xticks([0, 0.25, 0.5, 0.75, 1.0], ["0" + DEG, "90" + DEG, "180" + DEG, "270" + DEG, "360" + DEG])
    fig.text(240, 160, T("Clarke and Park transform \u2193", "Clarke 与 Park 变换 \u2193"), "mutef s", "middle")
    return fig


def fig_vector_diagram() -> Figure:
    state = dq_lab.steady_state(OP, R_PHASE)
    fig = Figure(330, T("The dq frame: d on the voltage vector, q ninety degrees ahead", "dq 坐标系：d 轴在电压矢量上，q 轴超前 90 度"),
                 T("A fixed alpha-beta frame and a dq frame rotated by the angle theta. The source voltage vector lies on the d axis. "
                   "The current vector lags it by 25.8 degrees; its projection on d is i d, 20.4 A, and its projection on q is "
                   "i q, minus 9.9 A.",
                   "固定的 αβ 坐标系和转过角度 θ 的 dq 坐标系。电源电压矢量落在 d 轴上；电流矢量滞后 25.8 度，在 d 轴上的投影为 i d = 20.4 A，"
                   "在 q 轴上的投影为 i q = −9.9 A。"))
    fig.heading(T("Project the current on d and q", "把电流投影到 d 轴和 q 轴"))
    cx, cy, theta = 150.0, 240.0, math.radians(56.0)
    fig.arrow(cx - 30, cy, cx + 232, cy, "mute thin", "mutef")
    fig.arrow(cx, cy + 30, cx, cy - 178, "mute thin", "mutef")
    fig.text(cx + 236, cy + 4, "\u03b1", "mutef s")
    fig.text(cx + 6, cy - 176, "\u03b2", "mutef s")
    unit_d, unit_q = (math.cos(theta), -math.sin(theta)), (-math.sin(theta), -math.cos(theta))
    fig.arrow(cx, cy, cx + 222 * unit_d[0], cy + 222 * unit_d[1], "ink thin", "inkf")
    fig.arrow(cx, cy, cx + 120 * unit_q[0], cy + 120 * unit_q[1], "ink thin", "inkf")
    fig.text(cx + 226 * unit_d[0] + 4, cy + 226 * unit_d[1] + 4, "d", "inkf")
    fig.text(cx + 126 * unit_q[0] - 4, cy + 126 * unit_q[1], "q", "inkf", "end")
    v_len, i_scale = 196.0, 7.6
    fig.arrow(cx, cy, cx + v_len * unit_d[0], cy + v_len * unit_d[1], "a thick", "af", 8)
    fig.text(cx + v_len * unit_d[0] - 10, cy + v_len * unit_d[1] + 2, sym("v", "", f" = {state['v_d']:.0f} V"), "af s", "end", raw=True)
    tip = (cx + i_scale * (state["i_d"] * unit_d[0] + state["i_q"] * unit_q[0]), cy + i_scale * (state["i_d"] * unit_d[1] + state["i_q"] * unit_q[1]))
    foot = (cx + i_scale * state["i_d"] * unit_d[0], cy + i_scale * state["i_d"] * unit_d[1])
    fig.line(tip[0], tip[1], foot[0], foot[1], "c dash")
    shift = (3.5 * unit_q[0], 3.5 * unit_q[1])  # drawn beside the voltage vector, not on top of it
    fig.line(cx - shift[0], cy - shift[1], foot[0] - shift[0], foot[1] - shift[1], "hl thick")
    fig.arrow(cx, cy, tip[0], tip[1], "b thick", "bf", 8)
    fig.text(tip[0] + 8, tip[1] + 4, sym("i", "", f" = {OP.current_peak:.1f} A"), "bf s", raw=True)
    fig.text(foot[0] - 12, foot[1] + 2, sym("i", "d", f" = {state['i_d']:.1f} A"), "hlf s", "end", raw=True)
    fig.text((tip[0] + foot[0]) / 2 + 10, (tip[1] + foot[1]) / 2 - 2, sym("i", "q", f" = {num(state['i_q'])} A"), "cf s", raw=True)
    radius = 34.0
    arc_end = (cx + radius * math.cos(theta), cy - radius * math.sin(theta))
    fig.add(f'<path d="M {cx + radius:.2f} {cy:.2f} A {radius:.0f} {radius:.0f} 0 0 0 {arc_end[0]:.2f} {arc_end[1]:.2f}" class="mute thin"/>')
    fig.text(cx + radius + 8, cy + 16, "\u03b8 = \u03c9t", "mutef s")
    fig.text(14, 312, T(f"the current lags the voltage by \u03c6 = {math.degrees(OP.phi):.1f}{DEG}, so ",
                        f"电流滞后电压 \u03c6 = {math.degrees(OP.phi):.1f}{DEG}，所以 ") + sym("i", "q", T(" is negative", " 为负")), "mutef s", raw=True)
    return fig


def fig_loop_block_diagram() -> Figure:
    fig = Figure(250, T("The d-axis current loop", "d 轴电流环"),
                 T("Block diagram. The current reference minus the measured current feeds a PI controller. The source voltage and the "
                   "cross-coupling term are added to its output. The sum passes the delay of sampling and PWM, about one and a half "
                   "switching periods, and drives the plant one over R plus s L, whose output is the current that is fed back.",
                   "方框图。电流给定减去实测电流后送入 PI 控制器；其输出加上电源电压前馈和交叉耦合补偿；总和经过采样与 PWM 的延迟"
                   "（约 1.5 个开关周期），驱动被控对象 1/(R + sL)，其输出电流被反馈回来。"))
    fig.heading(T("One axis of the current loop", "电流环的一个轴"))
    y = 104.0

    def box(x: float, w: float, label_top: str, label_bottom: str = "", cls: str = "softh hl") -> None:
        fig.rect(x, y - 24, w, 48, cls + " o2", 6)
        fig.text(x + w / 2, y + (0 if label_bottom else 4), label_top, "inkf s", "middle", raw=True)
        if label_bottom:
            fig.text(x + w / 2, y + 15, label_bottom, "mutef s", "middle", raw=True)

    fig.text(8, y - 8, sym("i", "d", "*"), "inkf", raw=True)
    fig.arrow(8, y, 38, y)
    fig.circle(46, y, 8, "ink")
    fig.text(32, y - 5, "+", "mutef s", "middle")
    fig.text(56, y + 20, "\u2212", "mutef s", "middle")
    fig.arrow(54, y, 74, y)
    box(74, 58, "PI", sym("K", "p", ", ") + sym("K", "i"))
    fig.arrow(132, y, 152, y)
    fig.circle(160, y, 8, "ink")
    fig.text(160, y + 4, "+", "inkf s", "middle")
    fig.arrow(160, y - 46, 160, y - 8, "b", "bf")
    fig.text(160, y - 52, sym("v", "d", " \u2212 \u03c9L") + sym("i", "q"), "bf s", "middle", raw=True)
    fig.arrow(168, y, 188, y)
    box(188, 78, T("delay", "延迟"), sym("\u2248 1.5 T", "sw"), "softa a")
    fig.arrow(266, y, 286, y)
    box(286, 84, "1 / (R + sL)", T("plant", "被控对象"), "softb b")
    fig.arrow(370, y, 426, y)
    fig.text(424, y - 8, sym("i", "d"), "inkf", "end", raw=True)
    fig.dot(396, y)
    fig.line(396, y, 396, y + 60)
    fig.line(396, y + 60, 46, y + 60)
    fig.arrow(46, y + 60, 46, y + 8)
    fig.text(220, y + 78, T("sampled once per switching period", "每个开关周期采样一次"), "mutef s", "middle")
    fig.text(14, 222, T("feed-forward from above: source voltage and coupling, so the PI", "上方的前馈：电源电压与耦合项，"), "mutef s")
    fig.text(14, 238, T("only has to handle the error; q axis alike, with +\u03c9L", "PI 只需处理误差；q 轴相同，耦合项为 +\u03c9L") + sym("i", "d"), "mutef s", raw=True)
    return fig


def fig_step_response() -> Figure:
    w_c = 2.0 * PI * OP.f_sw / 20.0
    kp, ki = w_c * OP.l_phase, w_c * R_PHASE
    step = dq_lab.simulate_step(OP, R_PHASE, kp, ki, 0.1, periods=30)
    coupled = dq_lab.simulate_step(OP, R_PHASE, kp, ki, 0.1, decoupling=False, periods=30)
    target = dq_lab.steady_state(OP, R_PHASE)
    fig = Figure(332, T("Step of the d-axis current reference", "d 轴电流给定阶跃"),
                 T("Simulated response to a 10 percent step of the d-axis current reference, from 18.4 A to 20.4 A, with a crossover "
                   "at one twentieth of the switching frequency. The current starts to move after two sampling periods, reaches the "
                   "reference in about 0.5 ms and overshoots by 2 percent. The q-axis current is disturbed by less than 0.1 A with "
                   "decoupling and by 0.2 A without it.",
                   "d 轴电流给定阶跃 10%（18.4 A → 20.4 A）的仿真响应，穿越频率为开关频率的二十分之一。电流在两个采样周期后才开始变化，"
                   "约 0.5 ms 到达给定，超调 2%。有解耦时 q 轴电流扰动小于 0.1 A，无解耦时为 0.2 A。"))
    fig.heading(T("A 10 % step: fast, with almost no overshoot", "10% 阶跃：快，几乎无超调"))
    t_end = 30 * OP.t_sw
    top = Plot(fig, 62, 48, 356, 120, (0.0, t_end), (18.0, 20.8))
    top.hgrid([18.5, 19.5, 20.5], ["18.5 A", "19.5 A", "20.5 A"])
    top.axes(zero=False, box=True)
    top.curve([(0.0, step["i_d_final"]), (t_end, step["i_d_final"])], "mute dash")
    top.curve([(t, d) for t, d, *_ in step["trace"]], "hl thick")
    fig.text(62, 41, sym("i", "d"), "hlf", raw=True)
    top.label(t_end, step["i_d_final"], T("reference", "给定"), "mutef s", "end", dx=-4, dy=-6, raw=False)
    bottom = Plot(fig, 62, 196, 356, 70, (0.0, t_end), (-0.26, 0.12))
    bottom.hgrid([-0.2, 0.0], ["\u22120.2 A", "0"])
    bottom.axes(zero=False, box=True)
    bottom.curve([(t, q_ - target["i_q"]) for t, _, q_, *_ in coupled["trace"]], "mute dash")
    bottom.curve([(t, q_ - target["i_q"]) for t, _, q_, *_ in step["trace"]], "c thick")
    fig.text(62, 189, T("change of ", "") + sym("i", "q") + T("", " 的变化"), "cf", raw=True)
    ticks = [0.0, 0.001, 0.002, 0.003]
    bottom.xticks(ticks, ["0", "1 ms", "2 ms", "3 ms"])
    fig.line(14, 296, 36, 296, "c thick")
    fig.text(42, 300, T("with decoupling", "有解耦"), "cf s")
    fig.line(14, 314, 36, 314, "mute dash")
    fig.text(42, 318, T("without decoupling: decays with L/R = 125 ms", "无解耦：按 L/R = 125 ms 衰减"), "mutef s")
    return fig


def fig_phase_margin() -> Figure:
    ts = OP.t_sw
    fig = Figure(292, T("Phase margin against crossover frequency", "相位裕度随穿越频率的变化"),
                 T("The phase margin of the sampled current loop falls almost linearly as the crossover frequency is raised: about 63 "
                   "degrees at one twentieth of the switching frequency, 35 degrees at one tenth, and zero near one sixth, where the "
                   "loop becomes unstable. The dashed line is the estimate 90 degrees minus the delay of one and a half switching periods.",
                   "采样电流环的相位裕度随穿越频率升高几乎线性下降：开关频率的二十分之一处约 63 度，十分之一处 35 度，约六分之一处降到零，环路失稳。"
                   "虚线为估算式：90 度减去 1.5 个开关周期延迟带来的相位滞后。"))
    fig.heading(T("Delay sets the limit on bandwidth", "延迟决定带宽的上限"))
    plot = Plot(fig, 62, 44, 340, 170, (0.0, 0.2), (-20.0, 95.0))
    fig.rect(plot.x, plot.py(0.0), plot.w, plot.py(-20.0) - plot.py(0.0), "softa")
    plot.hgrid([0, 30, 60, 90], ["0" + DEG, "30" + DEG, "60" + DEG, "90" + DEG])
    plot.axes(box=True)
    ratios = [0.01 + 0.005 * k for k in range(37)]
    exact = []
    for ratio in ratios:
        w_c = 2.0 * PI * ratio * OP.f_sw
        exact.append((ratio, dq_lab.margins(w_c * OP.l_phase, w_c * R_PHASE, OP.l_phase, R_PHASE, ts)["phase_margin_deg"]))
    plot.curve([(r, 90.0 - 360.0 * r * 1.5) for r in ratios], "mute dash")
    plot.curve(exact, "hl thick")
    for ratio, label in ((0.05, "1/20"), (0.1, "1/10")):
        w_c = 2.0 * PI * ratio * OP.f_sw
        value = dq_lab.margins(w_c * OP.l_phase, w_c * R_PHASE, OP.l_phase, R_PHASE, ts)["phase_margin_deg"]
        fig.dot(plot.px(ratio), plot.py(value), "hlf", 3.6)
        plot.label(ratio, value, f"{value:.0f}{DEG}", "hlf s", dx=7, dy=-5, raw=False)
    plot.label(0.1, -10.0, T("unstable", "不稳定"), "af s", "middle", dy=4, raw=False)
    plot.xticks([0.0, 0.05, 0.1, 0.15, 0.2], ["0", "1/20", "1/10", "3/20", "1/5"])
    fig.text(232, 246, T("crossover frequency / switching frequency", "穿越频率 / 开关频率"), "mutef s", "middle")
    fig.text(14, 37, T("phase margin", "相位裕度"), "inkf s")
    fig.line(14, 268, 36, 268, "hl thick")
    fig.text(42, 272, T("sampled loop", "采样环路"), "hlf s")
    fig.line(150, 268, 172, 268, "mute dash")
    fig.text(178, 272, sym("90" + DEG + " \u2212 360" + DEG + " \u00b7 f", "c", " \u00b7 1.5 ") + sym("T", "sw"), "mutef s", raw=True)
    return fig



FIGURES = {
    "l1-bridge-state": fig_bridge_state,
    "l1-pole-voltage": fig_pole_voltage,
    "l1-eight-states": fig_eight_states,
    "l1-voltage-definitions": fig_voltage_definitions,
    "l1-six-step": fig_six_step,
    "l1-space-vectors": fig_hexagon,
    "l2-carrier-reference": fig_carrier_reference,
    "l2-duty-cycle": fig_duty_cycle,
    "l2-linear-range": fig_linear_range,
    "l2-spectrum": fig_spectrum,
    "l2-current-ripple": fig_current_ripple,
    "l3-references": fig_references,
    "l3-zero-sequence": fig_zero_sequence,
    "l3-line-unchanged": fig_line_unchanged,
    "l3-hexagon-limits": lambda: fig_hexagon(True),
    "l3-dwell-times": fig_dwell_times,
    "l4-who-conducts": fig_who_conducts,
    "l4-commutation": fig_commutation,
    "l4-currents-vs-mcos": fig_currents_vs_mcos,
    "l4-dc-link-current": fig_dc_link_current,
    "l4-capacitor-rms": fig_capacitor_rms,
    "l5-abc-to-dq": fig_abc_to_dq,
    "l5-vector-diagram": fig_vector_diagram,
    "l5-loop-block-diagram": fig_loop_block_diagram,
    "l5-step-response": fig_step_response,
    "l5-phase-margin": fig_phase_margin,
}


def build() -> dict[str, str]:
    global LANG
    outputs = {}
    for language, suffix in (("en", ""), ("zh-CN", ".zh-CN")):
        LANG = language
        for name, function in FIGURES.items():
            outputs[f"{OUT}/{name}{suffix}.svg"] = function().render()
    LANG = "en"
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="fail if a committed figure differs from the drawing code")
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
    extra = sorted(p.name for p in (ROOT / OUT).glob("*.svg") if p.name not in expected)
    if args.check and (stale or extra):
        parser.error(f"Stale or unexpected figures: {', '.join(stale + extra)}; run python scripts/build_inverter_figures.py")
    print(f"{len(outputs)} figures in {OUT}")


if __name__ == "__main__":
    main()
