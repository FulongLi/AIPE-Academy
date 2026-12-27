"""Figures of the lesson dc-machine-model-and-torque-speed-curve (md05-*), drawn from labs/machines-and-drives/md_dc_machine.py.

One circuit (the armature circuit of the DC machine of the course drive with its fan) and plots with one orientation,
torque against speed: the whole torque-speed line with its two ends, the line against the fan load at the armature
voltages of nine steps (md05-voltage, which can be stepped through on the website), the line at three fields, and current and
speed against time when the full voltage is switched on at standstill. Original drawings: nothing here is traced or
redrawn from a book, paper, datasheet or website. Every number is computed by the lab.
"""
from __future__ import annotations

import functools
import math

import md_dc_machine as lab
from figure_tools import MINUS, OMEGA, Figure, Plot, Schematic, T, both, narrow, num, size, sym, unit, units, v
from figure_style import text_width

OUT = "assets/machines-and-drives/dc-and-ac-machines"
PREFIX = "md05-"
DEFAULT_VOLTAGE = lab.VOLTAGES[-1]          # the plain figure is drawn at the rated voltage
FIELD_COLOURS = ("s1", "s3", "s4")          # one colour for each field of md05-field; s2 is the load in every figure


@functools.lru_cache(maxsize=None)
def R(field: float = 1.0) -> dict:
    return lab.analyse(field=field)


def line(factor: float = 1.5) -> float:
    return size("text") * factor


def tall() -> float:
    """Height of a plot: the narrow edition is shown smaller, so its plots are drawn taller."""
    return 190.0 if narrow() else 150.0


def rpm(value: float) -> str:
    return num(value + 0.0, 0, "rpm")


def amps(value: float, digits: int = 1) -> str:
    return num(value + 0.0, digits, "A")


def newton_metres(value: float, digits: int = 1) -> str:
    return num(value + 0.0, digits, "N m")


def percent(share: float) -> str:
    return num(100.0 * share, 0, "%")


def speed_ticks(plot: Plot, values: list, labels: list) -> None:
    for x in values:
        plot.fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    plot.xticks(values, labels)


def clipped_line(plot: Plot, no_load_rpm: float, stall_torque: float, cls: str) -> None:
    """The torque-speed line inside the plot: torque = stall torque times (1 - speed / no-load speed)."""
    torque = lambda x: stall_torque * (1.0 - x / no_load_rpm)
    speed = lambda t: no_load_rpm * (1.0 - t / stall_torque)
    x0 = max(plot.xr[0], speed(plot.yr[1]))
    x1 = min(plot.xr[1], speed(plot.yr[0]))
    if x1 > x0:
        plot.curve([(x0, torque(x0)), (x1, torque(x1))], cls)


def load_curve(top_rpm: float, top_torque: float) -> list:
    """The fan load, friction included, against the speed in rpm, as far as it stays inside the plot."""
    points = []
    for k in range(0, 241):
        x = top_rpm * k / 240.0
        torque = lab.load_torque(x * math.pi / 30.0)
        if torque > top_torque:
            break
        points.append((x, torque))
    return points


