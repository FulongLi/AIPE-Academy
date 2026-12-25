"""Draw the figures of the lesson "Vectors, matrices and state space" (standard library only).

Every curve, arrow and number is what labs/foundations/state_space.py computes with its default inputs. The figure
v1-eigenvalues is interactive: one frame per load resistance, on one canvas. The circuit is the one of the lesson on
RLC circuits and is not drawn again here.

    python scripts/build_state_space_figures.py
    python scripts/build_state_space_figures.py --check
"""
from __future__ import annotations

import functools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "labs/foundations"))

import lesson_figures as kit  # noqa: E402
import state_space as lab_module  # noqa: E402
from figure_style import Figure, Plot, size, units  # noqa: E402
from lesson_figures import MINUS, MU, OMEGA, T, unit, v  # noqa: E402

OUT = "assets/foundations/state-space"
DEFAULT_LOAD = 4.8
ARROW_TIME = 25e-6   # seconds: an arrow of the field reaches where the state would be after this time at its rate


@functools.lru_cache(maxsize=None)
def lab() -> dict:
    return lab_module.analyse()


def ms(quantity: dict) -> float:
    return 1e3 * v(quantity)


def per_ms(quantity: dict) -> float:
    return 1e-3 * v(quantity)


def num(value: float, digits: int) -> str:
    return f"{value:.{digits}f}".replace("-", MINUS)


def load_text(resistance: float) -> str:
    """A load as the lesson prints it: 0.5, 0.61, 4.8, 19.2."""
    return f"{resistance:.2f}".rstrip("0").rstrip(".")


def givens() -> tuple[float, float]:
    """The source voltage in volts and the load in ohms."""
    i = lab()["inputs"]
    return v(i["voltage"]), v(i["resistance"])


def state_points(curve: list[dict]) -> list[tuple[float, float]]:
    return [(v(p["current"]), v(p["voltage"])) for p in curve]


def short_arrow(fig: Figure, x1: float, y1: float, x2: float, y2: float, cls: str, fill: str) -> None:
    """An arrow whose head shrinks with its length; a state that hardly moves is a dot."""
    length = math.hypot(x2 - x1, y2 - y1)
    if length < units(3):
        fig.node(x1, y1, fill, units(1.6))
        return
    fig.arrow(x1, y1, x2, y2, cls, fill, min(units(6.5), 0.55 * length))


