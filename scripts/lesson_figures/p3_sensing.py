"""Figures of the lesson "Current and voltage sensing" (p3-*).

Drawn from what labs/power-electronics/practice_sensing.py computes: every curve is a calculation on assumed parts,
none imitates an instrument. The key picture is a circuit, drawn with the schematic kit. One figure is interactive:
the reading of a shunt at the switching edges, with the resistance of the shunt as its parameter.
"""
from __future__ import annotations

import math

import practice_sensing as lab
from figure_style import wrap
from figure_tools import DEGREE, MINUS, MU, OMEGA, Figure, Plot, Schematic, T, both, log_ticks, narrow, size, sym, unit, units, v

OUT = "assets/power-electronics/prototype-and-measurement"
PREFIX = "p3-"
_CACHE: dict = {}


def result() -> dict:
    if "result" not in _CACHE:
        _CACHE["result"] = lab.analyse()
    return _CACHE["result"]


def signals() -> dict:
    if "signals" not in _CACHE:
        _CACHE["signals"] = lab.signals()
    return _CACHE["signals"]


def milliohm(resistance: float) -> str:
    return f"{1e3 * resistance:g} m{OMEGA}"


def percent(value: float, digits: int = 1) -> str:
    return f"{100.0 * value:.{digits}f}\u00a0%"   # the space does not break, so a wrapped line keeps number and sign together


# ---------------------------------------------------------------- the key picture: where a sensor can sit
def fig_places() -> Figure:
    fig = Figure(250.0, T("Where a sensor sits decides which current it sees and which potential it rides on",
                          "传感器装在哪里，决定了它看到哪个电流、处在什么电位上"),
                 T("One leg of the inverter with three places for a current sensor and a divider across the DC link; a circuit, not to scale",
                   "逆变器的一个桥臂、三个可以放电流传感器的位置和直流母线上的分压器；电路示意，不按比例"),
                 T("A circuit. At the left the DC-link capacitor stands between the upper and the lower rail, and beside it two resistors "
                   "in series form a divider whose tap leads to the converter that reads the voltage. Two switches in series form the leg. "
                   "A current sensor can sit in three places: in the phase output between the middle of the leg and the inductor, "
                   "which is highlighted; between the lower switch and the lower rail; and in the lower rail between capacitor and leg. "
                   "A reference symbol on the lower rail marks the potential of the controller.",
                   "一个电路。左边直流母线电容接在上、下母线之间，旁边两只串联电阻组成分压器，抽头通向读取电压的模数转换器（ADC）。"
                   "两只串联的开关构成桥臂。电流传感器可以放在三个位置：桥臂中点与电感之间的相线上（图中突出显示）；"
                   "下管与负母线之间；以及电容与桥臂之间的负母线上。负母线上的参考地符号标出控制器的电位。"))
    sch = Schematic(fig, y=26)
    top, bottom = 0, 16
    cap = sch.part("capacitor", (2, 8), label=sym("C", "dc"), side="left")
    upper_r = sch.part("resistor", (8, 3), label=sym("R", "1"), side="left")
    lower_r = sch.part("resistor", (8, 12), label=sym("R", "2"), side="left")
    upper = sch.part("mosfet", (22, 2))
    lower = sch.part("mosfet", (22, 8))
    low_side = sch.part("resistor", (22, 13), label="2", value=T("low side", "下管"))
    link = sch.part("resistor", (15, bottom), "left", label="3", value=T("DC link", "直流母线"), side="below")
    phase = sch.part("resistor", (27, 5), "left", label="1", value=T("phase", "相线"), accent=True)
    choke = sch.part("inductor", (33, 5), "left", label=sym("L"))
    sch.wire(cap.pin("a"), (2, top), (8, top), (22, top))
    sch.wire((8, top), upper_r.pin("a"))
    sch.wire(upper_r.pin("b"), lower_r.pin("a"))
    sch.wire((8, 7.5), sch.terminal((11, 7.5), T("to ADC", "至 ADC")))
    sch.wire(cap.pin("b"), (2, bottom), (8, bottom), link.pin("a"))
    sch.wire(lower_r.pin("b"), (8, bottom))
    sch.wire(link.pin("b"), (22, bottom), low_side.pin("b"))
    sch.wire(upper.pin("s"), lower.pin("d"))
    sch.wire(lower.pin("s"), low_side.pin("a"))
    sch.wire((22, 5), phase.pin("a"))
    sch.wire(phase.pin("b"), choke.pin("a"))
    sch.wire(choke.pin("b"), sch.terminal((37, 5), "a", "right"))
    sch.part("ground_signal", (5, bottom))
    sch.label((2, top), sym("V", "dc"), "above")
    sch.draw()
    return fig


