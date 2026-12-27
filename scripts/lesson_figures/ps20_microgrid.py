"""Figures of the lesson "Microgrids: islanding, sharing and coming back" (Power Systems, lesson 20), drawn from
labs/power-systems/ps_microgrid.py. The island is the course network with the breaker at bus 1 open, an assumed
design that describes no real site; every figure is a calculation on it or a drawing of the principle, none is a
measurement. The two single-line diagrams are drawn with the schematic kit."""
from __future__ import annotations

import functools

import network_design as nd
import ps_microgrid as lab
from figure_tools import Figure, Plot, Schematic, T, both, narrow, num, size, sym, unit, units, v

OUT = "assets/power-systems/modern-grids"
PREFIX = "ps20-"
POWER_RANGE = (0.0, 50.0)        # kW, in every frame of the interactive figure
FREQUENCY_RANGE = (47.9, 50.2)   # Hz, in every frame of the interactive figure


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


@functools.lru_cache(maxsize=None)
def row(droop: float) -> dict:
    return next(item for item in result()["against_droop"] if v(item["converter_droop"]) == droop)


def bus(k: int) -> str:
    return T(f"bus {k}", f"母线 {k}")


def kw(value: float, digits: int = 2) -> str:
    return num(value / 1e3, digits, "kW")


def hz(value: float, digits: int = 2) -> str:
    return num(value, digits, "Hz")


def pu(value: float) -> str:
    return num(value, 3, "pu")


def percent(value: float, digits: int = 0) -> str:
    return num(value * 100.0, digits, "%")


# ----------------------------------------------------------------------------- key picture: the course network as an island

