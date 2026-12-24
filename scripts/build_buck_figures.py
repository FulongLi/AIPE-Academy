"""Draw the narrow editions of the three figures of the Buck design tutorial.

The tutorial (curriculum/03-converters/buck-converter.md) came from the AIPE website with three
wide figures, which stay as they were migrated (references/website-migration.json records them).
A phone needs the same content laid out for a narrow column, so this script draws it again in the
shared AIPE figure style:

    assets/migrated/buck/circuit-buck.narrow.svg
    assets/migrated/buck/buck-waveforms.narrow.svg
    assets/migrated/buck/feedback-loop.narrow.svg

    python scripts/build_buck_figures.py          # redraw
    python scripts/build_buck_figures.py --check  # fail if a committed figure is stale

Standard library only. The waveforms are those of the tutorial's nominal example in ideal steady
continuous conduction: 24 V to 12 V, 2.5 A, 150 uH, 100 kHz. Original drawings.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import figure_style as lib  # noqa: E402
from figure_style import Figure, Plot, n, size, sym, units  # noqa: E402

OUT = "assets/migrated/buck"
V_IN, V_OUT, I_OUT, L, F_SW = 24.0, 12.0, 2.5, 150e-6, 100e3
MINUS = "\u2212"


def capacitor(fig: Figure, x: float, y0: float, y1: float) -> None:
    mid = (y0 + y1) / 2.0
    fig.line(x, y0, x, mid - 3)
    fig.line(x, mid + 3, x, y1)
    fig.line(x - 8, mid - 3, x + 8, mid - 3)
    fig.line(x - 8, mid + 3, x + 8, mid + 3)


def diode(fig: Figure, x: float, y_from: float, y_to: float) -> None:
    """A diode on a vertical line; it conducts from y_from to y_to."""
    mid, s = (y_from + y_to) / 2.0, (1.0 if y_to > y_from else -1.0)
    fig.line(x, y_from, x, mid - 6 * s)
    fig.line(x, mid + 6 * s, x, y_to)
    fig.polygon([(x - 7, mid - 6 * s), (x + 7, mid - 6 * s), (x, mid + 6 * s)], "ink o")
    fig.line(x - 7, mid + 6 * s, x + 7, mid + 6 * s)


def inductor(fig: Figure, x0: float, x1: float, y: float, turns: int = 4) -> None:
    """Humps between x0 and x1 on a horizontal line."""
    r = (x1 - x0) / (2.0 * turns)
    path = f"M {n(x0)} {n(y)} " + " ".join(f"a {n(r)} {n(r)} 0 0 1 {n(2 * r)} 0" for _ in range(turns))
    fig.see(y - r, y)
    fig.add(f'<path d="{path}" class="ink"/>')


def fig_circuit() -> Figure:
    fig = Figure(200, "The buck converter", "Power stage with input capacitor and load",
                 "A circuit. A source V in with an input capacitor C1 across it. The switch Q1 leads from the positive rail to the "
                 "switch node. The diode D1 freewheels from the return to the switch node. The inductor L1 leads from the switch "
                 "node to the output, where the capacitor C2 and the load R1 connect to the return.")
    top, bottom = 44.0, 150.0
    mid = (top + bottom) / 2.0
    # source and input capacitor
    fig.line(34, top, 34, mid - 16)
    fig.circle(34, mid, 16)
    fig.line(34, mid + 16, 34, bottom)
    fig.line(29, mid - 7, 39, mid - 7)
    fig.line(34, mid - 12, 34, mid - 2)
    fig.line(29, mid + 8, 39, mid + 8)
    fig.text(56, mid + size("small") * 0.35, sym("V", "in"), "", "start", raw=True)
    fig.line(34, top, 150, top)
    fig.line(34, bottom, 410, bottom)
    capacitor(fig, 110, top, bottom)
    fig.node(110, top)
    fig.node(110, bottom)
    fig.text(122, mid + size("small") * 0.35, sym("C", "1"), "", "start", raw=True)
    # switch: a box with its name, between the rail and the switch node
    fig.rect(150, top - 14, 50, 28, "neutral f", 4)
    fig.text(175, top + size("text") * 0.35, sym("Q", "1"), "", "middle", raw=True)
    fig.line(200, top, 244, top)
    # freewheeling diode from the return up to the switch node
    diode(fig, 222, bottom, top)
    fig.node(222, bottom)
    fig.node(222, top, "s1f", units(3.4))
    fig.text(234, mid + size("small") * 0.35, sym("D", "1"), "", "start", raw=True)
    # inductor, output capacitor and load
    inductor(fig, 244, 308, top)
    fig.text(276, top - 8 - size("small") * 0.9, sym("L", "1"), "", "middle", raw=True)
    fig.line(308, top, 410, top)
    capacitor(fig, 344, top, bottom)
    fig.node(344, top)
    fig.node(344, bottom)
    fig.text(356, mid + size("small") * 0.35, sym("C", "2"), "", "start", raw=True)
    fig.line(410, top, 410, mid - 18)
    fig.rect(403, mid - 18, 14, 36, "neutral f", 2)
    fig.line(410, mid + 18, 410, bottom)
    fig.text(397, mid + size("small") * 0.35, sym("R", "1"), "", "end", raw=True)
    fig.cursor = size("small") * 0.2
    fig.legend([("dot", "s1f", "switch node")])
    return fig


def fig_waveforms() -> Figure:
    period, duty = 1.0 / F_SW, V_OUT / V_IN
    ripple = (V_IN - V_OUT) * duty * period / L
    low, high = I_OUT - ripple / 2.0, I_OUT + ripple / 2.0
    fig = Figure(420, "The gate sets the inductor voltage, the voltage sets the current slope",
                 "Two switching periods of the nominal example; time in microseconds",
                 f"Four traces over two periods of 10 microseconds. The gate signal is on for the first half of each period. The "
                 f"inductor voltage is {V_IN - V_OUT:.0f} V while the switch is on and minus {V_OUT:.0f} V while it is off. The "
                 f"inductor current rises from {low:.1f} A to {high:.1f} A and falls back, without a jump. The capacitor current "
                 f"is the same triangle around zero, between minus {ripple / 2:.1f} A and {ripple / 2:.1f} A.")
    us = 1e6
    edges = [0.0, duty * period, period, period + duty * period, 2.0 * period]
    rows = (("gate", (-0.15, 1.15), [0, 1], ["off", "on"], [(0, 1), (edges[1] * us, 0), (edges[2] * us, 1), (edges[3] * us, 0), (edges[4] * us, 0)], True),
            ("inductor voltage in volts", (-16.0, 16.0), [-12, 0, 12], [MINUS + "12", "", "12"],
             [(0, 12), (edges[1] * us, -12), (edges[2] * us, 12), (edges[3] * us, -12), (edges[4] * us, -12)], True),
            ("inductor current in amperes", (2.2, 2.8), [2.3, 2.5, 2.7], ["2.3", "", "2.7"],
             [(0, low), (edges[1] * us, high), (edges[2] * us, low), (edges[3] * us, high), (edges[4] * us, low)], False),
            ("capacitor current in amperes", (-0.3, 0.3), [-0.2, 0, 0.2], [MINUS + "0.2", "", "0.2"],
             [(0, -ripple / 2), (edges[1] * us, ripple / 2), (edges[2] * us, -ripple / 2), (edges[3] * us, ripple / 2), (edges[4] * us, -ripple / 2)], False))
    last = None
    for k, (name, yr, ticks, labels, points, stepped) in enumerate(rows):
        y = 26.0 + 98.0 * k
        fig.text(6, y - 14, name, "s secf")
        plot = Plot(fig, 40, y, 380, 56, (0.0, 20.0), yr)
        plot.grid(ticks, labels, zero=False)
        for edge in edges[1:-1]:
            fig.line(plot.px(edge * us), plot.y, plot.px(edge * us), plot.y + plot.h, "sec dot thin")
        if stepped:
            plot.steps(points, "s1 thick")
        else:
            plot.curve(points, "s1 thick")
        last = plot
    last.xticks([0, 5, 10, 15, 20], ["0", "5", "10", "15", "20 \u03bcs"])
    fig.cursor = size("small") * 0.9
    fig.note(f"Ideal steady continuous conduction: {V_IN:.0f} V to {V_OUT:.0f} V, {I_OUT:.1f} A, {L * 1e6:.0f} \u03bcH, {F_SW / 1e3:.0f} kHz.")
    return fig


def box(fig: Figure, x: float, y: float, w: float, h: float, lines: list[str]) -> None:
    fig.rect(x, y, w, h, "neutral f", 6)
    step = size("small") * 1.3
    start = y + h / 2 - step * (len(lines) - 1) / 2 + size("text") * 0.35
    for k, line in enumerate(lines):
        fig.text(x + w / 2, start + k * step, line, "" if k == 0 else "s secf", "middle", raw=True)


def fig_feedback() -> Figure:
    fig = Figure(230, "Feedback: compare, correct, actuate, measure", "The voltage loop of the converter as blocks",
                 "A loop of blocks. The reference and the measured output meet at a summing point, which forms the error. The "
                 "error passes through the controller, the pulse-width modulator and the power stage to the output voltage. "
                 "A sensor returns the output to the summing point with a negative sign.")
    y = 70.0
    fig.arrow(36, y - 46, 36, y - 11)
    fig.text(46, y - 32, "reference", "s")
    fig.circle(36, y, 11)
    fig.text(36, y + size("small") * 0.35, "+", "s", "middle")
    fig.arrow(47, y, 64, y)
    box(fig, 64, y - 26, 100, 52, ["controller", sym("G", "c") + "(s)"])
    fig.arrow(164, y, 180, y)
    box(fig, 180, y - 26, 86, 52, ["PWM", "duty cycle"])
    fig.arrow(266, y, 282, y)
    box(fig, 282, y - 26, 110, 52, ["power stage", sym("G", "vd") + "(s)"])
    fig.arrow(392, y, 434, y)
    fig.text(434, y - 10, sym("v", "o"), "", "end", raw=True)
    fig.node(412, y)
    low = y + 92.0
    fig.line(412, y, 412, low)
    fig.arrow(412, low, 286, low)
    box(fig, 190, low - 26, 96, 52, ["sensor", "H(s)"])
    fig.line(190, low, 36, low)
    fig.arrow(36, low, 36, y + 11)
    fig.text(46, y + 30, MINUS, "s")
    fig.text(46, low - 8, "measured output", "s secf")
    fig.cursor = size("small") * 0.3
    fig.note("All gains and signs include scaling. Delay, saturation and anti-windup belong to the implementation.")
    return fig


FIGURES = {
    "circuit-buck": fig_circuit,
    "buck-waveforms": fig_waveforms,
    "feedback-loop": fig_feedback,
}


def build() -> dict[str, str]:
    """The narrow edition of each figure: relative path -> SVG text."""
    lib.set_edition("narrow")
    outputs = {f"{OUT}/{name}.narrow.svg": function().render() for name, function in FIGURES.items()}
    lib.set_edition("wide")
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="fail if a committed figure differs from the drawing code")
    args = parser.parse_args()
    outputs = build()
    stale = []
    for relative, text in outputs.items():
        target = ROOT / relative
        if args.check:
            if not target.exists() or target.read_text(encoding="utf-8") != text:
                stale.append(relative)
        else:
            target.write_text(text, encoding="utf-8", newline="\n")
    extra = sorted(p.name for p in (ROOT / OUT).glob("*.narrow.svg") if f"{OUT}/{p.name}" not in outputs)
    if args.check and (stale or extra):
        parser.error(f"Stale or unexpected figures: {', '.join(stale + extra)}; run python scripts/build_buck_figures.py")
    print(f"{len(outputs)} figures in {OUT}")


if __name__ == "__main__":
    main()
