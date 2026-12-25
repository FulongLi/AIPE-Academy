"""Draw the figures of the lesson on soft switching as SVG, from the numbers its lab computes.

    soft-switching-zvs-and-zcs   z1-*   labs/power-electronics/soft_switching.py

Every figure is written in English and Chinese, wide (720 px) and narrow (290 px), in the shared AIPE figure style
(scripts/figure_style.py); the interactive figure has its frames and a manifest beside it
(docs/website-integration.md). The circuit diagram of the leg waits for the repository's drawing kit and is a
placeholder until then. Original drawings: nothing here is traced or redrawn from a book, paper, datasheet or
website, and the capacitance curve is that of the repository's own assumed device.

    python scripts/build_soft_switching_figures.py           write the figures
    python scripts/build_soft_switching_figures.py --check   fail if a committed file differs from the drawing code
"""
from __future__ import annotations

import functools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import soft_switching as lab  # noqa: E402
import lesson_figures as kit  # noqa: E402
from figure_style import Figure, Plot, size, units  # noqa: E402
from lesson_figures import MU, T, both, unit, v  # noqa: E402

OUT = "assets/power-electronics/soft-switching"


@functools.lru_cache(maxsize=None)
def data(current: float = 8.0) -> dict:
    return lab.analyse(current=current)


def fig_leg() -> Figure:
    d = data()
    return kit.placeholder(
        "zvs-leg",
        T("Before a switch turns on, the current must have emptied its capacitance and filled the other one",
          "开关开通之前，电流必须先把它自己的电容放空，把另一只的电容充满"),
        T(f"Leg on {v(d['inputs']['dc_link_voltage']):.0f} V with the output capacitance of each switch and an inductor of "
          f"{1e6 * v(d['inputs']['inductance']):.0f} {MU}H at its midpoint",
          f"{v(d['inputs']['dc_link_voltage']):.0f} V 上的桥臂，画出每只开关的输出电容，中点接一只 {1e6 * v(d['inputs']['inductance']):.0f} {MU}H 的电感"),
        T("A circuit. Two switches in series across the DC link, each with its diode and with a capacitor drawn across it, its "
          "output capacitance. From the midpoint an inductor leads away, and an arrow shows its current flowing into the midpoint. "
          "The lower switch has just turned off: the current charges the lower capacitance and discharges the upper one.",
          "一个电路。两只开关串联跨接在直流母线上，每只开关画出它的二极管，并在两端画出一只电容，即它的输出电容。"
          "中点引出一只电感，箭头表示电感电流流入中点。下面的开关刚刚关断：电流给下面的电容充电，给上面的电容放电。"),
        [T("two switches with diode and output capacitance", "两只开关，各带二极管和输出电容"), T("inductor at the midpoint, current into the midpoint", "中点处的电感，电流流入中点"),
         T("DC link", "直流母线")])


def fig_charge() -> Figure:
    d = data()
    c = d["charge"]
    rows = c["curve"]
    fig = Figure(246, T("The output capacitance is large at low voltage, so most of the charge moves near the rails",
                        "输出电容在低电压下很大，所以大部分电荷是在靠近母线两端时搬动的"),
                 T("Output capacitance of the representative MOSFET and the charge it holds, against the voltage across it",
                   "代表性 MOSFET 的输出电容及其储存的电荷，随器件两端电压的变化"),
                 T(f"Two panels against the voltage from zero to {v(d['inputs']['dc_link_voltage']):.0f} V. Above, the capacitance on a logarithmic "
                   f"axis: it falls from about {1e9 * v(c['capacitance_at_low_voltage']):.1f} nF near zero to {1e12 * v(c['capacitance_at_the_link_voltage']):.0f} pF "
                   f"at the link voltage. Below, the charge: it rises steeply at first and then slowly, to {1e9 * v(c['output_charge']):.0f} nC.",
                   f"电压从零到 {v(d['inputs']['dc_link_voltage']):.0f} V 的两幅图。上图是对数坐标上的电容：从零附近的约 {1e9 * v(c['capacitance_at_low_voltage']):.1f} nF "
                   f"降到母线电压下的 {1e12 * v(c['capacitance_at_the_link_voltage']):.0f} pF。下图是电荷：起初上升很快，随后变慢，最终为 {1e9 * v(c['output_charge']):.0f} nC。"))
    top = Plot(fig, 40, 10, 380, 92, (0.0, 820.0), (-10.2, -8.5))
    s = size("small")
    for value, label in ((-10.0, "100 pF"), (-9.0, "1 nF")):
        fig.line(top.x, top.py(value), top.x + top.w, top.py(value), "grid thin")
        fig.text(top.x - units(6), top.py(value) + s * 0.35, label if value == -9.0 else unit("100", "pF"), "s secf num", "end")
    top.curve([(v(r["voltage"]), math.log10(v(r["capacitance"]))) for r in rows], "s1 thick")
    low = Plot(fig, 40, 118, 380, 92, (0.0, 820.0), (0.0, 185.0))
    low.grid([50.0, 100.0, 150.0], ["50", "100", unit("150", "nC")])
    low.xaxis()
    low.curve([(0.0, 0.0)] + [(v(r["voltage"]), 1e9 * v(r["charge"])) for r in rows], "s2 thick")
    low.xticks([0, 200, 400, 600, 800], ["0", "200", "400", "600", "800 V"])
    fig.cursor = s * 0.8
    fig.legend([("line", "s1", T("output capacitance", "输出电容")), ("line", "s2", T(f"charge, {1e9 * v(c['output_charge']):.0f} nC at the link voltage", f"电荷，母线电压下为 {1e9 * v(c['output_charge']):.0f} nC"))])
    return fig


