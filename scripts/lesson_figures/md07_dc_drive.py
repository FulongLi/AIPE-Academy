"""Figures of the lesson dc-drive-with-cascaded-control (md07-*), drawn from labs/machines-and-drives/md_dc_drive.py.

One block diagram (the speed loop round the current loop), one circuit (two legs of the inverter, the DC machine and
its load) and curves: the loop gain of the current loop with its margin, the speed and the current after a load step
(md07-speed, which can be stepped through the crossover of the speed loop on the website), and the start from
standstill under the current limit. Original drawings; nothing here is traced or redrawn from a book, paper,
datasheet or website. Every number is computed by the lab.
"""
from __future__ import annotations

import functools
import math

import md_dc_drive as lab
from figure_tools import DEGREE, MINUS, OMEGA, BlockDiagram, Figure, Plot, Schematic, T, both, log_ticks, narrow, num, size, sym, unit, units, v

OUT = "assets/machines-and-drives/drives-and-control"
PREFIX = "md07-"
PLUS_MINUS = "\u00b1"


@functools.lru_cache(maxsize=None)
def R() -> dict:
    return lab.analyse(traces=True)


def line(factor: float = 1.45) -> float:
    return size("text") * factor


def hz(frequency: float) -> str:
    return f"{frequency:g} Hz"


def time_ticks(plot: Plot, values: list, name: str, labels: bool = True) -> None:
    for x in values:
        plot.fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    if labels:
        plot.xticks(values, [f"{x:g}" + (f" {name}" if x == values[-1] else "") for x in values])


# ---- figure 1: the key picture
def fig_loops() -> Figure:
    limit = v(R()["inputs"]["current_limit"])
    emf = sym("e") + " = " + sym("k") + sym("ω")
    fig = Figure(190.0, T("The speed controller asks for a current, the current controller for a voltage: the limit sits between them",
                          "转速控制器给出电流给定，电流控制器给出电压给定：限幅就放在两者之间"),
                 T(f"Block diagram of the DC drive; the current reference is held within {PLUS_MINUS}{limit:.0f} A. The back-EMF is not an "
                   "outside signal: it follows the speed",
                   f"直流调速系统的框图；电流给定被限制在 {PLUS_MINUS}{limit:.0f} A 以内。反电动势不是外来信号：它跟随转速"),
                 T("A block diagram. On one line from left to right: the speed reference enters a summing junction, the error goes through the "
                   "speed PI controller and a limiter, whose output is the current reference. A second summing junction compares it with the "
                   "armature current; the current PI controller sets the armature voltage, which the chopper applies. A third junction "
                   "takes off the back-EMF, the constant k times the speed, which is drawn entering from outside the line although it comes "
                   "from the speed at the end of the line; the armature circuit turns the rest into current and the constant k turns the "
                   "current into torque. A fourth junction takes off the load torque, which enters from outside, and the inertia turns the "
                   "torque that is left into speed. The current returns to the second junction, the speed, one level lower, to the first.",
                   "一幅框图。从左到右排成一行：转速给定进入求和点，误差经过转速 PI 控制器和限幅器，限幅器的输出就是电流给定。"
                   "第二个求和点把它与电枢电流比较；电流 PI 控制器给出电枢电压给定，由斩波器施加到电枢上。第三个求和点减去反电动势，"
                   "即常数 k 乘以转速；图中把它画成从外面进入，其实它来自这一行末端的转速。电枢回路把余下的电压变成电流，常数 k 把电流变成转矩。"
                   "第四个求和点减去从外面进入的负载转矩，转动惯量把余下的转矩变成转速。电流返回第二个求和点，转速在更低一层返回第一个求和点。"))
    bd = BlockDiagram(fig, y=74)
    bd.signal(sym("ω", "ref"))
    outer = bd.sum(below=MINUS)
    bd.block("PI", T("speed", "转速"))
    bd.block(glyph="saturation", sub=T("limit", "限幅"), accent=True)
    bd.signal(sym("i", "ref"))
    inner = bd.sum(below=MINUS)
    bd.block("PI", T("current", "电流"))
    bd.block(glyph="pwm", sub=T("chopper", "斩波器"))
    bd.signal(sym("v"))
    back = bd.sum(above=MINUS)
    armature = bd.block("1/(" + sym("R") + " + s" + sym("L") + ")", T("armature", "电枢"))
    bd.signal(sym("i"))
    bd.block(sym("k"), T("torque", "转矩"))
    load = bd.sum(above=MINUS)
    bd.block("1/(" + sym("J") + "s)", T("inertia", "转动惯量"))
    bd.signal(sym("ω"))
    bd.inject(back, emf + T(" (from the speed)", "（来自转速）"))
    bd.inject(load, sym("T", "L"))
    bd.feedback(to=inner, take=armature)
    bd.feedback(to=outer, level=2)
    bd.draw()
    return fig


