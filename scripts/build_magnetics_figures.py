"""Draw the figures of three lessons on magnetic components as SVG, from the numbers their labs compute.

    inductor-design-step-by-step        i1-*   labs/power-electronics/inductor_design.py
    core-loss-and-winding-loss          m1-*   labs/power-electronics/magnetic_losses.py
    transformer-design-for-converters   t1-*   labs/power-electronics/transformer_design.py

Every figure is written in English and Chinese, wide (720 px) and narrow (290 px), in the shared AIPE figure style
(scripts/figure_style.py); interactive figures have their frames and a manifest beside them
(docs/website-integration.md). The drawings of a core and of a winding window are schematic and show an assumed
core that describes no product; the window drawings are to scale. The equivalent circuit of the transformer waits for
the repository's drawing kit and is a placeholder until then. Original drawings: nothing here is traced or redrawn
from a book, paper, datasheet or website, and no curve is a maker's curve.

    python scripts/build_magnetics_figures.py           write the figures
    python scripts/build_magnetics_figures.py --check   fail if a committed file differs from the drawing code
"""
from __future__ import annotations

import functools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import inductor_design as inductor_lab  # noqa: E402
import magnetic_losses as loss_lab  # noqa: E402
import magnetics_core as mag  # noqa: E402
import transformer_design as transformer_lab  # noqa: E402
import lesson_figures as kit  # noqa: E402
from figure_style import Figure, Plot, size, sym, units  # noqa: E402
from lesson_figures import MINUS, MU, OHM, T, both, unit, v  # noqa: E402

OUT = "assets/power-electronics/magnetics"


def log_grid(plot: Plot, xs, x_labels, ys, y_labels) -> None:
    s = size("small")
    for value in xs:
        plot.fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
    for value, label in zip(ys, y_labels):
        plot.fig.line(plot.x, plot.py(value), plot.x + plot.w, plot.py(value), "grid thin")
        plot.fig.text(plot.x - units(6), plot.py(value) + s * 0.35, label, "s secf num", "end")
    plot.xticks(xs, x_labels)


# ------------------------------------------------------------------------------------------------ inductor design

@functools.lru_cache(maxsize=None)
def inductor() -> dict:
    return inductor_lab.analyse()


GAP_STEPS = tuple(v(r["gap"]) for r in inductor()["against_gap"])
DESIGNED_GAP = v(inductor()["steps"]["gap"]["value"])


def fig_inductor_core() -> Figure:
    d = inductor()
    c = d["core"]
    fig = Figure(196, T("An inductor is a core, a winding and an air gap, and each of the three is chosen for a reason",
                        "电感由磁芯、绕组和气隙组成，三者的取值各有依据"),
                 T(f"A core of two E-shaped halves in section, with the winding on its centre leg; assumed core with "
                   f"{1e6 * v(c['area']):.0f} mm\u00b2 and a path of {1e3 * v(c['path']):.0f} mm, not to scale",
                   f"由两个 E 形半芯组成的磁芯剖面，绕组套在中柱上；假设的磁芯，截面 {1e6 * v(c['area']):.0f} mm\u00b2，磁路长 {1e3 * v(c['path']):.0f} mm，未按比例"),
                 T("A section through a core made of two E-shaped halves that face each other. The centre leg carries the winding, "
                   "which fills the two windows at its left and right. The centre leg is cut by a narrow air gap. A dashed loop shows "
                   "the path of the flux: down the centre leg, across the gap, and back through an outer leg.",
                   "由两个相对放置的 E 形半芯组成的磁芯剖面。绕组套在中柱上，填在中柱左右两个窗口里。中柱中间有一道很窄的气隙。"
                   "虚线回路表示磁通的路径：沿中柱向下，穿过气隙，再经外柱返回。"))
    x0, y0, w, h = 120.0, 14.0, 200.0, 150.0
    leg, yoke, centre = 28.0, 26.0, 48.0
    win = (w - 2 * leg - centre) / 2.0
    gap = 6.0
    mid = y0 + h / 2.0
    fig.rect(x0, y0, w, yoke, "neutral f")                                  # upper yoke
    fig.rect(x0, y0 + h - yoke, w, yoke, "neutral f")                       # lower yoke
    for x in (x0, x0 + w - leg):
        fig.rect(x, y0 + yoke, leg, h - 2 * yoke, "neutral f")               # outer legs
    cx = x0 + leg + win
    fig.rect(cx, y0 + yoke, centre, (h - 2 * yoke - gap) / 2.0, "neutral f")
    fig.rect(cx, mid + gap / 2.0, centre, (h - 2 * yoke - gap) / 2.0, "neutral f")
    fig.fill_rect(cx, mid - gap / 2.0, centre, gap, "accent")
    for x in (x0 + leg + 4.0, cx + centre + 4.0):                            # the winding in the two windows
        fig.fill_rect(x, y0 + yoke + 6.0, win - 8.0, h - 2 * yoke - 12.0, "t2")
        fig.rect(x, y0 + yoke + 6.0, win - 8.0, h - 2 * yoke - 12.0, "s2 o thin")
    px, py = cx + centre / 2.0, y0 + yoke / 2.0
    ox = x0 + w - leg / 2.0
    fig.polyline([(px, py), (ox, py), (ox, y0 + h - yoke / 2.0), (px, y0 + h - yoke / 2.0), (px, py)], "s1 dash")
    fig.text(cx + centre + win + leg + 8.0, mid + 4.0, T("flux path", "磁通路径"), "s secf")
    fig.text(x0 - 8.0, mid + 4.0, T("air gap", "气隙"), "s secf", "end")
    fig.line(x0 - 4.0, mid, cx - 2.0, mid, "sec dot")
    fig.text(x0 - 8.0, y0 + yoke + 26.0, T("winding", "绕组"), "s secf", "end")
    fig.text(x0 - 8.0, y0 + 16.0, T("core", "磁芯"), "s secf", "end")
    fig.cursor = size("small") * 0.6
    fig.legend([("box", "neutral", T("core", "磁芯")), ("box", "t2", T("winding", "绕组")), ("box", "accent", T("air gap", "气隙")),
                ("dash", "s1", T("flux path", "磁通路径"))])
    return fig


