"""Figures of the lesson "Lines and cables: resistance, reactance and voltage drop" (Power Systems, lesson 2), drawn
from labs/power-systems/ps_lines.py. Cable A and its load are those of the course network, an assumed design that
describes no real site; every figure is a calculation on it, none is a measurement. The circuit is drawn with the
schematic kit and the phasor diagrams with the phasor kit."""
from __future__ import annotations

import functools

import network_design as nd
import ps_lines as lab
from figure_tools import OMEGA, narrow, Figure, PhasorDiagram, Plot, Schematic, T, both, size, sym, unit, units, v

OUT = "assets/power-systems/ac-power-networks"
PREFIX = "ps02-"
DELTA_V = "\u0394" + sym("V")
VOLTAGE_SCALE = 2700.0   # canvas units for one per unit of voltage drop, in every frame of the interactive figure
CURRENT_SCALE = 150.0    # canvas units for one per unit of current
ORIGIN = (36.0, 30.0)


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


def pc(value: float, digits: int = 2) -> str:
    return f"{100.0 * value:.{digits}f} %"


def z(row: dict, key: str) -> complex:
    return complex(row[key]["re"], row[key]["im"])


# ----------------------------------------------------------------------------- key picture: the cable as a circuit

def fig_cable() -> Figure:
    r = result()
    c, charging = r["cable"], r["charging"]
    fig = Figure(280, T("A short cable is a resistance and a reactance in series; its capacitance is there, and at 400 V it may be left out",
                        "短电缆就是串联的电阻和电抗；电容确实存在，但在 400 V 下可以忽略"),
                 T("One phase of cable A, star equivalent: series resistance and reactance, and the capacitance to neutral, half at each end, dashed. Assumed data",
                   "电缆 A 的一相（星形等效）：串联电阻和电抗，以及对中性点的电容（两端各一半，用虚线画出）。假设数据"),
                 T(f"A circuit. Between the sending end on the left and the far end on the right, the upper conductor holds a resistance of "
                   f"{v(c['r_ohm']):.3f} ohms and a reactance of {v(c['x_ohm']):.3f} ohms in series; the lower conductor is the neutral. A dashed "
                   f"capacitor stands across each end: together they are the capacitance of the cable, whose charging power is "
                   f"{v(charging['at_400v']):.1f} var at 400 V. Arrows show the voltage of each end and the current.",
                   f"一个电路。左边是首端，右边是末端；上面的导线中串联着 {v(c['r_ohm']):.3f} 欧的电阻和 {v(c['x_ohm']):.3f} 欧的电抗，下面的导线是中性线。"
                   f"两端各跨接一只用虚线画出的电容：它们合起来是电缆的电容，在 400 V 下的充电功率为 {v(charging['at_400v']):.1f} var。箭头标出两端的电压和电流。"))
    sch = Schematic(fig, y=46)
    a_top, a_bot = sch.terminal((0, 1)), sch.terminal((0, 9))
    b_top, b_bot = sch.terminal((24, 1)), sch.terminal((24, 9))
    res = sch.part("resistor", (9, 1), "left", label=sym("r"), value=f"{v(c['r_ohm']):.3f} {OMEGA}")
    ind = sch.part("inductor", (15, 1), "left", label="j" + sym("x"), value=f"j{v(c['x_ohm']):.3f} {OMEGA}")
    c1 = sch.part("capacitor", (4, 5), label=sym("C") + "/2", side="right", cls="sec dash")
    c2 = sch.part("capacitor", (20, 5), label=sym("C") + "/2", side="left", cls="sec dash")
    sch.wire(a_top, res.pin("a"))
    sch.wire(res.pin("b"), ind.pin("a"))
    sch.wire(ind.pin("b"), b_top)
    sch.wire(a_bot, b_bot)
    for cap in (c1, c2):
        sch.wire((cap.at[0], 1), cap.pin("a"), cls="sec dash")
        sch.wire(cap.pin("b"), (cap.at[0], 9), cls="sec dash")
    sch.measure((0, 9), (0, 1), sym("V", "1"), side="left", offset=(-1.5, 0.0))
    sch.measure((24, 9), (24, 1), sym("V", "2"), side="right", offset=(1.5, 0.0))
    sch.arrow((10.5, 2.5), (13.5, 2.5), sym("I"), "s2")
    sch.draw()
    fig.note(T(f"{v(r['inputs']['length']):.0f} m of the assumed cable. Its capacitance gives {v(charging['at_400v']):.1f} var at 400 V, against "
               f"{v(r['load']['reactive_power']) / 1e3:.1f} kvar of the load: left out. At 11 kV the same capacitance would give {v(charging['at_11kv']) / 1e3:.2f} kvar.",
               f"{v(r['inputs']['length']):.0f} m 的假设电缆。它的电容在 400 V 下产生 {v(charging['at_400v']):.1f} var，而负载的无功为 "
               f"{v(r['load']['reactive_power']) / 1e3:.1f} kvar：可以忽略。同样的电容在 11 kV 下会产生 {v(charging['at_11kv']) / 1e3:.2f} kvar。"))
    return fig


