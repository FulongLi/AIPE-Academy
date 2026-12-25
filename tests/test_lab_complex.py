"""Tests of the lab of the lesson on complex numbers: default values, independent recomputation with Python's own
complex numbers, trends, limiting cases, invalid inputs and the command line."""
import cmath
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/foundations"))

import complex_numbers as lab  # noqa: E402

SCRIPT = "labs/foundations/complex_numbers.py"


def v(quantity: dict) -> float:
    return quantity["value"]


def number(form: dict) -> complex:
    return complex(v(form["rectangular"]["horizontal"]), v(form["rectangular"]["vertical"]))


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(ROOT / SCRIPT), *args], capture_output=True, text=True, timeout=60)


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


class DefaultValues(unittest.TestCase):
    def setUp(self):
        self.d = lab.analyse()
        self.a = 400.0 / math.sqrt(3.0)
        self.b = cmath.rect(100.0, math.radians(60.0))

    def test_the_two_voltages_in_both_forms(self):
        d = self.d
        self.assertAlmostEqual(v(d["first"]["polar"]["magnitude"]), self.a)
        self.assertAlmostEqual(v(d["first"]["polar"]["angle"]), 0.0)
        self.assertAlmostEqual(number(d["second"]), self.b)
        self.assertAlmostEqual(v(d["second"]["rectangular"]["horizontal"]), 50.0)
        self.assertAlmostEqual(v(d["second"]["rectangular"]["vertical"]), 50.0 * math.sqrt(3.0))
        self.assertAlmostEqual(v(d["second"]["polar"]["angle"]), 60.0)

    def test_sum_product_and_quotient(self):
        d, total = self.d, self.a + self.b
        self.assertAlmostEqual(number(d["sum"]), total)
        self.assertAlmostEqual(v(d["sum"]["polar"]["magnitude"]), abs(total))
        self.assertAlmostEqual(v(d["sum"]["polar"]["angle"]), math.degrees(cmath.phase(total)))
        self.assertAlmostEqual(v(d["sum"]["plain_sum_of_the_magnitudes"]), self.a + 100.0)
        self.assertAlmostEqual(number(d["turned"]["by_j"]), 1j * self.b)
        self.assertAlmostEqual(v(d["turned"]["by_j"]["polar"]["angle"]), 150.0)
        self.assertAlmostEqual(number(d["turned"]["by_j_twice"]), -self.b)
        self.assertAlmostEqual(v(d["turned"]["by_j_twice"]["polar"]["angle"]), -120.0)
        self.assertAlmostEqual(v(d["turned"]["by_j_twice"]["angles_added"]), 240.0)
        self.assertAlmostEqual(number(d["quotient"]), total / self.b)
        self.assertAlmostEqual(v(d["quotient"]["polar"]["magnitude"]), abs(total) / 100.0)
        self.assertAlmostEqual(v(d["quotient"]["polar"]["angle"]), math.degrees(cmath.phase(total)) - 60.0)
        self.assertEqual(d["quotient"]["polar"]["magnitude"]["unit"], "1")

    def test_conjugate(self):
        c = self.d["conjugate"]
        self.assertAlmostEqual(number(c["of_the_second"]), self.b.conjugate())
        self.assertAlmostEqual(v(c["of_the_second"]["polar"]["angle"]), -60.0)
        self.assertAlmostEqual(v(c["second_times_its_conjugate"]["horizontal"]), 100.0 ** 2)
        self.assertAlmostEqual(v(c["second_times_its_conjugate"]["vertical"]), 0.0)

    def test_the_quadrant_of_the_arctangent(self):
        q = self.d["quadrant"]
        self.assertEqual((v(q["number"]["horizontal"]), v(q["number"]["vertical"])), (-3.0, 4.0))
        self.assertAlmostEqual(v(q["magnitude"]), 5.0)
        self.assertAlmostEqual(v(q["arctangent_of_the_ratio"]), math.degrees(math.atan(4.0 / -3.0)))
        self.assertAlmostEqual(v(q["angle"]) - v(q["arctangent_of_the_ratio"]), 180.0)
        self.assertAlmostEqual(v(q["angle"]) + v(q["mirror_number_angle"]), 180.0)

    def test_the_series_arrives_at_the_unit_arrow(self):
        u = self.d["unit_arrow"]
        self.assertAlmostEqual(v(u["angle_in_radians"]), math.pi / 3.0)
        self.assertAlmostEqual(v(u["cosine"]), 0.5)
        self.assertAlmostEqual(v(u["sine"]), math.sqrt(3.0) / 2.0)
        sums = u["partial_sums"]
        self.assertEqual((v(sums[0]["horizontal"]), v(sums[0]["vertical"])), (1.0, 0.0))
        self.assertAlmostEqual(v(sums[1]["vertical"]), math.pi / 3.0)
        # An independent sum of the series with Python's complex numbers.
        total, term = 0j, 1 + 0j
        for k, row in enumerate(sums):
            total += term
            term *= 1j * math.pi / 3.0 / (k + 1)
            self.assertAlmostEqual(complex(v(row["horizontal"]), v(row["vertical"])), total)
        distances = [v(row["distance_from_the_arrow"]) for row in sums]
        self.assertTrue(all(later < earlier for earlier, later in zip(distances, distances[1:])))
        self.assertLess(distances[u["terms_until_closer_than_a_millionth"] - 1], 1e-6)
        self.assertGreaterEqual(distances[u["terms_until_closer_than_a_millionth"] - 2], 1e-6)

    def test_the_turning_arrow(self):
        d = self.d
        peak = math.sqrt(2.0) * self.a
        self.assertAlmostEqual(v(d["rotating"]["peak"]), peak)
        self.assertAlmostEqual(v(d["rotating"]["period"]), 0.02)
        self.assertAlmostEqual(v(d["rotating"]["angular_frequency"]), 2.0 * math.pi * 50.0)
        rows = d["against_angle"]
        self.assertEqual([v(r["angle"]) for r in rows], [30.0 * k for k in range(12)])
        self.assertEqual([v(r["angle"]) for r in rows], lab.ANGLES)
        for row in rows:
            time = v(row["time"])
            self.assertAlmostEqual(time, v(row["angle"]) / 360.0 * 0.02)
            self.assertAlmostEqual(v(row["horizontal"]), peak * math.cos(2.0 * math.pi * 50.0 * time), places=9)
            self.assertAlmostEqual(v(row["vertical"]), peak * math.sin(2.0 * math.pi * 50.0 * time), places=9)
            self.assertAlmostEqual(math.hypot(v(row["horizontal"]), v(row["vertical"])), peak)
        # A part that is zero is printed as zero, without a sign.
        self.assertEqual(str(v(rows[3]["horizontal"])), "0.0")
        self.assertEqual(str(v(rows[9]["horizontal"])), "0.0")

    def test_the_result_follows_the_lab_contract(self):
        d = self.d
        self.assertEqual(d["model"], lab.MODEL)
        self.assertEqual(d["validation_status"], "analytical-example")
        self.assertTrue(d["assumptions"] and d["limitations"])
        self.assertIn("not a measurement", d["limitations"][0])
        self.assertTrue(no_nan(d))


