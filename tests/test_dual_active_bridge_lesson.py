"""The picture-first lesson on the dual active bridge: every number taught is computed by its lab, the lab agrees
with an independent integration of the inductor current and, where it is installed, with AIPE Electrical Design,
and the inherited checks keep the editions in step, the figures current and the interactive figure in its contract."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import dual_active_bridge as lab  # noqa: E402
import soft_switching  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import x1_dual_active_bridge  # noqa: E402

MU = "\u03bc"
SLUG = "dual-active-bridge-fundamentals"


def simulate(v1: float, v2r: float, frequency: float, inductance: float, phi: float, steps: int = 200000) -> tuple[float, float, float]:
    """Integrate the inductor voltage of the two square waves over one period, remove the mean of the current
    (the steady state has none) and return power, RMS current and the current when bridge 1 switches."""
    dt = 1.0 / (frequency * steps)
    shift = phi / (2.0 * math.pi)
    current, values = 0.0, []
    for k in range(steps):
        x = (k + 0.5) / steps
        a = v1 if x < 0.5 else -v1
        b = v2r if shift <= x < shift + 0.5 else -v2r
        values.append((current, a))
        current += (a - b) / inductance * dt
    mean = sum(i for i, _ in values) / steps
    power = sum((i - mean) * a for i, a in values) / steps
    rms = math.sqrt(sum((i - mean) ** 2 for i, _ in values) / steps)
    return power, rms, values[0][0] - mean


class DualActiveBridge(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/power-electronics/isolated-and-resonant", "pe.isolated"
    FIGURES, GIVEN, LEAST_DELIMITERS, LEAST_QUOTED, INTERACTIVE = x1_dual_active_bridge, [], 6, 5, ("x1-waveforms",)

    def quoted(self):
        d = lab.analyse()
        i, point = d["inputs"], d["operating_point"]
        low = next(r for r in d["against_output_voltage"] if v(r["v2"]) == 360.0)
        light = d["soft_switching"]["energy_condition_at_light_load"]
        return [
            f(v(i["v1"]), 0, "V"), f(v(i["v2"]), 0, "V"), f(v(i["turns_ratio"]), 0), f(v(i["frequency"]) / 1e3, 0, "kHz"),
            f(1e6 * v(i["inductance"]), 0, MU + "H"), f(v(i["phase_shift"]), 1), f(v(point["power"]) / 1e3, 1, "kW"),
            f(v(d["largest_power"]["power"]) / 1e3, 1, "kW"), f(v(point["current_when_bridge_2_switches"]), 1, "A"), f(v(point["current_rms"]), 1, "A"),
            f(v(low["v2"]), 0, "V"), f(v(low["least_phase_shift_for_the_right_direction"]), 0),
            f(v(low["power_below_which_one_bridge_loses_it"]) / 1e3, 1, "kW"), f(v(light["least_current_at_the_switching_instant"]), 1, "A"),
            f(v(light["power"]) / 1e3, 1, "kW"),
        ]

    def test_the_example_of_the_tool(self):
        d = lab.analyse()
        self.assertAlmostEqual(v(d["operating_point"]["power"]), 10000.0, places=6)
        self.assertAlmostEqual(v(d["operating_point"]["current_rms"]), 13.6775, places=4)      # the value the tool's README prints
        self.assertAlmostEqual(v(d["largest_power"]["power"]), 800.0 * 800.0 / (8.0 * 100e3 * 35e-6), places=6)
        self.assertTrue(no_nan({k: x for k, x in d.items() if k != "soft_switching"}))

    def test_closed_forms_against_an_integration_of_the_two_square_waves(self):
        for v2, angle in ((400.0, 22.5), (360.0, 22.5), (480.0, 60.0), (320.0, 10.0)):
            d = lab.analyse(v2=v2, phase_shift=angle)
            power, rms, at_switching = simulate(800.0, 2.0 * v2, 100e3, 35e-6, math.radians(angle))
            point = d["operating_point"]
            self.assertAlmostEqual(v(point["power"]), power, delta=2e-4 * abs(power) + 1.0, msg=(v2, angle))
            self.assertAlmostEqual(v(point["current_rms"]), rms, delta=2e-4 * rms, msg=(v2, angle))
            self.assertAlmostEqual(v(point["current_when_bridge_1_switches"]), at_switching, delta=0.02, msg=(v2, angle))

    def test_power_curve_and_direction_of_the_current(self):
        d = lab.analyse()
        powers = [v(r["power"]) for r in d["against_phase_shift"]]
        self.assertEqual(powers, sorted(powers))
        self.assertAlmostEqual(powers[-1], v(d["largest_power"]["power"]))
        # Matched voltages: the right direction at both bridges at every phase shift.
        self.assertTrue(all(r["direction_right_at_bridge_1"] and r["direction_right_at_bridge_2"] for r in d["against_phase_shift"]))
        # Unequal voltages: just below the least phase shift one bridge has the wrong direction, just above none has.
        for row in d["against_output_voltage"]:
            least = v(row["least_phase_shift_for_the_right_direction"])
            if least == 0.0:
                self.assertEqual(row["bridge_that_loses_it"], "none")
                continue
            below = lab.analyse(v2=v(row["v2"]), phase_shift=least - 0.5)["operating_point"]
            above = lab.analyse(v2=v(row["v2"]), phase_shift=least + 0.5)["operating_point"]
            wrong = "bridge 1" if not below["direction_right_at_bridge_1"] else "bridge 2"
            self.assertEqual(row["bridge_that_loses_it"], wrong)
            self.assertNotEqual(below["direction_right_at_bridge_1"], below["direction_right_at_bridge_2"])
            self.assertTrue(above["direction_right_at_bridge_1"] and above["direction_right_at_bridge_2"])
        # "Predict first": at 45 degrees the power is less than doubled, the current at the switching instant exactly doubled.
        wide = lab.analyse(phase_shift=45.0)["operating_point"]
        self.assertLess(v(wide["power"]), 2.0 * v(d["operating_point"]["power"]))
        self.assertAlmostEqual(v(wide["current_when_bridge_1_switches"]), 2.0 * v(d["operating_point"]["current_when_bridge_1_switches"]))
        # At the power of the design point a low voltage at port 2 costs current.
        rows = {v(r["v2"]): r for r in d["against_output_voltage"]}
        self.assertGreater(v(rows[320.0]["at_the_power_of_the_design_point"]["current_rms"]), v(d["operating_point"]["current_rms"]))

    def test_the_energy_condition_is_that_of_the_soft_switching_lab(self):
        d = lab.analyse()
        light = d["soft_switching"]["energy_condition_at_light_load"]
        soft = soft_switching.analyse(inductance=35e-6)
        # Both legs of bridge 1 move twice the output charge each, against the referred voltage of bridge 2.
        energy = 2.0 * v(soft["charge"]["output_charge"]) * 800.0
        self.assertAlmostEqual(v(light["energy_the_inductor_must_give"]), energy)
        self.assertAlmostEqual(0.5 * 35e-6 * v(light["least_current_at_the_switching_instant"]) ** 2, energy)
        self.assertGreater(v(light["least_current_at_the_switching_instant"]), v(soft["energy_condition"]["least_current"]))
        at = lab.analyse(phase_shift=v(light["phase_shift"]))["operating_point"]
        self.assertAlmostEqual(abs(v(at["current_when_bridge_1_switches"])), v(light["least_current_at_the_switching_instant"]), places=9)
        self.assertAlmostEqual(v(at["power"]), v(light["power"]), places=6)
        self.assertIsNone(lab.analyse(v2=360.0)["soft_switching"]["energy_condition_at_light_load"])

    def test_agreement_with_aipe_electrical_design_where_it_is_installed(self):
        check = lab.analyse()["aipe_electrical_design"]
        if not check["available"]:
            self.assertIn("not installed", check["skipped"])
            self.skipTest("aipe_electrical is not installed")
        self.assertTrue(check["agree"])
        self.assertLess(v(check["largest_relative_difference"]), 1e-9)

    def test_statements_of_the_lesson(self):
        text = self.text()
        self.assertIn("not a measurement", text)
        self.assertIn("describe no product", text)
        self.assertIn("installed and run", text)
        self.assertIn("read and not run", text)
        self.assertIn("没有运行", self.text(language="zh-CN"))

    def test_refusals_and_command_line(self):
        for kwargs in ({"v1": 0.0}, {"inductance": -1.0}, {"phase_shift": 91.0}, {"phase_shift": 0.0}, {"frequency": float("inf")}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/power-electronics/dual_active_bridge.py", ["--phase-shift", "120"])
        self.assertAlmostEqual(result["operating_point"]["power"]["value"], 10000.0, places=6)

    def test_waveform_frames_show_what_the_lab_computes(self):
        rows = []
        for angle in lab.PHASE_SHIFTS:
            point = lab.analyse(phase_shift=angle)["operating_point"]
            wanted = [f"{v(point['power']) / 1e3:.1f} kW", f"{v(point['current_rms']):.1f} A", f"\u2212{abs(v(point['current_when_bridge_1_switches'])):.1f} A"]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("x1-waveforms", [f"{angle:g}\u00b0" for angle in lab.PHASE_SHIFTS], rows)


if __name__ == "__main__":
    unittest.main()
