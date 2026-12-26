"""Checks shared by the tests of picture-first modules: the two language editions of a lesson are in step, and the
figures are current, referenced, static, accessible and in the AIPE figure style. Each function takes the test case
that calls it."""
import importlib.util
import json
from pathlib import Path
import re
import sys
import xml.dom.minidom

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import figure_style  # noqa: E402
import interactive_figures as interactive  # noqa: E402

spec = importlib.util.spec_from_file_location("catalogue", ROOT / "scripts/build_catalogue.py")
catalogue = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalogue)

MINUS = "\u2212"


def f(value: float, digits: int, unit: str = "", sign: bool = False) -> str:
    """A number as the lessons print it: fixed decimals, a real minus sign, a space before the unit."""
    body = f"{value:+.{digits}f}" if sign else f"{value:.{digits}f}"
    return body.replace("-", MINUS) + (f" {unit}" if unit else "")


def numbers_come_from_the_lab(case, text, computed: dict[str, list[str]], given: dict[str, list[str]], least: int = 6) -> None:
    """Every number a lesson teaches with is one its labs compute now, or a stated given of the design.

    `computed` holds, for each lesson, strings formatted by the test from what the labs return; `given` holds the
    inputs and round figures a lesson states and does not compute. From the objectives to the end of the worked
    example, captions included, no other number may appear, so a value that the lab no longer computes cannot stay in
    the text. In the worked example each lab value also stands at least once with its sign and unit. (An alternative text describes its figure in round numbers and is not read here; the figure itself is
    drawn from the lab.) A worked example holds at most the number of values the form allows and quotes
    several lab values with their units, and what one edition quotes the other quotes too."""
    for slug, strings in computed.items():
        known = {number for string in strings for number in catalogue.EXAMPLE_NUMBER.findall(string)} | set(given[slug])
        quoted = {}
        for language in ("en", "zh-CN"):
            sections = catalogue.split_sections(text(slug, language))
            headings = [heading for heading, _ in sections]
            example_heading = catalogue.VISUAL_CLOSING[language][0]
            for heading, body in sections[:headings.index(example_heading) + 1]:
                for number in catalogue.example_numbers(body):
                    case.assertIn(number, known, f"{slug} ({language}), section '{heading}': {number} is neither a lab value nor a given")
            example = dict(sections)[example_heading]
            held = catalogue.example_numbers(example) + catalogue.worded_numbers(example, language)
            case.assertLessEqual(len(held), catalogue.VISUAL_EXAMPLE_NUMBERS, f"{slug} ({language}): {held}")
            # In the worked example a lab value stands at least once as the lab prints it, sign and unit included,
            # so that a number cannot pass as another quantity that happens to have the same digits.
            for number in catalogue.example_numbers(example):
                if number not in given[slug]:
                    printed = [string for string in strings if number in catalogue.EXAMPLE_NUMBER.findall(string)]
                    case.assertTrue(any(string in example for string in printed),
                                    f"{slug} ({language}): {number} stands in the worked example without the unit of any of {printed}")
            case.assertGreaterEqual(sum(string in example for string in strings), least, f"{slug} ({language}): the worked example quotes too few lab values")
            prose = catalogue.IMAGE.sub(" ", text(slug, language))
            quoted[language] = [string for string in strings if string in prose]
        case.assertEqual(quoted["en"], quoted["zh-CN"], f"{slug}: the editions quote different lab values")


