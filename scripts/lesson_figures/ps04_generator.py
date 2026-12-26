"""Figures of the lesson "The synchronous generator in the network: a voltage behind a reactance" (Power Systems,
lesson 4), drawn from labs/power-systems/ps_generator.py. The generator set is the assumed one of the course network;
every figure is a calculation on the model of an EMF behind the synchronous reactance, none is a measurement. The
equivalent circuit is drawn with the schematic kit, the phasor diagram with the phasor kit."""
from __future__ import annotations

import functools
import math

import network_design as nd
import ps_generator as lab
from figure_tools import DEGREE, MINUS, Figure, PhasorDiagram, Plot, Schematic, T, both, narrow, num, size, sym, unit, units, v

OUT = "assets/power-systems/machines-and-transformers"
PREFIX = "ps04-"
DELTA, PHI = "\u03b4", "\u03c6"
XD = sym("x", "d")


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


def c(quantity: dict) -> complex:
    return complex(quantity["re"], quantity["im"])


def kw(quantity: dict, digits: int = 1) -> str:
    return num(v(quantity) / 1e3, digits, "kW")


def kvar(quantity: dict, digits: int = 1) -> str:
    return num(v(quantity) / 1e3, digits, "kvar")


def deg(value: float, digits: int = 1) -> str:
    return num(value, digits) + DEGREE


# ----------------------------------------------------------------------------- key picture: the equivalent circuit

def fig_circuit() -> Figure:
    r = result()
    p = r["point"]
    fig = Figure(190, T("Seen from the network, a synchronous generator is a voltage source behind one reactance",
                        "从电网看，同步发电机就是一个电抗后面的电压源"),
                 T("Equivalent circuit of one phase of the generator set, round rotor, resistance neglected; per unit on its own rating of 60 kVA. Assumed data",
                   "发电机组一相的等效电路，隐极，忽略电阻；以它自身的额定容量 60 kVA 为基准的标幺值。假设数据"),
                 T(f"A circuit from left to right: an AC voltage source, the EMF E of {v(p['emf']):.2f} per unit; in series the synchronous reactance of "
                   f"{nd.G_XD:.1f} per unit, which carries the current I; and at the right the two terminals of the machine at bus 2, between which the "
                   f"terminal voltage V of 1 per unit stands.",
                   f"一个自左向右的电路：交流电压源，即 {v(p['emf']):.2f} 标幺值的电动势 E；与它串联的是 {nd.G_XD:.1f} 标幺值的同步电抗，其中流过电流 I；"
                   f"右边是电机接在母线 2 上的两个端子，端子之间是 1 标幺值的端电压 V。"))
    sch = Schematic(fig, y=30)
    source = sch.part("source_ac", (3, 4), label=sym("E"), value=f"{v(p['emf']):.2f} pu", side="left", accent=True)
    coil = sch.part("inductor", (10, 2), "left", label="j" + XD, value=f"j{nd.G_XD:.1f} pu")
    top = sch.terminal((17, 2), T("bus 2", "母线 2"), "right")
    bottom = sch.terminal((17, 6))
    sch.wire(source.pin("p"), coil.pin("a"))
    sch.wire(coil.pin("b"), top)
    sch.wire(source.pin("n"), bottom)
    sch.arrow((13, 1.3), (16, 1.3), sym("I"), "s2", side="above")
    sch.measure((17, 6), (17, 2), sym("V") + " = 1 pu", side="right", offset=(1.5, 0.0))
    sch.draw()
    fig.note(T("The prime mover sets the active power, the excitation sets the EMF. The network holds the terminal voltage.",
               "原动机决定有功功率，励磁决定电动势。端电压由电网保持。"))
    return fig


# ----------------------------------------------------------------------------- the phasor diagram (interactive)

@functools.lru_cache(maxsize=None)
def excitation_row(emf: float) -> dict:
    return next(row for row in result()["against_excitation"] if v(row["emf"]) == emf)


def emf_name(emf: float) -> str:
    return f"{emf:.2f} pu"


def phasor_box() -> tuple[float, float, float, float]:
    return (20.0, 8.0, 400.0, 220.0 if narrow() else 170.0)


