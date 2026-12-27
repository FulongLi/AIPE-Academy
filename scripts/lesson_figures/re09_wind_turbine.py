"""Figures of the lesson wind-turbine-power-and-control-regions, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import plant_design as plant  # noqa: E402
import re_wind_turbine as lab  # noqa: E402
from figure_tools import Figure, Plot, size, T, both, v, unit
from _plant import WIND, kw

OUT = "assets/renewable-energy/wind-energy"
PREFIX = "re09-"
REGION = {"below cut-in": ("below cut-in: the turbine stands", "低于切入风速：风力机静止"),
          "best tip-speed ratio": ("best tip-speed ratio: the generator sets the speed", "最佳叶尖速比：发电机决定转速"),
          "rated power": ("rated power: the blades are pitched", "额定功率：叶片变桨"),
          "above cut-out": ("above cut-out: the turbine is stopped", "高于切出风速：风力机停机")}


@functools.lru_cache(maxsize=None)
def data(speed: float = 8.0) -> dict:
    return lab.analyse(wind_speed=speed)


def grid(top: float = 24.0, step: float = 0.1) -> list[float]:
    return [step * k for k in range(0, round(top / step) + 1)]


def fig_wind() -> Figure:
    d = data()
    r, p = d["rotor"], d["operating_point"]
    speed = v(p["wind_speed"])
    fig = Figure(214, T("Of the power that the wind carries through the rotor, a turbine can take well under half",
                        "风带过风轮的功率，风力机能取走的远不到一半"),
                 T(f"Power in kW against wind speed for the rotor of {v(r['diameter']):.1f} m: in the wind, the limit of an ideal rotor, at the shaft, at the DC bus",
                   f"直径 {v(r['diameter']):.1f} m 的风轮的功率（kW）随风速的变化：风中的功率、理想风轮的极限、轴上的功率、直流母线处的功率"),
                 T(f"Four curves that rise with the cube of the wind speed, each a fixed share of the one above: the power of the wind, "
                   f"{100 * v(r['limit_of_an_ideal_rotor']):.1f} per cent of it as the limit of an ideal rotor, {100 * v(r['largest_power_coefficient']):.0f} per cent at the shaft, "
                   f"and {100 * v(r['efficiency_of_generator_and_rectifier']):.0f} per cent of that at the DC bus. At {speed:.0f} metres per second: "
                   f"{kw(v(p['power_of_the_wind']))} in the wind and {kw(v(p['power_at_the_dc_bus']))} at the DC bus.",
                   f"四条随风速三次方上升的曲线，每一条都是上一条的固定份额：风中的功率、它的 {100 * v(r['limit_of_an_ideal_rotor']):.1f} %（理想风轮的极限）、"
                   f"它的 {100 * v(r['largest_power_coefficient']):.0f} %（轴上的功率），以及轴上功率的 {100 * v(r['efficiency_of_generator_and_rectifier']):.0f} %（直流母线处）。"
                   f"风速 {speed:.0f} 米每秒时：风中 {kw(v(p['power_of_the_wind']))}，直流母线处 {kw(v(p['power_at_the_dc_bus']))}。"))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, 11.0), (0.0, 14.0))
    plot.grid([4.0, 8.0, 12.0], ["4", "8", unit("12", "kW")])
    plot.xaxis()
    xs = [x for x in grid(11.0) if x <= lab.RATED_SPEED]
    wind = [(x, lab.wind_power_through_the_rotor(x) / 1e3) for x in grid(11.0)]
    plot.curve([(x, y) for x, y in wind if y <= 14.0], "sec thick")
    plot.curve([(x, y * v(r["limit_of_an_ideal_rotor"])) for x, y in wind if y * v(r["limit_of_an_ideal_rotor"]) <= 14.0], "sec dash")
    plot.curve([(x, lab.wind_power_through_the_rotor(x) * plant.CP_MAX / 1e3) for x in xs], "s2")
    plot.curve([(x, plant.wind_power(x) / 1e3 if x >= plant.CUT_IN else lab.wind_power_through_the_rotor(x) * plant.CP_MAX * plant.WIND_EFFICIENCY / 1e3) for x in xs], WIND + " thick")
    plot.marker(speed, v(p["power_of_the_wind"]) / 1e3, "secf")
    plot.label(speed, v(p["power_of_the_wind"]) / 1e3, kw(v(p["power_of_the_wind"])), "end", dx=-8.0, dy=-2.0)
    plot.marker(speed, v(p["power_at_the_dc_bus"]) / 1e3, WIND + "f")
    plot.label(speed, v(p["power_at_the_dc_bus"]) / 1e3, kw(v(p["power_at_the_dc_bus"])), "start", dx=4.0, dy=20.0)
    plot.xticks([0.0, 2.0, 4.0, 6.0, 8.0, 10.0], ["0", "2", "4", "6", "8", "10 m/s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "sec", T("in the wind", "风中的功率")), ("dash", "sec", T("limit of an ideal rotor", "理想风轮的极限")),
                ("line", "s2", T("at the shaft", "轴上")), ("line", WIND, T("at the DC bus", "直流母线处"))])
    return fig


def texts(speed: float) -> tuple[str, str, str]:
    p = next(r for r in data()["against_wind_speed"] if v(r["wind_speed"]) == speed)
    return kw(v(p["power_at_the_dc_bus"])), f"{v(p['power_coefficient']):.3f}", f"{v(p['rotor_speed']):.0f} rpm"


def fig_curve(speed: float = 8.0) -> Figure:
    d = data()
    r = d["rotor"]
    p = next(row for row in d["against_wind_speed"] if v(row["wind_speed"]) == speed)
    power, coefficient, turns = texts(speed)
    small = size("small")
    head = small * 6.2
    fig = Figure(head + 100.0 + small * 2.4 + 84.0 + small * 2.0,
                 T("One power curve, three regions: below rated the rotor follows the wind, above it the blades let the surplus go",
                   "一条功率曲线，三个区段：额定风速以下风轮跟着风走，以上叶片放掉多余的功率"),
                 T("Above: power at the DC bus in kW against wind speed. Below: power coefficient against tip-speed ratio, with the operating point",
                   "上：直流母线处的功率（kW）随风速的变化。下：风能利用系数随叶尖速比的变化，以及工作点"),
                 T(f"Two plots. Above, the power curve: zero below {v(r['cut_in']):.0f} metres per second, rising with the cube of the wind speed to "
                   f"{kw(v(r['rated_power']), 0)} at {v(r['rated_wind_speed']):.1f} metres per second, level up to {v(r['cut_out']):.0f} metres per second and zero beyond. "
                   "Below, the curve of the power coefficient against the tip-speed ratio, with one maximum at a ratio of seven. A dot marks "
                   "the operating point in each plot.",
                   f"两幅图。上图是功率曲线：风速低于 {v(r['cut_in']):.0f} 米每秒时为零，随风速的三次方上升，在 {v(r['rated_wind_speed']):.1f} 米每秒达到 "
                   f"{kw(v(r['rated_power']), 0)}，保持到 {v(r['cut_out']):.0f} 米每秒，再往上为零。下图是风能利用系数随叶尖速比变化的曲线，"
                   "在叶尖速比为 7 处有一个极大值。两幅图中各有一个圆点表示工作点。"), fixed=True)
    fig.text(6.0, small * 1.0, T(f"Wind of {speed:.0f} m/s", f"风速 {speed:.0f} m/s"), "s")
    fig.text(6.0, small * 2.3, T(REGION[p["region"]][0], REGION[p["region"]][1]), "s")
    fig.text(6.0, small * 3.6, T(f"power at the DC bus {power}, rotor at {turns}", f"直流母线处功率 {power}，风轮转速 {turns}"), "s")
    fig.text(6.0, small * 4.9, T(f"power coefficient {coefficient}", f"风能利用系数 {coefficient}"), "s")
    top = Plot(fig, 40, head, 380, 100.0, (0.0, 24.0), (0.0, 6.0))
    top.band(v(r["rated_wind_speed"]), v(r["cut_out"]), "t1")
    top.grid([2.0, 4.0, 6.0], ["2", "4", unit("6", "kW")])
    top.xaxis()
    curve = [(x, plant.wind_power(x) / 1e3) for x in grid()]
    edges = [(plant.CUT_IN - 1e-6, 0.0), (plant.CUT_OUT + 1e-6, 0.0)]
    top.curve(sorted(curve + edges), WIND + " thick")
    top.marker(speed, v(p["power_at_the_dc_bus"]) / 1e3, "s2f")
    top.xticks([0.0, 4.0, 8.0, 12.0, 16.0, 20.0], ["0", "4", "8", "12", "16", "20 m/s"])
    low = Plot(fig, 40, head + 100.0 + small * 2.4, 380, 84.0, (0.0, 14.0), (0.0, 0.5))
    low.grid([0.1, 0.2, 0.3, 0.4, 0.5], ["0.1", "0.2", "0.3", "0.4", "0.5"])
    low.xaxis()
    low.curve([(0.1 * k, plant.power_coefficient(0.1 * k)) for k in range(0, 141)], "sec thick")
    if v(p["tip_speed_ratio"]) > 0.0:
        low.marker(v(p["tip_speed_ratio"]), v(p["power_coefficient"]), "s2f")
    low.xticks([0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 14.0], ["0", "2", "4", "6", "8", "10", "12", "14"])
    fig.cursor = small * 0.4
    fig.legend([("line", WIND, T("power curve", "功率曲线")), ("box", "t1", T("blades pitched", "叶片变桨")),
                ("line", "sec", T("what the blades could give, unpitched", "叶片不变桨时所能达到的系数")), ("dot", "s2f", T("operating point", "工作点"))])
    return fig


def curve_step(speed: float) -> dict:
    p = next(r for r in data()["against_wind_speed"] if v(r["wind_speed"]) == speed)
    power, coefficient, turns = texts(speed)
    return {
        "number": speed,
        "value": both(lambda: f"{speed:.0f} m/s"),
        "alt": both(lambda: T(f"In a wind of {speed:.0f} m/s the turbine is in the region {REGION[p['region']][0]}. It delivers {power} to the DC bus, "
                              f"its rotor turns at {turns} and its power coefficient is {coefficient}.",
                              f"风速为 {speed:.0f} m/s 时，风力机处于区段“{REGION[p['region']][1]}”。它向直流母线送出 {power}，风轮转速 {turns}，风能利用系数 {coefficient}。")),
        "readouts": [
            {"label": both(lambda: T("Power at the DC bus", "直流母线处的功率")), "value": both(lambda: power)},
            {"label": both(lambda: T("Rotor speed", "风轮转速")), "value": both(lambda: turns)},
            {"label": both(lambda: T("Power coefficient", "风能利用系数")), "value": both(lambda: coefficient)},
        ],
    }


def fig_speed() -> Figure:
    d = data()
    fixed, annual = d["fixed_speed"], d["year"]["fixed_speed"]
    fig = Figure(214, T("A rotor held at one speed is right at one wind only; a rotor that follows the wind is right at all of them",
                        "转速固定的风轮只在一种风速下合适；跟着风走的风轮在所有风速下都合适"),
                 T(f"Power at the DC bus in kW against wind speed: rotor speed variable, and held at {v(fixed['rotor_speed']):.0f} rpm",
                   f"直流母线处的功率（kW）随风速的变化：转速可变，以及转速保持在 {v(fixed['rotor_speed']):.0f} rpm"),
                 T(f"Two curves of power against wind speed up to rated. The curve for variable speed lies above the curve for the fixed speed "
                   f"everywhere below the rated wind speed, where the two meet. Over the year of the site the fixed speed delivers "
                   f"{100 * v(annual['share_of_the_variable_speed_energy']):.1f} per cent of the energy.",
                   f"额定风速以下功率随风速变化的两条曲线。在额定风速以下，变速的曲线处处高于定速的曲线，两者在额定风速处相交。"
                   f"按场址一年的风计算，定速只能得到 {100 * v(annual['share_of_the_variable_speed_energy']):.1f} % 的能量。"))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, 12.0), (0.0, 5.5))
    plot.grid([1.0, 2.0, 3.0, 4.0, 5.0], ["1", "2", "3", "4", unit("5", "kW")])
    plot.xaxis()
    xs = [x for x in grid(12.0) if x >= plant.CUT_IN]
    plot.curve([(x, lab.fixed_speed_power(x) / 1e3) for x in xs], "s2 thick")
    plot.curve([(x, plant.wind_power(x) / 1e3) for x in xs], WIND + " thick")
    plot.xticks([0.0, 3.0, 6.0, 9.0, 12.0], ["0", "3", "6", "9", "12 m/s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", WIND, T("variable speed", "变速")), ("line", "s2", T(f"fixed at {v(fixed['rotor_speed']):.0f} rpm", f"固定在 {v(fixed['rotor_speed']):.0f} rpm"))])
    return fig


def fig_regions() -> Figure:
    r = data()["rotor"]
    fig = Figure(246, T("Up to rated wind the rotor speeds up with the wind; beyond it the speed is held and the power coefficient falls",
                        "额定风速以下，风轮转速随风速上升；超过之后转速保持不变，风能利用系数下降"),
                 T("Rotor speed in rpm and power coefficient against wind speed", "风轮转速（rpm）和风能利用系数随风速的变化"),
                 T(f"Two plots against wind speed. Above, the rotor speed: zero below cut-in, rising in a straight line to {v(r['rated_rotor_speed']):.0f} "
                   f"revolutions per minute at the rated wind speed, level up to cut-out. Below, the power coefficient: level at "
                   f"{v(r['largest_power_coefficient']):.2f} up to the rated wind speed, then falling steeply.",
                   f"两幅随风速变化的图。上图是风轮转速：切入风速以下为零，沿直线上升，到额定风速时为 {v(r['rated_rotor_speed']):.0f} 转每分，保持到切出风速。"
                   f"下图是风能利用系数：额定风速以下保持在 {v(r['largest_power_coefficient']):.2f}，随后陡降。"))
    rows = [lab.point(x) for x in grid() if x > 0.0]
    top = Plot(fig, 40, 14, 380, 86, (0.0, 24.0), (0.0, 400.0))
    top.band(v(r["rated_wind_speed"]), v(r["cut_out"]), "t1")
    top.grid([100.0, 200.0, 300.0, 400.0], ["100", "200", "300", unit("400", "rpm")])
    top.xaxis()
    top.curve([(v(p["wind_speed"]), v(p["rotor_speed"])) for p in rows], WIND + " thick")
    low = Plot(fig, 40, 14 + 86 + 18, 380, 86, (0.0, 24.0), (0.0, 0.5))
    low.band(v(r["rated_wind_speed"]), v(r["cut_out"]), "t1")
    low.grid([0.1, 0.2, 0.3, 0.4, 0.5], ["0.1", "0.2", "0.3", "0.4", "0.5"])
    low.xaxis()
    low.curve([(v(p["wind_speed"]), v(p["power_coefficient"])) for p in rows], "s2 thick")
    low.xticks([0.0, 4.0, 8.0, 12.0, 16.0, 20.0], ["0", "4", "8", "12", "16", "20 m/s"])
    fig.cursor = size("small") * 1.6
    fig.legend([("line", WIND, T("rotor speed", "风轮转速")), ("line", "s2", T("power coefficient", "风能利用系数")),
                ("box", "t1", T("rated power: blades pitched", "额定功率：叶片变桨"))])
    return fig


def fig_year() -> Figure:
    y = data()["year"]
    hours = lab.HOURS_OF_A_YEAR
    fig = Figure(246, T("Most hours bring little wind, and most of the energy comes from the fewer hours of strong wind",
                        "大部分时间风都不大，而大部分能量来自为数不多的大风时段"),
                 T("Above: hours of the year at each wind speed, per m/s. Below: energy of the year from each wind speed, in kWh per m/s",
                   "上：一年中各风速出现的小时数（每 m/s）。下：一年中各风速贡献的能量，单位 kWh 每 m/s"),
                 T(f"Two plots against wind speed. Above, the distribution of the wind: a hump with its top near five metres per second and a "
                   f"long tail. Below, the energy the turbine delivers from each wind speed: a hump with its top near nine metres per second. "
                   f"The mean wind speed is {v(y['mean_wind_speed']):.0f} metres per second and the capacity factor {100 * v(y['capacity_factor']):.1f} per cent.",
                   f"两幅随风速变化的图。上图是风速分布：峰值在约 5 米每秒处，带一条长尾。下图是风力机在各风速下送出的能量：峰值在约 9 米每秒处。"
                   f"平均风速为 {v(y['mean_wind_speed']):.0f} 米每秒，容量系数为 {100 * v(y['capacity_factor']):.1f} %。"))
    top = Plot(fig, 40, 14, 380, 86, (0.0, 24.0), (0.0, 1200.0))
    top.grid([400.0, 800.0, 1200.0], ["400", "800", unit("1200", "h")])
    top.xaxis()
    density = [(x, lab.density(x) * hours) for x in grid()]
    top.area(density, "t1")
    top.curve(density, WIND + " thick")
    fig.line(top.px(v(y["mean_wind_speed"])), top.y, top.px(v(y["mean_wind_speed"])), top.y + top.h, "sec dash")
    low = Plot(fig, 40, 14 + 86 + 18, 380, 86, (0.0, 24.0), (0.0, 1500.0))
    low.grid([500.0, 1000.0, 1500.0], ["500", "1000", unit("1500", "kWh")])
    low.xaxis()
    energy = [(x, lab.density(x) * hours * plant.wind_power(x) / 1e3) for x in grid()]
    low.area(energy, "t2")
    low.curve(sorted(energy + [(plant.CUT_IN - 1e-6, 0.0), (plant.CUT_OUT + 1e-6, 0.0)]), "s2 thick")
    fig.line(low.px(v(y["mean_wind_speed"])), low.y, low.px(v(y["mean_wind_speed"])), low.y + low.h, "sec dash")
    low.xticks([0.0, 4.0, 8.0, 12.0, 16.0, 20.0], ["0", "4", "8", "12", "16", "20 m/s"])
    fig.cursor = size("small") * 1.6
    fig.legend([("line", WIND, T("hours", "小时数")), ("line", "s2", T("energy", "能量")), ("dash", "sec", T("mean wind speed", "平均风速"))])
    return fig


FIGURES = {"re09-curve": fig_curve, "re09-wind": fig_wind, "re09-speed": fig_speed, "re09-regions": fig_regions, "re09-year": fig_year}

INTERACTIVE = {
    "re09-curve": {"parameter": {"id": "wind-speed", "kind": "range", "label": lambda: T("Wind speed", "风速")},
                   "steps": lab.SPEEDS, "default": 8.0, "frame": fig_curve, "describe": curve_step},
}
