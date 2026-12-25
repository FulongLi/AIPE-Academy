"""Lab - Insulation distances: clearance through the air, creepage along the surface.

Purpose
    Two conductors at different potential must keep two distances: the shortest way through the
    air (clearance) and the shortest way along the surface of the insulation (creepage). The lab
    measures both on a model of a board - in cross-section over grooves and ribs, in plan view
    round slots and under the body of an isolator - and checks layouts of the 800 V inverter's
    gate-driver barrier and of its DC-link pads against GIVEN distances.

    The given distances are assumed, taken from no standard, and are deliberately odd values so
    that nobody mistakes them for a standard's entries. The lab does not find the distances
    a product needs: those are read from the applicable safety standard, in full, with a
    qualified reviewer. Nothing here is compliance guidance.

Inputs (SI units)
    --slot-length          overall length of the slot between the DC-link pads in m (default 0.013; 0 = no slot)
    --slot-width           width of that slot in m (default 0.002)
    --pad-gap              spacing of the two DC-link pads in m (default 0.005)
    --link-clearance       given clearance between DC-link plus and minus in m (default 0.0038, assumed)
    --link-creepage        given creepage between DC-link plus and minus in m (default 0.0083, assumed)
    --barrier-clearance    given clearance across the gate-driver barrier in m (default 0.0067, assumed)
    --barrier-creepage     given creepage across the gate-driver barrier in m (default 0.0114, assumed)
    --transient            short overvoltage across the barrier in V (default 2700, assumed)
    --min-counted-width    narrowest groove or slot that counts for creepage in m (default 0.0013, assumed)

Assumptions
    The copper is a set of rectangles on one face of a flat board; a row of pads is one strip.
    A slot is milled through the board and has round ends, as a router leaves them (radius half
    the width): the surface path must go round an end and hugs its arc, the air path crosses the
    slot. The arcs are followed as polygons of 32 chords per half circle, inside the true arc, so
    a path is at most a micrometre shorter than the exact one. A groove or slot narrower than the minimum counted width is bridged. A rib is
    bonded to the board without a gap. An isolator's own pin-to-pin distance caps what the board
    under it can reach. The working voltage is the DC link of the inverter and the repetitive peak
    is the turn-off peak of labs/power-electronics/device_core.py; the transient is assumed.
    Every dimension, every package and every given distance is assumed and describes no product.

Outputs (JSON)
    voltages         working voltage, repetitive peak, assumed transient across the barrier
    given            the assumed distances the layouts are checked against
    field            uniform field at the given clearances against the round figure for air
    cross_sections   plain surface, narrow groove, counted groove, rib: clearance and creepage
    link             DC-link pads: plain, with slots, and creepage against slot length
    barrier          isolator layouts: board distances, package distances, verdict and margin

Validation performed by the script
    Every path is re-measured from its points; no creepage is shorter than its clearance; the
    slot detour found by the shortest-path search equals its closed form (two tangents and an
    arc) within two micrometres; the rib distances equal their closed forms. The script raises if one of these fails.

Limits
    A model geometry, not a measurement and not compliance guidance. One face of the board, no
    board edges walked round, no inner layers, no components other than the isolator, no coating,
    no field calculation (the field figure assumes a uniform field, which sharp edges are not).

Reproduce
    python labs/power-electronics/practice_insulation.py
    python labs/power-electronics/practice_insulation.py --slot-length 0.011
    python labs/power-electronics/practice_insulation.py --slot-width 0.001
"""
from __future__ import annotations

import argparse
import dataclasses
import heapq
import math

import device_core as dev

MODEL = "insulation-distances-v1"
MM = 1e-3
TOL = 1e-9                               # m, geometric tolerance
AIR_FIELD = 3.0e6                        # V/m, round physical figure: uniform field, dry air, sea level

