"""Phasor diagrams for lesson figures: complex numbers as arrows, scaled to a box, with names that keep clear.

Every phasor diagram of a lesson is drawn through this module, never by hand-placed arrows. A figure script gives
the phasors as complex numbers and says which stands on the tip of which and which angles are marked; the kit finds
the scales and the origin, draws the arrows, places every name and refuses a diagram that breaks a rule.

    pd = PhasorDiagram(fig, 20, 10, 400, 150)
    v = pd.phasor(230, sym("V"), "voltage", cls="s1")              # from the origin
    i = pd.phasor(cmath.rect(10, -0.6435), sym("I"), "current", cls="s2")
    drop = pd.phasor(1j * 4.0 * i.value, "jXI", "voltage", cls="s4", on=v)  # on the tip of V
    e = pd.phasor(v.value + drop.value, sym("E"), "voltage", cls="s3")      # closes the chain
    pd.axis()
    pd.angle(v, e, "\u03b4")
    pd.angle(v, i, "\u03c6")
    pd.draw()

Rules, which hold by construction or are checked:

    plane         the real part to the right, the imaginary part upwards; an angle counts anticlockwise
    scales        phasors of one scale (the voltages) have one length per unit; every other scale (the currents) has
                  its own, at which its longest arrow is `share` times as long as the longest of the first scale.
                  Lengths of different scales are never compared. The frames of an interactive figure give `scales`
                  and `origin`, so that every frame is drawn alike
    chains        a phasor `on` another starts at that one's tip and is of its scale; the sum closes the chain
    arrows        every arrow is long enough to be seen and stays in the box
    angles        an arc between two phasors that start at one point, the short way round, with its name beyond the
                  arc; arcs about one point have different radii
    names         beyond the tip of a phasor that starts at the origin, beside the middle of one that stands on a
                  tip, elsewhere near the arrow when that place is taken; never on an arrow, an arc, the reference
                  axis or another name, never outside the box. A name that finds no place is refused, and the
                  refusal says what is in its way

House style: an arrow in the series colour of its quantity, names in ink, arcs and the axis thin in secondary ink.
See scripts/figure_style.py.
"""
from __future__ import annotations

import cmath
import math

from block_kit import text_width  # by the width of each character: a name must keep clear of what is beside it
from figure_style import Figure, plain_length, size, units


class Phasor:
    """One arrow: a complex number of a scale, from the origin or from the tip of another phasor."""

    def __init__(self, value: complex, label: str | None, scale: str, cls: str, on: "Phasor | None", place: str):
        self.value, self.label, self.scale, self.cls, self.on, self.place = complex(value), label, scale, cls, on, place
        self.tail = on.tip if on else 0j
        self.tip = self.tail + self.value
        self.name = plain_length(label) if label else f"{self.value:g}"


