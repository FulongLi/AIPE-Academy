"""Figures of the lesson "From specification to design review" (lesson A1), drawn from labs/power-electronics/
design_review.py. Every bar and every curve is a value that lab returns, which it takes from the labs of the running
inverter design: calculations and simulations of assumed circuits, none a measurement. The module only draws."""
from __future__ import annotations

import functools

import design_review as lab
import figure_style as lib
from figure_tools import DEGREE, MINUS, MU, Figure, Plot, T, both, size, units, v

OUT = "assets/power-electronics/design-review"
PREFIX = "a1-"
LEFT, RIGHT = 6.0, 434.0
NOMINAL = lab.lc.T_AMBIENT

# id of a row -> its name in both languages, and how its value is printed: factor, decimals, unit
NAMES = {
    "modulation_index": ("Modulation index", "调制比"),
    "voltage_peak": ("Turn-off voltage peak", "关断电压峰值"),
    "device_current": ("Device RMS current", "器件电流有效值"),
    "induced_gate": ("Induced gate voltage", "感应栅极电压"),
    "dead_time": ("Dead time needed", "所需死区时间"),
    "short_circuit": ("Short-circuit time", "短路关断时间"),
    "loss": ("Loss at rated power", "额定功率损耗"),
    "junction_steady": ("Junction, steady", "稳态结温"),
    "junction_overload": ("Junction, overload", "过载结温"),
    "capacitor_current": ("Capacitor RMS current", "电容电流有效值"),
}
PRINT = {
    "modulation_index": (1.0, 3, ""), "voltage_peak": (1.0, 0, "V"), "device_current": (1.0, 2, "A"), "induced_gate": (1.0, 2, "V"),
    "dead_time": (1e9, 1, "ns"), "short_circuit": (1e6, 2, MU + "s"), "loss": (1.0, 1, "W"), "junction_steady": (1.0, 1, DEGREE + "C"),
    "junction_overload": (1.0, 1, DEGREE + "C"), "capacitor_current": (1.0, 2, "A"),
}
INPUTS = {
    "dc_link_voltage": ("DC-link voltage", "直流母线电压"), "loop_inductance": ("Loop inductance", "回路电感"),
    "load_current": ("Load current", "负载电流"), "gate_resistance": ("Turn-off gate resistance", "关断栅极电阻"),
}


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


def num(value: float, digits: int, unit: str = "") -> str:
    return f"{value:.{digits}f}".replace("-", MINUS) + (f" {unit}" if unit else "")


def percent(share: float, digits: int = 1) -> str:
    return num(100.0 * share, digits, "%")


def name(key: str) -> str:
    return T(*NAMES[key])


def pair(key: str, value: float, limit: float) -> str:
    """Value and limit of a row as one text: '842 / 960 V'."""
    factor, digits, unit = PRINT[key]
    return f"{num(factor * value, digits)} / {num(factor * limit, digits, unit)}"


def one(key: str, value: float) -> str:
    factor, digits, unit = PRINT[key]
    return num(factor * value, digits, unit)


def wrapped(fig: Figure, y: float, content: str, cls: str = "") -> float:
    """Text from the left edge, wrapped to the canvas; returns the baseline of the next line."""
    kind = "small" if "s" in cls.split() else "text"
    for line in lib.wrap(content, kind, RIGHT - LEFT):
        fig.text(LEFT, y, line, cls)
        y += size(kind) * 1.4
    return y


def scale(share: float, full: float) -> float:
    """Horizontal place of a share of the limit; the canvas ends at the share 'full'."""
    return LEFT + (RIGHT - LEFT) * min(max(share, 0.0), full) / full


# ----------------------------------------------------------------------------- key picture: the review at a glance

FULL = 1.25          # the bars end at 125 % of the limit


def order() -> list[str]:
    return [row["id"] for row in result()["review"]["rows"]]


def step_rows(t_ambient: float) -> dict:
    return lab.by_id(lab.rows(t_ambient))


def step_summary(t_ambient: float) -> dict:
    return next(s for s in result()["ambient"] if v(s["ambient"]) == t_ambient)


