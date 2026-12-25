"""Tests of the lab on conducted noise: default values, the Fourier series and the two noise paths against independent
calculations, trends, limiting cases, agreement with the switching-cell lab of the running design, invalid inputs and
the command line."""
import cmath
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT / "labs/power-electronics"
sys.path.insert(0, str(LABS))

import emi_conducted as lab  # noqa: E402
import switching_cell  # noqa: E402

SCRIPT = LABS / "emi_conducted.py"


def v(quantity: dict) -> float:
    return quantity["value"]


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


def switch_current(t: float, edge: float = 40e-9) -> float:
    """The pulse of the default design written out by hand: 2.3 A to 2.7 A during 5 us of every 10 us."""
    t = t % 10e-6
    ramp = 2.3 + 0.4 * t / 5e-6
    if t < edge:
        return (2.3 + 0.4 * edge / 5e-6) * t / edge
    if t <= 5e-6:
        return ramp
    return 2.7 * (1.0 - (t - 5e-6) / edge) if t < 5e-6 + edge else 0.0


def harmonic_by_integration(function, order: int, period: float = 10e-6, steps: int = 40000) -> float:
    """Amplitude of a harmonic by the trapezoidal rule over one period (independent of the lab's series)."""
    total = 0j
    for k in range(steps):
        t = k * period / steps
        total += function(t) * cmath.exp(-2j * math.pi * order * t / period)
    return 2.0 * abs(total) / steps


def solve2(a11, a12, a21, a22, b1, b2):
    det = a11 * a22 - a12 * a21
    return (b1 * a22 - a12 * b2) / det, (a11 * b2 - a21 * b1) / det


def dm_nodal(f: float, current: float, inductance: float | None) -> float:
    """Voltage across the measuring impedance of one line from a nodal solution of the differential-mode circuit, ideal parts."""
    w = 2.0 * math.pi * f
    y_in = 1.0 / (0.05 + 1.0 / (1j * w * 10e-6))
    if inductance is None:
        return abs(current / (y_in + 1.0 / 100.0)) / 2.0
    y_l, y_out = 1.0 / (1j * w * inductance), 1j * w * 2.2e-6 + 1.0 / 100.0
    _, v2 = solve2(y_in + y_l, -y_l, -y_l, y_l + y_out, current, 0.0)
    return abs(v2) / 2.0


def cm_nodal(f: float, voltage: float, inductance: float | None, chassis: float = 1e-9) -> float:
    """Voltage across the measuring impedance of one line from a nodal solution of the common-mode circuit, ideal parts."""
    w = 2.0 * math.pi * f
    y_s = 1j * w * 20e-12
    if inductance is None:
        return abs(voltage * y_s / (y_s + 1.0 / 25.0))
    y_y, y_l = 1j * w * 2.0 * chassis, 1.0 / (1j * w * inductance)
    _, v2 = solve2(y_s + y_y + y_l, -y_l, -y_l, y_l + 1.0 / 25.0, voltage * y_s, 0.0)
    return abs(v2)