# ---- assumed values: taken from no standard, describing no product
# The given distances and levels are deliberately odd, so that nobody mistakes them for entries of a standard.
MIN_COUNTED_WIDTH = 1.3 * MM             # narrowest groove or slot that counts for creepage
BARRIER_CLEARANCE, BARRIER_CREEPAGE = 6.7 * MM, 11.4 * MM
LINK_CLEARANCE, LINK_CREEPAGE = 3.8 * MM, 8.3 * MM
TRANSIENT = 2700.0                       # V, short overvoltage across the barrier
ARC_CHORDS = 32                          # chords that stand for half a circle at the round end of a slot
SECTION_SPACING = 5.0 * MM               # cross-sections: spacing of the two conductors
BOARD_THICKNESS = 1.6 * MM
GROOVE_NARROW = (0.8 * MM, 1.0 * MM)     # width, depth
GROOVE_COUNTED = (2.0 * MM, 1.0 * MM)
RIB = (1.6 * MM, 3.0 * MM)               # width, height
PAD_GAP, PAD_LENGTH, PAD_WIDTH = 5.0 * MM, 6.0 * MM, 3.0 * MM     # DC-link pads, plan view
SLOT_WIDTH, SLOT_LENGTH = 2.0 * MM, 13.0 * MM                     # overall, round ends included
SLOT_LENGTHS = tuple(k * MM for k in (0.0, 5.0, 7.0, 9.0, 11.0, 13.0, 15.0, 17.0))
NARROW_SLOT_WIDTH = 0.8 * MM
ROW_LENGTH, PAD_REACH = 8.0 * MM, 1.5 * MM                         # isolator footprint: a row of pads as one strip
TRACE_REACH, TRACE_WIDTH = 3.2 * MM, 0.5 * MM                      # the careless trace under the body
ISOLATOR_SLOT = (2.0 * MM, 12.0 * MM)    # width, length

ASSUMED = [
    "given distances of the gate-driver barrier: clearance 6.7 mm, creepage 11.4 mm (assumed, taken from no standard)",
    "given distances between DC-link plus and minus: clearance 3.8 mm, creepage 8.3 mm (assumed, taken from no standard)",
    "narrowest groove or slot that counts for creepage: 1.3 mm (assumed, taken from no standard)",
    "short overvoltage across the barrier: 2700 V (assumed, taken from no standard)",
    "breakdown field of air: 3 kV/mm, a round physical figure for a uniform field at sea level",
    "assumed cross-sections: conductors 5.0 mm apart on a 1.6 mm board; grooves 0.8 mm and 2.0 mm wide, 1.0 mm deep; rib 1.6 mm wide, 3.0 mm high",
    "assumed DC-link pads: 3.0 mm by 6.0 mm, 5.0 mm apart; slot 2.0 mm wide, 13.0 mm long over its round ends; narrow slot 0.8 mm wide",
    "assumed isolator packages (describe no product): narrow with 7.1 mm between its pad rows and 7.6 mm over its body, "
    "wide with 11.9 mm and 12.8 mm; pad rows 8.0 mm long; slot under the body 2.0 mm by 12.0 mm",
    "assumed careless trace under the isolator: 0.5 mm wide, reaching 3.2 mm into the gap",
]


@dataclasses.dataclass(frozen=True)
class Package:
    """An isolator as the layout sees it: the gap between its two pad rows and its own pin-to-pin distances."""
    name: str
    pad_gap: float
    clearance: float
    creepage: float


PACKAGES = {
    "narrow": Package("narrow package", 7.1 * MM, 7.6 * MM, 7.6 * MM),
    "wide": Package("wide package", 11.9 * MM, 12.8 * MM, 12.8 * MM),
}


# ----------------------------------------------------------------------------- plan view: rectangles on one face

@dataclasses.dataclass(frozen=True)
class Rect:
    x0: float
    y0: float
    x1: float
    y1: float

    def __post_init__(self):
        if not (self.x1 > self.x0 and self.y1 > self.y0):
            raise ValueError("a rectangle needs a positive width and a positive height")

    def corners(self) -> list[tuple[float, float]]:
        return [(self.x0, self.y0), (self.x1, self.y0), (self.x1, self.y1), (self.x0, self.y1)]

    def closest(self, p: tuple[float, float]) -> tuple[float, float]:
        return (min(max(p[0], self.x0), self.x1), min(max(p[1], self.y0), self.y1))

    def holds(self, p: tuple[float, float]) -> bool:
        """The point lies strictly inside."""
        return self.x0 + TOL < p[0] < self.x1 - TOL and self.y0 + TOL < p[1] < self.y1 - TOL

    def narrow_side(self) -> float:
        return min(self.x1 - self.x0, self.y1 - self.y0)


    def outline(self) -> list[tuple[float, float]]:
        return self.corners()


