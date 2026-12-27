"""Figures of the lesson field-oriented-control-of-induction-machines (md16-*), drawn from labs/machines-and-drives/md_foc_induction.py.

The current of the stator winding in the plane of the rotor flux at the rated point (the key picture), the angle by
which the flux runs ahead of the rotor against time, the torque against the torque current at a held flux, the block
diagrams of indirect field orientation (references and currents; the angle) through the block-diagram kit, the build-up of the flux and a torque step
against time, and the same plane with a wrong rotor time constant in the controller (md16-detuning, which can be
stepped through on the website). Original drawings; nothing here is traced or redrawn from a book, paper, datasheet
or website. Every number is computed by the lab.
"""
from __future__ import annotations

import functools
import math

import md_foc_induction as lab
from figure_tools import DEGREE, MINUS, BlockDiagram, Figure, Plot, T, both, narrow, num, size, sym, unit, units, v

OUT = "assets/machines-and-drives/drives-and-control"
PREFIX = "md16-"
FLUX, ALONG, ACROSS, CURRENT = "s4", "s3", "s2", "s1"     # the flux violet, the flux current green, the torque current orange, the current blue
BAR_TOP = 1.6            # a full bar of the interactive figure, as a share of the reference
TAU = sym("τ", "r")


@functools.lru_cache(maxsize=None)
def R() -> dict:
    return lab.analyse()


def line(factor: float = 1.45) -> float:
    return size("text") * factor


def amps(value: float, digits: int = 2) -> str:
    return num(value, digits, "A")


def pct(share: float, digits: int = 1) -> str:
    return num(100.0 * share, digits, "%")


def ratio_text(ratio: float) -> str:
    return num(100.0 * ratio, 0, "%")


def hz(value: float) -> str:
    return num(value, 2, "Hz")


def machine() -> str:
    m = R()["machine"]
    return T(f"The induction machine of the course drive, {num(v(m['power']) / 1e3, 1, 'kW')}, {num(v(m['voltage']), 0, 'V')}, {num(v(m['frequency']), 0, 'Hz')}",
             f"课程传动系统的感应电机，{num(v(m['power']) / 1e3, 1, 'kW')}、{num(v(m['voltage']), 0, 'V')}、{num(v(m['frequency']), 0, 'Hz')}")


def axis_top() -> float:
    """The end of both axes of the current plane, in A, the same in every figure and frame: above the winding current."""
    return 2.0 * math.ceil(1.1 * v(R()["rated"]["winding_current_peak"]) / 2.0)


def plane(fig: Figure, x: float, y: float, side: float) -> Plot:
    """The plane of the rotor flux with equal scales: the flux axis to the right, a quarter turn ahead of it upwards."""
    top = axis_top()
    plot = Plot(fig, x, y, side, side, (0.0, top), (0.0, top))
    ticks = [t for t in (0.0, 5.0, 10.0, 15.0, 20.0, 25.0, 30.0) if t <= top]
    plot.grid(ticks, [f"{t:g}" for t in ticks[:-1]] + [unit(f"{ticks[-1]:g}", "A")], zero=False)
    for t in ticks:
        fig.line(plot.px(t), plot.y, plot.px(t), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, [f"{t:g}" for t in ticks[:-1]] + [f"{ticks[-1]:g} A"])
    fig.line(plot.x, plot.y, plot.x, plot.y + plot.h, "zero thin")
    fig.arrow(plot.x, plot.y + plot.h, plot.x + plot.w, plot.y + plot.h, FLUX + " thick", FLUX + "f")
    return plot


def vector(plot: Plot, i_d: float, i_q: float, parts: bool = True) -> None:
    """The current as an arrow from the origin, with its part along the flux and its part across it."""
    fig, x0, y0, x1, y1 = plot.fig, plot.px(0.0), plot.py(0.0), plot.px(i_d), plot.py(i_q)
    if parts:
        lift = units(5.0)                                   # the part along the flux stands clear of the flux axis
        fig.line(x0, y0 - lift, x1, y0 - lift, ALONG + " thick")
        fig.line(x1, y0 - lift, x1, y1, ACROSS + " thick")
    fig.arrow(x0, y0, x1, y1, CURRENT + " thick", CURRENT + "f")


