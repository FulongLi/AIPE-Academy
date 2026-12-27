"""Figures of the lesson "Unbalanced faults: one phase to earth, two phases, two phases to earth" (Power Systems,
lesson 9), drawn from labs/power-systems/ps_unbalanced_faults.py. The course network is an assumed design that
describes no real site; every figure is a calculation on it, none is a measurement. The connections of the sequence
networks are drawn with the schematic kit, the voltages of the healthy phases with the phasor kit."""
from __future__ import annotations

import functools
import math

import network_design as nd
import ps_unbalanced_faults as lab
from figure_tools import Figure, PhasorDiagram, Plot, Schematic, T, both, narrow, num, size, sym, unit, units, v

OUT = "assets/power-systems/network-analysis"
PREFIX = "ps09-"
Z1, Z2, Z0 = sym("Z", "1"), sym("Z", "2"), sym("Z", "0")


@functools.lru_cache(maxsize=None)
def result() -> dict:
    return lab.analyse()


def c(quantity: dict) -> complex:
    return complex(quantity["re"], quantity["im"])


def z_text(impedance: dict) -> str:
    """r + jx as the lesson prints it: the resistance with two decimals, the reactance with four."""
    return f"{v(impedance['r']):.2f} + j{v(impedance['x']):.4f} pu"


def ka(quantity: dict) -> str:
    return num(v(quantity) / 1e3, 2, "kA")


def pu(quantity: dict, digits: int = 2) -> str:
    return num(v(quantity), digits, "pu")


def pc(quantity: dict) -> str:
    return num(100.0 * v(quantity), 0, "%")


# ----------------------------------------------------------------------------- key picture: one phase to earth

def fig_one_phase() -> Figure:
    r = result()
    z, f = r["sequence_impedances"], r["faults"]["one-phase-to-earth"]
    fig = Figure(470, T("One phase to earth: the three sequence networks in series, so one current flows through all three",
                        "单相接地：三个序网络串联，同一个电流流过三者"),
                 T("Connection of the sequence networks for a fault of phase a to earth at bus 3, per unit on 100 kVA; the source is the phase "
                   "voltage before the fault. Calculated from assumed data, not measured",
                   "母线 3 的 a 相接地短路时序网络的连接，以 100 kVA 为基准的标幺值；电源是故障前的相电压。由假设数据计算，不是测量值"),
                 T(f"One loop drawn from top to bottom: a voltage source of 1 per unit, the positive-sequence impedance {z_text(z['positive'])}, the "
                   f"negative-sequence impedance of the same value and the zero-sequence impedance {z_text(z['zero'])}, all in series, with a wire "
                   f"closing the loop at the left. The same current of {pu(f['sequence_currents']['positive'] | {'value': f['sequence_currents']['positive']['abs']})} "
                   f"flows through all three; the current in the fault is three times that, {ka(f['current'])}.",
                   f"一个自上而下的回路：1 标幺值的电压源、正序阻抗 {z_text(z['positive'])}、数值相同的负序阻抗和零序阻抗 {z_text(z['zero'])} 全部串联，"
                   f"左边一根导线把回路闭合。同一个电流 {pu(f['sequence_currents']['positive'] | {'value': f['sequence_currents']['positive']['abs']})} 流过三者；"
                   f"故障点的电流是它的三倍，即 {ka(f['current'])}。"))
    sch = Schematic(fig, y=24)
    source = sch.part("source_ac", (9, 2), label=sym("E"), value="1 pu", side="right")
    z1 = sch.part("impedance", (9, 8), label=T("positive ", "正序 ") + Z1, value=z_text(z["positive"]), side="right")
    z2 = sch.part("impedance", (9, 14), label=T("negative ", "负序 ") + Z2, value=z_text(z["negative"]), side="right")
    z0 = sch.part("impedance", (9, 20), label=T("zero ", "零序 ") + Z0, value=z_text(z["zero"]), side="right", accent=True)
    sch.wire(source.pin("n"), z1.pin("a"))
    sch.wire(z1.pin("b"), z2.pin("a"))
    sch.wire(z2.pin("b"), z0.pin("a"))
    sch.wire(z0.pin("b"), (4, 22), (4, 0), source.pin("p"))
    sch.arrow((3, 13), (3, 9), sym("I", "0"), "s1", side="left")
    sch.draw()
    i = f["sequence_currents"]["positive"]["abs"]
    fig.note(T(f"The loop holds {z_text(z['series_of_three'])}, a magnitude of {pu(z['series_of_three']['magnitude'], 3)}: each sequence current is "
               f"{num(i, 2, 'pu')}, and the current in the fault is three times that, {ka(f['current'])} RMS.",
               f"回路阻抗为 {z_text(z['series_of_three'])}，模为 {pu(z['series_of_three']['magnitude'], 3)}：每个序电流为 {num(i, 2, 'pu')}，"
               f"故障点电流是它的三倍，有效值 {ka(f['current'])}。"))
    return fig


