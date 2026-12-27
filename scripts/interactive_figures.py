"""Interactive figures: a manifest and a set of frames beside a plain lesson figure (standard library; jsonschema to check).

A lesson links `<figure>.svg` as it links any figure. Where `<figure>.interactive.json` lies beside it, the figure
has one parameter with a few steps, and for each step a frame: a complete static figure, drawn by the same script on
the same canvas, so that a page shows another step by exchanging the picture. Nothing is computed or drawn in the
browser, and the Academy ships no script. The contract is described in docs/website-integration.md and fixed by
schemas/interactive-figure.schema.json; what the schema cannot express is checked here.

    <figure>.svg                  the plain figure: the default step, the print version, the fallback without script
    <figure>.fNN.svg              the frame of step NN (counted from 01) for every step but the default one
    ....narrow.svg, ....zh-CN.svg the twins of every frame, by the rules of plain figures
    <figure>.interactive.json     the manifest, one for all languages

A frame is parsed, not searched: it may hold only the elements and attributes a static figure of this repository
needs, so script, links, references to other files, animation and embedded pictures are refused whatever their
spelling. What no check here can see is whether the texts of a step describe its picture: that is asserted, number by
number, by the test of the lesson that owns the figure.
"""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

SCHEMA_VERSION = "1.0"
SCHEMA_PATH = "schemas/interactive-figure.schema.json"
MAX_STEPS = 12
MAX_READOUTS = 3
MAX_PER_LESSON = 2
MAX_FRAME_BYTES = 60_000
DISPLAY = {"wide": 720.0, "narrow": 290.0}  # the width at which an edition is shown, in px
TEXT_MIN, SUBSCRIPT_MIN = 10.95, 8.0  # px at that width: text of 11 px, a subscript of 76 % of it

SVG = "http://www.w3.org/2000/svg"
ELEMENTS = {"svg", "title", "desc", "style", "g", "line", "polyline", "polygon", "path", "rect", "circle", "text", "tspan"}
ATTRIBUTES = {"viewBox", "width", "height", "role", "aria-labelledby", "id", "class", "x", "y", "x1", "y1", "x2", "y2", "cx", "cy",
              "r", "rx", "ry", "d", "dx", "dy", "points", "transform", "style", "text-anchor", "font-size", "font-style", "font-weight"}
NUMBER = r"-?\d+(?:\.\d+)?"
TRANSFORM = re.compile(rf"translate\({NUMBER}[ ,]{NUMBER}\)")
OUTSIDE = re.compile(r"url\s*\(|@import|expression|javascript:|https?:|data:|\\", re.I)
FRAME_FILE = re.compile(r"^(?P<figure>[a-z0-9][a-z0-9-]*)\.f\d\d(?:\.zh-CN)?(?:\.narrow)?\.svg$")
PLAIN_FIGURE = re.compile(r"[a-z0-9][a-z0-9-]*")


def frame_name(figure: str, index: int) -> str:
    """File stem of the frame of a step that is not the default one; steps are counted from 01."""
    return f"{figure}.f{index + 1:02d}"


def step_number(value: float) -> float:
    """The number of a step of a range, as a manifest holds it: six significant digits at most.

    The number only puts the steps in order, and a page shows the step's `value` text. A value that a solver, an
    iteration or a function such as a tangent produces differs in its last digits from one machine to another; written
    with all its digits it makes the manifest built elsewhere differ from the committed one. A figure script rounds the
    number where it makes it, with this function or with `round`, and `check` refuses a longer one.
    """
    return float(f"{value:.6g}")


def manifest(figure: str, parameter: dict, steps: list[dict], default: int, languages: list[str]) -> dict:
    return {"schema_version": SCHEMA_VERSION, "figure": figure, "languages": languages, "parameter": parameter,
            "default": default, "steps": steps}


LANGUAGES = ("en", "zh-CN")


def both(function, set_language) -> dict[str, str]:
    """The value a function returns in each language, for the texts of a manifest.

    `set_language(code)` sets the language of the figure script that calls and returns the one it had."""
    out, kept = {}, set_language(LANGUAGES[0])
    for language in LANGUAGES:
        set_language(language)
        out[language] = function()
    set_language(kept)
    return out


