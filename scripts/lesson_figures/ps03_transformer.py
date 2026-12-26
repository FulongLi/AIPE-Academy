"""Figures of the lesson "Transformers in the network: connections, vector groups and taps" (Power Systems, lesson 3),
drawn from labs/power-systems/ps_transformer.py. The transformer is T1 of the course network, an assumed design that
describes no real site; every figure is a calculation on it, none is a measurement. The windings are drawn with the
schematic kit and the voltages with the phasor kit."""
from __future__ import annotations

import functools

import network_design as nd
import ps_transformer as lab
from figure_tools import DEGREE, MINUS, Figure, PhasorDiagram, Plot, Schematic, T, both, narrow, size, sym, unit, units, v

OUT = "assets/power-systems/machines-and-transformers"
PREFIX = "ps03-"


@functools.lru_cache(maxsize=None)
def result(tap: int = 0) -> dict:
    return lab.analyse(tap)


def pct(value: float, digits: int = 1) -> str:
    return f"{100.0 * value:.{digits}f} %"


def position(tap: int) -> str:
    return "0" if tap == 0 else f"{tap:+d}".replace("-", MINUS)


# ----------------------------------------------------------------------------- the windings (key picture and the one-phase load)

def bank(fig: Figure, load: bool) -> None:
    """Three limbs, each with one 11 kV winding (left, in delta) and one 400 V winding (right, in star, star point earthed)."""
    sch = Schematic(fig, y=22)
    names_hv, names_lv = ("A", "B", "C"), ("a", "b", "c")
    limbs = [sch.part("transformer", (12.25, 4 + 8 * k)) for k in range(3)]
    for k, limb in enumerate(limbs):
        on = load and k == 0
        sch.wire(sch.terminal((3, 2 + 8 * k), names_hv[k], "left"), (11, 2 + 8 * k), cls="s1 thick" if load and k < 2 else "ink")
        sch.wire(limb.pin("s1"), sch.terminal((21, 2 + 8 * k), names_lv[k], "right"), cls="s2 thick" if on else "ink")
        sch.wire(limb.pin("s2"), (17, 6 + 8 * k), cls="s2 thick" if on else "ink")
    # The delta: the end of each 11 kV winding goes to the start of the next, the last back to the first.
    sch.wire(limbs[0].pin("p2"), limbs[1].pin("p1"), cls="s1 thick" if load else "ink")
    sch.wire(limbs[1].pin("p2"), limbs[2].pin("p1"))
    sch.wire(limbs[2].pin("p2"), (11, 24), (7, 24), (7, 2))
    # The star: the ends of the three 400 V windings meet in the star point, which is earthed and brought out.
    sch.wire((17, 6), (17, 24), cls="s2 thick" if load else "ink")
    sch.wire((17, 24), sch.terminal((21, 24), "n", "right"), cls="s2 thick" if load else "ink")
    sch.part("ground_earth", (17, 26))
    sch.wire((17, 24), (17, 26))
    sch.label((9, 13), T("delta", "三角形"), "left")
    sch.label((15, 13), T("star", "星形"), "right")
    sch.draw()