# ---------------------------------------------------------------- the shunt at the switching edges (interactive)
SHUNT_Y = (17.0, 28.0)


def shunt_texts(resistance: float) -> tuple[str, str, str]:
    row = next(r for r in result()["shunt"]["sweep"] if abs(v(r["resistance"]) - resistance) < 1e-12)
    return (f"{1e3 * v(row['signal_at_peak_current']):.1f} mV", f"{v(row['loss_at_rated_current']):.2f} W",
            f"{v(row['corner_frequency']) / 1e3:.1f} kHz")


def fig_shunt(resistance: float = 1e-3) -> Figure:
    r = result()
    inductance = v(r["shunt"]["inductance_assumed"])
    trace = lab.shunt_trace(signals()["solution"], resistance, inductance, inductance / resistance)
    signal, loss, corner = shunt_texts(resistance)
    henry = f"{1e9 * inductance:g} nH"
    fig = Figure(130.0 + size("small") * 7.0,
                 T("The inductance of a shunt adds a step at every switching edge; an RC filter matched to it takes the step out",
                   "分流器的电感在每个开关沿上叠加一个台阶；与之匹配的 RC 滤波器把台阶消掉"),
                 T(f"Phase current round its peak and what the shunt reports, as a current, in A; a model with an assumed {henry}, not a measurement",
                   f"相电流峰值附近的电流和分流器的读数（折算为电流，A）；假设电感为 {henry} 的模型，不是测量值"),
                 T("One plot over two switching periods round the peak of the phase current. The current is a ripple of straight pieces near 22 A. "
                   "The voltage across the shunt, divided by its resistance, follows it but is shifted up while the current "
                   "rises and down while it falls, so it jumps at every switching instant. Behind an RC filter whose time constant equals "
                   "the inductance over the resistance, the reading lies on the current again. Drawn for 1 milliohm: 23.8 mV at the peak, "
                   "0.26 W, corner at 31.8 kHz.",
                   "一幅图，画出相电流峰值附近两个开关周期。电流是 22 A 附近由直线段组成的纹波。分流器两端电压除以其电阻后跟着它走，"
                   "但电流上升时偏高、下降时偏低，因此在每个开关时刻都有跳变。经过时间常数等于电感除以电阻的 RC 滤波器后，读数又落回电流上。"
                   "图中为 1 mΩ：峰值处 23.8 mV，损耗 0.26 W，转折频率 31.8 kHz。"), fixed=True)
    s = size("small")
    fig.text(6.0, s * 1.0, T(f"shunt of {milliohm(resistance)}: {signal} at the peak current", f"分流器 {milliohm(resistance)}：电流峰值处 {signal}"), "s")
    fig.text(6.0, s * 2.45, T(f"loss {loss} at rated current", f"额定电流下损耗 {loss}"), "s")
    fig.text(6.0, s * 3.9, T(f"corner of its inductance {corner}", f"电感的转折频率 {corner}"), "s")
    span = 1e6 * signals()["op"].t_sw
    plot = Plot(fig, 40, s * 5.0, 380, 130, (-span, span), SHUNT_Y)
    plot.grid([18.0, 20.0, 22.0, 24.0, 26.0, 28.0], ["18", "20", "22", "24", "26", unit("28", "A")], zero=False)
    micro = lambda points: [(1e6 * t, y) for t, y in points]
    plot.curve(micro(trace["raw"]), "s2")
    plot.curve(micro(trace["filtered"]), "s1 thick")   # the lab checks that it lies on the current: one line for both
    plot.xaxis()
    plot.xticks([-span, -span / 2, 0.0, span / 2, span], [MINUS + "100", MINUS + "50", "0", "50", f"100 {MU}s"])
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("current, and the reading behind the matched RC filter", "电流，以及经匹配 RC 滤波后的读数")),
                ("line", "s2", T("reading without filter", "未滤波的读数"))])
    return fig


