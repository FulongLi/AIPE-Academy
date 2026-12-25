"""What the figure modules of the magnetics lessons share (not a figure module: the builder skips it)."""
from __future__ import annotations

import figure_style
import magnetics_core as mag
from figure_tools import Figure, Plot, size, units


def log_grid(plot: Plot, xs, x_labels, ys, y_labels) -> None:
    s = size("small")
    for value in xs:
        plot.fig.line(plot.px(value), plot.y, plot.px(value), plot.y + plot.h, "grid thin")
    for value, label in zip(ys, y_labels):
        plot.fig.line(plot.x, plot.py(value), plot.x + plot.w, plot.py(value), "grid thin")
        plot.fig.text(plot.x - units(6), plot.py(value) + s * 0.35, label, "s secf num", "end")
    plot.xticks(xs, x_labels)


def window_drawing(fig: Figure, y: float, layers: list[tuple[int, float, str]], scale: float, core: mag.Core = mag.CORE, gaps: list[float] | None = None,
                   spread: bool = False) -> float:
    """The winding window to scale, lying on its side: its height along x, its width along y. `layers` holds
    (turns, wire diameter in m, class) from the centre leg outwards; `gaps` the distance in m before each layer. With `spread` each layer is spread evenly over the window height, as the
    model of the transformer takes it; otherwise the wires of a layer lie side by side, centred."""
    x0 = (figure_style.WIDTH - core.window_height * scale) / 2.0
    fig.rect(x0, y, core.window_height * scale, core.window_width * scale, "white")
    offset = 0.0
    for index, (turns, diameter, cls) in enumerate(layers):
        offset += (gaps[index] if gaps else 0.0)
        pitch = core.window_height / turns if spread or turns * diameter > core.window_height else diameter
        start = (core.window_height - turns * pitch) / 2.0 if turns * pitch < core.window_height else 0.0
        for k in range(turns):
            fig.disc(x0 + (start + (k + 0.5) * pitch) * scale, y + (offset + diameter / 2.0) * scale, diameter * scale / 2.0 - 0.6, cls)
        offset += diameter
    fig.rect(x0, y, core.window_height * scale, core.window_width * scale, "ink o")
    return x0
