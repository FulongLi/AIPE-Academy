"""Figures of the lesson dual-active-bridge-fundamentals, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools
import math

import dual_active_bridge as lab  # noqa: E402
from figure_tools import Schematic, sym, narrow, Figure, Plot, size, T, both, v, unit, MINUS, MU, DEGREE

OUT = "assets/power-electronics/dual-active-bridge"
PREFIX = "x1-"


@functools.lru_cache(maxsize=None)
def data(phase_shift: float = 22.5) -> dict:
    return lab.analyse(phase_shift=phase_shift)


def kw(value: float) -> str:
    return f"{value / 1e3:.1f} kW"


def fig_circuit() -> Figure:
    d = data()
    i = d["inputs"]
    fig = Figure(330 if narrow() else 200,
                 T("Two bridges, a transformer and one inductor between them", "两个全桥、一台变压器，中间只有一只电感"),
                 T(f"{v(i['v1']):.0f} V at port 1, {v(i['v2']):.0f} V at port 2, turns ratio {v(i['turns_ratio']):.0f} : 1, "
                   f"{1e6 * v(i['inductance']):.0f} {MU}H in series",
                   f"端口 1 为 {v(i['v1']):.0f} V，端口 2 为 {v(i['v2']):.0f} V，匝比 {v(i['turns_ratio']):.0f} : 1，串联电感 {1e6 * v(i['inductance']):.0f} {MU}H"),
                 T("A circuit. At the left a DC capacitor feeds a full bridge of four switches. Between the midpoints of its two legs "
                   "lie an inductor and the primary winding of a transformer, in series. The secondary winding lies between the "
                   "midpoints of a second full bridge of four switches, which feeds a second DC capacitor at the right.",
                   "一个电路。左边的直流电容给四只开关组成的全桥供电。这个全桥两个桥臂的中点之间串联着一只电感和变压器的原边绕组。"
                   "副边绕组接在第二个全桥（也是四只开关）两个桥臂的中点之间，这个全桥接到右边的第二只直流电容。"))
    sch = Schematic(fig, y=22.0)

    def p(x, y):  # the second bridge: beside the first, or below it in the narrow edition
        return (x - 19, y + 14) if narrow() else (x, y)

    first = sch.part("capacitor", (2, 6), label=f"{v(i['v1']):.0f} V", side="left")
    sch.leg(7, 1)
    sch.leg(12, 1)
    coil = sch.part("inductor", (18, 4), "left", label=sym("L"))
    sch.wire(first.pin("a"), (2, 1), (12, 1))
    sch.wire(first.pin("b"), (2, 11), (12, 11))
    sch.wire((7, 5.5), (15, 5.5), (15, 4), coil.pin("a"))
    trafo = sch.part("transformer", p(23.25, 6), label=f"{v(i['turns_ratio']):.0f} : 1")
    if narrow():  # two rows, joined by the two terminals a and b
        sch.wire(coil.pin("b"), sch.terminal((22, 4), sym("a")))
        sch.wire((12, 6.5), (14, 6.5), (14, 8), sch.terminal((22, 8), sym("b")))
        sch.wire(sch.terminal(p(21, 4), sym("a"), side="left"), trafo.pin("p1"))
        sch.wire(sch.terminal(p(21, 8), sym("b"), side="left"), trafo.pin("p2"))
    else:
        sch.wire(coil.pin("b"), trafo.pin("p1"))
        sch.wire((12, 6.5), (14, 6.5), (14, 8), trafo.pin("p2"))
    sch.leg(p(32, 1)[0], p(32, 1)[1])
    sch.leg(p(37, 1)[0], p(37, 1)[1])
    second = sch.part("capacitor", p(41, 6), label=f"{v(i['v2']):.0f} V", side="right")
    sch.wire(trafo.pin("s1"), p(27, 4), p(27, 5.5), p(32, 5.5))
    sch.wire(trafo.pin("s2"), p(28, 8), p(28, 6.5), p(37, 6.5))
    sch.wire(p(32, 1), p(41, 1), second.pin("a"))
    sch.wire(p(32, 11), p(41, 11), second.pin("b"))
    sch.draw()
    return fig


def fig_waveforms(phase_shift: float = 22.5) -> Figure:
    d = data(phase_shift)
    point, wave = d["operating_point"], d["waveform"]
    v1, v2r = v(wave["bridge_1_voltage"]), v(wave["bridge_2_voltage_referred"])
    period = 1e6 / v(d["inputs"]["frequency"])
    shift = 1e6 * v(d["referred"]["phase_shift_as_time"])
    s = size("small")
    fig = Figure(s * 3.4 + 70.0 + 22.0 + 110.0,
                 T("The second bridge switches later; in between, the inductor sees the sum of both voltages and its current changes fast",
                   "第二个全桥晚一点动作；这段时间里电感承受两个电压之和，电流变化得快"),
                 T("Voltages of the two bridges, the second referred to the primary, and the inductor current over one period",
                   "一个周期内两个全桥的电压（第二个折算到原边）和电感电流"),
                 T("Two panels over one switching period. Above, two square waves of the same height; the second is shifted to the right "
                   "by the phase shift. Below, the inductor current: it rises steeply while the two voltages differ, stays level while "
                   "they are equal, falls steeply in the next half period and stays level again.",
                   "一个开关周期内的两幅图。上图是两个高度相同的方波，第二个向右移了一个移相角。下图是电感电流：两个电压不相等时陡升，"
                   "相等时保持不变，下半个周期里陡降，然后又保持不变。"), fixed=True)
    top = Plot(fig, 40, s * 3.4, 380, 70, (0.0, period), (-1.25 * v1, 1.25 * v1))
    top.grid([-v1, 0.0, v1], [f"{MINUS}{v1:.0f}", "0", unit(f"{v1:.0f}", "V")], zero=False)
    half = 0.5 * period
    top.steps([(0.0, v1), (half, -v1), (period, -v1)], "s1 thick")
    top.steps([(0.0, -v2r), (shift, v2r), (shift + half, -v2r), (period, -v2r)], "s2")
    low = Plot(fig, 40, s * 3.4 + 70.0 + 22.0, 380, 110, (0.0, period), (-66.0, 66.0))
    low.grid([-60.0, -30.0, 0.0, 30.0, 60.0], [f"{MINUS}60", f"{MINUS}30", "0", "30", unit("60", "A")])
    low.curve([(1e6 * v(r["time"]), v(r["current"])) for r in wave["current"]], "s3 thick")
    low.marker(0.0, v(point["current_when_bridge_1_switches"]), "s1f")
    low.marker(shift, v(point["current_when_bridge_2_switches"]), "s2f")
    low.xticks([0.0, 2.5, 5.0, 7.5, 10.0], ["0", "2.5", "5", "7.5", f"10 {MU}s"])
    fig.text(6.0, s * 1.0, T(f"{phase_shift:g}{DEGREE}: {kw(v(point['power']))}, {v(point['current_rms']):.1f} A RMS",
                             f"{phase_shift:g}{DEGREE}：{kw(v(point['power']))}，有效值 {v(point['current_rms']):.1f} A"), "s")
    fig.text(6.0, s * 2.4, T(f"{MINUS}{abs(v(point['current_when_bridge_1_switches'])):.1f} A when bridge 1 switches",
                             f"全桥 1 开关时电流为 {MINUS}{abs(v(point['current_when_bridge_1_switches'])):.1f} A"), "s secf")
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T("bridge 1", "全桥 1")), ("line", "s2", T("bridge 2, referred", "全桥 2（折算）")), ("line", "s3", T("inductor current", "电感电流")),
                ("dot", "s1f", T("bridge 1 switches", "全桥 1 开关")), ("dot", "s2f", T("bridge 2 switches", "全桥 2 开关"))])
    return fig


def waveform_step(phase_shift: float) -> dict:
    point = data(phase_shift)["operating_point"]
    p, rms, at = kw(v(point["power"])), v(point["current_rms"]), abs(v(point["current_when_bridge_1_switches"]))
    return {
        "number": phase_shift,
        "value": both(lambda: f"{phase_shift:g}{DEGREE}"),
        "alt": both(lambda: T(f"Phase shift of {phase_shift:g} degrees: the converter carries {p} with an inductor current of {rms:.1f} A RMS, "
                              f"and the current is {MINUS}{at:.1f} A when bridge 1 switches.",
                              f"移相角 {phase_shift:g} 度：变换器传输 {p}，电感电流有效值 {rms:.1f} A，全桥 1 开关时电流为 {MINUS}{at:.1f} A。")),
        "readouts": [
            {"label": both(lambda: T("Power", "功率")), "value": both(lambda: p)},
            {"label": both(lambda: T("Inductor current, RMS", "电感电流有效值")), "value": both(lambda: f"{rms:.1f} A")},
            {"label": both(lambda: T("Current when bridge 1 switches", "全桥 1 开关时的电流")), "value": both(lambda: f"{MINUS}{at:.1f} A")},
        ],
    }


def fig_power() -> Figure:
    d = data()
    point, top = d["operating_point"], v(d["largest_power"]["power"])
    i = d["inputs"]
    curve = [(a, lab.power(v(i["v1"]), v(d["referred"]["v2_referred_to_the_primary"]), v(i["frequency"]), v(i["inductance"]), math.radians(a)) / 1e3)
             for a in [0.5 * k for k in range(0, 181)]]
    fig = Figure(196, T("The power grows with the phase shift, ever more slowly, up to a quarter of the period",
                        "功率随移相角增大，但越来越慢，到四分之一周期为止"),
                 T("Power against the phase shift, in kW", "功率随移相角的变化，单位 kW"),
                 T(f"A curve that rises from zero, steeply at first and then ever more slowly, to {kw(top)} at 90 degrees. A marker stands at "
                   f"{v(point['phase_shift']):g} degrees and {kw(v(point['power']))}.",
                   f"一条从零开始上升的曲线，起初很陡，然后越来越平，在 90 度处达到 {kw(top)}。标记点位于 {v(point['phase_shift']):g} 度、{kw(v(point['power']))}。"))
    plot = Plot(fig, 40, 14, 380, 140, (0.0, 90.0), (0.0, 26.0))
    plot.grid([5.0, 10.0, 15.0, 20.0, 25.0], ["5", "10", "15", "20", unit("25", "kW")])
    plot.xaxis()
    fig.line(plot.x, plot.py(top / 1e3), plot.x + plot.w, plot.py(top / 1e3), "sec dash")
    plot.curve(curve, "s1 thick")
    plot.marker(v(point["phase_shift"]), v(point["power"]) / 1e3, "s2f")
    plot.label(v(point["phase_shift"]), v(point["power"]) / 1e3, kw(v(point["power"])), "start", dx=8.0, dy=4.0)
    plot.xticks([0.0, 22.5, 45.0, 67.5, 90.0], ["0", "22.5", "45", "67.5", f"90{DEGREE}"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("power", "功率")), ("dash", "sec", T(f"largest power, {kw(top)}", f"最大功率，{kw(top)}")),
                ("dot", "s2f", T("design point", "设计点"))])
    return fig


def current_curve(v2: float) -> list[tuple[float, float]]:
    i = data()["inputs"]
    out = []
    for k in range(0, 91):
        row = lab.describe(v(i["v1"]), v(i["turns_ratio"]) * v2, v(i["frequency"]), v(i["inductance"]), math.radians(max(k, 1e-6)))
        out.append((v(row["power"]) / 1e3, v(row["current_rms"])))
    return [(x, y) for x, y in out if x <= 15.0]


def fig_current() -> Figure:
    d = data()
    point = d["operating_point"]
    rows = {v(r["v2"]): r for r in d["against_output_voltage"]}
    low, high = min(rows), max(rows)
    fig = Figure(196, T("With unequal voltages a current flows even when no power is carried", "两边电压不相等时，不传输功率也有电流"),
                 T(f"Inductor current, RMS, against the power, for three voltages at port 2", "端口 2 取三种电压时，电感电流有效值随功率的变化"),
                 T(f"Three curves of current against power. The curve for {v(d['inputs']['v2']):.0f} V starts at zero and rises almost in a "
                   f"straight line. The curves for {low:.0f} V and {high:.0f} V start well above zero at no power and join the first only at high power.",
                   f"三条电流随功率变化的曲线。{v(d['inputs']['v2']):.0f} V 的曲线从零开始，几乎沿直线上升。{low:.0f} V 和 {high:.0f} V 的曲线在功率为零时"
                   f"就明显高于零，到大功率时才与第一条靠拢。"))
    plot = Plot(fig, 40, 14, 380, 140, (0.0, 15.0), (0.0, 22.0))
    plot.grid([5.0, 10.0, 15.0, 20.0], ["5", "10", "15", unit("20", "A")])
    plot.xaxis()
    for value, cls in ((low, "s4"), (high, "s3"), (v(d["inputs"]["v2"]), "s1 thick")):
        plot.curve(current_curve(value), cls)
    plot.marker(v(point["power"]) / 1e3, v(point["current_rms"]), "s2f")
    plot.label(v(point["power"]) / 1e3, v(point["current_rms"]), f"{v(point['current_rms']):.1f} A", "start", dx=8.0, dy=14.0)
    plot.xticks([0.0, 5.0, 10.0, 15.0], ["0", "5", "10", "15 kW"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", f"{v(d['inputs']['v2']):.0f} V"), ("line", "s4", f"{low:.0f} V"), ("line", "s3", f"{high:.0f} V"),
                ("dot", "s2f", T("design point", "设计点"))])
    return fig


def fig_soft() -> Figure:
    d = data()
    rows = d["against_output_voltage"]
    fig = Figure(196, T("Away from the matched voltage, one bridge loses the right current direction at light load",
                        "电压偏离匹配值时，轻载下总有一个全桥的电流方向不对"),
                 T("Power below which the current has the wrong direction at one bridge when it switches, in kW, against the voltage at port 2",
                   "低于此功率时，有一个全桥在开关时刻的电流方向不对；单位 kW，随端口 2 电压变化"),
                 T("Five bars against the voltage at port 2. " + " ".join(
                     f"At {v(r['v2']):.0f} V: {kw(v(r['power_below_which_one_bridge_loses_it']))}." for r in rows) +
                   " The bar at the matched voltage is zero.",
                   "随端口 2 电压变化的五根柱。" + "".join(
                       f"{v(r['v2']):.0f} V：{kw(v(r['power_below_which_one_bridge_loses_it']))}。" for r in rows) + "匹配电压处的柱为零。"))
    plot = Plot(fig, 40, 14, 380, 130, (0.0, float(len(rows))), (0.0, 10.5))
    plot.grid([2.0, 4.0, 6.0, 8.0, 10.0], ["2", "4", "6", "8", unit("10", "kW")])
    plot.xaxis()
    for k, r in enumerate(rows):
        value = v(r["power_below_which_one_bridge_loses_it"]) / 1e3
        cls = "s2f" if r["bridge_that_loses_it"] == "bridge 2" else "s1f"
        plot.bar(k + 0.5, value, 44.0, cls)
        fig.text(plot.px(k + 0.5), plot.py(value) - 5, f"{value:.1f}", "s num", "middle")
    plot.xticks([k + 0.5 for k in range(len(rows))], [f"{v(r['v2']):.0f}" if k < len(rows) - 1 else f"{v(r['v2']):.0f} V" for k, r in enumerate(rows)])
    fig.cursor = size("small") * 0.8
    fig.legend([("box", "s2f", T("wrong direction at bridge 2", "全桥 2 方向不对")), ("box", "s1f", T("wrong direction at bridge 1", "全桥 1 方向不对"))])
    return fig


FIGURES = {"x1-circuit": fig_circuit, "x1-waveforms": fig_waveforms, "x1-power": fig_power, "x1-current": fig_current, "x1-soft": fig_soft}

INTERACTIVE = {
    "x1-waveforms": {"parameter": {"id": "phase-shift", "kind": "range", "label": lambda: T("Phase shift", "移相角")},
                     "steps": lab.PHASE_SHIFTS, "default": 22.5, "frame": fig_waveforms, "describe": waveform_step},
}