# ---- figure 1: the key picture, the armature circuit
def fig_circuit() -> Figure:
    d = R()
    m, r = d["machine"], d["rated"]
    fig = Figure(250.0, T("The armature is a resistance and an inductance in series with the back-EMF; the shaft carries the torque to the load",
                          "电枢是电阻、电感与反电动势的串联；转轴把转矩传给负载"),
                 T("The armature circuit of the DC machine of the course drive with its fan; all values assumed",
                   "课程传动系统直流电机的电枢回路及其风机负载；全部为假设值"),
                 T(f"A circuit: a DC source at the left, a resistor of {v(m['resistance']):.1f} ohms and an inductor of {1e3 * v(m['inductance']):.0f} mH in the upper "
                   f"line, and at the right the armature of a DC machine, drawn as a circle with two brushes, which closes the loop through the lower "
                   f"line. An arrow shows the current into the upper brush and an arrow beside the machine the back-EMF. A shaft, drawn as a double "
                   f"line, joins the machine to a block for the fan. Lines of text below give the equation of the circuit and its rated point: "
                   f"{v(r['voltage']):.0f} V is {v(r['resistive_drop']):.0f} V across the resistance plus {v(r['emf']):.0f} V of back-EMF.",
                   f"一幅电路图：左侧是直流电源，上面的线路中串有 {v(m['resistance']):.1f} Ω 的电阻和 {1e3 * v(m['inductance']):.0f} mH 的电感，"
                   f"右侧是直流电机的电枢，画成带两个电刷的圆，经下面的线路闭合回路。一个箭头表示流入上电刷的电流，电机旁的箭头表示反电动势。"
                   f"画成双线的转轴把电机与代表风机的方框连在一起。下方的文字给出回路方程和额定点："
                   f"{v(r['voltage']):.0f} V 等于电阻上的 {v(r['resistive_drop']):.0f} V 加上 {v(r['emf']):.0f} V 的反电动势。"))
    sch = Schematic(fig, y=20)
    source = sch.part("source_dc", (2, 5), label=sym("v"), side="left")
    resistor = sch.part("resistor", (7, 1), "left", label=sym("R"))
    coil = sch.part("inductor", (13, 1), "left", label=sym("L"))
    machine = sch.part("machine_dc", (19, 5), inside="M")
    sch.wire(source.pin("p"), (2, 1), resistor.pin("a"))
    sch.wire(resistor.pin("b"), coil.pin("a"))
    sch.wire(coil.pin("b"), (19, 1), machine.pin("a"))
    sch.wire(machine.pin("b"), (19, 9), (2, 9), source.pin("n"))
    sch.arrow((3, 0), (5, 0), label=sym("i"), side="above")
    sch.measure(machine.pin("b"), machine.pin("a"), sym("e") + " = " + sym("k") + sym("ω"), side="left", offset=(-3.0, 0.0))
    sch.box(25, 4, 5, 2, [T("fan", "风机")])
    sch.shaft(machine, (25, 5), label=sym("T") + " = " + sym("k") + sym("i"))
    sch.draw()
    y = fig.bottom + line(1.7)
    rows = [(T("Armature circuit: ", "电枢回路："), sym("v") + " = " + sym("R") + sym("i") + " + " + sym("L") + " d" + sym("i") + "/d" + sym("t") + " + " + sym("k") + sym("ω")),
            (T("Rated point: ", "额定点："), f"{v(r['voltage']):.0f} V = {v(r['resistive_drop']):.0f} V + {v(r['emf']):.0f} V")]
    for head, tail in rows:
        if narrow():
            fig.text(6, y, head, "", raw=True)
            y += line(1.4)
            fig.text(14, y, tail, "", raw=True)
        else:
            fig.text(6, y, head + tail, "", raw=True)
        y += line(1.6)
    fig.note(T(f"{"R"} = {v(m['resistance']):.1f} {OMEGA}, {"L"} = {1e3 * v(m['inductance']):.0f} mH, {"k"} = {v(m['constant']):.1f} V s/rad. In steady state the current does not change and the inductance drops no voltage.",
               f"{"R"} = {v(m['resistance']):.1f} {OMEGA}，{"L"} = {1e3 * v(m['inductance']):.0f} mH，{"k"} = {v(m['constant']):.1f} V s/rad。稳态时电流不变，电感上没有电压。"))
    return fig


