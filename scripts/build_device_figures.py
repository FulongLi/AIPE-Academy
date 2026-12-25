"""Draw the figures of the module "Power devices and gate driving".

Every figure is drawn here, from the same lab code the lessons use, as an original vector image
(SVG) in an English and a Chinese edition:

    assets/power-electronics/devices-and-gate-driving/<name>.svg             wide, for a desktop page
    assets/power-electronics/devices-and-gate-driving/<name>.narrow.svg      narrow, for a phone
    assets/power-electronics/devices-and-gate-driving/<name>.zh-CN.svg and <name>.zh-CN.narrow.svg

One figure of each lesson can be stepped through on the website (INTERACTIVE, below): its frames <name>.fNN.svg, with
the same twins, and its manifest <name>.interactive.json are written beside it (scripts/interactive_figures.py). The
plain figure is the frame of the default step, and every number a frame shows is a row of the lesson's lab.

    python scripts/build_device_figures.py          # redraw
    python scripts/build_device_figures.py --check  # fail if a committed figure is stale

Standard library only. Curves are computed by labs/power-electronics/device_*.py and
gate_drive_*.py for the representative device of the module (assumed figures, no product) in
the 10 kW example inverter (800 V, 22.68 A peak, 10.05 kHz). Circuit symbols are
drawn from lines and boxes in this file. Nothing is traced or redrawn from a book, paper,
datasheet or site.
"""
from __future__ import annotations

import argparse
import functools
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import device_core as dev  # noqa: E402
import device_datasheet as datasheet_lab  # noqa: E402
import device_quadrants as quadrants_lab  # noqa: E402
import device_switching as switching_lab  # noqa: E402
import gate_drive_dead_time as dead_time_lab  # noqa: E402
import gate_drive_high_side as high_side_lab  # noqa: E402
import gate_drive_sizing as sizing_lab  # noqa: E402
import figure_style as lib  # noqa: E402
import interactive_figures as interactive  # noqa: E402
from figure_style import Figure, Plot, size, sym, units  # noqa: E402
from schematic_kit import Schematic  # noqa: E402

OUT = "assets/power-electronics/devices-and-gate-driving"
LANG = "en"
M = dev.MOSFET
I_L, V_DC = dev.I_LOAD, dev.V_DC
MINUS = "\u2212"


def T(en: str, zh: str) -> str:
    return zh if LANG == "zh-CN" else en


def num(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}".replace("-", MINUS)


def ns(seconds: float) -> float:
    return seconds * 1e9


def log_ticks(low: int, high: int) -> list[float]:
    return [float(k) for k in range(low, high + 1)]


def v(quantity: dict) -> float:
    return quantity["value"]


@functools.lru_cache(maxsize=None)
def lab(name: str) -> dict:
    """The result of a lab with its default inputs; every number of a frame, a read-out or an alt text is read from it."""
    return {"quadrants": quadrants_lab.analyse, "datasheet": datasheet_lab.analyse,
            "switching": lambda: switching_lab.analyse(average=False), "sizing": sizing_lab.analyse,
            "high_side": high_side_lab.analyse, "dead_time": dead_time_lab.analyse}[name]()


def row_at(rows: list[dict], key: str, value: float) -> dict:
    """The row of a sweep of a lab that belongs to one value of the parameter."""
    return next(row for row in rows if v(row[key]) == value)


def level(fig: Figure, write, every, own) -> None:
    """Write what stands below the drawing area for the step `own` with `write(figure, step)` and leave the room
    that the tallest of all steps needs, so that every frame of an interactive figure has the same canvas."""
    tallest = 0.0
    for step in every:
        scratch = Figure(0.0, "", "", "")
        scratch.cursor = fig.cursor
        write(scratch, step)
        tallest = max(tallest, scratch.cursor)
    write(fig, own)
    fig.cursor = tallest


def fitted(fig: Figure) -> Figure:
    """The drawing area of a frame is as high as what was drawn, which is the same in every step."""
    fig.height = fig.bottom + units(6)
    return fig


def thin(points: list[tuple[float, float]], most: int = 420) -> list[tuple[float, float]]:
    """A trace with no more points than a frame needs, the last one kept."""
    stride = max(1, math.ceil(len(points) / most))
    return points[::stride] + ([points[-1]] if (len(points) - 1) % stride else [])


def turn_on_event(r_g: float, t_end: float) -> dev.Event:
    """The turn-on of the circuit model with an external gate resistance, integrated at least to the end of the time axis."""
    event = dev.simulate("on", r_g_ext=r_g)
    return event if event.time[-1] >= t_end else dev.simulate("on", r_g_ext=r_g, duration=t_end)


def note_model(fig: Figure, extra_en: str = "", extra_zh: str = "") -> None:
    fig.note(T((extra_en + " " if extra_en else "") + "Representative device with assumed figures; model result.",
               (extra_zh if extra_zh else "") + "代表性器件，参数为假设值；模型计算结果。"))


# ----------------------------------------------------------------------------- circuit symbols

# ----------------------------------------------------------------------------- lesson 1

ARRANGEMENT_NAMES = {
    "diode": ("diode", "二极管"),
    "transistor": ("transistor", "晶体管"),
    "transistor with anti-parallel diode": ("transistor + diode", "晶体管 + 反并联二极管"),
    "transistor in series with a diode": ("reverse-blocking switch", "逆阻型开关"),
    "two transistors back to back": ("bidirectional switch", "双向开关"),
}
CELL_NAMES = {
    "buck-switch": ("buck: switch", "Buck：开关管"),
    "buck-rectifier": ("buck: freewheeling", "Buck：续流位置"),
    "inverter-leg": ("inverter leg", "逆变器桥臂"),
    "current-source-leg": ("current-source leg", "电流源型桥臂"),
    "ac-switch": ("AC switch", "交流开关"),
}


def quadrant_icon(fig: Figure, cx: float, cy: float, r: float, carries: set, blocks: set) -> None:
    """The current-voltage plane of one position: thick blue where it carries current, thick orange where it blocks."""
    fig.line(cx - r, cy, cx + r, cy, "zero thin")
    fig.line(cx, cy - r, cx, cy + r, "zero thin")
    for sign in sorted(carries):
        fig.line(cx, cy, cx, cy - 0.88 * r * (1 if sign == "+" else -1), "s1 thick")
    for sign in sorted(blocks):
        fig.line(cx, cy, cx + 0.88 * r * (1 if sign == "+" else -1), cy, "s2 thick")
    fig.node(cx, cy, "inkf", units(2.4))
    fig.text(cx + r + 3, cy + size("small") * 0.35, sym("v"), "s secf", raw=True)
    fig.text(cx + 4, cy - r + size("small") * 0.3, sym("i"), "s secf", raw=True)


def icon_grid(fig: Figure, items: list[tuple[set, set, str, str]], chosen: int | None = None) -> None:
    """Icons with a name and a secondary line each: three to a row in the wide edition, two in the narrow one.

    The icon numbered `chosen` stands on a tinted ground; the others are drawn as without it."""
    columns = 2 if lib.EDITION == "narrow" else 3
    r, cell = 30.0, 432.0 / columns
    top = 6.0
    for start in range(0, len(items), columns):
        row = items[start:start + columns]
        offset = (columns - len(row)) * cell / 2.0   # a short last row is centred
        lowest = top
        for k, (carries, blocks, name, second) in enumerate(row):
            cx, cy = 4.0 + offset + cell * (k + 0.5), top + r
            names, seconds = lib.wrap(name, "text", cell - 8.0), lib.wrap(second, "small", cell - 8.0) if second else []
            last = cy + r + size("text") * (0.05 + 1.25 * len(names)) + size("small") * 1.25 * len(seconds)   # the last baseline
            foot = last + (size("text") * 1.25 - size("small") * 1.25 if seconds else 0.0) + size("small") * 0.5
            fig.see(foot)   # the ground of a chosen icon reaches as far, so every frame is as high
            if start + k == chosen:
                head = size("small") * 0.55 + 1.0   # above the letter i at the top of the plane
                fig.rect(cx - cell / 2.0 + 4.0, top - head, cell - 8.0, foot - top + head, "accent thin", 4.0)
            quadrant_icon(fig, cx, cy, r, carries, blocks)
            y = cy + r + size("text") * 1.3
            for line in names:
                fig.text(cx, y, line, "", "middle")
                y += size("text") * 1.25
            for line in seconds:
                fig.text(cx, y, line, "s secf", "middle")
                y += size("small") * 1.25
            lowest = max(lowest, y)
        top = lowest + size("small") * 0.6


def icon_legend(fig: Figure) -> None:
    fig.cursor = size("small") * 0.4
    fig.legend([("line", "s1", T("carries current while on", "导通时承载的电流方向")),
                ("line", "s2", T("blocks voltage while off", "关断时阻断的电压极性"))])


ARRANGEMENT_STEPS = ("all", *quadrants_lab.ARRANGEMENTS)   # the plain figure marks none of the five


def arrangement_sentence(key: str) -> str:
    """What one arrangement carries and blocks, in words, from the table of the lab."""
    row = lab("quadrants")["arrangements"][key]
    both_ways, both_signs = len(row["carries_current"]) == 2, len(row["blocks_voltage"]) == 2
    name = T(*ARRANGEMENT_NAMES[key])
    if LANG == "zh-CN":
        carries = "两个方向的电流" if both_ways else ("与晶体管方向相反的电流" if row["carries_current"] == ["-"] else "一个方向的电流")
        blocks = "两种极性的电压" if both_signs else "一种极性的电压"
        return f"{name}：承载{carries}，阻断{blocks}" + (f"：{row['quadrants']} 象限。" if row["controlled"] else "；不可控。")
    carries = "current in both directions" if both_ways else (
        "current in the direction opposite to a transistor's" if row["carries_current"] == ["-"] else "current in one direction")
    blocks = "both voltage polarities" if both_signs else "one voltage polarity"
    tail = f": {row['quadrants']} quadrant" + ("s" if row["quadrants"] > 1 else "") if row["controlled"] else "; it has no gate"
    return f"{name[0].upper()}{name[1:]}: carries {carries} and blocks {blocks}{tail}."


def fig_arrangements(chosen: str = "all") -> Figure:
    """The five arrangements; with `chosen` one of them stands on a tinted ground and a line says what it does."""
    fig = Figure(520, T("A device is described by the current it carries and the voltage it blocks", "一个器件由它能承载的电流方向和能阻断的电压极性来描述"),
                 T("Five arrangements in the current-voltage plane of a switch position", "五种器件组合在开关位置电流-电压平面上的表示"),
                 T("Five small current-voltage planes. A diode carries current in one direction and blocks one voltage polarity, "
                   "without control. A transistor carries one current direction and blocks one polarity. A transistor with an "
                   "anti-parallel diode carries both current directions and blocks one polarity. A reverse-blocking switch carries "
                   "one current direction and blocks both polarities. Two transistors back to back carry both directions and block both polarities.",
                   "五个小的电流-电压平面。二极管只承载一个方向的电流、阻断一种极性的电压，且不可控；晶体管承载一个方向的电流、阻断一种极性；"
                   "晶体管加反并联二极管承载两个方向的电流、阻断一种极性；逆阻型开关承载一个方向的电流、阻断两种极性；两个晶体管反向串联则两个方向、两种极性都可以。"), fixed=True)
    items = []
    for key, value in quadrants_lab.ARRANGEMENTS.items():
        count = quadrants_lab.quadrants(value)
        second = T("no gate" if not value["controlled"] else f"{count} quadrant" + ("s" if count > 1 else ""),
                   "不可控" if not value["controlled"] else f"{count} 象限")
        items.append((value["carries"], value["blocks"], T(*ARRANGEMENT_NAMES[key]), second))
    icon_grid(fig, items, None if chosen == "all" else ARRANGEMENT_STEPS.index(chosen) - 1)
    fitted(fig)
    icon_legend(fig)
    level(fig, lambda figure, key: None if key == "all" else figure.note(arrangement_sentence(key)), ARRANGEMENT_STEPS, chosen)
    return fig


def arrangements_step(chosen: str) -> dict:
    return {
        "value": both(lambda: T("all five", "全部五种") if chosen == "all" else T(*ARRANGEMENT_NAMES[chosen])),
        "alt": both(lambda: T("Five small current-voltage planes: diode, transistor, transistor with diode, reverse-blocking switch and "
                              "bidirectional switch, each with the current directions it carries and the voltage polarities it blocks.",
                              "五个小的电流-电压平面：二极管、晶体管、晶体管加反并联二极管、逆阻型开关和双向开关，各自标出能承载的电流方向和能阻断的电压极性。")
                    if chosen == "all" else
                    T("The five current-voltage planes, with one of them on a tinted ground. ", "五个电流-电压平面，其中一个带有底色。") + arrangement_sentence(chosen)),
        "readouts": [],
    }


def fig_ideal_switch() -> Figure:
    on_drop = I_L * M.r_on(25.0)
    fig = Figure(238, T("An ideal switch lives on the two axes; power is lost only in between", "理想开关只停留在两条坐标轴上，只有离开坐标轴才有损耗"),
                 T("Current through a switch against the voltage across it (not to scale)", "开关电流与其两端电压的关系（示意，不按比例）"),
                 T("A current-voltage plane. On the current axis the switch is on: it carries 22.7 A with no voltage. On the voltage "
                   "axis it is off: it blocks 800 V with no current. A real device is on at 0.9 V and 22.7 A, which is 21 W. If it "
                   "carried the full current at the full voltage it would dissipate 18 kW; it passes through that corner only while switching.",
                   "电流-电压平面。在电流轴上开关导通：承载 22.7 A 而没有电压；在电压轴上开关关断：承受 800 V 而没有电流。"
                   "实际器件导通时为 0.9 V、22.7 A，即 21 W。若在满电压下承载满电流，将耗散 18 kW；只有在开关过程中才会经过这个角。"))
    x0, y0, w, h = 70.0, 16.0, 300.0, 170.0
    fig.fill_rect(x0, y0, w, h, "t2", 4)
    fig.line(x0, y0 + h, x0 + w + 26, y0 + h, "zero thin")
    fig.line(x0, y0 - 8, x0, y0 + h, "zero thin")
    fig.line(x0, y0 + h, x0, y0 + 12, "s1 thick")
    fig.line(x0, y0 + h, x0 + w, y0 + h, "s2 thick")
    fig.text(x0 + w + 30, y0 + h + size("small") * 0.35, sym("v"), "s secf", raw=True)
    fig.text(x0 + 6, y0 - 2, sym("i"), "s secf", raw=True)
    fig.dot(x0 + 5, y0 + 12, "s1f")
    fig.text(x0 + 14, y0 + 12 + size("small") * 0.35, T(f"on: {I_L:.1f} A, {on_drop:.1f} V, {I_L * on_drop:.0f} W", f"导通：{I_L:.1f} A，{on_drop:.1f} V，{I_L * on_drop:.0f} W"), "s")
    fig.dot(x0 + w, y0 + h, "s2f")
    fig.text(x0 + w, y0 + h + size("small") * 1.35, T(f"off: {V_DC:.0f} V, 0 A", f"关断：{V_DC:.0f} V，0 A"), "s", "end")
    fig.dot(x0 + w, y0 + 12, "inkf")
    fig.text(x0 + w - 8, y0 + 12 + size("small") * 2.2, T(f"{V_DC:.0f} V \u00d7 {I_L:.1f} A = {V_DC * I_L / 1000:.0f} kW", f"{V_DC:.0f} V \u00d7 {I_L:.1f} A = {V_DC * I_L / 1000:.0f} kW"), "s", "end")
    fig.text(x0 + w / 2, y0 + h / 2 + size("small") * 0.9, T("only while switching", "只在开关过程中经过"), "s secf", "middle")
    fig.cursor = size("small") * 1.2
    fig.legend([("line", "s1", T("on", "导通")), ("line", "s2", T("off", "关断")), ("box", "t2 s2", T("voltage and current at once: loss", "电压与电流同时存在：损耗"))])
    return fig


