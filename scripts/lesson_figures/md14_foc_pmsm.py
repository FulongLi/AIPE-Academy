"""Figures of the lesson field-oriented-control-of-pmsm (md14-*), drawn from labs/machines-and-drives/md_foc_pmsm.py.

Two block diagrams (the whole structure on one line; the two current loops with their decoupling as two channels),
one diagram of the drive (inverter, machine, position sensor, controller) and curves: the two currents after a step
of the torque reference without decoupling (md14-coupling, which can be stepped through the speed on the website),
the same step with decoupling, and the start from standstill under the current limit. Original drawings; nothing here
is traced or redrawn from a book, paper, datasheet or website. Every number is computed by the lab.
"""
from __future__ import annotations

import functools

import md_foc_pmsm as lab
from figure_tools import MINUS, BlockDiagram, Figure, Plot, Schematic, T, both, narrow, num, size, sym, unit, units, v

OUT = "assets/machines-and-drives/drives-and-control"
PREFIX = "md14-"
PLUS_MINUS = "\u00b1"
THETA = "\u03b8"
PSI = "\u03c8"
ARROW = "\u2192"


@functools.lru_cache(maxsize=None)
def R() -> dict:
    return lab.analyse(traces=True)


def line(factor: float = 1.45) -> float:
    return size("text") * factor


def rpm(speed: float) -> str:
    return f"{speed:.0f} rpm"


def time_ticks(plot: Plot, values: list, name: str, labels: bool = True) -> None:
    for x in values:
        plot.fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    if labels:
        plot.xticks(values, [f"{x:g}" + (f" {name}" if x == values[-1] else "") for x in values])


# ---- figure 1: the key picture
def fig_structure() -> Figure:
    limit = v(R()["inputs"]["current_limit"])
    fig = Figure(190.0, T("With the rotor angle the drive is the cascade of the DC drive: speed, then current, then voltage",
                          "有了转子角度，这套系统就是直流调速系统的级联：转速、电流、电压"),
                 T(f"Block diagram of field-oriented control; the reference of the q-axis current is held within {PLUS_MINUS}{limit:.1f} A peak",
                   f"磁场定向控制的框图；q 轴电流给定被限制在 {PLUS_MINUS}{limit:.1f} A（峰值）以内"),
                 T("A block diagram. On one line from left to right: the speed reference enters a summing junction, the error goes through the "
                   "speed PI controller and a limiter, whose output is the reference of the q-axis current. A second summing junction compares "
                   "the references with the two measured currents; a block with the two current PI controllers and the decoupling gives the two "
                   "voltage commands; a block turns them from dq into the three phase quantities with the rotor angle; the inverter with its "
                   "modulator applies them to the machine, whose output is the rotor angle and the speed. The currents return from the output of "
                   "the inverter through a block that turns them from the three phases into dq with the rotor angle, to the second junction; "
                   "rotor angle and speed return, one level lower, through the position sensor to the first. Notes say that the next figure "
                   "shows the same structure as hardware and the third the two current loops with their decoupling, and that the reference of "
                   "the d-axis current is zero.",
                   "一幅框图。从左到右排成一行：转速给定进入求和点，误差经过转速 PI 控制器和限幅器，限幅器的输出就是 q 轴电流给定。"
                   "第二个求和点把给定与测得的两个电流比较；一个方框里是两个电流 PI 控制器和解耦，它给出两个电压指令；"
                   "下一个方框用转子角度把它们从 dq 变换成三相量；逆变器及其调制器把电压加到电机上，电机的输出是转子角度和转速。"
                   "电流从逆变器的输出经过一个用转子角度把三相量变换到 dq 的方框，返回第二个求和点；"
                   "转子角度和转速在更低一层经过位置传感器返回第一个求和点。"
                   "图下的说明指出：下一幅图把同一结构画成硬件，第三幅图画出两个电流环及其解耦；d 轴电流的给定为零。"))
    bd = BlockDiagram(fig, y=70)
    bd.signal(sym("ω", "m,ref"))
    outer = bd.sum(below=MINUS)
    bd.block("PI", T("speed", "转速"))
    bd.block(glyph="saturation", sub=T("limit", "限幅"), accent=True)
    bd.signal(sym("i", "q,ref"))
    inner = bd.sum(below=MINUS)
    bd.block("2 × PI", T("d, q", "d、q"))
    bd.block("dq " + ARROW + " abc", T("with ", "用 ") + sym(THETA))
    inverter = bd.block(glyph="pwm", sub=T("inverter", "逆变器"))
    bd.block("PM", T("machine", "电机"))
    bd.signal(sym(THETA) + ", " + sym("ω", "m"))
    bd.feedback(to=inner, take=inverter, via=[("abc " + ARROW + " dq", T("with ", "用 ") + sym(THETA))])
    bd.feedback(to=outer, level=2, via=[(T("position", "位置"), T("sensor", "传感器"))])
    bd.draw()
    fig.note(T(f"The position sensor gives the rotor angle {THETA} and the speed; both transforms use that angle. The next figure shows the same "
               "structure as hardware, the third the two current loops with their decoupling.",
               f"位置传感器给出转子角度 {THETA} 和转速；两个变换都用这个角度。下一幅图把同一结构画成硬件，第三幅图画出两个电流环及其解耦。"))
    fig.note(T("The reference of the d-axis current is zero in this lesson.", "本课中 d 轴电流的给定为零。"))
    return fig


