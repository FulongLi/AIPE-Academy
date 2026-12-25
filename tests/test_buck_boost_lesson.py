"""The picture-first lesson on the buck-boost converter: every number taught is computed by its lab, the lab agrees
with a simulation of the circuit and with the cell and the buck converter it continues, and the inherited checks
keep the editions in step, the figures current and the interactive figure within its contract."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import buck_boost_converter as lab  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import u1_buck_boost_converter  # noqa: E402

MU = "\u03bc"
SLUG = "buck-boost-converter-fundamentals"


def simulate(duty: float, load: float, v_in: float = 24.0, inductance: float = 150e-6, c: float = 100e-6, f_sw: float = 100e3,
             periods: int = 600, steps: int = 600) -> tuple[float, float, float]:
    """The circuit itself, stepped in time: inductor, output capacitor, a resistive load, an ideal diode. Returns the
    magnitude of the output voltage, the peak inductor current and the output ripple in the last period."""
    dt = 1.0 / (f_sw * steps)
    i, u = 0.0, 9.0                                         # started away from the answer
    values, peak = [], 0.0
    for k in range(periods):
        last = k == periods - 1
        for s in range(steps):
            if s < round(duty * steps):
                i += v_in / inductance * dt
                u += -u / load / c * dt
            else:
                i_new = max(i - u / inductance * dt, 0.0)
                u += (0.5 * (i + i_new) - u / load) / c * dt
                i = i_new
            if last:
                peak = max(peak, i)
                values.append(u)
    return sum(values) / steps, peak, max(values) - min(values)


class BuckBoost(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/power-electronics/dc-dc-conversion", "pe.boost"
    FIGURES, GIVEN, LEAST_DELIMITERS, LEAST_QUOTED, INTERACTIVE = u1_buck_boost_converter, [], 6, 5, ("u1-waveforms",)

    def quoted(self):
        d = lab.analyse()
        i, point, buck = d["inputs"], d["operating_point"], d["same_task"]["buck"]
        return [
            f(v(i["v_in"]), 0, "V"), f(v(i["v_out"]), 0, "V"), f(1e6 * v(i["inductance"]), 0, MU + "H"), f(1e6 * v(i["capacitance"]), 0, MU + "F"),
            f(v(i["frequency"]) / 1e3, 0, "kHz"), f(v(i["load_current"]), 1, "A"), f(v(point["duty_cycle"]), 2), f(v(point["inductor_current_average"]), 2, "A"),
            f(v(point["inductor_current_ripple"]), 2, "A"), f(v(point["inductor_current_peak"]), 2, "A"), f(v(d["stress"]["switch_blocks"]), 0, "V"),
            f(1e3 * v(d["output"]["voltage_ripple"]), 0, "mV"), f(v(buck["duty_cycle"]), 2), f(v(buck["inductor_current"]), 1, "A"),
            f(v(buck["blocking_voltage"]), 0, "V"), f(v(d["conduction"]["load_current_at_the_boundary"]), 2, "A"),
        ]

    def test_the_cell_of_the_earlier_lessons(self):
        d = lab.analyse()
        self.assertEqual((v(d["inputs"]["v_in"]), v(d["inputs"]["inductance"]), v(d["inputs"]["capacitance"]), v(d["inputs"]["frequency"])),
                         (24.0, 150e-6, 100e-6, 100e3))
        self.assertAlmostEqual(v(d["inputs"]["v_out"]) / v(d["inputs"]["load_current"]), 4.8)
        self.assertTrue(no_nan(d))

    def test_closed_forms_against_a_simulation_of_the_circuit(self):
        for load_current in (2.5, 0.1):
            d = lab.analyse(load_current=load_current)
            point = d["operating_point"]
            u, peak, ripple = simulate(v(point["duty_cycle"]), v(d["inputs"]["v_out"]) / load_current, periods=600 if load_current > 1.0 else 8000)
            self.assertAlmostEqual(u, v(d["inputs"]["v_out"]), delta=0.1, msg=load_current)
            self.assertAlmostEqual(peak, v(point["inductor_current_peak"]), delta=0.04 * v(point["inductor_current_peak"]) + 0.01, msg=load_current)
            self.assertAlmostEqual(ripple, v(d["output"]["voltage_ripple"]), delta=0.12 * v(d["output"]["voltage_ripple"]), msg=load_current)
        self.assertEqual(lab.analyse(load_current=0.1)["operating_point"]["mode"], "discontinuous")

    def test_balances_stress_and_the_boundary(self):
        d = lab.analyse()
        point = d["operating_point"]
        duty = v(point["duty_cycle"])
        self.assertAlmostEqual(duty, 12.0 / 36.0)
        self.assertAlmostEqual(v(point["inductor_current_average"]), 2.5 / (1.0 - duty))
        self.assertAlmostEqual(v(point["input_current_average"]) * 24.0, 30.0)
        self.assertAlmostEqual(v(point["diode_current_average"]), 2.5)
        self.assertEqual(v(d["stress"]["switch_blocks"]), 36.0)
        boundary = v(d["conduction"]["load_current_at_the_boundary"])
        self.assertEqual(lab.analyse(load_current=1.01 * boundary)["operating_point"]["mode"], "continuous")
        self.assertEqual(lab.analyse(load_current=0.99 * boundary)["operating_point"]["mode"], "discontinuous")
        # "Predict first": at 48 V the duty cycle, the inductor current and the blocking voltage all rise.
        high = lab.analyse(v_out=48.0)
        self.assertAlmostEqual(v(high["operating_point"]["duty_cycle"]), 48.0 / 72.0)
        self.assertGreater(v(high["operating_point"]["inductor_current_average"]), v(point["inductor_current_average"]))
        self.assertEqual(v(high["stress"]["switch_blocks"]), 72.0)
        self.assertNotIn("buck", high["same_task"])                      # a buck converter cannot make 48 V from 24 V

    def test_three_converters_and_the_same_task(self):
        d = lab.analyse()
        for row in d["against_duty_cycle"]:
            duty = v(row["duty_cycle"])
            self.assertAlmostEqual(v(row["buck"]["voltage_ratio"]), duty)
            self.assertAlmostEqual(v(row["boost"]["voltage_ratio"]), 1.0 / (1.0 - duty))
            self.assertAlmostEqual(v(row["buck_boost"]["voltage_ratio"]), v(row["boost"]["voltage_ratio"]) - 1.0)     # one less than the boost
            self.assertAlmostEqual(v(row["output_voltage"]), 24.0 * duty / (1.0 - duty))
            self.assertAlmostEqual(v(row["blocking_voltage"]), 24.0 + v(row["output_voltage"]))
            self.assertTrue(row["continuous"])
        task = d["same_task"]
        for key in ("inductor_current", "blocking_voltage", "switch_current_rms"):
            self.assertGreater(v(task["buck_boost"][key]), v(task["buck"][key]), key)
        # The buck converter of the earlier lessons: duty cycle one half, a ripple of 0.4 A in the same inductor.
        self.assertAlmostEqual(v(task["buck"]["switch_current_rms"]), math.sqrt(0.5 * (2.5 ** 2 + 0.4 ** 2 / 12.0)))
        point = d["operating_point"]
        mean, swing, duty = v(point["inductor_current_average"]), v(point["inductor_current_ripple"]), v(point["duty_cycle"])
        self.assertAlmostEqual(v(point["switch_current_rms"]), math.sqrt(duty * (mean ** 2 + swing ** 2 / 12.0)))
        self.assertAlmostEqual(v(point["diode_current_rms"]), math.sqrt((1.0 - duty) * (mean ** 2 + swing ** 2 / 12.0)))
        self.assertAlmostEqual(v(d["output"]["capacitor_current_rms"]), math.sqrt(v(point["diode_current_rms"]) ** 2 - 2.5 ** 2))
        # At a load too light for continuous conduction the comparison and the table say so instead of printing values.
        light = lab.analyse(load_current=0.1)
        self.assertNotIn("buck", light["same_task"])
        self.assertTrue(all(not row["continuous"] and "output_voltage" not in row for row in light["against_duty_cycle"]))

    def test_statements_of_the_lesson(self):
        text = self.text()
        self.assertIn("not a measurement", text)
        self.assertIn("describe no product", text)
        self.assertIn("not run", text)
        self.assertIn("没有运行", self.text(language="zh-CN"))
        source = (ROOT / "labs/power-electronics/buck_boost_converter.py").read_text(encoding="utf-8")
        self.assertNotRegex(source, r"import aipe_|from aipe_")

    def test_refusals_and_command_line(self):
        for kwargs in ({"v_in": 0.0}, {"v_out": -12.0}, {"capacitance": 1e-9}, {"load_current": float("nan")}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/power-electronics/buck_boost_converter.py", ["--v-in", "-5"])
        self.assertEqual(result["operating_point"]["mode"], "continuous")

    def test_waveform_frames_show_what_the_lab_computes(self):
        rows = []
        for row in lab.analyse()["against_duty_cycle"]:
            wanted = [f"\u2212{v(row['output_voltage']):.1f} V", f"{v(row['inductor_current']):.2f} A", f"{v(row['blocking_voltage']):.1f} V"]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("u1-waveforms", [f"{duty:.1f}" for duty in lab.DUTIES], rows)


if __name__ == "__main__":
    unittest.main()
