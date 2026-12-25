"""Figures of the lesson fields-flux-and-induction (m1-*), drawn from what labs/foundations/fields_and_induction.py computes.

One figure can be stepped through on the website: the turns of a second winding on the core (m1-turns).

Original drawings: the sketches of two plates and of a ring core are plain geometry, and nothing here is traced or redrawn from a book, paper, datasheet or website.
"""
from __future__ import annotations

import functools
import math

import fields_and_induction as fields_lab
from figure_tools import MINUS, MU, Figure, Plot, T, both, size, sym, unit, units, v

OUT = "assets/foundations/fields-and-magnetics"
PREFIX = "m1-"
PM = "\u00b1"
SQ = "\u00b2"


@functools.lru_cache(maxsize=None)
def fields() -> dict:
    return fields_lab.analyse()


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
    # The quarter below the positive half holds what the two windings share and how their turns compare.
    y = plot.py(-top * 5 / 6) + size("small") * 0.35
    fig.text(plot.px(half) - units(10), y, T(f"{per_turn:.1f} V per turn", f"每匝 {per_turn:.1f} V"), "s secf", "end")
    fig.text(plot.px(half) - units(10), y - size("small") * 1.5, T(f"turns {secondary} : {primary:.0f}", f"匝数比 {secondary} : {primary:.0f}"), "s secf num", "end")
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


FIGURES = {
    "m1-linkage": fig_linkage,
    "m1-plates": fig_plates,
    "m1-ring": fig_ring,
    "m1-permeability": fig_permeability,
    "m1-flux-current": fig_flux_current,
    "m1-turns": fig_turns,
}

INTERACTIVE = {
    "m1-turns": {
        "parameter": {"id": "secondary-turns", "kind": "range", "label": lambda: T("Turns of the secondary winding", "二次绕组的匝数")},
        "steps": [round(v(r["turns"])) for r in fields()["two_windings"]["against_secondary_turns"]],
        "default": round(v(fields()["two_windings"]["secondary"]["turns"])), "frame": fig_turns, "describe": turns_step,
    },
}
