"""Tests of the lesson "Input filter design and its interaction with the control loop": the checks every
picture-first lesson of the course inherits, the statements the lesson makes about its numbers, the numbers of every
frame of its interactive figure, the answers of its questions, and the agreement with the other labs of the running
design."""
import cmath
import math
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import lesson_checks as course  # noqa: E402
from lesson_checks import ROOT, f  # noqa: E402

import control_core as cc  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import control_input_filter as lab  # noqa: E402
import figure_tools as kit  # noqa: E402
import k3_input_filter as figures  # noqa: E402
import switching_cell  # noqa: E402

MINUS, MU, OMEGA, DEGREE = "\u2212", "\u03bc", "\u03a9", "\u00b0"
RESULT = lab.analyse()


def v(quantity: dict) -> float:
    return quantity["value"]


def deg(value: float) -> str:
    return f(value, 1) + DEGREE


def ohm(value: float) -> str:
    """Two decimals below 10 Ohm, one from there on, as the figures print an impedance."""
    return f(value, 2 if abs(value) < 10.0 else 1, OMEGA)


def khz(value: float) -> str:
    return f(value / 1e3, 2, "kHz")


def case(name: str) -> dict:
    return next(row for row in RESULT["loop_gain"]["cases"] if row["case"] == name)


def damping_row(resistance: float) -> dict:
    return next(row for row in RESULT["against_damping"] if v(row["damping_resistance"]) == resistance)


def converter_at(frequency: float) -> dict:
    return next(row for row in RESULT["converter"]["at"] if abs(v(row["frequency"]) - frequency) < 1e-6)


def measured_at(frequency: float) -> dict:
    return next(row for row in RESULT["input_impedance_check"]["at"] if v(row["frequency"]) == frequency)


