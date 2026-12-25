"""Figures of the lesson on cascaded loops, limits and anti-windup, drawn from labs/power-electronics/control_cascaded.py.

One block diagram (the cascade) and curves: the closed current loop, a reference step against the outer crossover,
an overload with and without the current limit, and the overload removed under three treatments of the integrator.
Original drawings; every number in them is computed by the lab.
"""
from __future__ import annotations

import math

import control_cascaded as lab
import control_core as core
from figure_tools import DEGREE, MINUS, BlockDiagram, Figure, Plot, T, both, log_ticks, narrow, num, size, sym, unit, units, v

OUT = "assets/power-electronics/modelling-and-control"
PREFIX = "k4-"
_RESULT: dict = {}


def R() -> dict:
    if not _RESULT:
        _RESULT.update(lab.analyse())
    return _RESULT


def ms(points_time: list, values: list, low: float, high: float) -> list:
    """A trace as (time in ms, value) inside a window of time."""
    return [(t * 1e3, y) for t, y in zip(points_time, values) if low <= t * 1e3 <= high]


def time_ticks(plot: Plot, values: list, last_unit: bool = True, labels: bool = True) -> None:
    for x in values:
        plot.fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    if labels:
        plot.xticks(values, [f"{x:g}" + (" ms" if last_unit and x == values[-1] else "") for x in values])


def khz(frequency: float) -> str:
    return f"{frequency / 1e3:g} kHz"


# ---- figure 1: the key picture
def fig_cascade() -> Figure:
    limit = v(R()["inputs"]["current_limit"])
    fig = Figure(170.0, T("Two loops, one inside the other: the voltage controller commands a current, and that command is limited",
                          "两个环路，一个套在另一个里面：电压控制器给出电流指令，这个指令被限幅"),
                 T(f"Block diagram of the cascade on the buck converter; the limiter holds the current reference at {limit:.0f} A or less",
                   f"降压变换器级联控制的框图；限幅器把电流给定限制在 {limit:.0f} A 以内"),
                 T("A block diagram. On one line from left to right: the voltage reference enters a summing junction, the error goes through "
                   "the voltage PI controller and a limiter, whose output is the current reference. A second summing junction compares it "
                   "with the inductor current; the current PI controller sets the duty cycle of the converter, whose inductor current feeds "
                   "the load and capacitor, giving the output voltage. The inductor current returns to the second junction, the output "
                   "voltage, one level lower, to the first.",
                   "一幅框图。从左到右排成一行：电压给定进入求和点，误差经过电压 PI 控制器和限幅器，限幅器的输出就是电流给定。"
                   "第二个求和点把它与电感电流比较；电流 PI 控制器给出变换器的占空比，变换器的电感电流流入负载和电容，得到输出电压。"
                   "电感电流返回第二个求和点，输出电压在更低一层返回第一个求和点。"))
    bd = BlockDiagram(fig, y=62)
    bd.signal(sym("v", "ref"))
    outer = bd.sum(below=MINUS)
    bd.block("PI", T("voltage", "电压"))
    bd.block(glyph="saturation", sub=T("limit", "限幅"), accent=True)
    bd.signal(sym("i", "ref"))
    inner = bd.sum(below=MINUS)
    bd.block("PI", T("current", "电流"))
    bd.signal(sym("d"))
    stage = bd.block(sym("G", "id"), T("converter", "变换器"))
    bd.signal(sym("i", "L"))
    bd.block(sym("R") + " \u2225 " + sym("Z", "C"), T("load", "负载"))
    bd.signal(sym("v", "out"))
    bd.feedback(to=inner, take=stage)
    bd.feedback(to=outer, level=2)
    bd.draw()
    return fig


