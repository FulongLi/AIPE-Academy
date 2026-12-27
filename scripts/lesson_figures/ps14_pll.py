"""Figures of the lesson "The grid-following converter and its PLL" (Power Systems, lesson 14), drawn from
labs/power-systems/ps_pll.py. The converter is the assumed inverter of the course at bus 4 of the course network; every
figure is a calculation or a simulation of a model on assumed data, none is a measurement. The two block diagrams are
drawn with the block-diagram kit."""
from __future__ import annotations

import functools
import math

import network_design as nd
import ps_pll as lab
from figure_tools import DEGREE, MINUS, BlockDiagram, Figure, Plot, T, both, narrow, num, size, sym, unit, units, v

OUT = "assets/power-systems/modern-grids"
PREFIX = "ps14-"
THETA, OMEGA_SMALL, DELTA, EPSILON, ZETA, PLUS_MINUS = "\u03b8", "\u03c9", "\u0394", "\u03b5", "\u03b6", "\u00b1"
JUMP_WINDOW = 0.2       # s: the time axis of the interactive figure
POWER_WINDOW = 0.1      # s: the time axis of the figure of the injected power


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


@functools.lru_cache(maxsize=None)
def row(bandwidth: float) -> dict:
    return next(item for item in result()["against_bandwidth"] if v(item["bandwidth"]) == bandwidth)


@functools.lru_cache(maxsize=None)
def points(bandwidth: float) -> tuple[dict, ...]:
    return tuple(lab.trace(bandwidth, every=1))


def thinned(plot: Plot, pairs: list[tuple[float, float]], least: float = 0.6) -> list[tuple[float, float]]:
    """The points of a curve that lie at least `least` canvas units from the one kept before: a dense simulation
    drawn with the points the eye can tell apart."""
    kept = [pairs[0]]
    for pair in pairs[1:]:
        if math.hypot(plot.px(pair[0]) - plot.px(kept[-1][0]), plot.py(pair[1]) - plot.py(kept[-1][1])) >= least:
            kept.append(pair)
    if kept[-1] != pairs[-1]:
        kept.append(pairs[-1])
    return kept


def hz(value: float) -> str:
    return f"{value:g} Hz"


def ms(seconds: float) -> str:
    return f"{1e3 * seconds:.1f} ms"


def star(base: str, sub: str = "") -> str:
    """A reference value: the symbol with an asterisk."""
    return sym(base, sub, "*") if sub else sym(base) + "*"


# ----------------------------------------------------------------------------- key picture: the converter and what steers it

def fig_converter() -> Figure:
    r = result()["references"]
    fig = Figure(190, T("A grid-following converter injects a current on axes it takes from the voltage it measures",
                        "跟网型变换器把电流放在它从测得的电压中取得的坐标轴上"),
                 T("Block diagram of the control of the converter at bus 4 of the course network. An assumed design, not a measurement",
                   "课程网络母线 4 处变换器的控制框图。假设的设计，不是测量值"),
                 T("A block diagram from left to right. The wanted active and reactive power enter a block that turns them into the current "
                   "references on the d and q axes. The current loop makes the bridge and its filter inject those currents into the grid at bus 4. "
                   "The grid sets the voltage at bus 4. A phase-locked loop measures that voltage and returns its angle to the current loop, "
                   "which lays the currents on the axes at that angle.",
                   "一幅自左向右的框图。所需的有功功率和无功功率进入一个方框，换算成 d 轴和 q 轴的电流给定值。电流环使逆变桥及其滤波器把这些电流注入母线 4 处的电网。"
                   "母线 4 的电压由电网决定。锁相环测量这个电压，把它的相角送回电流环，电流环按这个相角确定坐标轴并在其上给出电流。"))
    bd = BlockDiagram(fig, y=36)
    bd.signal(star("P") + ", " + star("Q"))
    bd.block(T("references", "电流给定"), sym("P") + ", " + sym("Q") + " \u2192 " + sym("i", "d") + ", " + sym("i", "q"))
    bd.signal(star("i", "d") + ", " + star("i", "q"))
    loop = bd.block(T("current loop", "电流环"), T("on the dq axes", "在 dq 轴上"))
    bd.block(T("bridge, filter", "逆变桥、滤波器"), T("three phases", "三相"))
    bd.signal(sym("i"))
    bd.block(T("grid, bus 4", "电网，母线 4"), T("sets the voltage", "决定电压"))
    bd.signal(sym("v"))
    bd.feedback(to=loop, via=[("PLL", sym("v") + " \u2192 " + THETA)], label=T(f"its angle {THETA} places the dq axes",
                                                                             f"测得电压的相角 {THETA} 决定坐标轴的位置"))
    bd.draw()
    fig.cursor = size("small") * 0.6
    fig.note(T(f"P*, Q*: the wanted active and reactive power. At bus 4 the converter is rated {v(r['rating']) / 1e3:.2f} kVA and is small against "
               f"the network: its current hardly moves the voltage that the grid sets there.",
               f"P*、Q*：所需的有功功率和无功功率。母线 4 处的变换器额定容量为 {v(r['rating']) / 1e3:.2f} kVA，相对电网很小：它的电流几乎不改变电网在该处决定的电压。"))
    return fig


