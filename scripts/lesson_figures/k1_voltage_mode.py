"""Figures of the lesson "Voltage-mode control and compensator design", drawn from labs/power-electronics/control_voltage_mode.py.

Original drawings in the shared AIPE figure style; the block diagram of the loop is drawn with the block-diagram kit. Two figures can be stepped through on the website: the loop gain for the three
kinds of compensator, and the load step for six crossover frequencies.
"""
from __future__ import annotations

import functools
import math

import control_core as cc
import control_voltage_mode as lab
from figure_tools import DEGREE, MINUS, MU, OMEGA, BlockDiagram, Figure, Plot, T, both, log_ticks, narrow, num, size, sym, unit, units, v

OUT = "assets/power-electronics/modelling-and-control"
PREFIX = "k1-"
LOW, HIGH = 100.0, cc.FREQUENCY / 2.0   # Hz, the frequency axis of every Bode plot here
XR = (math.log10(LOW), math.log10(HIGH))
DECADES = [2.0, 3.0, 4.0]
DECADE_LABELS = ["100 Hz", "1 kHz", "10 kHz"]


@functools.lru_cache(maxsize=None)
def result() -> dict:
    return lab.analyse()


def deg(value: float, digits: int = 1) -> str:
    return num(value, digits) + DEGREE


def kind_name(kind: str) -> str:
    return {"integrator": T("integrator", "积分器"), "type 2": T("type 2", "2 型"), "type 3": T("type 3", "3 型")}[kind]


def verdict_name(verdict: str) -> str:
    return T(verdict, "稳定" if verdict == "stable" else "不稳定")


def lx(frequency: float) -> float:
    return math.log10(frequency)


def clipped(points, low: float, high: float):
    return [(x, min(max(y, low), high)) for x, y in points]


def fig_loop() -> Figure:
    fig = Figure(150.0, T("The voltage loop: the error drives the compensator, the modulator and the converter, and the output is fed back",
                          "电压环：误差依次驱动补偿器、调制器和变换器，输出再反馈回来"),
                 T("Block diagram of the closed loop; the load current enters as a disturbance through the output impedance",
                   "闭合环路的框图；负载电流作为扰动经输出阻抗进入"),
                 T("A block diagram. On one line from left to right: the reference voltage enters a summing junction, the error goes "
                   "through the compensator, the modulator with gain one over the ramp, and the converter, and a second summing junction "
                   "subtracts the load current times the output impedance, which enters from above. The output voltage returns below the "
                   "line through the sensing gain to the first junction, with a minus sign.",
                   "一幅框图。从左到右排成一行：参考电压进入求和点，误差依次经过补偿器、增益为锯齿波峰值倒数的调制器和变换器；"
                   "第二个求和点减去从上方进入的负载电流与输出阻抗之积。输出电压从这一行的下方经检测增益返回第一个求和点，符号为负。"))
    bd = BlockDiagram(fig, y=62)
    bd.signal(sym("v", "ref"))
    error = bd.sum(below=MINUS)
    bd.signal(sym("e"))
    bd.block(sym("G", "c", "(s)"), T("compensator", "补偿器"))
    bd.signal(sym("v", "c"))
    bd.block("1/" + sym("V", "ramp"), T("modulator", "调制器"))
    bd.signal(sym("d"))
    bd.block(sym("G", "vd", "(s)"), T("converter", "变换器"), accent=True)
    load = bd.sum(above=MINUS)
    bd.inject(load, sym("Z", "out") + "\u00b7" + sym("i", "load"))
    bd.signal(sym("v", "out"))
    bd.feedback(to=error, via=[(sym("H"), T("sensing", "检测"))])
    bd.draw()
    return fig


