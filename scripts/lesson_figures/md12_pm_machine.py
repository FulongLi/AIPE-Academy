"""Figures of the lesson pmsm-construction-flux-and-back-emf (md12-*), drawn from labs/machines-and-drives/md_pm_machine.py.

One single-line diagram (the inverter, the machine and its shaft, with the power on the two sides of the air gap), a
sketch of two rotors seen along the shaft (surface magnets and buried magnets, with their d and q axes: plain
geometry), curves against the electrical angle (the flux linkage of the magnets with the three phases and the three
back-EMFs), bars of the torque of one current in three directions, and the back-EMF against the speed beside the
voltage the inverter can give (md12-speed, which can be stepped through on the website). Original drawings: nothing
here is traced or redrawn from a book, paper, datasheet or website. Every number is computed by the lab.
"""
from __future__ import annotations

import functools
import math

import drive_design as drive
import md_pm_machine as lab
from figure_tools import DEGREE, MINUS, Figure, Plot, Schematic, T, both, narrow, num, size, sym, unit, units, v

OUT = "assets/machines-and-drives/dc-and-ac-machines"
PREFIX = "md12-"
COLOURS = ("s1", "s2", "s3")
PSI = sym("ψ")
I_D, I_Q = sym("i", "d"), sym("i", "q")
L_D, L_Q = sym("L", "d"), sym("L", "q")
WINDOW = 10.0          # ms: the stretch of time over which the frames of the speed draw the back-EMF of one phase


@functools.lru_cache(maxsize=None)
def R() -> dict:
    return lab.analyse()


def line(factor: float = 1.5) -> float:
    return size("text") * factor


def volts(value: float, digits: int = 0) -> str:
    return num(value, digits, "V")


def nm(value: float, digits: int = 1) -> str:
    return num(value, digits, "N m")


def amps(value: float, digits: int = 0) -> str:
    return num(value, digits, "A")


def rpm(value: float) -> str:
    return num(value, 0, "rpm")


def pct(share: float) -> str:
    return num(100.0 * share, 1, "%")


def kw(power: float) -> str:
    return num(power / 1e3, 2, "kW")


def mh(inductance: float) -> str:
    return num(1e3 * inductance, 0, "mH")


def at(cx: float, cy: float, radius: float, angle_deg: float) -> tuple[float, float]:
    """A point on the page at an angle counted anticlockwise from the right (y on the page runs downwards)."""
    return cx + radius * math.cos(math.radians(angle_deg)), cy - radius * math.sin(math.radians(angle_deg))


