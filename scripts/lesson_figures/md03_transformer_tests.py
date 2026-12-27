"""Figures of the lesson transformer-tests-losses-and-regulation (md03-*), drawn from labs/machines-and-drives/md_transformer_tests.py.

Three circuits through the schematic kit (the equivalent circuit referred to one winding, and the same circuit in the
open-circuit test and in the short-circuit test), the efficiency and the two losses against the load (md03-load,
which can be stepped through on the website), the voltage drop at full load as a phasor diagram, and the regulation
against the power factor. Original drawings; nothing here is traced or redrawn from a book, paper, datasheet or
website. Every number is computed by the lab.
"""
from __future__ import annotations

import functools

import md_transformer_tests as lab
from figure_tools import DEGREE, MINUS, OMEGA, Figure, PhasorDiagram, Plot, Schematic, T, both, narrow, num, size, sym, unit, units, v

OUT = "assets/machines-and-drives/machine-fundamentals"
PREFIX = "md03-"
PHI = "\u03c6"
ROOT3 = "\u221a3"


@functools.lru_cache(maxsize=None)
def R() -> dict:
    return lab.analyse()


def line(factor: float = 1.5) -> float:
    return size("text") * factor


def pct(share: float, digits: int = 1) -> str:
    return num(100.0 * share, digits, "%")


def kv(volts: float) -> str:
    return num(volts / 1e3, 0, "kV")


def lines_below(fig: Figure, rows: list[str], gap: float = 1.7) -> None:
    """Lines of text under a schematic, each short enough for the narrow edition."""
    y = fig.bottom + line(gap)
    for row in rows:
        fig.text(6, y, row, "", raw=True)
        y += line(1.5)


# ---- figure 1: the key picture
def fig_circuit() -> Figure:
    t, c = R()["transformer"], R()["circuit"]
    pu, low = c["per_unit"], c["low_voltage_side"]
    hv, lv, rating = kv(v(t["high_voltage"])), num(v(t["low_voltage"]), 0, "V"), num(v(t["rating"]) / 1e3, 0, "kVA")
    phase = num(v(t["phase_voltage_low_voltage"]), 0, "V")
    fig = Figure(196.0, T("Four elements beside an ideal transformer describe a power transformer",
                          "理想变压器加上四个元件，就描述了一台电力变压器"),
                 T(f"T1 of the course network, {rating}, {hv} / {lv}: one phase, referred to the {lv} winding; values in per cent of the rating, all assumed",
                   f"课程电网的 T1，{rating}，{hv} / {lv}：一相，折算到 {lv} 绕组；数值为额定值的百分数，全部为假设值"),
                 T(f"A circuit. At the left the two terminals of the {hv} winding lead to an ideal transformer. From its secondary a resistor "
                   f"of {pct(v(pu['resistance']))} and an inductor of {pct(v(pu['reactance']), 2)} lie in series in the upper line. Behind them a "
                   f"resistor, the core-loss resistance, and an inductor, the magnetising reactance, lie side by side across the line, and then "
                   f"come the two terminals of the {lv} winding.",
                   f"一个电路。左侧 {hv} 绕组的两个端子接到理想变压器。从理想变压器的二次侧起，上面一条线里串联着 {pct(v(pu['resistance']))} 的电阻和 "
                   f"{pct(v(pu['reactance']), 2)} 的电感。其后，代表铁耗的电阻和代表励磁电抗的电感并排跨接在两线之间，最后是 {lv} 绕组的两个端子。"))
    sch = Schematic(fig, y=30.0)
    ideal = sch.part("transformer_ideal", (5.25, 5), label=f"{hv} : {lv}")
    r = sch.part("resistor", (11, 2), "left", label=sym("R"), value=pct(v(pu["resistance"])))
    x = sch.part("inductor", (17, 2), "left", label=sym("X"), value=pct(v(pu["reactance"]), 2))
    rc = sch.part("resistor", (22, 5), label=sym("R", "c"), side="left")
    xm = sch.part("inductor", (26, 5), label=sym("X", "m"), side="right")
    sch.terminal((1, 2), hv, side="left")
    sch.terminal((1, 8))
    sch.terminal((30, 2), lv, side="right")
    sch.terminal((30, 8))
    sch.wire((1, 2), (4, 2), ideal.pin("p1"))
    sch.wire((1, 8), (4, 8), ideal.pin("p2"))
    sch.wire(ideal.pin("s1"), (6.5, 2), r.pin("a"))
    sch.wire(r.pin("b"), x.pin("a"))
    sch.wire(x.pin("b"), (30, 2))
    sch.wire(ideal.pin("s2"), (6.5, 8), (30, 8))
    sch.wire((22, 2), rc.pin("a"))
    sch.wire(rc.pin("b"), (22, 8))
    sch.wire((26, 2), xm.pin("a"))
    sch.wire(xm.pin("b"), (26, 8))
    sch.draw()
    lines_below(fig, [
        T("In series: ", "串联：") + sym("R") + f" = {num(1e3 * v(low['resistance']), 1)} m{OMEGA}, " + sym("X") + f" = {num(1e3 * v(low['reactance']), 1)} m{OMEGA}",
        T("Across: ", "并联：") + sym("R", "c") + f" = {num(v(low['core_loss_resistance']), 0)} {OMEGA}, " + sym("X", "m") + f" = {num(v(low['magnetising_reactance']), 0)} {OMEGA}",
    ])
    fig.note(T(f"In ohms on the {lv} side, per phase. In per cent the circuit is the same on both windings.",
               f"欧姆值是 {lv} 侧每相的数值。用百分数表示时，电路在两个绕组上相同。"))
    fig.note(T(f"One phase of the star equivalent. Voltages are quoted line to line and powers for three phases: a phase sees {lv} / {ROOT3} = {phase}.",
               f"电路是星形等效的一相。电压按线电压给出，功率按三相给出：每相的电压是 {lv} / {ROOT3} = {phase}。"))
    return fig