# ---- figure 2: the chopper, the machine and the load
def fig_drive() -> Figure:
    c = R()["chopper"]
    link, rated, m = v(c["dc_link_voltage"]), v(c["rated_voltage"]), v(c["modulation_index"])
    fig = Figure(250.0 if not narrow() else 300.0,
                 T("Two legs of the inverter put any mean voltage between minus and plus the DC link across the armature",
                   "逆变器的两个桥臂可以在电枢两端加上负母线电压到正母线电压之间的任意平均电压"),
                 T(f"The DC machine of the course drive between two legs on the {link:.0f} V DC link, with its fan load; all values assumed",
                   f"课程传动系统的直流电机接在 {link:.0f} V 直流母线的两个桥臂之间，带风机负载；全部为假设值"),
                 T(f"A circuit. A DC-link capacitor of {link:.0f} V at the left feeds two rails. Two legs, each of two transistors in series, "
                   "stand between the rails. The armature of a DC machine, drawn as a circle with two brushes, is joined to the midpoints of "
                   "the two legs; an arrow shows the armature current and an arrow beside the machine the armature voltage. A shaft joins "
                   f"the machine to a block for the fan. Text below says that the mean armature voltage is the modulation index times {link:.0f} V "
                   f"and that {rated:.0f} V needs a modulation index of {m:.2f}.",
                   f"一幅电路图。左侧 {link:.0f} V 的直流母线电容给上下两条母线供电。两个桥臂立在两条母线之间，每个桥臂由两只晶体管串联而成。"
                   "直流电机的电枢画成带两个电刷的圆，接在两个桥臂的中点之间；一个箭头表示电枢电流，电机旁的箭头表示电枢电压。转轴把电机与代表风机的方框连在一起。"
                   f"下方的文字说明：电枢平均电压等于调制比乘以 {link:.0f} V，{rated:.0f} V 需要调制比 {m:.2f}。"))
    sch = Schematic(fig, y=20)
    cap = sch.part("capacitor", (2, 7), label=f"{link:.0f} V", side="left")
    sch.wire(cap.pin("a"), (2, 1), (28, 1))
    sch.wire(cap.pin("b"), (2, 13), (28, 13))
    sch.leg(8, 1, "igbt", gap=4)
    sch.leg(28, 1, "igbt", gap=4)
    machine = sch.part("machine_dc", (15, 7), inside="M")
    sch.wire((8, 7), (10, 7), (10, 4), (15, 4), machine.pin("a"))
    sch.wire((28, 7), (25, 7), (25, 10), (15, 10), machine.pin("b"))
    sch.arrow((11, 3), (14, 3), label=sym("i"), side="above")
    sch.measure(machine.pin("b"), machine.pin("a"), sym("v"), side="left", offset=(-2.5, 0.0))
    sch.box(19, 6, 5, 2, [T("fan", "风机")])
    sch.shaft(machine, (19, 7))
    sch.draw()
    y = fig.bottom + line(1.7)
    rows = [T("Mean armature voltage: ", "电枢平均电压：") + sym("v") + " = " + sym("M") + sym("V", "dc") + T(f", from {MINUS}{link:.0f} V to +{link:.0f} V", f"，{MINUS}{link:.0f} V 到 +{link:.0f} V"),
            T(f"{rated:.0f} V needs ", f"{rated:.0f} V 需要 ") + sym("M") + f" = {m:.2f}",
            T("Either sign of ", "") + sym("v") + T(" and ", "、") + sym("i") + T(": four quadrants", " 都可正可负：四象限")]
    for k, row in enumerate(rows):
        if narrow() and k == 0:
            head, _, tail = row.partition(T(", ", "，"))
            fig.text(6, y, head, "", raw=True)
            y += line(1.3)
            fig.text(14, y, tail, "", raw=True)
        else:
            fig.text(6, y, row, "", raw=True)
        y += line(1.5)
    return fig


