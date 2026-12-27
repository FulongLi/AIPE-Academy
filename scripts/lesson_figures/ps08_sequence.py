"""Figures of the lesson "Symmetrical components: three balanced sets for one unbalanced one" (Power Systems,
lesson 8), drawn from labs/power-systems/ps_sequence.py. The course network is an assumed design that describes no
real site; every figure is a calculation on it, none is a measurement. The phasor pictures are drawn with the phasor
kit, the circuits with the schematic kit."""
from __future__ import annotations

import functools

import ps_sequence as lab
from figure_tools import Figure, PhasorDiagram, Schematic, T, both, narrow, num, size, sym, units, v

OUT = "assets/power-systems/network-analysis"
PREFIX = "ps08-"
PHASES = ("a", "b", "c")
COLOURS = ("s1", "s2", "s3")              # phase a blue, b orange, c green
INDEX = {"zero": "0", "positive": "1", "negative": "2"}
DEFAULT_STEP = 0.5                         # the frame the lesson shows: an unbalanced set in which every arrow can be seen
MAGNIFIED = 3                              # in the interactive figure the negative and zero sets are drawn this many times larger


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


def c(quantity: dict) -> complex:
    return complex(quantity["re"], quantity["im"])


def amps(value: float, digits: int = 1) -> str:
    return num(value, digits, "A")


def z_text(z: dict, digits: int = 4) -> str:
    """r + jx as the lesson prints it: the resistance with two decimals, the reactance with `digits`."""
    return f"{v(z['r']):.2f} + j{v(z['x']):.{digits}f}" if v(z["r"]) else f"j{v(z['x']):.3f}"


def phase_legend() -> list:
    return [("line", colour, T(f"phase {name}", f"{name} 相")) for name, colour in zip(PHASES, COLOURS)]


# ----------------------------------------------------------------------------- one set and its three sequence sets, in four panels

def layout(kind: str) -> dict:
    """Where the four panels stand and at which scale (canvas units for one ampere) each is drawn, by edition.

    `kind` "example": the single-phase load, all four panels at one scale. `kind` "sweep": the frames of the
    interactive figure, the negative and the zero set MAGNIFIED times larger than the other two, held in every frame."""
    if kind == "example":
        s = 2.0 if narrow() else 1.6
        scale = dict.fromkeys(("set", "positive", "negative", "zero"), s)
        if narrow():
            boxes = {"set": (2.0, 206.0, 14.0), "positive": (212.0, 226.0, 316.0), "negative": (2.0, 206.0, 96.0), "zero": (212.0, 226.0, 262.0)}
            return {"scale": scale, "boxes": boxes, "h": (104.0, 104.0), "dy": 27.0}
        boxes = {"set": (4.0, 212.0, 40.0), "positive": (224.0, 212.0, 320.0), "negative": (4.0, 212.0, 100.0), "zero": (224.0, 212.0, 290.0)}
        return {"scale": scale, "boxes": boxes, "h": (84.0, 84.0), "dy": 14.0}
    s = 1.14 if narrow() else 0.8
    scale = {"set": s, "positive": s, "negative": MAGNIFIED * s, "zero": MAGNIFIED * s}
    if narrow():
        boxes = {"set": (1.0, 241.0, 60.0), "positive": (244.0, 195.0, 318.0), "negative": (1.0, 172.0, 87.0), "zero": (176.0, 263.0, 307.5)}
        return {"scale": scale, "boxes": boxes, "h": (182.0, 140.0), "dy": 27.0}
    boxes = {"set": (4.0, 212.0, 62.0), "positive": (224.0, 212.0, 314.0), "negative": (4.0, 212.0, 110.0), "zero": (224.0, 212.0, 330.0)}
    return {"scale": scale, "boxes": boxes, "h": (132.0, 104.0), "dy": 14.0}


def sets_height(kind: str) -> float:
    plan = layout(kind)
    return sum(plan["h"]) + 4 * size("text") * 1.35 + units(14.0) + size("text") * 1.9