# ---- figures 2 and 3: the two tests
def fig_open() -> Figure:
    t, test, found = R()["transformer"], R()["open_circuit_test"]["readings"], R()["recovered"]["from_the_open_circuit_test"]
    lv, hv = num(v(t["low_voltage"]), 0, "V"), kv(v(t["high_voltage"]))
    volts, amps, watts = num(v(test["voltage"]), 0, "V"), num(v(test["current"]), 2, "A"), num(v(test["power"]), 0, "W")
    rc, xm = num(v(found["core_loss_resistance"]), 0, OMEGA), num(v(found["magnetising_reactance"]), 0, OMEGA)
    fig = Figure(196.0, T("Open circuit at rated voltage: only the branch of the core carries current",
                          "额定电压下空载：只有代表铁心的支路里有电流"),
                 T(f"Open-circuit test of T1: the {lv} winding at rated voltage, the {hv} winding open; the circuit referred to the {lv} winding",
                   f"T1 的空载试验：{lv} 绕组加额定电压，{hv} 绕组开路；电路折算到 {lv} 绕组"),
                 T(f"A circuit. An AC source at the right feeds the {lv} terminals. The core-loss resistance and the magnetising reactance lie "
                   f"across the source and carry the current, which an arrow marks. The series resistance and reactance lead to two open "
                   f"terminals at the left and are drawn dashed: they carry no current. The meters read {volts}, {amps} and {watts}, which "
                   f"give a core-loss resistance of {rc} and a magnetising reactance of {xm}.",
                   f"一个电路。右侧的交流电源接在 {lv} 端子上。铁耗电阻和励磁电抗跨接在电源两端，电流流过它们，用箭头标出。"
                   f"串联的电阻和电抗通向左侧两个开路的端子，画成虚线：其中没有电流。仪表读数为 {volts}、{amps} 和 {watts}，"
                   f"由此得到铁耗电阻 {rc}、励磁电抗 {xm}。"))
    sch = Schematic(fig, y=30.0)
    r = sch.part("resistor", (7, 2), "left", label=sym("R"), cls="sec dash")
    x = sch.part("inductor", (13, 2), "left", label=sym("X"), cls="sec dash")
    rc_part = sch.part("resistor", (18, 5), label=sym("R", "c"), side="left")
    xm_part = sch.part("inductor", (22, 5), label=sym("X", "m"), side="right")
    source = sch.part("source_ac", (28, 5))
    sch.terminal((2, 2), T("open", "开路"), side="left")
    sch.terminal((2, 8))
    sch.wire((2, 2), r.pin("a"), cls="sec dash")
    sch.wire(r.pin("b"), x.pin("a"), cls="sec dash")
    sch.wire(x.pin("b"), (18, 2), cls="sec dash")
    sch.wire((18, 2), (28, 2), source.pin("p"))
    sch.wire((2, 8), (18, 8), cls="sec dash")
    sch.wire((18, 8), (28, 8), source.pin("n"))
    sch.wire((18, 2), rc_part.pin("a"))
    sch.wire(rc_part.pin("b"), (18, 8))
    sch.wire((22, 2), xm_part.pin("a"))
    sch.wire(xm_part.pin("b"), (22, 8))
    sch.arrow((27, 1), (24, 1), label=sym("I", "0"), side="above")
    sch.measure(source.pin("n"), source.pin("p"), sym("V", "r"), side="right", offset=(2.0, 0.0))
    sch.draw()
    lines_below(fig, [
        T("Meters: ", "仪表读数：") + sym("V", "r") + f" = {volts}, " + sym("I", "0") + f" = {amps}, " + sym("P", "0") + f" = {watts}",
        T("They give: ", "由此得到：") + sym("R", "c") + f" = {rc}, " + sym("X", "m") + f" = {xm}",
    ])
    return fig