def fig_inductor_flux() -> Figure:
    d = inductor()
    c, chk = d["core"], d["checks"]
    peak, i_sat = v(d["requirement"]["peak_current"]), v(chk["saturation_current"])
    b_design, b_sat = v(c["design_flux_density"]), v(c["saturation_flux_density"])
    turns = d["steps"]["turns"]["value"]
    fig = Figure(214, T("The flux density rises with the current, and the turns are chosen so that the peak current stays below saturation",
                        "磁通密度随电流上升；匝数的选取要使峰值电流下不饱和"),
                 T(f"Flux density in the core against inductor current, {turns} turns; linear up to saturation in this model",
                   f"磁芯中的磁通密度随电感电流的变化，{turns} 匝；模型中饱和以前为线性"),
                 T(f"A straight line of flux density against current that rises from zero and turns flat at {b_sat:.2f} T, the saturation "
                   f"flux density, which it reaches at {i_sat:.2f} A. A marked point on the line shows the peak current of {peak:.1f} A at "
                   f"{b_design:.2f} T, the design limit, which a dashed line marks.",
                   f"磁通密度随电流变化的直线，从零开始上升，到 {b_sat:.2f} T 的饱和磁通密度处变平，此时电流为 {i_sat:.2f} A。"
                   f"线上的标记点是 {peak:.1f} A 的峰值电流，对应 {b_design:.2f} T 的设计上限，用虚线标出。"))
    plot = Plot(fig, 40, 10, 380, 150, (0.0, 5.0), (0.0, 0.42))
    plot.grid([0.1, 0.2, 0.3, 0.4], ["0.1", "0.2", "0.3", unit("0.4", "T")])
    plot.xaxis()
    plot.reference(b_design, T(f"design limit {b_design:.2f} T", f"设计上限 {b_design:.2f} T"))
    plot.curve([(v(r["current"]), v(r["flux_density"])) for r in d["flux_density_against_current"]], "s1 thick")
    plot.marker(peak, v(chk["peak_flux_density"]), "s2f")
    plot.label(peak, v(chk["peak_flux_density"]), f"{peak:.1f} A", "start", dx=8, dy=14)
    plot.marker(i_sat, b_sat, "s3f")
    plot.label(i_sat, b_sat, T(f"saturation at {i_sat:.2f} A", f"{i_sat:.2f} A 时饱和"), "end", dx=-6, dy=-8)
    plot.xticks([0, 1, 2, 3, 4, 5], ["0", "1", "2", "3", "4", "5 A"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("flux density", "磁通密度")), ("dot", "s2f", T("peak current of the design", "设计的峰值电流")),
                ("dot", "s3f", T("saturation", "饱和"))])
    return fig


def gap_row(gap: float) -> dict:
    return next(r for r in inductor()["against_gap"] if abs(v(r["gap"]) - gap) < 1e-12)


def gap_text(gap: float) -> str:
    return f"{1e3 * gap:.2f} mm"


