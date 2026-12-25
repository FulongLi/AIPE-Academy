"""Figures of the lesson "Probing switching waveforms" (practice lesson P2), drawn from labs/power-electronics/
practice_probing.py. Every curve is the circuit model of the device lessons passed through a model of a measuring
chain: none is a measurement and none imitates an instrument. The key picture is a schematic drawn with the schematic kit."""
from __future__ import annotations

import functools

import device_core as dev
import practice_probing as lab
from figure_tools import DEGREE, MINUS, MU, Figure, Plot, Schematic, T, both, narrow, size, sym, unit, units, v

OUT = "assets/power-electronics/prototype-and-measurement"
PREFIX = "p2-"
EVERY = 2  # every second sample of the circuit model is drawn (0.24 ns apart)


@functools.lru_cache(maxsize=1)
def result() -> dict:
    return lab.analyse()


def volts(quantity: dict, digits: int = 0) -> str:
    return f"{v(quantity):.{digits}f} V".replace("-", MINUS)


def mhz(quantity: dict) -> str:
    return f"{v(quantity) / 1e6:.0f} MHz"


def ns(quantity: dict) -> str:
    return f"{1e9 * v(quantity):.1f} ns"


def nh(quantity: dict) -> str:
    value = 1e9 * v(quantity)
    return f"{value:.1f} nH" if value < 100.0 else f"{value:.0f} nH"


def band(hertz: float) -> str:
    return f"{hertz / 1e6:.0f} MHz" if hertz < 1e9 else f"{hertz / 1e9:.0f} GHz"


def points(values, t0: float, t1: float) -> list[tuple[float, float]]:
    """A trace of the turn-off against time in ns, inside the window."""
    time = lab.true_event("off").time
    return [(1e9 * time[k], values[k]) for k in range(0, len(time), EVERY) if t0 <= 1e9 * time[k] <= t1]


def clipped(trace: list[tuple[float, float]], floor: float) -> list[tuple[float, float]]:
    """The part of a rising trace above the lower edge of a plot, entering exactly on that edge."""
    out = []
    for (ta, va), (tb, vb) in zip(trace, trace[1:]):
        if vb < floor:
            continue
        if not out and va < floor:
            out.append((ta + (tb - ta) * (floor - va) / (vb - va), floor))
        out.append((tb, vb))
    return out


# ----------------------------------------------------------------------------- key picture

def fig_arrangement() -> Figure:
    fig = Figure(200, T("A probe is a circuit of its own: a capacitance at the tip, a ground lead that closes a loop, an earth at the instrument",
                        "探头本身就是一个电路：探针处的电容、围成回路的地线，以及仪器一侧的保护地"),
                 T("One leg of the inverter with a passive probe across the lower device; schematic of the model, not of a product",
                   "逆变器的一个桥臂，下管两端接无源探头；模型的原理图，不对应任何产品"),
                 T("A half-bridge leg of two MOSFETs between the rails of the DC link. A passive probe measures across the lower device: "
                   "its tip at the switch node, its input capacitance, and its ground lead, drawn as an inductance, back to the source of "
                   "the lower device. Tip, capacitance and ground lead form a highlighted loop. The capacitance feeds an instrument, "
                   "whose reference conductor is tied to protective earth, so that the ground lead earths the negative rail of the DC link.",
                   "直流母线两条母排之间由两只 MOSFET 组成的半桥桥臂。无源探头测量下管两端的电压：探针接开关节点，经过探头的输入电容，"
                   "再由画成电感的地线回到下管的源极。探针、电容和地线构成一个突出显示的回路。电容两端接到仪器，仪器的参考端与保护地相连，于是地线把直流母线的负母排接了地。"))
    sch = Schematic(fig, y=24)
    upper, lower, mid = sch.leg(4, 0, "mosfet", gap=2, labels=(sym("Q", "1"), sym("Q", "2")))
    sch.wire(sch.terminal((0, 0), "DC+", "left"), upper.pin("d"))
    sch.wire(sch.terminal((0, 10), "DC" + MINUS, "left"), lower.pin("s"))
    cap = sch.part("capacitor", (14, 7), label=sym("C", "p"), side="left")
    lead = sch.part("inductor", (9, 10), "left", label=sym("L", "g"), side="below", cls="s2 thick")
    sch.wire(mid, cap.pin("a"), cls="s2 thick")
    sch.wire(cap.pin("b"), (14, 10), lead.pin("b"), cls="s2 thick")
    sch.wire(lead.pin("a"), lower.pin("s"), cls="s2 thick")
    sch.box(18, 2, 9, 5, [T("instrument", "仪器")])
    sch.wire((14, 5), (18, 5))
    # The reference conductor runs on from the ground lead into the instrument, where it is tied to protective earth.
    earth = sch.part("ground_earth", (28, 13))
    sch.wire((14, 10), (22, 10), (22, 7))
    sch.wire((22, 10), (28, 10), earth.pin("t"))
    sch.label(mid, T("switch node", "开关节点"), "left")
    sch.label((9, 5), T("tip", "探针"), "above")
    sch.label((18, 10), T("reference", "参考端"), "below")
    sch.draw()
    fig.legend([("line", "s2", T("loop of tip, input capacitance and ground lead", "探针、输入电容和地线构成的回路"))])
    fig.note(T("The reference is tied to protective earth in the instrument, and through the ground lead so is DC" + MINUS
               + ": allowed only where DC" + MINUS + " may be earthed.",
               "参考端在仪器内与保护地相连，DC" + MINUS + " 也就经地线接了地：只有在 DC" + MINUS + " 允许接地时才可以这样测量。"))
    return fig