def draw_sets(fig: Figure, row: dict, kind: str) -> None:
    """Four panels: the set as given, then its positive-, negative- and zero-sequence set; under them the unbalance."""
    plan = layout(kind)
    lh = size("text") * 1.35
    phasors = [c(x) for x in row["set"]]
    largest = max(abs(x) for x in phasors)
    seen = lambda x: abs(x) > 1e-9 * largest
    names = {"set": T("line currents a, b, c", "线电流 a、b、c"), "positive": T("positive sequence", "正序"),
             "negative": T("negative sequence", "负序"), "zero": T("zero sequence", "零序")}
    values = {"set": " / ".join(f"{abs(x):.1f}" for x in phasors) + " A",
              **{key: amps(row["sequence"][key]["abs"]) for key in ("positive", "negative", "zero")}}
    tops = {"set": 0.0, "positive": 0.0, "negative": plan["h"][0] + 2 * lh + units(8.0), "zero": plan["h"][0] + 2 * lh + units(8.0)}
    for key in ("set", "positive", "negative", "zero"):
        x, w, ox = plan["boxes"][key]
        top, h = tops[key], plan["h"][0 if key in ("set", "positive") else 1]
        fig.text(x + 3.0, top + lh * 0.85, names[key], "s secf")
        fig.text(x + 3.0, top + lh * 1.85, values[key], "num")
        box_y = top + 2 * lh
        three = phasors if key == "set" else [c(x) for x in row["sets"][key]]
        scales = {"current": plan["scale"][key]}
        label = lambda k: sym("I", PHASES[k] + (INDEX[key] if key != "set" else ""))
        if not any(seen(x) for x in three):
            fig.text(x + w / 2, box_y + h / 2, T("zero: no arrow", "为零：没有箭头"), "s secf", "middle")
        elif key == "zero":     # three equal phasors: one arrow under the other, each a diagram of its own
            for k, value in enumerate(three):
                pd = PhasorDiagram(fig, x, box_y, w, h, scales=scales, origin=(ox, box_y + h / 2 + (k - 1) * plan["dy"]))
                pd.phasor(value, label(k), "current", cls=COLOURS[k], place="tip")
                pd.draw()
        else:
            pd = PhasorDiagram(fig, x, box_y, w, h, scales=scales, origin=(ox, box_y + h / 2))
            for k, value in enumerate(three):
                if seen(value):
                    pd.phasor(value, label(k), "current", cls=COLOURS[k], place="tip" if key == "set" else "middle")
            pd.draw()
    y = tops["zero"] + 2 * lh + plan["h"][1] + size("text") * 1.5
    fig.text(6.0, y, T(f"unbalance, negative over positive: {unbalance_text(row)}", f"不平衡度（负序比正序）：{unbalance_text(row)}"), "num")
    fig.see(sets_height(kind) - units(6.0))


def unbalance_text(row: dict) -> str:
    return num(100.0 * v(row["unbalance"]), 1, "%")


def example_row() -> dict:
    """The single-phase load of the worked example in the form of a row of the sweep."""
    r = result()
    return {"set": r["set"], "sequence": r["sequence"], "sets": r["sets"], "unbalance": r["unbalance"]["negative_over_positive"]}


# ----------------------------------------------------------------------------- key picture: the single-phase load as three balanced sets

def fig_decomposition() -> Figure:
    r = result()
    one = r["single_phase_load"]
    load, part = amps(v(one["load_current"])), amps(one["lv_sequence"]["positive"]["abs"])
    fig = Figure(sets_height("example"), T("One current on one phase is three balanced sets of a third each, laid over one another",
                                           "一相上的一个电流，等于三组各占三分之一的对称量叠在一起"),
                 T(f"Phasors of the line currents at 400 V with {load} RMS on phase a alone, and of their positive-, negative- and zero-sequence sets; "
                   "all four to one scale. A calculation on assumed data, not a measurement",
                   f"400 V 侧线电流的相量（只有 a 相有 {load} 有效值），以及它的正序、负序和零序三组；四幅图比例相同。基于假设数据的计算结果，不是测量值"),
                 T(f"Four phasor pictures. Top left: one arrow of {load} along the reference for phase a; phases b and c carry nothing. Top right: the "
                   f"positive-sequence set, three arrows of {part} that follow one another by 120 degrees in the order a, b, c. Bottom left: the "
                   f"negative-sequence set, three arrows of {part} in the order a, c, b. Bottom right: the zero-sequence set, three equal arrows of "
                   f"{part} that point the same way. In all three sets the arrow of phase a points along the reference.",
                   f"四幅相量图。左上：a 相一个 {load} 的箭头，沿参考方向；b 相和 c 相没有电流。右上：正序组，三个 {part} 的箭头按 a、b、c 的顺序依次相差 120 度。"
                   f"左下：负序组，三个 {part} 的箭头按 a、c、b 的顺序排列。右下：零序组，三个相等的 {part} 箭头指向同一方向。三组中 a 相的箭头都沿参考方向。"))
    draw_sets(fig, example_row(), "example")
    fig.cursor = size("small") * 0.3
    fig.legend(phase_legend())
    fig.note(T("The load current of the course network, put on phase a alone as a thought experiment. Index 1 is the positive, 2 the negative and 0 the zero sequence.",
               "这是课程网络的负载电流，作为思想实验全部放在 a 相上。下标 1 表示正序，2 表示负序，0 表示零序。"))
    return fig