@dataclasses.dataclass(frozen=True)
class Slot:
    """A slot milled through the board, given by the rectangle that bounds it. Its ends are round, with half the
    width as radius, as a router leaves them; the outline follows each half circle with ARC_CHORDS chords whose
    ends lie on the arc."""
    box: Rect

    def narrow_side(self) -> float:
        return self.box.narrow_side()

    def holds(self, p: tuple[float, float]) -> bool:
        return inside(p, self.outline())

    def outline(self) -> list[tuple[float, float]]:
        b = self.box
        upright = (b.y1 - b.y0) >= (b.x1 - b.x0)
        r = 0.5 * self.narrow_side()
        long0, long1 = (b.y0, b.y1) if upright else (b.x0, b.x1)
        middle = 0.5 * (b.x0 + b.x1) if upright else 0.5 * (b.y0 + b.y1)
        points = []
        for centre, start in ((long1 - r, 0.0), (long0 + r, math.pi)):          # counter-clockwise for an upright slot
            for k in range(ARC_CHORDS + 1):
                angle = start + math.pi * k / ARC_CHORDS
                across, along = middle + r * math.cos(angle), centre + r * math.sin(angle)
                points.append((across, along) if upright else (along, across))
        if not upright:
            points.reverse()
        return points


def length(points: list[tuple[float, float]]) -> float:
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def edges(outline: list[tuple[float, float]]):
    """The edges of a convex outline given counter-clockwise, each with its outward normal."""
    for a, b in zip(outline, outline[1:] + outline[:1]):
        span = math.dist(a, b)
        if span > 0.0:
            yield a, ((b[1] - a[1]) / span, -(b[0] - a[0]) / span)


def inside(p: tuple[float, float], outline: list[tuple[float, float]]) -> bool:
    """The point lies strictly inside the convex outline."""
    return all(n[0] * (p[0] - a[0]) + n[1] * (p[1] - a[1]) < -TOL for a, n in edges(outline))


def crosses(p: tuple[float, float], q: tuple[float, float], hole) -> bool:
    """The segment from p to q passes through the inside of a hole, a Rect, a Slot or a convex outline given
    counter-clockwise (running along its edge does not count)."""
    outline = hole if isinstance(hole, list) else hole.outline()
    t0, t1 = 0.0, 1.0
    dx, dy = q[0] - p[0], q[1] - p[1]
    for a, n in edges(outline):
        at = n[0] * (p[0] - a[0]) + n[1] * (p[1] - a[1]) + TOL          # negative inside
        rate = n[0] * dx + n[1] * dy
        if abs(rate) < 1e-15:
            if at >= 0.0:
                return False
        elif rate > 0.0:
            t1 = min(t1, -at / rate)
        else:
            t0 = max(t0, -at / rate)
        if t1 - t0 <= 1e-9:
            return False
    return True


