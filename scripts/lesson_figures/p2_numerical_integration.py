"""Figures of the lesson "Numerical integration of circuit equations" (a module of scripts/build_lesson_figures.py).

Every value and curve is what labs/foundations/numerical_integration.py computes with its default inputs. The figure
p2-stability is interactive: one frame per step of forward Euler, on one canvas. The lesson shows curves and bars
only, no circuit and no block diagram.
"""
from __future__ import annotations

import functools
import math

import numerical_integration as steps_module
from figure_tools import MINUS, MU, OMEGA, Figure, Plot, T, both, narrow, size, unit, units, v

OUT = "assets/foundations/computation"
PREFIX = "p2-"
DEFAULT_RATIO = 0.5
SUPERSCRIPT = str.maketrans("-0123456789", "\u207b\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079")


@functools.lru_cache(maxsize=None)
def stepping() -> dict:
    return steps_module.analyse()


def short(value: float, digits: int = 2) -> str:
    """A value without trailing zeros: 10, 13.3, 0.25, 2.5."""
    return f"{value:.{digits}f}".rstrip("0").rstrip(".")


def power(exponent: int) -> str:
    """A power of ten as a tick label."""
    return "10" + str(exponent).translate(SUPERSCRIPT)


def minus(text: str) -> str:
    return text.replace("-", MINUS)


def log_bar(plot: Plot, x: float, value: float, width: float, cls: str) -> None:
    """A bar on a logarithmic axis: from the bottom of the plot up to the value."""
    top = plot.py(math.log10(value))
    plot.fig.fill_rect(plot.px(x) - width / 2, top, width, plot.y + plot.h - top, cls)


def ms(quantity: dict) -> float:
    return 1e3 * v(quantity)


def rc_givens() -> tuple[float, float, float, float]:
    """Voltage in volts, resistance in ohms, capacitance in microfarads and the time constant in milliseconds."""
    d = stepping()
    return v(d["inputs"]["voltage"]), v(d["inputs"]["resistance"]), 1e6 * v(d["inputs"]["capacitance"]), ms(d["rc"]["time_constant"])


def tau_ticks(plot: Plot, tau: float, count: int, every: int = 1) -> None:
    values = [tau * k for k in range(0, count, every)]
    plot.xticks(values, ["0"] + [f"{x:.2f}" for x in values[1:-1]] + [f"{values[-1]:.2f} ms"])


def fig_steps() -> Figure:
    d = stepping()
    volts, ohms, farads, tau = rc_givens()
    curves = d["rc"]["stepped"]
    names = [f"{ms(c['step']):.3f}".rstrip("0") + " ms" for c in curves]
    fig = Figure(246, T("Shorter steps bring the stepped solution closer to the exact curve",
                        "步长越短，逐步推进的解越接近精确曲线"),
                 T(f"Capacitor voltage in volts: {volts:.0f} V switched on to {ohms:.1f} {OMEGA} in series with {farads:.0f} {MU}F, exact and stepped with three steps",
                   f"电容电压（伏）：{volts:.0f} V 接到串联的 {ohms:.1f} {OMEGA} 和 {farads:.0f} {MU}F 上，精确解和三种步长的逐步解"),
                 T(f"Four curves that start at zero and rise towards {volts:.0f} V over five time constants of {tau:.2f} milliseconds. "
                   f"The exact curve is a smooth exponential. A chain of straight pieces with a step of {names[0]} runs well above it, "
                   f"one with {names[1]} lies closer, and one with {names[2]} can hardly be told from the exact curve.",
                   f"四条曲线都从零开始，在五个时间常数（每个 {tau:.2f} 毫秒）内升向 {volts:.0f} V。精确解是一条光滑的指数曲线。"
                   f"步长 {names[0]} 的折线明显高于它，步长 {names[1]} 的更近，步长 {names[2]} 的几乎与精确曲线分不开。"))
    plot = Plot(fig, 40, 12, 380, 160, (0.0, ms(d["rc"]["window"])), (0.0, 13.2))
    plot.grid([4.0, 8.0, 12.0], ["4", "8", unit("12", "V")])
    for curve, cls in zip(curves, ("s2", "s3", "s1")):
        points = [(ms(p["time"]), v(p["voltage"])) for p in curve["points"]]
        plot.curve(points, cls)
        if len(points) < 20:
            for x, y in points[1:]:
                fig.node(plot.px(x), plot.py(y), cls + "f")
    plot.curve([(ms(p["time"]), v(p["voltage"])) for p in d["rc"]["exact"]], "ink thick")
    plot.xaxis()
    tau_ticks(plot, tau, 5)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "ink", T("exact", "精确解")), ("line", "s2", T(f"step {names[0]}", f"步长 {names[0]}")),
                ("line", "s3", T(f"step {names[1]}", f"步长 {names[1]}")), ("line", "s1", T(f"step {names[2]}", f"步长 {names[2]}"))])
    return fig