def fig_short() -> Figure:
    t, test, found = R()["transformer"], R()["short_circuit_test"]["readings"], R()["recovered"]["from_the_short_circuit_test"]
    lv, hv = num(v(t["low_voltage"]), 0, "V"), kv(v(t["high_voltage"]))
    volts, amps, watts = num(v(test["voltage"]), 0, "V"), num(v(test["current"]), 2, "A"), num(v(test["power"]), 0, "W")
    r_ohm, x_ohm = num(v(found["resistance"]), 1, OMEGA), num(v(found["reactance"]), 1, OMEGA)
    ratio, r_low = num(v(t["ratio"]), 1), num(1e3 * v(found["resistance_low_voltage_side"]), 1, "m" + OMEGA)
    fig = Figure(196.0, T("Short circuit at rated current: only the series branch is left",
                          "额定电流下短路：只剩下串联支路"),
                 T(f"Short-circuit test of T1: the {lv} winding shorted, the {hv} winding fed until the rated current flows; the circuit referred to the {hv} winding",
                   f"T1 的短路试验：{lv} 绕组短接，给 {hv} 绕组加电压直到流过额定电流；电路折算到 {hv} 绕组"),
                 T(f"A circuit. An AC source at the left feeds the {hv} terminals through the series resistance and reactance, which carry the "
                   f"current that an arrow marks. A wire at the right shorts the {lv} terminals. The core-loss resistance and the magnetising "
                   f"reactance lie across that short circuit and are drawn dashed: they carry no current. The meters read {volts}, {amps} and "
                   f"{watts}, which give a resistance of {r_ohm} and a reactance of {x_ohm} on the {hv} winding; divided by the square of the ratio, "
                   f"{ratio}, the resistance is {r_low} on the {lv} winding.",
                   f"一个电路。左侧的交流电源经串联的电阻和电抗接到 {hv} 端子，电流流过它们，用箭头标出。右侧一根导线把 {lv} 端子短接。"
                   f"铁耗电阻和励磁电抗被这根导线短接，画成虚线：其中没有电流。仪表读数为 {volts}、{amps} 和 {watts}，"
                   f"由此得到 {hv} 绕组上的电阻 {r_ohm}、电抗 {x_ohm}；除以变比 {ratio} 的平方，{lv} 绕组上的电阻是 {r_low}。"))
    sch = Schematic(fig, y=30.0)
    source = sch.part("source_ac", (2, 5))
    r = sch.part("resistor", (8, 2), "left", label=sym("R"))
    x = sch.part("inductor", (14, 2), "left", label=sym("X"))
    rc_part = sch.part("resistor", (19, 5), label=sym("R", "c"), side="left", cls="sec dash")
    xm_part = sch.part("inductor", (23, 5), label=sym("X", "m"), side="right", cls="sec dash")
    sch.wire(source.pin("p"), (2, 2), r.pin("a"))
    sch.wire(r.pin("b"), x.pin("a"))
    sch.wire(x.pin("b"), (28, 2), (28, 8), (2, 8), source.pin("n"))
    sch.wire((19, 2), rc_part.pin("a"), cls="sec dash")
    sch.wire(rc_part.pin("b"), (19, 8), cls="sec dash")
    sch.wire((23, 2), xm_part.pin("a"), cls="sec dash")
    sch.wire(xm_part.pin("b"), (23, 8), cls="sec dash")
    sch.arrow((3, 1), (6, 1), label=sym("I", "r"), side="above")
    sch.measure(source.pin("n"), source.pin("p"), sym("V", "k"), side="left", offset=(-2.0, 0.0))
    sch.label((28, 5), T("short", "短接"), side="right")
    sch.draw()
    lines_below(fig, [
        T("Meters: ", "仪表读数：") + sym("V", "k") + f" = {volts}, " + sym("I", "r") + f" = {amps}, " + sym("P", "k") + f" = {watts}",
        T("They give: ", "由此得到：") + sym("R") + f" = {r_ohm}, " + sym("X") + f" = {x_ohm}",
        T(f"{lv} side: ", f"{lv} 侧：") + sym("R") + f" = {r_ohm} / {ratio}² = {r_low}",
    ])
    return fig


