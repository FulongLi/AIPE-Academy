"""The lesson "Cooling surface-mount devices through the board": every number it teaches is computed by its lab, the
statements it makes about those numbers hold, the frames of its interactive figure show the lab's values, and the
lab agrees with the labs of the two running designs."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import lesson_checks as course  # noqa: E402

import loss_core as lc  # noqa: E402
import switching_cell as cell_lab  # noqa: E402
import t6_pcb_cooling as figures  # noqa: E402
import thermal_board as lab  # noqa: E402
import thermal_chain as chain_lab  # noqa: E402

f = course.f
DEGREE = "\u00b0"


def v(quantity: dict) -> float:
    return quantity["value"]


def area_row(result: dict, area: float) -> dict:
    return next(r for r in result["against_area"]["rows"] if v(r["copper_area_per_face"]) == area)


def via_row(rows: list, count: int) -> dict:
    return next(r for r in rows if r["vias"] == count)


class BoardCooling(course.LessonChecks, unittest.TestCase):
    SLUG = "pcb-cooling-of-surface-mount-devices"
    FOLDER = "curriculum/power-electronics/losses-and-thermal"
    MODULE = "pe.thermal"
    FIGURES = figures
    INTERACTIVE = ("t6-area",)
    # The two running designs, the limits of the thermal lessons and the assumed values of this lesson.
    GIVEN = ["24", "12", "10", "40", "150", "35", "0.08", "0.35", "2.0", "25", "16", "32", "1.6", "390", "0.3", "0.30"]

    def quoted(self) -> list[str]:
        r = lab.analyse()
        small, c, d = r["loss"]["small_switch"], r["chain"], r["decision"]
        same, near = r["against_vias"]["same_copper_on_both_faces"]["rows"], r["against_vias"]["small_near_copper"]["rows"]
        half, _, double = r["sensitivity"]["rows"]
        inverter = d["inverter_position"]
        return [
            f(v(small["rms_current"]), 2, "A"), f(v(small["total"]), 2, "W"),
            f(v(c["spreading"]), 1, "K/W"), f(v(c["copper_to_air"]), 1, "K/W"), f(v(c["junction_to_ambient"]), 1, "K/W"),
            f(v(c["rise_copper_to_air"]), 1, "K"), f(v(c["rise_total"]), 1, "K"), f(v(c["junction"]), 1, DEGREE + "C"),
            f(100 * v(c["fin_efficiency"]), 0, "%"), f(100 * v(area_row(r, 32.0)["fin_efficiency"]), 0, "%"),
            f(1e3 * v(r["elements"]["fin_length"]), 0, "mm"),
            f(v(area_row(r, 16.0)["junction_to_ambient"]), 1, "K/W"), f(v(r["against_area"]["floor"]["junction_to_ambient"]), 1, "K/W"),
            f(v(r["elements"]["one_via"]), 0, "K/W"), f(v(via_row(same, 9)["via_field"]), 1, "K/W"),
            f(v(via_row(same, 0)["junction_to_ambient"]), 1, "K/W"),
            f(v(via_row(near, 0)["junction_to_ambient"]), 1, "K/W"), f(v(via_row(near, 9)["junction_to_ambient"]), 1, "K/W"),
            f(v(via_row(near, 25)["junction_to_ambient"]), 1, "K/W"),
            f(v(half["junction_to_ambient"]), 1, "K/W"), f(v(double["junction_to_ambient"]), 1, "K/W"),
            f(v(d["allowable_loss"]), 2, "W"), f(v(r["against_area"]["floor"]["allowable_loss"]), 1, "W"),
            f(v(inverter["loss"]), 1, "W"), f(v(inverter["needed_junction_to_ambient"]), 1, "K/W"),
            f(v(r["elements"]["cooled_area"]), 2, "cm\u00b2"),
            f(v(inverter["on_the_heat_sink"]["junction"]), 1, DEGREE + "C"),
        ]

    # ---- the statements the lesson makes about its numbers
    def test_the_two_devices_are_those_of_the_running_designs(self):
        r = lab.analyse()
        cell = cell_lab.analyse(simulate=False)
        small = r["loss"]["small_switch"]
        self.assertEqual(v(small["rms_current"]), v(cell["buck"]["upper_position"]["rms"]))
        self.assertEqual(v(small["switching_frequency"]), v(cell["inputs"]["frequency"]))
        self.assertAlmostEqual(v(small["total"]), lab.R_ON_SMALL * v(cell["buck"]["upper_position"]["rms"]) ** 2 + lab.E_SWITCH_SMALL * 100e3, places=12)
        chain = chain_lab.analyse()
        inverter = r["decision"]["inverter_position"]
        self.assertEqual(v(inverter["loss"]), v(chain["loss"]["per_device"]))
        self.assertEqual(v(inverter["on_the_heat_sink"]["junction"]), v(chain["temperatures"]["junction"]))
        self.assertEqual(v(inverter["on_the_heat_sink"]["junction_to_ambient_per_watt_in_one_device"]), v(chain["junction_to_ambient_per_watt_in_one_device"]))
        self.assertEqual(v(r["inputs"]["ambient_temperature"]), lc.T_AMBIENT)
        self.assertEqual(v(r["inputs"]["junction_design_limit"]), lc.T_J_DESIGN)

    def test_most_of_the_rise_lies_at_the_surface(self):
        c = lab.analyse()["chain"]
        self.assertGreater(v(c["rise_copper_to_air"]), 0.8 * v(c["rise_total"]))
        self.assertGreater(v(c["rise_copper_to_air"]), v(c["rise_spreading"]))
        self.assertGreater(v(c["rise_spreading"]), v(c["rise_junction_to_pad"]))
        self.assertAlmostEqual(v(c["rise_junction_to_pad"]) + v(c["rise_spreading"]) + v(c["rise_copper_to_air"]), v(c["rise_total"]), places=9)
        self.assertAlmostEqual(v(c["junction"]), 40.0 + v(c["rise_total"]), places=9)

    def test_a_large_copper_area_gains_less_than_its_size(self):
        r = lab.analyse()
        rows = [area_row(r, a) for a in lab.AREAS_CM2]
        ratios = []
        for smaller, larger in zip(rows, rows[1:]):
            self.assertLess(v(larger["junction_to_ambient"]), v(smaller["junction_to_ambient"]))
            self.assertLess(v(larger["fin_efficiency"]), v(smaller["fin_efficiency"]))
            self.assertGreater(v(larger["junction_to_ambient"]), v(larger["isothermal_board"]))
            ratios.append(v(larger["junction_to_ambient"]) / v(smaller["junction_to_ambient"]))
        # Every doubling gains less than the one before; from the design's area on it gains clearly less than half.
        self.assertEqual(ratios, sorted(ratios))
        self.assertGreater(ratios[3], 0.55)                       # 8 -> 16 cm2, the prediction of "Try it"
        self.assertGreater(ratios[4], 0.65)
        # The dashed line of the figure: with the copper at one temperature the board is 1 / (h A).
        for row in rows:
            cooled = 2.0 * v(row["copper_area_per_face"]) * 1e-4 - lab.PAD_AREA
            self.assertAlmostEqual(v(row["isothermal_board"]), lab.R_JUNCTION_PAD + 1.0 / (10.0 * cooled), places=9)
            self.assertAlmostEqual(v(row["fin_efficiency"]), 1.0 / (10.0 * cooled * v(row["board"])), places=12)
        floor = v(r["against_area"]["floor"]["junction_to_ambient"])
        self.assertLess(floor, v(rows[-1]["junction_to_ambient"]))
        # "as much copper as you like": ten times more copper still changes nothing.
        self.assertAlmostEqual(lab.chain(10 * lab.FLOOR_AREA_CM2, 9, 10.0, 1.0, 40.0)["total"], floor, places=3)
        # The fin length is the radius beyond which copper adds little: the largest step of the figure reaches it.
        self.assertAlmostEqual(v(r["elements"]["fin_length"]), math.sqrt(lab.K_COPPER * lab.COPPER_THICKNESS / 10.0), places=12)
        self.assertLess(abs(math.sqrt(32e-4 / math.pi) / v(r["elements"]["fin_length"]) - 1.0), 0.2)

    def test_vias_pay_where_the_near_copper_is_small_and_stop_paying_after_nine(self):
        vias = lab.analyse()["against_vias"]
        same, near = vias["same_copper_on_both_faces"], vias["small_near_copper"]
        self.assertAlmostEqual(v(via_row(same["rows"], 9)["via_field"]), v(lab.analyse()["elements"]["one_via"]) / 9, places=9)
        for rows in (same["rows"], near["rows"]):
            values = [v(row["junction_to_ambient"]) for row in rows]
            self.assertEqual(values, sorted(values, reverse=True))
        self.assertLess(v(same["gain_of_the_first_nine"]), 5.0)
        self.assertGreater(v(near["gain_of_the_first_nine"]), 30.0)
        self.assertLess(v(near["gain_from_nine_to_twenty_five"]), 0.25 * v(near["gain_of_the_first_nine"]))
        self.assertEqual(v(via_row(same["rows"], 9)["junction_to_ambient"]), v(lab.analyse()["chain"]["junction_to_ambient"]))

    def test_the_coefficient_of_the_air_moves_the_result_most(self):
        half, base, double = lab.analyse()["sensitivity"]["rows"]
        self.assertEqual([v(row["heat_transfer_coefficient"]) for row in (half, base, double)], [5.0, 10.0, 20.0])
        self.assertGreater(v(half["junction_to_ambient"]), 1.8 * v(base["junction_to_ambient"]))   # "nearly doubles"
        self.assertLess(v(half["junction_to_ambient"]), 2.0 * v(base["junction_to_ambient"]))
        self.assertLess(v(double["junction_to_ambient"]), 0.6 * v(base["junction_to_ambient"]))

    def test_the_board_suffices_for_the_small_switch_and_not_for_the_inverter(self):
        r = lab.analyse()
        d = r["decision"]
        self.assertTrue(d["small_switch"]["within_design_limit"])
        self.assertLess(v(d["small_switch"]["loss"]), v(d["allowable_loss"]))
        self.assertAlmostEqual(v(d["allowable_loss"]), 110.0 / v(r["chain"]["junction_to_ambient"]), places=9)
        inverter = d["inverter_position"]
        self.assertTrue(inverter["heat_sink_needed"])
        self.assertAlmostEqual(v(inverter["needed_junction_to_ambient"]), 110.0 / v(inverter["loss"]), places=9)
        # "A better package or more vias do not close that gap": the floor with the inverter device's own junction to
        # case and every via that fits is lower than the floor the lesson quotes, and still above what is needed.
        own = v(inverter["on_the_board"]["floor_with_any_copper_area"])
        self.assertLess(v(inverter["needed_junction_to_ambient"]), own)
        self.assertLess(own, v(r["against_area"]["floor"]["junction_to_ambient"]))
        # The surface that cools in the worked example: both faces less the pad the device covers.
        self.assertAlmostEqual(v(r["elements"]["cooled_area"]), 2 * 8.0 - 0.25, places=9)
        self.assertAlmostEqual(v(r["chain"]["copper_to_air"]), 1.0 / (10.0 * v(r["elements"]["cooled_area"]) * 1e-4), places=9)
        self.assertGreater(v(inverter["loss"]), v(r["against_area"]["floor"]["allowable_loss"]))
        self.assertGreater(v(inverter["on_the_board"]["junction"]), 2 * 150.0)
        self.assertTrue(inverter["on_the_heat_sink"]["within_design_limit"])
        self.assertLess(v(inverter["on_the_heat_sink"]["junction_to_ambient_per_watt_in_one_device"]), v(inverter["needed_junction_to_ambient"]))

    # ---- the interactive figure
    def test_every_frame_of_the_area_figure_shows_what_the_lab_computes(self):
        data = self.manifest("t6-area")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.AREAS_CM2))
        self.assertEqual(data["steps"][data["default"]]["number"], lab.COPPER_AREA_CM2)
        result = lab.analyse()
        for step in data["steps"]:
            row = area_row(result, step["number"])
            again = lab.analyse(copper_area=step["number"])["chain"]     # the same step computed as its own design
            self.assertAlmostEqual(v(again["junction_to_ambient"]), v(row["junction_to_ambient"]), places=9)
            self.assertAlmostEqual(v(again["junction"]), v(row["junction_temperature"]), places=9)
            inside = v(row["junction_temperature"]) <= 150.0
            self.assertEqual(row["within_design_limit"], inside)
            expected = [f(v(row["junction_to_ambient"]), 1, "K/W"), f(v(row["junction_temperature"]), 1, DEGREE + "C"),
                        f(100 * v(row["fin_efficiency"]), 0, "%")]
            # A step beyond the limit says so in its read-out and in its frame: the model is only arithmetic there.
            flags = {"en": "" if inside else ", over limit", "zh-CN": "" if inside else "（超过上限）"}
            for language in ("en", "zh-CN"):
                self.assertEqual([readout["value"][language] for readout in step["readouts"]],
                                 [expected[0], expected[1] + flags[language], expected[2]])
            for file, content in self.frame_texts("t6-area", step).items():
                self.assertEqual(("only arithmetic" in content) or ("只是算术" in content), not inside, file)
            self.assertEqual("no device survives" in step["alt"]["en"], not inside)
            self.assertEqual(step["value"]["en"], f"{step['number']:.0f} cm\u00b2")
            for file, content in self.frame_texts("t6-area", step).items():
                for text in expected + [f"{step['number']:.0f} cm\u00b2"]:
                    self.assertIn(text, content, file)
            self.assertIn(f(v(row["junction_to_ambient"]), 1), step["alt"]["en"])
            self.assertIn("within" if inside else "above", step["alt"]["en"])


if __name__ == "__main__":
    unittest.main()