def fig_one_step() -> Figure:
    d = stepping()
    volts, _, _, tau = rc_givens()
    first = d["rc"]["first_steps"]
    dt = ms(first["step"])
    one, two = first["after_one_step"], first["after_two_steps"]
    slope = v(first["slope_at_start"]) / 1e3
    fig = Figure(246, T("One step follows the slope at its start for the whole step, and lands beside the curve",
                        "每一步都沿着起点处的斜率走完整步，于是落在曲线旁边"),
                 T(f"Capacitor voltage in volts: the exact curve and two steps of forward Euler of {dt:.2f} ms each",
                   f"电容电压（伏）：精确曲线，以及前向欧拉法的两步，每步 {dt:.2f} ms"),
                 T(f"The exact curve bends over as it rises. A straight piece leaves the origin with the starting slope of {slope:.0f} "
                   f"volts per millisecond and reaches {v(one['stepped']):.0f} V after {dt:.2f} milliseconds, where the exact curve is "
                   f"at {v(one['exact']):.2f} V: {v(one['error']):.2f} V too high. A second piece, less steep, reaches "
                   f"{v(two['stepped']):.0f} V, where the exact curve is at {v(two['exact']):.2f} V: {v(two['error']):.2f} V too high.",
                   f"精确曲线一边上升一边变平。一段直线以起始斜率（每毫秒 {slope:.0f} 伏）离开原点，{dt:.2f} 毫秒后到达 "
                   f"{v(one['stepped']):.0f} V，而精确曲线此时在 {v(one['exact']):.2f} V：高了 {v(one['error']):.2f} V。第二段较平，到达 "
                   f"{v(two['stepped']):.0f} V，精确曲线在 {v(two['exact']):.2f} V：高了 {v(two['error']):.2f} V。"))
    plot = Plot(fig, 40, 12, 380, 170, (0.0, 3.0 * dt), (0.0, 11.0))
    plot.grid([3.0, 6.0, 9.0], ["3", "6", unit("9", "V")])
    plot.curve([(ms(p["time"]), v(p["voltage"])) for p in d["rc"]["exact"] if ms(p["time"]) <= 3.0 * dt], "ink thick")
    plot.curve([(0.0, 0.0), (dt, v(one["stepped"])), (2 * dt, v(two["stepped"]))], "s1 thick")
    for k, row in ((1, one), (2, two)):
        x = plot.px(k * dt)
        fig.line(x, plot.py(v(row["exact"])), x, plot.py(v(row["stepped"])), "sec dash")
        plot.marker(k * dt, v(row["stepped"]), "s1f")
        plot.marker(k * dt, v(row["exact"]))
        plot.label(k * dt, v(row["exact"]), f"+{v(row['error']):.2f} V", "start", dx=units(8), dy=size("small") * 1.25)
    plot.xaxis()
    plot.xticks([0.0, dt, 2 * dt], ["0", f"{dt:.2f}", f"{2 * dt:.2f} ms"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "ink", T("exact", "精确解")), ("line", "s1", T("forward Euler: slope now, times the step", "前向欧拉法：当前斜率乘以步长")),
                ("dash", "sec", T("error of the stepped value", "逐步解的误差"))])
    return fig


