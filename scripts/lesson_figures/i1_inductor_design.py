"""Figures of the lesson inductor-design-step-by-step, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools
import figure_style

import inductor_design as inductor_lab  # noqa: E402
import magnetics_core as mag  # noqa: E402
from figure_tools import Figure, Plot, size, units, T, both, v, unit, narrow, MU, OMEGA, step_number
from _magnetics import window_drawing

OUT = "assets/power-electronics/magnetics"
PREFIX = "i1-"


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
        "number": step_number(gap),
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
    fig.note(T(f"winding resistance {1e3 * v(chk['winding_resistance']):.0f} m{OMEGA}, copper loss {v(chk['copper_loss']):.2f} W",
               f"绕组电阻 {1e3 * v(chk['winding_resistance']):.0f} m{OMEGA}，铜损 {v(chk['copper_loss']):.2f} W"))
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
    plot = Plot(fig, 40, 10, 380, 150, (0.0, 10.0), (3.0, 11.2))
    plot.grid([4.0, 6.0, 8.0, 10.0], ["4", "6", "8", unit("10", "A")], zero=False)
    fig.line(plot.x, plot.py(i_sat), plot.x + plot.w, plot.py(i_sat), "s2 dash")
    plot.curve([(0.0, load - ripple / 2), (5.0, load + ripple / 2), (10.0, load - ripple / 2)], "sec dash")
    plot.curve([(10.0 * v(r["period"]), v(r["current"])) for r in sat["current"]], "s1 thick")
    plot.xticks([0, 2.5, 5, 7.5, 10], ["0", "2.5", "5", "7.5", f"10 {MU}s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"designed inductor: peak {v(sat['peak_current']):.1f} A", f"设计的电感：峰值 {v(sat['peak_current']):.1f} A")),
                ("dash", "sec", T(f"without saturation: peak {v(sat['peak_current_without_saturation']):.1f} A", f"不饱和时：峰值 {v(sat['peak_current_without_saturation']):.1f} A")),
                ("dash", "s2", T(f"saturation current {i_sat:.2f} A", f"饱和电流 {i_sat:.2f} A"))])
    return fig


FIGURES = {
    "i1-core": fig_inductor_core,
    "i1-flux": fig_inductor_flux,
    "i1-gap": fig_inductor_gap,
    "i1-window": fig_inductor_window,
    "i1-saturation": fig_inductor_saturation,
}

INTERACTIVE = {
    "i1-gap": {
        "parameter": {"id": "gap", "kind": "range", "label": lambda: T("Air gap", "气隙")},
        "steps": GAP_STEPS, "default": DESIGNED_GAP, "frame": fig_inductor_gap, "describe": inductor_gap_step,
    },
}
