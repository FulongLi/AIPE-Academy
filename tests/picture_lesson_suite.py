"""Checks shared by the tests of picture-first lessons whose figures are drawn through scripts/lesson_figures.py: the
figure folder is current and holds nothing else, every figure is used, and the interactive figures follow their
contract and show, frame by frame, what the lab computes. Each function takes the test case that calls it."""
import json
import math
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import figure_style  # noqa: E402
import interactive_figures as interactive  # noqa: E402
import visual_lesson_checks as checks  # noqa: E402


def v(quantity: dict) -> float:
    return quantity["value"]


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


def run_cli(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(ROOT / script), *args], capture_output=True, text=True, timeout=180)


def lab_runs_and_refuses(case, script: str, bad_arguments: list[str]) -> dict:
    """The command line prints JSON without NaN with the default inputs, and exits with code 2 and 'error:' on a bad input."""
    done = run_cli(script)
    case.assertEqual(done.returncode, 0, done.stderr)
    result = json.loads(done.stdout)
    case.assertTrue(no_nan(result), script)
    for key in ("model", "validation_status", "assumptions", "limitations"):
        case.assertIn(key, result, script)
    failed = run_cli(script, *bad_arguments)
    case.assertEqual(failed.returncode, 2, script)
    case.assertTrue(failed.stderr.startswith("error: "), failed.stderr)
    case.assertEqual(failed.stdout, "")
    return result


def figures_are_current(case, figures, script: str) -> None:
    """The committed folder is exactly what the script draws now: figures, frames and manifests."""
    outputs = figures.build()
    for relative, content in outputs.items():
        case.assertEqual((ROOT / relative).read_text(encoding="utf-8"), content, f"{relative} is stale: run {script}")
    case.assertEqual({p.name for p in (ROOT / figures.OUT).iterdir()}, {Path(r).name for r in outputs})


def every_figure_is_used(case, text, lessons, out: str) -> None:
    """The pictures of the folder are the figures the lessons link, their narrow twins and the frames the manifests name."""
    used = set()
    for slug in lessons:
        for language in ("en", "zh-CN"):
            used |= {Path(target).name for _, target in checks.catalogue.IMAGE.findall(text(slug, language))}
    expected = used | {name[:-4] + ".narrow.svg" for name in used}
    for manifest in (ROOT / out).glob("*.interactive.json"):
        data = json.loads(manifest.read_text(encoding="utf-8"))
        for step in data["steps"]:
            expected |= {file.name for file in interactive.variants(manifest.parent, step["frame"], data["languages"]).values()}
    case.assertEqual(expected, {p.name for p in (ROOT / out).glob("*.svg")})


def interactive_figures_follow_the_contract(case, text, out: str, expected: dict[str, dict[str, tuple]]) -> dict[str, dict]:
    """`expected`: lesson slug -> {figure name: (kind, number of steps)}, in the order the lesson links them.
    Returns the manifests by figure name."""
    schema = json.loads((ROOT / interactive.SCHEMA_PATH).read_text(encoding="utf-8"))
    manifests = {}
    for slug, figures in expected.items():
        linked = [Path(target).name for _, target in checks.catalogue.IMAGE.findall(text(slug))]
        found = [name[:-4] for name in linked if (ROOT / out / name.replace(".svg", ".interactive.json")).is_file()]
        case.assertEqual(found, list(figures), slug)
        case.assertLessEqual(len(found), interactive.MAX_PER_LESSON, slug)
        for name, (kind, count) in figures.items():
            data = interactive.check(ROOT / out / f"{name}.interactive.json", schema)
            case.assertEqual((data["parameter"]["kind"], len(data["steps"])), (kind, count), name)
            case.assertEqual(data["languages"], ["en", "zh-CN"], name)
            case.assertEqual(data["steps"][data["default"]]["frame"], data["figure"], name)
            case.assertLessEqual(len(data["steps"]), interactive.MAX_STEPS, name)
            for step in data["steps"]:
                case.assertLessEqual(len(step["readouts"]), interactive.MAX_READOUTS, name)
                case.assertRegex(step["alt"]["zh-CN"], r"[\u4e00-\u9fff]", name)
                case.assertLessEqual(max(len(step["alt"]["en"]), len(step["alt"]["zh-CN"])), 240, name)
            # The caption of the figure says, in the lesson, that it can be changed on the website.
            for language, phrase in (("en", "On the AIPE website"), ("zh-CN", "在 AIPE 网站上")):
                body = text(slug, language)
                caption = body[body.index(f"{name}{'.zh-CN' if language == 'zh-CN' else ''}.svg"):].split("\n\n")[1]
                case.assertIn(phrase, caption, f"{slug} ({language}): the caption of {name} does not say that the figure is interactive")
            manifests[name] = data
    case.assertEqual({p.name for p in (ROOT / out).glob("*.interactive.json")}, {f"{name}.interactive.json" for name in manifests})
    return manifests


def frames_show(case, out: str, manifest: dict, values: list[str], rows: list[dict]) -> None:
    """Step by step: the value of the parameter, the read-outs, and that every file of the frame prints them.

    `values`: the value text of each step (English). `rows`: for each step {"readouts": {"en": [...], "zh-CN": [...]},
    "drawn": [...]} with the read-out texts as the test formats them from the lab and the strings every frame of
    the step must show."""
    name = manifest["figure"]
    case.assertEqual([step["value"]["en"] for step in manifest["steps"]], values, name)
    case.assertEqual(len(rows), len(manifest["steps"]), name)
    for step, row in zip(manifest["steps"], rows):
        for language in ("en", "zh-CN"):
            case.assertEqual([r["value"][language] for r in step["readouts"]], row["readouts"][language], f"{name} {step['value']['en']} ({language})")
        for file in interactive.variants(ROOT / out, step["frame"], manifest["languages"]).values():
            content = re.sub(r"<[^>]+>", "", file.read_text(encoding="utf-8"))
            for string in row["drawn"]:
                case.assertIn(string, content, f"{file.name} does not show {string}")


def text_stays_on_the_canvas(case, out: str, slack: float = 0.0) -> None:
    """No text of a figure reaches past the left or right edge of its canvas, in any edition.

    The width of a text is estimated as the figure style estimates it when it wraps a title (figure_style.text_width),
    so this catches a label that is cut off, not one that is a pixel too long."""
    pattern = re.compile(r'<text x="([-0-9.]+)" y="[-0-9.]+" class="([^"]*)"(?: text-anchor="(\w+)")?>(.*?)</text>')
    kept = figure_style.EDITION
    try:
        for path in sorted((ROOT / out).glob("*.svg")):
            figure_style.set_edition("narrow" if path.name.endswith(".narrow.svg") else "wide")
            for x, cls, anchor, body in pattern.findall(path.read_text(encoding="utf-8")):
                classes = cls.split()
                kind = "title" if "t" in classes else "small" if "s" in classes else "text"
                plain = figure_style.plain_length(body).replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
                width = figure_style.text_width(plain, kind)
                left = float(x) - (width if anchor == "end" else width / 2.0 if anchor == "middle" else 0.0)
                case.assertGreaterEqual(left, -slack, f"{path.name}: the text {plain!r} starts left of the canvas")
                case.assertLessEqual(left + width, figure_style.WIDTH + slack, f"{path.name}: the text {plain!r} runs past the right edge of the canvas")
    finally:
        figure_style.set_edition(kept)
