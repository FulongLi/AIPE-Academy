"""Tests of the lab of the lesson on quantities, units and estimation: default values, independent recomputation,
trends, limiting cases, invalid inputs and the command line."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lesson_checks import lab_runs_and_refuses, no_nan, v  # noqa: E402

import quantities_estimation as lab  # noqa: E402

SCRIPT = "labs/foundations/quantities_estimation.py"


class DefaultValues(unittest.TestCase):
    def setUp(self):
        self.d = lab.analyse()

    def test_the_result_is_complete_and_finite(self):
        self.assertTrue(no_nan(self.d))
        self.assertEqual(self.d["validation_status"], "analytical-example")
        self.assertIn("not a measurement", self.d["limitations"][0])

    def test_the_units_of_the_course(self):
        units = {row["symbol"]: row for row in self.d["units"]}
        self.assertEqual(set(units), {"s", "A", "K", "Hz", "C", "W", "J", "V", "Ohm", "F", "Wb", "H", "T"})
        self.assertEqual([s for s, row in units.items() if row["built_from"] == "base unit"], ["s", "A", "K"])
        self.assertEqual(units["V"]["base_units"], "kg m^2 s^-3 A^-1")
        self.assertEqual(units["F"]["base_units"], "kg^-1 m^-2 s^4 A^2")
        self.assertEqual(units["H"]["base_units"], "kg m^2 s^-2 A^-2")
        # The same unit reached by another road: W = V A, J = W s, Ohm = V / A, F = C / V, H = V s / A = Wb / A.
        for symbol, other in (("W", "V*A"), ("J", "V*A*s"), ("Ohm", "W/A^2"), ("F", "A*s/V"), ("H", "Wb/A"), ("H", "Ohm*s"), ("T", "V*s/m^2")):
            self.assertEqual(lab.dimension(other), lab.UNITS[symbol][3], f"{symbol} = {other}")

    def test_units_carried_through_formulas(self):
        checks = {row["units_put_in"]: row for row in self.d["unit_checks"]}
        self.assertEqual(checks["Ohm*F"]["comes_out_in"], "s")
        self.assertAlmostEqual(v(checks["Ohm*F"]["value"]), 4.8 * 100e-6)
        self.assertEqual(checks["H/Ohm"]["comes_out_in"], "s")
        self.assertAlmostEqual(v(checks["H/Ohm"]["value"]), 150e-6 / 4.8)
        self.assertEqual((checks["Ohm/H"]["comes_out_in"], checks["Ohm/H"]["units_agree"]), ("Hz", False))
        self.assertEqual(checks["H*A^2"]["comes_out_in"], "J")
        self.assertEqual(checks["F*V^2"]["comes_out_in"], "J")
        self.assertEqual(checks["A*s"]["comes_out_in"], "C")

    def test_prefixes_and_slips(self):
        table = self.d["prefixes"]["table"]
        self.assertEqual([row["power_of_ten"] for row in table], [-12, -9, -6, -3, 0, 3, 6])
        energy, period = self.d["prefixes"]["slips"]
        self.assertAlmostEqual(v(energy["right"]), 0.5 * 100e-6 * 144.0)
        self.assertAlmostEqual(v(energy["wrong_over_right"]), 1000.0)
        self.assertAlmostEqual(v(period["right"]), 10e-6)
        self.assertAlmostEqual(v(period["wrong_over_right"]), 1e-3)

    def test_engineering_notation(self):
        for value, mantissa, prefix in ((150e-6, 150.0, "\u03bc"), (10e-6, 10.0, "\u03bc"), (100e3, 100.0, "k"), (2.5, 2.5, ""),
                                        (0.0072, 7.2, "m"), (10e3, 10.0, "k"), (1e-9, 1.0, "n"), (999.0, 999.0, ""), (1000.0, 1.0, "k")):
            found = lab.engineering(value)
            self.assertAlmostEqual(found["mantissa"], mantissa, places=9)
            self.assertEqual(found["prefix"], prefix)

    def test_the_scale_of_the_course(self):
        scale = self.d["scale"]
        self.assertEqual(len(scale["quantities"]), 13)
        self.assertAlmostEqual(v(scale["decades_spanned"]), 10.0)
        for row in scale["quantities"]:
            self.assertAlmostEqual(10 ** v(row["decades_from_one"]), v(row["quantity"]))

    def test_the_small_calculations(self):
        b = self.d["built_from_units"]
        self.assertAlmostEqual(v(b["power"]), 30.0)
        self.assertAlmostEqual(v(b["current"]), 2.5)
        self.assertAlmostEqual(v(b["energy_to_the_load_in_one_period"]), 300e-6)
        self.assertAlmostEqual(v(b["charge_in_one_period"]), 25e-6)
        self.assertAlmostEqual(v(b["charge_of_the_capacitor"]), 1.2e-3)
        self.assertAlmostEqual(v(b["current_ripple"]), 0.4)
        self.assertAlmostEqual(v(b["energy_of_the_inductor"]), 468.75e-6)
        self.assertAlmostEqual(v(b["energy_of_the_capacitor"]), 7.2e-3)

    def test_tolerances(self):
        rc, lr, energy = self.d["tolerance"]
        self.assertAlmostEqual(v(rc["lowest"]), 480e-6 * 0.9 * 0.8)
        self.assertAlmostEqual(v(rc["highest"]), 480e-6 * 1.1 * 1.2)
        self.assertAlmostEqual(v(lr["lowest"]), 150e-6 * 0.8 / (4.8 * 1.1))
        self.assertAlmostEqual(v(lr["highest"]), 150e-6 * 1.2 / (4.8 * 0.9))
        self.assertAlmostEqual(v(energy["lowest_relative"]), 0.8)
        self.assertEqual({row["figures_that_mean_something"] for row in self.d["tolerance"]}, {2})

    def test_power_budgets(self):
        c, i = self.d["converter"], self.d["inverter"]
        self.assertAlmostEqual(v(c["input_power"]), 30.0 / 0.95)
        self.assertAlmostEqual(v(c["loss"]), 30.0 / 0.95 - 30.0)
        self.assertAlmostEqual(v(c["input_current"]), 30.0 / 0.95 / 24.0)
        self.assertAlmostEqual(v(i["input_power"]), 10e3 / 0.98)
        self.assertAlmostEqual(v(i["loss"]), 10e3 / 0.98 - 10e3)
        self.assertAlmostEqual(v(i["heat_in_one_hour"]), v(i["loss"]) * 3600.0, places=4)
        self.assertAlmostEqual(v(i["heat_in_one_hour_in_kilowatt_hours"]), v(i["loss"]) / 1e3)
        self.assertAlmostEqual(v(i["loss_relative_to_output"]), 1 / 0.98 - 1)

    def test_rounding_too_early(self):
        r = self.d["rounding"]
        self.assertAlmostEqual(v(r["input_power_rounded_to_two_figures"]), 32.0)
        self.assertAlmostEqual(v(r["loss_from_the_rounded_input_power"]), 2.0)
        self.assertAlmostEqual(v(r["error_of_that_loss"]), 2.0 / (30.0 / 0.95 - 30.0) - 1.0)

    def test_estimates(self):
        e = self.d["estimates"]
        self.assertAlmostEqual(v(e["band"]), 3.0)
        inductor, capacitor, charge, time = e["results"]
        self.assertAlmostEqual(v(inductor["estimate"]), 0.5 * 200e-6 * 9.0)
        self.assertAlmostEqual(v(capacitor["estimate"]), 0.5 * 100e-6 * 100.0)
        self.assertAlmostEqual(v(charge["estimate"]), 3.0 * 10e-6)
        self.assertAlmostEqual(v(time["estimate"]), 200.0 / 30.0)
        self.assertAlmostEqual(v(time["exact"]), 240.0 / (30.0 / 0.95))
        self.assertTrue(all(row["within_the_band"] for row in e["results"]))

    def test_battery(self):
        b = self.d["battery"]
        self.assertAlmostEqual(v(b["charge"]), 36000.0)
        self.assertAlmostEqual(v(b["energy"]), 864000.0)
        self.assertAlmostEqual(v(b["energy_in_watt_hours"]), 240.0)
        self.assertAlmostEqual(v(b["running_time_in_hours"]), 7.6)


class TrendsAndLimits(unittest.TestCase):
    def test_rounding_to_figures_rounds_a_five_up(self):
        self.assertEqual(lab.round_figures(2.5, 1), 3.0)
        self.assertEqual(lab.round_figures(150e-6, 1), 200e-6)
        self.assertEqual(lab.round_figures(31.5789, 2), 32.0)
        self.assertEqual(lab.round_figures(0.0449, 1), 0.04)
        self.assertEqual(lab.round_figures(12.0, 1), 10.0)

    def test_the_loss_falls_as_the_efficiency_rises(self):
        rows = lab.analyse()["against_efficiency"]
        self.assertEqual([round(100 * v(r["efficiency"])) for r in rows], [80, 85, 90, 95, 97, 98, 99])
        losses = [v(r["loss"]) for r in rows]
        self.assertEqual(losses, sorted(losses, reverse=True))
        for row in rows:
            self.assertAlmostEqual(v(row["input_power"]) - v(row["loss"]), 10e3)
            self.assertAlmostEqual(v(row["output_power"]) / v(row["input_power"]), v(row["efficiency"]))
        # From 98 % to 99 % the loss falls to about half; the default inverter is the 98 % row.
        self.assertAlmostEqual(v(rows[6]["loss"]) / v(rows[5]["loss"]), 0.495, places=3)
        self.assertEqual(rows[5], lab.analyse()["inverter"])

    def test_an_efficiency_close_to_one_loses_almost_nothing(self):
        d = lab.analyse(efficiency=0.999999)
        self.assertLess(v(d["converter"]["loss"]), 1e-4)
        self.assertAlmostEqual(v(d["battery"]["running_time_in_hours"]), 8.0, places=4)

    def test_other_inputs(self):
        d = lab.analyse(battery_capacity=20.0, efficiency=0.9)
        self.assertAlmostEqual(v(d["battery"]["running_time_in_hours"]), 480.0 * 0.9 / 30.0)
        self.assertGreater(v(d["converter"]["loss"]), 2 * v(lab.analyse()["converter"]["loss"]))
        d = lab.analyse(input_voltage=48.0, output_voltage=12.0, load_resistance=2.4, frequency=200e3)
        self.assertAlmostEqual(v(d["built_from_units"]["duty_cycle"]), 0.25)
        self.assertAlmostEqual(v(d["built_from_units"]["current_ripple"]), 36.0 * 0.25 * 5e-6 / 150e-6)
        self.assertTrue(no_nan(d))

    def test_unknown_units_are_refused(self):
        with self.assertRaises(ValueError):
            lab.dimension("V*parsec")


class InvalidInputs(unittest.TestCase):
    def test_non_positive_and_non_finite_values(self):
        for kwargs in ({"input_voltage": 0.0}, {"inductance": -1e-6}, {"capacitance": float("nan")}, {"frequency": float("inf")},
                       {"load_resistance": True}, {"battery_capacity": 0.0}, {"inverter_power": -1.0}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)

    def test_inconsistent_values(self):
        for kwargs in ({"efficiency": 1.0}, {"inverter_efficiency": 1.2}, {"output_voltage": 24.0}, {"output_voltage": 30.0}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)


class CommandLine(unittest.TestCase):
    def test_the_lab_runs_and_refuses_a_bad_input(self):
        result = lab_runs_and_refuses(self, SCRIPT, ["--efficiency", "1.5"])
        self.assertEqual(result["model"], lab.MODEL)
        self.assertEqual(result["battery"]["running_time_in_hours"]["unit"], "h")


if __name__ == "__main__":
    unittest.main()
