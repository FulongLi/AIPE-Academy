"""Figures of the lesson "Grid codes, reactive support and fault ride-through" (Power Systems, lesson 15), drawn from
labs/power-systems/ps_ride_through.py. The course network is an assumed design that describes no real site, and the
characteristics of its converter are assumed: no figure shows a number, a limit or a curve of a grid code, and none
is a measurement. The single-line diagram and the circuit are drawn with the schematic kit."""
from __future__ import annotations

import functools
import math

import network_design as nd
import ps_ride_through as lab
from figure_style import wrap
from figure_tools import MINUS, Figure, Plot, Schematic, T, both, narrow, size, sym, units, v

OUT = "assets/power-systems/modern-grids"
PREFIX = "ps15-"
DEFAULT = 0.7   # pu: the step of the interactive figure nearest the dip of the worked example


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


def bus(k: int) -> str:
    return T(f"bus {k}", f"母线 {k}")


def pu(quantity: dict, digits: int = 3) -> str:
    return f"{v(quantity):.{digits}f} pu"


def amp(quantity: dict) -> str:
    return f"{v(quantity):.1f} A"


def percent(quantity: dict, digits: int = 2) -> str:
    return f"{100.0 * v(quantity):.{digits}f} %"


def z_text(z: complex, digits: int = 4) -> str:
    """r + jx as the lessons print it."""
    return f"{z.real:.2f} + j{z.imag:.{digits}f}" if z.real else f"j{z.imag:.{digits}f}"


def weak(ratio: float = 5.0) -> dict:
    return next(row for row in result()["weak"] if v(row["short_circuit_ratio"]) == ratio)


# ----------------------------------------------------------------------------- key picture: the fault and the converter

def fig_network() -> Figure:
    d = result()["dip"]
    c = d["converter"]
    alone, with_current = pu(d["grid_alone"]["voltage_bus_2"]), pu(d["with_converter"]["voltage_bus_4"])
    two = pu(d["with_converter"]["voltage_bus_2"])
    fig = Figure(430, T("A fault on the neighbouring feeder leaves the converter a dip, not an interruption",
                        "相邻馈线上的故障留给变换器的是电压跌落，不是断电"),
                 T("Single-line diagram of the course network during a three-phase fault at bus 3, with the voltage of each 400 V bus in per unit of nominal "
                   "while the converter feeds in its current. Load neglected, generator set off. Calculated from assumed data, not measured",
                   "母线 3 三相短路期间课程网络的单线图，标出变换器注入电流时各 400 V 母线的电压（以额定电压为基准的标幺值）。忽略负载，发电机组断开。由假设数据计算，不是测量值"),
                 T(f"A single-line diagram from top to bottom. The grid feeds bus 1 at 11 kV and, through the transformer T1, bus 2 at 400 V. From bus 2 cable A "
                   f"leads to bus 3, where a fault joins the three phases and the voltage is zero. Bus 2 keeps {two}. Cable B leads from bus 2 to bus 4, "
                   f"where the converter stays connected and holds {with_current} with its own current. Without the converter both buses would keep {alone}.",
                   f"一幅自上而下的单线图。电网接到 11 kV 的母线 1，经变压器 T1 接到 400 V 的母线 2。电缆 A 从母线 2 通向母线 3，那里三相短路，电压为零。"
                   f"母线 2 保持 {two}。电缆 B 从母线 2 通向母线 4，变换器保持并网，靠自身的电流把母线 4 维持在 {with_current}。没有变换器时两条母线都只剩 {alone}。"))
    sch = Schematic(fig, y=22)
    sch.part("grid", (10, 3), "down", label=T("grid", "电网"), side="left")
    sch.bus((7, 3), 6, label=bus(1), value="11 kV")
    t1 = sch.part("transformer_2w", (10, 7), inside=("delta", "star_earthed"), label=sym("T", "1"))
    bus2 = sch.bus((2, 11), 20, label=bus(2), value=two)
    sch.wire((10, 3), t1.pin("p"))
    sch.wire(t1.pin("s"), bus2.point(8))
    cable_a = sch.part("impedance", (6, 15), label=T("cable A", "电缆 A"), side="left")
    bus3 = sch.bus((4, 18), 4, label=bus(3), value="0 pu", side="left")
    sch.wire(bus2.point(4), cable_a.pin("a"))
    sch.wire(cable_a.pin("b"), bus3.point(2))
    sch.wire(bus3.point(2), (6, 20))
    sch.part("ground", (6, 20), label=T("fault", "短路"), side="right")
    cable_b = sch.part("impedance", (18, 15), label=T("cable B", "电缆 B"))
    bus4 = sch.bus((16, 18), 4, label=bus(4), value=with_current)
    conv = sch.part("converter", (18, 21), inside=("3~", "="), open_pins=("b",), label=T("converter", "变换器"), value=T("connected", "保持并网"), accent=True)
    sch.wire(bus2.point(16), cable_b.pin("a"))
    sch.wire(cable_b.pin("b"), bus4.point(2))
    sch.wire(bus4.point(2), conv.pin("a"))
    sch.draw()
    fig.note(T(f"The grid alone leaves {alone} at bus 2 and bus 4. The converter then gives {pu(c['reactive_current'])} of its rated current as reactive "
               f"current and keeps {pu(c['active_current'], 2)} of active current: bus 2 rises to {two} and bus 4 to {with_current}, the values drawn. "
               f"Its characteristic is assumed.",
               f"仅由电网供电时，母线 2 和母线 4 剩下 {alone}。变换器随即提供额定电流 {pu(c['reactive_current'])} 的无功电流，并保持 {pu(c['active_current'], 2)} 的有功电流："
               f"母线 2 升到 {two}，母线 4 升到 {with_current}，即图中标出的值。它的特性是假设的。"))
    return fig


