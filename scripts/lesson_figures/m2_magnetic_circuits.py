"""Figures of the lesson magnetic-circuits-and-inductance (m2-*), drawn from what labs/foundations/magnetic_circuits.py computes.

One figure can be stepped through on the website: the length of the air gap (m2-gap).

Original drawings: the sketch of a gapped core is plain geometry, with the gap drawn wider than it is, as the figure says, and nothing here is traced or redrawn from a book, paper, datasheet or website.
"""
from __future__ import annotations

import functools

import magnetic_circuits as magnetic_lab
from figure_tools import MU, OMEGA, Figure, Plot, T, both, num, size, sym, unit, units, v

OUT = "assets/foundations/fields-and-magnetics"
PREFIX = "m2-"
SQ = "\u00b2"
REL = "\u211b"  # script R, the reluctance
PHI = "\u03a6"


@functools.lru_cache(maxsize=None)
def magnetic() -> dict:
    return magnetic_lab.analyse()


def bar_row(fig: Figure, y: float, label: str, parts: list, scale: float, value: str) -> float:
    """A named horizontal bar of one or more parts with its value at its end; returns the baseline of the next row."""
    x, middle = 6.0, y + size("small") * 1.05
    fig.text(x, y, label, "s secf")
    for part, cls in parts:
        fig.fill_rect(x, middle - 5, part * scale, 10, cls, 2)
        x += part * scale
    fig.text(x + units(8), middle + size("small") * 0.35, value, "s num")
    return middle + 5 + size("small") * 1.7


def fig_gapped_core() -> Figure:
    d = magnetic()["design"]
    turns, gap, inductance = v(d["turns"]), 1e3 * v(d["gap_length"]), 1e6 * v(d["inductance"])
    path, area = 1e3 * v(magnetic()["inputs"]["path_length"]), 1e6 * v(magnetic()["inputs"]["area"])
    fig = Figure(214, T(f"{turns:.0f} turns and a gap of {gap:.2f} mm make {inductance:.0f} {MU}H", f"{turns:.0f} 匝加上 {gap:.2f} mm 的气隙，得到 {inductance:.0f} {MU}H"),
                 T(f"A core with a path of {path:.0f} mm and a cross-section of {area:.0f} mm{SQ}; the gap is drawn far wider than it is",
                   f"磁芯：磁路长度 {path:.0f} mm，截面积 {area:.0f} mm{SQ}；图中的气隙比实际宽得多"),
                 T(f"A sketch of a rectangular core with a window, seen from the front. A winding of {turns:.0f} turns sits on the left limb, drawn "
                   f"with a few turns. The right limb is cut by an air gap of {gap:.2f} millimetres, marked in yellow and drawn much wider than "
                   f"to scale. A dashed line with an arrow runs clockwise once round the core through both limbs and across the gap: the path of the flux. An arrow on the upper lead shows the current entering there. "
                   f"The inductance is {inductance:.0f} microhenries.",
                   f"带窗口的矩形磁芯的正面示意图。左柱上有 {turns:.0f} 匝绕组（只画了几匝）。右柱被 {gap:.2f} 毫米的气隙切断，用黄色标出，画得比实际宽得多。"
                   f"带箭头的虚线沿两根磁柱顺时针绕磁芯一周并穿过气隙，表示磁通的路径；上方引线上的箭头表示电流从那里流入。电感为 {inductance:.0f} 微亨。"))
    x0, y0, w, h, limb = 150.0, 14.0, 180.0, 160.0, 40.0
    fig.rect(x0, y0, w, h, "neutral f")
    fig.rect(x0 + limb, y0 + limb, w - 2 * limb, h - 2 * limb, "white f")
    fig.line(x0, y0, x0 + w, y0, "ink thin")
    fig.line(x0, y0 + h, x0 + w, y0 + h, "ink thin")
    fig.line(x0, y0, x0, y0 + h, "ink thin")
    fig.line(x0 + w, y0, x0 + w, y0 + h, "ink thin")
    fig.rect(x0 + limb, y0 + limb, w - 2 * limb, h - 2 * limb, "ink thin o")
    middle = y0 + h / 2
    fig.rect(x0 + w - limb - 1, middle - 5, limb + 2, 10, "accent f")
    fig.rect(x0 + limb / 2, y0 + limb / 2, w - limb, h - limb, "sec dash o", 8)
    fig.arrow(x0 + w / 2 - 8, y0 + limb / 2, x0 + w / 2 + 8, y0 + limb / 2, "sec", "secf")
    for k in range(7):
        y = y0 + limb + 8 + k * (h - 2 * limb - 16) / 6
        fig.line(x0 - 6, y, x0 + limb + 6, y, "s1 thick")
    for y in (y0 + limb + 8, y0 + h - limb - 8):
        fig.line(x0 - 6, y, x0 - 34, y, "s1 thick")
    # The current enters by the upper lead and crosses the front of the limb from left to right: by the right-hand rule
    # the flux then runs upward in this limb and clockwise round the core, as the arrow on the dashed path shows.
    fig.arrow(x0 - 34, y0 + limb + 8, x0 - 14, y0 + limb + 8, "s1 thick", "s1f")
    fig.text(x0 - 32, y0 + limb + 8 - units(7), sym("i"), "", raw=True)
    fig.text(x0 - 12, middle - size("title") * 0.2, T(f"{turns:.0f} turns", f"{turns:.0f} 匝"), "t", "end")
    fig.text(x0 + w / 2, middle + size("title") * 0.35, f"{inductance:.0f} {MU}H", "t", "middle")
    fig.line(x0 + w + 2, middle, x0 + w + 10, middle, "sec thin")
    fig.text(x0 + w + 14, middle + size("title") * 0.35, f"{gap:.2f} mm", "t")
    fig.cursor = size("small") * 0.6
    fig.legend([("line", "s1", T("winding; the current i enters by the upper lead", "绕组；电流 i 从上方引线流入")), ("box", "accent", T("air gap", "气隙")), ("dash", "sec", T("path and direction of the flux", "磁通的路径和方向"))])
    fig.note(T("The core and its figures are assumed and describe no product.", "磁芯及其数值为假设值，不对应任何产品。"))
    return fig