# ----------------------------------------------------------------------------- bandwidth (interactive)

def bandwidth_readouts(bandwidth: float) -> list[tuple[tuple[str, str], str]]:
    row = lab.bandwidth_row(bandwidth)
    return [(("Displayed rise time", "显示的上升时间"), ns(row["displayed_rise_time"])),
            (("Displayed peak", "显示的峰值"), volts(row["displayed_peak"], 1)),
            (("Error of the peak", "峰值误差"), volts(row["peak_error"], 1))]


def fig_bandwidth(bandwidth: float = lab.CHAIN_BANDWIDTH) -> Figure:
    r, row = result()["running_design"], lab.bandwidth_row(bandwidth)
    values = bandwidth_readouts(bandwidth)
    share = f"{100.0 * v(row['share_of_ringing_shown']):.0f} %"
    s = size("small")
    fig = Figure(s * 3.3 + 190.0,
                 T("A narrow measuring chain shows the edge and hides the overshoot and the ringing",
                   "带宽不足的测量链能显示开关沿，却掩盖过冲和振荡"),
                 T("Voltage across the lower device at turn-off, in V, against time in ns: circuit model, and the same curve behind a "
                   "first-order low-pass; a calculation, not a measurement",
                   "关断时下管两端的电压（V）随时间（ns）的变化：电路模型的曲线，以及它通过一阶低通之后的曲线；计算结果，不是测量值"),
                 T(f"Two curves of the drain voltage at turn-off. The circuit model rises in {ns(r['true_rise_time_10_90'])} to a peak of "
                   f"{volts(r['true_peak_voltage'])} and rings at {mhz(r['circuit_ringing_frequency'])}. Behind a measuring chain of "
                   f"{band(bandwidth)}, modelled as a first-order low-pass, the displayed rise time is {values[0][1]}, the displayed peak "
                   f"{values[1][1]} and {share} of the ringing is shown.",
                   f"关断时漏极电压的两条曲线。电路模型在 {ns(r['true_rise_time_10_90'])} 内上升，峰值 {volts(r['true_peak_voltage'])}，"
                   f"并以 {mhz(r['circuit_ringing_frequency'])} 振荡。经过 {band(bandwidth)} 的测量链（按一阶低通建模）之后，显示的上升时间为 "
                   f"{values[0][1]}，显示的峰值为 {values[1][1]}，振荡只显示出 {share}。"), fixed=True)
    t0, t1, floor = 60.0, 170.0, 500.0
    plot = Plot(fig, 44, s * 1.3, 380, 190, (t0, t1), (floor, 880.0))
    plot.grid([600.0, 700.0, 800.0], ["600", "700", unit("800", "V")], zero=False)
    event = lab.true_event("off")
    plot.curve(clipped(points(event.v_ds, t0, t1), floor), "s1 thick")
    plot.curve(clipped(points(lab.displayed_edge(bandwidth), t0, t1), floor), "s2 thick")
    plot.xaxis()
    plot.xticks([60, 80, 100, 120, 140, 160], ["60", "80", "100", "120", "140", unit("160", "ns")])
    # The numbers of the step, in the empty corner under the settled voltage.
    lines = [T(f"chain of {band(bandwidth)}", f"测量链带宽 {band(bandwidth)}"),
             T(f"rise time {values[0][1]} (true {ns(r['true_rise_time_10_90'])})", f"上升 {values[0][1]}（真实 {ns(r['true_rise_time_10_90'])}）"),
             T(f"peak {values[1][1]} (true {volts(r['true_peak_voltage'], 1)})", f"峰值 {values[1][1]}（真实 {volts(r['true_peak_voltage'], 1)}）"),
             T(f"error of the peak {values[2][1]}", f"峰值误差 {values[2][1]}"),
             T(f"ringing shown: {share}", f"显示出的振荡：{share}")]
    x, y = plot.x + plot.w - units(4), plot.y + plot.h - size("text") * (1.45 * len(lines) - 0.4)
    for k, line in enumerate(lines):
        fig.text(x, y + size("text") * 1.45 * k, line, "num", "end")
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T("circuit model, taken as the true voltage", "电路模型，视为真实电压")),
                ("line", "s2", T("what the measuring chain displays", "测量链显示的电压"))])
    fig.note(T("The chain, probe and instrument together, is one first-order low-pass with an assumed bandwidth; it describes no product.",
               "测量链（探头加仪器）按一个一阶低通建模，带宽为假设值，不对应任何产品。"))
    return fig


