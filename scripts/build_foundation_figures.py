"""Draw the figures of the picture-first Foundations lessons as SVG, from the numbers their labs compute.

    rates-areas-and-first-order-equations           a1-*   labs/foundations/rates_and_areas.py
    capacitors-inductors-and-rc-rl-transients       a2-*   labs/foundations/storage_transients.py
    periodic-waveforms-average-rms-and-harmonics    a3-*   labs/foundations/periodic_waveforms.py
    phasors-impedance-and-ac-power                  a4-*   labs/foundations/phasors_ac_power.py

Every figure is written in English and Chinese, wide (720 px) and narrow (290 px), in the shared AIPE figure style
(scripts/figure_style.py). Original drawings: nothing here is traced or redrawn from a book, paper or website.

    python scripts/build_foundation_figures.py           write the figures
    python scripts/build_foundation_figures.py --check   fail if a committed figure differs from the drawing code
"""
from __future__ import annotations

import argparse
import functools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/foundations"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import periodic_waveforms as waves_lab  # noqa: E402
import phasors_ac_power as phasor_lab  # noqa: E402
import rates_and_areas as rates_lab  # noqa: E402
import storage_transients as storage_lab  # noqa: E402
import figure_style as lib  # noqa: E402
import interactive_figures as interactive  # noqa: E402
from figure_style import Figure, Plot, size, sym, units  # noqa: E402

OUT = "assets/foundations/storage-and-waveforms"
LANG = "en"
MINUS = "\u2212"
DEG = "\u00b0"
MU = "\u03bc"


def T(en: str, zh: str) -> str:
    return zh if LANG == "zh-CN" else en


def v(quantity: dict) -> float:
    return quantity["value"]


@functools.lru_cache(maxsize=None)
def rates() -> dict:
    return rates_lab.analyse()


@functools.lru_cache(maxsize=None)
def storage() -> dict:
    return storage_lab.analyse()


@functools.lru_cache(maxsize=None)
def waves() -> dict:
    return waves_lab.analyse()


@functools.lru_cache(maxsize=None)
def phasors() -> dict:
    return phasor_lab.analyse()


def signed(value: float, digits: int) -> str:
    """A number with its sign, the minus as a real minus sign."""
    return f"{value:+.{digits}f}".replace("-", MINUS)


def change(value: float, digits: int) -> str:
    """A change with its sign; without one where it rounds to zero."""
    return f"{0.0:.{digits}f}" if round(value, digits) == 0 else signed(value, digits)


def frame_height(lowest: float) -> float:
    """The height of a drawing area that ends with the tick labels under a plot whose lower edge is at `lowest`.

    A frame of an interactive figure keeps the height it declares, so the height is stated as the figure needs it
    in the edition that is drawn, not as an upper bound under which the canvas is fitted."""
    return lowest + size("small") * 1.25 + size("text") * 0.35 + units(6)


def unit(text: str, name: str) -> str:
    """A tick label with its unit; without it in the narrow edition where the two would not fit in the margin."""
    return text if lib.EDITION == "narrow" and len(text) + 1 + len(name) > 4 else f"{text} {name}"


def note_ideal(fig: Figure) -> None:
    fig.note(T("Ideal elements; a calculation, not a measurement.", "理想元件；计算结果，不是测量值。"))


# ----------------------------------------------------------------------------- lesson 1: rates and areas

def trapezoid_points() -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    rows = rates()["waveform"]["samples"]
    return ([(1e3 * v(r["time"]), v(r["current"])) for r in rows], [(1e3 * v(r["time"]), 1e3 * v(r["charge"])) for r in rows])


def ms_ticks(plot: Plot, values=(0, 4, 10, 12)) -> None:
    plot.xticks(list(values), [f"{x:g}" + (" ms" if k == len(values) - 1 else "") for k, x in enumerate(values)])


def fig_slope_and_area() -> Figure:
    w = rates()["waveform"]
    charge = 1e3 * v(w["charge"])
    fig = Figure(292, T("The slope of the lower curve is the upper one; the area under the upper curve is the lower one",
                        "下面曲线的斜率就是上面的曲线；上面曲线下方的面积就是下面的曲线"),
                 T("A current in amperes and the charge it has moved, in millicoulombs", "一个电流（安）和它累计输送的电荷（毫库）"),
                 T(f"Two curves over the same 12 milliseconds. Above, a current that rises in a straight line to 2 A, stays there and falls "
                   f"back to zero. Below, the charge that has passed so far: it curves upward while the current rises, climbs in a straight "
                   f"line while the current is constant, flattens as the current falls and ends at {charge:.0f} millicoulombs.",
                   f"同一段 12 毫秒内的两条曲线。上面是电流：沿直线升到 2 A，保持一段时间，再降回零。下面是到当前时刻为止流过的电荷："
                   f"电流上升时向上弯曲，电流恒定时沿直线上升，电流下降时逐渐变平，最终为 {charge:.0f} 毫库。"))
    current, total = trapezoid_points()
    top = Plot(fig, 40, 8, 380, 100, (0.0, 12.0), (0.0, 2.4))
    top.grid([1.0, 2.0], ["1", unit("2", "A")])
    top.area(current, "t1")
    top.curve(current, "s1 thick")
    top.xaxis()
    low = Plot(fig, 40, 138, 380, 110, (0.0, 12.0), (0.0, 20.0))
    low.grid([6.0, 12.0, 18.0], ["6", "12", unit("18", "mC")])
    low.curve(total, "s2 thick")
    low.xaxis()
    ms_ticks(low)
    for x in (4.0, 10.0):
        fig.line(top.px(x), top.y, top.px(x), low.y + low.h, "sec dot")
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("current: the rate at which charge passes", "电流：电荷流过的快慢")),
                ("line", "s2", T("charge: what has passed so far", "电荷：到目前为止流过的总量"))])
    return fig


def fig_slope() -> Figure:
    pieces = {p["name"]: p for p in rates()["waveform"]["pieces"]}
    up, down = v(pieces["rise"]["slope"]), v(pieces["fall"]["slope"])
    fig = Figure(214, T("A slope is a rise divided by the time it takes", "斜率就是变化量除以所用的时间"),
                 T("The same current; each slope read from a triangle", "同一个电流；每段的斜率由一个三角形读出"),
                 T(f"The current of Figure 1 with two triangles drawn on it. On the rise, 2 A in 4 milliseconds: a slope of {up:.0f} amperes "
                   f"per second. On the fall, 2 A in 2 milliseconds: {abs(down):.0f} amperes per second downward, twice as steep. On the "
                   f"flat top the slope is zero.",
                   f"图 1 中的电流，上面画了两个三角形。上升段 4 毫秒升高 2 A，斜率为 {up:.0f} A/s；下降段 2 毫秒下降 2 A，"
                   f"斜率为每秒下降 {abs(down):.0f} A，陡一倍；平顶段斜率为零。"))
    current, _ = trapezoid_points()
    plot = Plot(fig, 40, 10, 380, 150, (0.0, 12.0), (0.0, 2.6))
    plot.grid([1.0, 2.0], ["1", unit("2", "A")])
    plot.curve(current, "s1 thick")
    plot.xaxis()
    ms_ticks(plot)
    # The two triangles: run along the bottom, rise at the right (or left) side.
    for x0, x1, cls in ((0.0, 4.0, "s2"), (10.0, 12.0, "s3")):
        fig.line(plot.px(x0), plot.py(0.0), plot.px(x1), plot.py(0.0), cls + " thick")
        side = x1 if x0 == 0.0 else x0
        fig.line(plot.px(side), plot.py(0.0), plot.px(side), plot.py(2.0), cls + " thick")
    plot.label(2.0, 0.0, T("4 ms", "4 ms"), "middle", dy=-units(6))
    plot.label(4.0, 1.0, "2 A", "start", dx=units(6))
    plot.label(10.0, 1.0, "2 A", "end", dx=-units(6))
    plot.label(11.0, 0.0, T("2 ms", "2 ms"), "middle", dy=-units(6))
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T(f"rise: 2 A / 4 ms = {up:.0f} A/s", f"上升：2 A / 4 ms = {up:.0f} A/s")),
                ("line", "s3", T(f"fall: {MINUS}2 A / 2 ms = {MINUS}{abs(down):.0f} A/s", f"下降：{MINUS}2 A / 2 ms = {MINUS}{abs(down):.0f} A/s"))])
    return fig


def fig_area() -> Figure:
    w = rates()["waveform"]
    areas = [1e3 * v(p["area"]) for p in w["pieces"]]
    charge, average = 1e3 * v(w["charge"]), v(w["average"])
    fig = Figure(214, T(f"The area under the current is the charge: {charge:.0f} mC in three pieces",
                        f"电流曲线下方的面积就是电荷：三块合计 {charge:.0f} mC"),
                 T("Amperes times milliseconds are millicoulombs; the dashed line is the average current",
                   "安乘以毫秒就是毫库；虚线是电流的平均值"),
                 T(f"The current of Figure 1 with the area under it cut into a triangle of {areas[0]:.0f} millicoulombs, a rectangle of "
                   f"{areas[1]:.0f} and a triangle of {areas[2]:.0f}. Together {charge:.0f} millicoulombs. A dashed line at "
                   f"{average:.1f} A marks the constant current that would move the same charge in the same 12 milliseconds.",
                   f"图 1 中的电流，曲线下方的面积分成三块：{areas[0]:.0f} 毫库的三角形、{areas[1]:.0f} 毫库的矩形和 {areas[2]:.0f} 毫库的三角形，"
                   f"合计 {charge:.0f} 毫库。{average:.1f} A 处的虚线表示在同样的 12 毫秒内输送同样电荷的恒定电流。"))
    current, _ = trapezoid_points()
    plot = Plot(fig, 40, 10, 380, 150, (0.0, 12.0), (0.0, 2.6))
    plot.grid([1.0, 2.0], ["1", unit("2", "A")])
    plot.area([(0.0, 0.0), (4.0, 2.0)], "t2")
    plot.area([(4.0, 2.0), (10.0, 2.0)], "t1")
    plot.area([(10.0, 2.0), (12.0, 0.0)], "t2")
    plot.curve(current, "s1 thick")
    for x in (4.0, 10.0):
        fig.line(plot.px(x), plot.py(0.0), plot.px(x), plot.py(2.0), "sec thin")
    plot.xaxis()
    ms_ticks(plot)
    # In the narrow edition the last triangle is too small for a unit: there only the middle piece carries it, as on an axis.
    small = "" if lib.EDITION == "narrow" else " mC"
    plot.label(2.9, 0.45, f"{areas[0]:.0f}{small}", "middle")
    plot.label(7.0, 0.45, f"{areas[1]:.0f} mC", "middle")
    plot.label(10.75, 0.3, f"{areas[2]:.0f}{small}", "middle")
    plot.reference(average)
    plot.label(7.0, average, T(f"average {average:.1f} A", f"平均 {average:.1f} A"), "middle", dy=-units(5))
    return fig


