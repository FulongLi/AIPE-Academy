"""Figures of the lesson "Pre-charge and converter protection" (standard library only).

Every figure is a calculation of labs/power-electronics/practice_protection.py with its assumed values: nothing is
measured, nothing imitates an instrument and nothing is traced. The pre-charge arrangement is a circuit and is drawn
with the schematic kit.
"""
from __future__ import annotations

import math
from functools import lru_cache

import practice_protection as pp
from figure_tools import DEGREE, MU, OMEGA, Figure, Plot, Schematic, T, both, narrow, size, sym, unit, units, v

OUT = "assets/power-electronics/prototype-and-measurement"
PREFIX = "p5-"


@lru_cache(maxsize=None)
def lab() -> dict:
    return pp.analyse()


def loop_resistance() -> float:
    return v(lab()["direct_connection"]["loop_resistance"])


def ms(seconds: float, digits: int = 1) -> str:
    return f"{seconds * 1e3:.{digits}f} ms"


def us(seconds: float, digits: int = 1) -> str:
    return f"{seconds * 1e6:.{digits}f} {MU}s"


def reference_at_right(plot: Plot, value: float, label: str, above: bool = True) -> None:
    """A dashed reference line named at its right end, where the curves of the figure leave room."""
    plot.reference(value)
    s = size("small")
    plot.label(plot.xr[1], value, label, "end", -units(4), -s * 0.45 if above else s * 1.1, "s secf")


# ----------------------------------------------------------------------------- 1 the key picture

LOG_TIME = (-5.0, math.log10(0.3))
DECADES = ((-5.0, f"10 {MU}s"), (-4.0, f"100 {MU}s"), (-3.0, "1 ms"), (-2.0, "10 ms"), (-1.0, "100 ms"))


def log_time_axis(plot: Plot, labels: bool) -> None:
    for k, (value, label) in enumerate(DECADES):
        plot.fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
    if labels:
        shown = [(value, label) for k, (value, label) in enumerate(DECADES) if not narrow() or k % 2 == 0]
        plot.xticks([value for value, _ in shown], [label for _, label in shown])


def log_times(points: int = 700) -> list[float]:
    return [10.0 ** (LOG_TIME[0] + (LOG_TIME[1] - LOG_TIME[0]) * k / (points - 1)) for k in range(points)]