def fig_modulator() -> Figure:
    data = result()["modulator"]
    ramp, control = v(data["ramp"]), v(data["control_voltage"])
    duty = control / ramp
    s = size("small")
    fig = Figure(200.0 + s * 8, T("The modulator turns the control voltage into a duty cycle: its gain is one over the ramp",
                                  "调制器把控制电压变成占空比：它的增益是锯齿波峰值的倒数"),
                 T(f"Sawtooth and control voltage in V, and the state of the upper switch, over three periods of 10 {MU}s",
                   f"三个 10 {MU}s 周期内的锯齿波与控制电压（V），以及上管的状态"),
                 T("Two plots over three switching periods. Above, a sawtooth that rises from zero to its peak in every period, and a "
                   "horizontal line, the control voltage, at half the peak. Below, the state of the upper switch: on from the start of "
                   "each period until the sawtooth passes the control voltage, off for the rest.",
                   "三个开关周期内的两幅图。上图是每个周期从零升到峰值的锯齿波，以及位于峰值一半处的水平线，即控制电压。"
                   "下图是上管的状态：从每个周期开始导通，到锯齿波超过控制电压时关断。"))
    top = Plot(fig, 40, s * 1.9, 380, 90, (0.0, 30.0), (0.0, ramp * 1.15))
    top.grid([0.0, control, ramp], ["0", num(control, 0), f"{num(ramp, 0)} V"])
    saw = []
    for k in range(3):
        top.area([(10 * k, control), (10 * (k + duty), control)], "t2")
        saw += [(10 * k, 0.0), (10 * (k + 1), ramp), (10 * (k + 1), 0.0)]
    top.curve(saw, "s1 thick")
    fig.line(top.x, top.py(control), top.x + top.w, top.py(control), "s2 thick")
    fig.text(6.0, s * 1.0, T((f"control {num(control, 0)} V, ramp {num(ramp, 0)} V: duty cycle {num(duty, 1)}" if narrow() else
                              f"control voltage {num(control, 0)} V on a ramp of {num(ramp, 0)} V: duty cycle {num(duty, 1)}"),
                             f"控制电压 {num(control, 0)} V，锯齿波峰值 {num(ramp, 0)} V：占空比 {num(duty, 1)}"), "s")
    second = top.y + top.h + s * 2.0
    low = Plot(fig, 40, second + s * 0.6, 380, 34, (0.0, 30.0), (-0.15, 1.3))
    steps = []
    for k in range(3):
        low.area([(10 * k, 1.0), (10 * (k + duty), 1.0)], "t2")
        steps += [(10 * k, 1.0), (10 * (k + duty), 0.0)]
    low.steps(steps + [(30.0, 0.0)], "s3 thick")
    low.xaxis()
    low.xticks([0, 10, 20, 30], ["0", "10", "20", f"30 {MU}s"])
    fig.text(6.0, second, T("upper switch: on below the control voltage", "上管：锯齿波低于控制电压时导通"), "s")
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("sawtooth", "锯齿波")), ("line", "s2", T("control voltage", "控制电压")), ("line", "s3", T("upper switch on", "上管导通"))])
    return fig