def cooling_points() -> list[tuple[float, float]]:
    return [(v(r["time"]), v(r["value"])) for r in rates()["first_order"]["curve"]]


def fig_rate_proportional() -> Figure:
    f = rates()["first_order"]
    start, end, tau = v(rates()["inputs"]["start"]), v(rates()["inputs"]["end"]), v(rates()["inputs"]["time_constant"])
    fig = Figure(226, T("The farther from the end value, the faster it moves", "离终值越远，变化越快"),
                 T("A warm part cooling towards the surrounding air; short lines show the slope at three moments",
                   "一个温度较高的零件向周围空气的温度冷却；短线表示三个时刻的斜率"),
                 T(f"A temperature that starts at {start:.0f} degrees and falls towards {end:.0f} degrees. Short tangent lines at three "
                   f"moments show the slope: steep at the start, where the distance to the end value is {v(f['distance_at_start']):.0f} "
                   f"kelvin, and less and less steep as that distance shrinks.",
                   f"温度从 {start:.0f} °C 开始向 {end:.0f} °C 下降。三个时刻的短切线表示斜率：开始时离终值 {v(f['distance_at_start']):.0f} K，"
                   f"斜率最陡；随着距离缩小，斜率越来越缓。"))
    plot = Plot(fig, 40, 10, 380, 162, (0.0, 5 * tau), (15.0, 95.0))
    plot.grid([25.0, 50.0, 75.0, 90.0], ["25", "50", "75", unit("90", "°C")], zero=False)
    plot.curve(cooling_points(), "s1 thick")
    plot.reference(end, T(f"end value {end:.0f} °C", f"终值 {end:.0f} °C"), above=False)
    for t in (0.0, tau, 2.5 * tau):
        x = rates_lab.settle(t, start, end, tau)
        slope = -(x - end) / tau
        half = 0.42 * tau
        t0, t1 = max(t - half, 0.0), t + half
        fig.line(plot.px(t0), plot.py(x + slope * (t0 - t)), plot.px(t1), plot.py(x + slope * (t1 - t)), "s2 thick")
        plot.marker(t, x)
    plot.xaxis()
    plot.xticks([0, tau, 2 * tau, 3 * tau, 4 * tau, 5 * tau], ["0", f"{tau:.0f}", f"{2 * tau:.0f}", f"{3 * tau:.0f}", f"{4 * tau:.0f}", f"{5 * tau:.0f} s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("temperature", "温度")), ("line", "s2", T("its slope: the distance to the end value divided by the time constant",
                                                                          "斜率：到终值的距离除以时间常数"))])
    return fig


def fig_time_constant() -> Figure:
    f = rates()["first_order"]
    start, end, tau = v(rates()["inputs"]["start"]), v(rates()["inputs"]["end"]), v(rates()["inputs"]["time_constant"])
    one, three, five = v(f["after_one_time_constant"]), v(f["after_three_time_constants"]), v(f["after_five_time_constants"])
    share = 100 * v(f["share_covered_after_one_time_constant"])
    fig = Figure(226, T(f"After one time constant {share:.0f} % of the way is covered; after five it is as good as over",
                        f"经过一个时间常数走完全程的 {share:.0f} %；经过五个时间常数就基本结束"),
                 T(f"Time constant {tau:.0f} s; the dashed line is the slope at the start, continued",
                   f"时间常数 {tau:.0f} s；虚线是起始斜率的延长线"),
                 T(f"The cooling curve from {start:.0f} to {end:.0f} degrees. A straight dashed line continues the slope of the first "
                   f"instant and reaches the end value after one time constant, {tau:.0f} seconds. The curve itself is then at "
                   f"{one:.1f} degrees, after three time constants at {three:.1f} and after five at {five:.1f} degrees.",
                   f"从 {start:.0f} °C 到 {end:.0f} °C 的冷却曲线。一条虚线把起始时刻的斜率延长，经过一个时间常数（{tau:.0f} s）到达终值；"
                   f"此时曲线本身在 {one:.1f} °C，三个时间常数后为 {three:.1f} °C，五个时间常数后为 {five:.1f} °C。"))
    plot = Plot(fig, 40, 10, 380, 162, (0.0, 5 * tau), (15.0, 95.0))
    plot.grid([25.0, 50.0, 75.0, 90.0], ["25", "50", "75", unit("90", "°C")], zero=False)
    fig.line(plot.px(0.0), plot.py(start), plot.px(tau), plot.py(end), "sec dash")
    fig.line(plot.px(tau), plot.py(end), plot.px(tau), plot.py(one), "sec dot")
    plot.curve(cooling_points(), "s1 thick")
    for k, value in ((1, one), (3, three), (5, five)):
        plot.marker(k * tau, value)
    plot.label(tau, one, f"{one:.1f} °C", "start", dx=units(8), dy=-units(4))
    plot.label(3 * tau, three, f"{three:.1f} °C", "middle", dy=-units(9))
    plot.label(5 * tau, five, f"{five:.1f} °C", "end", dy=-units(9))
    plot.xaxis()
    plot.xticks([0, tau, 3 * tau, 5 * tau], ["0", f"{tau:.0f}", f"{3 * tau:.0f}", f"{5 * tau:.0f} s"])
    return fig


def stepping_row(count: int) -> dict:
    return {round(v(row["steps"])): row for row in rates()["first_order"]["stepped"]["against_step_count"]}[count]


def fig_stepping(count: int = 10) -> Figure:
    """The stepped solution with `count` steps over one time constant; one frame of the interactive figure."""
    f, row = rates()["first_order"], stepping_row(count)
    start, end, tau = v(rates()["inputs"]["start"]), v(rates()["inputs"]["end"]), v(rates()["inputs"]["time_constant"])
    reached, error, exact, step = v(row["value"]), v(row["error"]), v(f["after_one_time_constant"]), v(row["step"])
    fig = Figure(frame_height(10 + 162), T("The equation is a recipe: move by rate times step, then look again", "这个方程就是一套做法：按“斜率 × 步长”走一步，再重新看"),
                 T(f"{count} steps of {step:g} s against the exact curve, over one time constant",
                   f"每步 {step:g} s、共 {count} 步的结果与精确曲线的对比，时间为一个时间常数"),
                 T(f"The first {tau:.0f} seconds of the cooling. A smooth curve is the exact solution. A chain of {count} straight pieces "
                   f"follows it downward, below it: each piece keeps the slope found at its beginning. After {count} steps the "
                   f"chain is at {reached:.1f} degrees, the exact curve at {exact:.1f}.",
                   f"冷却过程的前 {tau:.0f} 秒。光滑曲线是精确解；由 {count} 段直线连成的折线跟着它下降，位于它的下方，每一段都保持该段起点处的斜率。"
                   f"{count} 步之后折线在 {reached:.1f} °C，精确曲线在 {exact:.1f} °C。"), fixed=True)
    plot = Plot(fig, 40, 10, 380, 162, (0.0, tau), (40.0, 95.0))
    plot.grid([50.0, 70.0, 90.0], ["50", "70", unit("90", "°C")], zero=False)
    plot.curve([(tau * k / 60, rates_lab.settle(tau * k / 60, start, end, tau)) for k in range(61)], "s1 thick")
    points, x = [(0.0, start)], start
    for k in range(count):
        x += -(x - end) / tau * step
        points.append((step * (k + 1), x))
    plot.curve(points, "s2")
    if count <= 20:  # a dot where the slope is looked up again; beyond twenty they would run into one another
        for t, value in points:
            fig.disc(plot.px(t), plot.py(value), units(2.6), "s2f")
    plot.xaxis()
    plot.xticks([0, tau / 2, tau], ["0", f"{tau / 2:.0f}", f"{tau:.0f} s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"exact: {exact:.1f} °C at the end", f"精确解：末端 {exact:.1f} °C")),
                ("line", "s2", T(f"{count} steps: {reached:.1f} °C, off by {signed(error, 1)} K", f"{count} 步：{reached:.1f} °C，偏差 {signed(error, 1)} K"))])
    return fig


def stepping_step(count: int) -> dict:
    f, row = rates()["first_order"], stepping_row(count)
    reached, error, exact, step = v(row["value"]), v(row["error"]), v(f["after_one_time_constant"]), v(row["step"])
    return {
        "number": count,
        "value": both(lambda: T(f"{count} steps", f"{count} 步")),
        "alt": both(lambda: T(f"{count} steps of {step:g} seconds: the chain of straight pieces ends at {reached:.1f} degrees, the exact curve "
                              f"at {exact:.1f}; the chain is {abs(error):.1f} kelvin too low.",
                              f"每步 {step:g} 秒、共 {count} 步：折线的末端在 {reached:.1f} °C，精确曲线在 {exact:.1f} °C，折线低了 {abs(error):.1f} K。")),
        "readouts": [
            {"label": both(lambda: T("Stepped", "逐步计算")), "value": both(lambda: f"{reached:.1f} °C")},
            {"label": both(lambda: T("Exact", "精确解")), "value": both(lambda: f"{exact:.1f} °C")},
            {"label": both(lambda: T("Off by", "偏差")), "value": both(lambda: f"{signed(error, 1)} K")},
        ],
    }