# ---- figure 4 (interactive): efficiency and the two losses against the load
def load_row(load: float) -> dict:
    return next(row for row in R()["against_load"] if abs(v(row["load"]) - load) < 1e-9)


def load_text(load: float) -> str:
    return f"{100.0 * load:g} %"


def watts_text(value: float) -> str:
    """A power in W: whole where it is whole, otherwise with one decimal, so that 62.5 W is not printed as 62 W."""
    value = round(value, 6) + 0.0
    return num(value, 0 if value == round(value) else 1, "W")


FLOOR, CEILING = 100.0 * lab.AXIS_FLOOR, 100.0     # per cent: the range of the efficiency axis, the same in every frame


def fig_load(load: float = lab.DEFAULT_LOAD) -> Figure:
    row, best, pf = load_row(load), R()["best_efficiency"], v(R()["inputs"]["power_factor"])
    span = lab.LOADS[-1]
    eta, x_best = 100.0 * v(row["efficiency"]), v(best["load"])
    head = 4 * line() if narrow() else 2 * line()
    top = 8.0 + head + size("small") * 1.2
    gap = size("small") * 2.9
    tall = 120.0 if narrow() else 92.0
    fig = Figure(top + tall + gap + tall + size("small") * 2.0,
                 T("The efficiency is best where the load loss has grown to equal the no-load loss",
                   "负载损耗增大到与空载损耗相等时，效率最高"),
                 T(f"T1 at power factor {num(pf, 1)}. Above: efficiency in per cent against the load in per cent of the rating. Below: the two losses in W",
                   f"功率因数 {num(pf, 1)} 时的 T1。上：效率（%）随负载（额定值的百分数）的变化。下：两种损耗（W）"),
                 T(f"Drawn at a load of {load_text(load)}. Lines of text give the efficiency, {pct(v(row['efficiency']))}, the no-load loss, "
                   f"{watts_text(v(row['no_load_loss']))}, the load loss, {watts_text(v(row['load_loss']))}, and their sum, {watts_text(v(row['loss']))}. "
                   f"Above, the efficiency against the load: it rises steeply from zero at no load, peaks at {pct(v(best['efficiency']))} at "
                   f"{pct(x_best, 0)} of the rating and falls slowly beyond; the axis runs from {FLOOR:.0f} to {CEILING:.0f} per cent, so the curve "
                   f"enters it from below. Below, the no-load loss is a level line and the load loss a parabola that crosses it at the load of "
                   f"best efficiency, which a dashed line marks in both plots. A dot on each curve marks the load.",
                   f"图中负载为 {load_text(load)}。几行文字给出效率 {pct(v(row['efficiency']))}、空载损耗 {watts_text(v(row['no_load_loss']))}、"
                   f"负载损耗 {watts_text(v(row['load_loss']))} 以及两者之和 {watts_text(v(row['loss']))}。上面是效率随负载的变化：空载时为零，随后迅速上升，"
                   f"在额定值的 {pct(x_best, 0)} 处达到最高值 {pct(v(best['efficiency']))}，之后缓慢下降；纵轴从 {FLOOR:.0f} % 到 {CEILING:.0f} %，"
                   f"所以曲线从下方进入。下面，空载损耗是一条水平线，负载损耗是一条抛物线，两者在效率最高的负载处相交，两幅图中都用虚线标出。"
                   f"每条曲线上的圆点标出当前负载。"),
                 fixed=True)
    rows = [T("Load: ", "负载：") + load_text(load), T("Efficiency: ", "效率：") + pct(v(row["efficiency"])),
            T("Load loss: ", "负载损耗：") + watts_text(v(row["load_loss"])), T("Loss in all: ", "总损耗：") + watts_text(v(row["loss"]))]
    for k, text in enumerate(rows):
        if narrow():
            fig.text(8, 8.0 + (k + 0.8) * line(), text)
        else:
            fig.text(46 if k % 2 == 0 else 236, 8.0 + (k // 2 + 0.8) * line(), text)
    ticks = [0.0, 0.25, 0.5, 0.75, 1.0, 1.25]
    upper = Plot(fig, 46, top, 372, tall, (0.0, span), (FLOOR, CEILING))
    upper.grid([97.0, 98.0, 99.0, 100.0], ["97", "98", "99", unit("100", "%")], zero=False)
    lower = Plot(fig, 46, top + tall + gap, 372, tall, (0.0, span), (0.0, 1700.0))
    lower.grid([0.0, 500.0, 1000.0, 1500.0], ["0", "500", "1000", unit("1500", "W")])
    for plot in (upper, lower):
        for x in ticks:
            fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
        fig.line(plot.px(x_best), plot.y, plot.px(x_best), plot.y + plot.h, "sec dash")
    lower.xticks(ticks, ["0", "25", "50", "75", "100", "125 %"])
    curve = []
    for k in range(1, 251):
        x = span * k / 250.0
        e = 100.0 * lab.efficiency(x, pf)["efficiency"]
        if e >= FLOOR:
            curve.append((x, e))
    upper.curve(curve, "s1 thick")
    if eta >= FLOOR:
        upper.marker(load, eta, "s1f")
    else:   # off the axis: no dot on a tick it does not belong to, but a mark at the lower edge and what it stands for
        a = units(4)
        x0, y0 = upper.px(load) + a + units(1), upper.y + upper.h - units(2)
        fig.polygon([(x0 - a, y0 - 2 * a), (x0 + a, y0 - 2 * a), (x0, y0)], "s1f")
        x_text = upper.px(x_best) + units(5) if narrow() else upper.px(0.11)   # clear of the curve and of the dashed line
        fig.text(x_text, y0 - units(2), pct(v(row["efficiency"])) + T(": below this axis", "：在此轴以下"), "s secf")
    upper.label(x_best, CEILING, T("best: ", "最高：") + pct(x_best, 0), "start", units(5), size("small") * 1.1, "s secf")
    lower.curve([(0.0, v(row["no_load_loss"])), (span, v(row["no_load_loss"]))], "s2 thick")
    lower.curve([(span * k / 100.0, v(R()["operation"]["load_loss"]) / lab.DEFAULT_LOAD ** 2 * (span * k / 100.0) ** 2) for k in range(101)], "s3 thick")
    lower.marker(load, v(row["no_load_loss"]), "s2f")
    lower.marker(load, v(row["load_loss"]), "s3f")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("efficiency", "效率")), ("line", "s2", T("no-load loss, ", "空载损耗 ") + watts_text(v(row["no_load_loss"]))), ("line", "s3", T("load loss", "负载损耗"))])
    enters = pct(v(R()["efficiency_axis"]["load_at_the_floor"]), 0)
    fig.note(T(f"Below about {enters} of the rating the efficiency lies under this axis; with no load at all it is 0 %.",
               f"负载低于额定值的约 {enters} 时，效率落在纵轴范围以下；完全空载时为 0 %。"))
    return fig


