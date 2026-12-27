"""Figures of the lesson "The swing equation and the equal-area criterion" (Power Systems, lesson 11), drawn from
labs/power-systems/ps_swing.py. The generator set, the transformer and the grid are those of the course network, an
assumed design that describes no real site; every figure is a calculation on it, none is a measurement. The circuit
is drawn with the schematic kit."""
from __future__ import annotations

import functools
import math

import ps_swing as lab
from figure_tools import DEGREE, MINUS, Figure, Plot, Schematic, T, both, num, size, sym, unit, units, v

OUT = "assets/power-systems/dynamics-and-stability"
PREFIX = "ps11-"
DELTA = "\u03b4"
AREA_UNIT = "pu\u00b7rad"
E_PRIME = sym("E") + "\u2032"
X_PRIME = sym("x", "d") + "\u2032"
STEP = 1e-3            # s: the step of the simulation the figures draw, the default of the lab
WINDOW = 1.0           # s: the time axis of the swing
POWER_TOP = 2.8        # pu: the power axis
ANGLE_RANGE = (-90.0, 180.0)   # degrees: the angle axis of the swing; a curve that leaves it is cut at the edge


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


@functools.lru_cache(maxsize=1)
def model() -> lab.Machine:
    return lab.machine()


@functools.lru_cache(maxsize=None)
def clearing_row(clearing_time: float) -> dict:
    return next(row for row in result()["against_clearing_time"] if v(row["clearing_time"]) == clearing_time)


def default_clearing_time() -> float:
    """The step the plain figure shows: the longest clearing time of the steps that is still stable."""
    return max(v(row["clearing_time"]) for row in result()["against_clearing_time"] if row["stable"])


def deg(value: float, digits: int = 1) -> str:
    return num(value, digits) + DEGREE


def area(value: float) -> str:
    return num(value, 3, AREA_UNIT)


def pu(value: float, digits: int = 3) -> str:
    return num(value, digits, "pu")


def sine(m: lab.Machine, start: float, end: float) -> list[tuple[float, float]]:
    """Points of the power-angle curve between two angles in degrees."""
    count = max(2, int(abs(end - start) / 1.5) + 1)
    return [(a, m.pe(math.radians(a))) for a in (start + (end - start) * k / count for k in range(count + 1))]


def power_plot(fig: Figure, y: float, h: float) -> Plot:
    plot = Plot(fig, 44, y, 380, h, (0.0, 180.0), (0.0, POWER_TOP))
    plot.grid([0.0, 1.0, 2.0], ["0", "1", unit("2", "pu")])
    plot.xticks([0, 30, 60, 90, 120, 150, 180], ["0", "30", "60", "90", "120", "150", "180" + DEGREE])
    return plot


def areas(plot: Plot, m: lab.Machine, clearing: float, end: float | None) -> None:
    """The accelerating area up to the clearing angle and the braking area from there to `end`, angles in degrees."""
    shown = min(clearing, plot.xr[1])
    plot.area([(math.degrees(m.delta0), m.pm), (shown, m.pm)], "t2")
    if end is not None and end > clearing:
        plot.area(sine(m, clearing, end), "t1", base=m.pm)


# ----------------------------------------------------------------------------- key picture: the machine against the grid