# ----------------------------------------------------------------------------- lesson 2: storage elements

def fig_duals() -> Figure:
    s = storage()
    fig = Figure(206, T("A capacitor turns current into a slope of voltage; an inductor turns voltage into a slope of current",
                        "电容把电流变成电压的斜率；电感把电压变成电流的斜率"),
                 T("The same picture twice, with voltage and current exchanged", "同一幅图画了两次，只是电压和电流互换"),
                 T("Two panels. Left, a capacitor: a constant current flows in and its voltage rises in a straight line. Right, an "
                   "inductor: a constant voltage is applied and its current rises in a straight line. In each panel the driving quantity "
                   "is a flat line and the stored quantity a ramp.",
                   "两幅小图。左边是电容：流入恒定电流，电压沿直线上升。右边是电感：加上恒定电压，电流沿直线上升。"
                   "每幅图中，驱动量是一条水平线，被储存的量是一条斜线。"))
    for k, (x0, drive, stored, name, law) in enumerate((
            (18.0, sym("i"), sym("v"), T("capacitor", "电容"), f'{sym("i")} = {sym("C")}\u00b7d{sym("v")}/d{sym("t")}'),
            (236.0, sym("v"), sym("i"), T("inductor", "电感"), f'{sym("v")} = {sym("L")}\u00b7d{sym("i")}/d{sym("t")}'))):
        plot = Plot(fig, x0, 34, 186, 118, (0.0, 1.0), (0.0, 1.0))
        fig.rect(x0, 34, 186, 118, "neutral f", 4)
        plot.curve([(0.08, 0.3), (0.92, 0.3)], "s2 thick")
        plot.curve([(0.08, 0.08), (0.92, 0.9)], "s1 thick")
        plot.label(0.92, 0.3, drive, "end", dy=-units(6))
        plot.label(0.86, 0.9, stored, "end", dy=units(2))
        fig.text(x0 + 93, 22, name, "", "middle")
        fig.text(x0 + 93, 172, law, "", "middle", raw=True)
    fig.cursor = size("small") * 0.6
    fig.legend([("line", "s2", T("what is applied, held constant", "所加的量，保持恒定")), ("line", "s1", T("the quantity that cannot jump: it ramps", "不能跳变的量：沿斜线变化"))])
    return fig


def fig_capacitor() -> Figure:
    s = storage()
    current, c = v(s["inputs"]["current"]), v(s["inputs"]["capacitance"])
    rise = v(s["capacitor"]["rise_in_one_millisecond"])
    fig = Figure(230, T(f"{current:g} A into {1e6 * c:.0f} {MU}F: the voltage rises by {rise:.0f} V every millisecond",
                        f"{current:g} A 流入 {1e6 * c:.0f} {MU}F：电压每毫秒升高 {rise:.0f} V"),
                 T("The current is switched on at 0.5 ms and off at 1.5 ms", "电流在 0.5 ms 接通，在 1.5 ms 断开"),
                 T(f"Two curves over 2 milliseconds. The current is zero, then {current:g} A for one millisecond, then zero again. The "
                   f"voltage of the capacitor stays where it was, rises in a straight line by {rise:.0f} V while the current flows, and "
                   f"stays at its new value afterwards. The voltage has no jump anywhere.",
                   f"2 毫秒内的两条曲线。电流先为零，随后 1 毫秒内为 {current:g} A，然后又回到零。电容电压先保持不变，"
                   f"电流流过期间沿直线升高 {rise:.0f} V，之后停在新的数值上。电压在任何时刻都没有跳变。"))
    top = Plot(fig, 40, 8, 380, 64, (0.0, 2.0), (0.0, 0.7))
    top.grid([0.5], [unit("0.5", "A")])
    top.steps([(0.0, 0.0), (0.5, current), (1.5, 0.0), (2.0, 0.0)], "s2 thick")
    top.xaxis()
    low = Plot(fig, 40, 100, 380, 92, (0.0, 2.0), (0.0, 6.5))
    low.grid([2.5, 5.0], ["2.5", unit("5", "V")])
    low.curve([(0.0, 0.0), (0.5, 0.0), (1.5, rise), (2.0, rise)], "s1 thick")
    low.xaxis()
    low.xticks([0, 0.5, 1.5, 2.0], ["0", "0.5", "1.5", "2 ms"])
    for x in (0.5, 1.5):
        fig.line(top.px(x), top.y, top.px(x), low.y + low.h, "sec dot")
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T("current into the capacitor", "流入电容的电流")), ("line", "s1", T("voltage of the capacitor", "电容电压"))])
    return fig


def fig_inductor() -> Figure:
    s = storage()
    volt, l = v(s["inputs"]["voltage"]), v(s["inputs"]["inductance"])
    rise = v(s["inductor"]["rise_in_the_positive_part"])
    slope = v(s["inductor"]["slope_for_the_voltage"]) / 1e6
    fig = Figure(230, T(f"{volt:.0f} V across {1e6 * l:.0f} {MU}H: the current rises by {slope:.2f} A every microsecond",
                        f"{1e6 * l:.0f} {MU}H 两端加 {volt:.0f} V：电流每微秒上升 {slope:.2f} A"),
                 T("The voltage is reversed after 5 microseconds", "5 微秒后电压反向"),
                 T(f"Two curves over 10 microseconds. The voltage across the inductor is plus {volt:.0f} V for 5 microseconds and minus "
                   f"{volt:.0f} V for the next 5. The current rises in a straight line by {rise:.1f} A and falls back by the same amount. "
                   f"The current has no jump where the voltage jumps.",
                   f"10 微秒内的两条曲线。电感两端的电压前 5 微秒为 +{volt:.0f} V，后 5 微秒为 {MINUS}{volt:.0f} V。电流沿直线上升 {rise:.1f} A，"
                   f"再下降同样的数值。电压跳变的地方，电流没有跳变。"))
    top = Plot(fig, 40, 8, 380, 74, (0.0, 10.0), (-15.0, 15.0))
    top.grid([-12.0, 12.0], [f"{MINUS}12", unit("12", "V")])
    top.steps([(0.0, volt), (5.0, -volt), (10.0, -volt)], "s2 thick")
    low = Plot(fig, 40, 110, 380, 82, (0.0, 10.0), (0.0, 0.5))
    low.grid([0.2, 0.4], ["0.2", unit("0.4", "A")])
    low.curve([(0.0, 0.0), (5.0, rise), (10.0, 0.0)], "s1 thick")
    low.xaxis()
    low.xticks([0, 5, 10], ["0", "5", f"10 {MU}s"])
    fig.line(top.px(5.0), top.y, top.px(5.0), low.y + low.h, "sec dot")
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T("voltage across the inductor", "电感两端的电压")),
                ("line", "s1", T("change of its current", "电感电流的变化量"))])
    return fig


def fig_rc_step() -> Figure:
    s = storage()["rc_step"]
    tau, volt = 1e3 * v(s["time_constant"]), v(storage()["inputs"]["voltage"])
    one, start = v(s["after_one_time_constant"]), v(s["current_at_start"])
    fig = Figure(232, T(f"With a resistor the capacitor settles with the time constant RC = {tau:.2f} ms",
                        f"串入电阻后，电容按时间常数 RC = {tau:.2f} ms 趋于稳定"),
                 T(f"{volt:.0f} V switched on to 4.8 \u03a9 in series with 100 {MU}F", f"{volt:.0f} V 接到 4.8 \u03a9 与 100 {MU}F 的串联电路上"),
                 T(f"Two curves over 2.4 milliseconds, which is five time constants. The capacitor voltage rises from zero, steeply at "
                   f"first, and levels off towards {volt:.0f} V; after one time constant it is at {one:.2f} V. The current starts at "
                   f"{start:.1f} A, the value the resistor alone would take, and decays to zero along the same kind of curve.",
                   f"2.4 毫秒（五个时间常数）内的两条曲线。电容电压从零开始上升，起初很陡，然后趋近 {volt:.0f} V；经过一个时间常数时为 {one:.2f} V。"
                   f"电流从 {start:.1f} A 开始（只有电阻时的电流），沿同类曲线衰减到零。"))
    rows = s["curve"]
    plot = Plot(fig, 40, 10, 380, 158, (0.0, 5 * tau), (0.0, 13.5))
    plot.grid([4.0, 8.0, 12.0], ["4", "8", unit("12", "V")])
    plot.curve([(1e3 * v(r["time"]), v(r["voltage"])) for r in rows], "s1 thick")
    plot.curve([(1e3 * v(r["time"]), v(r["current"]) * volt / start) for r in rows], "s2")
    fig.line(plot.px(tau), plot.py(0.0), plot.px(tau), plot.py(one), "sec dot")
    plot.marker(tau, one)
    plot.label(tau, one, f"{one:.2f} V", "start", dx=units(8), dy=units(10))
    plot.xaxis()
    plot.xticks([0, tau, 5 * tau], ["0", f"{tau:.2f}", f"{5 * tau:.1f} ms"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("capacitor voltage", "电容电压")),
                ("line", "s2", T(f"current, from {start:.1f} A to zero (own scale)", f"电流，从 {start:.1f} A 降到零（另一刻度）"))])
    note_ideal(fig)
    return fig