def shunt_step(resistance: float) -> dict:
    signal, loss, corner = shunt_texts(resistance)
    row = next(r for r in result()["shunt"]["sweep"] if abs(v(r["resistance"]) - resistance) < 1e-12)
    ratio = f"{1e6 * v(row['time_constant_L_over_R']):g}"
    return {
        "number": 1e3 * resistance,
        "value": both(lambda: milliohm(resistance)),
        "alt": both(lambda: T(f"Shunt of {milliohm(resistance)}: {signal} at the peak of the current, {loss} at rated current. Its inductance over "
                              f"its resistance is {ratio} {MU}s, the corner {corner}; the smaller the shunt, the larger the steps in the reading.",
                              f"分流器 {1e3 * resistance:g} mΩ：电流峰值处 {signal}，额定电流下损耗 {loss}。电感除以电阻为 {ratio} μs，转折频率 {corner}；"
                              "分流器越小，读数上的台阶越大。")),
        "readouts": [
            {"label": both(lambda: T("Signal at the peak of the current", "电流峰值处的信号")), "value": both(lambda: signal)},
            {"label": both(lambda: T("Loss at rated current", "额定电流下的损耗")), "value": both(lambda: loss)},
            {"label": both(lambda: T("Corner of the inductance", "电感的转折频率")), "value": both(lambda: corner)},
        ],
    }


# ---------------------------------------------------------------- the current transformer: droop and saturation
def fig_transformer() -> Figure:
    ct = result()["current_transformer"]
    sat = ct["saturation"]
    stop = 4e-3
    response = lab.ct_step_response(result(), stop)
    step, tau, t_sat = v(sat["step_of_primary_current"]), v(ct["time_constant"]), v(sat["time_to_saturation"])
    fig = Figure(140.0 + size("small") * 5.2,
                 T("A current transformer forgets a direct current: the reading droops, and the core saturates",
                   "电流互感器记不住直流：读数逐渐下垂，磁芯随后饱和"),
                 T(f"What the transformer reports of a current that steps to {step:.1f} A and stays, in A; a model of an assumed core, not a measurement",
                   f"电流阶跃到 {step:.1f} A 并保持不变时互感器的读数（A）；假设磁芯的模型，不是测量值"),
                 T("One plot over four milliseconds. The current steps from zero to 22.7 A and stays there. The reading of a transformer "
                   "whose core never saturates starts at the full value and decays with a time constant of 2 ms. With the assumed core "
                   "the reading follows that curve for 0.28 ms, then the core saturates and the reading collapses to zero.",
                   "一幅四毫秒的图。电流从零阶跃到 22.7 A 并保持。磁芯永不饱和的互感器，读数从满值开始，以 2 ms 的时间常数衰减。"
                   "对于假设的磁芯，读数沿这条曲线走 0.28 ms，之后磁芯饱和，读数跌到零。"))
    s = size("small")
    fig.text(6.0, s * 1.0, T(f"time constant {1e3 * tau:.1f} ms: high-pass corner {v(ct['high_pass_corner']):.1f} Hz",
                             f"时间常数 {1e3 * tau:.1f} ms：高通转折频率 {v(ct['high_pass_corner']):.1f} Hz"), "s")
    fig.text(6.0, s * 2.45, T(f"the assumed core saturates after {1e3 * t_sat:.2f} ms", f"假设的磁芯在 {1e3 * t_sat:.2f} ms 后饱和"), "s")
    plot = Plot(fig, 40, s * 3.6, 380, 140, (-0.4, 1e3 * stop), (0.0, 24.0))
    plot.grid([0.0, 10.0, 20.0], ["0", "10", unit("20", "A")])
    milli = lambda points: [(1e3 * t, y) for t, y in points]
    plot.curve([(-0.4, 0.0), (0.0, 0.0), (0.0, step), (1e3 * stop, step)], "s1 thick")
    plot.curve(milli(response["ideal"]), "s2 dash")
    plot.curve(milli(response["saturating"]), "s2 thick")
    plot.marker(1e3 * t_sat, v(sat["reading_at_saturation"]), "s2f")
    plot.xaxis()
    plot.xticks([0.0, 1.0, 2.0, 3.0, 4.0], ["0", "1", "2", "3", "4 ms"])
    fig.cursor = s * 0.4
    fig.legend([("line", "s1", T("current", "电流")), ("line", "s2", T("reading, assumed core", "读数，假设的磁芯")),
                ("dash", "s2", T("reading if the core never saturated", "磁芯永不饱和时的读数"))])
    return fig


