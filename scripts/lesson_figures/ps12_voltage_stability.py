"""Figures of the lesson "Voltage stability: how much power a feeder can deliver" (Power Systems, lesson 12), drawn
from labs/power-systems/ps_voltage_stability.py. Bus 3 behind the grid, T1 and cable A is that of the course network,
an assumed design that describes no real site; every figure is a calculation on it, none is a measurement. The circuit
is drawn with the schematic kit."""
from __future__ import annotations

import functools
import math

import network_design as nd
import ps_voltage_stability as lab
from figure_tools import Figure, Plot, Schematic, T, both, narrow, size, sym, unit, units, v, step_number

OUT = "assets/power-systems/dynamics-and-stability"
PREFIX = "ps12-"
BEYOND = 220e3                    # W: a constant-power load beyond the nose, drawn in the last figure (a variation)
IMPEDANCE_RATIOS = (6.0, 1.0, 0.25)   # loads of constant impedance drawn in the last figure, in multiples of the source impedance


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


def z_source() -> complex:
    return nd.thevenin(3)


def kw(value: float, digits: int = 1) -> str:
    return f"{value / 1e3:.{digits}f} kW"


def kva(value: float, digits: int = 1) -> str:
    return f"{value / 1e3:.{digits}f} kVA"


def pu(value: float) -> str:
    return f"{value:.3f} pu"


def pc(value: float, digits: int = 1) -> str:
    return f"{100.0 * value:.{digits}f} %"


def z_text() -> str:
    z = z_source()
    return f"{z.real:.4f} + j{z.imag:.4f} pu"


@functools.lru_cache(maxsize=None)
def points(power_factor: float) -> tuple[tuple[float, float], ...]:
    """The curve for a signed power factor as (kW, pu)."""
    return tuple((p * nd.S_BASE / 1e3, voltage) for p, voltage in lab.curve(z_source(), lab.angle(power_factor)))


def pf_name(power_factor: float) -> tuple[str, str]:
    if abs(power_factor) == 1.0:
        return ("1.00", "1.00")
    return (f"{abs(power_factor):.2f} lagging", f"{abs(power_factor):.2f} 滞后") if power_factor > 0.0 else (f"{abs(power_factor):.2f} leading", f"{abs(power_factor):.2f} 超前")


# ----------------------------------------------------------------------------- key picture: source, impedance, load

def fig_circuit() -> Figure:
    r = result()
    s = r["source"]
    fig = Figure(250, T("Seen from the load, the whole network is one source behind one impedance",
                        "从负载看过去，整个电网就是一个电源串联一个阻抗"),
                 T("One phase of the path to bus 3 of the course network, per unit on 100 kVA: the grid, T1 and cable A in series, added to one impedance; "
                   "the converter at bus 4 is left out. Assumed data",
                   "课程网络中通往母线 3 的路径（取一相，以 100 kVA 为基准的标幺值）：电网、T1 和电缆 A 串联，合成一个阻抗；母线 4 的变换器未计入。假设数据"),
                 T(f"A circuit from top to bottom. A voltage source of 1 per unit feeds one impedance of {z_text().replace(' pu', '')} per unit, whose lower end is "
                   f"bus 3. At bus 3 a load draws the power p plus j q at the voltage V; an arrow beside the impedance marks the current. "
                   f"The short-circuit power of the bus is {kva(v(s['short_circuit_power']), 0)}.",
                   f"自上而下的一个电路。1 标幺值的电压源经过一个 {z_text().replace(' pu', '')} 标幺值的阻抗，阻抗的下端是母线 3。"
                   f"母线 3 上的负载在电压 V 下吸收功率 p 加 j q；阻抗旁边的箭头标出电流。这条母线的短路容量为 {kva(v(s['short_circuit_power']), 0)}。"))
    sch = Schematic(fig, y=24)
    source = sch.part("source_ac", (2, 4), label=sym("E"), value="1 pu", side="left")
    sch.part("ground", source.pin("n"))
    z = sch.part("impedance", (9, 5), label=sym("z") + " = " + sym("r") + " + j" + sym("x"), accent=True)
    bar = sch.bus((7, 9), 4, label=T("bus 3", "母线 3"), value=sym("V"), side="left")
    sch.wire(source.pin("p"), (2, 1), (9, 1), z.pin("a"))
    sch.wire(z.pin("b"), bar.point(2))
    sch.part("load", bar.point(2), label=T("load", "负载"), value=sym("p") + " + j" + sym("q"))
    sch.arrow((7.5, 3.5), (7.5, 6.5), sym("I"), "s2", side="left")
    sch.draw()
    fig.note(T(f"The impedance, {z_text()}, is the one a three-phase fault at bus 3 sees: a magnitude of {v(s['magnitude']):.4f} pu at {v(s['angle']):.1f} degrees, "
               f"a short-circuit power of {kva(v(s['short_circuit_power']), 0)}. The load draws constant power.",
               f"这个阻抗为 {z_text()}，就是母线 3 三相短路时看到的阻抗：模为 {v(s['magnitude']):.4f} pu，角度 {v(s['angle']):.1f} 度，短路容量 {kva(v(s['short_circuit_power']), 0)}。"
               f"负载吸收恒定的功率。"))
    return fig