class PhasorDiagram:
    def __init__(self, fig: Figure, x: float, y: float, w: float, h: float, share: float = 0.6,
                 scales: dict[str, float] | None = None, origin: tuple[float, float] | None = None):
        """The box the diagram is fitted to. `share` is the length of the longest arrow of a second scale against
        the longest of the first. `scales` (canvas units for one unit of each scale) and `origin` (a canvas point)
        fix what the kit would otherwise choose."""
        self.fig, self.x, self.y, self.w, self.h, self.share = fig, x, y, w, h, share
        self.scales, self.origin = dict(scales) if scales else None, origin
        self.phasors: list[Phasor] = []
        self.angles: list[dict] = []
        self.reference: dict | None = None
        self.drawn = False

    # ---- what a figure script says
    def phasor(self, value: complex, label: str | None = None, scale: str = "voltage", cls: str = "s1", on: Phasor | None = None,
               place: str | None = None) -> Phasor:
        """An arrow for a complex number. `scale` names the quantity it shares a scale with; `on` is the phasor on
        whose tip it stands; `place` is where its name is looked for first, "tip" or "middle"."""
        if abs(value) == 0.0:
            raise ValueError(f"Phasor diagram: the phasor {plain_length(label or '') or 'without a name'!r} is zero and has no direction")
        if on is not None and on.scale != scale:
            raise ValueError(f"Phasor diagram: {plain_length(label or '')!r} stands on the tip of {on.name!r}, which is drawn to another scale ({on.scale!r}, not {scale!r})")
        if place not in (None, "tip", "middle"):
            raise ValueError(f"Phasor diagram: the name of a phasor is placed at its \"tip\" or beside its \"middle\", not {place!r}")
        phasor = Phasor(value, label, scale, cls, on, place or ("middle" if on else "tip"))
        self.phasors.append(phasor)
        return phasor

    def angle(self, first: Phasor, second: Phasor, label: str | None = None) -> None:
        """An arc from the direction of `first` to that of `second`, the short way round, with its name beside it."""
        self.angles.append({"first": first, "second": second, "label": label, "name": f"angle between {first.name!r} and {second.name!r}"})

    def axis(self, label: str | None = None) -> None:
        """The reference axis: a thin line through the origin along the real direction, named at its right end."""
        self.reference = {"label": label}

    # ---- geometry
    def fit(self) -> None:
        """The scales and the origin, where they were left open: the arrows fill the box less a margin for the names."""
        groups: dict[str, float] = {}
        for phasor in self.phasors:
            groups[phasor.scale] = max(groups.get(phasor.scale, 0.0), abs(phasor.value))
        if self.scales is not None:
            missing = [name for name in groups if name not in self.scales]
            if missing or self.origin is None:
                raise ValueError(f"Phasor diagram: fixed scales come with an origin and name every scale; missing: {', '.join(missing) or 'the origin'}")
            return
        first = next(iter(groups))
        weight = {name: (1.0 if name == first else self.share) / reach for name, reach in groups.items()}
        spots = [0j] + [weight[p.scale] * z for p in self.phasors for z in (p.tail, p.tip)]
        left, right = -min(z.real for z in spots), max(z.real for z in spots)
        up, down = max(z.imag for z in spots), -min(z.imag for z in spots)
        widest = max([text_width(p.label, "text") for p in self.phasors if p.label], default=0.0)
        pad_x, pad_y = min(widest + units(8.0), self.w / 5), min(size("text") * 1.2 + units(8.0), self.h / 5)
        factor = min((self.w - 2 * pad_x) / max(left + right, 1e-9), (self.h - 2 * pad_y) / max(up + down, 1e-9))
        self.scales = {name: factor * value for name, value in weight.items()}
        self.origin = (self.x + self.w / 2 + factor * (left - right) / 2, self.y + self.h / 2 + factor * (up - down) / 2)

    def at(self, phasor: Phasor, z: complex) -> tuple[float, float]:
        """The canvas point of a number of the phasor's scale."""
        return self.origin[0] + self.scales[phasor.scale] * z.real, self.origin[1] - self.scales[phasor.scale] * z.imag

    @staticmethod
    def meets(a: tuple[float, float], b: tuple[float, float], box: tuple[float, float, float, float]) -> bool:
        """Whether the line from a to b touches the box."""
        t0, t1, dx, dy = 0.0, 1.0, b[0] - a[0], b[1] - a[1]
        for p, q in ((-dx, a[0] - box[0]), (dx, box[2] - a[0]), (-dy, a[1] - box[1]), (dy, box[3] - a[1])):
            if abs(p) < 1e-12:
                if q < 0:
                    return False
            elif p < 0:
                t0 = max(t0, q / p)
            else:
                t1 = min(t1, q / p)
        return t0 <= t1

    def blocked(self, box: tuple[float, float, float, float]) -> str | None:
        """What a name in this box would lie on, or None where the place is free."""
        if box[0] < self.x or box[2] > self.x + self.w or box[1] < self.y or box[3] > self.y + self.h:
            return "the edge of the box"
        for name, a, b in self.lines:
            if self.meets(a, b, box):
                return name
        for other, name in self.placed:
            if box[0] < other[2] and other[0] < box[2] and box[1] < other[3] and other[1] < box[3]:
                return name
        return None

    def name_box(self, label: str, kind: str, base: tuple[float, float], direction: tuple[float, float], gap: float) -> tuple[float, float, float, float]:
        """The box of a name set off from a point in a direction, by a gap between the point and the box."""
        half_w, half_h = text_width(label, kind) / 2 + units(2.0), size(kind) * 0.55
        reach = min(half_w / max(abs(direction[0]), 1e-9), half_h / max(abs(direction[1]), 1e-9))
        cx, cy = base[0] + direction[0] * (gap + reach), base[1] + direction[1] * (gap + reach)
        return (cx - half_w, cy - half_h, cx + half_w, cy + half_h)

    def place_name(self, phasor: Phasor) -> tuple[float, float, float, float]:
        tail, tip = self.at(phasor, phasor.tail), self.at(phasor, phasor.tip)
        length = math.hypot(tip[0] - tail[0], tip[1] - tail[1])
        along = ((tip[0] - tail[0]) / length, (tip[1] - tail[1]) / length)
        side = (-along[1], along[0])
        middle = (sum(p[0] for p in self.ends) / len(self.ends), sum(p[1] for p in self.ends) / len(self.ends))
        if (tip[0] - middle[0]) * side[0] + (tip[1] - middle[1]) * side[1] < 0:  # the outer side of the arrow first
            side = (-side[0], -side[1])
        other = (-side[0], -side[1])
        point = lambda part: (tail[0] + (tip[0] - tail[0]) * part, tail[1] + (tip[1] - tail[1]) * part)
        slant = lambda way: ((along[0] + way[0]) / math.sqrt(2.0), (along[1] + way[1]) / math.sqrt(2.0))
        at_tip = [(tip, along), (tip, slant(side)), (tip, slant(other)), (point(0.85), side), (point(0.85), other)]
        beside = [(point(0.5), side), (point(0.5), other), (point(0.7), side), (point(0.7), other), (point(0.3), side), (point(0.3), other)]
        first = None
        for gap in (units(4.0), units(8.0), units(13.0)):
            for base, direction in (at_tip + beside if phasor.place == "tip" else beside + at_tip):
                box = self.name_box(phasor.label, "text", base, direction, gap)
                reason = self.blocked(box)
                first = first or reason
                if reason is None:
                    return box
        raise ValueError(f"Phasor diagram: no free place for the name of {phasor.name!r}; at its {phasor.place} it would lie on {first}. "
                         "Give the diagram more room, or the two another scale")

    # ---- drawing
    def draw(self) -> None:
        """Find the scales, check the rules, place the names and write the diagram into the figure."""
        if self.drawn:
            raise ValueError("Phasor diagram: drawn twice")
        self.drawn = True
        if not self.phasors:
            raise ValueError("Phasor diagram: no phasor")
        self.fit()
        fig, (ox, oy) = self.fig, self.origin
        self.ends = [self.at(p, z) for p in self.phasors for z in (p.tail, p.tip)]
        self.lines: list[tuple[str, tuple[float, float], tuple[float, float]]] = []
        self.placed: list[tuple[tuple[float, float, float, float], str]] = []
        for phasor in self.phasors:
            tail, tip = self.at(phasor, phasor.tail), self.at(phasor, phasor.tip)
            if math.hypot(tip[0] - tail[0], tip[1] - tail[1]) < units(12.0):
                raise ValueError(f"Phasor diagram: the phasor {phasor.name!r} is too short to be seen beside the longest of the scale {phasor.scale!r}; "
                                 "give it a scale of its own or draw it in a second diagram")
            if not all(self.x - 1e-6 <= p[0] <= self.x + self.w + 1e-6 and self.y - 1e-6 <= p[1] <= self.y + self.h + 1e-6 for p in (tail, tip)):
                raise ValueError(f"Phasor diagram: the phasor {phasor.name!r} leaves the box at the scale given for {phasor.scale!r}")
            self.lines.append((f"the arrow of {phasor.name!r}", tail, tip))
        if self.reference is not None:
            start = (min([ox - units(10.0)] + [p[0] for p in self.ends]), oy)
            fig.line(start[0], oy, self.x + self.w, oy, "zero thin")
            self.lines.append(("the reference axis", start, (self.x + self.w, oy)))
        arcs = self.arcs()
        for arc in arcs:
            fig.polyline(arc["points"], "sec thin")
        for phasor in self.phasors:
            tail, tip = self.at(phasor, phasor.tail), self.at(phasor, phasor.tip)
            fig.arrow(tail[0], tail[1], tip[0], tip[1], f"{phasor.cls} thick", f"{phasor.cls.split()[0]}f")
        for phasor in self.phasors:
            if phasor.label:
                box = self.place_name(phasor)
                self.placed.append((box, f"the name of {phasor.name!r}"))
                fig.text((box[0] + box[2]) / 2, (box[1] + box[3]) / 2 + size("text") * 0.35, phasor.label, "", "middle", raw=True)
        for arc in arcs:
            if arc["label"]:
                box = self.place_angle(arc)
                self.placed.append((box, f"the name of the {arc['name']}"))
                fig.text((box[0] + box[2]) / 2, (box[1] + box[3]) / 2 + size("small") * 0.35, arc["label"], "s", "middle", raw=True)
        if self.reference is not None and self.reference["label"]:
            label = self.reference["label"]
            box = (self.x + self.w - text_width(label, "small") - units(2.0), oy + units(3.0), self.x + self.w, oy + units(3.0) + size("small") * 1.1)
            reason = self.blocked(box)
            if reason:
                raise ValueError(f"Phasor diagram: the name of the reference axis would lie on {reason}; give the diagram more room")
            fig.text(box[2], box[3] - size("small") * 0.2, label, "s secf", "end", raw=True)

    def arcs(self) -> list[dict]:
        """The arc of every marked angle: about the point where its two phasors start, each at a radius of its own."""
        out, count = [], {}
        for mark in self.angles:
            first, second = mark["first"], mark["second"]
            centre, other = self.at(first, first.tail), self.at(second, second.tail)
            if math.hypot(centre[0] - other[0], centre[1] - other[1]) > 1e-6:
                raise ValueError(f"Phasor diagram: the {mark['name']} cannot be marked: the two phasors do not start at one point")
            shorter = min(abs(first.value) * self.scales[first.scale], abs(second.value) * self.scales[second.scale])
            rank = count.get(centre, 0)
            count[centre] = rank + 1
            radius = max(units(20.0), 0.34 * shorter) + rank * units(13.0)
            if radius > shorter - units(9.0):
                raise ValueError(f"Phasor diagram: the {mark['name']} cannot be marked: {min((first, second), key=lambda p: abs(p.value) * self.scales[p.scale]).name!r} "
                                 "is too short to hold its arc")
            start = cmath.phase(first.value)
            turn = (cmath.phase(second.value) - start + math.pi) % (2 * math.pi) - math.pi  # the short way round
            steps = max(int(abs(turn) / math.radians(3.0)), 2)
            points = [(centre[0] + radius * math.cos(start + turn * k / steps), centre[1] - radius * math.sin(start + turn * k / steps)) for k in range(steps + 1)]
            self.lines += [(f"the arc of the {mark['name']}", a, b) for a, b in zip(points, points[1:])]
            out.append({**mark, "centre": centre, "radius": radius, "start": start, "turn": turn, "points": points})
        return out

    def place_angle(self, arc: dict) -> tuple[float, float, float, float]:
        """The name of an angle: beyond its arc in the middle of the angle, further out where the arrows stand close,
        then inside the arc."""
        first = None
        for part in (0.5, 0.35, 0.65):
            way = arc["start"] + arc["turn"] * part
            out = (math.cos(way), -math.sin(way))
            for reach, inward in ((units(3.0), False), (units(9.0), False), (units(16.0), False), (units(24.0), False), (-units(3.0), True)):
                base = (arc["centre"][0] + out[0] * (arc["radius"] + reach), arc["centre"][1] + out[1] * (arc["radius"] + reach))
                box = self.name_box(arc["label"], "small", base, (-out[0], -out[1]) if inward else out, 0.0)
                reason = self.blocked(box)
                first = first or reason
                if reason is None:
                    return box
        raise ValueError(f"Phasor diagram: no free place for the name of the {arc['name']}; beside its arc it would lie on {first}. "
                         "Give the diagram more room, or mark the angle between longer phasors")