# ---- figure 2: the drive
def fig_drive() -> Figure:
    i = R()["inputs"]
    link, pairs = v(i["dc_link_voltage"]), i["pole_pairs"]
    fig = Figure(190.0 if not narrow() else 250.0,
                 T("The position sensor on the shaft tells the controller where the flux of the magnets points",
                   "轴上的位置传感器告诉控制器永磁体的磁链指向哪里"),
                 T(f"The permanent-magnet machine of the course drive on the inverter with its {link:.0f} V DC link; one line stands for the "
                   "three phases; all values assumed",
                   f"课程传动系统的永磁同步电机接在直流母线为 {link:.0f} V 的逆变器上；一条线代表三相；全部为假设值"),
                 T("A diagram. A block for the inverter at the top left is joined by one line, which stands for the three phases, to a machine "
                   "drawn as a circle. The shaft of the machine, a double line, leads to the left to a block for the position sensor and to the "
                   "right to a block for the fan. A block for the controller lies below; it names what the controller holds: the transform from the "
                   "three phases to dq, the PI controllers and the transform back. Three arrows show the signals: the phase currents from "
                   "the line down to the controller, the rotor angle from the position sensor down to the controller, and the switching signals "
                   f"from the controller up to the inverter. A note says that the electrical angle is {pairs} times the angle of the shaft.",
                   "一幅示意图。左上方的逆变器方框用一条代表三相的线接到画成圆的电机。电机的转轴（双线）向左通到位置传感器方框，向右通到风机方框。"
                   "下方是控制器方框，里面写明它包含的内容：三相到 dq 的变换、PI 控制器和反变换。三个箭头表示信号：相电流从连线向下进入控制器，转子角度从位置传感器向下进入控制器，开关信号从控制器向上进入逆变器。"
                   f"一行说明指出：电角度等于转轴角度的 {pairs} 倍。"))
    sch = Schematic(fig, y=20)
    sch.box(0, 0, 7, 4, [T("inverter", "逆变器"), f"{link:.0f} V"])
    machine = sch.part("machine", (18.5, 2), inside=("PM", "3~"))
    sch.wire((7, 2), (18.5, 2))
    sch.box(10.5, 3, 5, 2, [T("sensor", "传感器")])
    sch.shaft(machine, (15.5, 4))
    sch.box(21.5, 3, 4, 2, [T("fan", "风机")])
    sch.shaft(machine, (21.5, 4))
    sch.box(0, 9, 15.5, 3, [T("controller", "控制器"), "abc " + ARROW + " dq, PI, dq " + ARROW + " abc"])
    sch.arrow((8, 2.3), (8, 9), label=sym("i", "abc"), side="right", thick=False)
    sch.arrow((13, 5), (13, 9), label=sym(THETA), side="right", cls="s3", thick=False)
    sch.arrow((3.5, 9), (3.5, 4), label="PWM", side="right", cls="s4", thick=False)
    sch.draw()
    fig.note(T(f"The sensor measures the angle of the shaft; the machine has {pairs} pole pairs, so the electrical angle {THETA} is {pairs} times that angle.",
               f"传感器测量转轴的角度；电机有 {pairs} 对极，所以电角度 {THETA} 是这个角度的 {pairs} 倍。"))
    return fig


