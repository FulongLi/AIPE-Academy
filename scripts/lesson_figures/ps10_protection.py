"""Figures of the lesson "Overcurrent protection: seeing a fault and clearing it in order" (Power Systems, lesson 10),
drawn from labs/power-systems/ps_protection.py. The course network, the relay law, the pick-up currents and the grading
margin are an assumed design that describes no real site and follows no standard; every figure is a calculation on it,
none is a measurement. The single-line diagram is drawn with the schematic kit."""
from __future__ import annotations

import functools
import math

import network_design as nd
import ps_protection as lab
from figure_tools import Figure, Plot, Schematic, T, both, log_ticks, narrow, size, sym, units, v

OUT = "assets/power-systems/network-analysis"
PREFIX = "ps10-"
DEFAULT = 1300.0   # A: the step of the interactive figure that lies beside the three-phase fault at bus 3


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


def lg(value: float) -> float:
    return math.log10(value)


def amp(value: float, digits: int = 1) -> str:
    """A current as the lesson prints it: kA from 500 A on."""
    return f"{value / 1e3:.2f} kA" if value >= 500.0 else f"{value:.{digits}f} A"


def sec(value: float, digits: int = 3) -> str:
    return f"{value:.{digits}f} s"


def bus(k: int) -> str:
    return T(f"bus {k}", f"母线 {k}")


def curve_points(pickup: float, tms: float, low: float, high: float, top: float, bottom: float = 0.0, count: int = 160) -> list[tuple[float, float]]:
    """Points (log10 of the current, log10 of the time) of a relay curve between two currents, kept between `bottom`
    and `top` seconds: the curve begins exactly where it enters the plot at the top and ends where it leaves it."""
    def current_at(time: float) -> float:
        return pickup * (1.0 + tms * nd.RELAY_A / time) ** (1.0 / nd.RELAY_B)

    start = max(low, current_at(top))
    end = min(high, current_at(bottom)) if bottom > 0.0 else high
    points = []
    for k in range(count + 1):
        current = start * (end / start) ** (k / count)
        points.append((lg(current), lg(lab.operating_time(current, pickup, tms))))
    return points


# ----------------------------------------------------------------------------- key picture: the parts of a protection system

def join(sch: Schematic, a, b) -> None:
    """A wire between two pins, where they do not already meet."""
    if tuple(a) != tuple(b):
        sch.wire(a, b)


