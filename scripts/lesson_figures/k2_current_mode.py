"""Figures of the lesson on current-mode control, drawn from labs/power-electronics/control_current_mode.py.

Curves only: waveforms of the cycle-by-cycle simulation, frequency responses and a load step. Original drawings;
every number in them is computed by the lab.
"""
from __future__ import annotations

import math

import control_core as core
import control_current_mode as lab
from figure_tools import MINUS, Figure, Plot, T, both, log_ticks, narrow, num, size, sym, unit, units, v

OUT = "assets/power-electronics/modelling-and-control"
PREFIX = "k2-"
_RESULT: dict = {}


def R() -> dict:
    if not _RESULT:
        _RESULT.update(lab.analyse())
    return _RESULT


def plant() -> core.Plant:
    return core.Plant()


def sense() -> float:
    return v(R()["inputs"]["sense_resistance"])


def period_ticks(plot: Plot, periods: int) -> None:
    """Hairlines at the clock instants and their names below the plot."""
    for k in range(periods + 1):
        plot.fig.line(plot.px(k), plot.y, plot.px(k), plot.y + plot.h, "grid thin")
    plot.xticks(list(range(periods + 1)), ["0"] + [("" if k == 1 else str(k)) + sym("T") for k in range(1, periods + 1)])


def sawtooth(level: float, ramp_per_period: float, periods: int) -> list[tuple[float, float]]:
    """The threshold of the comparator, as a current: the control level less the ramp, restarted by the clock."""
    points = []
    for k in range(periods):
        points += [(float(k), level), (k + 1.0, level - ramp_per_period)]
    return points


# ---- figure 1: the key picture
def fig_peak() -> Figure:
    case = R()["duty_cases"][1]  # the running design without a ramp
    rs, periods = sense(), lab.PERIODS
    level = v(case["control_current"]) * rs
    fig = Figure(232.0, T("The switch turns off when the sensed current reaches the control voltage",
                          "检测到的电流升到控制电压时，开关关断"),
                 T("Sensed inductor current and control voltage in V, and the command of the upper switch, over three periods (simulation, no compensating ramp)",
                   "三个周期内的电感电流检测值与控制电压（单位 V），以及上管的驱动指令（仿真，无补偿斜坡）"),
                 T(f"Above, the sensed inductor current rises in each period from {v(R()['operating_point']['sensed_valley']):.2f} V until it meets the constant "
                   f"control voltage of {level:.2f} V and then falls until the clock starts the next period. Below, the switch command: on from each clock "
                   "instant until the current meets the control voltage.",
                   f"上图：检测到的电感电流在每个周期内从 {v(R()['operating_point']['sensed_valley']):.2f} V 上升，碰到 {level:.2f} V 的恒定控制电压后下降，"
                   "直到时钟开始下一个周期。下图：上管指令，从每个时钟时刻导通到电流碰到控制电压为止。"))
    top = Plot(fig, 46, 12, 372, 118, (0.0, periods), (0.44, 0.58))
    top.grid([0.45, 0.50, 0.55], [unit(f"{x:.2f}", "V") for x in (0.45, 0.50, 0.55)], zero=False)
    for k in range(periods + 1):
        fig.line(top.px(k), top.y, top.px(k), top.y + top.h, "grid thin")
    top.reference(level, sym("v", "c", T(" control voltage", " 控制电压")))
    wave = [(x, y * rs) for x, y in case["steady"]]
    top.curve(wave, "s1 thick")
    for x, y in wave[1::2]:
        top.marker(x, y, "s1f")
    low = Plot(fig, 46, 158, 372, 34, (0.0, periods), (-0.15, 1.15))
    low.grid([0.0, 1.0], [T("off", "关"), T("on", "开")], zero=False)
    for k in range(periods + 1):
        fig.line(low.px(k), low.y, low.px(k), low.y + low.h, "grid thin")
    steps = []
    for k in range(periods):
        steps += [(float(k), 1.0), (wave[2 * k + 1][0], 0.0)]
    low.steps(steps + [(float(periods), 0.0)], "s2 thick")
    low.xticks(list(range(periods + 1)), ["0"] + [("" if k == 1 else str(k)) + sym("T") for k in range(1, periods + 1)])
    fig.legend([("line", "s1", sym("R", "s") + " " + sym("i", "L", T(" sensed inductor current", " 电感电流检测值"))),
                ("line", "s2", T("command of the upper switch", "上管指令"))])
    fig.note(T("The clock starts a period at 0, T, 2T and 3T.", "时钟在 0、T、2T、3T 时刻开始一个周期。"))
    return fig


