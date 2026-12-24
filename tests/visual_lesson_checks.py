"""Checks shared by the tests of picture-first modules: the two language editions of a lesson are in step, and the
figures are current, referenced, static, accessible and in the AIPE figure style. Each function takes the test case
that calls it."""
import importlib.util
from pathlib import Path
import re
import xml.dom.minidom

ROOT = Path(__file__).resolve().parents[1]

spec = importlib.util.spec_from_file_location("catalogue", ROOT / "scripts/build_catalogue.py")
catalogue = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalogue)

MINUS = "\u2212"


def f(value: float, digits: int, unit: str = "", sign: bool = False) -> str:
    """A number as the lessons print it: fixed decimals, a real minus sign, a space before the unit."""
    body = f"{value:+.{digits}f}" if sign else f"{value:.{digits}f}"
    return body.replace("-", MINUS) + (f" {unit}" if unit else "")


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
    committed = {p.name for p in (ROOT / figures.OUT).glob("*.svg")}
    case.assertEqual(committed, {Path(r).name for r in outputs})


def every_figure_is_used(case, text, lessons, out: str) -> None:
    used = set()
    for slug in lessons:
        for language in ("en", "zh-CN"):
            used |= {Path(target).name for _, target in catalogue.IMAGE.findall(text(slug, language))}
    # Each figure a lesson links has a narrow twin for phones; nothing else is committed.
    case.assertEqual(used | {name[:-4] + ".narrow.svg" for name in used}, {p.name for p in (ROOT / out).glob("*.svg")})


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