class Defaults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def test_contract(self):
        r = self.r
        self.assertEqual(r["model"], lab.MODEL)
        self.assertEqual(r["validation_status"], "analytical-example")
        self.assertTrue(r["assumptions"] and r["limitations"])
        self.assertTrue(no_nan(r))
        self.assertEqual(r["aipe_tool"]["executed"], False)
        self.assertIn("no AIPE tool", r["aipe_tool"]["skipped"])
        self.assertTrue(any("not compliance guidance" in line for line in r["limitations"]))
        self.assertTrue(any("no standard" in line for line in r["assumptions"]))

    def test_the_running_design_is_the_switching_cell(self):
        cell = switching_cell.analyse(simulate=False)["buck"]
        run = self.r["running_design"]
        self.assertAlmostEqual(v(run["input_current_average_without_edges"]), v(cell["upper_position"]["average"]), places=12)
        self.assertAlmostEqual(v(run["input_current_average_without_edges"]), v(cell["input_current"]), places=12)
        self.assertAlmostEqual(v(run["input_current_rms_without_edges"]), v(cell["upper_position"]["rms"]), places=12)
        self.assertEqual(v(run["inductor_ripple"]), v(cell["inductor_ripple"]))
        self.assertEqual((v(run["pulse_from"]), v(run["pulse_to"])), (v(cell["inductor_current_min"]), v(cell["inductor_current_max"])))
        self.assertEqual(v(run["output_voltage"]), v(cell["output_voltage"]))
        # With the assumed edges the pulse differs from the ideal one by less than a thousandth.
        self.assertAlmostEqual(v(run["input_current_average"]) / v(cell["input_current"]), 1.0, delta=1e-3)
        self.assertAlmostEqual(v(run["input_current_rms"]) / v(cell["upper_position"]["rms"]), 1.0, delta=1e-3)

    def test_default_values(self):
        r = self.r
        dm, cm, lim, flt = r["differential_mode"], r["common_mode"], r["limit"], r["filter"]
        self.assertAlmostEqual(v(dm["envelope"]["first_corner"]), 1.0 / (math.pi * 5e-6), places=6)
        self.assertAlmostEqual(v(dm["envelope"]["second_corner"]), 1.0 / (math.pi * 40e-9), places=3)
        third = dm["harmonics"][2]
        self.assertEqual((third["order"], v(third["frequency"])), (3, 300e3))
        # Close to the third harmonic of a rectangle of 2.5 A: 2 x 2.5 / (3 pi).
        self.assertAlmostEqual(v(third["current_amplitude"]), 2.0 * 2.5 / (3.0 * math.pi), delta=2e-3)
        self.assertAlmostEqual(v(cm["current_pulse"]), 20e-12 * 24.0 / 40e-9, places=12)
        self.assertAlmostEqual(v(cm["envelope"]["flat_current_between_the_corners"]), 4.0 * 24.0 * 20e-12 * 100e3, places=12)
        self.assertAlmostEqual(v(cm["harmonics"][2]["current_amplitude"]), 192e-6, delta=1e-6)
        for mode, expected in (("differential_mode", 82.72), ("common_mode", 70.61)):
            need = lim[mode]
            self.assertEqual(need["deciding_harmonic"]["order"], 3)
            self.assertTrue(need["the_lowest_harmonic_in_the_range_decides"])
            self.assertAlmostEqual(v(need["level"]), expected, delta=0.01)
            self.assertAlmostEqual(v(need["required_attenuation"]), v(need["level"]) - 52.0 + 6.0, places=9)
            self.assertAlmostEqual(v(need["required_corner"]), 300e3 / 10.0 ** (v(need["required_attenuation"]) / 40.0), places=6)
        self.assertEqual(v(flt["differential_mode"]["inductance"]), 10e-6)
        self.assertEqual(v(flt["common_mode"]["inductance"]), 3.3e-3)
        self.assertEqual(v(flt["common_mode"]["capacitance_per_line"]), 1e-9)
        self.assertAlmostEqual(v(flt["differential_mode"]["corner_frequency"]), 1.0 / (2.0 * math.pi * math.sqrt(10e-6 * 2.2e-6)), places=6)
        self.assertAlmostEqual(v(flt["common_mode"]["corner_frequency"]), 1.0 / (2.0 * math.pi * math.sqrt(3.3e-3 * 2e-9)), places=6)
        self.assertEqual(r["after"]["verdict"], "limit and margin met")
        self.assertTrue(r["after"]["the_sum_stays_below_the_limit"])

    def test_the_series_equals_an_independent_integration(self):
        dm = self.r["differential_mode"]["harmonics"]
        for order in (1, 2, 3, 4, 5, 9, 14):
            self.assertAlmostEqual(v(dm[order - 1]["current_amplitude"]), harmonic_by_integration(switch_current, order), delta=2e-6)

        def node(t: float, edge: float = 40e-9) -> float:
            """The switch-node voltage written out by hand: a trapezoid of 24 V with the edges of the current."""
            t = t % 10e-6
            if t < edge:
                return 24.0 * t / edge
            return 24.0 if t <= 5e-6 else max(24.0 * (1.0 - (t - 5e-6) / edge), 0.0)

        cm = self.r["common_mode"]["harmonics"]
        for order in (1, 3, 7, 15):
            self.assertAlmostEqual(v(cm[order - 1]["node_voltage_amplitude"]), harmonic_by_integration(node, order), delta=2e-5)
        # With a duty cycle of one half the even harmonics of the trapezoid vanish.
        self.assertLess(v(cm[1]["node_voltage_amplitude"]), 1e-9)

    def test_the_levels_equal_a_nodal_solution(self):
        r = self.r
        rows = {row["order"]: row for row in r["spectrum"]}
        for order in (3, 5, 31, 199):
            f = order * 100e3
            i_n = harmonic_by_integration(switch_current, order)
            v_n = lab.amplitude(lab.node_knots(24.0, 0.5, 10e-6, 40e-9), 10e-6, order)
            for key, value in (("dm_before", dm_nodal(f, i_n, None)), ("dm_ideal", dm_nodal(f, i_n, 10e-6)),
                               ("cm_before", cm_nodal(f, v_n, None)), ("cm_ideal", cm_nodal(f, v_n, 3.3e-3))):
                self.assertAlmostEqual(v(rows[order][key]), 20.0 * math.log10(value / math.sqrt(2.0) / 1e-6), delta=0.01, msg=f"{key} at {order}")

    def test_the_levels_are_what_the_lesson_says_they_are(self):
        r = self.r
        third = r["differential_mode"]["harmonics"][2]
        z = v(r["differential_mode"]["input_capacitor_impedance_at_deciding_harmonic"])
        self.assertAlmostEqual(z, abs(0.05 + 1.0 / (2j * math.pi * 300e3 * 10e-6)), places=9)
        # Half of the voltage across the input capacitor, which the 100 Ohm of the two measuring impedances hardly load.
        self.assertAlmostEqual(v(third["line_level"]), 20.0 * math.log10(v(third["current_rms"]) * z / 2.0 / 1e-6), delta=0.01)
        cm = r["common_mode"]["harmonics"][2]
        self.assertAlmostEqual(v(cm["line_level"]), 20.0 * math.log10(v(cm["current_rms"]) * 25.0 / 1e-6), places=9)

    def test_filter_sizing(self):
        r = self.r
        dm, cm = r["filter"]["differential_mode"], r["filter"]["common_mode"]
        self.assertAlmostEqual(v(dm["least_inductance"]), 1.0 / ((2.0 * math.pi * v(r["limit"]["differential_mode"]["required_corner"])) ** 2 * 2.2e-6), places=12)
        self.assertGreaterEqual(v(dm["inductance"]), v(dm["least_inductance"]))
        self.assertLess(lab.DM_INDUCTANCES[lab.DM_INDUCTANCES.index(v(dm["inductance"])) - 1], v(dm["least_inductance"]))
        # The capacitors to chassis: the largest available pair within the assumed allowance of the equipment.
        total = 2.4e-9
        self.assertEqual(v(cm["largest_total_capacitance_to_chassis"]), total)
        self.assertEqual(v(cm["total_capacitance_to_chassis"]), 2e-9)
        self.assertEqual([v(q) for q in r["parasitics"].values() if isinstance(q, dict)], [10e-12, 10e-12, 10e3, 30e3, 5e-9, 0.01])
        self.assertLessEqual(2.0 * v(cm["capacitance_per_line"]), total)
        self.assertGreater(2.0 * lab.CHASSIS_CAPACITANCES[lab.CHASSIS_CAPACITANCES.index(v(cm["capacitance_per_line"])) + 1], total)
        self.assertGreaterEqual(v(cm["inductance"]), v(cm["least_inductance"]))
        self.assertLess(lab.CM_INDUCTANCES[lab.CM_INDUCTANCES.index(v(cm["inductance"])) - 1], v(cm["least_inductance"]))
        for block in (dm, cm):
            first, last = block["attenuation"][0], block["attenuation"][-1]
            self.assertEqual((v(first["frequency"]), v(last["frequency"])), (300e3, 20e6))
            # At the deciding harmonic the parts still behave: all three figures agree within 2 dB.
            self.assertAlmostEqual(v(first["ideal_parts"]), v(first["asymptote"]), delta=0.5)
            self.assertAlmostEqual(v(first["with_parasitics"]), v(first["ideal_parts"]), delta=2.0)
            # At the end of the range the ideal filter follows its asymptote; the real one has lost tens of decibels.
            self.assertAlmostEqual(v(last["ideal_parts"]), v(last["asymptote"]), delta=0.5)
            self.assertLess(v(last["with_parasitics"]), v(last["ideal_parts"]) - 35.0)
            self.assertGreaterEqual(v(first["ideal_parts"]), v(r["limit"]["differential_mode" if block is dm else "common_mode"]["required_attenuation"]))

    def test_margins(self):
        r = self.r
        after = r["after"]
        for mode in ("dm", "cm"):
            self.assertLess(v(after["before_filtering"][mode]["smallest_margin"]), 0.0)
            for parts in ("ideal_parts", "with_parasitics"):
                self.assertGreaterEqual(v(after[parts][mode]["smallest_margin"]), 6.0)
                self.assertEqual(v(after[parts][mode]["at"]), 300e3)
        # Two modes that each keep 6 dB cannot exceed the limit together, even in phase.
        self.assertGreaterEqual(v(after["with_parasitics"]["sum"]["smallest_margin"]), 0.0)
        for row in r["spectrum"]:
            self.assertLessEqual(v(row["sum_real"]), max(v(row["dm_real"]), v(row["cm_real"])) + 20.0 * math.log10(2.0) + 1e-9)

    def test_rows_against_the_inductance(self):
        rows = self.r["against_dm_inductance"]
        self.assertEqual([v(row["dm_inductance"]) for row in rows], list(lab.DM_INDUCTANCES))
        self.assertLessEqual(len(rows), 12)
        attenuation = [v(row["attenuation_at_deciding_harmonic"]) for row in rows]
        self.assertEqual(attenuation, sorted(attenuation))
        corners = [v(row["corner_frequency"]) for row in rows]
        self.assertEqual(corners, sorted(corners, reverse=True))
        for row in rows:
            self.assertAlmostEqual(v(row["corner_frequency"]), 1.0 / (2.0 * math.pi * math.sqrt(v(row["dm_inductance"]) * 2.2e-6)), places=6)
            self.assertEqual(row["verdict"], lab.verdict(v(row["smallest_margin"]), 6.0))
            self.assertEqual(v(row["smallest_margin_at"]), 300e3)
            self.assertAlmostEqual(v(row["smallest_margin"]), 52.0 - v(self.r["limit"]["differential_mode"]["level"])
                                   + v(row["attenuation_at_deciding_harmonic"]), places=9)
        self.assertEqual({row["verdict"] for row in rows}, {"above the assumed limit", "limit met, margin not",
                                                            "limit and margin met"})
        chosen = next(row for row in rows if v(row["dm_inductance"]) == 10e-6)
        self.assertEqual(v(chosen["smallest_margin"]), v(self.r["after"]["with_parasitics"]["dm"]["smallest_margin"]))


