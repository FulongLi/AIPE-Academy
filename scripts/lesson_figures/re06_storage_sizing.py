"""Figures of the lesson storage-technologies-and-sizing, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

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
    plot.label(12.0, 2.0, kwh(v(d["surplus"]["energy"])), "middle")
    plot.label(19.0, -3.0, kwh(v(d["deficit"]["of_which_in_the_evening"])), "middle")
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
    fig.text(6.0, small * 3.6, T(f"the resistance of the cells takes {share}" + (", current at its limit" if row["current_held_at_its_limit"] else ""),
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
        "alt": both(lambda: T(f"Discharged at {power / 1e3:.0f} kW at the DC bus, the usable energy of the battery lasts {lasts} and delivers {delivered}; "
                              f"the resistance of the cells takes {share} of what leaves them.",
                              f"以直流母线处 {power / 1e3:.0f} kW 的功率放电时，电池的可用能量可持续 {lasts}，送出 {delivered}；单体电阻损失了流出能量的 {share}。")),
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
    fig = Figure(len(rows) * small * 2.9 + 10.0,
                 T("A duty sizes a store twice: its energy by the area, its power by the peaks", "一项任务从两方面决定储能的大小：能量看面积，功率看峰值"),
                 T(f"What moving the whole surplus of the {synthetic()} would need, against the battery of the plant",
                   f"搬移{synthetic()}的全部富余所需的储能，与电站电池的对比"),
                 T("Five horizontal bars: " + "; ".join(f"{name}, {text}" for name, _, text, _ in rows) + ".",
                   "五根水平条：" + "；".join(f"{name}，{text}" for name, _, text, _ in rows) + "。"))
    bars(fig, rows, 1.05)
    return fig


def fig_round_trip() -> Figure:
    trip = data()["round_trip"]
    names = {"converter, charging": T("after the converter, charging", "充电时经过变换器之后"),
             "resistance, charging": T("after the resistance of the cells, charging", "充电时经过单体电阻之后"),
             "charge not returned": T("after the charge that does not come back", "扣除不能返回的电荷之后"),
             "resistance, discharging": T("after the resistance of the cells, discharging", "放电时经过单体电阻之后"),
             "converter, discharging": T("after the converter, discharging: returned to the DC bus", "放电时经过变换器之后：回到直流母线")}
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


FIGURES = {"re06-duty": fig_duty, "re06-duration": fig_duration, "re06-sizing": fig_sizing, "re06-round-trip": fig_round_trip}

INTERACTIVE = {
    "re06-duration": {"parameter": {"id": "discharge-power", "kind": "range", "label": lambda: T("Power of the discharge", "放电功率")},
                      "steps": lab.POWERS, "default": lab.POWERS[-1], "frame": fig_duration, "describe": duration_step},
}
