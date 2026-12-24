"""Small SVG drawing helpers for the lesson figures (standard library only).

Every figure is a self-contained vector image: its own card background, no script, no external
font or file, colours for light and dark set by a style block inside the image, a <title> and a
<desc> for readers who cannot see it. Figures are laid out on a canvas 440 units wide with text of
11.5 units or more and shown 600 px wide, so that labels match the body text on a wide screen and
stay readable when the page scales the image down to a phone.
"""
from __future__ import annotations

from xml.sax.saxutils import escape

WIDTH = 440          # drawing units: the viewBox every figure is laid out in
DISPLAY_WIDTH = 600  # intrinsic width in CSS pixels on a wide screen; pages scale it down on a phone
FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, 'Noto Sans', 'PingFang SC', 'Microsoft YaHei', 'Noto Sans CJK SC', sans-serif"
STYLE = """
.bg{fill:#ffffff;stroke:#d0d7de}
.ink{stroke:#1f2328}.inkf{fill:#1f2328}
.mute{stroke:#6e7781}.mutef{fill:#6e7781}
.grid{stroke:#d8dee4}
.a{stroke:#c2410c}.af{fill:#c2410c}
.b{stroke:#0f766e}.bf{fill:#0f766e}
.c{stroke:#6d28d9}.cf{fill:#6d28d9}
.hl{stroke:#1d4ed8}.hlf{fill:#1d4ed8}
.soft{fill:#eaeef2}.softa{fill:#fde8d8}.softb{fill:#d5f0ec}.softh{fill:#dbe7ff}
text{font-family:FONT;font-size:12.5px;stroke:none}
.t{font-size:13.5px;font-weight:600}.s{font-size:11.5px}
line,polyline,path,circle,.o{fill:none;stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}
.o2{stroke-width:1.2}
.thin{stroke-width:1}.thick{stroke-width:2.2}.dash{stroke-dasharray:5 4}.dot{stroke-dasharray:1.5 3.5}
@media (prefers-color-scheme: dark){
.bg{fill:#161b22;stroke:#3d444d}
.ink{stroke:#e6edf3}.inkf{fill:#e6edf3}
.mute{stroke:#9198a1}.mutef{fill:#9198a1}
.grid{stroke:#30363d}
.a{stroke:#fb923c}.af{fill:#fb923c}
.b{stroke:#2dd4bf}.bf{fill:#2dd4bf}
.c{stroke:#a78bfa}.cf{fill:#a78bfa}
.hl{stroke:#79b8ff}.hlf{fill:#79b8ff}
.soft{fill:#262c36}.softa{fill:#4a2a16}.softb{fill:#123b37}.softh{fill:#1b2f55}
}
""".replace("FONT", FONT)


def n(value: float) -> str:
    """Coordinates with two decimals at most, without trailing zeros (deterministic output)."""
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def sym(base: str, sub: str = "", after: str = "") -> str:
    """A symbol with a subscript, as text content (already escaped)."""
    if not sub:
        return escape(base) + escape(after)
    return f'{escape(base)}<tspan dy="3.5" font-size="9.5">{escape(sub)}</tspan><tspan dy="-3.5">{escape(after) or "&#8203;"}</tspan>'


