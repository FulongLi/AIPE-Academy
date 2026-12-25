"""Draw the figures of the two Foundations lessons on fields and magnetic circuits, from the numbers their labs compute.

    fields-flux-and-induction             m1-*   labs/foundations/fields_and_induction.py
    magnetic-circuits-and-inductance      m2-*   labs/foundations/magnetic_circuits.py

Every figure is written in English and Chinese, wide (720 px) and narrow (290 px), in the shared AIPE figure style
(scripts/figure_style.py). Two figures can be stepped through on the website: the turns of a second winding
(m1-turns) and the length of the air gap (m2-gap). Original drawings: the sketches of a ring, of two plates and of a
gapped core are plain geometry, and nothing here is traced or redrawn from a book, paper, datasheet or website.

    python scripts/build_field_figures.py           write the figures
    python scripts/build_field_figures.py --check   fail if a committed figure differs from the drawing code
"""
from __future__ import annotations

import functools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/foundations"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import fields_and_induction as fields_lab  # noqa: E402
import magnetic_circuits as magnetic_lab  # noqa: E402
import lesson_figures as kit  # noqa: E402
from figure_style import Figure, Plot, size, sym, units  # noqa: E402
from lesson_figures import MINUS, MU, T, both, unit, v  # noqa: E402

OUT = "assets/foundations/fields-and-magnetics"
PM = "\u00b1"
SQ = "\u00b2"
REL = "\u211b"  # script R, the reluctance
PHI = "\u03a6"


@functools.lru_cache(maxsize=None)
def fields() -> dict:
    return fields_lab.analyse()


@functools.lru_cache(maxsize=None)
def magnetic() -> dict:
    return magnetic_lab.analyse()


def narrow() -> bool:
    return kit.lib.EDITION == "narrow"


def line_height(factor: float = 1.5) -> float:
    return size("text") * factor


def bar_row(fig: Figure, y: float, label: str, parts: list, scale: float, value: str) -> float:
    """A named horizontal bar of one or more parts with its value at its end; returns the baseline of the next row."""
    x, middle = 6.0, y + size("small") * 1.05
    fig.text(x, y, label, "s secf")
    for part, cls in parts:
        fig.fill_rect(x, middle - 5, part * scale, 10, cls, 2)
        x += part * scale
    fig.text(x + units(8), middle + size("small") * 0.35, value, "s num")
    return middle + 5 + size("small") * 1.7


# ----------------------------------------------------------------------------- lesson 1: fields, flux and induction

def fig_linkage() -> Figure:
    d = fields()
    volts, half, swing = v(d["inputs"]["voltage"]), 1e6 * v(d["inputs"]["half_period"]), 1e6 * v(d["flux_linkage"]["swing"])
    fig = Figure(292, T(f"The area under the voltage of a coil is the change of its flux linkage: {swing:.0f} {MU}V·s up, then {swing:.0f} {MU}V·s down",
                        f"线圈电压曲线下方的面积就是磁链的变化量：先增加 {swing:.0f} {MU}V·s，再减少 {swing:.0f} {MU}V·s"),
                 T(f"Above: the voltage across the inductor, in volts. Below: the change of its flux linkage, in {MU}V·s",
                   f"上：电感两端的电压（V）。下：磁链的变化量（{MU}V·s）"),
                 T(f"Two curves over one period of {2 * half:.0f} microseconds. Above, the voltage across the inductor: plus {volts:.0f} V for "
                   f"{half:.0f} microseconds, then minus {volts:.0f} V. Below, the flux linkage of the coil, counted from its value at the start: "
                   f"it rises in a straight line by {swing:.0f} microvolt-seconds and falls back to where it began.",
                   f"一个 {2 * half:.0f} 微秒周期内的两条曲线。上面是电感两端的电压：先是 +{volts:.0f} V 持续 {half:.0f} 微秒，再是 {MINUS}{volts:.0f} V。"
                   f"下面是线圈的磁链（从周期起点的值算起）：沿直线上升 {swing:.0f} 微伏秒，再降回起点。"))
    rows = d["flux_linkage"]["curve"]
    top = Plot(fig, 40, 8, 380, 96, (0.0, 2 * half), (-1.4 * volts, 1.4 * volts))
    top.grid([-volts, volts], [f"{MINUS}{volts:.0f}", unit(f"{volts:.0f}", "V")])
    top.area([(0.0, volts), (half, volts)], "t1")
    top.area([(half, -volts), (2 * half, -volts)], "t2")
    top.steps([(0.0, volts), (half, -volts), (2 * half, -volts)], "s1 thick")
    top.label(half / 2, volts / 2, f"+{swing:.0f} {MU}V·s", "middle", dy=size("small") * 0.35)
    top.label(1.5 * half, -volts / 2, f"{MINUS}{swing:.0f} {MU}V·s", "middle", dy=size("small") * 0.35)
    low = Plot(fig, 40, 136, 380, 104, (0.0, 2 * half), (0.0, 1.3 * swing))
    low.grid([swing / 2, swing], [f"{swing / 2:.0f}", unit(f"{swing:.0f}", f"{MU}V·s")])
    low.curve([(1e6 * v(r["time"]), 1e6 * v(r["flux_linkage_change"])) for r in rows], "s2 thick")
    low.marker(half, swing)
    low.xaxis()
    low.xticks([0.0, half, 2 * half], ["0", f"{half:.0f}", f"{2 * half:.0f} {MU}s"])
    fig.line(top.px(half), top.y, top.px(half), low.y + low.h, "sec dot")
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("voltage across the coil", "线圈两端的电压")),
                ("line", "s2", T("flux linkage: the area under the voltage so far", "磁链：到当前时刻为止电压曲线下方的面积"))])
    return fig