def plane_place() -> tuple[float, float, float]:
    """Left edge, top and side of the current plane: beside the text on a desktop, above it on a phone."""
    return (46.0, 12.0, 168.0) if not narrow() else (64.0, 10.0, 250.0)


def plane_legend(fig: Figure, reference: bool = False) -> None:
    entries = [("line", CURRENT, T("winding current", "绕组电流")), ("line", ALONG, T("flux current", "励磁电流")),
               ("line", ACROSS, T("torque current", "转矩电流")), ("line", FLUX, T("rotor flux axis", "转子磁链轴"))]
    if reference:
        entries.append(("dash", "sec", T("as the controller believes", "控制器认为的位置")))
    fig.legend(entries)


# ---- figure 1: the key picture
def fig_axes() -> Figure:
    r = R()["rated"]
    i_d, i_q, peak = v(r["flux_current"]), v(r["torque_current"]), v(r["winding_current_peak"])
    x, y, side = plane_place()
    step = line(1.5)
    fig = Figure(y + side + size("small") * 2.2 + (0.0 if not narrow() else 6.6 * step),
                 T("Seen from the rotor flux, the stator current has two parts: one makes the flux, the other the torque",
                   "从转子磁链上看，定子电流分成两部分：一部分建立磁链，另一部分产生转矩"),
                 T(f"{machine()}, at its rated point: the current of the stator winding along the rotor flux (to the right) and across it (upwards); peak values, assumed",
                   f"{machine()}，额定点：定子绕组电流沿转子磁链方向（向右）和垂直于它（向上）的分量；峰值，假设值"),
                 T(f"A plane with two axes of current, both from zero to {axis_top():g} A on the same scale. The axis to the right lies on the "
                   f"rotor flux and is drawn as a violet arrow. A blue arrow from the origin is the current of the stator winding, "
                   f"{amps(peak)} peak, at {num(v(r['current_angle']), 1)}{DEGREE} from the flux. A green line along the flux axis is its part "
                   f"along the flux, the flux current of {amps(i_d)}; an orange upright line is its part across the flux, the torque current of "
                   f"{amps(i_q)}. Text gives the rotor flux linkage, {num(v(r['flux']), 3, 'Wb')}, and the air-gap torque, {num(v(r['torque']), 1, 'N m')}.",
                   f"一个电流平面，两条坐标轴都从零到 {axis_top():g} A，比例相同。向右的轴落在转子磁链上，画成紫色箭头。从原点出发的蓝色箭头是定子绕组电流，"
                   f"峰值 {amps(peak)}，与磁链夹角 {num(v(r['current_angle']), 1)}{DEGREE}。沿磁链轴的绿色线段是它沿磁链方向的分量，即 {amps(i_d)} 的励磁电流；"
                   f"竖直的橙色线段是它垂直于磁链的分量，即 {amps(i_q)} 的转矩电流。文字给出转子磁链 {num(v(r['flux']), 3, 'Wb')} 和气隙转矩 "
                   f"{num(v(r['torque']), 1, 'N m')}。"))
    plot = plane(fig, x, y, side)
    vector(plot, i_d, i_q)
    plot.label(i_d / 2.0, 0.0, sym("i", "d"), "middle", 0.0, -units(11.0))
    plot.label(i_d, i_q / 2.0, sym("i", "q"), "start", units(7.0), 0.0)
    plot.label(axis_top(), 0.0, sym("ψ", "r"), "end", -units(4.0), -units(8.0))
    tx, ty = (236.0, y + step) if not narrow() else (8.0, y + side + size("small") * 2.2 + step)
    rows = [(T("Winding current: ", "绕组电流：") + amps(peak), ""),
            (T("Along the flux: ", "沿磁链方向：") + sym("i", "d") + " = " + amps(i_d), ""),
            (T("it makes the flux, ", "它建立磁链：") + num(v(r["flux"]), 3, "Wb"), "s secf"),
            (T("Across the flux: ", "垂直于磁链：") + sym("i", "q") + " = " + amps(i_q), ""),
            (T("with the flux it makes ", "它与磁链一起产生 ") + num(v(r["torque"]), 1, "N m"), "s secf")]
    for k, (text, cls) in enumerate(rows):
        fig.text(tx, ty, text, cls, raw=True)
        ty += step * (1.1 if k in (1, 3) else 1.5)
    fig.cursor = size("small") * 0.4
    plane_legend(fig)
    fig.note(T(f"Peak values; {amps(peak)} peak is the {amps(v(r['winding_current_rms']))} RMS of the winding. The torque is the air-gap torque.",
               f"均为峰值；峰值 {amps(peak)} 即绕组电流的有效值 {amps(v(r['winding_current_rms']))}。转矩为气隙转矩。"))
    return fig


