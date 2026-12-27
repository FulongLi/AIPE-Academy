"""Figures of the lesson "RLC circuits and resonance" (a module of scripts/build_lesson_figures.py).

Every curve is what labs/foundations/rlc_resonance.py computes with its default inputs. The figure r1-load is
interactive: one frame per load resistance, on one canvas. The circuit r1-circuit is drawn with the schematic kit.
"""
from __future__ import annotations

import functools

import rlc_resonance as lab_module
from figure_tools import MINUS, MU, OMEGA, Figure, Plot, Schematic, T, both, narrow, size, sym, unit, units, v, step_number

OUT = "assets/foundations/rlc-and-resonance"
PREFIX = "r1-"
DEFAULT_LOAD = 4.8


@functools.lru_cache(maxsize=None)
def lab() -> dict:
    return lab_module.analyse()


def ms(quantity: dict) -> float:
    return 1e3 * v(quantity)


def load_text(resistance: float) -> str:
    """A load as the lesson prints it: 0.3, 0.61, 4.8, 19.2."""
    return f"{resistance:.2f}".rstrip("0").rstrip(".")


def givens() -> tuple[float, float, float]:
    """Inductance in microhenries, capacitance in microfarads and the voltage in volts."""
    i = lab()["inputs"]
    return 1e6 * v(i["inductance"]), 1e6 * v(i["capacitance"]), v(i["voltage"])


def period_ticks(plot: Plot, halves: int) -> None:
    period = ms(lab()["natural"]["period"])
    values = [period * k / 2 for k in range(halves + 1)]
    plot.xticks(values, ["0"] + [f"{x:.2f}" for x in values[1:-1]] + [f"{values[-1]:.2f} ms"])


def fig_energy() -> Figure:
    l, c, volts = givens()
    loop = lab()["lossless"]
    energy, period = 1e3 * v(loop["energy"]), ms(lab()["natural"]["period"])
    fig = Figure(226, T("The energy swings between the capacitor and the inductor, and the sum stays the same",
                        "能量在电容和电感之间来回摆动，两者之和保持不变"),
                 T(f"Energy in millijoules against time: {c:.0f} {MU}F charged to {volts:.0f} V and connected to {l:.0f} {MU}H, without loss",
                   f"能量（毫焦）随时间的变化：{c:.0f} {MU}F 充电到 {volts:.0f} V 后接到 {l:.0f} {MU}H 上，没有损耗"),
                 T(f"Two curves over two periods of {period:.2f} milliseconds each. The energy of the capacitor starts at {energy:.1f} "
                   f"millijoules, falls to zero and returns, twice in every period. The energy of the inductor does the opposite: it is "
                   f"zero when the capacitor is full and {energy:.1f} millijoules when the capacitor is empty. A dashed line at "
                   f"{energy:.1f} millijoules is their sum, which never changes.",
                   f"两个周期内的两条曲线，每个周期 {period:.2f} 毫秒。电容的能量从 {energy:.1f} 毫焦开始，降到零再回来，每个周期两次。"
                   f"电感的能量正好相反：电容充满时为零，电容放空时为 {energy:.1f} 毫焦。{energy:.1f} 毫焦处的虚线是两者之和，始终不变。"))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, 2 * period), (0.0, 1.12 * energy))
    plot.grid([energy / 2, energy], [f"{energy / 2:.1f}", unit(f"{energy:.1f}", "mJ")])
    rows = loop["curve"]
    plot.curve([(ms(r["time"]), 1e3 * v(r["capacitor_energy"])) for r in rows], "s1 thick")
    plot.curve([(ms(r["time"]), 1e3 * v(r["inductor_energy"])) for r in rows], "s2 thick")
    fig.line(plot.x, plot.py(energy), plot.x + plot.w, plot.py(energy), "sec dash")
    plot.xaxis()
    period_ticks(plot, 4)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("energy in the capacitor", "电容中的能量")), ("line", "s2", T("energy in the inductor", "电感中的能量")),
                ("dash", "sec", T(f"their sum, {energy:.1f} mJ", f"两者之和 {energy:.1f} mJ"))])
    return fig


