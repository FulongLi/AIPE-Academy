"""Draw the figures of the modules "Loss analysis" and "Thermal design".

Every figure is drawn here, from the same lab code the lessons use, as an original vector image
(SVG) in an English and a Chinese edition:

    assets/power-electronics/losses-and-thermal/<name>.svg             wide, for a desktop page
    assets/power-electronics/losses-and-thermal/<name>.narrow.svg      narrow, for a phone
    assets/power-electronics/losses-and-thermal/<name>.zh-CN.svg and <name>.zh-CN.narrow.svg

    python scripts/build_loss_figures.py          # redraw
    python scripts/build_loss_figures.py --check  # fail if a committed figure is stale

Standard library only. Curves are computed by labs/power-electronics/loss_*.py and thermal_*.py
for the representative device of the module (assumed figures, no product) in the 10 kW example
inverter (800 V, 22.68 A peak, 10.05 kHz) on an assumed cooling path. The optional AIPE tools are
not used here, so the figures do not depend on what is installed. Nothing is traced or redrawn
from a book, paper, datasheet or site.
"""
from __future__ import annotations

import argparse
import functools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import loss_budget as budget_lab  # noqa: E402
import loss_core as lc  # noqa: E402
import loss_position as position_lab  # noqa: E402
import thermal_chain as chain_lab  # noqa: E402
import thermal_electro as electro_lab  # noqa: E402
import thermal_transient as transient_lab  # noqa: E402
import figure_style as lib  # noqa: E402
import interactive_figures as interactive  # noqa: E402
from figure_style import Figure, Plot, size, sym, units  # noqa: E402
from block_kit import BlockDiagram  # noqa: E402
from schematic_kit import Schematic  # noqa: E402

OUT = "assets/power-electronics/losses-and-thermal"
LANG = "en"
MINUS = "\u2212"
DEG = "\u00b0"
T_HOT = lc.T_J_DESIGN
I_PEAK = lc.I_RATED


def T(en: str, zh: str) -> str:
    return zh if LANG == "zh-CN" else en


def v(quantity: dict) -> float:
    return quantity["value"]


@functools.lru_cache(maxsize=None)
def position() -> dict:
    return position_lab.analyse(fit=False, chain=False)


@functools.lru_cache(maxsize=None)
def budget() -> dict:
    return budget_lab.analyse()


@functools.lru_cache(maxsize=None)
def chain() -> dict:
    return chain_lab.analyse()


@functools.lru_cache(maxsize=None)
def transient() -> dict:
    return transient_lab.analyse(trace=True)


@functools.lru_cache(maxsize=None)
def electro() -> dict:
    return electro_lab.analyse()


def unit(text: str, name: str) -> str:
    """A tick label with its unit; without it in the narrow edition where the two would not fit in the margin."""
    return text if lib.EDITION == "narrow" and len(text) + 1 + len(name) > 4 else f"{text} {name}"


def fitted(base: float, lines: int = 1) -> float:
    """Height of the drawing area of a frame whose lowest plot has its axis at `base`: room for the tick labels under
    it (in `lines` lines) and no more, which is what a figure that is not a frame is fitted to in this edition."""
    return base + size("small") * (1.25 + 1.35 * (lines - 1)) + size("text") * 0.35 + units(6)


def percent(share: float) -> str:
    """A share as a whole percentage, as each language writes it: 59 % and 59%."""
    return f"{100 * share:.0f}" + T(" %", "%")


def against_limit(margin: float) -> str:
    """Where a temperature stands against a limit, in words: 29.7 K below, 6.7 K above."""
    return T(f"{abs(margin):.1f} K {'below' if margin >= 0.0 else 'above'}", f"{'低' if margin >= 0.0 else '高'} {abs(margin):.1f} K")


def seconds(duration: float) -> str:
    """A duration in words, for a description: 1 second, 10 seconds."""
    return f"{duration:g} second{'' if duration == 1.0 else 's'}"


def dropline(plot: Plot, x_value: float, y_value: float) -> None:
    """A dotted line from a point of a plot down to its axis: where the parameter of an interactive figure stands."""
    plot.fig.line(plot.px(x_value), plot.py(y_value), plot.px(x_value), plot.y + plot.h, "sec dot")


def note_model(fig: Figure, extra_en: str = "", extra_zh: str = "") -> None:
    fig.note(T((extra_en + " " if extra_en else "") + "Representative device with assumed figures; model result.",
               (extra_zh if extra_zh else "") + "代表性器件，参数为假设值；模型计算结果。"))


def note_cooling(fig: Figure, extra_en: str = "", extra_zh: str = "") -> None:
    fig.note(T((extra_en + " " if extra_en else "") + "Device and cooling path with assumed figures; model result.",
               (extra_zh if extra_zh else "") + "器件和散热路径的参数均为假设值；模型计算结果。"))


def angle_ticks(plot: Plot) -> None:
    plot.xticks([0, 90, 180, 270, 360], ["0" + DEG, "90" + DEG, "180" + DEG, "270" + DEG, "360" + DEG])


def load_ticks(plot: Plot, values=(0.25, 0.5, 0.75, 1.0, 1.25)) -> None:
    plot.xticks(list(values), [f"{100 * x:.0f}" + (" %" if k == len(values) - 1 else "") for k, x in enumerate(values)])


def bars(fig: Figure, rows: list[tuple[float, str, str]], scale: float) -> None:
    """Horizontal bars, each under its own line of text: (value, fill class, label)."""
    step = size("small") * 1.5 + 20.0
    for k, (value, cls, label) in enumerate(rows):
        y = 4.0 + k * step
        fig.text(8, y + size("small"), label, "s")
        fig.fill_rect(8, y + size("small") * 1.45, max(value * scale, 1.0), 8, cls, 2)


# ----------------------------------------------------------------------------- lesson 1: loss of one position

def period_parts(count: int = 360) -> list[tuple[float, float, float, float]]:
    return [(360.0 * k / count,) + lc.position_power_parts(2.0 * math.pi * k / count, I_PEAK, T_HOT) for k in range(count + 1)]


def fig_loss_over_period() -> Figure:
    loss = position()["loss"]["at_junction_temperature"]
    mean, peak = v(loss["total"]), v(position()["loss"]["peak_of_the_loss_over_the_period"])
    fig = Figure(236, T(f"One switch position loses {mean:.1f} W on average and up to {peak:.0f} W near the current peak",
                        f"一个开关位置平均损耗 {mean:.1f} W，电流峰值附近最高 {peak:.0f} W"),
                 T("Loss in watts over one period of the phase current, averaged over each switching period, at 150 \u00b0C",
                   "一个相电流周期内的损耗（瓦），按每个开关周期取平均，150 \u00b0C"),
                 T(f"Loss of the upper switch position of one leg over one period of the phase current. In the first half period, "
                   f"where the position commutates the current, conduction and switching loss add up to {peak:.0f} W just before the current "
                   f"peak. In the second half only a small conduction loss remains. The mean over the period is {mean:.1f} W: "
                   f"{v(loss['conduction']):.1f} W conduction and {v(loss['switching']):.1f} W switching.",
                   f"一个桥臂上管位置在一个相电流周期内的损耗。前半个周期由该位置换流，导通损耗与开关损耗相加，在电流峰值稍前达到 {peak:.0f} W；"
                   f"后半个周期只剩很小的导通损耗。周期平均值为 {mean:.1f} W，其中导通 {v(loss['conduction']):.1f} W、开关 {v(loss['switching']):.1f} W。"))
    plot = Plot(fig, 40, 8, 380, 176, (0.0, 360.0), (0.0, 36.0))
    plot.grid([10, 20, 30], ["10", "20", "30 W"])
    rows = period_parts()
    plot.area([(a, c + s + d) for a, c, s, d in rows], "t2")
    plot.area([(a, c) for a, c, s, d in rows], "white")
    plot.area([(a, c) for a, c, s, d in rows], "t1")
    plot.curve([(a, c + s + d) for a, c, s, d in rows], "s2 thick")
    plot.curve([(a, c) for a, c, s, d in rows], "s1 thick")
    plot.reference(mean)
    angle_ticks(plot)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("conduction", "导通损耗")), ("line", "s2", T("total", "总损耗")),
                ("dash", "sec", T(f"mean {mean:.1f} W", f"平均 {mean:.1f} W"))])
    note_model(fig)
    return fig


def fig_conduction() -> Figure:
    fig = Figure(226, T("While it is on, the position carries the phase current: a quarter of the peak squared on average",
                        "开关位置导通时流过相电流：平均下来是峰值平方的 1/4"),
                 T("Over one period of the phase current; the current squared as a share of its peak value",
                   "一个相电流周期内；电流的平方以其峰值为 1"),
                 T("Three curves over one period. The square of the phase current, with two humps. The duty cycle of the upper "
                   "position, a sine around one half. Their product, the squared current the position carries, which is large in "
                   "the first half period and small in the second. The mean of the product is 0.25 of the peak current squared, "
                   "whatever the modulation index and the phase angle.",
                   "一个周期内的三条曲线：相电流的平方，有两个峰；上管位置的占空比，围绕 0.5 的正弦；两者的乘积，即该位置实际承载的电流平方，"
                   "前半周期大、后半周期小。无论调制比和相位角是多少，乘积的平均值都是峰值电流平方的 0.25。"))
    plot = Plot(fig, 40, 8, 380, 166, (0.0, 360.0), (0.0, 1.05))
    plot.grid([0.25, 0.5, 0.75, 1.0], ["0.25", "0.5", "0.75", "1"])
    angles = [k for k in range(361)]
    square = [(a, math.sin(math.radians(a)) ** 2) for a in angles]
    duty = [(a, lc.duty_cycle(math.radians(a))) for a in angles]
    plot.area([(a, s * d[1]) for (a, s), d in zip(square, duty)], "t1")
    plot.curve(square, "sec dash")
    plot.curve(duty, "s3")
    plot.curve([(a, s * d[1]) for (a, s), d in zip(square, duty)], "s1 thick")
    angle_ticks(plot)
    fig.cursor = size("small") * 0.8
    fig.legend([("dash", "sec", T("phase current squared", "相电流的平方")), ("line", "s3", T("duty cycle of the position", "该位置的占空比")),
                ("line", "s1", T("product: mean 0.25", "乘积：平均 0.25"))])
    return fig


def fig_energy_fit() -> Figure:
    e0, e1, e2 = lc.energy_coefficients(T_HOT)
    points = lc.switching_energy_points(T_HOT)
    check = (lc.FIT_CHECK_SHARE * I_PEAK, lc.switching_energy_at(lc.FIT_CHECK_SHARE * I_PEAK, T_HOT))
    fig = Figure(226, T("Switching energy grows with the current and does not start at zero",
                        "开关能量随电流增长，但不从零开始"),
                 T("Energy of one turn-on plus one turn-off in microjoules against the switched current, at 800 V and 150 \u00b0C",
                   "一次开通加一次关断的能量（μJ）随开关电流的变化，800 V、150 \u00b0C"),
                 T(f"Nine points from the circuit model up to the peak current of {I_PEAK:.1f} A and a fitted curve close to them. "
                   f"The first point, at almost no current, lies at {1e6 * points[0][1]:.0f} microjoules, above the curve. "
                   f"The curve starts at {1e6 * e0:.0f} microjoules at zero current and reaches "
                   f"{1e6 * lc.switching_energy(I_PEAK, T_HOT):.0f} microjoules at the peak current. A tenth point at "
                   f"{check[0]:.1f} A, beyond the fitted range, lies {100 * (lc.switching_energy(check[0], T_HOT) / check[1] - 1):.0f} percent below the curve.",
                   f"电路模型在峰值电流 {I_PEAK:.1f} A 以内给出的九个点，以及贴近它们的拟合曲线。第一个点几乎没有电流，为 {1e6 * points[0][1]:.0f} μJ，在曲线之上。"
                   f"曲线在电流为零时从 {1e6 * e0:.0f} μJ 起，"
                   f"在峰值电流处达到 {1e6 * lc.switching_energy(I_PEAK, T_HOT):.0f} μJ。第十个点在 {check[0]:.1f} A，已超出拟合范围，"
                   f"比曲线低 {100 * (lc.switching_energy(check[0], T_HOT) / check[1] - 1):.0f}%。"))
    plot = Plot(fig, 40, 8, 380, 166, (0.0, 30.0), (0.0, 1250.0))
    plot.grid([250, 500, 750, 1000], ["250", "500", "750", "1000"], zero=False)
    plot.xaxis()
    plot.curve([(i, 1e6 * (e0 + e1 * i + e2 * i * i)) for i in [0.3 * k for k in range(96)]], "s2 thick")
    for current, energy in points:
        plot.marker(current, 1e6 * energy, "s1f")
    plot.marker(check[0], 1e6 * check[1], "inkf")
    plot.xticks([0, 10, 20, 30], ["0", "10", "20", "30 A"])
    fig.cursor = size("small") * 0.8
    fig.legend([("dot", "s1f", T("circuit model, turn-on + turn-off", "电路模型，开通 + 关断")),
                ("line", "s2", T("fit with three coefficients", "三个系数的拟合")),
                ("dot", "inkf", T("circuit model beyond the fitted range", "电路模型，超出拟合范围"))])
    note_model(fig, f"Fit: {1e6 * e0:.0f} \u03bcJ + {1e6 * e1:.1f} \u03bcJ/A \u00b7 i + {1e6 * e2:.2f} \u03bcJ/A\u00b2 \u00b7 i\u00b2.",
               f"拟合：{1e6 * e0:.0f} μJ + {1e6 * e1:.1f} μJ/A · i + {1e6 * e2:.2f} μJ/A² · i²。")
    return fig


