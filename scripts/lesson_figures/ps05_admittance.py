"""Figures of the lesson "The power-flow problem and the bus admittance matrix" (Power Systems, lesson 5), drawn from
labs/power-systems/ps_admittance.py. The course network is an assumed design that describes no real site; every figure
is a calculation on it, none is a measurement. The network and the single branch are drawn with the schematic kit; a
matrix is drawn as numbers in a grid."""
from __future__ import annotations

import functools
import math

import ps_admittance as lab
import ps_network
from figure_tools import MINUS, Figure, Plot, Schematic, T, both, narrow, size, sym, unit, units, v

OUT = "assets/power-systems/network-analysis"
PREFIX = "ps05-"
DEFAULT_ROUND = 2            # the round the worked example reaches by hand
BRANCH_CLASS = {"1-2": "s1", "2-3": "s2", "2-4": "s3"}
# The colours of the buses are those of the next lesson: bus 1 blue, bus 2 orange, bus 3 green, bus 4 violet.
BUS_CLASS = {2: "s2", 3: "s3", 4: "s4"}


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


def bus(k: int) -> str:
    return T(f"bus {k}", f"母线 {k}")


def z(row: dict) -> complex:
    return complex(row["re"], row["im"])


def real(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}".replace("-", MINUS)


def imag(value: float, digits: int = 2, lead: bool = False) -> str:
    """The imaginary part as it stands after a real part: '+ j2.94' or, with a real minus sign, the negative."""
    sign = (MINUS if value < 0 else "+") if not lead else (MINUS if value < 0 else "")
    return f"{sign}{' ' if not lead else ''}j{abs(value):.{digits}f}"


def ctext(value: complex, digits: int = 2) -> str:
    return f"{real(value.real, digits)} {imag(value.imag, digits)}"


def pu(value: float, digits: int = 4) -> str:
    return f"{value:.{digits}f} pu".replace("-", MINUS)


def branch_name(key: str) -> str:
    return {"1-2": T("transformer T1", "变压器 T1"), "2-3": T("cable A", "电缆 A"), "2-4": T("cable B", "电缆 B")}[key]


def branch_symbol(key: str) -> str:
    return sym("y", {"1-2": "T", "2-3": "A", "2-4": "B"}[key])


def stamps(i: int, j: int) -> list[str]:
    """The branches that put something into the entry (i, j) of the matrix, as their colour classes (buses from 1)."""
    out = []
    for key, cls in BRANCH_CLASS.items():
        m, n = (int(part) for part in key.split("-"))
        if (i, j) in ((m, m), (n, n), (m, n), (n, m)):
            out.append(cls)
    return out


def number_grid(fig: Figure, top: float, x0: float, cell_w: float, names: list[str], entries: list[list[complex]],
                marks, digits: int = 2) -> float:
    """A matrix as numbers in a grid: the real part above the imaginary part in each cell, a zero in secondary ink, a
    tinted cell where the entry is not zero and a small square for every branch that contributes. Returns the bottom."""
    s = size("small")
    line = s * 1.3
    cell_h = 2 * line + s * 1.0 + 6.0
    head = s * 1.7
    for j, name in enumerate(names):
        fig.text(x0 + (j + 0.5) * cell_w, top + s * 1.1, name, "s secf num", "middle")
    for i, row in enumerate(entries):
        y = top + head + i * cell_h
        fig.text(x0 - units(6), y + cell_h / 2 + s * 0.35, names[i], "s secf num", "end")
        for j, entry in enumerate(row):
            x = x0 + j * cell_w
            if entry == 0:
                fig.text(x + cell_w / 2, y + cell_h / 2 + s * 0.35, "0", "s secf num", "middle")
                continue
            fig.rect(x + 2.0, y + 2.0, cell_w - 4.0, cell_h - 4.0, "accent" if i == j else "neutral f", units(3))
            side = s * 0.5
            for k, cls in enumerate(marks(i, j)):
                fig.fill_rect(x + 5.0 + k * (side + units(2)), y + 5.0, side, side, cls + "f", units(1))
            fig.text(x + cell_w / 2, y + 2.0 + s * 0.45 + line, real(entry.real, digits), "s num", "middle")
            fig.text(x + cell_w / 2, y + 2.0 + s * 0.45 + 2 * line, imag(entry.imag, digits), "s num", "middle")
    bottom = top + head + len(entries) * cell_h
    fig.see(bottom)
    return bottom


