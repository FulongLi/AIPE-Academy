"""Circuit schematics for lesson figures: symbols on a grid, wires at right angles, labels that keep clear.

Every schematic of a lesson is drawn through this module, never by hand-placed lines. A figure script says which
parts stand where on a grid and which points the wires join; the kit draws the symbols, puts a dot where three
or more connections meet, finds a place for every label and refuses a drawing that breaks a rule.

    sch = Schematic(fig, y=30)                         # grid line 0 at canvas height 30; size and place are fitted
    q = sch.part("mosfet", (10, 4), label=sym("Q", "1"))
    l = sch.part("inductor", (15, 6), "left", label=sym("L"))
    sch.wire(q.pin("s"), (10, 6), l.pin("a"))
    sch.draw()

Where it comes from. The symbols of circuits are those of the CC0 sheet "Electric Symbols for Inkscape" (Paderborn
University, LEA), taken as outlines into schematic_symbols.json by scripts/tools/extract_schematic_symbols.py; the
symbols of single-line diagrams, machines and sources of energy are this module's own drawings (CUSTOM). The rules
are those of AIPE Sketcher (docs/layout-rules.md, MIT), carried out here by the author's placement and checked by the kit:

    grid          every terminal, corner and label anchor lies on the half step; a two-terminal symbol is 4 steps long
    spacing       bodies keep one step apart; parts in series 2 steps, parts on one node 4, legs of a bridge at one pitch
    main path     the power path runs along one horizontal line; what hangs from it (a shunt, a leg) stands upright
    wires         horizontal and vertical only; none passes through a body; none ends in the air
    junctions     a filled dot where three or more connections meet, nothing where two wires merely cross
    terminals     an open circle for a port that leaves the drawing, with the wire ending on its rim
    labels        beside their part, on the side the kind prefers; never on a body, a wire, a dot or another label
    busbars       a thick bar on which a wire may end at any grid point, and is then connected; a wire that meets a
                  bar ends there: none crosses it or lies on it, and a bar passes through no body
    inside        the letters of a machine and the marks of a converter are text of the figure's size: they must fit
                  their symbol at the scale the drawing gets, or the drawing is refused

House style: ink strokes, secondary ink for what is inactive, a series colour only for what the colour means (a
conducting path, a phase), one accent for the element the figure is about. See scripts/figure_style.py.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import figure_style as lib
from block_kit import text_width as fitted_width  # by the width of each character: for text that must fit a shape
from figure_style import WIDTH, Figure, n, size, text_width, units

SYMBOLS = json.loads(Path(__file__).with_name("schematic_symbols.json").read_text(encoding="utf-8"))["symbols"]

# The kit's own symbols, in the unit of the sheet (one grid step) and to its conventions: 4 steps between the
# terminals of a two-terminal part. The sheet's switches are 3 steps long and lie flat, so the ideal switch of the
# lessons is drawn here; the source marks follow AIPE Sketcher, which adds them over the sheet's plain circle.
SWITCH_GAP = 1.0
SINE = "M-0.55 0 C-0.37 -0.62 -0.18 -0.62 0 0 C0.18 0.62 0.37 0.62 0.55 0"
CUSTOM = {
    "switch_open": {"pins": {"a": [0.0, -2.0], "b": [0.0, 2.0]}, "box": [-0.3, -2.0, 1.0, 2.0], "outline": [
        {"d": "M0 -2 L0 -1"}, {"d": "M0 2 L0 1"}, {"d": "M0 1 L0.95 -0.75"}], "dots": [[0.0, -1.0], [0.0, 1.0]]},
    "switch_closed": {"pins": {"a": [0.0, -2.0], "b": [0.0, 2.0]}, "box": [-0.3, -2.0, 1.0, 2.0], "outline": [
        {"d": "M0 -2 L0 -1"}, {"d": "M0 2 L0 1"}, {"d": "M0 1 L0 -1"}], "dots": [[0.0, -1.0], [0.0, 1.0]]},
    "source_dc": {"base": "source", "pins": {"p": [0.0, -2.0], "n": [0.0, 2.0]}, "outline": [
        {"d": "M-0.3 -0.45 L0.3 -0.45"}, {"d": "M0 -0.75 L0 -0.15"}, {"d": "M-0.3 0.45 L0.3 0.45"}]},
    "source_ac": {"base": "source", "pins": {"p": [0.0, -2.0], "n": [0.0, 2.0]}, "outline": [{"d": SINE}]},
    "source_current": {"base": "source", "pins": {"p": [0.0, -2.0], "n": [0.0, 2.0]}, "outline": [
        {"d": "M0 0.6 L0 -0.3"}, {"d": "M0 -0.65 L-0.24 -0.2 L0.24 -0.2 Z", "fill": True, "stroke": False}]},
    # A voltage that steps, for a transient: the size and the instant of the step are said by its label.
    "source_step": {"base": "source", "pins": {"p": [0.0, -2.0], "n": [0.0, 2.0]}, "outline": [
        {"d": "M-0.55 0.35 L-0.05 0.35 L-0.05 -0.35 L0.55 -0.35"}]},
}
DIAMOND = [{"d": "M0 -2 L0 -1"}, {"d": "M0 1 L0 2"}, {"d": "M0 -1 L1 0 L0 1 L-1 0 Z"}]
MINUS_MARK, PLUS_MARK = "M-1.6 {y} L-1.1 {y}", "M-1.35 {a} L-1.35 {b}"
CUSTOM.update({
    # A dependent (controlled) source is a diamond; what it depends on is said by its label.
    "source_controlled_v": {"pins": {"p": [0.0, -2.0], "n": [0.0, 2.0]}, "box": [-1.0, -2.0, 1.0, 2.0], "outline": DIAMOND + [
        {"d": "M-0.25 -0.4 L0.25 -0.4"}, {"d": "M0 -0.65 L0 -0.15"}, {"d": "M-0.25 0.4 L0.25 0.4"}]},
    "source_controlled_i": {"pins": {"p": [0.0, -2.0], "n": [0.0, 2.0]}, "box": [-1.0, -2.0, 1.0, 2.0], "outline": DIAMOND + [
        {"d": "M0 0.55 L0 -0.2"}, {"d": "M0 -0.6 L-0.22 -0.18 L0.22 -0.18 Z", "fill": True, "stroke": False}]},
    # The sheet's operational amplifier has no signs; they are added here, the inverting input above or below.
    "opamp": {"base": "opamp_body", "pins": {"n": [-2.0, -1.0], "p": [-2.0, 1.0], "out": [2.0, 0.0]}, "outline": [
        {"d": MINUS_MARK.format(y=-1)}, {"d": MINUS_MARK.format(y=1)}, {"d": PLUS_MARK.format(a=0.75, b=1.25)}]},
    "opamp_plus_above": {"base": "opamp_body", "pins": {"p": [-2.0, -1.0], "n": [-2.0, 1.0], "out": [2.0, 0.0]}, "outline": [
        {"d": MINUS_MARK.format(y=1)}, {"d": MINUS_MARK.format(y=-1)}, {"d": PLUS_MARK.format(a=-1.25, b=-0.75)}]},
    # Two coupled windings without a core: the ideal transformer of an averaged model, a coupled inductor.
    "transformer_ideal": {"base": "transformer", "drop_core": True, "pins": SYMBOLS["transformer"]["pins"], "outline": []},
})


def _n(value: float) -> str:
    text = f"{value:.3f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def circle(cx: float, cy: float, r: float) -> str:
    """A circle as four curves, the way the sheet draws the circle of a source."""
    k = 0.552 * r
    spots = [f"{_n(cx + x)} {_n(cy + y)}" for x, y in ((r, 0), (r, k), (k, r), (0, r), (-k, r), (-r, k), (-r, 0), (-r, -k), (-k, -r), (0, -r), (k, -r), (r, -k), (r, 0))]
    return f"M{spots[0]} " + " ".join("C" + " ".join(spots[i:i + 3]) for i in (1, 4, 7, 10))


def ray(x0: float, y0: float, x1: float, y1: float, head: float = 0.42) -> list[dict]:
    """A short arrow: its line and a filled head at (x1, y1)."""
    length = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    bx, by = x1 - head * ux, y1 - head * uy
    return [{"d": f"M{_n(x0)} {_n(y0)} L{_n(bx)} {_n(by)}"},
            {"d": f"M{_n(x1)} {_n(y1)} L{_n(bx - 0.4 * head * uy)} {_n(by + 0.4 * head * ux)} L{_n(bx + 0.4 * head * uy)} {_n(by - 0.4 * head * ux)} Z",
             "fill": True, "stroke": False}]


def blade(angle: float, hub: tuple[float, float] = (0.0, 3.8), length: float = 1.7) -> dict:
    """One blade of a wind turbine: a slender outline from the hub to its tip, `angle` in degrees."""
    ux, uy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    spots = [(hub[0] + 0.2 * ux - 0.13 * uy, hub[1] + 0.2 * uy + 0.13 * ux), (hub[0] + length * ux, hub[1] + length * uy),
             (hub[0] + 0.2 * ux + 0.13 * uy, hub[1] + 0.2 * uy - 0.13 * ux)]
    return {"d": "M" + " L".join(f"{_n(x)} {_n(y)}" for x, y in spots) + " Z"}


# Single-line diagrams, machines and sources of energy: this repository's own drawings, made of lines, circles and
# text to the conventions of electrical drawings. What stands inside a symbol is chosen by the figure script:
#   letters    one to three letters of a machine and, on a second line, the kind of its supply
#   marks      the kind of supply on either side of a converter
#   windings   how each winding of a transformer is connected, drawn upright whichever way the symbol lies
SUPPLY = ("=", "~", "3~")
WINDINGS = {
    "star": [{"d": "M0 0.05 L0 0.5"}, {"d": "M0 0.05 L-0.4 -0.28"}, {"d": "M0 0.05 L0.4 -0.28"}],
    "star_earthed": [{"d": "M0 -0.2 L0 0.22"}, {"d": "M0 -0.2 L-0.38 -0.5"}, {"d": "M0 -0.2 L0.38 -0.5"},
                     {"d": "M-0.32 0.22 L0.32 0.22"}, {"d": "M-0.2 0.37 L0.2 0.37"}, {"d": "M-0.08 0.52 L0.08 0.52"}],
    "delta": [{"d": "M0 -0.42 L0.42 0.3 L-0.42 0.3 Z"}],
}
LEADS = [{"d": "M0 -2 L0 -1.75"}, {"d": "M0 1.75 L0 2"}]  # of a body three and a half steps across
LIGHT = ray(-2.3, -1.45, -1.45, -0.8) + ray(-2.3, -0.55, -1.45, 0.1)
CUSTOM.update({
    # A rotating machine. Single-line form: one terminal, the circle hanging from it. Circuit form: two terminals,
    # with the brushes of a DC machine where they are wanted. The letters inside are given with `inside`.
    "machine": {"pins": {"t": [0.0, 0.0]}, "box": [-1.75, 0.0, 1.75, 3.75], "outline": [{"d": "M0 0 L0 0.25"}, {"d": circle(0, 2, 1.75)}],
                "inside": {"takes": "letters", "at": [[0.0, 2.0]], "r": 1.75}, "hub": [0.0, 2.0, 1.75]},
    "machine_circuit": {"pins": {"a": [0.0, -2.0], "b": [0.0, 2.0]}, "box": [-1.75, -2.0, 1.75, 2.0], "outline": LEADS + [{"d": circle(0, 0, 1.75)}],
                        "inside": {"takes": "letters", "at": [[0.0, 0.0]], "r": 1.75}, "hub": [0.0, 0.0, 1.75]},
    # A machine with a wound rotor that is brought out, such as a doubly-fed generator: the stator between `a` and `b`,
    # the rotor winding an inner circle with its own terminal `r` at the side.
    "machine_wound": {"pins": {"a": [0.0, -2.0], "b": [0.0, 2.0], "r": [2.0, 0.0]}, "box": [-1.75, -2.0, 2.0, 2.0],
                      "outline": LEADS + [{"d": circle(0, 0, 1.75)}, {"d": circle(0, 0, 1.15)}, {"d": "M1.15 0 L2 0"}],
                      "inside": {"takes": "letters", "at": [[0.0, 0.0]], "r": 1.15}, "hub": [0.0, 0.0, 1.75]},
    "machine_dc": {"pins": {"a": [0.0, -2.0], "b": [0.0, 2.0]}, "box": [-1.75, -2.0, 1.75, 2.0], "outline": [
        {"d": circle(0, 0, 1.75)}, {"d": "M-0.45 -2 L0.45 -2 L0.45 -1.72 L-0.45 -1.72 Z", "fill": True},
        {"d": "M-0.45 1.72 L0.45 1.72 L0.45 2 L-0.45 2 Z", "fill": True}],
                   "inside": {"takes": "letters", "at": [[0.0, 0.0]], "r": 1.75}, "hub": [0.0, 0.0, 1.75]},
    # Transformers of a single-line diagram: one circle for each winding.
    "transformer_2w": {"pins": {"p": [0.0, -2.0], "s": [0.0, 2.0]}, "box": [-1.25, -2.0, 1.25, 2.0],
                       "outline": [{"d": circle(0, -0.75, 1.25)}, {"d": circle(0, 0.75, 1.25)}],
                       "inside": {"takes": "windings", "at": [[0.0, -1.2], [0.0, 1.2]]}},
    "transformer_3w": {"pins": {"p": [0.0, -2.0], "s": [-1.0, 2.0], "t": [1.0, 2.0]}, "box": [-2.25, -2.0, 2.25, 2.0],
                       "outline": [{"d": circle(0, -0.75, 1.25)}, {"d": circle(-1, 0.75, 1.25)}, {"d": circle(1, 0.75, 1.25)}],
                       "inside": {"takes": "windings", "at": [[0.0, -1.25], [-1.3, 1.05], [1.3, 1.05]]}},
    # Switchgear and what hangs from a line.
    "breaker": {"pins": {"a": [0.0, -2.0], "b": [0.0, 2.0]}, "box": [-0.6, -2.0, 0.6, 2.0], "outline": [
        {"d": "M0 -2 L0 -0.6"}, {"d": "M0 0.6 L0 2"}, {"d": "M-0.6 -0.6 L0.6 -0.6 L0.6 0.6 L-0.6 0.6 Z"}]},
    # The same breaker open: the line stops short of the square on the side of `b`, and its contact stands swung aside.
    "breaker_open": {"pins": {"a": [0.0, -2.0], "b": [0.0, 2.0]}, "box": [-0.6, -2.0, 1.0, 2.0], "outline": [
        {"d": "M0 -2 L0 -0.6"}, {"d": "M-0.6 -0.6 L0.6 -0.6 L0.6 0.6 L-0.6 0.6 Z"}, {"d": "M0 2 L0 1.4"}, {"d": "M0 1.4 L0.95 0.95"}]},
    "disconnector": {"pins": {"a": [0.0, -2.0], "b": [0.0, 2.0]}, "box": [-0.45, -2.0, 0.9, 2.0], "outline": [
        {"d": "M0 -2 L0 -0.8"}, {"d": "M-0.45 -0.8 L0.45 -0.8"}, {"d": "M0 2 L0 0.8"}, {"d": "M0 0.8 L0.85 -0.65"}]},
    "impedance": {"pins": {"a": [0.0, -2.0], "b": [0.0, 2.0]}, "box": [-0.4, -2.0, 0.4, 2.0], "outline": [
        {"d": "M0 -2 L0 -1.25"}, {"d": "M0 1.25 L0 2"}, {"d": "M-0.4 -1.25 L0.4 -1.25 L0.4 1.25 L-0.4 1.25 Z"}]},
    "ct": {"pins": {"a": [0.0, -2.0], "b": [0.0, 2.0], "s": [1.0, 0.0]}, "box": [-0.6, -2.0, 1.0, 2.0], "outline": [
        {"d": "M0 -2 L0 2"}, {"d": circle(0, 0, 0.6)}, {"d": "M0.6 0 L1 0"}]},
    "load": {"pins": {"t": [0.0, 0.0]}, "box": [-0.4, 0.0, 0.4, 2.0], "outline": ray(0, 0, 0, 2, 0.8)},
    "grid": {"pins": {"t": [0.0, 0.0]}, "box": [-1.0, 0.0, 1.0, 2.5], "outline": [
        {"d": "M0 0 L0 0.5"}, {"d": "M-1 0.5 L1 0.5 L1 2.5 L-1 2.5 Z"}, {"d": "M-1 1.5 L0 0.5"}, {"d": "M-1 2.5 L1 0.5"}, {"d": "M0 2.5 L1 1.5"},
        {"d": "M0 0.5 L1 1.5"}, {"d": "M-1 0.5 L1 2.5"}, {"d": "M-1 1.5 L0 2.5"}]},
    "converter": {"pins": {"a": [0.0, -2.0], "b": [0.0, 2.0]}, "box": [-1.75, -2.0, 1.75, 2.0], "outline": LEADS + [
        {"d": "M-1.75 -1.75 L1.75 -1.75 L1.75 1.75 L-1.75 1.75 Z"}, {"d": "M-1.75 -1.75 L1.75 1.75"}],
                  "inside": {"takes": "marks", "at": [[1.75, -1.75], [-1.75, 1.75]]}},
    # Sources of energy. The light falls on the side of the first two arrows; `mirror=True` puts it on the other.
    "pv_cell": {"pins": {"p": [0.0, -2.0], "n": [0.0, 2.0]}, "box": [-2.3, -2.0, 0.9, 2.0], "outline": [
        {"d": "M0 -2 L0 -0.9"}, {"d": "M0 0.9 L0 2"}, {"d": "M-0.9 -0.9 L0.9 -0.9 L0.9 0.9 L-0.9 0.9 Z"}, {"d": "M-0.9 -0.9 L0 0 L0.9 -0.9"}] + LIGHT},
    "pv_module": {"pins": {"p": [0.0, -2.0], "n": [0.0, 2.0]}, "box": [-2.3, -2.0, 1.1, 2.0], "outline": [
        {"d": "M0 -2 L0 -1.5"}, {"d": "M0 1.5 L0 2"}, {"d": "M-1.1 -1.5 L1.1 -1.5 L1.1 1.5 L-1.1 1.5 Z"}, {"d": "M-1.1 -1.5 L0 -0.4 L1.1 -1.5"},
        {"d": "M-1.1 0.2 L1.1 0.2"}, {"d": "M-1.1 0.85 L1.1 0.85"}, {"d": "M0 0.2 L0 1.5"}] + LIGHT},
    "battery_cell": {"pins": {"p": [0.0, -2.0], "n": [0.0, 2.0]}, "box": [-0.8, -2.0, 0.8, 2.0], "outline": [
        {"d": "M0 -2 L0 -0.2"}, {"d": "M0 0.2 L0 2"}, {"d": "M-0.8 -0.2 L0.8 -0.2"}, {"d": "M-0.4 0.2 L0.4 0.2"}]},
    "battery": {"pins": {"p": [0.0, -2.0], "n": [0.0, 2.0]}, "box": [-0.8, -2.0, 0.8, 2.0], "outline": [
        {"d": "M0 -2 L0 -1"}, {"d": "M0 1 L0 2"}, {"d": "M-0.8 -1 L0.8 -1"}, {"d": "M-0.4 -0.6 L0.4 -0.6"}, {"d": "M-0.8 0.6 L0.8 0.6"},
        {"d": "M-0.4 1 L0.4 1"}, {"d": "M0 -0.4 L0 -0.2"}, {"d": "M0 -0.05 L0 0.15"}, {"d": "M0 0.3 L0 0.5"}]},
    # A wind turbine stands on its foot, so it is placed with orient "down": the terminal at the foot of the tower.
    "wind_turbine": {"pins": {"t": [0.0, 0.0]}, "box": [-1.5, 0.0, 1.5, 5.5], "stands": "down", "outline": [
        {"d": "M0 0 L0 3.6"}, {"d": circle(0, 3.8, 0.2)}, blade(90), blade(210), blade(330)]},
})
for _name, _spec in CUSTOM.items():
    if "base" in _spec:
        _base = SYMBOLS[_spec.pop("base")]
        _kept = [item for item in _base["outline"] if not (_spec.get("drop_core") and re.fullmatch(r"M(-?0(?:\.\d+)?) -?2 L\1 -?2", item["d"]))]
        _spec.pop("drop_core", None)
        _spec["box"], _spec["outline"] = _base["box"], _kept + _spec["outline"]
SYMBOLS.pop("opamp_body")  # only with its signs
KINDS = {**SYMBOLS, **CUSTOM}

# Where a label goes: beside an upright part, above a part that lies flat (AIPE Sketcher's label registry).
PREFERRED = {"mosfet": "right", "igbt": "right", "transformer": "above", "transformer_ideal": "above", "opamp": "above", "opamp_plus_above": "above"}
SIDES = ("right", "left", "above", "below")
TOKENS = re.compile(r"[MLCZ]|-?\d+(?:\.\d+)?")
LARGEST = {"wide": 13.0, "narrow": 15.0}  # canvas units of one grid step when the kit fits a drawing to the canvas
SMALLEST = 6.5
STEP = 0.5        # everything lies on the half step
CLEARANCE = 1.0   # between two bodies, in steps
SHAFT = 0.3       # between the two lines of a shaft, in steps
EPS = 1e-6

ROTATIONS = {"up": (1, 0, 0, 1), "right": (0, 1, -1, 0), "down": (-1, 0, 0, -1), "left": (0, -1, 1, 0)}


def on_grid(value: float) -> bool:
    return abs(value / STEP - round(value / STEP)) < 1e-6


class Part:
    """One symbol at a grid point. `orient` says where its first terminal points: up, right, down or left."""

    def __init__(self, kind: str, at: tuple[float, float], orient: str, mirror: bool, cls: str, inside: str | tuple = ()):
        if kind not in KINDS:
            raise ValueError(f"unknown symbol {kind!r}; the kit knows {', '.join(sorted(KINDS))}")
        if orient not in ROTATIONS:
            raise ValueError(f"orientation {orient!r}; one of {', '.join(ROTATIONS)}")
        self.kind, self.at, self.orient, self.mirror, self.cls = kind, at, orient, mirror, cls
        self.spec = KINDS[kind]
        if self.spec.get("stands", orient) != orient:
            raise ValueError(f"{kind} stands on its foot: place it with orient {self.spec['stands']!r}, its terminal at the foot")
        self.inside = self.holds((inside,) if isinstance(inside, str) else tuple(inside))
        self.pins = {name: self.place(p) for name, p in self.spec["pins"].items()}
        x0, y0, x1, y1 = self.spec["box"]
        corners = [self.place(p) for p in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))]
        self.box = (min(c[0] for c in corners), min(c[1] for c in corners), max(c[0] for c in corners), max(c[1] for c in corners))
        self.flat = orient in ("left", "right")

    def place(self, point) -> tuple[float, float]:
        x, y = point
        if self.mirror:
            x = -x
        a, b, c, d = ROTATIONS[self.orient]
        return (round(self.at[0] + a * x + c * y, 4), round(self.at[1] + b * x + d * y, 4))

    def pin(self, name: str) -> tuple[float, float]:
        if name not in self.pins:
            raise ValueError(f"{self.kind} has no terminal {name!r}; it has {', '.join(self.pins)}")
        return self.pins[name]

    def holds(self, inside: tuple) -> tuple:
        """What stands inside the symbol, as its kind takes it: letters, marks or the connections of windings."""
        rule = self.spec.get("inside")
        takes, places = (rule["takes"], len(rule["at"])) if rule else (None, 0)
        if takes is None and inside:
            raise ValueError(f"{self.kind} holds nothing inside")
        if takes == "letters" and not (1 <= len(inside) <= 2 and 1 <= len(inside[0]) <= 3 and all(line in SUPPLY for line in inside[1:])):
            raise ValueError(f"{self.kind} is named inside by one to three letters and, on a second line, one of {' '.join(SUPPLY)}")
        if takes == "marks" and not (len(inside) == places and all(mark in SUPPLY for mark in inside)):
            raise ValueError(f"{self.kind} carries two marks inside, each one of {' '.join(SUPPLY)}: that of its first terminal, then that of its second")
        if takes == "windings" and inside and not (len(inside) == places and all(mark is None or mark in WINDINGS for mark in inside)):
            raise ValueError(f"{self.kind} takes one connection for each of its {places} windings: None or one of {', '.join(WINDINGS)}")
        return inside


class Bus:
    """A busbar: a thick bar from `a` to `b` on which a wire may end at any grid point."""

    def __init__(self, a: tuple[float, float], b: tuple[float, float], cls: str = "ink"):
        self.a, self.b, self.cls = a, b, cls
        self.flat = abs(a[1] - b[1]) < EPS

    def point(self, along: float) -> tuple[float, float]:
        """The grid point so many steps from the bar's first end."""
        length = self.b[0] - self.a[0] + self.b[1] - self.a[1]
        if not (on_grid(along) and -EPS <= along <= length + EPS):
            raise ValueError(f"Schematic: the busbar at {self.a} is {length:g} steps long and has no grid point {along:g} steps along it")
        return (self.a[0] + along, self.a[1]) if self.flat else (self.a[0], self.a[1] + along)

    def touches(self, p) -> bool:
        return self.a[0] - EPS <= p[0] <= self.b[0] + EPS and self.a[1] - EPS <= p[1] <= self.b[1] + EPS