def fig_inductor_gap(gap: float = DESIGNED_GAP) -> Figure:
    d, row = inductor(), gap_row(gap)
    turns = d["steps"]["turns"]["value"]
    s = size("small")
    fig = Figure(s * 3.4 + 84.0 + 14.0 + 84.0 + s * 4.6,
                 T("A wider gap lowers the inductance and raises the current the core can take before it saturates",
                   "气隙加宽，电感量下降，磁芯饱和前能承受的电流上升"),
                 T(f"Inductance and saturation current against the air gap, with {turns} turns on the assumed core; no fringing",
                   f"假设磁芯上绕 {turns} 匝时，电感量和饱和电流随气隙的变化；不计边缘磁通"),
                 T("Two curves against the length of the air gap from 0.05 to 1.1 mm. Above, the inductance: very large with a small "
                   "gap, it falls steeply at first and then slowly. Below, the saturation current: a straight line that rises with the "
                   "gap. A marked point on each curve shows the gap that is selected.",
                   "气隙长度从 0.05 到 1.1 mm 时的两条曲线。上面是电感量：气隙很小时很大，先急剧下降，然后缓慢下降。"
                   "下面是饱和电流：随气隙上升的直线。两条曲线上各有一个标记点，表示所选的气隙。"), fixed=True)
    xs = [0.05 + 0.0105 * k for k in range(101)]
    top = Plot(fig, 40, s * 3.4, 380, 84, (0.0, 1.1), (0.0, 520.0))
    top.grid([150.0, 300.0, 450.0], ["150", "300", unit("450", f"{MU}H")])
    top.curve([(x, 1e6 * inductor_lab.inductance(turns, x * 1e-3)) for x in xs if 1e6 * inductor_lab.inductance(turns, x * 1e-3) <= 520.0], "s1 thick")
    top.xaxis()
    low = Plot(fig, 40, s * 3.4 + 98.0, 380, 84, (0.0, 1.1), (0.0, 12.5))
    low.grid([4.0, 8.0, 12.0], ["4", "8", unit("12", "A")])
    low.curve([(x, v(inductor_lab.gap_row(turns, x * 1e-3)["saturation_current"])) for x in (0.05, 1.1)], "s3 thick")
    low.xaxis()
    low.xticks([0.0, 0.25, 0.5, 0.75, 1.0], ["0", "0.25", "0.5", "0.75", "1 mm"])
    x = 1e3 * gap
    fig.line(top.px(x), top.y, top.px(x), low.y + low.h, "sec dot")
    top.marker(x, min(1e6 * v(row["inductance"]), 520.0), "s2f")
    low.marker(x, v(row["saturation_current"]), "s2f")
    fig.text(6.0, s * 1.0, T(f"gap {gap_text(gap)}: {1e6 * v(row['inductance']):.0f} {MU}H, saturation at {v(row['saturation_current']):.2f} A",
                             f"气隙 {gap_text(gap)}：电感量 {1e6 * v(row['inductance']):.0f} {MU}H，{v(row['saturation_current']):.2f} A 时饱和"), "s")
    fig.text(6.0, s * 2.4, T(f"energy stored at saturation {1e3 * v(row['energy_at_saturation']):.2f} mJ", f"饱和时储存的能量 {1e3 * v(row['energy_at_saturation']):.2f} mJ"), "s secf")
    fig.cursor = s * 1.4
    fig.legend([("line", "s1", T("inductance", "电感量")), ("line", "s3", T("saturation current", "饱和电流")), ("dot", "s2f", T("selected gap", "所选气隙"))])
    return fig


def inductor_gap_step(gap: float) -> dict:
    row = gap_row(gap)
    value, i_sat, energy = 1e6 * v(row["inductance"]), v(row["saturation_current"]), 1e3 * v(row["energy_at_saturation"])
    return {
        "number": gap,
        "value": both(lambda: gap_text(gap)),
        "alt": both(lambda: T(f"Air gap {gap_text(gap)}: the inductance is {value:.0f} microhenries, the core saturates at {i_sat:.2f} A, and it "
                              f"stores {energy:.2f} mJ at that current.",
                              f"气隙 {gap_text(gap)}：电感量 {value:.0f} 微亨，电流达到 {i_sat:.2f} A 时磁芯饱和，此时储存 {energy:.2f} mJ 的能量。")),
        "readouts": [
            {"label": both(lambda: T("Inductance", "电感量")), "value": both(lambda: f"{value:.0f} {MU}H")},
            {"label": both(lambda: T("Saturation current", "饱和电流")), "value": both(lambda: f"{i_sat:.2f} A")},
            {"label": both(lambda: T("Energy at saturation", "饱和时的储能")), "value": both(lambda: f"{energy:.2f} mJ")},
        ],
    }