def fig_positions() -> Figure:
    fig = Figure(520, T("Each position of a converter asks for certain quadrants", "变换器的每个开关位置都要求特定的象限"),
                 T("What the position must carry and block, and the smallest arrangement that does it", "各位置须承载的电流、须阻断的电压，以及满足要求的最简组合"),
                 T("Five positions in the current-voltage plane. The switch of a buck converter carries one current direction and "
                   "blocks one polarity: a transistor. Its freewheeling position: a diode. Each position of an inverter leg carries "
                   "both current directions and blocks one polarity: a transistor with an anti-parallel diode. A current-source "
                   "leg needs a reverse-blocking switch, and a switch between two AC nodes needs a bidirectional switch.",
                   "五个开关位置在电流-电压平面上的要求。Buck 的开关管承载一个方向的电流、阻断一种极性：用晶体管；其续流位置：用二极管。"
                   "逆变器桥臂的每个位置承载两个方向的电流、阻断一种极性：用晶体管加反并联二极管。电流源型桥臂需要逆阻型开关；接在两个交流节点之间的开关需要双向开关。"))
    items = []
    for key, value in quadrants_lab.CELLS.items():
        smallest = quadrants_lab.describe(key, value)["smallest_arrangement"]
        items.append((value["carries"], value["blocks"], T(*CELL_NAMES[key]), "\u2192 " + T(*ARRANGEMENT_NAMES[smallest])))
    icon_grid(fig, items)
    icon_legend(fig)
    return fig


def fig_on_state() -> Figure:
    igbt = dev.IGBT
    hot = quadrants_lab.on_state(I_L, dev.T_HOT)["hot"]
    crossover = hot["crossover_current"]["value"]
    fig = Figure(246, T("A MOSFET is a resistance, an IGBT has a knee: below 38 A the MOSFET drops less", "MOSFET 是电阻，IGBT 有门槛电压：38 A 以下 MOSFET 压降更低"),
                 T("On-state voltage in volts against current in amperes", "通态压降（伏）与电流（安）"),
                 T("On-state voltage against current. The MOSFET lines start at zero and rise with 40 milliohms when cold and 56 "
                   "milliohms at 150 degrees. The IGBT line starts at 1.0 V and rises with 30 milliohms. At the 22.7 A of the example "
                   "the hot MOSFET drops 1.27 V and the IGBT 1.68 V. The hot MOSFET and the IGBT cross at 38 A.",
                   "通态压降随电流的变化。MOSFET 的直线从零出发，冷态斜率 40 mΩ，150 °C 时 56 mΩ；IGBT 的直线从 1.0 V 出发，斜率 30 mΩ。"
                   "在例子的 22.7 A 处，热态 MOSFET 压降 1.27 V，IGBT 为 1.68 V。热态 MOSFET 与 IGBT 在 38 A 处相交。"))
    plot = Plot(fig, 40, 8, 350, 196, (0.0, 60.0), (0.0, 3.6))
    plot.grid([1, 2, 3], ["1", "2", "3"], zero=False)
    plot.xaxis()
    fig.line(plot.px(I_L), plot.y, plot.px(I_L), plot.y + plot.h, "sec dash")
    plot.curve([(0, 0), (60, 60 * M.r_on(25.0))], "s1 thick dash")
    plot.curve([(0, 0), (60, 60 * M.r_on(dev.T_HOT))], "s1 thick")
    plot.curve([(0, igbt.v_ce0), (60, igbt.drop(60))], "s2 thick")
    plot.marker(I_L, I_L * M.r_on(dev.T_HOT), "s1f")
    plot.marker(I_L, igbt.drop(I_L), "s2f")
    plot.marker(crossover, igbt.drop(crossover), "inkf")
    plot.xticks([0, 20, I_L, 40, 60], ["0", "", f"{I_L:.1f}", "40", "60"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("MOSFET at 150 \u00b0C", "MOSFET，150 \u00b0C")), ("dash", "s1", T("MOSFET at 25 \u00b0C", "MOSFET，25 \u00b0C")),
                ("line", "s2", T("IGBT", "IGBT")), ("dot", "inkf", T(f"equal at {crossover:.0f} A", f"{crossover:.0f} A 处相等"))])
    note_model(fig)
    return fig


def fig_voltage_margin() -> Figure:
    peak = dev.simulate("off").metrics["v_ds_peak"]
    rows = [(V_DC, "s1f", T(f"DC link: {V_DC:.0f} V", f"直流母线：{V_DC:.0f} V")),
            (peak, "s1f", T(f"peak at turn-off: {peak:.0f} V (circuit model)", f"关断时的峰值：{peak:.0f} V（电路模型）")),
            (0.8 * M.v_rated, "s1f", T(f"design limit, 80 % of the rating: {0.8 * M.v_rated:.0f} V", f"设计上限，额定值的 80%：{0.8 * M.v_rated:.0f} V")),
            (M.v_rated, "inkf", T(f"blocking voltage of the device: {M.v_rated:.0f} V", f"器件的阻断电压：{M.v_rated:.0f} V"))]
    fig = Figure(200, T("An 800 V DC link takes a 1200 V device", "800 V 直流母线要用 1200 V 的器件"),
                 T("Voltages across one switch position", "一个开关位置上的各电压"),
                 T("Four horizontal bars. The DC link is 800 V. The switching overshoot raises the peak to 855 V. A design limit of 80 "
                   "percent of the rating is 960 V. The blocking voltage of the device is 1200 V.",
                   "四根水平条。直流母线 800 V；开关过冲使峰值达到 855 V；按额定值 80% 取的设计上限为 960 V；器件的阻断电压为 1200 V。"))
    scale = 420.0 / M.v_rated
    step = size("small") * 1.5 + 22.0
    for k, (value, cls, label) in enumerate(rows):
        y = 4.0 + k * step
        fig.text(8, y + size("small"), label, "s")
        fig.fill_rect(8, y + size("small") * 1.45, value * scale, 9, cls, 2)
    return fig


