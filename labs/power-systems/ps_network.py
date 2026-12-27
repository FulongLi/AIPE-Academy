"""What the labs of Power Systems share: the course network as a case that can be solved, and the lab contract.

Purpose
    A library, not a lesson's lab. Several lessons need the voltages of the course network before the lesson that
    teaches the power flow: what a tap does to bus 3, how far a longer cable takes it from the band. This module
    solves the four-bus network of labs/power-systems/network_design.py by repeated substitution on the bus admittance
    matrix, so that those lessons compute with one solver; the lab of the Newton-Raphson lesson solves the same case
    by its own method and a test holds the two together. It also holds the small things every lab needs: a quantity
    with its unit, the checks of an input and the command line of the lab contract.

Inputs (SI units, as arguments of `Case`)
    tap                 position of the tap changer of T1, one of network_design.T1_TAPS (0: nominal ratio)
    load_power          active power of the load at bus 3 in W
    load_power_factor   its power factor, lagging
    converter_power     active power the converter injects at bus 4 in W
    converter_reactive  reactive power it injects in var (positive: it supplies reactive power)
    generator           None (off), or the active power in W that the generator set injects at bus 2 while it
                        holds the voltage of bus 2 at `generator_voltage` per unit
    cable_a_length, cable_b_length   lengths in m

Assumptions
    Balanced three-phase steady state, one phase of the star equivalent, per unit on the common base. Bus 1 is the
    slack bus at 1.0 pu and angle zero. The transformer is its series impedance behind an ideal ratio; its
    magnetising branch and the capacitance of the cables are left out. The load draws constant power whatever its
    voltage. Every parameter is the assumed one of the running design.

Outputs of `solve`
    voltages (complex, per unit), the power entering at bus 1, the generator's power, the current and the loss of
    every branch, the mismatch of the power balance and the number of sweeps.

Validation performed by the module
    The solution is accepted only when the power balance of every bus closes to 1e-10 per unit; the lab raises an
    error otherwise.

Limits
    A model of a small radial network. No voltage-dependent load, no limits of the generator's reactive power, no
    unbalance. A model result, not a measurement.

Reproduce
    python labs/power-systems/ps_network.py
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass

import network_design as nd

MODEL = "aipe-academy-course-network-solver-1"
ASSUMED = list(nd.ASSUMED)
TOLERANCE = 1e-12
BUSES = (1, 2, 3, 4)


def q(value: float, unit: str) -> dict:
    return {"value": value, "unit": unit}


def cq(value: complex, unit: str) -> dict:
    """A complex quantity: real and imaginary part, magnitude and angle in degrees."""
    return {"re": value.real, "im": value.imag, "abs": abs(value), "deg": math.degrees(math.atan2(value.imag, value.real)), "unit": unit}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def finite(name: str, value: float, positive: bool = False, least: float | None = None, most: float | None = None) -> float:
    """A number that is finite and, where asked, positive or inside a range; ValueError with a sentence otherwise."""
    require(isinstance(value, (int, float)) and math.isfinite(value), f"{name} must be a finite number")
    require(not positive or value > 0.0, f"{name} must be positive")
    require(least is None or value >= least, f"{name} must be at least {least}")
    require(most is None or value <= most, f"{name} must be at most {most}")
    return float(value)


def run_cli(main_function) -> None:
    """Print the lab result as JSON; on invalid input print 'error: ...' to stderr and exit with code 2."""
    try:
        result = main_function()
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(2)
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False, allow_nan=False)
    sys.stdout.write("\n")


def header(model: str, status: str, assumptions: list[str], limitations: list[str]) -> dict:
    """The fields every lab result begins with."""
    return {"model": model, "validation_status": status,
            "design": "course network of labs/power-systems/network_design.py; every parameter is representative and assumed, not a measurement",
            "assumptions": assumptions, "limitations": limitations}


@dataclass(frozen=True)
class Case:
    """One operating case of the course network; the defaults are the base case of the design."""
    tap: int = 0
    load_power: float = nd.LOAD_POWER
    load_power_factor: float = nd.LOAD_POWER_FACTOR
    converter_power: float = nd.CONVERTER_POWER
    converter_reactive: float = 0.0
    generator: float | None = None
    generator_voltage: float = 1.0
    cable_a_length: float = nd.CABLE_A_LENGTH
    cable_b_length: float = nd.CABLE_B_LENGTH

    def check(self) -> None:
        require(self.tap in nd.T1_TAPS, f"the tap position must be one of {', '.join(str(t) for t in nd.T1_TAPS)}")
        finite("the load power", self.load_power, least=0.0)
        finite("the power factor of the load", self.load_power_factor, positive=True, most=1.0)
        finite("the converter power", self.converter_power)
        finite("the reactive power of the converter", self.converter_reactive)
        finite("the length of cable A", self.cable_a_length, positive=True)
        finite("the length of cable B", self.cable_b_length, positive=True)
        if self.generator is not None:
            finite("the power of the generator set", self.generator, least=0.0)
            finite("the voltage the generator set holds", self.generator_voltage, least=0.8, most=1.2)

    def ratio(self) -> float:
        """Turns of the 11 kV winding against the nominal number: the per-unit ratio the tap leaves in the diagram."""
        return 1.0 + self.tap * nd.T1_TAP_STEP

    def load(self) -> complex:
        """P + jQ the load draws, per unit."""
        return complex(self.load_power, self.load_power * math.tan(math.acos(self.load_power_factor))) / nd.S_BASE

    def injection(self) -> dict[int, complex]:
        """P + jQ injected at the buses whose power is given, per unit."""
        return {3: -self.load(), 4: complex(self.converter_power, self.converter_reactive) / nd.S_BASE}

    def branches(self) -> dict[tuple[int, int], complex]:
        return {(1, 2): nd.transformer_impedance(), (2, 3): nd.cable_impedance(self.cable_a_length), (2, 4): nd.cable_impedance(self.cable_b_length)}


def admittance_matrix(case: Case = Case()) -> list[list[complex]]:
    """The bus admittance matrix, per unit, rows and columns in the order of the buses 1 to 4.

    The tap stands on the 11 kV side: an ideal ratio a : 1 at bus 1 in front of the transformer impedance, so the
    branch adds y / a^2 to bus 1, y to bus 2 and -y / a between them."""
    y = [[0j] * 4 for _ in BUSES]
    for (m, n), z in case.branches().items():
        a = case.ratio() if (m, n) == (1, 2) else 1.0
        y[m - 1][m - 1] += 1.0 / z / a ** 2
        y[n - 1][n - 1] += 1.0 / z
        y[m - 1][n - 1] -= 1.0 / z / a
        y[n - 1][m - 1] -= 1.0 / z / a
    return y


def solve(case: Case = Case(), sweeps: int | None = None) -> dict:
    """Voltages and flows of the case. `sweeps` stops after that many rounds of substitution (for a lesson that shows
    the rounds); left out, the rounds go on until two rounds agree and the balance of every bus closes."""
    case.check()
    y, given = admittance_matrix(case), case.injection()
    voltage = [1 + 0j, complex(case.generator_voltage if case.generator is not None else 1.0), 1 + 0j, 1 + 0j]
    history = [list(voltage)]

    def current(k: int) -> complex:
        return sum(y[k][m] * voltage[m] for m in range(4))

    done = 0
    for done in range(1, (sweeps if sweeps is not None else 500) + 1):
        before = list(voltage)
        for k in (1, 2, 3):
            if k == 1 and case.generator is not None:
                # A bus that holds P and |V|: the reactive power is what the present voltages ask for.
                reactive = -(voltage[k].conjugate() * current(k)).imag
                s = complex(case.generator / nd.S_BASE, reactive)
            else:
                s = given.get(k + 1, 0j)
            rest = sum(y[k][m] * voltage[m] for m in range(4) if m != k)
            voltage[k] = (s.conjugate() / voltage[k].conjugate() - rest) / y[k][k]
            if k == 1 and case.generator is not None:
                voltage[k] *= case.generator_voltage / abs(voltage[k])
        history.append(list(voltage))
        if sweeps is None and max(abs(a - b) for a, b in zip(voltage, before)) < TOLERANCE:
            break
    injected = [voltage[k] * current(k).conjugate() for k in range(4)]
    wanted = {2: 0j, **given}
    if case.generator is not None:
        wanted[2] = complex(case.generator / nd.S_BASE, injected[1].imag)
    mismatch = max(abs(injected[k - 1] - wanted[k]) for k in (2, 3, 4))
    if sweeps is None:
        require(mismatch < 1e-10 and all(abs(x) > 0.3 for x in voltage), "the power flow of this case does not converge: the network cannot deliver that power")
    flows = {}
    for (m, n), z in case.branches().items():
        a = case.ratio() if (m, n) == (1, 2) else 1.0
        i = (voltage[m - 1] / a - voltage[n - 1]) / z            # current into the receiving end
        flows[(m, n)] = {"current": i, "sent": voltage[m - 1] / a * i.conjugate(), "received": voltage[n - 1] * i.conjugate(),
                         "loss": abs(i) ** 2 * z.real, "reactive_loss": abs(i) ** 2 * z.imag}
    return {"case": case, "voltage": {k + 1: voltage[k] for k in range(4)}, "slack": injected[0],
            "generator": injected[1] if case.generator is not None else 0j,
            "flows": flows, "loss": sum(row["loss"] for row in flows.values()), "mismatch": mismatch, "sweeps": done, "history": history}


def report(case: Case = Case()) -> dict:
    """The solution as the JSON of a lab: quantities with units."""
    s = solve(case)
    amp = nd.i_base(nd.V_BASE_LV)
    return {
        **header(MODEL, "numerical-simulation", ASSUMED, ["A small radial network in balanced steady state; constant-power load; no shunt branches.",
                                                          "A model result, not a measurement."]),
        "inputs": {"tap": case.tap, "load_power": q(case.load_power, "W"), "load_power_factor": q(case.load_power_factor, "1"),
                   "converter_power": q(case.converter_power, "W"), "converter_reactive": q(case.converter_reactive, "var"),
                   "generator_power": q(case.generator if case.generator is not None else 0.0, "W"), "generator_on": case.generator is not None,
                   "cable_a_length": q(case.cable_a_length, "m"), "cable_b_length": q(case.cable_b_length, "m")},
        "voltage": {str(k): cq(x, "pu") for k, x in s["voltage"].items()},
        "from_grid": {"power": q(s["slack"].real * nd.S_BASE, "W"), "reactive_power": q(s["slack"].imag * nd.S_BASE, "var")},
        "generator": {"power": q(s["generator"].real * nd.S_BASE, "W"), "reactive_power": q(s["generator"].imag * nd.S_BASE, "var")},
        "branches": {f"{m}-{n}": {"current": q(abs(row["current"]) * amp, "A"), "loss": q(row["loss"] * nd.S_BASE, "W"),
                                  "reactive_loss": q(row["reactive_loss"] * nd.S_BASE, "var")} for (m, n), row in s["flows"].items()},
        "loss": q(s["loss"] * nd.S_BASE, "W"),
        "within_band": {str(k): abs(abs(x) - 1.0) <= nd.VOLTAGE_BAND for k, x in s["voltage"].items()},
        "checks": {"largest_mismatch": q(s["mismatch"], "pu"), "sweeps": s["sweeps"]},
    }


def main() -> dict:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tap", type=int, default=0, help="tap position of T1 (default: %(default)s)")
    parser.add_argument("--load-power", type=float, default=nd.LOAD_POWER, help="load at bus 3 in W (default: %(default)s)")
    parser.add_argument("--load-power-factor", type=float, default=nd.LOAD_POWER_FACTOR, help="its power factor, lagging (default: %(default)s)")
    parser.add_argument("--converter-power", type=float, default=nd.CONVERTER_POWER, help="injection at bus 4 in W (default: %(default)s)")
    parser.add_argument("--converter-reactive", type=float, default=0.0, help="reactive injection at bus 4 in var (default: %(default)s)")
    parser.add_argument("--generator", type=float, default=None, help="power of the generator set in W; it then holds bus 2 at 1.0 pu (default: off)")
    args = parser.parse_args()
    return report(Case(tap=args.tap, load_power=args.load_power, load_power_factor=args.load_power_factor, converter_power=args.converter_power,
                       converter_reactive=args.converter_reactive, generator=args.generator))


if __name__ == "__main__":
    run_cli(main)
