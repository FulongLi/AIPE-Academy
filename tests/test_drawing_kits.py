"""The drawing kits: symbols with a recorded origin, rules that refuse a bad drawing, output that is a static figure."""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import figure_style as lib  # noqa: E402
import interactive_figures as interactive  # noqa: E402
from block_kit import MINUS, BlockDiagram  # noqa: E402
from figure_style import Figure  # noqa: E402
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
            bd.block(glyph="integrator")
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


if __name__ == "__main__":
    unittest.main()
