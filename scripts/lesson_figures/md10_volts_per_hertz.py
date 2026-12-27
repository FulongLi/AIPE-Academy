"""Figures of the lesson volts-per-hertz-control (md10-*), drawn from labs/machines-and-drives/md_volts_per_hertz.py.

The family of torque-speed curves of the induction machine of the course drive at six frequencies with the fan load
(the key picture), the voltage and the flux against the frequency, the curve and the point on the fan at one
frequency (md10-frequency, which can be stepped through on the website), the boost for the stator resistance and
the flux it gives, the largest torque up to twice the rated frequency, and the speed below the command. Original
drawings; nothing here is traced or redrawn from a book, paper, datasheet or website. Every number is computed by
the lab.
"""
from __future__ import annotations

import functools
import math

import md_volts_per_hertz as lab
from figure_style import text_width
from figure_tools import Figure, Plot, T, both, narrow, num, size, unit, units, v

OUT = "assets/machines-and-drives/drives-and-control"
PREFIX = "md10-"
drive = lab.drive
curve_lab = lab.curve
RATED_F = drive.IM_FREQUENCY
RATED_V = drive.IM_VOLTAGE
SPEED_TOP = lab.rpm_of(0.0, lab.HIGHEST)      # rpm: the synchronous speed of the highest step
TORQUE_TOP = 180.0                           # N m: the top of the torque axis, the same in every frame
SPEED_TICKS = [0.0, 500.0, 1000.0, 1500.0]
FAMILY = tuple(f for f in lab.FREQUENCIES if round(f / lab.LOWEST) % 2 == 0)   # every second step: 10, 20 ... 60 Hz


@functools.lru_cache(maxsize=None)
def R() -> dict:
    return lab.analyse()


def line(factor: float = 1.5) -> float:
    return size("text") * factor


def pct(share: float, digits: int = 1) -> str:
    return num(100.0 * share, digits, "%")


def nm(value: float, digits: int = 1) -> str:
    return num(value + 0.0, digits, "N m")


def amp(value: float, digits: int = 2) -> str:
    return num(value, digits, "A")


def volt(value: float, digits: int = 1) -> str:
    return num(value, digits, "V")


def hz(value: float, digits: int = 0) -> str:
    return num(value, digits, "Hz")


def rpm(value: float, digits: int = 0) -> str:
    return num(value, digits, "rpm")


def row_at(frequency: float) -> dict:
    return next(row for row in R()["against_frequency"] if abs(v(row["frequency"]) - frequency) < 1e-9)


def torque_curve(frequency: float, voltage: float, points: int = 240) -> list[tuple[float, float]]:
    """(speed in rpm, air-gap torque in N m) from standstill to the synchronous speed of the frequency."""
    out = []
    for k in range(points):
        slip = 1.0 - k / points
        out.append((lab.rpm_of(slip, frequency), curve_lab.torque(slip, voltage=voltage, frequency=frequency)))
    return out + [(lab.rpm_of(0.0, frequency), 0.0)]


def fan_curve(top: float = SPEED_TOP, points: int = 90) -> list[tuple[float, float]]:
    """(speed in rpm, what the air-gap torque must balance in N m): the fan and friction and windage."""
    share = v(R()["inputs"]["load_share"])
    return [(top * k / points, lab.fan_torque(top * k / points * math.pi / 30.0, share)) for k in range(points + 1)]


def speed_axis(fig: Figure, plot: Plot) -> None:
    for x in SPEED_TICKS:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    plot.xticks(SPEED_TICKS, ["0", "500", "1000", "1500 rpm"])


def frequency_axis(fig: Figure, plot: Plot, ticks: list[float]) -> None:
    for x in ticks:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, [f"{x:.0f}" for x in ticks[:-1]] + [hz(ticks[-1])])


def torque_grid(plot: Plot) -> None:
    plot.grid([0.0, 50.0, 100.0, 150.0], ["0", "50", "100", unit("150", "N m")])