def window_drawing(fig: Figure, y: float, layers: list[tuple[int, float, str]], scale: float, core: mag.Core = mag.CORE, gaps: list[float] | None = None,
                   spread: bool = False) -> float:
    """The winding window to scale, lying on its side: its height along x, its width along y. `layers` holds
    (turns, wire diameter in m, class) from the centre leg outwards; `gaps` the distance in m before each layer. With `spread` each layer is spread evenly over the window height, as the
    model of the transformer takes it; otherwise the wires of a layer lie side by side, centred."""
    x0 = (kit.lib.WIDTH - core.window_height * scale) / 2.0
    fig.rect(x0, y, core.window_height * scale, core.window_width * scale, "white")
    offset = 0.0
    for index, (turns, diameter, cls) in enumerate(layers):
        offset += (gaps[index] if gaps else 0.0)
        pitch = core.window_height / turns if spread or turns * diameter > core.window_height else diameter
        start = (core.window_height - turns * pitch) / 2.0 if turns * pitch < core.window_height else 0.0
        for k in range(turns):
            fig.disc(x0 + (start + (k + 0.5) * pitch) * scale, y + (offset + diameter / 2.0) * scale, diameter * scale / 2.0 - 0.6, cls)
        offset += diameter
    fig.rect(x0, y, core.window_height * scale, core.window_width * scale, "ink o")
    return x0


def fig_inductor_window() -> Figure:
    d = inductor()
    chk, core = d["checks"], d["core"]
    turns, diameter = d["steps"]["turns"]["value"], v(d["steps"]["wire"]["diameter"])
    per_layer = chk["turns_per_layer"]
    scale = 22.0e3     # canvas units per metre
    fig = Figure(126, T("The window decides how much copper fits, and the copper decides the resistance",
                        "窗口决定能放下多少铜，铜决定绕组电阻"),
                 T(f"The winding window to scale, {1e3 * v(core['window_height']):.0f} mm by {1e3 * v(core['window_width']):.1f} mm, with {turns} turns of "
                   f"{1e3 * diameter:.1f} mm wire; the centre leg is at the top",
                   f"按比例画出的绕组窗口，{1e3 * v(core['window_height']):.0f} mm \u00d7 {1e3 * v(core['window_width']):.1f} mm，绕 {turns} 匝 "
                   f"{1e3 * diameter:.1f} mm 的导线；上边是中柱一侧"),
                 T(f"A long rectangle, the winding window, with round wires drawn to scale inside it. A first layer of {per_layer} wires "
                   f"lies side by side along the upper edge, and a second layer of {turns - per_layer} wires lies below it. Together "
                   f"they fill {100 * v(chk['window_fill']):.0f} per cent of the window; the rest stays empty.",
                   f"一个长矩形表示绕组窗口，里面按比例画出圆导线。第一层 {per_layer} 根导线沿上边并排排列，第二层 {turns - per_layer} 根排在它下面。"
                   f"它们一共占窗口面积的 {100 * v(chk['window_fill']):.0f} %，其余部分空着。"))
    window_drawing(fig, 12.0, [(per_layer, diameter, "s2f"), (turns - per_layer, diameter, "s2f")], scale)
    fig.cursor = size("small") * 0.8
    fig.legend([("dot", "s2f", T(f"copper: {1e6 * v(chk['copper_area_in_the_window']):.1f} mm\u00b2 of {1e6 * v(core['window_area']):.1f} mm\u00b2, "
                                 f"{100 * v(chk['window_fill']):.0f} %", f"铜：{1e6 * v(core['window_area']):.1f} mm\u00b2 中占 "
                                 f"{1e6 * v(chk['copper_area_in_the_window']):.1f} mm\u00b2，{100 * v(chk['window_fill']):.0f} %"))])
    fig.note(T(f"winding resistance {1e3 * v(chk['winding_resistance']):.0f} m{OHM}, copper loss {v(chk['copper_loss']):.2f} W",
               f"绕组电阻 {1e3 * v(chk['winding_resistance']):.0f} m{OHM}，铜损 {v(chk['copper_loss']):.2f} W"))
    return fig


