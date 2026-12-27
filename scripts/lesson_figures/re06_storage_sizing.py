"""Figures of the lesson storage-technologies-and-sizing, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools
import math

import plant_design as plant  # noqa: E402
import re_storage_sizing as lab  # noqa: E402
from figure_tools import Figure, Plot, size, T, both, v, unit
from _plant import BATTERY, PV, kw, kwh, synthetic, day_plot

OUT = "assets/renewable-energy/energy-storage"
PREFIX = "re06-"


@functools.lru_cache(maxsize=None)
def data(power: float = lab.POWERS[-1]) -> dict:
    return lab.analyse(power=power)


def bars(fig: Figure, rows: list[tuple[str, float, str, str]], top: float, y0: float = 4.0, full: float = 330.0) -> float:
    """Horizontal bars with their names above and their values at the end: (name, value, text, class)."""
    small = size("small")
    for name, value, text, cls in rows:
        fig.text(8.0, y0 + small * 0.95, name, "s secf")
        fig.add(f'<rect x="8" y="{y0 + small * 1.3:.2f}" width="{max(full * value / top, 0.6):.2f}" height="{small * 0.9:.2f}" rx="1.5" class="{cls}f" style="stroke:none"/>')
        fig.see(y0 + small * 2.2)
        fig.text(8.0 + full * value / top + 6.0, y0 + small * 2.1, text, "s num")
        y0 += small * 2.9
    return y0


def fig_duty() -> Figure:
    duty = lab.duty()
    d = data()["duty"]
    series = list(zip(duty["series"]["hour"] + [24.0], [x / 1e3 for x in duty["series"]["net_power"]] + [duty["series"]["net_power"][0] / 1e3]))
    fig = Figure(226, T("What the store is asked to do: take the surplus of midday and give it back in the evening",
                        "储能要做的事：收下正午的富余，在傍晚还回来"),
                 T(f"Array plus turbine less load, in kW at the DC bus, over the {synthetic()}", f"{synthetic()}中阵列加风力机减负载的功率，单位 kW，在直流母线处"),
                 T(f"A plot over 24 hours of the net power at the DC bus. It is below zero in the night and the morning, above zero from about nine to "
                   f"sixteen with a peak of {kw(v(d['surplus']['peak_power']))}, and far below zero in the evening, down to minus {kw(v(d['deficit']['peak_power']))}. "
                   f"The area above zero is {kwh(v(d['surplus']['energy']))}, the area below it {kwh(v(d['deficit']['energy']))}.",
                   f"直流母线处净功率的 24 小时曲线。夜里和早晨低于零；约 9 时到 16 时高于零，峰值 {kw(v(d['surplus']['peak_power']))}；傍晚远低于零，"
                   f"最低到负 {kw(v(d['deficit']['peak_power']))}。零线以上的面积是 {kwh(v(d['surplus']['energy']))}，零线以下的面积是 {kwh(v(d['deficit']['energy']))}。"))
    plot = Plot(fig, 40, 14, 380, 160, (0.0, 24.0), (-9.0, 7.0))
    plot.grid([-8.0, -4.0, 0.0, 4.0], ["−8", "−4", "0", unit("4", "kW")])
    plot.area([(t, max(x, 0.0)) for t, x in series], "t2")
    plot.area([(t, min(x, 0.0)) for t, x in series], "t1")
    plot.curve(series, "ink")
    plot.label(12.0, 6.2, kwh(v(d["surplus"]["energy"])), "middle")
    plot.label(20.5, 0.6, kwh(v(d["deficit"]["of_which_in_the_evening"])), "middle")
    plot.xticks([0.0, 6.0, 12.0, 18.0, 24.0], ["0", "6", "12", "18", "24 h"])
    fig.cursor = size("small") * 0.8
    fig.legend([("box", "t2", T("surplus", "富余")), ("box", "t1", T("deficit", "缺额")), ("line", "ink", T("net power", "净功率"))])
    return fig


def texts(power: float) -> tuple[str, str, str]:
    row = next(r for r in data()["against_power"] if v(r["power"]) == power)
    return f"{v(row['duration']):.2f} h", kwh(v(row["energy_delivered_to_the_dc_bus"]), 2), f"{100 * v(row['share_taken_by_the_resistance']):.1f} %"


def fig_duration(power: float = lab.POWERS[-1]) -> Figure:
    lasts, delivered, share = texts(power)
    row = next(r for r in data()["against_power"] if v(r["power"]) == power)
    small = size("small")
    head = small * 4.9
    fig = Figure(head + 130.0 + small * 2.0,
                 T("The same energy lasts long at low power and short at high power, and high power costs a larger share",
                   "同样的能量，小功率用得久，大功率用得短，而且大功率损失的份额更大"),
                 T("State of charge in % against time while the battery is discharged at a constant power at the DC bus, from 90 % to 10 %",
                   "电池以恒定的直流母线功率从 90 % 放电到 10 % 时，荷电状态（%）随时间的变化"),
                 T("A plot of state of charge against time up to 17 hours. Ten falling lines, one for each power from 1 to 10 kilowatts, start "
                   "at 90 per cent and end at 10 per cent; the steeper the line, the higher the power. One line is drawn heavily.",
                   "一幅荷电状态随时间（最长 17 小时）变化的图。十条下降的线分别对应 1 到 10 千瓦的功率，都从 90 % 开始、到 10 % 结束；"
                   "线越陡，功率越大。其中一条线加粗。"), fixed=True)
    fig.text(6.0, small * 1.0, T(f"Discharge at {power / 1e3:.0f} kW", f"以 {power / 1e3:.0f} kW 放电"), "s")
    fig.text(6.0, small * 2.3, T(f"lasts {lasts} and delivers {delivered}", f"持续 {lasts}，送出 {delivered}"), "s")
    fig.text(6.0, small * 3.6, T(f"cell resistance takes {share}" + ("; current limited" if row["current_held_at_its_limit"] else ""),
                                 f"单体电阻损失 {share}" + ("，电流已到限值" if row["current_held_at_its_limit"] else "")), "s")
    plot = Plot(fig, 40, head, 380, 130, (0.0, 17.0), (0.0, 100.0))
    plot.grid([10.0, 50.0, 90.0], ["10", "50", unit("90", "%")])
    plot.xaxis()
    for value in lab.POWERS:
        if value != power:
            plot.curve([(t, 100 * s) for t, s in lab.swing(value, True)["trace"]], "sec thin")
    plot.curve([(t, 100 * s) for t, s in lab.swing(power, True)["trace"]], BATTERY + " thick")
    plot.xticks([0.0, 4.0, 8.0, 12.0, 16.0], ["0", "4", "8", "12", "16 h"])
    fig.cursor = small * 0.4
    fig.legend([("line", BATTERY, T("the power chosen", "所选功率")), ("line", "sec", T("the other powers, 1 kW to 10 kW", "其他功率，1 kW 到 10 kW"))])
    return fig


def duration_step(power: float) -> dict:
    lasts, delivered, share = texts(power)
    return {
        "number": power / 1e3,
        "value": both(lambda: f"{power / 1e3:.0f} kW"),
        "alt": both(lambda: T(f"Asked for {power / 1e3:.0f} kW at the DC bus, the usable energy of the battery lasts {lasts} and delivers {delivered}; "
                              f"the resistance of the cells takes {share} of what leaves them.",
                              f"要求直流母线处输出 {power / 1e3:.0f} kW 时，电池的可用能量可持续 {lasts}，送出 {delivered}；单体电阻损失了流出能量的 {share}。")),
        "readouts": [
            {"label": both(lambda: T("Lasts", "持续时间")), "value": both(lambda: lasts)},
            {"label": both(lambda: T("Delivered to the DC bus", "送到直流母线的能量")), "value": both(lambda: delivered)},
            {"label": both(lambda: T("Taken by the resistance", "电阻损失的份额")), "value": both(lambda: share)},
        ],
    }


def fig_sizing() -> Figure:
    d = data()["duty"]
    need, have = d["store_for_all_the_surplus"], d["battery_of_the_plant"]
    rows = [(T("energy: needed for all the surplus", "能量：收下全部富余所需"), v(need["nominal_energy"]) / 35.0e3, kwh(v(need["nominal_energy"])), "s2"),
            (T("energy: the battery of the plant", "能量：电站的电池"), v(have["nominal_energy"]) / 35.0e3, kwh(v(have["nominal_energy"]), 2), BATTERY),
            (T("power: largest surplus", "功率：最大富余"), v(need["charging_power"]) / 10.0e3, kw(v(need["charging_power"])), "s2"),
            (T("power: largest deficit", "功率：最大缺额"), v(need["discharging_power"]) / 10.0e3, kw(v(need["discharging_power"])), "s1"),
            (T("power: the battery of the plant", "功率：电站的电池"), v(have["power"]) / 10.0e3, kw(v(have["power"])), BATTERY)]
    small = size("small")
    fig = Figure(len(rows) * small * 2.9 + small * 1.2 + 10.0,
                 T("A duty sizes a store twice: its energy by the area, its power by the peaks", "一项任务从两方面决定储能的大小：能量看面积，功率看峰值"),
                 T(f"What moving the whole surplus of the {synthetic()} would need, against the battery of the plant; energies and powers each to their own scale",
                   f"搬移{synthetic()}的全部富余所需的储能，与电站电池的对比；能量和功率各用自己的比例"),
                 T("Five horizontal bars: " + "; ".join(f"{name}, {text}" for name, _, text, _ in rows) + ".",
                   "五根水平条：" + "；".join(f"{name}，{text}" for name, _, text, _ in rows) + "。"))
    y = bars(fig, rows[:2], 1.05)
    bars(fig, rows[2:], 1.05, y0=y + small * 1.2)
    return fig


def fig_round_trip() -> Figure:
    trip = data()["round_trip"]
    names = {"converter, charging": T("after the converter, charging", "充电时经过变换器之后"),
             "resistance, charging": T("after the resistance of the cells, charging", "充电时经过单体电阻之后"),
             "charge not returned": T("after the charge that does not come back", "扣除不能返回的电荷之后"),
             "resistance, discharging": T("after the resistance of the cells, discharging", "放电时经过单体电阻之后"),
             "converter, discharging": T("after the converter, discharging (DC bus)", "放电时经过变换器之后：回到直流母线")}
    rows = [(T("taken from the DC bus", "从直流母线取用"), 1.0, "100.0 %", "s4")]
    rows += [(names[link["link"]], v(link["after_this_link"]), f"{100 * v(link['after_this_link']):.1f} %", "s4") for link in trip["links"]]
    small = size("small")
    fig = Figure(len(rows) * small * 2.9 + 10.0,
                 T("A round trip passes every link twice: once in, once out", "一次充放电循环把每个环节走两遍：进一次，出一次"),
                 T(f"Share of the energy taken from the DC bus that is left after each link, at {v(trip['power']) / 1e3:.0f} kW each way",
                   f"以 {v(trip['power']) / 1e3:.0f} kW 充电再放电时，每经过一个环节后剩下的能量占从直流母线取用能量的份额"),
                 T("Six horizontal bars that shrink step by step: " + "; ".join(f"{name}, {text}" for name, _, text, _ in rows) + ".",
                   "六根逐级缩短的水平条：" + "；".join(f"{name}，{text}" for name, _, text, _ in rows) + "。"))
    bars(fig, rows, 1.0)
    return fig


KINDS = {"capacitor": ("capacitor", "电容器"), "flywheel": ("flywheel", "飞轮"), "battery": ("battery", "电池"),
         "pumped hydro": ("pumped hydro", "抽水蓄能"), "hydrogen": ("hydrogen", "氢")}
COLOURS = ("s1", "s2", "s3", "s4", "sec")
CORNER = {"capacitor": (0, 0), "flywheel": (0, 1), "battery": (0, 1), "pumped hydro": (1, 1), "hydrogen": (1, 0)}   # where each number stands in its box


def fig_map() -> Figure:
    m = data()["map_of_power_against_duration"]
    own = m["of_the_plant"]
    small = size("small")
    fig = Figure(246, T("Kinds of storage differ most in how long they last: from seconds to months", "各类储能最大的差别在于能用多久：从几秒到几个月"),
                 T("Power against duration at that power, both on logarithmic axes; orders of magnitude, assumed. Slanted lines: equal energy",
                   "功率与该功率下持续时间的关系，两轴均为对数坐标；数量级，为假设值。斜线：能量相等"),
                 T("A map with duration on the horizontal axis, from a hundredth of a second to ten million seconds, and power on the vertical "
                   "axis, from a hundred watts to a gigawatt. Five numbered boxes stand from left to right: " + "; ".join(
                       f"{k + 1} {KINDS[r['kind']][0]}, {plant.decade(v(r['duration'][0]), 's')} to {plant.decade(v(r['duration'][1]), 's')}" for k, r in enumerate(m["kinds"]))
                   + ". Two dots mark the stores of the plant: its DC link at the far left, its battery inside box 3.",
                   "一幅图：横轴是持续时间，从百分之一秒到一千万秒；纵轴是功率，从一百瓦到一吉瓦。五个带编号的方框自左向右排列：" + "；".join(
                       f"{k + 1} {KINDS[r['kind']][1]}，{plant.decade(v(r['duration'][0]), 's')} 到 {plant.decade(v(r['duration'][1]), 's')}" for k, r in enumerate(m["kinds"]))
                   + "。两个圆点表示电站自己的两个储能：最左边是直流母线，方框 3 里面是电池。"))
    plot = Plot(fig, 40, 14, 380, 190, (-2.0, 7.0), (2.0, 9.0))
    for exponent, label in ((3.0, "1 kW"), (6.0, "1 MW"), (9.0, "1 GW")):
        fig.line(plot.x, plot.py(exponent), plot.x + plot.w, plot.py(exponent), "grid thin")
        fig.text(plot.x - 4.0, plot.py(exponent) + small * 0.35, label, "s secf num", "end")
    for exponent in range(-2, 8):
        fig.line(plot.px(exponent), plot.y, plot.px(exponent), plot.y + plot.h, "grid thin")
    plot.xaxis()
    for energy in (3.6e6, 3.6e9, 3.6e12):                         # 1 kWh, 1 MWh, 1 GWh in J: power = energy / duration
        points = [(x, math.log10(energy) - x) for x in (-2.0, 7.0)]
        clipped = [(max(min(x, math.log10(energy) - 2.0), math.log10(energy) - 9.0), 0.0) for x, _ in points]
        plot.curve([(x, math.log10(energy) - x) for x, _ in clipped], "sec dash")
    for k, r in enumerate(m["kinds"]):
        x0, x1 = (math.log10(v(x)) for x in r["duration"])
        y0, y1 = (math.log10(v(x)) for x in r["power"])
        fig.add(f'<rect x="{plot.px(x0):.2f}" y="{plot.py(y1):.2f}" width="{plot.px(x1) - plot.px(x0):.2f}" height="{plot.py(y0) - plot.py(y1):.2f}" rx="2" class="o {COLOURS[k]} thick"/>')
        right, up = CORNER[r["kind"]]
        fig.text(plot.px(x1) - small * 0.5 if right else plot.px(x0) + small * 0.5, plot.py(y1) + small * 1.2 if up else plot.py(y0) - small * 0.5,
                 str(k + 1), "s num", "end" if right else "start")
    for name, cls in (("dc_link", "inkf"), ("battery", BATTERY + "f")):
        plot.marker(math.log10(v(own[name]["duration"])), math.log10(v(own[name]["power"])), cls)
    plot.xticks([-2.0, 0.0, 2.0, 4.0, 6.0], ["0.01 s", "1 s", "100 s", "10⁴ s", "10⁶ s"])
    fig.cursor = small * 0.8
    fig.legend([("box", "o " + COLOURS[k], f"{k + 1} " + T(*KINDS[r["kind"]])) for k, r in enumerate(m["kinds"])]
               + [("dot", "inkf", T("DC link of the plant", "电站的直流母线")), ("dot", BATTERY + "f", T("battery of the plant", "电站的电池")),
                  ("dash", "sec", T("1 kWh, 1 MWh, 1 GWh", "1 kWh、1 MWh、1 GWh"))])
    return fig


FIGURES = {"re06-duty": fig_duty, "re06-duration": fig_duration, "re06-map": fig_map, "re06-sizing": fig_sizing, "re06-round-trip": fig_round_trip}

INTERACTIVE = {
    "re06-duration": {"parameter": {"id": "discharge-power", "kind": "range", "label": lambda: T("Power of the discharge", "放电功率")},
                      "steps": lab.POWERS, "default": lab.POWERS[-1], "frame": fig_duration, "describe": duration_step},
}