def fig_rl_step() -> Figure:
    s = storage()["rl_step"]
    tau, volt = 1e6 * v(s["time_constant"]), v(storage()["inputs"]["voltage"])
    one, final = v(s["after_one_time_constant"]), v(s["final_current"])
    fig = Figure(232, T(f"With a resistor the inductor settles with the time constant L/R = {tau:.2f} {MU}s",
                        f"串入电阻后，电感按时间常数 L/R = {tau:.2f} {MU}s 趋于稳定"),
                 T(f"{volt:.0f} V switched on to 4.8 \u03a9 in series with 150 {MU}H", f"{volt:.0f} V 接到 4.8 \u03a9 与 150 {MU}H 的串联电路上"),
                 T(f"Two curves over five time constants. The current rises from zero and levels off towards {final:.1f} A, the value "
                   f"the resistor alone allows; after one time constant it is at {one:.2f} A. The voltage across the inductor starts at "
                   f"the full {volt:.0f} V and decays to zero.",
                   f"五个时间常数内的两条曲线。电流从零开始上升，趋近 {final:.1f} A（只由电阻决定的数值）；经过一个时间常数时为 {one:.2f} A。"
                   f"电感两端的电压从全部 {volt:.0f} V 开始，衰减到零。"))
    rows = s["curve"]
    plot = Plot(fig, 40, 10, 380, 158, (0.0, 5 * tau), (0.0, 2.8))
    plot.grid([1.0, 2.0, 2.5], ["1", "2", unit("2.5", "A")])
    plot.curve([(1e6 * v(r["time"]), v(r["current"])) for r in rows], "s1 thick")
    plot.curve([(1e6 * v(r["time"]), v(r["inductor_voltage"]) * final / volt) for r in rows], "s2")
    fig.line(plot.px(tau), plot.py(0.0), plot.px(tau), plot.py(one), "sec dot")
    plot.marker(tau, one)
    plot.label(tau, one, f"{one:.2f} A", "start", dx=units(8), dy=units(10))
    plot.xaxis()
    plot.xticks([0, tau, 5 * tau], ["0", f"{tau:.2f}", f"{5 * tau:.2f} {MU}s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("inductor current", "电感电流")),
                ("line", "s2", T(f"inductor voltage, from {volt:.0f} V to zero (own scale)", f"电感电压，从 {volt:.0f} V 降到零（另一刻度）"))])
    note_ideal(fig)
    return fig


def balance_row(share: float) -> dict:
    return next(r for r in storage()["balance"]["against_positive_share"] if abs(v(r["positive_share"]) - share) < 1e-9)


def balance_numbers(share: float) -> dict:
    """What a frame of the balance figure says of one positive share, formatted once for the picture and the manifest."""
    row = balance_row(share)
    return {
        "on": f'{1e6 * v(row["positive_duration"]):g}', "off": f'{1e6 * v(row["negative_duration"]):g}',
        "positive": f'{signed(1e6 * v(row["positive_volt_seconds"]), 0)} {MU}V\u00b7s',
        "negative": f'{signed(1e6 * v(row["negative_volt_seconds"]), 0)} {MU}V\u00b7s',
        "change": f'{change(v(row["change_of_current_per_period"]), 2)} A',
        "size": f'{abs(v(row["change_of_current_per_period"])):.2f}',
        "sign": 0 if row["periodic"] else (1 if v(row["change_of_current_per_period"]) > 0 else -1),
    }


def fig_balance(share: float = 0.6) -> Figure:
    """The balanced case at the left and, at the right, the case with the given positive share; one frame of the interactive figure."""
    even, odd, say = balance_row(0.5), balance_row(share), balance_numbers(share)
    volt, period = v(storage()["inputs"]["voltage"]), v(storage()["inputs"]["period"])
    ripple = v(even["rise_in_the_positive_part"])
    right = {
        1: T(f"Right: the positive part lasts {say['on']} of the 10 microseconds; its area is larger, and the current ends each period "
             f"{say['size']} A higher than it began.",
             f"右边：正电压在 10 微秒中占 {say['on']} 微秒，面积更大，每个周期结束时电流比开始时高 {say['size']} A。"),
        -1: T(f"Right: the positive part lasts {say['on']} of the 10 microseconds; its area is smaller, and the current ends each period "
              f"{say['size']} A lower than it began.",
              f"右边：正电压在 10 微秒中占 {say['on']} 微秒，面积更小，每个周期结束时电流比开始时低 {say['size']} A。"),
        0: T("Right: the same case once more; the areas are equal and the current returns to its starting value.",
             "右边：还是同一种情况，两块面积相等，电流回到起点。"),
    }[say["sign"]]
    low_y, low_h = 94.0, 140.0
    fig = Figure(frame_height(low_y + low_h),
                 T("The current repeats only if the positive and negative volt-seconds cancel",
                   "只有正负伏秒相互抵消，电流才会周而复始"),
                 T(f"\u00b1{volt:.0f} V on 150 {MU}H, over three periods of 10 {MU}s; left equal parts, right {say['on']} {MU}s against {say['off']} {MU}s",
                   f"150 {MU}H 上加 \u00b1{volt:.0f} V，三个 10 {MU}s 的周期；左边正负各半，右边为 {say['on']} {MU}s 对 {say['off']} {MU}s"),
                 T(f"Two cases side by side, each with the inductor voltage above and its current below. Left: the voltage is positive "
                   f"for half of each period and negative for the other half; the two shaded areas are equal and the current is a "
                   f"triangle of {ripple:.1f} A that returns to its starting value every period. ",
                   f"并排的两种情况，上面是电感电压，下面是电感电流。左边：每个周期电压一半时间为正、一半时间为负，两块阴影面积相等，"
                   f"电流是 {ripple:.1f} A 的三角波，每个周期回到起点。") + right, fixed=True)
    for x0, row in ((40.0, even), (240.0, odd)):
        width, part = 176.0, v(row["positive_share"])
        top = Plot(fig, x0, 8, width, 70, (0.0, 3.0), (-15.0, 15.0))
        if x0 == 40.0:
            top.grid([-12.0, 12.0], [f"{MINUS}12", unit("12", "V")])
        else:
            top.grid([-12.0, 12.0], None)
        # One scale for every positive share: the current of the largest and of the smallest share stays inside it.
        low = Plot(fig, x0, low_y, width, low_h, (0.0, 3.0), (-1.2, 1.3))
        low.grid([-1.2, -0.8, -0.4, 0.4, 0.8, 1.2], [None, f"{MINUS}0.8", None, "0.4", unit("0.8", "A"), None] if x0 == 40.0 else None)
        steps = []
        for k in range(3):
            top.area([(k, volt), (k + part, volt)], "t1")
            top.area([(k + part, -volt), (k + 1, -volt)], "t2")
            steps += [(k, volt), (k + part, -volt)]
        top.steps(steps + [(3.0, -volt)], "s2 thick")
        low.curve([(v(turn["time"]) / period, v(turn["change_of_current"])) for turn in row["current_at_every_turn"]], "s1 thick")
        low.xticks([0, 1, 2, 3], ["0", "T", "2T", "3T"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T("inductor voltage", "电感电压")), ("line", "s1", T("change of the inductor current, in A", "电感电流的变化量（A）")),
                ("box", "t1", T("positive volt-seconds", "正伏秒")), ("box", "t2", T("negative volt-seconds", "负伏秒"))])
    fig.note(T(f"Right: {say['positive']} and {say['negative']} in each period; the current changes by {say['change']} per period.",
               f"右边：每个周期 {say['positive']} 和 {say['negative']}；电流每个周期变化 {say['change']}。"))
    return fig


def balance_step(share: float) -> dict:
    say = balance_numbers(share)
    plus, minus = say["positive"].split(" ")[0], say["negative"].split(" ")[0]
    alt = {
        1: lambda: T(f"Left, equal parts and a current that repeats. Right, positive voltage for {say['on']} of the 10 microseconds: {plus} and "
                     f"{minus} microvolt-seconds do not cancel, and the current ends each period {say['size']} A higher than it began.",
                     f"左边正负各半，电流周而复始。右边正电压在 10 微秒中占 {say['on']} 微秒：{plus} 和 {minus} 微伏秒不能抵消，"
                     f"每个周期结束时电流比开始时高 {say['size']} A。"),
        -1: lambda: T(f"Left, equal parts and a current that repeats. Right, positive voltage for {say['on']} of the 10 microseconds: {plus} and "
                      f"{minus} microvolt-seconds do not cancel, and the current ends each period {say['size']} A lower than it began.",
                      f"左边正负各半，电流周而复始。右边正电压在 10 微秒中占 {say['on']} 微秒：{plus} 和 {minus} 微伏秒不能抵消，"
                      f"每个周期结束时电流比开始时低 {say['size']} A。"),
        0: lambda: T(f"Left and right show the same case: positive voltage for {say['on']} of the 10 microseconds, {plus} and {minus} "
                     f"microvolt-seconds cancel, and the current returns to its starting value every period.",
                     f"左右是同一种情况：正电压在 10 微秒中占 {say['on']} 微秒，{plus} 和 {minus} 微伏秒相互抵消，电流每个周期都回到起始值。"),
    }[say["sign"]]
    return {
        "number": share,
        "value": both(lambda: f"{100 * share:.0f} %"),
        "alt": both(alt),
        "readouts": [
            {"label": both(lambda: T("Positive volt-seconds", "正伏秒")), "value": both(lambda: say["positive"])},
            {"label": both(lambda: T("Negative volt-seconds", "负伏秒")), "value": both(lambda: say["negative"])},
            {"label": both(lambda: T("Current per period", "每周期电流变化")), "value": both(lambda: say["change"])},
        ],
    }


# ----------------------------------------------------------------------------- lesson 3: periodic waveforms

def rectangle_steps(high: float, duty: float, periods: int, period: float = 10.0) -> list[tuple[float, float]]:
    points = []
    for k in range(periods):
        points += [(k * period, high), ((k + duty) * period, 0.0)]
    return points + [(periods * period, 0.0)]


def us_ticks(plot: Plot, values=(0, 5, 10, 15, 20)) -> None:
    plot.xticks(list(values), [f"{x:g}" + (f" {MU}s" if k == len(values) - 1 else "") for k, x in enumerate(values)])


