"""Shared model for the lessons on magnetic components (standard library only; a library, not a lab).

The labs inductor_design.py, magnetic_losses.py and transformer_design.py use one core, one material and one set of
formulas, defined here, so that their numbers fit together. The inductor is the 150 uH of the switching cell of the
first lesson (2.5 A with 0.4 A of ripple at 100 kHz).

Everything about core and material is assumed, of the size found in small ferrite cores for power converters, and
describes no product:

    core       effective area 50 mm^2, magnetic path 80 mm, window 16 mm high and 3.2 mm wide, mean turn 50 mm
    material   relative permeability 2000, saturation at 0.35 T when hot, design limit 0.27 T
               (area, path, permeability and saturation are those of the inductor that the Foundations lab
               labs/foundations/magnetic_circuits.py sketches: 30 turns and a gap of 0.34 mm; here it is designed completely)
               core loss 100 kW/m^3 at 100 kHz and 100 mT for a sine, rising with frequency to the power 1.4 and
               with flux density to the power 2.5 (the Steinmetz form)
    copper     resistivity 2.3e-8 Ohm m (at about 100 degC)

Formulas
    reluctance      core l_e / (mu0 mu_r A_e), air gap l_g / (mu0 A_e); no fringing
    core loss       Steinmetz for a sine; for other waveforms the improved generalised Steinmetz equation, in which
                    every piece of the flux waveform contributes with its own rate of change
    winding         skin depth sqrt(rho / (pi f mu0)); AC resistance of a layered winding from Dowell's one-dimensional
                    solution, with a round wire replaced by a square one of equal area and the layer by a foil

Limits: no fringing at the gap, no DC bias in the core loss, no temperature dependence, a one-dimensional field in
the window. Model results, not measurements.
"""
from __future__ import annotations

import dataclasses
import math

import inverter_core as core

q = core.q
positive = core.positive
finite = core.finite
run_cli = core.run_cli

MU0 = 4.0e-7 * math.pi          # H/m
RHO_COPPER = 2.3e-8             # Ohm m, at about 100 degC
NOTE = "Core, material and winding figures are assumed, of the size found in small ferrite cores; they describe no product."


@dataclasses.dataclass(frozen=True)
class Core:
    """An assumed ferrite core of E shape with its material (no product)."""

    area: float = 50e-6            # m^2, effective cross-section A_e
    path: float = 80e-3            # m, effective magnetic path l_e
    window_height: float = 16e-3   # m, along the winding
    window_width: float = 3.2e-3   # m, across the layers
    mean_turn: float = 50e-3       # m, mean length of a turn
    mu_r: float = 2000.0
    b_sat: float = 0.35            # T, hot
    b_design: float = 0.27         # T, limit used in design
    loss_reference: float = 100e3  # W/m^3 at the reference point, sinusoidal flux
    f_reference: float = 100e3     # Hz
    b_reference: float = 0.1       # T, amplitude
    alpha: float = 1.4
    beta: float = 2.5
    r_thermal: float = 30.0        # K/W, component to ambient

    @property
    def volume(self) -> float:
        return self.area * self.path

    @property
    def window_area(self) -> float:
        return self.window_height * self.window_width

    def reluctance(self) -> float:
        return self.path / (MU0 * self.mu_r * self.area)

    def gap_reluctance(self, gap: float) -> float:
        return gap / (MU0 * self.area)

    def steinmetz_k(self) -> float:
        return self.loss_reference / (self.f_reference ** self.alpha * self.b_reference ** self.beta)

    def loss_density_sine(self, frequency: float, amplitude: float) -> float:
        """Steinmetz: W/m^3 for a sinusoidal flux density of the given amplitude."""
        return self.steinmetz_k() * frequency ** self.alpha * amplitude ** self.beta

    def igse_k(self, steps: int = 20000) -> float:
        """The coefficient of the improved generalised Steinmetz equation that reproduces Steinmetz for a sine."""
        integral = sum(abs(math.cos(2.0 * math.pi * (k + 0.5) / steps)) ** self.alpha for k in range(steps)) * 2.0 * math.pi / steps
        return self.steinmetz_k() / ((2.0 * math.pi) ** (self.alpha - 1.0) * integral * 2.0 ** (self.beta - self.alpha))

    def loss_density_triangle(self, frequency: float, amplitude: float, duty: float = 0.5) -> float:
        """iGSE for a triangular flux density that rises for the share `duty` of the period and falls for the rest:
        (1/T) sum over the two pieces of k_i |dB/dt|^alpha (2 B)^(beta - alpha) dt."""
        swing = 2.0 * amplitude
        shape = duty ** (1.0 - self.alpha) + (1.0 - duty) ** (1.0 - self.alpha)
        return self.igse_k() * frequency ** self.alpha * swing ** self.beta * shape


CORE = Core()


def skin_depth(frequency: float, resistivity: float = RHO_COPPER) -> float:
    return math.sqrt(resistivity / (math.pi * frequency * MU0))


def dowell(ratio: float, layers: float) -> float:
    """AC over DC resistance of a winding of `layers` layers, each `ratio` skin depths thick (Dowell, sinusoidal current)."""
    if ratio < 1e-6:
        return 1.0
    skin = (math.sinh(2.0 * ratio) + math.sin(2.0 * ratio)) / (math.cosh(2.0 * ratio) - math.cos(2.0 * ratio))
    proximity = (math.sinh(ratio) - math.sin(ratio)) / (math.cosh(ratio) + math.cos(ratio))
    return ratio * (skin + 2.0 * (layers * layers - 1.0) / 3.0 * proximity)


def dowell_square(ratio: float, layers: float, orders: int = 199) -> float:
    """AC over DC resistance for a square-wave current whose fundamental has the frequency that `ratio` belongs to:
    each odd harmonic h carries the share 8 / (pi h)^2 of the mean square and meets a layer sqrt(h) times thicker
    in skin depths. The shares are normalised over the harmonics that are counted."""
    weights = [(h, 1.0 / (h * h)) for h in range(1, orders + 1, 2)]
    total = sum(w for _, w in weights)
    return sum(w * dowell(ratio * math.sqrt(h), layers) for h, w in weights) / total


def round_wire(diameter: float, turns: int, frequency: float, core_: Core = CORE, layers: int | None = None) -> dict:
    """A winding of round wire: DC resistance, layers, and the AC resistance factor at `frequency`.

    A layer of round wires is replaced by a foil of the same copper area: a square conductor of side
    d sqrt(pi / 4), stretched to the full window height, which lowers its effective conductivity by the share of the
    height that copper fills. Without `layers` the winding takes as few layers as the window height allows. The
    turns are shared evenly among the layers, and each layer is spread over the window height."""
    area = math.pi * diameter * diameter / 4.0
    per_layer = max(int(core_.window_height / diameter), 1)
    if layers is None:
        layers = math.ceil(turns / per_layer)   # as few layers as the window height allows
    widest = math.ceil(turns / layers)          # the turns are shared evenly among the layers
    side = diameter * math.sqrt(math.pi / 4.0)
    porosity = min(widest * side / core_.window_height, 1.0)
    ratio = side * math.sqrt(porosity) / skin_depth(frequency)
    r_dc = RHO_COPPER * turns * core_.mean_turn / area
    return {"area": area, "per_layer": widest, "fits_per_layer": per_layer, "layers": layers, "porosity": porosity, "thickness_in_skin_depths": ratio,
            "r_dc": r_dc, "factor": dowell(ratio, layers), "build": layers * diameter,
            "fill": turns * area / core_.window_area}