# ----------------------------------------------------------------------------- putting the sets together again, phase by phase

def fig_sum() -> Figure:
    r = result()
    one = r["single_phase_load"]
    load, part = amps(v(one["load_current"])), amps(one["lv_sequence"]["positive"]["abs"])
    sets = {key: [c(x) for x in r["sets"][key]] for key in ("zero", "positive", "negative")}
    s = 2.5 if narrow() else 2.4
    lh = size("text") * 1.35
    side = abs(sets["zero"][0]) * s
    h_a = (size("text") * 2.6 if narrow() else 26.0) + units(10.0)
    h_bc = side * 0.866 + (size("text") * 3.0 if narrow() else 34.0)
    top_bc = lh + h_a + units(6.0)
    height = top_bc + lh + h_bc + units(4.0)
    fig = Figure(height, T("Added phase by phase, the three sets give the load back: a full current in phase a, nothing in b and c",
                           "三组按相相加，就还原出负载：a 相是全部电流，b 相和 c 相为零"),
                 T(f"The zero-, positive- and negative-sequence currents of each phase drawn tip to tail, for {load} RMS on phase a alone; one scale. "
                   "A calculation on assumed data, not a measurement",
                   f"每一相的零序、正序和负序电流首尾相接地画出，对应只有 a 相有 {load}（有效值）的情况；比例相同。基于假设数据的计算结果，不是测量值"),
                 T(f"Three chains of arrows. For phase a the three arrows of {part} lie in one line, one after the other, and reach {load}. For phase b "
                   f"the three arrows turn by 120 degrees from one to the next and close a triangle: their sum is zero. For phase c they close the "
                   f"mirror image of that triangle, and their sum is zero as well.",
                   f"三条箭头链。a 相的三个 {part} 箭头首尾相接排在一条直线上，总长 {load}。b 相的三个箭头依次转过 120 度，围成一个闭合的三角形：它们的和为零。"
                   f"c 相的三个箭头围成与之镜像的三角形，和也为零。"))
    width = 432.0
    panels = [(0, 4.0, 0.0, width, h_a, (width - 3 * side) / 2 + 4.0, 0.5, T(f"phase a: 3 × {part} = {load}", f"a 相：3 × {part} = {load}")),
              (1, 4.0, top_bc, width / 2 - 4.0, h_bc, 4.0 + (width / 2 - 4.0 - side) / 2, 0.24 if not narrow() else 0.26, T("phase b: sum zero", "b 相：和为零")),
              (2, 4.0 + width / 2, top_bc, width / 2 - 4.0, h_bc, 4.0 + width / 2 + (width / 2 - 4.0 - side) / 2, 0.76 if not narrow() else 0.74, T("phase c: sum zero", "c 相：和为零"))]
    for k, x, top, w, h, ox, level, heading in panels:
        fig.text(x + 2.0, top + lh * 0.8, heading, "num")
        pd = PhasorDiagram(fig, x, top + lh, w, h, scales={"current": s}, origin=(ox, top + lh + h * level))
        last = None
        for key in ("zero", "positive", "negative"):
            last = pd.phasor(sets[key][k], sym("I", PHASES[k] + INDEX[key]), "current", cls=COLOURS[k], on=last, place="middle")
        pd.draw()
    fig.see(height - units(4.0))
    fig.cursor = size("small") * 0.3
    fig.legend(phase_legend())
    fig.note(T("Each chain starts with the zero-sequence arrow and adds the positive- and the negative-sequence one. The triangles close because 1 + a + a² = 0.",
               "每条链从零序箭头开始，再接上正序和负序箭头。三角形闭合，是因为 1 + a + a² = 0。"))
    return fig


