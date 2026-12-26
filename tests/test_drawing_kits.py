"""The drawing kits: symbols with a recorded origin, rules that refuse a bad drawing, output that is a static figure."""
from __future__ import annotations

import cmath
import json
import math
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import figure_style as lib  # noqa: E402
import figure_tools as tools  # noqa: E402
import interactive_figures as interactive  # noqa: E402
from block_kit import MINUS, BlockDiagram  # noqa: E402
from figure_style import Figure, sym  # noqa: E402
from figure_tools import T  # noqa: E402
from phasor_kit import PhasorDiagram  # noqa: E402
from schematic_kit import KINDS, Schematic  # noqa: E402


def figure(fixed: bool = False) -> Figure:
    return Figure(200, "A title that states the finding", "What is drawn", "A description for a reader who cannot see it.", fixed=fixed)


def buck(sch: Schematic) -> None:
    source = sch.part("source_dc", (2, 5), label="V")
    switch = sch.part("mosfet", (10, 2), label="Q")
    diode = sch.part("diode", (10, 8), label="D")
    coil = sch.part("inductor", (16, 5), "left", label="L")
    cap = sch.part("capacitor", (22, 7.5), label="C")
    load = sch.part("resistor", (27, 7.5), label="R")
    sch.wire(source.pin("p"), (2, 0), switch.pin("d"))
    sch.wire(switch.pin("s"), diode.pin("k"))
    sch.wire((10, 5), coil.pin("a"))
    sch.wire(coil.pin("b"), (27, 5), load.pin("a"))
    sch.wire((22, 5), cap.pin("a"))
    sch.wire(source.pin("n"), (2, 10), (27, 10), load.pin("b"))
    sch.wire(cap.pin("b"), (22, 10))


class Symbols(unittest.TestCase):
    def test_the_origin_of_the_symbols_is_recorded(self):
        data = json.loads((ROOT / "scripts/schematic_symbols.json").read_text(encoding="utf-8"))
        source = data["source"]
        self.assertEqual(source["licence"], "CC0 1.0 Universal")
        self.assertRegex(source["sha256"], r"^[0-9a-f]{64}$")
        notice = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
        for needed in (source["sha256"], "upb-lea/Inkscape_electric_Symbols", "CC0 1.0", "7e0539d68bff134b6f731efede46652e0966c9c9", "MIT License"):
            self.assertIn(needed, notice)
        self.assertEqual(set(data["symbols"]), {"mosfet", "igbt", "diode", "inductor", "capacitor", "resistor", "source", "transformer",
                                                "ground", "ground_signal", "opamp_body", "fuse", "schottky", "zener", "thyristor", "npn",
                                                "ground_chassis", "ground_earth"})

    def test_symbols_follow_the_grid_of_the_sheet(self):
        for name, spec in KINDS.items():
            for pin, (x, y) in spec["pins"].items():
                self.assertEqual((x * 4, y * 4), (round(x * 4), round(y * 4)), f"{name}.{pin} is off the quarter step")
            if set(spec["pins"]) in ({"a", "b"}, {"k", "a"}, {"p", "n"}):
                ys = sorted(p[1] for p in spec["pins"].values())
                self.assertEqual(ys, [-2.0, 2.0], f"{name} is not four steps long")
            for item in spec["outline"]:
                self.assertRegex(item["d"], r"^[MLCZ0-9 .\-]+$")


class SchematicRules(unittest.TestCase):
    def setUp(self):
        lib.set_edition("wide")

    def tearDown(self):
        lib.set_edition("wide")

    def refused(self, build, pattern: str) -> None:
        sch = Schematic(figure(), 40, 20, 10)
        build(sch)
        with self.assertRaisesRegex(ValueError, pattern):
            sch.draw()

    def test_a_correct_circuit_is_drawn_with_dots_where_three_connections_meet(self):
        for edition in ("wide", "narrow"):
            lib.set_edition(edition)
            fig = figure()
            sch = Schematic(fig, 40, 20, 10)
            buck(sch)
            sch.draw()
            svg = fig.render()
            # Junctions: the switch node, the capacitor on the output line, diode and capacitor on the return; no dot at a corner.
            dots = re.findall(r'<circle cx="([0-9.]+)" cy="([0-9.]+)" r="1.7" class="inkf"', svg)
            self.assertEqual(sorted(dots), [("140", "120"), ("140", "70"), ("260", "120"), ("260", "70")], edition)
            self.assertEqual(svg.count("<text"), 2 + 6, edition)  # title and subtitle, then one label per part

    def test_a_drawing_is_fitted_to_the_canvas_of_each_edition(self):
        scales = {}
        for edition in ("wide", "narrow"):
            lib.set_edition(edition)
            fig = figure()
            sch = Schematic(fig, y=20)
            buck(sch)
            sch.draw()
            scales[edition] = sch.g
            left, right = sch.extent(sch.place_labels())
            self.assertAlmostEqual(sch.cx(left) + sch.cx(right), 440.0, places=3)   # centred, labels included
            self.assertGreaterEqual(sch.cx(left), 4.0 - 1e-6)
        self.assertGreater(scales["narrow"], scales["wide"])  # larger on the canvas of a phone, where a unit is fewer pixels

    def test_a_crossing_is_not_a_junction(self):
        fig = figure()
        sch = Schematic(fig, 40, 20, 10)
        a, b = sch.terminal((0, 2)), sch.terminal((8, 2))
        c, d = sch.terminal((4, 0)), sch.terminal((4, 4))
        sch.wire(a, b)
        sch.wire(c, d)
        sch.draw()
        self.assertNotIn('class="inkf" style="stroke:none"', fig.render())

    def test_what_breaks_a_rule_is_refused(self):
        def off_grid(sch):
            sch.part("resistor", (3.3, 2))

        def diagonal(sch):
            sch.wire((0, 0), (3, 2))

        def through_a_body(sch):
            part = sch.part("resistor", (4, 2), "left")
            sch.wire(sch.terminal((0, 2)), part.pin("a"))
            sch.wire(part.pin("b"), sch.terminal((9, 2)))
            sch.wire(sch.terminal((4, 0)), sch.terminal((4, 5)))

        def too_close(sch):
            first, second = sch.part("resistor", (4, 2)), sch.part("capacitor", (5, 2))
            for part in (first, second):
                sch.wire(part.pin("a"), (part.at[0], -1))
                sch.wire(part.pin("b"), (part.at[0], 5))
            sch.wire((4, -1), (5, -1))
            sch.wire((4, 5), (5, 5))

        def dangling(sch):
            part = sch.part("resistor", (4, 2))
            sch.wire(part.pin("a"), (4, -2))

        def no_room(sch):
            parts = [sch.part("resistor", (2 + 2 * k, 2), label="a long label that finds no place") for k in range(4)]
            for part in parts:
                sch.wire(part.pin("a"), (part.at[0], -1))
                sch.wire(part.pin("b"), (part.at[0], 5))
            sch.wire((2, -1), (8, -1))
            sch.wire((2, 5), (8, 5))

        for build, pattern in ((off_grid, "off the half-step grid"), (diagonal, "neither horizontal nor vertical"),
                               (through_a_body, "passes through resistor"), (too_close, "closer than 1 step"),
                               (dangling, "ends in the air"), (no_room, "no free place for the label")):
            with self.subTest(pattern=pattern):
                if build is diagonal:
                    with self.assertRaisesRegex(ValueError, pattern):
                        build(Schematic(figure(), 40, 20, 10))
                else:
                    self.refused(build, pattern)

    def test_repeated_parts_keep_one_pitch(self):
        sch = Schematic(figure(), 40, 20, 10)
        legs = [sch.part("switch_open", (x, 2)) for x in (4, 10, 16)]
        sch.pitch(legs)
        with self.assertRaisesRegex(ValueError, "unequal pitch"):
            sch.pitch(legs + [sch.part("switch_open", (20, 2))])

    def test_an_unknown_symbol_or_terminal_is_named(self):
        sch = Schematic(figure(), 40, 20, 10)
        with self.assertRaisesRegex(ValueError, "unknown symbol 'memristor'"):
            sch.part("memristor", (2, 2))
        with self.assertRaisesRegex(ValueError, "has no terminal 'x'"):
            sch.part("diode", (2, 2)).pin("x")