def fig_precharge() -> Figure:
    r = lab()
    d, p = r["direct_connection"], r["precharge"]
    volts, c, resistance = pp.V_DC, v(r["inputs"]["dc_link_capacitance"]), v(p["resistance"])
    fig = Figure(size("small") * 4.6 + 208.0,
                 T(f"Straight onto the empty capacitor: {v(d['peak_current']):.0f} A and {v(d['peak_capacitor_voltage']):.0f} V. "
                   f"Through {resistance:.0f} {OMEGA}: {v(p['peak_current']):.1f} A and no overshoot",
                   f"直接接到空电容上：{v(d['peak_current']):.0f} A、{v(d['peak_capacitor_voltage']):.0f} V；"
                   f"经 {resistance:.0f} {OMEGA} 电阻：{v(p['peak_current']):.1f} A，没有过冲"),
                 T("Model result: capacitor voltage in V (above) and current in kA (below) against the time after switching on, logarithmic time axis",
                   "模型结果：电容电压（上，V）和电流（下，kA）随接通后时间的变化，时间轴为对数坐标"),
                 T("Two plots over a logarithmic time axis from ten microseconds to 0.3 seconds. Without a resistor the capacitor "
                   "voltage shoots past 800 volts to about 1210 volts within a quarter of a millisecond and rings, and the current "
                   "swings to about 4100 amperes. Through the pre-charge resistor the voltage rises smoothly over tens of "
                   "milliseconds and the current stays so small that it cannot be told from the zero line.",
                   "对数时间轴（10 微秒到 0.3 秒）上的两幅图。不加电阻时，电容电压在四分之一毫秒内冲过 800 伏到约 1210 伏并振荡，"
                   "电流摆到约 4100 安。经预充电电阻时，电压在几十毫秒内平滑上升，电流小到与零线分不开。"))
    s = size("small")
    top = Plot(fig, 44, s * 1.0, 380, 104, LOG_TIME, (0.0, 1400.0))
    top.grid([0.0, 400.0, 800.0, 1200.0], ["0", "400", "800", unit("1200", "V")])
    log_time_axis(top, False)
    low = Plot(fig, 44, s * 2.4 + 104.0, 380, 104, LOG_TIME, (-3200.0, 4800.0))
    low.grid([-2000.0, 0.0, 2000.0, 4000.0], ["\u22122", "0", "2", unit("4", "kA")])
    log_time_axis(low, True)
    times = log_times()
    direct = [pp.ring_state(volts, pp.L_SOURCE, loop_resistance(), c, t) for t in times]
    charge = [pp.precharge_state(volts, resistance, c, t) for t in times]
    top.curve([(math.log10(t), u) for t, (_, u) in zip(times, direct)], "s2 thick")
    top.curve([(math.log10(t), u) for t, (_, u, _) in zip(times, charge)], "s1 thick")
    low.curve([(math.log10(t), i) for t, (i, _) in zip(times, direct)], "s2 thick")
    low.curve([(math.log10(t), i) for t, (i, _, _) in zip(times, charge)], "s1 thick")
    top.marker(math.log10(v(p["time_to_close"])), v(p["close_at"]), "s1f")
    fig.cursor = s * 1.6
    fig.legend([("line", "s2", T(f"direct: peak {v(d['peak_current']):.0f} A, {v(d['peak_capacitor_voltage']):.0f} V",
                                 f"直接接通：峰值 {v(d['peak_current']):.0f} A、{v(d['peak_capacitor_voltage']):.0f} V")),
                ("line", "s1", T(f"through {resistance:.0f} {OMEGA}: peak {v(p['peak_current']):.1f} A",
                                 f"经 {resistance:.0f} {OMEGA}：峰值 {v(p['peak_current']):.1f} A")),
                ("dot", "s1f", T(f"main contactor closes: {v(p['close_at']):.0f} V after {ms(v(p['time_to_close']))}",
                                 f"主接触器闭合：{ms(v(p['time_to_close']))} 后达到 {v(p['close_at']):.0f} V"))])
    fig.note(T(f"Assumed, describes no product: {c * 1e6:.0f} {MU}F, source behind {pp.L_SOURCE * 1e6:.0f} {MU}H and "
               f"{loop_resistance() * 1e3:.0f} m{OMEGA}. A calculation, not a measurement.",
               f"假设值，不对应任何产品：{c * 1e6:.0f} {MU}F，电源串联 {pp.L_SOURCE * 1e6:.0f} {MU}H 和 "
               f"{loop_resistance() * 1e3:.0f} m{OMEGA}。计算结果，不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- 2 the arrangement

def fig_arrangement() -> Figure:
    r = lab()
    c, resistance = v(r["inputs"]["dc_link_capacitance"]), v(r["precharge"]["resistance"])
    fig = Figure(190.0, T("The pre-charge relay and its resistor lie in parallel with the main contactor",
                          "预充电继电器与电阻串联后，并联在主接触器两端"),
                 T("Circuit of the model: the path from the DC source to the DC-link capacitor of the inverter, both contacts drawn open",
                   "模型的电路：从直流电源到逆变器直流母线电容的通路，两个触点均画为断开"),
                 T("A circuit on one horizontal line: a DC source with its cable inductance, a fuse and the main contactor lead to "
                   "the DC-link capacitor, the bleeder resistor across it and the inverter. Around the main contactor lies a "
                   "branch with the pre-charge relay in series with the pre-charge resistor, which is highlighted.",
                   "排在一条水平线上的电路：直流电源经电缆电感、熔断器和主接触器，接到直流母线电容、与电容并联的放电电阻和逆变器。"
                   "主接触器两端跨接一条支路，由预充电继电器与预充电电阻串联而成，电阻被突出显示。"))
    sch = Schematic(fig, y=74)
    source = sch.part("source_dc", (0, 4), label=sym("V"), side="left")
    cable = sch.part("inductor", (4, 0), "left", label=sym("L", "s"))
    fuse = sch.part("fuse", (10, 0), "left", label=sym("F"), side="below")
    main = sch.part("switch_open", (19, 0), "left", label=sym("K", "2"), side="below")
    relay = sch.part("switch_open", (16, -4), "left", label=sym("K", "1"))
    resistor = sch.part("resistor", (22, -4), "left", label=sym("R"), accent=True)
    capacitor = sch.part("capacitor", (28, 4), label=sym("C"))
    bleeder = sch.part("resistor", (32, 4), label=sym("R", "b"))
    sch.box(36, -1, 10, 10, [T("inverter", "逆变器")])
    sch.wire(source.pin("p"), (0, 0), cable.pin("a"))
    sch.wire(cable.pin("b"), fuse.pin("a"))
    sch.wire(fuse.pin("b"), main.pin("a"))
    sch.wire((13, 0), (13, -4), relay.pin("a"))
    sch.wire(relay.pin("b"), resistor.pin("a"))
    sch.wire(resistor.pin("b"), (25, -4), (25, 0))
    sch.wire(main.pin("b"), (36, 0))
    sch.wire(source.pin("n"), (0, 8), (36, 8))
    sch.wire((28, 0), capacitor.pin("a"))
    sch.wire(capacitor.pin("b"), (28, 8))
    sch.wire((32, 0), bleeder.pin("a"))
    sch.wire(bleeder.pin("b"), (32, 8))
    sch.draw()
    fig.note(T(f"Assumed, describes no product: R = {resistance:.0f} {OMEGA}, C = {c * 1e6:.0f} {MU}F, bleeder Rb = {pp.R_BLEEDER / 1e3:.0f} k{OMEGA}. "
               "The pre-charge relay K1 closes first; the main contactor K2 closes when the link is nearly charged. F is the fuse, Ls the cable inductance.",
               f"假设值，不对应任何产品：R = {resistance:.0f} {OMEGA}，C = {c * 1e6:.0f} {MU}F，放电电阻 Rb = {pp.R_BLEEDER / 1e3:.0f} k{OMEGA}。"
               "预充电继电器 K1 先闭合；母线接近充满时主接触器 K2 闭合。F 为熔断器，Ls 为电缆电感。"))
    return fig


# ----------------------------------------------------------------------------- 3 the energy does not depend on R (interactive)

R_RANGE = (math.log10(8.0), math.log10(600.0))


def resistance_row(resistance: float) -> dict:
    return next(row for row in lab()["against_resistance"]["rows"] if abs(v(row["resistance"]) - resistance) < 1e-9)


def energy_texts(resistance: float) -> tuple[str, str, str]:
    row = resistance_row(resistance)
    return f"{v(row['peak_current']):.1f} A", ms(v(row["time_to_close"])), f"{v(row['energy_in_resistor']):.1f} J"


def fig_energy(resistance: float = pp.R_PRECHARGE) -> Figure:
    r = lab()
    c, close = v(r["inputs"]["dc_link_capacitance"]), v(r["inputs"]["close_share"])
    peak, time, energy = energy_texts(resistance)
    s = size("small")
    fig = Figure(s * 3.4 + 150.0 + s * 2.0,
                 T("The resistance sets the peak current and the time; the energy in the resistor is always the same",
                   "电阻决定峰值电流和时间；电阻吸收的能量始终不变"),
                 T(f"Model result: peak current in A, time to the closing threshold in ms and energy in the resistor in J against the resistance in {OMEGA}; logarithmic axes",
                   f"模型结果：峰值电流（A）、到闭合阈值的时间（ms）和电阻吸收的能量（J）与电阻值（{OMEGA}）的关系；对数坐标"),
                 T("Three lines against the pre-charge resistance on logarithmic axes: the peak current falls as the resistance "
                   "grows, the time to the closing threshold rises in proportion to it, and the energy absorbed by the resistor "
                   "is a horizontal line at about 150 joules.",
                   "对数坐标上随预充电电阻变化的三条线：电阻增大时峰值电流下降，到闭合阈值的时间与电阻成正比上升，"
                   "电阻吸收的能量是一条约 150 焦的水平线。"), fixed=True)
    plot = Plot(fig, 44, s * 3.4, 380, 150, R_RANGE, (0.0, 3.0))
    plot.grid([0.0, 1.0, 2.0, 3.0], ["1", "10", "100", "1000"], zero=False)
    for value in pp.RESISTANCES:
        fig.line(plot.px(math.log10(value)), plot.y, plot.px(math.log10(value)), plot.y + plot.h, "grid thin")
    labels = [f"{value:.0f}" for value in pp.RESISTANCES]
    labels[-1] = unit(labels[-1], OMEGA)
    plot.xticks([math.log10(value) for value in pp.RESISTANCES], labels)
    plot.xaxis()
    ends = (10.0 ** R_RANGE[0], 10.0 ** R_RANGE[1])
    for key, scale, cls in (("peak_current", 1.0, "s1"), ("time_to_close", 1e3, "s2"), ("energy_in_resistor", 1.0, "s3")):
        plot.curve([(math.log10(x), math.log10(scale * pp.precharge(pp.V_DC, x, c, close)[key])) for x in ends], f"{cls} thick")
        plot.marker(math.log10(resistance), math.log10(scale * v(resistance_row(resistance)[key])), f"{cls}f")
    fig.text(6.0, s * 1.0, T(f"{resistance:.0f} {OMEGA}: peak {peak}, closes after {time}", f"{resistance:.0f} {OMEGA}：峰值 {peak}，{time} 后闭合"), "s")
    fig.text(6.0, s * 2.35, T(f"energy in the resistor {energy}", f"电阻吸收的能量 {energy}"), "s secf")
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T("peak current, A", "峰值电流，A")), ("line", "s2", T("time to the threshold, ms", "到阈值的时间，ms")),
                ("line", "s3", T("energy in the resistor, J", "电阻吸收的能量，J"))])
    return fig


