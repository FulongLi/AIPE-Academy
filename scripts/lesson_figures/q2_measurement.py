"""Figures of the lesson "Measuring voltage, current and time" (a module of scripts/build_lesson_figures.py).

Every number and curve is what labs/foundations/measurement_basics.py computes with its default inputs. The figure
q2-sampling is interactive: one frame per sample rate, on one canvas. The circuit q2-loading is drawn with the
schematic kit; the kit has no meter symbol, so the voltmeter is a box.
"""
from __future__ import annotations

import functools

import measurement_basics as lab_module
from figure_style import text_width
from figure_tools import MINUS, MU, OMEGA, Figure, Plot, Schematic, T, both, narrow, num, size, sym, unit, units, v, step_number

OUT = "assets/foundations/quantities-and-measurement"
PREFIX = "q2-"
DEFAULT_SAMPLES = 1.25
TIMES = "\u00d7"


@functools.lru_cache(maxsize=None)
def lab() -> dict:
    return lab_module.analyse()


def percent(value: float, digits: int = 1) -> str:
    """A relative error as the lesson prints it: +11.1 %, a real minus sign, and no sign for none."""
    return num(100 * value, digits, "%", sign=abs(value) > 1e-9)


def resistance(ohms: float) -> str:
    for factor, name in ((1e6, "M"), (1e3, "k"), (1.0, ""), (1e-3, "m")):
        if ohms >= factor:
            return f"{ohms / factor:.0f} {name}{OMEGA}"
    raise ValueError("resistance too small to name")


def khz(quantity: dict) -> str:
    """A frequency or a sample rate: 125 kHz, 2 MHz."""
    return f"{v(quantity) / 1e6:.0f} MHz" if v(quantity) >= 1e6 else f"{v(quantity) / 1e3:.0f} kHz"


def thousands(quantity: dict) -> str:
    return f"{v(quantity) / 1e3:.0f}"


def fig_readings() -> Figure:
    i, r = lab()["inputs"], lab()["readings"]
    high, period = v(i["high"]), 1e6 * v(i["period"])
    on = 1e6 * v(r["oscilloscope"]["time_at_the_high_level"])
    average, rms = v(r["dc_voltmeter"]), v(r["true_rms_meter_with_the_dc_part"])
    fig = Figure(214, T("One waveform, three instruments, three different numbers", "同一个波形，三种仪器，三个不同的读数"),
                 T(f"A rectangular voltage in volts against time, {high:.0f} V for {on:.0f} {MU}s of every {period:.0f} {MU}s, and the readings of two meters",
                   f"矩形电压（伏）随时间的变化：每 {period:.0f} {MU}s 中有 {on:.0f} {MU}s 为 {high:.0f} V；以及两种仪表对它的读数"),
                 T(f"A rectangular waveform over two periods of {period:.0f} microseconds: {high:.0f} V for the first half of each "
                   f"period and zero for the second. This is what an oscilloscope shows. A dashed line at {average:.0f} V is the "
                   f"reading of a DC voltmeter, the average. A second dashed line at {rms:.2f} V is the reading of a true-RMS meter "
                   f"that includes the DC part.",
                   f"两个周期内的矩形波形，周期 {period:.0f} 微秒：每个周期的前半段为 {high:.0f} V，后半段为零。这是示波器显示的内容。"
                   f"{average:.0f} V 处的虚线是直流电压表的读数，即平均值。{rms:.2f} V 处的另一条虚线是包含直流分量的真有效值表的读数。"))
    plot = Plot(fig, 40, 12, 380, 150, (0.0, 2 * period), (0.0, 1.2 * high))
    plot.grid([high], [unit(f"{high:.0f}", "V")])
    plot.steps([(0, high), (on, 0.0), (period, high), (period + on, 0.0), (2 * period, 0.0)], "s1 thick")
    for x in (0, period, 2 * period):
        fig.line(plot.px(x), plot.py(0), plot.px(x), plot.py(high), "s1 thick")
    for x in (on, period + on):
        fig.line(plot.px(x), plot.py(0), plot.px(x), plot.py(high), "s1 thick")
    for value, label in ((rms, f"{rms:.2f}"), (average, f"{average:.0f}")):
        fig.line(plot.x, plot.py(value), plot.x + plot.w, plot.py(value), "sec dash")
        fig.text(plot.x - units(6), plot.py(value) + size("small") * 0.35, label, "s num", "end")
    plot.xaxis()
    plot.xticks([0, on, period, period + on, 2 * period], ["0", f"{on:.0f}", f"{period:.0f}", f"{period + on:.0f}", f"{2 * period:.0f} {MU}s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"oscilloscope: the whole waveform, 0 V to {high:.0f} V", f"示波器：整个波形，0 V 到 {high:.0f} V")),
                ("dash", "sec", T(f"DC voltmeter: {average:.0f} V", f"直流电压表：{average:.0f} V")),
                ("dash", "sec", T(f"true-RMS meter: {rms:.2f} V", f"真有效值表：{rms:.2f} V"))])
    return fig