def fig_windings() -> Figure:
    c = result()["connection"]
    fig = Figure(470, T("Dyn11: the 11 kV windings form a delta, the 400 V windings a star with its point earthed",
                        "Dyn11：11 kV 绕组接成三角形，400 V 绕组接成中性点接地的星形"),
                 T("Winding connection of T1: three limbs, each with one winding of each side. Ideal windings; values assumed",
                   "T1 的绕组联结：三个铁心柱，每柱上各有两侧的一个绕组。理想绕组；数值为假设值"),
                 T(f"A circuit with three transformer limbs one below the other. On the left, the 11 kV windings are joined end to start in a "
                   f"ring, the delta, and the lines A, B and C leave from its corners, so each winding carries the line voltage of "
                   f"{v(c['hv_winding_voltage']) / 1e3:.0f} kV. On the right, one end of each 400 V winding goes to a line a, b or c and the "
                   f"other ends meet in the star point, which is earthed and brought out as the neutral n, so each winding carries "
                   f"{v(c['lv_winding_voltage']):.1f} V.",
                   f"一个电路，三个变压器铁心柱上下排列。左边，11 kV 绕组首尾相接成环，即三角形，线路 A、B、C 从它的三个角引出，"
                   f"所以每个绕组承受 {v(c['hv_winding_voltage']) / 1e3:.0f} kV 的线电压。右边，每个 400 V 绕组的一端接到线路 a、b 或 c，"
                   f"另一端汇接在中性点，中性点接地并引出为中性线 n，所以每个绕组承受 {v(c['lv_winding_voltage']):.1f} V。"))
    bank(fig, load=False)
    fig.note(T(f"Each 11 kV winding carries {v(c['hv_winding_voltage']) / 1e3:.0f} kV, each 400 V winding {v(c['lv_winding_voltage']):.1f} V: "
               f"a turns ratio of {v(c['turns_ratio']):.1f}. The winding between A and B shares its limb with the winding of phase a. The dots mark the ends of the two windings of a limb that are positive at the same instant.",
               f"每个 11 kV 绕组承受 {v(c['hv_winding_voltage']) / 1e3:.0f} kV，每个 400 V 绕组承受 {v(c['lv_winding_voltage']):.1f} V："
               f"匝数比为 {v(c['turns_ratio']):.1f}。A、B 之间的绕组与 a 相绕组在同一个铁心柱上。圆点标出同一铁心柱上两个绕组在同一时刻为正的那一端。"))
    return fig


# ----------------------------------------------------------------------------- why the low voltage leads by 30 degrees

def fig_phase_shift() -> Figure:
    c = result()["connection"]
    hv = [complex(x["re"], x["im"]) / (nd.V_BASE_HV / 3 ** 0.5) for x in c["hv_phase_voltages"]]
    lv = complex(c["lv_phase_voltages"][0]["re"], c["lv_phase_voltages"][0]["im"]) / (nd.V_BASE_LV / 3 ** 0.5)
    shift = f"{v(c['phase_shift']):.0f}{DEGREE}"
    fig = Figure(250 if narrow() else 230, T(f"The voltage across a delta winding is the difference of two phase voltages: {shift} ahead and longer by the square root of three",
                                             f"三角形绕组两端的电压是两个相电压之差：超前 {shift}，长度是相电压的根号三倍"),
                 T("Phasors in per unit of the phase voltage of each side: the 11 kV phase voltages, the voltage of the winding between A and B, "
                   "and the 400 V phase voltage that this winding induces. Ideal windings",
                   "相量，以各侧相电压为基准的标幺值：11 kV 侧的相电压、A 与 B 之间绕组的电压，以及该绕组感应出的 400 V 侧相电压。理想绕组"),
                 T(f"A phasor diagram. The three phase voltages of the 11 kV side, A, B and C, are 120 degrees apart, A pointing right. The "
                   f"negative of B stands on the tip of A, and the sum, the line voltage from A to B, points {shift} above A and is 1.73 "
                   f"times as long. The phase voltage a of the 400 V side lies along that line voltage: 1 per unit long and {shift} ahead of A.",
                   f"一幅相量图。11 kV 侧的三个相电压 A、B、C 互差 120 度，A 指向右方。负的 B 接在 A 的端点上，两者之和就是 A 到 B 的线电压，"
                   f"它比 A 超前 {shift}，长度是 A 的 1.73 倍。400 V 侧的 a 相电压与这个线电压同方向：长度为 1 标幺值，比 A 超前 {shift}。"))
    pd = PhasorDiagram(fig, 20, 8, 400, 232 if narrow() else 212)
    va = pd.phasor(hv[0], sym("V", "A"), "voltage", cls="s1")
    pd.phasor(hv[1], sym("V", "B"), "voltage", cls="s2")
    pd.phasor(hv[2], sym("V", "C"), "voltage", cls="s3")
    pd.phasor(-hv[1], MINUS + sym("V", "B"), "voltage", cls="s2 dash", on=va)
    pd.phasor(hv[0] - hv[1], sym("V", "AB"), "voltage", cls="sec")
    low = pd.phasor(lv, sym("V", "a"), "voltage", cls="s4")
    pd.axis()
    pd.angle(va, low, shift)
    pd.draw()
    fig.legend([("line", "s1", T("11 kV phase voltages A, B, C (blue, orange, green)", "11 kV 侧相电压 A、B、C（蓝、橙、绿）")),
                ("line", "sec", T("voltage of the delta winding between A and B", "A、B 之间三角形绕组的电压")),
                ("line", "s4", T(f"400 V phase voltage a: {shift} ahead of A", f"400 V 侧 a 相电压：比 A 超前 {shift}"))])
    fig.note(T(f"Phasors turn anticlockwise, so ahead is anticlockwise. Turn the picture until the 11 kV phasor points to twelve on a clock face: the 400 V phasor then points to eleven, {shift} ahead. That is the 11 of Dyn11.",
               f"相量逆时针旋转，所以超前就是逆时针方向。把图转到 11 kV 相量指向钟面的十二点：400 V 相量就指向十一点，超前 {shift}。这就是 Dyn11 中的 11。"))
    return fig


