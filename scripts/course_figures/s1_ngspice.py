"""Figures of the lesson "Switching simulation with ngspice" (s1-*).

Drawn from what labs/power-electronics/simulation_netlist.py computes with its own fixed-step solver; no figure
shows a result of ngspice. One figure is interactive: the change of the period mean against time, with the simulated
time as its parameter.
"""
from __future__ import annotations

import math

import simulation_netlist as lab
from course_figure_kit import MINUS, MU, OMEGA, Figure, Plot, T, both, narrow, num, size, unit, units, v

OUT = "assets/power-electronics/simulation"
PREFIX = "s1-"


def result() -> dict:
    return lab.default()


def small(value: float) -> str:
    """A small voltage with its sign, in the unit that leaves one to four digits before the point."""
    for scale, name in ((1e-3, "mV"), (1e-6, MU + "V")):
        if abs(value) >= scale:
            return f"{value / scale:+.1f} {name}".replace("-", MINUS)
    return f"{value / 1e-9:+.1f} nV".replace("-", MINUS)


def ms(seconds: float) -> str:
    return f"{1e3 * seconds:g} ms"


# ---------------------------------------------------------------- the key picture: start-up from zero
def fig_startup() -> Figure:
    r = result()
    start, model = r["startup"], r["analytical"]["with_switch_resistance"]
    rows = start["rows"]
    stop = 1e3 * v(rows[-1]["time"])
    v_end, i_end = v(model["output_voltage"]), v(model["inductor_current"])
    v_peak, i_peak = v(start["peak_output_voltage"]), v(start["peak_inductor_current"])
    fig = Figure(92.0 + 92.0 + size("small") * 6.4,
                 T("From zero the converter overshoots and rings before it settles at the values of the balances",
                   "从零起动时，变换器先过冲、振荡，然后才稳定在平衡关系给出的数值上"),
                 T("Start-up of the open-loop converter: mean of each switching period, from the solver of the lab; dots mark the "
                   "highest instantaneous values",
                   "开环变换器的起动过程：每个开关周期的平均值，由实验脚本的求解器算出；圆点为瞬时值的最高点"),
                 T(f"Two panels over about {stop:.0f} milliseconds. Above, the output voltage rises from zero, overshoots to "
                   f"{v_peak:.2f} V and rings with falling amplitude around the dashed line at {v_end:.3f} V. Below, the inductor "
                   f"current rises to {i_peak:.2f} A, swings below zero and settles around the dashed line at {i_end:.3f} A.",
                   f"约 {stop:.0f} 毫秒内的两幅图。上图：输出电压从零上升，过冲到 {v_peak:.2f} V，然后围绕 {v_end:.3f} V 的虚线衰减振荡。"
                   f"下图：电感电流升到 {i_peak:.2f} A，摆到零以下，再围绕 {i_end:.3f} A 的虚线稳定下来。"))
    s = size("small")
    t = [1e3 * v(row["time"]) for row in rows]
    top = Plot(fig, 40, s * 1.7, 380, 92, (0.0, stop), (0.0, 24.0))
    top.grid([0.0, 6.0, 12.0, 18.0, 24.0], ["0", "6", "12", "18", unit("24", "V")])
    top.reference(v_end)
    top.curve(list(zip(t, (v(row["output_mean"]) for row in rows))), "s1 thick")
    x_peak = 1e3 * v(start["time_of_peak_output_voltage"])
    top.marker(x_peak, v_peak, "s1f")
    top.label(x_peak, v_peak, T(f"peak {v_peak:.2f} V", f"峰值 {v_peak:.2f} V"), dx=units(9), dy=s * 0.1)
    top.label(stop, v_end, f"{v_end:.3f} V", "end", dy=-s * 0.5, cls="s secf")
    top.xaxis()
    second = top.y + top.h + s * 1.9
    low = Plot(fig, 40, second + s * 0.7, 380, 92, (0.0, stop), (-4.0, 12.0))
    low.grid([-4.0, 0.0, 4.0, 8.0, 12.0], [MINUS + "4", "0", "4", "8", unit("12", "A")])
    low.reference(i_end)
    low.curve(list(zip(t, (v(row["inductor_current_mean"]) for row in rows))), "s2 thick")
    x_peak = 1e3 * v(start["time_of_peak_inductor_current"])
    low.marker(x_peak, i_peak, "s2f")
    low.label(x_peak, i_peak, T(f"peak {i_peak:.2f} A", f"峰值 {i_peak:.2f} A"), dx=units(9), dy=s * 0.5)
    low.label(stop, i_end, f"{i_end:.3f} A", "end", dy=-s * 0.5, cls="s secf")
    low.xaxis()
    ticks = [x for x in range(0, int(stop) + 1, 2)]
    low.xticks(ticks, [str(x) for x in ticks[:-1]] + [f"{ticks[-1]} ms"])
    fig.text(6.0, s * 1.0, T("output voltage", "输出电压"), "s")
    fig.text(6.0, second, T("inductor current", "电感电流"), "s")
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("output voltage", "输出电压")), ("line", "s2", T("inductor current", "电感电流")),
                ("dash", "sec", T("steady state from the balances", "平衡关系给出的稳态值"))])
    return fig