def fig_order() -> Figure:
    d = stepping()
    rows, orders = d["convergence"]["rows"], d["convergence"]["observed_order"]
    _, _, _, tau = rc_givens()
    euler, midpoint = f"{v(orders['forward_euler']):.2f}", f"{v(orders['midpoint']):.2f}"
    fig = Figure(246, T("Halve the step: the error of forward Euler halves, that of the midpoint rule falls to a quarter",
                        "步长减半：前向欧拉法的误差减半，中点法的误差降到四分之一"),
                 T(f"Error of the capacitor voltage at t = {tau:.2f} ms in volts against the step in microseconds; both axes logarithmic",
                   f"t = {tau:.2f} ms 时电容电压的误差（伏）随步长（微秒）的变化；两个坐标轴都是对数坐标"),
                 T(f"Two straight lines on logarithmic axes, each through seven points. The upper line, forward Euler, rises with a "
                   f"slope of {euler}: one decade of step for one decade of error. The lower line, the midpoint rule, rises with a slope "
                   f"of {midpoint}: one decade of step for two decades of error. At every step shown the midpoint rule has the smaller error.",
                   f"对数坐标上的两条直线，各经过七个点。上面一条是前向欧拉法，斜率 {euler}：步长变化一个数量级，误差变化一个数量级。"
                   f"下面一条是中点法，斜率 {midpoint}：步长变化一个数量级，误差变化两个数量级。图中每个步长下，中点法的误差都更小。"))
    plot = Plot(fig, 40, 12, 380, 168, (0.0, 2.35), (-5.4, 0.4))
    plot.grid([-4.0, -2.0, 0.0], [power(-4), power(-2), "1 V"], zero=False)
    for name, cls in (("forward_euler", "s1"), ("midpoint", "s2")):
        points = [(math.log10(1e6 * v(row["step"])), math.log10(abs(v(row["error"])))) for row in rows[name]]
        plot.curve(points, cls + " thick")
        for x, y in points:
            fig.node(plot.px(x), plot.py(y), cls + "f")
    plot.xaxis()
    plot.xticks([0.0, 1.0, 2.0], ["1", "10", f"100 {MU}s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"forward Euler: slope {euler}", f"前向欧拉法：斜率 {euler}")),
                ("line", "s2", T(f"midpoint rule: slope {midpoint}", f"中点法：斜率 {midpoint}"))])
    return fig


def constants(ratio: float) -> str:
    """A step as a multiple of the time constant, in English: 0.5 time constants, 1 time constant."""
    return f"{short(ratio)} time constant" + ("" if ratio == 1.0 else "s")


def stability_row(ratio: float) -> dict:
    return next(row for row in stepping()["against_step_ratio"] if v(row["step_ratio"]) == ratio)


def stability_readouts(ratio: float) -> tuple[str, str, str]:
    """The step, the largest error and the verdict, as the frame and the read-outs print them."""
    row = stability_row(ratio)
    return f"{short(ms(row['step']), 3)} ms", f"{v(row['largest_error']):.2f} V", T("stable", "稳定") if row["stable"] else T("unstable", "不稳定")


def clipped(points: list[tuple[float, float]], low: float, high: float) -> list[list[tuple[float, float]]]:
    """The pieces of a chain of straight lines that lie between two values; a piece ends where the chain leaves."""
    pieces, piece = [], []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if max(y0, y1) < low or min(y0, y1) > high:
            if piece:
                pieces.append(piece)
            piece = []
            continue
        def cut(y):
            return (x0 + (x1 - x0) * (y - y0) / (y1 - y0), y)
        a = (x0, y0) if low <= y0 <= high else cut(low if y0 < low else high)
        b = (x1, y1) if low <= y1 <= high else cut(low if y1 < low else high)
        if not piece or piece[-1] != a:
            if piece:
                pieces.append(piece)
            piece = [a]
        piece.append(b)
        if b != (x1, y1):
            pieces.append(piece)
            piece = []
    if piece:
        pieces.append(piece)
    return pieces


