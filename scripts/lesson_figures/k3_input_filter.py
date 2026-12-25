"""Figures of the lesson "Input filter design and its interaction with the control loop", drawn from
labs/power-electronics/control_input_filter.py.

Original drawings in the shared AIPE figure style; the circuit of the damped filter is drawn with the
schematic kit. The key picture can be stepped through on the website: the damping resistance.
"""
from __future__ import annotations

import cmath
import functools
import math

import control_core as cc
import control_input_filter as lab
from figure_tools import DEGREE, MINUS, OMEGA, Figure, Plot, Schematic, T, both, log_ticks, narrow, num, size, sym, unit, units, v

OUT = "assets/power-electronics/modelling-and-control"
PREFIX = "k3-"
LOW, HIGH = lab.LOW, lab.HIGH   # Hz, the frequency axis of every plot against frequency here
XR = (math.log10(LOW), math.log10(HIGH))
DECADES = [2.0, 3.0, 4.0]
DECADE_LABELS = ["100 Hz", "1 kHz", "10 kHz"]
FINE = (4e3, 6.5e3)             # Hz, the band in which the bare filter's resonance needs many points


@functools.lru_cache(maxsize=None)
def result() -> dict:
    return lab.analyse()


def deg(value: float, digits: int = 1) -> str:
    return num(value, digits) + DEGREE


def ohm(value: float) -> str:
    """An impedance as the lesson prints it: two decimals below 10 Ohm, one from there on."""
    return f"{num(value, 2 if abs(value) < 10.0 else 1)} {OMEGA}"


def khz(value: float) -> str:
    return f"{num(value / 1e3, 2)} kHz"


def decibel(value: float) -> str:
    """A change of the loop gain with its sign: raised (+) or lowered (−)."""
    return num(value, 1, "dB", sign=True)


def resistance_name(value: float) -> str:
    return f"{value:g} {OMEGA}"


def verdict_name(verdict: str) -> str:
    return T(verdict, "稳定" if verdict == "stable" else "不稳定")


def angle(value) -> float:
    """Angle of an impedance in degrees, counted between minus 270 and 90, so that a negative resistance stands at minus 180."""
    out = value if isinstance(value, float) else math.degrees(cmath.phase(value))
    return out - 360.0 if out > 90.0 else out


def lx(frequency: float) -> float:
    return math.log10(frequency)


def clipped(points, low: float, high: float):
    return [(x, min(max(y, low), high)) for x, y in points]


def thinned(plot: Plot, points):
    """Drop points that would fall on the pixel of the one before: a dense sweep stays a small file."""
    out, last = [], None
    for x, y in points:
        place = (plot.px(x), plot.py(y))
        if last is None or abs(place[0] - last[0]) > 0.5 or abs(place[1] - last[1]) > 0.5:
            out.append((x, y))
            last = place
    if out[-1] != points[-1]:
        out.append(points[-1])
    return out


def magnitude_curve(function, fine: bool = False):
    """(log10 f, log10 |Z|) of an impedance between the ends of the frequency axis."""
    grid = set(cc.log_frequencies(LOW, HIGH, 50))
    if fine:
        grid |= set(cc.log_frequencies(FINE[0], FINE[1], 3000))
    return [(lx(f), math.log10(abs(function(2j * math.pi * f)))) for f in sorted(grid)]


def damping_row(resistance: float) -> dict:
    return next(row for row in result()["against_damping"] if abs(v(row["damping_resistance"]) - resistance) < 1e-9)


def damping_texts(resistance: float) -> tuple[str, str, str]:
    row = damping_row(resistance)
    return ohm(v(row["peak"])), decibel(v(row["largest_change_of_loop_gain"])), row["verdict"]