# ---- figure 1: the key picture
def fig_machine() -> Figure:
    d = R()
    m, e, c, lim = d["machine"], d["back_emf"], d["constants"], d["limits"]
    speed = v(d["inputs"]["speed"])
    fig = Figure(230.0, T("One flux linkage sets both the torque of a current and the voltage of a speed",
                          "同一个磁链既决定电流产生的转矩，也决定转速产生的电压"),
                 T(f"The permanent-magnet machine of the course drive on its inverter, at {amps(v(c['current_peak']))} peak on the q axis and {rpm(speed)}; all values assumed",
                   f"课程传动系统的永磁同步电机及其逆变器，q 轴电流峰值 {amps(v(c['current_peak']))}，转速 {rpm(speed)}；全部为假设值"),
                 T(f"A diagram from left to right: a block for the inverter with its DC link of {volts(v(lim['dc_link_voltage']))}, one line for the three "
                   f"phases to a machine drawn as a circle marked PM, and a shaft, drawn as a double line, to a block for the load. Three lines of "
                   f"text below: the torque is {num(v(c['torque_constant']), 1, 'N m/A')} times {amps(v(c['current_peak']))}, which is {nm(v(c['torque']), 0)}; "
                   f"the back-EMF is {volts(v(e['peak']))} peak per phase; and the power is {kw(v(c['electrical_power']))} on both sides of the air gap.",
                   f"一幅自左向右的示意图：逆变器方框（直流母线 {volts(v(lim['dc_link_voltage']))}），一条代表三相的线接到标有 PM 的圆形电机，"
                   f"画成双线的转轴再接到负载方框。下方三行文字：转矩等于 {num(v(c['torque_constant']), 1, 'N m/A')} 乘以 {amps(v(c['current_peak']))}，"
                   f"即 {nm(v(c['torque']), 0)}；反电动势为每相峰值 {volts(v(e['peak']))}；气隙两侧的功率都是 {kw(v(c['electrical_power']))}。"))
    sch = Schematic(fig, y=22)
    sch.box(0, 1, 8, 6, [T("inverter", "逆变器"), volts(v(lim["dc_link_voltage"]))])
    machine = sch.part("machine", (12, 4), "left", inside=("PM", "3~"), label=PSI + ", " + sym("p"), side="below")
    sch.wire((8, 4), machine.pin("t"))
    sch.arrow((8.5, 3.0), (11.5, 3.0), label=I_Q, side="above")
    sch.box(21, 2.5, 6, 3, [T("load", "负载")])
    sch.shaft(machine, (21, 4), label=sym("T") + ", " + sym("ω", "m"))
    sch.draw()
    y = fig.bottom + line(1.7)
    rows = [(T("Torque: ", "转矩：") + sym("T") + " = 1.5" + sym("p") + PSI + I_Q,
             f" = {num(v(c['torque_constant']), 1, 'N m/A')} × {amps(v(c['current_peak']))} = {nm(v(c['torque']), 0)}"),
            (T("Back-EMF: ", "反电动势：") + sym("E") + " = " + sym("p") + PSI + sym("ω", "m"),
             f" = {num(v(c['back_emf_constant']), 1, 'V s/rad')} × {num(v(e['mechanical_omega']), 1, 'rad/s')} = {volts(v(e['peak']))}"),
            (T("Air-gap power: ", "气隙功率：") + "1.5" + sym("E") + I_Q + " = " + sym("T") + sym("ω", "m"), f" = {kw(v(c['electrical_power']))}")]
    for head, tail in rows:
        if narrow():
            fig.text(6, y, head, "", raw=True)
            y += line(1.4)
            fig.text(14, y, tail.strip(), "", raw=True)
        else:
            fig.text(6, y, head + tail, "", raw=True)
        y += line(1.6)
    fig.note(T(f"{"ψ"} = {num(v(m['flux_linkage']), 2, 'Wb')}: peak flux linkage of the magnets with one phase. {"p"} = {m['pole_pairs']} pole pairs. "
               f"Currents and voltages are peak values per phase; the angular speed is that of the shaft.",
               f"{"ψ"} = {num(v(m['flux_linkage']), 2, 'Wb')}：永磁体与一相绕组交链的磁链峰值。{"p"} = {m['pole_pairs']} 对极。"
               f"电流和电压都是每相的峰值；角速度是转轴的角速度。"))
    return fig


# ---- figure 2: the two kinds of rotor
def rotor(fig: Figure, cx: float, cy: float, radius: float, buried: bool) -> None:
    """A rotor with eight poles seen along the shaft: magnets on its surface or buried in its iron, with the d axis
    through the middle of a north pole and the q axis halfway to the next pole, anticlockwise."""
    m = R()["machine"]
    poles = m["poles"]
    pitch = 360.0 / poles
    half = 0.38 * pitch                                # half the angle a magnet covers
    iron = radius if buried else radius * 0.84
    fig.circle(cx, cy, iron, "neutral f")
    for k in range(poles):
        centre = 90.0 + k * pitch
        cls = ("s1f" if k % 2 == 0 else "s2f") + " ink thin"
        if buried:
            middle, width, thick = radius * 0.76, radius * 0.76 * math.tan(math.radians(half)), radius * 0.11
            a = math.radians(centre)
            ux, uy = math.cos(a), -math.sin(a)         # along the radius, on the page
            tx, ty = math.sin(a), math.cos(a)          # along the magnet
            mx, my = cx + middle * ux, cy + middle * uy
            fig.polygon([(mx + s * width * tx + t * thick / 2 * ux, my + s * width * ty + t * thick / 2 * uy)
                         for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))], cls)
        else:
            steps = 8
            outer = [at(cx, cy, radius, centre - half + 2.0 * half * s / steps) for s in range(steps + 1)]
            inner = [at(cx, cy, iron, centre + half - 2.0 * half * s / steps) for s in range(steps + 1)]
            fig.polygon(outer + inner, cls)
    fig.circle(cx, cy, radius * 0.2, "white ink thin")
    reach = radius * 1.3
    x, y = at(cx, cy, reach, 90.0)
    fig.arrow(cx, cy, x, y, "ink", "inkf", units(7))
    fig.text(x + units(6), y + size("small") * 0.7, "d", "s", "start")
    x, y = at(cx, cy, reach, 90.0 + v(m["mechanical_angle_between_d_and_q"]))
    fig.arrow(cx, cy, x, y, "sec dash", "secf", units(7))
    fig.text(x - units(6), y + size("small") * 0.7, "q", "s secf", "end")