def fig_analogy() -> Figure:
    d = magnetic()["design"]
    mmf, reluctance, flux = v(d["ampere_turns_at_the_peak"]), v(d["reluctance_needed"]) / 1e6, 1e6 * v(d["peak_flux"])
    rows = [
        (T("what drives", "驱动的量"), T("voltage V, in V", "电压 V（V）"), T("ampere-turns N·i, in A", "安匝 N·i（A）")),
        (T("what flows", "流过的量"), T("current I, in A", "电流 I（A）"), T(f"flux {PHI}, in Wb", f"磁通 {PHI}（Wb）")),
        (T("what opposes", "阻碍的量"), T(f"resistance R, in {OMEGA}", f"电阻 R（{OMEGA}）"), T(f"reluctance {REL}, in A/Wb", f"磁阻 {REL}（A/Wb）")),
        (T("the law", "规律"), "V = R·I", f"N·i = {REL}·{PHI}"),
        (T("the energy", "能量"), T("becomes heat", "变成热"), T("is stored and returned", "被储存，又被取回")),
    ]
    pitch = size("small") * 1.35 + size("text") * 1.75
    head = size("title") * 1.5
    fig = Figure(head + pitch * len(rows) + 4, T("A magnetic circuit is solved like an electric one, but a reluctance stores energy where a resistance loses it",
                                                                 "磁路的解法与电路相同，但磁阻储存能量，电阻消耗能量"),
                 T("The two circuits side by side, quantity by quantity", "两种电路逐项对照"),
                 T(f"A comparison in two columns. In an electric circuit a voltage drives a current through a resistance. In a magnetic circuit "
                   f"the ampere-turns of a winding drive a flux through a reluctance. The last row is where the likeness ends: a resistance turns "
                   f"energy into heat, a reluctance stores it and gives it back. For the inductor of this lesson, {mmf:.0f} ampere-turns drive "
                   f"{flux:.1f} microwebers through {reluctance:.2f} million amperes per weber.",
                   f"分两栏的对照。电路中，电压驱动电流通过电阻；磁路中，绕组的安匝驱动磁通通过磁阻。最后一行是相似之处的尽头：电阻把能量变成热，"
                   f"磁阻把能量储存起来再交还。本课的电感中，{mmf:.0f} 安匝驱动 {flux:.1f} 微韦的磁通通过 {reluctance:.2f} MA/Wb 的磁阻。"))
    left, right = 12.0, 232.0
    fig.fill_rect(6, 2, 3, head + pitch * len(rows) - 6, "s1f")
    fig.fill_rect(226, 2, 3, head + pitch * len(rows) - 6, "s2f")
    y = size("title") * 1.0
    fig.text(left, y, T("Electric circuit", "电路"), "t")
    fig.text(right, y, T("Magnetic circuit", "磁路"), "t")
    y = head
    for k, (role, electric, magnet) in enumerate(rows):
        if k == len(rows) - 1:
            fig.rect(right - 3, y + size("small") * 1.35, 208, size("text") * 1.5, "accent f", 3)
        fig.text(left, y + size("small") * 1.0, role, "s secf")
        fig.text(right, y + size("small") * 1.0, role, "s secf")
        fig.text(left, y + size("small") * 1.35 + size("text") * 1.05, electric)
        fig.text(right, y + size("small") * 1.35 + size("text") * 1.05, magnet)
        y += pitch
    fig.cursor = size("small") * 0.3
    fig.note(T(f"This inductor at its peak current: {mmf:.0f} A = {reluctance:.2f} MA/Wb × {flux:.1f} {MU}Wb.",
               f"本课的电感在峰值电流时：{mmf:.0f} A = {reluctance:.2f} MA/Wb × {flux:.1f} {MU}Wb。"))
    return fig