class Schematic:
    def __init__(self, fig: Figure, x: float | None = None, y: float = 20.0, g: float | None = None):
        """`y` is the canvas height of grid line 0. Without `g` the drawing is made as large as the canvas allows in
        the edition at hand, up to a size at which a symbol reads well, and centred; without `x` it is centred. The
        frames of an interactive figure give `g`, so that every frame has the same scale."""
        self.fig, self.x, self.y, self.g = fig, x, y, g
        self.parts: list[Part] = []
        self.wires: list[tuple[list[tuple[float, float]], str]] = []
        self.labels: list[dict] = []
        self.terminals: list[dict] = []
        self.boxes: list[dict] = []
        self.frames: list[dict] = []
        self.accents: list[Part] = []
        self.open_pins: set[tuple[float, float]] = set()
        self.marks: dict[tuple[float, float], str] = {}
        self.arrows: list[dict] = []
        self.measures: list[dict] = []
        self.bands: list[tuple[float, float, float, float]] = []
        self.meshes: list[dict] = []
        self.buses: list[Bus] = []
        self.shafts: list[dict] = []
        self.drawn = False

    # ---- canvas
    def cx(self, gx: float) -> float:
        return self.x + gx * self.g

    def cy(self, gy: float) -> float:
        return self.y + gy * self.g

    # ---- what a figure script says
    def part(self, kind: str, at, orient: str = "up", *, label: str | None = None, value: str | None = None, cls: str = "ink",
             mirror: bool = False, side: str | None = None, accent: bool = False, open_pins: tuple[str, ...] = (),
             label_cls: str = "", inside: str | tuple = ()) -> Part:
        """A symbol with its reference point at a grid point. `label` and `value` are markup (figure_style.sym);
        `inside` is what the figure script chooses to stand inside the symbol: the letters of a machine ("M", or
        ("IM", "3~")), the two marks of a converter (("=", "3~")), the connections of a transformer's windings."""
        part = Part(kind, tuple(at), orient, mirror, cls, inside)
        self.parts.append(part)
        if accent:
            self.accents.append(part)
        for name in open_pins:
            self.open_pins.add(part.pin(name))
        if kind in ("mosfet", "igbt", "thyristor") and not open_pins:
            self.open_pins.add(part.pin("g"))  # a gate may stay open in a drawing of the power circuit
        if label or value:
            lines = [text for text in (label, value) if text]
            preferred = side or PREFERRED.get(kind) or ("above" if part.flat else "right")
            self.labels.append({"lines": lines, "box": part.box, "preferred": preferred, "what": f"{kind} at {part.at}", "cls": label_cls})
        return part

    def wire(self, *points, cls: str = "ink") -> None:
        """A wire through grid points; each piece is horizontal or vertical."""
        points = [tuple(p) for p in points]
        if len(points) < 2:
            raise ValueError("a wire needs two points")
        for a, b in zip(points, points[1:]):
            if abs(a[0] - b[0]) > EPS and abs(a[1] - b[1]) > EPS:
                raise ValueError(f"the wire from {a} to {b} is neither horizontal nor vertical")
            if a == b:
                raise ValueError(f"the wire has the point {a} twice in a row")
        self.wires.append((points, cls))

    def terminal(self, at, label: str | None = None, side: str = "right", cls: str = "ink") -> tuple[float, float]:
        """An open circle for a port that leaves the drawing; a wire ends on its rim."""
        self.terminals.append({"at": tuple(at), "cls": cls})
        if label:
            r = 0.3
            self.labels.append({"lines": [label], "box": (at[0] - r, at[1] - r, at[0] + r, at[1] + r), "preferred": side, "what": f"terminal at {at}"})
        return tuple(at)

    def bus(self, at, length: float, orient: str = "h", label: str | None = None, *, value: str | None = None, side: str | None = None,
            cls: str = "ink") -> Bus:
        """A busbar `length` steps long from `at`, to the right ("h") or downwards ("v"). A wire or a terminal of a
        part that ends on it, at any grid point, is connected to it; `bar.point(k)` is the point k steps along."""
        if orient not in ("h", "v"):
            raise ValueError(f"Schematic: a busbar lies flat (\"h\") or stands upright (\"v\"), not {orient!r}")
        if length < 1.0:
            raise ValueError("Schematic: a busbar is one step long at least")
        a = tuple(at)
        bar = Bus(a, (a[0] + length, a[1]) if orient == "h" else (a[0], a[1] + length), cls)
        self.buses.append(bar)
        if label or value:
            lines = [text for text in (label, value) if text]
            self.labels.append({"lines": lines, "box": (*bar.a, *bar.b), "preferred": side or ("right" if bar.flat else "above"), "what": f"busbar at {a}", "near": 0.5})
        return bar

    def shaft(self, machine: Part, to, label: str | None = None, side: str = "above") -> None:
        """The shaft of a machine: a double line from its circle to a point on the edge of what it turns (a block,
        another machine), level with the centre of the circle. It is no wire and connects nothing electrically."""
        hub = machine.spec.get("hub")
        if hub is None:
            raise ValueError(f"Schematic: {machine.kind} has no shaft; a shaft leaves a machine")
        centre, to = machine.place(hub[:2]), tuple(to)
        length = math.hypot(to[0] - centre[0], to[1] - centre[1])
        if (abs(to[0] - centre[0]) > EPS and abs(to[1] - centre[1]) > EPS) or length <= hub[2] + EPS:
            raise ValueError(f"Schematic: the shaft of the {machine.kind} at {machine.at} runs level with its centre ({centre[0]:g}, {centre[1]:g}), "
                             f"to the left, the right, up or down, and ends outside the circle; not to {to}")
        start = (round(centre[0] + hub[2] * (to[0] - centre[0]) / length, 4), round(centre[1] + hub[2] * (to[1] - centre[1]) / length, 4))
        self.shafts.append({"from": start, "to": to, "what": f"shaft of the {machine.kind} at {machine.at}", "cls": machine.cls.split()[0]})
        if label:
            box = (min(start[0], to[0]), min(start[1], to[1]), max(start[0], to[0]), max(start[1], to[1]))
            self.labels.append({"lines": [label], "box": box, "preferred": side, "what": f"shaft of the {machine.kind} at {machine.at}", "cls": "s secf", "near": 0.45})

    def box(self, x0: float, y0: float, w: float, h: float, lines: list[str], cls: str = "neutral f") -> dict:
        """A block that stands for a circuit not drawn (a driver, a supply). Wires end on its edge."""
        block = {"box": (x0, y0, x0 + w, y0 + h), "lines": lines, "cls": cls}
        self.boxes.append(block)
        return block

    def frame(self, x0: float, y0: float, x1: float, y1: float, label: str | None = None, side: str = "below") -> None:
        """A dashed outline round a group of parts, such as what lies inside a device."""
        self.frames.append({"box": (x0, y0, x1, y1)})
        if label:
            self.labels.append({"lines": [label], "box": (x0, y0, x1, y1), "preferred": side, "what": "frame", "cls": "s secf", "inside_ok": True})

    def node(self, at, cls: str = "s2") -> tuple[float, float]:
        """Mark a node the figure is about (the switch node) with a larger dot in a series colour."""
        self.marks[tuple(at)] = cls
        return tuple(at)

    def band(self, x0: float, y0: float, x1: float, y1: float) -> None:
        """A region in the accent colour behind the drawing: what the figure is about, such as an isolation barrier."""
        self.bands.append((x0, y0, x1, y1))

    def arrow(self, start, end, label: str | None = None, cls: str = "s2", side: str = "below", thick: bool = True) -> None:
        """An arrow for a flow (a current, power) beside the wires, or for a signal between two blocks."""
        self.arrows.append({"from": tuple(start), "to": tuple(end), "cls": cls + (" thick" if thick else "")})
        if label:
            box = (min(start[0], end[0]), min(start[1], end[1]), max(start[0], end[0]), max(start[1], end[1]))
            self.labels.append({"lines": [label], "box": box, "preferred": side, "what": f"arrow at {start}", "cls": "s secf", "near": 0.35})

    def measure(self, start, end, label: str, side: str = "above", offset: tuple[float, float] = (0.0, 0.0), cls: str = "") -> None:
        """The arrow of a voltage: from the point it is measured against to the point it is measured at, in secondary ink.

        With `offset` the arrow is drawn that many steps beside the two points, with dotted leaders to them, so that
        it crosses nothing. An arrow may run at a slant: it is a dimension, not a wire."""
        a, b = (start[0] + offset[0], start[1] + offset[1]), (end[0] + offset[0], end[1] + offset[1])
        self.measures.append({"from": tuple(start), "to": tuple(end), "a": a, "b": b, "leaders": offset != (0.0, 0.0)})
        slant = abs(a[0] - b[0]) > EPS and abs(a[1] - b[1]) > EPS
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if slant:  # beside the arrow, a step off its middle on the side asked for, so that the name does not lie on the line
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            nx, ny = -(b[1] - a[1]) / length, (b[0] - a[0]) / length
            if (ny > 0) != (side in ("below", "right")):
                nx, ny = -nx, -ny
            mid = (mid[0] + 1.1 * nx, mid[1] + 1.1 * ny)
            box, side = (mid[0], mid[1], mid[0], mid[1]), "above" if ny < 0 else "below"
        else:
            box = (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))
        self.labels.append({"lines": [label], "box": box, "preferred": side, "what": f"voltage arrow at {start}", "cls": cls, "near": 0.1 if slant else 0.4})

    def mesh(self, at, label: str | None = None, radius: float = 1.0, clockwise: bool = True, cls: str = "sec") -> None:
        """The curved arrow of a mesh current: three quarters of a circle round `at`, in the middle of a mesh, with
        the name of the current in its centre. It may touch neither a wire nor a part."""
        if radius < 0.75:
            raise ValueError("Schematic: a mesh arrow of less than 0.75 steps is too small to hold a name")
        self.meshes.append({"at": tuple(at), "label": label, "r": radius, "asked": radius, "clockwise": clockwise, "cls": cls,
                            "box": (at[0] - radius, at[1] - radius, at[0] + radius, at[1] + radius)})

    def label(self, at, markup: str, side: str = "right", cls: str = "s") -> None:
        """A name for a node or a wire, placed beside the grid point by the same rules as a part's label."""
        self.labels.append({"lines": [markup], "box": (at[0], at[1], at[0], at[1]), "preferred": side, "what": f"label at {at}", "cls": cls, "near": 0.45})

    # ---- geometry
    def segments(self):
        for points, cls in self.wires:
            for a, b in zip(points, points[1:]):
                yield a, b, cls

    def connection_points(self) -> dict[tuple[float, float], int]:
        """How many connections meet at each point: wire ends, wires passing through an end, terminals of parts."""
        degree: dict[tuple[float, float], int] = {}
        ends = [p for a, b, _ in self.segments() for p in (a, b)]
        for p in ends:
            degree[p] = degree.get(p, 0) + 1
        for part in self.parts:
            for p in part.pins.values():
                degree[p] = degree.get(p, 0) + 1
        for a, b, _ in self.segments():
            for p in list(degree):
                if p not in (a, b) and self.inside(p, a, b):
                    degree[p] += 2
        for p in degree:
            if self.on_bus(p):
                degree[p] += 2
        return degree

    def on_bus(self, p) -> bool:
        return any(bar.touches(p) for bar in self.buses)

    def bus_box(self, bar: Bus) -> tuple[float, float, float, float]:
        """The bar as it is drawn: three times as thick as a line, whatever the scale."""
        half = units(1.5 * lib.EDITIONS[lib.EDITION]["mid"]) / self.g
        return (bar.a[0] - (0.0 if bar.flat else half), bar.a[1] - (half if bar.flat else 0.0), bar.b[0] + (0.0 if bar.flat else half), bar.b[1] + (half if bar.flat else 0.0))

    @staticmethod
    def inside(p, a, b) -> bool:
        """Whether p lies strictly between a and b on an axis-parallel segment."""
        if abs(a[0] - b[0]) < EPS:
            return abs(p[0] - a[0]) < EPS and min(a[1], b[1]) + EPS < p[1] < max(a[1], b[1]) - EPS
        return abs(p[1] - a[1]) < EPS and min(a[0], b[0]) + EPS < p[0] < max(a[0], b[0]) - EPS

    @staticmethod
    def crosses(a, b, box, margin: float = 0.0) -> bool:
        """Whether an axis-parallel segment enters the open interior of a box grown by a margin."""
        x0, y0, x1, y1 = box[0] - margin, box[1] - margin, box[2] + margin, box[3] + margin
        sx0, sx1, sy0, sy1 = min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])
        if x1 - x0 < EPS or y1 - y0 < EPS:  # a box without area has no interior to enter
            return sx0 <= x1 and sx1 >= x0 and sy0 <= y1 and sy1 >= y0 and margin > 0
        return sx0 < x1 - EPS and sx1 > x0 + EPS and sy0 < y1 - EPS and sy1 > y0 + EPS

    # ---- rules
    def check(self) -> None:
        where = "Schematic"
        for part in self.parts:
            for p in part.pins.values():  # the terminals, not the reference point: a transformer's lie a quarter step off it
                if not (on_grid(p[0]) and on_grid(p[1])):
                    raise ValueError(f"{where}: {part.kind} at {part.at} is off the half-step grid")
        for a, b, _ in self.segments():
            for p in (a, b):
                if not (on_grid(p[0]) and on_grid(p[1])):
                    raise ValueError(f"{where}: the wire point {p} is off the half-step grid")
        bodies = [(part.box, f"{part.kind} at {part.at}", set(part.pins.values())) for part in self.parts]
        bodies += [(block["box"], "a block", set()) for block in self.boxes]
        for i, (box, name, _) in enumerate(bodies):
            for other, other_name, _ in bodies[i + 1:]:
                if name.startswith("ground") or other_name.startswith("ground"):
                    continue  # a reference symbol hangs from the node it marks, wherever that is
                if (box[0] < other[2] + CLEARANCE - EPS and other[0] < box[2] + CLEARANCE - EPS
                        and box[1] < other[3] + CLEARANCE - EPS and other[1] < box[3] + CLEARANCE - EPS):
                    raise ValueError(f"{where}: {name} and {other_name} are closer than {CLEARANCE:g} step; bodies keep one step apart")
        for a, b, _ in self.segments():
            for box, name, _ in bodies:
                if self.crosses(a, b, box):
                    raise ValueError(f"{where}: the wire from {a} to {b} passes through {name}")
        self.check_buses(bodies)
        for shaft in self.shafts:  # a shaft joins the circle of its machine to the edge of what it turns
            if not any(self.on_edge(shaft["to"], box) for box, _, _ in bodies):
                raise ValueError(f"{where}: the {shaft['what']} ends in the air at {shaft['to']}; end it on the edge of a block or of another machine")
            for box, name, _ in bodies:
                if self.crosses(shaft["from"], shaft["to"], box):
                    raise ValueError(f"{where}: the {shaft['what']} passes through {name}")
        self.check_meshes()
        degree = self.connection_points()
        anchors = {t["at"] for t in self.terminals}
        edges = [block["box"] for block in self.boxes]
        for p, count in degree.items():
            on_edge = any(self.on_edge(p, e) for e in edges)
            if count < 2 and p not in anchors and p not in self.open_pins and not on_edge:
                raise ValueError(f"{where}: something ends in the air at {p}; join it, end it in a terminal, or name the terminal in open_pins")

    @staticmethod
    def on_edge(p, e) -> bool:
        """Whether p lies on the edge of the box e."""
        return ((abs(p[0] - e[0]) < EPS or abs(p[0] - e[2]) < EPS) and e[1] - EPS <= p[1] <= e[3] + EPS
                or (abs(p[1] - e[1]) < EPS or abs(p[1] - e[3]) < EPS) and e[0] - EPS <= p[0] <= e[2] + EPS)

    def check_buses(self, bodies: list) -> None:
        """A bar lies on the grid and passes through no body; a wire that meets a bar ends on it."""
        for bar in self.buses:
            if not all(on_grid(value) for value in (*bar.a, *bar.b)):
                raise ValueError(f"Schematic: the busbar at {bar.a} is off the half-step grid")
            for box, name, _ in bodies:
                if self.crosses(bar.a, bar.b, box):
                    raise ValueError(f"Schematic: the busbar at {bar.a} passes through {name}")
            for a, b, _ in self.segments():
                along = (abs(a[1] - b[1]) < EPS) == bar.flat
                level = abs(a[1] - bar.a[1]) < EPS if bar.flat else abs(a[0] - bar.a[0]) < EPS
                if along and level:
                    k = 0 if bar.flat else 1
                    if min(max(a[k], b[k]), bar.b[k]) - max(min(a[k], b[k]), bar.a[k]) > EPS:
                        raise ValueError(f"Schematic: the wire from {a} to {b} lies on the busbar at {bar.a}; a wire ends on a bar, it does not run along it")
                elif not along:
                    meet = (a[0], bar.a[1]) if bar.flat else (bar.a[0], a[1])
                    if bar.touches(meet) and self.inside(meet, a, b):
                        raise ValueError(f"Schematic: the wire from {a} to {b} crosses the busbar at {bar.a} without ending on it; "
                                         f"a wire that meets a bar is connected to it, so end the wire at {meet} or lead it round the bar")

    def check_meshes(self) -> None:
        """A mesh arrow stands clear of the wires and parts round it, at the radius it is drawn with."""
        bodies = [(part.box, f"{part.kind} at {part.at}") for part in self.parts] + [(block["box"], "a block") for block in self.boxes]
        for mesh in self.meshes:
            grown = (mesh["box"][0] - 0.2, mesh["box"][1] - 0.2, mesh["box"][2] + 0.2, mesh["box"][3] + 0.2)
            for a, b, _ in self.segments():
                if self.crosses(a, b, grown):
                    raise ValueError(f"Schematic: the mesh arrow at {mesh['at']} (radius {mesh['r']:.2f} steps with its name) touches the wire "
                                     f"from {a} to {b}; give the mesh more room or put the arrow in its middle")
            for box, name in bodies:
                if self.overlap(grown, box):
                    raise ValueError(f"Schematic: the mesh arrow at {mesh['at']} (radius {mesh['r']:.2f} steps with its name) touches {name}; "
                                     f"give the mesh more room or put the arrow in its middle")

    def leg(self, x: float, top: float, upper: str = "mosfet", lower: str | None = None, gap: float = 2.0, *, cls: str | tuple[str, str] = "ink",
            labels: tuple[str | None, str | None] = (None, None), **options) -> tuple[Part, Part, tuple[float, float]]:
        """Two parts in series between two rails, as every bridge is built: returns upper, lower and the midpoint.

        The upper part hangs from the rail at height `top`; the lower one ends `8 + gap` steps below, where the other
        rail runs. The two are joined; the midpoint is where an output is tapped (any half step of the joining wire)."""
        cls_upper, cls_lower = (cls, cls) if isinstance(cls, str) else cls  # one class for both, or one for each
        cls = cls_upper.split()[0]
        first = self.part(upper, (x, top + 2), cls=cls_upper, label=labels[0], **options)
        second = self.part(lower or upper, (x, top + 6 + gap), cls=cls_lower, label=labels[1], **options)
        ends = [p for p in first.pins.values() if abs(p[0] - x) < EPS and abs(p[1] - (top + 4)) < EPS] + \
               [p for p in second.pins.values() if abs(p[0] - x) < EPS and abs(p[1] - (top + 4 + gap)) < EPS]
        self.wire(ends[0], ends[1], cls=cls)
        return first, second, (x, top + 4 + gap / 2)

    def pitch(self, parts: list[Part], axis: str = "x") -> None:
        """Legs of a bridge and other repeated structures stand at one pitch; refuse anything else."""
        places = sorted(part.at[0 if axis == "x" else 1] for part in parts)
        steps = {round(b - a, 4) for a, b in zip(places, places[1:])}
        if len(steps) > 1:
            raise ValueError(f"Schematic: repeated parts stand at unequal pitch ({sorted(steps)}); a bridge keeps one pitch")

    # ---- labels
    def label_size(self, lines: list[str], cls: str) -> tuple[float, float]:
        kind = "small" if cls.split()[0] == "s" else "text"
        width = max(text_width(line, kind) for line in lines) / self.g
        return width, len(lines) * size(kind) * 1.25 / self.g

    def place_labels(self) -> list[dict]:
        degree = self.connection_points()
        dots = [p for p, count in degree.items() if count >= 3] + [t["at"] for t in self.terminals] + list(self.marks)
        solid = [part.box for part in self.parts] + [block["box"] for block in self.boxes] + [mesh["box"] for mesh in self.meshes]
        solid += [self.bus_box(bar) for bar in self.buses] + [self.shaft_box(shaft) for shaft in self.shafts]
        placed: list[dict] = []
        pad_x, pad_y = 0.3, 0.15
        for item in self.labels:
            cls = item.get("cls", "")
            width, height = self.label_size(item["lines"], cls or "text")
            x0, y0, x1, y1 = item["box"]
            order = [item["preferred"]] + [s for s in SIDES if s != item["preferred"]]
            found = None
            for gap in (item.get("near", 0.6), 1.0, 1.5, 2.0):
                for side in order:
                    for shift in (0.0, -1.0, 1.0, -2.0, 2.0):
                        if side == "right":
                            box = (x1 + gap, (y0 + y1) / 2 - height / 2 + shift, x1 + gap + width, (y0 + y1) / 2 + height / 2 + shift)
                        elif side == "left":
                            box = (x0 - gap - width, (y0 + y1) / 2 - height / 2 + shift, x0 - gap, (y0 + y1) / 2 + height / 2 + shift)
                        elif side == "above":
                            box = ((x0 + x1) / 2 - width / 2 + shift, y0 - gap - height, (x0 + x1) / 2 + width / 2 + shift, y0 - gap)
                        else:
                            box = ((x0 + x1) / 2 - width / 2 + shift, y1 + gap, (x0 + x1) / 2 + width / 2 + shift, y1 + gap + height)
                        grown = (box[0] - pad_x, box[1] - pad_y, box[2] + pad_x, box[3] + pad_y)
                        if self.cx(grown[0]) < 2.0 or self.cx(grown[2]) > 438.0 or self.cy(grown[1]) < 0.0:
                            continue
                        if any(self.overlap(grown, other) for other in solid):
                            continue
                        if any(self.crosses(arrow["from"], arrow["to"], grown) for arrow in self.arrows):
                            continue
                        if any(self.overlap(grown, (min(m["a"][0], m["b"][0]) - 0.1, min(m["a"][1], m["b"][1]) - 0.1,
                                                    max(m["a"][0], m["b"][0]) + 0.1, max(m["a"][1], m["b"][1]) + 0.1))
                               for m in self.measures if abs(m["a"][0] - m["b"][0]) < EPS or abs(m["a"][1] - m["b"][1]) < EPS):
                            continue
                        if any(self.overlap(grown, p["grown"]) for p in placed):
                            continue
                        if any(self.crosses(a, b, grown) for a, b, _ in self.segments()):
                            continue
                        if any(grown[0] - 0.25 < d[0] < grown[2] + 0.25 and grown[1] - 0.25 < d[1] < grown[3] + 0.25 for d in dots):
                            continue
                        if any(self.overlap(grown, (f["box"][0] - 0.1, f["box"][1] - 0.1, f["box"][2] + 0.1, f["box"][3] + 0.1))
                               and not self.within(grown, f["box"]) for f in self.frames):
                            continue
                        found = {"box": box, "grown": grown, "side": side, "lines": item["lines"], "cls": cls}
                        break
                    if found:
                        break
                if found:
                    break
            if not found:
                raise ValueError(f"Schematic: no free place for the label of the {item['what']}; give the drawing more room there")
            placed.append(found)
        return placed

    def shaft_box(self, shaft: dict) -> tuple[float, float, float, float]:
        """The two lines of a shaft, as a box."""
        (ax, ay), (bx, by), half = shaft["from"], shaft["to"], SHAFT / 2
        flat = abs(ay - by) < EPS
        return (min(ax, bx) - (0.0 if flat else half), min(ay, by) - (half if flat else 0.0), max(ax, bx) + (0.0 if flat else half), max(ay, by) + (half if flat else 0.0))

    def inside_texts(self, part: Part) -> list[tuple[float, float, str]]:
        """Where the letters or marks inside a symbol stand on the canvas, as (x, baseline, text); they are text of
        the figure's size, so the symbol must be large enough for them at the scale of the drawing."""
        rule = part.spec.get("inside")
        if not rule or rule["takes"] == "windings":
            return []
        g, cap, pitch, clear = self.g, size("small") * 0.72, size("small") * 1.1, units(1.0)
        problem = ValueError(f"Schematic: {' '.join(part.inside)!r} does not fit inside the {part.kind} at {part.at} at {g:g} units a step "
                             f"in the {lib.EDITION} edition; it needs a larger scale, so make the drawing fewer steps wide")
        out = []
        if rule["takes"] == "letters":  # one or two lines in the middle of the circle
            x, y = part.place(rule["at"][0])
            first = self.cy(y) - (len(part.inside) - 1) * pitch / 2 + cap / 2
            for k, line in enumerate(part.inside):
                reach = math.hypot(fitted_width(line, "small") / 2, max(abs(first + k * pitch - self.cy(y)), abs(first + k * pitch - cap - self.cy(y))))
                if reach > rule["r"] * g - clear:
                    raise problem
                out.append((self.cx(x), first + k * pitch, line))
            return out
        for corner, mark in zip(rule["at"], part.inside):  # each mark in its corner of the square, clear of the diagonal
            x, y = part.place(corner)
            sx, sy = (1.0 if x > part.at[0] else -1.0), (1.0 if y > part.at[1] else -1.0)
            half, pad = fitted_width(mark, "small") / 2, 0.22 * g
            mx, my = self.cx(x) - sx * (pad + half), self.cy(y) - sy * (pad + cap / 2)
            if sx * (mx - sx * half - self.cx(part.at[0])) + sy * (my - sy * cap / 2 - self.cy(part.at[1])) < clear * math.sqrt(2.0):
                raise problem
            out.append((mx, my + cap / 2, mark))
        return out

    def extent(self, labels: list[dict] | None = None) -> tuple[float, float]:
        """Left and right end of the drawing in grid steps, with or without its labels."""
        boxes = [p.box for p in self.parts] + [b["box"] for b in self.boxes] + [f["box"] for f in self.frames] + list(self.bands)
        boxes += [(*bar.a, *bar.b) for bar in self.buses] + [(*shaft["from"], *shaft["to"]) for shaft in self.shafts]
        boxes += [(t["at"][0] - 0.3, 0, t["at"][0] + 0.3, 0) for t in self.terminals] + [(min(a[0], b[0]), 0, max(a[0], b[0]), 0) for a, b, _ in self.segments()]
        boxes += [(min(m["a"][0], m["b"][0]), 0, max(m["a"][0], m["b"][0]), 0) for m in self.measures]
        boxes += [label["grown"] for label in labels or []]
        return min(b[0] for b in boxes), max(b[2] for b in boxes)

    def fit(self) -> list[dict]:
        """Choose the scale and the place where they were left open, and place the labels."""
        given_x = self.x
        sizes = [self.g] if self.g is not None else [LARGEST[lib.EDITION] - 0.5 * k for k in range(int((LARGEST[lib.EDITION] - SMALLEST) / 0.5) + 1)]
        problem = None
        for g in sizes:
            self.g = g
            for mesh in self.meshes:  # the arc is as large as asked, and large enough to hold its name at this scale
                needs = (text_width(mesh["label"], "small") / 2 + size("small") * 0.6) / g if mesh["label"] else 0.0
                mesh["r"] = max(mesh["asked"], needs)
                mesh["box"] = (mesh["at"][0] - mesh["r"], mesh["at"][1] - mesh["r"], mesh["at"][0] + mesh["r"], mesh["at"][1] + mesh["r"])
            left, right = self.extent()
            self.x = given_x if given_x is not None else (WIDTH - (left + right) * g) / 2.0
            for block in self.boxes:  # a block holds its text at this scale, or the drawing is refused: a smaller scale would not help
                widest = max(text_width(line, "small") for line in block["lines"])
                if widest + units(8.0) > (block["box"][2] - block["box"][0]) * g and g == sizes[-1]:
                    raise ValueError(f"Schematic: the text of the block {block['lines'][0]!r} does not fit it; make the block wider")
            try:
                if any(max(text_width(line, "small") for line in block["lines"]) + units(8.0) > (block["box"][2] - block["box"][0]) * g for block in self.boxes):
                    raise ValueError("Schematic: the text of a block does not fit it at this scale")
                labels = self.place_labels()
            except ValueError as error:
                problem = error
                continue
            try:  # what stands inside a symbol fits it at this scale; at a smaller one it would fit still less
                for part in self.parts:
                    self.inside_texts(part)
            except ValueError as error:
                raise ValueError(f"{error}" + (f". At a larger scale: {problem}" if problem else "")) from None
            if given_x is None and not self.fig.fixed:  # centre what is drawn, labels included
                left, right = self.extent(labels)
                if (right - left) * g > WIDTH - 8.0:
                    problem = ValueError("Schematic: the drawing with its labels is wider than the canvas")
                    continue
                self.x = (WIDTH - (left + right) * g) / 2.0
            return labels
        raise problem

    @staticmethod
    def overlap(a, b) -> bool:
        return a[0] < b[2] - EPS and b[0] < a[2] - EPS and a[1] < b[3] - EPS and b[1] < a[3] - EPS

    @staticmethod
    def within(a, b) -> bool:
        return a[0] >= b[0] and a[1] >= b[1] and a[2] <= b[2] and a[3] <= b[3]

    # ---- drawing
    def outline(self, part: Part) -> None:
        fig, cls = self.fig, part.cls
        items = [(item, part.place) for item in part.spec["outline"]]
        if part.inside and part.spec["inside"]["takes"] == "windings":  # the marks of the windings stand upright
            for spot, mark in zip(part.spec["inside"]["at"], part.inside):
                x, y = part.place(spot)
                items += [(item, lambda point, x=x, y=y: (x + point[0], y + point[1])) for item in WINDINGS.get(mark, [])]
        for item, place in items:
            tokens, out, i = TOKENS.findall(item["d"]), [], 0
            while i < len(tokens):
                if tokens[i] in "MLCZ":
                    out.append(tokens[i])
                    i += 1
                    continue
                gx, gy = place((float(tokens[i]), float(tokens[i + 1])))
                out.append(f"{n(self.cx(gx))} {n(self.cy(gy))}")
                i += 2
            d = " ".join(out)
            if item.get("fill"):
                base = cls.split()[0]
                fig.add(f'<path d="{d}" class="{base}f" style="stroke:none"/>' if item.get("stroke") is False else f'<path d="{d}" class="{cls} {base}f"/>')
            else:
                fig.add(f'<path d="{d}" class="{cls}"/>')
        for dot in part.spec.get("dots", []):
            gx, gy = part.place(dot)
            fig.add(f'<circle cx="{n(self.cx(gx))}" cy="{n(self.cy(gy))}" r="{n(self.g * 0.14)}" class="{cls.split()[0]}f" style="stroke:none"/>')
        for x, y, text in self.inside_texts(part):
            fig.text(x, y, text, "s secf" if cls.split()[0] == "sec" else "s", "middle")
        fig.see(self.cy(part.box[1]), self.cy(part.box[3]))

    def draw(self) -> None:
        """Check the rules, place the labels and write the drawing into the figure."""
        if self.drawn:
            raise ValueError("Schematic: drawn twice")
        self.drawn = True
        self.check()
        labels = self.fit()
        self.check_meshes()  # again, at the radius the names need at the scale that was chosen
        fig, g = self.fig, self.g
        if not fig.fixed:
            fig.grows = True
        for x0, y0, x1, y1 in self.bands:
            fig.rect(self.cx(x0), self.cy(y0), (x1 - x0) * g, (y1 - y0) * g, "accent f", units(5))
        for part in self.accents:
            x0, y0, x1, y1 = part.box
            fig.rect(self.cx(x0 - 0.3), self.cy(y0 + (0.0 if part.flat else 0.5)), (x1 - x0 + 0.6) * g, (y1 - y0 - (0.0 if part.flat else 1.0)) * g, "accent f", units(4))
        for frame in self.frames:
            x0, y0, x1, y1 = frame["box"]
            fig.rect(self.cx(x0), self.cy(y0), (x1 - x0) * g, (y1 - y0) * g, "sec dash o", units(5))
        for block in self.boxes:
            x0, y0, x1, y1 = block["box"]
            fig.rect(self.cx(x0), self.cy(y0), (x1 - x0) * g, (y1 - y0) * g, block["cls"], units(4))
            line = size("small") * 1.25
            top = self.cy((y0 + y1) / 2) - line * (len(block["lines"]) - 1) / 2 + size("small") * 0.35
            for k, text in enumerate(block["lines"]):
                fig.text(self.cx((x0 + x1) / 2), top + k * line, text, "s" if k == 0 else "s secf", "middle", raw=True)
        rims = {t["at"] for t in self.terminals}
        radius = 0.22
        for points, cls in self.wires:
            shown = list(points)
            for end in (0, -1):  # a wire ends on the rim of a terminal circle, not at its centre
                if shown[end] in rims:
                    p, q = shown[end], shown[1 if end == 0 else -2]
                    length = math.hypot(q[0] - p[0], q[1] - p[1])
                    shown[end] = (p[0] + radius * (q[0] - p[0]) / length, p[1] + radius * (q[1] - p[1]) / length)
            fig.polyline([(self.cx(px), self.cy(py)) for px, py in shown], cls)
        for bar in self.buses:
            x0, y0, x1, y1 = self.bus_box(bar)
            fig.fill_rect(self.cx(x0), self.cy(y0), (x1 - x0) * g, (y1 - y0) * g, bar.cls.split()[0] + "f")
        for shaft in self.shafts:
            x0, y0, x1, y1 = self.shaft_box(shaft)
            flat = abs(shaft["from"][1] - shaft["to"][1]) < EPS
            for a, b in (((x0, y0), (x1, y0)), ((x0, y1), (x1, y1))) if flat else (((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))):  # two lines side by side
                fig.line(self.cx(a[0]), self.cy(a[1]), self.cx(b[0]), self.cy(b[1]), shaft["cls"])
        for part in self.parts:
            self.outline(part)
        met: dict[tuple[float, float], set[str]] = {}
        for a, b, cls in self.segments():
            for p in list(met) + [a, b]:
                if p in (a, b) or self.inside(p, a, b):
                    met.setdefault(p, set()).add(cls.split()[0])
        colours = {p: found.pop() if len(found) == 1 else "ink" for p, found in met.items()}  # where colours meet, the dot is ink
        for arrow in self.arrows:
            (ax, ay), (bx, by) = arrow["from"], arrow["to"]
            fig.arrow(self.cx(ax), self.cy(ay), self.cx(bx), self.cy(by), arrow["cls"], arrow["cls"].split()[0] + "f")
        for m in self.measures:
            (ax, ay), (bx, by) = m["a"], m["b"]
            length = math.hypot(bx - ax, by - ay)
            keep = 0.0 if m["leaders"] else min(0.45, length / 4)  # an arrow between two nodes stops short of both
            ux, uy = (bx - ax) / length, (by - ay) / length
            fig.arrow(self.cx(ax + keep * ux), self.cy(ay + keep * uy), self.cx(bx - keep * ux), self.cy(by - keep * uy), "sec", "secf")
            if m["leaders"]:
                for p, q in ((m["from"], m["a"]), (m["to"], m["b"])):
                    fig.line(self.cx(p[0]), self.cy(p[1]), self.cx(q[0]), self.cy(q[1]), "sec dot")
        for mesh in self.meshes:
            # From the left over the top to the bottom, where the head points back along the lower wire; mirrored if
            # the current is counted the other way round. Drawn as a chain of short lines: a frame holds no arc.
            (mx, my), r, turn = mesh["at"], mesh["r"] * g, 1.0 if mesh["clockwise"] else -1.0
            start, sweep, head = math.pi if mesh["clockwise"] else 0.0, 1.5 * math.pi, units(6.0)
            point = lambda angle: (self.cx(mx) + r * math.cos(angle), self.cy(my) + r * math.sin(angle))
            last = start + turn * (sweep - head / r)
            fig.polyline([point(start + (last - start) * k / 30) for k in range(31)], mesh["cls"])
            fig.arrow(*point(last), *point(start + turn * sweep), mesh["cls"], mesh["cls"].split()[0] + "f", head)
            if mesh["label"]:
                fig.text(self.cx(mx), self.cy(my) + size("small") * 0.35, mesh["label"], "s", "middle", raw=True)
        for p, cls in self.marks.items():
            fig.add(f'<circle cx="{n(self.cx(p[0]))}" cy="{n(self.cy(p[1]))}" r="{n(g * 0.3)}" class="{cls}f" style="stroke:none"/>')
        for p, count in self.connection_points().items():
            if count >= 3 and p not in rims and p not in self.marks and not self.on_bus(p):
                fig.add(f'<circle cx="{n(self.cx(p[0]))}" cy="{n(self.cy(p[1]))}" r="{n(g * 0.17)}" class="{colours.get(p, "ink")}f" style="stroke:none"/>')
        for terminal in self.terminals:
            px, py = terminal["at"]
            fig.add(f'<circle cx="{n(self.cx(px))}" cy="{n(self.cy(py))}" r="{n(g * radius)}" class="{terminal["cls"]} white"/>')
        for label in labels:
            x0, y0, x1, y1 = label["box"]
            kind = "small" if (label["cls"] or "text").split()[0] == "s" else "text"
            line = size(kind) * 1.25
            anchor, tx = ("start", x0) if label["side"] == "right" else ("end", x1) if label["side"] == "left" else ("middle", (x0 + x1) / 2)
            for k, text in enumerate(label["lines"]):
                extra = "" if k == 0 else " secf"
                fig.text(self.cx(tx), self.cy(y0) + (k + 0.8) * line, text, (label["cls"] + extra).strip(), anchor, raw=True)
        spans = [(min(m["a"][0], m["b"][0]), min(m["a"][1], m["b"][1]), max(m["a"][0], m["b"][0]), max(m["a"][1], m["b"][1])) for m in self.measures]
        for box in [p.box for p in self.parts] + [b["box"] for b in self.boxes] + [f["box"] for f in self.frames] + [label["box"] for label in labels] + spans + self.bands:
            fig.see(self.cy(box[1]), self.cy(box[3]))