def fig_rotors() -> Figure:
    m = R()["machine"]
    between, electrical = v(m["mechanical_angle_between_d_and_q"]), v(m["electrical_angle_between_d_and_q"])
    fig = Figure(250.0 if not narrow() else 720.0,
                 T("Where the magnets sit decides whether the two axes of the rotor have the same inductance",
                   "永磁体放在哪里，决定了转子两条轴线上的电感是否相同"),
                 T(f"Two rotors with {m['poles']} poles seen along the shaft. The d axis runs through the middle of a north pole, the q axis halfway to the next pole",
                   f"沿转轴方向看两种 {m['poles']} 极转子。d 轴穿过一个 N 极的中心，q 轴位于它与相邻磁极的正中间"),
                 T(f"Two sketches of a round rotor with {m['poles']} magnets, alternately north and south. On the first the magnets are curved "
                   f"pieces on the surface of the iron; on the second they are flat pieces buried inside the iron. On each, a solid arrow from the "
                   f"centre through the middle of a north magnet is the d axis and a dashed arrow {between:.1f} degrees further anticlockwise, between "
                   f"two magnets, is the q axis. Text under the first says that the two inductances are about equal; text under the second, "
                   f"the rotor of the course machine, says that the d-axis inductance of {mh(v(m['ld']))} is smaller than the q-axis inductance of {mh(v(m['lq']))}.",
                   f"两幅圆形转子的示意图，各有 {m['poles']} 块永磁体，N 极和 S 极交替排列。第一幅的永磁体是贴在铁心表面的弧形块；"
                   f"第二幅的永磁体是埋在铁心内部的平直块。每幅图中，从圆心穿过一块 N 极永磁体中心的实线箭头是 d 轴，"
                   f"逆时针再转 {between:.1f}°、位于两块永磁体之间的虚线箭头是 q 轴。第一幅下方的文字说明两个电感大致相等；"
                   f"第二幅是课程电机的转子，下方的文字说明 d 轴电感 {mh(v(m['ld']))} 小于 q 轴电感 {mh(v(m['lq']))}。"))
    radius = 50.0 if not narrow() else 100.0
    places = ((110.0, 84.0), (330.0, 84.0)) if not narrow() else ((220.0, 150.0), (220.0, 500.0))
    texts = ((T("Surface magnets", "表贴式永磁体"),
              T("Both axes cross the same gap:", "两条轴线上的间隙相同："),
              T("a magnet, or the air between two", "不是永磁体，就是永磁体之间的空气"),
              L_D + " ≈ " + L_Q),
             (T("Buried magnets: the course machine", "内置式永磁体：课程电机"),
              T("A magnet lies across the d axis,", "d 轴上横着一块永磁体，"),
              T("iron along the q axis", "q 轴上全是铁心"),
              L_D + f" = {mh(v(m['ld']))} &lt; " + L_Q + f" = {mh(v(m['lq']))}"))
    for (cx, cy), rows, buried in zip(places, texts, (False, True)):
        rotor(fig, cx, cy, radius, buried)
        y = cy + radius + line(1.6)
        for k, row in enumerate(rows):
            fig.text(cx, y, row, "" if k in (0, 3) else "s secf", "middle", raw=True)
            y += line(1.25)
    fig.cursor = size("small") * 0.6
    fig.legend([("box", "s1f", T("north pole outwards", "N 极朝外")), ("box", "s2f", T("south pole outwards", "S 极朝外"))])
    fig.note(T(f"The q axis lies {between:.1f}{DEGREE} round the rotor from the d axis. With {m['pole_pairs']} pole pairs that is {electrical:.0f}{DEGREE} electrical, "
               f"a quarter of an electrical period. To the stator's field a magnet is like air.",
               f"q 轴在转子上与 d 轴相隔 {between:.1f}{DEGREE}。极对数为 {m['pole_pairs']} 时，这相当于 {electrical:.0f}{DEGREE} 电角度，"
               f"即四分之一个电周期。对定子的磁场来说，永磁体和空气差不多。"))
    return fig