def fig_inductor_saturation() -> Figure:
    d = inductor()
    sat = d["saturation"]
    load, i_sat = v(sat["load_current"]), v(sat["saturation_current"])
    ripple = v(sat["ripple_without_saturation"])
    fig = Figure(214, T("Beyond saturation the inductance collapses, and the current shoots up within the same switching period",
                        "一旦饱和，电感量骤降，电流在同一个开关周期内急剧上冲"),
                 T(f"Inductor current of the cell over one period of 10 {MU}s at a load current of {load:.1f} A",
                   f"负载电流 {load:.1f} A 时开关单元的电感电流，一个 10 {MU}s 周期"),
                 T(f"Two curves of inductor current over one period. The dashed one, an inductor that never saturates, is a small triangle "
                   f"around {load:.1f} A. The solid one, the designed inductor, runs just below it at the start and the end of the period but "
                   f"rises to a sharp peak of {v(sat['peak_current']):.1f} A in the middle, where the current is above the saturation "
                   f"current of {i_sat:.2f} A, marked by a dashed horizontal line in a second colour.",
                   f"一个周期内电感电流的两条曲线。虚线是永不饱和的电感：围绕 {load:.1f} A 的小三角波。实线是设计的电感：在周期开始和结束时略低于虚线，"
                   f"但在中间电流超过 {i_sat:.2f} A 的饱和电流（水平虚线）时，冲到 {v(sat['peak_current']):.1f} A 的尖峰。"))
    plot = Plot(fig, 40, 10, 380, 150, (0.0, 10.0), (3.0, 8.8))
    plot.grid([4.0, 5.0, 6.0, 7.0, 8.0], ["4", "5", "6", "7", unit("8", "A")], zero=False)
    fig.line(plot.x, plot.py(i_sat), plot.x + plot.w, plot.py(i_sat), "s2 dash")
    plot.curve([(0.0, load - ripple / 2), (5.0, load + ripple / 2), (10.0, load - ripple / 2)], "sec dash")
    plot.curve([(10.0 * v(r["period"]), v(r["current"])) for r in sat["current"]], "s1 thick")
    plot.xticks([0, 2.5, 5, 7.5, 10], ["0", "2.5", "5", "7.5", f"10 {MU}s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"designed inductor: peak {v(sat['peak_current']):.1f} A", f"设计的电感：峰值 {v(sat['peak_current']):.1f} A")),
                ("dash", "sec", T(f"without saturation: peak {v(sat['peak_current_without_saturation']):.1f} A", f"不饱和时：峰值 {v(sat['peak_current_without_saturation']):.1f} A")),
                ("dash", "s2", T(f"saturation current {i_sat:.2f} A", f"饱和电流 {i_sat:.2f} A"))])
    return fig


# ------------------------------------------------------------------------------------------------ losses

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
    fig.text(6.0, s * 2.4, T(f"DC resistance {1e3 * v(row['dc_resistance']):.0f} m{OHM}, AC over DC {v(row['ac_factor']):.2f}",
                             f"直流电阻 {1e3 * v(row['dc_resistance']):.0f} m{OHM}，交流与直流电阻之比 {v(row['ac_factor']):.2f}"), "s secf")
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
            {"label": both(lambda: T("DC resistance", "直流电阻")), "value": both(lambda: f"{r_dc:.0f} m{OHM}")},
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


# ------------------------------------------------------------------------------------------------ transformer

@functools.lru_cache(maxsize=None)
def transformer() -> dict:
    return transformer_lab.analyse()


def fig_transformer_model() -> Figure:
    t = transformer()
    m = t["model_elements"]
    return kit.placeholder(
        "transformer-model",
        T("Three elements describe a transformer in a converter: an ideal transformer, a magnetising and a leakage inductance",
          "变换器中的变压器用三个元件描述：理想变压器、励磁电感和漏感"),
        T(f"Seen from the primary: turns ratio {v(m['turns_ratio']):.0f}, magnetising inductance {1e6 * v(m['magnetising_inductance']):.0f} {MU}H, "
          f"leakage inductance {1e6 * v(m['leakage_inductance']):.2f} {MU}H",
          f"折算到原边：匝比 {v(m['turns_ratio']):.0f}，励磁电感 {1e6 * v(m['magnetising_inductance']):.0f} {MU}H，漏感 {1e6 * v(m['leakage_inductance']):.2f} {MU}H"),
        T("A circuit. From the primary terminals a small inductor, the leakage inductance, lies in series. Behind it a larger "
          "inductor, the magnetising inductance, lies across the line, in parallel with the primary of an ideal transformer. The "
          "secondary of the ideal transformer leads to the secondary terminals.",
          "一个电路。从原边端子起串联一只小电感，即漏感。其后有一只较大的电感跨接在两线之间，即励磁电感，它与理想变压器的原边并联。"
          "理想变压器的副边接到副边端子。"),
        [T("leakage inductance in series", "串联的漏感"), T("magnetising inductance in parallel", "并联的励磁电感"),
         T("ideal transformer with the turns ratio", "变比等于匝比的理想变压器")])