def fig_loading() -> Figure:
    i, rows = lab()["inputs"], lab()["loading"]
    high, meter = v(i["high"]), resistance(v(i["meter_resistance"]))
    fig = Figure(430 if narrow() else 196,
                 T("A voltmeter is a resistance in parallel: it changes what it measures", "电压表是并联的电阻：它会改变被测的电压"),
                 T(f"Two dividers on {high:.0f} V with a meter of {meter} across the lower resistor; without the meter both give {v(rows[0]['voltage_without_the_meter']):.0f} V",
                   f"接在 {high:.0f} V 上的两个分压器，{meter} 的电压表并联在下面的电阻上；不接电压表时两者都是 {v(rows[0]['voltage_without_the_meter']):.0f} V"),
                 T(f"Two circuits of the same form. A DC source of {high:.0f} V feeds a resistor R1 along the upper wire; behind it "
                   f"a resistor R2 stands upright between the upper and the lower wire, and a box, the voltmeter of {meter}, is "
                   f"connected across R2. In the first circuit both resistors are {resistance(v(rows[0]['upper_resistor']))} and the "
                   f"meter shows {v(rows[0]['voltage_with_the_meter']):.2f} V. In the second both are "
                   f"{resistance(v(rows[1]['upper_resistor']))} and the meter shows {v(rows[1]['voltage_with_the_meter']):.2f} V.",
                   f"两个结构相同的电路。{high:.0f} V 的直流电源沿上方导线接电阻 R1；其后电阻 R2 竖立在上下两条导线之间，一个方框（{meter} 的电压表）"
                   f"并联在 R2 两端。第一个电路的两只电阻都是 {resistance(v(rows[0]['upper_resistor']))}，电压表显示 {v(rows[0]['voltage_with_the_meter']):.2f} V；"
                   f"第二个电路的两只电阻都是 {resistance(v(rows[1]['upper_resistor']))}，电压表显示 {v(rows[1]['voltage_with_the_meter']):.2f} V。"))
    sch = Schematic(fig, y=18.0)
    for k, (row, (dx, dy)) in enumerate(zip(rows, ((0.0, 0.0), (0.0, 14.0) if narrow() else (29.0, 0.0)))):
        top, mid = 5.0 + dy, 7.0 + dy
        each = resistance(v(row["upper_resistor"]))
        source = sch.part("source_dc", (2 + dx, mid), label=sym("V"), value=f"{high:.0f} V", side="left")
        upper = sch.part("resistor", (7 + dx, top), "left", label=sym("R", "1"), value=each)
        lower = sch.part("resistor", (12 + dx, mid), label=sym("R", "2"), value=each, side="left")
        sch.box(15.5 + dx, mid - 1.5, 6.0, 3.0, [T("meter", "电压表"), meter], "accent f")
        sch.wire(source.pin("p"), upper.pin("a"))
        sch.wire(upper.pin("b"), lower.pin("a"))
        sch.wire(lower.pin("b"), source.pin("n"))
        sch.wire(lower.pin("a"), (18.5 + dx, top), (18.5 + dx, mid - 1.5))
        sch.wire(lower.pin("b"), (18.5 + dx, mid + 2.0), (18.5 + dx, mid + 1.5))
        shown = f"{v(row['voltage_with_the_meter']):.2f} V"
        error = percent(v(row["error"]), 1 if abs(v(row["error"])) > 1e-3 else 3)
        sch.frame(-4.5 + dx, dy, 22.5 + dx, 10.5 + dy, T(f"the meter shows {shown}: {error}", f"电压表显示 {shown}：{error}"))
    sch.draw()
    return fig