def fig_averaging() -> Figure:
    loss = position()["loss"]["at_junction_temperature"]
    mean = v(loss["switching"])
    peak = lc.F_SW * lc.switching_energy(I_PEAK, T_HOT)
    fig = Figure(226, T(f"Switching loss follows the current for half a period and averages {mean:.2f} W",
                        f"开关损耗在半个周期内随电流变化，平均为 {mean:.2f} W"),
                 T("Switching loss of one position in watts over one period of the phase current",
                   "一个相电流周期内一个位置的开关损耗（瓦）"),
                 T(f"Switching frequency times switching energy over one period. In the first half period the loss follows the "
                   f"current and reaches {peak:.1f} W at the peak. In the second half the position does not commutate the "
                   f"current and the loss is zero. The mean over the whole period is {mean:.2f} W.",
                   f"一个周期内开关频率与开关能量的乘积。前半周期损耗随电流变化，在峰值处达到 {peak:.1f} W；后半周期该位置不换流，损耗为零。"
                   f"整个周期的平均值为 {mean:.2f} W。"))
    plot = Plot(fig, 40, 8, 380, 166, (0.0, 360.0), (0.0, 10.0))
    plot.grid([2.5, 5, 7.5, 10], ["2.5", "5", "7.5", "10 W"])
    rows = [(a, s) for a, c, s, d in period_parts() if a <= 180.0]
    plot.area(rows, "t2")
    plot.curve(rows + [(180.0, 0.0), (360.0, 0.0)], "s2 thick")
    plot.reference(mean)
    angle_ticks(plot)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T("switching frequency \u00d7 switching energy", "开关频率 × 开关能量")),
                ("dash", "sec", T(f"mean {mean:.2f} W", f"平均 {mean:.2f} W"))])
    fig.note(T("In the second half period the other position of the leg commutates the current.", "后半个周期由桥臂的另一个位置换流。"))
    return fig


def fig_loss_temperature() -> Figure:
    cold, hot = position()["loss"]["cold_25C"], position()["loss"]["at_junction_temperature"]
    fig = Figure(226, T(f"From 25 \u00b0C to 150 \u00b0C the loss rises from {v(cold['total']):.2f} W to {v(hot['total']):.2f} W, all of it conduction",
                        f"从 25 \u00b0C 到 150 \u00b0C，损耗由 {v(cold['total']):.2f} W 升到 {v(hot['total']):.2f} W，增加的全是导通损耗"),
                 T("Loss of one position in watts against junction temperature, at rated current",
                   "一个位置的损耗（瓦）与结温，额定电流"),
                 T(f"Three curves against junction temperature from 25 to 175 degrees Celsius. Conduction loss rises from "
                   f"{v(cold['conduction']):.2f} W to {v(hot['conduction']):.2f} W at 150 degrees, with the on-resistance. "
                   f"Switching loss stays at {v(hot['switching']):.2f} W. The total rises from {v(cold['total']):.2f} W to {v(hot['total']):.2f} W.",
                   f"25～175 \u00b0C 结温范围内的三条曲线。导通损耗随导通电阻由 {v(cold['conduction']):.2f} W 升到 150 \u00b0C 时的 {v(hot['conduction']):.2f} W；"
                   f"开关损耗保持在 {v(hot['switching']):.2f} W；总损耗由 {v(cold['total']):.2f} W 升到 {v(hot['total']):.2f} W。"))
    plot = Plot(fig, 40, 8, 380, 166, (25.0, 175.0), (0.0, 12.5))
    plot.grid([2.5, 5, 7.5, 10, 12.5], ["2.5", "5", "7.5", "10", unit("12.5", "W")], zero=False)
    plot.xaxis()
    temps = [25.0 + 2.5 * k for k in range(61)]
    rows = [(t, lc.position_loss(I_PEAK, t)) for t in temps]
    plot.curve([(t, r["switching"]) for t, r in rows], "s3")
    plot.curve([(t, r["conduction"]) for t, r in rows], "s2")
    plot.curve([(t, r["total"]) for t, r in rows], "s1 thick")
    plot.xticks([25, 75, 125, 175], ["25", "75", "125", "175 \u00b0C"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("total", "总损耗")), ("line", "s2", T("conduction", "导通损耗")), ("line", "s3", T("switching", "开关损耗"))])
    note_model(fig)
    return fig


def frequency_row(f_sw: float) -> dict:
    return {v(row["switching_frequency"]): row for row in position()["against_frequency"]["sweep"]}[f_sw]


def khz(f_sw: float) -> str:
    return f"{f_sw / 1000:g} kHz"


def fig_loss_frequency(f_sw: float = lc.F_SW) -> Figure:
    """Loss against switching frequency, with one frequency marked; one frame of the interactive figure."""
    freq, row = position()["against_frequency"], frequency_row(f_sw)
    cross = v(freq["frequency_where_switching_equals_conduction"])
    conduction, switching, total = v(row["conduction"]), v(row["switching"]), v(row["total"])
    design = f_sw == lc.F_SW
    fig = Figure(fitted(174.0), T(f"Every kilohertz costs {v(freq['loss_per_kilohertz']):.2f} W; at {cross / 1000:.1f} kHz switching loss equals conduction loss",
                                  f"每提高 1 kHz 多损耗 {v(freq['loss_per_kilohertz']):.2f} W；{cross / 1000:.1f} kHz 时开关损耗等于导通损耗"),
                 T("Loss of one position in watts against switching frequency, at rated current and 150 \u00b0C",
                   "一个位置的损耗（瓦）与开关频率，额定电流、150 \u00b0C"),
                 T(f"Conduction loss is a horizontal line at {conduction:.1f} W. Switching loss is a straight line through "
                   f"zero that reaches the conduction loss at {cross / 1000:.1f} kHz. "
                   + (f"The design at {khz(f_sw)} is marked on the total." if design else f"A frequency of {khz(f_sw)} is marked on the total, at {total:.1f} W."),
                   f"导通损耗是 {conduction:.1f} W 处的一条水平线；开关损耗是过原点的直线，在 {cross / 1000:.1f} kHz 处与导通损耗相等。"
                   + (f"总损耗曲线上标出了 {khz(f_sw)} 的设计点。" if design else f"总损耗曲线上标出了 {khz(f_sw)} 这一点，为 {total:.1f} W。")), fixed=True)
    plot = Plot(fig, 40, 8, 380, 166, (0.0, 40.0), (0.0, 20.0))
    plot.grid([5, 10, 15, 20], ["5", "10", "15", "20 W"], zero=False)
    plot.xaxis()
    fs = [0.5 * k for k in range(81)]
    dropline(plot, f_sw / 1000.0, total)
    plot.curve([(f, lc.conduction_loss(I_PEAK, T_HOT)) for f in fs], "s2")
    plot.curve([(f, lc.switching_loss(I_PEAK, T_HOT, 1000.0 * f)) for f in fs], "s3")
    plot.curve([(f, lc.position_loss(I_PEAK, T_HOT, 1000.0 * f)["total"] if f else lc.conduction_loss(I_PEAK, T_HOT)) for f in fs], "s1 thick")
    plot.marker(cross / 1000.0, conduction, "inkf")
    plot.marker(f_sw / 1000.0, total, "s1f")
    plot.xticks([0, 10, 20, 30, 40], ["0", "10", "20", "30", "40 kHz"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("total", "总损耗")),
                ("line", "s2", T(f"conduction: {conduction:.2f} W ({percent(v(row['conduction_share']))})",
                                 f"导通损耗：{conduction:.2f} W（{percent(v(row['conduction_share']))}）")),
                ("line", "s3", T(f"switching: {switching:.2f} W ({percent(v(row['switching_share']))})",
                                 f"开关损耗：{switching:.2f} W（{percent(v(row['switching_share']))}）"))])
    fig.legend([("dot", "s1f", T(f"{'this design' if design else 'here'}: {total:.1f} W at {khz(f_sw)}",
                                 f"{'本设计' if design else '此处'}：{khz(f_sw)}、{total:.1f} W")),
                ("dot", "inkf", T(f"switching = conduction at {cross / 1000:.1f} kHz", f"{cross / 1000:.1f} kHz 时开关损耗 = 导通损耗"))])
    note_model(fig)
    return fig


def frequency_step(f_sw: float) -> dict:
    row = frequency_row(f_sw)
    conduction, switching, total = v(row["conduction"]), v(row["switching"]), v(row["total"])
    c_share, s_share = v(row["conduction_share"]), v(row["switching_share"])
    return {
        "number": f_sw / 1000.0,
        "value": both(lambda: khz(f_sw)),
        "alt": both(lambda: T(f"At {khz(f_sw)} the position loses {total:.1f} W: {conduction:.2f} W of conduction, {100 * c_share:.0f} percent of it, and "
                              f"{switching:.2f} W of switching, {100 * s_share:.0f} percent. Conduction does not move with the frequency; switching grows in proportion to it.",
                              f"开关频率 {khz(f_sw)} 时，该位置损耗 {total:.1f} W：导通损耗 {conduction:.2f} W，占 {100 * c_share:.0f}%；"
                              f"开关损耗 {switching:.2f} W，占 {100 * s_share:.0f}%。导通损耗不随频率变化，开关损耗与频率成正比。")),
        "readouts": [
            {"label": both(lambda: T("Total loss", "总损耗")), "value": both(lambda: f"{total:.1f} W")},
            {"label": both(lambda: T("Conduction", "导通损耗")), "value": both(lambda: T(f"{conduction:.2f} W ({percent(c_share)})", f"{conduction:.2f} W（{percent(c_share)}）"))},
            {"label": both(lambda: T("Switching", "开关损耗")), "value": both(lambda: T(f"{switching:.2f} W ({percent(s_share)})", f"{switching:.2f} W（{percent(s_share)}）"))},
        ],
    }


# ----------------------------------------------------------------------------- lesson 2: budget and efficiency

PART_NAMES = {
    "semiconductor_conduction": ("switches, conduction", "开关器件·导通", "s1f"),
    "semiconductor_switching": ("switches, switching", "开关器件·开关", "s1f"),
    "semiconductor_dead_time": ("switches, dead time", "开关器件·死区", "s1f"),
    "inductor_winding": ("inductors, winding", "电感·绕组", "s2f"),
    "inductor_core": ("inductors, core", "电感·磁芯", "s2f"),
    "dc_link_capacitor": ("DC-link capacitor", "直流母线电容", "secf"),
    "gate_drivers": ("gate drivers", "栅极驱动", "secf"),
    "control_and_auxiliary": ("control and auxiliary supply", "控制与辅助电源", "secf"),
}


def fig_budget() -> Figure:
    b = budget()["budget"]
    parts = sorted(b["parts"].items(), key=lambda item: -v(item[1]))
    total, semis = v(b["total_loss"]), v(b["semiconductors"])
    rows = []
    for key, quantity in parts:
        en, zh, cls = PART_NAMES[key]
        value = v(quantity)
        digits = 1 if value >= 1.0 else 2
        rows.append((value, cls, f"{T(en, zh)}{T(': ', '：')}{value:.{digits}f} W"))
    fig = Figure(420, T(f"Of {total:.1f} W lost at rated power, the six switches lose {semis:.1f} W",
                        f"额定功率下共损耗 {total:.1f} W，其中六个开关器件占 {semis:.1f} W"),
                 T("Loss of the 10 kW inverter by part, at rated power and 150 \u00b0C junction temperature",
                   "10 kW 逆变器各部分的损耗，额定功率、结温 150 \u00b0C"),
                 T("Eight horizontal bars, largest first: " + ", ".join(f"{PART_NAMES[k][0]} {v(q):.1f} W" for k, q in parts)
                   + f". The total is {total:.1f} W, an efficiency of {100 * v(b['efficiency']):.2f} percent.",
                   "八根水平条，由大到小：" + "、".join(f"{PART_NAMES[k][1]} {v(q):.1f} W" for k, q in parts)
                   + f"。合计 {total:.1f} W，效率 {100 * v(b['efficiency']):.2f}%。"))
    bars(fig, rows, 420.0 / v(parts[0][1]))
    fig.cursor = size("small") * 0.3
    fig.legend([("box", "s1f", T("switches", "开关器件")), ("box", "s2f", T("magnetic parts", "磁性元件")), ("box", "secf", T("everything else", "其余部分"))])
    fig.note(T("Core loss and auxiliary power are assumed constants. Model result.", "磁芯损耗和辅助电源功率为假设的常数。模型计算结果。"))
    return fig