# ---- figure 2: the whole line and its two ends
def fig_line() -> Figure:
    d = R()
    ends, r = d["line"], d["rated"]
    no_load, stall, stall_current = v(ends["no_load_speed_rpm"]), v(ends["stall_torque"]), v(ends["stall_current"])
    rated_speed, rated_torque = v(r["speed_rpm"]), v(r["torque"])
    fig = Figure(tall() + 40.0, T("At a fixed voltage the torque falls in a straight line with the speed; the rated current uses only its lowest part",
                                  "电压不变时，转矩随转速沿一条直线下降；额定电流只用到它最下面的一小段"),
                 T(f"Air-gap torque in N m against the speed in rpm at {v(r['voltage']):.0f} V and rated field",
                   f"电枢电压 {v(r['voltage']):.0f} V、额定励磁下，气隙转矩（N m）随转速（rpm）的变化"),
                 T(f"A straight line that falls from {newton_metres(stall, 0)} at standstill, where the current is {amps(stall_current, 0)}, to zero at the "
                   f"no-load speed of {rpm(no_load)}, each end marked by a dot; the no-load dot is named on the speed axis. A third dot near the "
                   f"lower end, named by a label above the line, marks the rated point: {newton_metres(rated_torque)} at {rpm(rated_speed)} "
                   f"and {amps(v(r['current']), 0)}. A dashed line at the rated torque shows how little of the line lies below it.",
                   f"一条直线：从堵转时的 {newton_metres(stall, 0)}（此时电流为 {amps(stall_current, 0)}）下降到空载转速 {rpm(no_load)} 处的零，"
                   f"两端各有一个圆点；空载点的名称标在转速轴上。靠近下端的第三个圆点是额定点，名称标在直线上方："
                   f"{rpm(rated_speed)}、{newton_metres(rated_torque)}、{amps(v(r['current']), 0)}。"
                   f"额定转矩处的虚线表明，直线上只有很小一段在它下面。"))
    plot = Plot(fig, 46, 14, 372, tall(), (0.0, no_load * 1.1), (0.0, stall * 1.12))
    plot.grid([0.0, stall / 2.0, stall], ["0", num(stall / 2.0, 0), unit(num(stall, 0), "N m")])
    speed_ticks(plot, [0.0, 500.0, 1000.0, no_load], ["0", "500", "" if narrow() else "1000", T("no load: ", "空载：") + rpm(no_load)])
    plot.reference(rated_torque)
    plot.curve([(0.0, stall), (no_load, 0.0)], "s1 thick")
    plot.marker(0.0, stall, "s1f")
    plot.marker(no_load, 0.0, "s1f")
    plot.marker(rated_speed, rated_torque, "s1f")
    plot.label(0.0, stall, T("standstill: ", "堵转：") + amps(stall_current, 0), "start", units(12), size("small") * 0.35)
    # The rated point is named above the line, at the right edge, and joined to its dot by a leader.
    name = T("rated: ", "额定：") + rpm(rated_speed) + T(", ", "，") + amps(v(r["current"]), 0)
    right = plot.x + plot.w
    left = right - text_width(name, "small")
    on_line = plot.py(stall * (1.0 - (left - plot.x) / (plot.px(no_load) - plot.x)))
    base = on_line - size("small") * 1.1
    fig.text(right, base, name, "s", "end", raw=True)
    fig.line(plot.px(rated_speed) + units(2.5), plot.py(rated_torque) - units(4), plot.px(rated_speed) + units(9), base + size("small") * 0.45, "sec thin")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("torque of the machine", "电机的转矩")), ("dash", "sec", T(f"rated: {newton_metres(rated_torque)} at {amps(v(r['current']), 0)}", f"额定：{amps(v(r['current']), 0)} 时 {newton_metres(rated_torque)}"))])
    drop, share, slow = rpm(v(r["speed_drop_from_no_load_rpm"])), percent(v(r["speed_drop_share_of_no_load_speed"])), f"{v(r['speed_drop_from_no_load']):.0f} rad/s"
    fig.note(T(f"From no load to the rated current the speed falls by {drop}, {share} ({slow}), from {rpm(no_load)} to {rpm(rated_speed)}.",
               f"从空载到额定电流，转速下降 {drop}，即 {share}，合 {slow}，从 {rpm(no_load)} 降到 {rpm(rated_speed)}。"))
    return fig


# ---- figure 3 (interactive): the armature voltage moves the line, and the operating point with it
def voltage_row(voltage: float) -> dict:
    return next(row for row in R()["against_voltage"] if abs(v(row["voltage"]) - voltage) < 1e-9)


def volts(value: float) -> str:
    return num(value + 0.0, 0, "V")