# ---- figure 2: the closed current loop
def fig_inner() -> Figure:
    inner = R()["inner"]
    design = lab.design(v(R()["inputs"]["inner_crossover"]), v(R()["inputs"]["outer_crossover"]))
    lo, hi = 2.0, math.log10(50e3)
    frequencies = [10.0 ** (lo + (hi - lo) * k / 90.0) for k in range(91)]
    rows = core.sweep(lambda s: lab.closed_inner(design.inner, s), frequencies)
    band = v(inner["bandwidth"])
    f_o, f_i = v(R()["inputs"]["outer_crossover"]), v(R()["inputs"]["inner_crossover"])
    lag_o, lag_i = v(inner["lag_at_outer_crossover"]), v(inner["lag_at_inner_crossover"])
    fig = Figure(292.0, T("With its loop closed, the inductor current follows its reference up to about the crossover of that loop",
                          "电流环闭合后，电感电流在该环路穿越频率以下跟随给定"),
                 T("Inductor current per ampere of reference: magnitude in dB and phase in degrees against frequency; the line is the averaged model, dots are read from the simulation of the switched circuit",
                   "每安培给定对应的电感电流：幅值（dB）和相位（度）随频率的变化；曲线为平均模型，圆点由开关电路的仿真读出"),
                 T(f"Two Bode plots of the closed current loop. The magnitude stays near 0 dB and falls by 3 dB at {band / 1e3:.1f} kHz. The phase is "
                   f"near zero at low frequency, {lag_o:.1f} degrees behind at {khz(f_o)} and {lag_i:.1f} degrees behind at {khz(f_i)}. "
                   "The dots read from the switched simulation lie on the lines up to 10 kHz and a few degrees below the phase line at 20 kHz.",
                   f"电流闭环的两幅波特图。幅值保持在 0 dB 附近，在 {band / 1e3:.1f} kHz 处下降 3 dB。相位在低频接近零，"
                   f"在 {khz(f_o)} 处滞后 {lag_o:.1f}°，在 {khz(f_i)} 处滞后 {lag_i:.1f}°。测得的点在 10 kHz 以下落在曲线上，在 20 kHz 处比相位曲线低几度。"))
    decades, names = [2.0, 3.0, 4.0], ["100 Hz", "1 kHz", "10 kHz"]
    mag = Plot(fig, 46, 12, 372, 96, (lo, hi), (-15.0, 3.0))
    mag.grid([-15.0, -12.0, -9.0, -6.0, -3.0, 0.0], [unit(num(x, 0), "dB") if x in (0.0, -6.0, -12.0) else "" for x in (-15.0, -12.0, -9.0, -6.0, -3.0, 0.0)])
    log_ticks(mag, decades, [""] * 3)
    fig.line(mag.px(math.log10(band)), mag.y, mag.px(math.log10(band)), mag.y + mag.h, "sec dash")
    mag.label(math.log10(band), -13.2, T(f"{MINUS}3 dB: {band / 1e3:.1f} kHz", f"{MINUS}3 dB：{band / 1e3:.1f} kHz"), "end", -units(5))
    mag.curve([(math.log10(r["frequency"]), r["magnitude_db"]) for r in rows], "s1 thick")
    phase = Plot(fig, 46, 148 if narrow() else 136, 372, 104, (lo, hi), (-95.0, 10.0))
    phase.grid([-90.0, -45.0, 0.0], [num(x, 0) + DEGREE for x in (-90.0, -45.0, 0.0)], zero=False)
    log_ticks(phase, decades, names)
    phase.xticks([hi], ["50 kHz"])
    phase.curve([(math.log10(r["frequency"]), r["phase_deg"]) for r in rows], "s1 thick")
    for point in inner["measurement"].get("points", []):
        x = math.log10(v(point["frequency"]))
        fig.dot(mag.px(x), mag.py(v(point["measured_db"])), "inkf")
        fig.dot(phase.px(x), phase.py(v(point["measured_phase"])), "inkf")
    for frequency, value in ((f_o, lag_o), (f_i, lag_i)):
        x = math.log10(frequency)
        fig.line(phase.px(x), phase.py(0.0), phase.px(x), phase.py(-value), "s2 thick")
        phase.label(x, -value, f"{khz(frequency)}: {num(-value, 1)}{DEGREE}", "end", -units(6), size("small") * 1.3)
    fig.legend([("line", "s1", T("closed current loop, model", "电流闭环，模型")), ("dot", "inkf", T("read from the simulation of the switched circuit", "由开关电路的仿真读出")),
                ("line", "s2", T(f"phase lag at {khz(f_o)} (outer crossover) and {khz(f_i)} (inner crossover)", f"{khz(f_o)}（外环穿越频率）和 {khz(f_i)}（内环穿越频率）处的相位滞后"))])
    return fig