def fig_device_classes() -> Figure:
    fig = Figure(252, T("Each device class has its region of voltage and frequency", "每类器件都有各自的电压与频率范围"),
                 T("Blocking voltage against switching frequency; logarithmic axes; where commercial devices are mostly found, not limits",
                   "阻断电压与开关频率；对数坐标；表示商用器件主要分布的范围，并非极限"),
                 T("Four rectangles on logarithmic axes of switching frequency and blocking voltage. Silicon MOSFETs: 20 V to 900 V, "
                   "20 kHz to 1 MHz. Silicon IGBTs: 600 V to 6.5 kV, 1 kHz to 30 kHz. Silicon-carbide MOSFETs: 650 V to 3.3 kV, 10 kHz "
                   "to 300 kHz. Gallium-nitride transistors: 40 V to 650 V, 100 kHz to 5 MHz. The 10 kW inverter, with 1200 V devices at 10 kHz, "
                   "lies where IGBTs and silicon-carbide MOSFETs overlap.",
                   "对数坐标上的四个矩形，横轴为开关频率，纵轴为阻断电压。硅 MOSFET：20 V～900 V，20 kHz～1 MHz；硅 IGBT：600 V～6.5 kV，1 kHz～30 kHz；"
                   "碳化硅 MOSFET：650 V～3.3 kV，10 kHz～300 kHz；氮化镓晶体管：40 V～650 V，100 kHz～5 MHz。10 kW 逆变器使用 1200 V 器件、开关频率 10 kHz，位于 IGBT 与碳化硅 MOSFET 重叠的区域。"))
    plot = Plot(fig, 46, 8, 372, 200, (3.0, 7.0), (1.0, 4.0))
    for k, label in zip((1, 2, 3, 4), ("", "100 V", "1 kV", "10 kV")):
        fig.line(plot.x, plot.py(k), plot.x + plot.w, plot.py(k), "grid thin")
        fig.text(plot.x - units(6), plot.py(k) + size("small") * 0.35, label, "s secf num", "end")
    names = {"silicon MOSFET": ("Si MOSFET", "硅 MOSFET"), "silicon IGBT": ("Si IGBT", "硅 IGBT"),
             "silicon-carbide MOSFET": ("SiC MOSFET", "SiC MOSFET"), "gallium-nitride transistor": ("GaN", "GaN")}
    for row, cls in zip(quadrants_lab.DEVICE_CLASSES, ("s1", "s2", "s3", "s4")):
        (v0, v1), (f0, f1) = row["voltage"], row["frequency"]
        x0, x1, y0, y1 = plot.px(math.log10(f0)), plot.px(math.log10(f1)), plot.py(math.log10(v1)), plot.py(math.log10(v0))
        fig.rect(x0, y0, x1 - x0, y1 - y0, cls + " o thick", 5)
    plot.marker(math.log10(dev.F_SW), math.log10(M.v_rated), "inkf")
    plot.xticks([3, 4, 5, 6, 7], ["1 kHz", "10 kHz", "100 kHz", "1 MHz", "10 MHz"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", cls, T(*names[row["class"]])) for row, cls in zip(quadrants_lab.DEVICE_CLASSES, ("s1", "s2", "s3", "s4"))]
               + [("dot", "inkf", T("the 10 kW inverter: 1200 V devices, 10 kHz", "10 kW 逆变器：1200 V 器件，10 kHz"))])
    return fig


# ----------------------------------------------------------------------------- lesson 2

def fig_datasheet_map() -> Figure:
    charge = dev.gate_charge()
    fig = Figure(260, T("Every datasheet figure holds only under its condition", "数据手册上的每个数值只在其测试条件下成立"),
                 T("Four groups of figures of the representative device, each with the condition it is stated for", "代表性器件的四组数据及各自的测试条件"),
                 T("Four boxes. Limits: a blocking voltage of 1200 V, never to be exceeded. On-state: 40 milliohms at "
                   "18 V gate voltage and 25 degrees. Switching: 78 nanocoulombs of gate charge at 800 V and 22.7 A. Thermal: 0.5 kelvin "
                   "per watt from junction to case.",
                   "四个方框。极限值：阻断电压 1200 V，任何时候不得超过；通态：40 mΩ，条件为栅压 18 V、25 °C；开关：栅极电荷 78 nC，条件为 800 V、22.7 A；"
                   "热：结到壳 0.5 K/W。"))
    cells = [
        (T("limits", "极限值"), sym("V", "DSS", f" = {M.v_rated:.0f} V"), T("never to be exceeded", "任何时候不得超过")),
        (T("on-state", "通态"), sym("R", "DS(on)", f" = {M.r_on_25 * 1e3:.0f} m\u03a9"), T(f"at {M.v_gs_on:.0f} V gate, 25 \u00b0C", f"栅压 {M.v_gs_on:.0f} V，25 \u00b0C")),
        (T("switching", "开关"), sym("Q", "G", f" = {charge['q_g'] * 1e9:.0f} nC"), T(f"at {V_DC:.0f} V, {I_L:.1f} A", f"{V_DC:.0f} V，{I_L:.1f} A")),
        (T("thermal", "热"), sym("R", "th(j-c)", f" = {M.r_th_jc:.1f} K/W"), T("junction to case", "结到壳")),
    ]
    w, h = 206.0, size("small") * 4.3 + size("text") * 1.7 + 14.0
    for k, (group, figure, condition) in enumerate(cells):
        x, y = 6.0 + (k % 2) * (w + 16.0), 4.0 + (k // 2) * (h + 12.0)
        fig.rect(x, y, w, h, "neutral f", 6)
        fig.text(x + 12, y + size("small") * 1.6, group, "s secf")
        fig.text(x + 12, y + size("small") * 1.6 + size("text") * 1.7, figure, "", raw=True)
        pill_y = y + h - size("small") * 2.3
        fig.rect(x + 8, pill_y, w - 16, size("small") * 1.7, "white f", 4)
        fig.rect(x + 8, pill_y, w - 16, size("small") * 1.7, "sec o thin", 4)
        fig.text(x + 14, pill_y + size("small") * 1.2, condition, "s")
    return fig


def r_on_row(t_j: float) -> dict:
    return row_at(lab("datasheet")["on_resistance_against_temperature"], "junction_temperature", t_j)


def fig_r_on_temperature(t_j: float = dev.T_HOT) -> Figure:
    """On-resistance against junction temperature, read at `t_j`; one frame of the interactive figure."""
    row, cold = r_on_row(t_j), r_on_row(25.0)
    spread = v(lab("datasheet")["inputs"]["maximum_over_typical_on_resistance"])
    typical, maximum = 1e3 * v(row["typical"]), 1e3 * v(row["maximum"])
    fig = Figure(240, T("On-resistance when hot is 1.4 times the headline figure", "热态导通电阻是标称值的 1.4 倍"),
                 T("On-resistance in milliohms against junction temperature", "导通电阻（毫欧）与结温"),
                 T("On-resistance against junction temperature from 25 to 175 degrees. The typical curve rises from 40 milliohms at 25 "
                   "degrees to 56 at 150 degrees. The maximum curve lies 30 percent higher and reaches 73 milliohms at 150 degrees.",
                   "导通电阻随结温（25～175 °C）的变化。典型值曲线从 25 °C 的 40 mΩ 上升到 150 °C 的 56 mΩ；最大值曲线高 30%，150 °C 时达 73 mΩ。"), fixed=True)
    plot = Plot(fig, 40, 8, 350, 190, (25.0, 175.0), (0.0, 90.0))
    plot.grid([20, 40, 60, 80], ["20", "40", "60", "80"], zero=False)
    plot.xaxis()
    ts = [25.0 + 1.5 * k for k in range(101)]
    plot.curve([(t, 1e3 * M.r_on(t)) for t in ts], "s1 thick")
    plot.curve([(t, 1e3 * spread * M.r_on(t)) for t in ts], "s1 thick dash")
    fig.line(plot.px(t_j), plot.py(maximum), plot.px(t_j), plot.y + plot.h, "sec dash thin")   # where the two curves are read
    plot.marker(25.0, 1e3 * v(cold["typical"]), "s1f")
    plot.marker(t_j, typical, "s1f")
    plot.marker(t_j, maximum, "s1f")
    first = t_j == 25.0   # at the left edge the label of the maximum stands to the right of its marker
    if not first:
        plot.label(25, 1e3 * v(cold["typical"]), f"{1e3 * v(cold['typical']):.0f}", dx=6, dy=size("small") * 1.4)
    plot.label(t_j, typical, f"{typical:.1f}", dx=6, dy=size("small") * 1.4)   # below the curve, clear of the dashed line
    plot.label(t_j, maximum, f"{maximum:.1f}", dx=6 if first else -4, dy=-size("small") * 0.8, anchor="start" if first else "middle")
    plot.xticks([25, 75, 125, 150, 175], ["25 \u00b0C", "75", "125", "150", "175"])
    fitted(fig)
    fig.cursor = size("small") * 0.8

    def below(figure: Figure, t: float) -> None:
        r = r_on_row(t)
        figure.legend([("line", "s1", T(f"typical: {1e3 * v(r['typical']):.1f} m\u03a9 at {t:.0f} \u00b0C, {v(r['relative_to_25C']):.2f} times the value at 25 \u00b0C",
                                        f"典型值：{t:.0f} \u00b0C 时 {1e3 * v(r['typical']):.1f} m\u03a9，为 25 \u00b0C 时的 {v(r['relative_to_25C']):.2f} 倍")),
                       ("dash", "s1", T(f"maximum: {1e3 * v(r['maximum']):.1f} m\u03a9 ({spread:g} times typical, assumed)",
                                        f"最大值：{1e3 * v(r['maximum']):.1f} m\u03a9（取典型值的 {spread:g} 倍，假设）"))])
        note_model(figure)

    level(fig, below, datasheet_lab.STEP_TEMPERATURES, t_j)
    return fig


def r_on_step(t_j: float) -> dict:
    row = r_on_row(t_j)
    typical, maximum, ratio = 1e3 * v(row["typical"]), 1e3 * v(row["maximum"]), v(row["relative_to_25C"])
    return {
        "number": t_j,
        "value": both(lambda: f"{t_j:.0f} \u00b0C"),
        "alt": both(lambda: T(f"On-resistance against junction temperature, read at {t_j:.0f} degrees: typical {typical:.1f} milliohms, "
                              f"{ratio:.2f} times the value at 25 degrees; maximum {maximum:.1f} milliohms.",
                              f"导通电阻随结温变化的曲线，读数位置为 {t_j:.0f} \u00b0C：典型值 {typical:.1f} m\u03a9，为 25 \u00b0C 时的 {ratio:.2f} 倍；最大值 {maximum:.1f} m\u03a9。")),
        "readouts": [
            {"label": both(lambda: T("Typical", "典型值")), "value": both(lambda: f"{typical:.1f} m\u03a9")},
            {"label": both(lambda: T("Maximum", "最大值")), "value": both(lambda: f"{maximum:.1f} m\u03a9")},
            {"label": both(lambda: T("Relative to 25 \u00b0C", "相对 25 \u00b0C")), "value": both(lambda: T(f"{ratio:.2f} times", f"{ratio:.2f} 倍"))},
        ],
    }


def fig_capacitances() -> Figure:
    fig = Figure(246, T("The capacitances fall by more than a decade as the voltage rises", "电压升高时，电容下降一个数量级以上"),
                 T("Capacitance against drain-source voltage; logarithmic axes", "电容与漏源电压；对数坐标"),
                 T("Three capacitances against drain-source voltage on logarithmic axes. The input capacitance stays near 2 nanofarads. "
                   "The output capacitance falls from 2.4 nanofarads at zero to 106 picofarads at 800 V. The reverse-transfer "
                   "capacitance falls from 600 to 16 picofarads.",
                   "对数坐标上三个电容随漏源电压的变化。输入电容基本保持在约 2 nF；输出电容从零电压时的 2.4 nF 降到 800 V 时的 106 pF；反向传输电容从 600 pF 降到 16 pF。"))
    plot = Plot(fig, 66, 8, 316, 196, (-1.0, 3.0), (-11.0, -8.0))
    for k, label in zip((-11, -10, -9, -8), ("", "100 pF", "1 nF", "10 nF")):
        fig.line(plot.x, plot.py(k), plot.x + plot.w, plot.py(k), "grid thin")
        fig.text(plot.x - units(6), plot.py(k) + size("small") * 0.35, label, "s secf num", "end")
    vs = [10.0 ** (-1.0 + 4.0 * k / 120.0) for k in range(121)]
    for function, cls, name in ((M.c_iss, "s1", "iss"), (M.c_oss, "s2", "oss"), (M.c_rss, "s3", "rss")):
        plot.curve([(math.log10(v), math.log10(function(v))) for v in vs], cls + " thick")
        plot.end(math.log10(function(vs[-1])), sym("C", name), dot=cls + "f")
    plot.xticks([-1, 0, 1, 2, 3], ["0.1 V", "1 V", "10 V", "100 V", "1 kV"])
    fig.cursor = size("small") * 0.8
    note_model(fig)
    return fig


def fig_charge_energy() -> Figure:
    q800, e800, c800 = M.q_oss(V_DC), M.e_oss(V_DC), M.c_oss(V_DC)
    fig = Figure(226, T("Charge and energy must be integrated: one capacitance value gives neither", "电荷和能量必须积分得到：单一电容值两者都算不对"),
                 T("Left: charge of the output capacitance in nanocoulombs. Right: its energy in microjoules. Both against voltage",
                   "左：输出电容的电荷（nC）；右：其储能（μJ）。横轴均为电压"),
                 T("Two plots against voltage up to 800 V. The charge of the output capacitance rises quickly at low voltage and reaches "
                   "163 nanocoulombs at 800 V; using the capacitance at 800 V as a constant would give only 85. The energy reaches 45 "
                   "microjoules; the constant capacitance would give 34.",
                   "两幅随电压（至 800 V）变化的图。输出电容的电荷在低压段迅速上升，800 V 时达 163 nC；若把 800 V 处的电容当作常数，只得到 85 nC。"
                   "储能达 45 μJ；按常数电容计算只有 34 μJ。"))
    vs = [800.0 * (k / 100.0) ** 2 for k in range(101)]
    left = Plot(fig, 38, 8, 128, 180, (0.0, 800.0), (0.0, 180.0))
    left.grid([50, 100, 150], ["50", "100", "150"], zero=False)
    left.xaxis()
    left.curve([(v, 1e9 * M.q_oss(v)) for v in vs], "s1 thick")
    left.curve([(0, 0), (800, 1e9 * c800 * 800)], "sec dash")
    left.marker(800, 1e9 * q800, "s1f")
    left.label(800, 1e9 * q800, f"{1e9 * q800:.0f} nC", dx=units(8), dy=size("small") * 0.35)
    left.label(800, 1e9 * c800 * 800, f"{1e9 * c800 * 800:.0f}", dx=units(8), dy=size("small") * 0.35, cls="s secf")
    left.xticks([0, 400, 800], ["0", "400", "800 V"])
    right = Plot(fig, 250, 8, 118, 180, (0.0, 800.0), (0.0, 50.0))
    right.grid([10, 20, 30, 40], ["10", "20", "30", "40"], zero=False)
    right.xaxis()
    right.curve([(v, 1e6 * M.e_oss(v)) for v in vs], "s2 thick")
    right.curve([(v, 1e6 * 0.5 * c800 * v * v) for v in vs], "sec dash")
    right.marker(800, 1e6 * e800, "s2f")
    right.label(800, 1e6 * e800, f"{1e6 * e800:.0f} \u03bcJ", dx=units(8), dy=size("small") * 0.35)
    right.label(800, 1e6 * 0.5 * c800 * 640000, f"{1e6 * 0.5 * c800 * 640000:.0f}", dx=units(8), dy=size("small") * 0.35, cls="s secf")
    right.xticks([0, 400, 800], ["0", "400", "800 V"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", sym("Q", "oss")), ("line", "s2", sym("E", "oss")),
                ("dash", "sec", T("with the capacitance at 800 V taken as constant", "把 800 V 处的电容当作常数"))])
    return fig


def fig_gate_charge() -> Figure:
    charge = dev.gate_charge()
    q1, q2, q3 = (1e9 * c for c, _ in charge["curve"][1:])
    fig = Figure(246, T("The gate-charge curve has a flat part: there the drain voltage changes", "栅极电荷曲线有一段平台：漏极电压就在这一段变化"),
                 T(f"Gate voltage in volts against gate charge in nanocoulombs, at {V_DC:.0f} V and {I_L:.1f} A", f"栅极电压（伏）与栅极电荷（nC），条件为 {V_DC:.0f} V、{I_L:.1f} A"),
                 T("The gate voltage against the charge delivered to the gate. It rises from minus 4 V to the plateau of 8.1 V with 23 "
                   "nanocoulombs, stays there for 30 nanocoulombs while the drain voltage changes, and rises to 18 V with another 25. "
                   "The total is 78 nanocoulombs.",
                   "栅极电压随送入栅极的电荷的变化。先用 23 nC 从 −4 V 升到 8.1 V 的平台；在平台上再送入 30 nC，此间漏极电压变化；最后再用 25 nC 升到 18 V。总计 78 nC。"))
    plot = Plot(fig, 40, 8, 360, 186, (0.0, 82.0), (-5.0, 19.5))
    plot.band(q1, q2)
    plot.grid([0, 5, 10, 15], ["0", "5", "10", "15"])
    plot.curve([(1e9 * c, v) for c, v in charge["curve"]], "s1 thick")
    for c, v in charge["curve"]:
        plot.marker(1e9 * c, v, "s1f")
    plot.label(q1 / 2, -5.0, sym("Q", "GS", f" {q1:.0f}"), "middle", dy=-size("small") * 0.5)
    plot.label((q1 + q2) / 2, -5.0, sym("Q", "GD", f" {q2 - q1:.0f}"), "middle", dy=-size("small") * 0.5)
    plot.label((q1 + q2) / 2, charge["plateau"], T(f"plateau {charge['plateau']:.1f} V", f"平台 {charge['plateau']:.1f} V"), "middle", dy=-size("small") * 0.6)
    plot.xticks([0, q1, q2, q3], ["0", f"{q1:.0f}", f"{q2:.0f}", f"{q3:.0f} nC"])
    fig.cursor = size("small") * 0.8
    note_model(fig)
    return fig


def fig_current_rating() -> Figure:
    result = datasheet_lab.analyse()["current_rating"]
    headline, in_use = result["headline_at_25C_case"]["continuous_current"]["value"], result["at_case_temperature"]["continuous_current"]["value"]
    rating = lambda case: math.sqrt(max(M.t_j_max - case, 0.0) / (M.r_th_jc * M.r_on(M.t_j_max)))
    fig = Figure(240, T("The headline current assumes a case held at 25 \u00b0C", "标称电流的前提是壳温保持在 25 \u00b0C"),
                 T("Continuous current in amperes that heats the junction to 175 \u00b0C, against case temperature", "使结温达到 175 \u00b0C 的连续电流（安）与壳温"),
                 T("The continuous current that brings the junction to its limit, against case temperature. It is 70 A with the case at "
                   "25 degrees, 49 A at 100 degrees, and zero at 175 degrees.",
                   "使结温达到上限的连续电流随壳温的变化：壳温 25 °C 时为 70 A，100 °C 时为 49 A，175 °C 时为零。"))
    plot = Plot(fig, 40, 8, 350, 190, (25.0, 175.0), (0.0, 80.0))
    plot.grid([20, 40, 60], ["20", "40", "60"], zero=False)
    plot.xaxis()
    plot.curve([(25.0 + 1.5 * k, rating(25.0 + 1.5 * k)) for k in range(101)], "s1 thick")
    plot.marker(25, headline, "s1f")
    plot.marker(100, in_use, "s1f")
    plot.label(25, headline, f"{headline:.0f} A", dx=8, dy=-units(7))
    plot.label(100, in_use, f"{in_use:.0f} A", dx=6, dy=-units(7))
    plot.xticks([25, 75, 100, 125, 175], ["25 \u00b0C", "75", "100", "125", "175"])
    fig.cursor = size("small") * 0.8
    note_model(fig)
    return fig


# ----------------------------------------------------------------------------- lesson 3

def window(event: dev.Event, t_end: float, series) -> list[tuple[float, float]]:
    return [(ns(t), y) for t, y in zip(event.time, series) if t <= t_end]


def turn_on_row(r_g: float) -> dict:
    return row_at(lab("switching")["circuit_model"]["turn_on_against_gate_resistance"], "external_gate_resistance", r_g)


def fig_turn_on(r_g: float = dev.R_G_EXT) -> Figure:
    """The turn-on of the circuit model with the external gate resistance `r_g`; one frame of the interactive figure."""
    row = turn_on_row(r_g)
    t1, t2, t3 = v(row["gate_at_threshold_after"]), v(row["current_at_load_current_after"]), v(row["voltage_fallen_to_5_percent_after"])
    t_end = 100e-9   # holds the slowest step
    on = turn_on_event(r_g, t_end)
    fig = Figure(292, T("Turn-on: first the current rises, then the voltage falls", "开通：先是电流上升，然后电压才下降"),
                 T("Gate voltage, drain current and drain voltage against time in nanoseconds; the gate driver steps at 0", "栅极电压、漏极电流、漏极电压随时间（纳秒）的变化；驱动在 0 时刻跳变"),
                 T(f"Three traces of a turn-on at 800 V and 22.7 A. For {ns(t1):.0f} nanoseconds the gate voltage rises and nothing else "
                   f"happens. Then the drain current rises and reaches the load current after {ns(t2):.0f} nanoseconds, while the drain "
                   f"voltage stays near 800 V. Only then does the voltage fall, until about {ns(t3):.0f} nanoseconds, while the gate "
                   f"voltage stays near its plateau and the current overshoots to {v(row['drain_current_peak']):.0f} A.",
                   f"800 V、22.7 A 下一次开通的三条波形。前 {ns(t1):.0f} ns 只有栅压上升；随后漏极电流上升，在 {ns(t2):.0f} ns 时达到负载电流，此间漏极电压仍接近 800 V；"
                   f"之后电压才下降，到约 {ns(t3):.0f} ns 结束，此间栅压停留在平台附近，电流过冲到 {v(row['drain_current_peak']):.0f} A。"), fixed=True)
    x, w, h, gap = 56.0, 340.0, 72.0, 22.0
    rows = [(on.v_gs, (-5.0, 19.0), [0, 10], ["0", "10 V"], "s1", sym("v", "GS")),
            (on.i_drain, (-3.0, 50.0), [0, 20, 40], ["0", "20", "40 A"], "s2", sym("i", "D")),
            (on.v_ds, (-60.0, 880.0), [0, 400, 800], ["0", "400", "800 V"], "s3", sym("v", "DS"))]
    for k, (series, yr, ticks, labels, cls, name) in enumerate(rows):
        plot = Plot(fig, x, 14.0 + k * (h + gap), w, h, (0.0, ns(t_end)), yr)
        plot.band(ns(t2), ns(t3))
        plot.grid(ticks, labels)
        for t in (t1, t2):
            fig.line(plot.px(ns(t)), plot.y, plot.px(ns(t)), plot.y + plot.h, "sec dash thin")
        trace = thin(window(on, t_end, series))
        plot.curve(trace, cls + " thick")
        plot.end(trace[-1][1], name)
        if k == 0:
            for number, (a, b) in zip("123", ((0.0, t1), (t1, t2), (t2, t3))):
                fig.text(plot.px(ns((a + b) / 2)), plot.y - units(3), number, "s secf", "middle")
        if k == 2:
            plot.xticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100 ns"])
    fitted(fig)
    fig.cursor = size("small") * 0.9

    def below(figure: Figure, r: float) -> None:
        other = turn_on_row(r)
        figure.note(T("1 delay, 2 current rise, 3 voltage fall (gate at its plateau).", "1 延迟；2 电流上升；3 电压下降（栅压处于平台）。"))
        figure.note(T(f"External gate resistance {r:g} \u03a9: the voltage is down after {ns(v(other['voltage_fallen_to_5_percent_after'])):.1f} ns, "
                      f"the current peaks at {v(other['drain_current_peak']):.1f} A, and the turn-on costs {1e6 * v(other['energy_dissipated_in_channel']):.1f} \u03bcJ.",
                      f"外部栅极电阻 {r:g} \u03a9：电压在 {ns(v(other['voltage_fallen_to_5_percent_after'])):.1f} ns 时降完，"
                      f"电流峰值 {v(other['drain_current_peak']):.1f} A，开通能量 {1e6 * v(other['energy_dissipated_in_channel']):.1f} \u03bcJ。"))
        note_model(figure)

    level(fig, below, switching_lab.GATE_RESISTANCES, r_g)
    return fig


def turn_on_step(r_g: float) -> dict:
    row = turn_on_row(r_g)
    t1, t2, t3 = (ns(v(row[key])) for key in ("gate_at_threshold_after", "current_at_load_current_after", "voltage_fallen_to_5_percent_after"))
    peak, energy = v(row["drain_current_peak"]), 1e6 * v(row["energy_dissipated_in_channel"])
    return {
        "number": r_g,
        "value": both(lambda: f"{r_g:g} \u03a9"),
        "alt": both(lambda: T(f"Turn-on with {r_g:g} ohms of external gate resistance: gate at its threshold after {t1:.1f} ns, load current reached "
                              f"after {t2:.1f} ns, voltage down after {t3:.1f} ns. Current peak {peak:.1f} A, turn-on energy {energy:.1f} microjoules.",
                              f"外部栅极电阻 {r_g:g} \u03a9 时的开通：栅压在 {t1:.1f} ns 时达到阈值，电流在 {t2:.1f} ns 时达到负载电流，电压在 {t3:.1f} ns 时降完。"
                              f"电流峰值 {peak:.1f} A，开通能量 {energy:.1f} \u03bcJ。")),
        "readouts": [
            {"label": both(lambda: T("Voltage down after", "电压降完的时刻")), "value": both(lambda: f"{t3:.1f} ns")},
            {"label": both(lambda: T("Current peak", "电流峰值")), "value": both(lambda: f"{peak:.1f} A")},
            {"label": both(lambda: T("Turn-on energy", "开通能量")), "value": both(lambda: f"{energy:.1f} \u03bcJ")},
        ],
    }


def fig_switching_circuit() -> Figure:
    fig = Figure(232, T("The circuit behind every hard-switched edge", "每一次硬开关边沿背后的电路"),
                 T("One leg with an inductive load; the upper position freewheels", "带感性负载的一个桥臂；上管位置续流"),
                 T("A circuit diagram. A DC link of 800 V feeds a leg through the loop inductance. The upper position is a diode with "
                   "its output capacitance; the lower position is the MOSFET that switches, with its three capacitances between "
                   "gate, drain and source. A constant load current enters the switch node. The gate is driven from a voltage step "
                   "through the gate resistance.",
                   "电路图。800 V 直流母线经回路电感给一个桥臂供电。上管位置是带输出电容的二极管；下管位置是进行开关的 MOSFET，其栅、漏、源之间有三个电容。"
                   "恒定的负载电流流入开关节点。栅极由电压阶跃经栅极电阻驱动。"))
    sch = Schematic(fig, y=30.0)
    source = sch.part("source_dc", (0, 9), label=sym("V", "dc"), label_cls="s", side="left")
    loop = sch.part("inductor", (5, 0), "left", label=sym("L", "\u03c3"), label_cls="s")
    upper = sch.part("diode", (20, 3))
    c_oss = sch.part("capacitor", (24, 3), label=sym("C", "oss"), label_cls="s")
    load = sch.part("source_current", (30, 4), "down", cls="s1", label=sym("I", "L"), label_cls="s")
    fet = sch.part("mosfet", (20, 13))
    c_ds = sch.part("capacitor", (24, 13), label=sym("C", "DS"), label_cls="s")
    c_gd = sch.part("capacitor", (17, 9), "left", label=sym("C", "GD"), label_cls="s", side="left")
    c_gs = sch.part("capacitor", (15, 16), label=sym("C", "GS"), label_cls="s", side="left")
    r_g = sch.part("resistor", (10, 14), "left", label=sym("R", "G"), label_cls="s")
    driver = sch.box(0.5, 12.5, 6, 3, [T("driver", "驱动")])
    sch.wire(source.pin("p"), (0, 0), loop.pin("a"))
    sch.wire(loop.pin("b"), (30, 0), load.pin("n"))
    sch.wire(source.pin("n"), (0, 18), (20, 18), fet.pin("s"))
    sch.wire((20, 0), upper.pin("k"))
    sch.wire(upper.pin("k"), c_oss.pin("a"))
    sch.wire(upper.pin("a"), c_oss.pin("b"))
    sch.wire(upper.pin("a"), fet.pin("d"))
    sch.wire(load.pin("p"), (30, 8), sch.node((20, 8), "s1"), cls="s1")
    sch.wire(fet.pin("d"), c_ds.pin("a"))
    sch.wire(fet.pin("s"), c_ds.pin("b"))
    sch.wire(fet.pin("g"), c_gs.pin("a"))
    sch.wire((15, 14), (15, 9))
    sch.wire(c_gd.pin("b"), (20, 9))
    sch.wire((6.5, 14), r_g.pin("a"))
    sch.wire(r_g.pin("b"), (15, 14))
    sch.wire((3.5, 15.5), (3.5, 18))
    sch.draw()
    return fig


def fig_locus() -> Figure:
    on, off = dev.simulate("on"), dev.simulate("off")
    fig = Figure(246, T("Each edge crosses the plane far from the axes", "每个边沿都远离坐标轴穿过平面"),
                 T("Drain current in amperes against drain voltage in volts during turn-on and turn-off", "开通与关断过程中的漏极电流（安）与漏极电压（伏）"),
                 T("The path of drain current against drain voltage. At turn-on the current rises to the load current while the voltage "
                   "is still above 700 V, and peaks at 39 A as the voltage starts to fall. At turn-off the voltage rises first, to a "
                   "peak of 855 V, and the current falls along the way, so this path stays lower.",
                   "漏极电流相对漏极电压的轨迹。开通时，电流升到负载电流时电压仍在 700 V 以上，电压开始下降时电流达到 39 A 的峰值；关断时电压先上升，峰值 855 V，电流在此过程中下降，因此轨迹较低。"))
    plot = Plot(fig, 40, 8, 360, 192, (0.0, 900.0), (-5.0, 44.0))
    plot.grid([0, 10, 20, 30, 40], ["0", "10", "20", "30", "40 A"])
    plot.curve(list(zip(on.v_ds, on.i_drain)), "s1 thick")
    plot.curve(list(zip(off.v_ds, off.i_drain)), "s2 thick")
    plot.marker(I_L * M.r_on(), I_L, "inkf")
    plot.marker(V_DC, 0.0, "inkf")
    plot.xticks([0, 200, 400, 600, 800], ["0", "200", "400", "600", "800 V"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("turn-on", "开通")), ("line", "s2", T("turn-off", "关断")),
                ("dot", "inkf", T("the on state and the off state", "导通状态与关断状态"))])
    note_model(fig)
    return fig


def fig_turn_off() -> Figure:
    off = dev.simulate("off")
    t_end = 80e-9
    fig = Figure(240, T("Turn-off: the capacitances take part of the current, so the channel loses less", "关断：电容分走一部分电流，沟道的损耗因此变小"),
                 T("Currents in amperes and drain voltage in volts against time in nanoseconds", "电流（安）和漏极电压（伏）随时间（纳秒）的变化"),
                 T("Two plots of a turn-off at 800 V and 22.7 A. While the drain voltage rises, the current at the drain terminal falls "
                   "slowly, because the capacitance of the upper position takes part of the load current. The current in the channel "
                   "is lower still: the difference charges the device's own output capacitance. The voltage overshoots to 855 V and rings.",
                   "800 V、22.7 A 下一次关断的两幅图。漏极电压上升期间，漏极端子电流缓慢下降，因为上管位置的电容分走了一部分负载电流；沟道电流更低，"
                   "两者之差在给器件自身的输出电容充电。电压过冲到 855 V 并伴有振荡。"))
    x, w = 56.0, 340.0
    top = Plot(fig, x, 12.0, w, 84.0, (0.0, ns(t_end)), (-3.0, 27.0))
    top.grid([0, 10, 20], ["0", "10", "20 A"])
    top.curve(window(off, t_end, off.i_drain), "s2 thick")
    top.curve(window(off, t_end, off.i_channel), "s2 thick dash")
    bottom = Plot(fig, x, 120.0, w, 84.0, (0.0, ns(t_end)), (-60.0, 920.0))
    bottom.grid([0, 400, 800], ["0", "400", "800 V"])
    bottom.curve(window(off, t_end, off.v_ds), "s3 thick")
    bottom.xticks([0, 20, 40, 60, 80], ["0", "20", "40", "60", "80 ns"])
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s2", T("current at the drain terminal", "漏极端子电流")), ("dash", "s2", T("current in the channel", "沟道电流")),
                ("line", "s3", sym("v", "DS"))])
    note_model(fig)
    return fig