def fig_parts() -> Figure:
    r = result()
    relay = r["relay"]
    fig = Figure(640, T("A current transformer measures, a relay decides, a breaker opens: two such sets stand in series between the grid and the load",
                        "电流互感器测量，继电器判断，断路器分闸：电网与负载之间串联着两套这样的装置"),
                 T("Single-line diagram of the course network with its protection: a ring on a line is a current transformer, a small square a circuit breaker. "
                   "Pick-up currents assumed",
                   "带保护的课程网络单线图：线上的圆环是电流互感器，小方框是断路器。动作电流为假设值"),
                 T(f"A single-line diagram from top to bottom. The grid feeds bus 1, a breaker and the transformer T1. Below the transformer a current "
                   f"transformer feeds a relay with a pick-up current of {v(relay['incomer_pickup']):.0f} A, which trips the breaker of the incomer of bus 2. "
                   f"From bus 2 cable A leaves through a second current transformer, a relay with a pick-up current of {v(relay['feeder_pickup']):.0f} A "
                   f"and its breaker, and leads to bus 3, where a fuse stands in front of the load. Cable B leads from bus 2 to bus 4 and the converter.",
                   f"一幅自上而下的单线图。电网接到母线 1，再经断路器接到变压器 T1。变压器下方的电流互感器接到动作电流为 {v(relay['incomer_pickup']):.0f} A 的继电器，"
                   f"继电器使母线 2 进线的断路器跳闸。电缆 A 从母线 2 引出，经过第二只电流互感器、动作电流为 {v(relay['feeder_pickup']):.0f} A 的继电器及其断路器，"
                   f"通向母线 3；母线 3 上负载前面装有熔断器。电缆 B 从母线 2 通向母线 4 和变换器。"))
    sch = Schematic(fig, y=22)
    sch.part("grid", (12, 3), "down", label=T("grid", "电网"), side="left")
    sch.bus((9, 3), 6, label=bus(1), value="11 kV")
    q1 = sch.part("breaker", (12, 6))
    t1 = sch.part("transformer_2w", (12, 11), inside=("delta", "star_earthed"), label=sym("T", "1"))
    ct1 = sch.part("ct", (12, 17), mirror=True, label=T("current transformer", "电流互感器"), side="right")
    q2 = sch.part("breaker", (12, 22), label=T("breaker", "断路器"), side="right")
    sch.box(2, 20, 6, 4, [T("relay", "继电器"), f"{v(relay['incomer_pickup']):.0f} A"])
    bus2 = sch.bus((8, 25), 14, label=bus(2), value="400 V")
    join(sch, (12, 3), q1.pin("a"))
    join(sch, q1.pin("b"), t1.pin("p"))
    join(sch, t1.pin("s"), ct1.pin("a"))
    join(sch, ct1.pin("b"), q2.pin("a"))
    join(sch, q2.pin("b"), bus2.point(4))
    sch.wire(ct1.pin("s"), (5, 17), (5, 20))
    sch.arrow((8, 22), (11.2, 22), T("trip", "跳闸"), "s2", side="below", thick=False)
    ct2 = sch.part("ct", (12, 28), mirror=True)
    q3 = sch.part("breaker", (12, 33))
    sch.box(2, 31, 6, 4, [T("relay", "继电器"), f"{v(relay['feeder_pickup']):.0f} A"])
    cable_a = sch.part("impedance", (12, 38), label=T("cable A", "电缆 A"), side="left")
    bus3 = sch.bus((10, 41), 4, label=bus(3), side="left")
    fuse = sch.part("fuse", (12, 44), label=T("fuse", "熔断器"), side="left")
    load = sch.part("load", (12, 47), label=T("load", "负载"), side="left")
    join(sch, bus2.point(4), ct2.pin("a"))
    join(sch, ct2.pin("b"), q3.pin("a"))
    join(sch, q3.pin("b"), cable_a.pin("a"))
    join(sch, cable_a.pin("b"), bus3.point(2))
    join(sch, bus3.point(2), fuse.pin("a"))
    join(sch, fuse.pin("b"), load.pin("t"))
    sch.wire(ct2.pin("s"), (5, 28), (5, 31))
    sch.arrow((8, 33), (11.2, 33), T("trip", "跳闸"), "s2", side="below", thick=False)
    cable_b = sch.part("impedance", (19, 28), label=T("cable B", "电缆 B"))
    bus4 = sch.bus((17, 31), 4, label=bus(4))
    conv = sch.part("converter", (19, 34), inside=("3~", "="), open_pins=("b",), label=T("converter", "变换器"))
    join(sch, bus2.point(11), cable_b.pin("a"))
    join(sch, cable_b.pin("b"), bus4.point(2))
    join(sch, bus4.point(2), conv.pin("a"))
    sch.draw()
    fig.note(T("An assumed network that describes no real site. The upper relay belongs to the incomer of bus 2, the lower one to cable A; each trips the breaker beside it.",
               "这是一个假设的网络，不代表任何实际场站。上面的继电器属于母线 2 的进线，下面的属于电缆 A；每台继电器使它旁边的断路器跳闸。"))
    return fig


# ----------------------------------------------------------------------------- the pick-up current between load and fault