# ---- figure 3: the two current loops as two channels
def fig_loops() -> Figure:
    fig = Figure(215.0 if not narrow() else 250.0,
                 T("Each controller adds what the speed puts into its axis, so each sees a resistance and an inductance only",
                   "每个控制器都把转速带进本轴的那一项加回去，于是各自只看到一个电阻和一个电感"),
                 T("Block diagram of the two current loops: the d axis above, the q axis below; what the machine itself couples between the "
                   "axes is not drawn",
                   "两个电流环的框图：上面是 d 轴，下面是 q 轴；电机本身在两轴之间的耦合没有画出"),
                 T("A block diagram with two lines. On the upper line the reference of the d-axis current enters a summing junction, the error "
                   "goes through a PI controller, a second junction adds one term, and a block for the d axis of the machine, one over R plus "
                   "s times L d, gives the d-axis current, which returns above the line to the first junction. Into the second junction comes, "
                   "with a minus sign, omega times L q times the q-axis current from the lower line. The lower line is the same for the q axis, "
                   "with one over R plus s times L q; into its second junction comes, with a plus sign, omega times the sum of L d times the "
                   "d-axis current and the flux linkage psi, from the upper line. The q-axis current returns below its line.",
                   "一幅有上下两行的框图。上面一行：d 轴电流给定进入求和点，误差经过 PI 控制器，第二个求和点加上一项，"
                   "代表电机 d 轴的方框 1/(R + sL d) 给出 d 轴电流，它从这一行的上方返回第一个求和点。进入第二个求和点的是带负号的 ω 乘 L q 乘 q 轴电流，"
                   "来自下面一行。下面一行是 q 轴，结构相同，方框为 1/(R + sL q)；进入它第二个求和点的是带正号的 ω 乘以 L d 乘 d 轴电流与磁链 ψ 之和，"
                   "来自上面一行。q 轴电流从这一行的下方返回。"))
    d = BlockDiagram(fig, y=62)
    q = d.channel()
    d.signal(sym("i", "d,ref"))
    error_d = d.sum(above=MINUS)
    d.block("PI", sym("K", "p,d"))
    add_d = d.sum(below=MINUS)
    plant_d = d.block("1/(" + sym("R") + " + s" + sym("L", "d") + ")", T("d axis", "d 轴"))
    d.signal(sym("i", "d"))
    q.signal(sym("i", "q,ref"))
    error_q = q.sum(below=MINUS)
    q.block("PI", sym("K", "p,q"))
    add_q = q.sum(above="+")
    plant_q = q.block("1/(" + sym("R") + " + s" + sym("L", "q") + ")", T("q axis", "q 轴"))
    q.signal(sym("i", "q"))
    d.feedback(to=error_d, take=plant_d, level=0)
    q.feedback(to=error_q)
    d.link(plant_d, add_q, sym("ω") + "(" + sym("L", "d") + sym("i", "d") + " + " + sym(PSI) + ")")
    q.link(plant_q, add_d, sym("ω") + sym("L", "q") + sym("i", "q"))
    d.draw()
    fig.note(T(f"The term with {PSI} is the back-EMF. The machine couples the axes with the opposite signs; the added terms cancel that.",
               f"含 {PSI} 的一项是反电动势。电机本身以相反的符号把两轴耦合起来；加上去的这几项把它抵消。"))
    return fig


