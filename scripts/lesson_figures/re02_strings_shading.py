"""Figures of the lesson pv-modules-strings-and-partial-shading, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import plant_design as plant  # noqa: E402
import pv_model  # noqa: E402
import re_pv_string_shading as lab  # noqa: E402
from figure_tools import Schematic, Figure, Plot, size, narrow, T, both, v, unit, sym, MINUS
from _plant import kw

OUT = "assets/renewable-energy/solar-photovoltaics"
PREFIX = "re02-"
LIT, SHADED, BARE = "s2", "s1", "s4"       # the lit string, the string with diodes, the string without


@functools.lru_cache(maxsize=None)
def data(shade: float = 500.0) -> dict:
    return lab.analyse(shade=shade)


def curve(shade: float, bypass: bool, power: bool = False) -> list[tuple[float, float]]:
    """The string curve for a plot: every sixth sample and the last, current or power (kW) against voltage."""
    rows = lab.string_curve(shade, bypass)
    rows = list(rows[::6]) + [rows[-1]]
    return [(x, p / 1e3 if power else y) for x, y, p in rows]


def fig_string() -> Figure:
    fig = Figure(520 if narrow() else 330,
                 T("A string: every module carries the same current, and a bypass diode stands beside each",
                   "组串：每块组件流过同一个电流，每块组件旁并联一只旁路二极管"),
                 T("Three of the 18 modules of a string; the middle one is shaded and its diode carries the string current",
                   "图中画出一个组串 18 块组件中的 3 块；中间一块被遮挡，组串电流从它的旁路二极管流过"),
                 T("A circuit. Three photovoltaic modules are connected in series, one above the other, between a positive terminal at the "
                   "top and a negative terminal at the bottom. A diode is connected across each module, pointing upwards. The middle module "
                   "is highlighted as shaded, and the current path runs through the two outer modules and through the diode of the middle one. Each diode has its cathode at the positive side of its module.",
                   "一个电路。三块光伏组件自上而下串联，上端是正端子，下端是负端子。每块组件两端并联一只方向朝上的二极管。"
                   "中间的组件被标为受遮挡，电流路径经过上下两块组件，并从中间那块组件的二极管流过。每只二极管的阴极接在组件的正极一侧。"))
    sch = Schematic(fig, y=22)
    names = (T("lit", "受光"), T("shaded", "被遮挡"), T("lit", "受光"))
    path = "s2 thick"
    top = sch.terminal((4, 0), "+", side="left")
    bottom = sch.terminal((4, 20), MINUS, side="left")
    for k, name in enumerate(names):
        y = 4 + 6 * k
        shaded = k == 1
        module = sch.part("pv_module", (4, y), mirror=True, label=name, side="left", accent=shaded)
        diode = sch.part("diode", (10, y), "up", label=sym("D", str(k + 1)), cls=path if shaded else "ink")
        sch.wire((4, y - 3), (4, y - 2), cls=path)
        sch.wire((4, y + 2), (4, y + 3), cls=path)
        sch.wire((4, y - 3), (10, y - 3), (10, y - 2), cls=path if shaded else "ink")
        sch.wire((4, y + 3), (10, y + 3), (10, y + 2), cls=path if shaded else "ink")
    sch.wire(top, (4, 1), cls=path)
    sch.wire((4, 19), bottom, cls=path)
    sch.arrow((1, 16), (1, 12), sym("I"), cls="s2", side="left")
    sch.draw()
    return fig


def fig_curves() -> Figure:
    d = data()["standard_test_conditions"]
    curve = pv_model.iv_curve(plant.PV_MODULE, points=121)
    module = list(zip(curve["voltage_v"], curve["current_a"]))
    n, strings = d["string"]["modules"], d["array"]["strings"]
    fig = Figure(214, T("In series the voltages add, in parallel the currents add: module, string and array",
                        "串联时电压相加，并联时电流相加：组件、组串与阵列"),
                 T("Current against voltage at standard test conditions; the dots are the maximum power points",
                   "标准测试条件下电流随电压的变化；圆点为最大功率点"),
                 T(f"Three curves of current against voltage, each flat and then falling steeply. The module reaches {v(d['module']['v_oc']):.1f} volts "
                   f"and {v(d['module']['i_sc']):.0f} amperes; the string of {n} modules reaches {v(d['string']['v_oc']):.0f} volts at the same current; "
                   f"the array of {strings} strings reaches the same voltage at {v(d['array']['i_sc']):.0f} amperes.",
                   f"三条电流随电压变化的曲线，都是先平后陡降。组件最高 {v(d['module']['v_oc']):.1f} 伏、{v(d['module']['i_sc']):.0f} 安；"
                   f"{n} 块组件的组串在同样的电流下达到 {v(d['string']['v_oc']):.0f} 伏；{strings} 个组串的阵列电压相同，电流为 {v(d['array']['i_sc']):.0f} 安。"))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, 720.0), (0.0, 20.0))
    plot.grid([5.0, 10.0, 15.0, 20.0], ["5", "10", "15", unit("20", "A")])
    plot.xaxis()
    plot.curve([(x * n, y * strings) for x, y in module], "s3 thick")
    plot.curve([(x * n, y) for x, y in module], "s2 thick")
    plot.curve(module, "s1 thick")
    for key, cls in (("array", "s3f"), ("string", "s2f"), ("module", "s1f")):
        plot.marker(v(d[key]["v_mp"]), v(d[key]["i_mp"]), cls)
    plot.xticks([0.0, 200.0, 400.0, 600.0], ["0", "200", "400", "600 V"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"module, {v(d['module']['p_mp']):.1f} W", f"组件，{v(d['module']['p_mp']):.1f} W")),
                ("line", "s2", T(f"string of {n}, {kw(v(d['string']['p_mp']))}", f"{n} 块组件的组串，{kw(v(d['string']['p_mp']))}")),
                ("line", "s3", T(f"array of {strings} strings, {kw(v(d['array']['p_mp']))}", f"{strings} 个组串的阵列，{kw(v(d['array']['p_mp']))}"))])
    return fig


def fig_window() -> Figure:
    w = data()["voltage_window"]
    rows = w["against_cell_temperature"]
    cold, hot, bus = w["cold"], w["hot"], v(w["dc_bus"])
    fig = Figure(214, T("Cold cells raise the voltage: the open-circuit voltage of the string must stay below the bus",
                        "电池片越冷电压越高：组串的开路电压必须低于母线电压"),
                 T("Open-circuit voltage and voltage at the maximum power point of the string against cell temperature, at 1000 W/m²",
                   "1000 W/m² 下组串的开路电压和最大功率点电压随电池片温度的变化"),
                 T(f"Two straight falling lines against cell temperature from {MINUS}10 to 70 degrees Celsius: the open-circuit voltage of the "
                   f"string, from {v(rows[0]['v_oc']):.0f} to {v(rows[-1]['v_oc']):.0f} volts, and below it the voltage at the maximum power point. "
                   f"A dashed line at {bus:.0f} volts marks the DC bus, above both.",
                   f"两条随电池片温度（{MINUS}10 到 70 摄氏度）下降的直线：组串的开路电压从 {v(rows[0]['v_oc']):.0f} 伏降到 {v(rows[-1]['v_oc']):.0f} 伏，"
                   f"其下方是最大功率点电压。{bus:.0f} 伏处的虚线表示直流母线，在两条线之上。"))
    plot = Plot(fig, 40, 14, 380, 150, (-10.0, 70.0), (400.0, 850.0))
    plot.grid([400.0, 500.0, 600.0, 700.0, 800.0], ["400", "500", "600", "700", unit("800", "V")], zero=False)
    plot.xaxis()
    plot.reference(bus, T("DC bus", "直流母线"))
    plot.curve([(v(r["cell_temperature"]), v(r["v_oc"])) for r in rows], "s1 thick")
    plot.curve([(v(r["cell_temperature"]), v(r["v_mp"])) for r in rows], "s2 thick")
    plot.marker(v(cold["cell_temperature"]), v(cold["v_oc"]), "s1f")
    plot.label(v(cold["cell_temperature"]), v(cold["v_oc"]), f"{v(cold['v_oc']):.0f} V", "start", dx=2.0, dy=24.0)
    plot.marker(v(hot["cell_temperature"]), v(hot["v_mp"]), "s2f")
    plot.label(v(hot["cell_temperature"]), v(hot["v_mp"]), f"{v(hot['v_mp']):.0f} V", "start", dx=6.0, dy=-7.0)
    plot.xticks([-10.0, 10.0, 30.0, 50.0, 70.0], [f"{MINUS}10", "10", "30", "50", "70 °C"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("open circuit", "开路电压")), ("line", "s2", T("maximum power point", "最大功率点电压")),
                ("dash", "sec", T(f"DC bus, {bus:.0f} V", f"直流母线，{bus:.0f} V")),
                ("dot", "s2f", T("warmest cell of the synthetic day", "合成日中电池片最热的时刻"))])
    return fig


def fig_reverse() -> Figure:
    d = data()
    shade = v(d["inputs"]["shade"])
    short = d["shaded_string"]["without_bypass_diodes"]["at_short_circuit"]
    own = lab.state(shade, lab.STC_T)[0]
    floor = -120.0
    points = [(0.02 * k, lab.module_voltage(0.02 * k, shade)) for k in range(0, 451)]
    fig = Figure(214, T("Forced to carry more than its own current, the shaded module turns from source to load",
                        "被迫流过超出自身电流时，被遮挡的组件从电源变成负载"),
                 T(f"Voltage of the module at {shade:.0f} W/m² against the current the string pushes through it; a model without breakdown",
                   f"{shade:.0f} W/m² 下这块组件的电压随组串强加给它的电流的变化；模型不含击穿"),
                 T(f"A curve of voltage against current. It starts near 36 volts, stays positive up to about {own:.1f} amperes, the module's own "
                   f"photocurrent, and then falls steeply below zero and out of the plot. With a bypass diode the voltage stays at zero from there on.",
                   f"一条电压随电流变化的曲线。它从约 36 伏开始，在约 {own:.1f} 安（这块组件自己的光生电流）以内保持为正，然后陡降到零以下并越出图外。"
                   f"有旁路二极管时，电压从这一点起保持为零。"))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, 9.0), (floor, 45.0))
    plot.band(own, 9.0)
    plot.grid([-120.0, -80.0, -40.0, 0.0, 40.0], [f"{MINUS}120", f"{MINUS}80", f"{MINUS}40", "0", unit("40", "V")])
    plot.curve([(x, y) for x, y in points if y >= floor], BARE + " thick")
    plot.curve([(x, max(y, 0.0)) for x, y in points], SHADED + " thick")
    plot.label(own + 0.5, -60.0, T(f"{MINUS}{abs(v(short['voltage_of_the_shaded_module'])):.0f} V at {v(short['current']):.1f} A", f"{v(short['current']):.1f} A 时为 {MINUS}{abs(v(short['voltage_of_the_shaded_module'])):.0f} V"), "start", dx=6.0)
    plot.xticks([0.0, 3.0, 6.0, 9.0], ["0", "3", "6", "9 A"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", SHADED, T("with a bypass diode", "有旁路二极管")), ("line", BARE, T("without", "没有旁路二极管")),
                ("box", "accent", T("beyond its own current", "超出自身电流"))])
    return fig


def fig_iv_shade() -> Figure:
    d = data()
    shade = v(d["inputs"]["shade"])
    fig = Figure(214, T("Without diodes the shaded module throttles the whole string; with diodes it is stepped over",
                        "没有二极管时，被遮挡的组件拖住整个组串；有二极管时，电流绕过它"),
                 T(f"Current of the string against its voltage, one module of 18 at {shade:.0f} W/m²",
                   f"组串电流随电压的变化，18 块组件中有一块处于 {shade:.0f} W/m²"),
                 T("Three curves of current against voltage. The unshaded string is flat at nine amperes and falls near 600 volts. "
                   "Without bypass diodes the current stays near half of that over most of the voltage range. With bypass diodes the curve "
                   "follows the unshaded one at low voltage and steps down to the lower current at high voltage.",
                   "三条电流随电压变化的曲线。无遮挡的组串在 9 安处平直，接近 600 伏时下降。没有旁路二极管时，电流在大部分电压范围内只有它的一半左右。"
                   "有旁路二极管时，曲线在低电压处跟随无遮挡的曲线，在高电压处下降到较小的电流。"))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, 720.0), (0.0, 10.0))
    plot.grid([2.5, 5.0, 7.5, 10.0], ["2.5", "5", "7.5", unit("10", "A")])
    plot.xaxis()
    plot.curve(curve(lab.STC_G, True), "sec dash")
    plot.curve(curve(shade, False), BARE + " thick")
    plot.curve(curve(shade, True), SHADED + " thick")
    plot.xticks([0.0, 200.0, 400.0, 600.0], ["0", "200", "400", "600 V"])
    fig.cursor = size("small") * 0.8
    fig.legend([("dash", "sec", T("no shade", "无遮挡")), ("line", SHADED, T("with bypass diodes", "有旁路二极管")),
                ("line", BARE, T("without", "没有旁路二极管"))])
    return fig


def point(row: dict | None) -> str:
    if row is None:
        return T("none", "无")
    return T(f"{kw(v(row['power']))} at {v(row['voltage']):.0f} V", f"{v(row['voltage']):.0f} V 处 {kw(v(row['power']))}")


def fig_power(shade: float = 500.0) -> Figure:
    s = data(shade)["shaded_string"]
    both_ways = s["with_bypass_diodes"]
    small = size("small")
    fig = Figure(small * 4.9 + 150.0 + small * 2.0,
                 T("One shaded module can give the power curve of the string a second maximum, and only one is the best",
                   "一块组件被遮挡，组串的功率曲线可能出现第二个极大值，其中只有一个最大"),
                 T("Power of the string in kW against its voltage, with bypass diodes; one module of 18 in shade",
                   "有旁路二极管时组串功率随电压的变化，单位 kW；18 块组件中有一块被遮挡"),
                 T("A plot of power against voltage. A dashed curve shows the unshaded string with one maximum. The solid curve of the "
                   "string with one shaded module has a maximum near 500 volts and, for a middle range of shade, a second one at a higher voltage.",
                   "一幅功率随电压变化的图。虚线是无遮挡的组串，只有一个极大值。实线是有一块组件被遮挡的组串：在约 500 伏处有一个极大值，"
                   "遮挡程度居中时，在更高的电压处还有第二个极大值。"), fixed=True)
    fig.text(6.0, small * 1.0, T(f"Shaded module at {shade:.0f} W/m²", f"被遮挡的组件：{shade:.0f} W/m²"), "s")
    fig.text(6.0, small * 2.3, T(f"largest maximum: {point(both_ways['largest'])}", f"最大的极大值：{point(both_ways['largest'])}"), "s")
    fig.text(6.0, small * 3.6, T(f"second maximum: {point(both_ways['second'])}", f"第二个极大值：{point(both_ways['second'])}"), "s")
    plot = Plot(fig, 40, small * 4.9, 380, 150, (0.0, 720.0), (0.0, 5.0))
    plot.grid([1.0, 2.0, 3.0, 4.0, 5.0], ["1", "2", "3", "4", unit("5", "kW")])
    plot.xaxis()
    plot.curve(curve(lab.STC_G, True, power=True), "sec dash")
    plot.curve(curve(shade, True, power=True), SHADED + " thick")
    for row in both_ways["maxima"]:
        plot.marker(v(row["voltage"]), v(row["power"]) / 1e3, "s2f" if row is both_ways["largest"] else "s4f")
    plot.xticks([0.0, 200.0, 400.0, 600.0], ["0", "200", "400", "600 V"])
    fig.cursor = small * 0.4
    fig.legend([("line", SHADED, T("string with one shaded module", "有一块组件被遮挡的组串")), ("dash", "sec", T("no shade", "无遮挡")),
                ("dot", "s2f", T("largest maximum", "最大的极大值")), ("dot", "s4f", T("second maximum", "第二个极大值"))])
    return fig


def power_step(shade: float) -> dict:
    s = data(shade)["shaded_string"]
    w, bare = s["with_bypass_diodes"], s["without_bypass_diodes"]["largest"]
    return {
        "number": shade,
        "value": both(lambda: f"{shade:.0f} W/m²"),
        "alt": both(lambda: T(
            f"With {shade:.0f} W/m² on the shaded module the largest maximum of the string is {point(w['largest'])}"
            + (f", and a second maximum stands at {point(w['second'])}." if w["second"] else ", and there is no second maximum.")
            + f" Without bypass diodes the string would give {kw(v(bare['power']))} at most.",
            f"被遮挡的组件上为 {shade:.0f} W/m² 时，组串最大的极大值是 {point(w['largest'])}"
            + (f"，第二个极大值是 {point(w['second'])}。" if w["second"] else "，没有第二个极大值。")
            + f"没有旁路二极管时，组串最多只能输出 {kw(v(bare['power']))}。")),
        "readouts": [
            {"label": both(lambda: T("Largest maximum", "最大的极大值")), "value": both(lambda: point(w["largest"]))},
            {"label": both(lambda: T("Second maximum", "第二个极大值")), "value": both(lambda: point(w["second"]))},
        ],
    }


FIGURES = {"re02-string": fig_string, "re02-curves": fig_curves, "re02-window": fig_window, "re02-reverse": fig_reverse,
           "re02-iv-shade": fig_iv_shade, "re02-power": fig_power}

INTERACTIVE = {
    "re02-power": {"parameter": {"id": "shade", "kind": "range", "label": lambda: T("Irradiance on the shaded module", "被遮挡组件上的辐照度")},
                   "steps": lab.SHADES, "default": 500.0, "frame": fig_power, "describe": power_step},
}