def bandwidth_step(bandwidth: float) -> dict:
    row = lab.bandwidth_row(bandwidth)
    values = bandwidth_readouts(bandwidth)
    share = f"{100.0 * v(row['share_of_ringing_shown']):.0f} %"
    return {
        "number": round(bandwidth / 1e6, 3),
        "value": both(lambda: band(bandwidth)),
        "alt": both(lambda: T(f"Behind a measuring chain of {band(bandwidth)} the displayed rise time is {values[0][1]}, the displayed peak "
                              f"{values[1][1]}, an error of {values[2][1]}, and {share} of the ringing is shown.",
                              f"经过 {band(bandwidth)} 的测量链后，显示的上升时间为 {values[0][1]}，显示的峰值为 {values[1][1]}，"
                              f"误差 {values[2][1]}，振荡只显示出 {share}。")),
        "readouts": [{"label": both(lambda label=label: T(*label)), "value": both(lambda value=value: value)} for label, value in values],
    }


# ----------------------------------------------------------------------------- the ground lead

def fig_ground_lead() -> Figure:
    r = result()
    run, long, spring = r["running_design"], r["ground_lead"]["long_lead"], r["ground_lead"]["spring_tip"]
    s = size("small")
    cm = f"{100.0 * v(long['loop_circumference']):.0f} cm"
    fig = Figure(s * 3.3 + 190.0,
                 T("A long ground lead adds ringing of its own; a short spring tip does not",
                   "长地线会添加它自己的振荡，短的弹簧接地针不会"),
                 T("Top of the turn-off edge, in V, against time in ns: circuit model, and what a passive probe displays with two ground "
                   "connections; a calculation, not a measurement",
                   "关断沿的顶部（V）随时间（ns）的变化：电路模型的曲线，以及无源探头在两种接地方式下显示的曲线；计算结果，不是测量值"),
                 T(f"Three curves of the top of the turn-off edge. The circuit model peaks at {volts(run['true_peak_voltage'])} and rings at "
                   f"{mhz(run['circuit_ringing_frequency'])}. A probe whose ground lead closes a loop of {cm} has {nh(long['inductance'])} in "
                   f"that loop, resonates at {mhz(long['resonance'])} with its input capacitance and displays a peak of "
                   f"{volts(long['displayed_peak'])} and a larger ringing. With a spring tip of {nh(spring['inductance'])}, resonant at "
                   f"{mhz(spring['resonance'])}, the display lies on the model curve.",
                   f"关断沿顶部的三条曲线。电路模型的峰值为 {volts(run['true_peak_voltage'])}，振荡频率 {mhz(run['circuit_ringing_frequency'])}。"
                   f"地线围成周长 {cm} 回路的探头，回路电感为 {nh(long['inductance'])}，与输入电容在 {mhz(long['resonance'])} 谐振，显示的峰值为 "
                   f"{volts(long['displayed_peak'])}，振荡也更大。改用 {nh(spring['inductance'])} 的弹簧接地针（谐振于 {mhz(spring['resonance'])}），"
                   "显示的曲线与模型曲线重合。"))
    t0, t1, floor = 80.0, 150.0, 760.0
    plot = Plot(fig, 44, s * 1.3, 380, 190, (t0, t1), (floor, 870.0))
    plot.grid([780.0, 800.0, 820.0, 840.0, 860.0], ["780", "800", "820", "840", unit("860", "V")], zero=False)
    plot.reference(dev.V_DC)
    event = lab.true_event("off")
    traces = ((lab.displayed_with_lead(lab.LONG_LOOP, lab.LONG_WIRE), "s2 thick"), (event.v_ds, "s1 thick"),
              (lab.displayed_with_lead(lab.SHORT_LOOP, lab.SHORT_WIRE), "s3 dash"))
    for values, cls in traces:
        trace = clipped(points(values, t0, t1), floor)
        plot.curve(trace, cls)
    for values, cls in traces[:2]:
        peak = max(points(values, t0, t1), key=lambda p: p[1])
        plot.marker(peak[0], peak[1], cls.split()[0] + "f")
    plot.xaxis()
    plot.xticks([80, 100, 120, 140], ["80", "100", "120", unit("140", "ns")])
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T(f"circuit model: peak {volts(run['true_peak_voltage'])}, ringing at {mhz(run['circuit_ringing_frequency'])}",
                                 f"电路模型：峰值 {volts(run['true_peak_voltage'])}，振荡频率 {mhz(run['circuit_ringing_frequency'])}")),
                ("line", "s2", T(f"ground lead, loop of {cm}: {nh(long['inductance'])}, resonant at {mhz(long['resonance'])}, shows {volts(long['displayed_peak'])}",
                                 f"长地线，回路周长 {cm}：{nh(long['inductance'])}，谐振于 {mhz(long['resonance'])}，显示 {volts(long['displayed_peak'])}")),
                ("dash", "s3", T(f"spring tip: {nh(spring['inductance'])}, resonant at {mhz(spring['resonance'])}, shows {volts(spring['displayed_peak'])}",
                                 f"弹簧接地针：{nh(spring['inductance'])}，谐振于 {mhz(spring['resonance'])}，显示 {volts(spring['displayed_peak'])}"))])
    fig.note(T(f"Assumed probe of {1e12 * v(r['ground_lead']['probe_capacitance']):.0f} pF with {v(r['ground_lead']['damping_resistance']):.0f} "
               "ohms of damping; loops taken as circles. A model that describes no product.",
               f"假设探头输入电容 {1e12 * v(r['ground_lead']['probe_capacitance']):.0f} pF、阻尼电阻 {v(r['ground_lead']['damping_resistance']):.0f} 欧；"
               "回路按圆环计算。模型不对应任何产品。"))
    return fig


