"""SVG drawing helpers for lesson figures in the AIPE figure style (standard library only).

Every figure is drawn once, on a canvas 440 units wide, and emitted twice:

    <name>.svg          wide, shown 720 px wide on a desktop page
    <name>.narrow.svg   narrow, shown about 290 px wide in the lesson column of a 390 px phone

The geometry is the same; text size and line weight are set per edition so that text is
between 11 and 15 px and lines about 2 px at the width the edition is shown at. Titles, notes
and legend rows are wrapped for the edition, so the two files differ in height.

Style (the AIPE figure style, light only): ink #241c10, secondary ink #6b6355, hairlines
rgba(36,28,16,.09), zero line rgba(36,28,16,.30); series colours in fixed order blue #1f6f9c,
orange #c8641e, green #2e9463, violet #8a5fb5 - phase a is always blue, b orange, c green;
text never wears a series colour; one accent (#fdf3cd with #f5d54a edge) for the element a
figure is about; no frame and no background (the page supplies the card); no script, no
external file; a <title> and a <desc> for readers who cannot see the image.
"""
from __future__ import annotations

import math
import re
from xml.sax.saxutils import escape

WIDTH = 440.0
FONT = "Inter, system-ui, -apple-system, 'Segoe UI', Roboto, 'Noto Sans', 'PingFang SC', 'Microsoft YaHei', 'Noto Sans CJK SC', sans-serif"
# Sizes in CSS pixels at the width the edition is shown at.
EDITIONS = {
    "wide": {"display": 720.0, "text": 13.0, "small": 12.0, "title": 15.0, "line": 2.0, "mid": 1.5, "thin": 1.0},
    "narrow": {"display": 290.0, "text": 11.0, "small": 11.0, "title": 13.0, "line": 1.7, "mid": 1.3, "thin": 1.0},
}
EDITION = "wide"


def set_edition(name: str) -> None:
    global EDITION
    if name not in EDITIONS:
        raise ValueError(f"unknown edition {name!r}")
    EDITION = name


def units(pixels: float) -> float:
    """Canvas units that appear as the given number of pixels in the current edition."""
    return pixels * WIDTH / EDITIONS[EDITION]["display"]


def size(kind: str) -> float:
    return units(EDITIONS[EDITION][kind])


def n(value: float) -> str:
    """Coordinates with two decimals at most, without trailing zeros (deterministic output)."""
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def sym(base: str, sub: str = "", after: str = "") -> str:
    """A symbol in italic with an upright subscript, as text content (already escaped)."""
    head = f'<tspan font-style="italic">{escape(base)}</tspan>'
    if not sub:
        return head + escape(after)
    return f'{head}<tspan dy="0.28em" font-size="76%">{escape(sub)}</tspan><tspan dy="-0.21em">{escape(after) or "&#8203;"}</tspan>'


def plain_length(markup: str) -> str:
    """Text of a label without its tspan markup, for width estimates."""
    out, depth = [], 0
    for ch in markup:
        if ch == "<":
            depth += 1
        elif ch == ">":
            depth -= 1
        elif depth == 0:
            out.append(ch)
    return "".join(out).replace("&#8203;", "")


def text_width(content: str, kind: str = "text") -> float:
    """Estimated width in canvas units (Latin about 0.56 em, CJK 1 em)."""
    em = size(kind)
    return sum(1.0 if ord(ch) > 0x2E7F else 0.56 for ch in plain_length(content)) * em


NO_LINE_START = set("\uff0c\u3002\uff1b\uff1a\u3001\uff01\uff1f\uff09\u300b\u201d\u2019\uff05%")
NUMBER = re.compile(r"^[\d.,\u2212+\u00d7/-]*\d$")
UNIT = re.compile(r"^[A-Za-z\u00b0\u03bc\u03a9%][A-Za-z\u00b0\u03bc\u03a9/%\u00b2]{0,4}[.,;:)]?$")