def fig_energies() -> Figure:
    estimate = dev.switching_estimate()
    on, off = dev.simulate("on").metrics, dev.simulate("off").metrics
    fig = Figure(240, T("The textbook estimate is a quarter too high at turn-on and three times too high at turn-off", "教科书式估算在开通时偏高约四分之一，在关断时是模型结果的三倍"),
                 T("Energy lost in the channel per event, in microjoules", "每次开关动作中沟道损耗的能量（μJ）"),
                 T("Bars of switching energy. Turn-on: the estimate is 418 microjoules of overlap plus 130 for the output capacitances, "
                   "548 in total; the circuit model gives 441. Turn-off: the estimate is 388, the circuit model 129.",
                   "开关能量柱状图。开通：估算为重叠损耗 418 μJ 加输出电容的 130 μJ，共 548 μJ；电路模型为 441 μJ。关断：估算为 388 μJ，电路模型为 129 μJ。"))
    plot = Plot(fig, 40, 8, 380, 180, (0.0, 4.0), (0.0, 620.0))
    plot.grid([200, 400, 600], ["200", "400", "600"], zero=False)
    plot.xaxis()
    width = 46.0
    overlap, capacitive = 1e6 * estimate["e_on_overlap"], 1e6 * estimate["e_on_capacitive"]
    plot.bar(0.6, overlap + capacitive, width, "t2")
    plot.bar(0.6, overlap, width, "secf")
    plot.bar(1.4, 1e6 * on["e_channel"], width, "s1f")
    plot.bar(2.6, 1e6 * estimate["e_off_overlap"], width, "secf")
    plot.bar(3.4, 1e6 * off["e_channel"], width, "s1f")
    for xv, value in ((0.6, overlap + capacitive), (1.4, 1e6 * on["e_channel"]), (2.6, 1e6 * estimate["e_off_overlap"]), (3.4, 1e6 * off["e_channel"])):
        plot.label(xv, value, f"{value:.0f}", "middle", dy=-units(4))
    plot.xticks([1.0, 3.0], [T("turn-on", "开通"), T("turn-off", "关断")])
    fig.cursor = size("small") * 0.8
    fig.legend([("box", "secf", T("estimate: straight-line overlap", "估算：直线近似的重叠损耗")), ("box", "t2 s2", T("estimate: output capacitances", "估算：输出电容部分")),
                ("box", "s1f", T("circuit model", "电路模型"))])
    note_model(fig)
    return fig


def fig_energy_vs_current() -> Figure:
    currents = [0.02, 2.5, 5.0, 10.0, 15.0, I_L, 30.0, 40.0]
    energies = [1e3 * dev.switching_summary(M, V_DC, i)["e_total"] for i in currents]
    igbt = lambda i: 1e3 * sum(dev.IGBT.switching_energy(V_DC, i))
    fig = Figure(246, T("The MOSFET loses 0.13 mJ even at no current; the IGBT loses five times more at full current", "MOSFET 在零电流时也损耗 0.13 mJ；满电流时 IGBT 的损耗约为它的五倍"),
                 T("Switching energy per period (turn-on plus turn-off) in millijoules against load current, at 800 V", "800 V 下每个开关周期的开关能量（开通加关断，mJ）与负载电流"),
                 T("Switching energy per period against load current. The MOSFET curve starts at 0.13 millijoules at zero current, which "
                   "is the charge of the output capacitances times the voltage, and reaches 0.57 at 22.7 A. The IGBT line starts at "
                   "zero and reaches 3.0 millijoules at 22.7 A.",
                   "每周期开关能量随负载电流的变化。MOSFET 曲线在零电流处为 0.13 mJ（输出电容电荷乘以电压），22.7 A 时为 0.57 mJ；IGBT 的直线从零出发，22.7 A 时为 3.0 mJ。"))
    plot = Plot(fig, 40, 8, 350, 192, (0.0, 40.0), (0.0, 5.6))
    plot.grid([1, 2, 3, 4, 5], ["1", "2", "3", "4", "5"], zero=False)
    plot.xaxis()
    fig.line(plot.px(I_L), plot.y, plot.px(I_L), plot.y + plot.h, "sec dash")
    plot.curve([(0, 0), (40, igbt(40))], "s2 thick")
    plot.curve(list(zip(currents, energies)), "s1 thick")
    plot.marker(0.0, energies[0], "s1f")
    plot.marker(I_L, energies[currents.index(I_L)], "s1f")
    plot.marker(I_L, igbt(I_L), "s2f")
    plot.xticks([0, 10, I_L, 30, 40], ["0", "10", f"{I_L:.1f}", "30", "40 A"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("MOSFET, circuit model", "MOSFET，电路模型")), ("line", "s2", T("IGBT, reference energies scaled", "IGBT，由参考能量按比例换算")),
                ("dot", "s1f", T("at zero current: ", "零电流时：") + sym("Q", "oss") + sym("V", "dc", f" = {energies[0]:.2f} mJ"))])
    note_model(fig)
    return fig


# ----------------------------------------------------------------------------- lesson 4

def fig_gate_loop() -> Figure:
    result = sizing_lab.analyse()
    power, peak = result["drive_power"]["power"]["value"], result["peak_current"]["peak_gate_current"]["value"]
    fig = Figure(196, T("A gate driver moves charge: into the gate to turn on, out of it to turn off", "栅极驱动就是搬运电荷：开通时送入栅极，关断时抽出"),
                 T("The gate loop with separate resistors for turn-on and turn-off", "开通与关断各用一个电阻的栅极回路"),
                 T("A circuit diagram. A driver switches its output between plus 18 V and minus 4 V. The output reaches the gate through "
                   "two branches: a turn-on resistor in series with a diode, and a turn-off resistor in series with a diode in the other "
                   "direction. Inside the device are the internal gate resistance and the gate capacitances. For the example the "
                   "charge is 78 nanocoulombs, the peak current 1.8 A and the drive power 17 milliwatts.",
                   "电路图。驱动器的输出在 +18 V 与 −4 V 之间切换，经两条支路到达栅极：开通电阻串一个二极管，关断电阻串一个反向的二极管。"
                   "器件内部有内部栅极电阻和栅极电容。本例中栅极电荷 78 nC，峰值电流 1.8 A，驱动功率 17 mW。"))
    sch = Schematic(fig, y=34.0)
    driver = sch.box(0, 2, 7, 6, [T("driver", "驱动器"), f"+{M.v_gs_on:.0f} V", f"{MINUS}{abs(M.v_gs_off):.0f} V"])
    d_on = sch.part("diode", (12, 2), "right", cls="s1")
    r_on = sch.part("resistor", (18, 2), "left", cls="s1", label=sym("R", "on"), label_cls="s")
    r_off = sch.part("resistor", (12, 8), "left", cls="s2", label=sym("R", "off"), label_cls="s", side="below")
    d_off = sch.part("diode", (18, 8), "left", cls="s2")
    r_int = sch.part("resistor", (25, 5), "left", label=sym("R", "G,int"), label_cls="s")
    fet = sch.part("mosfet", (34, 4))
    c_gd = sch.part("capacitor", (31.5, 0), "left", label=sym("C", "GD"), label_cls="s")
    c_gs = sch.part("capacitor", (29, 8), label=sym("C", "GS"), label_cls="s", side="left")
    sch.wire((7, 5), (9, 5))
    sch.wire((9, 5), (9, 2), d_on.pin("a"), cls="s1")
    sch.wire(d_on.pin("k"), r_on.pin("a"), cls="s1")
    sch.wire(r_on.pin("b"), (21, 2), (21, 5), cls="s1")
    sch.wire((9, 5), (9, 8), r_off.pin("a"), cls="s2")
    sch.wire(r_off.pin("b"), d_off.pin("k"), cls="s2")
    sch.wire(d_off.pin("a"), (21, 8), (21, 5), cls="s2")
    sch.wire((21, 5), r_int.pin("a"))
    sch.wire(r_int.pin("b"), fet.pin("g"))
    sch.wire((29, 5), (29, 0), c_gd.pin("a"))
    sch.wire(c_gd.pin("b"), (34, 0), fet.pin("d"))
    sch.wire((29, 5), c_gs.pin("a"))
    sch.wire(c_gs.pin("b"), (34, 10), fet.pin("s"))
    sch.wire((34, 0), sch.terminal((39, 0), "D"))
    sch.wire((34, 10), sch.terminal((39, 10), "S"))
    sch.frame(21.5, -2, 37, 12, T("inside the device", "器件内部"))
    sch.draw()
    fig.cursor = size("small") * 0.6
    fig.legend([("line", "s1", T("turn-on path", "开通路径")), ("line", "s2", T("turn-off path", "关断路径"))])
    fig.note(T(f"Example: gate charge {result['drive_power']['gate_charge']['value'] * 1e9:.0f} nC, peak current {peak:.1f} A with 10 \u03a9, drive power {power * 1e3:.0f} mW at 10 kHz.",
               f"本例：栅极电荷 {result['drive_power']['gate_charge']['value'] * 1e9:.0f} nC；10 \u03a9 时峰值电流 {peak:.1f} A；10 kHz 时驱动功率 {power * 1e3:.0f} mW。"))
    return fig