# ---- figure 2: the flux runs ahead of the rotor
def fig_slip_angle() -> Figure:
    r = R()["rated"]
    period, slip_hz = v(r["slip_period"]), v(r["slip_frequency"])
    stator, rotor = hz(v(r["stator_frequency"])), hz(v(r["rotor_electrical_frequency"]))
    end = 2.0
    tall = 110.0 if not narrow() else 150.0
    fig = Figure(14.0 + tall + size("small") * 2.2,
                 T("The rotor flux runs ahead of the rotor: no mark on the rotor shows where it is",
                   "转子磁链总是超前于转子：转子上没有任何标记能指出它的位置"),
                 T(f"{machine()}, at its rated point: the angle of the rotor flux less the electrical angle of the rotor, in degrees, against time in s",
                   f"{machine()}，额定点：转子磁链的角度减去转子电角度（度），横轴为时间（s）"),
                 T(f"A plot against time from zero to {end:g} s. The angle by which the rotor flux is ahead of the rotor rises in a straight line "
                   f"from zero to 360 degrees in {num(period, 2, 's')}, starts again at zero and repeats: a sawtooth. A note says that the flux "
                   f"turns at {stator}, the rotor at {rotor} in electrical terms, and that the difference is the slip frequency of {hz(slip_hz)}.",
                   f"一幅随时间变化的曲线，时间从零到 {end:g} s。转子磁链超前于转子的角度沿直线上升，在 {num(period, 2, 's')} 内从零升到 360 度，"
                   f"然后回到零重新开始：一条锯齿线。注释说明：磁链以 {stator} 旋转，转子按电角度以 {rotor} 旋转，两者之差就是 {hz(slip_hz)} 的转差频率。"))
    plot = Plot(fig, 46, 14.0, 372, tall, (0.0, end), (0.0, 360.0))
    plot.grid([0.0, 90.0, 180.0, 270.0, 360.0], ["0", "90", "180", "270", "360" + DEGREE])
    ticks = [0.0, 0.5, 1.0, 1.5, 2.0]
    for x in ticks:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, ["0", "0.5", "1", "1.5", "2 s"])
    start = 0.0
    while start < end:
        stop = min(start + period, end)
        plot.curve([(start, 0.0), (stop, 360.0 * (stop - start) / period)], FLUX + " thick")
        if stop < end:
            fig.line(plot.px(stop), plot.py(0.0), plot.px(stop), plot.py(360.0), FLUX + " thin dash")
        start += period
    plot.marker(period, 360.0, FLUX + "f")
    turn = T("one turn: ", "一周：") + num(period, 2, "s")
    if not narrow():                                        # on a phone the name would lie on the next ramp: the note says it
        plot.label(period, 360.0, turn, "start", units(8.0), size("small") * 1.2)
    fig.note(T(f"Flux: {stator}. Rotor, electrical: {rotor}. The difference is the slip frequency, {hz(slip_hz)}: one turn every {num(period, 2, 's')}.",
               f"磁链：{stator}。转子（电角度）：{rotor}。两者之差是转差频率 {hz(slip_hz)}：每 {num(period, 2, 's')} 多转一周。"))
    return fig