# ---- figures 4 (interactive) and 5: the torque step without and with decoupling
WINDOW = (-1.0, 12.0)        # ms
D_RANGE = (-0.5, 3.0)        # A: the d-axis current
Q_RANGE = (-0.5, 5.0)        # A: the q-axis current above its value before the step


def tall_plot() -> float:
    return 130.0 if narrow() else 84.0


def step_row(speed: float) -> dict:
    return next(row for row in R()["speeds"] if abs(v(row["speed"]) - speed) < 1e-9)


def coupled_text(row: dict) -> str:
    return num(v(row["coupling_voltage"]), 1, "V")


def d_text(row: dict) -> str:
    return num(v(row["i_d_deviation"]), 2, "A", sign=True)


def sag_text(row: dict) -> str:
    return num(v(row["i_q_sag"]), 2, "A")


def step_plots(fig: Figure, top_y: float, traces: list, step: float, tall: float) -> tuple[Plot, Plot]:
    """The two currents after the step: `traces` is a list of (trace, before, class d, class q), drawn in that order."""
    gap = size("small") * 2.6
    ticks = [0.0, 3.0, 6.0, 9.0, 12.0]
    upper = Plot(fig, 46, top_y, 372, tall, WINDOW, D_RANGE)
    upper.grid([0.0, 1.0, 2.0, 3.0], ["0", "1", "2", unit("3", "A")], zero=False)
    time_ticks(upper, ticks, "ms", labels=False)
    upper.reference(0.0)
    lower = Plot(fig, 46, upper.y + upper.h + gap, 372, tall, WINDOW, Q_RANGE)
    lower.grid([0.0, 2.0, step], ["0", "2", unit(num(step, 0), "A")], zero=False)
    time_ticks(lower, ticks, "ms")
    lower.steps([(WINDOW[0], 0.0), (0.0, step), (WINDOW[1], step)], "sec dash")
    for trace, before, cls_d, cls_q in traces:
        time = [t * 1e3 for t in trace["time"]]
        upper.curve([(WINDOW[0], 0.0)] + [(t, a) for t, a in zip(time, trace["i_d"]) if t <= WINDOW[1]], cls_d)
        lower.curve([(WINDOW[0], 0.0)] + [(t, a - before) for t, a in zip(time, trace["i_q"]) if t <= WINDOW[1]], cls_q)
    fig.text(6, upper.y - size("small") * 0.9, T("d-axis current", "d 轴电流"), "s secf")
    fig.text(6, lower.y - size("small") * 0.9, T("q-axis current above its value before the step", "q 轴电流相对阶跃前的增量"), "s secf")
    return upper, lower


