"""The lesson "Converter-dominated grids: less inertia, less fault current" (Power Systems, lesson 18): every number
taught is computed by its lab from the running design, without converters the lab gives the numbers of the frequency
lesson and of the fault lesson, the statements the lesson makes hold, every frame of the interactive figure shows what
the lab computes for its step, and the lab keeps its contract."""
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f, v

import network_design as nd  # noqa: E402
import ps_faults  # noqa: E402
import ps_frequency  # noqa: E402
import ps_low_inertia as lab  # noqa: E402
import ps18_low_inertia as figures  # noqa: E402

SCRIPT = "labs/power-systems/ps_low_inertia.py"
OHM = "\u03a9"


class LowInertia(course.LessonChecks, unittest.TestCase):
    SLUG = "low-inertia-systems"
    FOLDER = "curriculum/power-systems/modern-grids"
    MODULE = "ps.converter-dominated"
    FIGURES = figures
    INTERACTIVE = ("ps18-share",)
    # The design: 60 kVA and 48 kW, 30 kW before the step of 10 kW, an inertia constant of 1.0 s, a governor lag of
    # 0.5 s, 400 V, 50 Hz, the converters' assumed limit of 1.2; the shares 50 % and 90 % (and the 10 % that is left).
    # (The droops of 4 %, the virtual inertia of 2 s and the yardstick of 1 Hz are single digits.)
    # The key picture also shows a share of 80 %.
    GIVEN = ["60", "48", "30", "10", "1.0", "0.5", "400", "50", "1.2", "90", "80"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()
        cls.rows = {round(v(row["share"]) * 100): row for row in cls.r["rows"]}

    def quoted(self) -> list[str]:
        island, none, half, most = self.r["island"], self.rows[0], self.rows[50], self.rows[90]
        return [
            f(v(half["first_rate"]), 2, "Hz/s"), f(v(island["machine_fault_current"]), 0, "A"), f(v(island["rated_current"]), 1, "A"),
            f(v(half["fault_current"]), 0, "A"), f(v(half["fault_level"]) / 1e3, 0, "kVA"),
            f(v(none["machines_only"]["time_of_lowest"]), 2, "s"), f(v(half["machines_only"]["lowest_frequency"]), 2, "Hz"),
            f(v(most["machines_only"]["lowest_frequency"]), 2, "Hz"),
            f(v(none["time_to_fall_at_first_rate"]), 2, "s"), f(v(most["time_to_fall_at_first_rate"]), 3, "s"),
            f(v(half["fast_response"]["lowest_frequency"]), 2, "Hz"), f(v(most["fast_response"]["lowest_frequency"]), 2, "Hz"),
            f(v(none["grid_reactance"]), 2, OHM), f(v(most["grid_reactance"]), 2, OHM),
            f(v(most["forming"]["first_rate"]), 2, "Hz/s"),
            f(v(most["inertia_constant"]), 2, "s"), f(v(none["first_rate"]), 2, "Hz/s"), f(v(most["first_rate"]), 2, "Hz/s"),
            f(v(island["converter_fault_current"]), 1, "A"), f(v(most["fault_current"]), 0, "A"),
            f(v(none["machines_only"]["lowest_frequency"]), 2, "Hz"),
        ] + self.added()

    def added(self) -> list[str]:
        """What the lesson says of the share of 80 % of its key picture, of the power the linear model asks of the
        machines with governors alone, and of the base of the converters' droop."""
        island, half, much, most = self.r["island"], self.rows[50], self.rows[80], self.rows[90]
        kw = lambda quantity, digits=0: f(v(quantity) / 1e3, digits, "kW")
        return [
            f(v(much["machines_only"]["lowest_frequency"]), 2, "Hz"), f(v(much["fast_response"]["lowest_frequency"]), 2, "Hz"),
            f(v(much["fast_response"]["steady_frequency"]), 2, "Hz"),
            f(v(island["power_factor"]), 1), f(v(island["droop_gain_with_a_fast_response"]) / 1e3, 0, "kW/Hz"),
            kw(half["machines_only"]["machine_rated_power"]), kw(half["machines_only"]["settled_machine_power"]), kw(half["machines_only"]["highest_machine_power"], 1),
            kw(most["machines_only"]["machine_rated_power"], 1), kw(most["machines_only"]["settled_machine_power"]), kw(most["machines_only"]["highest_machine_power"], 1),
        ]

    def test_what_the_linear_model_gives_is_not_what_the_island_could_reach(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertEqual(self.added(), ["44.83 Hz", "49.50 Hz", "49.58 Hz", "0.8", "24 kW/Hz", "24 kW", "25 kW", "29.9 kW", "4.8 kW", "13 kW", "17.9 kW"])
        # With governors alone the machines settle at their share of the load plus the whole step: from 50 % upwards
        # that is more than their rated power, and the peak passes it at lower shares already.
        for share, row in self.rows.items():
            case = row["machines_only"]
            self.assertAlmostEqual(v(case["settled_machine_power"]), (1.0 - share / 100.0) * nd.ISLAND_LOAD + nd.ISLAND_STEP, places=6)
            self.assertEqual(v(case["settled_machine_power"]) > v(case["machine_rated_power"]) + 1e-6, share >= 50, share)
            self.assertEqual(case["reachable"], case["machines_within_rated_power"] and case["converters_within_rated_power"])
            self.assertGreater(v(case["highest_machine_power"]), v(case["settled_machine_power"]))
        for share in (50, 80, 90):      # the three lowest points the lesson quotes are no states the island could reach
            self.assertFalse(self.rows[share]["machines_only"]["reachable"])
        self.assertTrue(self.rows[0]["machines_only"]["reachable"])
        for phrase in ("These are what the model gives, not states this island could reach: its machines would be at their limit first, which is the point",
                       "at 90 % the linear model gives 39.66 Hz, which this island could not reach"):
            self.assertIn(phrase, en)
        for phrase in ("这些是模型给出的数值，不是这个孤岛能够到达的状态：它的同步电机会先到达出力极限", "占比 90 % 时线性模型给出 39.66 Hz，这个孤岛到不了这个状态"):
            self.assertIn(phrase, zh)
        # The dashed curve of the key picture does leave 50 Hz: at 80 % with the converters' droop the frequency falls
        # to 49.50 Hz and settles at 49.58 Hz; no alternative text says that it hardly moves.
        self.assertLess(v(self.rows[80]["fast_response"]["lowest_frequency"]), v(self.rows[80]["fast_response"]["steady_frequency"]))
        self.assertNotIn("hardly leaves", en)
        self.assertNotIn("几乎不离开", zh)
        self.assertEqual(figures.SHOWN, (0.0, 0.5, 0.8))
        # The converters' droop is taken on their share of the 48 kW, 0.8 of their kVA, so the gain of the island
        # stays 24 kW/Hz at every share; the converter of the grid-forming lesson has its droop on its own 10 kW.
        self.assertEqual({round(v(row["fast_response"]["droop_gain"])) for row in self.r["rows"]}, {24000})
        self.assertEqual(v(self.r["island"]["droop_gain_with_a_fast_response"]), 24e3)
        self.assertAlmostEqual(v(self.rows[50]["fast_response"]["converter_droop_gain"]),
                               0.5 * nd.G_POWER_FACTOR * nd.G_RATING / (nd.CONVERTER_DROOP * nd.FREQUENCY), places=6)
        self.assertEqual(nd.CONVERTER_POWER, 10e3)
        self.assertIn("so that the total gain stays 24 kW/Hz; the converter of the grid-forming lesson has its droop on its own 10 kW", en)
        self.assertIn("这样总增益保持为 24 kW/Hz；而构网型变换器一课中的变换器，下垂按它自己的 10 kW 计算", zh)
        # The figures carry the note, and the chart of remedies marks what holds only within a limit with the half mark.
        outputs = self.outputs()
        flat = lambda name: re.sub(r"\s", "", re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"]))
        for name in ("ps18-step", "ps18-lowest"):
            self.assertIn("notstatesthisislandcouldreach", flat(name + ".svg"), name)
            self.assertIn("29.9kWatthepeak", flat(name + ".svg"), name)
            self.assertIn("不是这个孤岛能够到达的状态", flat(name + ".zh-CN.narrow.svg"), name)
        self.assertIn("withinalimitofcurrentorenergy", flat("ps18-remedies.svg"))
        self.assertIn("在限度内提供：受电流或能量的限制", flat("ps18-remedies.zh-CN.svg"))
        source = (course.ROOT / "scripts/lesson_figures/ps18_low_inertia.py").read_text(encoding="utf-8")
        self.assertIn('("part", "full", "none")),\n             (T("lasting|power", "持续功率"), ("part", "none", "part"))]', source)
        # No line of a Chinese figure of this lesson ends with an opening bracket or starts with a per-cent sign.
        for relative, content in outputs.items():
            for line in re.findall(r"<(?:text|tspan)[^>]*>([^<]+)</(?:text|tspan)>", content):
                self.assertFalse(line.strip().endswith(("（", "(")) or line.strip().startswith("%"), f"{relative}: {line}")

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.G_RATING, nd.G_POWER_FACTOR * nd.G_RATING, nd.ISLAND_LOAD, nd.ISLAND_STEP, nd.G_INERTIA_CONSTANT, nd.G_DROOP, nd.G_GOVERNOR_LAG,
                          nd.V_BASE_LV, nd.FREQUENCY, nd.CONVERTER_CURRENT_LIMIT, nd.CONVERTER_DROOP, nd.VIRTUAL_INERTIA, nd.G_XD_SUBTRANSIENT],
                         [60e3, 48e3, 30e3, 10e3, 1.0, 0.04, 0.5, 400.0, 50.0, 1.2, 0.04, 2.0, 0.15])
        inputs, island = self.r["inputs"], self.r["island"]
        self.assertEqual([v(inputs[key]) for key in ("step", "load", "fall", "frequency")], [nd.ISLAND_STEP, nd.ISLAND_LOAD, 1.0, nd.FREQUENCY])
        self.assertEqual([v(island[key]) for key in ("rating", "rated_power", "inertia_constant_of_the_machines", "droop", "governor_lag", "converter_droop",
                                                     "virtual_inertia", "converter_current_limit")],
                         [nd.G_RATING, 48e3, nd.G_INERTIA_CONSTANT, nd.G_DROOP, nd.G_GOVERNOR_LAG, nd.CONVERTER_DROOP, nd.VIRTUAL_INERTIA, nd.CONVERTER_CURRENT_LIMIT])
        self.assertIn("assumed", island["converter_limit_is"])
        # Ten steps from 0 to 90 %, as the plan asks.
        self.assertEqual([round(share * 100) for share in lab.SHARES], list(range(0, 100, 10)))
        source = (course.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|\(0\.0, 0\.1|list|\[)", source, flags=re.M), "a lab restates no parameter of the network")

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        self.assertEqual(self.quoted(), ["\u22128.33 Hz/s", "577 A", "86.6 A", "341 A", "236 kVA", "0.41 s", "47.93 Hz", "39.66 Hz", "0.24 s", "0.024 s",
                                         "49.35 Hz", "49.54 Hz", f"0.40 {OHM}", f"4.00 {OHM}", "\u22122.19 Hz/s", "0.10 s", "\u22124.17 Hz/s", "\u221241.67 Hz/s",
                                         "103.9 A", "151 A", "48.97 Hz"] + self.added())

    def test_without_converters_the_numbers_are_those_of_the_frequency_and_the_fault_lesson(self):
        none = self.rows[0]
        frequency = ps_frequency.analyse(sweep=False)
        self.assertEqual(v(none["first_rate"]), v(frequency["first_rate"]))
        self.assertAlmostEqual(v(none["machines_only"]["lowest_frequency"]), v(frequency["simulation"]["lowest_frequency"]), places=9)
        self.assertAlmostEqual(v(none["machines_only"]["time_of_lowest"]), v(frequency["simulation"]["time_of_lowest"]), places=9)
        self.assertAlmostEqual(v(none["machines_only"]["steady_deviation"]), v(frequency["steady"]["deviation"]), places=12)
        self.assertEqual((f(v(none["first_rate"]), 2, "Hz/s"), f(v(none["machines_only"]["lowest_frequency"]), 2, "Hz"),
                          f(-v(none["machines_only"]["steady_deviation"]), 2, "Hz")), ("\u22124.17 Hz/s", "48.97 Hz", "0.42 Hz"))
        # Without converters a fast response of the converters is no response: the two cases are one.
        self.assertEqual(none["fast_response"]["lowest_frequency"], none["machines_only"]["lowest_frequency"])
        # The fault lesson: the set gives 577 A through its subtransient reactance, a converter 1.2 times its rated current.
        fault = ps_faults.analyse(sweep=False)["at_bus_2"]
        self.assertAlmostEqual(v(none["fault_current"]), v(fault["generator"]["current"]), places=9)
        self.assertEqual(f(v(none["fault_current"]), 0, "A"), "577 A")
        self.assertAlmostEqual(v(self.r["island"]["rated_current"]), v(fault["generator"]["rated_current"]), places=9)
        self.assertEqual(v(fault["converter"]["limit"]), v(self.r["island"]["converter_current_limit"]))
        self.assertAlmostEqual(v(self.r["island"]["converter_fault_current"]) / v(self.r["island"]["rated_current"]),
                               v(fault["converter"]["current"]) / v(fault["converter"]["rated_current"]), places=12)

    # ---- the statements the lesson makes
    def test_statements_of_the_lesson(self):
        r, rows = self.r, self.r["rows"]
        self.assertTrue(all(r["checks"].values()))
        self.assertEqual(len(r["checks"]), 16)
        for row in rows:
            share = v(row["share"])
            # The two formulas of the lesson, by hand.
            self.assertAlmostEqual(v(row["inertia_constant"]), (1.0 - share) * 1.0, places=12)
            self.assertAlmostEqual(v(row["first_rate"]), -10e3 * 50.0 / (2.0 * (1.0 - share) * 1.0 * 60e3), places=9)
            rated = 60e3 / (math.sqrt(3.0) * 400.0)
            machine = 400.0 / math.sqrt(3.0) / (0.15 * 400.0 ** 2 / 60e3)
            self.assertAlmostEqual(v(row["fault_current"]), (1.0 - share) * machine + share * 1.2 * rated, places=9)
            self.assertAlmostEqual(v(row["fault_level"]), math.sqrt(3.0) * 400.0 * v(row["fault_current"]), places=6)
            self.assertAlmostEqual(v(row["time_to_fall_at_first_rate"]), 1.0 / abs(v(row["first_rate"])), places=12)
            # "The response keeps its shape and grows by 1/(1 - s)": the lowest point at the same moment, every deviation scaled.
            alone, first = row["machines_only"], rows[0]["machines_only"]
            self.assertAlmostEqual(v(alone["time_of_lowest"]), v(first["time_of_lowest"]), places=9)
            self.assertAlmostEqual(v(alone["lowest_deviation"]) * (1.0 - share), v(first["lowest_deviation"]), places=7)
            self.assertAlmostEqual(v(alone["steady_deviation"]) * (1.0 - share), v(first["steady_deviation"]), places=12)
            # With the converters' droop the gains add up to that of the whole rated power: the steady value does not move.
            fast = row["fast_response"]
            self.assertAlmostEqual(v(fast["droop_gain"]), 48e3 / (0.04 * 50.0), places=6)
            self.assertAlmostEqual(v(fast["steady_deviation"]), v(first["steady_deviation"]), places=12)
            self.assertGreaterEqual(v(fast["lowest_frequency"]), v(alone["lowest_frequency"]))
            # "The first rate stays": the simulation with the fast response starts on the same slope.
            self.assertAlmostEqual(lab.simulate(share, fast=True)["first_slope"], v(row["first_rate"]), places=9)
            # What the machines leave behind bus 2, and the ratio of their fault level to the converters' rating.
            self.assertAlmostEqual(v(row["grid_reactance"]), 0.15 * 400.0 ** 2 / ((1.0 - share) * 60e3), places=9)
            if share:
                self.assertAlmostEqual(v(row["short_circuit_ratio"]), (1.0 - share) / (0.15 * share), places=9)
            # Converters that form the grid: the virtual inertia of the design on their share.
            self.assertAlmostEqual(v(row["forming"]["inertia_constant"]), (1.0 - share) * 1.0 + share * 2.0, places=12)
            self.assertAlmostEqual(v(row["forming"]["first_rate"]), -10e3 * 50.0 / (2.0 * v(row["forming"]["inertia_constant"]) * 60e3), places=9)
        self.assertIsNone(v(rows[0]["short_circuit_ratio"]))
        # More converters: less inertia, a faster first fall, a deeper lowest point with governors alone, less fault current.
        for a, b in zip(rows, rows[1:]):
            self.assertGreater(v(a["inertia_constant"]), v(b["inertia_constant"]))
            self.assertGreater(v(a["first_rate"]), v(b["first_rate"]))
            self.assertGreater(v(a["machines_only"]["lowest_frequency"]), v(b["machines_only"]["lowest_frequency"]))
            self.assertLess(v(a["fast_response"]["lowest_frequency"]), v(b["fast_response"]["lowest_frequency"]))
            self.assertGreater(v(a["fault_current"]), v(b["fault_current"]))
            self.assertLess(v(a["grid_reactance"]), v(b["grid_reactance"]))
        # "At its first rate it loses 1 Hz ... the governor lag is 0.5 s": at every share sooner than the lag.
        self.assertTrue(all(v(row["time_to_fall_over_governor_lag"]) < 0.5 for row in rows))
        # With a fast response the frequency never falls by 1 Hz once there are converters; with governors alone it always does.
        self.assertTrue(all(v(row["fast_response"]["time_to_fall"]) is None for row in rows[1:]))
        self.assertTrue(all(v(row["machines_only"]["time_to_fall"]) is not None for row in rows))
        # The model has no limits, and the rows say where it would need them.
        self.assertFalse(self.rows[50]["machines_only"]["machines_within_rated_power"])
        self.assertTrue(all(row["fast_response"]["machines_within_rated_power"] for row in rows))
        self.assertFalse(self.rows[10]["fast_response"]["converters_within_rated_power"])
        self.assertTrue(self.rows[90]["fast_response"]["converters_within_rated_power"])
        # An independent integration (explicit Euler, a step a hundred times smaller) of the two cases at 90 %.
        for fast, key in ((False, "machines_only"), (True, "fast_response")):
            deviation, power, lowest, dt = 0.0, 3e3, 0.0, 1e-5
            inertia, gain, converters = 2.0 * 0.1 * 60e3 / 50.0, 0.1 * 24e3, 0.9 * 24e3 if fast else 0.0
            for _ in range(round(1.0 / dt)):
                deviation, power = (deviation + dt * (power + 27e3 - converters * deviation - 40e3) / inertia,
                                    power + dt * (3e3 - gain * deviation - power) / 0.5)
                lowest = min(lowest, deviation)
            self.assertAlmostEqual(lowest, v(self.rows[90][key]["lowest_deviation"]), delta=2e-3)

    def test_the_lesson_says_what_the_model_is_and_what_it_leaves_out(self):
        en, zh = self.text(), self.text(language="zh-CN")
        for string in ("The model is this lesson's own and describes no real system", "a share $$s$$ of each stands behind converters",
                       "the converters' assumed limit of 1.2", "Magnitudes are added: an upper bound", "in a linear model without limits",
                       "a yardstick, no code's limit", "without a lag", "The lab computes no oscillation", "Figure 6 is not computed",
                       "This lesson was developed from the lessons it builds on; no external source is reproduced or needed to follow it."):
            self.assertIn(string, en)
        for string in ("这个模型是本课自己设定的，不代表任何实际系统", "三者各有份额 $$s$$ 由变换器承担", "变换器的假设限值 1.2", "幅值直接相加：这是上限",
                       "这个线性模型没有限幅", "不是任何导则的限值", "没有滞后", "实验脚本不计算振荡", "图 6 没有经过计算",
                       "本课由它所依据的各课推导而来；没有转载任何外部资料，学习本课也不需要外部资料。"):
            self.assertIn(string, zh)
        # No source is named, and the lessons built on are linked in both editions.
        for text in (en, zh):
            self.assertNotIn("MIT", text)
            self.assertNotIn("http", text)
        for tail, text in ((".md", en), (".zh-CN.md", zh)):
            for target in ("../dynamics-and-stability/frequency-control-and-droop", "../network-analysis/symmetrical-fault-currents",
                           "grid-following-converter-and-pll", "weak-grids-and-short-circuit-ratio", "grid-forming-converters", "hvdc-and-dc-distribution",
                           "../../power-electronics/modelling-and-control/input-filter-design-and-loop-interaction"):
                self.assertIn(f"]({target}{tail})", text)
        self.assertNotIn(".md)", zh.replace(".zh-CN.md)", ""))
        self.assertTrue(en.rstrip().endswith("Previous: [Grid-forming converters: droop and virtual inertia](grid-forming-converters.md). "
                                             "Next: [DC networks: from the DC link to HVDC](hvdc-and-dc-distribution.md)."))
        self.assertTrue(zh.rstrip().endswith("上一课：[构网型变换器：下垂与虚拟惯量](grid-forming-converters.zh-CN.md)。"
                                             "下一课：[直流网络：从直流母线到高压直流输电](hvdc-and-dc-distribution.zh-CN.md)。"))

    def test_try_it_and_answers(self):
        r, rows = self.r, self.rows
        # Prediction: half the step halves the first rate; inertia constant and fault current stay.
        small = lab.analyse(step=5e3)
        for a, b in zip(small["rows"], r["rows"]):
            self.assertAlmostEqual(v(a["first_rate"]), v(b["first_rate"]) / 2.0, places=12)
            self.assertEqual((a["inertia_constant"], a["fault_current"]), (b["inertia_constant"], b["fault_current"]))
        # The third command: half the fall, half the time.
        short = lab.analyse(fall=0.5)
        self.assertAlmostEqual(v(short["rows"][0]["time_to_fall_at_first_rate"]), v(r["rows"][0]["time_to_fall_at_first_rate"]) / 2.0, places=12)
        # Answers 1 to 5.
        seventy, sixty, half, most, none = rows[70], rows[60], rows[50], rows[90], rows[0]
        answers = [f(v(seventy["inertia_constant"]), 2, "s"), f(v(seventy["first_rate"]), 2, "Hz/s"), f(v(seventy["fault_current"]), 0, "A"),
                   f(-v(none["machines_only"]["lowest_deviation"]), 2, "Hz"), f(-v(sixty["machines_only"]["lowest_deviation"]), 2, "Hz"),
                   f(v(sixty["machines_only"]["lowest_frequency"]), 2, "Hz"),
                   f(v(half["forming"]["inertia_constant"]), 2, "s"), f(v(half["forming"]["first_rate"]), 2, "Hz/s"),
                   f(v(most["forming"]["inertia_constant"]), 2, "s"), f(v(most["forming"]["first_rate"]), 2, "Hz/s"), f(v(none["first_rate"]), 2, "Hz/s"),
                   f(v(most["short_circuit_ratio"]), 2), f(v(half["short_circuit_ratio"]), 2),
                   f(v(half["grid_reactance"]), 2, OHM), f(v(most["grid_reactance"]), 2, OHM)]
        self.assertEqual(answers, ["0.30 s", "\u221213.89 Hz/s", "246 A", "1.03 Hz", "2.58 Hz", "47.42 Hz", "1.50 s", "\u22122.78 Hz/s", "1.90 s", "\u22122.19 Hz/s",
                                   "\u22124.17 Hz/s", "0.74", "6.67", f"0.80 {OHM}", f"4.00 {OHM}"])
        for language in ("en", "zh-CN"):
            for string in answers:
                self.assertIn(string, self.text(language=language))
        # Answer 1 as the reader computes it, from the rounded numbers of the lesson.
        self.assertEqual(f(0.3 * 577 + 0.7 * 103.9, 0, "A"), "246 A")
        # Answer 2 as the reader computes it: 1.03 Hz over 0.4.
        self.assertAlmostEqual(1.03 / 0.4, -v(sixty["machines_only"]["lowest_deviation"]), delta=0.01)
        # Answer 3: "lower than the rate of the machine alone, because the virtual inertia of the design is larger".
        self.assertGreater(nd.VIRTUAL_INERTIA, nd.G_INERTIA_CONSTANT)
        self.assertLess(abs(v(most["forming"]["first_rate"])), abs(v(none["first_rate"])))

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["rows"]
        values = [f"{round(share * 100)} %" for share in lab.SHARES]
        wanted = []
        for row, value in zip(rows, values):
            readouts = [f(v(row["inertia_constant"]), 2, "s"), f(v(row["first_rate"]), 2, "Hz/s"), f(v(row["fault_current"]), 0, "A")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": readouts + [value]})
        self.frames_show("ps18-share", values, wanted)
        data = self.manifest("ps18-share")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "50 %")
        self.assertEqual([step["number"] for step in data["steps"]], list(range(0, 100, 10)))
        for step in data["steps"]:
            self.assertEqual(len(step["readouts"]), 3)
            self.assertTrue(all(len(readout["value"]["en"]) <= 24 for readout in step["readouts"]))
        # No frame leaves its plot: the fixed axes hold the largest inertia constant, rate and fault current.
        source = (course.ROOT / "scripts/lesson_figures/ps18_low_inertia.py").read_text(encoding="utf-8")
        for string in ("(0.0, 1.1)", "(log(3.5), log(62.0))", "(0.0, 700.0)"):
            self.assertIn(string, source)
        self.assertLess(max(v(row["inertia_constant"]) for row in rows), 1.1)
        self.assertTrue(all(3.5 < abs(v(row["first_rate"])) < 62.0 for row in rows))
        self.assertLess(max(v(row["fault_current"]) for row in rows), 700.0)
        # The frames differ visibly: from one step to the next the markers move a tenth of the way along the axis,
        # and each of the three read-outs changes.
        for a, b in zip(wanted, wanted[1:]):
            self.assertTrue(all(x != y for x, y in zip(a["readouts"]["en"], b["readouts"]["en"])))

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"])
        for name in ("ps18-step.svg", "ps18-step.zh-CN.narrow.svg"):
            for string in ("\u22124.17 Hz/s", "48.97 Hz", "\u22128.33 Hz/s", "47.93 Hz", "\u221220.83 Hz/s", "44.83 Hz", "49.50 Hz", "10 kW"):
                self.assertIn(string, strip(name), name)
        for name in ("ps18-island.svg", "ps18-island.zh-CN.narrow.svg"):
            for string in ("60 kVA", "400 V", "30 kW + 10 kW", "1.0 s", "577 A", "103.9 A", "1.2", "86.6 A"):
                self.assertIn(string, strip(name), name)
        for name in ("ps18-lowest.svg", "ps18-lowest.zh-CN.narrow.svg"):
            for string in ("48.97 Hz", "39.66 Hz", "49.54 Hz", "0.24 s", "0.12 s", "0.024 s", "0.5 s", "4 %"):
                self.assertIn(string, strip(name), name)
        for name in ("ps18-loop.svg", "ps18-loop.zh-CN.narrow.svg"):
            for string in (f"0.40 {OHM}", f"0.80 {OHM}", f"4.00 {OHM}", "50 Hz"):
                self.assertIn(string, strip(name), name)
        # The curves of the key picture are the simulation of the lab: their lowest points are the ones the lab reports.
        for share in figures.SHOWN:
            row = self.rows[round(share * 100)]
            self.assertAlmostEqual(min(value for _, value in figures.trace(share)), v(row["machines_only"]["lowest_frequency"]), delta=1e-3)
            self.assertGreater(v(row["machines_only"]["lowest_frequency"]), 44.5)
        self.assertAlmostEqual(min(value for _, value in figures.trace(figures.SHOWN[-1], True)),
                               v(self.rows[80]["fast_response"]["lowest_frequency"]), delta=1e-3)
        # The plot of the lowest point holds the deepest one.
        self.assertGreater(v(self.rows[90]["machines_only"]["lowest_frequency"]), 38.5)
        # Every figure says that its data are assumed or that it is no measurement, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, SCRIPT, ["--step", "30e3"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "numerical-simulation")
        self.assertEqual(len(result["rows"]), len(lab.SHARES))
        for bad in (["--step", "0"], ["--step", "nan"], ["--load=-5"], ["--fall", "0"], ["--time-step", "0.1"], ["--duration", "1"]):
            failed = course.run_cli(SCRIPT, *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)
        for good in (["--step", "5e3"], ["--fall", "0.5"]):
            self.assertEqual(course.run_cli(SCRIPT, *good).returncode, 0, good)

    def test_the_closed_forms_of_the_model(self):
        self.assertEqual(lab.inertia_constant(0.0), nd.G_INERTIA_CONSTANT)
        self.assertTrue(math.isclose(lab.inertia_constant(0.9), 0.1))
        self.assertTrue(math.isclose(lab.inertia_constant(0.9, forming=True), 1.9))
        self.assertTrue(math.isclose(lab.first_rate(0.0), -25.0 / 6.0))
        self.assertTrue(math.isclose(lab.fault_current(1.0), lab.converter_fault_current()))
        self.assertIsNone(lab.short_circuit_ratio(0.0))
        self.assertEqual(lab.gains(0.0, True), (24e3, 0.0))


if __name__ == "__main__":
    unittest.main()
