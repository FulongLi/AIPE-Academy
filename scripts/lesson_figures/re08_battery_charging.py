"""Figures of the lesson battery-management-and-charging, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import plant_design as plant  # noqa: E402
import re_battery_charging as lab  # noqa: E402
from figure_tools import Schematic, BlockDiagram, Figure, Plot, size, narrow, T, both, v, unit, sym, MINUS
from _plant import BATTERY

OUT = "assets/renewable-energy/energy-storage"
PREFIX = "re08-"


@functools.lru_cache(maxsize=None)
def data(current: float = lab.PACK["current"]) -> dict:
    return lab.analyse(current=current)


def hm(hours: float) -> str:
    return f"{hours:.2f} h"


def fig_charge() -> Figure:
    d = data()
    c, limits = d["charge"], d["limits"]
    trace = [(v(r["time"]), v(r["current"]), v(r["cell_voltage"])) for r in c["trace"]]
    switch, total = v(c["constant_current"]["time"]), v(c["time_to_full"])
    fig = Figure(250, T("A full charge: constant current until the cell reaches its voltage limit, then that voltage until the current has died away",
                        "一次完整的充电：先恒流，到电池单体达到电压上限；再恒压，到电流衰减下去"),
                 T(f"Charging current in A and cell voltage in V against time, from {100 * v(d['inputs']['start']):.0f} % at {v(c['current']):.0f} A",
                   f"充电电流（A）和单体电压（V）随时间的变化，从 {100 * v(d['inputs']['start']):.0f} % 开始，以 {v(c['current']):.0f} A 充电"),
                 T(f"Two plots over two hours. Above, the current: level at {v(c['current']):.0f} amperes until {switch:.2f} hours, then falling steeply to "
                   f"{v(limits['cut_off_current']):.1f} amperes at {total:.2f} hours. Below, the cell voltage: a quick rise, a long nearly flat stretch, "
                   f"a steep rise to {v(limits['cell_voltage_max']):.2f} volts at {switch:.2f} hours, and level from there.",
                   f"两幅两小时的图。上图是电流：在 {switch:.2f} 小时之前保持 {v(c['current']):.0f} 安，然后陡降，到 {total:.2f} 小时降为 {v(limits['cut_off_current']):.1f} 安。"
                   f"下图是单体电压：先快速上升，然后是很长的一段几乎水平，在 {switch:.2f} 小时陡升到 {v(limits['cell_voltage_max']):.2f} 伏，此后保持不变。"))
    top = Plot(fig, 40, 14, 380, 80, (0.0, 2.0), (0.0, 30.0))
    top.band(switch, total)
    top.grid([10.0, 20.0, 30.0], ["10", "20", unit("30", "A")])
    top.xaxis()
    top.curve([(t, i) for t, i, _ in trace], BATTERY + " thick")
    low = Plot(fig, 40, 124, 380, 90, (0.0, 2.0), (3.1, 3.7))
    low.band(switch, total)
    low.grid([3.2, 3.4, 3.6], ["3.2", "3.4", unit("3.6", "V")], zero=False)
    low.xaxis()
    low.reference(v(limits["cell_voltage_max"]), T("limit", "上限"))
    low.curve([(t, u) for t, _, u in trace], "s1 thick")
    low.xticks([0.0, 0.5, 1.0, 1.5, 2.0], ["0", "0.5", "1", "1.5", "2 h"])
    fig.cursor = size("small") * 1.6
    fig.legend([("line", BATTERY, T("current", "电流")), ("line", "s1", T("cell voltage", "单体电压")), ("box", "accent", T("constant voltage", "恒压阶段"))])
    return fig


def fig_watch() -> Figure:
    fig = Figure(330 if narrow() else 230,
                 T("The management system measures every cell and may do two things: lower the current, or open the contactor",
                   "电池管理系统测量每个单体，它能做两件事：降低电流，或断开接触器"),
                 T("The battery on one line, with what its management system takes and gives", "电池的单线图，以及电池管理系统取得和给出的信号"),
                 T("A single-line diagram from left to right: the battery, a contactor, the bidirectional converter and the DC bus. A block "
                   "named battery management system below takes cell voltages, temperatures and the current from the battery, and gives a "
                   "current limit to the converter and the command to open to the contactor.",
                   "一幅自左向右的单线图：电池、接触器、双向变换器和直流母线。下方名为电池管理系统的方框从电池取得各单体电压、温度和电流，"
                   "向变换器给出电流限值，向接触器给出断开指令。"))
    sch = Schematic(fig, y=22)
    store = sch.part("battery", (3, 3), "right", open_pins=("n",), label=T("battery", "电池"))
    contactor = sch.part("switch_open", (9, 3), "left", label=T("contactor", "接触器"))
    converter = sch.part("converter", (15, 3), "left", inside=("=", "="), label=T("converter", "变换器"))
    bar = sch.bus((20, 0), 6, "v", label=T("DC bus", "直流母线"), side="above")
    sch.wire(store.pin("p"), contactor.pin("a"))
    sch.wire(contactor.pin("b"), converter.pin("a"))
    sch.wire(converter.pin("b"), bar.point(3))
    sch.box(1, 9, 16, 5, [T("battery", "电池"), T("management", "管理"), T("system", "系统")], "accent f")
    sch.arrow((3, 5), (3, 9), sym("v") + ", " + sym("T") + ", " + sym("i"), side="left", thick=False)
    sch.arrow((9, 9), (9, 4), cls="s1", thick=False)
    sch.arrow((15, 9), (15, 5), cls="s1", thick=False)
    sch.draw()
    fig.cursor = size("small") * 0.5
    fig.legend([("line", "s2", T("measured: cell voltages, temperatures, current", "测量值：单体电压、温度、电流")),
                ("line", "s1", T("current limit, command to open", "电流限值、断开指令"))])
    return fig


def texts(current: float) -> tuple[str, str, str]:
    c = data(current)["charge"]
    return hm(v(c["time_to_full"])), hm(v(c["constant_voltage"]["time"])), f"{100 * v(c['constant_current']['state_of_charge_at_its_end']):.1f} %"


def fig_phases(current: float = lab.PACK["current"]) -> Figure:
    d = data(current)
    c, limits = d["charge"], d["limits"]
    full, held, where = texts(current)
    trace = [(100 * v(r["state_of_charge"]), v(r["current"]), v(r["cell_voltage"])) for r in c["trace"]]
    small = size("small")
    head = small * 6.2
    fig = Figure(head + 70.0 + small * 1.2 + 90.0 + small * 2.0,
                 T("The larger the current, the earlier the cell meets its voltage limit and the longer the last part takes",
                   "电流越大，单体越早碰到电压上限，最后一段花的时间越长"),
                 T("Charging current in A and cell voltage in V against the state of charge in %; dashed: the open-circuit voltage",
                   "充电电流（A）和单体电压（V）随荷电状态（%）的变化；虚线为开路电压"),
                 T("Two plots against the state of charge from 10 to 100 per cent. Above, the current: level, then falling near the end. Below, the "
                   "cell voltage above the dashed open-circuit voltage by a distance that grows with the current; where it meets the limit, "
                   "the current begins to fall.",
                   "两幅随荷电状态（10 % 到 100 %）变化的图。上图是电流：先保持不变，接近充满时下降。下图是单体电压，它高出虚线表示的开路电压，"
                   "电流越大高出越多；它碰到上限的地方，电流开始下降。"), fixed=True)
    fig.text(6.0, small * 1.0, T(f"Charging at {current:g} A", f"以 {current:g} A 充电"), "s")
    fig.text(6.0, small * 2.3, T(f"full after {full}", f"{full} 充满"), "s")
    fig.text(6.0, small * 3.6, T(f"{held} of it at constant voltage", f"其中恒压阶段 {held}"), "s")
    fig.text(6.0, small * 4.9, T(f"the voltage limit is met at {where}", f"在 {where} 时达到电压上限"), "s")
    top = Plot(fig, 40, head, 380, 70, (10.0, 100.0), (0.0, 30.0))
    top.grid([10.0, 20.0, 30.0], ["10", "20", unit("30", "A")])
    top.xaxis()
    top.curve([(s, i) for s, i, _ in trace], BATTERY + " thick")
    low = Plot(fig, 40, head + 70.0 + small * 1.2, 380, 90, (10.0, 100.0), (3.1, 3.7))
    low.grid([3.2, 3.4, 3.6], ["3.2", "3.4", unit("3.6", "V")], zero=False)
    low.xaxis()
    fig.line(low.x, low.py(v(limits["cell_voltage_max"])), low.x + low.w, low.py(v(limits["cell_voltage_max"])), "sec dot")
    fig.text(low.x + 4.0, low.py(v(limits["cell_voltage_max"])) - 3.0, T("voltage limit", "电压上限"), "s secf")
    low.curve([(100 * s, u) for s, u in plant.OCV_CURVE if s >= 0.1], "sec dash")
    low.curve([(s, u) for s, _, u in trace], "s1 thick")
    low.marker(100 * v(c["constant_current"]["state_of_charge_at_its_end"]), v(limits["cell_voltage_max"]), "s1f")
    low.xticks([10.0, 25.0, 50.0, 75.0, 100.0], ["10", "25", "50", "75", "100 %"])
    fig.cursor = small * 0.4
    fig.legend([("line", BATTERY, T("current", "电流")), ("line", "s1", T("cell voltage", "单体电压")), ("dash", "sec", T("open-circuit voltage", "开路电压"))])
    return fig


def phases_step(current: float) -> dict:
    full, held, where = texts(current)
    return {
        "number": current,
        "value": both(lambda: f"{current:g} A"),
        "alt": both(lambda: T(f"Charging at {current:g} A, the cell meets its voltage limit at a state of charge of {where}. The pack is full after {full}, "
                              f"of which {held} pass at constant voltage.",
                              f"以 {current:g} A 充电时，单体在荷电状态为 {where} 时达到电压上限。电池组在 {full} 后充满，其中恒压阶段占 {held}。")),
        "readouts": [
            {"label": both(lambda: T("Time to full", "充满所需时间")), "value": both(lambda: full)},
            {"label": both(lambda: T("Of which at constant voltage", "其中恒压阶段")), "value": both(lambda: held)},
            {"label": both(lambda: T("Voltage limit met at", "达到电压上限时的荷电状态")), "value": both(lambda: where)},
        ],
    }


def fig_balance() -> Figure:
    b = data()["balancing"]
    hours, ahead = v(b["time"]), v(b["cell_ahead_by"])
    fig = Figure(206, T("Passive balancing is slow: a small resistor bleeds the cell that is ahead until the others have caught up",
                        "被动均衡很慢：用一只小电阻给超前的单体放电，直到其他单体赶上"),
                 T(f"Charge by which one cell is ahead of the others, in Ah, against time; balancing current {v(b['balancing_current']):.1f} A",
                   f"某个单体比其他单体多出的电荷量（Ah）随时间的变化；均衡电流 {v(b['balancing_current']):.1f} A"),
                 T(f"Three straight falling lines of the charge by which a cell is ahead against time. The line that starts at {ahead:.0f} ampere-hour "
                   f"reaches zero after {hours:.0f} hours; the one from half an ampere-hour after half that time, the one from two ampere-hours after twice that time.",
                   f"三条随时间下降的直线，表示某个单体多出的电荷量。从 {ahead:.0f} 安时出发的那条在 {hours:.0f} 小时后降到零；"
                   f"从半安时出发的只需一半时间，从 2 安时出发的需要两倍时间。"))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, 20.0), (0.0, 2.2))
    plot.grid([0.5, 1.0, 1.5, 2.0], ["0.5", "1", "1.5", unit("2", "Ah")])
    plot.xaxis()
    for start, cls in ((2.0, "s1"), (0.5, "s3"), (ahead, BATTERY + " thick")):
        plot.curve([(0.0, start), (start / v(b["balancing_current"]), 0.0)], cls)
    plot.marker(hours, 0.0, BATTERY + "f")
    plot.label(hours, 0.0, f"{hours:.0f} h", "start", dx=4.0, dy=-8.0)
    plot.xticks([0.0, 5.0, 10.0, 15.0, 20.0], ["0", "5", "10", "15", "20 h"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s3", T("ahead by 0.5 Ah", "超前 0.5 Ah")), ("line", BATTERY, T(f"ahead by {ahead:.0f} Ah", f"超前 {ahead:.0f} Ah")),
                ("line", "s1", T("ahead by 2 Ah", "超前 2 Ah"))])
    return fig


def fig_control() -> Figure:
    fig = Figure(170, T("One controller for both phases: a voltage loop whose output may not exceed the charging current",
                        "两个阶段用同一个控制器：电压环的输出不得超过充电电流"),
                 T("The control of the bidirectional converter during a charge", "充电时双向变换器的控制"),
                 T("A block diagram in one line. The voltage limit of the cell and the measured cell voltage meet at a summing junction. The "
                   "error passes a PI controller and a limiter, whose output is the reference of the battery current. A second junction compares "
                   "it with the measured current; a PI controller gives the duty cycle of the converter, which sets the battery current, and "
                   "the battery turns that current into its voltage. The current returns to the second junction and the voltage to the first.",
                   "一行排开的框图。单体电压上限与测得的单体电压在求和点相遇。误差经过 PI 控制器和限幅器，限幅器的输出就是电池电流的给定值。"
                   "第二个求和点把它与测得的电流比较；PI 控制器给出变换器的占空比，变换器决定电池电流，电池把电流变成它的电压。"
                   "电流回到第二个求和点，电压回到第一个求和点。"))
    bd = BlockDiagram(fig, y=62)
    bd.signal(sym("v", "max"))
    outer = bd.sum(below=MINUS)
    bd.block("PI", T("voltage", "电压"))
    bd.block(glyph="saturation", sub=T("limit", "限幅"), accent=True)
    bd.signal(sym("i", "*"))
    inner = bd.sum(below=MINUS)
    bd.block("PI", T("current", "电流"))
    bd.signal(sym("d"))
    stage = bd.block(T("converter", "变换器"))
    bd.signal(sym("i"))
    bd.block(T("battery", "电池"))
    bd.signal(sym("v"))
    bd.feedback(to=inner, take=stage)
    bd.feedback(to=outer, level=2)
    bd.draw()
    return fig


FIGURES = {"re08-charge": fig_charge, "re08-watch": fig_watch, "re08-phases": fig_phases, "re08-balance": fig_balance, "re08-control": fig_control}

INTERACTIVE = {
    "re08-phases": {"parameter": {"id": "charging-current", "kind": "range", "label": lambda: T("Charging current", "充电电流")},
                    "steps": lab.CURRENTS, "default": lab.PACK["current"], "frame": fig_phases, "describe": phases_step},
}