def fig_three_kinds() -> Figure:
    s = budget()["shape"]
    a, b, c = v(s["constant_loss_a"]), v(s["linear_loss_b_at_rated_load"]), v(s["quadratic_loss_c_at_rated_load"])
    fig = Figure(226, T("Every loss is constant, grows with the load, or grows with its square",
                        "每一项损耗要么恒定，要么随负载增长，要么随负载的平方增长"),
                 T("Loss of the inverter in watts against load as a share of rated power", "逆变器损耗（瓦）与负载率"),
                 T(f"Stacked areas against load from zero to 125 percent. A constant part of {a:.1f} W. A part in proportion to the "
                   f"load, {b:.1f} W at rated power. A part that grows with the square of the load, {c:.1f} W at rated power. "
                   "Dots mark the loss computed part by part; they lie on the sum.",
                   f"负载率 0～125% 的堆叠面积图。恒定部分 {a:.1f} W；与负载成正比的部分，额定时 {b:.1f} W；与负载平方成正比的部分，额定时 {c:.1f} W。"
                   "圆点是逐项计算得到的损耗，落在三者之和上。"))
    plot = Plot(fig, 40, 8, 380, 166, (0.0, 1.25), (0.0, 150.0))
    plot.grid([50, 100, 150], ["50", "100", unit("150", "W")], zero=False)
    plot.xaxis()
    xs = [0.0125 * k for k in range(101)]
    plot.area([(x, a + b * x + c * x * x) for x in xs], "t1")
    plot.area([(x, a + b * x) for x in xs], "t2")
    plot.area([(x, a) for x in xs], "neutral")
    plot.curve([(x, a) for x in xs], "sec")
    plot.curve([(x, a + b * x) for x in xs], "s2")
    plot.curve([(x, a + b * x + c * x * x) for x in xs], "s1 thick")
    for row in budget()["curve"]:
        plot.marker(v(row["load_share"]), v(row["total_loss"]), "s1f")
    load_ticks(plot)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "sec", T(f"constant: {a:.1f} W", f"恒定：{a:.1f} W")),
                ("line", "s2", T(f"+ in proportion: {b:.1f} W at rated power", f"+ 与负载成正比：额定时 {b:.1f} W")),
                ("line", "s1", T(f"+ with the square: {c:.1f} W at rated power", f"+ 与负载平方成正比：额定时 {c:.1f} W"))])
    return fig


def efficiency_rows(f_sw: float = lc.F_SW, parallel: int = 1) -> list[tuple[float, float]]:
    loads = [0.04 + 0.01 * k for k in range(122)]
    return [(x, 100.0 * budget_lab.budget(x, T_HOT, f_sw, parallel)["efficiency"]) for x in loads]


def load_row(load: float) -> dict:
    return {v(row["load_share"]): row for row in budget()["against_load"]}[load]


def fig_efficiency_curve(load: float = 1.0) -> Figure:
    """The efficiency curve with one load marked on it; one frame of the interactive figure."""
    s, row = budget()["shape"], load_row(load)
    best_x, best = v(s["load_of_best_efficiency_on_curve"]), 100.0 * v(s["best_efficiency_on_curve"])
    rated, here = 100.0 * v(load_row(1.0)["efficiency"]), 100.0 * v(row["efficiency"])
    constant, square, linear, total = v(row["constant_loss"]), v(row["quadratic_loss"]), v(row["proportional_loss"]), v(row["total_loss"])
    fig = Figure(fitted(174.0), T(f"Efficiency peaks at {100 * best_x:.0f} % of rated power, not at full load",
                                  f"效率在 {100 * best_x:.0f}% 负载处最高，而不是在满载"),
                 T("Efficiency in percent against load as a share of rated power", "效率（%）与负载率"),
                 T(f"The efficiency rises steeply at light load, reaches {best:.2f} percent at {100 * best_x:.0f} percent load and falls "
                   f"slowly to {rated:.2f} percent at rated power."
                   + ("" if load == 1.0 else f" The point at {100 * load:.0f} percent load is marked: {here:.2f} percent."),
                   f"效率在轻载时迅速上升，在 {100 * best_x:.0f}% 负载处达到 {best:.2f}%，之后缓慢下降，额定功率时为 {rated:.2f}%。"
                   + ("" if load == 1.0 else f"图中标出了 {100 * load:.0f}% 负载这一点：{here:.2f}%。")), fixed=True)
    plot = Plot(fig, 40, 8, 380, 166, (0.0, 1.25), (95.0, 99.5))
    plot.grid([95, 96, 97, 98, 99], ["95", "96", "97", "98", "99 %"], zero=False)
    plot.xaxis()
    dropline(plot, load, here)
    plot.curve([(x, e) for x, e in efficiency_rows() if e >= 95.0], "s1 thick")
    plot.marker(best_x, best, "inkf")
    plot.marker(load, here, "s1f")
    load_ticks(plot)
    fig.cursor = size("small") * 0.8
    fig.legend([("dot", "inkf", T(f"best: {best:.2f} % at {100 * best_x:.0f} % load", f"最高：{100 * best_x:.0f}% 负载时 {best:.2f}%")),
                ("dot", "s1f", T(f"rated power: {here:.2f} %", f"额定功率：{here:.2f}%") if load == 1.0
                 else T(f"{100 * load:.0f} % load: {here:.2f} %", f"{100 * load:.0f}% 负载：{here:.2f}%"))])
    # All three parts of the fitted loss, so that a reader who adds them gets the loss behind the efficiency shown.
    fig.note(T(f"Loss at this load: constant {constant:.1f} W, proportional {linear:.1f} W, square-law {square:.1f} W; in all {total:.1f} W.",
               f"此负载下的损耗：恒定项 {constant:.1f} W，比例项 {linear:.1f} W，平方项 {square:.1f} W；合计 {total:.1f} W。"))
    note_model(fig)
    return fig


def load_step(load: float) -> dict:
    s, row = budget()["shape"], load_row(load)
    best_x, best = v(s["load_of_best_efficiency_on_curve"]), 100.0 * v(s["best_efficiency_on_curve"])
    here, constant, square = 100.0 * v(row["efficiency"]), v(row["constant_loss"]), v(row["quadratic_loss"])
    return {
        "number": load,
        "value": both(lambda: percent(load)),
        "alt": both(lambda: T(f"At {100 * load:.0f} percent load the efficiency is {here:.2f} percent. The constant loss is {constant:.1f} W and the loss that "
                              f"grows with the square of the load is {square:.1f} W. The best efficiency, {best:.2f} percent, lies at {100 * best_x:.0f} percent load.",
                              f"{100 * load:.0f}% 负载时效率为 {here:.2f}%。恒定损耗 {constant:.1f} W，随负载平方增长的损耗 {square:.1f} W。"
                              f"最高效率 {best:.2f}% 出现在 {100 * best_x:.0f}% 负载处。")),
        "readouts": [
            {"label": both(lambda: T("Efficiency", "效率")), "value": both(lambda: T(f"{here:.2f} %", f"{here:.2f}%"))},
            {"label": both(lambda: T("Constant loss", "恒定损耗")), "value": both(lambda: f"{constant:.1f} W")},
            {"label": both(lambda: T("Square-law loss", "平方项损耗")), "value": both(lambda: f"{square:.1f} W")},
        ],
    }


def fig_peak_condition() -> Figure:
    s = budget()["shape"]
    a, b, c = v(s["constant_loss_a"]), v(s["linear_loss_b_at_rated_load"]), v(s["quadratic_loss_c_at_rated_load"])
    best_x = v(s["load_of_best_efficiency_from_fit"])
    p = v(budget()["budget"]["output_power"])
    each = 100.0 * a / best_x / p
    fig = Figure(226, T("The peak lies where the constant loss equals the loss that grows with the square",
                        "恒定损耗与平方项损耗相等之处就是效率峰值"),
                 T("Loss as a percentage of the output power against load", "损耗占输出功率的百分比与负载率"),
                 T(f"Three curves. The constant loss divided by the output power falls with the load. The square-law loss divided "
                   f"by the output power rises in proportion to the load. They cross at {100 * best_x:.0f} percent load, each at "
                   f"{each:.2f} percent. Their sum with the proportional part has its minimum there.",
                   f"三条曲线：恒定损耗与输出功率之比随负载下降；平方项损耗与输出功率之比随负载成正比上升；两者在 {100 * best_x:.0f}% 负载处相交，"
                   f"各为 {each:.2f}%。它们与比例项之和在该处取得最小值。"))
    plot = Plot(fig, 40, 8, 380, 166, (0.0, 1.25), (0.0, 1.6))
    plot.grid([0.4, 0.8, 1.2, 1.6], ["0.4", "0.8", "1.2", unit("1.6", "%")], zero=False)
    plot.xaxis()
    xs = [0.14 + 0.01 * k for k in range(112)]
    fig.line(plot.px(best_x), plot.y, plot.px(best_x), plot.y + plot.h, "sec dash")
    plot.curve([(x, 100.0 * a / x / p) for x in xs], "s2")
    plot.curve([(x, 100.0 * c * x / p) for x in [0.0] + xs], "s3")
    plot.curve([(x, 100.0 * (a / x + b + c * x) / p) for x in xs if 100.0 * (a / x + b + c * x) / p <= 1.6], "s1 thick")
    plot.marker(best_x, each, "inkf")
    load_ticks(plot)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T("constant loss", "恒定损耗")), ("line", "s3", T("square-law loss", "平方项损耗")),
                ("line", "s1", T("all losses", "全部损耗")), ("dot", "inkf", T(f"equal at {100 * best_x:.0f} % load", f"在 {100 * best_x:.0f}% 负载处相等"))])
    return fig


def fig_weighted() -> Figure:
    w = budget()["weighted"]
    rows = [(v(r["load_share"]), v(r["weight"]), 100.0 * v(r["efficiency"])) for r in w["weights"]]
    result = 100.0 * v(w["weighted_efficiency"])
    fig = Figure(226, T(f"Weighted over six loads the efficiency is {result:.2f} %", f"按六个负载点加权，效率为 {result:.2f}%"),
                 T("Weight of each load point; the efficiency there in percent above its bar", "各负载点的权重；柱上方为该点的效率（%）"),
                 T("Six bars for the load points of the European weighting. " + " ".join(
                     f"At {100 * x:.0f} percent load the weight is {g:.2f} and the efficiency {e:.2f} percent." for x, g, e in rows)
                   + f" The weighted sum is {result:.2f} percent.",
                   "欧洲效率加权的六个负载点。" + "".join(f"{100 * x:.0f}% 负载：权重 {g:.2f}，效率 {e:.2f}%。" for x, g, e in rows)
                   + f"加权和为 {result:.2f}%。"))
    plot = Plot(fig, 40, 14, 380, 160, (0.0, 6.0), (0.0, 0.55))
    plot.grid([0.1, 0.2, 0.3, 0.4, 0.5], ["0.1", "0.2", "0.3", "0.4", "0.5"], zero=False)
    plot.xaxis()
    for k, (x, g, e) in enumerate(rows):
        plot.bar(k + 0.5, g, 30.0, "s1f")
        plot.label(k + 0.5, g, f"{e:.2f}", "middle", dy=-units(4))
    plot.xticks([k + 0.5 for k in range(6)], [f"{100 * x:.0f}" + (" %" if k == 5 else "") for k, (x, _, _) in enumerate(rows)])
    fig.cursor = size("small") * 0.8
    fig.note(T("Weights of the European efficiency for solar inverters; half of the weight sits at half load.",
               "光伏逆变器“欧洲效率”的权重；一半的权重落在半载上。"))
    return fig


def fig_variants() -> Figure:
    var = budget()["variants"]
    names = (("design_of_the_lessons", "s1", "this design", "本设计", lc.F_SW, 1),
             ("twice_the_switching_frequency", "s2", "twice the switching frequency", "开关频率加倍", 2.0 * lc.F_SW, 1),
             ("two_devices_in_parallel", "s3", "two devices in parallel", "两只器件并联", lc.F_SW, 2))
    fig = Figure(226, T("A design choice moves the curve and its peak", "一个设计选择会同时移动曲线和峰值的位置"),
                 T("Efficiency in percent against load for three variants of the inverter", "三种方案的效率（%）与负载率"),
                 T("Three efficiency curves. " + " ".join(
                     f"{en.capitalize()}: best {100 * v(var[key]['best_efficiency']):.2f} percent at {100 * v(var[key]['load_of_best_efficiency']):.0f} "
                     f"percent load, {100 * v(var[key]['efficiency_at_rated_load']):.2f} percent at rated power." for key, _, en, _, _, _ in names),
                   "三条效率曲线。" + "".join(
                       f"{zh}：{100 * v(var[key]['load_of_best_efficiency']):.0f}% 负载时最高 {100 * v(var[key]['best_efficiency']):.2f}%，"
                       f"额定功率时 {100 * v(var[key]['efficiency_at_rated_load']):.2f}%。" for key, _, _, zh, _, _ in names)))
    plot = Plot(fig, 40, 8, 380, 166, (0.0, 1.25), (97.5, 99.5))
    plot.grid([97.5, 98, 98.5, 99, 99.5], ["97.5", "98", "98.5", "99", unit("99.5", "%")], zero=False)
    plot.xaxis()
    entries = []
    for key, cls, en, zh, f_sw, parallel in reversed(names):
        plot.curve([(x, e) for x, e in efficiency_rows(f_sw, parallel) if e >= 97.5], cls + (" thick" if key == "design_of_the_lessons" else ""))
    for key, cls, en, zh, f_sw, parallel in names:
        plot.marker(v(var[key]["load_of_best_efficiency"]), 100.0 * v(var[key]["best_efficiency"]), cls + "f")
        entries.append(("line", cls, T(f"{en}: best at {100 * v(var[key]['load_of_best_efficiency']):.0f} % load",
                                       f"{zh}：峰值在 {100 * v(var[key]['load_of_best_efficiency']):.0f}% 负载")))
    load_ticks(plot)
    fig.cursor = size("small") * 0.8
    fig.legend(entries)
    note_model(fig)
    return fig


# ----------------------------------------------------------------------------- lesson 3: steady thermal chain

def ladder_row(r_sa: float) -> dict:
    return {v(row["sink_to_ambient"]): row for row in chain()["against_sink_resistance"]}[r_sa]


