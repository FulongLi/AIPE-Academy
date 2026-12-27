"""Figures of the Foundations lesson "Diodes and transistors as switches" (labs/foundations/diodes_and_transistors.py).

The figure e1-load-line is interactive: one frame per step of the gate voltage. The device values are assumed round
figures that describe no product; nothing here is traced or redrawn from a book, paper, datasheet or website.
"""
from __future__ import annotations

import functools

import diodes_and_transistors as lab
from figure_tools import MINUS, OMEGA, Figure, Plot, Schematic, T, both, narrow, size, unit, units, v, step_number

OUT = "assets/foundations/diodes-and-transistors"
PREFIX = "e1-"


@functools.lru_cache(maxsize=None)
def result() -> dict:
    return lab.analyse()


def given(name: str) -> float:
    return v(result()["inputs"][name])


def clipped(points: list[tuple[float, float]], top: float) -> list[tuple[float, float]]:
    """The points of a rising curve up to the height `top`, with the last piece cut where it crosses that height."""
    out = []
    for x, y in points:
        if y > top and out:
            x0, y0 = out[-1]
            out.append((x0 + (x - x0) * (top - y0) / (y - y0), top))
            break
        out.append((x, y))
    return out


def diode_points(model: str, top: float) -> list[tuple[float, float]]:
    return clipped([(v(row["voltage"]), v(row[model])) for row in result()["diode"]["curve"]], top)


def transistor_points(gate: float, until: float, top: float, count: int = 240) -> list[tuple[float, float]]:
    gain = v(result()["transistor"]["gain"])
    return clipped([(until * k / count, lab.transistor_current(until * k / count, gate, given("threshold"), gain)) for k in range(count + 1)], top)


def fig_three_elements() -> Figure:
    r, r_on, gate_on, threshold = given("resistance"), given("on_resistance"), given("gate_on"), given("threshold")
    fig = Figure(196, T("A resistor is one line, a diode a knee, a transistor two lines that its gate chooses between",
                        "电阻是一条直线，二极管是一个拐点，晶体管是由栅极选择的两条线"),
                 T("Current in amperes against voltage in volts; the resistor is drawn up to 24 V, the two devices up to 1 V. Assumed device values that describe no product",
                   "电流（安）随电压（伏）的变化；电阻画到 24 V，两个器件只画到 1 V。器件参数为假设值，不对应任何产品"),
                 T(f"Three small plots of current against voltage. Left, a resistor of {r:g} ohms: one straight line through the origin. "
                   f"Middle, a diode: no current for negative voltage and up to about {given('knee'):g} V, then a steep rise. Right, a "
                   f"transistor: a steep line through the origin when its gate is at {gate_on:g} V and a flat line at zero current when "
                   f"the gate is below {threshold:g} V.",
                   f"三幅电流随电压变化的小图。左：{r:g} {OMEGA} 的电阻，是一条过原点的直线。中：二极管，电压为负以及低于约 {given('knee'):g} V 时没有电流，"
                   f"之后电流陡升。右：晶体管，栅极为 {gate_on:g} V 时是一条过原点的陡线，栅极低于 {threshold:g} V 时是电流为零的平线。"))
    s, top = size("small"), 5.6
    panels = []
    for k, (x, xr, name) in enumerate(((34, (-8.0, 28.0), T("resistor", "电阻")), (180, (-1.0, 1.0), T("diode", "二极管")),
                                       (326, (-0.25, 1.0), T("transistor", "晶体管")))):
        plot = Plot(fig, x, s * 2.0, 104, 138, xr, (-1.2, top))
        plot.grid([0.0, 2.5, 5.0], ["0", "", unit("5", "A")])
        fig.line(plot.px(0.0), plot.y, plot.px(0.0), plot.y + plot.h, "zero thin")
        fig.text(plot.x + plot.w / 2, s * 1.0, name, "s", "middle")
        panels.append(plot)
    res, dio, tra = panels
    res.curve([(-1.2 * r, -1.2), (top * r, top)], "s1 thick")
    res.xticks([0.0, 24.0], ["0", "24 V"])
    dio.curve(diode_points("exponential", top), "s1 thick")
    dio.xticks([-1.0, 0.0, 1.0], [f"{MINUS}1", "0", "1 V"])
    tra.curve(transistor_points(gate_on, 1.0, top), "s1 thick")
    tra.curve([(0.0, 0.0), (1.0, 0.0)], "s2 thick")
    tra.xticks([0.0, 1.0], ["0", "1 V"])
    fig.cursor = s * 1.9
    fig.legend([("line", "s1", T(f"conducting (the transistor: gate at {gate_on:g} V)", f"导通（晶体管：栅极 {gate_on:g} V）")),
                ("line", "s2", T(f"transistor with its gate below {threshold:g} V: no current", f"栅极低于 {threshold:g} V 的晶体管：没有电流"))])
    return fig