def periods(rows: list[dict], key: str, scale: float = 10.0) -> list[tuple[float, float]]:
    return [(scale * v(r["period"]), v(r[key])) for r in rows]


def fig_transformer_flux() -> Figure:
    t = transformer()
    de = t["design"]
    b = 1e3 * v(de["peak_flux_density"])
    fig = Figure(262, T("The voltage and the time it lasts fix the swing of the flux, whatever the load", "电压及其持续时间决定磁通的摆幅，与负载无关"),
                 T(f"Primary voltage and flux density over two periods of 10 {MU}s; {de['primary_turns']} primary turns on {1e6 * mag.CORE.area:.0f} mm\u00b2",
                   f"两个 10 {MU}s 周期内的原边电压和磁通密度；原边 {de['primary_turns']} 匝，磁芯截面 {1e6 * mag.CORE.area:.0f} mm\u00b2"),
                 T(f"Two curves over two periods. Above, the primary voltage: a square wave between plus and minus "
                   f"{v(t['inputs']['primary_voltage']):.0f} V. Below, the flux density: a triangle that rises from minus {b:.0f} to plus {b:.0f} "
                   "millitesla while the voltage is positive and falls back while it is negative.",
                   f"两个周期内的两条曲线。上面是原边电压：在 +{v(t['inputs']['primary_voltage']):.0f} V 和 {MINUS}{v(t['inputs']['primary_voltage']):.0f} V 之间的方波。"
                   f"下面是磁通密度：电压为正时从 {MINUS}{b:.0f} mT 升到 +{b:.0f} mT，电压为负时降回去的三角波。"))
    top = Plot(fig, 40, 8, 380, 84, (0.0, 20.0), (-30.0, 30.0))
    top.grid([-24.0, 24.0], [f"{MINUS}24", unit("24", "V")])
    top.curve(periods(t["waveforms"], "primary_voltage"), "s1 thick")
    low = Plot(fig, 40, 122, 380, 86, (0.0, 20.0), (-125.0, 125.0))
    low.grid([-100.0, 100.0], [f"{MINUS}100", unit("100", "mT")])
    low.curve([(x, 1e3 * y) for x, y in periods(t["waveforms"], "flux_density")], "s2 thick")
    low.xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", f"20 {MU}s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("primary voltage", "原边电压")), ("line", "s2", T(f"flux density, peak {b:.0f} mT", f"磁通密度，峰值 {b:.0f} mT"))])
    return fig


def turns_row(n: int) -> dict:
    return next(r for r in transformer()["against_turns"] if r["primary_turns"] == n)