def fig_drive_power() -> Figure:
    charge = dev.gate_charge()["q_g"]
    swing = M.v_gs_on - M.v_gs_off
    power = lambda f: charge * swing * f * 1e3
    fig = Figure(240, T("Drive power is charge times voltage swing times frequency", "驱动功率等于电荷乘电压摆幅再乘频率"),
                 T("Gate-drive power in milliwatts against switching frequency; logarithmic axes", "栅极驱动功率（毫瓦）与开关频率；对数坐标"),
                 T("A straight line on logarithmic axes: the gate-drive power rises in proportion to the switching frequency, from 17 "
                   "milliwatts at 10 kHz to 171 milliwatts at 100 kHz.",
                   "对数坐标上的一条直线：栅极驱动功率与开关频率成正比，从 10 kHz 的 17 mW 上升到 100 kHz 的 171 mW。"))
    plot = Plot(fig, 66, 8, 326, 190, (3.0, 6.0), (0.0, 3.5))
    for k, label in zip((0, 1, 2, 3), ("", "10 mW", "0.1 W", "1 W")):
        fig.line(plot.x, plot.py(k), plot.x + plot.w, plot.py(k), "grid thin")
        fig.text(plot.x - units(6), plot.py(k) + size("small") * 0.35, label, "s secf num", "end")
    plot.curve([(3.0, math.log10(power(1e3))), (6.0, math.log10(power(1e6)))], "s1 thick")
    for f in (10e3, 100e3):
        plot.marker(math.log10(f), math.log10(power(f)), "s1f")
        plot.label(math.log10(f), math.log10(power(f)), f"{power(f):.0f} mW", dx=units(9), dy=size("small") * 0.9)
    plot.xticks([3, 4, 5, 6], ["1 kHz", "10 kHz", "100 kHz", "1 MHz"])
    fig.cursor = size("small") * 0.8
    fig.note(T(f"Gate charge {charge * 1e9:.0f} nC, gate swing {swing:.0f} V. The gate resistance does not appear.", f"栅极电荷 {charge * 1e9:.0f} nC，栅压摆幅 {swing:.0f} V。公式中没有栅极电阻。"))
    return fig


def gate_current_row(r_g: float) -> dict:
    return row_at(lab("sizing")["peak_current"]["against_gate_resistance"], "external_gate_resistance", r_g)


def fig_gate_current(r_g: float = dev.R_G_EXT) -> Figure:
    """The gate current of a turn-on with the external gate resistance `r_g`; one frame of the interactive figure."""
    row = gate_current_row(r_g)
    swing = v(lab("sizing")["drive_power"]["gate_voltage_swing"])
    total, peak, during = v(row["total_gate_resistance"]), v(row["peak_gate_current"]), v(row["gate_current_while_voltage_falls_from_model"])
    t2, t3 = v(row["voltage_starts_to_fall_after"]), v(row["voltage_fallen_to_5_percent_after"])
    t_end = 150e-9   # holds the slowest step
    on = turn_on_event(r_g, t_end)
    fig = Figure(236, T("The resistance sets the peak current; the plateau current sets the voltage slope", "电阻决定峰值电流；平台处的电流决定电压变化率"),
                 T(f"Gate current in amperes against time in nanoseconds during turn-on, with {r_g:g} \u03a9 external resistance", f"开通过程中的栅极电流（安）随时间（纳秒）的变化，外部电阻 {r_g:g} \u03a9"),
                 T(f"The gate current during a turn-on. It jumps to {peak:.2f} A, which is the {swing:.0f} V swing divided by {total:g} ohms, and decays as the "
                   f"gate charges. While the drain voltage falls it stays near {during:.1f} A, then decays to zero.",
                   f"一次开通过程中的栅极电流。它先跳到 {peak:.2f} A（{swing:.0f} V 摆幅除以 {total:g} \u03a9），随栅极充电而衰减；漏极电压下降期间保持在约 {during:.1f} A，之后衰减到零。"), fixed=True)
    plot = Plot(fig, 50, 8, 340, 186, (0.0, ns(t_end)), (-0.15, 3.4))
    plot.band(ns(t2), ns(t3))
    plot.grid([0, 1.0, 2.0, 3.0], ["0", "1", "2", "3 A"])
    plot.curve(thin(window(on, t_end, on.i_gate)), "s1 thick")
    plot.marker(0.0, peak, "s1f")
    plot.label(0.0, peak, f"{peak:.2f} A", dx=units(9), dy=-size("small") * 0.45)   # above the curve, which falls from here
    plot.xticks([0, 50, 100, 150], ["0", "50", "100", "150 ns"])
    fitted(fig)
    fig.cursor = size("small") * 0.8

    def below(figure: Figure, r: float) -> None:
        other = gate_current_row(r)
        figure.legend([("box", "accent", T(f"the drain voltage falls: gate current about {v(other['gate_current_while_voltage_falls_from_model']):.2f} A",
                                           f"漏极电压下降的时段：栅极电流约 {v(other['gate_current_while_voltage_falls_from_model']):.2f} A"))])
        figure.note(T(f"Peak: {swing:.0f} V across {v(other['total_gate_resistance']):g} \u03a9 in total, {r:g} \u03a9 of it outside the device, "
                      f"is {v(other['peak_gate_current']):.2f} A.",
                      f"峰值：{swing:.0f} V 加在总共 {v(other['total_gate_resistance']):g} \u03a9 上（其中 {r:g} \u03a9 在器件外部），即 {v(other['peak_gate_current']):.2f} A。"))
        note_model(figure)

    level(fig, below, sizing_lab.GATE_CURRENT_STEPS, r_g)
    return fig


def gate_current_step(r_g: float) -> dict:
    row = gate_current_row(r_g)
    total, peak, during = v(row["total_gate_resistance"]), v(row["peak_gate_current"]), v(row["gate_current_while_voltage_falls_from_model"])
    t2, t3 = ns(v(row["voltage_starts_to_fall_after"])), ns(v(row["voltage_fallen_to_5_percent_after"]))
    return {
        "number": r_g,
        "value": both(lambda: f"{r_g:g} \u03a9"),
        "alt": both(lambda: T(f"Gate current of a turn-on with {r_g:g} ohms outside the device, {total:g} ohms in total: it jumps to {peak:.2f} A, "
                              f"decays, and stays near {during:.2f} A while the drain voltage falls, from {t2:.0f} to {t3:.0f} nanoseconds.",
                              f"器件外部电阻 {r_g:g} \u03a9、总电阻 {total:g} \u03a9 时一次开通的栅极电流：先跳到 {peak:.2f} A，随后衰减；"
                              f"在 {t2:.0f} ns 到 {t3:.0f} ns 漏极电压下降期间保持在约 {during:.2f} A。")),
        "readouts": [
            {"label": both(lambda: T("Total gate resistance", "栅极总电阻")), "value": both(lambda: f"{total:g} \u03a9")},
            {"label": both(lambda: T("Peak gate current", "栅极电流峰值")), "value": both(lambda: f"{peak:.2f} A")},
            {"label": both(lambda: T("While the voltage falls", "电压下降期间")), "value": both(lambda: f"{during:.2f} A")},
        ],
    }


SWEEP_POINTS = [round(2.0 * (47.0 / 2.0) ** (k / 12.0), 2) for k in range(13)]   # thirteen values, evenly spaced on a logarithmic axis


def sweep_rows() -> list[dict]:
    """The sweep of the sizing lab on a denser row of gate resistances, for smooth curves."""
    return [sizing_lab.row(r, V_DC, I_L, 25.0, dev.L_LOOP) for r in SWEEP_POINTS]


def log_r(value: float) -> float:
    return math.log10(value)


R_TICKS = ([log_r(v) for v in (2, 5, 10, 20, 47)], ["2", "5", "10", "20", "47 \u03a9"])


def fig_slope_vs_rg() -> Figure:
    result = sizing_lab.analyse()
    rows, sizing = sweep_rows(), result["sizing"]
    r_on, r_off = sizing["turn_on_resistance"]["value"], sizing["turn_off_resistance"]["value"]
    fig = Figure(240, T("More gate resistance, slower edges: 20 V/ns needs about 17 \u03a9", "栅极电阻越大，边沿越慢：20 V/ns 需要约 17 \u03a9"),
                 T("Voltage slope in volts per nanosecond against external gate resistance (logarithmic)", "电压变化率（V/ns）与外部栅极电阻（对数坐标）"),
                 T("The slope of the drain voltage against external gate resistance from 2 to 47 ohms, for turn-on and turn-off. Both fall "
                   "from about 60 volts per nanosecond at 2 ohms to about 8 at 47 ohms. A slope of 20 volts per nanosecond is met with "
                   "17.3 ohms at turn-on and 17.7 ohms at turn-off.",
                   "漏极电压变化率随外部栅极电阻（2～47 \u03a9）的变化，分开通与关断两条曲线。两者都从 2 \u03a9 时的约 60 V/ns 降到 47 \u03a9 时的约 8 V/ns。"
                   "要得到 20 V/ns，开通需 17.3 \u03a9，关断需 17.7 \u03a9。"))
    plot = Plot(fig, 40, 8, 350, 190, (log_r(1.7), log_r(55.0)), (0.0, 66.0))
    plot.grid([20, 40, 60], ["20", "40", "60"], zero=False)
    plot.xaxis()
    plot.reference(20.0, T("wanted: 20 V/ns", "要求：20 V/ns"))
    plot.curve([(log_r(r["r_g"]), r["dv_dt_on"] / 1e9) for r in rows], "s1 thick")
    plot.curve([(log_r(r["r_g"]), r["dv_dt_off"] / 1e9) for r in rows], "s2 thick")
    plot.marker(log_r(r_on), 20.0, "s1f")
    plot.marker(log_r(r_off), 20.0, "s2f")
    plot.xticks(*R_TICKS)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("turn-on", "开通")), ("line", "s2", T("turn-off", "关断"))])
    note_model(fig, "Below about 9 \u03a9 the turn-on curve reads low: the voltage dip of the fast current rise crosses the 90 % level early.",
               "约 9 \u03a9 以下开通曲线读数偏低：电流快速上升造成的电压跌落提前越过了 90% 电平。")
    return fig


def fig_energy_vs_rg() -> Figure:
    rows = sweep_rows()
    fig = Figure(240, T("Slower edges cost switching energy", "边沿越慢，开关能量越大"),
                 T("Switching energy in millijoules against external gate resistance (logarithmic), at 800 V and 22.7 A", "开关能量（mJ）与外部栅极电阻（对数坐标），条件为 800 V、22.7 A"),
                 T("Turn-on energy, turn-off energy and their sum against external gate resistance. The sum rises from 0.24 millijoules "
                   "at 2 ohms through 0.57 at 10 ohms to 2.1 at 47 ohms. At low resistance nearly all of it is turn-on energy.",
                   "开通能量、关断能量及其总和随外部栅极电阻的变化。总和从 2 \u03a9 的 0.24 mJ 经 10 \u03a9 的 0.57 mJ 上升到 47 \u03a9 的 2.1 mJ。电阻小时几乎全是开通能量。"))
    plot = Plot(fig, 40, 8, 340, 190, (log_r(1.7), log_r(55.0)), (0.0, 2.3))
    plot.grid([0.5, 1.0, 1.5, 2.0], ["0.5", "1.0", "1.5", "2.0"], zero=False)
    plot.xaxis()
    xs = [log_r(r["r_g"]) for r in rows]
    for key, cls, name in (("sum", "s1 thick", T("sum", "合计")), ("e_on", "s2 thick", T("on", "开通")), ("e_off", "s3 thick", T("off", "关断"))):
        values = [1e3 * (r["e_on"] + r["e_off"] if key == "sum" else r[key]) for r in rows]
        plot.curve(list(zip(xs, values)), cls)
        plot.label(xs[-1], values[-1], name, dx=units(8), dy=size("small") * 0.35)
    plot.xticks(*R_TICKS)
    fig.cursor = size("small") * 0.8
    note_model(fig)
    return fig


def fig_overshoot() -> Figure:
    sizing = sizing_lab.analyse()["sizing"]
    r_slow = sizing["turn_off_resistance"]["value"]
    fast, slow = dev.simulate("off", r_g_ext=5.0), dev.simulate("off", r_g_ext=r_slow)
    t_end = 110e-9
    fig = Figure(240, T("The loop inductance adds an overshoot to every turn-off", "回路电感给每次关断都叠加一个过冲"),
                 T("Drain voltage in volts against time in nanoseconds at turn-off, for two gate resistances", "两种栅极电阻下，关断时的漏极电压（伏）随时间（纳秒）的变化"),
                 T("The drain voltage at turn-off for 5 ohms and for 17.7 ohms of external gate resistance. With 5 ohms it rises earlier "
                   "and peaks at 862 V; with 17.7 ohms it peaks at 842 V. Both stay below the design limit of 960 V.",
                   "外部栅极电阻为 5 \u03a9 和 17.7 \u03a9 时关断过程的漏极电压。5 \u03a9 时上升更早，峰值 862 V；17.7 \u03a9 时峰值 842 V。两者都低于 960 V 的设计上限。"))
    plot = Plot(fig, 46, 8, 340, 190, (0.0, ns(t_end)), (0.0, 1040.0))
    plot.grid([200, 400, 600, 800], ["200", "400", "600", "800"], zero=False)
    plot.xaxis()
    plot.reference(0.8 * M.v_rated, T("design limit 960 V", "设计上限 960 V"))
    plot.curve(window(fast, t_end, fast.v_ds), "s1 thick")
    plot.curve(window(slow, t_end, slow.v_ds), "s2 thick")
    plot.xticks([0, 50, 100], ["0", "50", "100 ns"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"5 \u03a9: peak {fast.metrics['v_ds_peak']:.0f} V", f"5 \u03a9：峰值 {fast.metrics['v_ds_peak']:.0f} V")),
                ("line", "s2", T(f"{r_slow:.1f} \u03a9: peak {slow.metrics['v_ds_peak']:.0f} V", f"{r_slow:.1f} \u03a9：峰值 {slow.metrics['v_ds_peak']:.0f} V"))])
    note_model(fig, "Loop inductance 20 nH and 0.1 \u03a9 in the loop, both assumed; real ringing decays faster.", "回路电感 20 nH、回路电阻 0.1 \u03a9，均为假设；实际振铃衰减得更快。")
    return fig