def fig_diode() -> Figure:
    d = result()["diode"]
    i, knee, r_d = given("current"), given("knee"), given("diode_resistance")
    curve, line = v(d["drop_exponential"]), v(d["drop_straight_line"])
    fig = Figure(236, T(f"One way nothing; the other way a knee near {knee:.2f} V and then a steep rise",
                        f"一个方向不导通；另一个方向在 {knee:.2f} V 附近出现拐点，之后电流陡升"),
                 T("Diode current in amperes against the voltage across it in volts: an assumed exponential model and its straight-line replacement",
                   "二极管电流（安）随两端电压（伏）的变化：一个假设的指数模型和代替它的折线模型"),
                 T(f"Two curves. The exponential model stays at zero for negative voltages and up to about half a volt, then bends upward "
                   f"and rises steeply. The straight-line model is zero up to {knee:.2f} V and then a straight line with a slope of one "
                   f"ampere per {1e3 * r_d:.0f} millivolts. At {i:g} A the curve is at {curve:.2f} V and the line at {line:.2f} V.",
                   f"两条曲线。指数模型在电压为负以及低于约半伏时电流为零，然后向上弯曲并陡升。折线模型在 {knee:.2f} V 以下为零，"
                   f"之后是一条直线，每 {1e3 * r_d:.0f} mV 增加 1 A。在 {i:g} A 处，曲线为 {curve:.2f} V，直线为 {line:.2f} V。"))
    top = 5.6
    plot = Plot(fig, 40, 10, 380, 170, (-0.6, 1.0), (-0.6, top))
    plot.grid([0.0, 2.5, 5.0], ["0", "2.5", unit("5", "A")])
    fig.line(plot.px(0.0), plot.y, plot.px(0.0), plot.y + plot.h, "zero thin")
    fig.line(plot.px(0.0), plot.py(i), plot.px(line), plot.py(i), "sec dot")
    plot.curve([(x, y) for x, y in diode_points("straight_line", top) if x >= -0.6], "s2 thick")
    plot.curve([(x, y) for x, y in diode_points("exponential", top) if x >= -0.6], "s1 thick")
    plot.marker(curve, i)
    plot.label(curve, i, T(f"{i:g} A: {curve:.2f} V and {line:.2f} V", f"{i:g} A：{curve:.2f} V 和 {line:.2f} V"), "end", dx=-units(10), dy=-units(7))
    plot.label(-0.3, 0.0, T("blocking", "关断"), "middle", dy=-units(7), cls="s secf")
    plot.xticks([-0.5, 0.0, 0.5, 1.0], [f"{MINUS}0.5", "0", "0.5", "1 V"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("exponential model", "指数模型")),
                ("line", "s2", T(f"straight line: knee {knee:.2f} V, then {r_d:.2f} {OMEGA}", f"折线模型：门槛电压 {knee:.2f} V，之后 {r_d:.2f} {OMEGA}"))])
    fig.note(T("Assumed values; they describe no product.", "假设值，不对应任何产品。"))
    return fig