def draw_phasors(fig: Figure, row: dict, scales=None, origin=None) -> PhasorDiagram:
    pd = PhasorDiagram(fig, *phasor_box(), scales=scales, origin=origin)
    current = c(row["current"])
    volt = pd.phasor(lab.VOLTAGE, sym("V"), "voltage", cls="s1", place="middle")
    pd.phasor(current, sym("I"), "current", cls="s2")
    pd.phasor(c(row["reactance_voltage"]), "j" + XD + sym("I"), "voltage", cls="s4", on=volt)
    emf = pd.phasor(c(row["emf_phasor"]), sym("E"), "voltage", cls="s3")
    pd.axis()
    pd.angle(volt, emf, DELTA)
    pd.draw()
    return pd


@functools.lru_cache(maxsize=None)
def phasor_frame(edition_is_narrow: bool) -> tuple:
    """Scales and origin of the diagram that holds every step: fitted once, to the two ends of the sweep together."""
    rows = [excitation_row(value) for value in (lab.emf_steps()[0], lab.emf_steps()[-1])]
    fig = Figure(300, "", "", "")
    pd = PhasorDiagram(fig, *phasor_box())
    for row in rows:
        volt = pd.phasor(lab.VOLTAGE, None, "voltage")
        pd.phasor(c(row["current"]), None, "current")
        pd.phasor(c(row["reactance_voltage"]), None, "voltage", on=volt)
        pd.phasor(c(row["emf_phasor"]), None, "voltage")
    pd.draw()
    return tuple(sorted(pd.scales.items())), pd.origin


NEARLY_NONE = 0.01  # a rule of presentation, not of the design: below this share of the rating the reactive power is called almost none


def machine_state(emf: float) -> tuple[str, str]:
    """In words what the machine does with reactive power at an EMF, in English and Chinese."""
    reactive = v(excitation_row(emf)["q"])
    if abs(reactive) < NEARLY_NONE:
        return ("exchanges almost no reactive power", "几乎不交换无功")
    return ("supplies reactive power", "发出无功") if reactive > 0.0 else ("absorbs reactive power", "吸收无功")


def excitation_readouts(emf: float) -> list[tuple[tuple[str, str], tuple[str, str]]]:
    row = excitation_row(emf)
    return [(("Power angle", "功角"), (deg(v(row["power_angle"])),) * 2),
            (("Reactive power", "无功功率"), (kvar(row["reactive_power"], 1),) * 2),
            (("Stator current", "定子电流"), (num(v(row["current_amps"]), 1, "A"),) * 2)]


def fig_phasor(emf: float | None = None) -> Figure:
    emf = lab.rated_emf() if emf is None else emf
    row = excitation_row(emf)
    values = excitation_readouts(emf)
    state = machine_state(emf)
    st, s = size("text"), size("small")
    box = phasor_box()
    height = box[1] + box[3] + s * 1.2 + st * 1.5 * 4 + 4.0
    fig = Figure(height, T("More excitation lengthens the EMF: at the same power the angle shrinks and the reactive power goes from absorbed to supplied",
                           "励磁越强，电动势越长：功率不变时功角变小，无功从吸收变为发出"),
                 T(f"Phasor diagram of the generator set at {kw(row['power'], 0)} and a terminal voltage of 1 pu, for one value of the EMF; voltages in per unit "
                   "on its rating, the current to its own scale. A calculation, not a measurement",
                   f"发电机组在 {kw(row['power'], 0)}、端电压 1 pu 时的相量图，对应一个电动势值；电压为以其额定容量为基准的标幺值，电流另用比例尺。计算结果，不是测量值"),
                 T(f"A phasor diagram for an EMF of {emf_name(emf)}. The terminal voltage V lies along the reference axis. The voltage across the "
                   f"reactance stands on its tip, at right angles to the current I, and the EMF E closes the chain at a power angle of "
                   f"{deg(v(row['power_angle']))} ahead of V. The tip of E lies at the same height at every excitation, because the power is the same. "
                   f"The current is {num(v(row['current_amps']), 1, 'A')} at {deg(abs(row['current']['deg']))} "
                   f"{'behind' if row['current']['deg'] < 0 else 'ahead of'} V, and the machine {state[0]}: {values[1][1][0]}.",
                   f"电动势为 {emf_name(emf)} 时的相量图。端电压 V 沿参考轴。电抗上的电压接在它的末端，与电流 I 垂直；电动势 E 使相量链闭合，超前 V 的功角为 "
                   f"{deg(v(row['power_angle']))}。由于功率不变，E 的末端在各种励磁下都处在同一高度。电流为 {num(v(row['current_amps']), 1, 'A')}，"
                   f"{'滞后' if row['current']['deg'] < 0 else '超前'} V {deg(abs(row['current']['deg']))}，发电机{state[1]}：{values[1][1][1]}。"), fixed=True)
    scales, origin = phasor_frame(narrow())
    draw_phasors(fig, row, dict(scales), origin)
    lines = [T(f"EMF {emf_name(emf)}: power angle {values[0][1][0]}", f"电动势 {emf_name(emf)}：功角 {values[0][1][1]}"),
             T(f"reactive power: {values[1][1][0]}", f"无功功率：{values[1][1][1]}"),
             T(f"stator current: {values[2][1][0]}", f"定子电流：{values[2][1][1]}"),
             T(f"the machine {state[0]}", f"发电机{state[1]}")]
    y = box[1] + box[3] + s * 1.2
    for line in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, line, "num")
    fig.see(height - units(6))
    return fig


