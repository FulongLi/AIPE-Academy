"""What the figure modules of Renewable Energy share: the colours of the plant, how its numbers are printed, and the
axis of the synthetic day. Not a lesson's module (the builder passes over a name that begins with an underscore)."""
from __future__ import annotations

from figure_tools import Figure, Plot, T, narrow, unit

# One colour per element of the plant, the same in every figure of the course.
PV, WIND, LOAD, BATTERY = "s2", "s1", "s3", "s4"
SYNTHETIC = ("synthetic day of the course plant", "课程电站的合成日")


def kw(value: float, digits: int = 2) -> str:
    return f"{value / 1e3:.{digits}f} kW"


def kwh(value: float, digits: int = 1) -> str:
    return f"{value / 1e3:.{digits}f} kWh"


def synthetic() -> str:
    return T(*SYNTHETIC)


def day_plot(fig: Figure, y: float, height: float, top: float, ticks: list[float], unit_name: str = "kW", x: float = 40.0, width: float = 380.0) -> Plot:
    """A plot over the 24 hours of the day with hairlines at `ticks` and the hours under it."""
    plot = Plot(fig, x, y, width, height, (0.0, 24.0), (0.0, top))
    plot.grid(ticks, [f"{t:g}" if k < len(ticks) - 1 else unit(f"{t:g}", unit_name) for k, t in enumerate(ticks)])
    plot.xaxis()
    hours = [0.0, 6.0, 12.0, 18.0, 24.0]
    plot.xticks(hours, ["0", "6", "12", "18", "24 h"])
    return plot
