"""Figures of the lesson pv-inverter-architectures, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import plant_design as plant  # noqa: E402
import re_pv_inverter_sizing as lab  # noqa: E402
from figure_tools import Schematic, BlockDiagram, Figure, size, narrow, T, both, v, sym, MINUS
from _plant import PV, kw, kwh, synthetic, day_plot

OUT = "assets/renewable-energy/solar-photovoltaics"
PREFIX = "re05-"


@functools.lru_cache(maxsize=None)
def data(count: int = plant.PV_STRINGS) -> dict:
    return lab.analyse(count)


def fig_architectures() -> Figure:
    fig = Figure(520 if narrow() else 330,
                 T("Where the tracker stands: one for the array, one for each string, or one for each module",
                   "跟踪器放在哪里：整个阵列一个、每个组串一个，或每块组件一个"),
                 T("Single-line diagrams; each PV symbol stands for a string in the first two and for one module in the third",
                   "单线图；前两种结构中每个光伏符号代表一个组串，第三种中代表一块组件"),
                 T("Three single-line diagrams side by side on one AC bus. Central: two strings are joined and feed one inverter. String: "
                   "each string has a converter of its own on a DC bus, and one inverter follows. Module level: each module has an inverter "
                   "of its own on the AC bus.",
                   "同一条交流母线上并排的三幅单线图。集中式：两个组串并联后接一台逆变器。组串式：每个组串各有一台变换器接到直流母线，后面是一台逆变器。"
                   "组件级：每块组件各有一台逆变器直接接到交流母线。"))
    sch = Schematic(fig, y=22)
    ac = sch.bus((0, 20), 32, label=T("AC bus", "交流母线"), side="below")
    # central
    a1 = sch.part("pv_module", (1, 4), "down", open_pins=("n",))
    a2 = sch.part("pv_module", (7, 4), "down", open_pins=("n",))
    inv_a = sch.part("converter", (4, 15), inside=("=", "~"))
    sch.wire(a1.pin("p"), (1, 8), (7, 8), a2.pin("p"))
    sch.wire((4, 8), inv_a.pin("a"))
    sch.wire(inv_a.pin("b"), ac.point(4))
    sch.label((4, 1), T("central", "集中式"), side="above")
    # string
    b1 = sch.part("pv_module", (13, 4), "down", open_pins=("n",))
    b2 = sch.part("pv_module", (19, 4), "down", open_pins=("n",))
    c1 = sch.part("converter", (13, 9), inside=("=", "="))
    c2 = sch.part("converter", (19, 9), inside=("=", "="))
    dc = sch.bus((12, 12), 8)
    inv_b = sch.part("converter", (16, 16), inside=("=", "~"))
    sch.wire(b1.pin("p"), c1.pin("a"))
    sch.wire(b2.pin("p"), c2.pin("a"))
    sch.wire(c1.pin("b"), dc.point(1))
    sch.wire(c2.pin("b"), dc.point(7))
    sch.wire(dc.point(4), inv_b.pin("a"))
    sch.wire(inv_b.pin("b"), ac.point(16))
    sch.label((16, 1), T("string", "组串式"), side="above")
    # module level
    m1 = sch.part("pv_module", (25, 4), "down", open_pins=("n",))
    m2 = sch.part("pv_module", (31, 4), "down", open_pins=("n",))
    i1 = sch.part("converter", (25, 9), inside=("=", "~"))
    i2 = sch.part("converter", (31, 9), inside=("=", "~"))
    sch.wire(m1.pin("p"), i1.pin("a"))
    sch.wire(m2.pin("p"), i2.pin("a"))
    sch.wire(i1.pin("b"), ac.point(25))
    sch.wire(i2.pin("b"), ac.point(31))
    sch.label((28, 1), T("module level", "组件级"), side="above")
    sch.draw()
    return fig


def fig_shade() -> Figure:
    a = data()["architectures_under_shade"]
    rows = [(T("no shade", "无遮挡"), v(a["without_shade"]), "sec"),
            (T("module level: 36 trackers", "组件级：36 个跟踪器"), v(a["module"]["power"]), "s3"),
            (T("string: 2 trackers", "组串式：2 个跟踪器"), v(a["string"]["power"]), "s1"),
            (T("central: 1 tracker", "集中式：1 个跟踪器"), v(a["central"]["power"]), PV)]
    small = size("small")
    row = small * 2.9
    fig = Figure(len(rows) * row + 10.0,
                 T("The nearer the tracker stands to the shaded module, the less the shade costs", "跟踪器离被遮挡的组件越近，遮挡的代价越小"),
                 T(f"Power of the array of 36 modules with one module at {v(a['shade']):.0f} W/m², in kW; the axis starts at 8 kW",
                   f"36 块组件的阵列中有一块处于 {v(a['shade']):.0f} W/m² 时的功率，单位 kW；横轴从 8 kW 起"),
                 T("Four horizontal bars on an axis that starts at 8 kilowatts: " + "; ".join(f"{name}, {kw(value)}" for name, value, _ in rows) + ".",
                   "四根水平条，横轴从 8 千瓦起：" + "；".join(f"{name}，{kw(value)}" for name, value, _ in rows) + "。"))
    left, full, base, top = 8.0, 330.0, 8000.0, 9000.0
    y0 = 4.0
    for name, value, cls in rows:
        fig.text(left, y0 + small * 0.95, name, "s secf")
        fig.add(f'<rect x="{left:g}" y="{y0 + small * 1.3:.2f}" width="{full * (value - base) / (top - base):.2f}" height="{small * 0.9:.2f}" rx="1.5" class="{cls}f" style="stroke:none"/>')
        fig.see(y0 + small * 2.2)
        fig.text(left + full * (value - base) / (top - base) + 6.0, y0 + small * 2.1, kw(value), "s num")
        y0 += row
    return fig


def texts(count: int) -> tuple[str, str, str]:
    s = data(count)["sizing"]
    return f"{v(s['ratio_to_the_inverter']):.2f}", kwh(v(s["energy_to_the_network"])), kwh(v(s["energy_clipped"]))


def fig_ratio(count: int = plant.PV_STRINGS) -> Figure:
    s = lab.sizing(count)
    ratio, delivered, clipped = texts(count)
    small = size("small")
    limit = v(s["limit_at_the_dc_bus"]) / 1e3
    fig = Figure(small * 4.9 + 150.0 + small * 2.0,
                 T("More strings fill the inverter for longer, until it has to turn the surplus away", "组串越多，逆变器满载的时间越长，直到它不得不舍弃多余的功率"),
                 T(f"Power of the array at the DC bus in kW over the {synthetic()}, against what the {kw(plant.INVERTER.power, 0)} inverter can take",
                   f"{synthetic()}中阵列在直流母线处的功率，单位 kW，以及 {kw(plant.INVERTER.power, 0)} 逆变器能接受的功率"),
                 T("A plot over 24 hours. The power of the array rises from six, peaks at noon and is zero again at eighteen. A dashed "
                   "horizontal line marks the power the inverter can take. Where the curve lies above the line, the area between them is "
                   "highlighted: that energy is clipped.",
                   "一幅 24 小时的图。阵列功率 6 时开始上升，正午最大，18 时回到零。一条水平虚线表示逆变器能接受的功率。"
                   "曲线高于虚线的地方，两者之间的面积被突出显示：这部分能量被限功率舍弃。"), fixed=True)
    fig.text(6.0, small * 1.0, T(f"{count} string{'s' if count > 1 else ''}: {kw(v(s['rated_power']))}, ratio {ratio}",
                                 f"{count} 个组串：{kw(v(s['rated_power']))}，比值 {ratio}"), "s")
    fig.text(6.0, small * 2.3, T(f"to the network {delivered}", f"送入电网 {delivered}"), "s")
    fig.text(6.0, small * 3.6, T(f"clipped {clipped}", f"限功率舍弃 {clipped}"), "s")
    plot = day_plot(fig, small * 4.9, 150.0, 16.0, [4.0, 8.0, 12.0, 16.0])
    series = list(zip(s["series"]["hour"] + [24.0], [x / 1e3 for x in s["series"]["bus_power"]] + [0.0]))
    plot.area(series, "accent")
    capped = [(t, min(x, limit)) for t, x in series]
    fig.add(f'<polygon points="{" ".join(f"{plot.px(t):.2f},{plot.py(x):.2f}" for t, x in [(0.0, 0.0)] + capped + [(24.0, 0.0)])}" class="white" style="stroke:none"/>')
    plot.area(capped, "t2")
    fig.line(plot.x, plot.py(limit), plot.x + plot.w, plot.py(limit), "sec dash")
    plot.xaxis()
    plot.curve(series, PV + " thick")
    fig.cursor = small * 0.4
    fig.legend([("line", PV, T("array at the DC bus", "阵列在直流母线处")), ("dash", "sec", T("what the inverter can take", "逆变器能接受的功率")),
                ("box", "accent", T("clipped", "限功率舍弃"))])
    return fig


def ratio_step(count: int) -> dict:
    s = data(count)["sizing"]
    ratio, delivered, clipped = texts(count)
    return {
        "number": count,
        "value": both(lambda: T(f"{count} strings" if count > 1 else "1 string", f"{count} 个组串")),
        "alt": both(lambda: T(f"With {count} string{'s' if count > 1 else ''} the array is rated {kw(v(s['rated_power']))}, {ratio} of the inverter rating. "
                              f"On the synthetic day {delivered} reach the network and {clipped} are clipped.",
                              f"{count} 个组串时，阵列额定 {kw(v(s['rated_power']))}，是逆变器额定功率的 {ratio}。合成日中有 {delivered} 送入电网，{clipped} 被限功率舍弃。")),
        "readouts": [
            {"label": both(lambda: T("Array rating over inverter rating", "阵列与逆变器额定功率之比")), "value": both(lambda: ratio)},
            {"label": both(lambda: T("Energy to the network", "送入电网的能量")), "value": both(lambda: delivered)},
            {"label": both(lambda: T("Energy clipped", "限功率舍弃的能量")), "value": both(lambda: clipped)},
        ],
    }


def fig_link() -> Figure:
    link = data()["dc_link"]
    fig = Figure(170, T("The DC link is a small store: its voltage rises when more comes in than goes out", "直流母线是一个小小的储能：进来的比出去的多，电压就上升"),
                 T(f"The voltage loop of the inverter; the capacitor of {1e3 * v(link['capacitance']):.0f} mF at {v(link['voltage']):.0f} V holds {v(link['energy']):.0f} J",
                   f"逆变器的电压环；{1e3 * v(link['capacitance']):.0f} mF 的电容在 {v(link['voltage']):.0f} V 下储存 {v(link['energy']):.0f} J"),
                 T("A block diagram in one line. The measured DC voltage and its reference meet at a summing junction. The error passes a PI "
                   "controller, which gives the reference of the active current. The current loop turns it into the power sent to the "
                   "network. At a second junction that power is taken from the power of the array, which enters from above, and the "
                   "difference charges the capacitor, whose voltage returns to the first junction.",
                   "一行排开的框图。测得的直流电压与给定值在求和点相遇。误差经过 PI 控制器，得到有功电流的给定值。电流环把它变成送入电网的功率。"
                   "在第二个求和点，从上方进入的阵列功率减去这个功率，差值给电容充电，电容电压回到第一个求和点。"))
    bd = BlockDiagram(fig, y=70)
    bd.signal(sym("v", "dc", "*"))
    first = bd.sum(left=MINUS, below="+")
    bd.block("PI", T("voltage", "电压"), accent=True)
    bd.signal(sym("i", "d", "*"))
    bd.block(T("current loop", "电流环"), T("inverter", "逆变器"))
    bd.signal(sym("p", "out"))
    second = bd.sum(left=MINUS, above="+")
    bd.block("1/(" + sym("C") + sym("v") + sym("s") + ")", T("capacitor", "电容"))
    bd.signal(sym("v", "dc"))
    bd.inject(second, sym("p", "in"))
    bd.feedback(to=first)
    bd.draw()
    return fig


def fig_duties() -> Figure:
    fig = Figure(330 if narrow() else 230,
                 T("Besides passing power on, the inverter follows the network, limits its current and lets go", "除了传递功率，逆变器还要跟随电网、限制电流，并在必要时脱开"),
                 T("The grid side of the plant on one line, with what its controller takes and gives", "电站并网侧的单线图，以及控制器取得和给出的信号"),
                 T("A single-line diagram from left to right: the DC bus, the inverter, a filter, a breaker and the network. A block named "
                   "controller below takes the voltage on the network side of the breaker and the current of the inverter, and gives the switching signals "
                   "to the inverter and the command to the breaker.",
                   "一幅自左向右的单线图：直流母线、逆变器、滤波器、断路器和电网。下方名为控制器的方框取得断路器电网侧的电压和逆变器电流，"
                   "向逆变器发出开关信号，向断路器发出指令。"))
    sch = Schematic(fig, y=22)
    bar = sch.bus((1, 0), 6, "v", label=T("DC bus", "直流母线"), side="above")
    inverter = sch.part("converter", (6, 3), "left", inside=("=", "3~"), label=T("inverter", "逆变器"))
    filt = sch.part("impedance", (12, 3), "left", label=T("filter", "滤波器"))
    breaker = sch.part("breaker", (18, 3), "left", label=T("breaker", "断路器"))
    sch.part("grid", (23, 3), "left", label=T("network", "电网"), side="above")
    sch.wire(bar.point(3), inverter.pin("a"))
    sch.wire(inverter.pin("b"), filt.pin("a"))
    sch.wire(filt.pin("b"), breaker.pin("a"))
    sch.wire(breaker.pin("b"), (23, 3))
    sch.box(5, 9, 17, 5, [T("controller", "控制器"), T("synchronise, limit", "同步、限流"), T("disconnect", "脱网")], "accent f")
    sch.arrow((9, 3), (9, 9), sym("i"), side="left", thick=False)
    sch.arrow((21, 3), (21, 9), sym("v"), side="right", thick=False)
    sch.arrow((6, 9), (6, 5), cls="s1", thick=False)
    sch.arrow((18, 9), (18, 4), cls="s1", thick=False)
    sch.draw()
    fig.cursor = size("small") * 0.5
    fig.legend([("line", "s2", T("measured", "测量值")), ("line", "s1", T("switching signals and the command to open", "开关信号和分闸指令"))])
    return fig


FIGURES = {"re05-architectures": fig_architectures, "re05-shade": fig_shade, "re05-ratio": fig_ratio, "re05-link": fig_link, "re05-duties": fig_duties}

INTERACTIVE = {
    "re05-ratio": {"parameter": {"id": "strings", "kind": "range", "label": lambda: T("Number of strings", "组串数")},
                   "steps": lab.STRING_COUNTS, "default": plant.PV_STRINGS, "frame": fig_ratio, "describe": ratio_step},
}