def tightest_text(t_ambient: float) -> str:
    s = step_summary(t_ambient)
    return f"{name(s['tightest'])}{T(', ', '，')}{percent(v(s['tightest_margin_share']))}"


def fig_review(t_ambient: float = NOMINAL) -> Figure:
    rows, s = step_rows(t_ambient), step_summary(t_ambient)
    st, bar = size("text"), units(8.0)
    pitch = st * 1.25 + bar + units(9.0)
    top = units(4.0)
    height = top + len(rows) * pitch + st * 1.5 + st * 3.3
    fig = Figure(height,
                 T("The margins rank the rows: the smallest decides where the review looks first", "裕量给各行排序：裕量最小的一行决定评审先看哪里"),
                 T(f"Calculated and simulated values of the 10 kW inverter at an ambient of {t_ambient:.0f} {DEGREE}C, each over its limit, with the "
                   "margin in per cent of the limit; temperatures counted from the ambient; nothing is measured",
                   f"10 kW 逆变器在环境温度 {t_ambient:.0f} {DEGREE}C 下的计算值和仿真值，各与其限值相比，并给出占限值百分比的裕量；"
                   "温度从环境温度算起；没有任何测量值"),
                 T("Ten horizontal bars, one for each row of the design review, each showing the design value as a share of its limit. "
                   "The row with the smallest margin is marked.",
                   "十条水平条，对应设计评审的十行，每条表示设计值占其限值的份额；裕量最小的一行被标出。"),
                 fixed=True)
    limit_x = scale(1.0, FULL)
    y = top
    for key in order():
        row = rows[key]
        share, meets = v(row["share_of_limit"]), row["verdict"] == "meets"
        if key == s["tightest"]:
            fig.rect(LEFT - 4.0, y - units(2.0), RIGHT - LEFT + 8.0, pitch - units(3.0), "accent f", units(4.0))
        base = y + st * 1.0
        fig.text(LEFT, base, name(key))
        fig.text(RIGHT, base, f"{pair(key, v(row['value']), v(row['limit']))} \u00b7 {percent(v(row['margin_share']))}", "num", "end")
        fig.fill_rect(LEFT, base + units(5.0), limit_x - LEFT, bar, "neutral")
        fig.fill_rect(LEFT, base + units(5.0), scale(share, FULL) - LEFT, bar, "s1f" if meets else "s2f")
        fig.line(limit_x, base + units(3.0), limit_x, base + units(7.0) + bar, "sec thin")
        y += pitch
    ticks = y + st * 0.9
    fig.text(LEFT, ticks, "0", "s secf num")
    fig.text(scale(0.5, FULL), ticks, "50 %", "s secf num", "middle")
    fig.text(limit_x, ticks, T("100 %: the limit", "100 %：限值"), "s secf num", "middle")
    steady = rows["junction_steady"]
    line = ticks + st * 1.6
    fig.text(LEFT, line, T(f"Steady junction {one('junction_steady', v(steady['value']))}, margin {num(v(steady['margin']), 1, 'K')}",
                           f"稳态结温 {one('junction_steady', v(steady['value']))}，裕量 {num(v(steady['margin']), 1, 'K')}"))
    fig.text(LEFT, line + st * 1.45, T("Tightest row: ", "最紧的一行：") + tightest_text(t_ambient))
    fig.legend([("box", "s1f", T("limit met", "满足限值")), ("box", "s2f", T("limit not met", "不满足限值"))])
    return fig


