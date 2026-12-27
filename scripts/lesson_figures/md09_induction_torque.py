"""Figures of the lesson induction-machine-torque-speed-and-starting (md09-*), drawn from labs/machines-and-drives/md_induction_torque.py.

The torque-speed curve of the induction machine of the course drive with its three marked points (the key picture),
the Thevenin equivalent seen by the rotor and the two tests as circuits through the schematic kit, the curve for a
rotor resistance (md09-rotor-resistance, which can be stepped through on the website), the curve over its three
regions, and the current of a start at two voltages. Original drawings; nothing here is traced or redrawn from a
book, paper, datasheet or website. Every number is computed by the lab.
"""
from __future__ import annotations

import functools

import md_induction_torque as lab
from figure_tools import MINUS, OMEGA, Figure, Plot, Schematic, T, both, narrow, num, size, sym, unit, units, v

OUT = "assets/machines-and-drives/dc-and-ac-machines"
PREFIX = "md09-"
drive = lab.drive
PRIME = "\u2032"
SYNC = lab.rpm_of(0.0)                     # rpm
TORQUE_TOP = 180.0                         # N m: the top of the torque axis, the same in every frame
SPEED_TICKS = [0.0, 500.0, 1000.0, 1500.0]


@functools.lru_cache(maxsize=None)
def R() -> dict:
    return lab.analyse()


def line(factor: float = 1.5) -> float:
    return size("text") * factor


def pct(share: float, digits: int = 1) -> str:
    return num(100.0 * share, digits, "%")


def ohm(value: float, digits: int = 2) -> str:
    return num(value, digits, OMEGA)


def nm(value: float, digits: int = 1) -> str:
    return num(value + 0.0, digits, "N m")


def amp(value: float, digits: int = 1) -> str:
    return num(value, digits, "A")


def rotor_r() -> str:
    return sym("R", "r", PRIME)


def lines_below(fig: Figure, rows: list[str], gap: float = 1.7) -> None:
    """Lines of text under a schematic, each short enough for the narrow edition."""
    y = fig.bottom + line(gap)
    for row in rows:
        fig.text(6, y, row, "", raw=True)
        y += line(1.5)


def curve(rotor_resistance: float, voltage: float, slip_from: float, slip_to: float, points: int = 300, what: str = "torque") -> list[tuple[float, float]]:
    """(speed in rpm, torque in N m or current in A) from one slip to another; at synchronous speed the torque is zero."""
    out = []
    for k in range(points + 1):
        slip = slip_from + (slip_to - slip_from) * k / points
        if abs(slip) < 1e-9:
            out.append((SYNC, 0.0 if what == "torque" else lab.point(1e-9, rotor_resistance, voltage)["stator_current"]))
        elif what == "torque":
            out.append((lab.rpm_of(slip), lab.torque(slip, rotor_resistance, voltage)))
        else:
            out.append((lab.rpm_of(slip), lab.point(slip, rotor_resistance, voltage)["stator_current"]))
    return out


def speed_axis(fig: Figure, plot: Plot) -> None:
    for x in SPEED_TICKS:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    plot.xticks(SPEED_TICKS, ["0", "500", "1000", "1500 rpm"])


