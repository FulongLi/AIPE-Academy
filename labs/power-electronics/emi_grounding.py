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
    --edge            off (default): the lower device turns off and the node rises; on: it falls

Assumptions
    The edge is the trace of the circuit model of the device lessons (device_core.design_event,
    25 degC, peak load current, the sized gate resistances), with its overshoot and ringing:
    the same edge as in the lessons on layout and on probing. The barrier capacitances and the
    load current are those of the gate-drive and device labs. Everything else is assumed and
    listed under "assumed" in the output (ASSUMED below); it describes no product and is taken
    from no standard. Capacitances are parallel plates without fringing. The supply is a
    resistance to earth; neither return path of the chassis current has inductance. Inductance
    of a trace alone: the partial self-inductance of a straight flat conductor; of a path in a
    plane: that of a pair of wide conductors, width much larger than spacing. Resistances at
    DC, without skin effect. The stray currents do not act back on the edge.

Outputs (JSON)
    edge                  swing, peak, steepest slope, rise time and equivalent frequency of the edge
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
                          to the DC link through an inductance (solved in time) and with a shield tied
                          to the heat sink
    magnetic              mutual inductance and induced voltage of a signal loop beside the
                          commutating conductors, against the spacing of its two wires

Validation performed by the script
    Between two points of the trace the edge is a straight line, and on such a piece the chassis
    circuit and the shield circuit are solved exactly; the charge that leaves through the earth
    conductor equals the stray capacitance times the change of the node voltage, whatever the
    return capacitor; the peaks of the shielded case move by less than 1 % when every piece is
    divided by five.

Limits
    A calculation on lumped elements with assumed geometry, not a measurement. Real paths have
    inductance, resistance and resonances, and stray capacitances of a built converter are found
    by measuring. The shield's lead is not damped. Not compliance guidance for safety or EMC.

Reproduce
    python labs/power-electronics/emi_grounding.py
    python labs/power-electronics/emi_grounding.py --c-return 47e-9
    python labs/power-electronics/emi_grounding.py --shared-length 0.002 --star-length 0.05
"""
from __future__ import annotations

import argparse
import functools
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
    """The switch node at one edge, as the circuit model of the device lessons computes it: the drain voltage of the
    lower device against time, taken as straight pieces between the points of the trace."""

    def __init__(self, kind: str = "off"):
        if kind not in ("off", "on"):
            raise ValueError(f"edge must be 'off' or 'on', got {kind!r}")
        event = dev.design_event(kind)
        self.kind, self.event = kind, event
        self.time, self.volts = event.time, event.v_ds
        self.steps = [b - a for a, b in zip(self.time, self.time[1:])]
        self.rates = [(self.volts[k + 1] - self.volts[k]) / h for k, h in enumerate(self.steps)]       # V/s on each piece
        # Rate and its rate of change at the points of the trace (the mean of the two pieces beside a point).
        last = len(self.time) - 1
        self.rate_at = [self.rates[0]] + [0.5 * (self.rates[k - 1] + self.rates[k]) for k in range(1, last)] + [self.rates[-1]]
        self.curve_at = [0.0] + [(self.rates[k] - self.rates[k - 1]) / (0.5 * (self.steps[k] + self.steps[k - 1])) for k in range(1, last)] + [0.0]
        self.steepest = max(abs(rate) for rate in self.rates)
        self.steepest_curve = max(abs(c) for c in self.curve_at)
        self.rise = event.metrics["voltage_time_10_90"]
        self.frequency = 0.35 / self.rise   # the bandwidth an edge of this rise time needs, as the lesson on probing takes it
        self.swing = abs(self.volts[-1] - self.volts[0])
        current = event.i_drain
        self.steepest_current_slope = max(abs(current[k + 1] - current[k]) / h for k, h in enumerate(self.steps))


@functools.lru_cache(maxsize=2)
def edge_of(kind: str = "off") -> Edge:
    return Edge(kind)


class LocalReturn:
    """Chassis current of one edge: the stray capacitance feeds a node from which a capacitor leads back to the
    DC link and a resistance leads through the earth conductor and the supply:
    (Cs + Cy) v' + v/R = Cs dv_sw/dt. On each straight piece of the edge the solution is exact."""

    def __init__(self, edge: Edge, c_stray: float, c_return: float, r_supply: float = R_SUPPLY):
        self.edge, self.c_stray, self.c_return, self.r = edge, c_stray, c_return, r_supply
        self.tau = r_supply * (c_stray + c_return)
        self.gain = c_stray / (c_stray + c_return)
        node, earth, local = 0.0, [0.0], [0.0]
        for h, rate in zip(edge.steps, edge.rates):
            decay = math.exp(-h / self.tau)
            node = node * decay + self.gain * rate * self.tau * (1.0 - decay)
            earth.append(node / r_supply)
            local.append(c_return * (self.gain * rate - node / self.tau))   # at the end of the piece
        self.earth, self.local, self.node_end = earth, local, node

    def peak(self) -> tuple[float, float]:
        """Time and size of the largest current through the earth conductor."""
        k = max(range(len(self.earth)), key=lambda j: abs(self.earth[j]))
        return self.edge.time[k], abs(self.earth[k])

    def charge(self) -> float:
        """Charge through the earth conductor: over the trace by the trapezoid rule, and the tail after it."""
        total = sum(0.5 * h * (self.earth[k] + self.earth[k + 1]) for k, h in enumerate(self.edge.steps))
        return total + self.node_end * self.tau / self.r

    def row(self) -> dict:
        t_peak, peak = self.peak()
        injected = self.c_stray * self.edge.steepest
        return {
            "return_capacitance": q(self.c_return, "F"), "time_constant": q(self.tau, "s"),
            "corner_frequency": q(1.0 / (2.0 * math.pi * self.tau), "Hz"),
            "peak_earth_current": q(peak, "A"), "time_of_peak": q(t_peak, "s"),
            "share_kept_local": q(1.0 - peak / injected, "1"),
            "charge_through_earth": q(self.c_stray * (self.edge.volts[-1] - self.edge.volts[0]), "C"),
        }

    def waveform(self, start: float, end: float) -> list[tuple[float, float, float]]:
        """(time, earth current, local current) between two times of the trace, for the figure."""
        return [(t, a, b) for t, a, b in zip(self.edge.time, self.earth, self.local) if start <= t <= end]


