"""Figures of the lesson capacitors-in-power-converters, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools
import math

import capacitor_selection as cap_lab  # noqa: E402
from figure_tools import Figure, Plot, size, units, T, both, v, num, unit, MINUS, MU, OMEGA
from _dcdc import corners

OUT = "assets/power-electronics/dc-dc-steady-state"
PREFIX = "k1-"


@functools.lru_cache(maxsize=None)
def cap() -> dict:
    return cap_lab.analyse()


def log_ticks(plot: Plot, decades, labels) -> None:
    for d in decades:
        plot.fig.line(plot.px(d), plot.y, plot.px(d), plot.y + plot.h, "grid thin")
    plot.xticks(decades, labels)


def fig_cap_impedance() -> Figure:
    c = cap()
    z = c["impedance"]
    f_sw, z_sw = v(c["inputs"]["switching_frequency"]), v(z["at_switching_frequency"])
    fig = Figure(226, T("A real capacitor is a capacitance only at low frequency; at the switching frequency it is mostly a resistor",
                        "实际电容只在低频时才是电容；到了开关频率，它基本上是一只电阻"),
                 T(f"Magnitude of the impedance against frequency, both on logarithmic scales; {1e6 * v(c['inputs']['capacitance']):.0f} {MU}F with "
                   f"{1e3 * v(c['inputs']['esr']):.0f} m{OMEGA} and {1e9 * v(c['inputs']['esl']):.0f} nH in series, assumed",
                   f"阻抗的模随频率的变化，双对数坐标；{1e6 * v(c['inputs']['capacitance']):.0f} {MU}F，串联 "
                   f"{1e3 * v(c['inputs']['esr']):.0f} m{OMEGA} 和 {1e9 * v(c['inputs']['esl']):.0f} nH，均为假设值"),
                 T(f"A curve shaped like a wide, flat-bottomed V on logarithmic axes from 100 Hz to 10 MHz. At the left it falls along a "
                   f"dashed straight line, the impedance of the capacitance alone. From about {v(z['capacitance_rules_below']) / 1e3:.0f} kHz it "
                   f"flattens at the series resistance. Above about 1 MHz it rises again with the series inductance. A marked point at "
                   f"{f_sw / 1e3:.0f} kHz lies on the flat part, at {1e3 * z_sw:.0f} milliohms.",
                   f"双对数坐标上从 100 Hz 到 10 MHz 的一条宽而平底的 V 形曲线。左边沿着一条虚直线下降，那是单独电容的阻抗。"
                   f"大约从 {v(z['capacitance_rules_below']) / 1e3:.0f} kHz 起，曲线在串联电阻的数值上变平。约 1 MHz 以上，"
                   f"它又随串联电感上升。{f_sw / 1e3:.0f} kHz 处的标记点落在平坦段上，阻抗为 {1e3 * z_sw:.0f} 毫欧。"))
    plot = Plot(fig, 40, 10, 380, 176, (2.0, 7.0), (-2.2, 1.4))
    for level, label in ((-2.0, "0.01"), (-1.0, "0.1"), (0.0, "1"), (1.0, unit("10", OMEGA))):
        plot.fig.line(plot.x, plot.py(level), plot.x + plot.w, plot.py(level), "grid thin")
        plot.fig.text(plot.x - units(6), plot.py(level) + size("small") * 0.35, label, "s secf num", "end")
    log_ticks(plot, [2, 3, 4, 5, 6, 7], ["100 Hz", "1 k", "10 k", "100 k", "1 M", "10 M"])
    plot.curve([(math.log10(v(r["frequency"])), math.log10(v(r["capacitance_alone"]))) for r in z["curve"] if v(r["capacitance_alone"]) >= 0.01], "sec dash")
    plot.curve([(math.log10(v(r["frequency"])), math.log10(v(r["magnitude"]))) for r in z["curve"]], "s1 thick")
    plot.marker(math.log10(f_sw), math.log10(z_sw), "s2f")
    plot.label(math.log10(f_sw), math.log10(z_sw), T(f"{f_sw / 1e3:.0f} kHz: {1e3 * z_sw:.0f} m{OMEGA}", f"{f_sw / 1e3:.0f} kHz：{1e3 * z_sw:.0f} m{OMEGA}"), "middle", dx=14, dy=-16)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("the real capacitor", "实际电容")), ("dash", "sec", T("its capacitance alone", "只有电容时")),
                ("dot", "s2f", T("switching frequency", "开关频率"))])
    return fig


def esr_row(esr: float) -> dict:
    return next(r for r in cap()["against_esr"] if abs(v(r["esr"]) - esr) < 1e-12)


def fig_cap_ripple(esr: float = 0.06) -> Figure:
    c, row = cap(), esr_row(esr)
    out = cap_lab.output_ripple(v(cap_lab.switching_cell.analyse(simulate=False)["inputs"]["duty"]), v(c["output_capacitor"]["current_peak_to_peak"]),
                                1.0 / v(c["inputs"]["switching_frequency"]), v(c["inputs"]["capacitance"]), esr)
    s = size("small")
    fig = Figure(s * 3.4 + 170.0 + s * 3.6,
                 T("The ripple voltage has two parts: one from the charge and one from the series resistance",
                   "纹波电压由两部分组成：一部分来自电荷，一部分来自串联电阻"),
                 T(f"Output capacitor of the cell over two periods of 10 {MU}s: voltage of the charge, of the series resistance, and their sum",
                   f"开关单元的输出电容，两个 10 {MU}s 周期：电荷引起的电压、串联电阻上的电压以及两者之和"),
                 T("Three curves over two periods, in millivolts about the mean. The voltage of the charge alone is a smooth wave of "
                   "5 millivolts from bottom to top. The voltage across the series resistance is a triangle, a copy of the ripple "
                   "current; its size grows with the resistance. Their sum, drawn thick, is what is measured at the terminals.",
                   "两个周期内的三条曲线，单位为毫伏，以平均值为零点。仅电荷部分引起的电压是一条平滑的波形，峰峰值 5 毫伏。"
                   "串联电阻上的电压是三角波，形状与纹波电流相同，大小随电阻增大。粗线是两者之和，也就是在电容端子上测到的电压。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 170, (0.0, 20.0), (-24.0, 24.0))
    plot.grid([-20.0, -10.0, 10.0, 20.0], [f"{MINUS}20", f"{MINUS}10", "10", unit("20", "mV")])
    two = [(10.0 * (k + x), 1e3 * vc, 1e3 * ve, 1e3 * vt) for k in range(2) for x, _, vc, ve, vt in out["samples"][::4]]
    plot.curve([(x, a) for x, a, _, _ in two], "s3")
    plot.curve([(x, b) for x, _, b, _ in two], "s2")
    plot.curve([(x, t) for x, _, _, t in two], "s1 thick")
    plot.xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", f"20 {MU}s"])
    fig.text(6.0, s * 1.0, T(f"series resistance {1e3 * esr:.0f} m{OMEGA}: ripple {1e3 * v(row['ripple_voltage']):.1f} mV",
                             f"串联电阻 {1e3 * esr:.0f} m{OMEGA}：纹波电压 {1e3 * v(row['ripple_voltage']):.1f} mV"), "s")
    fig.text(6.0, s * 2.4, T(f"charge alone {1e3 * v(row['ripple_of_the_charge_alone']):.1f} mV, resistance alone {1e3 * v(row['ripple_of_the_esr_alone']):.1f} mV",
                             f"仅电荷部分 {1e3 * v(row['ripple_of_the_charge_alone']):.1f} mV，仅电阻部分 {1e3 * v(row['ripple_of_the_esr_alone']):.1f} mV"), "s secf")
    fig.cursor = s * 1.4
    fig.legend([("line", "s1", T("ripple voltage", "纹波电压")), ("line", "s3", T("charge alone", "仅电荷部分")), ("line", "s2", T("resistance alone", "仅电阻部分"))])
    return fig


def cap_ripple_step(esr: float) -> dict:
    row = esr_row(esr)
    charge, part, total = (1e3 * v(row[k]) for k in ("ripple_of_the_charge_alone", "ripple_of_the_esr_alone", "ripple_voltage"))
    return {
        "number": esr,
        "value": both(lambda: f"{1e3 * esr:.0f} m{OMEGA}"),
        "alt": both(lambda: T(f"Series resistance {1e3 * esr:.0f} milliohms: the charge alone gives {charge:.1f} mV, the resistance alone {part:.1f} mV, "
                              f"and the ripple voltage at the terminals is {total:.1f} mV peak to peak.",
                              f"串联电阻 {1e3 * esr:.0f} 毫欧：仅电荷部分引起 {charge:.1f} mV，仅电阻部分引起 {part:.1f} mV，端子上的纹波电压峰峰值为 {total:.1f} mV。")),
        "readouts": [
            {"label": both(lambda: T("Charge alone", "仅电荷部分")), "value": both(lambda: f"{charge:.1f} mV")},
            {"label": both(lambda: T("Resistance alone", "仅电阻部分")), "value": both(lambda: f"{part:.1f} mV")},
            {"label": both(lambda: T("Ripple voltage", "纹波电压")), "value": both(lambda: f"{total:.1f} mV")},
        ],
    }


def fig_cap_currents() -> Figure:
    c = cap()
    out, link = c["output_capacitor"], c["dc_link_capacitor"]
    fig = Figure(262, T("The capacitor at the chopped side of the cell carries far more current than the one behind the inductor",
                        "开关单元被斩波一侧的电容，承载的电流远大于电感后面的那只"),
                 T("Current of the two capacitors of the cell over two periods; positive charges the capacitor",
                   "两个周期内开关单元两只电容的电流；正值表示给电容充电"),
                 T(f"Two curves over two periods. Above, the capacitor at the high-voltage port, the DC link: it is charged with a steady "
                   f"{v(c['waveforms']['dc_link_capacitor'][2]['current']):.2f} A while the upper switch is off and discharged with more than that "
                   f"while it is on; its RMS current is {v(link['current_rms']):.2f} A. Below, on the same scale, the output capacitor: a small "
                   f"triangle with an RMS current of {v(out['current_rms']):.2f} A.",
                   f"两个周期内的两条曲线。上面是高压端口的电容，即直流母线电容：上管关断时以恒定的 "
                   f"{v(c['waveforms']['dc_link_capacitor'][2]['current']):.2f} A 充电，上管导通时以更大的电流放电，电流有效值为 "
                   f"{v(link['current_rms']):.2f} A。下面按同一刻度画出输出电容：一个小三角波，电流有效值 {v(out['current_rms']):.2f} A。"))
    top = Plot(fig, 40, 8, 380, 96, (0.0, 20.0), (-1.7, 1.7))
    top.grid([-1.0, 1.0], [f"{MINUS}1", unit("1", "A")])
    top.curve(corners(c["waveforms"]["dc_link_capacitor"], "current"), "s1 thick")
    low = Plot(fig, 40, 124, 380, 96, (0.0, 20.0), (-1.7, 1.7))
    low.grid([-1.0, 1.0], [f"{MINUS}1", unit("1", "A")])
    low.curve(corners(c["waveforms"]["output_capacitor"], "current"), "s2 thick")
    low.xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", f"20 {MU}s"])
    fig.cursor = size("small") * 1.6
    fig.legend([("line", "s1", T(f"DC-link capacitor: {v(link['current_rms']):.2f} A RMS", f"直流母线电容：有效值 {v(link['current_rms']):.2f} A")),
                ("line", "s2", T(f"output capacitor: {v(out['current_rms']):.2f} A RMS", f"输出电容：有效值 {v(out['current_rms']):.2f} A"))])
    return fig


def hours_text(hours: float) -> str:
    """A lifetime in hours, rounded to a hundred."""
    return f"{round(hours, -2):.0f} h"


def ambient_row(ambient: float) -> dict:
    return next(r for r in cap()["against_ambient"] if abs(v(r["ambient"]) - ambient) < 1e-9)


def fig_cap_lifetime(ambient: float = 65.0) -> Figure:
    c, row = cap(), ambient_row(ambient)
    life, t_rated = v(c["inputs"]["rated_life"]), v(c["inputs"]["rated_temperature"])
    s = size("small")
    fig = Figure(s * 3.4 + 170.0 + s * 3.6,
                 T("Every ten kelvin less in the core doubles the life of an electrolytic capacitor",
                   "电解电容的芯包温度每降低十开尔文，寿命翻一倍"),
                 T(f"Lifetime by the ten-kelvin rule against core temperature, logarithmic scale; {life:.0f} h at {t_rated:.0f} \u00b0C, assumed",
                   f"按十度法则估算的寿命随芯包温度的变化，对数坐标；假设 {t_rated:.0f} \u00b0C 时为 {life:.0f} h"),
                 T(f"A straight line on a logarithmic scale that falls from the upper left to the lower right: the lifetime against the "
                   f"temperature of the core from 40 degrees Celsius up to the rated {t_rated:.0f} degrees, where it ends at {life:.0f} hours and a dashed line marks the rating. A marked point "
                   "shows the DC-link capacitor of the cell at the ambient temperature that is selected.",
                   f"对数坐标上一条从左上降到右下的直线：芯包温度从 40 摄氏度到额定的 {t_rated:.0f} 度时的寿命，终点为 {life:.0f} 小时，虚线标出额定温度。"
                   "标记点是在所选环境温度下开关单元的直流母线电容。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 170, (40.0, 112.0), (2.8, 6.1))
    for level, label in ((3.0, "1 k"), (4.0, "10 k"), (5.0, "100 k"), (6.0, "1 M")):
        plot.fig.line(plot.x, plot.py(level), plot.x + plot.w, plot.py(level), "grid thin")
        plot.fig.text(plot.x - units(6), plot.py(level) + s * 0.35, label, "s secf num", "end")
    plot.xaxis()
    plot.curve([(t, math.log10(cap_lab.lifetime(t, life, t_rated))) for t in (40.0, t_rated)], "s1 thick")
    plot.fig.line(plot.px(t_rated), plot.y, plot.px(t_rated), plot.y + plot.h, "sec dash")
    plot.label(t_rated, 5.85, T("rated", "额定"), "end", dx=-4, cls="s secf")
    core_t, hours = v(row["core_temperature"]), v(row["lifetime"])
    plot.fig.line(plot.px(core_t), plot.py(math.log10(hours)), plot.px(core_t), plot.y + plot.h, "sec dot")
    plot.marker(core_t, math.log10(hours), "s2f")
    plot.xticks([40, 60, 80, 105], ["40", "60", "80", "105 \u00b0C"])
    fig.text(6.0, s * 1.0, T(f"ambient {ambient:.0f} \u00b0C: core {core_t:.1f} \u00b0C", f"环境 {ambient:.0f} \u00b0C：芯包 {core_t:.1f} \u00b0C"), "s")
    fig.text(6.0, s * 2.4, T(f"lifetime {hours_text(hours)}, {v(row['lifetime_years']):.1f} years without a break",
                             f"寿命 {hours_text(hours)}，连续运行 {v(row['lifetime_years']):.1f} 年"), "s secf")
    fig.cursor = s * 1.4
    fig.legend([("line", "s1", T("lifetime, in hours", "寿命（小时）")), ("dot", "s2f", T("the DC-link capacitor", "直流母线电容"))])
    return fig


def cap_lifetime_step(ambient: float) -> dict:
    row = ambient_row(ambient)
    core_t, hours, years = v(row["core_temperature"]), hours_text(v(row["lifetime"])), v(row["lifetime_years"])
    return {
        "number": ambient,
        "value": both(lambda: f"{ambient:.0f} \u00b0C"),
        "alt": both(lambda: T(f"Ambient temperature {ambient:.0f} degrees Celsius: the core is at {core_t:.1f} degrees, and the rule gives a lifetime of "
                              f"{hours}, {years:.1f} years of continuous operation.",
                              f"环境温度 {ambient:.0f} 摄氏度：芯包温度 {core_t:.1f} 度，按法则估算寿命为 {hours}，即连续运行 {years:.1f} 年。")),
        "readouts": [
            {"label": both(lambda: T("Core temperature", "芯包温度")), "value": both(lambda: f"{core_t:.1f} \u00b0C")},
            {"label": both(lambda: T("Lifetime", "寿命")), "value": both(lambda: hours)},
            {"label": both(lambda: T("Continuous operation", "连续运行")), "value": both(lambda: T(f"{years:.1f} years", f"{years:.1f} 年"))},
        ],
    }


def fig_cap_voltage() -> Figure:
    c = cap()
    vol = c["voltage"]
    out, link = vol["at_the_output"], vol["at_the_dc_link"]
    fig = Figure(214, T("Some ceramic capacitors lose much of their capacitance under the voltage they work at",
                        "有些陶瓷电容在工作电压下会失去大部分电容量"),
                 T(f"Share of the nominal capacitance against DC voltage for a ceramic part rated {v(vol['ceramic_rated_voltage']):.0f} V; "
                   "an assumed curve that describes no product",
                   f"额定 {v(vol['ceramic_rated_voltage']):.0f} V 的陶瓷电容，实际电容量占标称值的比例随直流电压的变化；曲线为假设，不代表任何产品"),
                 T(f"A curve that starts at 100 per cent with no voltage and falls, most steeply in its middle part, to below 30 per cent at the rated voltage. "
                   f"Two points are marked: {100 * v(out['share_of_nominal']):.0f} per cent at the {v(out['bias']):.0f} V of the output and "
                   f"{100 * v(link['share_of_nominal']):.0f} per cent at the {v(link['bias']):.0f} V of the DC link. A dashed horizontal line at 100 per "
                   "cent stands for film and electrolytic capacitors, whose capacitance does not depend on the voltage in this way.",
                   f"一条曲线，无电压时为 100 %，随后下降，中段最陡，到额定电压时不足 30 %。标出了两个点：输出端的 {v(out['bias']):.0f} V 处为 "
                   f"{100 * v(out['share_of_nominal']):.0f} %，直流母线的 {v(link['bias']):.0f} V 处为 {100 * v(link['share_of_nominal']):.0f} %。"
                   "100 % 处的水平虚线代表薄膜电容和电解电容，它们的电容量不这样随电压变化。"))
    plot = Plot(fig, 40, 10, 380, 160, (0.0, 25.0), (0.0, 110.0))
    plot.grid([50.0, 100.0], ["50", unit("100", "%")], zero=False)
    plot.xaxis()
    plot.curve([(0.0, 100.0), (25.0, 100.0)], "sec dash")
    plot.curve([(v(r["bias"]), 100 * v(r["share_of_nominal"])) for r in vol["curve"]], "s1 thick")
    for point, anchor, dx in ((out, "start", 8), (link, "end", -6)):
        plot.marker(v(point["bias"]), 100 * v(point["share_of_nominal"]), "s2f")
        plot.label(v(point["bias"]), 100 * v(point["share_of_nominal"]), f"{v(point['bias']):.0f} V: {100 * v(point['share_of_nominal']):.0f} %", anchor, dx=dx, dy=16 if anchor == "end" else -8)
    plot.xticks([0, 5, 10, 15, 20, 25], ["0", "5", "10", "15", "20", "25 V"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("ceramic part, assumed curve", "陶瓷电容，假设曲线")), ("dash", "sec", T("film or electrolytic", "薄膜电容或电解电容"))])
    return fig


FIGURES = {
    "k1-impedance": fig_cap_impedance,
    "k1-ripple": fig_cap_ripple,
    "k1-currents": fig_cap_currents,
    "k1-lifetime": fig_cap_lifetime,
    "k1-voltage": fig_cap_voltage,
}

INTERACTIVE = {
    "k1-ripple": {
        "parameter": {"id": "esr", "kind": "range", "label": lambda: T("Series resistance of the capacitor", "电容的串联电阻")},
        "steps": cap_lab.ESR_STEPS, "default": 0.06, "frame": fig_cap_ripple, "describe": cap_ripple_step,
    },
    "k1-lifetime": {
        "parameter": {"id": "ambient", "kind": "range", "label": lambda: T("Ambient temperature", "环境温度")},
        "steps": cap_lab.AMBIENT_STEPS, "default": 65.0, "frame": fig_cap_lifetime, "describe": cap_lifetime_step,
    },
}
