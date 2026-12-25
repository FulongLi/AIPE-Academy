"""Draw the figures of three lessons on DC-DC conversion in steady state as SVG, from the numbers their labs compute.

    boost-converter-fundamentals                     b1-*   labs/power-electronics/boost_converter.py
    steady-state-equivalent-circuit-and-efficiency   e1-*   labs/power-electronics/converter_equivalent_circuit.py
    capacitors-in-power-converters                   k1-*   labs/power-electronics/capacitor_selection.py

Every figure is written in English and Chinese, wide (720 px) and narrow (290 px), in the shared AIPE figure style
(scripts/figure_style.py); interactive figures have their frames and a manifest beside them
(docs/website-integration.md). Circuit diagrams wait for the repository's drawing kit and are placeholders until then
(scripts/lesson_figures.py). Original drawings: nothing here is traced or redrawn from a book, paper, datasheet or
website.

    python scripts/build_dcdc_figures.py           write the figures
    python scripts/build_dcdc_figures.py --check   fail if a committed file differs from the drawing code
"""
from __future__ import annotations

import functools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import boost_converter as boost_lab  # noqa: E402
import capacitor_selection as cap_lab  # noqa: E402
import converter_equivalent_circuit as eq_lab  # noqa: E402
import lesson_figures as kit  # noqa: E402
from figure_style import Figure, Plot, size  # noqa: E402
from lesson_figures import MINUS, MU, OHM, T, both, unit, v  # noqa: E402

OUT = "assets/power-electronics/dc-dc-steady-state"


# ----------------------------------------------------------------------------------------------- boost converter

@functools.lru_cache(maxsize=None)
def boost() -> dict:
    return boost_lab.analyse()


def boost_row(duty: float) -> dict:
    return next(r for r in boost()["against_duty"] if abs(v(r["duty"]) - duty) < 1e-9)


def corners(rows: list[dict], key: str, scale: float = 10.0) -> list[tuple[float, float]]:
    """Corner points of a lab waveform, with the period drawn as 10 microseconds."""
    return [(scale * v(r["period"]), v(r[key])) for r in rows]


def fig_boost_circuit() -> Figure:
    b = boost()
    return kit.placeholder(
        "boost-circuit",
        T("The boost converter: the inductor sits at the input, and a diode feeds the output",
          "Boost 变换器：电感在输入侧，二极管向输出供电"),
        T(f"{v(b['inputs']['v_in']):.0f} V in at the left, {v(b['operating_point']['output_voltage']):.0f} V out at the right",
          f"左边输入 {v(b['inputs']['v_in']):.0f} V，右边输出 {v(b['operating_point']['output_voltage']):.0f} V"),
        T("A circuit. A voltage source at the left feeds an inductor. The far end of the inductor is the switch node. From the "
          "switch node a switch goes down to the return line, and a diode goes on to the right, to a capacitor and a load "
          "resistor that both return to the same line.",
          "一个电路。左边的电压源接到电感，电感的另一端是开关节点。从开关节点向下经一只开关接到公共公共地线，"
          "向右经一只二极管接到电容和负载电阻，电容和负载的另一端都接回同一条公共地线。"),
        [T("source, inductor L, switch node", "电源、电感 L、开关节点"),
         T("switch from the node to the return line", "开关：从开关节点接到公共地线"),
         T("diode from the node to capacitor C and the load", "二极管：从开关节点接到电容 C 和负载")])


def fig_boost_duty(duty: float = 0.5) -> Figure:
    row = boost_row(duty)
    op = row["operating_point"]
    v_in = v(boost()["inputs"]["v_in"])
    out, current, ripple = v(op["output_voltage"]), v(op["inductor_current"]), v(op["inductor_ripple"])
    s = size("small")
    fig = Figure(84.0 + 88.0 + s * 6.4,
                 T("The longer the switch is on, the larger the voltage the inductor needs against it to give the volt-seconds back",
                   "开关导通的时间越长，电感就需要越大的反向电压才能把伏秒还回去"),
                 T(f"Inductor voltage and inductor current over two periods of 10 {MU}s; source {v_in:.0f} V, load 19.2 {OHM}",
                   f"两个 10 {MU}s 周期内的电感电压和电感电流；电源 {v_in:.0f} V，负载 19.2 {OHM}"),
                 T("Two curves over two switching periods. Above, the voltage across the inductor: the source voltage while the "
                   "switch is on, and the source voltage less the output voltage, which is negative, while the diode conducts; the "
                   "two shaded areas are equal. Below, the inductor current: a triangle that rises while the switch is on and "
                   "falls while the diode conducts.",
                   "两个开关周期内的两条曲线。上面是电感两端的电压：开关导通时等于电源电压，二极管导通时等于电源电压减去输出电压，为负值；"
                   "两块阴影面积相等。下面是电感电流：开关导通时上升、二极管导通时下降的三角波。"), fixed=True)
    top = Plot(fig, 40, s * 1.7, 380, 84, (0.0, 20.0), (-33.0, 16.0))
    top.grid([-24.0, -12.0, 12.0], [f"{MINUS}24", f"{MINUS}12", unit("12", "V")])
    steps = []
    for k in range(2):
        top.area([(10 * k, v_in), (10 * (k + duty), v_in)], "t1")
        top.area([(10 * (k + duty), v_in - out), (10 * (k + 1), v_in - out)], "t2")
        steps += [(10 * k, v_in), (10 * (k + duty), v_in - out)]
    top.steps(steps + [(20.0, v_in - out)], "s1 thick")
    second = top.y + top.h + s * 1.9
    low = Plot(fig, 40, second + s * 0.7, 380, 88, (0.0, 20.0), (0.0, 8.0))
    low.grid([2.0, 4.0, 6.0], ["2", "4", unit("6", "A")])
    points = []
    for k in range(2):
        points += [(10 * k, current - ripple / 2), (10 * (k + duty), current + ripple / 2)]
    low.curve(points + [(20.0, current - ripple / 2)], "s3 thick")
    low.xaxis()
    low.xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", f"20 {MU}s"])
    fig.text(6.0, s * 1.0, T(f"duty cycle {100 * duty:.0f} %: output {out:.1f} V", f"占空比 {100 * duty:.0f} %：输出 {out:.1f} V"), "s")
    fig.text(6.0, second, T(f"inductor current {current:.2f} A, ripple {ripple:.2f} A", f"电感电流 {current:.2f} A，纹波 {ripple:.2f} A"), "s")
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("inductor voltage", "电感电压")), ("box", "t1", T("volt-seconds up", "正伏秒")),
                ("box", "t2", T("volt-seconds down", "负伏秒")), ("line", "s3", T("inductor current", "电感电流"))])
    return fig


