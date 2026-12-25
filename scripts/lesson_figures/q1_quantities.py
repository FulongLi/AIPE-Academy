"""Figures of the lesson "Quantities, units and engineering estimation" (a module of scripts/build_lesson_figures.py).

Every number is what labs/foundations/quantities_estimation.py computes with its default inputs. The figure
q1-efficiency is interactive: one frame per efficiency of the inverter, on one canvas. There is no circuit in this
lesson; the figures are scales, bars and a cancellation of units, drawn with the primitives of the figure style.
"""
from __future__ import annotations

import functools
import math

import quantities_estimation as lab_module
from figure_style import text_width, wrap
from figure_tools import MINUS, MU, OMEGA, Figure, Plot, T, both, narrow, size, sym, units, v

OUT = "assets/foundations/quantities-and-measurement"
PREFIX = "q1-"
DEFAULT_EFFICIENCY = 0.98
SUPERSCRIPT = str.maketrans("-0123456789", "\u207b\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079")
TIMES, DOT = "\u00d7", "\u00b7"


@functools.lru_cache(maxsize=None)
def lab() -> dict:
    return lab_module.analyse()


def pre(value: float, unit_name: str, digits: int = 0) -> str:
    """A value with its prefix, as the lesson prints it: 0.00015 H -> 150 uH."""
    e = lab_module.engineering(value)
    return f"{e['mantissa']:.{digits}f} {e['prefix']}{OMEGA if unit_name == 'Ohm' else unit_name}"


def qpre(quantity: dict, digits: int = 0) -> str:
    return pre(v(quantity), quantity["unit"], digits)


def power_of_ten(exponent: int) -> str:
    return "1" if exponent == 0 else "10" + str(exponent).translate(SUPERSCRIPT)


def em(kind: str = "small") -> float:
    return size(kind)


def ticks(fig: Figure, plot: Plot, y: float, values: list[float], labels: list[str], cls: str = "s secf") -> None:
    """Labels under a scale; the first begins and the last ends at its tick, so that neither leaves the canvas."""
    for k, (value, label) in enumerate(zip(values, labels)):
        x = plot.px(value)
        half = text_width(label, "small") / 2.0
        anchor = "start" if x - half < 2.0 else "end" if x + half > 438.0 else "middle"
        fig.text(x, y, label, cls, anchor)


def paragraph(fig: Figure, x: float, y: float, content: str, width: float, cls: str = "s") -> float:
    """Wrapped small text; returns the baseline of its last line."""
    for k, line in enumerate(wrap(content, "small", width)):
        if k:
            y += em() * 1.4
        fig.text(x, y, line, cls)
    return y


SCALE_NAMES = {
    "switching period": "开关周期", "capacitance": "电容", "inductance": "电感", "load current": "负载电流",
    "load resistance": "负载电阻", "output voltage": "输出电压", "input voltage": "输入电压", "output power": "输出功率",
    "switching frequency": "开关频率", "output frequency": "输出频率", "AC voltage": "交流电压",
    "DC voltage": "直流电压",
}


