"""Figures of the lesson "Conducted EMI and filter design" (practice lesson E2), drawn from labs/power-electronics/
emi_conducted.py. Every curve is a calculation on a model with assumed values: none is a measurement, none imitates an
instrument, and the limit drawn is an assumed line taken from no standard. The key picture is a schematic, drawn with
the schematic kit."""
from __future__ import annotations

import functools
import math

import emi_conducted as lab
from figure_tools import narrow, MINUS, MU, OMEGA, Figure, Plot, Schematic, T, both, log_ticks, size, sym, unit, units, v

OUT = "assets/power-electronics/layout-and-emi"
PREFIX = "e2-"
DBUV = "dB" + MU + "V"


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


def db(value: float) -> str:
    return f"{value:.1f} dB".replace("-", MINUS)


def level(quantity: dict) -> str:
    return f"{v(quantity):.1f} {DBUV}".replace("-", MINUS)


def hertz(value: float) -> str:
    if value >= 1e6:
        return f"{value / 1e6:.2f} MHz" if value < 1e7 and abs(value / 1e6 - round(value / 1e6)) > 1e-9 else f"{value / 1e6:.0f} MHz"
    return f"{value / 1e3:.1f} kHz" if abs(value / 1e3 - round(value / 1e3)) > 1e-9 else f"{value / 1e3:.0f} kHz"


def micro_henry(value: float) -> str:
    return f"{1e6 * value:g} {MU}H"


def lg(value: float) -> float:
    return math.log10(value)


def clipped(points: list[tuple[float, float]], low: float, high: float) -> list[tuple[float, float]]:
    return [(x, min(max(y, low), high)) for x, y in points]


def odd(key: str) -> list[tuple[float, float]]:
    """Level of the odd harmonics on a supply line against the logarithm of the frequency."""
    return [(lg(v(row["frequency"])), v(row[key])) for row in result()["spectrum"] if row["order"] % 2]


# ----------------------------------------------------------------------------- key picture

def fig_paths() -> Figure:
    ohm = f"{lab.LINE_IMPEDANCE:.0f} {OMEGA}"
    fig = Figure(230, T("Differential-mode current goes out on one supply line and back on the other; common-mode current goes out on both and back through the chassis",
                        "差模电流从一条电源线流出、从另一条流回；共模电流从两条线同时流出、经机壳流回"),
                 T("Circuit of the model: the converter, its two supply lines, a measuring resistance from each line to chassis and the stray "
                   "capacitance to chassis; the supply side is taken as open for the noise; values assumed",
                   "模型的电路：变换器、两条电源线、每条线到机壳的测量电阻以及到机壳的寄生电容；对噪声而言电源侧视为开路；数值为假设值"),
                 T(f"A schematic. Two supply lines run from the supply on the left to the converter on the right. From each line a resistor of {ohm} "
                   "goes down to a chassis conductor, and a dashed stray capacitance joins the converter to the same chassis. Blue arrows show the "
                   "differential-mode current: out of the converter on the upper line, through the two resistors one after the other, and back on the lower line. Orange arrows show the common-mode "
                   "current: out on both lines and back along the chassis through the stray capacitance.",
                   f"电路原理图。两条电源线从左边的电源通到右边的变换器。每条线各经一只 {ohm} 的电阻向下接到机壳导体，一只用虚线画出的寄生电容把变换器接到同一机壳。"
                   "蓝色箭头表示差模电流：从变换器沿上面的线流出，先后经过两只电阻，沿下面的线流回。橙色箭头表示共模电流：沿两条线同时流出，再沿机壳经寄生电容流回。"))
    sch = Schematic(fig, y=24)
    block = sch.box(22, -1, 11, 7, [T("converter", "变换器"), T("(noise)" if narrow() else "(noise source)", "（噪声源）")])
    plus, minus = sch.terminal((0, 1), T("supply", "电源"), "left"), sch.terminal((0, 5))
    upper = sch.part("resistor", (4, 8), label=ohm, side="left")
    lower = sch.part("resistor", (9, 8), label=ohm, side="left")
    stray = sch.part("capacitor", (27.5, 9), label=sym("C", "s"), side="right", cls="sec dash")
    sch.wire(plus, (22, 1))
    sch.wire(minus, (22, 5))
    sch.wire((4, 1), upper.pin("a"))
    sch.wire((9, 5), lower.pin("a"))
    sch.wire(upper.pin("b"), (4, 11), stray.pin("b"))
    sch.wire(lower.pin("b"), (9, 11))
    sch.wire((27.5, 6), stray.pin("a"), cls="sec dash")
    sch.part("ground_chassis", (15, 11), label=T("chassis", "机壳"), side="below")
    # Differential mode (blue): out on the upper line, down the first resistor, along the chassis to the second, back on the lower line.
    sch.arrow((20.5, 0.5), (14.5, 0.5), None, "s1")
    sch.arrow((5.5, 10.5), (7.5, 10.5), None, "s1")
    sch.arrow((14.5, 4.5), (20.5, 4.5), None, "s1")
    # Common mode (orange): out on both lines, down both resistors, back along the chassis and through the stray capacitance.
    sch.arrow((20.5, 1.5), (14.5, 1.5), None, "s2")
    sch.arrow((20.5, 5.5), (14.5, 5.5), None, "s2")
    sch.arrow((5.5, 6.5), (5.5, 9.5), None, "s2")
    sch.arrow((10.5, 6.5), (10.5, 9.5), None, "s2")
    sch.arrow((17.5, 10.5), (23.5, 10.5), None, "s2")
    sch.draw()
    fig.cursor = size("small") * 0.6
    fig.legend([("line", "s1", T("differential-mode current: out on one line and back on the other, the two resistors in series", "差模电流：一条线去、另一条线回，两只电阻串联")),
                ("line", "s2", T("common-mode current: out on both lines and back along the chassis, the two resistors in parallel", "共模电流：两条线同去、沿机壳返回，两只电阻并联")),
                ("dash", "sec", T("stray capacitance from the switch node to chassis", "开关节点到机壳的寄生电容"))])
    return fig