# ----------------------------------------------------------------------------- two phases, and two phases to earth

def fig_two_phases() -> Figure:
    r = result()
    z = r["sequence_impedances"]
    two, earth, three = r["faults"]["two-phases"], r["faults"]["two-phases-to-earth"], r["faults"]["three-phase"]
    fig = Figure(330, T("Two phases: the positive and the negative network joined; with earth the zero network joins them in parallel",
                        "两相短路：正序与负序网络相连；两相接地时零序网络再并联进来"),
                 T("Connections of the sequence networks for a fault between phases b and c at bus 3, without and with earth; per unit on 100 kVA. "
                   "Calculated from assumed data, not measured",
                   "母线 3 的 b、c 两相短路（不接地与接地）时序网络的连接；以 100 kVA 为基准的标幺值。由假设数据计算，不是测量值"),
                 T(f"Two circuits, one above the other. Above, for a fault between two phases: a voltage source and the positive-sequence impedance "
                   f"feed the negative-sequence impedance in one loop, and the zero-sequence impedance stands apart, unconnected. Below, for two "
                   f"phases to earth: the same loop with the zero-sequence impedance connected across the negative-sequence impedance. The largest fault "
                   f"currents are {ka(two['current'])} and {ka(earth['current'])}, against {ka(three['current'])} for the three-phase fault.",
                   f"上下两个电路。上面是两相短路：电压源和正序阻抗在一个回路中向负序阻抗供电，零序阻抗单独放在一旁，没有接入。下面是两相接地短路："
                   f"同一个回路，零序阻抗并联在负序阻抗两端。短路电流分别为 {ka(two['current'])} 和 {ka(earth['current'])}，三相短路为 {ka(three['current'])}。"))
    sch = Schematic(fig, y=30)
    for top, with_earth in ((0, False), (11, True)):
        source = sch.part("source_ac", (3, top + 3), label=sym("E"), side="left")
        z1 = sch.part("impedance", (8, top + 1), "left", label=Z1)
        z2 = sch.part("impedance", (13, top + 3), label=Z2)
        z0 = sch.part("impedance", (19, top + 3), label=Z0, cls="ink" if with_earth else "sec", open_pins=() if with_earth else ("a", "b"))
        sch.wire(source.pin("p"), z1.pin("a"))
        sch.wire(z1.pin("b"), z2.pin("a"))
        sch.wire(z2.pin("b"), source.pin("n"))
        if with_earth:
            sch.wire(z2.pin("a"), z0.pin("a"))
            sch.wire(z2.pin("b"), z0.pin("b"))
        sch.label((11, top - 2), T("two phases to earth", "两相接地短路") if with_earth else T("two phases", "两相短路"), side="above")
    sch.draw()
    fig.note(T(f"Two phases: {ka(two['current'])} in each faulted phase, {pc(two['against_three_phase'])} of the three-phase {ka(three['current'])}, and none "
               f"to earth. Two phases to earth: {num(earth['phase_currents']['b']['abs'] / 1e3, 2, 'kA')} in phase b and {num(earth['phase_currents']['c']['abs'] / 1e3, 2, 'kA')} in phase c, {ka(earth['earth_current'])} to earth. RMS values.",
               f"两相短路：每个故障相 {ka(two['current'])}，为三相短路 {ka(three['current'])} 的 {pc(two['against_three_phase'])}，没有入地电流。"
               f"两相接地短路：b 相 {num(earth['phase_currents']['b']['abs'] / 1e3, 2, 'kA')}，c 相 {num(earth['phase_currents']['c']['abs'] / 1e3, 2, 'kA')}，入地电流 {ka(earth['earth_current'])}。均为有效值。"))
    return fig