# ----------------------------------------------------------------------------- key picture: the network and its matrix

def fig_matrix() -> Figure:
    r = result()
    y = {key: z(row["admittance"]) for key, row in r["branches"].items()}
    matrix = [[z(entry) for entry in row] for row in r["matrix"]]
    fig = Figure(520, T("Three branches fill ten of the sixteen places of the matrix; where no branch joins two buses the entry is zero",
                        "三条支路填满矩阵十六个位置中的十个；两条母线之间没有支路，对应的元素就是零"),
                 T("Above: the course network with the admittance of each branch. Below: its bus admittance matrix, real part over imaginary part; "
                   "row and column are bus numbers. Per unit on 100 kVA, calculated from assumed data, not a measurement",
                   "上：课程网络，标出每条支路的导纳。下：它的节点导纳矩阵，每格上面是实部，下面是虚部；行和列是母线编号。"
                   "以 100 kVA 为基准的标幺值，由假设数据计算，不是测量值"),
                 T(f"Above, a network from top to bottom: the grid and bus 1, the slack bus, joined through the transformer T1 with an admittance of "
                   f"{ctext(y['1-2'])} per unit to bus 2; from bus 2 cable A with {ctext(y['2-3'])} leads to bus 3 and the load, and cable B with "
                   f"{ctext(y['2-4'])} leads to bus 4 and the converter. Below, a grid of four rows and four columns of complex numbers. The "
                   f"diagonal holds the sum of the admittances at each bus, {ctext(matrix[1][1])} at bus 2. Off the diagonal stands the negative "
                   f"admittance of the branch between the two buses. The six places between buses that no branch joins hold zero. A small "
                   f"coloured square in each cell names the branch it comes from.",
                   f"上图是自上而下的网络：电网和母线 1（平衡节点）经导纳为 {ctext(y['1-2'])} 标幺值的变压器 T1 接到母线 2；从母线 2 出发，"
                   f"导纳为 {ctext(y['2-3'])} 的电缆 A 通向母线 3 和负载，导纳为 {ctext(y['2-4'])} 的电缆 B 通向母线 4 和变换器。"
                   f"下图是四行四列复数组成的方格。对角线上是每条母线所接导纳之和，母线 2 处为 {ctext(matrix[1][1])}。"
                   f"非对角线上是两条母线之间支路导纳的负值。没有支路相连的六个位置是零。每格里的小色块标出它来自哪条支路。"))
    sch = Schematic(fig, y=24)
    sch.part("grid", (10, 3), "down", label=T("grid", "电网"), side="left")
    bus1 = sch.bus((7, 3), 6, label=bus(1), value=T("slack", "平衡节点"))
    t1 = sch.part("impedance", (10, 6), label=branch_symbol("1-2"), value=ctext(y["1-2"]), cls="s1")
    bus2 = sch.bus((4, 9), 16, label=bus(2))
    za = sch.part("impedance", (8, 12), label=branch_symbol("2-3"), value=ctext(y["2-3"]), cls="s2")
    bus3 = sch.bus((6, 15), 4, label=bus(3), side="left")
    sch.part("load", bus3.point(2), label=T("load", "负载"))
    zb = sch.part("impedance", (16, 12), label=branch_symbol("2-4"), value=ctext(y["2-4"]), cls="s3")
    bus4 = sch.bus((14, 15), 4, label=bus(4))
    conv = sch.part("converter", (16, 18), inside=("~", "="), open_pins=("b",), label=T("converter", "变换器"))
    sch.wire(bus1.point(3), t1.pin("a"))
    sch.wire(t1.pin("b"), bus2.point(6))
    sch.wire(bus2.point(4), za.pin("a"))
    sch.wire(za.pin("b"), bus3.point(2))
    sch.wire(bus2.point(12), zb.pin("a"))
    sch.wire(zb.pin("b"), bus4.point(2))
    sch.wire(bus4.point(2), conv.pin("a"))
    sch.draw()
    top = fig.bottom + size("small") * 1.2
    number_grid(fig, top, 26.0, 102.0, ["1", "2", "3", "4"], matrix, lambda i, j: stamps(i + 1, j + 1))
    fig.cursor = size("small") * 0.5
    fig.legend([("box", cls + "f", T(f"from {branch_name(key)}", f"来自{branch_name(key)}")) for key, cls in BRANCH_CLASS.items()])
    fig.note(T(f"{r['non_zero_entries']} of 16 entries are not zero. Each row adds up to zero, because no branch of this model leads to earth. "
               f"An assumed network that describes no real site.",
               f"16 个元素中有 {r['non_zero_entries']} 个不为零。每一行之和为零，因为这个模型里没有接地的支路。这是一个假设的网络，不代表任何实际场站。"))
    return fig


