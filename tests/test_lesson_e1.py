"""The lesson "Switching loops and PCB layout": every number taught is computed by its lab, the statements the lesson
makes about those numbers hold, the running design is that of the device and gate-drive labs, and every frame of the
interactive figure shows what the lab computes for its step."""
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f

import device_core as dev  # noqa: E402
import gate_drive_sizing as sizing_lab  # noqa: E402
import layout_commutation_loop as lab  # noqa: E402
import e1_switching_loops as figures  # noqa: E402

MU = "\u03bc"
OMEGA = "\u03a9"


def v(quantity: dict) -> float:
    return quantity["value"]


class SwitchingLoops(course.LessonChecks, unittest.TestCase):
    SLUG = "switching-loops-and-pcb-layout"
    FOLDER = "curriculum/power-electronics/practical-design"
    MODULE = "pe.emi-pcb"
    FIGURES = figures
    INTERACTIVE = ("e1-geometry",)
    # Assumed layout dimensions and round figures the lesson states: 10 mm wide (and the 10 of 4 pi x 10^-7), 36 mm
    # long, 1.6 mm apart, 80 nH of DC-link path, 100 nF of decoupling capacitance.
    GIVEN = ["10", "36", "1.6", "80", "100"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()

    def quoted(self) -> list[str]:
        r = self.r
        g, b, t, d, s = r["geometry"], r["budget"], r["turn_off"], r["decoupling"], r["speed"]
        nh = lambda q: f(1e9 * v(q), 1, "nH")
        return [
            nh(g["plane_formula"]["board_inductance"]), nh(g["on_two_layers"]["board_inductance"]),
            nh(g["side_by_side"]["board_inductance"]), nh(b["decoupling_capacitor"]), nh(b["loop"]),
            f(v(t["loop_current_slope_at_peak"]) / 1e9, 2, "A/ns"), f(v(t["current_slope_10_90"]) / 1e9, 2, "A/ns"),
            f(v(t["inductive_part_of_overshoot"]), 1, "V"), f(v(t["peak_voltage"]), 0, "V"),
            f(v(r["running_design"]["design_limit"]), 0, "V"),
            f(1e12 * v(r["running_design"]["output_capacitance_at_dc_link_voltage"]), 0, "pF"),
            f(v(t["ringing_frequency"]) / 1e6, 0, "MHz"), f(v(r["side_by_side"]["peak_voltage"]), 0, "V"),
            nh(d["without"]["loop_inductance"]), f(v(d["without"]["peak_voltage"]), 0, "V"),
            f(v(d["slow_oscillation"]["voltage_swing_bound"]), 1, "V"), f(v(d["slow_oscillation"]["frequency"]) / 1e6, 2, "MHz"),
            f(v(s["fast"]["peak_voltage"]), 0, "V"), f(1e6 * v(s["fast"]["turn_off_energy"]), 0, MU + "J"),
            f(1e6 * v(s["sized"]["turn_off_energy"]), 0, MU + "J"), f(v(s["fast_without_decoupling"]["peak_voltage"]), 0, "V"),
        ]

    # ---- the givens are the lab's defaults
    def test_the_givens_are_the_defaults_of_the_lab(self):
        i = self.r["inputs"]
        self.assertEqual([1e3 * v(i["width"]), 1e3 * v(i["length"]), round(1e3 * v(i["spacing"]), 6), 1e3 * v(i["gap"])], [10.0, 36.0, 1.6, 2.0])
        self.assertEqual([round(1e9 * v(i["dc_link_path_inductance"]), 6), round(1e9 * v(i["decoupling_capacitance"]), 6),
                          round(1e9 * v(i["package_inductance_each"]), 6)], [80.0, 100.0, 5.0])
        self.assertEqual(v(self.r["speed"]["fast"]["external_gate_resistance"]), 5.0)

    # ---- one design: the device and gate-drive labs
    def test_the_running_design_is_that_of_the_device_and_gate_drive_labs(self):
        r = self.r
        self.assertEqual(v(r["budget"]["loop"]), dev.L_LOOP)
        self.assertEqual(v(r["turn_off"]["peak_voltage"]), dev.design_event("off").metrics["v_ds_peak"])
        self.assertEqual(v(r["turn_off"]["external_gate_resistance"]), dev.R_G_OFF_EXT)
        self.assertEqual(v(r["running_design"]["design_limit"]), 0.8 * dev.MOSFET.v_rated)
        # The gate-drive lesson prints the same peak and the same limit.
        gate_lesson = (course.ROOT / self.FOLDER / "gate-drive-requirements.md").read_text(encoding="utf-8")
        self.assertIn(f"peaks at {f(v(r['turn_off']['peak_voltage']), 0, 'V')}, below the design limit of {f(v(r['running_design']['design_limit']), 0, 'V')}", gate_lesson)
        self.assertEqual(v(r["speed"]["fast"]["turn_off_energy"]), sizing_lab.row(lab.FAST_R_G, dev.V_DC, dev.I_LOAD, 25.0, dev.L_LOOP)["e_off"])

    # ---- the statements the lesson makes about its numbers
    def test_statements_of_the_lesson(self):
        r = self.r
        g, b, t, d, s = r["geometry"], r["budget"], r["turn_off"], r["decoupling"], r["speed"]
        limit = v(r["running_design"]["design_limit"])
        # The steepest slope counts; the average over the fall of the current understates the overshoot.
        self.assertGreater(v(t["loop_current_slope_at_peak"]), 3.0 * v(t["current_slope_10_90"]))
        self.assertLess(v(t["inductance_times_10_90_slope"]), 0.3 * v(t["overshoot"]))
        # Step 3: inductance times slope, and "the small drop across the loop resistance" makes up the rest of the peak.
        self.assertAlmostEqual(1e9 * v(b["loop"]) * v(t["loop_current_slope_at_peak"]) / 1e9, v(t["inductive_part_of_overshoot"]), places=9)
        self.assertAlmostEqual(v(r["running_design"]["dc_link_voltage"]) + v(t["inductive_part_of_overshoot"])
                               + v(t["resistive_part_of_overshoot"]), v(t["peak_voltage"]), places=9)
        self.assertLess(v(t["resistive_part_of_overshoot"]), 2.0)
        self.assertLess(v(t["peak_voltage"]), limit)
        # Step 1: the plane formula from the stated dimensions, by hand; the sheets give less.
        self.assertAlmostEqual(4e-7 * math.pi * 1.6e-3 * 36e-3 / 10e-3, v(g["plane_formula"]["board_inductance"]), places=18)
        self.assertLess(v(g["on_two_layers"]["board_inductance"]), v(g["plane_formula"]["board_inductance"]))
        # Step 2: two packages, the board and the capacitor make the loop.
        self.assertAlmostEqual(2 * 5e-9 + v(g["on_two_layers"]["board_inductance"]) + v(b["decoupling_capacitor"]), v(b["loop"]), places=18)
        # Step 4: the ringing frequency by hand.
        c_oss = v(r["running_design"]["output_capacitance_at_dc_link_voltage"])
        self.assertAlmostEqual(1.0 / (2.0 * math.pi * math.sqrt(v(b["loop"]) * c_oss)), v(t["ringing_frequency"]), delta=1.0)
        # Step 5 and Figure 3: side by side has more inductance and a higher peak.
        self.assertGreater(v(g["side_by_side"]["board_inductance"]), 3.0 * v(g["on_two_layers"]["board_inductance"]))
        self.assertGreater(v(r["side_by_side"]["peak_voltage"]), v(t["peak_voltage"]))
        # The decoupling capacitor: 80 nH of path make the loop of 96.0 nH; the peak is higher without it.
        self.assertAlmostEqual(v(d["without"]["loop_inductance"]), 2 * 5e-9 + v(g["on_two_layers"]["board_inductance"]) + 80e-9, places=18)
        self.assertGreater(v(d["without"]["peak_voltage"]), v(t["peak_voltage"]) + 90.0)
        self.assertAlmostEqual(v(d["slow_oscillation"]["voltage_swing_bound"]),
                               dev.I_LOAD * math.sqrt((80e-9 + v(b["decoupling_capacitor"])) / 100e-9), places=9)
        # "the model, whose slope is then lower": the formula with the slope of the short loop would give far more.
        self.assertLess(v(d["without"]["loop_current_slope_at_peak"]), 0.8 * v(t["loop_current_slope_at_peak"]))
        # After its peak the short loop rings on by a few volts (alternative text of Figure 2).
        event = lab.turn_off(v(b["loop"]))["event"]
        late = [u for time, u in zip(event.time, event.v_ds) if time > 130e-9]
        self.assertTrue(2.0 < max(late) - v(r["running_design"]["dc_link_voltage"]) < 12.0)
        # The limit is the assumed 80 % of the blocking voltage; the turn-off energies are those of the channel.
        self.assertEqual(v(t["turn_off_energy"]), dev.design_event("off").metrics["e_channel"])
        # The current falls within tens of nanoseconds.
        self.assertTrue(20e-9 < 0.8 * dev.I_LOAD / v(t["current_slope_10_90"]) < 50e-9)
        # A short loop buys speed.
        self.assertLess(v(s["fast"]["peak_voltage"]), limit)
        self.assertGreater(v(s["fast_without_decoupling"]["peak_voltage"]), limit)
        self.assertLess(v(s["fast"]["turn_off_energy"]), 0.2 * v(s["sized"]["turn_off_energy"]))
        self.assertEqual(v(s["sized"]["turn_off_energy"]), v(t["turn_off_energy"]))

    def test_alternative_text_of_the_speed_figure(self):
        # "the fast one crosses the design limit near 60 nanohenries, the slow one near 110"
        limit = v(self.r["running_design"]["design_limit"])
        self.assertLess(lab.turn_off(55e-9, lab.FAST_R_G)["peak"], limit)
        self.assertGreater(lab.turn_off(68e-9, lab.FAST_R_G)["peak"], limit)
        self.assertLess(lab.turn_off(105e-9)["peak"], limit)
        self.assertGreater(lab.turn_off(118e-9)["peak"], limit)

    def test_try_it_and_answers(self):
        # Prediction: eight times closer, yet the overshoot falls by far less.
        rows = {round(1e3 * v(row["spacing"]), 3): row for row in self.r["against_spacing"]}
        self.assertAlmostEqual(1.6 / 0.2, 8.0)
        self.assertGreater(v(rows[0.2]["overshoot"]), 0.75 * v(rows[1.6]["overshoot"]))
        # Answer 2, 3 and 5.
        self.assertEqual(f(1e9 * lab.plane_formula(20e-3, 0.5e-3, 50e-3), 2, "nH"), "1.57 nH")
        self.assertEqual(f(1e-6 / (2.0 * math.pi * math.sqrt(30e-9 * 120e-12)), 1, "MHz"), "83.9 MHz")
        self.assertEqual(f(20.0 * math.sqrt(100e-9 / 47e-9), 1, "V"), "29.2 V")
        # Answer 4: the board is less than a third of the loop; at half the spacing the loop has 17.2 nH.
        self.assertLess(v(self.r["budget"]["board_share"]), 1.0 / 3.0)
        self.assertEqual(f(1e9 * v(rows[0.8]["loop_inductance"]), 1, "nH"), "17.2 nH")
        self.assertGreater(v(rows[0.8]["overshoot"]), 0.75 * v(rows[1.6]["overshoot"]))
        text = self.text()
        for string in ("1.57 nH", "83.9 MHz", "29.2 V", "17.2 nH"):
            self.assertIn(string, text)

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        data = self.manifest("e1-geometry")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual([step["value"]["en"] for step in data["steps"]], [f(1e3 * s, 1, "mm") for s in lab.SPACINGS])
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], f(1e3 * lab.SPACING, 1, "mm"))
        side = f(1e9 * v(self.r["geometry"]["side_by_side"]["board_inductance"]), 1, "nH")
        for step, row in zip(data["steps"], self.r["against_spacing"]):
            self.assertAlmostEqual(step["number"], 1e3 * v(row["spacing"]))
            wanted = [f(1e9 * v(row["loop_inductance"]), 1, "nH"), f(v(row["peak_voltage"]), 0, "V"), f(v(row["ringing_frequency"]) / 1e6, 0, "MHz")]
            board = f(1e9 * v(row["board_inductance"]), 1, "nH")
            for language in ("en", "zh-CN"):
                self.assertEqual([readout["value"][language] for readout in step["readouts"]], wanted)
                for string in wanted + [board, side, step["value"]["en"]]:
                    self.assertIn(string, step["alt"][language])
            # The description inside each frame is that of its own step.
            for file in course.interactive.variants(course.ROOT / figures.OUT, step["frame"], data["languages"]).values():
                desc = re.search(r"<desc[^>]*>(.*?)</desc>", file.read_text(encoding="utf-8"), re.S).group(1)
                for string in wanted + [board, step["value"]["en"]]:
                    self.assertIn(string, desc, file.name)
            for name, content in self.frame_texts("e1-geometry", step).items():
                for string in wanted + [board, side, step["value"]["en"]]:
                    self.assertIn(string, content, name)
            # What a row says is what the circuit model gives for that loop.
            loop = v(row["loop_inductance"])
            self.assertAlmostEqual(loop, dev.L_LOOP + v(row["board_inductance"]) - lab.BOARD_DEFAULT, places=18)
            self.assertEqual(v(row["peak_voltage"]), lab.turn_off(loop)["peak"])
            self.assertAlmostEqual(v(row["overshoot"]), v(row["peak_voltage"]) - dev.V_DC, places=9)

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        r = self.r
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"])
        peak, without = f(v(r["turn_off"]["peak_voltage"]), 0, "V"), f(v(r["decoupling"]["without"]["peak_voltage"]), 0, "V")
        loop, long = f(1e9 * v(r["budget"]["loop"]), 1, "nH"), f(1e9 * v(r["decoupling"]["without"]["loop_inductance"]), 1, "nH")
        for name in ("e1-overshoot.svg", "e1-overshoot.zh-CN.narrow.svg", "e1-decoupling.svg", "e1-decoupling.zh-CN.narrow.svg"):
            for string in (peak, without, loop, long):
                self.assertIn(string, strip(name), name)
        for string in ("1200 V", "960 V", "800 V"):
            self.assertIn(string, strip("e1-overshoot.svg"))
        for string in (loop, long, "46 " + MU + "J", "268 " + MU + "J", "17.7 " + OMEGA, "5 " + OMEGA, "960 V"):
            self.assertIn(string, strip("e1-speed.svg"))
        # No figure imitates an instrument, and each says that it is a model or a calculation.
        for name in ("e1-overshoot", "e1-geometry", "e1-decoupling", "e1-speed"):
            for tail, words in ((".svg", ("not a measurement", "not measurements", "not measured")), (".zh-CN.svg", ("不是测量值",))):
                # A note is wrapped: its lines are read joined with a space (English) and without one (Chinese).
                drawn = outputs[f"{figures.OUT}/{name}{tail}"]
                joined = " ".join(re.sub(r"<[^>]+>", " ", drawn).split()) + strip(name + tail)
                self.assertTrue(any(word in joined for word in words), name + tail)
        # The key picture is a drawn circuit with its two capacitors, the leg and the load.
        for string in ("Cdec", "Cdc", "Q1", "Q2", "load"):
            self.assertIn(string, strip("e1-loop.svg").replace("\u200b", ""))

    def test_the_lesson_prepares_for_the_laboratory(self):
        self.assertIn("prepares for the laboratory and does not replace it", self.text())
        self.assertIn("为实验室做准备，但不能代替实验室", self.text(language="zh-CN"))
        # The lessons this one points to are on the branch and are linked in the language of the edition.
        for language, tail in (("en", ".md"), ("zh-CN", ".zh-CN.md")):
            for slug in ("conducted-emi-and-filter-design", "probing-switching-waveforms"):
                self.assertIn(f"]({slug}{tail})", self.text(language=language))
                self.assertTrue((course.ROOT / self.FOLDER / f"{slug}{tail}").is_file())


if __name__ == "__main__":
    unittest.main()