def fig_system() -> Figure:
    r = result()
    b, mo = r["before_fault"], r["model"]
    fig = Figure(400, T("One machine against a stiff grid: two voltages of fixed size, a reactance between them, and an angle that can move",
                        "单机对无穷大电网：两个大小不变的电压，中间一个电抗，还有一个会变化的角度"),
                 T("Classical model of the generator set G, the transformer T1 and the grid: one phase, resistance neglected, per unit on 100 kVA. "
                   "The switch stands for the three-phase fault at bus 2. Assumed data",
                   "发电机组 G、变压器 T1 和电网的经典模型：一相，忽略电阻，以 100 kVA 为基准的标幺值。开关代表母线 2 的三相短路。假设数据"),
                 T(f"A circuit from top to bottom: an AC voltage source of {b['emf']['abs']:.3f} per unit, the voltage behind the "
                   f"transient reactance; the transient reactance of {v(mo['x_machine']):.4f} per unit; bus 2, from which an open switch, the fault, leads "
                   f"to earth; the reactance of T1, {v(mo['x_transformer']):.4f} per unit; bus 1; the reactance of the grid, "
                   f"{v(mo['x_grid']):.3f} per unit; and a second AC voltage source of {b['source']['abs']:.3f} per unit, the stiff grid.",
                   f"一个自上而下的电路：{b['emf']['abs']:.3f} 标幺值的交流电压源，即暂态电抗后的电压；{v(mo['x_machine']):.4f} 标幺值的暂态电抗；母线 2，"
                   f"从它引出一个断开的开关（即短路）接地；T1 的电抗 {v(mo['x_transformer']):.4f} 标幺值；母线 1；电网的电抗 {v(mo['x_grid']):.3f} 标幺值；"
                   f"以及第二个交流电压源，{b['source']['abs']:.3f} 标幺值，即无穷大电网。"))
    sch = Schematic(fig, y=24)
    machine = sch.part("source_ac", (3, 3), label=E_PRIME, value=pu(b["emf"]["abs"]), side="left", accent=True)
    sch.part("ground", machine.pin("n"))
    xd = sch.part("inductor", (9, 4), label="j" + X_PRIME, value=f"j{v(mo['x_machine']):.4f} pu")
    bus2 = sch.bus((7, 7), 8, label=T("bus 2", "母线 2"), side="left")
    fault = sch.part("switch_open", (14, 9), label=T("fault", "短路"), side="right")
    sch.part("ground", fault.pin("b"))
    xt = sch.part("inductor", (9, 10), label=sym("T", "1"), value=f"j{v(mo['x_transformer']):.4f} pu")
    bus1 = sch.bus((7, 13), 4, label=T("bus 1", "母线 1"), side="left")
    xg = sch.part("inductor", (9, 16), label=T("grid", "电网"), value=f"j{v(mo['x_grid']):.3f} pu")
    grid = sch.part("source_ac", (9, 21), label=sym("V"), value=pu(b["source"]["abs"]), side="right")
    sch.part("ground", grid.pin("n"))
    sch.wire(machine.pin("p"), (9, 1), xd.pin("a"))
    sch.wire(xd.pin("b"), bus2.point(2))
    sch.wire(bus2.point(2), xt.pin("a"))
    sch.wire(xt.pin("b"), bus1.point(2))
    sch.wire(bus1.point(2), xg.pin("a"))
    sch.wire(xg.pin("b"), grid.pin("p"))
    sch.draw()
    fig.note(T(f"The reactances add up to {v(mo['x_total']):.4f} pu. The power angle {DELTA} is the angle by which E\u2032 leads V: "
               f"{deg(v(b['power_angle']))} while G delivers {v(r['inputs']['power']) / 1e3:.0f} kW. The cables, the load and the converter are left out.",
               f"电抗合计 {v(mo['x_total']):.4f} pu。功角 {DELTA} 是 E\u2032 超前 V 的角度：G 输出 "
               f"{v(r['inputs']['power']) / 1e3:.0f} kW 时为 {deg(v(b['power_angle']))}。电缆、负载和变换器都略去。"))
    return fig


# ----------------------------------------------------------------------------- the balance of the two powers

