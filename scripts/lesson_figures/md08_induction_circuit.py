"""Figures of the lesson induction-machine-slip-and-equivalent-circuit (md08-*), drawn from labs/machines-and-drives/md_induction_circuit.py.

Two circuits through the schematic kit (the per-phase equivalent circuit, and its rotor branch with the resistance
split into the copper of the rotor and the mechanical power), a sketch of the stator and the rotor seen along the
shaft (plain geometry; the stator is the sketch of the lesson on the rotating field), the power on its way from the
terminals to the shaft with the losses beside it (md08-flow, which can be stepped through on the website), current,
power factor and efficiency against the slip, and the speed of the assumed nameplate between the synchronous speeds.
Original drawings; nothing here is traced or redrawn from a book, paper, datasheet or website. Every number is
computed by the lab.
"""
from __future__ import annotations

import functools
import math

import md_induction_circuit as lab
from _md_sketches import conductor
from figure_tools import OMEGA, Figure, Plot, Schematic, T, both, narrow, num, size, sym, unit, units, v
from md04_rotating_field import at, stator, turning

OUT = "assets/machines-and-drives/dc-and-ac-machines"
PREFIX = "md08-"
PRIME = "\u2032"
MINUS = "\u2212"
CORE, STATOR, ROTOR, FRICTION = "s4f", "s2f", "s1f", "s3f"    # iron violet, copper orange and blue, friction green
FIELD_ANGLE = 60.0      # degrees: where the field of the sketch points (the instant of the sketch of the rotating field)


@functools.lru_cache(maxsize=None)
def R() -> dict:
    return lab.analyse()


def line(factor: float = 1.5) -> float:
    return size("text") * factor


def pct(share: float, digits: int = 1) -> str:
    return num(100.0 * share, digits, "%")


def slip_text(slip: float) -> str:
    return f"{100.0 * slip:.2f}".rstrip("0").rstrip(".") + " %"


def kw(power: float) -> str:
    return num(power / 1e3, 2, "kW")


def watts(power: float) -> str:
    return num(power, 0, "W")


def ohm(value: float, digits: int) -> str:
    return num(value, digits, OMEGA)


def rpm(value: float) -> str:
    """A speed in whole rpm, a half rounded up (1492.5 is 1493, 1477.5 is 1478): Python's own rounding goes to the even digit."""
    return num(math.floor(value + 0.5 + 1e-9), 0, "rpm")


def supply() -> tuple[str, str]:
    m = R()["machine"]
    return num(v(m["voltage"]), 0, "V"), num(v(m["frequency"]), 0, "Hz")


def lines_below(fig: Figure, rows: list[str], gap: float = 1.7) -> None:
    """Lines of text under a schematic, each short enough for the narrow edition."""
    y = fig.bottom + line(gap)
    for row in rows:
        fig.text(6, y, row, "", raw=True)
        y += line(1.5)


R_S, R_C, X_LS, X_M = sym("R", "s"), sym("R", "c"), sym("X", "ls"), sym("X", "m")
R_R, X_LR = sym("R", "r", PRIME), sym("X", "lr", PRIME)      # referred to the stator: the subscript first, then the prime
V_PHASE = sym("V", "\u03c6")                                 # the phase voltage; V alone is the line-to-line voltage
R_R_OVER_S = sym("R", "r", PRIME + "/") + sym("s")
R_MECH = sym("R", "r", PRIME + "(1 " + MINUS + " ") + sym("s") + ")/" + sym("s")