def fig_trajectory() -> Figure:
    volts, load = givens()
    path, rest = lab()["trajectory"], lab()["resting_point"]
    peak = path["first_voltage_peak"]
    fig = Figure(226, T("The state of the circuit is one point, and after the step it spirals into its resting point",
                        "电路的状态是一个点，阶跃之后它沿螺旋线绕进静止点"),
                 T(f"Capacitor voltage in volts (upwards) against inductor current in amperes (to the right) after the step to {volts:.0f} V, load {load:.1f} {OMEGA}",
                   f"阶跃到 {volts:.0f} V 之后的电容电压（伏，向上）对电感电流（安，向右），负载 {load:.1f} {OMEGA}"),
                 T(f"A plane with the inductor current to the right and the capacitor voltage upwards. A curve starts at the origin, "
                   f"runs to the right and up, turns back at {v(path['largest_current']['current']):.1f} A, reaches its highest point at "
                   f"{v(peak['voltage']):.1f} V and winds inwards in ever smaller loops around the point {v(rest['current']):.1f} A, "
                   f"{v(rest['voltage']):.0f} V, where it ends.",
                   f"一个平面，向右是电感电流，向上是电容电压。曲线从原点出发，向右上方走，在 {v(path['largest_current']['current']):.1f} A 处折回，"
                   f"最高到 {v(peak['voltage']):.1f} V，然后一圈比一圈小地绕向 {v(rest['current']):.1f} A、{v(rest['voltage']):.0f} V 这一点，并停在那里。"))
    plot = Plot(fig, 40, 10, 380, 190, (-4.0, 13.0), (0.0, 22.0))
    plot.grid([6.0, 12.0, 18.0], ["6", "12", unit("18", "V")])
    fig.line(plot.px(0.0), plot.y, plot.px(0.0), plot.y + plot.h, "zero thin")
    points = state_points(path["curve"])
    plot.curve(points, "s1 thick")
    for k in (8, 32):  # two arrow heads that show which way the state moves
        (a, b), (c, d) = points[k], points[k + 1]
        fig.arrow(plot.px(a), plot.py(b), plot.px(c), plot.py(d), "s1 thick", "s1f", units(9))
    plot.marker(0.0, 0.0)
    plot.label(0.0, 0.0, T("start", "起点"), "end", dx=-units(8), dy=-units(6))
    plot.marker(v(peak["current"]), v(peak["voltage"]))
    plot.label(v(peak["current"]), v(peak["voltage"]), T(f"{ms(peak['time']):.2f} ms: {v(peak['current']):.2f} A, {v(peak['voltage']):.1f} V",
                                                       f"{ms(peak['time']):.2f} ms：{v(peak['current']):.2f} A，{v(peak['voltage']):.1f} V"),
               "start", dx=units(9), dy=-units(5))
    fig.dot(plot.px(v(rest["current"])), plot.py(v(rest["voltage"])), "s2f")
    plot.xaxis()
    plot.xticks([0, 5, 10], ["0", "5", "10 A"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("the path of the state", "状态走过的路径")),
                ("dot", "s2f", T(f"resting point: {v(rest['current']):.1f} A, {v(rest['voltage']):.0f} V",
                                 f"静止点：{v(rest['current']):.1f} A，{v(rest['voltage']):.0f} V"))])
    return fig


def fig_components() -> Figure:
    volts, _ = givens()
    path, rest = lab()["trajectory"], lab()["resting_point"]
    peak = path["first_voltage_peak"]
    rows = path["curve"][:lab_module.SAMPLES // 2 + 1]
    until = ms(rows[-1]["time"])
    amps, top_v = v(path["largest_current"]["current"]), v(peak["voltage"])
    fig = Figure(262, T("Two numbers at every instant: taken together they are the state",
                        "每个时刻有两个数：合在一起就是状态"),
                 T(f"Inductor current in amperes and capacitor voltage in volts against time after the step to {volts:.0f} V; dashed: the values at rest",
                   f"阶跃到 {volts:.0f} V 之后的电感电流（安）和电容电压（伏）随时间的变化；虚线为静止时的值"),
                 T(f"Two curves over three milliseconds. Above, the inductor current: it shoots up to {amps:.1f} A, swings and settles at "
                   f"{v(rest['current']):.1f} A. Below, the capacitor voltage: it overshoots to {top_v:.1f} V, rings and settles at "
                   f"{v(rest['voltage']):.0f} V. A dotted vertical line at {ms(peak['time']):.2f} milliseconds marks one instant on both curves: "
                   f"{v(peak['current']):.2f} A and {top_v:.1f} V.",
                   f"三毫秒内的两条曲线。上面是电感电流：冲到 {amps:.1f} A，摆动后稳定在 {v(rest['current']):.1f} A。下面是电容电压："
                   f"超调到 {top_v:.1f} V，振荡后稳定在 {v(rest['voltage']):.0f} V。{ms(peak['time']):.2f} 毫秒处的竖直点线在两条曲线上标出同一时刻："
                   f"{v(peak['current']):.2f} A 和 {top_v:.1f} V。"))
    top = Plot(fig, 40, 10, 380, 90, (0.0, until), (-4.0, 12.0))
    top.grid([5.0, 10.0], ["5", unit("10", "A")])
    top.reference(v(rest["current"]))
    top.curve([(ms(r["time"]), v(r["current"])) for r in rows], "s2 thick")
    low = Plot(fig, 40, 122, 380, 90, (0.0, until), (0.0, 24.0))
    low.grid([10.0, 20.0], ["10", unit("20", "V")])
    low.reference(v(rest["voltage"]))
    low.curve([(ms(r["time"]), v(r["voltage"])) for r in rows], "s1 thick")
    low.xaxis()
    t = ms(peak["time"])
    fig.line(top.px(t), top.y, top.px(t), low.y + low.h, "sec dot")
    top.marker(t, v(peak["current"]))
    top.label(t, v(peak["current"]), f"{v(peak['current']):.2f} A", "start", dx=units(9), dy=-units(6))
    low.marker(t, top_v)
    low.label(t, top_v, f"{top_v:.1f} V", "start", dx=units(9), dy=size("small") * 0.2)
    low.xticks([0, 1, 2, 3], ["0", "1", "2", "3 ms"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T("inductor current", "电感电流")), ("line", "s1", T("capacitor voltage", "电容电压")),
                ("dash", "sec", T(f"at rest: {v(rest['current']):.1f} A and {v(rest['voltage']):.0f} V",
                                  f"静止时：{v(rest['current']):.1f} A 和 {v(rest['voltage']):.0f} V"))])
    return fig