def fig_balance() -> Figure:
    r, m = result(), model()
    b, c = r["before_fault"], r["criterion"]
    d0, limit = v(b["power_angle"]), v(c["angle_of_no_return"])
    s = size("small")
    fig = Figure(250, T("Between the two angles of balance the network brakes the rotor; outside them the rotor is driven ahead",
                        "在两个平衡角之间，电网对转子起制动作用；在它们之外，转子被推着加速"),
                 T("Electrical power of the generator set against the power angle, in per unit on 100 kVA, and its constant mechanical power. "
                   "A calculation on assumed data, not a measurement",
                   "发电机组的电磁功率随功角的变化（以 100 kVA 为基准的标幺值），以及它恒定的机械功率。基于假设数据的计算结果，不是测量值"),
                 T(f"Half a sine wave of electrical power from 0 to 180 degrees, with a peak of {v(b['largest_power']):.3f} per unit at 90 degrees, and a "
                   f"dashed horizontal line at the mechanical power of {v(r['model']['mechanical_power']):.2f} per unit. The two cross at "
                   f"{d0:.1f} degrees, the steady angle, and at {limit:.1f} degrees, the angle of no return. Between the two the region is shaded "
                   f"blue: the electrical power is the larger and the rotor is braked. Outside them it is shaded orange: the rotor accelerates.",
                   f"从 0 到 180 度的半个正弦波，表示电磁功率，在 90 度处达到峰值 {v(b['largest_power']):.3f} 标幺值；一条水平虚线表示 "
                   f"{v(r['model']['mechanical_power']):.2f} 标幺值的机械功率。两者相交于稳态功角 {d0:.1f} 度和不可返回的角度 {limit:.1f} 度。"
                   f"两点之间的区域涂成蓝色：电磁功率较大，转子被制动。两点之外涂成橙色：转子加速。"))
    plot = power_plot(fig, s * 1.3, 190)
    plot.band(0.0, d0, "t2")
    plot.band(d0, limit, "t1")
    plot.band(limit, 180.0, "t2")
    plot.reference(m.pm)
    plot.curve(sine(m, 0.0, 180.0), "s1 thick")
    plot.marker(d0, m.pm, "s1f")
    plot.marker(limit, m.pm, "s1f")
    plot.xaxis()
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T(f"electrical power, at most {pu(v(b['largest_power']))}", f"电磁功率，最大 {pu(v(b['largest_power']))}")),
                ("dash", "sec", T(f"mechanical power, {pu(m.pm, 2)}", f"机械功率 {pu(m.pm, 2)}"))])
    fig.note(T(f"Dots: the steady angle {deg(d0)}, to which the rotor is pulled back from either side, and the angle of no return {deg(limit)}, "
               f"beyond which it is driven further away. Blue: braked. Orange: driven ahead.",
               f"圆点：稳态功角 {deg(d0)}，转子从两侧都会被拉回这里；不可返回的角度 {deg(limit)}，越过它转子就被越推越远。蓝色：制动。橙色：加速。"))
    return fig


# ----------------------------------------------------------------------------- small swings

def fig_small_swing() -> Figure:
    r, m = result(), model()
    b, small = r["before_fault"], r["simulation"]["small_swing"]
    d0, offset, period = v(b["power_angle"]), v(small["offset"]), v(b["swing_period"])
    s = size("small")
    fig = Figure(230, T("Pushed a little off its steady angle, the rotor swings about it like a mass on a spring, about four times a second",
                        "稍微偏离稳态功角后，转子像弹簧上的质量一样围绕它摇摆，每秒约四次"),
                 T(f"Power angle, in degrees, against time, in s, after a start {offset:.0f}{DEGREE} above the steady angle, without a fault: stepped in time "
                   f"(line) and by the linear formula (dots). Calculated from assumed data, not measured",
                   f"从高于稳态功角 {offset:.0f}{DEGREE} 处出发、没有短路时，功角（度）随时间（s）的变化：逐步仿真（曲线）和线性公式（圆点）。由假设数据计算，不是测量值"),
                 T(f"A cosine-shaped curve of the power angle against time over 0.6 seconds. It starts at {d0 + offset:.1f} degrees, swings down to "
                   f"{d0 - offset:.1f} degrees and back, about the steady angle of {d0:.1f} degrees, which is a dashed line. One swing takes "
                   f"{period:.3f} seconds, a frequency of {v(b['swing_frequency']):.2f} hertz. Dots of the linear formula lie on the curve. "
                   f"The swing does not die out: the model has no damping.",
                   f"功角随时间变化的余弦形曲线，时间跨度 0.6 秒。它从 {d0 + offset:.1f} 度出发，摆到 {d0 - offset:.1f} 度再回来，围绕用虚线表示的稳态功角 "
                   f"{d0:.1f} 度摇摆。一次摇摆用时 {period:.3f} 秒，频率为 {v(b['swing_frequency']):.2f} 赫兹。线性公式给出的圆点落在曲线上。"
                   f"摇摆不会衰减：模型里没有阻尼。"))
    span = 0.6
    plot = Plot(fig, 44, s * 1.3, 380, 170, (0.0, span), (0.0, 20.0))
    plot.grid([0.0, 5.0, 10.0, 15.0, 20.0], ["0", "5", "10", "15", "20" + DEGREE])
    plot.xticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6], ["0", "0.1", "0.2", "0.3", "0.4", "0.5", unit("0.6", "s")])
    plot.reference(d0)
    points = m.swing(0.0, span, STEP, start=m.delta0 + math.radians(offset))
    plot.curve([(t, math.degrees(delta)) for t, delta, _ in points[::4]], "s1 thick")
    for k in range(0, 25):
        t = k * span / 24.0
        fig.disc(plot.px(t), plot.py(d0 + offset * math.cos(2.0 * math.pi * t / period)), units(2.6), "s2f")
    plot.xaxis()
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T("stepped in time", "逐步仿真")), ("dot", "s2f", T("linear formula", "线性公式")),
                ("dash", "sec", T(f"steady angle {deg(d0)}", f"稳态功角 {deg(d0)}"))])
    fig.note(T(f"One swing takes {period:.3f} s: {v(b['swing_frequency']):.2f} Hz. Stepped, the period is {v(small['period']):.4f} s. No damping in the model, "
               f"so the swing goes on.",
               f"一次摇摆用时 {period:.3f} s：{v(b['swing_frequency']):.2f} Hz。逐步仿真得到的周期是 {v(small['period']):.4f} s。模型里没有阻尼，所以摇摆一直持续。"))
    return fig