def fig_ladder(r_sa: float = lc.R_SA) -> Figure:
    """The four temperatures along the heat path with one heat sink; one frame of the interactive figure."""
    t, cool = ladder_row(r_sa), chain()["cooling"]
    design, device, margin = v(cool["junction_design_limit"]), v(cool["junction_device_limit"]), v(t["margin_to_design_limit"])
    steps = [(T("junction", "结"), v(t["junction"])), (T("case", "壳"), v(t["case"])), (T("heat sink", "散热器"), v(t["sink"])),
             (T("ambient", "环境"), v(t["ambient"]))]
    fig = Figure(fitted(224.0, 2), T(f"Heat flows downhill: from {v(t['junction']):.0f} \u00b0C at the junction to {v(t['ambient']):.0f} \u00b0C in the air",
                                  f"热量从高温流向低温：从结的 {v(t['junction']):.0f} \u00b0C 到空气的 {v(t['ambient']):.0f} \u00b0C"),
                 T("Temperature in degrees Celsius along the heat path, at rated power", "额定功率下沿散热路径的温度（\u00b0C）"),
                 T(f"A staircase of four temperatures: junction {v(t['junction']):.1f}, case {v(t['case']):.1f}, heat sink {v(t['sink']):.1f} "
                   f"and ambient {v(t['ambient']):.0f} degrees Celsius. The step between heat sink and ambient is by far the largest, "
                   f"{v(t['rise_sink_to_ambient']):.1f} kelvin. "
                   + (f"The design limit of {design:.0f} and the device limit of {device:.0f} degrees lie above the junction." if margin >= 0.0
                      else f"The junction lies above the design limit of {design:.0f} degrees and below the device limit of {device:.0f} degrees."),
                   f"四级温度台阶：结 {v(t['junction']):.1f} \u00b0C、壳 {v(t['case']):.1f} \u00b0C、散热器 {v(t['sink']):.1f} \u00b0C、环境 {v(t['ambient']):.0f} \u00b0C。"
                   f"散热器到环境的一级最大，为 {v(t['rise_sink_to_ambient']):.1f} K。"
                   + (f"{design:.0f} \u00b0C 的设计上限和 {device:.0f} \u00b0C 的器件上限都在结温之上。" if margin >= 0.0
                      else f"结温高于 {design:.0f} \u00b0C 的设计上限，低于 {device:.0f} \u00b0C 的器件上限。")), fixed=True)
    plot = Plot(fig, 40, 8, 380, 216, (0.0, 4.0), (0.0, 190.0))
    plot.grid([50, 100, 150], ["50", "100", unit("150", "\u00b0C")], zero=False)
    plot.xaxis()
    # With another heat sink a bar reaches a limit. So the limits are named at their right end, above the ambient
    # temperature, which no heat sink moves, and each temperature stands under the name of its bar, not on top of it.
    for limit, name in ((device, T("device limit", "器件上限")), (design, T("design limit", "设计上限"))):
        plot.reference(limit)
        fig.text(plot.x + plot.w - units(4), plot.py(limit) - size("small") * 0.45, f"{name} {limit:.0f} \u00b0C", "s secf", "end")
    for k, (_, temp) in enumerate(steps):
        fig.fill_rect(plot.px(k + 0.12), plot.py(temp), plot.px(k + 0.88) - plot.px(k + 0.12), plot.py(0.0) - plot.py(temp), "s1f" if k < 3 else "secf", 2)
        fig.text(plot.px(k + 0.5), plot.y + plot.h + size("small") * 2.6, f"{temp:.1f} \u00b0C" if k < 3 else f"{temp:.0f} \u00b0C", "s num", "middle")
    plot.xticks([k + 0.5 for k in range(4)], [name for name, _ in steps])
    fig.cursor = size("small") * 0.8
    fig.legend([("box", "s1f", T(f"junction {against_limit(margin)} the design limit", f"结温比设计上限{against_limit(margin)}"))])
    # Two notes, so that a longer number in the first cannot move the line breaks of the second.
    fig.note(T(f"Heat sink of {r_sa:.1f} K/W. Steps: {v(t['rise_junction_to_case']):.1f} K, {v(t['rise_case_to_sink']):.1f} K and "
               f"{v(t['rise_sink_to_ambient']):.1f} K. Loss taken at 150 \u00b0C.",
               f"散热器 {r_sa:.1f} K/W。三级温差：{v(t['rise_junction_to_case']):.1f} K、{v(t['rise_case_to_sink']):.1f} K、"
               f"{v(t['rise_sink_to_ambient']):.1f} K。损耗按 150 \u00b0C 取值。"))
    note_cooling(fig)
    return fig


def ladder_step(r_sa: float) -> dict:
    t, design = ladder_row(r_sa), v(chain()["cooling"]["junction_design_limit"])
    junction, case, sink, ambient, margin = v(t["junction"]), v(t["case"]), v(t["sink"]), v(t["ambient"]), v(t["margin_to_design_limit"])
    return {
        "number": r_sa,
        "value": both(lambda: f"{r_sa:.1f} K/W"),
        "alt": both(lambda: T(f"With a heat sink of {r_sa:.1f} K/W: junction {junction:.1f}, case {case:.1f}, heat sink {sink:.1f} and ambient {ambient:.0f} degrees "
                              f"Celsius. The junction is {abs(margin):.1f} kelvin {'below' if margin >= 0.0 else 'above'} the design limit of {design:.0f} degrees.",
                              f"散热器热阻 {r_sa:.1f} K/W 时：结 {junction:.1f} \u00b0C、壳 {case:.1f} \u00b0C、散热器 {sink:.1f} \u00b0C、环境 {ambient:.0f} \u00b0C。"
                              f"结温比 {design:.0f} \u00b0C 的设计上限{'低' if margin >= 0.0 else '高'} {abs(margin):.1f} K。")),
        "readouts": [
            {"label": both(lambda: T("Junction", "结温")), "value": both(lambda: f"{junction:.1f} \u00b0C")},
            {"label": both(lambda: T("Heat sink", "散热器温度")), "value": both(lambda: f"{sink:.1f} \u00b0C")},
            {"label": both(lambda: T("Junction against the design limit", "结温相对设计上限")), "value": both(lambda: against_limit(margin))},
        ],
    }


def fig_analogy() -> Figure:
    t, cool, loss = chain()["temperatures"], chain()["cooling"], chain()["loss"]
    fig = Figure(130, T("A heat path is read like a circuit: heat flows through thermal resistances",
                        "散热路径可以当作电路来读：热流流过热阻"),
                 T("One device on its own heat sink; the loss is the source, the ambient the reference", "一只器件单独用一个散热器；损耗是源，环境是参考点"),
                 T(f"A chain drawn as a circuit. A source feeds the loss into the junction. Three resistances follow in series: "
                   f"junction to case {v(cool['junction_to_case']):.2f}, case to sink {v(cool['case_to_sink']):.2f} and sink to ambient "
                   f"{v(cool['sink_to_ambient']):.1f} kelvin per watt. The ambient temperature closes the path at the right.",
                   f"画成电路的一条链路：源把损耗注入结点，随后依次串联三个热阻——结到壳 {v(cool['junction_to_case']):.2f} K/W、"
                   f"壳到散热器 {v(cool['case_to_sink']):.2f} K/W、散热器到环境 {v(cool['sink_to_ambient']):.1f} K/W，右端由环境温度闭合。"))
    sch = Schematic(fig, y=30.0)
    names = (sym("T", "j"), sym("T", "c"), sym("T", "s"), sym("T", "a"))
    labels = (sym("R", "jc"), sym("R", "cs"), sym("R", "sa"))
    values = (f"{v(cool['junction_to_case']):.2f}", f"{v(cool['case_to_sink']):.2f}", f"{v(cool['sink_to_ambient']):.1f}")
    loss_source = sch.part("source_current", (0, 3), cls="s1", label=sym("P"), side="left")
    ambient = sch.part("source_dc", (30, 3))
    chain_parts = [sch.part("resistor", (6 + 9 * k, 0), "left", label=labels[k], value=values[k] + " K/W", side="below") for k in range(3)]
    sch.pitch(chain_parts)
    sch.wire(loss_source.pin("p"), (0, 0), chain_parts[0].pin("a"))
    sch.wire(chain_parts[0].pin("b"), chain_parts[1].pin("a"))
    sch.wire(chain_parts[1].pin("b"), chain_parts[2].pin("a"))
    sch.wire(chain_parts[2].pin("b"), (30, 0), ambient.pin("p"))
    sch.wire(loss_source.pin("n"), (0, 6), (30, 6), ambient.pin("n"))
    for k, x in enumerate((2, 10.5, 19.5, 28)):
        sch.label((x, 0), names[k], "above", "")
    sch.draw()
    fig.cursor = size("small") * 0.2
    fig.note(T("Heat flow in watts takes the place of current, temperature that of voltage, kelvin per watt that of ohms.",
               "以瓦计的热流相当于电流，温度相当于电压，K/W 相当于欧姆。"))
    return fig


def fig_shared_sink() -> Figure:
    t, cool, loss = chain()["temperatures"], chain()["cooling"], chain()["loss"]
    per_watt = v(chain()["junction_to_ambient_per_watt_in_one_device"])
    fig = Figure(190, T(f"Six devices share one heat sink: it carries {v(loss['on_the_sink']):.1f} W, not {v(loss['per_device']):.1f} W",
                        f"六只器件共用一个散热器：它要带走 {v(loss['on_the_sink']):.1f} W，而不是 {v(loss['per_device']):.1f} W"),
                 T("Loss in watts of each device; all of it leaves through the one sink", "每只器件的损耗（瓦）；全部经同一个散热器散出"),
                 T(f"Six devices in a row, each losing {v(loss['per_device']):.1f} W through its own path of junction to case and case to "
                   f"sink. All six paths end on one heat sink at {v(t['sink']):.1f} degrees Celsius. One resistance of "
                   f"{v(cool['sink_to_ambient']):.1f} kelvin per watt leads from the sink to the ambient at {v(t['ambient']):.0f} degrees "
                   f"and carries {v(loss['on_the_sink']):.1f} W.",
                   f"一排六只器件，每只损耗 {v(loss['per_device']):.1f} W，各自经过结到壳、壳到散热器的路径，汇到同一个 {v(t['sink']):.1f} \u00b0C 的散热器上。"
                   f"散热器经一个 {v(cool['sink_to_ambient']):.1f} K/W 的热阻通向 {v(t['ambient']):.0f} \u00b0C 的环境，流过它的是 {v(loss['on_the_sink']):.1f} W。"))
    sch = Schematic(fig, y=6.0)
    branches = []
    for k in range(6):
        x = 2 + 5 * k
        sch.box(x - 2, 0, 4, 2, [f"{v(loss['per_device']):.1f}"], "t1 s1 f")
        branch_part = sch.part("resistor", (x, 5))
        sch.wire((x, 2), branch_part.pin("a"))
        sch.wire(branch_part.pin("b"), (x, 8))
        branches.append(branch_part)
    sch.pitch(branches)
    sch.box(0, 8, 29, 2.5, [T(f"heat sink {v(t['sink']):.1f} \u00b0C", f"散热器 {v(t['sink']):.1f} \u00b0C")])
    to_ambient = sch.part("resistor", (14.5, 13.5), label=f"{v(cool['sink_to_ambient']):.1f} K/W", label_cls="s")
    sch.wire((14.5, 10.5), to_ambient.pin("a"))
    sch.part("ground", (14.5, 15.5))
    sch.label((14.5, 16.5), T(f"ambient {v(t['ambient']):.0f} \u00b0C", f"环境 {v(t['ambient']):.0f} \u00b0C"), "below", "s secf")
    sch.draw()
    fig.cursor = size("small") * 0.3
    branch = v(cool["junction_to_case"]) + v(cool["case_to_sink"])
    note_cooling(fig, f"Each branch has {branch:.2f} K/W. Seen from one device the sink counts six times: {per_watt:.2f} K per watt of its own loss.",
                 f"每条支路 {branch:.2f} K/W。从一只器件看，散热器热阻要按六倍计：自身每瓦损耗对应 {per_watt:.2f} K。")
    return fig


def fig_sink_selection() -> Figure:
    hs, t, cool, loss = chain()["heat_sink"], chain()["temperatures"], chain()["cooling"], chain()["loss"]
    p = v(loss["per_device"])
    largest, chosen = v(hs["largest_resistance_for_design_limit"]), v(hs["chosen_resistance"])
    fig = Figure(236, T(f"The junction limit fixes the largest heat-sink resistance: {largest:.2f} K/W",
                        f"结温上限决定了散热器热阻的最大值：{largest:.2f} K/W"),
                 T("Mean junction temperature in degrees Celsius against the resistance from sink to ambient", "平均结温（\u00b0C）随散热器到环境热阻的变化"),
                 T(f"A straight line: the junction temperature rises with the heat-sink resistance. It reaches the design limit of "
                   f"{v(hs['design_limit']):.0f} degrees at {largest:.2f} kelvin per watt. The chosen sink of {chosen:.1f} kelvin per watt gives "
                   f"{v(t['junction']):.1f} degrees. The device limit of {v(hs['device_limit']):.0f} degrees is drawn for reference.",
                   f"一条直线：结温随散热器热阻上升，在 {largest:.2f} K/W 处到达 {v(hs['design_limit']):.0f} \u00b0C 的设计上限。"
                   f"图中还画出 {v(hs['device_limit']):.0f} \u00b0C 的器件上限作为参考。"
                   f"选定的 {chosen:.1f} K/W 散热器对应结温 {v(t['junction']):.1f} \u00b0C。"))
    plot = Plot(fig, 40, 8, 380, 176, (0.4, 2.2), (60.0, 190.0))
    plot.grid([75, 100, 125, 150, 175], ["75", "100", "125", "150", unit("175", "\u00b0C")], zero=False)
    plot.xaxis()
    line = lambda r: v(t["ambient"]) + p * (v(cool["junction_to_case"]) + v(cool["case_to_sink"]) + 6.0 * r)
    plot.reference(v(hs["device_limit"]), T("device limit", "器件上限"))
    plot.reference(v(hs["design_limit"]), T("design limit", "设计上限"))
    plot.curve([(r, line(r)) for r in (0.4, 2.2)], "s1 thick")
    plot.marker(largest, v(hs["design_limit"]), "inkf")
    plot.marker(chosen, v(t["junction"]), "s1f")
    plot.xticks([0.5, 1.0, 1.5, 2.0], ["0.5", "1.0", "1.5", "2.0 K/W"])
    fig.cursor = size("small") * 0.8
    fig.legend([("dot", "s1f", T(f"chosen: {chosen:.1f} K/W, {v(t['junction']):.1f} \u00b0C", f"选定：{chosen:.1f} K/W，{v(t['junction']):.1f} \u00b0C")),
                ("dot", "inkf", T(f"largest allowed: {largest:.2f} K/W", f"允许的最大值：{largest:.2f} K/W"))])
    note_cooling(fig, "Loss taken at 150 \u00b0C.", "损耗按 150 \u00b0C 取值。")
    return fig