def load_step(load: float) -> dict:
    row = load_row(load)
    return {
        "number": 100.0 * load,
        "value": both(lambda: load_text(load)),
        "alt": both(lambda: T(
            f"At {load_text(load)} of the rating the efficiency is {pct(v(row['efficiency']))}: the no-load loss is {watts_text(v(row['no_load_loss']))} "
            f"and the load loss {watts_text(v(row['load_loss']))}, {watts_text(v(row['loss']))} in all."
            + (" Nothing is delivered, so the efficiency is zero and lies under the axis of the plot." if load == 0.0 else ""),
            f"负载为额定值的 {load_text(load)} 时，效率为 {pct(v(row['efficiency']))}：空载损耗 {watts_text(v(row['no_load_loss']))}，"
            f"负载损耗 {watts_text(v(row['load_loss']))}，合计 {watts_text(v(row['loss']))}。"
            + ("没有输出功率，所以效率为零，落在图中纵轴范围以下。" if load == 0.0 else ""))),
        "readouts": [
            {"label": both(lambda: T("Efficiency", "效率")), "value": both(lambda: pct(v(row["efficiency"])))},
            {"label": both(lambda: T("Load loss", "负载损耗")), "value": both(lambda: watts_text(v(row["load_loss"])))},
            {"label": both(lambda: T("Loss in all", "总损耗")), "value": both(lambda: watts_text(v(row["loss"])))},
        ],
    }


