"""Periodic steady state of a switched linear circuit, without any balance (standard library; a library, not a lab).

A converter with ideal switches is a linear circuit in each of its switch states: dx/dt = A x + b, with x the
inductor currents and capacitor voltages. Over one period the states follow each other for known durations, so the
state at the end of a period is an affine function of the state at its start, x(T) = P x(0) + g. The periodic steady
state is the start that returns to itself, x = P x + g. This module finds P and g by integrating one period from a few
starting points (classical Runge-Kutta, fixed step), solves for x, and samples the waveforms of that one period.

Nothing here uses volt-second or charge balance, or the assumption of small ripple, so a lab can use it to check a
result that was derived from them. The switching instants are given, not found: a lab that calls this must check for
itself that no diode would have stopped conducting (the labs do, and report it when they skip the comparison).
"""
from __future__ import annotations

Matrix = list[list[float]]
Vector = list[float]
Interval = tuple[Matrix, Vector, float]  # A, b, duration in s


def derivative(a: Matrix, b: Vector, x: Vector) -> Vector:
    return [sum(a[i][j] * x[j] for j in range(len(x))) + b[i] for i in range(len(x))]


def step(a: Matrix, b: Vector, x: Vector, h: float) -> Vector:
    k1 = derivative(a, b, x)
    k2 = derivative(a, b, [x[i] + 0.5 * h * k1[i] for i in range(len(x))])
    k3 = derivative(a, b, [x[i] + 0.5 * h * k2[i] for i in range(len(x))])
    k4 = derivative(a, b, [x[i] + h * k3[i] for i in range(len(x))])
    return [x[i] + h / 6.0 * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i]) for i in range(len(x))]


def run(intervals: list[Interval], start: Vector, steps: int = 200, record: bool = False):
    """State after one pass through the intervals; with ``record`` also the samples (time, state, interval index)."""
    x, t, samples = list(start), 0.0, []
    for index, (a, b, duration) in enumerate(intervals):
        h = duration / steps
        for k in range(steps):
            if record:
                samples.append((t + k * h, list(x), index))
            x = step(a, b, x, h)
        t += duration
    if record:
        samples.append((t, list(x), len(intervals) - 1))
        return x, samples
    return x


def solve(matrix: Matrix, right: Vector) -> Vector:
    """Gaussian elimination with partial pivoting."""
    size = len(right)
    rows = [list(matrix[i]) + [right[i]] for i in range(size)]
    for col in range(size):
        pivot = max(range(col, size), key=lambda r: abs(rows[r][col]))
        if abs(rows[pivot][col]) < 1e-300:
            raise ValueError("the circuit has no unique periodic steady state")
        rows[col], rows[pivot] = rows[pivot], rows[col]
        for r in range(col + 1, size):
            factor = rows[r][col] / rows[col][col]
            for c in range(col, size + 1):
                rows[r][c] -= factor * rows[col][c]
    x = [0.0] * size
    for r in range(size - 1, -1, -1):
        x[r] = (rows[r][size] - sum(rows[r][c] * x[c] for c in range(r + 1, size))) / rows[r][r]
    return x


def periodic(intervals: list[Interval], steps: int = 200):
    """The periodic steady state: (state at the start of the period, samples over the period)."""
    size = len(intervals[0][1])
    g = run(intervals, [0.0] * size, steps)
    columns = []
    for j in range(size):
        unit = [1.0 if i == j else 0.0 for i in range(size)]
        end = run(intervals, unit, steps)
        columns.append([end[i] - g[i] for i in range(size)])
    # (I - P) x = g, with P[i][j] = columns[j][i]
    system = [[(1.0 if i == j else 0.0) - columns[j][i] for j in range(size)] for i in range(size)]
    start = solve(system, g)
    _, samples = run(intervals, start, steps, record=True)
    return start, samples


def mean(samples: list, pick) -> float:
    """Time average of pick(state, interval) over the samples (trapezoidal; a jump between intervals is kept)."""
    total = 0.0
    for (t0, x0, i0), (t1, x1, i1) in zip(samples, samples[1:]):
        total += 0.5 * (pick(x0, i0) + pick(x1, i0)) * (t1 - t0)
    return total / (samples[-1][0] - samples[0][0])


def peak_to_peak(samples: list, pick) -> float:
    values = [pick(x, i) for _, x, i in samples]
    return max(values) - min(values)