def describe_energy(resistance: float) -> dict:
    peak, time, energy = energy_texts(resistance)
    row = resistance_row(resistance)
    return {
        "number": resistance,
        "value": both(lambda: f"{resistance:.0f} {OMEGA}"),
        "alt": both(lambda: T(f"Pre-charge resistance {resistance:.0f} ohms: peak current {v(row['peak_current']):.1f} amperes, closing threshold "
                              f"reached after {v(row['time_to_close']) * 1e3:.1f} milliseconds, energy in the resistor "
                              f"{v(row['energy_in_resistor']):.1f} joules, the same as at every other resistance.",
                              f"预充电电阻 {resistance:.0f} 欧：峰值电流 {v(row['peak_current']):.1f} 安，{v(row['time_to_close']) * 1e3:.1f} 毫秒后"
                              f"达到闭合阈值，电阻吸收的能量 {v(row['energy_in_resistor']):.1f} 焦，与其他阻值时相同。")),
        "readouts": [
            {"label": both(lambda: T("Peak current", "峰值电流")), "value": both(lambda: peak)},
            {"label": both(lambda: T("Time to the closing threshold", "到闭合阈值的时间")), "value": both(lambda: time)},
            {"label": both(lambda: T("Energy in the resistor", "电阻吸收的能量")), "value": both(lambda: energy)},
        ],
    }