def fig_stability(ratio: float = DEFAULT_RATIO) -> Figure:
    d, row = stepping(), stability_row(ratio)
    volts, _, _, tau = rc_givens()
    step, error, verdict = stability_readouts(ratio)
    factor = minus(short(v(row["factor_per_step"])))
    limit = ms(d["stability"]["limit"])
    s = size("small")
    top = 4.45 * s + 6.0
    low, high = -6.0, 30.0
    fig = Figure(top + 150.0 + 2.2 * s, T("Above twice the time constant the stepped numbers swing and grow: the method fails, not the circuit",
                                          "步长超过时间常数的两倍，算出的数来回摆动并不断增大：出问题的是算法，不是电路"),
                 T(f"Capacitor voltage in volts over ten time constants: exact, and stepped by forward Euler with one step length",
                   f"十个时间常数内的电容电压（伏）：精确解，以及用一种步长的前向欧拉法逐步求得的解"),
                 T(f"The exact curve rises smoothly to {volts:.0f} V. With a step of {short(DEFAULT_RATIO)} time constants the chain of "
                   f"straight pieces runs a little above it and settles at {volts:.0f} V as well. A dashed line marks {volts:.0f} V. "
                   f"The limit of the method is a step of {limit:.2f} milliseconds, twice the time constant.",
                   f"精确曲线平滑地升到 {volts:.0f} V。步长为时间常数的 {short(DEFAULT_RATIO)} 倍时，折线略高于它，同样稳定在 {volts:.0f} V。"
                   f"虚线标出 {volts:.0f} V。这种方法的极限步长是 {limit:.2f} 毫秒，即时间常数的两倍。"),
                 fixed=True)
    fig.text(6.0, s * 1.0, T(f"step {step}, {constants(ratio)}: {verdict}", f"步长 {step}，为时间常数的 {short(ratio)} 倍：{verdict}"), "s")
    fig.text(6.0, s * 2.45, T(f"each step scales the gap to {volts:.0f} V by {factor}" if narrow() else f"each step multiplies the distance to {volts:.0f} V by {factor}", f"每走一步，到 {volts:.0f} V 的距离乘以 {factor}"), "s")
    fig.text(6.0, s * 3.9, T(f"largest error in the window: {error}", f"图示范围内的最大误差：{error}"), "s")
    plot = Plot(fig, 40, top, 380, 150, (0.0, ms(d["stability"]["window"])), (low, high))
    plot.grid([0.0, 12.0, 24.0], ["0", "12", unit("24", "V")])
    fig.line(plot.x, plot.py(volts), plot.x + plot.w, plot.py(volts), "sec dash")
    samples = 120
    window = ms(d["stability"]["window"])
    plot.curve([(window * k / samples, steps_module.exact(window * k / samples, volts, tau)) for k in range(samples + 1)], "ink thick")
    points = [(1e3 * t, volt) for t, volt in zip(row["points"]["time"]["values"], row["points"]["voltage"]["values"])]
    for piece in clipped(points, low, high):
        plot.curve(piece, "s1 thick")
    if len(points) <= 45:
        for x, y in points:
            if low <= y <= high:
                fig.node(plot.px(x), plot.py(y), "s1f")
    plot.xaxis()
    tau_ticks(plot, tau, 10, 2)
    fig.cursor = s * 0.6
    fig.legend([("line", "ink", T("exact", "精确解")), ("line", "s1", T("forward Euler", "前向欧拉法")),
                ("dash", "sec", T(f"end value, {volts:.0f} V", f"终值 {volts:.0f} V"))])
    return fig


