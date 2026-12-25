"""Lab - Cooling a surface-mount device through the board: copper area, thermal vias, and when a heat sink is needed.

Purpose
    A surface-mount switch has no heat sink of its own: its heat leaves through its thermal pad into the copper of
    the board, spreads sideways, crosses the laminate, and goes to the air from both faces. Find the resistance from
    junction to ambient of that path from the copper area and the number of thermal vias, for the upper switch of
    the 24 V -> 12 V, 2.5 A, 100 kHz cell of switching_cell.py, and ask the same board to cool one switch position of
    the 10 kW inverter of the thermal lessons.

Inputs (SI units, with the two exceptions stated)
    --copper-area   copper around the pad on each face of the board, in cm^2 (1 cm^2 = 1e-4 m^2; default 8)
    --near-area     copper on the device's face in cm^2 where it is smaller than on the far face (default: the same)
    --vias          number of thermal vias under the pad (default 9; at most 25 fit under the assumed pad)
    --h             heat-transfer coefficient of each face to still air, convection and radiation together,
                    in W/(m^2 K) (default 10)
    --t-ambient     ambient temperature in degC (default: the 40 degC of the thermal lessons)

Assumptions
    Everything in ASSUMED is an assumed value that describes no product and comes from no datasheet, standard or
    design guide: the package, the board, the vias, the conductivities (typical of copper and of glass-epoxy
    laminate), the heat-transfer coefficient and the loss of the small switch.
    The board is a disc of two copper layers with the pad at its centre (a round board of the same area as the real
    pour). Heat flows radially in the copper (Fourier: R = length / (k A)), crosses the laminate everywhere between
    the layers, crosses it under the pad through the laminate and the via barrels in parallel, and leaves both faces
    by Newton cooling (R = 1 / (h A)) with one coefficient for the whole surface. The copper under the pad is one
    temperature on each face; beyond the copper of the device's face the laminate is bare; the face under the
    device does not cool; nothing leaves by the device body, the leads, the board's edge or the laminate beyond
    the copper of the far face. Steady state. The loss does not depend on the temperature.

Outputs (JSON)
    loss            the loss of the buck cell's upper switch from its RMS current, and of one inverter position
    chain           junction to pad, pad to the mean copper temperature (spreading), copper to air; their shares of
                    the rise; junction temperature; fin efficiency (the ideal isothermal board against the real one)
    against_area    the same against copper area, with the floor that no copper area gets below; a junction
                    temperature above the design limit there is arithmetic, not a temperature a device survives
    against_vias    resistance of the via field and of the whole path against the number of vias, with the same
                    copper on both faces and with only 1 cm^2 on the device's face
    sensitivity     the result with the heat-transfer coefficient halved and doubled
    decision        the loss the board can carry at the junction's design limit, the two devices against it, and
                    the inverter device with the heat sink of thermal_chain.py
    validation      what the script checked
    cross_check     no AIPE tool computes this path; says so

Validation performed by the script
    Heat leaving the two faces equals the heat entering (energy balance). Doubling the number of rings changes the
    result by less than 0.2 %. A single copper layer cooled on one face equals the closed form of the annular fin
    with modified Bessel functions, which the script evaluates by numerical integration, within 0.5 %. With an
    ideal conductor in place of the copper the board's resistance is 1 / (h A).

Limits
    A model, not a measurement, and not a field simulation. A real board is rectangular, carries other heat sources
    on the same copper, stands in an enclosure, and has a heat-transfer coefficient that depends on its orientation,
    its temperature and the air flow. The result is for a first decision; a board is measured before it is trusted.

Reproduce
    python labs/power-electronics/thermal_board.py
    python labs/power-electronics/thermal_board.py --copper-area 16
    python labs/power-electronics/thermal_board.py --near-area 1 --vias 0
    python labs/power-electronics/thermal_board.py --h 5
"""
from __future__ import annotations

import argparse
import math
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import loss_core as lc  # noqa: E402
import switching_cell  # noqa: E402

MODEL = "aipe-academy-thermal-board-1"

