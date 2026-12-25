"""Helpers shared by the labs of the picture-first Foundations lessons (standard library only)."""
from __future__ import annotations

import math


def q(value: float, unit: str) -> dict:
    """A physical quantity as the labs print it."""
    return {"value": value, "unit": unit}


def finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number, got {value!r}")
    return float(value)


def positive(name: str, value: float) -> float:
    if finite(name, value) <= 0.0:
        raise ValueError(f"{name} must be positive, got {value!r}")
    return float(value)


def run_cli(main_function) -> None:
    """Print the lab result as JSON; on invalid input print 'error: ...' to stderr and exit with code 2."""
    import json
    import sys
    try:
        result = main_function()
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(2)
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False, allow_nan=False)
    sys.stdout.write("\n")


LIMITATIONS = ["Ideal elements and exact arithmetic on a model: a calculation, not a measurement."]
