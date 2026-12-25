"""Figures of the lesson flyback-converter-fundamentals, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import flyback_converter as lab  # noqa: E402
from figure_tools import Schematic, sym, Figure, Plot, size, T, both, v, unit, MU

OUT = "assets/power-electronics/flyback"
PREFIX = "y1-"


@functools.lru_cache(maxsize=None)
def data(load_current: float = 2.5) -> dict:
    return lab.analyse(load_current=load_current)


def fig_circuit() -> Figure:
    d = data()
    i = d["inputs"]
    fig = Figure(190, T("The flyback converter: one core, two windings, a switch on one side and a diode on the other",
                        "反激变换器：一个磁芯、两个绕组，一侧是开关，另一侧是二极管"),
                 T(f"{v(i['v_in']):.0f} V in, {v(i['v_out']):.0f} V out, turns ratio {v(i['turns_ratio']):.0f} : 1; the two sides share no wire",
                   f"输入 {v(i['v_in']):.0f} V，输出 {v(i['v_out']):.0f} V，匝比 {v(i['turns_ratio']):.0f} : 1；两侧没有导线相连"),
                 T("A circuit in two parts that are joined only by a transformer. Left, a DC source feeds the primary winding, and a "
                   "transistor leads from the other end of that winding back to the source. Right, the secondary winding, connected the other way round, feeds a "
                   "diode, behind which a capacitor and a load resistor lie across the output.",
                   "由变压器连接起来的两部分电路。左边，直流电源接到原边绕组，绕组的另一端经一只晶体管回到电源。"
                   "右边，副边绕组反向连接，接一只二极管，二极管后面是并联在输出端的电容和负载电阻。"))
    sch = Schematic(fig, y=22.0)
    source = sch.part("source_dc", (2, 6), label=f"{v(i['v_in']):.0f} V", side="left")
    trafo = sch.part("transformer", (9.25, 4), label=f"{v(i['turns_ratio']):.0f} : 1")
    switch = sch.part("mosfet", (8, 9), label=sym("Q"))
    diode = sch.part("diode", (16, 2), "right", label=sym("D", "1"))
    cap = sch.part("capacitor", (20, 6), label=sym("C"))
    load = sch.part("resistor", (24, 6), label=f"{v(i['v_out']):.0f} V")
    sch.wire(source.pin("p"), (2, 2), trafo.pin("p1"))
    sch.wire(trafo.pin("p2"), switch.pin("d"))
    sch.wire(switch.pin("s"), (8, 12), (2, 12), source.pin("n"))
    # The secondary is wound the other way round: its dotted end is the return, so the diode blocks while the switch is on.
    sch.wire(trafo.pin("s2"), (13, 6), (13, 2), diode.pin("a"))
    sch.wire(diode.pin("k"), (24, 2), load.pin("a"))
    sch.wire((20, 2), cap.pin("a"))
    sch.wire(trafo.pin("s1"), (12, 2), (12, 10), (24, 10), load.pin("b"))
    sch.wire(cap.pin("b"), (20, 10))
    sch.draw()
    return fig


def fig_waveforms(load_current: float = 2.5) -> Figure:
    d = data(load_current)
    point, wave = d["operating_point"], d["waveform"]
    period = 1e6 / v(d["inputs"]["frequency"])
    s = size("small")
    fig = Figure(s * 3.4 + 150.0, T("The primary winding carries the core current while the switch is on, the secondary winding afterwards",
                                    "开关导通时磁芯电流走原边绕组，关断后走副边绕组"),
                 T("Currents of the two windings over two switching periods", "两个开关周期内两个绕组的电流"),
                 T("Two currents over two periods. The primary current rises in a straight line while the switch is on and is zero "
                   "afterwards. The secondary current is zero while the switch is on, then starts at its peak and falls in a straight "
                   "line. At light load it reaches zero before the period ends, and both currents stay at zero until the next period.",
                   "两个周期内的两个电流。开关导通时原边电流沿直线上升，其余时间为零。开关导通时副边电流为零，随后从峰值开始沿直线下降。"
                   "轻载时它在周期结束之前降到零，两个电流都保持为零，直到下一个周期。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 150, (0.0, 2.0 * period), (0.0, 6.5))
    plot.grid([2.0, 4.0, 6.0], ["2", "4", unit("6", "A")])
    plot.xaxis()
    primary, secondary = [], []
    for k in range(2):
        t = [1e6 * v(r["time"]) + k * period for r in wave]
        primary += [(t[0], 0.0), (t[0], v(wave[0]["primary"])), (t[1], v(wave[1]["primary"])), (t[1], 0.0), (t[3], 0.0)]
        secondary += [(t[0], 0.0), (t[1], 0.0), (t[1], v(wave[1]["secondary"])), (t[2], v(wave[2]["secondary"])), (t[2], 0.0), (t[3], 0.0)]
    plot.curve(secondary, "s2")
    plot.curve(primary, "s1 thick")
    plot.xticks([0.0, 5.0, 10.0, 15.0, 20.0], ["0", "5", "10", "15", f"20 {MU}s"])
    mode = T("continuous", "连续") if point["mode"] == "continuous" else T("discontinuous", "断续")
    fig.text(6.0, s * 1.0, T(f"Load {load_current:g} A: {mode}, duty cycle {v(point['duty_cycle']):.2f}", f"负载 {load_current:g} A：{mode}导通，占空比 {v(point['duty_cycle']):.2f}"), "s")
    fig.text(6.0, s * 2.4, T(f"peaks: {v(point['magnetising_current_peak']):.2f} A primary, {v(point['secondary_current_peak']):.2f} A secondary",
                             f"原边峰值 {v(point['magnetising_current_peak']):.2f} A，副边峰值 {v(point['secondary_current_peak']):.2f} A"), "s secf")
    fig.cursor = s * 0.8
    fig.legend([("line", "s1", T("primary current", "原边电流")), ("line", "s2", T("secondary current", "副边电流"))])
    return fig


def waveform_step(load_current: float) -> dict:
    point = data(load_current)["operating_point"]
    duty, peak, second = v(point["duty_cycle"]), v(point["magnetising_current_peak"]), v(point["secondary_current_peak"])
    continuous = point["mode"] == "continuous"
    return {
        "number": load_current,
        "value": both(lambda: f"{load_current:g} A"),
        "alt": both(lambda: T(f"Load current of {load_current:g} A: {'continuous' if continuous else 'discontinuous'} conduction with a duty cycle of {duty:.2f}; "
                              f"the primary current peaks at {peak:.2f} A and the secondary current at {second:.2f} A.",
                              f"负载电流 {load_current:g} A：{'连续' if continuous else '断续'}导通，占空比 {duty:.2f}；原边电流峰值 {peak:.2f} A，副边电流峰值 {second:.2f} A。")),
        "readouts": [
            {"label": both(lambda: T("Duty cycle", "占空比")), "value": both(lambda: f"{duty:.2f}")},
            {"label": both(lambda: T("Primary peak", "原边峰值")), "value": both(lambda: f"{peak:.2f} A")},
            {"label": both(lambda: T("Secondary peak", "副边峰值")), "value": both(lambda: f"{second:.2f} A")},
        ],
    }


def fig_ratio() -> Figure:
    d = data()
    i = d["inputs"]
    rows = d["against_turns_ratio"]
    classes = ("s3", "s1 thick", "s4")
    fig = Figure(196, T("The duty cycle sets the output voltage, and the turns ratio moves the whole curve",
                        "占空比决定输出电压，匝比则把整条曲线上下移动"),
                 T(f"Output voltage against the duty cycle at {v(i['v_in']):.0f} V in, continuous conduction, for three turns ratios",
                   f"输入 {v(i['v_in']):.0f} V、连续导通时，三种匝比下输出电压随占空比的变化"),
                 T(f"Three curves that rise ever more steeply with the duty cycle. A dashed line marks {v(i['v_out']):.0f} V; the curves cross it at duty cycles of "
                   + ", ".join(f"{v(r['duty_cycle']):.2f}" for r in rows) + " for turns ratios of " + ", ".join(f"{v(r['turns_ratio']):.0f}" for r in rows) + ".",
                   f"三条随占空比越升越陡的曲线。虚线标出 {v(i['v_out']):.0f} V；匝比为 " + "、".join(f"{v(r['turns_ratio']):.0f}" for r in rows)
                   + " 时，曲线与它相交处的占空比分别为 " + "、".join(f"{v(r['duty_cycle']):.2f}" for r in rows) + "。"))
    plot = Plot(fig, 40, 14, 380, 140, (0.0, 0.8), (0.0, 40.0))
    plot.grid([10.0, 20.0, 30.0, 40.0], ["10", "20", "30", unit("40", "V")])
    plot.xaxis()
    fig.line(plot.x, plot.py(v(i["v_out"])), plot.x + plot.w, plot.py(v(i["v_out"])), "sec dash")
    for r, cls in zip(rows, classes):
        n = v(r["turns_ratio"])
        points = [(x / 100.0, v(i["v_in"]) * (x / 100.0) / (n * (1.0 - x / 100.0))) for x in range(0, 81)]
        plot.curve([(x, y) for x, y in points if y <= 40.0], cls)
        plot.marker(v(r["duty_cycle"]), v(i["v_out"]), "s2f" if r["design_point"] else "secf")
    plot.xticks([0.0, 0.2, 0.4, 0.6, 0.8], ["0", "0.2", "0.4", "0.6", "0.8"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", cls.split()[0], T(f"turns ratio {v(r['turns_ratio']):.0f}", f"匝比 {v(r['turns_ratio']):.0f}")) for r, cls in zip(rows, classes)]
               + [("dash", "sec", f"{v(i['v_out']):.0f} V"), ("dot", "s2f", T("design point", "设计点"))])
    return fig


def fig_stress() -> Figure:
    d = data()
    rows = d["against_turns_ratio"]
    fig = Figure(196, T("More primary turns relieve the diode and load the switch", "原边匝数越多，二极管的电压应力越小，开关的电压应力越大"),
                 T("Voltage across the switch while it is off and reverse voltage across the diode, for three turns ratios, without the leakage spike",
                   "三种匝比下开关关断时承受的电压和二极管的反向电压，不含漏感尖峰"),
                 T("Three pairs of bars for the turns ratios " + ", ".join(f"{v(r['turns_ratio']):.0f}" for r in rows) + ". Switch: "
                   + ", ".join(f"{v(r['switch_voltage']):.0f} V" for r in rows) + ". Diode: " + ", ".join(f"{v(r['diode_voltage']):.0f} V" for r in rows) + ".",
                   "匝比为 " + "、".join(f"{v(r['turns_ratio']):.0f}" for r in rows) + " 的三组柱。开关：" + "、".join(f"{v(r['switch_voltage']):.0f} V" for r in rows)
                   + "。二极管：" + "、".join(f"{v(r['diode_voltage']):.0f} V" for r in rows) + "。"))
    plot = Plot(fig, 40, 14, 380, 130, (0.0, float(len(rows))), (0.0, 84.0))
    plot.grid([20.0, 40.0, 60.0, 80.0], ["20", "40", "60", unit("80", "V")])
    plot.xaxis()
    for k, r in enumerate(rows):
        for offset, key, cls in ((-0.17, "switch_voltage", "s1f"), (0.17, "diode_voltage", "s2f")):
            plot.bar(k + 0.5 + offset, v(r[key]), 34.0, cls)
            fig.text(plot.px(k + 0.5 + offset), plot.py(v(r[key])) - 5, f"{v(r[key]):.0f}", "s num", "middle")
    plot.xticks([k + 0.5 for k in range(len(rows))], [T(f"ratio {v(r['turns_ratio']):.0f}", f"匝比 {v(r['turns_ratio']):.0f}") for r in rows])
    fig.cursor = size("small") * 0.8
    fig.legend([("box", "s1f", T("switch", "开关")), ("box", "s2f", T("diode", "二极管"))])
    return fig


def fig_clamp() -> Figure:
    d = data()
    leak = d["leakage"]
    rows = leak["against_clamp_factor"]
    design = v(d["stress"]["switch_voltage_with_clamp"])
    fig = Figure(196, T("A clamp close to the reflected voltage is gentle on the switch and wasteful", "钳位电压贴近反射电压，开关的电压应力小，损耗却大"),
                 T(f"Power the clamp takes from a leakage inductance of {1e6 * v(leak['inductance']):.1f} {MU}H, against the voltage the switch then sees",
                   f"钳位电路从 {1e6 * v(leak['inductance']):.1f} {MU}H 漏感取走的功率，随开关所承受电压的变化"),
                 T(f"A falling curve of clamp power against switch voltage, steep at first and then nearly level. A marker stands at {design:.0f} V and "
                   f"{v(leak['clamp_power']):.1f} W.",
                   f"钳位功率随开关电压下降的曲线，起初很陡，然后趋于平缓。标记点位于 {design:.0f} V、{v(leak['clamp_power']):.1f} W。"))
    plot = Plot(fig, 40, 14, 380, 140, (50.0, 100.0), (0.0, 4.2))
    plot.grid([1.0, 2.0, 3.0, 4.0], ["1", "2", "3", unit("4", "W")])
    plot.xaxis()
    v_in, reflected = v(d["inputs"]["v_in"]), v(d["operating_point"]["reflected_output_voltage"])
    base = v(leak["power_without_the_clamp_factor"])
    curve = [(v_in + k / 100.0 * reflected, base * (k / 100.0) / (k / 100.0 - 1.0)) for k in range(118, 317)]
    plot.curve([(x, y) for x, y in curve if y <= 4.2], "s1 thick")
    for r in rows:
        if v(r["clamp_power"]) <= 4.2:
            plot.marker(v(r["switch_voltage"]), v(r["clamp_power"]), "s2f" if abs(v(r["switch_voltage"]) - design) < 1e-9 else "secf")
    plot.label(design, v(leak["clamp_power"]), f"{v(leak['clamp_power']):.1f} W", "start", dx=8.0, dy=-6.0)
    plot.xticks([50.0, 60.0, 70.0, 80.0, 90.0, 100.0], ["50", "60", "70", "80", "90", "100 V"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("clamp power", "钳位功率")), ("dot", "s2f", T("design point", "设计点")), ("dot", "secf", T("other clamp voltages of the lab", "实验中的其他钳位电压"))])
    return fig


FIGURES = {"y1-circuit": fig_circuit, "y1-waveforms": fig_waveforms, "y1-ratio": fig_ratio, "y1-stress": fig_stress, "y1-clamp": fig_clamp}

INTERACTIVE = {
    "y1-waveforms": {"parameter": {"id": "load-current", "kind": "range", "label": lambda: T("Load current", "负载电流")},
                     "steps": lab.LOAD_CURRENTS, "default": 2.5, "frame": fig_waveforms, "describe": waveform_step},
}