# ---- figure 1: the key picture
def fig_family() -> Figure:
    d = R()
    rows = [row_at(f) for f in FAMILY]
    low, mid, last = rows[0], row_at(RATED_F), rows[-1]
    fig = Figure(236.0, T("The frequency sets where the torque-speed curve stands; the fan load picks the speed on it",
                          "频率决定机械特性的位置，风机负载在曲线上确定转速"),
                 T(f"Induction machine of the course drive: air-gap torque in N m against the speed in rpm at {hz(v(low['frequency']))} to {hz(v(last['frequency']))}, "
                   f"with the boost of this lesson and {volt(RATED_V, 0)} from {hz(RATED_F)} on; all values assumed",
                   f"课程传动系统的感应电机：{hz(v(low['frequency']))} 至 {hz(v(last['frequency']))} 时气隙转矩（N m）随转速（rpm）的变化，电压按本课的补偿给定，{hz(RATED_F)} 及以上为 {volt(RATED_V, 0)}；全部为假设值"),
                 T(f"Six torque-speed curves of similar shape, one for each frequency from {hz(v(low['frequency']))} to {hz(v(last['frequency']))} in steps of "
                   f"{hz(FAMILY[1] - FAMILY[0])}. Each ends at the synchronous speed of its frequency, from {rpm(v(low['synchronous_speed']))} to "
                   f"{rpm(v(last['synchronous_speed']))}. The peaks rise from {nm(v(low['breakdown_torque']), 0)} at {hz(v(low['frequency']))} to "
                   f"{nm(v(mid['breakdown_torque']), 0)} at {hz(RATED_F)}; the curve of {hz(v(last['frequency']))}, drawn in another colour, is lower again, "
                   f"{nm(v(last['breakdown_torque']), 0)}. A curve of the fan load rises with the square of the speed and crosses each torque curve on its steep "
                   f"part; a dot marks each crossing, from {rpm(v(low['speed']))} to {rpm(v(last['speed']))}.",
                   f"六条形状相近的机械特性，对应 {hz(v(low['frequency']))} 到 {hz(v(last['frequency']))}，每隔 {hz(FAMILY[1] - FAMILY[0])} 一条。"
                   f"每条曲线终止于该频率的同步转速，从 {rpm(v(low['synchronous_speed']))} 到 {rpm(v(last['synchronous_speed']))}。"
                   f"峰值从 {hz(v(low['frequency']))} 时的 {nm(v(low['breakdown_torque']), 0)} 升到 {hz(RATED_F)} 时的 {nm(v(mid['breakdown_torque']), 0)}；"
                   f"{hz(v(last['frequency']))} 的曲线用另一种颜色画出，峰值又降到 {nm(v(last['breakdown_torque']), 0)}。"
                   f"风机负载曲线随转速的平方上升，与每条转矩曲线在陡峭段相交；圆点标出各交点，从 {rpm(v(low['speed']))} 到 {rpm(v(last['speed']))}。"))
    plot = Plot(fig, 46, 16, 372, 190.0 if narrow() else 160.0, (0.0, SPEED_TOP), (0.0, TORQUE_TOP))
    torque_grid(plot)
    speed_axis(fig, plot)
    for row in rows:
        f = v(row["frequency"])
        plot.curve(torque_curve(f, v(row["voltage"])), ("s4" if f > RATED_F else "s1") + " thick")
    plot.curve(fan_curve(), "s2 thick")
    for row in rows:
        f = v(row["frequency"])
        plot.marker(v(row["speed"]), v(row["torque"]), "s2f")
        name = f"{f:.0f}" if narrow() and f < RATED_F else hz(f)
        if f >= RATED_F:     # the last two curves have no room beside their feet; nothing stands above their peaks
            fig.text(plot.px(v(row["breakdown_speed"])) + (units(8) if f > RATED_F else 0.0), plot.py(v(row["breakdown_torque"])) - size("small") * 0.6, name, "s", "middle")
        else:                # beside the foot of the curve, above the operating point: no other curve passes there
            fig.text(plot.px(v(row["synchronous_speed"])) + units(4), plot.py(v(row["torque"])) - size("small") * 0.9, name, "s", "start")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T(f"up to {hz(RATED_F)}", f"{hz(RATED_F)} 及以下")), ("line", "s4", T(f"{hz(v(last['frequency']))}, at {volt(RATED_V, 0)}", f"{hz(v(last['frequency']))}，{volt(RATED_V, 0)}")),
                ("line", "s2", T("fan load", "风机负载")), ("dot", "s2f", T("operating point", "工作点"))])
    return fig


