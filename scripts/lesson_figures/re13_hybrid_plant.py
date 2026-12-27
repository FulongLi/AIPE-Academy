"""Figures of the lesson pv-storage-hybrid-system, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import plant_design as plant  # noqa: E402
import re_hybrid_plant as lab  # noqa: E402
from figure_tools import Figure, Plot, Schematic, size, T, both, v, unit, narrow
from _plant import BATTERY, LOAD, PV, WIND, kw, kwh, synthetic, day_plot

OUT = "assets/renewable-energy/grid-integration-and-systems"
PREFIX = "re13-"


@functools.lru_cache(maxsize=None)
def data(hour: float = 12.0) -> dict:
    return lab.analyse(hour=hour)


def closed(name: str, scale: float = 1e-3) -> list[tuple[float, float]]:
    """A series of the day with the first sample repeated at 24 h."""
    s = data()["series"]
    return list(zip(s["hour"] + [24.0], [x * scale for x in s[name]] + [s[name][0] * scale]))


def fig_plant() -> Figure:
    fig = Figure(520 if narrow() else 330,
                 T("Four converters on one DC bus, and each has one duty", "一条直流母线上的四台变换器，各有一项任务"),
                 T("Single-line diagram of the course plant. 1 tracks the array, 2 follows the rule, 3 sets the rotor speed, 4 holds the DC bus",
                   "课程电站的单线图。1 跟踪阵列的最大功率点，2 执行调度规则，3 设定风轮转速，4 稳住直流母线电压"),
                 T("A single-line diagram from top to bottom. A photovoltaic array, a battery and a wind turbine each stand behind a converter, "
                   "numbered 1, 2 and 3, on a common DC bus. Below the bus the inverter, numbered 4, leads to the AC bus, from which the site "
                   "load hangs and a line leads on to the network.",
                   "一幅自上而下的单线图。光伏阵列、电池和风力机各自经一台变换器接到公共直流母线上，变换器编号为 1、2、3。母线下方编号为 4 的逆变器"
                   "通向交流母线，交流母线上挂着本地负载，并有一条线路通向电网。"))
    sch = Schematic(fig, y=22)
    array = sch.part("pv_module", (3, 5), "down", open_pins=("n",), label=T("PV array", "光伏阵列"), side="above")
    store = sch.part("battery", (10, 5), "down", open_pins=("n",), label=T("battery", "电池"), side="above")
    turbine = sch.part("wind_turbine", (17, 7), "down", label=T("wind turbine", "风力机"), side="above")
    boost = sch.part("converter", (3, 11), inside=("=", "="), label="1", side="left")
    two_way = sch.part("converter", (10, 11), inside=("=", "="), label="2", side="left")
    rectifier = sch.part("converter", (17, 11), inside=("3~", "="), label="3", side="left")
    bar = sch.bus((1, 15), 18, label=T("DC bus", "直流母线"), value=f"{plant.DC_BUS:.0f} V", side="below")
    inverter = sch.part("converter", (10, 19), inside=("=", "3~"), label="4", side="left")
    ac = sch.bus((5, 23), 10, label=T("AC bus", "交流母线"), side="left")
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
    return fig


def fig_coupling() -> Figure:
    fig = Figure(470 if narrow() else 300,
                 T("Coupled on the DC side, the battery shares the inverter; on the AC side, it has its own",
                   "直流侧耦合时电池与阵列共用一台逆变器；交流侧耦合时电池有自己的逆变器"),
                 T("Single-line diagrams of an array and a battery on one AC bus, coupled in the two ways",
                   "阵列和电池接到同一条交流母线的单线图，两种耦合方式"),
                 T("Two single-line diagrams side by side on one AC bus. Left, DC coupling: array and battery each have a DC-DC converter on a "
                   "common DC bus, and one inverter leads to the AC bus. Right, AC coupling: the array has an inverter of its own and the battery "
                   "has an inverter of its own, and both meet on the AC bus.",
                   "同一条交流母线上并排的两幅单线图。左边是直流侧耦合：阵列和电池各经一台直流变换器接到公共直流母线，再由一台逆变器接到交流母线。"
                   "右边是交流侧耦合：阵列有自己的逆变器，电池也有自己的逆变器，两者在交流母线上汇合。"))
    sch = Schematic(fig, y=22)
    ac = sch.bus((0, 20), 26, label=T("AC bus", "交流母线"), side="below")
    a1 = sch.part("pv_module", (2, 4), "down", open_pins=("n",))
    b1 = sch.part("battery", (8, 4), "down", open_pins=("n",))
    c1 = sch.part("converter", (2, 9), inside=("=", "="))
    c2 = sch.part("converter", (8, 9), inside=("=", "="))
    dc = sch.bus((1, 12), 8)
    inv = sch.part("converter", (5, 16), inside=("=", "3~"))
    sch.wire(a1.pin("p"), c1.pin("a"))
    sch.wire(b1.pin("p"), c2.pin("a"))
    sch.wire(c1.pin("b"), dc.point(1))
    sch.wire(c2.pin("b"), dc.point(7))
    sch.wire(dc.point(4), inv.pin("a"))
    sch.wire(inv.pin("b"), ac.point(5))
    sch.label((5, 1), T("DC coupling", "直流侧耦合"), side="above")
    a2 = sch.part("pv_module", (18, 4), "down", open_pins=("n",))
    b2 = sch.part("battery", (24, 4), "down", open_pins=("n",))
    i1 = sch.part("converter", (18, 12), inside=("=", "3~"))
    i2 = sch.part("converter", (24, 12), inside=("=", "3~"))
    sch.wire(a2.pin("p"), i1.pin("a"))
    sch.wire(b2.pin("p"), i2.pin("a"))
    sch.wire(i1.pin("b"), ac.point(18))
    sch.wire(i2.pin("b"), ac.point(24))
    sch.label((21, 1), T("AC coupling", "交流侧耦合"), side="above")
    sch.draw()
    return fig


def texts(hour: float) -> dict:
    row = next(r for r in data()["at_the_steps"] if v(r["hour"]) == hour)
    does, power = row["battery_does"], abs(v(row["battery"]))
    battery = {"discharges": T(f"discharging {kw(power)}", f"放电 {kw(power)}"), "charges": T(f"charging {kw(power)}", f"充电 {kw(power)}"),
               "rests": T("at rest", "静置")}[does]
    if v(row["import"]) > 0.5:
        grid = T(f"import {kw(v(row['import']))}", f"购电 {kw(v(row['import']))}")
    elif v(row["export"]) > 0.5:
        grid = T(f"export {kw(v(row['export']))}", f"上网 {kw(v(row['export']))}")
    else:
        grid = T("no exchange", "无交换")
    return {"array": kw(v(row["array"])), "turbine": kw(v(row["turbine"])), "load": kw(v(row["load"])), "battery": battery, "grid": grid,
            "soc": f"{100 * v(row['state_of_charge']):.0f} %"}


def fig_day(hour: float = 12.0) -> Figure:
    t = texts(hour)
    small = size("small")
    head = small * 4.9
    fig = Figure(head + 110.0 + small * 2.6 + 90.0 + small * 2.0,
                 T("The balance of the DC bus through the day: what the plant lacks or has left goes to the battery first, then to the network",
                   "直流母线一天中的功率平衡：电站的缺额或富余先由电池承担，然后才是电网"),
                 T(f"Power in kW over the {synthetic()}. Above: array, turbine and load. Below: battery (up: discharging) and network (up: import)",
                   f"{synthetic()}中的功率，单位 kW。上：阵列、风力机和负载。下：电池（向上为放电）和电网（向上为购电）"),
                 T("Two plots over 24 hours. Above, the array peaks at noon, the turbine wanders and the load has a small bump in the morning "
                   "and a large one in the evening. Below, the battery discharges in the night until about five, charges from nine to about "
                   "thirteen and discharges again from about sixteen to eighteen; the network supplies the morning and the evening and takes "
                   "the surplus of the afternoon. A vertical line marks one hour.",
                   "两幅 24 小时的图。上图中阵列在正午最大，风力机起伏不定，负载在早晨有一个小峰、傍晚有一个大峰。下图中电池在夜里放电到约 5 时，"
                   "从 9 时充电到约 13 时，约 16 时到 18 时再次放电；电网在早晨和傍晚供电，在下午接收富余。一条竖线标出所选时刻。"), fixed=True)
    fig.text(6.0, small * 1.0, T(f"{hour:g} h: array {t['array']}, turbine {t['turbine']}", f"{hour:g} 时：阵列 {t['array']}，风力机 {t['turbine']}"), "s")
    fig.text(6.0, small * 2.3, T(f"load {t['load']}, battery {t['battery']}", f"负载 {t['load']}，电池{t['battery']}"), "s")
    fig.text(6.0, small * 3.6, T(f"network: {t['grid']}; state of charge {t['soc']}", f"电网：{t['grid']}；荷电状态 {t['soc']}"), "s")
    top = day_plot(fig, head, 110.0, 10.0, [2.0, 4.0, 6.0, 8.0, 10.0])
    top.curve(closed("load"), LOAD)
    top.curve(closed("turbine"), WIND)
    top.curve(closed("array"), PV + " thick")
    low = Plot(fig, 40, head + 110.0 + small * 2.6, 380, 90.0, (0.0, 24.0), (-6.5, 8.5))
    low.grid([-4.0, 0.0, 4.0, 8.0], ["−4", "0", "4", unit("8", "kW")])
    low.curve(steps(closed("exchange")), "ink")
    low.curve(steps(closed("battery")), BATTERY + " thick")
    low.xticks([0.0, 6.0, 12.0, 18.0, 24.0], ["0", "6", "12", "18", "24 h"])
    for plot in (top, low):
        fig.line(plot.px(hour), plot.y, plot.px(hour), plot.y + plot.h, "sec dash")
    fig.cursor = small * 0.4
    fig.legend([("line", PV, T("array", "阵列")), ("line", WIND, T("turbine", "风力机")), ("line", LOAD, T("load", "负载")),
                ("line", BATTERY, T("battery", "电池")), ("line", "ink", T("network", "电网")), ("dash", "sec", T("the hour", "所选时刻"))])
    return fig


def steps(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Quarter-hour values as the staircase they are: each held until the next sample."""
    out = []
    for (t0, x0), (t1, _) in zip(points, points[1:]):
        out += [(t0, x0), (t1, x0)]
    return out