class MoreSymbols(unittest.TestCase):
    def setUp(self):
        lib.set_edition("wide")

    def test_the_operational_amplifier_carries_its_signs_and_the_ideal_transformer_no_core(self):
        self.assertEqual(KINDS["opamp"]["pins"], {"n": [-2.0, -1.0], "p": [-2.0, 1.0], "out": [2.0, 0.0]})
        self.assertEqual(KINDS["opamp_plus_above"]["pins"]["p"], [-2.0, -1.0])
        self.assertNotIn("opamp_body", KINDS)
        self.assertEqual(len(KINDS["transformer"]["outline"]) - len(KINDS["transformer_ideal"]["outline"]), 2)
        self.assertEqual(KINDS["source_step"]["pins"], KINDS["source_dc"]["pins"])
        for kind in ("source_controlled_v", "source_controlled_i", "fuse", "schottky", "zener", "thyristor", "npn", "ground_chassis", "ground_earth"):
            self.assertIn(kind, KINDS)

    def test_a_leg_is_two_parts_in_series_with_a_midpoint(self):
        sch = Schematic(figure(), y=20)
        upper, lower, mid = sch.leg(6, 0, "mosfet", gap=2, labels=("Q1", "Q2"))
        self.assertEqual((upper.pin("d"), upper.pin("s"), lower.pin("d"), lower.pin("s"), mid), ((6, 0), (6, 4), (6, 6), (6, 10), (6, 5.0)))
        diode_up, diode_down, _ = sch.leg(14, 0, "diode", gap=2)
        self.assertEqual((diode_up.pin("k"), diode_down.pin("a")), ((14, 0), (14, 10)))
        sch.wire((6, 0), (14, 0))
        sch.wire((6, 10), (14, 10))
        sch.draw()

    def test_a_voltage_arrow_is_a_dimension_beside_the_wires(self):
        fig = figure()
        sch = Schematic(fig, 40, 20, 10)
        top, bottom = sch.terminal((0, 0), "a", side="left"), sch.terminal((0, 6), "b", side="left")
        load = sch.part("resistor", (8, 3))
        sch.wire(top, (8, 0), load.pin("a"))
        sch.wire(bottom, (8, 6), load.pin("b"))
        sch.measure(bottom, top, "v", side="left", offset=(3, 0))      # upright, three steps beside the terminals
        sch.measure((0, 6), (8, 0), "u", side="above", offset=(0, 4))  # at a slant, below the circuit: allowed for an arrow
        sch.draw()
        svg = fig.render()
        self.assertEqual(len(sch.measures), 2)
        self.assertTrue(all(m["leaders"] for m in sch.measures))
        self.assertEqual(svg.count('class="sec dot"'), 4)              # two leaders for each
        for name in (">v<", ">u<"):
            self.assertIn(name, svg)

    def test_a_ground_may_hang_close_to_a_part_and_a_leg_takes_a_class_for_each_switch(self):
        sch = Schematic(figure(), y=20)
        upper, lower, mid = sch.leg(6, 0, "switch_closed", "switch_open", cls=("s1 thick", "sec"))
        self.assertEqual((upper.cls, lower.cls), ("s1 thick", "sec"))
        sch.wire(sch.terminal((2, 0)), upper.pin("a"))
        sch.wire(mid, sch.terminal((10, mid[1])))
        sch.part("ground", (6, lower.pin("b")[1]))                     # no step of clearance asked of a reference symbol
        sch.draw()

    def test_a_block_too_narrow_for_its_text_is_refused(self):
        sch = Schematic(figure(), y=20)
        sch.box(0, 0, 3, 2, ["a driver with an isolated supply"])
        with self.assertRaisesRegex(ValueError, "does not fit it; make the block wider"):
            sch.draw()

    def test_a_mesh_current_is_a_curved_arrow_that_holds_its_name_and_touches_nothing(self):
        def two_meshes(sch):
            source = sch.part("source_dc", (0, 4), label="V", side="left")
            first, shared = sch.part("resistor", (4, 0), "left"), sch.part("resistor", (8, 4))
            second, last = sch.part("resistor", (12, 0), "left"), sch.part("resistor", (16, 4))
            sch.wire(source.pin("p"), (0, 0), first.pin("a"))
            sch.wire(first.pin("b"), second.pin("a"))
            sch.wire((8, 0), shared.pin("a"))
            sch.wire(second.pin("b"), (16, 0), last.pin("a"))
            sch.wire(last.pin("b"), (16, 8), (0, 8), source.pin("n"))
            sch.wire(shared.pin("b"), (8, 8))

        for edition in ("wide", "narrow"):
            lib.set_edition(edition)
            fig = figure()
            sch = Schematic(fig, y=30)
            two_meshes(sch)
            sch.mesh((4, 4.5), "i1")
            sch.mesh((12.5, 4.5), "i2", clockwise=False)
            sch.draw()
            svg = fig.render()
            self.assertEqual(len(re.findall(r'<polyline[^>]*class="sec"', svg)), 2, edition)  # an arc is a chain of lines: a frame holds no arc
            for mesh in sch.meshes:                                                 # the arc holds its name at the scale chosen
                self.assertGreaterEqual(mesh["r"] * sch.g, lib.text_width(mesh["label"], "small") / 2 + lib.size("small") * 0.6 - 1e-9)
            with tempfile.TemporaryDirectory() as folder:
                file = Path(folder) / ("m.narrow.svg" if edition == "narrow" else "m.svg")
                file.write_text(svg, encoding="utf-8")
                interactive.check_frame(file, edition)
        lib.set_edition("wide")
        for at, radius, pattern in (((7, 4.5), 1.0, "touches resistor"), ((4, 7.5), 1.0, "touches the wire"), ((4, 4.5), 0.5, "too small")):
            sch = Schematic(figure(), y=30)
            two_meshes(sch)
            with self.assertRaisesRegex(ValueError, pattern):
                sch.mesh(at, "i", radius=radius)
                sch.draw()

    def test_a_band_lies_behind_the_drawing_and_a_thin_arrow_is_a_signal(self):
        fig = figure()
        sch = Schematic(fig, y=20)
        sch.band(5, -1, 7, 5)
        sch.box(0, 0, 4, 2, ["one"])
        sch.box(8, 0, 4, 2, ["two"])
        sch.arrow((4, 1), (8, 1), cls="sec", thick=False)
        sch.draw()
        svg = fig.render()
        self.assertLess(svg.index('class="accent f"'), svg.index(">one<"))
        self.assertEqual(sch.arrows[0]["cls"], "sec")

    def test_a_compensator_and_an_averaged_model_are_drawn_and_pass_as_static_figures(self):
        with tempfile.TemporaryDirectory() as folder:
            for edition in ("wide", "narrow"):
                lib.set_edition(edition)
                fig = figure()
                sch = Schematic(fig, y=30)
                op = sch.part("opamp", (12, 4), label="U")
                r1 = sch.part("resistor", (5, 3), "left", label="R1")
                r2 = sch.part("resistor", (12, -1), "left", label="R2")
                source = sch.part("source_controlled_v", (22, 6), label="D v")
                ideal = sch.part("transformer_ideal", (28.25, 6), label="1 : D")
                stray = sch.part("capacitor", (34, 6), cls="sec dash", label="C")
                sch.wire(sch.terminal((1, 3), "in", "left"), r1.pin("a"))
                sch.wire(r1.pin("b"), op.pin("n"))
                sch.wire((8.5, 3), (8.5, -1), r2.pin("a"))
                sch.wire(r2.pin("b"), (15.5, -1), (15.5, 4), op.pin("out"))
                sch.wire(op.pin("out"), sch.terminal((18, 4), "out"))
                sch.wire(op.pin("p"), (9, 5), (9, 7))
                sch.part("ground_signal", (9, 7))
                sch.wire(source.pin("p"), (22, 3), (27, 3), ideal.pin("p1"))
                sch.wire(source.pin("n"), (22, 9), (27, 9), ideal.pin("p2"))
                sch.wire(ideal.pin("s1"), (29.5, 3), (34, 3), stray.pin("a"), cls="sec dash")
                sch.wire(ideal.pin("s2"), (29.5, 9), (34, 9), stray.pin("b"), cls="sec dash")
                sch.part("ground_chassis", (31.5, 9))
                sch.draw()
                path = Path(folder) / f"more.{edition}.svg"
                path.write_text(fig.render(), encoding="utf-8")
                interactive.check_frame(path, edition)
                self.assertIn('class="sec dash"', path.read_text(encoding="utf-8"))
        lib.set_edition("wide")


class BlockDiagramRules(unittest.TestCase):
    def setUp(self):
        lib.set_edition("wide")

    def tearDown(self):
        lib.set_edition("wide")

    @staticmethod
    def loop(fig: Figure, blocks: int = 3) -> BlockDiagram:
        bd = BlockDiagram(fig, y=40)
        bd.signal("r")
        error = bd.sum(below=MINUS)
        for k in range(blocks):
            bd.block(("controller", "modulator", "power stage", "output filter", "load network", "a sixth long block", "and a seventh one")[k], "G(s)")
        bd.signal("y")
        bd.feedback(to=error, via=[("sensor", "H(s)")], label="measured")
        return bd

    def test_blocks_are_of_one_size_and_evenly_spaced_on_one_line(self):
        fig = figure()
        self.loop(fig).draw()
        blocks = re.findall(r'<rect x="([0-9.]+)" y="([0-9.]+)" width="([0-9.]+)" height="([0-9.]+)"', fig.render())
        forward = [b for b in blocks if b[1] == blocks[0][1]]
        self.assertEqual(len(forward), 3)
        self.assertEqual(len({(b[2], b[3]) for b in forward}), 1)                      # one width, one height
        starts = [float(b[0]) for b in forward]
        self.assertAlmostEqual(starts[1] - starts[0], starts[2] - starts[1], places=1)  # one distance
        self.assertEqual(len({b[3] for b in blocks}), 1)                                # the sensor has the same height

    def test_a_long_path_runs_top_to_bottom_on_a_phone(self):
        lib.set_edition("narrow")
        fig = figure()
        self.loop(fig, 4).draw()
        self.assertTrue(fig.grows)
        blocks = re.findall(r'<rect x="([0-9.]+)" y="([0-9.]+)" width="([0-9.]+)"', fig.render())
        self.assertEqual(len({b[0] for b in blocks[:4]}), 1)     # the forward path stands in one column
        self.assertEqual(len({b[1] for b in blocks[:4]}), 4)
        with self.assertRaisesRegex(ValueError, "fixed canvas"):
            self.loop(figure(fixed=True), 4).draw()

    def test_a_glyph_stands_clear_of_the_line_under_it(self):
        import block_kit

        for edition in ("wide", "narrow"):
            lib.set_edition(edition)
            for name in block_kit.GLYPHS:
                fig, seen = figure(), []
                bd = BlockDiagram(fig, y=80)
                bd.glyph = lambda glyph, cx, cy: seen.append(cy)
                bd.signal("r")
                bd.block(glyph=name, sub="one line")
                bd.signal("y")
                bd.draw()
                top = min(float(y) for y in re.findall(r'<rect x="[0-9.]+" y="([0-9.]+)"', fig.render()))
                baseline = float(re.search(r'<text x="[0-9.]+" y="([0-9.]+)"[^>]*>one line<', fig.render()).group(1))
                half = lib.units(block_kit.GLYPH_HALF.get(name, 6.0))
                self.assertGreaterEqual(seen[0] - half, top + lib.units(1.9), (edition, name))
                self.assertLessEqual(seen[0] + half, baseline - lib.size("small") * 0.75 - lib.units(1.9), (edition, name))
        bd = BlockDiagram(figure(), y=80)
        bd.height = lib.units(10.0)
        with self.assertRaisesRegex(ValueError, "too low for the glyph 'delay' and a line under it"):
            bd.draw_block(0.0, 80.0, 60.0, {"glyph": "delay", "sub": "one line"})

    def test_a_local_return_runs_above_the_line_and_a_group_is_outlined(self):
        for edition in ("wide", "narrow"):
            lib.set_edition(edition)
            fig = figure()
            bd = BlockDiagram(fig, y=80)
            bd.signal("r")
            error = bd.sum(below=MINUS)
            windup = bd.sum(above=MINUS)
            bd.block("PI")
            limiter = bd.block(glyph="saturation", sub="limit")
            bd.block(glyph="comparator", sub="PWM")
            bd.block("G(s)", "plant")
            bd.signal("y")
            bd.feedback(to=windup, take=limiter, level=0, via=[("K", None)], label="anti-windup")
            bd.feedback(to=error, via=[("H(s)", "sensor")])
            bd.group(windup, limiter, "digital controller")
            bd.draw()
            svg = fig.render()
            self.assertEqual(svg.count('class="sec dash o"'), 1, edition)
            for word in ("anti-windup", "digital controller", "sensor"):
                self.assertIn(word, svg, edition)
            self.assertEqual(fig.grows, True)
        lib.set_edition("wide")
        bd = BlockDiagram(figure(), y=80)
        bd.signal("r")
        plain = bd.sum(below=MINUS)
        block = bd.block("G")
        with self.assertRaisesRegex(ValueError, "a sign for what comes from above"):
            bd.feedback(to=plain, take=block, level=0)
        with self.assertRaisesRegex(ValueError, "names the element after which it is taken"):
            bd.feedback(to=bd.sum(above="+"), level=0)

    def test_a_path_too_long_for_the_wide_edition_is_refused(self):
        with self.assertRaisesRegex(ValueError, "does not fit one line"):
            self.loop(figure(), 7).draw()

    def test_what_breaks_a_rule_is_refused(self):
        bd = BlockDiagram(figure(), y=40)
        bd.signal("r")
        with self.assertRaisesRegex(ValueError, "two signal names in a row"):
            bd.signal("again")
        plain = bd.sum()
        with self.assertRaisesRegex(ValueError, "a sign for what comes from below"):
            bd.feedback(to=plain)
        with self.assertRaisesRegex(ValueError, "a sign for what comes from above"):
            bd.inject(plain, "d")
        with self.assertRaisesRegex(ValueError, "unknown glyph"):
            bd.block(glyph="spiral")
        with self.assertRaisesRegex(ValueError, "a title or a glyph"):
            bd.block("PI", glyph="saturation")
        bd.block("PI")
        with self.assertRaisesRegex(ValueError, "name the arrow that leaves"):
            bd.draw()