def fig_field() -> Figure:
    volts, load = givens()
    example = lab()["example_product"]
    state = (v(example["state"][0]), v(example["state"][1]))
    slope = (per_ms(example["rate"][0]), per_ms(example["rate"][1]))
    fig = Figure(236, T("The matrix gives every state an arrow, its rate of change, and the path follows the arrows",
                        "矩阵给每个状态一支箭头，即它的变化率；路径顺着箭头走"),
                 T(f"The plane of Figure 1; each arrow shows where the state would be {1e6 * ARROW_TIME:.0f} {MU}s later if it kept its rate",
                   f"图 1 的平面；每支箭头表示状态若保持当前变化率，{1e6 * ARROW_TIME:.0f} {MU}s 后会到哪里"),
                 T(f"The plane of inductor current and capacitor voltage, covered by a grid of arrows. Below {volts:.0f} V the arrows point to "
                   f"the right, above it to the left; on the right they point upwards, on the left downwards, so that together they turn "
                   f"around the resting point, where the arrows shrink to dots. The path of the state runs along them. One arrow is "
                   f"marked: at {state[0]:.0f} A and {state[1]:.0f} V the current rises by {slope[0]:.1f} A and the voltage by {slope[1]:.1f} V per millisecond.",
                   f"电感电流和电容电压的平面上布满箭头。{volts:.0f} V 以下箭头指向右，以上指向左；右边指向上，左边指向下，"
                   f"合起来绕着静止点转，在静止点附近箭头缩成小点。状态的路径顺着箭头走。图中标出一支箭头：在 {state[0]:.0f} A、{state[1]:.0f} V 处，"
                   f"电流每毫秒上升 {slope[0]:.1f} A，电压每毫秒上升 {slope[1]:.1f} V。"))
    plot = Plot(fig, 40, 10, 380, 196, (-3.0, 13.5), (-1.5, 23.5))
    plot.grid([0.0, 6.0, 12.0, 18.0], ["0", "6", "12", unit("18", "V")], zero=False)
    plot.curve(state_points(lab()["trajectory"]["curve"]), "s1")
    for row in lab()["field"]:
        a, b = v(row["current"]), v(row["voltage"])
        c, d = a + ARROW_TIME * v(row["current_rate"]), b + ARROW_TIME * v(row["voltage_rate"])
        short_arrow(fig, plot.px(a), plot.py(b), plot.px(c), plot.py(d), "sec", "secf")
    c, d = state[0] + ARROW_TIME * v(example["rate"][0]), state[1] + ARROW_TIME * v(example["rate"][1])
    fig.add(f'<circle cx="{plot.px(state[0]):.2f}" cy="{plot.py(state[1]):.2f}" r="{units(11):.2f}" class="accent f"/>')
    short_arrow(fig, plot.px(state[0]), plot.py(state[1]), plot.px(c), plot.py(d), "ink thick", "inkf")
    plot.xticks([0, 2, 4, 6, 8, 10], ["0", "2", "4", "6", "8", "10 A"])
    fig.cursor = size("small") * 0.8
    fig.legend([("box", "accent", T(f"at {state[0]:.0f} A, {state[1]:.0f} V: +{slope[0]:.1f} A/ms and +{slope[1]:.1f} V/ms",
                                    f"在 {state[0]:.0f} A、{state[1]:.0f} V 处：+{slope[0]:.1f} A/ms 和 +{slope[1]:.1f} V/ms")),
                ("line", "s1", T("the path of Figure 1", "图 1 的路径"))])
    return fig