def render_all(draw, set_language) -> dict[str, str]:
    """One drawing in both languages and both editions: file-name suffix -> SVG text."""
    import figure_style  # the checker itself needs no drawing code

    out, kept = {}, set_language(LANGUAGES[0])
    for language in LANGUAGES:
        set_language(language)
        for edition, tail in (("wide", ""), ("narrow", ".narrow")):
            figure_style.set_edition(edition)
            out[f"{'' if language == LANGUAGES[0] else '.' + language}{tail}.svg"] = draw().render()
    set_language(kept)
    figure_style.set_edition("wide")
    return out


def outputs(out: str, name: str, spec: dict, render_all, both) -> dict[str, str]:
    """The frames and the manifest of one interactive figure: relative path -> text.

    `spec` holds what a figure script says of the figure: `parameter` (id, kind, label as a function of the
    language), `steps` (the values of the parameter), `default` (the value the plain figure shows), `frame` (value ->
    Figure) and `describe` (value -> the step's value text, alt text and read-outs, each in both languages, and its
    `number` where the parameter is a range). `render_all(draw)` and `both(function)` are the script's own, or
    these of this module with its `set_language`."""
    files, steps = {}, []
    for index, value in enumerate(spec["steps"]):
        frame = name if value == spec["default"] else frame_name(name, index)
        if value != spec["default"]:
            for tail, text in render_all(lambda: spec["frame"](value)).items():
                files[f"{out}/{frame}{tail}"] = text
        steps.append({"frame": frame, **spec["describe"](value)})
    parameter = {"id": spec["parameter"]["id"], "kind": spec["parameter"]["kind"], "label": both(spec["parameter"]["label"])}
    data = manifest(name, parameter, steps, list(spec["steps"]).index(spec["default"]), list(LANGUAGES))
    files[f"{out}/{name}.interactive.json"] = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    return files


def variants(folder: Path, frame: str, languages: list[str]) -> dict[tuple[str, str], Path]:
    """The files of one frame: (language, edition) -> path."""
    return {(language, edition): folder / f"{frame}{'' if language == 'en' else '.' + language}{tail}.svg"
            for language in languages for edition, tail in (("wide", ""), ("narrow", ".narrow"))}


def is_frame_file(name: str) -> bool:
    """Whether a file name is that of a frame (c1-duty.f03.zh-CN.narrow.svg), which no lesson may link."""
    return FRAME_FILE.match(name) is not None


def local(tag: str, file: Path) -> str:
    if not tag.startswith("{" + SVG + "}"):
        raise ValueError(f"the frame {file.name} holds the element {tag!r}, which is not SVG")
    return tag[len(SVG) + 2:]