class TrendsAndLimits(unittest.TestCase):
    def test_a_faster_edge_raises_the_high_harmonics_only(self):
        slow, fast = lab.analyse(sweep=False), lab.analyse(edge_time=10e-9, sweep=False)
        self.assertAlmostEqual(v(fast["common_mode"]["envelope"]["second_corner"]), 4.0 * v(slow["common_mode"]["envelope"]["second_corner"]), places=3)
        self.assertAlmostEqual(v(fast["spectrum"][2]["cm_before"]), v(slow["spectrum"][2]["cm_before"]), delta=0.05)
        self.assertGreater(v(fast["spectrum"][198]["cm_before"]), v(slow["spectrum"][198]["cm_before"]) + 6.0)
        self.assertEqual(v(fast["filter"]["common_mode"]["inductance"]), v(slow["filter"]["common_mode"]["inductance"]))

    def test_stray_capacitance_and_limit(self):
        base = lab.analyse(sweep=False)
        double = lab.analyse(stray_capacitance=40e-12, sweep=False)
        self.assertAlmostEqual(v(double["limit"]["common_mode"]["level"]) - v(base["limit"]["common_mode"]["level"]), 20.0 * math.log10(2.0), delta=0.01)
        self.assertEqual(v(double["limit"]["differential_mode"]["level"]), v(base["limit"]["differential_mode"]["level"]))
        strict = lab.analyse(limit=42.0, sweep=False)
        self.assertAlmostEqual(v(strict["limit"]["differential_mode"]["required_attenuation"]), v(base["limit"]["differential_mode"]["required_attenuation"]) + 10.0, places=9)
        self.assertLess(v(strict["limit"]["differential_mode"]["required_corner"]), v(base["limit"]["differential_mode"]["required_corner"]))
        self.assertGreater(v(strict["filter"]["differential_mode"]["inductance"]), v(base["filter"]["differential_mode"]["inductance"]))

    def test_no_filter_is_needed_under_a_generous_limit(self):
        r = lab.analyse(limit=150.0, sweep=False)
        for mode in ("differential_mode", "common_mode"):
            self.assertFalse(r["limit"][mode]["filter_needed"])
            self.assertEqual(v(r["limit"][mode]["required_attenuation"]), 0.0)
        self.assertEqual(v(r["filter"]["differential_mode"]["inductance"]), lab.DM_INDUCTANCES[0])

    def test_a_chosen_inductance_is_used(self):
        r = lab.analyse(dm_inductance=2.2e-6, sweep=False)
        self.assertEqual(v(r["filter"]["differential_mode"]["inductance"]), 2.2e-6)
        self.assertEqual(r["after"]["verdict"], "above the assumed limit")
        self.assertNotIn("against_dm_inductance", r)

    def test_sharp_edges_give_the_rectangle(self):
        knots = lab.node_knots(24.0, 0.3, 10e-6, 1e-12)
        for order in (1, 2, 3, 7):
            self.assertAlmostEqual(lab.amplitude(knots, 10e-6, order), 2.0 * 24.0 / (math.pi * order) * abs(math.sin(math.pi * order * 0.3)), places=4)
        # At another duty cycle the even harmonics are there, and the lab still finds the harmonic that decides.
        r = lab.analyse(duty=0.3, sweep=False)
        self.assertGreater(v(r["common_mode"]["harmonics"][1]["node_voltage_amplitude"]), 1.0)
        self.assertTrue(no_nan(r))

    def test_ideal_filters_rise_by_40_db_per_decade_and_real_ones_do_not(self):
        parts = lab.parts_of(lab.analyse(sweep=False))
        for mode in ("dm", "cm"):
            ideal = lab.attenuation_curve(parts, mode, False, [2e6, 20e6])
            real = lab.attenuation_curve(parts, mode, True, [2e6, 20e6])
            self.assertAlmostEqual(ideal[1][1] - ideal[0][1], 40.0, delta=0.2)
            self.assertLess(real[1][1] - real[0][1], 5.0)

    def test_envelope(self):
        # Flat, then 20 dB per decade, then 40 dB per decade.
        args = (2.7, 5e-6, 40e-9, 10e-6)
        self.assertEqual(lab.envelope(*args, 1e3), lab.envelope(*args, 1e4))
        self.assertAlmostEqual(lab.envelope(*args, 1e5) / lab.envelope(*args, 1e6), 10.0, places=9)
        self.assertAlmostEqual(lab.envelope(*args, 1e8) / lab.envelope(*args, 1e9), 100.0, places=9)