def fig_diode_load_line() -> Figure:
    c = result()["diode_circuit"]
    source, r, knee, r_d = given("voltage"), given("resistance"), given("knee"), given("diode_resistance")
    i_on, v_on = v(c["forward"]["current"]), v(c["forward"]["diode_voltage"])
    fig = Figure(420, T(f"Forward, the diode takes {v_on:.2f} V and the resistor the rest; reversed, it takes all {source:.0f} V and nothing flows",
                        f"正向时二极管只占 {v_on:.2f} V，其余落在电阻上；反向时它承受全部 {source:.0f} V，没有电流"),
                 T(f"The circuit with the source forward; below it the diode characteristic and the load line of {source:.0f} V with {r:g} {OMEGA}, for both directions of the source",
                   f"电源正接时的电路；下面是二极管特性和 {source:.0f} V 串 {r:g} {OMEGA} 的负载线，电源取两个方向"),
                 T(f"Above, the circuit: a source of {source:.0f} V, a resistor of {r:g} ohms and the diode in one loop, the diode "
                   f"pointing the way the source drives current. Below, the diode current against the diode voltage, from minus {source:.0f} to plus {source:.0f} volts: zero up to the knee, "
                   f"then almost vertical. A straight load line falls from 5 A at zero volts to zero at {source:.0f} V and crosses the "
                   f"diode characteristic at {v_on:.2f} V and {i_on:.2f} A. With the source reversed the load line is shifted to the left "
                   f"and meets the characteristic at minus {source:.0f} V and zero current.",
                   f"上面是电路：{source:.0f} V 电源、{r:g} {OMEGA} 电阻和二极管串成一个回路，二极管的方向与电源驱动电流的方向一致。"
                   f"下面是二极管电流随二极管电压的变化，范围从 {MINUS}{source:.0f} V 到 +{source:.0f} V：门槛电压以下为零，之后几乎垂直上升。"
                   f"一条负载线从 0 V 处的 5 A 下降到 {source:.0f} V 处的零，与二极管特性相交于 {v_on:.2f} V、{i_on:.2f} A。"
                   f"电源反接时负载线移到左边，与特性相交于 {MINUS}{source:.0f} V、电流为零处。"))
    sch = Schematic(fig, y=16.0)
    supply = sch.part("source_dc", (1, 4), label=f"{source:.0f} V", side="left")
    resistor = sch.part("resistor", (5, 2), "left", label=f"{r:g} {OMEGA}")
    diode = sch.part("diode", (9, 4), "down", label=T("diode", "二极管"), accent=True)
    sch.wire(supply.pin("p"), resistor.pin("a"))
    sch.wire(resistor.pin("b"), diode.pin("a"))
    sch.wire(diode.pin("k"), supply.pin("n"))
    sch.draw()
    top, low = 5.6, -1.2
    plot = Plot(fig, 40, fig.bottom + 14 + size("text") * 1.6, 380, 170, (-27.0, 27.0), (low, top))
    plot.grid([0.0, 2.5, 5.0], ["0", "2.5", unit("5", "A")])
    fig.line(plot.px(0.0), plot.y, plot.px(0.0), plot.y + plot.h, "zero thin")
    plot.curve([(source - r * top, top), (source - r * low * 0.5, low * 0.5)], "s2 thick")
    plot.curve([(-27.0, (-source + 27.0) / r), (-source - r * low, low)], "s3 thick")
    plot.curve([(-27.0, 0.0), (knee, 0.0), (knee + r_d * top, top)], "s1 thick")
    plot.marker(v_on, i_on)
    plot.marker(-source, 0.0)
    on_label = T(f"on: {v_on:.2f} V, {i_on:.2f} A", f"导通：{v_on:.2f} V，{i_on:.2f} A")
    if narrow():  # no room beside the point: the label stands above the plot, at its right end
        plot.label(27.0, top, on_label, "end", dy=-units(7))
    else:
        plot.label(v_on, i_on, on_label, "start", dx=units(12), dy=-units(9))
    plot.label(-source, 0.0, T(f"off: {MINUS}{source:.0f} V, 0 A", f"关断：{MINUS}{source:.0f} V，0 A"), "start", dx=units(2), dy=-units(26))
    plot.xticks([-24.0, 0.0, 24.0], [f"{MINUS}24", "0", "24 V"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("diode (straight-line model)", "二极管（折线模型）")), ("line", "s2", T("load line, source forward", "负载线，电源正接")),
                ("line", "s3", T("load line, source reversed", "负载线，电源反接"))])
    return fig