# ---- figure 2: the geometry of an error
def fig_error() -> Figure:
    case = R()["ramp_steps"][0]  # the input fallen to 19 V, no ramp
    errors = [v(e) for e in case["errors"]]
    level = v(case["control_current"])
    fig = Figure(214.0, T("Above a duty cycle of one half, an error of the current grows from period to period",
                          "占空比大于一半时，电流的误差逐周期增大"),
                 T(f"Inductor current in A with {v(case['v_in']):.0f} V at the input (duty cycle {v(case['duty']):.2f}), no ramp: steady, and after an error of {errors[0]:.2f} A at the first clock instant (simulation)",
                   f"输入为 {v(case['v_in']):.0f} V（占空比 {v(case['duty']):.2f}）、无斜坡时的电感电流（单位 A）：稳态波形，以及在第一个时钟时刻加入 {errors[0]:.2f} A 误差后的波形（仿真）"),
                 T(f"Two triangular currents that both peak at the control level of {level:.2f} A. The steady one repeats. The other starts {errors[0]:.2f} A "
                   f"higher, reaches the level earlier, falls for longer and ends the period {abs(errors[1]):.2f} A below the steady one; after the next period it is "
                   f"{errors[2]:.2f} A above, after the third {abs(errors[3]):.2f} A below.",
                   f"两条三角形电流，峰值都在 {level:.2f} A 的控制电平上。稳态波形周期重复。另一条起点高 {errors[0]:.2f} A，更早到达电平，下降时间更长，"
                   f"周期结束时比稳态低 {abs(errors[1]):.2f} A；再过一个周期高 {errors[2]:.2f} A，第三个周期后低 {abs(errors[3]):.2f} A。"))
    plot = Plot(fig, 46, 14, 372, 150, (0.0, lab.PERIODS), (1.95, 2.80))
    plot.grid([2.0, 2.2, 2.4, 2.6], [unit(f"{x:.1f}", "A") for x in (2.0, 2.2, 2.4, 2.6)], zero=False)
    period_ticks(plot, lab.PERIODS)
    plot.reference(level, T("control level ", "控制电平 ") + sym("v", "c") + "/" + sym("R", "s"))
    plot.curve(case["steady"], "sec thin")
    plot.curve(case["moved"], "s1 thick")
    for k, error in enumerate(errors):
        steady = case["steady"][2 * k][1]
        plot.fig.line(plot.px(k), plot.py(steady), plot.px(k), plot.py(steady + error), "s2 thick")
        text = ("+" if error > 0 else MINUS) + unit(f"{abs(error):.2f}", "A")
        anchor = "start" if k == 0 else ("end" if k == lab.PERIODS else "middle")
        # The first label stands right of the rising edges, clear of the tick labels at the left.
        dx = units(26) if k == 0 else (-units(4) if k == lab.PERIODS else 0.0)
        plot.label(k, min(steady, steady + error), text, anchor, dx, size("small") * (0.35 if k == 0 else 1.25))
    fig.legend([("line", "sec", T("steady", "稳态")), ("line", "s1", T("after the error", "加入误差后")),
                ("line", "s2", T("error at each clock instant", "各时钟时刻的误差"))])
    return fig


# ---- figure 3 (interactive): the compensating ramp
def ramp_row(share: float) -> dict:
    return next(row for row in R()["ramp_steps"] if abs(v(row["ramp_share"]) - share) < 1e-9)


def share_text(share: float) -> str:
    return f"{100 * share:.0f} %"


def factor_text(row: dict) -> str:
    return num(v(row["factor"]) + 0.0, 2).replace(MINUS + "0.00", "0.00")


def count_text(row: dict) -> str:
    count = row["periods_until_small"]
    if count is None:
        return T("never: it grows", "不会：误差增大")
    return T(f"{count} period" + ("" if count == 1 else "s"), f"{count} 个周期")