def review_step(t_ambient: float) -> dict:
    rows, s = step_rows(t_ambient), step_summary(t_ambient)
    steady = rows["junction_steady"]
    junction, margin = one("junction_steady", v(steady["value"])), num(v(steady["margin"]), 1, "K")
    failing = s["rows_that_do_not_meet"]
    values = [(("Steady junction temperature", "稳态结温"), junction), (("Its margin to the limit", "它距限值的裕量"), margin)]
    step = {
        "number": t_ambient,
        "value": both(lambda: f"{t_ambient:.0f} {DEGREE}C"),
        "alt": both(lambda: T(
            f"The review at an ambient of {t_ambient:.0f} {DEGREE}C: the steady junction is at {junction}, {margin} from its limit. "
            f"The tightest row is {tightest_text(t_ambient)}. " + ("Every row meets its limit." if not failing else
                                                                 f"{len(failing)} rows do not meet their limit: " + ", ".join(name(k) for k in failing) + "."),
            f"环境温度 {t_ambient:.0f} {DEGREE}C 下的评审：稳态结温 {junction}，距限值 {margin}。最紧的一行是{tightest_text(t_ambient)}。"
            + ("每一行都满足限值。" if not failing else f"有 {len(failing)} 行不满足限值：" + "、".join(name(k) for k in failing) + "。"))),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: value)} for label, value in values],
    }
    step["readouts"].append({"label": both(lambda: T("Tightest row", "最紧的一行")), "value": both(lambda: name(s["tightest"]))})
    return step


# ----------------------------------------------------------------------------- a requirement needs its condition

def fig_condition() -> Figure:
    e = result()["efficiency_condition"]
    required, crossing = 100.0 * v(e["required_efficiency"]), e["holds_from_load_share"]
    points = [(v(p["load_share"]), 100.0 * v(p["efficiency"])) for p in e["curve_fine"]]
    fig = Figure(190.0,
                 T("The same efficiency requirement holds at rated power and fails at light load",
                   "同一条效率要求，在额定功率下成立，在轻载下不成立"),
                 T(f"Efficiency in per cent against the load as a share of 10 kW, up to 120 %, calculated by the loss-budget lab; dashed: {num(required, 1, '%')} "
                   "required, an assumed requirement",
                   f"效率（百分数）随负载的变化，负载按占 10 kW 的份额计、最高到 120 %，由损耗预算实验脚本计算；虚线：要求的 {num(required, 1, '%')}，为假设的要求"),
                 T("A curve of efficiency against load that rises steeply at light load, peaks near sixty per cent load and falls slightly "
                   "towards rated power, with a horizontal line for the required efficiency that the curve crosses at light load.",
                   "效率随负载变化的曲线：轻载时陡升，在约六成负载处最高，到额定功率略有下降；一条水平线表示要求的效率，曲线在轻载处与它相交。"))
    plot = Plot(fig, 44.0, 8.0, 380.0, 150.0, (0.0, 1.25), (95.0, 100.0))
    if crossing is not None:
        plot.band(points[0][0], v(crossing))
    plot.grid([95.0, 96.0, 97.0, 98.0, 99.0, 100.0], ["95", "96", "97", "98", "99", "100"], zero=False)
    plot.xaxis()
    plot.xticks([0.0, 0.25, 0.5, 0.75, 1.0], ["0", "25 %", "50 %", "75 %", "100 %"])
    plot.reference(required)
    plot.curve(points, "s1 thick")
    low, rated = points[0], (1.0, 100.0 * v(e["at_rated_power"]))
    plot.marker(*low, "s1f")
    plot.marker(*rated, "s1f")
    plot.label(low[0], low[1], num(low[1], 2, "%"), dx=units(8.0), dy=size("small") * 0.35)
    plot.label(rated[0], rated[1], num(rated[1], 2, "%"), "middle", dy=-size("small") * 0.8)
    if crossing is not None:
        plot.marker(v(crossing), required, "inkf")
        fig.note(T(f"Shaded: the loads at which the requirement is not met. It holds from {percent(v(crossing), 0)} of rated power upwards.",
                   f"阴影：不满足要求的负载范围。从额定功率的 {percent(v(crossing), 0)} 起，要求成立。"))
    return fig


# ----------------------------------------------------------------------------- evidence classes