def fig_impedances(resistance: float = lab.DAMPING_RESISTANCE) -> Figure:
    data = result()
    row = damping_row(resistance)
    peak, change, verdict = damping_texts(resistance)
    z_n = abs(v(data["converter"]["output_held"]))
    bare = lab.Filter(v(data["inputs"]["filter_inductance"]), v(data["inputs"]["filter_capacitance"]), v(data["inputs"]["filter_esr"]))
    damped = bare.with_damping(v(data["inputs"]["damping_capacitance"]), resistance)
    s = size("small")
    fig = Figure(180.0 + s * 6.9, T("A filter impedance far below both input impedances of the converter leaves the loop alone: damping takes the peak away",
                                    "滤波器阻抗远低于变换器的两个输入阻抗，环路就不受影响：阻尼把尖峰削掉"),
                 T(f"Magnitudes in {OMEGA}, logarithmic: output impedance of the input filter, and the converter's input impedance in two cases",
                   f"幅值（{OMEGA}，对数坐标）：输入滤波器的输出阻抗，以及两种情形下变换器的输入阻抗"),
                 T("One plot against frequency from 100 Hz to 50 kHz on logarithmic axes. The output impedance of the filter without damping "
                   "rises with frequency to a very sharp peak at its corner frequency, far above the two impedances of the converter, and "
                   "falls again. With the damping branch the same filter has a low, broad hump instead. The converter's input impedance "
                   "with the output held perfectly is a horizontal line; its input impedance at constant duty cycle dips at the "
                   "converter's own resonance and rises above it.",
                   "双对数坐标下随频率（100 Hz 到 50 kHz）变化的一幅图。无阻尼时滤波器的输出阻抗随频率上升，在转折频率处出现一个很尖的峰，"
                   "远高于变换器的两个阻抗，然后下降。加上阻尼支路后，同一滤波器只剩一个又低又宽的鼓包。输出被理想稳住时变换器的输入阻抗是一条水平线；"
                   "占空比恒定时的输入阻抗在变换器自身的谐振频率处下凹，其后上升。"), fixed=True)
    fig.text(6.0, s * 1.0, T(f"damping resistance {resistance_name(resistance)}", f"阻尼电阻 {resistance_name(resistance)}"), "s")
    fig.text(6.0, s * 2.4, T(f"peak of the filter impedance: {peak}", f"滤波器阻抗的峰值：{peak}"), "s")
    fig.text(6.0, s * 3.8, T(f"loop gain changes by up to {change}: " if narrow() else f"largest change of the loop gain {change}: ", f"环路增益的最大变化 {change}：") + verdict_name(verdict), "s")
    plot = Plot(fig, 40, s * 4.8, 380, 180, XR, (-1.6, 2.6))
    plot.grid([-1.0, 0.0, 1.0, 2.0], ["0.1", "1", "10", unit("100", OMEGA)], zero=False)
    log_ticks(plot, DECADES, DECADE_LABELS)
    plot.curve(thinned(plot, magnitude_curve(plant_impedance)), "s3 thick")
    fig.line(plot.x, plot.py(math.log10(z_n)), plot.x + plot.w, plot.py(math.log10(z_n)), "s4 thick")
    plot.curve(thinned(plot, clipped(magnitude_curve(bare.output_impedance, fine=True), -1.6, 2.6)), "s2 dash")
    fig.disc(plot.px(lx(v(row["peak_frequency"]))), plot.py(math.log10(v(row["peak"]))), units(9), "accent")
    plot.curve(thinned(plot, clipped(magnitude_curve(damped.output_impedance, fine=True), -1.6, 2.6)), "s1 thick")
    plot.marker(lx(v(row["peak_frequency"])), math.log10(v(row["peak"])), "s1f")
    plot.label(lx(LOW), math.log10(z_n), ohm(z_n), "start", units(4), -units(5))
    plot.xaxis()
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("filter with damping", "有阻尼的滤波器")), ("dash", "s2", T("filter without damping", "无阻尼的滤波器")),
                ("line", "s3", T("converter, constant duty cycle", "变换器，占空比恒定")), ("line", "s4", T("converter, output held", "变换器，输出稳住"))])
    return fig


def plant_impedance(s: complex) -> complex:
    return lab.PLANT.input_impedance(s)