def fig_ramp(share: float = lab.RAMP_SHARE) -> Figure:
    row = ramp_row(share)
    errors = [v(e) for e in row["errors"]]
    level, per_period = v(row["control_current"]), v(row["ramp"]) / plant().frequency
    fig = Figure(262.0 if narrow() else 216.0, T("The compensating ramp decides whether an error of the current dies out", "补偿斜坡决定电流误差能否消失"),
                 T(f"Inductor current in A with {v(row['v_in']):.0f} V at the input (duty cycle {v(row['duty']):.2f}): steady and after an error of {errors[0]:.2f} A, with the falling threshold of the comparator (simulation)",
                   f"输入为 {v(row['v_in']):.0f} V（占空比 {v(row['duty']):.2f}）时的电感电流（单位 A）：稳态波形和加入 {errors[0]:.2f} A 误差后的波形，以及比较器逐渐下降的阈值（仿真）"),
                 T(f"Drawn with a compensating ramp of {share_text(lab.RAMP_SHARE)} of the falling slope of the inductor current: the threshold falls during each "
                   "period, the current that started with an error meets it earlier and at a higher point, and the error is smaller after every period.",
                   f"图中补偿斜坡为电感电流下降斜率的 {share_text(lab.RAMP_SHARE)}：阈值在每个周期内下降，带误差的电流更早、在更高处碰到它，误差逐周期变小。"),
                 fixed=True)
    # The read-outs of the step, as plain text above the plot.
    line = size("text") * 1.4
    fig.text(6, line, T("Ramp: ", "斜坡：") + share_text(share) + T(" of the falling slope", "（占下降斜率的比例）"))
    fig.text(6, 2 * line, T("Factor per period: ", "每周期乘以：") + factor_text(row))
    fig.text(6, 3 * line, T("Below 1 % after: ", "降到 1 % 以下需要：") + count_text(row))
    plot = Plot(fig, 46, 3 * line + units(16), 372, 150, (0.0, lab.PERIODS), (1.95, 3.25))
    plot.grid([2.0, 2.4, 2.8, 3.2], [unit(f"{x:.1f}", "A") for x in (2.0, 2.4, 2.8, 3.2)], zero=False)
    period_ticks(plot, lab.PERIODS)
    plot.curve(sawtooth(level, per_period, lab.PERIODS), "sec dash")
    plot.curve(row["steady"], "sec thin")
    plot.curve(row["moved"], "s1 thick")
    for k, error in enumerate(errors):
        steady = row["steady"][2 * k][1]
        plot.fig.line(plot.px(k), plot.py(steady), plot.px(k), plot.py(steady + error), "s2 thick")
    fig.legend([("dash", "sec", T("threshold", "阈值")), ("line", "sec", T("steady", "稳态")), ("line", "s1", T("after the error", "加入误差后")),
                ("line", "s2", T("error", "误差"))])
    return fig


def ramp_step(share: float) -> dict:
    row = ramp_row(share)
    count = row["periods_until_small"]
    return {
        "number": share,
        "value": both(lambda: share_text(share)),
        "alt": both(lambda: T(
            f"Compensating ramp of {share_text(share)} of the falling slope at a duty cycle of {v(row['duty']):.2f}: an error of the inductor current is multiplied by "
            f"{factor_text(row)} each period, " + ("so it grows." if count is None else f"and is below 1 % of its start after {count_text(row)}."),
            f"占空比 {v(row['duty']):.2f}、补偿斜坡为下降斜率的 {share_text(share)}：电感电流的误差每周期乘以 {factor_text(row)}，"
            + ("因此不断增大。" if count is None else f"{count_text(row)}后降到起始值的 1 % 以下。"))),
        "readouts": [
            {"label": both(lambda: T("Factor per period", "每周期乘以")), "value": both(lambda: factor_text(row))},
            {"label": both(lambda: T("Below 1 % of the start after", "降到起始值 1 % 以下需要")), "value": both(lambda: count_text(row))},
        ],
    }


