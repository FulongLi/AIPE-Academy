"""Figures of the lesson "Averaging and the small-signal model of the buck converter" (m1-*).

Drawn from what labs/power-electronics/control_averaging.py computes. The averaged circuit is drawn with the schematic kit. One figure is interactive: the Bode plot of the control-to-output
transfer function with the load resistance as its parameter.
"""
from __future__ import annotations

import math

import control_averaging as lab
import control_core as core
from figure_tools import DEGREE, MINUS, OMEGA, Figure, Plot, Schematic, T, both, log_ticks, narrow, num, size, sym, unit, units, v

OUT = "assets/power-electronics/modelling-and-control"
PREFIX = "m1-"

F_LOW, F_HIGH = 100.0, 50e3  # Hz: the frequency axis of the Bode plots


def result() -> dict:
    return lab.default()


def khz(frequency: float, digits: int = 2) -> str:
    return f"{frequency / 1e3:.{digits}f} kHz"


def log_curve(plant: core.Plant, low: float, high: float, key: str, per_decade: int = 90, shift=None) -> list[tuple[float, float]]:
    """Points (log10 f, value) of the model, with extra points round the resonance, where a light load makes a sharp peak."""
    frequencies = set(core.log_frequencies(low, high, per_decade))
    f0 = plant.resonance
    frequencies |= {f0 * 10.0 ** (k / 400.0) for k in range(-60, 61) if low <= f0 * 10.0 ** (k / 400.0) <= high}
    rows = lab.response(plant, sorted(frequencies)) if shift is None else core.sweep(shift, sorted(frequencies))
    return [(math.log10(r["frequency"]), r[key]) for r in rows]


def left() -> tuple[float, float]:
    """Left edge and width of a plot whose ticks reach five characters and a degree sign: wider margin when narrow."""
    return (64.0, 356.0) if narrow() else (40.0, 380.0)


def frequency_axis(plot: Plot, low: float = F_LOW) -> None:
    decades = [d for d in (2.0, 3.0, 4.0) if d >= math.log10(low) - 1e-9]
    labels = {2.0: "100 Hz", 3.0: "1 kHz", 4.0: "10 kHz"}
    log_ticks(plot, decades + [math.log10(F_HIGH)], [labels[d] for d in decades] + ["50 kHz"])
    plot.xaxis()


def vertical(plot: Plot, frequency: float, cls: str = "sec dash") -> None:
    x = plot.px(math.log10(frequency))
    plot.fig.line(x, plot.y, x, plot.y + plot.h, cls)


