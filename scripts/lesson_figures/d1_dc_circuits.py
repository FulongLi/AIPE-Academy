"""Figures of the lesson "DC circuit fundamentals" (a module of scripts/build_lesson_figures.py).

Every number is what labs/foundations/dc_circuits.py computes with its default example. The figure d1-divider is
interactive: one frame per load on the divider, on one canvas. The circuits are drawn with the schematic kit.
"""
from __future__ import annotations

import functools

import dc_circuits as lab_module
from figure_tools import MINUS, OMEGA, Figure, Plot, Schematic, T, both, narrow, size, sym, unit, units, v

OUT = "assets/foundations/dc-circuits"
PREFIX = "d1-"
DEFAULT_LOAD = 4.8


@functools.lru_cache(maxsize=None)
def lab() -> dict:
    return lab_module.default_example()


def trim(value: float, digits: int = 1) -> str:
    """A number as the lesson prints it: 12, 9.6, 2.5, 144, 0.2."""
    text = f"{value:.{digits}f}"
    return (text.rstrip("0").rstrip(".") if "." in text else text).replace("-", MINUS)


def fig_loop() -> Figure:
    ohm = lab()["ohm"]
    volts, amps, ohms, watts = trim(v(ohm["voltage"])), trim(v(ohm["current"])), trim(v(ohm["resistance"])), trim(v(ohm["power"]))
    fig = Figure(150, T(f"One loop: the source holds {volts} V across the resistor, and {amps} A flows round",
                        f"一个回路：电源在电阻两端保持 {volts} V，{amps} A 的电流沿回路流动"),
                 T(f"A source of {volts} V and a resistor of {ohms} {OMEGA}, the load of the small converter, with the current arrow and the polarity",
                   f"{volts} V 的电源和 {ohms} {OMEGA} 的电阻（小型变换器的负载），标出电流箭头和电压极性"),
                 T(f"A circuit with one loop. A DC source of {volts} volts stands at the left and a resistor R of {ohms} ohms at the right; "
                   f"two wires join them at the top and at the bottom. An arrow above the upper wire points from the source to the "
                   f"resistor: the current, {amps} amperes. A plus sign marks the upper end of the resistor and a minus sign its lower "
                   f"end. The resistor takes {watts} watts.",
                   f"只有一个回路的电路。左边是 {volts} 伏的直流电源，右边是 {ohms} 欧的电阻 R，上下两条导线把它们连起来。"
                   f"上方导线上面的箭头从电源指向电阻，表示 {amps} 安的电流。电阻上端标正号，下端标负号。电阻吸收 {watts} 瓦。"))
    sch = Schematic(fig, y=14.0)
    source = sch.part("source_dc", (2, 7), label=sym("V"), value=f"{volts} V", side="left")
    res = sch.part("resistor", (14, 7), label=sym("R"), value=f"{ohms} {OMEGA}", side="left")
    sch.wire(source.pin("p"), (2, 4), (14, 4), res.pin("a"))
    sch.wire(res.pin("b"), (14, 10), (2, 10), source.pin("n"))
    sch.arrow((6, 3.5), (10, 3.5), sym("i") + f" = {amps} A", side="above")
    sch.label((14.5, 5.5), "+", "right", "")
    sch.label((14.5, 7), sym("v") + f" = {volts} V", "right", "")
    sch.label((14.5, 8.5), MINUS, "right", "")
    sch.draw()
    fig.cursor = size("small") * 0.4
    fig.note(T(f"The resistor takes {volts} V × {amps} A = {watts} W and turns it into heat.",
               f"电阻吸收 {volts} V × {amps} A = {watts} W，并把它变成热。"))
    return fig