def fig_plant_phase() -> Figure:
    data = result()
    crossover = v(data["inputs"]["crossover"])
    phase = v(data["plant"]["at_crossover"]["phase"])
    needed = v(data["requirement"]["boost_needed"])
    boost2, boost3 = (v(data["requirement"]["boost_available"][kind]) for kind in ("type 2", "type 3"))
    s = size("small")
    fig = Figure(230.0 + s * 10, T(f"At the wanted crossover the converter is at {deg(phase)}: the compensator must add {deg(needed)}, and only a type 3 can",
                                   f"在期望的穿越频率处变换器相位为 {deg(phase)}：补偿器须提升 {deg(needed)}，只有 3 型做得到"),
                 T("Above: phase of the control-to-output response in degrees. Below: phase a type 2 and a type 3 add to an integrator, in degrees",
                   "上：控制到输出响应的相位（度）。下：2 型和 3 型在积分器之上所提升的相位（度）"),
                 T("Two plots against frequency from 100 Hz to 50 kHz. Above, the phase of the converter: near zero at low frequency, falling "
                   "steeply through the resonance towards minus 180 degrees and turning up again as the zero of the capacitor branch "
                   "approaches; a dot marks its value at the wanted crossover. Below, the phase boost of a type 2, which stays below 90 "
                   "degrees, and of a type 3, which rises well above it, with a dashed line at the boost that is needed.",
                   "两幅随频率（100 Hz 到 50 kHz）变化的图。上图是变换器的相位：低频时接近零，经过谐振频率时急剧下降并趋向 −180°，"
                   "在电容支路零点附近又回升；圆点标出期望的穿越频率处的值。下图是 2 型（始终低于 90°）和 3 型（远高于 90°）的相位提升，虚线是所需的提升量。"))
    rows = lab.bode(lab.PLANT.control_to_output, LOW, HIGH, 40)
    top = Plot(fig, 40, s * 1.2, 380, 86, XR, (-200.0, 20.0))
    top.grid([0.0, -90.0, -180.0], ["0", f"{MINUS}90", f"{MINUS}180" if narrow() else f"{MINUS}180{DEGREE}"], zero=False)
    log_ticks(top, DECADES, ["", "", ""])
    fig.line(top.px(lx(crossover)), top.y, top.px(lx(crossover)), top.y + top.h, "sec dash")
    top.curve([(lx(r["frequency"]), r["phase_deg"]) for r in rows], "s1 thick")
    top.marker(lx(crossover), phase, "s1f")
    top.label(lx(crossover), phase, deg(phase), "end", -units(8), -units(8))
    top.label(lx(lab.PLANT.resonance), 4.0, T("resonance", "谐振"), "middle", 0.0, 0.0, "s secf")
    second = top.y + top.h + s * 1.6
    low = Plot(fig, 40, second, 380, 96, XR, (0.0, 190.0))
    low.grid([0.0, 90.0, 180.0], ["", "90", f"180{DEGREE}"], zero=False)
    log_ticks(low, DECADES, DECADE_LABELS)
    fig.line(low.px(lx(crossover)), low.y, low.px(lx(crossover)), low.y + low.h, "sec dash")
    low.reference(needed, T(f"needed: {deg(needed)}", f"所需：{deg(needed)}"))
    grid = cc.log_frequencies(LOW, HIGH, 40)
    type2, type3 = lab.design("type 2", crossover), lab.design("type 3", crossover)
    low.curve([(lx(f), type2.phase_boost(f)) for f in grid], "s2 thick")
    low.curve([(lx(f), type3.phase_boost(f)) for f in grid], "s3 thick")
    low.marker(lx(crossover), boost2, "s2f")
    low.marker(lx(crossover), boost3, "s3f")
    low.label(lx(crossover), boost2, deg(boost2), "start", units(8), size("small") * 1.5)
    low.label(lx(crossover), boost3, deg(boost3), "start", units(8), -units(7))
    low.xaxis()
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("converter phase", "变换器相位")), ("line", "s2", T("boost of a type 2", "2 型的相位提升")),
                ("line", "s3", T("boost of a type 3", "3 型的相位提升")), ("dash", "sec", T("wanted crossover", "期望的穿越频率"))])
    return fig


def kind_row(kind: str) -> dict:
    return next(row for row in result()["against_kind"] if row["kind"] == kind)