def fig_plates() -> Figure:
    d = fields()
    volts, gap = v(d["inputs"]["plate_voltage"]), 1e6 * v(d["inputs"]["thickness"])
    field, strength = v(d["electric_field"]["field"]) / 1e6, v(d["inputs"]["strength"]) / 1e6
    fig = Figure(260, T(f"Between two plates the field is the voltage divided by the distance: {field:.0f} V/{MU}m here",
                        f"两块极板之间的电场等于电压除以距离：这里是 {field:.0f} V/{MU}m"),
                 T(f"Two plates {gap:.0f} {MU}m apart with {volts:.0f} V between them; the bars compare the field with what an assumed dielectric withstands",
                   f"相距 {gap:.0f} {MU}m 的两块极板，之间加 {volts:.0f} V；横条把电场与一种假设的介质能承受的电场作比较"),
                 T(f"A sketch of two flat plates seen from the side, the upper one positive. Arrows of equal length point from the upper plate to "
                   f"the lower one: the electric field, the same everywhere between the plates. With {volts:.0f} V across {gap:.0f} micrometres it "
                   f"is {field:.0f} volts per micrometre. Two bars below compare it with an assumed dielectric that withstands {strength:.0f} volts per micrometre.",
                   f"两块平行极板的侧视示意图，上极板为正。等长的箭头从上极板指向下极板，表示极板间处处相同的电场。{volts:.0f} V 加在 {gap:.0f} 微米上，"
                   f"电场为 {field:.0f} V/μm。下方两条横条把它与一种假设的介质能承受的 {strength:.0f} V/μm 作比较。"))
    x0, x1, top, bottom = 34.0, 196.0, 22.0, 104.0
    fig.fill_rect(x0, top - 7, x1 - x0, 7, "inkf")
    fig.fill_rect(x0, bottom, x1 - x0, 7, "inkf")
    for k in range(6):
        x = x0 + 16 + k * (x1 - x0 - 32) / 5
        fig.arrow(x, top + 5, x, bottom - 4, "s2", "s2f")
    fig.text(x0 - 8, top - 1, "+", "", "end")
    fig.text(x0 - 8, bottom + 8, MINUS, "", "end")
    fig.line(x1 + 12, top, x1 + 12, bottom, "sec thin")
    for y in (top, bottom):
        fig.line(x1 + 7, y, x1 + 17, y, "sec thin")
    fig.text(x1 + 22, (top + bottom) / 2 + size("text") * 0.35, sym("d"), "", raw=True)
    column, y = 250.0, top + size("text") * 0.6
    for markup in (sym("V") + f" = {volts:.0f} V", sym("d") + f" = {gap:.0f} {MU}m",
                   sym("E") + " = " + sym("V") + "/" + sym("d") + f" = {field:.0f} V/{MU}m"):
        fig.text(column, y, markup, "", raw=True)
        y += line_height(1.7)
    y = bottom + 7 + size("small") * 2.1
    for value, cls, label in ((field, "s2f", T("field between the plates", "极板间的电场")),
                              (strength, "secf", T("what the dielectric withstands", "介质能承受的电场"))):
        y = bar_row(fig, y, label, [(value, cls)], 300.0 / strength, f"{value:.0f} V/{MU}m")
    fig.note(T("The dielectric and its figures are assumed and describe no product.", "介质及其数值为假设值，不对应任何产品。"))
    return fig