# ----------------------------------------------------------------------------- lesson 5

def square(period: float, duty: float, periods: float, high: float, low: float, start_high: bool = False) -> list[tuple[float, float]]:
    """A rectangular wave as steps: (time, value from that time on)."""
    points, t = [], 0.0
    first, second = (high, low) if start_high else (low, high)
    while t < periods * period - 1e-12:
        points.append((t, first))
        points.append((t + (duty if start_high else 1.0 - duty) * period, second))
        t += period
    return [p for p in points if p[0] <= periods * period] + [(periods * period, points[-1][1])]


def fig_floating_reference() -> Figure:
    fig = Figure(232, T("The upper gate is driven against a node that jumps by 800 V", "上管栅极的参考点是一个跳变 800 V 的节点"),
                 T("Two switching periods: the switch node against the negative rail, and the upper gate against the switch node", "两个开关周期：开关节点相对负母线的电压，以及上管栅极相对开关节点的电压"),
                 T("Two rectangular traces over two switching periods. The switch node jumps between 0 V and 800 V. The gate voltage of "
                   "the upper switch, measured against that node, only moves between minus 4 V and plus 18 V; its driver and supply "
                   "therefore ride on the 800 V jumps.",
                   "两个开关周期内的两条矩形波形。开关节点在 0 V 与 800 V 之间跳变；上管栅极电压以该节点为参考，只在 −4 V 与 +18 V 之间变化，因此它的驱动器和电源都随着 800 V 的跳变一起浮动。"))
    x, w = 52.0, 340.0
    top = Plot(fig, x, 12.0, w, 78.0, (0.0, 2.0), (-80.0, 900.0))
    top.grid([0, 800], ["0", "800 V"])
    top.steps(square(1.0, 0.6, 2.0, 800.0, 0.0), "s1 thick")
    top.end(0.0, sym("v", "sw"))
    bottom = Plot(fig, x, 116.0, w, 78.0, (0.0, 2.0), (-8.0, 22.0))
    bottom.grid([-4, 0, 18], [f"{MINUS}4", "", "18 V"])
    bottom.steps(square(1.0, 0.6, 2.0, 18.0, -4.0), "s2 thick")
    bottom.end(-4.0, sym("v", "GS"))
    bottom.xticks([0, 1, 2], ["0", sym("T", "sw"), sym("2T", "sw")])
    return fig


def fig_bootstrap_circuit() -> Figure:
    fig = Figure(232, T("Bootstrap: the capacitor is recharged whenever the lower switch is on", "自举：只要下管导通，电容就得到补充"),
                 T("High-side supply from the low-side supply through a diode", "上管驱动电源由下管侧电源经二极管提供"),
                 T("A circuit diagram of one leg. A low-side supply of 18 V charges the bootstrap capacitor through a resistor and a "
                   "diode. The capacitor sits between the supply pin of the upper driver and the switch node. While the lower switch is "
                   "on, the switch node is at the negative rail and the capacitor charges; while the upper switch is on, the node is "
                   "at 800 V, the diode blocks and the capacitor alone feeds the driver.",
                   "一个桥臂的电路图。下管侧的 18 V 电源经电阻和二极管给自举电容充电。电容接在上管驱动器的电源引脚与开关节点之间。"
                   "下管导通时开关节点位于负母线，电容充电；上管导通时节点为 800 V，二极管反向截止，驱动器只靠电容供电。"))
    sch = Schematic(fig, y=16.0)
    upper, lower, _ = sch.leg(30, 1, "mosfet", gap=6)
    sch.wire(upper.pin("d"), (30, 0), sch.terminal((33, 0), "+800 V"))
    sch.wire(lower.pin("s"), (30, 16), sch.terminal((33, 16), "0 V"))
    sch.node((30, 8))
    high = sch.box(18, 2, 7, 4, [T("driver", "驱动器")])
    low = sch.box(18, 11.5, 7, 4, [T("driver", "驱动器")])
    sch.wire((25, 4), upper.pin("g"))
    sch.wire((25, 14), lower.pin("g"))
    boot = sch.part("capacitor", (16, 4), cls="s1", label=sym("C", "boot"), label_cls="s", side="left")
    supply = sch.part("source_dc", (1, 12), label="18 V", label_cls="s")
    series = sch.part("resistor", (5, 0), "left", cls="s1")
    blocking = sch.part("diode", (11, 0), "right", cls="s1")
    sch.wire(supply.pin("p"), (1, 0), series.pin("a"), cls="s1")
    sch.wire(series.pin("b"), blocking.pin("a"), cls="s1")
    sch.wire(blocking.pin("k"), (16, 0), boot.pin("a"), cls="s1")
    sch.wire((16, 0), (22.5, 0), (22.5, 2))
    sch.wire(boot.pin("b"), (16, 8), (30, 8), cls="s1")
    sch.wire((22.5, 6), (22.5, 8))
    sch.wire(supply.pin("p"), (22.5, 10), (22.5, 11.5))
    sch.wire((22.5, 15.5), (22.5, 16))
    sch.wire(supply.pin("n"), (1, 16), (30, 16))
    sch.draw()
    fig.cursor = size("small") * 0.6
    fig.legend([("line", "s1", T("charging path while the lower switch is on", "下管导通时的充电路径")), ("dot", "s2f", T("switch node", "开关节点"))])
    return fig


def bootstrap_rows() -> list[dict]:
    return lab("high_side")["bootstrap"]["ordinary_pwm"]["against_on_time"]


BOOTSTRAP_SHARES = tuple(v(row["upper_switch_on_share"]) for row in bootstrap_rows())
BOOTSTRAP_DEFAULT = v(lab("high_side")["bootstrap"]["ordinary_pwm"]["largest_duty_cycle_of_upper_switch"])   # three time constants are left


def fig_bootstrap_voltage(share: float = BOOTSTRAP_DEFAULT) -> Figure:
    """The bootstrap voltage with the upper switch on for `share` of the period; one frame of the interactive figure."""
    result = lab("high_side")
    boot, row = result["bootstrap"], row_at(bootstrap_rows(), "upper_switch_on_share", share)
    v0, c = v(boot["bootstrap_voltage"]), v(boot["ordinary_pwm"]["chosen_capacitance"])
    q_gate, period = v(boot["gate_charge_0V_to_bootstrap_voltage"]), v(boot["ordinary_pwm"]["on_time"])
    quiescent, on_time = v(result["inputs"]["driver_quiescent_current"]), v(row["on_time"])
    us = lambda value: value * 1e6
    fig = Figure(236, T("Between two recharges the capacitor loses the gate charge and feeds the driver", "两次补充之间，电容要付出栅极电荷并给驱动器供电"),
                 T(f"Bootstrap voltage in volts over three switching periods, with {c * 1e6:.2f} \u03bcF and the upper switch on for {100 * share:.0f} % of the period",
                   f"三个开关周期内的自举电压（伏），电容 {c * 1e6:.2f} \u03bcF，上管在 {100 * share:.0f}% 的周期内导通"),
                 T(f"The bootstrap voltage over three switching periods that begin at {v0:.1f} V. At each turn-on of the upper switch it steps down by "
                   f"{v(row['step_at_turn_on']):.2f} V, the gate charge divided by the capacitance, then falls slowly as the driver draws its quiescent "
                   f"current, and recharges for {us(v(row['recharge_time'])):.0f} microseconds while the lower switch is on. Its lowest value is "
                   f"{v(row['lowest_voltage_in_three_periods']):.2f} V; after the third recharge it is at {v(row['voltage_after_three_periods']):.2f} V.",
                   f"三个开关周期内的自举电压，起始值 {v0:.1f} V。上管每次开通时电压下跳 {v(row['step_at_turn_on']):.2f} V（栅极电荷除以电容），随后因驱动器的静态电流而缓慢下降，"
                   f"下管导通时补充电荷 {us(v(row['recharge_time'])):.0f} \u03bcs。最低值为 {v(row['lowest_voltage_in_three_periods']):.2f} V；"
                   f"第三次补充之后为 {v(row['voltage_after_three_periods']):.2f} V。"), fixed=True)
    plot = Plot(fig, 60, 8, 332, 184, (0.0, us(3 * period)), (16.65, 17.3))
    plot.grid([16.7, 16.8, 16.9, 17.0, 17.1, 17.2], ["16.7", "16.8", "16.9", "17.0", "17.1", "17.2 V"], zero=False)
    for k in range(high_side_lab.TRACE_PERIODS):
        plot.band(us(k * period + on_time), us((k + 1) * period))
    plot.curve([(us(a), b) for a, b in high_side_lab.bootstrap_trace(share, period, v0, q_gate, quiescent, c)], "s1 thick")
    plot.xticks([0, us(period), us(2 * period), us(3 * period)], ["0", "100", "199", "299 \u03bcs"])
    fitted(fig)
    fig.cursor = size("small") * 0.8

    def below(figure: Figure, other: float) -> None:
        r = row_at(bootstrap_rows(), "upper_switch_on_share", other)
        figure.legend([("box", "accent", T(f"lower switch on: recharge for {us(v(r['recharge_time'])):.1f} \u03bcs", f"下管导通：补充电荷 {us(v(r['recharge_time'])):.1f} \u03bcs"))])
        figure.note(T(f"Lowest voltage {v(r['lowest_voltage_in_three_periods']):.2f} V; after the third recharge {v(r['voltage_after_three_periods']):.2f} V.",
                      f"最低电压 {v(r['lowest_voltage_in_three_periods']):.2f} V；第三次补充之后 {v(r['voltage_after_three_periods']):.2f} V。"))
        figure.note(T("Driver supply 18 V, diode drop 0.8 V, quiescent current 1 mA: assumed values.", "驱动电源 18 V、二极管压降 0.8 V、静态电流 1 mA，均为假设值。"))

    level(fig, below, BOOTSTRAP_SHARES, share)
    return fig


def bootstrap_step(share: float) -> dict:
    row = row_at(bootstrap_rows(), "upper_switch_on_share", share)
    recharge, lowest, after = 1e6 * v(row["recharge_time"]), v(row["lowest_voltage_in_three_periods"]), v(row["voltage_after_three_periods"])
    constants = v(row["recharge_time_in_time_constants"])
    return {
        "number": share,
        "value": both(lambda: f"{100 * share:.0f} %"),
        "alt": both(lambda: T(f"Upper switch on for {100 * share:.0f} percent of each period: the capacitor recharges for {recharge:.1f} microseconds, "
                              f"{constants:.1f} time constants. Over three periods the bootstrap voltage falls to {lowest:.2f} V at the lowest and is at "
                              f"{after:.2f} V after the third recharge.",
                              f"上管在每个周期的 {100 * share:.0f} % 内导通：电容补充电荷的时间为 {recharge:.1f} \u03bcs，即 {constants:.1f} 个时间常数。"
                              f"三个周期内自举电压最低降到 {lowest:.2f} V，第三次补充之后为 {after:.2f} V。")),
        "readouts": [
            {"label": both(lambda: T("Recharge time", "补充电荷的时间")), "value": both(lambda: f"{recharge:.1f} \u03bcs")},
            {"label": both(lambda: T("Lowest voltage", "最低电压")), "value": both(lambda: f"{lowest:.2f} V")},
            {"label": both(lambda: T("After the third recharge", "第三次补充之后")), "value": both(lambda: f"{after:.2f} V")},
        ],
    }


def fig_capacitance_vs_on_time() -> Figure:
    result = high_side_lab.analyse()
    boot = result["bootstrap"]
    q_gate, droop = boot["gate_charge_0V_to_bootstrap_voltage"]["value"], result["inputs"]["allowed_droop"]["value"]
    need = lambda t: (q_gate + 1e-3 * t) / droop * 1e6
    period, clamp = boot["ordinary_pwm"]["on_time"]["value"], boot["with_clamp"]["on_time"]["value"]
    fig = Figure(240, T("The longer the upper switch stays on, the larger the capacitor: bootstrap has an end", "上管连续导通越久，电容就得越大：自举是有尽头的"),
                 T("Smallest bootstrap capacitance in microfarads against the on-time without recharge; logarithmic axes; 0.5 V droop", "最小自举电容（μF）与不补充电荷的导通时间；对数坐标；允许跌落 0.5 V"),
                 T("The smallest bootstrap capacitance against the time the upper switch stays on without a recharge, on logarithmic "
                   "axes. One switching period of 100 microseconds needs 0.34 microfarads. A clamp of 3.3 milliseconds, one sixth of a "
                   "50 Hz period, needs 6.8 microfarads. A full 20 millisecond period needs 40 microfarads.",
                   "对数坐标上，最小自举电容随上管不补充电荷的连续导通时间的变化。一个开关周期（100 μs）需要 0.34 μF；3.3 ms 的钳位（50 Hz 周期的六分之一）需要 6.8 μF；整个 20 ms 周期需要 40 μF。"))
    plot = Plot(fig, 66, 8, 316, 190, (-4.3, -1.5), (-1.0, 2.0))
    for k, label in zip((-1, 0, 1, 2), ("", "1 \u03bcF", "10 \u03bcF", "100 \u03bcF")):
        fig.line(plot.x, plot.py(k), plot.x + plot.w, plot.py(k), "grid thin")
        fig.text(plot.x - units(6), plot.py(k) + size("small") * 0.35, label, "s secf num", "end")
    ts = [10.0 ** (-4.3 + 2.8 * k / 60.0) for k in range(61)]
    plot.curve([(math.log10(t), math.log10(need(t))) for t in ts], "s1 thick")
    for t, text in ((period, f"{need(period):.2f} \u03bcF"), (clamp, f"{need(clamp):.1f} \u03bcF"), (0.02, f"{need(0.02):.0f} \u03bcF")):
        plot.marker(math.log10(t), math.log10(need(t)), "s1f")
        plot.label(math.log10(t), math.log10(need(t)), text, dx=units(9), dy=size("small") * 1.0)
    plot.xticks([-4, -3, -2], ["100 \u03bcs", "1 ms", "10 ms"])
    fig.cursor = size("small") * 0.8
    fig.note(T("Quiescent current of the driver 1 mA, assumed.", "驱动器静态电流 1 mA（假设）。"))
    return fig