def fig_coupling(speed: float = lab.TAUGHT_SPEED) -> Figure:
    row = step_row(speed)
    step = v(R()["torque_step"]["current_step"])
    torque = v(R()["torque_step"]["torque_step"])
    before, after = v(row["i_q_before"]), v(row["i_q_after"])
    top_y = 4 * line() + size("small") * 2.6
    tall = tall_plot()
    fig = Figure(top_y + 2 * tall + size("small") * 2.6 + size("small") * 2.2,
                 T("Without decoupling a step of torque disturbs the d-axis current, the more the faster the rotor turns",
                   "没有解耦时，转矩阶跃会扰动 d 轴电流，转子转得越快扰动越大"),
                 T(f"The two currents in A peak against time in ms when the torque reference steps up by {num(torque, 0, 'N m')} at time zero; the speed "
                   "is held; the back-EMF is still fed forward (simulation)",
                   f"零时刻转矩给定上跳 {num(torque, 0, 'N m')} 后两个电流（A，峰值）随时间（ms）的变化；转速保持不变；仍保留反电动势前馈（仿真）"),
                 T(f"Drawn for a speed of {rpm(speed)}. Lines of text give the voltage that the step of the q-axis current couples into the d axis, "
                   f"{coupled_text(row)}, the largest deviation of the d-axis current, {d_text(row)}, and the largest dip of the q-axis current below "
                   f"its reference after its first peak, {sag_text(row)}. Above, the d-axis current against time: its reference is zero, and after "
                   f"the step it {'stays at zero' if speed == 0.0 else 'rises and then decays slowly'}. Below, the q-axis current, which steps from "
                   f"{num(before, 1, 'A')} to {num(after, 1, 'A')}, drawn as its rise above the value before the step, with its reference dashed.",
                   f"图中转速为 {rpm(speed)}。文字给出 q 轴电流的阶跃耦合到 d 轴的电压 {coupled_text(row)}、d 轴电流的最大偏差 {d_text(row)}，"
                   f"以及 q 轴电流在第一个峰值之后跌到给定以下的最大幅度 {sag_text(row)}。上面是 d 轴电流随时间的变化：它的给定为零，"
                   f"阶跃之后它{'保持为零' if speed == 0.0 else '先上升再缓慢衰减'}。下面是 q 轴电流，由 {num(before, 1, 'A')} 阶跃到 {num(after, 1, 'A')}，"
                   "画的是它相对阶跃前的增量，虚线是给定。"),
                 fixed=True)
    fig.text(6, line(), T("Speed: ", "转速：") + rpm(speed))
    fig.text(6, 2 * line(), T("Coupled into the d axis: ", "耦合到 d 轴的电压：") + coupled_text(row))
    fig.text(6, 3 * line(), T("Largest d-axis current: ", "d 轴电流最大偏差：") + d_text(row))
    fig.text(6, 4 * line(), T("Largest dip of the q-axis current: ", "q 轴电流的最大跌落：") + sag_text(row))
    step_plots(fig, top_y, [(row["trace"], before, "s1 thick", "s2 thick")], step, tall)
    return fig


def coupling_step(speed: float) -> dict:
    row = step_row(speed)
    return {
        "number": speed,
        "value": both(lambda: rpm(speed)),
        "alt": both(lambda: T(
            f"A step of the torque reference at {rpm(speed)} without decoupling: it couples {coupled_text(row)} into the d axis, the d-axis "
            f"current deviates by {d_text(row)} at most, and after its first peak the q-axis current dips below its reference by {sag_text(row)} at most.",
            f"在 {rpm(speed)} 下、没有解耦时的转矩给定阶跃：耦合到 d 轴的电压为 {coupled_text(row)}，d 轴电流最多偏离 {d_text(row)}，"
            f"q 轴电流在第一个峰值之后最多跌到给定以下 {sag_text(row)}。")),
        "readouts": [
            {"label": both(lambda: T("Voltage coupled into the d axis", "耦合到 d 轴的电压")), "value": both(lambda: coupled_text(row))},
            {"label": both(lambda: T("Largest deviation of the d-axis current", "d 轴电流的最大偏差")), "value": both(lambda: d_text(row))},
            {"label": both(lambda: T("Largest dip of the q-axis current", "q 轴电流的最大跌落")), "value": both(lambda: sag_text(row))},
        ],
    }


