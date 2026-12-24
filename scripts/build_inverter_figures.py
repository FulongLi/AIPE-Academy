"""Draw the figures of the module "Three-phase inverter and modulation".

Every figure is drawn here, from the same lab code the lessons use, as an original vector image
(SVG) in an English and a Chinese edition:

    assets/power-electronics/three-phase-inverter/<name>.svg             wide, for a desktop page
    assets/power-electronics/three-phase-inverter/<name>.narrow.svg      narrow, for a phone
    assets/power-electronics/three-phase-inverter/<name>.zh-CN.svg and <name>.zh-CN.narrow.svg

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
import figure_style as lib  # noqa: E402
from figure_style import Figure, Plot, size, sym, units  # noqa: E402

OUT = "assets/power-electronics/three-phase-inverter"
OP = core.OperatingPoint()
LANG = "en"
PI = math.pi
DEG = "\u00b0"


def T(en: str, zh: str) -> str:
    return zh if LANG == "zh-CN" else en


def signed(value: float, digits: int = 0) -> str:
    text = f"{value:+.{digits}f}".replace("-", "\u2212")
    return "0" if float(f"{value:.{digits}f}") == 0 else text


DEGREES = ([0, 0.25, 0.5, 0.75, 1.0], ["0" + DEG, "90" + DEG, "180" + DEG, "270" + DEG, "360" + DEG])
CYCLE = [x / 360.0 for x in range(361)]


def num(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}".replace("-", "\u2212")




PHASE = ("s1", "s2", "s3")  # phase a blue, b orange, c green in every figure


# ----------------------------------------------------------------------------- schematic parts

def switch(fig: Figure, x: float, y_top: float, y_bottom: float, closed: bool, cls: str) -> None:
    """A switch as two terminals and a blade; a closed switch is drawn in the phase colour."""
    a, b = y_top + 0.28 * (y_bottom - y_top), y_bottom - 0.28 * (y_bottom - y_top)
    live = cls if closed else "ink"
    fig.line(x, y_top, x, a, live)
    fig.line(x, b, x, y_bottom, live)
    if closed:
        fig.line(x, a, x, b, live + " thick")
    else:
        fig.line(x, b, x + 0.42 * (b - a), a + 2, "ink")
    fig.node(x, a, (cls + "f") if closed else "inkf")
    fig.node(x, b, (cls + "f") if closed else "inkf")


def split_source(fig: Figure, x: float, top: float, bottom: float) -> float:
    """Two stacked DC sources with the midpoint O; returns the midpoint height."""
    mid = (top + bottom) / 2.0
    for y0, y1 in ((top, mid), (mid, bottom)):
        centre = (y0 + y1) / 2.0
        fig.line(x, y0, x, centre - 4)
        fig.line(x, centre + 4, x, y1)
        fig.line(x - 10, centre - 4, x + 10, centre - 4)
        fig.line(x - 5, centre + 4, x + 5, centre + 4, "ink thick")
    fig.node(x, mid)
    fig.text(x - 9, mid + size("text") * 0.35, "O", "", "end")
    return mid


# ----------------------------------------------------------------------------- lesson 1

def fig_bridge_state() -> Figure:
    state = (1, 0, 0)
    line, phase = core.line_voltages(state, OP.v_dc), core.phase_voltages(state, OP.v_dc)
    fig = Figure(208, T("State (1, 0, 0): leg a to the positive rail, b and c to the negative", "状态 (1, 0, 0)：a 相接正母线，b、c 相接负母线"),
                 T(f"Two-level bridge, DC link {OP.v_dc:.0f} V, star-connected load without neutral", f"两电平逆变桥，直流母线 {OP.v_dc:.0f} V，星形联结负载，不接中性线"),
                 T("Three half-bridge legs between the DC rails feed a star-connected load. Leg a is connected to the positive rail, "
                   "legs b and c to the negative rail. With an 800 V DC link the line voltage a to b is 800 V, the phase voltage of a "
                   "is 533 V and those of b and c are minus 267 V.",
                   "三个半桥桥臂接在直流母线之间，向星形联结的负载供电。a 相接正母线，b、c 相接负母线。直流母线 800 V 时，线电压 ab 为 800 V，"
                   "a 相相电压 533 V，b、c 相各为 −267 V。"))
    top, bottom, left, legs, load_x, star_x = 14.0, 192.0, 44.0, (140.0, 200.0, 260.0), 312.0, 410.0
    fig.line(left, top, legs[2], top)
    fig.line(left, bottom, legs[2], bottom)
    mid = split_source(fig, left, top, bottom)
    fig.text(legs[2] + 10, top + 5, "+", "secf")
    fig.text(legs[2] + 10, bottom + 5, "\u2212", "secf")
    for k, (x, cls) in enumerate(zip(legs, PHASE)):
        node_y = mid - 22.0 + 22.0 * k
        switch(fig, x, top, node_y, bool(state[k]), cls)
        switch(fig, x, node_y, bottom, not state[k], cls)
        fig.line(x, node_y, load_x, node_y, cls)
        fig.rect(load_x, node_y - 7, 52, 14, "neutral f", 3)
        fig.line(load_x + 52, node_y, star_x, node_y, cls)
        fig.node(x, node_y, cls + "f", units(3.4))
        fig.text(x - 8, node_y - 6, "abc"[k], "", "end")
        fig.text(x + 9, top + 0.2 * (node_y - top), ("S1", "S3", "S5")[k], "s secf")
        fig.text(x + 9, bottom - 0.08 * (bottom - node_y), ("S4", "S6", "S2")[k], "s secf")
    fig.line(star_x, mid - 22, star_x, mid + 22)
    fig.node(star_x, mid)
    fig.text(star_x + 8, mid + size("text") * 0.35, "n")
    fig.text(load_x + 26, mid - 36, T("load", "负载"), "s secf", "middle")
    fig.legend([("dot", "inkf", sym("v", "ab", f" = {signed(line[0])} V")), ("dot", "inkf", sym("v", "bc", f" = {signed(line[1])} V")),
                ("dot", "s1f", sym("v", "an", f" = {signed(phase[0])} V")),
                ("dot", "s2f", sym("v", "bn", " = ") + sym("v", "cn", f" = {signed(phase[1])} V"))])
    return fig


def fig_pole_voltage() -> Figure:
    fig = Figure(206, T("One leg has two states, so its output has two levels", "一个桥臂只有两种状态，输出也就只有两个电平"),
                 T("Pole voltage: leg output against the DC-link midpoint O", "桥臂电压：桥臂输出相对直流母线中点 O 的电压"),
                 T("One half-bridge leg drawn twice. With the upper switch closed the output sits at plus half the DC-link voltage "
                   "against the midpoint O; with the lower switch closed it sits at minus half.",
                   "同一个半桥桥臂画了两次：上管导通时，输出相对中点 O 为正的一半母线电压；下管导通时为负的一半。"))
    for x0, s in ((44.0, 1), (264.0, 0)):
        top, bottom, leg = 12.0, 142.0, x0 + 84.0
        fig.line(x0, top, leg, top)
        fig.line(x0, bottom, leg, bottom)
        mid = split_source(fig, x0, top, bottom)
        switch(fig, leg, top, mid, bool(s), "s1")
        switch(fig, leg, mid, bottom, not s, "s1")
        fig.line(leg, mid, leg + 40, mid, "s1")
        fig.node(leg, mid, "s1f", units(3.4))
        fig.text(leg + 46, mid + size("text") * 0.35, "a")
        fig.text(x0 + 50, 170, sym("s", "a", f" = {s}"), "", "middle", raw=True)
        fig.text(x0 + 50, 170 + size("text") * 1.4, sym("v", "aO", " = ") + ("+" if s else "\u2212") + sym("V", "dc", "/2"), "", "middle", raw=True)
    return fig


def fig_eight_states() -> Figure:
    table = states_lab.state_table(OP.v_dc)
    fig = Figure(400, T("Three legs with two positions each give eight states", "三个桥臂各两个位置，共八个状态"),
                 T(f"Filled: leg connected to the positive rail. Voltages in volts for a {OP.v_dc:.0f} V DC link", f"实心：桥臂接正母线。电压单位为伏，直流母线 {OP.v_dc:.0f} V"),
                 T("A grid with one column per switching state V0 to V7 and one row per leg; a filled square means the leg is "
                   "connected to the positive rail. Below each column: the line voltage a to b and the phase voltage of a for an "
                   "800 V DC link. V0 and V7 give zero output.",
                   "每个开关状态 V0–V7 占一列，每个桥臂占一行；实心方块表示该桥臂接正母线。每列下方给出 800 V 母线时的线电压 ab 和 a 相相电压。"
                   "V0 与 V7 输出为零。"))
    # The wide edition shows the eight states in one row; the narrow one in two rows of four, so the numbers keep apart.
    per_row = 4 if lib.EDITION == "narrow" else 8
    x0, dx, y0, dy, box = 66.0, 46.0 * 8 / per_row, 26.0, 30.0, 20.0
    block = 3 * dy + 94.0
    for k, row in enumerate(table):
        top = y0 + (k // per_row) * block
        if k % per_row == 0:
            for r, leg in enumerate("abc"):
                fig.text(8, top + r * dy + 15, sym("s", leg), "", raw=True)
            fig.text(8, top + 3 * dy + 22, sym("v", "ab"), "", raw=True)
            fig.text(8, top + 3 * dy + 50, sym("v", "an"), "", raw=True)
        cx = x0 + (k % per_row) * dx
        fig.text(cx + box / 2, top - 8, row["name"], "s secf", "middle")
        for r, leg in enumerate("abc"):
            if row["state"][leg]:
                fig.fill_rect(cx, top + r * dy, box, box, PHASE[r] + "f", 3)
            else:
                fig.rect(cx, top + r * dy, box, box, "neutral f", 3)
        for j, value in enumerate((row["line_voltages"]["ab"]["value"], row["phase_voltages_vs_n"]["a"]["value"])):
            fig.text(cx + box / 2, top + 3 * dy + 22 + 28 * j, signed(value), "s num" + (" secf" if row["kind"] == "zero" else ""), "middle")
    return fig


def fig_voltage_definitions() -> Figure:
    fig = Figure(236, T("One output, three voltages: it depends on the reference point", "同一个输出端，三种电压：取决于参考点"),
                 T("Pole voltage to the midpoint O, line voltage to another leg, phase voltage to the star point n", "桥臂电压相对中点 O，线电压相对另一桥臂，相电压相对中性点 n"),
                 T("The three leg outputs a, b and c connect through the three load phases to the star point n; O is the DC-link "
                   "midpoint. The pole voltage is measured from a to O, the line voltage from a to b, the phase voltage from a to n, "
                   "and the common-mode voltage from n to O.",
                   "三个桥臂输出 a、b、c 经三相负载接到中性点 n；O 是直流母线中点。桥臂电压从 a 量到 O，线电压从 a 量到 b，相电压从 a 量到 n，"
                   "共模电压从 n 量到 O。"))
    ox, oy, nx, ys = 40.0, 118.0, 380.0, (56.0, 118.0, 180.0)
    fig.node(ox, oy, "inkf", units(3.4))
    fig.text(ox - 10, oy + 5, "O", "", "end")
    for y, cls, name in zip(ys, PHASE, "abc"):
        fig.line(170, y, 262, y, cls)
        fig.rect(262, y - 7, 54, 14, "neutral f", 3)
        fig.line(316, y, nx, y, cls)
        fig.node(170, y, cls + "f", units(3.4))
        fig.text(160, y + 5, name, "", "end")
    fig.line(nx, ys[0], nx, ys[2])
    fig.node(nx, oy, "inkf", units(3.4))
    fig.text(nx + 9, oy + 5, "n")
    fig.arrow(ox + 8, oy - 6, 150, ys[0] + 6, "sec", "secf")
    fig.text(78, 74, sym("v", "aO"), "", "middle", raw=True)
    fig.arrow(206, ys[1] - 7, 206, ys[0] + 8, "sec", "secf")
    fig.text(214, 92, sym("v", "ab"), "", raw=True)
    fig.line(nx, ys[0], nx, 24, "sec dot")
    fig.line(170, ys[0] - 9, 170, 24, "sec dot")
    fig.arrow(nx - 4, 24, 176, 24, "sec", "secf")
    fig.text(275, 18, sym("v", "an"), "", "middle", raw=True)
    fig.line(ox, oy + 10, ox, 216, "sec")
    fig.line(ox, 216, nx, 216, "sec")
    fig.arrow(nx, 216, nx, ys[2] + 8, "sec", "secf")
    fig.text(210, 232, sym("v", "nO", T(" (common mode)", "（共模）")), "", "middle", raw=True)
    return fig


def fig_six_step() -> Figure:
    result = states_lab.six_step(OP.v_dc)
    peak = result["phase_voltage_fundamental_peak"]["value"]
    fig = Figure(340, T("Without PWM the phase voltage is a six-step staircase", "不加 PWM 时，相电压是六拍阶梯波"),
                 T(f"Pole, line and phase voltage in volts over one period, DC link {OP.v_dc:.0f} V", f"一个周期内的桥臂电压、线电压和相电压（伏），直流母线 {OP.v_dc:.0f} V"),
                 T("Three stacked waveforms over one period for an 800 V DC link. The pole voltage of leg a is a square wave of "
                   "plus and minus 400 V. The line voltage a to b has three levels: 800 V, zero and minus 800 V. The phase voltage "
                   "of a is a six-step staircase of 267 V and 533 V; its fundamental, shown dashed, has a peak of 509 V.",
                   "800 V 母线下一个周期内的三条波形。a 相桥臂电压是 ±400 V 方波；线电压 ab 有三个电平：800 V、0、−800 V；"
                   "a 相相电压是 267 V 与 533 V 的六拍阶梯波，其基波（虚线）峰值为 509 V。"))
    windows = [states_lab.six_step_windows(p) for p in range(3)]
    edges = sorted({0.0, 1.0} | {e for w in windows for seg in w for e in seg})
    rows = ((sym("v", "aO"), "s1", lambda s: core.pole_voltages(s, OP.v_dc)[0], 400.0),
            (sym("v", "ab"), "ink", lambda s: core.line_voltages(s, OP.v_dc)[0], 800.0),
            (sym("v", "an"), "s1", lambda s: core.phase_voltages(s, OP.v_dc)[0], 2 * OP.v_dc / 3))
    for k, (label, cls, func, span) in enumerate(rows):
        plot = Plot(fig, 46, 8 + 110 * k, 340, 80, (0.0, 1.0), (-1.2 * span, 1.2 * span))
        plot.grid([-span, span], [signed(-span), signed(span)])
        state_at = lambda x: tuple(int(any(a <= x < b for a, b in windows[p])) for p in range(3))
        points = [(x0, func(state_at(0.5 * (x0 + x1)))) for x0, x1 in zip(edges, edges[1:])] + [(1.0, 0.0)]
        if k == 2:
            plot.curve([(x, peak * math.cos(2 * PI * x)) for x in CYCLE], "sec dash")
        plot.steps(points, cls + " thick")
        plot.end(points[-2][1], label, dot=cls + "f")
        if k == 2:
            plot.xticks(*DEGREES)
    fig.cursor = size("small") * 0.8
    fig.legend([("dash", "sec", T(f"fundamental of the phase voltage, peak {peak:.0f} V", f"相电压基波，峰值 {peak:.0f} V"))])
    return fig


def hexagon(fig: Figure, cx: float, cy: float, radius: float, fill: str = "neutral f"):
    """Hexagon of the six active vectors with their labels; returns the scale in units per volt."""
    scale = radius / (2.0 * OP.v_dc / 3.0)
    fig.line(cx - radius - 26, cy, cx + radius + 26, cy, "grid thin")
    fig.line(cx, cy + radius + 6, cx, cy - radius - 6, "grid thin")
    corners = []
    for state in states_lab.SIX_STEP_SEQUENCE:
        v = core.space_vector(state, OP.v_dc)
        corners.append((cx + scale * v.real, cy - scale * v.imag))
    fig.polygon(corners, fill)
    return scale, corners


def hexagon_labels(fig: Figure, cx: float, cy: float, radius: float, corners, arrows: str = "ink") -> None:
    for state, (x, y) in zip(states_lab.SIX_STEP_SEQUENCE, corners):
        fig.arrow(cx, cy, x, y, arrows, "inkf" if arrows.startswith("ink") else "secf")
        ux, uy = (x - cx) / radius, (y - cy) / radius
        anchor = "start" if ux > 0.9 else "end" if ux < -0.9 else "middle"
        fig.text(x + 9 * ux, y + 18 * uy + 5, f"{states_lab.STATE_NAMES[state]} ({state[0]}{state[1]}{state[2]})", "s", anchor)


def fig_hexagon() -> Figure:
    fig = Figure(292, T("The eight states are six vectors and two zeros", "八个状态就是六个矢量加两个零矢量"),
                 T(f"Voltage vectors in the \u03b1\u03b2 plane; each active vector is 2/3 of the DC link = {2 * OP.v_dc / 3:.0f} V long",
                   f"\u03b1\u03b2 平面上的电压矢量；每个有效矢量长度为母线电压的 2/3 = {2 * OP.v_dc / 3:.0f} V"),
                 T("Six active vectors of length two thirds of the DC-link voltage point to the corners of a regular hexagon, 60 degrees "
                   "apart, labelled with their switching states; the two zero vectors sit at the centre.",
                   "六个有效矢量长度为母线电压的三分之二，指向正六边形的六个顶点，相隔 60 度，并标出各自的开关状态；两个零矢量位于中心。"))
    cx, cy, radius = 220.0, 146.0, 100.0
    _, corners = hexagon(fig, cx, cy, radius)
    hexagon_labels(fig, cx, cy, radius, corners)
    fig.dot(cx, cy, "inkf")
    fig.text(cx - 14, cy - 10, "V0 (000)", "s secf", "end")
    fig.text(cx - 14, cy + 22, "V7 (111)", "s secf", "end")
    fig.text(cx + radius + 26, cy + 20, "\u03b1", "s secf", "end")
    fig.text(cx + 8, cy - radius - 2, "\u03b2", "s secf")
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
    fig = Figure(252, T("The pole voltage follows the reference on average", "桥臂电压的平均值跟随调制波"),
                 T(f"Top: reference and carrier. Bottom: pole voltage in volts. M = {m_index:.2f}; 9 carrier periods per cycle here, 201 in the example",
                   f"上：调制波与载波。下：桥臂电压（伏）。M = {m_index:.2f}；图中每周期 9 个载波周期，算例为 201 个"),
                 T("Top: a sinusoidal reference of amplitude 0.84 and a triangular carrier with nine periods per fundamental period. "
                   "Bottom: the pole voltage of leg a, plus 400 V while the reference is above the carrier and minus 400 V otherwise. "
                   "Its local average follows the reference, shown dashed.",
                   "上：幅值 0.84 的正弦调制波与每个基波周期九个周期的三角载波。下：a 相桥臂电压，调制波高于载波时为 +400 V，否则为 −400 V；"
                   "其局部平均值跟随调制波（虚线）。"))
    reference = [(x, m_index * math.cos(2 * PI * x)) for x in CYCLE]
    top = Plot(fig, 46, 8, 340, 92, (0.0, 1.0), (-1.2, 1.2))
    top.grid([-1.0, 1.0], ["\u22121", "+1"])
    top.curve(carrier_points(pulses), "s4 thin")
    top.curve(reference, "s1 thick")
    top.end(m_index, sym("m", "a"), dot="s1f")
    bottom = Plot(fig, 46, 128, 340, 92, (0.0, 1.0), (-1.2, 1.2))
    bottom.grid([-1.0, 1.0], [signed(-OP.v_dc / 2), signed(OP.v_dc / 2)])
    bottom.steps(pwm_steps(windows, 1.0, -1.0), "s1")
    bottom.curve(reference, "sec dash")
    bottom.end(1.0, sym("v", "aO"))
    bottom.xticks(*DEGREES)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s4", T("carrier", "载波")), ("dash", "sec", T("local average of the pole voltage", "桥臂电压的局部平均值"))])
    return fig


def fig_duty_cycle() -> Figure:
    m_value = 0.4
    duty = core.duty_cycle(m_value)
    on, off = (1.0 - m_value) / 4.0, (3.0 + m_value) / 4.0
    fig = Figure(238, T(f"A reference of {m_value} keeps the upper switch on for {100 * duty:.0f} % of the period", f"调制波为 {m_value} 时，上管在 {100 * duty:.0f}% 的周期内导通"),
                 T("One carrier period. Top: carrier and reference. Bottom: pole voltage and its average", "一个载波周期。上：载波与调制波。下：桥臂电压及其平均值"),
                 T("One period of the triangular carrier with a constant reference of 0.4. The upper switch is on while the reference "
                   "is above the carrier, which is 70 percent of the period. The pole voltage averaged over the period is 0.4 times "
                   "half the DC-link voltage.",
                   "一个三角载波周期，调制波恒为 0.4。调制波高于载波时上管导通，占周期的 70%；桥臂电压在该周期内的平均值为 0.4 倍的半母线电压。"))
    top = Plot(fig, 58, 8, 300, 88, (0.0, 1.0), (-1.2, 1.2))
    bottom = Plot(fig, 58, 128, 300, 80, (0.0, 1.0), (-1.3, 1.3))
    top.band(on, off)
    bottom.band(on, off)
    top.grid([-1.0, 1.0], ["\u22121", "+1"])
    top.curve([(0.0, 1.0), (0.5, -1.0), (1.0, 1.0)], "s4")
    top.curve([(0.0, m_value), (1.0, m_value)], "s1 thick")
    top.end(m_value, sym("m", "", f" = {m_value}"))
    bottom.grid([-1.0, 1.0], [None, None])
    fig.text(52, bottom.py(1.0) + 5, sym("+V", "dc", "/2"), "s secf", "end", raw=True)
    fig.text(52, bottom.py(-1.0) + 5, sym("\u2212V", "dc", "/2"), "s secf", "end", raw=True)
    bottom.steps([(0.0, -1.0), (on, 1.0), (off, -1.0), (1.0, -1.0)], "s1 thick")
    bottom.curve([(0.0, m_value), (1.0, m_value)], "sec dash")
    bottom.end(m_value, T("average", "平均值"))
    fig.text(top.px(0.5), 116, sym("d", "", f" = (1 + m)/2 = {duty:.2f}"), "", "middle", raw=True)
    bottom.xticks([0.0, 1.0], ["0", sym("T", "sw")])
    return fig


def fig_linear_range() -> Figure:
    v_dc = OP.v_dc
    gain = math.sqrt(3.0) / (2.0 * math.sqrt(2.0)) * v_dc
    six = math.sqrt(6.0) / PI * v_dc
    m_op = OP.modulation_index
    fig = Figure(246, T("The fundamental rises in proportion to M, up to M = 1", "基波随 M 成正比上升，直到 M = 1"),
                 T(f"Fundamental line-to-line voltage in volts RMS against modulation index, DC link {v_dc:.0f} V", f"基波线电压有效值（伏）与调制比的关系，直流母线 {v_dc:.0f} V"),
                 T("The fundamental line-to-line RMS voltage rises in proportion to the modulation index up to M = 1, where it reaches "
                   "490 V for an 800 V DC link. Beyond M = 1 the modulator saturates. Six-step operation gives 624 V. The 10 kW point "
                   "sits at M = 0.84 and 410 V.",
                   "基波线电压有效值随调制比线性上升，到 M = 1 时为 490 V（母线 800 V）。M 超过 1 后调制器饱和。六拍运行为 624 V。"
                   "10 kW 工作点位于 M = 0.84、410 V。"))
    plot = Plot(fig, 46, 8, 380, 204, (0.0, 1.3), (0.0, 700.0))
    fig.fill_rect(plot.px(1.0), plot.y, plot.px(1.3) - plot.px(1.0), plot.h, "neutral")
    plot.grid([200, 400, 600], ["200", "400", "600"], zero=False)
    plot.xaxis()
    plot.reference(six, T(f"six-step {six:.0f}", f"六拍 {six:.0f}"))
    plot.curve([(0.0, 0.0), (1.0, gain)], "s1 thick")
    plot.marker(1.0, gain, "s1f")
    plot.label(1.0, gain, f"{gain:.0f}", "end", dx=-9, dy=-7)
    plot.marker(m_op, gain * m_op, "s1f")
    plot.label(1.15, 120, T("not", "非线"), "middle", cls="s secf")
    plot.label(1.15, 120, T("linear", "性区"), "middle", dy=size("small") * 1.2, cls="s secf")
    plot.xticks([0, 0.5, 1.0], ["0", "0.5", "M = 1"])
    fig.cursor = size("small") * 0.8
    fig.legend([("dot", "s1f", T(f"10 kW point: M = {m_op:.2f}, {gain * m_op:.0f} V", f"10 kW 工作点：M = {m_op:.2f}，{gain * m_op:.0f} V"))])
    return fig


def fig_spectrum() -> Figure:
    rows = spwm_lab.harmonic_spectrum(OP)
    fig = Figure(262, T("The harmonics sit around the switching frequency, far from the fundamental", "谐波集中在开关频率附近，远离基波"),
                 T("Harmonics in volts RMS against harmonic order (multiples of 50 Hz), 201 carrier periods per cycle", "各次谐波有效值（伏）与谐波次数（50 Hz 的倍数），每周期 201 个载波周期"),
                 T("Bar chart of the line-voltage harmonics against harmonic order for 201 carrier periods per cycle. Apart from the "
                   "fundamental of 410 V there is nothing at low orders. Groups of sidebands appear around order 201, at 199 and 203, "
                   "and around order 402, at 401 and 403. The carrier component at order 201 and its sidebands offset by multiples of "
                   "three, orders 399 and 405, exist in the pole voltage, shown grey, but cancel in the line voltage.",
                   "每周期 201 个载波周期时，线电压各次谐波的柱状图。除 410 V 的基波外，低次没有谐波。边带成组出现在 201 次附近（199、203 次）"
                   "和 402 次附近（401、403 次）。201 次的载波分量及其偏移为 3 的倍数的边带（399、405 次）只存在于桥臂电压中（灰色），在线电压中相互抵消。"))
    plot = Plot(fig, 46, 8, 380, 204, (-6.0, 430.0), (0.0, 460.0))
    plot.grid([100, 200, 300, 400], ["100", "200", "300", "400"], zero=False)
    plot.xaxis()
    width = max(units(1.2), 0.9)
    for row in rows:
        pole_rms = row["pole_peak"] / math.sqrt(2.0)
        if row["order"] > 1 and pole_rms > 3.0 and row["line_rms"] < 1.0:
            plot.bar(row["order"], pole_rms, width, "secf")
    for row in rows:
        if row["line_rms"] > 3.0:
            plot.bar(row["order"], row["line_rms"], units(3.0) if row["order"] == 1 else width, "s1f")
    plot.label(1, rows[0]["line_rms"], T(f"fundamental {rows[0]['line_rms']:.0f}", f"基波 {rows[0]['line_rms']:.0f}"), dx=8, dy=-4)
    plot.label(201, 270, sym("f", "sw", " \u00b1 2") + sym("f"), "middle")
    plot.label(390, 195, sym("2f", "sw", " \u00b1 ") + sym("f"), "middle")
    plot.xticks([1, 100, 201, 300, 402], ["1", "100", "201", "300", "402"])
    fig.cursor = size("small") * 0.8
    fig.legend([("box", "s1f", T("line voltage", "线电压")), ("box", "secf", T("pole voltage only: cancels between legs", "仅桥臂电压有：桥臂间抵消"))])
    return fig


def fig_current_ripple() -> Figure:
    solution = core.solve(OP)
    metrics = core.phase_current_metrics(solution)
    fig = Figure(240, T("The inductor turns the pulses into a nearly sinusoidal current", "电感把脉冲电压变成近似正弦的电流"),
                 T(f"Phase current in amperes over one period; 0{DEG} is the peak of the source phase voltage", f"一个周期内的相电流（安）；0{DEG} 为电源相电压的峰值"),
                 T("The phase current of the 10 kW point over one period: a 22.7 A peak sinusoid with a small switching ripple on top. "
                   "The ripple is 0.74 A RMS, 4.6 percent of the fundamental.",
                   "10 kW 工作点一个周期内的相电流：峰值 22.7 A 的正弦波叠加很小的开关纹波。纹波有效值 0.74 A，为基波的 4.6%。"))
    plot = Plot(fig, 46, 8, 346, 196, (0.0, 1.0), (-28.0, 28.0))
    plot.grid([-20, 20], ["\u221220", "+20"])
    plot.curve([(t / OP.period, i) for t, i in solution.phase_current(0)], "s1 thin")
    plot.end(solution.phase_current(0)[-1][1], sym("i", "a"))
    plot.xticks(*DEGREES)
    fig.cursor = size("small") * 0.8
    fig.note(T(f"Ripple {metrics['ripple_rms']:.2f} A RMS, {100 * metrics['ripple_rms'] / metrics['fundamental_rms']:.1f} % of the "
               f"fundamental of {metrics['fundamental_rms']:.1f} A RMS. Model result.",
               f"纹波有效值 {metrics['ripple_rms']:.2f} A，为基波（有效值 {metrics['fundamental_rms']:.1f} A）的 "
               f"{100 * metrics['ripple_rms'] / metrics['fundamental_rms']:.1f}%。模型计算结果。"))
    return fig


# ----------------------------------------------------------------------------- lesson 3

SAG = dataclasses.replace(OP, v_dc=620.0)


def fig_references() -> Figure:
    m_index = SAG.modulation_index
    peak = zero_lab.reference_peak(m_index, "thi")
    fig = Figure(250, T("A third harmonic flattens the top and keeps the fundamental", "三次谐波把波顶压平，基波不变"),
                 T(f"Reference of leg a over one period for M = {m_index:.2f}, in units of half the DC-link voltage", f"M = {m_index:.2f} 时 a 相调制波一个周期的波形，单位为半母线电压"),
                 T(f"Two modulating signals for a modulation index of {m_index:.2f}. The plain sine exceeds the carrier range of plus and "
                   f"minus one near its peaks. With one-sixth third harmonic added the signal is flattened to a peak of {peak:.2f} and stays inside.",
                   f"调制比 {m_index:.2f} 时的两条调制波。纯正弦在峰值附近超出载波范围 ±1；加入六分之一的三次谐波后波顶被压平，峰值为 {peak:.2f}，回到范围之内。"))
    plot = Plot(fig, 46, 8, 380, 196, (0.0, 1.0), (-1.3, 1.3))
    fig.fill_rect(plot.x, plot.py(1.3), plot.w, plot.py(1.0) - plot.py(1.3), "neutral")
    fig.fill_rect(plot.x, plot.py(-1.0), plot.w, plot.py(-1.3) - plot.py(-1.0), "neutral")
    plot.grid([-1.0, 1.0], ["\u22121", "+1"])
    plot.label(0.5, 1.15, T("outside the carrier range", "超出载波范围"), "middle", dy=5, cls="s secf")
    plot.curve([(x, core.zero_sequence(m_index, 2 * PI * x, "thi")) for x in CYCLE], "s4")
    plot.curve([(x, core.references(m_index, 2 * PI * x, "spwm")[0]) for x in CYCLE], "sec dash")
    plot.curve([(x, core.references(m_index, 2 * PI * x, "thi")[0]) for x in CYCLE], "s1 thick")
    plot.xticks(*DEGREES)
    fig.cursor = size("small") * 0.8
    fig.legend([("dash", "sec", T(f"sine alone, peak {m_index:.2f}", f"纯正弦，峰值 {m_index:.2f}")),
                ("line", "s1", T(f"with injection, peak {peak:.2f}", f"注入后，峰值 {peak:.2f}")),
                ("line", "s4", T("injected signal, the same in all three legs", "注入信号，三个桥臂相同"))])
    return fig


def fig_zero_sequence() -> Figure:
    fig = Figure(214, T("Both common signals repeat three times per period", "两种公共信号都是每周期重复三次"),
                 T("Signal added to all three references for M = 1, in units of half the DC-link voltage", "M = 1 时加到三相调制波上的信号，单位为半母线电压"),
                 T("The signal added to all three references over one period for a modulation index of one: a sinusoid at three times "
                   "the fundamental frequency with amplitude one sixth, and a nearly triangular wave at three times the fundamental "
                   "frequency with amplitude one quarter, which is the min-max signal of space-vector modulation.",
                   "调制比为 1 时一个周期内加到三相调制波上的信号：幅值六分之一的三倍频正弦，以及幅值四分之一的三倍频近似三角波（即空间矢量调制的 min-max 信号）。"))
    plot = Plot(fig, 46, 8, 380, 160, (0.0, 1.0), (-0.32, 0.32))
    plot.grid([-0.25, 0.25], ["\u22120.25", "+0.25"])
    xs = [x / 720.0 for x in range(721)]
    plot.curve([(x, core.zero_sequence(1.0, 2 * PI * x, "thi")) for x in xs], "s1 thick")
    plot.curve([(x, core.zero_sequence(1.0, 2 * PI * x, "svm")) for x in xs], "s2 thick")
    plot.xticks(*DEGREES)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("one-sixth third harmonic", "六分之一三次谐波")), ("line", "s2", T("min-max (space-vector)", "min-max（空间矢量）"))])
    return fig


def fig_line_unchanged() -> Figure:
    m_index = OP.modulation_index
    fig = Figure(262, T("Each leg changes, the difference between two legs does not", "每个桥臂都变了，两个桥臂之差没有变"),
                 T(f"Top: references of legs a and b with min-max injection, M = {m_index:.2f}. Bottom: their difference, which sets the line voltage",
                   f"上：加入 min-max 注入后 a、b 两相的调制波，M = {m_index:.2f}。下：两者之差，它决定线电压"),
                 T("Top: the modulating signals of legs a and b with min-max injection; both are distorted in the same way. "
                   "Bottom: their difference, which sets the line voltage, is a pure sinusoid and equals the difference of the two "
                   "plain sines.",
                   "上：加入 min-max 注入后 a、b 两相的调制波，两者以相同方式畸变。下：两者之差决定线电压，它是纯正弦，与两条纯正弦调制波之差完全相同。"))
    refs = lambda x, scheme: core.references(m_index, 2 * PI * x, scheme)
    top = Plot(fig, 46, 8, 340, 92, (0.0, 1.0), (-1.15, 1.15))
    top.grid([-1.0, 1.0], ["\u22121", "+1"])
    top.curve([(x, refs(x, "svm")[0]) for x in CYCLE], "s1 thick")
    top.curve([(x, refs(x, "svm")[1]) for x in CYCLE], "s2 thick")
    top.end(refs(1.0, "svm")[0], sym("m", "a"), dot="s1f")
    top.end(refs(1.0, "svm")[1], sym("m", "b"), dot="s2f")
    amplitude = math.sqrt(3.0) * m_index
    bottom = Plot(fig, 46, 132, 340, 92, (0.0, 1.0), (-1.9, 1.9))
    bottom.grid([-amplitude, amplitude], [num(-amplitude, 2), "+" + num(amplitude, 2)])
    bottom.curve([(x, refs(x, "svm")[0] - refs(x, "svm")[1]) for x in CYCLE], "ink thick")
    for x in CYCLE[::30]:
        fig.node(bottom.px(x), bottom.py(refs(x, "spwm")[0] - refs(x, "spwm")[1]), "white", units(3.2))
        fig.circle(bottom.px(x), bottom.py(refs(x, "spwm")[0] - refs(x, "spwm")[1]), units(3.2), "sec thin")
    bottom.xticks(*DEGREES)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "ink", sym("m", "a", " \u2212 ") + sym("m", "b", T(" with injection", "，有注入"))),
                ("dot", "secf", T("the same difference without injection", "不注入时的同一差值"))])
    return fig


def fig_hexagon_limits() -> Figure:
    v_dc = OP.v_dc
    fig = Figure(292, T("Injection lets the voltage vector reach the sides of the hexagon", "零序注入让电压矢量够到六边形的边"),
                 T(f"Reach of a rotating voltage vector in volts (peak phase voltage), DC link {v_dc:.0f} V", f"旋转电压矢量的可达范围（相电压峰值，伏），直流母线 {v_dc:.0f} V"),
                 T("The hexagon of the six active vectors with two circles. The inner circle of radius half the DC-link voltage, 400 V, "
                   "is the limit of sine-triangle PWM. The larger circle that touches the hexagon sides, radius 462 V, is the limit "
                   "with zero-sequence injection or space-vector modulation. The reference vector of the 10 kW point, 335 V, lies inside both.",
                   "六个有效矢量构成的六边形和两个圆。内圆半径为母线电压的一半（400 V），是 SPWM 的极限；与六边形各边相切的外圆半径 462 V，"
                   "是零序注入或空间矢量调制的极限。10 kW 工作点的参考矢量长 335 V，在两个圆之内。"))
    cx, cy, radius = 220.0, 146.0, 100.0
    scale, corners = hexagon(fig, cx, cy, radius)
    r_in, r_spwm = scale * v_dc / math.sqrt(3.0), scale * v_dc / 2.0
    fig.disc(cx, cy, r_in, "t2")
    fig.disc(cx, cy, r_spwm, "white")
    fig.disc(cx, cy, r_spwm, "t1")
    fig.circle(cx, cy, r_in, "s2 thick")
    fig.circle(cx, cy, r_spwm, "s1 thick")
    hexagon_labels(fig, cx, cy, radius, corners, "sec thin")
    angle, u = math.radians(20.0), abs(OP.bridge_phasor)
    tip = (cx + scale * u * math.cos(angle), cy - scale * u * math.sin(angle))
    fig.arrow(cx, cy, tip[0], tip[1], "ink thick", "inkf", units(9))
    fig.text(tip[0] + 2, tip[1] + size("small") * 1.3, f"{u:.0f} V", "s", "middle")
    fig.cursor = size("small") * 0.4
    fig.legend([("box", "t1 s1", T(f"sine-triangle PWM: {v_dc / 2:.0f} V", f"SPWM：{v_dc / 2:.0f} V")),
                ("box", "t2 s2", T(f"with injection or SVM: {v_dc / math.sqrt(3):.0f} V", f"零序注入或 SVM：{v_dc / math.sqrt(3):.0f} V"))])
    return fig


def fig_dwell_times() -> Figure:
    theta, m_index = math.radians(20.0), OP.modulation_index
    refs = core.references(m_index, theta, "svm")
    vector = zero_lab.space_vector_dwell(m_index, theta)
    fig = Figure(206, T("Carrier comparison produces the space-vector sequence", "载波比较得到的正是空间矢量序列"),
                 T(f"One carrier period at 20{DEG} with min-max injection, M = {m_index:.2f}: three references, the carrier and the resulting states",
                   f"M = {m_index:.2f}、20{DEG} 处采用 min-max 注入的一个载波周期：三条调制波、载波和得到的状态"),
                 T("Three constant references cross the triangular carrier at different instants, so the legs switch one after the "
                   "other. The resulting state sequence is 000, 100, 110, 111, 110, 100, 000: the two active vectors next to the "
                   "reference vector, with the zero time shared equally between the two zero states.",
                   "三条恒定的调制波在不同时刻与三角载波相交，三个桥臂依次动作。得到的状态序列为 000、100、110、111、110、100、000："
                   "即参考矢量相邻的两个有效矢量，零矢量时间在两个零状态之间平分。"))
    plot = Plot(fig, 46, 8, 340, 124, (0.0, 1.0), (-1.15, 1.15))
    plot.grid([-1.0, 1.0], ["\u22121", "+1"])
    plot.curve([(0.0, 1.0), (0.5, -1.0), (1.0, 1.0)], "s4")
    edges = {0.0, 1.0}
    for value, cls, name in zip(refs, PHASE, "abc"):
        plot.curve([(0.0, value), (1.0, value)], cls + " thick")
        plot.end(value, sym("m", name), dot=cls + "f")
        edges |= {(1.0 - value) / 4.0, (3.0 + value) / 4.0}
    edges = sorted(edges)
    y = 158.0
    for x0, x1 in zip(edges, edges[1:]):
        mid = 0.5 * (x0 + x1)
        state = tuple(int((1.0 - v) / 4.0 <= mid < (3.0 + v) / 4.0) for v in refs)
        fig.line(plot.px(x0), plot.y, plot.px(x0), y + 34, "grid thin")
        fig.rect(plot.px(x0) + 1, y, plot.px(x1) - plot.px(x0) - 2, 34, "neutral f" if sum(state) in (0, 3) else "accent f", 4)
        if plot.px(x1) - plot.px(x0) > lib.text_width("000", "small") + 2:
            fig.text(plot.px(mid), y + 17 + size("small") * 0.35, "".join(map(str, state)), "s num", "middle")
    fig.note(T(f"States in order: 000, 100, 110, 111, 110, 100, 000. Share of the period: 100 has {vector['d1']:.3f}, 110 has {vector['d2']:.3f}, "
               f"the two zero states together {vector['d0']:.3f}; the space-vector formulas give the same values.",
               f"状态依次为 000、100、110、111、110、100、000。占周期的比例：100 为 {vector['d1']:.3f}，110 为 {vector['d2']:.3f}，"
               f"两个零状态合计 {vector['d0']:.3f}；空间矢量公式给出同样的数值。"))
    return fig


# ----------------------------------------------------------------------------- lesson 4

def half_bridge(fig: Figure, x: float, top: float, bottom: float, active: str, current_out: bool) -> None:
    """One leg with a switch (S) and an anti-parallel diode (D) per position; the conducting device carries the accent."""
    mid = (top + bottom) / 2.0
    fig.line(x - 50, top, x + 50, top)
    fig.line(x - 50, bottom, x + 50, bottom)
    fig.text(x - 56, top + 5, "+", "secf", "end")
    fig.text(x - 56, bottom + 5, "\u2212", "secf", "end")
    for position, (y0, y1) in (("1", (top, mid)), ("2", (mid, bottom))):
        for kind, dx in (("S", -26.0), ("D", 26.0)):
            name, on = kind + position, kind + position == active
            fig.line(x + dx, y0, x + dx, y0 + 12, "s1 thick" if on else "ink")
            fig.line(x + dx, y1 - 12, x + dx, y1, "s1 thick" if on else "ink")
            fig.rect(x + dx - 19, y0 + 12, 38, y1 - y0 - 24, "accent f" if on else "neutral f", 5)
            fig.text(x + dx, (y0 + y1) / 2 + size("text") * 0.35, name, "", "middle")
    fig.line(x - 26, mid, x + 26, mid)
    fig.node(x, mid, "s1f", units(3.4))
    if current_out:
        fig.arrow(x, mid, x + 78, mid, "s1", "s1f")
    else:
        fig.arrow(x + 78, mid, x + 9, mid, "s1", "s1f")
    fig.text(x + 60, mid - 9, sym("i", "a", " > 0" if current_out else " < 0"), "s", raw=True)


def fig_commutation() -> Figure:
    fig = Figure(322, T("Switch or diode: the direction of the current decides", "开关还是二极管：由电流方向决定"),
                 T("One leg in its four cases; the conducting device is highlighted", "同一个桥臂的四种情况；导通的器件用底色标出"),
                 T("Four drawings of one leg with a switch and an anti-parallel diode in each position. With current flowing out of the "
                   "leg, the upper switch S1 conducts while the leg is high and the lower diode D2 while it is low. With current flowing "
                   "into the leg, the upper diode D1 conducts while the leg is high and the lower switch S2 while it is low.",
                   "同一个桥臂的四种情况，上下位置各有一个开关和一个反并联二极管。电流流出桥臂时：桥臂为高由上管 S1 导通，为低由下二极管 D2 导通；"
                   "电流流入桥臂时：桥臂为高由上二极管 D1 导通，为低由下管 S2 导通。"))
    cases = ((1, True, "S1"), (0, True, "D2"), (1, False, "D1"), (0, False, "S2"))
    for k, (s, out, active) in enumerate(cases):
        x, top = 92.0 + 220.0 * (k % 2), 30.0 + 162.0 * (k // 2)
        half_bridge(fig, x, top, top + 110.0, active, out)
        fig.text(x - 60, top - 10, sym("s", "a", f" = {s}: ") + active + T(" conducts", " 导通"), "s", raw=True)
    return fig


def fig_who_conducts() -> Figure:
    solution = core.solve(OP)
    position = core.position_currents(solution)
    m_index, delta, phi, peak = OP.modulation_index, OP.bridge_angle, OP.phi, OP.current_peak
    fig = Figure(240, T("The upper position carries only part of the phase current", "上桥臂只承担相电流的一部分"),
                 T("Phase current and the part carried by the upper position of leg a, averaged over each carrier period, in amperes; the diode share is shown with the sign of the phase current",
                   "相电流及其中由 a 相上桥臂承担的部分（按载波周期平均，安）；二极管部分按相电流的符号画出"),
                 T("Over one period, the phase current and the part of it that the upper position of leg a carries, averaged over each "
                   "carrier period. While the current is positive the upper switch carries it for the duty cycle; while it is negative "
                   "the upper diode does. At the 10 kW point the switch averages 5.7 A and the diode 1.5 A.",
                   "一个周期内的相电流，以及其中由 a 相上桥臂承担的部分（按载波周期平均）。电流为正时由上管按占空比承担，为负时由上二极管承担。"
                   "10 kW 工作点上，开关平均电流 5.7 A，二极管平均电流 1.5 A。"))
    plot = Plot(fig, 46, 8, 346, 196, (0.0, 1.0), (-26.0, 26.0))
    current = lambda x: peak * math.cos(2 * PI * x - phi)
    share = [(x, 0.5 * (1.0 + m_index * math.cos(2 * PI * x + delta)) * current(x)) for x in CYCLE]
    plot.area([(x, max(y, 0.0)) for x, y in share], "t1")
    plot.area([(x, min(y, 0.0)) for x, y in share], "t2")
    plot.grid([-20, 20], ["\u221220", "+20"])
    plot.curve([(x, current(x)) for x in CYCLE], "sec dash")
    plot.curve([(x, max(y, 0.0)) for x, y in share], "s1 thick")
    plot.curve([(x, min(y, 0.0)) for x, y in share], "s2 thick")
    plot.end(current(1.0), sym("i", "a"))
    plot.xticks(*DEGREES)
    fig.cursor = size("small") * 0.8
    fig.legend([("box", "t1 s1", T(f"upper switch: average {position['forward_avg']:.1f} A, RMS {position['forward_rms']:.1f} A",
                                   f"上管：平均 {position['forward_avg']:.1f} A，有效值 {position['forward_rms']:.1f} A")),
                ("box", "t2 s2", T(f"upper diode: average {position['reverse_avg']:.1f} A, RMS {position['reverse_rms']:.1f} A",
                                   f"上二极管：平均 {position['reverse_avg']:.1f} A，有效值 {position['reverse_rms']:.1f} A"))])
    return fig


def fig_currents_vs_mcos() -> Figure:
    x_op = OP.modulation_index * OP.bridge_displacement_factor
    fig = Figure(252, T("One number sets how switch and diode share the current", "一个数决定开关和二极管怎样分担电流"),
                 T("Device current divided by the peak phase current, against M cos \u03c6 at the bridge (negative: rectifier operation)",
                   "器件电流与相电流峰值之比，横轴为桥侧的 M cos \u03c6（为负：整流运行）"),
                 T("Average and RMS current of the switch and of the diode, divided by the peak phase current, against the product of "
                   "modulation index and displacement factor at the bridge. The switch carries more as the product rises towards one; "
                   "the diode carries more as it falls towards minus one, which is rectifier operation. The 10 kW point is at 0.73.",
                   "开关与二极管的平均电流和有效值（除以相电流峰值）随“调制比 × 桥侧位移因数”的变化。该乘积趋向 1 时开关承担更多；"
                   "趋向 −1（整流运行）时二极管承担更多。10 kW 工作点位于 0.73。"))
    plot = Plot(fig, 46, 8, 380, 204, (-1.0, 1.0), (0.0, 0.52))
    plot.grid([0.1, 0.2, 0.3, 0.4, 0.5], ["0.1", "0.2", "0.3", "0.4", "0.5"], zero=False)
    plot.xaxis()
    fig.line(plot.px(x_op), plot.y, plot.px(x_op), plot.y + plot.h, "sec dash")
    plot.label(x_op, 0.52, T("10 kW point", "10 kW 工作点"), "end", dx=-6, dy=size("small"), cls="s secf")
    xs = [-1.0 + k / 50.0 for k in range(101)]
    closed = lambda x: core.closed_form_currents(1.0, 1.0, x)
    for key, cls in (("forward_rms", "s1 thick"), ("forward_avg", "s1 thick dash"), ("reverse_rms", "s2 thick"), ("reverse_avg", "s2 thick dash")):
        plot.curve([(x, closed(x)[key]) for x in xs], cls)
        plot.marker(x_op, closed(x_op)[key], cls.split()[0] + "f")
    plot.xticks([-1, -0.5, 0, 0.5, 1], ["\u22121", "\u22120.5", "0", "0.5", "1"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("switch RMS", "开关有效值")), ("dash", "s1", T("switch average", "开关平均值")),
                ("line", "s2", T("diode RMS", "二极管有效值")), ("dash", "s2", T("diode average", "二极管平均值"))])
    return fig


def fig_dc_link_current() -> Figure:
    solution = core.solve(OP)
    link = core.dc_link(solution)
    t0, t1 = 0.0, 4.0 * OP.t_sw
    window = [(t, y) for t, y in core.dc_link_trace(solution) if t0 <= t <= t1]
    fig = Figure(240, T("The DC link sees pulses, and the capacitor supplies everything but their average", "直流母线看到的是脉冲，除平均值外都由电容提供"),
                 T("Current drawn from the DC link in amperes over four carrier periods", "四个载波周期内从直流母线取出的电流（安）"),
                 T("The bridge input current jumps between zero, one phase current and the sum of two phase currents as the legs "
                   "switch. Its average is 12.5 A, which the source supplies; the rest, 9.3 A RMS, alternates at the switching "
                   "frequency and flows through the DC-link capacitor.",
                   "随着桥臂动作，逆变桥输入电流在零、某一相电流、两相电流之和之间跳变。其平均值 12.5 A 由电源提供；其余部分有效值 9.3 A，"
                   "以开关频率交变，流过直流母线电容。"))
    plot = Plot(fig, 46, 8, 346, 196, (t0, t1), (-2.0, 28.0))
    plot.area(window, "t1", base=link["avg"])
    plot.grid([0, 10, 20], ["0", "10", "20"])
    plot.curve(window, "s1")
    plot.reference(link["avg"])
    plot.end(window[-1][1], sym("i", "dc"))
    plot.xticks([k * OP.t_sw for k in range(5)], ["0"] + [sym(f"{k}T" if k > 1 else "T", "sw") for k in range(1, 5)])
    fig.cursor = size("small") * 0.8
    fig.legend([("dash", "sec", T(f"average {link['avg']:.1f} A, supplied by the source", f"平均值 {link['avg']:.1f} A，由电源提供")),
                ("box", "t1 s1", T(f"the rest, {link['capacitor_rms']:.1f} A RMS over a full cycle, through the capacitor",
                                   f"其余部分，全周期有效值 {link['capacitor_rms']:.1f} A，流过电容"))])
    return fig


def fig_capacitor_rms() -> Figure:
    m_op, cos_op = OP.modulation_index, OP.bridge_displacement_factor
    ratio = lambda m, c: core.closed_form_currents(1.0, m, c)["capacitor_rms"] / core.closed_form_currents(1.0, m, c)["phase_rms"]
    fig = Figure(246, T("The capacitor current stays below about 0.65 of the phase current", "电容电流不超过相电流的约 0.65 倍"),
                 T("Capacitor RMS current divided by phase RMS current, against modulation index, for three displacement factors at the bridge (closed form, continuous modulation)",
                   "电容电流有效值与相电流有效值之比随调制比的变化，桥侧位移因数取三个值（闭式解，连续调制）"),
                 T("The capacitor RMS current divided by the phase RMS current, against modulation index, for displacement factors of "
                   "1, 0.88 and 0 at the bridge. The curves peak near a modulation index of 0.6 and never exceed about 0.65. "
                   "The 10 kW point lies at 0.58.",
                   "电容电流有效值与相电流有效值之比随调制比的变化，桥侧位移因数分别为 1、0.88 和 0。曲线在调制比约 0.6 处最大，始终不超过约 0.65。"
                   "10 kW 工作点为 0.58。"))
    plot = Plot(fig, 46, 8, 372, 204, (0.0, 1.15), (0.0, 0.75))
    plot.grid([0.2, 0.4, 0.6], ["0.2", "0.4", "0.6"], zero=False)
    plot.xaxis()
    ms = [k * 1.15 / 100.0 for k in range(101)]
    for cos_value, cls in ((1.0, "s1"), (cos_op, "s2"), (0.0, "s3")):
        plot.curve([(m, ratio(m, cos_value)) for m in ms], cls + " thick")
    plot.marker(m_op, ratio(m_op, cos_op), "s2f")
    plot.label(0.72, 0.1, T(f"10 kW point: {ratio(m_op, cos_op):.2f}", f"10 kW 工作点：{ratio(m_op, cos_op):.2f}"), "middle")
    fig.line(plot.px(m_op), plot.py(ratio(m_op, cos_op)) + units(7), plot.px(0.74), plot.py(0.1) - size("small") * 1.1, "sec thin")
    plot.xticks([0, 0.5, 1.0], ["0", "0.5", "M = 1"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", cls, sym("cos \u03c6", "", f" = {value:.2f}".replace(".00", "")))
                for value, cls in ((1.0, "s1"), (cos_op, "s2"), (0.0, "s3"))])
    return fig


# ----------------------------------------------------------------------------- lesson 5

R_PHASE = 0.02


def fig_abc_to_dq() -> Figure:
    state = dq_lab.steady_state(OP, R_PHASE)
    peak, phi = OP.current_peak, OP.phi
    fig = Figure(262, T("Three alternating currents become two constants", "三个交流电流变成两个恒定量"),
                 T("The currents of the 10 kW point in amperes over one period. Top: in the three phases. Bottom: in the dq frame",
                   "10 kW 工作点一个周期内的电流（安）。上：三相坐标。下：dq 坐标"),
                 T("Top: the three phase currents of the 10 kW point, sinusoids of 22.7 A peak, 120 degrees apart. Bottom: the same "
                   "currents in the dq frame aligned with the source voltage are two constants, i d of 20.4 A and i q of minus 9.9 A.",
                   "上：10 kW 工作点的三相电流，峰值 22.7 A、互差 120 度的正弦波。下：在与电源电压对齐的 dq 坐标系中，同样的电流是两个恒定量："
                   "i d 为 20.4 A，i q 为 −9.9 A。"))
    top = Plot(fig, 46, 8, 300, 96, (0.0, 1.0), (-27.0, 27.0))
    top.grid([-20, 20], ["\u221220", "+20"])
    for lag, cls, name in zip(core.PHASE_LAGS, PHASE, "abc"):
        top.curve([(x, peak * math.cos(2 * PI * x - lag - phi)) for x in CYCLE], cls + " thick")
        top.end(peak * math.cos(-lag - phi), sym("i", name), dot=cls + "f")
    bottom = Plot(fig, 46, 136, 300, 96, (0.0, 1.0), (-27.0, 27.0))
    bottom.grid([-20, 20], ["\u221220", "+20"])
    bottom.curve([(0.0, state["i_d"]), (1.0, state["i_d"])], "ink thick")
    bottom.curve([(0.0, state["i_q"]), (1.0, state["i_q"])], "s4 thick")
    bottom.end(state["i_d"], sym("i", "d", f" = {state['i_d']:.1f}"), dot="inkf")
    bottom.end(state["i_q"], sym("i", "q", f" = {num(state['i_q'])}"), dot="s4f")
    bottom.xticks(*DEGREES)
    return fig


def fig_vector_diagram() -> Figure:
    state = dq_lab.steady_state(OP, R_PHASE)
    fig = Figure(292, T("The d axis lies on the voltage vector; the current is projected on d and q", "d 轴落在电压矢量上；电流向 d、q 两轴投影"),
                 T(f"Voltage and current vectors of the 10 kW point (not to the same scale); the current lags by {math.degrees(OP.phi):.1f}{DEG}, so its q component is negative",
                   f"10 kW 工作点的电压矢量与电流矢量（比例不同）；电流滞后 {math.degrees(OP.phi):.1f}{DEG}，所以 q 轴分量为负"),
                 T("A fixed alpha-beta frame and a dq frame rotated by the angle theta. The source voltage vector lies on the d axis. "
                   "The current vector lags it by 25.8 degrees; its projection on d is i d, 20.4 A, and its projection on q is "
                   "i q, minus 9.9 A.",
                   "固定的 αβ 坐标系和转过角度 θ 的 dq 坐标系。电源电压矢量落在 d 轴上；电流矢量滞后 25.8 度，在 d 轴上的投影为 i d = 20.4 A，"
                   "在 q 轴上的投影为 i q = −9.9 A。"))
    cx, cy, theta = 130.0, 262.0, math.radians(56.0)
    fig.arrow(cx - 30, cy, cx + 250, cy, "sec thin", "secf")
    fig.arrow(cx, cy + 22, cx, cy - 236, "sec thin", "secf")
    fig.text(cx + 256, cy + 5, "\u03b1", "s secf")
    fig.text(cx + 8, cy - 232, "\u03b2", "s secf")
    ud, uq = (math.cos(theta), -math.sin(theta)), (-math.sin(theta), -math.cos(theta))
    fig.arrow(cx, cy, cx + 262 * ud[0], cy + 262 * ud[1], "sec thin", "secf")
    fig.arrow(cx, cy, cx + 120 * uq[0], cy + 120 * uq[1], "sec thin", "secf")
    fig.text(cx + 262 * ud[0] + 8, cy + 262 * ud[1] + 6, "d")
    fig.text(cx + 120 * uq[0] - 6, cy + 120 * uq[1] - 4, "q", "", "end")
    v_len, i_scale = 226.0, 8.4
    fig.arrow(cx, cy, cx + v_len * ud[0], cy + v_len * ud[1], "s1 thick", "s1f", units(9))
    fig.text(cx + v_len * ud[0] - 12, cy + v_len * ud[1] + 4, sym("v", "", f" = {state['v_d']:.0f} V"), "s", "end", raw=True)
    tip = (cx + i_scale * (state["i_d"] * ud[0] + state["i_q"] * uq[0]), cy + i_scale * (state["i_d"] * ud[1] + state["i_q"] * uq[1]))
    foot = (cx + i_scale * state["i_d"] * ud[0], cy + i_scale * state["i_d"] * ud[1])
    fig.line(tip[0], tip[1], foot[0], foot[1], "sec dash")
    fig.arrow(cx, cy, tip[0], tip[1], "s2 thick", "s2f", units(9))
    fig.dot(foot[0], foot[1], "s2f")
    fig.text(tip[0] + 9, tip[1] + 5, sym("i", "", f" = {OP.current_peak:.1f} A"), "s", raw=True)
    fig.text(foot[0] - 12, foot[1] + 4, sym("i", "d", f" = {state['i_d']:.1f} A"), "s", "end", raw=True)
    fig.text((tip[0] + foot[0]) / 2 + 12, (tip[1] + foot[1]) / 2 - 4, sym("i", "q", f" = {num(state['i_q'])} A"), "s", raw=True)
    radius = 44.0
    arc_end = (cx + radius * math.cos(theta), cy - radius * math.sin(theta))
    fig.add(f'<path d="M {cx + radius:.2f} {cy:.2f} A {radius:.0f} {radius:.0f} 0 0 0 {arc_end[0]:.2f} {arc_end[1]:.2f}" class="sec thin"/>')
    fig.text(cx + radius + 8, cy - 8, "\u03b8 = \u03c9t", "s secf")
    return fig


def fig_loop_block_diagram() -> Figure:
    fig = Figure(170, T("One axis of the current loop: the delay is what limits it", "电流环的一个轴：限制它的是延迟"),
                 T("d axis. The feed-forward removes the source voltage and the coupling, so the PI only handles the error; the q axis is alike, with the term +\u03c9L\u00b7id",
                   "d 轴。前馈抵消电源电压和耦合项，PI 只需处理误差；q 轴相同，耦合项为 +\u03c9L\u00b7id"),
                 T("Block diagram. The current reference minus the measured current feeds a PI controller. The source voltage and the "
                   "cross-coupling term are added to its output. The sum passes the delay of sampling and PWM, about one and a half "
                   "switching periods, and drives the plant one over R plus s L, whose output is the current that is fed back.",
                   "方框图。电流给定减去实测电流后送入 PI 控制器；其输出加上电源电压前馈和交叉耦合补偿；总和经过采样与 PWM 的延迟"
                   "（约 1.5 个开关周期），驱动被控对象 1/(R + sL)，其输出电流被反馈回来。"))
    y = 84.0

    def box(x: float, w: float, top_line: str, bottom_line: str, cls: str = "neutral f") -> None:
        fig.rect(x, y - 27, w, 54, cls, 7)
        fig.text(x + w / 2, y - 2, top_line, "", "middle", raw=True)
        fig.text(x + w / 2, y + size("small") * 1.25, bottom_line, "s secf", "middle", raw=True)

    fig.text(2, y - 10, sym("i", "d", "*"), "", raw=True)
    fig.arrow(2, y, 32, y, "sec", "secf")
    fig.circle(41, y, 9, "sec")
    fig.text(27, y - 6, "+", "s secf", "middle")
    fig.text(53, y + 24, "\u2212", "s secf", "middle")
    fig.arrow(50, y, 64, y, "sec", "secf")
    box(64, 58, "PI", sym("K", "p", ", ") + sym("K", "i"))
    fig.arrow(122, y, 138, y, "sec", "secf")
    fig.circle(147, y, 9, "sec")
    fig.text(147, y + size("small") * 0.35, "+", "s secf", "middle")
    fig.arrow(147, y - 48, 147, y - 9, "sec", "secf")
    fig.text(147, y - 54, sym("v", "d", " \u2212 \u03c9L") + sym("i", "q"), "s", "middle", raw=True)
    fig.arrow(156, y, 170, y, "sec", "secf")
    box(170, 96, T("delay", "延迟"), sym("\u2248 1.5 T", "sw"), "accent f")
    fig.arrow(266, y, 282, y, "sec", "secf")
    box(282, 102, "1/(R + sL)", T("plant", "被控对象"))
    fig.arrow(384, y, 424, y, "sec", "secf")
    fig.text(426, y - 10, sym("i", "d"), "", "end", raw=True)
    fig.node(402, y, "secf")
    fig.line(402, y, 402, y + 62, "sec")
    fig.line(402, y + 62, 41, y + 62, "sec")
    fig.arrow(41, y + 62, 41, y + 9, "sec", "secf")
    fig.text(220, y + 62 + size("small") * 1.3, T("sampled once per switching period", "每个开关周期采样一次"), "s secf", "middle")
    fig.cursor = size("small") * 1.2
    return fig


def fig_step_response() -> Figure:
    w_c = 2.0 * PI * OP.f_sw / 20.0
    kp, ki = w_c * OP.l_phase, w_c * R_PHASE
    step = dq_lab.simulate_step(OP, R_PHASE, kp, ki, 0.1, periods=30)
    coupled = dq_lab.simulate_step(OP, R_PHASE, kp, ki, 0.1, decoupling=False, periods=30)
    target = dq_lab.steady_state(OP, R_PHASE)
    fig = Figure(278, T("A 10 % step settles in under a millisecond with almost no overshoot", "10% 阶跃在 1 ms 内稳定，几乎没有超调"),
                 T("Simulated step of the d-axis reference, crossover at a twentieth of the switching frequency. Top: d-axis current in amperes. Bottom: change of the q-axis current",
                   "d 轴给定阶跃的仿真，穿越频率为开关频率的二十分之一。上：d 轴电流（安）。下：q 轴电流的变化量"),
                 T("Simulated response to a 10 percent step of the d-axis current reference, from 18.4 A to 20.4 A, with a crossover "
                   "at one twentieth of the switching frequency. The current starts to move after one sampling period, reaches the "
                   "reference in about 0.5 ms and overshoots by 2 percent. The q-axis current is disturbed by less than 0.1 A with "
                   "decoupling and by 0.2 A without it.",
                   "d 轴电流给定阶跃 10%（18.4 A → 20.4 A）的仿真响应，穿越频率为开关频率的二十分之一。电流在一个采样周期后开始变化，"
                   "约 0.5 ms 到达给定，超调 2%。有解耦时 q 轴电流扰动小于 0.1 A，无解耦时为 0.2 A。"))
    t_end = 30 * OP.t_sw
    top = Plot(fig, 46, 8, 340, 126, (0.0, t_end), (18.0, 20.8))
    top.grid([18.5, 19.5, 20.5], ["18.5", "19.5", "20.5"], zero=False)
    top.reference(step["i_d_final"], T("reference", "给定"))
    top.curve([(t, d) for t, d, *_ in step["trace"]], "s1 thick")
    top.end(step["trace"][-1][1], sym("i", "d"), dot="s1f")
    bottom = Plot(fig, 46, 164, 340, 80, (0.0, t_end), (-0.27, 0.1))
    bottom.grid([-0.2, 0.0], ["\u22120.2", "0"], zero=False)
    bottom.curve([(t, q_ - target["i_q"]) for t, _, q_, *_ in coupled["trace"]], "sec dash")
    bottom.curve([(t, q_ - target["i_q"]) for t, _, q_, *_ in step["trace"]], "s4 thick")
    bottom.end(0.0, sym("\u0394i", "q"))
    bottom.xticks([0.0, 0.001, 0.002, 0.003], ["0", "1 ms", "2 ms", "3 ms"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s4", T("with decoupling", "有解耦")),
                ("dash", "sec", T("without decoupling: decays with L/R = 125 ms", "无解耦：按 L/R = 125 ms 衰减"))])
    return fig


def fig_phase_margin() -> Figure:
    ts = OP.t_sw
    fig = Figure(252, T("Every step up in crossover frequency costs phase margin", "穿越频率每提高一步，相位裕度就少一截"),
                 T("Phase margin of the sampled current loop in degrees against crossover frequency divided by switching frequency",
                   "采样电流环的相位裕度（度）与“穿越频率 / 开关频率”的关系"),
                 T("The phase margin of the sampled current loop falls almost linearly as the crossover frequency is raised: about 63 "
                   "degrees at one twentieth of the switching frequency, 35 degrees at one tenth, and zero near one sixth, where the "
                   "loop becomes unstable. The dashed line is the estimate 90 degrees minus the delay of one and a half switching periods.",
                   "采样电流环的相位裕度随穿越频率升高几乎线性下降：开关频率的二十分之一处约 63 度，十分之一处 35 度，约六分之一处降到零，环路失稳。"
                   "虚线为估算式：90 度减去 1.5 个开关周期延迟带来的相位滞后。"))
    plot = Plot(fig, 46, 8, 380, 204, (0.0, 0.2), (-20.0, 95.0))
    fig.fill_rect(plot.x, plot.py(0.0), plot.w, plot.py(-20.0) - plot.py(0.0), "neutral")
    plot.grid([0, 30, 60, 90], ["0", "30", "60", "90"])
    ratios = [0.01 + 0.005 * k for k in range(37)]
    margin = lambda r: dq_lab.margins(2.0 * PI * r * OP.f_sw * OP.l_phase, 2.0 * PI * r * OP.f_sw * R_PHASE, OP.l_phase, R_PHASE, ts)["phase_margin_deg"]
    plot.curve([(r, 90.0 - 360.0 * r * 1.5) for r in ratios], "sec dash")
    plot.curve([(r, margin(r)) for r in ratios], "s1 thick")
    for ratio in (0.05, 0.1):
        plot.marker(ratio, margin(ratio), "s1f")
        plot.label(ratio, margin(ratio), f"{margin(ratio):.0f}{DEG}", dx=9, dy=-7)
    plot.label(0.1, -10.0, T("unstable", "不稳定"), "middle", dy=5, cls="s secf")
    plot.xticks([0.0, 0.05, 0.1, 0.15, 0.2], ["0", "1/20", "1/10", "3/20", "1/5"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("sampled loop", "采样环路")),
                ("dash", "sec", T("estimate: 90\u00b0 minus the lag of a 1.5-period delay", "估算：90\u00b0 减去 1.5 个周期延迟的相位滞后"))])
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
    "l3-hexagon-limits": fig_hexagon_limits,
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
    """Every figure in both languages and both editions: relative path -> SVG text."""
    global LANG
    outputs = {}
    for language, suffix in (("en", ""), ("zh-CN", ".zh-CN")):
        LANG = language
        for edition, tail in (("wide", ""), ("narrow", ".narrow")):
            lib.set_edition(edition)
            for name, function in FIGURES.items():
                outputs[f"{OUT}/{name}{suffix}{tail}.svg"] = function().render()
    LANG = "en"
    lib.set_edition("wide")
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