def fig_transistor() -> Figure:
    t = result()["transistor"]
    threshold, gate_on, r_on, gain = given("threshold"), given("gate_on"), given("on_resistance"), v(t["gain"])
    span, top = 6.0, 5.8
    fig = Figure(240, T(f"Below {threshold:g} V at the gate there is no current; well above it the transistor is a small resistance",
                        f"栅极电压低于 {threshold:g} V 时没有电流；远高于它时晶体管就是一个小电阻"),
                 T("Transistor current in amperes against the voltage across it in volts, for several gate voltages; an assumed square-law model",
                   "不同栅极电压下，晶体管电流（安）随两端电压（伏）的变化；假设的平方律模型"),
                 T(f"A family of curves. Each rises from the origin, bends over and becomes flat: at a gate voltage of 3 V at 1.25 A, at "
                   f"3.5 V at about 2.8 A, at 4 V at 5 A. At {gate_on:g} V the curve is a steep, almost straight line, a resistance of "
                   f"{r_on:g} ohms. A dashed curve joins the points where the curves become flat. Below {threshold:g} V the current is zero.",
                   f"一族曲线。每条都从原点上升，然后弯曲并变平：栅极电压 3 V 时在 1.25 A 处变平，3.5 V 时约 2.8 A，4 V 时 5 A。{gate_on:g} V 时曲线是一条"
                   f"陡峭、近似笔直的线，相当于 {r_on:g} {OMEGA} 的电阻。一条虚线连接各曲线开始变平的点。栅极低于 {threshold:g} V 时电流为零。"))
    plot = Plot(fig, 40, 10, 340, 172, (0.0, span), (0.0, top))
    plot.grid([2.5, 5.0], ["2.5", unit("5", "A")])
    plot.curve(clipped([(span * k / 120, 0.5 * gain * (span * k / 120) ** 2) for k in range(121)], top), "sec dash")
    for row in t["curves"]:
        gate = v(row["gate_voltage"])
        points = clipped([(v(p["voltage"]), v(p["current"])) for p in row["points"]], top)
        if gate == gate_on:
            points = transistor_points(gate, 1.0, top)
            plot.curve(points, "s1 thick")
            plot.label(points[-1][0], top, f"{gate:g} V", "start", dx=units(8), dy=units(12))
        else:
            plot.curve(points, "s1 thick")
            plot.end(points[-1][1], f"{gate:g} V")
    plot.curve([(0.0, 0.0), (span, 0.0)], "s2 thick")
    plot.end(0.0, f"&lt;{threshold:g} V", dy=-units(6))
    plot.xaxis()
    plot.xticks([0, 2, 4, 6], ["0", "2", "4", "6 V"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("on: named by its gate voltage", "导通：标注的是栅极电压")), ("line", "s2", T("off", "关断")),
                ("dash", "sec", T("where a curve becomes flat", "曲线开始变平的位置"))])
    fig.note(T("Assumed values; they describe no product.", "假设值，不对应任何产品。"))
    return fig


def gate_rows() -> list[dict]:
    return result()["against_gate_voltage"]


GATE_STEPS = [v(row["gate_voltage"]) for row in gate_rows()]
DEFAULT_GATE = v(result()["worst_point"]["gate_voltage"])


def gate_row(gate: float) -> dict:
    return next(row for row in gate_rows() if v(row["gate_voltage"]) == gate)