class Output(unittest.TestCase):
    def test_a_kit_drawing_is_a_static_figure_in_both_editions(self):
        with tempfile.TemporaryDirectory() as folder:
            for edition in ("wide", "narrow"):
                lib.set_edition(edition)
                fig = figure()
                sch = Schematic(fig, 40, 20, 10)
                buck(sch)
                sch.node((10, 5))
                sch.draw()
                bd = BlockDiagram(fig, y=170)
                bd.signal("r")
                error = bd.sum(below=MINUS)
                bd.block(glyph="saturation", sub="limit")
                bd.block(glyph="pwm", sub="PWM")
                bd.signal("y")
                bd.feedback(to=error)
                bd.draw()
                path = Path(folder) / f"kit.{edition}.svg"
                path.write_text(fig.render(), encoding="utf-8")
                interactive.check_frame(path, edition)  # the allow-list of a static drawing, text of 11 px and more
            lib.set_edition("wide")


# ---- single-line diagrams, machines and sources of energy
ONE_PIN = ("machine", "load", "grid", "wind_turbine")
TWO_PIN = ("machine_circuit", "machine_dc", "transformer_2w", "breaker", "disconnector", "impedance", "converter", "pv_cell", "pv_module",
           "battery_cell", "battery")
INSIDE = {"machine": ("IM", "3~"), "machine_circuit": "M", "machine_dc": ("G", "="), "converter": ("=", "3~"),
          "transformer_2w": ("delta", "star_earthed"), "transformer_3w": ("star", "delta", None)}
MARKS = {"transformer_2w": 1 + 6, "transformer_3w": 3 + 1}  # strokes of the connections given in INSIDE


def frame(test: unittest.TestCase, fig: Figure, edition: str) -> str:
    """The figure as SVG text, checked as a static drawing of its edition with its text inside the canvas."""
    svg = fig.render()
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / f"drawing.{edition}.svg"
        path.write_text(svg, encoding="utf-8")
        interactive.check_frame(path, edition)
    for x, cls, anchor, body in re.findall(r'<text x="([0-9.-]+)" y="[0-9.-]+" class="([^"]*)" text-anchor="(\w+)">(.*?)</text>', svg):
        width = lib.text_width(body, "title" if "t" in cls.split() else "small" if "s" in cls.split() else "text")
        left = float(x) - {"start": 0.0, "middle": width / 2, "end": width}[anchor]
        test.assertGreaterEqual(left, 0.0, f"{body!r} begins outside the canvas ({edition})")
        test.assertLessEqual(left + width, lib.WIDTH, f"{body!r} ends outside the canvas ({edition})")
    return svg