# ----------------------------------------------------------------------------- the two areas at the critical clearing angle

def fig_critical() -> Figure:
    r, m = result(), model()
    b, c = r["before_fault"], r["criterion"]
    d0, limit, critical = v(b["power_angle"]), v(c["angle_of_no_return"]), v(c["critical_angle"])
    s = size("small")
    fig = Figure(250, T("The fault may last until the area gained equals the largest area the network can take back",
                        "短路最多持续到：加速面积等于电网所能收回的最大面积"),
                 T("Power against power angle, in per unit on 100 kVA, for the critical clearing angle: the accelerating area during the fault and the braking "
                   "area after it. Calculated from assumed data, not measured",
                   "极限切除角下的功率—功角图（以 100 kVA 为基准的标幺值）：短路期间的加速面积和切除后的制动面积。由假设数据计算，不是测量值"),
                 T(f"The half sine wave of electrical power and the dashed line of mechanical power. An orange rectangle under the dashed line reaches from "
                   f"the steady angle of {d0:.1f} degrees to the critical clearing angle of {critical:.1f} degrees: the accelerating area, "
                   f"{v(c['accelerating_area']):.3f} per unit radians. A blue area between the sine wave and the dashed line reaches from there to the angle "
                   f"of no return, {limit:.1f} degrees: the braking area, of the same size.",
                   f"半个正弦波表示电磁功率，虚线表示机械功率。虚线下方的橙色矩形从稳态功角 {d0:.1f} 度伸到极限切除角 {critical:.1f} 度：这是加速面积，"
                   f"{v(c['accelerating_area']):.3f} 标幺值·弧度。正弦波与虚线之间的蓝色区域从那里伸到不可返回的角度 {limit:.1f} 度：这是制动面积，大小相同。"))
    plot = power_plot(fig, s * 1.3, 190)
    areas(plot, m, critical, limit)
    plot.reference(m.pm)
    plot.curve(sine(m, 0.0, 180.0), "s1 thick")
    fig.line(plot.px(critical), plot.py(0.0), plot.px(critical), plot.py(m.pe(math.radians(critical))), "s2 thick")
    for angle in (d0, limit):
        plot.marker(angle, m.pm, "s1f")
    plot.marker(critical, m.pe(math.radians(critical)), "s1f")
    plot.xaxis()
    fig.cursor = s * 1.6
    fig.legend([("box", "s2f", T(f"accelerating area, {area(v(c['accelerating_area']))}", f"加速面积 {area(v(c['accelerating_area']))}")),
                ("box", "s1f", T(f"braking area, {area(v(c['decelerating_area']))}", f"制动面积 {area(v(c['decelerating_area']))}")),
                ("line", "s1", T("electrical power", "电磁功率")), ("dash", "sec", T("mechanical power", "机械功率"))])
    fig.note(T(f"During the fault the electrical power is zero. Cleared at {deg(critical)}, after {v(c['critical_time']):.3f} s, the rotor just stops at "
               f"{deg(limit)}. The areas are drawn in a lighter shade of their colour.",
               f"短路期间电磁功率为零。在 {deg(critical)}（{v(c['critical_time']):.3f} s 后）切除时，转子刚好在 {deg(limit)} 处停住。图中的面积用同一颜色的浅色画出。"))
    return fig


# ----------------------------------------------------------------------------- the clearing time (interactive)

def verdict(row: dict) -> tuple[str, str]:
    if row["stable"]:
        largest = deg(v(row["largest_angle"]))
        return f"stable, up to {largest}", f"稳定，最大 {largest}"
    return "out of step", "失步"


def clearing_readouts(clearing_time: float) -> list[tuple[tuple[str, str], tuple[str, str]]]:
    row = clearing_row(clearing_time)
    angle, gained = deg(v(row["clearing_angle"])), area(v(row["accelerating_area"]))
    return [(("Angle at clearing", "切除时的功角"), (angle, angle)), (("Accelerating area", "加速面积"), (gained, gained)),
            (("First swing", "第一摆"), verdict(row))]


