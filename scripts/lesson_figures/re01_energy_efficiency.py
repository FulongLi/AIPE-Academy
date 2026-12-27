"""Figures of the lesson energy-power-and-conversion-efficiency, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import plant_design as plant  # noqa: E402
import re_energy_and_efficiency as lab  # noqa: E402
from figure_tools import Schematic, Figure, Plot, size, narrow, T, both, v, unit
from _plant import PV, WIND, LOAD, kw, kwh, synthetic, day_plot

OUT = "assets/renewable-energy/energy-conversion"
PREFIX = "re01-"


@functools.lru_cache(maxsize=None)
def data(hour: float = 24.0) -> dict:
    return lab.analyse(hour=hour)


@functools.lru_cache(maxsize=None)
def series() -> dict:
    return plant.day()


def fig_plant() -> Figure:
    d = data()["day"]
    fig = Figure(520 if narrow() else 330,
                 T("The course plant: array, battery and turbine on one DC bus, one inverter to the network", "课程电站：阵列、电池和风力机接在一条直流母线上，经一台逆变器并网"),
                 T("Single-line diagram; every square with a diagonal is a power converter. All values are assumed.",
                   "单线图；带对角线的方框是电力电子变换器。所有数值均为假设。"),
                 T("A single-line diagram from top to bottom. A photovoltaic array, a battery and a wind turbine each stand behind "
                   "a converter of their own on a common DC bus of 800 V. Below the bus an inverter leads to the AC bus, from which "
                   "the site load hangs and a line leads on to the network.",
                   "一幅自上而下的单线图。光伏阵列、电池和风力机各自经一台变换器接到 800 V 的公共直流母线上。母线下方的逆变器通向交流母线，"
                   "交流母线上挂着本地负载，并有一条线路通向电网。"))
    sch = Schematic(fig, y=22)
    array = sch.part("pv_module", (3, 5), "down", open_pins=("n",), label=T("PV array", "光伏阵列"), side="above")
    store = sch.part("battery", (10, 5), "down", open_pins=("n",), label=T("battery", "电池"), side="above")
    turbine = sch.part("wind_turbine", (17, 7), "down", label=T("wind turbine", "风力机"), side="above")
    boost = sch.part("converter", (3, 11), inside=("=", "="))
    two_way = sch.part("converter", (10, 11), inside=("=", "="))
    rectifier = sch.part("converter", (17, 11), inside=("3~", "="))
    bar = sch.bus((1, 15), 18, label=T("DC bus", "直流母线"), value=f"{plant.DC_BUS:.0f} V", side="below")
    inverter = sch.part("converter", (10, 19), inside=("=", "3~"), label=T("inverter", "逆变器"), side="left")
    ac = sch.bus((5, 23), 10, label=T("AC bus", "交流母线"), value="400 V", side="left")
    sch.part("load", ac.point(2), label=T("site load", "本地负载"))
    sch.part("grid", (13, 27), "up", label=T("network", "电网"), side="right")
    sch.wire(array.pin("p"), boost.pin("a"))
    sch.wire(store.pin("p"), two_way.pin("a"))
    sch.wire(turbine.pin("t"), rectifier.pin("a"))
    sch.wire(boost.pin("b"), bar.point(2))
    sch.wire(two_way.pin("b"), bar.point(9))
    sch.wire(rectifier.pin("b"), bar.point(16))
    sch.wire(bar.point(9), inverter.pin("a"))
    sch.wire(inverter.pin("b"), ac.point(5))
    sch.wire(ac.point(8), (13, 27))
    sch.draw()
    fig.note(T(f"Array {kw(v(d['pv']['rated_power']))}, battery {kwh(plant.battery()['energy'], 2)}, turbine {kw(v(d['wind']['rated_power']), 0)}, "
               f"inverter {kw(plant.INVERTER.power, 0)}",
               f"阵列 {kw(v(d['pv']['rated_power']))}，电池 {kwh(plant.battery()['energy'], 2)}，风力机 {kw(v(d['wind']['rated_power']), 0)}，"
               f"逆变器 {kw(plant.INVERTER.power, 0)}"))
    return fig


def fig_day(hour: float = 24.0) -> Figure:
    d, s = data(hour), series()
    now = d["so_far"]
    small = size("small")
    fig = Figure(small * 4.9 + 150.0 + small * 2.0,
                 T("Power is a height, energy is an area: the day's energy is the area under each curve",
                   "功率是高度，能量是面积：一天的能量就是曲线下的面积"),
                 T(f"Power in kW over the {synthetic()}: array and turbine at the DC bus, load on the AC side; shaded: energy so far",
                   f"{synthetic()}中的功率，单位 kW：阵列和风力机在直流母线处，负载在交流侧；阴影为累计的能量"),
                 T("A plot over 24 hours with three curves. The array rises after six, peaks at noon and is back at zero at eighteen. "
                   "The turbine wanders between almost nothing and about half its rating. The load has a small bump in the morning "
                   "and a large one in the evening. The areas under the array and the turbine curves are shaded up to a vertical line.",
                   "一幅 24 小时的图，有三条曲线。阵列的功率在 6 时后上升，正午最大，18 时回到零。风力机的功率在接近零和约一半额定值之间起伏。"
                   "负载在早晨有一个小峰，在傍晚有一个大峰。阵列和风力机曲线下的面积涂了阴影，直到一条竖线为止。"), fixed=True)
    fig.text(6.0, small * 1.0, T(f"By {hour:g} h:", f"到 {hour:g} 时："), "s")
    fig.text(6.0, small * 2.3, T(f"array {kwh(v(now['pv_energy']))}, turbine {kwh(v(now['wind_energy']))}",
                                 f"阵列 {kwh(v(now['pv_energy']))}，风力机 {kwh(v(now['wind_energy']))}"), "s")
    fig.text(6.0, small * 3.6, T(f"load {kwh(v(now['load_energy']))}", f"负载 {kwh(v(now['load_energy']))}"), "s")
    plot = day_plot(fig, small * 4.9, 150.0, 10.0, [2.0, 4.0, 6.0, 8.0, 10.0])
    time = s["hour"] + [24.0]
    curves = {name: [(t, x / 1e3) for t, x in zip(time, s[name] + [s[name][0]])] for name in ("pv_power", "wind_power", "load")}
    for name, tint in (("pv_power", "t2"), ("wind_power", "t1")):
        plot.area([(t, x) for t, x in curves[name] if t <= hour + 1e-9], tint)
    plot.curve(curves["load"], LOAD)
    plot.curve(curves["wind_power"], WIND)
    plot.curve(curves["pv_power"], PV + " thick")
    fig.line(plot.px(hour), plot.y, plot.px(hour), plot.y + plot.h, "sec dash")
    for name, cls in (("pv_power", PV), ("wind_power", WIND), ("load", LOAD)):
        plot.marker(hour, v(now[name]) / 1e3, cls + "f")
    fig.cursor = small * 0.4
    fig.legend([("line", PV, T("array", "阵列")), ("line", WIND, T("turbine", "风力机")), ("line", LOAD, T("load", "负载")),
                ("dash", "sec", T("the hour", "所选时刻"))])
    return fig


def day_step(hour: float) -> dict:
    now = data(hour)["so_far"]
    array, turbine, load = kwh(v(now["pv_energy"])), kwh(v(now["wind_energy"])), kwh(v(now["load_energy"]))
    powers = [kw(v(now[name])) for name in ("pv_power", "wind_power", "load")]
    return {
        "number": hour,
        "value": both(lambda: T(f"{hour:g} h", f"{hour:g} 时")),
        "alt": both(lambda: T(f"At {hour:g} h the array delivers {powers[0]}, the turbine {powers[1]} and the load takes {powers[2]}. "
                              f"Since midnight the array has gathered {array}, the turbine {turbine}, and the load has taken {load}.",
                              f"{hour:g} 时，阵列输出 {powers[0]}，风力机输出 {powers[1]}，负载消耗 {powers[2]}。"
                              f"从零时起，阵列累计 {array}，风力机累计 {turbine}，负载累计消耗 {load}。")),
        "readouts": [
            {"label": both(lambda: T("Array, energy so far", "阵列累计能量")), "value": both(lambda: array)},
            {"label": both(lambda: T("Turbine, energy so far", "风力机累计能量")), "value": both(lambda: turbine)},
            {"label": both(lambda: T("Load, energy so far", "负载累计能量")), "value": both(lambda: load)},
        ],
    }


def fig_full_load() -> Figure:
    d, s = data()["day"], series()
    time = s["hour"] + [24.0]
    fig = Figure(262, T("Full-load hours: the rectangle at rated power that holds the same energy as the day",
                        "满发小时数：按额定功率画一个矩形，面积等于全天的能量"),
                 T(f"Power in kW over the {synthetic()}; the rectangles have the height of the rating", f"{synthetic()}中的功率，单位 kW；矩形的高度是额定功率"),
                 T(f"Two plots over 24 hours. Above, the array: its curve and a rectangle {v(d['pv']['full_load_hours']):.1f} hours wide at "
                   f"{kw(v(d['pv']['rated_power']))}. Below, the turbine: its curve and a rectangle {v(d['wind']['full_load_hours']):.1f} hours wide at "
                   f"{kw(v(d['wind']['rated_power']), 0)}. In each plot the rectangle has the area under the curve.",
                   f"两幅 24 小时的图。上图是阵列：功率曲线和一个宽 {v(d['pv']['full_load_hours']):.1f} 小时、高 {kw(v(d['pv']['rated_power']))} 的矩形。"
                   f"下图是风力机：功率曲线和一个宽 {v(d['wind']['full_load_hours']):.1f} 小时、高 {kw(v(d['wind']['rated_power']), 0)} 的矩形。"
                   "每幅图中矩形的面积都等于曲线下的面积。"))
    for k, (name, key, cls, tint, top, ticks, label) in enumerate((
            ("pv_power", "pv", PV, "t2", 10.0, [5.0, 10.0], T("array", "阵列")),
            ("wind_power", "wind", WIND, "t1", 6.0, [2.5, 5.0], T("turbine", "风力机")))):
        plot = day_plot(fig, 16.0 + k * 126.0, 92.0, top, ticks)
        hours, rated = v(d[key]["full_load_hours"]), v(d[key]["rated_power"]) / 1e3
        x0 = plot.px(12.0 - hours / 2.0)
        fig.rect(x0, plot.py(rated), plot.px(12.0 + hours / 2.0) - x0, plot.py(0.0) - plot.py(rated), "accent f")
        plot.area([(t, x / 1e3) for t, x in zip(time, s[name] + [s[name][0]])], tint)
        plot.curve([(t, x / 1e3) for t, x in zip(time, s[name] + [s[name][0]])], cls + " thick")
        fig.text(plot.x + 4.0, plot.y + size("small") * 0.4, f"{label}{T(': ', '：')}{kwh(v(d[key]['energy']))} = {rated:.2f} kW × {hours:.1f} h"
                 if key == "pv" else f"{label}{T(': ', '：')}{kwh(v(d[key]['energy']))} = {rated:.0f} kW × {hours:.1f} h", "s")
    return fig


def fig_resource() -> Figure:
    r = data()["resource"]
    equal = v(r["wind_speed_that_equals_full_sunlight"])
    fig = Figure(206, T("The power of the wind grows with the cube of its speed; full sunlight is a fixed ceiling",
                        "风的功率与风速的三次方成正比；充足的阳光则有一个固定的上限"),
                 T("Power per square metre in W/m²: wind against its speed, and sunlight at noon on a clear day",
                   "每平方米的功率，单位 W/m²：风的功率随风速的变化，以及晴天正午的阳光"),
                 T("A curve of the power of the wind per square metre against wind speed, which starts flat and rises ever more steeply, "
                   f"with markers at 6, 8 and 10 metres per second. A dashed horizontal line stands at 1000 watts per square metre, "
                   f"the sunlight at noon; the curve crosses it at {equal:.1f} metres per second.",
                   f"一条每平方米风功率随风速变化的曲线，起初平缓，然后越来越陡，在 6、8、10 米每秒处有标记。1000 瓦每平方米处有一条水平虚线，"
                   f"表示正午的阳光；曲线在 {equal:.1f} 米每秒处与它相交。"))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, 14.0), (0.0, 1300.0))
    plot.grid([250.0, 500.0, 750.0, 1000.0, 1250.0], ["250", "500", "750", "1000", "1250"])
    plot.xaxis()
    plot.reference(v(r["sunlight_at_noon"]), T("sunlight at noon", "正午的阳光"))
    plot.curve([(0.1 * k, lab.wind_power_density(0.1 * k)) for k in range(0, 131)], WIND + " thick")
    for row in r["wind"]["table"]:
        speed, density = v(row["speed"]), v(row["power_per_area"])
        if speed in (6.0, 8.0, 10.0):
            plot.marker(speed, density, WIND + "f")
            plot.label(speed, density, f"{density:.0f}", "end", dx=-7.0, dy=-5.0)
    plot.xticks([0.0, 3.0, 6.0, 8.0, 10.0, 14.0], ["0", "3", "6", "8", "10", "14 m/s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", WIND, T("wind", "风")), ("dash", "sec", T("sunlight at noon, 1000 W/m²", "正午的阳光，1000 W/m²"))])
    return fig


def fig_chain() -> Figure:
    chains = data()["chains"]
    groups = [(T("Wind to the network", "从风到电网"), T("in the wind", "风中的功率"), chains["wind_to_network"], WIND,
               {"rotor": T("after the rotor", "经过风轮之后"), "generator and active rectifier": T("after generator and rectifier", "经过发电机和整流器之后"),
                "inverter": T("after the inverter", "经过逆变器之后")}),
              (T("Array terminals to the network", "从阵列端子到电网"), T("at the array terminals", "阵列端子处的功率"), chains["array_terminals_to_network"], PV,
               {"boost converter": T("after the boost converter", "经过 Boost 变换器之后"), "inverter": T("after the inverter", "经过逆变器之后")})]
    small = size("small")
    row = small * 2.9
    rows = sum(len(group[2]["links"]) + 1 for group in groups)
    fig = Figure(rows * row + 2 * small * 2.2 + 10.0,
                 T("A chain multiplies: what is left after each link, as a share of what entered",
                   "环节相乘：每经过一个环节后剩下的份额"),
                 T("Share of the power that entered the chain, in %", "占进入这条链的功率的百分比"),
                 T("Two groups of horizontal bars. Wind to the network: 100 % in the wind, "
                   + ", ".join(f"{100 * v(link['after_this_link']):.1f} % after the {link['link']}" for link in chains["wind_to_network"]["links"])
                   + ". Array terminals to the network: 100 % at the terminals, "
                   + ", ".join(f"{100 * v(link['after_this_link']):.1f} % after the {link['link']}" for link in chains["array_terminals_to_network"]["links"]) + ".",
                   "两组水平条。从风到电网：风中为 100 %，依次经过风轮、发电机和整流器、逆变器后剩 "
                   + "、".join(f"{100 * v(link['after_this_link']):.1f} %" for link in chains["wind_to_network"]["links"])
                   + "。从阵列端子到电网：端子处为 100 %，依次经过 Boost 变换器、逆变器后剩 "
                   + "、".join(f"{100 * v(link['after_this_link']):.1f} %" for link in chains["array_terminals_to_network"]["links"]) + "。"))
    left, full = 8.0, 340.0
    y = 4.0
    for title, first, chain, cls, names in groups:
        y += small * 1.4
        fig.text(6.0, y, title, "s")
        y += small * 0.8
        for name, share in [(first, 1.0)] + [(names[link["link"]], v(link["after_this_link"])) for link in chain["links"]]:
            fig.text(left, y + small * 0.95, name, "s secf")
            fig.add(f'<rect x="{left:g}" y="{y + small * 1.3:.2f}" width="{full * share:.2f}" height="{small * 0.9:.2f}" rx="1.5" class="{cls}f" style="stroke:none"/>')
            fig.see(y + small * 2.2)
            fig.text(left + full * share + 6.0, y + small * 2.1, f"{100 * share:.1f} %", "s num")
            y += row
    return fig


FIGURES = {"re01-plant": fig_plant, "re01-day": fig_day, "re01-full-load": fig_full_load, "re01-resource": fig_resource, "re01-chain": fig_chain}

INTERACTIVE = {
    "re01-day": {"parameter": {"id": "hour", "kind": "range", "label": lambda: T("Hour of the day", "一天中的时刻")},
                 "steps": lab.HOURS, "default": 24.0, "frame": fig_day, "describe": day_step},
}