# ---- figure 1: the key picture
def fig_curve() -> Figure:
    d = R()
    rated, top, start = d["rated"], d["breakdown"], d["starting"]
    fig = Figure(232.0, T("From standstill the torque rises to the breakdown torque, then falls steeply to zero",
                          "从静止起转矩上升到最大转矩，然后陡降到零"),
                 T(f"Induction machine of the course drive at {num(v(d['inputs']['voltage']), 0, 'V')}, {num(v(d['inputs']['frequency']), 0, 'Hz')}: air-gap torque in N m against the speed in rpm; all values assumed",
                   f"课程传动系统的感应电机，{num(v(d['inputs']['voltage']), 0, 'V')}、{num(v(d['inputs']['frequency']), 0, 'Hz')}：气隙转矩（N m）随转速（rpm）的变化；全部为假设值"),
                 T(f"A curve of the torque against the speed from standstill to the synchronous speed of {SYNC:.0f} rpm. It starts at {nm(v(start['torque']))} "
                   f"at standstill, rises to the breakdown torque of {nm(v(top['torque']), 0)} at {num(v(top['speed']), 0, 'rpm')}, a slip of {pct(v(top['slip']))}, "
                   f"and falls steeply through the rated point, {nm(v(rated['torque']))} at {num(v(rated['speed']), 0, 'rpm')}, to zero at synchronous speed. "
                   f"Three dots mark the start, the breakdown and the rated point.",
                   f"转矩随转速变化的曲线，从静止到同步转速 {SYNC:.0f} rpm。静止时为 {nm(v(start['torque']))}，在 {num(v(top['speed']), 0, 'rpm')}"
                   f"（转差率 {pct(v(top['slip']))}）处升到最大转矩 {nm(v(top['torque']), 0)}，随后陡降，经过额定点（{num(v(rated['speed']), 0, 'rpm')}、"
                   f"{nm(v(rated['torque']))}），在同步转速处降到零。三个圆点标出起动点、最大转矩点和额定点。"))
    plot = Plot(fig, 46, 12, 372, 185.0 if narrow() else 150.0, (0.0, SYNC), (0.0, TORQUE_TOP))
    plot.grid([0.0, 50.0, 100.0, 150.0], ["0", "50", "100", unit("150", "N m")])
    speed_axis(fig, plot)
    plot.curve(curve(drive.IM_RR, drive.IM_VOLTAGE, 1.0, 0.0), "s1 thick")
    plot.marker(0.0, v(start["torque"]), "s1f")
    plot.marker(v(top["speed"]), v(top["torque"]), "s1f")
    plot.marker(v(rated["speed"]), v(rated["torque"]), "s1f")
    plot.label(0.0, v(start["torque"]), T("start: ", "起动：") + nm(v(start["torque"])), "start", units(8), size("small") * 1.5)
    plot.label(v(top["speed"]), v(top["torque"]), T("breakdown: ", "最大转矩：") + nm(v(top["torque"]), 0), "end", units(4), -size("small") * 0.8)
    plot.label(v(rated["speed"]), v(rated["torque"]), T("rated", "额定点"), "end", -units(9), size("small") * 0.35)
    fig.cursor = size("small") * 0.9
    fig.note(T(f"Breakdown at {num(v(top['speed']), 0, 'rpm')}, a slip of {pct(v(top['slip']))}. Rated point: {nm(v(rated['torque']))} at {num(v(rated['speed']), 0, 'rpm')}.",
               f"最大转矩出现在 {num(v(top['speed']), 0, 'rpm')}，转差率 {pct(v(top['slip']))}。额定点：{num(v(rated['speed']), 0, 'rpm')}、{nm(v(rated['torque']))}。"))
    return fig


