"""Figures of the lesson "Design-oriented analysis of transfer functions" (standard library only).

Every curve, line and number is taken from labs/power-electronics/control_corners.py. The key picture is interactive:
the capacitance is its parameter. Original drawings; the straight lines are derived in the lesson from the circuit.
"""
from __future__ import annotations

import functools
import math
from dataclasses import replace

import control_core as core
import control_corners as lab
from figure_tools import MINUS, MU, OMEGA, Figure, Plot, T, both, log_ticks, narrow, num, size, sym, units, v

OUT = "assets/power-electronics/modelling-and-control"
PREFIX = "m2-"
DECADES = [2.0, 3.0, 4.0, 5.0]
DECADE_LABELS = ["100 Hz", "1 kHz", "10 kHz", "100 kHz"]
STEPS = lab.CAPACITANCE_STEPS
DEFAULT = core.CAPACITANCE


@functools.lru_cache(maxsize=None)
def result() -> dict:
    return lab.analyse(simulate=False)


def plant(capacitance: float = DEFAULT) -> core.Plant:
    return core.Plant(capacitance=capacitance)


def khz(frequency: float, digits: int) -> str:
    return f"{num(frequency / 1e3, digits)} kHz"


def uf(capacitance: float) -> str:
    return f"{capacitance * 1e6:.0f} {MU}F"


def lg(frequency: float) -> float:
    return math.log10(frequency)


def step_row(capacitance: float) -> dict:
    return next(row for row in result()["capacitance_steps"] if abs(v(row["capacitance"]) / capacitance - 1.0) < 1e-9)


def step_texts(capacitance: float) -> dict[str, str]:
    """What a step shows, as the frame and the read-outs print it."""
    row = step_row(capacitance)
    return {"capacitance": uf(capacitance), "resonance": khz(v(row["resonance"]), 2), "quality": num(v(row["quality"]), 2),
            "zero": khz(v(row["esr_zero"]), 1), "peak": f"{num(v(row['peak_above_flat_line']), 1)} dB"}


def clipped(points: list[tuple[float, float]], low: float, high: float) -> list[tuple[float, float]]:
    """A straight line between two points, cut to a range of its second coordinate."""
    (x0, y0), (x1, y1) = points
    out = []
    for x, y in points:
        if low <= y <= high:
            out.append((x, y))
        else:
            edge = low if y < low else high
            out.append((x0 + (x1 - x0) * (edge - y0) / (y1 - y0), edge))
    return out


def asymptote_points(p: core.Plant) -> list[tuple[float, float]]:
    """The corners of the straight lines of G_vd between the ends of the plot, as (log10 f, dB)."""
    low, high = lab.PLOT_RANGE
    inner = sorted(f for f in (p.resonance, p.esr_zero) if low < f < high)
    return [(lg(f), core.db(lab.asymptote(p, f))) for f in [low, *inner, high]]


def corner_marks(plot: Plot, p: core.Plant, floor: float) -> None:
    """The two corners: a dot on the straight lines and a dotted line down to the frequency axis, with its name."""
    for frequency, name, anchor, dx in ((p.resonance, sym("f", "0"), "start", units(5)), (p.esr_zero, sym("f", "z"), "end", -units(5))):
        level = core.db(lab.asymptote(p, frequency))
        plot.fig.line(plot.px(lg(frequency)), plot.py(level), plot.px(lg(frequency)), plot.py(floor), "sec dot")
        plot.marker(lg(frequency), level, "s2f")
        plot.label(lg(frequency), floor, name, anchor, dx, -units(5))