# ----------------------------------------------------------------------------- the differential-mode source

def stems(plot: Plot, points: list[tuple[float, float]], cls: str) -> None:
    low = plot.yr[0]
    for x, y in points:
        if y > low:
            plot.fig.line(plot.px(x), plot.py(low), plot.px(x), plot.py(min(y, plot.yr[1])), cls)


def fig_dm_source() -> Figure:
    r = result()
    run, dm = r["running_design"], r["differential_mode"]
    env = dm["envelope"]
    period, on, edge = 1.0 / v(r["inputs"]["frequency"]), v(run["on_time"]), v(r["inputs"]["edge_time"])
    f1, f2 = v(env["first_corner"]), v(env["second_corner"])
    s = size("small")
    fig = Figure(300, T("The input current is a train of pulses: its harmonics fall slowly, then twice as fast beyond the corner set by the edge",
                        "输入电流是一串脉冲：谐波先缓慢下降，过了由开关沿决定的转折频率后下降加倍"),
                 T("Above: current of the upper switch, in A, against time in " + MU + "s. Below: amplitude of its harmonics, in A, against frequency, both "
                   "scales logarithmic. A calculation, not a measurement",
                   "上：上管电流（A）随时间（" + MU + "s）的变化。下：其各次谐波的幅值（A）随频率的变化，双对数坐标。计算结果，不是测量值"),
                 T(f"Above, a pulse train: during {1e6 * on:.0f} microseconds of every {1e6 * period:.0f} the current rises from {v(run['pulse_from']):.1f} to "
                   f"{v(run['pulse_to']):.1f} A, otherwise it is zero. Below, its harmonics from {hertz(v(r['inputs']['frequency']))} to "
                   f"{hertz(lab.RANGE_STOP)} as vertical lines under a dashed envelope, which is flat up to {hertz(f1)}, falls by 20 dB per decade "
                   f"up to {hertz(f2)} and by 40 dB per decade beyond.",
                   f"上图是一串脉冲：每 {1e6 * period:.0f} 微秒中有 {1e6 * on:.0f} 微秒电流从 {v(run['pulse_from']):.1f} A 升到 {v(run['pulse_to']):.1f} A，"
                   f"其余时间为零。下图是它从 {hertz(v(r['inputs']['frequency']))} 到 {hertz(lab.RANGE_STOP)} 的各次谐波，画成竖线，上方是虚线包络："
                   f"到 {hertz(f1)} 为止是平的，到 {hertz(f2)} 为止每十倍频程下降 20 dB，此后每十倍频程下降 40 dB。"))
    top = s * 1.3
    wave = Plot(fig, 44, top, 380, 62, (0.0, 20.0), (0.0, 3.2))
    wave.grid([0.0, 1.0, 2.0, 3.0], ["0", "", "", unit("3", "A")])
    knots = [(1e6 * v(k["time"]), v(k["value"])) for k in r["waveforms"]["switch_current"]]
    wave.curve(knots + [(t + 1e6 * period, x) for t, x in knots[1:]], "s1 thick")
    wave.xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", unit("20", MU + "s")])
    spec = Plot(fig, 44, top + 62 + s * 3.2, 380, 150, (4.5, lg(lab.RANGE_STOP) + 0.02), (-4.0, 0.8))
    spec.grid([-3.0, -2.0, -1.0, 0.0], ["0.001", "0.01", "0.1", unit("1", "A")], zero=False)
    log_ticks(spec, [5.0, 6.0, 7.0], ["100 kHz", "1 MHz", "10 MHz"])
    stems(spec, [(lg(v(row["frequency"])), lg(max(v(row["current_amplitude"]), 1e-9))) for row in spectrum_currents("dm")], "s1 thin")
    height = v(env["height"])
    corners = [10.0 ** 4.5, f1, f2, lab.RANGE_STOP]
    spec.curve([(lg(f), lg(lab.envelope(height, on, edge, period, f))) for f in corners], "sec dash")
    for f in (f1, f2):
        spec.marker(lg(f), lg(lab.envelope(height, on, edge, period, f)), "secf")
    spec.xaxis()
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T("harmonics of the switch current", "上管电流的各次谐波")),
                ("dash", "sec", T(f"envelope: flat, {MINUS}20 dB/decade from {hertz(f1)}, {MINUS}40 dB/decade from {hertz(f2)}",
                                  f"包络：先平，自 {hertz(f1)} 起 {MINUS}20 dB/十倍频程，自 {hertz(f2)} 起 {MINUS}40 dB/十倍频程"))])
    fig.note(T(f"Model of the 24 V cell with an assumed edge time of {1e9 * edge:.0f} ns; the two corners are 1/({chr(960)} t_on) and 1/({chr(960)} t_e).",
               f"24 V 开关单元的模型，开关沿时间假设为 {1e9 * edge:.0f} ns；两个转折频率分别为 1/({chr(960)} t_on) 和 1/({chr(960)} t_e)。"))
    return fig