def damping_step(resistance: float) -> dict:
    row = damping_row(resistance)
    peak, change, verdict = damping_texts(resistance)
    where = khz(v(row["peak_frequency"]))
    return {
        "number": resistance,
        "value": both(lambda: resistance_name(resistance)),
        "alt": both(lambda: T(f"With a damping resistance of {resistance:g} ohms the output impedance of the filter peaks at {peak.replace(OMEGA, 'ohms')} near {where}. "
                              f"The largest change of the loop gain is {change} and the closed loop is {verdict}.",
                              f"阻尼电阻为 {resistance_name(resistance)} 时，滤波器输出阻抗的峰值为 {peak}，位于 {where} 附近。"
                              f"环路增益的最大变化为 {change}，闭环{verdict_name(verdict)}。")),
        "readouts": [
            {"label": both(lambda: T("Peak of the filter impedance", "滤波器阻抗的峰值")), "value": both(lambda: peak)},
            {"label": both(lambda: T("Largest change of the loop gain", "环路增益的最大变化")), "value": both(lambda: change)},
            {"label": both(lambda: T("Closed loop", "闭环")), "value": both(lambda: verdict_name(verdict))},
        ],
    }


def fig_constant_power() -> Figure:
    port = result()["input_port"]
    v_in, i_in, power, r_neg = v(port["v_in"]), v(port["input_current"]), v(port["power"]), v(port["negative_resistance"])
    s = size("small")
    fig = Figure(170.0 + s * 5.4, T(f"Constant power: when the input voltage rises the input current falls, as if the input were {ohm(r_neg)}",
                                    f"恒功率：输入电压升高时输入电流下降，输入端口就像一个 {ohm(r_neg)} 的电阻"),
                 T(f"Input current in A against input voltage in V for a constant {num(power, 0)} W, with the tangent at the operating point",
                   f"恒定 {num(power, 0)} W 时输入电流（A）随输入电压（V）的变化，以及工作点处的切线"),
                 T("One plot of input current against input voltage. The curve of constant power falls from left to right and bends: "
                   "a hyperbola. A dot marks the operating point, and a straight line through it is the tangent, which also falls to the "
                   "right. A dashed line through the same point rises to the right: what a resistor of the same size would do.",
                   "输入电流随输入电压变化的一幅图。恒功率曲线自左向右下降并弯曲，是一条双曲线。圆点标出工作点，过该点的直线是切线，同样向右下降。"
                   "过同一点的虚线向右上升：同样大小的普通电阻会是这样。"))
    fig.text(6.0, s * 1.0, T(f"operating point {num(v_in, 0)} V, {num(i_in, 2)} A", f"工作点 {num(v_in, 0)} V、{num(i_in, 2)} A"), "s")
    fig.text(6.0, s * 2.4, T(f"tangent: one ampere less per {ohm(abs(r_neg)).replace(' ' + OMEGA, '')} V more, a resistance of {ohm(r_neg)}",
                             f"切线：电压每升高 {ohm(abs(r_neg)).replace(' ' + OMEGA, '')} V 电流减少一安培，相当于 {ohm(r_neg)} 的电阻") if not narrow() else
             T(f"tangent: a resistance of {ohm(r_neg)}", f"切线：相当于 {ohm(r_neg)} 的电阻"), "s")
    plot = Plot(fig, 40, s * 3.4, 380, 150, (16.0, 32.0), (0.8, 1.9))
    plot.grid([1.0, 1.25, 1.5, 1.75], ["1.0", "1.25", "1.5", unit("1.75", "A")], zero=False)
    plot.xticks([16.0, 20.0, 24.0, 28.0, 32.0], ["16", "20", "24", "28", "32 V"])
    fig.line(plot.px(v_in), plot.y, plot.px(v_in), plot.y + plot.h, "grid thin")
    span = 7.0
    plot.curve([(v_in - span, i_in - span / abs(r_neg)), (v_in + span, i_in + span / abs(r_neg))], "sec dash")
    plot.curve([(16.0 + 0.25 * k, power / (16.0 + 0.25 * k)) for k in range(65)], "s1 thick")
    plot.curve([(v_in - span, i_in - span / r_neg), (v_in + span, i_in + span / r_neg)], "s2 thick")
    fig.disc(plot.px(v_in), plot.py(i_in), units(9), "accent")
    plot.marker(v_in, i_in, "s1f")
    plot.xaxis()
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T(f"constant power, {num(power, 0)} W", f"恒功率 {num(power, 0)} W")), ("line", "s2", T("tangent at the operating point", "工作点处的切线")),
                ("dash", "sec", T(f"a resistor of {ohm(abs(r_neg))}", f"{ohm(abs(r_neg))} 的电阻"))])
    return fig