def fig_scale() -> Figure:
    scale = lab()["scale"]
    rows = scale["quantities"]
    decades = v(scale["decades_spanned"])
    low, high = rows[0]["quantity"], next(r for r in rows if r["name"] == "switching frequency")["quantity"]
    pitch = em() * 1.75
    top = em() * 0.6
    height = top + len(rows) * pitch + em() * 4.6
    fig = Figure(height, T(f"From {qpre(low)} to {qpre(high)}: the numbers of this course span {decades:.0f} powers of ten",
                           f"从 {qpre(low)} 到 {qpre(high)}：本课程的数值跨越 {decades:.0f} 个数量级"),
                 T("Each quantity stands where its number in SI units lies on a scale of powers of ten; a prefix names every third power",
                   "每个量按它以 SI 单位表示的数值排在 10 的幂次刻度上；每隔三次幂有一个词头"),
                 T(f"A scale of powers of ten from a millionth to a million, with the prefixes micro, milli, kilo and mega at every "
                   f"third power. Nine dots for the small converter: its switching period of {qpre(low)}, its capacitance and "
                   f"inductance near a ten-thousandth, its current, resistance, voltages and power between one and a hundred, and "
                   f"its switching frequency of {qpre(high)}. Four dots for the inverter: 50 Hz, 400 V, 800 V and 10 kW.",
                   f"从百万分之一到一百万的 10 的幂次刻度，每隔三次幂标出词头：微、毫、千、兆。小型变换器有九个点：开关周期 {qpre(low)}，"
                   f"电容和电感在万分之一附近，电流、电阻、电压和功率在 1 到 100 之间，开关频率 {qpre(high)}。逆变器有四个点：50 Hz、400 V、800 V 和 10 kW。"))
    plot = Plot(fig, 14, top, 412, len(rows) * pitch, (-6.0, 6.0), (0.0, 1.0))
    base = plot.y + plot.h
    for decade in range(-6, 7):
        fig.line(plot.px(decade), plot.y, plot.px(decade), base + (em() * 0.3 if decade % 3 == 0 else 0.0), "grid thin")
    gap = units(8)
    for k, row in enumerate(rows):
        x, y = plot.px(v(row["decades_from_one"])), plot.y + (k + 0.5) * pitch
        digits = 1 if v(row["quantity"]) in (2.5, 4.8) else 0
        label = T(row["name"], SCALE_NAMES[row["name"]]) + " " + qpre(row["quantity"], digits)
        width = text_width(label, "small")
        if x + gap + width <= 436.0:
            fig.text(x + gap, y + em() * 0.35, label, "s")
        else:
            fig.text(x - gap, y + em() * 0.35, label, "s", "end")
        fig.dot(x, y, "s1f" if row["group"] == "converter" else "s2f")
    names = {-6: (MU, T("micro", "微")), -3: ("m", T("milli", "毫")), 0: ("", ""), 3: ("k", T("kilo", "千")), 6: ("M", T("mega", "兆"))}
    for exponent, (symbol, name) in names.items():
        ticks(fig, plot, base + em() * 1.3, [exponent], [power_of_ten(exponent)])
        if symbol:
            ticks(fig, plot, base + em() * 2.7, [exponent], [symbol if narrow() else f"{symbol} ({name})"], "s")
    fig.see(base + em() * 3.0)
    fig.cursor = em() * 0.4
    fig.legend([("dot", "s1f", T("the small converter", "小型变换器")), ("dot", "s2f", T("the inverter", "逆变器"))])
    return fig


def fig_units() -> Figure:
    b = lab()["built_from_units"]
    volts, amps, period = qpre(b["voltage_across_the_inductor_while_on"]), qpre(b["current"], 1), qpre(b["period"])
    rows = [
        ("W", f"V {DOT} A", f"{volts} {TIMES} {amps} = {qpre(b['power'])}", T("voltage times current", "电压乘电流")),
        (OMEGA, "V / A", f"{volts} / {amps} = {qpre(b['resistance'], 1)}", T("voltage per current", "电压除以电流")),
        ("J", f"W {DOT} s", f"{qpre(b['power'])} {TIMES} {period} = {qpre(b['energy_to_the_load_in_one_period'])}", T("power times time", "功率乘时间")),
        ("C", f"A {DOT} s", f"{amps} {TIMES} {period} = {qpre(b['charge_in_one_period'])}", T("current times time", "电流乘时间")),
        ("F", "C / V", f"{qpre(b['charge_of_the_capacitor'], 1)} / {volts} = {qpre(lab()['inputs']['capacitance'])}", T("charge per voltage", "电荷除以电压")),
        ("H", f"V {DOT} s / A", f"{volts} {TIMES} {qpre(b['on_time'])} / {v(b['current_ripple']):.1f} A = {qpre(lab()['inputs']['inductance'])}",
         T("voltage times time per current", "电压乘时间除以电流")),
    ]
    two_lines = narrow()
    pitch = em("text") * (3.9 if two_lines else 2.2)
    fig = Figure(len(rows) * pitch + 8.0, T("Six derived units, each built from volts, amperes and seconds", "六个导出单位，都由伏、安、秒组成"),
                 T("How each unit is built, and the same arithmetic with the numbers of the small converter",
                   "每个单位的组成，以及用小型变换器的数值做的同一个运算"),
                 T("Six rows. The watt is a volt times an ampere: 12 V times 2.5 A is 30 W. The ohm is a volt per ampere. The joule is "
                   "a watt times a second. The coulomb is an ampere times a second. The farad is a coulomb per volt. The henry is a "
                   "volt times a second per ampere. Each row repeats the arithmetic with the numbers of the small converter.",
                   "共六行。瓦是伏乘安：12 V 乘 2.5 A 等于 30 W。欧是伏除以安。焦是瓦乘秒。库是安乘秒。法是库除以伏。亨是伏乘秒除以安。"
                   "每一行都用小型变换器的数值重复这个运算。"))
    chip = em("text") * 2.2
    for k, (symbol, built, example, words) in enumerate(rows):
        y = 4.0 + k * pitch
        fig.rect(8, y, chip, em("text") * 1.7, "accent f", units(4))
        fig.text(8 + chip / 2, y + em("text") * 1.2, symbol, "t", "middle")
        fig.text(8 + chip + units(10), y + em("text") * 1.2, f"= {built}")
        if two_lines:
            fig.text(8 + chip + units(10), y + em("text") * 2.75, example, "s secf")
            fig.text(432, y + em("text") * 1.2, words, "s secf", "end")
        else:
            fig.text(128, y + em("text") * 1.2, words, "s secf")
            fig.text(432, y + em("text") * 1.2, example, "s", "end")
    return fig