# ----------------------------------------------------------------------------- what voltage the transformer costs

def fig_cost() -> Figure:
    p = result()["per_unit"]
    za = nd.cable_impedance(nd.CABLE_A_LENGTH)
    zt_text, za_text = f"{v(p['r']):.2f} + j{v(p['x']):.4f} pu", f"{za.real:.2f} + j{za.imag:.2f} pu"
    rows = [(T("transformer T1", "变压器 T1"), p["cost"]), (T("cable A", "电缆 A"), p["cable_a_cost"])]
    s = size("small")
    bar_h, gap = 28.0, 36.0
    top = s * 2.6
    fig = Figure(top + 2 * bar_h + gap + s * 2.4, T("The transformer costs voltage mainly through reactive power, the cable through active power",
                                                    "变压器的电压损耗主要来自无功功率，电缆的电压损耗主要来自有功功率"),
                 T("Voltage that each element costs in the base case, in per cent of nominal: the parts r p and x q of the approximation. "
                   "Calculated from assumed data, not measured",
                   "基本工况下各元件造成的电压损耗，以额定电压的百分数表示：近似式中的 r p 和 x q 两部分。由假设数据计算，不是测量值"),
                 T(f"Two stacked bars on one scale from 0 to 4 per cent. The transformer costs {pct(v(p['cost']['approximation']), 2)}: "
                   f"{pct(v(p['cost']['r_p']), 2)} from its resistance and the active power and {pct(v(p['cost']['x_q']), 2)} from its reactance "
                   f"and the reactive power. Cable A costs {pct(v(p['cable_a_cost']['approximation']), 2)}: {pct(v(p['cable_a_cost']['r_p']), 2)} "
                   f"from resistance and active power and {pct(v(p['cable_a_cost']['x_q']), 2)} from reactance and reactive power.",
                   f"同一刻度（0 到 4 %）上的两条分段条形。变压器的电压损耗为 {pct(v(p['cost']['approximation']), 2)}："
                   f"电阻和有功功率造成 {pct(v(p['cost']['r_p']), 2)}，电抗和无功功率造成 {pct(v(p['cost']['x_q']), 2)}。"
                   f"电缆 A 的电压损耗为 {pct(v(p['cable_a_cost']['approximation']), 2)}：电阻和有功功率造成 {pct(v(p['cable_a_cost']['r_p']), 2)}，"
                   f"电抗和无功功率造成 {pct(v(p['cable_a_cost']['x_q']), 2)}。"))
    plot = Plot(fig, 58.0, top, 372.0, 2 * bar_h + gap, (0.0, 4.0), (0.0, 1.0))
    for value in (0.0, 1.0, 2.0, 3.0, 4.0):
        fig.line(plot.px(value), plot.y - 4.0, plot.px(value), plot.y + plot.h, "grid thin")
    plot.xticks([0.0, 1.0, 2.0, 3.0, 4.0], ["0", "1", "2", "3", unit("4", "%")])
    plot.xaxis()
    for k, (name, cost) in enumerate(rows):
        y = top + k * (bar_h + gap)
        fig.text(plot.x, y - s * 0.5, T(f"{name}: {pct(v(cost['approximation']), 2)}", f"{name}：{pct(v(cost['approximation']), 2)}"), "s num")
        start = 0.0
        for key, cls in (("r_p", "s1f"), ("x_q", "s2f")):
            value = 100.0 * v(cost[key])
            fig.add(f'<rect x="{plot.px(start):.2f}" y="{y + 4.0:.2f}" width="{max(plot.px(start + value) - plot.px(start) - 1.0, 0.6):.2f}" height="{bar_h - 8.0:.2f}" class="{cls}" style="stroke:none"/>')
            start += value
    fig.see(top + 2 * bar_h + gap + s * 1.8)
    fig.cursor = s * 0.6
    fig.legend([("box", "s1f", T("r p: resistance times active power", "r p：电阻乘以有功功率")),
                ("box", "s2f", T("x q: reactance times reactive power", "x q：电抗乘以无功功率"))])
    fig.note(T(f"T1 is {zt_text} and delivers {v(p['delivered']['power']) / 1e3:.1f} kW and {v(p['delivered']['reactive_power']) / 1e3:.1f} kvar to bus 2: the load's {v(result()['inputs']['load_power']) / 1e3:.0f} kW and "
               f"{v(p['cable_losses']) / 1e3:.1f} kW lost in the cables, less the {v(p['converter_power']) / 1e3:.0f} kW the converter injects at bus 4. Cable A is {za_text}. "
               f"The solver gives {pct(v(p['cost']['solved']), 2)} for the transformer and {pct(v(p['cable_a_cost']['solved']), 2)} for the cable.",
               f"T1 为 {zt_text}，向母线 2 送出 {v(p['delivered']['power']) / 1e3:.1f} kW 和 {v(p['delivered']['reactive_power']) / 1e3:.1f} kvar：负载的 {v(result()['inputs']['load_power']) / 1e3:.0f} kW 加上电缆损耗 {v(p['cable_losses']) / 1e3:.1f} kW，再减去变换器在母线 4 注入的 {v(p['converter_power']) / 1e3:.0f} kW。电缆 A 为 {za_text}。"
               f"潮流求解给出：变压器 {pct(v(p['cost']['solved']), 2)}，电缆 {pct(v(p['cable_a_cost']['solved']), 2)}。"))
    return fig