# ---- figure 2: the voltage and the flux against the frequency
def fig_law() -> Figure:
    d = R()
    rows = d["against_frequency"]
    last = rows[-1]
    top_f = v(last["frequency"])
    ratio = num(v(d["law"]["volts_per_hertz"]), 0, "V/Hz")
    fig = Figure(300.0, T("Voltage in proportion to the frequency keeps the flux; where the voltage stops, the flux falls",
                          "电压与频率成正比，磁通就保持不变；电压不再升高，磁通就下降"),
                 T(f"Above: line-to-line voltage in V against the frequency in Hz, without boost. Below: the flux on the fan load in per cent of the rated flux",
                   f"上图：线电压（V）随频率（Hz）的变化，不加补偿。下图：带风机负载时的磁通，以额定磁通的百分数表示"),
                 T(f"Two plots above each other with the frequency from 0 to {hz(top_f)} on a common axis. Above, the voltage rises in a straight line from zero to "
                   f"{volt(RATED_V, 0)} at {hz(RATED_F)}, a slope of {ratio}, and stays at {volt(RATED_V, 0)} beyond. Below, the flux of the machine on its fan load stays "
                   f"between {pct(min(v(r['plain_flux']) for r in rows[:10]))} and {pct(max(v(r['plain_flux']) for r in rows[:10]))} of the rated flux up to {hz(RATED_F)} "
                   f"and falls beyond, to {pct(v(last['plain_flux']))} at {hz(top_f)}. The region above {hz(RATED_F)} is shaded in both plots.",
                   f"上下两幅图，共用 0 到 {hz(top_f)} 的频率轴。上图中，电压从零沿直线升到 {hz(RATED_F)} 时的 {volt(RATED_V, 0)}，斜率为 {ratio}，此后保持 {volt(RATED_V, 0)}。"
                   f"下图中，电机带风机负载时的磁通在 {hz(RATED_F)} 以下保持在额定磁通的 {pct(min(v(r['plain_flux']) for r in rows[:10]))} 到 "
                   f"{pct(max(v(r['plain_flux']) for r in rows[:10]))} 之间，此后下降，到 {hz(top_f)} 时为 {pct(v(last['plain_flux']))}。两幅图中 {hz(RATED_F)} 以上的区域都加了底色。"))
    ticks = [0.0, 10.0, 20.0, 30.0, 40.0, 50.0, 60.0]
    tall = 105.0 if narrow() else 90.0
    upper = Plot(fig, 46, 16, 372, tall, (0.0, top_f), (0.0, 500.0))
    upper.band(RATED_F, top_f, "t2")
    upper.grid([0.0, 200.0, 400.0], ["0", "200", unit("400", "V")])
    for x in ticks:
        fig.line(upper.px(x), upper.y, upper.px(x), upper.y + upper.h, "grid thin")
    upper.curve([(0.0, 0.0), (RATED_F, RATED_V), (top_f, RATED_V)], "s1 thick")
    upper.marker(RATED_F, RATED_V, "s1f")
    upper.label(RATED_F, RATED_V, f"{volt(RATED_V, 0)}, {hz(RATED_F)}", "end", -units(8), -size("small") * 0.6)
    upper.label(0.5 * RATED_F, 0.5 * RATED_V, ratio, "start", units(10), size("small") * 1.0)
    lower = Plot(fig, 46, 16 + tall + size("small") * 2.2, 372, tall, (0.0, top_f), (60.0, 120.0))
    lower.band(RATED_F, top_f, "t2")
    lower.grid([60.0, 80.0, 100.0, 120.0], ["60", "80", "100", unit("120", "%")], zero=False)
    frequency_axis(fig, lower, ticks)
    lower.reference(100.0, None)
    flux = [(v(p["frequency"]), 100.0 * v(p["flux"])) for p in d["flux_against_frequency"]["on_the_fan_without_boost"]]
    flux += [(f, 100.0 * v(lab.on_fan(RATED_V, f, v(d["inputs"]["load_share"]))["flux"])) for f in (RATED_F + (top_f - RATED_F) * k / 20.0 for k in range(1, 21))]
    lower.curve(flux, "s3 thick")
    lower.marker(top_f, 100.0 * v(last["plain_flux"]), "s3f")
    lower.label(top_f, 100.0 * v(last["plain_flux"]), pct(v(last["plain_flux"])), "end", -units(8), size("small") * 1.3)
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("voltage", "电压")), ("line", "s3", T("flux on the fan load", "带风机负载时的磁通")),
                ("box", "t2", T(f"voltage held at {volt(RATED_V, 0)}", f"电压保持 {volt(RATED_V, 0)}"))])
    return fig


