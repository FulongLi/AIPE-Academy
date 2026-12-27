"""The lesson "Frequency control: inertia, droop and bringing the frequency back" (Power Systems, lesson 13): every
number taught is computed by its lab from the running design, the statements the lesson makes about those numbers
hold, every frame of the interactive figure shows what the lab computes for its step, and the lab keeps its contract."""
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f, v

import network_design as nd  # noqa: E402
import ps_frequency as lab  # noqa: E402
import ps13_frequency as figures  # noqa: E402

SCRIPT = "labs/power-systems/ps_frequency.py"


class FrequencyControl(course.LessonChecks, unittest.TestCase):
    SLUG = "frequency-control-and-droop"
    FOLDER = "curriculum/power-systems/dynamics-and-stability"
    MODULE = "ps.grid-control"
    FIGURES = figures
    INTERACTIVE = ("ps13-inertia",)
    # The design: G of 60 kVA and 48 kW, an inertia constant of 1.0 s, a governor lag of 0.5 s, 50 Hz; 30 kW before
    # the step of 10 kW. (The droop of 4 % and the range of the variation, to 6 s, are single digits.)
    GIVEN = ["60", "1.0", "48", "0.5", "50", "30", "10"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def quoted(self) -> list[str]:
        r, sim, rows = self.r, self.r["simulation"], self.r["against_inertia"]
        return [
            f(v(r["first_rate"]), 2, "Hz/s"), f(v(r["unit"]["droop_gain"]) / 1e3, 0, "kW/Hz"),
            f(v(r["steady"]["deviation"]), 2, "Hz"), f(v(r["steady"]["frequency"]), 2, "Hz"),
            f(v(sim["time_of_lowest"]), 2, "s"), f(v(sim["lowest_frequency"]), 2, "Hz"),
            f(v(sim["energy_from_rotor"]) / 1e3, 2, "kJ"),
            f(v(rows[0]["first_rate"]), 2, "Hz/s"), f(v(rows[0]["lowest_frequency"]), 2, "Hz"),
            f(v(rows[-1]["first_rate"]), 2, "Hz/s"), f(v(rows[-1]["lowest_frequency"]), 2, "Hz"), f(v(rows[-1]["time_of_lowest"]), 2, "s"),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.G_RATING, nd.G_POWER_FACTOR * nd.G_RATING, nd.G_INERTIA_CONSTANT, nd.G_DROOP, nd.G_GOVERNOR_LAG, nd.FREQUENCY,
                          nd.ISLAND_LOAD, nd.ISLAND_STEP], [60e3, 48e3, 1.0, 0.04, 0.5, 50.0, 30e3, 10e3])
        inputs = self.r["inputs"]
        self.assertEqual([v(inputs[key]) for key in ("inertia_constant", "load", "step", "droop", "governor_lag", "frequency")],
                         [nd.G_INERTIA_CONSTANT, nd.ISLAND_LOAD, nd.ISLAND_STEP, nd.G_DROOP, nd.G_GOVERNOR_LAG, nd.FREQUENCY])
        self.assertEqual((lab.INERTIA_CONSTANTS[0], lab.INERTIA_CONSTANTS[-1], len(lab.INERTIA_CONSTANTS)), (0.5, 6.0, 8))
        self.assertIn(nd.G_INERTIA_CONSTANT, lab.INERTIA_CONSTANTS)
        source = (course.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|\(0\.5, 1\.0|list|\[)", source, flags=re.M), "a lab restates no parameter of the network")

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        r = self.r
        self.assertEqual(f(-v(r["first_rate"]), 1, "Hz/s"), "4.2 Hz/s")
        self.assertEqual(f(-v(r["steady"]["deviation"]), 2, "Hz"), "0.42 Hz")
        self.assertEqual(self.quoted(), ["\u22124.17 Hz/s", "24 kW/Hz", "\u22120.42 Hz", "49.58 Hz", "0.41 s", "48.97 Hz", "2.48 kJ",
                                         "\u22128.33 Hz/s", "48.58 Hz", "\u22120.69 Hz/s", "49.49 Hz", "1.41 s"])

    # ---- the statements the lesson makes
    def test_statements_of_the_lesson(self):
        r, sim = self.r, self.r["simulation"]
        # The two closed forms by hand: -step f0 / (2 H S) and -droop f0 step / P_rated.
        self.assertAlmostEqual(v(r["first_rate"]), -10e3 * 50.0 / (2.0 * 1.0 * 60e3), places=12)
        self.assertAlmostEqual(v(r["steady"]["deviation"]), -0.04 * 50.0 * 10e3 / 48e3, places=12)
        self.assertAlmostEqual(v(r["unit"]["droop_gain"]), 48e3 / (0.04 * 50.0), places=9)
        self.assertEqual(v(r["unit"]["droop_in_hertz"]), 2.0)
        # The kinetic energy is H times the rating: the 60 kJ of the generator lesson.
        self.assertEqual(v(r["unit"]["kinetic_energy"]), 60e3)
        # The simulation agrees with both closed forms, and every check of the lab holds.
        self.assertAlmostEqual(v(sim["simulated_first_rate"]), v(r["first_rate"]), delta=1e-4)
        self.assertAlmostEqual(v(sim["final_frequency"]), v(r["steady"]["frequency"]), delta=1e-3)
        self.assertTrue(all(r["checks"].values()))
        self.assertEqual(len(r["checks"]), 8)
        self.assertEqual((sim["method"], v(sim["time_step"])), ("classical fourth-order Runge-Kutta, fixed step", 1e-3))
        # "The frequency is lowest at the moment the mechanical power meets the load."
        self.assertAlmostEqual(v(sim["power_at_lowest"]), 40e3, delta=10.0)
        # The energy the rotor gave up is the inertia times the fall, and the shaded area of Figure 2.
        self.assertAlmostEqual(v(sim["energy_from_rotor"]), 2.0 * 1.0 * 60e3 / 50.0 * -v(sim["lowest_deviation"]), places=6)
        run = lab.simulate()
        k = round(v(sim["time_of_lowest"]) / 1e-3)
        area = sum((40e3 - 0.5 * (a + b)) * 1e-3 for a, b in zip(run["mechanical_power"][:k], run["mechanical_power"][1:k + 1]))
        self.assertAlmostEqual(area, v(sim["energy_from_rotor"]), delta=1.0)
        # The 2.48 kJ is the energy by the linearised equation; the kinetic energy itself, which goes with the square of the
        # speed, has fallen by a little less: 2.46 kJ.
        exact = 60e3 * (1.0 - (v(sim["lowest_frequency"]) / 50.0) ** 2)
        self.assertAlmostEqual(v(sim["energy_from_rotor_exact"]), exact, places=6)
        self.assertEqual((f(v(sim["energy_from_rotor"]) / 1e3, 2), f(v(sim["energy_from_rotor_exact"]) / 1e3, 2)), ("2.48", "2.46"))
        for language, phrase in (("en", "linearised about 50 Hz"), ("zh-CN", "在 50 Hz 附近线性化")):
            self.assertIn(phrase, self.text(language=language))
        self.assertIn("by the linearised equation", self.text())
        self.assertIn("按线性化的方程", self.text(language="zh-CN"))
        # With 6 s the 49.49 Hz is the lowest point, reached after 1.41 s; the frequency then settles at 49.58 Hz like every case.
        last = r["against_inertia"][-1]
        self.assertEqual((f(v(last["lowest_frequency"]), 2), f(v(last["time_of_lowest"]), 2), f(v(last["steady_frequency"]), 2), f(v(last["final_frequency"]), 2)),
                         ("49.49", "1.41", "49.58", "49.58"))
        self.assertIn("is lowest after 1.41 s at 49.49 Hz and then settles at 49.58 Hz", self.text())
        self.assertIn("1.41 s 后到达最低点 49.49 Hz，随后稳定在 49.58 Hz", self.text(language="zh-CN"))
        # An independent integration (explicit Euler with a step a hundred times smaller) gives the same lowest point.
        deviation, power, lowest, dt = 0.0, 30e3, 0.0, 1e-5
        for _ in range(round(1.0 / dt)):
            deviation, power = deviation + dt * (power - 40e3) / 2400.0, power + dt * (30e3 - 24e3 * deviation - power) / 0.5
            lowest = min(lowest, deviation)
        self.assertAlmostEqual(lowest, v(sim["lowest_deviation"]), delta=2e-4)
        # The lowest point lies well below the steady value: the governor answers late.
        self.assertGreater(v(sim["lowest_over_steady"]), 2.0)
        self.assertLess(v(sim["damping_ratio"]), 1.0)
        # "The steady value is the same in every case"; more inertia: slower, shallower, later.
        rows = r["against_inertia"]
        self.assertEqual({v(row["steady_frequency"]) for row in rows}, {v(r["steady"]["frequency"])})
        for a, b in zip(rows, rows[1:]):
            self.assertLess(v(a["first_rate"]), v(b["first_rate"]))
            self.assertLess(v(a["lowest_frequency"]), v(b["lowest_frequency"]))
            self.assertLess(v(a["time_of_lowest"]), v(b["time_of_lowest"]))
        self.assertEqual(rows[1]["lowest_frequency"], sim["lowest_frequency"])
        # The step stays within the rated power, so the missing limit of the prime mover does not matter here.
        self.assertLess(max(v(row["highest_power"]) for row in rows), 48e3)

    def test_sharing_between_two_units(self):
        # One unit alone: the whole step and the deviation of the lesson.
        alone = lab.droop_share(10e3, [(48e3, 0.04)])
        self.assertAlmostEqual(v(alone["deviation"]), v(self.r["steady"]["deviation"]), places=12)
        self.assertAlmostEqual(v(alone["shares"][0]["power"]), 10e3, places=9)
        # Equal droops: in proportion to the ratings.
        equal = lab.droop_share(10e3, [(48e3, 0.04), (24e3, 0.04)])
        self.assertAlmostEqual(v(equal["shares"][0]["power"]) / v(equal["shares"][1]["power"]), 2.0, places=12)
        with self.assertRaises(ValueError):
            lab.droop_share(10e3, [(48e3, 0.0)])

    def test_try_it_and_answers(self):
        r = self.r
        # Prediction: twice the governor lag changes the lowest point only.
        slow = lab.analyse(governor_lag=1.0, sweep=False)
        self.assertEqual(slow["first_rate"], r["first_rate"])
        self.assertEqual(slow["steady"], r["steady"])
        self.assertLess(v(slow["simulation"]["lowest_frequency"]), v(r["simulation"]["lowest_frequency"]) - 0.3)
        self.assertGreater(v(slow["simulation"]["time_of_lowest"]), v(r["simulation"]["time_of_lowest"]))
        four = lab.analyse(inertia_constant=4.0, sweep=False)
        self.assertEqual(four["simulation"]["lowest_frequency"], r["against_inertia"][5]["lowest_frequency"])
        # Answers 1 to 5.
        small = lab.analyse(step=6e3, sweep=False)
        wide = lab.analyse(droop=0.05, sweep=False)
        pair = lab.droop_share(10e3, [(48e3, 0.04), (30e3, 0.03)])
        double = lab.analyse(inertia_constant=2.0, sweep=False)
        answers = [f(v(small["first_rate"]), 2, "Hz/s"), f(v(small["steady"]["deviation"]), 2, "Hz"),
                   f(v(wide["unit"]["droop_in_hertz"]), 1, "Hz"), f(v(wide["unit"]["droop_gain"]) / 1e3, 1, "kW/Hz"), f(v(wide["steady"]["deviation"]), 2, "Hz"),
                   f(v(wide["first_rate"]), 2, "Hz/s"),
                   f(0.03 * 50.0, 1, "Hz"), f(v(pair["shares"][1]["gain"]) / 1e3, 0, "kW/Hz"), f(v(pair["shares"][0]["gain"]) / 1e3, 0, "kW/Hz"),
                   f(v(pair["shares"][0]["power"]) / 1e3, 2, "kW"), f(v(pair["shares"][1]["power"]) / 1e3, 2, "kW"), f(v(pair["deviation"]), 3, "Hz"),
                   f(v(double["first_rate"]), 2, "Hz/s"), f(v(double["simulation"]["lowest_frequency"]), 2, "Hz"),
                   f(v(double["simulation"]["time_of_lowest"]), 2, "s"), f(v(double["steady"]["frequency"]), 2, "Hz"),
                   f(-v(r["steady"]["deviation"]), 2, "Hz"), f(v(r["unit"]["load_after_step"]) / 1e3, 0, "kW")]
        self.assertEqual(answers, ["\u22122.50 Hz/s", "\u22120.25 Hz", "2.5 Hz", "19.2 kW/Hz", "\u22120.52 Hz", "\u22124.17 Hz/s",
                                   "1.5 Hz", "20 kW/Hz", "24 kW/Hz", "5.45 kW", "4.55 kW", "\u22120.227 Hz",
                                   "\u22122.08 Hz/s", "49.23 Hz", "0.63 s", "49.58 Hz", "0.42 Hz", "40 kW"])
        for language in ("en", "zh-CN"):
            for string in answers:
                self.assertIn(string, self.text(language=language))
        # Answer 4: "the first rate halves"; answer 5: a set-point raised by the step lifts the line by the deviation.
        self.assertAlmostEqual(v(double["first_rate"]), v(r["first_rate"]) / 2.0, places=12)
        self.assertAlmostEqual(v(pair["shares"][0]["power"]) + v(pair["shares"][1]["power"]), 10e3, places=9)
        self.assertAlmostEqual(nd.ISLAND_STEP / v(r["unit"]["droop_gain"]), -v(r["steady"]["deviation"]), places=12)

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["against_inertia"]
        values = [f"{value:.1f} s" for value in lab.INERTIA_CONSTANTS]
        wanted = []
        for row, value in zip(rows, values):
            readouts = [f(v(row["first_rate"]), 2, "Hz/s"), f(v(row["lowest_frequency"]), 2, "Hz"), f(v(row["time_of_lowest"]), 2, "s")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": readouts + [f"H = {value}", f(v(row["steady_frequency"]), 2, "Hz")]})
            # What a row says is the closed form for its inertia constant.
            self.assertAlmostEqual(v(row["first_rate"]), -10e3 * 50.0 / (2.0 * v(row["inertia_constant"]) * 60e3), places=12)
            self.assertAlmostEqual(v(row["time_at_first_rate_to_steady"]), 0.1 * v(row["inertia_constant"]), places=12)
        self.frames_show("ps13-inertia", values, wanted)
        data = self.manifest("ps13-inertia")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "1.0 s")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.INERTIA_CONSTANTS))
        for step in data["steps"]:
            self.assertTrue(all(len(readout["value"]["en"]) <= 24 for readout in step["readouts"]))
        # No frame leaves the plot: the lowest frequency of the smallest inertia lies inside the fixed range.
        self.assertGreater(v(rows[0]["lowest_frequency"]), figures.FREQUENCY_RANGE[0] + 0.1)
        self.assertLess(nd.FREQUENCY, figures.FREQUENCY_RANGE[1])
        # The frames differ visibly: from one step to the next the lowest point rises and moves to the right.
        for a, b in zip(rows, rows[1:]):
            self.assertGreater(v(b["lowest_frequency"]) - v(a["lowest_frequency"]), 0.03)
            self.assertGreater(v(b["time_of_lowest"]) - v(a["time_of_lowest"]), 0.09)

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"])
        for name in ("ps13-step.svg", "ps13-step.zh-CN.narrow.svg"):
            for string in ("\u22124.17 Hz/s", "48.97 Hz", "0.41 s", "49.58 Hz", "0.42 Hz", "30 kW", "10 kW"):
                self.assertIn(string, strip(name), name)
        for name in ("ps13-balance.svg", "ps13-balance.zh-CN.narrow.svg"):
            for string in ("2.48 kJ", "60 kJ", "0.41 s"):
                self.assertIn(string, strip(name), name)
        for name in ("ps13-droop.svg", "ps13-droop.zh-CN.narrow.svg"):
            for string in ("4 %", "2 Hz", "48 kW", "24 kW", "0.42 Hz", "49.58 Hz"):
                self.assertIn(string, strip(name), name)
        for name in ("ps13-loop.svg", "ps13-loop.zh-CN.narrow.svg"):
            for string in ("K = 24 kW/Hz", "T = 0.5 s", "H = 1.0 s", "60 kVA", "1 ms"):
                self.assertIn(string, strip(name), name)
        # The trace the figures draw is the simulation of the lab: its lowest point is the one the lab reports.
        frequency = figures.trace(nd.G_INERTIA_CONSTANT)[0]
        self.assertAlmostEqual(min(value for _, value in frequency), v(self.r["simulation"]["lowest_frequency"]), delta=1e-4)
        # The key picture shows the whole curve: its range holds the lowest point of the design.
        self.assertIn("(48.8, 50.1)", (course.ROOT / "scripts/lesson_figures/ps13_frequency.py").read_text(encoding="utf-8"))
        self.assertGreater(v(self.r["simulation"]["lowest_frequency"]), 48.8)
        # Every figure says that its data are assumed or that it is no measurement, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)

    def test_the_lesson_says_what_the_model_leaves_out(self):
        en, zh = self.text(), self.text(language="zh-CN")
        for string in ("no load damping", "no protection and no limits", "fourth-order Runge-Kutta method with a fixed step of 1 ms",
                       "the design has 1.0 s", "drawn and not simulated", "this lesson uses none of its numbers"):
            self.assertIn(string, en)
        for string in ("没有负载阻尼", "没有保护，也没有限幅", "四阶龙格-库塔法、1 ms 的固定步长", "课程设计取 1.0 s", "只画图，不仿真", "不使用其中的任何数值"):
            self.assertIn(string, zh)
        # The swing equation is built on, not derived again; the lessons it builds on are linked in both editions.
        for tail, text in ((".md", en), (".zh-CN.md", zh)):
            for target in ("swing-equation-and-equal-area-criterion", "../machines-and-transformers/synchronous-generator-in-the-network",
                           "../../foundations/signals/feedback-loop-gain-and-stability-margins"):
                self.assertIn(f"]({target}{tail})", text)
        self.assertNotIn(".md)", zh.replace(".zh-CN.md)", ""))
        self.assertTrue((course.ROOT / "curriculum/foundations/signals/feedback-loop-gain-and-stability-margins.zh-CN.md").is_file())


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, SCRIPT, ["--step", "30e3"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "numerical-simulation")
        self.assertEqual(len(result["against_inertia"]), len(lab.INERTIA_CONSTANTS))
        self.assertEqual(len(result["trace"]["time"]["value"]), 101)
        for bad in (["--inertia-constant", "0"], ["--inertia-constant", "nan"], ["--step=-1e3"], ["--droop", "0"], ["--governor-lag", "0"],
                    ["--time-step", "0.1"], ["--duration", "2"], ["--load=-5"]):
            failed = course.run_cli(SCRIPT, *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)
        for good in (["--inertia-constant", "4", "--no-sweep"], ["--governor-lag", "1.0", "--no-sweep"]):
            self.assertEqual(course.run_cli(SCRIPT, *good).returncode, 0, good)

    def test_the_closed_form_is_the_solution_of_the_model(self):
        # At time zero the deviation is zero, long after the step it is the steady deviation, and where the two roots
        # of the model coincide the lab says that it has no closed form.
        self.assertAlmostEqual(lab.closed_form(0.0, 10e3, 2400.0, 24e3, 0.5), 0.0, places=12)
        self.assertAlmostEqual(lab.closed_form(40.0, 10e3, 2400.0, 24e3, 0.5), -10.0 / 24.0, places=9)
        self.assertIsNone(lab.closed_form(1.0, 10e3, 4.0 * 0.5 * 24e3, 24e3, 0.5))
        self.assertTrue(math.isclose(lab.first_rate(10e3, 1.0), -25.0 / 6.0))
        self.assertTrue(math.isclose(lab.steady_deviation(10e3, 48e3, 0.04), -5.0 / 12.0))


if __name__ == "__main__":
    unittest.main()
