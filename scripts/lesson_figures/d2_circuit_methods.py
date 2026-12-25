"""Figures of the lesson "Circuit analysis methods" (a module of scripts/build_lesson_figures.py).

Every number is what labs/foundations/circuit_methods.py computes with its default inputs. The figure d2-load-line is
interactive: one frame per load on the Thevenin source, on one canvas. The circuits are drawn with the schematic kit.
"""
from __future__ import annotations

import functools

import circuit_methods as lab_module
from figure_tools import MINUS, OMEGA, Figure, Plot, Schematic, T, both, narrow, size, sym, unit, units, v

OUT = "assets/foundations/dc-circuits"
PREFIX = "d2-"
DEFAULT_LOAD = 4.8


@functools.lru_cache(maxsize=None)
def lab() -> dict:
    return lab_module.analyse()


def trim(value: float, digits: int = 1) -> str:
    """A number as the lesson prints it: 12, 9.6, 1.2, 43.2."""
    text = f"{value:.{digits}f}"
    return (text.rstrip("0").rstrip(".") if "." in text else text).replace("-", MINUS)


def given(key: str) -> str:
    return trim(v(lab()["inputs"][key]))


def fig_equivalent() -> Figure:
    th = lab()["thevenin"]
    source, top, bottom = given("source_voltage"), given("top_resistor"), given("bottom_resistor")
    v_open, r_th = trim(v(th["open_circuit_voltage"])), trim(v(th["resistance"]))
    fig = Figure(400 if narrow() else 190,
                 T("Seen from its two terminals, the divider behaves like one source and one resistor",
                   "从两个端子看进去，分压器的表现就像一个电源加一只电阻"),
                 T(f"The divider of {source} V and two resistors of {top} {OMEGA}, and the circuit that replaces it: {v_open} V behind {r_th} {OMEGA}",
                   f"{source} V 电源和两只 {top} {OMEGA} 电阻组成的分压器，以及可以代替它的电路：{v_open} V 串联 {r_th} {OMEGA}"),
                 T(f"Two circuits, each ending in two open terminals. The first is the divider: a DC source of {source} volts, a "
                   f"resistor R1 of {top} ohms along the upper wire and a resistor R2 of {bottom} ohms upright across the terminals. The "
                   f"second is its equivalent: a DC source of {v_open} volts and one resistor of {r_th} ohms in series with it. In both the upper "
                   f"terminal is marked plus. At the terminals the two cannot be told apart.",
                   f"两个电路，都以两个开路端子结束。第一个是分压器：{source} 伏的直流电源，上方导线中的 {top} 欧电阻 R1，以及竖立在两个端子之间的 "
                   f"{bottom} 欧电阻 R2。第二个是它的等效电路：{v_open} 伏的直流电源串联一只 {r_th} 欧的电阻。两个电路的上端子都标正号。在端子上无法区分这两个电路。"))
    sch = Schematic(fig, y=16.0)
    for k, (dx, dy) in enumerate(((0.0, 0.0), (0.0, 15.0) if narrow() else (28.0, 0.0))):
        if k == 0:
            src = sch.part("source_dc", (2, 7), label=sym("V"), value=f"{source} V", side="left")
            r1 = sch.part("resistor", (8, 4), "left", label=sym("R", "1"), value=f"{top} {OMEGA}")
            r2 = sch.part("resistor", (14, 7), label=sym("R", "2"), value=f"{bottom} {OMEGA}")
            a, b = sch.terminal((19, 4), "+", "right"), sch.terminal((19, 10), MINUS, "right")
            sch.wire(src.pin("p"), (2, 4), r1.pin("a"))
            sch.wire(r1.pin("b"), (14, 4), a)
            sch.wire((14, 4), r2.pin("a"))
            sch.wire(src.pin("n"), (2, 10), (14, 10), b)
            sch.wire(r2.pin("b"), (14, 10))
            sch.frame(-3.0, 0.0, 22.0, 12.0, T("the divider", "分压器"))
        else:
            src = sch.part("source_dc", (2 + dx, 7 + dy), label=sym("V", "Th"), value=f"{v_open} V", side="left")
            res = sch.part("resistor", (8 + dx, 4 + dy), "left", label=sym("R", "Th"), value=f"{r_th} {OMEGA}")
            a, b = sch.terminal((14 + dx, 4 + dy), "+", "right"), sch.terminal((14 + dx, 10 + dy), MINUS, "right")
            sch.wire(src.pin("p"), (2 + dx, 4 + dy), res.pin("a"))
            sch.wire(res.pin("b"), a)
            sch.wire(src.pin("n"), (2 + dx, 10 + dy), b)
            sch.frame(-3.5 + dx, 0.0 + dy, 17.0 + dx, 12.0 + dy, T("its equivalent", "它的等效电路"))
    sch.draw()
    return fig