def fig_input_impedance() -> Figure:
    data = result()
    z_n = abs(v(data["converter"]["output_held"]))
    crossover = v(data["inputs"]["crossover"])
    low = next(row for row in data["input_impedance_check"]["at"] if v(row["frequency"]) == lab.INJECT[0])
    s = size("small")
    fig = Figure(214.0 + s * 4.2, T(f"Below the crossover the loop makes the input a negative resistance of {ohm(z_n)}; above it the loop lets go",
                                    f"穿越频率以下，环路使输入端成为 {ohm(z_n)} 的负电阻；高于穿越频率，环路逐渐放手"),
                 T(f"Input impedance of the converter against frequency: magnitude in {OMEGA} (logarithmic) above, angle in degrees below",
                   f"变换器输入阻抗随频率的变化：上为幅值（{OMEGA}，对数坐标），下为相角（度）"),
                 T("Two plots against frequency from 100 Hz to 50 kHz. Above, three magnitudes: the input impedance with the loop closed "
                   "lies on the horizontal line of the impedance with the output held perfectly up to a few kilohertz and rises above it "
                   "towards the impedance at constant duty cycle, which dips at the converter's resonance. Below, the angle of the "
                   "closed-loop impedance: minus 180 degrees at low frequency, turning towards zero above the crossover. Dots show "
                   "what a time simulation of the switched circuit gives; they leave the curve at the highest frequency.",
                   "两幅随频率（100 Hz 到 50 kHz）变化的图。上图是三个幅值：闭环输入阻抗在几千赫以下落在“输出被理想稳住”时阻抗的水平线上，"
                   "之后升高，趋向占空比恒定时的阻抗；后者在变换器谐振频率处下凹。下图是闭环阻抗的相角：低频时为 −180°，高于穿越频率后转向零。"
                   "圆点是开关电路时域仿真的结果，在最高的频率处偏离曲线。"))
    grid = cc.log_frequencies(LOW, HIGH, 50)
    closed = [1.0 / lab.closed_loop_input_admittance(2j * math.pi * f) for f in grid]
    top = Plot(fig, 40, s * 1.2, 380, 100, XR, (0.0, 2.4))
    top.grid([0.0, 1.0, 2.0], ["", "10", unit("100", OMEGA)], zero=False)
    log_ticks(top, DECADES, ["", "", ""])
    fig.line(top.px(lx(crossover)), top.y, top.px(lx(crossover)), top.y + top.h, "sec dash")
    top.curve(magnitude_curve(plant_impedance), "s3 thick")
    fig.line(top.x, top.py(math.log10(z_n)), top.x + top.w, top.py(math.log10(z_n)), "s4 thick")
    top.curve([(lx(f), math.log10(abs(z))) for f, z in zip(grid, closed)], "s1 thick")
    bottom = Plot(fig, 40, top.y + top.h + s * 1.0, 380, 90, XR, (-200.0, 20.0))
    bottom.grid([0.0, -90.0, -180.0], ["0", f"{MINUS}90{DEGREE}", f"{MINUS}180"], zero=False)
    log_ticks(bottom, DECADES, DECADE_LABELS)
    fig.line(bottom.px(lx(crossover)), bottom.y, bottom.px(lx(crossover)), bottom.y + bottom.h, "sec dash")
    bottom.curve([(lx(f), angle(z)) for f, z in zip(grid, closed)], "s1 thick")
    for row in data["input_impedance_check"]["at"]:
        f = v(row["frequency"])
        top.marker(lx(f), math.log10(v(row["switched"]["magnitude"])), "inkf")
        bottom.marker(lx(f), angle(v(row["switched"]["phase"])), "inkf")
    top.label(lx(lab.INJECT[0]), math.log10(v(low["switched"]["magnitude"])), ohm(v(low["switched"]["magnitude"])), "middle", 0.0, -units(9))
    bottom.xaxis()
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("loop closed", "环路闭合")), ("line", "s3", T("constant duty cycle", "占空比恒定")), ("line", "s4", T("output held", "输出稳住")),
                ("dot", "inkf", T("switched circuit in time", "开关电路时域仿真")), ("dash", "sec", T("crossover", "穿越频率"))])
    return fig