# ----------------------------------------------------------------------------- the drop as phasors

def fig_drop() -> Figure:
    r = result()
    e, a = r["ends"], r["approximation"]
    fig = Figure(260, T("The voltage drop lies almost along the voltage, so nearly all of it is lost in magnitude",
                        "电压降落几乎与电压同方向，所以它几乎全部成为电压损耗"),
                 T("Phasor diagram at the tips of the two voltages, enlarged: the origin is the tip of the far-end voltage, which points along the axis. "
                   "Cable A with its load, far end at nominal voltage. A calculation on assumed data, not a measurement",
                   "两个电压相量末端处的放大相量图：原点是末端电压相量的尖端，末端电压沿轴线方向。电缆 A 带其负载，末端为额定电压。基于假设数据的计算结果，不是测量值"),
                 T(f"A phasor diagram of three arrows. From the origin, the tip of the far-end voltage, the drop across the resistance points down to the "
                   f"right, along the current, which lags the voltage. On its tip the drop across the reactance stands a quarter turn ahead and is a "
                   f"quarter as long. Their sum, the voltage drop of {pc(v(e['drop_of_phasors']))}, lies only {abs(e['drop']['deg']):.1f} degrees below the "
                   f"axis, so the sending-end voltage is {pc(v(e['loss_of_magnitude']))} larger in magnitude than the far-end voltage and "
                   f"{abs(v(e['angle'])):.2f} degrees behind it.",
                   f"由三个箭头组成的相量图。原点是末端电压相量的尖端；电阻上的压降从原点指向右下方，与滞后于电压的电流同方向。电抗上的压降接在它的尖端，"
                   f"超前四分之一周，长度是它的四分之一。两者之和就是电压降落，为 {pc(v(e['drop_of_phasors']))}，只比轴线低 {abs(e['drop']['deg']):.1f} 度，"
                   f"所以首端电压的幅值比末端电压大 {pc(v(e['loss_of_magnitude']))}，相位落后 {abs(v(e['angle'])):.2f} 度。"))
    pd = PhasorDiagram(fig, 20, 8, 400, 230 if narrow() else 160)
    ri = pd.phasor(z(e, "r_i"), sym("r") + sym("I"), "voltage", cls="s1")
    pd.phasor(z(e, "x_i"), "j" + sym("x") + sym("I"), "voltage", cls="s2", on=ri)
    pd.phasor(z(e, "drop"), DELTA_V, "voltage", cls="s4", place="middle")
    pd.axis()
    pd.draw()
    fig.legend([("line", "s1", T(f"across the resistance, along the current: {pc(abs(z(e, 'r_i')))}", f"电阻上的压降，与电流同方向：{pc(abs(z(e, 'r_i')))}")),
                ("line", "s2", T(f"across the reactance, a quarter turn ahead: {pc(abs(z(e, 'x_i')))}", f"电抗上的压降，超前四分之一周：{pc(abs(z(e, 'x_i')))}")),
                ("line", "s4", T(f"voltage drop: {pc(v(e['drop_of_phasors']))}", f"电压降落：{pc(v(e['drop_of_phasors']))}"))])
    fig.note(T(f"Along the axis the drop measures {pc(v(a['sum']))}, across it {pc(abs(v(a['across'])))}. The voltages themselves are about "
               f"{1.0 / v(e['drop_of_phasors']):.0f} times as long as the drop and are not drawn.",
               f"电压降落沿轴线方向的分量为 {pc(v(a['sum']))}，垂直于轴线的分量为 {pc(abs(v(a['across'])))}。两个电压相量本身约为电压降落的 "
               f"{1.0 / v(e['drop_of_phasors']):.0f} 倍长，图中没有画出。"))
    return fig