def fig_window() -> Figure:
    r = result()
    w, faults = r["pickup_window"], r["faults"]
    low, high = v(faults["bus_3_earth"]), v(faults["bus_2_three_phase"])
    s = size("small")
    pitch = 52.0
    top = s * 1.4
    fig = Figure(top + 2 * pitch + s * 2.2, T("Each pick-up current lies above the largest load current and well below the smallest fault current",
                                              "每个动作电流都高于最大负载电流，并远低于最小短路电流"),
                 T("RMS phase currents at 400 V on a logarithmic scale, for each relay: the load currents up to the largest, the pick-up current, and the "
                   "fault currents on cable A fed by the grid. Calculated from assumed data, not measured",
                   "400 V 侧的相电流有效值，对数刻度，每台继电器一行：直到最大值的负载电流、动作电流，以及由电网供电的电缆 A 短路电流。由假设数据计算，不是测量值"),
                 T(f"Two rows on a logarithmic scale of current from 10 A to 10 kA. For the relay of cable A a bar of load currents ends at "
                   f"{amp(v(w['feeder']['largest_load']))}, a mark stands at the pick-up current of {amp(v(w['feeder']['pickup']), 0)}, and a bar of fault "
                   f"currents runs from {amp(low)} to {amp(high)}. For the relay of the incomer the load bar ends at {amp(v(w['incomer']['largest_load']))}, "
                   f"the mark stands at {amp(v(w['incomer']['pickup']), 0)}, and the fault bar is the same.",
                   f"电流对数刻度（10 A 到 10 kA）上的两行。电缆 A 的继电器：负载电流条形止于 {amp(v(w['feeder']['largest_load']))}，动作电流标记在 "
                   f"{amp(v(w['feeder']['pickup']), 0)}，短路电流条形从 {amp(low)} 到 {amp(high)}。进线继电器：负载条形止于 {amp(v(w['incomer']['largest_load']))}，"
                   f"标记在 {amp(v(w['incomer']['pickup']), 0)}，短路电流条形相同。"))
    plot = Plot(fig, 20.0, top, 400.0, 2 * pitch, (1.0, 4.0), (0.0, 1.0))
    log_ticks(plot, [1.0, 2.0, 3.0, 4.0], ["10 A", "100 A", "1 kA", "10 kA"])
    plot.xaxis()
    rows = [(T("relay of cable A", "电缆 A 的继电器"), w["feeder"]), (T("relay of the incomer", "进线继电器"), w["incomer"])]
    bar = pitch - s * 1.5 - 14.0
    for k, (name, row) in enumerate(rows):
        y = top + k * pitch
        load, pickup = v(row["largest_load"]), v(row["pickup"])
        fig.text(plot.x, y + s * 1.0, T(f"{name}: {amp(load)} < {amp(pickup, 0)} < {amp(low)}", f"{name}：{amp(load)} < {amp(pickup, 0)} < {amp(low)}"), "s num")
        fig.fill_rect(plot.px(1.0), y + s * 1.5, plot.px(lg(load)) - plot.px(1.0), bar, "s3f")
        fig.fill_rect(plot.px(lg(low)), y + s * 1.5, plot.px(lg(high)) - plot.px(lg(low)), bar, "s2f")
        fig.line(plot.px(lg(pickup)), y + s * 1.5 - 1.0, plot.px(lg(pickup)), y + s * 1.5 + bar + 5.0, "s1 thick")
        fig.dot(plot.px(lg(pickup)), y + s * 1.5 + bar / 2, "s1f")
    fig.cursor = s * 0.4
    fig.legend([("box", "s3f", T("load currents, up to the largest", "负载电流，直到最大值")), ("dot", "s1f", T("pick-up current", "动作电流")),
                ("box", "s2f", T("fault currents fed by the grid", "电网供电的短路电流"))])
    fig.note(T(f"Largest load: cable A at nominal voltage, the incomer at the rated current of T1. Fault currents from {amp(low)}, one phase to earth at bus 3, "
               f"to {amp(high)}, three phases at bus 2.",
               f"最大负载：电缆 A 按额定电压计算，进线按 T1 的额定电流计算。短路电流从母线 3 单相接地的 {amp(low)} 到母线 2 三相短路的 {amp(high)}。"))
    return fig


# ----------------------------------------------------------------------------- the inverse-time law