# ----------------------------------------------------------------------------- one branch, four entries

def fig_branch() -> Figure:
    r = result()
    ya = z(r["branches"]["2-3"]["admittance"])
    s = size("small")
    fig = Figure(470, T("One branch writes into four places: plus its admittance twice on the diagonal, minus its admittance twice beside it",
                        "一条支路写入四个位置：对角线上两次加上它的导纳，对角线旁两次减去它的导纳"),
                 T("Above: cable A between bus 2 and bus 3 and what it adds to the rows and columns 2 and 3, per unit on 100 kVA. Below: the places "
                   "each branch writes into, and all three together. Calculated from assumed data, not a measurement",
                   "上：母线 2 与母线 3 之间的电缆 A，以及它加到第 2、3 行和第 2、3 列的量，以 100 kVA 为基准的标幺值。下：每条支路写入的位置，"
                   "以及三条支路合在一起。由假设数据计算，不是测量值"),
                 T(f"Above, a branch with the admittance {ctext(ya)} per unit between the bar of bus 2 above and the bar of bus 3 below, with an arrow for the current "
                   f"that flows from bus 2 to bus 3. Beside its two buses stands a grid of two rows and two columns: {ctext(ya)} on the "
                   f"diagonal and {ctext(-ya)} off it. Below, four small grids of four by four squares. The first three show in colour the "
                   f"four places that the transformer, cable A and cable B each write into; the fourth shows all of them together: "
                   f"{r['non_zero_entries']} filled squares, six empty.",
                   f"上图是上方的母线 2 与下方的母线 3 之间导纳为 {ctext(ya)} 标幺值的一条支路，箭头表示从母线 2 流向母线 3 的电流。"
                   f"旁边是两行两列的方格：对角线上是 {ctext(ya)}，非对角线上是 {ctext(-ya)}。下图是四个四乘四的小方格图。"
                   f"前三个用颜色标出变压器、电缆 A 和电缆 B 各自写入的四个位置；第四个把它们合在一起：{r['non_zero_entries']} 个填色的方格，六个空格。"))
    sch = Schematic(fig, y=24)
    bus2 = sch.bus((0, 0), 6, label=bus(2))
    za = sch.part("impedance", (3, 3), label=branch_symbol("2-3"), value=ctext(ya), cls="s2")
    bus3 = sch.bus((0, 6), 6, label=bus(3))
    sch.wire(bus2.point(3), za.pin("a"))
    sch.wire(za.pin("b"), bus3.point(3))
    sch.arrow((1.5, 1.5), (1.5, 4.5), sym("I"), "s2", side="left")
    sch.draw()
    top = fig.bottom + s * 1.0
    cell_w = 150.0 if narrow() else 120.0
    bottom = number_grid(fig, top, (440.0 - 2 * cell_w) / 2 + 8.0, cell_w, ["2", "3"], [[ya, -ya], [-ya, ya]], lambda i, j: ["s2"])
    # ---- the pattern of each branch and of the sum
    cell = 15.0
    side = 4 * cell
    pitch = (440.0 - 12.0 - side) / 3.0
    grid_top = bottom + s * 2.0
    patterns = [(key, [BRANCH_CLASS[key]]) for key in BRANCH_CLASS] + [("sum", list(BRANCH_CLASS.values()))]
    for k, (key, classes) in enumerate(patterns):
        x0 = 6.0 + k * pitch
        for i in range(4):
            for j in range(4):
                here = [cls for cls in stamps(i + 1, j + 1) if cls in classes]
                x, y = x0 + j * cell, grid_top + i * cell
                fig.rect(x + 1.0, y + 1.0, cell - 2.0, cell - 2.0, "neutral f", units(1.5))
                if here and key != "sum":
                    fig.fill_rect(x + 1.0, y + 1.0, cell - 2.0, cell - 2.0, here[0] + "f", units(1.5))
                elif here:
                    fig.fill_rect(x + 1.0, y + 1.0, cell - 2.0, cell - 2.0, "inkf", units(1.5))
        if k < 3:
            fig.text(x0 + side + (pitch - side) / 2, grid_top + side / 2 + size("text") * 0.35, "+" if k < 2 else "=", "", "middle")
        name = branch_name(key) if key != "sum" else T(f"{r['non_zero_entries']} of 16", f"16 个中的 {r['non_zero_entries']} 个")
        if key == "sum":
            fig.text(x0 + side, grid_top + side + s * 1.3, name, "s num", "end")
        else:
            fig.text(x0 + side / 2, grid_top + side + s * 1.3, name if not narrow() else name.split(" ")[-1].replace("变压器", ""), "s", "middle")
    fig.see(grid_top + side + s * 1.7)
    fig.cursor = s * 0.5
    fig.note(T("The current from bus 2 to bus 3 is the admittance times the difference of the two voltages. It leaves bus 2 and enters bus 3, "
               "which gives the four signs. In the small grids rows and columns are buses 1 to 4; under the first three stands the branch.",
               "从母线 2 流向母线 3 的电流等于导纳乘以两个电压之差。它离开母线 2、进入母线 3，四个符号由此而来。小方格图的行和列是母线 1 到 4；"
               "前三个下面写的是支路。"))
    return fig


