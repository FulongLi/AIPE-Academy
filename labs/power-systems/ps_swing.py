"""Lab - The swing equation and the equal-area criterion: one machine against a stiff grid.

Purpose
    Take the generator set G of the course network (labs/power-systems/network_design.py) against the grid through
    the transformer T1 and ask whether it stays in step after a three-phase fault at bus 2. The lab builds the
    classical model (a constant voltage behind the transient reactance, a stiff source behind the reactance of T1 and
    of the grid), finds the power angle before the fault and the frequency of small swings about it, the critical
    clearing angle and time by the equal-area criterion, and then steps the swing equation in time and compares the
    two: for every clearing time of the interactive figure, and for the clearing time at which the simulation itself
    loses the machine.

Inputs (SI units)
    --power             active power G delivers at bus 2 in W (default: its rated 48e3)
    --power-factor      power factor at bus 2 before the fault, lagging (default: its rated 0.8)
    --terminal-voltage  voltage of bus 2 before the fault in per unit (default: the design's 1.0 pu, which the set holds)
    --inertia-constant  inertia constant of G in s on its own rating (default: the design's 1.0; another value is a
                        variation, not the design)
    --clearing-time     also report the swing for this clearing time in s (default: none)
    --step              time step of the simulation in s (default: 1e-3)
    --no-sweep          skip the rows against the clearing time

Assumptions
    Every parameter is the assumed one of the running design; none is a manufacturer's value. The classical model:
    balanced three-phase, one phase of the star equivalent, per unit on the common base of 100 kVA; all resistance
    neglected; the machine is a voltage of constant magnitude behind its transient reactance, and the angle of that
    voltage is the angle of the rotor; the grid is a stiff source (fixed voltage and frequency) behind the reactance
    of T1 and its own; the two cables, the load and the converter are left out. The voltage behind the transient
    reactance and the voltage of the stiff source follow from the operating point before the fault: the stated power
    and power factor at bus 2, with bus 2 at the stated voltage. The mechanical power is constant and equals the
    electrical power before the fault. During the fault at bus 2 the machine delivers no power; when the fault is
    cleared the network is as before. No damping, no governor, no voltage regulator.

Outputs (JSON)
    model               the reactances, the inertia constant on the common base, the mechanical power
    before_fault        current, the two voltages, the steady power angle, the largest power, the synchronising
                        coefficient and the frequency and period of small swings
    criterion           the angle of no return, the critical clearing angle and time, the two areas at that time
    simulation          method and step; the clearing time at which the stepped swing is lost, against the criterion;
                        a small swing, stepped, against the period of the linear formula
    against_clearing_time   the rows of the interactive figure: one per clearing time
    case                the same row for --clearing-time

Validation performed by the script
    The power-angle relation returns the power the operating point was computed from. At the critical clearing angle
    the two areas are equal. The stepped swing is stable 1 ms below the critical time of the criterion and lost 1 ms
    above it, and its own critical time agrees with the criterion to a tenth of a millisecond. For every row the
    simulation gives the verdict of the criterion, the clearing angle of the closed form, and, where the swing is
    stable, the largest angle that the equal areas give, to 0.1 degrees. The lab raises an error if one of these fails.

Limits
    The first swing of one machine against a stiff grid. Without damping a stable swing never dies out here, and
    nothing is said about later swings in a real network, about the regulator, the governor, saliency, the change of
    the voltage behind the reactance, or the other sources of the network. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_swing.py
    python labs/power-systems/ps_swing.py --clearing-time 0.16 --no-sweep
    python labs/power-systems/ps_swing.py --power 24e3 --no-sweep
    python labs/power-systems/ps_swing.py --inertia-constant 2.0 --no-sweep
"""
from __future__ import annotations

import argparse
import cmath
import math

import network_design as nd
from ps_network import cq, finite, header, q, require, run_cli