def fig_clearing(clearing_time: float | None = None) -> Figure:
    clearing_time = default_clearing_time() if clearing_time is None else clearing_time
    r, m, row = result(), model(), clearing_row(clearing_time)
    b, c = r["before_fault"], r["criterion"]
    d0, limit, cleared = v(b["power_angle"]), v(c["angle_of_no_return"]), v(row["clearing_angle"])
    largest = v(row["largest_angle"]) if row["stable"] else None
    values = clearing_readouts(clearing_time)
    st, s = size("text"), size("small")
    top_h, low_h = 112.0, 112.0
    top_y = s * 1.3
    low_y = top_y + top_h + s * 3.0
    height = low_y + low_h + s * 2.4 + st * 1.5 * 4 + 4.0
    seconds = f"{clearing_time:.3f} s"
    fig = Figure(height, T("Cleared in time, the rotor swings back; cleared too late, it has gained more than the network can take back",
                           "切除及时，转子摆回来；切除太晚，它得到的能量超过电网所能收回的"),
                 T("Above: power, in per unit, against power angle, with the accelerating and the braking area. Below: power angle against time from the "
                   "instant of the fault, stepped in time; the band is the fault. Calculated from assumed data, not measured",
                   "上：功率（标幺值）随功角的变化，以及加速面积和制动面积。下：从短路瞬间起功角随时间的变化（逐步仿真），色带表示短路期间。由假设数据计算，不是测量值"),
                 T(f"Two plots for a fault at bus 2 cleared after {seconds}. Above, the half sine wave of electrical power and the dashed line of "
                   f"mechanical power; an orange rectangle from the steady angle of {d0:.1f} degrees to the clearing angle of {v(row['clearing_angle']):.1f} "
                   f"degrees is the accelerating area, {v(row['accelerating_area']):.3f} per unit radians; "
                   + (f"a blue area of the same size between the sine wave and the dashed line ends at {largest:.1f} degrees, where the rotor turns back. "
                      f"Below, the power angle rises during the fault, reaches {largest:.1f} degrees and then swings between that and "
                      f"{v(row['smallest_angle']):.1f} degrees without dying out."
                      if largest is not None else
                      f"the blue braking area up to the angle of no return, {limit:.1f} degrees, is only {v(row['decelerating_area_available']):.3f} "
                      f"per unit radians, which is too little. Below, the power angle rises, passes {limit:.1f} degrees and leaves the plot at its "
                      f"upper edge of 180 degrees: the machine is out of step."),
                   f"母线 2 短路并在 {seconds} 后切除时的两幅图。上图是表示电磁功率的半个正弦波和表示机械功率的虚线；从稳态功角 {d0:.1f} 度到切除时功角 "
                   f"{v(row['clearing_angle']):.1f} 度的橙色矩形是加速面积，{v(row['accelerating_area']):.3f} 标幺值·弧度；"
                   + (f"正弦波与虚线之间大小相同的蓝色区域止于 {largest:.1f} 度，转子在那里往回摆。下图中功角在短路期间上升，达到 {largest:.1f} 度，"
                      f"之后在它和 {v(row['smallest_angle']):.1f} 度之间来回摇摆，不衰减。"
                      if largest is not None else
                      f"到不可返回的角度 {limit:.1f} 度为止的蓝色制动面积只有 {v(row['decelerating_area_available']):.3f} 标幺值·弧度，不够用。"
                      f"下图中功角不断上升，越过 {limit:.1f} 度，并在 180 度的上边缘离开图面：电机失步。")), fixed=True)

    top = power_plot(fig, top_y, top_h)
    areas(top, m, cleared, largest if largest is not None else (limit if cleared < limit else None))
    top.reference(m.pm)
    fig.line(top.px(limit), top.py(0.0), top.px(limit), top.py(POWER_TOP), "sec dash")
    top.curve(sine(m, 0.0, 180.0), "s1 thick")
    top.marker(d0, m.pm, "s1f")
    if cleared <= 180.0:
        fig.line(top.px(cleared), top.py(0.0), top.px(cleared), top.py(m.pe(math.radians(cleared))), "s2 thick")
        top.marker(cleared, m.pe(math.radians(cleared)), "s1f")
    if largest is not None:
        top.marker(largest, m.pe(math.radians(largest)), "s1f")
    top.xaxis()

    low = Plot(fig, 44, low_y, 380, low_h, (0.0, WINDOW), ANGLE_RANGE)
    low.band(0.0, clearing_time, "accent")
    low.grid([-90.0, 0.0, 90.0, 180.0], [MINUS + "90", "0", "90", "180" + DEGREE])
    low.xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0], ["0", "0.2", "0.4", "0.6", "0.8", unit("1.0", "s")])
    fig.line(low.x, low.py(limit), low.x + low.w, low.py(limit), "sec dash")
    curve = []
    for t, delta, _ in m.swing(clearing_time, WINDOW, STEP):
        angle = math.degrees(delta)
        if angle > ANGLE_RANGE[1]:      # cut at the upper edge, at the instant the curve reaches it
            t0, a0 = curve[-1]
            curve.append((t0 + (t - t0) * (ANGLE_RANGE[1] - a0) / (angle - a0), ANGLE_RANGE[1]))
            break
        curve.append((t, angle))
    low.curve(curve[::2] + curve[-1:], "s3 thick")
    if cleared <= ANGLE_RANGE[1]:       # beyond the edge the curve has left the plot before the fault is cleared
        low.marker(clearing_time, cleared, "s3f")
    low.xaxis()

    lines = [T(f"cleared after {seconds}, at {values[0][1][0]}", f"{seconds} 后切除，此时功角 {values[0][1][1]}"),
             T(f"accelerating area: {values[1][1][0]}", f"加速面积：{values[1][1][1]}"),
             T(f"braking area to {deg(limit)}: {area(v(row['decelerating_area_available']))}", f"到 {deg(limit)} 的制动面积：{area(v(row['decelerating_area_available']))}"),
             T(f"first swing: {values[2][1][0]}", f"第一摆：{values[2][1][1]}")]
    y = low_y + low_h + s * 2.4
    for line in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, line, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", "s1", T("electrical power", "电磁功率")), ("dash", "sec", T(f"mechanical power; angle of no return {deg(limit)}", f"机械功率；不可返回的角度 {deg(limit)}")),
                ("box", "s2f", T("accelerating area", "加速面积")), ("box", "s1f", T("braking area", "制动面积")), ("line", "s3", T("power angle", "功角"))])
    fig.note(T(f"The areas are drawn in a lighter shade of their colour. An angle beyond 180{DEGREE} is cut off at the edge of the plot: the area drawn "
               f"stops there, while the read-out gives the whole area. No damping in the model: a stable swing goes on.",
               f"图中的面积用同一颜色的浅色画出。超过 180{DEGREE} 的角度在图的边缘处截断：画出的面积到此为止，读数给出的则是全部面积。"
               f"模型里没有阻尼：稳定的摇摆会一直持续。"))
    return fig


