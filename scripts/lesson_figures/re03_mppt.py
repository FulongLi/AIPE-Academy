"""Figures of the lesson maximum-power-point-tracking, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools
import math

import plant_design as plant  # noqa: E402
import re_mppt_tracking as lab  # noqa: E402
import re_pv_string_shading as strings  # noqa: E402
from figure_tools import Schematic, Figure, Plot, size, narrow, T, both, v, unit, sym
from _plant import kw

OUT = "assets/renewable-energy/solar-photovoltaics"
PREFIX = "re03-"


@functools.lru_cache(maxsize=None)
def data(step: float = plant.MPPT_STEP) -> dict:
    return lab.analyse(step=step)


def fig_converter() -> Figure:
    a = data()["array"]
    fig = Figure(360 if narrow() else 250,
                 T("The boost converter holds the array at the voltage the tracker asks for", "Boost 变换器把阵列保持在跟踪器要求的电压上"),
                 T(f"The array on the {v(a['dc_bus']):.0f} V bus; the duty cycle of the switch sets the array voltage",
                   f"接在 {v(a['dc_bus']):.0f} V 母线上的阵列；开关的占空比决定阵列电压"),
                 T("A circuit. A photovoltaic array at the left, with a capacitor across it, feeds an inductor in the upper line. After the inductor a transistor leads "
                   "down to the lower line and a diode leads on to a capacitor, which is the DC bus. A block named tracker below the circuit "
                   "takes the voltage and the current of the array and sets the duty cycle of the transistor.",
                   "一个电路。左边的光伏阵列两端并联一只电容，并接到上方导线中的电感。电感之后，一只晶体管向下接到下方导线，一只二极管通向电容，这只电容就是直流母线。"
                   "电路下方名为跟踪器的方框取得阵列的电压和电流，并设定晶体管的占空比。"))
    sch = Schematic(fig, y=22.0)
    array = sch.part("pv_module", (2, 5), mirror=True, label=T("array", "阵列"), side="left")
    store = sch.part("capacitor", (7, 5), label=sym("C", "in"))
    coil = sch.part("inductor", (12, 2), "left", label=sym("L"))
    switch = sch.part("mosfet", (17, 5), label=sym("Q"), side="right")
    diode = sch.part("diode", (22, 2), "right", label=sym("D"))
    cap = sch.part("capacitor", (27, 5), label=T("DC bus", "直流母线"), value=f"{v(a['dc_bus']):.0f} V")
    sch.wire(array.pin("p"), (2, 2), coil.pin("a"))
    sch.wire((7, 2), store.pin("a"))
    sch.wire(coil.pin("b"), (17, 2), diode.pin("a"))
    sch.wire((17, 2), switch.pin("d"))
    sch.wire(diode.pin("k"), (27, 2), cap.pin("a"))
    sch.wire(array.pin("n"), (2, 8), (27, 8), cap.pin("b"))
    sch.wire(store.pin("b"), (7, 8))
    sch.wire(switch.pin("s"), (17, 8))
    gate = switch.pin("g")
    sch.box(gate[0] - 3, 11, 6, 3, [T("tracker", "跟踪器")], "accent f")
    sch.arrow((4, 8), (4, 12.5), cls="s2", thick=False)
    sch.arrow((4, 12.5), (gate[0] - 3, 12.5), sym("v") + ", " + sym("i"), side="below", thick=False)
    sch.arrow((gate[0], 11), gate, sym("d"), side="right", thick=False)
    sch.draw()
    return fig


def fig_duty() -> Figure:
    d = data()
    a, load = d["array"], d["fixed_load"]
    half, bus = v(load["irradiance"]), v(a["dc_bus"])
    top = bus * 0.85

    def curve(irradiance: float) -> list[tuple[float, float]]:
        return [(x, max(x * lab.array_current(x, irradiance), 0.0) / 1e3) for x in [2.0 * k for k in range(0, 340)] if x * lab.array_current(x, irradiance) >= 0.0]

    fig = Figure(226, T("A fixed resistance meets the maximum at one irradiance only; the duty cycle can follow it",
                        "固定电阻只在一种辐照度下对准最大功率点；占空比则可以跟着它走"),
                 T(f"Power of the array in kW against its voltage at 1000 and {half:.0f} W/m², 25 °C; below the voltage, the duty cycle that sets it",
                   f"1000 和 {half:.0f} W/m²、25 °C 下阵列功率随电压的变化，单位 kW；电压下方是对应的占空比"),
                 T(f"Two curves of power against voltage, the higher for full light and the lower for half the light, each with a dot at its "
                   f"maximum near 530 volts. A dashed parabola, the power in a fixed resistance, passes through the upper dot and meets the lower "
                   f"curve far to the left of its maximum, at {v(load['voltage']):.0f} volts.",
                   f"两条功率随电压变化的曲线，高的对应全光照，低的对应一半光照，各自在约 530 伏的极大值处有一个圆点。"
                   f"一条虚线抛物线表示固定电阻吸收的功率，它经过上面的圆点，却在 {v(load['voltage']):.0f} 伏处与下面的曲线相交，远在其极大值的左边。"))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, top), (0.0, 10.0))
    plot.grid([2.5, 5.0, 7.5, 10.0], ["2.5", "5", "7.5", unit("10", "kW")])
    plot.xaxis()
    resistance = v(load["resistance"])
    plot.curve([(x, x * x / resistance / 1e3) for x in [5.0 * k for k in range(0, 113)]], "sec dash")
    plot.curve(curve(half), "s1 thick")
    plot.curve(curve(lab.STC_G), "s2 thick")
    plot.marker(v(a["v_mp"]), v(a["p_mp"]) / 1e3, "s2f")
    plot.marker(v(load["voltage_of_that_maximum"]), v(load["maximum_power_there"]) / 1e3, "s1f")
    plot.marker(v(load["voltage"]), v(load["power"]) / 1e3, "s4f")
    plot.label(v(load["voltage"]), v(load["power"]) / 1e3, kw(v(load["power"])), "start", dx=6.0, dy=17.0)
    ticks = [0.0, 200.0, 400.0, 600.0]
    plot.xticks(ticks, ["0", "200", "400", "600 V"])
    for x in ticks:
        fig.text(plot.px(x), plot.y + plot.h + size("small") * 2.6, T("d = ", "d = ") + f"{1.0 - x / bus:.2f}", "s secf num", "middle")
    fig.cursor = size("small") * 2.2
    fig.legend([("line", "s2", "1000 W/m²"), ("line", "s1", f"{half:.0f} W/m²"), ("dash", "sec", T(f"fixed resistance, {resistance:.1f} Ω", f"固定电阻，{resistance:.1f} Ω")),
                ("dot", "s4f", T("where the resistance works", "电阻的工作点"))])
    return fig


def fig_climb() -> Figure:
    d = data()
    a, c = d["array"], d["climb"]
    rows = [(v(r["time"]), v(r["voltage"])) for r in c["trajectory"] if v(r["time"]) <= 3.0]
    visited = [v(x) for x in c["voltages_visited_in_steady_state"]]
    reach = v(c["time_to_the_first_reversal"])
    fig = Figure(214, T("Perturb and observe: step, compare, keep the direction or turn round", "扰动观察法：走一步，比一比，保持方向或掉头"),
                 T(f"Array voltage against time from open circuit, steps of {v(d['inputs']['step']):.0f} V every {1e3 * v(d['inputs']['period']):.0f} ms",
                   f"从开路出发的阵列电压随时间的变化，每 {1e3 * v(d['inputs']['period']):.0f} ms 走 {v(d['inputs']['step']):.0f} V"),
                 T(f"A staircase of voltage against time. It falls in equal steps from {v(c['start']):.0f} volts and reaches the voltage of the maximum "
                   f"power point, a dashed line at {v(a['v_mp']):.0f} volts, after {reach:.2f} seconds. From there it steps up and down over three "
                   f"voltages, {visited[0]:.0f}, {visited[1]:.0f} and {visited[2]:.0f} volts.",
                   f"一条电压随时间变化的阶梯线。它从 {v(c['start']):.0f} 伏开始等步下降，{reach:.2f} 秒后到达最大功率点电压（{v(a['v_mp']):.0f} 伏处的虚线）。"
                   f"此后它在 {visited[0]:.0f}、{visited[1]:.0f}、{visited[2]:.0f} 伏三个电压之间上下走动。"))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, 3.0), (500.0, 700.0))
    plot.grid([500.0, 550.0, 600.0, 650.0, 700.0], ["500", "550", "600", "650", unit("700", "V")], zero=False)
    plot.xaxis()
    plot.reference(v(a["v_mp"]), T("maximum power point", "最大功率点"), above=False)
    plot.steps(rows + [(3.0, rows[-1][1])], "s2 thick")
    plot.marker(reach, visited[0], "s2f")
    plot.label(reach, visited[0], f"{reach:.2f} s", "start", dx=4.0, dy=14.0)
    plot.xticks([0.0, 1.0, 2.0, 3.0], ["0", "1", "2", "3 s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T("array voltage", "阵列电压")), ("dash", "sec", T(f"maximum power point, {v(a['v_mp']):.0f} V", f"最大功率点，{v(a['v_mp']):.0f} V"))])
    return fig


def fig_conductance() -> Figure:
    d = data()
    a, g = d["array"], v(d["incremental_conductance"]["conductance_at_the_maximum"])
    rows = [(x, *lab.conductances(x)) for x in [400.0 + 2.5 * k for k in range(0, 105)]]
    fig = Figure(214, T("At the maximum the incremental conductance equals the conductance", "在最大功率点，电导增量等于电导"),
                 T("Conductance I/V and incremental conductance −dI/dV of the array in mS against its voltage, standard test conditions",
                   "标准测试条件下阵列的电导 I/V 和电导增量 −dI/dV 随电压的变化，单位 mS"),
                 T(f"Two curves against voltage. The conductance falls gently. The incremental conductance starts near zero and rises ever more "
                   f"steeply. They cross at {v(a['v_mp']):.0f} volts, the maximum power point, where both are {1e3 * g:.1f} millisiemens.",
                   f"两条随电压变化的曲线。电导缓缓下降。电导增量从接近零开始，越升越陡。两者在最大功率点 {v(a['v_mp']):.0f} 伏处相交，此处都是 {1e3 * g:.1f} 毫西门子。"))
    plot = Plot(fig, 40, 14, 380, 150, (400.0, 660.0), (0.0, 100.0))
    plot.grid([25.0, 50.0, 75.0, 100.0], ["25", "50", "75", unit("100", "mS")])
    plot.xaxis()
    plot.band(400.0, v(a["v_mp"]), "t1")
    plot.curve([(x, 1e3 * y) for x, y, _ in rows], "s1 thick")
    plot.curve([(x, 1e3 * y) for x, _, y in rows if 1e3 * y <= 100.0], "s2 thick")
    plot.marker(v(a["v_mp"]), 1e3 * g, "inkf")
    plot.label(v(a["v_mp"]), 1e3 * g, f"{1e3 * g:.1f} mS", "end", dx=-6.0, dy=-8.0)
    plot.label(404.0, 92.0, T("raise the voltage", "升高电压"), "start")
    plot.label(656.0, 40.0, T("lower the voltage", "降低电压"), "end")
    plot.xticks([400.0, 450.0, 500.0, 550.0, 600.0, 650.0], ["400", "450", "500", "550", "600", "650 V"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("conductance I/V", "电导 I/V")), ("line", "s2", T("incremental conductance −dI/dV", "电导增量 −dI/dV"))])
    return fig


def fig_shade() -> Figure:
    d = data()
    s = d["shade"]
    rest = s["tracker_from_open_circuit"]
    lit = [(x, x * lab.array_current(x) / 1e3) for x in [3.0 * k for k in range(0, 226)]]
    dim = [(x, x * lab.shaded_array_current(x) / 1e3) for x in [3.0 * k for k in range(0, 226)]]
    fig = Figure(214, T("Coming from open circuit, the tracker stops on the first hill it meets, not on the highest",
                        "从开路出发，跟踪器停在它遇到的第一座山峰上，而不是最高的那座"),
                 T(f"Power of the array in kW against its voltage; one module of each string at {v(s['irradiance_on_one_module_of_each_string']):.0f} W/m²",
                   f"阵列功率随电压的变化，单位 kW；每个组串各有一块组件处于 {v(s['irradiance_on_one_module_of_each_string']):.0f} W/m²"),
                 T(f"A plot of power against voltage. The dashed curve of the unshaded array has one maximum. The solid curve of the shaded array "
                   f"has its largest maximum of {kw(v(s['largest_maximum']['power']))} near {v(s['largest_maximum']['voltage']):.0f} volts and a lower one of "
                   f"{kw(v(s['second_maximum']['power']))} near {v(s['second_maximum']['voltage']):.0f} volts, where a marker shows the tracker resting.",
                   f"一幅功率随电压变化的图。虚线是无遮挡的阵列，只有一个极大值。实线是被遮挡的阵列：最大的极大值 {kw(v(s['largest_maximum']['power']))} "
                   f"在约 {v(s['largest_maximum']['voltage']):.0f} 伏处，较低的极大值 {kw(v(s['second_maximum']['power']))} 在约 {v(s['second_maximum']['voltage']):.0f} 伏处，"
                   f"标记显示跟踪器停在后者上。"))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, 720.0), (0.0, 10.0))
    plot.grid([2.5, 5.0, 7.5, 10.0], ["2.5", "5", "7.5", unit("10", "kW")])
    plot.xaxis()
    plot.curve(lit, "sec dash")
    plot.curve(dim, "s1 thick")
    plot.marker(v(s["largest_maximum"]["voltage"]), v(s["largest_maximum"]["power"]) / 1e3, "s3f")
    plot.label(v(s["largest_maximum"]["voltage"]), v(s["largest_maximum"]["power"]) / 1e3, kw(v(s["largest_maximum"]["power"])), "end", dx=-10.0, dy=-8.0)
    plot.marker(v(rest["mean_voltage"]), v(rest["mean_power"]) / 1e3, "s2f")
    plot.label(v(rest["mean_voltage"]), v(rest["mean_power"]) / 1e3, kw(v(rest["mean_power"])), "end", dx=-4.0, dy=30.0)
    plot.xticks([0.0, 200.0, 400.0, 600.0], ["0", "200", "400", "600 V"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("shaded array", "被遮挡的阵列")), ("dash", "sec", T("no shade", "无遮挡")),
                ("dot", "s2f", T("where the tracker rests", "跟踪器停留处")), ("dot", "s3f", T("largest maximum", "最大的极大值"))])
    return fig


def step_texts(step: float) -> tuple[str, str, str]:
    row = next(r for r in data()["against_step"] if v(r["step"]) == step)
    return (f"{v(row['time_from_open_circuit']):.2f} s", f"{v(row['power_lost_at_standard_test_conditions']):.1f} W",
            f"{v(row['largest_distance_from_the_maximum_during_the_edge']):.1f} V")


def fig_step(step: float = plant.MPPT_STEP) -> Figure:
    rows = data()["against_step"]
    reach, lost, stray = step_texts(step)
    small = size("small")
    upper, lower = 104.0, 84.0
    head = small * 4.9
    fig = Figure(head + upper + small * 2.4 + lower + small * 2.0,
                 T("A small step is slow and strays while the light changes; a large step wastes power all the time",
                   "步长小，找得慢，光照变化时还会走偏；步长大，则一直在浪费功率"),
                 T("Above: array voltage in V while the cloud of the synthetic day goes. Below: time from open circuit (left) and steady loss (right) against the step in V",
                   "上：合成日中云离开时的阵列电压，单位 V。下：从开路出发所需的时间（左）和稳态损失（右）随步长（V）的变化"),
                 T("Two plots. Above, the array voltage against time while the irradiance rises over thirty seconds: the tracker's voltage "
                   "wanders away from the dashed voltage of the true maximum and returns. Below, two small plots on logarithmic axes against the size of the step: "
                   "on the left the time to reach the maximum from open circuit, which falls; on the right the power lost in steady state, which rises.",
                   "两幅图。上图是辐照度在三十秒内上升时阵列电压随时间的变化：跟踪器的电压偏离虚线表示的真实最大功率点电压，然后回来。"
                   "下面是两幅对数坐标的小图，表示随步长的变化：左图是从开路到达最大功率点的时间，它下降；右图是稳态损失的功率，它上升。"), fixed=True)
    fig.text(6.0, small * 1.0, T(f"Step of {step:.0f} V: {reach} from open circuit", f"步长 {step:.0f} V：从开路出发需 {reach}"), "s")
    fig.text(6.0, small * 2.3, T(f"lost in steady state: {lost}", f"稳态损失：{lost}"), "s")
    fig.text(6.0, small * 3.6, T(f"strays by up to {stray} under the cloud edge", f"云的边缘经过时离最大功率点最远 {stray}"), "s")
    plot = Plot(fig, 40, head, 380, upper, (-5.0, 45.0), (400.0, 560.0))
    plot.band(0.0, lab.EDGE)
    plot.grid([400.0, 450.0, 500.0, 550.0], ["400", "450", "500", unit("550", "V")], zero=False)
    plot.xaxis()
    samples = [(t, x) for t, x, _ in lab.cloud(step)["samples"] if -5.0 <= t <= 45.0]
    plot.curve(samples, "s2 thin")
    plot.curve([(t, lab.maximum_at(t)[0]) for t in range(-5, 46)], "ink dash")
    plot.xticks([0.0, 15.0, 30.0, 45.0], ["0", "15", "30", "45 s"])
    here = next(r for r in rows if v(r["step"]) == step)
    # Two quantities with two units: two panels side by side, each with its own logarithmic axis, the same steps across.
    for x0, key, cls, name in ((40.0, "time_from_open_circuit", "s1", "s"), (250.0, "power_lost_at_standard_test_conditions", "s4", "W")):
        values = [math.log10(v(r[key])) for r in rows]
        bottom, top = math.floor(min(values)), math.ceil(max(values))
        low = Plot(fig, x0, head + upper + small * 2.4, 170, lower, (-0.4, 5.4), (bottom - 0.15, top + 0.15))
        for exponent in range(bottom, top + 1):
            label = f"{10.0 ** exponent:g}"
            fig.line(low.x, low.py(exponent), low.x + low.w, low.py(exponent), "grid thin")
            fig.text(low.x - 4.0, low.py(exponent) + small * 0.35, unit(label, name) if exponent == top else label, "s secf num", "end")
        low.xaxis()
        low.curve([(math.log2(v(r["step"])), math.log10(v(r[key]))) for r in rows], cls + " thick")
        low.marker(math.log2(step), math.log10(v(here[key])), cls + "f")
        low.xticks([math.log2(x) for x in lab.STEPS], [f"{x:.0f}" for x in lab.STEPS])
    fig.cursor = small * 0.4
    fig.legend([("line", "s2", T("array voltage", "阵列电压")), ("dash", "ink", T("true maximum", "真实最大功率点")),
                ("box", "accent", T("edge of the cloud", "云的边缘")), ("line", "s1", T("time from open circuit", "从开路出发的时间")),
                ("line", "s4", T("steady loss", "稳态损失"))])
    return fig


def step_step(step: float) -> dict:
    reach, lost, stray = step_texts(step)
    return {
        "number": step,
        "value": both(lambda: f"{step:.0f} V"),
        "alt": both(lambda: T(f"With steps of {step:.0f} V the tracker needs {reach} from open circuit to the maximum and loses {lost} in steady state; "
                              f"while the edge of the cloud passes it is up to {stray} away from the true maximum.",
                              f"步长为 {step:.0f} V 时，跟踪器从开路到达最大功率点需 {reach}，稳态损失 {lost}；云的边缘经过时，它离真实最大功率点最远 {stray}。")),
        "readouts": [
            {"label": both(lambda: T("Open circuit to maximum", "从开路到最大功率点")), "value": both(lambda: reach)},
            {"label": both(lambda: T("Lost in steady state", "稳态损失")), "value": both(lambda: lost)},
            {"label": both(lambda: T("Farthest from the maximum, cloud edge", "云的边缘经过时离最大功率点最远")), "value": both(lambda: stray)},
        ],
    }


FIGURES = {"re03-converter": fig_converter, "re03-duty": fig_duty, "re03-climb": fig_climb, "re03-conductance": fig_conductance,
           "re03-shade": fig_shade, "re03-step": fig_step}

INTERACTIVE = {
    "re03-step": {"parameter": {"id": "step", "kind": "range", "label": lambda: T("Size of the step", "步长")},
                  "steps": lab.STEPS, "default": plant.MPPT_STEP, "frame": fig_step, "describe": step_step},
}