def fig_meters() -> Figure:
    waves = lab()["average_responding"]["waveforms"]
    names = [T("sine", "正弦波"), T("square wave", "方波"), T("triangle", "三角波")]
    e = size("small")
    stacked = narrow()
    plot_h = 54.0
    block = plot_h + e * 4.6
    fig = Figure((len(waves) * block if stacked else block) + 6.0,
                 T("A meter that rectifies and averages is right for a sine only", "先整流再取平均的仪表，只对正弦波读得准"),
                 T("One period of three alternating waveforms, the true RMS value of each and what an average-responding meter shows",
                   "三种交流波形的一个周期，各自的真有效值，以及平均值响应表显示的数值"),
                 T(f"Three small waveforms, each with two numbers. A sine of {v(waves[0]['true_rms_of_the_alternating_part']):.0f} V RMS: "
                   f"the meter shows the same. A square wave of {v(waves[1]['true_rms_of_the_alternating_part']):.2f} V RMS: the meter "
                   f"shows {v(waves[1]['shown']):.2f} V, too much. A triangle of "
                   f"{1e3 * v(waves[2]['true_rms_of_the_alternating_part']):.1f} mA RMS: the meter shows {1e3 * v(waves[2]['shown']):.1f} mA, too little.",
                   f"三个小波形，各带两个数。有效值 {v(waves[0]['true_rms_of_the_alternating_part']):.0f} V 的正弦波：仪表显示相同的数值。"
                   f"有效值 {v(waves[1]['true_rms_of_the_alternating_part']):.2f} V 的方波：仪表显示 {v(waves[1]['shown']):.2f} V，偏大。"
                   f"有效值 {1e3 * v(waves[2]['true_rms_of_the_alternating_part']):.1f} mA 的三角波：仪表显示 {1e3 * v(waves[2]['shown']):.1f} mA，偏小。"))
    for k, (wave, name) in enumerate(zip(waves, names)):
        x0 = 10.0 if stacked else 8.0 + k * 146.0
        y0 = 4.0 + (k * block if stacked else 0.0)
        width = 200.0 if stacked else 130.0
        peak = max(abs(v(p["value"])) for p in wave["curve"])
        plot = Plot(fig, x0, y0, width, plot_h, (0.0, 1.0), (-1.3 * peak, 1.3 * peak))
        fig.line(plot.x, plot.py(0), plot.x + plot.w, plot.py(0), "zero thin")
        points = [(v(p["phase"]), v(p["value"])) for p in wave["curve"]]
        if wave["name"] == "square wave":
            half = next(p for p, value in points if value < 0)
            plot.steps([(0.0, peak), (half - 0.005, -peak), (1.0, -peak)], "s1 thick")
            fig.line(plot.px(half - 0.005), plot.py(peak), plot.px(half - 0.005), plot.py(-peak), "s1 thick")
        else:
            plot.curve(points, "s1 thick")
        if wave["true_rms_of_the_alternating_part"]["unit"] == "V":
            digits = 0 if v(wave["true_rms_of_the_alternating_part"]) > 100 else 2
            true, shown = f"{v(wave['true_rms_of_the_alternating_part']):.{digits}f} V", f"{v(wave['shown']):.{digits}f} V"
        else:
            true, shown = f"{1e3 * v(wave['true_rms_of_the_alternating_part']):.1f} mA", f"{1e3 * v(wave['shown']):.1f} mA"
        tx = x0 + width + 14.0 if stacked else x0
        ty = y0 + e * 0.6 if stacked else y0 + plot_h + e * 0.4
        fig.text(tx, ty + e * 1.0, name, "t" if not stacked else "")
        fig.text(tx, ty + e * 2.4, T(f"true RMS {true}", f"真有效值 {true}"), "s")
        fig.text(tx, ty + e * 3.8, T(f"shown {shown}: {percent(v(wave['error']))}", f"显示 {shown}：{percent(v(wave['error']))}"), "s")
    return fig