# ---- figure 2: the Thevenin equivalent
def fig_thevenin() -> Figure:
    d = R()
    th = d["thevenin"]
    volts, r_th, x_th = num(v(th["voltage"]), 1, "V"), ohm(v(th["resistance"])), ohm(v(th["reactance"]))
    x_lr = ohm(v(d["inputs"]["rotor_leakage_reactance"]))
    fig = Figure(196.0, T("Seen from the rotor, supply and stator are one source behind one impedance",
                          "从转子看进去，电源和定子就是一个电压源串一个阻抗"),
                 T("Thevenin equivalent of the supply, the stator winding and the magnetising branch, with the rotor branch connected to it; one phase, rotor referred to the stator",
                   "电源、定子绕组和励磁支路的戴维南等效电路，接上转子支路；一相，转子折算到定子"),
                 T(f"A circuit of one loop. An AC source of {volts} at the left feeds, in the upper line, a resistor of {r_th} and an inductor of {x_th}: "
                   f"the Thevenin impedance. A dashed outline holds these three parts. Outside it follow the rotor leakage reactance of {x_lr} in the upper line "
                   f"and, at the right, a resistor whose value is the rotor resistance divided by the slip, which closes the loop.",
                   f"一个单回路电路。左侧 {volts} 的交流电压源，经上面一条线里 {r_th} 的电阻和 {x_th} 的电感供电，这两个元件是戴维南阻抗。"
                   f"虚线框把这三个元件围在一起。框外，上面一条线里接着 {x_lr} 的转子漏电抗，右侧是数值为转子电阻除以转差率的电阻，它把回路闭合。"))
    sch = Schematic(fig, y=30.0)
    source = sch.part("source_ac", (3, 5), label=sym("V", "th"), side="left")
    r = sch.part("resistor", (8, 2), "left", label=sym("R", "th"))
    x = sch.part("inductor", (14, 2), "left", label=sym("X", "th"))
    xr = sch.part("inductor", (22, 2), "left", label=sym("X", "lr", PRIME))
    rr = sch.part("resistor", (27, 5), label=sym("R", "r", PRIME + "/") + sym("s"), side="right")
    sch.wire(source.pin("p"), (3, 2), r.pin("a"))
    sch.wire(r.pin("b"), x.pin("a"))
    sch.wire(x.pin("b"), xr.pin("a"))
    sch.wire(xr.pin("b"), (27, 2), rr.pin("a"))
    sch.wire(rr.pin("b"), (27, 8), (3, 8), source.pin("n"))
    sch.frame(-1.5, -1.5, 17.5, 9.5, T("supply, stator, magnetising branch", "电源、定子、励磁支路"))
    sch.arrow((18.5, 1), (20.5, 1), label=sym("I", "r", PRIME), side="above")
    sch.draw()
    lines_below(fig, [
        sym("V", "th") + f" = {volts}, " + sym("R", "th") + f" = {r_th}, " + sym("X", "th") + f" = {x_th}",
        sym("X", "lr", PRIME) + f" = {x_lr}, " + rotor_r() + f" = {ohm(v(d['inputs']['design_rotor_resistance']))}",
    ])
    fig.note(T("The core-loss resistance lies across the terminals: it draws current from the supply and has no part in the torque.",
               "铁耗电阻跨接在端子上：它从电源取电流，与转矩无关。"))
    return fig


# ---- figure 3 (interactive): the curve for a rotor resistance
def resistance_row(rotor_resistance: float) -> dict:
    return next(row for row in R()["against_rotor_resistance"] if abs(v(row["rotor_resistance"]) - rotor_resistance) < 1e-9)