# ---- figure 1: the key picture
def fig_circuit() -> Figure:
    m, c, r = R()["machine"], R()["circuit"], R()["rated"]
    volts, phase, hertz = num(v(m["voltage"]), 0, "V"), num(v(m["phase_voltage"]), 1, "V"), num(v(m["frequency"]), 0, "Hz")
    branch, slip = ohm(v(r["rotor_branch_resistance"]), 1), pct(v(r["slip"]), 2)
    fig = Figure(206.0, T("An induction machine is a transformer whose secondary resistance depends on the slip",
                          "感应电机是一台二次侧电阻随转差率变化的变压器"),
                 T(f"The induction machine of the course drive, {volts}, {hertz}: one phase of the star equivalent, the rotor referred to the stator; all values assumed",
                   f"课程传动系统的感应电机，{volts}，{hertz}：星形等效的一相，转子折算到定子；全部为假设值"),
                 T(f"A circuit. An AC source at the left, the phase voltage of {phase}, which is the line-to-line voltage of {volts} over the square root of three, feeds two lines. A resistor across them is the core-loss "
                   f"resistance of {ohm(v(c['core_loss_resistance']), 0)}. In the upper line follow the stator resistance of "
                   f"{ohm(v(c['stator_resistance']), 2)} and the stator leakage reactance of {ohm(v(c['stator_leakage_reactance']), 2)}. Behind them "
                   f"the magnetising reactance of {ohm(v(c['magnetising_reactance']), 1)} lies across the lines. Beside it, the rotor branch: the "
                   f"rotor leakage reactance of {ohm(v(c['rotor_leakage_reactance']), 2)} in the upper line and, closing the circuit at the right, "
                   f"a highlighted resistor: the rotor resistance of {ohm(v(c['rotor_resistance']), 2)} divided by the slip, which is {branch} at "
                   f"the rated slip of {slip}.",
                   f"一个电路。左侧的交流电源是 {phase} 的相电压，即 {volts} 的线电压除以根号三，接在两条线之间。跨接在两线之间的电阻是 {ohm(v(c['core_loss_resistance']), 0)} 的铁耗电阻。"
                   f"上面一条线里依次是 {ohm(v(c['stator_resistance']), 2)} 的定子电阻和 {ohm(v(c['stator_leakage_reactance']), 2)} 的定子漏电抗。"
                   f"其后，{ohm(v(c['magnetising_reactance']), 1)} 的励磁电抗跨接在两线之间。与它并联的是转子支路：上面一条线里是 "
                   f"{ohm(v(c['rotor_leakage_reactance']), 2)} 的转子漏电抗，右端把电路闭合的是一只突出显示的电阻，即 {ohm(v(c['rotor_resistance']), 2)} "
                   f"的转子电阻除以转差率，在额定转差率 {slip} 下为 {branch}。"))
    sch = Schematic(fig, y=30.0)
    source = sch.part("source_ac", (2, 5))
    rc = sch.part("resistor", (7, 5), label=R_C, side="right")
    rs = sch.part("resistor", (13, 2), "left", label=R_S)
    xs = sch.part("inductor", (19, 2), "left", label=X_LS)
    xm = sch.part("inductor", (23, 5), label=X_M, side="left")
    xr = sch.part("inductor", (28, 2), "left", label=X_LR)
    rr = sch.part("resistor", (32, 5), label=R_R_OVER_S, side="right", accent=True)
    sch.wire(source.pin("p"), (2, 2), rs.pin("a"))
    sch.wire(rs.pin("b"), xs.pin("a"))
    sch.wire(xs.pin("b"), xr.pin("a"))
    sch.wire(xr.pin("b"), (32, 2), rr.pin("a"))
    sch.wire(rr.pin("b"), (32, 8), (2, 8), source.pin("n"))
    sch.wire((7, 2), rc.pin("a"))
    sch.wire(rc.pin("b"), (7, 8))
    sch.wire((23, 2), xm.pin("a"))
    sch.wire(xm.pin("b"), (23, 8))
    sch.arrow((3, 1), (6, 1), label=sym("I", "s"), side="above")
    sch.measure(source.pin("n"), source.pin("p"), V_PHASE, side="left", offset=(-2.0, 0.0))
    sch.draw()
    lines_below(fig, [
        V_PHASE + " = " + sym("V") + "/\u221a3 = " + phase + T("; line-to-line ", "；线电压 ") + sym("V") + " = " + volts,
        R_S + f" = {ohm(v(c['stator_resistance']), 2)}, " + R_R + f" = {ohm(v(c['rotor_resistance']), 2)}, " + R_C + f" = {ohm(v(c['core_loss_resistance']), 0)}",
        X_LS + " = " + X_LR + f" = {ohm(v(c['stator_leakage_reactance']), 2)}, " + X_M + f" = {ohm(v(c['magnetising_reactance']), 1)}",
        T("At the rated slip ", "额定转差率 ") + sym("s") + f" = {slip}: " + R_R_OVER_S + f" = {branch}",
    ])
    fig.note(T(f"Per phase, with the phase voltage of {phase} across the source, at {hertz}. The prime marks a rotor quantity referred to the stator.",
               f"每相的数值，电源电压为相电压 {phase}，频率 {hertz}。带撇号的量是折算到定子的转子量。"))
    return fig