def keep_together(tokens: list[str]) -> list[str]:
    """Join what must not be parted by a line break: a number and its unit, and a mark that may not begin a line."""
    out: list[str] = []
    for token in tokens:
        if out and token[0] in NO_LINE_START:
            out[-1] += token
        elif len(out) >= 2 and out[-1] == " " and NUMBER.match(out[-2].lstrip("(\uff08")) and UNIT.match(token):
            out[-2:] = [out[-2] + " " + token]
        else:
            out.append(token)
    return out


def wrap(content: str, kind: str, width: float) -> list[str]:
    """Break plain text into lines no wider than width; Chinese breaks between characters."""
    tokens, word = [], ""
    for ch in content:
        if ord(ch) > 0x2E7F:
            if word:
                tokens.append(word)
                word = ""
            tokens.append(ch)
        elif ch == " ":
            if word:
                tokens.append(word)
                word = ""
            tokens.append(" ")
        else:
            word += ch
    if word:
        tokens.append(word)
    tokens = keep_together(tokens)
    lines, line = [], ""
    for token in tokens:
        if line and text_width((line + token).rstrip(), kind) > width:
            lines.append(line.rstrip())
            line = "" if token == " " else token
        else:
            line += token
    if line.strip():
        lines.append(line.rstrip())
    return lines or [""]


def style() -> str:
    e = EDITIONS[EDITION]
    return (
        ".ink{stroke:#241c10}.inkf{fill:#241c10}.sec{stroke:#6b6355}.secf{fill:#6b6355}"
        ".grid{stroke:rgba(36,28,16,.09)}.zero{stroke:rgba(36,28,16,.30)}"
        ".s1{stroke:#1f6f9c}.s1f{fill:#1f6f9c}.s2{stroke:#c8641e}.s2f{fill:#c8641e}"
        ".s3{stroke:#2e9463}.s3f{fill:#2e9463}.s4{stroke:#8a5fb5}.s4f{fill:#8a5fb5}"
        ".t1{fill:rgba(31,111,156,.10)}.t2{fill:rgba(200,100,30,.10)}"
        ".neutral{fill:#faf8f3;stroke:rgba(36,28,16,.14)}.accent{fill:#fdf3cd;stroke:#f5d54a}.white{fill:#ffffff}"
        f"text{{font-family:{FONT};font-size:{n(size('text'))}px;fill:#241c10;stroke:none}}"
        f"text.secf{{fill:#6b6355}}.t{{font-size:{n(size('title'))}px;font-weight:600}}.s{{font-size:{n(size('small'))}px}}"
        ".num{font-variant-numeric:tabular-nums}"
        f"line,polyline,path,circle,.o{{fill:none;stroke-width:{n(units(e['mid']))};stroke-linecap:round;stroke-linejoin:round}}"
        f".f{{stroke-width:{n(units(e['mid']))}}}.thin{{stroke-width:{n(units(e['thin']))}}}.thick{{stroke-width:{n(units(e['line']))}}}"
        f".dash{{stroke-dasharray:{n(units(6))} {n(units(4))}}}.dot{{stroke-dasharray:{n(units(1.5))} {n(units(4))}}}"
    )