def ladder(sch: Schematic, values: bool = True) -> None:
    """The network of the node and mesh sections: source, top and bottom resistor, wire and load."""
    value = lambda key, unit_name: f"{given(key)} {unit_name}" if values else None
    src = sch.part("source_dc", (2, 7), label=sym("V"), value=value("source_voltage", "V"), side="left")
    r1 = sch.part("resistor", (8, 4), "left", label=sym("R", "1"), value=value("top_resistor", OMEGA))
    r2 = sch.part("resistor", (14, 7), label=sym("R", "2"), value=value("bottom_resistor", OMEGA))
    r3 = sch.part("resistor", (21, 4), "left", label=sym("R", "3"), value=value("wire_resistance", OMEGA))
    rl = sch.part("resistor", (28, 7), label=sym("R", "L"), value=value("load_resistor", OMEGA))
    sch.wire(src.pin("p"), (2, 4), r1.pin("a"))
    sch.wire(r1.pin("b"), (14, 4), r3.pin("a"))
    sch.wire((14, 4), r2.pin("a"))
    sch.wire(r3.pin("b"), (28, 4), rl.pin("a"))
    sch.wire(rl.pin("b"), (28, 10), (2, 10), src.pin("n"))
    sch.wire(r2.pin("b"), (14, 10))


def ladder_text() -> tuple[str, str]:
    source, top, bottom, wire, load = (given(key) for key in ("source_voltage", "top_resistor", "bottom_resistor", "wire_resistance", "load_resistor"))
    return (f"A DC source of {source} volts feeds a resistor R1 of {top} ohms along the upper wire. Behind it a resistor R2 of "
            f"{bottom} ohms goes down to the lower wire. A resistor R3 of {wire} ohms continues along the upper wire to a load "
            f"resistor of {load} ohms, which also goes down to the lower wire.",
            f"{source} 伏的直流电源沿上方导线接 {top} 欧的电阻 R1。在它后面，{bottom} 欧的电阻 R2 向下接到下方导线。{wire} 欧的电阻 R3 "
            f"沿上方导线继续接到 {load} 欧的负载电阻，负载电阻同样向下接到下方导线。")


def fig_nodes() -> Figure:
    node = lab()["node_analysis"]
    va, vb = trim(v(node["node_a_voltage"])), trim(v(node["node_b_voltage"]))
    en, zh = ladder_text()
    fig = Figure(190, T("Two nodes whose voltages are not known: two equations, one for each",
                        "两个电压未知的节点：每个节点一个方程，共两个方程"),
                 T(f"A network with the nodes A and B marked; the lower wire is the reference node, at 0 V",
                   f"标出节点 A 和 B 的电路；下方导线是参考节点，电压为 0 V"),
                 T(f"A circuit. {en} The point between R1, R2 and R3 is marked as node A, the point between R3 and the load as node B, "
                   f"and the lower wire carries a ground symbol: the reference node. Solved, node A is at {va} volts and node B at {vb} volts.",
                   f"一个电路。{zh}R1、R2 和 R3 之间的一点标为节点 A，R3 和负载之间的一点标为节点 B，下方导线带接地符号：它是参考节点。"
                   f"解出来，节点 A 为 {va} 伏，节点 B 为 {vb} 伏。"))
    sch = Schematic(fig, y=14.0)
    ladder(sch)
    sch.node((14, 4), "s2")
    sch.node((28, 4), "s1")
    sch.label((14, 4), "A", "above", "")
    sch.label((28, 4), "B", "above", "")
    sch.part("ground", (8, 10))
    sch.draw()
    fig.cursor = size("small") * 0.4
    fig.note(T(f"Solved: A is at {va} V and B at {vb} V against the reference node.",
               f"解得：相对于参考节点，A 为 {va} V，B 为 {vb} V。"))
    return fig