# ----------------------------------------------------------------------------- the curve and its two solutions

def fig_curve() -> Figure:
    r = result()
    op, top = r["operating_point"], r["limit"]
    load = v(r["load"]["power"])
    s = size("small")
    fig = Figure(s * 0.8 + 200.0 + s * 2.4, T("Each power below the limit is delivered at two voltages; at the nose the two meet",
                                              "低于极限的每个功率都对应两个电压；两个解在鼻点重合"),
                 T(f"Voltage of bus 3 in per unit against the active power delivered in kW, load at power factor {v(r['inputs']['power_factor']):.1f} lagging, "
                   f"source at 1 pu. A calculation on assumed data, not a measurement",
                   f"母线 3 的电压（标幺值）随输送的有功功率（kW）的变化，负载功率因数 {v(r['inputs']['power_factor']):.1f}（滞后），电源为 1 pu。基于假设数据的计算结果，不是测量值"),
                 T(f"A curve shaped like a nose lying on its side. Its upper branch falls from 1 per unit at no load, slowly at first and then steeply; "
                   f"its lower branch rises from zero; the two meet at the nose, {kw(v(top['power']))} at {pu(v(top['voltage']))}. A dashed vertical line at "
                   f"{kw(load, 0)} crosses the upper branch at {pu(v(op['upper']))} and the lower branch at {pu(v(op['lower']))}.",
                   f"一条像横放的鼻子的曲线。上半支从空载时的 1 标幺值开始下降，先慢后陡；下半支从零开始上升；两支在鼻点相遇，鼻点为 {kw(v(top['power']))}、{pu(v(top['voltage']))}。"
                   f"{kw(load, 0)} 处的竖直虚线与上半支交于 {pu(v(op['upper']))}，与下半支交于 {pu(v(op['lower']))}。"))
    plot = Plot(fig, 44, s * 0.8, 380, 200, (0.0, 240.0), (0.0, 1.1))
    plot.grid([0.0, 0.25, 0.5, 0.75, 1.0], ["0", "0.25", "0.50", "0.75", unit("1.00", "pu")], zero=False)
    plot.xticks([0, 40, 80, 120, 160, 200, 240], ["0", "40", "80", "120", "160", "200", unit("240", "kW")])
    fig.line(plot.px(load / 1e3), plot.y, plot.px(load / 1e3), plot.y + plot.h, "sec dash")
    plot.curve(points(nd.LOAD_POWER_FACTOR), "s1 thick")
    plot.xaxis()
    plot.marker(load / 1e3, v(op["upper"]), "s1f")
    plot.marker(load / 1e3, v(op["lower"]), "s1f")
    plot.marker(v(top["power"]) / 1e3, v(top["voltage"]), "s1f")
    plot.label(load / 1e3, v(op["upper"]), pu(v(op["upper"])), dx=units(8), dy=-units(8), cls="s num")
    plot.label(load / 1e3, v(op["lower"]), pu(v(op["lower"])), dx=units(8), dy=-s * 1.6, cls="s num")
    plot.label(v(top["power"]) / 1e3, v(top["voltage"]), T("nose", "鼻点"), anchor="end", dx=-units(10), dy=-s * 0.35, cls="s")
    plot.label(v(top["power"]) / 1e3, v(top["voltage"]), f"{kw(v(top['power']))}, {pu(v(top['voltage']))}", anchor="end", dx=-units(10), dy=s * 0.9, cls="s num")
    plot.label(240.0, 0.92, T("upper solutions", "上半支：高电压解"), anchor="end", cls="s secf")
    plot.label(240.0, 0.04, T("lower solutions", "下半支：低电压解"), anchor="end", cls="s secf")
    fig.note(T(f"At {kw(load, 0)} the upper solution carries {v(op['current_upper']):.1f} A, the lower one {v(op['current_lower']):.0f} A: "
               f"the same power at {v(op['current_lower']) / v(op['current_upper']):.0f} times the current, because the voltage is that many times smaller.",
               f"在 {kw(load, 0)} 处，高电压解的电流为 {v(op['current_upper']):.1f} A，低电压解为 {v(op['current_lower']):.0f} A：功率相同，电流是 {v(op['current_lower']) / v(op['current_upper']):.0f} 倍，因为电压小了同样的倍数。"))
    return fig