def fig_bode(capacitance: float = DEFAULT) -> Figure:
    p, text = plant(capacitance), step_texts(capacitance)
    gain = v(result()["factored_form"]["gain"]["decibel"])
    s = size("small")
    fig = Figure(190.0 + s * 5.0,
                 T("Three straight lines carry the whole curve: a flat gain, a corner at the resonance, a corner at the zero",
                   "三段直线概括整条曲线：平坦的增益、谐振处的转折、零点处的转折"),
                 T(f"Magnitude of the control-to-output transfer function in dB (0 dB = 1 V per unit of duty cycle); 24 V, 150 {MU}H, 4.8 {OMEGA}, 0.05 {OMEGA}",
                   f"控制到输出传递函数的幅值，单位 dB（0 dB = 每单位占空比 1 V）；24 V、150 {MU}H、4.8 {OMEGA}、0.05 {OMEGA}"),
                 T("A magnitude plot against frequency on a logarithmic axis from 100 hertz to 100 kilohertz. The exact curve is flat at "
                   "low frequency, rises to a peak at the resonance of inductor and capacitor, falls steeply and then, above the zero that "
                   "the capacitor's series resistance makes, falls half as steeply. Three straight lines follow it: a flat one, a "
                   "steep one and a less steep one. They meet at the two corner frequencies, which are marked.",
                   "幅值随频率变化的曲线，频率轴为对数刻度，从 100 赫兹到 100 千赫。精确曲线在低频平坦，在电感与电容的谐振处升到峰值，"
                   "随后陡降，在电容串联电阻形成的零点以上下降的斜率减半。三段直线跟随这条曲线：一段平坦、一段陡、一段较缓，"
                   "它们在标出的两个转折频率处相接。"), fixed=True)
    fig.text(6.0, s * 1.0, T(f"capacitance {text['capacitance']}: resonance {text['resonance']}",
                             f"电容 {text['capacitance']}：谐振 {text['resonance']}"), "s")
    fig.text(6.0, s * 2.35, T(f"Q {text['quality']}, zero at {text['zero']}", f"Q {text['quality']}，零点 {text['zero']}"), "s")
    plot = Plot(fig, 40, s * 3.2, 392, 190, (2.0, 5.0), (-45.0, 45.0))
    plot.grid([-40.0, -20.0, 0.0, 20.0, 40.0], [f"{MINUS}40", f"{MINUS}20", "0", "20", "40"])
    log_ticks(plot, DECADES, DECADE_LABELS)
    plot.curve(asymptote_points(p), "s2 thick")
    plot.curve([(lg(row["frequency"]), row["magnitude_db"]) for row in lab.bode_rows(p)], "s1 thick")
    corner_marks(plot, p, -45.0)
    plot.label(2.0, gain, f"{num(gain, 1)} dB", dx=units(4), dy=s * 1.15)
    fig.cursor = s * 1.5
    fig.legend([("line", "s1", T("exact curve", "精确曲线")),
                ("line", "s2", T(f"straight lines: flat, {MINUS}40 and {MINUS}20 dB per decade", f"直线：平坦、每十倍频程 {MINUS}40 dB 和 {MINUS}20 dB"))])
    return fig


def bode_step(capacitance: float) -> dict:
    text = step_texts(capacitance)
    return {
        "number": capacitance * 1e6,
        "value": both(lambda: text["capacitance"]),
        "alt": both(lambda: T(f"With {capacitance * 1e6:.0f} microfarads the resonance lies at {text['resonance']} and the curve stands {text['peak']} "
                              f"above the flat line there (Q {text['quality']}); the zero lies at {text['zero']}. The flat line and the last line do not move.",
                              f"电容为 {capacitance * 1e6:.0f} 微法时，谐振位于 {text['resonance']}，曲线在该处比平坦直线高 {text['peak']}（Q {text['quality']}）；"
                              f"零点位于 {text['zero']}。平坦直线和最后一段直线不动。")),
        "readouts": [
            {"label": both(lambda: T("Resonance", "谐振频率")), "value": both(lambda: text["resonance"])},
            {"label": both(lambda: "Q"), "value": both(lambda: text["quality"])},
            {"label": both(lambda: T("Zero", "零点")), "value": both(lambda: text["zero"])},
        ],
    }