def fig_law() -> Figure:
    r = result()
    tms = v(r["settings"]["feeder_tms"])
    a = v(r["relay"]["a"])
    s = size("small")
    fig = Figure(250, T("The larger the current, the sooner the relay operates; the time setting moves the whole curve down",
                        "电流越大，继电器动作越快；时间整定系数使整条曲线向下平移"),
                 T(f"Operating time in s against the multiple M of the pick-up current, both scales logarithmic, for the assumed law of the design with "
                   f"A = {a:.0f} s and B = 1: time setting 1 and time setting {tms:.3f}. Not a measurement",
                   f"动作时间（s）随动作电流倍数 M 的变化，两轴均为对数刻度，采用课程设计假设的规律，A = {a:.0f} s、B = 1：时间整定系数为 1 和 {tms:.3f}。不是测量值"),
                 T(f"Two falling curves of the same shape on logarithmic scales, from just above M = 1 to M = 40. With the time setting 1 the relay "
                   f"takes {a:.0f} s at twice the pick-up current and 1 s at eleven times. With the time setting {tms:.3f} every time is {tms:.3f} of that: "
                   f"{sec(tms * a, 2)} at twice the pick-up current and {sec(tms, 2)} at eleven times. Both curves rise without limit as M comes down to 1.",
                   f"对数刻度上两条形状相同的下降曲线，从略大于 M = 1 到 M = 40。时间整定系数为 1 时，继电器在两倍动作电流下需要 {a:.0f} s，在十一倍时需要 1 s。"
                   f"时间整定系数为 {tms:.3f} 时，每个时间都是它的 {tms:.3f} 倍：两倍动作电流下为 {sec(tms * a, 2)}，十一倍时为 {sec(tms, 2)}。M 降到 1 时两条曲线都无限上升。"))
    plot = Plot(fig, 44.0, s * 1.2, 380.0, 200.0, (0.0, lg(40.0)), (-1.0, 2.0))
    plot.grid([-1.0, 0.0, 1.0, 2.0], ["0.1", "1", "10", "100 s"], zero=False)
    marks = [1.0, 2.0, 5.0, 11.0, 20.0, 40.0]
    log_ticks(plot, [lg(m) for m in marks], [f"{m:g}" for m in marks[:-1]] + [f"M = {marks[-1]:g}"])
    plot.xaxis()
    for setting, cls in ((1.0, "s1"), (tms, "s2")):
        plot.curve(curve_points(1.0, setting, 1.0, 40.0, 100.0), cls + " thick")
        for multiple in (2.0, 11.0):
            plot.marker(lg(multiple), lg(lab.operating_time(multiple, 1.0, setting)), cls + "f")
    plot.label(lg(2.0), lg(a), sec(a, 0), dx=units(8), dy=-units(6), cls="s num")
    plot.label(lg(11.0), 0.0, sec(1.0, 0), dx=units(8), dy=-units(6), cls="s num")
    plot.label(lg(2.0), lg(tms * a), sec(tms * a, 2), anchor="end", dx=-units(8), dy=units(12), cls="s num")
    plot.label(lg(11.0), lg(tms), sec(tms, 2), anchor="end", dx=-units(8), dy=units(12), cls="s num")
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("time setting 1", "时间整定系数 1")), ("line", "s2", T(f"time setting {tms:.3f}, the relay of cable A", f"时间整定系数 {tms:.3f}，电缆 A 的继电器"))])
    fig.note(T("At or below the pick-up current (M = 1) the relay does not operate. The law and its constants are the design's own and are taken from no standard.",
               "电流不超过动作电流（M = 1）时继电器不动作。这条规律及其常数是课程设计自己的假设，不取自任何标准。"))
    return fig


# ----------------------------------------------------------------------------- two relays in series (interactive)

@functools.lru_cache(maxsize=None)
def current_row(current: float) -> dict:
    return next(row for row in result()["against_current"] if v(row["current"]) == current)


def grading_readouts(current: float) -> list[tuple[tuple[str, str], tuple[str, str]]]:
    row = current_row(current)
    first = (sec(v(row["feeder_time"])),) * 2
    second = (sec(v(row["incomer_time"])),) * 2 if row["incomer_operates"] else ("does not operate", "不动作")
    gap = (sec(v(row["margin"])),) * 2 if "margin" in row else ("does not apply", "不适用")
    return [(("Relay of cable A operates after", "电缆 A 的继电器动作时间"), first), (("Incomer relay operates after", "进线继电器动作时间"), second),
            (("Margin between the two", "两者之间的时间级差"), gap)]