# ----------------------------------------------------------------------------- stacked rows of r p and x q

def rows_figure(fig: Figure, rows: list[tuple[str, list[tuple[float, str]], str]], top: float, pitch: float, most: float, ticks: list[float]) -> Plot:
    """Rows of stacked bars on one percentage scale: (name, [(value in per unit, fill class)], text at the end of the bar)."""
    s = size("small")
    plot = Plot(fig, 58.0, top, 372.0, pitch * len(rows), (0.0, most), (0.0, 1.0))
    for value in ticks:
        fig.line(plot.px(value), plot.y - 4.0, plot.px(value), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, [unit(f"{100 * value:g}", "%") if value == ticks[-1] else f"{100 * value:g}" for value in ticks])
    plot.xaxis()
    bar = pitch - s * 1.5 - 8.0
    for k, (name, parts, tail) in enumerate(rows):
        y = top + k * pitch
        fig.text(plot.x, y + s * 1.0, name, "s")
        start = 0.0
        for value, cls in parts:
            if value <= 0.0:   # a part that is not there is not drawn
                continue
            fig.add(f'<rect x="{plot.px(start):.2f}" y="{y + s * 1.5:.2f}" width="{max(plot.px(start + value) - plot.px(start) - 1.0, 0.6):.2f}" height="{bar:.2f}" class="{cls}" style="stroke:none"/>')
            start += value
        fig.text(plot.px(start) + units(6), y + s * 1.5 + bar / 2 + s * 0.35, tail, "s num")
    return plot


def fig_approximation() -> Figure:
    r = result()
    e, a = r["ends"], r["approximation"]
    s = size("small")
    pitch = 46.0
    fig = Figure(s * 1.4 + pitch * 3 + s * 2.2, T("r p + x q gives the loss of voltage almost exactly, and shows which power causes it",
                                                    "r p + x q 几乎精确地给出电压损耗，并显示它是由哪种功率造成的"),
                 T("Cable A with its load, in per cent of nominal voltage: the two terms of the approximation, the exact loss of magnitude and the drop of the "
                   "phasors. A calculation on assumed data, not a measurement",
                   "电缆 A 带其负载，以额定电压的百分数表示：近似式的两项、精确的电压损耗以及电压降落。基于假设数据的计算结果，不是测量值"),
                 T(f"Three horizontal bars on a scale from 0 to 6 per cent. The first is made of two parts: {pc(v(a['r_p']))} from the resistance times the "
                   f"active power and {pc(v(a['x_q']))} from the reactance times the reactive power, {pc(v(a['sum']))} together. The second is the exact "
                   f"loss of voltage magnitude, {pc(v(e['loss_of_magnitude']))}. The third is the drop between the two phasors, {pc(v(e['drop_of_phasors']))}.",
                   f"0 到 6 % 刻度上的三条水平条形。第一条由两段组成：电阻乘有功功率的 {pc(v(a['r_p']))} 和电抗乘无功功率的 {pc(v(a['x_q']))}，合计 {pc(v(a['sum']))}。"
                   f"第二条是精确的电压损耗 {pc(v(e['loss_of_magnitude']))}。第三条是两个相量之间的电压降落 {pc(v(e['drop_of_phasors']))}。"))
    rows = [(T(f"r p + x q = {pc(v(a['r_p']))} + {pc(v(a['x_q']))}", f"近似式：r p + x q = {pc(v(a['r_p']))} + {pc(v(a['x_q']))}"), [(v(a["r_p"]), "s1f"), (v(a["x_q"]), "s2f")], pc(v(a["sum"]))),
            (T("exact loss of voltage magnitude", "精确的电压损耗（幅值之差）"), [(v(e["loss_of_magnitude"]), "s3f")], pc(v(e["loss_of_magnitude"]))),
            (T("voltage drop between the phasors", "电压降落（相量之差）"), [(v(e["drop_of_phasors"]), "s4f")], pc(v(e["drop_of_phasors"])))]
    rows_figure(fig, rows, s * 1.4, pitch, 0.06, [0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06])
    fig.cursor = s * 1.6
    fig.legend([("box", "s1f", T("r p: resistance times active power", "r p：电阻乘有功功率")), ("box", "s2f", T("x q: reactance times reactive power", "x q：电抗乘无功功率"))])
    return fig