def boost_duty_step(duty: float) -> dict:
    op = boost_row(duty)["operating_point"]
    out, current, ripple = v(op["output_voltage"]), v(op["inductor_current"]), v(op["inductor_ripple"])
    return {
        "number": duty,
        "value": both(lambda: f"{100 * duty:.0f} %"),
        "alt": both(lambda: T(f"Duty cycle {100 * duty:.0f} percent: the inductor has 12 V across it for {10 * duty:.0f} of every 10 microseconds and "
                              f"{12 - out:.1f} V for the rest. The output voltage is {out:.1f} V and the inductor current {current:.2f} A with a ripple of {ripple:.2f} A.",
                              f"占空比 {100 * duty:.0f} %：每 10 微秒中电感有 {10 * duty:.0f} 微秒承受 12 V，其余时间承受 {12 - out:.1f} V。"
                              f"输出电压 {out:.1f} V，电感电流 {current:.2f} A，纹波 {ripple:.2f} A。").replace("-", MINUS)),
        "readouts": [
            {"label": both(lambda: T("Output voltage", "输出电压")), "value": both(lambda: f"{out:.1f} V")},
            {"label": both(lambda: T("Inductor current", "电感电流")), "value": both(lambda: f"{current:.2f} A")},
            {"label": both(lambda: T("Current ripple", "电流纹波")), "value": both(lambda: f"{ripple:.2f} A")},
        ],
    }


def fig_boost_ratio() -> Figure:
    b = boost()
    d0, ratio = v(b["inputs"]["duty"]), v(b["operating_point"]["conversion_ratio"])
    fig = Figure(226, T("Without loss the output voltage has no ceiling: it grows as the switch stays on for longer",
                        "没有损耗时输出电压没有上限：开关导通越久，输出电压越高"),
                 T("Output voltage over source voltage against the duty cycle of the switch, ideal elements",
                   "输出电压与电源电压之比随开关占空比的变化，理想元件"),
                 T(f"A curve of the conversion ratio against the duty cycle. It starts at 1 for a duty cycle of zero, passes {ratio:.0f} at a "
                   f"duty cycle of {d0:.1f} and climbs ever more steeply, reaching 10 at a duty cycle of 0.9. A dashed straight line below 1 shows the "
                   "buck converter for comparison, whose ratio is the duty cycle itself.",
                   f"变比随占空比变化的曲线。占空比为零时变比为 1，占空比 {d0:.1f} 时为 {ratio:.0f}，之后越来越陡，占空比 0.9 时达到 10。"
                   "下方一条低于 1 的虚直线是用来对比的 Buck 变换器，它的变比就是占空比本身。"))
    plot = Plot(fig, 40, 10, 380, 180, (0.0, 0.92), (0.0, 10.6))
    plot.grid([1.0, 2.0, 5.0, 10.0], ["1", "2", "5", "10"])
    plot.xaxis()
    plot.curve([(d / 200.0, d / 200.0) for d in range(0, 181)], "sec dash")
    plot.curve([(d / 200.0, 1.0 / (1.0 - d / 200.0)) for d in range(0, 181)], "s1 thick")
    plot.marker(d0, ratio, "s2f")
    plot.label(d0, ratio, T(f"{v(b['operating_point']['output_voltage']):.0f} V from {v(b['inputs']['v_in']):.0f} V",
                            f"{v(b['inputs']['v_in']):.0f} V 升到 {v(b['operating_point']['output_voltage']):.0f} V"), "end", dx=-8, dy=-6)
    plot.xticks([0.0, 0.25, 0.5, 0.75, 0.9], ["0", "0.25", "0.5", "0.75", "0.9"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("boost: 1/(1 \u2212 D)", "Boost：1/(1 \u2212 D)")), ("dash", "sec", T("buck: D", "Buck：D")),
                ("dot", "s2f", T("the worked example", "算例的工作点"))])
    return fig


def capacitor_voltage(b: dict) -> list[tuple[float, float]]:
    """Deviation of the output voltage from its mean over two periods, in mV, from the capacitor current of the lab."""
    rows = b["waveforms"]
    c, period = v(b["inputs"]["capacitance"]), v(b["inputs"]["period"])
    points, level = [], 0.0
    for a, z in zip(rows, rows[1:]):
        t0, t1 = v(a["period"]) * period, v(z["period"]) * period
        i0, i1 = v(a["capacitor"]), v(z["capacitor"])
        for k in range(21):
            x = k / 20.0
            charge = (i0 * x + (i1 - i0) * x * x / 2.0) * (t1 - t0)
            points.append((1e6 * (t0 + x * (t1 - t0)), 1e3 * (level + charge / c)))
        level += (i0 + i1) / 2.0 * (t1 - t0) / c
    mean = (max(y for _, y in points) + min(y for _, y in points)) / 2.0
    return [(x, y - mean) for x, y in points]


def fig_boost_pulses() -> Figure:
    b = boost()
    i_out, cap = v(b["operating_point"]["output_current"]), b["capacitor"]
    fig = Figure(262, T("The output gets its current in pulses; the capacitor supplies the load in between",
                        "输出端得到的是脉冲电流；两个脉冲之间由电容向负载供电"),
                 T(f"Diode current and ripple of the output voltage over two periods; C = {1e6 * v(b['inputs']['capacitance']):.0f} {MU}F",
                   f"两个周期内的二极管电流和输出电压纹波；C = {1e6 * v(b['inputs']['capacitance']):.0f} {MU}F"),
                 T(f"Two curves over two periods. Above, the diode current: zero while the switch is on, then a pulse that falls from "
                   f"{v(b['diode']['peak']):.1f} A to {v(b['operating_point']['inductor_current_min']):.1f} A; a dashed line marks the load current of "
                   f"{i_out:.2f} A, the average of the pulses. Below, the output voltage about its mean: it falls while the switch is on "
                   f"and rises during the pulse, {1e3 * v(cap['voltage_ripple']):.1f} mV from bottom to top.",
                   f"两个周期内的两条曲线。上面是二极管电流：开关导通时为零，随后是一个从 {v(b['diode']['peak']):.1f} A 降到 "
                   f"{v(b['operating_point']['inductor_current_min']):.1f} A 的脉冲；虚线是 {i_out:.2f} A 的负载电流，即脉冲的平均值。"
                   f"下面是输出电压相对其平均值的变化：开关导通时下降，脉冲期间上升，峰峰值 {1e3 * v(cap['voltage_ripple']):.1f} mV。"))
    top = Plot(fig, 40, 8, 380, 92, (0.0, 20.0), (0.0, 3.2))
    top.grid([1.0, 2.0, 3.0], ["1", "2", unit("3", "A")])
    wave = corners(b["waveforms"], "diode") + [(20.0, 0.0)]
    for k in range(2):
        top.area([p for p in wave if 10 * k + 4.99 <= p[0] <= 10 * k + 10.0 and p[1] > 0.0], "t1")
    top.curve(wave, "s1 thick")
    top.reference(i_out)
    top.xaxis()
    low = Plot(fig, 40, 128, 380, 80, (0.0, 20.0), (-45.0, 45.0))
    low.grid([-25.0, 25.0], [f"{MINUS}25", unit("25", "mV")])
    low.curve(capacitor_voltage(b), "s2 thick")
    low.xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", f"20 {MU}s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("diode current", "二极管电流")), ("dash", "sec", T(f"load current {i_out:.2f} A", f"负载电流 {i_out:.2f} A")),
                ("line", "s2", T(f"output voltage about its mean: {1e3 * v(cap['voltage_ripple']):.1f} mV peak to peak",
                                 f"输出电压相对平均值的变化：峰峰值 {1e3 * v(cap['voltage_ripple']):.1f} mV"))])
    return fig