# ---- figure 2: the field passes the rotor
def fig_slip() -> Figure:
    m, r = R()["machine"], R()["rated"]
    hertz, poles = num(v(m["frequency"]), 0, "Hz"), m["poles"]
    field, rotor, passing = rpm(v(m["synchronous_speed"])), rpm(v(r["speed"])), rpm(v(r["slip_speed"]))
    slip, bars = pct(v(r["slip"]), 2), num(v(r["rotor_frequency"]), 2, "Hz")
    fig = Figure(214.0 if not narrow() else 500.0,
                 T("The rotor turns a little slower than the field, so the field keeps passing its bars and induces their currents",
                   "转子比磁场转得稍慢，磁场因此不断扫过转子导条，在其中感应出电流"),
                 T("Stator and rotor seen along the shaft at the rated point; a dot is current towards the viewer, a cross current away",
                   "额定点下沿转轴方向看定子和转子；圆点表示电流流向读者，叉号表示电流流离读者"),
                 T(f"A sketch seen along the shaft: a ring for the stator with its three windings, and inside it the rotor with eight bars "
                   f"near its surface. A thick arrow through the centre is the field of the stator; a curved arrow outside the stator shows "
                   f"that it turns anticlockwise, at {field}. A shorter curved arrow inside the rotor shows that the rotor turns the same way, "
                   f"at {rotor}. The bars in front of the field arrow carry current towards the viewer, the bars behind it carry current away, "
                   f"and the two bars at right angles to it carry none. The conductors of the stator are drawn for the field only, the magnetising part of "
                   f"the stator current; the part that balances the rotor currents at load is not drawn. Lines of text say that the field passes the rotor at {passing}, which "
                   f"is a slip of {slip} and a frequency of {bars} in the bars.",
                   f"沿转轴方向看的示意图：定子画成圆环，上面有三个绕组；里面是转子，靠近表面有八根导条。穿过圆心的粗箭头是定子的磁场；"
                   f"定子外侧的弯箭头表示它逆时针旋转，转速 {field}。转子内较短的弯箭头表示转子同向旋转，转速 {rotor}。"
                   f"磁场箭头所指一侧的导条中电流流向读者，另一侧的导条中电流流离读者，与箭头垂直的两根导条中没有电流。"
                   f"定子导体只按产生磁场的电流画出，即定子电流中的励磁部分；带负载时与转子电流相平衡的那一部分没有画出。"
                   f"几行文字说明：磁场以 {passing} 扫过转子，即转差率 {slip}，导条中的频率为 {bars}。"))
    cx, cy, radius = (112.0, 108.0, 74.0) if not narrow() else (220.0, 152.0, 118.0)
    angle = math.radians(FIELD_ANGLE)
    three = tuple(math.cos(angle - k * 2.0 * math.pi / 3.0) for k in range(3))
    stator(fig, cx, cy, radius, three, None, names=False)
    turning(fig, cx, cy, radius * 1.2, 14.0, 104.0)
    small = max(radius * 0.065, units(4.0))
    for k in range(8):                              # the bars: the largest currents where the field is strongest
        x, y = at(cx, cy, radius * 0.53, FIELD_ANGLE + 45.0 * k)
        if k in (2, 6):
            fig.circle(x, y, small, "ink white")
        else:
            conductor(fig, x, y, small, k in (7, 0, 1), "ink")
    x1, y1 = at(cx, cy, radius * 0.24, FIELD_ANGLE + 180.0)
    x2, y2 = at(cx, cy, radius * 0.36, FIELD_ANGLE)
    fig.arrow(x1, y1, x2, y2, "s4 thick", "s4f")
    turning(fig, cx, cy, radius * 0.4, 196.0, 262.0, "ink", "inkf")
    x, y = (236.0, 50.0) if not narrow() else (8.0, 318.0)
    rows = [(T(f"Field: {field}", f"磁场：{field}"), ""),
            (T(f"set by {hertz} and {poles} poles", f"由 {hertz} 和 {poles} 极决定"), "s secf"),
            (T(f"Rotor: {rotor}", f"转子：{rotor}"), ""),
            (T(f"slower by the slip, {slip}", f"慢了一个转差率：{slip}"), "s secf"),
            (T(f"The field passes the rotor at {passing}:", f"磁场以 {passing} 扫过转子："), ""),
            (T(f"{bars} in the rotor bars", f"转子导条中的频率为 {bars}"), "s secf")]
    for k, (text, cls) in enumerate(rows):
        fig.text(x, y, text, cls)
        y += line(1.3 if k % 2 == 0 else 2.0)
    fig.cursor = size("small") * 0.6
    fig.legend([("line", "s4", T("the field and the way it turns", "磁场及其转向")), ("line", "ink", T("the way the rotor turns", "转子的转向"))])
    fig.note(T(f"Stator conductors: drawn for the field only, the magnetising part of the stator current. Rotor bars: the induced currents. "
               f"Drawn with one pair of poles; the course machine has {R()['machine']['pole_pairs']}.",
               f"定子导体只按产生磁场的电流画出，即定子电流的励磁部分；转子导条画的是感应电流。"
               f"图中按一对极画出；课程电机有 {R()['machine']['pole_pairs']} 对极。"))
    return fig