def shield_response(edge: Edge, c_layer: float, lead: float = SHIELD_LEAD, pieces: int = 1) -> dict:
    """A foil between tab and heat sink, tied to the DC link through an inductance: tab - C - foil - C - heat sink.
    With the heat sink at the potential of the DC link for the edge, the foil voltage v and the lead current i obey
    2C v' = C dv_sw/dt - i and L i' = v: an oscillator without damping, driven by the edge. On each straight piece of
    the edge the solution is exact; `pieces` divides each piece to look for the peaks more finely."""
    omega = 1.0 / math.sqrt(lead * 2.0 * c_layer)
    z = math.sqrt(lead / (2.0 * c_layer))
    volts, x, peak_earth, peak_volts, peak_lead = 0.0, 0.0, 0.0, 0.0, 0.0
    previous = 0.0
    for h, rate in zip(edge.steps, edge.rates):
        forced = c_layer * rate
        x += previous - forced          # x is the lead current less the forced one, which jumps with the piece
        previous = forced
        angle = omega * h / pieces
        cos, sin = math.cos(angle), math.sin(angle)
        for _ in range(pieces):
            x, volts = x * cos + volts / z * sin, volts * cos - x * z * sin
            peak_earth = max(peak_earth, abs(c_layer * (-x) / (2.0 * c_layer)))
            peak_volts, peak_lead = max(peak_volts, abs(volts)), max(peak_lead, abs(x + forced))
    return {"earth": peak_earth, "volts": peak_volts, "lead": peak_lead, "resonance": omega / (2.0 * math.pi)}


def trace_voltage(edge: Edge, capacitance: float, resistance: float, inductance: float) -> float:
    """Largest voltage along a conductor that carries the current C dv/dt of the edge: R i + L di/dt."""
    return max(abs(capacitance * (resistance * rate + inductance * curve)) for rate, curve in zip(edge.rate_at, edge.curve_at))