def fig_rest() -> Figure:
    volts, load = givens()
    rest = lab()["resting_point"]
    amps = v(rest["current"])
    fig = Figure(226, T("The state rests where both rates are zero: where the two lines cross",
                        "两个变化率都为零的地方，状态才静止：就是两条线的交点"),
                 T(f"The plane of Figure 1: the line on which the current stands still and the line on which the voltage stands still, load {load:.1f} {OMEGA}",
                   f"图 1 的平面：电流不变的那条线和电压不变的那条线，负载 {load:.1f} {OMEGA}"),
                 T(f"Two straight lines in the plane of inductor current and capacitor voltage. A horizontal line at {volts:.0f} V: on it "
                   f"the current stands still, below it the current rises, above it the current falls. A sloping line through the "
                   f"origin that rises by {load:.1f} V per ampere: on it the voltage stands still, to its right the voltage rises, to its "
                   f"left it falls. They cross at {amps:.1f} A and {volts:.0f} V, the resting point.",
                   f"电感电流和电容电压平面上的两条直线。一条是 {volts:.0f} V 处的水平线：在它上面电流不变，线下电流上升，线上电流下降。"
                   f"另一条是过原点的斜线，每安培升高 {load:.1f} V：在它上面电压不变，线右电压上升，线左电压下降。两线交于 {amps:.1f} A、{volts:.0f} V，这就是静止点。"))
    plot = Plot(fig, 40, 10, 380, 180, (0.0, 6.0), (0.0, 22.0))
    plot.grid([6.0, 12.0, 18.0], ["6", "12", unit("18", "V")])
    plot.curve([(0.0, volts), (6.0, volts)], "s2 thick")
    plot.curve([(0.0, 0.0), (22.0 / load, 22.0)], "s1 thick")
    fig.line(plot.px(amps), plot.py(volts), plot.px(amps), plot.py(0.0), "sec dot")
    plot.marker(amps, volts)
    plot.label(amps, volts, T(f"{amps:.1f} A, {volts:.0f} V", f"{amps:.1f} A，{volts:.0f} V"), "start", dx=units(10), dy=units(17))
    plot.label(5.9, 16.5, T("current falls", "电流下降"), "end", cls="s secf")
    plot.label(5.9, 7.5, T("current rises", "电流上升"), "end", cls="s secf")
    plot.label(0.9, 20.0, T("voltage falls", "电压下降"), "start", cls="s secf")
    plot.label(3.2, 2.0, T("voltage rises", "电压上升"), "start", cls="s secf")
    plot.xaxis()
    plot.xticks([0, 2, 4, 6], ["0", "2", "4", "6 A"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T(f"current stands still: voltage = {volts:.0f} V", f"电流不变：电压 = {volts:.0f} V")),
                ("line", "s1", T(f"voltage stands still: voltage = {load:.1f} {OMEGA} × current", f"电压不变：电压 = {load:.1f} {OMEGA} × 电流"))])
    return fig


def load_row(resistance: float) -> dict:
    return next(row for row in lab()["against_load"] if v(row["resistance"]) == resistance)


