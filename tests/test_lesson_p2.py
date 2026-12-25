"""The lesson "Probing switching waveforms": every number taught is computed by its lab, the statements the lesson
makes about those numbers hold, the true waveform is that of the device and gate-drive labs, every frame of the
interactive figure shows what the lab computes for its step, and no figure imitates an instrument."""
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f

import device_core as dev  # noqa: E402
import practice_probing as lab  # noqa: E402
import p2_probing as figures  # noqa: E402

MU = "\u03bc"


def v(quantity: dict) -> float:
    return quantity["value"]


class ProbingSwitchingWaveforms(course.LessonChecks, unittest.TestCase):
    SLUG = "probing-switching-waveforms"
    FOLDER = "curriculum/power-electronics/practical-design"
    MODULE = "pe.practical"
    FIGURES = figures
    INTERACTIVE = ("p2-bandwidth",)
    # Stated and assumed figures: the 10 % and 90 % of a rise time, a chain of 50 MHz, a loop of 15 cm, a probe of
    # 10 pF, a rejection of 80 dB up to 100 kHz.
    GIVEN = ["10", "90", "50", "15", "80", "100", "0.5", "40"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def quoted(self) -> list[str]:
        r = self.r
        run, b, g, ref, s = r["running_design"], r["bandwidth"], r["ground_lead"], r["reference"], r["skew"]
        now, one = b["now"], s["per_nanosecond_current_late"]
        mhz = lambda q: f(v(q) / 1e6, 0, "MHz")
        return [
            f(v(b["rise_time_times_bandwidth"]), 2), f(1e9 * v(run["true_rise_time_10_90"]), 1, "ns"),
            f(v(b["edge_content_up_to"]) / 1e6, 1, "MHz"), mhz(run["circuit_ringing_frequency"]),
            f(1e9 * v(now["displayed_rise_time"]), 1, "ns"), f(100.0 * v(now["share_of_ringing_shown"]), 0, "%"),
            mhz(b["bandwidth_for_ringing_within_tolerance"]),
            f(v(now["displayed_peak"]), 1, "V"), f(v(run["true_peak_voltage"]), 1, "V"),
            f(1e9 * v(g["long_lead"]["inductance"]), 0, "nH"), mhz(g["long_lead"]["resonance"]),
            f(v(g["long_lead"]["displayed_peak"]), 1, "V"),
            f(1e9 * v(g["spring_tip"]["inductance"]), 1, "nH"), mhz(g["spring_tip"]["resonance"]),
            f(1e12 * v(run["output_capacitance_at_dc_link_voltage"]), 0, "pF"), mhz(r["loading"]["circuit_ringing_with_probe"]),
            f(v(ref["differential_probe"]["largest_error"]), 1, "V"), f(v(ref["two_channels"]["error_after_the_edge"]), 1, "V"),
            f(1e3 * v(ref["isolated_probe"]["largest_error"]), 1, "mV"),
            f(1e6 * v(s["voltage_times_current"]) * 1e-9, 1, MU + "J"), f(1e6 * v(s["turn_off_energy_at_terminals"]), 0, MU + "J"),
            f(100.0 * v(one["turn_off_error_relative"]), 1, "%", sign=True), f(100.0 * v(one["turn_on_error_relative"]), 1, "%", sign=True),
            f(100.0 * v(one["sum_error_relative"]), 1, "%", sign=True),
            f(1e6 * v(s["turn_off_energy_dissipated_in_channel"]), 0, MU + "J"), f(v(run["true_steepest_slope"]) / 1e9, 1, "V/ns"),
        ]

    # ---- the givens are the lab's defaults
    def test_the_givens_are_the_defaults_of_the_lab(self):
        self.assertEqual((lab.CHAIN_BANDWIDTH, lab.LONG_LOOP, lab.PROBE_CAPACITANCE), (50e6, 0.15, 10e-12))
        self.assertEqual((lab.DIFFERENTIAL["cmrr_dc"], lab.DIFFERENTIAL["corner"], lab.CHANNEL_MISMATCH), (1e4, 100e3, 0.01))
        self.assertEqual(v(self.r["reference"]["differential_probe"]["rejection_at_dc"]), 80.0)
        self.assertEqual(v(self.r["bandwidth"]["ringing_tolerance"]), 0.05)
        self.assertEqual(v(self.r["inputs"]["skew"]), 1e-9)
        self.assertEqual((lab.LONG_WIRE, lab.DAMPING_RESISTANCE), (0.5e-3, 40.0))

    def test_terminal_energy_against_channel_energy(self):
        # "At the terminals a turn-off also counts the energy stored in the output capacitance": more than the channel
        # dissipates at turn-off, less at turn-on, and the same over both (the layout lesson quotes the channel's 268 uJ).
        s, off, on = self.r["skew"], dev.design_event("off"), dev.design_event("on")
        self.assertEqual(v(s["turn_off_energy_dissipated_in_channel"]), off.metrics["e_channel"])
        self.assertGreater(v(s["turn_off_energy_at_terminals"]), v(s["turn_off_energy_dissipated_in_channel"]) + 40e-6)
        self.assertLess(v(s["turn_on_energy_at_terminals"]), v(s["turn_on_energy_dissipated_in_channel"]))
        self.assertAlmostEqual((v(s["turn_off_energy_at_terminals"]) + v(s["turn_on_energy_at_terminals"]))
                               / (off.metrics["e_channel"] + on.metrics["e_channel"]), 1.0, places=2)
        layout = (course.ROOT / self.FOLDER / "switching-loops-and-pcb-layout.md").read_text(encoding="utf-8")
        self.assertIn(f(1e6 * off.metrics["e_channel"], 0, MU + "J"), layout)
        # "A little less than the rule": the filtered edge against the quadrature rule at 50 MHz.
        now = self.r["bandwidth"]["now"]
        self.assertTrue(0.0 < v(now["rise_time_by_quadrature"]) - v(now["displayed_rise_time"]) < 1e-9)
        # The key picture says what the reference clip does.
        for language, words in (("en", "may be earthed"), ("zh-CN", "允许接地")):
            self.assertIn(words, self.text(language=language))

    # ---- one design: the device and gate-drive labs
    def test_the_true_waveform_is_that_of_the_device_and_gate_drive_labs(self):
        run, off = self.r["running_design"], dev.design_event("off")
        self.assertEqual(v(run["true_peak_voltage"]), off.metrics["v_ds_peak"])
        self.assertEqual(v(run["true_rise_time_10_90"]), off.metrics["voltage_time_10_90"])
        self.assertEqual(v(run["loop_inductance"]), dev.L_LOOP)
        self.assertEqual(v(run["gate_voltage_off"]), dev.MOSFET.v_gs_off)
        self.assertEqual(v(run["threshold_voltage"]), dev.MOSFET.v_th_25)
        # The gate-drive lesson, which this lesson names as the source of the edge, prints the same peak.
        gate_lesson = (course.ROOT / self.FOLDER / "gate-drive-requirements.md").read_text(encoding="utf-8")
        self.assertIn(f"the voltage peaks at {f(v(run['true_peak_voltage']), 0, 'V')}", gate_lesson)
        self.assertAlmostEqual(v(self.r["skew"]["turn_off_energy_at_terminals"]) / off.metrics["e_terminal"], 1.0, places=2)

    # ---- the statements the lesson makes about its numbers
    def test_statements_on_bandwidth(self):
        r = self.r
        run, b, now = r["running_design"], r["bandwidth"], r["bandwidth"]["now"]
        # t_r = ln 9 / (2 pi B), about 0.35 / B; the edge "needs only" its 0.35 / t_r, by hand.
        self.assertAlmostEqual(math.log(9.0) / (2.0 * math.pi), v(b["rise_time_times_bandwidth"]), places=15)
        self.assertEqual(f(0.35 / 32.0e-9 / 1e6, 1, "MHz"), f(v(b["edge_content_up_to"]) / 1e6, 1, "MHz"))
        # "The ringing is the demanding part": it lies ten times above the content of the edge.
        self.assertGreater(v(run["circuit_ringing_frequency"]), 9.0 * v(b["edge_content_up_to"]))
        # A chain of 50 MHz shows the rise nearly right, but less than half of the ringing, and a lower peak.
        self.assertLess(v(now["displayed_rise_time"]) / v(run["true_rise_time_10_90"]), 1.02)
        self.assertLess(v(now["share_of_ringing_shown"]), 0.5)
        self.assertAlmostEqual(v(now["share_of_ringing_shown"]), 1.0 / math.sqrt(1.0 + (v(run["circuit_ringing_frequency"]) / 50e6) ** 2), places=12)
        self.assertLess(v(now["displayed_peak"]), v(run["true_peak_voltage"]) - 20.0)
        # The steady ringing of the displayed trace has that share of the true one (last periods of the window).
        true, shown = lab.true_event("off").v_ds[-300:], lab.displayed_edge(50e6)[-300:]
        self.assertAlmostEqual((max(shown) - min(shown)) / (max(true) - min(true)), v(now["share_of_ringing_shown"]), delta=0.02)
        # Within 5 %: 332 MHz, by hand.
        self.assertAlmostEqual(v(run["circuit_ringing_frequency"]) / math.sqrt(1.0 / 0.95 ** 2 - 1.0), v(b["bandwidth_for_ringing_within_tolerance"]), places=3)
        # "Rise times add roughly as squares": the rule against the exact cascade and against the filtered edge.
        self.assertLess(abs(v(b["chain"]["quadrature_error"])), 0.05)
        for row in r["against_bandwidth"]:
            self.assertLess(abs(v(row["rise_time_by_quadrature"]) / v(row["displayed_rise_time"]) - 1.0), 0.05)

    def test_statements_on_the_ground_lead(self):
        r = self.r
        run, g, load = r["running_design"], r["ground_lead"], r["loading"]
        long, spring = g["long_lead"], g["spring_tip"]
        # The formulas of the lesson, by hand, from the stated loop of 15 cm (wire radius 0.5 mm, the lab's assumption).
        radius = 0.15 / (2.0 * math.pi)
        inductance = 4e-7 * math.pi * radius * (math.log(8.0 * radius / 0.5e-3) - 2.0)
        self.assertEqual(f(1e9 * inductance, 0, "nH"), f(1e9 * v(long["inductance"]), 0, "nH"))
        self.assertEqual(f(1e-6 / (2.0 * math.pi * math.sqrt(inductance * 10e-12)), 0, "MHz"), f(v(long["resonance"]) / 1e6, 0, "MHz"))
        # "Close to the circuit's own ringing, which the probe therefore enlarges"; "more than is there".
        self.assertLess(v(long["resonance"]) / v(run["circuit_ringing_frequency"]), 1.5)
        self.assertGreater(v(long["gain_at_circuit_ringing"]), 1.5)
        self.assertGreater(v(long["first_swing_displayed"]), 1.3 * v(run["true_first_swing_of_ringing"]))
        self.assertGreater(v(long["displayed_peak"]), v(run["true_peak_voltage"]) + 5.0)
        # The spring tip is "outside the picture" and "follows the model".
        self.assertGreater(v(spring["resonance"]), 5.0 * v(run["circuit_ringing_frequency"]))
        self.assertAlmostEqual(v(spring["displayed_peak"]), v(run["true_peak_voltage"]), delta=0.2)
        # "Trust it to a few tens of per cent": the formula itself is within 10 % of Neumann's integral for both loops.
        for name in ("long_lead", "spring_tip"):
            self.assertLess(abs(v(g["formula_against_neumann_integral"][name])), 0.1)
        # Loading: 10 pF beside 106 pF lowers the ringing.
        c_oss = v(run["output_capacitance_at_dc_link_voltage"])
        self.assertAlmostEqual(v(load["circuit_ringing_with_probe"]), 1.0 / (2.0 * math.pi * math.sqrt(dev.L_LOOP * (c_oss + 10e-12))), delta=1.0)
        self.assertLess(v(load["circuit_ringing_with_probe"]), v(run["circuit_ringing_frequency"]))

    def test_statements_on_the_reference_point(self):
        ref, run = self.r["reference"], self.r["running_design"]
        diff, iso, two = ref["differential_probe"], ref["isolated_probe"], ref["two_channels"]
        # The formula of the lesson with the steepest slope of the node gives the bump.
        by_formula = v(run["true_steepest_slope"]) / (2.0 * math.pi * 100e3 * 10.0 ** (80.0 / 20.0))
        self.assertAlmostEqual(by_formula / v(diff["largest_error"]), 1.0, delta=0.05)
        # "A bump": the error is there during the edge and nearly gone after it.
        self.assertLess(abs(v(diff["error_after_the_edge"])), 0.2 * v(diff["largest_error"]))
        # Two channels matched to 1 %: a hundredth of the step stays, above the threshold; the isolated probe shows millivolts.
        self.assertAlmostEqual(v(two["error_after_the_edge"]), 0.01 * v(ref["common_mode_swing"]), places=9)
        self.assertTrue(two["displayed_above_threshold"])
        self.assertLess(v(iso["largest_error"]), 2e-3)

    def test_statements_on_skew(self):
        s = self.r["skew"]
        one = s["per_nanosecond_current_late"]
        # Delta E = V_dc I_L delta, by hand; too much at turn-off, too little at turn-on, of that size.
        estimate = dev.V_DC * dev.I_LOAD * 1e-9
        self.assertEqual(f(1e6 * estimate, 1, MU + "J"), f(1e6 * v(s["voltage_times_current"]) * 1e-9, 1, MU + "J"))
        self.assertTrue(0.7 * estimate < v(one["turn_off_error"]) < 1.2 * estimate)
        self.assertTrue(0.7 * estimate < -v(one["turn_on_error"]) < 1.2 * estimate)
        # "Judge a loss by the sum": the sum moves by far less than either energy.
        self.assertLess(abs(v(one["sum_error_relative"])), 0.2 * abs(v(one["turn_on_error_relative"])))
        # Alternative text of the figure: about 5 % per nanosecond at turn-off, "a little less" at turn-on.
        self.assertAlmostEqual(100.0 * v(one["turn_off_error_relative"]), 5.0, delta=0.1)
        self.assertTrue(0.6 < -v(one["turn_on_error_relative"]) / v(one["turn_off_error_relative"]) < 1.0)
        # The lines are nearly straight ("per nanosecond").
        rows = {round(1e9 * v(row["skew"])): row for row in s["rows"]}
        self.assertAlmostEqual(v(rows[5]["turn_off_error_relative"]) / (5.0 * v(rows[1]["turn_off_error_relative"])), 1.0, delta=0.05)
        self.assertAlmostEqual(v(rows[-5]["turn_on_error_relative"]) / (5.0 * v(rows[-1]["turn_on_error_relative"])), 1.0, delta=0.05)

    def test_try_it_and_answers(self):
        # Prediction: at 20 MHz the rise time grows by less than a tenth, the overshoot nearly vanishes.
        run, row = self.r["running_design"], lab.bandwidth_row(20e6)
        self.assertLess(v(row["displayed_rise_time"]) / v(run["true_rise_time_10_90"]), 1.1)
        self.assertLess(v(row["displayed_overshoot"]) / v(run["true_overshoot"]), 0.1)
        # Answers 1, 2, 4 and 5.
        self.assertEqual(f(0.35 / 5e-9 / 1e6, 0, "MHz"), "70 MHz")
        self.assertEqual(f(0.35 / 100e6 * 1e9, 1, "ns"), "3.5 ns")
        self.assertEqual(f(math.hypot(5.0, 3.5), 1, "ns"), "6.1 ns")
        self.assertAlmostEqual(lab.cascade_rise_time(100e6, 1e13) * 1e9, 3.5, places=2)
        self.assertEqual(f(1e-6 / (2.0 * math.pi * math.sqrt(100e-9 * 12e-12)), 1, "MHz"), "145.3 MHz")
        self.assertEqual(f(800.0 / 10.0 ** (60.0 / 20.0), 1, "V"), "0.8 V")
        self.assertEqual(f(600.0 * 30.0 * 2e-9 * 1e6, 0, MU + "J"), "36 " + MU + "J")
        for language in ("en", "zh-CN"):
            for string in ("70 MHz", "3.5 ns", "6.1 ns", "145.3 MHz", "0.8 V", "36 " + MU + "J"):
                self.assertIn(string, self.text(language=language))

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        data = self.manifest("p2-bandwidth")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual([step["number"] for step in data["steps"]], [b / 1e6 for b in lab.CHAIN_BANDWIDTHS])
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "50 MHz")
        self.assertEqual(data["steps"][-1]["value"]["en"], "1 GHz")
        run = self.r["running_design"]
        true = [f(1e9 * v(run["true_rise_time_10_90"]), 1, "ns"), f(v(run["true_peak_voltage"]), 1, "V")]
        sizes = {}
        for step, row, bandwidth in zip(data["steps"], self.r["against_bandwidth"], lab.CHAIN_BANDWIDTHS):
            self.assertEqual(v(row["bandwidth"]), bandwidth)
            wanted = [f(1e9 * v(row["displayed_rise_time"]), 1, "ns"), f(v(row["displayed_peak"]), 1, "V"), f(v(row["peak_error"]), 1, "V")]
            share = f(100.0 * v(row["share_of_ringing_shown"]), 0, "%")
            for language in ("en", "zh-CN"):
                self.assertEqual([readout["value"][language] for readout in step["readouts"]], wanted)
                for string in wanted + [share, step["value"]["en"]]:
                    self.assertIn(string, step["alt"][language])
                self.assertLessEqual(len(step["alt"][language]), 240)
            for name, content in self.frame_texts("p2-bandwidth", step).items():
                for string in wanted + true + [share, step["value"]["en"]]:
                    self.assertIn(string, content, name)
            # What a row says is what the filter gives for that bandwidth, recomputed here from the trace.
            event = lab.true_event("off")
            shown = lab.low_pass(event.time, event.v_ds, bandwidth)
            self.assertEqual(v(row["displayed_peak"]), max(shown))
            self.assertAlmostEqual(v(row["peak_error"]), max(shown) - max(event.v_ds), places=9)
            self.assertAlmostEqual(v(row["displayed_rise_time"]), dev._crossing(event.time, shown, 720.0, True) - dev._crossing(event.time, shown, 80.0, True), places=15)
            # All frames of an edition share one canvas.
            for (language, edition), file in course.interactive.variants(course.ROOT / figures.OUT, step["frame"], data["languages"]).items():
                box = re.search(r'viewBox="([^"]+)"', file.read_text(encoding="utf-8")).group(1)
                sizes.setdefault((language, edition), set()).add(box)
        self.assertTrue(all(len(boxes) == 1 for boxes in sizes.values()), sizes)

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        r = self.r
        run, g, ref, s = r["running_design"], r["ground_lead"], r["reference"], r["skew"]
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"])
        mhz = lambda q: f(v(q) / 1e6, 0, "MHz")
        lead = [f(v(run["true_peak_voltage"]), 0, "V"), mhz(run["circuit_ringing_frequency"]), f(1e9 * v(g["long_lead"]["inductance"]), 0, "nH"),
                mhz(g["long_lead"]["resonance"]), f(v(g["long_lead"]["displayed_peak"]), 0, "V"), f(1e9 * v(g["spring_tip"]["inductance"]), 1, "nH"),
                mhz(g["spring_tip"]["resonance"]), f(v(g["spring_tip"]["displayed_peak"]), 0, "V"), "15 cm", "10 pF"]
        reference = [f(v(ref["differential_probe"]["largest_error"]), 1, "V"), f(v(ref["two_channels"]["error_after_the_edge"]), 1, "V"),
                     f(1e3 * v(ref["isolated_probe"]["largest_error"]), 1, "mV"), f(v(run["threshold_voltage"]), 1, "V"), "\u22124 V"]
        one = s["per_nanosecond_current_late"]
        skew = [f(1e6 * v(s["turn_off_energy_at_terminals"]), 0, MU + "J"), f(1e6 * v(s["turn_on_energy_at_terminals"]), 0, MU + "J"),
                f(100.0 * v(one["turn_off_error_relative"]), 1, "%", sign=True), f(100.0 * v(one["turn_on_error_relative"]), 1, "%", sign=True),
                f(100.0 * v(one["sum_error_relative"]), 1, "%", sign=True)]
        for figure, strings in (("p2-ground-lead", lead), ("p2-reference", reference), ("p2-skew", skew)):
            for tail in (".svg", ".zh-CN.narrow.svg"):
                # A legend entry is wrapped in the narrow edition: its lines are read joined.
                drawn = outputs[f"{figures.OUT}/{figure}{tail}"]
                joined = strip(figure + tail) + " ".join(re.sub(r"<[^>]+>", " ", drawn).split()) + "".join(re.sub(r"<[^>]+>", " ", drawn).split())
                for string in strings:
                    self.assertTrue(string in joined or string.replace(" ", "") in joined, f"{figure}{tail}: {string}")

    def test_no_figure_imitates_an_instrument(self):
        outputs = self.outputs()
        for name in ("p2-bandwidth", "p2-ground-lead", "p2-reference", "p2-skew"):
            for tail, words in ((".svg", ("not a measurement", "not measurements", "not measured")), (".zh-CN.svg", ("不是测量值",))):
                drawn = outputs[f"{figures.OUT}/{name}{tail}"]
                joined = " ".join(re.sub(r"<[^>]+>", " ", drawn).split()) + re.sub(r"<[^>]+>", "", drawn)
                self.assertTrue(any(word in joined for word in words), name + tail)
        # The key picture is a schematic of the model: probe capacitance, ground lead, instrument and its earth.
        key = re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/p2-arrangement.svg"])
        for word in ("instrument", "switch node", "schematic of the model"):
            self.assertIn(word, key)
        for relative, drawn in outputs.items():
            if not relative.endswith(".svg"):
                continue
            # No screen: no dark background, and no graticule (a plot carries a few labelled hairlines, never a grid of
            # vertical and horizontal divisions).
            self.assertNotRegex(drawn, r"fill:#0|background", relative)
            hairlines = re.findall(r'<line x1="([0-9.]+)" y1="([0-9.]+)" x2="([0-9.]+)" y2="([0-9.]+)" class="grid thin"/>', drawn)
            self.assertLessEqual(len(hairlines), 6, relative)
            self.assertTrue(all(y1 == y2 for _, y1, _, y2 in hairlines), relative)
            text = re.sub(r"<[^>]+>", " ", drawn).lower()
            for word in ("oscilloscope", "/div", "示波器"):
                self.assertNotIn(word, text, relative)

    def test_the_lesson_prepares_for_the_laboratory(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("prepares for the laboratory and does not replace it", en)
        self.assertIn("为实验室做准备，但不能代替实验室", zh)
        self.assertIn("Safety instruction comes from the laboratory", en)
        self.assertIn("assumed** and describes no product", en)
        self.assertIn("https://aipel.co.uk/resources/blog/double-pulse-testing/", en)
        self.assertIn("https://aipel.co.uk/zh/resources/blog/double-pulse-testing/", zh)
        self.assertNotIn("Double-Pulse Testing", zh)
        # Planned lessons are named without a link, and no product or maker is named.
        for text in (en, zh):
            self.assertIn("measuring-efficiency-and-loss", text)  # the next lesson is written and linked
            self.assertNotIn("planned", text)


if __name__ == "__main__":
    unittest.main()