# ----------------------------------------------------------------------------- the reference point

def fig_reference() -> Figure:
    r = result()
    run, ref = r["running_design"], r["reference"]
    diff, iso, two = ref["differential_probe"], ref["isolated_probe"], ref["two_channels"]
    level, threshold = v(run["gate_voltage_off"]), v(run["threshold_voltage"])
    s = size("small")
    fig = Figure(s * 3.3 + 190.0,
                 T("On a node that jumps 800 V, the probe's common-mode error can look like a gate signal",
                   "在跳变 800 V 的节点上，探头的共模误差看上去可能像一个栅极信号"),
                 T("Displayed gate voltage of the upper switch, held off, in V, against time in ns while the switch node rises; models of three ways "
                   "to measure it, not measurements",
                   "开关节点上升期间，保持关断的上管栅极电压的显示值（V）随时间（ns）的变化；三种测量方式的模型，不是测量值"),
                 T(f"Three curves of the displayed gate voltage of the upper switch, which in truth stays at {volts(run['gate_voltage_off'])}, "
                   f"while the switch node rises by {volts(ref['common_mode_swing'])}. An assumed differential probe shows a bump of "
                   f"{volts(diff['largest_error'], 1)} during the edge. The difference of two single-ended channels ends "
                   f"{volts(two['error_after_the_edge'], 1)} too high, above the threshold of {volts(run['threshold_voltage'], 1)}. An assumed "
                   f"optically isolated probe is off by {1e3 * v(iso['largest_error']):.1f} mV.",
                   f"上管栅极电压显示值的三条曲线；真实值始终为 {volts(run['gate_voltage_off'])}，此时开关节点上升 {volts(ref['common_mode_swing'])}。"
                   f"假设的差分探头在开关沿期间显示出 {volts(diff['largest_error'], 1)} 的凸起。两个单端通道相减的结果最终偏高 "
                   f"{volts(two['error_after_the_edge'], 1)}，高于 {volts(run['threshold_voltage'], 1)} 的阈值。假设的光隔离探头只偏差 "
                   f"{1e3 * v(iso['largest_error']):.1f} mV。"))
    t0, t1 = 40.0, 170.0
    plot = Plot(fig, 44, s * 1.3, 380, 190, (t0, t1), (-6.0, 7.0))
    plot.grid([-4.0, 0.0, 4.0], [MINUS + "4", "0", unit("4", "V")])
    plot.reference(threshold)
    for error, cls in ((lab.two_channel_error(), "s3 thick"), (lab.common_mode_error(lab.DIFFERENTIAL), "s2 thick"),
                       (lab.common_mode_error(lab.ISOLATED), "s1 thick")):
        plot.curve([(t, level + e) for t, e in points(error, t0, t1)], cls)
    plot.xaxis()
    plot.xticks([40, 60, 80, 100, 120, 140, 160], ["40", "60", "80", "100", "120", "140", unit("160", "ns")])
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T(f"optically isolated probe: off by {1e3 * v(iso['largest_error']):.1f} mV, on the true {volts(run['gate_voltage_off'])}",
                                 f"光隔离探头：偏差 {1e3 * v(iso['largest_error']):.1f} mV，与真实的 {volts(run['gate_voltage_off'])} 重合")),
                ("line", "s2", T(f"differential probe: bump of {volts(diff['largest_error'], 1)}", f"差分探头：凸起 {volts(diff['largest_error'], 1)}")),
                ("line", "s3", T(f"two channels subtracted: {volts(two['error_after_the_edge'], 1)} too high after the edge",
                                 f"两个通道相减：开关沿之后偏高 {volts(two['error_after_the_edge'], 1)}")),
                ("dash", "sec", T(f"threshold of the device at 25 {DEGREE}C, {threshold:.1f} V", f"器件在 25 {DEGREE}C 时的阈值 {threshold:.1f} V"))])
    fig.note(T("Rejection figures are assumed and describe no product; the gate is taken as held at its off level.",
               "各抑制比均为假设值，不对应任何产品；栅极按保持在关断电平处理。"))
    return fig