def analyse(c_return: float = C_RETURN, pad_thickness: float = PAD_THICKNESS, shared_length: float = SHARED_LENGTH,
            star_length: float = STAR_LENGTH, edge: str = "off") -> dict:
    c_return = dev.non_negative("c_return", c_return)
    pad_thickness = dev.positive("pad_thickness", pad_thickness)
    shared_length, star_length = dev.positive("shared_length", shared_length), dev.positive("star_length", star_length)
    for name, length in (("shared_length", shared_length), ("star_length", star_length)):
        if length < 2.0 * TRACE_WIDTH:
            raise ValueError(f"{name} must be at least {2.0 * TRACE_WIDTH} m, twice the trace width: the inductance formula is for a long conductor")
    edge = edge_of(edge)
    slope = edge.steepest
    gate = high.analyse()
    if gate["switch_node"]["swing"]["value"] != dev.V_DC:
        raise ValueError("internal check failed: the gate-drive lab and the device lab disagree on the DC-link voltage")

    # --- the capacitances that the node drives
    c_tab = plate_capacitance(PAD_AREA, pad_thickness, PAD_PERMITTIVITY)
    c_cable = CABLE_CAPACITANCE * CABLE_LENGTH
    c_isolator, c_supply = gate["isolated"]["barrier_capacitance_signal_isolator"]["value"], gate["isolated"]["barrier_capacitance_supply"]["value"]
    c_barrier = c_isolator + c_supply
    c_chassis = c_tab + c_cable

    def capacitance(value: float, into: str) -> dict:
        return {"capacitance": q(value, "F"), "peak_current": q(value * slope, "A"), "charge_per_edge": q(value * dev.V_DC, "C"), "flows_into": into}

    # --- the chassis current and its two ways back
    chosen, without = LocalReturn(edge, c_chassis, c_return), LocalReturn(edge, c_chassis, 0.0)
    for case in (chosen, without):
        expected = c_chassis * (edge.volts[-1] - edge.volts[0])
        if abs(case.charge() - expected) > 2e-3 * abs(expected):
            raise ValueError("internal check failed: the charge through the earth conductor is not the stray capacitance times the change of the node voltage")

    # --- a conductor shared with the barrier current
    i_barrier = c_barrier * slope
    signal = R_SHUNT * dev.I_LOAD

    def shared(length: float) -> dict:
        r, l = trace_resistance(length), trace_inductance(length)
        error = trace_voltage(edge, c_barrier, r, l)
        return {"length": q(length, "m"), "resistance": q(r, "Ohm"), "inductance": q(l, "H"), "resistive_voltage": q(r * i_barrier, "V"),
                "inductive_voltage": q(l * c_barrier * edge.steepest_curve, "V"), "error_voltage": q(error, "V"), "error_over_signal": q(error / signal, "1")}

    at_length = shared(shared_length)
    if not at_length["error_voltage"]["value"] <= at_length["resistive_voltage"]["value"] + at_length["inductive_voltage"]["value"] * (1.0 + 1e-9):
        raise ValueError("internal check failed: the voltage along the shared trace exceeds the sum of its two parts")
    low, top = 2.0 * TRACE_WIDTH, 1.0
    if shared(low)["error_voltage"]["value"] < signal < shared(top)["error_voltage"]["value"]:
        for _ in range(60):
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
                "voltage_of_barrier_current": q(trace_voltage(edge, c_barrier, r, l), "V")}

    # --- a shield in the insulator: two layers, each as thick as the single one
    i_tab = c_tab * slope
    shielded, finer = shield_response(edge, c_tab), shield_response(edge, c_tab, pieces=5)
    for key in ("earth", "volts"):
        if abs(finer[key] - shielded[key]) > 0.01 * finer[key]:
            raise ValueError("internal check failed: the shielded case moves by more than 1 % when its time step is divided by five")

    # --- magnetic coupling into a signal loop
    di_dt = edge.steepest_current_slope

    def loop(spacing: float) -> dict:
        m = mutual_inductance(spacing)
        return {"wire_spacing": q(spacing, "m"), "loop_area": q(spacing * LOOP_LENGTH, "m^2"), "mutual_inductance": q(m, "H"),
                "induced_voltage": q(m * di_dt, "V"), "induced_over_signal": q(m * di_dt / signal, "1")}

    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"return_capacitance": q(c_return, "F"), "pad_thickness": q(pad_thickness, "m"), "shared_length": q(shared_length, "m"),
                   "star_length": q(star_length, "m"), "edge": "turn-" + edge.kind + " of the lower device at 25 degC and peak load current"},
        "assumed": ASSUMED,
        "edge": {"swing": q(dev.V_DC, "V"), "peak_voltage": q(edge.event.metrics["v_ds_peak"], "V"), "steepest_dv_dt": q(slope, "V/s"),
                 "rise_time_10_90": q(edge.rise, "s"), "equivalent_frequency": q(edge.frequency, "Hz"),
                 "steepest_rate_of_change_of_the_slope": q(edge.steepest_curve, "V/s^2"),
                 "switching_frequency": q(dev.F_SW, "Hz"),
                 "steepest_dv_dt_of_all_design_edges": gate["switch_node"]["steepest_dv_dt"]},
        "capacitances": {
            "tab_to_heat_sink": capacitance(c_tab, "chassis"),
            "load_cable_to_screen": capacitance(c_cable, "chassis"),
            "isolation_barrier": {**capacitance(c_barrier, "signal reference of the control side"),
                                  "supply_transformer": q(c_supply, "F"), "signal_isolator": q(c_isolator, "F")},
            "into_chassis": capacitance(c_chassis, "chassis"),
        },
        "local_return": {
            "supply_resistance_to_earth": q(R_SUPPLY, "Ohm"),
            "chosen": chosen.row(), "without_capacitor": without.row(),
            "steps": [LocalReturn(edge, c_chassis, c).row() for c in C_RETURN_STEPS],
        },
        "shared_conductor": {
            "disturbing_current_peak": q(i_barrier, "A"), "disturbing_current_slope": q(c_barrier * edge.steepest_curve, "A/s"),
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
            "layer_capacitance": q(c_tab, "F"), "tab_current_peak": q(i_tab, "A"), "lead_inductance": q(SHIELD_LEAD, "H"),
            "resonance_of_lead_and_layers": q(shielded["resonance"], "Hz"),
            "no_shield": {"earth_current_peak": q(i_tab, "A")},
            "shield_to_dc_link": {"shield_current_peak": q(shielded["lead"], "A"), "shield_voltage_peak": q(shielded["volts"], "V"),
                                  "earth_current_peak": q(shielded["earth"], "A"), "earth_current_over_unshielded": q(shielded["earth"] / i_tab, "1"),
                                  "earth_current_peak_with_five_times_finer_steps": q(finer["earth"], "A")},
            "shield_to_heat_sink": {"earth_current_peak": q(i_tab, "A")},
            "case_to_sink_thermal_resistance_one_layer": q(lc.R_CS, "K/W"), "case_to_sink_thermal_resistance_two_layers": q(2.0 * lc.R_CS, "K/W"),
        },
        "magnetic": {
            "current_slope": q(di_dt, "A/s"), "shunt_signal": q(signal, "V"),
            "against_spacing": [loop(spacing) for spacing in LOOP_SPACINGS],
        },
        "assumptions": [dev.DEVICE_NOTE,
                        "The edge is the turn-off (or turn-on) of the circuit model of the device lessons at 25 degC and peak load current, with its "
                        "overshoot and ringing: the same trace as in the lessons on layout and on probing. The gate-drive lesson sizes its isolation for "
                        "the steepest of all edges of the design, which is steeper.",
                        "All geometry and stray values under 'assumed' are assumed, of usual size; they describe no product and are taken from no standard.",
                        "Parallel-plate capacitances without fringing; partial self-inductance for a trace alone, the wide-pair formula for a path in a plane; DC resistance.",
                        "The supply is a resistance to earth and neither return path of the chassis current has inductance.",
                        "The shield in the insulator adds a second layer as thick as the first; its connection to the DC link has the assumed inductance and no "
                        "resistance, so the resonance of that inductance with the two layers is not damped; the heat sink is at the potential of the DC link for the edge."],
        "limitations": ["A calculation on lumped elements with assumed geometry, not a measurement. Real return paths have inductance and resonances, "
                        "and the stray capacitances of a built converter are found by measuring.",
                        "The partial inductance of a conductor is an estimate of the voltage along it; what an instrument reads depends on the loop it forms.",
                        "The stray currents do not act back on the edge: the trace is that of the leg without them.",
                        "Not compliance guidance: the protective-earth conductor stays connected, and how much capacitance to earth is permitted is a matter of the safety standard that applies."],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--c-return", type=float, default=C_RETURN, help="capacitance from the DC link to the chassis in F (default: %(default)s)")
    parser.add_argument("--pad-thickness", type=float, default=PAD_THICKNESS, help="insulator between tab and heat sink in m (default: %(default)s)")
    parser.add_argument("--shared-length", type=float, default=SHARED_LENGTH, help="shared piece of signal-reference trace in m (default: %(default)s)")
    parser.add_argument("--star-length", type=float, default=STAR_LENGTH, help="star lead and plane path in m (default: %(default)s)")
    parser.add_argument("--edge", default="off", help="which edge of the lower device: off (the node rises) or on (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.c_return, args.pad_thickness, args.shared_length, args.star_length, args.edge)


if __name__ == "__main__":
    dev.run_cli(main)