# ---- figure 3 (interactive): the outer crossover against the inner one
def separation_row(crossover: float) -> dict:
    return next(row for row in R()["separation"] if abs(v(row["outer_crossover"]) - crossover) < 1e-6)


def margin_text(row: dict) -> str:
    return num(v(row["phase_margin"]), 1) + DEGREE


def overshoot_text(row: dict) -> str:
    return num(v(row["overshoot"]), 1, "%")


def dip_text(row: dict) -> str:
    return num(abs(v(row["dip"])) * 1e3, 0, "mV")


def fig_separation(crossover: float = lab.OUTER_CROSSOVER) -> Figure:
    row = separation_row(crossover)
    inner = v(R()["inputs"]["inner_crossover"])
    step = lab.REFERENCE_STEP
    window = (-0.05, 1.0)
    line = size("text") * 1.4
    margin, overshoot, dip = margin_text(row), overshoot_text(row), dip_text(row)
    fig = Figure(4 * line + units(16) + 120.0 + size("small") * 2.0, T("A faster voltage loop meets the lag of the current loop: less margin, more overshoot",
                                                                      "电压环越快，越会碰上电流环的滞后：裕度变小，超调变大"),
                 T(f"Output voltage in V after the reference steps from 12 V to {12.0 + step:.1f} V at time zero (averaged model, the one the margin belongs to); current loop at {khz(inner)}",
                   f"给定在零时刻由 12 V 阶跃到 {12.0 + step:.1f} V 后的输出电压（单位 V；平均模型，即相位裕度所属的模型）；电流环穿越频率 {khz(inner)}"),
                 T(f"Drawn with the voltage loop crossing at {khz(crossover)}, with the current loop at {khz(inner)}: the output voltage rises from 12 V towards the new "
                   f"reference of {12.0 + step:.1f} V and overshoots it by {overshoot} of the step. The lines above the plot give the phase margin, {margin}, the overshoot "
                   f"and the dip of the load step, {dip}.",
                   f"图中电压环在 {khz(crossover)} 处穿越，电流环在 {khz(inner)}：输出电压从 12 V 升向 {12.0 + step:.1f} V 的新给定，超调为阶跃量的 {overshoot}。"
                   f"图上方的文字给出相位裕度 {margin}、超调以及负载阶跃的跌落 {dip}。"),
                 fixed=True)
    fig.text(6, line, T("Voltage loop crosses at: ", "电压环穿越频率：") + khz(crossover))
    fig.text(6, 2 * line, T("Phase margin: ", "相位裕度：") + margin_text(row))
    fig.text(6, 3 * line, T("Overshoot: ", "超调：") + overshoot_text(row))
    fig.text(6, 4 * line, T("Dip of the load step: ", "负载阶跃的跌落：") + dip_text(row))
    plot = Plot(fig, 46, 4 * line + units(16), 372, 120, window, (11.98, 12.14))
    plot.grid([12.0, 12.05, 12.1], [unit(f"{x:.2f}", "V") for x in (12.0, 12.05, 12.1)], zero=False)
    time_ticks(plot, [0.0, 0.25, 0.5, 0.75, 1.0])
    plot.reference(12.0 + step)
    plot.label(window[1], 12.0 + step, T("new reference", "新的给定"), "end", -units(4), -size("small") * 0.5, "s secf")
    plot.curve(ms(row["trace"]["time"], row["trace"]["v_out"], *window), "s1 thick")
    return fig


