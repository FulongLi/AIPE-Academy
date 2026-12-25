"""Draw the figures of the Buck design tutorial that this repository draws itself.

The tutorial (curriculum/03-converters/buck-converter.md) came from the AIPE website with three wide figures
(references/website-migration.json records them). A phone needs the same content laid out for a narrow column, and
every schematic and block diagram of the course is drawn by one hand, so this script draws, in the shared AIPE
figure style and with the drawing kits:

    assets/migrated/buck/circuit-buck.svg          and its .narrow twin   (scripts/schematic_kit.py)
    assets/migrated/buck/feedback-loop.svg         and its .narrow twin   (scripts/block_kit.py)
    assets/migrated/buck/buck-waveforms.narrow.svg                        (the wide file stays as it was migrated)

    python scripts/build_buck_figures.py          # redraw, and write the hashes of the two redrawn files into the migration record
    python scripts/build_buck_figures.py --check  # fail if a committed figure or the record is stale

Standard library only. The waveforms are those of the tutorial's nominal example in ideal steady
continuous conduction: 24 V to 12 V, 2.5 A, 150 uH, 100 kHz. Original drawings.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import figure_style as lib  # noqa: E402
from figure_style import Figure, Plot, n, size, sym, units  # noqa: E402
from block_kit import BlockDiagram  # noqa: E402
from schematic_kit import Schematic  # noqa: E402

OUT = "assets/migrated/buck"
V_IN, V_OUT, I_OUT, L, F_SW = 24.0, 12.0, 2.5, 150e-6, 100e3
MINUS = "\u2212"


def fig_circuit() -> Figure:
    fig = Figure(200, "The buck converter", "Power stage with input capacitor and load",
                 "A circuit. A source V in with an input capacitor C1 across it. The switch Q1 leads from the positive rail to the "
                 "switch node. The diode D1 freewheels from the return to the switch node. The inductor L1 leads from the switch "
                 "node to the output, where the capacitor C2 and the load R1 connect to the return.")
    sch = Schematic(fig, y=14.0)
    source = sch.part("source_dc", (2, 6), label=sym("V", "in"), side="left")
    c_in = sch.part("capacitor", (7, 6), label=sym("C", "1"))
    q = sch.part("mosfet", (14, 2), label=sym("Q", "1"))
    d = sch.part("diode", (14, 10), label=sym("D", "1"))
    coil = sch.part("inductor", (19, 6), "left", label=sym("L", "1"))
    c_out = sch.part("capacitor", (25, 9), label=sym("C", "2"), side="left")
    load = sch.part("resistor", (30, 9), label=sym("R", "1"))
    sch.part("ground", (10.5, 12))
    sch.wire(source.pin("p"), (2, 0), q.pin("d"))
    sch.wire(source.pin("n"), (2, 12), (30, 12), load.pin("b"))
    sch.wire(c_in.pin("a"), (7, 0))
    sch.wire(c_in.pin("b"), (7, 12))
    sch.wire(q.pin("s"), d.pin("k"))
    sch.wire(sch.node((14, 6), "s1"), coil.pin("a"))
    sch.wire(coil.pin("b"), (30, 6), load.pin("a"))
    sch.wire((25, 6), c_out.pin("a"))
    sch.wire(c_out.pin("b"), (25, 12))
    sch.draw()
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


def fig_feedback() -> Figure:
    fig = Figure(150, "Feedback: compare, correct, actuate, measure", "The voltage loop of the converter as blocks",
                 "A loop of blocks. The reference and the measured output meet at a summing point, which forms the error. The "
                 "error passes through the controller, the pulse-width modulator and the power stage to the output voltage. "
                 "A sensor returns the output to the summing point with a negative sign.")
    bd = BlockDiagram(fig, y=40.0)
    bd.signal(sym("v", "ref"))
    error = bd.sum(below=MINUS)
    bd.block("controller", sym("G", "c") + "(s)")
    bd.block("PWM", "duty cycle")
    bd.block("power stage", sym("G", "vd") + "(s)")
    bd.signal(sym("v", "o"))
    bd.feedback(to=error, via=[("sensor", "H(s)")], label="measured output")
    bd.draw()
    fig.cursor = size("small") * 0.3
    fig.note("All gains and signs include scaling. Delay, saturation and anti-windup belong to the implementation.")
    return fig


FIGURES = {
    "circuit-buck": fig_circuit,
    "buck-waveforms": fig_waveforms,
    "feedback-loop": fig_feedback,
}


WIDE_TOO = ("circuit-buck", "feedback-loop")  # redrawn in both editions; the waveforms keep their migrated wide file


def build() -> dict[str, str]:
    """Every file this script draws: relative path -> SVG text."""
    outputs = {}
    lib.set_edition("narrow")
    outputs.update({f"{OUT}/{name}.narrow.svg": function().render() for name, function in FIGURES.items()})
    lib.set_edition("wide")
    outputs.update({f"{OUT}/{name}.svg": FIGURES[name]().render() for name in WIDE_TOO})
    return outputs


RECORD = "references/website-migration.json"


def record(outputs: dict[str, str]) -> str:
    """The migration record with the hashes of the two redrawn files as this script draws them now."""
    data = json.loads((ROOT / RECORD).read_text(encoding="utf-8"))
    for asset in data["entries"][0]["assets"]:
        if asset["destination"] in outputs:
            asset["sha256"] = hashlib.sha256(outputs[asset["destination"]].encode("utf-8")).hexdigest()
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="fail if a committed figure differs from the drawing code")
    args = parser.parse_args()
    outputs = build()
    stale = []
    if args.check and (ROOT / RECORD).read_text(encoding="utf-8") != record(outputs):
        stale.append(RECORD)
    if not args.check:
        (ROOT / RECORD).write_text(record(outputs), encoding="utf-8", newline="\n")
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