# ----------------------------------------------------------------------------- the loop of the PLL

def fig_loop() -> Figure:
    p = result()["pll"]
    fig = Figure(210, T("The PLL is a feedback loop that turns its axes until the q-axis voltage is zero",
                        "锁相环是一个反馈环路：它转动坐标轴，直到 q 轴电压为零"),
                 T(f"Block diagram of the phase-locked loop with the gains of the assumed design, a natural frequency of {hz(v(p['bandwidth']))}; angles in rad. Not a measurement",
                   f"锁相环的框图，增益按假设的设计取值，自然频率为 {hz(v(p['bandwidth']))}；角度单位为 rad。不是测量值"),
                 T(f"A block diagram from left to right. The angle of the grid voltage enters a summing junction, from which the estimated angle is "
                   f"subtracted. The difference appears as the q-axis voltage divided by the nominal voltage, which is the sine of the difference. A PI controller with a proportional gain of "
                   f"{v(p['kp']):.1f} radians per second and an integral gain of {v(p['ki']):.0f} radians per second squared turns it into a frequency "
                   f"correction, the nominal frequency is added, and an integrator turns the frequency into the estimated angle, which is fed back.",
                   f"一幅自左向右的框图。电网电压的相角进入求和点，在那里减去估计相角。这个差值表现为 q 轴电压除以额定电压，即差值的正弦。比例增益为 {v(p['kp']):.1f} 弧度每秒、"
                   f"积分增益为 {v(p['ki']):.0f} 弧度每二次方秒的 PI 控制器把它变成频率修正量，再加上额定频率，积分器把频率变成估计相角并反馈回去。"))
    bd = BlockDiagram(fig, y=84)
    bd.signal(sym(THETA, "g"))
    error = bd.sum(below=MINUS)
    bd.block(sym("v", "q") + "/" + sym("V"), T("measured", "测得"))
    bd.block(sym("K", "p") + " + " + sym("K", "i") + "/" + sym("s"), "PI \u2192 " + DELTA + sym(OMEGA_SMALL), accent=True)
    add = bd.sum(above="+")
    bd.block(glyph="integrator", sub=T("to angle", "积分成相角"))
    bd.signal(sym(THETA))
    bd.inject(add, sym(OMEGA_SMALL, "0"))
    bd.feedback(to=error, label=T("this angle places the dq axes", "估计相角转动测量所用的 dq 轴"))
    bd.draw()
    fig.cursor = size("small") * 0.6
    fig.note(T(f"{THETA}g: angle of the grid voltage, which the converter does not make. {THETA}: estimated angle. For a small error "
               f"vq/V = sin({THETA}g {MINUS} {THETA}), with the nominal peak phase voltage V, is the error itself. {DELTA}{OMEGA_SMALL}: frequency correction. {OMEGA_SMALL}0: nominal frequency. "
               f"Kp = {v(p['kp']):.1f} rad/s, Ki = {v(p['ki']):.0f} rad/s\u00b2 for a damping ratio of {v(p['damping']):g}.",
               f"{THETA}g：电网电压的相角，它不是变换器产生的。{THETA}：估计相角。误差很小时，vq/V = sin({THETA}g {MINUS} {THETA}) 就等于误差本身，V 是额定相电压峰值。"
               f"{DELTA}{OMEGA_SMALL}：频率修正量。{OMEGA_SMALL}0：额定频率。阻尼比为 {v(p['damping']):g} 时，Kp = {v(p['kp']):.1f} rad/s，Ki = {v(p['ki']):.0f} rad/s\u00b2。"))
    return fig


