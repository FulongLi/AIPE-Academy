"""Draw the figures of five lessons on rectifiers and inverters as SVG, from the numbers their labs compute.

    diode-rectifiers-single-and-three-phase    r2-*   labs/power-electronics/rectifier_diode.py
    power-factor-correction-boost-rectifier    p2-*   labs/power-electronics/pfc_boost.py
    single-phase-inverter-and-pwm              v2-*   labs/power-electronics/single_phase_inverter.py
    output-filters-l-lc-lcl                    f2-*   labs/power-electronics/inverter_output_filter.py
    multilevel-inverters                       n2-*   labs/power-electronics/multilevel_inverter.py

Every figure is written in English and Chinese, wide (720 px) and narrow (290 px), in the shared AIPE figure style
(scripts/figure_style.py); interactive figures have their frames and a manifest beside them
(docs/website-integration.md). The circuit diagrams of the five lessons wait for the repository's drawing kit and are
placeholders until then. Original drawings: nothing here is traced or redrawn from a book, paper, datasheet or website.

    python scripts/build_acdc_figures.py           write the figures
    python scripts/build_acdc_figures.py --check   fail if a committed file differs from the drawing code
"""
from __future__ import annotations

import functools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import inverter_output_filter as filter_lab  # noqa: E402
import multilevel_inverter as multilevel_lab  # noqa: E402
import pfc_boost as pfc_lab  # noqa: E402
import rectifier_diode as rectifier_lab  # noqa: E402
import single_phase_inverter as single_lab  # noqa: E402
import inverter_core as core  # noqa: E402
import lesson_figures as kit  # noqa: E402
from figure_style import Figure, Plot, size, units  # noqa: E402
from lesson_figures import MINUS, MU, OHM, T, both, unit, v  # noqa: E402

OUT = "assets/power-electronics/rectifiers-and-inverters"


def stems(plot: Plot, rows: list[tuple[float, float]], cls: str) -> None:
    """A line spectrum: one vertical line per harmonic, from the axis to its height."""
    for x, y in rows:
        plot.fig.line(plot.px(x), plot.py(0.0), plot.px(x), plot.py(y), cls)


def log_grid(plot: Plot, xs, x_labels, ys, y_labels) -> None:
    s = size("small")
    for value in xs:
        plot.fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
    for value, label in zip(ys, y_labels):
        plot.fig.line(plot.x, plot.py(value), plot.x + plot.w, plot.py(value), "grid thin")
        plot.fig.text(plot.x - units(6), plot.py(value) + s * 0.35, label, "s secf num", "end")
    plot.xticks(xs, x_labels)


# ------------------------------------------------------------------------------------------------ diode rectifiers

@functools.lru_cache(maxsize=None)
def rectifier(capacitance: float = 1000e-6) -> dict:
    return rectifier_lab.analyse(capacitance=capacitance)


def fig_rectifier_circuits() -> Figure:
    d = rectifier()
    return kit.placeholder(
        "diode-bridges",
        T("Four diodes turn a single-phase voltage into a DC voltage, six diodes a three-phase voltage",
          "四只二极管把单相电压变成直流电压，六只二极管把三相电压变成直流电压"),
        T(f"Left: {v(d['inputs']['voltage']):.0f} V, capacitor and a load of {v(d['inputs']['power']) / 1e3:.0f} kW. Right: "
          f"{v(d['inputs']['line_voltage']):.0f} V, inductor and a load of {v(d['inputs']['power_three']) / 1e3:.0f} kW",
          f"左：{v(d['inputs']['voltage']):.0f} V，电容和 {v(d['inputs']['power']) / 1e3:.0f} kW 的负载。右："
          f"{v(d['inputs']['line_voltage']):.0f} V，电感和 {v(d['inputs']['power_three']) / 1e3:.0f} kW 的负载"),
        T("Two circuits. Left, a single-phase source feeds a bridge of four diodes; across the output of the bridge lie a capacitor "
          "and the load. Right, a three-phase source feeds a bridge of six diodes, two for each line; an inductor in series with "
          "the output leads to the load.",
          "两个电路。左边，单相电源接到四只二极管组成的整流桥，整流桥输出端并联电容和负载。右边，三相电源接到六只二极管组成的整流桥，"
          "每条相线两只；输出端串联一只电感后接负载。"),
        [T("single-phase bridge with capacitor and load", "带电容和负载的单相整流桥"), T("three-phase bridge with inductor and load", "带电感和负载的三相整流桥")])


def fig_rectifier_single(capacitance: float = 1000e-6) -> Figure:
    d = rectifier(capacitance)
    s1 = d["single_phase"]
    rows = d["waveforms"]["single_phase"]
    s = size("small")
    fig = Figure(s * 3.4 + 196.0 + s * 3.4,
                 T("The capacitor is recharged in a short pulse near the crest, and the line current is that pulse",
                   "电容只在电压峰值附近的短脉冲里充电，电网电流就是这个脉冲"),
                 T(f"Rectified source voltage, capacitor voltage and line current over one period; {v(d['inputs']['power']) / 1e3:.0f} kW behind the capacitor",
                   f"一个周期内整流后的电源电压、电容电压和电网电流；电容后面接 {v(d['inputs']['power']) / 1e3:.0f} kW 负载"),
                 T("Two panels over one line period. Above, the rectified source voltage as two half sines, and the capacitor voltage, "
                   "which follows the source near each crest and falls slowly in between. Below, the line current: zero for most of "
                   "the period, with one short tall pulse before each crest, positive in the first half period and negative in the second.",
                   "一个电网周期内的两幅图。上图是整流后的电源电压（两个半正弦）和电容电压：电容电压在每个峰值附近跟随电源，其余时间缓慢下降。"
                   "下图是电网电流：大部分时间为零，每个峰值之前有一个又窄又高的脉冲，前半周期为正，后半周期为负。"), fixed=True)
    top = Plot(fig, 40, s * 3.4, 380, 92, (0.0, 360.0), (0.0, 360.0))
    top.grid([100.0, 200.0, 300.0], ["100", "200", unit("300", "V")])
    top.xaxis()
    top.curve([(v(r["angle"]), abs(v(r["source_voltage"]))) for r in rows], "sec dash")
    top.curve([(v(r["angle"]), v(r["capacitor_voltage"])) for r in rows], "s1 thick")
    low = Plot(fig, 40, s * 3.4 + 108.0, 380, 88, (0.0, 360.0), (-75.0, 75.0))
    low.grid([-50.0, 0.0, 50.0], [f"{MINUS}50", "0", unit("50", "A")], zero=False)
    low.curve([(v(r["angle"]), v(r["input_current"])) for r in rows], "s2 thick")
    low.xticks([0, 90, 180, 270, 360], ["0", "90", "180", "270", "360\u00b0"])
    fig.text(6.0, s * 1.0, T(f"{1e6 * capacitance:.0f} {MU}F: ripple {v(s1['ripple']):.0f} V, current peak {v(s1['peak_current']):.0f} A",
                             f"{1e6 * capacitance:.0f} {MU}F：纹波 {v(s1['ripple']):.0f} V，电流峰值 {v(s1['peak_current']):.0f} A"), "s")
    fig.text(6.0, s * 2.4, T(f"line current {v(s1['rms_current']):.1f} A RMS, power factor {v(s1['power_factor']):.2f}",
                             f"电网电流有效值 {v(s1['rms_current']):.1f} A，功率因数 {v(s1['power_factor']):.2f}"), "s secf")
    fig.cursor = s * 0.8
    fig.legend([("dash", "sec", T("rectified source voltage", "整流后的电源电压")), ("line", "s1", T("capacitor voltage", "电容电压")),
                ("line", "s2", T("line current", "电网电流"))])
    return fig


def rectifier_single_step(capacitance: float) -> dict:
    s1 = rectifier(capacitance)["single_phase"]
    ripple, peak, pf = v(s1["ripple"]), v(s1["peak_current"]), v(s1["power_factor"])
    return {
        "number": 1e6 * capacitance,
        "value": both(lambda: f"{1e6 * capacitance:.0f} {MU}F"),
        "alt": both(lambda: T(f"Capacitor of {1e6 * capacitance:.0f} microfarads: the DC voltage has a ripple of {ripple:.0f} V, the line current "
                              f"peaks at {peak:.0f} A and the power factor is {pf:.2f}.",
                              f"电容 {1e6 * capacitance:.0f} 微法：直流电压纹波 {ripple:.0f} V，电网电流峰值 {peak:.0f} A，功率因数 {pf:.2f}。")),
        "readouts": [
            {"label": both(lambda: T("Voltage ripple", "电压纹波")), "value": both(lambda: f"{ripple:.0f} V")},
            {"label": both(lambda: T("Current peak", "电流峰值")), "value": both(lambda: f"{peak:.0f} A")},
            {"label": both(lambda: T("Power factor", "功率因数")), "value": both(lambda: f"{pf:.2f}")},
        ],
    }