# ---- figure 3 (interactive): the curve and the point on the fan at one frequency
def fig_frequency(frequency: float = lab.TAUGHT_FREQUENCY) -> Figure:
    d, row = R(), row_at(frequency)
    head = 4 * line() if narrow() else 2 * line()
    y0 = 8.0 + head + size("small") * 1.2
    tall = 170.0 if narrow() else 150.0
    over = v(row["current_over_rated"]) > 1.0
    fig = Figure(y0 + tall + size("small") * 2.0,
                 T("One frequency, one curve: the fan load settles a little below the synchronous speed",
                   "一个频率对应一条曲线：风机负载稳定在略低于同步转速处"),
                 T("Air-gap torque in N m against the speed in rpm at one frequency, with the boost and without it, and the fan load",
                   "一个频率下气隙转矩（N m）随转速（rpm）的变化，有补偿和无补偿各一条，以及风机负载"),
                 T(f"Drawn for {hz(frequency)}, with {volt(v(row['voltage']))} at the machine. Lines of text give the speed on the fan load, {rpm(v(row['speed']), 1)}, "
                   f"the breakdown torque, {nm(v(row['breakdown_torque']), 0)}, the current, {amp(v(row['current']))}, and the flux, {pct(v(row['flux']))} of the rated flux. "
                   f"The torque curve runs from standstill to the synchronous speed of {rpm(v(row['synchronous_speed']))}. "
                   + (f"A dashed curve is the same frequency with {volt(v(row['plain_voltage']))}, the voltage without boost; its peak is "
                      f"{nm(v(row['plain_breakdown_torque']), 0)}. " if frequency < RATED_F else "There is no boost at this frequency, so no second curve is drawn. ")
                   + f"The curve of the fan load rises with the square of the speed; a dot marks where it crosses the torque curve, at {nm(v(row['torque']))}."
                   + (f" The current is above the rated {amp(v(d['rated']['current']))}." if over else ""),
                   f"图中频率为 {hz(frequency)}，电机电压为 {volt(v(row['voltage']))}。几行文字给出带风机负载时的转速 {rpm(v(row['speed']), 1)}、最大转矩 "
                   f"{nm(v(row['breakdown_torque']), 0)}、电流 {amp(v(row['current']))} 和磁通（额定磁通的 {pct(v(row['flux']))}）。转矩曲线从静止画到同步转速 "
                   f"{rpm(v(row['synchronous_speed']))}。"
                   + (f"虚线曲线是同一频率下不加补偿的电压 {volt(v(row['plain_voltage']))} 时的曲线，峰值为 {nm(v(row['plain_breakdown_torque']), 0)}。"
                      if frequency < RATED_F else "这一频率下没有补偿，所以不画第二条曲线。")
                   + f"风机负载曲线随转速的平方上升；圆点标出它与转矩曲线的交点，转矩为 {nm(v(row['torque']))}。"
                   + (f"电流高于额定电流 {amp(v(d['rated']['current']))}。" if over else "")),
                 fixed=True)
    rows = [T("Frequency: ", "频率：") + hz(frequency) + T("; voltage: ", "；电压：") + volt(v(row["voltage"])),
            T("Speed on the fan: ", "带风机时转速：") + rpm(v(row["speed"]), 1),
            T("Breakdown torque: ", "最大转矩：") + nm(v(row["breakdown_torque"]), 0),
            T("Current: ", "电流：") + amp(v(row["current"])) + T("; flux: ", "；磁通：") + pct(v(row["flux"]))]
    for k, text in enumerate(rows):
        if narrow():
            fig.text(8, 8.0 + (k + 0.8) * line(), text)
        else:
            fig.text(46 if k % 2 == 0 else 236, 8.0 + (k // 2 + 0.8) * line(), text)
    plot = Plot(fig, 46, y0, 372, tall, (0.0, SPEED_TOP), (0.0, TORQUE_TOP))
    torque_grid(plot)
    speed_axis(fig, plot)
    plot.curve(fan_curve(), "s2 thick")
    plot.curve(torque_curve(frequency, v(row["voltage"])), "s1 thick")
    if frequency < RATED_F:        # from the rated frequency on the two curves are one: the solid one is drawn
        plot.curve(torque_curve(frequency, v(row["plain_voltage"])), "sec dash")
    plot.marker(v(row["speed"]), v(row["torque"]), "s2f")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("with the boost", "有补偿")), ("dash", "sec", T("without", "无补偿")), ("line", "s2", T("fan load", "风机负载")),
                ("dot", "s2f", T("operating point", "工作点"))])
    fig.note(T(f"From {hz(RATED_F)} on there is no boost and the two curves are one. Rated current: {amp(v(d['rated']['current']))}. Flux in per cent of the rated flux.",
               f"{hz(RATED_F)} 及以上没有补偿，两条曲线重合。额定电流：{amp(v(d['rated']['current']))}。磁通以额定磁通的百分数表示。"))
    return fig