def fig_prefixes() -> Figure:
    prefixes = lab()["prefixes"]
    names = {"pico": "皮", "nano": "纳", "micro": "微", "milli": "毫", "kilo": "千", "mega": "兆"}
    e = em()
    row = e * (7.2 if narrow() else 5.4)
    ladder = e * 5.0
    fig = Figure(ladder + len(prefixes["slips"]) * row + e * 1.5,
                 T("A prefix is a power of ten, and the wrong one costs a factor of 1000", "词头就是 10 的幂；用错一个，结果差 1000 倍"),
                 T("The prefixes from pico to mega on a scale of powers of ten, and two results with one prefix misread",
                   "从皮到兆的词头排在 10 的幂次刻度上，以及读错一个词头的两个结果"),
                 T("A scale from ten to the minus twelve to ten to the six with a prefix at every third power: pico, nano, micro, "
                   "milli, none, kilo, mega. Below it two examples. With microfarads read as millifarads, the energy of the "
                   "capacitor moves three powers of ten to the right, from 7.2 millijoules to 7.2 joules. With kilohertz read as "
                   "megahertz, the switching period moves three powers to the left, from 10 microseconds to 10 nanoseconds.",
                   "从 10 的负 12 次方到 10 的 6 次方的刻度，每隔三次幂有一个词头：皮、纳、微、毫、无词头、千、兆。下面是两个例子："
                   "把微法读成毫法，电容的能量向右移动三个数量级，从 7.2 毫焦变成 7.2 焦；把千赫读成兆赫，开关周期向左移动三个数量级，从 10 微秒变成 10 纳秒。"))
    plot = Plot(fig, 14, 0, 412, ladder + len(prefixes["slips"]) * row, (-12.0, 6.0), (0.0, 1.0))
    for entry in prefixes["table"]:
        exponent = entry["power_of_ten"]
        fig.line(plot.px(exponent), ladder - e * 0.5, plot.px(exponent), plot.y + plot.h, "grid thin")
        ticks(fig, plot, e * 1.3, [exponent], [entry["symbol"] or MINUS], "t")
        ticks(fig, plot, e * 2.7, [exponent], [T(entry["name"], names.get(entry["name"], "")) if entry["name"] else T("none", "无")])
        ticks(fig, plot, e * 4.1, [exponent], [power_of_ten(exponent)])
    texts = [
        T(f"{MU}F read as mF: the energy of the capacitor", f"把 {MU}F 读成 mF：电容的能量"),
        T("kHz read as MHz: the switching period", "把 kHz 读成 MHz：开关周期"),
    ]
    for k, (slip, text) in enumerate(zip(prefixes["slips"], texts)):
        y = ladder + k * row
        right, wrong = math.log10(v(slip["right"])), math.log10(v(slip["wrong"]))
        factor = v(slip["wrong_over_right"])
        tail = f"{TIMES}\u00a0{factor:.0f}" if factor > 1 else f"{TIMES}\u00a01/{1 / factor:.0f}"
        line = paragraph(fig, 6, y + e * 1.2, f"{text}{T(', ', '，')}{tail}", 428.0) + e * 1.3
        direction = 1.0 if wrong > right else -1.0
        fig.arrow(plot.px(right) + direction * units(7), line, plot.px(wrong) - direction * units(7), line, "sec", "secf")
        fig.dot(plot.px(right), line, "s1f")
        fig.dot(plot.px(wrong), line, "s2f")
        fig.text(plot.px(right), line + e * 1.6, qpre(slip["right"], 1 if "energy" in slip["name"] else 0), "s", "middle")
        fig.text(plot.px(wrong), line + e * 1.6, qpre(slip["wrong"], 1 if "energy" in slip["name"] else 0), "s", "middle")
    fig.cursor = e * 0.4
    fig.legend([("dot", "s1f", T("the result that was meant", "本来要算的结果")), ("dot", "s2f", T("the result with the wrong prefix", "词头读错后的结果"))])
    return fig