def fig_isolated_circuit() -> Figure:
    fig = Figure(214, T("An isolated driver has its own supply; what crosses the barrier is a small capacitance", "隔离驱动有自己的电源；跨过隔离栅的只是一个很小的电容"),
                 T("Signal and power cross an isolation barrier; the driver side rides on the switch node", "信号和电能都跨过隔离栅；驱动侧随开关节点浮动"),
                 T("A block diagram. On the left, at control potential, are the controller and the primary of an isolated supply. On "
                   "the right, referred to the switch node, are the supply output with plus 18 V and minus 4 V, and the driver that "
                   "feeds the gate. Between the two sides is the isolation barrier. Its stray capacitance carries a current "
                   "whenever the switch node jumps.",
                   "方框图。左侧处于控制电位，有控制器和隔离电源的原边；右侧以开关节点为参考，有输出 +18 V 和 −4 V 的电源副边，以及给栅极供电的驱动器。"
                   "两侧之间是隔离栅。每当开关节点跳变，隔离栅的寄生电容中就流过电流。"))
    sch = Schematic(fig, y=16.0)
    sch.band(15.5, -1, 18.5, 13)
    sch.box(0, 0, 12, 4, [T("supply", "隔离电源"), T("primary side", "原边")])
    sch.box(22, 0, 12, 4, [T("secondary side", "副边"), f"+{M.v_gs_on:.0f} V / {MINUS}{abs(M.v_gs_off):.0f} V"])
    sch.box(0, 8, 12, 4, [T("controller", "控制器"), "PWM"])
    sch.box(22, 8, 12, 4, [T("driver", "驱动器"), T("to the gate", "接栅极")])
    stray = sch.part("capacitor", (17, 6), "left", cls="s1")
    sch.wire((12, 2), (22, 2), cls="sec")
    sch.arrow((12, 10), (22, 10), cls="sec", thick=False)
    sch.wire((6, 4), (6, 8), cls="sec")
    sch.wire((28, 4), (28, 8), cls="sec")
    sch.wire((6, 6), stray.pin("a"), cls="s1")
    sch.wire(stray.pin("b"), (28, 6), cls="s1")
    sch.label((6, 12), T("control potential", "控制电位"), "below", "s secf")
    sch.label((28, 12), T("on the switch node", "随开关节点浮动"), "below", "s secf")
    sch.draw()
    fig.cursor = size("small") * 1.0
    fig.legend([("box", "accent", T("isolation barrier", "隔离栅")), ("line", "s1", sym("i", "", " = ") + sym("C", "iso", " \u00b7 d") + sym("v", "", "/d") + sym("t") + T(": barrier current", "：隔离栅电流"))])
    return fig


def fig_common_mode_current() -> Figure:
    result = high_side_lab.analyse()
    isolated = result["isolated"]
    slope = result["switch_node"]["steepest_dv_dt"]["value"] / 1e9
    i_signal, i_supply = isolated["common_mode_current_signal_isolator"]["value"], isolated["common_mode_current_supply"]["value"]
    fig = Figure(240, T(f"At {slope:.0f} V/ns even 10 pF pass {i_supply:.1f} A across the barrier", f"{slope:.0f} V/ns 时，仅 10 pF 就让 {i_supply:.1f} A 流过隔离栅"),
                 T("Current through the barrier capacitance in amperes against the slope of the switch node in volts per nanosecond", "流过隔离栅电容的电流（安）与开关节点的电压变化率（V/ns）"),
                 T(f"Two straight lines: the current through a barrier capacitance of 2 picofarads and of 10 picofarads against the "
                   f"voltage slope. At the steepest slope of the example, {slope:.0f} volts per nanosecond, they carry {i_signal:.2f} A and {i_supply:.2f} A.",
                   f"两条直线：隔离栅电容为 2 pF 和 10 pF 时，流过它的电流随电压变化率的变化。在本例最陡的变化率 {slope:.0f} V/ns 下，分别为 {i_signal:.2f} A 和 {i_supply:.2f} A。"))
    plot = Plot(fig, 40, 8, 340, 190, (0.0, 100.0), (0.0, 1.05))
    plot.grid([0.25, 0.5, 0.75, 1.0], ["0.25", "0.5", "0.75", "1.0"], zero=False)
    plot.xaxis()
    fig.line(plot.px(slope), plot.y, plot.px(slope), plot.y + plot.h, "sec dash")
    for c, cls, name in ((high_side_lab.C_SUPPLY, "s1", "10 pF"), (high_side_lab.C_ISOLATOR, "s2", "2 pF")):
        plot.curve([(0, 0), (100, c * 100e9)], cls + " thick")
        plot.marker(slope, c * slope * 1e9, cls + "f")
        plot.label(100, c * 100e9, name, dx=units(8), dy=size("small") * 0.35)
    plot.xticks([0, slope, 75, 100], ["0", f"{slope:.0f}", "75", "100 V/ns"])
    fig.cursor = size("small") * 0.8
    fig.note(T(f"Supply {i_supply:.2f} A, signal isolator {i_signal:.2f} A at the steepest slope of the example. Barrier capacitances assumed.",
               f"在本例最陡的变化率下：电源 {i_supply:.2f} A，信号隔离器 {i_signal:.2f} A。隔离栅电容为假设值。"))
    return fig


# ----------------------------------------------------------------------------- lesson 6

def dead_time_row(dead_time: float) -> dict:
    return row_at(lab("dead_time")["cost"]["against_dead_time"], "dead_time", dead_time)


DEAD_TIME_DEFAULT = dead_time_lab.DEAD_TIME_STEPS[0]   # the dead time the design takes, the default of the lab
DEAD_TIME_DRAWN = 0.06 / DEAD_TIME_DEFAULT   # share of the drawn period per second of dead time: about forty times too long


def fig_dead_time(dead_time: float = DEAD_TIME_DEFAULT) -> Figure:
    """Gate commands and output of a leg with the dead time `dead_time`; one frame of the interactive figure."""
    fig = Figure(262, T("During the dead time both switches are off and the current picks the voltage", "死区内两个开关都关断，输出电压由电流方向决定"),
                 T("One switching period of a leg: gate commands and output voltage (dead time drawn much too long)", "一个桥臂的一个开关周期：栅极指令与输出电压（死区画得远比实际长）"),
                 T("Three rows over one switching period. The gate commands of the upper and the lower switch never overlap: between "
                   "them lie two dead times. During a dead time the output is at the negative rail if the current flows out of the "
                   "leg, so the positive pulse becomes shorter by one dead time, and at the positive rail if the current flows in, so "
                   "the pulse becomes longer.",
                   "一个开关周期内的三行波形。上、下管的栅极指令从不重叠，中间隔着两段死区。死区内，若电流流出桥臂，输出位于负母线，正脉冲因此缩短一个死区；若电流流入桥臂，输出位于正母线，脉冲因此加长。"), fixed=True)
    x, w, h = (70.0, 324.0, 44.0) if lib.EDITION == "narrow" else (64.0, 330.0, 44.0)  # room for the row names on a phone
    t_d, a, b = DEAD_TIME_DRAWN * dead_time, 0.25, 0.75
    rows = [(T("upper", "上管"), [(0, 0), (a + t_d, 1), (b, 0), (1, 0)], "s1"),
            (T("lower", "下管"), [(0, 1), (a, 0), (b + t_d, 1), (1, 1)], "s2")]
    plots = []
    for k, (name, points, cls) in enumerate(rows):
        plot = Plot(fig, x, 14.0 + k * (h + 20.0), w, h, (0.0, 1.0), (-0.25, 1.3))
        for start in (a, b):
            plot.band(start, start + t_d)
        plot.steps(points + [(1.0, points[-1][1])], cls + " thick")
        fig.text(x - units(8), plot.py(0.5) + size("small") * 0.35, name, "s", "end")
        plots.append(plot)
    out = Plot(fig, x, 14.0 + 2 * (h + 20.0) + 6.0, w, h + 18.0, (0.0, 1.0), (-0.25, 1.3))
    for start in (a, b):
        out.band(start, start + t_d)
    out.steps([(0, 0), (a + t_d, 1), (b, 0), (1, 0), (1, 0)], "s3 thick")
    out.steps([(0, 0), (a, 1), (b + t_d, 0), (1, 0), (1, 0)], "s3 thick dash")
    fig.text(x - units(8), out.py(0.5) + size("small") * 0.35, T("output", "输出"), "s", "end")
    fitted(fig)
    fig.cursor = size("small") * 0.9

    def below(figure: Figure, other: float) -> None:
        r = dead_time_row(other)
        figure.legend([("box", "accent", T("dead time", "死区")), ("line", "s3", T("output, current out of the leg", "输出，电流流出桥臂")),
                       ("dash", "s3", T("output, current into the leg", "输出，电流流入桥臂"))])
        figure.note(T(f"Dead time {ns(other):.0f} ns, in truth {100 * v(r['share_of_switching_period']):.2f} % of the period: each period loses or gains "
                      f"{v(r['average_voltage_error_per_period']):.3f} V of average output voltage, which shifts the fundamental by "
                      f"{100 * v(r['fundamental_error_over_bridge_voltage']):.2f} %.",
                      f"死区 {ns(other):.0f} ns，实际只占周期的 {100 * v(r['share_of_switching_period']):.2f} %：每个周期的平均输出电压减少或增加 "
                      f"{v(r['average_voltage_error_per_period']):.3f} V，使基波偏差 {100 * v(r['fundamental_error_over_bridge_voltage']):.2f} %。"))

    level(fig, below, dead_time_lab.DEAD_TIME_STEPS, dead_time)
    return fig


def dead_time_step(dead_time: float) -> dict:
    row = dead_time_row(dead_time)
    share, error = 100 * v(row["share_of_switching_period"]), v(row["average_voltage_error_per_period"])
    fundamental = 100 * v(row["fundamental_error_over_bridge_voltage"])
    return {
        "number": round(ns(dead_time)),
        "value": both(lambda: f"{ns(dead_time):.0f} ns"),
        "alt": both(lambda: T(f"Gate commands and output of a leg with a dead time of {ns(dead_time):.0f} ns, drawn much too long: in truth {share:.2f} % "
                              f"of the period. The output pulse is shorter or longer by one dead time, {error:.3f} V of average voltage; "
                              f"the fundamental is off by {fundamental:.2f} %.",
                              f"死区为 {ns(dead_time):.0f} ns 时一个桥臂的栅极指令与输出电压，死区画得远比实际长：实际只占周期的 {share:.2f} %。"
                              f"输出脉冲缩短或加长一个死区，相当于平均电压 {error:.3f} V；基波偏差 {fundamental:.2f} %。")),
        "readouts": [
            {"label": both(lambda: T("Share of the period", "占周期的比例")), "value": both(lambda: f"{share:.2f} %")},
            {"label": both(lambda: T("Average voltage error", "平均电压偏差")), "value": both(lambda: f"{error:.3f} V")},
            {"label": both(lambda: T("Fundamental error", "基波偏差")), "value": both(lambda: f"{fundamental:.2f} %")},
        ],
    }


def fig_dead_time_timing() -> Figure:
    result = dead_time_lab.analyse()["timing"]
    off_time = max(c["outgoing_channel_off_after"]["value"] for c in result["cases"])
    on_delay = min(c["incoming_gate_at_threshold_after"]["value"] for c in result["cases"])
    dead, minimum = result["chosen_dead_time"]["value"], result["smallest_safe_dead_time"]["value"]
    fig = Figure(206, T(f"The outgoing channel needs {ns(off_time):.0f} ns to stop; the incoming one must not start before", f"退出的沟道要 {ns(off_time):.0f} ns 才关断；接替的沟道不能在此之前导通"),
                 T("Time in nanoseconds after the turn-off command of the outgoing switch; worst case of cold and hot", "以退出开关的关断指令为起点的时间（纳秒）；取冷态与热态中的最坏情况"),
                 T(f"A timeline. The channel of the outgoing switch conducts until {ns(off_time):.0f} nanoseconds after its turn-off command. "
                   f"Without dead time the incoming gate would reach its threshold after {ns(on_delay):.0f} nanoseconds, and both channels would "
                   f"conduct together for {ns(off_time - on_delay):.0f} nanoseconds. With {ns(dead):.0f} nanoseconds of dead time the incoming gate "
                   f"reaches threshold at {ns(dead + on_delay):.0f} nanoseconds.",
                   f"时间轴。退出开关的沟道在其关断指令之后 {ns(off_time):.0f} ns 才停止导通。若没有死区，接替开关的栅压 {ns(on_delay):.0f} ns 后就达到阈值，"
                   f"两个沟道将同时导通 {ns(off_time - on_delay):.0f} ns；加入 {ns(dead):.0f} ns 死区后，接替开关在 {ns(dead + on_delay):.0f} ns 才达到阈值。"))
    span = 200.0
    plot = Plot(fig, 8, 6, 414, 20, (0.0, span), (0.0, 3.0))
    row_h = 14.0
    labels = [(T(f"outgoing channel conducts until {ns(off_time):.0f} ns", f"退出的沟道导通到 {ns(off_time):.0f} ns"), 0.0, ns(off_time), "s1f"),
              (T(f"no dead time: incoming channel from {ns(on_delay):.0f} ns, overlap {ns(off_time - on_delay):.0f} ns",
                 f"无死区：接替的沟道从 {ns(on_delay):.0f} ns 起导通，重叠 {ns(off_time - on_delay):.0f} ns"), ns(on_delay), span, "s2f"),
              (T(f"{ns(dead):.0f} ns dead time: incoming channel from {ns(dead + on_delay):.0f} ns", f"{ns(dead):.0f} ns 死区：接替的沟道从 {ns(dead + on_delay):.0f} ns 起导通"),
               ns(dead + on_delay), span, "s3f")]
    y = plot.y + 4.0
    for label, start, end, cls in labels:
        for line in lib.wrap(label, "small", plot.w):
            y += size("small") * 1.3
            fig.text(plot.x, y, line, "s")
        fig.fill_rect(plot.px(start), y + size("small") * 0.45, plot.px(end) - plot.px(start), row_h, cls, 2)
        fig.line(plot.px(ns(off_time)), y + size("small") * 0.45 - 2.0, plot.px(ns(off_time)), y + size("small") * 0.45 + row_h + 2.0, "sec dash")
        y += size("small") * 0.45 + row_h + 6.0
    plot.h = y - plot.y
    fig.line(plot.x, plot.y + plot.h, plot.x + plot.w, plot.y + plot.h, "zero thin")
    plot.xticks([0, 50, 100, 150, 200], ["0", "50", "100", "150", "200 ns"])
    fig.cursor = size("small") * 0.8
    fig.note(T(f"Smallest safe dead time with {ns(minimum - (off_time - on_delay)):.0f} ns of driver mismatch: {ns(minimum):.0f} ns. Model result.",
               f"计入 {ns(minimum - (off_time - on_delay)):.0f} ns 的驱动延迟偏差后，最小安全死区为 {ns(minimum):.0f} ns。模型计算结果。"))
    return fig


def fig_voltage_error() -> Figure:
    cost = lambda t: dead_time_lab.cost(t, dev.T_HOT)
    us = [0.02 * k for k in range(1, 101)]
    fig = Figure(240, T("Dead time shifts the voltage and adds low harmonics, in proportion to its length", "死区使电压产生偏差并带来低次谐波，两者都与死区长度成正比"),
                 T("Percent of the fundamental against dead time in microseconds, for the 10 kW inverter at 10 kHz", "占基波的百分比与死区时间（微秒），10 kHz 的 10 kW 逆变器"),
                 T("Two straight lines against dead time up to 2 microseconds. The fundamental voltage error reaches 6.1 percent of "
                   "the bridge voltage at 2 microseconds; the fifth-harmonic current reaches 4.6 percent of the fundamental current. "
                   "At 150 nanoseconds they are about 0.5 and 0.3 percent.",
                   "两条随死区时间（至 2 μs）变化的直线。2 μs 时基波电压误差达到桥侧电压的 6.1%，5 次谐波电流达到基波电流的 4.6%；150 ns 时两者分别约为 0.5% 和 0.3%。"))
    plot = Plot(fig, 40, 8, 340, 190, (0.0, 2.0), (0.0, 7.0))
    plot.grid([2, 4, 6], ["2", "4", "6 %"], zero=False)
    plot.xaxis()
    for key, cls, name in (("fundamental_error_over_bridge_voltage", "s1", T("voltage", "电压")),
                           ("fifth_harmonic_current_over_fundamental", "s2", T("5th current", "5 次电流"))):
        values = [100 * cost(t * 1e-6)[key]["value"] for t in us]
        plot.curve(list(zip(us, values)), cls + " thick")
        for t in (0.15, 2.0):
            plot.marker(t, 100 * cost(t * 1e-6)[key]["value"], cls + "f")
    plot.xticks([0, 0.5, 1.0, 1.5, 2.0], ["0", "0.5", "1.0", "1.5", "2.0 \u03bcs"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("fundamental voltage error", "基波电压误差")), ("line", "s2", T("fifth-harmonic current", "5 次谐波电流"))])
    fig.note(T("Ideal case: the current keeps its sign and moves the switch node within the dead time.", "理想情况：电流不变号，并能在死区内把开关节点拉到另一侧母线。"))
    return fig