# ----------------------------------------------------------------------------- where each kind of requirement applies

def fig_ranges() -> Figure:
    s = size("small")
    band, dead, full, threshold = nd.VOLTAGE_BAND, nd.VOLT_VAR_DEADBAND, nd.VOLT_VAR_FULL, nd.DIP_THRESHOLD
    rows = [
        (0.0, threshold, "s1f", T(f"voltage dip, below {threshold:.1f} pu: stay connected, give reactive current",
                                  f"电压跌落（低于 {threshold:.1f} pu）：保持并网，提供无功电流")),
        (1.0 - band, 1.0 + band, "s2f", T(f"normal operation: within {100 * band:.0f} % of nominal",
                                           f"正常运行：电压允许范围，上下各 {100 * band:.0f} %")),
        (1.0 - dead, 1.0 + dead, "s3f", T(f"reactive power: none within {100 * dead:.0f} %, all at {100 * full:.0f} %",
                                           f"偏差在 {100 * dead:.0f} % 以内不发无功；到 {100 * full:.0f} % 时全部发出")),
    ]
    bar = 14.0
    labels = [wrap(name, "small", 412.0) for *_, name in rows]
    deep = max(len(lines) for lines in labels)       # lines of the longest label: every row gets that room
    pitch = s * 1.4 * deep + s * 0.5 + bar + 10.0
    top = s * 0.6
    fig = Figure(top + pitch * len(rows) + s * 2.2, T("Each kind of requirement has its own stretch of the voltage axis",
                                                       "每一类要求对应电压轴上的一段"),
                 T("Voltage at the converter in per unit of nominal, and the stretches in which this design's converter does each thing. The numbers are the "
                   "design's own assumed ones, not those of any grid code",
                   "变换器处的电压（以额定电压为基准的标幺值），以及本设计的变换器做每件事的电压区间。图中数值是本设计自己的假设值，不是任何并网导则的数值"),
                 T(f"Three horizontal bars over a voltage axis from 0 to 1.1 per unit. The first reaches from 0 to {threshold:.1f}: a voltage dip, in which the "
                   f"converter stays connected and gives reactive current. The second reaches from {1.0 - band:.2f} to {1.0 + band:.2f}: the voltage band of "
                   f"normal operation. The third, from {1.0 - dead:.2f} to {1.0 + dead:.2f}, is the dead band in which the converter gives no reactive power.",
                   f"电压轴从 0 到 1.1 标幺值，上面有三条水平条形。第一条从 0 到 {threshold:.1f}：电压跌落，变换器保持并网并提供无功电流。"
                   f"第二条从 {1.0 - band:.2f} 到 {1.0 + band:.2f}：正常运行的电压允许范围。第三条从 {1.0 - dead:.2f} 到 {1.0 + dead:.2f}，是变换器不发无功的死区。"))
    plot = Plot(fig, 14.0, top, 412.0, pitch * len(rows), (0.0, 1.1), (0.0, 1.0))
    ticks = [0.0, 0.2, 0.4, 0.6, 0.8, 0.9, 1.0, 1.1]
    for value in ticks:
        fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
    plot.xticks([0.0, 0.2, 0.4, 0.6, 0.9, 1.0], ["0", "0.2", "0.4", "0.6", "0.9", "1 pu"])
    plot.xaxis()
    for k, (low, high, cls, name) in enumerate(rows):
        y = top + k * pitch + 4.0
        for line, text in enumerate(labels[k]):
            fig.text(plot.x, y + s * (1.0 + 1.4 * line), text, "s num")
        fig.add(f'<rect x="{plot.px(low):.2f}" y="{y + s * (1.4 * deep + 0.1):.2f}" width="{plot.px(high) - plot.px(low):.2f}" height="{bar:.2f}" class="{cls}" style="stroke:none"/>')
    fig.cursor = s * 1.6
    fig.note(T(f"Between {threshold:.1f} and {1.0 - band:.2f} pu the voltage is outside the assumed band and above the assumed dip threshold: normal operation "
               f"continues and the reactive-power characteristic acts. A grid code also gives ranges of frequency, times, and limits of power quality; the design "
               f"holds none of these, and none is drawn.",
               f"在 {threshold:.1f} 到 {1.0 - band:.2f} pu 之间，电压已超出假设的电压允许范围，但仍高于假设的跌落阈值：继续按正常运行处理，无功功率随电压变化的特性起作用。"
               f"并网导则还规定频率范围、时间和电能质量限值；本设计不含这些量，图中也不画。"))
    return fig