def fraction(fig: Figure, x: float, y: float, top: list[tuple[str, str]], bottom: list[tuple[str, str]], e: float) -> None:
    """A fraction of unit symbols centred at x; a token is (text, class of its strike or '')."""
    for row, tokens in ((y - e * 0.45, top), (y + e * 0.95, bottom)):
        start = x - (len(tokens) - 1) * e * 0.4
        for k, (text, strike) in enumerate(tokens):
            tx = start + k * e * 0.8
            fig.text(tx, row, text, "", "middle")
            if strike:
                fig.line(tx - e * 0.42, row + e * 0.12, tx + e * 0.42, row - e * 0.78, strike + " thin")
    half = max(len(top), len(bottom)) * e * 0.4 + e * 0.25
    fig.line(x - half, y - e * 0.12, x + half, y - e * 0.12, "ink thin")


def fig_check() -> Figure:
    checks = {row["units_put_in"]: row for row in lab()["unit_checks"]}
    i = lab()["inputs"]
    r, c, l = qpre(i["load_resistance"], 1), qpre(i["capacitance"]), qpre(i["inductance"])
    e = em("text")
    v_, a_, s_, d_ = ("V", "s1"), ("A", "s2"), ("s", ""), (DOT, "")
    panels = [
        (sym("R") + sym("C") + f" = {r} {TIMES} {c}", (OMEGA, DOT, "F"), ([v_], [a_]), ([a_, d_, s_], [v_]), "s",
         T(f"a time: {qpre(checks['Ohm*F']['value'])}", f"是时间：{qpre(checks['Ohm*F']['value'])}"), True),
        (sym("L") + "/" + sym("R") + f" = {l} / {r}", ("H", "/", OMEGA), ([v_, d_, s_], [a_]), ([a_], [v_]), "s",
         T(f"a time: {qpre(checks['H/Ohm']['value'], 2)}", f"是时间：{qpre(checks['H/Ohm']['value'], 2)}"), True),
        (sym("R") + "/" + sym("L") + f" = {r} / {l}", (OMEGA, "/", "H"), ([v_], [a_]), ([a_], [v_, d_, s_]), "1/s",
         T("not a time: the wrong formula", "不是时间：公式用错了"), False),
    ]
    stacked = narrow()
    pitch_y = e * 7.4
    width = 428.0 if stacked else 142.0
    fig = Figure((len(panels) * pitch_y if stacked else pitch_y) + 6.0,
                 T("Carry the units through: what is left says what the result is",
                   "把单位一路带着算：能约掉的约掉，剩下的单位说明结果是什么量"),
                 T("Three formulas with their units written as volts, amperes and seconds; equal units above and below a line cancel",
                   "三个公式，单位都写成伏、安、秒；分数线上下相同的单位互相约掉"),
                 T("Three calculations of units. A resistance times a capacitance: volts per ampere times ampere seconds per volt; "
                   "the volts cancel, the amperes cancel, and seconds are left, so the result is a time. An inductance divided by a "
                   "resistance: volt seconds per ampere times amperes per volt; again seconds are left. A resistance divided by an "
                   "inductance leaves one over seconds, which is not a time: that formula cannot be a time constant.",
                   "三个单位运算。电阻乘电容：伏每安乘以安秒每伏，伏约掉，安约掉，剩下秒，所以结果是时间。电感除以电阻：伏秒每安乘以安每伏，"
                   "剩下的还是秒。电阻除以电感剩下秒分之一，不是时间：这个公式不可能是时间常数。"))
    for k, (head, (u1, op, u2), first, second, left, result, good) in enumerate(panels):
        x0 = 8.0 if stacked else 6.0 + k * (width + 4.0)
        y0 = 4.0 + (k * pitch_y if stacked else 0.0)
        fig.rect(x0 - 4, y0, width, pitch_y - e * 0.6, "neutral f", units(6))
        fig.text(x0 + e * 0.4, y0 + e * 1.4, head, "", raw=True)
        mid = y0 + e * 3.7
        x = x0 + e * 0.4

        def place(half: float, gap: float = 0.35) -> float:
            """The centre of the next element of the line, which is `half` em wide on each side."""
            nonlocal x
            centre = x + e * half
            x = centre + e * (half + gap)
            return centre

        for token in (u1, op, u2, "="):
            fig.text(place(0.4, 0.2), mid, token, "", "middle")
        for group, after in ((first, DOT), (second, "=")):
            fraction(fig, place(0.4 * max(len(group[0]), len(group[1])) + 0.25), mid, *group, e)
            fig.text(place(0.3), mid, after, "", "middle")
        box = text_width(left, "title") + e * 0.8
        if good:
            fig.rect(x, mid - e * 1.15, box, e * 1.6, "accent f", units(4))
        fig.text(x + box / 2, mid, left, "t", "middle")
        fig.text(x0 + e * 0.4, y0 + e * 6.1, result, "s secf")
    fig.cursor = e * 0.3
    fig.legend([("line", "s1", T("volts cancel", "伏约掉")), ("line", "s2", T("amperes cancel", "安约掉"))])
    return fig