# ----------------------------------------------------------------------------- why the zero sequence sees another impedance: the return path

def fig_return() -> Figure:
    r = result()
    back = r["return_path"]
    ratio, multiple = v(back["cable_zero_sequence_ratio"]), v(back["return_over_conductor"])
    i0, z, zn = sym("I", "0"), sym("Z"), sym("Z", "n")
    fig = Figure(290, T("Three equal currents have to come back together: the return path counts three times in the zero sequence",
                        "三个相等的电流要一起流回来：回路阻抗在零序中要算三倍"),
                 T("Circuit model of three equal conductors with one common return, carrying a zero-sequence set of currents. A model with assumed data, not a measurement",
                   "三根相同导线加一条公共回路的电路模型，流过一组零序电流。使用假设数据的模型，不是测量值"),
                 T("A circuit with three horizontal conductors, one for each phase, each with the series impedance Z. Each carries the same current I0 "
                   "from left to right. At the right the three conductors are joined, and one return conductor with the impedance Zn leads back to the "
                   "left. It carries three times I0.",
                   "一个电路：三根水平导线各代表一相，每根都有串联阻抗 Z，都从左到右流过相同的电流 I0。三根导线在右端接在一起，由一根阻抗为 Zn 的回路导线引回左端，"
                   "其中流过 3 倍的 I0。"))
    sch = Schematic(fig, y=56)
    for k, (name, colour) in enumerate(zip(PHASES, COLOURS)):
        y = 4 * k
        part = sch.part("impedance", (9, y), "left", label=z, cls=colour)
        sch.wire(sch.terminal((0, y), name, "left"), part.pin("a"), cls=colour)
        sch.wire(part.pin("b"), (15, y), cls=colour)
        sch.arrow((2, y - 1), (5, y - 1), i0, cls=colour, side="above")
    back_part = sch.part("impedance", (9, 12), "left", label=zn, side="below", accent=True)
    sch.wire((15, 0), (15, 12), back_part.pin("b"))
    sch.wire(back_part.pin("a"), sch.terminal((0, 12), T("return", "回路"), "left"))
    sch.arrow((5, 13), (2, 13), "3 " + i0, cls="sec", side="below")
    sch.draw()
    fig.note(T(f"A positive- or negative-sequence set adds up to zero at the joint: the return carries nothing and each phase sees Z alone. "
               f"A zero-sequence set sees Z + 3 Zn in each phase. The cable of the course network is assumed to have {ratio:.0f} times its "
               f"positive-sequence impedance in the zero sequence: what a return with {multiple:.0f} × the impedance of one conductor gives in this model.",
               f"正序或负序的一组电流在汇合点相加为零：回路中没有电流，每相只看到 Z。零序的一组电流在每相看到 Z + 3 Zn。课程网络假设电缆的零序阻抗是正序阻抗的 "
               f"{ratio:.0f} 倍：在这个模型里，相当于回路阻抗为 {multiple:.0f} × 一根导线的阻抗。"))
    return fig


# ----------------------------------------------------------------------------- the three sequence networks of the course network