def stability_step(ratio: float) -> dict:
    row = stability_row(ratio)

    def alt() -> str:
        step, error, _ = stability_readouts(ratio)
        volts = v(stepping()["inputs"]["voltage"])
        factor = v(row["factor_per_step"])
        if not row["stable"]:
            outside = any(not -6.0 <= volt <= 30.0 for volt in row["points"]["voltage"]["values"])
            return T(f"Step {step}, {constants(ratio)}: unstable. The stepped voltage jumps from one side of {volts:.0f} V to "
                     f"the other and further away at every step{', partly off the scale of the picture' if outside else ''}; the largest error in the window is {error}.",
                     f"步长 {step}，为时间常数的 {short(ratio)} 倍：不稳定。算出的电压在 {volts:.0f} V 两侧来回跳，每一步都离得更远{'，部分超出图的范围' if outside else ''}；图示范围内的最大误差为 {error}。")
        if factor < 0:
            return T(f"Step {step}, {constants(ratio)}: stable. The stepped voltage jumps from one side of {volts:.0f} V to the "
                     f"other and closer at every step; the largest error is {error}.",
                     f"步长 {step}，为时间常数的 {short(ratio)} 倍：稳定。算出的电压在 {volts:.0f} V 两侧来回跳，每一步都更靠近；最大误差为 {error}。")
        return T(f"Step {step}, {constants(ratio)}: stable. The stepped voltage rises to {volts:.0f} V without crossing it; "
                 f"the largest error against the exact curve is {error}.",
                 f"步长 {step}，为时间常数的 {short(ratio)} 倍：稳定。算出的电压升到 {volts:.0f} V，不越过它；与精确曲线相比的最大误差为 {error}。")

    return {
        "number": ratio,
        "value": both(lambda: T(f"{constants(ratio)}", f"时间常数的 {short(ratio)} 倍")),
        "alt": both(alt),
        "readouts": [
            {"label": both(lambda: T("Step", "步长")), "value": both(lambda: stability_readouts(ratio)[0])},
            {"label": both(lambda: T("Largest error", "最大误差")), "value": both(lambda: stability_readouts(ratio)[1])},
            {"label": both(lambda: T("Forward Euler is", "前向欧拉法")), "value": both(lambda: stability_readouts(ratio)[2])},
        ],
    }


def fig_time_scales() -> Figure:
    scales = stepping()["two_time_scales"]
    rows, zoom = scales["per_period"], scales["last_periods"]
    period, natural = 1e6 * v(scales["switching_period"]), 1e6 * v(scales["filter_period"])
    end = 1e3 * rows["time"]["values"][-1]
    highest = v(scales["highest_current"])
    ripple = v(scales["last_period"]["ripple_stepped"])
    s = size("small")
    low_y = 12.0 + 96.0 + 3.6 * s
    fig = Figure(low_y + 70.0 + 2.2 * s, T("The filter moves in milliseconds, the switches in microseconds: the step has to suit the faster",
                                           "滤波器按毫秒变化，开关按微秒动作：步长必须迁就快的一方"),
                 T(f"Inductor current of the converter in amperes, stepped from rest. Above: all {end:.0f} ms. Below: the last {steps_module.ZOOM_PERIODS * period:.0f} {MU}s",
                   f"变换器的电感电流（安），从静止开始逐步求解。上：全部 {end:.0f} ms。下：最后 {steps_module.ZOOM_PERIODS * period:.0f} {MU}s"),
                 T(f"Two plots of the same current. Above, {end:.0f} milliseconds: the current shoots up to {highest:.1f} A, swings a few "
                   f"times with a period of about {natural:.0f} microseconds and settles; the ripple of the switching shows only as "
                   f"the thickness of the line. Below, the last {steps_module.ZOOM_PERIODS * period:.0f} microseconds, stretched: three "
                   f"triangles of {period:.0f} microseconds each with a ripple of {ripple:.1f} A.",
                   f"同一电流的两幅图。上图是 {end:.0f} 毫秒：电流冲到 {highest:.1f} A，以约 {natural:.0f} 微秒的周期振荡几次后稳定下来；"
                   f"开关造成的纹波只表现为线条的粗细。下图把最后 {steps_module.ZOOM_PERIODS * period:.0f} 微秒拉开：三个三角形，每个 "
                   f"{period:.0f} 微秒，纹波 {ripple:.1f} A。"))
    top = Plot(fig, 40, 12, 380, 96, (0.0, end), (-2.0, 12.0))
    top.grid([0.0, 5.0, 10.0], ["0", "5", unit("10", "A")])
    for key in ("highest_current", "lowest_current"):
        top.curve([(0.0, 0.0)] + [(1e3 * t, a) for t, a in zip(rows["time"]["values"], rows[key]["values"])], "s1")
    top.xticks([0, 1, 2, 3, 4, 5], ["0", "1", "2", "3", "4", "5 ms"])
    start = 1e6 * zoom["time"]["values"][0]
    low = Plot(fig, 40, low_y, 380, 70, (0.0, steps_module.ZOOM_PERIODS * period), (2.1, 2.9))
    low.grid([2.3, 2.7], ["2.3", unit("2.7", "A")], zero=False)
    low.curve([(1e6 * t - start, a) for t, a in zip(zoom["time"]["values"], zoom["current"]["values"])], "s1 thick")
    low.xaxis()
    marks = [start / 1e3 + k * period / 1e3 for k in range(steps_module.ZOOM_PERIODS + 1)]
    low.xticks([k * period for k in range(steps_module.ZOOM_PERIODS + 1)], [f"{x:.2f}" for x in marks[:-1]] + [f"{marks[-1]:.2f} ms"])
    fig.cursor = s * 0.8
    fig.legend([("line", "s1", T("inductor current: highest and lowest value of each period above, every step below",
                                 "电感电流：上图为每个周期的最高值和最低值，下图为每一步的值"))])
    return fig