# ----------------------------------------------------------------------------- what is given at each bus

def given_value(r: dict, case: str, bus_number: int, name: str) -> str:
    """The number that is given at a bus for one of the four quantities, as the figure prints it."""
    if name == "V":
        return "1"
    if name == "angle":
        return "0°"
    power = {2: complex(v(r["generator_on"]["power"]) / lab.nd.S_BASE, 0.0) if case == "generator_on" else 0j,
             3: -z(r["inputs"]["load"]), 4: z(r["inputs"]["converter"])}[bus_number]
    value = power.real if name == "P" else power.imag
    return "0" if value == 0 else f"{value:.3f}".rstrip("0").rstrip(".").replace("-", MINUS)


def fig_bus_types() -> Figure:
    r = result()
    types = r["bus_types"]
    s, st = size("small"), size("text")
    row_h = s * 2.0
    panel_h = s * 1.6 + s * 1.8 + 4 * row_h + st * 1.6
    fig = Figure(2 * panel_h + s * 7.0, T("Every bus has four quantities and two of them are given; the kind of bus says which two",
                                          "每条母线有四个量，其中两个是给定的；母线的类型决定是哪两个"),
                 T("Active power P and reactive power Q injected (per unit on 100 kVA), voltage magnitude (per unit) and angle at each bus of the "
                   "course network: a number where the quantity is given, a ring where the equations must find it, a dash where it follows "
                   "afterwards. Assumed data, not a measurement",
                   "课程网络各母线的注入有功功率 P、无功功率 Q（以 100 kVA 为基准的标幺值）、电压幅值（标幺值）和相角：给定的量写出数值，"
                   "要由方程求出的量画圆圈，事后才得到的量画短横。假设数据，不是测量值"),
                 T(f"Two tables of four rows, one for each bus, and four columns: active power, reactive power, voltage magnitude and angle. In the "
                   f"base case bus 1 is the slack bus with voltage 1 and angle 0 given; buses 2, 3 and 4 are PQ buses with both powers given, "
                   f"which leaves {types['base_case']['unknowns']} rings for {types['base_case']['equations']} equations. With the generator "
                   f"set on, bus 2 becomes a PV bus with its active power and its voltage magnitude given: {types['generator_on']['unknowns']} "
                   f"rings for {types['generator_on']['equations']} equations.",
                   f"两张表，各四行（每条母线一行）、四列：有功功率、无功功率、电压幅值和相角。基本工况下母线 1 是平衡节点，给定电压 1 和相角 0；"
                   f"母线 2、3、4 是 PQ 节点，两个功率都给定，剩下 {types['base_case']['unknowns']} 个圆圈，对应 {types['base_case']['equations']} 个方程。"
                   f"发电机组投入后，母线 2 变成 PV 节点，给定有功功率和电压幅值：{types['generator_on']['unknowns']} 个圆圈，"
                   f"对应 {types['generator_on']['equations']} 个方程。"))
    kind_name = {"slack": T("slack", "平衡"), "PV": "PV", "PQ": "PQ"}
    first = 150.0 if narrow() else 170.0
    col_w = (440.0 - first - 6.0) / 4.0
    columns = [("P", sym("P")), ("Q", sym("Q")), ("V", "|" + sym("V") + "|"), ("angle", sym("θ"))]
    y = 0.0
    for case, title in (("base_case", T("Base case: generator set off", "基本工况：发电机组断开")),
                        ("generator_on", T("Generator set on, holding bus 2", "发电机组投入，维持母线 2 的电压"))):
        y += s * (1.6 if case == "base_case" else 2.6)
        fig.text(6.0, y, title, "s")
        y += s * 1.8
        for k, (_, head) in enumerate(columns):
            fig.text(first + (k + 0.5) * col_w, y, head, "s secf", "middle", raw=True)
        fig.line(6.0, y + s * 0.5, 434.0, y + s * 0.5, "zero thin")
        for number in (1, 2, 3, 4):
            row = types[case]["buses"][str(number)]
            y += row_h
            changed = case == "generator_on" and number == 2
            if changed:
                fig.rect(3.0, y - row_h * 0.72, 434.0, row_h * 0.98, "accent", units(3))
            fig.text(6.0, y, f"{bus(number)} · {kind_name[row['type']]}", "s")
            for k, (name, _) in enumerate(columns):
                x = first + (k + 0.5) * col_w
                mid = y - s * 0.35
                if name in row["given"]:
                    fig.text(x, y, given_value(r, case, number, name), "s num", "middle")
                elif name in ("V", "angle"):
                    fig.circle(x, mid, units(4.5), "s2")
                else:
                    fig.line(x - units(6), mid, x + units(6), mid, "sec")
        y += st * 1.6
        count = types[case]
        fig.text(6.0, y, T(f"rings: {count['unknowns']} · powers given at buses 2 to 4: {count['equations']}",
                           f"圆圈：{count['unknowns']} 个 · 母线 2 到 4 给定的功率：{count['equations']} 个"), "num")
    # ---- what the marks mean
    y += s * 2.4
    mid = y - s * 0.35
    fig.circle(6.0 + units(5), mid, units(4.5), "s2")
    fig.text(6.0 + units(14), y, T("unknown of the equations", "方程的未知量"), "s")
    x = 230.0 if not narrow() else 6.0
    if narrow():
        y += s * 1.6
        mid = y - s * 0.35
    fig.line(x, mid, x + units(12), mid, "sec")
    fig.text(x + units(18), y, T("follows once the voltages are known", "电压求出后才得到"), "s")
    fig.see(y + s * 0.4)
    fig.cursor = s * 0.1
    fig.note(T("Powers are injected powers: a load is negative. The load at bus 3 and the converter at bus 4 are those of the assumed design.",
               "功率指注入功率：负载为负。母线 3 的负载和母线 4 的变换器取自假设的课程设计。"))
    return fig