def fig_island() -> Figure:
    r = result()
    island = r["island"]
    volts = {k: island["voltage"][str(k)]["abs"] for k in (2, 3, 4)}
    set_power, converter_power = v(island["generator"]["power"]), v(island["converter"]["power"])
    fig = Figure(520, T("With the breaker at bus 1 open, the generator set and the converter carry the load between them, and the frequency says how hard they work",
                        "母线 1 处的断路器断开后，发电机组和变换器共同带起负载，频率反映它们出力的多少"),
                 T("Single-line diagram of the course network as an island, with the active power of each source from the power flow of the island; the voltages "
                   "below are per unit of 400 V. Calculated on assumed data, not a measurement",
                   "课程网络作为孤岛运行时的单线图，标出孤岛潮流算出的各电源有功功率；下面的电压是以 400 V 为基准的标幺值。由假设数据计算，不是测量值"),
                 T(f"A single-line diagram from top to bottom. The grid and bus 1 stand above a breaker that is marked open, so the transformer T1 below it "
                   f"carries nothing. Bus 2 at {volts[2]:.3f} per unit carries the generator set, which gives {set_power / 1e3:.1f} kilowatts, cable A to bus 3 "
                   f"at {volts[3]:.3f} per unit with the load of {v(island['load']['power']) / 1e3:.0f} kilowatts, and cable B to bus 4 at {volts[4]:.3f} per unit "
                   f"with the converter, which gives {converter_power / 1e3:.1f} kilowatts.",
                   f"一幅自上而下的单线图。电网和母线 1 位于一台标为“断开”的断路器上方，所以它下面的变压器 T1 不带任何功率。母线 2 的电压为 {volts[2]:.3f} 标幺值，"
                   f"上面接着输出 {set_power / 1e3:.1f} 千瓦的发电机组、通向母线 3（{volts[3]:.3f} 标幺值）和 {v(island['load']['power']) / 1e3:.0f} 千瓦负载的电缆 A，"
                   f"以及通向母线 4（{volts[4]:.3f} 标幺值）和输出 {converter_power / 1e3:.1f} 千瓦的变换器的电缆 B。"))
    # The narrow edition is placed by hand: a converter holds its marks from 12 units a step, which leaves 36 steps for the labels as well.
    sch = Schematic(fig, x=20.0 if narrow() else None, y=22, g=12.0 if narrow() else None)
    sch.part("grid", (10, 3), "down", label=T("grid", "电网"), side="left")
    sch.bus((7, 3), 6, label=bus(1))
    q1 = sch.part("breaker_open", (10, 6), label=T("open", "断开"), side="right", accent=True)
    t1 = sch.part("transformer_2w", (10, 11), inside=("delta", "star_earthed"), label=sym("T", "1"))
    q2 = sch.part("breaker", (10, 16))
    bus2 = sch.bus((2, 19), 23, label=bus(2))
    sch.wire((10, 3), q1.pin("a"))
    sch.wire(q1.pin("b"), t1.pin("p"))
    sch.wire(t1.pin("s"), q2.pin("a"))
    sch.wire(q2.pin("b"), bus2.point(8))
    q3 = sch.part("breaker", (4, 22))
    set_ = sch.part("machine", (4, 25), inside="G", label=T("generator set", "发电机组"), value=kw(set_power), side="below")
    sch.wire(bus2.point(2), q3.pin("a"))
    sch.wire(q3.pin("b"), set_.pin("t"))
    cable_a = sch.part("impedance", (14, 23), label=T("cable A", "电缆 A"))
    bus3 = sch.bus((12, 28), 4, label=bus(3), side="left")
    sch.part("load", bus3.point(2), label=T("load", "负载"), value=kw(v(island["load"]["power"]), 0))
    sch.wire(bus2.point(12), cable_a.pin("a"))
    sch.wire(cable_a.pin("b"), bus3.point(2))
    cable_b = sch.part("impedance", (23, 23), label=T("cable B", "电缆 B"))
    bus4 = sch.bus((21, 28), 4, label=bus(4))
    conv = sch.part("converter", (23, 31), inside=("3~", "="), open_pins=("b",), label=T("converter", "变换器"), value=kw(converter_power))
    sch.wire(bus2.point(21), cable_b.pin("a"))
    sch.wire(cable_b.pin("b"), bus4.point(2))
    sch.wire(bus4.point(2), conv.pin("a"))
    sch.draw()
    loss_a, loss_b = kw(v(island["branches"]["2-3"]["loss"])), kw(v(island["branches"]["2-4"]["loss"]))
    fig.note(T(f"The island runs at {hz(v(island['frequency']))}. The generator set holds bus 2 at {pu(volts[2])}; bus 3 is at {pu(volts[3])} and bus 4 at "
               f"{pu(volts[4])}. Cable A loses {loss_a} and cable B {loss_b}. Both sources have a droop of {percent(nd.G_DROOP)}. In this model the generator set "
               f"forms the island: it alone holds the voltage of bus 2 and gives all the reactive power. The converter follows its frequency droop and feeds at unity "
               f"power factor. The power flow is per unit on {nd.S_BASE / 1e3:.0f} kVA, with a load of constant active and reactive power.",
               f"孤岛运行在 {hz(v(island['frequency']))}。发电机组把母线 2 保持在 {pu(volts[2])}；母线 3 为 {pu(volts[3])}，母线 4 为 {pu(volts[4])}。"
               f"电缆 A 损耗 {loss_a}，电缆 B 损耗 {loss_b}。两个电源的下垂都是 {percent(nd.G_DROOP)}。在这个模型里，构网的是发电机组："
               f"只有它保持母线 2 的电压，并提供全部无功功率。变换器按自己的频率下垂以单位功率因数馈电。潮流用以 {nd.S_BASE / 1e3:.0f} kVA 为基准的标幺值，"
               f"负载取恒定的有功和无功功率。"))
    return fig


# ----------------------------------------------------------------------------- kinds of microgrid and the four roles