def fig_load_line(gate: float = DEFAULT_GATE) -> Figure:
    row = gate_row(gate)
    source, r = given("voltage"), given("resistance")
    i, across, power = v(row["current"]), v(row["voltage"]), v(row["power"])
    worst, full = result()["worst_point"], result()["fully_on"]
    s = size("small")
    fig = Figure(168.0 + s * 4.6, T("At both ends of the load line the transistor dissipates little; in the middle it dissipates most",
                                    "在负载线的两端晶体管的耗散都很小；在中间耗散最大"),
                 T(f"Transistor characteristic at one gate voltage and the load line of {source:.0f} V with {r:g} {OMEGA}; the shaded "
                   f"rectangle is voltage times current",
                   f"某一栅极电压下的晶体管特性，以及 {source:.0f} V 串 {r:g} {OMEGA} 的负载线；阴影矩形的面积是电压乘以电流"),
                 T(f"A straight load line falls from 5 A at zero volts to zero at {source:.0f} V. The transistor characteristic for one "
                   f"gate voltage crosses it at the operating point, and a shaded rectangle between that point and the origin shows the "
                   f"power in the transistor. Drawn here at the worst point: {v(worst['voltage']):.0f} V and {v(worst['current']):.1f} A, "
                   f"{v(worst['power']):.0f} W. Fully on, the rectangle is a thin sliver of {v(full['power']):.1f} W; off, it has no height.",
                   f"一条负载线从 0 V 处的 5 A 下降到 {source:.0f} V 处的零。某一栅极电压下的晶体管特性与它相交于工作点，工作点与原点之间的阴影矩形"
                   f"表示晶体管中的功率。图中画的是最坏的一点：{v(worst['voltage']):.0f} V、{v(worst['current']):.1f} A，{v(worst['power']):.0f} W。"
                   f"完全导通时矩形只是 {v(full['power']):.1f} W 的一条细带；关断时矩形没有高度。"), fixed=True)
    top = 5.3
    plot = Plot(fig, 40, s * 3.4, 380, 168.0 - s * 0.6, (0.0, 25.0), (0.0, top))
    plot.grid([2.5, 5.0], ["2.5", unit("5", "A")])
    if power > 0.0:
        plot.area([(0.0, i), (across, i)], "t1")
    plot.curve([(0.0, source / r), (source, 0.0)], "s2 thick")
    plot.curve(transistor_points(gate, 25.0, top, 1000), "s1 thick")
    fig.line(plot.px(across), plot.py(0.0), plot.px(across), plot.py(i), "sec dot")
    fig.line(plot.px(0.0), plot.py(i), plot.px(across), plot.py(i), "sec dot")
    plot.marker(across, i)
    plot.xaxis()
    plot.xticks([0, 6, 12, 18, 24], ["0", "6", "12", "18", "24 V"])
    fig.text(6.0, s * 1.0, T(f"gate voltage {gate:.2f} V", f"栅极电压 {gate:.2f} V"), "s")
    fig.text(6.0, s * 2.4, T(f"{i:.2f} A × {across:.2f} V = {power:.1f} W in the transistor", f"{i:.2f} A × {across:.2f} V = {power:.1f} W（晶体管的耗散）"), "s")
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("transistor at this gate voltage", "该栅极电压下的晶体管")), ("line", "s2", T("load line", "负载线")),
                ("box", "t1", T("power in the transistor", "晶体管中的功率"))])
    return fig


def load_line_step(gate: float) -> dict:
    row = gate_row(gate)
    i, across, power = v(row["current"]), v(row["voltage"]), v(row["power"])
    return {
        "number": step_number(gate),
        "value": both(lambda: f"{gate:.2f} V"),
        "alt": both(lambda: T(f"Gate voltage {gate:.2f} V: the transistor characteristic meets the load line at {across:.2f} V and {i:.2f} A, "
                                  f"and the transistor dissipates {power:.1f} W.",
                                  f"栅极电压 {gate:.2f} V：晶体管特性与负载线相交于 {across:.2f} V、{i:.2f} A，晶体管耗散 {power:.1f} W。")),
        "readouts": [
            {"label": both(lambda: T("Current", "电流")), "value": both(lambda: f"{i:.2f} A")},
            {"label": both(lambda: T("Voltage across the transistor", "晶体管两端的电压")), "value": both(lambda: f"{across:.2f} V")},
            {"label": both(lambda: T("Power in the transistor", "晶体管中的功率")), "value": both(lambda: f"{power:.1f} W")},
        ],
    }


