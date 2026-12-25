"""Tests of the labs of the two Foundations lessons on fields and magnetic circuits: default values, independent
recomputation, invariants, trends, limiting cases, invalid inputs and the command line."""
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/foundations"))

import fields_and_induction as fields_lab  # noqa: E402
import magnetic_circuits as magnetic_lab  # noqa: E402

MU_0 = 4e-7 * math.pi
SCRIPTS = {
    "labs/foundations/fields_and_induction.py": ["--turns", "0"],
    "labs/foundations/magnetic_circuits.py": ["--turns", "5"],
}


def v(quantity: dict) -> float:
    return quantity["value"]


def run_cli(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(ROOT / script), *args], capture_output=True, text=True, timeout=180)


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


class FieldsAndInduction(unittest.TestCase):
    def test_default_values(self):
        d = fields_lab.analyse()
        core, at = d["core"], d["core"]["at_the_average_current"]
        self.assertAlmostEqual(v(d["electric_field"]["field"]), 800.0 / 10e-6)
        self.assertAlmostEqual(v(d["electric_field"]["least_thickness"]), 800.0 / 300e6)
        self.assertTrue(d["electric_field"]["withstands"])
        self.assertAlmostEqual(v(d["flux_linkage"]["swing"]), 12.0 * 5e-6)
        self.assertAlmostEqual(v(core["relative_permeability"]), 150e-6 * 0.1 / (400 * 50e-6) / MU_0)
        self.assertAlmostEqual(v(at["field_strength"]), 20 * 2.5 / 0.1)
        self.assertAlmostEqual(v(at["flux_density"]), 0.375)
        self.assertAlmostEqual(v(at["flux"]), 0.375 * 50e-6)
        self.assertAlmostEqual(v(at["flux_density_in_air"]), MU_0 * 500.0)
        self.assertAlmostEqual(v(core["swing"]["flux"]), 3e-6)
        self.assertAlmostEqual(v(core["swing"]["flux_density"]), 0.06)
        self.assertAlmostEqual(v(core["swing"]["current"]), 0.4)
        self.assertAlmostEqual(v(d["energy"]["from_the_inductance"]), 0.5 * 150e-6 * 2.5 ** 2)
        self.assertAlmostEqual(v(d["two_windings"]["volts_per_turn"]), 0.6)
        self.assertEqual(d["validation_status"], "analytical-example")
        self.assertTrue(no_nan(d))

    def test_flux_linkage_is_inductance_times_current_and_turns_times_flux(self):
        d = fields_lab.analyse()
        at, n, l = d["core"]["at_the_average_current"], v(d["inputs"]["turns"]), v(d["inputs"]["inductance"])
        self.assertAlmostEqual(v(at["flux_linkage"]), l * v(d["inputs"]["current"]))
        self.assertAlmostEqual(v(at["flux_linkage"]), n * v(at["flux"]))
        for row in d["flux_linkage"]["curve"]:
            self.assertAlmostEqual(v(row["flux_linkage"]), l * v(row["current"]), places=12)
        # The curve is the running area under the voltage: an independent sum over the samples returns it.
        rows, total = d["flux_linkage"]["curve"], 0.0
        for a, b in zip(rows, rows[1:]):
            total += v(a["voltage"]) * (v(b["time"]) - v(a["time"]))
            self.assertAlmostEqual(total, v(b["flux_linkage_change"]), places=12)
        self.assertAlmostEqual(total, 0.0, places=12)

    def test_energy_of_the_field_is_the_energy_of_the_inductor(self):
        for turns, area in ((20, 50e-6), (40, 50e-6), (10, 120e-6)):
            e = fields_lab.analyse(turns=turns, area=area)["energy"]
            self.assertAlmostEqual(v(e["from_the_inductance"]), v(e["in_the_field_of_the_core"]), places=12)

    def test_trends(self):
        base, more = fields_lab.analyse(), fields_lab.analyse(turns=40)
        # Twice the turns on the same ring for the same inductance: a quarter of the permeability, half the flux swing.
        self.assertAlmostEqual(v(more["core"]["relative_permeability"]), v(base["core"]["relative_permeability"]) / 4)
        self.assertAlmostEqual(v(more["core"]["swing"]["flux_density"]), v(base["core"]["swing"]["flux_density"]) / 2)
        self.assertAlmostEqual(v(more["flux_linkage"]["swing"]), v(base["flux_linkage"]["swing"]))
        self.assertAlmostEqual(v(more["core"]["at_the_average_current"]["field_strength"]), 2 * v(base["core"]["at_the_average_current"]["field_strength"]))
        thin = fields_lab.analyse(thickness=2e-6)["electric_field"]
        self.assertFalse(thin["withstands"])

    def test_two_windings(self):
        w = fields_lab.analyse()["two_windings"]
        self.assertEqual([round(v(r["turns"])) for r in w["against_secondary_turns"]], list(fields_lab.SECONDARY_TURNS))
        for row in w["against_secondary_turns"]:
            self.assertAlmostEqual(v(row["voltage"]) / v(row["turns"]), v(w["volts_per_turn"]))
        same = [r for r in w["against_secondary_turns"] if round(v(r["turns"])) == 20][0]
        self.assertAlmostEqual(v(same["voltage"]), v(w["primary_voltage"]))
        other = fields_lab.analyse(secondary=7)["two_windings"]
        self.assertIn(7, [round(v(r["turns"])) for r in other["against_secondary_turns"]])
        self.assertAlmostEqual(v(other["secondary"]["voltage"]), 12.0 * 7 / 20)

    def test_invalid_inputs(self):
        for kwargs in ({"l": 0.0}, {"v": -1.0}, {"turns": 2.5}, {"turns": 0}, {"area": float("nan")}, {"path": float("inf")},
                       {"secondary": 0}, {"i_avg": 0.1}, {"turns": 2000}, {"thickness": 0.0}, {"l": True}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    fields_lab.analyse(**kwargs)


class MagneticCircuits(unittest.TestCase):
    def test_default_values(self):
        d = magnetic_lab.analyse()
        design = d["design"]
        r_core = 0.08 / (MU_0 * 2000 * 50e-6)
        self.assertAlmostEqual(v(design["peak_current"]), 2.7)
        self.assertAlmostEqual(v(design["least_turns"]), 150e-6 * 2.7 / (0.35 * 50e-6))
        self.assertAlmostEqual(v(design["reluctance_needed"]), 900 / 150e-6, places=3)
        self.assertAlmostEqual(v(design["core_reluctance"]), r_core, places=3)
        self.assertAlmostEqual(v(design["gap_length"]), (6e6 - r_core) * MU_0 * 50e-6)
        self.assertAlmostEqual(v(design["peak_flux_density"]), 0.27)
        self.assertAlmostEqual(v(design["margin_to_saturation"]), 0.08)
        self.assertTrue(design["below_saturation"])
        self.assertAlmostEqual(v(design["without_a_gap"]["inductance"]), 900 / r_core)
        self.assertEqual(d["validation_status"], "numerical-simulation")
        self.assertTrue(no_nan(d))

    def test_inductance_by_two_routes_and_energy_in_two_places(self):
        for kwargs in ({}, {"turns": 24}, {"turns": 45, "mu_r": 900.0}, {"area": 80e-6, "path": 0.12}):
            d = magnetic_lab.analyse(**kwargs)
            design, energy = d["design"], d["energy"]
            self.assertAlmostEqual(v(design["inductance"]), 150e-6, places=12)
            self.assertAlmostEqual(v(design["inductance_from_flux_linkage"]), 150e-6, places=12)
            self.assertAlmostEqual(v(energy["in_the_core"]) + v(energy["in_the_gap"]), v(energy["at_the_peak_current"]), places=12)
            # Energy divides as the reluctances do.
            self.assertAlmostEqual(v(energy["share_in_the_gap"]), v(design["gap_share_of_the_reluctance"]), places=9)
            # Ampere's law at the peak: the ampere-turns are the flux times the reluctance.
            self.assertAlmostEqual(v(design["ampere_turns_at_the_peak"]), v(design["peak_flux"]) * v(design["reluctance_needed"]), places=9)

    def test_trends(self):
        base, more = magnetic_lab.analyse()["design"], magnetic_lab.analyse(turns=40)["design"]
        self.assertGreater(v(more["gap_length"]), v(base["gap_length"]))
        self.assertLess(v(more["peak_flux_density"]), v(base["peak_flux_density"]))
        few = magnetic_lab.analyse(turns=20)["design"]
        self.assertFalse(few["below_saturation"])
        rows = magnetic_lab.analyse()["against_gap"]
        self.assertEqual(len(rows), 7)
        for a, b in zip(rows, rows[1:]):
            self.assertLess(v(a["gap"]), v(b["gap"]))
            self.assertGreater(v(a["inductance"]), v(b["inductance"]))
            self.assertGreater(v(a["peak_flux_density"]), v(b["peak_flux_density"]))
        designed = [r for r in rows if abs(v(r["gap"]) - v(base["gap_length"])) < 1e-12][0]
        self.assertAlmostEqual(v(designed["inductance"]), 150e-6)
        self.assertAlmostEqual(v(designed["peak_flux_density"]), v(base["peak_flux_density"]))

    def test_saturation(self):
        d = magnetic_lab.analyse()
        s, u = d["saturation"], d["saturation"]["under_constant_voltage"]
        # Far below saturation the saturating core is the linear one; far above only the winding in air is left.
        self.assertAlmostEqual(v(s["at_no_current"]["inductance"]), 150e-6, delta=0.02e-6)
        self.assertLess(v(s["at_the_peak_current"]["inductance"]), 150e-6)
        self.assertGreater(v(s["at_the_peak_current"]["inductance"]), 120e-6)
        self.assertAlmostEqual(v(s["inductance_halved"]["inductance"]), 75e-6, places=9)
        self.assertGreater(v(s["inductance_halved"]["current"]), v(d["design"]["peak_current"]))
        last = s["inductance_against_current"][-1]
        self.assertAlmostEqual(v(last["inductance"]), v(s["saturated_inductance"]), delta=0.01e-6)
        falling = [v(r["inductance"]) for r in s["inductance_against_current"]]
        self.assertTrue(all(a >= b for a, b in zip(falling, falling[1:])))
        # The stepped current and the current found from the flux linkage agree; the flux linkage is v t throughout.
        self.assertAlmostEqual(v(u["stop"]["stepped_current"]), v(u["stop"]["current"]), delta=1e-3)
        self.assertAlmostEqual(v(u["stop"]["current"]), 10.0, places=6)
        for row in u["curve"]:
            self.assertAlmostEqual(v(row["flux_density"]) * 30 * 50e-6, 12.0 * v(row["time"]), places=12)
            self.assertGreaterEqual(v(row["current"]) + 1e-12, v(row["linear_current"]))
        self.assertGreater(v(u["stop"]["current"]), 2.5 * v(u["stop"]["linear_current"]))
        # The curve of the material starts on the straight line and ends just above the saturation flux density.
        curve = s["material_curve"]
        self.assertAlmostEqual(v(curve[1]["flux_density"]), v(curve[1]["linear_flux_density"]), delta=1e-4)
        self.assertAlmostEqual(v(curve[-1]["flux_density"]), 0.35, delta=0.002)

    def test_a_linear_limit_of_the_saturating_core(self):
        # With a saturation flux density far above the working range the stepped current is the straight ramp.
        d = magnetic_lab.analyse(b_sat=50.0, i_stop=5.0)["saturation"]["under_constant_voltage"]["stop"]
        self.assertAlmostEqual(v(d["current"]), v(d["linear_current"]), delta=5e-3)

    def test_invalid_inputs(self):
        for kwargs in ({"l": 0.0}, {"turns": 5}, {"turns": 30.5}, {"mu_r": 0.5}, {"b_sat": -0.3}, {"area": float("nan")},
                       {"i_stop": 2.0}, {"ripple": 0.0}, {"path": float("inf")}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    magnetic_lab.analyse(**kwargs)


class CommandLine(unittest.TestCase):
    def test_cli_prints_json(self):
        for script in SCRIPTS:
            with self.subTest(script=script):
                done = run_cli(script)
                self.assertEqual(done.returncode, 0, done.stderr)
                data = json.loads(done.stdout)
                self.assertIn("model", data)
                self.assertIn("limitations", data)
                self.assertIn("not a measurement", " ".join(data["limitations"]))

    def test_cli_failure(self):
        for script, args in SCRIPTS.items():
            with self.subTest(script=script):
                done = run_cli(script, *args)
                self.assertEqual(done.returncode, 2)
                self.assertTrue(done.stderr.startswith("error: "), done.stderr)
                self.assertEqual(done.stdout, "")

    def test_cli_options(self):
        done = run_cli("labs/foundations/fields_and_induction.py", "--secondary-turns", "60")
        self.assertAlmostEqual(v(json.loads(done.stdout)["two_windings"]["secondary"]["voltage"]), 36.0)
        done = run_cli("labs/foundations/magnetic_circuits.py", "--turns", "24")
        self.assertAlmostEqual(v(json.loads(done.stdout)["design"]["peak_flux_density"]), 0.3375)


if __name__ == "__main__":
    unittest.main()