def fig_three_numbers() -> Figure:
    r = waves()["rectangle"]
    high, avg, rms = v(waves()["inputs"]["high"]), v(r["average"]), v(r["rms"])
    fig = Figure(226, T(f"One waveform, two different numbers: average {avg:.0f} V, RMS value {rms:.2f} V",
                        f"同一个波形，两个不同的数：平均值 {avg:.0f} V，有效值 {rms:.2f} V"),
                 T(f"A voltage that is {high:.0f} V for half of each 10 {MU}s period and zero for the rest",
                   f"每个 10 {MU}s 的周期中一半时间为 {high:.0f} V、其余时间为零的电压"),
                 T(f"A rectangular voltage over two periods: {high:.0f} V for 5 microseconds, zero for 5 microseconds. Two horizontal "
                   f"lines are drawn across it. The lower one, at {avg:.0f} V, is its average. The upper one, at {rms:.2f} V, is its RMS "
                   f"value, the constant voltage that would heat a resistor equally.",
                   f"两个周期内的矩形电压：5 微秒为 {high:.0f} V，5 微秒为零。图上画了两条水平线：下面一条在 {avg:.0f} V，是平均值；"
                   f"上面一条在 {rms:.2f} V，是有效值，即在电阻上产生同样热量的恒定电压。"))
    plot = Plot(fig, 40, 10, 380, 158, (0.0, 20.0), (0.0, 27.0))
    plot.grid([12.0, 24.0], ["12", unit("24", "V")])
    plot.steps(rectangle_steps(high, 0.5, 2), "s1 thick")
    fig.line(plot.x, plot.py(avg), plot.x + plot.w, plot.py(avg), "s2 dash thick")
    fig.line(plot.x, plot.py(rms), plot.x + plot.w, plot.py(rms), "s3 dash thick")
    plot.xaxis()
    us_ticks(plot)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("the voltage", "电压波形")), ("dash", "s2", T(f"average {avg:.0f} V", f"平均值 {avg:.0f} V")),
                ("dash", "s3", T(f"RMS value {rms:.2f} V", f"有效值 {rms:.2f} V"))])
    return fig


def fig_average() -> Figure:
    r = waves()["rectangle"]
    high, avg = v(waves()["inputs"]["high"]), v(r["average"])
    fig = Figure(214, T("The average levels the waveform: what stands above it fills what is missing below",
                        "平均值把波形抹平：高出的部分正好填满缺少的部分"),
                 T(f"Area over one period divided by the period: {high:.0f} V \u00d7 5 {MU}s / 10 {MU}s = {avg:.0f} V",
                   f"一个周期内的面积除以周期：{high:.0f} V \u00d7 5 {MU}s / 10 {MU}s = {avg:.0f} V"),
                 T(f"The rectangular voltage over two periods with its average at {avg:.0f} V. The part of each pulse above the average "
                   f"is shaded in one colour, the empty space below the average in the gaps between pulses in another. The two shaded "
                   f"areas are equal.",
                   f"两个周期内的矩形电压及其 {avg:.0f} V 的平均值。每个脉冲高出平均值的部分用一种颜色表示，"
                   f"脉冲之间低于平均值的空缺用另一种颜色表示。两块阴影面积相等。"))
    plot = Plot(fig, 40, 10, 380, 150, (0.0, 20.0), (0.0, 27.0))
    plot.grid([12.0, 24.0], ["12", unit("24", "V")])
    for k in range(2):
        plot.area([(10 * k, high), (10 * k + 5, high)], "t1", base=avg)
        plot.area([(10 * k + 5, avg), (10 * k + 10, avg)], "t2", base=0.0)
    plot.steps(rectangle_steps(high, 0.5, 2), "s1 thick")
    fig.line(plot.x, plot.py(avg), plot.x + plot.w, plot.py(avg), "s2 dash thick")
    plot.xaxis()
    us_ticks(plot)
    fig.cursor = size("small") * 0.8
    fig.legend([("box", "t1", T("above the average", "高出平均值的部分")), ("box", "t2", T("missing below it: the same area", "低于平均值的空缺：面积相同"))])
    return fig


def fig_rms() -> Figure:
    r = waves()["rectangle"]
    high, rms = v(waves()["inputs"]["high"]), v(r["rms"])
    fig = Figure(252, T("RMS: square the waveform, take the average, take the root", "有效值：先平方，再取平均，最后开方"),
                 T("Heat in a resistor follows the voltage squared, so the squares are averaged, not the voltages",
                   "电阻上的发热与电压的平方成正比，所以取平均的是平方，而不是电压本身"),
                 T(f"Two curves over two periods. Above, the rectangular voltage between zero and {high:.0f} V. Below, its square, "
                   f"between zero and {high * high:.0f} volts squared, with a dashed line at its average of {high * high / 2:.0f}. The root "
                   f"of that average is {rms:.2f} V.",
                   f"两个周期内的两条曲线。上面是 0 到 {high:.0f} V 之间的矩形电压。下面是它的平方，在 0 到 {high * high:.0f} V² 之间，"
                   f"虚线是平方的平均值 {high * high / 2:.0f} V²。这个平均值的平方根是 {rms:.2f} V。"))
    top = Plot(fig, 40, 8, 380, 70, (0.0, 20.0), (0.0, 27.0))
    top.grid([24.0], [unit("24", "V")])
    top.steps(rectangle_steps(high, 0.5, 2), "s1 thick")
    top.xaxis()
    low = Plot(fig, 40, 108, 380, 100, (0.0, 20.0), (0.0, 650.0))
    low.grid([288.0, 576.0], ["288", unit("576", "V²")])
    for k in range(2):
        low.area([(10 * k, 576.0), (10 * k + 5, 576.0)], "t1")
    low.steps(rectangle_steps(high * high, 0.5, 2), "s1 thick")
    fig.line(low.x, low.py(288.0), low.x + low.w, low.py(288.0), "s3 dash thick")
    low.xaxis()
    us_ticks(low)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("voltage in V, and below it the voltage squared in V²", "电压（V），下面是电压的平方（V²）")),
                ("dash", "s3", T(f"average of the square; its root is {rms:.2f} V", f"平方的平均值；其平方根为 {rms:.2f} V"))])
    return fig


def fig_ripple() -> Figure:
    c = waves()["current"]
    dc, ripple = v(waves()["inputs"]["dc_current"]), v(waves()["inputs"]["ripple_peak_to_peak"])
    rms, gated_avg, gated_rms = v(c["rms"]), v(c["while_the_rectangle_is_high"]["average"]), v(c["while_the_rectangle_is_high"]["rms"])
    fig = Figure(262, T("A small ripple barely changes the RMS value; chopping the current changes it a lot",
                        "小的纹波几乎不改变有效值；把电流斩成一段一段则会大大改变它"),
                 T(f"Above: {dc:.1f} A with {ripple:.1f} A of ripple. Below: the same current, flowing only half of the time",
                   f"上：{dc:.1f} A 叠加 {ripple:.1f} A 的纹波。下：同一个电流，但只在一半时间里流通"),
                 T(f"Two currents over two periods. Above, a current of {dc:.1f} A with a triangular ripple of {ripple:.1f} A peak to "
                   f"peak: its average is {dc:.1f} A and its RMS value {rms:.3f} A, nearly the same. Below, that current reaches a switch "
                   f"only during the first half of each period: its average is {gated_avg:.2f} A and its RMS value {gated_rms:.2f} A.",
                   f"两个周期内的两个电流。上面是 {dc:.1f} A 叠加峰峰值 {ripple:.1f} A 的三角纹波：平均值 {dc:.1f} A，有效值 {rms:.3f} A，几乎相同。"
                   f"下面是这个电流只在每个周期的前一半流过某个开关：平均值 {gated_avg:.2f} A，有效值 {gated_rms:.2f} A。"))
    tri = []
    for k in range(2):
        tri += [(10 * k, dc - ripple / 2), (10 * k + 5, dc + ripple / 2)]
    tri.append((20.0, dc - ripple / 2))
    top = Plot(fig, 40, 8, 380, 86, (0.0, 20.0), (0.0, 3.2))
    top.grid([1.25, 2.5], ["1.25", unit("2.5", "A")])
    top.curve(tri, "s1 thick")
    top.xaxis()
    low = Plot(fig, 40, 124, 380, 86, (0.0, 20.0), (0.0, 3.2))
    low.grid([1.25, 2.5], ["1.25", unit("2.5", "A")])
    for k in range(2):
        piece = [(10 * k, dc - ripple / 2), (10 * k + 5, dc + ripple / 2)]
        low.area(piece, "t1")
        low.curve([(10 * k, 0.0)] + piece + [(10 * k + 5, 0.0), (10 * k + 10, 0.0)], "s1 thick")
    fig.line(low.x, low.py(gated_avg), low.x + low.w, low.py(gated_avg), "s2 dash thick")
    fig.line(low.x, low.py(gated_rms), low.x + low.w, low.py(gated_rms), "s3 dash thick")
    low.xaxis()
    us_ticks(low)
    fig.cursor = size("small") * 0.8
    fig.legend([("dash", "s2", T(f"average of the chopped current: {gated_avg:.2f} A", f"斩波后电流的平均值：{gated_avg:.2f} A")),
                ("dash", "s3", T(f"its RMS value: {gated_rms:.2f} A", f"其有效值：{gated_rms:.2f} A"))])
    return fig