# ---------------------------------------------------------------- the netlist: the gate pulse and the switch node
def fig_gate() -> Figure:
    r = result()
    rows = r["waveforms"]
    gate, period = r["inputs"]["gate"], v(r["inputs"]["period"])
    t = [1e6 * v(row["time"]) for row in rows]
    stop = 2e6 * period
    threshold = v(gate["threshold"])
    high = max(v(row["switch_node"]) for row in rows)
    fig = Figure(60.0 + 92.0 + size("small") * 6.4,
                 T("Where the gate pulse is above its threshold the upper switch is closed and the switch node is at the input voltage",
                   "门极脉冲高于阈值时上管闭合，开关节点处于输入电压"),
                 T("Two periods in steady state, from the solver of the lab: the gate pulse of the netlist and the voltage of the switch node, in V",
                   "稳态下的两个周期，由实验脚本的求解器算出：网表中的门极脉冲和开关节点电压（V）"),
                 T(f"Two panels over two periods of {1e6 * period:g} microseconds. Above, the gate pulse: a rectangle between "
                   f"{v(gate['low']):g} V and {v(gate['high']):g} V that is high for half of each period, with a dashed line at the "
                   f"threshold of {threshold:g} V. Below, the switch node: a rectangle between about zero and about {high:.1f} V "
                   "that follows the gate pulse.",
                   f"两个周期（每个 {1e6 * period:g} 微秒）的两幅图。上图为门极脉冲：在 {v(gate['low']):g} V 和 {v(gate['high']):g} V "
                   f"之间的矩形波，每个周期有一半时间为高，虚线是 {threshold:g} V 的阈值。下图为开关节点电压：在约零和约 {high:.1f} V "
                   "之间的矩形波，跟着门极脉冲变化。"))
    s = size("small")
    top = Plot(fig, 40, s * 1.7, 380, 60, (0.0, stop), (-0.25, 1.25))
    top.grid([0.0, 0.5, 1.0], ["0", "0.5", unit("1", "V")])
    top.reference(threshold)
    top.curve(list(zip(t, (v(row["gate"]) for row in rows))), "s1 thick")
    top.xaxis()
    second = top.y + top.h + s * 1.9
    low = Plot(fig, 40, second + s * 0.7, 380, 92, (0.0, stop), (-4.0, 28.0))
    low.grid([0.0, 12.0, 24.0], ["0", "12", unit("24", "V")])
    points = []
    for x, row, after in zip(t, rows, rows[1:] + rows[-1:]):
        points.append((x, v(row["switch_node"])))
        if after["upper_switch_closed"] != row["upper_switch_closed"]:
            points.append((1e6 * v(after["time"]), v(row["switch_node"])))
    low.curve(points, "s2 thick")
    low.xaxis()
    low.xticks([0.0, stop / 4, stop / 2, 3 * stop / 4, stop], ["0", f"{stop / 4:g}", f"{stop / 2:g}", f"{3 * stop / 4:g}", f"{stop:g} {MU}s"])
    fig.text(6.0, s * 1.0, T(f"gate pulse Vg, threshold {threshold:g} V", f"门极脉冲 Vg，阈值 {threshold:g} V"), "s")
    fig.text(6.0, second, T("switch node v(sw)", "开关节点 v(sw)"), "s")
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("gate pulse", "门极脉冲")), ("line", "s2", T("switch node", "开关节点")),
                ("dash", "sec", T("threshold of the switch model", "开关模型的阈值"))])
    return fig


