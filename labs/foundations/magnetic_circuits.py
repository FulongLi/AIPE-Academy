"""Lab - Magnetic circuits, inductance and saturation: an inductor designed on a gapped core.

Purpose
    The ampere-turns of a winding drive a flux through the reluctance of the core and of its air
    gap, as a voltage drives a current through resistances in series. The script designs the
    inductor of a small converter on a core: least number of turns, required reluctance, length of
    the gap, peak flux density and where the energy is stored. It then lets the core saturate
    and steps the current of the inductor under a constant voltage.

Inputs (SI units)
    --inductance    L in H (default 150e-6)
    --current       average current in A (default 2.5)
    --ripple        peak-to-peak ripple of the current in A (default 0.4)
    --turns         turns of the winding (default 30)
    --area          cross-section of the core and of the gap in m^2 (default 50e-6; assumed)
    --path-length   length of the path through the core in m (default 0.08; assumed)
    --permeability  relative permeability of the core far below saturation (default 2000; assumed)
    --saturation    saturation flux density of the core in T (default 0.35; assumed)
    --voltage       constant voltage across the inductor for the stepped current, in V (default 12)
    --stop-current  current at which the stepped run ends, in A (default 10)

Assumptions
    One closed path of constant cross-section with one air gap; the flux crosses the gap on the
    cross-section of the core (no fringing) and all of it links every turn (no leakage). The design
    uses a linear core. The saturating core follows B = B_sat tanh((mu - mu_0) H / B_sat) + mu_0 H, a
    simple smooth curve that is assumed: it starts with the permeability mu and ends with that of air, with no hysteresis and no loss. The core and all its figures are
    assumed and describe no product.

Outputs (JSON)
    design          peak current, least turns, reluctances of core and gap, gap length, peak flux
                    density and its margin to saturation, the same core without a gap
    energy          (1/2) L i^2 at the peak current and its parts in the core and in the gap
    against_gap     inductance and peak flux density for several gap lengths, turns unchanged
    saturation      the curve of the core, the inductance against the current, and the current
                    under a constant voltage beside the straight ramp of the linear inductor

Validation performed by the script
    The inductance N^2 / reluctance equals the flux linkage per ampere found by solving the field
    equations of core and gap; the energies of core and gap add up to (1/2) L i^2; the current
    found by stepping Faraday's law through the saturating core equals the current found from
    the flux linkage v t directly.

Limits
    A calculation on a model, not a measurement. No fringing, no leakage, no core loss, no winding
    loss, no hysteresis, no temperature.

Reproduce
    python labs/foundations/magnetic_circuits.py
    python labs/foundations/magnetic_circuits.py --turns 24
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import foundation_core as fc  # noqa: E402

MODEL = "aipe-academy-magnetic-circuits-1"
MU_0 = 4e-7 * math.pi  # permeability of free space in H/m
GAPS = (0.05e-3, 0.1e-3, 0.2e-3, 0.5e-3, 0.7e-3, 1.0e-3)  # gap lengths shown beside the designed one, in m
STEPS = 4000


def whole(name: str, value: float) -> int:
    if fc.positive(name, value) != int(value):
        raise ValueError(f"{name} must be a whole number, got {value!r}")
    return int(value)


class Core:
    """One path of core and gap. `saturating` chooses the curve of the core material."""

    def __init__(self, turns: int, area: float, path: float, mu_r: float, b_sat: float, gap: float, saturating: bool):
        self.n, self.area, self.path, self.mu, self.b_sat, self.gap, self.saturating = turns, area, path, MU_0 * mu_r, b_sat, gap, saturating

    def b(self, h: float) -> float:
        """Flux density of the core material at the field strength h."""
        return self.b_sat * math.tanh((self.mu - MU_0) * h / self.b_sat) + MU_0 * h if self.saturating else self.mu * h

    def slope(self, h: float) -> float:
        """dB/dH of the core material: its permeability for a small change."""
        if not self.saturating:
            return self.mu
        x = (self.mu - MU_0) * h / self.b_sat
        return ((self.mu - MU_0) / math.cosh(x) ** 2 if x < 300.0 else 0.0) + MU_0

    def current(self, h: float) -> float:
        """Ampere's law round the path: N i = H l in the core plus (B / mu_0) g in the gap."""
        return (h * self.path + self.b(h) * self.gap / MU_0) / self.n

    def linkage(self, h: float) -> float:
        return self.n * self.area * self.b(h)

    def inductance(self, h: float) -> float:
        """Inductance for a small change of current: N^2 over the reluctance at that point."""
        return self.n * self.n * self.area / (self.path / self.slope(h) + self.gap / MU_0)

    def solve(self, function, target: float) -> float:
        """The field strength in the core at which a rising function of it reaches the target (bisection)."""
        low, high = 0.0, 1.0
        while function(high) < target:
            high *= 2.0
            if high > 1e12:
                raise ValueError("internal check failed: the field equations have no solution")
        for _ in range(200):
            mid = 0.5 * (low + high)
            if function(mid) < target:
                low = mid
            else:
                high = mid
        return 0.5 * (low + high)