def check_frame(file: Path, edition: str) -> tuple:
    """One frame as a static, accessible vector image of the stated edition; returns its canvas. Raises ValueError."""
    raw = file.read_bytes()
    if len(raw) > MAX_FRAME_BYTES:
        raise ValueError(f"the frame {file.name} is larger than {MAX_FRAME_BYTES} bytes")
    try:
        content = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"the frame {file.name} is not UTF-8 text") from error
    if "<!" in content.replace("<!--", "") or "<?" in content.removeprefix("<?xml"):
        raise ValueError(f"the frame {file.name} holds a document type, an entity or a processing instruction")
    try:
        root = ET.fromstring(content)
    except ET.ParseError as error:
        raise ValueError(f"the frame {file.name} is not well-formed SVG: {error}") from error
    if local(root.tag, file) != "svg":
        raise ValueError(f"the frame {file.name} is not an SVG document")
    box = root.get("viewBox", "")
    if not re.fullmatch(rf"0 0 {NUMBER} {NUMBER}", box) or "preserveAspectRatio" in root.attrib:
        raise ValueError(f"the frame {file.name} needs a viewBox that starts at 0 0, and no preserveAspectRatio")
    box_width, box_height = (float(x) for x in box.split()[2:])
    try:
        width, height = float(root.get("width", "")), float(root.get("height", ""))
    except ValueError as error:
        raise ValueError(f"the frame {file.name} needs a width and a height in px") from error
    if abs(width - DISPLAY[edition]) > 0.01 or abs(height - box_height * width / box_width) > 0.02:
        raise ValueError(f"the frame {file.name} must be {DISPLAY[edition]:.0f} px wide, with the height of its viewBox at that width")
    scale = width / box_width
    for name in ("title", "desc"):
        child = root.find(f"{{{SVG}}}{name}")
        if child is None or not (child.text or "").strip():
            raise ValueError(f"the frame {file.name} has no <{name}>")
    for element in root.iter():
        tag = local(element.tag, file)
        if tag not in ELEMENTS:
            raise ValueError(f"the frame {file.name} holds <{tag}>; a frame is a static drawing ({', '.join(sorted(ELEMENTS))})")
        for attribute, value in element.attrib.items():
            if attribute not in ATTRIBUTES:
                raise ValueError(f"the frame {file.name} has the attribute {attribute!r} on <{tag}>, which a static drawing does not need")
            if OUTSIDE.search(value):
                raise ValueError(f"the frame {file.name} refers to something outside itself in {attribute!r}")
        if "transform" in element.attrib and not TRANSFORM.fullmatch(element.attrib["transform"]):
            raise ValueError(f"the frame {file.name} has a transform other than a translation: {element.attrib['transform']!r}")
        if "font-size" in element.attrib.get("style", ""):
            raise ValueError(f"the frame {file.name} sets a font size in a style attribute; use the classes of the figure style")
        size = element.attrib.get("font-size")
        if size is not None:
            if re.fullmatch(NUMBER, size):
                shown = float(size) * scale
                if shown < TEXT_MIN:
                    raise ValueError(f"the frame {file.name} has text of {shown:.1f} px at {width:.0f} px; 11 px at least")
            elif not (tag == "tspan" and re.fullmatch(r"\d+(?:\.\d+)?%", size) and float(size[:-1]) >= 70.0):
                raise ValueError(f"the frame {file.name} has the font size {size!r}; a number, or 70 % and more on a subscript")
        if tag == "style":
            css = element.text or ""
            if OUTSIDE.search(css) or "<" in css:
                raise ValueError(f"the frame {file.name} refers to something outside itself in its style")
            for declared in re.findall(r"font-size\s*:\s*([^;}]+)", css):
                found = re.fullmatch(rf"({NUMBER})px", declared.strip())
                if not found:
                    raise ValueError(f"the frame {file.name} declares the font size {declared.strip()!r}; px only")
                if float(found.group(1)) * scale < TEXT_MIN:
                    raise ValueError(f"the frame {file.name} has text of {float(found.group(1)) * scale:.1f} px at {width:.0f} px; 11 px at least")
    return box, root.get("width"), root.get("height")