# ---- figure 3: torque against the torque current
def fig_torque_line() -> Figure:
    r = R()["rated"]
    i_d, i_q, torque, slope = v(r["flux_current"]), v(r["torque_current"]), v(r["torque"]), v(r["torque_per_ampere"])
    top_i, top_t = axis_top(), 20.0 * math.ceil(1.1 * torque / 20.0)
    tall = 130.0 if not narrow() else 170.0
    fig = Figure(14.0 + tall + size("small") * 2.2,
                 T("With the flux held, the torque follows the torque current in a straight line, as in a DC machine",
                   "磁链保持不变时，转矩随转矩电流成直线变化，和直流电机一样"),
                 T(f"{machine()}: air-gap torque in N m against the torque current in A (peak), at the rated flux current and at half of it; assumed",
                   f"{machine()}：气隙转矩（N m）随转矩电流（A，峰值）的变化，分别在额定励磁电流和它的一半下；假设值"),
                 T(f"A plot of torque against the torque current from zero to {top_i:g} A. A thick straight line through the origin, for the rated "
                   f"flux current of {amps(i_d)}, passes a marked point at {amps(i_q)} and {num(torque, 1, 'N m')}: the rated point. Its slope is "
                   f"{num(slope, 2, 'N m/A')}. A dashed straight line with half that slope is the torque with half the flux current.",
                   f"转矩随转矩电流变化的曲线，转矩电流从零到 {top_i:g} A。一条过原点的粗直线对应额定励磁电流 {amps(i_d)}，它经过标出的一点 "
                   f"{amps(i_q)}、{num(torque, 1, 'N m')}，即额定点；斜率为 {num(slope, 2, 'N m/A')}。一条斜率减半的虚线是励磁电流减半时的转矩。"))
    plot = Plot(fig, 46, 14.0, 372, tall, (0.0, top_i), (0.0, top_t))
    t_ticks = [t for t in (0.0, 20.0, 40.0, 60.0, 80.0, 100.0) if t <= top_t]
    plot.grid(t_ticks, [f"{t:g}" for t in t_ticks[:-1]] + [unit(f"{t_ticks[-1]:g}", "N m")])
    ticks = [t for t in (0.0, 5.0, 10.0, 15.0, 20.0, 25.0) if t <= top_i]
    for x in ticks:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, [f"{t:g}" for t in ticks[:-1]] + [f"{ticks[-1]:g} A"])
    reach = min(top_i, top_t / slope)
    plot.curve([(0.0, 0.0), (reach, 0.5 * slope * reach)], ACROSS + " dash")
    plot.curve([(0.0, 0.0), (reach, slope * reach)], ACROSS + " thick")
    fig.line(plot.px(i_q), plot.py(0.0), plot.px(i_q), plot.py(torque), "sec dash")
    plot.marker(i_q, torque, ACROSS + "f")
    plot.label(i_q, torque, num(torque, 1, "N m"), "end", -units(9.0), -units(4.0))
    plot.label(i_q, 0.0, amps(i_q), "end", -units(5.0), -units(6.0), "s secf")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", ACROSS, T(f"flux current {amps(i_d)}: {num(slope, 2, 'N m/A')}", f"励磁电流 {amps(i_d)}：{num(slope, 2, 'N m/A')}")),
                ("dash", ACROSS, T("half the flux current", "励磁电流减半"))])
    return fig