def fig_voltage(voltage: float = DEFAULT_VOLTAGE) -> Figure:
    d, row = R(), voltage_row(voltage)
    rated_torque = v(d["rated"]["torque"])
    top_speed = v(d["against_voltage"][-1]["no_load_speed_rpm"])
    speed, current, torque = v(row["speed_rpm"]), v(row["current"]), v(row["torque"])
    plot_top = 4 * line() + size("small") * 1.6
    lowest, highest = volts(v(d["against_voltage"][1]["voltage"])), volts(v(d["against_voltage"][-1]["voltage"]))
    fig = Figure(plot_top + tall() + size("small") * 2.2,
                 T("The armature voltage moves the line sideways without turning it; the operating point follows along the load",
                   "电枢电压使直线左右平移而不改变斜率；工作点沿着负载曲线移动"),
                 T(f"Air-gap torque in N m against the speed in rpm: the line of the machine at eight armature voltages from {lowest} to {highest}, and the fan load with its friction; at 0 V the machine is at rest",
                   f"气隙转矩（N m）随转速（rpm）的变化：{lowest} 到 {highest} 八个电枢电压下电机的直线，以及含摩擦的风机负载；0 V 时电机静止"),
                 T(f"Drawn at an armature voltage of {volts(voltage)}. Eight steep parallel lines, one for each voltage from {lowest} to {highest} in steps of "
                   f"{lowest}, each falling to zero torque at its no-load speed. The fan load rises with the square of the speed from its friction torque. "
                   + (f"The line of {volts(voltage)} is drawn thick and reaches zero at {rpm(v(row['no_load_speed_rpm']))}. A dot marks where it meets "
                      f"the load: {rpm(speed)}, {amps(current)} and {newton_metres(torque)}."
                      if voltage > 0.0 else
                      f"None of the eight is drawn thick: at 0 V the machine has no torque at rest, so its line is only a short thick stub that falls "
                      f"from the origin, and a dot at the origin marks the machine at rest: {rpm(speed)}, {amps(current)} and {newton_metres(torque)}.")
                   + f" A dashed line marks the rated torque of {newton_metres(rated_torque)}.",
                   f"图中电枢电压为 {volts(voltage)}。八条陡峭的平行直线分别对应 {lowest} 到 {highest}、每 {lowest} 一档的电压，各自在其空载转速处降到零转矩。"
                   f"风机负载从摩擦转矩起随转速的平方上升。"
                   + (f"{volts(voltage)} 的直线加粗，在 {rpm(v(row['no_load_speed_rpm']))} 处为零。圆点标出它与负载曲线的交点：{rpm(speed)}、{amps(current)}、{newton_metres(torque)}。"
                      if voltage > 0.0 else
                      f"八条直线都没有加粗：0 V 时电机静止时没有转矩，它的直线只是从原点向下的一小段粗线，原点处的圆点表示电机静止：{rpm(speed)}、{amps(current)}、{newton_metres(torque)}。")
                   + f"虚线标出额定转矩 {newton_metres(rated_torque)}。"),
                 fixed=True)
    x, y = 8.0, line()
    fig.text(x, y, T("Armature voltage: ", "电枢电压：") + volts(voltage))
    fig.text(x, y + line(), T("Speed: ", "转速：") + rpm(speed))
    fig.text(x, y + 2 * line(), T("Current: ", "电流：") + amps(current))
    fig.text(x, y + 3 * line(), T("Torque: ", "转矩：") + newton_metres(torque))
    plot = Plot(fig, 46, plot_top, 372, tall(), (0.0, top_speed * 1.07), (-6.0, rated_torque * 1.3))
    plot.grid([0.0, rated_torque / 2.0, rated_torque], ["0", num(rated_torque / 2.0, 1), unit(num(rated_torque, 1), "N m")])
    speed_ticks(plot, [0.0, 500.0, 1000.0, 1500.0], ["0", "500", "1000", "1500 rpm"])
    fig.line(plot.x, plot.py(rated_torque), plot.x + plot.w, plot.py(rated_torque), "sec dash")
    for other in d["against_voltage"]:
        if v(other["voltage"]) != voltage and v(other["voltage"]) > 0.0:
            clipped_line(plot, v(other["no_load_speed_rpm"]), v(other["stall_torque"]), "sec thin")
    plot.curve(load_curve(plot.xr[1], plot.yr[1]), "s2 thick")
    if voltage > 0.0:
        clipped_line(plot, v(row["no_load_speed_rpm"]), v(row["stall_torque"]), "s1 thick")
    else:                                   # no voltage: the machine has no torque at rest, and a braking torque above it
        plot.curve([(0.0, 0.0), (plot.xr[0] + (plot.xr[1] - plot.xr[0]) * 0.012, plot.yr[0])], "s1 thick")
    plot.marker(speed, torque, "s1f")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("machine at this voltage", "该电压下的电机")), ("line", "s2", T("fan load", "风机负载")),
                ("dash", "sec", T("rated torque", "额定转矩"))])
    return fig