# ----------------------------------------------------------------------------- the limit against the short-circuit power

def fig_limit() -> Figure:
    r = result()
    unity = next(row for row in r["against_power_factor"] if row["sense"] == "unity")
    half, top, short = r["reactive_source"], r["limit"], v(r["source"]["short_circuit_power"])
    s = size("small")
    pitch = 42.0
    rows = [(T("short-circuit power of bus 3", "母线 3 的短路容量"), short, "s2f", kva(short, 0)),
            (T("pure reactance at unity power factor", "同样大小的纯电抗、功率因数为 1 时的极限"), v(half["limit"]), "s3f",
             f"{kw(v(half['limit']), 0)} ({pc(v(half['share_of_short_circuit_power']), 0)})"),
            (T("this path at unity power factor", "本路径、功率因数为 1 时的极限"), v(unity["limit"]), "s1f",
             f"{kw(v(unity['limit']))} ({pc(v(unity['share_of_short_circuit_power']))})"),
            (T("this path at 0.9 lagging", "本路径、功率因数 0.9（滞后）时的极限"), v(top["power"]), "s1f",
             f"{kw(v(top['power']))} ({kva(v(top['apparent']))}: {pc(v(top['share_of_short_circuit_power']))})"),
            (T("the load of the design", "课程设计的负载"), v(r["load"]["power"]), "s4f", kw(v(r["load"]["power"]), 0))]
    fig = Figure(s * 1.4 + pitch * len(rows) + s * 2.2, T("The limit is a share of the short-circuit power: half of it at unity power factor behind a pure reactance, "
                                                            "about a quarter on this path",
                                                          "极限是短路容量的一个份额：纯电抗、功率因数为 1 时是一半，在这条路径上约四分之一"),
                 T("Short-circuit power of bus 3 in kVA and the largest active power in kW that the bus can draw, with the apparent power at the limit as a share of "
                   "the short-circuit power. The pure reactance has the magnitude of this path's impedance: a variation, not part of the design. Calculated from assumed data, not measured",
                   "母线 3 的短路容量（kVA）和这条母线最多能吸收的有功功率（kW），括号内是极限处的视在功率占短路容量的份额。纯电抗的大小取本路径阻抗的模：这是一种变化，不属于课程设计。由假设数据计算，不是测量值"),
                 T(f"Five horizontal bars on one scale from 0 to 1000. The short-circuit power of bus 3, {kva(short, 0)}. The limit behind a pure reactance of the same "
                   f"magnitude at unity power factor, {kw(v(half['limit']), 0)}, half of it; a leading load could draw more. The limit of this path at unity power factor, {kw(v(unity['limit']))}. "
                   f"The limit of this path at power factor 0.9 lagging, {kw(v(top['power']))}, an apparent power of {kva(v(top['apparent']))} or "
                   f"{pc(v(top['share_of_short_circuit_power']))} of the short-circuit power. The load of the design, {kw(v(r['load']['power']), 0)}.",
                   f"同一刻度（0 到 1000）上的五条水平条形。母线 3 的短路容量 {kva(short, 0)}。同样大小的纯电抗、功率因数为 1 时的极限 {kw(v(half['limit']), 0)}，是它的一半；超前的负载还能更多。"
                   f"本路径、功率因数为 1 时的极限 {kw(v(unity['limit']))}。本路径、功率因数 0.9（滞后）时的极限 {kw(v(top['power']))}，视在功率 {kva(v(top['apparent']))}，"
                   f"占短路容量的 {pc(v(top['share_of_short_circuit_power']))}。课程设计的负载 {kw(v(r['load']['power']), 0)}。"))
    plot = Plot(fig, 58.0, s * 1.4, 372.0, pitch * len(rows), (0.0, 1300.0), (0.0, 1.0))
    ticks = [0.0, 250.0, 500.0, 750.0, 1000.0]
    for value in ticks:
        fig.line(plot.px(value), plot.y - 4.0, plot.px(value), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, [f"{value:g}" for value in ticks])
    plot.xaxis()
    bar = pitch - s * 1.5 - 8.0
    for k, (name, value, cls, tail) in enumerate(rows):
        y = plot.y + k * pitch
        fig.text(plot.x, y + s * 1.0, name, "s")
        fig.fill_rect(plot.px(0.0), y + s * 1.5, plot.px(value / 1e3) - plot.px(0.0), bar, cls)
        fig.text(plot.px(value / 1e3) + units(6), y + s * 1.5 + bar / 2 + s * 0.35, tail, "s num")
    return fig