def verdict(current: float) -> tuple[str, str]:
    row = current_row(current)
    asked = f"{nd.GRADING_MARGIN:.1f} s"
    if not row["incomer_operates"]:
        return (f"below the incomer's pick-up of {nd.INCOMER_PICKUP:.0f} A", f"低于进线继电器的动作电流 {nd.INCOMER_PICKUP:.0f} A")
    if row["keeps_margin"]:
        return (f"the margin of {asked} is kept", f"满足 {asked} 的时间级差")
    return (f"shorter than the margin of {asked}", f"小于要求的时间级差 {asked}")


def fig_grading(current: float | None = None) -> Figure:
    current = DEFAULT if current is None else current
    r, row = result(), current_row(current)
    settings, faults = r["settings"], r["faults"]
    values = grading_readouts(current)
    st, s = size("text"), size("small")
    plot_h = 210.0
    top = s * 1.2
    height = top + plot_h + s * 2.4 + st * 1.5 * 4 + 4.0
    low, high = v(faults["bus_3_earth"]), v(faults["bus_2_three_phase"])
    fig = Figure(height, T("For every fault current the relay of cable A operates first; the margin to the incomer relay shrinks as the current grows",
                           "对任何短路电流，电缆 A 的继电器都先动作；电流越大，它与进线继电器之间的时间级差越小"),
                 T(f"Operating time in s of the two relays against the fault current that both carry, both scales logarithmic; time settings "
                   f"{v(settings['feeder_tms']):.3f} and {v(settings['incomer_tms']):.3f}, graded at {amp(v(settings['graded_at']))}. Shaded: the fault currents on cable A. "
                   f"Calculated from assumed data, not measured",
                   f"两台继电器的动作时间（s）随两者共同流过的短路电流的变化，两轴均为对数刻度；时间整定系数为 {v(settings['feeder_tms']):.3f} 和 "
                   f"{v(settings['incomer_tms']):.3f}，在 {amp(v(settings['graded_at']))} 处整定。阴影：电缆 A 上的短路电流范围。由假设数据计算，不是测量值"),
                 T(f"Two falling curves on logarithmic scales of current, 100 A to 5 kA, and time, 0.1 s to 100 s. The curve of the relay of cable A "
                   f"rises without limit at its pick-up current of {nd.FEEDER_PICKUP:.0f} A, the curve of the incomer relay lies above it and rises at "
                   f"{nd.INCOMER_PICKUP:.0f} A. A shaded band marks the fault currents on cable A, {amp(low)} to {amp(high)}. At {current:.0f} A the relay "
                   f"of cable A operates after {values[0][1][0]}; the incomer relay: {values[1][1][0]}; margin: {values[2][1][0]}; {verdict(current)[0]}.",
                   f"电流（100 A 到 5 kA）和时间（0.1 s 到 100 s）对数刻度上的两条下降曲线。电缆 A 继电器的曲线在其动作电流 {nd.FEEDER_PICKUP:.0f} A 处无限上升；"
                   f"进线继电器的曲线在它上方，在 {nd.INCOMER_PICKUP:.0f} A 处上升。阴影带标出电缆 A 上的短路电流范围，{amp(low)} 到 {amp(high)}。"
                   f"在 {current:.0f} A 时，电缆 A 的继电器动作时间为 {values[0][1][1]}；进线继电器：{values[1][1][1]}；时间级差：{values[2][1][1]}；{verdict(current)[1]}。"), fixed=True)
    plot = Plot(fig, 44.0, top, 380.0, plot_h, (2.0, lg(5000.0)), (-1.0, 2.0))
    plot.band(lg(low), lg(high))
    plot.grid([-1.0, 0.0, 1.0, 2.0], ["0.1", "1", "10", "100 s"], zero=False)
    ticks = [100.0, 200.0, 500.0, 1000.0, 2000.0, 5000.0]
    log_ticks(plot, [lg(t) for t in ticks], ["100", "200", "500", "1000", "2000", "5000 A"])
    plot.xaxis()
    plot.curve(curve_points(nd.FEEDER_PICKUP, v(settings["feeder_tms"]), 100.0, 5000.0, 100.0, 0.1), "s1 thick")
    plot.curve(curve_points(nd.INCOMER_PICKUP, v(settings["incomer_tms"]), 100.0, 5000.0, 100.0, 0.1), "s2 thick")
    fig.line(plot.px(lg(current)), plot.y, plot.px(lg(current)), plot.y + plot.h, "sec dash")
    plot.marker(lg(current), lg(v(row["feeder_time"])), "s1f")
    if row["incomer_operates"]:
        plot.marker(lg(current), lg(v(row["incomer_time"])), "s2f")
    lines = [T(f"{current:.0f} A: relay of cable A after {values[0][1][0]}", f"{current:.0f} A：电缆 A 的继电器 {values[0][1][1]}"),
             T(f"incomer relay: {values[1][1][0]}", f"进线继电器：{values[1][1][1]}"),
             T(f"margin: {values[2][1][0]}", f"时间级差：{values[2][1][1]}"),
             T(*verdict(current))]
    y = top + plot_h + s * 2.4
    for line in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, line, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", "s1", T(f"relay of cable A, pick-up {nd.FEEDER_PICKUP:.0f} A", f"电缆 A 的继电器，动作电流 {nd.FEEDER_PICKUP:.0f} A")),
                ("line", "s2", T(f"incomer relay, pick-up {nd.INCOMER_PICKUP:.0f} A", f"进线继电器，动作电流 {nd.INCOMER_PICKUP:.0f} A")),
                ("dash", "sec", T("the fault current of this step", "本步的短路电流"))])
    return fig


