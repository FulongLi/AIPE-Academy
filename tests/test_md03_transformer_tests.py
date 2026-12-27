"""The lesson "The power transformer: tests, losses and regulation": its numbers are the lab's and those of T1 of the
course network, the statements it makes about them hold, its answers are recomputed, and every frame of the
interactive figure shows what the lab computes. The common checks are inherited."""
import math
import unittest

import lesson_checks
from lesson_checks import LessonChecks, f, v

import drive_design as drive  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import md_transformer_tests as lab  # noqa: E402
import md03_transformer_tests  # noqa: E402

net = drive.network_design
OMEGA = "\u03a9"
MINUS = lesson_checks.MINUS
SCRIPT = "labs/machines-and-drives/md_transformer_tests.py"


def watts(value: float) -> str:
    """A power as the frames print it: whole where it is whole, otherwise with one decimal (62.5 W, never 62 W)."""
    value = round(value, 6) + 0.0
    return f(value, 0 if value == round(value) else 1, "W")


class TransformerTestsLossesAndRegulation(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "transformer-tests-losses-and-regulation", "curriculum/machines-and-drives/machine-fundamentals", "md.transformers"
    FIGURES = md03_transformer_tests
    GIVEN: list[str] = []
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 20
    INTERACTIVE = ("md03-load",)

    def quoted(self) -> list[str]:
        d = lab.analyse()
        t, pu, o, best, reg = d["transformer"], d["circuit"]["per_unit"], d["operation"], d["best_efficiency"], d["regulation"]
        open_, short = d["open_circuit_test"]["readings"], d["short_circuit_test"]["readings"]
        full = reg["at_full_load"]
        return [
            f(v(t["rating"]) / 1e3, 0, "kVA"), f(v(t["high_voltage"]) / 1e3, 0, "kV"), f(v(t["low_voltage"]), 0, "V"),
            f(100 * v(pu["resistance"]), 1, "%"), f(100 * v(pu["reactance"]), 2, "%"),
            f(v(open_["voltage"]), 0, "V"), f(100 * v(open_["current_share"]), 1, "%"), f(v(open_["power"]), 0, "W"),
            f(v(short["voltage"]), 0, "V"), f(v(short["power"]), 0, "W"),
            f(v(d["inputs"]["power_factor"]), 1), f(v(o["output"]) / 1e3, 0, "kW"), f(v(o["loss"]), 0, "W"), f(100 * v(o["efficiency"]), 1, "%"),
            f(100 * v(best["load"]), 0, "%"), f(100 * v(best["efficiency"]), 1, "%"),
            f(100 * v(reg["exact"]), 1, "%"), f(100 * v(reg["exact"]), 2, "%"), f(100 * v(reg["approximate"]), 2, "%"),
            f(100 * v(reg["drop_in_quadrature"]), 2, "%"), f(100 * v(full["unity"]), 2, "%"), f(100 * v(full["leading"]), 2, "%"),
            f(v(full["zero_at_power_factor"]), 2),
            f(v(t["phase_voltage_low_voltage"]), 0, "V"), f(v(t["ratio"]), 1),
            f(v(d["recovered"]["from_the_short_circuit_test"]["resistance"]), 1, OMEGA),
            f(1e3 * v(d["recovered"]["from_the_short_circuit_test"]["resistance_low_voltage_side"]), 1, "m" + OMEGA),
        ]

    def test_the_numbers_are_those_of_the_course_network_and_of_the_plan(self):
        d = lab.analyse()
        t, pu, o, best, reg = d["transformer"], d["circuit"]["per_unit"], d["operation"], d["best_efficiency"], d["regulation"]
        open_, short = d["open_circuit_test"]["readings"], d["short_circuit_test"]["readings"]
        # What the plan quotes: 200 W and 1.5 % current on open circuit, 4 % voltage and 1000 W on short circuit;
        # 98.7 % at full load and power factor 0.9, best at 45 % load, regulation 2.6 %.
        self.assertEqual((f(v(open_["power"]), 0), f(100 * v(open_["current_share"]), 1), f(100 * v(short["voltage_share"]), 0), f(v(short["power"]), 0),
                          f(100 * v(o["efficiency"]), 1), f(v(d["inputs"]["power_factor"]), 1), f(100 * v(best["load"]), 0),
                          f(100 * v(reg["exact"]), 1), f(100 * v(reg["approximate"]), 1)),
                         ("200", "1.5", "4", "1000", "98.7", "0.9", "45", "2.6", "2.6"))
        # ... and they are T1 of the course network, taken through the course drive.
        self.assertIs(lab.net, net)
        self.assertEqual((v(t["rating"]), v(t["high_voltage"]), v(t["low_voltage"]), t["vector_group"]),
                         (net.T1_RATING, net.V_BASE_HV, net.V_BASE_LV, net.T1_VECTOR_GROUP))
        self.assertEqual((v(pu["resistance"]), v(pu["no_load_current"])), (net.T1_RESISTANCE, net.T1_NO_LOAD_CURRENT))
        self.assertAlmostEqual(v(pu["impedance"]), net.T1_IMPEDANCE)
        self.assertAlmostEqual(v(open_["power"]), net.T1_NO_LOAD_LOSS)
        self.assertAlmostEqual(v(short["power"]), net.T1_RESISTANCE * net.T1_RATING)
        self.assertEqual(v(d["inputs"]["power_factor"]), net.LOAD_POWER_FACTOR)
        series = net.transformer_impedance() * net.T1_RATING / net.S_BASE
        self.assertAlmostEqual(v(pu["resistance"]), series.real)
        self.assertAlmostEqual(v(pu["reactance"]), series.imag)
        design = drive.design()["transformer"]
        self.assertEqual((v(design["rating"]), v(design["no_load_loss"])), (v(t["rating"]), v(open_["power"])))

    def test_the_tests_give_the_circuit_back(self):
        d = lab.analyse()
        c, found = d["circuit"], d["recovered"]
        open_, short = d["open_circuit_test"], d["short_circuit_test"]
        self.assertEqual((open_["winding"], short["winding"]), ("low-voltage", "high-voltage"))
        # The open-circuit test: rated voltage; the short-circuit test: rated current.
        self.assertEqual(v(open_["readings"]["voltage_share"]), 1.0)
        self.assertEqual(v(short["readings"]["current_share"]), 1.0)
        self.assertAlmostEqual(v(open_["readings"]["current"]), 0.015 * 100e3 / (math.sqrt(3) * 400.0))
        self.assertAlmostEqual(v(short["readings"]["current"]), 100e3 / (math.sqrt(3) * 11e3))
        # From three readings each, by the formulas of the lesson, recomputed here.
        V, I, P = (v(open_["readings"][k]) for k in ("voltage", "current", "power"))
        r_c = V ** 2 / P
        x_m = 1.0 / math.sqrt((math.sqrt(3) * I / V) ** 2 - 1.0 / r_c ** 2)
        self.assertAlmostEqual(r_c, v(c["low_voltage_side"]["core_loss_resistance"]))
        self.assertAlmostEqual(x_m, v(c["low_voltage_side"]["magnetising_reactance"]))
        self.assertAlmostEqual(v(found["from_the_open_circuit_test"]["core_loss_resistance"]), r_c)
        self.assertAlmostEqual(v(found["from_the_open_circuit_test"]["magnetising_reactance"]), x_m)
        V, I, P = (v(short["readings"][k]) for k in ("voltage", "current", "power"))
        r = P / (3.0 * I ** 2)
        x = math.sqrt((V / (math.sqrt(3) * I)) ** 2 - r ** 2)
        self.assertAlmostEqual(r, v(c["high_voltage_side"]["resistance"]))
        self.assertAlmostEqual(x, v(c["high_voltage_side"]["reactance"]))
        self.assertAlmostEqual(v(found["from_the_short_circuit_test"]["resistance_share"]), v(c["per_unit"]["resistance"]))
        self.assertAlmostEqual(v(found["from_the_short_circuit_test"]["reactance_share"]), v(c["per_unit"]["reactance"]))
        # "In per cent the circuit is the same on both windings": ohms over the base impedance of each side.
        for side, base in (("low_voltage_side", 400.0 ** 2 / 100e3), ("high_voltage_side", 11e3 ** 2 / 100e3)):
            for name in ("resistance", "reactance", "core_loss_resistance", "magnetising_reactance"):
                self.assertAlmostEqual(v(c[side][name]) / base, v(c["per_unit"][name]))
        # "In per cent the test reads the circuit directly."
        self.assertAlmostEqual(v(short["readings"]["voltage_share"]), v(c["per_unit"]["impedance"]))
        self.assertAlmostEqual(v(short["readings"]["power_share"]), v(c["per_unit"]["resistance"]))
        # Referring, with the numbers of the lesson: 12.1 Ohm on the 11 kV winding over the square of the ratio, 27.5,
        # is 16.0 mOhm on the 400 V winding, and both are 1.0 % of the base impedance of their side.
        t, short_found = d["transformer"], found["from_the_short_circuit_test"]
        self.assertEqual((f(v(short_found["resistance"]), 1), f(v(t["ratio"]), 1), f(1e3 * v(short_found["resistance_low_voltage_side"]), 1),
                          f(100 * v(short_found["resistance_share"]), 1)), ("12.1", "27.5", "16.0", "1.0"))
        self.assertAlmostEqual(v(short_found["resistance"]) / v(t["ratio"]) ** 2, v(short_found["resistance_low_voltage_side"]))
        self.assertAlmostEqual(v(short_found["resistance_low_voltage_side"]), v(c["low_voltage_side"]["resistance"]))
        self.assertAlmostEqual(v(short_found["resistance_low_voltage_side"]) / v(t["base_impedance_low_voltage"]), v(c["per_unit"]["resistance"]))
        self.assertAlmostEqual(v(short_found["resistance"]) / v(t["base_impedance_high_voltage"]), v(c["per_unit"]["resistance"]))
        # One phase of the star equivalent sees the line-to-line voltage over the square root of three.
        self.assertAlmostEqual(v(t["phase_voltage_low_voltage"]), 400.0 / math.sqrt(3))
        self.assertEqual(f(v(t["phase_voltage_low_voltage"]), 0), "231")
        # The figures print the ohms.
        self.assertEqual((f(1e3 * v(c["low_voltage_side"]["resistance"]), 1), f(1e3 * v(c["low_voltage_side"]["reactance"]), 1),
                          f(v(c["low_voltage_side"]["core_loss_resistance"]), 0), f(v(c["low_voltage_side"]["magnetising_reactance"]), 0),
                          f(v(c["high_voltage_side"]["resistance"]), 1), f(v(c["high_voltage_side"]["reactance"]), 1)),
                         ("16.0", "62.0", "800", "108", "12.1", "46.9"))

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        o, best, reg = d["operation"], d["best_efficiency"], d["regulation"]
        full = reg["at_full_load"]
        # Efficiency by the formula of the lesson; the losses add up; best where the two losses are equal.
        x, S, pf, p0, pk = 1.0, net.T1_RATING, net.LOAD_POWER_FACTOR, net.T1_NO_LOAD_LOSS, net.T1_RESISTANCE * net.T1_RATING
        self.assertAlmostEqual(v(o["efficiency"]), x * S * pf / (x * S * pf + p0 + x ** 2 * pk))
        self.assertAlmostEqual(v(o["loss"]), v(o["no_load_loss"]) + v(o["load_loss"]))
        self.assertAlmostEqual(v(best["load"]), math.sqrt(p0 / pk))
        self.assertAlmostEqual(v(best["loss"]), 2.0 * p0)
        rows = d["against_load"]
        self.assertEqual(max(rows, key=lambda r: v(r["efficiency"])), min(rows, key=lambda r: abs(v(r["load"]) - v(best["load"]))))
        self.assertGreater(v(best["efficiency"]), max(v(r["efficiency"]) for r in rows))
        # Adding the losses agrees with the circuit solved as a whole to the digit the lesson prints.
        self.assertEqual(f(100 * v(o["efficiency"]), 1), f(100 * v(o["efficiency_of_the_circuit"]), 1))
        # Regulation: the exact value and the approximation, recomputed; both print as 2.6 %.
        r, xs = net.T1_RESISTANCE, math.sqrt(net.T1_IMPEDANCE ** 2 - net.T1_RESISTANCE ** 2)
        sine = math.sqrt(1.0 - pf ** 2)
        self.assertAlmostEqual(v(reg["exact"]), abs(1.0 + complex(r, xs) * complex(pf, -sine)) - 1.0)
        self.assertAlmostEqual(v(reg["approximate"]), r * pf + xs * sine)
        self.assertAlmostEqual(v(reg["drop_in_phase"]), v(reg["approximate"]))
        self.assertLess(abs(v(reg["exact"]) - v(reg["with_the_core"])), 1e-4)
        # "The part across it turns the primary voltage and hardly lengthens it."
        self.assertGreater(v(reg["drop_in_quadrature"]), v(reg["drop_in_phase"]))
        self.assertLess(v(reg["exact"]) - v(reg["approximate"]), 0.001)
        self.assertGreater(v(reg["angle_of_the_primary_voltage"]), 1.0)
        # A leading load: zero at power factor 0.96 leading, negative at 0.9 leading; the largest is the impedance voltage.
        self.assertGreater(v(full["unity"]), 0.0)
        self.assertLess(v(full["leading"]), 0.0)
        self.assertLess(abs(lab.regulation(1.0, v(full["zero_at_power_factor"]), True)["exact"]), 1e-9)
        self.assertAlmostEqual(v(full["largest"]), net.T1_IMPEDANCE)
        by_angle = {v(row["angle"]): row for row in d["against_power_factor"]}
        self.assertTrue(all(v(row["exact"]) > 0.0 for angle, row in by_angle.items() if angle >= 0.0))
        self.assertTrue(all(v(row["exact"]) < 0.0 for angle, row in by_angle.items() if angle <= -20.0))
        # The figure of the power factor draws the exact curve alone and says how far the approximation lies from it:
        # 0.08 % of the rated voltage at most, half the square of the largest drop across the voltage.
        apart = max(abs(lab.regulation(1.0, math.cos(math.radians(a)), a < 0)["exact"] - lab.regulation(1.0, math.cos(math.radians(a)), a < 0)["approximate"])
                    for a in range(-90, 91))
        self.assertAlmostEqual(v(full["largest_error_of_the_approximation"]), apart)
        self.assertEqual(f(100 * apart, 2), "0.08")
        self.assertLess(abs(apart - 0.5 * net.T1_IMPEDANCE ** 2), 1e-6)
        self.assertTrue(all(abs(v(row["exact"]) - v(row["approximate"])) <= apart + 1e-12 for row in by_angle.values()))
        leading = lab.analyse(leading=True)["regulation"]
        self.assertAlmostEqual(v(leading["exact"]), v(full["leading"]))
        # What "Try it" asks to predict: at half load the load loss falls to a quarter, the no-load loss stays, the efficiency rises.
        half = lab.analyse(load=0.5)["operation"]
        self.assertAlmostEqual(v(half["load_loss"]), 0.25 * v(o["load_loss"]))
        self.assertEqual(v(half["no_load_loss"]), v(o["no_load_loss"]))
        self.assertGreater(v(half["efficiency"]), v(o["efficiency"]))

    def test_the_lab_runs_and_refuses(self):
        result = lesson_checks.lab_runs_and_refuses(self, SCRIPT, ["--load", "2"])
        self.assertEqual(result["inputs"]["load"]["value"], 1.0)
        for bad in (["--power-factor", "0"], ["--power-factor", "1.2"], ["--load", "-0.1"]):
            self.assertEqual(lesson_checks.run_cli(SCRIPT, *bad).returncode, 2, bad)
        source = (lesson_checks.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIn("\nimport drive_design\n", source)
        for name in ("T1_RATING", "T1_IMPEDANCE", "T1_RESISTANCE", "T1_NO_LOAD_LOSS", "T1_NO_LOAD_CURRENT"):
            self.assertNotRegex(source, rf"(?m)^{name}\s*=", "the lab restates a parameter of the design")

    def test_self_check_answers(self):
        rating, share, pk, p0, pf = 500e3, 0.05, 5000.0, 800.0, 0.8
        r = pk / rating
        x = math.sqrt(share ** 2 - r ** 2)
        sine = math.sqrt(1.0 - pf ** 2)
        answers = [f(100 * r, 0, "%"), f(100 * x, 2, "%"), f(100 * math.sqrt(p0 / pk), 0, "%"),
                   f(rating * pf / 1e3, 0, "kW"), f((p0 + pk) / 1e3, 1, "kW"), f(100 * rating * pf / (rating * pf + p0 + pk), 2, "%"),
                   f(sine, 1), f(100 * (r * pf + x * sine), 2, "%"), f(100 * (r * pf - x * sine), 2, "%"),
                   f(400.0 ** 2 / rating, 2, OMEGA), f(1e3 * share * 400.0 ** 2 / rating, 0, "m" + OMEGA),
                   f(10e3 ** 2 / rating, 0, OMEGA), f(share * 10e3 ** 2 / rating, 0, OMEGA)]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("representative and assumed", "describe no product", "No AIPE tool is needed for this lesson.",
                                          "one phase of the star equivalent", "line to line", "V_k", "I_r", "V_r")),
                                  ("zh-CN", ("假设值", "不对应任何产品", "空载试验", "短路试验", "电压调整率", "星形等效的一相", "线电压",
                                             "一次电压", "二次电压", "部分抵消", "负载功率因数角", "电流超前（容性）", "V_k", "I_r", "V_r"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
        for word in ("原边", "副边", "负载角度", "相抵"):
            self.assertNotIn(word, self.text(language="zh-CN"))
        self.assertTrue(any("assumed" in line for line in lab.analyse()["assumptions"]))

    def test_every_frame_of_the_load_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows = d["against_load"]
        data = self.manifest("md03-load")
        self.assertEqual(len(rows), 11)
        self.assertEqual([v(r["load"]) for r in rows], list(lab.LOADS))
        self.assertEqual((lab.LOADS[0], lab.LOADS[-1]), (0.0, 1.25))
        self.assertEqual([step["number"] for step in data["steps"]], [100.0 * v(r["load"]) for r in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], 100.0 * v(d["inputs"]["load"]))
        # With no load nothing is delivered: the efficiency is zero and the loss is the no-load loss alone.
        self.assertEqual((v(rows[0]["efficiency"]), v(rows[0]["load_loss"]), v(rows[0]["loss"])), (0.0, 0.0, net.T1_NO_LOAD_LOSS))
        # The note under the plot: the efficiency enters the axis, whose lower end is 97 %, at about 7 % of the rating.
        axis = d["efficiency_axis"]
        enters = v(axis["load_at_the_floor"])
        self.assertEqual((md03_transformer_tests.FLOOR, v(axis["floor"])), (97.0, lab.AXIS_FLOOR))
        self.assertAlmostEqual(lab.efficiency(enters, net.LOAD_POWER_FACTOR)["efficiency"], lab.AXIS_FLOOR)
        self.assertLess(enters, v(d["best_efficiency"]["load"]))
        self.assertEqual((f(100 * enters, 0), f(100 * enters, 1)), ("7", "7.4"))
        below = [row for row in rows if v(row["efficiency"]) < lab.AXIS_FLOOR]
        self.assertEqual(below, rows[:1], "only the frame of no load lies under the axis")
        self.assertTrue(all(v(row["load"]) > enters for row in rows[1:]))
        notes = {"en": f"Below about {f(100 * enters, 0, '%')} of the rating", "zh-CN": f"负载低于额定值的约 {f(100 * enters, 0, '%')} 时"}
        off_scale = {"en": f"{f(0.0, 1, '%')}: below this axis", "zh-CN": f"{f(0.0, 1, '%')}：在此轴以下"}
        # The losses are printed whole or with one decimal: a student who computes 62.5 W finds 62.5 W.
        self.assertEqual([watts(v(row["load_loss"])) for row in rows],
                         ["0 W", "15.6 W", "62.5 W", "140.6 W", "250 W", "390.6 W", "562.5 W", "765.6 W", "1000 W", "1265.6 W", "1562.5 W"])
        for row in rows:
            self.assertLess(abs(float(watts(v(row["load_loss"])).split()[0]) - v(row["load_loss"])), 0.05)
        values, wanted = [], []
        for row in rows:
            values.append(f"{100.0 * v(row['load']):g} %")
            readouts = [f(100 * v(row["efficiency"]), 1, "%"), watts(v(row["load_loss"])), watts(v(row["loss"]))]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts},
                           "drawn": readouts + [values[-1], watts(v(row["no_load_loss"])), f(100 * v(d["best_efficiency"]["load"]), 0, "%")]})
        self.frames_show("md03-load", values, wanted)
        for step, row in zip(data["steps"], rows):
            for file, content in self.frame_texts("md03-load", step).items():
                language = "zh-CN" if ".zh-CN" in file else "en"
                self.assertIn(notes[language], content, file)
                # Only a value that lies under the axis is marked as such, and then no dot stands for it.
                self.assertEqual(off_scale[language] in content, row in below, file)

    def test_the_figures_say_how_to_read_them(self):
        d = lab.analyse()
        t, reg = d["transformer"], d["regulation"]
        shown = {relative.rsplit("/", 1)[-1]: lesson_checks.checks.visible_text(content) for relative, content in self.outputs().items() if relative.endswith(".svg")}

        def files(stem):
            found = {name: shown[name] for name in (f"{stem}{language}{edition}.svg" for language in ("", ".zh-CN") for edition in ("", ".narrow"))}
            self.assertEqual(len(found), 4, stem)
            return found

        phase = f(v(t["phase_voltage_low_voltage"]), 0, "V")
        for name, content in files("md03-circuit").items():
            self.assertIn(f"= {phase}", content, name)
            self.assertIn("星形等效的一相" if ".zh-CN" in name else "One phase of the star equivalent", content, name)
        # The phasor diagram shows the approximation and names the exact value beside it.
        self.assertNotEqual(f(100 * v(reg["exact"]), 2), f(100 * v(reg["approximate"]), 2))
        for name, content in files("md03-phasors").items():
            for string in (f(100 * v(reg["approximate"]), 2, "%"), f(100 * v(reg["exact"]), 2, "%")):
                self.assertIn(string, content, name)
            self.assertIn("近似等于" if ".zh-CN" in name else "is nearly", content, name)
        for name, content in files("md03-power-factor").items():
            self.assertIn(f(100 * v(reg["at_full_load"]["largest_error_of_the_approximation"]), 2, "%"), content, name)
        for name, content in files("md03-short").items():
            for string in ("12.1 " + OMEGA, "27.5", "16.0 m" + OMEGA):
                self.assertIn(string, content, name)
        for name, content in shown.items():
            for word in ("原边", "副边", "负载角度"):
                self.assertNotIn(word, content, name)


if __name__ == "__main__":
    unittest.main()