def fig_reluctances() -> Figure:
    d = magnetic()["design"]
    core, gap, total = v(d["core_reluctance"]) / 1e6, v(d["gap_reluctance"]) / 1e6, v(d["reluctance_needed"]) / 1e6
    path, length = 1e3 * v(magnetic()["inputs"]["path_length"]), 1e3 * v(d["gap_length"])
    fig = Figure(size("small") * 12.5 + 40, T(f"{length:.2f} mm of air oppose the flux more than {path:.0f} mm of core",
                                  f"{length:.2f} mm 的空气对磁通的阻碍超过 {path:.0f} mm 的磁芯"),
                 T("Reluctance of the core, of the gap and of both in series, in MA/Wb (millions of amperes per weber)",
                   "磁芯、气隙以及两者串联的磁阻，单位 MA/Wb（百万安每韦伯）"),
                 T(f"Three horizontal bars. The core, {path:.0f} millimetres long, has a reluctance of {core:.2f} million amperes per weber. "
                   f"The air gap, {length:.2f} millimetres long, has {gap:.2f}. In series they add to {total:.2f}, drawn as the two bars end to end.",
                   f"三条横条。长 {path:.0f} 毫米的磁芯磁阻为 {core:.2f} MA/Wb；长 {length:.2f} 毫米的气隙磁阻为 {gap:.2f} MA/Wb；"
                   f"两者串联相加为 {total:.2f} MA/Wb，画成首尾相接的两段。"))
    y = size("small") * 1.0
    for label, parts, value in ((T(f"core, {path:.0f} mm long", f"磁芯，长 {path:.0f} mm"), [(core, "s1f")], core),
                                (T(f"air gap, {length:.2f} mm long", f"气隙，长 {length:.2f} mm"), [(gap, "s2f")], gap),
                                (T("both in series", "两者串联"), [(core, "s1f"), (gap, "s2f")], total)):
        y = bar_row(fig, y, label, parts, 300.0 / total, f"{value:.2f} MA/Wb")
    return fig


def gap_row(gap: float) -> dict:
    return min(magnetic()["against_gap"], key=lambda r: abs(v(r["gap"]) - gap))


def design_gap() -> float:
    return v(magnetic()["design"]["gap_length"])


def gap_steps() -> list[float]:
    return [v(r["gap"]) for r in magnetic()["against_gap"]]