def current_row(current: float) -> dict:
    return next(r for r in data()["against_current"] if abs(v(r["current"]) - current) < 1e-9)


def fig_transition(current: float = 8.0) -> Figure:
    d, row = data(current), current_row(current)
    tr = d["transition"]
    s = size("small")
    dead = 1e9 * v(d["inputs"]["dead_time"])
    fig = Figure(s * 3.4 + 160.0 + s * 3.4,
                 T("With enough current the voltage reaches the other rail; with too little it stops short and turns back",
                   "电流够大，电压就能到达另一条母线；电流太小，电压半途停下并回落"),
                 T(f"Voltage across the lower switch after it has turned off, driven by the current of a {1e6 * v(d['inputs']['inductance']):.0f} {MU}H inductor",
                   f"下面的开关关断以后它两端的电压，由 {1e6 * v(d['inputs']['inductance']):.0f} {MU}H 电感的电流推动"),
                 T("A curve of voltage against time that starts at zero, rises slowly at first, then steeply and then slowly again. A dashed "
                   "horizontal line marks the link voltage and a dotted vertical line the end of the dead time. With enough current the "
                   "curve reaches the dashed line and stays there; with too little it ends below it, at the point where the current is used up.",
                   "一条电压随时间变化的曲线：从零开始，起初上升很慢，然后变陡，最后又变慢。水平虚线标出母线电压，竖直点线标出死区结束的时刻。"
                   "电流够大时，曲线到达虚线并停在那里；电流太小时，曲线在虚线以下结束，结束点就是电流耗尽的地方。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 160, (0.0, 170.0), (0.0, 900.0))
    plot.grid([200.0, 400.0, 600.0, 800.0], ["200", "400", "600", unit("800", "V")])
    plot.xaxis()
    fig.line(plot.x, plot.py(v(d["inputs"]["dc_link_voltage"])), plot.x + plot.w, plot.py(v(d["inputs"]["dc_link_voltage"])), "sec dash")
    fig.line(plot.px(dead), plot.y, plot.px(dead), plot.y + plot.h, "s2 dot")
    points = [(1e9 * v(r["time"]), v(r["voltage"])) for r in tr["curve"]]
    if tr["reaches_the_rail"]:
        points.append((170.0, v(d["inputs"]["dc_link_voltage"])))
    plot.curve(points, "s1 thick")
    plot.marker(points[-1][0] if not tr["reaches_the_rail"] else 1e9 * v(tr["time"]), v(tr["voltage_reached"]), "s1f")
    plot.xticks([0, 50, 100, 150], ["0", "50", "100", "150 ns"])
    if tr["reaches_the_rail"]:
        head = T(f"{current:.0f} A: reaches the rail after {1e9 * v(row['time']):.0f} ns", f"{current:.0f} A：{1e9 * v(row['time']):.0f} ns 后到达母线")
        tail = T("nothing is lost at turn-on", "开通时没有损耗")
    else:
        head = T(f"{current:.0f} A: stops at {v(row['voltage_reached']):.0f} V, {v(row['voltage_left']):.0f} V short", f"{current:.0f} A：停在 {v(row['voltage_reached']):.0f} V，还差 {v(row['voltage_left']):.0f} V")
        tail = T(f"turn-on then loses {1e6 * v(row['energy_lost_at_turn_on']):.1f} {MU}J", f"此时开通损耗 {1e6 * v(row['energy_lost_at_turn_on']):.1f} {MU}J")
    fig.text(6.0, s * 1.0, head, "s")
    fig.text(6.0, s * 2.4, tail, "s secf")
    fig.cursor = s * 0.8
    fig.legend([("line", "s1", T("voltage across the lower switch", "下面开关两端的电压")), ("dash", "sec", T("link voltage", "母线电压")),
                ("dash", "s2", T(f"end of the dead time, {dead:.0f} ns", f"死区结束，{dead:.0f} ns"))])
    return fig


def transition_step(current: float) -> dict:
    row = current_row(current)
    reached, left, time, lost = row["reaches_the_rail"], v(row["voltage_left"]), 1e9 * v(row["time"]), 1e6 * v(row["energy_lost_at_turn_on"])
    return {
        "number": current,
        "value": both(lambda: f"{current:.0f} A"),
        "alt": both(lambda: (T(f"Inductor current of {current:.0f} A: the voltage reaches the other rail after {time:.0f} ns and nothing is lost at turn-on.",
                               f"电感电流 {current:.0f} A：电压在 {time:.0f} ns 后到达另一条母线，开通时没有损耗。") if reached else
                             T(f"Inductor current of {current:.0f} A: the voltage stops {left:.0f} V short of the other rail after {time:.0f} ns, and turn-on then loses {lost:.1f} microjoules.",
                               f"电感电流 {current:.0f} A：电压在 {time:.0f} ns 后停下，离另一条母线还差 {left:.0f} V，此时开通损耗 {lost:.1f} 微焦。"))),
        "readouts": [
            {"label": both(lambda: T("Voltage left", "剩余电压")), "value": both(lambda: f"{left:.0f} V")},
            {"label": both(lambda: T("Time", "用时")), "value": both(lambda: f"{time:.0f} ns")},
            {"label": both(lambda: T("Lost at turn-on", "开通损耗")), "value": both(lambda: f"{lost:.1f} {MU}J")},
        ],
    }


def fig_condition() -> Figure:
    d = data()
    e = d["energy_condition"]
    rows = e["against_inductance"]
    fig = Figure(196, T("A larger inductor needs less current to carry the same energy", "电感越大，储存同样的能量所需的电流越小"),
                 T(f"Least inductor current for zero-voltage switching against the inductance, both on logarithmic scales; the energy needed is {1e6 * v(d['charge']['energy_the_inductor_must_give']):.0f} {MU}J",
                   f"实现零电压开关所需的最小电感电流随电感量的变化，双对数坐标；所需能量为 {1e6 * v(d['charge']['energy_the_inductor_must_give']):.0f} {MU}J"),
                 T(f"A straight falling line on logarithmic axes from {v(rows[0]['least_current']):.1f} A at {1e6 * v(rows[0]['inductance']):.0f} microhenries to "
                   f"{v(rows[-1]['least_current']):.1f} A at {1e6 * v(rows[-1]['inductance']):.0f} microhenries. A marker shows the inductor of the lesson, "
                   f"{1e6 * v(d['inputs']['inductance']):.0f} microhenries, which needs {v(e['least_current']):.1f} A. Above the line the switching is soft, below it not.",
                   f"双对数坐标上一条下降的直线：从 {1e6 * v(rows[0]['inductance']):.0f} 微亨时的 {v(rows[0]['least_current']):.1f} A 到 {1e6 * v(rows[-1]['inductance']):.0f} 微亨时的 "
                   f"{v(rows[-1]['least_current']):.1f} A。标记点是本课的电感 {1e6 * v(d['inputs']['inductance']):.0f} 微亨，需要 {v(e['least_current']):.1f} A。直线以上是软开关，以下不是。"))
    plot = Plot(fig, 40, 12, 380, 140, (math.log10(1.5e-6), math.log10(1.4e-4)), (0.0, math.log10(20.0)))
    s = size("small")
    for value in (2e-6, 5e-6, 1e-5, 2e-5, 5e-5, 1e-4):
        fig.line(plot.px(math.log10(value)), plot.y, plot.px(math.log10(value)), plot.y + plot.h, "grid thin")
    for value, label in ((1.0, "1"), (2.0, "2"), (5.0, "5"), (10.0, unit("10", "A"))):
        fig.line(plot.x, plot.py(math.log10(value)), plot.x + plot.w, plot.py(math.log10(value)), "grid thin")
        fig.text(plot.x - units(6), plot.py(math.log10(value)) + s * 0.35, label, "s secf num", "end")
    plot.curve([(math.log10(v(r["inductance"])), math.log10(v(r["least_current"]))) for r in rows], "s1 thick")
    plot.marker(math.log10(v(d["inputs"]["inductance"])), math.log10(v(e["least_current"])), "s2f")
    plot.label(math.log10(v(d["inputs"]["inductance"])), math.log10(v(e["least_current"])), f"{v(e['least_current']):.1f} A", "start", dx=8, dy=-6)
    plot.xticks([math.log10(x) for x in (2e-6, 5e-6, 1e-5, 2e-5, 5e-5, 1e-4)], ["2", "5", "10", "20", "50", f"100 {MU}H"])
    fig.cursor = s * 0.8
    fig.legend([("line", "s1", T("least current", "最小电流")), ("dot", "s2f", T("inductor of the lesson", "本课的电感"))])
    return fig


def bars(fig: Figure, plot: Plot, parts) -> None:
    for k, (name, value, cls) in enumerate(parts):
        plot.bar(k + 0.5, value, 50.0, cls)
        fig.text(plot.px(k + 0.5), plot.py(value) - 5, f"{value:.2f} mJ", "s num", "middle")


def fig_loss() -> Figure:
    d = data()
    h = d["hard_switching"]
    parts = ((T("hard turn-on", "硬开通"), 1e3 * v(h["turn_on_energy"]), "s2f"), (T("of which capacitive", "其中电容部分"), 1e3 * v(h["of_which_capacitive"]), "s4f"),
             (T("turn-on at zero voltage", "零电压开通"), 0.0, "s3f"), (T("turn-off", "关断"), 1e3 * v(h["turn_off_energy"]), "s1f"))
    fig = Figure(196, T("Zero-voltage switching removes the turn-on loss; the turn-off loss stays", "零电压开关去掉了开通损耗；关断损耗还在"),
                 T("Energy lost in the channel of the representative MOSFET per switching event at the load current, in mJ",
                   "代表性 MOSFET 在负载电流下每次开关时沟道中损耗的能量，单位 mJ"),
                 T(f"Four bars. Hard turn-on loses {parts[0][1]:.2f} mJ, of which {parts[1][1]:.2f} mJ is the charge of the output capacitances "
                   f"pushed through the channel. Turn-on at zero voltage loses nothing. Turn-off loses {parts[3][1]:.2f} mJ either way.",
                   f"四根柱。硬开通损耗 {parts[0][1]:.2f} mJ，其中 {parts[1][1]:.2f} mJ 是输出电容的电荷流过沟道造成的。零电压开通没有损耗。关断在两种情况下都损耗 {parts[3][1]:.2f} mJ。"))
    plot = Plot(fig, 40, 14, 380, 130, (0.0, 4.0), (0.0, 0.72))
    plot.grid([0.2, 0.4, 0.6], ["0.2", "0.4", unit("0.6", "mJ")])
    plot.xaxis()
    bars(fig, plot, parts)
    fig.cursor = size("small") * 0.8
    fig.legend([("box", cls, name) for name, _, cls in parts])
    return fig


def fig_zero_current() -> Figure:
    d = data()
    z = d["zero_current"]
    parts = ((T("IGBT turn-off with its tail", "IGBT 关断（含拖尾）"), 1e3 * v(z["igbt_turn_off_energy_at_the_load_current"]), "s2f"),
             (T("recovery of a PiN diode", "PiN 二极管的反向恢复"), 1e3 * v(z["diode_recovery_event"]), "s4f"),
             (T("MOSFET turn-off", "MOSFET 关断"), 1e3 * v(z["mosfet_turn_off_energy"]), "s1f"))
    fig = Figure(196, T("Zero-current switching pays where the loss sits in the turn-off or in the diode", "损耗主要在关断或二极管上时，零电流开关才划算"),
                 T("Energy per event at the load current that switching at zero current avoids, in mJ; representative devices",
                   "负载电流下每次开关中可由零电流开关避免的能量，单位 mJ；代表性器件"),
                 T(f"Three bars. The turn-off of the representative IGBT, with its tail, loses {parts[0][1]:.2f} mJ. The recovery of a PiN diode "
                   f"costs {parts[1][1]:.2f} mJ. The turn-off of the MOSFET loses {parts[2][1]:.2f} mJ.",
                   f"三根柱。代表性 IGBT 的关断（含拖尾）损耗 {parts[0][1]:.2f} mJ。PiN 二极管的一次反向恢复损耗 {parts[1][1]:.2f} mJ。MOSFET 的关断损耗 {parts[2][1]:.2f} mJ。"))
    plot = Plot(fig, 40, 14, 380, 130, (0.0, 3.0), (0.0, 2.1))
    plot.grid([0.5, 1.0, 1.5, 2.0], ["0.5", "1", "1.5", unit("2", "mJ")])
    plot.xaxis()
    bars(fig, plot, parts)
    fig.cursor = size("small") * 0.8
    fig.legend([("box", cls, name) for name, _, cls in parts])
    return fig


FIGURES = {"z1-leg": fig_leg, "z1-charge": fig_charge, "z1-transition": fig_transition, "z1-condition": fig_condition, "z1-loss": fig_loss,
           "z1-zero-current": fig_zero_current}

INTERACTIVE = {
    "z1-transition": {"parameter": {"id": "current", "kind": "range", "label": lambda: T("Inductor current", "电感电流")},
                      "steps": lab.CURRENTS, "default": 8.0, "frame": fig_transition, "describe": transition_step},
}


def build() -> dict[str, str]:
    return kit.build(OUT, FIGURES, INTERACTIVE)


if __name__ == "__main__":
    kit.main(__doc__, OUT, "scripts/build_soft_switching_figures.py", build())