def separation_step(crossover: float) -> dict:
    row = separation_row(crossover)
    inner = v(R()["inputs"]["inner_crossover"])
    meets = row["meets_wanted_margin"]
    return {
        "number": crossover,
        "value": both(lambda: khz(crossover)),
        "alt": both(lambda: T(
            f"Voltage loop crossing at {khz(crossover)} around a current loop at {khz(inner)}: phase margin {margin_text(row)}, "
            f"{'at least' if meets else 'below'} the {lab.WANTED_MARGIN:.0f} degrees wanted; a step of the reference overshoots by {overshoot_text(row)} "
            f"and the load step dips by {dip_text(row)}.",
            f"电压环在 {khz(crossover)} 处穿越，电流环在 {khz(inner)}：相位裕度 {margin_text(row)}，"
            f"{'不低于' if meets else '低于'}所要求的 {lab.WANTED_MARGIN:.0f}°；给定阶跃的超调为 {overshoot_text(row)}，负载阶跃的跌落为 {dip_text(row)}。")),
        "readouts": [
            {"label": both(lambda: T("Phase margin", "相位裕度")), "value": both(lambda: margin_text(row))},
            {"label": both(lambda: T("Overshoot of the reference step", "给定阶跃的超调")), "value": both(lambda: overshoot_text(row))},
            {"label": both(lambda: T("Dip of the load step", "负载阶跃的跌落")), "value": both(lambda: dip_text(row))},
        ],
    }


# ---- figure 4: the limit at work
def fig_limit() -> Figure:
    block = R()["overload"]
    single, cascade = block["single_loop"], block["cascade"]
    limit, asked = v(block["limit"]), v(block["current_asked"])
    end = v(block["duration"]) * 1e3
    fig = Figure(286.0, T("In an overload the single voltage loop supplies whatever is asked; the cascade holds the current at its limit",
                          "过载时单电压环有求必应；级联控制把电流保持在限幅值上"),
                 T(f"Inductor current in A and output voltage in V, means over each switching period, when the load falls from 4.8 {chr(0x3a9)} to {v(block['load']):.0f} {chr(0x3a9)} at time zero (simulation)",
                   f"负载在零时刻由 4.8 {chr(0x3a9)} 降到 {v(block['load']):.0f} {chr(0x3a9)} 时的电感电流（A）和输出电压（V），均为每个开关周期的平均值（仿真）"),
                 T(f"Two plots against time. With the single voltage loop the inductor current rises to {v(single['held_current']):.1f} A and the output voltage, after a "
                   f"short dip, returns to 12 V. With the cascade the current rises to its limit of {limit:.1f} A and stays there, and the output "
                   f"voltage sinks to {v(cascade['sagged_voltage']):.1f} V.",
                   f"两幅随时间变化的图。单电压环时电感电流升到 {v(single['held_current']):.1f} A，输出电压短暂跌落后回到 12 V。"
                   f"级联控制时电流升到 {limit:.1f} A 的限幅值并保持不变，输出电压降到 {v(cascade['sagged_voltage']):.1f} V。"))
    window = (-0.2, min(end, 2.0))
    ticks = [0.0, 0.5, 1.0, 1.5, 2.0]
    top = Plot(fig, 46, 12, 372, 100, window, (2.0, 7.0))
    top.grid([2.0, 4.0, 6.0], [unit(f"{x:.0f}", "A") for x in (2.0, 4.0, 6.0)], zero=False)
    time_ticks(top, ticks, labels=False)
    top.reference(limit)
    top.curve(ms(single["trace"]["time"], single["trace"]["i_l"], *window), "s2 thick")
    top.curve(ms(cascade["trace"]["time"], cascade["trace"]["i_l"], *window), "s1 thick")
    top.label(window[1], v(single["held_current"]), num(v(single["held_current"]), 1, "A"), "end", -units(4), -size("small") * 0.5)
    top.label(window[1], v(cascade["held_current"]), num(v(cascade["held_current"]), 1, "A"), "end", -units(4), size("small") * 1.3)
    low = Plot(fig, 46, 148 if narrow() else 136, 372, 100, window, (7.0, 13.0))
    low.grid([8.0, 10.0, 12.0], [unit(f"{x:.0f}", "V") for x in (8.0, 10.0, 12.0)], zero=False)
    time_ticks(low, ticks)
    low.curve(ms(single["trace"]["time"], single["trace"]["v_out"], *window), "s2 thick")
    low.curve(ms(cascade["trace"]["time"], cascade["trace"]["v_out"], *window), "s1 thick")
    low.label(window[1], v(single["voltage_at_end_of_overload"]), num(v(single["voltage_at_end_of_overload"]), 1, "V"), "end", -units(4), size("small") * 1.3)
    low.label(window[1], v(cascade["sagged_voltage"]), num(v(cascade["sagged_voltage"]), 1, "V"), "end", -units(4), -size("small") * 0.5)
    fig.legend([("line", "s2", T("single voltage loop, no current limit", "单电压环，无电流限幅")),
                ("line", "s1", T(f"cascade, current reference limited to {limit:.0f} A", f"级联控制，电流给定限幅 {limit:.0f} A")),
                ("dash", "sec", T(f"limit {limit:.0f} A", f"限幅 {limit:.0f} A"))])
    fig.note(T(f"The load asks for {asked:.0f} A at 12 V. Within a period the current of the cascade swings above its mean: up to {num(v(cascade['instantaneous_peak']), 1, 'A')} at first.",
               f"负载在 12 V 下需要 {asked:.0f} A。级联控制的电流在一个周期内会摆动到平均值以上：起初最高到 {num(v(cascade['instantaneous_peak']), 1, 'A')}。"))
    return fig