def fig_evidence() -> Figure:
    review = result()["review"]
    counts, total = review["evidence"], len(review["rows"])
    st, bar = size("text"), units(12.0)
    classes = (("analytical", ("Analysis", "分析计算")), ("simulated", ("Simulation", "仿真")), ("measured", ("Measurement", "测量")))
    fig = Figure(400.0,
                 T("Every row rests on a model, and none on a measurement", "每一行都以模型为依据，没有一行以测量为依据"),
                 T("Number of rows of the review by the class of their evidence", "评审各行按证据类别的行数"),
                 T("Three horizontal bars that count the rows of the review by evidence class: analysis and simulation share the rows, "
                   "and the bar for measurement is empty.",
                   "三条水平条，按证据类别统计评审的行数：分析计算和仿真分占全部各行，测量一条是空的。"))
    y = units(4.0)
    for key, label in classes:
        count = counts[key]
        rows = [row["id"] for row in review["rows"] if row["evidence"] == key]
        y += st
        fig.text(LEFT, y, T(*label))
        fig.text(RIGHT, y, T(f"{count} of {total} rows", f"{total} 行中的 {count} 行"), "num", "end")
        top = y + units(5.0)
        fig.fill_rect(LEFT, top, RIGHT - LEFT, bar, "neutral")
        if count:
            fig.fill_rect(LEFT, top, (RIGHT - LEFT) * count / total, bar, "s1f")
        else:
            fig.rect(LEFT, top, RIGHT - LEFT, bar, "accent f")
        y = top + bar + size("small") * 1.2
        listed = T("; ", "、").join(name(k) for k in rows) if rows else T("none: this course measures nothing", "无：本课程没有任何测量")
        y = wrapped(fig, y, listed, "s secf") + units(4.0)
    return fig


# ----------------------------------------------------------------------------- nominal against the corner

def fig_corner() -> Figure:
    c = result()["corner"]
    st, bar = size("text"), units(7.0)
    conditions = {
        "voltage_peak": T(f"DC link at {v(c['dc_link_high']):.0f} V", f"直流母线 {v(c['dc_link_high']):.0f} V"),
        "modulation_index": T(f"DC link at {v(c['dc_link_low']):.0f} V", f"直流母线 {v(c['dc_link_low']):.0f} V"),
        "junction_steady": T(f"ambient {v(c['ambient']):.0f} {DEGREE}C, on-resistance \u00d7 {v(c['on_resistance_over_typical']):.1f}",
                             f"环境 {v(c['ambient']):.0f} {DEGREE}C，导通电阻 \u00d7 {v(c['on_resistance_over_typical']):.1f}"),
    }
    fig = Figure(400.0,
                 T("At the worst case the margins shrink, and the widest of the three is gone", "到了最坏情况，裕量缩小，三者中最宽的一个消失了"),
                 T("Three rows at their nominal condition (grey) and at the stated worst case (colour), as a share of the limit; "
                   "calculated, not measured",
                   "三行在标称条件（灰色）和所述最坏情况（彩色）下占限值的份额；计算值，不是测量值"),
                 T("Three pairs of horizontal bars. For the turn-off voltage peak and the modulation index the bar of the worst case is a "
                   "little longer than the nominal one; for the junction temperature it passes the limit.",
                   "三组成对的水平条。关断电压峰值和调制比在最坏情况下的条比标称略长；结温的条越过了限值。"))
    limit_x = scale(1.0, FULL)
    y = units(4.0)
    for row in c["rows"]:
        key, nominal, corner = row["id"], row["nominal"], row["corner"]
        y += st
        y = wrapped(fig, y, f"{name(key)}{T(': ', '：')}{conditions[key]}")
        factor, digits, unit = PRINT[key]
        values = f"{num(factor * v(nominal['value']), digits)} \u2192 {num(factor * v(corner['value']), digits, unit)}"
        margins = f"{percent(v(nominal['margin_share']))} \u2192 {percent(v(corner['margin_share']))}"
        fig.text(LEFT, y, values + T(", margin ", "，裕量 ") + margins, "s secf num")
        top = y + units(5.0)
        fig.fill_rect(LEFT, top, limit_x - LEFT, 2 * bar + units(2.0), "neutral")
        fig.fill_rect(LEFT, top, scale(v(nominal["share_of_limit"]), FULL) - LEFT, bar, "secf")
        fig.fill_rect(LEFT, top + bar + units(2.0), scale(v(corner["share_of_limit"]), FULL) - LEFT, bar,
                      "s1f" if corner["verdict"] == "meets" else "s2f")
        fig.line(limit_x, top - units(2.0), limit_x, top + 2 * bar + units(4.0), "sec thin")
        y = top + 2 * bar + units(2.0) + units(8.0)
    fig.text(limit_x, y + size("small") * 0.6, T("100 %: the limit", "100 %：限值"), "s secf num", "middle")
    fig.legend([("box", "secf", T("nominal", "标称")), ("box", "s1f", T("worst case, limit met", "最坏情况，满足限值")),
                ("box", "s2f", T("worst case, limit not met", "最坏情况，不满足限值"))])
    return fig


