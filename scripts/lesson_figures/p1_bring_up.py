"""Figures of the lesson "From schematic to prototype: a bring-up plan" (standard library only).

Every figure is a calculation of labs/power-electronics/practice_bring_up.py: the steps of the plan, the expected
supply current with its band, the stored energy, the overshoot and the temperatures. Nothing is measured, nothing
imitates an instrument and nothing is traced.
"""
from __future__ import annotations

import math
from functools import lru_cache

import practice_bring_up as bu
from figure_tools import DEGREE, Figure, Plot, T, both, narrow, size, unit, units, v

OUT = "assets/power-electronics/prototype-and-measurement"
PREFIX = "p1-"


@lru_cache(maxsize=None)
def lab() -> dict:
    return bu.analyse()


def rows() -> list[dict]:
    return lab()["voltage_stages"]["rows"]


def row_at(voltage: float) -> dict:
    return next(r for r in rows() if abs(v(r["dc_link_voltage"]) - voltage) < 1e-9)


def voltages() -> tuple[float, ...]:
    return tuple(v(r["dc_link_voltage"]) for r in rows())


def energy_text(value: float) -> str:
    """A stored energy as the lesson prints it: two decimals below 10 J, one above."""
    return f"{value:.2f} J" if value < 10.0 else f"{value:.1f} J"


def milliamps(value: float) -> str:
    return f"{1e3 * value:.0f} mA"


def test_current() -> float:
    return v(lab()["voltage_stages"]["test_current_peak"])


# ----------------------------------------------------------------------------- 1 the key picture

def fig_staircase() -> Figure:
    full = v(lab()["design"]["dc_link_voltage"])
    powers = [v(r["share_of_rated_power"]) for r in lab()["power_stages"]["rows"]]
    levels = [0.0] + [volt / full for volt in voltages()] + [1.0] * len(powers)
    power = [0.0] * (1 + len(voltages())) + powers
    columns = len(levels)
    fig = Figure(214.0, T("The plan raises the voltage first and the power last, one step at a time",
                          "计划先升电压、后升功率，一次只走一步"),
                 T("The plan of the lab: DC-link voltage and power as shares of 800 V and 10 kW over the steps of stages 1 to 4, with the stored energy of the DC link in J",
                   "实验程序给出的计划：阶段 1 至 4 各步的直流母线电压与功率（分别以 800 V 和 10 kW 为基准），以及直流母线的储能（J）"),
                 T("Two staircases over eleven steps. In stage 1 only the auxiliary supply is on and both lines are at zero. In stage 2 "
                   "the DC-link voltage is at 48 volts. In stage 3 it rises over five steps to 800 volts while the power stays at zero. "
                   "In stage 4 the voltage stays at 800 volts and the power rises over four steps to 10 kilowatts. The stored energy "
                   "written at the voltage steps grows from about half a joule to about 150 joules.",
                   "跨越十一步的两条阶梯线。阶段 1 只接通辅助电源，两条线都在零。阶段 2 直流母线电压为 48 伏。阶段 3 电压分五步升到 800 伏，"
                   "功率保持为零。阶段 4 电压保持 800 伏，功率分四步升到 10 千瓦。电压各步旁标出的储能从约半焦耳增加到约 150 焦耳。"))
    s = size("small")
    plot = Plot(fig, 44, s * 1.9, 380, 150, (0.0, float(columns)), (0.0, 1.0))
    plot.grid([0.0, 0.25, 0.5, 0.75, 1.0], ["0", "25", "50", "75", unit("100", "%")])
    bounds = (0, 1, 2, 1 + len(voltages()), columns)
    for x in bounds[1:-1]:
        fig.line(plot.px(x), plot.y + plot.h, plot.px(x), plot.y + plot.h + s * 1.7, "sec thin")
    plot.steps([(k, level) for k, level in enumerate(levels)] + [(columns, levels[-1])], "s1 thick")
    plot.steps([(k, share) for k, share in enumerate(power)] + [(columns, power[-1])], "s2 thick")
    names = [T(f"stage {k}", f"阶段 {k}") for k in (1, 2, 3, 4)]
    if narrow():
        names = ["1", "2", T("stage 3", "阶段 3"), T("stage 4", "阶段 4")]
    plot.xticks([(a + b) / 2.0 for a, b in zip(bounds, bounds[1:])], names)
    # The stored energy, written above each voltage step and ending where the step begins.
    for k, row in enumerate(rows()):
        if narrow() and k == 1:
            continue        # the second label would run into the first at the size of the narrow edition
        fig.text(plot.px(k + 2) - units(3), plot.py(levels[k + 1]) - s * 0.45, energy_text(v(row["stored_energy"])), "s num", "end")
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T("DC-link voltage", "直流母线电压")), ("line", "s2", T("power delivered", "输出功率"))])
    fig.note(T(f"Stage 1: auxiliary supply only. Stage 2: {voltages()[0]:.0f} V, current-limited. Stage 3: voltage steps at a quarter of the rated current. "
               "Stage 4: power steps. Assumed steps and capacitance; a plan from a model, not a record of a test.",
               f"阶段 1：只接辅助电源。阶段 2：{voltages()[0]:.0f} V，限流供电。阶段 3：在四分之一额定电流下分步升压。"
               "阶段 4：分步升功率。各步和电容均为假设值；这是由模型得出的计划，不是试验记录。"))
    return fig


