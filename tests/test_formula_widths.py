"""No formula of a picture-first lesson is wider than a phone's line.

A renderer sets a formula on one line and does not break it. One that is wider than the text column makes a reader on
a phone scroll sideways inside a sentence. The width is estimated here from the source, in em of the text size, because
no renderer runs in the tests: digits and letters half an em, an operator or a relation with the space round it, a
fraction as wide as its wider part, sub- and superscripts smaller. The estimate is rough and errs on the wide side.

Two limits. A display formula, alone between `$$` on lines of its own, and a formula inside a sentence of running text
may be 14 em wide; a formula inside a numbered step, a list item or a table row, 12 em. A longer one is split: several
formulas side by side become one display formula each, and a long one is broken at a relation or an operator, the
second part beginning with `{}` and that sign.
"""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
# On the website at a width of 390 px one em of a formula is 20.74 px; a line of text and a display formula have
# 311 px (15.0 em), a line of a numbered step or a list item 271 px (13.0 em). The estimate was held against the
# renderer on fifteen formulas and lay within 7 % of it either way, so the limits stand that much under the lines.
LINE_LIMIT = 14.0       # em: a display formula, and a formula inside a sentence of running text
STEP_LIMIT = 12.0       # em: a formula inside a numbered step or a list item
BINARY = {"\\times", "\\cdot", "\\pm", "\\mp"}
RELATION = {"\\approx", "\\le", "\\ge", "\\leq", "\\geq", "\\neq", "\\propto", "\\to", "\\rightarrow", "\\leftarrow", "\\Longrightarrow", "\\Rightarrow",
            "\\ll", "\\gg", "\\equiv", "\\sim"}
WRAPPER = {"\\sqrt", "\\boxed", "\\bar", "\\hat", "\\vec", "\\underline", "\\overline", "\\tilde", "\\dot", "\\ddot", "\\mathbb", "\\mathcal"}
UNSEEN = {"\\left", "\\right", "\\bigl", "\\bigr", "\\Bigl", "\\Bigr", "\\big", "\\Big", "\\!", "\\displaystyle", "\\limits", "\\nolimits"}
SPACE = {"\\,": 0.17, "\\;": 0.28, "\\:": 0.28, "\\ ": 0.28, "\\quad": 1.0, "\\qquad": 2.0}
WORD = {"\\sin": 1.22, "\\cos": 1.33, "\\tan": 1.44, "\\log": 1.28, "\\exp": 1.53, "\\max": 1.86, "\\min": 1.67, "\\arg": 1.39, "\\ln": 0.83,
        "\\arctan": 2.78, "\\arcsin": 2.56, "\\arccos": 2.67, "\\sinh": 1.78, "\\cosh": 1.89, "\\tanh": 2.0, "\\det": 1.39, "\\lim": 1.39,
        "\\operatorname": 0.0}
# Widths of the letters of a mathematical italic, in em, rounded: capitals are wide, i, j, l and t narrow.
LOWER = dict(zip("abcdefghijklmnopqrstuvwxyz", (0.53, 0.43, 0.43, 0.52, 0.47, 0.49, 0.48, 0.58, 0.35, 0.41, 0.52, 0.3, 0.88, 0.6, 0.49, 0.5, 0.45, 0.45,
                                                0.47, 0.36, 0.57, 0.49, 0.72, 0.57, 0.49, 0.47)))
UPPER = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", (0.75, 0.76, 0.72, 0.83, 0.74, 0.64, 0.79, 0.83, 0.44, 0.56, 0.85, 0.68, 0.97, 0.8, 0.76, 0.64, 0.79, 0.76,
                                                0.61, 0.58, 0.68, 0.58, 0.94, 0.83, 0.58, 0.68)))
MARK = {"(": 0.39, ")": 0.39, "[": 0.28, "]": 0.28, "|": 0.28, "/": 0.5, ".": 0.28, ",": 0.45, ":": 0.56, ";": 0.45, "!": 0.28, "'": 0.28}


def group(tex: str, at: int) -> tuple[str, int]:
    """The argument that begins at `at`: what stands in braces, one command, or one character; and where it ends."""
    while at < len(tex) and tex[at] in " \t\n":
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


def upright(text: str, scale: float) -> float:
    """Width of upright text inside a formula: the name of a function, a unit, words of `\\text`."""
    return sum(0.33 if c == " " else 0.28 if c in "ilj.,:;'!" else 0.39 if c in "frt()-" else 0.83 if c in "mwMW" else 0.7 if c.isupper() else 0.5
               for c in text) * scale