# ---- assumed values: they describe no product and are taken from no datasheet, standard or design guide
PAD_SIDE = 5.0e-3          # m, side of the square thermal pad
R_JUNCTION_PAD = 2.0       # K/W, junction to thermal pad of the surface-mount package
BOARD_THICKNESS = 1.6e-3   # m, laminate between the two copper layers
COPPER_THICKNESS = 35e-6   # m, each of the two layers
K_COPPER = 390.0           # W/(m K), typical of copper
K_LAMINATE = 0.3           # W/(m K), typical of glass-epoxy laminate through its thickness
VIA_DRILL = 0.30e-3        # m, outer diameter of the via barrel
VIA_PLATING = 25e-6        # m, wall of the barrel; the hole is empty
VIA_PITCH = 1.0e-3         # m, the vias stand on a square grid under the pad
H_STILL_AIR = 10.0         # W/(m^2 K), each face, convection and radiation together
R_ON_SMALL = 0.080         # Ohm, on-resistance of the small switch when hot
E_SWITCH_SMALL = 3.5e-6    # J, energy lost in the small switch per switching period
ASSUMED = [
    "Thermal pad 5 mm x 5 mm; junction to pad 2.0 K/W (assumed, describes no product).",
    "Board: two copper layers of 35 um on 1.6 mm of glass-epoxy laminate; the same copper area on both faces (assumed).",
    "Conductivities: copper 390 W/(m K), laminate 0.3 W/(m K) through its thickness (typical values, assumed).",
    "Thermal vias: barrel of 0.30 mm outer diameter with a wall of 25 um, empty, on a 1 mm grid under the pad (assumed).",
    "Still air: 10 W/(m^2 K) on each face, convection and radiation together (assumed round value, the least certain number).",
    "Small switch: on-resistance 0.080 Ohm when hot and 3.5 uJ lost per switching period (assumed, describes no product).",
    "Ambient temperature and junction design limit: the 40 degC and 150 degC of the thermal lessons (assumed there).",
]

PAD_AREA = PAD_SIDE * PAD_SIDE
MOST_VIAS = int(round(PAD_SIDE / VIA_PITCH)) ** 2
AREAS_CM2 = (1.0, 2.0, 4.0, 8.0, 16.0, 32.0)
VIA_COUNTS = (0, 1, 4, 9, 16, 25)
RINGS = 160
COPPER_AREA_CM2 = 8.0      # the default design: copper on each face
VIAS = 9
NEAR_SMALL_CM2 = 1.0       # the second case of the via comparison: little copper on the device's face
NEAR_LEAST_CM2 = 0.5
FLOOR_AREA_CM2 = 5000.0    # an area large enough to stand for "as much copper as you like"
q = lc.q


# ----------------------------------------------------------------------------- elements

def via_resistance() -> float:
    """One via barrel from face to face: a copper tube as long as the board is thick (Fourier conduction)."""
    wall = math.pi / 4.0 * (VIA_DRILL ** 2 - (VIA_DRILL - 2.0 * VIA_PLATING) ** 2)
    return BOARD_THICKNESS / (K_COPPER * wall)


def laminate_under_pad(vias: int) -> float:
    """The laminate under the pad from face to face, less what the vias drilled away."""
    area = PAD_AREA - vias * math.pi / 4.0 * VIA_DRILL ** 2
    return BOARD_THICKNESS / (K_LAMINATE * area)


def through_resistance(vias: int) -> float:
    """From the pad to the copper under it on the far face: laminate and via barrels in parallel."""
    conductance = 1.0 / laminate_under_pad(vias) + vias / via_resistance()
    return 1.0 / conductance


def solve_banded(diagonal: list[float], first: list[float], second: list[float], right: list[float]) -> list[float]:
    """Solve a symmetric system with two side bands (first: i with i+1, second: i with i+2) by elimination."""
    n = len(diagonal)
    d, a, b, r = diagonal[:], first[:], second[:], right[:]
    upper1, upper2 = a[:], b[:]            # the row to the right of the diagonal
    for i in range(n - 1):
        # eliminate row i from rows i+1 and i+2 (lower entries equal the original symmetric ones)
        factor1 = a[i] / d[i] if i + 1 < n else 0.0
        d[i + 1] -= factor1 * upper1[i]
        if i + 2 < n:
            upper1[i + 1] -= factor1 * upper2[i]
        r[i + 1] -= factor1 * r[i]
        if i + 2 < n:
            factor2 = b[i] / d[i]
            a[i + 1] -= factor2 * upper1[i]
            d[i + 2] -= factor2 * upper2[i]
            r[i + 2] -= factor2 * r[i]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        total = r[i]
        if i + 1 < n:
            total -= upper1[i] * x[i + 1]
        if i + 2 < n:
            total -= upper2[i] * x[i + 2]
        x[i] = total / d[i]
    return x