@functools.lru_cache(maxsize=2)
def spectrum_currents(mode: str) -> tuple:
    """Current amplitude of every harmonic up to the end of the assumed range, from the lab's rows."""
    r = result()
    rows = lab.spectrum(switching_point(), v(r["inputs"]["v_high"]), v(r["inputs"]["duty"]), v(r["inputs"]["frequency"]),
                        v(r["inputs"]["edge_time"]), v(r["inputs"]["stray_capacitance"]), lab.parts_of(r))
    key = "switch_current" if mode == "dm" else "cm_current"
    return tuple({"frequency": lab.q(row["frequency"], "Hz"), "current_amplitude": lab.q(row[key], "A")} for row in rows)


def switching_point() -> dict:
    i = result()["inputs"]
    return lab.switching_cell.cell(v(i["v_high"]), v(i["duty"]), v(i["load"]), v(i["frequency"]), v(i["inductance"]), 100e-6)


# ----------------------------------------------------------------------------- the common-mode source

def fig_cm_source() -> Figure:
    r = result()
    cm, run = r["common_mode"], r["running_design"]
    env = cm["envelope"]
    v_high, edge = v(r["inputs"]["v_high"]), v(r["inputs"]["edge_time"])
    period, on, stray = 1.0 / v(r["inputs"]["frequency"]), v(run["on_time"]), v(r["inputs"]["stray_capacitance"])
    pulse, flat, f2 = 1e3 * v(cm["current_pulse"]), v(env["flat_current_between_the_corners"]), v(env["second_corner"])
    ns = 1e9 * edge
    s = size("small")
    fig = Figure(300, T("Every edge of the switch node pushes a pulse of current through the stray capacitance: its harmonics do not fall until the edge corner",
                        "开关节点的每个沿都经寄生电容推出一个电流脉冲：它的谐波直到开关沿的转折频率才开始下降"),
                 T("Above: one rising edge of the switch-node voltage, in V, and the current through the stray capacitance, in mA, against time in ns. Below: harmonics "
                   "of that current against frequency, both scales logarithmic. A calculation, not a measurement",
                   "上：开关节点电压的一个上升沿（V）和流过寄生电容的电流（mA）随时间（ns）的变化。下：该电流的各次谐波随频率的变化，双对数坐标。计算结果，不是测量值"),
                 T(f"Above left, the switch-node voltage rises from 0 to {v_high:.0f} V in {ns:.0f} ns. Above right, during those {ns:.0f} ns a current of "
                   f"{pulse:.0f} mA flows through the stray capacitance of {1e12 * stray:.0f} pF. Below, the odd harmonics of that current from "
                   f"{hertz(v(r['inputs']['frequency']))} to {hertz(lab.RANGE_STOP)}: all close to {1e6 * flat:.0f} microamperes up to {hertz(f2)}, then falling by "
                   "20 dB per decade.",
                   f"左上：开关节点电压在 {ns:.0f} ns 内从 0 升到 {v_high:.0f} V。右上：在这 {ns:.0f} ns 内，有 {pulse:.0f} mA 的电流流过 {1e12 * stray:.0f} pF 的寄生电容。"
                   f"下：该电流从 {hertz(v(r['inputs']['frequency']))} 到 {hertz(lab.RANGE_STOP)} 的奇次谐波：到 {hertz(f2)} 为止都接近 {1e6 * flat:.0f} 微安，"
                   "此后每十倍频程下降 20 dB。"))
    top = s * 2.7
    left = Plot(fig, 44, top, 140, 58, (-20.0, 100.0), (0.0, 30.0))
    right = Plot(fig, 268, top, 152, 58, (-20.0, 100.0), (0.0, 15.0))
    fig.text(left.x, top - s * 0.7, T("switch-node voltage", "开关节点电压"), "s")
    fig.text(right.x, top - s * 0.7, T("current to chassis", "流向机壳的电流"), "s")
    left.grid([0.0, v_high], ["0", unit(f"{v_high:.0f}", "V")])
    left.curve([(-20.0, 0.0), (0.0, 0.0), (ns, v_high), (100.0, v_high)], "s1 thick")
    right.grid([0.0, pulse], ["0", f"{pulse:.0f} mA"])
    right.curve([(-20.0, 0.0), (0.0, 0.0), (0.0, pulse), (ns, pulse), (ns, 0.0), (100.0, 0.0)], "s2 thick")
    for plot in (left, right):
        plot.xticks([0.0, ns, 80.0], ["0", f"{ns:.0f}", unit("80", "ns")])
    spec = Plot(fig, 44, top + 58 + s * 3.2, 380, 140, (4.5, lg(lab.RANGE_STOP) + 0.02), (-5.3, -3.3))
    spec.grid([-5.0, -4.0], [f"10 {MU}A", f"100 {MU}A"], zero=False)
    log_ticks(spec, [5.0, 6.0, 7.0], ["100 kHz", "1 MHz", "10 MHz"])
    stems(spec, [(lg(v(row["frequency"])), lg(max(v(row["current_amplitude"]), 1e-12))) for row in spectrum_currents("cm")], "s2 thin")
    corners = [v(r["inputs"]["frequency"]), f2, lab.RANGE_STOP]
    spec.curve([(lg(f), lg(lab.cm_current_envelope(v_high, on, edge, period, stray, f))) for f in corners], "sec dash")
    spec.marker(lg(f2), lg(lab.cm_current_envelope(v_high, on, edge, period, stray, f2)), "secf")
    spec.xaxis()
    fig.cursor = s * 1.6
    fig.legend([("line", "s2", T("odd harmonics of the current to chassis", "流向机壳电流的奇次谐波")),
                ("dash", "sec", T(f"envelope: {1e6 * flat:.0f} {MU}A, then {MINUS}20 dB/decade from {hertz(f2)}",
                                  f"包络：{1e6 * flat:.0f} {MU}A，自 {hertz(f2)} 起 {MINUS}20 dB/十倍频程"))])
    fig.note(T(f"Model with an assumed stray capacitance of {1e12 * stray:.0f} pF and an assumed edge of {ns:.0f} ns; at the falling edge the pulse is negative.",
               f"模型：寄生电容假设为 {1e12 * stray:.0f} pF，开关沿假设为 {ns:.0f} ns；下降沿处脉冲为负。"))
    return fig