def case(name: str) -> dict:
    return next(row for row in result()["loop_gain"]["cases"] if row["case"] == name)


def fig_loop_gain() -> Figure:
    data = result()
    crossover = v(data["inputs"]["crossover"])
    margins = [deg(v(case(name)["phase_margin"])) for name in ("no filter", "filter with damping")]
    bare = lab.Filter(v(data["inputs"]["filter_inductance"]), v(data["inputs"]["filter_capacitance"]), v(data["inputs"]["filter_esr"]))
    damped = bare.with_damping(v(data["inputs"]["damping_capacitance"]), v(data["inputs"]["damping_resistance"]))
    s = size("small")
    fig = Figure(232.0 + s * 6.2, T("Without damping the filter turns the phase of the loop gain by a whole turn; with damping the loop gain is almost what it was",
                                    "无阻尼时滤波器使环路增益的相位多转了整整一圈；有阻尼时环路增益几乎不变"),
                 T("Loop gain without filter, with the bare filter and with the damped filter: magnitude in dB above, phase in degrees below",
                   "无滤波器、无阻尼滤波器和有阻尼滤波器三种情形的环路增益：上为幅值（dB），下为相位（度）"),
                 T("Two plots against frequency from 100 Hz to 50 kHz with three curves each. Above, the magnitude of the loop gain falls "
                   "through one near 10 kHz in all three cases; with the bare filter it has a sharp notch and peak near 5 kHz. Below, "
                   "the phase: without filter and with the damped filter the curves lie almost on each other and stay well above minus "
                   "180 degrees; with the bare filter the phase drops by 360 degrees near 5 kHz and stays there.",
                   "两幅随频率（100 Hz 到 50 kHz）变化的图，各有三条曲线。上图是环路增益的幅值，三种情形都在 10 kHz 附近降到 1；"
                   "无阻尼滤波器时在 5 kHz 附近有一个尖锐的凹陷和尖峰。下图是相位：无滤波器和有阻尼滤波器的曲线几乎重合，始终远高于 −180°；"
                   "无阻尼滤波器时相位在 5 kHz 附近下跌 360° 并停在那里。"))
    fig.text(6.0, s * 1.0, T((f"margin: no filter {margins[0]}, damped {margins[1]}" if narrow() else f"phase margin without filter {margins[0]}, with damping {margins[1]}"), f"相位裕度：无滤波器 {margins[0]}，有阻尼 {margins[1]}"), "s")
    root = khz(v(data["loop_gain"]["unstable_root"]["frequency"]))
    fig.text(6.0, s * 2.4, T(f"without damping: unstable (root at {root})", f"无阻尼：不稳定（根在 {root}）"), "s")
    curves = [(lab.bode(lambda x: lab.loop_gain(x, source), LOW, HIGH, 40, FINE if source is bare else None), cls)
              for source, cls in ((bare, "s2 thick"), (None, "s1 thick"), (damped, "s3 dash"))]
    top = Plot(fig, 40, s * 3.4, 380, 90, XR, (-40.0, 60.0))
    top.grid([-40.0, 0.0, 40.0], ["", "0", unit("40", "dB")])
    log_ticks(top, DECADES, ["", "", ""])
    fig.line(top.px(lx(crossover)), top.y, top.px(lx(crossover)), top.y + top.h, "sec dash")
    for rows, cls in curves:
        top.curve(thinned(top, clipped([(lx(r["frequency"]), r["magnitude_db"]) for r in rows], -40.0, 60.0)), cls)
    low = Plot(fig, 40, top.y + top.h + s * 1.0, 380, 130, XR, (-540.0, 0.0))
    low.grid([0.0, -180.0, -360.0, -540.0], ["0", f"{MINUS}180", f"{MINUS}360{DEGREE}", ""], zero=False)
    log_ticks(low, DECADES, DECADE_LABELS)
    fig.line(low.px(lx(crossover)), low.y, low.px(lx(crossover)), low.y + low.h, "sec dash")
    fig.line(low.x, low.py(-180.0), low.x + low.w, low.py(-180.0), "sec dash")
    for rows, cls in curves:
        low.curve(thinned(low, [(lx(r["frequency"]), r["phase_deg"]) for r in rows]), cls)
    low.marker(lx(v(case("no filter")["crossover"])), v(case("no filter")["phase_margin"]) - 180.0, "s1f")
    low.xaxis()
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("no filter", "无滤波器")), ("line", "s2", T("filter without damping", "无阻尼的滤波器")),
                ("dash", "s3", T("filter with damping", "有阻尼的滤波器")), ("dash", "sec", T(f"crossover, {MINUS}180{DEGREE}", f"穿越频率、{MINUS}180{DEGREE}"))])
    return fig