def rows_of(body: str) -> list[list[str]]:
    """The rows of a matrix or of `cases`, each as its cells: split at `\\\\` and `&` outside braces."""
    rows, cells, depth, last, at = [], [], 0, 0, 0
    while at < len(body):
        if body[at] == "{":
            depth += 1
        elif body[at] == "}":
            depth -= 1
        elif depth == 0 and body.startswith("\\\\", at):
            rows.append(cells + [body[last:at]])
            cells, last, at = [], at + 2, at + 1
        elif depth == 0 and body[at] == "&":
            cells.append(body[last:at])
            last = at + 1
        at += 1
    rows.append(cells + [body[last:]])
    return [row for row in rows if any(cell.strip() for cell in row)]


def width(tex: str, display: bool = False, scale: float = 1.0) -> float:
    """Width in em of a formula as a renderer sets it on one line, estimated from its source.

    `display` says that the formula stands alone: a fraction then keeps the size of the text, where a fraction inside a
    sentence is set smaller, and the limits of a sum stand under and over it.
    """
    total, at, operand = 0.0, 0, False       # `operand`: something stands before, so that a sign is a binary one
    while at < len(tex):
        c = tex[at]
        if c == "\\":
            name = re.match(r"\\([a-zA-Z]+|.)", tex[at:]).group(0)
            at += len(name)
            if name in ("\\frac", "\\dfrac", "\\tfrac"):
                above, at = group(tex, at)
                below, at = group(tex, at)
                inner = scale if name == "\\dfrac" or (display and name == "\\frac") else 0.7 * scale
                total += max(width(above, False, inner), width(below, False, inner)) + 0.24 * scale
                operand = True
            elif name in ("\\text", "\\mathrm", "\\operatorname", "\\textrm", "\\mathbf", "\\mathit"):
                inner, at = group(tex, at)
                if name in ("\\text", "\\textrm", "\\operatorname"):
                    total += upright(inner, scale)
                elif name == "\\mathbf" and inner.strip().isalnum():
                    total += 1.15 * upright(inner.strip(), scale) + 0.1 * scale * sum(c.isupper() for c in inner)   # bold letters are wide
                else:
                    total += width(inner, display, scale)
                operand = True
            elif name in WRAPPER:
                inner, at = group(tex, at)
                total += width(inner, display, scale) + {"\\sqrt": 0.85, "\\boxed": 0.7}.get(name, 0.0) * scale
                operand = True
            elif name == "\\tag":
                # The number of an equation stands at the right margin of the same line, and the formula is centred, so
                # the line has to hold the number's room on both sides: brackets, digits and the gap before them.
                number, at = group(tex, at)
                total += 2.0 * (1.34 + 0.5 * len(number.strip())) * scale
            elif name == "\\sum":
                limits = 0.0
                while at < len(tex) and tex[at] in "_^":  # in a display formula the limits stand under and over the sign
                    inner, at = group(tex, at + 1)
                    limits = max(limits, width(inner, False, 0.7 * scale)) if display else limits + width(inner, False, 0.7 * scale)
                total += (max(1.44 * scale, limits) if display else 1.06 * scale + limits) + 0.17 * scale
                operand = False
            elif name == "\\int":
                total += (0.94 if display else 0.56) * scale
                operand = False
            elif name == "\\begin":
                kind, at = group(tex, at)
                end = tex.find("\\end{" + kind + "}", at)
                end = len(tex) if end < 0 else end
                rows = rows_of(tex[at:end])
                columns = max(len(row) for row in rows) if rows else 0
                wide = [max((width(row[k], False, scale) if kind != "cases" or k == 0 else width(row[k], False, scale)) for row in rows if k < len(row))
                        for k in range(columns)]
                total += sum(wide) + 1.0 * scale * max(columns - 1, 0) + (0.9 if kind == "cases" else 1.3 if kind in ("pmatrix", "bmatrix") else 0.0) * scale
                at = min(len(tex), end + len("\\end{" + kind + "}"))
                operand = True
            elif name == "\\end":
                _, at = group(tex, at)
            elif name in BINARY:
                total += 1.22 * scale
                operand = False
            elif name in RELATION:
                total += 1.33 * scale
                operand = False
            elif name in SPACE:
                total += SPACE[name] * scale
            elif name == "\\!":
                total -= 0.17 * scale
            elif name in WORD:
                total += (WORD[name] + 0.17) * scale        # a function name, and the thin space after it
                operand = False
            elif name in ("\\lvert", "\\rvert", "\\vert", "\\mid"):
                total += 0.28 * scale
                operand = name == "\\rvert"
            elif name in ("\\angle",):
                total += 0.72 * scale
                operand = False
            elif name in ("\\infty", "\\partial", "\\nabla", "\\circ", "\\prime", "\\ldots", "\\cdots", "\\dots"):
                total += {"\\infty": 1.0, "\\ldots": 1.17, "\\cdots": 1.17, "\\dots": 1.17}.get(name, 0.55) * scale
                operand = True
            elif name not in UNSEEN:
                total += 0.57 * scale                   # a Greek letter or another symbol
                operand = True
        elif c in "_^":
            inner, at = group(tex, at + 1)
            total += width(inner, False, 0.7 * scale)
        elif c == "{":
            inner, at = group(tex, at)
            total += width(inner, display, scale)
            operand = operand or bool(inner.strip())
        else:
            at += 1
            if c in "+-−":
                total += (1.22 if operand else 0.78) * scale      # a sign before its operand has no space round it
                operand = False
            elif c in "=<>":
                total += 1.33 * scale
                operand = False
            elif c in MARK:
                total += MARK[c] * scale
                operand = c in ")]|!'."
            elif "\u4e00" <= c <= "\u9fff":
                total += 1.0 * scale
                operand = True
            elif c not in " \t\n&}":
                total += LOWER.get(c, UPPER.get(c, 0.5)) * scale       # a digit is half an em
                operand = True
    return total