def fig_rectifier_harmonics() -> Figure:
    d = rectifier()
    rows = d["harmonics"]
    fig = Figure(196, T("The pulse is made of harmonics almost as large as its fundamental",
                        "这个脉冲由各次谐波组成，谐波几乎和基波一样大"),
                 T("Odd harmonics of the single-phase line current, RMS values in A; only the fundamental carries power",
                   "单相电网电流的各奇次谐波，有效值，单位 A；只有基波传输功率"),
                 T(f"Eight bars for the orders 1 to 15. The fundamental is {v(rows[0]['rms']):.1f} A. The third harmonic is "
                   f"{v(rows[1]['rms']):.1f} A, almost as large, and the bars fall only slowly to {v(rows[-1]['rms']):.1f} A at the fifteenth.",
                   f"第 1 到 15 次共八根柱。基波为 {v(rows[0]['rms']):.1f} A。三次谐波为 {v(rows[1]['rms']):.1f} A，几乎一样大；"
                   f"各柱下降很慢，到十五次仍有 {v(rows[-1]['rms']):.1f} A。"))
    plot = Plot(fig, 40, 12, 380, 150, (0.0, 16.0), (0.0, 5.2))
    plot.grid([1.0, 2.0, 3.0, 4.0, 5.0], ["1", "2", "3", "4", unit("5", "A")])
    plot.xaxis()
    for r in rows:
        plot.bar(r["order"], v(r["rms"]), 14.0, "s2f" if r["order"] > 1 else "s1f")
    plot.xticks([r["order"] for r in rows], [str(r["order"]) for r in rows])
    fig.cursor = size("small") * 0.8
    fig.legend([("box", "s1f", T("fundamental", "基波")), ("box", "s2f", T("harmonics", "谐波"))])
    return fig


def fig_rectifier_three() -> Figure:
    d = rectifier()
    t = d["three_phase"]
    rows = d["waveforms"]["three_phase"]
    fig = Figure(246, T("The three-phase bridge rides on the crests of the line voltages, and each line carries two blocks of current",
                        "三相整流桥沿线电压的峰顶走，每条相线流过两段方块电流"),
                 T(f"Phase voltages, DC voltage and the current of one line over one period; constant DC current of {v(t['dc_current']):.1f} A",
                   f"一个周期内的相电压、直流电压和一条相线的电流；直流电流恒为 {v(t['dc_current']):.1f} A"),
                 T(f"Two panels over one period. Above, three sinusoidal phase voltages and, higher up, the DC voltage: six equal humps "
                   f"per period between {v(t['lowest_voltage']):.0f} V and {v(t['peak_voltage']):.0f} V. Below, the current of one line: "
                   f"a positive block of {v(t['dc_current']):.1f} A for a third of the period while its phase voltage is the highest, "
                   "zero, and an equal negative block while it is the lowest.",
                   f"一个周期内的两幅图。上图是三个正弦相电压，以及位置更高的直流电压：每周期六个相同的波头，在 {v(t['lowest_voltage']):.0f} V 和 "
                   f"{v(t['peak_voltage']):.0f} V 之间。下图是一条相线的电流：该相电压最高时是持续三分之一周期的 {v(t['dc_current']):.1f} A 正方块，"
                   "然后为零，该相电压最低时是同样大小的负方块。"))
    top = Plot(fig, 40, 10, 380, 124, (0.0, 360.0), (-380.0, 620.0))
    top.grid([-300.0, 0.0, 300.0, 600.0], [f"{MINUS}300", "0", "300", unit("600", "V")], zero=False)
    for key, cls in (("phase_a", "s1"), ("phase_b", "sec"), ("phase_c", "sec")):
        top.curve([(v(r["angle"]), v(r[key])) for r in rows], cls)
    top.curve([(v(r["angle"]), v(r["dc_voltage"])) for r in rows], "s3 thick")
    low = Plot(fig, 40, 150, 380, 62, (0.0, 360.0), (-26.0, 26.0))
    low.grid([-20.0, 0.0, 20.0], [f"{MINUS}20", "0", unit("20", "A")], zero=False)
    low.steps([(v(r["angle"]), v(r["line_current_a"])) for r in rows], "s2 thick")
    low.xticks([0, 90, 180, 270, 360], ["0", "90", "180", "270", "360\u00b0"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s3", T(f"DC voltage, average {v(t['average_voltage']):.0f} V", f"直流电压，平均 {v(t['average_voltage']):.0f} V")),
                ("line", "s1", T("phase voltage of line a", "a 相电压")), ("line", "s2", T("current of line a", "a 相电流"))])
    return fig


def fig_rectifier_factor() -> Figure:
    d = rectifier()
    parts = ((T("single-phase, capacitor", "单相，电容"), v(d["single_phase"]["power_factor"]), "s2f"),
             (T("single-phase, inductor", "单相，电感"), v(d["inductive"]["power_factor"]), "s4f"),
             (T("three-phase, inductor", "三相，电感"), v(d["three_phase"]["power_factor"]), "s3f"))
    fig = Figure(196, T("How much of the line current carries power depends on the shape of the current",
                        "电网电流中有多少在传输功率，取决于电流的波形"),
                 T("Power factor of three diode rectifiers; a sinusoidal current in phase with the voltage would give 1",
                   "三种二极管整流电路的功率因数；与电压同相的正弦电流对应 1"),
                 T(f"Three bars. The single-phase bridge with a capacitor reaches {parts[0][1]:.2f}, the single-phase bridge with a "
                   f"smoothing inductor {parts[1][1]:.2f} and the three-phase bridge with an inductor {parts[2][1]:.3f}. The top grid line, 1, is a sinusoidal current in phase.",
                   f"三根柱。带电容的单相整流桥为 {parts[0][1]:.2f}，带平波电感的单相整流桥为 {parts[1][1]:.2f}，带电感的三相整流桥为 {parts[2][1]:.3f}。"
                   "最上面的网格线 1 对应同相的正弦电流。"))
    plot = Plot(fig, 40, 14, 380, 140, (0.0, 3.0), (0.0, 1.12))
    plot.grid([0.25, 0.5, 0.75, 1.0], ["0.25", "0.5", "0.75", "1"])
    plot.xaxis()
    for k, (name, value, cls) in enumerate(parts):
        plot.bar(k + 0.5, value, 56.0, cls)
        fig.text(plot.px(k + 0.5), plot.py(value) - 5, f"{value:.3f}" if k == 2 else f"{value:.2f}", "s num", "middle")
    fig.cursor = size("small") * 0.8
    fig.legend([("box", cls, name) for name, _, cls in parts])
    return fig


# ------------------------------------------------------------------------------------------------ power factor correction

@functools.lru_cache(maxsize=None)
def pfc(power: float = 1000.0) -> dict:
    return pfc_lab.analyse(power=power, simulate_circuit=False)


def fig_pfc_circuit() -> Figure:
    d = pfc()
    return kit.placeholder(
        "pfc-boost",
        T("A boost converter behind the bridge draws the current it is told to draw", "整流桥后面的 Boost 变换器按给定的波形取电流"),
        T(f"{v(d['inputs']['voltage']):.0f} V line, {v(d['inputs']['v_out']):.0f} V output, {v(d['inputs']['power']) / 1e3:.0f} kW; "
          f"{1e6 * v(d['inputs']['inductance']):.0f} {MU}H, {1e6 * v(d['inputs']['capacitance']):.0f} {MU}F, {v(d['inputs']['switching_frequency']) / 1e3:.0f} kHz",
          f"电网 {v(d['inputs']['voltage']):.0f} V，输出 {v(d['inputs']['v_out']):.0f} V，{v(d['inputs']['power']) / 1e3:.0f} kW；"
          f"{1e6 * v(d['inputs']['inductance']):.0f} {MU}H，{1e6 * v(d['inputs']['capacitance']):.0f} {MU}F，{v(d['inputs']['switching_frequency']) / 1e3:.0f} kHz"),
        T("A circuit. The line feeds a bridge of four diodes through a small filter capacitor. Behind the bridge there is no large "
          "capacitor: an inductor leads to a switch to the return line and, through a diode, to the output capacitor and the load. "
          "Two control loops are indicated: a fast one that makes the inductor current follow the rectified line voltage, and a "
          "slow one that sets the size of that current so that the output voltage stays at its value.",
          "一个电路。电网经一只小滤波电容接到四只二极管组成的整流桥。整流桥后面没有大电容：一只电感接到连向回线的开关，并经二极管接到输出电容和负载。"
          "图中标出两个控制环：快环使电感电流跟随整流后的电网电压，慢环调节这个电流的大小，使输出电压保持在给定值。"),
        [T("line, filter capacitor and diode bridge", "电网、滤波电容和整流桥"), T("boost stage: inductor, switch, diode, output capacitor", "Boost 级：电感、开关、二极管、输出电容"),
         T("current loop (fast) and voltage loop (slow)", "电流环（快）和电压环（慢）")])