def trust_values() -> list[tuple[str, float, float]]:
    coarse, fine = stepping()["trust"]
    keys = (("moved_when_the_step_is_halved", T("step halved", "步长减半")), ("distance_from_the_closed_form", T("closed form", "解析解")),
            ("energy_not_accounted_for", T("energy", "能量")))
    return [(name, v(coarse[key]), v(fine[key])) for key, name in keys]


def fig_checks() -> Figure:
    coarse, fine = stepping()["trust"]
    rows = trust_values()
    steps = [f"{1e6 * v(run['step']):.1f} {MU}s" for run in (coarse, fine)]
    fig = Figure(240, T("Three checks, two steps: with the finer step all three residuals shrink",
                        "三项检查，两种步长：步长变小，三个残差都缩小"),
                 T("What each check leaves over for the filter with its load, relative to the step voltage or to the energy from the source; logarithmic axis",
                   "带负载的滤波器每项检查留下的残差，相对于阶跃电压或电源送出的能量；对数坐标"),
                 T(f"Three pairs of bars on a logarithmic axis, one pair for each check: how far the answer moves when the step is "
                   f"halved, how far it lies from the closed form, and how much energy is not accounted for. In every pair the bar "
                   f"of the coarse step, {steps[0]}, is taller than the bar of the fine step, {steps[1]}, by about two decades or more.",
                   f"对数坐标上的三组柱，每组对应一项检查：步长减半时答案移动多少，与解析解相差多少，有多少能量对不上账。"
                   f"每一组里，粗步长 {steps[0]} 的柱都比细步长 {steps[1]} 的柱高出大约两个数量级或更多。"))
    plot = Plot(fig, 40, 14, 380, 156, (0.0, 3.0), (-10.0, -1.4))
    plot.grid([-8.0, -6.0, -4.0, -2.0], [power(-8), power(-6), power(-4), power(-2)], zero=False)
    for k, (_, a, b) in enumerate(rows):
        log_bar(plot, k + 0.36, a, 30.0, "s1f")
        log_bar(plot, k + 0.64, b, 30.0, "s2f")
    plot.xaxis()
    plot.xticks([0.5, 1.5, 2.5], [name for name, _, _ in rows])
    fig.cursor = size("small") * 0.8
    fig.legend([("box", "s1f", T(f"coarse step, {steps[0]}", f"粗步长 {steps[0]}")), ("box", "s2f", T(f"fine step, {steps[1]}", f"细步长 {steps[1]}"))])
    return fig


FIGURES = {
    "p2-steps": fig_steps,
    "p2-one-step": fig_one_step,
    "p2-order": fig_order,
    "p2-stability": fig_stability,
    "p2-time-scales": fig_time_scales,
    "p2-checks": fig_checks,
}

INTERACTIVE = {
    "p2-stability": {
        "parameter": {"id": "step", "kind": "range", "label": lambda: T("Step of forward Euler", "前向欧拉法的步长")},
        "steps": [v(row["step_ratio"]) for row in stepping()["against_step_ratio"]], "default": DEFAULT_RATIO,
        "frame": fig_stability, "describe": stability_step,
    },
}