# ----------------------------------------------------------------------------- the voltages of the healthy phases

def fig_healthy() -> Figure:
    r = result()
    f = r["faults"]["one-phase-to-earth"]
    volts = f["phase_voltages"]
    hb, hc = f["healthy_voltages"]["b"], f["healthy_voltages"]["c"]
    fig = Figure(300, T("During the earth fault the faulted phase has no voltage and the two healthy phases rise above their normal voltage",
                        "接地短路期间，故障相电压为零，两个非故障相的电压高于正常值"),
                 T("Phasor diagram of the phase-to-earth voltages at bus 3, before a fault of phase a to earth (grey) and during it; per unit of the "
                   "phase voltage before the fault. A calculation on assumed data, not a measurement",
                   "母线 3 各相对地电压的相量图：a 相接地短路之前（灰色）和短路期间；以故障前相电压为基准的标幺值。基于假设数据的计算结果，不是测量值"),
                 T(f"Five arrows from one origin. Three grey arrows of equal length, a third of a turn apart, are the voltages before the fault. "
                   f"During the fault the voltage of phase a is zero and is not drawn. The voltage of phase b is {pu(hb['per_unit'])} long and lies "
                   f"{abs(volts['b']['deg']) - 120.0:.0f} degrees further from phase a than before; that of phase c is {pu(hc['per_unit'])} long and "
                   f"{volts['c']['deg'] - 120.0:.0f} degrees further.",
                   f"从同一原点出发的五个箭头。三个等长、互差三分之一周的灰色箭头是故障前的电压。故障期间 a 相电压为零，没有画出。"
                   f"b 相电压长 {pu(hb['per_unit'])}，比故障前离 a 相远 {abs(volts['b']['deg']) - 120.0:.0f} 度；"
                   f"c 相电压长 {pu(hc['per_unit'])}，远 {volts['c']['deg'] - 120.0:.0f} 度。"))
    pd = PhasorDiagram(fig, 20, 8, 400, 290 if narrow() else 250)
    a = lab.operator()
    pd.phasor(1.0, sym("V", "a"), "voltage", cls="sec")
    pd.phasor(a * a, None, "voltage", cls="sec")
    pd.phasor(a, None, "voltage", cls="sec")
    pd.phasor(c(volts["b"]), sym("V", "b"), "voltage", cls="s2")
    pd.phasor(c(volts["c"]), sym("V", "c"), "voltage", cls="s3")
    pd.draw()
    fig.legend([("line", "sec", T("before the fault: 1 pu each", "故障前：各相 1 pu")),
                ("line", "s2", T(f"phase b during the fault: {pu(hb['per_unit'])}", f"故障期间 b 相：{pu(hb['per_unit'])}")),
                ("line", "s3", T(f"phase c during the fault: {pu(hc['per_unit'])}", f"故障期间 c 相：{pu(hc['per_unit'])}"))])
    fig.note(T(f"1 pu is the phase voltage before the fault, {num(v(r['inputs']['voltage_before_fault']['phase']), 0, 'V')} RMS: the healthy phases stand at "
               f"{num(v(hb['volts']), 0, 'V')} and {num(v(hc['volts']), 0, 'V')} to earth. Phase a, at zero, is not drawn.",
               f"1 pu 是故障前的相电压，有效值 {num(v(r['inputs']['voltage_before_fault']['phase']), 0, 'V')}：非故障相对地电压为 "
               f"{num(v(hb['volts']), 0, 'V')} 和 {num(v(hc['volts']), 0, 'V')}。a 相电压为零，没有画出。"))
    return fig


# ----------------------------------------------------------------------------- the zero-sequence impedance as the lever (interactive)