def fig_scope() -> Figure:
    o, i = lab()["oscilloscope"], lab()["inputs"]
    across, up = o["divisions_across"], o["divisions_upwards"]
    volts, time = v(o["volts_per_division"]), 1e6 * v(o["time_per_division"])
    tall, wide_ = v(o["divisions_from_bottom_to_top_of_the_waveform"]), v(o["divisions_from_one_rising_edge_to_the_next"])
    start = v(o["trigger"]["divisions_from_the_left"])
    level = v(o["trigger"]["level"])
    zero = 1.4
    duty = v(i["duty"])
    amplitude, period = v(o["amplitude_read"]), 1e6 * v(o["period_read"])
    div = T("div", "格")
    e = size("small")
    fig = Figure(246, T("On the grid a period is a number of divisions across and an amplitude a number of divisions up",
                        "在网格上，周期是横向的格数，幅值是纵向的格数"),
                 T(f"The rectangle on a grid of {across} by {up} divisions at {volts:.0f} V and {time:.0f} {MU}s per division, triggered on its rising edge",
                   f"矩形波显示在 {across} {TIMES} {up} 格的网格上，每格 {volts:.0f} V、{time:.0f} {MU}s，由上升沿触发"),
                 T(f"A grid of {across} divisions across and {up} upwards with a rectangular waveform. A rising edge stands one "
                   f"division from the left, where a dot on a dashed line marks the trigger level of {level:.0f} V. From one rising "
                   f"edge to the next are {wide_:.0f} divisions: {wide_:.0f} times {time:.0f} microseconds is {period:.0f} microseconds. "
                   f"From the bottom to the top of the waveform are {tall:.1f} divisions: {tall:.1f} times {volts:.0f} V is {amplitude:.0f} V.",
                   f"横向 {across} 格、纵向 {up} 格的网格上有一个矩形波。一个上升沿位于左起第一格处，虚线上的圆点标出 {level:.0f} V 的触发电平。"
                   f"相邻两个上升沿相距 {wide_:.0f} 格：{wide_:.0f} 乘 {time:.0f} 微秒等于 {period:.0f} 微秒。波形从底到顶为 {tall:.1f} 格：{tall:.1f} 乘 {volts:.0f} V 等于 {amplitude:.0f} V。"))
    plot = Plot(fig, 14, 6, 412, 206, (0.0, float(across)), (0.0, float(up)))
    for k in range(across + 1):
        fig.line(plot.px(k), plot.y, plot.px(k), plot.y + plot.h, "grid thin")
    for k in range(up + 1):
        fig.line(plot.x, plot.py(k), plot.x + plot.w, plot.py(k), "grid thin")
    top = zero + tall
    trigger = zero + level / volts
    fig.line(plot.x, plot.py(trigger), plot.px(start + 2.0), plot.py(trigger), "sec dash")
    edges = [start + n * wide_ for n in range(-1, 3)]
    points = [(0.0, zero)]
    for edge in edges:
        for x, y in ((edge, zero), (edge, top), (edge + duty * wide_, top), (edge + duty * wide_, zero)):
            if 0.0 <= x <= across:
                points.append((x, y))
    points.append((float(across), points[-1][1]))
    plot.curve(points, "s1 thick")
    plot.marker(start, trigger)
    plot.label(start, trigger, T("trigger", "触发点"), "start", dx=units(9), dy=e * 1.3)
    # the period, read across
    y = top + 0.75
    fig.arrow(plot.px(start + 0.5), plot.py(y), plot.px(start), plot.py(y), "sec", "secf")
    fig.arrow(plot.px(start + 0.5), plot.py(y), plot.px(start + wide_), plot.py(y), "sec", "secf")
    plot.label(start + wide_ / 2, y, f"{wide_:.0f} {div} {TIMES} {time:.0f} {MU}s = {period:.0f} {MU}s", "middle", dy=-e * 0.55)
    # the amplitude, read upwards, in the gap where the waveform is low
    x = start + wide_ - 0.45
    fig.arrow(plot.px(x), plot.py(zero + 1.0), plot.px(x), plot.py(zero), "sec", "secf")
    fig.arrow(plot.px(x), plot.py(zero + 1.0), plot.px(x), plot.py(top), "sec", "secf")
    for k, line in enumerate((f"{tall:.1f} {div}", f"{TIMES} {volts:.0f} V", f"= {amplitude:.0f} V")):
        plot.label(x, zero + tall / 2, line, "end", dx=-units(8), dy=(k - 1) * e * 1.4 + e * 0.35)
    plot.label(0.0, zero, "0 V", "start", dx=units(4), dy=e * 1.2, cls="s secf")
    fig.cursor = e * 0.2
    fig.note(T(f"{volts:.0f} V and {time:.0f} {MU}s per division; trigger on the rising edge at {level:.0f} V",
               f"每格 {volts:.0f} V、{time:.0f} {MU}s；在 {level:.0f} V 处由上升沿触发"))
    return fig