# ----------------------------------------------------------------------------- the dip at the converter: the circuit

def fig_divider() -> Figure:
    d = result()["dip"]
    c = d["converter"]
    behind, za, zb = nd.thevenin(2), nd.cable_impedance(nd.CABLE_A_LENGTH), nd.cable_impedance(nd.CABLE_B_LENGTH)
    alone = pu(d["grid_alone"]["voltage_bus_2"])
    two, four = pu(d["with_converter"]["voltage_bus_2"]), pu(d["with_converter"]["voltage_bus_4"])
    current = f"{v(c['current']):.2f} pu, {amp(c['current_a'])}"
    seen = f"{d['impedance_seen_from_bus_4']['re']:.4f} + j{d['impedance_seen_from_bus_4']['im']:.4f}"
    fig = Figure(400, T("Bus 2 is the tap of a voltage divider, and the converter adds a little through its own path",
                        "母线 2 是分压器的抽头，变换器经自己的路径再抬高一点"),
                 T("Three-phase fault at bus 3, one phase, impedances per unit on 100 kVA: the grid as 1 pu behind its impedance, the converter as a current "
                   "source. Bus voltages with the converter's current. Calculated from assumed data, not measured",
                   "母线 3 三相短路，取一相，阻抗为以 100 kVA 为基准的标幺值：电网是阻抗后面的 1 pu 电源，变换器是电流源。母线电压已计入变换器的电流。由假设数据计算，不是测量值"),
                 T(f"A circuit. A source of 1 per unit feeds bus 2 through the impedance of the grid and the transformer, {z_text(behind)} per unit. From bus 2 "
                   f"the impedance of cable A, {z_text(za, 2)}, leads to bus 3, which the fault joins to the reference. Also from bus 2 the impedance of cable B, "
                   f"{z_text(zb, 2)}, leads to bus 4, where a current source, the converter, feeds in {current}. Bus 2 stands at {two} and bus 4 at {four}; "
                   f"without the converter both would stand at {alone}.",
                   f"一个电路。1 标幺值的电源经电网和变压器的阻抗 {z_text(behind)} 标幺值接到母线 2。从母线 2 出发，电缆 A 的阻抗 {z_text(za, 2)} 通向母线 3，短路把它接到参考点。"
                   f"同样从母线 2 出发，电缆 B 的阻抗 {z_text(zb, 2)} 通向母线 4，那里的电流源（变换器）注入 {current}。母线 2 为 {two}，母线 4 为 {four}；"
                   f"没有变换器时两者都是 {alone}。"))
    sch = Schematic(fig, y=24)
    source = sch.part("source_ac", (2, 3), label="1 pu", side="left")
    sch.part("ground", source.pin("n"))
    zs = sch.part("impedance", (7, 4), label=T("grid, ", "电网、") + sym("T", "1"), value=z_text(behind))
    bus2 = sch.bus((5, 7), 14, label=bus(2), value=two)
    za_part = sch.part("impedance", (7, 10), label=T("cable A", "电缆 A"), value=z_text(za, 2), side="left")
    bus3 = sch.bus((5, 13), 4, label=bus(3), side="left")
    sch.wire(source.pin("p"), (7, 1), zs.pin("a"))
    sch.wire(zs.pin("b"), bus2.point(2))
    sch.wire(bus2.point(2), za_part.pin("a"))
    sch.wire(za_part.pin("b"), bus3.point(2))
    sch.wire(bus3.point(2), (7, 15))
    sch.part("ground", (7, 15), label=T("fault", "短路"), side="right")
    zb_part = sch.part("impedance", (17, 10), label=T("cable B", "电缆 B"), value=z_text(zb, 2))
    bus4 = sch.bus((15, 13), 4, label=bus(4), value=four)
    conv = sch.part("source_current", (17, 16), label=T("converter", "变换器"), value=f"{v(c['current']):.2f} pu", accent=True)
    sch.wire(bus2.point(12), zb_part.pin("a"))
    sch.wire(zb_part.pin("b"), bus4.point(2))
    sch.wire(bus4.point(2), conv.pin("p"))
    sch.part("ground", conv.pin("n"))
    sch.draw()
    fig.note(T(f"Grid alone: {alone} at bus 2 and at bus 4. The converter's {current} flows back through cable B and the two paths in parallel behind bus 2, "
               f"{seen} pu in all.",
               f"仅电网供电：母线 2 和母线 4 均为 {alone}。变换器的 {current} 经电缆 B 和母线 2 后面并联的两条路径流回，合计 "
               f"{seen} pu。"))
    return fig