def fig_tolerance() -> Figure:
    i = lab()["inputs"]
    rows = lab()["tolerance"]
    names = [T("time constant ", "时间常数 ") + sym("R") + sym("C"), T("time constant ", "时间常数 ") + sym("L") + "/" + sym("R"),
             T("energy of the capacitor, ", "电容的能量 ") + sym("C") + sym("V") + "\u00b2/2"]
    digits = [(0, 0, 0), (1, 1, 1), (2, 2, 2)]
    e = em()
    pitch = e * 4.6
    r_tol, s_tol = 100 * v(i["resistor_tolerance"]), 100 * v(i["storage_tolerance"])
    fig = Figure(len(rows) * pitch + e * 2.2,
                 T(f"Parts of \u00b1{r_tol:.0f} % and \u00b1{s_tol:.0f} % leave a result two digits at most",
                   f"\u00b1{r_tol:.0f} % 和 \u00b1{s_tol:.0f} % 的元件，使结果最多只有两位有效数字"),
                 T(f"Range of three results relative to the nominal value: resistor \u00b1{r_tol:.0f} %, inductor and capacitor \u00b1{s_tol:.0f} % (assumed), each at the end of its range",
                   f"三个结果相对标称值的范围：电阻 \u00b1{r_tol:.0f} %，电感和电容 \u00b1{s_tol:.0f} %（假设值），各自取到范围的端点"),
                 T(f"Three horizontal bars around a dashed line at the nominal value. The time constant of resistor and capacitor, "
                   f"nominally {qpre(rows[0]['nominal'])}, can lie between {qpre(rows[0]['lowest'])} and {qpre(rows[0]['highest'])}. "
                   f"The time constant of inductor and resistor, nominally {qpre(rows[1]['nominal'], 1)}, between "
                   f"{qpre(rows[1]['lowest'], 1)} and {qpre(rows[1]['highest'], 1)}. The energy of the capacitor, nominally "
                   f"{qpre(rows[2]['nominal'], 1)}, between {qpre(rows[2]['lowest'], 2)} and {qpre(rows[2]['highest'], 2)}.",
                   f"围绕标称值虚线的三条水平条。电阻和电容的时间常数标称 {qpre(rows[0]['nominal'])}，可能在 {qpre(rows[0]['lowest'])} 到 "
                   f"{qpre(rows[0]['highest'])} 之间。电感和电阻的时间常数标称 {qpre(rows[1]['nominal'], 1)}，在 {qpre(rows[1]['lowest'], 1)} 到 "
                   f"{qpre(rows[1]['highest'], 1)} 之间。电容的能量标称 {qpre(rows[2]['nominal'], 1)}，在 {qpre(rows[2]['lowest'], 2)} 到 {qpre(rows[2]['highest'], 2)} 之间。"))
    plot = Plot(fig, 14, 0, 412, len(rows) * pitch, (0.5, 1.5), (0.0, 1.0))
    base = plot.y + plot.h
    for value in (0.6, 0.8, 1.2, 1.4):
        fig.line(plot.px(value), e * 0.4, plot.px(value), base, "grid thin")
    for k, (row, name, (dn, dl, dh)) in enumerate(zip(rows, names, digits)):
        y = k * pitch
        fig.text(6, y + e * 1.3, name, "s", raw=True)
        low, high = plot.px(v(row["lowest_relative"])), plot.px(v(row["highest_relative"]))
        bar = y + e * 3.2
        fig.line(plot.px(1.0), y + e * 1.8, plot.px(1.0), y + pitch, "sec dash")  # the nominal value, clear of the row's name
        fig.fill_rect(low, bar - e * 0.45, high - low, e * 0.9, "t1", units(3))
        fig.line(low, bar, high, bar, "s1 thick")
        for x in (low, high):
            fig.line(x, bar - e * 0.45, x, bar + e * 0.45, "s1 thick")
        fig.dot(plot.px(1.0), bar, "inkf")
        fig.text(low - units(6), bar + e * 0.35, qpre(row["lowest"], dl), "s num", "end")
        fig.text(high + units(6), bar + e * 0.35, qpre(row["highest"], dh), "s num")
        fig.text(plot.px(1.0) + units(6), bar - e * 0.85, qpre(row["nominal"], dn), "s num")
    ticks(fig, plot, base + e * 1.3, [0.6, 0.8, 1.0, 1.2, 1.4],
          [f"{MINUS}40 %", f"{MINUS}20 %", T("nominal", "标称值"), "+20 %", "+40 %"])
    fig.see(base + e * 1.6)
    return fig