def eigen_texts(resistance: float) -> dict:
    """What a frame and its read-outs say about the eigenvalues of a load, formatted once."""
    row = load_row(resistance)
    first, second = row["eigenvalues"]
    taus = [f"{ms(q):.2f}" for q in row["time_constants"]]
    if row["rings"]:
        pair = f"{num(per_ms(first['real']), 2)} ± j{per_ms(first['imaginary']):.2f} /ms"
        real = f"{num(per_ms(first['real']), 2)} /ms {T('(both)', '（两个）')}"
        ringing = f"{v(row['ringing_frequency']):.0f} Hz"
        constants = f"{taus[0]} ms {T('(both)', '（两个）')}"
        second_line = T(f"time constant {taus[0]} ms, rings at {ringing}", f"时间常数 {taus[0]} ms，振荡频率 {ringing}")
    elif row["case"] == "critically damped":
        pair = f"{num(per_ms(first['real']), 2)} /ms{T(', twice', '，重根')}"
        real = f"{num(per_ms(first['real']), 2)} /ms {T('(both)', '（两个）')}"
        ringing = T("none", "无")
        constants = f"{taus[0]} ms {T('(both)', '（两个）')}"
        second_line = T(f"time constant {taus[0]} ms, no ringing", f"时间常数 {taus[0]} ms，不振荡")
    else:
        both = f"{num(per_ms(first['real']), 2)} {T('and', '和')} {num(per_ms(second['real']), 2)} /ms"
        pair, real = both, both
        ringing = T("none", "无")
        constants = f"{taus[0]} {T('and', '和')} {taus[1]} ms"
        second_line = T(f"time constants {constants}, no ringing", f"时间常数 {constants}，不振荡")
    return {"pair": pair, "real": real, "ringing": ringing, "constants": constants, "second_line": second_line}


def fig_eigen(resistance: float = DEFAULT_LOAD) -> Figure:
    row = load_row(resistance)
    volts, _ = givens()
    radius = per_ms(lab()["eigen"]["natural_angular_frequency"])
    texts = eigen_texts(resistance)
    s = size("small")
    top = 4.6 * s + 8.0
    side = 140.0
    fig = Figure(top + side + 2.2 * s, T("The eigenvalues tell how the state comes to rest: in a spiral, or straight in",
                                         "特征值说明状态怎样静止下来：绕着螺旋线，还是直接走进去"),
                 T(f"Left: the two eigenvalues in the complex plane, per millisecond. Right: the path of the state after the step to {volts:.0f} V, volts against amperes",
                   f"左：复平面上的两个特征值，单位为每毫秒。右：阶跃到 {volts:.0f} V 之后状态的路径，伏对安"),
                 T(f"Two panels for a load of {load_text(DEFAULT_LOAD)} ohms. Left, the complex plane: the two eigenvalues are two dots, one "
                   f"above and one below the real axis and a little to the left of the imaginary axis, on a dashed half circle around "
                   f"the origin. Right, the plane of current and voltage: the path of the state spirals into its resting point.",
                   f"负载为 {load_text(DEFAULT_LOAD)} 欧时的两幅图。左边是复平面：两个特征值是两个圆点，一个在实轴上方、一个在下方，"
                   f"都在虚轴左侧不远处，落在绕原点的虚线半圆上。右边是电流和电压的平面：状态的路径沿螺旋线绕进静止点。"),
                 fixed=True)
    fig.text(6.0, s * 1.0, T(f"load {load_text(resistance)} {OMEGA}: eigenvalues {texts['pair']}",
                             f"负载 {load_text(resistance)} {OMEGA}：特征值 {texts['pair']}"), "s")
    fig.text(6.0, s * 2.45, texts["second_line"], "s")
    fig.text(58.0, top - s * 0.7, T("eigenvalues", "特征值"), "s secf")
    fig.text(250.0, top - s * 0.7, T("path of the state", "状态的路径"), "s secf")

    plane = Plot(fig, 58, top, side, side, (-18.0, 2.0), (-10.0, 10.0))
    plane.grid([-8.0, 0.0, 8.0], [num(-8, 0), "0", "8"])
    fig.line(plane.px(0.0), plane.y, plane.px(0.0), plane.y + plane.h, "zero thin")
    plane.curve([(radius * math.cos(a), radius * math.sin(a)) for a in (math.pi / 2 + math.pi * k / 60 for k in range(61))], "sec dash")
    first, second = row["eigenvalues"]
    for value in (first, second):
        fig.dot(plane.px(per_ms(value["real"])), plane.py(per_ms(value["imaginary"])), "s2f")
    if row["case"] == "critically damped":
        fig.circle(plane.px(per_ms(first["real"])), plane.py(0.0), units(8), "s2")
    plane.xticks([-16, -8, 0], [num(-16, 0), num(-8, 0), "0"])

    state = Plot(fig, 250, top, 182, side, (-10.0, 26.0), (0.0, 24.0))
    state.grid([6.0, 12.0, 18.0], ["6", "12", unit("18", "V")])
    fig.line(state.px(0.0), state.y, state.px(0.0), state.y + state.h, "zero thin")
    state.curve(state_points(row["curve"]), "s1 thick")
    state.marker(v(row["resting_point"]["current"]), v(row["resting_point"]["voltage"]))
    state.xaxis()
    state.xticks([0, 10, 20], ["0", "10", "20 A"])
    fig.cursor = s * 0.6
    fig.legend([("dot", "s2f", T("eigenvalue, real part to the right, imaginary part upwards", "特征值：实部向右，虚部向上")),
                ("dash", "sec", T(f"circle of radius {radius:.3f} rad/ms, the natural frequency", f"半径 {radius:.3f} rad/ms 的圆，即固有频率")),
                ("line", "s1", T("path of the state", "状态的路径")), ("dot", "inkf", T("resting point", "静止点"))])
    return fig