# ---- figure 5: the voltage drop as phasors
def fig_phasors() -> Figure:
    reg, pu, i = R()["regulation"], R()["circuit"]["per_unit"], R()["inputs"]
    pf, angle = v(i["power_factor"]), v(i["angle"])
    drop_r = 100.0 * v(reg["drop_in_the_resistance"]) * complex(pf, -(1.0 - pf ** 2) ** 0.5)
    drop_x = 100.0j * v(reg["drop_in_the_reactance"]) * complex(pf, -(1.0 - pf ** 2) ** 0.5)
    in_phase, quadrature = 100.0 * v(reg["drop_in_phase"]), 100.0 * v(reg["drop_in_quadrature"])
    height = 230.0 if narrow() else 190.0
    fig = Figure(height + 8.0, T("Regulation is nearly the part of the voltage drop that lies along the secondary voltage",
                                 "电压调整率近似等于电压降中与二次电压同方向的那一部分"),
                 T(f"The voltage drop of T1 at full load and power factor {num(pf, 1)} lagging, in per cent of the rated voltage; the reference axis is the direction of the secondary voltage",
                   f"T1 在满载、功率因数 {num(pf, 1)}（滞后）时的电压降，单位为额定电压的百分数；参考轴是二次电压的方向"),
                 T(f"A phasor diagram of the voltage drop alone. From the origin an arrow of {pct(v(reg['drop_in_the_resistance']))}, the drop in the "
                   f"resistance, points {abs(angle):.0f} degrees below the reference axis, along the current. On its tip stands an arrow of "
                   f"{pct(v(reg['drop_in_the_reactance']), 2)}, the drop in the reactance, at right angles to it. An arrow from the origin to the end of "
                   f"that chain is the whole drop, {pct(v(pu['impedance']), 0)}. A second chain reaches the same point: {pct(v(reg['drop_in_phase']), 2)} "
                   f"along the axis, then {pct(v(reg['drop_in_quadrature']), 2)} at right angles to it. The part along the axis is the approximate "
                   f"regulation; the exact regulation is {pct(v(reg['exact']), 2)}.",
                   f"只画电压降的相量图。从原点出发，一个 {pct(v(reg['drop_in_the_resistance']))} 的箭头表示电阻上的压降，它沿电流方向，指向参考轴下方 "
                   f"{abs(angle):.0f}°。它的末端接着一个 {pct(v(reg['drop_in_the_reactance']), 2)} 的箭头，表示电抗上的压降，与前者垂直。"
                   f"从原点指向这条折线终点的箭头是全部压降 {pct(v(pu['impedance']), 0)}。第二条折线到达同一点：先沿参考轴 "
                   f"{pct(v(reg['drop_in_phase']), 2)}，再垂直于参考轴 {pct(v(reg['drop_in_quadrature']), 2)}。沿参考轴的部分是电压调整率的近似值；精确值是 {pct(v(reg['exact']), 2)}。"))
    pd = PhasorDiagram(fig, 20, 8, 400, height)
    along = pd.phasor(in_phase, pct(v(reg["drop_in_phase"]), 2), "voltage", cls="s2")
    pd.phasor(1j * quadrature, pct(v(reg["drop_in_quadrature"]), 2), "voltage", cls="sec", on=along)
    ri = pd.phasor(drop_r, sym("R") + sym("I"), "voltage", cls="s1")
    pd.phasor(drop_x, "j" + sym("X") + sym("I"), "voltage", cls="s4", on=ri)
    pd.phasor(drop_r + drop_x, sym("Z") + sym("I"), "voltage", cls="s3")
    pd.axis(sym("V", "2"))
    pd.angle(along, ri, PHI)
    pd.draw()
    fig.cursor = size("small") * 0.9
    fig.note(T(f"Along the axis: {pct(v(reg['drop_in_phase']), 2)}, the approximate regulation.", f"沿参考轴的部分：{pct(v(reg['drop_in_phase']), 2)}，是电压调整率的近似值。"))
    fig.note(T(f"The exact regulation is {pct(v(reg['exact']), 2)}.", f"精确的电压调整率是 {pct(v(reg['exact']), 2)}。"))
    fig.note(T(f"The secondary voltage, 100 %, ends at the origin of this drawing and the primary voltage at the tip of {'ZI'}: only the drop is drawn, to scale.",
               f"二次电压（100 %）的终点是本图的原点，一次电压的终点是 {'ZI'} 的箭头尖：图中只按比例画出电压降。"))
    return fig