def sampling_row(per_period: float) -> dict:
    return next(row for row in lab()["sampling"]["against_sample_rate"] if v(row["samples_per_period"]) == per_period)


def per_period_text(per_period: float) -> str:
    return f"{per_period:.2f}".rstrip("0").rstrip(".")


def sampling_readouts(per_period: float) -> tuple[str, str]:
    """Samples per period and the apparent frequency, as the frame and the read-outs print them."""
    return per_period_text(per_period), khz(sampling_row(per_period)["apparent_frequency"])


def fig_sampling(per_period: float = DEFAULT_SAMPLES) -> Figure:
    s, row = lab()["sampling"], sampling_row(per_period)
    signal = khz(s["signal_frequency"])
    window = 1e6 * v(s["window"])
    count, apparent = sampling_readouts(per_period)
    right = row["frequency_is_shown_right"]
    e = size("small")
    top = 3.0 * e + 6.0
    fig = Figure(top + 130.0 + 2.2 * e,
                 T("The samples show the signal only if there are more than 2 in every period",
                   "每个周期多于 2 个采样点，采样点才能反映信号"),
                 T(f"A sine of {signal}, the samples taken of it at one sample rate, and the line an instrument draws through them",
                   f"{signal} 的正弦信号，仪器以某一采样率取得的采样点，以及仪器用这些点连成的曲线"),
                 T(f"A sine of {signal} over {window:.0f} microseconds, ten periods, drawn thin. Dots mark the samples taken "
                   f"{thousands(sampling_row(DEFAULT_SAMPLES)['sample_rate'])} thousand times a second, {per_period_text(DEFAULT_SAMPLES)} "
                   f"per period. The line through the dots is a slow wave of {sampling_readouts(DEFAULT_SAMPLES)[1]}: the "
                   f"instrument shows a frequency that the signal does not have.",
                   f"{window:.0f} 微秒（十个周期）内的 {signal} 正弦信号，用细线画出。圆点是每秒采样 "
                   f"{thousands(sampling_row(DEFAULT_SAMPLES)['sample_rate'])} 千次得到的采样点，每个周期 {per_period_text(DEFAULT_SAMPLES)} 个。"
                   f"连接这些点的曲线是 {sampling_readouts(DEFAULT_SAMPLES)[1]} 的慢波：仪器显示的是信号并不具有的频率。"),
                 fixed=True)
    fig.text(6.0, e * 1.0, T(f"sample rate {khz(row['sample_rate'])}: {count} samples per period",
                             f"采样率 {khz(row['sample_rate'])}：每个周期 {count} 个采样点"), "s")
    fig.text(6.0, e * 2.45, T(f"apparent frequency {apparent}: {'right' if right else 'wrong'}",
                              f"显示的频率 {apparent}：{'正确' if right else '错误'}"), "s")
    plot = Plot(fig, 14, top, 412, 130, (0.0, window), (-1.25, 1.25))
    fig.line(plot.x, plot.py(0), plot.x + plot.w, plot.py(0), "zero thin")
    plot.curve([(1e6 * v(p["time"]), v(p["value"])) for p in s["signal"]], "s1 thin")
    samples = [(1e6 * v(p["time"]), v(p["value"])) for p in row["samples"]]
    plot.curve(samples, "s2 thick")
    spacing = plot.w / max(len(samples) - 1, 1)
    radius = min(units(3.4), 0.36 * spacing)
    for x, y in samples:
        fig.node(plot.px(x), plot.py(y), "s2f", radius)
    plot.xticks([0, 20, 40, 60, 80, 100], ["0", "20", "40", "60", "80", f"100 {MU}s"])
    fig.cursor = e * 0.6
    fig.legend([("line", "s1", T(f"the signal, {signal}", f"信号，{signal}")),
                ("line", "s2", T("the samples and the line drawn through them", "采样点和连接它们的曲线"))])
    return fig


