"""The lesson "Microgrids: islanding, sharing and coming back" (Power Systems, lesson 20): every number taught is
computed by its lab from the running design, the statements the lesson makes about those numbers hold, every frame of
the interactive figure shows what the lab computes for its step, and the lab keeps its contract."""
import cmath
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f, v

import network_design as nd  # noqa: E402
import ps_frequency  # noqa: E402
import ps_microgrid as lab  # noqa: E402
import ps_power_flow  # noqa: E402
import ps20_microgrid as figures  # noqa: E402
from ps_network import Case  # noqa: E402

SCRIPT = "labs/power-systems/ps_microgrid.py"


def kw(quantity: dict, digits: int = 2) -> str:
    return f(v(quantity) / 1e3, digits, "kW")


def percent(quantity: dict, digits: int = 2) -> str:
    return f(v(quantity) * 100.0, digits, "%")


class Microgrid(course.LessonChecks, unittest.TestCase):
    SLUG = "microgrid-structure-and-droop-control"
    FOLDER = "curriculum/power-systems/modern-grids"
    MODULE = "ps.microgrids"
    FIGURES = figures
    INTERACTIVE = ("ps20-droop",)
    # The design: a load of 40 kW at a power factor of 0.9, 50 Hz, a generator set of 48 kW and a converter of 10 kW.
    # (The droops of 4 %, the band of 5 % and the range of the variation, 1 % to 8 %, are single digits.)
    # The per-unit base of the design is 100 kVA.
    GIVEN = ["40", "0.9", "50", "48", "10", "100"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def quoted(self) -> list[str]:
        r, island, rows = self.r, self.r["island"], self.r["against_droop"]
        terms = r["voltage_terms"]["cable_b"]
        return [
            f(v(r["units"]["gain"]) / 1e3, 0, "kW/Hz"), f(v(r["sharing_of_load"]["frequency"]), 2, "Hz"),
            kw(r["sharing_of_load"]["generator"], 1), kw(r["sharing_of_load"]["converter"], 1),
            kw(island["loss"]), f(v(island["frequency"]), 2, "Hz"), kw(island["generator"]["power"]), kw(island["converter"]["power"]),
            f(island["voltage"]["3"]["abs"], 3, "pu"), f(island["voltage"]["4"]["abs"], 3, "pu"), f(v(r["secondary"]["shift"]), 2, "Hz"),
            f(island["voltage"]["2"]["abs"], 3, "pu"), kw(rows[-1]["converter_power"]), f(v(rows[-1]["frequency"]), 2, "Hz"), kw(rows[0]["converter_power"]),
            percent(terms["r_p"]), percent(terms["x_q_what_if"]),
            kw(r["adequacy"]["rated_power"], 0), kw(r["adequacy"]["converter_alone"]["to_shed_at_least"], 0),
            f(v(r["reconnection"]["time_for_one_turn_of_the_angle"]), 2, "s"),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.LOAD_POWER, nd.LOAD_POWER_FACTOR, nd.FREQUENCY, nd.G_RATING * nd.G_POWER_FACTOR, nd.CONVERTER_POWER, nd.G_DROOP, nd.CONVERTER_DROOP,
                          nd.G_VOLTAGE, nd.VOLTAGE_BAND], [40e3, 0.9, 50.0, 48e3, 10e3, 0.04, 0.04, 1.0, 0.05])
        inputs, units = self.r["inputs"], self.r["units"]
        self.assertEqual([v(inputs[key]) for key in ("converter_droop", "generator_droop", "load_power", "load_power_factor", "frequency", "generator_voltage", "voltage_band")],
                         [nd.CONVERTER_DROOP, nd.G_DROOP, nd.LOAD_POWER, nd.LOAD_POWER_FACTOR, nd.FREQUENCY, nd.G_VOLTAGE, nd.VOLTAGE_BAND])
        self.assertEqual((v(units["generator"]["rated_power"]), v(units["converter"]["rated_power"])), (48e3, 10e3))
        self.assertEqual(lab.BUSES, (2, 3, 4))
        self.assertEqual(lab.DROOPS, (0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08))
        self.assertIn(nd.CONVERTER_DROOP, lab.DROOPS)
        source = (course.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|\(0\.01, 0\.02|list|\[|tuple\(bus for bus in nd\.BUSES)", source, flags=re.M), "a lab restates no parameter of the network")

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        r, alone, island = self.r, self.r["sharing_of_load"], self.r["island"]
        # "share the 40 kW of the load as their ratings are, 48 to 10: 33.1 kW and 6.9 kW, each with its part of the
        # cable losses on top, near 48.6 Hz."
        self.assertEqual((kw(alone["generator"], 1), kw(alone["converter"], 1)), ("33.1 kW", "6.9 kW"))
        self.assertAlmostEqual(v(alone["generator"]) / v(alone["converter"]), 48.0 / 10.0, places=12)
        self.assertEqual((f(v(alone["frequency"]), 1, "Hz"), f(v(island["frequency"]), 1, "Hz")), ("48.6 Hz", "48.6 Hz"))
        for source, share in (("generator", alone["generator"]), ("converter", alone["converter"])):
            self.assertGreater(v(island[source]["part_of_losses"]), 0.0)
            self.assertAlmostEqual(v(island[source]["power"]), v(share) + v(island[source]["part_of_losses"]), places=6)
        self.assertEqual(self.quoted(), ["29 kW/Hz", "48.62 Hz", "33.1 kW", "6.9 kW", "1.73 kW", "48.56 Hz", "34.53 kW", "7.19 kW", "0.963 pu", "1.003 pu",
                                         "1.44 Hz", "1.000 pu", "3.94 kW", "48.43 Hz", "19.02 kW", "0.29 %", "0.07 %", "58 kW", "30 kW", "0.70 s"])
        self.assertEqual(r["validation_status"], "numerical-simulation")

    # ---- the statements the lesson makes
    def test_sharing_of_the_load_alone(self):
        r, alone = self.r, self.r["sharing_of_load"]
        # By hand: 48 kW and 10 kW over 4 % of 50 Hz; 40 kW over the sum; each source its gain times the fall.
        gains = (48e3 / 2.0, 10e3 / 2.0)
        self.assertEqual((v(r["units"]["generator"]["gain"]), v(r["units"]["converter"]["gain"]), v(r["units"]["gain"])), (*gains, sum(gains)))
        fall = 40e3 / sum(gains)
        self.assertAlmostEqual(v(alone["frequency"]), 50.0 - fall, places=12)
        self.assertAlmostEqual(v(alone["generator"]), gains[0] * fall, places=9)
        self.assertAlmostEqual(v(alone["converter"]), gains[1] * fall, places=9)
        # It is the sharing of the frequency lesson's lab, and the convention is 50 Hz at no load.
        shared = ps_frequency.droop_share(40e3, [(48e3, 0.04), (10e3, 0.04)])
        self.assertEqual(v(shared["shares"][0]["power"]), v(alone["generator"]))
        for language, phrase in (("en", "its line gives nothing at the nominal frequency"), ("zh-CN", "下垂线在额定频率")):
            self.assertIn(phrase, self.text(language=language))

    def test_the_power_flow_of_the_island(self):
        r, island = self.r, self.r["island"]
        self.assertTrue(all(r["checks"].values()))
        self.assertEqual(len(r["checks"]), 8)
        set_power, converter_power, loss = v(island["generator"]["power"]), v(island["converter"]["power"]), v(island["loss"])
        # The sources give the load and the losses; each lies on its droop line; the losses are shared 48 to 10 as well.
        self.assertAlmostEqual(set_power + converter_power, 40e3 + loss, places=6)
        fall = 50.0 - v(island["frequency"])
        self.assertAlmostEqual(set_power, 24e3 * fall, places=6)
        self.assertAlmostEqual(converter_power, 5e3 * fall, places=6)
        self.assertAlmostEqual(v(island["generator"]["part_of_losses"]) / v(island["converter"]["part_of_losses"]), 4.8, places=6)
        self.assertAlmostEqual(v(island["generator"]["part_of_losses"]) + v(island["converter"]["part_of_losses"]), loss, places=6)
        # An independent solution of the two radial cables, each by its own fixed point from bus 2 at 1.0 pu.
        za, zb = nd.cable_impedance(nd.CABLE_A_LENGTH), nd.cable_impedance(nd.CABLE_B_LENGTH)
        v3, v4 = 1 + 0j, 1 + 0j
        for _ in range(200):
            v3 = 1.0 - za * (nd.load() / v3).conjugate()
            v4 = 1.0 + zb * (complex(converter_power / nd.S_BASE, 0.0) / v4).conjugate()
        self.assertAlmostEqual(abs(v3), island["voltage"]["3"]["abs"], places=10)
        self.assertAlmostEqual(abs(v4), island["voltage"]["4"]["abs"], places=10)
        by_hand = (abs(nd.load() / v3) ** 2 * za.real + abs(converter_power / nd.S_BASE / v4) ** 2 * zb.real) * nd.S_BASE
        self.assertAlmostEqual(by_hand, loss, places=5)
        self.assertEqual((kw(island["branches"]["2-3"]["loss"]), kw(island["branches"]["2-4"]["loss"])), ("1.71 kW", "0.02 kW"))
        # The generator set holds bus 2 and gives all the reactive power: that of the load and of the two cables.
        self.assertEqual((island["voltage"]["2"]["abs"], island["voltage"]["2"]["deg"]), (1.0, 0.0))
        reactive = v(island["load"]["reactive_power"]) + sum(v(row["reactive_loss"]) for row in island["branches"].values())
        self.assertAlmostEqual(v(island["generator"]["reactive_power"]), reactive, places=5)
        self.assertEqual(v(island["converter"]["reactive_power"]), 0.0)
        # The Newton-Raphson lab on the grid-connected network, the generator set dispatched at the island's value:
        # nothing comes from the grid, and the voltages are those of the island.
        tied = ps_power_flow.newton(Case(converter_power=converter_power, generator=set_power, generator_voltage=nd.G_VOLTAGE))
        self.assertLess(abs(tied["injected"][1]), 1e-8)
        for bus in (2, 3, 4):
            self.assertAlmostEqual(abs(tied["voltage"][bus]), island["voltage"][str(bus)]["abs"], places=8)
        # Both voltages keep the assumed band, and both sources stay within their ratings.
        self.assertEqual(island["within_band"], {"2": True, "3": True, "4": True})
        self.assertEqual((v(island["band"]["lowest"]), v(island["band"]["highest"])), (0.95, 1.05))
        self.assertLess(v(island["generator"]["loading"]), 1.0)
        self.assertLess(v(island["converter"]["loading"]), 1.0)
        for language, phrases in (("en", ("An island has one frequency", "an island has none, and its frequency is the unknown that balances it", "unity power factor",
                                          "gives all the reactive power", "inside the assumed band of 5 %")),
                                  ("zh-CN", ("孤岛只有一个频率", "孤岛没有平衡节点，使功率平衡的未知量是它的频率", "单位功率因数", "提供全部无功功率", "假设的 5 % 电压允许范围内"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))

    def test_reactive_power_and_the_two_terms(self):
        b, a = self.r["voltage_terms"]["cable_b"], self.r["voltage_terms"]["cable_a"]
        # "This cable has four times as much resistance as reactance."
        self.assertEqual((v(b["r_over_x"]), v(a["r_over_x"])), (4.0, 4.0))
        self.assertEqual((v(b["r"]), v(b["x"])), (nd.cable_impedance(nd.CABLE_B_LENGTH).real, nd.cable_impedance(nd.CABLE_B_LENGTH).imag))
        self.assertAlmostEqual(v(b["r_p"]), 0.04 * v(b["p"]) / 100e3, places=12)
        self.assertAlmostEqual(v(b["x_q_what_if"]), v(b["r_p"]) / 4.0, places=12)
        # The converter injects no reactive power: the second term is a what-if for the same number of kvar.
        self.assertEqual((v(b["q"]), v(b["x_q"]), v(b["q_what_if"])), (0.0, 0.0, v(b["p"])))
        # The rule is close to the power flow: 0.29 % on cable B.
        self.assertEqual(percent(b["voltage_rise"]), percent(b["r_p"]))
        self.assertAlmostEqual(v(a["r_p"]) + v(a["x_q"]), v(a["voltage_fall"]), delta=0.002)
        for language, phrases in (("en", ("The design holds no voltage droop and the lab models none", "would mostly see the active flows")),
                                  ("zh-CN", ("课程设计没有电压下垂，实验也没有对它建模", "看到的主要是有功潮流"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))

    def test_what_the_model_is_and_what_its_droop_lines_mean(self):
        r, en, zh = self.r, self.text(), self.text(language="zh-CN")
        island = r["island"]
        # The power flow is per unit on 100 kVA, with a load of constant active and reactive power: the load is the
        # same whatever the voltage of bus 3.
        self.assertEqual(nd.S_BASE, 100e3)
        self.assertTrue(any("constant power" in line for line in r["assumptions"]))
        self.assertAlmostEqual(v(island["load"]["power"]), 40e3, places=6)
        self.assertIn("per unit on 100 kVA, the load a constant active and reactive power", en)
        self.assertIn("用以 100 kVA 为基准的标幺值，负载取恒定的有功和无功功率", zh)
        self.assertIn("0.08 + j0.02 pu on the design's base of 100 kVA", en)
        self.assertIn("0.08 + j0.02 pu（以设计的 100 kVA 为基准）", zh)
        # In this model the generator set forms the island: it alone holds the voltage of bus 2 and gives all the
        # reactive power; the converter follows the frequency droop and feeds at unity power factor.
        self.assertEqual(island["voltage"]["2"]["abs"], nd.G_VOLTAGE)
        self.assertGreater(v(island["generator"]["reactive_power"]), v(island["load"]["reactive_power"]))
        self.assertLess(v(island["generator"]["reactive_power"]), 1.05 * v(island["load"]["reactive_power"]))
        self.assertTrue(any("converter runs at unity power factor" in line for line in r["assumptions"]))
        self.assertNotIn("both sources form the island", en)
        self.assertNotIn("两个电源都在构网", zh)
        self.assertIn("In the model of Figure 1 the generator set forms the island; the converter shares active power by its droop, "
                      "where a grid-forming converter would also hold a voltage", en)
        self.assertIn("在图 1 的模型里，构网的是发电机组；变换器按自己的下垂分担有功功率，而构网型变换器还会保持一个电压", zh)
        # The droop lines give nothing at 50 Hz: no load at nominal frequency. The power-flow lessons' case has the set
        # deliver 30 kW on the grid at 50 Hz, and the grid-forming lesson put 50 Hz at the island's load before the step.
        self.assertAlmostEqual(lab.island_flow(load_power=1.0)["frequency"], 50.0, places=4)
        self.assertEqual((nd.G_DISPATCH, nd.CONVERTER_ISLAND_LOAD), (30e3, 5e3))
        self.assertIn("The lines give nothing at 50 Hz, no load at nominal frequency: a different case from the \"generator on\" case of the power-flow lessons, "
                      "where the set delivers 30 kW on the grid, and from the grid-forming lesson, which put 50 Hz at the island's load before the step", en)
        self.assertIn("两条下垂线在 50 Hz 处出力为零，即额定频率下空载：这不同于潮流各课中发电机组并网以 30 kW 运行的情形；"
                      "也不同于构网型变换器一课，那里 50 Hz 对应阶跃前孤岛的负载", zh)
        # A droop of the terminal voltage, and one of the voltage behind the converter's own filter inductor.
        self.assertIn("a converter that droops the voltage behind its own filter inductor has an inductive path of its own, which is why such designs add one", en)
        self.assertIn("如果变换器对自己滤波电感后面的电压做下垂，它就有一条自己的感性通路，这类设计正是为此才加上它", zh)
        # Chinese: restoring the frequency is 二次调频; 二次控制 stays where the voltage is included, and the lesson says once that it covers both.
        self.assertEqual(zh.count("二次控制"), 2)
        self.assertIn("二次控制较慢，它包括二次调频和电压的恢复", zh)
        self.assertIn("6. 二次调频：两条下垂线都上移 1.44 Hz", zh)
        self.assertIn("4. 二次调频把两条下垂线移动同样的量", zh)
        # The figures: the model in the note of the key picture, the legend of the dashed line at the converter's rated
        # power in every frame, 二次调频 in the sequence, and no line that ends with an opening bracket or starts with a per-cent sign.
        outputs = self.outputs()
        flat = lambda relative: re.sub(r"\s", "", re.sub(r"<[^>]+>", "", outputs[relative]))
        self.assertIn("Inthismodelthegeneratorsetformstheisland:italoneholdsthevoltageofbus2andgivesallthereactivepower", flat(f"{figures.OUT}/ps20-island.svg"))
        self.assertIn("在这个模型里，构网的是发电机组：只有它保持母线2的电压，并提供全部无功功率", flat(f"{figures.OUT}/ps20-island.zh-CN.svg"))
        self.assertIn("100kVA", flat(f"{figures.OUT}/ps20-island.svg"))
        for relative, content in outputs.items():
            if "/ps20-droop." in relative and relative.endswith(".svg"):
                self.assertIn("变换器的额定功率10kW" if ".zh-CN." in relative else "ratedpoweroftheconverter,10kW", flat(relative), relative)
            for line in re.findall(r"<(?:text|tspan)[^>]*>([^<]+)</(?:text|tspan)>", content):
                self.assertFalse(line.strip().endswith(("（", "(")) or line.strip().startswith("%"), f"{relative}: {line}")
        self.assertIn("二次调频", flat(f"{figures.OUT}/ps20-sequence.zh-CN.svg"))
        self.assertNotIn("二次控制", flat(f"{figures.OUT}/ps20-sequence.zh-CN.svg"))

    def test_islanding_and_coming_back(self):
        r = self.r
        adequacy, secondary, back = r["adequacy"], r["secondary"], r["reconnection"]
        # "Here it is not: the sources have 58 kW of rated power"; the converter alone could not carry 40 kW.
        self.assertTrue(adequacy["enough"])
        self.assertEqual(v(adequacy["rated_power"]), 48e3 + 10e3)
        self.assertGreater(v(adequacy["margin"]), 16e3)
        self.assertFalse(adequacy["converter_alone"]["enough"])
        self.assertEqual(v(adequacy["converter_alone"]["to_shed_at_least"]), 40e3 - 10e3)
        # Secondary control: the shift is the fall of the frequency; with it the island is at 50 Hz with the same powers.
        self.assertAlmostEqual(v(secondary["shift"]), 50.0 - v(r["island"]["frequency"]), places=12)
        self.assertAlmostEqual(v(secondary["frequency_after"]), 50.0, places=9)
        self.assertAlmostEqual(v(secondary["generator_power_after"]), v(r["island"]["generator"]["power"]), places=5)
        self.assertAlmostEqual(v(secondary["converter_power_after"]), v(r["island"]["converter"]["power"]), places=5)
        self.assertEqual(f(v(secondary["no_load_frequency"]), 2, "Hz"), "51.44 Hz")
        shifted = lab.island_flow(shift=v(secondary["shift"]))
        self.assertAlmostEqual(shifted["frequency"], 50.0, places=9)
        # The three things that must agree, and how fast the angle turns while the frequencies differ.
        self.assertEqual(back["must_agree"], ["voltage magnitude", "frequency", "phase angle"])
        self.assertAlmostEqual(v(back["time_for_one_turn_of_the_angle"]), 1.0 / (50.0 - v(r["island"]["frequency"])), places=12)
        self.assertEqual((v(back["frequency_difference_after_secondary"]), v(back["voltage_difference"])), (0.0, 0.0))
        for language, phrases in (("en", ("voltage magnitude, frequency and phase angle", "it is drawn, not simulated", "load is shed if generation is short",
                                          "can stay below the pick-up currents")),
                                  ("zh-CN", ("电压幅值、频率和相角必须一致", "只画图，不仿真", "发电不够时就要切除负载", "可能低于"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))

    def test_try_it_and_answers(self):
        r = self.r
        # Prediction: half the droop of the converter raises the frequency of the island, and the converter gains.
        stiff = lab.analyse(converter_droop=0.02, sweep=False)
        self.assertGreater(v(stiff["island"]["frequency"]), v(r["island"]["frequency"]))
        self.assertGreater(v(stiff["island"]["converter"]["power"]), v(r["island"]["converter"]["power"]))
        self.assertLess(v(stiff["island"]["generator"]["power"]), v(r["island"]["generator"]["power"]))
        self.assertEqual(stiff["island"]["frequency"], r["against_droop"][1]["frequency"])
        more = lab.analyse(load_power=50e3, sweep=False)
        # Answers 1 to 5.
        one, two = stiff["sharing_of_load"], more["sharing_of_load"]
        held = r["against_droop"][0]["converter_at_rating"]
        a = r["voltage_terms"]["cable_a"]
        answers = [f(v(stiff["units"]["converter"]["gain"]) / 1e3, 0, "kW/Hz"), f(v(stiff["units"]["gain"]) / 1e3, 0, "kW/Hz"),
                   kw(one["generator"]), kw(one["converter"]), f(v(one["frequency"]), 2, "Hz"),
                   f(-v(two["deviation"]), 2, "Hz"), f(v(two["frequency"]), 2, "Hz"), kw(two["generator"]), kw(two["converter"]),
                   kw(r["adequacy"]["converter_alone"]["to_shed_at_least"], 0), f(v(r["units"]["generator"]["gain"]) / 1e3, 0, "kW/Hz"),
                   f(-ps_frequency.steady_deviation(30e3, 48e3, 0.04), 2, "Hz"), f(50.0 + ps_frequency.steady_deviation(30e3, 48e3, 0.04), 2, "Hz"),
                   kw(held["generator_power"]), f(v(held["frequency"]), 2, "Hz"),
                   f(-v(r["sharing_of_load"]["deviation"]), 2, "Hz"), f(v(r["secondary"]["shift"]), 2, "Hz"),
                   percent(a["r_p"]), percent(a["x_q"]), f((v(a["r_p"]) + v(a["x_q"])) * 100.0, 2, "%"), percent(a["voltage_fall"])]
        self.assertEqual(answers, ["10 kW/Hz", "34 kW/Hz", "28.24 kW", "11.76 kW", "48.82 Hz", "1.72 Hz", "48.28 Hz", "41.38 kW", "8.62 kW",
                                   "30 kW", "24 kW/Hz", "1.25 Hz", "48.75 Hz", "31.74 kW", "48.68 Hz", "1.38 Hz", "1.44 Hz",
                                   "3.20 %", "0.39 %", "3.59 %", "3.73 %"])
        for language in ("en", "zh-CN"):
            body = self.text(language=language)
            answer_part = body[body.index("<details>"):]
            for string in answers:
                self.assertIn(string, answer_part, f"{language}: {string}")
            # Question 5 states what cable A carries: 0.08 + j0.02 pu, 0.4 pu and 0.194 pu.
            for string in ("0.08 + j0.02 pu", "0.4 pu", "0.194 pu"):
                self.assertIn(string, body)
        self.assertEqual((f(v(a["r"]), 2), f(v(a["x"]), 2), f(v(a["p"]) / 100e3, 1), f(v(a["q"]) / 100e3, 3)), ("0.08", "0.02", "0.4", "0.194"))
        # Answer 1: the converter would be beyond its rating; answer 2: the generator set is within its own.
        self.assertGreater(v(one["converter"]), nd.CONVERTER_POWER)
        self.assertLess(v(two["generator"]), 48e3)
        self.assertLess(v(more["island"]["generator"]["power"]), 48e3)
        # Answer 3: the converter held at 10 kW, the generator set alone on its droop line.
        self.assertEqual(v(held["converter_power"]), 10e3)
        self.assertAlmostEqual(v(held["frequency"]), 50.0 - v(held["generator_power"]) / 24e3, places=9)
        # Answer 4: a shift of both lines leaves the ratio of the powers as it was.
        self.assertAlmostEqual(v(r["secondary"]["generator_power_after"]) / v(r["secondary"]["converter_power_after"]), 4.8, places=9)

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["against_droop"]
        values = [f(value * 100.0, 0, "%") for value in lab.DROOPS]
        wanted = []
        for row, value in zip(rows, values):
            readouts = [kw(row["converter_power"]), kw(row["generator_power"]), f(v(row["frequency"]), 2, "Hz")]
            drawn = readouts + [value, f(v(row["converter_loading"]) * 100.0, 0, "%")]
            if row["converter_beyond_rating"]:
                drawn.append(f(v(row["converter_at_rating"]["frequency"]), 2, "Hz"))
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": drawn})
            # What a row says is the island solved for its droop: on both droop lines, the losses included.
            fall = 50.0 - v(row["frequency"])
            self.assertAlmostEqual(v(row["generator_power"]), 24e3 * fall, places=5)
            self.assertAlmostEqual(v(row["converter_power"]), 10e3 / (v(row["converter_droop"]) * 50.0) * fall, places=5)
            self.assertAlmostEqual(v(row["generator_power"]) + v(row["converter_power"]), 40e3 + v(row["loss"]), places=5)
        self.frames_show("ps20-droop", values, wanted)
        data = self.manifest("ps20-droop")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "4 %")
        self.assertEqual([step["number"] for step in data["steps"]], [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
        for step in data["steps"]:
            self.assertTrue(all(len(readout["value"]["en"]) <= 24 for readout in step["readouts"]))
        self.assertEqual(rows[3]["frequency"], self.r["island"]["frequency"])
        # The droop law asks more of the converter than its rating at 1 % and at 2 %, and only there; the frames say so,
        # and the lab, which does not cap the converter, gives beside them the island with the converter held at 10 kW.
        self.assertEqual([row["converter_beyond_rating"] for row in rows], [True, True] + [False] * 6)
        for step, row in zip(data["steps"], rows):
            for file, content in self.frame_texts("ps20-droop", step).items():
                phrase = ("超过额定值" if ".zh-CN" in file else "beyond its rating") if row["converter_beyond_rating"] else ("额定值以内" if ".zh-CN" in file else "within its rating")
                self.assertIn(phrase, content, file)
            self.assertEqual("more of the converter than its rating" in step["alt"]["en"], row["converter_beyond_rating"])
        drawn = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", (course.ROOT / figures.OUT / "ps20-droop.svg").read_text(encoding="utf-8")))
        self.assertIn("The lab does not cap the converter", drawn)
        self.assertIn("the lab does not cap it, and a real converter would be at its limit", self.text())
        self.assertIn("实验不对它限幅，实际的变换器这时会处在限幅状态", self.text(language="zh-CN"))
        # No frame leaves the plot, and neighbouring frames differ visibly: the frequency and the converter's power both move.
        self.assertGreater(min(v(row["frequency"]) for row in rows), figures.FREQUENCY_RANGE[0] + 0.3)
        self.assertLess(max(v(row["generator_power"]) for row in rows) / 1e3, figures.POWER_RANGE[1])
        for a, b in zip(rows, rows[1:]):
            self.assertGreater(v(a["frequency"]) - v(b["frequency"]), 0.02)
            self.assertGreater(v(a["converter_power"]) - v(b["converter_power"]), 400.0)

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"])
        for name in ("ps20-island.svg", "ps20-island.zh-CN.narrow.svg"):
            for string in ("34.53 kW", "7.19 kW", "40 kW", "48.56 Hz", "1.000 pu", "0.963 pu", "1.003 pu", "1.71 kW", "0.02 kW", "4 %"):
                self.assertIn(string, strip(name), name)
        self.assertIn("open", strip("ps20-island.svg"))
        self.assertIn("断开", strip("ps20-island.zh-CN.svg"))
        for name, strings in (("ps20-kinds.svg", ("forms", "feeds", "stores", "consumes", "AC busbar", "DC busbar", "point of connection")),
                              ("ps20-kinds.zh-CN.narrow.svg", ("构网", "馈电", "储能", "用电", "交流母线", "直流母线", "并网点"))):
            for string in strings:
                self.assertIn(string, strip(name), name)
        for name in ("ps20-terms.svg", "ps20-terms.zh-CN.narrow.svg"):
            for string in ("0.29 %", "0.07 %", "7.19 kW", "r = 0.04 pu", "x = 0.01 pu", "3.20 %", "0.39 %"):
                self.assertIn(string, strip(name), name)
        for name in ("ps20-sequence.svg", "ps20-sequence.zh-CN.narrow.svg"):
            for string in ("48.56 Hz", "1.44 Hz", "50 Hz"):
                self.assertIn(string, strip(name), name)
        # The time axis of the sequence has no number: the design holds no times.
        self.assertIn("time, no scale", strip("ps20-sequence.svg"))
        self.assertIn("drawn, not simulated", strip("ps20-sequence.svg"))
        # Every figure says that its data are assumed or that it is no measurement, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)

    def test_the_lesson_builds_on_the_lessons_before_it(self):
        en, zh = self.text(), self.text(language="zh-CN")
        for tail, text in ((".md", en), (".zh-CN.md", zh)):
            for target in ("grid-forming-converters", "grid-following-converter-and-pll", "hvdc-and-dc-distribution", "../dynamics-and-stability/frequency-control-and-droop",
                           "../network-analysis/newton-raphson-power-flow", "../ac-power-networks/lines-and-cables",
                           "../network-analysis/overcurrent-protection-and-coordination"):
                self.assertIn(f"]({target}{tail})", text)
                self.assertTrue((course.ROOT / self.FOLDER / f"{target}{tail}").resolve().is_file(), target)
        self.assertNotIn(".md)", zh.replace(".zh-CN.md)", ""))
        # The last lesson of the course: a line back, none forward; and no external source.
        self.assertTrue(en.rstrip().endswith("Previous: [DC networks: from the DC link to HVDC](hvdc-and-dc-distribution.md)."))
        self.assertTrue(zh.rstrip().endswith("上一课：[直流网络：从直流母线到高压直流输电](hvdc-and-dc-distribution.zh-CN.md)。"))
        self.assertNotIn("Next:", en)
        self.assertNotIn("下一课", zh)
        self.assertIn("This lesson was developed from the lessons it builds on; no external source is reproduced or needed to follow it.", en)
        self.assertIn("本课由它所依据的各课推导而来；没有转载任何外部资料，学习本课也不需要外部资料。", zh)


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, SCRIPT, ["--load-power", "70e3"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "numerical-simulation")
        self.assertEqual(len(result["against_droop"]), len(lab.DROOPS))
        for bad in (["--converter-droop", "0"], ["--converter-droop", "nan"], ["--generator-droop", "0.5"], ["--load-power=-1"], ["--load-power", "0"]):
            failed = course.run_cli(SCRIPT, *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)
        for good in (["--converter-droop", "0.02", "--no-sweep"], ["--load-power", "50e3", "--no-sweep"]):
            self.assertEqual(course.run_cli(SCRIPT, *good).returncode, 0, good)

    def test_the_island_alone(self):
        # Without a load nothing flows and the island stays at the no-load frequency; a shift moves it by that much.
        idle = lab.island_flow(load_power=1e-9)
        self.assertAlmostEqual(idle["frequency"], nd.FREQUENCY, places=9)
        self.assertAlmostEqual(lab.island_flow(load_power=1e-9, shift=0.5)["frequency"], nd.FREQUENCY + 0.5, places=9)
        # The admittance matrix of the island is that of the two cables: rows that sum to zero, no transformer in it.
        y = lab.island_matrix()
        for row in y:
            self.assertAlmostEqual(abs(sum(row)), 0.0, places=9)
        self.assertAlmostEqual(abs(y[0][0] - 1.0 / nd.cable_impedance(nd.CABLE_A_LENGTH) - 1.0 / nd.cable_impedance(nd.CABLE_B_LENGTH)), 0.0, places=9)
        self.assertTrue(math.isclose(cmath.phase(-y[0][1]), -math.atan2(0.08, 0.32), rel_tol=1e-9))
        # A converter held at its rating leaves the generator set alone on its droop line.
        held = lab.island_flow(converter_fixed=nd.CONVERTER_POWER)
        self.assertAlmostEqual(held["generator"].real * nd.S_BASE, (nd.FREQUENCY - held["frequency"]) * 24e3, places=5)
        with self.assertRaises(ValueError):
            lab.analyse(load_power=59e3)


if __name__ == "__main__":
    unittest.main()