# ---------------------------------------------------------------- steady state: the change per period, with the simulated time
def stop_rows() -> list[dict]:
    return result()["against_stop_time"]


STOPS = tuple(round(1e3 * v(row["stop_time"]), 6) for row in stop_rows())   # ms
DEFAULT_STOP = STOPS[-1]


def stop_row(stop: float) -> dict:
    return next(row for row in stop_rows() if abs(1e3 * v(row["stop_time"]) - stop) < 1e-9)


def readouts(stop: float) -> tuple[str, str, str]:
    row = stop_row(stop)
    return (f"{v(row['output_mean']):.3f} V", small(v(row["change_from_the_period_before"])),
            small(v(row["difference_from_the_analytical_value"])))


def fig_settling(stop: float = DEFAULT_STOP) -> Figure:
    r = result()
    steady, filt = r["steady_state"], r["analytical"]["filter"]
    tau = v(filt["time_constant_of_the_ring"])
    end = 1e3 * v(r["inputs"]["stop_time"])
    tolerance = v(steady["tolerance"])
    mean, change, off = readouts(stop)
    fig = Figure(130.0 + size("small") * 6.5,
                 T("The run is long enough when the change from period to period has died away",
                   "周期与周期之间的变化衰减干净了，仿真才算足够长"),
                 T("Largest change of the period mean of the output voltage within half a ring of the filter, on a logarithmic scale, "
                   "against time; from the solver of the lab",
                   "输出电压周期平均值在滤波器半个振荡周期内的最大变化量（对数坐标）随时间的变化；由实验脚本的求解器算出"),
                 T(f"One falling straight line on a logarithmic scale from about 1 V at the start to below a nanovolt at {end:g} ms: "
                   f"the change per period falls by the same factor in every millisecond, with the time constant {1e3 * tau:.2f} ms of "
                   f"the filter. It crosses the dashed tolerance line at 1 microvolt after {1e3 * v(steady['settled_after']):.1f} ms. "
                   f"A shaded band marks the simulated time, here {stop:g} ms, where the last period reads {mean}.",
                   f"对数坐标上一条下降的直线，从起始处约 1 V 降到 {end:g} ms 时不足 1 nV：每过一毫秒，每周期的变化量都按同一比例减小，"
                   f"时间常数是滤波器的 {1e3 * tau:.2f} ms。它在 {1e3 * v(steady['settled_after']):.1f} ms 后穿过 1 μV 的容差虚线。"
                   f"阴影带标出已仿真的时间，这里是 {stop:g} ms，此时最后一个周期读数为 {mean}。"), fixed=True)
    s = size("small")
    plot = Plot(fig, 40, s * 4.6, 380, 130.0, (0.0, end), (-10.0, 1.0))
    plot.band(0.0, stop, "accent")
    plot.grid([-9.0, -6.0, -3.0, 0.0], ["1 nV", f"1 {MU}V", "1 mV", unit("1", "V")], zero=False)
    plot.reference(math.log10(tolerance))
    start = v(steady["predicted_envelope_of_the_change_at_time_zero"])
    plot.curve([(0.0, math.log10(start)), (end, math.log10(start) - end * 1e-3 / tau / math.log(10.0))], "s2 thin")
    points = [(1e3 * v(row["time"]), math.log10(v(row["largest_change"]))) for row in steady["envelope"]]
    done = [p for p in points if p[0] <= stop]
    rest = [p for p in points if p[0] > stop]
    if rest:
        plot.curve(done[-1:] + rest, "sec thin")
    plot.curve(done, "s1 thick")
    plot.fig.line(plot.px(stop), plot.y, plot.px(stop), plot.y + plot.h, "ink")
    plot.xaxis()
    ticks = [x for x in range(0, int(end) + 1, 4)]
    plot.xticks(ticks, [str(x) for x in ticks[:-1]] + [f"{ticks[-1]} ms"])
    fig.text(6.0, s * 1.0, T(f"stopped at {stop:g} ms: last period {mean}", f"在 {stop:g} ms 停止：最后一个周期 {mean}"), "s")
    fig.text(6.0, s * 2.45, T(f"change from the period before {change}", f"相对前一周期的变化 {change}"), "s")
    fig.text(6.0, s * 3.9, T(f"off the analytical value by {off}", f"与解析值相差 {off}"), "s")
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("largest change per period", "每周期的最大变化量")),
                ("line", "s2", T(f"decay with the filter's {1e3 * tau:.2f} ms", f"按滤波器的 {1e3 * tau:.2f} ms 衰减")),
                ("dash", "sec", T(f"tolerance {1e6 * tolerance:g} {MU}V", f"容差 {1e6 * tolerance:g} {MU}V")),
                ("box", "accent", T("simulated time", "已仿真的时间"))])
    return fig


