"""Figures of the lesson renewable-system-design-study, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import plant_design as plant  # noqa: E402
import re_design_study as lab  # noqa: E402
from figure_tools import Figure, Plot, size, T, both, v, unit, narrow
from _plant import BATTERY, LOAD, PV, WIND, synthetic, day_plot

OUT = "assets/renewable-energy/grid-integration-and-systems"
PREFIX = "re15-"
COLOURS = {1: "s1", 2: "s2", 3: "s3"}


@functools.lru_cache(maxsize=None)
def data(capacity: float = 20.0e3) -> dict:
    return lab.analyse(capacity=capacity)


def percent(value: float, digits: int = 1) -> str:
    return f"{100 * value:.{digits}f} %"


def strings_name(count: int) -> str:
    return T(f"{count} string" + ("s" if count > 1 else ""), f"{count} 个组串")


def bars(fig: Figure, rows: list[tuple[str, float, str, str]], top: float, y0: float = 4.0, full: float = 300.0) -> float:
    """Horizontal bars with their names above and their values at the end: (name, value, text, class)."""
    small = size("small")
    for name, value, text, cls in rows:
        fig.text(8.0, y0 + small * 0.95, name, "s secf")
        fig.add(f'<rect x="8" y="{y0 + small * 1.3:.2f}" width="{max(full * value / top, 0.6):.2f}" height="{small * 0.9:.2f}" rx="1.5" class="{cls}f" style="stroke:none"/>')
        fig.see(y0 + small * 2.2)
        fig.text(8.0 + full * value / top + 6.0, y0 + small * 2.1, text, "s num")
        y0 += small * 2.9
    return y0


def fig_table() -> Figure:
    checks = data()["checks"]
    names = [T("string voltage, cold and open", "组串电压（低温、开路）"), T("inverter power, largest of the day", "逆变器功率（全天最大）"),
             T("battery current, largest of the day", "电池电流（全天最大）"), T("voltage rise at the connection point", "并网点电压抬升")]
    shown = [(f"{v(c['value']):.0f} V", f"{v(c['limit']):.0f} V") for c in checks[:1]] + [(f"{v(checks[1]['value']) / 1e3:.2f} kW", f"{v(checks[1]['limit']) / 1e3:.0f} kW"),
             (f"{v(checks[2]['value']):.1f} A", f"{v(checks[2]['limit']):.0f} A"), (percent(v(checks[3]['value'])), percent(v(checks[3]['limit']), 0))]
    rows = [(name, 1.0 - v(c["margin"]), T(f"{value} of {limit}: margin {percent(v(c['margin']))}", f"{value} / {limit}，裕量 {percent(v(c['margin']))}"), "s1")
            for name, c, (value, limit) in zip(names, checks, shown)]
    small = size("small")
    fig = Figure(len(rows) * small * 2.9 + 10.0,
                 T("The design as a table: every limit met in the course, the value, and the margin left", "把设计写成一张表：课程中遇到的每个限值、实际值和剩下的裕量"),
                 T("The course plant with 2 strings and its battery; the length of a bar is the share of the limit that is used",
                   "2 个组串加电池的课程电站；条的长度表示用掉了限值的多大份额"),
                 T("Four horizontal bars: " + "; ".join(f"{name}, {text}" for name, _, text, _ in rows) + ".",
                   "四根水平条：" + "；".join(f"{name}，{text}" for name, _, text, _ in rows) + "。"))
    bars(fig, rows, 1.0, full=150.0 if narrow() else 190.0)
    return fig


def fig_day() -> Figure:
    d = data()["requirements"]
    day = plant.day()
    hours = day["hour"] + [24.0]
    closed = lambda values: list(zip(hours, [x / 1e3 for x in values] + [values[0] / 1e3]))      # noqa: E731
    small = size("small")
    fig = Figure(14.0 + 150.0 + small * 2.0,
                 T("What the site asks for and what the resource offers: the two do not meet in time", "场址要什么、资源给什么：两者在时间上对不上"),
                 T(f"Power in kW over the {synthetic()}: the load, and array plus turbine for 1, 2 and 3 strings",
                   f"{synthetic()}中的功率，单位 kW：负载，以及 1、2、3 个组串时阵列加风力机的功率"),
                 T(f"A plot over 24 hours. The load has a small bump in the morning and a large one in the evening, with a peak of {v(d['load_peak']) / 1e3:.1f} kilowatts. "
                   "Three curves of generation share the same wind at night and rise to a midday hump that grows with the number of strings.",
                   f"一幅 24 小时的图。负载在早晨有一个小峰、傍晚有一个大峰，峰值 {v(d['load_peak']) / 1e3:.1f} kW。"
                   "三条发电曲线在夜里都只有风电，中午隆起，组串越多隆起越高。"))
    plot = day_plot(fig, 14.0, 150.0, 14.0, [2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 14.0])
    for count in lab.STRINGS:
        plot.curve(closed([pv * count / plant.PV_STRINGS + wind for pv, wind in zip(day["pv_power"], day["wind_power"])]), COLOURS[count])
    plot.curve(closed(day["load"]), "ink thick")
    fig.cursor = small * 0.4
    fig.legend([("line", "ink", T("load", "负载"))] + [("line", COLOURS[count], strings_name(count)) for count in lab.STRINGS])
    return fig


def series(key: str, scale: float = 1.0) -> dict[int, list[tuple[float, float]]]:
    return {s["strings"]: [(v(r["capacity"]) / 1e3, scale * v(r[key])) for r in s["rows"]] for s in data()["curves"]}


def texts(capacity: float) -> list[str]:
    return [percent(v(r["self_sufficiency"])) for r in data(capacity)["at_the_capacity"]]


def fig_sweep(capacity: float = 20.0e3) -> Figure:
    shares = texts(capacity)
    curves = series("self_sufficiency", 100.0)
    small = size("small")
    head = small * 3.6
    fig = Figure(head + 150.0 + small * 2.0,
                 T("More battery helps only as long as there is a surplus to store", "只有还有富余可存时，加大电池才有用"),
                 T(f"Self-sufficiency of the {synthetic()} in % against the nominal capacity of the battery in kWh, for 1, 2 and 3 strings",
                   f"{synthetic()}的自给率（%）与电池标称容量（kWh）的关系：1、2、3 个组串"),
                 T("A plot with three rising curves. With 1 string the curve flattens near 9 kilowatt-hours just below 50 per cent. With 2 strings it "
                   "rises in a straight line to about 34 kilowatt-hours and flattens near 74 per cent. With 3 strings it rises in a straight line to the "
                   "end of the plot, above 80 per cent. Dots mark one capacity, and a black dot the design.",
                   "一幅有三条上升曲线的图。1 个组串时，曲线在 9 kWh 附近变平，略低于 50 %。2 个组串时，曲线直线上升到约 34 kWh，在 74 % 附近变平。"
                   "3 个组串时，曲线一直直线上升到图的右端，超过 80 %。圆点标出所选的容量，黑点是原设计。"), fixed=True)
    fig.text(6.0, small * 1.0, T(f"Battery {capacity / 1e3:.0f} kWh", f"电池 {capacity / 1e3:.0f} kWh"), "s")
    fig.text(6.0, small * 2.3, T(f"strings: 1: {shares[0]}; 2: {shares[1]}; 3: {shares[2]}", f"组串数：1：{shares[0]}；2：{shares[1]}；3：{shares[2]}"), "s")
    plot = Plot(fig, 40, head, 380, 150.0, (0.0, 40.0), (40.0, 85.0))
    plot.grid([40.0, 50.0, 60.0, 70.0, 80.0], ["40", "50", "60", "70", unit("80", "%")], zero=False)
    plot.xaxis()
    fig.line(plot.px(capacity / 1e3), plot.y, plot.px(capacity / 1e3), plot.y + plot.h, "sec dash")
    for count in lab.STRINGS:
        plot.curve(curves[count], COLOURS[count] + (" thick" if count == lab.DESIGN_STRINGS else ""))
        plot.marker(capacity / 1e3, dict(curves[count])[capacity / 1e3], COLOURS[count] + "f")
    design = data()["design"]
    plot.marker(v(design["capacity"]) / 1e3, 100 * v(design["self_sufficiency"]), "inkf")
    plot.xticks([0.0, 8.0, 16.0, 24.0, 32.0, 40.0], ["0", "8", "16", "24", "32", "40 kWh"])
    fig.cursor = small * 0.4
    fig.legend([("line", COLOURS[count], strings_name(count)) for count in lab.STRINGS] + [("dash", "sec", T("the capacity chosen", "所选容量")), ("dot", "inkf", T("the design", "原设计"))])
    return fig


def sweep_step(capacity: float) -> dict:
    shares = texts(capacity)
    return {
        "number": capacity / 1e3,
        "value": both(lambda: f"{capacity / 1e3:.0f} kWh"),
        "alt": both(lambda: T(f"With a battery of {capacity / 1e3:.0f} kWh the self-sufficiency of the day is {shares[0]} with 1 string, {shares[1]} with 2 strings "
                              f"and {shares[2]} with 3 strings.",
                              f"电池为 {capacity / 1e3:.0f} kWh 时，这一天的自给率：1 个组串 {shares[0]}，2 个组串 {shares[1]}，3 个组串 {shares[2]}。")),
        "readouts": [{"label": both(lambda count=count: T(f"Self-sufficiency, {count} string" + ("s" if count > 1 else ""), f"自给率，{count} 个组串")),
                      "value": both(lambda k=k: shares[k])} for k, count in enumerate(lab.STRINGS)],
    }


def fig_cost() -> Figure:
    curves = series("cost")
    small = size("small")
    fig = Figure(14.0 + 140.0 + small * 2.0,
                 T("The bill of the day falls with the battery, and past the bend it turns up again", "一天的电费随电池增大而下降，过了弯折处又回升"),
                 T(f"Cost of the {synthetic()} under the made-up tariff, in money units, against the nominal capacity of the battery in kWh",
                   f"在虚构电价下{synthetic()}的费用（货币单位）与电池标称容量（kWh）的关系"),
                 T("A plot with three falling curves. With 1 string the cost hardly moves below 12. With 2 strings it falls from about 10 to about 6 "
                   "at 36 kilowatt-hours and rises a little after that. With 3 strings it falls in a straight line from 9 to about 3.5.",
                   "一幅有三条下降曲线的图。1 个组串时费用几乎不动，略低于 12。2 个组串时从约 10 降到 36 kWh 处的约 6，之后略有回升。"
                   "3 个组串时从 9 直线下降到约 3.5。"))
    plot = Plot(fig, 40, 14.0, 380, 140.0, (0.0, 40.0), (0.0, 13.0))
    plot.grid([4.0, 8.0, 12.0], ["4", "8", "12"])
    for count in lab.STRINGS:
        plot.curve(curves[count], COLOURS[count] + (" thick" if count == lab.DESIGN_STRINGS else ""))
    plot.xticks([0.0, 8.0, 16.0, 24.0, 32.0, 40.0], ["0", "8", "16", "24", "32", "40 kWh"])
    fig.cursor = small * 0.4
    fig.legend([("line", COLOURS[count], strings_name(count)) for count in lab.STRINGS])
    return fig


def fig_options() -> Figure:
    d = data()
    more = d["more_than_the_design"]
    options = [(T("the design: 2 strings, 20.5 kWh", "原设计：2 个组串，20.5 kWh"), d["design"], PV),
               (T("a third string", "加第三个组串"), more["a_third_string"], "s3"),
               (T("twice the battery", "电池加倍"), more["double_the_battery"], BATTERY),
               (T("both", "两者都加"), more["both"], "s1")]
    rows = [(name, v(r["self_sufficiency"]), percent(v(r["self_sufficiency"])) + T(f", cost {v(r['cost']):.2f}", f"，费用 {v(r['cost']):.2f}"), cls) for name, r, cls in options]
    small = size("small")
    fig = Figure(len(rows) * small * 2.9 + 10.0,
                 T("Array and battery help each other: together they gain more than the two alone", "阵列和电池相互成全：一起加比各自单独加收益更大"),
                 T(f"Self-sufficiency of the {synthetic()} and its cost in money units, for the design and three larger ones",
                   f"{synthetic()}的自给率和费用（货币单位）：原设计和三种更大的设计"),
                 T("Four horizontal bars: " + "; ".join(f"{name}, {text}" for name, _, text, _ in rows) + ".",
                   "四根水平条：" + "；".join(f"{name}，{text}" for name, _, text, _ in rows) + "。"))
    bars(fig, rows, 1.0, full=200.0 if narrow() else 330.0)
    return fig


FIGURES = {"re15-table": fig_table, "re15-day": fig_day, "re15-sweep": fig_sweep, "re15-cost": fig_cost, "re15-options": fig_options}

INTERACTIVE = {
    "re15-sweep": {"parameter": {"id": "battery-capacity", "kind": "range", "label": lambda: T("Capacity of the battery", "电池容量")},
                   "steps": lab.CAPACITIES, "default": 20.0e3, "frame": fig_sweep, "describe": sweep_step},
}
del LOAD, WIND
