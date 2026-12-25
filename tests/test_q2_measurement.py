"""The lesson on measuring voltage, current and time: beside the checks every picture-first lesson inherits, the
statements the lesson makes about its numbers, its agreement with the lesson on periodic waveforms, its self-check
answers, its links, and the numbers of every frame of its interactive figure."""
import math
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lesson_checks import ROOT, LessonChecks, catalogue, f, v  # noqa: E402

import measurement_basics as lab  # noqa: E402
import periodic_waveforms  # noqa: E402
import q2_measurement as figures  # noqa: E402

MU = "\u03bc"
SLUG = "measuring-voltage-current-and-time"
WAVEFORMS = "curriculum/foundations/circuits/periodic-waveforms-average-rms-and-harmonics.md"
DEVICES = "curriculum/power-electronics/devices-and-components/conduction-and-switching-behaviour.md"


def drawn(name: str) -> str:
    return re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / name).read_text(encoding="utf-8")).replace("\u200b", "")


def rate(row: dict) -> str:
    hertz = v(row["sample_rate"])
    return f(hertz / 1e6, 0, "MHz") if hertz >= 1e6 else f(hertz / 1e3, 0, "kHz")


def count(row: dict) -> str:
    return f"{v(row['samples_per_period']):.2f}".rstrip("0").rstrip(".")


