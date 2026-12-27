"""Figures of the lesson solar-resource-and-array-yield, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools
import math

import plant_design as plant  # noqa: E402
import re_array_yield as lab  # noqa: E402
from figure_tools import Figure, Plot, size, T, both, v, unit
from _plant import PV, kw, kwh, synthetic, day_plot

OUT = "assets/renewable-energy/solar-photovoltaics"
PREFIX = "re04-"


@functools.lru_cache(maxsize=None)
def data(share: float = 1.0) -> dict:
    return lab.analyse(cloud_share=share)


def closed(values: list[float]) -> list[tuple[float, float]]:
    """A series of the day as points, closed at 24 h with its first sample."""
    return list(zip(plant.hours() + [24.0], values + [values[0]]))


def fig_yield() -> Figure:
    y = data()["yield"]
    rows = [(T("at the rating, for the sun of the day", "按额定功率和全天日照计算"), v(y["at_the_rating"])),
            (T("with cells at 25 °C", "电池片保持 25 °C 时"), v(y["with_cells_at_25_degc"])),
            (T("at the array terminals, cells warm", "阵列端子处（电池片发热）"), v(y["at_the_array_terminals"])),
            (T("at the DC bus, after the converter", "直流母线处（经过变换器）"), v(y["at_the_dc_bus"])),
            (T("at the network, after the inverter", "电网处（经过逆变器）"), v(y["at_the_network"]))]
    small = size("small")
    row = small * 2.9
    fig = Figure(len(rows) * row + 10.0,
                 T("From the sun of the day to the energy delivered: warm cells take the most", "从全天日照到送出的能量：电池片发热损失最多"),
                 T(f"Energy of the array on the {synthetic()}, in kWh", f"{synthetic()}中阵列的能量，单位 kWh"),
                 T("Five horizontal bars that shrink from top to bottom: " + "; ".join(f"{name}, {kwh(value)}" for name, value in rows) + ".",
                   "五根自上而下逐渐缩短的水平条：" + "；".join(f"{name}，{kwh(value)}" for name, value in rows) + "。"))
    left, full, top = 8.0, 330.0, rows[0][1]
    y0 = 4.0
    for k, (name, value) in enumerate(rows):
        fig.text(left, y0 + small * 0.95, name, "s secf")
        fig.add(f'<rect x="{left:g}" y="{y0 + small * 1.3:.2f}" width="{full * value / top:.2f}" height="{small * 0.9:.2f}" rx="1.5" class="{PV if k == 3 else "s4"}f" style="stroke:none"/>')
        fig.see(y0 + small * 2.2)
        fig.text(left + full * value / top + 6.0, y0 + small * 2.1, kwh(value), "s num")
        y0 += row
    return fig


def fig_angle() -> Figure:
    rows = data()["angle_of_incidence"]
    fig = Figure(206, T("A plane turned away from the sun receives less: the share falls with the cosine of the angle",
                        "偏离太阳的平面接收得更少：份额随入射角的余弦下降"),
                 T("Share of a direct beam that a plane receives, in %, against the angle between the beam and the normal of the plane",
                   "平面接收到的直射光的份额（%）随光线与平面法线夹角的变化"),
                 T("A curve that starts at 100 per cent at an angle of zero, falls slowly at first and then faster, and reaches zero at 90 degrees. "
                   + " ".join(f"At {v(r['angle']):.0f} degrees: {100 * v(r['share_of_the_beam']):.1f} per cent." for r in rows if v(r["angle"]) in (30.0, 60.0)),
                   "一条曲线：入射角为零时是 100 %，起初下降缓慢，然后加快，到 90 度时为零。"
                   + "".join(f"{v(r['angle']):.0f} 度时为 {100 * v(r['share_of_the_beam']):.1f} %。" for r in rows if v(r["angle"]) in (30.0, 60.0))))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, 90.0), (0.0, 110.0))
    plot.grid([25.0, 50.0, 75.0, 100.0], ["25", "50", "75", unit("100", "%")])
    plot.xaxis()
    plot.curve([(a, 100.0 * math.cos(math.radians(a))) for a in range(0, 91)], PV + " thick")
    for r in rows:
        angle, share = v(r["angle"]), 100.0 * v(r["share_of_the_beam"])
        if angle in (30.0, 60.0):
            plot.marker(angle, share, PV + "f")
            plot.label(angle, share, f"{share:.1f} %", "start", dx=8.0, dy=-4.0)
    plot.xticks([0.0, 30.0, 60.0, 90.0], ["0", "30", "60", "90°"])
    return fig


def fig_sun() -> Figure:
    d = data()
    y = d["yield"]
    hours, peak = v(y["peak_sun_hours"]), lab.STC_G
    fig = Figure(206, T("Peak-sun hours: the day's sun as hours of standard irradiance", "峰值日照小时数：把全天的日照折算成标准辐照度下的小时数"),
                 T(f"Irradiance in the plane of the array in W/m² over the {synthetic()}; the rectangle stands at 1000 W/m²",
                   f"{synthetic()}中阵列平面上的辐照度，单位 W/m²；矩形的高度是 1000 W/m²"),
                 T(f"A plot over 24 hours. The irradiance rises from zero at six, reaches 1000 watts per square metre at noon and is back at zero at "
                   f"eighteen. A rectangle {hours:.2f} hours wide at 1000 watts per square metre has the same area as the curve, "
                   f"{v(y['irradiation']) / 1e3:.2f} kilowatt-hours per square metre.",
                   f"一幅 24 小时的图。辐照度 6 时从零上升，正午达到 1000 瓦每平方米，18 时回到零。一个高 1000 瓦每平方米、宽 {hours:.2f} 小时的矩形，"
                   f"面积与曲线下的面积相等，为 {v(y['irradiation']) / 1e3:.2f} 千瓦时每平方米。"))
    plot = day_plot(fig, 16.0, 150.0, 1100.0, [250.0, 500.0, 750.0, 1000.0], "")
    x0 = plot.px(12.0 - hours / 2.0)
    fig.rect(x0, plot.py(peak), plot.px(12.0 + hours / 2.0) - x0, plot.py(0.0) - plot.py(peak), "accent f")
    series = closed([v(x) for x in d["series"]["irradiance"]])
    plot.area(series, "t2")
    plot.curve(series, PV + " thick")
    fig.text(plot.x + 4.0, plot.y + size("small") * 0.4, f"{v(y['irradiation']) / 1e3:.2f} kWh/m² = 1000 W/m² × {hours:.2f} h", "s")
    return fig


def fig_temperature() -> Figure:
    d = data()
    w = d["warmest_cell"]
    fig = Figure(206, T("In the sun the cells run far warmer than the air, and warm cells give less", "在阳光下电池片比空气热得多，而电池片越热输出越少"),
                 T(f"Ambient and cell temperature in °C over the {synthetic()}; the cell is {v(d['array']['cell_rise']):.0f} K warmer per 1000 W/m²",
                   f"{synthetic()}中的环境温度和电池片温度，单位 °C；每 1000 W/m² 电池片升温 {v(d['array']['cell_rise']):.0f} K"),
                 T(f"A plot over 24 hours with two curves. The ambient temperature swings gently between 8 and 22 degrees. The cell temperature "
                   f"equals it at night and rises far above it by day, to {v(w['cell_temperature']):.1f} degrees at {v(w['hour']):g} hours.",
                   f"一幅 24 小时的图，有两条曲线。环境温度在 8 度和 22 度之间缓慢变化。电池片温度夜里与它相同，白天远高于它，"
                   f"在 {v(w['hour']):g} 时达到 {v(w['cell_temperature']):.1f} 度。"))
    plot = day_plot(fig, 16.0, 150.0, 60.0, [10.0, 20.0, 30.0, 40.0, 50.0, 60.0], "°C")
    plot.curve(closed([v(x) for x in d["series"]["ambient"]]), "s1")
    plot.curve(closed([v(x) for x in d["series"]["cell_temperature"]]), PV + " thick")
    plot.marker(v(w["hour"]), v(w["cell_temperature"]), PV + "f")
    plot.label(v(w["hour"]), v(w["cell_temperature"]), f"{v(w['cell_temperature']):.1f} °C", "start", dx=8.0, dy=-3.0)
    fig.cursor = size("small") * 2.0
    fig.legend([("line", PV, T("cell", "电池片")), ("line", "s1", T("ambient", "环境"))])
    return fig


def texts(share: float) -> tuple[str, str, str]:
    y = data(share)["yield"]
    return kwh(v(y["at_the_dc_bus"])), f"{v(y['irradiation']) / 1e3:.2f} kWh/m²", f"{v(y['performance_ratio']):.3f}"


def fig_cloud(share: float = 1.0) -> Figure:
    d = data(share)
    energy, sun, ratio = texts(share)
    small = size("small")
    rated = v(d["array"]["rated_power"])
    fig = Figure(small * 4.9 + 150.0 + small * 2.0,
                 T("The energy of the day follows the irradiance; the ratio between the two hardly moves", "全天的能量跟着辐照度走；两者之比几乎不变"),
                 T(f"Power of the array at the DC bus in kW over the {synthetic()}, with a cloud from {v(d['inputs']['cloud_from']):g} h to {v(d['inputs']['cloud_to']):g} h",
                   f"{synthetic()}中阵列在直流母线处的功率，单位 kW；{v(d['inputs']['cloud_from']):g} 时到 {v(d['inputs']['cloud_to']):g} 时有云"),
                 T("A plot over 24 hours. A dashed curve shows what the rating would give for the irradiance; the solid curve below it is the "
                   "power at the DC bus. Between thirteen and half past fourteen both drop to the share of the irradiance that the cloud lets through.",
                   "一幅 24 小时的图。虚线表示按额定功率和辐照度应得的功率；它下方的实线是直流母线处的功率。13 时到 14 时半之间，"
                   "两条线都降到云透过的辐照度份额。"), fixed=True)
    fig.text(6.0, small * 1.0, T(f"The cloud lets {100 * share:.0f} % through", f"云透过 {100 * share:.0f} % 的辐照度") if share < 1.0 else T("No cloud: 100 % gets through", "没有云：辐照度 100 % 透过"), "s")
    fig.text(6.0, small * 2.3, T(f"sun {sun}, energy at the DC bus {energy}", f"日照 {sun}，直流母线处的能量 {energy}"), "s")
    fig.text(6.0, small * 3.6, T(f"performance ratio {ratio}", f"性能比 {ratio}"), "s")
    plot = day_plot(fig, small * 4.9, 150.0, 10.0, [2.0, 4.0, 6.0, 8.0, 10.0])
    plot.band(v(d["inputs"]["cloud_from"]), v(d["inputs"]["cloud_to"]))
    # Between two samples the edges of the cloud pass in seconds: each edge is drawn where it is, from two more points.
    edge = plant.CLOUD_EDGE / 3600.0
    extra = [(hour,) + lab.at(hour, share) for hour in (plant.CLOUD[0] + edge, plant.CLOUD[1] + edge)]
    sun = sorted(closed([v(x) for x in d["series"]["irradiance"]]) + [(row[0], row[1]) for row in extra])
    bus = sorted(closed([v(x) for x in d["series"]["bus_power"]]) + [(row[0], row[4] * plant.PV_CONVERTER_EFFICIENCY) for row in extra])
    plot.curve([(t, rated * x / lab.STC_G / 1e3) for t, x in sun], "sec dash")
    series = [(t, x / 1e3) for t, x in bus]
    plot.area(series, "t2")
    plot.curve(series, PV + " thick")
    fig.cursor = small * 0.4
    fig.legend([("line", PV, T("at the DC bus", "直流母线处")), ("dash", "sec", T("at the rating", "按额定功率")),
                ("box", "accent", T("hours of the cloud", "云的时段"))])
    return fig


def cloud_step(share: float) -> dict:
    energy, sun, ratio = texts(share)
    return {
        "number": round(100 * share),
        "value": both(lambda: f"{100 * share:.0f} %"),
        "alt": both(lambda: T(f"With a cloud that lets {100 * share:.0f} % of the irradiance through, the day brings {sun} and the array delivers "
                              f"{energy} to the DC bus, a performance ratio of {ratio}.",
                              f"云透过 {100 * share:.0f} % 的辐照度时，全天日照为 {sun}，阵列向直流母线送出 {energy}，性能比为 {ratio}。")),
        "readouts": [
            {"label": both(lambda: T("Sun of the day", "全天日照")), "value": both(lambda: sun)},
            {"label": both(lambda: T("Energy at the DC bus", "直流母线处的能量")), "value": both(lambda: energy)},
            {"label": both(lambda: T("Performance ratio", "性能比")), "value": both(lambda: ratio)},
        ],
    }


FIGURES = {"re04-yield": fig_yield, "re04-angle": fig_angle, "re04-sun": fig_sun, "re04-temperature": fig_temperature, "re04-cloud": fig_cloud}

INTERACTIVE = {
    "re04-cloud": {"parameter": {"id": "cloud-share", "kind": "range", "label": lambda: T("Share of the irradiance the cloud lets through", "云透过的辐照度份额")},
                   "steps": lab.SHARES, "default": 1.0, "frame": fig_cloud, "describe": cloud_step},
}