def fig_transformer_turns(n: int = 12) -> Figure:
    t, row = transformer(), turns_row(n)
    s = size("small")
    fig = Figure(s * 3.4 + 170.0 + s * 3.6,
                 T("More turns lower the core loss and raise the copper loss; the total is lowest where the two are of similar size",
                   "匝数增加，磁芯损耗下降，铜损上升；两者大小相近时总损耗最小"),
                 T(f"Losses of the transformer against the number of primary turns; {v(t['inputs']['power']):.0f} W at 100 kHz on the assumed core",
                   f"变压器损耗随原边匝数的变化；{v(t['inputs']['power']):.0f} W，100 kHz，假设的磁芯"),
                 T("Three curves against the number of primary turns from 8 to 20. The core loss falls steeply as the turns increase. The "
                   "copper loss rises. Their sum, drawn thick, falls at first, is lowest between 12 and 14 turns and rises again. A "
                   "marked point on the sum shows the number of turns that is selected.",
                   "原边匝数从 8 到 20 时的三条曲线。磁芯损耗随匝数增加急剧下降，铜损上升。粗线是两者之和：先下降，在 12 到 14 匝之间最低，"
                   "然后回升。和曲线上的标记点表示所选的匝数。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 170, (7.0, 21.0), (0.0, 0.66))
    plot.grid([0.2, 0.4, 0.6], ["0.2", "0.4", unit("0.6", "W")])
    plot.xaxis()
    rows = t["against_turns"]
    for key, cls in (("core_loss", "s1"), ("copper_loss", "s2"), ("total_loss", "s3 thick")):
        plot.curve([(r["primary_turns"], v(r[key])) for r in rows], cls)
    plot.fig.line(plot.px(n), plot.y, plot.px(n), plot.y + plot.h, "sec dot")
    plot.marker(n, v(row["total_loss"]), "s3f")
    plot.xticks([8, 10, 12, 14, 16, 20], ["8", "10", "12", "14", "16", "20"])
    fig.text(6.0, s * 1.0, T(f"{n} primary turns: peak {1e3 * v(row['peak_flux_density']):.0f} mT, total {v(row['total_loss']):.2f} W",
                             f"原边 {n} 匝：磁通密度峰值 {1e3 * v(row['peak_flux_density']):.0f} mT，总损耗 {v(row['total_loss']):.2f} W"), "s")
    fig.text(6.0, s * 2.4, T(f"core {v(row['core_loss']):.2f} W, copper {v(row['copper_loss']):.2f} W", f"磁芯 {v(row['core_loss']):.2f} W，铜 {v(row['copper_loss']):.2f} W"), "s secf")
    fig.cursor = s * 1.4
    fig.legend([("line", "s1", T("core loss", "磁芯损耗")), ("line", "s2", T("copper loss", "铜损")), ("line", "s3", T("total", "总损耗")),
                ("dot", "s3f", T("selected turns", "所选匝数"))])
    return fig


def transformer_turns_step(n: int) -> dict:
    row = turns_row(n)
    b, core, copper = 1e3 * v(row["peak_flux_density"]), v(row["core_loss"]), v(row["copper_loss"])
    return {
        "number": n,
        "value": both(lambda: T(f"{n} turns", f"{n} 匝")),
        "alt": both(lambda: T(f"{n} primary turns: the flux density peaks at {b:.0f} mT, the core loses {core:.2f} W and the windings {copper:.2f} W, "
                              f"{v(row['total_loss']):.2f} W together.",
                              f"原边 {n} 匝：磁通密度峰值 {b:.0f} mT，磁芯损耗 {core:.2f} W，绕组损耗 {copper:.2f} W，合计 {v(row['total_loss']):.2f} W。")),
        "readouts": [
            {"label": both(lambda: T("Peak flux density", "磁通密度峰值")), "value": both(lambda: f"{b:.0f} mT")},
            {"label": both(lambda: T("Core loss", "磁芯损耗")), "value": both(lambda: f"{core:.2f} W")},
            {"label": both(lambda: T("Copper loss", "铜损")), "value": both(lambda: f"{copper:.2f} W")},
        ],
    }


def fig_transformer_window() -> Figure:
    t = transformer()
    w, de, m = t["window"], t["design"], t["model_elements"]
    d1, g, d2 = v(w["primary_thickness"]), v(w["spacing"]), v(w["secondary_thickness"])
    scale = 22.0e3     # canvas units per metre
    fig = Figure(196, T("Between the two windings their fields add, and the energy stored there is the leakage inductance",
                        "两个绕组之间的磁场相互叠加，那里储存的能量就是漏感"),
                 T("The window to scale with the primary above the secondary, each spread over its long side; below, the field per ampere of primary "
                   "current against the distance from the centre leg (downwards in the drawing)",
                   "按比例画出的窗口，原边在上、副边在下；以及原边每安培电流产生的磁场沿窗口宽度方向（图中自上而下）的分布"),
                 T(f"Above, a long rectangle, the winding window, with a layer of {de['primary_turns']} round primary wires along its upper "
                   f"edge and, after a small distance, a layer of {de['secondary_turns']} thicker secondary wires. Below, the magnetic field "
                   "against the position across the window: it rises in a straight line through the primary layer, stays constant in the "
                   "space between the layers, and falls to zero through the secondary layer.",
                   f"上面是表示绕组窗口的长矩形：沿上边排着一层 {de['primary_turns']} 根原边圆导线，隔开一小段距离后是一层 {de['secondary_turns']} 根较粗的副边导线。"
                   "下面是磁场随窗口宽度方向位置的变化：穿过原边层时沿直线上升，在两层之间保持不变，穿过副边层时降到零。"))
    window_drawing(fig, 10.0, [(de["primary_turns"], d1, "s1f"), (de["secondary_turns"], d2, "s2f")], scale, gaps=[0.0, g], spread=True)
    peak = v(w["field_between_the_windings_per_ampere"])
    plot = Plot(fig, 40, 100.0, 380, 60, (0.0, 3.2), (0.0, 1.25 * peak))
    plot.grid([peak], [f"{peak:.0f}"])
    plot.xaxis()
    field = [(0.0, 0.0), (1e3 * d1, peak), (1e3 * (d1 + g), peak), (1e3 * (d1 + g + d2), 0.0), (3.2, 0.0)]
    plot.area(field[:4], "t1")
    plot.curve(field, "s3 thick")
    plot.xticks([0, 1, 2, 3], ["0", "1", "2", "3 mm"])
    fig.text(plot.x + plot.w, plot.y + plot.h + size("small") * 2.5, T("distance from the centre leg", "到中柱的距离"), "s secf", "end")
    fig.cursor = size("small") * 2.6
    fig.legend([("dot", "s1f", T("primary", "原边")), ("dot", "s2f", T("secondary", "副边")), ("line", "s3", T("field, in A/m per ampere", "磁场（每安培，A/m）"))])
    fig.note(T(f"leakage inductance seen from the primary: {1e6 * v(m['leakage_inductance']):.2f} {MU}H", f"折算到原边的漏感：{1e6 * v(m['leakage_inductance']):.2f} {MU}H"))
    return fig


def fig_transformer_currents() -> Figure:
    t = transformer()
    c = t["currents"]
    fig = Figure(262, T("The primary carries the load current of the secondary, scaled by the turns, plus a small magnetising current",
                        "原边电流等于按匝比折算的副边负载电流，再加上很小的励磁电流"),
                 T("Magnetising current and primary current over two periods; the load current is taken as a square wave",
                   "两个周期内的励磁电流和原边电流；负载电流按方波处理"),
                 T(f"Two curves over two periods. Above, the magnetising current: a triangle between minus and plus {v(c['magnetising_peak']):.2f} A, "
                   f"in step with the flux. Below, the primary current: a square wave of {v(c['load_seen_from_the_primary']):.2f} A with that "
                   f"triangle added, so that each half period slopes upwards to {v(c['primary_peak']):.2f} A.",
                   f"两个周期内的两条曲线。上面是励磁电流：在 {MINUS}{v(c['magnetising_peak']):.2f} A 和 +{v(c['magnetising_peak']):.2f} A 之间的三角波，与磁通同步。"
                   f"下面是原边电流：{v(c['load_seen_from_the_primary']):.2f} A 的方波叠加上这个三角波，所以每半个周期都向上倾斜，到 {v(c['primary_peak']):.2f} A。"))
    top = Plot(fig, 40, 8, 380, 84, (0.0, 20.0), (-0.3, 0.3))
    top.grid([-0.2, 0.2], [f"{MINUS}0.2", unit("0.2", "A")])
    top.curve(periods(t["waveforms"], "magnetising_current"), "s2 thick")
    low = Plot(fig, 40, 122, 380, 86, (0.0, 20.0), (-1.8, 1.8))
    low.grid([-1.0, 1.0], [f"{MINUS}1", unit("1", "A")])
    low.curve(periods(t["waveforms"], "primary_current"), "s1 thick")
    low.xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", f"20 {MU}s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T(f"magnetising current, peak {v(c['magnetising_peak']):.2f} A", f"励磁电流，峰值 {v(c['magnetising_peak']):.2f} A")),
                ("line", "s1", T(f"primary current, RMS {v(c['primary_rms']):.2f} A", f"原边电流，有效值 {v(c['primary_rms']):.2f} A"))])
    return fig