def fig_rotor_resistance(rotor_resistance: float = drive.IM_RR) -> Figure:
    d, row = R(), resistance_row(rotor_resistance)
    top = v(row["breakdown_torque"])
    design = ohm(drive.IM_RR)
    at_design = abs(rotor_resistance - drive.IM_RR) < 1e-9
    head = 4 * line() if narrow() else 2 * line()
    y0 = 8.0 + head + size("small") * 1.2
    tall = 170.0 if narrow() else 150.0
    fig = Figure(y0 + tall + size("small") * 2.0,
                 T("More rotor resistance moves the breakdown towards standstill and leaves its torque alone",
                   "转子电阻增大，最大转矩点移向静止，而最大转矩不变"),
                 T(f"Air-gap torque in N m against the speed in rpm at {num(v(d['inputs']['voltage']), 0, 'V')}, for one rotor resistance; dashed: the design; dotted: the breakdown torque",
                   f"{num(v(d['inputs']['voltage']), 0, 'V')} 时气隙转矩（N m）随转速（rpm）的变化，对应一个转子电阻；虚线：设计值；点线：最大转矩"),
                 T(f"Drawn for a rotor resistance of {ohm(rotor_resistance)}. Lines of text give the slip at breakdown, {pct(v(row['breakdown_slip']))}, the starting "
                   f"torque, {nm(v(row['starting_torque']))}, and the starting current, {amp(v(row['starting_current']))}. The torque curve runs from "
                   f"standstill to synchronous speed and peaks at {num(v(row['breakdown_speed']), 0, 'rpm')}; its peak touches a dotted level line at the "
                   f"breakdown torque of {nm(top, 0)}, which is the same for every rotor resistance. "
                   + ("The curve shown is that of the design. " if at_design else f"A dashed curve is the same circuit with the {design} of the design. ")
                   + "Dots mark the breakdown and the start. The circuit is that of the course machine; a wound-rotor machine with the same circuit could "
                     "have its rotor resistance changed like this.",
                   f"图中转子电阻为 {ohm(rotor_resistance)}。几行文字给出临界转差率 {pct(v(row['breakdown_slip']))}、起动转矩 {nm(v(row['starting_torque']))} "
                   f"和起动电流 {amp(v(row['starting_current']))}。转矩曲线从静止画到同步转速，在 {num(v(row['breakdown_speed']), 0, 'rpm')} 处达到峰值；"
                   f"峰值碰到一条水平点线，即最大转矩 {nm(top, 0)}，它对每个转子电阻都相同。"
                   + ("图中的曲线就是设计值的曲线。" if at_design else f"虚线曲线是同一电路在设计值 {design} 时的曲线。")
                   + "圆点标出最大转矩点和起动点。电路是课程电机的电路；等效电路相同的绕线转子电机可以这样改变转子电阻。"),
                 fixed=True)
    rows = [T("Rotor resistance: ", "转子电阻：") + ohm(rotor_resistance), T("Slip at breakdown: ", "临界转差率：") + pct(v(row["breakdown_slip"])),
            T("Starting torque: ", "起动转矩：") + nm(v(row["starting_torque"])), T("Starting current: ", "起动电流：") + amp(v(row["starting_current"]))]
    for k, text in enumerate(rows):
        if narrow():
            fig.text(8, 8.0 + (k + 0.8) * line(), text)
        else:
            fig.text(46 if k % 2 == 0 else 236, 8.0 + (k // 2 + 0.8) * line(), text)
    plot = Plot(fig, 46, y0, 372, tall, (0.0, SYNC), (0.0, TORQUE_TOP))
    plot.grid([0.0, 50.0, 100.0, 150.0], ["0", "50", "100", unit("150", "N m")])
    speed_axis(fig, plot)
    fig.line(plot.x, plot.py(top), plot.x + plot.w, plot.py(top), "sec dot")
    plot.label(SYNC, top, T("breakdown torque: ", "最大转矩：") + nm(top, 0), "end", -units(4), -size("small") * 0.75, "s secf")
    if not at_design:                      # at the design value the dashed curve would lie hidden under the solid one
        plot.curve(curve(drive.IM_RR, v(d["inputs"]["voltage"]), 1.0, 0.0), "sec dash")
    plot.curve(curve(rotor_resistance, v(d["inputs"]["voltage"]), 1.0, 0.0), "s1 thick")
    plot.marker(v(row["breakdown_speed"]), top, "s1f")
    plot.marker(0.0, v(row["starting_torque"]), "s1f")
    fig.cursor = size("small") * 0.9
    base = fig.cursor
    level = ("line", "sec dot", T("breakdown torque", "最大转矩"))
    if at_design:
        fig.legend([("line", "s1", T("this curve is the design's, ", "此曲线即设计值 ") + design), level])
    else:
        fig.legend([("line", "s1", T("this rotor resistance", "当前转子电阻")), ("dash", "sec", T("the design, ", "设计值 ") + design), level])
    fig.cursor = max(fig.cursor, base + (2 if narrow() else 1) * size("small") * 1.55 + size("small") * 0.4)      # one height for every frame
    return fig


def resistance_step(rotor_resistance: float) -> dict:
    row = resistance_row(rotor_resistance)
    return {
        "number": rotor_resistance,
        "value": both(lambda: ohm(rotor_resistance)),
        "alt": both(lambda: T(
            f"With a rotor resistance of {ohm(rotor_resistance)} the breakdown torque of {nm(v(row['breakdown_torque']), 0)} lies at a slip of "
            f"{pct(v(row['breakdown_slip']))}, which is {num(v(row['breakdown_speed']), 0, 'rpm')}. The start gives {nm(v(row['starting_torque']))} at "
            f"{amp(v(row['starting_current']))}.",
            f"转子电阻为 {ohm(rotor_resistance)} 时，最大转矩 {nm(v(row['breakdown_torque']), 0)} 出现在转差率 {pct(v(row['breakdown_slip']))} 处，"
            f"即 {num(v(row['breakdown_speed']), 0, 'rpm')}。起动转矩为 {nm(v(row['starting_torque']))}，起动电流为 {amp(v(row['starting_current']))}。")),
        "readouts": [
            {"label": both(lambda: T("Slip at breakdown", "临界转差率")), "value": both(lambda: pct(v(row["breakdown_slip"])))},
            {"label": both(lambda: T("Starting torque", "起动转矩")), "value": both(lambda: nm(v(row["starting_torque"])))},
            {"label": both(lambda: T("Starting current", "起动电流")), "value": both(lambda: amp(v(row["starting_current"])))},
        ],
    }


# ---- figure 4: the three regions
def fig_regions() -> Figure:
    d = R()
    top, gen, brake = d["breakdown"], d["regions"]["generator"], d["regions"]["brake"]
    low, high = lab.rpm_of(2.0), lab.rpm_of(-1.0)
    fig = Figure(300.0, T("One curve, three regions: brake, motor and generator",
                          "一条曲线，三个区域：反接制动、电动机和发电机"),
                 T(f"Air-gap torque in N m against the speed in rpm, from a slip of 2 at the left to a slip of {MINUS}1 at the right; positive torque acts in the direction of the field",
                   f"气隙转矩（N m）随转速（rpm）的变化，左端转差率为 2，右端为 {MINUS}1；正转矩与旋转磁场同方向"),
                 T(f"A curve of the torque against the speed from {MINUS}{abs(low):.0f} rpm to {high:.0f} rpm in three shaded or plain regions. Left of standstill, the "
                   f"brake region: the rotor turns against the field, the slip is above 1 and the torque stays positive, {nm(v(brake['torque']))} at the left end. "
                   f"Between standstill and the synchronous speed of {SYNC:.0f} rpm, the motor region, with the breakdown torque of {nm(v(top['torque']), 0)}. Right of "
                   f"synchronous speed, the generator region: the slip is negative and so is the torque, down to {nm(v(gen['breakdown_torque']), 0)} at "
                   f"{num(v(gen['breakdown_speed']), 0, 'rpm')}.",
                   f"转矩随转速变化的曲线，从 {MINUS}{abs(low):.0f} rpm 到 {high:.0f} rpm，分为三个区域。静止点左侧是反接制动区：转子逆着旋转磁场转动，"
                   f"转差率大于 1，转矩仍为正，左端为 {nm(v(brake['torque']))}。静止与同步转速 {SYNC:.0f} rpm 之间是电动机区，最大转矩为 {nm(v(top['torque']), 0)}。"
                   f"同步转速右侧是发电机区：转差率为负，转矩也为负，在 {num(v(gen['breakdown_speed']), 0, 'rpm')} 处低至 {nm(v(gen['breakdown_torque']), 0)}。"))
    plot = Plot(fig, 46, 12, 372, 250.0 if narrow() else 190.0, (low, high), (-300.0, 200.0))
    plot.band(low, 0.0, "t2")
    plot.band(SYNC, high, "t1")
    plot.grid([-200.0, -100.0, 0.0, 100.0, 200.0], [f"{MINUS}200", f"{MINUS}100", "0", "100", unit("200", "N m")])
    ticks = [low, 0.0, SYNC, high]
    for x in ticks:
        fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    plot.xticks(ticks, [f"{MINUS}{abs(low):.0f}", "0", f"{SYNC:.0f}", f"{high:.0f} rpm"])
    plot.curve(curve(drive.IM_RR, drive.IM_VOLTAGE, 2.0, -1.0, 600), "s1 thick")
    plot.marker(v(top["speed"]), v(top["torque"]), "s1f")
    plot.marker(v(gen["breakdown_speed"]), v(gen["breakdown_torque"]), "s1f")
    plot.label(v(gen["breakdown_speed"]), v(gen["breakdown_torque"]), nm(v(gen["breakdown_torque"]), 0), "start", units(8), size("small") * 0.35)
    plot.label(v(top["speed"]), v(top["torque"]), nm(v(top["torque"]), 0), "end", -units(2), -size("small") * 0.8)
    names = [(0.5 * low, T("brake", "反接制动"), sym("s") + " &gt; 1"), (0.5 * SYNC, T("motor", "电动机"), "0 &lt; " + sym("s") + " &lt; 1"),
             (0.5 * (SYNC + high), T("generator", "发电机"), sym("s") + " &lt; 0")]
    for x, name, slip in names:
        low_half = x > SYNC
        y = -240.0 if not low_half else 175.0
        plot.label(x, y, name, "middle", 0.0, 0.0)
        plot.label(x, y, slip, "middle", 0.0, size("small") * 1.4, "s secf")
    fig.cursor = size("small") * 0.9
    fig.note(T(f"At a slip of 2: {nm(v(brake['torque']))} of braking torque at {amp(v(brake['current']))}.",
               f"转差率为 2 时，电机以 {nm(v(brake['torque']))} 制动，电流为 {amp(v(brake['current']))}。"))
    return fig


# ---- figure 5: the current of a start
def fig_starting() -> Figure:
    d = R()
    start, low, rated = d["starting"], d["reduced_voltage_start"], d["rated"]
    full_v, low_v = num(v(start["voltage"]), 0, "V"), num(v(low["voltage"]), 0, "V")
    top = d["breakdown"]
    left = amp(v(top["current"]))
    fig = Figure(232.0, T(f"The current falls slowly at first: {left} are left at the speed of the breakdown torque",
                          f"电流起初下降很慢：到最大转矩对应的转速时还有 {left}"),
                 T(f"Stator current in A (RMS) against the speed in rpm during a start, at {full_v} and at {low_v} line-to-line; dashed: the rated current",
                   f"起动过程中定子电流（A，有效值）随转速（rpm）的变化，线电压分别为 {full_v} 和 {low_v}；虚线：额定电流"),
                 T(f"Two curves of the stator current against the speed from standstill to synchronous speed. At {full_v} the current is {amp(v(start['current']))} at "
                   f"standstill, is still {left} at the {num(v(top['speed']), 0, 'rpm')} of the breakdown torque, where a dot marks it, and falls steeply near "
                   f"synchronous speed. Both voltages are line-to-line. At {low_v}, a reduced voltage such as an autotransformer gives, the curve has the same shape and starts at "
                   f"{amp(v(low['current']))}. A dashed level line marks the rated current of {amp(v(rated['current']), 2)}; both curves cross it only close to "
                   f"synchronous speed.",
                   f"两条定子电流随转速变化的曲线，从静止到同步转速。{full_v} 时，静止时电流为 {amp(v(start['current']))}，到最大转矩对应的 {num(v(top['speed']), 0, 'rpm')} 时还有 {left}（圆点标出），"
                   f"接近同步转速时陡降。两个电压都是线电压。{low_v} 是自耦变压器之类给出的降低的电压，这时曲线形状相同，起点为 {amp(v(low['current']))}。水平虚线标出额定电流 {amp(v(rated['current']), 2)}；"
                   f"两条曲线都只在接近同步转速时才降到它以下。"))
    plot = Plot(fig, 46, 12, 372, 185.0 if narrow() else 150.0, (0.0, SYNC), (0.0, 100.0))
    plot.grid([0.0, 25.0, 50.0, 75.0, 100.0], ["0", "25", "50", "75", unit("100", "A")])
    speed_axis(fig, plot)
    plot.reference(v(rated["current"]), None)
    plot.curve(curve(drive.IM_RR, v(low["voltage"]), 1.0, 0.0, what="current"), "s2 thick")
    plot.curve(curve(drive.IM_RR, v(start["voltage"]), 1.0, 0.0, what="current"), "s1 thick")
    plot.marker(0.0, v(start["current"]), "s1f")
    plot.marker(0.0, v(low["current"]), "s2f")
    plot.label(0.0, v(start["current"]), amp(v(start["current"])), "start", units(8), -size("small") * 0.7)
    plot.label(0.0, v(low["current"]), amp(v(low["current"])), "start", units(8), -size("small") * 0.7)
    plot.marker(v(top["speed"]), v(top["current"]), "s1f")
    plot.label(v(top["speed"]), v(top["current"]), left, "start", units(6), -size("small") * 0.5)
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T(f"{full_v} line-to-line", f"线电压 {full_v}")), ("line", "s2", T(f"{low_v} line-to-line", f"线电压 {low_v}")), ("dash", "sec", T("rated current, ", "额定电流 ") + amp(v(rated["current"]), 2))])
    fig.note(T(f"Starting torque: {nm(v(start['torque']))} at {full_v}, {nm(v(low['torque']))} at {low_v}. The machine is star-connected; "
               f"the reduced voltage is one an autotransformer would give.",
               f"起动转矩：{full_v} 时为 {nm(v(start['torque']))}，{low_v} 时为 {nm(v(low['torque']))}。电机为星形联结；降低的电压相当于由自耦变压器供给。"))
    return fig