# ----------------------------------------------------------------------------- 2 the expectation before the power

def fig_expectation() -> Figure:
    start = rows()[0]
    fig = Figure(206.0, T("Before each step: the expected value, its band, and the limit that stops the test",
                          "每一步之前：期望值、容差带，以及使试验停止的限值"),
                 T(f"Model result: DC supply current in mA against DC-link voltage in V, with {test_current():.2f} A peak circulating in the phase inductors",
                   f"模型结果：直流电源电流（mA）与直流母线电压（V）的关系，相电感中环流峰值 {test_current():.2f} A"),
                 T("The expected supply current at the six voltage steps, joined by a line, inside a shaded tolerance band, and above "
                   "the band a dashed line of the current limit to set at each step. The current is largest at 48 volts, falls to a "
                   "minimum near 400 volts and rises slightly towards 800 volts.",
                   "六个电压台阶上的期望电源电流用折线相连，位于涂色的容差带之内；带的上方是每一步应设定的限流值虚线。"
                   "电流在 48 伏时最大，在 400 伏附近降到最小，到 800 伏时略有回升。"))
    s = size("small")
    plot = Plot(fig, 44, s * 1.0, 380, 160, (0.0, 840.0), (0.0, 110.0))
    plot.grid([0.0, 25.0, 50.0, 75.0, 100.0], ["0", "25", "50", "75", unit("100", "mA")])
    plot.xaxis()
    ticks = [0.0, 200.0, 400.0, 600.0, 800.0]
    plot.xticks(ticks, [f"{t:.0f}" for t in ticks[:-1]] + [unit("800", "V")])
    current = lambda row, key: 1e3 * v(row["supply_current"][key])
    low = [(v(r["dc_link_voltage"]), current(r, "low")) for r in rows()]
    high = [(v(r["dc_link_voltage"]), current(r, "high")) for r in rows()]
    fig.polygon([(plot.px(x), plot.py(y)) for x, y in high + low[::-1]], "accent f")
    plot.curve([(v(r["dc_link_voltage"]), current(r, "limit")) for r in rows()], "sec dash")
    plot.curve([(v(r["dc_link_voltage"]), current(r, "expected")) for r in rows()], "s1 thick")
    for row in rows():
        plot.marker(v(row["dc_link_voltage"]), current(row, "expected"), "s1f")
    x0 = v(start["dc_link_voltage"])
    plot.label(180.0, 94.0, T(f"at {x0:.0f} V: expected {milliamps(v(start['supply_current']['expected']))}", f"{x0:.0f} V 时：期望 {milliamps(v(start['supply_current']['expected']))}"))
    plot.label(180.0, 94.0, T(f"current limit {milliamps(v(start['supply_current']['limit']))}", f"限流 {milliamps(v(start['supply_current']['limit']))}"), dy=s * 1.4, cls="s secf")
    last = rows()[-1]
    plot.label(v(last["dc_link_voltage"]), current(last, "low"), milliamps(v(last["supply_current"]["expected"])), "end", dx=units(4), dy=s * 1.2, cls="s num")
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T("expected supply current", "期望电源电流")),
                ("box", "accent", T(f"tolerance band, {100 * v(lab()['inputs']['tolerance']):.0f} % either side", f"容差带，上下各 {100 * v(lab()['inputs']['tolerance']):.0f} %")),
                ("dash", "sec", T("current limit of the supply", "电源限流值"))])
    fig.note(T(f"At {x0:.0f} V the band runs from {milliamps(v(start['supply_current']['low']))} to {milliamps(v(start['supply_current']['high']))}. "
               "The supply delivers only the loss; band and limit are assumed. A calculation, not a measurement.",
               f"{x0:.0f} V 时容差带为 {milliamps(v(start['supply_current']['low']))} 至 {milliamps(v(start['supply_current']['high']))}。"
               "电源只提供损耗；容差带和限流值为假设。计算结果，不是测量值。"))
    return fig


