"""Figures of the lesson variability-ramps-and-smoothing, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import plant_design as plant  # noqa: E402
import re_ramps_smoothing as lab  # noqa: E402
from figure_tools import Figure, Plot, size, T, both, v, unit
from _plant import BATTERY, PV, kw, kwh, synthetic, day_plot

OUT = "assets/renewable-energy/grid-integration-and-systems"
PREFIX = "re12-"


@functools.lru_cache(maxsize=None)
def data(limit: float = plant.RAMP_LIMIT) -> dict:
    return lab.analyse(ramp_limit=limit)


def wh(value: float) -> str:
    return f"{value:.0f} Wh"


def percent(share: float) -> str:
    return f"{100 * share:.0f} %"


def edge_plot(fig: Figure, y: float, height: float, rows: list[dict], top: float) -> Plot:
    plot = Plot(fig, 40, y, 380, height, (-60.0, 600.0), (0.0, top))
    plot.band(0.0, lab.EDGE)
    plot.grid([2.0, 4.0, 6.0, 8.0], ["2", "4", "6", unit("8", "kW")])
    plot.xaxis()
    array = [(v(r["time"]), v(r["array"]) / 1e3) for r in rows]
    output = [(v(r["time"]), v(r["output"]) / 1e3) for r in rows]
    fig.add('<polygon points="' + " ".join(f"{plot.px(t):.2f},{plot.py(x):.2f}" for t, x in output + array[::-1]) + '" class="t1" style="stroke:none"/>')
    plot.curve(array, PV + " thick")
    plot.curve(output, "ink")
    plot.xticks([0.0, 120.0, 240.0, 360.0, 480.0, 600.0], ["0", "120", "240", "360", "480", "600 s"])
    return plot


def texts(limit: float) -> tuple[str, str, str]:
    s = data(limit)["smoothing"]["coming"]
    return kw(v(s["battery_peak_power"])), wh(v(s["battery_energy"])), f"{v(s['time_until_the_output_meets_the_array']):.0f} s"


def fig_cloud(limit: float = plant.RAMP_LIMIT) -> Figure:
    d = data(limit)
    power, energy, time = texts(limit)
    small = size("small")
    head = small * 4.9
    fig = Figure(head + 150.0 + small * 2.0,
                 T("The cloud takes the array away in seconds; the battery lets the plant follow in minutes",
                   "云在几秒内带走阵列的功率；电池让电站用几分钟慢慢跟上"),
                 T(f"Power in kW at the DC bus while the cloud of the {synthetic()} comes: the array, and the output held to a ramp limit",
                   f"{synthetic()}中云到来时直流母线处的功率（kW）：阵列的功率，以及限制爬坡率后的输出"),
                 T("A plot of power against time over ten minutes. The array falls steeply within thirty seconds and stays low. The output of "
                   "the plant leaves the same level in a straight falling line and meets the array later. The area between the two is the "
                   "energy the battery supplies.",
                   "一幅十分钟内功率随时间变化的图。阵列的功率在三十秒内陡降，然后保持在低位。电站的输出从同一水平沿直线下降，稍后与阵列的功率相遇。"
                   "两者之间的面积就是电池提供的能量。"), fixed=True)
    fig.text(6.0, small * 1.0, T(f"Ramp limit {percent(limit)} of the rating per minute", f"爬坡率限值：每分钟额定功率的 {percent(limit)}"), "s")
    fig.text(6.0, small * 2.3, T(f"battery: up to {power}, {energy}", f"电池：最大 {power}，{energy}"), "s")
    fig.text(6.0, small * 3.6, T(f"the output meets the array after {time}", f"{time} 后输出与阵列功率相遇"), "s")
    edge_plot(fig, head, 150.0, d["smoothing"]["trace_coming"], 8.5)
    fig.cursor = small * 0.4
    fig.legend([("line", PV, T("array", "阵列")), ("line", "ink", T("output of the plant", "电站输出")), ("box", "t1", T("from the battery", "由电池提供")),
                ("box", "accent", T("edge of the cloud", "云的边缘"))])
    return fig


def cloud_step(limit: float) -> dict:
    power, energy, time = texts(limit)
    return {
        "number": round(100 * limit),
        "value": both(lambda: T(f"{percent(limit)} per minute", f"每分钟 {percent(limit)}")),
        "alt": both(lambda: T(f"With a ramp limit of {percent(limit)} of the inverter rating per minute the battery supplies up to {power} and {energy} "
                              f"while the cloud comes, and the output meets the array after {time}.",
                              f"爬坡率限值为每分钟逆变器额定功率的 {percent(limit)} 时，云到来的过程中电池最多提供 {power}、共 {energy}，{time} 后输出与阵列功率相遇。")),
        "readouts": [
            {"label": both(lambda: T("Battery power, at most", "电池最大功率")), "value": both(lambda: power)},
            {"label": both(lambda: T("Battery energy", "电池能量")), "value": both(lambda: energy)},
            {"label": both(lambda: T("Output meets the array after", "输出与阵列功率相遇所需时间")), "value": both(lambda: time)},
        ],
    }


def bars(fig: Figure, rows: list[tuple[str, float, str, str]], top: float) -> None:
    small = size("small")
    y0 = 4.0
    for name, value, text, cls in rows:
        fig.text(8.0, y0 + small * 0.95, name, "s secf")
        fig.add(f'<rect x="8" y="{y0 + small * 1.3:.2f}" width="{max(330.0 * value / top, 0.6):.2f}" height="{small * 0.9:.2f}" rx="1.5" class="{cls}f" style="stroke:none"/>')
        fig.see(y0 + small * 2.2)
        fig.text(8.0 + 330.0 * value / top + 6.0, y0 + small * 2.1, text, "s num")
        y0 += small * 2.9


def fig_window() -> Figure:
    d = data()
    rows = [(T(f"over {v(r['window']):.0f} s", f"{v(r['window']):.0f} s 的窗口") if v(r["window"]) < 60.0 else
             T(f"over {v(r['window']) / 60:.0f} min", f"{v(r['window']) / 60:.0f} min 的窗口"),
             100 * v(r["ramp_over_the_inverter_rating"]), f"{100 * v(r['ramp_over_the_inverter_rating']):.1f} %", PV) for r in d["ramp_against_the_window"]]
    rows.append((T("the ramp limit of the plant", "电站的爬坡率限值"), 100 * v(d["inputs"]["ramp_limit"]), f"{100 * v(d['inputs']['ramp_limit']):.1f} %", "sec"))
    fig = Figure(len(rows) * size("small") * 2.9 + 10.0,
                 T("How steep a ramp is depends on the window it is measured over", "爬坡有多陡，取决于用多长的窗口去量"),
                 T("Largest ramp of the array through the cloud, in % of the inverter rating per minute, over windows of different length",
                   "云经过时阵列的最大爬坡率（每分钟占逆变器额定功率的百分比），用不同长度的窗口测量"),
                 T("Five horizontal bars: " + "; ".join(f"{name}, {text} per minute" for name, _, text, _ in rows) + ".",
                   "五根水平条：" + "；".join(f"{name}，每分钟 {text}" for name, _, text, _ in rows) + "。"))
    bars(fig, rows, 100.0)
    return fig


def fig_going() -> Figure:
    d = data()
    s, c = d["smoothing"]["going"], d["curtailment"]
    fig = Figure(214, T("When the cloud goes, the surplus can be stored or left unharvested; when it comes, only a store helps",
                        "云离开时，多余的功率可以存起来，也可以不收取；云到来时，只有储能帮得上忙"),
                 T(f"Power in kW at the DC bus while the cloud of the {synthetic()} goes: the array, and the output held to the ramp limit",
                   f"{synthetic()}中云离开时直流母线处的功率（kW）：阵列的功率，以及限制爬坡率后的输出"),
                 T(f"A plot of power against time over ten minutes. The array rises steeply within thirty seconds. The output rises in a straight "
                   f"line and meets it after {v(s['time_until_the_output_meets_the_array']):.0f} seconds. The area between them, {wh(v(s['battery_energy']))}, "
                   f"is what the battery takes, or what is not harvested if the array is held back instead.",
                   f"一幅十分钟内功率随时间变化的图。阵列的功率在三十秒内陡升。输出沿直线上升，{v(s['time_until_the_output_meets_the_array']):.0f} 秒后与它相遇。"
                   f"两者之间的面积为 {wh(v(s['battery_energy']))}：要么由电池吸收，要么在限制阵列出力时不被收取。"))
    plot = edge_plot(fig, 14.0, 150.0, d["smoothing"]["trace_going"], 8.5)
    plot.label(200.0, 3.2, wh(v(c["energy_not_harvested_at_the_going_edge"])), "start")
    fig.cursor = size("small") * 0.8
    fig.legend([("line", PV, T("array", "阵列")), ("line", "ink", T("output of the plant", "电站输出")),
                ("box", "t1", T("stored, or not harvested", "存入电池，或不收取")), ("box", "accent", T("edge of the cloud", "云的边缘"))])
    return fig


def fig_need() -> Figure:
    rows = data()["against_ramp_limit"]
    fig = Figure(246, T("A tighter ramp limit asks for little more power but for far more energy", "爬坡率限值越严，所需功率增加不多，所需能量却多得多"),
                 T("Battery power in kW and battery energy in Wh that the coming cloud asks for, against the allowed ramp in % of the rating per minute",
                   "云到来时所需的电池功率（kW）和电池能量（Wh），随允许爬坡率（每分钟占额定功率的百分比）的变化"),
                 T("Two plots against the allowed ramp from 5 to 100 per cent per minute. Above, the battery power falls in a straight line from "
                   f"{kw(v(rows[0]['coming']['battery_peak_power']))} to nearly zero. Below, the battery energy falls steeply at first, from "
                   f"{wh(v(rows[0]['coming']['battery_energy']))} at 5 per cent to {wh(v(rows[1]['coming']['battery_energy']))} at 10 per cent, and then ever more slowly.",
                   f"两幅随允许爬坡率（每分钟 5 % 到 100 %）变化的图。上图中电池功率沿直线从 {kw(v(rows[0]['coming']['battery_peak_power']))} 降到接近零。"
                   f"下图中电池能量起初下降很快，从 5 % 时的 {wh(v(rows[0]['coming']['battery_energy']))} 降到 10 % 时的 {wh(v(rows[1]['coming']['battery_energy']))}，随后越来越慢。"))
    xs = [100 * v(r["ramp_limit"]) for r in rows]
    top = Plot(fig, 40, 14, 380, 86, (0.0, 105.0), (0.0, 5.0))
    top.grid([1.0, 2.0, 3.0, 4.0, 5.0], ["1", "2", "3", "4", unit("5", "kW")])
    top.xaxis()
    top.curve(list(zip(xs, [v(r["coming"]["battery_peak_power"]) / 1e3 for r in rows])), BATTERY + " thick")
    low = Plot(fig, 40, 14 + 86 + 18, 380, 86, (0.0, 105.0), (0.0, 400.0))
    low.grid([100.0, 200.0, 300.0, 400.0], ["100", "200", "300", unit("400", "Wh")])
    low.xaxis()
    low.curve(list(zip(xs, [v(r["coming"]["battery_energy"]) for r in rows])), "s1 thick")
    for x, r in zip(xs, rows):
        top.marker(x, v(r["coming"]["battery_peak_power"]) / 1e3, BATTERY + "f")
        low.marker(x, v(r["coming"]["battery_energy"]), "s1f")
    low.xticks([5.0, 20.0, 40.0, 60.0, 80.0, 100.0], ["5", "20", "40", "60", "80", "100 %"])
    fig.cursor = size("small") * 1.6
    fig.legend([("line", BATTERY, T("battery power", "电池功率")), ("line", "s1", T("battery energy", "电池能量"))])
    return fig


def fig_headroom() -> Figure:
    h = data()["headroom"]
    day = plant.day()
    time = day["hour"] + [24.0]
    full = [x / 1e3 for x in day["pv_power"]] + [0.0]
    held = [max(x - v(h["held_back"]) / 1e3, 0.0) for x in full]
    fig = Figure(206, T("Headroom is power held back all day so that the plant can also go up", "备用就是全天压着不发的功率，为的是电站也能向上调"),
                 T(f"Power of the array at the DC bus in kW over the {synthetic()}: what it could give, and held {kw(v(h['held_back']), 0)} below that",
                   f"{synthetic()}中阵列在直流母线处的功率（kW）：能发出的功率，以及压低 {kw(v(h['held_back']), 0)} 之后的功率"),
                 T(f"A plot over 24 hours with two curves of the same shape, the lower one {kw(v(h['held_back']), 0)} under the upper one. The band between "
                   f"them is the headroom; over the day it holds {kwh(v(h['energy_given_up']))} of the {kwh(v(h['energy_of_the_day']))} that the array could give.",
                   f"一幅 24 小时的图，两条形状相同的曲线，下面一条比上面一条低 {kw(v(h['held_back']), 0)}。两者之间的带状区域就是备用；"
                   f"全天里它占去阵列可发 {kwh(v(h['energy_of_the_day']))} 中的 {kwh(v(h['energy_given_up']))}。"))
    plot = day_plot(fig, 16.0, 150.0, 10.0, [2.0, 4.0, 6.0, 8.0, 10.0])
    fig.add('<polygon points="' + " ".join(f"{plot.px(t):.2f},{plot.py(x):.2f}" for t, x in list(zip(time, full)) + list(zip(time, held))[::-1]) + '" class="accent" style="stroke:none"/>')
    plot.curve(list(zip(time, full)), "sec dash")
    plot.curve(list(zip(time, held)), PV + " thick")
    fig.cursor = size("small") * 2.0
    fig.legend([("dash", "sec", T("what the array could give", "阵列能发出的功率")), ("line", PV, T("what it delivers", "实际送出的功率")),
                ("box", "accent", T(f"headroom, {kwh(v(h['energy_given_up']))}", f"备用，{kwh(v(h['energy_given_up']))}"))])
    return fig


FIGURES = {"re12-cloud": fig_cloud, "re12-window": fig_window, "re12-need": fig_need, "re12-going": fig_going, "re12-headroom": fig_headroom}

INTERACTIVE = {
    "re12-cloud": {"parameter": {"id": "ramp-limit", "kind": "range", "label": lambda: T("Allowed ramp", "允许的爬坡率")},
                   "steps": lab.RAMPS, "default": plant.RAMP_LIMIT, "frame": fig_cloud, "describe": cloud_step},
}