def fig_boost_stress() -> Figure:
    b = boost()
    sw, di, out = b["switch"], b["diode"], v(b["operating_point"]["output_voltage"])
    duty = v(b["inputs"]["duty"])
    fig = Figure(262, T("Switch and diode each block the output voltage and each carry the whole inductor current in turn",
                        "开关和二极管各自都要承受输出电压，并轮流承载全部电感电流"),
                 T("Voltage across each of them and current through each of them over two periods",
                   "两个周期内两只器件各自的端电压和电流"),
                 T(f"Two pairs of curves over two periods. Above, the voltages: the switch has zero across it while it is on and "
                   f"{out:.0f} V while it is off; the diode has the opposite. Below, the currents: the switch carries the rising inductor "
                   f"current while it is on, up to {v(sw['peak']):.1f} A, and the diode carries the falling current for the rest of the period.",
                   f"两个周期内的两组曲线。上面是电压：开关导通时端电压为零，关断时为 {out:.0f} V；二极管正好相反。"
                   f"下面是电流：开关导通时承载上升的电感电流，最高 {v(sw['peak']):.1f} A；其余时间由二极管承载下降的电流。"))
    top = Plot(fig, 40, 8, 380, 84, (0.0, 20.0), (0.0, 29.0))
    top.grid([12.0, 24.0], ["12", unit("24", "V")])
    switch_v, diode_v = [], []
    for k in range(2):
        switch_v += [(10 * k, 0.0), (10 * (k + duty), out)]
        diode_v += [(10 * k, out), (10 * (k + duty), 0.0)]
    top.steps(diode_v + [(20.0, 0.0)], "s2")
    top.steps(switch_v + [(20.0, out)], "s1 thick")
    top.xaxis()
    low = Plot(fig, 40, 122, 380, 86, (0.0, 20.0), (0.0, 3.2))
    low.grid([1.0, 2.0, 3.0], ["1", "2", unit("3", "A")])
    low.curve(corners(b["waveforms"], "diode") + [(20.0, 0.0)], "s2")
    low.curve(corners(b["waveforms"], "switch") + [(20.0, 0.0)], "s1 thick")
    low.xaxis()
    low.xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", f"20 {MU}s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"switch: blocks {v(sw['blocks']):.0f} V, peak {v(sw['peak']):.1f} A, average {v(sw['average']):.2f} A",
                                 f"开关：承受 {v(sw['blocks']):.0f} V，峰值 {v(sw['peak']):.1f} A，平均 {v(sw['average']):.2f} A")),
                ("line", "s2", T(f"diode: blocks {v(di['blocks']):.0f} V, peak {v(di['peak']):.1f} A, average {v(di['average']):.2f} A",
                                 f"二极管：承受 {v(di['blocks']):.0f} V，峰值 {v(di['peak']):.1f} A，平均 {v(di['average']):.2f} A"))])
    return fig


def fig_boost_boundary() -> Figure:
    b = boost()
    edge, light = b["light_load"]
    rows = ((b["inputs"]["load"], b["operating_point"], b["waveforms"], "s1"), (edge["load"], edge["operating_point"], edge["waveforms"], "s2"),
            (light["load"], light["operating_point"], light["waveforms"], "s3"))
    fig = Figure(214, T("At light load the inductor current reaches zero, and the output voltage rises above what the duty cycle alone gives",
                        "轻载时电感电流降到零，输出电压高于仅由占空比决定的值"),
                 T(f"Inductor current over two periods at a duty cycle of {100 * v(b['inputs']['duty']):.0f} % for three loads",
                   f"占空比 {100 * v(b['inputs']['duty']):.0f} % 时三种负载下两个周期内的电感电流"),
                 T(f"Three curves of the inductor current over two periods, all with the same rise while the switch is on. With the load of "
                   f"{v(rows[0][0]):.1f} ohms the triangle rides at {v(rows[0][1]['inductor_current']):.1f} A. With {v(rows[1][0]):.0f} ohms it just "
                   f"touches zero at the end of each period. With {v(rows[2][0]):.0f} ohms it reaches zero early and stays there until the "
                   f"switch turns on again, and the output voltage is {v(rows[2][1]['output_voltage']):.1f} V instead of {v(rows[0][1]['output_voltage']):.0f} V.",
                   f"两个周期内的三条电感电流曲线，开关导通时上升的斜率相同。负载为 {v(rows[0][0]):.1f} 欧时，三角波位于 "
                   f"{v(rows[0][1]['inductor_current']):.1f} A 附近。负载为 {v(rows[1][0]):.0f} 欧时，电流在每个周期结束时刚好降到零。负载为 "
                   f"{v(rows[2][0]):.0f} 欧时，电流提前降到零并保持为零，直到开关再次导通，输出电压为 {v(rows[2][1]['output_voltage']):.1f} V，"
                   f"而不是 {v(rows[0][1]['output_voltage']):.0f} V。"))
    plot = Plot(fig, 40, 8, 380, 150, (0.0, 20.0), (0.0, 3.0))
    plot.grid([1.0, 2.0, 3.0], ["1", "2", unit("3", "A")])
    for _, _, wave, cls in rows:
        plot.curve(corners(wave, "inductor") + [(20.0, v(wave[0]["inductor"]))], cls + " thick")
    plot.xaxis()
    plot.xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", f"20 {MU}s"])
    fig.cursor = size("small") * 0.8
    names = (T("continuous", "连续"), T("the boundary", "临界"), T("discontinuous", "断续"))
    fig.legend([("line", cls, (f"{v(load):.1f} {OHM}" if v(load) < 100 else f"{v(load):.0f} {OHM}") + T(": ", "：") + f"{v(op['output_voltage']):.1f} V" + T(", ", "，") + name)
                for (load, op, _, cls), name in zip(rows, names)])
    return fig


# ----------------------------------------------------------------------------------- steady-state equivalent circuit

@functools.lru_cache(maxsize=None)
def eq() -> dict:
    return eq_lab.analyse()


def eq_row(duty: float) -> dict:
    return next(r for r in eq()["against_duty"] if abs(v(r["lower_switch_duty"]) - duty) < 1e-9)


