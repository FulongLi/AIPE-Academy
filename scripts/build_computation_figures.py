"""Draw the figures of the lessons "Python for engineering calculations" and "Numerical integration of circuit
equations" (standard library only).

Every value and curve is what labs/foundations/engineering_calculation.py and labs/foundations/numerical_integration.py
compute with their default inputs. Two figures are interactive, each with one frame per step on one canvas:
p1-sweep (the switching frequency) and p2-stability (the step of forward Euler against the time constant). The chain
of a calculation and the calls of a function are diagrams of values, drawn as boxes of text; no circuit is drawn.

    python scripts/build_computation_figures.py
    python scripts/build_computation_figures.py --check
"""
from __future__ import annotations

import functools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "labs/foundations"))

import engineering_calculation as calc_module  # noqa: E402
import lesson_figures as kit  # noqa: E402
import numerical_integration as steps_module  # noqa: E402
from figure_style import Figure, Plot, size, units, wrap  # noqa: E402
from lesson_figures import MINUS, MU, OMEGA, T, unit, v  # noqa: E402

OUT = "assets/foundations/computation"
DEFAULT_FREQUENCY = 100e3
DEFAULT_RATIO = 0.5
SUPERSCRIPT = str.maketrans("-0123456789", "\u207b\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079")


@functools.lru_cache(maxsize=None)
def calc() -> dict:
    return calc_module.analyse()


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


def stack(fig: Figure, rows: list[tuple[str, list[str]]], accent: int, arrows: bool = True) -> None:
    """Boxes of text one below the other, each with a heading; with arrows they are the links of a chain."""
    line, pad, y = size("text") * 1.5, size("text") * 0.7, 4.0
    for index, (heading, contents) in enumerate(rows):
        lines = [piece for content in contents for piece in wrap(content, "text", 432.0 - 2 * 12.0)]
        height = pad + line * (len(lines) + 1) + pad * 0.5
        fig.rect(4.0, y, 432.0, height, "accent f" if index == accent else "neutral f", 5.0)
        fig.text(16.0, y + pad + line * 0.72, heading, "s secf")
        for k, content in enumerate(lines):
            fig.text(16.0, y + pad + line * (k + 1.72), content)
        y += height
        if index < len(rows) - 1:
            if arrows:
                fig.arrow(220.0, y + 2.0, 220.0, y + units(18) - 2.0, "sec", "secf")
            y += units(18) if arrows else units(8)


# ---------------------------------------------------------------- lesson 1: Python for engineering calculations

def givens_text() -> list[str]:
    i = calc()["inputs"]
    return [f"{v(i['v_in']):.0f} V", f"{v(i['v_out']):.0f} V", f"{1e6 * v(i['inductance']):.0f} {MU}H",
            f"{1e6 * v(i['capacitance']):.0f} {MU}F", f"{v(i['resistance']):.1f} {OMEGA}", f"{v(i['frequency']) / 1e3:.0f} kHz"]


