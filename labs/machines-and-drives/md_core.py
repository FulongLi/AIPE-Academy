"""Helpers shared by the labs of Electric Machines and Drives (standard library only; a library, not a lab).

Every lab of the subject takes its machines from the course drive (drive_design.py) and restates none of them. This
module holds what the labs share beyond that: how a quantity is printed, how an input is checked and how a lab
answers on the command line. Run by itself it prints the table of the course drive.
"""
from __future__ import annotations

import json
import math
import sys

import drive_design  # the course drive: every parameter of the machines, the inverter and the loops

q = drive_design.q

LIMITATIONS = ["A calculation on a model with assumed parameters: not a measurement."]
ASSUMED = "Every parameter of the course drive is representative and assumed; none is a manufacturer's value or a nameplate."


def finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number, got {value!r}")
    return float(value)


def positive(name: str, value: float) -> float:
    if finite(name, value) <= 0.0:
        raise ValueError(f"{name} must be positive, got {value!r}")
    return float(value)


def within(name: str, value: float, low: float, high: float) -> float:
    if not low <= finite(name, value) <= high:
        raise ValueError(f"{name} must lie between {low:g} and {high:g}, got {value!r}")
    return float(value)


def check(condition: bool, what: str) -> None:
    """An invariant a lab holds itself to; a failure is a fault of the lab, not of the input."""
    if not condition:
        raise AssertionError(f"internal check failed: {what}")


def run_cli(main_function) -> None:
    """Print the lab result as JSON; on invalid input print 'error: ...' to stderr and exit with code 2."""
    try:
        result = main_function()
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(2)
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False, allow_nan=False)
    sys.stdout.write("\n")


if __name__ == "__main__":
    print("\n".join(drive_design.table()))