class ArithmeticOnPairs(unittest.TestCase):
    CASES = [((3.0, 4.0), (1.0, -2.0)), ((-2.5, 0.0), (0.0, 7.0)), ((1e-3, -5.0), (-40.0, -0.25)), ((0.0, 0.0), (2.0, 2.0))]

    def test_the_functions_agree_with_python(self):
        for z, w in self.CASES:
            cz, cw = complex(*z), complex(*w)
            self.assertAlmostEqual(complex(*lab.add(z, w)), cz + cw)
            self.assertAlmostEqual(complex(*lab.multiply(z, w)), cz * cw)
            self.assertAlmostEqual(complex(*lab.divide(z, w)), cz / cw)
            self.assertAlmostEqual(complex(*lab.conjugate(z)), cz.conjugate())
            magnitude, angle = lab.to_polar(w)
            self.assertAlmostEqual(magnitude, abs(cw))
            self.assertAlmostEqual(angle, math.degrees(cmath.phase(cw)))
            self.assertAlmostEqual(complex(*lab.to_rect(magnitude, angle)), cw)

    def test_j_times_j_is_minus_one(self):
        self.assertEqual(lab.multiply((0.0, 1.0), (0.0, 1.0)), (-1.0, 0.0))

    def test_dividing_by_zero_is_refused(self):
        with self.assertRaisesRegex(ValueError, "length zero"):
            lab.divide((1.0, 1.0), (0.0, 0.0))

    def test_an_angle_is_wrapped_to_one_turn(self):
        self.assertAlmostEqual(lab.wrap(240.0), -120.0)
        self.assertAlmostEqual(lab.wrap(-190.0), 170.0)
        self.assertAlmostEqual(lab.wrap(180.0), 180.0)