def fig_gap(gap: float | None = None) -> Figure:
    m = magnetic()
    row = gap_row(design_gap() if gap is None else gap)
    g, inductance, peak = 1e3 * v(row["gap"]), 1e6 * v(row["inductance"]), v(row["peak_flux_density"])
    margin = num(v(row["margin_to_saturation"]), 2, "T", sign=True)
    turns, wanted, b_sat, i_peak = v(m["design"]["turns"]), 1e6 * v(m["inputs"]["inductance"]), v(m["inputs"]["saturation_flux_density"]), v(m["design"]["peak_current"])
    fig = Figure(262, T("A longer gap lowers the inductance and the flux density together: the gap is chosen for both",
                        "气隙加长，电感和磁通密度一起下降：气隙要兼顾两者来选"),
                 T(f"Above: inductance in {MU}H. Below: flux density a linear core would need at {i_peak:.1f} A, in tesla. Both against the gap length in mm, with {turns:.0f} turns",
                   f"上：电感（{MU}H）。下：线性磁芯在 {i_peak:.1f} A 时所需的磁通密度（T）。横轴为气隙长度（mm），匝数 {turns:.0f}"),
                 T(f"Two curves against the length of the air gap, from almost none to 1 millimetre, both falling steeply at first and then "
                   f"slowly. Above, the inductance, with a dashed line at the {wanted:.0f} microhenries wanted. Below, the flux density at the peak "
                   f"current of {i_peak:.1f} A, with a dashed line at the assumed saturation of {b_sat:.2f} tesla. A dot on each curve marks a gap of "
                   f"{g:.2f} millimetres: {inductance:.0f} microhenries and {peak:.2f} tesla.",
                   f"随气隙长度变化的两条曲线，气隙从接近零到 1 毫米，都是先快速下降再缓慢下降。上面是电感，虚线标出所需的 {wanted:.0f} 微亨；"
                   f"下面是峰值电流 {i_peak:.1f} A 时的磁通密度，虚线标出假设的饱和磁通密度 {b_sat:.2f} T。两条曲线上的圆点标出 {g:.2f} 毫米的气隙："
                   f"{inductance:.0f} 微亨和 {peak:.2f} T。"), fixed=True)
    curve = m["gap_curve"]
    x_max, l_max, b_max = 1.05, 700.0, 1.2
    top = Plot(fig, 40, 8, 380, 96, (0.0, x_max), (0.0, l_max))
    top.grid([200.0, 400.0, 600.0], ["200", "400", unit("600", f"{MU}H")])
    top.curve([(1e3 * v(r["gap"]), 1e6 * v(r["inductance"])) for r in curve if 1e6 * v(r["inductance"]) <= l_max], "s1 thick")
    top.xaxis()
    low = Plot(fig, 40, 132, 380, 96, (0.0, x_max), (0.0, b_max))
    fig.fill_rect(low.x, low.y, low.w, low.py(b_sat) - low.y, "t2")
    low.grid([0.4, 0.8, 1.2], ["0.4", "0.8", unit("1.2", "T")])
    low.curve([(1e3 * v(r["gap"]), v(r["peak_flux_density"])) for r in curve if v(r["peak_flux_density"]) <= b_max], "s2 thick")
    low.xaxis()
    low.xticks([0.0, 0.5, 1.0], ["0", "0.5", "1.0 mm"])
    for plot, value, text in ((top, wanted, T(f"wanted: {wanted:.0f} {MU}H", f"需要 {wanted:.0f} {MU}H")),
                              (low, b_sat, T(f"saturation: {b_sat:.2f} T", f"饱和：{b_sat:.2f} T"))):
        fig.line(plot.x, plot.py(value), plot.x + plot.w, plot.py(value), "sec dash")
        fig.text(plot.x + plot.w - units(4), plot.py(value) - size("small") * 0.45, text, "s secf", "end")
    top.marker(g, min(inductance, l_max), "s1f")
    low.marker(g, min(peak, b_max), "s2f")
    fig.text(top.x + top.w - units(4), top.y + size("text") * 1.0, T(f"gap {g:.2f} mm: {inductance:.0f} {MU}H", f"气隙 {g:.2f} mm：{inductance:.0f} {MU}H"), "num", "end")
    fig.text(low.x + low.w - units(4), low.y + size("text") * 1.0, T(f"at {i_peak:.1f} A: {peak:.2f} T, margin {margin}", f"{i_peak:.1f} A 时：{peak:.2f} T，裕量 {margin}"), "num", "end")
    return fig