def sampling_step(per_period: float) -> dict:
    row = sampling_row(per_period)

    def alt() -> str:
        count, apparent = sampling_readouts(per_period)
        if row["frequency_is_shown_right"]:
            if per_period != int(per_period):  # the samples do not fall on the same places of every period
                return T(f"Sample rate {khz(row['sample_rate'])}, {count} samples per period: the line through the samples has one "
                         f"peak in every period of the signal, so {apparent} can be counted, but the peaks are uneven and the shape is angular.",
                         f"采样率 {khz(row['sample_rate'])}，每个周期 {count} 个采样点：连接采样点的曲线在信号的每个周期内有一个峰，"
                         f"所以能数出 {apparent}，但各个峰高低不一，形状带有棱角。")
            return T(f"Sample rate {khz(row['sample_rate'])}, {count} samples per period: the line through the samples repeats at "
                     f"{apparent}, the frequency of the signal" + ("." if per_period >= 10 else ", but its shape is angular."),
                     f"采样率 {khz(row['sample_rate'])}，每个周期 {count} 个采样点：连接采样点的曲线以 {apparent} 重复，与信号的频率相同"
                     + ("。" if per_period >= 10 else "，但形状带有棱角。"))
        return T(f"Sample rate {khz(row['sample_rate'])}, {count} samples per period: the line through the samples is a slow wave of "
                 f"{apparent}, a frequency the signal does not have.",
                 f"采样率 {khz(row['sample_rate'])}，每个周期 {count} 个采样点：连接采样点的曲线是 {apparent} 的慢波，信号里并没有这个频率。")

    return {
        "number": step_number(v(row["sample_rate"]) / 1e3),
        "value": both(lambda: khz(row["sample_rate"])),
        "alt": both(alt),
        "readouts": [
            {"label": both(lambda: T("Samples per period", "每周期采样点数")), "value": both(lambda: sampling_readouts(per_period)[0])},
            {"label": both(lambda: T("Apparent frequency", "显示的频率")), "value": both(lambda: sampling_readouts(per_period)[1])},
        ],
    }


