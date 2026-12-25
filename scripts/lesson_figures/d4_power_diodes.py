"""Figures of the lesson power-diodes-and-reverse-recovery, drawn from the numbers its lab computes."""
from __future__ import annotations

import functools

import diode_recovery as diode_lab  # noqa: E402
from figure_tools import sym, narrow, Figure, Plot, size, T, both, v, num, unit, MINUS, MU

OUT = "assets/power-electronics/devices-inside"
PREFIX = "d4-"


@functools.lru_cache(maxsize=None)
def diode() -> dict:
    return diode_lab.analyse()


def ns(rows: list[dict], key: str) -> list[tuple[float, float]]:
    return [(1e9 * v(r["time"]), v(r[key])) for r in rows]


def fig_diode_recovery() -> Figure:
    d = diode()
    pin = d["diodes"]["pin"]
    t_a, t_rr, i_rm, load = 1e9 * v(pin["t_a"]), 1e9 * v(pin["recovery_time"]), v(pin["peak_recovery_current"]), v(d["inputs"]["load_current"])
    fig = Figure(246, T("A diode that has carried current keeps conducting backwards until its stored charge is gone",
                        "导通过的二极管要等存储电荷被抽走，才停止反向导电"),
                 T(f"Current of the silicon PiN diode while the switch below it turns on; {load:.1f} A, {v(d['inputs']['di_dt']) / 1e9:.2f} kA/{MU}s, assumed diode",
                   f"下方开关开通时硅 PiN 二极管的电流；{load:.1f} A，{v(d['inputs']['di_dt']) / 1e9:.2f} kA/{MU}s，假设的二极管"),
                 T(f"The diode current against time. It starts at the load current of {load:.1f} A, falls in a straight line through zero, and goes on "
                   f"falling to minus {i_rm:.1f} A, {t_a:.0f} ns after the zero crossing. Then it returns to zero in a straight line, "
                   f"{t_rr:.0f} ns after the zero crossing. The triangle below zero is shaded: its area is the recovery charge of "
                   f"{1e6 * v(pin['recovery_charge']):.1f} microcoulombs.",
                   f"二极管电流随时间的变化。电流从 {load:.1f} A 的负载电流开始，沿直线下降并过零，过零后 {t_a:.0f} ns 降到 {MINUS}{i_rm:.1f} A。"
                   f"随后沿直线回到零，此时距过零 {t_rr:.0f} ns。零线以下的三角形画了阴影：它的面积就是 {1e6 * v(pin['recovery_charge']):.1f} 微库的反向恢复电荷。"))
    plot = Plot(fig, 40, 10, 380, 190, (-25.0, 65.0), (-70.0, 32.0))
    plot.grid([-60.0, -40.0, -20.0, 20.0], [f"{MINUS}60", f"{MINUS}40", f"{MINUS}20", unit("20", "A")])
    wave = ns(d["waveforms"], "diode_current")
    plot.area([p for p in wave if p[0] >= 0.0 and p[0] <= t_rr], "t2")
    plot.curve(wave, "s1 thick")
    plot.fig.line(plot.px(t_a), plot.py(0.0), plot.px(t_a), plot.py(-i_rm), "sec dot")
    plot.label(t_a / 2.0, 0.0, sym("t", "a"), "middle", dy=-6)
    plot.label((t_a + t_rr) / 2.0, 0.0, sym("t", "b"), "middle", dy=-6)
    plot.label(t_a, -i_rm, f"{MINUS}{i_rm:.1f} A", "start", dx=8, dy=4)
    plot.label(t_a * 0.72, -i_rm * 0.42, sym("Q", "rr"), "middle")
    plot.xticks([-20, 0, 20, 40, 60], ["\u221220", "0", "20", "40", "60 ns"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", "s1", T("diode current", "二极管电流")), ("box", "t2", T(f"recovery charge, {1e6 * v(pin['recovery_charge']):.1f} {MU}C", f"反向恢复电荷，{1e6 * v(pin['recovery_charge']):.1f} {MU}C"))])
    return fig


def di_dt_row(rate: float) -> dict:
    return next(r for r in diode()["against_di_dt"] if abs(v(r["di_dt"]) - rate) < 1.0)


def fig_diode_switch(rate: float = 1.0e9) -> Figure:
    d, row = diode(), di_dt_row(rate)
    load = v(d["inputs"]["load_current"])
    s = size("small")
    fig = Figure(s * 3.4 + 176.0 + s * 3.6,
                 T("The switch that turns on carries the load current and the recovery current together",
                   "正在开通的开关要同时承载负载电流和反向恢复电流"),
                 T(f"Current of the switch at turn-on against a silicon PiN diode with {1e6 * v(d['diodes']['pin']['recovery_charge']):.1f} {MU}C; load {load:.1f} A, assumed diode",
                   f"续流管为存有 {1e6 * v(d['diodes']['pin']['recovery_charge']):.1f} {MU}C 电荷的硅 PiN 二极管时，开关开通过程中的电流；负载 {load:.1f} A，假设的二极管"),
                 T("Two curves of the switch current against time. The dashed one, without recovery, rises in a straight line to the load "
                   "current and stays there. The solid one goes on rising beyond the load current to a peak, then falls back to the load "
                   "current. The faster the current rises, the higher and the narrower the peak.",
                   "开关电流随时间变化的两条曲线。虚线是没有反向恢复的情况：沿直线升到负载电流后保持不变。实线越过负载电流继续上升到一个峰值，"
                   "然后回落到负载电流。电流上升得越快，峰越高、越窄。"), fixed=True)
    plot = Plot(fig, 40, s * 3.4, 380, 176, (-130.0, 170.0), (0.0, 130.0))
    plot.grid([25.0, 50.0, 75.0, 100.0, 125.0], ["25", "50", "75", "100", unit("125", "A")])
    plot.xaxis()
    wave = ns(row["waveform"], "switch_current")
    t0 = wave[1][0]
    plot.curve([(-130.0, 0.0)] + [p for p in wave[1:3]] + [(170.0, load)], "sec dash")
    plot.curve([(-130.0, 0.0)] + wave[1:5] + [(170.0, load)], "s1 thick")
    plot.marker(wave[3][0], wave[3][1], "s2f")
    plot.xticks([-100, -50, 0, 50, 100, 150], ["\u2212100", "\u221250", "0", "50", "100", "150 ns"])
    fig.text(6.0, s * 1.0, T(f"rise at {rate / 1e9:.1f} kA/{MU}s: recovery peak {v(row['peak_recovery_current']):.1f} A",
                             f"电流上升率 {rate / 1e9:.1f} kA/{MU}s：恢复电流峰值 {v(row['peak_recovery_current']):.1f} A"), "s")
    fig.text(6.0, s * 2.4, T(f"switch peak {v(row['peak_switch_current']):.1f} A, extra {1e3 * v(row['energy_of_the_event']):.2f} mJ",
                             f"开关电流峰值 {v(row['peak_switch_current']):.1f} A，额外能量 {1e3 * v(row['energy_of_the_event']):.2f} mJ"), "s secf")
    fig.cursor = s * 1.4
    fig.legend([("line", "s1", T("with recovery", "有反向恢复")), ("dash", "sec", T("without", "无反向恢复")), ("dot", "s2f", T("peak", "峰值"))])
    return fig


def diode_switch_step(rate: float) -> dict:
    row = di_dt_row(rate)
    i_rm, peak, energy = v(row["peak_recovery_current"]), v(row["peak_switch_current"]), 1e3 * v(row["energy_of_the_event"])
    return {
        "number": rate,
        "value": both(lambda: f"{rate / 1e9:.1f} kA/{MU}s"),
        "alt": both(lambda: T(f"Current rising at {rate / 1e9:.1f} kiloamperes per microsecond: the recovery current peaks at {i_rm:.1f} A, the switch "
                              f"carries {peak:.1f} A at the peak, and the event costs {energy:.2f} mJ more than without recovery.",
                              f"电流上升率 {rate / 1e9:.1f} kA/{MU}s：恢复电流峰值 {i_rm:.1f} A，开关的峰值电流 {peak:.1f} A，"
                              f"这次开通比没有反向恢复时多消耗 {energy:.2f} mJ。")),
        "readouts": [
            {"label": both(lambda: T("Recovery peak", "恢复电流峰值")), "value": both(lambda: f"{i_rm:.1f} A")},
            {"label": both(lambda: T("Switch peak", "开关电流峰值")), "value": both(lambda: f"{peak:.1f} A")},
            {"label": both(lambda: T("Extra energy", "额外能量")), "value": both(lambda: f"{energy:.2f} mJ")},
        ],
    }


def fig_diode_energy() -> Figure:
    d = diode()
    base = 1e3 * v(d["reference"]["turn_on_energy_without_recovery"])
    rows = (("schottky", T("Schottky", "肖特基")), ("body", T("body diode", "体二极管")), ("pin", T("PiN", "PiN")))
    fig = Figure(214, T("The recovery charge is paid for at the full DC-link voltage, mostly in the switch",
                        "反向恢复电荷要按全部母线电压付出能量，而且大部分耗在开关里"),
                 T(f"Energy of one turn-on at {v(d['inputs']['dc_link_voltage']):.0f} V and {v(d['inputs']['load_current']):.1f} A against three assumed diodes",
                   f"{v(d['inputs']['dc_link_voltage']):.0f} V、{v(d['inputs']['load_current']):.1f} A 下，续流管分别为三种假设的二极管时开通一次的能量"),
                 T(f"Three stacked bars. Each starts with the same {base:.2f} mJ that the turn-on costs without recovery. On top of it: "
                   f"{1e3 * v(d['diodes']['schottky']['energy_of_the_event']):.2f} mJ for the charge of the Schottky diode's capacitance, {1e3 * v(d['diodes']['body']['energy_of_the_event']):.2f} mJ for the body diode and "
                   f"{1e3 * v(d['diodes']['pin']['energy_of_the_event']):.2f} mJ for the PiN diode; a thin top slice of the added part is the "
                   "share lost in the diode itself.",
                   f"三根堆叠柱。每根的底部都是没有反向恢复时开通一次的 {base:.2f} mJ。其上：肖特基二极管因电容充电增加 "
                   f"{1e3 * v(d['diodes']['schottky']['energy_of_the_event']):.2f} mJ，体二极管增加 "
                   f"{1e3 * v(d['diodes']['body']['energy_of_the_event']):.2f} mJ，PiN 二极管增加 {1e3 * v(d['diodes']['pin']['energy_of_the_event']):.2f} mJ；"
                   "增加部分顶上的一小段是耗在二极管自身的那一份。"))
    plot = Plot(fig, 40, 14, 380, 150, (0.0, 3.0), (0.0, 2.75))
    plot.grid([1.0, 2.0], ["1", unit("2", "mJ")])
    plot.xaxis()
    for k, (key, name) in enumerate(rows):
        x = k + 0.5
        switch, own = 1e3 * v(d["diodes"][key]["extra_energy_in_the_switch"]), 1e3 * v(d["diodes"][key]["energy_in_the_diode"])
        plot.bar(x, base, 56.0, "s1f")
        if switch + own > 0.0:
            fig.fill_rect(plot.px(x) - 28.0, plot.py(base + switch), 56.0, plot.py(base) - plot.py(base + switch), "s2f")
            fig.fill_rect(plot.px(x) - 28.0, plot.py(base + switch + own), 56.0, max(plot.py(base + switch) - plot.py(base + switch + own), 1.0), "s4f")
        fig.text(plot.px(x), plot.py(base + switch + own) - 5, f"{base + switch + own:.2f} mJ", "s num", "middle")
        fig.text(plot.px(x), plot.y + plot.h + size("small") * 1.25, name, "s secf", "middle")
    fig.cursor = size("small") * 1.6
    fig.legend([("box", "s1f", T("turn-on without recovery", "无反向恢复时的开通能量")), ("box", "s2f", T("added in the switch", "开关中增加的部分")),
                ("box", "s4f", T("lost in the diode", "耗在二极管中的部分"))])
    return fig


def fig_diode_snap() -> Figure:
    d = diode()
    rows = d["against_softness"]
    fig = Figure(214, T("The same charge can leave gently or abruptly, and an abrupt end raises a voltage spike in the loop inductance",
                        "同样的电荷可以缓慢抽走，也可以突然截止；突然截止会在回路电感上激起电压尖峰"),
                 T(f"Recovery current of the PiN diode for three values of the softness; loop inductance {1e9 * v(d['inputs']['loop_inductance']):.0f} nH, assumed",
                   f"三种软度下 PiN 二极管的反向恢复电流；回路电感 {1e9 * v(d['inputs']['loop_inductance']):.0f} nH，假设值"),
                 T("Three triangles of recovery current below zero, all falling at the same rate from the zero crossing and all with the same "
                   "area. The snappy one reaches the deepest peak and returns to zero almost at once; the soft one has a shallower peak "
                   "and returns slowly. The steeper the return, the larger the voltage across the loop inductance.",
                   "零线以下的三个反向恢复电流三角形，过零后的下降速率相同，面积也相同。硬恢复的那个峰最深，几乎立刻回到零；"
                   "软恢复的那个峰较浅，回零也慢。回零越陡，回路电感上的电压越大。"))
    plot = Plot(fig, 40, 10, 380, 150, (-5.0, 70.0), (-72.0, 10.0))
    plot.grid([-60.0, -40.0, -20.0], [f"{MINUS}60", f"{MINUS}40", unit(f"{MINUS}20", "A")])
    for row, cls in zip(rows, ("s2", "s1", "s3")):
        wave = [p for p in ns(row["waveform"], "diode_current") if p[0] >= -5.0]
        plot.curve([(-5.0, 5.0 * v(d["inputs"]["di_dt"]) / 1e9)] + wave[1:], cls + " thick")
    plot.xticks([0, 20, 40, 60], ["0", "20", "40", "60 ns"])
    fig.cursor = size("small") * 0.8
    names = (T("snappy", "硬恢复"), T("as assumed", "假设值"), T("soft", "软恢复"))
    fig.legend([("line", cls, T(f"{name}, softness {v(row['softness']):.1f}: spike {v(row['overvoltage_at_snap_off']):.0f} V",
                                f"{name}，软度 {v(row['softness']):.1f}：尖峰 {v(row['overvoltage_at_snap_off']):.0f} V"))
                for row, cls, name in zip(rows, ("s2", "s1", "s3"), names)])
    return fig


def fig_diode_forward() -> Figure:
    d = diode()
    load = v(d["inputs"]["load_current"])
    kinds = (("pin", "s1", T("silicon PiN", "硅 PiN")), ("schottky", "s3", T("SiC Schottky", "SiC 肖特基")), ("body", "s2", T("MOSFET body diode", "MOSFET 体二极管")))
    fig = Figure(214, T("At the load current the PiN and the Schottky diode drop about the same, and the body diode about twice as much",
                        "在负载电流下，PiN 二极管和肖特基二极管的压降相近，体二极管的压降约为它们的两倍"),
                 T("Forward voltage against current of three assumed diodes; straight-line models", "三种假设二极管的正向电压随电流的变化；直线模型"),
                 T(f"Three straight lines of forward voltage against current from 0 to 40 A. At the load current of {load:.1f} A the silicon PiN "
                   f"diode drops {v(d['diodes']['pin']['forward_drop']):.2f} V, the silicon-carbide Schottky diode "
                   f"{v(d['diodes']['schottky']['forward_drop']):.2f} V and the body diode of the MOSFET {v(d['diodes']['body']['forward_drop']):.2f} V.",
                   f"电流从 0 到 40 A 时正向电压的三条直线。在 {load:.1f} A 的负载电流下，硅 PiN 二极管压降 {v(d['diodes']['pin']['forward_drop']):.2f} V，"
                   f"碳化硅肖特基二极管 {v(d['diodes']['schottky']['forward_drop']):.2f} V，MOSFET 体二极管 {v(d['diodes']['body']['forward_drop']):.2f} V。"))
    plot = Plot(fig, 40, 10, 380, 150, (0.0, 40.0), (0.0, 4.6))
    plot.grid([1.0, 2.0, 3.0, 4.0], ["1", "2", "3", unit("4", "V")])
    plot.xaxis()
    plot.fig.line(plot.px(load), plot.y, plot.px(load), plot.y + plot.h, "sec dot")
    plot.label(load, 4.6, f"{load:.1f} A" if narrow() else T(f"load current {load:.1f} A", f"负载电流 {load:.1f} A"), "start", dx=6, dy=12, cls="s secf")
    for key, cls, _ in kinds:
        plot.curve([(v(r["current"]), v(r[key])) for r in d["forward"]], cls + " thick")
        plot.marker(load, v(d["diodes"][key]["forward_drop"]), cls + "f")
    plot.xticks([0, 10, 20, 30, 40], ["0", "10", "20", "30", "40 A"])
    fig.cursor = size("small") * 0.8
    fig.legend([("line", cls, f"{name}: {v(d['diodes'][key]['forward_drop']):.2f} V") for key, cls, name in kinds])
    return fig


FIGURES = {
    "d4-recovery": fig_diode_recovery,
    "d4-switch": fig_diode_switch,
    "d4-energy": fig_diode_energy,
    "d4-snap": fig_diode_snap,
    "d4-forward": fig_diode_forward,
}

INTERACTIVE = {
    "d4-switch": {
        "parameter": {"id": "di-dt", "kind": "range", "label": lambda: T("Rate of rise of the switch current", "开关电流的上升率")},
        "steps": diode_lab.DI_DT_STEPS, "default": 1.0e9, "frame": fig_diode_switch, "describe": diode_switch_step,
    },
}