def frequency_step(frequency: float) -> dict:
    d, row = R(), row_at(frequency)
    over = v(row["current_over_rated"]) > 1.0
    high = v(row["flux"]) > 1.1
    return {
        "number": frequency,
        "value": both(lambda: hz(frequency)),
        "alt": both(lambda: T(
            f"At {hz(frequency)} and {volt(v(row['voltage']))} the curve ends at {rpm(v(row['synchronous_speed']))}; the fan runs at {rpm(v(row['speed']), 1)} with "
            f"{amp(v(row['current']))} and {pct(v(row['flux']))} of the rated flux. Breakdown torque: {nm(v(row['breakdown_torque']), 0)}, "
            f"{nm(v(row['plain_breakdown_torque']), 0)} without the boost."
            + (f" The current is above the rated {amp(v(d['rated']['current']))}." if over else "")
            + (" A real machine saturates at this flux." if high else ""),
            f"{hz(frequency)}、{volt(v(row['voltage']))} 时曲线终止于 {rpm(v(row['synchronous_speed']))}；风机运行在 {rpm(v(row['speed']), 1)}，电流为 "
            f"{amp(v(row['current']))}，磁通为额定磁通的 {pct(v(row['flux']))}。最大转矩为 {nm(v(row['breakdown_torque']), 0)}，不加补偿时为 "
            f"{nm(v(row['plain_breakdown_torque']), 0)}。"
            + (f"电流高于额定电流 {amp(v(d['rated']['current']))}。" if over else "")
            + ("实际电机在这样的磁通下已经饱和。" if high else ""))),
        "readouts": [
            {"label": both(lambda: T("Speed on the fan", "带风机时转速")), "value": both(lambda: rpm(v(row["speed"]), 1))},
            {"label": both(lambda: T("Breakdown torque", "最大转矩")), "value": both(lambda: nm(v(row["breakdown_torque"]), 0))},
            {"label": both(lambda: T("Current", "电流")), "value": both(lambda: amp(v(row["current"])))},
        ],
    }