# ---- figure 3: the rotor branch, with its resistance split
def fig_split() -> Figure:
    c, r = R()["circuit"], R()["rated"]
    slip = pct(v(r["slip"]), 2)
    copper, mechanical, branch = ohm(v(c["rotor_resistance"]), 2), ohm(v(r["mechanical_resistance"]), 1), ohm(v(r["rotor_branch_resistance"]), 1)
    fig = Figure(196.0, T("Of the resistance of the rotor branch, a small part is the copper of the rotor; the rest stands for the mechanical power",
                          "转子支路的电阻中，一小部分是转子绕组的电阻，其余部分代表转轴输出的机械功率"),
                 T(f"The rotor branch of the circuit at the rated slip of {slip}, per phase, referred to the stator; powers for the three phases together",
                   f"额定转差率 {slip} 下电路的转子支路，每相，折算到定子；功率为三相之和"),
                 T(f"A circuit. Two terminals at the left, where the power crosses the air gap, feed the rotor leakage reactance and a resistor "
                   f"of {copper} in series, the rotor resistance, in which {watts(v(r['rotor_copper_loss']))} become heat. A highlighted resistor "
                   f"of {mechanical} closes the circuit at the right: the power in it, {watts(v(r["mechanical_power"]))}, is the mechanical power. "
                   f"Together the two resistors are {branch} and take the air-gap power of {watts(v(r['air_gap_power']))}.",
                   f"一个电路。左侧两个端子是功率穿过气隙的地方，其后串联着转子漏电抗和 {copper} 的转子电阻，转子电阻上有 "
                   f"{watts(v(r['rotor_copper_loss']))} 变成热。右端一只突出显示的 {mechanical} 电阻把电路闭合：它上面的功率 "
                   f"{watts(v(r["mechanical_power"]))} 就是机械功率。两只电阻合计 {branch}，吸收 {watts(v(r['air_gap_power']))} 的气隙功率。"))
    sch = Schematic(fig, y=30.0)
    xr = sch.part("inductor", (8, 2), "left", label=X_LR)
    rr = sch.part("resistor", (14, 2), "left", label=R_R)
    rm = sch.part("resistor", (20, 5), label=R_MECH, side="right", accent=True)
    sch.terminal((2, 2), T("air gap", "气隙"), side="left")
    sch.terminal((2, 8))
    sch.wire((2, 2), xr.pin("a"))
    sch.wire(xr.pin("b"), rr.pin("a"))
    sch.wire(rr.pin("b"), (20, 2), rm.pin("a"))
    sch.wire(rm.pin("b"), (20, 8), (2, 8))
    sch.arrow((3, 1), (5.5, 1), label=sym("I", "r", PRIME), side="above")
    sch.draw()
    lines_below(fig, [
        R_R + f" = {copper}: " + T("rotor copper, ", "转子铜耗 ") + watts(v(r["rotor_copper_loss"])),
        R_MECH + f" = {mechanical}: " + T("mechanical, ", "机械功率 ") + watts(v(r["mechanical_power"])),
        T("Together ", "合计 ") + R_R_OVER_S + f" = {branch}: " + T("air gap, ", "气隙功率 ") + watts(v(r["air_gap_power"])),
    ])
    return fig


# ---- figure 4 (interactive): the power from the terminals to the shaft, and the losses on the way
def slip_row(slip: float) -> dict:
    return next(row for row in R()["against_slip"] if abs(v(row["slip"]) - slip) < 1e-12)


def scales() -> tuple[float, float]:
    """The ends of the two scales, in W, the same in every frame: the largest power and the largest single loss, rounded up."""
    rows = R()["against_slip"]
    power = max(v(row["input_power"]) for row in rows)
    loss = max(max(v(row[key]) for key in ("core_loss", "stator_copper_loss", "rotor_copper_loss", "friction_loss")) for row in rows)
    return 4000.0 * math.ceil(power / 4000.0), 400.0 * math.ceil(loss / 400.0)


def amps(row: dict) -> str:
    return num(v(row["stator_current"]), 1, "A")