# ----------------------------------------------------------------------------- the currents in a dip (interactive)

@functools.lru_cache(maxsize=None)
def dip_row(voltage: float) -> dict:
    return next(row for row in result()["currents"] if v(row["voltage"]) == voltage)


@functools.lru_cache(maxsize=1)
def dip_curve() -> list[dict]:
    points = sorted({k / 200.0 for k in range(201)} | {nd.DIP_THRESHOLD - 1e-9})
    return [lab.currents_in_dip(voltage) for voltage in points]


def dip_readouts(voltage: float) -> list[tuple[tuple[str, str], str]]:
    row = dip_row(voltage)
    return [(("Reactive current", "无功电流"), f"{v(row['reactive_current']):.2f} pu, {amp(row['reactive_current_a'])}"),
            (("Active current", "有功电流"), f"{v(row['active_current']):.2f} pu, {amp(row['active_current_a'])}"),
            (("Power delivered", "送出的功率"), f"{v(row['active_power']) / 1e3:.2f} kW, {v(row['reactive_power']) / 1e3:.2f} kvar")]


def fig_dip(voltage: float | None = None) -> Figure:
    voltage = DEFAULT if voltage is None else voltage
    row = dip_row(voltage)
    limit = nd.CONVERTER_CURRENT_LIMIT
    before = lab.active_before()
    st, s = size("text"), size("small")
    side = 150.0
    top = s * 1.6
    height = top + side + s * 3.0 + st * 1.5 * 3 + 4.0
    values = dip_readouts(voltage)
    active, reactive = v(row["active_current"]), v(row["reactive_current"])
    fig = Figure(height, T("Below the threshold the reactive current comes first and the active current takes what the limit leaves",
                           "低于阈值时无功电流优先，有功电流只用限值剩下的余量"),
                 T(f"The converter's currents, RMS, per unit of its rated {nd.converter_rated_current():.2f} A. Left: reactive against active current, equal scales, "
                   f"inside the limit of {limit:.1f} pu. Right: both against the voltage that remains. The characteristic and the limit are assumed, not those of a grid code",
                   f"变换器的电流，有效值，以额定电流 {nd.converter_rated_current():.2f} A 为基准的标幺值。左：无功电流对有功电流，两轴比例相同，位于 {limit:.1f} pu 的限值之内。"
                   f"右：两个电流随残余电压的变化。特性和限值都是假设的，不是并网导则的数值"),
                 T(f"Two plots side by side. On the left a quarter circle of radius {limit:.1f} per unit, the current limit, in the plane of active current "
                   f"(horizontal) and reactive current (vertical); an arrow from the origin shows the current at a remaining voltage of {voltage:.1f} per unit: "
                   f"{v(row['active_current']):.2f} active and {v(row['reactive_current']):.2f} reactive. On the right both currents against the remaining voltage "
                   f"from 0 to 1 per unit: the reactive current is zero above {nd.DIP_THRESHOLD:.1f}, rises as the voltage falls and stays at {limit:.1f} below 0.4; "
                   f"the active current keeps {before:.1f} down to about 0.6 and then falls to zero at 0.4. Markers stand at {voltage:.1f} per unit.",
                   f"左右并排的两幅图。左图是有功电流（横轴）—无功电流（纵轴）平面上半径为 {limit:.1f} 标幺值的四分之一圆，即电流限值；从原点出发的箭头是残余电压 {voltage:.1f} 标幺值时的电流："
                   f"有功 {v(row['active_current']):.2f}，无功 {v(row['reactive_current']):.2f}。右图是两个电流随残余电压（0 到 1 标幺值）的变化：电压高于 {nd.DIP_THRESHOLD:.1f} 时无功电流为零，"
                   f"电压越低它越大，低于 0.4 后保持 {limit:.1f}；有功电流在电压降到约 0.6 之前保持 {before:.1f}，到 0.4 时降为零。标记点位于 {voltage:.1f} 标幺值处。"),
                 fixed=True)
    span = (0.0, 1.3)
    plane = Plot(fig, 60.0, top, side, side, span, span)
    plane.grid([0.0, 0.5, 1.0], ["0", "0.5", "1.0"], zero=False)
    for value in (0.5, 1.0):
        fig.line(plane.px(value), plane.y, plane.px(value), plane.y + plane.h, "grid thin")
    fig.line(plane.x, plane.y, plane.x, plane.y + plane.h, "zero thin")
    plane.xaxis()
    plane.xticks([0.0, 0.5, 1.0], ["0", "0.5", "1 pu"])
    plane.curve([(limit * math.cos(math.radians(a)), limit * math.sin(math.radians(a))) for a in range(0, 91, 2)], "sec dash")
    fig.line(plane.px(before), plane.py(0.0), plane.px(before), plane.py(math.sqrt(limit ** 2 - before ** 2)), "sec thin dot")
    fig.line(plane.px(0.0), plane.py(0.0), plane.px(active), plane.py(0.0), "s1 thick")
    fig.line(plane.px(0.0), plane.py(0.0), plane.px(0.0), plane.py(reactive), "s2 thick")
    if active and reactive:
        fig.line(plane.px(active), plane.py(0.0), plane.px(active), plane.py(reactive), "s2 thin dash")
        fig.line(plane.px(0.0), plane.py(reactive), plane.px(active), plane.py(reactive), "s1 thin dash")
        fig.arrow(plane.px(0.0), plane.py(0.0), plane.px(active), plane.py(reactive), "ink thick")
    plane.marker(active, reactive, "inkf")
    fig.text(plane.x, top - s * 0.7, T("reactive current", "无功电流"), "s secf")
    fig.text(plane.x + plane.w / 2.0, plane.y + plane.h + s * 2.6, T("active current", "有功电流"), "s secf", "middle")

    curve = dip_curve()
    both_ = Plot(fig, 262.0, top, 166.0, side, (0.0, 1.0), span)
    both_.grid([0.0, 0.5, 1.0], ["0", "0.5", "1.0"], zero=False)
    both_.reference(limit)
    both_.curve([(v(item["voltage"]), v(item["active_current"])) for item in curve], "s1 thick")
    both_.curve([(v(item["voltage"]), v(item["reactive_current"])) for item in curve], "s2 thick")
    fig.line(both_.px(voltage), both_.y, both_.px(voltage), both_.y + both_.h, "sec thin dash")
    both_.xaxis()
    both_.xticks([0.0, 0.5, 1.0], ["0", "0.5", "1 pu"])
    both_.marker(voltage, active, "s1f")
    both_.marker(voltage, reactive, "s2f")
    fig.text(both_.x, top - s * 0.7, T("both currents", "两个电流"), "s secf")
    fig.text(both_.x + both_.w / 2.0, both_.y + both_.h + s * 2.6, T("voltage that remains", "残余电压"), "s secf", "middle")

    lines = [T(f"at {voltage:.1f} pu: reactive current {values[0][1]}", f"残余电压 {voltage:.1f} pu：无功电流 {values[0][1]}"),
             T(f"active current {values[1][1]}", f"有功电流 {values[1][1]}"),
             T(f"power delivered {values[2][1]}", f"送出的功率 {values[2][1]}")]
    y = top + side + s * 3.0
    for line in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, line, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", "s2", T("reactive current", "无功电流")), ("line", "s1", T("active current", "有功电流")),
                ("dash", "sec", T(f"current limit, {limit:.1f} pu", f"电流限值 {limit:.1f} pu"))])
    return fig


