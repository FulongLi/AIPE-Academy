"""Figures of the lesson safe-operating-area, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools
import math

import device_soa as soa_lab  # noqa: E402
from figure_tools import Figure, Plot, size, T, both, v, unit, MU
from _semiconductor import log_grid

OUT = "assets/power-electronics/devices-inside"
PREFIX = "a4-"


@functools.lru_cache(maxsize=None)
def soa(case: float = 25.0) -> dict:
    return soa_lab.analyse(case_temperature=case)


SOA_X, SOA_Y = (0.0, math.log10(1500.0)), (-1.0, math.log10(250.0))
LINE_CLASSES = ("s1 thick", "s2", "s3")


def soa_plot(fig: Figure, y: float, h: float) -> Plot:
    plot = Plot(fig, 40, y, 380, h, SOA_X, SOA_Y)
    log_grid(plot, [0.0, 1.0, 2.0, 3.0], ["1", "10", "100", "1000 V"], [-1.0, 0.0, 1.0, 2.0], ["0.1", "1", "10", unit("100", "A")])
    return plot


def clipped(points: list[tuple[float, float]], x_min: float, y_min: float) -> list[tuple[float, float]]:
    """A polyline cut where it leaves the plot at the left or at the bottom (coordinates in decades)."""
    out = []
    for a, b in zip(points, points[1:]):
        inside_a, inside_b = a[0] >= x_min and a[1] >= y_min, b[0] >= x_min and b[1] >= y_min
        if not inside_a and not inside_b:
            continue
        ends = []
        for p, q_, inside in ((a, b, inside_a), (b, a, inside_b)):
            if inside:
                ends.append(p)
                continue
            share = max((x_min - p[0]) / (q_[0] - p[0]) if p[0] < x_min else 0.0, (y_min - p[1]) / (q_[1] - p[1]) if p[1] < y_min else 0.0)
            ends.append((p[0] + share * (q_[0] - p[0]), p[1] + share * (q_[1] - p[1])))
        if not out or out[-1] != ends[0]:
            out.append(ends[0])
        out.append(ends[1])
    return out


def soa_lines(plot: Plot, data: dict, only=None) -> None:
    for line, cls in zip(data["lines"], LINE_CLASSES):
        if only is not None and line["pulse"] not in only:
            continue
        points = [(math.log10(v(p["voltage"])), math.log10(v(p["current"]))) for p in line["boundary"]]
        plot.curve(clipped(points, SOA_X[0], SOA_Y[0]), cls)


def pulse_name(line: dict) -> str:
    name = line["pulse"]
    return T("continuous", "连续") if name == "continuous" else name.replace("us", f"{MU}s")


def fig_soa_area() -> Figure:
    data = soa()
    lim = data["limits"]
    fig = Figure(246, T("Four limits enclose the safe operating area, and the limit of power moves out as the pulse gets shorter",
                        "四条界限围成安全工作区；脉冲越短，功率界限越向外移"),
                 T(f"Current against voltage of the representative MOSFET, both on logarithmic scales; case at {v(data['inputs']['case_temperature']):.0f} \u00b0C, "
                   "model lines with assumed figures",
                   f"代表性 MOSFET 的电流与电压，双对数坐标；壳温 {v(data['inputs']['case_temperature']):.0f} \u00b0C，采用假设参数的模型曲线"),
                 T(f"A closed area on logarithmic axes of voltage and current. At the left it is bounded by a rising straight line, the "
                   f"on-resistance. At the top by a horizontal line at {v(lim['largest_pulse_current']):.0f} A, the largest pulse current. At the "
                   f"right by a vertical line at {v(lim['rated_voltage']):.0f} V. Between them run three falling straight lines of constant power, "
                   "one for continuous operation and one each for pulses of 10 milliseconds and 1 millisecond, each further out than "
                   "the one before.",
                   f"电压和电流双对数坐标上的一块封闭区域。左边的界限是一条上升的直线，即导通电阻。上边是 {v(lim['largest_pulse_current']):.0f} A 处的水平线，"
                   f"即最大脉冲电流。右边是 {v(lim['rated_voltage']):.0f} V 处的竖线。它们之间有三条下降的等功率直线：一条对应连续工作，"
                   "另外两条分别对应 10 毫秒和 1 毫秒的脉冲，每一条都比前一条更靠外。"))
    plot = soa_plot(fig, 10, 190)
    soa_lines(plot, data)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", cls.split()[0], f"{pulse_name(line)}: {v(line['allowed_power']):.0f} W") for line, cls in zip(data["lines"], LINE_CLASSES)])
    return fig


def fig_soa_impedance() -> Figure:
    data = soa()
    stages = soa_lab.STAGES
    fig = Figure(214, T("A short pulse heats only the chip and what lies next to it, so the junction sees a small thermal impedance",
                        "短脉冲只来得及加热芯片及其紧邻的部分，所以结看到的热阻抗很小"),
                 T("Thermal impedance from junction to case against the length of a single pulse, both on logarithmic scales; assumed network",
                   "结到壳的热阻抗随单个脉冲长度的变化，双对数坐标；假设的热网络"),
                 T(f"A curve on logarithmic axes that rises from the lower left and flattens at the right, at the thermal resistance of "
                   f"{v(data['limits']['thermal_resistance_junction_to_case']):.1f} kelvin per watt. Two points are marked on it, at pulse lengths of "
                   "1 millisecond and 10 milliseconds.",
                   f"双对数坐标上的一条曲线，从左下方上升，到右边在 {v(data['limits']['thermal_resistance_junction_to_case']):.1f} K/W 的热阻处变平。"
                   "曲线上标出了两个点，脉冲长度分别为 1 毫秒和 10 毫秒。"))
    plot = Plot(fig, 40, 10, 380, 150, (-3.4, 1.0), (-1.6, 0.0))
    log_grid(plot, [-3.0, -2.0, -1.0, 0.0, 1.0], ["1 ms", "10 ms", "100 ms", "1 s", "10 s"], [-1.0, math.log10(0.5)], ["0.1", unit("0.5", "K/W")])
    plot.curve([(x / 20.0, math.log10(soa_lab.loss_core.foster_impedance(stages, 10.0 ** (x / 20.0)))) for x in range(-68, 21)], "s1 thick")
    for line, cls in list(zip(data["lines"], LINE_CLASSES))[1:]:
        t = v(line["duration"])
        plot.marker(math.log10(t), math.log10(v(line["thermal_impedance"])), cls.split()[0] + "f")
        plot.label(math.log10(t), math.log10(v(line["thermal_impedance"])), f"{v(line['thermal_impedance']):.3f} K/W", "start", dx=8, dy=10)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("thermal impedance, junction to case", "结到壳的热阻抗"))])
    return fig


def case_row(case: float) -> dict:
    return next(r for r in soa()["against_case"] if abs(v(r["case_temperature"]) - case) < 1e-9)


def fig_soa_derating(case: float = 25.0) -> Figure:
    data, row = soa(case), case_row(case)
    pulse = data["inputs"]
    ok = row["allowed"]
    s = size("small")
    fig = Figure(s * 3.4 + 176.0 + s * 3.6,
                 T("A hot case leaves less room for heating, so every power line moves inwards",
                   "壳温越高，留给温升的余量越小，所有功率界限都向内移"),
                 T(f"The area of the representative MOSFET with a single pulse of {v(pulse['pulse_voltage']):.0f} V and {v(pulse['pulse_current']):.0f} A for "
                   f"{1e3 * v(pulse['pulse_duration']):.0f} ms marked in it; model lines",
                   f"代表性 MOSFET 的安全工作区，其中标出了 {v(pulse['pulse_voltage']):.0f} V、{v(pulse['pulse_current']):.0f} A、持续 "
                   f"{1e3 * v(pulse['pulse_duration']):.0f} ms 的单个脉冲；模型曲线"),
                 T("The safe operating area on logarithmic axes with two of its power lines, the one for continuous operation and the one "
                   "for a pulse of one millisecond, and one marked point for the pulse. With a cool case the point lies inside the "
                   "one-millisecond line; as the case gets hotter, both lines move down and the point comes to lie outside.",
                   "双对数坐标上的安全工作区，画出其中两条功率界限：连续工作的一条和 1 毫秒脉冲的一条，另有一个代表该脉冲的标记点。"
                   "壳温低时，这个点位于 1 毫秒界限之内；壳温升高后，两条界限都向下移动，这个点落到界限之外。"), fixed=True)
    plot = soa_plot(fig, s * 3.4, 176.0)
    soa_lines(plot, data, only=("continuous", "1 ms"))
    plot.marker(math.log10(v(pulse["pulse_voltage"])), math.log10(v(pulse["pulse_current"])), "s2f")
    fig.text(6.0, s * 1.0, T(f"case {case:.0f} \u00b0C: {v(row['allowed_power_for_this_duration']):.0f} W for 1 ms, {v(row['allowed_power_continuous']):.0f} W continuous",
                             f"壳温 {case:.0f} \u00b0C：1 ms 内允许 {v(row['allowed_power_for_this_duration']):.0f} W，连续允许 {v(row['allowed_power_continuous']):.0f} W"), "s")
    fig.text(6.0, s * 2.4, T(f"the pulse of {v(row['power']):.0f} W ends at {v(row['junction_at_the_end']):.0f} \u00b0C: ", f"{v(row['power']):.0f} W 的脉冲结束时结温 {v(row['junction_at_the_end']):.0f} \u00b0C：")
             + (T("inside", "在安全工作区内") if ok else T("outside", "超出安全工作区")), "s secf")
    fig.cursor = s * 1.4
    fig.legend([("line", "s1", T("continuous", "连续")), ("line", "s3", T("pulse of 1 ms", "1 ms 脉冲")), ("dot", "s2f", T("the pulse", "该脉冲"))])
    return fig


def soa_derating_step(case: float) -> dict:
    row = case_row(case)
    allowed, continuous, end = v(row["allowed_power_for_this_duration"]), v(row["allowed_power_continuous"]), v(row["junction_at_the_end"])
    ok = row["allowed"]
    return {
        "number": case,
        "value": both(lambda: f"{case:.0f} \u00b0C"),
        "alt": both(lambda: T(f"Case at {case:.0f} degrees Celsius: {allowed:.0f} W are allowed for one millisecond and {continuous:.0f} W continuously. "
                              f"The pulse of {v(row['power']):.0f} W would end at a junction temperature of {end:.0f} degrees, "
                              + ("inside the area." if ok else "outside the area."),
                              f"壳温 {case:.0f} 摄氏度：1 毫秒内允许 {allowed:.0f} W，连续允许 {continuous:.0f} W。{v(row['power']):.0f} W 的脉冲结束时结温为 {end:.0f} \u00b0C，"
                              + ("在安全工作区内。" if ok else "超出安全工作区。"))),
        "readouts": [
            {"label": both(lambda: T("Allowed for 1 ms", "1 ms 内允许")), "value": both(lambda: f"{allowed:.0f} W")},
            {"label": both(lambda: T("Allowed continuously", "连续允许")), "value": both(lambda: f"{continuous:.0f} W")},
            {"label": both(lambda: T("Junction at the end of the pulse", "脉冲结束时的结温")), "value": both(lambda: f"{end:.0f} \u00b0C")},
        ],
    }


def fig_soa_edges() -> Figure:
    data = soa()
    on, off = data["edges"]["turn_on"], data["edges"]["turn_off"]
    fig = Figure(246, T("A hard-switched edge crosses far outside the continuous area, for some tens of nanoseconds",
                        "硬开关的一次换流会远远越出连续工作区，但只持续几十纳秒"),
                 T("Paths of voltage and current during turn-on and turn-off of the inverter leg, from the circuit model, over the area",
                   "逆变器桥臂开通和关断过程中电压与电流走过的路径（电路模型），叠画在安全工作区上"),
                 T(f"The safe operating area with two paths drawn over it. Both join the on-state at the left, a few volts and about 20 A, to the "
                   f"off-state at the right, 800 V and almost no current. The path of the turn-on bulges upwards and reaches "
                   f"{v(on['peak_current']):.1f} A at 800 V; the path of the turn-off stays lower. Both pass well outside the line of continuous "
                   "power and inside the rated voltage and the largest pulse current.",
                   f"安全工作区上叠画了两条路径。两条路径都连接左边的导通状态（几伏、约 20 A）和右边的关断状态（800 V、电流几乎为零）。"
                   f"开通路径向上鼓起，在 800 V 下达到 {v(on['peak_current']):.1f} A；关断路径位置较低。两者都远在连续功率界限之外，"
                   "但都在额定电压和最大脉冲电流之内。"))
    plot = soa_plot(fig, 10, 190)
    soa_lines(plot, data, only=("continuous",))
    lim = data["limits"]
    top_x = math.log10(v(lim["largest_pulse_current"]) * v(lim["on_resistance_at_the_limit"]))
    plot.curve([(top_x, math.log10(v(lim["largest_pulse_current"]))), (math.log10(v(lim["rated_voltage"])), math.log10(v(lim["largest_pulse_current"]))),
                (math.log10(v(lim["rated_voltage"])), SOA_Y[0])], "sec dash")
    for edge, cls in ((on, "s2 thick"), (off, "s3 thick")):
        plot.curve([(math.log10(max(v(p["voltage"]), 1.0)), math.log10(max(v(p["current"]), 0.1))) for p in edge["path"]], cls)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("limits, continuous", "界限（连续）")),
                ("dash", "sec", T("rated voltage and largest pulse current", "额定电压和最大脉冲电流")),
                ("line", "s2", T(f"turn-on: up to {v(on['peak_power']) / 1e3:.1f} kW, {1e9 * v(on['duration']):.0f} ns", f"开通：最高 {v(on['peak_power']) / 1e3:.1f} kW，{1e9 * v(on['duration']):.0f} ns")),
                ("line", "s3", T(f"turn-off: up to {v(off['peak_power']) / 1e3:.1f} kW", f"关断：最高 {v(off['peak_power']) / 1e3:.1f} kW"))])
    return fig


def fig_soa_heating() -> Figure:
    data = soa()
    pulse, limit = data["pulse"], v(data["limits"]["junction_limit"])
    length = 1e3 * v(data["inputs"]["pulse_duration"])
    fig = Figure(214, T("During the pulse the junction heats quickly at first; the limit is its temperature at the end",
                        "脉冲期间结温起初上升很快；要看的是脉冲结束时的结温"),
                 T(f"Junction temperature during and after a pulse of {v(pulse['power']):.0f} W for {length:.0f} ms, case at {v(data['inputs']['case_temperature']):.0f} \u00b0C",
                   f"{v(pulse['power']):.0f} W、{length:.0f} ms 的脉冲期间及之后的结温，壳温 {v(data['inputs']['case_temperature']):.0f} \u00b0C"),
                 T(f"The junction temperature against time. It starts at the case temperature, rises steeply and then more slowly during the "
                   f"pulse, and reaches {v(pulse['junction_at_the_end']):.1f} degrees Celsius when the pulse ends after {length:.0f} millisecond. Then it "
                   f"falls again. A dashed line at {limit:.0f} degrees marks the limit of the junction, just above the peak.",
                   f"结温随时间的变化。它从壳温开始，在脉冲期间先陡后缓地上升，{length:.0f} 毫秒后脉冲结束时达到 {v(pulse['junction_at_the_end']):.1f} 摄氏度，"
                   f"然后回落。{limit:.0f} 度处的虚线是结温上限，刚好在峰值之上。"))
    plot = Plot(fig, 40, 10, 380, 150, (0.0, 3.0 * length), (0.0, 195.0))
    plot.grid([50.0, 100.0, 150.0], ["50", "100", unit("150", "\u00b0C")])
    plot.xaxis()
    plot.band(0.0, length, "t2")
    plot.reference(limit)
    plot.label(2.95 * length, limit, T(f"limit {limit:.0f} \u00b0C", f"上限 {limit:.0f} \u00b0C"), "end", dy=-7, cls="s secf")
    plot.curve([(1e3 * v(r["time"]), v(r["junction"])) for r in data["heating"]], "s1 thick")
    plot.marker(length, v(pulse["junction_at_the_end"]), "s2f")
    plot.label(length, v(pulse["junction_at_the_end"]), f"{v(pulse['junction_at_the_end']):.1f} \u00b0C", "start", dx=12, dy=-2)
    plot.xticks([0, 1, 2, 3], ["0", "1", "2", "3 ms"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("junction temperature", "结温")), ("box", "t2", T("the pulse", "脉冲期间"))])
    return fig


FIGURES = {
    "a4-area": fig_soa_area,
    "a4-impedance": fig_soa_impedance,
    "a4-derating": fig_soa_derating,
    "a4-edges": fig_soa_edges,
    "a4-heating": fig_soa_heating,
}

INTERACTIVE = {
    "a4-derating": {
        "parameter": {"id": "case", "kind": "range", "label": lambda: T("Case temperature", "壳温")},
        "steps": soa_lab.CASES, "default": 25.0, "frame": fig_soa_derating, "describe": soa_derating_step,
    },
}