def fig_flow(slip: float | None = None) -> Figure:
    slip = lab.rated_slip() if slip is None else slip
    row, rated = slip_row(slip), R()["rated"]
    top_power, top_loss = scales()
    step, thick, gap = line(1.45), (8.0 if not narrow() else 11.0), (5.0 if not narrow() else 7.0)
    powers = [(T("At the terminals: ", "端子处：") + kw(v(row["input_power"])), v(row["input_power"])),
              (T("Across the air gap: ", "穿过气隙：") + kw(v(row["air_gap_power"])), v(row["air_gap_power"])),
              (T("At the shaft: ", "转轴处：") + kw(v(row["shaft_power"])), v(row["shaft_power"]))]
    losses = [(T("Core: ", "铁耗：") + watts(v(row["core_loss"])), v(row["core_loss"]), CORE),
              (T("Stator copper: ", "定子铜耗：") + watts(v(row["stator_copper_loss"])), v(row["stator_copper_loss"]), STATOR),
              (T("Rotor copper: ", "转子铜耗：") + watts(v(row["rotor_copper_loss"])), v(row["rotor_copper_loss"]), ROTOR),
              (T("Friction and windage: ", "摩擦与通风损耗：") + watts(v(row["friction_loss"])), v(row["friction_loss"]), FRICTION)]
    height = 6.0 + 2 * step + 2 * (step * 1.25) + 7 * (step + thick + gap) + 4.0
    fig = Figure(height,
                 T("More slip brings more power to the shaft, and leaves a growing share of it in the two windings",
                   "转差率越大，到达转轴的功率越多，留在两个绕组里的份额也越大"),
                 T(f"The induction machine of the course drive at {supply()[0]} and {supply()[1]}: the power at three places on its way, and the four losses; all values assumed",
                   f"课程传动系统的感应电机，{supply()[0]}、{supply()[1]}：功率在沿途三处的数值，以及四项损耗；全部为假设值"),
                 T(f"Drawn at a slip of {slip_text(slip)}, where the rotor turns at {rpm(v(row['speed']))}, the current is {amps(row)} and the "
                   f"efficiency {pct(v(row['efficiency']))}. Three bars on one scale of power show {kw(v(row['input_power']))} at the terminals, "
                   f"{kw(v(row['air_gap_power']))} across the air gap and {kw(v(row['shaft_power']))} at the shaft. Four bars on one scale of "
                   f"loss show what leaves on the way: {watts(v(row['core_loss']))} in the core, {watts(v(row['stator_copper_loss']))} in the "
                   f"copper of the stator, {watts(v(row['rotor_copper_loss']))} in the copper of the rotor and {watts(v(row['friction_loss']))} "
                   f"of friction and windage. The scales are the same at every slip.",
                   f"图中转差率为 {slip_text(slip)}，此时转子转速 {rpm(v(row['speed']))}，电流 {amps(row)}，效率 {pct(v(row['efficiency']))}。"
                   f"同一功率标尺上的三条横条分别是端子处的 {kw(v(row['input_power']))}、穿过气隙的 {kw(v(row['air_gap_power']))} 和转轴处的 "
                   f"{kw(v(row['shaft_power']))}。同一损耗标尺上的四条横条是沿途分出的损耗：铁耗 {watts(v(row['core_loss']))}，定子铜耗 "
                   f"{watts(v(row['stator_copper_loss']))}，转子铜耗 {watts(v(row['rotor_copper_loss']))}，摩擦与通风损耗 {watts(v(row['friction_loss']))}。"
                   f"各个转差率下标尺相同。"),
                 fixed=True)
    head = [T("Slip: ", "转差率：") + slip_text(slip), T("Speed: ", "转速：") + rpm(v(row["speed"])),
            T("Current: ", "电流：") + amps(row), T("Efficiency: ", "效率：") + pct(v(row["efficiency"]))]
    y = 6.0
    for k, text in enumerate(head):
        fig.text(8 if k % 2 == 0 else 228, y + (k // 2 + 0.8) * step, text)
    y += 2 * step + step * 0.45
    left, full = 8.0, 424.0

    def group(title: str) -> None:
        nonlocal y
        fig.text(left, y + step * 0.6, title, "s secf")
        y += step * 0.8

    def bar(text: str, share: float, cls: str) -> None:
        nonlocal y
        fig.text(left, y + step * 0.75, text)
        y += step
        fig.rect(left, y, full, thick, "neutral f", 2)
        fig.fill_rect(left, y, max(full * share, 1.0), thick, cls, 2)
        y += thick + gap

    group(T(f"Power on its way; a full bar is {num(top_power / 1e3, 0, 'kW')}", f"沿途各处的功率；整条为 {num(top_power / 1e3, 0, 'kW')}"))
    for text, value in powers:
        bar(text, max(value, 0.0) / top_power, "secf")
    group(T(f"Losses; a full bar is {watts(top_loss)}", f"损耗；整条为 {watts(top_loss)}"))
    for text, value, colour in losses:
        bar(text, value / top_loss, colour)
    fig.note(T(f"Rated: slip {pct(v(rated['slip']), 2)}, {amps(rated)}. At a larger slip the machine carries more than its rated current.",
               f"额定点：转差率 {pct(v(rated['slip']), 2)}，{amps(rated)}。转差率更大时，电机的电流超过额定电流。"))
    return fig


def flow_step(slip: float) -> dict:
    row = slip_row(slip)
    return {
        "number": round(100.0 * slip, 4),      # the rated slip is found by a solver: its last digits differ between machines
        "value": both(lambda: slip_text(slip)),
        "alt": both(lambda: T(
            f"At a slip of {slip_text(slip)} the machine takes {kw(v(row['input_power']))} at {amps(row)}; {kw(v(row['air_gap_power']))} cross "
            f"the air gap and {kw(v(row['shaft_power']))} reach the shaft, an efficiency of {pct(v(row['efficiency']))}. The losses: core "
            f"{watts(v(row['core_loss']))}, stator copper {watts(v(row['stator_copper_loss']))}, rotor copper {watts(v(row['rotor_copper_loss']))}, "
            f"friction and windage {watts(v(row['friction_loss']))}.",
            f"转差率为 {slip_text(slip)} 时，电机在 {amps(row)} 下吸收 {kw(v(row['input_power']))}；{kw(v(row['air_gap_power']))} 穿过气隙，"
            f"{kw(v(row['shaft_power']))} 到达转轴，效率 {pct(v(row['efficiency']))}。各项损耗：铁耗 {watts(v(row['core_loss']))}，定子铜耗 "
            f"{watts(v(row['stator_copper_loss']))}，转子铜耗 {watts(v(row['rotor_copper_loss']))}，摩擦与通风损耗 {watts(v(row['friction_loss']))}。")),
        "readouts": [
            {"label": both(lambda: T("Shaft power", "转轴功率")), "value": both(lambda: kw(v(row["shaft_power"])))},
            {"label": both(lambda: T("Efficiency", "效率")), "value": both(lambda: pct(v(row["efficiency"])))},
            {"label": both(lambda: T("Current", "电流")), "value": both(lambda: amps(row))},
        ],
    }


# ---- figure 5: current, power factor and efficiency against the slip
def fig_curves() -> Figure:
    rows, r = R()["curve"], R()["rated"]
    s_rated, i_rated = 100.0 * v(r["slip"]), v(r["stator_current"])
    first, last = (100.0 * v(R()["against_slip"][k]["slip"]) for k in (0, -1))
    low, high = (lab.point(s / 100.0) for s in (1.0, 5.0))
    tall = 120.0 if narrow() else 92.0
    gap = size("small") * 2.4
    top = 14.0
    fig = Figure(top + tall + gap + tall + size("small") * 2.0,
                 T("Below the rated slip the power factor is poor; above it the current and the losses grow fast",
                   "低于额定转差率时功率因数差；高于额定转差率时电流和损耗迅速增大"),
                 T(f"The induction machine of the course drive at {supply()[0]} and {supply()[1]}, against the slip in per cent. Above: stator current in A. Below: power factor and efficiency",
                   f"课程传动系统的感应电机，{supply()[0]}、{supply()[1]}，横轴为转差率（%）。上：定子电流（A）。下：功率因数和效率"),
                 T(f"Two plots against the slip from {first:g} to {last:g} per cent, with a dashed line at the rated slip of {pct(v(r['slip']), 2)}. "
                   f"Above, the stator current: it starts near {num(v(lab.point(first / 100.0)['stator_current']), 0, 'A')}, the current that "
                   f"magnetises the machine, passes the rated {num(i_rated, 1, 'A')} at the rated slip and grows almost in a straight line to "
                   f"{num(v(lab.point(last / 100.0)['stator_current']), 1, 'A')}. Below, the power factor climbs steeply to "
                   f"{num(v(r['power_factor']), 3)} at the rated slip and then flattens; the efficiency rises quickly, is highest, "
                   f"{pct(v(R()['best_efficiency']['efficiency']))}, a little below the rated slip, is {pct(v(r['efficiency']))} at the rated slip "
                   f"and falls steadily beyond it.",
                   f"两幅随转差率变化的曲线，转差率从 {first:g} % 到 {last:g} %，额定转差率 {pct(v(r['slip']), 2)} 处有一条虚线。"
                   f"上图是定子电流：起点约 {num(v(lab.point(first / 100.0)['stator_current']), 0, 'A')}，这是使电机励磁的电流；在额定转差率处为额定值 "
                   f"{num(i_rated, 1, 'A')}，之后几乎沿直线增大到 {num(v(lab.point(last / 100.0)['stator_current']), 1, 'A')}。"
                   f"下图中，功率因数迅速上升，在额定转差率处为 {num(v(r['power_factor']), 3)}，之后趋于平缓；效率上升很快，"
                   f"在略低于额定转差率处最高，为 {pct(v(R()['best_efficiency']['efficiency']))}，额定转差率处为 {pct(v(r['efficiency']))}，此后持续下降。"))
    upper = Plot(fig, 46, top, 372, tall, (0.0, last), (0.0, 40.0))
    upper.grid([0.0, 10.0, 20.0, 30.0, 40.0], ["0", "10", "20", "30", unit("40", "A")])
    lower = Plot(fig, 46, top + tall + gap, 372, tall, (0.0, last), (0.3, 1.0))
    lower.grid([0.4, 0.6, 0.8, 1.0], ["0.4", "0.6", "0.8", "1"], zero=False)
    ticks = [0.0, 2.0, 4.0, 6.0, 8.0, 10.0]
    for plot in (upper, lower):
        for x in ticks:
            fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
        fig.line(plot.px(s_rated), plot.y, plot.px(s_rated), plot.y + plot.h, "sec dash")
    lower.xticks(ticks, ["0", "2", "4", "6", "8", "10 %"])
    xs = [100.0 * v(row["slip"]) for row in rows]
    upper.curve([(upper.xr[0], i_rated), (s_rated, i_rated)], "sec dash")
    upper.curve(list(zip(xs, (v(row["stator_current"]) for row in rows))), "s1 thick")
    upper.marker(s_rated, i_rated, "s1f")
    upper.label(s_rated, i_rated, num(i_rated, 1, "A"), "start", units(8), size("small") * 1.3)
    upper.label(s_rated, 40.0, T("rated: ", "额定：") + pct(v(r["slip"]), 2), "start", units(5), size("small") * 1.1, "s secf")
    lower.curve(list(zip(xs, (v(row["power_factor"]) for row in rows))), "s2 thick")
    lower.curve(list(zip(xs, (v(row["efficiency"]) for row in rows))), "s3 thick")
    lower.marker(s_rated, v(r["power_factor"]), "s2f")
    lower.marker(s_rated, v(r["efficiency"]), "s3f")
    lower.label(s_rated, v(r["efficiency"]), pct(v(r["efficiency"])), "end", -units(7), -size("small") * 0.7)
    lower.label(s_rated, v(r["power_factor"]), num(v(r["power_factor"]), 3), "start", units(8), size("small") * 1.5)
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("stator current", "定子电流")), ("line", "s2", T("power factor", "功率因数")),
                ("line", "s3", T("efficiency (1 is 100 %)", "效率（1 即 100 %）")), ("dash", "sec", T("rated slip, rated current", "额定转差率、额定电流"))])
    fig.note(T(f"At {slip_text(v(low['slip']))} slip: {amps(low)}, power factor {num(v(low['power_factor']), 3)}. At {slip_text(v(high['slip']))}: "
               f"{amps(high)}, efficiency {pct(v(high['efficiency']))}.",
               f"转差率 {slip_text(v(low['slip']))} 时：{amps(low)}，功率因数 {num(v(low['power_factor']), 3)}。{slip_text(v(high['slip']))} 时："
               f"{amps(high)}，效率 {pct(v(high['efficiency']))}。"))
    return fig


