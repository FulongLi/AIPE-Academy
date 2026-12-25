"""Tests of the lesson "Digital control: sampling, delay and discrete compensators": the checks every picture-first
lesson of the course inherits, the statements the lesson makes about its numbers, the numbers of every frame of its
interactive figure, the answers of its questions, and the agreement with the other labs of the running design."""
import math
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import lesson_checks as course  # noqa: E402
from lesson_checks import ROOT, f  # noqa: E402

import control_core as cc  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import control_digital as lab  # noqa: E402
import k5_digital as figures  # noqa: E402
import switching_cell  # noqa: E402

MINUS, MU = "\u2212", "\u03bc"
RESULT = lab.analyse()
TAILS = (".svg", ".narrow.svg", ".zh-CN.svg", ".zh-CN.narrow.svg")


def v(quantity: dict) -> float:
    return quantity["value"]


def deg(value: float) -> str:
    return f(value, 1) + "\u00b0"


def us(seconds: float, digits: int = 0) -> str:
    return f(1e6 * seconds, digits, MU + "s")


def mv(volts: float) -> str:
    return f(1e3 * volts, 1, "mV")


def delay_row(periods: float) -> dict:
    return next(row for row in RESULT["against_delay"] if row["delay_periods"] == periods)


def reads(instant: str) -> dict:
    return next(row for row in RESULT["sampling"]["readings"] if row["instant"] == instant)


def differs(frequency: float) -> dict:
    return next(row for row in RESULT["discretisation"]["at"] if v(row["frequency"]) == frequency)