def fig_swing() -> Figure:
    loop = lab()["lossless"]
    volts, amps, period = v(loop["voltage_amplitude"]), v(loop["current_amplitude"]), ms(lab()["natural"]["period"])
    fig = Figure(262, T("The voltage is a cosine and the current a sine: each is largest when the other passes zero",
                        "电压是余弦，电流是正弦：一个最大时，另一个正好过零"),
                 T(f"Capacitor voltage in volts and inductor current in amperes over two periods of {period:.2f} ms",
                   f"两个周期内的电容电压（伏）和电感电流（安），周期 {period:.2f} ms"),
                 T(f"Two curves over two periods. Above, the capacitor voltage: it starts at {volts:.0f} V, swings to minus {volts:.0f} V "
                   f"and back, a cosine. Below, the inductor current: it starts at zero, reaches {amps:.2f} A a quarter of a period "
                   f"later, when the voltage passes zero, and swings to minus {amps:.2f} A, a sine. Dotted vertical lines mark the quarter periods.",
                   f"两个周期内的两条曲线。上面是电容电压：从 {volts:.0f} V 开始，摆到 {MINUS}{volts:.0f} V 再回来，是一条余弦曲线。"
                   f"下面是电感电流：从零开始，四分之一周期后电压过零时达到 {amps:.2f} A，再摆到 {MINUS}{amps:.2f} A，是一条正弦曲线。竖直点线标出每四分之一周期。"))
    rows = loop["curve"]
    top = Plot(fig, 40, 10, 380, 90, (0.0, 2 * period), (-1.25 * volts, 1.25 * volts))
    top.grid([-volts, volts], [f"{MINUS}{volts:.0f}", unit(f"{volts:.0f}", "V")])
    top.curve([(ms(r["time"]), v(r["voltage"])) for r in rows], "s1 thick")
    low = Plot(fig, 40, 122, 380, 90, (0.0, 2 * period), (-1.25 * amps, 1.25 * amps))
    low.grid([-amps, amps], [f"{MINUS}{amps:.1f}", unit(f"{amps:.1f}", "A")])
    low.curve([(ms(r["time"]), v(r["current"])) for r in rows], "s2 thick")
    for k in range(1, 8):
        fig.line(top.px(period * k / 4), top.y, top.px(period * k / 4), low.y + low.h, "sec dot")
    period_ticks(low, 4)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T(f"capacitor voltage, {volts:.0f} V peak", f"电容电压，峰值 {volts:.0f} V")),
                ("line", "s2", T(f"inductor current, {amps:.2f} A peak", f"电感电流，峰值 {amps:.2f} A"))])
    return fig


def fig_impedance() -> Figure:
    l, c, volts = givens()
    loop, other, nat = lab()["lossless"], lab()["same_frequency_other_impedance"], lab()["natural"]
    amps, amps2, period = v(loop["current_amplitude"]), v(other["current_amplitude"]), ms(nat["period"])
    z1, z2 = v(nat["characteristic_impedance"]), v(other["characteristic_impedance"])
    l2, c2 = 1e6 * v(other["inductance"]), 1e6 * v(other["capacitance"])
    fig = Figure(226, T("Same voltage, same frequency: the characteristic impedance sets the current",
                        "电压相同、频率相同：电流的大小由特征阻抗决定"),
                 T(f"Inductor current in amperes for two pairs of inductor and capacitor, each capacitor charged to {volts:.0f} V",
                   f"两组电感和电容的电感电流（安），电容都充电到 {volts:.0f} V"),
                 T(f"Two sine curves of the same period, {period:.2f} milliseconds. The larger one, for {l:.0f} microhenries and "
                   f"{c:.0f} microfarads, reaches {amps:.2f} A. The smaller one, for {l2:.0f} microhenries and {c2:.0f} microfarads, "
                   f"reaches {amps2:.2f} A. Both loops start from the same {volts:.0f} V.",
                   f"周期相同（{period:.2f} 毫秒）的两条正弦曲线。较大的一条对应 {l:.0f} 微亨和 {c:.0f} 微法，峰值 {amps:.2f} A；"
                   f"较小的一条对应 {l2:.0f} 微亨和 {c2:.0f} 微法，峰值 {amps2:.2f} A。两个回路都从同样的 {volts:.0f} V 开始。"))
    plot = Plot(fig, 40, 10, 380, 150, (0.0, 2 * period), (-1.25 * amps, 1.25 * amps))
    plot.grid([-amps, amps], [f"{MINUS}{amps:.1f}", unit(f"{amps:.1f}", "A")])
    plot.curve([(ms(r["time"]), v(r["current"])) for r in loop["curve"]], "s2 thick")
    plot.curve([(ms(r["time"]), v(r["current"])) for r in other["curve"]], "s4 thick")
    plot.marker(period / 4, amps)
    plot.marker(period / 4, amps2)
    period_ticks(plot, 4)
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T(f"{l:.0f} {MU}H and {c:.0f} {MU}F: {z1:.2f} {OMEGA}, {amps:.2f} A peak", f"{l:.0f} {MU}H 和 {c:.0f} {MU}F：{z1:.2f} {OMEGA}，峰值 {amps:.2f} A")),
                ("line", "s4", T(f"{l2:.0f} {MU}H and {c2:.0f} {MU}F: {z2:.2f} {OMEGA}, {amps2:.2f} A peak", f"{l2:.0f} {MU}H 和 {c2:.0f} {MU}F：{z2:.2f} {OMEGA}，峰值 {amps2:.2f} A"))])
    return fig


