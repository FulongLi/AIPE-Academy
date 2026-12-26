"""Draw the figures of the module "Three-phase inverter and modulation".

Every figure is drawn here, from the same lab code the lessons use, as an original vector image
(SVG) in an English and a Chinese edition:

    assets/power-electronics/three-phase-inverter/<name>.svg             wide, for a desktop page
    assets/power-electronics/three-phase-inverter/<name>.narrow.svg      narrow, for a phone
    assets/power-electronics/three-phase-inverter/<name>.zh-CN.svg and <name>.zh-CN.narrow.svg

One figure of each lesson can be stepped through on the website (INTERACTIVE, at the end): its function takes the
value of one parameter and draws one frame, and the script writes a frame for every step and one manifest,
<name>.fNN.svg in the same four editions and <name>.interactive.json (scripts/interactive_figures.py). What a frame
shows of its step is a row of the sweep that the lesson's lab prints.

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
import functools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import inverter_core as core  # noqa: E402
import inverter_currents as currents_lab  # noqa: E402
import inverter_dq_current_loop as dq_lab  # noqa: E402
import inverter_spwm as spwm_lab  # noqa: E402
import inverter_switching_states as states_lab  # noqa: E402
import inverter_zero_sequence as zero_lab  # noqa: E402
import figure_style as lib  # noqa: E402
import interactive_figures as interactive  # noqa: E402
from figure_style import Figure, Plot, size, sym, units  # noqa: E402
from block_kit import MINUS, BlockDiagram  # noqa: E402
from schematic_kit import Schematic  # noqa: E402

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


# ----------------------------------------------------------------------------- frames of the interactive figures

def frame(fig: Figure) -> Figure:
    """Close the drawing area of a frame of an interactive figure where the drawing ends. That is the same place in
    every frame of a figure, because only what depends on the parameter moves and it stays inside the axes; the
    script's own check of the manifest refuses frames whose canvases differ."""
    fig.height = fig.bottom + units(6)
    return fig


def rows_below(fig: Figure, rows: list[list]) -> None:
    """Legend entries in rows that the script fixes, so that a number with one digit more moves nothing."""
    for k, row in enumerate(rows):
        if k:
            fig.cursor -= size("small") * 0.4
        fig.legend(row)


def trim(value: float, digits: int = 1) -> str:
    """A number without the zeros it does not need: 45, 25.8."""
    text = f"{value:.{digits}f}"
    return (text.rstrip("0").rstrip(".") if "." in text else text).replace("-", "\u2212")


# ----------------------------------------------------------------------------- schematic parts

# ----------------------------------------------------------------------------- lesson 1

BRIDGE_GRID = {"wide": 13.0, "narrow": 12.5}  # the eight frames share one scale and one place in each edition
BRIDGE_X = {"wide": -1.0, "narrow": 7.5}
BRIDGE_TOP = 8.0


@functools.lru_cache(maxsize=None)
def states() -> dict:
    return states_lab.analyse(OP.v_dc)


def state_row(state: tuple[int, int, int]) -> dict:
    return {tuple(row["state"][leg] for leg in "abc"): row for row in states()["states"]}[state]


def state_connection(state: tuple[int, int, int]) -> tuple[str, str]:
    """Which legs a state connects to which rail, as a title says it and as a sentence says it."""
    high, low = [leg for leg, s in zip("abc", state) if s], [leg for leg, s in zip("abc", state) if not s]
    if not high or not low:
        rail = T("negative", "负") if not high else T("positive", "正")
        return (T(f"all three legs to the {rail} rail, no voltage at the load", f"三个桥臂都接{rail}母线，负载上没有电压"),
                T(f"All three legs are connected to the {rail} rail, so the load sees no voltage.", f"三个桥臂都接{rail}母线，负载上没有电压。"))
    if len(high) == 1:
        return (T(f"leg {high[0]} to the positive rail, {low[0]} and {low[1]} to the negative", f"{high[0]} 相接正母线，{low[0]}、{low[1]} 相接负母线"),
                T(f"Leg {high[0]} is connected to the positive rail, legs {low[0]} and {low[1]} to the negative rail.",
                  f"{high[0]} 相接正母线，{low[0]}、{low[1]} 相接负母线。"))
    return (T(f"legs {high[0]} and {high[1]} to the positive rail, {low[0]} to the negative", f"{high[0]}、{high[1]} 相接正母线，{low[0]} 相接负母线"),
            T(f"Legs {high[0]} and {high[1]} are connected to the positive rail, leg {low[0]} to the negative rail.",
              f"{high[0]}、{high[1]} 相接正母线，{low[0]} 相接负母线。"))


def state_voltages(state: tuple[int, int, int]) -> dict[str, str]:
    """The voltages of a state as the figure and its read-outs print them, from the state table of the lab."""
    row = state_row(state)
    out = {name: f"{signed(q['value'])} V" for name, q in row["line_voltages"].items()}
    out.update({leg + "n": f"{signed(q['value'])} V" for leg, q in row["phase_voltages_vs_n"].items()})
    out["nO"] = f"{signed(row['common_mode_voltage_nO']['value'])} V"
    return out