# ---- figure 6: regulation against the power factor
def fig_power_factor() -> Figure:
    reg, rows = R()["regulation"]["at_full_load"], R()["against_power_factor"]
    pf = v(R()["inputs"]["power_factor"])
    angle = abs(v(R()["inputs"]["angle"]))
    zero = v(reg["zero_at_angle"])
    apart = v(reg["largest_error_of_the_approximation"])
    fig = Figure(214.0, T("A lagging load lowers the secondary voltage; a leading load can raise it",
                          "电流滞后（感性）的负载使二次电压降低；电流超前（容性）的负载可以使它升高"),
                 T(f"Regulation of T1 at full load in per cent, against the angle by which the load current lags the voltage; left of 0{DEGREE} the current leads",
                   f"T1 满载时的电压调整率（%）随负载功率因数角（电流滞后于电压的角度）的变化；0{DEGREE} 左侧电流超前"),
                 T(f"A curve of the exact full-load regulation against the angle of the load from 90 degrees leading to 90 degrees lagging; the "
                   f"approximation differs from it by {pct(apart, 2)} of the rated voltage at most and is not drawn. With the current lagging, the regulation is positive: {pct(v(reg['lagging']), 2)} "
                   f"at power factor {num(pf, 1)}, and {pct(v(reg['largest']), 0)} at most. At unity power factor it is {pct(v(reg['unity']), 2)}. It "
                   f"crosses zero at power factor {num(v(reg['zero_at_power_factor']), 2)} leading and is {pct(v(reg['leading']), 2)} at power factor "
                   f"{num(pf, 1)} leading.",
                   f"满载电压调整率（精确值）随负载功率因数角变化的曲线，从超前 90° 到滞后 90°；近似公式与它最多相差额定电压的 {pct(apart, 2)}，图中没有画出。电流滞后时调整率为正："
                   f"功率因数 {num(pf, 1)} 时为 {pct(v(reg['lagging']), 2)}，最大为 {pct(v(reg['largest']), 0)}。功率因数为 1 时为 {pct(v(reg['unity']), 2)}。"
                   f"在功率因数 {num(v(reg['zero_at_power_factor']), 2)}（超前）处过零，功率因数 {num(pf, 1)}（超前）时为 {pct(v(reg['leading']), 2)}。"))
    plot = Plot(fig, 46, 12, 372, 150, (-90.0, 90.0), (-5.0, 5.0))
    plot.band(-90.0, 0.0, "t2")
    plot.grid([-4.0, -2.0, 0.0, 2.0, 4.0], [f"{MINUS}4", f"{MINUS}2", "0", "2", unit("4", "%")])
    ticks = [-90.0, -45.0, 0.0, 45.0, 90.0]
    for x in ticks:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, [f"{MINUS}90{DEGREE}", f"{MINUS}45{DEGREE}", f"0{DEGREE}", f"45{DEGREE}", f"90{DEGREE}"])
    plot.curve([(v(r["angle"]), 100.0 * v(r["exact"])) for r in rows], "s1 thick")
    plot.marker(angle, 100.0 * v(reg["lagging"]), "s1f")
    plot.marker(-angle, 100.0 * v(reg["leading"]), "s1f")
    plot.marker(0.0, 100.0 * v(reg["unity"]), "s1f")
    plot.label(angle, 100.0 * v(reg["lagging"]), pct(v(reg["lagging"]), 2), "start", units(8), size("small") * 1.2)
    plot.label(-angle, 100.0 * v(reg["leading"]), pct(v(reg["leading"]), 2), "start", units(8), size("small") * 1.2)
    plot.label(-90.0, 4.2, T("current leads", "电流超前（容性）"), "start", units(6), 0.0, "s secf")
    plot.label(90.0, -4.2, T("current lags", "电流滞后（感性）"), "end", -units(6), 0.0, "s secf")
    fig.cursor = size("small") * 0.9
    fig.note(T(f"The curve is the exact regulation. The approximation is not drawn: at this scale it lies on the curve.",
               f"曲线是精确值。近似公式没有画出：在这个比例下它与曲线重合。"))
    fig.note(T(f"Largest difference: {pct(apart, 2)} of the rated voltage.", f"两者最多相差额定电压的 {pct(apart, 2)}。"))
    fig.note(T(f"The dots: power factor {num(pf, 1)} leading, power factor 1 ({pct(v(reg['unity']), 2)}) and power factor {num(pf, 1)} lagging. Zero at {abs(zero):.1f}{DEGREE} leading.",
               f"圆点：功率因数 {num(pf, 1)}（超前）、功率因数 1（{pct(v(reg['unity']), 2)}）和功率因数 {num(pf, 1)}（滞后）。超前 {abs(zero):.1f}{DEGREE} 时为零。"))
    return fig


FIGURES = {
    "md03-circuit": fig_circuit,
    "md03-open": fig_open,
    "md03-short": fig_short,
    "md03-load": fig_load,
    "md03-phasors": fig_phasors,
    "md03-power-factor": fig_power_factor,
}

INTERACTIVE = {
    "md03-load": {
        "parameter": {"id": "load", "kind": "range", "label": lambda: T("Load", "负载")},
        "steps": tuple(lab.LOADS), "default": lab.DEFAULT_LOAD, "frame": fig_load, "describe": load_step,
    },
}