# ----------------------------------------------------------------------------- the current limit in the i_d, i_q plane

def fig_circle() -> Figure:
    r = result()["references"]
    i_max, i_d, room = v(r["rated_current_peak"]), v(r["i_d"]), v(r["i_q_room"])
    kvar = v(r["reactive_room"]) / 1e3
    per_amp = 1.5 * v(r["v_d"]) / 1e3
    s = size("small")
    side = 236.0
    fig = Figure(side + s * 4.2, T("The rated current is a circle: what the d axis uses for active power, the q axis no longer has",
                                   "额定电流是一个圆：d 轴用于有功功率的部分，q 轴就不再拥有"),
                 T("Current references of the converter in the plane of the d-axis and q-axis current, in A (peak of the phase current), one scale for both axes. "
                   "Calculated from assumed data, not a measurement",
                   "变换器的电流给定值，画在 d 轴电流和 q 轴电流的平面上，单位 A（相电流峰值），两轴同一比例。由假设数据计算，不是测量值"),
                 T(f"A plane with the d-axis current to the right and the q-axis current upwards, both from minus 26 to 26 amperes. A circle of radius "
                   f"{i_max:.1f} amperes about the origin is the limit of the rated current. A dot at {i_d:.1f} amperes on the d axis is the reference for "
                   f"{v(r['power']) / 1e3:.0f} kilowatts without reactive power. A dashed vertical line through it reaches the circle {room:.1f} amperes "
                   f"above and below the axis: the q-axis current that is left, which is {kvar:.2f} kilovars either way.",
                   f"一个平面，d 轴电流向右，q 轴电流向上，范围都是负 26 到 26 安。以原点为圆心、半径 {i_max:.1f} 安的圆是额定电流的限制。d 轴上 {i_d:.1f} 安处的点是"
                   f"{v(r['power']) / 1e3:.0f} 千瓦、无功功率为零时的给定值。过这一点的竖直虚线在轴线上方和下方各 {room:.1f} 安处到达圆周：这是 q 轴还剩下的电流，"
                   f"向两个方向各相当于 {kvar:.2f} 千乏。"))
    top = s * 1.6
    plot = Plot(fig, 220.0 - side / 2, top, side, side, (-26.0, 26.0), (-26.0, 26.0))
    for value in (-20.0, -10.0, 10.0, 20.0):
        fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
        fig.line(plot.x, plot.py(value), plot.x + plot.w, plot.py(value), "grid thin")
    fig.line(plot.x, plot.py(0.0), plot.x + plot.w, plot.py(0.0), "zero thin")
    fig.line(plot.px(0.0), plot.y, plot.px(0.0), plot.y + plot.h, "zero thin")
    plot.xticks([-20.0, -10.0, 0.0, 10.0, 20.0], [MINUS + "20", MINUS + "10", "0", "10", unit("20", "A")])
    for value in (-20.0, -10.0, 10.0, 20.0):
        fig.text(plot.x - units(6), plot.py(value) + s * 0.35, num(value, 0), "s secf num", "end")
    fig.text(plot.x + plot.w + units(6), plot.py(0.0) + s * 0.35, sym("i", "d"), "s", raw=True)
    fig.text(plot.px(0.0), plot.y - s * 0.5, sym("i", "q"), "s", "middle", raw=True)
    plot.curve([(i_max * math.cos(math.radians(k)), i_max * math.sin(math.radians(k))) for k in range(0, 361, 3)], "s1 thick")
    fig.line(plot.px(i_d), plot.py(room), plot.px(i_d), plot.py(-room), "s2 dash")
    for end in (room, -room):
        fig.circle(plot.px(i_d), plot.py(end), units(4), "s2 white")
    plot.marker(i_d, 0.0, "s2f")
    words = [(plot.py(5.0), T("absorbs", "吸收")), (plot.py(-5.0), T("supplies", "发出"))]
    for y, word in words:
        fig.text(plot.px(-10.5), y + s * 0.35, T(f"{word} Q", f"{word}无功"), "s secf", "middle")
    fig.see(top + side + s * 2.0)
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T(f"rated current: {i_max:.1f} A peak", f"额定电流：峰值 {i_max:.1f} A")),
                ("dot", "s2f", T(f"{v(r['power']) / 1e3:.0f} kW: {i_d:.1f} A on the d axis", f"{v(r['power']) / 1e3:.0f} kW：d 轴 {i_d:.1f} A")),
                ("dash", "s2", T(f"left for the q axis: {PLUS_MINUS}{room:.1f} A, {PLUS_MINUS}{kvar:.2f} kvar", f"q 轴剩下：{PLUS_MINUS}{room:.1f} A，{PLUS_MINUS}{kvar:.2f} kvar"))])
    fig.note(T(f"At nominal voltage 1 A on the d axis is {per_amp:.2f} kW and 1 A on the q axis is {per_amp:.2f} kvar. A negative q-axis current supplies reactive power.",
               f"在额定电压下，d 轴上 1 A 相当于 {per_amp:.2f} kW，q 轴上 1 A 相当于 {per_amp:.2f} kvar。q 轴电流为负时发出无功功率。"))
    return fig