# ---- figure 4: the block diagrams of indirect field orientation
def fig_loop() -> Figure:
    theta, theta_r = sym("θ"), sym("θ", "r")
    i_d, i_q = sym("i", "d", "*"), sym("i", "q", "*")
    fig = Figure(330.0, T("Indirect field orientation: two current references go to the current control, and the same two give the flux angle",
                          "间接磁场定向：两个电流给定送到电流控制，同样的两个给定又给出磁链角"),
                 T("Two block diagrams of one drive; angles are electrical. Above: where the two current references come from and where they go. "
                   "Below: how the same references and the rotor angle give the angle the current control works with",
                   "同一传动系统的两幅框图；角度均为电角度。上：两个电流给定从哪里来、到哪里去。下：同样的两个给定和转子角度怎样给出电流控制所用的角度"),
                 T("Two block diagrams, one above the other. The upper one has two lines. On its upper line the reference of the rotor flux "
                   "enters a block that divides it by the magnetising inductance: the result is the reference of the flux current. On its "
                   "lower line the speed reference enters the speed PI controller, which gives the reference of the torque current. Both "
                   "references enter one tall block that spans both lines, the current control in the dq frame, which works with the angle "
                   "theta. Two more blocks span both lines after it: the inverter and the machine. The machine gives the rotor angle on the "
                   "upper line and the speed on the lower line; the speed returns below to the speed controller. The lower diagram is one "
                   "line: the same two current references enter a highlighted block, the slip calculator, which gives the commanded slip "
                   "frequency. An integrator turns it into the slip angle. A summing junction adds the rotor angle, which enters from above: "
                   "the sum is theta, the angle of the rotor flux.",
                   "上下两幅框图。上面一幅有两条线。在上面一条线上，转子磁链给定进入一个方框，除以励磁电感，得到励磁电流给定。在下面一条线上，"
                   "转速给定进入转速 PI 控制器，它给出转矩电流给定。两个给定都进入一个跨越两条线的高方框，即 dq 坐标系中的电流控制，它用角度 θ 工作。"
                   "后面还有两个跨越两条线的方框：逆变器和电机。电机在上面一条线上给出转子角度，在下面一条线上给出转速；转速从下方返回转速控制器。"
                   "下面一幅框图只有一条线：同样的两个电流给定进入突出显示的方框，即转差计算，它给出给定的转差频率。积分器把它变成转差角。"
                   "求和点加上从上方进入的转子角度：两者之和就是 θ，即转子磁链的角度。"))
    head = size("small") * 1.1
    half = (size("text") * 1.35 + size("small") * 1.35 + units(22.0)) / 2.0     # no block of the kit is higher than twice this
    fig.text(6.0, head, T("The references and the currents", "给定与电流"), "s secf")
    d = BlockDiagram(fig, y=head + units(10.0) + half)
    q = d.channel()
    d.signal(sym("ψ", "r", "*"))
    d.block("1/" + sym("L", "m"), T("flux", "磁链"))
    d.signal(i_d)
    control = d.block("2 × PI", "dq, " + theta)
    inverter = d.block(glyph="pwm", sub=T("inverter", "逆变器"))
    machine_block = d.block("IM")
    d.signal(theta_r)
    q.signal(sym("ω", "", "*"))
    speed = q.block("PI", T("speed", "转速"))
    q.signal(i_q)
    q.share(control)
    q.share(inverter)
    q.share(machine_block)
    q.signal(sym("ω"))
    q.feedback(to=speed)
    d.draw()
    top = fig.bottom + units(14.0)
    fig.text(6.0, top + head, T("The angle", "角度"), "s secf")
    a = BlockDiagram(fig, y=top + head + units(26.0) + size("small") + half)        # room for the signal that enters from above
    a.signal(i_d + ", " + i_q)
    a.block(sym("i", "q", "*/(") + sym("τ", "r", "*") + sym("i", "d", "*)"), T("slip", "转差"), accent=True)
    a.signal(sym("ω", "sl", "*"))
    a.block(glyph="integrator", sub=T("angle", "角度"))
    angle = a.sum(above="+")
    a.signal(theta)
    a.inject(angle, theta_r)
    a.draw()
    fig.note(T("The rotor angle comes from the position sensor on the shaft. With the flux angle the current control turns the measured phase "
               "currents into dq and its voltages back into phase voltages.",
               "转子角度来自轴上的位置传感器。电流控制用磁链角把测得的相电流变换到 dq，再把它的电压变换回相电压。"))
    fig.note(T("IM: the induction machine. The starred quantities are references; the star on the time constant marks the value the controller believes.",
               "IM：感应电机。带星号的量是给定值；时间常数上的星号表示控制器认定的数值。"))
    return fig