def fig_harmonic_sum() -> Figure:
    rows = waves()["rectangle"]["harmonics"]
    peaks = {row["order"]: v(row["peak"]) for row in rows}
    fig = Figure(226, T("A square wave (duty cycle 50 %) is a sum of sines: the fundamental and its odd multiples",
                        "方波（占空比 50 %）是若干正弦波之和：基波和它的奇次谐波"),
                 T("The alternating part of the voltage (\u00b112 V) and the sums of its first harmonics",
                   "电压的交流部分（\u00b112 V），以及它前几次谐波叠加的结果"),
                 T(f"One period of a square wave between plus and minus 12 V, with three smooth curves laid over it. The first is a "
                   f"single sine with a peak of {peaks[1]:.1f} V, higher than the square wave itself. The second adds the third harmonic, "
                   f"the third adds the fifth as well; each addition steepens the edges and flattens the top.",
                   f"\u00b112 V 方波的一个周期，上面叠画了三条光滑曲线。第一条是峰值 {peaks[1]:.1f} V 的单个正弦波，比方波本身还高；"
                   f"第二条加上 3 次谐波，第三条再加上 5 次谐波。每加一项，边沿就更陡、顶部就更平。"))
    plot = Plot(fig, 40, 10, 380, 160, (0.0, 10.0), (-19.0, 19.0))
    plot.grid([-12.0, 12.0], [f"{MINUS}12", unit("12", "V")])
    plot.steps([(0.0, 12.0), (5.0, -12.0), (10.0, -12.0)], "sec")
    for orders, cls in (((1,), "s1 thick"), ((1, 3), "s2"), ((1, 3, 5), "s3")):
        plot.curve([(10 * k / 240, sum(peaks[n] * math.sin(2 * math.pi * n * k / 240) for n in orders)) for k in range(241)], cls)
    plot.xticks([0, 5, 10], ["0", "5", f"10 {MU}s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"fundamental, {peaks[1]:.1f} V peak", f"基波，峰值 {peaks[1]:.1f} V")),
                ("line", "s2", T("with the 3rd", "加上 3 次")), ("line", "s3", T("with the 3rd and 5th", "加上 3 次和 5 次"))])
    return fig


def spectrum_row(duty: float) -> dict:
    return next(r for r in waves()["rectangle"]["against_duty"] if abs(v(r["duty"]) - duty) < 1e-9)


def spectrum_numbers(duty: float) -> dict:
    """What a frame of the spectrum says of one duty cycle, formatted once for the picture and the manifest."""
    row = spectrum_row(duty)
    peaks = {h["order"]: v(h["peak"]) for h in row["harmonics"]}
    return {"percent": f"{100 * duty:.0f}", "average": f'{v(row["average"]):.1f} V', "first": f"{peaks[1]:.2f} V", "second": f"{peaks[2]:.2f} V",
            "missing": [order for order, peak in peaks.items() if peak == 0.0], "peaks": peaks}


def missing_harmonics(orders: list[int]) -> str:
    """One sentence on the harmonics a rectangle does not have."""
    if not orders:
        return T("No harmonic is missing.", "没有缺失的谐波。")
    if orders == list(range(2, waves_lab.HARMONICS + 1, 2)):
        return T("The even multiples are missing.", "偶数次谐波不存在。")
    if len(orders) == 1:
        return T(f"The harmonic of order {orders[0]} is missing.", f"{orders[0]} 次谐波不存在。")
    return T(f"The harmonics of order {', '.join(map(str, orders[:-1]))} and {orders[-1]} are missing.",
             f"{'、'.join(map(str, orders))} 次谐波不存在。")


def fig_spectrum(duty: float = 0.5) -> Figure:
    """The spectrum of the rectangle at one duty cycle, with the waveform as an inset; one frame of the interactive figure."""
    row, say = spectrum_row(duty), spectrum_numbers(duty)
    high, avg, peaks = v(waves()["inputs"]["high"]), v(row["average"]), say["peaks"]
    plot_y, plot_h = 10.0, 150.0
    fig = Figure(frame_height(plot_y + plot_h),
                 T("The same waveform as a spectrum: one bar for the average, one for each harmonic",
                   "同一个波形的频谱：平均值一根柱，每次谐波一根柱"),
                 T(f"Peak value of each component of the {high:.0f} V rectangle; the fundamental is at 100 kHz",
                   f"{high:.0f} V 矩形波各分量的峰值；基波频率为 100 kHz"),
                 T(f"A bar chart of the rectangle at a duty cycle of {say['percent']} %, with a small drawing of two periods of the waveform. "
                   f"At zero frequency a bar of {avg:.1f} V, the average. At the fundamental frequency a bar of {peaks[1]:.1f} V, at "
                   f"three times that frequency {peaks[3]:.1f} V, at five times {peaks[5]:.1f} V, and so on up to the fifteenth harmonic. ",
                   f"占空比 {say['percent']} % 时矩形波的柱状图，并附有两个周期波形的小图。零频率处是 {avg:.1f} V 的平均值。基波频率处是 "
                   f"{peaks[1]:.1f} V，3 倍频处是 {peaks[3]:.1f} V，5 倍频处是 {peaks[5]:.1f} V，依此类推，直到 15 次谐波。") + missing_harmonics(say["missing"]),
                 fixed=True)
    # One scale for every duty cycle: the average reaches nine tenths of the top level.
    plot = Plot(fig, 40, plot_y, 380, plot_h, (-0.8, 15.8), (0.0, 23.0))
    plot.grid([5.0, 10.0, 15.0, 20.0], ["5", "10", "15", unit("20", "V")])
    plot.bar(0, avg, 12.0, "s2f")
    for order, peak in peaks.items():
        if peak > 1e-6:
            plot.bar(order, peak, 12.0, "s1f")
    plot.xaxis()
    plot.xticks([0, 1, 3, 5, 7, 9, 11, 13, 15], ["0", "1", "3", "5", "7", "9", "11", "13", "15"])
    # The waveform itself, where no bar ever reaches: above the harmonics from the third on.
    small = size("small")
    left, right, top = plot.px(2.6), plot.px(15.6), plot_y + units(2)
    wave = Plot(fig, left + units(8), top + small * 1.9, right - left - units(16), 30.0, (0.0, 20.0), (0.0, 27.0))
    fig.rect(left, top, right - left, wave.y + wave.h + units(6) - top, "neutral f", 4)
    fig.text(wave.x, top + small * 1.25, T(f"waveform, duty cycle {say['percent']} %", f"波形，占空比 {say['percent']} %"), "s")
    for k in range(2):
        wave.area([(10 * k, high), (10 * (k + duty), high)], "t1")
    wave.xaxis()
    wave.steps(rectangle_steps(high, duty, 2), "s1")
    fig.line(wave.x, wave.py(avg), wave.x + wave.w, wave.py(avg), "s2 dash")
    fig.cursor = small * 0.8
    fig.legend([("dot", "s2f", T("average (zero frequency)", "平均值（零频率）")), ("dot", "s1f", T("harmonics, by order", "各次谐波，横轴为次数"))])
    fig.note(T(f"Average {say['average']}, fundamental {say['first']}, 2nd harmonic {say['second']}.",
               f"平均值 {say['average']}，基波 {say['first']}，2 次谐波 {say['second']}。"))
    return fig


def spectrum_step(duty: float) -> dict:
    say = spectrum_numbers(duty)
    return {
        "number": duty,
        "value": both(lambda: f"{say['percent']} %"),
        "alt": both(lambda: T(f"Duty cycle {say['percent']} percent: the bar of the average is {say['average']} high, the fundamental "
                              f"{say['first']} and the second harmonic {say['second']}. ",
                              f"占空比 {say['percent']} %：平均值的柱高 {say['average']}，基波 {say['first']}，2 次谐波 {say['second']}。")
                    + missing_harmonics(say["missing"])),
        "readouts": [
            {"label": both(lambda: T("Average", "平均值")), "value": both(lambda: say["average"])},
            {"label": both(lambda: T("Fundamental", "基波")), "value": both(lambda: say["first"])},
            {"label": both(lambda: T("2nd harmonic", "2 次谐波")), "value": both(lambda: say["second"])},
        ],
    }


# ----------------------------------------------------------------------------- lesson 4: phasors and AC power

def arrow_polar(fig: Figure, cx: float, cy: float, radius: float, degrees: float, cls: str) -> tuple[float, float]:
    """An arrow from the centre at the given angle (anticlockwise from the right); returns its tip."""
    x, y = cx + radius * math.cos(math.radians(degrees)), cy - radius * math.sin(math.radians(degrees))
    fig.arrow(cx, cy, x, y, cls + " thick", cls + "f")
    return x, y


def fig_wave_and_arrow() -> Figure:
    ph = phasors()["phase"]
    lag, lag_ms = v(ph["current_lags_by"]), 1e3 * v(ph["current_lags_by_time"])
    fig = Figure(208, T(f"Two sines of one frequency are two arrows: one length each, one angle between them",
                        f"两个同频率的正弦量就是两根箭头：各有一个长度，中间夹一个角"),
                 T(f"Phase voltage and current of the example; the current lags by {lag:.1f}\u00b0, which is {lag_ms:.2f} ms at 50 Hz",
                   f"算例中的相电压和电流；电流滞后 {lag:.1f}\u00b0，在 50 Hz 下即 {lag_ms:.2f} ms"),
                 T(f"Left, two arrows from one point: a voltage arrow pointing to the right and a current arrow turned {lag:.1f} "
                   f"degrees clockwise from it. Right, the two sine waves they stand for over one period of 20 milliseconds: the "
                   f"current reaches its peak {lag_ms:.2f} milliseconds after the voltage.",
                   f"左边是从同一点出发的两根箭头：电压箭头指向右方，电流箭头比它顺时针转过 {lag:.1f}\u00b0。右边是它们所代表的两个正弦波，"
                   f"画了 20 毫秒的一个周期：电流比电压晚 {lag_ms:.2f} 毫秒到达峰值。"))
    cx, cy, r = 78.0, 88.0, 62.0
    fig.circle(cx, cy, r, "grid thin")
    arrow_polar(fig, cx, cy, r, 0.0, "s1")
    arrow_polar(fig, cx, cy, 0.72 * r, -lag, "s2")
    fig.text(cx + r + units(4), cy - units(4), sym("E"), "", raw=True)
    fig.text(cx + 0.72 * r * math.cos(math.radians(lag)) + units(4), cy + 0.72 * r * math.sin(math.radians(lag)) + units(12), sym("I"), "", raw=True)
    plot = Plot(fig, 190, 20, 236, 136, (0.0, 20.0), (-1.15, 1.15))
    plot.grid([0.0], None)
    plot.curve([(20 * k / 200, math.sin(2 * math.pi * k / 200)) for k in range(201)], "s1 thick")
    plot.curve([(20 * k / 200, 0.72 * math.sin(2 * math.pi * k / 200 - math.radians(lag))) for k in range(201)], "s2 thick")
    plot.xticks([0, 10, 20], ["0", "10", "20 ms"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("voltage", "电压")), ("line", "s2", T("current", "电流"))])
    return fig