def day_step(hour: float) -> dict:
    t = texts(hour)
    return {
        "number": hour,
        "value": both(lambda: T(f"{hour:g} h", f"{hour:g} 时")),
        "alt": both(lambda: T(f"At {hour:g} h the array delivers {t['array']}, the turbine {t['turbine']} and the load takes {t['load']}. "
                              f"Battery: {texts(hour)['battery']}. Network: {texts(hour)['grid']}. State of charge {t['soc']}.",
                              f"{hour:g} 时，阵列输出 {t['array']}，风力机输出 {t['turbine']}，负载消耗 {t['load']}。"
                              f"电池：{texts(hour)['battery']}。电网：{texts(hour)['grid']}。荷电状态 {t['soc']}。")),
        "readouts": [
            {"label": both(lambda: T("Battery", "电池")), "value": both(lambda: texts(hour)["battery"])},
            {"label": both(lambda: T("Network", "电网")), "value": both(lambda: texts(hour)["grid"])},
            {"label": both(lambda: T("State of charge", "荷电状态")), "value": both(lambda: t["soc"])},
        ],
    }


def fig_soc() -> Figure:
    d = data()
    low, high = (100 * x for x in plant.SOC_WINDOW)
    small = size("small")
    fig = Figure(190, T("The battery is full by early afternoon and spent before the evening peak is over",
                        "电池在午后不久充满，晚高峰还没过完就已用到保留电量"),
                 T(f"State of charge in % over the {synthetic()}; shaded: the hours in which the battery is held",
                   f"{synthetic()}中的荷电状态（%）；阴影：电池被限住的时段"),
                 T(f"A plot of state of charge over 24 hours. It starts at {100 * v(d['day']['state_of_charge_at_midnight']):.0f} per cent, falls to "
                   f"{low:.0f} per cent by about five, stays there until nine, rises to {high:.0f} per cent by about thirteen, stays there until "
                   f"about sixteen, falls to {100 * v(d['day']['state_of_charge_at_the_end']):.0f} per cent by eighteen and stays there to midnight. "
                   "The hours at a limit are shaded.",
                   f"一幅 24 小时的荷电状态图。从 {100 * v(d['day']['state_of_charge_at_midnight']):.0f} % 开始，约 5 时降到 {low:.0f} %，停到 9 时，"
                   f"约 13 时升到 {high:.0f} %，停到约 16 时，18 时降到 {100 * v(d['day']['state_of_charge_at_the_end']):.0f} %，一直停到午夜。"
                   "停在限值上的时段涂了阴影。"))
    plot = Plot(fig, 40, 14, 380, 130, (0.0, 24.0), (0.0, 100.0))
    plot.grid([low, 50.0, high], [f"{low:.0f}", "50", unit(f"{high:.0f}", "%")])
    plot.xaxis()
    rows = lab.the_day()["run"]["rows"]
    for name, cls in (("ceiling", "t2"), ("floor", "t1")):
        start = None
        for row in rows + [{"hour": 24.0, "held": []}]:
            held = name in row["held"]
            if held and start is None:
                start = row["hour"]
            if not held and start is not None:
                plot.band(start, row["hour"], cls)
                start = None
    trace = [(0.0, 100 * rows[0]["soc_before"])] + [(row["hour"] + lab.STEP, 100 * row["soc"]) for row in rows]
    plot.curve(trace, BATTERY + " thick")
    plot.xticks([0.0, 6.0, 12.0, 18.0, 24.0], ["0", "6", "12", "18", "24 h"])
    fig.cursor = small * 0.8
    fig.legend([("line", BATTERY, T("state of charge", "荷电状态")), ("box", "t2", T("full: the surplus is exported", "已充满：富余上网")),
                ("box", "t1", T("empty, or at the reserve of the rule: the deficit is imported", "放空或停在保留电量：缺额靠购电"))])
    return fig