def fig_chain() -> Figure:
    d = calc()
    point, ripple, checks = d["operating_point"], d["ripple"], d["checks"]
    amps, millivolts = f"{v(ripple['current_ripple']):.2f} A", f"{1e3 * v(ripple['voltage_ripple']):.1f} mV"
    watts = f"{v(point['power']):.0f} W"
    g = givens_text()
    fig = Figure(2000, T("A calculation is a chain: givens, formulas, results, and checks that can stop it",
                         "一次计算是一条链：已知量、公式、结果，以及能叫停它的校验"),
                 T("The ripple of the small converter, as the program of this lesson computes it; every value with its unit",
                   "小型变换器的纹波，按本课程序的算法；每个数值都带着单位"),
                 T(f"Four boxes one below the other, joined by arrows. Givens: {', '.join(g)}. Formulas: the duty cycle is the "
                   f"output voltage over the input voltage; the rise of the current is the voltage across the inductor times "
                   f"the duty cycle, over inductance times frequency; the voltage ripple is the rise over eight times frequency "
                   f"times capacitance. Results: duty cycle {v(point['duty']):.1f}, current ripple {amps}, voltage ripple "
                   f"{millivolts}. Checks: rise equals fall, the summed charge gives the same voltage ripple, power in equals power out.",
                   f"四个方框自上而下排列，用箭头相连。已知量：{'、'.join(g)}。公式：占空比等于输出电压除以输入电压；电流的上升量等于"
                   f"电感两端电压乘以占空比，再除以电感与频率之积；电压纹波等于上升量除以八倍的频率与电容之积。结果：占空比 "
                   f"{v(point['duty']):.1f}，电流纹波 {amps}，电压纹波 {millivolts}。校验：上升量等于下降量，累加的电荷给出同样的电压纹波，输入功率等于输出功率。"))
    stack(fig, [
        (T("Givens, each with its unit", "已知量，各带单位"), [",  ".join(g)]),
        (T("Formulas, in SI units throughout", "公式，全程使用国际单位"),
         [f"duty = v_out / v_in", f"rise = (v_in {MINUS} v_out) \u00d7 duty / (inductance \u00d7 frequency)",
          f"voltage ripple = rise / (8 \u00d7 frequency \u00d7 capacitance)"]),
        (T("Results, each with its unit", "结果，各带单位"),
         [T(f"duty cycle {v(point['duty']):.1f}", f"占空比 {v(point['duty']):.1f}"), T(f"current ripple {amps}", f"电流纹波 {amps}"),
          T(f"voltage ripple {millivolts}", f"电压纹波 {millivolts}")]),
        (T("Checks: a second route to the same number", "校验：用另一条路算出同一个数"),
         [T(f"rise {amps} = fall {v(checks['volt_second_balance']['fall']):.2f} A",
            f"上升 {amps} = 下降 {v(checks['volt_second_balance']['fall']):.2f} A"),
          T(f"summed charge gives {1e3 * v(checks['charge_balance']['voltage_ripple_from_the_sum']):.1f} mV",
            f"累加电荷得到 {1e3 * v(checks['charge_balance']['voltage_ripple_from_the_sum']):.1f} mV"),
          T(f"power in {v(checks['power_balance']['from_the_source']):.0f} W = power out {watts}",
            f"输入功率 {v(checks['power_balance']['from_the_source']):.0f} W = 输出功率 {watts}")]),
    ], accent=2)
    return fig


def prefix_rows() -> list[tuple[str, str, float]]:
    """Each entry of the inductance as typed, the ripple it gives as text, and that ripple in amperes."""
    rows = []
    for row in calc()["prefix_mistake"]:
        micro = 1e6 * v(row["inductance"])
        typed = f"{micro / 1e3:.0f} mH" if row["factor"] > 1 else f"{micro:.0f} {MU}H" if row["factor"] == 1 else f"{1e3 * micro:.0f} nH"
        amps = v(row["current_ripple"])
        shown = f"{1e3 * amps:.1f} mA" if amps < 0.01 else f"{amps:.1f} A" if amps < 10 else f"{amps:.0f} A"
        rows.append((typed, shown, amps))
    return rows