def fig_induced_gate() -> Figure:
    hot = dev.T_HOT
    r_off = dev.R_G_OFF_EXT
    cases = [(r_off, 0.0, "s2", T(f"{r_off:g} \u03a9 to 0 V", f"{r_off:g} \u03a9 接 0 V")),
             (r_off, M.v_gs_off, "s1", T(f"{r_off:g} \u03a9 to {num(M.v_gs_off, 0)} V", f"{r_off:g} \u03a9 接 {num(M.v_gs_off, 0)} V")),
             (0.0, M.v_gs_off, "s3", T(f"clamp, {num(M.v_gs_off, 0)} V", f"钳位，{num(M.v_gs_off, 0)} V"))]
    t_end = 110e-9
    peaks = [max(dead_time_lab.induced_gate_trace(r, v, hot)[1]) for r, v, _, _ in cases]
    fig = Figure(246, T("The rising drain voltage lifts the gate of the switch that is off", "上升的漏极电压会把处于关断状态的开关的栅压抬起来"),
                 T("Gate voltage in volts of the off switch against time in nanoseconds, while the other switch of the leg turns on; 150 \u00b0C", "桥臂另一个开关开通时，关断开关的栅极电压（伏）随时间（纳秒）的变化；150 \u00b0C"),
                 T(f"Three traces of the gate voltage of the switch that is off. Held at 0 V through {r_off:g} ohms it rises to {peaks[0]:.1f} V, "
                   f"far above the threshold of {M.v_th(hot):.2f} V: the switch turns on. Held at minus 4 V through {r_off:g} ohms it still reaches "
                   f"{peaks[1]:.1f} V. With an active clamp at the gate and minus 4 V it peaks at {num(peaks[2], 1)} V and stays off.",
                   f"关断开关栅压的三条波形。经 {r_off:g} \u03a9 保持在 0 V 时，栅压升到 {peaks[0]:.1f} V，远高于 {M.v_th(hot):.2f} V 的阈值：开关误导通；"
                   f"经 {r_off:g} \u03a9 保持在 −4 V 时仍达到 {peaks[1]:.1f} V；栅极加有源钳位并保持 −4 V 时，峰值为 {num(peaks[2], 1)} V，保持关断。"))
    plot = Plot(fig, 40, 8, 318, 196, (0.0, ns(t_end)), (-5.0, 9.0))
    plot.grid([-4, 0, 4, 8], [f"{MINUS}4", "0", "4", "8 V"])
    plot.reference(M.v_th(hot))
    entries = []
    for (r, v_off, cls, name), peak in zip(cases, peaks):
        time, trace, _ = dead_time_lab.induced_gate_trace(r, v_off, hot)
        plot.curve([(ns(t), y) for t, y in zip(time, trace) if t <= t_end], cls + " thick")
        entries.append(("line", cls, name + T(f": peak {num(peak, 1)} V", f"：峰值 {num(peak, 1)} V")))
    plot.xticks([0, 50, 100], ["0", "50", "100 ns"])
    fig.cursor = size("small") * 0.8
    fig.legend(entries + [("dash", "sec", T(f"threshold when hot: {M.v_th(hot):.2f} V", f"热态阈值：{M.v_th(hot):.2f} V"))])
    note_model(fig)
    return fig


def fig_short_circuit() -> Figure:
    short = dead_time_lab.analyse()["short_circuit"]
    i_sc = short["short_circuit_current_hot"]["value"]
    r_on = M.r_on(dev.T_HOT)
    fig = Figure(246, T("In a short circuit the device itself limits the current, at the full voltage", "短路时由器件自身限流，而且承受全部电压"),
                 T(f"Drain current in amperes against drain voltage (logarithmic) with the gate at {M.v_gs_on:.0f} V, at 150 \u00b0C", f"栅压 {M.v_gs_on:.0f} V、150 \u00b0C 时的漏极电流（安）与漏极电压（对数坐标）"),
                 T(f"The current of the hot device against its voltage on a logarithmic voltage axis. Up to about {i_sc * r_on:.0f} V the "
                   f"current follows the on-resistance; above that it is limited to {i_sc:.0f} A. The normal operating point is at "
                   f"{I_L * r_on:.1f} V and {I_L:.1f} A. In a short circuit the device carries {i_sc:.0f} A at 800 V, which is "
                   f"{V_DC * i_sc / 1000:.0f} kW. A detection threshold of 9 V lies between the two.",
                   f"对数电压轴上热态器件电流与电压的关系。约 {i_sc * r_on:.0f} V 以下电流沿导通电阻直线变化，再往上被限制在 {i_sc:.0f} A。"
                   f"正常工作点为 {I_L * r_on:.1f} V、{I_L:.1f} A；短路时器件在 800 V 下承载 {i_sc:.0f} A，即 {V_DC * i_sc / 1000:.0f} kW。9 V 的检测阈值位于两者之间。"))
    plot = Plot(fig, 54, 8, 336, 192, (-1.0, 3.0), (0.0, 235.0))
    plot.grid([50, 100, 150, 200], ["50", "100", "150", "200 A"], zero=False)
    plot.xaxis()
    vs = [10.0 ** (-1.0 + 4.0 * k / 200.0) for k in range(201)]
    plot.curve([(math.log10(v), min(i_sc, v / r_on)) for v in vs], "s1 thick")
    threshold = short["detection_threshold"]["value"]
    fig.line(plot.px(math.log10(threshold)), plot.y, plot.px(math.log10(threshold)), plot.y + plot.h, "sec dash")
    plot.label(math.log10(threshold), 235.0, T(f"detection {threshold:.0f} V", f"检测阈值 {threshold:.0f} V"), "end", dx=-units(6), dy=size("small") * 1.1, cls="s secf")
    plot.marker(math.log10(I_L * r_on), I_L, "inkf")
    plot.marker(math.log10(V_DC), i_sc, "s2f")
    plot.xticks([-1, 0, 1, 2, 3], ["0.1 V", "1 V", "10 V", "100 V", "1 kV"])
    fig.cursor = size("small") * 0.8
    fig.legend([("dot", "inkf", T(f"normal: {I_L:.1f} A at {I_L * r_on:.1f} V", f"正常：{I_L * r_on:.1f} V、{I_L:.1f} A")),
                ("dot", "s2f", T(f"short circuit: {i_sc:.0f} A at {V_DC:.0f} V, {V_DC * i_sc / 1000:.0f} kW", f"短路：{V_DC:.0f} V、{i_sc:.0f} A，{V_DC * i_sc / 1000:.0f} kW"))])
    note_model(fig)
    return fig


def fig_fault_timeline() -> Figure:
    short = dead_time_lab.analyse()["short_circuit"]
    parts = [(short["blanking_time"]["value"], "secf", T("blanking", "消隐")), (short["filter_time"]["value"], "s1f", T("filter", "滤波")),
             (short["driver_delay"]["value"], "s3f", T("driver delay", "驱动延迟")),
             (short["soft_turn_off"]["time_until_channel_is_off"]["value"], "s2f", T("soft turn-off", "软关断"))]
    total, withstand = short["time_from_fault_to_off"]["value"], short["withstand_time"]["value"]
    fig = Figure(120, T(f"From fault to off in {total * 1e6:.2f} \u03bcs, against 3 \u03bcs the device withstands", f"从故障到关断 {total * 1e6:.2f} \u03bcs，而器件能承受 3 \u03bcs"),
                 T("Time in microseconds after the short circuit begins", "短路开始后的时间（微秒）"),
                 T(f"A time bar from 0 to 3 microseconds. Blanking takes {parts[0][0] * 1e6:.2f} microseconds, the filter {parts[1][0] * 1e6:.2f}, "
                   f"the driver delay {parts[2][0] * 1e6:.2f} and the soft turn-off {parts[3][0] * 1e6:.2f}, {total * 1e6:.2f} in total. "
                   "The device withstands a short circuit for 3 microseconds.",
                   f"0～3 μs 的时间条。消隐 {parts[0][0] * 1e6:.2f} μs、滤波 {parts[1][0] * 1e6:.2f} μs、驱动延迟 {parts[2][0] * 1e6:.2f} μs、"
                   f"软关断 {parts[3][0] * 1e6:.2f} μs，合计 {total * 1e6:.2f} μs；器件可承受短路 3 μs。"))
    plot = Plot(fig, 8, 8, 414, 40, (0.0, 3.2e-6), (0.0, 1.0))
    fig.rect(plot.px(0.0), plot.y + 6, plot.px(withstand) - plot.px(0.0), 22, "neutral f", 3)
    start = 0.0
    for duration, cls, _ in parts:
        fig.fill_rect(plot.px(start), plot.y + 6, plot.px(start + duration) - plot.px(start), 22, cls)
        start += duration
    fig.text(plot.px(withstand) - units(6), plot.y + 6 + 11 + size("small") * 0.35, T("withstand time", "短路耐受时间"), "s secf", "end")
    plot.xticks([0, total, 1e-6, 2e-6, 3e-6], ["0", f"{total * 1e6:.2f}", "1", "2", "3 \u03bcs"])
    fig.cursor = size("small") * 0.9
    fig.legend([("box", cls, f"{name} {duration * 1e6:.2f} \u03bcs") for duration, cls, name in parts])
    fig.note(T("Detection times and withstand time are assumed values.", "检测各环节的时间和耐受时间均为假设值。"))
    return fig


FIGURES = {
    "d1-arrangements": fig_arrangements,
    "d1-ideal-switch": fig_ideal_switch,
    "d1-positions": fig_positions,
    "d1-on-state": fig_on_state,
    "d1-voltage-margin": fig_voltage_margin,
    "d1-device-classes": fig_device_classes,
    "d2-datasheet-map": fig_datasheet_map,
    "d2-r-on-temperature": fig_r_on_temperature,
    "d2-capacitances": fig_capacitances,
    "d2-charge-energy": fig_charge_energy,
    "d2-gate-charge": fig_gate_charge,
    "d2-current-rating": fig_current_rating,
    "d3-turn-on": fig_turn_on,
    "d3-circuit": fig_switching_circuit,
    "d3-locus": fig_locus,
    "d3-turn-off": fig_turn_off,
    "d3-energies": fig_energies,
    "d3-energy-vs-current": fig_energy_vs_current,
    "d4-gate-loop": fig_gate_loop,
    "d4-drive-power": fig_drive_power,
    "d4-gate-current": fig_gate_current,
    "d4-slope-vs-rg": fig_slope_vs_rg,
    "d4-energy-vs-rg": fig_energy_vs_rg,
    "d4-overshoot": fig_overshoot,
    "d5-floating-reference": fig_floating_reference,
    "d5-bootstrap-circuit": fig_bootstrap_circuit,
    "d5-bootstrap-voltage": fig_bootstrap_voltage,
    "d5-capacitance-vs-on-time": fig_capacitance_vs_on_time,
    "d5-isolated-circuit": fig_isolated_circuit,
    "d5-common-mode-current": fig_common_mode_current,
    "d6-dead-time": fig_dead_time,
    "d6-timing": fig_dead_time_timing,
    "d6-voltage-error": fig_voltage_error,
    "d6-induced-gate": fig_induced_gate,
    "d6-short-circuit": fig_short_circuit,
    "d6-fault-timeline": fig_fault_timeline,
}


def set_language(code: str) -> str:
    """Set the language the figures are drawn in; returns the one it was."""
    global LANG
    kept, LANG = LANG, code
    return kept


def both(function) -> dict[str, str]:
    """The value a function returns in each language, for the texts of a manifest."""
    return interactive.both(function, set_language)


def render_all(draw) -> dict[str, str]:
    return interactive.render_all(draw, set_language)


# The figures that can be stepped through on the website: name -> parameter, steps, default, frame and describe
# (scripts/interactive_figures.py, outputs). The plain figure is the frame of the default step.
INTERACTIVE: dict[str, dict] = {
    "d1-arrangements": {
        "parameter": {"id": "arrangement", "kind": "steps", "label": lambda: T("Arrangement of devices", "器件组合")},
        "steps": ARRANGEMENT_STEPS, "default": "all", "frame": fig_arrangements, "describe": arrangements_step,
    },
    "d2-r-on-temperature": {
        "parameter": {"id": "junction-temperature", "kind": "range", "label": lambda: T("Junction temperature", "结温")},
        "steps": datasheet_lab.STEP_TEMPERATURES, "default": dev.T_HOT, "frame": fig_r_on_temperature, "describe": r_on_step,
    },
    "d3-turn-on": {
        "parameter": {"id": "gate-resistance", "kind": "range", "label": lambda: T("External gate resistance", "外部栅极电阻")},
        "steps": switching_lab.GATE_RESISTANCES, "default": dev.R_G_EXT, "frame": fig_turn_on, "describe": turn_on_step,
    },
    "d4-gate-current": {
        "parameter": {"id": "gate-resistance", "kind": "range", "label": lambda: T("External gate resistance", "外部栅极电阻")},
        "steps": sizing_lab.GATE_CURRENT_STEPS, "default": dev.R_G_EXT, "frame": fig_gate_current, "describe": gate_current_step,
    },
    "d5-bootstrap-voltage": {
        "parameter": {"id": "on-share", "kind": "range", "label": lambda: T("Share of the period the upper switch is on", "上管导通时间占周期的比例")},
        "steps": BOOTSTRAP_SHARES, "default": BOOTSTRAP_DEFAULT, "frame": fig_bootstrap_voltage, "describe": bootstrap_step,
    },
    "d6-dead-time": {
        "parameter": {"id": "dead-time", "kind": "range", "label": lambda: T("Dead time", "死区时间")},
        "steps": dead_time_lab.DEAD_TIME_STEPS, "default": DEAD_TIME_DEFAULT, "frame": fig_dead_time, "describe": dead_time_step,
    },
}


def build() -> dict[str, str]:
    """Every file of the folder, in both languages and both editions: relative path -> text (figures, frames, manifests)."""
    global LANG
    outputs = {}
    for language, suffix in (("en", ""), ("zh-CN", ".zh-CN")):
        LANG = language
        for edition, tail in (("wide", ""), ("narrow", ".narrow")):
            lib.set_edition(edition)
            for name, function in FIGURES.items():
                outputs[f"{OUT}/{name}{suffix}{tail}.svg"] = function().render()
    LANG = "en"
    lib.set_edition("wide")
    for name, spec in INTERACTIVE.items():
        outputs.update(interactive.outputs(OUT, name, spec, render_all, both))
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="fail if a committed figure differs from the drawing code")
    args = parser.parse_args()
    outputs = build()
    stale = []
    for relative, text in outputs.items():
        target = ROOT / relative
        if args.check:
            if not target.exists() or target.read_text(encoding="utf-8") != text:
                stale.append(relative)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8", newline="\n")
    expected = {Path(r).name for r in outputs}
    extra = sorted(p.name for p in (ROOT / OUT).glob("*") if p.is_file() and p.name not in expected)
    if args.check and (stale or extra):
        parser.error(f"Stale or unexpected figures: {', '.join(stale + extra)}; run python scripts/build_device_figures.py")
    print(f"{sum(1 for r in outputs if r.endswith('.svg'))} figures and {len(INTERACTIVE)} manifests in {OUT}")


if __name__ == "__main__":
    main()