def fig_ring() -> Figure:
    d = fields()
    turns, current, path = v(d["inputs"]["turns"]), v(d["inputs"]["current"]), 1e3 * v(d["inputs"]["path_length"])
    area, h = 1e6 * v(d["inputs"]["area"]), v(d["core"]["at_the_average_current"]["field_strength"])
    fig = Figure(214, T(f"A current round a closed path makes a magnetic field along it: {h:.0f} A/m in this ring",
                        f"环绕闭合路径的电流沿这条路径产生磁场：这个磁环里是 {h:.0f} A/m"),
                 T("A ring core with a winding; the field strength is the ampere-turns divided by the length of the path",
                   "带绕组的环形磁芯；磁场强度等于安匝数除以路径长度"),
                 T(f"A sketch of a ring-shaped core seen from the front. A winding covers part of the ring at the left, drawn with a few turns; "
                   f"it has {turns:.0f} turns and carries {current:.1f} A. A dashed circle through the middle of the ring is the closed path, "
                   f"{path:.0f} millimetres long, with an arrow that runs clockwise. An arrow on the upper lead shows the current entering there. The field strength along it is {turns:.0f} times {current:.1f} A divided by that length: {h:.0f} amperes per metre.",
                   f"环形磁芯的正面示意图。左侧一段磁环上绕有绕组（只画了几匝），共 {turns:.0f} 匝，电流 {current:.1f} A。穿过磁环中部的虚线圆是闭合路径，"
                   f"长 {path:.0f} 毫米，箭头为顺时针方向；上方引线上的箭头表示电流从那里流入。沿这条路径的磁场强度等于 {turns:.0f} 乘以 {current:.1f} A 再除以路径长度：{h:.0f} A/m。"))
    cx, cy, outer, inner = 112.0, 98.0, 78.0, 46.0
    mean = (outer + inner) / 2
    fig.disc(cx, cy, outer, "neutral")
    fig.disc(cx, cy, inner, "white")
    fig.circle(cx, cy, outer, "ink thin")
    fig.circle(cx, cy, inner, "ink thin")
    fig.circle(cx, cy, mean, "sec dash")
    fig.arrow(cx - 6, cy - mean, cx + 8, cy - mean, "sec", "secf")
    angles = [math.radians(a) for a in range(132, 229, 16)]
    for a in angles:
        fig.line(cx + (inner - 6) * math.cos(a), cy - (inner - 6) * math.sin(a), cx + (outer + 6) * math.cos(a), cy - (outer + 6) * math.sin(a), "s1 thick")
    for a in (angles[0], angles[-1]):
        x, y = cx + (outer + 6) * math.cos(a), cy - (outer + 6) * math.sin(a)
        fig.line(x, y, 8, y, "s1 thick")
    # The current enters by the upper lead and crosses the front of the ring from its outer to its inner edge: by the
    # right-hand rule the field then runs clockwise, as the arrow on the dashed path shows.
    entry = cy - (outer + 6) * math.sin(angles[0])
    fig.arrow(8, entry, 30, entry, "s1 thick", "s1f")
    fig.text(10, entry - units(7), sym("i"), "", raw=True)
    column, y = 216.0, 30.0 + size("text") * 0.6
    for markup in (sym("N") + f" = {turns:.0f} " + T("turns", "匝"), sym("i") + f" = {current:.1f} A", sym("l") + f" = {path:.0f} mm",
                   sym("A") + f" = {area:.0f} mm{SQ}",
                   sym("H") + " = " + sym("N") + sym("i") + "/" + sym("l") + f" = {h:.0f} A/m"):
        fig.text(column, y, markup, "", raw=True)
        y += line_height(1.7)
    fig.cursor = size("small") * 0.6
    fig.legend([("line", "s1", T("winding of N turns; the current i enters by the upper lead", "N 匝绕组；电流 i 从上方引线流入")),
                ("dash", "sec", T("closed path of length l through the core, of cross-section A; its arrow is the direction of the field", "磁芯内长度为 l 的闭合路径，截面积为 A；箭头是磁场的方向"))])
    fig.note(T("The core and its figures are assumed and describe no product.", "磁芯及其数值为假设值，不对应任何产品。"))
    return fig