def fig_prefix() -> Figure:
    rows = prefix_rows()
    fig = Figure(230, T("One wrong prefix moves the answer a thousandfold, and the program does not notice",
                        "一个词头写错，答案就差一千倍，而程序毫无察觉"),
                 T("Ripple of the inductor current in amperes, on a logarithmic axis, for three ways of typing the inductance",
                   "电感电流纹波（安，对数坐标），对应电感的三种输入方式"),
                 T(f"Three bars on a logarithmic axis. With the inductance typed as {rows[1][0]} the ripple is {rows[1][1]}. Typed as "
                   f"{rows[0][0]}, a thousand times too large, the ripple is {rows[0][1]}. Typed as {rows[2][0]}, a thousand times "
                   f"too small, it is {rows[2][1]}. The three bars are three decades apart.",
                   f"对数坐标上的三根柱。电感输入为 {rows[1][0]} 时纹波是 {rows[1][1]}。输入成 {rows[0][0]}（大了一千倍）时纹波是 {rows[0][1]}；"
                   f"输入成 {rows[2][0]}（小了一千倍）时是 {rows[2][1]}。三根柱各相差三个数量级。"))
    plot = Plot(fig, 40, 22, 380, 150, (0.0, 3.0), (-4.0, 3.2))
    plot.grid([-3.0, 0.0, 3.0], ["1 mA", "1 A", "1 kA"], zero=False)
    for k, (typed, shown, amps) in enumerate(rows):
        log_bar(plot, k + 0.5, amps, 54.0, "s1f" if k == 1 else "s2f")
        plot.label(k + 0.5, math.log10(amps), shown, "middle", dy=-size("small") * 0.5)
    plot.xaxis()
    plot.xticks([0.5, 1.5, 2.5], [typed for typed, _, _ in rows])
    fig.cursor = size("small") * 0.8
    fig.legend([("box", "s1f", T("the inductance as given", "按给定值输入的电感")),
                ("box", "s2f", T("the same number with the wrong prefix", "同一个数，词头写错"))])
    return fig


def call_rows() -> list[tuple[str, str, str]]:
    return [(row["call"], f"{v(row['current_ripple']):.2f} A", f"{1e3 * v(row['voltage_ripple']):.2f} mV") for row in calc()["calls"]]


def fig_calls() -> Figure:
    rows = call_rows()
    fig = Figure(2000, T("One function, called by name with what differs: the defaults fill in the rest",
                         "一个函数，调用时只写出不同的参数：其余由默认值补上"),
                 T("Three calls of the function of this lesson and what each returns, values with their units",
                   "本课函数的三次调用及各自的返回值，数值都带单位"),
                 T(f"Three boxes, each holding a call and its result. {rows[0][0]} returns a current ripple of {rows[0][1]} and a "
                   f"voltage ripple of {rows[0][2]}. {rows[1][0]} returns {rows[1][1]} and {rows[1][2]}. {rows[2][0]} returns "
                   f"{rows[2][1]} and {rows[2][2]}.",
                   f"三个方框，各有一次调用和它的结果。{rows[0][0]} 返回电流纹波 {rows[0][1]}、电压纹波 {rows[0][2]}。"
                   f"{rows[1][0]} 返回 {rows[1][1]} 和 {rows[1][2]}。{rows[2][0]} 返回 {rows[2][1]} 和 {rows[2][2]}。"))
    notes = [T("every argument at its default", "所有参数取默认值"), T("one argument named, the others at their defaults", "指明一个参数，其余取默认值"),
             T("another argument named", "指明另一个参数")]
    stack(fig, [(note, [call, T(f"\u2192 ripple of {amps} and of {volts}", f"\u2192 纹波 {amps} 和 {volts}")])
                for note, (call, amps, volts) in zip(notes, rows)], accent=0, arrows=False)
    return fig


def fig_rounding() -> Figure:
    floats = calc()["floating_point"]
    rows = [row for row in floats["accumulation"]["rows"] if v(row["relative_error"]) > 0.0]
    one = v(floats["relative_rounding_of_one_operation"])
    step = 1e6 * v(floats["accumulation"]["step"])
    last = rows[-1]
    exponent = math.floor(math.log10(v(last["relative_error"])))
    fig = Figure(240, T("Every addition rounds a little, and the roundings pile up",
                        "每做一次加法都有一点舍入，舍入会越积越多"),
                 T(f"Relative error of a time built by adding {step:.0f} {MU}s again and again, against the number of additions; both axes logarithmic",
                   f"反复累加 {step:.0f} {MU}s 得到的时间的相对误差，随累加次数的变化；两个坐标轴都是对数坐标"),
                 T(f"Five points joined by a line that rises from left to right. After a hundred additions the relative error is "
                   f"about ten times the rounding of one operation; after a million additions it has grown to about ten to the "
                   f"power {exponent}. A dashed line near the bottom marks the rounding of one operation.",
                   f"五个点连成一条从左到右上升的线。累加一百次后，相对误差约为单次运算舍入的十倍；累加一百万次后，增大到约十的 {exponent} 次方。"
                   f"靠近底部的虚线标出单次运算的舍入。"))
    plot = Plot(fig, 40, 14, 380, 160, (1.7, 6.2), (-17.6, -9.6))
    plot.grid([-16.0, -14.0, -12.0, -10.0], [power(-16), power(-14), power(-12), power(-10)], zero=False)
    plot.reference(math.log10(one), T("rounding of one operation", "单次运算的舍入"), above=False)
    points = [(math.log10(row["additions"]), math.log10(v(row["relative_error"]))) for row in rows]
    plot.curve(points, "s1 thick")
    for x, y in points:
        plot.marker(x, y, "s1f")
    plot.xaxis()
    plot.xticks([2.0, 3.0, 4.0, 5.0, 6.0], [power(2), power(3), power(4), power(5), power(6)])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("relative error of the accumulated time", "累加所得时间的相对误差"))])
    fig.note(T("Horizontal axis: number of additions.", "横轴：累加次数。"))
    return fig