class InputFilterLesson(course.LessonChecks, unittest.TestCase):
    SLUG = "input-filter-design-and-loop-interaction"
    FOLDER = "curriculum/power-electronics/modelling-and-control"
    MODULE = "pe.control"
    FIGURES = figures
    INTERACTIVE = ("k3-impedances",)
    # The crossover of the loop, the assumed filter and damping values, the two ends of the damping axis that the
    # lesson names, the test sine and the two frequencies at which it is read, and the load current before the step.
    GIVEN = ["10", "47", "22", "0.01", "100", "0.8", "0.1", "300", "0.5", "500", "20", "2.5"]

    def quoted(self) -> list[str]:
        port, filt, step = RESULT["input_port"], RESULT["filter"], RESULT["load_step"]
        bare, damped, none = case("filter without damping"), case("filter with damping"), case("no filter")
        return [
            f(v(port["input_current"]), 2, "A"),
            f(v(port["current_one_volt_higher"]), 2, "A"),
            ohm(v(port["negative_resistance"])),
            khz(v(filt["corner"])),
            ohm(v(filt["characteristic_resistance"])),
            khz(v(RESULT["loop_gain"]["unstable_root"]["frequency"])),
            f(1e3 * v(RESULT["loop_gain"]["unstable_root"]["time_to_double"]), 2, "ms"),
            ohm(v(measured_at(500.0)["switched"]["magnitude"])),
            deg(v(measured_at(500.0)["switched"]["phase"])),
            ohm(v(converter_at(1e4)["closed_loop"]["magnitude"])),
            deg(v(converter_at(1e4)["closed_loop"]["phase"])),
            ohm(v(measured_at(2e4)["switched"]["magnitude"])),
            ohm(v(measured_at(2e4)["formula"]["magnitude"])),
            ohm(v(filt["without_damping"]["peak"])),
            ohm(v(filt["without_damping"]["constant_duty_there"])),
            f(abs(v(bare["largest_change_of_loop_gain"]["change"])), 1, "dB"),
            ohm(v(filt["with_damping"]["peak"])),
            khz(v(filt["with_damping"]["peak_frequency"])),
            ohm(v(damping_row(0.1)["peak"])),
            ohm(v(damping_row(300.0)["peak"])),
            f(abs(v(damped["largest_change_of_loop_gain"]["change"])), 1, "dB"),
            khz(v(damped["largest_change_of_loop_gain"]["frequency"])),
            ohm(v(RESULT["converter"]["constant_duty_minimum"]["impedance"])),
            deg(v(damped["phase_margin"])),
            deg(v(none["phase_margin"])),
            khz(v(step["growth"]["root_frequency"])),
            f(1e3 * v(step["growth"]["time_to_double"]), 2, "ms"),
            f(1e3 * v(step["with_damping"]["switched"]["dip"]), 1, "mV"),
            f(1e3 * v(step["with_damping"]["averaged"]["dip"]), 1, "mV"),
            f(1e6 * v(step["with_damping"]["switched"]["recovery"]), 0, MU + "s"),
            f(1e3 * v(step["no_filter"]["switched"]["dip"]), 1, "mV"),
        ]

    # ---- the strings the lesson prints
    def test_every_quoted_value_stands_in_both_editions(self):
        for language in ("en", "zh-CN"):
            text = self.text(language=language)
            for string in self.quoted():
                self.assertIn(string, text, f"{language}: {string}")

    def test_the_values_of_the_brief(self):
        quoted = self.quoted()
        for string in (MINUS + "19.2 " + OMEGA, "66.2" + DEGREE, "60.5 mV", "450 " + MU + "s", "1.25 A"):
            self.assertIn(string, quoted)
        self.assertEqual(f(cc.Plant().resonance / 1e3, 2), "1.29")

    # ---- what the lesson says about its numbers
    def test_the_givens_are_the_inputs_of_the_lab(self):
        inputs = RESULT["inputs"]
        self.assertEqual((v(inputs["filter_inductance"]), v(inputs["filter_capacitance"]), v(inputs["filter_esr"])), (47e-6, 22e-6, 0.01))
        self.assertEqual((v(inputs["damping_capacitance"]), v(inputs["damping_resistance"]), v(inputs["crossover"])), (100e-6, 0.8, 10e3))
        self.assertEqual((lab.DAMPING_STEPS[0], lab.DAMPING_STEPS[-1]), (0.1, 300.0))
        self.assertEqual(v(RESULT["input_impedance_check"]["amplitude"]), 0.5)
        self.assertEqual((v(RESULT["load_step"]["current_before"]), v(RESULT["load_step"]["current_after"]), v(RESULT["load_step"]["band"])), (2.5, 3.0, 5e-3))
        self.assertEqual(lab.COMPENSATOR.kind, "type 3")

    def test_the_corner_formula_of_the_key_picture(self):
        self.assertAlmostEqual(v(RESULT["filter"]["corner"]), 1.0 / (2.0 * math.pi * math.sqrt(47e-6 * 22e-6)), places=6)
        self.assertAlmostEqual(v(RESULT["filter"]["without_damping"]["peak_frequency"]), v(RESULT["filter"]["corner"]), delta=1.0)
        # The output impedance is the inductor in parallel with the capacitor (and its series resistance).
        s = 2j * math.pi * 3e3
        self.assertAlmostEqual(abs(lab.BARE.output_impedance(s) - 1.0 / (1.0 / (s * 47e-6) + 1.0 / (0.01 + 1.0 / (s * 22e-6)))), 0.0, places=12)

    def test_constant_power_is_a_negative_resistance(self):
        port = RESULT["input_port"]
        plant = cc.Plant()
        power = v(port["power"])
        self.assertAlmostEqual(v(port["input_current"]), power / plant.v_in, places=12)
        self.assertAlmostEqual(v(port["current_one_volt_higher"]), power / (plant.v_in + 1.0), places=12)   # one volt more
        self.assertLess(v(port["current_one_volt_higher"]), v(port["input_current"]))
        self.assertAlmostEqual(v(port["negative_resistance"]), -plant.v_in ** 2 / power, places=12)
        self.assertAlmostEqual(v(port["negative_resistance"]), -plant.load / plant.duty ** 2, places=12)
        self.assertAlmostEqual(1.0 / v(port["slope"]), v(port["negative_resistance"]), places=5)

    def test_the_loop_decides_up_to_which_frequency(self):
        z_n = v(RESULT["converter"]["output_held"])
        low, cross, high = measured_at(500.0), converter_at(1e4), measured_at(2e4)
        # At 500 Hz the loop gain is large and the switched circuit shows the negative resistance.
        self.assertGreater(abs(lab.loop_gain(2j * math.pi * 500.0)), 20.0)
        self.assertAlmostEqual(v(low["switched"]["magnitude"]), abs(z_n), delta=0.02 * abs(z_n))
        self.assertLess(v(low["switched"]["phase"]), -170.0)
        self.assertLess(v(low["switched"]["relative_difference"]), 0.01)
        # At the crossover the port is no longer a negative resistance: larger, and turned by almost 80 degrees.
        self.assertAlmostEqual(v(cross["loop_gain"]), 1.0, places=6)
        self.assertGreater(v(cross["closed_loop"]["magnitude"]), 1.5 * abs(z_n))
        self.assertGreater(v(cross["closed_loop"]["phase"]), -110.0)
        # At 20 kHz the switched circuit has left the averaged formula.
        self.assertGreater(v(high["switched"]["magnitude"]), 1.15 * v(high["formula"]["magnitude"]))
        self.assertLess(v(high["averaged"]["relative_difference"]), 0.02)   # the averaged circuit in time still follows it
        # The formula of the lesson, written out.
        for frequency in (500.0, 1e4, 2e4):
            s = 2j * math.pi * frequency
            loop = cc.loop_gain(cc.Plant(), lab.COMPENSATOR, s)
            mixed = 1.0 / (loop / (1.0 + loop) / z_n + 1.0 / (1.0 + loop) / cc.Plant().input_impedance(s))
            self.assertAlmostEqual(abs(mixed - 1.0 / lab.closed_loop_input_admittance(s)), 0.0, places=9)
        self.assertAlmostEqual(abs(1.0 / lab.closed_loop_input_admittance(2j * math.pi * 2e4)), v(high["formula"]["magnitude"]), places=9)

    def test_the_factor_of_the_lesson_is_the_circuit_solved_directly(self):
        check = RESULT["loop_gain"]["correction_against_direct_solution"]
        self.assertLess(v(check["largest_relative_difference"]), 1e-9)
        z_n = v(RESULT["converter"]["output_held"])
        for source in (lab.BARE, lab.DAMPED):
            for frequency in (300.0, 1.44e3, 4.95e3, 1e4):
                s = 2j * math.pi * frequency
                z_o = source.output_impedance(s)
                written = cc.loop_gain(cc.Plant(), lab.COMPENSATOR, s) * (1.0 + z_o / z_n) / (1.0 + z_o / cc.Plant().input_impedance(s))
                self.assertAlmostEqual(abs(written / lab.direct_loop_gain(s, source) - 1.0), 0.0, places=9)

    def test_the_bare_filter_is_unstable(self):
        bare, none = case("filter without damping"), case("no filter")
        peak = RESULT["filter"]["without_damping"]
        self.assertGreater(v(peak["peak"]), 10.0 * abs(v(RESULT["converter"]["output_held"])))   # far above both impedances
        self.assertGreater(v(peak["peak"]), 10.0 * v(peak["constant_duty_there"]))
        self.assertEqual((bare["verdict"], bare["unity_crossings"], bare["unstable_roots"]), ("unstable", 1, 2))
        self.assertEqual(bare["time_simulation"]["verdict"], "unstable")
        self.assertGreater(v(bare["largest_change_of_loop_gain"]["change"]), 20.0)
        # "A whole turn": the phase at the crossover lies 360 degrees lower than without filter, within a few degrees.
        self.assertAlmostEqual(v(none["phase_margin"]) - v(bare["phase_margin"]), 360.0, delta=5.0)
        for kind in ("averaged", "switched"):
            self.assertEqual(RESULT["load_step"]["without_damping"][kind]["verdict"], "unstable")

    def test_damping(self):
        inputs, filt = RESULT["inputs"], RESULT["filter"]
        r_0 = v(filt["characteristic_resistance"])
        self.assertGreater(v(filt["damping_capacitance_ratio"]), 4.0)                    # several times the filter capacitor
        self.assertTrue(0.4 * r_0 < v(inputs["damping_resistance"]) < r_0)               # somewhat below the characteristic resistance
        self.assertLess(v(filt["with_damping"]["peak"]), r_0)
        self.assertLess(v(filt["with_damping"]["peak_frequency"]), v(filt["corner"]))
        # Too little resistance: a new peak at the corner of the inductor with both capacitors. Too much: the bare filter again.
        little, much = damping_row(0.1), damping_row(300.0)
        self.assertAlmostEqual(v(little["peak_frequency"]), 1.0 / (2.0 * math.pi * math.sqrt(47e-6 * 122e-6)), delta=30.0)
        self.assertGreater(v(little["peak"]), 4.0 * v(filt["with_damping"]["peak"]))
        self.assertEqual(little["verdict"], "stable")
        self.assertAlmostEqual(v(much["peak_frequency"]), v(filt["corner"]), delta=5.0)
        self.assertEqual(much["verdict"], "unstable")
        # The default is the best of the steps.
        self.assertEqual(min(RESULT["against_damping"], key=lambda row: v(row["peak"])), damping_row(0.8))

    def test_the_damped_filter_leaves_the_loop_almost_as_it_was(self):
        damped, none = case("filter with damping"), case("no filter")
        change = damped["largest_change_of_loop_gain"]
        low = RESULT["converter"]["constant_duty_minimum"]
        self.assertLess(abs(v(change["change"])), 3.0)
        # The change lies near the converter's own resonance, where the constant-duty impedance has its minimum.
        self.assertAlmostEqual(v(low["frequency"]), cc.Plant().resonance, delta=0.01 * cc.Plant().resonance)
        self.assertAlmostEqual(v(change["frequency"]), v(low["frequency"]), delta=0.15 * v(low["frequency"]))
        self.assertGreater(abs(lab.loop_gain(2j * math.pi * v(change["frequency"]))), 10.0)   # gain to spare there
        self.assertAlmostEqual(v(damped["phase_margin"]), v(none["phase_margin"]), delta=2.0)
        self.assertEqual((damped["verdict"], damped["time_simulation"]["verdict"]), ("stable", "stable"))

    def test_the_proof_in_time(self):
        step = RESULT["load_step"]
        growth = step["growth"]
        self.assertAlmostEqual(v(growth["measured_growth_rate"]) / v(growth["root_growth_rate"]), 1.0, delta=0.1)   # found again in time
        self.assertAlmostEqual(v(growth["time_to_double"]), math.log(2.0) / v(growth["root_growth_rate"]), places=12)
        self.assertAlmostEqual(v(growth["root_frequency"]), v(RESULT["filter"]["corner"]), delta=0.05 * v(RESULT["filter"]["corner"]))
        damped, none = step["with_damping"]["switched"], step["no_filter"]["switched"]
        self.assertAlmostEqual(v(damped["dip"]), v(none["dip"]), delta=0.03 * v(none["dip"]))
        self.assertEqual(step["read_on"], "means of the output voltage over each switching period")
        response = lab.step_response(lab.DAMPED, True)
        after = [value for t, value in zip(response["time"], response["v_out"]) if t >= v(damped["recovery"]) - 1e-9]
        self.assertTrue(all(abs(value - 12.0) <= 5e-3 for value in after))

    # ---- the questions
    def test_the_answers_of_the_questions(self):
        en, zh = self.text(), self.text(language="zh-CN")
        corner = converter_at(v(RESULT["filter"]["corner"]))
        after = cc.Plant(load=4.0)
        answers = [
            ohm(-48.0 ** 2 / 60.0), ohm(-36.0 ** 2 / 60.0),                                           # 1
            ohm(v(RESULT["converter"]["constant_duty_minimum"]["impedance"])),                        # 2
            ohm(v(damping_row(30.0)["peak"])), f(v(corner["loop_gain"]), 2), ohm(v(corner["closed_loop"]["magnitude"])),
            deg(v(corner["closed_loop"]["phase"])),                                                   # 3
            f(1.0 / (2.0 * math.pi * v(RESULT["filter"]["corner"]) * 100e-6), 2, OMEGA),
            f(1.0 / (2.0 * math.pi * v(RESULT["filter"]["corner"]) * 22e-6), 2, OMEGA),               # 4
            ohm(lab.regulated_impedance(after)), f(after.load, 1, OMEGA),
            f(1e3 * v(RESULT["load_step"]["growth"]["time_to_double"]), 2, "ms"),
            f(1e3 * v(RESULT["loop_gain"]["unstable_root"]["time_to_double"]), 2, "ms"),              # 5
        ]
        for answer in answers:
            self.assertIn(answer, en, answer)
            self.assertIn(answer, zh, answer)
        self.assertEqual(answers[:2], [MINUS + "38.4 " + OMEGA, MINUS + "21.6 " + OMEGA])
        self.assertEqual(answers[9], MINUS + "16.0 " + OMEGA)
        # 3: the peak exceeds the negative resistance and the loop holds, in the count of roots and in time.
        row = damping_row(30.0)
        self.assertGreater(v(row["peak"]), abs(v(RESULT["converter"]["output_held"])))
        self.assertEqual(row["verdict"], "stable")
        # 5: the root at 3 A grows faster than the one at 2.5 A.
        self.assertGreater(v(RESULT["load_step"]["growth"]["root_growth_rate"]), v(RESULT["loop_gain"]["unstable_root"]["growth_rate"]))

    # ---- the figures
    def test_the_circuit_is_drawn_with_the_schematic_kit(self):
        for tail, words in ((".svg", ("converter",)), (".zh-CN.svg", ("\u53d8\u6362\u5668",))):
            content = re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / f"k3-damped-filter{tail}").read_text(encoding="utf-8"))
            for word in words:
                self.assertIn(word, content)
        for language in ("en", "zh-CN"):
            self.assertNotIn("laceholder", self.text(language=language))
            self.assertNotIn("\u5360\u4f4d", self.text(language=language))

    def test_no_margin_is_quoted_for_the_bare_filter(self):
        # The bare filter is unstable; what shows it is the unstable root and its growth in time, not a phase margin.
        bare = case("filter without damping")
        for language in ("en", "zh-CN"):
            self.assertNotIn(deg(v(bare["phase_margin"])), self.text(language=language))
        root = RESULT["loop_gain"]["unstable_root"]
        self.assertGreater(v(root["growth_rate"]), 0.0)
        self.assertEqual(bare["unstable_roots"], 2)
        s = complex(v(root["growth_rate"]), 2.0 * math.pi * v(root["frequency"]))
        self.assertLess(abs(1.0 + lab.loop_gain(s, lab.BARE)), 1e-6)

    def test_the_printed_dips_hold_when_the_time_step_is_made_finer(self):
        # The lab extrapolates the dip of the switched circuit to a step of zero from its default step and one twice
        # as long. The same from steps two and four times finer gives the same printed digit, and five times finer
        # steps alone come within 0.1 % of it.
        step = RESULT["load_step"]
        for name, source in (("no_filter", None), ("with_damping", lab.DAMPED)):
            printed = v(step[name]["switched"]["dip"])
            finer = 2.0 * lab.dip_only(source, 4 * lab.STEP_STEPS) - lab.dip_only(source, 2 * lab.STEP_STEPS)
            self.assertEqual(f(1e3 * printed, 1), f(1e3 * finer, 1), name)
            self.assertAlmostEqual(finer / printed, 1.0, delta=5e-4)
            self.assertAlmostEqual(lab.dip_only(source, 5 * lab.STEP_STEPS) / printed, 1.0, delta=1e-3)
            self.assertAlmostEqual(lab.dip_only(source, lab.STEP_STEPS), v(step[name]["switched"]["dip_at_the_default_step"]), places=12)
        # The averaged circuit is stepped with second-order accuracy: half the steps move its dip by less than 0.1 %.
        coarse = lab.run(lab.DAMPED, 60, load_after=4.0, step_period=2, steps_per_period=lab.STEP_STEPS // 2)
        self.assertAlmostEqual((12.0 - min(coarse["v_out"])) / v(step["with_damping"]["averaged"]["dip"]), 1.0, delta=1e-3)
        # The switched input impedance is extrapolated to a step of zero: two pairs of step sizes give the same value.
        coarse = lab.measure_input_impedance(2e4, True)
        fine = 2.0 * lab.measure_input_impedance(2e4, True, 400) - lab.measure_input_impedance(2e4, True, 200)
        self.assertAlmostEqual(abs(coarse / fine - 1.0), 0.0, delta=0.01)

    def test_the_rule_is_sufficient_and_not_necessary(self):
        # At 0.1 Ohm the peak of the damped filter lies on the constant-duty impedance and the loop holds; at 30 Ohm
        # it lies above the negative resistance and the loop holds; at 100 Ohm the loop is lost.
        little = damping_row(0.1)
        z_d = abs(cc.Plant().input_impedance(2j * math.pi * v(little["peak_frequency"])))
        self.assertAlmostEqual(v(little["peak"]) / z_d, 1.0, delta=0.2)
        self.assertEqual((little["verdict"], damping_row(30.0)["verdict"], damping_row(100.0)["verdict"]), ("stable", "stable", "unstable"))
        self.assertGreater(v(damping_row(30.0)["peak"]), abs(v(RESULT["converter"]["output_held"])))
        # The signs of the largest change: the bare filter raises the loop gain, the damped one lowers it.
        self.assertGreater(v(case("filter without damping")["largest_change_of_loop_gain"]["change"]), 0.0)
        self.assertLess(v(case("filter with damping")["largest_change_of_loop_gain"]["change"]), 0.0)
        self.assertLess(v(damping_row(30.0)["largest_change_of_loop_gain"]), 0.0)
        self.assertGreater(v(damping_row(100.0)["largest_change_of_loop_gain"]), 0.0)

    def test_figures_show_the_numbers_of_the_lab(self):
        port, step = RESULT["input_port"], RESULT["load_step"]
        shown = {
            "k3-constant-power": [f(v(port["input_current"]), 2, "A"), ohm(v(port["negative_resistance"])), f(v(port["power"]), 0, "W")],
            "k3-input-impedance": [ohm(abs(v(RESULT["converter"]["output_held"]))), ohm(v(measured_at(500.0)["switched"]["magnitude"]))],
            "k3-loop-gain": [deg(v(case(name)["phase_margin"])) for name in ("no filter", "filter with damping")]
                            + [khz(v(RESULT["loop_gain"]["unstable_root"]["frequency"]))],
            "k3-load-step": [f(1e3 * v(step["with_damping"]["averaged"]["dip"]), 1, "mV"), khz(v(step["growth"]["root_frequency"])),
                             f(1e3 * v(step["growth"]["time_to_double"]), 2, "ms"), "2.5 A"],
        }
        for name, strings in shown.items():
            for tail in (".svg", ".narrow.svg", ".zh-CN.svg", ".zh-CN.narrow.svg"):
                content = re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / f"{name}{tail}").read_text(encoding="utf-8"))
                for string in strings:
                    self.assertIn(string, content, f"{name}{tail}: {string}")

    def test_every_frame_of_the_damping_figure_shows_what_the_lab_computes(self):
        data = self.manifest("k3-impedances")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.DAMPING_STEPS))
        self.assertEqual(data["default"], lab.DAMPING_STEPS.index(0.8))
        verdicts = {"stable": ("stable", "\u7a33\u5b9a"), "unstable": ("unstable", "\u4e0d\u7a33\u5b9a")}
        for resistance, step in zip(lab.DAMPING_STEPS, data["steps"]):
            row = damping_row(resistance)
            name = f"{resistance:g} {OMEGA}"
            peak, change = ohm(v(row["peak"])), f(v(row["largest_change_of_loop_gain"]), 1, "dB", sign=True)
            self.assertEqual(step["value"], {"en": name, "zh-CN": name})
            for index, language in enumerate(("en", "zh-CN")):
                self.assertEqual([readout["value"][language] for readout in step["readouts"]], [peak, change, verdicts[row["verdict"]][index]])
                self.assertIn(change, step["alt"][language])
                self.assertIn(khz(v(row["peak_frequency"])), step["alt"][language])
            self.assertIn(f(v(row["peak"]), 2 if v(row["peak"]) < 10.0 else 1), step["alt"]["en"])
            self.assertIn(row["verdict"], step["alt"]["en"])
            for file, content in self.frame_texts("k3-impedances", step).items():
                language = 1 if ".zh-CN" in file else 0
                for string in (name, peak, change, verdicts[row["verdict"]][language], ohm(abs(v(RESULT["converter"]["output_held"])))):
                    self.assertIn(string, content, f"{file}: {string}")
        # The default step is the damped filter of the worked example.
        self.assertEqual(damping_row(0.8)["peak"], RESULT["filter"]["with_damping"]["peak"])

    def test_the_verdict_of_every_frame_is_what_the_circuit_does_in_time(self):
        for resistance in lab.DAMPING_STEPS:
            trace = lab.run(lab.BARE.with_damping(100e-6, resistance), 2 + 500, load_after=4.0, step_period=2, steps_per_period=50)
            growing = lab.spread(trace["v_out"][302:]) > lab.spread(trace["v_out"][102:302])
            self.assertEqual("unstable" if growing else "stable", damping_row(resistance)["verdict"], resistance)

    def test_the_curves_fit_their_axes(self):
        for source in (lab.BARE, lab.DAMPED):
            response = lab.step_response(source, False)
            self.assertLess(max(abs(1e3 * (value - 12.0)) for value in response["v_out"]), 120.0)
            self.assertAlmostEqual(response["time"][-1], 3e-3, places=9)
        for row in RESULT["against_damping"]:
            self.assertLess(math.log10(v(row["peak"])), 2.6)
        grid = cc.log_frequencies(lab.LOW, lab.HIGH, 20)
        self.assertGreater(min(math.log10(abs(lab.BARE.output_impedance(2j * math.pi * x))) for x in grid), -1.6)
        angles = [math.degrees(cmath.phase(1.0 / lab.closed_loop_input_admittance(2j * math.pi * x))) for x in grid]
        self.assertTrue(all(-180.0 < angle < 20.0 for angle in angles))
        for name in ("no filter", "filter without damping", "filter with damping"):
            self.assertGreater(v(case(name)["phase_margin"]) - 180.0, -540.0)

    # ---- one design
    def test_the_lab_agrees_with_the_other_labs_of_the_converter(self):
        cell = switching_cell.analyse(simulate=False)
        self.assertAlmostEqual(v(cell["buck"]["output_voltage"]), v(RESULT["converter"]["v_out"]), places=12)
        self.assertAlmostEqual(v(cell["buck"]["inductor_current"]), v(RESULT["load_step"]["current_before"]), places=12)
        self.assertEqual(v(cell["inputs"]["frequency"]), v(RESULT["converter"]["switching_frequency"]))
        shared = cc.Plant()
        self.assertEqual(v(RESULT["converter"]["resonance"]), shared.resonance)
        self.assertEqual(lab.COMPENSATOR, cc.design_type3(shared, 10e3))
        found = cc.margins(lambda s: cc.loop_gain(shared, cc.design_type3(shared, 10e3), s))
        self.assertAlmostEqual(found["phase_margin"], v(case("no filter")["phase_margin"]), places=9)
        # Without a filter the load step is the one of the voltage-mode lesson, simulated by the shared model.
        trace = cc.simulate(shared, lab.COMPENSATOR, 2.5e-3, (cc.Event(1.5e-3, "load", 4.0),), switched=True, refine=False)
        self.assertAlmostEqual(12.0 - min(trace.v_out), v(RESULT["load_step"]["no_filter"]["switched"]["dip_at_the_default_step"]), places=9)


if __name__ == "__main__":
    unittest.main()