# The lessons of the older forms that are measured too: the first page a reader of their course meets.
OLDER = ("buck-converter", "buck-converter-fundamentals", "three-phase-fundamentals", "solar-pv-fundamentals")
# Formulas that stay wider than the limit because breaking them would harm them: one large fraction, a matrix.
# (file, a piece of the formula's source) -> (its estimated width in em, why it stays).
def _both(lesson: str, piece: str, em: float, why: str) -> dict:
    """The same exception for the English and the Chinese edition of a lesson."""
    return {(f"curriculum/{lesson}{tail}", piece): (em, why) for tail in (".md", ".zh-CN.md")}


EXCEPTIONS: dict[tuple[str, str], tuple[float, str]] = {
    ("curriculum/03-converters/buck-converter.md", r"\boxed{G_{vd}(s)"): (22.0, "a result in a box, which cannot be broken; with its equation number"),
    ("curriculum/03-converters/buck-converter.md", r"\int_0^t\Delta i_{\mathrm{deficit}}"): (15.2, "one integral with its factor, beside its equation number"),
    ("curriculum/03-converters/buck-converter.md", r"K\frac{(1+s/\omega_{z1})"): (17.3, "the compensator as one fraction, beside its equation number"),
    ("curriculum/03-converters/buck-converter.md", r"\frac{K_iT_a}{2}\right)e[k-1]"): (15.3, "the last term of the control law, beside its equation number"),
    ("curriculum/power-electronics/dc-dc-conversion/buck-converter-fundamentals.md", r"\begin{cases}"):
        (22.8, "three cases whose conditions are written in words"),
    **_both("machines-and-drives/dc-and-ac-machines/induction-machine-torque-speed-and-starting", r"R_r'/s}{\omega_s\left[", 17.0,
            "the torque as one large fraction"),
    **_both("machines-and-drives/dc-and-ac-machines/induction-machine-torque-speed-and-starting", r"\rvert^2}{2\,\omega_s\left[R_\text{th} + \sqrt{", 16.5,
            "the largest torque as one large fraction with a root in it"),
    **_both("power-electronics/ac-dc-and-dc-ac/inverter-device-and-dc-link-currents", r"I_{rms}\sqrt{2M\left[", 16.4, "one root over the whole expression"),
    **_both("power-electronics/isolated-and-resonant/llc-gain-curve-fundamentals", r"M = \frac{1}{\sqrt{", 18.3, "one fraction under one root"),
    **_both("power-electronics/losses-and-thermal/thermal-networks-and-heatsink-selection", r"\frac{T_{j,max} - T_a - P", 17.2,
            "one large fraction whose numerator is the whole budget"),
    **_both("renewable-energy/grid-integration-and-systems/rule-based-and-optimal-dispatch", r"\min_{s'} \left[ c_k(s, s')", 14.6,
            "a minimum over one bracket, hardly over the limit; a break would fall inside the bracket"),
    **_both("machines-and-drives/machine-fundamentals/windings-mmf-and-the-rotating-field", r"\sum_{k=0}^{2} \cos(\omega t", 17.0,
            "a product of two cosines under one sum"),
}
# Fifteen formulas as the website sets them at a width of 390 px, in px; the last seven are display formulas.
MEASURED = (
    (r"(0.0588 \times 0.9 + 0.0378 \times 0.504) \times 11.11/100", 395, False),
    (r"V_2 = (y_T V_1 + y_A V_3 + y_B V_4)/(y_T + y_A + y_B)", 392, False),
    (r"V_2 = (230 + 230 a + 207 a^2)/3 = -23 a^2/3", 366, False),
    (r"P_m(\delta_m - \delta_0) = P_{max}(\cos\delta_c - \cos\delta_m)", 328, False),
    (r"0.128 / (2 \times 1.28 + 0.128 + 0.256)", 292, False),
    (r"(v - V)/R_1 + v/R_2 + v/R_\mathrm{L} = 0", 284, False),
    (r"t_d f_{sw}\,(V_{F0}\,2\hat{I}/\pi + (r_F - R_{DS(on)})\,\hat{I}^2/2)", 344, False),
    (r"(0.0588 \times 0.9 + 0.0378 \times 0.504)", 281, False),
    (r"V_1 = Z_1 I_1, \qquad V_2 = Z_2 I_2, \qquad V_0 = Z_0 I_0", 354, True),
    (r"P_r = -s\,P_s, \qquad P = P_s + P_r = (1 - s)\,P_s", 360, True),
    (r"Q = V\,I\sin\varphi, \qquad S = V\,I = \sqrt{P^2 + Q^2}", 350, True),
    (r"v_{MOSFET} = R_{DS(on)}\,i, \qquad v_{IGBT} = V_0 + r\,i", 364, True),
    (r"(a + jb) + (c + jd) = (a + c) + j(b + d)", 333, True),
    (r"y[n] = b_0\,e[n] + b_1\,e[n-1] + b_2\,e[n-2]", 333, True),
    (r"T_j = T_a + P\,(R_{th(j-c)} + R_{th(c-s)} + R_{th(s-a)})", 365, True),
)
EM = 20.74              # px: one em of a formula on the website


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
        self.assertAlmostEqual(width("x"), 0.57)
        self.assertAlmostEqual(width("7"), 0.5)
        self.assertAlmostEqual(width("a + b"), 0.53 + 0.43 + 1.22)
        self.assertAlmostEqual(width("a = b"), 0.53 + 0.43 + 1.33)
        self.assertLess(width("il"), width("x") + 0.2)                                    # narrow letters, and wide ones
        self.assertGreater(width("MW"), 3 * width("x"))
        self.assertLess(width(r"\frac{V_{in}}{1 - D}"), width("V_{in}/(1 - D)"))          # a fraction is as wide as its wider part
        self.assertLess(width("V_{out}"), width("Vout"))                                  # a subscript is smaller
        self.assertAlmostEqual(width(r"\Bigl[x\Bigr]"), width("[x]"))                      # sizing commands add nothing
        self.assertLess(width(r"\sum_{k=0}^{2} x", display=True), width(r"\sum_{k=0}^{2} x"))   # limits stack in a display formula
        self.assertGreater(width(r"a, \qquad b"), width("a") + width("b") + 2.0)
        self.assertGreater(width("(0.0588 \\times 0.9 + 0.0378 \\times 0.504) \\times 11.11/100"), LINE_LIMIT)

    def test_the_estimate_lies_within_seven_per_cent_of_the_renderer(self):
        self.assertEqual(len(MEASURED), 15)
        for tex, px, display in MEASURED:
            self.assertAlmostEqual(width(tex, display) * EM / px, 1.0, delta=0.07, msg=tex)
        # The limits stand under the renderer's lines by more than the estimate lies under the renderer.
        low = min(width(tex, display) * EM / px for tex, px, display in MEASURED)
        self.assertLessEqual(LINE_LIMIT, low * 311 / EM)
        self.assertLessEqual(STEP_LIMIT, low * 271 / EM)

    def test_formulas_are_found_inside_sentences_and_between_lines(self):
        text = "A step with $$a = b$$ and $$c$$.\n\n$$\nx = y\n$$\n\n$$\np\n= q\n$$\n"
        self.assertEqual(list(formulas(text)), [(1, "sentence", "a = b"), (1, "sentence", "c"), (3, "display", "x = y"), (7, "display", "p\n= q")])
        steps = "1. A numbered step with $$a$$.\n- An item with $$b$$.\n* Another with $$c$$.\n| a cell | $$d$$ |\nA sentence with $$e$$.\n"
        self.assertEqual(list(formulas(steps)), [(1, "step", "a"), (2, "step", "b"), (3, "step", "c"), (4, "step", "d"), (5, "sentence", "e")])
        self.assertEqual((limit("display"), limit("sentence"), limit("step")), (LINE_LIMIT, LINE_LIMIT, STEP_LIMIT))
        wide = "$$\n" + " + ".join("x_{%d}" % k for k in range(12)) + "\n$$\n"
        self.assertEqual([line for line, _, _ in too_wide(wide)], [1])
        self.assertEqual(too_wide("Short: $$a = b$$.\n"), [])
        between = " + ".join("x_{%d}" % k for k in range(7))             # wider than a step's line, narrower than a sentence's
        self.assertTrue(STEP_LIMIT < width(between) < LINE_LIMIT)
        self.assertEqual(too_wide("In a sentence $$" + between + "$$ it fits.\n"), [])
        self.assertEqual([line for line, _, _ in too_wide("1. In a step $$" + between + "$$ it does not.\n")], [1])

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