def fig_loop_gain(kind: str = "type 3") -> Figure:
    row = kind_row(kind)
    crossover = v(result()["inputs"]["crossover"])
    margin, boost = v(row["phase_margin"]), v(row["boost_at_crossover"])
    s = size("small")
    rows = 2 if narrow() else 1
    fig = Figure(206.0 + s * (7.1 + 1.4 * rows), T("Only the type 3 leaves a positive phase margin at a crossover above the resonance",
                                                  "穿越频率高于谐振频率时，只有 3 型留下正的相位裕度"),
                 T("Loop gain for one crossover frequency, in two panels: its magnitude and its phase",
                   "同一穿越频率下的环路增益，分两栏：幅值和相位"),
                 T("Two plots against frequency from 100 Hz to 50 kHz for one kind of compensator. Above, the magnitude of the loop gain, "
                   "which falls through one at the crossover frequency. Below, its phase with a dashed line at minus 180 degrees; a "
                   "highlighted bar at the crossover shows the phase margin, the distance of the phase from that line.",
                   "某一种补偿器下随频率（100 Hz 到 50 kHz）变化的两幅图。上图是环路增益的幅值，在穿越频率处降到 1。"
                   "下图是相位，虚线为 −180°；穿越频率处的高亮竖条表示相位裕度，即相位到该线的距离。"), fixed=True)
    first = T(f"{kind_name(kind)}: boost {deg(boost)}, phase margin {deg(margin)}:", f"{kind_name(kind)}：相位提升 {deg(boost)}，相位裕度 {deg(margin)}：")
    if rows == 1:
        fig.text(6.0, s * 1.0, first + T(" ", "") + verdict_name(row["verdict"]), "s")
    else:
        fig.text(6.0, s * 1.0, T(f"{kind_name(kind)}: boost {deg(boost)}", f"{kind_name(kind)}：相位提升 {deg(boost)}"), "s")
        fig.text(6.0, s * 2.4, T(f"phase margin {deg(margin)}: ", f"相位裕度 {deg(margin)}：") + verdict_name(row["verdict"]), "s")
    curve = lab.bode(lab.loop(lab.design(kind, crossover)), LOW, HIGH, 40)
    head = s * (2.5 + 1.4 * (rows - 1))
    fig.text(6.0, head, T("magnitude, dB", "幅值，dB"), "s secf")
    top = Plot(fig, 40, head + s * 0.9, 380, 96, XR, (-40.0, 85.0))
    top.grid([-40.0, 0.0, 40.0, 80.0], [f"{MINUS}40", "0", "40", "80"])
    log_ticks(top, DECADES, ["", "", ""])
    fig.line(top.px(lx(crossover)), top.y, top.px(lx(crossover)), top.y + top.h, "sec dash")
    top.curve(clipped([(lx(r["frequency"]), r["magnitude_db"]) for r in curve], -40.0, 85.0), "s1 thick")
    top.marker(lx(crossover), 0.0, "s1f")
    second = top.y + top.h + s * 2.2
    fig.text(6.0, second, T("phase, degrees", "相位，度"), "s secf")
    low = Plot(fig, 40, second + s * 0.9, 380, 110, XR, (-280.0, -60.0))
    low.grid([-90.0, -180.0, -270.0], [f"{MINUS}90{DEGREE}", f"{MINUS}180{DEGREE}", f"{MINUS}270{DEGREE}"] if not narrow() else [f"{MINUS}90", f"{MINUS}180", f"{MINUS}270"], zero=False)
    log_ticks(low, DECADES, DECADE_LABELS)
    x = low.px(lx(crossover))
    fig.line(x, low.y, x, low.y + low.h, "sec dash")
    upper, lower = max(-180.0, margin - 180.0), min(-180.0, margin - 180.0)
    fig.rect(x - units(4), low.py(upper), units(8), low.py(lower) - low.py(upper), "accent f", units(2))
    fig.line(low.x, low.py(-180.0), low.x + low.w, low.py(-180.0), "sec dash")
    low.curve([(lx(r["frequency"]), r["phase_deg"]) for r in curve], "s2 thick")
    low.marker(lx(crossover), margin - 180.0, "s2f")
    if margin > 0.0:
        low.label(lx(crossover), (upper + lower) / 2.0, deg(margin), "start", units(9), size("small") * 0.35)
    else:  # the curve lies below the line here: the label stands above it
        low.label(lx(crossover), -180.0, deg(margin), "start", units(9), -units(6))
    low.xaxis()
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("magnitude", "幅值")), ("line", "s2", T("phase", "相位")), ("box", "accent", T("phase margin", "相位裕度")),
                ("dash", "sec", T("crossover", "穿越频率"))])
    return fig


def kind_step(kind: str) -> dict:
    row = kind_row(kind)
    margin, boost = v(row["phase_margin"]), v(row["boost_at_crossover"])
    crossover = v(result()["inputs"]["crossover"]) / 1e3
    return {
        "value": both(lambda: T(kind.capitalize(), kind_name(kind))),
        "alt": both(lambda: T(f"Loop gain with the {kind}, crossing one at {crossover:.0f} kHz. The compensator adds {boost:.1f} degrees there, the phase margin "
                              f"is {num(margin, 1)} degrees and the loop is {row['verdict']}.",
                              f"使用{kind_name(kind)}时的环路增益，在 {crossover:.0f} kHz 处穿越 1。补偿器在该处提升相位 {boost:.1f}°，相位裕度为 {num(margin, 1)}°，"
                              f"环路{verdict_name(row['verdict'])}。")),
        "readouts": [
            {"label": both(lambda: T("Phase boost at the crossover", "穿越频率处的相位提升")), "value": both(lambda: deg(boost))},
            {"label": both(lambda: T("Phase margin", "相位裕度")), "value": both(lambda: deg(margin))},
            {"label": both(lambda: T("Loop", "环路")), "value": both(lambda: verdict_name(row["verdict"]))},
        ],
    }


def crossover_row(crossover: float) -> dict:
    return next(row for row in result()["against_crossover"] if abs(v(row["crossover"]) - crossover) < 1e-6)