def fig_bridge_state(state: tuple[int, int, int] = (1, 0, 0)) -> Figure:
    """The bridge in one of its eight switching states; one frame of the interactive figure."""
    volts, triple = state_voltages(state), f"({state[0]}, {state[1]}, {state[2]})"
    short, sentence = state_connection(state)
    grid, small = BRIDGE_GRID[lib.EDITION], size("small")
    fig = Figure(0.0, T(f"State {triple}: {short}", f"状态 {triple}：{short}"),
                 T(f"Two-level bridge, DC link {OP.v_dc:.0f} V, star-connected load without neutral", f"两电平逆变桥，直流母线 {OP.v_dc:.0f} V，星形联结负载，不接中性线"),
                 T(f"Three half-bridge legs between the DC rails feed a star-connected load. {sentence} With an {OP.v_dc:.0f} V DC link "
                   f"the line voltages a to b, b to c and c to a are {volts['ab']}, {volts['bc']} and {volts['ca']}; the phase voltages of a, b and c "
                   f"are {volts['an']}, {volts['bn']} and {volts['cn']}; the star point of the load is at {volts['nO']} against the midpoint O.",
                   f"三个半桥桥臂接在直流母线之间，向星形联结的负载供电。{sentence}直流母线 {OP.v_dc:.0f} V 时，线电压 ab、bc、ca 分别为 "
                   f"{volts['ab']}、{volts['bc']}、{volts['ca']}；a、b、c 三相相电压分别为 {volts['an']}、{volts['bn']}、{volts['cn']}；"
                   f"负载中性点相对中点 O 为 {volts['nO']}。"), fixed=True)
    # The conventional drawing: three equal legs at one pitch; each output is tapped one row lower than the leg before,
    # leaves horizontally to the right across the legs it passes (a crossing without a dot), and ends in its load.
    sch = Schematic(fig, x=BRIDGE_X[lib.EDITION], y=BRIDGE_TOP, g=grid)
    upper_source = sch.part("source_dc", (2, 4))
    lower_source = sch.part("source_dc", (2, 12))
    sch.wire(upper_source.pin("p"), (2, 0), (22, 0))
    sch.wire(upper_source.pin("n"), lower_source.pin("p"))
    sch.wire(lower_source.pin("n"), (2, 16), (22, 16))
    sch.label((2, 8), "O", "left", "")
    uppers, loads = [], []
    for k, cls in enumerate(PHASE):
        x, tap = 10 + 6 * k, 6 + 2 * k
        on = bool(state[k])
        upper = sch.part("switch_closed" if on else "switch_open", (x, 2), cls=cls + (" thick" if on else ""), label=("S1", "S3", "S5")[k], label_cls="s secf")
        lower = sch.part("switch_open" if on else "switch_closed", (x, 14), cls=cls + ("" if on else " thick"), label=("S4", "S6", "S2")[k], label_cls="s secf")
        load = sch.part("resistor", (30, tap), "left", cls=cls)
        sch.wire(upper.pin("b"), lower.pin("a"), cls=cls)
        sch.wire((x, tap), load.pin("a"), cls=cls)
        sch.label((x, tap), "abc"[k], "left", "")
        uppers.append(upper)
        loads.append(load)
    sch.pitch(uppers)
    sch.pitch(loads, "y")
    sch.wire(loads[0].pin("b"), loads[2].pin("b"))
    sch.label(loads[1].pin("b"), "n", "right", "")
    sch.label((30, 5.5), T("load", "负载"), "above", "s secf")
    sch.draw()
    # The voltages of the state in three rows at fixed places: between two legs, across each load phase, and of the
    # star point. A dot wears the colour of its phase.
    pitch, line, top = (104.0 if lib.EDITION == "wide" else 144.0), small * 1.55, sch.cy(16) + small * 1.1
    table = ((("inkf", "ab"), ("inkf", "bc"), ("inkf", "ca")), (("s1f", "an"), ("s2f", "bn"), ("s3f", "cn")), (("secf", "nO"),))
    for r, entries in enumerate(table):
        base = top + (r + 1) * line
        for c, (dot, name) in enumerate(entries):
            x = 6.0 + c * pitch
            fig.disc(x + units(4), base - small * 0.32, units(4), dot)
            tail = T(": star point against midpoint O", "：中性点相对中点 O") if name == "nO" else ""
            fig.text(x + units(14), base, sym("v", name, f" = {volts[name]}{tail}"), "s", raw=True)
    return frame(fig)


def bridge_state_step(state: tuple[int, int, int]) -> dict:
    volts, name = state_voltages(state), state_row(state)["name"]
    triple = f"({state[0]}, {state[1]}, {state[2]})"
    return {
        "value": both(lambda: f"{name} {triple}"),
        "alt": both(lambda: T(f"State {name} {triple}. {state_connection(state)[1]} Line voltage a to b {volts['ab']}, phase voltage of a "
                              f"{volts['an']}, star point against the midpoint {volts['nO']}.",
                              f"状态 {name} {triple}。{state_connection(state)[1]}线电压 ab 为 {volts['ab']}，a 相相电压 {volts['an']}，"
                              f"中性点相对中点为 {volts['nO']}。")),
        "readouts": [
            {"label": both(lambda: T("Line voltage a to b", "线电压 ab")), "value": both(lambda: volts["ab"])},
            {"label": both(lambda: T("Phase voltage of a", "a 相相电压")), "value": both(lambda: volts["an"])},
            {"label": both(lambda: T("Star point against midpoint O", "中性点相对中点 O")), "value": both(lambda: volts["nO"])},
        ],
    }