# ---- figure 4: the boost and the flux it gives
def fig_boost() -> Figure:
    d = R()
    rows = d["against_frequency"]
    low = rows[0]
    least = v(d["flux_against_frequency"]["least_frequency_for_rated_torque_without_boost"])
    here = d["at_frequency"]["boosted"]
    f_here = v(d["inputs"]["frequency"])
    without = [(v(p["frequency"]), 100.0 * v(p["flux"])) for p in d["flux_against_frequency"]["at_rated_torque_without_boost"]]
    fan = [(v(p["frequency"]), 100.0 * v(p["flux"])) for p in d["flux_against_frequency"]["on_the_fan_with_boost"]]
    at_zero = lab.boosted_voltage(0.0)
    fig = Figure(310.0, T("The boost holds the flux at rated torque, and gives too much flux at a light load",
                          "补偿在额定转矩下保持了磁通，轻载时磁通却过大"),
                 T(f"Above: the voltage the boost adds, in V, against the frequency in Hz. Below: the flux in per cent of the rated flux, at rated torque and on the fan load",
                   f"上图：补偿增加的电压（V）随频率（Hz）的变化。下图：额定转矩下和带风机负载时的磁通，以额定磁通的百分数表示"),
                 T(f"Two plots above each other with the frequency from 0 to {hz(RATED_F)} on a common axis. Above, the voltage that the boost adds falls almost in a "
                   f"straight line from {volt(at_zero)} at standstill to zero at {hz(RATED_F)}; a dot marks {volt(v(here['voltage_above_plain']))} at {hz(f_here)}. Below, "
                   f"three curves of the flux. At rated torque with the boost: level at {pct(1.0, 0)}. At rated torque without the boost: below it at every frequency, "
                   f"falling faster towards low frequency, and ending at {hz(least, 1)}, below which the machine cannot give its rated torque. On the fan load with "
                   f"the boost: above {pct(1.0, 0)}, rising towards low frequency to {pct(v(low['flux']))} at {hz(v(low['frequency']))}.",
                   f"上下两幅图，共用 0 到 {hz(RATED_F)} 的频率轴。上图中，补偿增加的电压几乎沿直线从静止时的 {volt(at_zero)} 降到 {hz(RATED_F)} 时的零；"
                   f"圆点标出 {hz(f_here)} 时的 {volt(v(here['voltage_above_plain']))}。下图是三条磁通曲线。额定转矩、有补偿：保持在 {pct(1.0, 0)}。"
                   f"额定转矩、无补偿：在每个频率都低于它，频率越低下降越快，曲线终止于 {hz(least, 1)}，低于这一频率电机给不出额定转矩。"
                   f"带风机负载、有补偿：高于 {pct(1.0, 0)}，频率越低越高，{hz(v(low['frequency']))} 时达到 {pct(v(low['flux']))}。"))
    ticks = [0.0, 10.0, 20.0, 30.0, 40.0, 50.0]
    tall = 100.0 if narrow() else 85.0
    upper = Plot(fig, 46, 16, 372, 0.7 * tall, (0.0, RATED_F), (0.0, 20.0))
    upper.grid([0.0, 10.0, 20.0], ["0", "10", unit("20", "V")])
    for x in ticks:
        fig.line(upper.px(x), upper.y, upper.px(x), upper.y + upper.h, "grid thin")
    upper.curve([(RATED_F * k / 50.0, lab.boosted_voltage(RATED_F * k / 50.0) - lab.plain_voltage(RATED_F * k / 50.0)) for k in range(51)], "s4 thick")
    upper.marker(f_here, v(here["voltage_above_plain"]), "s4f")
    upper.label(f_here, v(here["voltage_above_plain"]), volt(v(here["voltage_above_plain"])), "start", units(8), -size("small") * 0.5)
    lower = Plot(fig, 46, 16 + 0.7 * tall + size("small") * 2.2, 372, 1.3 * tall, (0.0, RATED_F), (40.0, 140.0))
    lower.grid([40.0, 60.0, 80.0, 100.0, 120.0, 140.0], ["40", "60", "80", "100", "120", unit("140", "%")], zero=False)
    frequency_axis(fig, lower, ticks)
    lower.curve(without, "s2 thick")
    lower.curve(fan, "s3 thick")
    lower.curve([(v(low["frequency"]), 100.0), (RATED_F, 100.0)], "s1 thick")
    lower.marker(without[0][0], without[0][1], "s2f")
    lower.marker(v(low["frequency"]), 100.0 * v(low["flux"]), "s3f")
    lower.label(v(low["frequency"]), 100.0 * v(low["flux"]), pct(v(low["flux"])), "start", units(8), size("small") * 0.35)
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s4", T("voltage added", "增加的电压")), ("line", "s1", T("rated torque, boost", "额定转矩，有补偿")),
                ("line", "s2", T("rated torque, no boost", "额定转矩，无补偿")), ("line", "s3", T("fan load, boost", "风机负载，有补偿"))])
    fig.note(T(f"Without the boost the machine cannot give its rated torque below {hz(least, 1)}. A flux above {pct(1.0, 0)} is what the linear model gives; a real machine saturates.",
               f"不加补偿时，低于 {hz(least, 1)} 电机给不出额定转矩。高于 {pct(1.0, 0)} 的磁通是线性模型的结果；实际电机会饱和。"))
    return fig


