"""Figures of the lesson multilevel-inverters, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import multilevel_inverter as multilevel_lab  # noqa: E402
import inverter_core as core  # noqa: E402
from figure_tools import Schematic, sym, narrow, Figure, Plot, size, T, both, v, unit, MINUS, MU
from _acdc import stems

OUT = "assets/power-electronics/rectifiers-and-inverters"
PREFIX = "n2-"


@functools.lru_cache(maxsize=None)
def multilevel() -> dict:
    return multilevel_lab.analyse()


def fig_multilevel_leg() -> Figure:
    d = multilevel()
    fig = Figure(330,
        T("A three-level leg can connect its output to the top, the middle or the bottom of the DC link",
          "三电平桥臂可以把输出接到直流母线的顶端、中点或底端"),
        T(f"Neutral-point-clamped leg on {2 * v(d['operating_point']['half_link_voltage']):.0f} V: four switches that each block "
          f"{v(d['three_level']['blocking_voltage']):.0f} V, and two clamping diodes",
          f"{2 * v(d['operating_point']['half_link_voltage']):.0f} V 上的中点钳位桥臂：四只开关各阻断 {v(d['three_level']['blocking_voltage']):.0f} V，另有两只钳位二极管"),
        T("A circuit. The DC link consists of two equal capacitors in series, with a midpoint between them. One leg holds four "
          "switches in series from the top of the link to the bottom, and its output is the point between the second and the third. "
          "Two diodes connect the midpoint of the link to the point between the first and second switch and to the point between "
          "the third and fourth.",
          "一个电路。直流母线由两只相同的电容串联而成，中间有一个中点。一个桥臂由四只开关从母线顶端串联到底端，输出取自第二只和第三只之间。"
          "两只二极管把母线中点分别接到第一、第二只开关之间和第三、第四只开关之间。"))
    sch = Schematic(fig, y=22.0)
    upper = sch.part("capacitor", (2, 5.5), label=f"{v(d['operating_point']['half_link_voltage']):.0f} V", side="left")
    lower = sch.part("capacitor", (2, 15.5), label=f"{v(d['operating_point']['half_link_voltage']):.0f} V", side="left")
    switches = [sch.part("mosfet", (13, y), label=sym("S", str(k + 1))) for k, y in enumerate((3, 8, 13, 18))]
    for a, b in zip(switches, switches[1:]):
        sch.wire(a.pin("s"), b.pin("d"))
    sch.wire(upper.pin("a"), (2, 1), switches[0].pin("d"))
    sch.wire(lower.pin("b"), (2, 20), switches[3].pin("s"))
    sch.wire(upper.pin("b"), lower.pin("a"))
    top = sch.part("diode", (7, 8), label=sym("D", "1"), side="left")
    low = sch.part("diode", (7, 13), label=sym("D", "2"), side="left")
    sch.wire(top.pin("a"), low.pin("k"))
    sch.wire((2, 10.5), (7, 10.5))
    sch.wire(top.pin("k"), (7, 5.5), (13, 5.5))
    sch.wire(low.pin("a"), (7, 15.5), (13, 15.5))
    sch.wire((13, 10.5), sch.terminal((17, 10.5), T("output", "输出")))
    sch.node((2, 10.5))
    sch.draw()
    fig.cursor = size("small") * 0.5
    fig.legend([("dot", "s2f", T("midpoint of the link (neutral point)", "母线中点（中性点）"))])
    return fig


@functools.lru_cache(maxsize=None)
def coarse(levels: int) -> tuple:
    """Switching instants with few carrier periods, for a picture in which single pulses can be seen."""
    op = core.OperatingPoint()
    return multilevel_lab.edges(levels, op.modulation_index, 21), multilevel_lab.edges(levels, op.modulation_index, 21, core.PHASE_LAGS[1])


def line_steps(levels: int) -> list[tuple[float, float]]:
    a, b = coarse(levels)
    events = sorted([(t, 0, level) for t, level in a] + [(t, 1, level) for t, level in b])
    state, rows = [a[0][1], b[0][1]], []
    for t, leg, level in events:
        state[leg] = level
        rows.append((360.0 * t, 400.0 * (state[0] - state[1])))
    return rows + [(360.0, rows[-1][1])]


def fig_multilevel_waveform() -> Figure:
    d = multilevel()
    fig = Figure(262, T("With a third level the line voltage has five steps instead of three, each half as high",
                        "多了一个电平，线电压从三级台阶变成五级，每级只有一半高"),
                 T("Line voltage of the two-level and of the three-level bridge over one period; drawn with 21 carrier periods so that single pulses can be seen",
                   "一个周期内两电平和三电平逆变桥的线电压；为看清单个脉冲，按每周期 21 个载波周期绘制"),
                 T(f"Two panels over one period. Above, the line voltage of the two-level bridge: pulses between zero and plus or minus "
                   f"{2 * v(d['operating_point']['half_link_voltage']):.0f} V. Below, that of the three-level bridge: pulses between neighbouring "
                   f"levels {v(d['three_level']['voltage_step']):.0f} V apart, five levels in all, so that the staircase follows the sine more closely.",
                   f"一个周期内的两幅图。上图是两电平逆变桥的线电压：在零与正负 {2 * v(d['operating_point']['half_link_voltage']):.0f} V 之间的脉冲。"
                   f"下图是三电平逆变桥的线电压：在相邻电平之间的脉冲，电平间隔 {v(d['three_level']['voltage_step']):.0f} V，共五个电平，阶梯更贴近正弦。"))
    for index, (levels, cls) in enumerate(((2, "s1"), (3, "s3"))):
        plot = Plot(fig, 40, 10 + index * 108, 380, 92, (0.0, 360.0), (-920.0, 920.0))
        plot.grid([-800.0, -400.0, 0.0, 400.0, 800.0], [f"{MINUS}800", "", "0", "", unit("800", "V")], zero=False)
        plot.steps(line_steps(levels), cls)
        if index:
            plot.xticks([0, 90, 180, 270, 360], ["0", "90", "180", "270", "360\u00b0"])
    fig.cursor = size("small") * 0.6
    fig.legend([("line", "s1", T("two-level", "两电平")), ("line", "s3", T("three-level", "三电平"))])
    return fig


def fig_multilevel_spectra() -> Figure:
    d = multilevel()
    f = v(d["inputs"]["f_out"]) if "f_out" in d["inputs"] else 50.0
    fig = Figure(236, T("Same link, same switching frequency: the harmonics of the three-level leg are far smaller",
                        "同样的母线、同样的开关频率：三电平桥臂的谐波小得多"),
                 T("Harmonics of the phase voltage above one per cent of half the link voltage, peak values, against frequency",
                   "相电压中超过半母线电压百分之一的谐波，峰值，随频率的分布"),
                 T(f"Two line spectra up to 32 kHz with groups of lines near 10, 20 and 30 kHz. Above, the two-level bridge, whose largest line is "
                   f"{v(d['two_level']['largest_harmonic_peak']):.0f} V. Below, the three-level bridge on the same scale: its largest line is "
                   f"{v(d['three_level']['largest_harmonic_peak']):.0f} V.",
                   f"到 32 kHz 为止的两幅线谱，谱线成组地位于 10、20 和 30 kHz 附近。上图是两电平逆变桥，最大的谱线为 {v(d['two_level']['largest_harmonic_peak']):.0f} V。"
                   f"下图是同一刻度下的三电平逆变桥：最大的谱线为 {v(d['three_level']['largest_harmonic_peak']):.0f} V。"))
    for index, (key, cls) in enumerate((("two_level", "s1 thick"), ("three_level", "s3 thick"))):
        plot = Plot(fig, 40, 10 + index * 98, 380, 82, (0.0, 32.0), (0.0, 135.0))
        plot.grid([40.0, 80.0, 120.0], ["40", "80", unit("120", "V")])
        plot.xaxis()
        stems(plot, [(r["order"] * f / 1e3, v(r["peak"])) for r in d["spectra"][key]], cls)
        if index:
            plot.xticks([0, 10, 20, 30], ["0", "10", "20", "30 kHz"])
    fig.cursor = size("small") * 0.6
    fig.legend([("line", "s1", T(f"two-level: largest {v(d['two_level']['largest_harmonic_peak']):.0f} V", f"两电平：最大 {v(d['two_level']['largest_harmonic_peak']):.0f} V")),
                ("line", "s3", T(f"three-level: largest {v(d['three_level']['largest_harmonic_peak']):.0f} V", f"三电平：最大 {v(d['three_level']['largest_harmonic_peak']):.0f} V"))])
    return fig


def multilevel_row(m: float) -> dict:
    return next(r for r in multilevel()["against_modulation"] if abs(v(r["modulation_index"]) - m) < 1e-9)


MULTI_STEPS = tuple(v(r["modulation_index"]) for r in multilevel()["against_modulation"])
MULTI_DEFAULT = v(multilevel()["operating_point"]["modulation_index"])


def fig_multilevel_modulation(m: float = MULTI_DEFAULT) -> Figure:
    d, row = multilevel(), multilevel_row(m)
    rows = d["against_modulation"]
    s = size("small")
    wthd = lambda r, key: 100 * v(r[key]["weighted_distortion"])
    fig = Figure(s * 3.4 + 150.0 + s * 3.4,
                 T("The gain depends on the modulation index: at a low output voltage the third level is hardly used",
                   "好处的大小取决于调制比：输出电压低时，第三个电平几乎用不上"),
                 T("Weighted distortion of the line voltage against the modulation index, in per cent; it measures the ripple current in an inductor",
                   "线电压的加权畸变率随调制比的变化，单位 %；它衡量电感中的纹波电流"),
                 T("Two curves against the modulation index. The two-level bridge falls slowly from left to right. The three-level bridge "
                   "starts above it at a small modulation index, crosses below it and is less than half as high at a large modulation "
                   "index. A marker on each curve shows the modulation index that is selected.",
                   "随调制比变化的两条曲线。两电平逆变桥从左到右缓慢下降。三电平逆变桥在调制比很小时高于它，随后降到它下面，调制比大时不到它的一半。"
                   "两条曲线上各有一个标记点表示所选的调制比。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 150, (0.1, 1.05), (0.0, 0.46))
    plot.grid([0.1, 0.2, 0.3, 0.4], ["0.1", "0.2", "0.3", unit("0.4", "%")])
    plot.xaxis()
    for key, cls in (("two_level", "s1"), ("three_level", "s3")):
        plot.curve([(v(r["modulation_index"]), wthd(r, key)) for r in rows], cls + " thick")
        plot.marker(m, wthd(row, key), cls + "f")
    plot.xticks([0.2, 0.4, 0.6, 0.8, 1.0], ["0.2", "0.4", "0.6", "0.8", "1"])
    fig.text(6.0, s * 1.0, T(f"{m:.2f}: two-level {wthd(row, 'two_level'):.3f} %, three-level {wthd(row, 'three_level'):.3f} %",
                             f"调制比 {m:.2f}：两电平 {wthd(row, 'two_level'):.3f} %，三电平 {wthd(row, 'three_level'):.3f} %"), "s")
    fig.text(6.0, s * 2.4, T(f"levels of the three-level line voltage: {row['three_level']['line_voltage_levels']}",
                             f"三电平线电压的电平数：{row['three_level']['line_voltage_levels']}"), "s secf")
    fig.cursor = s * 0.8
    fig.legend([("line", "s1", T("two-level", "两电平")), ("line", "s3", T("three-level", "三电平"))])
    return fig


def multilevel_modulation_step(m: float) -> dict:
    row = multilevel_row(m)
    a, b, n = 100 * v(row["two_level"]["weighted_distortion"]), 100 * v(row["three_level"]["weighted_distortion"]), row["three_level"]["line_voltage_levels"]
    return {
        "number": round(m, 4),
        "value": both(lambda: f"{m:.2f}"),
        "alt": both(lambda: T(f"Modulation index {m:.2f}: the weighted distortion of the line voltage is {a:.3f} per cent with two levels and "
                              f"{b:.3f} per cent with three, whose line voltage uses {n} levels.",
                              f"调制比 {m:.2f}：线电压的加权畸变率，两电平为 {a:.3f} %，三电平为 {b:.3f} %；三电平的线电压用到 {n} 个电平。")),
        "readouts": [
            {"label": both(lambda: T("Distortion, two-level", "畸变率，两电平")), "value": both(lambda: f"{a:.3f} %")},
            {"label": both(lambda: T("Distortion, three-level", "畸变率，三电平")), "value": both(lambda: f"{b:.3f} %")},
            {"label": both(lambda: T("Line-voltage levels", "线电压电平数")), "value": both(lambda: f"{n}")},
        ],
    }


def fig_multilevel_midpoint() -> Figure:
    d = multilevel()
    mid = d["midpoint"]
    rows = mid["curve"]
    fig = Figure(196, T("The midpoint carries a current at three times the output frequency, and the two half voltages swing with it",
                        "中点流过三倍输出频率的电流，两个半母线电压随之摆动"),
                 T(f"Current into the midpoint of the link, averaged over each carrier period, over one output period; {1e6 * v(d['inputs']['link_capacitance']):.0f} {MU}F in each half",
                   f"一个输出周期内流入母线中点的电流（按每个载波周期取平均）；每半边电容 {1e6 * v(d['inputs']['link_capacitance']):.0f} {MU}F"),
                 T(f"A curve that swings three times around zero within one output period, with peaks of {v(mid['current_peak']):.1f} A. Its average is zero.",
                   f"一条在一个输出周期内围绕零摆动三次的曲线，峰值 {v(mid['current_peak']):.1f} A。它的平均值为零。"))
    plot = Plot(fig, 40, 12, 380, 130, (0.0, 360.0), (-14.0, 14.0))
    plot.grid([-10.0, 0.0, 10.0], [f"{MINUS}10", "0", unit("10", "A")], zero=False)
    plot.curve([(v(r["angle"]), v(r["current"])) for r in rows], "s2 thick")
    plot.xticks([0, 90, 180, 270, 360], ["0", "90", "180", "270", "360\u00b0"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T(f"midpoint current, {v(mid['current_rms']):.1f} A RMS at {v(mid['frequency']):.0f} Hz", f"中点电流，有效值 {v(mid['current_rms']):.1f} A，{v(mid['frequency']):.0f} Hz"))])
    fig.note(T(f"ripple of each half voltage: {v(mid['half_voltage_ripple']):.1f} V of {v(d['operating_point']['half_link_voltage']):.0f} V",
               f"每个半母线电压的纹波：{v(d['operating_point']['half_link_voltage']):.0f} V 中的 {v(mid['half_voltage_ripple']):.1f} V"))
    return fig


FIGURES = {
    "n2-leg": fig_multilevel_leg,
    "n2-waveform": fig_multilevel_waveform,
    "n2-spectra": fig_multilevel_spectra,
    "n2-modulation": fig_multilevel_modulation,
    "n2-midpoint": fig_multilevel_midpoint,
}

INTERACTIVE = {
    "n2-modulation": {"parameter": {"id": "modulation", "kind": "range", "label": lambda: T("Modulation index", "调制比")},
                      "steps": MULTI_STEPS, "default": MULTI_DEFAULT, "frame": fig_multilevel_modulation, "describe": multilevel_modulation_step},
}
