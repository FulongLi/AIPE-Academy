"""Figures of the lesson core-loss-and-winding-loss, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools
import math

import magnetic_losses as loss_lab  # noqa: E402
import magnetics_core as mag  # noqa: E402
from figure_tools import Figure, Plot, size, T, both, v, num, unit, OMEGA
from _magnetics import log_grid

OUT = "assets/power-electronics/magnetics"
PREFIX = "m1-"


@functools.lru_cache(maxsize=None)
def losses() -> dict:
    return loss_lab.analyse()


def fig_loss_steinmetz() -> Figure:
    d = losses()
    c = d["core_loss"]
    fig = Figure(226, T("Core loss rises steeply with flux density and with frequency", "磁芯损耗随磁通密度和频率急剧上升"),
                 T("Loss per volume against the amplitude of a sinusoidal flux density for three frequencies, both on logarithmic scales; "
                   "assumed material, in kW/m\u00b3",
                   "正弦磁通密度下单位体积损耗随其幅值的变化，三种频率，双对数坐标；假设的材料，单位 kW/m\u00b3"),
                 T(f"Three parallel straight lines on logarithmic axes that rise from the lower left to the upper right, for 50, 100 and "
                   f"200 kHz, the higher frequency above. On the middle line two points are marked: the inductor of the lesson, at "
                   f"{1e3 * v(c['flux_swing_amplitude']):.1f} mT with {v(c['loss_density']) / 1e3:.1f} kW per cubic metre, and the reference point "
                   "of the material at 100 mT with 100 kW per cubic metre.",
                   f"双对数坐标上三条平行的直线，从左下升到右上，分别对应 50、100 和 200 kHz，频率越高位置越靠上。中间那条线上标出两个点："
                   f"本课的电感，{1e3 * v(c['flux_swing_amplitude']):.1f} mT、{v(c['loss_density']) / 1e3:.1f} kW/m\u00b3；以及材料的参考点，100 mT、100 kW/m\u00b3。"))
    plot = Plot(fig, 40, 10, 380, 176, (math.log10(0.015), math.log10(0.35)), (-0.5, 3.7))
    log_grid(plot, [math.log10(x) for x in (0.02, 0.05, 0.1, 0.2, 0.3)], ["20", "50", "100", "", "300 mT"], [0.0, 1.0, 2.0, 3.0], ["1", "10", "100", "1000"])
    for curve, cls in zip(c["curves"], ("s3", "s1 thick", "s2")):
        plot.curve([(math.log10(v(p["flux_density"])), math.log10(v(p["loss_density"]) / 1e3)) for p in curve["points"]], cls)
    b, p = v(c["flux_swing_amplitude"]), v(core_sine(v(d["inputs"]["frequency"]), v(c["flux_swing_amplitude"])))
    plot.marker(math.log10(b), math.log10(v(c["loss_density"]) / 1e3), "s4f")
    plot.marker(math.log10(0.1), math.log10(v(c["with_a_swing_of_100_mT"]["loss_density_sine"]) / 1e3), "inkf")
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s3", "50 kHz"), ("line", "s1", "100 kHz"), ("line", "s2", "200 kHz"),
                ("dot", "s4f", T("the inductor, triangular flux", "本课的电感（三角形磁通）")), ("dot", "inkf", T("reference point", "参考点"))])
    return fig


def core_sine(frequency: float, amplitude: float) -> dict:
    return mag.q(mag.CORE.loss_density_sine(frequency, amplitude), "W/m^3")


def fig_loss_waveform() -> Figure:
    d = losses()
    rows = d["core_loss"]["against_duty"]
    fig = Figure(214, T("A flux that changes fast for a short time loses more than one that changes evenly",
                        "磁通在短时间内快速变化，比均匀变化时损耗更大"),
                 T("Core loss of a triangular flux density over that of a sine of the same amplitude and frequency, against the share of the "
                   "period in which the flux rises",
                   "三角形磁通密度的磁芯损耗与同幅值同频率正弦时之比，随磁通上升时间占周期比例的变化"),
                 T(f"Five points joined by a curve. With the flux rising for half the period the triangle loses "
                   f"{v(rows[-1]['triangle_over_sine']):.2f} times as much as the sine. As the rise takes a smaller share of the period the "
                   f"ratio grows, to {v(rows[0]['triangle_over_sine']):.2f} when the rise takes a tenth of the period. A dashed line at 1 marks the sine.",
                   f"用曲线连起来的五个点。磁通上升占半个周期时，三角波的损耗是正弦的 {v(rows[-1]['triangle_over_sine']):.2f} 倍。"
                   f"上升时间占周期的比例越小，这个比值越大；上升只占周期的十分之一时为 {v(rows[0]['triangle_over_sine']):.2f}。数值 1 处的虚线代表正弦。"))
    plot = Plot(fig, 40, 10, 380, 150, (0.05, 0.55), (0.8, 1.35))
    plot.grid([0.9, 1.0, 1.1, 1.2, 1.3], ["0.9", "1", "1.1", "1.2", "1.3"], zero=False)
    plot.reference(1.0, T("sine", "正弦"))
    points = [(v(r["duty"]), v(r["triangle_over_sine"])) for r in rows]
    plot.curve(points, "s1 thick")
    for x, y in points:
        plot.marker(x, y, "s1f")
        plot.label(x, y, f"{y:.2f}", "middle", dy=-10 if y >= 1.0 else 16)
    plot.xticks([0.1, 0.2, 0.3, 0.4, 0.5], ["0.1", "0.2", "0.3", "0.4", "0.5"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("triangle over sine", "三角波与正弦之比"))])
    return fig


def fig_loss_skin() -> Figure:
    d = losses()
    w = d["winding"]
    rows = d["against_frequency"]
    diameter = 1e3 * v(w["wire_diameter"])
    fig = Figure(214, T("Alternating current keeps to a skin at the surface of the conductor, and the skin gets thinner as the frequency rises",
                        "交流电流只在导体表面的一层薄皮里流动，频率越高，这层皮越薄"),
                 T("Skin depth of copper at about 100 \u00b0C against frequency, both on logarithmic scales", "约 100 \u00b0C 时铜的集肤深度随频率的变化，双对数坐标"),
                 T(f"A straight falling line on logarithmic axes: the skin depth against frequency from 10 kHz to 1 MHz. At 100 kHz, marked, "
                   f"it is {1e3 * v(w['skin_depth']):.2f} mm. A dashed horizontal line at {diameter / 2:.1f} mm is the radius of the wire of the "
                   "inductor; the skin depth falls below it at about 40 kHz.",
                   f"双对数坐标上一条下降的直线：频率从 10 kHz 到 1 MHz 时的集肤深度。在标出的 100 kHz 处，它为 {1e3 * v(w['skin_depth']):.2f} mm。"
                   f"{diameter / 2:.1f} mm 处的水平虚线是电感所用导线的半径；大约 40 kHz 以上，集肤深度就小于它。"))
    plot = Plot(fig, 40, 10, 380, 150, (4.0, 6.0), (math.log10(0.06), math.log10(1.0)))
    log_grid(plot, [4.0, 4.5, 5.0, 5.5, 6.0], ["10 kHz", "", "100 kHz", "", "1 MHz"], [math.log10(x) for x in (0.1, 0.2, 0.5)], ["0.1", "0.2", unit("0.5", "mm")])
    plot.curve([(x / 10.0, math.log10(1e3 * mag.skin_depth(10.0 ** (x / 10.0)))) for x in range(40, 61)], "s1 thick")
    plot.reference(math.log10(diameter / 2.0))
    plot.label(6.0, math.log10(diameter / 2.0), T(f"radius of the wire, {diameter / 2:.1f} mm", f"导线半径 {diameter / 2:.1f} mm"), "end", dx=-4, dy=-6, cls="s secf")
    plot.marker(5.0, math.log10(1e3 * v(w["skin_depth"])), "s2f")
    plot.label(5.0, math.log10(1e3 * v(w["skin_depth"])), f"{1e3 * v(w['skin_depth']):.2f} mm", "start", dx=8, dy=-6)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("skin depth", "集肤深度"))])
    return fig


def diameter_row(diameter: float) -> dict:
    return next(r for r in losses()["against_diameter"] if abs(v(r["diameter"]) - diameter) < 1e-12)


def fig_loss_diameter(diameter: float = 0.8e-3) -> Figure:
    d, row = losses(), diameter_row(diameter)
    current = v(d["inputs"]["ac_current"])
    s = size("small")
    fig = Figure(s * 3.4 + 170.0 + s * 3.6,
                 T("With alternating current a thicker wire does not always lose less", "通交流电流时，导线并不是越粗损耗越小"),
                 T(f"Loss of the winding in two layers with {current:.1f} A of alternating current at 100 kHz, against the wire diameter",
                   f"分两层绕制的绕组通过 100 kHz、{current:.1f} A 交流电流时的损耗随导线直径的变化"),
                 T("Two curves against the wire diameter from 0.2 to 1.0 mm. The dashed one, the loss the same current would cause at DC, "
                   "falls steadily as the wire gets thicker. The solid one, the loss at 100 kHz, falls at first, has a minimum near "
                   "0.5 mm and rises again to an almost level stretch beyond 0.8 mm. A marked point shows the diameter that is selected.",
                   "导线直径从 0.2 到 1.0 mm 时的两条曲线。虚线是同样大小的直流电流引起的损耗，随导线变粗持续下降。"
                   "实线是 100 kHz 下的损耗：先下降，在 0.5 mm 附近有一个最小值，然后回升，超过 0.8 mm 后基本持平。标记点表示所选的直径。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 170, (0.15, 1.05), (0.0, 6.6))
    plot.grid([2.0, 4.0, 6.0], ["2", "4", unit("6", "W")])
    plot.xaxis()
    rows = d["against_diameter"]
    plot.curve([(1e3 * v(r["diameter"]), v(r["loss_at_dc"])) for r in rows], "sec dash")
    plot.curve([(1e3 * v(r["diameter"]), v(r["loss"])) for r in rows], "s1 thick")
    for r in rows:
        plot.fig.node(plot.px(1e3 * v(r["diameter"])), plot.py(v(r["loss"])), "s1f")
    plot.marker(1e3 * diameter, v(row["loss"]), "s2f")
    plot.xticks([0.2, 0.4, 0.6, 0.8, 1.0], ["0.2", "0.4", "0.6", "0.8", "1 mm"])
    fig.text(6.0, s * 1.0, T(f"wire {1e3 * diameter:.1f} mm: loss {v(row['loss']):.2f} W", f"导线 {1e3 * diameter:.1f} mm：损耗 {v(row['loss']):.2f} W"), "s")
    fig.text(6.0, s * 2.4, T(f"DC resistance {1e3 * v(row['dc_resistance']):.0f} m{OMEGA}, AC over DC {v(row['ac_factor']):.2f}",
                             f"直流电阻 {1e3 * v(row['dc_resistance']):.0f} m{OMEGA}，交流与直流电阻之比 {v(row['ac_factor']):.2f}"), "s secf")
    fig.cursor = s * 1.4
    fig.legend([("line", "s1", T("loss at 100 kHz", "100 kHz 下的损耗")), ("dash", "sec", T("the same current at DC", "同样大小的直流电流")),
                ("dot", "s2f", T("selected wire", "所选导线"))])
    return fig


def loss_diameter_step(diameter: float) -> dict:
    row = diameter_row(diameter)
    r_dc, factor, loss = 1e3 * v(row["dc_resistance"]), v(row["ac_factor"]), v(row["loss"])
    return {
        "number": diameter,
        "value": both(lambda: f"{1e3 * diameter:.1f} mm"),
        "alt": both(lambda: T(f"Wire of {1e3 * diameter:.1f} mm: the DC resistance is {r_dc:.0f} milliohms, the resistance at 100 kHz is {factor:.2f} "
                              f"times that, and the winding loses {loss:.2f} W.",
                              f"导线直径 {1e3 * diameter:.1f} mm：直流电阻 {r_dc:.0f} 毫欧，100 kHz 下的电阻是它的 {factor:.2f} 倍，绕组损耗 {loss:.2f} W。")),
        "readouts": [
            {"label": both(lambda: T("DC resistance", "直流电阻")), "value": both(lambda: f"{r_dc:.0f} m{OMEGA}")},
            {"label": both(lambda: T("AC over DC resistance", "交流与直流电阻之比")), "value": both(lambda: f"{factor:.2f}")},
            {"label": both(lambda: T("Loss", "损耗")), "value": both(lambda: f"{loss:.2f} W")},
        ],
    }


def fig_loss_budget() -> Figure:
    d = losses()
    b = d["budget"]
    parts = ((T("copper, average", "铜损（平均）"), 1e3 * v(b["copper_average_current"]), "s2f"),
             (T("copper, ripple", "铜损（纹波）"), 1e3 * v(b["copper_ripple"]), "s4f"), (T("core", "磁芯损耗"), 1e3 * v(b["core"]), "s1f"))
    fig = Figure(206, T("In this inductor nearly all the loss is the average current in the winding resistance",
                        "这只电感的损耗几乎全是平均电流在绕组电阻上产生的"),
                 T(f"Loss of the inductor of the switching cell by cause, in mW; together {v(b['total']):.2f} W and a rise of {v(b['temperature_rise']):.0f} K",
                   f"开关单元电感的损耗按来源分解，单位 mW；合计 {v(b['total']):.2f} W，温升 {v(b['temperature_rise']):.0f} K"),
                 T(f"Three bars. The copper loss of the average current is {parts[0][1]:.0f} mW and towers over the other two: the copper loss "
                   f"of the ripple, {parts[1][1]:.1f} mW, and the core loss, {parts[2][1]:.1f} mW.",
                   f"三根柱。平均电流的铜损为 {parts[0][1]:.0f} mW，远高于另外两项：纹波的铜损 {parts[1][1]:.1f} mW 和磁芯损耗 {parts[2][1]:.1f} mW。"))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, 3.0), (0.0, 450.0))
    plot.grid([100.0, 200.0, 300.0, 400.0], ["100", "200", "300", unit("400", "mW")])
    plot.xaxis()
    for k, (name, value, cls) in enumerate(parts):
        plot.bar(k + 0.5, value, 56.0, cls)
        fig.text(plot.px(k + 0.5), plot.py(value) - 5, f"{value:.0f} mW" if value >= 100 else f"{value:.1f} mW", "s num", "middle")
        fig.text(plot.px(k + 0.5), plot.y + plot.h + size("small") * 1.25, name, "s secf", "middle")
    fig.cursor = size("small") * 1.9
    fig.note(T("In a transformer, or in an inductor with a large ripple, the other two are no longer hidden.",
               "在变压器或纹波很大的电感里，另外两项就不再被掩盖。"))
    return fig


FIGURES = {
    "m1-steinmetz": fig_loss_steinmetz,
    "m1-waveform": fig_loss_waveform,
    "m1-skin": fig_loss_skin,
    "m1-diameter": fig_loss_diameter,
    "m1-budget": fig_loss_budget,
}

INTERACTIVE = {
    "m1-diameter": {
        "parameter": {"id": "diameter", "kind": "range", "label": lambda: T("Wire diameter", "导线直径")},
        "steps": loss_lab.DIAMETERS, "default": 0.8e-3, "frame": fig_loss_diameter, "describe": loss_diameter_step,
    },
}