def fig_kinds() -> Figure:
    fig = Figure(470, T("A microgrid has one point of connection and four roles inside: something forms the grid, others feed it, store or consume",
                        "微电网只有一个并网点，内部有四种角色：有的构网，有的馈电，有的储能，有的用电"),
                 T("Single-line diagram of a hybrid microgrid: an AC busbar and a DC busbar joined by a converter. A drawing of the principle with no values; "
                   "the converters of the solar generator, the battery and the DC load are not drawn. It is not a measurement",
                   "混合微电网的单线图：一条交流母线和一条直流母线由一台变换器连接。这是原理图，没有数值；光伏、蓄电池和直流负载各自的变换器没有画出。不是测量值"),
                 T("A single-line diagram from top to bottom. The grid feeds an AC busbar through one breaker, the point of connection. On the AC busbar "
                   "hang a generator set, marked as forming the grid, and a load, marked as consuming. A converter joins the AC busbar to a DC busbar "
                   "below it. On the DC busbar hang a solar generator, marked as feeding, a battery, marked as storing, and a second load.",
                   "一幅自上而下的单线图。电网经过一台断路器（并网点）接到交流母线。交流母线上挂着标为“构网”的发电机组和标为“用电”的负载。"
                   "一台变换器把交流母线与它下面的直流母线连接起来。直流母线上挂着标为“馈电”的光伏、标为“储能”的蓄电池和第二个负载。"))
    sch = Schematic(fig, x=6.0 if narrow() else None, y=22, g=12.0 if narrow() else None)   # placed by hand in the narrow edition, as the key picture is
    sch.part("grid", (8, 3), "down", label=T("grid", "电网"), side="left")
    q1 = sch.part("breaker", (8, 6), label=T("point of connection", "并网点"), side="right")
    sch.wire((8, 3), q1.pin("a"))
    ac = sch.bus((2, 9), 22, label=T("AC busbar", "交流母线"))
    sch.wire(q1.pin("b"), ac.point(6))
    set_ = sch.part("machine", (5, 11), inside="G", label=T("generator set", "发电机组"), value=T("forms", "构网"), side="below")
    sch.wire(ac.point(3), set_.pin("t"))
    sch.part("load", (10, 11), label=T("load", "负载"), value=T("consumes", "用电"))
    sch.wire(ac.point(8), (10, 11))
    link = sch.part("converter", (21, 13), inside=("3~", "="), label=T("converter", "变换器"))
    sch.wire(ac.point(19), link.pin("a"))
    dc = sch.bus((2, 23), 22, label=T("DC busbar", "直流母线"))
    sch.wire(link.pin("b"), dc.point(19))
    solar = sch.part("pv_module", (5, 27), open_pins=("n",), label=T("solar", "光伏"), value=T("feeds", "馈电"), side="right")
    sch.wire(dc.point(3), solar.pin("p"))
    store = sch.part("battery", (13, 27), open_pins=("n",), label=T("battery", "蓄电池"), value=T("stores", "储能"), side="right")
    sch.wire(dc.point(11), store.pin("p"))
    sch.part("load", (21, 25), label=T("load", "负载"), value=T("consumes", "用电"))
    sch.wire(dc.point(19), (21, 25))
    sch.draw()
    fig.note(T("With the AC busbar alone this is an AC microgrid, with the DC busbar alone a DC microgrid, with both a hybrid one. The course network with "
               "the breaker at bus 1 open is an AC microgrid.",
               "只有交流母线时是交流微电网，只有直流母线时是直流微电网，两者都有时是混合微电网。母线 1 处断路器断开的课程网络是一个交流微电网。"))
    return fig


# ----------------------------------------------------------------------------- sharing by droop (interactive)

def readouts(droop: float) -> list[tuple[tuple[str, str], str]]:
    item = row(droop)
    return [(("Converter", "变换器"), kw(v(item["converter_power"]))),
            (("Generator set", "发电机组"), kw(v(item["generator_power"]))),
            (("Frequency of the island", "孤岛频率"), hz(v(item["frequency"])))]