# ---- figure 5: the flux slowly, the torque at once
def fig_build_up() -> Figure:
    rows, r, d = R()["build_up"], R()["rated"], R()["dynamics"]
    rise, torque, at_step = v(d["flux_rise_time"]), v(r["torque"]), v(d["torque_at_step"])
    share, quick = pct(v(d["share"]), 0), num(1e3 * v(d["torque_rise_time"]), 2, "ms")
    end = v(rows[-1]["time"])
    tall = 86.0 if not narrow() else 116.0
    gap = size("small") * 2.4
    top_t = 20.0 * math.ceil(1.1 * torque / 20.0)
    fig = Figure(14.0 + tall + gap + tall + size("small") * 2.0,
                 T("The flux takes several rotor time constants to build; once it stands, the torque follows its current at once",
                   "磁链要经过几个转子时间常数才能建立；磁链建立之后，转矩立即跟随转矩电流"),
                 T(f"{machine()}: the flux current is stepped at time zero. Above: rotor flux as a share of its rated value. Below: air-gap torque in N m. Time in s",
                   f"{machine()}：零时刻阶跃加入励磁电流。上：转子磁链占额定值的份额。下：气隙转矩（N m）。横轴为时间（s）"),
                 T(f"Two plots against time from zero to {num(end, 2, 's')}. Above, the rotor flux rises along an exponential with the rotor time "
                   f"constant of {num(v(R()['rotor']['time_constant']), 3, 's')} towards its rated value and reaches {share} of it after "
                   f"{num(rise, 2, 's')}, where a dot marks it. Below, a thick line: the torque is zero until the torque current is stepped at "
                   f"that instant, then rises as a vertical line to {num(at_step, 1, 'N m')}, within {quick}, and creeps on towards "
                   f"{num(torque, 1, 'N m')} with the flux. A dashed line shows the torque when both currents are stepped at time zero: it "
                   f"rises slowly, with the flux.",
                   f"两幅随时间变化的曲线，时间从零到 {num(end, 2, 's')}。上图中，转子磁链按转子时间常数 {num(v(R()['rotor']['time_constant']), 3, 's')} "
                   f"的指数曲线升向额定值，在 {num(rise, 2, 's')} 时达到额定值的 {share}，该处有一个圆点。下图的粗线：在这一时刻阶跃加入转矩电流之前转矩为零，"
                   f"之后在 {quick} 内几乎垂直地升到 {num(at_step, 1, 'N m')}，再随磁链缓慢升向 {num(torque, 1, 'N m')}。"
                   f"虚线是两个电流在零时刻同时阶跃时的转矩：它随磁链缓慢上升。"))
    upper = Plot(fig, 46, 14.0, 372, tall, (0.0, end), (0.0, 1.2))
    upper.grid([0.0, 0.5, 1.0], ["0", "50", unit("100", "%")])
    lower = Plot(fig, 46, 14.0 + tall + gap, 372, tall, (0.0, end), (0.0, top_t))
    t_ticks = [t for t in (0.0, 20.0, 40.0, 60.0, 80.0) if t <= top_t]
    lower.grid(t_ticks, [f"{t:g}" for t in t_ticks[:-1]] + [unit(f"{t_ticks[-1]:g}", "N m")])
    ticks = [0.0, 0.25, 0.5, 0.75, 1.0]
    for plot in (upper, lower):
        for x in ticks:
            fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
        fig.line(plot.px(rise), plot.y, plot.px(rise), plot.y + plot.h, "sec dash")
    lower.xticks(ticks, ["0", "0.25", "0.5", "0.75", "1 s"])
    times = [v(row["time"]) for row in rows]
    upper.curve([(0.0, 1.0), (end, 1.0)], "sec dash")
    upper.curve(list(zip(times, (v(row["flux_share"]) for row in rows))), FLUX + " thick")
    upper.marker(rise, v(d["share"]), FLUX + "f")
    upper.label(rise, v(d["share"]), T(f"{share} after {num(rise, 2, 's')}", f"{num(rise, 2, 's')} 时达到 {share}"), "end", -units(9.0), size("small") * (1.5 if not narrow() else 3.5))  # under the curve, clear of it
    lower.curve(list(zip(times, (v(row["torque_together"]) for row in rows))), ACROSS + " dash")
    stepped = [(t, 0.0) for t in times if t <= rise] + [(rise, 0.0), (rise, at_step)] + [(v(row["time"]), v(row["torque"])) for row in rows if v(row["time"]) > rise + 5.0 * v(d["current_loop_time_constant"])]
    lower.curve(stepped, ACROSS + " thick")
    lower.marker(rise, at_step, ACROSS + "f")
    lower.label(rise, at_step, num(at_step, 1, "N m"), "start", units(8.0), size("small") * 1.4)
    fig.cursor = size("small") * 0.9
    fig.legend([("line", FLUX, T("rotor flux", "转子磁链")),
                ("line", ACROSS, T(f"torque, torque current stepped at {num(rise, 2, 's')}", f"转矩，{num(rise, 2, 's')} 时阶跃加入转矩电流")),
                ("dash", ACROSS, T("torque, both currents stepped at zero", "转矩，两个电流在零时刻同时阶跃"))])
    fig.note(T(f"The torque step takes {quick} to reach {share}: on this axis it is a vertical line. It ends at {num(torque, 1, 'N m')}.",
               f"转矩阶跃在 {quick} 内达到 {share}：在这个时间轴上是一条竖线。最终值为 {num(torque, 1, 'N m')}。"))
    return fig