# ---------------------------------------------------------------- the Hall sensor: offset and delay
def fig_hall() -> Figure:
    h = result()["hall"]
    offset, lost, sampling = v(h["offset_as_current"]), v(h["phase_lost_at_crossover"]), v(h["phase_the_sampling_delay_costs"])
    peak, omega = signals()["fundamental_peak"], signals()["op"].omega
    crossover, bandwidth = v(h["loop_crossover"]), v(h["bandwidth"])
    fig = Figure(84.0 + 84.0 + size("small") * 7.6,
                 T("An offset in the reading becomes a direct current in the output; the delay of this sensor costs the loop little",
                   "读数里的失调变成输出中的直流；这只传感器的延迟对环路影响很小"),
                 T("Above: phase current at its zero crossing, in A. Below: phase a one-pole sensor takes from the current loop, "
                   "against its bandwidth. A model, not a measurement",
                   "上：过零点附近的相电流（A）。下：单极点传感器使电流环损失的相位，横轴为其带宽。模型，不是测量值"),
                 T("Two panels. Above, two parallel lines through the zero crossing of the phase current: the upper one is the reading, which the "
                   "controller holds on its reference, and the lower one the current that really flows, 0.25 A below it everywhere. "
                   "Below, the phase lost at the crossover of the current loop falls as the bandwidth of the sensor rises: about "
                   "14 degrees at 2 kHz and 0.6 degrees at the assumed 50 kHz. A dashed line marks the 27.1 degrees that the "
                   "sampling delay of the loop already costs.",
                   "两幅图。上图：相电流过零点处的两条平行线，一条是控制器保持在给定值上的读数，另一条是实际流过的电流，处处比读数低 0.25 A。"
                   "下图：电流环穿越频率处损失的相位随传感器带宽升高而减小：2 kHz 时约 14°，假设的 50 kHz 时为 0.6°。"
                   "虚线标出环路采样延迟本身已经占去的 27.1°。"))
    s = size("small")
    span = 0.15e-3
    top = Plot(fig, 40, s * 2.3, 380, 84, (-1e3 * span, 1e3 * span), (-1.4, 1.4))
    top.grid([-1.0, 0.0, 1.0], [MINUS + "1", "0", unit("1", "A")])
    reading = [(1e3 * t, peak * math.sin(omega * t)) for t in (-span, span)]
    top.curve(reading, "s2 thick")
    top.curve([(t, y - offset) for t, y in reading], "s1 thick")
    top.label(-1e3 * span, 0.8, T("reading", "读数"), dx=units(6))
    top.label(1e3 * span, -0.95, T("current", "电流"), "end", dx=-units(6))
    top.xaxis()
    top.xticks([-0.1, 0.0, 0.1], [MINUS + "0.1", "0", "0.1 ms"])
    second = top.y + top.h + s * 2.9
    xr = (math.log10(2e3), 6.0)
    low = Plot(fig, 40, second + s * 0.7, 380, 84, xr, (-3.0, 32.0))
    low.grid([0.0, 10.0, 20.0, 30.0], ["0" + DEGREE, "10" + DEGREE, "20" + DEGREE, "30" + DEGREE])
    log_ticks(low, [4.0, 5.0, 6.0], ["10 kHz", "100 kHz", "1 MHz"])
    low.reference(sampling)
    low.label(xr[1], sampling, T(f"sampling delay of the loop: {sampling:.1f}{DEGREE}", f"环路的采样延迟：{sampling:.1f}{DEGREE}"), "end",
              dx=-units(4), dy=s * 1.1, cls="s secf")
    low.curve([(x, lab.phase_lost(crossover, 10.0 ** x)) for x in (xr[0] + (xr[1] - xr[0]) * k / 120 for k in range(121))], "s4 thick")
    low.marker(math.log10(bandwidth), lost, "s4f")
    low.label(math.log10(bandwidth), lost, T(f"{bandwidth / 1e3:.0f} kHz: {lost:.2f}{DEGREE}", f"{bandwidth / 1e3:.0f} kHz：{lost:.2f}{DEGREE}"),
              "middle", dy=-s * 0.9)
    fig.line(low.x, low.y + low.h, low.x + low.w, low.y + low.h, "zero thin")
    fig.text(6.0, s * 1.0, T(f"offset {percent(v(h['offset_as_share_of_full_scale']))} of {v(h['full_scale_current']):.0f} A: {'lines' if narrow() else 'the lines lie'} {offset:.2f} A apart",
                             f"失调为 {v(h['full_scale_current']):.0f} A 的 {percent(v(h['offset_as_share_of_full_scale']))}：两条线相差 {offset:.2f} A"), "s")
    fig.text(6.0, second, T(f"phase lost at {crossover:.0f} Hz against sensor bandwidth", f"{crossover:.0f} Hz 处损失的相位，横轴为传感器带宽"), "s")
    return fig