class InvalidInputs(unittest.TestCase):
    def test_rejected(self):
        for kwargs in ({"duty": 0.0}, {"duty": 1.0}, {"duty": True}, {"v_high": -24.0}, {"edge_time": 0.0}, {"edge_time": 2e-6},
                       {"stray_capacitance": float("nan")}, {"limit": float("inf")}, {"margin": -1.0}, {"frequency": 10e6},
                       {"dm_inductance": 0.0}, {"cm_inductance": -1e-3}, {"load": 1000.0}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    lab.analyse(sweep=False, **kwargs)


class CommandLine(unittest.TestCase):
    def run_cli(self, *args: str, **kwargs) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=120, **kwargs)

    def test_smoke(self):
        done = self.run_cli("--edge-time", "10e-9", "--no-sweep")
        self.assertEqual(done.returncode, 0, done.stderr)
        data = json.loads(done.stdout)
        self.assertEqual(data["inputs"]["edge_time"], {"value": 1e-08, "unit": "s"})
        self.assertEqual(data["limit"]["differential_mode"]["required_attenuation"]["unit"], "dB")

    def test_default_run_is_deterministic_and_fast(self):
        start = time.perf_counter()
        first = self.run_cli()
        elapsed = time.perf_counter() - start
        second = self.run_cli()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        self.assertIn("against_dm_inductance", json.loads(first.stdout))
        self.assertLess(elapsed, 3.0)

    def test_runs_from_an_empty_directory_without_an_environment(self):
        with tempfile.TemporaryDirectory() as folder:
            done = self.run_cli("--no-sweep", cwd=folder, env={})
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_failure(self):
        done = self.run_cli("--duty", "1.5")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: duty must lie between 0 and 1"))
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