def fig_droop(droop: float | None = None) -> Figure:
    droop = nd.CONVERTER_DROOP if droop is None else droop
    item = row(droop)
    converter, generator, frequency = (value for _, value in readouts(droop))
    rated_set, rated_converter = lab.generator_power() / 1e3, nd.CONVERTER_POWER / 1e3
    set_slope = nd.G_DROOP * nd.FREQUENCY / rated_set                 # Hz per kW
    slope = droop * nd.FREQUENCY / rated_converter
    loading = percent(v(item["converter_loading"]))
    st, s = size("text"), size("small")
    plot_h = 170.0
    height = 8.0 + plot_h + s * 1.9 + st * 1.5 * 3 + 4.0
    fig = Figure(height, T("Two sources on one island meet at one frequency; the flatter the converter's droop line, the more of the load it takes",
                           "同一孤岛上的两个电源在同一个频率上相遇；变换器的下垂线越平，它分担的负载越多"),
                 T(f"Frequency in Hz against active power in kW: the droop lines of the generator set ({percent(nd.G_DROOP)}) and of the converter "
                   f"({percent(lab.DROOPS[0])} to {percent(lab.DROOPS[-1])}: a variation, the design has {percent(nd.CONVERTER_DROOP)}), cable losses included. "
                   f"The lab does not cap the converter: beyond its rating of {rated_converter:.0f} kW its line is dashed. Calculated on assumed data, not measured",
                   f"频率（Hz）与有功功率（kW）的关系：发电机组的下垂线，下垂 {percent(nd.G_DROOP)}；变换器的下垂线，下垂从 {percent(lab.DROOPS[0])} 到 "
                   f"{percent(lab.DROOPS[-1])}，这是一种变化，课程设计取 {percent(nd.CONVERTER_DROOP)}。已计入电缆损耗。"
                   f"实验不对变换器限幅：超过其额定的 {rated_converter:.0f} kW 后，它的下垂线画成虚线。由假设数据计算，不是测量值"),
                 T(f"Two straight lines fall from 50 hertz at no load: the line of the generator set reaches 48 hertz at its rated {rated_set:.0f} kilowatts, the "
                   f"line of the converter, with a droop of {percent(droop)}, is steeper or flatter. A dashed level line at {frequency} cuts both; where it cuts "
                   f"them the generator set gives {generator} and the converter {converter}, {loading} of its rating.",
                   f"两条直线从空载时的 50 赫兹向下倾斜：发电机组的直线在额定 {rated_set:.0f} 千瓦处到达 48 赫兹；变换器的下垂为 {percent(droop)}，"
                   f"它的直线或陡或平。一条位于 {frequency} 的水平虚线与两条直线相交；在交点处，发电机组输出 {generator}，变换器输出 {converter}，为其额定值的 {loading}。"), fixed=True)
    plot = Plot(fig, 44, 8, 384, plot_h, POWER_RANGE, FREQUENCY_RANGE)
    plot.grid([48.0, 48.5, 49.0, 49.5, 50.0], ["48.0", "48.5", "49.0", "49.5", unit("50.0", "Hz")], zero=False)
    fig.line(plot.px(rated_converter), plot.y, plot.px(rated_converter), plot.y + plot.h, "sec dash thin")
    fig.line(plot.x, plot.py(v(item["frequency"])), plot.x + plot.w, plot.py(v(item["frequency"])), "s3 dash")
    plot.curve([(0.0, nd.FREQUENCY), (rated_set, nd.FREQUENCY - set_slope * rated_set)], "s1 thick")
    # The converter's line: solid up to its rating, dashed beyond, cut where it leaves the plot.
    last = min((nd.FREQUENCY - FREQUENCY_RANGE[0]) / slope, POWER_RANGE[1])
    plot.curve([(0.0, nd.FREQUENCY), (min(rated_converter, last), nd.FREQUENCY - slope * min(rated_converter, last))], "s2 thick")
    if last > rated_converter:
        plot.curve([(rated_converter, nd.FREQUENCY - slope * rated_converter), (last, nd.FREQUENCY - slope * last)], "s2 dash")
    plot.marker(v(item["generator_power"]) / 1e3, v(item["frequency"]), "s1f")
    plot.marker(v(item["converter_power"]) / 1e3, v(item["frequency"]), "s2f")
    plot.xticks([0, rated_converter, 20, 30, 40, rated_set], ["0", f"{rated_converter:.0f}", "20", "30", "40", unit(f"{rated_set:.0f}", "kW")])
    plot.xaxis()
    if item["converter_beyond_rating"]:
        held = item["converter_at_rating"]
        third = T(f"beyond its rating; at {rated_converter:.0f} kW: {hz(v(held['frequency']))}",
                  f"超过额定值；限制在 {rated_converter:.0f} kW 时：孤岛为 {hz(v(held['frequency']))}")
    else:
        third = T(f"the converter is within its rating of {rated_converter:.0f} kW", f"变换器在其 {rated_converter:.0f} kW 的额定值以内")
    lines = [T(f"droop {percent(droop)}: converter {converter}, set {generator}", f"下垂 {percent(droop)}：变换器 {converter}，机组 {generator}"),
             T(f"island {frequency}; converter loaded {loading}", f"孤岛频率 {frequency}；变换器为额定值的 {loading}"), third]
    y = 8.0 + plot_h + s * 1.9
    for text in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, text, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", "s1", T("generator set", "发电机组")), ("line", "s2", T("converter", "变换器")),
                ("dash", "s3", T("frequency of the island", "孤岛频率")),
                ("dash", "sec", T(f"rated power of the converter, {rated_converter:.0f} kW", f"变换器的额定功率 {rated_converter:.0f} kW"))])
    return fig