class Measurement(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/foundations/electronics", "f.electronics"
    FIGURES = figures
    GIVEN = ["90"]  # a rise time is counted from 10 % to 90 % of the step
    LEAST_DELIMITERS = 12
    INTERACTIVE = ("q2-sampling",)

    def quoted(self) -> list[str]:
        """What the lab computes now, formatted as the lesson prints it."""
        d = lab.analyse()
        i, r, shunt, o, s, b = d["inputs"], d["readings"], d["shunt"], d["oscilloscope"], d["sampling"], d["bandwidth"]
        high, low = d["loading"]
        sine, square, triangle = d["average_responding"]["waveforms"]
        steps = {v(row["samples_per_period"]): row for row in s["against_sample_rate"]}
        slow, fast = b["instruments"]
        return [
            f(v(i["high"]), 0, "V"), f(1e6 * v(i["period"]), 0, MU + "s"), f(v(r["dc_voltmeter"]), 0, "V"),
            f(v(r["true_rms_meter_with_the_dc_part"]), 2, "V"),
            f(v(i["meter_resistance"]) / 1e6, 0, "MΩ"), f(v(high["voltage_with_the_meter"]), 2, "V"), f(-100 * v(high["error"]), 1, "%"),
            f(-100 * v(low["error"]), 3, "%"),
            f(1e3 * v(shunt["resistance"]), 0, "mΩ"), f(v(shunt["current"]), 1, "A"), f(1e3 * v(shunt["voltage_drop"]), 0, "mV"),
            f(1e3 * v(shunt["dissipation"]), 1, "mW"),
            f(v(sine["true_rms_of_the_alternating_part"]), 0, "V"), f(v(i["ripple_peak_to_peak"]), 1, "A"),
            f(v(d["average_responding"]["form_factor_of_a_sine"]), 3), f(v(square["true_rms_of_the_alternating_part"]), 2, "V"),
            f(v(square["shown"]), 2, "V"), f(100 * v(square["error"]), 1, "%"),
            f(1e3 * v(triangle["true_rms_of_the_alternating_part"]), 1, "mA"), f(1e3 * v(triangle["shown"]), 1, "mA"), f(-100 * v(triangle["error"]), 1, "%"),
            f(v(o["divisions_from_bottom_to_top_of_the_waveform"]), 1), f(v(o["trigger"]["level"]), 0, "V"),
            f(v(s["signal_frequency"]) / 1e3, 0, "kHz"), f(v(steps[1.25]["sample_rate"]) / 1e3, 0, "kHz"), count(steps[1.25]),
            count(steps[20.0]), count(steps[10.0]), f(v(steps[1.25]["apparent_frequency"]) / 1e3, 0, "kHz"),
            f(v(s["least_sample_rate_for_the_frequency"]) / 1e3, 0, "kHz"),
            f(1e9 * v(b["edge"]), 0, "ns"), f(v(fast["bandwidth"]) / 1e6, 0, "MHz"), f(v(slow["bandwidth"]) / 1e6, 0, "MHz"),
            f(v(b["gain_for_a_sine_at_the_bandwidth"]), 3), f(v(b["rise_time_times_bandwidth"]), 2), f(1e9 * v(slow["own_rise_time"]), 2, "ns"), f(1e9 * v(b["ramp_from_zero_to_full"]), 1, "ns"),
            f(1e9 * v(slow["shown_rise_time_by_the_root_sum_of_squares"]), 1, "ns"), f(1e9 * v(fast["shown_rise_time_by_the_root_sum_of_squares"]), 1, "ns"),
            f(1e9 * v(slow["shown_rise_time_of_the_straight_ramp"]), 1, "ns"), f(1e9 * v(fast["shown_rise_time_of_the_straight_ramp"]), 1, "ns"),
            f(v(i["duty"]), 1),
        ]

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        i, r = d["inputs"], d["readings"]
        # Figure 1: 24 V for 5 us of every 10 us; the three readings are different.
        self.assertAlmostEqual(1e6 * v(r["oscilloscope"]["time_at_the_high_level"]), 5.0)
        self.assertNotAlmostEqual(v(r["dc_voltmeter"]), v(r["true_rms_meter_with_the_dc_part"]), places=1)
        # The dividers: two resistors of 1 MOhm and of 1 kOhm, 12 V without the meter, and the meter reads low.
        high, low = d["loading"]
        self.assertEqual((v(high["upper_resistor"]), v(high["lower_resistor"]), v(low["upper_resistor"]), v(low["lower_resistor"])), (1e6, 1e6, 1e3, 1e3))
        for row in (high, low):
            self.assertAlmostEqual(v(row["voltage_without_the_meter"]), 12.0)
            self.assertLess(v(row["error"]), 0.0)
        # The alternating part of the rectangle is a square wave of +-12 V; the meter shows too much for it, too
        # little for the triangle, and the sine exactly.
        sine, square, triangle = d["average_responding"]["waveforms"]
        self.assertAlmostEqual(max(abs(v(p["value"])) for p in square["curve"]), 12.0)
        self.assertAlmostEqual(v(sine["error"]), 0.0, places=12)
        self.assertGreater(v(square["error"]), 0.0)
        self.assertLess(v(triangle["error"]), 0.0)
        self.assertAlmostEqual(v(d["average_responding"]["form_factor_of_a_sine"]), v(sine["true_rms_of_the_alternating_part"]) / v(sine["average_of_the_magnitude"]))
        # The grid: 5 V and 2 us per division, 5 divisions for a period, trigger at 12 V on the rising edge.
        o = d["oscilloscope"]
        self.assertEqual((v(o["volts_per_division"]), round(1e6 * v(o["time_per_division"]), 9), v(o["divisions_from_one_rising_edge_to_the_next"])), (5.0, 2.0, 5.0))
        self.assertEqual((o["trigger"]["edge"], v(o["trigger"]["level"])), ("rising", 12.0))
        self.assertEqual((o["divisions_across"], o["divisions_upwards"]), (10, 8))
        # Sampling: 20 samples and 5 samples show 100 kHz; 1.25 show the distance to the sample rate, 125 - 100 kHz.
        steps = {v(row["samples_per_period"]): row for row in d["sampling"]["against_sample_rate"]}
        for per_period in (20.0, 10.0, 5.0):
            self.assertAlmostEqual(v(steps[per_period]["apparent_frequency"]), 100e3)
        self.assertAlmostEqual(v(steps[1.25]["apparent_frequency"]), v(steps[1.25]["sample_rate"]) - v(d["sampling"]["signal_frequency"]))
        self.assertAlmostEqual(v(d["sampling"]["least_sample_rate_for_the_frequency"]), 2 * v(d["sampling"]["signal_frequency"]))
        for row in steps.values():
            self.assertEqual(row["frequency_is_shown_right"], v(row["samples_per_period"]) > 2)
        # Bandwidth: B = 1 / (2 pi tau); the rule lies within a few percent of the ramp; the slower instrument shows
        # mostly itself (its own rise time is the larger part of what it shows).
        slow, fast = d["bandwidth"]["instruments"]
        self.assertAlmostEqual(v(slow["bandwidth"]) * 2 * math.pi * v(slow["time_constant"]), 1.0)
        self.assertAlmostEqual(v(slow["own_rise_time"]), v(slow["time_constant"]) * math.log(9.0))
        self.assertGreater(v(slow["own_rise_time"]), v(d["bandwidth"]["edge"]))
        # The printed own rise time and the printed edge give the printed result of the rule.
        self.assertEqual(f(math.hypot(float(f(1e9 * v(slow["own_rise_time"]), 2)), 1e9 * v(d["bandwidth"]["edge"])), 1),
                         f(1e9 * v(slow["shown_rise_time_by_the_root_sum_of_squares"]), 1))
        self.assertAlmostEqual(v(d["bandwidth"]["ramp_from_zero_to_full"]), v(d["bandwidth"]["edge"]) / 0.8)
        self.assertLess(v(fast["own_rise_time"]), 0.2 * v(d["bandwidth"]["edge"]))
        for instrument in (slow, fast):
            self.assertAlmostEqual(v(instrument["rule_over_ramp"]), 1.0, delta=0.03)
        self.assertEqual(f(v(i["duty"]) * v(i["high"]), 0, "V"), f(v(r["dc_voltmeter"]), 0, "V"))
        self.assertAlmostEqual(math.sqrt(v(i["duty"])) * v(i["high"]), v(r["true_rms_meter_with_the_dc_part"]))

    def test_the_readings_are_those_of_the_lesson_on_periodic_waveforms(self):
        other = periodic_waveforms.analyse()
        r = lab.analyse()["readings"]
        self.assertAlmostEqual(v(r["dc_voltmeter"]), v(other["rectangle"]["average"]))
        self.assertAlmostEqual(v(r["true_rms_meter_with_the_dc_part"]), v(other["rectangle"]["rms"]))
        body = (ROOT / WAVEFORMS).read_text(encoding="utf-8")
        for string in (f(v(r["true_rms_meter_with_the_dc_part"]), 2, "V"), f(v(r["dc_voltmeter"]), 0, "V")):
            self.assertIn(string, body)
        self.assertEqual((v(other["inputs"]["high"]), v(other["inputs"]["duty"]), v(other["inputs"]["frequency"]), v(other["inputs"]["ripple_peak_to_peak"])),
                         tuple(v(lab.analyse()["inputs"][key]) for key in ("high", "duty", "frequency", "ripple_peak_to_peak")))

    def test_self_check_answers(self):
        parallel = 100e3 * 1e6 / (100e3 + 1e6)
        shown = 10 * parallel / (100e3 + parallel)
        factor = lab.FORM_FACTOR
        answers = [f(parallel / 1e3, 1, "kΩ"), f((100e3 + parallel) / 1e3, 1), f(shown, 2, "V"), f(100 * (1 - shown / 5), 1, "%"),
                   f(1e3 * 50 * 1e-3, 0, "mV"), f(50 * 1e-3 * 50, 1, "W"), f(factor, 3), f(100 / factor, 1, "V"),
                   f(6 * 2, 0, "V"), f(1e3 * 4 * 500e-6, 0, "ms"), f(1 / (4 * 500e-6), 0, "Hz"),
                   f(abs(1.0 - 1.2) * 1e3, 0, "kHz"), f(0.35 / 3.5e-9 / 1e6, 0, "MHz")]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"{language}: the answers do not hold {string!r}")
        # The lab gives the same where it can be asked.
        shunt = lab.analyse(shunt_resistance=1e-3, current=50.0)["shunt"]
        self.assertEqual([f(1e3 * v(shunt["voltage_drop"]), 0, "mV"), f(v(shunt["dissipation"]), 1, "W")], answers[4:6])
        fast = lab.analyse(frequency=1e6)["sampling"]["against_sample_rate"]
        self.assertEqual(f(v(next(r for r in fast if abs(v(r["samples_per_period"]) - 1.25) < 1e-9)["apparent_frequency"]) / 1e3, 0, "kHz"), "250 kHz")
        self.assertAlmostEqual(v(lab.analyse()["bandwidth"]["rise_time_times_bandwidth"]) / 3.5e-9 / 1e6, 100.0, delta=0.2)
        # A square wave without a DC part has equal RMS value and rectified average.
        square = lab.analyse()["average_responding"]["waveforms"][1]
        self.assertAlmostEqual(v(square["true_rms_of_the_alternating_part"]), v(square["average_of_the_magnitude"]))
        # The question of 'Try it': at a duty cycle of 0.25 the meter shows too little.
        self.assertLess(v(lab.analyse(duty=0.25)["average_responding"]["waveforms"][1]["error"]), 0.0)

    def test_the_figures_show_what_the_lab_computes(self):
        d = lab.analyse()
        high, low = d["loading"]
        sine, square, triangle = d["average_responding"]["waveforms"]
        slow, fast = d["bandwidth"]["instruments"]
        for suffix in (".svg", ".narrow.svg", ".zh-CN.svg", ".zh-CN.narrow.svg"):
            readings = drawn("q2-readings" + suffix)
            for string in ("16.97 V", "12 V", "24 V"):
                self.assertIn(string, readings, suffix)
            loading = drawn("q2-loading" + suffix)
            for string in (f(v(high["voltage_with_the_meter"]), 2, "V"), f(100 * v(high["error"]), 1, "%"), f(v(low["voltage_with_the_meter"]), 2, "V"),
                           f(100 * v(low["error"]), 3, "%"), "1 MΩ", "1 kΩ", "10 MΩ"):
                self.assertIn(string, loading, suffix)
            self.assertEqual(loading.count("10 MΩ"), 4, suffix)  # in the description, the subtitle and each meter
            meters = drawn("q2-meters" + suffix)
            for string in ("230 V", "12.00 V", "13.33 V", "+11.1 %", "115.5 mA", "111.1 mA", "\u22123.8 %", "0.0 %"):
                self.assertIn(string, meters, suffix)
            scope = drawn("q2-scope" + suffix)
            for string in ("× 2 μs = 10 μs", "× 5 V", "= 24 V", "4.8"):
                self.assertIn(string, scope, suffix)
            bandwidth = drawn("q2-bandwidth" + suffix)
            for string in (f(1e9 * v(slow["shown_rise_time_of_the_straight_ramp"]), 1, "ns"), f(1e9 * v(fast["shown_rise_time_of_the_straight_ramp"]), 1, "ns"),
                           "20 MHz", "200 MHz", "10 ns"):
                self.assertIn(string, bandwidth, suffix)
        # The rectangle of the grid has its edges where the lab puts them: 5 divisions apart, 4.8 divisions tall.
        content = (ROOT / figures.OUT / "q2-scope.svg").read_text(encoding="utf-8")
        points = [tuple(float(x) for x in p.split(",")) for p in max(re.findall(r'<polyline points="([^"]+)"', content), key=len).split()]
        xs = sorted({x for x, _ in points})
        ys = sorted({y for _, y in points})
        self.assertEqual(len(ys), 2)
        self.assertAlmostEqual((ys[1] - ys[0]) / (206.0 / 8), 4.8, places=2)
        rising = [x for (x, y), (x2, y2) in zip(points, points[1:]) if x == x2 and y2 < y]
        self.assertAlmostEqual((rising[1] - rising[0]) / (412.0 / 10), 5.0, places=2)
        self.assertEqual(len(xs), 6)

    def test_every_frame_shows_what_the_lab_computes(self):
        rows = lab.analyse()["sampling"]["against_sample_rate"]
        data = self.manifest("q2-sampling")
        self.assertTrue(6 <= len(data["steps"]) <= 9)
        self.assertEqual((data["parameter"]["kind"], data["parameter"]["id"]), ("range", "sample-rate"))
        self.assertEqual([step["number"] for step in data["steps"]], [v(row["sample_rate"]) / 1e3 for row in rows])
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "125 kHz")
        # From below twice the signal frequency to far above it.
        self.assertLess(data["steps"][0]["number"], 200.0)
        self.assertGreater(data["steps"][-1]["number"], 10 * 200.0 - 1)
        expected, values = [], []
        for row in rows:
            apparent = f(v(row["apparent_frequency"]) / 1e3, 0, "kHz")
            values.append(rate(row))
            expected.append({"readouts": {"en": [count(row), apparent], "zh-CN": [count(row), apparent]}, "drawn": [rate(row), count(row), apparent]})
        self.frames_show("q2-sampling", values, expected)
        for step, row in zip(data["steps"], rows):
            self.assertEqual([r["label"]["en"] for r in step["readouts"]], ["Samples per period", "Apparent frequency"])
            self.assertEqual([r["label"]["zh-CN"] for r in step["readouts"]], ["每周期采样点数", "显示的频率"])
            right = row["frequency_is_shown_right"]
            for file, content in self.frame_texts("q2-sampling", step).items():
                word = ("正确" if right else "错误") if ".zh-CN" in file else ("right" if right else "wrong")
                self.assertIn(f"{f(v(row['apparent_frequency']) / 1e3, 0, 'kHz')}{'：' if '.zh-CN' in file else ': '}{word}", content, file)
            for language in ("en", "zh-CN"):
                self.assertIn(f(v(row["apparent_frequency"]) / 1e3, 0, "kHz"), step["alt"][language])
            # Where the samples do not fall on the same places of every period, the line does not repeat with the
            # signal, and the step says so: uneven peaks.
            whole = v(row["samples_per_period"]) == int(v(row["samples_per_period"]))
            if right:
                self.assertEqual("uneven" in step["alt"]["en"], not whole, step["value"]["en"])
                self.assertEqual("repeats at" in step["alt"]["en"], whole, step["value"]["en"])
                self.assertEqual("高低不一" in step["alt"]["zh-CN"], not whole)
            for text in [step["alt"]["zh-CN"], step["value"]["zh-CN"], *[r["label"]["zh-CN"] for r in step["readouts"]]]:
                self.assertEqual([w for w in re.findall(r"[A-Za-z]{3,}", text) if w not in ("kHz", "MHz")], [], text)
            # The frame holds one dot for each sample of the lab, and the line through them has as many points.
            content = (ROOT / figures.OUT / f"{step['frame']}.svg").read_text(encoding="utf-8")
            self.assertEqual(len(re.findall(r'<circle [^>]*class="s2f"', content)), len(row["samples"]), step["frame"])
            line = re.search(r'<polyline points="([^"]+)" class="s2 thick"', content).group(1)
            self.assertEqual(len(line.split()), len(row["samples"]))

    def test_the_lesson_stands_where_the_map_puts_it(self):
        lessons = {row["slug"]: row for row in catalogue.build()[catalogue.LESSONS_OUT]["lessons"]}
        for suffix in ("", "-zh"):
            row = lessons[SLUG + suffix]
            self.assertEqual((row["level"], row["track"], row["estimated_time"]), ("beginner", "electronics", 50))
            self.assertEqual(row["labs"], ["labs/foundations/measurement_basics.py"])
            self.assertEqual(row["prerequisites"], ["periodic-waveforms-average-rms-and-harmonics" + suffix, "capacitors-inductors-and-rc-rl-transients" + suffix,
                                                    "diodes-and-transistors-as-switches" + suffix])
            self.assertEqual(row["next"], ["magnetic-circuits-and-inductance" + suffix])
            self.assertEqual(row["academic_references"], ["mit-6-002-2007"])

    def test_links_and_what_the_lesson_says_of_other_lessons(self):
        devices = (ROOT / DEVICES).read_text(encoding="utf-8")
        # What this lesson says of the device lesson is what stands there.
        self.assertIn("for some tens of nanoseconds", devices)
        self.assertIn("from the circuit model", devices)
        self.assertIn("[Double-Pulse Testing](https://aipel.co.uk/resources/blog/double-pulse-testing/) on the AIPE website describes how these energies are measured.", devices)
        planned = [entry for entry in catalogue.read_json(ROOT / "curriculum/map.json")["entries"] if entry["slug"] == "probing-switching-waveforms"]
        self.assertEqual([(entry["kind"], entry["title"]) for entry in planned], [("planned", "Probing switching waveforms")])
        for language, names in (("en", ('planned lesson "Probing switching waveforms"', "No AIPE tool is needed for this lesson.")),
                                ("zh-CN", ("计划的一课“开关波形的探测”", "本课不需要任何 AIPE 工具。"))):
            body = self.text(language=language)
            for name in names:
                self.assertIn(name, body)
            for target in re.findall(r"\]\((\.\./[^)#\s]+)\)", body):
                self.assertTrue((ROOT / self.FOLDER / target).resolve().is_file(), target)
            tail = ".md" if language == "en" else ".zh-CN.md"
            for linked in ("../circuits/periodic-waveforms-average-rms-and-harmonics", "../circuits/capacitors-inductors-and-rc-rl-transients",
                           "../signals/transfer-functions-and-bode-plots", "devices-and-components/conduction-and-switching-behaviour"):
                self.assertIn(linked + tail, body)
            # A planned lesson is named, never linked.
            self.assertNotIn("probing-switching-waveforms", body)
            # The footer follows the map: the lesson on switches before, the magnetic circuit after.
            footer = body.splitlines()[-1]
            self.assertIn("(diodes-and-transistors-as-switches" + tail + ")", footer)
            self.assertIn("(../electromagnetism/magnetic-circuits-and-inductance" + tail + ")", footer)


if __name__ == "__main__":
    unittest.main()
