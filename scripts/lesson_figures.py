"""Scaffolding shared by figure scripts of picture-first lessons (standard library; a library, not a script).

A figure script declares its figures as functions that return a `figure_style.Figure`, and this module writes each of
them in English and Chinese, wide and narrow, with the frames and the manifest of every interactive figure
(docs/website-integration.md), and refuses a stale or stray file under --check.

    FIGURES      name -> function()                     the plain figures
    INTERACTIVE  name -> {"parameter": {"id", "kind", "label": function()}, "steps": values, "default": value,
                          "frame": function(value), "describe": function(value)}
                 `frame(default)` is what FIGURES[name] draws; `describe(value)` returns the texts of a step
                 ("value", "alt", "readouts", and "number" for a range), each text in both languages (see `both`).

A circuit diagram or block diagram that waits for the repository's drawing kit is declared with `placeholder`: a
panel that names what will be drawn there. It is a real figure of the folder, so the build of a lesson holds, and it
says in its own text that it is a placeholder.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import figure_style as lib
import interactive_figures as interactive
from figure_style import Figure, size, units

ROOT = Path(__file__).resolve().parents[1]
LANG = "en"
MINUS = "\u2212"
MU = "\u03bc"
OHM = "\u03a9"


def T(en: str, zh: str) -> str:
    return zh if LANG == "zh-CN" else en


def v(quantity: dict) -> float:
    return quantity["value"]


def unit(text: str, name: str) -> str:
    """A tick label with its unit; the narrow edition drops the space where the label would be too long."""
    return text if lib.EDITION == "narrow" and len(text) + 1 + len(name) > 4 else f"{text} {name}"


def both(function) -> dict[str, str]:
    """The value a function returns in each language."""
    global LANG
    kept, out = LANG, {}
    for language in ("en", "zh-CN"):
        LANG = language
        out[language] = function()
    LANG = kept
    return out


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


def placeholder(key: str, title: str, subtitle: str, desc: str, parts: list[str], height: float = 84.0) -> Figure:
    """A panel in place of a circuit or block diagram that the repository's drawing kit will draw.

    `key` names the diagram for whoever draws it; `parts` lists what it will hold, one short line each."""
    s = size("small")
    lines = [line for part in parts for line in lib.wrap(part, "small", lib.WIDTH - 40.0)]
    height = max(height, 4.0 + s * (2.6 + 1.5 * len(lines)) + 6.0)  # the panel grows with its text (narrow edition)
    fig = Figure(height, title, subtitle, T("Placeholder for a diagram that is still to be drawn. ", "占位图，正式的图尚待绘制。") + desc)
    fig.rect(6.0, 4.0, lib.WIDTH - 12.0, height - 10.0, "neutral f", units(6))
    y = 4.0 + s * 1.8
    fig.text(lib.WIDTH / 2, y, T("Diagram to follow", "此处的图待绘制") + f" ({key})", "s", "middle")
    for line in lines:
        y += s * 1.5
        fig.text(lib.WIDTH / 2, y, line, "s secf", "middle")
    return fig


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
            if value != spec["default"]:
                for tail, text in render_all(lambda: spec["frame"](value)).items():
                    outputs[f"{out}/{frame}{tail}"] = text
            steps.append({"frame": frame, **spec["describe"](value)})
        parameter = {"id": spec["parameter"]["id"], "kind": spec["parameter"]["kind"], "label": both(spec["parameter"]["label"])}
        manifest = interactive.manifest(name, parameter, steps, list(spec["steps"]).index(spec["default"]), ["en", "zh-CN"])
        outputs[f"{out}/{name}.interactive.json"] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    return outputs


def main(doc: str, out: str, script: str, outputs: dict[str, str]) -> None:
    parser = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="fail if a committed file differs from the drawing code")
    args = parser.parse_args()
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
    folder = ROOT / out
    extra = sorted(p.name for p in folder.glob("*") if p.is_file() and p.name not in expected) if folder.is_dir() else []
    if args.check and (stale or extra):
        parser.error(f"Stale or unexpected files: {', '.join(stale + extra)}; run python {script}")
    if not args.check:
        for name in extra:
            (folder / name).unlink()
    count = sum(1 for r in outputs if r.endswith(".svg"))
    print(f"{count} figures and {len(outputs) - count} manifests in {out}")
