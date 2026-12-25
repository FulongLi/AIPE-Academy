"""Figures of the lesson steady-state-equivalent-circuit-and-efficiency, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import converter_equivalent_circuit as eq_lab  # noqa: E402
from figure_tools import Schematic, sym, Figure, Plot, size, units, T, both, v, num, unit, OMEGA

OUT = "assets/power-electronics/dc-dc-steady-state"
PREFIX = "e1-"


@functools.lru_cache(maxsize=None)
def eq() -> dict:
    return eq_lab.analyse()


def eq_row(duty: float) -> dict:
    return next(r for r in eq()["against_duty"] if abs(v(r["lower_switch_duty"]) - duty) < 1e-9)


def fig_eq_circuit() -> Figure:
    e = eq()
    r = v(e["elements"]["series_resistance"])
    fig = Figure(170, T("In steady state the cell is an ideal transformer for DC with one resistor in series",
                        "稳态下，开关单元等效为一只理想直流变压器串联一只电阻"),
                 T(f"The resistor holds the inductor's resistance and the on-resistance of the switches: {r:.2f} {OMEGA} here",
                   f"这只电阻包含电感的电阻和开关的导通电阻：这里是 {r:.2f} {OMEGA}"),
                 T("A DC circuit of four elements in a row. At the left a voltage source, the port of higher voltage. Next, an ideal "
                   "transformer for DC, two coupled windings whose ratio is the duty cycle of the upper switch. Then one resistor in "
                   "series, on the side of the lower voltage. At the right a load resistor, the port of lower voltage.",
                   "由四个元件依次连接的直流电路。最左边是电压源，即高压端口。接着是一只理想直流变压器：两个耦合的绕组，"
                   "变比等于上管的占空比。然后在低压一侧串联一只电阻。最右边是负载电阻，即低压端口。"))
    sch = Schematic(fig, y=22.0)
    source = sch.part("source_dc", (3, 5), label=sym("V", "high"), side="left")
    ideal = sch.part("transformer_ideal", (10.25, 5), label="1 : D")
    series = sch.part("resistor", (17, 2), "left", label=sym("r"), accent=True)
    load = sch.part("resistor", (25, 5), label=sym("V", "low"))
    sch.wire(source.pin("p"), (3, 2), (9, 2), ideal.pin("p1"))
    sch.wire(source.pin("n"), (3, 8), (9, 8), ideal.pin("p2"))
    sch.wire(ideal.pin("s1"), (11.5, 2), series.pin("a"))
    sch.wire(series.pin("b"), (25, 2), load.pin("a"))
    sch.wire(ideal.pin("s2"), (11.5, 8), (25, 8), load.pin("b"))
    sch.draw()
    return fig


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
    fig.legend([("dash", "sec", T("without loss", "无损耗")), ("line", "s1", T(f"with {r:.2f} {OMEGA} in series", f"串联 {r:.2f} {OMEGA} 时")),
                ("dot", "s2f", T("the worked example", "算例的工作点"))])
    return fig


def fig_eq_ceiling(duty: float = 0.5) -> Figure:
    e = eq()
    row, top = eq_row(duty), e["boost"]["ceiling"]
    s = size("small")
    fig = Figure(s * 3.4 + 176.0 + s * 3.6,
                 T("With resistance the boost ratio has a ceiling, and beyond it more duty cycle gives less voltage",
                   "有电阻时升压变比有上限；超过它，占空比越大电压反而越低"),
                 T(f"Conversion ratio in the boost direction against the duty cycle of the lower switch; load {v(e['boost']['load']):.1f} {OMEGA}, "
                   f"{v(e['elements']['series_resistance']):.2f} {OMEGA} in series",
                   f"升压方向的变比随下管占空比的变化；负载 {v(e['boost']['load']):.1f} {OMEGA}，串联电阻 {v(e['elements']['series_resistance']):.2f} {OMEGA}"),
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
    plot.fig.node(plot.px(v(top["lower_switch_duty"])), plot.py(v(top["conversion_ratio"])), "s1f", units(3.4))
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


FIGURES = {
    "e1-circuit": fig_eq_circuit,
    "e1-budget": fig_eq_budget,
    "e1-loadline": fig_eq_loadline,
    "e1-ceiling": fig_eq_ceiling,
    "e1-efficiency": fig_eq_efficiency,
}

INTERACTIVE = {
    "e1-ceiling": {
        "parameter": {"id": "duty", "kind": "range", "label": lambda: T("Duty cycle of the lower switch", "下管的占空比")},
        "steps": eq_lab.DUTIES, "default": 0.5, "frame": fig_eq_ceiling, "describe": eq_ceiling_step,
    },
}
