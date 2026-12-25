"""The common harness of the lessons: one builder that finds a figure module per lesson, and what it refuses."""
from pathlib import Path
import sys
import tempfile
import types
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

import build_lesson_figures as builder  # noqa: E402
import figure_tools as tools  # noqa: E402
import interactive_figures as interactive  # noqa: E402
import lesson_checks  # noqa: E402
from figure_tools import BlockDiagram, Figure, Schematic, T  # noqa: E402


def circuit(closed: bool = False) -> Figure:
    fig = Figure(120, T("A switch and a load", "开关与负载"), T("Drawn with the kit", "用套件绘制"), T("A source, a switch and a resistor in one loop.", "电源、开关和电阻构成一个回路。"), fixed=True)
    sch = Schematic(fig, y=20, g=10)
    source = sch.part("source_dc", (2, 4), label="V")
    switch = sch.part("switch_closed" if closed else "switch_open", (8, 0), "left", label=T("switch", "开关"))
    load = sch.part("resistor", (14, 4), label="R")
    sch.wire(source.pin("p"), (2, 0), switch.pin("a"))
    sch.wire(switch.pin("b"), (14, 0), load.pin("a"))
    sch.wire(load.pin("b"), (14, 8), (2, 8), source.pin("n"))
    sch.draw()
    return fig


def loop() -> Figure:
    fig = Figure(120, T("A loop", "一个环路"), T("Drawn with the kit", "用套件绘制"), T("A summing junction, a block and a return path.", "求和点、方块和反馈通路。"))
    bd = BlockDiagram(fig, y=40)
    bd.signal("r")
    error = bd.sum(below=tools.MINUS)
    bd.block("G(s)")
    bd.signal("y")
    bd.feedback(to=error)
    bd.draw()
    return fig


def module(**changes) -> types.SimpleNamespace:
    spec = {
        "__name__": "x1_example", "OUT": "assets/example/harness", "PREFIX": "x1-",
        "FIGURES": {"x1-circuit": circuit, "x1-loop": loop},
        "INTERACTIVE": {"x1-circuit": {
            "parameter": {"id": "switch", "kind": "steps", "label": lambda: T("Switch", "开关")},
            "steps": (False, True), "default": False, "frame": circuit,
            "describe": lambda closed: {"value": tools.both(lambda: T("closed", "闭合") if closed else T("open", "断开")),
                                        "alt": tools.both(lambda: T("The switch is closed." if closed else "The switch is open.", "开关闭合。" if closed else "开关断开。")),
                                        "readouts": []}}},
    }
    spec.update(changes)
    return types.SimpleNamespace(**spec)