# ----------------------------------------------------------------------------- sensitivity of the tightest margin

def fig_sensitivity() -> Figure:
    s = result()["sensitivity"]
    nominal, step = v(s["nominal_margin"]), v(s["step"])
    st, bar = size("text"), units(9.0)
    full = 220.0
    x = lambda volts: LEFT + (RIGHT - LEFT) * volts / full
    fig = Figure(400.0,
                 T("The DC-link voltage moves the tightest margin far more than any other input", "直流母线电压对最紧裕量的影响远大于其他输入量"),
                 T(f"Margin of the turn-off voltage peak to its limit, in volts, with one input of the circuit model changed by {percent(step, 0)} "
                   "either way; simulated, not measured",
                   f"电路模型的一个输入量向两侧各改变 {percent(step, 0)} 时，关断电压峰值距其限值的裕量（伏）；仿真值，不是测量值"),
                 T("Four horizontal bars, one for each input, spanning the margins at the lower and the upper value of that input. The bar "
                   "of the DC-link voltage is many times longer than the other three, which are short and lie around the nominal margin.",
                   "四条水平条，每个输入量一条，跨越该输入量取下限和上限时的裕量。直流母线电压的条比另外三条长许多倍，另外三条很短，都在标称裕量附近。"))
    y = units(4.0)
    for index, item in enumerate(s["inputs"]):
        low, high = sorted((v(item["margin_at_minus"]), v(item["margin_at_plus"])))
        y += st
        y = wrapped(fig, y, f"{T(*INPUTS[item['id']])}{T(': ', '：')}{num(low, 1)} {T('to', '至')} {num(high, 1, 'V')}")
        top = y - st * 0.55
        fig.fill_rect(LEFT, top, RIGHT - LEFT, bar, "neutral")
        if index == 0:
            fig.rect(x(low), top, x(high) - x(low), bar, "accent f")
        fig.fill_rect(x(low), top + (units(2.0) if index == 0 else 0.0), max(x(high) - x(low), units(2.0)), bar - (units(4.0) if index == 0 else 0.0), "s1f")
        fig.line(x(nominal), top - units(2.0), x(nominal), top + bar + units(2.0), "sec thin")
        y = top + bar + units(8.0)
    base = y + size("small") * 0.6
    for tick in (0.0, 50.0, 200.0):
        fig.text(x(tick), base, num(tick, 0, "V") if tick else "0", "s secf num", "middle" if tick else "start")
    fig.text(x(nominal), base, T(f"nominal {num(nominal, 1, 'V')}", f"标称 {num(nominal, 1, 'V')}"), "s secf num", "middle")
    return fig


FIGURES = {
    "a1-review": fig_review,
    "a1-condition": fig_condition,
    "a1-evidence": fig_evidence,
    "a1-corner": fig_corner,
    "a1-sensitivity": fig_sensitivity,
}

INTERACTIVE = {
    "a1-review": {
        "parameter": {"id": "ambient", "kind": "range", "label": lambda: T("Ambient temperature", "环境温度")},
        "steps": lab.AMBIENTS, "default": NOMINAL, "frame": fig_review, "describe": review_step,
    },
}
