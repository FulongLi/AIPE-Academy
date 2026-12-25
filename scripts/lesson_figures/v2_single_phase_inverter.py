"""Figures of the lesson single-phase-inverter-and-pwm, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import single_phase_inverter as single_lab  # noqa: E402
from figure_tools import Schematic, sym, narrow, Figure, Plot, size, T, both, v, num, unit, MINUS
from _acdc import stems

OUT = "assets/power-electronics/rectifiers-and-inverters"
PREFIX = "v2-"


@functools.lru_cache(maxsize=None)
def single() -> dict:
    return single_lab.analyse()


def fig_single_bridges() -> Figure:
    d = single()
    fig = Figure(430 if narrow() else 210,
        T("One leg gives two output levels, two legs give three", "一个桥臂给出两个输出电平，两个桥臂给出三个"),
        T(f"Half bridge on {v(d['half_bridge']['dc_link']):.0f} V and full bridge on {v(d['bipolar']['dc_link']):.0f} V, both for {v(d['inputs']['v_out']):.0f} V at the output",
          f"{v(d['half_bridge']['dc_link']):.0f} V 上的半桥和 {v(d['bipolar']['dc_link']):.0f} V 上的全桥，输出都是 {v(d['inputs']['v_out']):.0f} V"),
        T("Two circuits. First, a half bridge: a DC link split into two equal capacitors, one leg of two switches across it, and the "
          "load between the midpoint of the leg and the midpoint of the link. Second, a full bridge: two legs across one DC link, and "
          "the load between their midpoints. In both an inductor is in series with the load.",
          "两个电路。第一个是半桥：直流母线由两只相同的电容分成两半，一个由两只开关组成的桥臂跨接在母线上，负载接在桥臂中点和母线中点之间。"
          "第二个是全桥：两个桥臂跨接在同一条直流母线上，负载接在两个桥臂的中点之间。两个电路里负载都串联一只电感。"))
    dx, dy = (0, 16) if narrow() else (26, 0)
    sch = Schematic(fig, y=22.0)
    # half bridge: split link, one leg, load back to the midpoint of the link
    upper = sch.part("capacitor", (2, 3.5), side="left")
    lower = sch.part("capacitor", (2, 8.5), label=f"{v(d['half_bridge']['dc_link']):.0f} V", side="left")
    sch.wire(upper.pin("b"), lower.pin("a"))
    sch.wire(upper.pin("a"), (2, 1), (9, 1))
    sch.wire(lower.pin("b"), (2, 11), (9, 11))
    _, _, mid = sch.leg(9, 1)
    coil = sch.part("inductor", (14, 6), "left", label=sym("L"))
    load = sch.part("resistor", (19, 6), "left")
    sch.wire((9, 6), coil.pin("a"))
    sch.wire(coil.pin("b"), load.pin("a"))
    sch.wire(load.pin("b"), (22, 6), (22, 13), (-0.5, 13), (-0.5, 6), (2, 6))
    # full bridge: one link, two legs, load between the midpoints
    def p(x, y):
        return (x + dx, y + dy)
    link = sch.part("capacitor", p(2, 6), label=f"{v(d['bipolar']['dc_link']):.0f} V", side="left")
    sch.wire(link.pin("a"), p(2, 1), p(23, 1))
    sch.wire(link.pin("b"), p(2, 11), p(23, 11))
    sch.leg(8 + dx, 1 + dy)
    sch.leg(23 + dx, 1 + dy)
    coil2 = sch.part("inductor", p(12.5, 6), "left", label=sym("L"))
    load2 = sch.part("resistor", p(17.5, 6), "left")
    sch.wire(p(8, 6), coil2.pin("a"))
    sch.wire(coil2.pin("b"), load2.pin("a"))
    sch.wire(load2.pin("b"), p(23, 6))
    sch.draw()
    return fig


def fig_single_waveforms() -> Figure:
    d = single()
    rows = d["waveforms"]
    x = lambda r: v(r["carrier_periods"])
    fig = Figure(262, T("Bipolar PWM switches between plus and minus; unipolar PWM adds zero and pulses twice as often",
                        "双极性在正负之间切换；单极性多一个零电平，脉冲频率加倍"),
                 T("Reference, carrier and the output voltage of the full bridge over four carrier periods near the crest of the reference",
                   "调制波峰值附近四个载波周期内的调制波、载波和全桥输出电压"),
                 T("Three panels over four carrier periods. Above, a triangular carrier, the reference, which is nearly constant here, and "
                   "its inverse. In the middle, the output with bipolar PWM: it jumps between plus and minus the link voltage once per "
                   "carrier period. Below, the output with unipolar PWM: pulses between zero and plus the link voltage, two per carrier period.",
                   "四个载波周期内的三幅图。上图是三角载波、在这段时间里近似不变的调制波，以及它的反相。中图是双极性 PWM 的输出：每个载波周期在正、负母线电压之间来回跳一次。"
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
    fig.legend([("line", "sec", T("carrier", "载波")), ("line", "s1", T("reference of the first leg; bipolar output", "第一个桥臂的调制波；双极性输出")),
                ("line", "s2", T("inverted reference of the second leg", "第二个桥臂的反相调制波")), ("line", "s3", T("unipolar output", "单极性输出"))])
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


FIGURES = {
    "v2-bridges": fig_single_bridges,
    "v2-waveforms": fig_single_waveforms,
    "v2-spectra": fig_single_spectra,
    "v2-ripple": fig_single_ripple,
    "v2-compare": fig_single_compare,
}

INTERACTIVE = {
    "v2-ripple": {"parameter": {"id": "modulation", "kind": "range", "label": lambda: T("Modulation index", "调制比")},
                  "steps": SINGLE_STEPS, "default": SINGLE_DEFAULT, "frame": fig_single_ripple, "describe": single_ripple_step},
}