# ----------------------------------------------------------------------------- the noise against the assumed limit

def fig_limit() -> Figure:
    r = result()
    lim = r["limit"]
    need_dm, need_cm = lim["differential_mode"], lim["common_mode"]
    limit, margin, start, stop = v(lim["level"]), v(lim["margin"]), v(lim["from"]), v(lim["to"])
    f_dec = v(need_dm["deciding_harmonic"]["frequency"])
    s = size("small")
    fig = Figure(250, T(f"Both modes lie above the assumed limit, and the lowest harmonic inside its range, at {hertz(f_dec)}, asks for the most",
                        f"两种模式都高于假设的限值，而限值范围内最低的那次谐波（{hertz(f_dec)}）要求最高"),
                 T(f"Level on one supply line without a filter, in {DBUV}, against frequency: odd harmonics of each mode. Model, not a measurement; "
                   "the limit is assumed and taken from no standard",
                   f"不加滤波器时一条电源线上的电平（{DBUV}）随频率的变化：两种模式的奇次谐波。模型结果，不是测量值；限值为假设值，不取自任何标准"),
                 T(f"Two falling curves of the level on a supply line and a horizontal dashed limit at {limit:.0f} {DBUV} from {hertz(start)} to {hertz(stop)}. "
                   f"At {hertz(f_dec)} the differential mode stands at {level(need_dm['level'])} and needs {db(v(need_dm['required_attenuation']))} of "
                   f"attenuation to lie {margin:.0f} dB below the limit; the common mode stands at {level(need_cm['level'])} and needs "
                   f"{db(v(need_cm['required_attenuation']))}.",
                   f"两条表示电源线上电平的下降曲线，以及一条从 {hertz(start)} 到 {hertz(stop)}、位于 {limit:.0f} {DBUV} 的水平虚线限值。在 {hertz(f_dec)} 处，"
                   f"差模为 {level(need_dm['level'])}，要比限值低 {margin:.0f} dB 需要衰减 {db(v(need_dm['required_attenuation']))}；共模为 "
                   f"{level(need_cm['level'])}，需要衰减 {db(v(need_cm['required_attenuation']))}。"))
    plot = Plot(fig, 44, s * 1.3, 380, 190, (5.0 - 0.06, lg(stop) + 0.02), (20.0, 110.0))
    plot.band(lg(f_dec) - 0.035, lg(f_dec) + 0.035, "accent")
    plot.grid([40.0, 60.0, 80.0, 100.0], ["40", "60", "80", unit("100", DBUV)], zero=False)
    log_ticks(plot, [5.0, 6.0, 7.0], ["100 kHz", "1 MHz", "10 MHz"])
    fig.line(plot.px(lg(start)), plot.py(limit), plot.px(lg(stop)), plot.py(limit), "sec dash")
    target = limit - margin
    for key, need, cls, dx in (("dm_before", need_dm, "s1", -units(5)), ("cm_before", need_cm, "s2", units(5))):
        plot.curve(clipped(odd(key), 20.0, 110.0), cls + " thick")
        x, y = plot.px(lg(f_dec)) + dx * 0.55, v(need["level"])
        fig.arrow(x, plot.py(y) + units(5), x, plot.py(target), "ink thin")
        plot.marker(lg(f_dec), y, cls + "f")
    plot.xaxis()
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T(f"differential mode: {level(need_dm['level'])} at {hertz(f_dec)}, needs {db(v(need_dm['required_attenuation']))}",
                                 f"差模：{hertz(f_dec)} 处 {level(need_dm['level'])}，需衰减 {db(v(need_dm['required_attenuation']))}")),
                ("line", "s2", T(f"common mode: {level(need_cm['level'])} at {hertz(f_dec)}, needs {db(v(need_cm['required_attenuation']))}",
                                 f"共模：{hertz(f_dec)} 处 {level(need_cm['level'])}，需衰减 {db(v(need_cm['required_attenuation']))}")),
                ("dash", "sec", T(f"assumed limit: {limit:.0f} {DBUV} from {hertz(start)} to {hertz(stop)}",
                                  f"假设的限值：{hertz(start)} 至 {hertz(stop)} 为 {limit:.0f} {DBUV}"))])
    fig.note(T(f"The arrows end {margin:.0f} dB below the limit: the attenuation each mode needs, the longer arrow for the differential mode. The even harmonics are lower and not drawn.",
               f"箭头止于限值以下 {margin:.0f} dB 处：这就是每种模式所需的衰减，较长的箭头属于差模。偶次谐波更低，未画出。"))
    return fig