MODEL = "aipe-academy-ps-swing-1"
METHOD = "midpoint rule (explicit, second order), fixed step"
CLEARING_TIMES = (0.05, 0.075, 0.1, 0.125, 0.15, 0.175, 0.2, 0.225, 0.25, 0.275, 0.3)   # s: the steps of the interactive figure
ASSUMED = list(nd.ASSUMED)
LIMITATIONS = [
    "Classical model of one machine against a stiff grid: a constant voltage behind the transient reactance, no resistance, "
    "constant mechanical power, no damping, no governor and no voltage regulator; cables, load and converter left out.",
    "It answers for the first swing only; without damping a stable swing does not die out in this model.",
    "A model result, not a measurement.",
]


def v(quantity: dict) -> float:
    return quantity["value"]


class Machine:
    """The classical model at one operating point: everything in per unit on the common base, angles in radians."""

    def __init__(self, power: float, power_factor: float, terminal_voltage: float, inertia_constant: float):
        self.x_machine = nd.generator_reactance(nd.G_XD_TRANSIENT)
        self.x_transformer = nd.transformer_impedance().imag
        self.x_grid = nd.grid_impedance().imag
        self.x = self.x_machine + self.x_transformer + self.x_grid
        self.h = inertia_constant * nd.G_RATING / nd.S_BASE          # s on the common base
        self.omega = 2.0 * math.pi * nd.FREQUENCY                    # rad/s, electrical
        self.pm = power / nd.S_BASE
        reactive = self.pm * math.tan(math.acos(power_factor))
        self.terminal = complex(terminal_voltage)
        self.current = complex(self.pm, -reactive) / terminal_voltage
        self.emf = self.terminal + 1j * self.x_machine * self.current
        self.source = self.terminal - 1j * (self.x_transformer + self.x_grid) * self.current
        self.pmax = abs(self.emf) * abs(self.source) / self.x
        self.delta0 = cmath.phase(self.emf) - cmath.phase(self.source)
        self.limit = math.pi - self.delta0                           # the angle of no return
        self.gain = self.omega / (2.0 * self.h)                      # rad/s^2 for each per unit of power not balanced

    # ---- the power-angle curve and its areas
    def pe(self, delta: float) -> float:
        return self.pmax * math.sin(delta)

    def accelerating_area(self, clearing_angle: float) -> float:
        """Area between the mechanical power and the electrical power of the fault (zero), in pu rad."""
        return self.pm * (clearing_angle - self.delta0)

    def decelerating_area(self, start: float, end: float) -> float:
        """Area between the power-angle curve and the mechanical power from one angle to another, in pu rad."""
        return self.pmax * (math.cos(start) - math.cos(end)) - self.pm * (end - start)

    def clearing_angle(self, clearing_time: float) -> float:
        """During the fault the acceleration is constant, so the angle is a parabola in time."""
        return self.delta0 + 0.5 * self.gain * self.pm * clearing_time ** 2

    def critical_angle(self) -> float:
        return math.acos((math.pi - 2.0 * self.delta0) * math.sin(self.delta0) - math.cos(self.delta0))

    def critical_time(self) -> float:
        return math.sqrt(2.0 * (self.critical_angle() - self.delta0) / (self.gain * self.pm))

    def energy(self, delta: float) -> float:
        """Potential of the swing after the fault, in pu rad: its slope is the electrical minus the mechanical power."""
        return -self.pm * delta - self.pmax * math.cos(delta)

    def largest_angle(self, clearing_angle: float) -> float | None:
        """Where the decelerating area has grown to the accelerating area; None if the angle of no return comes first."""
        if clearing_angle >= self.limit or self.decelerating_area(clearing_angle, self.limit) < self.accelerating_area(clearing_angle):
            return None
        low, high, wanted = clearing_angle, self.limit, self.accelerating_area(clearing_angle)
        for _ in range(80):
            middle = 0.5 * (low + high)
            low, high = (middle, high) if self.decelerating_area(clearing_angle, middle) < wanted else (low, middle)
        return 0.5 * (low + high)

    def smallest_angle(self, largest: float) -> float:
        """The other end of the undamped swing: the angle below the steady one with the same potential."""
        low, high, wanted = -math.pi - self.delta0, self.delta0, self.energy(largest)
        for _ in range(80):
            middle = 0.5 * (low + high)
            low, high = (low, middle) if self.energy(middle) < wanted else (middle, high)
        return 0.5 * (low + high)

    # ---- the swing, step by step
    def slope(self, delta: float, speed: float, faulted: bool) -> tuple[float, float]:
        return speed, self.gain * (self.pm - (0.0 if faulted else self.pe(delta)))

    def one_step(self, delta: float, speed: float, dt: float, faulted: bool) -> tuple[float, float]:
        """The midpoint rule: the slope at the middle of the step, found with half a step of forward Euler."""
        d1, s1 = self.slope(delta, speed, faulted)
        d2, s2 = self.slope(delta + 0.5 * dt * d1, speed + 0.5 * dt * s1, faulted)
        return delta + dt * d2, speed + dt * s2

    def swing(self, clearing_time: float, duration: float, step: float, start: float | None = None) -> list[tuple[float, float, float]]:
        """(time in s, angle in rad, speed deviation in rad/s) from the instant of the fault. The last step of the
        fault is shortened so that the fault ends exactly at the clearing time. `start` is another first angle."""
        t, delta, speed = 0.0, self.delta0 if start is None else start, 0.0
        points = [(t, delta, speed)]
        while t < clearing_time - 1e-12:
            dt = min(step, clearing_time - t)
            delta, speed = self.one_step(delta, speed, dt, True)
            t += dt
            points.append((t, delta, speed))
        while t < duration - 1e-12:
            delta, speed = self.one_step(delta, speed, step, False)
            t += step
            points.append((t, delta, speed))
        return points

    def verdict(self, clearing_time: float, step: float, longest: float = 20.0) -> dict:
        """Step the swing until it is decided: the angle turns back (stable) or passes the angle of no return (lost)."""
        t, delta, speed = 0.0, self.delta0, 0.0
        while t < clearing_time - 1e-12:
            dt = min(step, clearing_time - t)
            delta, speed = self.one_step(delta, speed, dt, True)
            t += dt
        at_clearing = delta
        while t < longest:
            if delta > self.limit:
                return {"stable": False, "clearing_angle": at_clearing, "largest_angle": None, "decided_at": t}
            before = delta
            delta, speed = self.one_step(delta, speed, step, False)
            t += step
            if speed <= 0.0:
                return {"stable": True, "clearing_angle": at_clearing, "largest_angle": max(before, delta), "decided_at": t}
        raise ValueError("the simulation did not decide whether the swing is stable; the clearing time is too close to the critical one")

    def simulated_critical_time(self, step: float) -> float:
        low, high = 0.0, 2.0 * self.critical_time()
        for _ in range(40):
            middle = 0.5 * (low + high)
            try:
                stable = self.verdict(middle, step)["stable"]
            except ValueError:      # too close to call: closer to the critical time than the simulation resolves
                break
            low, high = (middle, high) if stable else (low, middle)
        return 0.5 * (low + high)

    def row(self, clearing_time: float, step: float) -> dict:
        """One clearing time by the criterion and by the simulation."""
        angle = self.clearing_angle(clearing_time)
        largest = self.largest_angle(angle)
        a1 = self.accelerating_area(angle)
        available = self.decelerating_area(angle, self.limit) if angle < self.limit else 0.0
        sim = self.verdict(clearing_time, step)
        out = {
            "clearing_time": q(clearing_time, "s"),
            "clearing_angle": q(math.degrees(angle), "deg"),
            "accelerating_area": q(a1, "pu rad"),
            "decelerating_area_available": q(available, "pu rad"),
            "stable": largest is not None,
            "simulation": {"stable": sim["stable"], "clearing_angle": q(math.degrees(sim["clearing_angle"]), "deg"),
                           "decided_at": q(sim["decided_at"], "s")},
        }
        if largest is not None:
            out["largest_angle"] = q(math.degrees(largest), "deg")
            out["smallest_angle"] = q(math.degrees(self.smallest_angle(largest)), "deg")
        if sim["largest_angle"] is not None:
            out["simulation"]["largest_angle"] = q(math.degrees(sim["largest_angle"]), "deg")
        return out