def fig_factors() -> Figure:
    p = plant()
    form = result()["factored_form"]
    gain, f0, fz = v(form["gain"]["decibel"]), form["resonance"]["value"], form["esr_zero"]["value"]
    w0, wz = 2.0 * math.pi * f0, 2.0 * math.pi * fz
    frequencies = core.log_frequencies(*lab.PLOT_RANGE, 60)
    zero = [(lg(f), core.db(abs(1.0 + lab.s_of(f) / wz))) for f in frequencies]
    pair = [(lg(f), -core.db(abs(1.0 + lab.s_of(f) / (p.quality * w0) + (lab.s_of(f) / w0) ** 2))) for f in frequencies]
    total = [(x, gain + a + b) for (x, a), (_, b) in zip(zero, pair)]
    fig = Figure(214.0 + size("small") * 2.0,
                 T("The transfer function is a product of three factors, and in decibels the three simply add",
                   "传递函数是三个因子的乘积，用分贝表示就是三者相加"),
                 T(f"Magnitude of each factor and of their product in dB: gain {num(gain, 1)} dB, pole pair at {khz(f0, 2)}, zero at {khz(fz, 1)}",
                   f"各因子及其乘积的幅值（dB）：增益 {num(gain, 1)} dB，极点对位于 {khz(f0, 2)}，零点位于 {khz(fz, 1)}"),
                 T("Four curves against frequency on a logarithmic axis. The gain is a horizontal line. The zero is at zero decibels and "
                   "bends upwards at its corner frequency. The pole pair is at zero decibels, peaks at the resonance and then falls "
                   "steeply. The fourth curve is their sum, the transfer function itself.",
                   "四条随频率变化的曲线，频率轴为对数刻度。增益是一条水平线。零点因子起初为 0 dB，在其转折频率处向上弯。"
                   "极点对因子起初为 0 dB，在谐振处出现峰值，随后陡降。第四条曲线是三者之和，即传递函数本身。"))
    plot = Plot(fig, 40, 8, 392, 206, (2.0, 5.0), (-85.0, 45.0))
    plot.grid([-80.0, -60.0, -40.0, -20.0, 0.0, 20.0, 40.0], [f"{MINUS}80", f"{MINUS}60", f"{MINUS}40", f"{MINUS}20", "0", "20", "40"])
    log_ticks(plot, DECADES, DECADE_LABELS)
    plot.curve([(2.0, gain), (5.0, gain)], "s2 thick")
    plot.curve(zero, "s3 thick")
    plot.curve(pair, "s4 thick")
    plot.curve(total, "s1 thick")
    fig.cursor = size("small") * 1.5
    fig.legend([("line", "s2", T("gain", "增益")), ("line", "s3", T("zero", "零点")), ("line", "s4", T("pole pair", "极点对")),
                ("line", "s1", T("product: the transfer function", "乘积：传递函数"))])
    return fig