class TrendsAndLimits(unittest.TestCase):
    def test_arrows_in_line_add_like_plain_numbers(self):
        d = lab.analyse(second_angle=0.0)
        self.assertAlmostEqual(v(d["sum"]["polar"]["magnitude"]), v(d["sum"]["plain_sum_of_the_magnitudes"]))
        d = lab.analyse(second_angle=180.0)
        self.assertAlmostEqual(v(d["sum"]["polar"]["magnitude"]), 400.0 / math.sqrt(3.0) - 100.0)

    def test_the_sum_shrinks_as_the_arrows_turn_apart(self):
        lengths = [v(lab.analyse(second_angle=a)["sum"]["polar"]["magnitude"]) for a in (0.0, 30.0, 60.0, 90.0, 120.0, 150.0, 180.0)]
        self.assertTrue(all(later < earlier for earlier, later in zip(lengths, lengths[1:])))

    def test_a_second_voltage_at_a_right_angle(self):
        d = lab.analyse(second_angle=90.0)
        self.assertAlmostEqual(v(d["sum"]["polar"]["magnitude"]), math.hypot(400.0 / math.sqrt(3.0), 100.0))
        self.assertAlmostEqual(v(d["turned"]["by_j"]["polar"]["angle"]), 180.0)

    def test_half_a_turn_of_the_unit_arrow_is_minus_one(self):
        u = lab.analyse(unit_angle=180.0)["unit_arrow"]
        self.assertAlmostEqual(v(u["cosine"]), -1.0)
        self.assertAlmostEqual(v(u["sine"]), 0.0)

    def test_the_frequency_sets_the_time_of_a_step(self):
        d = lab.analyse(frequency=60.0)
        self.assertAlmostEqual(v(d["rotating"]["period"]), 1.0 / 60.0)
        self.assertAlmostEqual(v(d["against_angle"][3]["time"]), 0.25 / 60.0)
        self.assertEqual(v(d["against_angle"][3]["horizontal"]), 0.0)

    def test_the_voltages_of_the_next_lesson(self):
        # The self-check question that prepares the lesson on phasors: its two voltages add to its sending-end voltage.
        import phasors_ac_power as phasor_lab
        phasors = phasor_lab.analyse()
        d = lab.analyse(second_magnitude=12.6, second_angle=64.2)
        self.assertAlmostEqual(v(d["sum"]["polar"]["magnitude"]), v(phasors["sending_end"]["voltage_rms"]), delta=0.02)
        self.assertAlmostEqual(v(d["sum"]["polar"]["angle"]), v(phasors["sending_end"]["leads_the_source_by"]), delta=0.02)

    def test_extreme_sizes_pass_the_internal_checks(self):
        for kwargs in ({"line_voltage": 1e6, "second_magnitude": 1e-3}, {"line_voltage": 1e-3, "second_magnitude": 1e6, "second_angle": -359.0}):
            self.assertTrue(no_nan(lab.analyse(**kwargs)))


class InvalidInputs(unittest.TestCase):
    def test_invalid_inputs_are_refused(self):
        for kwargs in ({"line_voltage": 0.0}, {"line_voltage": -400.0}, {"second_magnitude": 0.0}, {"frequency": 0.0},
                       {"frequency": float("nan")}, {"second_angle": 400.0}, {"second_angle": float("inf")},
                       {"unit_angle": 200.0}, {"unit_angle": -181.0}, {"line_voltage": True}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)


class CommandLine(unittest.TestCase):
    def test_default_run_prints_json(self):
        done = run_cli()
        self.assertEqual(done.returncode, 0, done.stderr)
        data = json.loads(done.stdout)
        self.assertEqual(data["model"], lab.MODEL)
        self.assertAlmostEqual(v(data["sum"]["polar"]["magnitude"]), v(lab.analyse()["sum"]["polar"]["magnitude"]))

    def test_an_option_changes_the_result(self):
        done = run_cli("--second-angle", "90")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertAlmostEqual(v(json.loads(done.stdout)["second"]["rectangular"]["horizontal"]), 0.0, places=9)

    def test_invalid_input_exits_with_code_2(self):
        done = run_cli("--unit-angle", "270")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: "), done.stderr)
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