# ---------------------------------------------------------------- the key picture: a step of the duty cycle
def fig_step() -> Figure:
    step = result()["duty_step"]
    rows = step["rows"]
    period = v(result()["operating_point"]["period"])
    t = [1e3 * v(r["time"]) for r in rows]             # end of each period, in ms
    start, stop = t[0] - 1e3 * period, t[-1]
    fig = Figure(84.0 + 96.0 + size("small") * 6.2,
                 T("The averaged circuit follows the switched circuit through a step; only the ripple is missing",
                   "阶跃过程中平均电路始终跟着开关电路走，缺的只是纹波"),
                 T(f"Output voltage and inductor current when the duty cycle steps from {v(step['duty_before']):.2f} to "
                   f"{v(step['duty_after']):.2f} at time zero; a simulation of ideal elements",
                   f"占空比在零时刻由 {v(step['duty_before']):.2f} 阶跃到 {v(step['duty_after']):.2f} 时的输出电压和电感电流；理想元件的仿真"),
                 T("Two panels over about three milliseconds. Above, the output voltage rises from 12 V, overshoots and rings at the "
                   "resonance of inductor and capacitor towards 13.2 V; the curve of the switched circuit and the curve of the averaged "
                   "circuit lie on each other. Below, the inductor current of the switched circuit is a band as wide as its ripple, "
                   "and the current of the averaged circuit runs through the middle of the band.",
                   "约三毫秒内的两幅图。上图：输出电压从 12 V 上升、过冲，并以电感和电容的谐振频率振荡着趋向 13.2 V；开关电路的曲线与平均电路的曲线重合。"
                   "下图：开关电路的电感电流是一条宽度等于纹波的带，平均电路的电流从带的中间穿过。"))
    s = size("small")
    top = Plot(fig, 40, s * 1.7, 380, 84, (start, stop), (11.5, 14.5))
    top.grid([12.0, 13.0, 14.0], ["12", "13", unit("14", "V")], zero=False)
    top.reference(v(step["output_after"]))
    top.curve([(x, v(r["switched_output_mean"])) for x, r in zip(t, rows)], "s1 thick")
    top.curve([(x, v(r["averaged_output"])) for x, r in zip(t, rows)], "s2 dash")
    peak_time = 1e3 * v(step["time_of_peak"])
    top.marker(peak_time, v(step["peak_switched"]))
    top.label(peak_time, v(step["peak_switched"]), T(f"peak {v(step['peak_switched']):.2f} V", f"峰值 {v(step['peak_switched']):.2f} V"), dx=units(10), dy=-s * 0.1)
    top.label(stop, v(step["output_after"]), f"{v(step['output_after']):.1f} V", "end", dy=-s * 0.5, cls="s secf")
    top.xaxis()
    second = top.y + top.h + s * 1.9
    low = Plot(fig, 40, second + s * 0.7, 380, 96, (start, stop), (1.5, 4.5))
    low.grid([2.0, 3.0, 4.0], ["2", "3", unit("4", "A")], zero=False)
    band = []
    for x, r in zip(t, rows):
        on = v(step["duty_before"]) if x <= 1e-9 else v(step["duty_after"])
        band += [(x - 1e3 * period, v(r["switched_current_min"])), (x - 1e3 * period * (1.0 - on), v(r["switched_current_max"]))]
    low.curve(band, "s1 thin")
    low.curve([(x, v(r["averaged_current"])) for x, r in zip(t, rows)], "s2 thick")
    low.xaxis()
    low.xticks([0.0, 1.0, 2.0, 3.0], ["0", "1", "2", "3 ms"])
    fig.text(6.0, s * 1.0, T(f"output voltage: {v(step['output_before']):.0f} V to {v(step['output_after']):.1f} V",
                             f"输出电压：{v(step['output_before']):.0f} V 到 {v(step['output_after']):.1f} V"), "s")
    fig.text(6.0, second, T(f"inductor current, ripple {v(step['current_ripple_before_the_step']):.1f} A",
                            f"电感电流，纹波 {v(step['current_ripple_before_the_step']):.1f} A"), "s")
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("switched circuit", "开关电路")), ("dash", "s2", T("averaged circuit", "平均电路"))])
    return fig


# ---------------------------------------------------------------- the averaged circuit: a schematic, to be drawn with the kit
def fig_circuit() -> Figure:
    fig = Figure(230.0, T("Averaged over one period, the two switches are a source of the duty cycle times the input voltage",
                          "在一个周期内取平均，两只开关就是一个大小为占空比乘输入电压的电源"),
                 T("The averaged circuit of the buck converter: no switch is left in it", "Buck 变换器的平均电路：电路里不再有开关"),
                 T("A circuit. At the left a voltage source of the duty cycle times the input voltage stands where the two switches "
                   "were. From it the inductor leads along the top to the output node. From the output node the capacitor in series "
                   "with its resistance, and beside it the load resistor, go down to the common return line.",
                   "一个电路。左边原来是两只开关的位置上，是一个大小为占空比乘输入电压的电压源。电感从它沿上方通向输出节点。"
                   "从输出节点向下，电容与其串联电阻串联，旁边是负载电阻，都接到公共回线。"))
    sch = Schematic(fig, y=30)
    src = sch.part("source_controlled_v", (2, 6), label=sym("d") + "\u00b7" + sym("v", "in"), accent=True)
    ind = sch.part("inductor", (8, 1), "left", label=sym("L"))
    esr = sch.part("resistor", (16, 3), label=sym("r", "C"))
    cap = sch.part("capacitor", (16, 9), label=sym("C"))
    load = sch.part("resistor", (22, 6), label=sym("R"))
    top, bottom = 1, 11
    sch.wire(src.pin("p"), (2, top), ind.pin("a"))
    sch.wire(ind.pin("b"), (16, top), (22, top), load.pin("a"))
    sch.wire(esr.pin("b"), cap.pin("a"))
    sch.wire(src.pin("n"), (2, bottom), (22, bottom), load.pin("b"))
    sch.label((22, top), sym("v", "out"), "right")
    sch.draw()
    return fig


