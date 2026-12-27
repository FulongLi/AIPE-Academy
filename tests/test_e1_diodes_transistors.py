"""The Foundations lesson "Diodes and transistors as switches": what LessonChecks asks of every picture-first lesson,
and the statements this lesson makes about its numbers, its self-check answers, its links and the frames of its
interactive load line."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lesson_checks import ROOT, LessonChecks, MINUS, catalogue, f, v  # noqa: E402

import diodes_and_transistors as lab  # noqa: E402
import e1_diodes_transistors as figures  # noqa: E402

MU = "\u03bc"


class DiodesAndTransistors(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "diodes-and-transistors-as-switches", "curriculum/foundations/electronics", "f.electronics"
    FIGURES = figures
    GIVEN = []  # the assumed device values are inputs of the lab and are formatted from its output like the results
    LEAST_DELIMITERS = 10
    INTERACTIVE = ("e1-load-line",)

    def quoted(self) -> list[str]:
        d = lab.analyse()
        inputs, diode, circuit, worst, full, on = d["inputs"], d["diode"], d["diode_circuit"], d["worst_point"], d["fully_on"], d["on_state"]
        return [
            f(v(inputs["voltage"]), 0, "V"), f(v(inputs["resistance"]), 1, "Ω"), f(v(inputs["current"]), 1, "A"), f(v(inputs["duty"]), 1),
            f(1e6 * v(inputs["saturation_current"]), 0, MU + "A"), f(1e3 * v(inputs["slope_voltage"]), 0, "mV"),
            f(v(inputs["knee"]), 2, "V"), f(v(inputs["diode_resistance"]), 2, "Ω"), f(v(inputs["threshold"]), 0, "V"),
            f(v(inputs["gate_on"]), 0, "V"), f(v(inputs["on_resistance"]), 2, "Ω"),
            f(v(diode["drop_exponential"]), 2, "V"), f(v(diode["drop_straight_line"]), 2, "V"),
            f(v(diode["largest_difference_in_the_range"]), 2, "V"), f(v(diode["against_current"][-1]["current"]), 0, "A"),
            f(v(circuit["forward"]["current"]), 2, "A"), f(v(circuit["forward"]["diode_voltage"]), 2, "V"),
            f(v(circuit["reversed"]["diode_voltage"]), 0, "V"),
            *[f(v(row["gate_voltage"]), 0 if v(row["gate_voltage"]).is_integer() else 1, "V") for row in d["transistor"]["curves"]],
            f(v(worst["gate_voltage"]), 2, "V"), f(v(worst["voltage"]), 0, "V"), f(v(worst["current"]), 1, "A"), f(v(worst["power"]), 0, "W"),
            f(v(full["voltage"]), 2, "V"), f(v(full["current"]), 2, "A"), f(v(full["power"]), 1, "W"), f(v(full["resistor_power"]), 1, "W"),
            f(v(on["transistor"]["drop"]), 3, "V"), f(v(on["transistor"]["power_while_on"]), 2, "W"),
            f(v(on["transistor"]["average_current"]), 2, "A"), f(v(on["transistor"]["rms_current"]), 2, "A"),
            f(v(on["diode"]["conduction_loss"]), 2, "W"), f(v(on["transistor"]["conduction_loss"]), 2, "W"),
        ]

    def test_the_lesson_quotes_the_results_of_its_sections(self):
        for language in ("en", "zh-CN"):
            body = self.text(language=language)
            for string in ("0.74 V", "0.75 V", "4.82 A", "0.84 V", MINUS + "24 V", "3.41 V", "30 W", "1.2 W", "117.5 W", "0.125 V",
                           "0.31 W", "1.25 A", "1.77 A", "0.94 W", "0.16 W"):
                self.assertIn(string, body, f"{language}: {string}")
                self.assertIn(string, self.quoted())
        self.assertIn("describe no product", self.text())
        self.assertIn("不对应任何产品", self.text(language="zh-CN"))

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        diode, circuit, worst, full, on = d["diode"], d["diode_circuit"], d["worst_point"], d["fully_on"], d["on_state"]
        # The straight line and the exponential agree at the converter current to about 0.01 V.
        self.assertAlmostEqual(v(diode["difference"]), 0.01, delta=0.005)
        # The current multiplies by e with every slope voltage, and backwards it is the negligible scale current.
        self.assertAlmostEqual(lab.diode_current(0.70, 1e-6, 0.05) / lab.diode_current(0.65, 1e-6, 0.05), math.e, places=4)
        self.assertLess(v(diode["reverse_current_exponential"]), 1e-5)
        # The line is set to fit at the converter current; it is farthest off at the end of the range, at twice that current.
        last = diode["against_current"][-1]
        self.assertAlmostEqual(v(last["current"]), 2 * v(d["inputs"]["current"]))
        self.assertAlmostEqual(v(last["difference"]), v(diode["largest_difference_in_the_range"]))
        self.assertGreater(v(last["difference"]), 0.0)  # the line reads high there
        # On the load line p = v (V - v) / R, largest where the transistor takes half the source voltage.
        source, r = v(d["inputs"]["voltage"]), v(d["inputs"]["resistance"])
        best = max((x * (source - x) / r, x) for x in (source * k / 1000 for k in range(1001)))
        self.assertAlmostEqual(best[1], source / 2)
        self.assertAlmostEqual(best[0], v(worst["power"]), places=5)
        # Forward the assumption "on" holds, reversed the assumption "off"; reversed and assumed on the current is negative.
        self.assertTrue(circuit["forward"]["consistent"] and circuit["reversed"]["consistent"])
        self.assertLess(v(circuit["reversed"]["if_assumed_on"]["current"]), 0.0)
        self.assertLess(v(circuit["reversed"]["diode_voltage"]), v(d["inputs"]["knee"]))
        # At the gate voltage for fully on, the flat part lies far above any current of the circuit.
        gain, drive = v(d["transistor"]["gain"]), v(d["inputs"]["gate_on"]) - v(d["inputs"]["threshold"])
        self.assertGreater(0.5 * gain * drive * drive, 10 * v(circuit["load_line"]["current_at_no_voltage"]))
        # At the worst point the transistor dissipates as much as the resistor receives; at both ends it dissipates little.
        self.assertAlmostEqual(v(worst["power"]), v(worst["resistor_power"]), places=5)
        self.assertEqual(v(d["against_gate_voltage"][0]["power"]), 0.0)
        self.assertLess(v(full["power"]), 0.05 * v(worst["power"]))
        self.assertAlmostEqual(v(full["voltage"]) * v(full["current"]), v(full["power"]))
        # The diode loses more than the transistor, and most of its loss comes from the knee voltage.
        self.assertGreater(v(on["diode"]["conduction_loss"]), 5 * v(on["transistor"]["conduction_loss"]))
        self.assertGreater(v(on["diode"]["knee_part"]), 5 * v(on["diode"]["resistance_part"]))
        # The prediction of "Try it": at a duty cycle of 0.25 the transistor loses less and the diode more.
        short = lab.analyse(duty=0.25)["on_state"]
        self.assertLess(v(short["transistor"]["conduction_loss"]), v(on["transistor"]["conduction_loss"]))
        self.assertGreater(v(short["diode"]["conduction_loss"]), v(on["diode"]["conduction_loss"]))

    def test_the_lesson_leads_to_the_converter_of_the_later_lessons(self):
        d = lab.analyse()
        # The running example of the course: 24 V in, 12 V out at a duty cycle of 0.5, 4.8 ohms, so 2.5 A and 30 W.
        self.assertAlmostEqual(v(d["inputs"]["duty"]) * v(d["inputs"]["voltage"]) / v(d["inputs"]["resistance"]), v(d["inputs"]["current"]))
        self.assertLess(v(d["on_state"]["total"]), 0.05 * 30.0)

    def test_self_check_answers(self):
        fully_on = 48 / (12 + 0.02)
        answers = [f(0.8 + 0.02 * 10, 1, "V"), f((0.8 + 0.02 * 10) * 10, 0, "W"), f(1e3 * (12 - 0.65) / 100, 1, "mA"),
                   f(1e3 * (3 - 2.6 - 0.65) / 10, 0, "mA"), f(3 - 2.6, 1, "V"), f(10 * math.sqrt(0.3), 2, "A"), f(0.02 * 10 ** 2 * 0.3, 1, "W"),
                   f(48 / 2, 0, "V"), f(48 / 2 / 12, 0, "A"), f(48 ** 2 / (4 * 12), 0, "W"), f(fully_on, 2, "A"), f(0.02 * fully_on ** 2, 2, "W")]
        self.assertLess(3 - 2.6, 0.65)  # question 3: below the knee, so the diode is off
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"{language}: the answers do not hold {string!r}")

    def test_every_frame_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows = d["against_gate_voltage"]
        data = self.manifest("e1-load-line")
        steps = data["steps"]
        self.assertEqual((data["parameter"]["kind"], data["parameter"]["id"]), ("range", "gate-voltage"))
        self.assertTrue(7 <= len(steps) <= 10)
        self.assertEqual([step["number"] for step in steps], [float(f"{v(row['gate_voltage']):.6g}") for row in rows])
        # The default step is the worst point, and the steps run from below the threshold to fully on.
        self.assertEqual(steps[data["default"]]["number"], float(f"{v(d['worst_point']['gate_voltage']):.6g}"))
        self.assertLess(steps[0]["number"], v(d["inputs"]["threshold"]))
        self.assertEqual(steps[-1]["number"], v(d["inputs"]["gate_on"]))
        wanted = [[f(v(row["current"]), 2, "A"), f(v(row["voltage"]), 2, "V"), f(v(row["power"]), 1, "W")] for row in rows]
        gates = [f(v(row["gate_voltage"]), 2, "V") for row in rows]
        self.frames_show("e1-load-line", gates, [{"readouts": {"en": w, "zh-CN": w}, "drawn": [*w, g]} for w, g in zip(wanted, gates)])
        for step, numbers in zip(steps, wanted):
            for language in ("en", "zh-CN"):
                for number in numbers:
                    self.assertIn(number, step["alt"][language])
        # The read-outs say what the section says: little at both ends, most in the middle.
        powers = [v(row["power"]) for row in rows]
        self.assertEqual(max(powers), powers[data["default"]])
        self.assertLess(max(powers[0], powers[-1]), 0.05 * max(powers))

    def test_the_lesson_stands_between_the_storage_elements_and_the_switching_cell(self):
        lessons = {row["slug"]: row for row in catalogue.build()[catalogue.LESSONS_OUT]["lessons"]}
        row, zh = lessons[self.SLUG], lessons[self.SLUG + "-zh"]
        self.assertEqual((row["domain"], row["track"], row["level"]), ("foundations", "electronics", "beginner"))
        self.assertEqual(row["labs"], ["labs/foundations/diodes_and_transistors.py"])
        self.assertEqual(row["prerequisites"], ["dc-circuit-fundamentals", "capacitors-inductors-and-rc-rl-transients"])
        # `next` is the reading order; that the switching cell builds on this lesson is said by the cell's prerequisites.
        self.assertEqual(row["next"], ["measuring-voltage-current-and-time"])
        self.assertEqual(zh["next"], ["measuring-voltage-current-and-time-zh"])
        for suffix in ("", "-zh"):
            self.assertIn(self.SLUG + suffix, lessons["switching-cells-and-steady-state-balance" + suffix]["prerequisites"])
        for language, tail in (("en", ".md"), ("zh-CN", ".zh-CN.md")):
            for link in ("periodic-waveforms-average-rms-and-harmonics", "switching-cells-and-steady-state-balance", "the-ideal-switch-and-real-devices"):
                self.assertIn(link + tail, self.text(language=language))
        self.assertEqual(len(catalogue.IMAGE.findall(self.text())), 6)
        self.assertTrue((ROOT / figures.OUT).is_dir())


if __name__ == "__main__":
    unittest.main()
