"""Figures of the lesson output-filters-l-lc-lcl, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools
import math

import inverter_output_filter as filter_lab  # noqa: E402
import inverter_core as core  # noqa: E402
from figure_tools import Schematic, sym, narrow, Figure, Plot, size, T, both, v, num, unit, MU, OMEGA
from _acdc import log_grid, stems

OUT = "assets/power-electronics/rectifiers-and-inverters"
PREFIX = "f2-"


@functools.lru_cache(maxsize=None)
def filt(damping: float = 2.0) -> dict:
    return filter_lab.analyse(damping=damping)


def fig_filter_circuits() -> Figure:
    d = filt()
    fig = Figure(420 if narrow() else 190,
        T("Three filters between the bridge and what it feeds: L, LC and LCL", "逆变桥与负载或电网之间的三种滤波器：L、LC 和 LCL"),
        T(f"One phase of each: {1e3 * v(d['inductor']['inductance']):.1f} mH; {1e3 * v(d['lc']['inductance']):.1f} mH with {1e6 * v(d['lc']['capacitance']):.0f} {MU}F; "
          f"{1e3 * v(d['inputs']['l_converter']):.1f} mH, {1e6 * v(d['inputs']['capacitance']):.0f} {MU}F and {1e3 * v(d['inputs']['l_grid']):.1f} mH",
          f"各画一相：{1e3 * v(d['inductor']['inductance']):.1f} mH；{1e3 * v(d['lc']['inductance']):.1f} mH 配 {1e6 * v(d['lc']['capacitance']):.0f} {MU}F；"
          f"{1e3 * v(d['inputs']['l_converter']):.1f} mH、{1e6 * v(d['inputs']['capacitance']):.0f} {MU}F 和 {1e3 * v(d['inputs']['l_grid']):.1f} mH"),
        T("Three circuits, one phase each, with the bridge at the left as a source of pulsed voltage. First, an inductor in series "
          "to the grid. Second, an inductor in series and a capacitor across the load. Third, an inductor, then a capacitor across "
          "the line with a small resistor in series with it, then a second inductor to the grid.",
          "三个电路，各画一相，左边的逆变桥用脉冲电压源表示。第一个：一只电感串联接到电网。第二个：串联一只电感，再在负载两端并联一只电容。"
          "第三个：一只电感，然后是跨接在线上的电容（串联一只小电阻），再经第二只电感接到电网。"))
    wide = not narrow()
    sch = Schematic(fig, y=22.0)

    def stage(dx, dy, kind):
        def p(x, y):
            return (x + dx, y + dy)
        bottom = 11 if kind == "LCL" else 8
        source = sch.part("source_step", p(2, 5), label=T("bridge", "逆变桥") if kind == "L" else None, side="left")
        first = sch.part("inductor", p(6, 2), "left", label=sym("L", "1") if kind == "LCL" else sym("L"))
        sch.wire(source.pin("p"), p(2, 2), first.pin("a"))
        if kind == "L":
            sch.wire(first.pin("b"), sch.terminal(p(10, 2), T("grid", "电网")))
            sch.wire(source.pin("n"), p(2, bottom), sch.terminal(p(10, bottom)))
        elif kind == "LC":
            cap = sch.part("capacitor", p(10, 5), label=sym("C"))
            load = sch.part("resistor", p(14, 5), label=T("load", "负载"))
            sch.wire(first.pin("b"), p(14, 2), load.pin("a"))
            sch.wire(p(10, 2), cap.pin("a"))
            sch.wire(source.pin("n"), p(2, bottom), p(14, bottom), load.pin("b"))
            sch.wire(cap.pin("b"), p(10, bottom))
        else:
            cap = sch.part("capacitor", p(10, 4), label=sym("C"))
            damp = sch.part("resistor", p(10, 9), label=sym("R", "d"), accent=True)
            second = sch.part("inductor", p(14, 2), "left", label=sym("L", "2"))
            sch.wire(first.pin("b"), second.pin("a"))
            sch.wire(cap.pin("b"), damp.pin("a"))
            sch.wire(second.pin("b"), sch.terminal(p(18, 2), T("grid", "电网")))
            sch.wire(source.pin("n"), p(2, bottom), sch.terminal(p(18, bottom)))

    stage(0, 0, "L")
    stage(*((14, 0) if wide else (0, 11)), "LC")
    stage(*((32, 0) if wide else (0, 22)), "LCL")
    sch.draw()
    return fig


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
                 T("A resistor at the capacitor tames the resonance and costs part of the attenuation",
                   "电容支路里的电阻压住谐振，但要让出一部分衰减"),
                 T("Grid current per volt of bridge voltage, in A/V, against frequency, for one damping resistor in series with each capacitor",
                   "每伏逆变桥电压产生的电网电流（单位 A/V）随频率的变化，对应每只电容串联的某个阻尼电阻"),
                 T("The curve of the LCL filter over the dashed line of the single inductor. Without a resistor the curve has a sharp peak at "
                   "the resonance and falls steeply above it. As the resistor grows, the peak flattens, and the curve above the resonance "
                   "falls less steeply, so that it lies higher at the switching frequency, marked by a dotted vertical line.",
                   "LCL 滤波器的曲线，叠在表示单只电感的虚线上。没有电阻时，曲线在谐振处有一个尖峰，其上陡降。电阻加大，尖峰变平，谐振以上的下降也变缓，"
                   "于是在竖直点线标出的开关频率处，曲线的位置更高。"), fixed=True)
    response_plot(fig, s * 3.4, 150, d, damped=True)
    head = (T(f"{r:.1f} {OMEGA}: resonance peak unbounded", f"{r:.1f} {OMEGA}：谐振峰无界") if r == 0.0 else
            T(f"{r:.1f} {OMEGA}: resonance peak {peak_text(row)}-fold", f"{r:.1f} {OMEGA}：谐振峰 {peak_text(row)} 倍"))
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
        "value": both(lambda: f"{r:.1f} {OMEGA}"),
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


FIGURES = {
    "f2-filters": fig_filter_circuits,
    "f2-harmonics": fig_filter_harmonics,
    "f2-response": fig_filter_response,
    "f2-damping": fig_filter_damping,
    "f2-compare": fig_filter_compare,
}

INTERACTIVE = {
    "f2-damping": {"parameter": {"id": "damping", "kind": "range", "label": lambda: T("Damping resistor", "阻尼电阻")},
                   "steps": filter_lab.DAMPING, "default": 2.0, "frame": fig_filter_damping, "describe": filter_damping_step},
}