# ---------------------------------------------------------------- linearisation: the one product
def fig_linearise() -> Figure:
    lin = result()["linearisation"]
    stated = lin["stated"]
    d0, v0 = v(result()["inputs"]["duty"]), v(result()["inputs"]["v_in"])
    share = v(stated["relative_perturbation"])
    fig = Figure(150.0 + size("small") * 2.0,
                 T("The small-signal model keeps the two linear terms and drops their product",
                   "小信号模型保留两个线性项，丢掉它们的乘积项"),
                 T("Change of the average switch-node voltage, in V, when duty cycle and input voltage both rise by the same share",
                   "占空比和输入电压按同一比例增大时，开关节点平均电压的变化量（V）"),
                 T("Two curves against the relative perturbation from 0 to 50 percent. The linear terms give a straight line; the exact "
                   "change of the product is a curve that leaves the line upwards. The gap between them, shaded, is the dropped product "
                   "term: 0.12 V at 10 percent, where the line stands at 2.4 V, and 3 V at 50 percent.",
                   "两条曲线，横轴是 0 到 50% 的相对扰动。线性项给出一条直线；乘积的精确变化量是一条向上离开直线的曲线。"
                   "两者之间的阴影就是被丢掉的乘积项：扰动 10% 时为 0.12 V（此时直线在 2.4 V），扰动 50% 时为 3 V。"))
    s = size("small")
    plot = Plot(fig, 40, s * 0.9, 380, 138, (0.0, 0.5), (0.0, 16.0))
    plot.grid([0.0, 4.0, 8.0, 12.0, 16.0], ["0", "4", "8", "12", unit("16", "V")])
    xs = [0.5 * k / 50 for k in range(51)]
    linear = [(x, 2.0 * x * d0 * v0) for x in xs]
    exact = [(x, d0 * v0 * ((1.0 + x) ** 2 - 1.0)) for x in xs]
    fig.polygon([(plot.px(a), plot.py(b)) for a, b in linear] + [(plot.px(a), plot.py(b)) for a, b in reversed(exact)], "accent")
    plot.curve(linear, "s2 thick")
    plot.curve(exact, "s1 thick")
    x = plot.px(share)
    fig.line(x, plot.py(0.0), x, plot.py(v(stated["exact_change"])), "sec dash")
    plot.marker(share, v(stated["exact_change"]), "s1f")
    fig.text(plot.x + units(8), plot.py(14.0), T(f"at {100 * share:.0f} %: kept {v(stated['linear_change']):.1f} V,",
                                                 f"扰动 {100 * share:.0f} % 时：保留 {v(stated['linear_change']):.1f} V，"), "s")
    fig.text(plot.x + units(8), plot.py(14.0) + s * 1.45, T(f"dropped {v(stated['dropped_product_term']):.2f} V",
                                                            f"丢掉 {v(stated['dropped_product_term']):.2f} V"), "s")
    plot.xaxis()
    plot.xticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5], ["0", "10", "20", "30", "40", "50 %"])
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("exact change of the product", "乘积的精确变化量")), ("line", "s2", T("the two linear terms", "两个线性项")),
                ("box", "accent", T("dropped", "被丢掉的部分"))])
    return fig


# ---------------------------------------------------------------- the Bode plot, with the load as parameter
def load_row(load: float) -> dict:
    return next(r for r in result()["against_load"] if abs(v(r["load"]) - load) < 1e-9)


def readouts(load: float) -> tuple[str, str, str]:
    row = load_row(load)
    return f"{v(row['quality']):.2f}", f"{v(row['peak_above_low_frequency_gain']):.1f} dB", khz(v(row["resonance"]))