# ----------------------------------------------------------------------------- the filter's attenuation (interactive)

@functools.lru_cache(maxsize=None)
def dm_row(inductance: float) -> dict:
    return next(row for row in result()["against_dm_inductance"] if v(row["dm_inductance"]) == inductance)


VERDICTS = {
    "limit and margin met": "限值和裕量都满足",
    "limit met, margin not": "满足限值，裕量不足",
    "above the assumed limit": "高于假设的限值",
}


def readouts(inductance: float) -> list[tuple[tuple[str, str], tuple[str, str]]]:
    row = dm_row(inductance)
    f_dec = hertz(v(result()["limit"]["differential_mode"]["deciding_harmonic"]["frequency"]))
    attenuation, margin = db(v(row["attenuation_at_deciding_harmonic"])), db(v(row["smallest_margin"]))
    return [((f"Attenuation at {f_dec}", f"{f_dec} 处的衰减"), (attenuation, attenuation)),
            (("Below the assumed limit", "低于假设限值"), (margin, margin)),
            (("Verdict", "结论"), (row["verdict"], VERDICTS[row["verdict"]]))]


def fig_filter(inductance: float | None = None) -> Figure:
    r = result()
    chosen = v(r["filter"]["differential_mode"]["inductance"])
    inductance = chosen if inductance is None else inductance
    row = dm_row(inductance)
    need = r["limit"]["differential_mode"]
    f_dec, needed = v(need["deciding_harmonic"]["frequency"]), v(need["required_attenuation"])
    capacitance = v(r["filter"]["differential_mode"]["capacitance"])
    fc = v(row["corner_frequency"])
    st, s = size("text"), size("small")
    height = s * 1.3 + 200.0 + s * 2.4 + st * 1.5 * 4 + 4.0
    fig = Figure(height, T("A larger inductance lowers the corner and raises the attenuation; parasitics cap it at high frequencies",
                           "电感越大，转折频率越低、衰减越大；寄生参数则在高频处把衰减封顶"),
                 T(f"Attenuation of the differential-mode filter, in dB, against frequency, with a capacitor of {1e6 * capacitance:.1f} {MU}F. Calculated "
                   "from the circuit model with assumed parasitics, not measured",
                   f"差模滤波器的衰减（dB）随频率的变化，电容为 {1e6 * capacitance:.1f} {MU}F。按带假设寄生参数的电路模型计算，不是测量值"),
                 T(f"Two curves of the attenuation of a filter of {micro_henry(inductance)} and {1e6 * capacitance:.1f} microfarads from 10 kHz to "
                   f"{hertz(lab.RANGE_STOP)}. With ideal parts it dips below zero at the corner of {hertz(fc)} and then rises by 40 dB per decade. "
                   f"With parasitics it follows the ideal curve up to several hundred kilohertz and stops rising beyond. At {hertz(f_dec)} it attenuates "
                   f"by {db(v(row['attenuation_at_deciding_harmonic']))}; a dashed line marks the {db(needed)} needed there.",
                   f"电感为 {micro_henry(inductance)}、电容为 {1e6 * capacitance:.1f} 微法的滤波器从 10 kHz 到 {hertz(lab.RANGE_STOP)} 的两条衰减曲线。采用理想元件时，"
                   f"它在转折频率 {hertz(fc)} 处跌到零以下，此后每十倍频程上升 40 dB。计入寄生参数后，它在几百千赫以下与理想曲线重合，此后不再上升。"
                   f"在 {hertz(f_dec)} 处它的衰减为 {db(v(row['attenuation_at_deciding_harmonic']))}；虚线标出该处所需的 {db(needed)}。"), fixed=True)
    low, high = -40.0, 130.0
    plot = Plot(fig, 44, s * 1.3, 380, 200, (4.0, lg(lab.RANGE_STOP) + 0.02), (low, high))
    plot.band(lg(f_dec) - 0.035, lg(f_dec) + 0.035, "accent")
    plot.grid([0.0, 40.0, 80.0, 120.0], ["0", "40", "80", unit("120", "dB")])
    log_ticks(plot, [4.0, 5.0, 6.0, 7.0], ["10 kHz", "100 kHz", "1 MHz", "10 MHz"])
    plot.reference(needed)
    grid = sorted({10.0 ** (4.0 + k * (lg(lab.RANGE_STOP) - 4.0) / 260.0) for k in range(261)}
                  | {fc * 10.0 ** (k / 400.0) for k in range(-24, 25)})
    parts = {**lab.parts_of(r), "dm_inductance": inductance}
    for real, cls in ((False, "s1 thick"), (True, "s2 thick")):
        plot.curve(clipped([(lg(f), a) for f, a in lab.attenuation_curve(parts, "dm", real, grid)], low, high), cls)
    plot.marker(lg(f_dec), v(row["attenuation_at_deciding_harmonic"]), "s2f")
    plot.xaxis()
    values = readouts(inductance)
    lines = [T(f"{micro_henry(inductance)}: corner at {hertz(fc)}", f"{micro_henry(inductance)}：转折频率 {hertz(fc)}"),
             T(f"attenuation at {hertz(f_dec)}: {values[0][1][0]}", f"{hertz(f_dec)} 处的衰减：{values[0][1][1]}"),
             T(f"below the assumed limit: {values[1][1][0]}", f"低于假设限值：{values[1][1][1]}"),
             T(*values[2][1])]
    y = s * 1.3 + 200.0 + s * 2.4
    for line in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, line, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", "s1", T("ideal parts", "理想元件")), ("line", "s2", T("with assumed parasitics", "计入假设的寄生参数")),
                ("dash", "sec", T(f"needed at {hertz(f_dec)}: {db(needed)}", f"{hertz(f_dec)} 处所需：{db(needed)}"))])
    return fig