def fig_permeability() -> Figure:
    d = fields()
    at = d["core"]["at_the_average_current"]
    h, b, air, mu_r = v(at["field_strength"]), v(at["flux_density"]), 1e3 * v(at["flux_density_in_air"]), v(d["core"]["relative_permeability"])
    fig = Figure(226, T(f"The same field strength gives {b:.3f} T in the core and {air:.2f} mT in air",
                        f"同样的磁场强度，在磁芯中得到 {b:.3f} T，在空气中只有 {air:.2f} mT"),
                 T("Flux density in tesla against field strength in amperes per metre, for the core and for air",
                   "磁芯和空气的磁通密度（T）随磁场强度（A/m）的变化"),
                 T(f"Two straight lines from the origin. The steep one is the core, with a relative permeability of {mu_r:.0f}: at {h:.0f} amperes "
                   f"per metre it reaches {b:.3f} tesla. The other is air and can hardly be told from the horizontal axis: at the same field "
                   f"strength it reaches only {air:.2f} millitesla.",
                   f"从原点出发的两条直线。陡的一条是磁芯，相对磁导率为 {mu_r:.0f}：在 {h:.0f} A/m 时达到 {b:.3f} T。另一条是空气，几乎与横轴重合："
                   f"同样的磁场强度下只有 {air:.2f} mT。"))
    plot = Plot(fig, 40, 10, 380, 160, (0.0, 1.1 * h), (0.0, 0.44))
    plot.grid([0.1, 0.2, 0.3, 0.4], ["0.1", "0.2", "0.3", unit("0.4", "T")])
    plot.curve([(0.0, 0.0), (h, b)], "s1 thick")
    plot.curve([(0.0, 0.0), (h, air / 1e3)], "s2 thick")
    plot.marker(h, b, "s1f")
    plot.marker(h, air / 1e3, "s2f")
    plot.label(h, b, f"{b:.3f} T", "end", dx=-units(9), dy=-units(3))
    plot.label(h, 0.0, f"{air:.2f} mT", "end", dx=-units(9), dy=-units(9))
    plot.xticks([0.0, h / 2, h], ["0", f"{h / 2:.0f}", f"{h:.0f} A/m"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"core, relative permeability {mu_r:.0f} (assumed)", f"磁芯，相对磁导率 {mu_r:.0f}（假设值）")),
                ("line", "s2", T("air", "空气"))])
    return fig


def fig_flux_current() -> Figure:
    d = fields()
    swing, core = d["core"]["swing"], d["core"]["at_the_average_current"]
    turns, half = v(d["inputs"]["turns"]), 1e6 * v(d["inputs"]["half_period"])
    low_i, high_i = v(swing["lowest_current"]), v(swing["highest_current"])
    low_f, high_f = 1e6 * v(d["flux_linkage"]["lowest"]) / turns, 1e6 * v(d["flux_linkage"]["highest"]) / turns
    rows = d["flux_linkage"]["curve"]
    fig = Figure(292, T(f"Flux and current rise and fall together: {1e6 * v(swing['flux']):.0f} {MU}Wb of flux for {v(swing['current']):.1f} A of current",
                        f"磁通与电流同升同降：电流变化 {v(swing['current']):.1f} A，磁通变化 {1e6 * v(swing['flux']):.0f} {MU}Wb"),
                 T(f"Above: the flux in the core, in {MU}Wb. Below: the current of the winding, in amperes. Neither axis starts at zero", f"上：磁芯中的磁通（{MU}Wb）。下：绕组电流（A）。两个纵轴都不从零开始"),
                 T(f"Two triangular curves of the same shape over one period of {2 * half:.0f} microseconds. Above, the flux in the core rises from "
                   f"{low_f:.2f} to {high_f:.2f} microwebers and falls back. Below, the current rises from {low_i:.1f} A to {high_i:.1f} A and falls "
                   f"back. At the average current of {v(d['inputs']['current']):.1f} A the flux is {1e6 * v(core['flux']):.2f} microwebers.",
                   f"一个 {2 * half:.0f} 微秒周期内形状相同的两条三角波。上面是磁芯中的磁通，从 {low_f:.2f} 微韦升到 {high_f:.2f} 微韦再降回；"
                   f"下面是电流，从 {low_i:.1f} A 升到 {high_i:.1f} A 再降回。平均电流 {v(d['inputs']['current']):.1f} A 时磁通为 {1e6 * v(core['flux']):.2f} 微韦。"))
    span_f, span_i = high_f - low_f, high_i - low_i
    top = Plot(fig, 40, 8, 380, 100, (0.0, 2 * half), (low_f - 0.35 * span_f, high_f + 0.35 * span_f))
    top.grid([low_f, high_f], [f"{low_f:.2f}", f"{high_f:.2f}"], zero=False)
    top.curve([(1e6 * v(r["time"]), 1e6 * v(r["flux_linkage"]) / turns) for r in rows], "s2 thick")
    low = Plot(fig, 40, 140, 380, 100, (0.0, 2 * half), (low_i - 0.35 * span_i, high_i + 0.35 * span_i))
    low.grid([low_i, high_i], [f"{low_i:.1f}", unit(f"{high_i:.1f}", "A")], zero=False)
    low.curve([(1e6 * v(r["time"]), v(r["current"])) for r in rows], "s1 thick")
    low.xaxis()
    low.xticks([0.0, half, 2 * half], ["0", f"{half:.0f}", f"{2 * half:.0f} {MU}s"])
    fig.line(top.px(half), top.y, top.px(half), low.y + low.h, "sec dot")
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T(f"flux in the core, {MU}Wb", f"磁芯中的磁通（{MU}Wb）")), ("line", "s1", T("current of the winding, A", "绕组电流（A）"))])
    return fig