# ----------------------------------------------------------------------------- 3 the stored energy (interactive)

ENERGY_X = (math.log10(30.0), math.log10(1000.0))
ENERGY_Y = (math.log10(0.1), math.log10(400.0))


def energy_texts(voltage: float) -> tuple[str, str, str]:
    row = row_at(voltage)
    return (energy_text(v(row["stored_energy"])), f"{v(row['device_peak_voltage']):.1f} V", milliamps(v(row["supply_current"]["expected"])))


def fig_energy(voltage: float = bu.V_START) -> Figure:
    energy, peak, current = energy_texts(voltage)
    withstand = v(lab()["energy"]["short_circuit_energy_a_device_withstands"])
    capacitance = v(lab()["inputs"]["dc_link_capacitance"])
    s = size("small")
    fig = Figure(s * 3.4 + 150.0 + s * 2.0, T("Twice the voltage, four times the energy that a fault can release",
                                              "电压加倍，故障时能释放的能量变为四倍"),
                 T(f"Model result: energy stored in the {1e6 * capacitance:.0f} μF DC link in J against its voltage in V, both axes logarithmic",
                   f"模型结果：{1e6 * capacitance:.0f} μF 直流母线的储能（J）与其电压（V）的关系，两轴均为对数坐标"),
                 T("A straight rising line of the stored energy against the DC-link voltage on logarithmic axes, with the six voltage "
                   "steps of the plan marked on it. A dashed horizontal line shows the short-circuit energy that one device is assumed "
                   "to withstand; the step at 48 volts lies just above it and the step at 800 volts about three hundred times higher.",
                   "对数坐标上储能随直流母线电压上升的一条直线，线上标出计划中的六个电压台阶。一条水平虚线表示假设的单个器件短路耐受能量；"
                   "48 伏的台阶略高于它，800 伏的台阶约为它的三百倍。"), fixed=True)
    plot = Plot(fig, 44, s * 3.4, 380, 150, ENERGY_X, ENERGY_Y)
    values = (0.1, 1.0, 10.0, 100.0)
    plot.grid([math.log10(e) for e in values], ["0.1", "1", "10", unit("100", "J")], zero=False)
    ticks = (50.0, 100.0, 200.0, 400.0, 800.0)
    for tick in ticks:
        fig.line(plot.px(math.log10(tick)), plot.y, plot.px(math.log10(tick)), plot.y + plot.h, "grid thin")
    plot.xticks([math.log10(t) for t in ticks], [f"{t:.0f}" for t in ticks[:-1]] + [unit("800", "V")])
    plot.xaxis()
    plot.reference(math.log10(withstand))
    fig.text(plot.x + plot.w - units(4), plot.py(math.log10(withstand)) + s * 1.1,
             T(f"one device withstands {withstand:.2f} J" + ("" if narrow() else " in a short circuit"), f"单个器件短路耐受 {withstand:.2f} J"), "s secf", "end")
    plot.curve([(x, math.log10(0.5 * capacitance * (10.0 ** x) ** 2)) for x in ENERGY_X], "s1 thick")
    for row in rows():
        fig.node(plot.px(math.log10(v(row["dc_link_voltage"]))), plot.py(math.log10(v(row["stored_energy"]))), "s1f", units(3.2))
    chosen = row_at(voltage)
    plot.marker(math.log10(voltage), math.log10(v(chosen["stored_energy"])), "s2f")
    fig.text(6.0, s * 1.0, T(f"DC link at {voltage:.0f} V: stored energy {energy}", f"直流母线 {voltage:.0f} V：储能 {energy}"), "s")
    fig.text(6.0, s * 2.35, T(f"device peak {peak}, supply current {current}", f"器件峰值电压 {peak}，电源电流 {current}"), "s secf")
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T("stored energy", "储能")), ("dot", "s2f", T("the step shown", "当前台阶"))])
    return fig


def describe_energy(voltage: float) -> dict:
    energy, peak, current = energy_texts(voltage)
    return {
        "number": voltage,
        "value": both(lambda: f"{voltage:.0f} V"),
        "alt": both(lambda: T(f"DC link at {voltage:.0f} volts: stored energy {energy}; expected peak voltage across a device {peak} "
                              f"and expected supply current {current} at the test current.",
                              f"直流母线 {voltage:.0f} 伏：储能 {energy}；在试验电流下，器件两端期望峰值电压 {peak}，期望电源电流 {current}。")),
        "readouts": [
            {"label": both(lambda: T("Stored energy", "储能")), "value": both(lambda: energy)},
            {"label": both(lambda: T("Device peak voltage", "器件峰值电压")), "value": both(lambda: peak)},
            {"label": both(lambda: T("Supply current", "电源电流")), "value": both(lambda: current)},
        ],
    }