# ----------------------------------------------------------------------------- the power balance is not linear

def fig_balance() -> Figure:
    r = result()
    nl = r["not_linear"]
    power = z(r["inputs"]["load"])
    solved = r["solution"]["voltage"]["3"]["abs"]
    s = size("small")
    fig = Figure(250, T("A load of constant power draws more current as its voltage falls: the current is not proportional to the voltage",
                        "恒功率负载在电压下降时取用更大的电流：电流与电压不成正比"),
                 T("Current of the load at bus 3 against the magnitude of its voltage, both per unit on 100 kVA: the load of constant power of the "
                   "design, and for comparison an impedance that draws the same current at 1 pu. A calculation on assumed data, not a measurement",
                   "母线 3 负载的电流随其电压幅值的变化，均为以 100 kVA 为基准的标幺值：课程设计中的恒功率负载，以及作为对照、在 1 pu 下取用相同电流的阻抗。"
                   "基于假设数据的计算结果，不是测量值"),
                 T(f"A plot of current against voltage from 0.85 to 1.05 per unit. The curve of the constant-power load falls from left to right: "
                   f"{lab.load_current(0.85, power):.3f} per unit of current at 0.85, {v(nl['current_at_nominal']):.3f} at 1. A dashed straight "
                   f"line for a constant impedance rises through the same point at 1. A dot on the curve marks the solution of the power flow: "
                   f"{solved:.3f} per unit of voltage and {v(nl['current_at_solution']):.3f} per unit of current.",
                   f"电流对电压的曲线图，电压从 0.85 到 1.05 标幺值。恒功率负载的曲线自左向右下降：0.85 处电流为 {lab.load_current(0.85, power):.3f} 标幺值，"
                   f"1 处为 {v(nl['current_at_nominal']):.3f}。表示恒阻抗的虚直线向上穿过 1 处的同一点。曲线上的圆点标出潮流的解："
                   f"电压 {solved:.3f} 标幺值，电流 {v(nl['current_at_solution']):.3f} 标幺值。"))
    plot = Plot(fig, 44, s * 1.2, 380, 190, (0.85, 1.05), (0.36, 0.54))
    plot.grid([0.40, 0.45, 0.50], ["0.40", "0.45", unit("0.50", "pu")], zero=False)
    plot.xticks([0.85, 0.90, 0.95, 1.00, 1.05], ["0.85", "0.90", "0.95", "1.00", unit("1.05", "pu")])
    xs = [0.85 + 0.005 * k for k in range(41)]
    nominal = v(nl["current_at_nominal"])
    plot.curve([(x, nominal * x) for x in xs], "sec dash")
    plot.curve([(x, lab.load_current(x, power)) for x in xs], "s1 thick")
    plot.marker(1.0, nominal, "inkf")
    plot.marker(solved, v(nl["current_at_solution"]), "s1f")
    plot.xaxis()
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T("constant power: current = power / voltage", "恒功率：电流 = 功率 / 电压")),
                ("dash", "sec", T("constant impedance: current proportional to voltage", "恒阻抗：电流与电压成正比")),
                ("dot", "s1f", T(f"solution of the power flow: {solved:.3f} pu, {v(nl['current_at_solution']):.3f} pu", f"潮流的解：{solved:.3f} pu，{v(nl['current_at_solution']):.3f} pu")),
                ("dot", "inkf", T(f"at 1 pu: {nominal:.3f} pu", f"1 pu 处：{nominal:.3f} pu"))])
    fig.note(T(f"Horizontal: voltage magnitude at bus 3. Vertical: magnitude of the load current. The load is {abs(power):.3f} pu of apparent power "
               f"({power.real:.1f} pu at power factor {power.real / abs(power):.1f}).",
               f"横轴：母线 3 的电压幅值。纵轴：负载电流的幅值。负载的视在功率为 {abs(power):.3f} pu（{power.real:.1f} pu，功率因数 {power.real / abs(power):.1f}）。"))
    return fig


