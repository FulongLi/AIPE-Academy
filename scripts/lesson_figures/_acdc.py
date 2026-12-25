"""What the figure modules of the acdc lessons share (not a figure module: the builder skips it)."""
from __future__ import annotations

from figure_tools import Plot, size, units, num


def stems(plot: Plot, rows: list[tuple[float, float]], cls: str) -> None:
    """A line spectrum: one vertical line per harmonic, from the axis to its height."""
    for x, y in rows:
        plot.fig.line(plot.px(x), plot.py(0.0), plot.px(x), plot.py(y), cls)


def log_grid(plot: Plot, xs, x_labels, ys, y_labels) -> None:
    s = size("small")
    for value in xs:
        plot.fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
    for value, label in zip(ys, y_labels):
        plot.fig.line(plot.x, plot.py(value), plot.x + plot.w, plot.py(value), "grid thin")
        plot.fig.text(plot.x - units(6), plot.py(value) + s * 0.35, label, "s secf num", "end")
    plot.xticks(xs, x_labels)
