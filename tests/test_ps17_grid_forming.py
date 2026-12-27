"""The lesson "Grid-forming converters: droop and virtual inertia" (Power Systems, lesson 17): every number taught is
computed by its lab from the running design, the statements the lesson makes about those numbers hold, every frame of
the interactive figure shows what the lab computes for its step, and the lab keeps its contract."""
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f, v

import network_design as nd  # noqa: E402
import ps_frequency as frequency_lab  # noqa: E402
import ps_grid_forming as lab  # noqa: E402
import ps17_grid_forming as figures  # noqa: E402

SCRIPT = "labs/power-systems/ps_grid_forming.py"
DEGREE = "\u00b0"
OHM = "\u03a9"


def ms(seconds: float) -> str:
    return f(1e3 * seconds, 0, "ms")


class GridFormingConverters(course.LessonChecks, unittest.TestCase):
    SLUG = "grid-forming-converters"
    FOLDER = "curriculum/power-systems/modern-grids"
    MODULE = "ps.grid-converters"
    FIGURES = figures
    INTERACTIVE = ("ps17-inertia",)
    # The design: the inverter's inductor of 2.5 mH, 50 Hz, 10 kW rated (and the 10 kW step of the generator set), the
    # assumed current limit of 1.2 pu, the governor lag of 0.5 s (and 0.5 s as a step of the variation). The droop of
    # 4 %, the virtual inertia constant of 2 s, the load of 5 kW and its step of 3 kW are single digits.
    GIVEN = ["2.5", "50", "10", "1.2", "0.5"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def row(self, inertia_constant: float) -> dict:
        return next(row for row in self.r["against_inertia"] if v(row["inertia_constant"]) == inertia_constant)

    def quoted(self) -> list[str]:
        r, s, g = self.r, self.r["sources"], self.r["generator_set"]
        return [
            f(v(s["reactance"]), 3, OHM), f(v(s["current_after"]), 1, "A"), f(v(s["current_before"]), 1, "A"),
            f(v(s["angle_before"]), 2) + DEGREE, f(v(s["angle_after"]), 2) + DEGREE, f(v(s["current_source_voltage_after"]), 3, "pu"),
            f(v(s["terminal_voltage_after"]), 3, "pu"),
            f(v(s["fault"]["prospective_current"]), 0, "A"), f(v(s["fault"]["prospective_on_rating"]), 1), f(v(s["fault"]["limited_current"]), 1, "A"),
            f(v(self.row(0.5)["first_rate"]), 2, "Hz/s"), ms(v(self.row(0.5)["time_constant"])),
            f(v(self.row(5.0)["first_rate"]), 2, "Hz/s"), ms(v(self.row(5.0)["time_constant"])),
            f(v(g["lowest_frequency"]), 2, "Hz"), f(v(g["time_of_lowest"]), 2, "s"), f(v(g["steady_frequency"]), 2, "Hz"), f(v(g["lowest_over_steady"]), 2),
            f(v(r["converter"]["rating"]) / 1e3, 2, "kVA"), f(v(r["droop"]["gain"]) / 1e3, 0, "kW/Hz"),
            f(v(r["steady"]["deviation"]), 2, "Hz"), f(v(r["steady"]["frequency"]), 2, "Hz"), f(v(r["first_rate"]), 2, "Hz/s"),
            ms(v(r["fall"]["time_constant"])), f(v(r["converter"]["rated_current"]), 2, "A"),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.CONVERTER_POWER, nd.CONVERTER_DROOP, nd.VIRTUAL_INERTIA, nd.CONVERTER_ISLAND_LOAD, nd.CONVERTER_ISLAND_STEP, nd.FREQUENCY,
                          nd.CONVERTER_CURRENT_LIMIT, nd.INVERTER.l_phase, nd.INVERTER.v_ll_rms], [10e3, 0.04, 2.0, 5e3, 3e3, 50.0, 1.2, 2.5e-3, 400.0])
        self.assertAlmostEqual(nd.converter_rating(), 10e3 / 0.9, places=9)
        inputs = self.r["inputs"]
        self.assertEqual([v(inputs[key]) for key in ("inertia_constant", "load", "step", "droop", "frequency")],
                         [nd.VIRTUAL_INERTIA, nd.CONVERTER_ISLAND_LOAD, nd.CONVERTER_ISLAND_STEP, nd.CONVERTER_DROOP, nd.FREQUENCY])
        # The interactive figure is the plan's: seven steps from 0 to 5 s, the design's 2 s among them.
        self.assertEqual((lab.INERTIA_CONSTANTS[0], lab.INERTIA_CONSTANTS[-1], len(lab.INERTIA_CONSTANTS)), (0.0, 5.0, 7))
        self.assertIn(nd.VIRTUAL_INERTIA, lab.INERTIA_CONSTANTS)
        source = (course.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|\(0\.0, 0\.5|list|\[)", source, flags=re.M), "a lab restates no parameter of the network")

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        r = self.r
        # The plan: a step of 3 kW settles 0.6 Hz low with a droop of 4 %, and falls at first at 3.4 Hz/s with H = 2 s.
        self.assertEqual(f(-v(r["steady"]["deviation"]), 1, "Hz"), "0.6 Hz")
        self.assertEqual(f(-v(r["first_rate"]), 1, "Hz/s"), "3.4 Hz/s")
        self.assertEqual(self.quoted(), ["0.785 \u03a9", "11.5 A", "7.2 A", "1.41\u00b0", "2.25\u00b0", "0.625 pu", "0.999 pu", "294 A", "18.3", "19.2 A",
                                         "\u221213.50 Hz/s", "44 ms", "\u22121.35 Hz/s", "444 ms", "48.97 Hz", "0.41 s", "49.58 Hz", "2.48",
                                         "11.11 kVA", "5 kW/Hz", "\u22120.60 Hz", "49.40 Hz", "\u22123.38 Hz/s", "178 ms", "16.04 A"])

    # ---- the statements the lesson makes
    def test_statements_of_the_lesson(self):
        r, fall = self.r, self.r["fall"]
        rating = 10e3 / 0.9
        # The closed forms by hand: -step f0 / (2 H S), -droop f0 step / P_rated, 2 H S / (f0 K).
        self.assertAlmostEqual(v(r["first_rate"]), -3e3 * 50.0 / (2.0 * 2.0 * rating), places=12)
        self.assertAlmostEqual(v(r["steady"]["deviation"]), -0.04 * 50.0 * 3e3 / 10e3, places=12)
        self.assertAlmostEqual(v(r["droop"]["gain"]), 10e3 / (0.04 * 50.0), places=9)
        self.assertEqual(v(r["droop"]["droop_in_hertz"]), 2.0)
        self.assertAlmostEqual(v(fall["time_constant"]), 2.0 * 2.0 * rating / (50.0 * 5e3), places=12)
        # The functions are those of the frequency lesson: the swing equation is not derived again.
        self.assertEqual(v(r["first_rate"]), frequency_lab.first_rate(3e3, 2.0, nd.converter_rating()))
        self.assertEqual(v(r["steady"]["deviation"]), frequency_lab.steady_deviation(3e3, 10e3, 0.04))
        self.assertTrue(all(r["checks"].values()))
        self.assertEqual(len(r["checks"]), 9)
        # "The fall is of first order, so the lowest point is the settled value": the trace falls and never passes below.
        trace = r["trace"]["frequency"]["value"]
        self.assertTrue(all(a >= b for a, b in zip(trace, trace[1:])))
        self.assertGreaterEqual(min(trace), v(r["steady"]["frequency"]))
        self.assertEqual(fall["lowest_frequency"], r["steady"]["frequency"])
        self.assertEqual(v(fall["lowest_over_steady"]), 1.0)
        self.assertAlmostEqual(trace[-1], v(r["steady"]["frequency"]), delta=1e-4)
        # After one time constant the fall has covered 1 - 1/e of the way.
        self.assertAlmostEqual(lab.deviation(v(fall["time_constant"])), -0.6 * (1.0 - math.exp(-1.0)), places=12)
        # An independent integration (explicit Euler with a small step) gives the same curve.
        x, dt, m = 0.0, 1e-5, 2.0 * 2.0 * rating / 50.0
        for k in range(1, 50001):
            x += dt * (-3e3 - 5e3 * x) / m
            if k % 10000 == 0:
                self.assertAlmostEqual(x, lab.deviation(k * dt), delta=1e-4)
        # "Droop alone makes the frequency jump with the load": without virtual inertia there is no slope, and the value is there at once.
        none = lab.analyse(inertia_constant=0.0, sweep=False)
        self.assertTrue(none["fall"]["steps_at_once"])
        self.assertIsNone(v(none["first_rate"]))
        self.assertEqual(v(none["fall"]["time_constant"]), 0.0)
        self.assertEqual(none["trace"]["frequency"]["value"][0], 50.0)
        self.assertTrue(all(value == v(none["steady"]["frequency"]) for value in none["trace"]["frequency"]["value"][1:]))
        self.assertEqual(none["steady"], r["steady"])
        # The voltage source at the load step: the currents at 400 V and unity power factor, and the angle of E against the terminals.
        s = r["sources"]
        self.assertAlmostEqual(v(s["current_before"]), 5e3 / (math.sqrt(3.0) * 400.0), places=12)
        self.assertAlmostEqual(v(s["current_after"]), 8e3 / (math.sqrt(3.0) * 400.0), places=12)
        self.assertAlmostEqual(v(s["reactance"]), 2.0 * math.pi * 50.0 * 2.5e-3, places=12)
        self.assertAlmostEqual(math.radians(v(s["angle_before"])), 5e3 * v(s["reactance"]) / 400.0 ** 2, delta=1e-5)   # P x / V^2 for a small angle
        self.assertAlmostEqual(math.radians(v(s["angle_after"])), 8e3 * v(s["reactance"]) / 400.0 ** 2, delta=1e-4)
        self.assertLess(v(s["current_after"]), v(r["converter"]["rated_current"]))
        # The current source: the same current into a resistance of five eighths leaves five eighths of the voltage.
        self.assertEqual(v(s["current_source_voltage_after"]), 5.0 / 8.0)
        self.assertEqual(v(s["current_source_power_after"]), 3125.0)
        # The fault: the phase voltage over the reactance, far above the assumed limit of the design.
        fault = s["fault"]
        self.assertAlmostEqual(v(fault["prospective_current"]), 400.0 / math.sqrt(3.0) / v(s["reactance"]), places=9)
        self.assertAlmostEqual(v(fault["limited_current"]), 1.2 * v(r["converter"]["rated_current"]), places=12)
        self.assertEqual(v(fault["limited_current"]), nd.design()["converter"]["fault_current"]["value"])
        self.assertGreater(v(fault["prospective_over_limit"]), 15.0)
        # The generator set is that of the frequency lesson, computed by its lab: it dips below where it settles.
        g, set_alone = r["generator_set"], frequency_lab.analyse(sweep=False)
        self.assertEqual(g["lowest_frequency"], set_alone["simulation"]["lowest_frequency"])
        self.assertEqual(g["steady_frequency"], set_alone["steady"]["frequency"])
        self.assertEqual((v(g["step"]), v(g["governor_lag"])), (nd.ISLAND_STEP, nd.G_GOVERNOR_LAG))
        self.assertAlmostEqual(v(g["lowest_over_steady"]), (50.0 - v(g["lowest_frequency"])) / (50.0 - v(g["steady_frequency"])), places=9)
        self.assertGreater(v(g["lowest_over_steady"]), 2.0)
        # Over the variation: the steady value is the same, more inertia gives a slower fall.
        rows = r["against_inertia"]
        self.assertEqual({v(row["steady_frequency"]) for row in rows}, {v(r["steady"]["frequency"])})
        self.assertEqual({v(row["lowest_frequency"]) for row in rows}, {v(r["steady"]["frequency"])})
        for a, b in zip(rows[1:], rows[2:]):
            self.assertLess(v(a["first_rate"]), v(b["first_rate"]))
            self.assertLess(v(a["time_constant"]), v(b["time_constant"]))
        self.assertEqual(self.row(nd.VIRTUAL_INERTIA)["time_constant"], r["fall"]["time_constant"])

    def test_the_set_point_the_sharing_and_the_held_voltage(self):
        r, s = self.r, self.r["sources"]
        en, zh = self.text(), self.text(language="zh-CN")
        # The set-point is the 5 kW the island carries before the step, so the frequency is 50 Hz there.
        self.assertEqual((v(r["droop"]["set_point"]), v(r["droop"]["frequency_at_set_point"])), (nd.CONVERTER_ISLAND_LOAD, nd.FREQUENCY))
        self.assertEqual(lab.deviation(0.0), 0.0)
        self.assertIn("$$P_{set}$$ is the 5 kW it carries before the step: the frequency is 50 Hz there, as in the frequency lesson", en)
        self.assertIn("$$P_{set}$$ 是阶跃前孤岛所带的 5 kW：此时频率为 50 Hz，与频率控制一课相同", zh)
        # Under f = f0 - (P - P_set) / K a source carries its set-point plus K times the fall: two sources with the
        # gains 5 and 15 kW/Hz and any set-points share a change of load of 8 kW as 2 kW and 6 kW.
        gains, sets, change = (5e3, 15e3), (5e3, 1e3), 8e3
        fall = change / sum(gains)
        carried = [p_set + k * fall for k, p_set in zip(gains, sets)]
        self.assertAlmostEqual(sum(carried), sum(sets) + change, places=9)
        self.assertEqual([round(c - p_set) for c, p_set in zip(carried, sets)], [2000, 6000])
        self.assertNotAlmostEqual(carried[0] / carried[1], gains[0] / gains[1], places=3)
        self.assertIn("each carries its set-point plus $$K$$, in W/Hz, times the fall, so they share a change of load in proportion to their gains", en)
        self.assertIn("每个电源承担自己的给定值加上 $$K$$（单位 W/Hz）乘以频率的下降量，所以它们按各自的增益分担负载的变化量", zh)
        self.assertNotIn("and each carries $$K$$", en)
        self.assertIn("set-point plus K times the fall", r["droop"]["law"])
        # The condition of the power-angle argument, and whose choice the droop law is.
        self.assertIn("The relation needs an inductive path between the source and its terminals, here the converter's own filter inductor of 2.5 mH. "
                      "The droop law is the designer's choice", en)
        self.assertIn("功角关系要求电源与端口之间有一条感性通路，这里就是变换器自己的 2.5 mH 滤波电感。下垂规律是设计者选定的", zh)
        # In the load-step comparison the source voltage E is held at nominal and the terminal voltage follows it.
        self.assertEqual((f(v(s["terminal_voltage_before"]), 3), f(v(s["terminal_voltage_after"]), 3)), ("1.000", "0.999"))
        self.assertAlmostEqual(v(s["terminal_voltage_after"]), math.cos(math.radians(v(s["angle_after"]))), places=12)
        self.assertIn("E, at nominal", s["held"])
        self.assertIn("holds $$E$$ at nominal and the terminal voltage follows, 0.999 pu after the step", en)
        self.assertIn("把 $$E$$ 维持在额定值，端电压随之而定，阶跃后为 0.999 pu", zh)

    def test_the_lesson_says_what_the_model_leaves_out(self):
        en, zh = self.text(), self.text(language="zh-CN")
        for string in ("it is no longer a voltage source: what happens then depends on its control and is not computed here", "at the assumed 1.2 pu",
                       "the design has 2 s", "The design holds no lag", "The model holds only inside the rated current", "taken as a resistance"):
            self.assertIn(string, en)
        for string in ("它不再是电压源：此时会怎样，取决于它的控制，本课不计算", "假设的 1.2 pu", "课程设计取 2 s", "课程设计没有给变换器的下垂设置滞后",
                       "这个模型只在额定电流以内成立", "负载取为电阻"):
            self.assertIn(string, zh)
        # The lessons it builds on are linked in both editions; no pair of sources is computed here.
        for tail, text in ((".md", en), (".zh-CN.md", zh)):
            for target in ("grid-following-converter-and-pll", "grid-codes-and-fault-ride-through", "../machines-and-transformers/synchronous-generator-in-the-network",
                           "../dynamics-and-stability/frequency-control-and-droop", "weak-grids-and-short-circuit-ratio", "low-inertia-systems"):
                self.assertIn(f"]({target}{tail})", text)
        self.assertNotIn(".md)", zh.replace(".zh-CN.md)", ""))
        for target in ("grid-following-converter-and-pll", "grid-codes-and-fault-ride-through"):
            self.assertTrue((course.ROOT / self.FOLDER / f"{target}.zh-CN.md").is_file())
        # The section of sources holds the one sentence and the last line.
        self.assertIn("## Sources\n\nThis lesson was developed from the lessons it builds on; no external source is reproduced or needed to follow it.\n\nPrevious: ", en)
        self.assertIn("## 参考资料\n\n本课由它所依据的各课推导而来；没有转载任何外部资料，学习本课也不需要外部资料。\n\n上一课：", zh)

    def test_try_it_and_answers(self):
        r = self.r
        # Prediction: with a droop of 2 % the gain doubles; the steady deviation and the time constant halve, the first rate and the currents stay.
        stiff = lab.analyse(droop=0.02, sweep=False)
        self.assertAlmostEqual(v(stiff["droop"]["gain"]), 2.0 * v(r["droop"]["gain"]), places=9)
        self.assertAlmostEqual(v(stiff["steady"]["deviation"]), v(r["steady"]["deviation"]) / 2.0, places=12)
        self.assertAlmostEqual(v(stiff["fall"]["time_constant"]), v(r["fall"]["time_constant"]) / 2.0, places=12)
        self.assertEqual(stiff["first_rate"], r["first_rate"])
        self.assertEqual(stiff["sources"], r["sources"])
        # Answers 1 to 4.
        large = lab.analyse(step=4e3, sweep=False)
        double = lab.analyse(inertia_constant=4.0, sweep=False)
        s = r["sources"]
        answers = [f(v(large["steady"]["deviation"]), 2, "Hz"), f(v(large["first_rate"]), 2, "Hz/s"),
                   f(v(double["first_rate"]), 2, "Hz/s"), ms(v(double["fall"]["time_constant"])), f(v(double["steady"]["frequency"]), 2, "Hz"),
                   f(v(s["current_source_voltage_after"]), 3, "pu"), f(v(s["current_source_power_after"]) / 1e3, 3, "kW"),
                   f(2.0 * v(s["reactance"]), 3, OHM), f(v(s["fault"]["prospective_current"]) / 2.0, 0, "A"), f(v(s["fault"]["limited_current"]), 1, "A")]
        self.assertEqual(answers, ["\u22120.80 Hz", "\u22124.50 Hz/s", "\u22121.69 Hz/s", "356 ms", "49.40 Hz", "0.625 pu", "3.125 kW", "1.571 \u03a9", "147 A", "19.2 A"])
        for language in ("en", "zh-CN"):
            for string in answers:
                self.assertIn(string, self.text(language=language))
        self.assertEqual(double["fall"]["time_constant"], self.row(4.0)["time_constant"])
        # Answer 3: five eighths of the voltage and of the current's power; answer 4: twice the inductance, half the current.
        self.assertAlmostEqual(400.0 / math.sqrt(3.0) / (2.0 * math.pi * 50.0 * 5e-3), v(s["fault"]["prospective_current"]) / 2.0, places=9)

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["against_inertia"]
        values = [f"{value:.1f} s" for value in lab.INERTIA_CONSTANTS]
        wanted = []
        for row, value in zip(rows, values):
            lowest, constant = f(v(row["lowest_frequency"]), 2, "Hz"), ms(v(row["time_constant"]))
            if row["steps_at_once"]:
                slope = {"en": "none: a step", "zh-CN": "没有：直接阶跃"}
            else:
                slope = dict.fromkeys(("en", "zh-CN"), f(v(row["first_rate"]), 2, "Hz/s"))
                # What a row says is the closed form for its inertia constant.
                self.assertAlmostEqual(v(row["first_rate"]), -3e3 * 50.0 / (2.0 * v(row["inertia_constant"]) * 10e3 / 0.9), places=12)
            self.assertAlmostEqual(v(row["time_constant"]), 2.0 * v(row["inertia_constant"]) * 10e3 / 0.9 / (50.0 * 5e3), places=12)
            wanted.append({"readouts": {language: [slope[language], constant, lowest] for language in ("en", "zh-CN")},
                           "drawn": [constant, lowest, f"H = {value}"]})
        self.frames_show("ps17-inertia", values, wanted)
        data = self.manifest("ps17-inertia")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "2.0 s")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.INERTIA_CONSTANTS))
        for step in data["steps"]:
            self.assertEqual(len(step["readouts"]), 3)
            self.assertTrue(all(len(readout["value"][language]) <= 24 for readout in step["readouts"] for language in ("en", "zh-CN")))
        # No frame leaves the plot, and the frames differ visibly: from one step to the next the time constant grows by 44 ms at least.
        self.assertGreater(v(rows[0]["steady_frequency"]), figures.FREQUENCY_RANGE[0] + 0.05)
        self.assertLess(nd.FREQUENCY, figures.FREQUENCY_RANGE[1])
        self.assertLess(4.0 * v(rows[-1]["time_constant"]), figures.WINDOW[1])
        for a, b in zip(rows, rows[1:]):
            self.assertGreater(v(b["time_constant"]) - v(a["time_constant"]), 0.044)

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"])
        for name in ("ps17-sources.svg", "ps17-sources.zh-CN.narrow.svg"):
            for string in ("0.785 \u03a9", "2.5 mH", "50 Hz"):
                self.assertIn(string, strip(name), name)
        for name in ("ps17-characteristic.svg", "ps17-characteristic.zh-CN.narrow.svg"):
            for string in ("5 kW", "8 kW", "7.2 A", "11.5 A", "0.625 pu", "19.2 A", "294 A", "18.3", "1.2 pu", "0.999 pu"):
                self.assertIn(string, strip(name), name)
            self.assertNotIn("pu 值", strip(name), name)
        self.assertIn("标幺值", strip("ps17-characteristic.zh-CN.svg"))
        for name in ("ps17-control.svg", "ps17-control.zh-CN.narrow.svg"):
            for string in ("K = 5 kW/Hz", "4 %", "178 ms", "H = 2 s", "11.11 kVA"):
                self.assertIn(string, strip(name), name)
        for name in ("ps17-inertia.svg", "ps17-inertia.zh-CN.narrow.svg"):
            for string in ("H = 2.0 s", "\u22123.38 Hz/s", "178 ms", "49.40 Hz", "3 kW"):
                self.assertIn(string, strip(name), name)
        # The title and the legend of the inertia figure are true in every frame, the one without inertia included:
        # there the frequency steps, and the legend names a tangent that stands upright, not a slope.
        for relative, content in outputs.items():
            if "/ps17-inertia." in relative and relative.endswith(".svg"):
                text = re.sub(r"\s", "", re.sub(r"<[^>]+>", "", content))
                if ".zh-CN." in relative:
                    self.assertIn("没有它，频率直接跳变", text, relative)
                    self.assertIn("阶跃时刻的切线；无惯量时竖直", text, relative)
                else:
                    self.assertIn("withoutitthefrequencysteps", text, relative)
                    self.assertIn("tangentatthestep;uprightwithoutinertia", text, relative)
                    self.assertNotIn("makesthefrequencyfallslowly", text, relative)
        for name in ("ps17-against-set.svg", "ps17-against-set.zh-CN.narrow.svg"):
            for string in ("\u22122.48", "0.60 Hz", "0.42 Hz", "48.97 Hz", "49.58 Hz", "0.5 s", "3 kW", "10 kW"):
                self.assertIn(string, strip(name), name)
        # The curve of the generator set is the simulation of its lab: its lowest point is the one that lab reports.
        self.assertAlmostEqual(min(value for _, value in figures.set_trace()), -v(self.r["generator_set"]["lowest_over_steady"]), delta=1e-3)
        # Every figure says that its data are assumed or that it is no measurement, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, SCRIPT, ["--step", "9e3"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "analytical-example")
        self.assertEqual(len(result["against_inertia"]), len(lab.INERTIA_CONSTANTS))
        self.assertEqual(len(result["trace"]["time"]["value"]), 201)
        for bad in (["--inertia-constant=-1"], ["--inertia-constant", "nan"], ["--step=-1e3"], ["--step", "0"], ["--droop", "0"], ["--load=-5"],
                    ["--load", "9e3"]):
            failed = course.run_cli(SCRIPT, *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)
        for good in (["--inertia-constant", "0", "--no-sweep"], ["--droop", "0.02", "--no-sweep"]):
            self.assertEqual(course.run_cli(SCRIPT, *good).returncode, 0, good)

    def test_the_closed_form_is_the_solution_of_the_model(self):
        # Before the step nothing, long after it the steady deviation, and without inertia the steady deviation at once.
        self.assertEqual(lab.deviation(0.0), 0.0)
        self.assertAlmostEqual(lab.deviation(20.0), -0.6, places=12)
        self.assertAlmostEqual(lab.deviation(1e-9, inertia_constant=0.0), -0.6, places=12)
        self.assertTrue(math.isclose(lab.time_constant(2.0), 8.0 / 45.0))
        self.assertTrue(math.isclose(lab.inertia(2.0), 8000.0 / 9.0))


if __name__ == "__main__":
    unittest.main()