def grading_step(current: float) -> dict:
    values = grading_readouts(current)
    name = f"{current:.0f} A"
    return {
        "number": current,
        "value": both(lambda: name),
        "alt": both(lambda: T(f"Fault current of {name} through both relays: the relay of cable A operates after {values[0][1][0]}; the incomer relay: "
                              f"{values[1][1][0]}; margin: {values[2][1][0]}; {verdict(current)[0]}.",
                              f"两台继电器流过 {name} 的短路电流：电缆 A 的继电器动作时间为 {values[0][1][1]}；进线继电器：{values[1][1][1]}；"
                              f"时间级差：{values[2][1][1]}；{verdict(current)[1]}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: T(*value))} for label, value in values],
    }


# ----------------------------------------------------------------------------- where the margin is smallest

def fig_margin() -> Figure:
    r = result()
    settings, again, faults = r["settings"], r["regraded"], r["faults"]
    low, high, far = v(faults["bus_3_earth"]), v(faults["bus_2_three_phase"]), v(faults["bus_3_three_phase"])
    asked = v(r["relay"]["grading_margin"])
    first, second = r["checks_at"], again["checks_at"]
    s = size("small")
    fig = Figure(240, T("The margin is smallest at the largest fault current, so that is where two relays are graded",
                        "短路电流最大时时间级差最小，所以两台继电器要在那里整定"),
                 T(f"Margin in s between the two relays against the fault current on cable A, logarithmic scale of current: incomer time setting "
                   f"{v(settings['incomer_tms']):.3f}, graded at bus 3, and {v(again['incomer_tms']):.3f}, graded at bus 2. Calculated from assumed data, not measured",
                   f"两台继电器之间的时间级差（s）随电缆 A 上短路电流的变化，电流为对数刻度：进线继电器的时间整定系数为 {v(settings['incomer_tms']):.3f}"
                   f"（在母线 3 整定）和 {v(again['incomer_tms']):.3f}（在母线 2 整定）。由假设数据计算，不是测量值"),
                 T(f"Two falling curves of the margin between {amp(low)} and {amp(high)}, with a dashed line at the margin asked for, {asked:.1f} s. "
                   f"Graded for the three-phase fault at bus 3, the margin is {sec(v(first['earth']['margin']))} at the earth fault there, "
                   f"{sec(v(first['grading']['margin']))} at {amp(far)} and only {sec(v(first['largest']['margin']))} at {amp(high)}, below the line. "
                   f"Graded at {amp(high)}, the margin is {sec(v(second['largest']['margin']))} there and {sec(v(second['grading']['margin']))} at {amp(far)}: "
                   f"above the line everywhere.",
                   f"{amp(low)} 到 {amp(high)} 之间两条下降的时间级差曲线，虚线是要求的时间级差 {asked:.1f} s。按母线 3 三相短路整定时，该处单相接地时的级差为 "
                   f"{sec(v(first['earth']['margin']))}，{amp(far)} 时为 {sec(v(first['grading']['margin']))}，{amp(high)} 时只有 {sec(v(first['largest']['margin']))}，"
                   f"低于虚线。按 {amp(high)} 整定时，该处级差为 {sec(v(second['largest']['margin']))}，{amp(far)} 时为 {sec(v(second['grading']['margin']))}：处处高于虚线。"))
    plot = Plot(fig, 44.0, s * 2.4, 380.0, 180.0, (lg(700.0), lg(3600.0)), (0.0, 2.0))
    plot.grid([0.0, 0.5, 1.0, 1.5, 2.0], ["0", "0.5", "1.0", "1.5", "2.0 s"])
    ticks = [700.0, 1000.0, 1500.0, 2000.0, 3000.0]
    log_ticks(plot, [lg(t) for t in ticks], ["700", "1000", "1500", "2000", "3000 A"])
    plot.xaxis()
    for current, name in ((low, T("bus 3, earth", "母线 3 接地")), (far, T("bus 3", "母线 3")), (high, T("bus 2", "母线 2"))):
        fig.line(plot.px(lg(current)), plot.y, plot.px(lg(current)), plot.y + plot.h, "sec thin")
        fig.text(plot.px(lg(current)), plot.y - s * 0.6, name, "s secf", "middle")
    fig.line(plot.x, plot.py(asked), plot.x + plot.w, plot.py(asked), "sec dash")
    feeder = v(settings["feeder_tms"])
    for tms, cls, row in ((v(again["incomer_tms"]), "s2", second), (v(settings["incomer_tms"]), "s1", first)):
        plot.curve([(lg(c), lab.margin(c, feeder, tms)) for c in (low * (high / low) ** (k / 120) for k in range(121))], cls + " thick")
        for key in ("earth", "grading", "largest"):
            plot.marker(lg(v(row[key]["current"])), v(row[key]["margin"]), cls + "f")
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T(f"graded at bus 3: {sec(v(first['earth']['margin']))}, {sec(v(first['grading']['margin']))}, {sec(v(first['largest']['margin']))}",
                                 f"在母线 3 整定：{sec(v(first['earth']['margin']))}、{sec(v(first['grading']['margin']))}、{sec(v(first['largest']['margin']))}")),
                ("line", "s2", T(f"graded at bus 2: {sec(v(second['earth']['margin']))}, {sec(v(second['grading']['margin']))}, {sec(v(second['largest']['margin']))}",
                                 f"在母线 2 整定：{sec(v(second['earth']['margin']))}、{sec(v(second['grading']['margin']))}、{sec(v(second['largest']['margin']))}")),
                ("dash", "sec", T(f"margin asked for, {asked:.1f} s (assumed)", f"要求的时间级差 {asked:.1f} s（假设值）"))])
    fig.note(T(f"The three values of each curve are the margins at the three marked faults, from left to right. The relay of cable A keeps its time setting of {feeder:.3f}.",
               f"每条曲线的三个数值是三个标出的故障处的时间级差，自左向右。电缆 A 的继电器保持时间整定系数 {feeder:.3f}。"))
    return fig