def fig_networks() -> Figure:
    r = result()
    nets = r["networks"]
    e = nets["positive"]["elements"]
    ratio = v(r["return_path"]["cable_zero_sequence_ratio"])
    fig = Figure(330, T("Seen from bus 3 the course network is three separate circuits, and the zero-sequence one stops at the delta of T1",
                        "从母线 3 看，课程网络是三个互不相连的电路，其中零序网络止于 T1 的三角形绕组"),
                 T("The positive-, negative- and zero-sequence network between the reference and bus 3, one phase each, per unit on 100 kVA; generator set off. "
                   "Calculated from assumed data, not measured",
                   "参考点与母线 3 之间的正序、负序和零序网络，各画一相，以 100 kVA 为基准的标幺值；发电机组断开。由假设数据计算，不是测量值"),
                 T(f"Three circuits one above the other, each from a reference bar at the left to bus 3 at the right. The positive-sequence network "
                   f"holds a voltage source of 1 per unit, then the grid, the transformer T1 and cable A in series: {z_text(nets['positive'])} per unit. "
                   f"The negative-sequence network has the same three impedances and no source. In the zero-sequence network the grid is drawn "
                   f"in grey and is connected to nothing: T1 is joined to the reference directly, and cable A counts {ratio:.0f} times, which gives "
                   f"{z_text(nets['zero'])} per unit.",
                   f"上下排列的三个电路，每个都从左边的参考母线画到右边的母线 3。正序网络中有一个 1 标幺值的电压源，然后是电网、变压器 T1 和电缆 A 串联："
                   f"{z_text(nets['positive'])} 标幺值。负序网络有同样的三个阻抗，但没有电源。零序网络中，电网用灰色画出，与任何元件都不相连：T1 直接接到参考点，"
                   f"电缆 A 按 {ratio:.0f} 倍计，得到 {z_text(nets['zero'])} 标幺值。"))
    sch = Schematic(fig, y=52)
    grid, t1, cable, end = T("grid", "电网"), sym("T", "1"), T("cable A", "电缆 A"), T("bus 3", "母线 3")
    rows = {"positive": 0, "negative": 7, "zero": 14}
    headings = {"positive": T("positive", "正序"), "negative": T("negative", "负序"), "zero": T("zero", "零序")}
    for key, y in rows.items():
        bar = sch.bus((0, y - 1), 2 if key != "zero" else 3, "v", label=headings[key], side="above")
        zt = sch.part("impedance", (15, y), "left", label=t1, side="above")
        zc = sch.part("impedance", (21, y), "left", label=cable if key != "zero" else T(f"{ratio:.0f} × cable A", f"{ratio:.0f} × 电缆 A"), side="above",
                      accent=key == "zero")
        sch.wire(zt.pin("b"), zc.pin("a"))
        sch.wire(zc.pin("b"), sch.terminal((25, y), end, "below"))
        if key == "zero":
            sch.part("impedance", (9, y), "left", label=grid, side="above", cls="sec", open_pins=("a", "b"), label_cls="s secf")
            sch.wire(bar.point(3), (13, y + 2), zt.pin("a"))
            continue
        zg = sch.part("impedance", (9, y), "left", label=grid, side="above")
        sch.wire(zg.pin("b"), zt.pin("a"))
        if key == "positive":
            source = sch.part("source_ac", (3, y), "left", label="1.0 pu", side="below")
            sch.wire(bar.point(1), source.pin("p"))
            sch.wire(source.pin("n"), zg.pin("a"))
        else:
            sch.wire(bar.point(1), zg.pin("a"))
    sch.draw()
    fig.note(T(f"Per unit: grid {z_text(e['grid'])}, T1 {z_text(e['transformer'])}, cable A {z_text(e['cable'], 2)}. Positive and negative sequence: "
               f"{z_text(nets['positive'])} pu, a magnitude of {v(nets['positive']['magnitude']):.3f} pu. Zero sequence: {z_text(nets['zero'])} pu, "
               f"a magnitude of {v(nets['zero']['magnitude']):.3f} pu. The thick bar is the reference of each network; the delta winding of T1 is the way to it and keeps the grid out.",
               f"标幺值：电网 {z_text(e['grid'])}，T1 {z_text(e['transformer'])}，电缆 A {z_text(e['cable'], 2)}。正序和负序：{z_text(nets['positive'])} pu，"
               f"模为 {v(nets['positive']['magnitude']):.3f} pu。零序：{z_text(nets['zero'])} pu，模为 {v(nets['zero']['magnitude']):.3f} pu。"
               f"粗线是各序网络的参考点；T1 的三角形绕组就是通向它的路径，并把电网挡在外面。"))
    return fig


# ----------------------------------------------------------------------------- the unbalance against the current of phase a (interactive)

@functools.lru_cache(maxsize=None)
def sweep_row(factor: float) -> dict:
    return next(row for row in result()["against_phase_a"] if v(row["factor"]) == factor)


def factor_name(factor: float) -> str:
    return f"{factor:g} ×"


def sweep_readouts(factor: float) -> list[tuple[tuple[str, str], str]]:
    row = sweep_row(factor)
    return [(("Positive sequence", "正序"), amps(row["sequence"]["positive"]["abs"])),
            (("Negative sequence", "负序"), amps(row["sequence"]["negative"]["abs"])),
            (("Unbalance", "不平衡度"), unbalance_text(row))]