# ---- figure 6 (interactive): a wrong rotor time constant in the controller
def ratio_row(ratio: float) -> dict:
    return next(row for row in R()["against_ratio"] if abs(v(row["ratio"]) - ratio) < 1e-12)


def error_text(row: dict) -> str:
    """Where the current really lies against where the controller believes it to lie."""
    error = v(row["orientation_error"])
    if abs(error) < 0.05:
        return T("The current lies where the controller believes", "电流就在控制器认为的位置")
    angle = num(abs(error), 1) + DEGREE
    return T(f"The current lies {angle} {'further from' if error > 0 else 'closer to'} the flux", f"电流与磁链的夹角{'大' if error > 0 else '小'}了 {angle}")


def fig_detuning(ratio: float | None = None) -> Figure:
    ratio = lab.KNOWN if ratio is None else ratio
    row, r = ratio_row(ratio), R()["rated"]
    i_d, i_q = v(row["flux_current"]), v(row["torque_current"])
    x, y, side = plane_place()
    step, thick, gap = line(1.45), (8.0 if not narrow() else 11.0), (5.0 if not narrow() else 7.0)
    foot = y + side + size("small") * 2.2
    used = 7.85 * step + 2 * (thick + gap)                   # five lines of text and two bars with their names
    height = max(foot, y + used) if not narrow() else foot + used
    fig = Figure(height + 4.0,
                 T("A wrong rotor time constant turns the current away from where the controller believes it: flux and torque are no longer what was asked for",
                   "转子时间常数不准，电流就偏离控制器认为的位置：磁链和转矩不再是给定的数值"),
                 T(f"{machine()}, with the references of the rated point: the true current in the plane of the true rotor flux (peak, A), and flux and torque against their references; no saturation",
                   f"{machine()}，给定值取额定点：真实电流在真实转子磁链平面内的位置（峰值，A），以及磁链和转矩与给定值之比；不计饱和"),
                 T(f"Drawn for a controller that believes {ratio_text(ratio)} of the true rotor time constant and so commands a slip frequency of "
                   f"{hz(v(row['slip_frequency']))}. In a plane of current whose axis to the right lies on the true rotor flux, a dashed arrow "
                   f"shows the current as the controller believes it to lie, {amps(v(r['flux_current']))} along the flux and "
                   f"{amps(v(r['torque_current']))} across it. A blue arrow of the same length shows where it really lies: {amps(i_d)} along the "
                   f"flux and {amps(i_q)} across it. Two bars give the torque produced, {pct(v(row['torque_ratio']))} of the reference, and the "
                   f"rotor flux, {pct(v(row['flux_ratio']))} of its reference; a full bar is {pct(BAR_TOP, 0)} and a mark stands at 100 %.",
                   f"图中控制器认定的转子时间常数是真实值的 {ratio_text(ratio)}，因此给出 {hz(v(row['slip_frequency']))} 的转差频率。电流平面向右的轴落在真实的转子磁链上，"
                   f"虚线箭头是控制器认为的电流位置：沿磁链 {amps(v(r['flux_current']))}，垂直于磁链 {amps(v(r['torque_current']))}。"
                   f"同样长度的蓝色箭头是电流的真实位置：沿磁链 {amps(i_d)}，垂直于磁链 {amps(i_q)}。两条横条给出实际产生的转矩（给定值的 "
                   f"{pct(v(row['torque_ratio']))}）和转子磁链（给定值的 {pct(v(row['flux_ratio']))}）；整条为 {pct(BAR_TOP, 0)}，100 % 处有一个标记。"),
                 fixed=True)
    plot = plane(fig, x, y, side)
    x0, y0 = plot.px(0.0), plot.py(0.0)
    fig.arrow(x0, y0, plot.px(v(r["flux_current"])), plot.py(v(r["torque_current"])), "sec dash", "secf")
    vector(plot, i_d, i_q)
    left, full = (236.0, 196.0) if not narrow() else (8.0, 424.0)
    ty = y if not narrow() else foot
    rows = [(T("Believed: ", "认定值：") + ratio_text(ratio) + T(" of the true ", "（真实 ") + TAU + T("", " 的百分比）"), ""),
            (T("Slip commanded: ", "给定转差频率：") + hz(v(row["slip_frequency"])), ""),
            (T("Flux current: ", "励磁电流：") + amps(i_d), ""),
            (T("Torque current: ", "转矩电流：") + amps(i_q), ""),
            (error_text(row), "s secf")]
    for text, cls in rows:
        ty += step
        fig.text(left, ty, text, cls, raw=True)
    ty += step * 0.35

    def bar(text: str, share: float, cls: str) -> None:
        nonlocal ty
        ty += step * 0.95
        fig.text(left, ty, text)
        ty += step * 0.3
        fig.rect(left, ty, full, thick, "neutral f", 2)
        fig.fill_rect(left, ty, max(full * min(share, BAR_TOP) / BAR_TOP, 1.0), thick, cls, 2)
        mark = left + full / BAR_TOP
        fig.line(mark, ty - units(3.0), mark, ty + thick + units(3.0), "ink")
        ty += thick + gap

    bar(T("Torque: ", "转矩：") + pct(v(row["torque_ratio"])), v(row["torque_ratio"]), ACROSS + "f")
    bar(T("Rotor flux: ", "转子磁链：") + pct(v(row["flux_ratio"])), v(row["flux_ratio"]), FLUX + "f")
    fig.cursor = size("small") * 0.4
    plane_legend(fig, reference=True)
    fig.note(T(f"Bars: {pct(BAR_TOP, 0)} of the reference fills a bar; the mark is 100 %. No saturation in the model: real iron would not follow a flux far above its rated value.",
               f"横条为占给定值的份额：整条 {pct(BAR_TOP, 0)}，标记处 100 %。模型不计饱和：真实电机的铁心无法跟随远高于 100 % 的磁链。"))
    return fig