# ----------------------------------------------------------------------------- the power factor (interactive)

@functools.lru_cache(maxsize=None)
def pf_row(power_factor: float) -> dict:
    return next(row for row in result()["against_power_factor"] if v(row["signed_power_factor"]) == power_factor)


def pf_readouts(power_factor: float) -> list[tuple[tuple[str, str], tuple[str, str]]]:
    row = pf_row(power_factor)
    limit, voltage, share = kw(v(row["limit"])), pu(v(row["voltage"])), pc(v(row["share_of_short_circuit_power"]))
    return [(("Largest power", "最大功率"), (limit, limit)), (("Voltage at the limit", "极限处的电压"), (voltage, voltage)),
            (("Share of the short-circuit power", "占短路容量的份额"), (share, share))]


def fig_power_factor(power_factor: float | None = None) -> Figure:
    power_factor = nd.LOAD_POWER_FACTOR if power_factor is None else power_factor
    row = pf_row(power_factor)
    values = pf_readouts(power_factor)
    name = pf_name(power_factor)
    st, s = size("text"), size("small")
    plot_top, plot_h = s * 0.8, 190.0
    height = plot_top + plot_h + s * 2.4 + st * 1.5 * 3 + 4.0
    apparent = kva(v(row["apparent"]))
    fig = Figure(height, T("Reactive power supplied at the bus moves the nose to the right and up: more power, and a limit at a higher voltage",
                           "在母线上就地提供无功，鼻点向右、向上移动：能送的功率更大，极限处的电压也更高"),
                 T("Voltage of bus 3 in per unit against the active power delivered in kW, for eight power factors seen by the feeder; the chosen one in blue, "
                   "the others grey. Source at 1 pu. Calculated from assumed data, not measured",
                   "母线 3 的电压（标幺值）随输送的有功功率（kW）的变化，对应馈线看到的八个功率因数；选中的一条为蓝色，其余为灰色。电源为 1 pu。由假设数据计算，不是测量值"),
                 T(f"Eight nose-shaped curves that start together at 1 per unit and no load; the further the power factor moves from lagging to leading, the further "
                   f"right and the higher the nose lies. The curve for a power factor of {name[0]} is drawn thick: its nose is at {values[0][1][0]} and "
                   f"{values[1][1][0]}, an apparent power of {apparent}, {values[2][1][0]} of the short-circuit power.",
                   f"八条鼻形曲线，都从空载时的 1 标幺值出发；功率因数从滞后变到超前，鼻点就越靠右、越高。功率因数 {name[1]} 的曲线用粗线画出：它的鼻点在 {values[0][1][1]}、"
                   f"{values[1][1][1]}，视在功率 {apparent}，占短路容量的 {values[2][1][1]}。"), fixed=True)
    plot = Plot(fig, 44, plot_top, 380, plot_h, (0.0, 300.0), (0.0, 1.1))
    plot.grid([0.0, 0.25, 0.5, 0.75, 1.0], ["0", "0.25", "0.50", "0.75", unit("1.00", "pu")], zero=False)
    plot.xticks([0, 50, 100, 150, 200, 250, 300], ["0", "50", "100", "150", "200", "250", unit("300", "kW")])
    for step in lab.POWER_FACTORS:
        if step != power_factor:
            plot.curve(points(step), "zero thin")
    plot.curve(points(power_factor), "s1 thick")
    plot.xaxis()
    plot.marker(v(row["limit"]) / 1e3, v(row["voltage"]), "s1f")
    lines = [T(f"power factor {name[0]}", f"功率因数 {name[1]}"),
             T(f"limit: {values[0][1][0]} at {values[1][1][0]}", f"极限：{values[0][1][1]}，电压 {values[1][1][1]}"),
             T(f"{apparent}: {values[2][1][0]} of short-circuit power", f"{apparent}：短路容量的 {values[2][1][1]}")]
    y = plot_top + plot_h + s * 2.4
    for line in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, line, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", "s1", T("the chosen power factor, with its nose", "选中的功率因数及其鼻点")),
                ("line", "zero", T("the other seven, 0.80 lagging to 0.95 leading", "其余七个，从 0.80 滞后到 0.95 超前"))])
    return fig