# ----------------------------------------------------------------------------- a phase jump through the loop (interactive)

def jump_readouts(bandwidth: float) -> list[tuple[tuple[str, str], str]]:
    item = row(bandwidth)
    return [(("Settled within 2 % after", "进入 2 % 以内所需时间"), ms(v(item["settling_time"]))),
            (("Peak of the estimated angle", "估计相角的峰值"), f"{v(item['peak_angle']):.1f}{DEGREE}"),
            (("Largest frequency error reported", "报告的最大频率偏差"), f"{v(item['frequency_peak']):.1f} Hz")]


def fig_jump(bandwidth: float | None = None) -> Figure:
    bandwidth = nd.PLL_BANDWIDTH if bandwidth is None else bandwidth
    item = row(bandwidth)
    jump = v(result()["inputs"]["jump"])
    values = jump_readouts(bandwidth)
    settle, peak_time = v(item["settling_time"]), v(item["peak_time"])
    st, s = size("text"), size("small")
    top, plot_h = s * 1.4, 150.0
    height = top + plot_h + s * 2.4 + st * 1.5 * 3 + 4.0
    fig = Figure(height, T("A faster PLL finds the new angle sooner, overshoots it just as far and reports a larger frequency error on the way",
                           "锁相环越快，越早找到新的相角；超调一样大，途中报告的频率偏差却更大"),
                 T(f"Estimated angle in degrees against time after the grid voltage jumps ahead by {jump:g}{DEGREE} at time zero, for one natural frequency of the PLL. "
                   f"Simulation of the linearised loop on assumed data, not a measurement",
                   f"电网电压在零时刻向前跳变 {jump:g}{DEGREE} 之后，估计相角（度）随时间的变化，对应锁相环的一个自然频率。基于假设数据对线性化环路的仿真，不是测量值"),
                 T(f"A plot of the estimated angle from 0 to 30 degrees against time from 0 to 200 milliseconds, for a PLL with a natural frequency of "
                   f"{hz(bandwidth)}. A dashed line at {jump:g} degrees is the angle of the grid after the jump. The estimated angle starts at zero, rises, "
                   f"passes the dashed line, peaks at {values[1][1]} after {ms(peak_time)} and comes back to the line. A dot marks where it stays within "
                   f"2 per cent of the jump, after {values[0][1]}. On the way the PLL reports a frequency up to {values[2][1]} away from the true one.",
                   f"估计相角（0 到 30 度）随时间（0 到 200 毫秒）变化的曲线，对应自然频率为 {hz(bandwidth)} 的锁相环。{jump:g} 度处的虚线是跳变后的电网相角。"
                   f"估计相角从零开始上升，越过虚线，在 {ms(peak_time)} 时达到峰值 {values[1][1]}，然后回到虚线。圆点标出它此后一直保持在跳变量的 2 % 以内的时刻："
                   f"{values[0][1]}。途中锁相环报告的频率与真实频率最多相差 {values[2][1]}。"), fixed=True)
    plot = Plot(fig, 44, top, 384, plot_h, (0.0, 1e3 * JUMP_WINDOW), (0.0, 30.0))
    plot.grid([0.0, 10.0, 20.0, 30.0], ["0", "10", "20", "30" + DEGREE], zero=False)
    plot.xticks([0, 50, 100, 150, 200], ["0", "50", "100", "150", unit("200", "ms")])
    fig.line(plot.x, plot.py(jump), plot.x + plot.w, plot.py(jump), "sec dash")
    curve = [(1e3 * p["time"], p["angle"]) for p in points(bandwidth) if p["time"] <= JUMP_WINDOW + 1e-9]
    plot.curve(thinned(plot, curve), "s1 thick")
    at = min(points(bandwidth), key=lambda p: abs(p["time"] - settle))
    plot.marker(1e3 * settle, at["angle"], "s1f")
    plot.xaxis()
    lines = [T(f"{hz(bandwidth)}: within 2 % of the jump after {values[0][1]}", f"{hz(bandwidth)}：{values[0][1]} 后进入跳变量的 2 % 以内"),
             T(f"peak {values[1][1]} after {ms(peak_time)}", f"峰值 {values[1][1]}，出现在 {ms(peak_time)}"),
             T(f"frequency error reported: up to {values[2][1]}", f"报告的频率偏差：最大 {values[2][1]}")]
    y = top + plot_h + s * 2.4
    for line in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, line, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", "s1", T("estimated angle", "估计相角")), ("dash", "sec", T(f"angle of the grid after the jump, {jump:g}{DEGREE}", f"跳变后的电网相角 {jump:g}{DEGREE}")),
                ("dot", "s1f", T("settled", "已稳定"))])
    fig.note(T(f"The design's natural frequency is {hz(nd.PLL_BANDWIDTH)}; any other value is a variation. The damping ratio stays {v(result()['pll']['damping']):g}, "
               f"so the peak is the same in every case. The frequency of the grid did not change.",
               f"设计的自然频率是 {hz(nd.PLL_BANDWIDTH)}；其他取值都是变化量。阻尼比保持 {v(result()['pll']['damping']):g}，所以各种情况下峰值相同。电网的频率并没有变化。"))
    return fig