def fig_interface() -> Figure:
    t, inter, cool = chain()["temperatures"], chain()["interface"], chain()["cooling"]
    p = v(chain()["loss"]["per_device"])
    sink, pad, jc = v(t["rise_sink_to_ambient"]), v(t["rise_case_to_sink"]), v(t["rise_junction_to_case"])
    grease = p * v(inter["case_to_sink_with_grease"])
    share = 100.0 * v(t["share_of_the_sink_in_the_rise"])
    fig = Figure(150, T(f"The heat sink takes {share:.0f} % of the temperature rise", f"温升的 {share:.0f}% 落在散热器上"),
                 T("Temperature rise from ambient to junction in kelvin, split by section", "从环境到结的温升按各段划分（K）"),
                 T(f"Two stacked bars. With an insulating pad the rise is {sink:.1f} kelvin across the heat sink, {pad:.1f} across the "
                   f"pad and {jc:.1f} from case to junction. With grease alone the middle part shrinks to {grease:.1f} kelvin and the "
                   f"junction is {v(inter['junction_lower_by']):.1f} kelvin cooler.",
                   f"两根堆叠条。用绝缘垫时：散热器上 {sink:.1f} K，绝缘垫上 {pad:.1f} K，壳到结 {jc:.1f} K。只涂导热硅脂时中间一段缩小到 {grease:.1f} K，"
                   f"结温降低 {v(inter['junction_lower_by']):.1f} K。"))
    scale = 414.0 / 85.0
    rows = [(T(f"insulating pad, {v(cool['case_to_sink']):.2f} K/W: {sink + pad + jc:.1f} K in all", f"绝缘垫，{v(cool['case_to_sink']):.2f} K/W：共 {sink + pad + jc:.1f} K"), pad),
            (T(f"grease only, {v(inter['case_to_sink_with_grease']):.2f} K/W: {sink + grease + jc:.1f} K in all", f"只涂硅脂，{v(inter['case_to_sink_with_grease']):.2f} K/W：共 {sink + grease + jc:.1f} K"), grease)]
    step = size("small") * 1.5 + 28.0
    for k, (label, middle) in enumerate(rows):
        y = 4.0 + k * step
        fig.text(8, y + size("small"), label, "s")
        x = 8.0
        for value, cls in ((sink, "s1f"), (middle, "s2f"), (jc, "s3f")):
            fig.fill_rect(x, y + size("small") * 1.45, value * scale, 14, cls)
            x += value * scale
    fig.cursor = size("small") * 0.3
    fig.legend([("box", "s1f", T(f"sink to ambient {sink:.1f} K", f"散热器到环境 {sink:.1f} K")), ("box", "s2f", T(f"case to sink {pad:.1f} K or {grease:.1f} K", f"壳到散热器 {pad:.1f} K 或 {grease:.1f} K")),
                ("box", "s3f", T(f"junction to case {jc:.1f} K", f"结到壳 {jc:.1f} K"))])
    note_cooling(fig)
    return fig


def fig_ambient() -> Figure:
    amb, t, cool = chain()["ambient"], chain()["temperatures"], chain()["cooling"]
    rise = v(t["junction"]) - v(t["ambient"])
    highest = v(amb["highest_ambient_for_design_limit"])
    fig = Figure(226, T(f"Every kelvin of ambient is a kelvin at the junction: the limit is reached at {highest:.1f} \u00b0C",
                        f"环境温度每升高 1 K，结温也升高 1 K：环境 {highest:.1f} \u00b0C 时到达上限"),
                 T("Junction temperature against ambient temperature, both in degrees Celsius, at rated power", "额定功率下结温随环境温度的变化（单位均为 \u00b0C）"),
                 T(f"A straight line with slope one, {rise:.1f} kelvin above the ambient temperature. At {v(t['ambient']):.0f} degrees "
                   f"ambient the junction is at {v(t['junction']):.1f} degrees. The design limit of {v(cool['junction_design_limit']):.0f} "
                   f"degrees is reached at {highest:.1f} degrees ambient.",
                   f"一条斜率为 1 的直线，比环境温度高 {rise:.1f} K。环境 {v(t['ambient']):.0f} \u00b0C 时结温为 {v(t['junction']):.1f} \u00b0C；"
                   f"环境 {highest:.1f} \u00b0C 时到达 {v(cool['junction_design_limit']):.0f} \u00b0C 的设计上限。"))
    plot = Plot(fig, 40, 8, 380, 166, (20.0, 80.0), (90.0, 170.0))
    plot.grid([100, 125, 150], ["100", "125", unit("150", "\u00b0C")], zero=False)
    plot.xaxis()
    plot.reference(v(cool["junction_design_limit"]), T("design limit", "设计上限"))
    plot.curve([(a, a + rise) for a in (20.0, 80.0)], "s1 thick")
    plot.marker(highest, v(cool["junction_design_limit"]), "inkf")
    plot.marker(v(t["ambient"]), v(t["junction"]), "s1f")
    plot.xticks([20, 40, 60, 80], ["20", "40", "60", "80 \u00b0C"])
    fig.cursor = size("small") * 0.8
    fig.legend([("dot", "s1f", T(f"design ambient {v(t['ambient']):.0f} \u00b0C: {v(t['junction']):.1f} \u00b0C", f"设计环境温度 {v(t['ambient']):.0f} \u00b0C：结温 {v(t['junction']):.1f} \u00b0C")),
                ("dot", "inkf", T(f"limit at {highest:.1f} \u00b0C ambient", f"环境 {highest:.1f} \u00b0C 时到达上限"))])
    note_cooling(fig, "Loss taken at 150 \u00b0C.", "损耗按 150 \u00b0C 取值。")
    return fig


# ----------------------------------------------------------------------------- lesson 4: transient thermal behaviour

def fig_ripple() -> Figure:
    tr, r, lp = transient()["trace"], transient()["ripple"], transient()["loss_over_the_period"]
    junction, loss = v(tr["junction"]), v(tr["loss"])
    fig = Figure(292, T(f"The loss pulses once per period and the junction follows with {v(r['peak_to_peak']):.1f} K of ripple",
                        f"损耗每个周期脉动一次，结温随之波动 {v(r['peak_to_peak']):.1f} K"),
                 T("Loss in watts (above) and junction temperature in degrees Celsius (below) over one 50 Hz period",
                   "一个 50 Hz 周期内的损耗（上，瓦）和结温（下，\u00b0C）"),
                 T(f"Two plots over one output period. Above, the loss of one position: up to {v(lp['peak']):.0f} W in the first half "
                   f"period and a hump of about 6 W in the second, {v(lp['mean']):.1f} W on average. Below, the junction temperature: it "
                   f"rises during the loss pulse to {v(r['peak']):.1f} degrees and falls back to {v(r['minimum']):.1f} degrees, "
                   f"around a mean of {v(r['mean']):.1f} degrees.",
                   f"一个输出周期内的两幅图。上图为一个位置的损耗：前半周期最高 {v(lp['peak']):.0f} W，后半周期有一个约 6 W 的小峰，平均 {v(lp['mean']):.1f} W。"
                   f"下图为结温：在损耗脉冲期间升到 {v(r['peak']):.1f} \u00b0C，随后回落到 {v(r['minimum']):.1f} \u00b0C，平均值为 {v(r['mean']):.1f} \u00b0C。"))
    top = Plot(fig, 40, 8, 380, 86, (0.0, 360.0), (0.0, 36.0))
    top.grid([10, 20, 30], ["10", "20", "30 W"])
    count = len(loss)
    top.steps([(360.0 * k / count, loss[k]) for k in range(count)] + [(360.0, loss[0])], "s2 thick")
    top.reference(v(lp["mean"]))
    low = Plot(fig, 40, 124, 380, 110, (0.0, 360.0), (117.4, 124.0))
    low.grid([118, 120, 122, 124], ["118", "120", "122", unit("124", "\u00b0C")], zero=False)
    low.xaxis()
    samples = len(junction)
    low.curve([(360.0 * k / samples, junction[k]) for k in range(samples)] + [(360.0, junction[0])], "s1 thick")
    low.reference(v(r["mean"]))
    angle_ticks(low)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T("loss of one position", "一个位置的损耗")), ("line", "s1", T("junction temperature", "结温")),
                ("dash", "sec", T(f"means: {v(lp['mean']):.1f} W, {v(r['mean']):.1f} \u00b0C", f"平均值：{v(lp['mean']):.1f} W、{v(r['mean']):.1f} \u00b0C"))])
    note_cooling(fig, "The temperature axis spans 7 K.", "温度轴的范围只有 7 K。")
    return fig


def z_device(t: float) -> float:
    return lc.foster_impedance(transient_lab.DEVICE_STAGES, t)


def z_ambient(t: float) -> float:
    return z_device(t) + lc.POSITIONS * lc.foster_impedance(((lc.R_SA, lc.TAU_SA),), t)


def fig_impedance() -> Figure:
    z10 = lc.foster_impedance(lc.FOSTER_JC, 0.01)
    fig = Figure(236, T("For a short pulse the path is far less than its resistance: thermal impedance",
                        "短脉冲“看到”的热阻远小于稳态热阻：这就是热阻抗"),
                 T("Temperature rise per watt in kelvin per watt against the time since a power step, both logarithmic, from 0.01 K/W",
                   "功率阶跃后每瓦的温升（K/W）与时间，双对数坐标，纵轴从 0.01 K/W 起"),
                 T(f"Two curves against time from a tenth of a millisecond to a thousand seconds. The impedance from junction to "
                   f"case is {z10:.2f} kelvin per watt after 10 milliseconds and settles at {lc.R_JC:.1f} after about a second. "
                   f"The impedance from junction to ambient, with all six devices loaded, keeps rising for minutes and settles at "
                   f"{lc.effective_resistance():.2f} kelvin per watt.",
                   f"0.1 ms 到 1000 s 的两条曲线。结到壳的热阻抗在 10 ms 时为 {z10:.2f} K/W，约 1 s 后稳定在 {lc.R_JC:.1f} K/W；"
                   f"六只器件同时发热时，结到环境的热阻抗要持续上升几分钟，最后稳定在 {lc.effective_resistance():.2f} K/W。"))
    plot = Plot(fig, 40, 8, 380, 176, (-4.0, 3.0), (-2.0, 1.0))
    plot.grid([-1, 0, 1], ["0.1", "1", unit("10", "K/W")], zero=False)
    plot.xaxis()
    ts = [10.0 ** (-4.0 + 7.0 * k / 280.0) for k in range(281)]
    plot.curve([(math.log10(t), math.log10(max(z_ambient(t), 0.01))) for t in ts], "s2 thick")
    plot.curve([(math.log10(t), math.log10(max(lc.foster_impedance(lc.FOSTER_JC, t), 0.01))) for t in ts], "s1 thick")
    plot.marker(-2.0, math.log10(z10), "s1f")
    plot.xticks([-4, -2, 0, 2], ["0.1 ms", "10 ms", "1 s", "100 s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("junction to case", "结到壳")), ("line", "s2", T("junction to ambient, six devices loaded", "结到环境，六只器件同时发热")),
                ("dot", "s1f", T(f"{z10:.2f} K/W after 10 ms", f"10 ms 时 {z10:.2f} K/W"))])
    note_cooling(fig)
    return fig