def excitation_step(emf: float) -> dict:
    values = excitation_readouts(emf)
    state = machine_state(emf)
    row = excitation_row(emf)
    name = emf_name(emf)
    return {
        "number": round(emf, 4),
        "value": both(lambda: name),
        "alt": both(lambda: T(f"EMF of {name} at {kw(row['power'], 0)}: power angle {values[0][1][0]}, stator current {values[2][1][0]}; "
                              f"the machine {state[0]}, {values[1][1][0]}.",
                              f"电动势 {name}，功率 {kw(row['power'], 0)}：功角 {values[0][1][1]}，定子电流 {values[2][1][1]}；发电机{state[1]}，{values[1][1][1]}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: T(*value))} for label, value in values],
    }


# ----------------------------------------------------------------------------- the power-angle curve

def fig_power_angle() -> Figure:
    r = result()
    p = r["point"]
    rating = v(r["base"]["power"]) / 1e3
    low = r["against_excitation"][0]
    s = size("small")
    fig = Figure(250, T("Power grows with the sine of the power angle, up to a largest value that the EMF sets",
                        "功率随功角的正弦增大，最大值由电动势决定"),
                 T("Active power of the generator set, in kW, against the power angle, in degrees, at a terminal voltage of 1 pu, for two values of the EMF. "
                   "A calculation, not a measurement",
                   "端电压为 1 pu 时，发电机组的有功功率（kW）随功角（度）的变化，对应两个电动势值。计算结果，不是测量值"),
                 T(f"Two half sine waves from 0 to 180 degrees. With the rated EMF of {v(p['emf']):.2f} per unit the curve peaks at "
                   f"{kw(p['largest_power_watts'])} at 90 degrees; the rated power of {kw(p['power'], 0)} is reached at {deg(v(p['power_angle']))}. "
                   f"With an EMF of {v(low['emf']):.2f} per unit the curve peaks at {kw(low['largest_power_watts'])}, and the same {kw(p['power'], 0)} "
                   f"need {deg(v(low['power_angle']))}. A dashed line marks the power of the prime mover.",
                   f"从 0 到 180 度的两条半个正弦波。电动势为额定的 {v(p['emf']):.2f} 标幺值时，曲线在 90 度处达到峰值 {kw(p['largest_power_watts'])}；"
                   f"额定功率 {kw(p['power'], 0)} 出现在 {deg(v(p['power_angle']))}。电动势为 {v(low['emf']):.2f} 标幺值时，峰值为 {kw(low['largest_power_watts'])}，"
                   f"同样的 {kw(p['power'], 0)} 需要 {deg(v(low['power_angle']))}。虚线标出原动机的功率。"))
    plot = Plot(fig, 44, s * 1.3, 380, 190, (0.0, 180.0), (0.0, 100.0))
    plot.band(90.0, 180.0, "t2")
    plot.grid([0.0, 20.0, 40.0, 60.0, 80.0, 100.0], ["0", "20", "40", "60", "80", unit("100", "kW")])
    plot.xticks([0, 30, 60, 90, 120, 150, 180], ["0", "30", "60", "90", "120", "150", "180" + DEGREE])
    plot.reference(v(p["power"]) / 1e3)
    for row, cls in ((low, "s2 thick"), (p, "s1 thick")):
        plot.curve([(a, v(row["largest_power"]) * rating * math.sin(math.radians(a))) for a in range(0, 181, 2)], cls)
    plot.marker(v(low["power_angle"]), v(low["power"]) / 1e3, "s2f")
    plot.marker(v(p["power_angle"]), v(p["power"]) / 1e3, "s1f")
    plot.xaxis()
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T(f"EMF {v(p['emf']):.2f} pu: {kw(p['power'], 0)} at {deg(v(p['power_angle']))}, at most {kw(p['largest_power_watts'])}",
                                 f"电动势 {v(p['emf']):.2f} pu：{kw(p['power'], 0)} 对应 {deg(v(p['power_angle']))}，最大 {kw(p['largest_power_watts'])}")),
                ("line", "s2", T(f"EMF {v(low['emf']):.2f} pu: {kw(low['power'], 0)} at {deg(v(low['power_angle']))}, at most {kw(low['largest_power_watts'])}",
                                 f"电动势 {v(low['emf']):.2f} pu：{kw(low['power'], 0)} 对应 {deg(v(low['power_angle']))}，最大 {kw(low['largest_power_watts'])}")),
                ("dash", "sec", T(f"power of the prime mover, {kw(p['power'], 0)}", f"原动机的功率 {kw(p['power'], 0)}"))])
    fig.note(T(f"Beyond 90{DEGREE} (shaded) more angle gives less power: no steady operation there in this model.",
               f"超过 90{DEGREE}（阴影区）后，功角再大，功率反而减小：在这个模型里那里不能稳定运行。"))
    return fig