def fig_decoupled() -> Figure:
    with_, without = R()["torque_step"], R()["torque_step_without_decoupling"]
    speed, step = v(with_["speed"]), v(with_["current_step"])
    before = v(with_["i_q_before"])
    held = v(with_["time_at_voltage_limit"]) * 1e3
    top_y = size("small") * 2.4
    fig = Figure(top_y + 2 * tall_plot() + size("small") * 2.6 + size("small") * 2.2,
                 T("With decoupling the d-axis current is disturbed for a millisecond, not for tens of milliseconds",
                   "有了解耦，d 轴电流只被扰动一毫秒左右，而不是几十毫秒"),
                 T(f"The step of the torque reference at {rpm(speed)}, with decoupling and, thin, without: the two currents in A peak against time in ms; "
                   "the speed is held (simulation)",
                   f"{rpm(speed)} 下的转矩给定阶跃，有解耦（粗线）和没有解耦（细线）：两个电流（A，峰值）随时间（ms）的变化；转速保持不变（仿真）"),
                 T(f"Two plots against time for the step at {rpm(speed)}. Above, the d-axis current: with decoupling it rises to "
                   f"{num(v(with_['i_d_deviation']), 2, 'A')} and is back at zero after about a millisecond; without decoupling, drawn thin, it rises to "
                   f"{num(v(without['i_d_deviation']), 2, 'A')} and is still at {num(v(without['i_d_at_end_of_window']), 2, 'A')} at the end of the plot. "
                   f"Below, the q-axis current above its value before the step: with decoupling it reaches its reference of {num(step, 0, 'A')} within a "
                   "millisecond and stays there; without decoupling it stays below the reference and creeps up to it.",
                   f"{rpm(speed)} 下阶跃的两幅时间曲线图。上面是 d 轴电流：有解耦时升到 {num(v(with_['i_d_deviation']), 2, 'A')}，约一毫秒后回到零；"
                   f"没有解耦时（细线）升到 {num(v(without['i_d_deviation']), 2, 'A')}，到图的右端仍有 {num(v(without['i_d_at_end_of_window']), 2, 'A')}。"
                   f"下面是 q 轴电流相对阶跃前的增量：有解耦时在一毫秒内到达 {num(step, 0, 'A')} 的给定并保持；没有解耦时停在给定以下，缓慢地向它靠近。"))
    upper, lower = step_plots(fig, top_y, [(without["trace"], before, "s1 thin", "s2 thin"), (with_["trace"], before, "s1 thick", "s2 thick")], step, tall_plot())
    # Each peak carries a dot and its value beside the dot: to the right of the lower peak, above the upper one.
    for run, cls, dx, dy in ((with_, "s1f", units(7), size("small") * 0.35), (without, "s1f", units(5), -size("small") * 0.6)):
        at_ms = 1e3 * v(run["time_of_i_d_deviation"])
        upper.marker(at_ms, v(run["i_d_deviation"]), cls)
        upper.label(at_ms, v(run["i_d_deviation"]), num(v(run["i_d_deviation"]), 2, "A"), "start", dx, dy)
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("d axis", "d 轴")), ("line", "s2", T("q axis", "q 轴")), ("dash", "sec", T("references", "给定"))])
    fig.note(T(f"Thick: with decoupling. Thin: without. For {num(held, 1, 'ms')} the command is longer than the inverter's limit and is scaled back.",
               f"粗线：有解耦。细线：没有解耦。有 {num(held, 1, 'ms')} 的时间指令超出逆变器的电压限值，被按比例缩回。"))
    return fig