def fig_foster() -> Figure:
    fig = Figure(120, T("Four pairs of resistance and time constant describe the device", "四组“热阻 + 时间常数”描述器件"),
                 T("The path from junction to case as a chain; each pair settles with its own time constant",
                   "结到壳的路径画成一条链；每一组按各自的时间常数趋于稳定"),
                 T("A chain of four blocks, each a resistance with a heat capacity across it. "
                   + " ".join(f"Block {k + 1}: {r:.2f} kelvin per watt, {1e3 * tau:g} milliseconds." for k, (r, tau) in enumerate(lc.FOSTER_JC))
                   + f" The resistances add up to {lc.R_JC:.1f} kelvin per watt.",
                   "由四个环节组成的链，每个环节是一个热阻并联一个热容。"
                   + "".join(f"第 {k + 1} 个：{r:.2f} K/W、{1e3 * tau:g} ms。" for k, (r, tau) in enumerate(lc.FOSTER_JC))
                   + f"四个热阻之和为 {lc.R_JC:.1f} K/W。"))
    sch = Schematic(fig, y=30.0)
    pairs, at = [], 0.0
    sch.terminal((0, 0), sym("T", "j"), "above")
    for k, (r, tau) in enumerate(lc.FOSTER_JC):
        x = 5 + 8 * k
        resistance = sch.part("resistor", (x, 0), "left")
        capacity = sch.part("capacitor", (x, 3), "left", label=f"{r:.2f} K/W", value=f"{1e3 * tau:g} ms", label_cls="s", side="below")
        sch.wire((at, 0), resistance.pin("a"))
        sch.wire(resistance.pin("a"), capacity.pin("a"))
        sch.wire(resistance.pin("b"), capacity.pin("b"))
        pairs.append(resistance)
        at = x + 2
    sch.pitch(pairs)
    sch.wire((at, 0), sch.terminal((at + 3, 0), sym("T", "c"), "above"))
    sch.draw()
    fig.cursor = size("small") * 0.3
    fig.note(T(f"Junction at the left, case at the right. The pad follows with {lc.R_CS:.2f} K/W and {lc.TAU_CS:.0f} s, the heat sink with "
               f"{lc.R_SA:.1f} K/W and {lc.TAU_SA:.0f} s. All values assumed.",
               f"左端为结，右端为壳。其后是绝缘垫（{lc.R_CS:.2f} K/W、{lc.TAU_CS:.0f} s）和散热器（{lc.R_SA:.1f} K/W、{lc.TAU_SA:.0f} s）。数值均为假设值。"))
    return fig


@functools.lru_cache(maxsize=None)
def ripple_rows() -> tuple[tuple[float, float], ...]:
    profile = lc.loss_profile(I_PEAK, T_HOT, transient_lab.WINDOWS)
    out = []
    for k in range(40):
        f = 10.0 ** (math.log10(0.5) + (math.log10(200.0) - math.log10(0.5)) * k / 39.0)
        r = transient_lab.junction_over_period(profile, f)
        out.append((f, r["peak"] - r["minimum"]))
    return tuple(out)


def fig_ripple_frequency() -> Figure:
    rows = {v(r["output_frequency"]): v(r["peak_to_peak"]) for r in transient()["ripple"]["against_output_frequency"]}
    fig = Figure(226, T(f"The slower the output, the larger the swing: {rows[50.0]:.1f} K at 50 Hz, {rows[5.0]:.1f} K at 5 Hz",
                        f"输出频率越低，波动越大：50 Hz 时 {rows[50.0]:.1f} K，5 Hz 时 {rows[5.0]:.1f} K"),
                 T("Peak-to-peak junction temperature in kelvin against output frequency (logarithmic), same loss", "损耗相同时结温峰峰值（K）随输出频率的变化（对数坐标）"),
                 T(f"One curve that falls with rising output frequency: {rows[0.5]:.1f} kelvin at 0.5 Hz, {rows[5.0]:.1f} at 5 Hz, "
                   f"{rows[50.0]:.1f} at 50 Hz and {rows[200.0]:.1f} at 200 Hz.",
                   f"一条随输出频率升高而下降的曲线：0.5 Hz 时 {rows[0.5]:.1f} K，5 Hz 时 {rows[5.0]:.1f} K，50 Hz 时 {rows[50.0]:.1f} K，200 Hz 时 {rows[200.0]:.1f} K。"))
    plot = Plot(fig, 40, 8, 380, 166, (math.log10(0.5), math.log10(200.0)), (0.0, 18.0))
    plot.grid([5, 10, 15], ["5", "10", "15 K"], zero=False)
    plot.xaxis()
    plot.curve([(math.log10(f), ripple) for f, ripple in ripple_rows()], "s1 thick")
    plot.marker(math.log10(5.0), rows[5.0], "inkf")
    plot.marker(math.log10(50.0), rows[50.0], "s1f")
    plot.xticks([math.log10(x) for x in (0.5, 5.0, 50.0, 200.0)], ["0.5", "5", "50", "200 Hz"])
    fig.cursor = size("small") * 0.8
    fig.legend([("dot", "s1f", T(f"50 Hz: {rows[50.0]:.1f} K", f"50 Hz：{rows[50.0]:.1f} K")), ("dot", "inkf", T(f"5 Hz: {rows[5.0]:.1f} K", f"5 Hz：{rows[5.0]:.1f} K"))])
    note_cooling(fig)
    return fig


def fig_standstill() -> Figure:
    st, lp = transient()["standstill"], transient()["loss_over_the_period"]
    still = transient_lab.standstill(1.0)
    powers = transient_lab.standstill_powers(still["angle"], I_PEAK)
    names = ["a+", "a" + MINUS, "b+", "b" + MINUS, "c+", "c" + MINUS]
    fig = Figure(236, T(f"At standstill one device carries {v(st['loss_of_the_most_loaded_device']):.0f} W all the time",
                        f"零速时有一只器件一直承受 {v(st['loss_of_the_most_loaded_device']):.0f} W"),
                 T("Loss in watts of the six devices with the currents frozen at the worst angle; + upper, \u2212 lower device of a leg",
                   "电流停在最不利角度时六只器件的损耗（瓦）；+ 为桥臂上管，\u2212 为下管"),
                 T("Six bars. " + ", ".join(f"{name.replace(MINUS, ' lower').replace('+', ' upper')} {p:.1f} W" for name, p in zip(names, powers))
                   + f". The dashed line marks the mean of {v(lp['mean']):.1f} W every device loses when the output rotates. "
                   f"The hottest junction reaches {v(st['junction']):.1f} degrees Celsius.",
                   "六根柱。" + "、".join(f"{name} {p:.1f} W" for name, p in zip(names, powers))
                   + f"。虚线是正常旋转时每只器件的平均损耗 {v(lp['mean']):.1f} W。最热的结温达到 {v(st['junction']):.1f} \u00b0C。"))
    plot = Plot(fig, 40, 14, 380, 170, (0.0, 6.0), (0.0, 27.0))
    plot.grid([10, 20], ["10", "20 W"], zero=False)
    plot.xaxis()
    plot.reference(v(lp["mean"]))
    for k, p in enumerate(powers):
        plot.bar(k + 0.5, p, 30.0, "s2f" if p == max(powers) else "s1f")
        width = lib.text_width(f"{p:.1f}", "small") + units(6)
        fig.fill_rect(plot.px(k + 0.5) - width / 2, plot.py(p) - units(5) - size("small"), width, size("small") * 1.25, "white")
        plot.label(k + 0.5, p, f"{p:.1f}", "middle", dy=-units(4))
    plot.xticks([k + 0.5 for k in range(6)], names)
    fig.cursor = size("small") * 0.8
    fig.legend([("dash", "sec", T(f"rotating output: {v(lp['mean']):.1f} W each", f"正常旋转时：每只 {v(lp['mean']):.1f} W")),
                ("box", "s2f", T(f"hottest junction: {v(st['junction']):.1f} \u00b0C", f"最热的结：{v(st['junction']):.1f} \u00b0C"))])
    note_cooling(fig, "No output voltage: each device of a leg is on half of the time.", "输出电压为零：桥臂的两只器件各导通一半时间。")
    return fig


def overload_row(duration: float) -> dict:
    return {v(row["time"]): row for row in transient()["overload"]["against_duration"]}[duration]