# ----------------------------------------------------------------------------- 4 the overshoot follows the current

def fig_overshoot() -> Figure:
    stages = lab()["power_stages"]["rows"]
    shares = {v(r["share_of_rated_power"]) for r in stages}
    low = [r for r in lab()["overshoot"]["rows"] if v(r["dc_link_voltage"]) == voltages()[0] and v(r["share_of_rated_current"]) in shares]
    full = [(v(r["phase_current_peak"]), v(r["turn_off_overshoot"])) for r in stages]
    fig = Figure(200.0, T("The overshoot follows the switched current: the rated current shows it at 48 V already",
                          "过冲随被关断的电流而变：在 48 V 下通以额定电流就能看到它"),
                 T("Model result: turn-off overshoot above the DC-link voltage in V against the switched current in A, at two DC-link voltages",
                   "模型结果：两种直流母线电压下，关断过冲（高出母线电压的部分，V）与被关断电流（A）的关系"),
                 T("Two rising lines of the turn-off overshoot against the switched current. At 800 volts the overshoot grows from about "
                   "6 volts at a quarter of the rated current to about 42 volts at the rated current. At 48 volts it is about 12 volts "
                   "at a quarter and about 37 volts at the rated current, close to the value at 800 volts.",
                   "关断过冲随被关断电流上升的两条线。800 伏时，过冲从四分之一额定电流下的约 6 伏增加到额定电流下的约 42 伏。"
                   "48 伏时，四分之一电流下约 12 伏，额定电流下约 37 伏，接近 800 伏时的数值。"))
    s = size("small")
    plot = Plot(fig, 44, s * 1.0, 380, 156, (0.0, 30.0), (0.0, 50.0))
    plot.grid([0.0, 10.0, 20.0, 30.0, 40.0, 50.0], ["0", "10", "20", "30", "40", unit("50", "V")])
    plot.xaxis()
    ticks = [0.0, 5.0, 10.0, 15.0, 20.0, 25.0]
    plot.xticks(ticks, [f"{t:.0f}" for t in ticks[:-1]] + [unit("25", "A")])
    plot.curve(full, "s1 thick")
    plot.curve([(v(r["switched_current"]), v(r["overshoot"])) for r in low], "s2 thick")
    for x, y in full:
        plot.marker(x, y, "s1f")
    for r in low:
        plot.marker(v(r["switched_current"]), v(r["overshoot"]), "s2f")
    plot.label(full[0][0], full[0][1], f"{full[0][1]:.1f} V", "end", dx=units(-8), dy=s * 0.5, cls="s num")
    plot.label(full[-1][0], full[-1][1], f"{full[-1][1]:.1f} V", dx=units(8), dy=-s * 0.2, cls="s num")
    plot.label(v(low[0]["switched_current"]), v(low[0]["overshoot"]), f"{v(low[0]['overshoot']):.1f} V", "end", dx=units(-8), dy=-s * 0.2, cls="s num")
    plot.label(v(low[-1]["switched_current"]), v(low[-1]["overshoot"]), f"{v(low[-1]['overshoot']):.1f} V", dx=units(8), dy=s * 0.95, cls="s num")
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T(f"DC link at {v(lab()['design']['dc_link_voltage']):.0f} V", f"直流母线 {v(lab()['design']['dc_link_voltage']):.0f} V")),
                ("line", "s2", T(f"DC link at {voltages()[0]:.0f} V", f"直流母线 {voltages()[0]:.0f} V"))])
    fig.note(T(f"From the circuit model of the device lessons with an assumed loop inductance of {1e9 * v(lab()['overshoot']['loop_inductance']):.0f} nH. "
               "At small currents the model's overshoot is lower at 800 V. The overshoot of a real layout is found by measurement.",
               f"由器件课程的电路模型算出，假设回路电感为 {1e9 * v(lab()['overshoot']['loop_inductance']):.0f} nH。小电流时，模型在 800 V 下给出的过冲较低。实际布局的过冲要靠测量得到。"))
    return fig


# ----------------------------------------------------------------------------- 5 how long to wait

