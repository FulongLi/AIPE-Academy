"""Interactive figures: a manifest and a set of frames beside a plain lesson figure (standard library; jsonschema to check).

A lesson links `<figure>.svg` as it links any figure. Where `<figure>.interactive.json` lies beside it, the figure
has one parameter with a few steps, and for each step a frame: a complete static figure, drawn by the same script on
the same canvas, so that a page shows another step by exchanging the picture. Nothing is computed or drawn in the
browser, and the Academy ships no script. The contract is described in docs/website-integration.md and fixed by
schemas/interactive-figure.schema.json.

    <figure>.svg                  the plain figure: the default step, the print version, the fallback without script
    <figure>.fNN.svg              the frame of step NN (counted from 01) for every step but the default one
    ....narrow.svg, ....zh-CN.svg the twins of every frame, by the rules of plain figures
    <figure>.interactive.json     the manifest, one for all languages
"""
from __future__ import annotations

import json
import re
from pathlib import Path

SCHEMA_VERSION = "1.0"
SCHEMA_PATH = "schemas/interactive-figure.schema.json"
MAX_STEPS = 12
MAX_READOUTS = 3
MAX_PER_LESSON = 2
MAX_FRAME_BYTES = 60_000
NARROW_DISPLAY, NARROW_TEXT_MIN = 290.0, 10.95
FORBIDDEN = re.compile(r"<\s*(?:script|foreignObject|image|use)\b|\bon\w+\s*=|(?:href|src)\s*=", re.I)


def frame_name(figure: str, index: int) -> str:
    """File stem of the frame of a step that is not the default one; steps are counted from 01."""
    return f"{figure}.f{index + 1:02d}"


def manifest(figure: str, parameter: dict, steps: list[dict], default: int, languages: list[str]) -> dict:
    return {"schema_version": SCHEMA_VERSION, "figure": figure, "languages": languages, "parameter": parameter,
            "default": default, "steps": steps}


def variants(folder: Path, frame: str, languages: list[str]) -> dict[tuple[str, str], Path]:
    """The files of one frame: (language, edition) -> path."""
    return {(language, edition): folder / f"{frame}{'' if language == 'en' else '.' + language}{tail}.svg"
            for language in languages for edition, tail in (("wide", ""), ("narrow", ".narrow"))}


def check(path: Path, schema: dict) -> dict:
    """Validate one manifest and its frames; returns the manifest. Raises ValueError with the reason."""
    import jsonschema

    where = f"Interactive figure {path.name}"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{where} is not JSON: {error}") from error
    errors = sorted(jsonschema.Draft202012Validator(schema).iter_errors(data), key=lambda e: list(e.path))
    if errors:
        raise ValueError(f"{where} does not follow {SCHEMA_PATH}: {errors[0].message} at {'/'.join(map(str, errors[0].path)) or 'the top'}")
    figure, folder, languages = data["figure"], path.parent, data["languages"]
    if path.name != f"{figure}.interactive.json":
        raise ValueError(f"{where} names the figure {figure!r}; the file must be {figure}.interactive.json")
    # An interactive figure follows its static figure: where the plain figure has a Chinese twin, every frame has one.
    has_zh = (folder / f"{figure}.zh-CN.svg").is_file()
    if ("zh-CN" in languages) != has_zh or "en" not in languages:
        raise ValueError(f"{where} lists the languages {languages}; they must be those of the plain figure")
    if not 0 <= data["default"] < len(data["steps"]):
        raise ValueError(f"{where} names a default step that does not exist")
    boxes: dict[tuple[str, str], set[str]] = {}
    for index, step in enumerate(data["steps"]):
        expected = figure if index == data["default"] else frame_name(figure, index)
        if step["frame"] != expected:
            raise ValueError(f"{where}: step {index + 1} must use the frame {expected!r} (the default step uses the plain figure), found {step['frame']!r}")
        texts = [step["value"], step["alt"]] + [part for readout in step["readouts"] for part in (readout["label"], readout["value"])]
        for text in texts + [data["parameter"]["label"]]:
            if set(text) != set(languages):
                raise ValueError(f"{where}: step {index + 1} has a text that is not given in exactly the languages {languages}")
        for (language, edition), file in variants(folder, step["frame"], languages).items():
            if not file.is_file():
                raise ValueError(f"{where}: the frame {file.name} is missing; a partial set of frames is refused")
            content = file.read_text(encoding="utf-8")
            if len(content.encode("utf-8")) > MAX_FRAME_BYTES:
                raise ValueError(f"{where}: the frame {file.name} is larger than {MAX_FRAME_BYTES} bytes")
            if FORBIDDEN.search(content):
                raise ValueError(f"{where}: the frame {file.name} holds script, an embedded object or a reference to another file")
            box = re.search(r'viewBox="([^"]+)"', content)
            if not box:
                raise ValueError(f"{where}: the frame {file.name} has no viewBox")
            boxes.setdefault((language, edition), set()).add(box.group(1))
            if edition == "narrow":
                width = float(box.group(1).split()[2])
                for size in re.findall(r"font-size:([0-9.]+)px", content):
                    if float(size) * NARROW_DISPLAY / width < NARROW_TEXT_MIN:
                        raise ValueError(f"{where}: the frame {file.name} has text smaller than 11 px at {NARROW_DISPLAY:.0f} px")
    for (language, edition), found in boxes.items():
        if len(found) != 1:
            raise ValueError(f"{where}: the {edition} frames ({language}) differ in size ({', '.join(sorted(found))}); a page exchanges "
                             "the picture, so every frame needs the same canvas")
    return data