def fig_pfc_line() -> Figure:
    d = pfc()
    rows = d["waveforms"]
    fig = Figure(246, T("The duty cycle follows the line voltage, so that the current can follow it too",
                        "占空比跟着电网电压变，电流才能也跟着它变"),
                 T("Rectified line voltage, average inductor current and duty cycle over one half line period",
                   "半个电网周期内整流后的电网电压、电感电流平均值和占空比"),
                 T(f"Two panels over a half period. Above, the rectified line voltage, a half sine with a peak of {v(d['line']['peak_voltage']):.0f} V "
                   f"below the output voltage of {v(d['inputs']['v_out']):.0f} V, and the inductor current, a half sine in phase with it and "
                   f"{v(d['line']['peak_current']):.2f} A high. Below, the duty cycle: 1 at the zero crossings and {v(d['duty']['at_the_crest']):.2f} at the crest.",
                   f"半个周期内的两幅图。上图是整流后的电网电压：峰值 {v(d['line']['peak_voltage']):.0f} V 的半正弦，低于 {v(d['inputs']['v_out']):.0f} V 的输出电压；"
                   f"以及与之同相的电感电流：峰值 {v(d['line']['peak_current']):.2f} A 的半正弦。下图是占空比：过零点处为 1，峰值处为 {v(d['duty']['at_the_crest']):.2f}。"))
    top = Plot(fig, 40, 10, 380, 110, (0.0, 180.0), (0.0, 440.0))
    top.grid([100.0, 200.0, 300.0, 400.0], ["100", "200", "300", unit("400", "V")])
    top.xaxis()
    top.reference(v(d["inputs"]["v_out"]), T("output voltage", "输出电压"))
    top.curve([(v(r["angle"]), v(r["line_voltage"])) for r in rows], "s1 thick")
    scale = 300.0 / v(d["line"]["peak_current"])        # the current drawn on the voltage axis, labelled at its crest
    top.curve([(v(r["angle"]), scale * v(r["current"])) for r in rows], "s2 thick")
    top.label(90.0, 300.0, f"{v(d['line']['peak_current']):.2f} A", "middle", dy=14, cls="s")
    low = Plot(fig, 40, 136, 380, 70, (0.0, 180.0), (0.0, 1.1))
    low.grid([0.5, 1.0], ["0.5", "1"])
    low.xaxis()
    low.curve([(v(r["angle"]), v(r["duty"])) for r in rows], "s3 thick")
    low.xticks([0, 45, 90, 135, 180], ["0", "45", "90", "135", "180\u00b0"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("rectified line voltage", "整流后的电网电压")), ("line", "s2", T("inductor current (average)", "电感电流（平均值）")),
                ("line", "s3", T("duty cycle", "占空比"))])
    return fig


def pfc_row(power: float) -> dict:
    return next(r for r in pfc()["against_power"] if abs(v(r["power"]) - power) < 1e-9)


def fig_pfc_ripple(power: float = 1000.0) -> Figure:
    d, row = pfc(power), pfc_row(power)
    rows = d["waveforms"]
    s = size("small")
    limit = v(row["discontinuous_until"])
    fig = Figure(s * 3.4 + 160.0 + s * 3.4,
                 T("The inductor current is a sine with a band of switching ripple around it", "电感电流是一条正弦，外面裹着一圈开关纹波"),
                 T(f"Average inductor current and its ripple band over a half line period; {1e6 * v(d['inputs']['inductance']):.0f} {MU}H at "
                   f"{v(d['inputs']['switching_frequency']) / 1e3:.0f} kHz",
                   f"半个电网周期内的电感电流平均值及其纹波带；{1e6 * v(d['inputs']['inductance']):.0f} {MU}H，{v(d['inputs']['switching_frequency']) / 1e3:.0f} kHz"),
                 T("A half sine, the average inductor current, inside a shaded band that reaches from the lowest to the highest value of the "
                   "current within a switching period. The band is widest where the line voltage is half the output voltage and narrower "
                   "at the crest. Where the band starts from zero, near the zero crossings, the stretch is marked: there the current is "
                   "discontinuous.",
                   "一条半正弦表示电感电流的平均值，外面的阴影带从一个开关周期内电流的最小值伸到最大值。电网电压等于输出电压一半的地方带最宽，峰值处较窄。"
                   "在过零点附近，带从零开始，这些区段做了标记：那里电流是断续的。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 160, (0.0, 180.0), (0.0, 7.6))
    plot.grid([2.0, 4.0, 6.0], ["2", "4", unit("6", "A")])
    plot.xaxis()
    if limit > 0.0:
        plot.band(0.0, min(limit, 90.0))
        plot.band(180.0 - min(limit, 90.0), 180.0)
    upper = [(v(r["angle"]), v(r["crest"])) for r in rows]
    lower = [(v(r["angle"]), v(r["valley"])) for r in rows]
    fig.polygon([(plot.px(x), plot.py(y)) for x, y in upper + lower[::-1]], "t2")
    plot.curve([(v(r["angle"]), v(r["current"])) for r in rows], "s2 thick")
    plot.xticks([0, 45, 90, 135, 180], ["0", "45", "90", "135", "180\u00b0"])
    fig.text(6.0, s * 1.0, T(f"{power:.0f} W: sine peak {v(row['peak_current']):.2f} A, discontinuous {100 * v(row['discontinuous_share']):.0f} %",
                             f"{power:.0f} W：正弦峰值 {v(row['peak_current']):.2f} A，周期的 {100 * v(row['discontinuous_share']):.0f} % 为断续"), "s")
    fig.text(6.0, s * 2.4, T(f"power factor with the filter capacitor {v(row['power_factor_with_filter_capacitor']):.3f}",
                             f"计入滤波电容后的功率因数 {v(row['power_factor_with_filter_capacitor']):.3f}"), "s secf")
    fig.cursor = s * 0.8
    fig.legend([("line", "s2", T("average current", "平均电流")), ("box", "t2", T("ripple band", "纹波带")), ("box", "accent", T("discontinuous", "断续"))])
    return fig


def pfc_ripple_step(power: float) -> dict:
    row = pfc_row(power)
    peak, share, pf = v(row["peak_current"]), 100 * v(row["discontinuous_share"]), v(row["power_factor_with_filter_capacitor"])
    return {
        "number": power,
        "value": both(lambda: f"{power:.0f} W"),
        "alt": both(lambda: T(f"Load of {power:.0f} W: the sine of the inductor current peaks at {peak:.2f} A, the current is discontinuous for "
                              f"{share:.0f} per cent of the period, and the power factor with the filter capacitor is {pf:.3f}.",
                              f"负载 {power:.0f} W：电感电流的正弦峰值 {peak:.2f} A，周期的 {share:.0f} % 电流断续，计入滤波电容后的功率因数为 {pf:.3f}。")),
        "readouts": [
            {"label": both(lambda: T("Peak of the sine", "正弦峰值")), "value": both(lambda: f"{peak:.2f} A")},
            {"label": both(lambda: T("Discontinuous", "断续占比")), "value": both(lambda: f"{share:.0f} %")},
            {"label": both(lambda: T("Power factor", "功率因数")), "value": both(lambda: f"{pf:.3f}")},
        ],
    }


def fig_pfc_power() -> Figure:
    d = pfc()
    rows = d["waveforms"]
    out = d["output"]
    fig = Figure(246, T("The line delivers power in pulses, the load takes it evenly, and the capacitor holds the difference",
                        "电网送来的功率是脉动的，负载取用的功率是平稳的，差额由电容承担"),
                 T("Power from the line, power to the load, and the ripple of the output voltage over one half line period",
                   "半个电网周期内的电网输入功率、负载功率和输出电压纹波"),
                 T(f"Two panels over a half period. Above, the power from the line, which swings between zero and {v(d['line']['peak_power']) / 1e3:.0f} kW, "
                   f"and the constant power of the load, {v(d['inputs']['power']) / 1e3:.0f} kW. Below, the deviation of the output voltage from its "
                   f"average: one full sine within the half period, {v(out['ripple']):.1f} V from its lowest to its highest value.",
                   f"半个周期内的两幅图。上图是电网输入功率，在零和 {v(d['line']['peak_power']) / 1e3:.0f} kW 之间摆动；以及负载的恒定功率 {v(d['inputs']['power']) / 1e3:.0f} kW。"
                   f"下图是输出电压对其平均值的偏差：半个周期内正好一个完整的正弦，从最低到最高为 {v(out['ripple']):.1f} V。"))
    top = Plot(fig, 40, 10, 380, 110, (0.0, 180.0), (0.0, 2300.0))
    top.grid([1000.0, 2000.0], ["1", unit("2", "kW")])
    top.xaxis()
    top.area([(v(r["angle"]), v(r["power"])) for r in rows], "t1")
    top.curve([(v(r["angle"]), v(r["power"])) for r in rows], "s1 thick")
    top.reference(v(d["inputs"]["power"]), T("load", "负载"))
    low = Plot(fig, 40, 136, 380, 70, (0.0, 180.0), (-12.0, 12.0))
    low.grid([-8.0, 0.0, 8.0], [f"{MINUS}8", "0", unit("8", "V")], zero=False)
    low.curve([(v(r["angle"]), v(r["output_ripple"])) for r in rows], "s3 thick")
    low.xticks([0, 45, 90, 135, 180], ["0", "45", "90", "135", "180\u00b0"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("power from the line", "电网输入功率")),
                ("line", "s3", T(f"output voltage ripple, {v(out['ripple']):.1f} V at {v(out['ripple_frequency']):.0f} Hz", f"输出电压纹波，{v(out['ripple']):.1f} V，{v(out['ripple_frequency']):.0f} Hz"))])
    return fig


def fig_pfc_limits() -> Figure:
    d = pfc()
    rows = d["against_power"]
    fig = Figure(196, T("At light load the filter capacitor and discontinuous conduction take over", "轻载时，滤波电容和断续导通开始起主要作用"),
                 T("Against the load: power factor with the filter capacitor alone, and the share of the period in which the current is discontinuous",
                   "随负载变化：只计入滤波电容时的功率因数，以及电流断续的时间占周期的比例"),
                 T(f"Two curves against the load from {v(rows[0]['power']):.0f} W to {v(rows[-1]['power']):.0f} W. The power factor stays close to 1 at "
                   f"full load and falls to {v(rows[0]['power_factor_with_filter_capacitor']):.3f} at the lightest load. The share of the period with "
                   f"discontinuous current is zero above {v(d['conduction']['continuous_everywhere_above']):.0f} W and rises to "
                   f"{100 * v(rows[0]['discontinuous_share']):.0f} per cent at the lightest load.",
                   f"负载从 {v(rows[0]['power']):.0f} W 到 {v(rows[-1]['power']):.0f} W 时的两条曲线。功率因数在满载时接近 1，最轻载时降到 "
                   f"{v(rows[0]['power_factor_with_filter_capacitor']):.3f}。电流断续的时间占比在 {v(d['conduction']['continuous_everywhere_above']):.0f} W 以上为零，"
                   f"最轻载时升到 {100 * v(rows[0]['discontinuous_share']):.0f} %。"))
    plot = Plot(fig, 40, 12, 380, 140, (0.0, 1050.0), (0.0, 1.1))
    plot.grid([0.25, 0.5, 0.75, 1.0], ["0.25", "0.5", "0.75", "1"])
    plot.xaxis()
    plot.curve([(v(r["power"]), v(r["power_factor_with_filter_capacitor"])) for r in rows], "s1 thick")
    plot.curve([(v(r["power"]), v(r["discontinuous_share"])) for r in rows], "s2 thick")
    for r in rows:
        plot.marker(v(r["power"]), v(r["power_factor_with_filter_capacitor"]), "s1f")
        plot.marker(v(r["power"]), v(r["discontinuous_share"]), "s2f")
    plot.xticks([0, 250, 500, 750, 1000], ["0", "250", "500", "750", "1000 W"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("power factor", "功率因数")), ("line", "s2", T("discontinuous share of the period", "断续时间占周期的比例"))])
    return fig