def pf_step(power_factor: float) -> dict:
    row = pf_row(power_factor)
    values = pf_readouts(power_factor)
    name = pf_name(power_factor)
    apparent = kva(v(row["apparent"]))
    return {
        "number": step_number(-math.tan(lab.angle(power_factor))),   # ascending from lagging to leading; for the order only
        "value": both(lambda: T(*name)),
        "alt": both(lambda: T(f"Power factor {name[0]}: the nose of the curve lies at {values[0][1][0]} and {values[1][1][0]}; the apparent power there is "
                              f"{apparent}, {values[2][1][0]} of the short-circuit power of the bus.",
                              f"功率因数 {name[1]}：曲线的鼻点在 {values[0][1][1]}、{values[1][1][1]}；那里的视在功率为 {apparent}，占母线短路容量的 {values[2][1][1]}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: T(*value))} for label, value in values],
    }


# ----------------------------------------------------------------------------- what binds first

def fig_binding() -> Figure:
    r = result()
    b, top = r["binding"], r["limit"]
    edge = v(b["voltage_band"]["limit"])
    s = size("small")
    fig = Figure(s * 0.8 + 190.0 + s * 2.4, T("In this network the voltage band and the current ratings bind long before the nose",
                                              "在这个电网中，远在鼻点之前，电压允许范围和额定电流就已经起约束作用"),
                 T(f"Upper solutions of the voltage of bus 3 in per unit against the active power in kW, power factor {v(r['inputs']['power_factor']):.1f} lagging, "
                   f"with the power at which each limit of the design is reached. The limits are assumed; a calculation, not a measurement",
                   f"母线 3 电压的高电压解（标幺值）随有功功率（kW）的变化，功率因数 {v(r['inputs']['power_factor']):.1f}（滞后），并标出达到课程设计各项限值时的功率。"
                   f"这些限值都是假设值；计算结果，不是测量值"),
                 T(f"The upper branch of the curve from no load to the nose, with four points marked on it. At {kw(v(b['voltage_band']['power']))} the voltage "
                   f"reaches the lower edge of the band, {edge:.2f} per unit, drawn as a dashed line. At {kw(v(b['transformer_current']['power']))} the current "
                   f"reaches the rated current of T1, at {kw(v(b['cable_current']['power']))} the rating of the cable. The nose lies far to the right, at "
                   f"{kw(v(top['power']))}.",
                   f"曲线的上半支，从空载到鼻点，上面标出四个点。在 {kw(v(b['voltage_band']['power']))} 处电压到达允许范围的下限 {edge:.2f} 标幺值（用虚线画出）。"
                   f"在 {kw(v(b['transformer_current']['power']))} 处电流达到 T1 的额定电流，在 {kw(v(b['cable_current']['power']))} 处达到电缆的载流量。"
                   f"鼻点远在右边，为 {kw(v(top['power']))}。"))
    plot = Plot(fig, 44, s * 0.8, 380, 190, (0.0, 240.0), (0.4, 1.05))
    plot.grid([0.5, 0.6, 0.7, 0.8, 0.9, 1.0], ["0.50", "0.60", "0.70", "0.80", "0.90", unit("1.00", "pu")], zero=False)
    plot.xticks([0, 40, 80, 120, 160, 200, 240], ["0", "40", "80", "120", "160", "200", unit("240", "kW")])
    fig.line(plot.x, plot.py(edge), plot.x + plot.w, plot.py(edge), "sec dash")
    upper = [point for point in points(nd.LOAD_POWER_FACTOR)[:61]]
    plot.curve(upper, "s1 thick")
    plot.xaxis()
    marks = [(b["voltage_band"], "above"), (b["transformer_current"], "below"), (b["cable_current"], "above"), ({"power": top["power"], "voltage": top["voltage"]}, "left")]
    for row, where in marks:
        x, y = v(row["power"]) / 1e3, v(row["voltage"])
        plot.marker(x, y, "s1f")
        if where == "above":
            plot.label(x, y, kw(v(row["power"])), dx=units(7), dy=-units(8), cls="s num")
        elif where == "below":
            plot.label(x, y, kw(v(row["power"])), anchor="end", dx=-units(7), dy=s * 1.1, cls="s num")
        else:
            plot.label(x, y, kw(v(row["power"])), anchor="end", dx=-units(10), dy=s * 0.35, cls="s num")
    fig.legend([("line", "s1", T("voltage of bus 3, upper solutions", "母线 3 的电压，高电压解")),
                ("dash", "sec", T(f"lower edge of the assumed band, {edge:.2f} pu", f"假设的允许范围下限 {edge:.2f} pu"))])
    fig.note(T(f"{kw(v(b['voltage_band']['power']))}: the voltage leaves the band. {kw(v(b['transformer_current']['power']))}: the current reaches the rated "
               f"current of T1, {v(b['transformer_current']['limit']):.1f} A. {kw(v(b['cable_current']['power']))}: it reaches the rating of the cable, "
               f"{v(b['cable_current']['limit']):.0f} A. {kw(v(top['power']))}: the nose, where the current would be {v(top['current']):.0f} A.",
               f"{kw(v(b['voltage_band']['power']))}：电压离开允许范围。{kw(v(b['transformer_current']['power']))}：电流达到 T1 的额定电流 "
               f"{v(b['transformer_current']['limit']):.1f} A。{kw(v(b['cable_current']['power']))}：电流达到电缆的载流量 {v(b['cable_current']['limit']):.0f} A。"
               f"{kw(v(top['power']))}：鼻点，那里的电流会是 {v(top['current']):.0f} A。"))
    return fig


# ----------------------------------------------------------------------------- the load against the curve

def impedance_curve(ratio: float, most: float) -> list[tuple[float, float]]:
    """A load of constant impedance in the plane of the curve: its power grows with the square of its voltage."""
    phi = lab.angle(nd.LOAD_POWER_FACTOR)
    per_square = math.cos(phi) / (ratio * abs(z_source())) * nd.S_BASE / 1e3   # kW at 1 pu
    reach = min(1.08, math.sqrt(most / per_square))
    return [(per_square * (reach * k / 40.0) ** 2, reach * k / 40.0) for k in range(41)]


def fig_load() -> Figure:
    r = result()
    op, top = r["operating_point"], r["limit"]
    load = v(r["load"]["power"])
    phi = lab.angle(nd.LOAD_POWER_FACTOR)
    crossings = [lab.impedance_load(z_source(), ratio, phi) for ratio in IMPEDANCE_RATIOS]
    s = size("small")
    fig = Figure(s * 1.8 + 200.0 + s * 2.4, T("A constant impedance always finds a voltage on the curve; a constant power beyond the nose finds none",
                                              "恒阻抗负载总能在曲线上找到一个电压；越过鼻点的恒功率负载一个也找不到"),
                 T(f"The curve of bus 3 (voltage in per unit against active power in kW, power factor {v(r['inputs']['power_factor']):.1f} lagging) with two kinds "
                   f"of load drawn against it. The loads are variations, not part of the design. Calculated from assumed data, not measured",
                   f"母线 3 的曲线（电压为标幺值，有功功率单位为 kW，功率因数 {v(r['inputs']['power_factor']):.1f} 滞后），并画出两类负载的特性。"
                   f"这些负载是变化，不属于课程设计。由假设数据计算，不是测量值"),
                 T(f"The nose-shaped curve with five load lines. Two vertical lines are loads of constant power: the one at {kw(load, 0)} crosses the curve twice, "
                   f"the one at {kw(BEYOND, 0)}, to the right of the nose at {kw(v(top['power']))}, does not cross it. Three parabolas through the origin are loads of "
                   f"constant impedance: each crosses the curve exactly once, the lightest on the upper branch at {kw(crossings[0][0] * nd.S_BASE, 0)}, the one equal "
                   f"in magnitude to the source impedance at the nose, the heaviest on the lower branch at {kw(crossings[2][0] * nd.S_BASE, 0)}.",
                   f"鼻形曲线和五条负载线。两条竖直线是恒功率负载：{kw(load, 0)} 的一条与曲线相交两次；{kw(BEYOND, 0)} 的一条在鼻点（{kw(v(top['power']))}）右边，与曲线不相交。"
                   f"三条过原点的抛物线是恒阻抗负载：每条与曲线恰好相交一次，最轻的在上半支 {kw(crossings[0][0] * nd.S_BASE, 0)} 处，"
                   f"阻抗大小等于电源阻抗的那条正好在鼻点，最重的在下半支 {kw(crossings[2][0] * nd.S_BASE, 0)} 处。"))
    top_y = s * 1.8
    plot = Plot(fig, 44, top_y, 380, 200, (0.0, 260.0), (0.0, 1.1))
    plot.grid([0.0, 0.25, 0.5, 0.75, 1.0], ["0", "0.25", "0.50", "0.75", unit("1.00", "pu")], zero=False)
    plot.xticks([0, 40, 80, 120, 160, 200, 240], ["0", "40", "80", "120", "160", "200", unit("240", "kW")])
    for ratio in IMPEDANCE_RATIOS:
        plot.curve(impedance_curve(ratio, 258.0), "s3")
    for power, cls in ((load, "s2"), (BEYOND, "s2 dash")):
        fig.line(plot.px(power / 1e3), plot.y, plot.px(power / 1e3), plot.y + plot.h, cls)
    plot.curve(points(nd.LOAD_POWER_FACTOR), "s1 thick")
    plot.xaxis()
    for x, y in [(load / 1e3, v(op["upper"])), (load / 1e3, v(op["lower"]))] + [(p * nd.S_BASE / 1e3, voltage) for p, voltage in crossings]:
        plot.marker(x, y, "s1f")
    fig.text(plot.px(load / 1e3), plot.y - s * 0.5, kw(load, 0), "s num", "middle")
    fig.text(plot.px(BEYOND / 1e3), plot.y - s * 0.5, kw(BEYOND, 0), "s num", "middle")
    fig.legend([("line", "s1", T("what the feeder can deliver", "馈线能输送的功率与电压")),
                ("line", "s2", T(f"constant power: {kw(load, 0)}, two crossings", f"恒功率：{kw(load, 0)}，两个交点")),
                ("dash", "s2", T(f"constant power: {kw(BEYOND, 0)}, no crossing", f"恒功率：{kw(BEYOND, 0)}，没有交点")),
                ("line", "s3", T("constant impedance: one crossing each", "恒阻抗：各有一个交点"))])
    fig.note(T(f"The impedances are {', '.join(f'{ratio:g}' for ratio in IMPEDANCE_RATIOS)} times the magnitude of the source impedance, at the same power factor. "
               f"They draw {', '.join(kw(p * nd.S_BASE, 0) for p, _ in crossings)} at {', '.join(pu(voltage) for _, voltage in crossings)}.",
               f"三个阻抗的大小分别是电源阻抗的 {'、'.join(f'{ratio:g}' for ratio in IMPEDANCE_RATIOS)} 倍，功率因数相同。"
               f"它们吸收 {'、'.join(kw(p * nd.S_BASE, 0) for p, _ in crossings)}，电压为 {'、'.join(pu(voltage) for _, voltage in crossings)}。"))
    return fig


FIGURES = {
    "ps12-circuit": fig_circuit,
    "ps12-curve": fig_curve,
    "ps12-limit": fig_limit,
    "ps12-power-factor": fig_power_factor,
    "ps12-binding": fig_binding,
    "ps12-load": fig_load,
}

INTERACTIVE = {
    "ps12-power-factor": {
        "parameter": {"id": "load-power-factor", "kind": "range", "label": lambda: T("Power factor seen by the feeder", "馈线看到的功率因数")},
        "steps": lab.POWER_FACTORS, "default": nd.LOAD_POWER_FACTOR,
        "frame": fig_power_factor, "describe": pf_step,
    },
}