def filter_step(inductance: float) -> dict:
    row = dm_row(inductance)
    values = readouts(inductance)
    name = micro_henry(inductance)
    f_dec = hertz(v(result()["limit"]["differential_mode"]["deciding_harmonic"]["frequency"]))
    corner = hertz(v(row["corner_frequency"]))
    return {
        "number": round(1e6 * inductance, 3),
        "value": both(lambda: name),
        "alt": both(lambda: T(f"Differential-mode filter with {name}: corner at {corner}, attenuation at {f_dec} with parasitics {values[0][1][0]}, "
                              f"below the assumed limit by {values[1][1][0]}: {values[2][1][0]}.",
                              f"差模滤波器取 {name}：转折频率 {corner}，计入寄生参数后 {f_dec} 处的衰减为 {values[0][1][1]}，"
                              f"低于假设限值 {values[1][1][1]}：{values[2][1][1]}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: T(*value))} for label, value in values],
    }


# ----------------------------------------------------------------------------- before and after

def fig_after() -> Figure:
    r = result()
    lim, after = r["limit"], r["after"]["with_parasitics"]
    limit, start, stop = v(lim["level"]), v(lim["from"]), v(lim["to"])
    f_dec = v(lim["differential_mode"]["deciding_harmonic"]["frequency"])
    last = r["spectrum"][-2] if r["spectrum"][-1]["order"] % 2 == 0 else r["spectrum"][-1]
    s = size("small")
    low, high = -60.0, 110.0
    fig = Figure(260, T("With the two filters both modes lie below the assumed limit, closest to it at the lowest harmonic",
                        "加上两个滤波器后，两种模式都低于假设的限值，在最低的那次谐波处离限值最近"),
                 T(f"Level on one supply line, in {DBUV}, against frequency, without the filters and with them (assumed parasitics included): odd "
                   "harmonics. Model, not a measurement",
                   f"一条电源线上的电平（{DBUV}）随频率的变化，不加滤波器和加滤波器（已计入假设的寄生参数）：奇次谐波。模型结果，不是测量值"),
                 T(f"Four curves and the dashed limit at {limit:.0f} {DBUV}. Without filters both modes lie above the limit at {hertz(f_dec)}. With them "
                   f"the differential mode is {db(v(after['dm']['smallest_margin']))} below the limit there and the common mode "
                   f"{db(v(after['cm']['smallest_margin']))}; towards higher frequencies both fall further, the common mode to "
                   f"{level(last['cm_real'])} at {hertz(v(last['frequency']))}.",
                   f"四条曲线和位于 {limit:.0f} {DBUV} 的虚线限值。不加滤波器时，两种模式在 {hertz(f_dec)} 处都高于限值。加滤波器后，该处差模比限值低 "
                   f"{db(v(after['dm']['smallest_margin']))}，共模低 {db(v(after['cm']['smallest_margin']))}；频率再高，两者继续下降，共模在 "
                   f"{hertz(v(last['frequency']))} 处为 {level(last['cm_real'])}。"))
    plot = Plot(fig, 44, s * 1.3, 380, 200, (5.0 - 0.06, lg(stop) + 0.02), (low, high))
    plot.band(lg(f_dec) - 0.035, lg(f_dec) + 0.035, "accent")
    plot.grid([-40.0, 0.0, 40.0, 80.0], [MINUS + "40", "0", "40", unit("80", DBUV)])
    log_ticks(plot, [5.0, 6.0, 7.0], ["100 kHz", "1 MHz", "10 MHz"])
    fig.line(plot.px(lg(start)), plot.py(limit), plot.px(lg(stop)), plot.py(limit), "sec dash")
    for key, cls in (("dm_before", "s1 dash"), ("cm_before", "s2 dash"), ("dm_real", "s1 thick"), ("cm_real", "s2 thick")):
        plot.curve(clipped(odd(key), low, high), cls)
    for key, cls in (("dm_real", "s1f"), ("cm_real", "s2f")):
        plot.marker(lg(f_dec), v(next(row for row in r["spectrum"] if v(row["frequency"]) == f_dec)[key]), cls)
    plot.xaxis()
    fig.cursor = s * 1.6
    fig.legend([("dash", "s1", T("differential mode, no filter", "差模，无滤波器")), ("dash", "s2", T("common mode, no filter", "共模，无滤波器")),
                ("line", "s1", T(f"differential mode, filtered: {db(v(after['dm']['smallest_margin']))} below the limit at {hertz(f_dec)}",
                                 f"差模，加滤波器：{hertz(f_dec)} 处低于限值 {db(v(after['dm']['smallest_margin']))}")),
                ("line", "s2", T(f"common mode, filtered: {db(v(after['cm']['smallest_margin']))} below the limit at {hertz(f_dec)}",
                                 f"共模，加滤波器：{hertz(f_dec)} 处低于限值 {db(v(after['cm']['smallest_margin']))}")),
                ("dash", "sec", T(f"assumed limit, {limit:.0f} {DBUV}", f"假设的限值 {limit:.0f} {DBUV}"))])
    fig.note(T("A model for sizing a first filter: layout, coupling between the parts and everything the model leaves out decide the measured spectrum.",
               "这是用来确定第一版滤波器的模型：布局、元件之间的耦合以及模型没有计入的一切，决定实测的频谱。"))
    return fig


FIGURES = {
    "e2-paths": fig_paths,
    "e2-dm-source": fig_dm_source,
    "e2-cm-source": fig_cm_source,
    "e2-limit": fig_limit,
    "e2-filter": fig_filter,
    "e2-after": fig_after,
}

INTERACTIVE = {
    "e2-filter": {
        "parameter": {"id": "dm-inductance", "kind": "range", "label": lambda: T("Inductance of the differential-mode filter", "差模滤波器的电感")},
        "steps": lab.DM_INDUCTANCES, "default": result()["filter"]["differential_mode"]["inductance"]["value"],
        "frame": fig_filter, "describe": filter_step,
    },
}