FIGURES = {
    "i1-core": fig_inductor_core,
    "i1-flux": fig_inductor_flux,
    "i1-gap": fig_inductor_gap,
    "i1-window": fig_inductor_window,
    "i1-saturation": fig_inductor_saturation,
    "m1-steinmetz": fig_loss_steinmetz,
    "m1-waveform": fig_loss_waveform,
    "m1-skin": fig_loss_skin,
    "m1-diameter": fig_loss_diameter,
    "m1-budget": fig_loss_budget,
    "t1-model": fig_transformer_model,
    "t1-flux": fig_transformer_flux,
    "t1-turns": fig_transformer_turns,
    "t1-window": fig_transformer_window,
    "t1-currents": fig_transformer_currents,
}

INTERACTIVE = {
    "i1-gap": {
        "parameter": {"id": "gap", "kind": "range", "label": lambda: T("Air gap", "气隙")},
        "steps": GAP_STEPS, "default": DESIGNED_GAP, "frame": fig_inductor_gap, "describe": inductor_gap_step,
    },
    "m1-diameter": {
        "parameter": {"id": "diameter", "kind": "range", "label": lambda: T("Wire diameter", "导线直径")},
        "steps": loss_lab.DIAMETERS, "default": 0.8e-3, "frame": fig_loss_diameter, "describe": loss_diameter_step,
    },
    "t1-turns": {
        "parameter": {"id": "turns", "kind": "range", "label": lambda: T("Primary turns", "原边匝数")},
        "steps": transformer_lab.TURNS, "default": 12, "frame": fig_transformer_turns, "describe": transformer_turns_step,
    },
}


def build() -> dict[str, str]:
    return kit.build(OUT, FIGURES, INTERACTIVE)


if __name__ == "__main__":
    kit.main(__doc__, OUT, "scripts/build_magnetics_figures.py", build())