def fig_pole_voltage() -> Figure:
    fig = Figure(206, T("One leg has two states, so its output has two levels", "一个桥臂只有两种状态，输出也就只有两个电平"),
                 T("Pole voltage: leg output against the DC-link midpoint O", "桥臂电压：桥臂输出相对直流母线中点 O 的电压"),
                 T("One half-bridge leg drawn twice. With the upper switch closed the output sits at plus half the DC-link voltage "
                   "against the midpoint O; with the lower switch closed it sits at minus half.",
                   "同一个半桥桥臂画了两次：上管导通时，输出相对中点 O 为正的一半母线电压；下管导通时为负的一半。"))
    for x0, s in ((34.0, 1), (254.0, 0)):
        sch = Schematic(fig, x=x0, y=10.0, g=11.0)  # two drawings side by side: scale and place are given
        upper_source = sch.part("source_dc", (2, 3))
        lower_source = sch.part("source_dc", (2, 9))
        upper, lower, _ = sch.leg(9, 0, "switch_closed" if s else "switch_open", "switch_open" if s else "switch_closed", gap=4,
                                  cls=("s1 thick", "s1") if s else ("s1", "s1 thick"))
        sch.wire(upper_source.pin("p"), (2, 0), upper.pin("a"))
        sch.wire(upper_source.pin("n"), lower_source.pin("p"))
        sch.wire(lower_source.pin("n"), (2, 12), lower.pin("b"))
        sch.wire(sch.node((9, 6), "s1"), sch.terminal((12, 6), "a", cls="s1"), cls="s1")
        sch.label((2, 6), "O", "left", "")
        sch.draw()
        below = sch.cy(12) + size("text") * 1.7
        fig.text(sch.cx(6), below, sym("s", "a", f" = {s}"), "", "middle", raw=True)
        fig.text(sch.cx(6), below + size("text") * 1.4, sym("v", "aO", " = ") + ("+" if s else "\u2212") + sym("V", "dc", "/2"), "", "middle", raw=True)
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
    sch = Schematic(fig, y=34.0)
    loads = []
    for k, (cls, name) in enumerate(zip(PHASE, "abc")):
        y = 2 + 4 * k
        load = sch.part("resistor", (17, y), "left", cls=cls)
        sch.wire(sch.terminal((9, y), name, "left", cls=cls), load.pin("a"), cls=cls)
        sch.wire(load.pin("b"), (23, y), cls=cls)
        loads.append(load)
    sch.pitch(loads, "y")
    sch.wire((23, 2), (23, 10))
    sch.label((23, 6), "n", "right", "")
    sch.terminal((1, 6), "O", "left")
    sch.measure((1, 6), (9, 2), sym("v", "aO"), "left")
    sch.measure((12, 6), (12, 2), sym("v", "ab"), "right")
    sch.measure((23, 2), (9, 2), sym("v", "an"), "above", offset=(0, -2))
    sch.measure((1, 6), (23, 6), sym("v", "nO", T(" (common mode)", "（共模）")), "below", offset=(0, 6))
    sch.draw()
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
    """The two-level signal of the on-windows of one period. A window of no width is no pulse, and a window that
    begins or ends with the period has no edge there."""
    windows = [(on, off) for on, off in windows if off - on > 1e-9]
    points = [(0.0, high if windows and windows[0][0] < 1e-9 else low)]
    for on, off in windows:
        if on > 1e-9:
            points.append((on, high))
        if off < 1.0 - 1e-9:
            points.append((off, low))
    return points + [(1.0, points[-1][1])]


@functools.lru_cache(maxsize=None)
def modulation_rows() -> tuple:
    return tuple(spwm_lab.modulation_sweep(OP))


def modulation_row(m_index: float) -> dict:
    return {row["modulation_index"]["value"]: row for row in modulation_rows()}[m_index]


def modulation_texts(m_index: float) -> dict[str, str]:
    """What the lab prints for a modulation index, as the figure and its read-outs show it."""
    row = modulation_row(m_index)
    low, high = 100 * row["duty_cycle_smallest"]["value"], 100 * row["duty_cycle_largest"]["value"]
    return {"m": f"{m_index:.2f}", "pole": f"{row['pole_voltage_fundamental_peak']['value']:.0f} V",
            "line": f"{row['line_voltage_fundamental_rms']['value']:.0f} V",
            "duty": T(f"{low:.0f} % to {high:.0f} %", f"{low:.0f}% 至 {high:.0f}%")}


def fig_carrier_reference(m_index: float = OP.modulation_index) -> Figure:
    """Reference, carrier and pole voltage for one modulation index; one frame of the interactive figure."""
    pulses, texts = 9, modulation_texts(m_index)
    windows = core.gate_windows(m_index, 0.0, pulses, 0)
    fig = Figure(252, T("The pole voltage follows the reference on average", "桥臂电压的平均值跟随调制波"),
                 T(f"Top: reference and carrier. Bottom: pole voltage in volts. M = {texts['m']}; 9 carrier periods per cycle here, 201 in the example",
                   f"上：调制波与载波。下：桥臂电压（伏）。M = {texts['m']}；图中每周期 9 个载波周期，算例为 201 个"),
                 T(f"Top: a sinusoidal reference of amplitude {texts['m']} and a triangular carrier with nine periods per fundamental period. "
                   f"Bottom: the pole voltage of leg a, plus {OP.v_dc / 2:.0f} V while the reference is above the carrier and minus {OP.v_dc / 2:.0f} V "
                   f"otherwise. Its local average follows the reference, shown dashed, with a peak of {texts['pole']}.",
                   f"上：幅值 {texts['m']} 的正弦调制波与每个基波周期九个周期的三角载波。下：a 相桥臂电压，调制波高于载波时为 +{OP.v_dc / 2:.0f} V，"
                   f"否则为 −{OP.v_dc / 2:.0f} V；其局部平均值跟随调制波（虚线），峰值 {texts['pole']}。"), fixed=True)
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
    frame(fig)
    fig.cursor = size("small") * 0.8
    average = ("dash", "sec", T(f"local average of the pole voltage, peak {texts['pole']}", f"桥臂电压的局部平均值，峰值 {texts['pole']}"))
    rows_below(fig, [[("line", "s4", T("carrier", "载波")), average]] if lib.EDITION == "wide" else [[("line", "s4", T("carrier", "载波"))], [average]])
    fig.note(T(f"Fundamental of the line voltage: {texts['line']} RMS", f"线电压基波有效值：{texts['line']}"))
    fig.note(T(f"Duty cycle of the upper switch: {texts['duty']}", f"上管占空比：{texts['duty']}"))
    return fig