def run_under_voltage(core: Core, v: float, until: float) -> float:
    """Field strength in the core after a time with a constant voltage, by stepping N A dB/dt = v (fourth-order steps)."""
    def rate(h: float) -> float:
        return v / (core.n * core.area * core.slope(h))
    dt, h = until / STEPS, 0.0
    for _ in range(STEPS):
        k1 = rate(h)
        k2 = rate(h + 0.5 * dt * k1)
        k3 = rate(h + 0.5 * dt * k2)
        k4 = rate(h + dt * k3)
        h += dt * (k1 + 2.0 * k2 + 2.0 * k3 + k4) / 6.0
    return h


def analyse(l: float = 150e-6, i_dc: float = 2.5, ripple: float = 0.4, turns: float = 30, area: float = 50e-6, path: float = 0.08,
            mu_r: float = 2000.0, b_sat: float = 0.35, v: float = 12.0, i_stop: float = 10.0) -> dict:
    for name, value in (("inductance", l), ("current", i_dc), ("ripple", ripple), ("area", area), ("path-length", path),
                        ("permeability", mu_r), ("saturation", b_sat), ("voltage", v), ("stop-current", i_stop)):
        fc.positive(name, value)
    n = whole("turns", turns)
    if mu_r < 1.0:
        raise ValueError("permeability must be at least 1, the value of air")
    i_peak = i_dc + 0.5 * ripple
    if i_stop <= i_peak:
        raise ValueError("stop-current must be above the peak current")
    needed = n * n / l
    r_core = path / (MU_0 * mu_r * area)
    if r_core >= needed:
        raise ValueError(f"with {n} turns the core alone, without any gap, gives only {1e6 * n * n / r_core:.1f} uH: use more turns")
    r_gap = needed - r_core
    gap = r_gap * MU_0 * area
    b_peak = l * i_peak / (n * area)
    least_turns = l * i_peak / (b_sat * area)

    linear = Core(n, area, path, mu_r, b_sat, gap, saturating=False)
    h_peak = linear.solve(linear.current, i_peak)
    by_linkage = linear.linkage(h_peak) / i_peak
    if abs(by_linkage - l) > 1e-9 * l or abs(linear.b(h_peak) - b_peak) > 1e-9 * b_peak:
        raise ValueError("internal check failed: N^2 / reluctance is not the flux linkage per ampere of the field solution")
    total = 0.5 * l * i_peak * i_peak
    in_core = 0.5 * b_peak * h_peak * area * path
    in_gap = 0.5 * b_peak * b_peak / MU_0 * area * gap
    if abs(in_core + in_gap - total) > 1e-9 * total:
        raise ValueError("internal check failed: the energies in core and gap do not add up to (1/2) L i^2")

    def at_gap(g: float) -> dict:
        reluctance = r_core + g / (MU_0 * area)
        inductance = n * n / reluctance
        peak = inductance * i_peak / (n * area)
        return {"gap": fc.q(g, "m"), "reluctance": fc.q(reluctance, "A/Wb"), "inductance": fc.q(inductance, "H"),
                "peak_flux_density": fc.q(peak, "T"), "margin_to_saturation": fc.q(b_sat - peak, "T"), "below_saturation": peak < b_sat}

    gaps = sorted({round(g, 9) for g in GAPS if abs(g - gap) > 0.02e-3} | {gap})
    widest = max(gaps)

    real = Core(n, area, path, mu_r, b_sat, gap, saturating=True)
    h_stop = real.solve(real.current, i_stop)
    t_stop = real.linkage(h_stop) / v
    stepped = real.current(run_under_voltage(real, v, t_stop))
    if abs(stepped - i_stop) > 1e-4 * i_stop:
        raise ValueError("internal check failed: the stepped current disagrees with the current found from the flux linkage")

    def at_time(t: float) -> dict:
        h = real.solve(real.linkage, v * t) if t > 0.0 else 0.0
        return {"time": fc.q(t, "s"), "current": fc.q(real.current(h), "A"), "linear_current": fc.q(v * t / l, "A"),
                "flux_density": fc.q(real.b(h), "T"), "inductance": fc.q(real.inductance(h), "H")}

    def at_current(i: float) -> dict:
        h = real.solve(real.current, i) if i > 0.0 else 0.0
        return {"current": fc.q(i, "A"), "flux_density": fc.q(real.b(h), "T"), "inductance": fc.q(real.inductance(h), "H")}

    h_half = real.solve(lambda h: -real.inductance(h), -0.5 * l)
    t_peak_linear = l * i_peak / v
    h_knee = 4.0 * b_sat / real.mu  # the curve of the material is drawn up to four times the field at which the straight line reaches B_sat
    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"inductance": fc.q(l, "H"), "current": fc.q(i_dc, "A"), "ripple": fc.q(ripple, "A"), "turns": fc.q(n, "1"),
                   "area": fc.q(area, "m^2"), "path_length": fc.q(path, "m"), "relative_permeability": fc.q(mu_r, "1"),
                   "saturation_flux_density": fc.q(b_sat, "T"), "voltage": fc.q(v, "V"), "stop_current": fc.q(i_stop, "A")},
        "design": {
            "peak_current": fc.q(i_peak, "A"), "least_turns": fc.q(least_turns, "1"), "turns": fc.q(n, "1"),
            "ampere_turns_at_the_peak": fc.q(n * i_peak, "A"),
            "reluctance_needed": fc.q(needed, "A/Wb"), "core_reluctance": fc.q(r_core, "A/Wb"), "gap_reluctance": fc.q(r_gap, "A/Wb"),
            "gap_share_of_the_reluctance": fc.q(r_gap / needed, "1"), "gap_to_core_reluctance": fc.q(r_gap / r_core, "1"),
            "gap_length": fc.q(gap, "m"), "inductance": fc.q(n * n / needed, "H"), "inductance_from_flux_linkage": fc.q(by_linkage, "H"),
            "peak_flux": fc.q(b_peak * area, "Wb"), "peak_flux_density": fc.q(b_peak, "T"),
            "margin_to_saturation": fc.q(b_sat - b_peak, "T"), "share_of_saturation": fc.q(b_peak / b_sat, "1"),
            "below_saturation": b_peak < b_sat,
            "without_a_gap": {"inductance": fc.q(n * n / r_core, "H"), "peak_flux_density_of_the_linear_model": fc.q(n * i_peak / (r_core * area), "T"),
                              "current_at_saturation": fc.q(b_sat * area * r_core / n, "A")},
        },
        "energy": {"at_the_peak_current": fc.q(total, "J"), "in_the_core": fc.q(in_core, "J"), "in_the_gap": fc.q(in_gap, "J"),
                   "share_in_the_gap": fc.q(in_gap / total, "1"), "core_volume": fc.q(area * path, "m^3"), "gap_volume": fc.q(area * gap, "m^3")},
        "against_gap": [at_gap(g) for g in gaps],
        "gap_curve": [at_gap(widest * (0.03 + 0.97 * k / 120)) for k in range(121)],
        "saturation": {
            "model": "B = B_sat tanh((mu - mu_0) H / B_sat) + mu_0 H (assumed; no hysteresis)",
            "material_curve": [{"field_strength": fc.q(h_knee * k / 80, "A/m"), "flux_density": fc.q(real.b(h_knee * k / 80), "T"),
                                "linear_flux_density": fc.q(real.mu * h_knee * k / 80, "T")} for k in range(81)],
            "field_strength_where_the_line_reaches_saturation": fc.q(b_sat / real.mu, "A/m"),
            "at_no_current": at_current(0.0), "at_the_peak_current": at_current(i_peak),
            "inductance_halved": {"current": fc.q(real.current(h_half), "A"), "flux_density": fc.q(real.b(h_half), "T"),
                                  "inductance": fc.q(real.inductance(h_half), "H")},
            "inductance_against_current": [at_current(i_stop * k / 100) for k in range(101)],
            "saturated_inductance": fc.q(n * n * area * MU_0 / (path + gap), "H"),
            "under_constant_voltage": {
                "voltage": fc.q(v, "V"), "linear_ramp_reaches_the_peak_current_after": fc.q(t_peak_linear, "s"),
                "at_that_time": at_time(t_peak_linear),
                "stop": {**at_time(t_stop), "stepped_current": fc.q(stepped, "A")},
                "curve": [at_time(t_stop * k / 200) for k in range(201)],
            },
        },
        "assumptions": ["One closed path of constant cross-section with one air gap; no fringing and no leakage.",
                        "The design uses a linear core; the saturating core follows an assumed smooth curve without hysteresis.",
                        "The core and its figures are assumed and describe no product."],
        "limitations": ["A calculation on a model, not a measurement.",
                        "No fringing, no leakage, no core loss, no winding loss, no hysteresis and no temperature."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--inductance", type=float, default=150e-6, help="L in H (default: %(default)s)")
    parser.add_argument("--current", type=float, default=2.5, help="average current in A (default: %(default)s)")
    parser.add_argument("--ripple", type=float, default=0.4, help="peak-to-peak ripple in A (default: %(default)s)")
    parser.add_argument("--turns", type=float, default=30, help="turns of the winding (default: %(default)s)")
    parser.add_argument("--area", type=float, default=50e-6, help="cross-section in m^2 (default: %(default)s)")
    parser.add_argument("--path-length", type=float, default=0.08, help="path through the core in m (default: %(default)s)")
    parser.add_argument("--permeability", type=float, default=2000.0, help="relative permeability of the core (default: %(default)s)")
    parser.add_argument("--saturation", type=float, default=0.35, help="saturation flux density in T (default: %(default)s)")
    parser.add_argument("--voltage", type=float, default=12.0, help="constant voltage for the stepped current in V (default: %(default)s)")
    parser.add_argument("--stop-current", type=float, default=10.0, help="current at which the stepped run ends in A (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.inductance, args.current, args.ripple, args.turns, args.area, args.path_length, args.permeability,
                   args.saturation, args.voltage, args.stop_current)


if __name__ == "__main__":
    fc.run_cli(main)
