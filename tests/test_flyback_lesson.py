"""The picture-first lesson on the flyback converter: every number taught is computed by its lab, the lab agrees
with a simulation of the circuit and with the cell it continues, and the inherited checks keep the editions in
step, the figures current and the interactive figure within its contract."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import flyback_converter as lab  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import y1_flyback_converter  # noqa: E402

MU = "\u03bc"
SLUG = "flyback-converter-fundamentals"


def simulate(duty: float, load: float, v_in: float = 24.0, n: float = 2.0, l_m: float = 150e-6, c: float = 100e-6, f_sw: float = 100e3,
             periods: int = 600, steps: int = 400) -> tuple[float, float]:
    """The circuit itself, stepped in time: magnetising current, output capacitor, a resistive load, an ideal diode.
    Returns the output voltage and the peak of the magnetising current in the last period."""
    dt = 1.0 / (f_sw * steps)
    i, u = 0.0, 12.0
    peak, total = 0.0, 0.0
    for k in range(periods):
        last = k == periods - 1
        peak = 0.0 if last else peak
        for s in range(steps):
            if s < duty * steps:
                i += v_in / l_m * dt
                u += -u / load / c * dt
            else:
                di = -n * u / l_m * dt
                i_new = max(i + di, 0.0)
                u += (n * 0.5 * (i + i_new) - u / load) / c * dt
                i = i_new
            if last:
                peak, total = max(peak, i), total + u
    return total / steps, peak


class Flyback(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/power-electronics/isolated-and-resonant", "pe.isolated"
    FIGURES, GIVEN, LEAST_DELIMITERS, LEAST_QUOTED, INTERACTIVE = y1_flyback_converter, [], 6, 5, ("y1-waveforms",)

    def quoted(self):
        d = lab.analyse()
        i, point, stress, leak = d["inputs"], d["operating_point"], d["stress"], d["leakage"]
        return [
            f(v(i["v_in"]), 0, "V"), f(v(i["v_out"]), 0, "V"), f(1e6 * v(i["magnetising_inductance"]), 0, MU + "H"), f(v(i["frequency"]) / 1e3, 0, "kHz"),
            f(v(i["load_current"]), 1, "A"), f(v(i["turns_ratio"]), 0), f(v(point["duty_cycle"]), 2), f(v(point["magnetising_current_average"]), 1, "A"),
            f(v(point["magnetising_current_ripple"]), 1, "A"), f(v(point["magnetising_current_peak"]), 1, "A"), f(v(stress["switch_voltage_plateau"]), 0, "V"),
            f(v(stress["diode_reverse_voltage"]), 0, "V"), f(1e6 * v(leak["inductance"]), 1, MU + "H"), f(v(stress["clamp_voltage"]), 0, "V"),
            f(v(stress["switch_voltage_with_clamp"]), 0, "V"), f(v(leak["clamp_power"]), 1, "W"), f(v(d["conduction"]["load_current_at_the_boundary"]), 1, "A"),
        ]

    def test_the_cell_of_the_earlier_lessons(self):
        d = lab.analyse()
        self.assertEqual((v(d["inputs"]["v_in"]), v(d["inputs"]["v_out"]), v(d["inputs"]["magnetising_inductance"]), v(d["inputs"]["capacitance"])),
                         (24.0, 12.0, 150e-6, 100e-6))
        self.assertAlmostEqual(v(d["inputs"]["v_out"]) / v(d["inputs"]["load_current"]), 4.8)            # the 4.8 ohm load
        self.assertAlmostEqual(v(d["operating_point"]["power"]), 30.0)
        self.assertTrue(no_nan(d))

    def test_closed_forms_against_a_simulation_of_the_circuit(self):
        for load_current in (2.5, 0.2):
            d = lab.analyse(load_current=load_current)
            point = d["operating_point"]
            u, peak = simulate(v(point["duty_cycle"]), 12.0 / load_current)
            self.assertAlmostEqual(u, 12.0, delta=0.15, msg=load_current)
            self.assertAlmostEqual(peak, v(point["magnetising_current_peak"]), delta=0.03 * v(point["magnetising_current_peak"]) + 0.01, msg=load_current)
        self.assertEqual(lab.analyse(load_current=0.2)["operating_point"]["mode"], "discontinuous")

    def test_output_ripple_is_the_charge_above_the_load_current(self):
        for load_current in (2.5, 0.5, 0.2):
            d = lab.analyse(load_current=load_current)
            point = d["operating_point"]
            top, bottom = v(point["secondary_current_peak"]), 2.0 * v(point["magnetising_current_valley"])
            fall = next(v(r["secondary_conducts_for"]) for r in d["against_load"] if r["design_point"])
            steps, charge = 200000, 0.0
            for k in range(steps):
                current = top + (bottom - top) * (k + 0.5) / steps
                charge += max(current - load_current, 0.0) * fall / (100e3 * steps)
            self.assertAlmostEqual(v(d["output"]["voltage_ripple"]), charge / 100e-6, delta=1e-4 * charge / 100e-6, msg=load_current)
        # In discontinuous conduction every turns ratio stores the same energy per period, so the peak is the same.
        peaks = [v(r["primary_current_peak"]) for r in lab.analyse(load_current=0.2)["against_turns_ratio"] if r["mode"] == "discontinuous"]
        self.assertGreater(len(peaks), 1)
        self.assertAlmostEqual(max(peaks), min(peaks))

    def test_balances_and_the_boundary(self):
        d = lab.analyse()
        point = d["operating_point"]
        duty, n = v(point["duty_cycle"]), v(d["inputs"]["turns_ratio"])
        self.assertAlmostEqual(24.0 * duty, n * 12.0 * (1.0 - duty))                                     # volt-seconds
        self.assertAlmostEqual(v(point["magnetising_current_average"]), 2.5 / (n * (1.0 - duty)))
        self.assertAlmostEqual(v(point["magnetising_current_peak"]) - v(point["magnetising_current_valley"]), v(point["magnetising_current_ripple"]))
        boundary = v(d["conduction"]["load_current_at_the_boundary"])
        self.assertEqual(lab.analyse(load_current=1.01 * boundary)["operating_point"]["mode"], "continuous")
        just_below = lab.analyse(load_current=0.99 * boundary)["operating_point"]
        self.assertEqual(just_below["mode"], "discontinuous")
        self.assertAlmostEqual(v(just_below["duty_cycle"]), duty, delta=0.01)                           # the two modes meet at the boundary
        # Discontinuous: the energy of each period is the energy stored at the peak.
        light = lab.analyse(load_current=0.2)["operating_point"]
        self.assertAlmostEqual(v(light["energy_stored_at_the_peak"]), v(light["energy_handed_over_per_period"]))
        duties = [v(r["duty_cycle"]) for r in d["against_load"]]
        self.assertEqual(duties, sorted(duties))

    def test_stress_turns_ratio_and_clamp(self):
        d = lab.analyse()
        rows = d["against_turns_ratio"]
        self.assertEqual([v(r["switch_voltage"]) for r in rows], sorted(v(r["switch_voltage"]) for r in rows))
        self.assertEqual([v(r["diode_voltage"]) for r in rows], sorted((v(r["diode_voltage"]) for r in rows), reverse=True))
        # "Predict first": with a turns ratio of 1 the duty cycle and the switch voltage fall and the primary peak rises.
        one = lab.analyse(turns_ratio=1.0)
        self.assertLess(v(one["operating_point"]["duty_cycle"]), v(d["operating_point"]["duty_cycle"]))
        self.assertLess(v(one["stress"]["switch_voltage_plateau"]), v(d["stress"]["switch_voltage_plateau"]))
        self.assertGreater(v(one["operating_point"]["magnetising_current_peak"]), v(d["operating_point"]["magnetising_current_peak"]))
        # The clamp takes the leakage energy times Vcl / (Vcl - n Vout): more the closer it sits to the reflected voltage.
        leak = d["leakage"]
        self.assertAlmostEqual(v(leak["clamp_power"]), 3.0 * v(leak["power_without_the_clamp_factor"]))
        # The same by stepping the hand-over in time: the clamp at 36 V takes the leakage current while the core,
        # held at the reflected 24 V by the secondary, drives it down.
        current, energy, dt = v(d["operating_point"]["magnetising_current_peak"]), 0.0, 1e-11
        while current > 0.0:
            energy += v(d["stress"]["clamp_voltage"]) * current * dt
            current -= (v(d["stress"]["clamp_voltage"]) - 24.0) / v(leak["inductance"]) * dt
        self.assertAlmostEqual(energy * 100e3, v(leak["clamp_power"]), delta=0.002 * v(leak["clamp_power"]))
        self.assertGreater(v(leak["clamp_power"]), v(leak["power_without_the_clamp_factor"]))
        powers = [v(r["clamp_power"]) for r in leak["against_clamp_factor"]]
        self.assertEqual(powers, sorted(powers, reverse=True))
        self.assertGreater(min(powers), v(leak["power_without_the_clamp_factor"]))

    def test_statements_of_the_lesson(self):
        text = self.text()
        self.assertIn("not a measurement", text)
        self.assertIn("describe no product", text)
        self.assertIn("not run", text)
        self.assertIn("没有运行", self.text(language="zh-CN"))
        source = (ROOT / "labs/power-electronics/flyback_converter.py").read_text(encoding="utf-8")
        self.assertNotRegex(source, r"import aipe_|from aipe_")

    def test_refusals_and_command_line(self):
        for kwargs in ({"v_in": 0.0}, {"turns_ratio": -1.0}, {"clamp_factor": 1.0}, {"clamp_factor": 1.0001}, {"leakage_share": 0.06}, {"capacitance": 1e-9}, {"load_current": float("nan")}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/power-electronics/flyback_converter.py", ["--clamp-factor", "0.9"])
        self.assertEqual(result["operating_point"]["mode"], "continuous")

    def test_waveform_frames_show_what_the_lab_computes(self):
        rows = []
        for load in lab.LOAD_CURRENTS:
            point = lab.analyse(load_current=load)["operating_point"]
            wanted = [f"{v(point['duty_cycle']):.2f}", f"{v(point['magnetising_current_peak']):.2f} A", f"{v(point['secondary_current_peak']):.2f} A"]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("y1-waveforms", [f"{load:g} A" for load in lab.LOAD_CURRENTS], rows)


if __name__ == "__main__":
    unittest.main()