def carrier_reference_step(m_index: float) -> dict:
    return {
        "number": round(m_index, 4),
        "value": both(lambda: f"M = {modulation_texts(m_index)['m']}"),
        "alt": both(lambda: T(f"Modulation index {modulation_texts(m_index)['m']}: the fundamental of the pole voltage has a peak of "
                              f"{modulation_texts(m_index)['pole']} and that of the line voltage is {modulation_texts(m_index)['line']} RMS. "
                              f"The duty cycle of the upper switch runs from {modulation_texts(m_index)['duty']}.",
                              f"调制比 {modulation_texts(m_index)['m']}：桥臂电压基波峰值 {modulation_texts(m_index)['pole']}，线电压基波有效值 "
                              f"{modulation_texts(m_index)['line']}，上管占空比为 {modulation_texts(m_index)['duty']}。")),
        "readouts": [
            {"label": both(lambda: T("Pole voltage, fundamental peak", "桥臂电压基波峰值")), "value": both(lambda: modulation_texts(m_index)["pole"])},
            {"label": both(lambda: T("Line voltage, fundamental RMS", "线电压基波有效值")), "value": both(lambda: modulation_texts(m_index)["line"])},
            {"label": both(lambda: T("Duty cycle of the upper switch", "上管占空比")), "value": both(lambda: modulation_texts(m_index)["duty"])},
        ],
    }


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
    left = 64 if lib.EDITION == "narrow" else 58  # room for the labels of the lower axis at the size of a phone's text
    top = Plot(fig, left, 8, 358 - left, 88, (0.0, 1.0), (-1.2, 1.2))
    bottom = Plot(fig, left, 128, 358 - left, 80, (0.0, 1.0), (-1.3, 1.3))
    top.band(on, off)
    bottom.band(on, off)
    top.grid([-1.0, 1.0], ["\u22121", "+1"])
    top.curve([(0.0, 1.0), (0.5, -1.0), (1.0, 1.0)], "s4")
    top.curve([(0.0, m_value), (1.0, m_value)], "s1 thick")
    top.end(m_value, sym("m", "", f" = {m_value}"))
    bottom.grid([-1.0, 1.0], [None, None])
    fig.text(left - 6, bottom.py(1.0) + 5, sym("+V", "dc", "/2"), "s secf", "end", raw=True)
    fig.text(left - 6, bottom.py(-1.0) + 5, sym("\u2212V", "dc", "/2"), "s secf", "end", raw=True)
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


@functools.lru_cache(maxsize=None)
def zero() -> dict:
    return zero_lab.analyse(OP, SAG.v_dc)


def scheme_texts(scheme: str) -> dict[str, str]:
    """What the lab prints for a modulator at the lower DC-link voltage, as the figure and its read-outs show it."""
    row = {r["scheme"]: r for r in zero()["sagging_dc_link"]["by_scheme"]}[scheme]
    return {"m": f"{zero()['sagging_dc_link']['modulation_index_needed']['value']:.2f}",
            "peak": f"{row['reference_peak']['value']:.2f}", "added": trim(row["injected_signal_peak"]["value"], 2),
            "range": T("inside the carrier range", "在载波范围之内") if row["inside_carrier_range"] else T("beyond the carrier range", "超出载波范围")}


def scheme_words(scheme: str) -> dict[str, str]:
    """How a figure names a modulator: its title, the reference, the signal it adds and the name of the step."""
    return {
        "spwm": {"title": T("Without injection the sine leaves the carrier range", "不注入时，正弦调制波超出载波范围"),
                 "reference": T("without injection", "不注入"), "signal": T("none", "无"), "name": T("Sine alone", "纯正弦"),
                 "desc": T("Nothing is added, so the reference is the sine itself", "不加入任何信号，调制波就是这条正弦")},
        "thi": {"title": T("A third harmonic flattens the top and keeps the fundamental", "三次谐波把波顶压平，基波不变"),
                "reference": T("with third harmonic", "加入三次谐波"), "signal": T("third harmonic", "三次谐波"),
                "name": T("One-sixth third harmonic", "六分之一三次谐波"),
                "desc": T("With one-sixth third harmonic added the signal is flattened", "加入六分之一的三次谐波后波顶被压平")},
        "svm": {"title": T("The min-max signal flattens the top and keeps the fundamental", "min-max 信号把波顶压平，基波不变"),
                "reference": T("with min-max signal", "加入 min-max"), "signal": T("min-max", "min-max"),
                "name": T("Min-max (space-vector)", "min-max（空间矢量）"),
                "desc": T("With the min-max signal of space-vector modulation added the signal is flattened", "加入空间矢量调制的 min-max 信号后波顶被压平")},
    }[scheme]