def rings_of(area: float, top_area: float, rings: int) -> tuple[float, list[float], list[float], int]:
    """Radius of the pad's equivalent disc, the ring centres and areas out to the copper's edge, and the number of
    rings that carry copper on the near face (the near copper ends on a ring's edge)."""
    r0, r1, r_top = math.sqrt(PAD_AREA / math.pi), math.sqrt(area / math.pi), math.sqrt(top_area / math.pi)
    inner = rings if top_area >= area else max(8, round(rings * math.log(r_top / r0) / math.log(r1 / r0)))
    edges = [r0 * (r_top / r0) ** (k / inner) for k in range(inner + 1)]
    if top_area < area:
        outer = max(8, rings - inner)
        edges += [r_top * (r1 / r_top) ** (k / outer) for k in range(1, outer + 1)]
    centres = [math.sqrt(edges[k] * edges[k + 1]) for k in range(len(edges) - 1)]
    areas = [math.pi * (edges[k + 1] ** 2 - edges[k] ** 2) for k in range(len(edges) - 1)]
    return r0, centres, areas, inner


def board_model(area: float, through: float, h_top: float, h_bottom: float, top_area: float | None = None,
                k_copper: float = K_COPPER, k_laminate: float = K_LAMINATE, rings: int = RINGS) -> dict:
    """Rise per watt entering the pad of a two-layer disc: copper of the given area (m^2) on the far face and of
    top_area on the near face (the same where not given); beyond the near copper the laminate is bare.

    Unknowns: the pad (0), the copper under it on the far face (1), then near and far face of every ring. Each
    conductance is Fourier conduction or Newton cooling; the heat of 1 W enters at the pad."""
    top_area = area if top_area is None else top_area
    r0, centres, areas, copper_rings = rings_of(area, top_area, rings)
    count = len(centres)
    n = 2 + 2 * count
    diagonal, first, second, right = [0.0] * n, [0.0] * n, [0.0] * n, [0.0] * n
    sheet = 2.0 * math.pi * k_copper * COPPER_THICKNESS

    def link(i: int, j: int, conductance: float) -> None:
        diagonal[i] += conductance
        diagonal[j] += conductance
        (first if j - i == 1 else second)[i] -= conductance

    link(0, 1, 1.0 / through)
    diagonal[1] += h_bottom * PAD_AREA                      # the far face under the pad cools; the near one is covered
    for k in range(count):
        top, bottom = 2 + 2 * k, 3 + 2 * k
        inner = r0 if k == 0 else centres[k - 1]
        radial = sheet / math.log(centres[k] / inner)       # radial conduction in a foil between two radii
        if k < copper_rings:
            link(top - 2, top, radial)
        link(bottom - 2, bottom, radial)
        if k_laminate > 0.0:
            link(top, bottom, k_laminate * areas[k] / BOARD_THICKNESS)
        diagonal[top] += h_top * areas[k]
        diagonal[bottom] += h_bottom * areas[k]
    right[0] = 1.0
    rise = solve_banded(diagonal, first, second, right)
    leaving = h_bottom * PAD_AREA * rise[1] + sum((h_top * rise[2 + 2 * k] + h_bottom * rise[3 + 2 * k]) * areas[k] for k in range(count))
    cooled = (h_top + h_bottom) * (area - PAD_AREA) + h_bottom * PAD_AREA    # h times the area that cools
    return {"board": rise[0], "film": 1.0 / cooled, "spreading": rise[0] - 1.0 / cooled, "leaving": leaving,
            "edge_rise": rise[n - 1], "far_side_rise": rise[1]}


@lru_cache(maxsize=None)
def board(area_cm2: float, vias: int, h: float, top_cm2: float | None = None, rings: int = RINGS) -> dict:
    return board_model(area_cm2 * 1e-4, through_resistance(vias), h, h, None if top_cm2 is None else top_cm2 * 1e-4, rings=rings)


# ----------------------------------------------------------------------------- the closed form used as a check

def _simpson(function, a: float, b: float, steps: int) -> float:
    width = (b - a) / steps
    return sum((1 if j in (0, steps) else 4 if j % 2 else 2) * function(a + j * width) for j in range(steps + 1)) * width / 3.0