# ----------------------------------------------------------------------------- the ratio of resistance to reactance

def fig_ratio() -> Figure:
    r = result()
    x = r["exchanged"]
    cases = [(T("this cable, load as given", "本电缆，负载照原样"), r), (T("this cable, compensated", "本电缆，无功已补偿"), r["at_unity_power_factor"]),
             (T("exchanged line, load as given", "对调后的线路，负载照原样"), x["as_given"]), (T("exchanged line, compensated", "对调后的线路，无功已补偿"), x["at_unity_power_factor"])]
    s = size("small")
    pitch = 44.0
    values = [(v(case["approximation"]["r_p"]), v(case["approximation"]["x_q"]), v(case["ends"]["loss_of_magnitude"])) for _, case in cases]
    fig = Figure(s * 1.4 + pitch * 4 + s * 2.2, T("In this cable the active power moves the voltage; with the ratio reversed, the reactive power does",
                                                    "在这条电缆中移动电压的是有功功率；比值反过来，移动电压的就是无功功率"),
                 T(f"Loss of voltage for the same load over {v(r['inputs']['length']):.0f} m: the cable ({v(r['inputs']['r_per_km']):.2f} + j{v(r['inputs']['x_per_km']):.2f} {OMEGA}/km) "
                   f"and a line with the two values exchanged, a variation and not part of the design. Calculated from assumed data, not measured",
                   f"同一负载经过 {v(r['inputs']['length']):.0f} m 的电压损耗：本电缆（{v(r['inputs']['r_per_km']):.2f} + j{v(r['inputs']['x_per_km']):.2f} {OMEGA}/km）"
                   f"和把这两个值对调的线路（这是一种变化，不属于课程设计）。由假设数据计算，不是测量值"),
                 T(f"Four stacked bars on a scale from 0 to 6 per cent, each made of the part from the active power and the part from the reactive power. "
                   f"The cable with the load as given: {pc(values[0][0])} and {pc(values[0][1])}. The cable with the reactive power compensated: "
                   f"{pc(values[1][0])} alone, hardly less. The exchanged line with the load as given: {pc(values[2][0])} and {pc(values[2][1])}. "
                   f"The exchanged line compensated: {pc(values[3][0])} alone, about a third of before.",
                   f"0 到 6 % 刻度上的四条分段条形，每条由有功功率造成的部分和无功功率造成的部分组成。本电缆、负载照原样：{pc(values[0][0])} 和 {pc(values[0][1])}。"
                   f"本电缆、无功已补偿：只剩 {pc(values[1][0])}，几乎没有减少。对调后的线路、负载照原样：{pc(values[2][0])} 和 {pc(values[2][1])}。"
                   f"对调后的线路、无功已补偿：只剩 {pc(values[3][0])}，约为原来的三分之一。"))
    rows = [(name, [(rp, "s1f"), (xq, "s2f")], T(f"exact {pc(exact)}", f"精确值 {pc(exact)}")) for (name, _), (rp, xq, exact) in zip(cases, values)]
    rows_figure(fig, rows, s * 1.4, pitch, 0.06, [0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06])
    fig.cursor = s * 1.6
    fig.legend([("box", "s1f", T("r p: from the active power", "r p：有功功率造成")), ("box", "s2f", T("x q: from the reactive power", "x q：无功功率造成"))])
    rule = [pc(rp + xq) for rp, xq, _ in values]
    fig.note(T("The bars are the two terms of the approximation; the exact loss of magnitude is written beside each. Compensated: the reactive power of the load is supplied at the load. "
               f"For the exchanged line the rule is less exact: {rule[2]} and {rule[3]} against the exact {pc(values[2][2])} and {pc(values[3][2])}.",
               "条形是近似式的两项；精确的电压损耗写在每条的旁边。无功已补偿：负载的无功功率就地提供。"
               f"对调后的线路，近似式不那么准：{rule[2]} 和 {rule[3]}，精确值为 {pc(values[2][2])} 和 {pc(values[3][2])}。"))
    return fig