class DigitalControlLesson(course.LessonChecks, unittest.TestCase):
    SLUG = "digital-control-sampling-and-delay"
    FOLDER = "curriculum/power-electronics/modelling-and-control"
    MODULE = "pe.control"
    FIGURES = figures
    INTERACTIVE = ("k5-delay",)
    # The converter of the course, the two crossovers and the wanted margin, the angles of the margin formula, the
    # load current before the step and the longest delay of the figure, the sampler that is not locked, and the
    # frequency near half the sampling frequency at which the lesson compares the difference equation.
    GIVEN = ["24", "12", "100", "10", "60", "360", "90", "2.5", "1.1", "40", "0.05"]

    def quoted(self) -> list[str]:
        timing, delay, sampling, step = RESULT["timing"], RESULT["delay"], RESULT["sampling"], RESULT["load_step"]
        naive, redesigned = RESULT["naive"], RESULT["redesigned"]
        c = redesigned["coefficients"]
        return [
            us(v(timing["computation"])),                                       # 10 us
            us(v(timing["modulator"])),                                         # 5 us
            us(v(timing["total"])),                                             # 15 us
            f(timing["total_in_periods"], 1),                                   # 1.5
            f(RESULT["plant"]["duty"], 1),                                     # 0.5, the duty cycle at which the delay is 1.5 periods
            us(v(timing["total"]), 1),                                          # 15.0 us
            us(lab.timing_example()["edges"][2], 1),                            # 15.5 us
            deg(v(RESULT["analogue"]["phase_margin"])),
            deg(v(delay["phase_lost_at_crossover"])),
            deg(v(delay["phase_margin_left"])),
            deg(v(delay_row(2.0)["phase_margin"])),
            mv(v(reads("start of the period")["reads"])),
            mv(v(sampling["mean_output_above_reference"])),
            mv(v(reads("middle of the on-time")["reads"])),
            us(v(reads("middle of the on-time")["delay_to_the_edge"]), 1),
            mv(v(sampling["ripple_peak_to_peak"])),
            f(v(sampling["not_locked"]["alias_frequency"]) / 1e3, 1, "kHz"),
            f(v(differs(10e3)["magnitude_difference"]), 1, "dB"),
            deg(v(differs(10e3)["phase_difference"])),
            f(v(differs(40e3)["magnitude_difference"]), 1, "dB"),
            deg(v(differs(40e3)["phase_difference"])),
            deg(v(naive["exact_sampled_loop"]["phase_margin"])),
            f(v(naive["exact_sampled_loop"]["gain_margin"]), 1, "dB"),
            f(v(redesigned["poles"][0]) / 1e3, 1, "kHz"),
            f(v(redesigned["zeros"][0]), 0, "Hz"),
            f(v(RESULT["plant"]["resonance"]) / 1e3, 2, "kHz"),
            f(c["b0"], 4), f(c["b1"], 4), f(c["b2"], 4),
            f(v(redesigned["exact_sampled_loop"]["gain_margin"]), 1, "dB"),
            deg(v(delay["phase_lost_at_digital_crossover"])),
            deg(v(redesigned["simple_delay_model"]["phase_margin"])),
            deg(v(redesigned["exact_sampled_loop"]["phase_margin"])),
            mv(v(step["analogue"]["dip"])),
            mv(v(step["naive"]["dip"])),
            mv(v(step["redesigned"]["dip"])),
            us(v(step["redesigned"]["recovery"])),
        ]

    # ---- the strings the lesson prints
    def test_every_quoted_value_stands_in_both_editions(self):
        for language in ("en", "zh-CN"):
            text = self.text(language=language)
            for string in self.quoted():
                self.assertIn(string, text, f"{language}: {string}")

    def test_the_values_of_the_brief_and_of_the_neighbouring_lessons(self):
        quoted = self.quoted()
        for string in ("15 " + MU + "s", "1.5", "54.0\u00b0", "66.2\u00b0", "12.2\u00b0", "1.29 kHz", "31.8 kHz", "60.0\u00b0"):
            self.assertIn(string, quoted)
        # The load step is that of the lesson on voltage-mode control: the analogue loop gives its dip and its recovery.
        import control_voltage_mode
        other = control_voltage_mode.analyse()["load_step"]["switched"]
        mine = RESULT["load_step"]["analogue"]
        # That lab reads the dip at its default step size (60.55 mV); here it is taken to a step size of zero (60.47 mV).
        self.assertAlmostEqual(v(mine["dip_at_the_default_step"]), v(other["dip"]), delta=0.1e-3)
        self.assertAlmostEqual(v(mine["dip"]), v(other["dip"]), delta=0.1e-3)
        self.assertEqual(us(v(mine["recovery"])), us(v(other["recovery"])))
        self.assertEqual((mv(v(mine["dip"])), us(v(mine["recovery"]))), ("60.5 mV", "450 " + MU + "s"))
        self.assertIn("60.5 mV", quoted)
        self.assertEqual(cc.ESR, 0.05)
        for name in ("cascaded-loops-limits-and-anti-windup", "current-mode-control"):
            self.assertIn(name + ".md", self.text())
            self.assertIn(name + ".zh-CN.md", self.text(language="zh-CN"))
        self.assertIn("voltage-mode-control-and-compensator-design.md", self.text())
        self.assertIn("voltage-mode-control-and-compensator-design.zh-CN.md", self.text(language="zh-CN"))

    # ---- what the lesson says about its numbers
    def test_the_givens_are_the_inputs_of_the_lab(self):
        plant = cc.Plant()
        self.assertEqual((plant.v_in, plant.v_out, plant.frequency), (24.0, 12.0, 100e3))
        self.assertEqual((v(RESULT["inputs"]["crossover"]), v(RESULT["inputs"]["digital_crossover"]), v(RESULT["inputs"]["wanted_margin"])), (10e3, 5e3, 60.0))
        self.assertEqual((v(RESULT["load_step"]["current_before"]), v(RESULT["load_step"]["current_after"]), v(RESULT["load_step"]["band"])), (2.5, 3.0, 5e-3))
        self.assertEqual(RESULT["sampling"]["not_locked"]["sampling_period_in_switching_periods"], 1.1)
        self.assertEqual((RESULT["inputs"]["sample_at"], RESULT["inputs"]["update_after_periods"]), (0.0, 1))
        self.assertEqual(max(lab.DELAYS), 2.5)
        self.assertIn(40e3, lab.RESPONSE_AT)

    def test_the_delay_is_the_sum_the_lesson_writes(self):
        timing = RESULT["timing"]
        period, duty = lab.PLANT.period, lab.PLANT.duty
        self.assertAlmostEqual(v(timing["total"]), period + duty * period, places=15)
        self.assertAlmostEqual(v(timing["computation"]) + v(timing["modulator"]), v(timing["total"]), places=15)
        # In the figure the edge that answers the sample at the load step comes later than the delay itself.
        self.assertGreater(lab.timing_example()["edges"][2], v(timing["total"]) + 0.3e-6)

    def test_the_delay_is_one_and_a_half_periods_at_this_duty_cycle_only(self):
        period = lab.PLANT.period
        self.assertAlmostEqual(lab.delays()["total"], 1.5 * period, places=15)
        quarter = cc.Plant(duty=0.25)
        self.assertAlmostEqual(lab.delays(plant=quarter)["total"], 1.25 * period, places=15)
        # The exact sampled plant agrees: at 5 kHz it lags the averaged one by 360 x f x D T, not by half a period.
        s = 2j * math.pi * 5e3
        import cmath
        lag = -math.degrees(cmath.phase(lab.sampled_plant(cmath.exp(s * period), plant=quarter) / quarter.control_to_output(s)))
        self.assertAlmostEqual(lag, 360.0 * 5e3 * 0.25 * period, delta=0.3)
        # The lesson that follows states 1.5 periods without a duty cycle in it: a hold of half a period on average.
        following = (ROOT / "curriculum/power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md").read_text(encoding="utf-8")
        self.assertIn("holds its output for one more", following)

    def test_a_delay_costs_phase_in_proportion_to_frequency_and_no_magnitude(self):
        delay = v(RESULT["timing"]["total"])
        self.assertAlmostEqual(v(RESULT["delay"]["phase_lost_at_crossover"]), 360.0 * v(RESULT["analogue"]["crossover"]) * delay, places=9)
        self.assertAlmostEqual(v(RESULT["delay"]["phase_margin_left"]), v(RESULT["analogue"]["phase_margin"]) - v(RESULT["delay"]["phase_lost_at_crossover"]), places=9)
        shape = lab.shape_of(lab.analogue_design())
        for frequency in (1e3, 1e4, 3e4):
            s = 2j * math.pi * frequency
            self.assertAlmostEqual(abs(lab.simple_loop(shape, delay)(s)), abs(lab.simple_loop(shape, 0.0)(s)), places=12)
        self.assertLess(v(delay_row(2.0)["phase_margin"]), 0.0)
        self.assertEqual(delay_row(2.0)["verdict"], "unstable")
        self.assertEqual(delay_row(1.5)["verdict"], "stable")

    def test_what_a_sample_reads_and_where_the_mean_then_sits(self):
        start, middle = v(reads("start of the period")["reads"]), v(reads("middle of the on-time")["reads"])
        self.assertLess(start, middle)
        self.assertLess(middle, 0.0)
        self.assertAlmostEqual(v(RESULT["sampling"]["mean_output_above_reference"]), -start, places=15)
        # The time simulation of the digital loops holds its mean there.
        for name in ("naive", "redesigned"):
            self.assertAlmostEqual(v(RESULT["load_step"][name]["mean_before_the_step"]) - 12.0, -start, delta=0.2e-3)
        # The triangular part of the ripple, the inductor's ripple current in the series resistance, is at its mean in the middle of the on-time.
        _, _, c = lab.state_space()
        x0, edge = lab.periodic_state(lab.PLANT.duty)
        self.assertAlmostEqual((x0[0] + edge[0]) / 2.0, lab.PLANT.current, delta=1e-3)
        self.assertLess(v(reads("middle of the on-time")["delay_to_the_edge"]), v(RESULT["timing"]["total"]))
        # The slow wave of the sampler that is not locked lies inside the band of the loop.
        self.assertLess(v(RESULT["sampling"]["not_locked"]["alias_frequency"]), v(RESULT["analogue"]["crossover"]))
        self.assertEqual(v(RESULT["sampling"]["not_locked"]["amplitude_peak_to_peak"]), v(RESULT["sampling"]["ripple_peak_to_peak"]))

    def test_the_orders_of_the_difference_equations(self):
        forms = RESULT["forms"]
        self.assertEqual((forms["integrator and one zero (PI)"], forms["type 2"], forms["type 3"]), ("1P1Z", "2P2Z", "3P3Z"))
        self.assertEqual(forms["integrator, two zeros and one pole"], "2P2Z")
        self.assertEqual(RESULT["redesigned"]["form"], "2P2Z")
        c = RESULT["redesigned"]["coefficients"]
        self.assertEqual((f(c["a1"], 4), f(c["a2"], 4)), (MINUS + "1.0000", "0.0000"))
        # The difference equation as the lesson writes it, run on a few samples, is the lab's.
        errors = [0.01, -0.02, 0.005, 0.0, 0.03]
        difference = lab.loop_difference("redesigned")
        y, e = [0.0, 0.0], [0.0, 0.0]
        for error in errors:
            value = c["b0"] * error + c["b1"] * e[0] + c["b2"] * e[1] - c["a1"] * y[0] - c["a2"] * y[1]
            y, e = [value, y[0]], [error, e[0]]
        z_response = sum(x * b for x, b in zip([errors[4], errors[3], errors[2]], difference.b)) - difference.a[0] * (
            sum(x * b for x, b in zip([errors[3], errors[2], errors[1]], difference.b)) + (
                sum(x * b for x, b in zip([errors[2], errors[1], errors[0]], difference.b)) + (
                    sum(x * b for x, b in zip([errors[1], errors[0], 0.0], difference.b)) + errors[0] * difference.b[0])))
        self.assertAlmostEqual(y[0], z_response, places=12)

    def test_the_difference_equation_follows_the_analogue_response_up_to_10_khz(self):
        for frequency in (1e3, 5e3, 10e3):
            self.assertLessEqual(abs(v(differs(frequency)["magnitude_difference"])), abs(v(differs(10e3)["magnitude_difference"])))
            self.assertLessEqual(abs(v(differs(frequency)["phase_difference"])), abs(v(differs(10e3)["phase_difference"])))
        self.assertGreater(abs(v(differs(40e3)["phase_difference"])), 10.0 * abs(v(differs(10e3)["phase_difference"])))

    def test_the_naive_loop_keeps_its_crossover_and_loses_its_margin(self):
        naive = RESULT["naive"]
        self.assertAlmostEqual(v(naive["exact_sampled_loop"]["crossover"]) / 10e3, 1.0, delta=0.02)
        self.assertLess(v(naive["exact_sampled_loop"]["phase_margin"]), 0.2 * v(RESULT["analogue"]["phase_margin"]))
        self.assertGreater(RESULT["load_step"]["naive"]["excursions_beyond_the_band"], 2 * RESULT["load_step"]["analogue"]["excursions_beyond_the_band"])

    def test_the_redesign(self):
        row = RESULT["redesigned"]
        fc, fz, fp, delay = 5e3, v(row["zeros"][0]), v(row["poles"][0]), v(RESULT["timing"]["total"])
        margin = (90.0 + v(row["plant_phase_at_crossover"]) + 2.0 * math.degrees(math.atan(fc / fz)) - math.degrees(math.atan(fc / fp)) - 360.0 * fc * delay)
        self.assertAlmostEqual(margin, 60.0, places=6)
        self.assertEqual(fp, v(RESULT["plant"]["esr_zero"]))
        self.assertLess(fz, 0.3 * v(RESULT["plant"]["resonance"]))                      # far below the resonance
        self.assertLess(v(row["integrator"]), 0.1 * v(RESULT["analogue"]["integrator"]))  # little gain at low frequency
        self.assertAlmostEqual(v(row["simple_delay_model"]["phase_margin"]), v(row["exact_sampled_loop"]["phase_margin"]), delta=0.05)
        self.assertGreater(v(row["exact_sampled_loop"]["gain_margin"]), v(RESULT["naive"]["exact_sampled_loop"]["gain_margin"]) + 8.0)
        step = RESULT["load_step"]
        self.assertEqual(step["redesigned"]["excursions_beyond_the_band"], step["analogue"]["excursions_beyond_the_band"])  # calm
        self.assertGreater(v(step["redesigned"]["recovery"]), v(step["naive"]["recovery"]))                             # and slower
        self.assertGreater(v(step["redesigned"]["dip"]), v(step["naive"]["dip"]))
        self.assertGreater(v(step["naive"]["dip"]), v(step["analogue"]["dip"]))

    def test_the_prediction_of_the_try_it_section(self):
        lower = lab.analyse(wanted_margin=45.0)
        self.assertGreater(v(lower["redesigned"]["zeros"][0]), v(RESULT["redesigned"]["zeros"][0]))            # the zeros move up
        self.assertLess(v(lower["load_step"]["redesigned"]["recovery"]), v(RESULT["load_step"]["redesigned"]["recovery"]))
        for command in re.findall(r"```sh\n(.*?)```", self.text(), flags=re.S)[0].splitlines():
            self.assertTrue(command.startswith("python labs/power-electronics/control_digital.py"), command)

    # ---- the questions
    def test_the_answers_of_the_questions(self):
        en, zh = self.text(), self.text(language="zh-CN")
        period = 1.0 / 50e3
        answers = [us(1.5 * period), f(lab.phase_lost(4e3, 1.5 * period), 1) + "\u00b0",                 # 1
                   mv(v(RESULT["sampling"]["mean_output_above_reference"])),                           # 2
                   f"{(100e3 - 70e3) / 1e3:.0f} kHz",                                                   # 3
                   f(lab.bilinear(lab.Shape(0.02 / (2.0 * math.pi * 1.0)), 1.0).b[0], 2)]               # 4
        difference = lab.bilinear(lab.Shape(0.02 / (2.0 * math.pi)), 1.0)
        self.assertEqual((difference.name, difference.b[0], difference.b[1], difference.a[0]), ("1P1Z", difference.b[1], difference.b[0], -1.0))
        # 5: from the margins as the lesson prints them, cut after one decimal ("about")
        answers += [f(math.floor(10.0 * 10.0 ** (round(v(RESULT[name]["exact_sampled_loop"]["gain_margin"]), 1) / 20.0)) / 10.0, 1) for name in ("naive", "redesigned")]
        self.assertEqual(answers, ["30 " + MU + "s", "43.2\u00b0", "9.9 mV", "30 kHz", "0.01", "1.2", "3.3"])
        for answer in answers:
            self.assertIn(answer, en, answer)
            self.assertIn(answer, zh, answer)
        # The loop gain is proportional to the input voltage and inversely to the ramp.
        base = abs(lab.simple_loop(lab.shape_of(lab.analogue_design()), 0.0)(2j * math.pi * 1e3))
        higher = cc.Plant(v_in=30.0)
        self.assertAlmostEqual(abs(cc.loop_gain(higher, lab.analogue_design(), 2j * math.pi * 1e3)) / base, 30.0 / 24.0, delta=0.02)
        self.assertAlmostEqual(abs(cc.loop_gain(cc.Plant(), lab.analogue_design(), 2j * math.pi * 1e3, ramp=1.0)) / base, 2.0, places=9)

    # ---- the figures
    def test_figures_show_the_numbers_of_the_lab(self):
        timing, step = RESULT["timing"], RESULT["load_step"]
        shown = {
            "k5-timing": [us(v(timing["computation"])), us(v(timing["modulator"])), us(v(timing["total"])), us(v(timing["total"]), 1),
                          us(lab.timing_example()["edges"][2], 1)],
            "k5-sampling": [mv(v(reads("start of the period")["reads"])), mv(v(reads("middle of the on-time")["reads"])),
                            f(v(RESULT["sampling"]["not_locked"]["alias_frequency"]) / 1e3, 1, "kHz")],
            "k5-discrete": [f(v(differs(10e3)["magnitude_difference"]), 1, "dB"), deg(v(differs(10e3)["phase_difference"])),
                            f(v(differs(40e3)["magnitude_difference"]), 1, "dB"), deg(v(differs(40e3)["phase_difference"]))],
            "k5-load-step": [mv(v(step[name]["dip"])) for name in lab.LOOPS],
        }
        for name, strings in shown.items():
            for tail in TAILS:
                content = re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / f"{name}{tail}").read_text(encoding="utf-8"))
                for string in strings:
                    self.assertIn(string, content, f"{name}{tail}: {string}")

    def test_every_frame_of_the_delay_figure_shows_what_the_lab_computes(self):
        data = self.manifest("k5-delay")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.DELAYS))
        self.assertEqual(data["default"], lab.DELAYS.index(1.5))
        self.assertEqual(lab.DELAYS[data["default"]], RESULT["timing"]["total_in_periods"])   # the default step is the timing of the lesson
        verdicts = {"stable": ("stable", "\u7a33\u5b9a"), "unstable": ("unstable", "\u4e0d\u7a33\u5b9a")}
        for periods, step in zip(lab.DELAYS, data["steps"]):
            row = delay_row(periods)
            lost, margin = deg(v(row["phase_lost"])), deg(v(row["phase_margin"]))
            self.assertAlmostEqual(v(row["delay"]), periods * lab.PLANT.period, places=15)
            self.assertAlmostEqual(v(row["phase_lost"]), 360.0 * v(RESULT["analogue"]["crossover"]) * v(row["delay"]), places=9)
            self.assertEqual(step["value"], {"en": f"{periods:.1f} periods", "zh-CN": f"{periods:.1f} \u4e2a\u5468\u671f"})
            for index, language in enumerate(("en", "zh-CN")):
                self.assertEqual([readout["value"][language] for readout in step["readouts"]], [lost, margin, verdicts[row["verdict"]][index]])
            self.assertIn(f(v(row["phase_lost"]), 1), step["alt"]["en"])
            self.assertIn(row["verdict"], step["alt"]["en"])
            self.assertIn(margin, step["alt"]["zh-CN"])
            for file, content in self.frame_texts("k5-delay", step).items():
                index = 1 if ".zh-CN" in file else 0
                for string in (lost, margin, verdicts[row["verdict"]][index], step["value"]["zh-CN" if index else "en"], us(v(row["delay"]))):
                    self.assertIn(string, content, f"{file}: {string}")
        # The default step shows the numbers of the worked example.
        self.assertEqual((deg(v(delay_row(1.5)["phase_lost"])), deg(v(delay_row(1.5)["phase_margin"]))),
                         (deg(v(RESULT["delay"]["phase_lost_at_crossover"])), deg(v(RESULT["delay"]["phase_margin_left"]))))

    def test_the_curves_of_the_load_step_are_the_simulations(self):
        for name in lab.LOOPS:
            response, row = lab.step_response(name), RESULT["load_step"][name]
            # (the dip of the analogue loop is quoted at a step size of zero, a tenth of a millivolt below its curve)
            self.assertAlmostEqual(response["level"] - min(response["v_out"]), v(row["dip"]), delta=0.1e-3 if name == "analogue" else 1e-12)
            self.assertLess(1e3 * v(row["dip"]), 160.0)        # inside the axes of the figure
            self.assertLess(1e3 * v(row["overshoot"]), 60.0)
            self.assertLess(v(row["recovery"]), 2.5e-3)

    # ---- one design, and the lesson that follows
    def test_the_lab_agrees_with_the_other_labs_of_the_converter(self):
        cell = switching_cell.analyse(simulate=False)
        self.assertAlmostEqual(v(cell["buck"]["output_voltage"]), v(RESULT["plant"]["v_out"]), places=12)
        self.assertAlmostEqual(v(cell["buck"]["inductor_current"]), v(RESULT["load_step"]["current_before"]), places=12)
        self.assertEqual(v(cell["inputs"]["frequency"]), v(RESULT["plant"]["switching_frequency"]))
        shared = cc.Plant()
        self.assertEqual((v(RESULT["plant"]["resonance"]), v(RESULT["plant"]["esr_zero"])), (shared.resonance, shared.esr_zero))
        found = cc.margins(lambda s: cc.loop_gain(shared, cc.design_type3(shared, 10e3), s))
        self.assertAlmostEqual(found["phase_margin"], v(RESULT["analogue"]["phase_margin"]), places=9)
        self.assertAlmostEqual(found["phase_margin"], v(delay_row(0.0)["phase_margin"]), places=9)

    def test_the_delay_is_the_one_the_lesson_on_the_dq_current_loop_uses(self):
        """That lesson states that a digital controller acts 1.5 switching periods late and estimates the margin of its
        loop as 90 degrees less 360 degrees x crossover x 1.5 periods: the same delay and the same phase as here."""
        self.assertEqual(RESULT["timing"]["total_in_periods"], 1.5)
        following = (ROOT / "curriculum/power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md").read_text(encoding="utf-8")
        self.assertIn("1.5\\,T_{sw}", following)
        self.assertIn("360^\\circ \\cdot f_c \\cdot 1.5\\,T_{sw}", following)
        # A crossover at a twentieth of the switching frequency costs 27 degrees in both lessons.
        self.assertAlmostEqual(v(RESULT["delay"]["phase_lost_at_digital_crossover"]), 360.0 * (1.0 / 20.0) * 1.5, places=9)
        self.assertIn("dq-frame-and-current-loop.md", self.text())
        self.assertIn("dq-frame-and-current-loop.zh-CN.md", self.text(language="zh-CN"))


if __name__ == "__main__":
    unittest.main()