def eigen_step(resistance: float) -> dict:
    row = load_row(resistance)
    name = load_text(resistance)

    def alt() -> str:
        texts = eigen_texts(resistance)
        rest = f"{v(row['resting_point']['current']):.2f} A, {v(row['resting_point']['voltage']):.0f} V"
        if row["rings"]:
            return T(f"Load {name} ohms: the eigenvalues are the complex pair {texts['pair']}, on the half circle. The state "
                     f"spirals into {rest}, with a time constant of {texts['constants']} and ringing at {texts['ringing']}.",
                     f"负载 {name} 欧：特征值是一对共轭复数 {texts['pair']}，落在半圆上。状态沿螺旋线绕进 {rest}，时间常数 {texts['constants']}，振荡频率 {texts['ringing']}。")
        if row["case"] == "critically damped":
            return T(f"Load {name} ohms: the two eigenvalues meet on the real axis at {texts['pair']}. The state runs into {rest} "
                     f"without turning around it; time constant {texts['constants']}.",
                     f"负载 {name} 欧：两个特征值在实轴上重合于 {texts['pair']}。状态不绕圈，直接走进 {rest}；时间常数 {texts['constants']}。")
        return T(f"Load {name} ohms: both eigenvalues are real, {texts['pair']}. The state runs into {rest} without turning "
                 f"around it, with the two time constants {texts['constants']}.",
                 f"负载 {name} 欧：两个特征值都是实数，{texts['pair']}。状态不绕圈，直接走进 {rest}，对应两个时间常数 {texts['constants']}。")

    return {
        "number": resistance,
        "value": kit.both(lambda: f"{name} {OMEGA}"),
        "alt": kit.both(alt),
        "readouts": [
            {"label": kit.both(lambda: T("Real parts", "实部")), "value": kit.both(lambda: eigen_texts(resistance)["real"])},
            {"label": kit.both(lambda: T("Ringing frequency", "振荡频率")), "value": kit.both(lambda: eigen_texts(resistance)["ringing"])},
            {"label": kit.both(lambda: T("Time constants", "时间常数")), "value": kit.both(lambda: eigen_texts(resistance)["constants"])},
        ],
    }


