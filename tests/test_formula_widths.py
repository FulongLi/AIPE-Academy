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
# On the website at a width of 390 px one em of a formula is 20.74 px; a line of text and a display formula have
# 311 px (15.0 em), a line of a numbered step or a list item 271 px (13.0 em). The estimate was held against the
# renderer on fifteen formulas and lay within 6 % of it either way, so the limits stand that much under the lines.
LINE_LIMIT = 14.0       # em: a display formula, and a formula inside a sentence of running text
STEP_LIMIT = 12.0       # em: a formula inside a numbered step or a list item
BINARY = {"\\times", "\\cdot", "\\pm", "\\mp"}
RELATION = {"\\approx", "\\le", "\\ge", "\\leq", "\\geq", "\\neq", "\\propto", "\\to", "\\rightarrow", "\\leftarrow", "\\Longrightarrow", "\\Rightarrow",
            "\\ll", "\\gg", "\\equiv", "\\sim"}
WRAPPER = {"\\text", "\\mathrm", "\\mathit", "\\mathbf", "\\operatorname", "\\sqrt", "\\bar", "\\hat", "\\vec", "\\underline", "\\overline", "\\tilde", "\\dot"}
UNSEEN = {"\\left", "\\right", "\\bigl", "\\bigr", "\\Bigl", "\\Bigr", "\\big", "\\Big", "\\!", "\\displaystyle", "\\limits", "\\nolimits"}
SPACE = {"\\,": 0.17, "\\;": 0.28, "\\:": 0.28, "\\ ": 0.28, "\\quad": 1.0, "\\qquad": 2.0}
WORD = {"\\sin": 1.39, "\\cos": 1.5, "\\tan": 1.61, "\\log": 1.45, "\\exp": 1.7, "\\max": 2.03, "\\min": 1.84, "\\arg": 1.6, "\\ln": 1.0}
# Widths of the letters of a mathematical italic, in em, rounded: capitals are wide, i, j, l and t narrow.
LOWER = dict(zip("abcdefghijklmnopqrstuvwxyz", (0.53, 0.43, 0.43, 0.52, 0.47, 0.49, 0.48, 0.58, 0.35, 0.41, 0.52, 0.3, 0.88, 0.6, 0.49, 0.5, 0.45, 0.45,
                                                0.47, 0.36, 0.57, 0.49, 0.72, 0.57, 0.49, 0.47)))
UPPER = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", (0.75, 0.76, 0.72, 0.83, 0.74, 0.64, 0.79, 0.83, 0.44, 0.56, 0.85, 0.68, 0.97, 0.8, 0.76, 0.64, 0.79, 0.76,
                                                0.61, 0.58, 0.68, 0.58, 0.94, 0.83, 0.58, 0.68)))
MARK = {"(": 0.39, ")": 0.39, "[": 0.28, "]": 0.28, "|": 0.28, "/": 0.5, ".": 0.28, ",": 0.45, ":": 0.56, ";": 0.45, "!": 0.28, "'": 0.28}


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
                total += 0.57 * scale                   # a Greek letter or another symbol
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
            elif c in MARK:
                total += MARK[c] * scale
            elif "\u4e00" <= c <= "\u9fff":
                total += 1.0 * scale
            elif c not in " \t\n&}":
                total += LOWER.get(c, UPPER.get(c, 0.5)) * scale       # a digit is half an em
    return total


# The lessons of the older forms that are measured too: the first page a reader of their course meets.
OLDER = ("buck-converter", "buck-converter-fundamentals", "three-phase-fundamentals", "solar-pv-fundamentals")
# Formulas that stay wider than the limit because breaking them would harm them: one large fraction, a matrix.
# (file, a piece of the formula's source) -> (its estimated width in em, why it stays).
EXCEPTIONS: dict[tuple[str, str], tuple[float, str]] = {
}


def formulas(text: str):
    """Every formula of a lesson as (line, where, source): `display` alone between `$$` lines, `step` inside a numbered
    step, a list item or a table row, `sentence` inside running text."""
    lines = text.split("\n")
    inside, start, body = False, 0, []
    for number, line in enumerate(lines, 1):
        if line.strip() == "$$":
            if inside:
                yield start, "display", "\n".join(body)
            inside, start, body = not inside, number, []
        elif inside:
            body.append(line)
        else:
            where = "step" if re.match(r"\s*(\d+\.|[-*]|\|)\s", line) else "sentence"
            for found in re.finditer(r"\$\$(.+?)\$\$", line):
                yield number, where, found.group(1)


def limit(where: str) -> float:
    return STEP_LIMIT if where == "step" else LINE_LIMIT


def too_wide(text: str) -> list[tuple[int, float, str]]:
    return [(line, round(width(tex, where == "display"), 1), tex) for line, where, tex in formulas(text)
            if width(tex, where == "display") > limit(where)]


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

    def lessons(self) -> list[dict]:
        """Every picture-first lesson, and the four lessons of the older forms that a reader meets first."""
        rows = json.loads((ROOT / "generated/lessons.json").read_text(encoding="utf-8"))["lessons"]
        return [row for row in rows if row["format"] == "aipe-lesson-v3" or row["slug"] in OLDER]

    def test_no_formula_of_a_lesson_is_wider_than_a_phones_line(self):
        lessons = self.lessons()
        self.assertGreater(len(lessons), 240)
        self.assertEqual(sorted(row["slug"] for row in lessons if row["format"] != "aipe-lesson-v3"), sorted(OLDER))
        found, excused = [], set()
        for row in lessons:
            for line, em, tex in too_wide((ROOT / row["source"]).read_text(encoding="utf-8")):
                flat = " ".join(tex.split())
                reason = next((key for key in EXCEPTIONS if key[0] == row["source"] and key[1] in flat), None)
                if reason is None:
                    found.append(f"{row['source']}:{line}: {em} em: {flat[:90]}")
                else:
                    excused.add(reason)
                    self.assertLessEqual(em, EXCEPTIONS[reason][0], f"{row['source']}: the exception {reason[1]!r} has grown")
        self.assertEqual(found, [], "formulas wider than a phone's line; split them as the head of this file says:\n" + "\n".join(found))
        self.assertEqual(sorted(EXCEPTIONS), sorted(excused), "an exception that no formula needs any more is taken off the list")

    def test_the_exceptions_are_few_and_say_why(self):
        self.assertLessEqual(len(EXCEPTIONS), 24)
        for (source, fragment), (em, why) in EXCEPTIONS.items():
            self.assertTrue((ROOT / source).is_file(), source)
            self.assertTrue(fragment and em > STEP_LIMIT and len(why.split()) >= 4, (source, fragment))


if __name__ == "__main__":
    unittest.main()