def editions_in_step(case, text, lessons, least_delimiters: int = 20) -> None:
    """English and Chinese have the same sections, figures, display equations, commands and numbers."""
    for slug in lessons:
        en, zh = text(slug), text(slug, "zh-CN")
        for edition in (en, zh):
            case.assertGreater(edition.count("$$"), least_delimiters, f"{slug}: the mathematics delimiters are missing")
            case.assertEqual(edition.count("$$") % 2, 0, slug)
            # A part number such as C3M0040120K is a name, not a number: digits that follow a letter are left alone.
            case.assertIsNone(re.search(r"(?<![A-Za-z0-9])\d{4,}[A-Za-z\\]", edition), f"{slug}: a number runs into a symbol")
        case.assertEqual(en.count("$$"), zh.count("$$"), slug)
        sections_en, sections_zh = catalogue.split_sections(en), catalogue.split_sections(zh)
        case.assertEqual(len(sections_en), len(sections_zh), slug)
        case.assertEqual(len(catalogue.IMAGE.findall(en)), len(catalogue.IMAGE.findall(zh)), slug)
        display = r"^\$\$\s*$.*?^\$\$\s*$"
        maths_en = [re.sub(r"\\text\{[^}]*\}", "", m) for m in re.findall(display, en, flags=re.S | re.M)]
        maths_zh = [re.sub(r"\\text\{[^}]*\}", "", m) for m in re.findall(display, zh, flags=re.S | re.M)]
        case.assertEqual(maths_en, maths_zh, f"{slug}: display equations differ between the editions")
        case.assertEqual(re.findall(r"```sh\n(.*?)```", en, flags=re.S), re.findall(r"```sh\n(.*?)```", zh, flags=re.S), slug)
        number = r"\d+\.\d+|\d{2,}"  # single digits may be written as words in one language
        for (heading_en, body_en), (_, body_zh) in zip(sections_en[:-1], sections_zh[:-1]):
            strip = lambda body: re.sub(r"!\[[^\]]*\]\([^)]*\)", "", body)
            case.assertEqual(sorted(re.findall(number, strip(body_en))), sorted(re.findall(number, strip(body_zh))),
                             f"{slug}: numbers differ in section '{heading_en}'")


def figures_follow_the_language(case, text, lessons) -> None:
    for slug in lessons:
        names_en = [Path(target).name for _, target in catalogue.IMAGE.findall(text(slug))]
        names_zh = [Path(target).name for _, target in catalogue.IMAGE.findall(text(slug, "zh-CN"))]
        case.assertEqual([n.replace(".svg", ".zh-CN.svg") for n in names_en], names_zh, slug)


def committed_figures_are_drawn_by(case, figures, script: str) -> None:
    outputs = figures.build()
    for relative, content in outputs.items():
        case.assertEqual((ROOT / relative).read_text(encoding="utf-8"), content, f"{relative} is stale: run {script}")
    committed = {p.name for p in (ROOT / figures.OUT).iterdir()}  # figures, frames and manifests, and nothing else
    case.assertEqual(committed, {Path(r).name for r in outputs})