def fig_meshes() -> Figure:
    mesh, node = lab()["mesh_analysis"], lab()["node_analysis"]
    i1, i2 = trim(v(mesh["first_mesh_current"]), 2), trim(v(mesh["second_mesh_current"]), 2)
    shared = trim(v(node["bottom_current"]), 2)
    en, zh = ladder_text()
    fig = Figure(190, T("The same network has two meshes: one current round each, both clockwise",
                        "同一个电路有两个网孔：每个网孔一个网孔电流，都取顺时针方向"),
                 T("The network of Figure 2 with its two mesh currents; the four arrows in a window are one current that goes round it",
                   "图 2 的电路及其两个网孔电流；一个网孔里的四个箭头表示同一个绕它流动的电流"),
                 T(f"A circuit. {en} In the window between the source and R2 four arrows, to the right at the top, down at the right, "
                   f"to the left at the bottom and up at the left, go once round clockwise about the name i1: one mesh current. In "
                   f"the window between R2 and the load four more arrows go round clockwise about the name i2. Solved, i1 is {i1} "
                   f"amperes and i2 is {i2} amperes, and R2 carries their difference, {shared} amperes, downwards.",
                   f"一个电路。{zh}在电源和 R2 之间的网孔里，四个箭头（上方向右、右侧向下、下方向左、左侧向上）围着 i1 顺时针绕一圈：这是一个网孔电流。"
                   f"在 R2 和负载之间的网孔里，另外四个箭头围着 i2 顺时针绕一圈。解出来，i1 为 {i1} 安，i2 为 {i2} 安，"
                   f"流过 R2 的是两者之差 {shared} 安，方向向下。"))
    sch = Schematic(fig, y=14.0)
    ladder(sch, values=False)
    for x0, x1, name, cls in ((5.0, 10.0, sym("i", "1"), "s2"), (18.0, 24.0, sym("i", "2"), "s1")):
        sch.arrow((x0 + 0.5, 5.5), (x1 - 0.5, 5.5), None, cls)
        sch.arrow((x1, 6.0), (x1, 8.0), None, cls)
        sch.arrow((x1 - 0.5, 8.5), (x0 + 0.5, 8.5), None, cls)
        sch.arrow((x0, 8.0), (x0, 6.0), None, cls)
        sch.label(((x0 + x1) / 2, 7.0), name, "above", "")
    sch.draw()
    fig.cursor = size("small") * 0.4
    fig.note(T(f"Solved: {i1} A round the first mesh and {i2} A round the second; the resistor between the two windows carries "
               f"their difference, {shared} A, downwards.",
               f"解得：第一个网孔电流为 {i1} A，第二个为 {i2} A；两个网孔之间的电阻流过两者之差 {shared} A，方向向下。"))
    return fig


def load_row(load: float) -> dict:
    return next(row for row in lab()["against_load"] if v(row["load"]) == load)


def load_readouts(load: float) -> tuple[str, str, str]:
    """Voltage, current and power of a load, as the frame and the read-outs print them."""
    row = load_row(load)
    return f"{trim(v(row['voltage']))} V", f"{trim(v(row['current']))} A", f"{trim(v(row['power']))} W"