# ---- figure 3: the current loop
def fig_current() -> Figure:
    c, i = R()["current_loop"], R()["inputs"]
    crossover, pm, speed = v(c["crossover"]), v(c["phase_margin"]), v(i["speed_crossover"])
    asked = v(i["current_crossover"])
    behind, met = v(c["lag_at_speed_crossover"]), v(R()["speed_loop"]["crossover"])
    rows = c["response"]
    lo, hi = 0.5, 3.5
    fig = Figure(292.0, T("With its zero on the armature pole the current loop is a plain integrator; the delay of the bridge sets its margin",
                          "PI 的零点对准电枢的极点后，电流环就是一个纯积分环节；桥臂的延时决定它的裕度"),
                 T("Above: loop gain of the current loop in dB against frequency. Below: its phase, and the phase of the closed loop, in degrees",
                   "上：电流环的环路增益（dB）随频率的变化。下：它的相位，以及电流闭环的相位（度）"),
                 T(f"Two plots against frequency from 3 Hz to 3 kHz. Above, the loop gain of the current loop: a straight line that falls by 20 dB "
                   f"per decade and crosses 0 dB at {crossover:.0f} Hz. Below, its phase: {MINUS}90 degrees at low frequency, falling as the delay "
                   f"of the bridge grows with frequency; at the crossover it is {pm:.1f} degrees above {MINUS}180 degrees, the phase margin. A "
                   f"second curve is the phase of the closed loop, current against its reference: near zero at low frequency and "
                   f"{behind:.1f} degrees behind where the speed loop, designed for {hz(speed)}, crosses.",
                   f"3 Hz 到 3 kHz 的两幅频率特性图。上面是电流环的环路增益：一条每十倍频程下降 20 dB 的直线，在 {crossover:.0f} Hz 处穿过 0 dB。"
                   f"下面是它的相位：低频为 {MINUS}90°，随着桥臂延时的影响随频率增大而下降；在穿越频率处比 {MINUS}180° 高 {pm:.1f}°，这就是相位裕度。"
                   f"另一条曲线是电流闭环（电流相对其给定）的相位：低频接近零，在按 {hz(speed)} 设计的转速环的穿越频率处滞后 {behind:.1f}°。"))
    decades, names = [1.0, 2.0, 3.0], ["10 Hz", "100 Hz", "1 kHz"]
    mag = Plot(fig, 46, 12, 372, 92, (lo, hi), (-20.0, 50.0))
    mag.grid([-20.0, 0.0, 20.0, 40.0], [num(-20.0, 0), "0", "20", unit("40", "dB")])
    log_ticks(mag, decades, [""] * 3)
    mag.curve([(math.log10(v(r["frequency"])), v(r["loop_gain_db"])) for r in rows], "s1 thick")
    x_c = math.log10(crossover)
    fig.line(mag.px(x_c), mag.y, mag.px(x_c), mag.y + mag.h, "sec dash")
    mag.label(x_c, 30.0, f"{asked:g} Hz", "end", -units(5))
    phase = Plot(fig, 46, 144 if narrow() else 132, 372, 110, (lo, hi), (-270.0, 15.0))
    phase.grid([-270.0, -180.0, -90.0, 0.0], [num(x, 0) + DEGREE for x in (-270.0, -180.0, -90.0, 0.0)], zero=False)
    log_ticks(phase, decades, names)
    phase.curve([(math.log10(v(r["frequency"])), v(r["loop_phase"])) for r in rows], "s1 thick")
    phase.curve([(math.log10(v(r["frequency"])), -v(r["lag"])) for r in rows], "s2 thick")
    fig.line(phase.px(x_c), phase.y, phase.px(x_c), phase.y + phase.h, "sec dash")
    fig.line(phase.px(x_c), phase.py(-180.0), phase.px(x_c), phase.py(-180.0 + pm), "s1 thick")
    phase.label(x_c, -180.0 + 0.5 * pm, num(pm, 1) + DEGREE, "end", -units(6), size("small") * 0.35)
    x_s = math.log10(met)
    phase.marker(x_s, -behind, "s2f")
    phase.label(x_s, -behind, num(-behind, 1) + DEGREE, "middle", 0.0, size("small") * 1.6)
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("loop gain of the current loop", "电流环的环路增益")),
                ("line", "s2", T("closed current loop", "电流闭环"))])
    fig.note(T("The blue bar is the phase margin. The dot is the lag the speed loop meets at its crossover. The delay of sampling and PWM "
               f"is one and a half switching periods at {num(v(i['switching_frequency']) / 1e3, 2, 'kHz')}.",
               "蓝色竖线是相位裕度。圆点是转速环在其穿越频率处遇到的滞后。采样和 PWM 的延时是 "
               f"{num(v(i['switching_frequency']) / 1e3, 2, 'kHz')} 下的一个半开关周期。"))
    return fig