# ----------------------------------------------------------------------------- skew

def fig_skew() -> Figure:
    r = result()["skew"]
    rows, one = r["rows"], r["per_nanosecond_current_late"]
    pct = lambda q: f"{100.0 * v(q):+.1f} %".replace("-", MINUS)
    uj = lambda q: f"{1e6 * v(q):.0f} {MU}J"
    s = size("small")
    fig = Figure(s * 3.3 + 190.0,
                 T("One nanosecond between the voltage and the current channel shifts each switching energy by several per cent",
                   "电压通道与电流通道之间相差一纳秒，每个开关能量就偏移百分之几"),
                 T("Error of the switching energy found from voltage times current, in per cent, against the delay of the current "
                   "channel; calculated from the circuit model, not measured",
                   "由电压乘电流求得的开关能量的误差（%）随电流通道延迟的变化；由电路模型计算，不是测量值"),
                 T(f"Three nearly straight lines against the delay of the current channel from {MINUS}5 to 5 ns. The turn-off energy of "
                   f"{uj(r['turn_off_energy_at_terminals'])} changes by {pct(one['turn_off_error_relative'])} per nanosecond, the turn-on energy of "
                   f"{uj(r['turn_on_energy_at_terminals'])} by {pct(one['turn_on_error_relative'])}, and their sum by {pct(one['sum_error_relative'])}.",
                   f"随电流通道延迟（{MINUS}5 到 5 ns）变化的三条近似直线。关断能量 {uj(r['turn_off_energy_at_terminals'])} 每纳秒变化 "
                   f"{pct(one['turn_off_error_relative'])}，开通能量 {uj(r['turn_on_energy_at_terminals'])} 每纳秒变化 {pct(one['turn_on_error_relative'])}，"
                   f"两者之和变化 {pct(one['sum_error_relative'])}。"))
    plot = Plot(fig, 44, s * 1.3, 380, 190, (-5.0, 5.0), (-30.0, 30.0))
    plot.band(0.8, 1.2, "accent")
    plot.grid([-20.0, -10.0, 0.0, 10.0, 20.0], [MINUS + "20", MINUS + "10", "0", "10", unit("20", "%")])
    for key, cls in (("turn_off_error_relative", "s1"), ("turn_on_error_relative", "s2"), ("sum_error_relative", "s3")):
        plot.curve([(1e9 * v(row["skew"]), 100.0 * v(row[key])) for row in rows], cls + " thick")
        plot.marker(1.0, 100.0 * v(one[key]), cls + "f")
    plot.xaxis()
    plot.xticks([-4, -2, 0, 2, 4], [MINUS + "4", MINUS + "2", "0", "2", unit("4", "ns")])
    fig.cursor = s * 1.6
    fig.legend([("line", "s1", T(f"turn-off, {uj(r['turn_off_energy_at_terminals'])}: {pct(one['turn_off_error_relative'])} per ns",
                                 f"关断，{uj(r['turn_off_energy_at_terminals'])}：每纳秒 {pct(one['turn_off_error_relative'])}")),
                ("line", "s2", T(f"turn-on, {uj(r['turn_on_energy_at_terminals'])}: {pct(one['turn_on_error_relative'])} per ns",
                                 f"开通，{uj(r['turn_on_energy_at_terminals'])}：每纳秒 {pct(one['turn_on_error_relative'])}")),
                ("line", "s3", T(f"sum of both: {pct(one['sum_error_relative'])} per ns", f"两者之和：每纳秒 {pct(one['sum_error_relative'])}")),
                ("box", "accent", T("current channel 1 ns late", "电流通道滞后 1 ns"))])
    fig.note(T("Energies at the device terminals at 800 V and the peak load current; a positive delay means the current channel is late.",
               "器件端子处的能量，条件为 800 V 和负载电流峰值；延迟为正表示电流通道滞后。"))
    return fig


FIGURES = {
    "p2-arrangement": fig_arrangement,
    "p2-bandwidth": fig_bandwidth,
    "p2-ground-lead": fig_ground_lead,
    "p2-reference": fig_reference,
    "p2-skew": fig_skew,
}

INTERACTIVE = {
    "p2-bandwidth": {
        "parameter": {"id": "bandwidth", "kind": "range", "label": lambda: T("Bandwidth of the measuring chain", "测量链的带宽")},
        "steps": lab.CHAIN_BANDWIDTHS, "default": lab.CHAIN_BANDWIDTH, "frame": fig_bandwidth, "describe": bandwidth_step,
    },
}