def fig_damped_filter() -> Figure:
    fig = Figure(230.0, T("A resistor in series with a large capacitor, across the filter capacitor, damps the filter and carries no direct current",
                          "在滤波电容两端并联一条“电阻串联大电容”的支路，既给滤波器加阻尼，又不流过直流"),
                 T("The input filter with its damping branch, between the source and the converter", "电源与变换器之间带阻尼支路的输入滤波器"),
                 T("A circuit. At the left a voltage source. From it the filter inductor leads along the top line to the input of the "
                   "converter, which is drawn as a block at the right. Between the inductor and the block two branches go down to the "
                   "return line: the filter capacitor in series with its small resistance, and, highlighted, the damping resistor in "
                   "series with the damping capacitor. A grey arrow at the block points back into the filter: the output impedance of the filter.",
                   "一个电路。左边是电压源。滤波电感从它沿上方的导线通向变换器的输入端，变换器画成右边的一个方框。电感与方框之间有两条支路接到回线："
                   "滤波电容与其很小的串联电阻串联；以及用强调色标出的阻尼电阻与阻尼电容串联。方框旁的箭头指回滤波器：它表示滤波器的输出阻抗。"))
    sch = Schematic(fig, y=30)
    top, bottom = 1, 11
    src = sch.part("source_dc", (2, 6), label=T("source", "电源"))
    ind = sch.part("inductor", (8, top), "left", label=sym("L", "f"))
    r_f = sch.part("resistor", (14, 3), label=sym("r", "f"))
    c_f = sch.part("capacitor", (14, 9), label=sym("C", "f"))
    r_d = sch.part("resistor", (20, 3), label=sym("R", "d"), accent=True)
    c_d = sch.part("capacitor", (20, 9), label=sym("C", "d"), accent=True)
    sch.box(27, 0, 8, 12, [T("converter", "变换器")] + ([] if narrow() else [T("and its loop", "及其控制环")]))
    sch.wire(src.pin("p"), (2, top), ind.pin("a"))
    sch.wire(ind.pin("b"), (14, top), (20, top), (27, top))
    sch.wire(r_f.pin("b"), c_f.pin("a"))
    sch.wire(r_d.pin("b"), c_d.pin("a"))
    sch.wire(src.pin("n"), (2, bottom), (14, bottom), (20, bottom), (27, bottom))
    sch.arrow((26.5, 6.5), (23.5, 6.5), sym("Z", "o"), cls="sec", side="below")
    sch.draw()
    return fig