def fig_rotating() -> Figure:
    angle = 50.0
    fig = Figure(196, T("A sine is the height of the tip of an arrow that turns at constant speed", "正弦量就是匀速旋转的箭头顶端的高度"),
                 T("One turn of the arrow is one period; its length is the peak value", "箭头转一圈就是一个周期；箭头的长度就是峰值"),
                 T("Left, a circle with an arrow from its centre, turned 50 degrees from the horizontal. Right, one period of a sine "
                   "wave. A dotted horizontal line joins the tip of the arrow to the point of the wave that belongs to the same "
                   "angle: both are at the same height.",
                   "左边是一个圆，从圆心出发的箭头与水平方向成 50\u00b0。右边是一个周期的正弦波。一条水平虚线把箭头顶端与正弦波上对应同一角度的点连起来："
                   "两者高度相同。"))
    cx, cy, r = 78.0, 84.0, 62.0
    fig.circle(cx, cy, r, "grid thin")
    fig.line(cx - r - 6, cy, cx + r + 6, cy, "zero thin")
    tip = arrow_polar(fig, cx, cy, r, angle, "s1")
    plot = Plot(fig, 190, cy - r, 236, 2 * r, (0.0, 360.0), (-1.0, 1.0))
    plot.grid([0.0], None)
    plot.curve([(a, math.sin(math.radians(a))) for a in range(361)], "s1 thick")
    fig.line(tip[0], tip[1], plot.px(angle), plot.py(math.sin(math.radians(angle))), "sec dot")
    plot.marker(angle, math.sin(math.radians(angle)))
    plot.xticks([0, 90, 180, 270, 360], ["0\u00b0", "90\u00b0", "180\u00b0", "270\u00b0", "360\u00b0"])
    return fig


def fig_impedance() -> Figure:
    fig = Figure(196, T("Each element fixes the ratio of the two arrows and the angle between them", "每种元件都确定两根箭头的长度之比和夹角"),
                 T("Voltage arrow and current arrow for a resistor, an inductor and a capacitor", "电阻、电感、电容上的电压箭头和电流箭头"),
                 T("Three panels. Resistor: the voltage arrow and the current arrow point the same way; their ratio is R. Inductor: "
                   "the voltage arrow is a quarter turn ahead of the current arrow; their ratio is omega times L. Capacitor: the voltage "
                   "arrow is a quarter turn behind the current arrow; their ratio is one over omega times C.",
                   "三幅小图。电阻：电压箭头与电流箭头同方向，长度之比为 R。电感：电压箭头比电流箭头超前四分之一圈，长度之比为 \u03c9L。"
                   "电容：电压箭头比电流箭头滞后四分之一圈，长度之比为 1/(\u03c9C)。"))
    panels = (
        (T("resistor", "电阻"), 0.0, f'{sym("Z")} = {sym("R")}', T("voltage|in phase", "电压与电流同相")),
        (T("inductor", "电感"), 90.0, f'{sym("Z")} = j\u03c9{sym("L")}', T("voltage|ahead by 90\u00b0", "电压超前 90\u00b0")),
        (T("capacitor", "电容"), -90.0, f'{sym("Z")} = 1/(j\u03c9{sym("C")})', T("voltage|behind by 90\u00b0", "电压滞后 90\u00b0")),
    )
    for k, (name, turn, law, phase) in enumerate(panels):
        x0 = 10.0 + 143.0 * k
        fig.rect(x0, 18, 134, 118, "neutral f", 4)
        cx, cy = x0 + 46.0, 82.0
        arrow_polar(fig, cx, cy, 52.0, 0.0, "s2")
        if turn == 0.0:
            fig.arrow(cx, cy - 9, cx + 40.0, cy - 9, "s1 thick", "s1f")
        else:
            arrow_polar(fig, cx, cy, 40.0, turn, "s1")
        fig.text(x0 + 67, 12, name, "", "middle")
        fig.text(x0 + 67, 154, law, "", "middle", raw=True)
        for row, line in enumerate(phase.split("|")):  # two short lines where one would not fit a panel of the narrow edition
            fig.text(x0 + 67, 154 + size("small") * (1.5 + 1.2 * row), line, "s secf", "middle")
    fig.cursor = size("small") * 2.1
    fig.legend([("line", "s2", T("current", "电流")), ("line", "s1", T("voltage", "电压"))])
    return fig


def adding_row(power_factor: float) -> dict:
    return next(r for r in phasors()["sending_end"]["against_power_factor"] if abs(v(r["power_factor"]) - power_factor) < 1e-9)


def adding_numbers(power_factor: float) -> dict:
    """What a frame of the sum of arrows says of one power factor, formatted once for the picture and the manifest."""
    row = adding_row(power_factor)
    return {"lag": f'{v(row["current_lags_by"]):.1f}{DEG}', "factor": f"{power_factor:g}", "current": f'{v(row["current_rms"]):.2f} A',
            "inductor": f'{v(row["inductor_voltage_rms"]):.1f} V', "sum": f'{v(row["sending_end_voltage_rms"]):.1f} V',
            "lead": f'{v(row["sending_end_leads_the_source_by"]):.2f}', "plain": f'{v(row["plain_sum_of_the_magnitudes"]):.1f} V',
            "source": f'{v(phasors()["phase"]["voltage_rms"]):.1f} V'}


def fig_adding(power_factor: float = 0.9) -> Figure:
    """The sum of the source voltage and the inductor voltage for one power factor at the source; one frame of the interactive figure."""
    row, say = adding_row(power_factor), adding_numbers(power_factor)
    e, u, lead, lag = v(phasors()["phase"]["voltage_rms"]), v(row["sending_end_voltage_rms"]), v(row["sending_end_leads_the_source_by"]), v(row["current_lags_by"])
    small, scale, base = size("small"), 0.66, 112.0
    fig = Figure(base + small * 1.7 + units(6),
                 T(f"Voltages add as arrows: {say['source']} and {say['inductor']} give {say['sum']}, not {say['plain']}",
                   f"电压按箭头相加：{say['source']} 加 {say['inductor']} 得 {say['sum']}，而不是 {say['plain']}"),
                 T("Left to scale; right, the tips of the arrows enlarged twelve times", "左图按比例；右图把箭头顶端放大 12 倍"),
                 T(f"Left, three arrows from one point: the source voltage E to the right, the current turned {say['lag'][:-1]} degrees "
                   f"clockwise, and the voltage U at the converter end of the inductor, which almost covers E. Right, an enlargement of the "
                   f"tips: from the tip of E a short arrow of {say['inductor']}, at a right angle to the current, leads to the tip of U. "
                   f"U is {say['sum']} long and {say['lead']} degrees ahead of E.",
                   f"左边是从同一点出发的三根箭头：电源电压 E 指向右方，电流顺时针转过 {say['lag']}，电感在变换器一侧的电压 U 几乎与 E 重合。"
                   f"右边是箭头顶端的放大图：从 E 的顶端出发，一根 {say['inductor']} 的短箭头与电流垂直，指向 U 的顶端。"
                   f"U 长 {say['sum']}，比 E 超前 {say['lead']}{DEG}。"), fixed=True)
    # Left, to scale. The current arrow is as long as its current, the largest of all power factors being 95 units.
    cx, cy = 14.0, 48.0
    reach = 95.0 * v(row["current_rms"]) / max(v(r["current_rms"]) for r in phasors()["sending_end"]["against_power_factor"])
    along, across = (math.cos(math.radians(lag)), math.sin(math.radians(lag))), (-math.sin(math.radians(lag)), math.cos(math.radians(lag)))
    fig.line(cx, cy, cx + 170, cy, "zero thin")
    arrow_polar(fig, cx, cy, u * scale, lead, "s3")
    arrow_polar(fig, cx, cy, e * scale, 0.0, "s1")
    arrow_polar(fig, cx, cy, reach, -lag, "s2")
    fig.text(cx + e * scale * 0.8, cy + units(14), sym("E"), "", raw=True)
    # The name of the current stands beside its arrow, on the side away from E, wherever the arrow points.
    fig.text(cx + 0.6 * reach * along[0] + 0.95 * size("text") * across[0],
             cy + 0.6 * reach * along[1] + 0.95 * size("text") * across[1] + 0.35 * size("text"), sym("I"), "", "middle", raw=True)
    # The tips, enlarged: twelve times the scale of the left part, the same for every power factor.
    zoom = 12.0 * scale
    ox = 202.0
    ex = ox + 38.0
    fig.rect(ox - 10, 4, 240, base + small * 1.7 - 4, "neutral f", 4)
    fig.arrow(ox, base, ex, base, "s1 thick", "s1f")
    dx, dy = v(row["inductor_voltage_along_the_source_voltage"]) * zoom, v(row["inductor_voltage_at_a_right_angle_to_it"]) * zoom
    length = math.hypot(dx, dy)
    fig.arrow(ex, base, ex + dx, base - dy, "s4 thick", "s4f")
    fig.arrow(ox, base - (dy * (ox - (ex - e * zoom)) / (e * zoom + dx)), ex + dx, base - dy, "s3 thick", "s3f")
    # The name of the short arrow stands at its right, clear of it however far the arrow leans.
    clear = small * (0.3 + 0.75 * dx / length)
    fig.text(ex + dx / 2 + clear * dy / length, base - dy / 2 + clear * dx / length, f'\u03c9{sym("L")}{sym("I")}', "s", raw=True)
    fig.text(ox + 4, base + small * 1.1, sym("E"), "", raw=True)
    fig.text(ex + dx + units(5), base - dy + units(5), sym("U"), "", raw=True)
    fig.cursor = small * 0.8
    fig.legend([("line", "s1", f"E = {say['source']}"), ("line", "s4", T(f"across the inductor: {say['inductor']}", f"电感上的电压：{say['inductor']}")),
                ("line", "s3", f"U = {say['sum']}"),
                ("line", "s2", T(f"current: {say['current']}, lagging by {say['lag']}", f"电流：{say['current']}，滞后 {say['lag']}"))])
    return fig