# ---------------------------------------------------------------- the divider: loss against loading
def megohm(resistance: float) -> str:
    return f"{resistance / 1e6:g} M{OMEGA}"


def fig_divider() -> Figure:
    d = result()["divider"]
    rows = d["sweep"]
    chosen = v(d["upper_string"])
    worst = v(d["error_worst_case_at_the_link"])
    fig = Figure(76.0 + 86.0 + size("small") * 7.4,
                 T("A larger divider wastes less and is loaded more; the tolerance of its resistors stays whatever their value",
                   "分压器阻值越大，损耗越小，受负载影响越大；电阻容差带来的误差则与阻值无关"),
                 T("Against the resistance of the upper string: its loss in W, and below the error at the DC link in V that the current "
                   "into the following stage causes. A calculation on assumed parts, not a measurement",
                   "横轴为上臂电阻：上图是它的损耗（W），下图是后级输入电流在直流母线读数上造成的误差（V）。对假设元件的计算，不是测量值"),
                 T("Two panels with logarithmic axes from 100 kilohms to 100 megohms. Above, the loss of the divider at 800 V falls in "
                   "proportion as the resistance rises: 6.4 W at 100 kilohms, 0.32 W at the chosen 2 megohms. Below, the error caused by "
                   "100 nA flowing into the following stage rises in proportion: 0.2 V at 2 megohms, 10 V at 100 megohms. A dashed line "
                   "at 15.9 V marks the worst-case error of resistors with a tolerance of 1 percent, which no choice of resistance changes.",
                   "两幅对数坐标图，横轴从 100 kΩ 到 100 MΩ。上图：800 V 下分压器的损耗随电阻增大成比例下降：100 kΩ 时 6.4 W，所选的 2 MΩ 时 0.32 W。"
                   "下图：流入后级的 100 nA 造成的误差成比例上升：2 MΩ 时 0.2 V，100 MΩ 时 10 V。"
                   "15.9 V 处的虚线是容差 1% 的电阻在最坏情况下的误差，改变阻值不能改变它。"))
    s = size("small")
    xr = (5.0, 8.0)
    xs = [math.log10(v(row["upper_string"])) for row in rows]
    top = Plot(fig, 40, s * 2.3, 380, 76, xr, (-3.0, 1.0))
    top.grid([-3.0, -2.0, -1.0, 0.0, 1.0], ["", unit("0.01", "W"), "", "1 W", ""], zero=False)
    log_ticks(top, [5.0, 6.0, 7.0, 8.0], ["", "", "", ""])
    top.curve([(x, math.log10(v(row["power"]))) for x, row in zip(xs, rows)], "s1 thick")
    top.marker(math.log10(chosen), math.log10(v(d["power"])), "s1f")
    top.label(math.log10(chosen), math.log10(v(d["power"])), f"{megohm(chosen)}: {v(d['power']):.2f} W", dx=units(9), dy=-s * 0.3)
    top.xaxis()
    second = top.y + top.h + s * 1.9
    low = Plot(fig, 40, second + s * 0.7, 380, 86, xr, (-2.0, 2.0))
    low.grid([-2.0, -1.0, 0.0, 1.0, 2.0], ["", "0.1 V", "", "10 V", ""], zero=False)
    low.reference(math.log10(worst), T(f"tolerance, first order: {worst:.1f} V", f"容差（一阶）：{worst:.1f} V"), above=False)
    low.curve([(x, math.log10(v(row["loading_error_at_the_link"]))) for x, row in zip(xs, rows)], "s2 thick")
    low.marker(math.log10(chosen), math.log10(v(d["loading_error_at_the_link"])), "s2f")
    low.label(math.log10(chosen), math.log10(v(d["loading_error_at_the_link"])), f"{megohm(chosen)}: {v(d['loading_error_at_the_link']):.1f} V",
              dx=units(9), dy=s * 1.0)
    log_ticks(low, [5.0, 6.0, 7.0, 8.0], [f"100 k{OMEGA}", f"1 M{OMEGA}", f"10 M{OMEGA}", f"100 M{OMEGA}"])
    low.xaxis()
    fig.text(6.0, s * 1.0, T(f"loss of the divider at {v(result()['signals']['dc_link_voltage']):.0f} V", f"{v(result()['signals']['dc_link_voltage']):.0f} V 下分压器的损耗"), "s")
    fig.text(6.0, second, T(f"error from {1e9 * v(d['leakage_current_assumed']):.0f} nA into the following stage",
                            f"{1e9 * v(d['leakage_current_assumed']):.0f} nA 流入后级造成的误差"), "s")
    return fig