def step_texts(crossover: float) -> tuple[str, str, str]:
    row = crossover_row(crossover)
    return deg(v(row["phase_margin"])), f"{num(1e3 * v(row['dip']), 1)} mV", f"{num(1e6 * v(row['recovery']), 0)} {MU}s"


def fig_load_step(crossover: float = lab.CROSSOVER) -> Figure:
    margin, dip, recovery = step_texts(crossover)
    row = crossover_row(crossover)
    band = 1e3 * lab.BAND
    s = size("small")
    fig = Figure(150.0 + s * 5.3, T("A higher crossover makes the dip after a load step smaller and shorter",
                                    "穿越频率越高，负载阶跃后的电压跌落越小、越短"),
                 T("Deviation of the output voltage from 12 V in mV after the load current steps from 2.5 A to 3 A; means over each switching period",
                   "负载电流由 2.5 A 阶跃到 3 A 后输出电压相对 12 V 的偏差（mV）；每个开关周期的平均值"),
                 T("One plot against time for the first millisecond after a load step, for one crossover frequency of the type-3 loop. The "
                   "output voltage dips at once, turns after a few switching periods, overshoots slightly and returns to its reference. "
                   "The switched circuit and the averaged model lie almost on each other.",
                   "负载阶跃后第一毫秒内随时间变化的一幅图，对应 3 型环路的某一个穿越频率。输出电压立刻跌落，几个开关周期后回升，"
                   "略有过冲，然后回到参考值。开关电路与平均模型的曲线几乎重合。"), fixed=True)
    fig.text(6.0, s * 1.0, T(f"crossover {crossover / 1e3:.0f} kHz, phase margin {margin}", f"穿越频率 {crossover / 1e3:.0f} kHz，相位裕度 {margin}"), "s")
    fig.text(6.0, s * 2.4, T(f"dip {dip}, within {band:.0f} mV after {recovery}", f"跌落 {dip}，{recovery} 后回到 {band:.0f} mV 以内"), "s")
    plot = Plot(fig, 40, s * 3.4, 380, 150, (-0.05, 1.0), (-190.0, 115.0))
    plot.grid([-150.0, -100.0, -50.0, 0.0, 50.0, 100.0], [f"{MINUS}150", f"{MINUS}100", f"{MINUS}50", "0", "50", unit("100", "mV")])
    plot.xticks([0.0, 0.25, 0.5, 0.75, 1.0], ["0", "0.25", "0.5", "0.75", "1 ms"])
    t_rec = 1e3 * v(row["recovery"])
    fig.line(plot.px(t_rec), plot.y, plot.px(t_rec), plot.y + plot.h, "sec dash")
    for switched, cls in ((True, "s1 thick"), (False, "s2 dash")):
        response = lab.step_response(crossover, switched)
        points = [(-0.05, 0.0), (0.0, 0.0)] + [(1e3 * t, 1e3 * (value - 12.0)) for t, value in zip(response["time"], response["v_out"]) if t <= 1.0e-3 + 1e-9]
        plot.curve(points, cls)
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("switched circuit", "开关电路")), ("dash", "s2", T("averaged model", "平均模型")),
                ("dash", "sec", T(f"back within {band:.0f} mV", f"回到 {band:.0f} mV 以内"))])
    return fig


def crossover_step(crossover: float) -> dict:
    margin, dip, recovery = step_texts(crossover)
    plain = lambda text: text.replace(DEGREE, "").replace(MINUS, "minus ")
    return {
        "number": crossover,
        "value": both(lambda: f"{crossover / 1e3:.0f} kHz"),
        "alt": both(lambda: T(f"Type-3 loop crossing at {crossover / 1e3:.0f} kHz with a phase margin of {plain(margin)} degrees. After the load step the output "
                              f"dips by {dip} and stays within 5 mV of its reference after {recovery.replace(MU + 's', 'microseconds')}.",
                              f"3 型环路在 {crossover / 1e3:.0f} kHz 穿越，相位裕度 {margin}。负载阶跃后输出电压跌落 {dip}，{recovery} 后保持在参考值的 5 mV 以内。")),
        "readouts": [
            {"label": both(lambda: T("Phase margin", "相位裕度")), "value": both(lambda: margin)},
            {"label": both(lambda: T("Dip", "电压跌落")), "value": both(lambda: dip)},
            {"label": both(lambda: T("Back within 5 mV after", "回到 5 mV 以内所需时间")), "value": both(lambda: recovery)},
        ],
    }