# ----------------------------------------------------------------------------- 4 a fault during pre-charge

def fig_timeout() -> Figure:
    r = lab()
    p, f = r["precharge"], r["fault_during_precharge"]
    c, resistance = v(r["inputs"]["dc_link_capacitance"]), v(p["resistance"])
    power, timeout, rating = v(f["power_in_resistor"]), v(f["timeout"]), v(f["pulse_rating"])
    fig = Figure(size("small") * 3.0 + 170.0,
                 T(f"With the link shorted the resistor takes {power / 1e3:.1f} kW: the time-out must come before its pulse rating",
                   f"母线短路时电阻承受 {power / 1e3:.1f} kW：必须在超过其脉冲能量额定值之前超时切断"),
                 T("Model result: energy absorbed by the pre-charge resistor in J against the time in ms, healthy and with a shorted link",
                   "模型结果：正常预充电与母线短路时，预充电电阻吸收的能量（J）随时间（ms）的变化"),
                 T("Energy in the pre-charge resistor against time up to 200 milliseconds. In a healthy pre-charge the energy levels "
                   "off near 150 joules. With the link shorted it rises as a straight line, passes about 1350 joules at the time-out "
                   "near 99 milliseconds and would cross the dashed line of the pulse rating at 2000 joules after about 147 milliseconds.",
                   "预充电电阻吸收的能量随时间的变化（到 200 毫秒）。正常预充电时能量在约 150 焦处趋平。母线短路时能量沿直线上升，"
                   "在约 99 毫秒的超时时刻达到约 1350 焦，约 147 毫秒后会越过 2000 焦的脉冲额定值虚线。"))
    s = size("small")
    plot = Plot(fig, 44, s * 1.0, 380, 170, (0.0, 0.2), (0.0, 2500.0))
    plot.band(timeout, 0.2, "t2")
    plot.grid([0.0, 500.0, 1000.0, 1500.0, 2000.0], ["0", "500", "1000", "1500", ""])
    plot.xaxis()
    plot.xticks([0.0, 0.05, 0.1, 0.15, 0.2], ["0", "50", "100", "150", unit("200", "ms")])
    plot.reference(rating, T(f"pulse rating {rating:.0f} J", f"脉冲额定值 {rating:.0f} J"))
    end = min(0.2, 2500.0 / power)
    plot.curve([(0.0, 0.0), (timeout, power * timeout)], "s2 thick")
    plot.curve([(timeout, power * timeout), (end, power * end)], "s2 dash")
    plot.curve([(0.2 * k / 200, pp.precharge_state(pp.V_DC, resistance, c, 0.2 * k / 200)[2]) for k in range(201)], "s1 thick")
    plot.marker(timeout, power * timeout, "s2f")
    plot.marker(v(p["time_to_close"]), v(p["energy_in_resistor_at_close"]), "s1f")
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T(f"healthy: {v(p['energy_in_resistor']):.1f} J in all, contactor closes after {ms(v(p['time_to_close']))}",
                                 f"正常：共 {v(p['energy_in_resistor']):.1f} J，{ms(v(p['time_to_close']))} 后接触器闭合")),
                ("line", "s2", T(f"shorted link: {v(f['energy_at_timeout']):.0f} J at the time-out of {ms(v(f['timeout']))}",
                                 f"母线短路：{ms(v(f['timeout']))} 超时时为 {v(f['energy_at_timeout']):.0f} J")),
                ("box", "t2", T("after the time-out: the relay is open", "超时之后：继电器已断开"))])
    fig.note(T(f"Without a time-out the rating would be passed after {ms(v(f['time_to_pulse_rating']))}. Pulse rating and time-out are assumed; a calculation, not a measurement.",
               f"没有超时保护时，{ms(v(f['time_to_pulse_rating']))} 后就会超过额定值。脉冲额定值和超时时间为假设值；计算结果，不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- 5 overcurrent

def fig_overcurrent() -> Figure:
    o = lab()["overcurrent"]
    hard, soft = o["hardware_trip"], o["sampled_trip"]
    start, slope, limit = v(o["largest_normal_peak"]), v(o["current_slope"]), v(o["limit"])
    fig = Figure(size("small") * 3.0 + 170.0,
                 T(f"The current keeps rising during the delay: {v(hard['peak_current']):.1f} A with a comparator, "
                   f"{v(soft['peak_current']):.1f} A with a sampled trip",
                   f"延迟期间电流继续上升：用比较器时到 {v(hard['peak_current']):.1f} A，用采样判断时到 {v(soft['peak_current']):.1f} A"),
                 T(f"Model result: phase current in A against the time in {MU}s after an output is shorted to a DC rail behind its inductor",
                   f"模型结果：某相输出在电感之后对直流母线短路后，相电流（A）随时间（{MU}s）的变化"),
                 T("Phase current against time after a fault. The current rises as a straight line from about 30 amperes and "
                   "crosses the dashed threshold. With a hardware comparator the bridge is off 8 microseconds later, at about 45 "
                   "amperes, below the dashed limit at 60 amperes, and the line ends there. With a trip sampled once per switching period the current rises "
                   "for about 200 microseconds more and ends above 100 amperes, far above the limit.",
                   "故障后相电流随时间的变化。电流从约 30 安沿直线上升并越过阈值虚线。用硬件比较器时，8 微秒后逆变桥关断，线到此为止，电流约 45 安，"
                   "低于 60 安的限值虚线。若每个开关周期采样一次再判断，电流还要再上升约 200 微秒，超过 100 安，远高于限值。"))
    s = size("small")
    span = 300e-6
    plot = Plot(fig, 44, s * 1.0, 380, 170, (0.0, span), (0.0, 120.0))
    plot.grid([0.0, 20.0, 40.0, 60.0, 80.0, 100.0, 120.0], ["0", "20", "", "", "80", "100", unit("120", "A")])
    plot.xaxis()
    plot.xticks([0.0, 100e-6, 200e-6, 300e-6], ["0", "100", "200", unit("300", MU + "s")])
    plot.reference(limit, T(f"limit {limit:.0f} A", f"限值 {limit:.0f} A"))
    reference_at_right(plot, v(o["threshold"]), T(f"threshold {v(o['threshold']):.0f} A", f"阈值 {v(o['threshold']):.0f} A"), above=False)
    for path, cls in ((soft, "s2"), (hard, "s1")):
        stop = v(path["time_from_fault_to_off"])
        plot.curve([(0.0, start), (stop, pp.fault_current(start, slope, stop, stop))], f"{cls} thick")
        plot.marker(stop, v(path["peak_current"]), f"{cls}f")
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T(f"comparator, {us(v(hard['delay']), 0)} delay: {v(hard['peak_current']):.1f} A",
                                 f"比较器，延迟 {us(v(hard['delay']), 0)}：{v(hard['peak_current']):.1f} A")),
                ("line", "s2", T(f"sampled, {us(v(soft['delay']), 0)} delay: {v(soft['peak_current']):.1f} A",
                                 f"采样判断，延迟 {us(v(soft['delay']), 0)}：{v(soft['peak_current']):.1f} A"))])
    fig.note(T(f"Slope {slope / 1e6:.2f} A/{MU}s; the sensor may trip as late as {v(o['trips_at_the_latest_at']):.1f} A. Above the limit the "
               "inductor saturates and the real current rises faster than drawn. Each line ends where the bridge is off: the current then "
               "freewheels and decays slowly. Assumed delays, not a measurement.",
               f"斜率 {slope / 1e6:.2f} A/{MU}s；传感器最迟在 {v(o['trips_at_the_latest_at']):.1f} A 时动作。超过限值后电感饱和，"
               "实际电流比图中上升得更快。每条线画到逆变桥关断为止：此后电流续流并缓慢衰减。延迟为假设值，不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- 6 the voltage ladder

def fig_voltage_ladder() -> Figure:
    o = lab()["overvoltage"]
    rows = (
        (T("blocking voltage of the device", "器件的阻断电压"), v(o["blocking_voltage"]), 0, False),
        (T("design limit of the device", "器件的设计限值"), v(o["design_limit"]), 0, False),
        (T("peak at the device, with turn-off overshoot", "器件上的峰值，含关断过冲"), v(o["peak_at_the_device"]), 1, False),
        (T("link when the bridge stops", "逆变桥停止开关时的母线电压"), v(o["link_when_the_bridge_stops"]), 1, False),
        (T("overvoltage threshold", "过压阈值"), v(o["threshold"]), 0, True),
        (T("highest normal link voltage", "正常运行的最高母线电压"), v(o["highest_normal"]), 0, False),
        (T("nominal link voltage", "额定母线电压"), v(o["nominal"]), 0, False),
    )
    s = size("small")
    pitch = s * 2.55
    height = pitch * len(rows) + s * 1.6
    fig = Figure(height, T(f"The threshold sits between the highest normal voltage and what the device still tolerates with the overshoot on top",
                           "阈值位于正常运行的最高电压与器件在叠加过冲后仍能承受的电压之间"),
                 T("Model result: the levels of the DC link and of the device in V, to scale on the horizontal axis",
                   "模型结果：直流母线和器件的各个电压水平（V），横轴按比例"),
                 T("Seven voltage levels as points on one horizontal axis from 800 to 1200 volts: the nominal link voltage at 800, the "
                   "highest normal voltage at 840, the overvoltage threshold at 880, the link when the bridge stops near 894, the peak "
                   "at the device near 935, the design limit at 960 and the blocking voltage at 1200.",
                   "一条 800 到 1200 伏的横轴上的七个电压水平：额定母线电压 800，正常运行的最高电压 840，过压阈值 880，"
                   "逆变桥停止开关时的母线电压约 894，器件上的峰值约 935，设计限值 960，阻断电压 1200。"))
    left, right, low, high = 14.0, 404.0, 780.0, 1220.0
    px = lambda value: left + (right - left) * (value - low) / (high - low)
    ticks = (800.0, 900.0, 1000.0, 1100.0, 1200.0)
    base = pitch * len(rows) + s * 0.2
    for tick in ticks:
        fig.line(px(tick), s * 0.3, px(tick), base, "grid thin")
        fig.text(px(tick), base + s * 1.15, unit(f"{tick:.0f}", "V") if tick == ticks[-1] else f"{tick:.0f}", "s secf num", "end" if tick == ticks[-1] else "middle")
    for k, (name, value, digits, accent) in enumerate(rows):
        y = pitch * k + s * 1.1
        if accent:
            fig.rect(4.0, y - s * 1.0, 432.0, pitch - s * 0.15, "accent f", 3)
        fig.text(8.0, y, name, "s")
        line = y + s * 0.85
        fig.line(left, line, px(value), line, "zero thin")
        fig.dot(px(value), line, "s2f" if accent else "s1f")
        if value > 1100.0:   # no room at the right of the point: the value stands above it
            fig.text(px(value) + units(6), y, f"{value:.{digits}f} V", "s num", "end")
        else:
            fig.text(px(value) + units(8), line + s * 0.35, f"{value:.{digits}f} V", "s num")
    fig.note(T(f"The overshoot of {v(o['turn_off_overshoot']):.1f} V comes on top of the link voltage. From the peak at the device it is "
               f"{v(o['margin_to_design_limit']):.1f} V to the design limit. Assumed thresholds and delays, not a measurement.",
               f"{v(o['turn_off_overshoot']):.1f} V 的过冲叠加在母线电压之上。器件上的峰值距设计限值 {v(o['margin_to_design_limit']):.1f} V。"
               "阈值和延迟为假设值，不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- 7 the sensor is not at the junction

def fig_temperature() -> Figure:
    t = lab()["overtemperature"]
    over, at = t["overload"], t["overload"]["at_the_trip"]
    sink, junction, extra = v(t["sink_at_rated_load"]), v(t["junction_at_rated_load"]), v(over["extra_loss_per_device"])
    swing_before, swing = v(over["ripple_peak_above_mean_at_rated_load"]), v(over["ripple_peak_above_mean"])
    t_trip, t_warning = v(over["time_to_trip"]), v(over["time_to_warning"])
    fig = Figure(size("small") * 3.0 + 180.0,
                 T(f"When the sensor on the heat sink reaches its trip level, the junction already peaks at {v(at['junction_peak']):.1f} {DEGREE}C",
                   f"散热器上的传感器到达保护动作值时，结温峰值已是 {v(at['junction_peak']):.1f} {DEGREE}C"),
                 T(f"Model result: temperatures in {DEGREE}C against the time in s after the load steps from rated to {v(over['load_share']):.2f} times rated",
                   f"模型结果：负载从额定值阶跃到额定值的 {v(over['load_share']):.2f} 倍后，各温度（{DEGREE}C）随时间（s）的变化"),
                 T("Three temperatures against time after an overload step. The peak junction temperature jumps by a few kelvin within "
                   "the first second and then climbs with the heat sink towards the dashed design limit at 150 degrees. The heat sink "
                   "and the sensor on it rise slowly from about 113 degrees, the sensor a little behind. The sensor crosses the "
                   "warning level after about 72 seconds and the trip level after about 136 seconds.",
                   "过载阶跃后三个温度随时间的变化。结温峰值在第一秒内跳升几开，然后随散热器一起爬向 150 度的设计限值虚线。"
                   "散热器及其上的传感器从约 113 度缓慢上升，传感器略微滞后。传感器约 72 秒后越过预警值，约 136 秒后越过保护动作值。"))
    s = size("small")
    before = 20.0
    plot = Plot(fig, 44, s * 1.0, 380, 180, (-before, 220.0), (105.0, 155.0))
    plot.grid([110.0, 120.0, 130.0, 140.0, 150.0], ["110", "120", "130", "140", ""], zero=False)
    plot.xaxis()
    plot.xticks([0.0, 50.0, 100.0, 150.0, 200.0], ["0", "50", "100", "150", unit("200", "s")])
    plot.reference(v(t["junction_design_limit"]), T(f"junction design limit {v(t['junction_design_limit']):.0f} {DEGREE}C", f"结温设计限值 {v(t['junction_design_limit']):.0f} {DEGREE}C"))
    reference_at_right(plot, v(t["trip_level_at_the_sensor"]), T(f"trip {v(t['trip_level_at_the_sensor']):.1f} {DEGREE}C", f"保护 {v(t['trip_level_at_the_sensor']):.1f} {DEGREE}C"))
    reference_at_right(plot, v(t["warning_level_at_the_sensor"]), T(f"warning {v(t['warning_level_at_the_sensor']):.1f} {DEGREE}C", f"预警 {v(t['warning_level_at_the_sensor']):.1f} {DEGREE}C"), above=False)
    times = [t_trip * (k / 240.0) ** 2 for k in range(241)]
    states = [pp.overload_step(extra, sink, junction, x) for x in times]
    plot.curve([(-before, junction + swing_before), (0.0, junction + swing_before)] + [(x, st["junction"] + swing) for x, st in zip(times, states)], "s2 thick")
    plot.curve([(-before, sink)] + [(x, st["sink"]) for x, st in zip(times, states)], "s1 thick")
    plot.curve([(-before, sink)] + [(x, st["sensor"]) for x, st in zip(times, states)], "s3 thick")
    plot.marker(t_warning, v(t["warning_level_at_the_sensor"]), "s3f")
    plot.marker(t_trip, v(t["trip_level_at_the_sensor"]), "s3f")
    plot.marker(t_trip, v(at["junction_peak"]), "s2f")
    fig.cursor = s * 1.6
    fig.legend([("line", "s2", T("junction, peak over the output period", "结温，输出周期内的峰值")), ("line", "s1", T("heat sink", "散热器")),
                ("line", "s3", T("sensor on the heat sink", "散热器上的传感器"))])
    fig.note(T(f"Warning after {t_warning:.1f} s, trip after {t_trip:.1f} s; the sensor is then {v(at['sensor_behind_the_sink']):.1f} K behind the sink. "
               "Assumed levels and sensor, not a measurement.",
               f"{t_warning:.1f} s 后预警，{t_trip:.1f} s 后保护动作；此时传感器比散热器低 {v(at['sensor_behind_the_sink']):.1f} K。"
               "各水平和传感器为假设值，不是测量值。"))
    return fig


FIGURES = {
    "p5-precharge": fig_precharge,
    "p5-arrangement": fig_arrangement,
    "p5-energy": fig_energy,
    "p5-timeout": fig_timeout,
    "p5-overcurrent": fig_overcurrent,
    "p5-voltage-ladder": fig_voltage_ladder,
    "p5-temperature": fig_temperature,
}

INTERACTIVE = {
    "p5-energy": {
        "parameter": {"id": "precharge-resistance", "kind": "range", "label": lambda: T("Pre-charge resistance", "预充电电阻")},
        "steps": pp.RESISTANCES,
        "default": pp.R_PRECHARGE,
        "frame": fig_energy,
        "describe": describe_energy,
    },
}
