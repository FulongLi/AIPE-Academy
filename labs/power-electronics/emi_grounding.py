"""Lab - Grounding and shielding: where the current of a jumping node returns.

Purpose
    The switch node of the 800 V inverter leg jumps, and every capacitance from it to something
    else carries i = C dv/dt. That current returns to its source. Compute how large it is for
    three stray capacitances (device tab to heat sink, isolation barrier of the gate driver,
    load cable to its screen), which way it returns when a capacitor near the source offers a
    local path, what it does to a signal that shares a conductor with it, what a star lead and
    a plane path present to it over frequency, what a shield does when it is tied to the right
    and to the wrong potential, and what a magnetic field induces in a signal loop.

Inputs (SI units)
    --c-return        capacitance from the DC link to the chassis, in F (default 4.7e-9)
    --pad-thickness   thickness of the insulator between device tab and heat sink, in m (default 0.2e-3)
    --shared-length   length of signal-reference trace shared with the barrier current, in m (default 0.010)
    --star-length     length of the star lead and of the plane path compared with it, in m (default 0.100)
    --dv-dt           steepest slope of the switch node in V/s (default: the circuit model of
                      labs/power-electronics/gate_drive_high_side.py, about 40e9)

Assumptions
    The switch node, the barrier capacitances, the load current and the current slope are those
    of the inverter's device and gate-drive labs. Everything else is assumed and listed under
    "assumed" in the output (ASSUMED below); it describes no product and is taken from no
    standard. The edge is a smooth step, half a period of a cosine, whose steepest slope is
    that of the circuit model, so every capacitive current is half a sine wave. Capacitances
    are parallel plates without fringing. The supply is a resistance to earth; neither return
    path of the chassis current has inductance. Inductance of a trace alone: the partial
    self-inductance of a straight flat conductor; of a path in a plane: that of a pair of wide
    conductors, width much larger than spacing. Resistances at DC, without skin effect.

Outputs (JSON)
    edge                  swing, steepest slope, duration and equivalent frequency of the modelled edge
    capacitances          each stray capacitance with its peak current and its charge per edge
    local_return          the chassis current with the chosen return capacitor: time constant, peak
                          current through the earth conductor, share kept local, corner frequency;
                          the same without a capacitor, and for the steps of the lesson's figure
    shared_conductor      voltage the barrier current raises along a shared piece of trace, against
                          the signal of a current-sense shunt, for several lengths
    star_and_plane        resistance, inductance and impedance over frequency of a star lead and of
                          a plane path of the same length, the frequency above which each is an inductor,
                          the voltage the barrier current raises across each, and the voltage the load
                          current would raise across the plane path if it were allowed to share it
    shield                current into the heat sink without a shield in the insulator, with a shield tied
                          to the DC link and with a shield tied to the heat sink
    magnetic              mutual inductance and induced voltage of a signal loop beside the
                          commutating conductors, against the spacing of its two wires

Validation performed by the script
    The closed form of the chassis voltage is compared with a Runge-Kutta integration of the same
    circuit; the charge that leaves through the earth conductor equals the stray capacitance
    times the swing, whatever the return capacitor; the peak voltage along the shared trace
    found from the formula equals the largest value of R i + L di/dt over the edge.

Limits
    A calculation on lumped elements with assumed geometry, not a measurement. Real paths have
    inductance and resonances, the real edge is not a cosine, and stray capacitances of a built
    converter are found by measuring. Not compliance guidance for safety or EMC.

Reproduce
    python labs/power-electronics/emi_grounding.py
    python labs/power-electronics/emi_grounding.py --c-return 47e-9
    python labs/power-electronics/emi_grounding.py --shared-length 0.002 --star-length 0.05
"""
from __future__ import annotations

import argparse
import math

import device_core as dev
import gate_drive_high_side as high
import loss_core as lc

MODEL = "emi-grounding-v1"
EPS0 = 8.8541878128e-12   # F/m
MU0 = 4e-7 * math.pi      # H/m