# ---------------------------------------------------------------- the comparison
def hertz(frequency: float) -> str:
    if frequency >= 1e6:
        return f"{frequency / 1e6:.1f} MHz"
    if frequency >= 1e3:
        return f"{frequency / 1e3:.1f} kHz" if frequency < 1e4 else f"{frequency / 1e3:.0f} kHz"
    return f"{frequency:.1f} Hz"


def comparison_rows() -> list[dict]:
    """The texts of the four rows, from the lab's comparison."""
    r = result()
    shunt, ct, hall, divider = r["comparison"]
    resistance = v(r["shunt"]["resistance"])
    names = [T(f"Shunt of {milliohm(resistance)}: isolated only by its amplifier", f"{milliohm(resistance)} 分流器：靠放大器才隔离"),
             T("Current transformer: isolated", "电流互感器：隔离"),
             T("Hall sensor: isolated", "霍尔传感器：隔离"),
             T("Divider on the DC link: not isolated", "直流母线分压器：不隔离")]
    details = [
        T(f"error {percent(v(shunt['error_at_operating_point']))}, loss {v(shunt['loss']):.2f} W",
          f"误差 {percent(v(shunt['error_at_operating_point']))}，损耗 {v(shunt['loss']):.2f} W"),
        T(f"at {v(r['signals']['output_frequency']):.0f} Hz at most {percent(v(r['current_transformer']['at_the_fundamental']['share_of_the_current_reported']))} "
          f"of the current, and the assumed core saturates; loss {v(ct['loss']):.2f} W",
          f"{v(r['signals']['output_frequency']):.0f} Hz 时最多报出电流的 {percent(v(r['current_transformer']['at_the_fundamental']['share_of_the_current_reported']))}，"
          f"且假设的磁芯会饱和；损耗 {v(ct['loss']):.2f} W"),
        T(f"error {percent(v(hall['error_at_operating_point']))}, supply {1e3 * v(hall['loss']):.0f} mW",
          f"误差 {percent(v(hall['error_at_operating_point']))}，供电 {1e3 * v(hall['loss']):.0f} mW"),
        T(f"error {percent(v(divider['error_at_operating_point']))}, loss {v(divider['loss']):.2f} W",
          f"误差 {percent(v(divider['error_at_operating_point']))}，损耗 {v(divider['loss']):.2f} W"),
    ]
    return [{"name": name, "detail": detail, "dc": row["passes_dc"], "low": v(row["lower_corner"]), "high": v(row["upper_corner"])}
            for name, detail, row in zip(names, details, r["comparison"])]