def fig_load_line(load: float = DEFAULT_LOAD) -> Figure:
    th = lab()["thevenin"]
    row = load_row(load)
    v_open, r_th, i_short = v(th["open_circuit_voltage"]), v(th["resistance"]), v(th["short_circuit_current"])
    best = trim(v(th["largest_power"]["power"]))
    volts, amps, watts = load_readouts(load)
    default = load_readouts(DEFAULT_LOAD)
    s = size("small")
    top = 3.0 * s + 8.0
    fig = Figure(top + 170.0 + 2.2 * s,
                 T("The load sits where its own line crosses the line of the source",
                   "负载的工作点就在它自己的直线与电源直线的交点上"),
                 T(f"Voltage at the terminals in volts against current in amperes: the source of {trim(v_open)} V behind {trim(r_th)} {OMEGA}, and one load",
                   f"端子电压（伏）随电流（安）的变化：{trim(v_open)} V 串联 {trim(r_th)} {OMEGA} 的电源，以及一个负载"),
                 T(f"Two straight lines, voltage upwards and current to the right. The line of the source falls from {trim(v_open)} volts "
                   f"at no current to zero volts at {trim(i_short)} amperes. The line of a load of {trim(DEFAULT_LOAD)} ohms rises from "
                   f"the origin. They cross at {default[0][:-2]} volts and {default[1][:-2]} amperes, marked by a dot. The rectangle "
                   f"between the dot and the axes is shaded: its area is the power in the load, {default[2][:-2]} watts.",
                   f"两条直线，纵轴是电压，横轴是电流。电源的直线从电流为零时的 {trim(v_open)} 伏下降到 {trim(i_short)} 安时的零伏。"
                   f"{trim(DEFAULT_LOAD)} 欧负载的直线从原点上升。两线交于 {default[0][:-2]} 伏、{default[1][:-2]} 安，用圆点标出。"
                   f"圆点与两轴之间的矩形涂了阴影：它的面积就是负载的功率 {default[2][:-2]} 瓦。"),
                 fixed=True)
    fig.text(6.0, s * 1.0, T(f"load {trim(load)} {OMEGA}: {volts} at {amps}", f"负载 {trim(load)} {OMEGA}：{volts}，{amps}"), "s")
    fig.text(6.0, s * 2.45, T(f"power in the load {watts}, of at most {best} W", f"负载功率 {watts}，最多 {best} W"), "s")
    x_end, y_end = i_short * 1.06, v_open * 1.1
    plot = Plot(fig, 40, top, 380, 170, (0.0, x_end), (0.0, y_end))
    plot.grid([3.0, 6.0, 9.0, 12.0], ["3", "6", "9", unit("12", "V")])
    point = (v(row["current"]), v(row["voltage"]))
    plot.area([(0.0, point[1]), point], "t1")
    reach = min(x_end, v_open / load)
    plot.curve([(0.0, 0.0), (reach, load * reach)], "s2 thick")
    plot.curve([(0.0, v_open), (i_short, 0.0)], "s1 thick")
    fig.line(plot.px(point[0]), plot.py(0.0), plot.px(point[0]), plot.py(point[1]), "sec dash")
    fig.line(plot.px(0.0), plot.py(point[1]), plot.px(point[0]), plot.py(point[1]), "sec dash")
    plot.marker(*point)
    plot.xaxis()
    plot.xticks([0, 2, 4, 6, 8, 10], ["0", "2", "4", "6", "8", "10 A"])
    fig.cursor = s * 0.6
    fig.legend([("line", "s1", T(f"the source: {trim(v_open)} V open, {trim(i_short)} A short", f"电源：开路 {trim(v_open)} V，短路 {trim(i_short)} A")),
                ("line", "s2", T("the load", "负载")),
                ("box", "t1", T("power in the load", "负载功率"))])
    return fig


def load_step(load: float) -> dict:
    th = lab()["thevenin"]
    largest = v(th["largest_power"]["load"])

    def alt() -> str:
        volts, amps, watts = load_readouts(load)
        name = f"{trim(load)} {OMEGA}"
        if load == largest:
            return T(f"Load {name}, equal to the resistance of the source: the lines cross at {volts} and {amps}, half the "
                     f"open-circuit voltage, and the load takes {watts}, the most this source can give.",
                     f"负载 {name}，等于电源的电阻：两线交于 {volts}、{amps}，电压正好是开路电压的一半，负载得到 {watts}，是这个电源能给出的最大功率。")
        loads = [v(row["load"]) for row in lab()["against_load"]]
        if load == loads[-1]:
            side = T("a light load, near the open-circuit voltage", "轻载，接近开路电压")
        elif load == loads[0]:
            side = T("a heavy load, near the short-circuit current", "重载，接近短路电流")
        elif load > largest:
            side = T("more than the resistance of the source, a lighter load", "大于电源的电阻，负载较轻")
        else:
            side = T("less than the resistance of the source, a heavier load", "小于电源的电阻，负载较重")
        return T(f"Load {name}, {side}: the lines cross at {volts} and {amps}, and the load takes {watts}.",
                 f"负载 {name}，{side}：两线交于 {volts}、{amps}，负载得到 {watts}。")

    return {
        "number": load,
        "value": both(lambda: f"{trim(load)} {OMEGA}"),
        "alt": both(alt),
        "readouts": [
            {"label": both(lambda: T("Load voltage", "负载电压")), "value": both(lambda: load_readouts(load)[0])},
            {"label": both(lambda: T("Load current", "负载电流")), "value": both(lambda: load_readouts(load)[1])},
            {"label": both(lambda: T("Load power", "负载功率")), "value": both(lambda: load_readouts(load)[2])},
        ],
    }


