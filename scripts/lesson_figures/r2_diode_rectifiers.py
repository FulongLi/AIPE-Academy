"""Figures of the lesson diode-rectifiers-single-and-three-phase, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import rectifier_diode as rectifier_lab  # noqa: E402
from figure_tools import Schematic, sym, narrow, Figure, Plot, size, T, both, v, num, unit, MINUS, MU

OUT = "assets/power-electronics/rectifiers-and-inverters"
PREFIX = "r2-"


@functools.lru_cache(maxsize=None)
def rectifier(capacitance: float = 1000e-6) -> dict:
    return rectifier_lab.analyse(capacitance=capacitance)


def fig_rectifier_circuits() -> Figure:
    d = rectifier()
    fig = Figure(430 if narrow() else 200,
        T("Four diodes turn a single-phase voltage into a DC voltage, six diodes a three-phase voltage",
          "四只二极管把单相电压变成直流电压，六只二极管把三相电压变成直流电压"),
        T(f"Single phase: {v(d['inputs']['voltage']):.0f} V, capacitor and a load of {v(d['inputs']['power']) / 1e3:.0f} kW. Three phases: "
          f"{v(d['inputs']['line_voltage']):.0f} V, inductor and a load of {v(d['inputs']['power_three']) / 1e3:.0f} kW",
          f"单相：{v(d['inputs']['voltage']):.0f} V，电容和 {v(d['inputs']['power']) / 1e3:.0f} kW 的负载。三相："
          f"{v(d['inputs']['line_voltage']):.0f} V，电感和 {v(d['inputs']['power_three']) / 1e3:.0f} kW 的负载"),
        T("Two circuits. First, a single-phase source feeds a bridge of four diodes; across the output of the bridge lie a capacitor "
          "and the load. Second, a three-phase source feeds a bridge of six diodes, two for each line; an inductor in series with "
          "the output leads to the load.",
          "两个电路。第一个，单相电源接到四只二极管组成的整流桥，整流桥输出端并联电容和负载。第二个，三相电源接到六只二极管组成的整流桥，"
          "每条相线两只；输出端串联一只电感后接负载。"))
    dx, dy = (0, 15) if narrow() else (25, 0)
    sch = Schematic(fig, y=22.0)
    # single phase: source, two legs of diodes, capacitor, load
    source = sch.part("source_ac", (2, 6), label=f"{v(d['inputs']['voltage']):.0f} V", side="left")
    _, _, mid1 = sch.leg(8, 1, upper="diode")
    _, _, mid2 = sch.leg(12, 1, upper="diode")
    cap = sch.part("capacitor", (16, 6), label=sym("C"))
    load = sch.part("resistor", (20, 6), label=f"{v(d['inputs']['power']) / 1e3:.0f} kW")
    sch.wire(source.pin("p"), (2, 3), (5, 3), (5, 5.5), (8, 5.5))
    sch.wire(source.pin("n"), (2, 9), (6, 9), (6, 6.5), (12, 6.5))
    sch.wire((8, 1), (20, 1), load.pin("a"))
    sch.wire((8, 11), (20, 11), load.pin("b"))
    sch.wire((16, 1), cap.pin("a"))
    sch.wire(cap.pin("b"), (16, 11))
    # three phases: three sources in star, three legs, inductor, load
    def p(x, y):
        return (x + dx, y + dy)
    sources = [sch.part("source_ac", p(3, y), "right", label=f"{v(d['inputs']['line_voltage']):.0f} V" if y == 2 else None, side="above")
               for y in (2, 6, 10)]
    ends = [sorted(s.pins.values()) for s in sources]
    sch.wire(ends[0][0], ends[2][0])
    for x in (10, 14, 18):
        sch.leg(x + dx, 1 + dy, upper="diode")
    sch.wire(ends[0][1], p(7, 2), p(7, 5.5), p(10, 5.5))
    sch.wire(ends[1][1], p(14, 6))
    sch.wire(ends[2][1], p(7, 10), p(7, 6.5), p(18, 6.5))
    coil = sch.part("inductor", p(22, 1), "left", label=sym("L"))
    load3 = sch.part("resistor", p(26, 6), label=f"{v(d['inputs']['power_three']) / 1e3:.0f} kW")
    sch.wire(p(10, 1), coil.pin("a"))
    sch.wire(coil.pin("b"), p(26, 1), load3.pin("a"))
    sch.wire(p(10, 11), p(26, 11), load3.pin("b"))
    sch.draw()
    return fig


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


FIGURES = {
    "r2-circuits": fig_rectifier_circuits,
    "r2-single": fig_rectifier_single,
    "r2-harmonics": fig_rectifier_harmonics,
    "r2-three": fig_rectifier_three,
    "r2-factor": fig_rectifier_factor,
}

INTERACTIVE = {
    "r2-single": {"parameter": {"id": "capacitance", "kind": "range", "label": lambda: T("Capacitor", "电容")},
                  "steps": rectifier_lab.CAPACITORS, "default": 1000e-6, "frame": fig_rectifier_single, "describe": rectifier_single_step},
}