def fig_balance() -> Figure:
    d = calc()
    good, wrong = d["checks"]["volt_second_balance"], d["wrong_formula"]
    values = [(v(good["rise"]), v(good["fall"])), (v(wrong["rise"]), v(wrong["fall"]))]
    fig = Figure(226, T("The balance catches the wrong formula: what goes up in a period must come down",
                        "平衡校验抓住了错误的公式：一个周期里升多少，就得降多少"),
                 T("Rise and fall of the inductor current in one period, in amperes, by the formula and by a variant with one mistake",
                   "一个周期内电感电流的上升量和下降量（安），分别按正确公式和带一处错误的公式计算"),
                 T(f"Two pairs of bars. Left, the formula: a rise of {values[0][0]:.1f} A and a fall of {values[0][1]:.1f} A, equal. "
                   f"Right, the variant with the mistake: a rise of {values[1][0]:.1f} A against a fall of {values[1][1]:.1f} A. "
                   f"The two differ, and the check stops the program.",
                   f"两组柱。左边是正确公式：上升 {values[0][0]:.1f} A，下降 {values[0][1]:.1f} A，两者相等。右边是带错误的公式："
                   f"上升 {values[1][0]:.1f} A，下降 {values[1][1]:.1f} A。两者不等，校验让程序停下。"))
    plot = Plot(fig, 40, 20, 380, 140, (0.0, 2.0), (0.0, 1.0))
    plot.grid([0.4, 0.8], ["0.4", unit("0.8", "A")])
    for k, (rise, fall) in enumerate(values):
        plot.bar(k + 0.36, rise, 44.0, "s1f")
        plot.bar(k + 0.64, fall, 44.0, "s2f")
        plot.label(k + 0.36, rise, f"{rise:.1f} A", "middle", dy=-size("small") * 0.5)
        plot.label(k + 0.64, fall, f"{fall:.1f} A", "middle", dy=-size("small") * 0.5)
    plot.xaxis()
    plot.xticks([0.5, 1.5], [T("the formula: passes", "正确公式：通过"), T("with the mistake: refused", "带错误：被拒绝")])
    fig.cursor = size("small") * 0.8
    fig.legend([("box", "s1f", T("rise of the current", "电流上升量")), ("box", "s2f", T("fall of the current", "电流下降量"))])
    return fig


def sweep_row(frequency: float) -> dict:
    return next(row for row in calc()["against_frequency"] if v(row["frequency"]) == frequency)


def sweep_readouts(frequency: float) -> tuple[str, str, str]:
    """Ripple, peak current and the ripple as a share of the load current, as the frame and the read-outs print them."""
    row = sweep_row(frequency)
    return f"{v(row['current_ripple']):.2f} A", f"{v(row['peak_current']):.2f} A", f"{100 * v(row['ripple_share']):.0f} %"