def bessel(x: float) -> tuple[float, float, float, float]:
    """Modified Bessel functions I0, I1, K0, K1 from their integral forms (numerical integration)."""
    i0 = _simpson(lambda t: math.exp(x * math.cos(t)), 0.0, math.pi, 400) / math.pi
    i1 = _simpson(lambda t: math.exp(x * math.cos(t)) * math.cos(t), 0.0, math.pi, 400) / math.pi
    top = math.acosh(max(60.0 / x, 2.0))
    k0 = _simpson(lambda t: math.exp(-x * math.cosh(t)), 0.0, top, 4000)
    k1 = _simpson(lambda t: math.exp(-x * math.cosh(t)) * math.cosh(t), 0.0, top, 4000)
    return i0, i1, k0, k1


def annular_fin(area: float, h: float) -> float:
    """Closed form: resistance of one foil from the pad's edge, cooled on one face, with no heat leaving its rim."""
    r0, r1 = math.sqrt(PAD_AREA / math.pi), math.sqrt(area / math.pi)
    m = math.sqrt(h / (K_COPPER * COPPER_THICKNESS))
    i0a, i1a, k0a, k1a = bessel(m * r0)
    _, i1b, _, k1b = bessel(m * r1)
    flow = 2.0 * math.pi * r0 * K_COPPER * COPPER_THICKNESS * m * (k1a * i1b - i1a * k1b) / (k0a * i1b + i0a * k1b)
    return 1.0 / flow


def validation(area_cm2: float, vias: int, h: float) -> dict:
    here, finer = board(area_cm2, vias, h), board(area_cm2, vias, h, None, 2 * RINGS)
    balance = abs(here["leaving"] - 1.0)
    mesh = abs(finer["board"] - here["board"]) / finer["board"]
    single = board_model(area_cm2 * 1e-4, 1e12, h, 0.0, k_laminate=0.0)["board"]
    closed = annular_fin(area_cm2 * 1e-4, h)
    fin = abs(single - closed) / closed
    ideal = board_model(area_cm2 * 1e-4, 1e-9, h, h, k_copper=1e9)
    isothermal = abs(ideal["board"] - ideal["film"]) / ideal["film"]
    if balance > 1e-9:
        raise ValueError("internal check failed: the heat leaving the faces is not the heat entering the pad")
    if mesh > 2e-3:
        raise ValueError("internal check failed: the result depends on the number of rings")
    if fin > 5e-3:
        raise ValueError("internal check failed: the single foil does not agree with the closed form of the annular fin")
    if isothermal > 1e-4:
        raise ValueError("internal check failed: an ideal conductor does not give 1 / (h A)")
    return {
        "energy_balance_error": q(balance, "W/W"),
        "change_with_twice_the_rings": q(mesh, "1"),
        "single_foil_one_face": {"ring_model": q(single, "K/W"), "closed_form_annular_fin": q(closed, "K/W"), "difference": q(fin, "1")},
        "ideal_conductor_against_one_over_hA": q(isothermal, "1"),
    }


# ----------------------------------------------------------------------------- the two devices

def small_switch_loss() -> dict:
    """The upper switch of the 24 V -> 12 V cell: conduction from its RMS current, switching from the assumed energy."""
    cell = switching_cell.analyse(simulate=False)
    rms = cell["buck"]["upper_position"]["rms"]["value"]
    frequency = cell["inputs"]["frequency"]["value"]
    conduction, switching = R_ON_SMALL * rms * rms, E_SWITCH_SMALL * frequency
    return {"rms": rms, "frequency": frequency, "conduction": conduction, "switching": switching, "total": conduction + switching}


def inverter_position() -> dict:
    """One switch position of the 10 kW inverter at rated power, exactly as thermal_chain.py takes it."""
    loss = lc.position_loss(lc.peak_current(1.0), lc.T_J_DESIGN)["total"]
    return {"loss": loss, "junction_on_heat_sink": lc.junction_steady(loss)["junction"]}