# Assumed values: of usual size, describing no product and taken from no standard.
PAD_AREA = 200e-6          # m^2, area of the device tab that faces the heat sink
PAD_THICKNESS = 0.2e-3     # m, insulator between tab and heat sink
PAD_PERMITTIVITY = 4.0     # relative permittivity of the insulator
CABLE_CAPACITANCE = 100e-12  # F/m, one phase conductor of the load cable to its screen
CABLE_LENGTH = 1.0         # m
R_SUPPLY = 25.0            # Ohm, what the supply lines together present to earth at high frequency
C_RETURN = 4.7e-9          # F, capacitors from the DC-link rails to the chassis, together
C_RETURN_STEPS = (0.1e-9, 0.22e-9, 0.47e-9, 1e-9, 2.2e-9, 4.7e-9, 10e-9, 22e-9, 47e-9)
R_SHUNT = 2e-3             # Ohm, current-sense shunt in the phase
RHO_COPPER = 1.72e-8       # Ohm m, copper at room temperature
FOIL = 35e-6               # m, copper thickness of the board
TRACE_WIDTH = 0.5e-3       # m, a signal-reference trace
SHARED_LENGTH = 10e-3      # m, piece of that trace which the barrier current shares with the sense signal
STAR_LENGTH = 100e-3       # m, a star lead, and the plane path compared with it
PLANE_WIDTH = 20e-3        # m, width of plane the return current uses
PLANE_SPACING = 0.2e-3     # m, from the plane to the conductor above it
SHIELD_LEAD = 10e-9        # H, connection of the shield in the insulator to the DC link
LOOP_LENGTH = 30e-3        # m, length of the signal loop that runs beside the commutating conductors
LOOP_DISTANCE = 20e-3      # m, from the nearer commutating conductor to the nearer signal wire
SOURCE_SPACING = 5e-3      # m, between the outgoing and the returning commutating conductor
LOOP_SPACINGS = (0.2e-3, 0.5e-3, 1e-3, 2e-3, 5e-3, 10e-3)   # m, between the two signal wires
SHARED_LENGTHS = (1e-3, 2e-3, 3e-3, 5e-3, 7.5e-3, 10e-3, 15e-3, 20e-3, 25e-3, 30e-3)   # m

ASSUMED = [
    {"name": "pad_area", "value": PAD_AREA, "unit": "m^2", "what": "area of the device tab facing the heat sink"},
    {"name": "pad_thickness", "value": PAD_THICKNESS, "unit": "m", "what": "insulator between tab and heat sink"},
    {"name": "pad_relative_permittivity", "value": PAD_PERMITTIVITY, "unit": "1", "what": "insulator material"},
    {"name": "cable_capacitance_per_metre", "value": CABLE_CAPACITANCE, "unit": "F/m", "what": "one phase conductor to the cable screen"},
    {"name": "cable_length", "value": CABLE_LENGTH, "unit": "m", "what": "load cable"},
    {"name": "supply_resistance_to_earth", "value": R_SUPPLY, "unit": "Ohm", "what": "the supply lines together, at high frequency"},
    {"name": "return_capacitance", "value": C_RETURN, "unit": "F", "what": "DC-link rails to chassis, together"},
    {"name": "shunt_resistance", "value": R_SHUNT, "unit": "Ohm", "what": "current-sense shunt in the phase"},
    {"name": "copper_resistivity", "value": RHO_COPPER, "unit": "Ohm m", "what": "at room temperature"},
    {"name": "copper_thickness", "value": FOIL, "unit": "m", "what": "board copper"},
    {"name": "trace_width", "value": TRACE_WIDTH, "unit": "m", "what": "signal-reference trace and star lead"},
    {"name": "shared_length", "value": SHARED_LENGTH, "unit": "m", "what": "trace shared by barrier current and sense signal"},
    {"name": "star_length", "value": STAR_LENGTH, "unit": "m", "what": "star lead and plane path"},
    {"name": "plane_width", "value": PLANE_WIDTH, "unit": "m", "what": "width of plane the return current uses"},
    {"name": "plane_spacing", "value": PLANE_SPACING, "unit": "m", "what": "plane to the conductor above it"},
    {"name": "shield_lead_inductance", "value": SHIELD_LEAD, "unit": "H", "what": "shield in the insulator to the DC link"},
    {"name": "loop_length", "value": LOOP_LENGTH, "unit": "m", "what": "signal loop beside the commutating conductors"},
    {"name": "loop_distance", "value": LOOP_DISTANCE, "unit": "m", "what": "nearer commutating conductor to nearer signal wire"},
    {"name": "source_spacing", "value": SOURCE_SPACING, "unit": "m", "what": "between the two commutating conductors"},
]

q = dev.q


def plate_capacitance(area: float, spacing: float, permittivity: float = 1.0) -> float:
    """Parallel plates without fringing, in F."""
    return EPS0 * permittivity * area / spacing