def fig_conduction() -> Figure:
    o = result()["on_state"]
    i, duty = given("current"), given("duty")
    tr, di = o["transistor"], o["diode"]
    p_t, p_d = v(tr["power_while_on"]), v(di["power_while_on"])
    loss_t, loss_d = v(tr["conduction_loss"]), v(di["conduction_loss"])
    s = size("small")
    fig = Figure(84.0 + 96.0 + s * 6.6, T(f"Averaged over the period the diode loses {loss_d:.2f} W and the transistor {loss_t:.2f} W",
                                         f"按周期平均，二极管损耗 {loss_d:.2f} W，晶体管损耗 {loss_t:.2f} W"),
                 T(f"Current in each device and the power lost in it over two switching periods, at a duty cycle of {duty:g}",
                   f"占空比为 {duty:g} 时，两个开关周期内各器件的电流和其中损耗的功率"),
                 T(f"Two plots over two switching periods. Above, the current: {i:g} A in the transistor during the first part of each "
                   f"period and {i:g} A in the diode during the rest. Below, the power lost: {p_t:.2f} W in the transistor while it "
                   f"conducts and {p_d:.2f} W in the diode while it conducts, with dashed lines at the averages over the period, "
                   f"{loss_t:.2f} W and {loss_d:.2f} W.",
                   f"两个开关周期内的两幅图。上图是电流：每个周期的前一段晶体管中为 {i:g} A，其余时间二极管中为 {i:g} A。下图是损耗的功率："
                   f"晶体管导通时为 {p_t:.2f} W，二极管导通时为 {p_d:.2f} W；虚线是一个周期内的平均值 {loss_t:.2f} W 和 {loss_d:.2f} W。"))
    upper = Plot(fig, 40, s * 1.7, 380, 84, (0.0, 2.0), (0.0, 3.1))
    upper.grid([1.25, 2.5], ["1.25", unit("2.5", "A")])
    transistor, diode, lost_t, lost_d = [], [], [], []
    for k in range(2):
        upper.area([(k, i), (k + duty, i)], "t1")
        upper.area([(k + duty, i), (k + 1, i)], "t2")
        transistor += [(k, i), (k + duty, 0.0)]
        diode += [(k, 0.0), (k + duty, i)]
        lost_t += [(k, p_t), (k + duty, 0.0)]
        lost_d += [(k, 0.0), (k + duty, p_d)]
    upper.steps(diode + [(2.0, 0.0)], "s2 thick")
    upper.steps(transistor + [(2.0, i)], "s1 thick")
    upper.xaxis()
    second = upper.y + upper.h + s * 1.9
    lower = Plot(fig, 40, second + s * 0.7, 380, 96, (0.0, 2.0), (0.0, 2.2))
    lower.grid([1.0, 2.0], ["1", unit("2", "W")])
    lower.steps(lost_d + [(2.0, 0.0)], "s2 thick")
    lower.steps(lost_t + [(2.0, p_t)], "s1 thick")
    fig.line(lower.x, lower.py(loss_d), lower.x + lower.w, lower.py(loss_d), "s2 dash")
    fig.line(lower.x, lower.py(loss_t), lower.x + lower.w, lower.py(loss_t), "s1 dash")
    lower.xaxis()
    lower.xticks([0, 1, 2], ["0", "T", "2T"])
    fig.text(6.0, s * 1.0, T(f"current: {i:g} A, in one device at a time", f"电流：{i:g} A，任何时刻只流过一个器件"), "s")
    fig.text(6.0, second, T(f"power lost: {p_t:.2f} W and {p_d:.2f} W while conducting", f"损耗功率：导通时分别为 {p_t:.2f} W 和 {p_d:.2f} W"), "s")
    fig.cursor = s * 0.8
    fig.legend([("line", "s1", T("transistor", "晶体管")), ("line", "s2", T("diode", "二极管")),
                ("dash", "sec", T("dashed: average over the period", "虚线：一个周期内的平均值"))])
    return fig


FIGURES = {
    "e1-three-elements": fig_three_elements,
    "e1-diode": fig_diode,
    "e1-diode-load-line": fig_diode_load_line,
    "e1-transistor": fig_transistor,
    "e1-load-line": fig_load_line,
    "e1-conduction": fig_conduction,
}

INTERACTIVE = {
    "e1-load-line": {
        "parameter": {"id": "gate-voltage", "kind": "range", "label": lambda: T("Gate voltage", "栅极电压")},
        "steps": GATE_STEPS, "default": DEFAULT_GATE, "frame": fig_load_line, "describe": load_line_step,
    },
}