# ----------------------------------------------------------------------------- a fault fed by the converter alone

def fig_island() -> Figure:
    r = result()
    island, w, faults = r["island"], r["pickup_window"], r["faults"]
    rated = v(island["converter_rated_current"])
    # Each row: its name and its value at the left, on the line of its own dot.
    rows = [(T("fault, converter alone", "变换器单独供电的故障"), v(island["fault_current"]), "s4", 1),
            (T("converter, rated", "变换器的额定电流"), rated, "s3", 1),
            (T("pick-up, cable A", "电缆 A 继电器动作电流"), v(w["feeder"]["pickup"]), "s1", 0),
            (T("pick-up, incomer", "进线继电器动作电流"), v(w["incomer"]["pickup"]), "s1", 0),
            (T("smallest grid fault", "电网供电最小短路电流"), v(faults["bus_3_earth"]), "s2", 1)]
    s = size("small")
    pitch = 56.0 if narrow() else 40.0     # two lines of text beside every row
    top = s * 1.2
    fig = Figure(top + pitch * len(rows) + s * 2.2, T("A fault fed by the converter alone draws little more than its rated current, far below both pick-up currents",
                                                       "仅由变换器供电的故障，电流只比它的额定电流略大，远低于两个动作电流"),
                 T(f"RMS phase currents at 400 V on a logarithmic scale; the converter limits its current to {v(island['current_limit']):.1f} times its rated "
                   f"current, an assumed limit. A calculation, not a measurement",
                   f"400 V 侧的相电流有效值，对数刻度；变换器把电流限制在额定电流的 {v(island['current_limit']):.1f} 倍，这是假设的限值。计算结果，不是测量值"),
                 T(f"Five rows on a logarithmic scale of current from 10 A to 10 kA, each named at the left and with one dot. The fault fed by the converter "
                   f"alone stands at {amp(v(island['fault_current']))}, just right of the converter's rated current of {amp(rated)}; the two pick-up currents "
                   f"stand at {amp(v(w['feeder']['pickup']), 0)} and {amp(v(w['incomer']['pickup']), 0)}, and the smallest fault fed by the grid at "
                   f"{amp(v(faults['bus_3_earth']))}. A shaded band covers the currents below the lower pick-up current; the converter's fault lies inside it.",
                   f"电流对数刻度（10 A 到 10 kA）上的五行，每行左边写着名称，行上有一个点。仅由变换器供电的故障位于 {amp(v(island['fault_current']))}，"
                   f"紧挨在变换器额定电流 {amp(rated)} 的右边；两个动作电流位于 {amp(v(w['feeder']['pickup']), 0)} 和 {amp(v(w['incomer']['pickup']), 0)}，"
                   f"电网供电的最小短路电流位于 {amp(v(faults['bus_3_earth']))}。阴影带覆盖低于较低动作电流的范围，变换器供电的故障电流落在其中。"))
    left = 196.0 if narrow() else 176.0
    plot = Plot(fig, left, top, 420.0 - left, pitch * len(rows), (1.0, 4.0), (0.0, 1.0))
    log_ticks(plot, [1.0, 2.0, 3.0, 4.0], ["10 A", "100 A", "1 kA", "10 kA"])
    plot.xaxis()
    plot.band(1.0, lg(v(w["feeder"]["pickup"])))
    for k, (name, value, cls, digits) in enumerate(rows):
        y = top + k * pitch + pitch * 0.5
        fig.line(plot.x, y, plot.x + plot.w, y, "grid thin")
        fig.text(6.0, y - s * 0.15, name, "s")
        fig.text(6.0, y + s * 1.05, amp(value, digits), "s num")
        fig.dot(plot.px(lg(value)), y, cls + "f")
    fig.cursor = s * 0.4
    fig.legend([("box", "accent", T("below both pick-up currents: no overcurrent relay operates", "低于两个动作电流：过电流继电器都不动作"))])
    fig.note(T(f"The converter's {amp(v(island['fault_current']))} is {v(island['current_limit']):.1f} times its rated {amp(rated)} and {v(island['feeder_multiple']):.2f} of the lower "
               f"pick-up current: no overcurrent relay of this network operates. "
               f"The grid feeds about {v(island['grid_fault_over_converter_fault']):.0f} times as much into the same cable.",
               f"变换器的 {amp(v(island['fault_current']))} 是它额定电流 {amp(rated)} 的 {v(island['current_limit']):.1f} 倍，是较低动作电流的 {v(island['feeder_multiple']):.2f} 倍："
               f"本网络的过电流继电器都不动作。电网向同一条电缆提供的短路电流约是它的 {v(island['grid_fault_over_converter_fault']):.0f} 倍。"))
    return fig


FIGURES = {
    "ps10-parts": fig_parts,
    "ps10-window": fig_window,
    "ps10-law": fig_law,
    "ps10-grading": fig_grading,
    "ps10-margin": fig_margin,
    "ps10-island": fig_island,
}

INTERACTIVE = {
    "ps10-grading": {
        "parameter": {"id": "fault-current", "kind": "range", "label": lambda: T("Fault current through both relays", "流过两台继电器的短路电流")},
        "steps": lab.CURRENTS, "default": DEFAULT,
        "frame": fig_grading, "describe": grading_step,
    },
}