def fig_sweep(frequency: float = DEFAULT_FREQUENCY) -> Figure:
    d, row = calc(), sweep_row(frequency)
    rows = d["against_frequency"]
    load = v(d["operating_point"]["output_current"])
    window = 1e6 * v(d["window"])
    ripple, peak, share = sweep_readouts(frequency)
    kilohertz, period = short(v(row["frequency"]) / 1e3), short(1e6 * v(row["period"]), 1)
    default = sweep_row(DEFAULT_FREQUENCY)
    s = size("small")
    top = 3.0 * s + 6.0
    low_y = top + 96.0 + 3.0 * s
    fig = Figure(low_y + 66.0 + 2.2 * s, T("A sweep: the same function for a list of frequencies, and a picture of the result",
                                           "参数扫描：对一串频率调用同一个函数，再把结果画成图"),
                 T(f"Above: inductor current in amperes over {window:.0f} {MU}s at one switching frequency. Below: its ripple in amperes against the frequency in kilohertz",
                   f"上：某一开关频率下 {window:.0f} {MU}s 内的电感电流（安）。下：纹波（安）随频率（千赫）的变化"),
                 T(f"Two plots. Above, the inductor current at {short(DEFAULT_FREQUENCY / 1e3)} kHz: a triangle wave around "
                   f"{load:.1f} A with a ripple of {v(default['current_ripple']):.2f} A. Below, the ripple for eight switching "
                   f"frequencies from {short(v(rows[0]['frequency']) / 1e3)} to {short(v(rows[-1]['frequency']) / 1e3)} kHz: it falls "
                   f"from {v(rows[0]['current_ripple']):.1f} A to {v(rows[-1]['current_ripple']):.1f} A as the frequency rises, and the point of the frequency shown is marked.",
                   f"两幅图。上图是 {short(DEFAULT_FREQUENCY / 1e3)} kHz 时的电感电流：围绕 {load:.1f} A 的三角波，纹波 "
                   f"{v(default['current_ripple']):.2f} A。下图是八个开关频率（{short(v(rows[0]['frequency']) / 1e3)} 到 "
                   f"{short(v(rows[-1]['frequency']) / 1e3)} kHz）下的纹波：频率升高时从 {v(rows[0]['current_ripple']):.1f} A 降到 "
                   f"{v(rows[-1]['current_ripple']):.1f} A，当前频率对应的点有标记。"),
                 fixed=True)
    fig.text(6.0, s * 1.0, T(f"switching frequency {kilohertz} kHz, period {period} {MU}s", f"开关频率 {kilohertz} kHz，周期 {period} {MU}s"), "s")
    fig.text(6.0, s * 2.45, T(f"ripple {ripple} ({share} of {load:.1f} A), peak {peak}", f"纹波 {ripple}（为 {load:.1f} A 的 {share}），峰值 {peak}"), "s")
    wave = Plot(fig, 40, top, 380, 96, (0.0, window), (1.5, 3.5))
    wave.grid([2.0, 3.0], ["2.0", unit("3.0", "A")], zero=False)
    fig.line(wave.x, wave.py(load), wave.x + wave.w, wave.py(load), "sec dash")
    wave.curve([(1e6 * v(p["time"]), v(p["current"])) for p in row["waveform"]], "s1 thick")
    wave.xaxis()
    wave.xticks([0, 10, 20, 30, 40], ["0", "10", "20", "30", f"40 {MU}s"])
    highest = v(rows[0]["current_ripple"])
    sweep = Plot(fig, 40, low_y, 380, 66, (0.0, 1.06 * v(rows[-1]["frequency"]) / 1e3), (0.0, 1.15 * highest))
    sweep.grid([highest / 2, highest], [f"{highest / 2:.1f}", unit(f"{highest:.1f}", "A")])
    points = [(v(r["frequency"]) / 1e3, v(r["current_ripple"])) for r in rows]
    sweep.curve(points, "s2")
    for x, y in points:
        fig.node(sweep.px(x), sweep.py(y), "s2f")
    sweep.marker(v(row["frequency"]) / 1e3, v(row["current_ripple"]))
    sweep.xaxis()
    sweep.xticks([0, 100, 200, 300, 400], ["0", "100", "200", "300", "400 kHz"])
    fig.cursor = s * 0.6
    fig.legend([("line", "s1", T("inductor current", "电感电流")), ("dash", "sec", T(f"its average, {load:.1f} A", f"平均值 {load:.1f} A")),
                ("line", "s2", T("ripple against frequency", "纹波随频率的变化"))])
    return fig