# ------------------------------------------------------------------------------------------------ single-phase inverter

@functools.lru_cache(maxsize=None)
def single() -> dict:
    return single_lab.analyse()


def fig_single_bridges() -> Figure:
    d = single()
    return kit.placeholder(
        "half-and-full-bridge",
        T("One leg gives two output levels, two legs give three", "一个桥臂给出两个输出电平，两个桥臂给出三个"),
        T(f"Half bridge on {v(d['half_bridge']['dc_link']):.0f} V and full bridge on {v(d['bipolar']['dc_link']):.0f} V, both for {v(d['inputs']['v_out']):.0f} V at the output",
          f"{v(d['half_bridge']['dc_link']):.0f} V 上的半桥和 {v(d['bipolar']['dc_link']):.0f} V 上的全桥，输出都是 {v(d['inputs']['v_out']):.0f} V"),
        T("Two circuits. Left, a half bridge: a DC link split into two equal capacitors, one leg of two switches across it, and the "
          "load between the midpoint of the leg and the midpoint of the link. Right, a full bridge: two legs across one DC link, and "
          "the load between their midpoints. In both an inductor is in series with the load.",
          "两个电路。左边是半桥：直流母线由两只相同的电容分成两半，一个由两只开关组成的桥臂跨接在母线上，负载接在桥臂中点和母线中点之间。"
          "右边是全桥：两个桥臂跨接在同一条直流母线上，负载接在两个桥臂的中点之间。两个电路里负载都串联一只电感。"),
        [T("half bridge: one leg and a split DC link", "半桥：一个桥臂和分成两半的直流母线"), T("full bridge: two legs on one DC link", "全桥：同一母线上的两个桥臂")])


def fig_single_waveforms() -> Figure:
    d = single()
    rows = d["waveforms"]
    x = lambda r: v(r["carrier_periods"])
    fig = Figure(262, T("Bipolar PWM switches between plus and minus; unipolar PWM adds zero and pulses twice as often",
                        "双极性在正负之间切换；单极性多一个零电平，脉冲频率加倍"),
                 T("Reference, carrier and the output voltage of the full bridge over four carrier periods near the crest of the reference",
                   "参考波峰值附近四个载波周期内的参考波、载波和全桥输出电压"),
                 T("Three panels over four carrier periods. Above, a triangular carrier, the reference, which is nearly constant here, and "
                   "its inverse. In the middle, the output with bipolar PWM: it jumps between plus and minus the link voltage once per "
                   "carrier period. Below, the output with unipolar PWM: pulses between zero and plus the link voltage, two per carrier period.",
                   "四个载波周期内的三幅图。上图是三角载波、在这段时间里近似不变的参考波，以及它的反相。中图是双极性 PWM 的输出：每个载波周期在正、负母线电压之间来回跳一次。"
                   "下图是单极性 PWM 的输出：在零和正母线电压之间的脉冲，每个载波周期两个。"))
    top = Plot(fig, 40, 10, 380, 64, (0.0, 4.0), (-1.15, 1.15))
    top.grid([-1.0, 0.0, 1.0], [f"{MINUS}1", "0", "1"], zero=False)
    top.curve([(x(r), v(r["carrier"])) for r in rows], "sec")
    top.curve([(x(r), v(r["reference"])) for r in rows], "s1 thick")
    top.curve([(x(r), -v(r["reference"])) for r in rows], "s2 thick")
    mid = Plot(fig, 40, 90, 380, 56, (0.0, 4.0), (-480.0, 480.0))
    mid.grid([-400.0, 0.0, 400.0], [f"{MINUS}400", "0", unit("400", "V")], zero=False)
    mid.steps([(x(r), v(r["bipolar"])) for r in rows], "s1 thick")
    low = Plot(fig, 40, 162, 380, 56, (0.0, 4.0), (-480.0, 480.0))
    low.grid([-400.0, 0.0, 400.0], [f"{MINUS}400", "0", unit("400", "V")], zero=False)
    low.steps([(x(r), v(r["unipolar"])) for r in rows], "s3 thick")
    low.xticks([0, 1, 2, 3, 4], ["0", "1", "2", "3", "4"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "sec", T("carrier", "载波")), ("line", "s1", T("reference of the first leg; bipolar output", "第一个桥臂的参考波；双极性输出")),
                ("line", "s2", T("inverted reference of the second leg", "第二个桥臂的反相参考波")), ("line", "s3", T("unipolar output", "单极性输出"))])
    return fig


def fig_single_spectra() -> Figure:
    d = single()
    f_sw = v(d["modulation"]["switching_frequency"]) / 1e3
    fig = Figure(236, T("With unipolar PWM the first group of harmonics moves to twice the switching frequency and shrinks",
                        "采用单极性 PWM 时，第一组谐波移到两倍开关频率处，而且变小"),
                 T("Harmonics of the output voltage above one per cent of the fundamental, peak values, against frequency",
                   "输出电压中超过基波百分之一的谐波，峰值，随频率的分布"),
                 T(f"Two line spectra up to 32 kHz. Above, bipolar PWM: a tall line of {v(d['bipolar']['largest_harmonic_peak']):.0f} V at the "
                   f"switching frequency of {f_sw:.2f} kHz with sidebands, and further groups at twice and three times that frequency. Below, "
                   f"unipolar PWM: nothing at the switching frequency; the first group lies at twice that frequency and its largest line is "
                   f"{v(d['unipolar']['largest_harmonic_peak']):.0f} V. Both have the same fundamental at the left edge.",
                   f"到 32 kHz 为止的两幅线谱。上图是双极性 PWM：在 {f_sw:.2f} kHz 的开关频率处有一条 {v(d['bipolar']['largest_harmonic_peak']):.0f} V 的高谱线及其边带，"
                   f"两倍和三倍频率处还有几组。下图是单极性 PWM：开关频率处什么也没有；第一组在两倍开关频率处，最大的谱线为 {v(d['unipolar']['largest_harmonic_peak']):.0f} V。"
                   "两者左端的基波相同。"))
    for index, (kind, cls) in enumerate((("bipolar", "s1 thick"), ("unipolar", "s3 thick"))):
        plot = Plot(fig, 40, 10 + index * 98, 380, 82, (0.0, 32.0), (0.0, 360.0))
        plot.grid([100.0, 200.0, 300.0], ["100", "200", unit("300", "V")])
        plot.xaxis()
        stems(plot, [(v(r["frequency"]) / 1e3, v(r["peak"])) for r in d["spectra"][kind]], cls)
        plot.label(31.5, 300.0, T("bipolar", "双极性") if kind == "bipolar" else T("unipolar", "单极性"), "end", cls="s secf")
        if index:
            plot.xticks([0, 10, 20, 30], ["0", "10", "20", "30 kHz"])
    fig.cursor = size("small") * 0.6
    fig.legend([("line", "s1", T(f"bipolar: largest {v(d['bipolar']['largest_harmonic_peak']):.0f} V", f"双极性：最大 {v(d['bipolar']['largest_harmonic_peak']):.0f} V")),
                ("line", "s3", T(f"unipolar: largest {v(d['unipolar']['largest_harmonic_peak']):.0f} V", f"单极性：最大 {v(d['unipolar']['largest_harmonic_peak']):.0f} V"))])
    return fig


