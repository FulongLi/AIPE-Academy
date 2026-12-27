"""Figures of the lesson wind-generator-and-converter-concepts, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import re_wind_generators as lab  # noqa: E402
from figure_tools import Figure, Plot, Schematic, size, T, both, v, unit, narrow
from _plant import WIND, kw

OUT = "assets/renewable-energy/wind-energy"
PREFIX = "re10-"
STATOR, ROTOR = "s2", "s4"
NAMES = {"fixed speed": ("fixed speed", "定速"), "doubly fed": ("doubly fed", "双馈"), "full converter": ("full converter", "全功率变换器")}
COLOURS = {"fixed speed": "s3", "doubly fed": "s2", "full converter": WIND}


@functools.lru_cache(maxsize=None)
def data(speed: float = 8.0) -> dict:
    return lab.analyse(wind_speed=speed)


def percent(value: float, digits: int = 1) -> str:
    return f"{100 * value:.{digits}f} %"


def fig_concepts() -> Figure:
    fig = Figure(600 if narrow() else 390,
                 T("Three ways from the turbine to the network: no converter, a converter for part of the power, a converter for all of it",
                   "从风轮到电网的三种方式：不用变换器、变换器只通过一部分功率、变换器通过全部功率"),
                 T("Single-line diagrams; G is the generator; gearbox and transformer are not drawn. In the middle the converter feeds the rotor winding",
                   "单线图；G 为发电机；齿轮箱和变压器没有画出。中间一种的变换器给转子绕组供电"),
                 T("Three single-line diagrams side by side on one network bus. Left, fixed speed: turbine, generator, network. Middle, doubly fed: "
                   "the stator of the generator goes straight to the network, and its rotor winding, the circle inside the generator, leads through two converters back to "
                   "back to the network. Right, full converter: turbine, generator, two converters back to back, network.",
                   "同一条电网母线上并排的三幅单线图。左：定速，风力机、发电机、电网。中：双馈，发电机定子直接接电网，转子绕组（发电机里面的那个圆）经两台背靠背的变换器接到电网。"
                   "右：全功率变换器，风力机、发电机、两台背靠背的变换器、电网。"))
    sch = Schematic(fig, y=22)
    bus = sch.bus((1, 26), 30, label=T("network", "电网"), side="below")
    for x, name in ((3, "fixed speed"), (12, "doubly fed"), (27, "full converter")):
        rotor = sch.part("wind_turbine", (x, 8), "down")
        machine = sch.part("machine_wound" if name == "doubly fed" else "machine_circuit", (x, 12), inside="G")
        sch.wire(rotor.pin("t"), machine.pin("a"))
        sch.label((x, 1), T(*NAMES[name]), side="above")
        if name == "full converter":
            first = sch.part("converter", (x, 17), inside=("3~", "="))
            second = sch.part("converter", (x, 22), inside=("=", "3~"))
            sch.wire(machine.pin("b"), first.pin("a"))
            sch.wire(first.pin("b"), second.pin("a"))
            sch.wire(second.pin("b"), bus.point(x - 1))
        else:
            sch.wire(machine.pin("b"), bus.point(x - 1))
        if name == "doubly fed":
            first = sch.part("converter", (x + 6, 16), inside=("3~", "="))
            second = sch.part("converter", (x + 6, 22), inside=("=", "3~"))
            sch.wire(machine.pin("r"), (x + 6, 12), first.pin("a"))
            sch.label((x + 6, 12), T("rotor winding", "转子绕组"), side="above")
            sch.wire(first.pin("b"), second.pin("a"))
            sch.wire(second.pin("b"), bus.point(x + 5))
            sch.label((x, 19), T("stator", "定子"), side="left")
    sch.draw()
    return fig


def rows() -> list[dict]:
    return data()["doubly_fed"]["against_wind_speed"]


def texts(speed: float) -> dict:
    row = next(r for r in rows() if v(r["wind_speed"]) == speed)
    power = abs(v(row["rotor_power"]))
    rotor = {"delivers": T(f"delivers {kw(power)}", f"送出 {kw(power)}"), "takes": T(f"takes {kw(power)}", f"吸收 {kw(power)}"),
             "carries nothing": T("carries nothing", "没有功率")}[row["rotor_circuit"]]
    return {"slip": percent(v(row["slip"])).replace("-", "−"), "speed": f"{v(row['rotor_speed']):.0f} rpm", "stator": kw(v(row["stator_power"])), "rotor": rotor,
            "total": kw(v(row["power"]))}


def fig_split(speed: float = 8.0) -> Figure:
    d = data()["doubly_fed"]
    t = texts(speed)
    row = next(r for r in rows() if v(r["wind_speed"]) == speed)
    small = size("small")
    head = small * 4.9
    fig = Figure(head + 150.0 + small * 2.0,
                 T("Below synchronous speed the rotor circuit takes power, above it the rotor circuit delivers power",
                   "低于同步转速时转子回路吸收功率，高于同步转速时转子回路送出功率"),
                 T("Power in kW of a doubly-fed generator on the rotor of the course plant against wind speed; losses left out",
                   "课程电站风轮上双馈发电机的功率（kW）与风速的关系；不计损耗"),
                 T(f"A plot against wind speed from 4 to 12 metres per second with three curves. The total power rises to the rating at about eleven. "
                   f"The stator power lies above it at low wind and below it at high wind. The rotor power is negative up to "
                   f"{v(d['wind_at_synchronous_speed']):.1f} metres per second, crosses zero there and rises to {kw(v(d['at_the_top']['rotor_power']))}. Dots mark one wind speed.",
                   f"随风速（4 到 12 m/s）变化的图，有三条曲线。总功率在约 11 m/s 处升到额定值。定子功率在低风速时高于总功率，高风速时低于总功率。"
                   f"转子功率在 {v(d['wind_at_synchronous_speed']):.1f} m/s 以下为负，在该处过零，然后升到 {kw(v(d['at_the_top']['rotor_power']))}。圆点标出所选风速。"), fixed=True)
    fig.text(6.0, small * 1.0, T(f"Wind {speed:g} m/s: turbine at {t['speed']}, slip {t['slip']}", f"风速 {speed:g} m/s：风轮 {t['speed']}，转差率 {t['slip']}"), "s")
    fig.text(6.0, small * 2.3, T(f"turbine {t['total']}, stator {t['stator']}", f"风力机 {t['total']}，定子 {t['stator']}"), "s")
    fig.text(6.0, small * 3.6, T(f"the rotor circuit {t['rotor']}", f"转子回路{t['rotor']}"), "s")
    plot = Plot(fig, 40, head, 380, 150.0, (4.0, 12.0), (-1.0, 5.5))
    plot.grid([0.0, 1.0, 2.0, 3.0, 4.0, 5.0], ["0", "1", "2", "3", "4", unit("5", "kW")])
    fine = [lab.doubly_fed(4.0 + 0.05 * k) for k in range(161)]
    for key, cls in (("power", "ink"), ("stator_power", STATOR + " thick"), ("rotor_power", ROTOR + " thick")):
        plot.curve([(v(r["wind_speed"]), v(r[key]) / 1e3) for r in fine], cls)
        plot.marker(speed, v(row[key]) / 1e3, cls.split()[0] + "f")
    plot.xticks([4.0, 6.0, 8.0, 10.0, 12.0], ["4", "6", "8", "10", "12 m/s"])
    fig.cursor = small * 0.4
    fig.legend([("line", "ink", T("turbine", "风力机")), ("line", STATOR, T("stator", "定子")), ("line", ROTOR, T("rotor circuit (above zero: delivers)", "转子回路（零线以上：送出）"))])
    return fig


def split_step(speed: float) -> dict:
    t = texts(speed)
    return {
        "number": speed,
        "value": both(lambda: f"{speed:g} m/s"),
        "alt": both(lambda: T(f"At {speed:g} m/s the turbine turns at {t['speed']}, a slip of {t['slip']}. The turbine gives {t['total']}: the stator carries {t['stator']} "
                              f"and the rotor circuit {texts(speed)['rotor']}.",
                              f"风速 {speed:g} m/s 时风轮转速为 {t['speed']}，转差率 {t['slip']}。风力机输出 {t['total']}：定子通过 {t['stator']}，转子回路{texts(speed)['rotor']}。")),
        "readouts": [
            {"label": both(lambda: T("Slip", "转差率")), "value": both(lambda: t["slip"])},
            {"label": both(lambda: T("Stator power", "定子功率")), "value": both(lambda: t["stator"])},
            {"label": both(lambda: T("Rotor circuit", "转子回路")), "value": both(lambda: texts(speed)["rotor"])},
        ],
    }


def fig_range() -> Figure:
    d = data()["doubly_fed"]
    small = size("small")
    fig = Figure(14.0 + 140.0 + small * 2.0,
                 T("What the converter buys is a range of speed", "变换器换来的是转速范围"),
                 T("Rotor speed in rpm against wind speed for the three concepts on the rotor of the course plant",
                   "课程电站风轮上三种方案的风轮转速（rpm）与风速的关系"),
                 T(f"A plot of rotor speed against wind speed from 3 to 14 metres per second. Fixed speed, held at the rated speed: a level line at {v(d['highest_rotor_speed']):.0f} rpm. "
                   f"Full converter: a straight line from the origin that reaches that speed at the rated wind and stays there. Doubly fed: level at "
                   f"{v(d['lowest_rotor_speed']):.0f} rpm at low wind, then on the same straight line, then level with the others.",
                   f"风轮转速随风速（3 到 14 m/s）变化的图。定速：一条位于 {v(d['highest_rotor_speed']):.0f} rpm 的水平线。全功率变换器：一条过原点的直线，"
                   f"在额定风速处到达这一转速后保持不变。双馈：低风速时停在 {v(d['lowest_rotor_speed']):.0f} rpm，随后与那条直线重合，最后与其他两种一样保持水平。"))
    plot = Plot(fig, 40, 14.0, 380, 140.0, (3.0, 14.0), (0.0, 360.0))
    plot.grid([100.0, 200.0, 300.0], ["100", "200", unit("300", "rpm")])
    for name, style in (("fixed speed", ""), ("doubly fed", " thick"), ("full converter", " dash")):    # the dashed line stays visible where two coincide
        plot.curve([(3.0 + 0.1 * k, lab.omega_of(name, 3.0 + 0.1 * k) * lab.RPM) for k in range(111)], COLOURS[name] + style)
    plot.xticks([4.0, 6.0, 8.0, 10.0, 12.0, 14.0], ["4", "6", "8", "10", "12", "14 m/s"])
    fig.cursor = small * 0.4
    fig.legend([("dash" if name == "full converter" else "line", COLOURS[name], T(*NAMES[name])) for name in ("fixed speed", "doubly fed", "full converter")])
    return fig


def bars(fig: Figure, rows_: list[tuple[str, float, str, str]], top: float, y0: float = 4.0, full: float = 300.0) -> float:
    """Horizontal bars with their names above and their values at the end: (name, value, text, class)."""
    small = size("small")
    for name, value, text, cls in rows_:
        fig.text(8.0, y0 + small * 0.95, name, "s secf")
        fig.add(f'<rect x="8" y="{y0 + small * 1.3:.2f}" width="{max(full * value / top, 0.6):.2f}" height="{small * 0.9:.2f}" rx="1.5" class="{cls}f" style="stroke:none"/>')
        fig.see(y0 + small * 2.2)
        fig.text(8.0 + full * value / top + 6.0, y0 + small * 2.1, text, "s num")
        y0 += small * 2.9
    return y0


def fig_rating() -> Figure:
    concepts = data()["concepts"]
    small = size("small")
    rating = [(T(f"converter, {NAMES[c['concept']][0]}", f"变换器，{NAMES[c['concept']][1]}"), v(c["converter_share"]),
               f"{kw(v(c['converter_rating']))}, {percent(v(c['converter_share']), 0)}", COLOURS[c["concept"]]) for c in concepts]
    energy = [(T(f"energy of a year, {NAMES[c['concept']][0]}", f"全年能量，{NAMES[c['concept']][1]}"), v(c["energy_against_the_full_converter"]),
               percent(v(c["energy_against_the_full_converter"])), COLOURS[c["concept"]]) for c in concepts]
    fig = Figure(6 * small * 2.9 + small * 1.2 + 10.0,
                 T("A quarter of the power through the converter brings nearly all of the energy", "只让四分之一的功率经过变换器，就得到几乎全部的能量"),
                 T("Above: active power through the converter, as a share of the rating of the turbine. Below: energy of a year against the full converter",
                   "上：通过变换器的有功功率占风力机额定功率的份额。下：全年能量与全功率变换器方案之比"),
                 T("Six horizontal bars in two groups: " + "; ".join(f"{name}, {text}" for name, _, text, _ in rating + energy) + ".",
                   "六根水平条，分成两组：" + "；".join(f"{name}，{text}" for name, _, text, _ in rating + energy) + "。"))
    y = bars(fig, rating, 1.0, full=240.0 if narrow() else 300.0)
    bars(fig, energy, 1.0, y0=y + small * 1.2, full=240.0 if narrow() else 300.0)
    return fig


def fig_stages() -> Figure:
    s = data()["course_turbine"]["at_the_wind_speed"]
    rows_ = [(T("at the shaft", "轴上"), v(s["shaft"]), kw(v(s["shaft"])), "s3"),
             (T("at the DC bus, after generator and rectifier", "直流母线处，经过发电机和有源整流器之后"), v(s["dc_bus"]), kw(v(s["dc_bus"])), WIND),
             (T("on the AC side, after the inverter", "交流侧，经过逆变器之后"), v(s["ac_side"]), kw(v(s["ac_side"])), "s2")]
    small = size("small")
    fig = Figure(len(rows_) * small * 2.9 + 10.0,
                 T("The course turbine: the rectifier sets the speed of the rotor, the inverter holds the DC bus", "课程风力机：整流器设定风轮转速，逆变器稳住直流母线"),
                 T(f"Power of the turbine of the course plant at {v(s['wind_speed']):g} m/s, stage by stage",
                   f"课程电站的风力机在 {v(s['wind_speed']):g} m/s 时逐级的功率"),
                 T("Three horizontal bars that shrink a little from one to the next: " + "; ".join(f"{name}, {text}" for name, _, text, _ in rows_) + ".",
                   "三根依次略微缩短的水平条：" + "；".join(f"{name}，{text}" for name, _, text, _ in rows_) + "。"))
    bars(fig, rows_, v(s["shaft"]) * 1.05, full=240.0 if narrow() else 300.0)
    return fig


FIGURES = {"re10-concepts": fig_concepts, "re10-split": fig_split, "re10-range": fig_range, "re10-rating": fig_rating, "re10-stages": fig_stages}

INTERACTIVE = {
    "re10-split": {"parameter": {"id": "wind-speed", "kind": "range", "label": lambda: T("Wind speed", "风速")},
                   "steps": lab.SPEEDS, "default": 8.0, "frame": fig_split, "describe": split_step},
}