class Figure:
    def __init__(self, height: float, title: str, desc: str, width: float = WIDTH):
        self.width, self.height, self.title, self.desc = width, height, title, desc
        self.items: list[str] = []

    # ---- primitives
    def add(self, markup: str) -> None:
        self.items.append(markup)

    def line(self, x1, y1, x2, y2, cls="ink"):
        self.add(f'<line x1="{n(x1)}" y1="{n(y1)}" x2="{n(x2)}" y2="{n(y2)}" class="{cls}"/>')

    def polyline(self, points, cls="ink"):
        self.add(f'<polyline points="{" ".join(f"{n(x)},{n(y)}" for x, y in points)}" class="{cls}"/>')

    def polygon(self, points, cls="soft"):
        self.add(f'<polygon points="{" ".join(f"{n(x)},{n(y)}" for x, y in points)}" class="{cls}"/>')

    def rect(self, x, y, w, h, cls="soft", rx=0):
        self.add(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(rx)}" class="{cls}"/>')

    def circle(self, x, y, r, cls="ink"):
        self.add(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" class="{cls}"/>')

    def dot(self, x, y, cls="inkf", r=2.6):
        self.add(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" class="{cls}" style="stroke:none"/>')

    def text(self, x, y, content, cls="inkf", anchor="start", raw=False):
        body = content if raw else escape(content)
        self.add(f'<text x="{n(x)}" y="{n(y)}" class="{cls}" text-anchor="{anchor}">{body}</text>')

    def arrow(self, x1, y1, x2, y2, cls="ink", fill="inkf", size=6.0):
        """A line with a filled arrow head at (x2, y2)."""
        import math
        angle = math.atan2(y2 - y1, x2 - x1)
        bx, by = x2 - size * math.cos(angle), y2 - size * math.sin(angle)
        self.line(x1, y1, bx, by, cls)
        left = (bx + 0.45 * size * math.sin(angle), by - 0.45 * size * math.cos(angle))
        right = (bx - 0.45 * size * math.sin(angle), by + 0.45 * size * math.cos(angle))
        self.add(f'<polygon points="{n(x2)},{n(y2)} {n(left[0])},{n(left[1])} {n(right[0])},{n(right[1])}" class="{fill}" style="stroke:none"/>')

    def heading(self, content: str, y: float = 22.0):
        self.text(14, y, content, "inkf t")

    def render(self) -> str:
        w, h = n(self.width), n(self.height)
        shown_w, shown_h = n(DISPLAY_WIDTH), n(self.height * DISPLAY_WIDTH / self.width)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{shown_w}" height="{shown_h}" role="img" '
            f'aria-labelledby="figure-title figure-desc">\n'
            f'<title id="figure-title">{escape(self.title)}</title>\n<desc id="figure-desc">{escape(self.desc)}</desc>\n'
            f'<style>{STYLE}</style>\n'
            f'<rect x="0.5" y="0.5" width="{n(self.width - 1)}" height="{n(self.height - 1)}" rx="8" class="bg"/>\n'
            + "\n".join(self.items) + "\n</svg>\n"
        )


class Plot:
    """A rectangular plotting area inside a figure."""

    def __init__(self, fig: Figure, x: float, y: float, w: float, h: float, xr: tuple[float, float], yr: tuple[float, float]):
        self.fig, self.x, self.y, self.w, self.h, self.xr, self.yr = fig, x, y, w, h, xr, yr

    def px(self, value: float) -> float:
        return self.x + self.w * (value - self.xr[0]) / (self.xr[1] - self.xr[0])

    def py(self, value: float) -> float:
        return self.y + self.h * (1.0 - (value - self.yr[0]) / (self.yr[1] - self.yr[0]))

    def axes(self, zero: bool = True, box: bool = False):
        f = self.fig
        f.line(self.x, self.y, self.x, self.y + self.h, "mute thin")
        if box:
            f.line(self.x, self.y + self.h, self.x + self.w, self.y + self.h, "mute thin")
        if zero and self.yr[0] <= 0.0 <= self.yr[1]:
            f.line(self.x, self.py(0.0), self.x + self.w, self.py(0.0), "mute thin")

    def hgrid(self, values, labels=None, cls="grid thin"):
        for k, value in enumerate(values):
            self.fig.line(self.x, self.py(value), self.x + self.w, self.py(value), cls)
            if labels is not None and labels[k] is not None:
                self.fig.text(self.x - 5, self.py(value) + 4, labels[k], "mutef s", "end", raw=True)

    def xticks(self, values, labels, y_offset: float = 15.0, tick: bool = True):
        base = self.y + self.h
        for value, label in zip(values, labels):
            if tick:
                self.fig.line(self.px(value), base, self.px(value), base + 3, "mute thin")
            self.fig.text(self.px(value), base + y_offset, label, "mutef s", "middle", raw=True)

    def curve(self, points, cls="ink"):
        self.fig.polyline([(self.px(a), self.py(b)) for a, b in points], cls)

    def steps(self, points, cls="ink"):
        """Piecewise-constant signal given as (x, value) meaning 'value from x on'."""
        out = []
        for (x0, y0), (x1, _) in zip(points, points[1:]):
            out += [(self.px(x0), self.py(y0)), (self.px(x1), self.py(y0))]
        self.fig.polyline(out, cls)

    def area(self, points, cls="soft", base: float = 0.0):
        path = [(self.px(points[0][0]), self.py(base))] + [(self.px(a), self.py(b)) for a, b in points] + [(self.px(points[-1][0]), self.py(base))]
        self.fig.add(f'<polygon points="{" ".join(f"{n(x)},{n(y)}" for x, y in path)}" class="{cls}" style="stroke:none"/>')

    def bar(self, x_value, height_value, width_px=5.0, cls="hlf"):
        top, base = self.py(height_value), self.py(0.0)
        self.fig.add(f'<rect x="{n(self.px(x_value) - width_px / 2)}" y="{n(top)}" width="{n(width_px)}" height="{n(max(base - top, 0.6))}" class="{cls}" style="stroke:none"/>')

    def label(self, x_value, y_value, content, cls="inkf s", anchor="start", dx=0.0, dy=0.0, raw=True):
        self.fig.text(self.px(x_value) + dx, self.py(y_value) + dy, content, cls, anchor, raw=raw)