def facing_pairs(a: Rect, b: Rect) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Candidates for the shortest straight line between two rectangles: the middle of where they face each other
    first, then every corner of one with the nearest point of the other."""
    pairs = []
    for low, high, axis in ((max(a.y0, b.y0), min(a.y1, b.y1), 1), (max(a.x0, b.x0), min(a.x1, b.x1), 0)):
        if high >= low:
            middle = 0.5 * (low + high)
            p = (0.5 * (a.x0 + a.x1), middle) if axis else (middle, 0.5 * (a.y0 + a.y1))
            pairs.append((a.closest(b.closest(p)), b.closest(a.closest(b.closest(p)))))
    pairs += [(c, b.closest(c)) for c in a.corners()]
    pairs += [(a.closest(c), c) for c in b.corners()]
    return pairs


def air_path(side_a: list[Rect], side_b: list[Rect]) -> tuple[float, list[tuple[float, float]]]:
    """Clearance in plan view: the shortest straight line from the copper of one side to the copper of the other.
    A slot does not stop it: the air path crosses a slot."""
    best = None
    for a in side_a:
        for b in side_b:
            for p, q in facing_pairs(a, b):
                d = math.dist(p, q)
                if best is None or d < best[0] - TOL:
                    best = (d, [p, q])
    return best


def surface_path(side_a: list[Rect], side_b: list[Rect], slots: list, min_width: float = MIN_COUNTED_WIDTH,
                 board: Rect | None = None) -> tuple[float, list[tuple[float, float]]] | None:
    """Creepage in plan view: the shortest path on the board's face from the copper of one side to the copper of the
    other. A slot (a Slot with round ends, or a Rect with square corners) of at least the minimum counted width is
    a hole that the path must go round; a narrower one is bridged. With a board outline, the path stays on the
    board; None means that no path exists on this face.

    The shortest path is a chain of straight pieces that bends only at corners of the holes' outlines, so a search
    over those corners finds it (Dijkstra's algorithm on the visibility graph). Round ends are outlines of many
    short chords."""
    holes = [slot for slot in slots if slot.narrow_side() >= min_width - TOL]
    outlines = [hole.outline() for hole in holes]

    def free(p, q) -> bool:
        if board is not None and not all(board.x0 - TOL <= x <= board.x1 + TOL and board.y0 - TOL <= y <= board.y1 + TOL for x, y in (p, q)):
            return False
        return not any(crosses(p, q, outline) for outline in outlines)

    def on_board(p) -> bool:
        return board is None or board.holds(p)

    nodes, owner = [], []
    for k, outline in enumerate(outlines):
        for index, c in enumerate(outline):
            if on_board(c) and not any(inside(c, other) for j, other in enumerate(outlines) if j != k):
                nodes.append(c)
                owner.append((k, index, len(outline)))

    def joined(i: int, j: int) -> bool:
        """Two corners can be joined: neighbours on one outline always, other corners of one convex outline never."""
        if owner[i][0] == owner[j][0]:
            return abs(owner[i][1] - owner[j][1]) in (1, owner[i][2] - 1)
        return free(nodes[i], nodes[j])

    def reach(side: list[Rect], c) -> tuple[float, tuple[float, float]] | None:
        best = None
        for rect in side:
            for p in [rect.closest(c)] + rect.corners():
                if free(p, c) and (best is None or math.dist(p, c) < best[0] - TOL):
                    best = (math.dist(p, c), p)
        return best

    best = None                                    # the straight path, where one is free
    for a in side_a:
        for b in side_b:
            for p, q in facing_pairs(a, b):
                if free(p, q) and (best is None or math.dist(p, q) < best[0] - TOL):
                    best = (math.dist(p, q), [p, q])
    start = {k: reach(side_a, c) for k, c in enumerate(nodes)}
    finish = {k: reach(side_b, c) for k, c in enumerate(nodes)}
    queue = [(found[0], k, [found[1], nodes[k]]) for k, found in start.items() if found]
    heapq.heapify(queue)
    settled = set()
    while queue:
        d, k, path = heapq.heappop(queue)
        if k in settled:
            continue
        settled.add(k)
        if best is not None and d >= best[0] - TOL:
            break
        if finish[k] and (best is None or d + finish[k][0] < best[0] - TOL):
            best = (d + finish[k][0], path + [finish[k][1]])
        for j, c in enumerate(nodes):
            if j not in settled and joined(k, j):
                heapq.heappush(queue, (d + math.dist(nodes[k], c), j, path + [c]))
    return best


def slot_detour(gap: float, facing: float, slot_width: float, slot_length: float, square: bool = False) -> dict:
    """Closed form for a slot centred between two pads that face each other over the length `facing`.

    Round ends (a routed slot): the surface path leaves the corner of one pad along a tangent to the end's half
    circle, hugs the arc and leaves it along the mirrored tangent: 2 t + r theta, with b half the gap, c the height
    of the arc's centre above the pad corner, r the radius, t = sqrt(b^2 + c^2 - r^2). Square corners (for
    comparison): past the two corners of one end, 2 sqrt(a^2 + e^2) + w."""
    if slot_length <= facing:
        return {"creepage": gap, "tangent": 0.5 * gap, "arc_angle": 0.0}
    if square:
        side = 0.5 * (gap - slot_width)
        return {"creepage": 2.0 * math.hypot(side, 0.5 * (slot_length - facing)) + slot_width, "tangent": None, "arc_angle": None}
    r, b = 0.5 * slot_width, 0.5 * gap
    c = 0.5 * (slot_length - facing) - r
    reach = math.hypot(b, c)
    tangent = math.sqrt(reach * reach - r * r)
    angle = 2.0 * (math.pi - math.atan2(b, c) - math.acos(r / reach))
    return {"creepage": 2.0 * tangent + r * angle, "tangent": tangent, "arc_angle": angle}


def slot_length_for(creepage: float, gap: float, facing: float, slot_width: float) -> float:
    """Shortest centred slot with round ends that gives the creepage asked for (0 where the plain gap already
    does), found by bisection on the closed form, which grows with the length."""
    if creepage <= gap:
        return 0.0
    low, high = facing, facing + 2.0 * creepage + slot_width
    for _ in range(80):
        middle = 0.5 * (low + high)
        if slot_detour(gap, facing, slot_width, middle)["creepage"] < creepage:
            low = middle
        else:
            high = middle
    return high


# ----------------------------------------------------------------------------- cross-section: the surface as a profile

def profile(spacing: float, features: list[dict], min_width: float = MIN_COUNTED_WIDTH) -> list[tuple[float, float]]:
    """The surface between two conductors whose edges are at x = 0 and x = spacing, y upwards, as a polyline.
    A feature is {'kind': 'groove' or 'rib', 'start': x, 'width': w, 'size': depth or height}. A groove narrower
    than the minimum counted width is bridged and leaves the profile flat."""
    points, at = [(0.0, 0.0)], 0.0
    for feature in sorted(features, key=lambda item: item["start"]):
        x0, x1 = feature["start"], feature["start"] + feature["width"]
        if feature["kind"] not in ("groove", "rib"):
            raise ValueError("a feature of a cross-section is a groove or a rib")
        if x0 < at - TOL or x1 > spacing + TOL or feature["width"] <= 0.0 or feature["size"] <= 0.0:
            raise ValueError("the features of a cross-section must lie between the conductors, in order, with positive sizes")
        at = x1
        if feature["kind"] == "groove" and feature["width"] < min_width - TOL:
            continue
        y = feature["size"] if feature["kind"] == "rib" else -feature["size"]
        points += [(x0, 0.0), (x0, y), (x1, y), (x1, 0.0)]
    points.append((spacing, 0.0))
    return [p for k, p in enumerate(points) if k == 0 or math.dist(p, points[k - 1]) > TOL]


def taut_string(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """The shortest path through the air above a surface profile, from its first to its last point: the upper hull."""
    hull: list[tuple[float, float]] = []
    for p in points:
        while len(hull) >= 2:
            (ax, ay), (bx, by) = hull[-2], hull[-1]
            if (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax) >= -1e-18:   # the middle point lies on or below the chord
                hull.pop()
            else:
                break
        hull.append(p)
    return hull


def section(spacing: float, features: list[dict], min_width: float = MIN_COUNTED_WIDTH) -> dict:
    surface = profile(spacing, features, min_width)
    air = taut_string(surface)
    counted = [f["kind"] == "rib" or f["width"] >= min_width - TOL for f in features]
    return {"clearance": dev.q(length(air), "m"), "creepage": dev.q(length(surface), "m"),
            "features_counted": counted, "air_path": [list(p) for p in air], "surface_path": [list(p) for p in surface]}


# ----------------------------------------------------------------------------- layouts and verdicts

def verdict(clearance: float, creepage: float, given_clearance: float, given_creepage: float) -> dict:
    return {"clearance_kept": clearance >= given_clearance - TOL, "creepage_kept": creepage >= given_creepage - TOL,
            "clearance_margin": dev.q(clearance - given_clearance, "m"), "creepage_margin": dev.q(creepage - given_creepage, "m"),
            "passes": clearance >= given_clearance - TOL and creepage >= given_creepage - TOL}


def centred_slot(gap: float, width: float, slot_length: float, square: bool = False) -> list:
    """A slot midway between two strips, of the given overall length; round ends unless square corners are asked for."""
    if slot_length <= 0.0:
        return []
    box = Rect(0.5 * (gap - width), -0.5 * slot_length, 0.5 * (gap + width), 0.5 * slot_length)
    return [box if square else Slot(box)]


def two_strips(gap: float, facing: float, reach: float) -> tuple[list[Rect], list[Rect]]:
    return [Rect(-reach, -0.5 * facing, 0.0, 0.5 * facing)], [Rect(gap, -0.5 * facing, gap + reach, 0.5 * facing)]


def measure(side_a: list[Rect], side_b: list[Rect], slots: list[Rect], min_width: float) -> dict:
    air = air_path(side_a, side_b)
    surface = surface_path(side_a, side_b, slots, min_width)
    if surface is None:
        raise ValueError("internal check failed: no surface path on an unbounded board")
    for d, path in (air, surface):
        if abs(length(path) - d) > 1e-12:
            raise ValueError("internal check failed: a path does not have the length reported for it")
    if surface[0] < air[0] - TOL:
        raise ValueError("internal check failed: a creepage shorter than its clearance")
    return {"clearance": dev.q(air[0], "m"), "creepage": dev.q(surface[0], "m"),
            "slots_counted": [slot.narrow_side() >= min_width - TOL for slot in slots],
            "air_path": [list(p) for p in air[1]], "surface_path": [list(p) for p in surface[1]]}


def link_layout(gap: float, slot_width: float, slot_length: float, min_width: float, given: tuple[float, float]) -> dict:
    side_a, side_b = two_strips(gap, PAD_LENGTH, PAD_WIDTH)
    found = measure(side_a, side_b, centred_slot(gap, slot_width, slot_length), min_width)
    counted = slot_width >= min_width - TOL
    form = slot_detour(gap, PAD_LENGTH, slot_width, slot_length) if counted else {"creepage": gap, "tangent": 0.5 * gap, "arc_angle": 0.0}
    # The chords of the search lie inside the arc: its path is shorter than the closed form, by less than 2 um.
    if not -2e-6 < found["creepage"]["value"] - form["creepage"] < 1e-9:
        raise ValueError("internal check failed: the slot detour of the search differs from its closed form")
    square = slot_detour(gap, PAD_LENGTH, slot_width, slot_length, square=True)["creepage"] if counted else gap
    return {"slot_length": dev.q(slot_length, "m"), "slot_width": dev.q(slot_width, "m"), **found,
            "closed_form": {"creepage": dev.q(form["creepage"], "m"), "tangent": dev.q(form["tangent"], "m"),
                            "arc_angle": dev.q(form["arc_angle"], "rad"), "end_radius": dev.q(0.5 * slot_width, "m")},
            "creepage_with_square_corners": dev.q(square, "m"),
            "check": verdict(found["clearance"]["value"], found["creepage"]["value"], *given)}


def isolator_layout(package: Package, slot: bool, trace: bool, min_width: float, given: tuple[float, float]) -> dict:
    side_a, side_b = two_strips(package.pad_gap, ROW_LENGTH, PAD_REACH)
    if trace:
        side_a = side_a + [Rect(0.0, -0.5 * TRACE_WIDTH, TRACE_REACH, 0.5 * TRACE_WIDTH)]
    slots = centred_slot(package.pad_gap, *ISOLATOR_SLOT) if slot else []
    board = measure(side_a, side_b, slots, min_width)
    clearance = min(board["clearance"]["value"], package.clearance)
    creepage = min(board["creepage"]["value"], package.creepage)
    return {
        "package": package.name, "slot_under_the_body": slot, "trace_under_the_body": trace,
        "board": board,
        "package_own": {"clearance": dev.q(package.clearance, "m"), "creepage": dev.q(package.creepage, "m")},
        "clearance": dev.q(clearance, "m"), "creepage": dev.q(creepage, "m"),
        "creepage_limited_by": "the package" if package.creepage < board["creepage"]["value"] - TOL else "the board",
        "check": verdict(clearance, creepage, *given),
    }


def analyse(slot_length: float = SLOT_LENGTH, slot_width: float = SLOT_WIDTH, pad_gap: float = PAD_GAP,
            link_clearance: float = LINK_CLEARANCE, link_creepage: float = LINK_CREEPAGE,
            barrier_clearance: float = BARRIER_CLEARANCE, barrier_creepage: float = BARRIER_CREEPAGE,
            transient: float = TRANSIENT, min_counted_width: float = MIN_COUNTED_WIDTH) -> dict:
    slot_length = dev.non_negative("slot_length", slot_length)
    slot_width, pad_gap = dev.positive("slot_width", slot_width), dev.positive("pad_gap", pad_gap)
    link = (dev.positive("link_clearance", link_clearance), dev.positive("link_creepage", link_creepage))
    barrier = (dev.positive("barrier_clearance", barrier_clearance), dev.positive("barrier_creepage", barrier_creepage))
    transient, min_counted_width = dev.positive("transient", transient), dev.positive("min_counted_width", min_counted_width)
    if slot_width >= pad_gap:
        raise ValueError(f"a slot of {slot_width} m does not fit between pads {pad_gap} m apart")
    for name, (clearance, creepage) in (("link", link), ("barrier", barrier)):
        if creepage < clearance:
            raise ValueError(f"the given {name} creepage must not be shorter than the given {name} clearance: a surface path is never shorter than the air path")
    if max(slot_length, pad_gap, *link, *barrier, min_counted_width) > 1.0:
        raise ValueError("lengths are given in metres; a length above 1 m is not a board dimension")

    working = dev.V_DC
    peak = max(dev.design_event("off", t_j=t_j).metrics["v_ds_peak"] for t_j in (25.0, dev.T_HOT))
    if not working < peak < transient:
        raise ValueError(f"the transient of {transient} V must exceed the repetitive peak of {peak:.0f} V")

    def field(voltage: float, distance: float) -> dict:
        return {"voltage": dev.q(voltage, "V"), "distance": dev.q(distance, "m"), "uniform_field": dev.q(voltage / distance, "V/m"),
                "air_figure_over_field": dev.q(AIR_FIELD * distance / voltage, "1")}

    def centred(kind: str, width: float, size: float) -> list[dict]:
        return [{"kind": kind, "start": 0.5 * (SECTION_SPACING - width), "width": width, "size": size}]

    sections = {
        "plain": section(SECTION_SPACING, [], min_counted_width),
        "narrow_groove": section(SECTION_SPACING, centred("groove", *GROOVE_NARROW), min_counted_width),
        "counted_groove": section(SECTION_SPACING, centred("groove", *GROOVE_COUNTED), min_counted_width),
        "rib": section(SECTION_SPACING, centred("rib", *RIB), min_counted_width),
    }
    for case in sections.values():
        if case["creepage"]["value"] < case["clearance"]["value"] - TOL:
            raise ValueError("internal check failed: a creepage shorter than its clearance")
    side = 0.5 * (SECTION_SPACING - RIB[0])
    if abs(sections["rib"]["clearance"]["value"] - (2.0 * math.hypot(side, RIB[1]) + RIB[0])) > 1e-12 \
            or abs(sections["rib"]["creepage"]["value"] - (SECTION_SPACING + 2.0 * RIB[1])) > 1e-12:
        raise ValueError("internal check failed: the rib distances differ from their closed forms")

    lengths = sorted(set(SLOT_LENGTHS) | {slot_length})
    sweep = [link_layout(pad_gap, slot_width, each, min_counted_width, link) for each in lengths]
    counted = slot_width >= min_counted_width - TOL
    needed = slot_length_for(link[1], pad_gap, PAD_LENGTH, slot_width) if counted else None
    variants = [isolator_layout(PACKAGES[name], slot, trace, min_counted_width, barrier)
                for name, slot, trace in (("narrow", False, False), ("narrow", True, False), ("wide", False, False),
                                          ("wide", False, True), ("wide", True, False))]
    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"slot_length": dev.q(slot_length, "m"), "slot_width": dev.q(slot_width, "m"), "pad_gap": dev.q(pad_gap, "m"),
                   "min_counted_width": dev.q(min_counted_width, "m"), "transient": dev.q(transient, "V")},
        "assumed": ASSUMED,
        "voltages": {"working": dev.q(working, "V"), "repetitive_peak": dev.q(peak, "V"), "overshoot": dev.q(peak - working, "V"),
                     "assumed_transient": dev.q(transient, "V")},
        "given": {
            "note": "assumed, taken from no standard",
            "barrier": {"clearance": dev.q(barrier[0], "m"), "creepage": dev.q(barrier[1], "m")},
            "link": {"clearance": dev.q(link[0], "m"), "creepage": dev.q(link[1], "m")},
        },
        "field": {
            "air_round_figure": dev.q(AIR_FIELD, "V/m"),
            "barrier_transient_at_given_clearance": field(transient, barrier[0]),
            "link_peak_at_given_clearance": field(peak, link[0]),
            "note": "uniform field between flat conductors; sharp edges raise the field locally and thin air breaks down earlier",
        },
        "cross_sections": {"spacing": dev.q(SECTION_SPACING, "m"), "board_thickness": dev.q(BOARD_THICKNESS, "m"), **sections},
        "link": {
            "pad_gap": dev.q(pad_gap, "m"), "pad_length": dev.q(PAD_LENGTH, "m"), "pad_width": dev.q(PAD_WIDTH, "m"),
            "plain": link_layout(pad_gap, slot_width, 0.0, min_counted_width, link),
            "narrow_slot": link_layout(pad_gap, min(NARROW_SLOT_WIDTH, 0.5 * pad_gap), SLOT_LENGTH, min_counted_width, link),
            "slot_as_long_as_the_pads": link_layout(pad_gap, slot_width, PAD_LENGTH, min_counted_width, link),
            "slot": link_layout(pad_gap, slot_width, slot_length, min_counted_width, link),
            "slot_counted": counted,
            "shortest_slot_that_keeps_the_creepage": dev.q(needed, "m") if needed is not None else None,
            "against_slot_length": sweep,
        },
        "barrier": {
            "packages": {key: {"pad_gap": dev.q(p.pad_gap, "m"), "clearance": dev.q(p.clearance, "m"), "creepage": dev.q(p.creepage, "m")}
                         for key, p in PACKAGES.items()},
            "row_length": dev.q(ROW_LENGTH, "m"), "trace_reach": dev.q(TRACE_REACH, "m"),
            "variants": variants,
        },
        "assumptions": [
            "Every distance, dimension, package and transient is assumed; the given distances are taken from no standard.",
            "Copper is a set of rectangles on one face of a flat board; a slot is milled through; a rib is bonded without a gap.",
            "A groove or slot narrower than the minimum counted width is bridged for creepage; a slot has round ends of half its width.",
            "The given distances and levels are deliberately odd values, so that nobody mistakes them for a standard's entries.",
            "Working voltage and repetitive peak are those of the inverter's switch position (device_core.py). " + dev.DEVICE_NOTE,
        ],
        "limitations": [
            "A model geometry, not a measurement and not compliance guidance: the distances a product needs come from the applicable "
            "standard read in full and from a qualified reviewer, and are confirmed by dielectric tests.",
            "One face of the board; no board edges, inner layers, coating, other components or solder; no field calculation.",
        ],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--slot-length", type=float, default=SLOT_LENGTH, help="slot between the DC-link pads, length in m (default: %(default)s)")
    parser.add_argument("--slot-width", type=float, default=SLOT_WIDTH, help="its width in m (default: %(default)s)")
    parser.add_argument("--pad-gap", type=float, default=PAD_GAP, help="spacing of the DC-link pads in m (default: %(default)s)")
    parser.add_argument("--link-clearance", type=float, default=LINK_CLEARANCE, help="given clearance, DC link, in m (default: %(default)s, assumed)")
    parser.add_argument("--link-creepage", type=float, default=LINK_CREEPAGE, help="given creepage, DC link, in m (default: %(default)s, assumed)")
    parser.add_argument("--barrier-clearance", type=float, default=BARRIER_CLEARANCE, help="given clearance, barrier, in m (default: %(default)s, assumed)")
    parser.add_argument("--barrier-creepage", type=float, default=BARRIER_CREEPAGE, help="given creepage, barrier, in m (default: %(default)s, assumed)")
    parser.add_argument("--transient", type=float, default=TRANSIENT, help="short overvoltage across the barrier in V (default: %(default)s, assumed)")
    parser.add_argument("--min-counted-width", type=float, default=MIN_COUNTED_WIDTH, help="narrowest groove or slot that counts in m (default: %(default)s, assumed)")
    args = parser.parse_args()
    return analyse(args.slot_length, args.slot_width, args.pad_gap, args.link_clearance, args.link_creepage,
                   args.barrier_clearance, args.barrier_creepage, args.transient, args.min_counted_width)


if __name__ == "__main__":
    dev.run_cli(main)