# ---- figure 5: constant torque, then constant power
def fig_regions() -> Figure:
    d = R()
    span, points = d["above_rated"]["curve"], d["above_rated"]["points"]
    first, far = points[0], points[-1]
    top_f = v(far["frequency"])
    kw = lambda p: num(v(p["shaft_power"]) / 1e3, 2, "kW")  # noqa: E731
    fig = Figure(250.0, T(f"Up to {hz(RATED_F)} the torque at rated current stays; above, it falls and the power stays about the same",
                          f"{hz(RATED_F)} 以下，额定电流下的转矩不变；以上，转矩下降而功率大致不变"),
                 T(f"Air-gap torque in N m against the frequency in Hz, with the boost up to {hz(RATED_F)} and {volt(RATED_V, 0)} above: at the rated current, and at breakdown",
                   f"气隙转矩（N m）随频率（Hz）的变化，{hz(RATED_F)} 以下有补偿，以上为 {volt(RATED_V, 0)}：额定电流下的转矩和最大转矩"),
                 T(f"Two curves against the frequency from {hz(v(span[0]['frequency']))} to {hz(top_f)}; the region above {hz(RATED_F)} is shaded. The torque at the rated "
                   f"current is level near {nm(v(first['torque']))} up to {hz(RATED_F)} and falls beyond, about in inverse proportion to the frequency, to "
                   f"{nm(v(far['torque']))} at {hz(top_f)}. The breakdown torque rises with the frequency to {nm(v(first['breakdown_torque']), 0)} at {hz(RATED_F)} and falls "
                   f"faster beyond, to {nm(v(far['breakdown_torque']))} at {hz(top_f)}. The two curves come close at the right edge.",
                   f"两条随频率变化的曲线，从 {hz(v(span[0]['frequency']))} 到 {hz(top_f)}；{hz(RATED_F)} 以上的区域加了底色。额定电流下的转矩在 {hz(RATED_F)} 以下"
                   f"保持在 {nm(v(first['torque']))} 附近，此后大致与频率成反比下降，{hz(top_f)} 时为 {nm(v(far['torque']))}。最大转矩随频率上升，{hz(RATED_F)} 时为 "
                   f"{nm(v(first['breakdown_torque']), 0)}，此后下降得更快，{hz(top_f)} 时为 {nm(v(far['breakdown_torque']))}。两条曲线在右端相互靠近。"))
    plot = Plot(fig, 46, 16, 372, 185.0 if narrow() else 150.0, (0.0, top_f), (0.0, TORQUE_TOP))
    plot.band(RATED_F, top_f, "t2")
    torque_grid(plot)
    frequency_axis(fig, plot, [0.0, 25.0, 50.0, 75.0, 100.0])
    plot.curve([(v(p["frequency"]), v(p["breakdown_torque"])) for p in span], "s2 thick")
    plot.curve([(v(p["frequency"]), v(p["torque"])) for p in span], "s1 thick")
    plot.marker(RATED_F, v(first["breakdown_torque"]), "s2f")
    plot.marker(RATED_F, v(first["torque"]), "s1f")
    plot.marker(top_f, v(far["torque"]), "s1f")
    plot.label(RATED_F, v(first["breakdown_torque"]), nm(v(first["breakdown_torque"]), 0), "end", -units(6), size("small") * 2.1)
    plot.label(RATED_F, v(first["torque"]), nm(v(first["torque"])), "end", -units(8), size("small") * 1.4)
    plot.label(0.5 * RATED_F, 165.0, T("constant torque", "恒转矩"), "middle", 0.0, 0.0, "s secf")
    plot.label(0.5 * (RATED_F + top_f), 165.0, T("constant power", "恒功率"), "middle", 0.0, 0.0, "s secf")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("at the rated current", "额定电流下")), ("line", "s2", T("breakdown torque", "最大转矩")),
                ("box", "t2", T(f"voltage held at {volt(RATED_V, 0)}", f"电压保持 {volt(RATED_V, 0)}"))])
    fig.note(T(f"At the rated current: {nm(v(first['torque']))} and {kw(first)} at the shaft at {hz(RATED_F)}, {nm(v(far['torque']))} and {kw(far)} at {hz(top_f)}.",
               f"额定电流下：{hz(RATED_F)} 时 {nm(v(first['torque']))}、轴功率 {kw(first)}；{hz(top_f)} 时 {nm(v(far['torque']))}、轴功率 {kw(far)}。"))
    return fig