def sweep_step(frequency: float) -> dict:
    row = sweep_row(frequency)
    kilohertz = short(v(row["frequency"]) / 1e3)

    def alt() -> str:
        ripple, peak, share = sweep_readouts(frequency)
        load = v(calc()["operating_point"]["output_current"])
        return T(f"Switching frequency {kilohertz} kHz: the inductor current is a triangle wave around {load:.1f} A with a ripple of "
                 f"{ripple}, {share} of the average, and a peak of {peak}. The marked point of the lower plot stands at this frequency.",
                 f"开关频率 {kilohertz} kHz：电感电流是围绕 {load:.1f} A 的三角波，纹波 {ripple}，为平均值的 {share}，峰值 {peak}。下图中标出的点位于这个频率。")

    return {
        "number": v(row["frequency"]),
        "value": kit.both(lambda: f"{kilohertz} kHz"),
        "alt": kit.both(alt),
        "readouts": [
            {"label": kit.both(lambda: T("Ripple", "纹波")), "value": kit.both(lambda: sweep_readouts(frequency)[0])},
            {"label": kit.both(lambda: T("Peak current", "峰值电流")), "value": kit.both(lambda: sweep_readouts(frequency)[1])},
            {"label": kit.both(lambda: T("Ripple as a share of the average", "纹波占平均值的比例")), "value": kit.both(lambda: sweep_readouts(frequency)[2])},
        ],
    }


# ---------------------------------------------------------------- lesson 2: Numerical integration of circuit equations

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
                   f"虚线标出 {volts:.0f} V。这种算法的极限步长是 {limit:.2f} 毫秒，即时间常数的两倍。"),
                 fixed=True)
    fig.text(6.0, s * 1.0, T(f"step {step}, {short(ratio)} time constants: {verdict}", f"步长 {step}，为时间常数的 {short(ratio)} 倍：{verdict}"), "s")
    fig.text(6.0, s * 2.45, T(f"each step multiplies the distance to {volts:.0f} V by {factor}", f"每走一步，到 {volts:.0f} V 的距离乘以 {factor}"), "s")
    fig.text(6.0, s * 3.9, T(f"largest error in the window: {error}", f"图示范围内的最大误差：{error}"), "s")
    plot = Plot(fig, 40, top, 380, 150, (0.0, ms(d["stability"]["window"])), (low, high))
    plot.grid([0.0, 12.0, 24.0], ["0", "12", unit("24", "V")])
    fig.line(plot.x, plot.py(volts), plot.x + plot.w, plot.py(volts), "sec dash")
    samples = 120
    window = ms(d["stability"]["window"])
    plot.curve([(window * k / samples, steps_module.exact(window * k / samples, volts, tau)) for k in range(samples + 1)], "ink thick")
    points = [(ms(p["time"]), v(p["voltage"])) for p in row["points"]]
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
            return T(f"Step {step}, {short(ratio)} time constants: unstable. The stepped voltage jumps from one side of {volts:.0f} V to "
                     f"the other and further away at every step; the largest error in the window is {error}.",
                     f"步长 {step}，为时间常数的 {short(ratio)} 倍：不稳定。算出的电压在 {volts:.0f} V 两侧来回跳，每一步都离得更远；图示范围内的最大误差为 {error}。")
        if factor < 0:
            return T(f"Step {step}, {short(ratio)} time constants: stable. The stepped voltage jumps from one side of {volts:.0f} V to the "
                     f"other and closer at every step; the largest error is {error}.",
                     f"步长 {step}，为时间常数的 {short(ratio)} 倍：稳定。算出的电压在 {volts:.0f} V 两侧来回跳，每一步都更靠近；最大误差为 {error}。")
        return T(f"Step {step}, {short(ratio)} time constants: stable. The stepped voltage rises to {volts:.0f} V without crossing it; "
                 f"the largest error against the exact curve is {error}.",
                 f"步长 {step}，为时间常数的 {short(ratio)} 倍：稳定。算出的电压升到 {volts:.0f} V，不越过它；与精确曲线相比的最大误差为 {error}。")

    return {
        "number": ratio,
        "value": kit.both(lambda: T(f"{short(ratio)} time constants", f"时间常数的 {short(ratio)} 倍")),
        "alt": kit.both(alt),
        "readouts": [
            {"label": kit.both(lambda: T("Step", "步长")), "value": kit.both(lambda: stability_readouts(ratio)[0])},
            {"label": kit.both(lambda: T("Largest error", "最大误差")), "value": kit.both(lambda: stability_readouts(ratio)[1])},
            {"label": kit.both(lambda: T("Forward Euler is", "前向欧拉法")), "value": kit.both(lambda: stability_readouts(ratio)[2])},
        ],
    }