@functools.lru_cache(maxsize=None)
def ratio_row(ratio: float) -> dict:
    return next(row for row in result()["against_cable_ratio"] if v(row["cable_ratio"]) == ratio)


@functools.lru_cache(maxsize=1)
def ratio_curves() -> list[dict]:
    """The same row at closely spaced ratios, for the curves between the steps."""
    return [lab.earth_fault_row(3, 1.0 + k / 10.0, 0.0) for k in range(51)]


def ratio_readouts(ratio: float) -> list[tuple[tuple[str, str], str]]:
    row = ratio_row(ratio)
    highest = max(v(row["voltage_b"]["per_unit"]), v(row["voltage_c"]["per_unit"]))
    return [(("Earth-fault current", "接地短路电流"), ka(row["current"])),
            (("Of the three-phase current", "占三相短路电流"), pc(row["against_three_phase"])),
            (("Highest healthy-phase voltage", "非故障相最高电压"), num(highest, 2, "pu"))]


def fig_earthing(ratio: float | None = None) -> Figure:
    ratio = nd.CABLE_ZERO_SEQUENCE_RATIO if ratio is None else ratio
    row, values = ratio_row(ratio), ratio_readouts(ratio)
    three = v(row["three_phase_current"]) / 1e3
    isolated = v(result()["earthing"]["star_point_isolated"]["highest_healthy_voltage"])
    st, s = size("text"), size("small")
    top1, h1, h2 = s * 1.2, 96.0, 110.0
    top2 = top1 + h1 + s * 2.4
    height = top2 + h2 + s * 2.6 + st * 1.5 * 3 + 6.0
    fig = Figure(height, T("A larger zero-sequence impedance means less current in an earth fault and more voltage on the healthy phases",
                           "零序阻抗越大，接地短路电流越小，非故障相电压越高"),
                 T("Fault of phase a to earth at bus 3 against the zero-sequence impedance of the cable, in multiples of its positive-sequence "
                   "impedance: current in kA (RMS) above, voltages of phases b and c in per unit of the phase voltage before the fault below. "
                   "Calculated from assumed data, not measured",
                   "母线 3 的 a 相接地短路随电缆零序阻抗（以其正序阻抗的倍数表示）的变化：上图为电流（kA，有效值），下图为 b、c 相电压（以故障前相电压为基准的标幺值）。"
                   "由假设数据计算，不是测量值"),
                 T(f"Two plots against the zero-sequence impedance of the cable, from 1 to 6 times its positive-sequence impedance. Above, the "
                   f"earth-fault current falls along a curve; at 1 times it is slightly above the dashed line at the three-phase fault current of {three:.2f} kA, and it lies below from there on. Below, the "
                   f"voltages of the two healthy phases rise along two curves towards a dashed line at {isolated:.2f} per unit, the value with an "
                   f"isolated star point. At {ratio:g} times the current is {values[0][1]}, {values[1][1]} of the three-phase current, and the "
                   f"healthy phases stand at {pu(row['voltage_b']['per_unit'])} and {pu(row['voltage_c']['per_unit'])}.",
                   f"两幅图，横轴是电缆的零序阻抗，从其正序阻抗的 1 倍到 6 倍。上图中接地短路电流沿曲线下降：在 1 倍处略高于三相短路电流 {three:.2f} kA 的虚线，此后在虚线以下。"
                   f"下图中两个非故障相的电压沿两条曲线上升，趋向 {isolated:.2f} 标幺值处的虚线，即中性点不接地时的值。"
                   f"在 {ratio:g} 倍处，电流为 {values[0][1]}，是三相短路电流的 {values[1][1]}，非故障相电压为 {pu(row['voltage_b']['per_unit'])} 和 "
                   f"{pu(row['voltage_c']['per_unit'])}。"), fixed=True)
    curves = ratio_curves()
    xs = [v(item["cable_ratio"]) for item in curves]
    ticks = [1, 2, 3, 4, 5, 6]
    upper = Plot(fig, 44, top1, 380, h1, (0.8, 6.2), (0.0, 1.8))
    # No gridline where the name of a dashed line stands; the top tick carries the unit in both editions.
    upper.grid([0.0, 0.5, 1.0], ["0", "0.5", "1 kA" if narrow() else "1.0 kA"])
    upper.reference(three)
    fig.text(upper.x + upper.w - units(4), upper.py(three) - s * 0.45, T(f"three-phase fault: {three:.2f} kA", f"三相短路：{three:.2f} kA"), "s secf", "end")
    # A thin line from each axis up to the marker of the step: it stops there, clear of the names of the dashed lines.
    fig.line(upper.px(ratio), upper.py(v(row["current"]) / 1e3), upper.px(ratio), upper.y + upper.h, "sec thin")
    upper.curve([(x, v(item["current"]) / 1e3) for x, item in zip(xs, curves)], "s1 thick")
    upper.marker(ratio, v(row["current"]) / 1e3, "s1f")
    upper.xaxis()
    lower = Plot(fig, 44, top2, 380, h2, (0.8, 6.2), (0.8, 1.8))
    # The narrow margin holds four characters, so there the unit stands with the lowest tick.
    lower.grid([1.0, 1.2, 1.4], ["1 pu", "1.2", "1.4"] if narrow() else ["1.0", "1.2", "1.4 pu"], zero=False)
    lower.reference(isolated, T(f"star point isolated: {isolated:.2f} pu", f"中性点不接地：{isolated:.2f} pu"), above=False)
    fig.line(lower.px(ratio), lower.py(v(row["voltage_c"]["per_unit"])), lower.px(ratio), lower.y + lower.h, "sec thin")
    for key, cls in (("voltage_b", "s2"), ("voltage_c", "s3")):
        lower.curve([(x, v(item[key]["per_unit"])) for x, item in zip(xs, curves)], cls + " thick")
        lower.marker(ratio, v(row[key]["per_unit"]), cls + "f")
    lower.xticks(ticks, [str(t) for t in ticks[:-1]] + [T("6 times", "6 倍")])
    lower.xaxis()
    lines = [T(f"cable zero sequence \u00d7 {ratio:g}: earth fault {values[0][1]}", f"电缆零序 {ratio:g} 倍：接地短路 {values[0][1]}"),
             T(f"{values[1][1]} of the three-phase current", f"三相短路电流的 {values[1][1]}"),
             T(f"healthy phases: {pu(row['voltage_b']['per_unit'])}, {pu(row['voltage_c']['per_unit'])}",
               f"非故障相：{pu(row['voltage_b']['per_unit'])}、{pu(row['voltage_c']['per_unit'])}")]
    y = top2 + h2 + s * 2.6
    for line in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, line, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", "s1", T("current of phase a, into the fault", "a 相电流，流入故障点")),
                ("line", "s2", T("voltage of phase b", "b 相电压")), ("line", "s3", T("voltage of phase c", "c 相电压"))])
    return fig