def detuning_step(ratio: float) -> dict:
    row = ratio_row(ratio)
    return {
        "number": round(100.0 * ratio, 2),
        "value": both(lambda: ratio_text(ratio)),
        "alt": both(lambda: T(
            f"Believing {ratio_text(ratio)} of the true rotor time constant, the controller commands {hz(v(row['slip_frequency']))} of slip. The current "
            f"lies {amps(v(row['flux_current']))} along the true rotor flux and {amps(v(row['torque_current']))} across it: "
            f"{pct(v(row['torque_ratio']))} of the torque asked for, {pct(v(row['flux_ratio']))} of the flux (no saturation).",
            f"控制器认定的转子时间常数是真实值的 {ratio_text(ratio)}，给出 {hz(v(row['slip_frequency']))} 的转差频率。电流沿真实转子磁链的分量为 "
            f"{amps(v(row['flux_current']))}，垂直分量为 {amps(v(row['torque_current']))}：转矩为给定值的 {pct(v(row['torque_ratio']))}，"
            f"磁链为给定值的 {pct(v(row['flux_ratio']))}（不计饱和）。")),
        "readouts": [
            {"label": both(lambda: T("Torque produced", "实际转矩")), "value": both(lambda: pct(v(row["torque_ratio"])))},
            {"label": both(lambda: T("Rotor flux", "转子磁链")), "value": both(lambda: pct(v(row["flux_ratio"])))},
            {"label": both(lambda: T("Slip commanded", "给定转差频率")), "value": both(lambda: hz(v(row["slip_frequency"])))},
        ],
    }


FIGURES = {
    "md16-axes": fig_axes,
    "md16-slip-angle": fig_slip_angle,
    "md16-torque-line": fig_torque_line,
    "md16-loop": fig_loop,
    "md16-build-up": fig_build_up,
    "md16-detuning": fig_detuning,
}

INTERACTIVE = {
    "md16-detuning": {
        "parameter": {"id": "time-constant-ratio", "kind": "range", "label": lambda: T("Rotor time constant in the controller", "控制器中的转子时间常数")},
        "steps": lab.RATIOS, "default": lab.KNOWN, "frame": fig_detuning, "describe": detuning_step,
    },
}
