"""The lesson "Measuring efficiency and loss": every number it teaches is computed by its lab, the statements it
makes about those numbers hold, the frames of its interactive figure show the lab's values, and the lab agrees with
the labs of the inverter it measures."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import lesson_checks as course  # noqa: E402

import loss_budget as budget_lab  # noqa: E402
import loss_core as lc  # noqa: E402
import p4_efficiency as figures  # noqa: E402
import practice_efficiency as lab  # noqa: E402
import thermal_chain as chain_lab  # noqa: E402
import thermal_transient as transient_lab  # noqa: E402

f = course.f
DEGREE = "\u00b0"
PM = "\u00b1"


def v(quantity: dict) -> float:
    return quantity["value"]


def early(result: dict, time: float) -> dict:
    return next(row for row in result["heat_sink"]["read_too_early"] if v(row["time"]) == time)


class MeasuringEfficiency(course.LessonChecks, unittest.TestCase):
    SLUG = "measuring-efficiency-and-loss"
    FOLDER = "curriculum/power-electronics/practical-design"
    MODULE = "pe.practical"
    FIGURES = figures
    INTERACTIVE = ("p4-instrument",)
    # The inverter's ratings, the assumed instruments, sensors and delay, and the round figures of the statistics.
    GIVEN = ["99", "10", "0.5", "0.1", "0.3", "0.4", "95", "50", "0.9", "1.2", "150", "300", "4180", "0.05"]

    def quoted(self) -> list[str]:
        r = lab.analyse()
        i, e, p, m = r["inverter"], r["electrical"], r["precise"], r["monte_carlo"]
        reading, sink, flow = r["power_reading"], r["heat_sink"], r["calorimeter"]
        return [
            f(v(i["input_power"]), 1, "W"), f(v(i["output_power"]), 1, "W"), f(v(i["loss"]), 1, "W"),
            f(100 * v(i["efficiency"]), 2, "%"), f(v(i["efficiency"]), 4),
            f(v(e["u_input_power"]), 1, "W"), f(v(e["u_output_power"]), 1, "W"), f(v(e["u_loss"]), 1, "W"),
            f(100 * v(e["u_loss_relative"]), 0, "%"), f(v(e["u_efficiency"]), 4),
            f(v(p["u_loss"]), 1, "W"), f(100 * v(p["u_loss_relative"]), 0, "%"),
            f(v(m["loss_standard_deviation"]), 1, "W"), f(100 * v(m["share_expected_from_the_normal_distribution"]), 1, "%"),
            f(v(reading["phase_error_degrees"]), 2) + DEGREE, f(100 * v(reading["ac_side"]["power_error_relative"]), 2, "%"),
            f(v(reading["ac_side"]["power_error"]), 1, "W"), f(100 * v(reading["ac_side"]["as_share_of_the_loss"]), 0, "%"),
            f(v(reading["inductor"]["power_factor"]), 3), f(100 * v(reading["inductor"]["power_error_relative"]), 1, "%"),
            f(v(reading["at_the_switching_frequency"]["phase_error_degrees"]), 1) + DEGREE, f(v(reading["at_the_switching_frequency"]["frequency"]) / 1e3, 2, "kHz"), f(v(reading["ripple"]["loss_it_adds"]), 2, "W"),
            f(v(sink["rise"]), 1, "K"), f(v(sink["loss"]), 1, "W"), f(v(sink["u_loss"]), 1, "W"), f(100 * v(sink["u_loss_relative"]), 1, "%"),
            f(v(sink["calibration_heater"]["u_power"]), 1, "W"),
            f(v(early(r, 300.0)["apparent_loss"]), 1, "W"), f(v(sink["waiting"]["time"]), 0, "s"),
            f(100 * v(sink["waiting"]["short_of_the_final_rise"]), 1, "%"),
            f(v(flow["rise"]), 2, "K"), f(v(flow["u_loss"]), 1, "W"), f(100 * v(flow["u_loss_relative"]), 1, "%"),
            f(v(r["efficiency_from_heat"]["u_efficiency"]), 4),
            f(100 * v(r["break_even"]["precise_instrument"]), 1, "%"),
        ]

    # ---- agreement with the labs of the inverter
    def test_the_converter_under_test_is_the_inverter_of_the_loss_and_thermal_lessons(self):
        i = lab.analyse()["inverter"]
        budget = budget_lab.analyse()["budget"]
        self.assertEqual(v(i["output_power"]), v(budget["output_power"]))
        self.assertEqual(v(i["loss"]), v(budget["total_loss"]))
        self.assertEqual(v(i["efficiency"]), v(budget["efficiency"]))
        self.assertAlmostEqual(v(i["input_power"]) - v(i["output_power"]), v(budget["total_loss"]), places=9)
        self.assertEqual(v(i["power_factor"]), lc.OP.power_factor)
        chain = chain_lab.analyse()
        self.assertEqual(v(i["loss_on_the_heat_sink"]), v(chain["loss"]["on_the_sink"]))
        self.assertEqual(v(i["loss_on_the_heat_sink"]), v(budget["semiconductors"]))
        self.assertEqual(v(i["sink_rise"]), v(chain["temperatures"]["rise_sink_to_ambient"]))
        self.assertEqual(v(i["sink_to_ambient"]), v(chain["cooling"]["sink_to_ambient"]))
        self.assertEqual(v(i["sink_time_constant"]), v(transient_lab.analyse()["time_constants"]["sink_to_ambient"]))
        ripple = budget_lab.analyse()["not_modelled"]["current_ripple"]
        self.assertAlmostEqual(v(lab.analyse()["power_reading"]["ripple"]["loss_it_adds"]), v(ripple["would_add_in_switches_and_windings"]), places=12)

    # ---- the statements the lesson makes about its numbers
    def test_the_loss_is_about_one_per_cent_and_the_efficiency_near_99_per_cent(self):
        i = lab.analyse()["inverter"]
        self.assertLess(abs(v(i["loss"]) / v(i["input_power"]) - 0.01), 0.001)
        self.assertLess(abs(v(i["efficiency"]) - 0.99), 0.001)

    def test_the_uncertainty_of_the_difference(self):
        r = lab.analyse()
        i, e, p = r["inverter"], r["electrical"], r["precise"]
        # Recomputed here from the two readings alone.
        u_in, u_out = 0.005 * v(i["input_power"]), 0.005 * v(i["output_power"])
        self.assertAlmostEqual(v(e["u_input_power"]), u_in, places=9)
        self.assertAlmostEqual(v(e["u_output_power"]), u_out, places=9)
        self.assertAlmostEqual(v(e["u_loss"]), math.sqrt(u_in ** 2 + u_out ** 2), places=9)
        eta = v(i["efficiency"])
        self.assertAlmostEqual(v(e["u_loss_relative"]), 0.005 * math.sqrt(1 + eta ** 2) / (1 - eta), places=9)   # the lesson's formula
        self.assertAlmostEqual(v(p["u_loss"]), v(e["u_loss"]) / 5, places=9)
        self.assertGreater(v(e["expanded_u_loss_k2"]), v(i["loss"]))                 # "wider still"
        self.assertAlmostEqual(v(e["expanded_u_loss_k2"]), 2 * v(e["u_loss"]), places=12)
        # The channels' gains make the instrument's uncertainty.
        self.assertAlmostEqual(v(r["power_reading"]["u_gain"]), 0.005, places=12)
        self.assertAlmostEqual(math.hypot(0.003, 0.004), 0.005, places=12)

    def test_a_shared_error_cancels(self):
        loss = v(lab.analyse()["inverter"]["loss"])
        together = lab.analyse(correlation=1.0)["electrical"]
        self.assertAlmostEqual(v(together["u_loss"]), 0.005 * loss, places=9)
        self.assertAlmostEqual(v(together["u_efficiency"]), 0.0, places=12)
        partly = lab.analyse(correlation=0.9)["electrical"]                           # the prediction of "Try it": smaller
        self.assertLess(v(partly["u_loss"]), 0.35 * v(lab.analyse()["electrical"]["u_loss"]))

    def test_the_simulation_confirms_the_formula(self):
        m = lab.analyse()["monte_carlo"]
        self.assertEqual(m["seed"], lab.SEED)
        self.assertLess(abs(v(m["relative_difference_loss"])), 0.01)
        self.assertLess(abs(v(m["relative_difference_efficiency"])), 0.01)
        # "the run agrees": the seeded share of negative losses lies within two standard errors of the expected share.
        expected = v(m["share_expected_from_the_normal_distribution"])
        self.assertAlmostEqual(expected, 0.5 * math.erfc(v(lab.analyse()["inverter"]["loss"]) / v(m["loss_formula"]) / math.sqrt(2)), places=12)
        self.assertLess(abs(v(m["share_of_runs_with_a_negative_loss"]) - expected), 2 * math.sqrt(expected * (1 - expected) / m["samples"]))
        self.assertEqual(f(v(m["loss_formula"]), 1, "W"), "71.0 W")

    def test_the_delay_matters_where_the_power_factor_is_low(self):
        reading = lab.analyse()["power_reading"]
        w = 2 * math.pi * 50.0
        self.assertAlmostEqual(v(reading["phase_error_degrees"]), 360.0 * 50.0 * 10e-6, places=12)
        ac, choke = reading["ac_side"], reading["inductor"]
        self.assertAlmostEqual(v(ac["power_error_relative"]), math.tan(math.acos(0.9)) * w * 10e-6, places=12)
        self.assertAlmostEqual(v(ac["power_error"]), v(ac["power_error_relative"]) * 10000.0, places=9)
        self.assertAlmostEqual(v(choke["power_error_relative"]), math.tan(math.acos(v(choke["power_factor"]))) * w * 10e-6, places=12)
        # The inductor's power factor, recomputed from the labs' winding resistance, core loss and inductance.
        current = lc.core.closed_form_currents(lc.OP.current_peak, lc.OP.modulation_index, lc.OP.bridge_displacement_factor)["phase_rms"]
        active, reactive = lc.R_INDUCTOR * current ** 2 + lc.P_CORE / 3, w * lc.OP.l_phase * current ** 2
        self.assertAlmostEqual(v(choke["power_factor"]), active / math.hypot(active, reactive), places=12)
        self.assertLess(v(choke["power_factor"]), 0.05)                              # "near zero"
        ratio = v(choke["power_error_relative"]) / v(ac["power_error_relative"])     # "about fifty times" of the alternative text
        self.assertTrue(45 < ratio < 55, ratio)
        self.assertAlmostEqual(v(reading["at_the_switching_frequency"]["phase_error_degrees"]), 360.0 * lc.F_SW * 10e-6, places=9)
        self.assertLess(v(reading["ripple"]["as_share_of_the_loss"]), 0.002)         # "carries little power"

    def test_the_heat_sink_reads_the_loss_of_the_switches(self):
        r = lab.analyse()
        sink = r["heat_sink"]
        self.assertAlmostEqual(v(sink["rise"]) / v(sink["resistance"]), v(sink["loss"]), places=9)
        relative = math.hypot(0.02, math.sqrt(2) * 0.5 / v(sink["rise"]))
        self.assertAlmostEqual(v(sink["u_loss_relative"]), relative, places=12)
        self.assertAlmostEqual(v(sink["u_loss"]), relative * v(sink["loss"]), places=12)
        self.assertLess(v(sink["loss"]), v(r["inverter"]["loss"]))                    # "sees only the switches"
        self.assertAlmostEqual(v(sink["calibration_heater"]["u_power"]), 0.005 * v(sink["loss"]), places=12)
        # The same relative uncertainty whatever power passes through: it does not depend on the instrument of the powers.
        self.assertEqual(lab.analyse(u_power=0.001)["heat_sink"]["u_loss"], sink["u_loss"])

    def test_the_wait(self):
        sink = lab.analyse()["heat_sink"]
        self.assertEqual(v(sink["waiting"]["time"]), 5 * 150.0)
        self.assertAlmostEqual(v(sink["waiting"]["short_of_the_final_rise"]), math.exp(-5), places=12)
        row = early(lab.analyse(), 300.0)
        self.assertAlmostEqual(v(row["apparent_loss"]), v(sink["loss"]) * (1 - math.exp(-2)), places=9)
        losses = [v(r["apparent_loss"]) for r in sink["read_too_early"]]
        self.assertEqual(losses, sorted(losses))
        self.assertLess(losses[-1], v(sink["loss"]))
        # What the figure prints above its marks.
        texts = self.outputs()[f"{figures.OUT}/p4-waiting.svg"]
        for r in sink["read_too_early"][:-1]:
            self.assertIn(f">{v(r['apparent_loss']):.1f}<", texts)

    def test_the_calorimeter_and_the_efficiency(self):
        r = lab.analyse()
        flow, i = r["calorimeter"], r["inverter"]
        rise = v(i["loss"]) / (0.005 * 4180.0)
        self.assertAlmostEqual(v(flow["rise"]), rise, places=12)
        relative = math.sqrt(0.01 ** 2 + (math.sqrt(2) * 0.05 / rise) ** 2 + (1.0 / v(i["loss"])) ** 2)
        self.assertAlmostEqual(v(flow["u_loss_relative"]), relative, places=12)
        from_heat = r["efficiency_from_heat"]
        share = v(i["loss"]) / v(i["input_power"])
        self.assertAlmostEqual(v(from_heat["efficiency"]), 1 - share, places=12)
        self.assertAlmostEqual(v(from_heat["u_efficiency"]), share * math.hypot(relative, 0.005), places=12)
        # "whose uncertainty hardly matters": the input power's 0.5 % adds less than 3 % to the uncertainty of the efficiency.
        self.assertLess(v(from_heat["u_efficiency"]) / (share * relative), 1.03)
        first, second, third = r["comparison"]
        self.assertGreater(v(first["u_loss"]), v(second["u_loss"]))
        self.assertGreater(v(second["u_loss"]), 5 * v(third["u_loss"]))
        self.assertGreater(v(first["u_efficiency"]), 30 * v(third["u_efficiency"]))
        even = v(r["break_even"]["precise_instrument"])
        self.assertAlmostEqual(lab.electrical(10000.0, even, 0.001)["u_loss_relative"], relative, places=6)
        self.assertLess(lab.electrical(10000.0, even - 0.01, 0.001)["u_loss_relative"], relative)   # below it the instrument is better
        self.assertLess(v(r["break_even"]["chosen_instrument"]), even)

    def test_the_figures_show_the_numbers_of_the_lab(self):
        outputs = self.outputs()
        r = lab.analyse()
        i, e, p, flow, sink = r["inverter"], r["electrical"], r["precise"], r["calorimeter"], r["heat_sink"]
        expected = {
            "p4-difference": [f(v(i["input_power"]), 1, "W"), f(v(i["output_power"]), 1, "W"), f(v(i["loss"]), 1, "W"),
                              f(v(e["u_input_power"]), 1, "W"), f(v(e["u_output_power"]), 1, "W"), f(v(e["u_loss"]), 1, "W")],
            "p4-phase": [f(100 * v(r["power_reading"]["inductor"]["power_error_relative"]), 1, "%"),
                         f(100 * v(r["power_reading"]["ac_side"]["power_error_relative"]), 2, "%"),
                         f(v(r["power_reading"]["inductor"]["power_factor"]), 3), f(v(r["power_reading"]["ac_side"]["power_error"]), 1, "W")],
            "p4-heat": [f(v(sink["rise"]), 1, "K"), f(v(sink["loss"]), 1, "W"), f(v(sink["u_loss"]), 1, "W")],
            "p4-compare": [f(v(e["u_loss"]), 1, "W"), f(v(p["u_loss"]), 1, "W"), f(v(flow["u_loss"]), 1, "W"),
                           f(v(e["u_efficiency"]), 4), f(v(p["u_efficiency"]), 4), f(v(r["efficiency_from_heat"]["u_efficiency"]), 4),
                           f(100 * v(e["u_loss_relative"]), 0, "%"), f(100 * v(p["u_loss_relative"]), 0, "%"), f(100 * v(flow["u_loss_relative"]), 0, "%")],
        }
        for name, strings in expected.items():
            for tail in (".svg", ".narrow.svg", ".zh-CN.svg", ".zh-CN.narrow.svg"):
                content = outputs[f"{figures.OUT}/{name}{tail}"]
                for string in strings:
                    self.assertIn(string, content, f"{name}{tail}")

    # ---- the interactive figure
    def test_every_frame_of_the_instrument_figure_shows_what_the_lab_computes(self):
        data = self.manifest("p4-instrument")
        self.assertEqual([step["number"] for step in data["steps"]], [100 * u for u in lab.INSTRUMENT_STEPS])
        self.assertEqual(data["steps"][data["default"]]["number"], 100 * lab.U_ORDINARY)
        efficiency = v(lab.analyse()["inverter"]["efficiency"])
        shares = []
        for step, u in zip(data["steps"], lab.INSTRUMENT_STEPS):
            again = lab.analyse(u_power=u)["electrical"]                              # the same step computed as its own run
            row = next(r for r in lab.analyse()["against_instrument"]["rows"] if v(r["u_power"]) == u)
            for key in ("u_loss", "u_loss_relative", "u_efficiency"):
                self.assertAlmostEqual(v(again[key]), v(row[key]), places=12)
            expected = [f(v(again["u_loss"]), 1, "W"), f(100 * v(again["u_loss_relative"]), 0, "%"),
                        f"{f(efficiency, 4)} {PM} {f(v(again['u_efficiency']), 4)}"]
            self.assertEqual([readout["value"]["en"] for readout in step["readouts"]], expected)
            self.assertEqual([readout["value"]["zh-CN"] for readout in step["readouts"]], expected)
            value = f(100 * u, 2 if u < 0.001 else 1, "%")
            self.assertEqual(step["value"]["en"], value)
            for file, content in self.frame_texts("p4-instrument", step).items():
                for text in expected + [value]:
                    self.assertIn(text, content, file)
            self.assertIn(expected[0], step["alt"]["en"])
            self.assertEqual("more than the loss itself" in step["alt"]["en"], v(again["u_loss"]) > v(lab.analyse()["inverter"]["loss"]))
            shares.append(v(again["u_loss_relative"]))
        self.assertEqual(shares, sorted(shares))
        # The dashed line of every frame is the calorimeter's relative uncertainty.
        heat = f(100 * v(lab.analyse()["calorimeter"]["u_loss_relative"]), 1, "%")
        for step in data["steps"]:
            for file, content in self.frame_texts("p4-instrument", step).items():
                self.assertIn(heat, content, file)


if __name__ == "__main__":
    unittest.main()