def fig_eq_circuit() -> Figure:
    e = eq()
    r = v(e["elements"]["series_resistance"])
    return kit.placeholder(
        "equivalent-circuit",
        T("In steady state the cell is an ideal transformer for DC with one resistor in series",
          "稳态下，开关单元等效为一只理想直流变压器串联一只电阻"),
        T(f"The resistor holds the inductor's resistance and the on-resistance of the switches: {r:.2f} {OHM} here",
          f"这只电阻包含电感的电阻和开关的导通电阻：这里是 {r:.2f} {OHM}"),
        T("A DC circuit of four elements in a row. At the left the port of higher voltage. Next, an ideal transformer drawn "
          "with a straight line through it to show that it passes DC; its ratio is the duty cycle of the upper switch. Then one "
          "resistor in series, on the side of the lower voltage. At the right the port of lower voltage.",
          "由四个元件依次连接的直流电路。最左边是高压端口。接着是一只理想变压器，中间画一条直线表示它能传递直流，"
          "变比等于上管的占空比。然后在低压一侧串联一只电阻。最右边是低压端口。"),
        [T("high-voltage port, ideal DC transformer 1:D", "高压端口、理想直流变压器 1:D"),
         T("series resistor on the low-voltage side", "低压一侧的串联电阻"),
         T("low-voltage port", "低压端口")])


def fig_eq_budget() -> Figure:
    e = eq()
    groups = ((T("buck direction", "降压方向"), e["buck"]), (T("boost direction", "升压方向"), e["boost"]))
    fig = Figure(206, T("The resistance takes its share of the voltage before the load gets any",
                        "电阻先分走一部分电压，剩下的才给负载"),
                 T("Output voltage without loss and with loss, in both directions of power flow, at the same duty cycle",
                   "同一占空比下两个功率方向的输出电压：无损耗时和有损耗时"),
                 T(f"Four bars in two pairs. Buck direction: {v(e['buck']['ideal_output_voltage']):.0f} V without loss, "
                   f"{v(e['buck']['output_voltage']):.2f} V with loss. Boost direction: {v(e['boost']['ideal_output_voltage']):.0f} V without "
                   f"loss, {v(e['boost']['output_voltage']):.2f} V with loss. On each bar with loss a small accented piece on top shows the "
                   "voltage that the series resistance takes.",
                   f"两组共四根柱。降压方向：无损耗 {v(e['buck']['ideal_output_voltage']):.0f} V，有损耗 {v(e['buck']['output_voltage']):.2f} V。"
                   f"升压方向：无损耗 {v(e['boost']['ideal_output_voltage']):.0f} V，有损耗 {v(e['boost']['output_voltage']):.2f} V。"
                   "有损耗的柱子顶上有一小段强调色，表示串联电阻分走的电压。"))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, 4.0), (0.0, 27.0))
    plot.grid([12.0, 24.0], ["12", unit("24", "V")])
    plot.xaxis()
    for k, (name, data) in enumerate(groups):
        ideal, real = v(data["ideal_output_voltage"]), v(data["output_voltage"])
        x0, x1 = 2 * k + 0.62, 2 * k + 1.38
        plot.bar(x0, ideal, 44.0, "t1")
        fig.rect(plot.px(x0) - 22.0, plot.py(ideal), 44.0, plot.py(0.0) - plot.py(ideal), "s1 o")
        plot.bar(x1, real, 44.0, "s1f")
        fig.rect(plot.px(x1) - 22.0, plot.py(ideal), 44.0, max(plot.py(real) - plot.py(ideal), 1.2), "accent f")
        fig.text(plot.px(x0), plot.py(ideal) - 5, f"{ideal:.0f} V", "s num", "middle")
        fig.text(plot.px(x1), plot.py(ideal) - 5, f"{real:.2f} V", "s num", "middle")
        fig.text(plot.px(2 * k + 1.0), plot.y + plot.h + size("small") * 1.25, name, "s secf", "middle")
    fig.cursor = size("small") * 1.6
    fig.legend([("box", "t1", T("without loss", "无损耗")), ("box", "s1f", T("with loss", "有损耗")),
                ("box", "accent", T("taken by the series resistance", "串联电阻分走的部分"))])
    return fig


def fig_eq_loadline() -> Figure:
    e = eq()
    b = e["buck"]
    ideal, r, current, out = v(b["ideal_output_voltage"]), v(e["elements"]["series_resistance"]), v(b["inductor_current"]), v(b["output_voltage"])
    fig = Figure(214, T("Seen from the load, the buck stage is a voltage source with a small resistance behind it",
                        "从负载看，降压级就是一个内阻很小的电压源"),
                 T(f"Output voltage against load current at a duty cycle of {v(e['inputs']['duty']):.1f}; the voltage axis starts at 11 V",
                   f"占空比 {v(e['inputs']['duty']):.1f} 时输出电压随负载电流的变化；电压轴从 11 V 开始"),
                 T(f"Two lines against the load current from 0 to 5 A. A dashed horizontal line at {ideal:.0f} V is the output without "
                   f"loss. A solid straight line starts at the same {ideal:.0f} V with no current and falls evenly by {r:.2f} V for every ampere. "
                   f"A marked point at {current:.2f} A and {out:.2f} V is the load of the worked example.",
                   f"负载电流从 0 到 5 A 时的两条线。{ideal:.0f} V 处的水平虚线是无损耗时的输出。实线从空载时同样的 {ideal:.0f} V 出发，"
                   f"每增加 1 A 均匀下降 {r:.2f} V。标出的点是算例的负载：{current:.2f} A、{out:.2f} V。"))
    plot = Plot(fig, 40, 10, 380, 160, (0.0, 5.0), (11.0, 12.2))
    plot.grid([11.2, 11.6, 12.0], ["11.2", "11.6", unit("12", "V")], zero=False)
    plot.curve([(0.0, ideal), (5.0, ideal)], "sec dash")
    plot.curve([(0.0, ideal), (5.0, ideal - 5.0 * r)], "s1 thick")
    plot.marker(current, out, "s2f")
    plot.label(current, out, f"{current:.2f} A, {out:.2f} V", "start", dx=8, dy=-6)
    plot.xaxis()
    plot.xticks([0, 1, 2, 3, 4, 5], ["0", "1", "2", "3", "4", "5 A"])
    fig.cursor = size("small") * 0.8
    fig.legend([("dash", "sec", T("without loss", "无损耗")), ("line", "s1", T(f"with {r:.2f} {OHM} in series", f"串联 {r:.2f} {OHM} 时")),
                ("dot", "s2f", T("the worked example", "算例的工作点"))])
    return fig