def fig_directions() -> Figure:
    ohm = lab()["ohm"]
    volts, amps, watts = trim(v(ohm["voltage"])), trim(v(ohm["current"])), trim(v(ohm["power"]))
    fig = Figure(400 if narrow() else 190,
                 T("Count the current into the terminal marked plus: then a positive power is power taken",
                   "把电流的方向取为流入标正号的端子：这样功率为正就表示吸收功率"),
                 T("The same reference marks on the resistor and on the source of Figure 1: the plus sign, and the arrow of the current into it",
                   "在图 1 的电阻和电源上画同样的参考标记：正号，以及流入正号端的电流箭头"),
                 T(f"Two elements, each with two terminals, a plus sign at the upper terminal, a minus sign at the lower one and an "
                   f"arrow that points into the upper terminal. For the resistor the voltage is {volts} volts and the current so "
                   f"counted is plus {amps} amperes, so the power is plus {watts} watts: it takes power. For the source the voltage is "
                   f"the same, the current so counted is minus {amps} amperes, and the power is minus {watts} watts: it delivers power.",
                   f"两个元件，各有两个端子：上端标正号，下端标负号，箭头指向上端子。对电阻，电压为 {volts} 伏，按这个方向计的电流为正 {amps} 安，"
                   f"所以功率为正 {watts} 瓦：它吸收功率。对电源，电压相同，按这个方向计的电流为负 {amps} 安，功率为负 {watts} 瓦：它发出功率。"))
    sch = Schematic(fig, y=16.0)
    for k, (dx, dy) in enumerate(((0.0, 0.0), (0.0, 15.0) if narrow() else (22.0, 0.0))):
        kind = "resistor" if k == 0 else "source_dc"
        sign = "+" if k == 0 else MINUS
        part = sch.part(kind, (9 + dx, 6 + dy), label=T("resistor", "电阻") if k == 0 else T("source", "电源"),
                        value=sym("v") + f" = {volts} V", side="right")
        top = sch.terminal((9 + dx, 2 + dy), "+", "left")
        low = sch.terminal((9 + dx, 10 + dy), MINUS, "left")
        sch.wire(top, part.pin("a" if k == 0 else "p"))
        sch.wire(part.pin("b" if k == 0 else "n"), low)
        sch.arrow((10 + dx, 2.2 + dy), (10 + dx, 3.8 + dy))
        sch.label((10.5 + dx, 2.8 + dy), sym("i") + f" = {sign}{amps} A", "right")
        note = sym("p") + f" = {sign}{watts} W" + T(": ", "：") + (T("power taken", "吸收功率") if k == 0 else T("power delivered", "发出功率"))
        sch.frame(-1.0 + dx, 0.0 + dy, 19.0 + dx, 12.0 + dy, note)
    sch.draw()
    return fig


def fig_ohm() -> Figure:
    ohm = lab()["ohm"]
    volts, amps, ohms, watts = v(ohm["voltage"]), v(ohm["current"]), v(ohm["resistance"]), v(ohm["power"])
    small = lab_module.DIVIDER_RESISTANCE
    fig = Figure(226, T(f"A resistor is a straight line through zero: {trim(volts)} V across {trim(ohms)} {OMEGA} drives {trim(amps)} A",
                        f"电阻是一条过原点的直线：{trim(ohms)} {OMEGA} 两端加 {trim(volts)} V，流过 {trim(amps)} A"),
                 T(f"Voltage in volts against current in amperes for two resistors; the shaded area is the power of the {trim(ohms)} {OMEGA} load",
                   f"两只电阻的电压（伏）随电流（安）的变化；阴影面积是 {trim(ohms)} {OMEGA} 负载的功率"),
                 T(f"Two straight lines through the origin, voltage upwards and current to the right. The steeper line belongs to "
                   f"{trim(ohms)} ohms and passes through {trim(amps)} amperes at {trim(volts)} volts, where a dot marks the load of the "
                   f"small converter. The rectangle between that dot and the axes is shaded: its area, voltage times current, is "
                   f"{trim(watts)} watts. The flatter line belongs to {trim(small)} ohms: the same current needs half the voltage.",
                   f"两条过原点的直线，纵轴是电压，横轴是电流。较陡的一条对应 {trim(ohms)} 欧，经过 {trim(amps)} 安、{trim(volts)} 伏的一点，"
                   f"这一点用圆点标出，是小型变换器的负载。圆点与两轴之间的矩形涂了阴影：它的面积是电压乘电流，即 {trim(watts)} 瓦。"
                   f"较平的一条对应 {trim(small)} 欧：同样的电流只需要一半的电压。"))
    top_current = 5.0
    plot = Plot(fig, 40, 12, 380, 160, (0.0, 5.4), (0.0, 26.0))
    plot.grid([6.0, 12.0, 18.0, 24.0], ["6", "12", "18", unit("24", "V")])
    plot.area([(0.0, volts), (amps, volts)], "t1")
    line = lambda r: [(x, v(lab_module.ohm(i=x, r=r)["voltage"])) for x in (0.0, top_current)]
    plot.curve(line(small), "s2 thick")
    plot.curve(line(ohms), "s1 thick")
    fig.line(plot.px(amps), plot.py(0.0), plot.px(amps), plot.py(volts), "sec dash")
    fig.line(plot.px(0.0), plot.py(volts), plot.px(amps), plot.py(volts), "sec dash")
    plot.marker(amps, volts)
    product = f"{trim(watts)} W" if narrow() else f"{trim(volts)} V × {trim(amps)} A = {trim(watts)} W"
    plot.label(amps, 0.0, product, "end", dx=-units(8), dy=-units(4))
    at = 4.2
    plot.label(at, v(lab_module.ohm(i=at, r=ohms)["voltage"]), f"{trim(ohms)} {OMEGA}", "end", dx=-units(6), dy=-units(5))
    plot.label(at, v(lab_module.ohm(i=at, r=small)["voltage"]), f"{trim(small)} {OMEGA}", "start", dx=units(2), dy=size("small") * 1.4)
    plot.xaxis()
    plot.xticks([0, 2.5, 5], ["0", "2.5", "5 A"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"{trim(ohms)} {OMEGA}: the load", f"{trim(ohms)} {OMEGA}：负载")),
                ("line", "s2", T(f"{trim(small)} {OMEGA}: a smaller resistor", f"{trim(small)} {OMEGA}：较小的电阻")),
                ("box", "t1", T(f"power, {trim(watts)} W", f"功率 {trim(watts)} W"))])
    return fig


