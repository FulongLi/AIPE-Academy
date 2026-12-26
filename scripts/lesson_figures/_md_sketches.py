"""Sketches that the figure modules of Electric Machines and Drives share (not a module: it draws no figure of its own).

Plain geometry in the shared figure style, drawn into a Figure: a coil between two poles seen along the shaft.
Original drawings; nothing is traced or redrawn from a book, paper, datasheet or website.
"""
from __future__ import annotations

import math

from figure_tools import DEGREE, Figure, T, size, sym, units


def arc(fig: Figure, cx: float, cy: float, radius: float, start_deg: float, end_deg: float, cls: str = "sec thin") -> None:
    """An arc drawn anticlockwise on the page from one angle to another (angles as in mathematics, y upwards)."""
    steps = max(int(abs(end_deg - start_deg) / 4.0), 2)
    fig.polyline([(cx + radius * math.cos(math.radians(start_deg + (end_deg - start_deg) * k / steps)),
                   cy - radius * math.sin(math.radians(start_deg + (end_deg - start_deg) * k / steps))) for k in range(steps + 1)], cls)


def conductor(fig: Figure, x: float, y: float, radius: float, towards_viewer: bool, cls: str = "s1") -> None:
    """The end of a conductor: a dot for current towards the viewer, a cross for current away."""
    fig.circle(x, y, radius, f"{cls} white")
    if towards_viewer:
        fig.disc(x, y, radius * 0.36, f"{cls}f")
    else:
        d = radius * 0.6
        fig.line(x - d, y - d, x + d, y + d, cls)
        fig.line(x - d, y + d, x + d, y - d, cls)


def coil_in_field(fig: Figure, cx: float, cy: float, radius: float, angle_deg: float, forces: bool = True, reverse: bool = False,
                  arm: bool = False, names: bool = False, mark: bool = False) -> None:
    """One coil on a round rotor between a north pole (left) and a south pole (right), seen along the shaft.

    The field runs from left to right. `angle_deg` is the angle of the plane of the coil from the direction of the
    field, anticlockwise. The side at that angle carries current towards the viewer (away from the viewer with
    `reverse`, which is what a commutator does in the other half turn), so its force points up the page and the
    torque is anticlockwise for angles within a quarter turn of zero. With `mark` the side at the angle is told from
    the other one: its half of the coil is drawn thicker and the letter "a" stands beside it."""
    pole_w, pole_h, gap = radius * 0.42, radius * 1.7, radius * 0.16
    for side, name in ((-1, "N"), (1, "S")):
        x0 = cx + side * (radius + gap) if side > 0 else cx - radius - gap - pole_w
        fig.rect(x0, cy - pole_h / 2, pole_w, pole_h, "neutral f", 3)
        fig.text(x0 + pole_w / 2, cy + size("text") * 0.35, name, "", "middle")
    for dy in (-0.62, 0.0, 0.62):
        fig.line(cx - radius - gap, cy + dy * radius, cx + radius + gap, cy + dy * radius, "sec thin")
    # One arrow head, on the middle line inside the rotor: the only place that stays clear of the sides of the coil and
    # of the forces on them at every twelfth of a turn.
    fig.arrow(cx - radius - gap, cy, cx - radius * 0.32, cy, "sec thin", "secf", units(6))
    fig.circle(cx, cy, radius, "ink thin")
    a = math.radians(angle_deg)
    ax, ay = cx + radius * math.cos(a), cy - radius * math.sin(a)
    bx, by = cx - radius * math.cos(a), cy + radius * math.sin(a)
    fig.line(ax, ay, bx, by, "s1")
    if mark:
        fig.line(cx, cy, ax, ay, "s1 thick")
    if arm:
        fig.line(cx, cy, cx + radius * 0.78, cy, "sec thin dash")
        arc(fig, cx, cy, radius * 0.42, 0.0, angle_deg)
        mid = math.radians(angle_deg / 2.0)
        fig.text(cx + radius * 0.56 * math.cos(mid), cy - radius * 0.56 * math.sin(mid) + size("small") * 0.35, sym("θ"), "s", "middle", raw=True)
    if forces:
        length = radius * 0.62
        up = -1.0 if not reverse else 1.0      # on the page, up is towards smaller y
        fig.arrow(ax, ay, ax, ay + up * length, "s2 thick", "s2f")
        fig.arrow(bx, by, bx, by - up * length, "s2 thick", "s2f")
        if names:
            fig.text(ax + units(8), ay + up * length * 0.8, sym("F"), "s", "start", raw=True)
            fig.text(bx - units(8), by - up * length * 0.8 + size("small") * 0.6, sym("F"), "s", "end", raw=True)
    small = max(radius * 0.13, units(6.5))
    conductor(fig, ax, ay, small, not reverse)
    conductor(fig, bx, by, small, reverse)
    if mark:                              # inside the rotor, beside the coil
        inward, aside = small + size("small") * 0.75, size("small") * (-0.8 if arm else 0.9)   # the arc of the angle has the other side
        fig.text(ax - inward * math.cos(a) + aside * math.sin(a), ay + inward * math.sin(a) + aside * math.cos(a) + size("small") * 0.35,
                 "a", "s s1f", "middle")
    if names:
        fig.text(cx - radius - gap - pole_w, cy - pole_h / 2 - units(7), T("field ", "磁场 ") + sym("B"), "s secf", "start", raw=True)