class SingleLineSymbols(unittest.TestCase):
    def setUp(self):
        lib.set_edition("wide")

    def tearDown(self):
        lib.set_edition("wide")

    def test_the_new_symbols_are_registered_with_their_terminals_on_the_grid(self):
        for kind in ONE_PIN:
            self.assertEqual(KINDS[kind]["pins"], {"t": [0.0, 0.0]}, kind)
        for kind in TWO_PIN:
            self.assertEqual(sorted(KINDS[kind]["pins"].values()), [[0.0, -2.0], [0.0, 2.0]], kind)  # four steps long, like every two-terminal symbol
        self.assertEqual(KINDS["ct"]["pins"], {"a": [0.0, -2.0], "b": [0.0, 2.0], "s": [1.0, 0.0]})
        self.assertEqual(KINDS["transformer_3w"]["pins"], {"p": [0.0, -2.0], "s": [-1.0, 2.0], "t": [1.0, 2.0]})
        for kind in ONE_PIN + TWO_PIN + ("ct", "transformer_3w"):
            spec = KINDS[kind]
            x0, y0, x1, y1 = spec["box"]
            for x, y in spec["pins"].values():
                self.assertEqual((x * 2, y * 2), (round(x * 2), round(y * 2)), f"{kind} has a terminal off the half step")
                self.assertTrue(x0 <= x <= x1 and y0 <= y <= y1, kind)
            for item in spec["outline"]:  # every stroke lies inside the box the rules reckon with
                numbers = [float(t) for t in re.findall(r"-?\d+(?:\.\d+)?", item["d"])]
                for x, y in zip(numbers[::2], numbers[1::2]):
                    self.assertTrue(x0 - 1e-9 <= x <= x1 + 1e-9 and y0 - 1e-9 <= y <= y1 + 1e-9, (kind, item["d"]))

    def test_every_new_symbol_is_drawn_whichever_way_it_points_in_both_editions(self):
        for edition in ("wide", "narrow"):
            lib.set_edition(edition)
            for kind in ONE_PIN + TWO_PIN + ("ct", "transformer_3w"):
                for orient in (("down",) if kind == "wind_turbine" else ("up", "right", "down", "left")):
                    fig = figure()
                    sch = Schematic(fig, 220, 100, 14)
                    part = sch.part(kind, (0, 0), orient, inside=INSIDE.get(kind, ()), label="X", open_pins=tuple(KINDS[kind]["pins"]))
                    sch.draw()
                    svg = frame(self, fig, edition)
                    self.assertEqual(svg.count("<path"), len(KINDS[kind]["outline"]) + MARKS.get(kind, 0), (kind, orient))
                    for x, y in part.pins.values():
                        self.assertEqual((x * 2, y * 2), (round(x * 2), round(y * 2)), (kind, orient))

    def test_what_stands_inside_a_symbol_is_upright_text_or_an_upright_mark(self):
        for orient in ("up", "left"):
            fig = figure()
            sch = Schematic(fig, 100, 60, 13)
            machine = sch.part("machine", (0, 0), orient, inside=("IM", "3~"), open_pins=("t",))
            converter = sch.part("converter", (10, 0), orient, inside=("=", "3~"), open_pins=("a", "b"))
            sch.part("transformer_2w", (18, 0), orient, inside=("delta", "star"), open_pins=("p", "s"))
            sch.draw()
            svg = fig.render()
            texts = re.findall(r'<text x="([0-9.]+)" y="([0-9.]+)" class="s" text-anchor="middle">([^<]+)</text>', svg)
            self.assertEqual([t[2] for t in texts], ["IM", "3~", "=", "3~"], orient)
            centre = machine.place((0, 2))
            self.assertEqual({t[0] for t in texts[:2]}, {lib.n(sch.cx(centre[0]))}, orient)  # one above the other, in the middle of the circle
            self.assertLess(float(texts[0][1]), sch.cy(centre[1]) + lib.size("small") * 0.36)
            self.assertGreater(float(texts[1][1]), sch.cy(centre[1]) + lib.size("small") * 0.36)

            def away(text, pin):
                return abs(float(text[0]) - sch.cx(converter.pin(pin)[0])) + abs(float(text[1]) - sch.cy(converter.pin(pin)[1]))

            self.assertLess(away(texts[2], "a"), away(texts[2], "b"), orient)  # each mark on the side of its terminal
            self.assertLess(away(texts[3], "b"), away(texts[3], "a"), orient)
            # The star stands on its foot however the transformer lies: three strokes from one point, one straight down.
            star = re.findall(r'<path d="M ([0-9.]+) ([0-9.]+) L ([0-9.]+) ([0-9.]+)" class="ink"/>', svg)[-3:]
            self.assertEqual(len({(a, b) for a, b, _, _ in star}), 1, orient)
            self.assertEqual(sum(a == c and float(d) > float(b) for a, b, c, d in star), 1, orient)

    def test_what_a_symbol_does_not_take_inside_is_refused(self):
        sch = Schematic(figure(), 40, 20, 13)
        for kind, inside, pattern in (("resistor", "R", "resistor holds nothing inside"), ("machine", (), "one to three letters"),
                                      ("machine", "PMSM", "one to three letters"), ("machine", ("M", "DC"), "on a second line, one of = ~ 3~"),
                                      ("converter", ("=",), "two marks inside"), ("converter", ("=", "AC"), "two marks inside"),
                                      ("transformer_2w", ("star",), "one connection for each of its 2 windings"),
                                      ("transformer_3w", ("star", "zigzag", None), "None or one of star, star_earthed, delta")):
            with self.subTest(kind=kind, inside=inside), self.assertRaisesRegex(ValueError, pattern):
                sch.part(kind, (2, 2), inside=inside)
        with self.assertRaisesRegex(ValueError, "wind_turbine stands on its foot: place it with orient 'down'"):
            sch.part("wind_turbine", (2, 2))

    def test_letters_that_do_not_fit_their_symbol_at_the_scale_are_refused(self):
        lib.set_edition("narrow")
        for kind, inside in (("machine", ("IM", "3~")), ("converter", ("=", "3~"))):
            for scale, fits in ((14.5, True), (9.0, False)):
                sch = Schematic(figure(), 100, 60, scale)
                sch.part(kind, (0, 0), inside=inside, open_pins=tuple(KINDS[kind]["pins"]))
                if fits:
                    sch.draw()
                    continue
                with self.assertRaisesRegex(ValueError, rf"does not fit inside the {kind} at \(0, 0\) at 9 units a step in the narrow edition; it needs a larger scale"):
                    sch.draw()
        sch = Schematic(figure(), y=20)  # where the kit chooses the scale, the refusal also says why a larger one was not taken
        machine = sch.part("machine", (0, 0), "left", inside=("IM", "3~"))
        sch.wire(sch.terminal((-44, 0)), machine.pin("t"))
        with self.assertRaisesRegex(ValueError, "does not fit inside the machine .* At a larger scale: Schematic: the drawing with its labels is wider than the canvas"):
            sch.draw()

    def test_a_wire_or_a_terminal_that_ends_on_a_busbar_is_connected_and_gets_no_dot(self):
        for edition in ("wide", "narrow"):
            lib.set_edition(edition)
            fig = figure()
            sch = Schematic(fig, y=30)
            bar = sch.bus((0, 4), 12, label="bus", value="400 V")
            upright = sch.bus((16, 0), 8, "v", label="DC")
            self.assertEqual((bar.point(0), bar.point(4.5), bar.point(12), upright.point(3)), ((0, 4), (4.5, 4), (12, 4), (16, 3)))
            feeder = sch.part("breaker", (3, 1))
            sch.wire(sch.terminal((3, -2)), feeder.pin("a"))
            sch.wire(feeder.pin("b"), bar.point(3))                    # a wire that ends on the bar
            sch.part("load", bar.point(3))                             # a terminal on the bar: the load hangs from the same point
            cable = sch.part("impedance", (9, 7))
            sch.wire(bar.point(9), cable.pin("a"))
            sch.wire(cable.pin("b"), (9, 10), (14, 10), (14, 6), upright.point(6))
            sch.wire(bar.point(12), (14, 4), (14, 2), upright.point(2))  # at the very end of a bar
            sch.draw()
            svg = frame(self, fig, edition)
            bars = re.findall(r'<rect x="[0-9.]+" y="[0-9.]+" width="([0-9.]+)" height="([0-9.]+)" rx="0" class="inkf" style="stroke:none"/>', svg)
            self.assertEqual(len(bars), 2, edition)
            self.assertAlmostEqual(float(bars[0][1]), 3 * lib.units(lib.EDITIONS[edition]["mid"]), places=1)   # as thick as three lines
            self.assertAlmostEqual(float(bars[0][0]), 12 * sch.g, places=1)
            self.assertEqual(len(re.findall(r'<circle [^>]*class="inkf" style="stroke:none"/>', svg)), 0, edition)  # no dot on a bar
            for word in ("bus", "400 V", "DC"):
                self.assertIn(f">{word}<", svg)

    def test_what_breaks_a_rule_of_the_busbar_is_refused(self):
        def crossing(sch):
            sch.bus((0, 4), 8)
            sch.wire(sch.terminal((4, 0)), sch.terminal((4, 8)))

        def at_the_end(sch):
            sch.bus((0, 4), 8)
            sch.wire(sch.terminal((8, 0)), sch.terminal((8, 8)))

        def along(sch):
            bar = sch.bus((0, 4), 8)
            sch.wire(bar.point(2), (12, 4), sch.terminal((12, 8)))

        def through_a_body(sch):
            sch.part("resistor", (4, 4), open_pins=("a", "b"))
            sch.bus((0, 4), 8)

        def off_grid(sch):
            sch.bus((0.25, 4), 8)

        def dangling(sch):
            sch.bus((0, 4), 8)
            sch.wire((4, 4), (4, 7))

        for build, pattern in ((crossing, r"crosses the busbar at \(0, 4\) without ending on it; .* end the wire at \(4, 4\)"),
                               (at_the_end, r"crosses the busbar at \(0, 4\) without ending on it"), (along, r"lies on the busbar at \(0, 4\)"),
                               (through_a_body, r"the busbar at \(0, 4\) passes through resistor"), (off_grid, "the busbar at .* is off the half-step grid"),
                               (dangling, r"ends in the air at \(4, 7\)")):
            with self.subTest(pattern=pattern):
                SchematicRules.refused(self, build, pattern)
        sch = Schematic(figure(), 40, 20, 10)
        with self.assertRaisesRegex(ValueError, "lies flat .* or stands upright"):
            sch.bus((0, 0), 4, "d")
        with self.assertRaisesRegex(ValueError, "one step long at least"):
            sch.bus((0, 0), 0.5)
        with self.assertRaisesRegex(ValueError, "is 4 steps long and has no grid point 5 steps along it"):
            sch.bus((0, 0), 4).point(5)
        with self.assertRaisesRegex(ValueError, "no grid point 1.3 steps along it"):
            sch.bus((0, 2), 4).point(1.3)

    def test_a_relay_is_a_block_joined_to_the_tap_of_a_current_transformer(self):
        fig = figure()
        sch = Schematic(fig, y=24)
        ct = sch.part("ct", (2, 2), label="CT", side="left")
        sch.wire(sch.terminal((2, -1)), ct.pin("a"))
        sch.wire(ct.pin("b"), sch.terminal((2, 5)))
        sch.box(5, 1, 5, 2, ["relay"])
        sch.wire(ct.pin("s"), (5, 2))                                  # ends on the edge of the block
        sch.draw()
        self.assertIn(">relay<", frame(self, fig, "wide"))
        sch = Schematic(figure(), y=24)
        sch.part("ct", (2, 2), open_pins=("a", "b"))
        with self.assertRaisesRegex(ValueError, r"ends in the air at \(3\.0, 2\.0\)"):  # the tap is a terminal like any other
            sch.draw()

    def test_a_shaft_is_a_double_line_from_the_circle_of_a_machine_to_what_it_turns(self):
        for edition in ("wide", "narrow"):
            lib.set_edition(edition)
            fig = figure()
            sch = Schematic(fig, y=24)
            motor = sch.part("machine", (0, 2), "left", inside="M", open_pins=("t",))
            sch.box(6, 1, 5, 2, ["load"])
            sch.shaft(motor, (6, 2), label="shaft")
            generator = sch.part("machine_circuit", (2, 9), "left", inside="G", open_pins=("a", "b"))
            sch.shaft(motor, (2, generator.box[1]), label="belt", side="left")  # downwards, to the circle of a second machine
            self.assertEqual([(s["from"], s["to"]) for s in sch.shafts], [((3.75, 2), (6, 2)), ((2, 3.75), (2, 7.25))])  # from rim to rim
            sch.draw()
            svg = frame(self, fig, edition)
            pairs = re.findall(r'<line x1="([0-9.]+)" y1="([0-9.]+)" x2="([0-9.]+)" y2="([0-9.]+)" class="ink"/>', svg)
            self.assertEqual(len(pairs), 4, edition)                                           # two lines for each shaft
            self.assertAlmostEqual(float(pairs[1][1]) - float(pairs[0][1]), 0.3 * sch.g, places=1)   # side by side
            for word in ("shaft", "belt"):
                self.assertIn(f">{word}<", svg)
        lib.set_edition("wide")
        sch = Schematic(figure(), 40, 20, 10)
        motor = sch.part("machine", (0, 2), "left", inside="M", open_pins=("t",))
        with self.assertRaisesRegex(ValueError, "resistor has no shaft; a shaft leaves a machine"):
            sch.shaft(sch.part("resistor", (12, 2)), (14, 2))
        for to in ((6, 3), (3, 2)):                                                           # not level with the centre; inside the circle
            with self.assertRaisesRegex(ValueError, r"runs level with its centre \(2, 2\)"):
                sch.shaft(motor, to)

        def in_the_air(sch):
            sch.shaft(sch.part("machine", (0, 2), "left", inside="M", open_pins=("t",)), (6, 2))

        def through_a_body(sch):
            sch.shaft(sch.part("machine", (0, 2), "left", inside="M", open_pins=("t",)), (12, 2))
            sch.part("breaker", (7, 2), open_pins=("a", "b"))
            sch.box(12, 1, 4, 2, ["load"])

        def towards_the_terminal(sch):
            sch.shaft(sch.part("machine", (0, 2), "left", inside="M", open_pins=("t",)), (0, 2))

        for build, pattern in ((in_the_air, r"the shaft of the machine at \(0, 2\) ends in the air at \(6, 2\)"),
                               (through_a_body, r"the shaft of the machine at \(0, 2\) passes through breaker"),
                               (towards_the_terminal, r"the shaft of the machine at \(0, 2\) passes through machine")):
            with self.subTest(pattern=pattern):
                SchematicRules.refused(self, build, pattern)