def voltage_step(voltage: float) -> dict:
    row = voltage_row(voltage)
    speed, current, torque = v(row["speed_rpm"]), v(row["current"]), v(row["torque"])
    return {
        "number": voltage,
        "value": both(lambda: volts(voltage)),
        "alt": both(lambda: T(
            f"At an armature voltage of {volts(voltage)} the line of the machine reaches zero torque at {rpm(v(row['no_load_speed_rpm']))}. "
            + (f"It meets the fan load at {rpm(speed)}, where the machine draws {amps(current)} and gives {newton_metres(torque)}."
               if row["runs"] else "The machine has no torque and stays at standstill: 0 rpm, 0.0 A and 0.0 N m."),
            f"电枢电压为 {volts(voltage)} 时，电机的直线在 {rpm(v(row['no_load_speed_rpm']))} 处降到零转矩。"
            + (f"它与风机负载曲线相交于 {rpm(speed)}，此时电机电流为 {amps(current)}，转矩为 {newton_metres(torque)}。"
               if row["runs"] else "电机没有转矩，保持静止：0 rpm、0.0 A、0.0 N m。"))),
        "readouts": [
            {"label": both(lambda: T("Speed", "转速")), "value": both(lambda: rpm(speed))},
            {"label": both(lambda: T("Armature current", "电枢电流")), "value": both(lambda: amps(current))},
            {"label": both(lambda: T("Air-gap torque", "气隙转矩")), "value": both(lambda: newton_metres(torque))},
        ],
    }


