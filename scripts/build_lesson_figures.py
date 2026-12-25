"""Draw the figures of the lessons that have a figure module in scripts/lesson_figures/, as SVG.

One module per lesson, found by its place; scripts/figure_tools.py says what a module holds. Every figure is written
in English and Chinese, wide (720 px) and narrow (290 px), in the shared AIPE figure style (scripts/figure_style.py),
with every schematic and block diagram drawn by the kits (scripts/schematic_kit.py, scripts/block_kit.py). An
interactive figure has, beside the plain figure, the frames of its other steps and a manifest, as
docs/website-integration.md describes. Original drawings: nothing here is traced or redrawn from a book, paper,
datasheet, standard or website.

    python scripts/build_lesson_figures.py                  write the figures
    python scripts/build_lesson_figures.py --check          fail if a committed file differs from the drawing code,
                                                            if a folder holds a file no module draws, or if a
                                                            placeholder is left
    python scripts/build_lesson_figures.py --placeholders   list the schematics and block diagrams still to be drawn
    python scripts/build_lesson_figures.py --only m1_averaging   one module (while drafting; not with --check)

The modules of the lessons written before this builder existed are the older scripts build_*_figures.py, which keep
their own folders.
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULES = ROOT / "scripts" / "lesson_figures"
for folder in [str(p) for p in sorted((ROOT / "labs").iterdir()) if p.is_dir()] + [str(ROOT / "labs"), str(ROOT / "scripts"), str(MODULES)]:
    if folder not in sys.path:
        sys.path.insert(0, folder)

import figure_tools as tools  # noqa: E402
import interactive_figures as interactive  # noqa: E402

# Folders the older figure scripts write: a figure module takes a folder of its own, so that this builder can say of
# every file in its folders which module draws it.
OLDER = {"assets/power-electronics/three-phase-inverter", "assets/power-electronics/devices-and-gate-driving",
         "assets/power-electronics/losses-and-thermal", "assets/power-electronics/switching-cell",
         "assets/foundations/storage-and-waveforms", "assets/migrated/buck"}


def module_names(folder: Path = MODULES) -> list[str]:
    """The figure modules of a folder, in the order of their file names.

    A file whose name begins with an underscore is not a lesson's module: it holds what several modules share
    (`from _bars import bar_row`) and is imported by them, not built."""
    return [path.stem for path in sorted(folder.glob("[a-z]*.py"))]


def modules(only: str | None = None) -> list:
    """The figure modules, imported."""
    names = module_names()
    if only is not None:
        if only not in names:
            raise ValueError(f"no figure module {only!r} in scripts/lesson_figures/")
        names = [only]
    return [importlib.import_module(name) for name in names]


def build_module(module) -> dict[str, str]:
    """Every file of one lesson: relative path -> text (figures, frames and manifests)."""
    out, outputs = module.OUT, {}
    if out in OLDER or not out.startswith("assets/"):
        raise ValueError(f"{module.__name__}: the folder {out} belongs to an older figure script or lies outside assets/")
    for name, function in module.FIGURES.items():
        if not name.startswith(module.PREFIX):
            raise ValueError(f"{module.__name__}: the figure {name} does not begin with {module.PREFIX}")
        for tail, text in tools.render_all(function).items():
            outputs[f"{out}/{name}{tail}"] = text
    for name, spec in getattr(module, "INTERACTIVE", {}).items():
        if name not in module.FIGURES:
            raise ValueError(f"{module.__name__}: the interactive figure {name} has no plain figure")
        steps = []
        for index, value in enumerate(spec["steps"]):
            frame = name if value == spec["default"] else interactive.frame_name(name, index)
            if value != spec["default"]:
                for tail, text in tools.render_all(lambda: spec["frame"](value)).items():
                    outputs[f"{out}/{frame}{tail}"] = text
            steps.append({"frame": frame, **spec["describe"](value)})
        parameter = {"id": spec["parameter"]["id"], "kind": spec["parameter"]["kind"], "label": tools.both(spec["parameter"]["label"])}
        manifest = interactive.manifest(name, parameter, steps, list(spec["steps"]).index(spec["default"]), ["en", "zh-CN"])
        outputs[f"{out}/{name}.interactive.json"] = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    return outputs


def build(only: str | None = None) -> dict[str, str]:
    outputs, prefixes = {}, {}
    tools.PLACEHOLDERS.clear()
    for module in modules(only):
        key = (module.OUT, module.PREFIX)
        for other_out, other_prefix in prefixes:
            if other_out == module.OUT and (other_prefix.startswith(module.PREFIX) or module.PREFIX.startswith(other_prefix)):
                raise ValueError(f"{module.__name__} and {prefixes[(other_out, other_prefix)]} use overlapping prefixes in {module.OUT}")
        prefixes[key] = module.__name__
        outputs.update(build_module(module))
    return outputs


def problems(outputs: dict[str, str], root: Path = ROOT) -> list[str]:
    """What --check refuses: stale files, files no module draws, and placeholders."""
    found = [f"{relative} is stale" for relative, text in outputs.items()
             if not (root / relative).exists() or (root / relative).read_text(encoding="utf-8") != text]
    folders = {str(Path(relative).parent) for relative in outputs}
    found += [f"{folder}/{p.name} is drawn by no module" for folder in sorted(folders) for p in sorted((root / folder).glob("*"))
              if p.is_file() and f"{folder}/{p.name}" not in outputs]
    found += [f"{name} is a placeholder ({what})" for name, what in sorted(tools.PLACEHOLDERS.items())]
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="fail on a stale or stray file and on a placeholder")
    parser.add_argument("--placeholders", action="store_true", help="list the schematics and block diagrams still to be drawn")
    parser.add_argument("--only", metavar="MODULE", help="build one figure module (not with --check)")
    args = parser.parse_args()
    if args.check and args.only:
        parser.error("--check looks at every module")
    outputs = build(args.only)
    if args.placeholders:
        for name, what in sorted(tools.PLACEHOLDERS.items()):
            print(f"{name}: {what}")
        print(f"{len(tools.PLACEHOLDERS)} placeholders")
        return
    if args.check:
        found = problems(outputs)
        if found:
            parser.error("; ".join(found) + "; run python scripts/build_lesson_figures.py")
    else:
        for relative, text in outputs.items():
            target = ROOT / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8", newline="\n")
    count = sum(1 for r in outputs if r.endswith(".svg"))
    folders = {str(Path(relative).parent) for relative in outputs}
    print(f"{count} figures and {len(outputs) - count} manifests in {len(folders)} folders, {len(tools.PLACEHOLDERS)} placeholders")


if __name__ == "__main__":
    main()