def fig_circuit() -> Figure:
    l, c, volts = givens()
    load = v(lab()["inputs"]["resistance"])
    damping = lab()["damping"]
    across, series = v(damping["quality_factor"]), v(damping["same_resistor_in_series_with_the_inductor"]["quality_factor"])
    fig = Figure(420 if narrow() else 190,
                 T("The same resistor damps differently across the capacitor and in series with the inductor",
                   "同一只电阻并联在电容两端和与电感串联时，阻尼完全不同"),
                 T(f"Two circuits with a source that steps to {volts:.0f} V, {l:.0f} {MU}H, {c:.0f} {MU}F and {load:.1f} {OMEGA}; this lesson uses the first",
                   f"两个电路：跳变到 {volts:.0f} V 的电源、{l:.0f} {MU}H、{c:.0f} {MU}F 和 {load:.1f} {OMEGA}；本课用的是第一个"),
                 T(f"Two circuits. In the first, a DC source that steps to {volts:.0f} V feeds an inductor L of {l:.0f} microhenries along "
                   f"the upper wire; behind it a capacitor C of {c:.0f} microfarads and a highlighted load resistor R of {load:.1f} ohms "
                   f"stand upright side by side between the upper and the lower wire. Its quality factor is {across:.2f}. In the second, "
                   f"the same resistor, highlighted, lies in the upper wire in series with the inductor, and only the capacitor stands "
                   f"across the output. Its quality factor is {series:.2f}.",
                   f"两个电路。第一个电路中，跳变到 {volts:.0f} V 的直流电源沿上方导线接 {l:.0f} 微亨的电感 L；电感之后，{c:.0f} 微法的电容 C 和"
                   f"高亮标出的 {load:.1f} 欧负载电阻 R 并排竖立在上下两条导线之间，品质因数为 {across:.2f}。第二个电路中，同一只电阻（高亮）"
                   f"位于上方导线中、与电感串联，输出两端只有电容，品质因数为 {series:.2f}。"))
    sch = Schematic(fig, y=18.0)
    values = (f"{volts:.0f} V", f"{l:.0f} {MU}H", f"{c:.0f} {MU}F", f"{load:.1f} {OMEGA}")
    # The second circuit stands beside the first, or below it where the canvas is narrow.
    for k, (dx, dy) in enumerate(((0.0, 0.0), (0.0, 13.0) if narrow() else (25.0, 0.0))):
        top, mid = 5.0 + dy, 7.0 + dy
        source = sch.part("source_dc", (2 + dx, mid), label=sym("V"), value=values[0], side="left")
        if k == 0:
            coil = sch.part("inductor", (7 + dx, top), "left", label=sym("L"), value=values[1])
            cap = sch.part("capacitor", (12 + dx, mid), label=sym("C"), value=values[2])
            res = sch.part("resistor", (16 + dx, mid), label=sym("R"), value=values[3], accent=True)
            sch.wire(source.pin("p"), coil.pin("a"))
            sch.wire(coil.pin("b"), res.pin("a"))
            sch.wire(res.pin("b"), source.pin("n"))
            note = T("across the capacitor: ", "并联在电容两端：") + sym("Q") + " = " + sym("R") + "/" + sym("Z", "0") + f" = {across:.2f}"
        else:
            res = sch.part("resistor", (6 + dx, top), "left", label=sym("R"), value=values[3], accent=True)
            coil = sch.part("inductor", (12 + dx, top), "left", label=sym("L"), value=values[1])
            cap = sch.part("capacitor", (16 + dx, mid), label=sym("C"), value=values[2])
            sch.wire(source.pin("p"), res.pin("a"))
            sch.wire(res.pin("b"), coil.pin("a"))
            sch.wire(coil.pin("b"), cap.pin("a"))
            sch.wire(cap.pin("b"), source.pin("n"))
            note = T("in series: ", "串联：") + sym("Q") + " = " + sym("Z", "0", "/") + sym("R") + f" = {series:.2f}"
        sch.frame(-4.5 + dx, dy, 20.0 + dx, 10.0 + dy, note)
    sch.draw()
    return fig


