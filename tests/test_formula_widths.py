"""No formula of a picture-first lesson is wider than a phone's line.

A renderer sets a formula on one line and does not break it. One that is wider than the text column makes a reader on
a phone scroll sideways inside a sentence. The width is estimated here from the source, in em of the text size, because
no renderer runs in the tests: digits and letters half an em, an operator or a relation with the space round it, a
fraction as wide as its wider part, sub- and superscripts smaller. The estimate is rough and errs on the wide side.

Two limits. A formula inside a sentence or a numbered step may be 15 em wide; a display formula, alone between `$$`
on lines of its own, 20 em. A longer one is split: several formulas side by side become one display formula each, and
a long one is broken at a relation or an operator, the second part beginning with `{}` and that sign.
"""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
INLINE_LIMIT = 15.0     # em: what fits a numbered step inside the answers on a phone
DISPLAY_LIMIT = 20.0    # em: the text column of a phone
BINARY = {"\\times", "\\cdot", "\\pm", "\\mp"}
RELATION = {"\\approx", "\\le", "\\ge", "\\leq", "\\geq", "\\neq", "\\propto", "\\to", "\\rightarrow", "\\leftarrow", "\\Longrightarrow", "\\Rightarrow",
            "\\ll", "\\gg", "\\equiv", "\\sim"}
WRAPPER = {"\\text", "\\mathrm", "\\mathit", "\\mathbf", "\\operatorname", "\\sqrt", "\\bar", "\\hat", "\\vec", "\\underline", "\\overline", "\\tilde", "\\dot"}
UNSEEN = {"\\left", "\\right", "\\bigl", "\\bigr", "\\Bigl", "\\Bigr", "\\big", "\\Big", "\\!", "\\displaystyle", "\\limits", "\\nolimits"}
SPACE = {"\\,": 0.17, "\\;": 0.28, "\\:": 0.28, "\\ ": 0.28, "\\quad": 1.0, "\\qquad": 2.0}
WORD = {"\\sin": 1.6, "\\cos": 1.6, "\\tan": 1.6, "\\log": 1.6, "\\exp": 1.6, "\\max": 1.6, "\\min": 1.6, "\\arg": 1.6, "\\ln": 1.0}


def group(tex: str, at: int) -> tuple[str, int]:
    """The argument that begins at `at`: what stands in braces, one command, or one character; and where it ends."""
    while at < len(tex) and tex[at] == " ":
        at += 1
    if at < len(tex) and tex[at] == "{":
        depth = 0
        for end in range(at, len(tex)):
            depth += {"{": 1, "}": -1}.get(tex[end], 0)
            if depth == 0:
                return tex[at + 1:end], end + 1
        return tex[at + 1:], len(tex)
    if at < len(tex) and tex[at] == "\\":
        name = re.match(r"\\([a-zA-Z]+|.)", tex[at:]).group(0)
        return name, at + len(name)
    return tex[at:at + 1], at + 1


def width(tex: str, display: bool = False, scale: float = 1.0) -> float:
    """Width in em of a formula as a renderer sets it on one line, estimated from its source."""
    total, at = 0.0, 0
    while at < len(tex):
        c = tex[at]
        if c == "\\":
            name = re.match(r"\\([a-zA-Z]+|.)", tex[at:]).group(0)
            at += len(name)
            if name in ("\\frac", "\\dfrac", "\\tfrac"):
                above, at = group(tex, at)
                below, at = group(tex, at)
                total += max(width(above, False, 0.8 * scale), width(below, False, 0.8 * scale)) + 0.25 * scale
            elif name in WRAPPER:
                inner, at = group(tex, at)
                total += width(inner, display, scale) + (0.5 * scale if name == "\\sqrt" else 0.0)
            elif name == "\\sum":
                limits = 0.0
                while at < len(tex) and tex[at] in "_^":  # in a display formula the limits stand under and over the sign
                    inner, at = group(tex, at + 1)
                    limits = max(limits, width(inner, False, 0.7 * scale)) if display else limits + width(inner, False, 0.7 * scale)
                total += max(1.4 * scale, limits) if display else 1.1 * scale + limits
            elif name in BINARY:
                total += 1.22 * scale
            elif name in RELATION:
                total += 1.33 * scale
            elif name in SPACE:
                total += SPACE[name] * scale
            elif name in WORD:
                total += WORD[name] * scale
            elif name in ("\\begin", "\\end"):
                _, at = group(tex, at)
            elif name not in UNSEEN:
                total += 0.6 * scale                    # a Greek letter or another symbol
        elif c in "_^":
            inner, at = group(tex, at + 1)
            total += width(inner, False, 0.7 * scale)
        elif c == "{":
            inner, at = group(tex, at)
            total += width(inner, display, scale)
        else:
            at += 1
            if c in "+-−":
                total += 1.22 * scale
            elif c in "=<>":
                total += 1.33 * scale
            elif c in "()[]|/.,:;!'":
                total += 0.36 * scale
            elif "\u4e00" <= c <= "\u9fff":
                total += 1.0 * scale
            elif c not in " \t\n&}":
                total += 0.52 * scale
    return total