def gap_step(gap: float) -> dict:
    m, row = magnetic(), gap_row(gap)
    g, inductance, peak, margin = 1e3 * v(row["gap"]), 1e6 * v(row["inductance"]), v(row["peak_flux_density"]), v(row["margin_to_saturation"])
    i_peak, b_sat = v(m["design"]["peak_current"]), v(m["inputs"]["saturation_flux_density"])
    signed = num(margin, 2, "T", sign=True)
    return {
        "number": round(g, 4),
        "value": both(lambda: f"{g:.2f} mm"),
        "alt": both(lambda: T(f"With a gap of {g:.2f} millimetres the inductance is {inductance:.0f} microhenries and the flux density at {i_peak:.1f} A is "
                              f"{peak:.2f} tesla, {'below' if row['below_saturation'] else 'above'} the assumed saturation of {b_sat:.2f} tesla.",
                              f"气隙 {g:.2f} mm 时，电感为 {inductance:.0f} {MU}H，{i_peak:.1f} A 时的磁通密度为 {peak:.2f} T，"
                              f"{'低于' if row['below_saturation'] else '高于'}假设的饱和磁通密度 {b_sat:.2f} T。")),
        "readouts": [
            {"label": both(lambda: T("Inductance", "电感")), "value": both(lambda: f"{inductance:.0f} {MU}H")},
            {"label": both(lambda: T("Peak flux density", "峰值磁通密度")), "value": both(lambda: f"{peak:.2f} T")},
            {"label": both(lambda: T("Margin to saturation", "距饱和的裕量")), "value": both(lambda: signed)},
        ],
    }


def fig_material() -> Figure:
    m = magnetic()
    s = m["saturation"]
    b_sat, mu_r = v(m["inputs"]["saturation_flux_density"]), v(m["inputs"]["relative_permeability"])
    rows = s["material_curve"]
    h_max, b_max = v(rows[-1]["field_strength"]), 0.45
    fig = Figure(226, T(f"A core follows the straight line only at first: near {b_sat:.2f} T it bends over",
                        f"磁芯只在开始时沿直线变化：接近 {b_sat:.2f} T 时曲线弯平"),
                 T("Flux density of the core material in tesla against field strength in amperes per metre (assumed curve)",
                   "磁芯材料的磁通密度（T）随磁场强度（A/m）的变化（假设的曲线）"),
                 T(f"A curve that leaves the origin along a straight dashed line, the linear core with a relative permeability of {mu_r:.0f}, then "
                   f"bends away below it and runs almost flat just under a horizontal dashed line at {b_sat:.2f} tesla. The bend is the knee: "
                   f"beyond it more field strength adds almost no flux.",
                   f"曲线从原点出发，起初沿一条倾斜的虚线（相对磁导率 {mu_r:.0f} 的线性磁芯）上升，随后向下弯离，在 {b_sat:.2f} T 的水平虚线下方几乎变平。"
                   f"弯曲处就是“膝点”：过了它，磁场强度再增加，磁通几乎不再增加。"))
    plot = Plot(fig, 40, 10, 380, 160, (0.0, h_max), (0.0, b_max))
    plot.grid([0.1, 0.2, 0.3, 0.4], ["0.1", "0.2", "0.3", unit("0.4", "T")])
    line = [(v(r["field_strength"]), v(r["linear_flux_density"])) for r in rows if v(r["linear_flux_density"]) <= b_max]
    plot.curve(line, "sec dash")
    fig.line(plot.x, plot.py(b_sat), plot.x + plot.w, plot.py(b_sat), "sec dash")
    fig.text(plot.x + plot.w - units(4), plot.py(b_sat) - size("small") * 0.45, f"{b_sat:.2f} T", "s secf", "end")
    plot.curve([(v(r["field_strength"]), v(r["flux_density"])) for r in rows], "s1 thick")
    plot.xaxis()
    plot.xticks([0.0, 200.0, 400.0], ["0", "200", "400 A/m"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("the core material (assumed, describes no product)", "磁芯材料（假设值，不对应任何产品）")),
                ("dash", "sec", T("a linear core, and the saturation flux density", "线性磁芯，以及饱和磁通密度"))])
    return fig