def fig_norton() -> Figure:
    th, norton = lab()["thevenin"], lab()["norton"]
    v_open, r_th, amps = trim(v(th["open_circuit_voltage"])), trim(v(th["resistance"])), trim(v(norton["current"]))
    fig = Figure(400 if narrow() else 190,
                 T("A voltage source with a resistor in series, or a current source with the same resistor across it",
                   "电压源串联一只电阻，或者电流源并联同一只电阻"),
                 T(f"Two circuits with the same behaviour at their terminals: {v_open} V behind {r_th} {OMEGA}, and {amps} A beside {r_th} {OMEGA}",
                   f"端子上表现相同的两个电路：{v_open} V 串联 {r_th} {OMEGA}，以及 {amps} A 并联 {r_th} {OMEGA}"),
                 T(f"Two circuits, each ending in two open terminals. The first is the Thevenin form: a DC voltage source of {v_open} "
                   f"volts with a resistor of {r_th} ohms in series. The second is the Norton form: a current source of {amps} amperes "
                   f"with the same resistor of {r_th} ohms upright across it and across the terminals; its arrow points to the upper terminal, which is marked plus in both forms. Both show {v_open} volts with "
                   f"nothing connected and drive {amps} amperes through a wire that joins the terminals.",
                   f"两个电路，都以两个开路端子结束。第一个是戴维南形式：{v_open} 伏的直流电压源串联一只 {r_th} 欧的电阻。第二个是诺顿形式："
                   f"{amps} 安的电流源，同一只 {r_th} 欧的电阻竖立并联在它和端子两端；电流源的箭头指向上端子，两种形式的上端子都标正号。什么都不接时两者都是 {v_open} 伏，用导线短接端子时两者都流过 {amps} 安。"))
    sch = Schematic(fig, y=16.0)
    for k, (dx, dy) in enumerate(((0.0, 0.0), (0.0, 15.0) if narrow() else (24.0, 0.0))):
        a, b = sch.terminal((14 + dx, 4 + dy), "+", "right"), sch.terminal((14 + dx, 10 + dy), MINUS, "right")
        if k == 0:
            src = sch.part("source_dc", (2, 7), label=sym("V", "Th"), value=f"{v_open} V", side="left")
            res = sch.part("resistor", (8, 4), "left", label=sym("R", "Th"), value=f"{r_th} {OMEGA}")
            sch.wire(src.pin("p"), (2, 4), res.pin("a"))
            sch.wire(res.pin("b"), a)
            sch.wire(src.pin("n"), (2, 10), b)
            name = T("Thevenin", "戴维南")
        else:
            src = sch.part("source_current", (2 + dx, 7 + dy), label=sym("I", "N"), value=f"{amps} A", side="left")
            res = sch.part("resistor", (8 + dx, 7 + dy), label=sym("R", "N"), value=f"{r_th} {OMEGA}")
            sch.wire(src.pin("p"), (2 + dx, 4 + dy), (8 + dx, 4 + dy), a)
            sch.wire((8 + dx, 4 + dy), res.pin("a"))
            sch.wire(src.pin("n"), (2 + dx, 10 + dy), (8 + dx, 10 + dy), b)
            sch.wire(res.pin("b"), (8 + dx, 10 + dy))
            name = T("Norton", "诺顿")
        sch.frame(-3.5 + dx, 0.0 + dy, 17.0 + dx, 12.0 + dy, name)
    sch.draw()
    return fig