def machine(power: float | None = None, power_factor: float = nd.G_POWER_FACTOR, terminal_voltage: float = nd.G_VOLTAGE,
            inertia_constant: float = nd.G_INERTIA_CONSTANT) -> Machine:
    """The checked model. The default power is the rated power of the generator set."""
    rated = nd.G_RATING * nd.G_POWER_FACTOR
    power = rated if power is None else power
    finite("the power", power, positive=True)
    require(power <= rated * (1.0 + 1e-9), f"the power must not exceed what the prime mover gives, {rated / 1e3:g} kW")
    finite("the power factor", power_factor, positive=True, most=1.0)
    finite("the terminal voltage", terminal_voltage, least=0.8, most=1.2)
    finite("the inertia constant", inertia_constant, positive=True, most=20.0)
    return Machine(power, power_factor, terminal_voltage, inertia_constant)


def analyse(power: float | None = None, power_factor: float = nd.G_POWER_FACTOR, terminal_voltage: float = nd.G_VOLTAGE,
            inertia_constant: float = nd.G_INERTIA_CONSTANT, clearing_time: float | None = None, step: float = 1e-3, sweep: bool = True) -> dict:
    m = machine(power, power_factor, terminal_voltage, inertia_constant)
    finite("the time step", step, least=1e-5, most=5e-3)
    if clearing_time is not None:
        finite("the clearing time", clearing_time, positive=True, most=1.0)
    stiffness = m.pmax * math.cos(m.delta0)                  # pu per rad: the synchronising coefficient
    natural = math.sqrt(m.gain * stiffness)                  # rad/s
    critical_angle, critical_time = m.critical_angle(), m.critical_time()
    millisecond = 1e-3
    below, above = math.floor(critical_time / millisecond) * millisecond, math.ceil(critical_time / millisecond) * millisecond
    simulated = m.simulated_critical_time(step)

    # A small swing: start a few degrees from the steady angle, no fault, and time one period.
    offset = math.radians(5.0)
    period = 2.0 * math.pi / natural
    small = m.swing(0.0, 1.5 * period, step, start=m.delta0 + offset)
    back = next(k for k in range(2, len(small)) if small[k - 1][2] < 0.0 <= small[k][2])        # the speed turns upward: half a period
    half = small[back - 1][0] + step * (-small[back - 1][2]) / (small[back][2] - small[back - 1][2])
    simulated_period = 2.0 * half

    result = {
        **header(MODEL, "numerical-simulation", ASSUMED, LIMITATIONS),
        "inputs": {"power": q(m.pm * nd.S_BASE, "W"), "power_factor": q(power_factor, "1"), "terminal_voltage": q(terminal_voltage, "pu"),
                   "inertia_constant": q(inertia_constant, "s"), "step": q(step, "s")},
        "model": {
            "x_machine": q(m.x_machine, "pu"), "x_transformer": q(m.x_transformer, "pu"), "x_grid": q(m.x_grid, "pu"), "x_total": q(m.x, "pu"),
            "inertia_constant_common_base": q(m.h, "s"), "kinetic_energy": q(m.h * nd.S_BASE, "J"),
            "synchronous_speed": q(m.omega, "rad/s"), "mechanical_power": q(m.pm, "pu"),
            "acceleration_during_fault": q(math.degrees(m.gain * m.pm), "deg/s^2"),
        },
        "before_fault": {
            "current": cq(m.current, "pu"), "emf": cq(m.emf, "pu"), "source": cq(m.source, "pu"),
            "power_angle": q(math.degrees(m.delta0), "deg"), "largest_power": q(m.pmax, "pu"), "largest_power_watts": q(m.pmax * nd.S_BASE, "W"),
            "synchronising_coefficient": q(stiffness, "pu/rad"), "swing_frequency": q(natural / (2.0 * math.pi), "Hz"), "swing_period": q(period, "s"),
        },
        "criterion": {
            "angle_of_no_return": q(math.degrees(m.limit), "deg"),
            "critical_angle": q(math.degrees(critical_angle), "deg"), "critical_time": q(critical_time, "s"),
            "accelerating_area": q(m.accelerating_area(critical_angle), "pu rad"),
            "decelerating_area": q(m.decelerating_area(critical_angle, m.limit), "pu rad"),
        },
        "simulation": {
            "method": METHOD, "step": q(step, "s"), "damping": "none",
            "critical_time": q(simulated, "s"), "difference_from_criterion": q(simulated - critical_time, "s"),
            "just_below": {"clearing_time": q(below, "s"), "stable": m.verdict(below, step)["stable"]},
            "just_above": {"clearing_time": q(above, "s"), "stable": m.verdict(above, step)["stable"]},
            "small_swing": {"offset": q(math.degrees(offset), "deg"), "period": q(simulated_period, "s"), "frequency": q(1.0 / simulated_period, "Hz"),
                            "period_of_the_linear_formula": q(period, "s")},
        },
    }
    if sweep:
        result["against_clearing_time"] = [m.row(value, step) for value in CLEARING_TIMES]
    if clearing_time is not None:
        result["case"] = m.row(clearing_time, step)

    # ---- validation
    rows = result.get("against_clearing_time", []) + ([result["case"]] if clearing_time is not None else [])
    checks = {
        "power_angle_relation_returns_the_power": math.isclose(m.pe(m.delta0), m.pm, rel_tol=1e-12),
        "areas_equal_at_the_critical_angle": math.isclose(m.accelerating_area(critical_angle), m.decelerating_area(critical_angle, m.limit), rel_tol=1e-9),
        "critical_time_gives_the_critical_angle": math.isclose(m.clearing_angle(critical_time), critical_angle, rel_tol=1e-12),
        "stable_just_below_the_critical_time": result["simulation"]["just_below"]["stable"] is True,
        "lost_just_above_the_critical_time": result["simulation"]["just_above"]["stable"] is False,
        "simulated_critical_time_agrees": abs(simulated - critical_time) < 1e-4,
        "small_swing_has_the_period_of_the_formula": abs(simulated_period / period - 1.0) < 0.01,
        "rows_agree_on_the_verdict": all(row["stable"] == row["simulation"]["stable"] for row in rows),
        "rows_agree_on_the_clearing_angle": all(abs(v(row["clearing_angle"]) - v(row["simulation"]["clearing_angle"])) < 1e-6 for row in rows),
        "rows_agree_on_the_largest_angle": all(abs(v(row["largest_angle"]) - v(row["simulation"]["largest_angle"])) < 0.1 for row in rows if row["stable"]),
    }
    require(all(checks.values()), f"a validation check of the lab failed: {checks}")
    result["checks"] = checks
    return result


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--power", type=float, default=None, help="active power at bus 2 in W (default: the rated power of the generator set)")
    parser.add_argument("--power-factor", type=float, default=nd.G_POWER_FACTOR, help="power factor at bus 2 before the fault, lagging (default: %(default)s)")
    parser.add_argument("--terminal-voltage", type=float, default=nd.G_VOLTAGE, help="voltage of bus 2 before the fault in per unit (default: %(default)s)")
    parser.add_argument("--inertia-constant", type=float, default=nd.G_INERTIA_CONSTANT, help="inertia constant in s on the rating of G (default: %(default)s)")
    parser.add_argument("--clearing-time", type=float, default=None, help="also report this clearing time in s (default: none)")
    parser.add_argument("--step", type=float, default=1e-3, help="time step of the simulation in s (default: %(default)s)")
    parser.add_argument("--no-sweep", action="store_true", help="skip the rows against the clearing time")
    args = parser.parse_args()
    return analyse(args.power, args.power_factor, args.terminal_voltage, args.inertia_constant, args.clearing_time, args.step, sweep=not args.no_sweep)


if __name__ == "__main__":
    run_cli(main)
