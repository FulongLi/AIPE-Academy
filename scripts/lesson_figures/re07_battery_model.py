"""Figures of the lesson battery-models-and-state-of-charge, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import plant_design as plant  # noqa: E402
import re_battery_model as lab  # noqa: E402
from figure_tools import Schematic, Figure, Plot, size, narrow, T, both, v, unit, sym, MINUS
from _plant import BATTERY

OUT = "assets/renewable-energy/energy-storage"
PREFIX = "re07-"


@functools.lru_cache(maxsize=None)
def data(soc: float = plant.SOC_START) -> dict:
    return lab.analyse(soc=soc)


def volts(value: float) -> str:
    return f"{value:.1f} V"


def fig_circuit() -> Figure:
    p = data()["pack"]
    fig = Figure(330 if narrow() else 220,
                 T("The battery as a circuit: a voltage that depends on the charge, a resistance, and a resistance with a capacitor beside it",
                   "把电池看成电路：一个随电荷量变化的电压、一个电阻，以及一个并联了电容的电阻"),
                 T(f"Equivalent circuit of the pack of {p['cells']} cells: {1e3 * v(p['r0']):.0f} mΩ in series, {1e3 * v(p['r1']):.0f} mΩ with {v(p['c1']):.0f} F",
                   f"{p['cells']} 个单体的电池组的等效电路：串联 {1e3 * v(p['r0']):.0f} mΩ，{1e3 * v(p['r1']):.0f} mΩ 与 {v(p['c1']):.0f} F 并联"),
                 T("A circuit. A voltage source, the open-circuit voltage, is followed in the upper line by a resistor and then by a second "
                   "resistor with a capacitor in parallel. The upper line ends at the positive terminal, the lower line runs from the source "
                   "to the negative terminal, and the terminal voltage is marked between the two.",
                   "一个电路。电压源代表开路电压，上方导线中依次是一只电阻，以及一只并联了电容的电阻。上方导线通到正端子，下方导线从电压源通到负端子，"
                   "两个端子之间标出端电压。"))
    sch = Schematic(fig, y=22)
    source = sch.part("source_dc", (2, 6), label=sym("v", "oc") + "(" + sym("s") + ")", side="left")
    series = sch.part("resistor", (7, 3), "left", label=sym("R", "0"))
    pair_r = sch.part("resistor", (14, 1), "left", label=sym("R", "1"))
    pair_c = sch.part("capacitor", (14, 5), "left", label=sym("C", "1"), side="below")
    sch.wire(source.pin("p"), (2, 3), series.pin("a"))
    sch.wire(series.pin("b"), (11, 3))
    sch.wire((11, 3), (11, 1), pair_r.pin("a"))
    sch.wire((11, 3), (11, 5), pair_c.pin("a"))
    sch.wire(pair_r.pin("b"), (17, 1), (17, 3))
    sch.wire(pair_c.pin("b"), (17, 5), (17, 3))
    plus = sch.terminal((21, 3), "+")
    minus = sch.terminal((21, 9), MINUS)
    sch.wire((17, 3), plus)
    sch.wire(source.pin("n"), (2, 9), minus)
    sch.measure((21, 9), (21, 3), sym("v"), offset=(2.0, 0.0))
    sch.arrow((18, 2), (20, 2), sym("i"), side="above")
    sch.draw()
    return fig


def fig_pulse() -> Figure:
    d = data()
    p, pulse = d["pack"], d["pulse"]
    rows = [(v(r["time"]), v(r["voltage"])) for r in pulse["trace"]]
    rest, amps, length = v(p["open_circuit_voltage"]), v(d["inputs"]["current"]), v(d["inputs"]["pulse"])
    after = rest - v(pulse["instant_step"])
    fig = Figure(214, T("A current pulse shows all three parameters: a step at once, a slow sag, and the voltage that is left",
                        "一个电流脉冲就能看出三个参数：瞬间的跳变、缓慢的下沉，以及最后剩下的电压"),
                 T(f"Pack voltage in V against time; {amps:.0f} A are drawn for {length:.0f} s from a state of charge of {100 * v(d['inputs']['soc']):.0f} %",
                   f"电池组电压（V）随时间的变化；从荷电状态 {100 * v(d['inputs']['soc']):.0f} % 起以 {amps:.0f} A 放电 {length:.0f} s"),
                 T(f"A plot of voltage against time. The voltage rests at {volts(rest)}, drops at once by {volts(v(pulse['instant_step']))} when the current "
                   f"begins, sags by a further {volts(v(pulse['slow_step']))} along a curve that flattens, jumps back by the first amount when the "
                   f"current stops, and creeps up to a level a little below where it started.",
                   f"一幅电压随时间变化的图。电压静置在 {volts(rest)}，电流开始时瞬间下降 {volts(v(pulse['instant_step']))}，随后沿一条逐渐变平的曲线再下沉 "
                   f"{volts(v(pulse['slow_step']))}；电流停止时瞬间跳回第一个量，然后慢慢回升到比起点略低的水平。"))
    plot = Plot(fig, 40, 14, 380, 150, (-10.0, 2.0 * length), (400.0, 426.0))
    plot.band(0.0, length)
    plot.grid([400.0, 405.0, 410.0, 415.0, 420.0, 425.0], ["400", "405", "410", "415", "420", unit("425", "V")], zero=False)
    plot.xaxis()
    plot.curve(rows, BATTERY + " thick")
    plot.label(0.0, 0.5 * (rest + after), volts(v(pulse["instant_step"])), "start", dx=6.0)
    plot.label(0.6 * length, after - 0.45 * v(pulse["slow_step"]), volts(v(pulse["slow_step"])), "start", dx=4.0, dy=-8.0)
    plot.xticks([0.0, 60.0, 120.0, 180.0, 240.0], ["0", "60", "120", "180", "240 s"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", BATTERY, T("pack voltage", "电池组电压")), ("box", "accent", T(f"{amps:.0f} A drawn", f"以 {amps:.0f} A 放电"))])
    return fig


def texts(soc: float) -> tuple[str, str, str]:
    row = next(r for r in data()["against_state_of_charge"] if v(r["state_of_charge"]) == soc)
    return volts(v(row["open_circuit_voltage"])), volts(v(row["voltage_on_discharge"])), volts(v(row["voltage_on_charge"]))


def fig_ocv(soc: float = plant.SOC_START) -> Figure:
    d = data()
    rows = d["against_state_of_charge"]
    rest, out, into = texts(soc)
    row = next(r for r in rows if v(r["state_of_charge"]) == soc)
    amps = v(d["inputs"]["current"])
    small = size("small")
    limits = (lab.PACK["min_voltage"], lab.PACK["max_voltage"])
    fig = Figure(small * 4.9 + 150.0 + small * 2.0,
                 T("Over most of its range the voltage hardly tells the state of charge; only the two ends are steep",
                   "在大部分范围内，电压几乎说明不了荷电状态；只有两端是陡的"),
                 T(f"Pack voltage in V against the state of charge in %: at rest, and with {amps:.0f} A flowing out and in",
                   f"电池组电压（V）随荷电状态（%）的变化：静置时，以及以 {amps:.0f} A 放电和充电时"),
                 T("Three parallel curves of voltage against state of charge: the open-circuit voltage in the middle, the voltage on discharge "
                   "below it and the voltage on charge above it. Each rises steeply up to 10 per cent, is nearly flat up to 90 per cent and "
                   "rises steeply again. Dotted lines mark the lowest and the highest pack voltage.",
                   "三条随荷电状态变化的平行电压曲线：中间是开路电压，下方是放电时的电压，上方是充电时的电压。"
                   "每条曲线在 10 % 以内陡升，到 90 % 之前几乎水平，然后再次陡升。点线表示电池组的最低和最高电压。"), fixed=True)
    fig.text(6.0, small * 1.0, T(f"State of charge {100 * soc:.0f} %", f"荷电状态 {100 * soc:.0f} %"), "s")
    fig.text(6.0, small * 2.3, T(f"at rest {rest}", f"静置时 {rest}"), "s")
    fig.text(6.0, small * 3.6, T(f"{amps:.0f} A out: {out}; {amps:.0f} A in: {into}", f"放电 {amps:.0f} A：{out}；充电 {amps:.0f} A：{into}"), "s")
    plot = Plot(fig, 40, small * 4.9, 380, 150, (0.0, 100.0), (310.0, 490.0))
    plot.grid([350.0, 400.0, 450.0], ["350", "400", unit("450", "V")], zero=False)
    plot.xaxis()
    for limit in limits:
        fig.line(plot.x, plot.py(limit), plot.x + plot.w, plot.py(limit), "sec dash")
    plot.curve([(100 * v(r["state_of_charge"]), v(r["voltage_on_charge"])) for r in rows], "s1")
    plot.curve([(100 * v(r["state_of_charge"]), v(r["voltage_on_discharge"])) for r in rows], "s2")
    plot.curve([(100 * v(r["state_of_charge"]), v(r["open_circuit_voltage"])) for r in rows], BATTERY + " thick")
    fig.line(plot.px(100 * soc), plot.y, plot.px(100 * soc), plot.y + plot.h, "zero thin")
    for key, cls in (("voltage_on_charge", "s1f"), ("voltage_on_discharge", "s2f"), ("open_circuit_voltage", BATTERY + "f")):
        plot.marker(100 * soc, v(row[key]), cls)
    plot.xticks([0.0, 25.0, 50.0, 75.0, 100.0], ["0", "25", "50", "75", "100 %"])
    fig.cursor = small * 0.4
    fig.legend([("line", BATTERY, T("at rest", "静置")), ("line", "s2", T("discharging", "放电")), ("line", "s1", T("charging", "充电")),
                ("dash", "sec", T("limits of the pack", "电池组电压限值"))])
    return fig


def ocv_step(soc: float) -> dict:
    rest, out, into = texts(soc)
    row = next(r for r in data()["against_state_of_charge"] if v(r["state_of_charge"]) == soc)
    amps = v(data()["inputs"]["current"])
    beyond = "" if row["within_the_voltage_limits_on_charge"] else T(" The voltage on charge lies above the highest pack voltage: the current would have to be lowered.",
                                                                     "充电时的电压高于电池组的最高电压：必须降低电流。")
    return {
        "number": round(100 * soc),
        "value": both(lambda: f"{100 * soc:.0f} %"),
        "alt": both(lambda: T(f"At a state of charge of {100 * soc:.0f} % the pack rests at {rest}; with {amps:.0f} A flowing out it stands at {out}, "
                              f"with {amps:.0f} A flowing in at {into}.",
                              f"荷电状态为 {100 * soc:.0f} % 时，电池组静置电压为 {rest}；以 {amps:.0f} A 放电时为 {out}，以 {amps:.0f} A 充电时为 {into}。")
                    + (T(" The voltage on charge lies above the highest pack voltage: the current would have to be lowered.", "充电时的电压高于电池组的最高电压：必须降低电流。")
                       if not row["within_the_voltage_limits_on_charge"] else "")),
        "readouts": [
            {"label": both(lambda: T("At rest", "静置时")), "value": both(lambda: rest)},
            {"label": both(lambda: T("Discharging", "放电时")), "value": both(lambda: out)},
            {"label": both(lambda: T("Charging", "充电时")), "value": both(lambda: into)},
        ],
    }


def fig_soc() -> Figure:
    s = data()["state_of_charge"]
    pieces = s["pieces_of_the_open_circuit_voltage"]
    offset, error = v(s["current_sensor_offset"]), 1e3 * v(s["cell_voltage_error"])
    small = size("small")
    fig = Figure(110.0 + small * 2.6 + 110.0 + 16.0,
                 T("Counting charge drifts with time; reading the voltage at rest is exact only where the curve is steep",
                   "计数电荷会随时间漂移；静置时读电压只有在曲线陡的地方才准"),
                 T(f"Error of the state of charge in %. Above: counted, with a sensor offset of {offset:.1f} A. Below: read at rest with {error:.0f} mV of error, piece by piece",
                   f"荷电状态的误差（%）。上：计数电荷，电流传感器偏差 {offset:.1f} A。下：静置读电压，电压误差 {error:.0f} mV，按曲线分段"),
                 T(f"Two plots. Above, a straight line of error against time that reaches {100 * v(s['drift_in_a_day']):.1f} per cent after 24 hours. "
                   "Below, six bars, one for each piece of the open-circuit voltage curve: " + ", ".join(
                       f"{100 * v(r['from']):.0f} to {100 * v(r['to']):.0f} per cent: {100 * v(r['error_for_the_voltage_error_of_the_design']):.3g}" for r in pieces) + ".",
                   f"两幅图。上图是误差随时间变化的直线，24 小时后达到 {100 * v(s['drift_in_a_day']):.1f} %。下图有六根柱，对应开路电压曲线的各段："
                   + "，".join(f"{100 * v(r['from']):.0f} % 到 {100 * v(r['to']):.0f} %：{100 * v(r['error_for_the_voltage_error_of_the_design']):.3g}" for r in pieces) + "。"))
    top = Plot(fig, 40, 14, 380, 96, (0.0, 24.0), (0.0, 5.5))
    top.grid([1.0, 2.0, 3.0, 4.0, 5.0], ["1", "2", "3", "4", unit("5", "%")])
    top.xaxis()
    top.curve([(0.0, 0.0), (24.0, 100 * v(s["drift_in_a_day"]))], "s2 thick")
    top.xticks([0.0, 6.0, 12.0, 18.0, 24.0], ["0", "6", "12", "18", "24 h"])
    low = Plot(fig, 40, 14 + 96 + small * 2.6, 380, 96, (0.0, 100.0), (0.0, 5.5))
    low.grid([1.0, 2.0, 3.0, 4.0, 5.0], ["1", "2", "3", "4", unit("5", "%")])
    low.xaxis()
    for r in pieces:
        a, b, value = 100 * v(r["from"]), 100 * v(r["to"]), 100 * v(r["error_for_the_voltage_error_of_the_design"])
        fig.add(f'<rect x="{low.px(a) + 1.5:.2f}" y="{low.py(value):.2f}" width="{low.px(b) - low.px(a) - 3.0:.2f}" height="{max(low.py(0.0) - low.py(value), 0.6):.2f}" class="{BATTERY}f" style="stroke:none"/>')
        where, anchor = (low.px(a) + 1.5, "start") if a == 0.0 else (low.px(b) - 1.5, "end") if b == 100.0 else (low.px(0.5 * (a + b)), "middle")
        # The two end bars are low and narrow: their numbers stand above the neighbour's number, clear of its bar.
        lift = {0.0: 1.0, 100.0: 2.5}.get(a if a == 0.0 else b)
        y = low.py(value) - 4.0 if lift is None else low.py(lift) - 4.0 - small * 1.2
        fig.text(where, y, f"{value:.3g}", "s num", anchor)
    low.xticks([0.0, 20.0, 50.0, 80.0, 100.0], ["0", "20", "50", "80", "100 %"])
    return fig


def fig_heat() -> Figure:
    d = data()
    rows = d["against_current"]
    top = d["at_the_current"]
    fig = Figure(206, T("Heat grows with the square of the current, so the efficiency falls in a straight line",
                        "发热与电流的平方成正比，所以效率沿直线下降"),
                 T(f"Heat in the pack in W and efficiency on discharge in % against the current, at a state of charge of {100 * v(d['inputs']['soc']):.0f} %",
                   f"荷电状态为 {100 * v(d['inputs']['soc']):.0f} % 时，电池组的发热（W）和放电效率（%）随电流的变化"),
                 T(f"Two curves against the current up to {v(top['current']):.0f} amperes. The heat rises as a parabola to {v(top['heat']):.0f} watts. "
                   f"The efficiency falls in a straight line from 100 per cent to {100 * v(top['efficiency_on_discharge']):.1f} per cent.",
                   f"两条随电流（最大 {v(top['current']):.0f} 安）变化的曲线。发热沿抛物线升到 {v(top['heat']):.0f} 瓦。效率沿直线从 100 % 降到 {100 * v(top['efficiency_on_discharge']):.1f} %。"))
    r_pack = v(d["pack"]["r0"]) + v(d["pack"]["r1"])
    ocv = v(d["pack"]["open_circuit_voltage"])
    left = Plot(fig, 40, 14, 380, 68, (0.0, 26.0), (0.0, 450.0))
    left.grid([150.0, 300.0, 450.0], ["150", "300", unit("450", "W")])
    left.xaxis()
    left.curve([(0.5 * k, r_pack * (0.5 * k) ** 2) for k in range(0, 51)], "s2 thick")
    left.marker(v(top["current"]), v(top["heat"]), "s2f")
    low = Plot(fig, 40, 14 + 68 + 18, 380, 60, (0.0, 26.0), (95.0, 100.5))
    low.grid([96.0, 98.0, 100.0], ["96", "98", unit("100", "%")], zero=False)
    low.xaxis()
    low.curve([(0.5 * k, 100.0 * (1.0 - r_pack * 0.5 * k / ocv)) for k in range(0, 51)], BATTERY + " thick")
    for r in rows:
        low.marker(v(r["current"]), 100 * v(r["efficiency_on_discharge"]), BATTERY + "f")
    low.xticks([0.0, 5.0, 10.0, 15.0, 20.0, 25.0], ["0", "5", "10", "15", "20", "25 A"])
    fig.cursor = size("small") * 1.6
    fig.legend([("line", "s2", T(f"heat, {v(top['heat']):.0f} W at {v(top['current']):.0f} A", f"发热，{v(top['current']):.0f} A 时为 {v(top['heat']):.0f} W")),
                ("line", BATTERY, T(f"efficiency on discharge, {100 * v(top['efficiency_on_discharge']):.1f} % at {v(top['current']):.0f} A",
                                    f"放电效率，{v(top['current']):.0f} A 时为 {100 * v(top['efficiency_on_discharge']):.1f} %"))])
    return fig


FIGURES = {"re07-circuit": fig_circuit, "re07-pulse": fig_pulse, "re07-ocv": fig_ocv, "re07-soc": fig_soc, "re07-heat": fig_heat}

INTERACTIVE = {
    "re07-ocv": {"parameter": {"id": "state-of-charge", "kind": "range", "label": lambda: T("State of charge", "荷电状态")},
                 "steps": lab.SOCS, "default": plant.SOC_START, "frame": fig_ocv, "describe": ocv_step},
}
