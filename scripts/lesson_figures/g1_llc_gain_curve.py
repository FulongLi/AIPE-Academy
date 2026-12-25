"""Figures of the lesson llc-gain-curve-fundamentals, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import llc_gain_curve as lab  # noqa: E402
from figure_tools import Schematic, sym, narrow, Figure, Plot, size, T, both, v, unit, MU

OUT = "assets/power-electronics/llc-gain"
PREFIX = "g1-"
TOP = 2.4                       # the gain axis ends here; light-load peaks above it are cut


@functools.lru_cache(maxsize=None)
def data() -> dict:
    return lab.analyse()


def khz(quantity: dict) -> float:
    return v(quantity) / 1e3


def curve_of(row: dict) -> list[tuple[float, float]]:
    return [(khz(r["frequency"]), min(v(r["gain"]), TOP + 0.3)) for r in row["curve"]]


def fig_circuit() -> Figure:
    d = data()
    i = d["inputs"]
    fig = Figure(330 if narrow() else 200,
                 T("A half bridge, a capacitor and two inductances, one of them the transformer's own", "一个半桥、一只电容和两个电感，其中一个就是变压器自己的"),
                 T(f"{v(i['v_in']):.0f} V in, {v(i['v_out']):.0f} V out; {1e9 * v(i['cr']):.0f} nF, {1e6 * v(i['lr']):.0f} {MU}H and {1e6 * v(i['lm']):.0f} {MU}H; "
                   f"turns ratio {v(i['turns_ratio']):.0f} : 1",
                   f"输入 {v(i['v_in']):.0f} V，输出 {v(i['v_out']):.0f} V；{1e9 * v(i['cr']):.0f} nF、{1e6 * v(i['lr']):.0f} {MU}H 和 {1e6 * v(i['lm']):.0f} {MU}H；"
                   f"匝比 {v(i['turns_ratio']):.0f} : 1"),
                 T("A circuit. A DC source feeds a leg of two switches. From the midpoint of the leg a capacitor and an inductor lead, in "
                   "series, to the primary winding of a transformer, across which a second inductor lies; the other end of the winding "
                   "returns to the negative rail. The secondary winding feeds a bridge of four diodes, with a capacitor and a load behind it.",
                   "一个电路。直流电源给两只开关组成的桥臂供电。桥臂中点经串联的一只电容和一只电感接到变压器原边绕组，原边绕组两端并联着第二只电感；"
                   "绕组的另一端回到负母线。副边绕组接四只二极管组成的整流桥，后面是电容和负载。"))
    sch = Schematic(fig, y=22.0)

    def p(x, y):  # behind the tank: beside it, or below it in the narrow edition
        return (x - 23, y + 13) if narrow() else (x, y)

    source = sch.part("source_dc", (2, 6), label=f"{v(i['v_in']):.0f} V", side="left")
    sch.leg(8, 1)
    series_c = sch.part("capacitor", (13, 4), "left", label=sym("C", "r"))
    series_l = sch.part("inductor", (18, 4), "left", label=sym("L", "r"))
    parallel = sch.part("inductor", (22, 6), label=sym("L", "m"), side="left")
    sch.wire(source.pin("p"), (2, 1), (8, 1))
    sch.wire(source.pin("n"), (2, 11), (22, 11), parallel.pin("b"))
    sch.wire((8, 5.5), (10, 5.5), (10, 4), series_c.pin("a"))
    sch.wire(series_c.pin("b"), series_l.pin("a"))
    sch.wire(series_l.pin("b"), parallel.pin("a"))
    trafo = sch.part("transformer_ideal", p(27.25, 6), label=f"{v(i['turns_ratio']):.0f} : 1")
    if narrow():
        sch.wire((22, 4), sch.terminal((25, 4), sym("a")))
        sch.wire((22, 8), sch.terminal((25, 8), sym("b")))
        sch.wire(sch.terminal(p(25, 4), sym("a"), side="left"), trafo.pin("p1"))
        sch.wire(sch.terminal(p(25, 8), sym("b"), side="left"), trafo.pin("p2"))
    else:
        sch.wire((22, 4), trafo.pin("p1"))
        sch.wire((22, 8), trafo.pin("p2"))
    for x in (33, 37):
        sch.leg(p(x, 1)[0], p(x, 1)[1], upper="diode")
    cap = sch.part("capacitor", p(41, 6), label=sym("C"))
    load = sch.part("resistor", p(45, 6), label=f"{v(i['v_out']):.0f} V")
    sch.wire(trafo.pin("s1"), p(30, 4), p(30, 5.5), p(33, 5.5))
    sch.wire(trafo.pin("s2"), p(31, 8), p(31, 6.5), p(37, 6.5))
    sch.wire(p(33, 1), p(45, 1), load.pin("a"))
    sch.wire(p(33, 11), p(45, 11), load.pin("b"))
    sch.wire(p(41, 1), cap.pin("a"))
    sch.wire(cap.pin("b"), p(41, 11))
    sch.draw()
    return fig


def gain_plot(fig: Figure, y: float, h: float) -> Plot:
    plot = Plot(fig, 40, y, 380, h, (30.0, 220.0), (0.0, TOP))
    plot.grid([0.5, 1.0, 1.5, 2.0], ["0.5", "1", "1.5", "2"])
    plot.xaxis()
    plot.xticks([50.0, 100.0, 150.0, 200.0], ["50", "100", "150", "200 kHz"])
    return plot


def clipped(plot: Plot, points: list[tuple[float, float]], cls: str) -> None:
    """The curve inside the plot only: pieces above the top of the axis are left out."""
    piece: list[tuple[float, float]] = []
    for x, y in points:
        if y <= TOP and 30.0 <= x <= 220.0:
            piece.append((x, y))
        else:
            if len(piece) > 1:
                plot.curve(piece, cls)
            piece = []
    if len(piece) > 1:
        plot.curve(piece, cls)


def fig_gain(share: float = 1.0) -> Figure:
    d = data()
    rows = {v(r["load_share"]): r for r in d["against_load"]}
    row = rows[share]
    f_r = khz(d["tank"]["series_resonance"])
    s = size("small")
    fig = Figure(s * 3.4 + 160.0, T("Every load has its own curve, and all of them pass through one point at the series resonance",
                                    "每个负载有自己的曲线，所有曲线都在串联谐振频率处经过同一点"),
                 T("Gain of the tank against the switching frequency, by the fundamental approximation, for five loads",
                   "基波近似下谐振腔增益随开关频率的变化，五种负载"),
                 T("Five curves of gain against frequency. Each has a peak below the series resonance, tall and narrow at light load, low "
                   "and broad at heavy load. All cross at a gain of one at the series resonance, which a dashed vertical line marks, and fall slowly above it.",
                   "增益随频率变化的五条曲线。每条在串联谐振频率以下有一个峰：轻载时又高又窄，重载时又低又宽。"
                   "所有曲线都在串联谐振频率处以增益 1 相交，竖直虚线标出这个频率；频率再高，增益缓慢下降。"), fixed=True)
    plot = gain_plot(fig, s * 3.4, 160.0)
    fig.line(plot.px(f_r), plot.y, plot.px(f_r), plot.y + plot.h, "sec dash")
    for value, other in rows.items():
        if value != share:
            clipped(plot, curve_of(other), "sec thin")
    clipped(plot, curve_of(row), "s1 thick")
    if v(row["peak_gain"]) <= TOP:
        plot.marker(khz(row["peak_gain_frequency"]), v(row["peak_gain"]), "s2f")
    fig.text(6.0, s * 1.0, T(f"{v(row['power']):.0f} W: quality factor {v(row['quality_factor']):.2f}", f"{v(row['power']):.0f} W：品质因数 {v(row['quality_factor']):.2f}"), "s")
    fig.text(6.0, s * 2.4, T(f"largest gain {v(row['peak_gain']):.2f} at {khz(row['peak_gain_frequency']):.0f} kHz",
                             f"最大增益 {v(row['peak_gain']):.2f}，位于 {khz(row['peak_gain_frequency']):.0f} kHz"), "s secf")
    fig.cursor = s * 0.8
    fig.legend([("line", "s1", T("this load", "当前负载")), ("line", "sec", T("the other loads", "其他负载")),
                ("dash", "sec", T(f"series resonance, {f_r:.0f} kHz", f"串联谐振频率，{f_r:.0f} kHz")), ("dot", "s2f", T("largest gain", "最大增益"))])
    return fig


def gain_step(share: float) -> dict:
    row = {v(r["load_share"]): r for r in data()["against_load"]}[share]
    power, quality, top, where = v(row["power"]), v(row["quality_factor"]), v(row["peak_gain"]), khz(row["peak_gain_frequency"])
    return {
        "number": share * v(data()["inputs"]["power"]),
        "value": both(lambda: f"{power:.0f} W"),
        "alt": both(lambda: T(f"Load of {power:.0f} W: quality factor {quality:.2f}; the gain peaks at {top:.2f} at {where:.0f} kHz.",
                              f"负载 {power:.0f} W：品质因数 {quality:.2f}；增益在 {where:.0f} kHz 处达到最大值 {top:.2f}。")),
        "readouts": [
            {"label": both(lambda: T("Quality factor", "品质因数")), "value": both(lambda: f"{quality:.2f}")},
            {"label": both(lambda: T("Largest gain", "最大增益")), "value": both(lambda: f"{top:.2f}")},
            {"label": both(lambda: T("Frequency of the largest gain", "最大增益所在频率")), "value": both(lambda: f"{where:.0f} kHz")},
        ],
    }


def fig_regions() -> Figure:
    d = data()
    rated = next(r for r in d["against_load"] if v(r["load_share"]) == 1.0)
    edge = khz(rated["resistive_at"])
    f_r = khz(d["tank"]["series_resonance"])
    fig = Figure(196, T("Left of the boundary the tank is capacitive and the bridge switches hard; a converter stays to the right",
                        "边界左侧谐振腔呈容性，半桥只能硬开关；变换器要待在右侧"),
                 T(f"Gain at the rated load, with the region in which the tank current leads the bridge voltage shaded; boundary at {edge:.0f} kHz",
                   f"额定负载下的增益；阴影区内谐振腔电流超前于半桥电压，边界在 {edge:.0f} kHz"),
                 T(f"The gain curve of the rated load. The region below {edge:.0f} kHz is shaded: there the tank is capacitive. Three markers on "
                   "the falling part of the curve show the operating points for three input voltages, to the right of the shaded region.",
                   f"额定负载的增益曲线。{edge:.0f} kHz 以下的区域加了阴影：那里谐振腔呈容性。曲线下降段上的三个标记是三种输入电压下的工作点，都在阴影区右侧。"))
    plot = gain_plot(fig, 14, 140.0)
    plot.band(30.0, edge, "accent")
    fig.line(plot.px(f_r), plot.y, plot.px(f_r), plot.y + plot.h, "sec dash")
    clipped(plot, curve_of(rated), "s1 thick")
    for r in d["against_input_voltage"]:
        if r["frequency"] is not None and v(r["v_in"]) in (360.0, 400.0, 420.0):
            plot.marker(khz(r["frequency"]), v(r["gain_needed"]), "s2f")
            below = v(r["v_in"]) == 400.0
            if not narrow():
                plot.label(khz(r["frequency"]), v(r["gain_needed"]), f"{v(r['v_in']):.0f} V", "middle", dy=16.0 if below else -8.0)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("gain at the rated load", "额定负载下的增益")), ("box", "accent", T("capacitive", "容性区")),
                ("dash", "sec", T("series resonance", "串联谐振频率")), ("dot", "s2f", T("operating points at 360, 400 and 420 V, left to right", "360、400、420 V 的工作点，从左到右"))])
    return fig


def fig_frequency() -> Figure:
    d = data()
    rows = [r for r in d["against_input_voltage"] if r["frequency"] is not None]
    f_r = khz(d["tank"]["series_resonance"])
    fig = Figure(196, T("The control holds the output voltage by moving the frequency: up when the input rises", "控制靠移动频率来稳住输出电压：输入电压升高，频率就升高"),
                 T(f"Switching frequency that holds {v(d['inputs']['v_out']):.0f} V at the rated load, against the input voltage",
                   f"额定负载下保持 {v(d['inputs']['v_out']):.0f} V 所需的开关频率，随输入电压的变化"),
                 T("A rising line through markers. " + " ".join(f"At {v(r['v_in']):.0f} V: {khz(r['frequency']):.0f} kHz." for r in rows)
                   + f" A dashed horizontal line marks the series resonance at {f_r:.0f} kHz.",
                   "一条经过各标记点的上升线。" + "".join(f"{v(r['v_in']):.0f} V：{khz(r['frequency']):.0f} kHz。" for r in rows)
                   + f"水平虚线标出 {f_r:.0f} kHz 的串联谐振频率。"))
    plot = Plot(fig, 40, 14, 380, 140, (350.0, 430.0), (70.0, 140.0))
    plot.grid([80.0, 100.0, 120.0, 140.0], ["80", "100", "120", unit("140", "kHz")], zero=False)
    plot.xaxis()
    fig.line(plot.x, plot.py(f_r), plot.x + plot.w, plot.py(f_r), "sec dash")
    plot.curve([(v(r["v_in"]), khz(r["frequency"])) for r in rows], "s1 thick")
    for r in rows:
        plot.marker(v(r["v_in"]), khz(r["frequency"]), "s2f" if r["design_point"] else "s1f")
        plot.label(v(r["v_in"]), khz(r["frequency"]), f"{khz(r['frequency']):.0f}", "middle", dy=-10.0)
    plot.xticks([360.0, 380.0, 400.0, 420.0], ["360", "380", "400", "420 V"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("switching frequency", "开关频率")), ("dash", "sec", T("series resonance", "串联谐振频率")), ("dot", "s2f", T("rated input voltage", "额定输入电压"))])
    return fig


def fig_peak() -> Figure:
    d = data()
    rows = d["against_load"]
    need = max(v(r["gain_needed"]) for r in d["against_input_voltage"])
    fig = Figure(196, T("A heavier load lowers the gain that can be used; below the gain that is needed, the tank can no longer regulate",
                        "负载越重，可用的增益越低；低于所需增益，谐振腔就稳不住输出了"),
                 T(f"Gain at the boundary of soft switching against the load, with the gain of {need:.2f} that the lowest input voltage needs",
                   f"软开关边界处的增益随负载的变化，以及最低输入电压所需的增益 {need:.2f}"),
                 T("Five bars of the gain at the boundary of soft switching for loads of " + ", ".join(f"{v(r['power']):.0f} W" for r in rows) + ": "
                   + ", ".join(f"{v(r['gain_where_resistive']):.2f}" for r in rows) + f". The first two exceed the axis and are cut, with an arrow. A dashed line marks {need:.2f}.",
                   "负载为 " + "、".join(f"{v(r['power']):.0f} W" for r in rows) + " 时软开关边界处增益的五根柱：" + "、".join(f"{v(r['gain_where_resistive']):.2f}" for r in rows)
                   + f"。前两根超出了坐标轴，被截断并标有箭头。虚线标出 {need:.2f}。"))
    plot = Plot(fig, 40, 14, 380, 130, (0.0, float(len(rows))), (0.0, 3.0))
    plot.grid([1.0, 2.0, 3.0], ["1", "2", "3"])
    plot.xaxis()
    for k, r in enumerate(rows):
        value = v(r["gain_where_resistive"])
        plot.bar(k + 0.5, min(value, 3.0), 44.0, "s1f" if value > need else "s2f")
        fig.text(plot.px(k + 0.5), plot.py(min(value, 3.0)) - 5, f"{value:.2f}" + (" \u2191" if value > 3.0 else ""), "s num", "middle")
    fig.line(plot.x, plot.py(need), plot.x + plot.w, plot.py(need), "sec dash")
    plot.xticks([k + 0.5 for k in range(len(rows))], [f"{v(r['power']):.0f}" if k < len(rows) - 1 else f"{v(r['power']):.0f} W" for k, r in enumerate(rows)])
    fig.cursor = size("small") * 0.8
    fig.legend([("box", "s1f", T("gain at the boundary of soft switching", "软开关边界处的增益")), ("dash", "sec", T(f"needed at the lowest input voltage, {need:.2f}", f"最低输入电压所需，{need:.2f}"))])
    return fig


FIGURES = {"g1-circuit": fig_circuit, "g1-gain": fig_gain, "g1-regions": fig_regions, "g1-frequency": fig_frequency, "g1-peak": fig_peak}

INTERACTIVE = {
    "g1-gain": {"parameter": {"id": "load", "kind": "range", "label": lambda: T("Load", "负载")},
                "steps": lab.LOADS, "default": 1.0, "frame": fig_gain, "describe": gain_step},
}