def fig_time_scales() -> Figure:
    scales = stepping()["two_time_scales"]
    rows, zoom = scales["per_period"], scales["last_periods"]
    period, natural = 1e6 * v(scales["switching_period"]), 1e6 * v(scales["filter_period"])
    end = ms(rows[-1]["time"])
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
                   f"同一电流的两幅图。上图是 {end:.0f} 毫秒：电流冲到 {highest:.1f} A，以约 {natural:.0f} 微秒的周期摆动几次后稳定下来；"
                   f"开关造成的纹波只表现为线条的粗细。下图把最后 {steps_module.ZOOM_PERIODS * period:.0f} 微秒拉开：三个三角形，每个 "
                   f"{period:.0f} 微秒，纹波 {ripple:.1f} A。"))
    top = Plot(fig, 40, 12, 380, 96, (0.0, end), (-2.0, 12.0))
    top.grid([0.0, 5.0, 10.0], ["0", "5", unit("10", "A")])
    top.curve([(ms(r["time"]), v(r["highest_current"])) for r in rows], "s1")
    top.curve([(ms(r["time"]), v(r["lowest_current"])) for r in rows], "s1")
    top.xticks([0, 1, 2, 3, 4, 5], ["0", "1", "2", "3", "4", "5 ms"])
    start = 1e3 * ms(zoom[0]["time"])
    low = Plot(fig, 40, low_y, 380, 70, (0.0, steps_module.ZOOM_PERIODS * period), (2.1, 2.9))
    low.grid([2.3, 2.7], ["2.3", unit("2.7", "A")], zero=False)
    low.curve([(1e3 * ms(p["time"]) - start, v(p["current"])) for p in zoom], "s1 thick")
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
    "p1-chain": fig_chain,
    "p1-prefix": fig_prefix,
    "p1-calls": fig_calls,
    "p1-rounding": fig_rounding,
    "p1-balance": fig_balance,
    "p2-steps": fig_steps,
    "p2-one-step": fig_one_step,
    "p2-order": fig_order,
    "p2-time-scales": fig_time_scales,
    "p2-checks": fig_checks,
}

INTERACTIVE = {
    "p1-sweep": {
        "parameter": {"id": "frequency", "kind": "range", "label": lambda: T("Switching frequency", "开关频率")},
        "steps": [v(row["frequency"]) for row in calc()["against_frequency"]], "default": DEFAULT_FREQUENCY,
        "frame": fig_sweep, "describe": sweep_step,
    },
    "p2-stability": {
        "parameter": {"id": "step", "kind": "range", "label": lambda: T("Step of forward Euler", "前向欧拉法的步长")},
        "steps": [v(row["step_ratio"]) for row in stepping()["against_step_ratio"]], "default": DEFAULT_RATIO,
        "frame": fig_stability, "describe": stability_step,
    },
}


def build() -> dict[str, str]:
    return kit.build(OUT, FIGURES, INTERACTIVE)


if __name__ == "__main__":
    kit.main(__doc__, OUT, FIGURES, INTERACTIVE, "scripts/build_computation_figures.py")