def jump_step(bandwidth: float) -> dict:
    item = row(bandwidth)
    values = jump_readouts(bandwidth)
    name = hz(bandwidth)
    kp, ki = f"{v(item['kp']):.1f}", f"{v(item['ki']):.0f}"
    return {
        "number": bandwidth,
        "value": both(lambda: name),
        "alt": both(lambda: T(f"PLL of {name}, gains {kp} rad/s and {ki} rad/s\u00b2: after a phase jump of 20 degrees the estimated angle peaks at {values[1][1]} "
                              f"after {ms(v(item['peak_time']))} and stays within 2 % of the jump after {values[0][1]}. Largest frequency error reported: {values[2][1]}.",
                              f"{name} 的锁相环，增益为 {kp} rad/s 和 {ki} rad/s\u00b2：相位跳变 20 度之后，估计相角在 {ms(v(item['peak_time']))} 时达到峰值 {values[1][1]}，"
                              f"{values[0][1]} 后保持在跳变量的 2 % 以内。报告的最大频率偏差为 {values[2][1]}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: value)} for label, value in values],
    }


# ----------------------------------------------------------------------------- what the converter injects meanwhile

def fig_injection() -> Figure:
    r = result()
    inj, jump = r["injection"], v(r["inputs"]["jump"])
    after, peak = inj["just_after"], inj["at_peak_of_angle"]
    bandwidth = v(r["pll"]["bandwidth"])
    s = size("small")
    top, plot_h = s * 1.4, 170.0
    before = 1e3 * 0.01
    fig = Figure(top + plot_h + s * 2.2, T("While the angle is wrong the same current gives less active power and some reactive power",
                                           "相角有误差期间，同样的电流给出的有功功率变少，还带出一些无功功率"),
                 T(f"Active power in kW and reactive power in kvar that the converter injects, against time, when the grid voltage jumps ahead by {jump:g}{DEGREE} at "
                   f"time zero; PLL of {hz(bandwidth)}, references {v(r['inputs']['power']) / 1e3:.0f} kW and no reactive power. Simulation on assumed data, not a measurement",
                   f"电网电压在零时刻向前跳变 {jump:g}{DEGREE} 时，变换器注入的有功功率（kW）和无功功率（kvar）随时间的变化；锁相环 {hz(bandwidth)}，"
                   f"给定值为 {v(r['inputs']['power']) / 1e3:.0f} kW、无功功率为零。基于假设数据的仿真，不是测量值"),
                 T(f"Two curves against time from 10 milliseconds before the jump to 100 milliseconds after it. Before the jump the active power is "
                   f"{v(inj['before']['power']) / 1e3:.0f} kilowatts and the reactive power zero. At the jump the active power drops to "
                   f"{v(after['power']) / 1e3:.2f} kilowatts and the reactive power steps to {v(after['reactive_power']) / 1e3:.2f} kilovars. "
                   f"As the PLL catches up, the active power returns; the reactive power falls through zero to {v(peak['reactive_power']) / 1e3:.2f} kilovars "
                   f"when the angle overshoots, and then settles at zero.",
                   f"两条曲线，时间从跳变前 10 毫秒到跳变后 100 毫秒。跳变前有功功率为 {v(inj['before']['power']) / 1e3:.0f} 千瓦，无功功率为零。跳变瞬间有功功率降到 "
                   f"{v(after['power']) / 1e3:.2f} 千瓦，无功功率跳到 {v(after['reactive_power']) / 1e3:.2f} 千乏。随着锁相环跟上，有功功率恢复；"
                   f"相角超调时无功功率穿过零降到 {v(peak['reactive_power']) / 1e3:.2f} 千乏，然后稳定在零。"))
    plot = Plot(fig, 44, top, 384, plot_h, (-before, 1e3 * POWER_WINDOW), (-2.0, 12.0))
    plot.grid([0.0, 5.0, 10.0], ["0", "5", "10"])
    plot.xticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", unit("100", "ms")])
    trace = [p for p in points(bandwidth) if p["time"] <= POWER_WINDOW + 1e-9]
    p0, q0 = v(inj["before"]["power"]) / 1e3, v(inj["before"]["reactive_power"]) / 1e3
    plot.curve([(-before, p0), (0.0, p0)] + thinned(plot, [(1e3 * p["time"], p["power"] / 1e3) for p in trace]), "s1 thick")
    plot.curve([(-before, q0), (0.0, q0)] + thinned(plot, [(1e3 * p["time"], p["reactive"] / 1e3) for p in trace]), "s2 thick")
    plot.marker(0.0, v(after["power"]) / 1e3, "s1f")
    plot.marker(0.0, v(after["reactive_power"]) / 1e3, "s2f")
    plot.label(0.0, v(after["power"]) / 1e3, f"{v(after['power']) / 1e3:.2f} kW", dx=units(8), dy=s * 1.2, cls="s num")
    plot.label(0.0, v(after["reactive_power"]) / 1e3, f"{v(after['reactive_power']) / 1e3:.2f} kvar", dx=units(8), dy=-s * 0.5, cls="s num")
    plot.xaxis()
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T("active power, kW", "有功功率，kW")), ("line", "s2", T("reactive power, kvar", "无功功率，kvar"))])
    fig.note(T(f"The current keeps its size: the apparent power stays {v(after['apparent_power']) / 1e3:.0f} kVA. When the estimated angle overshoots, "
               f"the reactive power is {num(v(peak['reactive_power']) / 1e3, 2, 'kvar')} for a moment.",
               f"电流的大小不变：视在功率保持 {v(after['apparent_power']) / 1e3:.0f} kVA。估计相角超调时，无功功率短暂为 {num(v(peak['reactive_power']) / 1e3, 2, 'kvar')}。"))
    return fig


FIGURES = {
    "ps14-converter": fig_converter,
    "ps14-loop": fig_loop,
    "ps14-circle": fig_circle,
    "ps14-jump": fig_jump,
    "ps14-injection": fig_injection,
}

INTERACTIVE = {
    "ps14-jump": {
        "parameter": {"id": "pll-bandwidth", "kind": "range", "label": lambda: T("Natural frequency (bandwidth) of the PLL", "锁相环的自然频率（带宽）")},
        "steps": lab.BANDWIDTHS, "default": nd.PLL_BANDWIDTH,
        "frame": fig_jump, "describe": jump_step,
    },
}