def fig_eq_ceiling(duty: float = 0.5) -> Figure:
    e = eq()
    row, top = eq_row(duty), e["boost"]["ceiling"]
    s = size("small")
    fig = Figure(s * 3.4 + 176.0 + s * 3.6,
                 T("With resistance the boost ratio has a ceiling, and beyond it more duty cycle gives less voltage",
                   "有电阻时升压变比有上限；超过它，占空比越大电压反而越低"),
                 T(f"Conversion ratio in the boost direction against the duty cycle of the lower switch; load {v(e['boost']['load']):.1f} {OHM}, "
                   f"{v(e['elements']['series_resistance']):.2f} {OHM} in series",
                   f"升压方向的变比随下管占空比的变化；负载 {v(e['boost']['load']):.1f} {OHM}，串联电阻 {v(e['elements']['series_resistance']):.2f} {OHM}"),
                 T(f"Two curves against the duty cycle. The dashed curve without loss climbs without limit. The solid curve with loss "
                   f"follows it at first, then bends over, reaches its highest point, a ratio of {v(top['conversion_ratio']):.2f} at a duty "
                   f"cycle of {v(top['lower_switch_duty']):.3f}, and falls to zero at a duty cycle of one. The highest point carries its value. A marked "
                   "point on the solid curve shows the duty cycle that is selected.",
                   f"随占空比变化的两条曲线。无损耗的虚线无限上升。有损耗的实线起初紧贴着它，随后弯下来，在占空比 "
                   f"{v(top['lower_switch_duty']):.3f} 处达到最高点，变比为 {v(top['conversion_ratio']):.2f}，到占空比为一时降为零。"
                   "最高点标出了数值。实线上的标记点表示所选的占空比。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 176, (0.0, 1.0), (0.0, 10.6))
    plot.grid([2.0, 4.0, 6.0, 8.0, 10.0], ["2", "4", "6", "8", "10"])
    plot.xaxis()
    curve = e["curve"]
    plot.curve([(v(r["lower_switch_duty"]), v(r["ideal_ratio"])) for r in curve if v(r["ideal_ratio"]) <= 10.6], "sec dash")
    plot.curve([(v(r["lower_switch_duty"]), v(r["ratio"])) for r in curve] + [(1.0, 0.0)], "s1 thick")
    plot.fig.line(plot.px(duty), plot.y, plot.px(duty), plot.y + plot.h, "sec dot")
    plot.fig.node(plot.px(v(top["lower_switch_duty"])), plot.py(v(top["conversion_ratio"])), "s1f", kit.units(3.4))
    plot.label(v(top["lower_switch_duty"]), v(top["conversion_ratio"]), f"{v(top['conversion_ratio']):.2f}", "middle", dy=-8)
    plot.marker(duty, v(row["ratio"]), "s2f")
    plot.xticks([0.0, 0.25, 0.5, 0.75, 1.0], ["0", "0.25", "0.5", "0.75", "1"])
    fig.text(6.0, s * 1.0, T(f"duty cycle {duty:g}: ratio {v(row['ratio']):.2f} instead of {v(row['ideal_ratio']):.2f}",
                             f"占空比 {duty:g}：变比 {v(row['ratio']):.2f}，而不是 {v(row['ideal_ratio']):.2f}"), "s")
    fig.text(6.0, s * 2.4, T(f"efficiency {100 * v(row['efficiency']):.1f} %", f"效率 {100 * v(row['efficiency']):.1f} %"), "s")
    fig.cursor = s * 1.4
    fig.legend([("dash", "sec", T("without loss", "无损耗")), ("line", "s1", T("with loss", "有损耗")), ("dot", "s2f", T("selected duty cycle", "所选占空比"))])
    return fig


def eq_ceiling_step(duty: float) -> dict:
    row = eq_row(duty)
    ideal, ratio, eta = v(row["ideal_ratio"]), v(row["ratio"]), 100 * v(row["efficiency"])
    return {
        "number": duty,
        "value": both(lambda: f"{duty:g}"),
        "alt": both(lambda: T(f"Duty cycle {duty:g}: without loss the ratio would be {ideal:.2f}; with the series resistance it is {ratio:.2f}, "
                              f"and the efficiency is {eta:.1f} percent.",
                              f"占空比 {duty:g}：无损耗时变比应为 {ideal:.2f}；有串联电阻时为 {ratio:.2f}，效率 {eta:.1f} %。")),
        "readouts": [
            {"label": both(lambda: T("Ratio without loss", "无损耗时的变比")), "value": both(lambda: f"{ideal:.2f}")},
            {"label": both(lambda: T("Ratio with loss", "有损耗时的变比")), "value": both(lambda: f"{ratio:.2f}")},
            {"label": both(lambda: T("Efficiency", "效率")), "value": both(lambda: f"{eta:.1f} %")},
        ],
    }


def fig_eq_efficiency() -> Figure:
    e = eq()
    eta_buck = 100 * v(e["buck"]["efficiency"])
    fig = Figure(214, T("In the boost direction the efficiency falls as the duty cycle rises; at the ceiling half the power is lost",
                        "升压方向上，占空比越大效率越低；到变比上限处，一半的功率成了损耗"),
                 T("Efficiency against the duty cycle of the lower switch; conduction loss only",
                   "效率随下管占空比的变化；只计导通损耗"),
                 T(f"Two curves of efficiency in per cent against the duty cycle. The dashed horizontal line at {eta_buck:.1f} per cent is the "
                   f"buck direction with its fixed load, which does not depend on the duty cycle. The solid curve of the boost direction starts near "
                   f"100 per cent, passes {eta_buck:.1f} per cent at a duty cycle of {v(e['boost']['lower_switch_duty']):.1f}, is at 50 per cent where the "
                   "ratio has its ceiling, and falls to zero.",
                   f"效率（百分数）随占空比变化的两条曲线。{eta_buck:.1f} % 处的水平虚线是带固定负载的降压方向，它与占空比无关。"
                   f"升压方向的实线从接近 100 % 开始，占空比 {v(e['boost']['lower_switch_duty']):.1f} 时为 {eta_buck:.1f} %，"
                   "在变比上限处为 50 %，最后降到零。"))
    plot = Plot(fig, 40, 10, 380, 160, (0.0, 1.0), (0.0, 105.0))
    plot.grid([50.0, 100.0], ["50", unit("100", "%")])
    plot.xaxis()
    plot.curve([(0.0, eta_buck), (1.0, eta_buck)], "sec dash")
    plot.curve([(v(r["lower_switch_duty"]), 100 * v(r["efficiency"])) for r in e["curve"]] + [(1.0, 0.0)], "s1 thick")
    top = e["boost"]["ceiling"]
    plot.marker(v(top["lower_switch_duty"]), 100 * v(top["efficiency"]), "s2f")
    plot.label(v(top["lower_switch_duty"]), 100 * v(top["efficiency"]), T("the ceiling", "变比上限"), "end", dx=-8, dy=4)
    plot.xticks([0.0, 0.25, 0.5, 0.75, 1.0], ["0", "0.25", "0.5", "0.75", "1"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("boost direction", "升压方向")), ("dash", "sec", T(f"buck direction: {eta_buck:.1f} %", f"降压方向：{eta_buck:.1f} %"))])
    return fig


# --------------------------------------------------------------------------------------------------- capacitors

@functools.lru_cache(maxsize=None)
def cap() -> dict:
    return cap_lab.analyse()


def log_ticks(plot: Plot, decades, labels) -> None:
    for d in decades:
        plot.fig.line(plot.px(d), plot.y, plot.px(d), plot.y + plot.h, "grid thin")
    plot.xticks(decades, labels)


def fig_cap_impedance() -> Figure:
    c = cap()
    z = c["impedance"]
    f_sw, z_sw = v(c["inputs"]["switching_frequency"]), v(z["at_switching_frequency"])
    fig = Figure(226, T("A real capacitor is a capacitance only at low frequency; at the switching frequency it is mostly a resistor",
                        "实际电容只在低频时才是电容；到了开关频率，它基本上是一只电阻"),
                 T(f"Magnitude of the impedance against frequency, both on logarithmic scales; {1e6 * v(c['inputs']['capacitance']):.0f} {MU}F with "
                   f"{1e3 * v(c['inputs']['esr']):.0f} m{OHM} and {1e9 * v(c['inputs']['esl']):.0f} nH in series, assumed",
                   f"阻抗的模随频率的变化，双对数坐标；{1e6 * v(c['inputs']['capacitance']):.0f} {MU}F，串联 "
                   f"{1e3 * v(c['inputs']['esr']):.0f} m{OHM} 和 {1e9 * v(c['inputs']['esl']):.0f} nH，均为假设值"),
                 T(f"A curve shaped like a wide, flat-bottomed V on logarithmic axes from 100 Hz to 10 MHz. At the left it falls along a "
                   f"dashed straight line, the impedance of the capacitance alone. From about {v(z['capacitance_rules_below']) / 1e3:.0f} kHz it "
                   f"flattens at the series resistance. Above about 1 MHz it rises again with the series inductance. A marked point at "
                   f"{f_sw / 1e3:.0f} kHz lies on the flat part, at {1e3 * z_sw:.0f} milliohms.",
                   f"双对数坐标上从 100 Hz 到 10 MHz 的一条宽而平底的 V 形曲线。左边沿着一条虚直线下降，那是单独电容的阻抗。"
                   f"大约从 {v(z['capacitance_rules_below']) / 1e3:.0f} kHz 起，曲线在串联电阻的数值上变平。约 1 MHz 以上，"
                   f"它又随串联电感上升。{f_sw / 1e3:.0f} kHz 处的标记点落在平坦段上，阻抗为 {1e3 * z_sw:.0f} 毫欧。"))
    plot = Plot(fig, 40, 10, 380, 176, (2.0, 7.0), (-2.2, 1.4))
    for level, label in ((-2.0, "0.01"), (-1.0, "0.1"), (0.0, "1"), (1.0, unit("10", OHM))):
        plot.fig.line(plot.x, plot.py(level), plot.x + plot.w, plot.py(level), "grid thin")
        plot.fig.text(plot.x - kit.units(6), plot.py(level) + size("small") * 0.35, label, "s secf num", "end")
    log_ticks(plot, [2, 3, 4, 5, 6, 7], ["100 Hz", "1 k", "10 k", "100 k", "1 M", "10 M"])
    plot.curve([(math.log10(v(r["frequency"])), math.log10(v(r["capacitance_alone"]))) for r in z["curve"] if v(r["capacitance_alone"]) >= 0.01], "sec dash")
    plot.curve([(math.log10(v(r["frequency"])), math.log10(v(r["magnitude"]))) for r in z["curve"]], "s1 thick")
    plot.marker(math.log10(f_sw), math.log10(z_sw), "s2f")
    plot.label(math.log10(f_sw), math.log10(z_sw), T(f"{f_sw / 1e3:.0f} kHz: {1e3 * z_sw:.0f} m{OHM}", f"{f_sw / 1e3:.0f} kHz：{1e3 * z_sw:.0f} m{OHM}"), "middle", dx=14, dy=-16)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("the real capacitor", "实际电容")), ("dash", "sec", T("its capacitance alone", "只有电容时")),
                ("dot", "s2f", T("switching frequency", "开关频率"))])
    return fig