def estimate_rows() -> list[tuple[str, str, float]]:
    """Name, 'estimate / exact' and the ratio of every estimate, as the figure prints them."""
    results = lab()["estimates"]["results"]
    names = [T("energy of the inductor", "电感的能量"), T("energy of the capacitor", "电容的能量"),
             T("charge in one period" if narrow() else "charge in one switching period", "一个开关周期通过的电荷"),
             T("running time on battery" if narrow() else "running time from the battery", "电池供电的时间")]
    digits = [(0, 0), (0, 1), (0, 0), (1, 1)]
    rows = []
    for row, name, (de, dx) in zip(results, names, digits):
        if row["exact"]["unit"] == "h":
            pair = (f"{v(row['estimate']):.{de}f} h", f"{v(row['exact']):.{dx}f} h")
        else:
            pair = (qpre(row["estimate"], de), qpre(row["exact"], dx))
        rows.append((name, f"{pair[0]} / {pair[1]}", v(row["estimate_over_exact"])))
    return rows


def fig_estimate() -> Figure:
    band = v(lab()["estimates"]["band"])
    slip = v(lab()["prefixes"]["slips"][0]["wrong_over_right"])
    rows = estimate_rows()
    e = em()
    pitch = e * 3.1
    fig = Figure((len(rows) + 1) * pitch + e * 2.4,
                 T(f"An estimate with one digit per input usually lands within a factor of {band:.0f}; a prefix slip is off by {slip:.0f}",
                   f"每个输入只取一位数字的估算，偏差通常在 {band:.0f} 倍以内；词头读错则差 {slip:.0f} 倍"),
                 T("Estimate divided by exact value, on a scale of powers of ten; the band is what an estimate may miss by",
                   "估算值除以精确值，画在 10 的幂次刻度上；色带是估算允许的偏差范围"),
                 T(f"Four dots close to one on a scale from a tenth to a thousand, all inside a band from a third to three: the "
                   f"energy of the inductor estimated at {rows[0][2]:.2f} times its exact value, the energy of the capacitor at "
                   f"{rows[1][2]:.2f}, the charge of one period at {rows[2][2]:.2f} and the running time from the battery at "
                   f"{rows[3][2]:.2f}. A fifth dot far to the right, at {slip:.0f}, is a result with a misread prefix.",
                   f"在从 0.1 到 1000 的刻度上，四个点都靠近 1，落在三分之一到 3 的色带内：电感能量的估算是精确值的 {rows[0][2]:.2f} 倍，"
                   f"电容能量 {rows[1][2]:.2f} 倍，一个周期的电荷 {rows[2][2]:.2f} 倍，电池供电时间 {rows[3][2]:.2f} 倍。"
                   f"第五个点远在右边的 {slip:.0f} 处，是词头读错后的结果。"))
    plot = Plot(fig, 14, 0, 412, (len(rows) + 1) * pitch, (-1.0, 3.0), (0.0, 1.0))
    base = plot.y + plot.h
    plot.band(-math.log10(band), math.log10(band), "t1")
    for decade in range(-1, 4):
        fig.line(plot.px(decade), 0, plot.px(decade), base, "sec dash" if decade == 0 else "grid thin")
    for k, (name, pair, ratio) in enumerate(rows):
        y = k * pitch
        x = plot.px(math.log10(ratio))
        left = plot.px(math.log10(band)) + units(8)
        fig.text(left, y + e * 1.25, name, "s")
        fig.text(left, y + e * 2.55, f"{pair} = {ratio:.2f}", "s secf")
        fig.dot(x, y + e * 1.5, "s1f")
    y = len(rows) * pitch
    fig.dot(plot.px(math.log10(slip)), y + e * 1.5, "s2f")
    fig.text(plot.px(math.log10(slip)) - units(9), y + e * 1.25, T("a misread prefix", "读错一个词头"), "s", "end")
    fig.text(plot.px(math.log10(slip)) - units(9), y + e * 2.55, f"{TIMES} {slip:.0f}", "s secf", "end")
    ticks(fig, plot, base + e * 1.3, [-1, 0, 1, 2, 3], ["0.1", "1", "10", "100", "1000"])
    fig.see(base + e * 1.6)
    fig.cursor = e * 0.4
    fig.legend([("dot", "s1f", T("estimate over exact value", "估算值除以精确值")),
                ("box", "t1", T(f"within a factor of {band:.0f}", f"{band:.0f} 倍以内"))])
    return fig


