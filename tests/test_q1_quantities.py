"""The lesson on quantities, units and estimation: beside the checks every picture-first lesson inherits, the statements
the lesson makes about its numbers, its self-check answers, its links, and the numbers of every frame of its
interactive figure."""
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lesson_checks import ROOT, LessonChecks, catalogue, f, v  # noqa: E402

import quantities_estimation as lab  # noqa: E402
import q1_quantities as figures  # noqa: E402

MU = "\u03bc"
SLUG = "quantities-units-and-estimation"
LOSSES = "curriculum/power-electronics/losses-and-thermal/loss-breakdown-and-efficiency-curves.md"


def drawn(name: str) -> str:
    return re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / name).read_text(encoding="utf-8")).replace("\u200b", "")


class Quantities(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/foundations/mathematics", "f.quantities"
    FIGURES = figures
    GIVEN: list[str] = []
    INTERACTIVE = ("q1-efficiency",)

    def quoted(self) -> list[str]:
        """What the lab computes now, formatted as the lesson prints it."""
        d = lab.analyse()
        i, b, c, inv, battery = d["inputs"], d["built_from_units"], d["converter"], d["inverter"], d["battery"]
        checks = {row["units_put_in"]: row for row in d["unit_checks"]}
        energy_slip, period_slip = d["prefixes"]["slips"]
        rc = d["tolerance"][0]
        inductor, _, _, time = d["estimates"]["results"]
        ninety = next(row for row in d["against_efficiency"] if abs(v(row["efficiency"]) - 0.9) < 1e-9)
        units = d["energy_units"]
        return [
            f(v(i["input_voltage"]), 0, "V"), f(v(i["output_voltage"]), 0, "V"), f(v(b["current"]), 1, "A"),
            f(v(i["inverter_power"]) / 1e3, 0, "kW"), f(v(b["power"]), 0, "W"), f(1e6 * v(b["period"]), 0, MU + "s"),
            f(1e6 * v(b["energy_to_the_load_in_one_period"]), 0, MU + "J"),
            f(1e6 * v(i["inductance"]), 0, MU + "H"), f(1e6 * v(i["capacitance"]), 0, MU + "F"), f(v(i["frequency"]) / 1e3, 0, "kHz"),
            f(v(energy_slip["wrong"]), 1, "J"), f(1e3 * v(energy_slip["right"]), 1, "mJ"), f(1e9 * v(period_slip["wrong"]), 0, "ns"),
            f(v(energy_slip["wrong_over_right"]), 0),
            f(1e6 * v(checks["Ohm*F"]["value"]), 0, MU + "s"), f(v(i["load_resistance"]), 1, "Ω"), f(1e6 * v(checks["H/Ohm"]["value"]), 2, MU + "s"),
            f(100 * v(i["resistor_tolerance"]), 0, "%"), f(100 * v(i["storage_tolerance"]), 0, "%"),
            f(1e6 * v(rc["lowest"]), 0, MU + "s"), f(1e6 * v(rc["highest"]), 0, MU + "s"),
            f(100 * v(c["efficiency"]), 0, "%"), f(v(c["input_power"]), 2, "W"), f(v(c["input_current"]), 2, "A"), f(v(c["loss"]), 2, "W"),
            f(v(d["rounding"]["input_power_rounded_to_two_digits"]), 0, "W"), f(100 * v(d["rounding"]["error_of_that_loss"]), 0, "%"),
            f(1e6 * v(inductor["inputs_rounded_to_one_digit"]["inductance"]), 0, MU + "H"), f(1e6 * v(inductor["estimate"]), 0, MU + "J"),
            f(1e6 * v(inductor["exact"]), 0, MU + "J"), f(v(inductor["estimate_over_exact"]), 2), f(v(d["estimates"]["band"]), 0),
            f(100 * v(inv["efficiency"]), 0, "%"), f(v(units["joules_in_a_watt_hour"]), 0, "J"),
            f(v(units["joules_in_a_kilowatt_hour"]) / v(units["joules_in_a_watt_hour"]), 0),
            f(v(inv["input_power"]) / 1e3, 2, "kW"), f(v(inv["loss"]), 0, "W"), f(v(inv["heat_in_one_hour_in_kilowatt_hours"]), 2, "kWh"),
            f(100 * v(ninety["efficiency"]), 0, "%"), f(v(ninety["loss"]), 0, "W"),
            f(v(battery["capacity"]), 0, "Ah"), f(v(c["efficiency"]), 2),
            f(v(time["inputs_rounded_to_one_digit"]["voltage"]), 0, "V"), f(v(time["inputs_rounded_to_one_digit"]["energy"]), 0, "Wh"),
            f(v(time["estimate"]), 1, "h"), f(v(battery["energy_in_watt_hours"]), 0, "Wh"), f(v(battery["energy"]) / 1e3, 0, "kJ"),
            f(v(battery["running_time_in_hours"]), 2, "h"), f(v(time["estimate_over_exact"]), 2),
            # the captions of Figures 1 and 2, and the factors of the tolerances
            f(1e3 * v(b["charge_of_the_capacitor"]), 1, "mC"), f(v(b["current_ripple"]), 1, "A"),
            f(1 - v(i["resistor_tolerance"]), 1), f(1 - v(i["storage_tolerance"]), 1),
            f(1 + v(i["resistor_tolerance"]), 1), f(1 + v(i["storage_tolerance"]), 1),
        ]

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        # Every estimate lies within the band, far from the factor a prefix slip costs.
        band = v(d["estimates"]["band"])
        for row in d["estimates"]["results"]:
            self.assertTrue(1 / band <= v(row["estimate_over_exact"]) <= band, row["name"])
        self.assertAlmostEqual(v(d["estimates"]["results"][0]["inputs_rounded_to_one_digit"]["current"]), 3.0)
        self.assertGreater(v(d["prefixes"]["slips"][0]["wrong_over_right"]), 100 * band)
        # RC and L/R are times; R/L is not.
        checks = {row["units_put_in"]: row for row in d["unit_checks"]}
        self.assertEqual((checks["Ohm*F"]["comes_out_in"], checks["H/Ohm"]["comes_out_in"], checks["Ohm/H"]["base_units"]), ("s", "s", "s^-1"))
        # Even the first digit of the time constant is uncertain (3 to 6), and the factors of the tolerances multiply.
        rc = d["tolerance"][0]
        self.assertNotEqual(f"{1e6 * v(rc['lowest']):.0f}"[0], f"{1e6 * v(rc['highest']):.0f}"[0])
        r_tol, s_tol = v(d["inputs"]["resistor_tolerance"]), v(d["inputs"]["storage_tolerance"])
        self.assertAlmostEqual(v(rc["lowest_relative"]), (1 - r_tol) * (1 - s_tol))
        self.assertAlmostEqual(v(rc["highest_relative"]), (1 + r_tol) * (1 + s_tol))
        # What the caption of Figure 2 says of its numbers.
        b = d["built_from_units"]
        self.assertAlmostEqual(v(b["charge_of_the_capacitor"]), v(d["inputs"]["capacitance"]) * v(d["inputs"]["output_voltage"]))
        self.assertAlmostEqual(v(b["voltage_across_the_inductor_while_on"]) * v(b["on_time"]) / v(b["current_ripple"]), v(d["inputs"]["inductance"]))
        self.assertAlmostEqual(v(b["period"]) * v(d["inputs"]["frequency"]), 1.0)
        self.assertEqual(rc["digits_at_most"], 2)
        # Rounding the input power first makes the loss larger; 2 W is that loss.
        self.assertEqual(f(v(d["rounding"]["loss_from_the_rounded_input_power"]), 0, "W"), "2 W")
        self.assertGreater(v(d["rounding"]["error_of_that_loss"]), 0.25)
        # Input power is output power plus loss, and the heat of an hour in kWh is the loss in kW.
        for row in [d["converter"], d["inverter"], *d["against_efficiency"]]:
            self.assertAlmostEqual(v(row["input_power"]), v(row["output_power"]) + v(row["loss"]))
            self.assertAlmostEqual(v(row["heat_in_one_hour_in_kilowatt_hours"]), v(row["loss"]) / 1e3)
        # At 90 % the inverter loses more than five times what it loses at 98 %.
        ninety = next(row for row in d["against_efficiency"] if abs(v(row["efficiency"]) - 0.9) < 1e-9)
        self.assertGreater(v(ninety["loss"]), 5 * v(d["inverter"]["loss"]))
        # The key picture: the quantities named in its caption, and ten powers of ten.
        self.assertAlmostEqual(v(d["scale"]["decades_spanned"]), 10.0)
        # The energy of the battery in joules is its watt-hours times the joules of a watt-hour.
        self.assertAlmostEqual(v(d["battery"]["energy"]), v(d["battery"]["energy_in_watt_hours"]) * v(d["energy_units"]["joules_in_a_watt_hour"]))

    def test_self_check_answers(self):
        product = 4.7e-9 * 2.2e6
        low, high = 12 * 0.95 / (4.8 * 1.1), 12 * 1.05 / (4.8 * 0.9)
        rough, exact = 50 * 8, 45 * 7.5
        p_in = 10e3 / 0.97
        answers = [f(1e3 * product, 2), f(1e3 * product, 2, "ms"), f(12 * 0.95, 1, "V"), f(4.8 * 1.1, 2, "Ω"), f(low, 2, "A"),
                   f(12 * 1.05, 1, "V"), f(4.8 * 0.9, 2, "Ω"), f(high, 2, "A"), f(rough, 0, "Wh"), f(rough / 1e3, 1, "kWh"),
                   f(exact, 1, "Wh"), f(exact / 1e3, 2, "kWh"), f(exact * 3600 / 1e6, 3, "MJ"), f(rough / exact, 2),
                   f(p_in / 1e3, 2, "kW"), f(p_in - 10e3, 0, "W"), f((p_in - 10e3) * 8 / 1e3, 2, "kWh")]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"{language}: the answers do not hold {string!r}")
        # The lab agrees: the units of the two wrong and right formulas of answer 2, and the inverter of answer 5.
        self.assertEqual(lab.name_of(lab.dimension("F*V")), "C")
        self.assertEqual(lab.name_of(lab.dimension("F*V^2")), "J")
        self.assertEqual(lab.name_of(lab.dimension("Ohm*F")), "s")
        row = lab.analyse(inverter_efficiency=0.97)["inverter"]
        self.assertEqual([f(v(row["input_power"]) / 1e3, 2, "kW"), f(v(row["loss"]), 0, "W")], answers[14:16])
        self.assertEqual(f(8 * v(row["heat_in_one_hour_in_kilowatt_hours"]), 2, "kWh"), answers[16])
        self.assertEqual(lab.round_digits(45, 1), 50)
        self.assertEqual(lab.round_digits(7.5, 1), 8)
        # The question of 'Try it': at 0.9 the loss is more than twice the loss at 0.95.
        self.assertGreater(v(lab.analyse(efficiency=0.9)["converter"]["loss"]), 2 * v(lab.analyse()["converter"]["loss"]))

    def test_the_figures_show_what_the_lab_computes(self):
        d = lab.analyse()
        for suffix in (".svg", ".narrow.svg", ".zh-CN.svg", ".zh-CN.narrow.svg"):
            scale = drawn("q1-scale" + suffix)
            for string in ("10 μs", "100 μF", "150 μH", "2.5 A", "4.8 Ω", "12 V", "24 V", "30 W", "100 kHz", "50 Hz", "400 V", "800 V", "10 kW"):
                self.assertIn(string, scale, suffix)
            units = drawn("q1-units" + suffix)
            for string in ("12 V × 2.5 A = 30 W", "12 V / 2.5 A = 4.8 Ω", "30 W × 10 μs = 300 μJ", "2.5 A × 10 μs = 25 μC",
                           "1.2 mC / 12 V = 100 μF", "12 V × 5 μs / 0.4 A = 150 μH"):
                self.assertIn(string, units, suffix)
            prefixes = drawn("q1-prefixes" + suffix)
            for string in ("7.2 mJ", "7.2 J", "10 ns", "10 μs", "1000"):
                self.assertIn(string, prefixes, suffix)
            check = drawn("q1-check" + suffix)
            for string in ("480 μs", "31.25 μs", "1/s"):
                self.assertIn(string, check, suffix)
            tolerance = drawn("q1-tolerance" + suffix)
            for row, digits in zip(d["tolerance"], (0, 1, 2)):
                for key in ("lowest", "nominal", "highest"):
                    self.assertIn(figures.qpre(row[key], digits), tolerance, suffix)
            estimate = drawn("q1-estimate" + suffix)
            for row in d["estimates"]["results"]:
                self.assertIn(f"= {v(row['estimate_over_exact']):.2f}", estimate, suffix)
            for string in ("900 μJ / 469 μJ", "5 mJ / 7.2 mJ", "30 μC / 25 μC", "6.7 h / 7.6 h"):
                self.assertIn(string, estimate, suffix)
        # The numbers of the unit rows are the lab's.
        b = d["built_from_units"]
        self.assertEqual([f(1e6 * v(b["charge_in_one_period"]), 0, MU + "C"), f(1e3 * v(b["charge_of_the_capacitor"]), 1, "mC"),
                          f(1e6 * v(b["on_time"]), 0, MU + "s"), f(v(b["current_ripple"]), 1, "A")], ["25 μC", "1.2 mC", "5 μs", "0.4 A"])

    def test_every_frame_shows_what_the_lab_computes(self):
        rows = lab.analyse()["against_efficiency"]
        data = self.manifest("q1-efficiency")
        self.assertTrue(6 <= len(data["steps"]) <= 9)
        self.assertEqual((data["parameter"]["kind"], data["parameter"]["id"]), ("range", "efficiency"))
        self.assertEqual([step["number"] for step in data["steps"]], [round(100 * v(row["efficiency"]), 6) for row in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], 98.0)
        self.assertEqual((data["steps"][0]["number"], data["steps"][-1]["number"]), (80.0, 99.0))
        expected, values = [], []
        for row in rows:
            percent = f(100 * v(row["efficiency"]), 0, "%")
            readouts = [f(v(row["input_power"]) / 1e3, 2, "kW"), f(v(row["loss"]), 0, "W"), f(v(row["heat_in_one_hour_in_kilowatt_hours"]), 2, "kWh")]
            values.append(percent)
            expected.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": [percent, *readouts]})
        self.frames_show("q1-efficiency", values, expected)
        for step, row in zip(data["steps"], rows):
            self.assertEqual([r["label"]["en"] for r in step["readouts"]], ["Input power", "Loss", "Heat in one hour"])
            self.assertEqual([r["label"]["zh-CN"] for r in step["readouts"]], ["输入功率", "损耗", "一小时的热量"])
            for language in ("en", "zh-CN"):
                self.assertIn(f(v(row["loss"]), 0, "W"), step["alt"][language])
            # Chinese texts of the manifest carry no English word, only units.
            for text in [step["alt"]["zh-CN"], step["value"]["zh-CN"], *[r["label"]["zh-CN"] for r in step["readouts"]]]:
                self.assertEqual([w for w in re.findall(r"[A-Za-z]{3,}", text) if w not in ("kWh",)], [], text)
        # The bar of the loss is as long as the lab's loss: the frames differ in it.
        widths = set()
        for step, row in zip(data["steps"], rows):
            content = (ROOT / figures.OUT / f"{step['frame']}.svg").read_text(encoding="utf-8")
            bars = [float(w) for w in re.findall(r'<rect x="[^"]+" y="[^"]+" width="([^"]+)" height="[^"]+" rx="0" class="s2f"', content)]
            self.assertEqual(len(bars), 2, step["frame"])
            self.assertAlmostEqual(bars[1] / 412.0, v(row["loss"]) / 2500.0, places=3)
            self.assertAlmostEqual(bars[0] / 412.0, v(row["loss"]) / 12500.0, places=3)
            widths.add(bars[1])
        self.assertEqual(len(widths), len(rows))

    def test_the_lesson_stands_where_the_map_puts_it(self):
        lessons = {row["slug"]: row for row in catalogue.build()[catalogue.LESSONS_OUT]["lessons"]}
        for suffix in ("", "-zh"):
            row = lessons[SLUG + suffix]
            self.assertEqual((row["level"], row["track"], row["estimated_time"]), ("beginner", "mathematics", 40))
            self.assertEqual(row["labs"], ["labs/foundations/quantities_estimation.py"])
            self.assertEqual(row["prerequisites"], [])
            self.assertEqual(row["next"], ["dc-circuit-fundamentals" + suffix])
            self.assertEqual(row["academic_references"], [])

    def test_links_and_what_the_lesson_says_of_other_lessons(self):
        losses = (ROOT / LOSSES).read_text(encoding="utf-8")
        # What this lesson says the loss lesson does is what that lesson says of itself.
        self.assertIn("This lesson adds up every loss, sorts the sum by how it follows the load, and reads the efficiency curve from that.", losses)
        self.assertIn("10 kW inverter", losses)
        for language, tool in (("en", "No AIPE tool is needed for this lesson."), ("zh-CN", "本课不需要任何 AIPE 工具。")):
            body = self.text(language=language)
            self.assertIn(tool, body)
            for target in re.findall(r"\]\((\.\./[^)#\s]+)\)", body):
                self.assertTrue((ROOT / self.FOLDER / target).resolve().is_file(), target)
            self.assertIn("../../../docs/curriculum-guide.md", body)
            self.assertIn("../../../labs/buck_open.py", body)
            self.assertIn("loss-breakdown-and-efficiency-curves" + (".md" if language == "en" else ".zh-CN.md"), body)
            # The footer follows the map: no lesson before this one, the DC circuits after it, in the reader's language.
            self.assertIn("../circuits/dc-circuit-fundamentals" + (".md" if language == "en" else ".zh-CN.md"), body.splitlines()[-1])
            self.assertNotIn("Previous" if language == "en" else "上一课", body.splitlines()[-1])
            self.assertNotIn("ocw.mit.edu", body)
        # The lab contract of the guide asks for a value and a unit in SI units.
        guide = (ROOT / "docs/curriculum-guide.md").read_text(encoding="utf-8")
        self.assertIn("## 4. The lab contract", guide)
        self.assertIn('{"value": x, "unit": "A"}', guide)


if __name__ == "__main__":
    unittest.main()