# ----------------------------------------------------------------------------- a load on one phase

def fig_one_phase() -> Figure:
    one = result()["single_phase"]
    load, line = f"{v(one['load_current']):.1f} A", f"{v(one['hv_line_currents'][0]):.2f} A"
    fig = Figure(470, T("The current of a load on one phase returns in the neutral to the star point; on the delta side it flows between two lines",
                        "单相负载的电流沿中性线回到星形中性点；在三角形侧，它在两条线路之间流动"),
                 T("The same windings with a load between line a and the neutral alone: the wires that carry current are coloured, and the two windings of the upper limb close each path. Ideal windings; assumed data",
                   "同样的绕组，只在线路 a 与中性线之间接负载：有电流的导线用彩色画出，上面铁心柱的两个绕组把各自的路径接通。理想绕组；假设数据"),
                 T(f"The winding diagram of the Dyn11 transformer with one path on each side drawn in colour. On the 400 V side a current of {load} "
                   f"flows in line a, through the winding of the first limb and back in the neutral conductor from the star point. On the 11 kV side "
                   f"only the winding of the same limb carries current, {line}, which enters on line A and leaves on line B. Line C and the "
                   f"other two limbs carry nothing.",
                   f"Dyn11 变压器的绕组图，两侧各有一条路径用彩色画出。400 V 侧有 {load} 的电流流过线路 a 和第一个铁心柱上的绕组，"
                   f"再从中性点沿中性线返回。11 kV 侧只有同一铁心柱上的绕组有电流，为 {line}，它从线路 A 流入、从线路 B 流出。"
                   f"线路 C 和另外两个铁心柱没有电流。"))
    bank(fig, load=True)
    fig.legend([("line", "s2", T(f"400 V side: {load} in line a and in the neutral", f"400 V 侧：线路 a 和中性线中 {load}")),
                ("line", "s1", T(f"11 kV side: {line} in lines A and B, none in C", f"11 kV 侧：线路 A 和 B 中 {line}，C 中没有"))])
    fig.note(T(f"The three 400 V currents add up to {load}: a zero-sequence part of {v(one['lv_sequence']['zero']):.1f} A in each phase. "
               f"The three 11 kV currents add up to zero: the delta lets no zero-sequence current out.",
               f"400 V 侧三个电流之和为 {load}：每相含 {v(one['lv_sequence']['zero']):.1f} A 的零序分量。11 kV 侧三个电流之和为零：三角形不让零序电流流出。"))
    return fig