def adding_step(power_factor: float) -> dict:
    row, say = adding_row(power_factor), adding_numbers(power_factor)
    return {
        "number": round(v(row["current_lags_by"]), 2),
        "value": both(lambda: T(f"{say['lag']} (power factor {say['factor']})", f"{say['lag']}（功率因数 {say['factor']}）")),
        "alt": both(lambda: T(f"The current of {say['current']} lags the source voltage E of {say['source']} by {say['lag'][:-1]} degrees. The inductor "
                              f"voltage of {say['inductor']}, at a right angle to the current, leads from the tip of E to the tip of U: "
                              f"{say['sum']}, {say['lead']} degrees ahead of E.",
                              f"{say['current']} 的电流比 {say['source']} 的电源电压 E 滞后 {say['lag']}。{say['inductor']} 的电感电压与电流垂直，"
                              f"从 E 的顶端指向 U 的顶端：U 为 {say['sum']}，比 E 超前 {say['lead']}{DEG}。")),
        "readouts": [
            {"label": both(lambda: T("Current", "电流")), "value": both(lambda: say["current"])},
            {"label": both(lambda: T("Across the inductor", "电感上的电压")), "value": both(lambda: say["inductor"])},
            {"label": both(lambda: T("Converter end, U", "变换器一侧的电压 U")), "value": both(lambda: say["sum"])},
        ],
    }


def fig_power_wave() -> Figure:
    d = phasors()
    p_mean, s_app = v(d["power"]["per_phase_at_the_source"]["active"]), v(d["power"]["per_phase_at_the_source"]["apparent"])
    lag = math.radians(v(d["phase"]["current_lags_by"]))
    fig = Figure(226, T(f"Voltage times current swings at twice the frequency around its average, {p_mean:.0f} W",
                        f"电压乘电流以两倍频率围绕平均值 {p_mean:.0f} W 脉动"),
                 T("Power of one phase over one period; below zero the power flows back for a moment",
                   "一相功率在一个周期内的变化；低于零时功率短暂地反向流动"),
                 T(f"The product of voltage and current of one phase over 20 milliseconds: a sine at twice the frequency, between a "
                   f"little below zero and about {(p_mean + s_app) / 1e3:.1f} kW. A dashed line marks its average, {p_mean:.0f} W. The "
                   f"short stretches below zero, where voltage and current have opposite signs, are shaded.",
                   f"一相电压与电流的乘积在 20 毫秒内的变化：一条两倍频率的正弦曲线，最低略低于零，最高约 {(p_mean + s_app) / 1e3:.1f} kW。"
                   f"虚线是它的平均值 {p_mean:.0f} W。电压与电流符号相反、乘积低于零的短暂区间画了阴影。"))
    plot = Plot(fig, 40, 10, 380, 160, (0.0, 20.0), (-1.0, 7.6))
    plot.grid([2.0, 4.0, 6.0], ["2", "4", unit("6", "kW")])
    points = [(20 * k / 400, 2 * s_app / 1e3 * math.sin(2 * math.pi * k / 400) * math.sin(2 * math.pi * k / 400 - lag)) for k in range(401)]
    plot.area([(t, min(p, 0.0)) for t, p in points], "t2")
    plot.curve(points, "s1 thick")
    fig.line(plot.x, plot.py(p_mean / 1e3), plot.x + plot.w, plot.py(p_mean / 1e3), "s2 dash thick")
    plot.xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", "20 ms"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("voltage times current", "电压乘电流")), ("dash", "s2", T(f"average: active power {p_mean:.0f} W", f"平均值：有功功率 {p_mean:.0f} W")),
                ("box", "t2", T("flowing back", "反向流动"))])
    return fig


def fig_power_triangle() -> Figure:
    d = phasors()["power"]
    src, snd = d["per_phase_at_the_source"], d["per_phase_at_the_sending_end"]
    p, q0, s0 = v(src["active"]), v(src["reactive"]), v(src["apparent"])
    q1, s1 = v(snd["reactive"]), v(snd["apparent"])
    lag = v(phasors()["phase"]["current_lags_by"])
    fig = Figure(212, T("Active and reactive power are the two sides of a right triangle; apparent power is the long side",
                        "有功功率和无功功率是直角三角形的两条直角边；视在功率是斜边"),
                 T("One phase of the example, at the source and at the converter end of the inductor", "算例中的一相：电源处与变换器一侧"),
                 T(f"A right triangle. The horizontal side is the active power, {p:.0f} W. The vertical side is the reactive power, "
                   f"{q0:.0f} var. The long side is the apparent power, {s0:.0f} VA, at {lag:.1f} degrees to the horizontal. A second, "
                   f"dashed triangle with the same horizontal side is taller: at the converter end of the inductor the reactive power is {q1:.0f} "
                   f"var and the apparent power {s1:.0f} VA.",
                   f"一个直角三角形。水平边是有功功率 {p:.0f} W，竖直边是无功功率 {q0:.0f} var，斜边是视在功率 {s0:.0f} VA，与水平方向成 {lag:.1f}\u00b0。"
                   f"另一个虚线三角形水平边相同但更高：在变换器一侧，无功功率为 {q1:.0f} var，视在功率为 {s1:.0f} VA。"))
    x0, y0, k = 60.0, 150.0, 0.074
    fig.line(x0, y0, x0 + p * k, y0, "s1 thick")
    fig.line(x0 + p * k, y0, x0 + p * k, y0 - q0 * k, "s2 thick")
    fig.line(x0, y0, x0 + p * k, y0 - q0 * k, "s3 thick")
    fig.line(x0 + p * k, y0 - q0 * k, x0 + p * k, y0 - q1 * k, "s2 dot")
    fig.line(x0, y0, x0 + p * k, y0 - q1 * k, "s3 dash")
    fig.text(x0 + p * k / 2, y0 + units(16), f'{sym("P")} = {p:.0f} W', "", "middle", raw=True)
    fig.text(x0 + p * k + units(8), y0 - q0 * k / 2 + units(4), f'{sym("Q")} = {q0:.0f} var', "", raw=True)
    fig.text(x0 + p * k * 0.45, y0 - q0 * k * 0.19, f'{sym("S")} = {s0:.0f} VA', "", raw=True)
    fig.text(x0 + units(34), y0 - units(5), f"{lag:.1f}\u00b0", "s secf")
    fig.cursor = size("small") * 0.8
    fig.legend([("dash", "s2", T(f"at the converter end of the inductor: {q1:.0f} var, {s1:.0f} VA", f"变换器一侧：{q1:.0f} var，{s1:.0f} VA"))])
    return fig


FIGURES = {
    "a1-slope-and-area": fig_slope_and_area,
    "a1-slope": fig_slope,
    "a1-area": fig_area,
    "a1-rate-proportional": fig_rate_proportional,
    "a1-time-constant": fig_time_constant,
    "a1-stepping": fig_stepping,
    "a2-duals": fig_duals,
    "a2-capacitor": fig_capacitor,
    "a2-inductor": fig_inductor,
    "a2-rc-step": fig_rc_step,
    "a2-rl-step": fig_rl_step,
    "a2-balance": fig_balance,
    "a3-three-numbers": fig_three_numbers,
    "a3-average": fig_average,
    "a3-rms": fig_rms,
    "a3-ripple": fig_ripple,
    "a3-harmonic-sum": fig_harmonic_sum,
    "a3-spectrum": fig_spectrum,
    "a4-wave-and-arrow": fig_wave_and_arrow,
    "a4-rotating": fig_rotating,
    "a4-impedance": fig_impedance,
    "a4-adding": fig_adding,
    "a4-power-wave": fig_power_wave,
    "a4-power-triangle": fig_power_triangle,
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
    "a1-stepping": {
        "parameter": {"id": "steps", "kind": "range", "label": lambda: T("Number of steps", "步数")},
        "steps": rates_lab.STEP_COUNTS, "default": 10, "frame": fig_stepping, "describe": stepping_step,
    },
    "a2-balance": {
        "parameter": {"id": "positive-share", "kind": "range", "label": lambda: T("Share of the period with positive voltage", "正电压在周期中所占的比例")},
        "steps": storage_lab.POSITIVE_SHARES, "default": 0.6, "frame": fig_balance, "describe": balance_step,
    },
    "a3-spectrum": {
        "parameter": {"id": "duty", "kind": "range", "label": lambda: T("Duty cycle of the rectangle", "矩形波的占空比")},
        "steps": waves_lab.DUTIES, "default": 0.5, "frame": fig_spectrum, "describe": spectrum_step,
    },
    "a4-adding": {
        "parameter": {"id": "lag", "kind": "range", "label": lambda: T("Angle by which the current lags", "电流滞后的角度")},
        "steps": phasor_lab.POWER_FACTORS, "default": 0.9, "frame": fig_adding, "describe": adding_step,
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
        parser.error(f"Stale or unexpected figures: {', '.join(stale + extra)}; run python scripts/build_foundation_figures.py")
    print(f"{sum(1 for r in outputs if r.endswith('.svg'))} figures and {len(INTERACTIVE)} manifests in {OUT}")


if __name__ == "__main__":
    main()
