"""The picture-first lesson on the gain curve of the LLC tank: every number taught is computed by its lab, the lab
agrees with the closed form of the lesson and with a nodal solution of the tank, and the inherited checks keep the
editions in step, the figures current and the interactive figure within its contract."""
import cmath
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import device_core as dev  # noqa: E402
import llc_gain_curve as lab  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import g1_llc_gain_curve  # noqa: E402

MU = "\u03bc"
SLUG = "llc-gain-curve-fundamentals"
LR, CR, LM = 20e-6, 120e-9, 100e-6


def closed_form(f_n: float, l_n: float, quality: float) -> float:
    """The gain as the lesson writes it."""
    return 1.0 / math.sqrt((1.0 + 1.0 / l_n - 1.0 / (l_n * f_n * f_n)) ** 2 + quality ** 2 * (f_n - 1.0 / f_n) ** 2)


def nodal(frequency: float, r_ac: float) -> tuple[float, complex]:
    """The tank solved as a circuit with one unknown node: bridge - Cr - Lr - node, node - Lm - return, node - Rac - return."""
    w = 2.0 * math.pi * frequency
    y_series = 1.0 / (1j * w * LR + 1.0 / (1j * w * CR))
    y_node = 1.0 / (1j * w * LM) + 1.0 / r_ac
    node = y_series / (y_series + y_node)                   # node voltage per volt of bridge voltage
    return abs(node), 1.0 / ((1.0 - node) * y_series)       # gain, input impedance


def simulate(v_in: float, frequency: float, v_out: float, n: float = 4.0, steps: int = 1500, periods: int = 60) -> float:
    """The circuit itself, stepped in time, with a stiff output voltage: square wave between 0 and v_in, Cr, Lr, Lm,
    an ideal transformer and an ideal full-wave rectifier. Returns the average current into the output."""
    dt = 1.0 / (frequency * steps)
    reflected = n * v_out
    i_l = i_m = 0.0
    u_c = 0.5 * v_in
    sign, total = 0, 0.0
    for k in range(periods * steps):
        bridge = v_in if (k % steps) < steps // 2 else 0.0
        if sign == 0:                                           # rectifier off: Lr and Lm in series
            slope = (bridge - u_c) / (LR + LM)
            if abs(LM * slope) > reflected:
                sign = 1 if slope > 0.0 else -1
        if sign == 0:
            i_l += slope * dt
            i_m = i_l
        else:
            i_l += (bridge - u_c - sign * reflected) / LR * dt
            i_m += sign * reflected / LM * dt
            if (i_l - i_m) * sign <= 0.0:                       # the rectifier current has run out
                i_l = i_m
                sign = 0
        u_c += i_l / CR * dt
        if k >= (periods - 10) * steps:
            total += n * abs(i_l - i_m)
    return total / (10 * steps)


def simulated_output(v_in: float, frequency: float, load: float) -> float:
    """The output voltage at which the simulated converter delivers exactly what the load resistor takes."""
    low, high = 30.0, 70.0
    for _ in range(12):
        mid = 0.5 * (low + high)
        if simulate(v_in, frequency, mid) > mid / load:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