# ---- figure 4: the field
def fig_field() -> Figure:
    rows = R()["against_field"]
    current = v(R()["rated"]["current"])
    top_speed = max(v(row["no_load_speed_rpm"]) for row in rows) * 1.06
    top_torque = max(v(row["torque"]) for row in rows) * 1.3
    fig = Figure(tall() + 40.0, T("A weaker field raises the no-load speed and makes the line flatter: more speed, less torque for each ampere",
                                  "励磁减弱时空载转速升高，直线变平：转速更高，而每安培的转矩更小"),
                 T(f"Air-gap torque in N m against the speed in rpm at {v(rows[0]['voltage']):.0f} V and three fields; the fan load with its friction",
                   f"电枢电压 {v(rows[0]['voltage']):.0f} V、三种励磁下，气隙转矩（N m）随转速（rpm）的变化；含摩擦的风机负载"),
                 T("Three lines of the machine at the same armature voltage, for " + ", ".join(percent(v(row["field_share"])) for row in rows)
                   + " of the rated field. They reach zero torque at " + ", ".join(rpm(v(row["no_load_speed_rpm"])) for row in rows)
                   + ", and each is flatter than the one before. The fan load rises with the square of the speed. Dots mark where each line meets it, at "
                   + ", ".join(f"{rpm(v(row['speed_rpm']))} and {amps(v(row['current']))}" for row in rows)
                   + f". The rated current is {amps(current, 0)}: with a weaker field this fan asks for more than that.",
                   "同一电枢电压下电机的三条直线，励磁分别为额定值的 " + "、".join(percent(v(row["field_share"])) for row in rows)
                   + "。它们分别在 " + "、".join(rpm(v(row["no_load_speed_rpm"])) for row in rows)
                   + " 处降到零转矩，一条比一条平。风机负载随转速的平方上升。圆点标出各直线与负载曲线的交点："
                   + "；".join(f"{rpm(v(row['speed_rpm']))}、{amps(v(row['current']))}" for row in rows)
                   + f"。额定电流为 {amps(current, 0)}：励磁减弱后，这台风机要求的电流超过了它。"))
    plot = Plot(fig, 46, 14, 372, tall(), (0.0, top_speed), (0.0, top_torque))
    marks = [0.0, 20.0, 40.0, 60.0, 80.0]
    plot.grid(marks, ["0", "20", "40", "60", unit("80", "N m")])
    speed_ticks(plot, [0.0, 1000.0, 2000.0], ["0", "1000", "2000 rpm"])
    plot.curve(load_curve(top_speed, top_torque), "s2 thick")
    for row, colour in zip(rows, FIELD_COLOURS):
        clipped_line(plot, v(row["no_load_speed_rpm"]), v(row["stall_torque"]), colour + " thick")
    for row, colour in zip(rows, FIELD_COLOURS):
        plot.marker(v(row["speed_rpm"]), v(row["torque"]), colour + "f")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", colour, T(f"field {percent(v(row['field_share']))}: {amps(v(row['current']))}", f"励磁 {percent(v(row['field_share']))}：{amps(v(row['current']))}"))
                for row, colour in zip(rows, FIELD_COLOURS)] + [("line", "s2", T("fan load", "风机负载"))])
    fig.note(T(f"Dots: where the machine meets the load; the legend gives its current there. The rated current is {amps(current, 0)}.",
               f"圆点：电机与负载的交点，图例给出该点的电流。额定电流为 {amps(current, 0)}。"))
    return fig


