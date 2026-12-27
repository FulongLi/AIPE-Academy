"""Figures of the lesson rule-based-and-optimal-dispatch, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import plant_design as plant  # noqa: E402
import re_dispatch as lab  # noqa: E402
from figure_tools import Figure, Plot, size, T, both, v, unit

size_of = size
from _plant import BATTERY, synthetic

OUT = "assets/renewable-energy/grid-integration-and-systems"
PREFIX = "re14-"
PEAK = plant.TARIFF["peak"]
RULE = "s1"


@functools.lru_cache(maxsize=None)
def data(peak: float = PEAK) -> dict:
    return lab.analyse(peak_price=peak)


def money(value: float) -> str:
    return f"{value:.2f}"


def soc_trace(name: str, peak: float = PEAK) -> list[tuple[float, float]]:
    s = data(peak)["series"]
    return [(0.0, 100 * lab.hybrid.START)] + [(t + lab.STEP, 100 * x) for t, x in zip(s["hour"], s[name])]


def staircase(hours: list[float], values: list[float]) -> list[tuple[float, float]]:
    out = []
    for t, x in zip(hours, values):
        out += [(t, x), (t + lab.STEP, x)]
    return out


def soc_plot(fig: Figure, y: float, height: float, peak: float = PEAK) -> Plot:
    low, high = (100 * x for x in plant.SOC_WINDOW)
    plot = Plot(fig, 40, y, 380, height, (0.0, 24.0), (0.0, 100.0))
    plot.band(*plant.TARIFF_PEAK)
    plot.grid([low, 50.0, high], [f"{low:.0f}", "50", unit(f"{high:.0f}", "%")])
    plot.xaxis()
    plot.curve(soc_trace("rule_state_of_charge", peak), RULE)
    plot.curve(soc_trace("best_state_of_charge", peak), BATTERY + " thick")
    plot.xticks([0.0, 6.0, 12.0, 18.0, 24.0], ["0", "6", "12", "18", "24 h"])
    return plot


def soc_legend(fig: Figure) -> None:
    fig.legend([("line", BATTERY, T("best schedule", "最优计划")), ("line", RULE, T("rule", "规则")), ("box", "accent", T("peak hours", "高峰时段"))])


def fig_schedules() -> Figure:
    d = data()
    small = size("small")
    fig = Figure(190, T("The rule spends most of the charge before the dear hours; the best schedule keeps it for them",
                        "规则在电价高的时段之前就用掉了大部分电量；最优计划把电留到那个时段"),
                 T(f"State of charge in % over the {synthetic()}, under the rule and under the best schedule",
                   f"{synthetic()}中的荷电状态（%）：按规则和按最优计划"),
                 T("A plot of state of charge over 24 hours with two curves and a band from seventeen to twenty-one hours. Under the rule the "
                   "battery falls to its lower limit by five, is full by thirteen and back at half by eighteen, where it stays. Under the best "
                   "schedule it falls more slowly through the morning, is full by sixteen, falls through the whole band to near its lower limit "
                   f"and rises again to half by midnight. Cost of the day: {money(v(d['rule']['cost']))} with the rule, {money(v(d['best']['cost']))} with the best schedule.",
                   "一幅 24 小时的荷电状态图，有两条曲线和一条从 17 时到 21 时的色带。按规则，电池 5 时降到下限，13 时充满，18 时回到一半并停在那里。"
                   "按最优计划，电池上午降得更慢，16 时充满，在整个色带内一路下降到接近下限，午夜前又回到一半。"
                   f"全天费用：按规则 {money(v(d['rule']['cost']))}，按最优计划 {money(v(d['best']['cost']))}。"))
    soc_plot(fig, 14, 130)
    fig.cursor = small * 0.8
    soc_legend(fig)
    return fig


def fig_problem() -> Figure:
    d = data()
    s = lab.by_rule(PEAK, battery=False)["rows"]
    hours = [row["hour"] for row in s]
    small = size("small")
    fig = Figure(14.0 + 60.0 + small * 2.6 + 110.0 + small * 2.0,
                 T("The problem: energy is left over at midday, and it is dearest in the evening", "问题：中午电有富余，而傍晚电价最高"),
                 T(f"Above: price of imported energy per kWh, in money units. Below: net power at the DC bus in kW over the {synthetic()}",
                   f"上：购电价格（每 kWh，货币单位）。下：{synthetic()}中直流母线处的净功率，单位 kW"),
                 T(f"Two plots over 24 hours. Above, the price is {v(d['tariff']['off_peak']):.2f} except from seventeen to twenty-one hours, where it is "
                   f"{v(d['tariff']['peak']):.2f}; a dashed line at {v(d['tariff']['export']):.2f} is the price paid for export. Below, the net power is "
                   "negative in the night and the morning, positive from nine to sixteen and most negative in the evening, inside the hours of the high price.",
                   f"两幅 24 小时的图。上图中电价为 {v(d['tariff']['off_peak']):.2f}，只有 17 时到 21 时为 {v(d['tariff']['peak']):.2f}；"
                   f"{v(d['tariff']['export']):.2f} 处的虚线是上网电价。下图中净功率在夜里和早晨为负，9 时到 16 时为正，傍晚负得最多，正好落在高电价时段内。"))
    top = Plot(fig, 40, 14, 380, 60.0, (0.0, 24.0), (0.0, 0.36))
    top.band(*plant.TARIFF_PEAK)
    top.grid([0.05, 0.15, 0.30], ["0.05", "0.15", "0.30"])
    top.xaxis()
    top.curve([(0.0, EXPORT), (24.0, EXPORT)], "sec dash")
    top.curve(staircase(hours, [lab.price(t, PEAK) for t in hours]), "ink thick")
    low = Plot(fig, 40, 14 + 60.0 + small * 2.6, 380, 110.0, (0.0, 24.0), (-9.0, 7.0))
    low.band(*plant.TARIFF_PEAK)
    low.grid([-8.0, -4.0, 0.0, 4.0], ["−8", "−4", "0", unit("4", "kW")])
    net = [(t, x / 1e3) for t, x in zip(hours + [24.0], [row["surplus"] for row in s] + [s[0]["surplus"]])]
    low.area([(t, max(x, 0.0)) for t, x in net], "t2")
    low.area([(t, min(x, 0.0)) for t, x in net], "t1")
    low.curve(net, "ink")
    low.xticks([0.0, 6.0, 12.0, 18.0, 24.0], ["0", "6", "12", "18", "24 h"])
    fig.cursor = small * 0.4
    fig.legend([("line", "ink", T("price of import (above), net power (below)", "购电价格（上）、净功率（下）")), ("dash", "sec", T("price of export", "上网电价")),
                ("box", "t2", T("surplus", "富余")), ("box", "t1", T("deficit", "缺额")), ("box", "accent", T("peak hours", "高峰时段"))])
    return fig


EXPORT = plant.TARIFF["export"]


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


def fig_cost() -> Figure:
    d = data()
    rows = [(T("without a battery", "没有电池"), v(d["without_battery"]["cost"]), money(v(d["without_battery"]["cost"])), "s3"),
            (T("with the rule", "按规则"), v(d["rule"]["cost"]), money(v(d["rule"]["cost"])), RULE),
            (T("with the best schedule", "按最优计划"), v(d["best"]["cost"]), money(v(d["best"]["cost"])), BATTERY)]
    small = size("small")
    fig = Figure(len(rows) * small * 2.9 + 10.0,
                 T("The rule saves a quarter of the cost of the day; the search finds a sixth more", "规则省下全天费用的四分之一；搜索又多省了六分之一"),
                 T(f"Cost of the {synthetic()} under the made-up tariff, in money units", f"在虚构电价下{synthetic()}的费用，货币单位"),
                 T("Three horizontal bars: " + "; ".join(f"{name}, {text}" for name, _, text, _ in rows) + ".",
                   "三根水平条：" + "；".join(f"{name}，{text}" for name, _, text, _ in rows) + "。"))
    bars(fig, rows, v(d["without_battery"]["cost"]) * 1.05)
    return fig


def texts(size: float) -> tuple[str, str, str, str]:
    row = next(r for r in data()["against_capacity"] if abs(v(r["size"]) - size) < 1e-9)
    return f"{v(row['usable_capacity']) / 1e3:.1f} kWh", money(v(row["rule"])), money(v(row["best"])), money(v(row["best_saves_over_the_rule"]))


def fig_capacity(size: float = 1.0) -> Figure:
    capacity, rule, optimum, saves = texts(size)
    small = size_of("small")
    head = small * 4.9
    low, high = (100 * x for x in plant.SOC_WINDOW)
    fig = Figure(head + 120.0 + small * 2.0,
                 T("The larger the battery, the more a schedule can do that a rule cannot", "电池越大，计划比规则多做到的就越多"),
                 T(f"State of charge in % over the {synthetic()}, under the rule and under the best schedule, for one usable capacity of the battery",
                   f"{synthetic()}中的荷电状态（%）：按规则和按最优计划，对应电池的某一个可用容量"),
                 T("A plot of state of charge over 24 hours with a band from seventeen to twenty-one hours and two curves, one for the rule and "
                   "one for the best schedule, for one size of the battery. With no battery there is no curve.",
                   "一幅 24 小时的荷电状态图，17 时到 21 时有一条色带，并有两条曲线，分别对应规则和最优计划，按电池的某一个大小画出。没有电池时没有曲线。"), fixed=True)
    fig.text(6.0, small * 1.0, T(f"Usable capacity {capacity}", f"可用容量 {capacity}"), "s")
    fig.text(6.0, small * 2.3, T(f"cost: rule {rule}, best schedule {optimum}", f"费用：规则 {rule}，最优计划 {optimum}"), "s")
    fig.text(6.0, small * 3.6, T(f"the search saves {saves}", f"搜索省下 {saves}"), "s")
    plot = Plot(fig, 40, head, 380, 120.0, (0.0, 24.0), (0.0, 100.0))
    plot.band(*plant.TARIFF_PEAK)
    plot.grid([low, 50.0, high], [f"{low:.0f}", "50", unit(f"{high:.0f}", "%")])
    plot.xaxis()
    if size > 0.0:
        runs = lab.at_size(size)
        for name, cls in (("rule", RULE), ("best", BATTERY + " thick")):
            rows = runs[name]["rows"]
            plot.curve([(0.0, 100 * lab.hybrid.START)] + [(row["hour"] + lab.STEP, 100 * row["soc"]) for row in rows], cls)
    plot.xticks([0.0, 6.0, 12.0, 18.0, 24.0], ["0", "6", "12", "18", "24 h"])
    fig.cursor = small * 0.4
    soc_legend(fig)
    return fig


def capacity_step(size: float) -> dict:
    capacity, rule, optimum, saves = texts(size)
    return {
        "number": round(v(next(r for r in data()["against_capacity"] if abs(v(r["size"]) - size) < 1e-9)["usable_capacity"]) / 1e3, 1),
        "value": both(lambda: capacity),
        "alt": both(lambda: T(f"With a usable capacity of {capacity} the day costs {rule} with the rule and {optimum} with the best schedule: "
                              f"the search saves {saves}.",
                              f"可用容量为 {capacity} 时，全天费用按规则为 {rule}，按最优计划为 {optimum}：搜索省下 {saves}。")),
        "readouts": [
            {"label": both(lambda: T("Cost with the rule", "按规则的费用")), "value": both(lambda: rule)},
            {"label": both(lambda: T("Cost with the best schedule", "按最优计划的费用")), "value": both(lambda: optimum)},
            {"label": both(lambda: T("The search saves", "搜索省下")), "value": both(lambda: saves)},
        ],
    }


def fig_forecast() -> Figure:
    f = data()["forecast"]
    rows = [(T("the rule, which plans nothing", "规则：不做任何计划"), v(f["rule"]), money(v(f["rule"])), RULE),
            (T("the plan made for a clear day", "按晴天做的计划"), v(f["plan_for_the_clear_day"]), money(v(f["plan_for_the_clear_day"])), "s2"),
            (T("the plan made for the cloud", "按有云做的计划"), v(f["plan_for_the_day_with_the_cloud"]), money(v(f["plan_for_the_day_with_the_cloud"])), BATTERY)]
    small = size("small")
    fig = Figure(len(rows) * small * 2.9 + 10.0,
                 T("A plan is as good as its forecast: the cloud that was not foreseen costs part of the gain",
                   "计划的好坏取决于预测：没有预见到的云吃掉了一部分收益"),
                 T(f"Cost of the {synthetic()} with its cloud, in money units, for three ways of running the battery",
                   f"{synthetic()}（有云）的费用，货币单位：电池的三种运行方式"),
                 T("Three horizontal bars: " + "; ".join(f"{name}, {text}" for name, _, text, _ in rows) + ".",
                   "三根水平条：" + "；".join(f"{name}，{text}" for name, _, text, _ in rows) + "。"))
    bars(fig, rows, v(f["rule"]) * 1.05)
    return fig


FIGURES = {"re14-schedules": fig_schedules, "re14-problem": fig_problem, "re14-cost": fig_cost, "re14-capacity": fig_capacity, "re14-forecast": fig_forecast}

INTERACTIVE = {
    "re14-capacity": {"parameter": {"id": "usable-capacity", "kind": "range", "label": lambda: T("Usable capacity of the battery", "电池的可用容量")},
                      "steps": lab.SIZES, "default": 1.0, "frame": fig_capacity, "describe": capacity_step},
}