# ---- phasor diagrams
class PhasorRules(unittest.TestCase):
    def setUp(self):
        lib.set_edition("wide")

    def tearDown(self):
        lib.set_edition("wide")

    @staticmethod
    def generator(fig: Figure, **options) -> tuple:
        current = cmath.rect(10.0, -math.atan2(3.0, 4.0))
        diagram = PhasorDiagram(fig, 20, 10, 400, 170, **options)
        v = diagram.phasor(230.0, "V", "voltage", cls="s1")
        i = diagram.phasor(current, "I", "current", cls="s2")
        drop = diagram.phasor(20j * current, "jXI", "voltage", cls="s4", on=v)
        e = diagram.phasor(v.value + drop.value, "E", "voltage", cls="s3")
        return diagram, v, i, drop, e

    def test_phasors_are_arrows_to_two_scales_with_a_chain_that_closes(self):
        self.assertIs(tools.PhasorDiagram, PhasorDiagram)  # handed on to the figure modules beside the two other kits
        for edition in ("wide", "narrow"):
            lib.set_edition(edition)
            fig = figure()
            diagram, v, i, drop, e = self.generator(fig)
            diagram.axis("reference")
            diagram.angle(v, e, "d")
            diagram.angle(v, i, "phi")
            diagram.draw()
            svg = frame(self, fig, edition)
            self.assertEqual(len(re.findall(r'<polygon [^>]*class="s[1-4]f"', svg)), 4, edition)     # one head for each phasor
            self.assertEqual(svg.count('class="sec thin"'), 2, edition)                             # two arcs
            self.assertEqual(svg.count('class="zero thin"'), 1, edition)                            # the reference axis
            for name in ("V", "I", "jXI", "E", "d", "phi", "reference"):
                self.assertEqual(svg.count(f">{name}<"), 1, (edition, name))
            volt, ampere = diagram.scales["voltage"], diagram.scales["current"]
            self.assertAlmostEqual(abs(i.value) * ampere, 0.6 * abs(e.value) * volt, places=6)      # the longest current against the longest voltage
            self.assertEqual(diagram.at(drop, drop.tail), diagram.at(v, v.tip))                     # the drop stands on the tip of V
            for a, b in zip(diagram.at(drop, drop.tip), diagram.at(e, e.tip)):
                self.assertAlmostEqual(a, b, places=9)                                              # and ends where E ends
            self.assertLess(diagram.at(e, e.tip)[1], diagram.origin[1])                             # a positive imaginary part points up
            self.assertGreater(diagram.at(i, i.tip)[1], diagram.origin[1])
            for phasor in diagram.phasors:                                                          # every arrow inside its box
                for x, y in (diagram.at(phasor, phasor.tail), diagram.at(phasor, phasor.tip)):
                    self.assertTrue(20 <= x <= 420 and 10 <= y <= 180, (edition, phasor.name))
            boxes = [box for box, _ in diagram.placed]
            self.assertEqual(len(boxes), 6)
            for k, box in enumerate(boxes):                                                         # no name on an arrow, an arc, the axis or a name
                self.assertFalse(any(diagram.meets(a, b, box) for _, a, b in diagram.lines), (edition, k))
                self.assertFalse(any(box[0] < o[2] and o[0] < box[2] and box[1] < o[3] and o[1] < box[3] for o in boxes[k + 1:]), (edition, k))

    def test_an_angle_is_marked_the_short_way_round_about_the_common_start(self):
        fig = figure()
        diagram = PhasorDiagram(fig, 20, 10, 400, 180)
        a = diagram.phasor(cmath.rect(1.0, math.radians(170.0)), "a")
        b = diagram.phasor(cmath.rect(1.0, math.radians(-170.0)), "b")
        diagram.angle(a, b, "20")
        diagram.draw()
        arc = re.search(r'<polyline points="([^"]+)" class="sec thin"/>', fig.render()).group(1).split()
        self.assertLess(max(float(point.split(",")[0]) for point in arc), diagram.origin[0])  # through 180 degrees, at the left of the origin
        self.assertEqual(len(arc), int(20.0 / 3.0) + 1)

    def test_frames_of_one_figure_are_drawn_to_given_scales_about_a_given_origin(self):
        first, *_ = self.generator(figure())
        first.draw()
        second, v, *_ = self.generator(figure(), scales=first.scales, origin=first.origin)
        second.draw()
        self.assertEqual((second.scales, second.origin), (first.scales, first.origin))
        self.assertEqual(second.at(v, v.tip), first.at(first.phasors[0], first.phasors[0].tip))
        for options, pattern in (({"scales": {"voltage": 1.0}, "origin": (100, 100)}, "name every scale; missing: current"),
                                 ({"scales": first.scales}, "missing: the origin"),
                                 ({"scales": {"voltage": 5.0, "current": 5.0}, "origin": (100, 100)}, "the phasor 'V' leaves the box at the scale given for 'voltage'")):
            with self.subTest(pattern=pattern), self.assertRaisesRegex(ValueError, pattern):
                self.generator(figure(), **options)[0].draw()

    def test_what_breaks_a_rule_is_refused(self):
        diagram = PhasorDiagram(figure(), 20, 10, 400, 170)
        v = diagram.phasor(230.0, "V", "voltage")
        with self.assertRaisesRegex(ValueError, "the phasor 'zero' is zero and has no direction"):
            diagram.phasor(0.0, "zero")
        with self.assertRaisesRegex(ValueError, "'I' stands on the tip of 'V', which is drawn to another scale"):
            diagram.phasor(5.0, "I", "current", on=v)
        with self.assertRaisesRegex(ValueError, "at its \"tip\" or beside its \"middle\", not 'left'"):
            diagram.phasor(5.0, "I", "current", place="left")
        diagram.draw()
        with self.assertRaisesRegex(ValueError, "drawn twice"):
            diagram.draw()
        with self.assertRaisesRegex(ValueError, "no phasor"):
            PhasorDiagram(figure(), 20, 10, 400, 170).draw()

        def short(diagram):
            diagram.phasor(230.0, "V")
            diagram.phasor(2.0, "drop")

        def names_collide(diagram):
            diagram.phasor(1.0, "first")
            diagram.phasor(0.999, "second")

        def no_room(diagram):
            diagram.phasor(1.0, "a name longer than the box")

        def apart(diagram):
            v = diagram.phasor(1.0, "V")
            diagram.angle(v, diagram.phasor(0.5j, "drop", on=v), "x")

        def no_arc(diagram):
            diagram.angle(diagram.phasor(1.0, "V"), diagram.phasor(1j, "I", "current"), "phi")

        def close(diagram):
            a = diagram.phasor(1.0, "A", place="middle")
            diagram.angle(a, diagram.phasor(cmath.rect(1.0, math.radians(3.0)), "B", place="middle"), "a long name of an angle")

        def axis(diagram):
            diagram.phasor(cmath.rect(1.0, math.radians(-4.0)), "V", place="middle")
            diagram.axis("the reference axis, which is the terminal voltage of the machine")

        for build, box, share, pattern in (
                (short, (400, 170), 0.6, "the phasor 'drop' is too short to be seen beside the longest of the scale 'voltage'"),
                (names_collide, (300, 14), 0.6, "no free place for the name of 'second'; at its tip it would lie on the name of 'first'"),
                (no_room, (60, 60), 0.6, "no free place for the name of 'a name longer than the box'; at its tip it would lie on the edge of the box"),
                (apart, (400, 170), 0.6, "the angle between 'V' and 'drop' cannot be marked: the two phasors do not start at one point"),
                (no_arc, (400, 170), 0.04, "the angle between 'V' and 'I' cannot be marked: 'I' is too short to hold its arc"),
                (close, (400, 170), 0.6, "no free place for the name of the angle between 'A' and 'B'; beside its arc it would lie on the arrow of '[AB]'"),
                (axis, (400, 170), 0.6, "the name of the reference axis would lie on the (arrow|name) of 'V'")):
            with self.subTest(pattern=pattern):
                diagram = PhasorDiagram(figure(), 20, 10, *box, share=share)
                build(diagram)
                with self.assertRaisesRegex(ValueError, pattern):
                    diagram.draw()