# ---- figure 5: the full voltage switched on at standstill
def fig_start() -> Figure:
    d = R()
    s, m, ends, r = d["start"], d["machine"], d["line"], d["rated"]
    trace = s["trace"]
    stall, peak, final = v(ends["stall_current"]), v(s["peak_current"]), v(s["final_speed_rpm"])
    fastest = v(s["largest_speed_rpm"])
    span = 1e3 * v(s["duration"])
    height = 118.0 if narrow() else 100.0
    gap = 34.0 if narrow() else 26.0
    fig = Figure(14.0 + 2 * height + gap + 30.0,
                 T(f"Switched on at rest, the armature draws {peak / v(r['current']):.1f} times its rated current while the back-EMF is still small",
                   f"从静止直接合闸，反电动势还很小，电枢电流达到额定值的 {peak / v(r['current']):.1f} 倍"),
                 T(f"Simulated start at {v(s['voltage']):.0f} V on the fan load. Above: armature current in A. Below: speed in rpm. Both against time in ms",
                   f"带风机负载、电枢电压 {v(s['voltage']):.0f} V 的直接起动仿真。上：电枢电流（A）。下：转速（rpm）。横轴为时间（ms）"),
                 T(f"Two curves over {span:.0f} ms. Above, the armature current: it rises steeply, peaks at {amps(peak, 0)} after {1e3 * v(s['peak_time']):.0f} ms "
                   f"where the back-EMF is {volts(v(s['emf_at_peak_current']))}, and falls back to {amps(v(s['final_current']))}. Dashed lines mark the standstill current of {amps(stall, 0)}, which it does not "
                   f"reach, and the rated current of {amps(v(r['current']), 0)}. Below, the speed: it rises to {rpm(fastest)}, slightly above the final "
                   f"{rpm(final)}, and settles there. A note gives the electrical time constant of {1e3 * v(m['electrical_time_constant']):.1f} ms and "
                   f"the mechanical time constant of {1e3 * v(m['mechanical_time_constant']):.1f} ms.",
                   f"{span:.0f} ms 内的两条曲线。上面是电枢电流：迅速上升，{1e3 * v(s['peak_time']):.0f} ms 后达到峰值 {amps(peak, 0)}（此时反电动势为 {volts(v(s['emf_at_peak_current']))}），随后回落到 {amps(v(s['final_current']))}。"
                   f"虚线分别标出它没有达到的堵转电流 {amps(stall, 0)} 和额定电流 {amps(v(r['current']), 0)}。下面是转速：上升到 {rpm(fastest)}，"
                   f"略高于最终的 {rpm(final)}，然后稳定下来。图注给出电气时间常数 {1e3 * v(m['electrical_time_constant']):.1f} ms 和"
                   f"机械时间常数 {1e3 * v(m['mechanical_time_constant']):.1f} ms。"))
    ticks = [0.0, 100.0, 200.0, 300.0]
    top = Plot(fig, 46, 14, 372, height, (0.0, span), (0.0, stall * 1.12))
    top.grid([0.0, peak, stall], ["0", num(peak, 0), unit(num(stall, 0), "A")])
    for x in ticks:
        fig.line(top.px(x), top.y, top.px(x), top.y + top.h, "grid thin")
    fig.line(top.x, top.py(stall), top.x + top.w, top.py(stall), "sec dash")
    fig.line(top.x, top.py(v(r["current"])), top.x + top.w, top.py(v(r["current"])), "sec dash")
    top.curve([(1e3 * v(p["time"]), v(p["current"])) for p in trace], "s1 thick")
    top.marker(1e3 * v(s["peak_time"]), peak, "s1f")
    top.label(span, stall, T("standstill current", "堵转电流"), "end", -units(4), size("small") * 1.2, "s secf")
    top.label(span, v(r["current"]), T(f"rated {amps(v(r['current']), 0)}", f"额定 {amps(v(r['current']), 0)}"), "end", -units(4), -size("small") * 0.5, "s secf")
    top.label(1e3 * v(s["peak_time"]), peak, T("peak ", "峰值 ") + amps(peak, 0), "start", -units(3), -size("small") * 0.95)
    low = Plot(fig, 46, 14 + height + gap, 372, height, (0.0, span), (0.0, fastest * 1.15))
    low.grid([0.0, final], ["0", unit(num(final, 0), "rpm")])
    speed_ticks(low, ticks, ["0", "100", "200", "300 ms"])
    low.curve([(1e3 * v(p["time"]), v(p["speed_rpm"])) for p in trace], "s3 thick")
    low.marker(1e3 * v(s["largest_speed_time"]), fastest, "s3f")
    low.label(1e3 * v(s["largest_speed_time"]), fastest, T("largest ", "最高 ") + rpm(fastest), "start", units(9), size("small") * 1.5)
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("armature current", "电枢电流")), ("line", "s3", T("speed", "转速"))])
    fig.note(T(f"Electrical time constant {"L"}/{"R"} = {1e3 * v(m['electrical_time_constant']):.1f} ms; mechanical time constant {"J"}{"R"}/{"k"}\u00b2 = "
               f"{1e3 * v(m['mechanical_time_constant']):.1f} ms. At the peak of the current the back-EMF is already {volts(v(s['emf_at_peak_current']))}. "
               f"An ideal source is assumed; a simulation, not a measurement.",
               f"电气时间常数 {"L"}/{"R"} = {1e3 * v(m['electrical_time_constant']):.1f} ms；机械时间常数 {"J"}{"R"}/{"k"}\u00b2 = "
               f"{1e3 * v(m['mechanical_time_constant']):.1f} ms。电流达到峰值时，反电动势已有 {volts(v(s['emf_at_peak_current']))}。"
               f"假设电源为理想电源；这是仿真，不是测量值。"))
    return fig


FIGURES = {
    "md05-circuit": fig_circuit,
    "md05-line": fig_line,
    "md05-voltage": fig_voltage,
    "md05-field": fig_field,
    "md05-start": fig_start,
}

INTERACTIVE = {
    "md05-voltage": {
        "parameter": {"id": "armature-voltage", "kind": "range", "label": lambda: T("Armature voltage", "电枢电压")},
        "steps": tuple(float(value) for value in lab.VOLTAGES), "default": DEFAULT_VOLTAGE, "frame": fig_voltage, "describe": voltage_step,
    },
}