def fig_bode(load: float = core.LOAD) -> Figure:
    inputs = result()["inputs"]
    plant = core.Plant(v(inputs["v_in"]), v(inputs["duty"]), v(inputs["inductance"]), v(inputs["capacitance"]), load,
                       v(inputs["frequency"]), v(inputs["esr"]))
    corners = result()["corners"]
    quality, peak, resonance = readouts(load)
    gain_db = v(corners["low_frequency_gain_db"])
    fig = Figure(104.0 + 66.0 + size("small") * 7.0,
                 T("One resonant pole pair and one zero: the lighter the load, the higher the peak",
                   "一对谐振极点和一个零点：负载越轻，谐振峰越高"),
                 T("Control-to-output transfer function of the averaged model: magnitude in dB (volts per unit of duty cycle) and phase",
                   "平均模型的控制到输出传递函数：幅值（dB，以每单位占空比的伏数计）和相位"),
                 T("A Bode plot from 100 Hz to 50 kHz. The magnitude is flat at 27.6 dB at low frequency, rises to a peak at the "
                   "resonance near 1.3 kHz, then falls, first steeply and beyond the zero of the capacitor's series resistance near "
                   "32 kHz less steeply. The phase falls from zero towards minus 180 degrees round the resonance and comes back "
                   "towards minus 90 degrees at the zero. Drawn for a load of 4.8 ohms, where Q is 3.40 and the peak 10.7 dB; a thin line shows the magnitude at 48 ohms, where the peak is higher.",
                   "100 Hz 到 50 kHz 的波特图。幅值在低频平坦，为 27.6 dB；在 1.3 kHz 附近的谐振处升到峰值，随后下降，先陡，"
                   "过了约 32 kHz 的电容串联电阻零点后变缓。相位在谐振附近由零降向 −180°，到零点处又回向 −90°。"
                   "图中负载为 4.8 Ω，此时 Q 为 3.40，谐振峰为 10.7 dB；细线是负载 48 Ω 时的幅值，谐振峰更高。"), fixed=True)
    s = size("small")
    xr = (math.log10(F_LOW), math.log10(F_HIGH))
    top = Plot(fig, left()[0], s * 2.3, left()[1], 104, xr, (-40.0, 60.0))
    top.grid([-40.0, -20.0, 0.0, 20.0, 40.0, 60.0], [MINUS + "40", "", "0", "", "40", unit("60", "dB")])
    log_ticks(top, [2.0, 3.0, 4.0], ["", "", ""])
    top.reference(gain_db, f"{v(corners['low_frequency_gain']):.0f} V = {gain_db:.1f} dB", above=False)
    vertical(top, plant.resonance)
    vertical(top, plant.esr_zero)
    lightest = core.replace(plant, load=lab.LOADS[-1])
    top.curve(log_curve(lightest, F_LOW, F_HIGH, "magnitude_db"), "s2 thin")
    top.curve(log_curve(plant, F_LOW, F_HIGH, "magnitude_db"), "s1 thick")
    top.label(math.log10(plant.esr_zero), 60.0, T("zero", "零点"), "end", dx=-units(5), dy=s * 1.1, cls="s secf")
    top.xaxis()
    second = top.y + top.h + s * 1.9
    low = Plot(fig, left()[0], second + s * 0.7, left()[1], 66, xr, (-200.0, 20.0))
    low.grid([-180.0, -90.0, 0.0], [MINUS + "180" + DEGREE, MINUS + "90" + DEGREE, "0" + DEGREE], zero=False)
    vertical(low, plant.resonance)
    vertical(low, plant.esr_zero)
    low.curve(log_curve(plant, F_LOW, F_HIGH, "phase_deg"), "s1 thick")
    frequency_axis(low)
    fig.text(6.0, s * 1.0, T(f"load {load:g} {OMEGA}: Q = {quality}, peak {peak}", f"负载 {load:g} {OMEGA}：Q = {quality}，谐振峰 {peak}"), "s")
    fig.text(6.0, second, T(f"phase; resonance {resonance}", f"相位；谐振频率 {resonance}"), "s")
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("averaged small-signal model", "平均小信号模型")),
                ("line", "s2", T(f"magnitude at {lab.LOADS[-1]:g} {OMEGA}", f"{lab.LOADS[-1]:g} {OMEGA} 时的幅值")),
                ("dash", "sec", T("resonance; zero of the capacitor branch", "谐振频率；电容支路的零点"))])
    return fig