# ---- figure 6: the speed of the nameplate between the synchronous speeds
def fig_speeds() -> Figure:
    plate = R()["nameplate"]
    lines_, read = plate["lines"], plate["read_from_the_lines"]
    speed, sync = v(lines_["speed"]), v(read["synchronous_speed"])
    others = plate["synchronous_speeds"]
    hertz = num(v(lines_["frequency"]), 0, "Hz")
    step = line(1.5)
    y_axis = 16.0 + 2 * step
    y_zoom = y_axis + (4.6 if not narrow() else 4.2) * step + 26.0
    fig = Figure(y_zoom + 5 * step,
                 T("The speed on a nameplate lies just below a synchronous speed: that tells the poles, and the gap is the slip",
                   "铭牌上的转速略低于某个同步转速：由此可知极数，差值就是转差"),
                 T(f"The synchronous speeds of a {hertz} supply in rpm and the speed of the assumed nameplate. Below: the same axis, enlarged near that speed",
                   f"{hertz} 电源下的各个同步转速（rpm）与假设铭牌上的转速。下：同一坐标轴在该转速附近的放大"),
                 T(f"An axis of speed from zero to {rpm(max(v(o['speed']) for o in others))} with marks at the synchronous speeds of a {hertz} "
                   f"supply: " + ", ".join(f"{rpm(v(o['speed']))} for {o['poles']} poles" for o in others) + f". A dot at {rpm(speed)}, the "
                   f"speed of the nameplate, sits just below the mark of {read['poles']} poles. A second axis enlarges the range near it: the "
                   f"dot at {rpm(speed)} and the mark at {rpm(sync)} are {rpm(v(read['slip_speed']))} apart, a slip of {pct(v(read['slip']), 2)}.",
                   f"一条从零到 {rpm(max(v(o['speed']) for o in others))} 的转速轴，标出 {hertz} 电源下的同步转速："
                   + "，".join(f"{o['poles']} 极为 {rpm(v(o['speed']))}" for o in others) + f"。{rpm(speed)} 处的圆点是铭牌转速，紧挨在 {read['poles']} "
                   f"极的标记下方。第二条轴把这附近放大：{rpm(speed)} 处的圆点与 {rpm(sync)} 处的标记相距 {rpm(v(read['slip_speed']))}，"
                   f"即转差率 {pct(v(read['slip']), 2)}。"))
    top_speed = max(v(o["speed"]) for o in others)
    whole = Plot(fig, 46, y_axis - 10.0, 372, 10.0, (0.0, top_speed * 1.04), (0.0, 1.0))
    base = whole.y + whole.h
    fig.line(whole.x, base, whole.x + whole.w, base, "ink")
    fig.text(6, base - step * 0.9, T("poles", "极数"), "s secf")
    fig.text(6, base + size("small") * 1.25, "rpm", "s secf")
    for o in others:
        x = whole.px(v(o["speed"]))
        fig.line(x, base - units(7), x, base + units(4), "ink")
        fig.text(x, base - step * 0.9, str(o["poles"]), "s", "middle")
    whole.xticks([v(o["speed"]) for o in others], [num(v(o["speed"]), 0) for o in others])
    fig.dot(whole.px(speed), base, "s2f")
    span = 0.1 * sync                                   # the enlarged range: a tenth of the synchronous speed, round it
    zoom = Plot(fig, 46, y_zoom - 10.0, 372, 10.0, (sync - span, sync + 0.2 * span), (0.0, 1.0))
    floor = zoom.y + zoom.h
    for edge, target in ((sync - span, zoom.x), (sync + 0.2 * span, zoom.x + zoom.w)):
        fig.line(whole.px(edge), base + size("small") * 1.7, target, floor - step * 2.3, "sec thin dash")
    fig.line(zoom.x, floor, zoom.x + zoom.w, floor, "ink")
    marks = [sync - span, sync - span / 2.0, sync]
    for value in marks:
        fig.line(zoom.px(value), floor - units(7 if value == sync else 4), zoom.px(value), floor + units(4), "ink")
    zoom.xticks(marks, [num(value, 0) for value in marks[:-1]] + [rpm(sync)])
    lift = floor - step * 1.0
    fig.line(zoom.px(speed), lift, zoom.px(sync), lift, "s2 thick")
    for value in (speed, sync):
        fig.line(zoom.px(value), lift - units(4), zoom.px(value), lift + units(4), "s2")
    fig.text((zoom.px(speed) + zoom.px(sync)) / 2.0, lift - units(6), rpm(v(read["slip_speed"])), "s", "middle")
    fig.text(zoom.px(speed) - units(8), floor - units(8), rpm(speed), "s", "end")
    fig.dot(zoom.px(speed), floor, "s2f")
    y = floor + size("small") * 1.25 + step * 1.5
    for text in (T(f"Just below {rpm(sync)}: {read['poles']} poles", f"略低于 {rpm(sync)}：{read['poles']} 极"),
                 T(f"Slip: {rpm(v(read['slip_speed']))} of {rpm(sync)}, {pct(v(read['slip']), 2)}", f"转差率：{rpm(sync)} 中的 {rpm(v(read['slip_speed']))}，即 {pct(v(read['slip']), 2)}")):
        fig.text(6, y, text)
        y += step
    fig.note(T(f"The circuit has a slip of {pct(v(R()['rated']['slip']), 2)}; the nameplate gives the speed as a whole number of rpm.",
               f"电路算出的转差率是 {pct(v(R()['rated']['slip']), 2)}；铭牌上的转速取整到 1 rpm。"))
    return fig


FIGURES = {
    "md08-circuit": fig_circuit,
    "md08-slip": fig_slip,
    "md08-split": fig_split,
    "md08-flow": fig_flow,
    "md08-curves": fig_curves,
    "md08-speeds": fig_speeds,
}

INTERACTIVE = {
    "md08-flow": {
        "parameter": {"id": "slip", "kind": "range", "label": lambda: T("Slip", "转差率")},
        "steps": lab.slips(), "default": lab.rated_slip(), "frame": fig_flow, "describe": flow_step,
    },
}