def fig_who() -> Figure:
    form = result()["factored_form"]
    f0, fz, quality = form["resonance"]["value"], form["esr_zero"]["value"], form["quality"]["value"]
    names = {"L": T("inductance doubled", "电感加倍"), "C": T("capacitance doubled", "电容加倍"), "R": T("load resistance doubled", "负载电阻加倍"),
             "r": T("series resistance doubled", "串联电阻加倍")}
    rows = [(T("the design", "原设计"), f0, quality, fz)]
    rows += [(names[row["doubled"]], v(row["resonance"]), v(row["quality"]), v(row["esr_zero"])) for row in result()["sensitivity"] if row["doubled"] in names]
    s = size("small")
    pitch = s * 3.3 + 14.0
    height = len(rows) * pitch
    fig = Figure(height + s * 2.0,
                 T("Each corner belongs to few components: doubling one moves only what it owns",
                   "每个转折只由少数元件决定：把某个元件加倍，只移动它所决定的量"),
                 T("Resonance (blue) and zero (orange) on a frequency axis, with Q, for the design and with one component doubled at a time",
                   "频率轴上的谐振频率（蓝）和零点（橙）以及 Q：原设计，以及每次把一个元件加倍"),
                 T("Five rows on a logarithmic frequency axis. In each row a blue dot marks the resonance and an orange dot the zero, and the "
                   "quality factor is written at the right. Doubling the inductance lowers the resonance and Q. Doubling the capacitance "
                   "lowers the resonance and the zero and raises Q. Doubling the load resistance raises Q only. Doubling the "
                   "capacitor's series resistance lowers the zero and Q.",
                   "对数频率轴上的五行。每行用蓝点标出谐振频率，橙点标出零点，右侧写出品质因数。电感加倍使谐振频率和 Q 降低。"
                   "电容加倍使谐振频率和零点降低、Q 升高。负载电阻加倍只使 Q 升高。电容串联电阻加倍使零点和 Q 降低。"))
    plot = Plot(fig, 8, 0, 424, height, (2.0, 5.0), (0.0, 1.0))
    for value in DECADES:
        fig.line(plot.px(value), 0.0, plot.px(value), height, "grid thin")
    for k, (name, resonance, q_value, zero) in enumerate(rows):
        top = k * pitch
        y = top + s * 1.9
        fig.text(plot.x, top + s * 1.0, name, "s")
        fig.text(plot.x + plot.w, top + s * 1.0, f"Q {num(q_value, 2)}", "s num", "end")
        fig.line(plot.x, y, plot.x + plot.w, y, "zero thin")
        for value, default, cls, digits in ((resonance, f0, "s1", 2), (zero, fz, "s2", 1)):
            x = plot.px(lg(value))
            if abs(value / default - 1.0) > 0.02:  # it moved: a ring where it was, an arrow to where it is
                fig.circle(plot.px(lg(default)), y, units(4.0), "sec thin")
                if plot.px(lg(default)) - x > units(30):  # room for an arrow between the ring and the dot
                    fig.arrow(plot.px(lg(default)) - units(5), y, x + units(6), y, "sec", "secf")
            fig.dot(x, y, cls + "f")
            fig.text(x, y + s * 1.45, khz(value, digits), "s secf num", "middle")
    base = height + s * 1.25
    for value, label in zip(DECADES, DECADE_LABELS):
        anchor = "start" if value == DECADES[0] else "end" if value == DECADES[-1] else "middle"
        fig.text(plot.px(value), base, label, "s secf num", anchor)
    return fig


def fig_damping() -> Figure:
    damping = result()["damping"]
    alone, load, quality = v(damping["quality_from_series_resistance_alone"]), v(result()["inputs"]["load"]), v(damping["quality"])
    r0 = v(result()["factored_form"]["characteristic_resistance"])
    p = plant()
    loads = [100.0 ** (k / 80.0) for k in range(81)]
    fig = Figure(206.0 + size("small") * 2.0,
                 T("Two things damp the resonance, and the stronger one sets Q: the load at heavy load, the series resistance at light load",
                   "谐振有两个阻尼来源，较强的一个决定 Q：重载时是负载，轻载时是串联电阻"),
                 T(f"Q of the pole pair against load resistance, both on logarithmic axes; 150 {MU}H, 100 {MU}F, series resistance 0.05 {OMEGA}",
                   f"极点对的 Q 随负载电阻的变化，两轴均为对数刻度；150 {MU}H、100 {MU}F，串联电阻 0.05 {OMEGA}"),
                 T("Quality factor against load resistance from 1 to 100 ohms. A straight rising line is the Q the load alone would "
                   "give; a horizontal line is the Q the capacitor's series resistance alone would give. The real Q runs below both: it "
                   "follows the rising line at low resistance and bends towards the horizontal one at high resistance. A dot marks the design.",
                   "品质因数随负载电阻（1 到 100 欧）的变化。上升的直线是只有负载时的 Q，水平线是只有电容串联电阻时的 Q。"
                   "实际的 Q 在两者之下：电阻小时贴着上升直线，电阻大时弯向水平线。圆点标出本设计。"))
    plot = Plot(fig, 40, 8, 388, 198, (0.0, 2.0), (lg(0.3), lg(40.0)))
    ticks = [1.0, 3.0, 10.0, 30.0]
    for value in ticks:
        fig.line(plot.x, plot.py(lg(value)), plot.x + plot.w, plot.py(lg(value)), "grid thin")
        fig.text(plot.x - units(6), plot.py(lg(value)) + size("small") * 0.35, f"{value:.0f}", "s secf num", "end")
    xs = [1.0, 2.0, 5.0, 10.0, 20.0, 50.0, 100.0]
    for value in xs:
        fig.line(plot.px(lg(value)), plot.y, plot.px(lg(value)), plot.y + plot.h, "grid thin")
    # The narrow edition has no room for a label at 50 beside the one at 100.
    plot.xticks([lg(x) for x in xs], ["1", "2", "5", "10", "20", "" if narrow() else "50", f"100 {OMEGA}"])
    plot.xaxis()
    plot.curve(clipped([(0.0, lg(1.0 / r0)), (2.0, lg(100.0 / r0))], lg(0.3), lg(40.0)), "s2 thick")
    plot.curve([(0.0, lg(alone)), (2.0, lg(alone))], "s3 thick")
    plot.curve([(lg(r), lg(replace(p, load=r).quality)) for r in loads], "s1 thick")
    fig.line(plot.x, plot.py(lg(0.5)), plot.x + plot.w, plot.py(lg(0.5)), "sec dash")
    plot.label(2.0, lg(0.5), T("Q 0.5: below it, two separate corners", "Q 0.5：低于此值，分成两个转折"), "end", -units(4), -units(5), "s secf")
    plot.marker(lg(load), lg(quality), "s1f")
    plot.label(lg(load), lg(quality), f"Q {num(quality, 2)}", "start", units(8), size("small") * 1.0)
    fig.cursor = size("small") * 1.5
    fig.legend([("line", "s1", T("Q of the circuit", "电路的 Q")), ("line", "s2", T("load alone", "只有负载")),
                ("line", "s3", T(f"series resistance alone: {num(alone, 1)}", f"只有串联电阻：{num(alone, 1)}"))])
    return fig