class Harness(unittest.TestCase):
    def test_a_module_gives_every_edition_its_frames_and_a_manifest_that_pass_the_contract(self):
        outputs = builder.build_module(module())
        names = sorted(Path(relative).name for relative in outputs)
        self.assertEqual(len(names), 4 + 4 + 4 + 1)  # two figures and one frame in four editions each, one manifest
        self.assertIn("x1-circuit.f02.zh-CN.narrow.svg", names)
        self.assertNotIn("x1-circuit.f01.svg", names)  # the default step is the plain figure
        with tempfile.TemporaryDirectory() as folder:
            for relative, text in outputs.items():
                target = Path(folder) / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8")
            self.assertEqual(builder.problems(outputs, Path(folder)), [])
            schema = lesson_checks.json.loads((ROOT / interactive.SCHEMA_PATH).read_text(encoding="utf-8"))
            data = interactive.check(Path(folder) / "assets/example/harness/x1-circuit.interactive.json", schema)
            self.assertEqual([step["frame"] for step in data["steps"]], ["x1-circuit", "x1-circuit.f02"])
            # A file no module draws, and a stale one, are named.
            stray = Path(folder) / "assets/example/harness/x1-old.svg"
            stray.write_text("<svg/>", encoding="utf-8")
            (Path(folder) / "assets/example/harness/x1-loop.svg").write_text("<svg/>", encoding="utf-8")
            found = builder.problems(outputs, Path(folder))
            self.assertEqual(sorted(found), ["assets/example/harness/x1-loop.svg is stale", "assets/example/harness/x1-old.svg is drawn by no module"])

    def test_what_a_module_may_not_do_is_refused(self):
        for changes, pattern in (({"OUT": "assets/power-electronics/switching-cell"}, "belongs to an older figure script"),
                                 ({"OUT": "curriculum/figures"}, "outside assets/"),
                                 ({"PREFIX": "y1-"}, "does not begin with y1-"),
                                 ({"INTERACTIVE": {"x1-missing": {}}}, "has no plain figure")):
            with self.subTest(pattern=pattern):
                with self.assertRaisesRegex(ValueError, pattern):
                    builder.build_module(module(**changes))

    def test_a_placeholder_is_a_figure_that_the_check_refuses(self):
        tools.PLACEHOLDERS.clear()

        def draft() -> Figure:
            return tools.placeholder("x1-later", "schematic", ("The finding", "结论"), ("A buck stage with its gate driver.", "带栅极驱动的 Buck 级。"),
                                     (("source, switch, diode", "电源、开关、二极管"),))

        outputs = builder.build_module(module(FIGURES={"x1-later": draft}, INTERACTIVE={}))
        self.assertEqual(len(outputs), 4)
        self.assertIn("Placeholder", outputs["assets/example/harness/x1-later.svg"])
        with tempfile.TemporaryDirectory() as folder:
            for relative, text in outputs.items():
                target = Path(folder) / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8")
            self.assertEqual(builder.problems(outputs, Path(folder)), ["x1-later is a placeholder (A buck stage with its gate driver.)"])
        tools.PLACEHOLDERS.clear()
        with self.assertRaisesRegex(ValueError, "stands for a schematic or a block diagram"):
            tools.placeholder("x1-plot", "curve", ("a", "b"), ("c", "d"))

    def test_the_committed_modules_are_current(self):
        outputs = builder.build()
        self.assertEqual(builder.problems(outputs), [])

    def test_a_file_that_begins_with_an_underscore_is_shared_code_and_not_a_module(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("m2_later.py", "_bars.py", "m1_first.py", "README.md", "__init__.py"):
                (Path(folder) / name).write_text("", encoding="utf-8")
            self.assertEqual(builder.module_names(Path(folder)), ["m1_first", "m2_later"])

    def test_an_english_word_in_a_chinese_manifest_text_is_refused_and_a_symbol_is_not(self):
        def manifest(text: str) -> dict:
            return {"parameter": {"label": {"en": "Gap", "zh-CN": "气隙"}},
                    "steps": [{"value": {"en": "1 mm", "zh-CN": "1 mm"}, "alt": {"en": "Above the limit.", "zh-CN": text},
                               "readouts": [{"label": {"en": "Ripple", "zh-CN": "纹波"}, "value": {"en": "3 kHz", "zh-CN": "3 kHz"}}]}]}

        self.assertEqual(list(lesson_checks.chinese_texts(manifest("高于限值。"))), ["气隙", "1 mm", "高于限值。", "纹波", "3 kHz"])

        def check(text: str, allowed: tuple = ()) -> None:
            class Lesson(lesson_checks.LessonChecks, unittest.TestCase):
                INTERACTIVE = ("x1-gap",)
                LATIN_ALLOWED = allowed

                def manifest(self, name):
                    return manifest(text)

            Lesson("test_no_chinese_text_of_a_manifest_holds_an_english_word").test_no_chinese_text_of_a_manifest_holds_an_english_word()

        for fine in ("Buck 变换器的 PWM 占空比为 0.4，纹波 3 kHz。", "sin 与 cos 的 rms 值，5 mm 气隙，10 krad/s。"):
            check(fine)
        with self.assertRaisesRegex(AssertionError, r"untranslated \['above'\]"):
            check("磁通密度 above 饱和值。")
        check("环路增益 gain 的符号。", allowed=("gain",))

    def test_a_text_that_runs_past_the_canvas_is_named(self):
        import visual_lesson_checks as checks

        def label(x: float, anchor: str, text: str) -> Figure:
            fig = Figure(60, T("A label", "一个标注"), T("at the edge", "在边上"), T("One label near the edge of the canvas, for the check.", "画布边上的一个标注，用于检查。"))
            fig.text(x, 40.0, text, "s", anchor)
            return fig

        with tempfile.TemporaryDirectory() as folder:
            for name, fig in (("fits.svg", label(430.0, "end", "a label that ends at the edge")), ("right.svg", label(400.0, "start", "a label that leaves the canvas")),
                              ("left.svg", label(10.0, "end", "a label that begins before it"))):
                (Path(folder) / name).write_text(fig.render(), encoding="utf-8")
            self.assertEqual(checks.texts_past_the_canvas(Path(folder) / "fits.svg"), [])
            self.assertRegex(checks.texts_past_the_canvas(Path(folder) / "right.svg")[0], "runs past the right edge")
            self.assertRegex(checks.texts_past_the_canvas(Path(folder) / "left.svg")[0], "starts left of the canvas")
            (Path(folder) / "odd.svg").write_text('<svg><text font-size="9" x="1" y="2">x</text></svg>', encoding="utf-8")
            self.assertRegex(checks.texts_past_the_canvas(Path(folder) / "odd.svg")[0], "not written as the figure style writes it")

    def test_numbers_are_printed_as_the_lessons_print_them(self):
        self.assertEqual(tools.num(-1.25, 1, "V"), "\u22121.2 V" if f"{-1.25:.1f}" == "-1.2" else "\u22121.3 V")
        self.assertEqual(tools.num(3.0, 0, "A", sign=True), "+3 A")
        self.assertEqual(lesson_checks.f(2.5, 1, "A"), tools.num(2.5, 1, "A"))


if __name__ == "__main__":
    unittest.main()