def fig_load_step() -> Figure:
    data = result()
    step = data["load_step"]
    dip = num(1e3 * v(step['with_damping']['averaged']['dip']), 1, "mV")
    double = f"{num(1e3 * v(step['growth']['time_to_double']), 2)} ms"
    where = khz(v(step["growth"]["root_frequency"]))
    bare = lab.Filter(v(data["inputs"]["filter_inductance"]), v(data["inputs"]["filter_capacitance"]), v(data["inputs"]["filter_esr"]))
    damped = bare.with_damping(v(data["inputs"]["damping_capacitance"]), v(data["inputs"]["damping_resistance"]))
    s = size("small")
    fig = Figure(160.0 + s * 5.3, T("In time: without damping an oscillation at the filter's corner grows; with damping the step is answered cleanly",
                                    "时域结果：无阻尼时滤波器转折频率附近的振荡不断增大；有阻尼时阶跃响应干净利落"),
                 T("Averaged circuit: deviation of the output voltage from 12 V in mV after the load current steps from 2.5 A to 3 A; means over each switching period",
                   "平均电路：负载电流由 2.5 A 阶跃到 3 A 后输出电压相对 12 V 的偏差（mV）；每个开关周期的平均值"),
                 T("One plot against time for three milliseconds after a load step, with two curves. Both dip at once by about 60 mV and "
                   "return. With the damped filter the curve then lies on zero. With the bare filter an oscillation of about 5 kHz "
                   "remains and grows, doubling about every millisecond, to a swing of some 170 mV in the third millisecond.",
                   "负载阶跃后三毫秒内随时间变化的一幅图，有两条曲线。两者都立刻跌落约 60 mV 后回升。有阻尼滤波器时曲线随后落在零线上。"
                   "无阻尼滤波器时留下约 5 kHz 的振荡并不断增大，大约每毫秒翻一倍，到第三毫秒时摆幅约 170 mV。"))
    fig.text(6.0, s * 1.0, T(f"with damping: dip {dip}, then quiet", f"有阻尼：跌落 {dip}，随后平静"), "s")
    fig.text(6.0, s * 2.4, T(f"{'bare' if narrow() else 'without damping'}: root at {where}, doubling every {double}", f"无阻尼：根在 {where}，每 {double} 翻一倍"), "s")
    plot = Plot(fig, 40, s * 3.4, 380, 160, (-0.1, 3.0), (-120.0, 120.0))
    plot.grid([-100.0, -50.0, 0.0, 50.0, 100.0], [f"{MINUS}100", f"{MINUS}50", "0", "50", unit("100", "mV")])
    plot.xticks([0.0, 1.0, 2.0, 3.0], ["0", "1", "2", "3 ms"])
    for source, cls in ((bare, "s2 thick"), (damped, "s1 thick")):
        response = lab.step_response(source, False)
        points = [(-0.1, 0.0), (0.0, 0.0)] + [(1e3 * t, 1e3 * (value - 12.0)) for t, value in zip(response["time"], response["v_out"])]
        plot.curve(thinned(plot, points), cls)
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("filter with damping", "有阻尼的滤波器")), ("line", "s2", T("filter without damping", "无阻尼的滤波器"))])
    return fig


FIGURES = {
    "k3-impedances": fig_impedances,
    "k3-constant-power": fig_constant_power,
    "k3-input-impedance": fig_input_impedance,
    "k3-loop-gain": fig_loop_gain,
    "k3-damped-filter": fig_damped_filter,
    "k3-load-step": fig_load_step,
}

INTERACTIVE = {
    "k3-impedances": {
        "parameter": {"id": "damping-resistance", "kind": "range", "label": lambda: T("Damping resistance", "阻尼电阻")},
        "steps": lab.DAMPING_STEPS, "default": lab.DAMPING_RESISTANCE, "frame": fig_impedances, "describe": damping_step,
    },
}