def bode_step(load: float) -> dict:
    row = load_row(load)
    quality, peak, resonance = readouts(load)
    current = v(row["load_current"])
    return {
        "number": load,
        "value": both(lambda: f"{load:g} {OMEGA}"),
        "alt": both(lambda: T(f"Load {load:g} ohms, {current:g} A: the pole pair has Q {quality}, and the magnitude peaks {peak} above its "
                              f"low-frequency value near the resonance at {resonance}. The low-frequency gain and the zero do not move.",
                              f"负载 {load:g} Ω，电流 {current:g} A：极点对的 Q 为 {quality}，幅值在 {resonance} 的谐振附近比低频值高出 {peak}。"
                              "低频增益和零点不动。")),
        "readouts": [
            {"label": both(lambda: "Q"), "value": both(lambda: quality)},
            {"label": both(lambda: T("Peak above the low-frequency gain", "谐振峰高出低频增益")), "value": both(lambda: peak)},
            {"label": both(lambda: T("Resonance", "谐振频率")), "value": both(lambda: resonance)},
        ],
    }


# ---------------------------------------------------------------- validation: points measured on the switched circuit
def fig_measured() -> Figure:
    measured = result()["measured"]
    plant = core.Plant()
    low_f = 500.0
    fig = Figure(104.0 + 66.0 + size("small") * 7.0,
                 T("Points read from the switched simulation lie on the curve of the averaged model",
                   "从开关仿真中读出的点落在平均模型的曲线上"),
                 T("Control-to-output response: the model as a line, the switched simulation as points; magnitude in dB and phase",
                   "控制到输出响应：模型为曲线，开关仿真为圆点；幅值（dB）和相位"),
                 T("The Bode plot of the model from 500 Hz to 50 kHz with six points on it, at 1, 1.25, 2, 5, 10 and 25 kHz. Each point "
                   "was found by wobbling the duty cycle of the switched circuit and reading the output at the same frequency. In "
                   "magnitude and in phase the points sit on the line; the largest differences are 0.006 dB and 0.001 degrees.",
                   "模型在 500 Hz 到 50 kHz 的波特图，上面有六个点，位于 1、1.25、2、5、10 和 25 kHz。每个点都是让开关电路的占空比作小幅正弦摆动、"
                   "再读出同频率的输出得到的。幅值和相位上这些点都落在曲线上；最大偏差为 0.006 dB 和 0.001°。"))
    s = size("small")
    xr = (math.log10(low_f), math.log10(F_HIGH))
    top = Plot(fig, left()[0], s * 2.3, left()[1], 104, xr, (-40.0, 60.0))
    top.grid([-40.0, -20.0, 0.0, 20.0, 40.0, 60.0], [MINUS + "40", "", "0", "", "40", unit("60", "dB")])
    log_ticks(top, [3.0, 4.0], ["", ""])
    top.curve(log_curve(plant, low_f, F_HIGH, "magnitude_db"), "s1 thick")
    for row in measured["rows"]:
        top.marker(math.log10(v(row["frequency"])), v(row["measured_magnitude"]), "s2f")
    top.xaxis()
    second = top.y + top.h + s * 1.9
    low = Plot(fig, left()[0], second + s * 0.7, left()[1], 66, xr, (-200.0, 20.0))
    low.grid([-180.0, -90.0, 0.0], [MINUS + "180" + DEGREE, MINUS + "90" + DEGREE, "0" + DEGREE], zero=False)
    low.curve(log_curve(plant, low_f, F_HIGH, "phase_deg"), "s1 thick")
    for row in measured["rows"]:
        low.marker(math.log10(v(row["frequency"])), v(row["measured_phase"]), "s2f")
    frequency_axis(low, low_f)
    worst_db, worst_deg = v(measured["largest_magnitude_difference"]), v(measured["largest_phase_difference"])
    fig.text(6.0, s * 1.0, T(f"magnitude: largest difference {worst_db:.3f} dB", f"幅值：最大偏差 {worst_db:.3f} dB"), "s")
    fig.text(6.0, second, T(f"phase: largest difference {worst_deg:.3f}{DEGREE}", f"相位：最大偏差 {worst_deg:.3f}{DEGREE}"), "s")
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("averaged small-signal model", "平均小信号模型")), ("dot", "s2f", T("read from the switched simulation", "从开关仿真中读出"))])
    return fig