def fig_overload(duration: float = 10.0) -> Figure:
    """Mean and peak junction temperature during the overload, read at one duration; one frame of the interactive figure."""
    o, cool, row = transient()["overload"], transient()["cooling"], overload_row(duration)
    before, extra, swing = v(o["junction_before"]), v(o["extra_loss_per_device"]), v(o["peak_above_mean_during_overload"])
    t_mean, t_peak = v(o["time_to_design_limit"]), v(o["time_until_the_peak_reaches_the_design_limit"])
    mean, peak, margin, limit = v(row["junction"]), v(row["peak"]), v(row["peak_margin_to_design_limit"]), v(cool["junction_design_limit"])
    curve = lambda t: before + extra * z_ambient(t)
    # The title states what the lesson teaches, the overload of 10 s, in every frame; the legend reads the frame's own duration.
    fig = Figure(fitted(184.0), T(f"An overload of 125 % stays below the limit for 10 s; the peak reaches it after {t_peak:.0f} s",
                                  f"125% 过载持续 10 s 仍低于上限；峰值结温在 {t_peak:.0f} s 后到达上限"),
                 T("Junction temperature in degrees Celsius against the time since the overload began (logarithmic)", "结温（\u00b0C）随过载开始后时间的变化（对数坐标）"),
                 T(f"Two curves, the mean of the junction temperature over the output period and the peak of its ripple, {swing:.1f} kelvin "
                   f"higher. The mean starts at {before:.1f} degrees, has risen by {v(o['rise_after_one_second']):.1f} kelvin after one second "
                   f"and stands at {mean:.1f} degrees after {seconds(duration)}, with the peak at {peak:.1f} degrees. "
                   f"The peak crosses the design limit of {limit:.0f} degrees after {t_peak:.0f} seconds, the mean "
                   f"after {t_mean:.0f} seconds. The mean would settle at {v(o['junction_if_it_lasted']):.1f} degrees.",
                   f"两条曲线：输出周期内结温的平均值，以及比它高 {swing:.1f} K 的波动峰值。平均值从 {before:.1f} \u00b0C 开始，1 s 后升高 "
                   f"{v(o['rise_after_one_second']):.1f} K，{duration:g} s 后为 {mean:.1f} \u00b0C，此时峰值为 {peak:.1f} \u00b0C。"
                   f"峰值在 {t_peak:.0f} s 后越过 {limit:.0f} \u00b0C 的设计上限，平均值在 {t_mean:.0f} s 后越过；"
                   f"若一直持续，平均值将稳定在 {v(o['junction_if_it_lasted']):.1f} \u00b0C。"), fixed=True)
    plot = Plot(fig, 40, 8, 380, 176, (-2.0, 3.0), (115.0, 165.0))
    plot.grid([120, 130, 140, 150, 160], ["120", "130", "140", "150", unit("160", "\u00b0C")], zero=False)
    plot.xaxis()
    plot.reference(limit, T("design limit", "设计上限"))
    ts = [10.0 ** (-2.0 + 5.0 * k / 250.0) for k in range(251)]
    dropline(plot, math.log10(duration), peak)
    plot.curve([(math.log10(t), curve(t) + swing) for t in ts if curve(t) + swing <= 165.0], "s2")
    plot.curve([(math.log10(t), curve(t)) for t in ts], "s1 thick")
    plot.marker(math.log10(t_peak), limit, "inkf")
    plot.marker(math.log10(duration), mean, "s1f")
    plot.marker(math.log10(duration), peak, "s2f")
    plot.xticks([-2, -1, 0, 1, 2], ["10 ms", "0.1 s", "1 s", "10 s", "100 s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("mean over the output period", "输出周期内的平均值")), ("line", "s2", T("peak of the ripple", "波动的峰值"))])
    fig.legend([("dot", "s1f", T(f"mean after {duration:g} s: {mean:.1f} \u00b0C", f"{duration:g} s 后平均：{mean:.1f} \u00b0C")),
                ("dot", "s2f", T(f"peak: {peak:.1f} \u00b0C, {against_limit(margin)} the limit", f"峰值：{peak:.1f} \u00b0C，比上限{against_limit(margin)}")),
                ("dot", "inkf", T(f"limit after {t_peak:.0f} s", f"{t_peak:.0f} s 后到达上限"))])
    note_cooling(fig, "Loss taken at 150 \u00b0C.", "损耗按 150 \u00b0C 取值。")
    return fig


def overload_step(duration: float) -> dict:
    o, row = transient()["overload"], overload_row(duration)
    mean, peak, margin = v(row["junction"]), v(row["peak"]), v(row["peak_margin_to_design_limit"])
    limit, t_peak = v(transient()["cooling"]["junction_design_limit"]), v(o["time_until_the_peak_reaches_the_design_limit"])
    return {
        "number": duration,
        "value": both(lambda: f"{duration:g} s"),
        "alt": both(lambda: T(f"After {seconds(duration)} of overload the mean junction temperature is {mean:.1f} degrees Celsius and the peak of its ripple "
                              f"{peak:.1f} degrees, {abs(margin):.1f} kelvin {'below' if margin >= 0.0 else 'above'} the design limit of {limit:.0f} degrees. "
                              f"The peak reaches the limit after {t_peak:.0f} seconds.",
                              f"过载 {duration:g} s 后，结温的平均值为 {mean:.1f} \u00b0C，波动峰值为 {peak:.1f} \u00b0C，"
                              f"比 {limit:.0f} \u00b0C 的设计上限{'低' if margin >= 0.0 else '高'} {abs(margin):.1f} K。峰值在 {t_peak:.0f} s 后到达上限。")),
        "readouts": [
            {"label": both(lambda: T("Mean junction temperature", "结温平均值")), "value": both(lambda: f"{mean:.1f} \u00b0C")},
            {"label": both(lambda: T("Peak of the ripple", "波动峰值")), "value": both(lambda: f"{peak:.1f} \u00b0C")},
            {"label": both(lambda: T("Peak against the design limit", "峰值相对设计上限")), "value": both(lambda: against_limit(margin))},
        ],
    }


# ----------------------------------------------------------------------------- lesson 5: electro-thermal loop

R_EFF = lc.effective_resistance()


def fig_intersection() -> Figure:
    loop = electro()["loop"]
    t_j, p = v(loop["junction_temperature"]), v(loop["loss_per_device"])
    fig = Figure(236, T(f"The operating point is where loss and cooling agree: {t_j:.1f} \u00b0C and {p:.2f} W",
                        f"工作点就是损耗与散热一致的地方：{t_j:.1f} \u00b0C、{p:.2f} W"),
                 T("Power in watts against junction temperature in degrees Celsius, one device at rated current", "一只器件在额定电流下的功率（瓦）与结温（\u00b0C）"),
                 T(f"Two lines. The loss of the device rises gently with junction temperature, from {electro_lab.loss(I_PEAK, 40.0):.1f} W "
                   f"at 40 degrees to {electro_lab.loss(I_PEAK, 175.0):.1f} W at 175 degrees. The heat the cooling path removes rises "
                   f"steeply, from zero at the ambient temperature of 40 degrees. They cross at {t_j:.1f} degrees and {p:.2f} W.",
                   f"两条线。器件损耗随结温缓慢上升，从 40 \u00b0C 时的 {electro_lab.loss(I_PEAK, 40.0):.1f} W 到 175 \u00b0C 时的 {electro_lab.loss(I_PEAK, 175.0):.1f} W；"
                   f"散热路径带走的功率则从环境温度 40 \u00b0C 处的零开始迅速上升。两者相交于 {t_j:.1f} \u00b0C、{p:.2f} W。"))
    plot = Plot(fig, 40, 8, 380, 176, (40.0, 175.0), (0.0, 18.0))
    plot.grid([5, 10, 15], ["5", "10", "15 W"], zero=False)
    plot.xaxis()
    temps = [40.0 + 2.5 * k for k in range(55)]
    plot.curve([(t, (t - lc.T_AMBIENT) / R_EFF) for t in temps], "s1 thick")
    plot.curve([(t, electro_lab.loss(I_PEAK, t)) for t in temps], "s2 thick")
    plot.marker(t_j, p, "inkf")
    plot.xticks([40, 75, 110, 145, 175], ["40", "75", "110", "145", "175 \u00b0C"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T("loss of the device", "器件的损耗")), ("line", "s1", T("heat removed by the cooling path", "散热路径带走的功率")),
                ("dot", "inkf", T("operating point", "工作点"))])
    note_cooling(fig)
    return fig


def fig_loop() -> Figure:
    loop = electro()["loop"]
    fig = Figure(110, T("Loss sets the temperature, and the temperature sets the loss", "损耗决定温度，温度又决定损耗"),
                 T("The electro-thermal loop of one device at rated current", "一只器件在额定电流下的电热回路"),
                 T(f"Two boxes in a ring. The loss model turns current and junction temperature into a loss of {v(loop['loss_per_device']):.2f} W. "
                   f"The thermal network turns the loss into a junction temperature of {v(loop['junction_temperature']):.1f} degrees "
                   f"Celsius, which goes back into the loss model. The loop gain is {v(loop['loop_gain']):.2f}.",
                   f"两个方框首尾相接。损耗模型把电流和结温变成 {v(loop['loss_per_device']):.2f} W 的损耗；热网络把损耗变成 {v(loop['junction_temperature']):.1f} \u00b0C 的结温，"
                   f"结温又回到损耗模型。环路增益为 {v(loop['loop_gain']):.2f}。"))
    bd = BlockDiagram(fig, y=34.0, ring=True)
    model = bd.block(T("loss model", "损耗模型"), T("temperature \u2192 loss", "温度 → 损耗"))
    bd.signal(T(f"loss {v(loop['loss_per_device']):.2f} W", f"损耗 {v(loop['loss_per_device']):.2f} W"))
    bd.block(T("thermal network", "热网络"), T("loss \u2192 temperature", "损耗 → 温度"))
    bd.feedback(to=model, label=T(f"junction temperature {v(loop['junction_temperature']):.1f} \u00b0C", f"结温 {v(loop['junction_temperature']):.1f} \u00b0C"))
    bd.draw()
    fig.cursor = size("small") * 0.3
    note_cooling(fig, f"Loop gain {v(loop['loop_gain']):.2f}: one kelvin more raises the loss enough for {v(loop['loop_gain']):.2f} K more.",
                 f"环路增益 {v(loop['loop_gain']):.2f}：结温每升高 1 K，增加的损耗会再带来 {v(loop['loop_gain']):.2f} K。")
    return fig


def iteration_row(r_sa: float) -> dict:
    return {v(row["sink_to_ambient"]): row for row in electro()["against_sink_resistance"]}[r_sa]


ITERATION_SCALE = (30.0, 210.0)   # degC: holds the settled temperature of every heat sink of the sweep that settles


def fig_iteration(r_sa: float = lc.R_SA) -> Figure:
    """The first passes of the iteration with one heat sink; one frame of the interactive figure.

    With the last heat sink of the sweep the lab finds no temperature at which the loop settles: that frame says so in
    words and shows no settled value, because there is none. Its line leaves the scale, which is kept for the
    approach of the runs that settle; it is cut at the top of the plot and no pass beyond it is drawn."""
    row, cool = iteration_row(r_sa), electro()["cooling"]
    shown, device, top = v(row["iterates"]), v(cool["junction_device_limit"]), ITERATION_SCALE[1]
    inside = shown[:next((k for k, t in enumerate(shown) if t > top), len(shown))]      # the passes before the line leaves the scale
    if row["settles"]:
        final, passes, gain = v(row["junction_temperature"]), row["iterations_to_within_one_kelvin"], v(row["loop_gain"])
        title = T(f"{passes} pass{' round the loop brings' if passes == 1 else 'es round the loop bring'} the temperature within one kelvin",
                  f"绕回路 {passes} 圈，温度就收敛到 1 K 以内")
        desc = T("Dots joined by a line: " + ", ".join(f"{t:.1f}" for t in shown) + f" degrees Celsius. The values close in on {final:.1f} degrees.",
                 "用线连起来的点：" + "、".join(f"{t:.1f}" for t in shown) + f" \u00b0C，逐步逼近 {final:.1f} \u00b0C。")
    else:
        title = T("With this heat sink the temperature never settles: it runs away", "用这个散热器，温度永远不会稳定：热失控")
        desc = T("Dots joined by a line: " + ", ".join(f"{t:.1f}" for t in inside) + f" degrees Celsius. Then the line leaves the scale at {top:.0f} degrees, "
                 "where an arrow ends it. The values close in on no temperature: every pass adds to the last.",
                 "用线连起来的点：" + "、".join(f"{t:.1f}" for t in inside) + f" \u00b0C。随后曲线在 {top:.0f} \u00b0C 处超出刻度，以箭头结束。"
                 "这些数值不向任何温度收敛：每一圈都比上一圈更高。")
    fig = Figure(fitted(204.0), title,
                 T("Junction temperature in degrees Celsius after each pass, starting from the ambient temperature", "从环境温度出发，每一圈之后的结温（\u00b0C）"),
                 desc, fixed=True)
    plot = Plot(fig, 40, 8, 380, 196, (-0.3, electro_lab.PASSES + 0.3), ITERATION_SCALE)
    plot.grid([50, 100, 150, 200], ["50", "100", "150", unit("200", "\u00b0C")], zero=False)
    plot.xaxis()
    fig.line(plot.x, plot.py(device), plot.x + plot.w, plot.py(device), "ink dash")
    if row["settles"]:
        plot.reference(final)
    plot.curve(list(enumerate(inside)), "s1")
    if len(inside) < len(shown):      # the line leaves the scale: an arrow to the point of the top edge where it does, and the words
        k = len(inside) - 1
        x = k + (top - shown[k]) / (shown[k + 1] - shown[k])
        fig.arrow(plot.px(k), plot.py(shown[k]), plot.px(x), plot.py(top), "s1", "s1f")
        fig.text(plot.px(x) + units(8), plot.py(top) + size("small"), T("leaves the scale", "超出刻度"), "s")
    for k, t in enumerate(inside):
        plot.marker(k, t, "s1f")
    plot.xticks(list(range(electro_lab.PASSES + 1)), [str(k) for k in range(electro_lab.PASSES + 1)])
    fig.cursor = size("small") * 0.8
    fig.legend([("dash", "sec", T(f"settles at {final:.1f} \u00b0C", f"稳定在 {final:.1f} \u00b0C")) if row["settles"]
                else ("line", "s1", T("does not settle: it runs away", "不会稳定：温度一直上升"))])
    fig.legend([("dash", "ink", T(f"device limit {device:.0f} \u00b0C: beyond it the model is only a sketch", f"器件上限 {device:.0f} \u00b0C：超过它，模型只能示意"))])
    fig.note(T(f"Heat sink of {r_sa:.1f} K/W: " + (f"loop gain {gain:.2f}." if row["settles"] else "no operating point."),
               f"散热器 {r_sa:.1f} K/W：" + (f"环路增益 {gain:.2f}。" if row["settles"] else "没有工作点。")))
    if len(inside) >= 5:
        fig.note(T("Model result. Passes 0 to 4: " + ", ".join(f"{t:.1f}" for t in shown[:5]) + " \u00b0C.",
                   "模型计算结果。第 0～4 圈依次为 " + "、".join(f"{t:.1f}" for t in shown[:5]) + " \u00b0C。"))
    else:      # the frame prints no pass that it does not draw; the lab prints them all
        last = len(inside) - 1
        fig.note(T(f"Model result. Passes 0 to {last}: " + ", ".join(f"{t:.1f}" for t in inside) + " \u00b0C; the next ones lie beyond the scale.",
                   f"模型计算结果。第 0～{last} 圈依次为 " + "、".join(f"{t:.1f}" for t in inside) + " \u00b0C；之后各圈都超出刻度。"))
    return fig


def iteration_step(r_sa: float) -> dict:
    row, device = iteration_row(r_sa), v(electro()["cooling"]["junction_device_limit"])
    shown = v(row["iterates"])
    if not row["settles"]:
        return {
            "number": r_sa,
            "value": both(lambda: f"{r_sa:.1f} K/W"),
            "alt": both(lambda: T(f"With a heat sink of {r_sa:.1f} K/W the iteration does not settle. After the first pass the junction is at {shown[1]:.1f} "
                                  f"degrees Celsius, above the device limit of {device:.0f} degrees; then the line leaves the scale. "
                                  "No operating point is left: thermal runaway.",
                                  f"散热器热阻 {r_sa:.1f} K/W 时迭代不会稳定。第 1 圈之后结温为 {shown[1]:.1f} \u00b0C，已高于 {device:.0f} \u00b0C 的器件上限；"
                                  "随后曲线超出刻度。已经没有工作点：这就是热失控。")),
            "readouts": [
                {"label": both(lambda: T("Junction temperature", "结温")), "value": both(lambda: T("does not settle", "不会稳定"))},
                {"label": both(lambda: T("Within one kelvin after", "收敛到 1 K 以内需要")), "value": both(lambda: T("never", "永远不会"))},
                {"label": both(lambda: T("Loop gain", "环路增益")), "value": both(lambda: T("no operating point", "没有工作点"))},
            ],
        }
    final, passes, gain = v(row["junction_temperature"]), row["iterations_to_within_one_kelvin"], v(row["loop_gain"])
    beyond = row["outside_the_fitted_range"]
    return {
        "number": r_sa,
        "value": both(lambda: f"{r_sa:.1f} K/W"),
        "alt": both(lambda: T(f"With a heat sink of {r_sa:.1f} K/W the junction temperature settles at {final:.1f} degrees Celsius. It is within one kelvin "
                              f"of that after {passes} pass{'' if passes == 1 else 'es'}; the loop gain is {gain:.2f}."
                              + (f" That is above the device limit of {device:.0f} degrees, where the model is only a sketch." if beyond else ""),
                              f"散热器热阻 {r_sa:.1f} K/W 时，结温稳定在 {final:.1f} \u00b0C，绕回路 {passes} 圈后进入 1 K 以内，环路增益为 {gain:.2f}。"
                              + (f"这已高于 {device:.0f} \u00b0C 的器件上限，模型在那里只能示意。" if beyond else ""))),
        "readouts": [
            {"label": both(lambda: T("Junction temperature", "结温")), "value": both(lambda: T(f"settles at {final:.1f} \u00b0C", f"稳定在 {final:.1f} \u00b0C"))},
            {"label": both(lambda: T("Within one kelvin after", "收敛到 1 K 以内需要")), "value": both(lambda: T(f"{passes} pass{'' if passes == 1 else 'es'}", f"{passes} 圈"))},
            {"label": both(lambda: T("Loop gain", "环路增益")), "value": both(lambda: f"{gain:.2f}")},
        ],
    }


def fig_pessimism() -> Figure:
    a = electro()["against_fixed_loss"]
    cold, closed, hot = v(a["junction_with_loss_at_25C"]), v(a["junction_with_the_loop_closed"]), v(a["junction_with_that_loss"])
    short = lib.EDITION == "narrow"  # a line of a phone's text holds fewer words
    rows = [(cold, "secf", T(f"loss at 25 \u00b0C: {cold:.1f} \u00b0C, about {closed - cold:.0f} K too low" if short else
                             f"loss taken at 25 \u00b0C: {cold:.1f} \u00b0C, too low by about {closed - cold:.0f} K", f"损耗按 25 \u00b0C 取值：{cold:.1f} \u00b0C，偏低约 {closed - cold:.0f} K")),
            (closed, "s1f", T(f"loop closed: {closed:.1f} \u00b0C", f"闭合回路：{closed:.1f} \u00b0C")),
            (hot, "secf", T(f"loss at 150 \u00b0C: {hot:.1f} \u00b0C, {hot - closed:.1f} K too high" if short else
                            f"loss taken at 150 \u00b0C: {hot:.1f} \u00b0C, too high by {hot - closed:.1f} K", f"损耗按 150 \u00b0C 取值：{hot:.1f} \u00b0C，偏高 {hot - closed:.1f} K"))]
    fig = Figure(180, T(f"A fixed hot loss is safe but {v(a['pessimism']):.1f} K too pessimistic", f"按热态取固定损耗偏于安全，但结温高估 {v(a['pessimism']):.1f} K"),
                 T("Junction temperature computed three ways, at rated power", "用三种算法得到的结温，额定功率"),
                 T(f"Three horizontal bars. With the loss taken at 25 degrees the junction comes out at {cold:.1f} degrees Celsius. "
                   f"With the loop closed it is {closed:.1f} degrees. With the loss taken at 150 degrees it is {hot:.1f} degrees.",
                   f"三根水平条。损耗按 25 \u00b0C 取值时结温算得 {cold:.1f} \u00b0C；闭合回路时为 {closed:.1f} \u00b0C；损耗按 150 \u00b0C 取值时为 {hot:.1f} \u00b0C。"))
    bars(fig, rows, 420.0 / 130.0)
    fig.cursor = size("small") * 0.3
    note_cooling(fig)
    return fig


def fig_runaway() -> Figure:
    other = electro()["runaway"]["other_device"]
    last = v(other["load_beyond_which_no_operating_point_exists"])
    steep = electro_lab.STEEP
    loads = ((1.0, "s3", T("100 % load", "100% 负载")), (last, "s2", T(f"{100 * last:.0f} % load: the lines only touch", f"{100 * last:.0f}% 负载：两线只是相切")),
             (1.25, "s4", T("125 % load: no operating point", "125% 负载：没有工作点")))
    fig = Figure(246, T("If the loss rises faster than the cooling, no operating point is left", "如果损耗比散热升得更快，就不再有工作点"),
                 T("Power in watts against junction temperature, for a device whose on-resistance doubles by 150 \u00b0C", "功率（瓦）与结温；器件的导通电阻到 150 \u00b0C 时翻倍"),
                 T(f"The straight line of the cooling path and three loss curves that bend upwards. At 100 percent load the loss curve "
                   f"crosses the cooling line at {electro_lab.solve(1.0, lc.R_SA, lc.T_AMBIENT, steep)['t_j']:.0f} degrees Celsius. At "
                   f"{100 * last:.0f} percent load it only touches the line, far above the device limit of 175 degrees. At 125 "
                   "percent load it lies above the line everywhere: the temperature would keep rising.",
                   f"散热路径的直线和三条向上弯的损耗曲线。100% 负载时损耗曲线与散热直线相交于 {electro_lab.solve(1.0, lc.R_SA, lc.T_AMBIENT, steep)['t_j']:.0f} \u00b0C；"
                   f"{100 * last:.0f}% 负载时两者只是相切，切点远高于 175 \u00b0C 的器件上限；125% 负载时损耗曲线处处在直线之上，温度会一直上升。"))
    plot = Plot(fig, 40, 8, 380, 176, (40.0, 340.0), (0.0, 44.0))
    plot.grid([10, 20, 30, 40], ["10", "20", "30", "40 W"], zero=False)
    plot.xaxis()
    fig.line(plot.px(lc.MOSFET.t_j_max), plot.y, plot.px(lc.MOSFET.t_j_max), plot.y + plot.h, "sec dash")
    temps = [40.0 + 5.0 * k for k in range(61)]
    plot.curve([(t, (t - lc.T_AMBIENT) / R_EFF) for t in temps if (t - lc.T_AMBIENT) / R_EFF <= 44.0], "s1 thick")
    entries = [("line", "s1", T("cooling path", "散热路径"))]
    for load, cls, name in loads:
        plot.curve([(t, electro_lab.loss(lc.peak_current(load), t, steep)) for t in temps if electro_lab.loss(lc.peak_current(load), t, steep) <= 44.0], cls)
        entries.append(("line", cls, name))
    entries.append(("dash", "sec", T("device limit 175 \u00b0C: beyond it the model is only a sketch", "器件上限 175 \u00b0C：超过它，模型只能示意")))
    plot.xticks([40, 100, 175, 250, 340], ["40", "100", "175", "250", "340 \u00b0C"])
    fig.cursor = size("small") * 0.8
    fig.legend(entries)
    return fig


def closed_loop_curve(device) -> list[tuple[float, float]]:
    out = []
    for k in range(0, 96):
        load = 0.6 + 0.01 * k
        point = electro_lab.solve(load, lc.R_SA, lc.T_AMBIENT, device)
        if not point["exists"]:
            break
        out.append((load, point["t_j"]))
    return out


def clip_top(points: list[tuple[float, float]], top: float) -> list[tuple[float, float]]:
    out = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if y0 > top:
            break
        out.append((x0, y0))
        if y1 > top:
            out.append((x0 + (x1 - x0) * (top - y0) / (y1 - y0), top))
            return out
    if points and points[-1][1] <= top:
        out.append(points[-1])
    return out


def fig_limits() -> Figure:
    run, cool = electro()["runaway"], electro()["cooling"]
    this, other = run["this_device"], run["other_device"]
    fig = Figure(246, T(f"The temperature rises faster than the load: the limit is met at {100 * v(this['load_at_design_limit']):.0f} %",
                        f"结温比负载升得更快：{100 * v(this['load_at_design_limit']):.0f}% 负载时到达上限"),
                 T("Junction temperature in degrees Celsius against load, loop closed, for two devices on the same cooling path",
                   "闭合回路时的结温（\u00b0C）与负载率，两种器件用同一散热路径"),
                 T(f"Two curves that bend upwards. The representative device reaches the design limit of 150 degrees at "
                   f"{100 * v(this['load_at_design_limit']):.0f} percent load and the device limit of 175 degrees at {100 * v(this['load_at_device_limit']):.0f} "
                   f"percent. The device with the steeper on-resistance reaches them at {100 * v(other['load_at_design_limit']):.0f} and "
                   f"{100 * v(other['load_at_device_limit']):.0f} percent, and has no operating point beyond {100 * v(other['load_beyond_which_no_operating_point_exists']):.0f} percent.",
                   f"两条向上弯的曲线。代表性器件在 {100 * v(this['load_at_design_limit']):.0f}% 负载时到达 150 \u00b0C 的设计上限，"
                   f"在 {100 * v(this['load_at_device_limit']):.0f}% 时到达 175 \u00b0C 的器件上限。导通电阻随温度上升更陡的器件分别在 "
                   f"{100 * v(other['load_at_design_limit']):.0f}% 和 {100 * v(other['load_at_device_limit']):.0f}% 到达，"
                   f"超过 {100 * v(other['load_beyond_which_no_operating_point_exists']):.0f}% 就没有工作点。"))
    plot = Plot(fig, 40, 8, 380, 176, (0.6, 1.4), (60.0, 200.0))
    plot.grid([75, 100, 125, 150, 175, 200], ["75", "100", "125", "150", "175", unit("200", "\u00b0C")], zero=False)
    plot.xaxis()
    plot.reference(v(cool["junction_device_limit"]), T("device limit", "器件上限"))
    plot.reference(v(cool["junction_design_limit"]), T("design limit", "设计上限"))
    plot.curve(clip_top(closed_loop_curve(electro_lab.STEEP), 200.0), "s2 thick")
    plot.curve(clip_top(closed_loop_curve(lc.MOSFET), 200.0), "s1 thick")
    plot.marker(v(other["load_at_design_limit"]), v(cool["junction_design_limit"]), "s2f")
    plot.marker(v(this["load_at_design_limit"]), v(cool["junction_design_limit"]), "s1f")
    plot.xticks([0.6, 0.8, 1.0, 1.2, 1.4], ["60", "80", "100", "120", "140 %"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"representative device: 150 \u00b0C at {100 * v(this['load_at_design_limit']):.0f} % load", f"代表性器件：{100 * v(this['load_at_design_limit']):.0f}% 负载时 150 \u00b0C")),
                ("line", "s2", T(f"steeper on-resistance: 150 \u00b0C at {100 * v(other['load_at_design_limit']):.0f} % load", f"温度系数更大的器件：{100 * v(other['load_at_design_limit']):.0f}% 负载时 150 \u00b0C"))])
    note_cooling(fig, "Above 125 % load the loss model was not checked.", "125% 负载以上，损耗模型未经核对。")
    return fig