def fig_wait() -> Figure:
    stages, wait = lab()["power_stages"]["rows"], lab()["power_stages"]["wait"]
    hold, limit = v(wait["wait_time"]), v(lab()["design"]["junction_design_limit"])
    trace = bu.thermal_trace(lab())
    fig = Figure(214.0, T("A temperature is read only after the heat sink has settled, several minutes after each step",
                          "每升一步都要等几分钟，待散热器稳定后才读温度"),
                 T(f"Model result: heat-sink and junction temperature in {DEGREE}C against time in minutes over the four power steps of stage 4",
                   f"模型结果：阶段 4 四个功率台阶上，散热器温度与结温（{DEGREE}C）随时间（分钟）的变化"),
                 T("Two curves over thirty minutes that climb in four steps: the heat-sink temperature and, slightly above it, the junction "
                   "temperature. After each power step both rise along an exponential and flatten; a dot marks the reading at the end of "
                   "each step. One more dot on the last step, a minute after the step, lies far below the settled value. A dashed "
                   "line at 150 degrees Celsius marks the design limit of the junction, well above both curves.",
                   "三十分钟内分四级上升的两条曲线：散热器温度，以及略高于它的结温。每升一级功率后，两者都按指数上升并趋于平缓；"
                   "每级末尾用圆点标出读数。最后一级上另有一个圆点，位于升功率后一分钟处，远低于稳定值。"
                   "150 摄氏度处的虚线是结温的设计上限，远在两条曲线之上。"))
    s = size("small")
    total = hold * len(stages)
    plot = Plot(fig, 44, s * 1.0, 380, 164, (0.0, total * 1.02), (0.0, 165.0))
    plot.grid([0.0, 50.0, 100.0, 150.0], ["0", "50", "100", unit("150", DEGREE + "C")], zero=False)
    plot.xaxis()
    marks = [hold * k for k in range(len(stages) + 1)]
    plot.xticks(marks, [f"{t / 60.0:.1f}" for t in marks[:-1]] + [unit(f"{marks[-1] / 60.0:.1f}", "min")])
    plot.reference(limit, T(f"design limit of the junction {limit:.0f} {DEGREE}C", f"结温设计上限 {limit:.0f} {DEGREE}C"))
    plot.curve([(t, junction) for t, _, junction in trace], "s2 thick")
    plot.curve([(t, sink) for t, sink, _ in trace], "s1 thick")
    for k, reading in enumerate(wait["readings"]):
        t, value = hold * (k + 1), v(reading["reading"])
        plot.marker(t, value, "s1f")
        plot.label(t, value, f"{value:.1f}", "end", dx=units(-7), dy=s * 1.25, cls="s num")
    last = wait["readings"][-1]
    early_t = hold * (len(stages) - 1) + v(wait["early_reading_time"])
    plot.marker(early_t, v(last["reading_after_one_minute"]), "inkf")
    plot.label(early_t, v(last["reading_after_one_minute"]), T(f"after 1 min: {v(last['reading_after_one_minute']):.1f}", f"1 分钟后：{v(last['reading_after_one_minute']):.1f}"),
               "end", dx=units(-12), dy=-s * 1.1, cls="s")
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T("heat sink", "散热器")), ("line", "s2", T("junction (estimate)", "结温（估算）")),
                ("dot", "s1f", T(f"reading of the sink, {DEGREE}C", f"散热器读数（{DEGREE}C）")),
                ("dot", "inkf", T("a reading taken too early", "读得过早的读数"))])
    fig.note(T(f"Power steps of 25, 50, 75 and 100 %, each held for {hold:.0f} s, in a laboratory at {v(lab()['inputs']['laboratory_temperature']):.0f} {DEGREE}C. "
               "Assumed thermal values; a calculation, not a measurement.",
               f"功率台阶为 25、50、75 和 100 %，每级保持 {hold:.0f} s，实验室温度 {v(lab()['inputs']['laboratory_temperature']):.0f} {DEGREE}C。"
               "热参数为假设值；计算结果，不是测量值。"))
    return fig


FIGURES = {
    "p1-staircase": fig_staircase,
    "p1-expectation": fig_expectation,
    "p1-energy": fig_energy,
    "p1-overshoot": fig_overshoot,
    "p1-wait": fig_wait,
}

INTERACTIVE = {
    "p1-energy": {
        "parameter": {"id": "dc-link-voltage", "kind": "range", "label": lambda: T("DC-link voltage of the step", "该步的直流母线电压")},
        "steps": (bu.V_START, *bu.VOLTAGE_STEPS),
        "default": bu.V_START,
        "frame": fig_energy,
        "describe": describe_energy,
    },
}