# ---------------------------------------------------------------- where the model ends: the echo at f_s - f
def fig_echo() -> Figure:
    echo = result()["echo"]
    plant = core.Plant()
    low_f, half = 1000.0, v(echo["half_switching_frequency"])
    fig = Figure(150.0 + size("small") * 2.4,
                 T("Towards half the switching frequency the echo of a test signal grows as large as the answer",
                   "接近开关频率的一半时，测试信号的回声变得和响应一样大"),
                 T("Output per unit of duty-cycle amplitude, in dB, against the test frequency: at that frequency, and at the switching "
                   "frequency less that frequency",
                   "每单位占空比幅值对应的输出（dB），横轴为测试频率：分别在该频率处和在开关频率减去该频率处"),
                 T("Two curves from 1 kHz to 50 kHz. The answer at the test frequency, which the averaged model gives, falls steeply. "
                   "The echo at the switching frequency less the test frequency, which the averaged model leaves out, rises slowly from "
                   "minus 37 dB to minus 30 dB. At 5 kHz the echo lies 41.9 dB below the answer, at 25 kHz only 13.1 dB, and at 50 kHz, half the "
                   "switching frequency, the two meet. Points read from the switched simulation lie on both curves.",
                   "1 kHz 到 50 kHz 的两条曲线。测试频率处的响应由平均模型给出，下降很陡。开关频率减去测试频率处的回声是平均模型略去的，"
                   "由 −37 dB 缓慢升到 −30 dB。5 kHz 时回声比响应低 41.9 dB，25 kHz 时只低 13.1 dB，到开关频率的一半 50 kHz 处两者相遇。"
                   "从开关仿真中读出的点落在两条曲线上。"))
    s = size("small")
    xr = (math.log10(low_f), math.log10(half))
    plot = Plot(fig, 40, s * 0.9, 380, 138, xr, (-45.0, 40.0))
    plot.grid([-40.0, -20.0, 0.0, 20.0, 40.0], [MINUS + "40", MINUS + "20", "0", "20", unit("40", "dB")])
    log_ticks(plot, [3.0, 4.0], ["", ""])
    frequencies = core.log_frequencies(low_f, half, 80)
    plot.curve([(math.log10(f), core.db(abs(plant.control_to_output(2j * math.pi * f)))) for f in frequencies], "s1 thick")
    plot.curve([(math.log10(f), core.db(abs(plant.control_to_output(2j * math.pi * (plant.frequency - f))))) for f in frequencies], "s2 thick")
    for row in echo["rows"]:
        x = math.log10(v(row["frequency"]))
        fig.line(plot.px(x), plot.py(v(row["answer_measured"])), plot.px(x), plot.py(v(row["echo_measured"])), "sec dash")
        plot.marker(x, v(row["answer_measured"]))
        plot.marker(x, v(row["echo_measured"]))
        middle = (v(row["answer_measured"]) + v(row["echo_measured"])) / 2.0
        if row is echo["rows"][0] or row is echo["rows"][-1]:
            plot.label(x, middle, f"{v(row['echo_below_answer_measured']):.1f} dB", "end", dx=-units(6), dy=s * 0.35)
    plot.xaxis()
    plot.xticks([3.0, 4.0, math.log10(half)], ["1 kHz", "10 kHz", T("50 kHz", "50 kHz")])
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("answer at the test frequency ", "测试频率 ") + sym("f") + T(" (the model)", " 处的响应（模型）")),
                ("line", "s2", T("echo at ", "回声，位于 ") + sym("f", "s", f" {MINUS} ") + sym("f")),
                ("dot", "inkf", T("read from the switched simulation", "从开关仿真中读出"))])
    return fig


FIGURES = {
    "m1-step": fig_step,
    "m1-averaged-circuit": fig_circuit,
    "m1-linearise": fig_linearise,
    "m1-bode": fig_bode,
    "m1-measured": fig_measured,
    "m1-echo": fig_echo,
}

INTERACTIVE = {
    "m1-bode": {
        "parameter": {"id": "load", "kind": "range", "label": lambda: T("Load resistance", "负载电阻")},
        "steps": lab.LOADS, "default": core.LOAD, "frame": fig_bode, "describe": bode_step,
    },
}