def fig_error() -> Figure:
    p = plant()
    error = result()["asymptote_error"]
    form = result()["factored_form"]
    f0, fz = form["resonance"]["value"], form["esr_zero"]["value"]
    at_f0, at_fz = v(error["at_the_resonance"]), v(error["at_the_zero"])
    points = [(lg(f), lab.error_db(p, f)) for f in core.log_frequencies(*lab.PLOT_RANGE, 80)]
    fig = Figure(190.0 + size("small") * 2.0,
                 T("The straight lines are wrong only near a corner, and by a known amount",
                   "直线只在转折附近有误差，而且误差的大小是已知的"),
                 T("Exact magnitude minus the straight lines, in dB, against frequency",
                   "精确幅值减去直线，单位 dB，随频率的变化"),
                 T(f"One curve against frequency on a logarithmic axis: the exact curve minus the straight lines. It is near zero at low "
                   f"frequency, rises to a sharp peak of {at_f0:.1f} decibels at the resonance, falls back, has a low hump of {at_fz:.1f} decibels "
                   "at the zero and returns towards zero.",
                   f"一条随频率变化的曲线（对数频率轴）：精确曲线减去直线。低频时接近零，在谐振处升到 {at_f0:.1f} dB 的尖峰，回落后在零点处"
                   f"有一个 {at_fz:.1f} dB 的小鼓包，然后回到零附近。"))
    plot = Plot(fig, 40, 8, 392, 182, (2.0, 5.0), (-1.0, 12.0))
    plot.grid([0.0, 3.0, 6.0, 9.0, 12.0], ["0", "3", "6", "9", "12"])
    log_ticks(plot, DECADES, DECADE_LABELS)
    plot.area(points, "t1")
    plot.curve(points, "s1 thick")
    plot.marker(lg(f0), at_f0, "s1f")
    plot.label(lg(f0), at_f0, T(f"{num(at_f0, 1)} dB at the resonance", f"谐振处 {num(at_f0, 1)} dB"), "start", units(8), size("small") * 0.35)
    plot.marker(lg(fz), at_fz, "s1f")
    plot.label(lg(fz), at_fz, T(f"{num(at_fz, 1)} dB at the zero", f"零点处 {num(at_fz, 1)} dB"), "end", units(4), -size("small") * 0.8)
    return fig