def formulas(text: str):
    """Every formula of a lesson as (line, display?, source). A display formula stands alone between `$$` lines."""
    lines = text.split("\n")
    inside, start, body = False, 0, []
    for number, line in enumerate(lines, 1):
        if line.strip() == "$$":
            if inside:
                yield start, True, "\n".join(body)
            inside, start, body = not inside, number, []
        elif inside:
            body.append(line)
        else:
            for found in re.finditer(r"\$\$(.+?)\$\$", line):
                yield number, False, found.group(1)


def too_wide(text: str) -> list[tuple[int, float, str]]:
    return [(line, round(width(tex, display), 1), tex) for line, display, tex in formulas(text)
            if width(tex, display) > (DISPLAY_LIMIT if display else INLINE_LIMIT)]


class FormulaWidths(unittest.TestCase):
    def test_the_estimate_on_formulas_whose_width_is_known_roughly(self):
        self.assertAlmostEqual(width("x"), 0.52)
        self.assertAlmostEqual(width("a + b"), 2 * 0.52 + 1.22)
        self.assertAlmostEqual(width("a = b"), 2 * 0.52 + 1.33)
        self.assertLess(width(r"\frac{V_{in}}{1 - D}"), width("V_{in}/(1 - D)"))          # a fraction is as wide as its wider part
        self.assertLess(width("V_{out}"), width("Vout"))                                  # a subscript is smaller
        self.assertAlmostEqual(width(r"\Bigl[x\Bigr]"), width("[x]"))                      # sizing commands add nothing
        self.assertLess(width(r"\sum_{k=0}^{2} x", display=True), width(r"\sum_{k=0}^{2} x"))   # limits stack in a display formula
        self.assertGreater(width(r"a, \qquad b"), width("a") + width("b") + 2.0)
        self.assertGreater(width("(0.0588 \\times 0.9 + 0.0378 \\times 0.504) \\times 11.11/100"), INLINE_LIMIT)

    def test_formulas_are_found_inside_sentences_and_between_lines(self):
        text = "A step with $$a = b$$ and $$c$$.\n\n$$\nx = y\n$$\n\n$$\np\n= q\n$$\n"
        self.assertEqual(list(formulas(text)), [(1, False, "a = b"), (1, False, "c"), (3, True, "x = y"), (7, True, "p\n= q")])
        wide = "$$\n" + " + ".join("x_{%d}" % k for k in range(12)) + "\n$$\n"
        self.assertEqual([line for line, _, _ in too_wide(wide)], [1])
        self.assertEqual(too_wide("Short: $$a = b$$.\n"), [])

    def test_no_formula_of_a_picture_first_lesson_is_wider_than_a_phones_line(self):
        rows = json.loads((ROOT / "generated/lessons.json").read_text(encoding="utf-8"))["lessons"]
        lessons = [row for row in rows if row["format"] == "aipe-lesson-v3"]
        self.assertGreater(len(lessons), 240)
        found = []
        for row in lessons:
            for line, em, tex in too_wide((ROOT / row["source"]).read_text(encoding="utf-8")):
                found.append(f"{row['source']}:{line}: {em} em: {' '.join(tex.split())[:90]}")
        self.assertEqual(found, [], "formulas wider than a phone's line; split them as the head of this file says:\n" + "\n".join(found))


if __name__ == "__main__":
    unittest.main()