# ----------------------------------------------------------------------------- the limits in the P-Q plane

def fig_limits() -> Figure:
    r = result()
    lim = r["limits"]
    rating = v(r["base"]["power"]) / 1e3
    centre, radius = v(lim["field_current"]["centre_q"]), v(lim["field_current"]["radius"])
    p_max = v(lim["prime_mover"]["p"])
    s = size("small")
    fig = Figure(284, T("Field current, prime mover and stability bound what this generator may deliver; the stator limit touches the region at the rated point",
                        "励磁电流、原动机和稳定性围出这台发电机可以输出的范围；定子极限只在额定点碰到它"),
                 T("Active power against reactive power of the generator set, in kW and kvar; to the right the machine supplies reactive power. "
                   "Limits derived from the assumed design, not measured",
                   "发电机组的有功功率与无功功率，单位 kW 和 kvar；向右表示发电机发出无功。极限由假设的设计推出，不是测量值"),
                 T(f"A plane with reactive power from {MINUS}40 to 70 kvar to the right and active power from 0 to 60 kW upwards. The allowed region "
                   f"is bounded on the right by the arc of the field-current limit, on top "
                   f"by the horizontal line of the prime mover at {kw(lim['prime_mover']['power'], 0)}, and on the left by the vertical line of "
                   f"steady-state stability at {kvar(lim['steady_state_stability']['reactive_power'])}. The circle of the stator-current limit of "
                   f"{rating:.0f} kVA lies outside the region and touches it only at the rated point, {kw(lim['prime_mover']['power'], 0)} "
                   f"and {num(v(lim['rated_point']['q']) * rating, 0, 'kvar')}, where it meets the field arc and the horizontal line. Eight dots on the "
                   f"horizontal line are the eight excitations of the phasor figure.",
                   f"一个平面：横轴为无功功率，从 {MINUS}40 到 70 kvar；纵轴为有功功率，从 0 到 60 kW。允许运行的区域右边以励磁电流极限的圆弧为界，上边以原动机在 {kw(lim['prime_mover']['power'], 0)} 的水平线为界，左边以静态稳定极限在 "
                   f"{kvar(lim['steady_state_stability']['reactive_power'])} 的竖线为界。{rating:.0f} kVA 的定子电流极限圆在区域之外，只在额定点（{kw(lim['prime_mover']['power'], 0)}、"
                   f"{num(v(lim['rated_point']['q']) * rating, 0, 'kvar')}）碰到它，并在那里与励磁圆弧和水平线相交。水平线上的八个点是相量图中的八个励磁值。"))
    width = 380.0 - (14.0 if narrow() else 0.0)        # the plot as the narrow edition places it: one scale for kW and kvar, so that a circle is round
    plot = Plot(fig, 44, s * 1.3, 380, width * 62.0 / 110.0, (-40.0, 70.0), (0.0, 62.0))
    q_rated = v(lim["rated_point"]["q"])
    region = [(centre * rating, 0.0), (centre * rating, p_max * rating), (q_rated * rating, p_max * rating)]
    angle0 = math.atan2(p_max, q_rated - centre)
    region += [((centre + radius * math.cos(a)) * rating, radius * math.sin(a) * rating) for a in (angle0 * (1 - k / 40.0) for k in range(41))]
    plot.area(region, "t1")
    plot.grid([0.0, 20.0, 40.0, 60.0], ["0", "20", "40", unit("60", "kW")])
    for value in (-40, -20, 0, 20, 40, 60):
        fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
    plot.xticks([-20, 0, 20, 40, 60], [MINUS + "20", "0", "20", "40", unit("60", "kvar")])
    stator = [(math.cos(a) * rating, math.sin(a) * rating) for a in (math.radians(k) for k in range(0, 181, 2))]
    plot.curve([(x, y) for x, y in stator if -40.0 <= x <= 70.0 and y <= 62.0], "s1 thick")
    field = [((centre + radius * math.cos(a)) * rating, radius * math.sin(a) * rating) for a in (math.radians(k / 2.0) for k in range(0, 181))]
    plot.curve([(x, y) for x, y in field if x <= 70.0 and y <= 62.0], "s3 thick")
    plot.curve([(-40.0, p_max * rating), (70.0, p_max * rating)], "s2 thick")
    plot.curve([(centre * rating, 0.0), (centre * rating, 62.0)], "s4 thick")
    for row in r["against_excitation"][:-1]:
        plot.marker(v(row["reactive_power"]) / 1e3, v(row["power"]) / 1e3, "secf")
    plot.marker(q_rated * rating, p_max * rating, "inkf")
    plot.label(q_rated * rating, p_max * rating, T("rated point", "额定点"), "start", units(7), -units(7))
    plot.xaxis()
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T(f"stator current: {rating:.0f} kVA", f"定子电流：{rating:.0f} kVA")),
                ("line", "s3", T(f"field current: EMF {v(lim['field_current']['emf']):.2f} pu", f"励磁电流：电动势 {v(lim['field_current']['emf']):.2f} pu")),
                ("line", "s2", T(f"prime mover: {kw(lim['prime_mover']['power'], 0)}", f"原动机：{kw(lim['prime_mover']['power'], 0)}")),
                ("line", "s4", T(f"steady-state stability: {kvar(lim['steady_state_stability']['reactive_power'])}",
                                 f"静态稳定：{kvar(lim['steady_state_stability']['reactive_power'])}")),
                ("dot", "secf", T("the eight excitations of Figure 2", "图 2 的八个励磁值"))])
    fig.note(T("Shaded: where the machine may operate; one scale for both axes. The stator circle lies outside it. The stability line is the limit of this model at a power angle of 90" + DEGREE + "; a real machine keeps a margin from it.",
               "阴影：发电机可以运行的区域；两轴比例相同。定子电流的圆在它之外。稳定线是这个模型在功角 90" + DEGREE + " 处的极限；实际电机要与它保持裕度。"))
    return fig