def fig_cases() -> Figure:
    cases = {case["name"]: case for case in lab()["step_response"]["cases"]}
    volts = v(lab()["inputs"]["voltage"])
    half = lab_module.SAMPLES // 2
    until = ms(cases["load"]["curve"][half]["time"])
    peak = v(cases["load"]["peak_voltage"])
    names = (("load", "s1", T("rings", "振荡")), ("critically damped", "s2", T("critically damped", "临界阻尼")),
             ("overdamped", "s3", T("overdamped", "过阻尼")))
    resistances = [load_text(v(cases[name]["resistance"])) for name, _, _ in names]
    fig = Figure(240, T("A light load lets the voltage ring; a heavy load makes it creep",
                        "负载轻，电压来回振荡；负载重，电压缓慢爬升"),
                 T(f"Capacitor voltage in volts after a step of {volts:.0f} V, for three load resistors; dashed: the end value",
                   f"{volts:.0f} V 阶跃之后的电容电压（伏），三种负载电阻；虚线为终值"),
                 T(f"Three curves that all start at zero and end at {volts:.0f} V. With {resistances[0]} ohms the voltage shoots up to "
                   f"{peak:.1f} V and rings around {volts:.0f} V with a shrinking swing. With {resistances[1]} ohms it rises quickly and "
                   f"settles without crossing {volts:.0f} V. With {resistances[2]} ohms it does not cross either and takes longer to arrive.",
                   f"三条曲线都从零开始，最终到达 {volts:.0f} V。负载为 {resistances[0]} 欧时，电压冲到 {peak:.1f} V，然后围绕 {volts:.0f} V "
                   f"振荡，幅度逐渐减小。{resistances[1]} 欧时电压很快上升，不越过 {volts:.0f} V 就稳定下来。{resistances[2]} 欧时同样不越过，但到达得更慢。"))
    plot = Plot(fig, 40, 10, 380, 158, (0.0, until), (0.0, 22.0))
    plot.grid([6.0, 12.0, 18.0], ["6", "12", unit("18", "V")])
    fig.line(plot.x, plot.py(volts), plot.x + plot.w, plot.py(volts), "sec dash")
    for name, cls, _ in reversed(names):
        plot.curve([(ms(r["time"]), v(r["voltage"])) for r in cases[name]["curve"][:half + 1]], cls + " thick")
    plot.marker(ms(cases["load"]["time_of_the_peak"]), peak)
    plot.label(ms(cases["load"]["time_of_the_peak"]), peak, f"{peak:.1f} V", "start", dx=units(9), dy=size("small") * 0.2)
    plot.xaxis()
    plot.xticks([0, 1, 2, 3], ["0", "1", "2", "3 ms"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", cls, f"{resistance} {OMEGA}{T(': ', '：')}{word}") for (_, cls, word), resistance in zip(names, resistances)])
    return fig


def load_row(resistance: float) -> dict:
    return next(row for row in lab()["against_load"] if v(row["resistance"]) == resistance)


def load_readouts(resistance: float) -> tuple[str, str, str]:
    """Quality factor, overshoot and ringing frequency of a load, as the frame and the read-outs print them."""
    row = load_row(resistance)
    ringing = f"{v(row['ringing_frequency']):.0f} Hz" if row["rings"] else T("no ringing", "不振荡")
    return f"{v(row['quality_factor']):.2f}", f"{100 * v(row['overshoot']):.0f} %", ringing


def fig_load(resistance: float = DEFAULT_LOAD) -> Figure:
    row = load_row(resistance)
    volts = v(lab()["inputs"]["voltage"])
    quality, overshoot, ringing = load_readouts(resistance)
    s = size("small")
    top = 3.0 * s + 6.0
    fig = Figure(top + 150.0 + 2.2 * s, T("The lighter the load, the higher the overshoot and the longer the ringing",
                                          "负载越轻，超调越高，振荡持续越久"),
                 T(f"Capacitor voltage in volts after a step of {volts:.0f} V, for one load resistor",
                   f"{volts:.0f} V 阶跃之后的电容电压（伏），对应一个负载电阻"),
                 T(f"The capacitor voltage after a step of {volts:.0f} V with a load of {load_text(DEFAULT_LOAD)} ohms. It overshoots, "
                   f"rings around {volts:.0f} V and settles. Two dashed curves, one above and one below, close in on {volts:.0f} V and "
                   f"pass through the peaks and the troughs of the ringing: the envelope.",
                   f"负载为 {load_text(DEFAULT_LOAD)} 欧时 {volts:.0f} V 阶跃之后的电容电压：先超调，再围绕 {volts:.0f} V 振荡，最后稳定。"
                   f"上下两条虚线向 {volts:.0f} V 收拢，经过振荡的各个峰和谷：这就是包络线。"),
                 fixed=True)
    fig.text(6.0, s * 1.0, T(f"load {load_text(resistance)} {OMEGA}: quality factor {quality}",
                             f"负载 {load_text(resistance)} {OMEGA}：品质因数 {quality}"), "s")
    fig.text(6.0, s * 2.45, T(f"overshoot {overshoot}, ringing at {ringing}", f"超调量 {overshoot}，振荡频率 {ringing}") if row["rings"] else
             T(f"overshoot {overshoot}, no ringing", f"超调量 {overshoot}，不振荡"), "s")
    until = ms(row["curve"][-1]["time"])
    plot = Plot(fig, 40, top, 380, 150, (0.0, until), (0.0, 26.0))
    plot.grid([6.0, 12.0, 18.0, 24.0], ["6", "12", "18", unit("24", "V")])
    fig.line(plot.x, plot.py(volts), plot.x + plot.w, plot.py(volts), "sec dash")
    if row["rings"]:
        for key in ("envelope_upper", "envelope_lower"):
            plot.curve([(ms(r["time"]), v(r[key])) for r in row["curve"]], "sec dash")
    plot.curve([(ms(r["time"]), v(r["voltage"])) for r in row["curve"]], "s1 thick")
    if row["rings"]:
        plot.marker(ms(row["time_of_the_peak"]), v(row["peak_voltage"]))
        at = row["curve"][lab_module.SAMPLES // 4]
        plot.label(ms(at["time"]), v(at["envelope_upper"]), T("envelope through the peaks", "经过各峰值的包络线"), "start", dy=-units(7), cls="s secf")
    plot.xaxis()
    plot.xticks([0, 2, 4, 6], ["0", "2", "4", "6 ms"])
    fig.cursor = s * 0.6
    fig.legend([("line", "s1", T("capacitor voltage", "电容电压")),
                ("dash", "sec", T("end value", "终值"))])
    return fig


def load_step(resistance: float) -> dict:
    row = load_row(resistance)
    volts = v(lab()["inputs"]["voltage"])
    name = load_text(resistance)

    def alt() -> str:
        quality, overshoot, ringing = load_readouts(resistance)
        if row["rings"]:
            return T(f"Load {name} {OMEGA}, quality factor {quality}: the voltage overshoots {volts:.0f} V by {overshoot}, to "
                     f"{v(row['peak_voltage']):.1f} V, and rings at {ringing} inside an envelope that closes in on {volts:.0f} V.",
                     f"负载 {name} {OMEGA}，品质因数 {quality}：电压超过 {volts:.0f} V 达 {overshoot}，最高 {v(row['peak_voltage']):.1f} V，"
                     f"并以 {ringing} 的频率在向 {volts:.0f} V 收拢的包络线内振荡。")
        return T(f"Load {name} {OMEGA}, quality factor {quality}, {row['case']}: the voltage rises to {volts:.0f} V without crossing it "
                 f"and without ringing.",
                 f"负载 {name} {OMEGA}，品质因数 {quality}，{'临界阻尼' if row['case'] == 'critically damped' else '过阻尼'}："
                 f"电压上升到 {volts:.0f} V，不越过它，也不振荡。")

    return {
        "number": step_number(resistance),
        "value": both(lambda: f"{name} {OMEGA}"),
        "alt": both(alt),
        "readouts": [
            {"label": both(lambda: T("Quality factor", "品质因数")), "value": both(lambda: load_readouts(resistance)[0])},
            {"label": both(lambda: T("Overshoot", "超调量")), "value": both(lambda: load_readouts(resistance)[1])},
            {"label": both(lambda: T("Ringing frequency", "振荡频率")), "value": both(lambda: load_readouts(resistance)[2])},
        ],
    }


def fig_build_up() -> Figure:
    driven, nat = lab()["driven"], lab()["natural"]
    drive, steady, frequency = v(driven["drive_amplitude"]), v(driven["steady_amplitude"]), v(nat["frequency"])
    load = load_text(v(lab()["inputs"]["resistance"]))
    rows = driven["curve"]
    until = ms(rows[-1]["time"])
    fig = Figure(240, T(f"Driven at its own frequency, the swing grows until it is {steady:.2f} times the drive",
                        f"按自身的频率驱动，摆动不断增大，直到达到驱动幅值的 {steady:.2f} 倍"),
                 T(f"Source voltage and capacitor voltage in volts: a sine of {drive:.0f} V peak at {frequency:.0f} Hz switched on at rest, load {load} {OMEGA}",
                   f"电源电压和电容电压（伏）：电路静止时接通峰值 {drive:.0f} V、{frequency:.0f} Hz 的正弦电压，负载 {load} {OMEGA}"),
                 T(f"Two curves over eight periods. A small sine of {drive:.0f} V amplitude is the source. The capacitor voltage starts "
                   f"at zero, swings a little further in every period and levels off at an amplitude of {steady:.2f} V, marked by two "
                   f"dashed lines. Its peaks come a quarter of a period after those of the source.",
                   f"八个周期内的两条曲线。幅值 {drive:.0f} V 的小正弦是电源电压。电容电压从零开始，每个周期都摆得更远一些，"
                   f"最后稳定在幅值 {steady:.2f} V，由两条虚线标出。它的峰值比电源的峰值晚四分之一周期。"))
    plot = Plot(fig, 40, 12, 380, 158, (0.0, until), (-1.25 * steady, 1.25 * steady))
    plot.grid([-drive, drive], [f"{MINUS}{drive:.0f}", unit(f"{drive:.0f}", "V")])
    plot.reference(steady, f"{steady:.2f} V")
    plot.reference(-steady)
    plot.curve([(ms(r["time"]), v(r["drive"])) for r in rows], "s2")
    plot.curve([(ms(r["time"]), v(r["voltage"])) for r in rows], "s1 thick")
    plot.xticks([0, 2, 4, 6], ["0", "2", "4", "6 ms"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s2", T(f"source: {drive:.0f} V peak", f"电源：峰值 {drive:.0f} V")),
                ("line", "s1", T(f"capacitor voltage: grows to {steady:.2f} V peak", f"电容电压：增大到峰值 {steady:.2f} V"))])
    return fig


FIGURES = {
    "r1-energy": fig_energy,
    "r1-swing": fig_swing,
    "r1-impedance": fig_impedance,
    "r1-circuit": fig_circuit,
    "r1-cases": fig_cases,
    "r1-load": fig_load,
    "r1-build-up": fig_build_up,
}

INTERACTIVE = {
    "r1-load": {
        "parameter": {"id": "load", "kind": "range", "label": lambda: T("Load resistance", "负载电阻")},
        "steps": [v(row["resistance"]) for row in lab()["against_load"]], "default": DEFAULT_LOAD,
        "frame": fig_load, "describe": load_step,
    },
}