def fig_stepping() -> Figure:
    volts, load = givens()
    stepping = lab()["stepping"]
    fine, coarse = stepping["coarse"]
    exact = v(coarse["highest_voltage_of_the_closed_form"])
    rows = lab()["trajectory"]["curve"][:lab_module.SAMPLES * lab_module.COARSE_PERIODS // lab_module.PERIODS + 1]
    until = ms(rows[-1]["time"])
    names = [f"{1e6 * v(run['step']):.0f} {MU}s" for run in (fine, coarse)]
    peaks = [f"{v(run['highest_voltage']):.1f} V" for run in (fine, coarse)]
    fig = Figure(240, T("Stepped along its own rate the model follows the exact curve, the closer the shorter the step",
                        "让模型顺着自己的变化率一步步走，就能跟上精确曲线；步长越短越接近"),
                 T(f"Capacitor voltage in volts after the step to {volts:.0f} V, load {load:.1f} {OMEGA}: the exact curve and the model stepped with two step lengths",
                   f"阶跃到 {volts:.0f} V 之后的电容电压（伏），负载 {load:.1f} {OMEGA}：精确曲线，以及用两种步长步进的模型"),
                 T(f"Three curves over three milliseconds that all ring around {volts:.0f} V. The exact curve peaks at {exact:.1f} V. The "
                   f"model stepped every {1e6 * v(fine['step']):.0f} microseconds lies almost on it and peaks at {peaks[0]}. Stepped every "
                   f"{1e6 * v(coarse['step']):.0f} microseconds it swings too far, to {peaks[1]}, and its ringing dies away more slowly.",
                   f"三毫秒内的三条曲线，都围绕 {volts:.0f} V 振荡。精确曲线的峰值为 {exact:.1f} V。每 {1e6 * v(fine['step']):.0f} 微秒走一步的模型几乎与它重合，"
                   f"峰值 {peaks[0]}。每 {1e6 * v(coarse['step']):.0f} 微秒走一步时摆得过远，到 {peaks[1]}，振荡也消失得更慢。"))
    plot = Plot(fig, 40, 10, 380, 158, (0.0, until), (0.0, 24.0))
    plot.grid([6.0, 12.0, 18.0], ["6", "12", unit("18", "V")])
    fig.line(plot.x, plot.py(volts), plot.x + plot.w, plot.py(volts), "sec dash")
    plot.curve([(ms(p["time"]), v(p["voltage"])) for p in coarse["curve"]], "s2")
    plot.curve([(ms(p["time"]), v(p["voltage"])) for p in fine["curve"]], "s3")
    plot.curve([(ms(r["time"]), v(r["voltage"])) for r in rows], "s1 thick")
    plot.marker(ms(coarse["time_of_the_highest_voltage"]), v(coarse["highest_voltage"]))
    plot.label(ms(coarse["time_of_the_highest_voltage"]), v(coarse["highest_voltage"]), peaks[1], "start", dx=units(9), dy=size("small") * 0.2)
    plot.xaxis()
    plot.xticks([0, 1, 2, 3], ["0", "1", "2", "3 ms"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"exact: peak {exact:.1f} V", f"精确曲线：峰值 {exact:.1f} V")),
                ("line", "s3", T(f"steps of {names[0]}: {peaks[0]}", f"步长 {names[0]}：{peaks[0]}")),
                ("line", "s2", T(f"steps of {names[1]}: {peaks[1]}", f"步长 {names[1]}：{peaks[1]}"))])
    return fig


FIGURES = {
    "v1-trajectory": fig_trajectory,
    "v1-components": fig_components,
    "v1-field": fig_field,
    "v1-rest": fig_rest,
    "v1-stepping": fig_stepping,
}

INTERACTIVE = {
    "v1-eigenvalues": {
        "parameter": {"id": "load", "kind": "range", "label": lambda: T("Load resistance", "负载电阻")},
        "steps": [v(row["resistance"]) for row in lab()["against_load"]], "default": DEFAULT_LOAD,
        "frame": fig_eigen, "describe": eigen_step,
    },
}


def build() -> dict[str, str]:
    return kit.build(OUT, FIGURES, INTERACTIVE)


if __name__ == "__main__":
    kit.main(__doc__, OUT, FIGURES, INTERACTIVE, "scripts/build_state_space_figures.py")