def fig_comparison() -> Figure:
    r = result()
    rows = comparison_rows()
    s = size("small")
    line = s * 1.45
    fundamental, switching = v(r["signals"]["output_frequency"]), v(r["signals"]["switching_frequency"])
    fig = Figure(60.0 + len(rows) * (line * 3.0 + 22.0),
                 T("Only the current transformer misses direct current; the others differ in error, loss and isolation",
                   "只有电流互感器测不了直流；其余几种的差别在误差、损耗和隔离",),
                 T("Band each sensor passes, with its error at the operating point before calibration and its loss; computed from assumed parts, not measured",
                   "各传感器的通带，以及校准前在工作点的误差和损耗；由假设元件算出，不是测量值"),
                 T("Four horizontal bars on a logarithmic frequency axis from direct current to 10 MHz, with the 50 Hz of the output and "
                   "the 10.05 kHz of the switching marked. The shunt with its amplifier passes direct current up to 200 kHz, with an "
                   "error of 1.4 percent and 0.26 W. The current transformer passes 79.6 Hz to 3.2 MHz, reports at most 53.2 percent "
                   "of a 50 Hz current, and its assumed core saturates on it. The Hall sensor passes direct current up to 50 kHz with 2.1 percent. The divider passes direct "
                   "current up to 2.4 kHz with 2.0 percent and 0.32 W, and is not isolated.",
                   "对数频率轴上的四条横条，从直流到 10 MHz，并标出 50 Hz 的输出频率和 10.05 kHz 的开关频率。"
                   "分流器加放大器从直流通到 200 kHz，误差 1.4%，损耗 0.26 W。电流互感器通过 79.6 Hz 到 3.2 MHz，对 50 Hz 电流最多报出 53.2%，而且假设的磁芯会饱和。"
                   "霍尔传感器从直流通到 50 kHz，误差 2.1%。分压器从直流通到 2.4 kHz，误差 2.0%，损耗 0.32 W，且不隔离。"))
    left, right, x0, x1 = 0.0, 7.0, 40.0, 420.0
    px = lambda decade: x0 + (x1 - x0) * (decade - left + 1.0) / (right - left + 1.0)   # one decade of room at the left stands for DC
    y = s * 0.4
    marks = []
    for row in rows:
        width = 428.0
        for text in wrap(row["name"], "small", width):
            y += line
            fig.text(6.0, y, text, "s")
        bar_top = y + s * 0.55
        start = px(-1.0) if row["dc"] else px(math.log10(row["low"]))
        stop = px(math.log10(row["high"]))
        fig.fill_rect(start, bar_top, stop - start, 10.0, "s1f" if row["dc"] else "s2f", 2.0)
        marks.append((bar_top, bar_top + 10.0))
        ends = hertz(row["high"]) if row["dc"] else f"{hertz(row['low'])} {T('to', '至')} {hertz(row['high'])}"
        y = bar_top + 10.0
        for text in wrap(f"{T('DC to', '直流至') + ' ' if row['dc'] else ''}{ends}{T('; ', '；')}{row['detail']}", "small", width):
            y += line
            fig.text(6.0, y, text, "s secf")
        y += s * 0.7
    axis = y + s * 0.3
    for frequency in (fundamental, switching):
        x = px(math.log10(frequency))
        for bar_top, bar_bottom in marks:
            fig.line(x, bar_top - 3.0, x, bar_bottom + 3.0, "sec thin")
        fig.line(x, axis - 3.0, x, axis, "sec thin")
    fig.line(x0, axis, x1, axis, "zero thin")
    for decade, label, name in ((-1.0, T("DC", "直流"), ""), (math.log10(fundamental), f"{fundamental:.0f} Hz", T("output", "输出")),
                                (math.log10(switching), f"{switching / 1e3:.2f} kHz", T("switching", "开关")), (7.0, "10 MHz", "")):
        anchor = "start" if decade < 0 else ("end" if decade > 6 else "middle")
        fig.text(px(decade), axis + s * 1.25, label, "s secf num", anchor)
        if name:
            fig.text(px(decade), axis + s * 2.6, name, "s secf", anchor)
    fig.cursor = s * 0.4
    fig.legend([("box", "s1f", T("passes direct current", "能通过直流")), ("box", "s2f", T("alternating current only", "只通过交流"))])
    return fig


FIGURES = {
    "p3-places": fig_places,
    "p3-shunt": fig_shunt,
    "p3-transformer": fig_transformer,
    "p3-hall": fig_hall,
    "p3-divider": fig_divider,
    "p3-comparison": fig_comparison,
}

INTERACTIVE = {
    "p3-shunt": {
        "parameter": {"id": "shunt", "kind": "range", "label": lambda: T("Resistance of the shunt", "分流器电阻")},
        "steps": lab.SHUNTS, "default": 1e-3, "frame": fig_shunt, "describe": shunt_step,
    },
}