# ---- figure 6: the start under the current limit
def fig_start() -> Figure:
    s = R()["start"]
    limit, ceiling = v(s["current_limit"]), v(s["voltage_limit"])
    speed, run_up = v(s["speed_reference_rpm"]), v(s["run_up_time"])
    trace = s["trace"]
    end = 0.2
    window = (-0.006, end)
    ticks = [0.0, 0.05, 0.1, 0.15, 0.2]
    gap = (30.0 if narrow() else 20.0)
    high = 110.0 if narrow() else 78.0
    fig = Figure(3 * high + 2 * gap + 30.0,
                 T("During the start the q-axis current sits at its limit and the voltage climbs with the speed, inside what the inverter has",
                   "起动期间 q 轴电流停在限幅值上，电压随转速上升，始终在逆变器能给出的范围以内"),
                 T("Speed in rpm, the two currents in A peak and the length of the voltage vector in V peak against time in s; the speed reference "
                   "steps from standstill to the rated speed at time zero (simulation)",
                   "转速（rpm）、两个电流（A，峰值）和电压矢量的长度（V，峰值）随时间（s）的变化；零时刻转速给定由静止阶跃到额定转速（仿真）"),
                 T(f"Three plots against time. The speed climbs from zero towards {speed:.0f} rpm; the current reference leaves its limit after "
                   f"{run_up:.3f} s, and the speed then closes in on its reference without overshoot. The q-axis current jumps to the limit of "
                   f"{limit:.1f} A, stays there during the run-up and then falls to {v(s['end_i_q']):.1f} A; the d-axis current stays at zero. "
                   f"The voltage touches the limit of {ceiling:.1f} V at the first instant, then climbs with the speed to "
                   f"{v(s['voltage_at_end_of_run_up']):.0f} V and settles at {v(s['end_voltage']):.1f} V.",
                   f"三幅随时间变化的图。转速从零升向 {speed:.0f} rpm；电流给定在 {run_up:.3f} s 后离开限幅值，此后转速无超调地靠近给定。"
                   f"q 轴电流跳到 {limit:.1f} A 的限幅值，在升速期间保持不变，随后降到 {v(s['end_i_q']):.1f} A；d 轴电流保持为零。"
                   f"电压在最初一瞬间触及 {ceiling:.1f} V 的限值，然后随转速升到 {v(s['voltage_at_end_of_run_up']):.0f} V，最后稳定在 {v(s['end_voltage']):.1f} V。"))
    lead = [(window[0], 0.0), (0.0, 0.0)]
    cut = lambda name, scale=1.0: [(t, y * scale) for t, y in zip(trace["time"], trace[name]) if t <= end]
    top = Plot(fig, 46, 12, 372, high, window, (0.0, 3600.0))
    top.grid([0.0, 1000.0, 2000.0, 3000.0], ["0", "1000", "2000", unit("3000", "rpm")], zero=False)
    time_ticks(top, ticks, "s", labels=False)
    top.reference(speed)
    top.curve(lead + cut("speed", 30.0 / 3.141592653589793), "s3 thick")
    current = Plot(fig, 46, top.y + top.h + gap, 372, high, window, (-2.0, 27.0))
    current.grid([0.0, 10.0, limit], ["0", "10", unit(num(limit, 1), "A")], zero=False)
    time_ticks(current, ticks, "s", labels=False)
    current.reference(limit)
    current.curve(lead + cut("i_d"), "s1 thick")
    current.curve(lead + cut("i_q"), "s2 thick")
    current.label(end, v(s["end_i_q"]), num(v(s["end_i_q"]), 1, "A"), "end", -units(4), size("small") * 1.3)
    voltage = Plot(fig, 46, current.y + current.h + gap, 372, high, window, (0.0, 520.0))
    voltage.grid([0.0, 200.0, ceiling], ["0", "200", unit(num(ceiling, 1), "V")], zero=False)
    time_ticks(voltage, ticks, "s")
    voltage.reference(ceiling)
    voltage.curve(lead + cut("voltage"), "s4 thick")
    voltage.label(end, v(s["end_voltage"]), num(v(s["end_voltage"]), 1, "V"), "end", -units(4), size("small") * 1.3)
    for plot in (top, current, voltage):
        fig.line(plot.px(run_up), plot.y, plot.px(run_up), plot.y + plot.h, "sec dash")
    top.label(run_up, 600.0, num(run_up, 3, "s"), "start", units(5))
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s3", T("speed", "转速")), ("line", "s2", T("q-axis current", "q 轴电流")), ("line", "s1", T("d-axis current", "d 轴电流")),
                ("line", "s4", T("voltage", "电压")), ("dash", "sec", T("reference, limits, end of the run-up", "给定、限幅、升速结束"))])
    return fig


FIGURES = {
    "md14-structure": fig_structure,
    "md14-drive": fig_drive,
    "md14-loops": fig_loops,
    "md14-coupling": fig_coupling,
    "md14-decoupled": fig_decoupled,
    "md14-start": fig_start,
}

INTERACTIVE = {
    "md14-coupling": {
        "parameter": {"id": "speed", "kind": "range", "label": lambda: T("Speed at which the torque step arrives", "转矩阶跃到来时的转速")},
        "steps": lab.STEP_SPEEDS, "default": lab.TAUGHT_SPEED, "frame": fig_coupling, "describe": coupling_step,
    },
}