def settling_step(stop: float) -> dict:
    row = stop_row(stop)
    mean, change, off = readouts(stop)
    return {
        "number": stop,
        "value": both(lambda: ms(1e-3 * stop)),
        "alt": both(lambda: T(f"Stopped after {stop:g} ms, {row['periods']} periods: the last period has a mean output of {mean}, which "
                              f"differs from the period before by {change} and from the analytical value by {off}.",
                              f"在 {stop:g} ms（{row['periods']} 个周期）后停止：最后一个周期的平均输出为 {mean}，"
                              f"与前一周期相差 {change}，与解析值相差 {off}。")),
        "readouts": [
            {"label": both(lambda: T("Mean output of the last period", "最后一个周期的平均输出")), "value": both(lambda: mean)},
            {"label": both(lambda: T("Change from the period before", "相对前一周期的变化")), "value": both(lambda: change)},
            {"label": both(lambda: T("Difference from the analytical value", "与解析值之差")), "value": both(lambda: off)},
        ],
    }


# ---------------------------------------------------------------- the time step moves the switching instants
def step_label(seconds: float) -> str:
    return f"{1e9 * seconds:g} ns" if seconds < 0.9999e-6 else f"{1e6 * seconds:g} {MU}s"


def fig_step() -> Figure:
    r = result()
    rows = r["against_time_step"]
    target = v(r["analytical"]["with_switch_resistance"]["output_voltage"])
    v_in, period = v(r["inputs"]["v_in"]), v(r["inputs"]["period"])
    reach = v(rows[0]["largest_error_a_step_can_cause"]) / v(rows[0]["time_step"])   # V per second of step
    wrong = [row for row in rows if abs(v(row["difference_from_the_analytical_value"])) > 1e-3]
    worst = min(rows, key=lambda row: v(row["output_mean"]))
    fig = Figure(150.0 + size("small") * 2.4,
                 T("A fixed step moves each switching instant to its grid, and the output moves with the duty cycle",
                   "固定步长把每个开关时刻挪到自己的网格上，输出随占空比一起偏移"),
                 T("Mean output voltage in steady state, in V, against the time step of the lab's solver (logarithmic); the band is the "
                   "largest error a step of that size can cause",
                   "稳态平均输出电压（V）随实验脚本求解器的时间步长（对数坐标）的变化；色带是该步长可能造成的最大误差"),
                 T(f"Six points for time steps from {step_label(v(rows[0]['time_step']))} to {step_label(v(rows[-1]['time_step']))}. "
                   f"{len(rows) - len(wrong)} of them lie on the dashed line at {target:.3f} V, the analytical value; "
                   f"{len(wrong)} lie below it, the lowest at {v(worst['output_mean']):.3f} V for a step of "
                   f"{step_label(v(worst['time_step']))}. All lie inside a band round the line that widens in proportion to the step.",
                   f"时间步长从 {step_label(v(rows[0]['time_step']))} 到 {step_label(v(rows[-1]['time_step']))} 的六个点。"
                   f"其中 {len(rows) - len(wrong)} 个落在 {target:.3f} V 的解析值虚线上；{len(wrong)} 个在它下方，"
                   f"最低的是步长 {step_label(v(worst['time_step']))} 时的 {v(worst['output_mean']):.3f} V。"
                   "所有点都在围绕虚线、宽度与步长成正比的色带之内。"))
    s = size("small")
    low_x, high_x, low_y, high_y = math.log10(3.5e-8), math.log10(3.2e-6), 9.0, 13.0
    plot = Plot(fig, 40, s * 0.9, 380, 138, (low_x, high_x), (low_y, high_y))
    xs = [low_x + (high_x - low_x) * k / 60 for k in range(61)]
    upper = [(x, min(high_y, target + reach * 10.0 ** x)) for x in xs]
    lower = [(x, max(low_y, target - reach * 10.0 ** x)) for x in xs]
    fig.polygon([(plot.px(a), plot.py(b)) for a, b in upper] + [(plot.px(a), plot.py(b)) for a, b in reversed(lower)], "t1")
    plot.grid([9.0, 10.0, 11.0, 12.0, 13.0], ["9", "10", "11", "12", unit("13", "V")], zero=False)
    plot.reference(target)
    plot.label(high_x, target, f"{target:.3f} V", "end", dx=-units(4), dy=-s * 0.45, cls="s secf")
    for row in rows:
        x, y = math.log10(v(row["time_step"])), v(row["output_mean"])
        plot.marker(x, y, "s1f")
        if row in wrong:
            text = f"{y:.3f} V" if not narrow() or row is worst else f"{y:.2f}"
            plot.label(x, y, text, "end" if row is worst else "middle", dx=-units(9) if row is worst else 0.0, dy=s * (0.35 if row is worst else 1.5))
    plot.xaxis()
    plot.xticks([math.log10(v(row["time_step"])) for row in rows],
                [step_label(v(row["time_step"])) if k in (0, len(rows) - 2, len(rows) - 1) else f"{1e9 * v(row['time_step']):g}"
                 for k, row in enumerate(rows)])
    fig.cursor = s * 0.4
    fig.legend([("dot", "s1f", T("simulated mean output", "仿真得到的平均输出")), ("dash", "sec", T("analytical value", "解析值")),
                ("box", "t1", T("largest error of one step in the on-time", "导通时间差一个步长时的最大误差"))])
    return fig