def fig_kirchhoff() -> Figure:
    balance = lab()["power_balance"]
    source, top, bottom, load = (trim(v(balance[key])) for key in ("input_voltage", "r_top", "r_bottom", "load_resistance"))
    out, across = trim(v(balance["output_voltage"])), trim(v(balance["top_voltage"]))
    i_top, i_bottom, i_load = (trim(v(balance[key])) for key in ("top_current", "bottom_current", "load_current"))
    fig = Figure(180, T(f"At the node {i_top} A arrives and {i_bottom} A + {i_load} A leave; round the loop {source} V = {across} V + {out} V",
                        f"节点处流入 {i_top} A，流出 {i_bottom} A + {i_load} A；沿回路 {source} V = {across} V + {out} V"),
                 T(f"A source of {source} V, two resistors of {top} {OMEGA} and a load of {load} {OMEGA}, with the currents and the polarity of every voltage",
                   f"{source} V 的电源、两只 {top} {OMEGA} 的电阻和 {load} {OMEGA} 的负载，标出各电流和每个电压的极性"),
                 T(f"A circuit. A DC source of {source} volts feeds a resistor R1 of {top} ohms along the upper wire. Behind it, at a "
                   f"marked node, a resistor R2 of {bottom} ohms and a load resistor of {load} ohms stand side by side between the upper "
                   f"and the lower wire. Arrows show {i_top} amperes arriving at the node through R1, {i_bottom} amperes leaving down "
                   f"through R2 and {i_load} amperes leaving through the load. Every resistor carries a plus sign at the end where its current "
                   f"enters and a minus sign at the other end.",
                   f"一个电路。{source} 伏的直流电源沿上方导线接 {top} 欧的电阻 R1。在它后面一个标出的节点处，{bottom} 欧的电阻 R2 和 "
                   f"{load} 欧的负载电阻并排接在上下两条导线之间。箭头表示 {i_top} 安经 R1 流入节点，{i_bottom} 安经 R2 向下流出，"
                   f"{i_load} 安经负载流出。每只电阻在电流流入的一端标正号，另一端标负号。"))
    # The phone edition has no room for the values beside the names: the subtitle states them.
    ohms = lambda text: None if narrow() else f"{text} {OMEGA}"
    sch = Schematic(fig, y=14.0)
    src = sch.part("source_dc", (2, 7), label=sym("V"), value=f"{source} V", side="left")
    r1 = sch.part("resistor", (8, 4), "left", label=sym("R", "1"), value=ohms(top))
    r2 = sch.part("resistor", (16, 7), label=sym("R", "2"), value=ohms(bottom))
    rl = sch.part("resistor", (25, 7), label=sym("R", "L"), value=ohms(load))
    sch.wire(src.pin("p"), (2, 4), r1.pin("a"))
    sch.wire(r1.pin("b"), sch.node((16, 4)), (25, 4), rl.pin("a"))
    sch.wire((16, 4), r2.pin("a"))
    sch.wire(rl.pin("b"), (25, 10), (2, 10), src.pin("n"))
    sch.wire(r2.pin("b"), (16, 10))
    sch.arrow((11, 3.5), (15, 3.5), f"{i_top} A", side="above")
    sch.arrow((15, 5.4), (15, 8.6), f"{i_bottom} A", side="left")
    sch.arrow((24, 5.4), (24, 8.6), f"{i_load} A", side="left")
    # The polarity of every voltage: plus where the current enters a resistor.
    sch.label((6, 4), "+", "below", "")
    sch.label((10, 4), MINUS, "below", "")
    for x in (16, 25):
        sch.label((x + 0.5, 5.3), "+", "right", "")
        sch.label((x + 0.5, 8.7), MINUS, "right", "")
    sch.draw()
    fig.cursor = size("small") * 0.4
    fig.note(T(f"Voltages: {across} V across the resistor in the upper wire and {out} V across each upright one add up to the {source} V of the source.",
               f"电压：上方导线中的电阻两端 {across} V，两只竖立的电阻两端各 {out} V，加起来就是电源的 {source} V。"))
    return fig