def fig_references(scheme: str = "thi") -> Figure:
    """The reference of leg a with the signal one modulator adds; one frame of the interactive figure."""
    texts, words = scheme_texts(scheme), scheme_words(scheme)
    m_index, sine = zero()["sagging_dc_link"]["modulation_index_needed"]["value"], scheme_texts("spwm")["peak"]
    fig = Figure(250, words["title"],
                 T(f"Reference of leg a over one period for M = {texts['m']}, in units of half the DC-link voltage", f"M = {texts['m']} 时 a 相调制波一个周期的波形，单位为半母线电压"),
                 T(f"Modulating signals for a modulation index of {texts['m']}. The plain sine, dashed, exceeds the carrier range of plus and "
                   f"minus one near its peaks. {words['desc']}: its peak is {texts['peak']}, {texts['range']}. The signal added to all three legs "
                   f"has a peak of {texts['added']}.",
                   f"调制比 {texts['m']} 时的调制波。纯正弦（虚线）在峰值附近超出载波范围 ±1。{words['desc']}：峰值为 {texts['peak']}，{texts['range']}。"
                   f"加到三个桥臂上的信号峰值为 {texts['added']}。"), fixed=True)
    plot = Plot(fig, 46, 8, 380, 196, (0.0, 1.0), (-1.3, 1.3))
    fig.fill_rect(plot.x, plot.py(1.3), plot.w, plot.py(1.0) - plot.py(1.3), "neutral")
    fig.fill_rect(plot.x, plot.py(-1.0), plot.w, plot.py(-1.3) - plot.py(-1.0), "neutral")
    plot.grid([-1.0, 1.0], ["\u22121", "+1"])
    plot.label(0.5, 1.15, T("outside the carrier range", "超出载波范围"), "middle", dy=5, cls="s secf")
    plot.curve([(x, core.zero_sequence(m_index, 2 * PI * x, scheme)) for x in CYCLE], "s4")
    plot.curve([(x, core.references(m_index, 2 * PI * x, "spwm")[0]) for x in CYCLE], "sec dash")
    plot.curve([(x, core.references(m_index, 2 * PI * x, scheme)[0]) for x in CYCLE], "s1 thick")
    plot.xticks(*DEGREES)
    frame(fig)
    fig.cursor = size("small") * 0.8
    rows_below(fig, [
        [("dash", "sec", T(f"sine alone, peak {sine}", f"纯正弦，峰值 {sine}"))],
        [("line", "s1", T(f"{words['reference']}, peak {texts['peak']}", f"{words['reference']}，峰值 {texts['peak']}"))],
        [("line", "s4", T(f"signal added to all three legs: {words['signal']}, peak {texts['added']}", f"加到三个桥臂上的信号：{words['signal']}，峰值 {texts['added']}"))],
    ])
    # On a line of its own, so that the words of the read-out stand unbroken in the narrow edition too.
    fig.note(T(f"The reference is {texts['range']}.", f"调制波{texts['range']}。"))
    return fig


def references_step(scheme: str) -> dict:
    return {
        "value": both(lambda: scheme_words(scheme)["name"]),
        "alt": both(lambda: T(f"{scheme_words(scheme)['name']} at a modulation index of {scheme_texts(scheme)['m']}: the reference of leg a has a peak of "
                              f"{scheme_texts(scheme)['peak']}, {scheme_texts(scheme)['range']}. The signal added to all three legs has a peak of "
                              f"{scheme_texts(scheme)['added']}.",
                              f"{scheme_words(scheme)['name']}，调制比 {scheme_texts(scheme)['m']}：a 相调制波峰值 {scheme_texts(scheme)['peak']}，"
                              f"{scheme_texts(scheme)['range']}。加到三个桥臂上的信号峰值为 {scheme_texts(scheme)['added']}。")),
        "readouts": [
            {"label": both(lambda: T("Peak of the reference", "调制波峰值")), "value": both(lambda: scheme_texts(scheme)["peak"])},
            {"label": both(lambda: T("Peak of the added signal", "加入信号的峰值")), "value": both(lambda: scheme_texts(scheme)["added"])},
            {"label": both(lambda: T("Reference against the carrier", "调制波与载波相比")), "value": both(lambda: scheme_texts(scheme)["range"])},
        ],
    }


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

