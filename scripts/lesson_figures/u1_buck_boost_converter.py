"""Figures of the lesson buck-boost-converter-fundamentals, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import buck_boost_converter as lab  # noqa: E402
from figure_tools import Schematic, sym, Figure, Plot, size, T, both, narrow, v, unit, MINUS, MU

OUT = "assets/power-electronics/buck-boost"
PREFIX = "u1-"


@functools.lru_cache(maxsize=None)
def data() -> dict:
    return lab.analyse()


def fig_circuit() -> Figure:
    d = data()
    i = d["inputs"]
    fig = Figure(170, T("The buck-boost converter: the inductor lies across the line, between a switch and a diode",
                        "Buck-Boost 变换器：电感接在开关节点与公共线之间，一边是开关，一边是二极管"),
                 T(f"{v(i['v_in']):.0f} V in at the left, {MINUS}{v(i['v_out']):.0f} V out at the right: the output is negative against the common line",
                   f"左边输入 {v(i['v_in']):.0f} V，右边输出 {MINUS}{v(i['v_out']):.0f} V：输出相对公共线为负"),
                 T("A circuit. A voltage source at the left feeds a transistor in the upper line. Behind the transistor, at the switch "
                   "node, an inductor goes down to the common line. From the switch node a diode leads on to the right, pointing "
                   "back towards the node, to a capacitor and a load resistor that both return to the common line.",
                   "一个电路。左边的电压源接到上面线路中的一只晶体管。晶体管后面是开关节点，一只电感从这里向下接到公共线。"
                   "从开关节点向右是一只二极管，方向指回开关节点，后面是电容和负载电阻，两者的另一端都接回公共线。"))
    sch = Schematic(fig, y=22.0)
    source = sch.part("source_dc", (2, 5), label=f"{v(i['v_in']):.0f} V", side="left")
    switch = sch.part("mosfet", (8, 2), "left", label=sym("Q"))
    coil = sch.part("inductor", (13, 5), label=sym("L"))
    diode = sch.part("diode", (18, 2), "left", label=sym("D", "1"))
    cap = sch.part("capacitor", (23, 5), label=sym("C"))
    load = sch.part("resistor", (28, 5), label=f"{MINUS}{v(i['v_out']):.0f} V")
    ends = sorted([switch.pin("d"), switch.pin("s")])
    sch.wire(source.pin("p"), (2, 2), ends[0])
    sch.wire(ends[1], (13, 2), diode.pin("k"))
    sch.wire((13, 2), coil.pin("a"))
    sch.wire(diode.pin("a"), (28, 2), load.pin("a"))
    sch.wire((23, 2), cap.pin("a"))
    sch.wire(source.pin("n"), (2, 8), (28, 8), load.pin("b"))
    sch.wire(coil.pin("b"), (13, 8))
    sch.wire(cap.pin("b"), (23, 8))
    sch.node((13, 2))
    sch.draw()
    fig.cursor = size("small") * 0.5
    fig.legend([("dot", "s2f", T("switch node", "开关节点"))])
    return fig


def fig_waveforms(duty: float = 0.3) -> Figure:
    d = data()
    row = next(r for r in d["against_duty_cycle"] if abs(v(r["duty_cycle"]) - duty) < 1e-9)
    period = 1e6 / v(d["inputs"]["frequency"])
    low, high = v(row["inductor_current_valley"]), v(row["inductor_current_peak"])
    s = size("small")
    fig = Figure(s * 3.4 + 150.0, T("A longer on-time raises the output voltage, and the inductor current rises with it",
                                    "导通时间越长，输出电压越高，电感电流也随之增大"),
                 T("Inductor current over two periods at the load current of the lesson; the switch carries it while on, the diode while off",
                   "负载电流取本课数值时两个周期内的电感电流；开关导通时电流走开关，关断时走二极管"),
                 T("The inductor current over two periods: it rises in a straight line while the switch is on and falls in a straight "
                   "line while the diode conducts. The rising piece is drawn in the colour of the switch and the falling piece in that of the diode. "
                   "With a larger duty cycle the whole curve lies higher.",
                   "两个周期内的电感电流：开关导通时沿直线上升，二极管导通时沿直线下降。上升段用开关的颜色画，下降段用二极管的颜色画。"
                   "占空比越大，整条曲线越高。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 150, (0.0, 2.0 * period), (0.0, 10.0))
    plot.grid([2.0, 4.0, 6.0, 8.0], ["2", "4", "6", unit("8", "A")])
    plot.xaxis()
    for k in range(2):
        t0 = k * period
        plot.curve([(t0, low), (t0 + duty * period, high)], "s1 thick")
        plot.curve([(t0 + duty * period, high), (t0 + period, low)], "s2 thick")
    plot.xticks([0.0, 5.0, 10.0, 15.0, 20.0], ["0", "5", "10", "15", f"20 {MU}s"])
    fig.text(6.0, s * 1.0, T(f"Duty cycle {duty:.1f}: {MINUS}{v(row['output_voltage']):.1f} V at the output",
                             f"占空比 {duty:.1f}：输出 {MINUS}{v(row['output_voltage']):.1f} V"), "s")
    # In the narrow edition the line is worded shorter, so that it ends inside the canvas at the size of a phone's text.
    fig.text(6.0, s * 2.4, T(f"inductor average {v(row['inductor_current']):.2f} A; devices block {v(row['blocking_voltage']):.1f} V" if narrow() else
                             f"inductor {v(row['inductor_current']):.2f} A on average; the devices block {v(row['blocking_voltage']):.1f} V",
                             f"电感电流平均 {v(row['inductor_current']):.2f} A；器件阻断 {v(row['blocking_voltage']):.1f} V"), "s secf")
    fig.cursor = s * 0.8
    fig.legend([("line", "s1", T("switch on", "开关导通")), ("line", "s2", T("diode conducts", "二极管导通"))])
    return fig


def waveform_step(duty: float) -> dict:
    row = next(r for r in data()["against_duty_cycle"] if abs(v(r["duty_cycle"]) - duty) < 1e-9)
    out, mean, block = v(row["output_voltage"]), v(row["inductor_current"]), v(row["blocking_voltage"])
    return {
        "number": duty,
        "value": both(lambda: f"{duty:.1f}"),
        "alt": both(lambda: T(f"Duty cycle of {duty:.1f}: the output is {MINUS}{out:.1f} V, the inductor carries {mean:.2f} A on average, and switch and diode block {block:.1f} V.",
                              f"占空比 {duty:.1f}：输出为 {MINUS}{out:.1f} V，电感电流平均 {mean:.2f} A，开关和二极管阻断 {block:.1f} V。")),
        "readouts": [
            {"label": both(lambda: T("Output voltage", "输出电压")), "value": both(lambda: f"{MINUS}{out:.1f} V")},
            {"label": both(lambda: T("Inductor current, average", "电感电流平均值")), "value": both(lambda: f"{mean:.2f} A")},
            {"label": both(lambda: T("Switch and diode block", "开关和二极管阻断")), "value": both(lambda: f"{block:.1f} V")},
        ],
    }


def fig_ratio() -> Figure:
    d = data()
    point = d["operating_point"]
    ratio = v(d["inputs"]["v_out"]) / v(d["inputs"]["v_in"])
    fig = Figure(196, T("One converter covers both sides of one: below it like a buck, above it like a boost",
                        "一个变换器覆盖 1 的两侧：低于 1 时像 Buck，高于 1 时像 Boost"),
                 T("Output voltage over input voltage against the duty cycle, ideal and in continuous conduction", "理想情况、连续导通时，输出电压与输入电压之比随占空比的变化"),
                 T(f"Three curves against the duty cycle. The buck converter is a straight line from zero to one. The boost converter starts at one "
                   f"and rises ever more steeply. The buck-boost converter starts at zero, passes one at a duty cycle of one half and rises ever more "
                   f"steeply. A marker stands on it at a duty cycle of {v(point['duty_cycle']):.2f} and a ratio of {ratio:.1f}.",
                   f"随占空比变化的三条曲线。Buck 变换器是从 0 到 1 的直线。Boost 变换器从 1 出发，越升越陡。Buck-Boost 变换器从 0 出发，"
                   f"在占空比为一半处经过 1，然后越升越陡。它上面的标记点位于占空比 {v(point['duty_cycle']):.2f}、比值 {ratio:.1f}。"))
    plot = Plot(fig, 40, 14, 380, 140, (0.0, 0.85), (0.0, 5.2))
    plot.grid([1.0, 2.0, 3.0, 4.0, 5.0], ["1", "2", "3", "4", "5"])
    plot.xaxis()
    xs = [k / 100.0 for k in range(0, 86)]
    plot.curve([(x, x) for x in xs], "s3")
    plot.curve([(x, 1.0 / (1.0 - x)) for x in xs if 1.0 / (1.0 - x) <= 5.2], "s4")
    plot.curve([(x, x / (1.0 - x)) for x in xs if x / (1.0 - x) <= 5.2], "s1 thick")
    plot.marker(v(point["duty_cycle"]), ratio, "s2f")
    plot.xticks([0.0, 0.2, 0.4, 0.6, 0.8], ["0", "0.2", "0.4", "0.6", "0.8"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", "Buck-Boost"), ("line", "s3", "Buck"), ("line", "s4", "Boost"), ("dot", "s2f", T("design point", "设计点"))])
    return fig


def fig_compare() -> Figure:
    d = data()
    task = d["same_task"]
    i = d["inputs"]
    pairs = ((T("inductor, A", "电感电流，A"), "inductor_current", 2), (T("blocking, V", "阻断电压，V"), "blocking_voltage", 0),
             (T("switch RMS, A", "开关有效值，A"), "switch_current_rms", 2))
    fig = Figure(196, T("For the same task the buck-boost converter asks more of the inductor and the switch", "完成同一任务，Buck-Boost 变换器对电感和开关的要求更高"),
                 T(f"{v(i['v_out']):.0f} V and {v(i['load_current']):.1f} A from {v(i['v_in']):.0f} V: buck converter against buck-boost converter",
                   f"由 {v(i['v_in']):.0f} V 得到 {v(i['v_out']):.0f} V、{v(i['load_current']):.1f} A：Buck 变换器与 Buck-Boost 变换器对比"),
                 T("Three pairs of bars, each scaled to the larger of its two values. "
                   + " ".join(f"{name.split(',')[0].capitalize()}: buck {v(task['buck'][key]):.{digits}f}, buck-boost {v(task['buck_boost'][key]):.{digits}f}." for name, key, digits in
                              ((n if isinstance(n, str) else n, k, g) for n, k, g in (("inductor current", "inductor_current", 2), ("blocking voltage", "blocking_voltage", 0),
                                                                                     ("switch current RMS", "switch_current_rms", 2)))),
                   "三组柱，每组按其中较大的值归一。"
                   + "".join(f"{name}：Buck {v(task['buck'][key]):.{digits}f}，Buck-Boost {v(task['buck_boost'][key]):.{digits}f}。" for name, key, digits in
                             (("电感电流", "inductor_current", 2), ("阻断电压", "blocking_voltage", 0), ("开关电流有效值", "switch_current_rms", 2)))))
    plot = Plot(fig, 40, 14, 380, 120, (0.0, 3.0), (0.0, 1.25))
    plot.xaxis()
    for k, (name, key, digits) in enumerate(pairs):
        a, b = v(task["buck"][key]), v(task["buck_boost"][key])
        for offset, value, cls in ((-0.17, a, "s3f"), (0.17, b, "s1f")):
            plot.bar(k + 0.5 + offset, value / max(a, b), 34.0, cls)
            fig.text(plot.px(k + 0.5 + offset), plot.py(value / max(a, b)) - 5, f"{value:.{digits}f}", "s num", "middle")
    plot.xticks([k + 0.5 for k in range(3)], [name for name, _, _ in pairs])
    fig.cursor = size("small") * 0.8
    fig.legend([("box", "s3f", "Buck"), ("box", "s1f", "Buck-Boost")])
    return fig


def fig_price() -> Figure:
    d = data()
    rows = d["against_duty_cycle"]
    point = d["operating_point"]
    here = v(point["inductor_current_average"]) / v(d["inputs"]["load_current"])
    fig = Figure(196, T("A high duty cycle is paid for in current and in voltage alike", "占空比高，电流和电压都要付出代价"),
                 T("Inductor current over load current, which is also the blocking voltage over the input voltage, against the duty cycle",
                   "电感电流与负载电流之比（也等于阻断电压与输入电压之比）随占空比的变化"),
                 T("One curve that starts at one and rises ever more steeply with the duty cycle: " + ", ".join(
                     f"{v(r['buck_boost']['inductor_current_over_output_current']):.2f} at {v(r['duty_cycle']):.1f}" for r in rows[::2]) + ".",
                   "一条从 1 出发、随占空比越升越陡的曲线：" + "，".join(
                       f"占空比 {v(r['duty_cycle']):.1f} 时为 {v(r['buck_boost']['inductor_current_over_output_current']):.2f}" for r in rows[::2]) + "。"))
    plot = Plot(fig, 40, 14, 380, 140, (0.0, 0.85), (0.0, 5.5))
    plot.grid([1.0, 2.0, 3.0, 4.0, 5.0], ["1", "2", "3", "4", "5"])
    plot.xaxis()
    plot.curve([(k / 100.0, 1.0 / (1.0 - k / 100.0)) for k in range(0, 82)], "s1 thick")
    for r in rows:
        plot.marker(v(r["duty_cycle"]), v(r["buck_boost"]["inductor_current_over_output_current"]), "s1f")
    plot.marker(v(point["duty_cycle"]), here, "s2f")
    plot.label(v(point["duty_cycle"]), here, f"{here:.1f}", "middle", dy=-10.0)
    plot.xticks([0.0, 0.2, 0.4, 0.6, 0.8], ["0", "0.2", "0.4", "0.6", "0.8"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("both ratios", "两个比值")), ("dot", "s1f", T("steps of Figure 2", "图 2 的各档")), ("dot", "s2f", T("design point", "设计点"))])
    return fig


FIGURES = {"u1-circuit": fig_circuit, "u1-waveforms": fig_waveforms, "u1-ratio": fig_ratio, "u1-compare": fig_compare, "u1-price": fig_price}

INTERACTIVE = {
    "u1-waveforms": {"parameter": {"id": "duty-cycle", "kind": "range", "label": lambda: T("Duty cycle", "占空比")},
                     "steps": lab.DUTIES, "default": 0.3, "frame": fig_waveforms, "describe": waveform_step},
}