def every_figure_is_used(case, text, lessons, out: str) -> None:
    used = set()
    for slug in lessons:
        for language in ("en", "zh-CN"):
            used |= {Path(target).name for _, target in catalogue.IMAGE.findall(text(slug, language))}
    # Each figure a lesson links has a narrow twin for phones; the frames of the interactive figures are the only
    # other pictures of the folder.
    expected = used | {name[:-4] + ".narrow.svg" for name in used}
    for path in (ROOT / out).glob("*.interactive.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        for step in data["steps"]:
            expected |= {file.name for file in interactive.variants(path.parent, step["frame"], data["languages"]).values()}
    case.assertEqual(expected, {p.name for p in (ROOT / out).glob("*.svg")})


TEXT_ELEMENT = re.compile(r'<text x="([-0-9.]+)" y="[-0-9.]+" class="([^"]*)"(?: text-anchor="(\w+)")?>(.*?)</text>')


def texts_past_the_canvas(path: Path, slack: float = 0.0) -> list[str]:
    """The texts of one figure file that reach past the left or right edge of its canvas, each as a sentence.

    The width of a text is estimated as the figure style estimates it when it wraps a title
    (figure_style.text_width), which errs on the wide side: a text named here may still fit in the font of the build
    machine, but it would be cut in a font a tenth wider, and a reader's device chooses the font. A text element this
    function cannot read is named too, so that nothing passes unread."""
    content, found = path.read_text(encoding="utf-8"), []
    kept = figure_style.EDITION
    figure_style.set_edition("narrow" if path.name.endswith(".narrow.svg") else "wide")
    try:
        read = TEXT_ELEMENT.findall(content)
        if len(read) != len(re.findall(r"<text\b", content)):
            found.append(f"{path.name}: a text element is not written as the figure style writes it")
        for x, cls, anchor, body in read:
            classes = cls.split()
            kind = "title" if "t" in classes else "small" if "s" in classes else "text"
            plain = figure_style.plain_length(body).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
            width = figure_style.text_width(plain, kind)
            left = float(x) - (width if anchor == "end" else width / 2.0 if anchor == "middle" else 0.0)
            if left < -slack:
                found.append(f"{path.name}: the text {plain!r} starts left of the canvas")
            if left + width > figure_style.WIDTH + slack:
                found.append(f"{path.name}: the text {plain!r} runs past the right edge of the canvas")
    finally:
        figure_style.set_edition(kept)
    return found


def text_stays_on_the_canvas(case, out: str, prefix: str = "", slack: float = 0.0) -> None:
    """No text of a figure of the folder reaches past the left or right edge of its canvas, in any edition."""
    found = [line for path in sorted((ROOT / out).glob(prefix + "*.svg")) for line in texts_past_the_canvas(path, slack)]
    case.assertEqual(found, [], "give the text room or shorten it")


# ---- interactive figures (docs/website-integration.md)
# Lower-case Latin that is no English word left untranslated: functions and subscripts in common use, and units
# written in lower case, with a prefix or without (krad/s, kvar).
LATIN_IN_CHINESE = re.compile(r"sin|cos|tan|exp|log|max|min|rms|avg|[kmnpu]?(?:rad|var|deg|ppm|dec|div|bit)")


def chinese_texts(node):
    """Every Chinese text of a manifest."""
    if isinstance(node, dict):
        if isinstance(node.get("zh-CN"), str):
            yield node["zh-CN"]
        for value in node.values():
            yield from chinese_texts(value)
    elif isinstance(node, list):
        for value in node:
            yield from chinese_texts(value)


def untranslated(data: dict, allowed=()) -> list[tuple[str, str]]:
    """English words left in the Chinese texts of a manifest: (word, text). Names, abbreviations and units are none."""
    return [(word, string) for string in chinese_texts(data) for word in re.findall(r"(?<![A-Za-z])[a-z]{3,}(?![A-Za-z])", string)
            if not LATIN_IN_CHINESE.fullmatch(word) and word not in allowed]


def visible_text(svg: str) -> str:
    """What a reader sees drawn in a figure: its text without markup; title, description and style sheet left out."""
    return re.sub(r"<[^>]+>", "", re.sub(r"<(title|desc|style)\b.*?</\1>", "", svg, flags=re.S))


def manifest(out: str, name: str) -> dict:
    return json.loads((ROOT / out / f"{name}.interactive.json").read_text(encoding="utf-8"))


def frame_texts(out: str, name: str, step: dict) -> dict[str, str]:
    """The drawn text of every file of a step's frame, without markup: file name -> text."""
    return {file.name: visible_text(file.read_text(encoding="utf-8"))
            for file in interactive.variants(ROOT / out, step["frame"], manifest(out, name)["languages"]).values()}


def frames_show(case, out: str, name: str, values: list[str], rows: list[dict]) -> None:
    """Step by step: the value of the parameter, the read-outs, and that every file of the frame prints them.

    `values`: the value text of each step (English). `rows`: for each step {"readouts": {"en": [...], "zh-CN":
    [...]}, "drawn": [...]} with the read-out texts as the test formats them from the lab and the strings every file
    of the step's frame must show."""
    data = manifest(out, name)
    case.assertEqual([step["value"]["en"] for step in data["steps"]], values, name)
    case.assertEqual(len(rows), len(data["steps"]), name)
    for step, row in zip(data["steps"], rows):
        for language in ("en", "zh-CN"):
            case.assertEqual([r["value"][language] for r in step["readouts"]], row["readouts"][language], f"{name} {step['value']['en']} ({language})")
        for file, content in frame_texts(out, name, step).items():
            for string in row["drawn"]:
                case.assertIn(string, content, f"{file} does not show {string}")


def interactive_figures_follow_the_contract(case, text, out: str, expected: dict[str, list[str]], allowed=()) -> None:
    """The interactive figures of a folder: `expected` names them lesson by lesson, in the order the lesson links them."""
    schema = json.loads((ROOT / interactive.SCHEMA_PATH).read_text(encoding="utf-8"))
    case.assertEqual(sorted(name for names in expected.values() for name in names),
                     sorted(p.name[:-len(".interactive.json")] for p in (ROOT / out).glob("*.interactive.json")))
    for slug, names in expected.items():
        linked = [Path(target).name for _, target in catalogue.IMAGE.findall(text(slug))]
        found = [name[:-4] for name in linked if (ROOT / out / name.replace(".svg", ".interactive.json")).is_file()]
        case.assertEqual(found, names, slug)
        case.assertLessEqual(len(found), interactive.MAX_PER_LESSON, slug)
        for name in names:
            data = interactive.check(ROOT / out / f"{name}.interactive.json", schema)
            case.assertEqual(data["languages"], ["en", "zh-CN"])
            case.assertEqual(data["steps"][data["default"]]["frame"], data["figure"])  # the default step is the plain figure
            case.assertEqual(untranslated(data, allowed), [], name)
            for step in data["steps"]:
                case.assertRegex(step["alt"]["zh-CN"], r"[\u4e00-\u9fff]")
                # What a read-out says stands in the picture of its step, in both languages and editions.
                for file, content in frame_texts(out, name, step).items():
                    language = "zh-CN" if ".zh-CN" in file else "en"
                    for readout in step["readouts"]:
                        case.assertIn(readout["value"][language], content, f"{file} does not show {readout['value'][language]}")
            # The caption of the figure says, in the lesson, that it can be changed on the website.
            for language, phrase in (("en", "AIPE website"), ("zh-CN", "AIPE 网站")):
                body = text(slug, language)
                caption = body[body.index(f"{name}{'.zh-CN' if language == 'zh-CN' else ''}.svg"):].split("\n\n")[1]
                case.assertIn(phrase, caption, f"{slug} ({language}): the caption of {name} does not say that the figure is interactive")


def figures_are_static_accessible_vector_images(case, out: str) -> None:
    for path in sorted((ROOT / out).glob("*.svg")):
        content = path.read_text(encoding="utf-8")
        document = xml.dom.minidom.parseString(content)
        root = document.documentElement
        case.assertEqual(root.tagName, "svg", path.name)
        case.assertTrue(root.getAttribute("viewBox"), path.name)
        case.assertEqual(root.getAttribute("viewBox").split()[2], "440", path.name)
        narrow = path.name.endswith(".narrow.svg")
        shown = float(root.getAttribute("width"))
        case.assertEqual(shown, 290.0 if narrow else 720.0, path.name)
        # Text between 11 and 15 px at the width the edition is shown at.
        for size in re.findall(r"font-size:([0-9.]+)px", content):
            case.assertTrue(10.95 <= float(size) * shown / 440.0 <= 15.05, f"{path.name}: text of {float(size) * shown / 440.0:.1f} px")
        case.assertNotIn('class="bg"', content, path.name)  # no frame and no background: the page supplies the card
        case.assertTrue(document.getElementsByTagName("title")[0].firstChild.data.strip(), path.name)
        case.assertGreater(len(document.getElementsByTagName("desc")[0].firstChild.data), 30 if ".zh-CN" in path.name else 60, path.name)
        case.assertIn("#1f6f9c", content, path.name)  # the shared AIPE figure palette, light only
        case.assertNotIn("prefers-color-scheme", content, path.name)
        # What the website refuses in an imported image, and anything fetched from elsewhere.
        case.assertIsNone(re.search(r"<\s*(?:script|foreignObject|image|use)\b|\bon\w+\s*=|(?:href|src)\s*=", content, re.I), path.name)
        case.assertNotIn("{{", content, path.name)
        case.assertNotIn("{%", content, path.name)
        if ".zh-CN." in path.name:
            case.assertRegex(document.getElementsByTagName("title")[0].firstChild.data, r"[\u4e00-\u9fff]", path.name)
        # No drawn text may reach past the canvas.
        case.assertNotRegex(content, r'<text x="-', path.name)
        case.assertEqual(texts_past_the_canvas(path), [], "give the text room or shorten it")