# ----------------------------------------------------------------------------- the length of the cable (interactive)

@functools.lru_cache(maxsize=None)
def length_row(length: float) -> dict:
    return next(row for row in result()["against_length"] if v(row["length"]) == length)


def verdict(row: dict) -> tuple[str, str]:
    return ("inside the band", "在允许范围内") if row["checks_of_feeder"]["far_end_within_band"] else ("below the band", "低于允许范围")


def length_readouts(length: float) -> list[tuple[tuple[str, str], tuple[str, str]]]:
    row = length_row(length)
    far, loss = f"{row['ends']['far']['abs']:.3f} pu", f"{v(row['power']['loss']) / 1e3:.2f} kW"
    return [(("Voltage at the far end", "末端电压"), (far, far)), (("Loss in the cable", "电缆损耗"), (loss, loss)),
            (("Against the voltage band", "对照电压允许范围"), verdict(row))]


def amps(length: float) -> str:
    return f"{v(length_row(length)['load']['current']):.1f} A"


def fig_length(length: float | None = None) -> Figure:
    length = nd.CABLE_A_LENGTH if length is None else length
    r, row = result(), length_row(length)
    e = row["ends"]
    edge = 1.0 - nd.VOLTAGE_BAND
    longest = v(r["longest_in_band"])
    st, s = size("text"), size("small")
    diagram_h, plot_h = 104.0, 120.0
    plot_top = diagram_h + s * 1.6
    height = plot_top + plot_h + s * 2.4 + st * 1.5 * 4 + 4.0
    values = length_readouts(length)
    fig = Figure(height, T("A longer cable drops more voltage: the far end leaves the band long before the current reaches the rating",
                           "电缆越长，电压降落越大：远在电流达到载流量之前，末端电压就已离开允许范围"),
                 T("Above: voltage drop and current as phasors, far-end voltage along the axis, one scale for all lengths. Below: voltage of the far end, in per unit, "
                   "against the length, sending end at nominal voltage. Calculated from assumed data, not measured",
                   "上：电压降落和电流的相量，末端电压沿轴线方向，各长度共用同一比例。下：首端为额定电压时，末端电压（标幺值）随长度的变化。由假设数据计算，不是测量值"),
                 T(f"Above, two arrows from one origin for a cable of {length:.0f} m: the voltage drop of {pc(v(e['drop_of_phasors']))}, {abs(e['drop']['deg']):.1f} degrees "
                   f"below the axis of the far-end voltage, and the current of {amps(length)}, further below. Below, a curve of the far-end voltage "
                   f"against the length, falling from 1 per unit, with a dashed line at the lower edge of the band, {edge:.2f} per unit, which the curve "
                   f"crosses at {longest:.0f} m. At {length:.0f} m the far end stands at {values[0][1][0]}, {values[2][1][0]}, and the cable loses {values[1][1][0]}.",
                   f"上图是 {length:.0f} m 电缆对应的两个同一原点的箭头：电压降落 {pc(v(e['drop_of_phasors']))}，比末端电压所在的轴线低 {abs(e['drop']['deg']):.1f} 度；"
                   f"电流 {amps(length)}，方向更低。下图是末端电压随长度变化的曲线，从 1 标幺值开始下降；虚线是允许范围的下限 {edge:.2f} 标幺值，"
                   f"曲线在 {longest:.0f} m 处穿过它。在 {length:.0f} m 处末端电压为 {values[0][1][1]}，{values[2][1][1]}，电缆损耗为 {values[1][1][1]}。"), fixed=True)
    pd = PhasorDiagram(fig, 20, 4, 400, diagram_h, scales={"voltage": VOLTAGE_SCALE, "current": CURRENT_SCALE}, origin=ORIGIN)
    pd.phasor(z(e, "drop"), DELTA_V, "voltage", cls="s4")
    pd.phasor(complex(row["load"]["current_pu"]["re"], row["load"]["current_pu"]["im"]), sym("I"), "current", cls="s2")
    pd.axis()
    pd.draw()
    plot = Plot(fig, 44, plot_top, 380, plot_h, (0.0, 1250.0), (0.86, 1.01))
    plot.grid([0.9, 0.95, 1.0], ["0.90", "0.95", unit("1.00", "pu")], zero=False)
    plot.xticks([0, 200, 400, 600, 800, 1000, 1200], ["0", "200", "400", "600", "800", "1000", unit("1200", "m")])
    fig.line(plot.x, plot.py(edge), plot.x + plot.w, plot.py(edge), "sec dash")
    plot.curve([(0.0, 1.0)] + [(v(item["length"]), item["ends"]["far"]["abs"]) for item in r["against_length"]], "s1 thick")
    for item in r["against_length"]:
        fig.disc(plot.px(v(item["length"])), plot.py(item["ends"]["far"]["abs"]), units(2.2), "s1f")
    plot.marker(length, e["far"]["abs"], "s1f")
    plot.xaxis()
    lines = [T(f"{length:.0f} m: far end at {values[0][1][0]}", f"{length:.0f} m：末端电压 {values[0][1][1]}"),
             T(*values[2][1]),
             T(f"loss in the cable: {values[1][1][0]}", f"电缆损耗：{values[1][1][1]}"),
             T(f"current: {amps(length)} of {nd.CABLE_AMPACITY:.0f} A", f"电流：{amps(length)}，载流量 {nd.CABLE_AMPACITY:.0f} A")]
    y = plot_top + plot_h + s * 2.4
    for line in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, line, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", "s4", T("voltage drop", "电压降落")), ("line", "s2", T("current", "电流")), ("line", "s1", T("far-end voltage", "末端电压")),
                ("dash", "sec", T(f"lower edge of the assumed band, {edge:.2f} pu", f"假设的允许范围下限 {edge:.2f} pu"))])
    return fig