FIGURES = {
    "t1-loss-over-period": fig_loss_over_period,
    "t1-conduction": fig_conduction,
    "t1-energy-fit": fig_energy_fit,
    "t1-averaging": fig_averaging,
    "t1-temperature": fig_loss_temperature,
    "t1-frequency": fig_loss_frequency,
    "t2-budget": fig_budget,
    "t2-three-kinds": fig_three_kinds,
    "t2-efficiency-curve": fig_efficiency_curve,
    "t2-peak-condition": fig_peak_condition,
    "t2-weighted": fig_weighted,
    "t2-variants": fig_variants,
    "t3-ladder": fig_ladder,
    "t3-analogy": fig_analogy,
    "t3-shared-sink": fig_shared_sink,
    "t3-sink-selection": fig_sink_selection,
    "t3-interface": fig_interface,
    "t3-ambient": fig_ambient,
    "t4-ripple": fig_ripple,
    "t4-impedance": fig_impedance,
    "t4-foster": fig_foster,
    "t4-ripple-frequency": fig_ripple_frequency,
    "t4-standstill": fig_standstill,
    "t4-overload": fig_overload,
    "t5-intersection": fig_intersection,
    "t5-loop": fig_loop,
    "t5-iteration": fig_iteration,
    "t5-pessimism": fig_pessimism,
    "t5-runaway": fig_runaway,
    "t5-limits": fig_limits,
}


def set_language(code: str) -> str:
    """Set the language the figures are drawn in; returns the one it was."""
    global LANG
    kept, LANG = LANG, code
    return kept


def both(function) -> dict[str, str]:
    """The value a function returns in each language, for the texts of a manifest."""
    return interactive.both(function, set_language)


def render_all(draw) -> dict[str, str]:
    return interactive.render_all(draw, set_language)


# The figures that can be stepped through on the website: name -> parameter, steps, default, frame and describe
# (scripts/interactive_figures.py, outputs). The plain figure is the frame of the default step.
INTERACTIVE: dict[str, dict] = {
    "t1-frequency": {
        "parameter": {"id": "switching-frequency", "kind": "range", "label": lambda: T("Switching frequency", "开关频率")},
        "steps": position_lab.FREQUENCY_STEPS, "default": lc.F_SW, "frame": fig_loss_frequency, "describe": frequency_step,
    },
    "t2-efficiency-curve": {
        "parameter": {"id": "load", "kind": "range", "label": lambda: T("Load", "负载率")},
        "steps": budget_lab.LOAD_STEPS, "default": 1.0, "frame": fig_efficiency_curve, "describe": load_step,
    },
    "t3-ladder": {
        "parameter": {"id": "sink-resistance", "kind": "range", "label": lambda: T("Thermal resistance of the heat sink", "散热器热阻")},
        "steps": chain_lab.SINK_STEPS, "default": lc.R_SA, "frame": fig_ladder, "describe": ladder_step,
    },
    "t4-overload": {
        "parameter": {"id": "overload-duration", "kind": "range", "label": lambda: T("Duration of the overload", "过载持续时间")},
        "steps": transient_lab.OVERLOAD_TIMES, "default": 10.0, "frame": fig_overload, "describe": overload_step,
    },
    "t5-iteration": {
        "parameter": {"id": "sink-resistance", "kind": "range", "label": lambda: T("Thermal resistance of the heat sink", "散热器热阻")},
        "steps": electro_lab.SINK_STEPS, "default": lc.R_SA, "frame": fig_iteration, "describe": iteration_step,
    },
}


def build() -> dict[str, str]:
    """Every file of the folder, in both languages and both editions: relative path -> text (figures, frames, manifests)."""
    global LANG
    outputs = {}
    for language, suffix in (("en", ""), ("zh-CN", ".zh-CN")):
        LANG = language
        for edition, tail in (("wide", ""), ("narrow", ".narrow")):
            lib.set_edition(edition)
            for name, function in FIGURES.items():
                outputs[f"{OUT}/{name}{suffix}{tail}.svg"] = function().render()
    LANG = "en"
    lib.set_edition("wide")
    for name, spec in INTERACTIVE.items():
        outputs.update(interactive.outputs(OUT, name, spec, render_all, both))
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="fail if a committed figure differs from the drawing code")
    args = parser.parse_args()
    outputs = build()
    stale = []
    for relative, text in outputs.items():
        target = ROOT / relative
        if args.check:
            if not target.exists() or target.read_text(encoding="utf-8") != text:
                stale.append(relative)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8", newline="\n")
    expected = {Path(r).name for r in outputs}
    extra = sorted(p.name for p in (ROOT / OUT).glob("*") if p.is_file() and p.name not in expected)
    if args.check and (stale or extra):
        parser.error(f"Stale or unexpected figures: {', '.join(stale + extra)}; run python scripts/build_loss_figures.py")
    print(f"{sum(1 for r in outputs if r.endswith('.svg'))} figures and {len(INTERACTIVE)} manifests in {OUT}")


if __name__ == "__main__":
    main()