def single_row(m: float) -> dict:
    return next(r for r in single()["against_modulation"] if abs(v(r["modulation_index"]) - m) < 1e-9)


SINGLE_STEPS = tuple(v(r["modulation_index"]) for r in single()["against_modulation"])
SINGLE_DEFAULT = v(single()["modulation"]["modulation_index"])


def fig_single_ripple(m: float = SINGLE_DEFAULT) -> Figure:
    d, row = single(), single_row(m)
    rows = d["against_modulation"]
    s = size("small")
    fig = Figure(s * 3.4 + 150.0 + s * 3.4,
                 T("With unipolar PWM the same inductor carries far less ripple current", "采用单极性 PWM 时，同一只电感里的纹波电流小得多"),
                 T(f"Largest peak-to-peak ripple current in {1e3 * v(d['inputs']['inductance']):.1f} mH against the modulation index",
                   f"{1e3 * v(d['inputs']['inductance']):.1f} mH 电感中纹波电流的最大峰峰值随调制比的变化"),
                 T("Two curves against the modulation index. The ripple with bipolar PWM is nearly constant and high. The ripple with unipolar "
                   "PWM is far lower: it rises with the modulation index up to one half and stays level beyond. A marker on each curve "
                   "shows the modulation index that is selected.",
                   "随调制比变化的两条曲线。双极性 PWM 的纹波几乎不变，而且很高。单极性 PWM 的纹波低得多：调制比到一半以前随之上升，之后持平。"
                   "两条曲线上各有一个标记点表示所选的调制比。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 150, (0.1, 1.0), (0.0, 9.5))
    plot.grid([2.0, 4.0, 6.0, 8.0], ["2", "4", "6", unit("8", "A")])
    plot.xaxis()
    for kind, cls in (("bipolar", "s1"), ("unipolar", "s3")):
        plot.curve([(v(r["modulation_index"]), v(r[kind]["ripple_current_peak_to_peak"])) for r in rows], cls + " thick")
        plot.marker(m, v(row[kind]["ripple_current_peak_to_peak"]), cls + "f")
    plot.xticks([0.2, 0.4, 0.6, 0.8, 1.0], ["0.2", "0.4", "0.6", "0.8", "1"])
    fig.text(6.0, s * 1.0, T(f"{m:.2f}: bipolar {v(row['bipolar']['ripple_current_peak_to_peak']):.2f} A, unipolar {v(row['unipolar']['ripple_current_peak_to_peak']):.2f} A",
                             f"调制比 {m:.2f}：双极性 {v(row['bipolar']['ripple_current_peak_to_peak']):.2f} A，单极性 {v(row['unipolar']['ripple_current_peak_to_peak']):.2f} A"), "s")
    fig.text(6.0, s * 2.4, T(f"largest harmonic: {v(row['bipolar']['largest_harmonic_peak']):.0f} V and {v(row['unipolar']['largest_harmonic_peak']):.0f} V",
                             f"最大谐波：{v(row['bipolar']['largest_harmonic_peak']):.0f} V 和 {v(row['unipolar']['largest_harmonic_peak']):.0f} V"), "s secf")
    fig.cursor = s * 0.8
    fig.legend([("line", "s1", T("bipolar", "双极性")), ("line", "s3", T("unipolar", "单极性"))])
    return fig


def single_ripple_step(m: float) -> dict:
    row = single_row(m)
    a, b, h = v(row["bipolar"]["ripple_current_peak_to_peak"]), v(row["unipolar"]["ripple_current_peak_to_peak"]), v(row["unipolar"]["largest_harmonic_peak"])
    return {
        "number": round(m, 4),
        "value": both(lambda: f"{m:.2f}"),
        "alt": both(lambda: T(f"Modulation index {m:.2f}: the ripple current is {a:.2f} A peak to peak with bipolar PWM and {b:.2f} A with unipolar PWM, "
                              f"whose largest harmonic is {h:.0f} V.",
                              f"调制比 {m:.2f}：双极性 PWM 的纹波电流峰峰值为 {a:.2f} A，单极性 PWM 为 {b:.2f} A；单极性的最大谐波为 {h:.0f} V。")),
        "readouts": [
            {"label": both(lambda: T("Ripple, bipolar", "纹波，双极性")), "value": both(lambda: f"{a:.2f} A")},
            {"label": both(lambda: T("Ripple, unipolar", "纹波，单极性")), "value": both(lambda: f"{b:.2f} A")},
            {"label": both(lambda: T("Largest harmonic, unipolar", "最大谐波，单极性")), "value": both(lambda: f"{h:.0f} V")},
        ],
    }


def fig_single_compare() -> Figure:
    d = single()
    names = (T("half bridge", "半桥"), T("bipolar", "全桥，双极性"), T("unipolar", "全桥，单极性"))
    kinds = ("half_bridge", "bipolar", "unipolar")
    fig = Figure(196, T("What a switch must block and how far the output jumps", "开关要承受多高的电压，输出一次跳多大"),
                 T(f"Blocking voltage of a switch and step of the output voltage for the same output of {v(d['inputs']['v_out']):.0f} V; half bridge, and full bridge with bipolar and unipolar PWM",
                   f"输出同为 {v(d['inputs']['v_out']):.0f} V 时，开关的阻断电压和输出电压的阶跃"),
                 T(f"Three pairs of bars. Half bridge: the switch blocks {v(d['half_bridge']['blocking_voltage']):.0f} V and the output steps by "
                   f"{v(d['half_bridge']['voltage_step']):.0f} V. Full bridge with bipolar PWM: {v(d['bipolar']['blocking_voltage']):.0f} V and "
                   f"{v(d['bipolar']['voltage_step']):.0f} V. Full bridge with unipolar PWM: {v(d['unipolar']['blocking_voltage']):.0f} V and "
                   f"{v(d['unipolar']['voltage_step']):.0f} V.",
                   f"三组柱。半桥：开关阻断 {v(d['half_bridge']['blocking_voltage']):.0f} V，输出每次跳 {v(d['half_bridge']['voltage_step']):.0f} V。"
                   f"双极性全桥：{v(d['bipolar']['blocking_voltage']):.0f} V 和 {v(d['bipolar']['voltage_step']):.0f} V。"
                   f"单极性全桥：{v(d['unipolar']['blocking_voltage']):.0f} V 和 {v(d['unipolar']['voltage_step']):.0f} V。"))
    plot = Plot(fig, 40, 14, 380, 130, (0.0, 3.0), (0.0, 920.0))
    plot.grid([200.0, 400.0, 600.0, 800.0], ["200", "400", "600", unit("800", "V")])
    plot.xaxis()
    for k, (name, kind) in enumerate(zip(names, kinds)):
        for offset, key, cls in ((-0.17, "blocking_voltage", "s1f"), (0.17, "voltage_step", "s2f")):
            value = v(d[kind][key])
            plot.bar(k + 0.5 + offset, value, 34.0, cls)
            fig.text(plot.px(k + 0.5 + offset), plot.py(value) - 5, f"{value:.0f}", "s num", "middle")
        fig.text(plot.px(k + 0.5), plot.y + plot.h + size("small") * 1.25, name, "s secf", "middle")
    fig.cursor = size("small") * 1.9
    fig.legend([("box", "s1f", T("voltage a switch blocks", "开关的阻断电压")), ("box", "s2f", T("step of the output voltage", "输出电压的阶跃"))])
    return fig


# ------------------------------------------------------------------------------------------------ output filters

@functools.lru_cache(maxsize=None)
def filt(damping: float = 2.0) -> dict:
    return filter_lab.analyse(damping=damping)


def fig_filter_circuits() -> Figure:
    d = filt()
    return kit.placeholder(
        "output-filters",
        T("Three filters between the bridge and what it feeds: L, LC and LCL", "逆变桥与负载或电网之间的三种滤波器：L、LC 和 LCL"),
        T(f"One phase of each: {1e3 * v(d['inductor']['inductance']):.1f} mH; {1e3 * v(d['lc']['inductance']):.1f} mH with {1e6 * v(d['lc']['capacitance']):.0f} {MU}F; "
          f"{1e3 * v(d['inputs']['l_converter']):.1f} mH, {1e6 * v(d['inputs']['capacitance']):.0f} {MU}F and {1e3 * v(d['inputs']['l_grid']):.1f} mH",
          f"各画一相：{1e3 * v(d['inductor']['inductance']):.1f} mH；{1e3 * v(d['lc']['inductance']):.1f} mH 配 {1e6 * v(d['lc']['capacitance']):.0f} {MU}F；"
          f"{1e3 * v(d['inputs']['l_converter']):.1f} mH、{1e6 * v(d['inputs']['capacitance']):.0f} {MU}F 和 {1e3 * v(d['inputs']['l_grid']):.1f} mH"),
        T("Three circuits, one phase each, with the bridge at the left as a source of pulsed voltage. First, an inductor in series "
          "to the grid. Second, an inductor in series and a capacitor across the load. Third, an inductor, then a capacitor across "
          "the line with a small resistor in series with it, then a second inductor to the grid.",
          "三个电路，各画一相，左边的逆变桥用脉冲电压源表示。第一个：一只电感串联接到电网。第二个：串联一只电感，再在负载两端并联一只电容。"
          "第三个：一只电感，然后是跨接在线上的电容（串联一只小电阻），再经第二只电感接到电网。"),
        [T("L: an inductor to the grid", "L：一只电感接电网"), T("LC: inductor and capacitor, for a load", "LC：电感和电容，带负载"),
         T("LCL: inductor, damped capacitor, inductor, to the grid", "LCL：电感、带阻尼的电容、电感，接电网")])


def fig_filter_harmonics() -> Figure:
    d = filt()
    op = core.OperatingPoint()
    volts = filter_lab.phase_harmonics(op, 3 * op.pulses + 20)
    first = op.modulation_index * 0.5 * op.v_dc
    rows = [(n * op.f_out / 1e3, a) for n, a in volts.items() if a > 0.01 * first]
    big = d["largest_harmonic"]
    fig = Figure(196, T("The bridge voltage holds its harmonics in groups around the multiples of the switching frequency",
                        "逆变桥电压的谐波成组地聚在开关频率的各整数倍附近"),
                 T(f"Harmonics of the phase voltage of the three-phase bridge above one per cent of the fundamental, peak values; fundamental {first:.0f} V",
                   f"三相逆变桥相电压中超过基波百分之一的谐波，峰值；基波 {first:.0f} V"),
                 T(f"A line spectrum up to 32 kHz with three groups of lines, near 10, 20 and 30 kHz. The largest line, {v(big['peak']):.0f} V, "
                   f"lies at {v(big['frequency']) / 1e3:.2f} kHz in the second group. Between the groups there is nothing.",
                   f"到 32 kHz 为止的线谱，有三组谱线，分别在 10、20 和 30 kHz 附近。最大的一条为 {v(big['peak']):.0f} V，位于第二组中的 "
                   f"{v(big['frequency']) / 1e3:.2f} kHz。各组之间什么也没有。"))
    plot = Plot(fig, 40, 12, 380, 140, (0.0, 32.0), (0.0, 135.0))
    plot.grid([40.0, 80.0, 120.0], ["40", "80", unit("120", "V")])
    plot.xaxis()
    stems(plot, rows, "s1 thick")
    plot.xticks([0, 10, 20, 30], ["0", "10", "20", "30 kHz"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("harmonics of the phase voltage", "相电压的谐波"))])
    return fig


def response_plot(fig: Figure, y: float, h: float, d: dict, damped: bool = True) -> Plot:
    plot = Plot(fig, 40, y, 380, h, (2.0, 5.0), (-6.6, 1.0))
    log_grid(plot, [2.0, 3.0, 4.0, 5.0], ["100 Hz", "1 kHz", "10 kHz", "100 kHz"], [-6.0, -4.0, -2.0, 0.0], ["10\u207b\u2076", "10\u207b\u2074", "0.01", "1"])
    rows = d["response"]
    clip = lambda value: max(min(math.log10(value), 1.0), -6.6)
    plot.curve([(math.log10(v(r["frequency"])), clip(v(r["inductor"]))) for r in rows], "sec dash")
    plot.curve([(math.log10(v(r["frequency"])), clip(v(r["lcl_damped" if damped else "lcl_undamped"]))) for r in rows], "s1 thick")
    f_sw = v(d["operating_point"]["switching_frequency"])
    fig.line(plot.px(math.log10(f_sw)), plot.y, plot.px(math.log10(f_sw)), plot.y + plot.h, "s2 dot")
    return plot


def fig_filter_response() -> Figure:
    d = filt()
    lcl = d["lcl"]
    fig = Figure(214, T("Above its resonance the LCL filter falls much faster than an inductor",
                        "在谐振频率以上，LCL 滤波器的衰减比一只电感快得多"),
                 T("Grid current per volt of bridge voltage, in A/V, against frequency, both on logarithmic scales",
                   "每伏逆变桥电压产生的电网电流（单位 A/V）随频率的变化，双对数坐标"),
                 T(f"Two curves that fall with frequency. The dashed one, the inductor of {1e3 * v(d['inductor']['inductance']):.1f} mH, is a straight line. "
                   f"The solid one, the LCL filter, runs close to it at low frequency, rises to a hump at its resonance of "
                   f"{v(lcl['resonance_frequency']) / 1e3:.1f} kHz and then falls far more steeply. A dotted vertical line marks the switching "
                   "frequency, where the LCL curve lies well below the inductor.",
                   f"两条随频率下降的曲线。虚线是 {1e3 * v(d['inductor']['inductance']):.1f} mH 的电感，是一条直线。实线是 LCL 滤波器：低频时与虚线接近，"
                   f"在 {v(lcl['resonance_frequency']) / 1e3:.1f} kHz 的谐振处鼓起一个峰，然后下降得陡得多。竖直点线标出开关频率，那里 LCL 的曲线远在电感之下。"))
    plot = response_plot(fig, 10, 160, d)
    plot.label(math.log10(v(lcl["resonance_frequency"])), 0.4, T(f"resonance {v(lcl['resonance_frequency']) / 1e3:.1f} kHz", f"谐振 {v(lcl['resonance_frequency']) / 1e3:.1f} kHz"), "end", dx=-4, cls="s secf")
    fig.cursor = size("small") * 0.8
    fig.legend([("dash", "sec", T(f"inductor {1e3 * v(d['inductor']['inductance']):.1f} mH", f"电感 {1e3 * v(d['inductor']['inductance']):.1f} mH")),
                ("line", "s1", T("LCL filter, damped", "LCL 滤波器，带阻尼")), ("dash", "s2", T("switching frequency", "开关频率"))])
    return fig


def damping_row(r: float) -> dict:
    return next(x for x in filt()["against_damping"] if abs(v(x["damping"]) - r) < 1e-12)


def peak_text(row: dict) -> str:
    value = row["resonance_peak_over_plain_inductance"]
    return T("unbounded", "无界") if isinstance(value, str) else f"{v(value):.1f}"


def fig_filter_damping(r: float = 2.0) -> Figure:
    d, row = filt(r), damping_row(r)
    s = size("small")
    fig = Figure(s * 3.4 + 150.0 + s * 3.4,
                 T("A resistor at the capacitor tames the resonance and gives back part of the attenuation",
                   "电容支路里的电阻压住谐振，但要让出一部分衰减"),
                 T("Grid current per volt of bridge voltage, in A/V, against frequency, for one damping resistor in series with each capacitor",
                   "每伏逆变桥电压产生的电网电流（单位 A/V）随频率的变化，对应每只电容串联的某个阻尼电阻"),
                 T("The curve of the LCL filter over the dashed line of the single inductor. Without a resistor the curve has a sharp peak at "
                   "the resonance and falls steeply above it. As the resistor grows, the peak flattens, and the curve above the resonance "
                   "falls less steeply, so that it lies higher at the switching frequency, marked by a dotted vertical line.",
                   "LCL 滤波器的曲线，叠在表示单只电感的虚线上。没有电阻时，曲线在谐振处有一个尖峰，其上陡降。电阻加大，尖峰变平，谐振以上的下降也变缓，"
                   "于是在竖直点线标出的开关频率处，曲线的位置更高。"), fixed=True)
    response_plot(fig, s * 3.4, 150, d, damped=True)
    head = (T(f"{r:.1f} {OHM}: resonance peak unbounded", f"{r:.1f} {OHM}：谐振峰无界") if r == 0.0 else
            T(f"{r:.1f} {OHM}: resonance peak {peak_text(row)}-fold", f"{r:.1f} {OHM}：谐振峰 {peak_text(row)} 倍"))
    fig.text(6.0, s * 1.0, head + T(f", loss {v(row['loss']):.1f} W", f"，损耗 {v(row['loss']):.1f} W"), "s")
    fig.text(6.0, s * 2.4, T(f"grid-current distortion {100 * v(row['grid_current_distortion']):.2f} %", f"电网电流畸变率 {100 * v(row['grid_current_distortion']):.2f} %"), "s secf")
    fig.cursor = s * 0.8
    fig.legend([("dash", "sec", T("inductor", "电感")), ("line", "s1", T("LCL filter", "LCL 滤波器")), ("dash", "s2", T("switching frequency", "开关频率"))])
    return fig


def filter_damping_step(r: float) -> dict:
    row = damping_row(r)
    loss, distortion = v(row["loss"]), 100 * v(row["grid_current_distortion"])
    return {
        "number": r,
        "value": both(lambda: f"{r:.1f} {OHM}"),
        "alt": both(lambda: (T(f"No damping resistor: the resonance peak is unbounded, nothing is lost", "没有阻尼电阻：谐振峰无界，没有损耗") if r == 0.0 else
                             T(f"Damping resistor of {r:.1f} ohms: the resonance peak is {peak_text(row)} times the value of the plain inductance, the resistors lose {loss:.1f} W",
                               f"阻尼电阻 {r:.1f} 欧：谐振峰是纯电感曲线的 {peak_text(row)} 倍，电阻损耗 {loss:.1f} W"))
                    + T(f" and the grid current is distorted by {distortion:.2f} per cent.", f"，电网电流畸变率 {distortion:.2f} %。")),
        "readouts": [
            {"label": both(lambda: T("Resonance peak", "谐振峰")), "value": both(lambda: peak_text(row))},
            {"label": both(lambda: T("Loss", "损耗")), "value": both(lambda: f"{loss:.1f} W")},
            {"label": both(lambda: T("Current distortion", "电流畸变率")), "value": both(lambda: f"{distortion:.2f} %")},
        ],
    }


def fig_filter_compare() -> Figure:
    d = filt()
    c = d["comparison"]
    parts = ((T(f"L, {1e3 * v(c['inductance_inductor']):.1f} mH", f"L，{1e3 * v(c['inductance_inductor']):.1f} mH"), 100 * v(c["distortion_inductor"]), "s2f"),
             (T(f"L, {1e3 * v(c['inductance_lcl']):.1f} mH", f"L，{1e3 * v(c['inductance_lcl']):.1f} mH"), 100 * v(c["distortion_plain_inductor_of_the_same_total"]), "s4f"),
             (T(f"LCL, {1e3 * v(c['inductance_lcl']):.1f} mH", f"LCL，{1e3 * v(c['inductance_lcl']):.1f} mH"), 100 * v(c["distortion_lcl"]), "s1f"))
    fig = Figure(196, T("With less inductance the LCL filter leaves far less ripple in the grid current",
                        "LCL 滤波器用更少的电感，却让电网电流里的纹波少得多"),
                 T("Ripple of the grid current as a share of the fundamental, in per cent", "电网电流纹波占基波的比例，单位 %"),
                 T(f"Three bars. The inductor of the earlier lessons leaves {parts[0][1]:.1f} per cent. A plain inductor with the total "
                   f"inductance of the LCL filter would leave {parts[1][1]:.1f} per cent. The LCL filter leaves {parts[2][1]:.2f} per cent.",
                   f"三根柱。前面各课的电感留下 {parts[0][1]:.1f} %。与 LCL 滤波器总电感相同的单只电感会留下 {parts[1][1]:.1f} %。LCL 滤波器留下 {parts[2][1]:.2f} %。"))
    plot = Plot(fig, 40, 14, 380, 140, (0.0, 3.0), (0.0, 6.6))
    plot.grid([2.0, 4.0, 6.0], ["2", "4", unit("6", "%")])
    plot.xaxis()
    for k, (name, value, cls) in enumerate(parts):
        plot.bar(k + 0.5, value, 56.0, cls)
        fig.text(plot.px(k + 0.5), plot.py(value) - 5, f"{value:.2f} %" if k == 2 else f"{value:.1f} %", "s num", "middle")
        fig.text(plot.px(k + 0.5), plot.y + plot.h + size("small") * 1.25, name, "s secf", "middle")
    fig.cursor = size("small") * 1.9
    return fig


# ------------------------------------------------------------------------------------------------ multilevel inverters

@functools.lru_cache(maxsize=None)
def multilevel() -> dict:
    return multilevel_lab.analyse()


def fig_multilevel_leg() -> Figure:
    d = multilevel()
    return kit.placeholder(
        "three-level-leg",
        T("A three-level leg can connect its output to the top, the middle or the bottom of the DC link",
          "三电平桥臂可以把输出接到直流母线的顶端、中点或底端"),
        T(f"Neutral-point-clamped leg on {2 * v(d['operating_point']['half_link_voltage']):.0f} V: four switches that each block "
          f"{v(d['three_level']['blocking_voltage']):.0f} V, and two clamping diodes",
          f"{2 * v(d['operating_point']['half_link_voltage']):.0f} V 上的中点钳位桥臂：四只开关各阻断 {v(d['three_level']['blocking_voltage']):.0f} V，另有两只钳位二极管"),
        T("A circuit. The DC link consists of two equal capacitors in series, with a midpoint between them. One leg holds four "
          "switches in series from the top of the link to the bottom, and its output is the point between the second and the third. "
          "Two diodes connect the midpoint of the link to the point between the first and second switch and to the point between "
          "the third and fourth.",
          "一个电路。直流母线由两只相同的电容串联而成，中间有一个中点。一个桥臂由四只开关从母线顶端串联到底端，输出取自第二只和第三只之间。"
          "两只二极管把母线中点分别接到第一、第二只开关之间和第三、第四只开关之间。"),
        [T("split DC link with a midpoint", "带中点的分裂直流母线"), T("four switches in series, output in the middle", "四只开关串联，输出在中间"),
         T("two clamping diodes to the midpoint", "两只接到中点的钳位二极管")])


@functools.lru_cache(maxsize=None)
def coarse(levels: int) -> tuple:
    """Switching instants with few carrier periods, for a picture in which single pulses can be seen."""
    op = core.OperatingPoint()
    return multilevel_lab.edges(levels, op.modulation_index, 21), multilevel_lab.edges(levels, op.modulation_index, 21, core.PHASE_LAGS[1])


def line_steps(levels: int) -> list[tuple[float, float]]:
    a, b = coarse(levels)
    events = sorted([(t, 0, level) for t, level in a] + [(t, 1, level) for t, level in b])
    state, rows = [a[0][1], b[0][1]], []
    for t, leg, level in events:
        state[leg] = level
        rows.append((360.0 * t, 400.0 * (state[0] - state[1])))
    return rows + [(360.0, rows[-1][1])]


def fig_multilevel_waveform() -> Figure:
    d = multilevel()
    fig = Figure(262, T("With a third level the line voltage has five steps instead of three, each half as high",
                        "多了一个电平，线电压从三级台阶变成五级，每级只有一半高"),
                 T("Line voltage of the two-level and of the three-level bridge over one period; drawn with 21 carrier periods so that single pulses can be seen",
                   "一个周期内两电平和三电平逆变桥的线电压；为看清单个脉冲，按每周期 21 个载波周期绘制"),
                 T(f"Two panels over one period. Above, the line voltage of the two-level bridge: pulses between zero and plus or minus "
                   f"{2 * v(d['operating_point']['half_link_voltage']):.0f} V. Below, that of the three-level bridge: pulses between neighbouring "
                   f"levels {v(d['three_level']['voltage_step']):.0f} V apart, five levels in all, so that the staircase follows the sine more closely.",
                   f"一个周期内的两幅图。上图是两电平逆变桥的线电压：在零与正负 {2 * v(d['operating_point']['half_link_voltage']):.0f} V 之间的脉冲。"
                   f"下图是三电平逆变桥的线电压：在相邻电平之间的脉冲，电平间隔 {v(d['three_level']['voltage_step']):.0f} V，共五个电平，阶梯更贴近正弦。"))
    for index, (levels, cls) in enumerate(((2, "s1"), (3, "s3"))):
        plot = Plot(fig, 40, 10 + index * 108, 380, 92, (0.0, 360.0), (-920.0, 920.0))
        plot.grid([-800.0, -400.0, 0.0, 400.0, 800.0], [f"{MINUS}800", "", "0", "", unit("800", "V")], zero=False)
        plot.steps(line_steps(levels), cls)
        if index:
            plot.xticks([0, 90, 180, 270, 360], ["0", "90", "180", "270", "360\u00b0"])
    fig.cursor = size("small") * 0.6
    fig.legend([("line", "s1", T("two-level", "两电平")), ("line", "s3", T("three-level", "三电平"))])
    return fig


def fig_multilevel_spectra() -> Figure:
    d = multilevel()
    f = v(d["inputs"]["f_out"]) if "f_out" in d["inputs"] else 50.0
    fig = Figure(236, T("Same link, same switching frequency: the harmonics of the three-level leg are far smaller",
                        "同样的母线、同样的开关频率：三电平桥臂的谐波小得多"),
                 T("Harmonics of the phase voltage above one per cent of half the link voltage, peak values, against frequency",
                   "相电压中超过半母线电压百分之一的谐波，峰值，随频率的分布"),
                 T(f"Two line spectra up to 32 kHz with groups of lines near 10, 20 and 30 kHz. Above, the two-level bridge, whose largest line is "
                   f"{v(d['two_level']['largest_harmonic_peak']):.0f} V. Below, the three-level bridge on the same scale: its largest line is "
                   f"{v(d['three_level']['largest_harmonic_peak']):.0f} V.",
                   f"到 32 kHz 为止的两幅线谱，谱线成组地位于 10、20 和 30 kHz 附近。上图是两电平逆变桥，最大的谱线为 {v(d['two_level']['largest_harmonic_peak']):.0f} V。"
                   f"下图是同一刻度下的三电平逆变桥：最大的谱线为 {v(d['three_level']['largest_harmonic_peak']):.0f} V。"))
    for index, (key, cls) in enumerate((("two_level", "s1 thick"), ("three_level", "s3 thick"))):
        plot = Plot(fig, 40, 10 + index * 98, 380, 82, (0.0, 32.0), (0.0, 135.0))
        plot.grid([40.0, 80.0, 120.0], ["40", "80", unit("120", "V")])
        plot.xaxis()
        stems(plot, [(r["order"] * f / 1e3, v(r["peak"])) for r in d["spectra"][key]], cls)
        if index:
            plot.xticks([0, 10, 20, 30], ["0", "10", "20", "30 kHz"])
    fig.cursor = size("small") * 0.6
    fig.legend([("line", "s1", T(f"two-level: largest {v(d['two_level']['largest_harmonic_peak']):.0f} V", f"两电平：最大 {v(d['two_level']['largest_harmonic_peak']):.0f} V")),
                ("line", "s3", T(f"three-level: largest {v(d['three_level']['largest_harmonic_peak']):.0f} V", f"三电平：最大 {v(d['three_level']['largest_harmonic_peak']):.0f} V"))])
    return fig


def multilevel_row(m: float) -> dict:
    return next(r for r in multilevel()["against_modulation"] if abs(v(r["modulation_index"]) - m) < 1e-9)


MULTI_STEPS = tuple(v(r["modulation_index"]) for r in multilevel()["against_modulation"])
MULTI_DEFAULT = v(multilevel()["operating_point"]["modulation_index"])


def fig_multilevel_modulation(m: float = MULTI_DEFAULT) -> Figure:
    d, row = multilevel(), multilevel_row(m)
    rows = d["against_modulation"]
    s = size("small")
    wthd = lambda r, key: 100 * v(r[key]["weighted_distortion"])
    fig = Figure(s * 3.4 + 150.0 + s * 3.4,
                 T("The gain depends on the modulation index: at a low output voltage the third level is hardly used",
                   "好处的大小取决于调制比：输出电压低时，第三个电平几乎用不上"),
                 T("Weighted distortion of the line voltage against the modulation index, in per cent; it measures the ripple current in an inductor",
                   "线电压的加权畸变率随调制比的变化，单位 %；它衡量电感中的纹波电流"),
                 T("Two curves against the modulation index. The two-level bridge falls slowly from left to right. The three-level bridge "
                   "starts above it at a small modulation index, crosses below it and is less than half as high at a large modulation "
                   "index. A marker on each curve shows the modulation index that is selected.",
                   "随调制比变化的两条曲线。两电平逆变桥从左到右缓慢下降。三电平逆变桥在调制比很小时高于它，随后降到它下面，调制比大时不到它的一半。"
                   "两条曲线上各有一个标记点表示所选的调制比。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 150, (0.1, 1.05), (0.0, 0.46))
    plot.grid([0.1, 0.2, 0.3, 0.4], ["0.1", "0.2", "0.3", unit("0.4", "%")])
    plot.xaxis()
    for key, cls in (("two_level", "s1"), ("three_level", "s3")):
        plot.curve([(v(r["modulation_index"]), wthd(r, key)) for r in rows], cls + " thick")
        plot.marker(m, wthd(row, key), cls + "f")
    plot.xticks([0.2, 0.4, 0.6, 0.8, 1.0], ["0.2", "0.4", "0.6", "0.8", "1"])
    fig.text(6.0, s * 1.0, T(f"{m:.2f}: two-level {wthd(row, 'two_level'):.3f} %, three-level {wthd(row, 'three_level'):.3f} %",
                             f"调制比 {m:.2f}：两电平 {wthd(row, 'two_level'):.3f} %，三电平 {wthd(row, 'three_level'):.3f} %"), "s")
    fig.text(6.0, s * 2.4, T(f"levels of the three-level line voltage: {row['three_level']['line_voltage_levels']}",
                             f"三电平线电压的电平数：{row['three_level']['line_voltage_levels']}"), "s secf")
    fig.cursor = s * 0.8
    fig.legend([("line", "s1", T("two-level", "两电平")), ("line", "s3", T("three-level", "三电平"))])
    return fig


def multilevel_modulation_step(m: float) -> dict:
    row = multilevel_row(m)
    a, b, n = 100 * v(row["two_level"]["weighted_distortion"]), 100 * v(row["three_level"]["weighted_distortion"]), row["three_level"]["line_voltage_levels"]
    return {
        "number": round(m, 4),
        "value": both(lambda: f"{m:.2f}"),
        "alt": both(lambda: T(f"Modulation index {m:.2f}: the weighted distortion of the line voltage is {a:.3f} per cent with two levels and "
                              f"{b:.3f} per cent with three, whose line voltage uses {n} levels.",
                              f"调制比 {m:.2f}：线电压的加权畸变率，两电平为 {a:.3f} %，三电平为 {b:.3f} %；三电平的线电压用到 {n} 个电平。")),
        "readouts": [
            {"label": both(lambda: T("Distortion, two-level", "畸变率，两电平")), "value": both(lambda: f"{a:.3f} %")},
            {"label": both(lambda: T("Distortion, three-level", "畸变率，三电平")), "value": both(lambda: f"{b:.3f} %")},
            {"label": both(lambda: T("Line-voltage levels", "线电压电平数")), "value": both(lambda: f"{n}")},
        ],
    }


def fig_multilevel_midpoint() -> Figure:
    d = multilevel()
    mid = d["midpoint"]
    rows = mid["curve"]
    fig = Figure(196, T("The midpoint carries a current at three times the output frequency, and the two half voltages swing with it",
                        "中点流过三倍输出频率的电流，两个半母线电压随之摆动"),
                 T(f"Current into the midpoint of the link, averaged over each carrier period, over one output period; {1e6 * v(d['inputs']['link_capacitance']):.0f} {MU}F in each half",
                   f"一个输出周期内流入母线中点的电流（按每个载波周期取平均）；每半边电容 {1e6 * v(d['inputs']['link_capacitance']):.0f} {MU}F"),
                 T(f"A curve that swings three times around zero within one output period, with peaks of {v(mid['current_peak']):.1f} A. Its average is zero.",
                   f"一条在一个输出周期内围绕零摆动三次的曲线，峰值 {v(mid['current_peak']):.1f} A。它的平均值为零。"))
    plot = Plot(fig, 40, 12, 380, 130, (0.0, 360.0), (-14.0, 14.0))
    plot.grid([-10.0, 0.0, 10.0], [f"{MINUS}10", "0", unit("10", "A")], zero=False)
    plot.curve([(v(r["angle"]), v(r["current"])) for r in rows], "s2 thick")
    plot.xticks([0, 90, 180, 270, 360], ["0", "90", "180", "270", "360\u00b0"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T(f"midpoint current, {v(mid['current_rms']):.1f} A RMS at {v(mid['frequency']):.0f} Hz", f"中点电流，有效值 {v(mid['current_rms']):.1f} A，{v(mid['frequency']):.0f} Hz"))])
    fig.note(T(f"ripple of each half voltage: {v(mid['half_voltage_ripple']):.1f} V of {v(d['operating_point']['half_link_voltage']):.0f} V",
               f"每个半母线电压的纹波：{v(d['operating_point']['half_link_voltage']):.0f} V 中的 {v(mid['half_voltage_ripple']):.1f} V"))
    return fig


FIGURES = {
    "r2-circuits": fig_rectifier_circuits, "r2-single": fig_rectifier_single, "r2-harmonics": fig_rectifier_harmonics,
    "r2-three": fig_rectifier_three, "r2-factor": fig_rectifier_factor,
    "p2-circuit": fig_pfc_circuit, "p2-line": fig_pfc_line, "p2-ripple": fig_pfc_ripple, "p2-power": fig_pfc_power, "p2-limits": fig_pfc_limits,
    "v2-bridges": fig_single_bridges, "v2-waveforms": fig_single_waveforms, "v2-spectra": fig_single_spectra,
    "v2-ripple": fig_single_ripple, "v2-compare": fig_single_compare,
    "f2-filters": fig_filter_circuits, "f2-harmonics": fig_filter_harmonics, "f2-response": fig_filter_response,
    "f2-damping": fig_filter_damping, "f2-compare": fig_filter_compare,
    "n2-leg": fig_multilevel_leg, "n2-waveform": fig_multilevel_waveform, "n2-spectra": fig_multilevel_spectra,
    "n2-modulation": fig_multilevel_modulation, "n2-midpoint": fig_multilevel_midpoint,
}

INTERACTIVE = {
    "r2-single": {"parameter": {"id": "capacitance", "kind": "range", "label": lambda: T("Capacitor", "电容")},
                  "steps": rectifier_lab.CAPACITORS, "default": 1000e-6, "frame": fig_rectifier_single, "describe": rectifier_single_step},
    "p2-ripple": {"parameter": {"id": "power", "kind": "range", "label": lambda: T("Load", "负载")},
                  "steps": pfc_lab.POWERS, "default": 1000.0, "frame": fig_pfc_ripple, "describe": pfc_ripple_step},
    "v2-ripple": {"parameter": {"id": "modulation", "kind": "range", "label": lambda: T("Modulation index", "调制比")},
                  "steps": SINGLE_STEPS, "default": SINGLE_DEFAULT, "frame": fig_single_ripple, "describe": single_ripple_step},
    "f2-damping": {"parameter": {"id": "damping", "kind": "range", "label": lambda: T("Damping resistor", "阻尼电阻")},
                   "steps": filter_lab.DAMPING, "default": 2.0, "frame": fig_filter_damping, "describe": filter_damping_step},
    "n2-modulation": {"parameter": {"id": "modulation", "kind": "range", "label": lambda: T("Modulation index", "调制比")},
                      "steps": MULTI_STEPS, "default": MULTI_DEFAULT, "frame": fig_multilevel_modulation, "describe": multilevel_modulation_step},
}


def build() -> dict[str, str]:
    return kit.build(OUT, FIGURES, INTERACTIVE)


if __name__ == "__main__":
    kit.main(__doc__, OUT, "scripts/build_acdc_figures.py", build())