def efficiency_row(efficiency: float) -> dict:
    return next(row for row in lab()["against_efficiency"] if v(row["efficiency"]) == efficiency)


def efficiency_readouts(efficiency: float) -> tuple[str, str, str]:
    """Input power, loss and the heat of one hour, as the frame and the read-outs print them."""
    row = efficiency_row(efficiency)
    return (f"{v(row['input_power']) / 1e3:.2f} kW", f"{v(row['loss']):.0f} W",
            f"{v(row['heat_in_one_hour_in_kilowatt_hours']):.2f} kWh")


def fig_efficiency(efficiency: float = DEFAULT_EFFICIENCY) -> Figure:
    row = efficiency_row(efficiency)
    output = v(row["output_power"]) / 1e3
    largest = max(v(r["input_power"]) for r in lab()["against_efficiency"]) / 1e3
    worst = max(v(r["loss"]) for r in lab()["against_efficiency"]) / 1e3
    power, loss, heat = efficiency_readouts(efficiency)
    percent = f"{100 * efficiency:.0f} %"
    e = em()
    bar = e * 1.5
    y1 = e * 5.6
    y2 = y1 + bar + e * 4.3
    fig = Figure(y2 + bar + e * 2.0,
                 T("A few percent of efficiency decide how much heat has to be led away", "效率差几个百分点，就决定了要带走多少热量"),
                 T(f"Input power, output power and loss of the inverter at {output:.0f} kW output, for one efficiency",
                   f"逆变器输出 {output:.0f} kW 时的输入功率、输出功率和损耗，对应一个效率"),
                 T(f"Two bars for an efficiency of {100 * DEFAULT_EFFICIENCY:.0f} %. The upper bar is the input power: a long part "
                   f"for the {output:.0f} kW that reach the output and a short part at its end for the loss. The lower bar shows "
                   f"the loss alone on a finer scale that ends at {worst:.1f} kW. Two lines of text above give the input power, "
                   f"the loss and the heat of one hour.",
                   f"效率为 {100 * DEFAULT_EFFICIENCY:.0f} % 时的两条横条。上面一条是输入功率：很长的一段是到达输出的 {output:.0f} kW，末端很短的一段是损耗。"
                   f"下面一条用更细的刻度单独画出损耗，刻度到 {worst:.1f} kW 为止。上方两行文字给出输入功率、损耗和一小时的热量。"),
                 fixed=True)
    fig.text(6, e * 1.1, T(f"efficiency {percent}: input {power}, loss {loss}" if narrow() else f"efficiency {percent}: input power {power}, loss {loss}", f"效率 {percent}：输入功率 {power}，损耗 {loss}"), "s")
    fig.text(6, e * 2.5, T(f"heat in one hour: {heat}", f"一小时的热量：{heat}"), "s")
    top = Plot(fig, 14, y1, 412, bar, (0.0, largest), (0.0, 1.0))
    fig.text(6, y1 - e * 0.6, T("input power = output power + loss", "输入功率 = 输出功率 + 损耗"), "s secf")
    fig.fill_rect(top.px(0), y1, top.px(output) - top.px(0), bar, "s1f")
    fig.fill_rect(top.px(output), y1, top.px(output + v(row["loss"]) / 1e3) - top.px(output), bar, "s2f")
    top.xticks([0, 2.5, 5, 7.5, 10, 12.5], ["0", "2.5", "5", "7.5", "10", "12.5 kW"])
    low = Plot(fig, 14, y2, 412, bar, (0.0, worst), (0.0, 1.0))
    fig.text(6, y2 - e * 0.6, T("the loss alone, on a finer scale", "单独画出损耗，刻度更细"), "s secf")
    fig.rect(low.px(0), y2, low.w, bar, "neutral f")
    fig.fill_rect(low.px(0), y2, low.px(v(row["loss"]) / 1e3) - low.px(0), bar, "s2f")
    low.xticks([0, 0.5, 1, 1.5, 2, 2.5], ["0", "0.5", "1", "1.5", "2", "2.5 kW"])
    fig.cursor = e * 0.5
    fig.legend([("box", "s1f", T(f"output power, {output:.0f} kW", f"输出功率 {output:.0f} kW")),
                ("box", "s2f", T("loss, which leaves as heat", "损耗，以热的形式散出"))])
    return fig


