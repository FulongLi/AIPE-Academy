"""The lesson "Design-oriented analysis of transfer functions": every number it teaches is computed by its lab, the
statements it makes about those numbers hold, the two editions are in step, its figures are current, and every frame
and read-out of its interactive figure shows the lab's values for that step."""
import math
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import course_lesson_checks  # noqa: E402  (puts the labs and the figure modules on the path)

import control_core as core  # noqa: E402
import control_corners as lab  # noqa: E402
import m2_corners as figures  # noqa: E402
import switching_cell as cell_lab  # noqa: E402

f = course_lesson_checks.f
ROOT = course_lesson_checks.ROOT
MU, OMEGA, MINUS = "\u03bc", "\u03a9", "\u2212"


def v(quantity: dict) -> float:
    return quantity["value"]


def khz(frequency: float, digits: int) -> str:
    return f(frequency / 1e3, digits, "kHz")


class DesignOrientedAnalysis(course_lesson_checks.LessonChecks, unittest.TestCase):
    SLUG = "design-oriented-analysis-of-transfer-functions"
    FOLDER = "curriculum/power-electronics/modelling-and-control"
    MODULE = "pe.modelling"
    FIGURES = figures
    # The design (24 V to 12 V, 150 uH, 100 uF, 4.8 Ohm, 0.05 Ohm assumed), the slopes of the lines in dB per decade,
    # the Q at which a pole pair splits, and the frequency in kHz at which the example reads the sketch.
    GIVEN = ["24", "12", "150", "100", "4.8", "0.05", "20", "40", "0.5", "10"]
    INTERACTIVE = ("m2-bode",)

    @classmethod
    def setUpClass(cls):
        cls.result = lab.analyse()
        cls.plant = core.Plant()

    def row(self, where: str) -> dict:
        return next(row for row in self.result["asymptote_error"]["rows"] if row["where"] == where)

    def quoted(self) -> list[str]:
        r = self.result
        form, damping, error, z = r["factored_form"], r["damping"], r["asymptote_error"], r["output_impedance"]
        return [
            f(v(form["gain"]["decibel"]), 1, "dB"), khz(form["resonance"]["value"], 2), f(form["quality"]["value"], 2),
            f(v(damping["quality_from_load_alone"]), 2), f(v(error["at_the_resonance"]), 1, "dB"), khz(form["esr_zero"]["value"], 1),
            f(v(r["asymptotes"]["line_at_10_khz"]), 1, "dB"), f(v(self.row("at 10 kHz")["exact"]), 1, "dB"),
            f(v(z["peak"]["magnitude"]), 2, OMEGA), f(v(damping["quality_from_series_resistance_alone"]), 1),
            f(v(error["at_the_zero"]), 1, "dB"), f(v(error["a_decade_below_the_resonance"]), 2, "dB"),
            f(v(self.row("an octave below the resonance")["error"]), 1, "dB"),
        ]

    # ---- the statements the lesson makes
    def test_the_worked_example_quotes_what_the_lab_computes(self):
        self.assertEqual(self.quoted(), ["27.6 dB", "1.29 kHz", "3.40", "3.92", "10.6 dB", "31.8 kHz", f"{MINUS}7.9 dB", f"{MINUS}7.4 dB",
                                         f"4.14 {OMEGA}", "24.5", "3.0 dB", "0.08 dB", "2.3 dB"])
        example = self.text().split("## Worked example")[1].split("## Try it")[0]
        for string in self.quoted()[:9]:
            self.assertIn(string, example)
        self.assertIn("assumed, describes no product", example)
        self.assertIn("假设值，不代表任何产品", self.text(language="zh-CN"))

    def test_the_design_is_the_running_design(self):
        inputs, cell = self.result["inputs"], cell_lab.analyse(simulate=False)
        self.assertEqual((v(inputs["v_in"]), v(inputs["inductance"]), v(inputs["capacitance"]), v(inputs["load"]), v(inputs["esr"])),
                         (24.0, 150e-6, 100e-6, 4.8, 0.05))
        self.assertEqual((v(inputs["v_in"]), v(inputs["duty"]), v(inputs["inductance"]), v(inputs["capacitance"]), v(inputs["load"]), v(inputs["frequency"])),
                         tuple(v(cell["inputs"][k]) for k in ("v_high", "duty", "inductance", "capacitance", "load", "frequency")))
        self.assertAlmostEqual(v(inputs["output_voltage"]), v(cell["buck"]["output_voltage"]))
        self.assertAlmostEqual(v(inputs["output_voltage"]), 12.0)
        form = self.result["factored_form"]
        self.assertEqual((form["resonance"]["value"], form["quality"]["value"], form["esr_zero"]["value"]),
                         (self.plant.resonance, self.plant.quality, self.plant.esr_zero))
        # what the neighbouring lessons state about the same converter
        self.assertEqual((khz(self.plant.resonance, 2), f(self.plant.quality, 2), khz(self.plant.esr_zero, 1)), ("1.29 kHz", "3.40", "31.8 kHz"))

    def test_the_formulas_of_the_lesson_give_the_lab_values(self):
        p, form = self.plant, self.result["factored_form"]
        w0 = 1.0 / math.sqrt(p.inductance * p.capacitance * (1.0 + p.esr / p.load))
        self.assertAlmostEqual(form["gain"]["value"], p.v_in)
        self.assertAlmostEqual(form["resonance"]["value"], w0 / (2 * math.pi), places=9)
        self.assertAlmostEqual(form["esr_zero"]["value"], 1.0 / (2 * math.pi * p.esr * p.capacitance), places=9)
        self.assertAlmostEqual(1.0 / form["quality"]["value"], w0 * p.inductance / p.load + w0 * p.esr * p.capacitance, places=12)
        # "1/Q is about R0/R + r/R0": within one per cent for the design
        r0 = math.sqrt(p.inductance / p.capacitance)
        self.assertAlmostEqual(v(form["characteristic_resistance"]), r0)
        self.assertAlmostEqual((r0 / p.load + p.esr / r0) * form["quality"]["value"], 1.0, delta=0.01)
        self.assertAlmostEqual(v(self.result["damping"]["quality_from_load_alone"]), p.load / r0)       # step 3: Q = R / R0
        self.assertAlmostEqual(v(self.result["damping"]["quality_from_series_resistance_alone"]), r0 / p.esr)
        # the factored form and the output impedance in the lesson's form equal the circuit
        wz = 2 * math.pi * form["esr_zero"]["value"]
        for frequency in (50.0, 900.0, 1293.0, 7e3, 31.8e3, 2e5):
            s = 2j * math.pi * frequency
            shape = (1 + s / wz) / (1 + s / (form["quality"]["value"] * w0) + (s / w0) ** 2)
            self.assertAlmostEqual(abs(p.v_in * shape / p.control_to_output(s) - 1.0), 0.0, places=12)
            self.assertAlmostEqual(abs(s * p.inductance * shape / p.output_impedance(s) - 1.0), 0.0, places=12)

    def test_the_lines_are_what_the_circuit_says(self):
        p = self.plant
        w = lambda frequency: 2 * math.pi * frequency
        # flat at the input voltage; then 1 / (w^2 L C); then r / (w L): each within two per cent of the lab's line
        self.assertAlmostEqual(lab.asymptote(p, 200.0), p.v_in)
        self.assertAlmostEqual(lab.asymptote(p, 8e3) / (p.v_in / (w(8e3) ** 2 * p.inductance * p.capacitance)), 1.0, delta=0.02)
        self.assertAlmostEqual(lab.asymptote(p, 2e5) / (p.v_in * p.esr / (w(2e5) * p.inductance)), 1.0, delta=0.02)
        # 40 and 20 dB per decade
        self.assertAlmostEqual(core.db(lab.asymptote(p, 2e3) / lab.asymptote(p, 2e4)), 40.0)
        self.assertAlmostEqual(core.db(lab.asymptote(p, 1e5) / lab.asymptote(p, 1e6)), 20.0)
        # the corners lie where the impedances are equal: w L = 1/(w C) and 1/(w C) = r, within one per cent
        self.assertAlmostEqual(w(p.resonance) * p.inductance * w(p.resonance) * p.capacitance, 1.0, delta=0.011)
        self.assertAlmostEqual(w(p.esr_zero) * p.capacitance * p.esr, 1.0)
        # above the resonance the capacitor is smaller than the load, and above the zero smaller than its series resistance
        self.assertLess(1.0 / (w(2 * p.resonance) * p.capacitance), p.load)
        self.assertLess(1.0 / (w(2 * p.esr_zero) * p.capacitance), p.esr)
        # the example: the line at 10 kHz lies below the exact curve, by about half a decibel
        row = self.row("at 10 kHz")
        self.assertAlmostEqual(v(row["straight_lines"]), v(self.result["asymptotes"]["line_at_10_khz"]))
        self.assertTrue(0.3 < v(row["error"]) < 0.8)
        self.assertLess(p.resonance, 10e3)
        self.assertLess(10e3, p.esr_zero)

    def test_each_component_moves_only_its_own_corners(self):
        rows = {row["doubled"]: row for row in self.result["sensitivity"]}
        moved = lambda row, key: abs(v(row[key]) - 1.0) > 0.02
        self.assertEqual({name: (moved(row, "resonance_ratio"), moved(row, "esr_zero_ratio"), moved(row, "quality_ratio")) for name, row in rows.items()},
                         {"L": (True, False, True), "C": (True, True, True), "R": (False, False, True), "r": (False, True, True),
                          "V_in": (False, False, False)})
        # the description of figure 3: which way each one moves
        self.assertLess(v(rows["L"]["quality_ratio"]), 1.0)
        self.assertGreater(v(rows["C"]["quality_ratio"]), 1.0)
        self.assertGreater(v(rows["R"]["quality_ratio"]), 1.0)
        self.assertLess(v(rows["r"]["quality_ratio"]), 1.0)
        for name in "LC":
            self.assertLess(v(rows[name]["resonance_ratio"]), 1.0)
        for name in "Cr":
            self.assertLess(v(rows[name]["esr_zero_ratio"]), 1.0)
        # "Try it": with the capacitance doubled only the middle line moves
        twice = core.Plant(capacitance=2 * self.plant.capacitance)
        self.assertAlmostEqual(lab.asymptote(twice, 200.0), lab.asymptote(self.plant, 200.0))
        self.assertAlmostEqual(lab.asymptote(twice, 9e4), lab.asymptote(self.plant, 9e4))
        self.assertLess(lab.asymptote(twice, 5e3), 0.6 * lab.asymptote(self.plant, 5e3))

    def test_what_the_lesson_says_about_damping(self):
        damping, p = self.result["damping"], self.plant
        # the load damps more than the series resistance in the design; a light load damps little
        self.assertGreater(v(damping["from_load"]), 5 * v(damping["from_series_resistance"]))
        qualities = [v(row["quality"]) for row in damping["against_load"]]
        self.assertEqual(qualities, sorted(qualities))
        # with no load Q stays finite, at R0 / r
        self.assertAlmostEqual(core.Plant(load=1e9).quality, v(damping["quality_from_series_resistance_alone"]), places=5)
        # the curve of figure 4 runs below both lines over the range drawn
        for row in damping["against_load"]:
            self.assertTrue(1.0 <= v(row["load"]) <= 100.0)
            self.assertLess(v(row["quality"]), min(v(row["from_load_alone"]), v(row["from_series_resistance_alone"])))
        # below Q = 0.5 the poles are real: the discriminant of 1 + s/(Q w0) + (s/w0)^2 changes sign at Q = 0.5
        for load, complex_pair in ((0.5, False), (0.7, True)):
            heavy = core.Plant(load=load)
            a1, a2 = lab.coefficients(heavy)
            self.assertEqual(heavy.quality > 0.5, complex_pair)
            self.assertEqual(a1 * a1 - 4 * a2 < 0.0, complex_pair)

    def test_how_wrong_the_lines_are(self):
        error, p = self.result["asymptote_error"], self.plant
        # at the resonance the denominator is j/Q: the curve stands Q above the corner (the zero adds a hundredth of a decibel)
        s = 2j * math.pi * p.resonance
        w0 = 2 * math.pi * p.resonance
        self.assertAlmostEqual(abs((1 + s / (p.quality * w0) + (s / w0) ** 2) * p.quality), 1.0, places=9)
        self.assertAlmostEqual(v(error["at_the_resonance"]), 20 * math.log10(p.quality), delta=0.01)
        self.assertEqual(f(v(error["at_the_resonance"]), 1), f(v(error["twenty_log_q"]), 1))
        self.assertAlmostEqual(v(error["at_the_zero"]), 20 * math.log10(math.sqrt(2.0)), delta=0.02)
        self.assertLess(v(error["a_decade_below_the_resonance"]), 0.1)
        self.assertLess(v(error["a_decade_above_the_zero"]), 0.1)
        self.assertGreater(v(self.row("an octave below the resonance")["error"]), 2.0)
        # figure 5: the error is largest at the resonance and has a second, lower hump at the zero
        curve = [(frequency, lab.error_db(p, frequency)) for frequency in core.log_frequencies(100.0, 100e3, 100)]
        self.assertAlmostEqual(max(curve, key=lambda point: point[1])[0], p.resonance, delta=0.03 * p.resonance)
        around_zero = [value for frequency, value in curve if 8e3 < frequency < 100e3]
        self.assertAlmostEqual(max(around_zero), v(error["at_the_zero"]), delta=0.05)
        self.assertTrue(all(value > -1e-9 for _, value in curve))

    def test_what_the_lesson_says_about_the_output_impedance(self):
        z, p = self.result["output_impedance"], self.plant
        w = lambda frequency: 2 * math.pi * frequency
        self.assertLess(v(z["peak"]["magnitude"]), p.load)                      # "below the load resistance"
        self.assertGreater(v(z["peak"]["magnitude"]), 0.8 * p.load)
        self.assertAlmostEqual(v(z["peak"]["frequency"]), p.resonance, delta=0.01 * p.resonance)
        # away from the resonance the smallest element wins: inductor, capacitor, series resistance (within six per cent)
        self.assertAlmostEqual(v(z["at_100_hz"]) / (w(100.0) * p.inductance), 1.0, delta=0.06)
        self.assertAlmostEqual(v(z["at_10_khz"]) * w(10e3) * p.capacitance, 1.0, delta=0.06)
        self.assertAlmostEqual(v(z["at_100_khz"]) / p.esr, 1.0, delta=0.06)
        for row in z["rows"]:
            frequency = v(row["frequency"])
            smallest = min(("inductor", "capacitor_branch", "load"), key=lambda name: v(row[name]))
            self.assertEqual(smallest, "inductor" if frequency < p.resonance else "capacitor_branch", frequency)
            self.assertAlmostEqual(v(row["capacitor_branch"]), math.hypot(p.esr, 1.0 / (w(frequency) * p.capacitance)))
            if not p.resonance / 3 < frequency < p.resonance * 3:  # away from the resonance the smallest branch is the output impedance
                self.assertAlmostEqual(v(row["exact"]) / v(row[smallest]), 1.0, delta=0.15, msg=frequency)
        # the same poles in every transfer function of the circuit
        for frequency in (300.0, 1293.0, 2e4):
            s = 2j * math.pi * frequency
            self.assertAlmostEqual(abs(p.line_to_output(s) / p.control_to_output(s) - p.duty / p.v_in), 0.0, places=12)

    def test_the_answers_of_the_self_check(self):
        l, c, load, esr, v_in = 22e-6, 47e-6, 2.0, 0.02, 48.0
        other = core.Plant(v_in=v_in, inductance=l, capacitance=c, load=load, esr=esr)
        answers = self.text().split("<details>")[1]
        r0 = other.characteristic_resistance
        for string in (f(core.db(v_in), 1, "dB"), khz(other.resonance, 2), f(other.esr_zero / 1e3, 0, "kHz"), f(r0, 3, OMEGA),
                       f(r0 / load + esr / r0, 3), f(core.db(2.7), 1, "dB"), f(core.db(4.0), 0, "dB")):
            self.assertIn(string, answers)
        self.assertEqual(f(other.quality, 1), "2.7")
        self.assertIn("≈ 2.7", answers)
        # question 3: the lines at 50 kHz, from the rounded figures of the answer and exactly
        self.assertEqual(f(40 * math.log10(10.2), 1), "40.3")
        self.assertIn(f"{MINUS}6.7 dB", answers)
        self.assertAlmostEqual(core.db(lab.asymptote(other, 50e3)), -6.7, delta=0.1)
        self.assertTrue(other.resonance < 50e3 < other.esr_zero)
        # question 4: no load
        self.assertEqual(f(r0 / esr, 0), "34")
        self.assertEqual(f(core.db(34.0), 0), "31")
        self.assertAlmostEqual(core.Plant(v_in=v_in, inductance=l, capacitance=c, load=1e9, esr=esr).quality, r0 / esr, places=4)
        # question 5: a quarter of the series resistance
        quarter = core.Plant(v_in=v_in, inductance=l, capacitance=c, load=load, esr=esr / 4)
        self.assertAlmostEqual(quarter.esr_zero / other.esr_zero, 4.0)
        self.assertAlmostEqual(quarter.resonance / other.resonance, 1.0, delta=0.01)
        self.assertTrue(1.0 < quarter.quality / other.quality < 1.1)
        self.assertAlmostEqual(core.db(lab.asymptote(other, 2e6) / lab.asymptote(quarter, 2e6)), 12.0, delta=0.1)
        self.assertAlmostEqual(lab.asymptote(quarter, 5e4), lab.asymptote(other, 5e4), delta=0.01 * lab.asymptote(other, 5e4))

    def test_the_lesson_says_truthfully_what_the_tools_do(self):
        self.assertFalse(self.result["aipe_tool"]["executed"])
        self.assertIn("No AIPE tool states corner frequencies", self.text())
        self.assertIn("blob/v0.3.1/", self.text())
        self.assertTrue(self.result["simulation"]["executed"])
        self.assertEqual(len(lab.CHECK_FREQUENCIES), 9)   # "at nine frequencies"
        self.assertEqual(len(self.result["simulation"]["points"]), 2)   # "two points of the curve"

    # ---- the figures show the lab's numbers
    def drawn(self, name: str) -> str:
        return re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / name).read_text(encoding="utf-8"))

    def test_the_static_figures_show_the_lab_values(self):
        r = self.result
        form, z, error, damping = r["factored_form"], r["output_impedance"], r["asymptote_error"], r["damping"]
        for tail in (".svg", ".narrow.svg", ".zh-CN.svg", ".zh-CN.narrow.svg"):
            who = self.drawn("m2-who" + tail)
            for row in [{"resonance": q(form["resonance"]["value"]), "quality": q(form["quality"]["value"]), "esr_zero": q(form["esr_zero"]["value"])}] + \
                    [row for row in r["sensitivity"] if row["doubled"] != "V_in"]:
                for string in (f"Q {f(v(row['quality']), 2)}", khz(v(row["resonance"]), 2), khz(v(row["esr_zero"]), 1)):
                    self.assertIn(string, who, tail)
            self.assertIn(f"{f(v(z['peak']['magnitude']), 2)} {OMEGA}", self.drawn("m2-impedance" + tail))
            self.assertIn(f"{f(v(error['at_the_resonance']), 1)} dB", self.drawn("m2-error" + tail))
            self.assertIn(f"{f(v(error['at_the_zero']), 1)} dB", self.drawn("m2-error" + tail))
            self.assertIn(f"Q {f(v(damping['quality']), 2)}", self.drawn("m2-damping" + tail))
            self.assertIn(f(v(damping["quality_from_series_resistance_alone"]), 1), self.drawn("m2-damping" + tail))
            factors = self.drawn("m2-factors" + tail)
            for string in (f"{f(v(form['gain']['decibel']), 1)} dB", khz(form["resonance"]["value"], 2), khz(form["esr_zero"]["value"], 1)):
                self.assertIn(string, factors, tail)

    def test_every_frame_and_read_out_shows_the_lab_values_of_its_step(self):
        data = self.manifest("m2-bode")
        steps = self.result["capacitance_steps"]
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(len(data["steps"]), len(steps))
        self.assertEqual(data["steps"][data["default"]]["number"], 100.0)
        self.assertLessEqual(len(data["steps"]), 12)
        gain = f"{f(v(self.result['factored_form']['gain']['decibel']), 1)} dB"
        for step, row in zip(data["steps"], steps):
            plant = core.Plant(capacitance=v(row["capacitance"]))
            # the row of the lab is the plant with that capacitance
            self.assertEqual((v(row["resonance"]), v(row["quality"]), v(row["esr_zero"])), (plant.resonance, plant.quality, plant.esr_zero))
            capacitance = f"{v(row['capacitance']) * 1e6:.0f} {MU}F"
            resonance, quality, zero = khz(plant.resonance, 2), f(plant.quality, 2), khz(plant.esr_zero, 1)
            peak = f"{f(20 * math.log10(plant.quality), 1)} dB"
            self.assertAlmostEqual(step["number"], v(row["capacitance"]) * 1e6)
            self.assertEqual(len(step["readouts"]), 3)
            for language in ("en", "zh-CN"):
                self.assertEqual(step["value"][language], capacitance)
                self.assertEqual([readout["value"][language] for readout in step["readouts"]], [resonance, quality, zero])
                for string in (resonance, quality, zero, peak, f"{v(row['capacitance']) * 1e6:.0f}"):
                    self.assertIn(string, step["alt"][language])
            for file, content in self.frame_texts("m2-bode", step).items():
                for string in (capacitance, resonance, f"Q {quality}", zero, gain):
                    self.assertIn(string, content, file)
                # nothing else is written into a frame but the axis: every number with a decimal point is one of these
                body = content.split("Q " + quality, 1)[1]
                self.assertEqual(set(re.findall(r"\d+\.\d+", body)), {zero.split()[0], gain.split()[0]}, file)
        # the alternative text: "the flat line and the last line do not move"
        self.assertEqual(len({round(v(row["line_at_100_khz"]), 9) for row in steps}), 1)
        # the corners drawn in a frame lie where the lab puts them
        for capacitance in lab.CAPACITANCE_STEPS:
            plant = core.Plant(capacitance=capacitance)
            points = figures.asymptote_points(plant)
            self.assertEqual(len(points), 4)
            self.assertAlmostEqual(10 ** points[1][0], plant.resonance, places=6)
            self.assertAlmostEqual(10 ** points[2][0], plant.esr_zero, places=5)
            self.assertAlmostEqual(points[1][1], core.db(plant.v_in), places=9)


def q(value: float) -> dict:
    return {"value": value}


if __name__ == "__main__":
    unittest.main()