def turns_row(secondary: int) -> dict:
    return {round(v(r["turns"])): r for r in fields()["two_windings"]["against_secondary_turns"]}[secondary]


def fig_turns(secondary: int = 10) -> Figure:
    d = fields()
    w = d["two_windings"]
    primary, volts, per_turn, half = v(w["primary_turns"]), v(w["primary_voltage"]), v(w["volts_per_turn"]), 1e6 * v(d["inputs"]["half_period"])
    out = v(turns_row(secondary)["voltage"])
    fig = Figure(214, T("Every turn on the core gets the same voltage, so the voltages of two windings are in the ratio of their turns",
                        "磁芯上每一匝得到的电压相同，所以两个绕组的电压之比等于匝数之比"),
                 T(f"Voltage of a primary winding of {primary:.0f} turns and of a secondary winding on the same core, in volts",
                   f"同一磁芯上 {primary:.0f} 匝的一次绕组和二次绕组的电压（V）"),
                 T(f"Two rectangular voltages over one period of {2 * half:.0f} microseconds, positive in the first half and negative in the second. "
                   f"The primary winding of {primary:.0f} turns has plus and minus {volts:.0f} V. The secondary winding, drawn here with {secondary} turns, "
                   f"has plus and minus {out:.0f} V: {per_turn:.1f} V for every turn.",
                   f"一个 {2 * half:.0f} 微秒周期内的两个矩形电压，前半周期为正，后半周期为负。{primary:.0f} 匝的一次绕组电压为 ±{volts:.0f} V；"
                   f"二次绕组（图中为 {secondary} 匝）电压为 ±{out:.0f} V：每匝 {per_turn:.1f} V。"), fixed=True)
    top = max(v(r["voltage"]) for r in w["against_secondary_turns"])
    plot = Plot(fig, 40, 10, 380, 172, (0.0, 2 * half), (-1.18 * top, 1.18 * top))
    ticks = [-top, -top * 2 / 3, -top / 3, top / 3, top * 2 / 3, top]
    plot.grid(ticks, [f"{t:.0f}".replace("-", MINUS) for t in ticks[:-1]] + [unit(f"{top:.0f}", "V")])
    plot.steps([(0.0, out), (half, -out), (2 * half, -out)], "s2 thick")
    plot.steps([(0.0, volts), (half, -volts), (2 * half, -volts)], "s1 dash thick")
    plot.xticks([0.0, half, 2 * half], ["0", f"{half:.0f}", f"{2 * half:.0f} {MU}s"])
    # The two windings are named in the quarter of the plot that no curve crosses, each behind a short line of its colour.
    x, y = plot.px(half) + units(10), plot.y + size("small") * 1.3
    for cls, turns, value in (("s1 dash thick", primary, volts), ("s2 thick", secondary, out)):
        fig.line(x, y - size("small") * 0.32, x + units(22), y - size("small") * 0.32, cls)
        fig.text(x + units(28), y, T(f"{turns:.0f} turns: {PM}{value:.0f} V", f"{turns:.0f} 匝：{PM}{value:.0f} V"), "s num")
        y += size("small") * 1.5
    fig.text(plot.px(half) - units(10), plot.py(-top * 5 / 6) + size("small") * 0.35, T(f"{per_turn:.1f} V per turn", f"每匝 {per_turn:.1f} V"), "s secf", "end")
    return fig