# ---- figure 4: the two plants
def fig_plant() -> Figure:
    block = R()["plant"]
    p, rs = plant(), sense()
    ramp = v(R()["slopes"]["compensating_ramp"])
    current, duty = lab.current_source_plant(p, rs, ramp), lab.duty_control_plant(p)
    lo, hi = 2.0, math.log10(50e3)
    frequencies = [10.0 ** (lo + (hi - lo) * k / 90.0) for k in range(91)]
    rows_c, rows_d = core.sweep(current, frequencies), core.sweep(duty, frequencies)
    fig = Figure(310.0, T("With the current loop closed, the plant has one pole and no resonance", "电流环闭合后，被控对象只有一个极点，没有谐振"),
                 T("Control voltage to output voltage: magnitude in dB and phase in degrees against frequency; lines are models, dots are measured on the switched simulation",
                   "控制电压到输出电压：幅值（dB）和相位（度）随频率的变化；曲线为模型，圆点在开关仿真上测得"),
                 T(f"Two Bode plots. Under duty-cycle control the magnitude is flat at {v(block['duty_cycle_control']['dc_gain_db']):.1f} dB, peaks at the resonance near "
                   f"{v(block['duty_cycle_control']['resonance']) / 1e3:.2f} kHz and the phase drops towards minus 180 degrees. Under current-mode control the magnitude "
                   f"starts at {v(block['with_ramp']['dc_gain_db']):.1f} dB and falls from {v(block['with_ramp']['pole']):.0f} Hz with a single slope, and the phase stays "
                   "near minus 90 degrees; the measured dots follow it and lag behind the model above 5 kHz.",
                   f"两幅伯德图。占空比控制下幅值平坦在 {v(block['duty_cycle_control']['dc_gain_db']):.1f} dB，在 {v(block['duty_cycle_control']['resonance']) / 1e3:.2f} kHz "
                   f"附近的谐振处出现尖峰，相位降向 −180°。电流模式控制下幅值从 {v(block['with_ramp']['dc_gain_db']):.1f} dB 起，自 {v(block['with_ramp']['pole']):.0f} Hz "
                   "起以单一斜率下降，相位保持在 −90° 附近；测得的点与之吻合，在 5 kHz 以上滞后于模型。"))
    decades, names = [2.0, 3.0, 4.0], ["100 Hz", "1 kHz", "10 kHz"]
    mag = Plot(fig, 46, 12, 372, 112, (lo, hi), (-20.0, 40.0))
    mag.grid([-20.0, 0.0, 20.0, 40.0], [unit(num(x, 0), "dB") for x in (-20.0, 0.0, 20.0, 40.0)])
    log_ticks(mag, decades, [""] * 3)
    mag.curve([(math.log10(r["frequency"]), r["magnitude_db"]) for r in rows_d], "s2 thick")
    mag.curve([(math.log10(r["frequency"]), r["magnitude_db"]) for r in rows_c], "s1 thick")
    phase = Plot(fig, 46, 164 if narrow() else 152, 372, 104, (lo, hi), (-195.0, 5.0))
    # The narrow edition has no room for the degree sign beside the longest label; the subtitle names the unit.
    phase.grid([-180.0, -90.0, 0.0], [num(x, 0) + ("" if narrow() else "\u00b0") for x in (-180.0, -90.0, 0.0)], zero=False)
    log_ticks(phase, decades, names)
    phase.curve([(math.log10(r["frequency"]), r["phase_deg"]) for r in rows_d], "s2 thick")
    phase.curve([(math.log10(r["frequency"]), r["phase_deg"]) for r in rows_c], "s1 thick")
    for point in block["measurement"]["points"]:
        x = math.log10(v(point["frequency"]))
        fig.dot(mag.px(x), mag.py(v(point["measured_db"])), "inkf")
        fig.dot(phase.px(x), phase.py(v(point["measured_phase"])), "inkf")
    fig.legend([("line", "s2", T("duty-cycle control (voltage mode)", "占空比控制（电压模式）")), ("line", "s1", T("current-mode control, model", "电流模式控制，模型")),
                ("dot", "inkf", T("current-mode control, measured", "电流模式控制，测得"))])
    return fig


# ---- figure 5: the load step
def fig_step() -> Figure:
    step = R()["load_step"]
    at = v(step["at"])
    cm, vm = step["current_mode"], step["voltage_mode"]
    dip_c, dip_v = abs(v(cm["largest_deviation"])) * 1e3, abs(v(vm["largest_deviation"])) * 1e3
    fig = Figure(214.0, T("With equal crossover both loops dip alike; the current-mode loop recovers sooner", "穿越频率相同时两个环路的跌落相近，电流模式环路恢复更快"),
                 T(f"Output voltage in V, mean over each switching period, for a load step from {v(step['from_current']):.1f} A to {v(step['to_current']):.1f} A at time zero, the start of a switching period (simulation)",
                   f"负载在零时刻由 {v(step['from_current']):.1f} A 阶跃到 {v(step['to_current']):.1f} A 时的输出电压（单位 V，每个开关周期的平均值；零时刻是一个开关周期的起点；仿真）"),
                 T(f"Two curves that leave 12 V at the load step. With current-mode control and a type 2 the output dips by {dip_c:.1f} mV and is "
                   f"back within {v(step['band']) * 1e3:.0f} mV after {v(cm['settling_time']) * 1e3:.2f} ms. With voltage-mode control and a type 3 it dips by {dip_v:.1f} mV and "
                   f"needs {v(vm['settling_time']) * 1e3:.2f} ms.",
                   f"两条曲线在负载阶跃时离开 12 V。电流模式控制加 2 型补偿器时输出跌落 {dip_c:.1f} mV，{v(cm['settling_time']) * 1e3:.2f} ms 后回到 {v(step['band']) * 1e3:.0f} mV 以内；"
                   f"电压模式控制加 3 型补偿器时跌落 {dip_v:.1f} mV，需要 {v(vm['settling_time']) * 1e3:.2f} ms。"))
    plot = Plot(fig, 46, 12, 372, 150, (-0.1, 1.0), (11.92, 12.02))
    plot.grid([11.92, 11.94, 11.96, 11.98, 12.0], [unit(f"{x:.2f}", "V") for x in (11.92, 11.94, 11.96, 11.98, 12.0)], zero=False)
    ticks = [0.0, 0.25, 0.5, 0.75, 1.0]
    for x in ticks:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, ["0", "0.25", "0.5", "0.75", "1 ms"])

    def points(trace: dict) -> list[tuple[float, float]]:
        # A mean over a period is drawn at the middle of that period.
        half = plant().period / 2.0
        return [((t - half - at) * 1e3, y) for t, y in zip(trace["time"], trace["v_out"]) if -0.1 <= (t - half - at) * 1e3 <= 1.0]

    plot.curve(points(vm["trace"]), "s2 thick")
    plot.curve(points(cm["trace"]), "s1 thick")
    fig.legend([("line", "s1", T("current-mode control, type 2", "电流模式控制，2 型补偿器")), ("line", "s2", T("voltage-mode control, type 3", "电压模式控制，3 型补偿器"))])
    return fig