def trace_inductance(length: float, width: float = TRACE_WIDTH, thickness: float = FOIL) -> float:
    """Partial self-inductance of a straight flat conductor, in H; an estimate for a length of several widths."""
    return MU0 * length / (2.0 * math.pi) * (math.log(2.0 * length / (width + thickness)) + 0.5)


def trace_resistance(length: float, width: float = TRACE_WIDTH, thickness: float = FOIL) -> float:
    return RHO_COPPER * length / (width * thickness)


def pair_inductance(length: float, width: float = PLANE_WIDTH, spacing: float = PLANE_SPACING) -> float:
    """Loop inductance of two wide conductors one above the other, in H; for a width much larger than the spacing."""
    return MU0 * spacing * length / width


def impedance(resistance: float, inductance: float, frequency: float) -> float:
    return math.hypot(resistance, 2.0 * math.pi * frequency * inductance)


def mutual_inductance(spacing: float, length: float = LOOP_LENGTH, distance: float = LOOP_DISTANCE, source: float = SOURCE_SPACING) -> float:
    """Between a long pair of conductors carrying a current out and back and a rectangular loop in their plane, in H."""
    out = math.log((distance + spacing) / distance)
    back = math.log((distance + source + spacing) / (distance + source))
    return MU0 * length / (2.0 * math.pi) * (out - back)


class Edge:
    """The switch node as half a period of a cosine: v = V/2 (1 - cos(w t)) for 0 <= t <= T, slope S sin(w t)."""

    def __init__(self, swing: float, slope: float):
        self.swing, self.slope = swing, slope
        self.duration = math.pi * swing / (2.0 * slope)
        self.omega = math.pi / self.duration
        self.frequency = 1.0 / (2.0 * self.duration)

    def voltage(self, t: float) -> float:
        if t <= 0.0:
            return 0.0
        return self.swing if t >= self.duration else 0.5 * self.swing * (1.0 - math.cos(self.omega * t))

    def rate(self, t: float) -> float:
        return self.slope * math.sin(self.omega * t) if 0.0 <= t <= self.duration else 0.0


class LocalReturn:
    """Chassis current of one edge: the stray capacitance feeds a node from which a capacitor leads back to the
    DC link and a resistance leads through the earth conductor and the supply."""

    def __init__(self, edge: Edge, c_stray: float, c_return: float, r_supply: float = R_SUPPLY):
        self.edge, self.c_stray, self.c_return, self.r = edge, c_stray, c_return, r_supply
        self.tau = r_supply * (c_stray + c_return)
        self.gain = c_stray / (c_stray + c_return)

    def node_voltage(self, t: float) -> float:
        """Closed form of (Cs + Cy) v' + v/R = Cs dv_sw/dt with v(0) = 0."""
        e, tau = self.edge, self.tau
        if t <= 0.0:
            return 0.0
        wt = e.omega * tau
        scale = self.gain * e.slope * tau / (1.0 + wt * wt)
        inside = min(t, e.duration)
        value = scale * (math.sin(e.omega * inside) - wt * math.cos(e.omega * inside) + wt * math.exp(-inside / tau))
        return value if t <= e.duration else value * math.exp(-(t - e.duration) / tau)

    def earth_current(self, t: float) -> float:
        return self.node_voltage(t) / self.r

    def local_current(self, t: float) -> float:
        """Through the return capacitor: Cy times the rate of change of the node voltage."""
        return self.c_return * (self.gain * self.edge.rate(t) - self.node_voltage(t) / self.tau)

    def peak(self) -> tuple[float, float]:
        """Time and value of the largest current through the earth conductor (it rises, then falls)."""
        e = self.edge
        rate = lambda t: self.gain * e.rate(t) - self.node_voltage(t) / self.tau
        low, high_ = 0.0, e.duration
        if rate(high_) >= 0.0:
            return high_, self.earth_current(high_)
        low = 1e-6 * e.duration
        for _ in range(80):
            mid = 0.5 * (low + high_)
            if rate(mid) > 0.0:
                low = mid
            else:
                high_ = mid
        return low, self.earth_current(low)

    def integrated(self, steps: int = 4000) -> tuple[float, float]:
        """Runge-Kutta integration of the same circuit over the edge: peak earth current and charge through the
        earth conductor, the tail after the edge included."""
        e, h = self.edge, self.edge.duration / steps
        f = lambda t, v: self.gain * e.rate(t) - v / self.tau
        v, t, peak, charge = 0.0, 0.0, 0.0, 0.0
        for _ in range(steps):
            k1 = f(t, v)
            k2 = f(t + h / 2, v + h * k1 / 2)
            k3 = f(t + h / 2, v + h * k2 / 2)
            k4 = f(t + h, v + h * k3)
            new = v + h * (k1 + 2 * k2 + 2 * k3 + k4) / 6
            charge += h * (v + new) / (2.0 * self.r)
            v, t = new, t + h
            peak = max(peak, v / self.r)
        return peak, charge + v * self.tau / self.r

    def row(self) -> dict:
        t_peak, peak = self.peak()
        injected = self.c_stray * self.edge.slope
        return {
            "return_capacitance": q(self.c_return, "F"), "time_constant": q(self.tau, "s"),
            "corner_frequency": q(1.0 / (2.0 * math.pi * self.tau), "Hz"),
            "peak_earth_current": q(peak, "A"), "time_of_peak": q(t_peak, "s"),
            "share_kept_local": q(1.0 - peak / injected, "1"),
            "charge_through_earth": q(self.c_stray * self.edge.swing, "C"),
        }

    def waveform(self, end: float, points: int = 200) -> list[tuple[float, float, float]]:
        """(time, earth current, local current) from zero to end, for the figure."""
        return [(end * k / points, self.earth_current(end * k / points), self.local_current(end * k / points)) for k in range(points + 1)]