def load_row(load: float | None) -> dict:
    return next(row for row in lab()["against_load"] if (row["load_resistance"] is None) == (load is None)
                and (load is None or v(row["load_resistance"]) == load))


def load_name(load: float | None) -> str:
    return T("no load", "空载") if load is None else f"{trim(load)} {OMEGA}"


def load_readouts(load: float | None) -> tuple[str, str, str]:
    """Output voltage, load current and efficiency of a step, as the frame and the read-outs print them."""
    row = load_row(load)
    return f"{trim(v(row['output_voltage']))} V", f"{v(row['load_current']):.2f} A", f"{trim(100 * v(row['efficiency']))} %"


def fig_divider(load: float | None = DEFAULT_LOAD) -> Figure:
    row, rows = load_row(load), lab()["against_load"]
    open_voltage = v(rows[0]["output_voltage"])
    most = max(v(r["source_power"]) for r in rows)
    volts, amps, share = load_readouts(load)
    source_power, load_power = trim(v(row["source_power"])), trim(v(row["load_power"]))
    default = load_row(DEFAULT_LOAD)
    s = size("small")
    top = 3.0 * s + 8.0
    bar, gap = 26.0, 4.2 * s
    fig = Figure(top + 2 * bar + 2 * gap + 1.8 * s,
                 T("The more current the load draws, the lower the output, and most of the power stays in the divider",
                   "负载取用的电流越大，输出电压越低，而大部分功率都留在分压器里"),
                 T(f"Output voltage in volts and the power drawn from the {trim(v(row['input_voltage']))} V source in watts, for one load on the divider",
                   f"分压器接一个负载时的输出电压（伏）和从 {trim(v(row['input_voltage']))} V 电源取用的功率（瓦）"),
                 T(f"Two horizontal bars for a load of {trim(DEFAULT_LOAD)} ohms on a divider of two {trim(v(row['r_top']))} ohm resistors. "
                   f"The upper bar is the output voltage: {trim(v(default['output_voltage']))} volts, short of a dashed mark at "
                   f"{trim(open_voltage)} volts, the output without load. The lower bar is the power from the source, "
                   f"{trim(v(default['source_power']))} watts, in three parts: {trim(v(default['load_power']))} watts in the load, "
                   f"{trim(v(default['bottom_power']))} watts in the lower resistor and {trim(v(default['top_power']))} watts in the upper resistor.",
                   f"两条水平条，对应两只 {trim(v(row['r_top']))} 欧电阻组成的分压器接 {trim(DEFAULT_LOAD)} 欧负载的情况。上面一条是输出电压："
                   f"{trim(v(default['output_voltage']))} 伏，没有到达 {trim(open_voltage)} 伏处的虚线，那是空载时的输出。下面一条是电源送出的功率 "
                   f"{trim(v(default['source_power']))} 瓦，分成三段：负载 {trim(v(default['load_power']))} 瓦，下电阻 "
                   f"{trim(v(default['bottom_power']))} 瓦，上电阻 {trim(v(default['top_power']))} 瓦。"),
                 fixed=True)
    name = load_name(load)
    fig.text(6.0, s * 1.0, T(f"load {name}: output {volts}, {amps}" if narrow() else f"load: {name}; output {volts}, load current {amps}", f"负载：{name}；输出 {volts}，负载电流 {amps}"), "s")
    fig.text(6.0, s * 2.45, T(f"efficiency {share}: {load_power} W of {source_power} W" if narrow() else f"efficiency {share}: {load_power} W of {source_power} W reach the load",
                              f"效率 {share}：{source_power} W 中有 {load_power} W 到达负载"), "s")
    # The output voltage.
    y1 = top + 1.3 * s
    fig.text(6.0, y1 - 0.5 * s, T("output voltage", "输出电压"), "s secf")
    plot = Plot(fig, 6, y1, 414, bar, (0.0, open_voltage * 1.12), (0.0, 1.0))
    fig.fill_rect(plot.px(0.0), y1, plot.px(v(row["output_voltage"])) - plot.px(0.0), bar, "s1f", units(2))
    fig.line(plot.px(open_voltage), y1 - units(4), plot.px(open_voltage), y1 + bar + units(4), "sec dash")
    plot.xaxis()
    plot.xticks([0, 3, 6, 9, 12], ["0", "3", "6", "9", "12 V"])
    # Where the power of the source goes.
    y2 = y1 + bar + gap
    fig.text(6.0, y2 - 0.5 * s, T("power from the source", "电源送出的功率"), "s secf")
    power = Plot(fig, 6, y2, 414, bar, (0.0, most * 1.04), (0.0, 1.0))
    start = 0.0
    for key, cls in (("load_power", "s3f"), ("bottom_power", "s4f"), ("top_power", "s2f")):
        width = v(row[key])
        if width > 0.0:
            fig.fill_rect(power.px(start), y2, power.px(start + width) - power.px(start), bar, cls)
        start += width
    power.xaxis()
    power.xticks([0, 60, 120, 180], ["0", "60", "120", "180 W"])
    fig.cursor = s * 0.6
    fig.legend([("box", "s3f", T("in the load", "负载")), ("box", "s4f", T("lost in the lower resistor", "下电阻的损耗")),
                ("box", "s2f", T("lost in the upper resistor", "上电阻的损耗")), ("dash", "sec", T("output without load", "空载输出"))])
    return fig