# ---- figure 5 (interactive): the overload removed, with three treatments of the integrator
def scheme_case(scheme: str) -> dict:
    return next(case for case in R()["windup"]["cases"] if case["scheme"] == scheme)


def scheme_name(scheme: str) -> str:
    return {"none": T("None", "无"), "clamping": T("Clamping", "停止积分"), "back-calculation": T("Back-calculation", "反计算")}[scheme]


def scheme_words(scheme: str) -> str:
    return {"none": T("Without anti-windup", "无抗饱和时"), "clamping": T("With clamping", "停止积分时"),
            "back-calculation": T("With back-calculation", "采用反计算时")}[scheme]


SCHEME_COLOUR = {"none": "s2", "clamping": "s1", "back-calculation": "s3"}


def volts_text(case: dict) -> str:
    return num(v(case["overshoot"]), 2, "V")


def recovery_text(case: dict) -> str:
    return num(v(case["recovery_time"]) * 1e3, 2, "ms")


def integrator_text(case: dict) -> str:
    return num(v(case["integrator_peak"]), 1, "A")


def windup_words(scheme: str) -> str:
    """What a step shows, in the language being drawn: the description of its frame and the alternative text of its step."""
    case = scheme_case(scheme)
    return T(f"{scheme_words(scheme)} the integrator reaches {integrator_text(case)} at most; after the overload the output overshoots by {volts_text(case)} "
             f"and is within 1 % of 12 V after {recovery_text(case)}.",
             f"{scheme_words(scheme)}，积分器最大达到 {integrator_text(case)}；过载结束后输出超调 {volts_text(case)}，{recovery_text(case)} 后回到 12 V 的 1 % 以内。")