def turns_step(secondary: int) -> dict:
    w = fields()["two_windings"]
    primary, per_turn, out = v(w["primary_turns"]), v(w["volts_per_turn"]), v(turns_row(secondary)["voltage"])
    return {
        "number": secondary,
        "value": both(lambda: T(f"{secondary} turns", f"{secondary} 匝")),
        "alt": both(lambda: T(f"A secondary winding of {secondary} turns beside the primary winding of {primary:.0f} turns: its rectangular voltage is "
                              f"plus and minus {out:.0f} V, against plus and minus {v(w['primary_voltage']):.0f} V of the primary.",
                              f"二次绕组 {secondary} 匝，一次绕组 {primary:.0f} 匝：二次侧的矩形电压为 ±{out:.0f} V，一次侧为 ±{v(w['primary_voltage']):.0f} V。")),
        "readouts": [
            {"label": both(lambda: T("Turns ratio, secondary : primary", "匝数比（二次 : 一次）")), "value": both(lambda: f"{secondary} : {primary:.0f}")},
            {"label": both(lambda: T("Secondary voltage", "二次电压")), "value": both(lambda: f"{PM}{out:.0f} V")},
            {"label": both(lambda: T("Voltage per turn", "每匝电压")), "value": both(lambda: f"{per_turn:.1f} V")},
        ],
    }


# ----------------------------------------------------------------------------- lesson 2: magnetic circuits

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
        (T("what opposes", "阻碍的量"), T(f"resistance R, in {kit.OMEGA}", f"电阻 R（{kit.OMEGA}）"), T(f"reluctance {REL}, in A/Wb", f"磁阻 {REL}（A/Wb）")),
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
    fig.text(low.x + low.w - units(4), low.y + size("text") * 1.0, T(f"at {i_peak:.1f} A: {peak:.2f} T", f"{i_peak:.1f} A 时：{peak:.2f} T"), "num", "end")
    return fig


def gap_step(gap: float) -> dict:
    m, row = magnetic(), gap_row(gap)
    g, inductance, peak, margin = 1e3 * v(row["gap"]), 1e6 * v(row["inductance"]), v(row["peak_flux_density"]), v(row["margin_to_saturation"])
    i_peak, b_sat = v(m["design"]["peak_current"]), v(m["inputs"]["saturation_flux_density"])
    signed = f"{margin:+.2f} T".replace("-", MINUS)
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
    "m1-linkage": fig_linkage,
    "m1-plates": fig_plates,
    "m1-ring": fig_ring,
    "m1-permeability": fig_permeability,
    "m1-flux-current": fig_flux_current,
    "m2-gapped-core": fig_gapped_core,
    "m2-analogy": fig_analogy,
    "m2-reluctances": fig_reluctances,
    "m2-material": fig_material,
    "m2-runaway": fig_runaway,
}

INTERACTIVE = {
    "m1-turns": {
        "parameter": {"id": "secondary-turns", "kind": "range", "label": lambda: T("Turns of the secondary winding", "二次绕组的匝数")},
        "steps": [round(v(r["turns"])) for r in fields()["two_windings"]["against_secondary_turns"]],
        "default": round(v(fields()["two_windings"]["secondary"]["turns"])), "frame": fig_turns, "describe": turns_step,
    },
    "m2-gap": {
        "parameter": {"id": "gap-length", "kind": "range", "label": lambda: T("Length of the air gap", "气隙长度")},
        "steps": gap_steps(), "default": design_gap(), "frame": fig_gap, "describe": gap_step,
    },
}


def build() -> dict[str, str]:
    return kit.build(OUT, FIGURES, INTERACTIVE)


if __name__ == "__main__":
    kit.main(__doc__, OUT, FIGURES, INTERACTIVE, "scripts/build_field_figures.py")
