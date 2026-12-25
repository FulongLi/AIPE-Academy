"""Figures of the lesson power-factor-correction-boost-rectifier, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import pfc_boost as pfc_lab  # noqa: E402
from figure_tools import Schematic, sym, narrow, Figure, Plot, size, T, both, v, unit, MINUS, MU

OUT = "assets/power-electronics/rectifiers-and-inverters"
PREFIX = "p2-"


@functools.lru_cache(maxsize=None)
def pfc(power: float = 1000.0) -> dict:
    return pfc_lab.analyse(power=power, simulate_circuit=False)


def fig_pfc_circuit() -> Figure:
    d = pfc()
    fig = Figure(400 if narrow() else 200,
        T("A boost converter behind the bridge draws the current it is told to draw", "整流桥后面的 Boost 变换器按给定的波形取电流"),
        T(f"{v(d['inputs']['voltage']):.0f} V line, {v(d['inputs']['v_out']):.0f} V output, {v(d['inputs']['power']) / 1e3:.0f} kW; "
          f"{1e6 * v(d['inputs']['inductance']):.0f} {MU}H, {1e6 * v(d['inputs']['capacitance']):.0f} {MU}F, {v(d['inputs']['switching_frequency']) / 1e3:.0f} kHz",
          f"电网 {v(d['inputs']['voltage']):.0f} V，输出 {v(d['inputs']['v_out']):.0f} V，{v(d['inputs']['power']) / 1e3:.0f} kW；"
          f"{1e6 * v(d['inputs']['inductance']):.0f} {MU}H，{1e6 * v(d['inputs']['capacitance']):.0f} {MU}F，{v(d['inputs']['switching_frequency']) / 1e3:.0f} kHz"),
        T("A circuit. The line feeds a bridge of four diodes through a small filter capacitor. Behind the bridge there is no large "
          "capacitor: an inductor leads to a switch to the return line and, through a diode, to the output capacitor and the load. "
          "The control is not drawn: a fast loop makes the inductor current follow the rectified line voltage, and a "
          "slow loop sets the size of that current so that the output voltage stays at its value.",
          "一个电路。电网经一只小滤波电容接到四只二极管组成的整流桥。整流桥后面没有大电容：一只电感接到连向回线的开关，并经二极管接到输出电容和负载。"
          "控制部分没有画出：快环使电感电流跟随整流后的电网电压，慢环调节这个电流的大小，使输出电压保持在给定值。"))
    sch = Schematic(fig, y=22.0)
    source = sch.part("source_ac", (2, 6), label=f"{v(d['inputs']['voltage']):.0f} V", side="left")
    filt = sch.part("capacitor", (6, 6), label=sym("C", "f"))
    _, _, mid1 = sch.leg(12, 1, upper="diode")
    _, _, mid2 = sch.leg(16, 1, upper="diode")
    def q(x, y):  # the boost stage: beside the bridge, or below it in the narrow edition
        return (x - 15, y + 14) if narrow() else (x, y)
    coil = sch.part("inductor", q(21, 1), "left", label=sym("L"))
    switch = sch.part("mosfet", q(26, 6), label=sym("Q"))
    diode = sch.part("diode", q(30, 1), "right", label=sym("D"))
    cap = sch.part("capacitor", q(34, 6), label=sym("C"))
    load = sch.part("resistor", q(38, 6), label=f"{v(d['inputs']['v_out']):.0f} V")
    sch.wire(source.pin("p"), (2, 3), (9, 3), (9, 5.5), (12, 5.5))
    sch.wire(source.pin("n"), (2, 9), (10, 9), (10, 6.5), (16, 6.5))
    sch.wire((6, 3), filt.pin("a"))
    sch.wire(filt.pin("b"), (6, 9))
    if narrow():  # two rows, joined by the two terminals a and b
        sch.wire((12, 1), sch.terminal((19, 1), sym("a")))
        sch.wire((12, 11), sch.terminal((19, 11), sym("b")))
        sch.wire(sch.terminal(q(17, 1), sym("a"), side="left"), coil.pin("a"))
        sch.wire(sch.terminal(q(17, 11), sym("b"), side="left"), q(38, 11), load.pin("b"))
    else:
        sch.wire((12, 1), coil.pin("a"))
        sch.wire((12, 11), (38, 11), load.pin("b"))
    sch.wire(coil.pin("b"), q(26, 1), diode.pin("a"))
    sch.wire(q(26, 1), switch.pin("d"))
    sch.wire(diode.pin("k"), q(38, 1), load.pin("a"))
    sch.wire(q(34, 1), cap.pin("a"))
    sch.wire(switch.pin("s"), q(26, 11))
    sch.wire(cap.pin("b"), q(34, 11))
    sch.draw()
    return fig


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


FIGURES = {
    "p2-circuit": fig_pfc_circuit,
    "p2-line": fig_pfc_line,
    "p2-ripple": fig_pfc_ripple,
    "p2-power": fig_pfc_power,
    "p2-limits": fig_pfc_limits,
}

INTERACTIVE = {
    "p2-ripple": {"parameter": {"id": "power", "kind": "range", "label": lambda: T("Load", "负载")},
                  "steps": pfc_lab.POWERS, "default": 1000.0, "frame": fig_pfc_ripple, "describe": pfc_ripple_step},
}