def fig_windup(scheme: str = "clamping") -> Figure:
    case = scheme_case(scheme)
    block = R()["overload"]
    limit, end = v(block["limit"]), v(block["duration"]) * 1e3
    tracking = v(R()["inputs"]["tracking_time"]) * 1e3
    window = (-0.2, end + 3.6)
    line = size("text") * 1.4
    gap = size("small") * 3.4
    lower = 104.0 if narrow() else 84.0
    fig = Figure(4 * line + gap + 104.0 + gap + lower + size("small") * 2.0,
                 T("An integrator that runs on during the limit must run all the way back before the loop recovers", "限幅期间继续积分的积分器，要先原路退回，环路才能恢复"),
                 T(f"Output voltage in V and state of the voltage controller's integrator in A, for an overload from 0 to {end:g} ms (shaded), with three treatments of the integrator; back-calculation with a tracking time of {tracking:g} ms (simulation)",
                   f"输出电压（V）和电压控制器积分器的状态（A）；0 到 {end:g} ms 为过载（阴影），积分器有三种处理方式，反计算的跟踪时间为 {tracking:g} ms（仿真）"),
                 T(f"Two plots against time with one curve for each treatment of the integrator; the thick one is the treatment chosen. During the overload the output "
                   f"sits at {v(case['sagged_voltage']):.1f} V. ", f"两幅随时间变化的图，每种积分器处理方式一条曲线，粗线是所选的方式。过载期间输出停在 {v(case['sagged_voltage']):.1f} V。")
                 + windup_words(scheme),
                 fixed=True)
    fig.text(6, line, T("Anti-windup: ", "抗饱和：") + scheme_name(scheme))
    fig.text(6, 2 * line, T("Overshoot: ", "超调：") + volts_text(case))
    fig.text(6, 3 * line, T("Within 1 % of 12 V after: ", "回到 12 V 的 1 % 以内需要：") + recovery_text(case))
    fig.text(6, 4 * line, T("Largest integrator state: ", "积分器最大值：") + integrator_text(case))
    ticks = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0]
    top = Plot(fig, 46, 4 * line + gap, 372, 104, window, (6.0, 20.0))
    top.band(0.0, end)
    top.grid([8.0, 12.0, 16.0, 20.0], [unit(f"{x:.0f}", "V") for x in (8.0, 12.0, 16.0, 20.0)], zero=False)
    time_ticks(top, ticks, labels=False)
    low = Plot(fig, 46, top.y + top.h + gap, 372, lower, window, (0.0, 28.0))
    low.band(0.0, end)
    low.grid([0.0, 10.0, 20.0], [unit(f"{x:.0f}", "A") for x in (0.0, 10.0, 20.0)], zero=False)
    time_ticks(low, ticks)
    low.reference(limit)
    low.label(window[1], limit, T(f"limit {limit:.0f} A", f"限幅 {limit:.0f} A"), "end", -units(4), -size("small") * 0.5, "s secf")
    for other in [s for s in lab.SCHEMES if s != scheme] + [scheme]:
        trace = scheme_case(other)["trace"]
        cls = SCHEME_COLOUR[other] + (" thick" if other == scheme else " thin")
        top.curve(ms(trace["time"], trace["v_out"], *window)[::2], cls)
        low.curve(ms(trace["time"], trace["integrator"], *window)[::2], cls)
    fig.text(6, top.y - size("small") * 1.3, T("output voltage", "输出电压"), "s secf")
    fig.text(6, low.y - size("small") * 1.3, T("integrator state", "积分器状态"), "s secf")
    names = {"none": T("no anti-windup", "无抗饱和"), "clamping": T("clamping", "停止积分"), "back-calculation": T("back-calculation", "反计算")}
    fig.legend([("line", SCHEME_COLOUR[name], names[name]) for name in lab.SCHEMES] + [("box", "accent", T("overload", "过载"))])
    fig.note(T("The thick curve is the treatment chosen.", "粗线是所选的处理方式。"))
    return fig


def windup_step(scheme: str) -> dict:
    case = scheme_case(scheme)
    return {
        "value": both(lambda: scheme_name(scheme)),
        "alt": both(lambda: windup_words(scheme)),
        "readouts": [
            {"label": both(lambda: T("Overshoot after the overload", "过载结束后的超调")), "value": both(lambda: volts_text(case))},
            {"label": both(lambda: T("Within 1 % of 12 V after", "回到 12 V 的 1 % 以内需要")), "value": both(lambda: recovery_text(case))},
            {"label": both(lambda: T("Largest integrator state", "积分器最大值")), "value": both(lambda: integrator_text(case))},
        ],
    }


FIGURES = {
    "k4-cascade": fig_cascade,
    "k4-inner": fig_inner,
    "k4-separation": fig_separation,
    "k4-limit": fig_limit,
    "k4-windup": fig_windup,
}

INTERACTIVE = {
    "k4-separation": {
        "parameter": {"id": "outer-crossover", "kind": "range", "label": lambda: T("Crossover of the voltage loop", "电压环的穿越频率")},
        "steps": lab.OUTER_CROSSOVERS, "default": lab.OUTER_CROSSOVER, "frame": fig_separation, "describe": separation_step,
    },
    "k4-windup": {
        "parameter": {"id": "anti-windup", "kind": "steps", "label": lambda: T("Treatment of the integrator", "积分器的处理方式")},
        "steps": lab.SCHEMES, "default": "clamping", "frame": fig_windup, "describe": windup_step,
    },
}