class Figure:
    """Fixed drawing area of the given height; title above and notes or legends below flow with the edition."""

    def __init__(self, height: float, title: str, subtitle: str, desc: str, fixed: bool = False):
        self.height, self.title, self.subtitle, self.desc = height, title, subtitle, desc
        # A frame of an interactive figure keeps the declared height, so that every frame has the same canvas.
        self.fixed = fixed
        # A drawing whose extent is decided by a layout (a block diagram that runs top to bottom on a phone) may be
        # taller than the declared height: the kit that draws it sets this.
        self.grows = False
        self.items: list[str] = []
        self.below: list[str] = []
        self.cursor = 0.0  # height used below the drawing area
        self.bottom = 0.0  # lowest point drawn so far: the drawing area is fitted to its content
        self.first = None  # highest point drawn so far

    def see(self, *ys: float) -> None:
        self.bottom = max(self.bottom, *ys)
        self.first = min(ys) if self.first is None else min(self.first, *ys)

    # ---- primitives (coordinates in the drawing area)
    def add(self, markup: str) -> None:
        self.items.append(markup)

    def line(self, x1, y1, x2, y2, cls="ink"):
        self.see(y1, y2)
        self.add(f'<line x1="{n(x1)}" y1="{n(y1)}" x2="{n(x2)}" y2="{n(y2)}" class="{cls}"/>')

    def polyline(self, points, cls="ink"):
        self.see(*(y for _, y in points))
        self.add(f'<polyline points="{" ".join(f"{n(x)},{n(y)}" for x, y in points)}" class="{cls}"/>')

    def polygon(self, points, cls="neutral f"):
        self.see(*(y for _, y in points))
        self.add(f'<polygon points="{" ".join(f"{n(x)},{n(y)}" for x, y in points)}" class="{cls}"/>')

    def rect(self, x, y, w, h, cls="neutral f", rx=0.0):
        self.see(y + h, y)
        self.add(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(rx)}" class="{cls}"/>')

    def fill_rect(self, x, y, w, h, cls="t1", rx=0.0):
        self.see(y + h, y)
        self.add(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(rx)}" class="{cls}" style="stroke:none"/>')

    def circle(self, x, y, r, cls="ink"):
        self.see(y + r, y - r)
        self.add(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" class="{cls}"/>')

    def disc(self, x, y, r, cls="t1"):
        self.see(y + r, y - r)
        self.add(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" class="{cls}" style="stroke:none"/>')

    def dot(self, x, y, cls="inkf", r=None):
        """An end or marker dot with a white ring."""
        r = units(4.0) if r is None else r
        self.add(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" class="{cls}" style="stroke:#ffffff;stroke-width:{n(units(2))}"/>')

    def node(self, x, y, cls="inkf", r=None):
        """A small junction dot without ring."""
        r = units(2.6) if r is None else r
        self.add(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" class="{cls}" style="stroke:none"/>')

    def text(self, x, y, content, cls="", anchor="start", raw=False):
        self.see(y + size("text") * 0.35, y - size("text") * 0.9)
        body = content if raw else escape(content)
        self.add(f'<text x="{n(x)}" y="{n(y)}" class="{cls}" text-anchor="{anchor}">{body}</text>')

    def arrow(self, x1, y1, x2, y2, cls="ink", fill="inkf", head=None):
        """A line with a filled arrow head at (x2, y2)."""
        head = units(7.0) if head is None else head
        angle = math.atan2(y2 - y1, x2 - x1)
        bx, by = x2 - head * math.cos(angle), y2 - head * math.sin(angle)
        self.line(x1, y1, bx, by, cls)
        left = (bx + 0.42 * head * math.sin(angle), by - 0.42 * head * math.cos(angle))
        right = (bx - 0.42 * head * math.sin(angle), by + 0.42 * head * math.cos(angle))
        self.add(f'<polygon points="{n(x2)},{n(y2)} {n(left[0])},{n(left[1])} {n(right[0])},{n(right[1])}" class="{fill}" style="stroke:none"/>')

    # ---- flowing parts below the drawing area
    def legend(self, entries, gap: float = 14.0) -> None:
        """Entries (kind, class, markup): kind 'line', 'dash', 'dot' or 'box'. Wrapped to the canvas width."""
        line_height = size("small") * 1.55
        x, y = 6.0, self.cursor + line_height
        for kind, cls, markup in entries:
            swatch = units(22.0) if kind in ("line", "dash") else size("small") * 0.9
            width = swatch + units(6) + text_width(markup, "small")
            if x > 6.0 and x + width > WIDTH - 4.0:
                x, y = 6.0, y + line_height
            mid = y - size("small") * 0.32
            if kind == "box":
                side = size("small") * 0.9
                self.below.append(f'<rect x="{n(x)}" y="{n(mid - side / 2)}" width="{n(side)}" height="{n(side)}" rx="{n(units(2))}" class="{cls} f"/>')
            elif kind == "dot":
                self.below.append(f'<circle cx="{n(x + swatch / 2)}" cy="{n(mid)}" r="{n(units(4))}" class="{cls}" style="stroke:none"/>')
            else:
                self.below.append(f'<line x1="{n(x)}" y1="{n(mid)}" x2="{n(x + swatch)}" y2="{n(mid)}" class="{cls}{" dash" if kind == "dash" else ""} thick"/>')
            room = WIDTH - 4.0 - (x + swatch + units(6))
            if text_width(markup, "small") > room and "<" not in markup:  # one entry wider than the canvas: wrap it
                for k, line in enumerate(wrap(markup, "small", room)):
                    if k:
                        y += line_height
                    self.below.append(f'<text x="{n(x + swatch + units(6))}" y="{n(y)}" class="s">{escape(line)}</text>')
                x = WIDTH
                continue
            self.below.append(f'<text x="{n(x + swatch + units(6))}" y="{n(y)}" class="s">{markup}</text>')
            x += width + gap
        self.cursor = y + size("small") * 0.4

    def note(self, content: str) -> None:
        """A line of secondary text, wrapped."""
        line_height = size("small") * 1.45
        for line in wrap(content, "small", WIDTH - 12.0):
            self.cursor += line_height
            self.below.append(f'<text x="6" y="{n(self.cursor)}" class="s secf">{escape(line)}</text>')
        self.cursor += size("small") * 0.25

    def render(self) -> str:
        head, y = [], 0.0
        for line in wrap(self.title, "title", WIDTH - 12.0):
            y += size("title") * 1.3
            head.append(f'<text x="6" y="{n(y)}" class="t">{escape(line)}</text>')
        for line in wrap(self.subtitle, "small", WIDTH - 12.0) if self.subtitle else []:
            y += size("small") * 1.45
            head.append(f'<text x="6" y="{n(y)}" class="s secf">{escape(line)}</text>')
        top = y + size("small") * 0.9
        # The declared height is an upper bound used while drawing; the canvas is fitted to what was drawn.
        lift = 0.0 if self.fixed else max((self.first or 0.0) - units(4), 0.0)
        fitted = self.bottom + units(6) if self.grows else min(self.height, self.bottom + units(6))
        drawn = self.height if self.fixed else (fitted if self.bottom else self.height) - lift
        total = top + drawn + self.cursor + units(6)
        shown_w = EDITIONS[EDITION]["display"]
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n(WIDTH)} {n(total)}" width="{n(shown_w)}" '
            f'height="{n(total * shown_w / WIDTH)}" role="img" aria-labelledby="figure-title figure-desc">\n'
            f'<title id="figure-title">{escape(self.title)}</title>\n<desc id="figure-desc">{escape(self.desc)}</desc>\n'
            f'<style>{style()}</style>\n' + "\n".join(head) + "\n"
            f'<g transform="translate(0 {n(top - lift)})">\n' + "\n".join(self.items) + "\n</g>\n"
            f'<g transform="translate(0 {n(top + drawn)})">\n' + "\n".join(self.below) + "\n</g>\n</svg>\n"
        )


class Plot:
    """A rectangular plotting area inside the drawing area of a figure."""

    def __init__(self, fig: Figure, x: float, y: float, w: float, h: float, xr: tuple[float, float], yr: tuple[float, float]):
        # In the narrow edition the text is larger against the canvas: a plot that carries tick labels at its left
        # (one drawn at least 30 units in) gets room for five characters there, at the cost of its own width.
        room = 58.0
        if EDITION == "narrow" and 30.0 <= x < room:
            x, w = room, w - (room - x)
        self.fig, self.x, self.y, self.w, self.h, self.xr, self.yr = fig, x, y, w, h, xr, yr
        fig.see(y + h, y - size("small") * 0.6)

    def px(self, value: float) -> float:
        return self.x + self.w * (value - self.xr[0]) / (self.xr[1] - self.xr[0])

    def py(self, value: float) -> float:
        return self.y + self.h * (1.0 - (value - self.yr[0]) / (self.yr[1] - self.yr[0]))

    def grid(self, values, labels=None, zero: bool = True):
        """Horizontal hairlines with tick labels at the left; the zero line slightly stronger."""
        for k, value in enumerate(values):
            self.fig.line(self.x, self.py(value), self.x + self.w, self.py(value), "grid thin")
            label = None if labels is None else labels[k]
            if label:
                if text_width(label, "small") + units(6) <= self.x:
                    self.fig.text(self.x - units(6), self.py(value) + size("small") * 0.35, label, "s secf num", "end")
                else:  # no room in the margin (narrow edition): the label sits on its line, inside the plot
                    self.fig.text(self.x + units(1), self.py(value) - units(3), label, "s secf num")
        if zero and self.yr[0] <= 0.0 <= self.yr[1]:
            self.fig.line(self.x, self.py(0.0), self.x + self.w, self.py(0.0), "zero thin")

    def xticks(self, values, labels):
        base = self.y + self.h
        for value, label in zip(values, labels):
            x = self.px(value)
            # A label at the right edge of the canvas is anchored at its end so that it is not cut off.
            clipped = x + text_width(label, "small") / 2 > WIDTH - 2
            self.fig.text(min(x + size("small") * 0.6, WIDTH - 2) if clipped else x, base + size("small") * 1.25, label, "s secf num", "end" if clipped else "middle", raw=True)

    def xaxis(self):
        self.fig.line(self.x, self.y + self.h, self.x + self.w, self.y + self.h, "zero thin")

    def curve(self, points, cls="s1 thick"):
        self.fig.polyline([(self.px(a), self.py(b)) for a, b in points], cls)

    def steps(self, points, cls="s1"):
        """Piecewise-constant signal given as (x, value) meaning 'value from x on'."""
        out = []
        for (x0, y0), (x1, _) in zip(points, points[1:]):
            out += [(self.px(x0), self.py(y0)), (self.px(x1), self.py(y0))]
        self.fig.polyline(out, cls)

    def area(self, points, cls="t1", base: float = 0.0):
        path = [(self.px(points[0][0]), self.py(base))] + [(self.px(a), self.py(b)) for a, b in points] + [(self.px(points[-1][0]), self.py(base))]
        self.fig.add(f'<polygon points="{" ".join(f"{n(x)},{n(y)}" for x, y in path)}" class="{cls}" style="stroke:none"/>')

    def band(self, x0, x1, cls="accent"):
        self.fig.add(f'<rect x="{n(self.px(x0))}" y="{n(self.y)}" width="{n(self.px(x1) - self.px(x0))}" height="{n(self.h)}" class="{cls}" style="stroke:none"/>')

    def reference(self, value, label=None, above: bool = True):
        """A dashed reference line in secondary ink, named at its left end."""
        self.fig.line(self.x, self.py(value), self.x + self.w, self.py(value), "sec dash")
        if label:
            dy = -size("small") * 0.45 if above else size("small") * 1.1
            self.fig.text(self.x + units(4), self.py(value) + dy, label, "s secf", raw=True)

    def bar(self, x_value, height_value, width, cls="s1f"):
        top, base = self.py(height_value), self.py(0.0)
        self.fig.add(f'<rect x="{n(self.px(x_value) - width / 2)}" y="{n(top)}" width="{n(width)}" height="{n(max(base - top, 0.4))}" class="{cls}" style="stroke:none"/>')

    def end(self, y_value, markup, dy: float = 0.0, cls="s", dot: str | None = None):
        """Name a line at its right end; with ``dot`` (a fill class) the end carries a ringed dot."""
        if dot:
            self.fig.dot(self.x + self.w, self.py(y_value), dot)
        self.fig.text(self.x + self.w + units(8), self.py(y_value) + size("small") * 0.35 + dy, markup, cls, raw=True)

    def label(self, x_value, y_value, markup, anchor="start", dx=0.0, dy=0.0, cls="s"):
        self.fig.text(self.px(x_value) + dx, self.py(y_value) + dy, markup, cls, anchor, raw=True)

    def marker(self, x_value, y_value, cls="inkf"):
        self.fig.dot(self.px(x_value), self.py(y_value), cls)