def fig_unbalance(factor: float | None = None) -> Figure:
    factor = DEFAULT_STEP if factor is None else factor
    row = sweep_row(factor)
    full = amps(abs(c(row["set"][1])))
    values = sweep_readouts(factor)
    fig = Figure(sets_height("sweep"), T("The further phase a departs from the other two, the larger the negative- and zero-sequence sets and the unbalance",
                                         "a 相与另外两相相差越大，负序组和零序组就越大，不平衡度也越大"),
                 T(f"Phasors of three line currents, phases b and c at {full} RMS and phase a at a multiple of that, and of their three sequence sets. "
                   f"The negative and the zero set are drawn {MAGNIFIED} times larger. A calculation on assumed data, not a measurement",
                   f"三个线电流的相量（b 相和 c 相为 {full} 有效值，a 相为它的若干倍）以及它们的三组序分量。负序组和零序组放大 {MAGNIFIED} 倍画出。"
                   f"基于假设数据的计算结果，不是测量值"),
                 T(f"Four phasor pictures for phase a at {factor_name(factor)} the current of the other two. Top left: the three line currents, "
                   f"{' / '.join(f'{abs(c(x)):.1f}' for x in row['set'])} A. Top right: the positive-sequence set, {values[0][1]} in each phase. "
                   f"Bottom left: the negative-sequence set, {values[1][1]}. Bottom right: the zero-sequence set, as large as the negative-sequence set. "
                   f"With phase a below the others these two sets point against phase a, with phase a above them they point along it, and when "
                   f"the three currents are equal both sets vanish. The unbalance, negative over positive, is {values[2][1]}.",
                   f"a 相电流为另外两相的 {factor_name(factor)} 时的四幅相量图。左上：三个线电流，{' / '.join(f'{abs(c(x)):.1f}' for x in row['set'])} A。"
                   f"右上：正序组，每相 {values[0][1]}。左下：负序组，{values[1][1]}。右下：零序组，与负序组一样大。a 相小于另外两相时，这两组与 a 相反向；"
                   f"a 相大于另外两相时，它们与 a 相同向；三个电流相等时，这两组都消失。不平衡度（负序比正序）为 {values[2][1]}。"), fixed=True)
    draw_sets(fig, row, "sweep")
    fig.cursor = size("small") * 0.3
    fig.legend(phase_legend())
    fig.note(T(f"Phases b and c keep {full} at their balanced angles; only the size of phase a changes. The negative and the zero set are drawn "
               f"{MAGNIFIED} times larger than the line currents and the positive set.",
               f"b 相和 c 相保持 {full}，相位不变；只改变 a 相的大小。负序组和零序组比线电流和正序组放大 {MAGNIFIED} 倍画出。"))
    return fig


def unbalance_step(factor: float) -> dict:
    row = sweep_row(factor)
    values = sweep_readouts(factor)
    name = factor_name(factor)
    return {
        "number": factor,
        "value": both(lambda: name),
        "alt": both(lambda: T(f"Phase a at {name} the current of phases b and c: line currents {' / '.join(f'{abs(c(x)):.1f}' for x in row['set'])} A, "
                              f"positive sequence {values[0][1]}, negative and zero sequence {values[1][1]} each, unbalance {values[2][1]}.",
                              f"a 相电流为 b 相和 c 相的 {name}：线电流 {' / '.join(f'{abs(c(x)):.1f}' for x in row['set'])} A，正序 {values[0][1]}，"
                              f"负序和零序各 {values[1][1]}，不平衡度 {values[2][1]}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: value)} for label, value in values],
    }


FIGURES = {
    "ps08-decomposition": fig_decomposition,
    "ps08-sum": fig_sum,
    "ps08-return": fig_return,
    "ps08-networks": fig_networks,
    "ps08-unbalance": fig_unbalance,
}

INTERACTIVE = {
    "ps08-unbalance": {
        "parameter": {"id": "phase-a-current", "kind": "range", "label": lambda: T("Current of phase a against the other two", "a 相电流与另外两相之比")},
        "steps": lab.PHASE_A_STEPS, "default": DEFAULT_STEP,
        "frame": fig_unbalance, "describe": unbalance_step,
    },
}