def fig_runaway() -> Figure:
    m = magnetic()
    u = m["saturation"]["under_constant_voltage"]
    rows, stop = u["curve"], u["stop"]
    t_stop, i_stop, i_linear = 1e6 * v(stop["time"]), v(stop["current"]), v(stop["linear_current"])
    volts, wanted = v(u["voltage"]), 1e6 * v(m["inputs"]["inductance"])
    fig = Figure(300, T(f"When the core saturates the inductance collapses and the current runs away: {i_stop:.0f} A where the linear inductor has {i_linear:.1f} A",
                        f"磁芯饱和时电感骤降，电流失控：线性电感只有 {i_linear:.1f} A 的时刻，实际电流已达 {i_stop:.0f} A"),
                 T(f"Above: current of the inductor with {volts:.0f} V across it, in amperes. Below: its inductance in {MU}H. Time in {MU}s",
                   f"上：电感两端加 {volts:.0f} V 时的电流（A）。下：它的电感（{MU}H）。横轴为时间（{MU}s）"),
                 T(f"Two panels over {t_stop:.1f} microseconds. Above, a dashed straight ramp is the current of a linear inductor of {wanted:.0f} "
                   f"microhenries with {volts:.0f} V across it. The current with the saturating core follows the ramp closely at first, then rises "
                   f"above it and turns almost vertical, reaching {i_stop:.0f} A where the ramp is at {i_linear:.1f} A. Below, the inductance stays "
                   f"near {wanted:.0f} microhenries, sags, and then falls to almost nothing.",
                   f"{t_stop:.1f} 微秒内的两幅图。上图中，倾斜的虚线是 {wanted:.0f} 微亨线性电感加 {volts:.0f} V 时的电流；磁芯会饱和时，电流起初紧贴这条直线，"
                   f"随后高出它并几乎垂直上升，在直线只到 {i_linear:.1f} A 的时刻达到 {i_stop:.0f} A。下图中，电感先保持在 {wanted:.0f} 微亨附近，"
                   f"逐渐下降，最后跌到几乎为零。"))
    top = Plot(fig, 40, 8, 380, 128, (0.0, t_stop * 1.04), (0.0, i_stop * 1.08))
    top.grid([i_stop / 4, i_stop / 2, 3 * i_stop / 4, i_stop], [f"{i_stop / 4:.1f}", f"{i_stop / 2:.0f}", f"{3 * i_stop / 4:.1f}", unit(f"{i_stop:.0f}", "A")])
    top.curve([(0.0, 0.0), (t_stop, i_linear)], "sec dash")
    top.curve([(1e6 * v(r["time"]), v(r["current"])) for r in rows], "s1 thick")
    top.marker(t_stop, i_linear, "secf")
    top.marker(t_stop, i_stop, "s1f")
    top.label(t_stop, i_linear, f"{i_linear:.1f} A", "end", dx=-units(2), dy=size("small") * 1.7)
    top.label(t_stop, i_stop, f"{i_stop:.0f} A", "end", dx=-units(9), dy=size("small") * 0.35)
    top.xaxis()
    low = Plot(fig, 40, 166, 380, 84, (0.0, t_stop * 1.04), (0.0, wanted * 1.2))
    low.grid([wanted / 2, wanted], [f"{wanted / 2:.0f}", unit(f"{wanted:.0f}", f"{MU}H")])
    low.curve([(1e6 * v(r["time"]), 1e6 * v(r["inductance"])) for r in rows], "s2 thick")
    low.xaxis()
    low.xticks([0.0, 10.0, 20.0, 30.0, 40.0], ["0", "10", "20", "30", f"40 {MU}s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("current with the saturating core", "磁芯会饱和时的电流")),
                ("dash", "sec", T("current of a linear inductor", "线性电感的电流")),
                ("line", "s2", T("inductance for a small change of current", "对电流小变化而言的电感"))])
    return fig


FIGURES = {
    "m2-gapped-core": fig_gapped_core,
    "m2-analogy": fig_analogy,
    "m2-reluctances": fig_reluctances,
    "m2-gap": fig_gap,
    "m2-material": fig_material,
    "m2-runaway": fig_runaway,
}

INTERACTIVE = {
    "m2-gap": {
        "parameter": {"id": "gap-length", "kind": "range", "label": lambda: T("Length of the air gap", "气隙长度")},
        "steps": gap_steps(), "default": design_gap(), "frame": fig_gap, "describe": gap_step,
    },
}