def ohm(value: float) -> str:
    return f"{num(value, 2 if value >= 1.0 else 3)} {OMEGA}"


def fig_impedance() -> Figure:
    data = result()
    crossover = v(data["inputs"]["crossover"])
    peak = data["output_impedance"]["peak"]
    open_peak, open_f = v(peak["open_loop"]["impedance"]), v(peak["open_loop"]["frequency"])
    closed_peak, closed_f = v(peak["closed_loop"]["impedance"]), v(peak["closed_loop"]["frequency"])
    compensator = lab.design("type 3", crossover)
    s = size("small")
    fig = Figure(190.0 + s * 4, T(f"The loop divides the output impedance by one plus the loop gain: its peak falls from {ohm(open_peak)} to {ohm(closed_peak)}",
                                  f"环路把输出阻抗除以 1 加环路增益：峰值从 {ohm(open_peak)} 降到 {ohm(closed_peak)}"),
                 T(f"Magnitude of the output impedance in {OMEGA}, logarithmic, without and with the type-3 loop",
                   f"输出阻抗的幅值（{OMEGA}，对数坐标），不闭环与闭合 3 型环路"),
                 T("One plot against frequency from 100 Hz to 50 kHz on logarithmic axes. The open-loop output impedance rises with "
                   "frequency to a sharp peak at the resonance and falls again. The closed-loop impedance lies far below it at low "
                   "frequency, has a low and broad peak below the crossover, and meets the open-loop curve above the crossover, where "
                   "it lies slightly above it.",
                   "双对数坐标下随频率（100 Hz 到 50 kHz）变化的一幅图。开环输出阻抗随频率上升，在谐振频率处有一个尖峰，然后下降。"
                   "闭环阻抗在低频远低于开环，在穿越频率以下有一个又低又宽的峰，在穿越频率以上与开环曲线汇合并略高于它。"))
    plot = Plot(fig, 40, s * 1.2, 380, 170, XR, (-3.3, 1.0))
    plot.grid([-3.0, -2.0, -1.0, 0.0, 1.0], ["0.001", "0.01", "0.1", "1", "10"] if narrow() else [f"1 m{OMEGA}", f"10 m{OMEGA}", "0.1", "1", f"10 {OMEGA}"], zero=False)
    log_ticks(plot, DECADES, DECADE_LABELS)
    fig.line(plot.px(lx(crossover)), plot.y, plot.px(lx(crossover)), plot.y + plot.h, "sec dash")
    grid = cc.log_frequencies(LOW, HIGH, 60)
    values = [lab.impedance(f, compensator) for f in grid]
    plot.curve([(lx(f), math.log10(row[0])) for f, row in zip(grid, values)], "s1 thick")
    plot.curve([(lx(f), math.log10(row[1])) for f, row in zip(grid, values)], "s2 thick")
    plot.marker(lx(open_f), math.log10(open_peak), "s1f")
    plot.marker(lx(closed_f), math.log10(closed_peak), "s2f")
    plot.label(lx(open_f), math.log10(open_peak), ohm(open_peak), "end", -units(8), size("small") * 0.35)
    plot.label(lx(closed_f), math.log10(closed_peak), ohm(closed_peak), "middle", 0.0, size("small") * 1.6)
    plot.xaxis()
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("open loop", "开环")), ("line", "s2", T("closed loop", "闭环")), ("dash", "sec", T("crossover", "穿越频率"))])
    return fig


FIGURES = {
    "k1-loop": fig_loop,
    "k1-modulator": fig_modulator,
    "k1-plant-phase": fig_plant_phase,
    "k1-loop-gain": fig_loop_gain,
    "k1-load-step": fig_load_step,
    "k1-impedance": fig_impedance,
}

INTERACTIVE = {
    "k1-loop-gain": {
        "parameter": {"id": "compensator", "kind": "steps", "label": lambda: T("Kind of compensator", "补偿器的类型")},
        "steps": lab.KINDS, "default": "type 3", "frame": fig_loop_gain, "describe": kind_step,
    },
    "k1-load-step": {
        "parameter": {"id": "crossover", "kind": "range", "label": lambda: T("Crossover frequency", "穿越频率")},
        "steps": lab.CROSSOVERS, "default": lab.CROSSOVER, "frame": fig_load_step, "describe": crossover_step,
    },
}