def earthing_step(ratio: float) -> dict:
    row, values = ratio_row(ratio), ratio_readouts(ratio)
    return {
        "number": ratio,
        "value": both(lambda: T(f"\u00d7 {ratio:g}", f"{ratio:g} 倍")),
        "alt": both(lambda: T(f"Cable with {ratio:g} times its positive-sequence impedance in the zero sequence: the earth fault at bus 3 draws {values[0][1]}, "
                              f"{values[1][1]} of the three-phase current; healthy phases at {pu(row['voltage_b']['per_unit'])} and {pu(row['voltage_c']['per_unit'])}.",
                              f"电缆零序阻抗为其正序阻抗的 {ratio:g} 倍：母线 3 单相接地短路的电流为 {values[0][1]}，是三相短路电流的 {values[1][1]}；"
                              f"非故障相电压为 {pu(row['voltage_b']['per_unit'])} 和 {pu(row['voltage_c']['per_unit'])}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: value)} for label, value in values],
    }


# ----------------------------------------------------------------------------- what a converter is in the sequence networks

def fig_converter() -> Figure:
    r = result()
    z, conv = r["sequence_impedances"], r["converter"]
    limit = num(v(conv["fault_current"]), 1, "A")
    fig = Figure(420, T("The grid is an impedance in each sequence; a converter is a current that its control chooses, in each sequence",
                        "电网在每个序中都是一个阻抗；变换器在每个序中都是由控制决定的电流"),
                 T("Positive- and negative-sequence network of the grid seen from bus 3 (left) and of the converter of the course (right). "
                   "The converter's limit is assumed; a model, not a measurement",
                   "从母线 3 看电网的正序、负序网络（左）和课程中变换器的正序、负序网络（右）。变换器的电流限值为假设值；这是模型，不是测量值"),
                 T(f"Four small circuits in two columns. Left, the grid: in the positive sequence a voltage source behind an impedance, in the "
                   f"negative sequence the impedance alone. Right, the converter: in the positive sequence a current source of at most {limit}, in "
                   f"the negative sequence a current source drawn in grey, whose current the control chooses and which is zero when the converter "
                   f"keeps its three currents balanced.",
                   f"两列共四个小电路。左边是电网：正序中是阻抗后面的电压源，负序中只有阻抗。右边是变换器：正序中是不超过 {limit} 的电流源，"
                   f"负序中是一个画成灰色的电流源，它的电流由控制决定；变换器保持三相电流对称时，这个电流为零。"))
    sch = Schematic(fig, y=30)
    for top, negative in ((0, False), (14, True)):
        # the grid
        za = sch.part("impedance", (4, top + 2), label=Z2 if negative else Z1, side="right")
        sch.terminal((4, top), None)
        sch.terminal((4, top + 10), None)
        if negative:
            sch.wire(za.pin("b"), (4, top + 10))
        else:
            source = sch.part("source_ac", (4, top + 8), label=sym("E"), side="right")
            sch.wire(za.pin("b"), source.pin("p"))
        # the converter
        current = sch.part("source_current", (12, top + 5), label=sym("I", "2") if negative else sym("I", "1"),
                           value=T("by the control", "由控制决定") if negative else f"\u2264 {limit}",
                           side="right", cls="sec" if negative else "ink")
        sch.terminal((12, top), None)
        sch.terminal((12, top + 10), None)
        sch.wire((12, top), current.pin("p"))
        sch.wire(current.pin("n"), (12, top + 10))
        sch.label((0, top + 5), T("negative", "负序") if negative else T("positive", "正序"), side="left")
    sch.label((4, -1.5), T("grid", "电网"), side="above")
    sch.label((12, -1.5), T("converter", "变换器"), side="above")
    sch.draw()
    fig.note(T(f"Grid, seen from bus 3: {Z1_PLAIN} = {Z2_PLAIN} = {z_text(z['positive'])}. Converter: {num(v(conv['current_limit']), 1)} times its rated "
               f"{num(v(conv['rated_current']), 1, 'A')}, an assumed limit; {num(100.0 * v(conv['against_earth_fault_current_of_grid']), 1, '%')} of the "
               f"grid's earth-fault current.",
               f"从母线 3 看电网：{Z1_PLAIN} = {Z2_PLAIN} = {z_text(z['positive'])}。变换器：额定电流 {num(v(conv['rated_current']), 1, 'A')} 的 "
               f"{num(v(conv['current_limit']), 1)} 倍，这是假设的限值；相当于电网接地短路电流的 {num(100.0 * v(conv['against_earth_fault_current_of_grid']), 1, '%')}。"))
    return fig


Z1_PLAIN, Z2_PLAIN = "Z1", "Z2"

FIGURES = {
    "ps09-one-phase": fig_one_phase,
    "ps09-two-phases": fig_two_phases,
    "ps09-healthy": fig_healthy,
    "ps09-earthing": fig_earthing,
    "ps09-converter": fig_converter,
}

INTERACTIVE = {
    "ps09-earthing": {
        "parameter": {"id": "cable-zero-sequence-ratio", "kind": "range",
                      "label": lambda: T("Zero-sequence impedance of the cable", "电缆的零序阻抗")},
        "steps": lab.CABLE_RATIOS, "default": nd.CABLE_ZERO_SEQUENCE_RATIO,
        "frame": fig_earthing, "describe": earthing_step,
    },
}