# ---- figure 4 (interactive): the load step against the crossover of the speed loop
def step_row(crossover: float) -> dict:
    return next(row for row in R()["crossovers"] if abs(v(row["crossover_asked"]) - crossover) < 1e-9)


def gain_text(row: dict) -> str:
    return num(v(row["proportional_gain"]), 1, "A s/rad")


def margin_text(row: dict) -> str:
    return num(v(row["phase_margin"]), 1) + DEGREE


def peak_text(row: dict) -> str:
    return num(v(row["peak_deviation"]), 2, "rad/s", sign=True)


SPEED_TOP = 2.0      # rad/s: the top of the plot of the whole response; every step stays inside
ZOOM_TOP = 0.5       # rad/s: the top of the enlarged plot; the two slowest loops leave it, and their frames say so
WHOLE = (-30.0, 600.0)   # ms
ZOOM = (-5.0, 100.0)     # ms: the part of the whole response that is enlarged


def return_text(row: dict) -> str:
    return num(1e3 * v(row["time_to_return"]), 0, "ms")


def fig_speed(crossover: float = lab.drive.SPEED_LOOP_CROSSOVER) -> Figure:
    row = step_row(crossover)
    inner = v(R()["inputs"]["current_crossover"])
    alone = num(v(row["margin_of_pi_and_inertia"]), 1) + DEGREE
    torque, before, after = v(row["torque_step"]), v(row["current_before"]), v(row["current_after"])
    peak, at = v(row["peak_deviation"]), 1e3 * v(row["time_of_peak"])
    clipped = peak > ZOOM_TOP
    gap = size("small") * 2.6
    top_y = 5 * line() + gap
    whole_h, current_h, zoom_h = 78.0, 46.0, 92.0
    fig = Figure(top_y + whole_h + gap + current_h + size("small") * 2.0 + gap + zoom_h + size("small") * 2.2,
                 T("A faster speed loop holds the speed more stiffly and keeps less phase margin", "转速环越快，转速守得越紧，相位裕度却越小"),
                 T(f"Deviation of the speed from the rated speed in rad/s, and armature current in A, when {num(abs(torque), 2, 'N m')} of load "
                   f"is taken off the shaft at time zero; current loop at {hz(inner)}; a simulation",
                   f"零时刻从轴上卸去 {num(abs(torque), 2, 'N m')} 负载转矩后，转速相对额定转速的偏差和电枢电流，单位分别为 rad/s 和 A；"
                   f"电流环穿越频率 {hz(inner)}；仿真结果"),
                 T(f"Drawn with the speed loop crossing at {hz(crossover)}. Lines of text give the gain of the speed controller, {gain_text(row)}, "
                   f"the phase margin, {margin_text(row)}, the largest deviation of the speed, {peak_text(row)}, and the time after which the "
                   f"deviation is back at a tenth of that, {return_text(row)}. Three plots against time, with the same axes for every crossover. "
                   f"The first shows the deviation of the speed over 600 ms on an axis up to 2 rad/s: the speed rises when the load falls and "
                   f"the controller brings it back to the rated speed. The second shows the armature current over the same time: it falls from "
                   f"{num(before, 1, 'A')} to {num(after, 1, 'A')}. The third enlarges the first 100 ms of the speed on an axis up to 0.5 rad/s"
                   f"{'; there the curve leaves the top of the plot, and a line of text says so' if clipped else ''}.",
                   f"图中转速环在 {hz(crossover)} 处穿越。文字给出转速控制器的增益 {gain_text(row)}、相位裕度 {margin_text(row)}、转速的最大偏差 {peak_text(row)}，"
                   f"以及偏差回落到其十分之一所用的时间 {return_text(row)}。三幅随时间变化的图，各个穿越频率下坐标都相同。"
                   f"第一幅是 600 ms 内的转速偏差，纵轴到 2 rad/s：负载减小时转速上升，控制器再把它拉回额定转速。"
                   f"第二幅是同一时间内的电枢电流：由 {num(before, 1, 'A')} 降到 {num(after, 1, 'A')}。"
                   f"第三幅把转速偏差的前 100 ms 放大，纵轴到 0.5 rad/s{'；曲线在这里超出了图的上沿，图中有文字说明' if clipped else ''}。"),
                 fixed=True)
    fig.text(6, line(), T("Speed loop crosses at: ", "转速环穿越频率：") + hz(crossover))
    fig.text(6, 2 * line(), T("Gain of the speed controller: ", "转速控制器增益：") + gain_text(row))
    fig.text(6, 3 * line(), T("Phase margin: ", "相位裕度：") + margin_text(row))
    fig.text(6, 4 * line(), T("Largest deviation: ", "最大偏差：") + peak_text(row))
    fig.text(6, 5 * line(), T("Back to a tenth of it after: ", "回落到其十分之一用时：") + return_text(row))
    time = [t * 1e3 for t in row["trace"]["time"]]
    deviation, current = row["trace"]["deviation"], row["trace"]["current"]
    # The whole response: speed, then current, on one time axis.
    ticks = [0.0, 200.0, 400.0, 600.0]
    whole = Plot(fig, 46, top_y, 372, whole_h, WHOLE, (-0.2, SPEED_TOP))
    whole.band(ZOOM[0], ZOOM[1])
    whole.grid([0.0, 1.0, 2.0], ["0", "1", unit("2", "rad/s")], zero=False)
    time_ticks(whole, ticks, "ms", labels=False)
    whole.reference(0.0)
    whole.curve([(WHOLE[0], 0.0), (0.0, 0.0)] + [(t, d) for t, d in zip(time, deviation) if t <= WHOLE[1]], "s1 thick")
    whole.marker(at, peak, "s1f")
    low = Plot(fig, 46, whole.y + whole.h + gap, 372, current_h, WHOLE, (8.0, 14.0))
    low.grid([after, before], [num(after, 1), unit(num(before, 1), "A")], zero=False)
    time_ticks(low, ticks, "ms")
    low.curve([(WHOLE[0], before), (0.0, before)] + [(t, a) for t, a in zip(time, current) if t <= WHOLE[1]], "s2 thick")
    # The first 100 ms of the speed, enlarged.
    ticks = [0.0, 25.0, 50.0, 75.0, 100.0]
    zoom = Plot(fig, 46, low.y + low.h + size("small") * 2.0 + gap, 372, zoom_h, ZOOM, (-0.05, ZOOM_TOP))
    zoom.grid([0.0, 0.2, 0.4], ["0", "0.2", unit("0.4", "rad/s")], zero=False)
    time_ticks(zoom, ticks, "ms")
    zoom.reference(0.0)
    pieces, piece = [], [(ZOOM[0], 0.0), (0.0, 0.0)]
    for t, d in zip(time, deviation):     # a curve that leaves the top of the plot is cut there, not joined across
        if t > ZOOM[1]:
            break
        if d <= ZOOM_TOP:
            piece.append((t, d))
        elif piece:
            pieces, piece = pieces + [piece], []
    for part in pieces + [piece]:
        if len(part) > 1:
            zoom.curve(part, "s1 thick")
    if clipped:
        zoom.label(55.0, ZOOM_TOP, T("leaves this plot: see the first", "超出本图：见第一幅"), "middle", 0.0, size("small") * 1.3, "s secf")
    else:
        zoom.marker(at, peak, "s1f")
    fig.text(6, whole.y - size("small") * 0.9, T("speed deviation, 600 ms", "转速偏差，600 ms"), "s secf")
    fig.text(6, low.y - size("small") * 0.9, T("armature current, 600 ms", "电枢电流，600 ms"), "s secf")
    fig.text(6, zoom.y - size("small") * 0.9, T("speed deviation, first 100 ms enlarged", "转速偏差，前 100 ms 放大"), "s secf")
    fig.note(T(f"The shaded strip is the part enlarged below. The fan's damping adds phase at low frequency: a slow loop keeps more than "
               f"the {alone} of controller and inertia alone.",
               f"阴影部分在第三幅图中放大。风机的阻尼在低频增加相位：慢的转速环留下的裕度，比只有控制器和转动惯量时的 {alone} 还大。"))
    return fig