def esr_row(esr: float) -> dict:
    return next(r for r in cap()["against_esr"] if abs(v(r["esr"]) - esr) < 1e-12)


def fig_cap_ripple(esr: float = 0.06) -> Figure:
    c, row = cap(), esr_row(esr)
    out = cap_lab.output_ripple(v(cap_lab.switching_cell.analyse(simulate=False)["inputs"]["duty"]), v(c["output_capacitor"]["current_peak_to_peak"]),
                                1.0 / v(c["inputs"]["switching_frequency"]), v(c["inputs"]["capacitance"]), esr)
    s = size("small")
    fig = Figure(s * 3.4 + 170.0 + s * 3.6,
                 T("The ripple voltage has two parts: one from the charge and one from the series resistance",
                   "纹波电压由两部分组成：一部分来自电荷，一部分来自串联电阻"),
                 T(f"Output capacitor of the cell over two periods of 10 {MU}s: voltage of the charge, of the series resistance, and their sum",
                   f"开关单元的输出电容，两个 10 {MU}s 周期：电荷引起的电压、串联电阻上的电压以及两者之和"),
                 T("Three curves over two periods, in millivolts about the mean. The voltage of the charge alone is a smooth wave of "
                   "5 millivolts from bottom to top. The voltage across the series resistance is a triangle, a copy of the ripple "
                   "current; its size grows with the resistance. Their sum, drawn thick, is what is measured at the terminals.",
                   "两个周期内的三条曲线，单位为毫伏，以平均值为零点。仅电荷部分引起的电压是一条平滑的波形，峰峰值 5 毫伏。"
                   "串联电阻上的电压是三角波，形状与纹波电流相同，大小随电阻增大。粗线是两者之和，也就是在电容端子上测到的电压。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 170, (0.0, 20.0), (-24.0, 24.0))
    plot.grid([-20.0, -10.0, 10.0, 20.0], [f"{MINUS}20", f"{MINUS}10", "10", unit("20", "mV")])
    two = [(10.0 * (k + x), 1e3 * vc, 1e3 * ve, 1e3 * vt) for k in range(2) for x, _, vc, ve, vt in out["samples"][::4]]
    plot.curve([(x, a) for x, a, _, _ in two], "s3")
    plot.curve([(x, b) for x, _, b, _ in two], "s2")
    plot.curve([(x, t) for x, _, _, t in two], "s1 thick")
    plot.xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", f"20 {MU}s"])
    fig.text(6.0, s * 1.0, T(f"series resistance {1e3 * esr:.0f} m{OHM}: ripple voltage {1e3 * v(row['ripple_voltage']):.1f} mV",
                             f"串联电阻 {1e3 * esr:.0f} m{OHM}：纹波电压 {1e3 * v(row['ripple_voltage']):.1f} mV"), "s")
    fig.text(6.0, s * 2.4, T(f"charge alone {1e3 * v(row['ripple_of_the_charge_alone']):.1f} mV, resistance alone {1e3 * v(row['ripple_of_the_esr_alone']):.1f} mV",
                             f"仅电荷部分 {1e3 * v(row['ripple_of_the_charge_alone']):.1f} mV，仅电阻部分 {1e3 * v(row['ripple_of_the_esr_alone']):.1f} mV"), "s secf")
    fig.cursor = s * 1.4
    fig.legend([("line", "s1", T("ripple voltage", "纹波电压")), ("line", "s3", T("charge alone", "仅电荷部分")), ("line", "s2", T("resistance alone", "仅电阻部分"))])
    return fig


def cap_ripple_step(esr: float) -> dict:
    row = esr_row(esr)
    charge, part, total = (1e3 * v(row[k]) for k in ("ripple_of_the_charge_alone", "ripple_of_the_esr_alone", "ripple_voltage"))
    return {
        "number": esr,
        "value": both(lambda: f"{1e3 * esr:.0f} m{OHM}"),
        "alt": both(lambda: T(f"Series resistance {1e3 * esr:.0f} milliohms: the charge alone gives {charge:.1f} mV, the resistance alone {part:.1f} mV, "
                              f"and the ripple voltage at the terminals is {total:.1f} mV peak to peak.",
                              f"串联电阻 {1e3 * esr:.0f} 毫欧：仅电荷部分引起 {charge:.1f} mV，仅电阻部分引起 {part:.1f} mV，端子上的纹波电压峰峰值为 {total:.1f} mV。")),
        "readouts": [
            {"label": both(lambda: T("Charge alone", "仅电荷部分")), "value": both(lambda: f"{charge:.1f} mV")},
            {"label": both(lambda: T("Resistance alone", "仅电阻部分")), "value": both(lambda: f"{part:.1f} mV")},
            {"label": both(lambda: T("Ripple voltage", "纹波电压")), "value": both(lambda: f"{total:.1f} mV")},
        ],
    }


def fig_cap_currents() -> Figure:
    c = cap()
    out, link = c["output_capacitor"], c["dc_link_capacitor"]
    fig = Figure(262, T("The capacitor at the chopped side of the cell carries far more current than the one behind the inductor",
                        "开关单元被斩波一侧的电容，承载的电流远大于电感后面的那只"),
                 T("Current of the two capacitors of the cell over two periods; positive charges the capacitor",
                   "两个周期内开关单元两只电容的电流；正值表示给电容充电"),
                 T(f"Two curves over two periods. Above, the capacitor at the high-voltage port, the DC link: it is charged with a steady "
                   f"{v(c['waveforms']['dc_link_capacitor'][2]['current']):.2f} A while the upper switch is off and discharged with more than that "
                   f"while it is on; its RMS current is {v(link['current_rms']):.2f} A. Below, on the same scale, the output capacitor: a small "
                   f"triangle with an RMS current of {v(out['current_rms']):.2f} A.",
                   f"两个周期内的两条曲线。上面是高压端口的电容，即直流母线电容：上管关断时以恒定的 "
                   f"{v(c['waveforms']['dc_link_capacitor'][2]['current']):.2f} A 充电，上管导通时以更大的电流放电，电流有效值为 "
                   f"{v(link['current_rms']):.2f} A。下面按同一刻度画出输出电容：一个小三角波，电流有效值 {v(out['current_rms']):.2f} A。"))
    top = Plot(fig, 40, 8, 380, 96, (0.0, 20.0), (-1.7, 1.7))
    top.grid([-1.0, 1.0], [f"{MINUS}1", unit("1", "A")])
    top.curve(corners(c["waveforms"]["dc_link_capacitor"], "current"), "s1 thick")
    low = Plot(fig, 40, 124, 380, 96, (0.0, 20.0), (-1.7, 1.7))
    low.grid([-1.0, 1.0], [f"{MINUS}1", unit("1", "A")])
    low.curve(corners(c["waveforms"]["output_capacitor"], "current"), "s2 thick")
    low.xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", f"20 {MU}s"])
    fig.cursor = size("small") * 1.6
    fig.legend([("line", "s1", T(f"DC-link capacitor: {v(link['current_rms']):.2f} A RMS", f"直流母线电容：有效值 {v(link['current_rms']):.2f} A")),
                ("line", "s2", T(f"output capacitor: {v(out['current_rms']):.2f} A RMS", f"输出电容：有效值 {v(out['current_rms']):.2f} A"))])
    return fig


def hours_text(hours: float) -> str:
    """A lifetime in hours, rounded to a hundred."""
    return f"{round(hours, -2):.0f} h"


def ambient_row(ambient: float) -> dict:
    return next(r for r in cap()["against_ambient"] if abs(v(r["ambient"]) - ambient) < 1e-9)


def fig_cap_lifetime(ambient: float = 65.0) -> Figure:
    c, row = cap(), ambient_row(ambient)
    life, t_rated = v(c["inputs"]["rated_life"]), v(c["inputs"]["rated_temperature"])
    s = size("small")
    fig = Figure(s * 3.4 + 170.0 + s * 3.6,
                 T("Every ten kelvin less in the core doubles the life of an electrolytic capacitor",
                   "电解电容的芯包温度每降低十开尔文，寿命翻一倍"),
                 T(f"Lifetime by the ten-kelvin rule against core temperature, logarithmic scale; {life:.0f} h at {t_rated:.0f} \u00b0C, assumed",
                   f"按十度法则估算的寿命随芯包温度的变化，对数坐标；假设 {t_rated:.0f} \u00b0C 时为 {life:.0f} h"),
                 T(f"A straight line on a logarithmic scale that falls from the upper left to the lower right: the lifetime against the "
                   f"temperature of the core from 40 degrees Celsius up to the rated {t_rated:.0f} degrees, where it ends at {life:.0f} hours and a dashed line marks the rating. A marked point "
                   "shows the DC-link capacitor of the cell at the ambient temperature that is selected.",
                   f"对数坐标上一条从左上降到右下的直线：芯包温度从 40 摄氏度到额定的 {t_rated:.0f} 度时的寿命，终点为 {life:.0f} 小时，虚线标出额定温度。"
                   "标记点是在所选环境温度下开关单元的直流母线电容。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 170, (40.0, 112.0), (2.8, 6.1))
    for level, label in ((3.0, "1 k"), (4.0, "10 k"), (5.0, "100 k"), (6.0, "1 M")):
        plot.fig.line(plot.x, plot.py(level), plot.x + plot.w, plot.py(level), "grid thin")
        plot.fig.text(plot.x - kit.units(6), plot.py(level) + s * 0.35, label, "s secf num", "end")
    plot.xaxis()
    plot.curve([(t, math.log10(cap_lab.lifetime(t, life, t_rated))) for t in (40.0, t_rated)], "s1 thick")
    plot.fig.line(plot.px(t_rated), plot.y, plot.px(t_rated), plot.y + plot.h, "sec dash")
    plot.label(t_rated, 5.85, T("rated", "额定"), "end", dx=-4, cls="s secf")
    core_t, hours = v(row["core_temperature"]), v(row["lifetime"])
    plot.fig.line(plot.px(core_t), plot.py(math.log10(hours)), plot.px(core_t), plot.y + plot.h, "sec dot")
    plot.marker(core_t, math.log10(hours), "s2f")
    plot.xticks([40, 60, 80, 105], ["40", "60", "80", "105 \u00b0C"])
    fig.text(6.0, s * 1.0, T(f"ambient {ambient:.0f} \u00b0C: core {core_t:.1f} \u00b0C", f"环境 {ambient:.0f} \u00b0C：芯包 {core_t:.1f} \u00b0C"), "s")
    fig.text(6.0, s * 2.4, T(f"lifetime {hours_text(hours)}, {v(row['lifetime_years']):.1f} years of continuous operation",
                             f"寿命 {hours_text(hours)}，连续运行 {v(row['lifetime_years']):.1f} 年"), "s secf")
    fig.cursor = s * 1.4
    fig.legend([("line", "s1", T("lifetime, in hours", "寿命（小时）")), ("dot", "s2f", T("the DC-link capacitor", "直流母线电容"))])
    return fig


def cap_lifetime_step(ambient: float) -> dict:
    row = ambient_row(ambient)
    core_t, hours, years = v(row["core_temperature"]), hours_text(v(row["lifetime"])), v(row["lifetime_years"])
    return {
        "number": ambient,
        "value": both(lambda: f"{ambient:.0f} \u00b0C"),
        "alt": both(lambda: T(f"Ambient temperature {ambient:.0f} degrees Celsius: the core is at {core_t:.1f} degrees, and the rule gives a lifetime of "
                              f"{hours}, {years:.1f} years of continuous operation.",
                              f"环境温度 {ambient:.0f} 摄氏度：芯包温度 {core_t:.1f} 度，按法则估算寿命为 {hours}，即连续运行 {years:.1f} 年。")),
        "readouts": [
            {"label": both(lambda: T("Core temperature", "芯包温度")), "value": both(lambda: f"{core_t:.1f} \u00b0C")},
            {"label": both(lambda: T("Lifetime", "寿命")), "value": both(lambda: hours)},
            {"label": both(lambda: T("Continuous operation", "连续运行")), "value": both(lambda: T(f"{years:.1f} years", f"{years:.1f} 年"))},
        ],
    }


def fig_cap_voltage() -> Figure:
    c = cap()
    vol = c["voltage"]
    out, link = vol["at_the_output"], vol["at_the_dc_link"]
    fig = Figure(214, T("Some ceramic capacitors lose much of their capacitance under the voltage they work at",
                        "有些陶瓷电容在工作电压下会失去大部分电容量"),
                 T(f"Share of the nominal capacitance against DC voltage for a ceramic part rated {v(vol['ceramic_rated_voltage']):.0f} V; "
                   "an assumed curve that describes no product",
                   f"额定 {v(vol['ceramic_rated_voltage']):.0f} V 的陶瓷电容，实际电容量占标称值的比例随直流电压的变化；曲线为假设，不代表任何产品"),
                 T(f"A curve that starts at 100 per cent with no voltage and falls, most steeply in its middle part, to below 30 per cent at the rated voltage. "
                   f"Two points are marked: {100 * v(out['share_of_nominal']):.0f} per cent at the {v(out['bias']):.0f} V of the output and "
                   f"{100 * v(link['share_of_nominal']):.0f} per cent at the {v(link['bias']):.0f} V of the DC link. A dashed horizontal line at 100 per "
                   "cent stands for film and electrolytic capacitors, whose capacitance does not depend on the voltage in this way.",
                   f"一条曲线，无电压时为 100 %，随后下降，中段最陡，到额定电压时不足 30 %。标出了两个点：输出端的 {v(out['bias']):.0f} V 处为 "
                   f"{100 * v(out['share_of_nominal']):.0f} %，直流母线的 {v(link['bias']):.0f} V 处为 {100 * v(link['share_of_nominal']):.0f} %。"
                   "100 % 处的水平虚线代表薄膜电容和电解电容，它们的电容量不这样随电压变化。"))
    plot = Plot(fig, 40, 10, 380, 160, (0.0, 25.0), (0.0, 110.0))
    plot.grid([50.0, 100.0], ["50", unit("100", "%")], zero=False)
    plot.xaxis()
    plot.curve([(0.0, 100.0), (25.0, 100.0)], "sec dash")
    plot.curve([(v(r["bias"]), 100 * v(r["share_of_nominal"])) for r in vol["curve"]], "s1 thick")
    for point, anchor, dx in ((out, "start", 8), (link, "end", -6)):
        plot.marker(v(point["bias"]), 100 * v(point["share_of_nominal"]), "s2f")
        plot.label(v(point["bias"]), 100 * v(point["share_of_nominal"]), f"{v(point['bias']):.0f} V: {100 * v(point['share_of_nominal']):.0f} %", anchor, dx=dx, dy=16 if anchor == "end" else -8)
    plot.xticks([0, 5, 10, 15, 20, 25], ["0", "5", "10", "15", "20", "25 V"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("ceramic part, assumed curve", "陶瓷电容，假设曲线")), ("dash", "sec", T("film or electrolytic", "薄膜电容或电解电容"))])
    return fig


FIGURES = {
    "b1-circuit": fig_boost_circuit,
    "b1-duty": fig_boost_duty,
    "b1-ratio": fig_boost_ratio,
    "b1-pulses": fig_boost_pulses,
    "b1-stress": fig_boost_stress,
    "b1-boundary": fig_boost_boundary,
    "e1-circuit": fig_eq_circuit,
    "e1-budget": fig_eq_budget,
    "e1-loadline": fig_eq_loadline,
    "e1-ceiling": fig_eq_ceiling,
    "e1-efficiency": fig_eq_efficiency,
    "k1-impedance": fig_cap_impedance,
    "k1-ripple": fig_cap_ripple,
    "k1-currents": fig_cap_currents,
    "k1-lifetime": fig_cap_lifetime,
    "k1-voltage": fig_cap_voltage,
}

INTERACTIVE = {
    "b1-duty": {
        "parameter": {"id": "duty", "kind": "range", "label": lambda: T("Duty cycle of the switch", "开关的占空比")},
        "steps": boost_lab.DUTIES, "default": 0.5, "frame": fig_boost_duty, "describe": boost_duty_step,
    },
    "e1-ceiling": {
        "parameter": {"id": "duty", "kind": "range", "label": lambda: T("Duty cycle of the lower switch", "下管的占空比")},
        "steps": eq_lab.DUTIES, "default": 0.5, "frame": fig_eq_ceiling, "describe": eq_ceiling_step,
    },
    "k1-ripple": {
        "parameter": {"id": "esr", "kind": "range", "label": lambda: T("Series resistance of the capacitor", "电容的串联电阻")},
        "steps": cap_lab.ESR_STEPS, "default": 0.06, "frame": fig_cap_ripple, "describe": cap_ripple_step,
    },
    "k1-lifetime": {
        "parameter": {"id": "ambient", "kind": "range", "label": lambda: T("Ambient temperature", "环境温度")},
        "steps": cap_lab.AMBIENT_STEPS, "default": 65.0, "frame": fig_cap_lifetime, "describe": cap_lifetime_step,
    },
}


def build() -> dict[str, str]:
    return kit.build(OUT, FIGURES, INTERACTIVE)


if __name__ == "__main__":
    kit.main(__doc__, OUT, "scripts/build_dcdc_figures.py", build())