class LlcGain(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/power-electronics/isolated-and-resonant", "pe.resonant"
    FIGURES, GIVEN, LEAST_DELIMITERS, LEAST_QUOTED, INTERACTIVE = g1_llc_gain_curve, [], 6, 5, ("g1-gain",)

    def quoted(self):
        d = lab.analyse()
        i, rated = d["inputs"], d["rated_load"]
        low = next(r for r in d["against_input_voltage"] if v(r["v_in"]) == 360.0)
        return [
            f(v(i["v_in"]), 0, "V"), f(v(i["v_out"]), 0, "V"), f(v(i["power"]) / 1e3, 0, "kW"), f(v(i["turns_ratio"]), 0), f(1e6 * v(i["lr"]), 0, MU + "H"),
            f(1e9 * v(i["cr"]), 0, "nF"), f(1e6 * v(i["lm"]), 0, MU + "H"), f(v(d["tank"]["series_resonance"]) / 1e3, 0, "kHz"),
            f(v(d["operating_point"]["gain_needed"]), 2), f(v(d["operating_point"]["frequency"]) / 1e3, 0, "kHz"), f(v(low["v_in"]), 0, "V"),
            f(v(low["gain_needed"]), 2), f(v(low["frequency"]) / 1e3, 0, "kHz"), f(v(rated["gain_where_resistive"]), 2), f(v(rated["resistive_at"]) / 1e3, 0, "kHz"),
        ]

    def test_tank_values(self):
        d = lab.analyse()
        tank = d["tank"]
        self.assertAlmostEqual(v(tank["series_resonance"]), 1.0 / (2.0 * math.pi * math.sqrt(LR * CR)))
        self.assertAlmostEqual(v(tank["lower_resonance"]), 1.0 / (2.0 * math.pi * math.sqrt((LR + LM) * CR)))
        self.assertAlmostEqual(v(tank["load_seen_by_the_tank"]), 8.0 * 16.0 * (48.0 ** 2 / 1000.0) / math.pi ** 2)
        self.assertAlmostEqual(v(d["operating_point"]["output_voltage_at_the_series_resonance"]), 50.0)
        self.assertTrue(no_nan({k: x for k, x in d.items() if k != "against_input_voltage"}))

    def test_gain_against_the_closed_form_and_a_nodal_solution(self):
        d = lab.analyse()
        f_r, r_ac = v(d["tank"]["series_resonance"]), v(d["tank"]["load_seen_by_the_tank"])
        for row in d["against_load"]:
            r = r_ac / v(row["load_share"])
            for point in row["curve"][::8]:
                frequency, gain = v(point["frequency"]), v(point["gain"])
                self.assertAlmostEqual(gain, closed_form(frequency / f_r, LM / LR, v(row["quality_factor"])), delta=1e-9 * max(gain, 1.0))
                self.assertAlmostEqual(gain, nodal(frequency, r)[0], delta=1e-9 * max(gain, 1.0))
            # One at the series resonance, whatever the load.
            self.assertAlmostEqual(nodal(f_r, r)[0], 1.0, places=9)
            # Resistive at the boundary: capacitive just below it, inductive just above.
            edge = v(row["resistive_at"])
            if edge > 1.001 * v(d["tank"]["lower_resonance"]):
                self.assertLess(cmath.phase(nodal(0.99 * edge, r)[1]), 0.0)
                self.assertGreater(cmath.phase(nodal(1.01 * edge, r)[1]), 0.0)
            # The boundary lies at or above the peak, never below it.
            self.assertGreaterEqual(edge, v(row["peak_gain_frequency"]) - 50.0)

    def test_operating_points_hold_the_output_voltage(self):
        d = lab.analyse()
        r_ac = v(d["tank"]["load_seen_by_the_tank"])
        frequencies = []
        for row in d["against_input_voltage"]:
            gain = nodal(v(row["frequency"]), r_ac)[0]
            self.assertAlmostEqual(gain * v(row["v_in"]) / (2.0 * 4.0), 48.0, places=6)
            self.assertGreater(v(row["frequency"]), v(d["rated_load"]["resistive_at"]))           # on the inductive side
            self.assertEqual(row["above_the_series_resonance"], v(row["gain_needed"]) < 1.0)
            frequencies.append(v(row["frequency"]))
        self.assertEqual(frequencies, sorted(frequencies))
        peaks = [v(r["peak_gain"]) for r in d["against_load"]]
        self.assertEqual(peaks, sorted(peaks, reverse=True))
        # "Predict first": at 200 W the frequency for the rated input voltage moves up, and by less than a twentieth.
        light = lab.analyse(power=200.0)
        self.assertGreater(v(light["operating_point"]["frequency"]), v(d["operating_point"]["frequency"]))
        self.assertLess(v(light["operating_point"]["frequency"]), 1.05 * v(d["operating_point"]["frequency"]))

    def test_the_approximation_is_a_few_per_cent_off_at_the_operating_points(self):
        d = lab.analyse()
        load = v(d["tank"]["load_resistance"])
        self.assertAlmostEqual(simulated_output(400.0, v(d["tank"]["series_resonance"]), load), 50.0, delta=0.3)     # exact at the series resonance
        for row in d["against_input_voltage"]:
            if v(row["v_in"]) in (360.0, 400.0):
                out = simulated_output(v(row["v_in"]), v(row["frequency"]), load)
                self.assertAlmostEqual(out, 48.0, delta=0.04 * 48.0, msg=row["v_in"])
                self.assertGreater(abs(out - 48.0), 0.2, row["v_in"])                                               # and it is not exact
        # A smaller magnetising inductance raises the peak and the magnetising current.
        small = lab.analyse(lm=60e-6)
        self.assertGreater(v(small["rated_load"]["peak_gain"]), v(d["rated_load"]["peak_gain"]))
        self.assertGreater(v(small["soft_switching"]["magnetising_current_at_the_switching_instant"]),
                           v(d["soft_switching"]["magnetising_current_at_the_switching_instant"]))

    def test_soft_switching_uses_the_device_of_the_earlier_lessons(self):
        soft = lab.analyse()["soft_switching"]
        self.assertAlmostEqual(v(soft["charge_the_bridge_must_move"]), 2.0 * dev.MOSFET.q_oss(400.0))
        self.assertAlmostEqual(v(soft["magnetising_current_at_the_switching_instant"]), 200.0 / (4.0 * LM * 1.0 / (2.0 * math.pi * math.sqrt(LR * CR))))
        self.assertAlmostEqual(v(soft["time_to_move_it"]), v(soft["charge_the_bridge_must_move"]) / v(soft["magnetising_current_at_the_switching_instant"]))

    def test_statements_of_the_lesson(self):
        text = self.text()
        self.assertIn("not a measurement", text)
        self.assertIn("describe no product", text)
        self.assertIn("not run", text)
        self.assertIn("没有运行", self.text(language="zh-CN"))
        source = (ROOT / "labs/power-electronics/llc_gain_curve.py").read_text(encoding="utf-8")
        self.assertNotRegex(source, r"import aipe_|from aipe_")

    def test_refusals_and_command_line(self):
        for kwargs in ({"v_in": 0.0}, {"lm": -1.0}, {"v_in": 100.0}, {"cr": float("nan")}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/power-electronics/llc_gain_curve.py", ["--v-in", "100"])
        self.assertTrue(result["operating_point"]["inductive"])

    def test_gain_frames_show_what_the_lab_computes(self):
        rows = []
        for row in lab.analyse()["against_load"]:
            wanted = [f"{v(row['quality_factor']):.2f}", f"{v(row['peak_gain']):.2f}", f"{v(row['peak_gain_frequency']) / 1e3:.0f} kHz"]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("g1-gain", [f"{v(row['power']):.0f} W" for row in lab.analyse()["against_load"]], rows)


if __name__ == "__main__":
    unittest.main()