def fig_bandwidth() -> Figure:
    b = lab()["bandwidth"]
    slow, fast = b["instruments"]
    edge = 1e9 * v(b["edge"])
    window = 1e9 * v(b["edge_curve"][-1]["time"])
    names = [f"{v(x['bandwidth']) / 1e6:.0f} MHz" for x in (slow, fast)]
    shown = [f"{1e9 * v(x['shown_rise_time_of_the_straight_ramp']):.1f} ns" for x in (slow, fast)]
    fig = Figure(232, T(f"An instrument of {names[0]} shows an edge of {edge:.0f} ns as one of {shown[0]}",
                        f"{names[0]} 的仪器把 {edge:.0f} ns 的边沿显示成 {shown[0]}"),
                 T(f"An edge with a rise time of {edge:.0f} ns from 10 % to 90 %, as a share of its step, and what two first-order instruments show of it",
                   f"10 % 到 90 % 上升时间为 {edge:.0f} ns 的边沿（以阶跃幅度为 1），以及两台一阶仪器显示的波形"),
                 T(f"Three curves that rise from zero to one over {window:.0f} nanoseconds. The edge itself is a straight ramp that "
                   f"takes {edge:.0f} nanoseconds from 10 % to 90 %. The instrument of {names[1]} follows it closely and shows "
                   f"{shown[1]}. The instrument of {names[0]} lags behind, rounds the corners and shows {shown[0]}. Two dashed "
                   f"lines mark 10 % and 90 %.",
                   f"{window:.0f} 纳秒内从 0 上升到 1 的三条曲线。边沿本身是一条斜线，从 10 % 到 90 % 用时 {edge:.0f} 纳秒。{names[1]} 的仪器紧跟着它，"
                   f"显示 {shown[1]}。{names[0]} 的仪器落在后面，把拐角变圆，显示 {shown[0]}。两条虚线标出 10 % 和 90 %。"))
    plot = Plot(fig, 40, 10, 380, 150, (0.0, window), (0.0, 1.12))
    plot.grid([0.5, 1.0], ["0.5", "1"])
    for level in (0.1, 0.9):
        fig.line(plot.x, plot.py(level), plot.x + plot.w, plot.py(level), "sec dash")
        dy = -size("small") * 0.45 if level < 0.5 else size("small") * 1.1
        fig.text(plot.x + plot.w - units(4), plot.py(level) + dy, f"{100 * level:.0f} %", "s secf", "end")
    plot.curve([(1e9 * v(p["time"]), v(p["value"])) for p in b["edge_curve"]], "s1 thick")
    plot.curve([(1e9 * v(p["time"]), v(p["shown"])) for p in fast["curve"]], "s3 thick")
    plot.curve([(1e9 * v(p["time"]), v(p["shown"])) for p in slow["curve"]], "s2 thick")
    plot.xaxis()
    plot.xticks([0, 10, 20, 30, 40, 60], ["0", "10", "20", "30", "40", "60 ns"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"the edge: {edge:.0f} ns", f"边沿本身：{edge:.0f} ns")),
                ("line", "s3", T(f"shown with {names[1]}: {shown[1]}", f"{names[1]} 显示：{shown[1]}")),
                ("line", "s2", T(f"shown with {names[0]}: {shown[0]}", f"{names[0]} 显示：{shown[0]}"))])
    return fig


FIGURES = {
    "q2-readings": fig_readings,
    "q2-loading": fig_loading,
    "q2-meters": fig_meters,
    "q2-scope": fig_scope,
    "q2-sampling": fig_sampling,
    "q2-bandwidth": fig_bandwidth,
}

INTERACTIVE = {
    "q2-sampling": {
        "parameter": {"id": "sample-rate", "kind": "range", "label": lambda: T("Sample rate", "采样率")},
        "steps": [v(row["samples_per_period"]) for row in lab()["sampling"]["against_sample_rate"]], "default": DEFAULT_SAMPLES,
        "frame": fig_sampling, "describe": sampling_step,
    },
}
