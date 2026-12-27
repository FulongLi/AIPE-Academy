"""The lesson "Lines and cables: resistance, reactance and voltage drop" (Power Systems, lesson 2): every number
taught is computed by its lab from the running design, the statements the lesson makes about those numbers hold, every
frame of the interactive figure shows what the lab computes for its step, and the lab keeps its contract."""
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f, v

import network_design as nd  # noqa: E402
import ps_lines as lab  # noqa: E402
import ps_network  # noqa: E402
import ps02_lines as figures  # noqa: E402

OMEGA = "\u03a9"
DEGREE = "\u00b0"


def pc(value: float, digits: int = 2) -> str:
    return f(100.0 * value, digits, "%")


class LinesAndCables(course.LessonChecks, unittest.TestCase):
    SLUG = "lines-and-cables"
    FOLDER = "curriculum/power-systems/ac-power-networks"
    MODULE = "ps.components"
    FIGURES = figures
    INTERACTIVE = ("ps02-length",)
    # The design: the cable of 0.32 + j0.08 Ohm/km and 0.30 uF/km, rated 200 A; cable A of 400 m, varied up to 1200 m;
    # the load of 40 kW at a power factor of 0.9; 11 kV, the other voltage level of the network.
    GIVEN = ["0.32", "0.30", "400", "1200", "200", "40", "0.9", "11"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def quoted(self) -> list[str]:
        r = self.r
        e, a, x = r["ends"], r["approximation"], r["exchanged"]
        rows = {v(row["length"]): row for row in r["against_length"]}
        return [
            f"{v(r['cable']['r_ohm']):.3f} + j{v(r['cable']['x_ohm']):.3f} {OMEGA}", f"{v(r['cable']['r']):.2f} + j{v(r['cable']['x']):.2f} pu",
            f(v(r["load"]["current"]), 1, "A"),
            pc(v(a["r_p"])), pc(v(a["x_q"])), pc(v(a["sum"])), pc(v(e["drop_of_phasors"])), pc(v(e["loss_of_magnitude"])),
            f(abs(e["drop"]["deg"]), 1, DEGREE), f(abs(v(e["angle"])), 2, DEGREE),
            f(v(r["power"]["loss"]) / 1e3, 2, "kW"),
            f(v(r["charging"]["at_400v"]), 1, "var"), f(v(r["load"]["reactive_power"]) / 1e3, 1, "kvar"), f(v(r["charging"]["at_11kv"]) / 1e3, 2, "kvar"),
            pc(v(r["at_unity_power_factor"]["ends"]["loss_of_magnitude"])),
            pc(v(x["as_given"]["ends"]["loss_of_magnitude"])), pc(v(x["at_unity_power_factor"]["ends"]["loss_of_magnitude"])),
            f(rows[400.0]["ends"]["far"]["abs"], 3, "pu"), f(v(r["longest_in_band"]), 0, "m"),
            f(v(rows[400.0]["power"]["loss"]) / 1e3, 2, "kW"), f(v(rows[1200.0]["power"]["loss"]) / 1e3, 2, "kW"),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.CABLE_R_PER_KM, nd.CABLE_X_PER_KM, nd.CABLE_C_PER_KM, nd.CABLE_A_LENGTH, nd.CABLE_AMPACITY, nd.LOAD_POWER, nd.LOAD_POWER_FACTOR,
                          nd.V_BASE_HV, nd.VOLTAGE_BAND], [0.32, 0.08, 0.30e-6, 400.0, 200.0, 40e3, 0.9, 11e3, 0.05])
        i = self.r["inputs"]
        self.assertEqual([v(i["length"]), v(i["power"]), v(i["power_factor"]), v(i["r_per_km"]), v(i["x_per_km"]), i["hold"], i["varied_from_the_design"]],
                         [400.0, 40e3, 0.9, 0.32, 0.08, "load", False])
        self.assertEqual(lab.LENGTHS, tuple(100.0 * k for k in range(1, 13)))
        source = (course.ROOT / "labs/power-systems/ps_lines.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|tuple\(100\.0|list|\[)", source, flags=re.M), "a lab restates no parameter of the network")
        self.assertTrue(lab.analyse(r_per_km=0.08, x_per_km=0.32, sweep=False)["inputs"]["varied_from_the_design"])

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        r = self.r
        self.assertEqual(f"{v(r['cable']['r']):.2f} + j{v(r['cable']['x']):.2f} pu", "0.08 + j0.02 pu")
        self.assertEqual(pc(v(r["ends"]["loss_of_magnitude"]), 1), "3.6 %")       # "a drop of about 3.6 %"
        self.assertEqual(pc(v(r["approximation"]["sum"]), 1), "3.6 %")
        self.assertEqual(f(v(r["power"]["loss"]) / 1e3, 1, "kW"), "1.6 kW")        # "a loss of about 1.6 kW"
        self.assertEqual(f(v(r["charging"]["at_400v"]), 0, "var"), "6 var")        # "6 var of charging that may be left out"
        self.assertTrue(r["charging"]["may_be_left_out"])
        # The design's own table: the load draws 64.2 A, and the cable is that of network_design.
        self.assertAlmostEqual(v(r["load"]["current"]), abs(nd.load()) * nd.i_base(nd.V_BASE_LV), places=9)
        self.assertAlmostEqual(complex(v(r["cable"]["r"]), v(r["cable"]["x"])), nd.cable_impedance(nd.CABLE_A_LENGTH), places=15)
        self.assertAlmostEqual(v(r["charging"]["at_400v"]), nd.cable_charging(nd.CABLE_A_LENGTH), places=12)

    # ---- the statements the lesson makes
    def test_statements_of_the_lesson(self):
        r = self.r
        e, a = r["ends"], r["approximation"]
        zc, s = complex(0.08, 0.02), nd.load()
        # V1 = V2 + (r + jx) I with V2 = 1 and I = p - jq; the drop is (rp + xq) + j(xp - rq).
        v1 = 1.0 + zc * s.conjugate()
        self.assertAlmostEqual(complex(e["sending"]["re"], e["sending"]["im"]), v1, places=12)
        self.assertAlmostEqual(complex(e["drop"]["re"], e["drop"]["im"]), complex(0.08 * s.real + 0.02 * s.imag, 0.02 * s.real - 0.08 * s.imag), places=12)
        self.assertAlmostEqual(v(e["loss_of_magnitude"]), abs(v1) - 1.0, places=12)
        self.assertAlmostEqual(v(e["drop_of_phasors"]), abs(zc) * abs(s), places=12)
        # The drop across the reactance stands a quarter turn ahead of that across the resistance and is a quarter as long.
        ri, xi = complex(e["r_i"]["re"], e["r_i"]["im"]), complex(e["x_i"]["re"], e["x_i"]["im"])
        self.assertAlmostEqual(e["x_i"]["deg"] - e["r_i"]["deg"], 90.0, places=9)
        self.assertAlmostEqual(abs(ri) / abs(xi), 4.0, places=9)
        self.assertAlmostEqual(ri + xi, complex(e["drop"]["re"], e["drop"]["im"]), places=12)
        self.assertLess(e["r_i"]["deg"], 0.0)                                     # along the current, which lags
        # "the loss of voltage is the part along it": the rule agrees with the exact value to two decimals of a per cent.
        self.assertEqual(pc(v(a["sum"])), pc(v(e["loss_of_magnitude"])))
        self.assertLess(v(e["loss_of_magnitude"]), v(e["drop_of_phasors"]))
        # The loss: r |I|^2, and Q_c = omega C V^2.
        self.assertAlmostEqual(v(r["power"]["loss"]), 0.08 * abs(s) ** 2 * 100e3, places=6)
        self.assertAlmostEqual(v(r["charging"]["at_400v"]), 2.0 * math.pi * 50.0 * 0.30e-6 * 0.4 * 400.0 ** 2, places=9)
        self.assertAlmostEqual(v(r["charging"]["at_11kv"]), 2.0 * math.pi * 50.0 * 0.30e-6 * 0.4 * 11e3 ** 2, places=6)
        # "four times as much resistance as reactance"; "active power causes nearly all of its loss of voltage".
        self.assertEqual(v(r["cable"]["r_over_x"]), 4.0)
        self.assertGreater(v(a["r_p"]), 8.0 * v(a["x_q"]))
        # Exchanged: the reactive power causes the larger part, and compensating it removes most of the loss.
        x = r["exchanged"]
        self.assertEqual((v(x["r_per_km"]), v(x["x_per_km"])), (0.08, 0.32))
        self.assertGreater(v(x["as_given"]["approximation"]["x_q"]), v(x["as_given"]["approximation"]["r_p"]))
        self.assertLess(v(x["at_unity_power_factor"]["ends"]["loss_of_magnitude"]), 0.4 * v(x["as_given"]["ends"]["loss_of_magnitude"]))
        self.assertGreater(v(r["at_unity_power_factor"]["ends"]["loss_of_magnitude"]), 0.85 * v(e["loss_of_magnitude"]))
        self.assertIn("a variation", x["note"])
        # Length, band and rating: at 529 m the far end is at the edge, and the current is about a third of the rating.
        edge = lab.feeder(v(r["longest_in_band"]), 40e3, 0.9, 0.32, 0.08, "source")
        self.assertAlmostEqual(edge["ends"]["far"]["abs"], 0.95, places=9)
        self.assertAlmostEqual(v(edge["checks_of_feeder"]["current_share_of_rating"]), 1.0 / 3.0, delta=0.01)
        rows = r["against_length"]
        self.assertEqual([row["checks_of_feeder"]["far_end_within_band"] for row in rows], [True] * 5 + [False] * 7)
        self.assertTrue(all(row["checks_of_feeder"]["within_rating"] for row in rows))
        currents = [v(row["load"]["current"]) for row in rows]
        self.assertEqual(currents, sorted(currents))                               # "its current rises a little as its voltage falls"
        self.assertLess(currents[-1], 1.15 * currents[0])
        for row in rows:                                                           # the sending end stands at nominal voltage
            self.assertAlmostEqual(row["ends"]["sending"]["abs"], 1.0, places=12)

    def test_the_shared_solver_agrees(self):
        # Cable A alone behind a stiff bus 2: no transformer drop when the converter supplies what the transformer would carry
        # is not a case of the solver, so compare where the two models are the same: the ratio of the two ends of cable A.
        base = ps_network.solve()
        far = abs(base["voltage"][3]) / abs(base["voltage"][2])
        mine = lab.far_end(nd.cable_impedance(400.0), nd.load() / abs(base["voltage"][2]) ** 2)
        self.assertAlmostEqual(far, mine, places=9)

    def test_try_it_and_answers(self):
        # Prediction: at 800 m with the sending end held the far end is below the band, and the loss more than doubles.
        long = lab.analyse(length=800.0, hold="source", sweep=False)
        short = lab.analyse(hold="source", sweep=False)
        self.assertFalse(long["checks_of_feeder"]["far_end_within_band"])
        self.assertGreater(v(long["power"]["loss"]), 2.0 * v(short["power"]["loss"]))
        # Third command: with the values exchanged the reactive term is the larger one.
        swapped = lab.analyse(r_per_km=0.08, x_per_km=0.32, sweep=False)
        self.assertGreater(v(swapped["approximation"]["x_q"]), v(swapped["approximation"]["r_p"]))
        # Answers.
        one = lab.analyse(length=200.0, power=10e3, power_factor=1.0, sweep=False)
        unity = self.r["at_unity_power_factor"]["power"]["loss"]
        answers = [f"{v(one['cable']['r']):.2f} + j{v(one['cable']['x']):.2f} pu", pc(v(one["approximation"]["r_p"])), f(v(one["power"]["loss"]), 0, "W"),
                   f(v(unity) / 1e3, 2, "kW"), f(100.0 * (1.0 - v(unity) / v(self.r["power"]["loss"])), 0, "%"),
                   f(nd.cable_charging(2000.0) * (nd.V_BASE_HV / nd.V_BASE_LV) ** 2 / 1e3, 1, "kvar"),
                   f(lab.longest_in_band(20e3, 0.9, 0.32, 0.08), 0, "m"), f(v(self.r["longest_in_band"]), 0, "m")]
        self.assertEqual(answers, ["0.04 + j0.01 pu", "0.40 %", "40 W", "1.28 kW", "19 %", "22.8 kvar", "1058 m", "529 m"])
        self.assertAlmostEqual(v(unity), v(self.r["power"]["loss"]) * 0.9 ** 2, places=6)
        self.assertEqual(pc(v(one["ends"]["loss_of_magnitude"])), "0.40 %")
        # Answer 3: compensating the load brings the loss of voltage from 3.59 % to 3.20 % only.
        self.assertEqual([pc(v(self.r["ends"]["loss_of_magnitude"])), pc(v(self.r["at_unity_power_factor"]["ends"]["loss_of_magnitude"]))], ["3.59 %", "3.20 %"])
        for language in ("en", "zh-CN"):
            answer = self.text(language=language).split("<details>")[1]
            self.assertIn("3.59 %", answer)
            self.assertIn("3.20 %", answer)
        # The sending end lags the far end: x p - r q is negative in this cable; and the rule is less exact for the exchanged line.
        a = self.r["approximation"]
        self.assertLess(v(self.r["cable"]["x"]) * 0.4 - v(self.r["cable"]["r"]) * nd.load().imag, 0.0)
        self.assertLess(self.r["ends"]["sending"]["deg"] - self.r["ends"]["far"]["deg"], 0.0)
        x = self.r["exchanged"]["as_given"]
        error = lambda case: abs(v(case["approximation"]["r_p"]) + v(case["approximation"]["x_q"]) - v(case["ends"]["loss_of_magnitude"]))
        self.assertGreater(error(x), 5.0 * error(self.r))
        self.assertEqual((pc(v(x["approximation"]["r_p"]) + v(x["approximation"]["x_q"])), pc(v(x["ends"]["loss_of_magnitude"]))), ("2.35 %", "2.39 %"))
        for language in ("en", "zh-CN"):
            for string in answers:
                self.assertIn(string, self.text(language=language))

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["against_length"]
        values = [f"{length:.0f} m" for length in lab.LENGTHS]
        wanted = []
        for row, value in zip(rows, values):
            inside = row["checks_of_feeder"]["far_end_within_band"]
            numbers = [f(row["ends"]["far"]["abs"], 3, "pu"), f(v(row["power"]["loss"]) / 1e3, 2, "kW")]
            wanted.append({"readouts": {"en": numbers + ["inside the band" if inside else "below the band"],
                                        "zh-CN": numbers + ["在允许范围内" if inside else "低于允许范围"]},
                           "drawn": numbers + [value, f(v(row["load"]["current"]), 1, "A"), "200 A", "0.95 pu"]})
            # What a row says is the circuit with the sending end at nominal voltage.
            zc = nd.cable_impedance(v(row["length"]))
            v2 = row["ends"]["far"]["abs"]
            self.assertAlmostEqual(abs(v2 + zc * (nd.load() / v2).conjugate()), 1.0, places=12)
            self.assertAlmostEqual(v(row["power"]["loss"]), zc.real * (abs(nd.load()) / v2) ** 2 * 100e3, places=6)
            self.assertEqual(inside, v2 >= 0.95)
        self.frames_show("ps02-length", values, wanted)
        data = self.manifest("ps02-length")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "400 m")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.LENGTHS))
        self.assertEqual(len(data["steps"]), 12)
        # The frames differ visibly: the drop grows more than tenfold, and both verdicts occur.
        self.assertGreater(v(rows[-1]["ends"]["drop_of_phasors"]) / v(rows[0]["ends"]["drop_of_phasors"]), 10.0)
        # Every arrow is long enough for the phasor kit in the narrow edition and stays in its box.
        self.assertGreater(v(rows[0]["ends"]["drop_of_phasors"]) * figures.VOLTAGE_SCALE, 12.0 * 440.0 / 290.0)
        self.assertLess(v(rows[-1]["ends"]["drop_of_phasors"]) * figures.VOLTAGE_SCALE + figures.ORIGIN[0], 420.0)

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"])
        r = self.r
        e, a, x = r["ends"], r["approximation"], r["exchanged"]
        for name in ("ps02-cable.svg", "ps02-cable.zh-CN.narrow.svg"):
            for string in ("0.128 " + OMEGA, "j0.032 " + OMEGA, "6.0 var", "19.4 kvar", "4.56 kvar", "400 m"):
                self.assertIn(string, strip(name), name)
        for name in ("ps02-drop.svg", "ps02-drop.zh-CN.narrow.svg"):
            for string in (pc(abs(complex(e["r_i"]["re"], e["r_i"]["im"]))), pc(abs(complex(e["x_i"]["re"], e["x_i"]["im"]))), pc(v(e["drop_of_phasors"])),
                           pc(v(a["sum"])), pc(abs(v(a["across"])))):
                self.assertIn(string, strip(name), name)
        for name in ("ps02-approximation.svg", "ps02-approximation.zh-CN.narrow.svg"):
            for string in (f"{pc(v(a['r_p']))} + {pc(v(a['x_q']))}", pc(v(a["sum"])), pc(v(e["drop_of_phasors"]))):
                self.assertIn(string, strip(name), name)
        for name in ("ps02-ratio.svg", "ps02-ratio.zh-CN.narrow.svg"):
            for case in (r, r["at_unity_power_factor"], x["as_given"], x["at_unity_power_factor"]):
                self.assertIn(pc(v(case["ends"]["loss_of_magnitude"])), strip(name), name)
        self.assertIn("a variation and not part of the design", outputs[f"{figures.OUT}/ps02-ratio.svg"])
        # Every figure says that its data are assumed or that it is a calculation, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)

    def test_the_lesson_says_what_is_assumed(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("assumed values that describe no product", en)
        self.assertIn("都是假设值，不代表任何产品", zh)
        self.assertIn("both values are assumed and are no standard's", en)
        self.assertIn("这两个值都是假设值，不取自任何标准", zh)
        self.assertIn("a variation made in the lab, not part of the design", en)
        self.assertIn("不属于课程设计", zh)
        # The terms of the plan: voltage drop of the phasors and voltage loss of the magnitudes.
        self.assertIn("电压降落", zh)
        self.assertIn("电压损耗", zh)
        # The neighbours are linked, each edition to its own language.
        for language, tail in (("en", ".md"), ("zh-CN", ".zh-CN.md")):
            text = self.text(language=language)
            self.assertIn(f"](per-unit-network-and-single-line-diagram{tail})", text)
            self.assertIn(f"](../machines-and-transformers/three-phase-transformer-connections{tail})", text)


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, "labs/power-systems/ps_lines.py", ["--hold", "middle"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "analytical-example")
        for bad in (["--length", "0"], ["--length", "nan"], ["--power-factor", "1.2"], ["--power", "-1"], ["--r-per-km", "0"],
                    ["--length", "20000", "--hold", "source"]):
            failed = course.run_cli("labs/power-systems/ps_lines.py", *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)

    def test_limiting_cases(self):
        # No reactive power: the rule has one term. A cable twice as long at half the power loses the same voltage.
        unity = lab.analyse(power_factor=1.0, sweep=False)
        self.assertEqual(v(unity["approximation"]["x_q"]), 0.0)
        double = lab.analyse(length=800.0, power=20e3, sweep=False)
        self.assertAlmostEqual(v(double["approximation"]["sum"]), v(lab.analyse(sweep=False)["approximation"]["sum"]), places=12)
        self.assertTrue(course.no_nan(lab.analyse()))


if __name__ == "__main__":
    unittest.main()