# ---------------------------------------------------------------- comparison: the switch resistance is predicted
def fig_resistance() -> Figure:
    r = result()
    rows = r["against_on_resistance"]
    inputs = r["inputs"]
    stated = v(inputs["on_resistance"])
    here = next(row for row in rows if abs(v(row["on_resistance"]) - stated) < 1e-12)
    ideal = v(r["analytical"]["ideal_switches"]["output_voltage"])
    top_x = 1e3 * v(rows[-1]["on_resistance"])
    circuit = [v(inputs[name]) for name in ("v_in", "duty", "frequency", "inductance", "capacitance", "load")]
    below = 1e3 * v(here["below_the_ideal_output"])
    fig = Figure(150.0 + size("small") * 2.4,
                 T("The simulation lies below the ideal output by the drop across the closed switch, as the balance predicts",
                   "仿真结果比理想输出低，差值就是闭合开关上的压降，与平衡关系的预测一致"),
                 T(f"Mean output voltage in steady state, in V, against the on-resistance of the switches, in m{OMEGA}: balance with the "
                   "resistance as a line, the lab's solver as points",
                   f"稳态平均输出电压（V）随开关导通电阻（m{OMEGA}）的变化：含电阻的平衡关系为直线，实验脚本求解器的结果为圆点"),
                 T(f"A line that falls from {ideal:.0f} V at no resistance to {v(rows[-1]['predicted_output']):.3f} V at {top_x:g} milliohms, "
                   f"with {len(rows)} simulated points on it. The point at the {1e3 * stated:g} milliohms of the netlist is marked: "
                   f"{v(here['simulated_output']):.3f} V, which is {below:.1f} mV below the dashed line of the ideal switches.",
                   f"一条直线，从电阻为零时的 {ideal:.0f} V 降到 {top_x:g} mΩ 时的 {v(rows[-1]['predicted_output']):.3f} V，"
                   f"上面有 {len(rows)} 个仿真点。网表所用 {1e3 * stated:g} mΩ 处的点作了标记：{v(here['simulated_output']):.3f} V，"
                   f"比理想开关的虚线低 {below:.1f} mV。"))
    s = size("small")
    plot = Plot(fig, 40, s * 0.9, 380, 138, (0.0, top_x * 1.05), (11.7, 12.05))
    plot.grid([11.7, 11.8, 11.9, 12.0], ["11.7", "11.8", "11.9", unit("12", "V")], zero=False)
    plot.reference(ideal)
    plot.label(top_x * 1.05, ideal, T("ideal switches", "理想开关"), "end", dx=-units(4), dy=s * 1.1, cls="s secf")
    xs = [top_x * 1.05 * k / 40 for k in range(41)]
    plot.curve([(x, lab.balances(*circuit, max(1e-3 * x, 0.0), v(inputs["off_resistance"]))["output"]) for x in xs], "s1 thick")
    x_here, y_here = 1e3 * stated, v(here["simulated_output"])
    fig.disc(plot.px(x_here), plot.py(y_here), units(11), "accent")
    for row in rows:
        plot.marker(1e3 * v(row["on_resistance"]), v(row["simulated_output"]), "s2f")
    fig.text(plot.x + units(8), plot.py(11.8), T(f"at {1e3 * stated:g} m{OMEGA}: {y_here:.3f} V,", f"{1e3 * stated:g} m{OMEGA} 时：{y_here:.3f} V，"), "s")
    fig.text(plot.x + units(8), plot.py(11.8) + s * 1.45, T(f"{below:.1f} mV below {ideal:.0f} V", f"比 {ideal:.0f} V 低 {below:.1f} mV"), "s")
    plot.xaxis()
    ticks = [1e3 * v(row["on_resistance"]) for row in rows]
    plot.xticks(ticks, [f"{x:g}" for x in ticks[:-1]] + [f"{ticks[-1]:g} m{OMEGA}"])
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("balance with the switch resistance", "含开关电阻的平衡关系")),
                ("dot", "s2f", T("simulated", "仿真结果")), ("dash", "sec", T("ideal switches", "理想开关"))])
    return fig