def bars(fig: Figure, rows: list, top: float, y0: float = 4.0, full: float = 330.0) -> float:
    """Stacked horizontal bars with their names above: (name, [(value, class), ...], text)."""
    small = size("small")
    for name, parts, text in rows:
        fig.text(8.0, y0 + small * 0.95, name, "s secf")
        x = 8.0
        for value, cls in parts:
            width = full * value / top
            fig.add(f'<rect x="{x:.2f}" y="{y0 + small * 1.3:.2f}" width="{max(width - 1.0, 0.6):.2f}" height="{small * 0.9:.2f}" rx="1.5" class="{cls}f" style="stroke:none"/>')
            x += width
        fig.see(y0 + small * 2.2)
        fig.text(x + 5.0, y0 + small * 2.1, text, "s num")
        y0 += small * 2.9
    return y0


def fig_shares() -> Figure:
    d = data()
    covered, bare, day = d["load_is_covered_by"], d["without_battery"], d["day"]
    direct, stored, bought = (v(covered[k]) for k in ("plant_directly", "battery", "import"))
    share, share_bare = f"{100 * v(day['self_sufficiency']):.1f} %", f"{100 * v(bare['self_sufficiency']):.1f} %"
    small = size("small")
    fig = Figure(2 * small * 2.9 + 8.0,
                 T("The battery moves energy from the afternoon into the night and the evening, and the import shrinks by that much",
                   "电池把下午的能量搬到夜里和傍晚，购电量就少了这么多"),
                 T(f"Where the {kwh(v(day['load']))} of the load of the {synthetic()} come from, without the battery and with it",
                   f"{synthetic()}中负载的 {kwh(v(day['load']))} 从哪里来：没有电池和有电池"),
                 T(f"Two stacked horizontal bars of equal length. Without the battery: {kwh(direct)} straight from array and turbine and "
                   f"{kwh(v(bare['import']))} imported, a self-sufficiency of {share_bare}. With the battery: {kwh(direct)} straight, {kwh(stored)} "
                   f"through the battery and {kwh(bought)} imported, a self-sufficiency of {share}.",
                   f"两根等长的堆叠横条。没有电池：{kwh(direct)} 直接来自阵列和风力机，{kwh(v(bare['import']))} 靠购电，自给率 {share_bare}。"
                   f"有电池：{kwh(direct)} 直接供给，{kwh(stored)} 经过电池，{kwh(bought)} 靠购电，自给率 {share}。"))
    total = v(day["load"])
    y = bars(fig, [(T(f"without the battery: self-sufficiency {share_bare}", f"没有电池：自给率 {share_bare}"),
                    [(direct, "s2"), (v(bare["import"]), "s3")], ""),
                   (T(f"with the battery: self-sufficiency {share}", f"有电池：自给率 {share}"),
                    [(direct, "s2"), (stored, BATTERY), (bought, "s3")], "")], total * 1.02, full=400.0 if not narrow() else 330.0)
    del y
    fig.cursor = small * 0.6
    fig.legend([("box", "s2f", T(f"straight from array and turbine, {kwh(direct)}", f"阵列和风力机直接供给，{kwh(direct)}")),
                ("box", BATTERY + "f", T(f"through the battery, {kwh(stored)}", f"经过电池，{kwh(stored)}")),
                ("box", "s3f", T(f"imported, {kwh(v(bare['import']))} and {kwh(bought)}", f"购电，{kwh(v(bare['import']))} 和 {kwh(bought)}"))])
    return fig


FIGURES = {"re13-plant": fig_plant, "re13-coupling": fig_coupling, "re13-day": fig_day, "re13-soc": fig_soc, "re13-shares": fig_shares}

INTERACTIVE = {
    "re13-day": {"parameter": {"id": "hour-of-the-day", "kind": "range", "label": lambda: T("Hour of the day", "一天中的时刻")},
                 "steps": lab.HOURS, "default": 12.0, "frame": fig_day, "describe": day_step},
}
