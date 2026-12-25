"""What the figure scripts of the Foundations lessons share: language, both editions, frames, manifests, --check.

A figure script names its folder, its plain figures and its interactive figures, and calls `main`:

    FIGURES = {"s1-one-pole": fig_one_pole, ...}                 # name -> function that returns a Figure
    INTERACTIVE = {"s1-corner": {"parameter": {"id": "resistance", "kind": "range",
                                               "label": lambda: T("Resistance", "电阻")},
                                 "steps": [1.2, 2.4, 4.8], "default": 4.8,
                                 "frame": fig_corner,            # value -> Figure(..., fixed=True)
                                 "describe": corner_step}}       # value -> {"number", "value", "alt", "readouts"}
    kit.main(__doc__, OUT, FIGURES, INTERACTIVE, "scripts/build_signal_figures.py")

The plain figure of an interactive figure is its default step and is not listed in FIGURES. Every file is written in
English and Chinese, wide (720 px) and narrow (290 px), in the shared AIPE figure style (scripts/figure_style.py).

A schematic or a block diagram is not drawn by hand here. Until it is drawn with the repository's drawing kit, a
script holds it as a named placeholder (`placeholder`), which says in the picture what will stand there.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import figure_style as lib  # noqa: E402
import interactive_figures as interactive  # noqa: E402
from figure_style import Figure, size, units  # noqa: E402

LANG = "en"
MINUS = "\u2212"
DEG = "\u00b0"
MU = "\u03bc"
OMEGA = "\u03a9"


def T(en: str, zh: str) -> str:
    """The text of the language that is being drawn."""
    return zh if LANG == "zh-CN" else en


def v(quantity: dict) -> float:
    return quantity["value"]


def unit(text: str, name: str) -> str:
    """A tick label with its unit; without it in the narrow edition where the two would not fit in the margin."""
    return text if lib.EDITION == "narrow" and len(text) + 1 + len(name) > 4 else f"{text} {name}"


def both(function) -> dict:
    """A text of a manifest in both languages: {"en": ..., "zh-CN": ...}."""
    global LANG
    out = {}
    for language in ("en", "zh-CN"):
        LANG = language
        out[language] = function()
    LANG = "en"
    return out


def placeholder(name: str, title: str, subtitle: str, desc: str, parts: list[str], height: float = 150.0) -> Figure:
    """A schematic or block diagram that waits for the drawing kit: a labelled box that lists what it will show.

    `name` is the name the drawing will be made under; `parts` are short lines (already in the language being drawn).
    """
    fig = Figure(height, title, subtitle, desc)
    fig.rect(40, 8, 360, height - 20, "neutral f", 6)
    fig.text(220, 30, T("Diagram to be drawn with the drawing kit", "此图待用绘图工具包绘制"), "s secf", "middle")
    y = 30 + size("text") * 1.9
    for part in parts:
        fig.text(220, y, part, "", "middle")
        y += size("text") * 1.5
    fig.note(T(f"Placeholder '{name}': no schematic or block diagram is drawn by hand in this repository.",
               f"占位图“{name}”：本仓库不手工绘制电路图和方框图。"))
    return fig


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


def build(out: str, figures: dict, interactive_figures: dict | None = None) -> dict[str, str]:
    """Every file of the folder: relative path -> text (figures, frames and manifests)."""
    outputs = {}
    for name, function in figures.items():
        for tail, text in render_all(function).items():
            outputs[f"{out}/{name}{tail}"] = text
    for name, spec in (interactive_figures or {}).items():
        steps = []
        for index, value in enumerate(spec["steps"]):
            frame = name if value == spec["default"] else interactive.frame_name(name, index)
            for tail, text in render_all(lambda: spec["frame"](value)).items():
                outputs[f"{out}/{frame}{tail}"] = text
            steps.append({"frame": frame, **spec["describe"](value)})
        manifest = interactive.manifest(name, {"id": spec["parameter"]["id"], "kind": spec["parameter"]["kind"],
                                               "label": both(spec["parameter"]["label"])},
                                        steps, list(spec["steps"]).index(spec["default"]), ["en", "zh-CN"])
        outputs[f"{out}/{name}.interactive.json"] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    return outputs


def main(doc: str, out: str, figures: dict, interactive_figures: dict | None, script: str) -> None:
    parser = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="fail if a committed file differs from the drawing code")
    args = parser.parse_args()
    outputs = build(out, figures, interactive_figures)
    stale = []
    for relative, text in outputs.items():
        target = ROOT / relative
        if args.check:
            if not target.exists() or target.read_text(encoding="utf-8") != text:
                stale.append(relative)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8", newline="\n")
    expected = {Path(r).name for r in outputs}
    extra = sorted(p.name for p in (ROOT / out).glob("*") if p.is_file() and p.name not in expected)
    if args.check and (stale or extra):
        parser.error(f"Stale or unexpected files: {', '.join(stale + extra)}; run python {script}")
    count = sum(1 for r in outputs if r.endswith(".svg"))
    print(f"{count} figures and {len(outputs) - count} manifests in {out}")