def droop_step(droop: float) -> dict:
    values = readouts(droop)
    name = percent(droop)
    over = row(droop)["converter_beyond_rating"]
    return {
        "number": round(droop * 100.0, 6),
        "value": both(lambda: name),
        "alt": both(lambda: T(f"Converter droop {name}: the converter gives {values[0][1]} and the generator set {values[1][1]}; the island runs at {values[2][1]}."
                              + (" The droop law asks more of the converter than its rating." if over else ""),
                              f"变换器下垂 {name}：变换器输出 {values[0][1]}，发电机组输出 {values[1][1]}；孤岛运行在 {values[2][1]}。"
                              + ("下垂特性要求变换器输出的功率超过了它的额定值。" if over else ""))),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: value)} for label, value in values],
    }


# ----------------------------------------------------------------------------- why reactive sharing is poor here

def fig_terms() -> Figure:
    r = result()
    b, a = r["voltage_terms"]["cable_b"], r["voltage_terms"]["cable_a"]
    power = v(b["p"]) / 1e3
    r_b, x_b = v(b["r"]), v(b["x"])
    top = nd.CONVERTER_POWER / 1e3
    rise = lambda z, value: z * value * 1e3 / nd.S_BASE * 100.0      # percent of nominal voltage for kW or kvar
    fig = Figure(200, T("In this cable a kilowatt moves the voltage four times as far as a kilovar: the voltage tells of active power, not of reactive power",
                        "在这条电缆上，1 千瓦对电压的影响是 1 千乏的四倍：电压反映的是有功功率，而不是无功功率"),
                 T(f"Voltage rise at bus 4 over bus 2 in % of 400 V against what the converter injects through cable B: active power in kW (the term r p) and, "
                   f"as a what-if, reactive power in kvar (the term x q). Calculated on assumed data, not measured",
                   "母线 4 相对母线 2 的电压升高，以 400 V 的百分数表示，与变换器经电缆 B 注入的功率的关系：有功功率，单位 kW，即 r p 项；"
                   "以及作为假想情况的无功功率，单位 kvar，即 x q 项。由假设数据计算，不是测量值"),
                 T(f"Two straight lines from the origin. The steeper one is the voltage rise for active power and passes through {percent(v(b['r_p']), 2)} at the "
                   f"{power:.2f} kilowatts the converter injects. The flatter one is the rise for the same number of kilovars and reaches only "
                   f"{percent(v(b['x_q_what_if']), 2)} there: a quarter, because the resistance of the cable is {v(b['r_over_x']):.0f} times its reactance.",
                   f"两条从原点出发的直线。较陡的一条是有功功率引起的电压升高，在变换器注入的 {power:.2f} 千瓦处为 {percent(v(b['r_p']), 2)}。"
                   f"较平的一条是同样数值的千乏引起的升高，在那里只有 {percent(v(b['x_q_what_if']), 2)}：四分之一，因为电缆的电阻是电抗的 {v(b['r_over_x']):.0f} 倍。"))
    plot = Plot(fig, 44, 8, 384, 160, (0.0, top), (0.0, 0.45))
    plot.grid([0.0, 0.1, 0.2, 0.3, 0.4], ["0", "0.1", "0.2", "0.3", unit("0.4", "%")])
    fig.line(plot.px(power), plot.y, plot.px(power), plot.y + plot.h, "sec dash thin")
    plot.curve([(0.0, 0.0), (top, rise(r_b, top))], "s1 thick")
    plot.curve([(0.0, 0.0), (top, rise(x_b, top))], "s2 thick")
    plot.marker(power, v(b["r_p"]) * 100.0, "s1f")
    plot.marker(power, v(b["x_q_what_if"]) * 100.0, "s2f")
    plot.label(power, v(b["r_p"]) * 100.0, percent(v(b["r_p"]), 2), "end", dx=-units(8), dy=-units(6))
    plot.label(power, v(b["x_q_what_if"]) * 100.0, percent(v(b["x_q_what_if"]), 2), "end", dx=-units(8), dy=-units(7))
    plot.xticks([0, 2, 4, 6, 8, top], ["0", "2", "4", "6", "8", unit(f"{top:.0f}", "kW")])
    plot.xaxis()
    fig.cursor = size("small") * 0.4
    fig.legend([("line", "s1", T(f"active power: r p, r = {v(b['r']):.2f} pu", f"有功功率：r p，r = {v(b['r']):.2f} pu")),
                ("line", "s2", T(f"reactive power: x q, x = {v(b['x']):.2f} pu", f"无功功率：x q，x = {v(b['x']):.2f} pu"))])
    fig.note(T(f"Marked: the {kw(v(b['p']))} the converter injects at unity power factor, and the same number of kvar for comparison. The power flow of the island "
               f"gives a rise of {percent(v(b['voltage_rise']), 2)}. On cable A the load's terms are {percent(v(a['r_p']), 2)} and {percent(v(a['x_q']), 2)}.",
               f"图中标出变换器以单位功率因数注入的 {kw(v(b['p']))}，以及用作比较的同样数值的 kvar。孤岛潮流给出的电压升高为 {percent(v(b['voltage_rise']), 2)}。"
               f"在电缆 A 上，负载的两项分别为 {percent(v(a['r_p']), 2)} 和 {percent(v(a['x_q']), 2)}。"))
    return fig