def fig_superposition() -> Figure:
    sup = lab()["superposition"]
    source, second = given("source_voltage"), given("second_source_voltage")
    top, other, load = given("top_resistor"), given("second_resistance"), given("load_resistor")
    first, alone, both_v = (trim(v(sup[key]["voltage"])) for key in ("first_source_alone", "second_source_alone", "both_sources"))
    p_first, p_alone, p_both = (trim(v(sup[key]["power"])) for key in ("first_source_alone", "second_source_alone", "both_sources"))
    fig = Figure(190, T(f"Two sources: the voltages they cause add up, {first} V + {alone} V = {both_v} V; the powers do not",
                        f"两个电源：它们各自产生的电压可以相加，{first} V + {alone} V = {both_v} V；功率却不能相加"),
                 T(f"A load of {load} {OMEGA} fed by {source} V through {top} {OMEGA} and by {second} V through {other} {OMEGA}",
                   f"{load} {OMEGA} 的负载由 {source} V 经 {top} {OMEGA}、{second} V 经 {other} {OMEGA} 同时供电"),
                 T(f"A circuit with two sources. A DC source of {source} volts at the left feeds a marked node through a resistor R1 of "
                   f"{top} ohms; a DC source of {second} volts at the right feeds the same node through a resistor R4 of {other} ohms; a "
                   f"load resistor of {load} ohms goes from the node down to the lower wire, which joins the two sources. The node is "
                   f"at {both_v} volts.",
                   f"有两个电源的电路。左边 {source} 伏的直流电源经 {top} 欧的电阻 R1 接到一个标出的节点；右边 {second} 伏的直流电源经 {other} 欧的电阻 R4 "
                   f"接到同一个节点；{load} 欧的负载电阻从节点向下接到下方导线，下方导线连接两个电源。节点电压为 {both_v} 伏。"))
    sch = Schematic(fig, y=14.0)
    left = sch.part("source_dc", (2, 7), label=sym("V", "1"), value=f"{source} V", side="left")
    r1 = sch.part("resistor", (8, 4), "left", label=sym("R", "1"), value=f"{top} {OMEGA}")
    rl = sch.part("resistor", (14, 7), label=sym("R", "L"), value=f"{load} {OMEGA}")
    r2 = sch.part("resistor", (20, 4), "left", label=sym("R", "4"), value=f"{other} {OMEGA}")
    right = sch.part("source_dc", (26, 7), label=sym("V", "2"), value=f"{second} V", side="right")
    sch.wire(left.pin("p"), (2, 4), r1.pin("a"))
    sch.wire(r1.pin("b"), sch.node((14, 4)), r2.pin("a"))
    sch.wire((14, 4), rl.pin("a"))
    sch.wire(r2.pin("b"), (26, 4), right.pin("p"))
    sch.wire(left.pin("n"), (2, 10), (26, 10), right.pin("n"))
    sch.wire(rl.pin("b"), (14, 10))
    sch.label((14, 4), f"{both_v} V", "above", "")
    sch.draw()
    fig.cursor = size("small") * 0.4
    fig.note(T(f"Load voltage: {first} V from {source} V alone, {alone} V from {second} V alone, {both_v} V with both.",
               f"负载电压：只有 {source} V 时 {first} V，只有 {second} V 时 {alone} V，两者都在时 {both_v} V。"))
    fig.note(T(f"Load power: {p_first} W and {p_alone} W alone, but {p_both} W with both.",
               f"负载功率：单独作用时分别为 {p_first} W 和 {p_alone} W，两者都在时却是 {p_both} W。"))
    return fig


FIGURES = {
    "d2-equivalent": fig_equivalent,
    "d2-nodes": fig_nodes,
    "d2-meshes": fig_meshes,
    "d2-load-line": fig_load_line,
    "d2-norton": fig_norton,
    "d2-superposition": fig_superposition,
}

INTERACTIVE = {
    "d2-load-line": {
        "parameter": {"id": "load", "kind": "range", "label": lambda: T("Load resistance", "负载电阻")},
        "steps": [v(row["load"]) for row in lab()["against_load"]], "default": DEFAULT_LOAD,
        "frame": fig_load_line, "describe": load_step,
    },
}