# ---- figure 6: the two tests
def test_circuit(fig: Figure, y: float, locked: bool) -> None:
    """The equivalent circuit with the branch that carries almost no current in the test drawn dashed."""
    rotor_cls, shunt_cls = ("ink", "sec dash") if locked else ("sec dash", "ink")
    sch = Schematic(fig, y=y)
    source = sch.part("source_ac", (3, 5))
    rc = sch.part("resistor", (7, 5), label=sym("R", "c"), side="right", cls=shunt_cls)
    rs = sch.part("resistor", (13, 2), "left", label=sym("R", "s"))
    xs = sch.part("inductor", (19, 2), "left", label=sym("X", "ls"))
    xm = sch.part("inductor", (24, 5), label=sym("X", "m"), side="right", cls=shunt_cls)
    xr = sch.part("inductor", (30, 2), "left", label=sym("X", "lr", PRIME), cls=rotor_cls)
    rr = sch.part("resistor", (35, 5), label=sym("R", "r", PRIME + "/") + sym("s"), side="right", cls=rotor_cls)
    sch.wire(source.pin("p"), (3, 2), rs.pin("a"))
    sch.wire(rs.pin("b"), xs.pin("a"))
    sch.wire(xs.pin("b"), (24, 2))
    sch.wire((24, 2), xr.pin("a"), cls=rotor_cls)
    sch.wire(xr.pin("b"), (35, 2), rr.pin("a"), cls=rotor_cls)
    sch.wire(rr.pin("b"), (35, 8), (24, 8), cls=rotor_cls)
    sch.wire((24, 8), (3, 8), source.pin("n"))
    sch.wire((7, 2), rc.pin("a"), cls=shunt_cls)
    sch.wire(rc.pin("b"), (7, 8), cls=shunt_cls)
    sch.wire((24, 2), xm.pin("a"), cls=shunt_cls)
    sch.wire(xm.pin("b"), (24, 8), cls=shunt_cls)
    sch.measure(source.pin("n"), source.pin("p"), sym("V", "\u03c6"), side="left", offset=(-2.0, 0.0))
    sch.draw()