def length_step(length: float) -> dict:
    row = length_row(length)
    values = length_readouts(length)
    name = f"{length:.0f} m"
    drop = pc(v(row["ends"]["drop_of_phasors"]))
    return {
        "number": length,
        "value": both(lambda: name),
        "alt": both(lambda: T(f"Cable of {name}, sending end at nominal voltage: voltage drop {drop}, far end at {values[0][1][0]}, {values[2][1][0]}; "
                              f"loss {values[1][1][0]}, current {amps(length)} of a rating of {nd.CABLE_AMPACITY:.0f} A.",
                              f"{name} 的电缆，首端为额定电压：电压降落 {drop}，末端电压 {values[0][1][1]}，{values[2][1][1]}；"
                              f"损耗 {values[1][1][1]}，电流 {amps(length)}，载流量为 {nd.CABLE_AMPACITY:.0f} A。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: T(*value))} for label, value in values],
    }


FIGURES = {
    "ps02-cable": fig_cable,
    "ps02-drop": fig_drop,
    "ps02-approximation": fig_approximation,
    "ps02-ratio": fig_ratio,
    "ps02-length": fig_length,
}

INTERACTIVE = {
    "ps02-length": {
        "parameter": {"id": "cable-length", "kind": "range", "label": lambda: T("Length of the cable", "电缆长度")},
        "steps": lab.LENGTHS, "default": nd.CABLE_A_LENGTH,
        "frame": fig_length, "describe": length_step,
    },
}
