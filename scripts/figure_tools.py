"""What the figure modules of the lessons share (standard library only; a library, not a script).

A lesson has one figure module in scripts/lesson_figures/. scripts/build_lesson_figures.py finds it by its place, so a
lesson adds a module and edits no list. A module states

    OUT          the folder of its figures under assets/, one that no older build_*_figures.py script writes
    PREFIX       what the names of its figures begin with (m1-, k3- ...); no other module of that folder uses it
    FIGURES      name -> function() that returns the Figure as drawn at the default step
    INTERACTIVE  name -> {"parameter": {"id", "kind", "label": function()}, "steps": values, "default": value,
                          "frame": function(value), "describe": function(value)}            (optional)
                 `frame(default)` draws what FIGURES[name] draws; `describe(value)` returns the texts of a step:
                 "value", "alt", "readouts" and, for kind "range", "number"; each text in both languages (`both`).
                 The contract is in docs/website-integration.md.

and draws with the shared figure style and the drawing kits, all of which this module hands on:

    Figure, Plot, size, sym, units      scripts/figure_style.py
    Schematic                           scripts/schematic_kit.py   every circuit and single-line diagram
    BlockDiagram                        scripts/block_kit.py       every block diagram
    PhasorDiagram                       scripts/phasor_kit.py      every phasor diagram

Texts are given in English and Chinese through T(); the builder renders every figure in both languages and in the
wide and the narrow edition. While a lesson is being drafted, a schematic or block diagram that is not drawn yet may
be a `placeholder`; the builder lists the placeholders that remain and refuses them under --check, so none reaches main.
"""
from __future__ import annotations

import figure_style as lib
from block_kit import BlockDiagram  # noqa: F401  (handed on to the figure modules)
from figure_style import Figure, Plot, size, sym, units  # noqa: F401
from interactive_figures import step_number  # noqa: F401
from phasor_kit import PhasorDiagram  # noqa: F401
from schematic_kit import Schematic  # noqa: F401

LANG = "en"
MINUS = "\u2212"
MU = "\u03bc"
OMEGA = "\u03a9"
DEGREE = "\u00b0"
PLACEHOLDERS: dict[str, str] = {}  # figure name -> what is to be drawn there with a drawing kit


def T(en: str, zh: str) -> str:
    """The text of the language being drawn."""
    return zh if LANG == "zh-CN" else en


def both(function) -> dict[str, str]:
    """The value a function returns in each language, for the texts of a manifest."""
    global LANG
    kept, out = LANG, {}
    for language in ("en", "zh-CN"):
        LANG = language
        out[language] = function()
    LANG = kept
    return out


def narrow() -> bool:
    return lib.EDITION == "narrow"


def unit(text: str, name: str) -> str:
    """A tick label with its unit, which the narrow edition drops where the label would be too wide."""
    return text if narrow() and len(text) + 1 + len(name) > 4 else f"{text} {name}"


def v(quantity: dict) -> float:
    return quantity["value"]


def num(value: float, digits: int, unit_name: str = "", sign: bool = False) -> str:
    """A number as the lessons print it: fixed decimals, a real minus sign, a space before the unit."""
    body = f"{value:+.{digits}f}" if sign else f"{value:.{digits}f}"
    return body.replace("-", MINUS) + (f" {unit_name}" if unit_name else "")


def render_all(draw) -> dict[str, str]:
    """One drawing in both languages and both editions: file-name suffix -> SVG text."""
    global LANG
    out = {}
    for language, suffix in (("en", ""), ("zh-CN", ".zh-CN")):
        LANG = language
        for edition, tail in (("wide", ""), ("narrow", ".narrow")):
            lib.set_edition(edition)
            out[f"{suffix}{tail}.svg"] = draw().render()
    LANG = "en"
    lib.set_edition("wide")
    return out


def log_ticks(plot: Plot, decades: list[float], labels: list[str]) -> None:
    """Vertical hairlines and labels of a logarithmic axis; the plot's x range is log10 of the quantity."""
    for value in decades:
        plot.fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
    plot.xticks(decades, labels)


def placeholder(name: str, kind: str, title: tuple[str, str], what: tuple[str, str], parts: tuple[tuple[str, str], ...] = ()) -> Figure:
    """A named stand-in for a schematic or a block diagram that is still to be drawn with its kit.

    kind is 'schematic' or 'block diagram'. title is the finding the final figure will state, what says in one
    sentence what it shows, parts lists what it holds (each in English and Chinese). The stand-in is a complete
    figure, so a draft can link it, and it says of itself what it is. The build refuses it under --check.
    """
    if kind not in ("schematic", "block diagram"):
        raise ValueError("a placeholder stands for a schematic or a block diagram")
    PLACEHOLDERS[name] = what[0]
    label = T("Placeholder: " + kind + ", to be drawn with the drawing kit", "占位图：" + ("电路原理图" if kind == "schematic" else "框图") + "，待用绘图套件绘制")
    step = size("text") * 1.5
    lines = lib.wrap(T(*what), "text", 400.0)
    rows = [lib.wrap(T(*part), "small", 380.0) for part in parts]
    height = 14.0 + (len(lines) + sum(len(row) for row in rows)) * step
    fig = Figure(height + 12.0, T(*title), label, T(what[0] + " This file is a placeholder that lists what the final drawing holds.",
                                                    what[1] + "本文件是占位图，列出最终图中包含的内容。"))
    fig.rect(8, 6, 424, height, "accent f", 6)
    y = 6.0 + step
    for line in lines:
        fig.text(20, y, line)
        y += step
    for row in rows:
        for k, line in enumerate(row):
            fig.text(28 if k == 0 else 37, y, ("\u2022 " if k == 0 else "") + line, "s secf")
            y += step
    return fig