# ---- figure 3: flux linkage and back-EMF of the three phases
def fig_linkage() -> Figure:
    d = R()
    e, psi, speed = d["back_emf"], v(d["machine"]["flux_linkage"]), v(d["inputs"]["speed"])
    peak = v(e["peak"])
    rows = d["waveforms"]
    fig = Figure(300.0, T("The flux linkage of each phase is a sine of the rotor's angle; its rate of change is the back-EMF",
                          "每相的磁链是转子角度的正弦函数；它的变化率就是反电动势"),
                 T(f"Above: flux linkage of the magnets with the three phases in Wb. Below: the three back-EMFs in V at {rpm(speed)}. "
                   f"Both against the electrical angle of the d axis from the axis of phase a",
                   f"上：永磁体与三相绕组交链的磁链（Wb）。下：转速为 {rpm(speed)} 时的三相反电动势（V）。横轴都是 d 轴相对 a 相轴线的电角度"),
                 T(f"Two plots over one electrical period, each with three sine curves a third of a period apart. Above, the flux linkages, "
                   f"with a peak of {num(psi, 2, 'Wb')}: that of phase a is largest at zero degrees, where the d axis lies on the axis of phase a. Below, the "
                   f"back-EMFs at {rpm(speed)}, with a peak of {volts(peak)}: each is zero where its flux linkage is largest and largest where its "
                   f"flux linkage passes through zero. A note gives the back-EMF as {volts(peak)} peak per phase, {volts(v(e['rms']))} RMS per phase and "
                   f"{volts(v(e['line_rms']))} RMS line to line.",
                   f"一个电周期内的两幅图，各有三条彼此相差三分之一周期的正弦曲线。上图是磁链，峰值 {num(psi, 2, 'Wb')}：a 相磁链在 0° 处最大，"
                   f"此时 d 轴与 a 相轴线重合。下图是 {rpm(speed)} 时的反电动势，峰值 {volts(peak)}：每一相的反电动势在该相磁链最大处为零，"
                   f"在磁链过零处最大。图下的说明给出反电动势：每相峰值 {volts(peak)}，每相有效值 {volts(v(e['rms']))}，线电压有效值 {volts(v(e['line_rms']))}。"))
    ticks = [0.0, 90.0, 180.0, 270.0, 360.0]
    across = 336.0 if narrow() else 372.0      # the narrow edition leaves room for the last tick label, clear of the edge
    top = Plot(fig, 46, 10, across, 96, (0.0, 360.0), (-1.3 * psi, 1.3 * psi))
    top.grid([-psi, 0.0, psi], [num(-psi, 2), "0", unit(num(psi, 2), "Wb")])
    low = Plot(fig, 46, 142 if narrow() else 132, across, 96, (0.0, 360.0), (-1.3 * peak, 1.3 * peak))
    low.grid([-peak, 0.0, peak], [num(-peak, 0), "0", unit(num(peak, 0), "V")])
    for plot in (top, low):
        for x in ticks:
            fig.line(plot.px(x), plot.y, plot.px(x), plot.y + plot.h, "grid thin")
    low.xticks(ticks, [f"{x:.0f}{DEGREE}" for x in ticks])
    for k, (name, colour) in reversed(list(enumerate(zip(lab.PHASES, COLOURS)))):
        top.curve([(v(row["angle"]), v(row["flux_linkage"][name])) for row in rows], f"{colour} thick")
        low.curve([(v(row["angle"]), v(row["back_emf"][name])) for row in rows], f"{colour} thick")
    top.marker(0.0, psi, "s1f")
    low.marker(0.0, 0.0, "s1f")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", colour, T(f"phase {name}", f"{name} 相")) for name, colour in zip(lab.PHASES, COLOURS)])
    fig.note(T(f"Back-EMF at {rpm(speed)}: {volts(peak)} peak per phase, {volts(v(e['rms']))} RMS per phase, {volts(v(e['line_rms']))} RMS line to line.",
               f"{rpm(speed)} 时的反电动势：每相峰值 {volts(peak)}，每相有效值 {volts(v(e['rms']))}，线电压有效值 {volts(v(e['line_rms']))}。"))
    fig.note(T("The dots mark phase a where the d axis lies on its axis: the largest flux linkage, and no voltage.",
               "圆点标出 d 轴与 a 相轴线重合时的 a 相：磁链最大，电压为零。"))
    return fig