def fig_impedance() -> Figure:
    p = plant()
    z = result()["output_impedance"]
    peak_f, peak_z = v(z["peak"]["frequency"]), v(z["peak"]["magnitude"])
    low, high = lab.PLOT_RANGE
    yr = (lg(0.03), lg(12.0))
    w = lambda f: 2.0 * math.pi * f
    fig = Figure(210.0 + size("small") * 2.0,
                 T("The output impedance follows whichever branch is smallest, and peaks where inductor and capacitor are equal",
                   "输出阻抗跟随阻抗最小的那条支路，并在电感与电容阻抗相等处出现峰值"),
                 T(f"Magnitude of the open-loop output impedance and of its three parallel branches, in {OMEGA}, against frequency, both on logarithmic axes",
                   f"开环输出阻抗及其三条并联支路阻抗的幅值（{OMEGA}）随频率的变化，两轴均为对数刻度"),
                 T(f"Four curves against frequency, both axes logarithmic. The inductor's impedance rises as a straight line. The impedance of "
                   f"the capacitor with its series resistance falls and then levels off at that resistance. The load is a horizontal line. The "
                   f"output impedance follows the inductor at low frequency, peaks at {peak_z:.2f} ohms where inductor and capacitor cross, "
                   "just below the load line, and then follows the capacitor branch.",
                   f"四条随频率变化的曲线，两轴均为对数刻度。电感的阻抗是一条上升的直线。电容连同其串联电阻的阻抗先下降，然后停在该电阻值上。"
                   f"负载是一条水平线。输出阻抗在低频跟随电感，在电感线与电容线相交处达到 {peak_z:.2f} 欧的峰值，略低于负载线，随后跟随电容支路。"))
    plot = Plot(fig, 40, 8, 392, 202, (2.0, 5.0), yr)
    for value, label in ((0.1, "0.1"), (1.0, "1"), (10.0, "10")):
        fig.line(plot.x, plot.py(lg(value)), plot.x + plot.w, plot.py(lg(value)), "grid thin")
        fig.text(plot.x - units(6), plot.py(lg(value)) + size("small") * 0.35, label, "s secf num", "end")
    log_ticks(plot, DECADES, DECADE_LABELS)
    plot.xaxis()
    # The output impedance first, the branches on top of it, so that the branch it follows stays visible.
    plot.curve([(lg(f), lg(abs(p.output_impedance(lab.s_of(f))))) for f in core.log_frequencies(low, high, 80)], "s1 thick")
    plot.curve(clipped([(lg(low), lg(w(low) * p.inductance)), (lg(high), lg(w(high) * p.inductance))], *yr), "s2")
    branch = [(lg(f), lg(abs(p.esr + 1.0 / (lab.s_of(f) * p.capacitance)))) for f in core.log_frequencies(low, high, 80)]
    plot.curve([point for point in branch if point[1] <= yr[1]], "s3")
    fig.line(plot.x, plot.py(lg(p.load)), plot.x + plot.w, plot.py(lg(p.load)), "sec dash")
    plot.marker(lg(peak_f), lg(peak_z), "s1f")
    plot.label(lg(peak_f), lg(p.load), f"{num(peak_z, 2)} {OMEGA}", "middle", 0.0, -units(6))
    fig.cursor = size("small") * 1.5
    fig.legend([("line", "s1", T("output impedance", "输出阻抗")), ("line", "s2", T("inductor", "电感")), ("line", "s3", T(f"capacitor with its {num(p.esr, 2)} {OMEGA} in series", f"电容及其串联的 {num(p.esr, 2)} {OMEGA}")),
                ("dash", "sec", T(f"load {num(p.load, 1)} {OMEGA}", f"负载 {num(p.load, 1)} {OMEGA}"))])
    return fig


FIGURES = {
    "m2-bode": fig_bode,
    "m2-factors": fig_factors,
    "m2-who": fig_who,
    "m2-damping": fig_damping,
    "m2-error": fig_error,
    "m2-impedance": fig_impedance,
}

INTERACTIVE = {
    "m2-bode": {
        "parameter": {"id": "capacitance", "kind": "range", "label": lambda: T("Output capacitance", "输出电容")},
        "steps": STEPS, "default": DEFAULT, "frame": fig_bode, "describe": bode_step,
    },
}