# ----------------------------------------------------------------------------- three reactances and an inertia constant

def fig_reactances() -> Figure:
    r = result()
    x, inertia = r["reactances"], r["inertia"]
    s = size("small")
    rows = [("subtransient", "s1f", sym("x", "d") + "\u2033", T("fault study: the first cycles", "短路计算：短路后的最初几个周波")),
            ("transient", "s2f", sym("x", "d") + "\u2032", T("stability study: the swing after", "稳定计算：随后的摇摆过程")),
            ("synchronous", "s3f", sym("x", "d"), T("steady-state study: power and voltage", "稳态计算：功率和电压"))]
    pitch, bar = (66.0 if narrow() else 46.0), 13.0
    fig = Figure(s * 1.4 + pitch * 3 + s * 2.4, T("One machine, three reactances: the faster the event, the smaller the reactance that stands for it",
                                                  "一台电机，三个电抗：过程越快，代表电机的电抗越小"),
                 T("The three reactances of the generator set, per unit on its own rating of 60 kVA, with the kind of study each one serves. Assumed data, not a measurement",
                   "发电机组的三个电抗，以它自身的额定容量 60 kVA 为基准的标幺值，以及各自用于哪一类计算。假设数据，不是测量值"),
                 T(f"Three horizontal bars on a scale from 0 to 2 per unit. The subtransient reactance, {v(x['subtransient']['own']):.2f}, serves a fault study. "
                   f"The transient reactance, {v(x['transient']['own']):.2f}, serves a stability study. The synchronous reactance, "
                   f"{v(x['synchronous']['own']):.2f}, serves a steady-state study. On the common base of 100 kVA they are "
                   f"{v(x['subtransient']['common_base']):.3f}, {v(x['transient']['common_base']):.4f} and {v(x['synchronous']['common_base']):.3f} per unit.",
                   f"刻度为 0 到 2 标幺值的三条水平条形。次暂态电抗 {v(x['subtransient']['own']):.2f}，用于短路计算。暂态电抗 {v(x['transient']['own']):.2f}，"
                   f"用于稳定计算。同步电抗 {v(x['synchronous']['own']):.2f}，用于稳态计算。换到 100 kVA 的公共基准，它们分别是 "
                   f"{v(x['subtransient']['common_base']):.3f}、{v(x['transient']['common_base']):.4f} 和 {v(x['synchronous']['common_base']):.3f} 标幺值。"))
    top = s * 1.4
    plot = Plot(fig, 58.0, top, 372.0, pitch * 3, (0.0, 2.0), (0.0, 3.0))
    for value in (0.0, 0.5, 1.0, 1.5, 2.0):
        fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
    plot.xticks([0.0, 0.5, 1.0, 1.5, 2.0], ["0", "0.5", "1", "1.5", unit("2", "pu")])
    plot.xaxis()
    for k, (key, cls, name, study) in enumerate(rows):
        y = top + k * pitch
        own = v(x[key]["own"])
        if narrow():
            fig.text(plot.x + units(4), y + s * 1.1, f"{name} = {own:.2f} pu", "s", raw=True)
            fig.text(plot.x + units(4), y + s * 2.35, study, "s secf")
        else:
            fig.text(plot.x + units(4), y + pitch * 0.36, f"{name} = {own:.2f} pu", "s", raw=True)
            fig.text(plot.x + units(4) + 74.0, y + pitch * 0.36, study, "s secf")
        fig.add(f'<rect x="{plot.px(0.0):.2f}" y="{y + pitch - bar - 5.0:.2f}" width="{plot.px(own) - plot.px(0.0):.2f}" height="{bar:.2f}" class="{cls}" style="stroke:none"/>')
    fig.cursor = s * 1.6
    fig.note(T(f"On the common base of 100 kVA: {v(x['subtransient']['common_base']):.3f}, {v(x['transient']['common_base']):.4f} and "
               f"{v(x['synchronous']['common_base']):.3f} pu. Inertia constant {v(inertia['constant']):.1f} s: the rotating masses hold "
               f"{v(inertia['kinetic_energy']) / 1e3:.0f} kJ at rated speed.",
               f"换到 100 kVA 的公共基准：{v(x['subtransient']['common_base']):.3f}、{v(x['transient']['common_base']):.4f} 和 "
               f"{v(x['synchronous']['common_base']):.3f} pu。惯性常数 {v(inertia['constant']):.1f} s：额定转速下旋转质量储存 "
               f"{v(inertia['kinetic_energy']) / 1e3:.0f} kJ 动能。"))
    return fig


FIGURES = {
    "ps04-circuit": fig_circuit,
    "ps04-phasor": fig_phasor,
    "ps04-power-angle": fig_power_angle,
    "ps04-limits": fig_limits,
    "ps04-reactances": fig_reactances,
}

INTERACTIVE = {
    "ps04-phasor": {
        "parameter": {"id": "emf", "kind": "range", "label": lambda: T("EMF of the generator set (its excitation)", "发电机组的电动势（励磁）")},
        "steps": lab.emf_steps(), "default": lab.rated_emf(),
        "frame": fig_phasor, "describe": excitation_step,
    },
}