# ---- figure 4: the torque of one current in three directions
def fig_torque() -> Figure:
    d = R()
    cases = (d["d_axis"]["on_the_q_axis"], d["d_axis"]["towards_negative_d"], d["d_axis"]["towards_positive_d"])
    current, angle = v(d["inputs"]["current_peak"]), v(d["inputs"]["angle"])
    names = (T("on the q axis", "全在 q 轴"), T(f"{angle:.0f}{DEGREE} to {MINUS}d", f"偏向 {MINUS}d {angle:.0f}{DEGREE}"),
             T(f"{angle:.0f}{DEGREE} to +d", f"偏向 +d {angle:.0f}{DEGREE}"))

    def parts(case: dict) -> str:
        r = v(case["reluctance_torque"])
        return f"{num(v(case['magnet_torque']), 1)} {'+' if r >= 0.0 else MINUS} {num(abs(r), 1)} = {nm(v(case['torque']))}"

    fig = Figure(330.0 if not narrow() else 420.0,
                 T("A current on the q axis makes the torque of the magnets; a negative d-axis current adds reluctance torque",
                   "q 轴电流产生永磁体的转矩；负的 d 轴电流再加上磁阻转矩"),
                 T(f"Torque in N m of the same {amps(current)} peak in three directions: all on the q axis, and turned {angle:.0f}{DEGREE} from it towards the negative and towards the positive d axis",
                   f"同样是峰值 {amps(current)} 的电流，方向不同时的转矩（N m）：全在 q 轴，以及从 q 轴向 d 轴负方向、正方向各偏转 {angle:.0f}{DEGREE}"),
                 T(f"Three groups of three bars: the torque of the magnets, the reluctance torque and their sum. With all {amps(current)} on the q axis: "
                   f"{parts(cases[0])}. Turned {angle:.0f} degrees towards the negative d axis, a d-axis current of {amps(v(cases[1]['i_d']), 1)} and a q-axis current of "
                   f"{amps(v(cases[1]['i_q']), 1)}: {parts(cases[1])}. Turned the other way, a d-axis current of plus {amps(v(cases[2]['i_d']), 1)}: {parts(cases[2])}.",
                   f"三组柱，每组三根：永磁体的转矩、磁阻转矩以及两者之和。{amps(current)} 全在 q 轴时：{parts(cases[0])}。"
                   f"向 d 轴负方向偏转 {angle:.0f}° 时，d 轴电流为 {amps(v(cases[1]['i_d']), 1)}，q 轴电流为 {amps(v(cases[1]['i_q']), 1)}：{parts(cases[1])}。"
                   f"向另一侧偏转时，d 轴电流为 +{amps(v(cases[2]['i_d']), 1)}：{parts(cases[2])}。"))
    plot = Plot(fig, 46, 12, 372, 150, (0.0, 3.0), (-5.0, 35.0))
    plot.grid([0.0, 10.0, 20.0, 30.0], ["0", "10", "20", unit("30", "N m")])
    width = 24.0
    for k, case in enumerate(cases):
        centre = k + 0.5
        for j, (key, colour) in enumerate((("magnet_torque", "s1f"), ("reluctance_torque", "s2f"), ("torque", "s3f"))):
            value, x = v(case[key]), plot.px(centre) + (j - 1) * (width + 4.0)
            top, base = plot.py(max(value, 0.0)), plot.py(min(value, 0.0))
            if base - top > 0.2:
                fig.fill_rect(x - width / 2, top, width, base - top, colour)
    plot.xticks([0.5, 1.5, 2.5], list(names))
    y = plot.y + plot.h + size("small") * 1.25 + line(1.6)
    for name, case in zip(names, cases):
        head = name + T(": ", "：") + I_D + f" = {amps(v(case['i_d']) + 0.0, 1)}, " + I_Q + f" = {amps(v(case['i_q']), 1)}"
        if narrow():
            fig.text(6, y, head, "", raw=True)
            y += line(1.3)
            fig.text(14, y, parts(case), "s secf")
        else:
            fig.text(6, y, head + T(":  ", "：  ") + parts(case), "", raw=True)
        y += line(1.5)
    fig.cursor = size("small") * 0.6
    fig.legend([("box", "s1f", T("torque of the magnets", "永磁体的转矩")), ("box", "s2f", T("reluctance torque", "磁阻转矩")), ("box", "s3f", T("their sum", "两者之和"))])
    fig.note(T("The sums read: torque of the magnets, plus or minus the reluctance torque. Peak currents; the course machine has buried magnets.",
               "各式依次为：永磁体的转矩，加上或减去磁阻转矩。电流为峰值；课程电机采用内置式永磁体。"))
    return fig