# ----------------------------------------------------------------------------- the tap positions (interactive)

def verdict_zh(row: dict) -> str:
    """The band verdict of a row in Chinese: every bus below the band is named, as in the lab's English."""
    if row["verdict"] == lab.ABOVE:
        return "有母线高于允许范围"
    if not row["below"]:
        return "各母线都在允许范围内"
    return "母线 " + "、".join(str(bus) for bus in row["below"]) + " 低于允许范围"


def tap_row(tap: int) -> dict:
    return next(row for row in result()["taps"] if row["tap"] == tap)


def tap_readouts(tap: int) -> list[tuple[tuple[str, str], tuple[str, str]]]:
    row = tap_row(tap)
    v2, v3 = f"{v(row['voltage']['2']):.3f} pu", f"{v(row['voltage']['3']):.3f} pu"
    return [(("Bus 2", "母线 2"), (v2, v2)), (("Bus 3", "母线 3"), (v3, v3)), (("Verdict", "结论"), (row["verdict"], verdict_zh(row)))]


def fig_taps(tap: int | None = None) -> Figure:
    tap = 0 if tap is None else tap
    rows = result()["taps"]
    row = tap_row(tap)
    band = nd.VOLTAGE_BAND
    st, s = size("text"), size("small")
    top, plot_h = s * 1.4, 190.0
    height = top + plot_h + s * 2.4 + st * 1.5 * 4 + 4.0
    values = tap_readouts(tap)
    turns = pct(v(row["ratio"]), 1)
    fig = Figure(height, T("One tap step moves every busbar behind the transformer by about one step of voltage",
                           "分接头每动一档，变压器后面每条母线的电压大约移动一档"),
                 T(f"Voltage of bus 2 and bus 3, per unit, against the tap position of T1 on the 11 kV winding; base case of the course network. "
                   f"The band of {pct(band, 0)} is assumed. Calculated, not measured",
                   f"母线 2 和母线 3 的电压（标幺值）随 T1 的 11 kV 绕组分接头位置的变化；课程网络的基本工况。{pct(band, 0)} 的电压允许范围是假设值。计算结果，不是测量值"),
                 T(f"Two falling lines over the five tap positions from {position(-2)} to {position(2)}, with the band from {1 - band:.2f} to "
                   f"{1 + band:.2f} per unit shaded. Bus 2 lies above bus 3 at every position. Position {position(tap)} is marked: "
                   f"{turns} of the turns, bus 2 at {values[0][1][0]}, bus 3 at {values[1][1][0]}: {row['verdict']}.",
                   f"五个分接头位置（{position(-2)} 到 {position(2)}）上的两条下降的线，{1 - band:.2f} 到 {1 + band:.2f} 标幺值的允许范围用底色标出。"
                   f"每个位置上母线 2 都高于母线 3。位置 {position(tap)} 被标出：匝数为 {turns}，母线 2 为 {values[0][1][1]}，"
                   f"母线 3 为 {values[1][1][1]}：{verdict_zh(row)}。"), fixed=True)
    plot = Plot(fig, 44.0, top, 380.0, plot_h, (-2.5, 2.5), (0.88, 1.08))
    plot.band(tap - 0.3, tap + 0.3, "accent")
    fig.add(f'<rect x="{plot.x:.2f}" y="{plot.py(1 + band):.2f}" width="{plot.w:.2f}" height="{plot.py(1 - band) - plot.py(1 + band):.2f}" class="t1" style="stroke:none"/>')
    plot.grid([0.90, 0.95, 1.00, 1.05], ["0.90", "0.95", "1.00", unit("1.05", "pu")], zero=False)
    for limit in (1 - band, 1 + band):
        plot.reference(limit)
    for bus, cls in (("2", "s1"), ("3", "s2")):
        plot.curve([(r["tap"], v(r["voltage"][bus])) for r in rows], cls + " thick")
        for r in rows:
            fig.node(plot.px(r["tap"]), plot.py(v(r["voltage"][bus])), cls + "f")
        plot.marker(tap, v(row["voltage"][bus]), cls + "f")
    plot.xticks([t for t in nd.T1_TAPS], [position(t) for t in nd.T1_TAPS])
    plot.xaxis()
    lines = [T(f"position {position(tap)}: {turns} of the turns", f"位置 {position(tap)}：匝数为 {turns}"),
             T(f"bus 2: {values[0][1][0]}", f"母线 2：{values[0][1][1]}"),
             T(f"bus 3: {values[1][1][0]}", f"母线 3：{values[1][1][1]}"),
             T(*values[2][1])]
    y = top + plot_h + s * 2.4
    for line in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, line, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", "s1", T("bus 2, the 400 V busbar", "母线 2，400 V 母线")), ("line", "s2", T("bus 3, the load", "母线 3，负载")),
                ("dash", "sec", T(f"assumed band, {pct(band, 0)} either side", f"假设的电压允许范围，上下各 {pct(band, 0)}"))])
    return fig


def taps_step(tap: int) -> dict:
    row = tap_row(tap)
    values = tap_readouts(tap)
    name = position(tap)
    turns = pct(v(row["ratio"]), 1)
    return {
        "number": tap,
        "value": both(lambda: name),
        "alt": both(lambda: T(f"Tap position {name}, {turns} of the turns on the 11 kV winding: bus 2 at {values[0][1][0]}, bus 3 at {values[1][1][0]}; "
                              f"{values[2][1][0]}.",
                              f"分接头位置 {name}，11 kV 绕组匝数为 {turns}：母线 2 为 {values[0][1][1]}，母线 3 为 {values[1][1][1]}；{values[2][1][1]}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: T(*value))} for label, value in values],
    }


FIGURES = {
    "ps03-windings": fig_windings,
    "ps03-phase-shift": fig_phase_shift,
    "ps03-cost": fig_cost,
    "ps03-one-phase": fig_one_phase,
    "ps03-taps": fig_taps,
}

INTERACTIVE = {
    "ps03-taps": {
        "parameter": {"id": "tap-position", "kind": "range", "label": lambda: T("Tap position of T1", "T1 的分接头位置")},
        "steps": lab.TAPS, "default": 0,
        "frame": fig_taps, "describe": taps_step,
    },
}
