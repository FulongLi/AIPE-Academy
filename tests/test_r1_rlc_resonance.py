"""The lesson on RLC circuits and resonance: beside the checks every picture-first lesson inherits, the statements the
lesson makes about its numbers, its agreement with the buck lesson, its self-check answers, and the numbers of every
frame of its interactive figure."""
import math
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lesson_checks import ROOT, LessonChecks, catalogue, f, v  # noqa: E402

import rlc_resonance as lab  # noqa: E402
import r1_rlc_resonance as figures  # noqa: E402

MU = "\u03bc"
SLUG = "rlc-circuits-and-resonance"
BUCK = "curriculum/power-electronics/dc-dc-conversion/buck-converter-fundamentals.md"


def load_text(resistance: float) -> str:
    return f"{resistance:.2f}".rstrip("0").rstrip(".")


class RlcResonance(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/foundations/circuits", "f.dynamics"
    FIGURES = figures
    GIVEN = ["100"]  # the switching frequency of the small converter, 100 kHz
    INTERACTIVE = ("r1-load",)

    def quoted(self) -> list[str]:
        """What the lab computes now, formatted as the lesson prints it."""
        d = lab.analyse()
        inputs, nat, damping, other = d["inputs"], d["natural"], d["damping"], d["same_frequency_other_impedance"]
        cases = {case["name"]: case for case in d["step_response"]["cases"]}
        return [
            f(1e6 * v(inputs["inductance"]), 0, MU + "H"), f(1e6 * v(inputs["capacitance"]), 0, MU + "F"),
            f(v(inputs["resistance"]), 1, "Ω"), f(v(inputs["voltage"]), 0, "V"), f(v(inputs["drive"]), 0, "V"),
            f(v(nat["angular_frequency"]), 0, "rad/s"), f(v(nat["frequency"]), 0, "Hz"), f(v(nat["characteristic_impedance"]), 2, "Ω"),
            f(v(d["lossless"]["current_amplitude"]), 2, "A"),
            f(1e6 * v(other["inductance"]), 0, MU + "H"), f(1e6 * v(other["capacitance"]), 0, MU + "F"),
            f(v(other["characteristic_impedance"]), 2, "Ω"), f(v(other["current_amplitude"]), 2, "A"),
            f(v(damping["quality_factor"]), 2), f(v(damping["damping_ratio"]), 3),
            f(v(damping["same_resistor_in_series_with_the_inductor"]["quality_factor"]), 2),
            f(v(cases["critically damped"]["resistance"]), 2, "Ω"), f(v(cases["overdamped"]["resistance"]), 2, "Ω"),
            f(v(damping["ringing_frequency"]), 0, "Hz"), f(100 * v(damping["overshoot"]), 0, "%"), f(v(damping["peak_voltage"]), 1, "V"),
            f(1e3 * v(damping["envelope_time_constant"]), 2, "ms"), f(1e3 * v(damping["envelope_at_one_percent_after"]), 2, "ms"),
            f(v(d["driven"]["steady_amplitude"]), 2, "V"),
        ]

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        nat, damping, loop = d["natural"], d["damping"], d["lossless"]
        # The two energies add up to a constant, and each is the whole when the other is zero.
        for row in loop["curve"]:
            self.assertAlmostEqual(v(row["capacitor_energy"]) + v(row["inductor_energy"]), v(loop["energy"]), places=12)
        quarter = loop["curve"][len(loop["curve"]) // 8]
        self.assertAlmostEqual(v(quarter["time"]), v(nat["period"]) / 4)
        self.assertAlmostEqual(v(quarter["voltage"]), 0.0, places=9)
        self.assertAlmostEqual(v(quarter["inductor_energy"]), v(loop["energy"]))
        # The characteristic impedance is the ratio of the two amplitudes; the second pair has the same frequency.
        self.assertAlmostEqual(v(loop["voltage_amplitude"]) / v(loop["current_amplitude"]), v(nat["characteristic_impedance"]))
        other = d["same_frequency_other_impedance"]
        self.assertAlmostEqual(v(other["frequency"]), v(nat["frequency"]))
        self.assertAlmostEqual(v(d["inputs"]["voltage"]) / v(other["current_amplitude"]), v(other["characteristic_impedance"]))
        # Q = R / Z0 for the load across the capacitor, the reciprocal for the same resistor in series.
        self.assertAlmostEqual(v(damping["quality_factor"]), v(d["inputs"]["resistance"]) / v(nat["characteristic_impedance"]))
        self.assertAlmostEqual(v(damping["damping_ratio"]), 1 / (2 * v(damping["quality_factor"])))
        self.assertAlmostEqual(v(damping["same_resistor_in_series_with_the_inductor"]["quality_factor"]), 1 / v(damping["quality_factor"]))
        # Critical damping at R = Z0 / 2; all three cases end at the step voltage; the heavier load is the more damped.
        cases = d["step_response"]["cases"]
        self.assertAlmostEqual(v(cases[1]["resistance"]), v(nat["characteristic_impedance"]) / 2)
        self.assertEqual([c["case"] for c in cases], ["underdamped", "critically damped", "overdamped"])
        for case in cases:
            self.assertAlmostEqual(v(case["curve"][-1]["voltage"]), 12.0, delta=0.05)
        self.assertGreater(v(cases[0]["resistance"]), v(cases[1]["resistance"]))
        self.assertGreater(v(cases[1]["resistance"]), v(cases[2]["resistance"]))
        # The ringing is a little slower than the natural frequency; the envelope has the time constant 2 R C.
        self.assertLess(v(damping["ringing_frequency"]), v(nat["frequency"]))
        self.assertGreater(v(damping["ringing_frequency"]), 0.99 * v(nat["frequency"]))
        self.assertAlmostEqual(v(damping["envelope_time_constant"]), 2 * v(d["inputs"]["resistance"]) * v(d["inputs"]["capacitance"]))
        self.assertAlmostEqual(v(damping["peak_voltage"]), 12.0 * (1 + v(damping["overshoot"])))
        # Driven at the natural frequency the swing levels off at Q times the drive, where heat and feed are equal.
        driven = d["driven"]
        self.assertAlmostEqual(v(driven["frequency"]), v(nat["frequency"]))
        self.assertAlmostEqual(v(driven["steady_amplitude"]), v(damping["quality_factor"]) * v(driven["drive_amplitude"]))
        self.assertAlmostEqual(v(driven["largest_voltage_in_the_last_period_shown"]), v(driven["steady_amplitude"]), delta=0.01)
        per_period = driven["energy_per_period_in_steady_state"]
        self.assertAlmostEqual(v(per_period["fed_in"]), v(per_period["turned_to_heat"]))
        # The switching frequency of the converter lies far above the natural frequency of its filter.
        self.assertGreater(100e3 / v(nat["frequency"]), 50.0)

    def test_the_buck_lesson_says_what_this_lesson_says_about_it(self):
        buck = (ROOT / BUCK).read_text(encoding="utf-8")
        damping = lab.analyse()["damping"]
        self.assertIn(f"peaks at {f(v(damping['peak_voltage']), 1, 'V')}", buck)
        self.assertIn(f"= {f(v(damping['damping_ratio']), 3)}", buck)
        self.assertIn("ringing of parasitic capacitance and inductance at the switch node", buck)
        for language in ("en", "zh-CN"):
            self.assertIn(f(v(damping["peak_voltage"]), 1, "V"), self.text(language=language).partition("</details>")[2])

    def test_self_check_answers(self):
        l, c = 10e-6, 1e-6
        w0, z0 = 1 / math.sqrt(l * c), math.sqrt(l / c)
        z_filter = math.sqrt(150e-6 / 100e-6)
        answers = [f(w0, 0, "rad/s"), f(w0 / (2 * math.pi) / 1e3, 1, "kHz"), f(z0, 2, "Ω"), f(5 / z0, 2, "A"), f(10 / z0, 2),
                   f(z0 / (2 * 10), 3), f(z0 / 2, 2, "Ω"), f(z_filter / 0.1, 1), f(48 / z_filter, 1), f(48 / z_filter, 1, "V")]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"{language}: the answers do not hold {string!r}")
        # The lab gives the same for the loop of the questions and for the lightly loaded filter.
        loop = lab.analyse(l=l, c=c, r=10.0, v=5.0)
        self.assertEqual(f(v(loop["natural"]["frequency"]) / 1e3, 1, "kHz"), answers[1])
        self.assertEqual(f(v(loop["lossless"]["current_amplitude"]), 2, "A"), answers[3])
        self.assertEqual(f(v(loop["damping"]["damping_ratio"]), 3), answers[5])
        self.assertTrue(loop["damping"]["rings"])
        self.assertEqual(f(v(loop["damping"]["critical_resistance"]), 2, "Ω"), answers[6])
        self.assertEqual(f(v(lab.analyse(r=0.1)["damping"]["same_resistor_in_series_with_the_inductor"]["quality_factor"]), 1), answers[7])
        self.assertEqual(f(v(lab.analyse(r=48.0)["driven"]["steady_amplitude"]), 1, "V"), answers[9])

    def test_the_curves_are_those_of_the_lab(self):
        d = lab.analyse()
        wide = (ROOT / figures.OUT / "r1-energy.svg").read_text(encoding="utf-8")
        self.assertIn(f"{1e3 * v(d['lossless']['energy']):.1f} mJ", wide)
        swing = re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / "r1-swing.svg").read_text(encoding="utf-8"))
        self.assertIn(f"{v(d['lossless']['current_amplitude']):.2f} A", swing)
        cases = re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / "r1-cases.svg").read_text(encoding="utf-8"))
        for case in d["step_response"]["cases"]:
            self.assertIn(f"{load_text(v(case['resistance']))} Ω", cases)
        self.assertIn(f"{v(d['damping']['peak_voltage']):.1f} V", cases)
        build_up = re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / "r1-build-up.svg").read_text(encoding="utf-8"))
        self.assertIn(f"{v(d['driven']['steady_amplitude']):.2f} V", build_up)
        self.assertIn(f"{v(d['natural']['frequency']):.0f} Hz", build_up)

    def test_every_frame_shows_what_the_lab_computes(self):
        rows = lab.analyse()["against_load"]
        data = self.manifest("r1-load")
        self.assertTrue(7 <= len(data["steps"]) <= 9)
        self.assertEqual((data["parameter"]["kind"], data["parameter"]["id"]), ("range", "load"))
        self.assertEqual([step["number"] for step in data["steps"]], [float(f"{v(row['resistance']):.6g}") for row in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], 4.8)
        # From heavily to lightly damped: the overdamped load of Figure 5, the critically damped load, then ringing.
        self.assertEqual([row["case"] for row in rows], ["overdamped", "critically damped"] + ["underdamped"] * (len(rows) - 2))
        self.assertEqual(v(rows[0]["resistance"]), v(lab.analyse()["step_response"]["cases"][2]["resistance"]))
        self.assertAlmostEqual(v(rows[1]["resistance"]), v(lab.analyse()["damping"]["critical_resistance"]))
        expected = []
        for row in rows:
            quality, overshoot = f(v(row["quality_factor"]), 2), f(100 * v(row["overshoot"]), 0, "%")
            ringing = f(v(row["ringing_frequency"]), 0, "Hz") if row["rings"] else None
            expected.append({"readouts": {"en": [quality, overshoot, ringing or "no ringing"], "zh-CN": [quality, overshoot, ringing or "不振荡"]},
                             "drawn": [f"{load_text(v(row['resistance']))} Ω", quality, overshoot] + ([ringing] if ringing else [])})
        self.frames_show("r1-load", [f"{load_text(v(row['resistance']))} Ω" for row in rows], expected)
        for step, row in zip(data["steps"], rows):
            self.assertEqual([r["label"]["en"] for r in step["readouts"]], ["Quality factor", "Overshoot", "Ringing frequency"])
            self.assertEqual([r["label"]["zh-CN"] for r in step["readouts"]], ["品质因数", "超调量", "振荡频率"])
            self.assertNotRegex(step["alt"]["zh-CN"] + step["alt"]["en"], "欧|ohms")
            for language in ("en", "zh-CN"):
                self.assertIn(f(v(row["quality_factor"]), 2), step["alt"][language])
            # Only a frame that rings names an envelope; a frame that does not says so.
            for file, content in self.frame_texts("r1-load", step).items():
                self.assertEqual("envelope through the peaks" in content or "经过各峰值的包络线" in content, row["rings"], file)
                if not row["rings"]:
                    self.assertTrue("no ringing" in content or "不振荡" in content, file)

    def test_the_curve_of_a_frame_is_the_curve_of_the_lab(self):
        # The peak marker of each ringing frame stands where the lab puts the first peak: the frames differ in it.
        data = self.manifest("r1-load")
        polylines = set()
        for step in data["steps"]:
            content = ((ROOT / figures.OUT) / f"{step['frame']}.svg").read_text(encoding="utf-8")
            longest = max(re.findall(r'<polyline points="([^"]+)"', content), key=len)
            self.assertEqual(len(longest.split()), lab.SAMPLES + 1)
            polylines.add(longest)
        self.assertEqual(len(polylines), len(data["steps"]))

    def test_the_circuit_shows_both_places_of_the_resistor(self):
        damping = lab.analyse()["damping"]
        for name in ("r1-circuit.svg", "r1-circuit.narrow.svg", "r1-circuit.zh-CN.svg", "r1-circuit.zh-CN.narrow.svg"):
            content = re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / name).read_text(encoding="utf-8")).replace("\u200b", "")
            self.assertIn(f"= {f(v(damping['quality_factor']), 2)}", content, name)
            self.assertIn(f"= {f(v(damping['same_resistor_in_series_with_the_inductor']['quality_factor']), 2)}", content, name)
            self.assertEqual(content.count("4.8 Ω"), 3, name)  # once in the subtitle and once beside each resistor

    def test_the_lesson_stands_where_the_map_puts_it(self):
        lessons = {row["slug"]: row for row in catalogue.build()[catalogue.LESSONS_OUT]["lessons"]}
        for suffix in ("", "-zh"):
            row = lessons[SLUG + suffix]
            self.assertEqual(row["level"], "undergraduate")
            self.assertEqual(row["labs"], ["labs/foundations/rlc_resonance.py"])
            self.assertEqual(row["prerequisites"], ["capacitors-inductors-and-rc-rl-transients" + suffix])
            self.assertEqual(row["academic_references"], ["mit-6-002-2007"])

    def test_the_bode_lesson_and_the_lesson_on_soft_switching_are_linked(self):
        for language, names in (("en", ("transfer functions and Bode plots", "Soft switching: ZVS and ZCS")),
                                ("zh-CN", ("传递函数与波特图", "软开关：零电压开关与零电流开关"))):
            body = self.text(language=language)
            for name in names:
                self.assertIn(name, body)
            tail = ".md" if language == "en" else ".zh-CN.md"
            self.assertIn("../signals/transfer-functions-and-bode-plots" + tail, body)
            self.assertIn("](../../power-electronics/isolated-and-resonant/soft-switching-zvs-and-zcs" + tail + ")", body)
            self.assertIn("No AIPE tool is needed for this lesson." if language == "en" else "本课不需要任何 AIPE 工具。", body)


if __name__ == "__main__":
    unittest.main()