def speed_step(crossover: float) -> dict:
    row = step_row(crossover)
    inner = v(R()["inputs"]["current_crossover"])
    return {
        "number": crossover,
        "value": both(lambda: hz(crossover)),
        "alt": both(lambda: T(
            f"Speed loop crossing at {hz(crossover)} round a current loop at {hz(inner)}: gain {gain_text(row)}, phase margin {margin_text(row)}; "
            f"when the load is taken off, the speed deviates by {peak_text(row)} at most and is back at a tenth of that after {return_text(row)}.",
            f"转速环在 {hz(crossover)} 处穿越，电流环在 {hz(inner)}：增益 {gain_text(row)}，相位裕度 {margin_text(row)}；"
            f"卸去负载后转速最多偏离 {peak_text(row)}，{return_text(row)} 后回落到其十分之一。")),
        "readouts": [
            {"label": both(lambda: T("Gain of the speed controller", "转速控制器增益")), "value": both(lambda: gain_text(row))},
            {"label": both(lambda: T("Phase margin", "相位裕度")), "value": both(lambda: margin_text(row))},
            {"label": both(lambda: T("Largest deviation of the speed", "转速的最大偏差")), "value": both(lambda: peak_text(row))},
        ],
    }


# ---- figure 5: the start under the current limit
def fig_start() -> Figure:
    s, plain = R()["start"], R()["start_without_anti_windup"]
    limit, link = v(R()["inputs"]["current_limit"]), v(R()["chopper"]["dc_link_voltage"])
    omega, run_up = v(s["speed_reference"]), v(s["run_up_time"])
    held, needed, above = v(plain["peak_speed"]), v(plain["voltage_held_by_the_limit"]), v(plain["time_above_reference"])
    trace, other = s["trace"], plain["trace"]
    end = v(plain["trace_end"])
    window = (-0.1, end)
    ticks = [0.0, 1.0, 2.0, 3.0]
    gap = (30.0 if narrow() else 20.0)
    high = 84.0
    fig = Figure(3 * high + 2 * gap + 30.0,
                 T("During the start the drive is a current source: the current sits at its limit and the speed climbs as the load allows",
                   "起动期间传动系统是一个电流源：电流停在限幅值上，转速按负载允许的速度上升"),
                 T("Speed in rad/s, armature current in A and armature voltage in V against time in s; the speed reference steps from standstill "
                   "to the rated speed at time zero; with clamping and, in green, without anti-windup (simulation)",
                   "转速（rad/s）、电枢电流（A）和电枢电压（V）随时间（s）的变化；零时刻转速给定由静止阶跃到额定转速；"
                   "有停止积分时的曲线，以及没有抗饱和时的曲线（绿色）；仿真结果"),
                 T(f"Three plots against time, over {end:.1f} s. With clamping the speed climbs from zero to {omega:.1f} rad/s in {run_up:.3f} s, "
                   f"more slowly towards the end, and stops at its reference without overshoot; the armature current jumps to the limit of "
                   f"{limit:.0f} A, stays there during the run-up and then falls to {v(s['end_current']):.1f} A; the armature voltage touches "
                   f"{link:.0f} V for an instant, then climbs with the speed to {v(s['voltage_at_end_of_run_up']):.0f} V and settles at "
                   f"{v(s['end_voltage']):.1f} V. A second set of curves, in green, is the start without anti-windup: the speed climbs on to "
                   f"{held:.1f} rad/s and stays above its reference for {above:.2f} s, the current stays at {limit:.0f} A for "
                   f"{v(plain['time_at_current_limit']):.2f} s, and the voltage climbs to {needed:.0f} V; then the current swings to minus "
                   f"{limit:.0f} A for a moment and the drive brakes down to its reference.",
                   f"三幅随时间变化的图，时间范围 {end:.1f} s。有停止积分时，转速在 {run_up:.3f} s 内从零升到 {omega:.1f} rad/s，越接近终点升得越慢，"
                   f"到达给定后没有超调；电枢电流跳到 {limit:.0f} A 的限幅值，在升速期间保持不变，随后降到 {v(s['end_current']):.1f} A；"
                   f"电枢电压瞬间触及 {link:.0f} V，然后随转速升到 {v(s['voltage_at_end_of_run_up']):.0f} V，最后稳定在 {v(s['end_voltage']):.1f} V。"
                   f"另一组绿色曲线是没有抗饱和的起动：转速一直升到 {held:.1f} rad/s，在给定之上停留 {above:.2f} s；电流在 {limit:.0f} A 上停留 "
                   f"{v(plain['time_at_current_limit']):.2f} s，电压升到 {needed:.0f} V；随后电流短暂摆到负 {limit:.0f} A，传动系统制动回到给定。"))
    lead = [(window[0], 0.0), (0.0, 0.0)]
    cut = lambda tr, name: [(t, y) for t, y in zip(tr["time"], tr[name]) if t <= end]
    speed = Plot(fig, 46, 12, 372, high, window, (0.0, 225.0))
    speed.grid([0.0, 50.0, 100.0, 150.0, 200.0], ["0", "", "100", "", unit("200", "rad/s")], zero=False)
    time_ticks(speed, ticks, "s", labels=False)
    speed.reference(omega)
    speed.curve(lead + cut(other, "speed"), "s3 thick")
    speed.curve(lead + cut(trace, "speed"), "s1 thick")
    middle = 0.5 * (run_up + v(plain["time_at_current_limit"]))
    speed.label(middle, held, num(held, 1, "rad/s"), "middle", 0.0, -units(6))
    speed.label(middle, omega, T(f"{above:.2f} s above the reference", f"高于给定 {above:.2f} s"), "middle", 0.0, size("small") * 1.3, "s secf")
    current = Plot(fig, 46, speed.y + speed.h + gap, 372, high, window, (-20.0, 20.0))
    current.grid([-limit, 0.0, limit], [num(-limit, 0), "0", unit(f"{limit:.0f}", "A")])
    time_ticks(current, ticks, "s", labels=False)
    current.reference(limit)
    current.reference(-limit)
    current.curve(lead + cut(other, "current"), "s3 thick")
    current.curve(lead + cut(trace, "current"), "s2 thick")
    current.label(middle, v(s["end_current"]), num(v(s["end_current"]), 1, "A"), "middle", 0.0, size("small") * 1.3)
    voltage = Plot(fig, 46, current.y + current.h + gap, 372, high, window, (0.0, 900.0))
    voltage.grid([0.0, 400.0, link], ["0", "400", unit(f"{link:.0f}", "V")], zero=False)
    time_ticks(voltage, ticks, "s")
    voltage.reference(link)
    voltage.curve(lead + cut(other, "voltage"), "s3 thick")
    voltage.curve(lead + cut(trace, "voltage"), "s4 thick")
    voltage.label(middle, needed, num(needed, 0, "V"), "middle", 0.0, -units(6))
    voltage.label(middle, v(s["end_voltage"]), num(v(s["end_voltage"]), 1, "V"), "middle", 0.0, size("small") * 1.3)
    for plot in (speed, current, voltage):
        fig.line(plot.px(run_up), plot.y, plot.px(run_up), plot.y + plot.h, "sec dash")
    speed.label(run_up, 30.0, num(run_up, 3, "s"), "start", units(5))
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("speed", "转速")), ("line", "s2", T("armature current", "电枢电流")), ("line", "s4", T("armature voltage", "电枢电压")),
                ("line", "s3", T("the same without anti-windup", "没有抗饱和时的同一个量")),
                ("dash", "sec", T("reference, limits, end of the run-up", "给定、限幅、升速结束"))])
    return fig


FIGURES = {
    "md07-loops": fig_loops,
    "md07-drive": fig_drive,
    "md07-current": fig_current,
    "md07-speed": fig_speed,
    "md07-start": fig_start,
}

INTERACTIVE = {
    "md07-speed": {
        "parameter": {"id": "speed-crossover", "kind": "range", "label": lambda: T("Crossover of the speed loop", "转速环的穿越频率")},
        "steps": lab.SPEED_CROSSOVERS, "default": lab.drive.SPEED_LOOP_CROSSOVER, "frame": fig_speed, "describe": speed_step,
    },
}