def dip_step(voltage: float) -> dict:
    values = dip_readouts(voltage)
    name = f"{voltage:.1f} pu"
    return {
        "number": voltage,
        "value": both(lambda: name),
        "alt": both(lambda: T(f"With {name} of the voltage remaining, the converter gives a reactive current of {values[0][1]} and an active current of {values[1][1]}, "
                              f"and delivers {values[2][1]}.",
                              f"残余电压为 {name} 时，变换器提供 {values[0][1]} 的无功电流和 {values[1][1]} 的有功电流，送出 {values[2][1]}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: value)} for label, value in values],
    }


# ----------------------------------------------------------------------------- reactive power against voltage, strong and weak

def kvar(quantity: dict) -> str:
    return f"{v(quantity) / 1e3:.2f} kvar"


def fig_volt_var() -> Figure:
    r = result()
    s = size("small")
    strong, row = r["strong"], weak()
    dead, full = nd.VOLT_VAR_DEADBAND, nd.VOLT_VAR_FULL
    undisturbed = v(r["inputs"]["undisturbed_voltage"])
    power = v(r["inputs"]["active_power"])
    all_of_it = kvar(r["reactive_power"]["available"])
    kw = f"{power / 1e3:.0f} kW"
    ratio = v(row["short_circuit_ratio"])
    st, wk = strong["settled"], row["settled"]
    top = s * 1.2
    fig = Figure(top + 190.0 + s * 2.2, T("The same characteristic lifts a weak connection by per cents and a strong one hardly at all",
                                          "同一条特性能把弱连接的电压抬高几个百分点，对强连接几乎不起作用"),
                 T(f"Share of the reactive power the rating leaves at nominal voltage ({all_of_it} beside {kw}) against the voltage of the bus in pu: the "
                   f"characteristic, the limit of the rated current, and the line of each connection for a bus that would stand at {undisturbed:.2f} pu without "
                   f"reactive power. Characteristic assumed, not that of a grid code; first-order calculation",
                   f"投入比例随母线电压（pu）的变化，以额定电压下额定容量剩下的无功功率（{kw} 之外的 {all_of_it}）为 1：特性曲线、额定电流的限制，以及不发无功时"
                   f"母线电压为 {undisturbed:.2f} pu 的两种连接各自的直线。特性是假设的，不是并网导则的数值；一阶近似计算"),
                 T(f"A plot of the share of reactive power, from minus one (absorbs all) to plus one (supplies all), against voltage from 0.92 to 1.08 per unit. "
                   f"The characteristic is one below {1 - full:.2f}, falls to zero at {1 - dead:.2f}, stays zero up to {1 + dead:.2f} and falls to minus one at "
                   f"{1 + full:.2f}. A dashed curve that rises with the voltage and reaches one at nominal voltage is the share the rated current leaves beside "
                   f"{kw}. Two lines start at {undisturbed:.2f} on the zero line. The line of the strong connection is almost upright and stops at the dashed "
                   f"curve, at {pu(st['voltage'], 4)} with a share of {v(st['share']):.2f}, below the characteristic. The line of the weak connection, "
                   f"short-circuit ratio {ratio:g}, leans to the right and meets the characteristic at {pu(wk['voltage'], 4)} with a share of {v(wk['share']):.2f}.",
                   f"一幅图：纵轴是无功功率的投入比例，从负一（全部吸收）到正一（全部发出），横轴是电压，从 0.92 到 1.08 标幺值。特性曲线在 {1 - full:.2f} 以下为一，"
                   f"到 {1 - dead:.2f} 降为零，直到 {1 + dead:.2f} 保持为零，到 {1 + full:.2f} 降为负一。一条随电压上升、在额定电压处到达一的虚线，是输出 {kw} "
                   f"之外额定电流还容得下的比例。两条直线从零线上的 {undisturbed:.2f} 出发。强连接的直线几乎竖直，止于虚线，在 {pu(st['voltage'], 4)} 处，比例为 "
                   f"{v(st['share']):.2f}，低于特性曲线。短路比为 {ratio:g} 的弱连接的直线向右倾斜，与特性曲线交于 {pu(wk['voltage'], 4)}，比例为 {v(wk['share']):.2f}。"))
    low, high = 0.92, 1.08
    plot = Plot(fig, 44.0, top, 386.0, 190.0, (low, high), (-1.2, 1.2))
    plot.band(1.0 - dead, 1.0 + dead)
    plot.grid([-1.0, 0.0, 1.0], [f"{MINUS}1", "0", "+1"])
    for value in (0.95, 1.0, 1.05):
        fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
    plot.xticks([0.95, 0.98, 1.02, 1.05], ["0.95", "0.98", "1.02", "1.05 pu"] if not narrow() else ["0.95", "0.98", "1.02", "1.05"])
    # What the rated current leaves beside the active power, as a share of what it leaves at nominal voltage.
    whole = lab.reactive_available(power)
    if whole > 0.0:
        plot.curve([(x, lab.reactive_available(power, x) / whole) for x in (low + (1.0 - low) * k / 40.0 for k in range(41))], "sec dash")
    plot.curve([(low, 1.0), (1.0 - full, 1.0), (1.0 - dead, 0.0), (1.0 + dead, 0.0), (1.0 + full, -1.0), (high, -1.0)], "s3 thick")
    for cls, item in (("s1", strong), ("s2", row)):
        change = v(item["change_first_order"])
        ends = [(undisturbed + change * share, share) for share in (max(-1.0, (low - undisturbed) / change), 1.0)]
        plot.curve(ends, f"{cls} thick")
        plot.marker(v(item["settled"]["voltage"]), v(item["settled"]["share"]), f"{cls}f")
    plot.label(1.0, -0.6, T("dead band", "死区"), "middle", cls="s secf")
    plot.label(undisturbed, -0.6, T("strong", "强"), dx=units(7))
    plot.label(undisturbed + v(row["change_first_order"]), 1.0, T(f"weak, ratio {ratio:g}", f"弱，短路比 {ratio:g}"), "middle", dy=-units(5))
    fig.cursor = s * 1.6
    fig.legend([("line", "s3", T("characteristic of the converter", "变换器的特性")),
                ("dash", "sec", T(f"rated current beside {kw}", f"输出 {kw} 时额定电流的限制")),
                ("line", "s1", T(f"strong: bus 4, ratio {v(strong['short_circuit_ratio']):.0f}", f"强连接：母线 4，短路比 {v(strong['short_circuit_ratio']):.0f}")),
                ("line", "s2", T(f"weak connection, ratio {ratio:g}", f"弱连接，短路比 {ratio:g}"))])
    fig.note(T(f"By the first-order rule at nominal voltage all {all_of_it} would move the strong bus by {percent(strong['change_first_order'])} and the weak one "
               f"by {percent(row['change_first_order'], 1)}. Settled: strong {pu(st['voltage'], 4)} with {kvar(st['reactive_power'])}, a share of "
               f"{v(st['share']):.2f}, all the rated current leaves there; weak {pu(wk['voltage'], 4)} with {kvar(wk['reactive_power'])}, a share of {v(wk['share']):.2f}.",
               f"按额定电压下的一阶规则，全部 {all_of_it} 会使强连接的母线电压变化 {percent(strong['change_first_order'])}，使弱连接变化 {percent(row['change_first_order'], 1)}。"
               f"稳定点：强连接 {pu(st['voltage'], 4)}，{kvar(st['reactive_power'])}，比例 {v(st['share']):.2f}，这是额定电流在那里容得下的全部；"
               f"弱连接 {pu(wk['voltage'], 4)}，{kvar(wk['reactive_power'])}，比例 {v(wk['share']):.2f}。"))
    return fig


FIGURES = {
    "ps15-network": fig_network,
    "ps15-ranges": fig_ranges,
    "ps15-divider": fig_divider,
    "ps15-dip": fig_dip,
    "ps15-volt-var": fig_volt_var,
}

INTERACTIVE = {
    "ps15-dip": {
        "parameter": {"id": "remaining-voltage", "kind": "range", "label": lambda: T("Voltage that remains at the converter", "变换器处的残余电压")},
        "steps": lab.VOLTAGES, "default": DEFAULT,
        "frame": fig_dip, "describe": dip_step,
    },
}