# ----------------------------------------------------------------------------- islanding and coming back

def fig_sequence() -> Figure:
    r = result()
    low, shift = v(r["island"]["frequency"]), v(r["secondary"]["shift"])
    nominal = nd.FREQUENCY
    fig = Figure(215, T("Out and back in five stages: the grid is lost, droop catches the load, secondary control restores the frequency, and only then the breaker closes",
                        "离网和并网的五个阶段：失去电网，下垂接住负载，二次调频恢复频率，然后断路器才合上"),
                 T("Frequency of bus 2 in Hz through the five stages. The levels are calculated on assumed data; the time axis has no scale and the changes "
                   "between the levels are drawn, not simulated. It is not a measurement",
                   "五个阶段中母线 2 的频率（Hz）。各段的数值由假设数据计算；时间轴没有刻度，各段之间的变化只是示意，没有仿真。不是测量值"),
                 T(f"A line of frequency through five numbered stages. In stage 1 it is level at 50 hertz. Where the breaker opens it falls, and in stage 2 it "
                   f"is level at {low:.2f} hertz. In stage 3 it rises back, in stage 4 it is level at 50 hertz again, and where the breaker closes stage 5 "
                   f"begins, still at 50 hertz.",
                   f"一条经过五个编号阶段的频率曲线。第 1 阶段它保持在 50 赫兹。断路器断开处频率下降，第 2 阶段保持在 {low:.2f} 赫兹。"
                   f"第 3 阶段频率回升，第 4 阶段又保持在 50 赫兹；断路器合上处开始第 5 阶段，仍是 50 赫兹。"))
    plot = Plot(fig, 44, 8, 384, 150, (0.0, 10.0), (47.9, 50.6))
    plot.grid([48.5, 49.0, 49.5, 50.0], ["48.5", "49.0", "49.5", unit("50.0", "Hz")], zero=False)
    for x in (2.0, 8.2):
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "sec dash thin")
    for x in (4.6, 6.0):
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    for x0, x1, level in ((0.0, 2.0, nominal), (2.4, 4.6, low), (6.0, 10.0, nominal)):
        plot.curve([(x0, level), (x1, level)], "s1 thick")
    plot.curve([(2.0, nominal), (2.4, low)], "s1 dash")
    plot.curve([(4.6, low), (6.0, nominal)], "s1 dash")
    for x, name in ((1.0, "1"), (3.3, "2"), (5.3, "3"), (7.1, "4"), (9.1, "5")):   # the stages, named along the foot of the plot
        plot.label(x, 47.9, name, "middle", dy=-units(7), cls="")
    plot.label(3.5, low, hz(low), "middle", dy=-units(8))
    plot.label(2.0, 50.6, T("opens", "断开"), "start", dx=units(5), dy=units(14))
    plot.label(8.2, 50.6, T("closes", "合上"), "start", dx=units(5), dy=units(14))
    plot.xticks([5.0], [T("time, no scale", "时间（无刻度）")])
    plot.xaxis()
    fig.cursor = size("small") * 0.4
    fig.note(T(f"1 Connected: the grid holds 50 Hz and, with these droop lines, carries the load. 2 The loss of the grid is detected and the breaker at bus 1 opens: "
               f"the two sources take the load at {hz(low)}. 3 Secondary control raises both droop lines by {hz(shift)}. 4 At 50 Hz the island is matched to the "
               f"grid in voltage, frequency and phase angle. 5 The breaker closes.",
               f"1 并网：电网保持 50 Hz，按这样的下垂线，负载由电网承担。2 检测到失去电网，母线 1 处的断路器断开：两个电源在 {hz(low)} 接住负载。"
               f"3 二次调频把两条下垂线都抬高 {hz(shift)}。4 在 50 Hz 下，使孤岛与电网的电压、频率和相角一致。5 断路器合上。"))
    return fig


FIGURES = {
    "ps20-island": fig_island,
    "ps20-kinds": fig_kinds,
    "ps20-droop": fig_droop,
    "ps20-terms": fig_terms,
    "ps20-sequence": fig_sequence,
}

INTERACTIVE = {
    "ps20-droop": {
        "parameter": {"id": "converter-droop", "kind": "range", "label": lambda: T("Droop of the converter", "变换器的下垂")},
        "steps": lab.DROOPS, "default": nd.CONVERTER_DROOP,
        "frame": fig_droop, "describe": droop_step,
    },
}