def switch_node() -> dict:
    """Swing, slope and barrier capacitances as the high-side gate-drive lab holds them."""
    result = high.analyse()
    return {"swing": result["switch_node"]["swing"]["value"], "slope": result["switch_node"]["steepest_dv_dt"]["value"],
            "c_isolator": result["isolated"]["barrier_capacitance_signal_isolator"]["value"],
            "c_supply": result["isolated"]["barrier_capacitance_supply"]["value"]}


def analyse(c_return: float = C_RETURN, pad_thickness: float = PAD_THICKNESS, shared_length: float = SHARED_LENGTH,
            star_length: float = STAR_LENGTH, dv_dt: float | None = None) -> dict:
    c_return = dev.non_negative("c_return", c_return)
    pad_thickness = dev.positive("pad_thickness", pad_thickness)
    shared_length, star_length = dev.positive("shared_length", shared_length), dev.positive("star_length", star_length)
    for name, length in (("shared_length", shared_length), ("star_length", star_length)):
        if length < 2.0 * TRACE_WIDTH:
            raise ValueError(f"{name} must be at least {2.0 * TRACE_WIDTH} m, twice the trace width: the inductance formula is for a long conductor")
    node = switch_node()
    slope = node["slope"] if dv_dt is None else dev.positive("dv_dt", dv_dt)
    edge = Edge(node["swing"], slope)

    # --- the capacitances that the node drives
    c_tab = plate_capacitance(PAD_AREA, pad_thickness, PAD_PERMITTIVITY)
    c_cable = CABLE_CAPACITANCE * CABLE_LENGTH
    c_barrier = node["c_isolator"] + node["c_supply"]
    c_chassis = c_tab + c_cable

    def capacitance(value: float, into: str) -> dict:
        return {"capacitance": q(value, "F"), "peak_current": q(value * slope, "A"), "charge_per_edge": q(value * edge.swing, "C"), "flows_into": into}

    # --- the chassis current and its two ways back
    chosen, without = LocalReturn(edge, c_chassis, c_return), LocalReturn(edge, c_chassis, 0.0)
    for case in (chosen, without):
        peak_rk, charge_rk = case.integrated()
        if abs(peak_rk - case.peak()[1]) > 1e-6 * c_chassis * slope:
            raise ValueError("internal check failed: the closed form of the earth current disagrees with its integration")
        if abs(charge_rk - c_chassis * edge.swing) > 1e-6 * c_chassis * edge.swing:
            raise ValueError("internal check failed: the charge through the earth conductor is not the stray capacitance times the swing")

    # --- a conductor shared with the barrier current
    i_barrier = c_barrier * slope
    signal = R_SHUNT * dev.I_LOAD

    def shared(length: float) -> dict:
        r, l = trace_resistance(length), trace_inductance(length)
        resistive, inductive = r * i_barrier, l * edge.omega * i_barrier
        error = math.hypot(resistive, inductive)
        return {"length": q(length, "m"), "resistance": q(r, "Ohm"), "inductance": q(l, "H"), "resistive_voltage": q(resistive, "V"),
                "inductive_voltage": q(inductive, "V"), "error_voltage": q(error, "V"), "error_over_signal": q(error / signal, "1")}

    at_length = shared(shared_length)
    r_sh, l_sh = at_length["resistance"]["value"], at_length["inductance"]["value"]
    scanned = max(abs(r_sh * i_barrier * math.sin(edge.omega * t) + l_sh * i_barrier * edge.omega * math.cos(edge.omega * t))
                  for t in (edge.duration * k / 20000 for k in range(20001)))
    if abs(scanned - at_length["error_voltage"]["value"]) > 1e-6 * at_length["error_voltage"]["value"]:
        raise ValueError("internal check failed: the peak voltage along the shared trace is not the largest value of R i + L di/dt")
    low, top = 2.0 * TRACE_WIDTH, 1.0
    if shared(low)["error_voltage"]["value"] < signal < shared(top)["error_voltage"]["value"]:
        for _ in range(80):
            mid = 0.5 * (low + top)
            low, top = (mid, top) if shared(mid)["error_voltage"]["value"] < signal else (low, mid)
        equal_length = q(low, "m")
    else:
        equal_length = None

    # --- a star lead against a path in a plane
    r_star, l_star = trace_resistance(star_length), trace_inductance(star_length)
    r_plane, l_plane = trace_resistance(star_length, PLANE_WIDTH), pair_inductance(star_length)
    frequencies = [10.0 ** (3.0 + k / 4.0) for k in range(21)]

    def path(r: float, l: float) -> dict:
        return {"resistance": q(r, "Ohm"), "inductance": q(l, "H"), "inductive_above": q(r / (2.0 * math.pi * l), "Hz"),
                "impedance_at_switching_frequency": q(impedance(r, l, dev.F_SW), "Ohm"),
                "impedance_at_edge_frequency": q(impedance(r, l, edge.frequency), "Ohm"),
                "voltage_of_barrier_current": q(math.hypot(r, edge.omega * l) * i_barrier, "V")}

    # --- a shield in the insulator: two layers, each as thick as the single one
    i_tab = c_tab * slope
    bounce = SHIELD_LEAD * edge.omega * i_tab
    leak = edge.omega ** 2 * SHIELD_LEAD * c_tab
    if edge.omega ** 2 * SHIELD_LEAD * 2.0 * c_tab > 0.1:
        raise ValueError("the shield lead resonates with the pad capacitance near the edge frequency: the estimate of the shielded case does not hold; "
                         "use a thicker pad or a slower edge")

    # --- magnetic coupling into a signal loop
    di_dt = max(dev.design_event(kind, t_j=t_j).metrics["di_dt"] for kind in ("on", "off") for t_j in (25.0, dev.T_HOT))

    def loop(spacing: float) -> dict:
        m = mutual_inductance(spacing)
        return {"wire_spacing": q(spacing, "m"), "loop_area": q(spacing * LOOP_LENGTH, "m^2"), "mutual_inductance": q(m, "H"),
                "induced_voltage": q(m * di_dt, "V"), "induced_over_signal": q(m * di_dt / signal, "1")}

    return {
        "model": MODEL,
        "validation_status": "analytical-example",
        "inputs": {"return_capacitance": q(c_return, "F"), "pad_thickness": q(pad_thickness, "m"), "shared_length": q(shared_length, "m"),
                   "star_length": q(star_length, "m"), "switch_node_steepest_dv_dt": q(slope, "V/s")},
        "assumed": ASSUMED,
        "edge": {"swing": q(edge.swing, "V"), "steepest_dv_dt": q(slope, "V/s"), "duration": q(edge.duration, "s"),
                 "equivalent_frequency": q(edge.frequency, "Hz"), "switching_frequency": q(dev.F_SW, "Hz")},
        "capacitances": {
            "tab_to_heat_sink": capacitance(c_tab, "chassis"),
            "load_cable_to_screen": capacitance(c_cable, "chassis"),
            "isolation_barrier": capacitance(c_barrier, "signal reference of the control side"),
            "into_chassis": capacitance(c_chassis, "chassis"),
        },
        "local_return": {
            "supply_resistance_to_earth": q(R_SUPPLY, "Ohm"),
            "chosen": chosen.row(), "without_capacitor": without.row(),
            "steps": [LocalReturn(edge, c_chassis, c).row() for c in C_RETURN_STEPS],
        },
        "shared_conductor": {
            "disturbing_current_peak": q(i_barrier, "A"), "disturbing_current_slope": q(i_barrier * edge.omega, "A/s"),
            "shunt_resistance": q(R_SHUNT, "Ohm"), "load_current_peak": q(dev.I_LOAD, "A"), "shunt_signal": q(signal, "V"),
            "at_shared_length": at_length, "length_at_which_error_equals_signal": equal_length,
            "against_length": [shared(length) for length in SHARED_LENGTHS],
        },
        "star_and_plane": {
            "length": q(star_length, "m"), "star_lead": path(r_star, l_star), "plane_path": path(r_plane, l_plane),
            "plane_path_if_it_carried_the_load_current": {"load_current_peak": q(dev.I_LOAD, "A"), "voltage": q(r_plane * dev.I_LOAD, "V"),
                                                          "shunt_signal": q(signal, "V"), "voltage_over_signal": q(r_plane * dev.I_LOAD / signal, "1")},
            "against_frequency": [{"frequency": q(f, "Hz"), "star_lead": q(impedance(r_star, l_star, f), "Ohm"),
                                   "plane_path": q(impedance(r_plane, l_plane, f), "Ohm")} for f in frequencies],
        },
        "shield": {
            "layer_capacitance": q(c_tab, "F"), "tab_current_peak": q(i_tab, "A"),
            "no_shield": {"earth_current_peak": q(i_tab, "A")},
            "shield_to_dc_link": {"shield_current_peak": q(i_tab, "A"), "shield_voltage_peak": q(bounce, "V"),
                                  "earth_current_peak": q(leak * i_tab, "A"), "earth_current_over_unshielded": q(leak, "1")},
            "shield_to_heat_sink": {"earth_current_peak": q(i_tab, "A")},
            "case_to_sink_thermal_resistance_one_layer": q(lc.R_CS, "K/W"), "case_to_sink_thermal_resistance_two_layers": q(2.0 * lc.R_CS, "K/W"),
        },
        "magnetic": {
            "current_slope": q(di_dt, "A/s"), "shunt_signal": q(signal, "V"),
            "against_spacing": [loop(spacing) for spacing in LOOP_SPACINGS],
        },
        "assumptions": [dev.DEVICE_NOTE,
                        "The edge is half a period of a cosine whose steepest slope is that of the circuit model of the gate-drive labs.",
                        "All geometry and stray values under 'assumed' are assumed, of usual size; they describe no product and are taken from no standard.",
                        "Parallel-plate capacitances without fringing; partial self-inductance for a trace alone, the wide-pair formula for a path in a plane; DC resistance.",
                        "The supply is a resistance to earth and neither return path of the chassis current has inductance.",
                        "The shield in the insulator adds a second layer as thick as the first; its connection to the DC link has the assumed inductance."],
        "limitations": ["A calculation on lumped elements with assumed geometry, not a measurement. Real return paths have inductance and resonances, "
                        "and the stray capacitances of a built converter are found by measuring.",
                        "The partial inductance of a conductor is an estimate of the voltage along it; what an instrument reads depends on the loop it forms.",
                        "The slope of the modelled edge has a kink at its start and end, which is not evaluated.",
                        "Not compliance guidance: the protective-earth conductor stays connected, and how much capacitance to earth is permitted is a matter of the safety standard that applies."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--c-return", type=float, default=C_RETURN, help="capacitance from the DC link to the chassis in F (default: %(default)s)")
    parser.add_argument("--pad-thickness", type=float, default=PAD_THICKNESS, help="insulator between tab and heat sink in m (default: %(default)s)")
    parser.add_argument("--shared-length", type=float, default=SHARED_LENGTH, help="shared piece of signal-reference trace in m (default: %(default)s)")
    parser.add_argument("--star-length", type=float, default=STAR_LENGTH, help="star lead and plane path in m (default: %(default)s)")
    parser.add_argument("--dv-dt", type=float, default=None, help="switch-node slope in V/s (default: from the circuit model)")
    args = parser.parse_args()
    return analyse(args.c_return, args.pad_thickness, args.shared_length, args.star_length, args.dv_dt)


if __name__ == "__main__":
    dev.run_cli(main)
