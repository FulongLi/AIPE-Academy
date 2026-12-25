"""What the figure modules of the DC-DC steady-state lessons share (not a figure module: the builder skips it)."""
from __future__ import annotations

from figure_tools import v


def corners(rows: list[dict], key: str, scale: float = 10.0) -> list[tuple[float, float]]:
    """Corner points of a lab waveform, with the period drawn as 10 microseconds."""
    return [(scale * v(r["period"]), v(r[key])) for r in rows]