def fig_commutation() -> Figure:
    fig = Figure(322, T("Switch or diode: the direction of the current decides", "开关还是二极管：由电流方向决定"),
                 T("One leg in its four cases; the conducting device is highlighted", "同一个桥臂的四种情况；导通的器件用底色标出"),
                 T("Four drawings of one leg with a switch and an anti-parallel diode in each position. With current flowing out of the "
                   "leg, the upper switch S1 conducts while the leg is high and the lower diode D2 while it is low. With current flowing "
                   "into the leg, the upper diode D1 conducts while the leg is high and the lower switch S2 while it is low.",
                   "同一个桥臂的四种情况，上下位置各有一个开关和一个反并联二极管。电流流出桥臂时：桥臂为高由上管 S1 导通，为低由下二极管 D2 导通；"
                   "电流流入桥臂时：桥臂为高由上二极管 D1 导通，为低由下管 S2 导通。"))
    cases = ((1, True, "S1"), (0, True, "D2"), (1, False, "D1"), (0, False, "S2"))
    grid = 11.0
    for k, (s, out, active) in enumerate(cases):
        sch = Schematic(fig, x=52.0 + 218.0 * (k % 2), y=34.0 + 166.0 * (k // 2), g=grid)  # four drawings: scale and place are given
        parts = {}
        for name, kind, at in (("S1", "switch_closed" if s else "switch_open", (0, 2)), ("D1", "diode", (3, 2)),
                               ("S2", "switch_open" if s else "switch_closed", (0, 8)), ("D2", "diode", (3, 8))):
            parts[name] = sch.part(kind, at, label=name, label_cls="s secf", accent=name == active, side="left" if name[0] == "S" else "right")
        sch.wire(sch.terminal((-3, 0)), (3, 0))    # the rails of the DC link; the diodes show which is positive
        sch.wire(sch.terminal((-3, 10)), (3, 10))
        sch.wire(parts["S1"].pin("b"), parts["S2"].pin("a"))
        sch.wire((0, 4), parts["D1"].pin("a"))
        sch.wire((0, 6), parts["D2"].pin("k"))
        sch.wire((0, 5), sch.terminal((11, 5), "a", cls="s1"), cls="s1")
        flow = ((7.5, 6.2), (10.0, 6.2)) if out else ((10.0, 6.2), (7.5, 6.2))
        sch.arrow(*flow, sym("i", "a", " > 0" if out else " < 0"), cls="s1")
        sch.draw()
        fig.text(sch.cx(-3), sch.cy(0) - size("small") * 1.3, sym("s", "a", f" = {s}: ") + active + T(" conducts", " 导通"), "s", raw=True)
    return fig


@functools.lru_cache(maxsize=None)
def angle_rows() -> tuple:
    return tuple(currents_lab.angle_sweep(OP, "spwm"))


def angle_row(angle: float) -> dict:
    return {row["current_lag_angle"]["value"]: row for row in angle_rows()}[angle]


def angle_texts(angle: float) -> dict[str, str]:
    """What the lab prints for an angle of lag, as the figure and its read-outs show it."""
    row = angle_row(angle)
    amps = lambda key: f"{row[key]['value']:.1f} A"  # noqa: E731
    return {"angle": trim(angle) + DEG, "switch_avg": amps("forward_current_avg"), "switch_rms": amps("forward_current_rms"),
            "diode_avg": amps("reverse_current_avg"), "diode_rms": amps("reverse_current_rms"),
            "product": f"{row['modulation_index_times_displacement_factor']['value']:.2f}"}


def fig_who_conducts(angle: float = math.degrees(OP.phi)) -> Figure:
    """What the upper position of leg a carries when the current lags by an angle; one frame of the interactive figure."""
    row, texts = angle_row(angle), angle_texts(angle)
    m_index, peak = row["modulation_index"]["value"], row["phase_current_peak_fundamental"]["value"]
    delta, phi = math.radians(row["bridge_voltage_lead_angle"]["value"]), math.radians(angle)
    fig = Figure(240, T("The upper position carries only part of the phase current", "上桥臂只承担相电流的一部分"),
                 T("Phase current and the part carried by the upper position of leg a, averaged over each carrier period, in amperes; the diode share is shown with the sign of the phase current",
                   "相电流及其中由 a 相上桥臂承担的部分（按载波周期平均，安）；二极管部分按相电流的符号画出"),
                 T("Over one period, the phase current and the part of it that the upper position of leg a carries, averaged over each "
                   "carrier period. While the current is positive the upper switch carries it for the duty cycle; while it is negative "
                   f"the upper diode does. With the current lagging the source voltage by {texts['angle']} the switch averages {texts['switch_avg']} "
                   f"and the diode {texts['diode_avg']}.",
                   "一个周期内的相电流，以及其中由 a 相上桥臂承担的部分（按载波周期平均）。电流为正时由上管按占空比承担，为负时由上二极管承担。"
                   f"电流滞后电源电压 {texts['angle']} 时，开关平均电流 {texts['switch_avg']}，二极管平均电流 {texts['diode_avg']}。"), fixed=True)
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
    frame(fig)
    fig.cursor = size("small") * 0.8
    switch = ("box", "t1 s1", T(f"upper switch: average {texts['switch_avg']}, RMS {texts['switch_rms']}", f"上管：平均 {texts['switch_avg']}，有效值 {texts['switch_rms']}"))
    diode = ("box", "t2 s2", T(f"upper diode: average {texts['diode_avg']}, RMS {texts['diode_rms']}", f"上二极管：平均 {texts['diode_avg']}，有效值 {texts['diode_rms']}"))
    lag = ("dash", "sec", T(f"phase current, lagging the source voltage by {texts['angle']}", f"相电流，滞后电源电压 {texts['angle']}"))
    rows_below(fig, [[switch, diode], [lag]] if lib.EDITION == "wide" else [[switch], [diode], [lag]])
    fig.note(T(f"M cos \u03c6 at the bridge: {texts['product']}", f"桥侧的 M cos \u03c6：{texts['product']}"))
    return fig


def who_conducts_step(angle: float) -> dict:
    return {
        "number": round(angle, 3),
        "value": both(lambda: angle_texts(angle)["angle"]),
        "alt": both(lambda: T(f"The phase current lags the source voltage by {angle_texts(angle)['angle']}. The upper switch carries "
                              f"{angle_texts(angle)['switch_avg']} on average and the upper diode {angle_texts(angle)['diode_avg']}; "
                              f"M cos \u03c6 at the bridge is {angle_texts(angle)['product']}.",
                              f"相电流滞后电源电压 {angle_texts(angle)['angle']}。上管平均电流 {angle_texts(angle)['switch_avg']}，上二极管平均电流 "
                              f"{angle_texts(angle)['diode_avg']}；桥侧的 M cos \u03c6 为 {angle_texts(angle)['product']}。")),
        "readouts": [
            {"label": both(lambda: T("Upper switch, average", "上管平均电流")), "value": both(lambda: angle_texts(angle)["switch_avg"])},
            {"label": both(lambda: T("Upper diode, average", "上二极管平均电流")), "value": both(lambda: angle_texts(angle)["diode_avg"])},
            {"label": both(lambda: T("M cos \u03c6 at the bridge", "桥侧的 M cos \u03c6")), "value": both(lambda: angle_texts(angle)["product"])},
        ],
    }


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
    left = 40 if lib.EDITION == "narrow" else 46  # room at the right for the two values at the size of a phone's text
    top = Plot(fig, left, 8, 300, 96, (0.0, 1.0), (-27.0, 27.0))
    top.grid([-20, 20], ["\u221220", "+20"])
    for lag, cls, name in zip(core.PHASE_LAGS, PHASE, "abc"):
        top.curve([(x, peak * math.cos(2 * PI * x - lag - phi)) for x in CYCLE], cls + " thick")
        top.end(peak * math.cos(-lag - phi), sym("i", name), dot=cls + "f")
    bottom = Plot(fig, left, 136, 300, 96, (0.0, 1.0), (-27.0, 27.0))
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
    fig = Figure(150, T("One axis of the current loop: the delay is what limits it", "电流环的一个轴：限制它的是延迟"),
                 T("d axis. The feed-forward removes the source voltage and the coupling, so the PI only handles the error; the q axis is alike, with the term +\u03c9L\u00b7id",
                   "d 轴。前馈抵消电源电压和耦合项，PI 只需处理误差；q 轴相同，耦合项为 +\u03c9L\u00b7id"),
                 T("Block diagram. The current reference minus the measured current feeds a PI controller. The source voltage and the "
                   "cross-coupling term are added to its output. The sum passes the delay of sampling and PWM, about one and a half "
                   "switching periods, and drives the plant one over R plus s L, whose output is the current that is fed back.",
                   "方框图。电流给定减去实测电流后送入 PI 控制器；其输出加上电源电压前馈和交叉耦合补偿；总和经过采样与 PWM 的延迟"
                   "（约 1.5 个开关周期），驱动被控对象 1/(R + sL)，其输出电流被反馈回来。"))
    bd = BlockDiagram(fig, y=74.0)
    bd.signal(sym("i", "d", "*"))
    error = bd.sum(below=MINUS)
    bd.block("PI", sym("K", "p", ", ") + sym("K", "i"))
    forward = bd.sum(above="+")
    bd.block(T("delay", "延迟"), sym("\u2248 1.5 T", "sw"), accent=True)
    bd.block("1/(R + sL)", T("plant", "被控对象"))
    bd.signal(sym("i", "d"))
    bd.inject(forward, sym("v", "d", " \u2212 \u03c9L") + sym("i", "q"))
    bd.feedback(to=error, label=T("sampled once per switching period", "每个开关周期采样一次"))
    bd.draw()
    fig.cursor = size("small") * 0.6
    return fig


STEP_FRACTION = 0.1


@functools.lru_cache(maxsize=None)
def step_rows() -> tuple:
    return tuple(dq_lab.step_sweep(OP, R_PHASE, STEP_FRACTION))


def step_row(divisor: float) -> dict:
    return {row["crossover_target"]: row for row in step_rows()}[f"f_sw / {divisor:g}"]


def percent(fraction: float) -> str:
    """An overshoot as the lessons print it: one decimal below ten percent, none above; never a negative zero."""
    value = max(100.0 * fraction, 0.0)
    return f"{value:.1f}" if value < 9.95 else f"{value:.0f}"


def step_texts(divisor: float) -> dict[str, str]:
    """What the lab prints for a crossover target, as the figure and its read-outs show it."""
    row = step_row(divisor)
    return {"ratio": f"1/{divisor:g}", "hertz": trim(row["crossover_target_hz"]["value"], 2) + " Hz", "margin": f"{row['phase_margin']['value']:.1f}{DEG}",
            "margin_round": f"{row['phase_margin']['value']:.0f}{DEG}", "overshoot": percent(row["overshoot"]["value"]) + T(" %", "%"),
            "settled": f"{1000 * row['settling_time_2_percent']['value']:.2f} ms", "settled_round": f"{1000 * row['settling_time_2_percent']['value']:.1f} ms",
            "rise": f"{1000 * row['rise_time_10_90']['value']:.1f} ms",
            "with": f"{row['i_q_peak_deviation_with_decoupling']['value']:.2f} A", "without": f"{row['i_q_peak_deviation_without_decoupling']['value']:.2f} A"}


def step_title(divisor: float) -> str:
    """What the step of a crossover target shows first: a large overshoot, a slow approach, or neither."""
    row, texts = step_row(divisor), step_texts(divisor)
    if row["overshoot"]["value"] >= 0.05:
        return T(f"A 10 % step overshoots by {texts['overshoot']}: the phase margin is {texts['margin_round']}", f"10% 阶跃超调 {texts['overshoot']}：相位裕度为 {texts['margin_round']}")
    if row["settling_time_2_percent"]["value"] >= 1e-3:
        return T(f"A 10 % step settles in {texts['settled_round']} with no overshoot", f"10% 阶跃在 {texts['settled_round']} 内稳定，没有超调")
    return T("A 10 % step settles in under a millisecond with almost no overshoot", "10% 阶跃在 1 ms 内稳定，几乎没有超调")


def fig_step_response(divisor: float = 20.0) -> Figure:
    """The simulated step for a crossover at the switching frequency over `divisor`; one frame of the interactive figure."""
    row, texts = step_row(divisor), step_texts(divisor)
    kp, ki = row["kp"]["value"], row["ki"]["value"]
    step = dq_lab.simulate_step(OP, R_PHASE, kp, ki, STEP_FRACTION, periods=30)
    coupled = dq_lab.simulate_step(OP, R_PHASE, kp, ki, STEP_FRACTION, decoupling=False, periods=30)
    target = dq_lab.steady_state(OP, R_PHASE)
    fig = Figure(278, step_title(divisor),
                 T(f"Simulated step of the d-axis reference, crossover at {texts['ratio']} of the switching frequency. Top: d-axis current in amperes, its reference dashed. Bottom: change of the q-axis current",
                   f"d 轴给定阶跃仿真，穿越频率为开关频率的 {texts['ratio']}。上：d 轴电流（安），虚线为给定。下：q 轴电流变化量"),
                 T(f"Simulated response to a 10 percent step of the d-axis current reference, from {step['i_d_start']:.1f} A to {step['i_d_final']:.1f} A, with a crossover "
                   f"at {texts['ratio']} of the switching frequency. The current starts to move after one sampling period, rises from 10 to 90 percent in "
                   f"{texts['rise']}, overshoots by {texts['overshoot']} and stays within 2 percent of the reference after {texts['settled']}. "
                   f"The q-axis current is disturbed by {texts['with']} with decoupling and by {texts['without']} without it.",
                   f"d 轴电流给定阶跃 10%（{step['i_d_start']:.1f} A → {step['i_d_final']:.1f} A）的仿真响应，穿越频率为开关频率的 {texts['ratio']}。"
                   f"电流在一个采样周期后开始变化，从 10% 升到 90% 用时 {texts['rise']}，超调 {texts['overshoot']}，{texts['settled']} 后保持在给定的 ±2% 以内。"
                   f"有解耦时 q 轴电流扰动 {texts['with']}，无解耦时为 {texts['without']}。"), fixed=True)
    t_end = 30 * OP.t_sw
    top = Plot(fig, 46, 8, 340, 126, (0.0, t_end), (18.0, 22.2))
    top.grid([18.5, 19.5, 20.5, 21.5], ["18.5", "19.5", "20.5", "21.5"], zero=False)
    top.reference(step["i_d_final"])
    top.curve([(t, d) for t, d, *_ in step["trace"]], "s1 thick")
    top.end(step["trace"][-1][1], sym("i", "d"), dot="s1f")
    bottom = Plot(fig, 46, 164, 340, 80, (0.0, t_end), (-0.45, 0.25))
    bottom.grid([-0.4, -0.2, 0.0, 0.2], ["\u22120.4", "\u22120.2", "0", "+0.2"], zero=False)
    bottom.curve([(t, q_ - target["i_q"]) for t, _, q_, *_ in coupled["trace"]], "sec dash")
    bottom.curve([(t, q_ - target["i_q"]) for t, _, q_, *_ in step["trace"]], "s4 thick")
    bottom.end(0.0, sym("\u0394i", "q"))
    bottom.xticks([0.0, 0.001, 0.002, 0.003], ["0", "1 ms", "2 ms", "3 ms"])
    frame(fig)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"phase margin {texts['margin']}, overshoot {texts['overshoot']}", f"相位裕度 {texts['margin']}，超调 {texts['overshoot']}"))])
    fig.note(T(f"Within 2 % of the reference after {texts['settled']}", f"{texts['settled']} 后保持在给定的 ±2% 以内"))
    fig.legend([("line", "s4", T("with decoupling", "有解耦")),
                ("dash", "sec", T("without decoupling: decays with L/R = 125 ms", "无解耦：按 L/R = 125 ms 衰减"))])
    return fig