def divider_step(load: float | None) -> dict:
    row = load_row(load)

    def alt() -> str:
        volts, amps, share = load_readouts(load)
        source_power, load_power = trim(v(row["source_power"])), trim(v(row["load_power"]))
        if load is None:
            return T(f"No load: the output is {volts}, and the source still delivers {source_power} W, all of it lost in the two resistors.",
                     f"空载：输出为 {volts}，电源仍然送出 {source_power} W，全部损耗在两只电阻里。")
        return T(f"Load {load_name(load)}: the output sags to {volts} at {amps}. Of {source_power} W from the source, {load_power} W "
                 f"reach the load, an efficiency of {share}.",
                 f"负载 {load_name(load)}：输出降到 {volts}，负载电流 {amps}。电源送出 {source_power} W，其中 {load_power} W 到达负载，效率 {share}。")

    return {
        "number": 0.0 if load is None else round(1.0 / load, 6),
        "value": both(lambda: load_name(load)),
        "alt": both(alt),
        "readouts": [
            {"label": both(lambda: T("Output voltage", "输出电压")), "value": both(lambda: load_readouts(load)[0])},
            {"label": both(lambda: T("Load current", "负载电流")), "value": both(lambda: load_readouts(load)[1])},
            {"label": both(lambda: T("Efficiency", "效率")), "value": both(lambda: load_readouts(load)[2])},
        ],
    }