def check(path: Path, schema: dict) -> dict:
    """Validate one manifest and its frames; returns the manifest. Raises ValueError with the reason."""
    import jsonschema

    where = f"Interactive figure {path.name}"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError(f"{where} is not JSON: {error}") from error
    errors = sorted(jsonschema.Draft202012Validator(schema).iter_errors(data), key=lambda e: list(e.path))
    if errors:
        raise ValueError(f"{where} does not follow {SCHEMA_PATH}: {errors[0].message} at {'/'.join(map(str, errors[0].path)) or 'the top'}")
    figure, folder, languages, steps = data["figure"], path.parent, data["languages"], data["steps"]
    if not PLAIN_FIGURE.fullmatch(figure) or path.name != f"{figure}.interactive.json":
        raise ValueError(f"{where} names the figure {figure!r}; the file must be {figure}.interactive.json")
    # An interactive figure follows its static figure: where the plain figure has a Chinese twin, every frame has one.
    has_zh = (folder / f"{figure}.zh-CN.svg").is_file()
    if languages != (["en", "zh-CN"] if has_zh else ["en"]):
        raise ValueError(f"{where} lists the languages {languages}; they must be those of the plain figure")
    if not 0 <= data["default"] < len(steps):
        raise ValueError(f"{where} names a default step that does not exist")

    def in_the_languages(text: dict, what: str) -> None:
        if set(text) != set(languages):
            raise ValueError(f"{where}: {what} is not given in exactly the languages {languages}")

    in_the_languages(data["parameter"]["label"], "the label of the parameter")
    labels = [[readout["label"] for readout in step["readouts"]] for step in steps]
    if any(row != labels[0] for row in labels):
        raise ValueError(f"{where}: every step needs the same read-outs, with the same labels in the same order")
    if data["parameter"]["kind"] == "range":
        numbers = [step["number"] for step in steps]
        if any(b <= a for a, b in zip(numbers, numbers[1:])):
            raise ValueError(f"{where}: the steps of a range stand in ascending order of 'number', found {numbers}")
        long = [number for number in numbers if step_number(number) != number]
        if long:
            raise ValueError(f"{where}: the 'number' of a step has six significant digits at most, so that it is the same on every "
                             f"machine; round it where it is made (step_number): found {long}")
    for language in languages:
        values = [step["value"].get(language) for step in steps]
        if len(set(values)) != len(values):
            raise ValueError(f"{where}: two steps have the same value ({language})")
    canvases: dict[tuple[str, str], set[tuple]] = {}
    pictures: dict[tuple[str, str], dict[bytes, str]] = {}
    for index, step in enumerate(steps):
        expected = figure if index == data["default"] else frame_name(figure, index)
        if step["frame"] != expected:
            raise ValueError(f"{where}: step {index + 1} must use the frame {expected!r} (the default step uses the plain figure), found {step['frame']!r}")
        for name, text in [("value", step["value"]), ("alt", step["alt"])] + [
                (f"read-out {k + 1}", part) for k, readout in enumerate(step["readouts"]) for part in (readout["label"], readout["value"])]:
            in_the_languages(text, f"the {name} of step {index + 1}")
        for key, file in variants(folder, step["frame"], languages).items():
            if not file.is_file():
                raise ValueError(f"{where}: the frame {file.name} is missing; a partial set of frames is refused")
            try:
                canvases.setdefault(key, set()).add(check_frame(file, key[1]))
            except ValueError as error:
                raise ValueError(f"{where}: {error}") from error
            twin = pictures.setdefault(key, {}).setdefault(file.read_bytes(), file.name)
            if twin != file.name:
                raise ValueError(f"{where}: the frames {twin} and {file.name} are the same picture")
    for (language, edition), found in canvases.items():
        if len(found) != 1:
            raise ValueError(f"{where}: the {edition} frames ({language}) differ in size ({'; '.join(sorted(' '.join(c) for c in found))}); "
                             "a page exchanges the picture, so every frame needs the same canvas")
    return data


def check_tree(assets: Path, schema: dict, linked: set[Path]) -> list[dict]:
    """Every manifest and every frame under assets/ belongs to a figure that a picture-first lesson links.

    `linked` holds the plain figures (resolved paths of <figure>.svg) that such lessons link. A manifest elsewhere, a
    frame that no manifest names and a manifest that does not parse are refused, so that a sync which copies a
    folder meets nothing unchecked.
    """
    manifests, named = [], set()
    for path in sorted(assets.rglob("*.interactive.json")):
        figure = path.with_name(path.name.removesuffix(".interactive.json") + ".svg")
        if figure.resolve() not in linked:
            raise ValueError(f"Interactive figure {path.name}: no picture-first lesson links {figure.name}; a manifest lies only beside "
                             "a figure of such a lesson")
        data = check(path, schema)
        manifests.append(data)
        for step in data["steps"]:
            named.update(file.resolve() for file in variants(path.parent, step["frame"], data["languages"]).values())
    for file in sorted(assets.rglob("*.svg")):
        if is_frame_file(file.name) and file.resolve() not in named:
            raise ValueError(f"The frame {file.relative_to(assets.parent).as_posix()} is named by no manifest; remove it or name it")
    return manifests