def efficiency_step(efficiency: float) -> dict:
    percent = f"{100 * efficiency:.0f} %"

    def alt() -> str:
        power, loss, heat = efficiency_readouts(efficiency)
        return T(f"Efficiency {percent}: the inverter takes {power} to deliver 10 kW. The loss of {loss} is the short part at the "
                 f"end of the upper bar and fills the lower bar to that value; in one hour it is {heat} of heat.",
                 f"效率 {percent}：逆变器输出 10 kW 需要输入 {power}。损耗 {loss} 是上面横条末端的一小段，下面的横条画到这个数值；一小时产生 {heat} 的热量。")

    return {
        "number": round(100 * efficiency, 6),
        "value": both(lambda: percent),
        "alt": both(alt),
        "readouts": [
            {"label": both(lambda: T("Input power", "输入功率")), "value": both(lambda: efficiency_readouts(efficiency)[0])},
            {"label": both(lambda: T("Loss", "损耗")), "value": both(lambda: efficiency_readouts(efficiency)[1])},
            {"label": both(lambda: T("Heat in one hour", "一小时的热量")), "value": both(lambda: efficiency_readouts(efficiency)[2])},
        ],
    }


FIGURES = {
    "q1-scale": fig_scale,
    "q1-units": fig_units,
    "q1-prefixes": fig_prefixes,
    "q1-check": fig_check,
    "q1-tolerance": fig_tolerance,
    "q1-estimate": fig_estimate,
    "q1-efficiency": fig_efficiency,
}

INTERACTIVE = {
    "q1-efficiency": {
        "parameter": {"id": "efficiency", "kind": "range", "label": lambda: T("Efficiency", "效率")},
        "steps": [v(row["efficiency"]) for row in lab()["against_efficiency"]], "default": DEFAULT_EFFICIENCY,
        "frame": fig_efficiency, "describe": efficiency_step,
    },
}