# ---- figure 6: what the peak command misses of the average
def fig_average() -> Figure:
    gap, op = R()["peak_to_average"], R()["operating_point"]
    p = plant()
    periods = 2
    level, ramp = v(gap["commanded_current"]), v(R()["slopes"]["compensating_ramp"])
    valley, peak, average = v(op["valley"]), v(op["peak"]), v(gap["average_current_simulated"])
    wave = []
    for k in range(periods):
        wave += [(float(k), valley), (k + p.duty, peak)]
    wave.append((float(periods), valley))
    fig = Figure(214.0, T("Peak control commands the peak: the average lies below the command", "峰值控制给定的是峰值：平均值低于给定"),
                 T("Inductor current in A over two periods at the operating point, with the commanded current, the threshold and the average (simulation)",
                   "工作点上两个周期的电感电流（单位 A），以及给定电流、比较器阈值和平均值（仿真）"),
                 T(f"The commanded current is a constant {level:.2f} A. The threshold falls from it by the compensating ramp; the triangular inductor current meets "
                   f"the threshold at {peak:.2f} A, {v(gap['taken_by_the_ramp']):.2f} A below the command, and its average of {average:.2f} A lies another "
                   f"{v(gap['half_ripple']):.2f} A lower, half the ripple.",
                   f"给定电流恒为 {level:.2f} A。阈值按补偿斜坡从它下降；三角形电感电流在 {peak:.2f} A 处碰到阈值，比给定低 {v(gap['taken_by_the_ramp']):.2f} A；"
                   f"其平均值 {average:.2f} A 又低了 {v(gap['half_ripple']):.2f} A，即纹波的一半。"))
    plot = Plot(fig, 46, 14, 236 if narrow() else 300, 150, (0.0, periods), (2.2, 3.0))
    plot.grid([2.2, 2.4, 2.6, 2.8, 3.0], [unit(f"{x:.1f}", "A") for x in (2.2, 2.4, 2.6, 2.8, 3.0)], zero=False)
    period_ticks(plot, periods)
    fig.fill_rect(plot.x, plot.py(level), plot.w, plot.py(average) - plot.py(level), "accent")
    plot.curve(sawtooth(level, ramp * p.period, periods), "sec dash")
    plot.reference(level)
    plot.reference(average)
    plot.curve(wave, "s1 thick")
    plot.end(level, T("command ", "给定 ") + f"{level:.1f} A")
    plot.end(peak, T("peak ", "峰值 ") + f"{peak:.1f} A")
    plot.end(average, T("average ", "平均 ") + f"{average:.1f} A")
    fig.legend([("line", "s1", sym("i", "L", T(" inductor current", " 电感电流"))), ("dash", "sec", T("threshold of the comparator", "比较器阈值")),
                ("box", "accent", T(f"gap of {v(gap['gap']):.1f} A between command and average", f"给定与平均值相差 {v(gap['gap']):.1f} A"))])
    return fig


FIGURES = {
    "k2-peak": fig_peak,
    "k2-error": fig_error,
    "k2-ramp": fig_ramp,
    "k2-plant": fig_plant,
    "k2-step": fig_step,
    "k2-average": fig_average,
}

INTERACTIVE = {
    "k2-ramp": {
        "parameter": {"id": "ramp", "kind": "range", "label": lambda: T("Compensating ramp, as a share of the falling slope", "补偿斜坡（占下降斜率的比例）")},
        "steps": lab.RAMPS, "default": lab.RAMP_SHARE, "frame": fig_ramp, "describe": ramp_step,
    },
}