# ---- figure 5 (interactive): the back-EMF against the voltage the inverter can give
def speed_row(speed: float) -> dict:
    return next(row for row in R()["against_speed"] if abs(v(row["speed"]) - speed) < 1e-9)


def status(row: dict) -> list[str]:
    if row["within_the_limit"]:
        return T("Below the limit: the inverter can|push current into the machine.", "低于极限：|逆变器能向电机送入电流。").split("|")
    return T("Above the limit: no current enters|unless a current weakens the flux.", "高于极限：|不用电流削弱磁链，电流就送不进去。").split("|")


def fig_speed(speed: float = drive.PM_SPEED) -> Figure:
    d, row = R(), speed_row(speed)
    lim = d["limits"]
    limit, crossing, needed = v(lim["voltage_limit"]), v(lim["back_emf_reaches_limit_at"]), v(lim["voltage_needed"])
    rated_speed, psi = v(d["inputs"]["speed"]), v(d["machine"]["flux_linkage"])
    peak, top_speed = v(row["back_emf_peak"]), lab.SPEEDS[-1]
    span = 1.12 * v(speed_row(top_speed)["back_emf_peak"])
    wide = not narrow()
    text_y = 14.0
    wave_x, wave_y, wave_w, wave_h = (250.0, 14.0, 168.0, 78.0) if wide else (66.0, text_y + 6 * line() + size("small") * 1.2, 316.0, 84.0)
    low_y = (wave_y + wave_h + size("small") * 4.2) if wide else (wave_y + wave_h + size("small") * 3.4)
    low_h = 112.0
    fig = Figure(low_y + low_h + size("small") * 2.2,
                 T("The back-EMF grows in step with the speed and meets the voltage the inverter can give",
                   "反电动势随转速成正比增大，直到碰上逆变器能给出的电压"),
                 T(f"Back-EMF of the course machine, peak per phase in V. First plot: phase a over {WINDOW:.0f} ms, from the instant the d axis lies on its axis. Second plot: against the speed in rpm. "
                   f"Dashed: the largest phase voltage of the inverter",
                   f"课程电机的反电动势，每相峰值（V）。第一幅：a 相在 {WINDOW:.0f} ms 内的波形，从 d 轴与 a 相轴线重合的时刻画起。第二幅：随转速（rpm）的变化。虚线：逆变器能给出的最大相电压"),
                 T(f"Drawn at {rpm(speed)}, which is {num(v(row['frequency']), 0, 'Hz')}. Lines of text give the back-EMF as {volts(peak)} peak per phase, "
                   f"{pct(v(row['share_of_limit']))} of the limit of the inverter, and {volts(v(row['back_emf_line_rms']))} RMS line to line. A first plot shows the "
                   f"back-EMF of phase a over {WINDOW:.0f} milliseconds as a sine that starts at zero, where the d axis lies on the axis of the phase, and goes negative first, between two dashed lines at plus and minus {volts(limit, 1)}. A second plot shows "
                   f"the peak of the back-EMF as a straight line from zero against the speed up to {rpm(top_speed)}, a dashed level line at {volts(limit, 1)}, "
                   f"which the straight line crosses at {rpm(crossing)}, and a shaded region beyond that speed. A dot on the straight line marks this speed; "
                   f"another dot at {rpm(rated_speed)} marks the {volts(needed, 1)} the machine needs at its rated torque. "
                   f"{'The back-EMF is below the limit.' if row['within_the_limit'] else 'The back-EMF is above the limit.'}",
                   f"图为 {rpm(speed)}（{num(v(row['frequency']), 0, 'Hz')}）的情形。文字给出反电动势：每相峰值 {volts(peak)}，为逆变器极限的 {pct(v(row['share_of_limit']))}，"
                   f"线电压有效值 {volts(v(row['back_emf_line_rms']))}。第一幅图是 a 相反电动势在 {WINDOW:.0f} ms 内的正弦波形，从 d 轴与 a 相轴线重合的零点画起，先向负方向变化，上下两条虚线位于 ±{volts(limit, 1)}。"
                   f"第二幅图中，反电动势峰值随转速变化是一条从零出发的直线，一直画到 {rpm(top_speed)}；水平虚线位于 {volts(limit, 1)}，"
                   f"直线在 {rpm(crossing)} 处与它相交，超过这个转速的区域涂有底色。直线上的圆点标出当前转速；"
                   f"{rpm(rated_speed)} 处的另一个圆点标出电机在额定转矩下需要的 {volts(needed, 1)}。"
                   f"{'反电动势低于极限。' if row['within_the_limit'] else '反电动势高于极限。'}"),
                 fixed=True)
    rows = [(T("Speed: ", "转速：") + f"{rpm(speed)}, {num(v(row['frequency']), 0, 'Hz')}", ""),
            (T("Back-EMF: ", "反电动势：") + volts(peak) + T(" peak per phase", "（每相峰值）"), ""),
            (T("Of the inverter's limit: ", "占逆变器极限的 ") + pct(v(row["share_of_limit"])), ""),
            (T("Line to line: ", "线电压：") + volts(v(row["back_emf_line_rms"])) + T(" RMS", "（有效值）"), "")]
    rows += [(text, "s secf") for text in status(row)]
    y = text_y + size("text") * 0.9
    for text, cls in rows:
        fig.text(6, y, text, cls)
        y += line()

    # The back-EMF of phase a over a fixed stretch of time, with the sign and the starting angle of the lesson's equation:
    # e_a = -omega psi sin(theta), from theta = 0, where the d axis lies on the axis of phase a.
    wave = Plot(fig, wave_x, wave_y, wave_w, wave_h, (0.0, WINDOW), (-span, span))
    wave.grid([0.0], ["0"])
    for value in (-limit, limit):
        fig.line(wave.x, wave.py(value), wave.x + wave.w, wave.py(value), "sec dash")
    wave.xticks([0.0, WINDOW / 2.0, WINDOW], ["0", f"{WINDOW / 2.0:.0f}", f"{WINDOW:.0f} ms"])
    omega = drive.pm_omega(speed)
    samples = 400
    wave.curve([(WINDOW * s / samples, -peak * math.sin(omega * WINDOW * 1e-3 * s / samples)) for s in range(samples + 1)], "s1 thick")

    # The peak of the back-EMF against the speed.
    # The narrow edition leaves room at the left for the unit of the voltage and at the right for the last tick label with its unit.
    low = Plot(fig, 46.0 if wide else 66.0, low_y, 372.0 if wide else 316.0, low_h, (0.0, top_speed), (0.0, span))
    low.band(crossing, top_speed, "t2")
    low.grid([0.0, 200.0, 400.0, 600.0], ["0", "200", "400", "600 V"])
    ticks = [0.0, 1500.0, 3000.0, 4500.0, 6000.0]
    for x in ticks:
        fig.line(low.px(x), low.y, low.px(x), low.y + low.h, "grid thin")
    low.xticks(ticks, ["0", "1500", "3000", "4500", f"{top_speed:.0f} rpm"])
    low.reference(limit, T("limit ", "极限 ") + volts(limit, 1))
    low.curve([(0.0, 0.0), (top_speed, v(speed_row(top_speed)["back_emf_peak"]))], "s1 thick")
    fig.line(low.px(crossing), low.y, low.px(crossing), low.y + low.h, "sec thin")
    fig.text(low.px(crossing), low.y - size("small") * 0.5, rpm(crossing), "s secf", "middle")
    low.marker(rated_speed, needed, "s2f")
    fig.line(low.px(speed), low.py(peak), low.px(speed), low.y + low.h, "s1")
    low.marker(speed, peak, "s1f")
    fig.cursor = size("small") * 0.9
    fig.legend([("line", "s1", T("back-EMF, peak per phase", "反电动势（每相峰值）")),
                ("dot", "s2f", T(f"needed at {nm(v(d['constants']['torque']), 0)}: {volts(needed, 1)}", f"{nm(v(d['constants']['torque']), 0)} 时需要 {volts(needed, 1)}"))])
    fig.note(T(f"Shaded: above {rpm(crossing)} the back-EMF alone exceeds what the inverter can give.",
               f"底色区域：转速高于 {rpm(crossing)} 时，单是反电动势就超过逆变器能给出的电压。"))
    return fig