# ----------------------------------------------------------------------------- rounds of substitution (interactive)

@functools.lru_cache(maxsize=None)
def round_row(k: int) -> dict:
    return next(row for row in result()["rounds"] if row["round"] == k)


def tolerance() -> str:
    """The stopping rule of the shared solver, as a power of ten."""
    exponent = round(math.log10(ps_network.TOLERANCE))
    return "10" + f"{exponent}".replace("-", "⁻").translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹"))


def rounds_name(k: int) -> str:
    return T(f"{k} round" + ("" if k == 1 else "s"), f"{k} 轮")


def round_readouts(k: int) -> list[tuple[tuple[str, str], str]]:
    row = round_row(k)
    return [(("Voltage of bus 3", "母线 3 的电压"), pu(row["voltage"]["3"]["abs"])),
            (("Largest distance to the solution", "到解的最大距离"), pu(v(row["largest_distance"]))),
            (("Largest power mismatch", "最大功率不平衡量"), pu(v(row["largest_mismatch"])))]


def fig_rounds(k: int | None = None) -> Figure:
    k = DEFAULT_ROUND if k is None else k
    r, row = result(), round_row(k)
    rows = r["rounds"]
    final = {number: r["solution"]["voltage"][str(number)]["abs"] for number in (2, 3, 4)}
    st, s = size("text"), size("small")
    upper_h, lower_h = 120.0, 84.0
    upper_top = s * 1.4
    lower_top = upper_top + upper_h + s * 2.6
    height = lower_top + lower_h + s * 2.4 + st * 1.5 * 3 + 6.0
    values = round_readouts(k)
    last = rows[-1]
    fig = Figure(height, T("Round after round the voltages settle; after the first, each round removes about a third of the distance left",
                           "电压一轮一轮地稳定下来：第一轮之后，每轮去掉剩余距离的约三分之一"),
                 T("Above: voltage magnitude of buses 2, 3 and 4 in per unit after each round of substitution, thick up to the round shown; dashed: the "
                   "solution. Below: the largest distance of a bus voltage to its solution, per unit, logarithmic. Calculated from assumed data, not measured",
                   "上：每一轮代入之后母线 2、3、4 的电压幅值（标幺值），到所示的那一轮为止画粗线；虚线是解。下：各母线电压到解的最大距离（标幺值），对数刻度。"
                   "由假设数据计算，不是测量值"),
                 T(f"Two plots against the number of rounds from 0 to 10, drawn for {rounds_name(k)}. Above, three curves start at 1 per unit and "
                   f"approach dashed lines at {final[2]:.3f} for bus 2, {final[3]:.3f} for bus 3 and {final[4]:.3f} for bus 4; bus 3 moves furthest and bus 4 rises in the first round before it falls. "
                   f"Below, on a logarithmic scale, the largest distance to the solution falls from {v(rows[0]['largest_distance']):.4f} per unit at "
                   f"the start to {v(last['largest_distance']):.4f} after ten rounds. After {rounds_name(k)} bus 3 stands at {values[0][1]}, the "
                   f"distance is {values[1][1]} and the largest power mismatch is {values[2][1]}.",
                   f"两幅以轮数（0 到 10）为横轴的图，所示为 {rounds_name(k)} 之后。上图三条曲线从 1 标幺值出发，分别趋近虚线：母线 2 为 {final[2]:.3f}，"
                   f"母线 3 为 {final[3]:.3f}，母线 4 为 {final[4]:.3f}；母线 3 变化最大，母线 4 在第一轮先升后降。下图为对数刻度，到解的最大距离从开始时的 "
                   f"{v(rows[0]['largest_distance']):.4f} 标幺值降到十轮后的 {v(last['largest_distance']):.4f}。{rounds_name(k)} 之后母线 3 的电压为 {values[0][1]}，"
                   f"距离为 {values[1][1]}，最大功率不平衡量为 {values[2][1]}。"), fixed=True)
    span = (0.0, 10.4)
    upper = Plot(fig, 44, upper_top, 380, upper_h, span, (0.94, 1.01))
    upper.grid([0.95, 1.0], ["0.95", unit("1.00", "pu")], zero=False)
    for number, cls in BUS_CLASS.items():
        fig.line(upper.x, upper.py(final[number]), upper.x + upper.w, upper.py(final[number]), "sec thin dash")
    for number, cls in BUS_CLASS.items():
        points = [(item["round"], item["voltage"][str(number)]["abs"]) for item in rows]
        upper.curve(points, cls + " thin")
        if k:
            upper.curve(points[:k + 1], cls + " thick")
        for x, y in points[:k + 1]:
            fig.disc(upper.px(x), upper.py(y), units(2.2), cls + "f")
        upper.marker(k, points[k][1], cls + "f")
    upper.xaxis()
    lower = Plot(fig, 44, lower_top, 380, lower_h, span, (-3.5, -1.0))
    lower.grid([-3.0, -2.0, -1.0], ["0.001", "0.01", unit("0.1", "pu")], zero=False)
    lower.xticks([0, 2, 4, 6, 8, 10], ["0", "2", "4", "6", "8", "10"])
    distance = [(item["round"], math.log10(v(item["largest_distance"]))) for item in rows]
    lower.curve(distance, "ink thin")
    if k:
        lower.curve(distance[:k + 1], "ink thick")
    for x, y in distance[:k + 1]:
        fig.disc(lower.px(x), lower.py(y), units(2.2), "inkf")
    lower.marker(k, distance[k][1], "inkf")
    lower.xaxis()
    lines = [T(f"after {rounds_name(k)}: bus 3 at {values[0][1]}", f"{rounds_name(k)}之后：母线 3 为 {values[0][1]}"),
             T(f"largest distance to the solution: {values[1][1]}", f"到解的最大距离：{values[1][1]}"),
             T(f"largest power mismatch: {values[2][1]}", f"最大功率不平衡量：{values[2][1]}")]
    y = lower_top + lower_h + s * 2.4
    for line in lines:
        y += st * 1.5
        fig.text(6.0, y - st * 0.4, line, "num")
    fig.see(height - units(6))
    fig.cursor = s * 0.3
    fig.legend([("line", BUS_CLASS[2], bus(2)), ("line", BUS_CLASS[3], bus(3)), ("line", BUS_CLASS[4], bus(4)), ("dash", "sec", T("solution", "解")),
                ("line", "ink", T("largest distance to the solution", "到解的最大距离"))])
    fig.note(T(f"Horizontal: rounds of substitution, the buses taken in the order 2, 3, 4; round 0 is the start, every voltage at 1 pu. The lab needs "
               f"{r['solution']['rounds_needed']} rounds until two successive rounds agree to within {tolerance()} pu.",
               f"横轴：代入的轮数，各母线按 2、3、4 的顺序计算；第 0 轮是起点，各电压均为 1 pu。实验脚本需要 {r['solution']['rounds_needed']} 轮，前后两轮才相差不到 {tolerance()} pu。"))
    return fig