def step_response_step(divisor: float) -> dict:
    return {
        "number": round(1.0 / divisor, 5),
        "value": both(lambda: step_texts(divisor)["ratio"]),
        "alt": both(lambda: T(f"Crossover at {step_texts(divisor)['ratio']} of the switching frequency, {step_texts(divisor)['hertz']}: the phase margin is "
                              f"{step_texts(divisor)['margin']}, the step overshoots by {step_texts(divisor)['overshoot']} and stays within 2 % of the "
                              f"reference after {step_texts(divisor)['settled']}.",
                              f"穿越频率为开关频率的 {step_texts(divisor)['ratio']}，即 {step_texts(divisor)['hertz']}：相位裕度 {step_texts(divisor)['margin']}，"
                              f"阶跃超调 {step_texts(divisor)['overshoot']}，{step_texts(divisor)['settled']} 后保持在给定的 ±2% 以内。")),
        "readouts": [
            {"label": both(lambda: T("Phase margin", "相位裕度")), "value": both(lambda: step_texts(divisor)["margin"])},
            {"label": both(lambda: T("Overshoot", "超调")), "value": both(lambda: step_texts(divisor)["overshoot"])},
            {"label": both(lambda: T("Within 2 % of the reference after", "进入给定 ±2% 所需时间")), "value": both(lambda: step_texts(divisor)["settled"])},
        ],
    }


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