# ---------------------------------------------------------------- what the ideal switch leaves out: one edge
def fig_edge() -> Figure:
    r = result()
    rows = r["edge"]["rows"]
    last = r["steady_state"]["last_period"]
    period, duty = v(r["inputs"]["period"]), v(r["inputs"]["duty"])
    opened = next(row for row in rows if not row["upper_switch_closed"])
    before = rows[rows.index(opened) - 1]
    zero = v(opened["time"])
    t = [1e9 * (v(row["time"]) - zero) for row in rows]
    span = max(abs(t[0]), abs(t[-1]))
    step = 1e9 * v(r["inputs"]["time_step"])
    loss, power = v(last["loss_in_the_switches"]), v(last["input_power"])
    fig = Figure(56.0 + 92.0 + size("small") * 8.0,
                 T("An ideal switch changes within one time step: no edge, no ringing, no dead time, no switching loss",
                   "理想开关在一个时间步长内完成切换：没有边沿，没有振铃，没有死区，也没有开关损耗"),
                 T(f"The steps of the lab's solver round the instant at which the upper switch opens: gate pulse and switch-node voltage, "
                   f"in V, against time in ns; one step is {step:g} ns",
                   f"上管断开时刻附近实验脚本求解器的各个步长：门极脉冲和开关节点电压（V）随时间（ns）的变化；一个步长为 {step:g} ns"),
                 T(f"Two panels over {2 * span:.0f} nanoseconds. Above, the gate pulse falls from 1 V to zero in 20 nanoseconds, between "
                   "two steps of the solver. Below, the switch node stands at "
                   f"{v(before['switch_node']):.2f} V at one step and at {v(opened['switch_node']):.2f} V at the next, with flat lines "
                   "before and after: no slope, no overshoot and no oscillation.",
                   f"{2 * span:.0f} 纳秒内的两幅图。上图：门极脉冲在 20 纳秒内由 1 V 降到零，落在求解器的两个步长之间。下图：开关节点在前一步为 "
                   f"{v(before['switch_node']):.2f} V，下一步为 {v(opened['switch_node']):.2f} V，前后都是平直线：没有斜坡，没有过冲，也没有振荡。"))
    s = size("small")
    top = Plot(fig, 40, s * 1.7, 380, 56, (-span, span), (-0.25, 1.25))
    top.grid([0.0, 0.5, 1.0], ["0", "0.5", unit("1", "V")])
    fine = [-span + 2.0 * span * k / 400 for k in range(401)]
    place = (zero % period) if zero % period > 1e-12 else duty * period
    top.curve([(x, lab.gate_voltage((place + 1e-9 * x) % period, duty, period)) for x in fine], "s1 thick")
    for x, row in zip(t, rows):
        top.marker(x, v(row["gate"]), "s1f")
    top.xaxis()
    second = top.y + top.h + s * 1.9
    low = Plot(fig, 40, second + s * 0.7, 380, 92, (-span, span), (-4.0, 28.0))
    low.grid([0.0, 12.0, 24.0], ["0", "12", unit("24", "V")])
    low.steps([(x, v(row["switch_node"])) for x, row in zip(t, rows)] + [(span, v(rows[-1]["switch_node"]))], "s2 thick")
    for x, row in zip(t, rows):
        low.marker(x, v(row["switch_node"]), "s2f")
    low.label(t[rows.index(before)], v(before["switch_node"]), f"{num(v(before['switch_node']), 2)} V", "end", dx=-units(4), dy=s * 1.5)
    low.label(0.0, v(opened["switch_node"]), f"{num(v(opened['switch_node']), 2)} V", dx=units(4), dy=-s * 0.7)
    low.xaxis()
    ticks = [-span, -span / 2, 0.0, span / 2, span]
    low.xticks(ticks, [num(x, 0) for x in ticks[:-1]] + [f"{span:.0f} ns"])
    fig.text(6.0, s * 1.0, T("gate pulse, with the solver's steps as dots", "门极脉冲，圆点为求解器的各个步长"), "s")
    fig.text(6.0, second, T("switch node", "开关节点"), "s")
    fig.cursor = s * 0.2
    fig.note(T(f"Loss in the switches in this simulation: {loss:.2f} W of {power:.2f} W, all of it conduction; the switching loss is "
               "zero by construction.",
               f"本仿真中开关上的损耗：{power:.2f} W 中的 {loss:.2f} W，全部是导通损耗；开关损耗按模型的构造为零。"))
    return fig


FIGURES = {
    "s1-startup": fig_startup,
    "s1-gate": fig_gate,
    "s1-settling": fig_settling,
    "s1-step": fig_step,
    "s1-resistance": fig_resistance,
    "s1-edge": fig_edge,
}

INTERACTIVE = {
    "s1-settling": {
        "parameter": {"id": "stop-time", "kind": "range", "label": lambda: T("Simulated time", "仿真时间")},
        "steps": STOPS, "default": DEFAULT_STOP, "frame": fig_settling, "describe": settling_step,
    },
}