# ---- two channels and the glyphs added for the three subjects
class TwoChannels(unittest.TestCase):
    def setUp(self):
        lib.set_edition("wide")

    def tearDown(self):
        lib.set_edition("wide")

    @staticmethod
    def pair(fig: Figure, links: bool = True, wider: str = "a wider controller") -> dict:
        d = BlockDiagram(fig, y=58)
        q = d.channel()
        out = {"d": d, "q": q}
        d.signal("r")
        out["error_d"] = d.sum(above=MINUS)
        out["pi_d"] = d.block("PI")
        out["shared"] = d.block("PWM", "inverter")
        out["sum_d"] = d.sum(below="+")
        out["plant_d"] = d.block("1/(R + sL)")
        d.signal("i")
        q.signal("a longer name" if wider else "q")
        out["error_q"] = q.sum(below=MINUS)
        out["pi_q"] = q.block(wider or "PID")
        q.share(out["shared"])
        out["sum_q"] = q.sum(above=MINUS)
        out["plant_q"] = q.block("G")
        q.signal("u")
        d.feedback(to=out["error_d"], take=out["plant_d"], level=0)
        q.feedback(to=out["error_q"])
        if links:
            d.link(out["plant_d"], out["sum_q"], "wL")
            q.link(out["plant_q"], out["sum_d"], "wL")
        return out

    def test_two_channels_share_their_columns_a_block_and_two_links(self):
        for edition in ("wide", "narrow"):
            lib.set_edition(edition)
            fig = figure()
            made = self.pair(fig, wider="a wider controller" if edition == "wide" else "")  # a phone has room for short texts only
            made["d"].draw()
            svg = frame(self, fig, edition)
            d, q = made["d"], made["q"]
            self.assertEqual([(e["x0"], e["w"]) for e in d.elements], [(e["x0"], e["w"]) for e in q.elements], edition)  # the same columns
            self.assertGreaterEqual(made["pi_d"]["w"], q.block_text_width(made["pi_q"]) - 1e-9)   # as wide as the wider text needs
            self.assertEqual(made["pi_d"]["w"], made["pi_q"]["w"])
            self.assertEqual([(a["x0"], a["x1"]) for a in d.arrows], [(a["x0"], a["x1"]) for a in q.arrows], edition)
            self.assertEqual(svg.count(">inverter<"), 1, edition)                                 # the shared block once,
            heights = sorted(float(h) for h in re.findall(r'<rect [^>]*height="([0-9.]+)" rx="[0-9.]+" class="neutral f"/>', svg))
            self.assertEqual(len(heights), 5, edition)
            self.assertAlmostEqual(heights[-1], heights[0] + q.y - d.y, places=1)                 # across both lines
            self.assertGreater(q.y - d.y, d.height + lib.units(30.0))                             # with room for two lanes between the channels
            self.assertEqual(svg.count(">wL<"), 2, edition)
            dots = re.findall(r'<circle cx="([0-9.]+)" cy="([0-9.]+)" r="[0-9.]+" class="inkf" style="stroke:none"/>', svg)
            self.assertEqual(len(dots), 4, edition)                                               # a feedback path and a link leave each output
            self.assertEqual(len({x for x, _ in dots}), 3, edition)                               # the two links at places of their own
            names = re.findall(r'<text x="([0-9.]+)" y="[0-9.]+" class="s" text-anchor="end">([^<]+)</text>', svg)
            self.assertEqual({name for _, name in names}, {"i", "u"}, edition)                    # the outputs are named at the end of their arrows,
            for x, name in names:
                self.assertGreater(float(x) - lib.text_width(name, "small"), d.arrows[-1]["x0"] + lib.units(27.0), edition)  # clear of the dots

    def test_two_channels_without_links_stand_thirty_pixels_apart(self):
        fig = figure()
        made = self.pair(fig, links=False)
        made["d"].draw()
        self.assertAlmostEqual(made["q"].y - made["d"].y, made["d"].height + lib.units(30.0))
        self.assertEqual(len(re.findall(r'<circle [^>]*class="inkf" style="stroke:none"/>', fig.render())), 2)

    def test_what_breaks_a_rule_of_two_channels_is_refused(self):
        made = self.pair(figure())
        d, q = made["d"], made["q"]
        with self.assertRaisesRegex(ValueError, "the second channel is drawn with the first"):
            q.draw()
        for ring in (d, BlockDiagram(figure(), y=40, ring=True)):
            with self.assertRaisesRegex(ValueError, "one second channel, and a ring has none"):
                ring.channel()
        for channel, element in ((d, made["pi_d"]), (q, made["sum_d"]), (BlockDiagram(figure(), y=40), made["pi_d"])):
            with self.assertRaisesRegex(ValueError, "a shared block is a block of the other channel"):
                channel.share(element)
        for take, to in ((made["plant_q"], made["sum_q"]), (made["plant_d"], made["sum_d"])):
            with self.assertRaisesRegex(ValueError, "leaves after an element of this channel and enters a summing junction of the other"):
                d.link(take, to)
        with self.assertRaisesRegex(ValueError, "a sign for what comes from above"):
            d.link(made["pi_d"], made["error_q"])
        with self.assertRaisesRegex(ValueError, "a sign for what comes from below"):
            q.link(made["pi_q"], made["error_d"])

        def below(made):
            made["d"].loops[0]["level"] = 1

        def above(made):
            made["q"].feedback(to=made["sum_q"], take=made["plant_q"], level=0)

        def group(made):
            made["d"].group(made["error_d"], made["pi_d"], "controller")

        def injected(made):
            made["q"].inject(made["sum_q"], "d")

        def one_sum(made):
            made["d"].link(made["pi_d"], made["sum_q"])

        def one_take(made):
            made["error_q"]["signs"]["above"] = "+"
            made["d"].link(made["plant_d"], made["error_q"])

        def both(made):
            made["d"].links.clear()
            made["q"].feedback(to=made["error_q"], take=made["pi_q"], level=2)
            made["q"].link(made["pi_q"], made["sum_d"])

        def unlike(made):
            made["q"].path.insert(3, {"kind": "sum", "signs": {"left": "+", "below": None, "above": None}})

        def across(made):
            made["d"].links.clear()
            made["error_d"]["signs"]["below"] = "+"
            made["q"].link(made["plant_q"], made["error_d"], "wL")

        def long_name(made):
            made["d"].links[0]["label"] = "a name far longer than the line that carries it between the two channels"

        for build, pattern in ((below, r"the upper returns above its line \(level 0\) and the lower below it"), (above, "the upper returns above its line"),
                               (group, "two channels take no group"), (injected, "the lower one no signal from above"),
                               (one_sum, "a summing junction takes one link"), (one_take, "one link leaves after an element of a channel"),
                               (both, "between two elements one signal is taken, by a link or by a feedback path, not by both"),
                               (unlike, "two channels have the same elements in the same order"),
                               (across, "the link 'wL' would cross the block 'PWM' that both channels pass"),
                               (long_name, "the name of the link 'a name far longer .*' is longer than its line")):
            with self.subTest(pattern=pattern):
                made = self.pair(figure())
                build(made)
                with self.assertRaisesRegex(ValueError, pattern):
                    made["d"].draw()
        lib.set_edition("narrow")
        made = self.pair(figure())
        with self.assertRaisesRegex(ValueError, "two channels do not run top to bottom, and these do not fit one line on a phone"):
            made["d"].draw()

    def test_the_name_of_a_link_may_not_lie_on_another_link(self):
        d = BlockDiagram(figure(), y=58)
        q = d.channel()
        ends = {}
        for name, bd in (("d", d), ("q", q)):
            bd.signal("r")
            ends[name, "first"] = bd.sum(above="+")
            ends[name, "a"] = bd.block("A")
            bd.block("B")
            ends[name, "second"] = bd.sum(above="+")
            ends[name, "c"] = bd.block("C")
            bd.signal("y")
        d.link(ends["d", "a"], ends["q", "second"], "short")  # leaves its channel in the middle of the line of the other link
        d.link(ends["d", "c"], ends["q", "first"], "a name that reaches from the left to the right of its line")
        with self.assertRaisesRegex(ValueError, "the name of the link 'a name that reaches .*' lies on the link 'short'; shorten it"):
            d.draw()

    def test_each_new_glyph_is_a_drawing_of_its_own(self):
        import block_kit

        def drawn(name: str) -> tuple[str, Figure]:
            fig = figure()
            BlockDiagram(fig, y=40).glyph(name, 100.0, 40.0)
            return "".join(fig.items), fig

        seen = {}
        for name, _, _ in NEW_GLYPHS:
            self.assertIn(name, block_kit.GLYPHS)
            seen[name], fig = drawn(name)
            self.assertRegex(seen[name], r"^<(line|polyline|path) ", name)
            half = lib.units(block_kit.GLYPH_HALF.get(name, 6.0))
            self.assertGreaterEqual(fig.first, 40.0 - half - 1e-6, name)  # no higher and no lower than the kit reckons with
            self.assertLessEqual(fig.bottom, 40.0 + half + 1e-6, name)
        self.assertEqual(len(set(seen.values())), len(NEW_GLYPHS))
        self.assertEqual(seen["droop"].count("<line"), 1)
        self.assertEqual((seen["rate"].count('class="sec"'), seen["rate"].count('class="ink"')), (1, 1))  # the step, and what follows it
        self.assertNotIn(drawn("saturation")[0], seen["rate"])                                           # not the limiter again
        self.assertIn(" C", seen["integrator"])


# ---- acceptance drawings: what lessons on power systems, machines and drives, and renewable energy will draw.
# They are fixtures of this test, not figures of a lesson: nothing is written under assets/.
OMEGA_L = "\u03c9" + sym("L")


def course_network() -> Figure:
    """A single-line diagram: grid, four busbars, a transformer, a generator set, two cables, a converter with its sources."""
    fig = Figure(560, T("The course network on one line: one transformer feeds a busbar that a generator set and two cables share",
                        "\u8bfe\u7a0b\u7f51\u7edc\u7684\u5355\u7ebf\u56fe\uff1a\u4e00\u53f0\u53d8\u538b\u5668\u7ed9\u6bcd\u7ebf\u4f9b\u7535\uff0c\u53d1\u7535\u673a\u7ec4\u548c\u4e24\u6761\u7535\u7f06\u5171\u7528\u8fd9\u6761\u6bcd\u7ebf"),
                 T("Single-line diagram; a square is a circuit breaker, a ring on a line a current transformer",
                   "\u5355\u7ebf\u56fe\uff1b\u65b9\u6846\u8868\u793a\u65ad\u8def\u5668\uff0c\u7ebf\u4e0a\u7684\u5706\u73af\u8868\u793a\u7535\u6d41\u4e92\u611f\u5668"),
                 T("A single-line diagram from top to bottom. The grid feeds bus 1 at 11 kV. Through a breaker, a transformer connected "
                   "delta to earthed star and a second breaker it feeds bus 2 at 400 V. From bus 2 hang a generator set behind a breaker, "
                   "cable A with a current transformer and a relay, leading to bus 3 and a load, and cable B, leading to bus 4 with a "
                   "converter that has a photovoltaic module and a battery behind it.",
                   "\u4e00\u5e45\u81ea\u4e0a\u800c\u4e0b\u7684\u5355\u7ebf\u56fe\u3002\u7535\u7f51\u63a5\u5230 11 kV \u7684\u6bcd\u7ebf 1\uff0c\u7ecf\u65ad\u8def\u5668\u3001\u4e09\u89d2\u5f62\u2014\u63a5\u5730\u661f\u5f62\u8054\u7ed3\u7684\u53d8\u538b\u5668\u548c\u7b2c\u4e8c\u53f0\u65ad\u8def\u5668\u63a5\u5230 400 V \u7684\u6bcd\u7ebf 2\u3002"
                   "\u6bcd\u7ebf 2 \u4e0b\u9762\u6302\u7740\u7ecf\u65ad\u8def\u5668\u63a5\u5165\u7684\u53d1\u7535\u673a\u7ec4\u3001\u5e26\u7535\u6d41\u4e92\u611f\u5668\u548c\u7ee7\u7535\u5668\u5e76\u901a\u5411\u6bcd\u7ebf 3 \u548c\u8d1f\u8f7d\u7684\u7535\u7f06 A\uff0c\u4ee5\u53ca\u901a\u5411\u6bcd\u7ebf 4 \u7684\u7535\u7f06 B\uff1b"
                   "\u6bcd\u7ebf 4 \u4e0a\u63a5\u6709\u53d8\u6d41\u5668\uff0c\u53d8\u6d41\u5668\u540e\u9762\u662f\u5149\u4f0f\u7ec4\u4ef6\u548c\u84c4\u7535\u6c60\u3002"))
    bus = lambda k: T(f"bus {k}", f"\u6bcd\u7ebf {k}")
    sch = Schematic(fig, y=22)
    sch.part("grid", (9, 3), "down", label=T("grid", "\u7535\u7f51"), side="left")
    sch.bus((6, 3), 6, label=bus(1), value="11 kV")
    q1 = sch.part("breaker", (9, 6), label=sym("Q", "1"))
    t1 = sch.part("transformer_2w", (9, 11), inside=("delta", "star_earthed"), label=sym("T", "1"), value="11/0.4 kV")
    q2 = sch.part("breaker", (9, 16), label=sym("Q", "2"))
    bus2 = sch.bus((2, 19), 21, label=bus(2), value="400 V")
    sch.wire((9, 3), q1.pin("a"))
    sch.wire(q1.pin("b"), t1.pin("p"))
    sch.wire(t1.pin("s"), q2.pin("a"))
    sch.wire(q2.pin("b"), bus2.point(7))
    q3 = sch.part("breaker", (4, 22), label=sym("Q", "3"), side="left")
    set_ = sch.part("machine", (4, 25), inside="G", label=T("genset", "\u53d1\u7535\u673a\u7ec4"), side="below")
    sch.wire(bus2.point(2), q3.pin("a"))
    sch.wire(q3.pin("b"), set_.pin("t"))
    ct = sch.part("ct", (13, 22), mirror=True)
    sch.box(6, 21, 5, 2, [T("relay", "\u7ee7\u7535\u5668")])
    cable_a = sch.part("impedance", (13, 27), label=T("cable A", "\u7535\u7f06 A"))
    bus3 = sch.bus((11, 30), 4, label=bus(3))
    sch.part("load", bus3.point(2), label=T("load", "\u8d1f\u8f7d"))
    sch.wire(bus2.point(11), ct.pin("a"))
    sch.wire(ct.pin("s"), (11, 22))
    sch.wire(ct.pin("b"), cable_a.pin("a"))
    sch.wire(cable_a.pin("b"), bus3.point(2))
    cable_b = sch.part("impedance", (20, 23), label=T("cable B", "\u7535\u7f06 B"))
    bus4 = sch.bus((17, 26), 6, label=bus(4))
    converter = sch.part("converter", (20, 29), inside=("3~", "="))
    module = sch.part("pv_module", (18, 35), open_pins=("n",), label=T("PV module", "\u5149\u4f0f\u7ec4\u4ef6"), side="below")
    battery = sch.part("battery", (22, 35), open_pins=("n",), label=T("battery", "\u84c4\u7535\u6c60"), side="below")
    sch.wire(bus2.point(18), cable_b.pin("a"))
    sch.wire(cable_b.pin("b"), bus4.point(3))
    sch.wire(bus4.point(3), converter.pin("a"))
    sch.wire(converter.pin("b"), (20, 32))
    sch.wire(module.pin("p"), (18, 32), (22, 32), battery.pin("p"))
    sch.draw()
    return fig


