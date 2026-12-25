"""Figures of the lesson transformer-design-for-converters, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import magnetics_core as mag  # noqa: E402
import transformer_design as transformer_lab  # noqa: E402
from figure_tools import Schematic, sym, Figure, Plot, size, units, T, both, v, unit, MINUS, MU
from _magnetics import window_drawing

OUT = "assets/power-electronics/magnetics"
PREFIX = "t1-"


@functools.lru_cache(maxsize=None)
def transformer() -> dict:
    return transformer_lab.analyse()


def fig_transformer_model() -> Figure:
    t = transformer()
    m = t["model_elements"]
    fig = Figure(176, T("Three elements describe a transformer in a converter: an ideal transformer, a magnetising and a leakage inductance",
                        "变换器中的变压器用三个元件描述：理想变压器、励磁电感和漏感"),
                 T(f"Seen from the primary: turns ratio {v(m['turns_ratio']):.0f}, magnetising inductance {1e6 * v(m['magnetising_inductance']):.0f} {MU}H, "
                   f"leakage inductance {1e6 * v(m['leakage_inductance']):.2f} {MU}H",
                   f"折算到原边：匝比 {v(m['turns_ratio']):.0f}，励磁电感 {1e6 * v(m['magnetising_inductance']):.0f} {MU}H，漏感 {1e6 * v(m['leakage_inductance']):.2f} {MU}H"),
                 T("A circuit. From the upper primary terminal a small inductor, the leakage inductance, lies in series. Behind it a larger "
                   "inductor, the magnetising inductance, lies across the line, in parallel with the primary of an ideal transformer. The "
                   "secondary of the ideal transformer leads to the two secondary terminals.",
                   "一个电路。从原边上端子起串联一只小电感，即漏感。其后有一只较大的电感跨接在两线之间，即励磁电感，它与理想变压器的原边并联。"
                   "理想变压器的副边接到副边的两个端子。"))
    sch = Schematic(fig, y=24.0)
    leak = sch.part("inductor", (7, 2), "left", label=sym("L", "\u03c3"))
    magnetising = sch.part("inductor", (13, 5), label=sym("L", "m"), side="left")
    ideal = sch.part("transformer_ideal", (19.25, 5), label="n : 1")
    sch.terminal((2, 2), T("primary", "原边"))
    sch.terminal((2, 8))
    sch.terminal((25, 2), T("secondary", "副边"))
    sch.terminal((25, 8))
    sch.wire((2, 2), leak.pin("a"))
    sch.wire(leak.pin("b"), (18, 2), ideal.pin("p1"))
    sch.wire((13, 2), magnetising.pin("a"))
    sch.wire(magnetising.pin("b"), (13, 8))
    sch.wire((2, 8), (18, 8), ideal.pin("p2"))
    sch.wire(ideal.pin("s1"), (20.5, 2), (25, 2))
    sch.wire(ideal.pin("s2"), (20.5, 8), (25, 8))
    sch.draw()
    return fig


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


def fig_transformer_turns(n: int = 14) -> Figure:
    t, row = transformer(), turns_row(n)
    s = size("small")
    fig = Figure(s * 3.4 + 170.0 + s * 3.6,
                 T("More turns lower the core loss and raise the copper loss; the total is lowest where the two are of similar size",
                   "匝数增加，磁芯损耗下降，铜损上升；两者大小相近时总损耗最小"),
                 T(f"Losses of the transformer against the number of primary turns; {v(t['inputs']['power']):.0f} W at 100 kHz on the assumed core",
                   f"变压器损耗随原边匝数的变化；{v(t['inputs']['power']):.0f} W，100 kHz，假设的磁芯"),
                 T("Three curves against the number of primary turns from 8 to 20. The core loss falls steeply as the turns increase. The "
                   "copper loss rises. Their sum, drawn thick, falls at first, is lowest near 14 turns and rises again. A "
                   "marked point on the sum shows the number of turns that is selected.",
                   "原边匝数从 8 到 20 时的三条曲线。磁芯损耗随匝数增加急剧下降，铜损上升。粗线是两者之和：先下降，在 14 匝附近最低，"
                   "然后回升。和曲线上的标记点表示所选的匝数。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 170, (7.0, 21.0), (0.0, 1.25))
    plot.grid([0.25, 0.5, 0.75, 1.0], ["0.25", "0.5", "0.75", unit("1", "W")])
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
    "t1-model": fig_transformer_model,
    "t1-flux": fig_transformer_flux,
    "t1-turns": fig_transformer_turns,
    "t1-window": fig_transformer_window,
    "t1-currents": fig_transformer_currents,
}

INTERACTIVE = {
    "t1-turns": {
        "parameter": {"id": "turns", "kind": "range", "label": lambda: T("Primary turns", "原边匝数")},
        "steps": transformer_lab.TURNS, "default": 14, "frame": fig_transformer_turns, "describe": transformer_turns_step,
    },
}