def fig_source() -> Figure:
    src = lab()["real_source"]
    open_v, inner, amps, terminal = (trim(v(src[key])) for key in ("open_circuit_voltage", "internal_resistance", "load_current", "terminal_voltage"))
    short, drop = trim(v(src["short_circuit_current"])), trim(v(src["internal_voltage_drop"]))
    delivered = trim(v(src["power_delivered"]), 2)
    fig = Figure(180, T(f"A real source is an ideal one behind a resistance: at {amps} A its terminals show {terminal} V",
                        f"实际电源等于理想电源串联一个电阻：输出 {amps} A 时端子上只有 {terminal} V"),
                 T(f"An ideal source of {open_v} V in series with an internal resistance of {inner} {OMEGA} (assumed), and a load that draws {amps} A",
                   f"{open_v} V 的理想电源串联 {inner} {OMEGA} 的内阻（假设值），负载取用 {amps} A"),
                 T(f"A circuit. Inside a dashed outline, an ideal DC source of {open_v} volts and a resistor of {inner} ohms in series "
                   f"with it make up the real source; two open circles are its terminals, the upper one marked plus. A block to the right stands for a load that "
                   f"draws {amps} amperes; an arrow above the upper wire points from the source to the load. The resistor drops {drop} volts, so the voltage between the terminals is {terminal} volts.",
                   f"一个电路。虚线框内，{open_v} 伏的理想直流电源和与它串联的 {inner} 欧电阻一起构成实际电源；两个空心圆是它的端子，上面一个标正号。"
                   f"右边的方块代表取用 {amps} 安的负载，上方导线上面的箭头从电源指向负载。电阻上降掉 {drop} 伏，所以两个端子之间的电压是 {terminal} 伏。"))
    sch = Schematic(fig, y=14.0)
    ideal = sch.part("source_dc", (3, 7), label=sym("V"), value=f"{open_v} V", side="left")
    res = sch.part("resistor", (9, 4), "left", label=sym("R", "i"), value=f"{inner} {OMEGA}", accent=True)
    plus = sch.terminal((15, 4), "+", "below")
    minus = sch.terminal((15, 10), MINUS, "above")
    block = sch.box(24, 3, 6, 8, [T("load", "负载"), f"{amps} A"])
    sch.wire(ideal.pin("p"), (3, 4), res.pin("a"))
    sch.wire(res.pin("b"), plus)
    sch.wire(plus, (24, 4))
    sch.wire(ideal.pin("n"), (3, 10), minus)
    sch.wire(minus, (24, 10))
    sch.label((16, 7), sym("v") + f" = {terminal} V", "right", "")
    sch.arrow((17.5, 3.5), (21.5, 3.5), sym("i") + f" = {amps} A", side="above")
    sch.frame(-3.0, 0.5, 13.0, 12.0, T("the real source", "实际电源"))
    sch.draw()
    fig.cursor = size("small") * 0.4
    fig.note(T(f"With the current counted out of the plus terminal, {terminal} V × {amps} A = {delivered} W is the power the source delivers.",
               f"电流的方向取为从正端流出时，{terminal} V × {amps} A = {delivered} W 就是电源发出的功率。"))
    fig.note(T(f"Nothing connected: {open_v} V, the open-circuit voltage. Terminals joined by a wire: {short} A, the short-circuit current.",
               f"什么都不接：{open_v} V，即开路电压。用导线把两个端子短接：{short} A，即短路电流。"))
    return fig


FIGURES = {
    "d1-loop": fig_loop,
    "d1-directions": fig_directions,
    "d1-ohm": fig_ohm,
    "d1-kirchhoff": fig_kirchhoff,
    "d1-divider": fig_divider,
    "d1-source": fig_source,
}

INTERACTIVE = {
    "d1-divider": {
        "parameter": {"id": "load", "kind": "range", "label": lambda: T("Load on the divider", "分压器的负载")},
        "steps": list(lab_module.LOAD_STEPS), "default": DEFAULT_LOAD,
        "frame": fig_divider, "describe": divider_step,
    },
}
