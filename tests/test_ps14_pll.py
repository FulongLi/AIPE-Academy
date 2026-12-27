"""The lesson "The grid-following converter and its PLL" (Power Systems, lesson 14): every number taught is computed by
its lab from the running design, the statements the lesson makes about those numbers hold, every frame of the
interactive figure shows what the lab computes for its step, and the lab keeps its contract."""
import cmath
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import MINUS, f, v

import network_design as nd  # noqa: E402
import ps_pll as lab  # noqa: E402
import ps14_pll as figures  # noqa: E402

DEGREE = "\u00b0"
PER_S, PER_S2 = "rad/s", "rad/s\u00b2"
PER_SV, PER_S2V = "rad/(s\u00b7V)", "rad/(s\u00b2\u00b7V)"


class GridFollowingConverter(course.LessonChecks, unittest.TestCase):
    SLUG = "grid-following-converter-and-pll"
    FOLDER = "curriculum/power-systems/modern-grids"
    MODULE = "ps.grid-converters"
    FIGURES = figures
    INTERACTIVE = ("ps14-jump",)
    # The design: a 400 V network; the inverter of 10 kW at a power factor of 0.9; a PLL of 20 Hz, varied up to 100 Hz;
    # the damping ratio of 0.707 and the phase jump of 20 degrees, both assumed.
    GIVEN = ["400", "10", "0.9", "20", "100", "0.707"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def row(self, bandwidth: float) -> dict:
        return next(row for row in self.r["against_bandwidth"] if v(row["bandwidth"]) == bandwidth)

    def quoted(self) -> list[str]:
        ref, pll, jump, inj = self.r["references"], self.r["pll"], self.r["jump"], self.r["injection"]
        return [
            f(v(ref["v_d"]), 1, "V"), f(v(ref["i_d"]), 1, "A"), f(v(ref["rating"]) / 1e3, 2, "kVA"), f(v(ref["rated_current_peak"]), 1, "A"),
            f(v(ref["i_q_room"]), 1, "A"), f(v(ref["reactive_room"]) / 1e3, 2, "kvar"),
            f(v(pll["natural_frequency"]), 1, PER_S), f(v(pll["kp"]), 1, PER_S), f(v(pll["ki"]), 0, PER_S2),
            f(v(pll["kp_per_volt"]), 3, PER_SV), f(v(pll["ki_per_volt"]), 1, PER_S2V),
            f(v(pll["phase_margin"]), 1) + DEGREE, f(v(pll["closed_loop_3db_frequency"]), 1, "Hz"),
            f(v(jump["peak_angle"]), 1) + DEGREE, f(1e3 * v(jump["settling_time"]), 1, "ms"),
            f(1e3 * v(self.row(100.0)["settling_time"]), 1, "ms"), f(1e3 * v(self.row(5.0)["settling_time"]), 1, "ms"),
            f(v(self.row(100.0)["frequency_peak"]), 1, "Hz"), f(v(self.row(100.0)["with_sine"]["frequency_peak"]), 1, "Hz"),
            f(v(jump["with_sine"]["largest_difference"]), 2) + DEGREE,
            f(v(inj["just_after"]["power"]) / 1e3, 2, "kW"), f(v(inj["just_after"]["reactive_power"]) / 1e3, 2, "kvar"),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.INVERTER.v_ll_rms, nd.INVERTER.power, nd.INVERTER.power_factor, nd.CONVERTER_POWER, nd.PLL_BANDWIDTH], [400.0, 10e3, 0.9, 10e3, 20.0])
        self.assertEqual(lab.DAMPING, getattr(nd, "PLL_DAMPING", 0.707))
        self.assertEqual(lab.DAMPING, 0.707)
        self.assertEqual((lab.BANDWIDTHS[0], lab.BANDWIDTHS[-1], len(lab.BANDWIDTHS)), (5.0, 100.0, 8))
        self.assertIn(nd.PLL_BANDWIDTH, lab.BANDWIDTHS)
        inputs = self.r["inputs"]
        self.assertEqual((v(inputs["power"]), v(inputs["reactive_power"]), v(inputs["bandwidth"]), v(inputs["jump"])), (10e3, 0.0, 20.0, 20.0))
        self.assertTrue(inputs["bandwidth_is_design"])
        source = (course.ROOT / "labs/power-systems/ps_pll.py").read_text(encoding="utf-8")
        # The lab's constants: its name, its texts, the steps of the figure, and the damping ratio read from the design.
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|\(5\.0, |list|\[|getattr\(nd, \"PLL_DAMPING\")", source, flags=re.M), "a lab restates no parameter of the network")

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        quoted = self.quoted()
        self.assertEqual(quoted[:6], ["326.6 V", "20.4 A", "11.11 kVA", "22.7 A", "9.9 A", "4.84 kvar"])
        self.assertEqual(quoted[6:13], ["125.7 rad/s", "177.7 rad/s", "15791 rad/s\u00b2", "0.544 rad/(s\u00b7V)", "48.4 rad/(s\u00b2\u00b7V)", "65.5" + DEGREE, "41.2 Hz"])
        self.assertEqual(quoted[13:], ["24.2" + DEGREE, "38.9 ms", "7.8 ms", "155.8 ms", "49.4 Hz", "48.4 Hz", "0.09" + DEGREE, "9.40 kW", "3.42 kvar"])

    # ---- the statements the lesson makes
    def test_statements_of_the_lesson(self):
        ref, pll, jump, inj = self.r["references"], self.r["pll"], self.r["jump"], self.r["injection"]
        # The d-axis voltage is the peak of the phase voltage; P = 1.5 v_d i_d, as in the lesson on the dq frame.
        self.assertAlmostEqual(v(ref["v_d"]), math.sqrt(2.0) * 400.0 / math.sqrt(3.0), places=9)
        self.assertAlmostEqual(v(ref["v_d"]), nd.INVERTER.source_peak, places=9)
        self.assertAlmostEqual(1.5 * v(ref["v_d"]) * v(ref["i_d"]), 10e3, places=6)
        # The rating: 10 kW at a power factor of 0.9; its rated current, as a peak, is the radius of the circle.
        self.assertAlmostEqual(v(ref["rating"]), 10e3 / 0.9, places=6)
        self.assertAlmostEqual(v(ref["rated_current_peak"]), math.sqrt(2.0) * v(ref["rating"]) / (math.sqrt(3.0) * 400.0), places=9)
        self.assertAlmostEqual(v(ref["i_d"]) ** 2 + v(ref["i_q_room"]) ** 2, v(ref["rated_current_peak"]) ** 2, places=9)
        self.assertAlmostEqual(v(ref["reactive_room"]), 1.5 * v(ref["v_d"]) * v(ref["i_q_room"]), places=6)
        self.assertAlmostEqual(v(ref["reactive_room"]), 10e3 * math.tan(math.acos(0.9)), places=6)
        # The operating point of the inverter lessons lies on the circle: 20.41 A and 9.89 A lagging.
        self.assertAlmostEqual(v(ref["i_q_room"]), nd.INVERTER.current_peak * math.sin(nd.INVERTER.phi), places=9)
        # "At a lower voltage the same power needs more current, so less is left."
        self.assertGreater(10e3 / (1.5 * 0.95 * v(ref["v_d"])), v(ref["i_d"]))
        # The gains: K_p = 2 zeta w_n, K_i = w_n^2, and per volt of the nominal d-axis voltage.
        w = 2.0 * math.pi * 20.0
        self.assertAlmostEqual(v(pll["natural_frequency"]), w, places=9)
        self.assertAlmostEqual(v(pll["kp"]), 2.0 * 0.707 * w, places=9)
        self.assertAlmostEqual(v(pll["ki"]), w ** 2, places=6)
        self.assertAlmostEqual(v(pll["kp_per_volt"]) * v(ref["v_d"]), v(pll["kp"]), places=9)
        self.assertAlmostEqual(v(pll["ki_per_volt"]) * v(ref["v_d"]), v(pll["ki"]), places=6)
        # The phase margin, read from the loop gain (K_p s + K_i) / s^2 where its magnitude is one.
        wc = 2.0 * math.pi * v(pll["crossover_frequency"])
        gain = (v(pll["kp"]) * 1j * wc + v(pll["ki"])) / (1j * wc) ** 2
        self.assertAlmostEqual(abs(gain), 1.0, places=9)
        self.assertAlmostEqual(180.0 + math.degrees(cmath.phase(gain)), v(pll["phase_margin"]), places=6)
        # The closed loop is 3 dB down at about twice the natural frequency.
        w3 = 2.0 * math.pi * v(pll["closed_loop_3db_frequency"])
        closed = (v(pll["kp"]) * 1j * w3 + v(pll["ki"])) / ((1j * w3) ** 2 + v(pll["kp"]) * 1j * w3 + v(pll["ki"]))
        self.assertAlmostEqual(abs(closed) ** 2, 0.5, places=9)
        # "The natural frequency of 20 Hz, which the design calls the bandwidth, is not the -3 dB frequency: that is 41.2 Hz."
        self.assertGreater(v(pll["closed_loop_3db_frequency"]), 2.0 * 20.0)
        for language in ("en", "zh-CN"):
            self.assertIn("41.2 Hz", self.text(language=language))
            self.assertIn(MINUS + "3 dB", self.text(language=language))
        # The numbers of the phase jump are those of the linearised loop; the detector divides the q-axis voltage by the
        # nominal voltage, which is the sine of the error, and with it the largest reported frequency error is a little smaller.
        fast = self.row(100.0)
        self.assertLess(v(fast["with_sine"]["frequency_peak"]), v(fast["frequency_peak"]))
        self.assertAlmostEqual(v(fast["with_sine"]["frequency_peak"]), v(fast["kp"]) * math.sin(math.radians(20.0)) / (2.0 * math.pi), places=9)
        self.assertIn("linearised loop", self.text())
        self.assertIn("线性化环路", self.text(language="zh-CN"))
        self.assertIn("频率偏差达 49.4 Hz", self.text(language="zh-CN"))
        self.assertIn("nominal d-axis voltage", pll["loop"])
        # The references are computed with the nominal d-axis voltage: that makes P + jQ the references turned by the error.
        self.assertEqual(lab.current_references(10e3, 0.0)[0], 10e3 / (1.5 * lab.d_axis_voltage()))
        self.assertIn("computed with the nominal $$v_d$$ as in the lab", self.text())
        self.assertIn("给定值按额定的 $$v_d$$ 计算", self.text(language="zh-CN"))
        # The jump: the estimate overshoots and settles; the loop with the sine agrees within a tenth of a degree.
        self.assertGreater(v(jump["peak_angle"]), 20.0)
        self.assertLess(v(jump["with_sine"]["largest_difference"]), 0.1)
        self.assertEqual(f(v(jump["with_sine"]["largest_difference"]), 2) + DEGREE, "0.09" + DEGREE)
        self.assertAlmostEqual(v(jump["with_sine"]["settling_time"]), v(jump["settling_time"]), delta=1e-4)
        # "A faster PLL settles sooner ... The overshoot is the same, because it depends on zeta alone."
        rows = self.r["against_bandwidth"]
        times = [v(row["settling_time"]) for row in rows]
        self.assertEqual(times, sorted(times, reverse=True))
        for row in rows:
            self.assertAlmostEqual(v(row["overshoot"]), v(jump["overshoot"]), places=4)
            self.assertAlmostEqual(v(row["settling_time"]) * v(row["bandwidth"]), times[4] * 20.0, delta=2e-3)   # the time scales with 1 / w_n
            # The first frequency error the PLL reports is K_p times the jump.
            self.assertAlmostEqual(v(row["frequency_peak"]), v(row["kp"]) * math.radians(20.0) / (2.0 * math.pi), places=9)
        self.assertNotAlmostEqual(lab.measures(lab.simulate(20.0, 0.5, math.radians(20.0)), math.radians(20.0), 0.02)["overshoot"], v(jump["overshoot"]), places=2)
        # What the converter injects: the references turned by the error; the current keeps its size.
        after = inj["just_after"]
        self.assertAlmostEqual(v(after["power"]), 10e3 * math.cos(math.radians(20.0)), places=6)
        self.assertAlmostEqual(v(after["reactive_power"]), 10e3 * math.sin(math.radians(20.0)), places=6)
        self.assertAlmostEqual(v(after["apparent_power"]), 10e3, places=6)
        self.assertEqual((v(inj["settled"]["power"]), v(inj["settled"]["reactive_power"])), (10e3, 0.0))
        self.assertLess(v(inj["at_peak_of_angle"]["reactive_power"]), 0.0)
        # The same by the transform of the lesson on the dq frame: a current on the estimated d axis, seen from the true axes.
        error = math.radians(20.0)
        i_d, i_q = v(self.r["references"]["i_d"]) * math.cos(error), -v(self.r["references"]["i_d"]) * math.sin(error)
        self.assertAlmostEqual(1.5 * v(ref["v_d"]) * i_d, v(after["power"]), places=6)
        self.assertAlmostEqual(-1.5 * v(ref["v_d"]) * i_q, v(after["reactive_power"]), places=6)
        self.assertTrue(all(self.r["checks"].values()))

    def test_the_simulation_is_the_closed_form(self):
        jump = math.radians(20.0)
        for damping in (0.5, 0.707, 1.0, 1.5):
            w = 2.0 * math.pi * 20.0
            rows = lab.simulate(20.0, damping, jump)
            self.assertLess(max(abs((jump - angle) / jump - lab.error_closed_form(t, w, damping)) for t, angle, _ in rows), 1e-7, damping)
        # Half the step changes nothing that is printed.
        coarse, fine = lab.simulate(20.0, 0.707, jump), lab.simulate(20.0, 0.707, jump, step=25e-6)
        self.assertAlmostEqual(lab.measures(coarse, jump, 0.02)["settling_time"], lab.measures(fine, jump, 0.02)["settling_time"], delta=2e-6)
        self.assertEqual(v(self.r["method"]["step"]), 50e-6)

    def test_try_it_and_answers(self):
        # Prediction: with 4 kvar beside the 10 kW, the jump gives more reactive power than 4 kvar (and less active power).
        more = lab.analyse(reactive=4000.0, sweep=False)["injection"]["just_after"]
        self.assertGreater(v(more["reactive_power"]), 4000.0)
        self.assertLess(v(more["power"]), v(self.r["injection"]["just_after"]["power"]))
        # The second command: the PLL of 5 Hz.
        slow = lab.analyse(bandwidth=5.0, sweep=False)
        self.assertFalse(slow["inputs"]["bandwidth_is_design"])
        self.assertEqual(f(1e3 * v(slow["jump"]["settling_time"]), 1, "ms"), "155.8 ms")
        # Answer 1: a PLL of 10 Hz.
        ten = lab.analyse(bandwidth=10.0, sweep=False)["pll"]
        answers = [f(v(ten["natural_frequency"]), 1, PER_S), f(v(ten["kp"]), 1, PER_S), f(v(ten["ki"]), 0, PER_S2), f(v(ten["kp_per_volt"]), 3, PER_SV), f(v(ten["ki_per_volt"]), 1, PER_S2V)]
        # Answer 2: 3 kvar beside 10 kW.
        three = lab.analyse(reactive=3000.0, sweep=False)["references"]
        answers += [f(v(three["i_d"]), 1, "A"), f(v(three["i_q"]), 1, "A"), f(v(three["current_peak"]), 1, "A"), f(v(three["rated_current_peak"]), 1, "A")]
        self.assertLess(v(three["current_peak"]), v(three["rated_current_peak"]))
        # Answer 3: at 0.9 pu the 10 kW take the whole rated current, because the rating is 10 kW at a power factor of 0.9.
        ref = self.r["references"]
        low = 0.9 * v(ref["v_d"])
        answers += [f(low, 1, "V"), f(10e3 / (1.5 * low), 1, "A")]
        self.assertAlmostEqual(10e3 / (1.5 * low), v(ref["rated_current_peak"]), places=9)
        # Answer 4: the grid angle jumps back by 10 degrees.
        back = lab.injected(10e3, 0.0, math.radians(-10.0))
        answers += [f(back.real / 1e3, 2, "kW"), f(back.imag / 1e3, 2, "kvar")]
        self.assertEqual(answers, ["62.8 rad/s", "88.8 rad/s", "3948 rad/s\u00b2", "0.272 rad/(s\u00b7V)", "12.1 rad/(s\u00b2\u00b7V)",
                                   "20.4 A", MINUS + "6.1 A", "21.3 A", "22.7 A", "293.9 V", "22.7 A", "9.85 kW", MINUS + "1.74 kvar"])
        for language in ("en", "zh-CN"):
            for string in answers + ["0.09" + DEGREE, "50 \u00b5s"]:
                self.assertIn(string, self.text(language=language))

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["against_bandwidth"]
        values = [f"{bandwidth:g} Hz" for bandwidth in lab.BANDWIDTHS]
        wanted = []
        for row in rows:
            readouts = [f(1e3 * v(row["settling_time"]), 1, "ms"), f(v(row["peak_angle"]), 1) + DEGREE, f(v(row["frequency_peak"]), 1, "Hz")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts},
                           "drawn": readouts + [f"{v(row['bandwidth']):g} Hz", f(1e3 * v(row["peak_time"]), 1, "ms")]})
        self.frames_show("ps14-jump", values, wanted)
        data = self.manifest("ps14-jump")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "20 Hz")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.BANDWIDTHS))
        # The frames differ visibly: from one step to the next the settling time changes by a quarter at least, and
        # no response leaves the time axis before it has settled.
        times = [v(row["settling_time"]) for row in rows]
        self.assertTrue(all(b < 0.8 * a for a, b in zip(times, times[1:])), "two neighbouring frames differ too little to be seen")
        self.assertLess(times[0], figures.JUMP_WINDOW)
        self.assertLess(max(v(row["peak_angle"]) for row in rows), 30.0)
        # A read-out is short enough for the page.
        for step in data["steps"]:
            for readout in step["readouts"]:
                self.assertLessEqual(len(readout["value"]["en"]), 24)

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"]).replace("&#8203;", "")
        for name in ("ps14-converter.svg", "ps14-converter.zh-CN.narrow.svg"):
            for string in ("PLL", "11.11 kVA"):
                self.assertIn(string, strip(name), name)
        for name in ("ps14-loop.svg", "ps14-loop.zh-CN.narrow.svg"):
            for string in ("177.7 rad/s", "15791 rad/s\u00b2", "20 Hz", "0.707", "vq/V"):
                self.assertIn(string, strip(name), name)
            self.assertNotIn("vq/vd", strip(name), name)
        for name in ("ps14-circle.svg", "ps14-circle.zh-CN.narrow.svg"):
            for string in ("22.7 A", "20.4 A", "\u00b19.9 A", "\u00b14.84 kvar", "0.49 kW", "10 kW"):
                self.assertIn(string, strip(name), name)
        for name in ("ps14-injection.svg", "ps14-injection.zh-CN.narrow.svg"):
            for string in ("9.40 kW", "3.42 kvar", MINUS + "0.73 kvar", "10 kVA", "20 Hz"):
                self.assertIn(string, strip(name), name)
        self.assertEqual(f(v(self.r["injection"]["at_peak_of_angle"]["reactive_power"]) / 1e3, 2, "kvar"), MINUS + "0.73 kvar")
        # The circle is round: one scale for both axes.
        circle = outputs[f"{figures.OUT}/ps14-circle.svg"]
        xs, ys = zip(*[(float(a), float(b)) for a, b in re.findall(r"(-?[\d.]+),(-?[\d.]+)", re.search(r'<polyline points="([^"]+)" class="s1 thick"', circle).group(1))])
        self.assertAlmostEqual(max(xs) - min(xs), max(ys) - min(ys), delta=0.05)
        # Every figure says that its data are assumed or that it is a calculation, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)

    def test_the_lesson_says_what_the_converter_is(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("representative and assumed", en)
        self.assertIn("有代表性的假设值", zh)
        self.assertIn("is assumed", en)
        self.assertIn("[The dq frame and the current loop](../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.md)", en)
        self.assertIn("(../../power-electronics/ac-dc-and-dc-ac/dq-frame-and-current-loop.zh-CN.md)", zh)
        self.assertIn("(../../foundations/signals/feedback-loop-gain-and-stability-margins.md)", en)
        self.assertIn("(../../foundations/signals/feedback-loop-gain-and-stability-margins.zh-CN.md)", zh)
        self.assertTrue(en.rstrip().endswith("Next: [Grid codes, reactive support and fault ride-through](grid-codes-and-fault-ride-through.md)."))
        self.assertTrue(zh.rstrip().endswith("下一课：[并网导则、无功支撑与故障穿越](grid-codes-and-fault-ride-through.zh-CN.md)。"))
        self.assertIn("no external source is reproduced or needed to follow it", en)
        self.assertIn("没有转载任何外部资料", zh)
        for term in ("跟网型", "构网型", "锁相环（PLL）", "母线 4", "孤岛"):
            self.assertIn(term, zh)


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, "labs/power-systems/ps_pll.py", ["--bandwidth", "0"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "numerical-simulation")
        self.assertEqual(len(result["against_bandwidth"]), len(lab.BANDWIDTHS))
        for bad in (["--reactive", "9000"], ["--damping", "nan"], ["--damping", "0.1"], ["--jump-deg", "120"], ["--power", "inf"], ["--settle-band", "0"]):
            failed = course.run_cli("labs/power-systems/ps_pll.py", *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)


if __name__ == "__main__":
    unittest.main()