def drive() -> Figure:
    """A drive on one line: source, converter, machine, shaft, load."""
    fig = Figure(120, T("A drive: the converter makes three-phase voltage from a DC source, and the machine turns the load",
                        "\u4f20\u52a8\u7cfb\u7edf\uff1a\u53d8\u6d41\u5668\u628a\u76f4\u6d41\u7535\u6e90\u53d8\u6210\u4e09\u76f8\u7535\u538b\uff0c\u7535\u673a\u5e26\u52a8\u8d1f\u8f7d"),
                 T("Single-line diagram; the double line is the shaft", "\u5355\u7ebf\u56fe\uff1b\u53cc\u7ebf\u8868\u793a\u8f6c\u8f74"),
                 T("A single-line diagram from left to right: a DC source, a converter from DC to three-phase AC, an induction machine "
                   "and, joined to it by a shaft, a block for the load.",
                   "\u4e00\u5e45\u81ea\u5de6\u5411\u53f3\u7684\u5355\u7ebf\u56fe\uff1a\u76f4\u6d41\u7535\u6e90\u3001\u76f4\u6d41\u53d8\u4e09\u76f8\u4ea4\u6d41\u7684\u53d8\u6d41\u5668\u3001\u5f02\u6b65\u7535\u673a\uff0c\u4ee5\u53ca\u901a\u8fc7\u8f6c\u8f74\u4e0e\u7535\u673a\u76f8\u8fde\u7684\u8d1f\u8f7d\u65b9\u6846\u3002"))
    sch = Schematic(fig, y=20)
    source = sch.part("source_dc", (2, 5), label=sym("V", "dc"), side="left")
    converter = sch.part("converter", (8, 3), "left", inside=("=", "3~"), label=T("converter", "\u53d8\u6d41\u5668"))
    machine = sch.part("machine", (12, 3), "left", inside=("IM", "3~"), label=T("machine", "\u7535\u673a"))
    sch.box(18, 2, 5, 2, [T("load", "\u8d1f\u8f7d")])
    sch.wire(source.pin("p"), converter.pin("a"))
    sch.wire(converter.pin("b"), machine.pin("t"))
    sch.part("ground", source.pin("n"))
    sch.shaft(machine, (18, 3), label=T("shaft", "\u8f6c\u8f74"))
    sch.draw()
    return fig


def dc_machine() -> Figure:
    """The armature circuit of a DC machine."""
    fig = Figure(160, T("The armature circuit of a DC machine: resistance and inductance in series with the voltage the rotation induces",
                        "\u76f4\u6d41\u7535\u673a\u7684\u7535\u67a2\u56de\u8def\uff1a\u7535\u963b\u3001\u7535\u611f\u4e0e\u65cb\u8f6c\u611f\u5e94\u51fa\u7684\u7535\u538b\u4e32\u8054"),
                 T("Circuit; the two small rectangles on the circle are the brushes", "\u7535\u8def\u56fe\uff1b\u5706\u4e0a\u7684\u4e24\u4e2a\u5c0f\u77e9\u5f62\u662f\u7535\u5237"),
                 T("A circuit: a DC source at the left, a resistor and an inductor in the upper line, and at the right the armature of a "
                   "DC machine, a circle with two brushes, which closes the loop through the lower line.",
                   "\u4e00\u4e2a\u7535\u8def\uff1a\u5de6\u8fb9\u662f\u76f4\u6d41\u7535\u6e90\uff0c\u4e0a\u9762\u7684\u7ebf\u8def\u4e2d\u4e32\u6709\u7535\u963b\u548c\u7535\u611f\uff0c\u53f3\u8fb9\u662f\u76f4\u6d41\u7535\u673a\u7684\u7535\u67a2\uff08\u5e26\u4e24\u4e2a\u7535\u5237\u7684\u5706\uff09\uff0c\u7ecf\u4e0b\u9762\u7684\u7ebf\u8def\u95ed\u5408\u56de\u8def\u3002"))
    sch = Schematic(fig, y=32)
    source = sch.part("source_dc", (2, 4), label=sym("V", "a"), side="left")
    resistor = sch.part("resistor", (7, 1), "left", label=sym("R", "a"))
    coil = sch.part("inductor", (13, 1), "left", label=sym("L", "a"))
    machine = sch.part("machine_dc", (19, 4), inside="M", label=sym("E"))
    sch.wire(source.pin("p"), (2, 1), resistor.pin("a"))
    sch.wire(resistor.pin("b"), coil.pin("a"))
    sch.wire(coil.pin("b"), (19, 1), machine.pin("a"))  # a step straight down into the brush
    sch.wire(machine.pin("b"), (19, 7), (2, 7), source.pin("n"))
    sch.draw()
    return fig


def plant() -> Figure:
    """Sources of energy on one DC busbar, each behind its converter, and a converter to the grid."""
    fig = Figure(330, T("A plant on a DC bus: every source has its own converter, and one converter joins the bus to the grid",
                        "\u76f4\u6d41\u6bcd\u7ebf\u4e0a\u7684\u7535\u7ad9\uff1a\u6bcf\u4e2a\u7535\u6e90\u6709\u81ea\u5df1\u7684\u53d8\u6d41\u5668\uff0c\u53e6\u6709\u4e00\u53f0\u53d8\u6d41\u5668\u628a\u6bcd\u7ebf\u63a5\u5230\u7535\u7f51"),
                 T("Single-line diagram; the marks in a converter say what it joins: = is DC, 3~ three-phase AC",
                   "\u5355\u7ebf\u56fe\uff1b\u53d8\u6d41\u5668\u4e2d\u7684\u6807\u8bb0\u8868\u793a\u5b83\u4e24\u4fa7\u7684\u7535\u5236\uff1a= \u4e3a\u76f4\u6d41\uff0c3~ \u4e3a\u4e09\u76f8\u4ea4\u6d41"),
                 T("A single-line diagram. At the left, one above the other: a photovoltaic module, a battery and a wind turbine with a "
                   "permanent-magnet machine, each behind a converter. The three converters end on a vertical DC busbar. At the right "
                   "of the busbar a converter from DC to three-phase AC leads to the grid.",
                   "\u4e00\u5e45\u5355\u7ebf\u56fe\u3002\u5de6\u8fb9\u81ea\u4e0a\u800c\u4e0b\u662f\u5149\u4f0f\u7ec4\u4ef6\u3001\u84c4\u7535\u6c60\u548c\u5e26\u6c38\u78c1\u7535\u673a\u7684\u98ce\u529b\u673a\uff0c\u5404\u81ea\u63a5\u5728\u4e00\u53f0\u53d8\u6d41\u5668\u540e\u9762\u3002"
                   "\u4e09\u53f0\u53d8\u6d41\u5668\u90fd\u63a5\u5230\u4e00\u6761\u7ad6\u76f4\u7684\u76f4\u6d41\u6bcd\u7ebf\u4e0a\u3002\u6bcd\u7ebf\u53f3\u8fb9\u662f\u4e00\u53f0\u76f4\u6d41\u53d8\u4e09\u76f8\u4ea4\u6d41\u7684\u53d8\u6d41\u5668\uff0c\u901a\u5411\u7535\u7f51\u3002"))
    sch = Schematic(fig, y=24)
    bus = sch.bus((17, 1), 20, "v", label=T("DC bus", "\u76f4\u6d41\u6bcd\u7ebf"))
    module = sch.part("pv_module", (4, 3), "right", open_pins=("n",), label=T("PV module", "\u5149\u4f0f\u7ec4\u4ef6"), side="below")
    battery = sch.part("battery", (4, 9), "right", open_pins=("n",), label=T("battery", "\u84c4\u7535\u6c60"), side="below")
    turbine = sch.part("wind_turbine", (2.5, 19), "down", label=T("wind turbine", "\u98ce\u529b\u673a"), side="left")
    generator = sch.part("machine", (7, 20), inside="PM")
    sch.wire((7, 19), generator.pin("t"))  # from the line that leaves the foot of the tower
    for source, row, marks in ((module.pin("p"), 3, ("=", "=")), (battery.pin("p"), 9, ("=", "=")), (turbine.pin("t"), 19, ("3~", "="))):
        converter = sch.part("converter", (12, row), "left", inside=marks)
        sch.wire(source, converter.pin("a"))
        sch.wire(converter.pin("b"), bus.point(row - 1))
    inverter = sch.part("converter", (21, 10), "left", inside=("=", "3~"))
    grid = sch.part("grid", (25, 10), "left", label=T("grid", "\u7535\u7f51"), side="below")
    sch.wire(bus.point(9), inverter.pin("a"))
    sch.wire(inverter.pin("b"), grid.pin("t"))
    sch.draw()
    return fig