def chain(area_cm2: float, vias: int, h: float, loss: float, t_ambient: float, r_junction_pad: float = R_JUNCTION_PAD,
          top_cm2: float | None = None) -> dict:
    """The path as three resistances in series and the temperatures along it (plain numbers)."""
    b = board(area_cm2, vias, h, top_cm2)
    total = r_junction_pad + b["board"]
    return {
        "junction_to_pad": r_junction_pad, "spreading": b["spreading"], "film": b["film"], "board": b["board"], "total": total,
        "fin_efficiency": b["film"] / b["board"], "junction": t_ambient + loss * total, "pad": t_ambient + loss * b["board"],
        "copper_mean": t_ambient + loss * b["film"], "copper_edge": t_ambient + loss * b["edge_rise"],
    }


def allowable_loss(area_cm2: float, vias: int, h: float, t_ambient: float, r_junction_pad: float = R_JUNCTION_PAD,
                   top_cm2: float | None = None) -> float:
    """The loss that puts the junction on its design limit."""
    return (lc.T_J_DESIGN - t_ambient) / (r_junction_pad + board(area_cm2, vias, h, top_cm2)["board"])


def analyse(copper_area: float = COPPER_AREA_CM2, vias: int = VIAS, h: float = H_STILL_AIR, t_ambient: float = lc.T_AMBIENT,
            near_area: float | None = None) -> dict:
    copper_area, h, t_ambient = lc.positive("copper_area", copper_area), lc.positive("h", h), lc.finite("t_ambient", t_ambient)
    if isinstance(vias, bool) or not isinstance(vias, int):
        raise ValueError("vias must be a whole number")
    if not 0 <= vias <= MOST_VIAS:
        raise ValueError(f"vias must lie between 0 and {MOST_VIAS}: no more fit under the pad on a 1 mm grid")
    if not 1.0 <= copper_area <= 100.0:
        raise ValueError("copper_area must lie between 1 and 100 cm^2")
    if near_area is not None:
        near_area = lc.positive("near_area", near_area)
        if not NEAR_LEAST_CM2 <= near_area <= copper_area:
            raise ValueError(f"near_area must lie between {NEAR_LEAST_CM2} cm^2 and the copper area of the far face")
        if near_area == copper_area:
            near_area = None
    if not 1.0 <= h <= 100.0:
        raise ValueError("h must lie between 1 and 100 W/(m^2 K): still air to a strong forced flow")
    if not -40.0 <= t_ambient < lc.T_J_DESIGN:
        raise ValueError("t_ambient must lie between -40 degC and the design limit of the junction")
    small, big = small_switch_loss(), inverter_position()
    loss = small["total"]
    c = chain(copper_area, vias, h, loss, t_ambient, top_cm2=near_area)
    rise = c["junction"] - t_ambient
    if abs(loss * (c["junction_to_pad"] + c["spreading"] + c["film"]) - rise) > 1e-9:
        raise ValueError("internal check failed: the temperature rises do not add up")
    if c["spreading"] < 0.0 or not 0.0 < c["fin_efficiency"] <= 1.0:
        raise ValueError("internal check failed: the board cannot cool better than an isothermal one")

    def row(area: float, count: int, coefficient: float, top: float | None = None) -> dict:
        r = chain(area, count, coefficient, loss, t_ambient, top_cm2=top)
        return {"junction_to_ambient": q(r["total"], "K/W"), "board": q(r["board"], "K/W"), "spreading": q(r["spreading"], "K/W"),
                "copper_to_air": q(r["film"], "K/W"), "fin_efficiency": q(r["fin_efficiency"], "1"),
                "junction_temperature": q(r["junction"], "degC"), "within_design_limit": r["junction"] <= lc.T_J_DESIGN,
                "allowable_loss": q(allowable_loss(area, count, coefficient, t_ambient, top_cm2=top), "W")}

    def via_rows(top: float | None) -> list[dict]:
        return [{"vias": count, "via_field": q(via_resistance() / count, "K/W") if count else None,
                 "pad_to_far_side": q(through_resistance(count), "K/W"), **row(copper_area, count, h, top)} for count in VIA_COUNTS]

    def gain(top: float | None, fewer: int, more: int) -> dict:
        return q(chain(copper_area, fewer, h, loss, t_ambient, top_cm2=top)["total"] - chain(copper_area, more, h, loss, t_ambient, top_cm2=top)["total"], "K/W")

    areas = sorted(set(AREAS_CM2) | {copper_area})
    floor = chain(FLOOR_AREA_CM2, vias, h, loss, t_ambient)
    largest = max(AREAS_CM2)
    inverter_board = chain(largest, MOST_VIAS, h, big["loss"], t_ambient, lc.R_JC)
    inverter_floor = chain(FLOOR_AREA_CM2, MOST_VIAS, h, big["loss"], t_ambient, lc.R_JC)
    needed = (lc.T_J_DESIGN - t_ambient) / big["loss"]
    small_near = min(NEAR_SMALL_CM2, copper_area)
    return {
        "model": MODEL,
        "validation_status": "numerical-simulation",
        "inputs": {"copper_area_per_face": q(copper_area, "cm^2"),
                   "copper_area_near_face": q(copper_area if near_area is None else near_area, "cm^2"),
                   "vias": vias, "heat_transfer_coefficient": q(h, "W/(m^2 K)"),
                   "ambient_temperature": q(t_ambient, "degC"), "junction_design_limit": q(lc.T_J_DESIGN, "degC")},
        "assumed": {
            "pad_side": q(PAD_SIDE, "m"), "junction_to_pad": q(R_JUNCTION_PAD, "K/W"), "board_thickness": q(BOARD_THICKNESS, "m"),
            "copper_thickness": q(COPPER_THICKNESS, "m"), "conductivity_copper": q(K_COPPER, "W/(m K)"),
            "conductivity_laminate": q(K_LAMINATE, "W/(m K)"), "via_outer_diameter": q(VIA_DRILL, "m"), "via_wall": q(VIA_PLATING, "m"),
            "via_pitch": q(VIA_PITCH, "m"), "most_vias_under_the_pad": MOST_VIAS, "still_air": q(H_STILL_AIR, "W/(m^2 K)"),
            "on_resistance_small_switch": q(R_ON_SMALL, "Ohm"), "switching_energy_small_switch": q(E_SWITCH_SMALL, "J"),
            "list": ASSUMED,
        },
        "loss": {
            "small_switch": {"rms_current": q(small["rms"], "A"), "switching_frequency": q(small["frequency"], "Hz"),
                             "conduction": q(small["conduction"], "W"), "switching": q(small["switching"], "W"), "total": q(loss, "W")},
            "inverter_position": {"total": q(big["loss"], "W"), "ratio_to_small_switch": q(big["loss"] / loss, "1")},
        },
        "elements": {
            "one_via": q(via_resistance(), "K/W"), "laminate_under_pad": q(laminate_under_pad(vias), "K/W"),
            "pad_to_far_side": q(through_resistance(vias), "K/W"),
            "laminate_per_area": q(BOARD_THICKNESS / K_LAMINATE, "m^2 K/W"), "air_film_per_area": q(1.0 / h, "m^2 K/W"),
            "fin_length": q(math.sqrt(K_COPPER * COPPER_THICKNESS / h), "m"),
            "cooled_area": q(2.0 * copper_area - PAD_AREA * 1e4, "cm^2"),
        },
        "chain": {
            "junction_to_pad": q(c["junction_to_pad"], "K/W"), "spreading": q(c["spreading"], "K/W"), "copper_to_air": q(c["film"], "K/W"),
            "board": q(c["board"], "K/W"), "junction_to_ambient": q(c["total"], "K/W"), "fin_efficiency": q(c["fin_efficiency"], "1"),
            "rise_junction_to_pad": q(loss * c["junction_to_pad"], "K"), "rise_spreading": q(loss * c["spreading"], "K"),
            "rise_copper_to_air": q(loss * c["film"], "K"), "rise_total": q(rise, "K"),
            "share_junction_to_pad": q(c["junction_to_pad"] / c["total"], "1"), "share_spreading": q(c["spreading"] / c["total"], "1"),
            "share_copper_to_air": q(c["film"] / c["total"], "1"),
            "ambient": q(t_ambient, "degC"), "copper_edge": q(c["copper_edge"], "degC"), "surface_mean": q(c["copper_mean"], "degC"),
            "pad": q(c["pad"], "degC"), "junction": q(c["junction"], "degC"),
            "margin_to_design_limit": q(lc.T_J_DESIGN - c["junction"], "K"), "within_design_limit": c["junction"] <= lc.T_J_DESIGN,
        },
        "against_area": {
            "what": "the same copper on both faces, the vias and the coefficient as given",
            "rows": [{"copper_area_per_face": q(a, "cm^2"), "isothermal_board": q(R_JUNCTION_PAD + board(a, vias, h)["film"], "K/W"),
                      **row(a, vias, h)} for a in areas],
            "floor": {"what": "junction to ambient with as much copper as you like, for the package and the vias given: "
                              "the heat does not reach the far copper",
                      "junction_to_ambient": q(floor["total"], "K/W"), "board": q(floor["board"], "K/W"),
                      "allowable_loss": q(allowable_loss(FLOOR_AREA_CM2, vias, h, t_ambient), "W")},
        },
        "against_vias": {
            "same_copper_on_both_faces": {"rows": via_rows(None), "gain_of_the_first_nine": gain(None, 0, 9),
                                          "gain_from_nine_to_twenty_five": gain(None, 9, 25)},
            "small_near_copper": {"copper_area_near_face": q(small_near, "cm^2"), "rows": via_rows(small_near),
                                  "gain_of_the_first_nine": gain(small_near, 0, 9), "gain_from_nine_to_twenty_five": gain(small_near, 9, 25)},
        },
        "sensitivity": {
            "what": "the heat-transfer coefficient halved and doubled, everything else unchanged",
            "rows": [{"heat_transfer_coefficient": q(h * factor, "W/(m^2 K)"), **row(copper_area, vias, h * factor, near_area)} for factor in (0.5, 1.0, 2.0)],
        },
        "decision": {
            "design_limit": q(lc.T_J_DESIGN, "degC"), "allowed_rise": q(lc.T_J_DESIGN - t_ambient, "K"),
            "allowable_loss": q(allowable_loss(copper_area, vias, h, t_ambient, top_cm2=near_area), "W"),
            "small_switch": {"loss": q(loss, "W"), "junction": q(c["junction"], "degC"), "within_design_limit": c["junction"] <= lc.T_J_DESIGN},
            "inverter_position": {
                "loss": q(big["loss"], "W"), "junction_to_case": q(lc.R_JC, "K/W"),
                "needed_junction_to_ambient": q(needed, "K/W"),
                "on_the_board": {"copper_area_per_face": q(largest, "cm^2"), "vias": MOST_VIAS,
                                 "junction_to_ambient": q(inverter_board["total"], "K/W"), "junction": q(inverter_board["junction"], "degC"),
                                 "floor_with_any_copper_area": q(inverter_floor["total"], "K/W"),
                                 "within_design_limit": inverter_board["junction"] <= lc.T_J_DESIGN,
                                 "note": "A model extended far outside what any board survives: it shows the size of the gap, not a temperature that would occur."},
                "on_the_heat_sink": {"junction_to_ambient_per_watt_in_one_device": q(lc.effective_resistance(), "K/W"),
                                     "junction": q(big["junction_on_heat_sink"], "degC"),
                                     "within_design_limit": big["junction_on_heat_sink"] <= lc.T_J_DESIGN},
                "heat_sink_needed": inverter_floor["total"] > needed,
            },
        },
        "validation": validation(copper_area, vias, h),
        "cross_check": {"executed": False, "reason": "no AIPE tool computes the resistance of a board from its copper area and vias; "
                                                     "the lab checks itself against the closed form of the annular fin instead"},
        "assumptions": ASSUMED + ["A round two-layer board with the pad at its centre; one heat-transfer coefficient for both faces; "
                                  "steady state; loss independent of temperature."],
        "limitations": ["A model, not a measurement and not a field simulation: no neighbouring heat sources, no enclosure, no dependence "
                        "of the heat-transfer coefficient on orientation, temperature or air flow; nothing leaves by the device body.",
                        lc.LIMITATIONS[0]],
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--copper-area", type=float, default=COPPER_AREA_CM2, help="copper on each face in cm^2 (default: %(default)s)")
    parser.add_argument("--near-area", type=float, default=None, help="copper on the device's face in cm^2, if smaller (default: the same)")
    parser.add_argument("--vias", type=int, default=VIAS, help="thermal vias under the pad (default: %(default)s)")
    parser.add_argument("--h", type=float, default=H_STILL_AIR, help="heat-transfer coefficient in W/(m^2 K) (default: %(default)s)")
    parser.add_argument("--t-ambient", type=float, default=lc.T_AMBIENT, help="ambient temperature in degC (default: %(default)s)")
    args = parser.parse_args()
    return analyse(args.copper_area, args.vias, args.h, args.t_ambient, args.near_area)


if __name__ == "__main__":
    lc.run_cli(main)