def speed_step(speed: float) -> dict:
    row = speed_row(speed)
    limit = v(R()["limits"]["voltage_limit"])
    return {
        "number": speed,
        "value": both(lambda: rpm(speed)),
        "alt": both(lambda: T(
            f"At {rpm(speed)}, which is {num(v(row['frequency']), 0, 'Hz')}, the back-EMF is {volts(v(row['back_emf_peak']))} peak per phase, "
            f"{pct(v(row['share_of_limit']))} of the {volts(limit, 1)} the inverter can give, and {volts(v(row['back_emf_line_rms']))} RMS line to line. "
            + ("It is below the limit: the inverter can push current into the machine." if row["within_the_limit"] else
               "It is above the limit: the inverter cannot push current in unless a current weakens the flux."),
            f"{rpm(speed)}（{num(v(row['frequency']), 0, 'Hz')}）时，反电动势为每相峰值 {volts(v(row['back_emf_peak']))}，"
            f"是逆变器能给出的 {volts(limit, 1)} 的 {pct(v(row['share_of_limit']))}，线电压有效值 {volts(v(row['back_emf_line_rms']))}。"
            + ("它低于极限：逆变器能向电机送入电流。" if row["within_the_limit"] else "它高于极限：不用电流削弱磁链，逆变器就无法送入电流。"))),
        "readouts": [
            {"label": both(lambda: T("Back-EMF, peak per phase", "反电动势（每相峰值）")), "value": both(lambda: volts(v(row["back_emf_peak"])))},
            {"label": both(lambda: T("Share of the inverter's limit", "占逆变器极限的比例")), "value": both(lambda: pct(v(row["share_of_limit"])))},
            {"label": both(lambda: T("Back-EMF, RMS line to line", "反电动势（线电压有效值）")), "value": both(lambda: volts(v(row["back_emf_line_rms"])))},
        ],
    }


FIGURES = {
    "md12-machine": fig_machine,
    "md12-rotors": fig_rotors,
    "md12-linkage": fig_linkage,
    "md12-torque": fig_torque,
    "md12-speed": fig_speed,
}

INTERACTIVE = {
    "md12-speed": {
        "parameter": {"id": "speed", "kind": "range", "label": lambda: T("Speed", "转速")},
        "steps": lab.SPEEDS, "default": drive.PM_SPEED, "frame": fig_speed, "describe": speed_step,
    },
}
