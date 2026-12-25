"""Figures of the lesson boost-converter-fundamentals, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import boost_converter as boost_lab  # noqa: E402
from figure_tools import Schematic, sym, Figure, Plot, size, T, both, v, unit, MINUS, MU, OMEGA
from _dcdc import corners

OUT = "assets/power-electronics/dc-dc-steady-state"
PREFIX = "b1-"


@functools.lru_cache(maxsize=None)
def boost() -> dict:
    return boost_lab.analyse()


def boost_row(duty: float) -> dict:
    return next(r for r in boost()["against_duty"] if abs(v(r["duty"]) - duty) < 1e-9)


def fig_boost_circuit() -> Figure:
    b = boost()
    v_in, v_out = v(b["inputs"]["v_in"]), v(b["operating_point"]["output_voltage"])
    fig = Figure(170, T("The boost converter: the inductor sits at the input, and a diode feeds the output",
                        "Boost 变换器：电感在输入侧，二极管向输出供电"),
                 T(f"{v_in:.0f} V in at the left, {v_out:.0f} V out at the right", f"左边输入 {v_in:.0f} V，右边输出 {v_out:.0f} V"),
                 T("A circuit. A voltage source at the left feeds an inductor. The far end of the inductor is the switch node. From the "
                   "switch node a transistor goes down to the return line, and a diode goes on to the right, to a capacitor and a load "
                   "resistor that both return to the same line.",
                   "一个电路。左边的电压源接到电感，电感的另一端是开关节点。从开关节点向下经一只晶体管接到公共地线，"
                   "向右经一只二极管接到电容和负载电阻，电容和负载的另一端都接回同一条公共地线。"))
    sch = Schematic(fig, y=22.0)
    source = sch.part("source_dc", (2, 5), label=f"{v_in:.0f} V", side="left")
    coil = sch.part("inductor", (8, 2), "left", label=sym("L"))
    switch = sch.part("mosfet", (13, 5), label=sym("Q"))
    diode = sch.part("diode", (18, 2), "right", label=sym("D"))
    cap = sch.part("capacitor", (23, 5), label=sym("C"))
    load = sch.part("resistor", (28, 5), label=f"{v_out:.0f} V")
    sch.wire(source.pin("p"), (2, 2), coil.pin("a"))
    sch.wire(coil.pin("b"), (13, 2), diode.pin("a"))
    sch.wire((13, 2), switch.pin("d"))
    sch.wire(diode.pin("k"), (28, 2), load.pin("a"))
    sch.wire((23, 2), cap.pin("a"))
    sch.wire(source.pin("n"), (2, 8), (28, 8), load.pin("b"))
    sch.wire(switch.pin("s"), (13, 8))
    sch.wire(cap.pin("b"), (23, 8))
    sch.node((13, 2))
    sch.draw()
    fig.cursor = size("small") * 0.5
    fig.legend([("dot", "s2f", T("switch node", "开关节点"))])
    return fig


def fig_boost_duty(duty: float = 0.5) -> Figure:
    row = boost_row(duty)
    op = row["operating_point"]
    v_in = v(boost()["inputs"]["v_in"])
    out, current, ripple = v(op["output_voltage"]), v(op["inductor_current"]), v(op["inductor_ripple"])
    s = size("small")
    fig = Figure(84.0 + 88.0 + s * 6.4,
                 T("The longer the switch is on, the larger the voltage the inductor needs against it to give the volt-seconds back",
                   "开关导通的时间越长，电感就需要越大的反向电压才能把伏秒还回去"),
                 T(f"Inductor voltage and inductor current over two periods of 10 {MU}s; source {v_in:.0f} V, load 19.2 {OMEGA}",
                   f"两个 10 {MU}s 周期内的电感电压和电感电流；电源 {v_in:.0f} V，负载 19.2 {OMEGA}"),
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
    fig.legend([("line", cls, (f"{v(load):.1f} {OMEGA}" if v(load) < 100 else f"{v(load):.0f} {OMEGA}") + T(": ", "：") + f"{v(op['output_voltage']):.1f} V" + T(", ", "，") + name)
                for (load, op, _, cls), name in zip(rows, names)])
    return fig


FIGURES = {
    "b1-circuit": fig_boost_circuit,
    "b1-duty": fig_boost_duty,
    "b1-ratio": fig_boost_ratio,
    "b1-pulses": fig_boost_pulses,
    "b1-stress": fig_boost_stress,
    "b1-boundary": fig_boost_boundary,
}

INTERACTIVE = {
    "b1-duty": {
        "parameter": {"id": "duty", "kind": "range", "label": lambda: T("Duty cycle of the switch", "开关的占空比")},
        "steps": boost_lab.DUTIES, "default": 0.5, "frame": fig_boost_duty, "describe": boost_duty_step,
    },
}
