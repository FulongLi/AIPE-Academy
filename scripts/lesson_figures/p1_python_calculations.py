"""Figures of the lesson "Python for engineering calculations" (a module of scripts/build_lesson_figures.py).

Every value and curve is what labs/foundations/engineering_calculation.py computes with its default inputs. The figure
p1-sweep is interactive: one frame per switching frequency, on one canvas. The chain of a calculation and the calls of
a function are diagrams of values, drawn as boxes of text; the lesson shows no circuit and no block diagram.
"""
from __future__ import annotations

import functools
import math

import engineering_calculation as calc_module
from figure_style import wrap
from figure_tools import MINUS, MU, OMEGA, Figure, Plot, T, both, narrow, size, unit, units, v

OUT = "assets/foundations/computation"
PREFIX = "p1-"
DEFAULT_FREQUENCY = 100e3
SUPERSCRIPT = str.maketrans("-0123456789", "\u207b\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079")


@functools.lru_cache(maxsize=None)
def calc() -> dict:
    return calc_module.analyse()


def short(value: float, digits: int = 2) -> str:
    """A value without trailing zeros: 10, 13.3, 0.25, 2.5."""
    return f"{value:.{digits}f}".rstrip("0").rstrip(".")


def power(exponent: int) -> str:
    """A power of ten as a tick label."""
    return "10" + str(exponent).translate(SUPERSCRIPT)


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
                         "一次计算是一条链：已知量、公式、结果，以及能叫停它的检查"),
                 T("The ripple of the small converter, as the program of this lesson computes it; every value with its unit",
                   "小型变换器的纹波，按本课程序的算法；每个数值都带着单位"),
                 T(f"Four boxes one below the other, joined by arrows. Givens: {', '.join(g)}. Formulas: the duty cycle is the "
                   f"output voltage over the input voltage; the rise of the current is the voltage across the inductor times "
                   f"the duty cycle, over inductance times frequency; the voltage ripple is the rise over eight times frequency "
                   f"times capacitance. Results: duty cycle {v(point['duty']):.1f}, current ripple {amps}, voltage ripple "
                   f"{millivolts}. Checks: rise equals fall, the summed charge gives the same voltage ripple, power in equals power out.",
                   f"四个方框自上而下排列，用箭头相连。已知量：{'、'.join(g)}。公式：占空比等于输出电压除以输入电压；电流的上升量等于"
                   f"电感两端电压乘以占空比，再除以电感与频率之积；电压纹波等于上升量除以八倍的频率与电容之积。结果：占空比 "
                   f"{v(point['duty']):.1f}，电流纹波 {amps}，电压纹波 {millivolts}。检查：上升量等于下降量，累加的电荷给出同样的电压纹波，输入功率等于输出功率。"))
    stack(fig, [
        (T("Givens, each with its unit", "已知量，各带单位"), [T(",  ", "、").join(g)]),
        (T("Formulas, in SI units throughout", "公式，全程使用国际单位"),
         [f"duty = v_out / v_in", f"rise = (v_in {MINUS} v_out) \u00d7 duty / (inductance \u00d7 frequency)",
          T("voltage ripple", "电压纹波") + " = rise / (8 \u00d7 frequency \u00d7 capacitance)"]),
        (T("Results, each with its unit", "结果，各带单位"),
         [T(f"duty cycle {v(point['duty']):.1f}", f"占空比 {v(point['duty']):.1f}"), T(f"current ripple {amps}", f"电流纹波 {amps}"),
          T(f"voltage ripple {millivolts}", f"电压纹波 {millivolts}")]),
        (T("Checks: a second route to the same number", "检查：用另一条路算出同一个数"),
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


def millivolts(volts: float) -> str:
    """A voltage in millivolts with one decimal, or with two where one would hide a digit: 5.0 mV, 1.25 mV."""
    value = 1e3 * volts
    return f"{value:.1f} mV" if abs(value - round(value, 1)) < 1e-9 else f"{value:.2f} mV"


def call_rows() -> list[tuple[str, str, str]]:
    return [(row["call"], f"{v(row['current_ripple']):.2f} A", millivolts(v(row["voltage_ripple"]))) for row in calc()["calls"]]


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
    notes = [T("every argument at its default", "所有参数取默认值"), T("one argument named, the rest default" if narrow() else "one argument named, the others at their defaults", "指明一个参数，其余取默认值"),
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
    exponent = power(math.floor(math.log10(v(last["relative_error"]))))
    times = v(rows[0]["relative_error"]) / one
    fig = Figure(240, T("Every addition rounds a little, and the roundings pile up",
                        "每做一次加法都有一点舍入，舍入会越积越多"),
                 T(f"Relative error of a time built by adding {step:.0f} {MU}s again and again, against the number of additions; both axes logarithmic",
                   f"反复累加 {step:.0f} {MU}s 得到的时间的相对误差，随累加次数的变化；两个坐标轴都是对数坐标"),
                 T(f"Five points joined by a line that rises from left to right. After a hundred additions the relative error is "
                   f"about {times:.0f} times the rounding of one operation; after a million additions it has grown to about "
                   f"{exponent}. A dashed line near the bottom marks the rounding of one operation.",
                   f"五个点连成一条从左到右上升的线。累加一百次后，相对误差约为单次运算舍入的 {times:.0f} 倍；累加一百万次后，增大到约 {exponent}。"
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
                        "平衡检查抓住了错误的公式：一个周期里升多少，就得降多少"),
                 T("Rise and fall of the inductor current in one period, in amperes, by the formula and by a variant with one mistake",
                   "一个周期内电感电流的上升量和下降量（安），分别按正确公式和带一处错误的公式计算"),
                 T(f"Two pairs of bars. Left, the formula: a rise of {values[0][0]:.1f} A and a fall of {values[0][1]:.1f} A, equal. "
                   f"Right, the variant with the mistake: a rise of {values[1][0]:.1f} A against a fall of {values[1][1]:.1f} A. "
                   f"The two differ, and the check stops the program.",
                   f"两组柱。左边是正确公式：上升 {values[0][0]:.1f} A，下降 {values[0][1]:.1f} A，两者相等。右边是带错误的公式："
                   f"上升 {values[1][0]:.1f} A，下降 {values[1][1]:.1f} A。两者不等，检查让程序停下。"))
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
        "value": both(lambda: f"{kilohertz} kHz"),
        "alt": both(alt),
        "readouts": [
            {"label": both(lambda: T("Ripple", "纹波")), "value": both(lambda: sweep_readouts(frequency)[0])},
            {"label": both(lambda: T("Peak current", "峰值电流")), "value": both(lambda: sweep_readouts(frequency)[1])},
            {"label": both(lambda: T("Ripple as a share of the average", "纹波占平均值的比例")), "value": both(lambda: sweep_readouts(frequency)[2])},
        ],
    }


FIGURES = {
    "p1-chain": fig_chain,
    "p1-prefix": fig_prefix,
    "p1-calls": fig_calls,
    "p1-rounding": fig_rounding,
    "p1-balance": fig_balance,
    "p1-sweep": fig_sweep,
}

INTERACTIVE = {
    "p1-sweep": {
        "parameter": {"id": "frequency", "kind": "range", "label": lambda: T("Switching frequency", "开关频率")},
        "steps": [v(row["frequency"]) for row in calc()["against_frequency"]], "default": DEFAULT_FREQUENCY,
        "frame": fig_sweep, "describe": sweep_step,
    },
}
