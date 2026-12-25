"""Tests of the lesson "Voltage-mode control and compensator design": the checks every picture-first lesson of the
course inherits, the statements the lesson makes about its numbers, the numbers of every frame of its two
interactive figures, the answers of its questions, and the agreement with the other labs of the running design."""
import math
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import lesson_checks as course  # noqa: E402
from lesson_checks import ROOT, f  # noqa: E402

import control_core as cc  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import control_voltage_mode as lab  # noqa: E402
import figure_tools as kit  # noqa: E402
import k1_voltage_mode as figures  # noqa: E402
import switching_cell  # noqa: E402

MINUS, MU, OMEGA = "\u2212", "\u03bc", "\u03a9"
RESULT = lab.analyse()


def v(quantity: dict) -> float:
    return quantity["value"]


def deg(value: float) -> str:
    return f(value, 1) + "\u00b0"


def design(kind: str) -> dict:
    return next(row for row in RESULT["designs"] if row["kind"] == kind)


def crossover_row(crossover: float) -> dict:
    return next(row for row in RESULT["against_crossover"] if v(row["crossover"]) == crossover)


def impedance_at(frequency: float) -> dict:
    return next(row for row in RESULT["output_impedance"]["at"] if v(row["frequency"]) == frequency)


class VoltageModeLesson(course.LessonChecks, unittest.TestCase):
    SLUG = "voltage-mode-control-and-compensator-design"
    FOLDER = "curriculum/power-electronics/modelling-and-control"
    MODULE = "pe.control"
    FIGURES = figures
    INTERACTIVE = ("k1-loop-gain", "k1-load-step")
    # The converter of the course and its assumed values, the wanted crossover and margin, the two angles of the
    # margin formula, and the frequency at which the lesson reads the impedance above the crossover.
    GIVEN = ["24", "12", "100", "0.05", "10", "60", "180", "90", "30"]

    def quoted(self) -> list[str]:
        plant, need, step, peak = RESULT["plant"], RESULT["requirement"], RESULT["load_step"], RESULT["output_impedance"]["peak"]
        type2, type3 = design("type 2"), design("type 3")
        return [
            f(v(RESULT["modulator"]["gain"]), 1),                                  # 0.5 per volt
            f(v(plant["resonance"]) / 1e3, 2, "kHz"),
            f(v(plant["esr_zero"]) / 1e3, 1, "kHz"),
            deg(v(plant["at_crossover"]["phase"])),
            deg(v(need["margin_with_integrator_alone"])),
            deg(v(need["boost_needed"])),
            deg(v(type2["boost_at_crossover"])),
            deg(v(type2["phase_margin"])),
            f(v(type3["poles"][1]) / 1e3, 0, "kHz"),
            deg(v(type3["boost_at_crossover"])),
            deg(v(type3["phase_margin"])),
            f(v(step["current_before"]), 1, "A"),
            f(1e3 * v(step["switched"]["dip"]), 1, "mV"),
            f(1e3 * v(step["averaged"]["dip"]), 1, "mV"),
            f(1e6 * v(step["switched"]["recovery"]), 0, MU + "s"),
            f(1e3 * v(crossover_row(3e3)["dip"]), 1, "mV"),
            f(v(RESULT["large_step"]["switched"]["dip"]), 2, "V"),
            f(v(RESULT["large_step"]["dip_if_the_loop_stayed_linear"]), 2, "V"),
            f(v(peak["open_loop"]["impedance"]), 2, OMEGA),
            f(v(peak["closed_loop"]["impedance"]), 3, OMEGA),
            f(v(peak["closed_loop"]["frequency"]) / 1e3, 2, "kHz"),
            f(v(impedance_at(3e4)["closed_loop"]), 3, OMEGA),
            f(v(impedance_at(3e4)["open_loop"]), 3, OMEGA),
        ]

    # ---- the strings the lesson prints
    def test_every_quoted_value_stands_in_both_editions(self):
        for language in ("en", "zh-CN"):
            text = self.text(language=language)
            for string in self.quoted():
                self.assertIn(string, text, f"{language}: {string}")

    def test_the_values_of_the_brief(self):
        self.assertIn("1.29 kHz", self.quoted())
        self.assertIn("31.8 kHz", self.quoted())
        self.assertIn("66.2\u00b0", self.quoted())
        self.assertIn(MINUS + "160.3\u00b0", self.quoted())
        self.assertEqual(f(v(RESULT["plant"]["quality"]), 2), "3.40")

    # ---- what the lesson says about its numbers
    def test_the_givens_are_the_inputs_of_the_lab(self):
        plant = cc.Plant()
        self.assertEqual((plant.v_in, plant.v_out, plant.frequency, plant.esr, cc.V_RAMP, cc.SENSE_GAIN), (24.0, 12.0, 100e3, 0.05, 2.0, 1.0))
        self.assertEqual((v(RESULT["inputs"]["crossover"]), v(RESULT["inputs"]["wanted_margin"])), (10e3, 60.0))
        self.assertEqual((v(RESULT["load_step"]["current_before"]), v(RESULT["load_step"]["current_after"])), (2.5, 3.0))
        self.assertEqual(v(RESULT["load_step"]["band"]), 5e-3)
        self.assertEqual(v(RESULT["large_step"]["current_after"]), 5.0)

    def test_the_modulator_has_the_gain_one_over_the_ramp(self):
        self.assertEqual(v(RESULT["modulator"]["gain"]), 1.0 / cc.V_RAMP)
        # The switched simulation makes the duty cycle the lesson states: half the ramp gives the operating point.
        trace = cc.simulate(cc.Plant(), None, 2e-3, switched=True)
        self.assertAlmostEqual(trace.v_out[-1], 12.0, delta=0.01)

    def test_past_the_resonance_the_phase_falls_and_the_zero_brings_part_back(self):
        rows = lab.bode(lab.PLANT.control_to_output, 100.0, 5e4, 60)
        phase = {round(math.log10(row["frequency"]), 3): row["phase_deg"] for row in rows}
        lowest = min(phase.values())
        at = v(RESULT["plant"]["at_crossover"]["phase"])
        self.assertGreater(rows[0]["phase_deg"], -5.0)
        self.assertLess(lowest, -165.0)
        self.assertGreater(lowest, -180.0)
        self.assertGreater(at, lowest)                    # part of the phase has come back at the crossover
        self.assertLess(rows[-1]["phase_deg"], -90.0)     # and only part of it, up to half the switching frequency
        self.assertGreater(v(RESULT["inputs"]["crossover"]), v(RESULT["plant"]["resonance"]))

    def test_the_margin_formula_and_what_each_kind_can_add(self):
        need = RESULT["requirement"]
        phase = v(RESULT["plant"]["at_crossover"]["phase"])
        self.assertAlmostEqual(v(need["margin_with_integrator_alone"]), 180.0 - 90.0 + phase, places=9)
        self.assertAlmostEqual(v(need["boost_needed"]), 60.0 - v(need["margin_with_integrator_alone"]), places=9)
        for kind in lab.KINDS:
            row = design(kind)
            self.assertAlmostEqual(v(row["phase_margin"]), 180.0 - 90.0 + phase + v(row["boost_at_crossover"]), places=9)
        # One zero with a pole above it adds less than 90 degrees, wherever the pair is placed and however far apart.
        for zero in (10.0, 1e3, 9e3):
            for ratio in (2.0, 100.0, 1e6):
                pair = cc.Compensator(1.0, (zero,), (zero * ratio,))
                self.assertLess(max(pair.phase_boost(freq) for freq in cc.log_frequencies(1.0, 1e9, 20)), 90.0)
        self.assertLess(v(need["boost_available"]["type 2 at its best frequency"]), 90.0)
        self.assertLess(v(need["boost_available"]["type 2"]), v(need["boost_needed"]))
        self.assertGreater(v(need["boost_available"]["type 3"]), v(need["boost_needed"]))
        self.assertLess(v(need["boost_available"]["type 3"]), 180.0)

    def test_the_rule_places_the_corners_on_those_of_the_converter(self):
        row = design("type 3")
        self.assertEqual([v(z) for z in row["zeros"]], [v(RESULT["plant"]["resonance"])] * 2)
        self.assertEqual([v(p) for p in row["poles"]], [v(RESULT["plant"]["esr_zero"]), 50e3])
        self.assertEqual(v(row["poles"][1]), v(RESULT["plant"]["switching_frequency"]) / 2.0)
        self.assertAlmostEqual(abs(cc.loop_gain(lab.PLANT, lab.design("type 3"), 2j * math.pi * 10e3)), 1.0, places=9)
        self.assertEqual([v(z) for z in design("type 2")["zeros"]], [v(RESULT["plant"]["resonance"])])

    def test_only_the_type_3_is_stable_and_the_time_simulation_agrees(self):
        self.assertGreaterEqual(v(design("type 3")["phase_margin"]), 60.0)
        for kind, verdict in (("integrator", "unstable"), ("type 2", "unstable"), ("type 3", "stable")):
            self.assertEqual(design(kind)["verdict"], verdict)
            self.assertEqual(design(kind)["time_simulation"]["verdict"], verdict)
            self.assertEqual(v(design(kind)["phase_margin"]) > 0.0, verdict == "stable")

    def test_the_phase_of_the_type_3_loop_never_reaches_minus_180_degrees(self):
        row = design("type 3")
        self.assertIsNone(row["gain_margin"])
        self.assertGreater(v(row["lowest_phase"]["phase"]), -180.0)
        self.assertLess(v(row["lowest_phase"]["frequency"]), 50e3)
        # The model's promise ends with the model: ten times the gain puts the crossover beyond half the switching frequency.
        compensator = lab.design("type 3").scaled(10.0)
        self.assertGreater(abs(cc.loop_gain(lab.PLANT, compensator, 2j * math.pi * 50e3)), 1.0)

    def test_the_load_step(self):
        step = RESULT["load_step"]
        self.assertFalse(step["switched"]["control_reaches_limit"])
        self.assertAlmostEqual(v(step["switched"]["dip"]) / v(step["averaged"]["dip"]), 1.0, delta=0.02)
        self.assertGreater(v(crossover_row(3e3)["dip"]), 2.0 * v(step["switched"]["dip"]))  # a lower crossover dips deeper
        self.assertEqual(step["read_on"], "means of the output voltage over each switching period")
        # After the stated time the mean of every later period lies within the band.
        response = lab.step_response(10e3, True)
        after = [value for t, value in zip(response["time"], response["v_out"]) if t >= v(step["switched"]["recovery"]) - 1e-9]
        self.assertTrue(all(abs(value - 12.0) <= 5e-3 for value in after))
        self.assertGreater(max(abs(value - 12.0) for value in response["v_out"][:int(round(v(step["switched"]["recovery"]) / 1e-5)) - 1]), 5e-3)

    def test_a_step_to_5_a_leaves_the_linear_range(self):
        large = RESULT["large_step"]
        self.assertTrue(large["switched"]["control_reaches_limit"])
        self.assertAlmostEqual(v(large["switched"]["control_peak"]), cc.V_RAMP, delta=0.02)
        self.assertGreater(v(large["switched"]["dip"]), v(large["dip_if_the_loop_stayed_linear"]))
        self.assertAlmostEqual(v(large["dip_if_the_loop_stayed_linear"]) / v(RESULT["load_step"]["switched"]["dip"]), (5.0 - 2.5) / (3.0 - 2.5), places=9)

    def test_the_loop_lowers_the_output_impedance_below_the_crossover_only(self):
        peak = RESULT["output_impedance"]["peak"]
        self.assertAlmostEqual(v(peak["open_loop"]["frequency"]) / v(RESULT["plant"]["resonance"]), 1.0, delta=0.01)
        self.assertLess(v(peak["closed_loop"]["impedance"]), 0.05 * v(peak["open_loop"]["impedance"]))
        opened, closed, _ = lab.impedance(v(RESULT["plant"]["resonance"]), lab.design("type 3"))
        self.assertLess(closed, 0.05 * opened)             # the peak at the resonance is gone
        self.assertLess(v(peak["closed_loop"]["frequency"]), 10e3)
        self.assertGreater(v(impedance_at(3e4)["closed_loop"]), v(impedance_at(3e4)["open_loop"]))
        self.assertLess(v(impedance_at(3e4)["loop_gain"]), 1.0)
        for frequency in (100.0, 1e3):
            self.assertLess(v(impedance_at(frequency)["closed_loop"]), 0.05 * v(impedance_at(frequency)["open_loop"]))

    def test_what_the_lesson_says_about_ten_times_the_gain_and_about_delay(self):
        # Answer 5: beyond half the switching frequency on paper, and in the switched circuit the ripple on the control
        # voltage reaches the limits of the ramp, which it does not with the designed gain. No oscillation is claimed.
        strong = lab.design("type 3").scaled(10.0)
        self.assertGreater(abs(cc.loop_gain(lab.PLANT, strong, 2j * math.pi * 50e3)), 1.0)
        trace = cc.simulate(lab.PLANT, strong, 2e-3, switched=True)
        self.assertTrue(max(trace.control) > 0.99 * cc.V_RAMP or min(trace.control) < 0.01 * cc.V_RAMP)
        calm = cc.simulate(lab.PLANT, lab.design("type 3"), 2e-3, switched=True)
        self.assertLess(max(calm.control), 0.75 * cc.V_RAMP)
        self.assertGreater(min(calm.control), 0.25 * cc.V_RAMP)
        # The loop gain of this lesson holds no delay: its phase is that of compensator and converter alone.
        s = 2j * math.pi * 10e3
        self.assertAlmostEqual(abs(cc.loop_gain(lab.PLANT, lab.design("type 3"), s) - lab.design("type 3")(s) * lab.PLANT.control_to_output(s) / cc.V_RAMP), 0.0, places=12)
        for language, words in (("en", ("without delay", "dq-frame-and-current-loop.md", "digital-control-sampling-and-delay.md", "distance from")), ("zh-CN", ("没有延迟", "dq-frame-and-current-loop.zh-CN.md", "digital-control-sampling-and-delay.zh-CN.md", "的距离"))):
            for word in words:
                self.assertIn(word, self.text(language=language), word)

    def test_the_unstable_loops_oscillate_in_the_switched_circuit(self):
        for kind in ("integrator", "type 2"):
            self.assertGreater(v(design(kind)["time_simulation"]["output_swing_at_the_end"]), 0.2)
        self.assertLess(v(design("type 3")["time_simulation"]["output_swing_at_the_end"]), 1e-3)

    def test_the_dip_does_not_depend_on_the_time_step(self):
        coarse, fine = lab.step_metrics(10e3, True, steps_per_period=200), lab.step_metrics(10e3, True, steps_per_period=1000)
        self.assertAlmostEqual(v(coarse["dip"]) / v(fine["dip"]), 1.0, delta=0.005)
        self.assertEqual(v(coarse["recovery"]), v(fine["recovery"]))
        self.assertEqual(RESULT["load_step"]["step_instant"], "start of a switching period")
        self.assertIn("limit of this model", RESULT["large_step"]["note"])

    # ---- the questions
    def test_the_answers_of_the_questions(self):
        en, zh = self.text(), self.text(language="zh-CN")
        answers = []
        # 1: the boost for 45 degrees with the converter at -150 degrees
        answers += [f"{45.0 - (180.0 - 90.0 - 150.0):.0f}\u00b0", f"{MINUS}{-(180.0 - 90.0 - 150.0):.0f}\u00b0"]
        # 2: the ramp doubled
        found = cc.margins(lambda s: cc.loop_gain(lab.PLANT, lab.design("type 3"), s, ramp=4.0))
        self.assertEqual(found["crossings"], 1)
        answers += [f(found["crossover"] / 1e3, 2, "kHz"), deg(found["phase_margin"]), f"{MINUS}{-20.0 * math.log10(0.5):.0f} dB"]
        # 3: the boosts
        answers += [deg(v(RESULT["requirement"]["boost_needed"])), deg(v(design("type 2")["boost_at_crossover"]))]
        # 4: the impedance at 100 Hz
        row = impedance_at(100.0)
        answers += [f(v(row["loop_gain"]), 1), f(1e3 * v(row["open_loop"]), 1, "m" + OMEGA), f(1e3 * v(row["closed_loop"]), 2, "m" + OMEGA)]
        gain = cc.loop_gain(lab.PLANT, lab.design("type 3"), 2j * math.pi * 100.0)
        self.assertAlmostEqual(abs(1.0 + gain), 100.0, delta=0.5)
        for answer in answers:
            self.assertIn(answer, en, answer)
            self.assertIn(answer, zh, answer)
        self.assertEqual(answers[:5], ["105\u00b0", MINUS + "60\u00b0", "5.47 kHz", "61.4\u00b0", MINUS + "6 dB"])

    # ---- the figures

    def test_figures_show_the_numbers_of_the_lab(self):
        shown = {
            "k1-modulator": [f(v(RESULT["modulator"]["gain"]), 1)],
            "k1-plant-phase": [deg(v(RESULT["plant"]["at_crossover"]["phase"])), deg(v(RESULT["requirement"]["boost_needed"])),
                               deg(v(design("type 2")["boost_at_crossover"])), deg(v(design("type 3")["boost_at_crossover"]))],
            "k1-impedance": [f(v(RESULT["output_impedance"]["peak"]["open_loop"]["impedance"]), 2, OMEGA),
                             f(v(RESULT["output_impedance"]["peak"]["closed_loop"]["impedance"]), 3, OMEGA)],
        }
        for name, strings in shown.items():
            for tail in (".svg", ".narrow.svg", ".zh-CN.svg", ".zh-CN.narrow.svg"):
                content = re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / f"{name}{tail}").read_text(encoding="utf-8"))
                for string in strings:
                    self.assertIn(string, content, f"{name}{tail}: {string}")

    def test_every_frame_of_the_compensator_figure_shows_what_the_lab_computes(self):
        data = self.manifest("k1-loop-gain")
        self.assertEqual(data["parameter"]["kind"], "steps")
        self.assertEqual(len(data["steps"]), len(lab.KINDS))
        self.assertEqual(data["default"], lab.KINDS.index("type 3"))
        names = {"integrator": ("Integrator", "\u79ef\u5206\u5668"), "type 2": ("Type 2", "2 \u578b"), "type 3": ("Type 3", "3 \u578b")}
        verdicts = {"stable": ("stable", "\u7a33\u5b9a"), "unstable": ("unstable", "\u4e0d\u7a33\u5b9a")}
        for kind, step in zip(lab.KINDS, data["steps"]):
            row = design(kind)
            boost, margin = deg(v(row["boost_at_crossover"])), deg(v(row["phase_margin"]))
            verdict = verdicts[row["time_simulation"]["verdict"]]  # what the switched circuit does, not only what the margins say
            self.assertEqual(step["value"], {"en": names[kind][0], "zh-CN": names[kind][1]})
            self.assertEqual([readout["value"]["en"] for readout in step["readouts"]], [boost, margin, verdict[0]])
            self.assertEqual([readout["value"]["zh-CN"] for readout in step["readouts"]], [boost, margin, verdict[1]])
            self.assertIn(f(v(row["phase_margin"]), 1), step["alt"]["en"])
            self.assertIn(row["verdict"], step["alt"]["en"])
            for file, content in self.frame_texts("k1-loop-gain", step).items():
                language = 1 if ".zh-CN" in file else 0
                for string in (boost, margin, verdict[language], names[kind][language].lower()):
                    self.assertIn(string, content, f"{file}: {string}")

    def test_every_frame_of_the_load_step_figure_shows_what_the_lab_computes(self):
        data = self.manifest("k1-load-step")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.CROSSOVERS))
        self.assertEqual(data["default"], lab.CROSSOVERS.index(10e3))
        self.assertGreaterEqual(min(lab.CROSSOVERS), 2e3)
        for crossover, step in zip(lab.CROSSOVERS, data["steps"]):
            row = crossover_row(crossover)
            self.assertEqual(row["unity_crossings"], 1)
            name = f"{crossover / 1e3:.0f} kHz"
            strings = [deg(v(row["phase_margin"])), f(1e3 * v(row["dip"]), 1, "mV"), f(1e6 * v(row["recovery"]), 0, MU + "s")]
            self.assertEqual(step["value"], {"en": name, "zh-CN": name})
            for language in ("en", "zh-CN"):
                self.assertEqual([readout["value"][language] for readout in step["readouts"]], strings)
                self.assertIn(strings[1], step["alt"][language])
            self.assertIn("5 mV", step["readouts"][2]["label"]["en"])
            for file, content in self.frame_texts("k1-load-step", step).items():
                for string in strings + [name, "2.5 A", "5 mV"]:
                    self.assertIn(string, content, f"{file}: {string}")
        # The default step is the load step of the worked example.
        default = crossover_row(10e3)
        self.assertEqual((default["dip"], default["recovery"]), (RESULT["load_step"]["switched"]["dip"], RESULT["load_step"]["switched"]["recovery"]))

    def test_the_curves_of_the_load_step_are_the_simulations(self):
        # The drawn curve of the switched circuit passes through the dip the lab reports: its lowest point is the dip.
        for crossover in lab.CROSSOVERS:
            response = lab.step_response(crossover, True)
            self.assertAlmostEqual(12.0 - min(response["v_out"]), v(crossover_row(crossover)["dip"]), places=12)
            self.assertLess(1e3 * v(crossover_row(crossover)["dip"]), 190.0)       # inside the axis of the figure
            self.assertLess(1e3 * (max(response["v_out"]) - 12.0), 115.0)
            self.assertLess(v(crossover_row(crossover)["recovery"]), 1e-3)

    # ---- one design
    def test_the_lab_agrees_with_the_other_labs_of_the_converter(self):
        cell = switching_cell.analyse(simulate=False)
        self.assertAlmostEqual(v(cell["buck"]["output_voltage"]), v(RESULT["plant"]["v_out"]), places=12)
        self.assertAlmostEqual(v(cell["buck"]["inductor_current"]), v(RESULT["load_step"]["current_before"]), places=12)
        self.assertEqual(v(cell["inputs"]["frequency"]), v(RESULT["plant"]["switching_frequency"]))
        shared = cc.Plant()
        self.assertEqual((v(RESULT["plant"]["resonance"]), v(RESULT["plant"]["quality"]), v(RESULT["plant"]["esr_zero"])),
                         (shared.resonance, shared.quality, shared.esr_zero))
        found = cc.margins(lambda s: cc.loop_gain(shared, cc.design_type3(shared, 10e3), s))
        self.assertAlmostEqual(found["phase_margin"], v(design("type 3")["phase_margin"]), places=3)


if __name__ == "__main__":
    unittest.main()
