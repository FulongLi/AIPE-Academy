"""Figures of the lesson hosting-capacity-and-voltage-rise, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import network_design as net  # noqa: E402
import re_hosting_capacity as lab  # noqa: E402
from figure_tools import Figure, Plot, Schematic, size, T, both, v, unit, narrow, sym

OUT = "assets/renewable-energy/grid-integration-and-systems"
PREFIX = "re11-"
LEAST, FULL, ABSORB = "s2", "s3", "s4"


@functools.lru_cache(maxsize=None)
def data(generation: float = lab.STEPS[1]) -> dict:
    return lab.analyse(generation=generation)


def kw(value: float, digits: int = 1) -> str:
    return f"{value / 1e3:.{digits}f} kW"


def pu(value: float) -> str:
    return f"{value:.3f} pu"


def percent(value: float, digits: int = 1) -> str:
    return f"{100 * value:.{digits}f} %"


def fig_feeder() -> Figure:
    path = data()["path"]
    ohms = lambda z: f"{v(z['r']):.3f} + j{v(z['x']):.3f} Ω"      # noqa: E731
    fig = Figure(470 if narrow() else 300,
                 T("Power sent back up a feeder raises the voltage where it is fed in", "沿馈线向上送回的功率会抬高并网点的电压"),
                 T("Single-line diagram of the course network; the plant stands at bus 4, and the grid holds bus 1",
                   "课程电网的单线图；电站接在母线 4，电网稳住母线 1 的电压"),
                 T("A single-line diagram from top to bottom: the grid, bus 1, transformer T1 and bus 2. From bus 2 cable A leads to bus 3 "
                   "with the load, and cable B leads to bus 4 with the plant. An arrow beside cable B points from the plant up towards bus 2.",
                   "一幅自上而下的单线图：电网、母线 1、变压器 T1 和母线 2。从母线 2 出发，电缆 A 通向接有负载的母线 3，电缆 B 通向接有电站的母线 4。"
                   "电缆 B 旁的箭头从电站向上指向母线 2。"))
    sch = Schematic(fig, y=22)
    sch.part("grid", (9, 3), "down", label=T("grid", "电网"), side="right")
    b1 = sch.bus((6, 4), 6, label=T("bus 1", "母线 1"), side="left")
    t1 = sch.part("transformer_2w", (9, 7), label="T1", side="right")
    b2 = sch.bus((2, 11), 14, label=T("bus 2", "母线 2"), side="left")
    ca = sch.part("impedance", (4, 14), "down", label=T("cable A", "电缆 A"), side="left")
    cb = sch.part("impedance", (14, 14), "down", label=T("cable B", "电缆 B"), side="left")
    b3 = sch.bus((2, 17), 4, label=T("bus 3", "母线 3"), side="left")
    b4 = sch.bus((12, 17), 4, label=T("bus 4", "母线 4"), side="left")
    sch.part("load", b3.point(2), label=T("load", "负载"))
    plant = sch.part("converter", (14, 21), inside=("3~", "="), open_pins=("b",), label=T("plant", "电站"), side="left")
    sch.wire((9, 3), b1.point(3))
    sch.wire(b1.point(3), t1.pin("p"))
    sch.wire(t1.pin("s"), b2.point(7))
    sch.wire(b2.point(2), ca.pin("b"))
    sch.wire(ca.pin("a"), b3.point(2))
    sch.wire(b2.point(12), cb.pin("b"))
    sch.wire(cb.pin("a"), b4.point(2))
    sch.wire(b4.point(2), plant.pin("a"))
    sch.arrow((17, 16), (17, 12), sym("P") + ", " + sym("Q"), side="right")
    sch.draw()
    fig.note(T(f"T1: {ohms(path['t1'])}; cable B: {ohms(path['cable_b'])}, both at 400 V", f"T1：{ohms(path['t1'])}；电缆 B：{ohms(path['cable_b'])}，均折算到 400 V"))
    return fig


def curve(name: str) -> list[tuple[float, float]]:
    return [(v(row[name]["generation"]) / 1e3, v(row[name]["voltage_at_bus_4"])) for row in data()["against_generation"]]


def texts(generation: float) -> tuple[str, str, str]:
    row = next(r for r in data()["against_generation"] if abs(v(r["least_load"]["generation"]) - generation) < 1e-6)
    least = row["least_load"]
    return pu(v(least["voltage_at_bus_4"])), percent(v(least["rise"]), 2), percent(v(least["loading_of_t1"]), 0)


def fig_rise(generation: float = lab.STEPS[1]) -> Figure:
    d = data()
    voltage, rise, loading = texts(generation)
    row = next(r for r in d["against_generation"] if abs(v(r["least_load"]["generation"]) - generation) < 1e-6)
    top = 1.0 + v(d["band"])
    small = size("small")
    head = small * 4.9
    fig = Figure(head + 150.0 + small * 2.0,
                 T("The voltage rises almost in a straight line with the generation, and the least load is the worst case",
                   "电压几乎随发电功率线性上升，而最小负载是最不利的情况"),
                 T("Voltage at bus 4 in per unit against the generation connected there, in kW; dashed: the top of the band",
                   "母线 4 的电压（标幺值）与接在该处的发电功率（kW）的关系；虚线：电压允许范围的上限"),
                 T("A plot of the voltage at bus 4 against the generation from 0 to 120 kilowatts with three rising lines. The steepest, at the "
                   "least load and unity power factor, starts at 1.000 and crosses the dashed top of the band at 1.05 near 108 kilowatts. A parallel "
                   "line with the full load on lies about 0.012 lower. The flattest, with reactive power absorbed, reaches about 1.027. A dot marks one generation.",
                   "母线 4 的电压随发电功率（0 到 120 kW）变化的图，有三条上升的线。最陡的一条对应最小负载、功率因数为 1，从 1.000 出发，"
                   "在约 108 kW 处穿过 1.05 的电压允许范围上限虚线。一条平行线对应满负载，大约低 0.012。最平的一条对应吸收无功功率，最高约 1.027。一个圆点标出所选的发电功率。"), fixed=True)
    fig.text(6.0, small * 1.0, T(f"Generation {kw(generation, 0)} at bus 4, least load", f"母线 4 发电 {kw(generation, 0)}，最小负载"), "s")
    fig.text(6.0, small * 2.3, T(f"voltage {voltage}, a rise of {rise}", f"电压 {voltage}，抬升 {rise}"), "s")
    fig.text(6.0, small * 3.6, T(f"T1 at {loading} of its rating" + ("" if row["least_load"]["within_the_band"] else "; voltage too high"),
                                 f"T1 负载率 {loading}" + ("" if row["least_load"]["within_the_band"] else "；电压已超出允许范围")), "s")
    plot = Plot(fig, 46, head, 374, 150.0, (0.0, 120.0), (0.98, 1.065))
    plot.grid([1.0, 1.02, 1.04, 1.06], ["1.00", "1.02", "1.04", unit("1.06", "pu")], zero=False)
    plot.xaxis()
    plot.curve([(0.0, top), (120.0, top)], "sec dash")
    plot.curve(curve("full_load"), FULL)
    plot.curve(curve("absorbing"), ABSORB)
    plot.curve(curve("least_load"), LEAST + " thick")
    plot.marker(generation / 1e3, v(row["least_load"]["voltage_at_bus_4"]), LEAST + "f")
    plot.xticks([0.0, 24.0, 48.0, 72.0, 96.0, 120.0], ["0", "24", "48", "72", "96", "120 kW"])
    fig.cursor = small * 0.4
    fig.legend([("line", LEAST, T("least load", "最小负载")), ("line", FULL, T("full load", "满负载")),
                ("line", ABSORB, T(f"least load, absorbing at power factor {lab.POWER_FACTOR:g}", f"最小负载，按功率因数 {lab.POWER_FACTOR:g} 吸收无功")),
                ("dash", "sec", T("top of the band", "电压允许范围上限"))])
    return fig


def rise_step(generation: float) -> dict:
    voltage, rise, loading = texts(generation)
    return {
        "number": generation / 1e3,
        "value": both(lambda: kw(generation, 0)),
        "alt": both(lambda: T(f"With {kw(generation, 0)} of generation at bus 4 and no load on the feeder, the voltage there is {voltage}, a rise of {rise}; "
                              f"transformer T1 carries {loading} of its rating.",
                              f"母线 4 接入 {kw(generation, 0)} 发电、馈线上没有负载时，该处电压为 {voltage}，抬升 {rise}；变压器 T1 的负载率为 {loading}。")),
        "readouts": [
            {"label": both(lambda: T("Voltage at bus 4", "母线 4 的电压")), "value": both(lambda: voltage)},
            {"label": both(lambda: T("Rise", "电压抬升")), "value": both(lambda: rise)},
            {"label": both(lambda: T("Loading of T1", "T1 的负载率")), "value": both(lambda: loading)},
        ],
    }


def bars(fig: Figure, rows: list[tuple[str, float, str, str]], top: float, y0: float = 4.0, full: float = 330.0) -> float:
    """Horizontal bars with their names above and their values at the end: (name, value, text, class)."""
    small = size("small")
    for name, value, text, cls in rows:
        fig.text(8.0, y0 + small * 0.95, name, "s secf")
        fig.add(f'<rect x="8" y="{y0 + small * 1.3:.2f}" width="{max(full * value / top, 0.6):.2f}" height="{small * 0.9:.2f}" rx="1.5" class="{cls}f" style="stroke:none"/>')
        fig.see(y0 + small * 2.2)
        fig.text(8.0 + full * value / top + 6.0, y0 + small * 2.1, text, "s num")
        y0 += small * 2.9
    return y0


def fig_limits() -> Figure:
    h = data()["hosting_capacity"]
    rows = [(T("voltage: the top of the band is reached", "电压：到达电压允许范围上限"), v(h["by_voltage"]), kw(v(h["by_voltage"])), LEAST),
            (T("transformer: T1 is at its rating", "变压器：T1 达到额定容量"), v(h["by_the_rating_of_t1"]), kw(v(h["by_the_rating_of_t1"])), "s1"),
            (T("cable: cable B is at its ampacity", "电缆：电缆 B 达到载流量"), v(h["by_the_ampacity_of_cable_b"]), kw(v(h["by_the_ampacity_of_cable_b"])), "s1"),
            (T("the plant of the course", "课程电站"), lab.PLANT, kw(lab.PLANT, 0), ABSORB)]
    small = size("small")
    fig = Figure(len(rows) * small * 2.9 + 10.0,
                 T("Voltage and transformer limit this feeder at nearly the same generation, and the transformer comes first", "电压和变压器几乎在同一发电功率处限制这条馈线，变压器最先到达"),
                 T("Generation at bus 4 at which each limit is met, at the least load and unity power factor",
                   "最小负载、功率因数为 1 时，母线 4 的发电功率到达各个限值时的大小"),
                 T("Four horizontal bars: " + "; ".join(f"{name}, {text}" for name, _, text, _ in rows) + ".",
                   "四根水平条：" + "；".join(f"{name}，{text}" for name, _, text, _ in rows) + "。"))
    bars(fig, rows, v(h["by_the_ampacity_of_cable_b"]) * 1.05)
    return fig


def fig_remedies() -> Figure:
    d = data()
    a = d["absorbing_reactive_power"]["at_the_capacity_by_voltage"]
    small = size("small")
    rise = [(T("rise, unity power factor", "电压抬升，功率因数为 1"), v(a["rise_at_unity"]), percent(v(a["rise_at_unity"])), LEAST),
            (T(f"rise, absorbing at {lab.POWER_FACTOR:g}", f"电压抬升，按 {lab.POWER_FACTOR:g} 吸收无功"), v(a["rise"]), percent(v(a["rise"])), ABSORB)]
    loss = [(T("losses, unity power factor", "损耗，功率因数为 1"), v(a["losses_at_unity"]), kw(v(a["losses_at_unity"]), 2), LEAST),
            (T(f"losses, absorbing at {lab.POWER_FACTOR:g}", f"损耗，按 {lab.POWER_FACTOR:g} 吸收无功"), v(a["losses"]), kw(v(a["losses"]), 2), ABSORB)]
    fig = Figure(4 * small * 2.9 + small * 1.2 + 10.0,
                 T("Absorbing reactive power halves the rise and is paid for in current", "吸收无功功率使电压抬升减半，代价是电流变大"),
                 T(f"At {kw(v(a['generation']))} of generation at bus 4 and the least load; rise and losses each to their own scale",
                   f"母线 4 发电 {kw(v(a['generation']))}、最小负载时；电压抬升和损耗各用自己的比例"),
                 T("Four horizontal bars in two pairs: " + "; ".join(f"{name}, {text}" for name, _, text, _ in rise + loss) + ".",
                   "四根水平条，分成两组：" + "；".join(f"{name}，{text}" for name, _, text, _ in rise + loss) + "。"))
    y = bars(fig, rise, v(a["rise_at_unity"]) * 1.5)
    bars(fig, loss, v(a["losses"]) * 1.2, y0=y + small * 1.2)
    return fig


def fig_reverse() -> Figure:
    d = data()
    r = d["reverse_flow"]
    small = size("small")
    fig = Figure(190, T("Once the generation passes the load, the transformer carries power back to the grid",
                        "发电功率一旦超过负载，变压器就向电网倒送功率"),
                 T("Active power that T1 takes from the grid, in kW, against the generation at bus 4; below zero the flow is reversed",
                   "T1 从电网取用的有功功率（kW）与母线 4 发电功率的关系；零线以下表示潮流反向"),
                 T(f"A plot against the generation from 0 to 120 kilowatts with two falling lines. With the full load of {kw(v(r['load']), 0)} on, the "
                   f"power through T1 starts above the load and crosses zero at {kw(v(r['generation_at_which_t1_reverses']))}. At the least load it starts at zero and is "
                   "negative for every generation.",
                   f"随发电功率（0 到 120 kW）变化的图，有两条下降的线。满负载 {kw(v(r['load']), 0)} 时，流过 T1 的功率从略高于负载的值出发，"
                   f"在 {kw(v(r['generation_at_which_t1_reverses']))} 处过零。最小负载时从零出发，任何发电功率下都为负。"))
    plot = Plot(fig, 46, 14, 374, 130, (0.0, 120.0), (-125.0, 55.0))
    plot.grid([-100.0, -50.0, 0.0, 50.0], ["−100", "−50", "0", unit("50", "kW")])
    for name, cls in (("least_load", LEAST), ("full_load", FULL + " thick")):
        plot.curve([(v(row[name]["generation"]) / 1e3, v(row[name]["power_into_t1_from_the_grid"]) / 1e3) for row in d["against_generation"]], cls)
    plot.marker(v(r["generation_at_which_t1_reverses"]) / 1e3, 0.0, FULL + "f")
    plot.xticks([0.0, 24.0, 48.0, 72.0, 96.0, 120.0], ["0", "24", "48", "72", "96", "120 kW"])
    fig.cursor = small * 0.8
    fig.legend([("line", FULL, T("full load", "满负载")), ("line", LEAST, T("least load", "最小负载")),
                ("dot", FULL + "f", T(f"reversal at {kw(v(r['generation_at_which_t1_reverses']))}", f"在 {kw(v(r['generation_at_which_t1_reverses']))} 处反向"))])
    return fig


FIGURES = {"re11-feeder": fig_feeder, "re11-rise": fig_rise, "re11-limits": fig_limits, "re11-remedies": fig_remedies, "re11-reverse": fig_reverse}

INTERACTIVE = {
    "re11-rise": {"parameter": {"id": "generation-at-bus-4", "kind": "range", "label": lambda: T("Generation connected at bus 4", "接在母线 4 的发电功率")},
                  "steps": lab.STEPS, "default": lab.STEPS[1], "frame": fig_rise, "describe": rise_step},
}
del net