# ---- figure 6: the speed below the command
def fig_slip() -> Figure:
    d = R()
    rows = d["against_frequency"]
    low, last, mid, here = rows[0], rows[-1], row_at(RATED_F), row_at(lab.TAUGHT_FREQUENCY)
    top_f = v(last["frequency"])
    share = v(d["inputs"]["load_share"])
    grid = [lab.LOWEST + (top_f - lab.LOWEST) * k / 110.0 for k in range(111)]
    held = [(f, v(lab.at_rated_torque(lab.boosted_voltage(f), f)["slip_speed"])) for f in grid]
    fan = [(f, v(lab.on_fan(lab.boosted_voltage(f), f, share)["slip_speed"])) for f in grid]
    rated = v(d["rated"]["slip_speed"])
    fig = Figure(240.0, T("The speed lies below the command by the slip, and the slip is set by the load",
                          "转速比指令低一个转差，而转差由负载决定"),
                 T("Speed below the synchronous speed of the commanded frequency, in rpm, against the frequency in Hz, with the boost: at rated torque and on the fan load",
                   "转速低于指令频率同步转速的数值（rpm）随频率（Hz）的变化，有补偿：额定转矩下和带风机负载时"),
                 T(f"Two curves against the frequency from {hz(v(low['frequency']))} to {hz(top_f)}; the region above {hz(RATED_F)} is shaded. At rated torque the speed is "
                   f"{rpm(rated, 1)} below the command at every frequency up to {hz(RATED_F)}, a level line, and more beyond: "
                   f"{rpm(v(last['rated_torque_slip_speed']), 1)} at {hz(top_f)}. On the fan load the curve starts near zero, {rpm(v(low['slip_speed']), 1)} at "
                   f"{hz(v(low['frequency']))}, passes {rpm(v(here['slip_speed']), 1)} at {hz(v(here['frequency']))}, where a dot marks it, rises to {rpm(v(mid['slip_speed']), 1)} at {hz(RATED_F)} and steeply beyond, to {rpm(v(last['slip_speed']), 1)} at {hz(top_f)}, "
                   f"where it has crossed the other curve.",
                   f"两条随频率变化的曲线，从 {hz(v(low['frequency']))} 到 {hz(top_f)}；{hz(RATED_F)} 以上的区域加了底色。额定转矩下，在 {hz(RATED_F)} 以下的每个频率，"
                   f"转速都比指令低 {rpm(rated, 1)}，是一条水平线；此后更大，{hz(top_f)} 时为 {rpm(v(last['rated_torque_slip_speed']), 1)}。带风机负载时，曲线从接近零开始"
                   f"（{hz(v(low['frequency']))} 时 {rpm(v(low['slip_speed']), 1)}），经过 {hz(v(here['frequency']))} 时的 {rpm(v(here['slip_speed']), 1)}（圆点标出），{hz(RATED_F)} 时升到 {rpm(v(mid['slip_speed']), 1)}，此后陡升，"
                   f"{hz(top_f)} 时为 {rpm(v(last['slip_speed']), 1)}，已经越过另一条曲线。"))
    plot = Plot(fig, 46, 16, 372, 175.0 if narrow() else 145.0, (0.0, top_f), (0.0, 80.0))
    plot.band(RATED_F, top_f, "t2")
    plot.grid([0.0, 20.0, 40.0, 60.0, 80.0], ["0", "20", "40", "60", unit("80", "rpm")])
    frequency_axis(fig, plot, [0.0, 10.0, 20.0, 30.0, 40.0, 50.0, 60.0])
    plot.curve(held, "s1 thick")
    plot.curve(fan, "s2 thick")
    plot.marker(v(low["frequency"]), rated, "s1f")
    plot.marker(v(here["frequency"]), v(here["slip_speed"]), "s2f")
    plot.label(v(low["frequency"]), rated, rpm(rated, 1), "start", units(4), -size("small") * 0.7)
    plot.label(v(here["frequency"]), v(here["slip_speed"]), rpm(v(here["slip_speed"]), 1), "end", units(4), -size("small") * 0.9)
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("at rated torque", "额定转矩下")), ("line", "s2", T("on the fan load", "带风机负载时")),
                ("box", "t2", T(f"voltage held at {volt(RATED_V, 0)}", f"电压保持 {volt(RATED_V, 0)}"))])
    return fig


FIGURES = {
    "md10-family": fig_family,
    "md10-law": fig_law,
    "md10-frequency": fig_frequency,
    "md10-boost": fig_boost,
    "md10-regions": fig_regions,
    "md10-slip": fig_slip,
}

INTERACTIVE = {
    "md10-frequency": {
        "parameter": {"id": "frequency", "kind": "range", "label": lambda: T("Frequency", "频率")},
        "steps": tuple(lab.FREQUENCIES), "default": lab.TAUGHT_FREQUENCY, "frame": fig_frequency, "describe": frequency_step,
    },
}