def generator_phasors() -> Figure:
    """The phasor diagram of a generator: V, the lagging current, the drop on the tip of V, and E closing the chain."""
    voltage, current, reactance = 1.0, cmath.rect(1.0, -math.atan2(3.0, 4.0)), 0.9
    height = 250.0 if lib.EDITION == "narrow" else 176.0  # a phone shows the names larger against the arrows
    fig = Figure(height + 14.0, T("A generator that feeds a lagging current: its EMF is larger than its terminal voltage and ahead of it",
                        "\u53d1\u7535\u673a\u8f93\u51fa\u6ede\u540e\u7535\u6d41\u65f6\uff1a\u7535\u52a8\u52bf\u5927\u4e8e\u7aef\u7535\u538b\uff0c\u5e76\u4e14\u8d85\u524d\u4e8e\u7aef\u7535\u538b"),
                 T("Phasor diagram; voltages to one scale, the current to its own", "\u76f8\u91cf\u56fe\uff1b\u5404\u7535\u538b\u7528\u540c\u4e00\u6bd4\u4f8b\uff0c\u7535\u6d41\u7528\u81ea\u5df1\u7684\u6bd4\u4f8b"),
                 T("A phasor diagram. The terminal voltage V lies on the reference axis. The current I lags it by 36.87 degrees. From the "
                   "tip of V the drop jXI, at a right angle to the current, leads to the tip of the EMF E, which starts at the origin. "
                   "The power angle is marked between V and E, the angle of the current between V and I.",
                   "\u4e00\u5e45\u76f8\u91cf\u56fe\u3002\u7aef\u7535\u538b V \u4f4d\u4e8e\u53c2\u8003\u8f74\u4e0a\uff0c\u7535\u6d41 I \u6bd4\u5b83\u6ede\u540e 36.87\u00b0\u3002\u4ece V \u7684\u9876\u7aef\u51fa\u53d1\uff0c\u4e0e\u7535\u6d41\u5782\u76f4\u7684\u538b\u964d jXI \u6307\u5411\u7535\u52a8\u52bf E \u7684\u9876\u7aef\uff0cE \u4ece\u539f\u70b9\u51fa\u53d1\u3002"
                   "V \u4e0e E \u4e4b\u95f4\u6807\u51fa\u529f\u89d2\uff0cV \u4e0e I \u4e4b\u95f4\u6807\u51fa\u7535\u6d41\u7684\u76f8\u4f4d\u89d2\u3002"))
    diagram = PhasorDiagram(fig, 20, 6, 400, height)
    v = diagram.phasor(voltage, sym("V"), "voltage", cls="s1")
    i = diagram.phasor(current, sym("I"), "current", cls="s2")
    drop = diagram.phasor(1j * reactance * current, "j" + sym("X") + sym("I"), "voltage", cls="s4", on=v)
    e = diagram.phasor(voltage + drop.value, sym("E"), "voltage", cls="s3")
    diagram.axis()
    diagram.angle(v, e, "\u03b4")
    diagram.angle(v, i, "\u03c6")
    diagram.draw()
    return fig


def two_channels() -> Figure:
    """Current control in the d and the q axis: two channels, one shared block, the coupling of the winding between them."""
    fig = Figure(230, T("Two current loops that are not independent: each axis feels the current of the other through " + "\u03c9L",
                        "\u4e24\u4e2a\u7535\u6d41\u73af\u5e76\u4e0d\u72ec\u7acb\uff1a\u6bcf\u4e2a\u8f74\u90fd\u901a\u8fc7 \u03c9L \u611f\u53d7\u5230\u53e6\u4e00\u4e2a\u8f74\u7684\u7535\u6d41"),
                 T("Block diagram of the current control in the d axis (above) and the q axis (below)",
                   "d \u8f74\uff08\u4e0a\uff09\u548c q \u8f74\uff08\u4e0b\uff09\u7535\u6d41\u63a7\u5236\u7684\u6846\u56fe"),
                 T("A block diagram with two channels, the d axis above the q axis. In each, the current reference enters a summing "
                   "junction, a PI controller follows, then the inverter, which both channels pass, a second summing junction and the "
                   "winding, whose current returns to the first junction. Between the channels two links cross: the current of each axis, "
                   "times the angular frequency and the inductance, enters the second junction of the other axis.",
                   "\u4e00\u5e45\u6709\u4e24\u4e2a\u901a\u9053\u7684\u6846\u56fe\uff0cd \u8f74\u5728\u4e0a\uff0cq \u8f74\u5728\u4e0b\u3002\u6bcf\u4e2a\u901a\u9053\u4e2d\uff0c\u7535\u6d41\u7ed9\u5b9a\u8fdb\u5165\u6c42\u548c\u70b9\uff0c\u968f\u540e\u662f PI \u63a7\u5236\u5668\uff0c\u63a5\u7740\u662f\u4e24\u4e2a\u901a\u9053\u5171\u7528\u7684\u9006\u53d8\u5668\u3001"
                   "\u7b2c\u4e8c\u4e2a\u6c42\u548c\u70b9\u548c\u7ed5\u7ec4\uff0c\u7ed5\u7ec4\u7535\u6d41\u8fd4\u56de\u7b2c\u4e00\u4e2a\u6c42\u548c\u70b9\u3002\u4e24\u4e2a\u901a\u9053\u4e4b\u95f4\u6709\u4e24\u6761\u4ea4\u53c9\u7684\u8fde\u7ebf\uff1a\u6bcf\u4e2a\u8f74\u7684\u7535\u6d41\u4e58\u4ee5\u89d2\u9891\u7387\u548c\u7535\u611f\uff0c\u8fdb\u5165\u53e6\u4e00\u4e2a\u8f74\u7684\u7b2c\u4e8c\u4e2a\u6c42\u548c\u70b9\u3002"))
    d = BlockDiagram(fig, y=58)
    q = d.channel()
    d.signal(sym("i", "d", "*"))
    error_d = d.sum(above=MINUS)
    d.block("PI")
    inverter = d.block("PWM", T("inverter", "\u9006\u53d8\u5668"))
    coupled_d = d.sum(below="+")
    winding_d = d.block("1/(R + sL)", T("winding", "\u7ed5\u7ec4"))
    d.signal(sym("i", "d"))
    q.signal(sym("i", "q", "*"))
    error_q = q.sum(below=MINUS)
    q.block("PI")
    q.share(inverter)
    coupled_q = q.sum(above=MINUS)
    winding_q = q.block("1/(R + sL)", T("winding", "\u7ed5\u7ec4"))
    q.signal(sym("i", "q"))
    d.feedback(to=error_d, take=winding_d, level=0)
    q.feedback(to=error_q)
    d.link(winding_d, coupled_q, OMEGA_L)
    q.link(winding_q, coupled_d, OMEGA_L)
    d.draw()
    return fig


NEW_GLYPHS = (("droop", "droop", "\u4e0b\u5782"), ("rate", "rate limit", "\u901f\u7387\u9650\u5236"), ("curve", "curve", "\u7279\u6027\u66f2\u7ebf"),
              ("integrator", "integrator", "\u79ef\u5206"), ("deadband", "dead band", "\u6b7b\u533a"))


def glyph_row() -> Figure:
    """One block of each glyph added for the three subjects."""
    fig = Figure(120, T("Five more glyphs for a block: droop, rate limit, a curve with a maximum, integrator, dead band",
                        "\u6846\u56fe\u65b0\u589e\u7684\u4e94\u4e2a\u56fe\u5f62\uff1a\u4e0b\u5782\u3001\u901f\u7387\u9650\u5236\u3001\u6709\u6781\u5927\u503c\u7684\u7279\u6027\u66f2\u7ebf\u3001\u79ef\u5206\u3001\u6b7b\u533a"),
                 T("Each stands in a block above one line of text", "\u6bcf\u4e2a\u56fe\u5f62\u7ad9\u5728\u65b9\u6846\u4e2d\u4e00\u884c\u6587\u5b57\u7684\u4e0a\u65b9"),
                 T("Five blocks in a row, each with a small drawing and its name: a line that falls to the right, a ramp that follows "
                   "a step, a curve with one maximum, the integral sign, and a line with a flat piece round zero.",
                   "\u4e00\u884c\u4e94\u4e2a\u65b9\u6846\uff0c\u6bcf\u4e2a\u65b9\u6846\u91cc\u6709\u4e00\u4e2a\u5c0f\u56fe\u5f62\u548c\u5b83\u7684\u540d\u79f0\uff1a\u5411\u53f3\u4e0b\u964d\u7684\u76f4\u7ebf\u3001\u8ddf\u968f\u9636\u8dc3\u7684\u659c\u5761\u3001\u6709\u4e00\u4e2a\u6781\u5927\u503c\u7684\u66f2\u7ebf\u3001\u79ef\u5206\u53f7\uff0c\u4ee5\u53ca\u5728\u96f6\u9644\u8fd1\u6709\u4e00\u6bb5\u6c34\u5e73\u7ebf\u7684\u6298\u7ebf\u3002"))
    bd = BlockDiagram(fig, y=40)
    bd.signal(sym("x"))
    for name, english, chinese in NEW_GLYPHS:
        bd.block(glyph=name, sub=T(english, chinese))
    bd.signal(sym("y"))
    bd.draw()
    return fig


ACCEPTANCE = {"single-line-network": course_network, "drive": drive, "dc-machine": dc_machine, "plant-on-a-dc-bus": plant,
              "generator-phasors": generator_phasors, "two-channels": two_channels, "new-glyphs": glyph_row}


class Acceptance(unittest.TestCase):
    def tearDown(self):
        lib.set_edition("wide")
        tools.LANG = "en"

    def test_every_acceptance_drawing_is_built_in_both_editions_and_both_languages(self):
        for name, draw in ACCEPTANCE.items():
            for language in ("en", "zh-CN"):
                for edition in ("wide", "narrow"):
                    with self.subTest(name=name, language=language, edition=edition):
                        tools.LANG = language
                        lib.set_edition(edition)
                        svg = frame(self, draw(), edition)
                        self.assertEqual(bool(re.search("[\u4e00-\u9fff]", svg)), language == "zh-CN")

    def test_the_acceptance_drawings_hold_what_they_were_asked_to_hold(self):
        def kit(draw) -> Schematic:
            kept, made = Schematic.draw, []
            Schematic.draw = lambda sch: (made.append(sch), kept(sch))[1]
            try:
                draw()
            finally:
                Schematic.draw = kept
            return made[0]

        def kinds(sch: Schematic) -> list[str]:
            return sorted(part.kind for part in sch.parts)

        network = kit(course_network)
        self.assertEqual(kinds(network), sorted(["grid", "transformer_2w", "machine", "ct", "load", "converter", "pv_module", "battery"]
                                                + ["breaker"] * 3 + ["impedance"] * 2))
        self.assertEqual((len(network.buses), len(network.boxes)), (4, 1))
        self.assertEqual(next(part.inside for part in network.parts if part.kind == "transformer_2w"), ("delta", "star_earthed"))
        driven = kit(drive)
        self.assertEqual(kinds(driven), sorted(["source_dc", "converter", "machine", "ground"]))
        self.assertEqual((len(driven.shafts), len(driven.boxes)), (1, 1))
        self.assertEqual([part.inside for part in driven.parts if part.inside], [("=", "3~"), ("IM", "3~")])
        self.assertEqual(kinds(kit(dc_machine)), sorted(["source_dc", "resistor", "inductor", "machine_dc"]))
        station = kit(plant)
        self.assertEqual(kinds(station), sorted(["pv_module", "battery", "wind_turbine", "machine", "grid"] + ["converter"] * 4))
        self.assertEqual([bar.flat for bar in station.buses], [False])
        self.assertEqual(sorted(part.inside for part in station.parts if part.kind == "converter"), [("3~", "="), ("=", "3~"), ("=", "="), ("=", "=")])


if __name__ == "__main__":
    unittest.main()