def set_language(code: str) -> str:
    """Set the language the figures are drawn in; returns the one it was."""
    global LANG
    kept, LANG = LANG, code
    return kept


def both(function) -> dict[str, str]:
    """The value a function returns in each language, for the texts of a manifest."""
    return interactive.both(function, set_language)


def render_all(draw) -> dict[str, str]:
    return interactive.render_all(draw, set_language)


# The figures that can be stepped through on the website: name -> parameter, steps, default, frame and describe
# (scripts/interactive_figures.py, outputs). The plain figure is the frame of the default step.
INTERACTIVE: dict[str, dict] = {
    "l1-bridge-state": {
        "parameter": {"id": "state", "kind": "steps", "label": lambda: T("Switching state", "开关状态")},
        "steps": states_lab.STATES, "default": (1, 0, 0), "frame": fig_bridge_state, "describe": bridge_state_step,
    },
    "l2-carrier-reference": {
        "parameter": {"id": "modulation-index", "kind": "range", "label": lambda: T("Modulation index M", "调制比 M")},
        "steps": tuple(row["modulation_index"]["value"] for row in modulation_rows()), "default": OP.modulation_index,
        "frame": fig_carrier_reference, "describe": carrier_reference_step,
    },
    "l3-references": {
        "parameter": {"id": "added-signal", "kind": "steps", "label": lambda: T("Signal added to all three references", "加到三相调制波上的信号")},
        "steps": zero_lab.SCHEMES, "default": "thi", "frame": fig_references, "describe": references_step,
    },
    "l4-who-conducts": {
        "parameter": {"id": "lag-angle", "kind": "range",
                      "label": lambda: T("Angle by which the current lags the source voltage", "电流滞后电源电压的角度")},
        "steps": tuple(row["current_lag_angle"]["value"] for row in angle_rows()), "default": math.degrees(OP.phi),
        "frame": fig_who_conducts, "describe": who_conducts_step,
    },
    "l5-step-response": {
        "parameter": {"id": "crossover", "kind": "range", "label": lambda: T("Crossover frequency over switching frequency", "穿越频率 / 开关频率")},
        "steps": dq_lab.STEP_DIVISORS, "default": 20.0, "frame": fig_step_response, "describe": step_response_step,
    },
}


def build() -> dict[str, str]:
    """Every file of the folder, in both languages and both editions: relative path -> text (figures, frames, manifests)."""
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
    for name, spec in INTERACTIVE.items():
        outputs.update(interactive.outputs(OUT, name, spec, render_all, both))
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
    extra = sorted(p.name for p in (ROOT / OUT).glob("*") if p.is_file() and p.name not in expected)
    if args.check and (stale or extra):
        parser.error(f"Stale or unexpected figures: {', '.join(stale + extra)}; run python scripts/build_inverter_figures.py")
    print(f"{sum(1 for r in outputs if r.endswith('.svg'))} figures and {len(INTERACTIVE)} manifests in {OUT}")


if __name__ == "__main__":
    main()
