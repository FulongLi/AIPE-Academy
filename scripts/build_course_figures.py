"""Draw the figures of the lessons on modelling, control, simulation, layout and EMI, measurement and practice as SVG.

Each lesson has a figure module in scripts/course_figures/ (m1_averaging.py ...), which draws from the numbers its
lab computes; scripts/course_figure_kit.py says what a module holds. Every figure is written in English and Chinese,
wide (720 px) and narrow (290 px), in the shared AIPE figure style (scripts/figure_style.py). An interactive figure
has, beside the plain figure, the frames of its other steps and a manifest, as docs/website-integration.md describes.
Original drawings: nothing here is traced or redrawn from a book, paper, datasheet, standard or website.

    python scripts/build_course_figures.py                  write the figures
    python scripts/build_course_figures.py --check          fail if a committed file differs from the drawing code
    python scripts/build_course_figures.py --placeholders   list the schematics and block diagrams still to be drawn
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for folder in ("labs/power-electronics", "scripts", "scripts/course_figures"):
    if str(ROOT / folder) not in sys.path:
        sys.path.insert(0, str(ROOT / folder))

import course_figure_kit as kit  # noqa: E402
import interactive_figures as interactive  # noqa: E402


def modules() -> list:
    """The figure modules, in the order of their file names."""
    return [importlib.import_module(path.stem) for path in sorted((ROOT / "scripts/course_figures").glob("[a-z]*.py"))]


def build_module(module) -> dict[str, str]:
    """Every file of one lesson: relative path -> text (figures, frames and manifests)."""
    out, outputs = module.OUT, {}
    for name, function in module.FIGURES.items():
        if not name.startswith(module.PREFIX):
            raise ValueError(f"{module.__name__}: the figure {name} does not begin with {module.PREFIX}")
        for tail, text in kit.render_all(function).items():
            outputs[f"{out}/{name}{tail}"] = text
    for name, spec in getattr(module, "INTERACTIVE", {}).items():
        if name not in module.FIGURES:
            raise ValueError(f"{module.__name__}: the interactive figure {name} has no plain figure")
        steps = []
        for index, value in enumerate(spec["steps"]):
            frame = name if value == spec["default"] else interactive.frame_name(name, index)
            if value != spec["default"]:
                for tail, text in kit.render_all(lambda: spec["frame"](value)).items():
                    outputs[f"{out}/{frame}{tail}"] = text
            steps.append({"frame": frame, **spec["describe"](value)})
        manifest = interactive.manifest(name, {"id": spec["parameter"]["id"], "kind": spec["parameter"]["kind"],
                                               "label": kit.both(spec["parameter"]["label"])},
                                        steps, list(spec["steps"]).index(spec["default"]), ["en", "zh-CN"])
        outputs[f"{out}/{name}.interactive.json"] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    return outputs


def build() -> dict[str, str]:
    outputs, prefixes = {}, {}
    for module in modules():
        key = (module.OUT, module.PREFIX)
        if key in prefixes:
            raise ValueError(f"{module.__name__} and {prefixes[key]} use the same prefix in the same folder")
        prefixes[key] = module.__name__
        outputs.update(build_module(module))
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="fail if a committed file differs from the drawing code")
    parser.add_argument("--placeholders", action="store_true", help="list the schematics and block diagrams still to be drawn")
    args = parser.parse_args()
    outputs = build()
    if args.placeholders:
        for name, what in sorted(kit.PLACEHOLDERS.items()):
            print(f"{name}: {what}")
        print(f"{len(kit.PLACEHOLDERS)} placeholders")
        return
    stale = []
    for relative, text in outputs.items():
        target = ROOT / relative
        if args.check:
            if not target.exists() or target.read_text(encoding="utf-8") != text:
                stale.append(relative)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8", newline="\n")
    expected = {relative for relative in outputs}
    folders = {str(Path(relative).parent) for relative in outputs}
    extra = sorted(f"{folder}/{p.name}" for folder in folders for p in (ROOT / folder).glob("*") if p.is_file() and f"{folder}/{p.name}" not in expected)
    if args.check and (stale or extra):
        parser.error(f"Stale or unexpected files: {', '.join(stale + extra)}; run python scripts/build_course_figures.py")
    count = sum(1 for r in outputs if r.endswith(".svg"))
    print(f"{count} figures and {len(outputs) - count} manifests in {len(folders)} folders")


if __name__ == "__main__":
    main()