def rounds_step(k: int) -> dict:
    row = round_row(k)
    values = round_readouts(k)
    return {
        "number": k,
        "value": both(lambda: rounds_name(k)),
        "alt": both(lambda: T(f"After {rounds_name(k)} of substitution: bus 2 at {pu(row['voltage']['2']['abs'])}, bus 3 at {values[0][1]}, bus 4 at "
                              f"{pu(row['voltage']['4']['abs'])}. The largest distance of a bus voltage to its solution is {values[1][1]}, the largest "
                              f"power mismatch {values[2][1]}.",
                              f"代入 {rounds_name(k)}之后：母线 2 为 {pu(row['voltage']['2']['abs'])}，母线 3 为 {values[0][1]}，母线 4 为 "
                              f"{pu(row['voltage']['4']['abs'])}。各母线电压到解的最大距离为 {values[1][1]}，最大功率不平衡量为 {values[2][1]}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: value)} for label, value in values],
    }


FIGURES = {
    "ps05-matrix": fig_matrix,
    "ps05-branch": fig_branch,
    "ps05-bus-types": fig_bus_types,
    "ps05-balance": fig_balance,
    "ps05-rounds": fig_rounds,
}

INTERACTIVE = {
    "ps05-rounds": {
        "parameter": {"id": "rounds", "kind": "range", "label": lambda: T("Rounds of substitution", "代入的轮数")},
        "steps": lab.ROUNDS, "default": DEFAULT_ROUND,
        "frame": fig_rounds, "describe": rounds_step,
    },
}