def fig_tests() -> Figure:
    d = R()
    idle, locked, found = d["no_load_test"]["readings"], d["locked_rotor_test"]["readings"], d["recovered"]

    def meters(test: dict, digits: int) -> str:
        volts = num(v(test["voltage"]), digits, "V")
        return T(f"{volts} line-to-line", f"线电压 {volts}") + f", {amp(v(test['current']), 2)}, {num(v(test['power']), 0, 'W')}"

    r_c = found["core_resistance"]

    x_m, x_l, r_r = found["magnetising_reactance"], found["leakage_reactance"], found["rotor_resistance"]
    fig = Figure(520.0, T("Each test leaves one branch of the circuit almost without current",
                          "每项试验都使电路中的一条支路几乎没有电流"),
                 T("Above: no-load test at rated voltage. Below: locked-rotor test at rated current. One phase, fed with the phase voltage; dashed: what carries almost no current in the test",
                   "上：额定电压下的空载试验。下：额定电流下的堵转试验。一相，电源为相电压；虚线：试验中几乎没有电流的部分"),
                 T(f"The equivalent circuit of the machine drawn twice, for one phase: a source with the phase voltage, the core-loss resistance across it, the stator resistance and leakage reactance "
                   f"in series, the magnetising reactance across, then the rotor leakage reactance and the rotor resistance over the slip. Above, in the no-load "
                   f"test, the rotor branch is dashed: the slip is almost zero. The meters read {meters(idle, 0)}, which give a magnetising reactance of "
                   f"{ohm(v(x_m['found']), 1)} and, once the stator copper loss and the friction are taken off the power, a core-loss resistance of "
                   f"{ohm(v(r_c['found']), 0)}. Below, in the locked-rotor test, the core-loss resistance and the magnetising reactance are dashed. The meters "
                   f"read {meters(locked, 1)}, which give a rotor resistance of {ohm(v(r_r['found']))} and a leakage reactance of {ohm(v(x_l['found']))} on each side.",
                   f"电机一相的等效电路画了两次：电压为相电压的电源，跨接在电源上的铁耗电阻，串联的定子电阻和漏电抗，跨接的励磁电抗，然后是转子漏电抗和除以转差率的转子电阻。"
                   f"上面是空载试验，转子支路画成虚线：转差率几乎为零。仪表读数为 {meters(idle, 0)}，由此得到励磁电抗 {ohm(v(x_m['found']), 1)}；"
                   f"从功率中扣除定子铜耗和摩擦损耗后，得到铁耗电阻 {ohm(v(r_c['found']), 0)}。"
                   f"下面是堵转试验，铁耗电阻和励磁电抗画成虚线。仪表读数为 {meters(locked, 1)}，由此得到转子电阻 {ohm(v(r_r['found']))}，"
                   f"定子、转子的漏电抗各为 {ohm(v(x_l['found']))}。"))
    test_circuit(fig, 30.0, locked=False)
    lines_below(fig, [
        T("No load: ", "空载：") + meters(idle, 0),
        T("They give: ", "由此得到：") + sym("X", "m") + f" = {ohm(v(x_m['found']), 1)}, " + sym("R", "c") + f" = {ohm(v(r_c['found']), 0)}",
    ])
    test_circuit(fig, fig.bottom + line(0.8) + 24.0, locked=True)
    lines_below(fig, [
        T("Locked: " if narrow() else "Locked rotor: ", "堵转：") + meters(locked, 1),
        T("They give: ", "由此得到：") + rotor_r() + f" = {ohm(v(r_r['found']))}, " + sym("X", "ls") + " = " + sym("X", "lr", PRIME) + f" = {ohm(v(x_l['found']))}",
    ])
    fig.note(T(f"The design holds {ohm(v(x_m['design']), 1)}, {ohm(v(r_c['design']), 0)}, {ohm(v(r_r['design']))} and {ohm(v(x_l['design']))}. "
               f"The meters read the line-to-line voltage, the line current and the power of the three phases.",
               f"设计值为 {ohm(v(x_m['design']), 1)}、{ohm(v(r_c['design']), 0)}、{ohm(v(r_r['design']))} 和 {ohm(v(x_l['design']))}。"
               f"仪表测得的是线电压、线电流和三相总功率。"))
    return fig


FIGURES = {
    "md09-curve": fig_curve,
    "md09-thevenin": fig_thevenin,
    "md09-rotor-resistance": fig_rotor_resistance,
    "md09-regions": fig_regions,
    "md09-starting": fig_starting,
    "md09-tests": fig_tests,
}

INTERACTIVE = {
    "md09-rotor-resistance": {
        "parameter": {"id": "rotor-resistance", "kind": "range", "label": lambda: T("Rotor resistance", "转子电阻")},
        "steps": tuple(lab.ROTOR_RESISTANCES), "default": drive.IM_RR, "frame": fig_rotor_resistance, "describe": resistance_step,
    },
}
