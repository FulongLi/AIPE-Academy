"""The lesson "Conducted EMI and filter design": every number taught is computed by its lab, the statements the lesson
makes about those numbers hold, the running design is the cell of the switching-cell lab, every frame of the interactive
figure shows what the lab computes for its step, and nothing in it claims to be a measurement or a limit of a standard."""
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f

import emi_conducted as lab  # noqa: E402
import switching_cell  # noqa: E402
import e2_conducted_emi as figures  # noqa: E402

MU = "\u03bc"
OMEGA = "\u03a9"
DBUV = "dB" + MU + "V"


def v(quantity: dict) -> float:
    return quantity["value"]


class ConductedEmi(course.LessonChecks, unittest.TestCase):
    SLUG = "conducted-emi-and-filter-design"
    FOLDER = "curriculum/power-electronics/practical-design"
    MODULE = "pe.emi-pcb"
    FIGURES = figures
    INTERACTIVE = ("e2-filter",)
    # The running design (24 V, 12 V, 2.5 A, 100 kHz) and the assumed values the lesson states: 50 Ohm per line, hence
    # 100 and 25; an edge of 40 ns; 20 pF of stray capacitance; an input capacitor of 10 uF with 50 mOhm; the limit of
    # 52 dB(uV) from 250 kHz to 20 MHz; a filter capacitor of 2.2 uF. And the round figures of the rules: 20 and 40 dB
    # per decade, 20 log10.
    GIVEN = ["24", "12", "2.5", "100", "50", "25", "40", "20", "10", "52", "250", "2.2", "2.4"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def quoted(self) -> list[str]:
        r = self.r
        dm, cm, lim, flt, after = r["differential_mode"], r["common_mode"], r["limit"], r["filter"], r["after"]["with_parasitics"]
        khz = lambda q, digits=1: f(v(q) / 1e3, digits, "kHz")
        db = lambda q: f(v(q), 1, "dB")
        last_cm = flt["common_mode"]["attenuation"][-1]
        return [
            khz(dm["envelope"]["first_corner"]), f(v(dm["envelope"]["second_corner"]) / 1e6, 2, "MHz"),
            f(1e3 * v(cm["current_pulse"]), 0, "mA"),
            khz(lim["differential_mode"]["deciding_harmonic"]["frequency"], 0),
            f(v(dm["harmonics"][2]["current_rms"]), 3, "A"),
            f(1e3 * v(dm["input_capacitor_impedance_at_deciding_harmonic"]), 1, "m" + OMEGA),
            f(v(lim["differential_mode"]["level"]), 1, DBUV), f(v(lim["common_mode"]["level"]), 1, DBUV),
            db(lim["differential_mode"]["required_attenuation"]), db(lim["common_mode"]["required_attenuation"]),
            f(1e6 * v(cm["harmonics"][2]["current_rms"]), 0, MU + "A"),
            f(1e6 * v(flt["differential_mode"]["inductance"]), 0, MU + "H"), khz(flt["differential_mode"]["corner_frequency"]),
            f(1e3 * v(flt["common_mode"]["inductance"]), 1, "mH"),
            db(after["dm"]["smallest_margin"]), db(after["cm"]["smallest_margin"]),
            db(last_cm["with_parasitics"]), db(last_cm["ideal_parts"]),
        ]

    # ---- the givens are the lab's defaults
    def test_the_givens_are_the_defaults_of_the_lab(self):
        i = self.r["inputs"]
        self.assertEqual([v(i["v_high"]), v(i["frequency"]), v(i["line_impedance"]), v(i["limit"]), v(i["margin"])], [24.0, 100e3, 50.0, 52.0, 6.0])
        self.assertEqual([v(i["edge_time"]), v(i["stray_capacitance"]), v(i["input_capacitance"]), v(i["input_esr"])], [40e-9, 20e-12, 10e-6, 0.05])
        self.assertEqual([v(self.r["limit"]["from"]), v(self.r["limit"]["to"])], [250e3, 20e6])
        self.assertEqual(v(self.r["filter"]["differential_mode"]["capacitance"]), 2.2e-6)
        self.assertEqual([v(self.r["differential_mode"]["path_impedance"]), v(self.r["common_mode"]["path_impedance"])], [100.0, 25.0])
        self.assertEqual(v(self.r["filter"]["common_mode"]["capacitance_per_line"]), 1e-9)
        self.assertEqual(lab.CHASSIS_ALLOWANCE, 2.4e-9)
        self.assertEqual(v(self.r["filter"]["common_mode"]["largest_total_capacitance_to_chassis"]), 2.4e-9)
        # The parasitics the lesson states: 10 pF across each inductor, 5 nH in series with each capacitor.
        para = self.r["parasitics"]
        self.assertEqual([v(para["capacitance_across_the_dm_inductor"]), v(para["capacitance_across_the_choke"]),
                          v(para["inductance_in_series_with_each_capacitor"])], [10e-12, 10e-12, 5e-9])
        for value in ("40 ns", "20 pF", "10 uF", "0.05 Ohm", "50 Ohm", "52 dB(uV)", "250 kHz", "20 MHz", "2.2 uF", "2.4 nF", "10 pF", "5 nH"):
            self.assertTrue(any(value in line for line in lab.ASSUMED), value)
        self.assertTrue(any("no standard" in line for line in lab.ASSUMED))

    # ---- one design: the switching cell
    def test_the_running_design_is_the_switching_cell(self):
        cell = switching_cell.analyse(simulate=False)
        run = self.r["running_design"]
        self.assertEqual([v(cell["inputs"]["v_high"]), v(cell["buck"]["output_voltage"]), v(cell["buck"]["inductor_current"]),
                          v(cell["inputs"]["frequency"])], [24.0, 12.0, 2.5, 100e3])
        self.assertAlmostEqual(v(run["input_current_average_without_edges"]), v(cell["buck"]["upper_position"]["average"]), places=12)
        self.assertAlmostEqual(v(run["input_current_rms_without_edges"]), v(cell["buck"]["upper_position"]["rms"]), places=12)
        self.assertEqual(v(run["inductor_ripple"]), v(cell["buck"]["inductor_ripple"]))
        # Alternative text of Figure 2: 5 microseconds of every 10, from 2.3 A to 2.7 A.
        self.assertEqual([1e6 * v(run["on_time"]), v(run["pulse_from"]), v(run["pulse_to"])], [5.0, 2.3, 2.7])
        self.assertEqual((v(run["pulse_from"]), v(run["pulse_to"])), (v(cell["buck"]["inductor_current_min"]), v(cell["buck"]["inductor_current_max"])))

    # ---- the statements the lesson makes about its numbers
    def test_statements_of_the_lesson(self):
        r = self.r
        dm, cm, lim, flt, after = r["differential_mode"], r["common_mode"], r["limit"], r["filter"], r["after"]
        rows = {row["order"]: row for row in r["spectrum"]}
        # The envelope and its corners, by hand; no harmonic exceeds it.
        self.assertAlmostEqual(v(dm["envelope"]["first_corner"]), 1.0 / (math.pi * 5e-6), places=6)
        self.assertAlmostEqual(v(dm["envelope"]["second_corner"]), 1.0 / (math.pi * 40e-9), places=3)
        for row in dm["harmonics"]:
            bound = 2.0 * 2.7 * 0.5 * min(1.0, 1.0 / (math.pi * v(row["frequency"]) * 5e-6)) * min(1.0, 1.0 / (math.pi * v(row["frequency"]) * 40e-9))
            self.assertLessEqual(v(row["current_amplitude"]), bound)
        # "takes almost all of this current": the input capacitor is far below the 100 Ohm beside it.
        self.assertLess(v(dm["input_capacitor_impedance_at_deciding_harmonic"]), 0.001 * 100.0)
        # "each measuring impedance reads half of it"
        third = dm["harmonics"][2]
        self.assertAlmostEqual(v(third["line_level"]),
                               20.0 * math.log10(v(third["current_rms"]) * v(dm["input_capacitor_impedance_at_deciding_harmonic"]) / 2.0 / 1e-6), delta=0.01)
        # The common-mode pulse is C dv/dt, and its odd harmonics are all close to 192 uA up to the edge corner.
        self.assertAlmostEqual(v(cm["current_pulse"]), 20e-12 * 24.0 / 40e-9, places=12)
        self.assertEqual(f(1e6 * v(cm["envelope"]["flat_current_between_the_corners"]), 0, MU + "A"), "192 " + MU + "A")
        for row in cm["harmonics"][::2]:
            self.assertAlmostEqual(v(row["current_amplitude"]), 192e-6, delta=2e-6)
        # The second corner is the edge's: a slower edge lowers only the harmonics above it.
        slow = lab.analyse(edge_time=160e-9, sweep=False)
        self.assertAlmostEqual(v(slow["spectrum"][2]["dm_before"]), v(rows[3]["dm_before"]), delta=0.05)
        self.assertLess(v(slow["spectrum"][198]["cm_before"]), v(rows[199]["cm_before"]) - 6.0)
        # The level is 20 log10(V / 1 uV), and A = L - L_lim + M with M = 6 dB.
        self.assertAlmostEqual(lab.dbuv(1e-3), 60.0, places=9)
        for mode in ("differential_mode", "common_mode"):
            self.assertAlmostEqual(v(lim[mode]["required_attenuation"]), v(lim[mode]["level"]) - 52.0 + 6.0, places=9)
            # The lowest harmonic inside the range, the third, decides: every later one asks for a higher corner.
            self.assertTrue(lim[mode]["the_lowest_harmonic_in_the_range_decides"])
            self.assertEqual(lim[mode]["deciding_harmonic"]["order"], 3)
            corners = [v(row["required_corner"]) for row in lim[mode]["first_harmonics_that_need_a_filter"]]
            self.assertEqual(min(corners), corners[0])
            self.assertAlmostEqual(v(lim[mode]["required_corner"]), 300e3 / 10.0 ** (v(lim[mode]["required_attenuation"]) / 40.0), places=6)
        self.assertLess(100e3 * 2, v(lim["from"]))                       # the first two harmonics lie below the range
        self.assertAlmostEqual(20.0 * math.log10(2.0), 6.0, delta=0.03)   # two equal contributions in phase
        # Step 4: the next available inductor at or above the least one, and its corner by hand.
        least = v(flt["differential_mode"]["least_inductance"])
        self.assertEqual(min(x for x in lab.DM_INDUCTANCES if x >= least), 10e-6)
        self.assertAlmostEqual(v(flt["differential_mode"]["corner_frequency"]), 1.0 / (2.0 * math.pi * math.sqrt(10e-6 * 2.2e-6)), places=6)
        self.assertLessEqual(v(flt["differential_mode"]["corner_frequency"]), v(lim["differential_mode"]["required_corner"]))
        # Step 5: 1 nF per line is the largest available value within the permitted current, and the choke follows.
        self.assertLessEqual(2.0 * 1e-9, v(flt["common_mode"]["largest_total_capacitance_to_chassis"]))
        self.assertGreater(2.0 * 1.5e-9, v(flt["common_mode"]["largest_total_capacitance_to_chassis"]))
        self.assertEqual(min(x for x in lab.CM_INDUCTANCES if x >= v(flt["common_mode"]["least_inductance"])), 3.3e-3)
        # Step 6 and Figure 6: with parasitics both modes keep the margin, the lowest harmonic is the closest one,
        # and the two together stay below the limit.
        for mode in ("dm", "cm"):
            self.assertGreaterEqual(v(after["with_parasitics"][mode]["smallest_margin"]), 6.0)
            self.assertEqual(v(after["with_parasitics"][mode]["at"]), 300e3)
            self.assertLess(v(after["before_filtering"][mode]["margin_at_lowest_harmonic"]), 0.0)
        self.assertGreater(v(after["with_parasitics"]["sum"]["smallest_margin"]), 0.0)
        # "Above its self-resonance ... the attenuation stops rising": the self-resonances lie inside the range.
        self.assertLess(v(flt["differential_mode"]["capacitor_self_resonance"]), 20e6)
        self.assertLess(v(flt["common_mode"]["choke_self_resonance"]), 20e6)
        # "At its corner an undamped filter amplifies."
        parts = lab.parts_of(r)
        self.assertLess(lab.attenuation_curve(parts, "dm", False, [v(flt["differential_mode"]["corner_frequency"])])[0][1], -10.0)

    def test_alternative_texts(self):
        r = self.r
        rows = {row["order"]: row for row in r["spectrum"]}
        # Figure 4: the differential mode falls from 99, the common mode stays near 71.
        self.assertEqual(f(v(rows[1]["dm_before"]), 0), "99")
        for order in (1, 3, 11):
            self.assertEqual(f(v(rows[order]["cm_before"]), 0), "71")
        for order in (31, 61):
            self.assertAlmostEqual(v(rows[order]["cm_before"]), 71.0, delta=1.5)
        # Figure 5: with parasitics the attenuation stops rising near 1 MHz and stays around 70 dB.
        parts = lab.parts_of(r)
        real = dict(lab.attenuation_curve(parts, "dm", True, [1e6, 3e6, 5e6, 10e6, 20e6]))
        for frequency in (3e6, 5e6, 10e6, 20e6):
            self.assertAlmostEqual(real[frequency], 70.0, delta=3.0)
        self.assertLess(abs(real[20e6] - real[1e6]), 10.0)
        ideal = dict(lab.attenuation_curve(parts, "dm", False, [1e6, 10e6]))
        self.assertAlmostEqual(ideal[10e6] - ideal[1e6], 40.0, delta=0.1)
        # Figure 6: both fall further towards 20 MHz.
        for key in ("dm_real", "cm_real"):
            self.assertLess(v(rows[199][key]), v(rows[3][key]) - 20.0)

    def test_try_it_and_answers(self):
        # Prediction: edges four times faster raise the high harmonics only, and neither filter changes.
        fast = lab.analyse(edge_time=10e-9, sweep=False)
        self.assertAlmostEqual(40e-9 / 10e-9, 4.0)
        for key in ("dm_before", "cm_before"):
            self.assertAlmostEqual(v(fast["spectrum"][2][key]), v(self.r["spectrum"][2][key]), delta=0.05)
            self.assertGreater(v(fast["spectrum"][198][key]), v(self.r["spectrum"][198][key]) + 6.0)
        for mode in ("differential_mode", "common_mode"):
            self.assertEqual(v(fast["filter"][mode]["inductance"]), v(self.r["filter"][mode]["inductance"]))
        self.assertEqual(fast["after"]["verdict"], "limit and margin met")
        # The third command: 2.2 uH is too little.
        self.assertEqual(lab.analyse(dm_inductance=2.2e-6, sweep=False)["after"]["verdict"], "above the assumed limit")
        # Answers 2 to 5.
        self.assertEqual(f(lab.dbuv(2e-3), 1, DBUV), "66.0 " + DBUV)
        self.assertEqual([f(1e-3 / (math.pi * 2e-6), 0, "kHz"), f(1e-6 / (math.pi * 25e-9), 1, "MHz")], ["159 kHz", "12.7 MHz"])
        corner = 450e3 / 10.0 ** (30.0 / 40.0)
        self.assertEqual([f(corner / 1e3, 1, "kHz"), f(1e6 / ((2.0 * math.pi * corner) ** 2 * 1e-6), 2, MU + "H")], ["80.0 kHz", "3.96 " + MU + "H"])
        # Answer 5: of 0.68, 1 and 1.5 nF the pair of 1 nF is the largest within 2.4 nF, as the lab chooses; 3.52 mH for 60 kHz.
        self.assertEqual(max(c for c in (0.68e-9, 1e-9, 1.5e-9) if 2.0 * c <= 2.4e-9), v(self.r["filter"]["common_mode"]["capacitance_per_line"]))
        self.assertTrue({0.68e-9, 1e-9, 1.5e-9} <= set(lab.CHASSIS_CAPACITANCES))
        self.assertEqual(f(1e3 / ((2.0 * math.pi * 60e3) ** 2 * 2e-9), 2, "mH"), "3.52 mH")
        for language in ("en", "zh-CN"):
            for string in ("66.0 " + DBUV, "159 kHz", "12.7 MHz", "80.0 kHz", "3.96 " + MU + "H", "3.52 mH"):
                self.assertIn(string, self.text(language=language))

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        data = self.manifest("e2-filter")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual([step["value"]["en"] for step in data["steps"]], [f"{1e6 * x:g} {MU}H" for x in lab.DM_INDUCTANCES])
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "10 " + MU + "H")
        self.assertEqual(lab.DM_INDUCTANCES[data["default"]], v(self.r["filter"]["differential_mode"]["inductance"]))
        needed = f(v(self.r["limit"]["differential_mode"]["required_attenuation"]), 1, "dB")
        verdicts = set()
        for step, row in zip(data["steps"], self.r["against_dm_inductance"]):
            self.assertAlmostEqual(step["number"], 1e6 * v(row["dm_inductance"]))
            corner = f(v(row["corner_frequency"]) / 1e3, 1, "kHz")
            wanted = [f(v(row["attenuation_at_deciding_harmonic"]), 1, "dB"), f(v(row["smallest_margin"]), 1, "dB")]
            self.assertEqual([readout["label"]["en"] for readout in step["readouts"]], ["Attenuation at 300 kHz", "Below the assumed limit", "Verdict"])
            for language in ("en", "zh-CN"):
                self.assertEqual([readout["value"][language] for readout in step["readouts"][:2]], wanted)
                for string in wanted + [corner, step["value"]["en"]]:
                    self.assertIn(string, step["alt"][language])
                self.assertIn(step["readouts"][2]["value"][language], step["alt"][language])
            self.assertEqual(step["readouts"][2]["value"]["en"], row["verdict"])
            self.assertEqual(step["readouts"][2]["value"]["zh-CN"], figures.VERDICTS[row["verdict"]])
            verdicts.add(row["verdict"])
            for name, content in self.frame_texts("e2-filter", step).items():
                for string in wanted + [corner, step["value"]["en"], needed, "300 kHz"]:
                    self.assertIn(string, content, name)
            # What a row says is what the circuit model gives for that inductance.
            parts = {**lab.parts_of(self.r), "dm_inductance": v(row["dm_inductance"])}
            self.assertAlmostEqual(v(row["attenuation_at_deciding_harmonic"]), lab.attenuation_curve(parts, "dm", True, [300e3])[0][1], places=9)
            self.assertAlmostEqual(v(row["smallest_margin"]), 52.0 - v(self.r["limit"]["differential_mode"]["level"])
                                   + v(row["attenuation_at_deciding_harmonic"]), places=9)
            self.assertEqual(row["verdict"], lab.verdict(v(row["smallest_margin"]), 6.0))
            self.assertAlmostEqual(v(row["corner_frequency"]), 1.0 / (2.0 * math.pi * math.sqrt(v(row["dm_inductance"]) * 2.2e-6)), places=6)
        self.assertEqual(len(verdicts), 3)  # the slider passes through all three verdicts

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        r = self.r
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"])
        lim, after = r["limit"], r["after"]["with_parasitics"]
        dm_level, cm_level = f(v(lim["differential_mode"]["level"]), 1, DBUV), f(v(lim["common_mode"]["level"]), 1, DBUV)
        for name in ("e2-limit.svg", "e2-limit.zh-CN.narrow.svg"):
            for string in (dm_level, cm_level, f(v(lim["differential_mode"]["required_attenuation"]), 1, "dB"),
                           f(v(lim["common_mode"]["required_attenuation"]), 1, "dB"), "52 " + DBUV, "250 kHz", "20 MHz", "300 kHz"):
                self.assertIn(string, strip(name), name)
        for name in ("e2-after.svg", "e2-after.zh-CN.narrow.svg"):
            for string in (f(v(after["dm"]["smallest_margin"]), 1, "dB"), f(v(after["cm"]["smallest_margin"]), 1, "dB"), "52 " + DBUV):
                self.assertIn(string, strip(name), name)
        for string in ("63.7 kHz", "7.96 MHz", "40 ns"):
            self.assertIn(string, strip("e2-dm-source.svg"))
        for string in ("192 " + MU + "A", "7.96 MHz", "12 mA", "20 pF", "40 ns", "24 V"):
            self.assertIn(string, strip("e2-cm-source.svg"))
        self.assertIn("50 " + OMEGA, strip("e2-paths.svg"))
        # The key picture is a drawn circuit: both modes, the chassis and the stray capacitance are named in it.
        for name, words in (("e2-paths.svg", ("differential-mode current: out on one line and back on the other", "common-mode current: out on both lines", "chassis", "converter")), ("e2-paths.zh-CN.narrow.svg", ("差模", "共模", "机壳", "变换器"))):
            for word in words:
                self.assertIn(word, strip(name), name)
            self.assertEqual(strip(name).count("50 " + OMEGA), 3, name)  # two resistors and the description
        # No figure imitates an instrument; each says that it is a calculation or a model, and where a limit is drawn,
        # that it is assumed.
        for name in ("e2-dm-source", "e2-cm-source", "e2-limit", "e2-filter", "e2-after"):
            for tail, words in ((".svg", ("not a measurement", "not measured")), (".zh-CN.svg", ("不是测量值",))):
                drawn = outputs[f"{figures.OUT}/{name}{tail}"]
                joined = " ".join(re.sub(r"<[^>]+>", " ", drawn).split()) + strip(name + tail)
                self.assertTrue(any(word in joined for word in words), name + tail)
        for name in ("e2-limit", "e2-after", "e2-filter"):
            self.assertIn("assumed limit", " ".join(re.sub(r"<[^>]+>", " ", outputs[f"{figures.OUT}/{name}.svg"]).split()), name)
            self.assertIn("假设", strip(name + ".zh-CN.svg"), name)

    def test_the_lesson_is_a_model_and_names_standards_for_orientation_only(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("prepares for the laboratory and does not replace it", en)
        self.assertIn("为实验室做准备，但不能代替实验室", zh)
        self.assertIn("not a prediction of a measured spectrum and not compliance guidance", en)
        self.assertIn("不是对实测频谱的预测，也不是合规指导", zh)
        self.assertIn("assumed and taken from no standard", en)
        self.assertIn("不取自任何标准", zh)
        self.assertIn("none is reproduced here", en)
        self.assertIn("不引用其中任何内容", zh)
        # A standard is named once, for orientation; no clause, class or edition is cited.
        for text in (en, zh):
            self.assertEqual(text.count("CISPR"), 1)
            self.assertIsNone(re.search(r"CISPR\s*\d|IEC\s*\d|EN\s*\d{3}|FCC|[Cc]lass [AB]\b|quasi-peak|准峰值", text))
        # The lesson on the input filter and the loop, planned when this one was written, is linked now.
        for language, tail in (("en", ".md"), ("zh-CN", ".zh-CN.md")):
            self.assertIn(f"](../modelling-and-control/input-filter-design-and-loop-interaction{tail})", self.text(language=language))
        # The neighbours on either side are linked, each edition to its own language.
        for language, tail in (("en", ".md"), ("zh-CN", ".zh-CN.md")):
            for slug in ("switching-loops-and-pcb-layout", "grounding-and-shielding"):
                self.assertIn(f"]({slug}{tail})", self.text(language=language))
                self.assertTrue((course.ROOT / self.FOLDER / f"{slug}{tail}").is_file())
        # The cap on the chassis capacitors is an assumed allowance of the equipment, not a mains figure.
        self.assertIn("2.4 nF in all (assumed, taken from no standard)", self.text())
        self.assertIn("2.4 nF（假设值，不取自任何标准）", self.text(language="zh-CN"))
        for text in (self.text(), self.text(language="zh-CN")):
            self.assertIsNone(re.search(r"230|0\.2 mA|adapter|适配器", text))
        # In Chinese "一次谐波" is the fundamental: the lesson does not use it for "a harmonic".
        self.assertNotIn("一次谐波", self.text(language="zh-CN").replace("某一次谐波", ""))


if __name__ == "__main__":
    unittest.main()