def clearing_step(clearing_time: float) -> dict:
    row = clearing_row(clearing_time)
    values = clearing_readouts(clearing_time)
    name = f"{clearing_time:.3f} s"
    available = area(v(row["decelerating_area_available"]))
    limit = deg(v(result()["criterion"]["angle_of_no_return"]))
    return {
        "number": clearing_time,
        "value": both(lambda: name),
        "alt": both(lambda: T(
            f"Fault cleared after {name}, at {values[0][1][0]}: accelerating area {values[1][1][0]}, braking area up to {limit} {available}. "
            f"First swing: {values[2][1][0]}" + ("." if row["stable"] else "; the curve leaves the plot at its upper edge."),
            f"短路在 {name} 后切除，此时功角 {values[0][1][1]}：加速面积 {values[1][1][1]}，到 {limit} 为止的制动面积 {available}。"
            f"第一摆：{values[2][1][1]}" + ("。" if row["stable"] else "；功角曲线从图的上边缘离开图面。"))),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: T(*value))} for label, value in values],
    }


FIGURES = {
    "ps11-system": fig_system,
    "ps11-balance": fig_balance,
    "ps11-small-swing": fig_small_swing,
    "ps11-critical": fig_critical,
    "ps11-clearing": fig_clearing,
}

INTERACTIVE = {
    "ps11-clearing": {
        "parameter": {"id": "clearing-time", "kind": "range", "label": lambda: T("Clearing time of the fault", "短路切除时间")},
        "steps": lab.CLEARING_TIMES, "default": default_clearing_time(),
        "frame": fig_clearing, "describe": clearing_step,
    },
}
