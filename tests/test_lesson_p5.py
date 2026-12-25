"""The lesson "Pre-charge and converter protection": every number it teaches is computed by its lab, the statements
it makes about those numbers hold, the frames of its interactive figure show the lab's values, and the lab agrees
with the labs of the 10 kW inverter."""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import lesson_checks as course  # noqa: E402

import device_core as dev  # noqa: E402
import gate_drive_dead_time as dead_time_lab  # noqa: E402
import gate_drive_sizing as sizing_lab  # noqa: E402
import inverter_currents as currents_lab  # noqa: E402
import loss_core as lc  # noqa: E402
import p5_protection as figures  # noqa: E402
import practice_protection as lab  # noqa: E402
import thermal_chain as chain_lab  # noqa: E402
import thermal_transient as transient_lab  # noqa: E402

f = course.f
DEGREE, MU, OMEGA = "\u00b0", "\u03bc", "\u03a9"


def v(quantity: dict) -> float:
    return quantity["value"]


class Protection(course.LessonChecks, unittest.TestCase):
    SLUG = "precharge-and-converter-protection"
    FOLDER = "curriculum/power-electronics/practical-design"
    MODULE = "pe.practical"
    FIGURES = figures
    INTERACTIVE = ("p5-energy",)
    # The inverter of the course (10 kW, 800 V, 2.5 mH, devices of 1200 V with a design limit of 960 V and 150 degC)
    # and the assumed values of this lesson: 10 uH, 470 uF, 47 Ohm, 95 %, 60 mOhm, 68 kOhm, 40 V, 1.5, 2000 J, 40 A, 60 A, 880 V, 210 us, 10 K, 1.25.
    GIVEN = ["10", "800", "2.5", "1200", "960", "150", "470", "47", "95", "68", "60", "1.5", "2000", "880", "1.25", "40", "210"]

    def quoted(self) -> list[str]:
        r = lab.analyse()
        d, p, b, fault = r["direct_connection"], r["precharge"], r["bypass"], r["fault_during_precharge"]
        oc, ov, ot = r["overcurrent"], r["overvoltage"], r["overtemperature"]
        over = ot["overload"]
        return [
            f(v(d["peak_current"]), 0, "A"), f(v(d["peak_capacitor_voltage"]), 0, "V"), f(v(d["lossless_peak_voltage"]), 0, "V"),
            f(v(p["peak_current"]), 1, "A"), f(1e3 * v(p["time_to_close"]), 1, "ms"), f(v(p["stored_energy"]), 1, "J"),
            f(v(p["energy_of_the_attempts_in_a_row"]), 0, "J"),
            f(v(b["residual_step"]), 0, "V"), f(v(b["peak_current"]), 0, "A"),
            f(v(r["discharge"]["time_to_low_voltage"]), 1, "s"),
            f(1e-3 * v(fault["power_in_resistor"]), 1, "kW"), f(v(fault["energy_at_timeout"]), 0, "J"),
            f(v(oc["sensor_reads_at_most"]), 1, "A"), f(v(oc["trips_at_the_latest_at"]), 1, "A"),
            f(1e-6 * v(oc["current_slope"]), 2, "A/" + MU + "s"),
            f(1e6 * v(oc["hardware_trip"]["delay"]), 0, MU + "s"), f(v(oc["hardware_trip"]["peak_current"]), 1, "A"),
            f(1e6 * v(oc["sampled_trip"]["delay"]), 0, MU + "s"), f(v(oc["sampled_trip"]["peak_current"]), 1, "A"),
            f(1e-3 * v(ov["rise_rate_at_nominal"]), 1, "V/ms"), f(1e3 * v(ov["time_from_nominal_to_threshold"]), 1, "ms"),
            f(v(ov["turn_off_overshoot"]), 1, "V"), f(v(ov["peak_at_the_device"]), 1, "V"), f(v(ov["link_when_the_bridge_stops"]), 1, "V"),
            f(v(ot["drop_junction_to_sink_at_rated_load"]), 1, "K"), f(v(ot["trip_level_at_the_sensor"]), 1, DEGREE + "C"),
            f(lab.T_WARNING_BELOW, 0, "K"),
            f(v(over["at_the_trip"]["junction_peak"]), 1, DEGREE + "C"), f(v(over["at_the_trip"]["junction_mean"]), 1, DEGREE + "C"), f(v(over["time_to_trip"]), 1, "s"), f(v(over["time_to_warning"]), 1, "s"),
        ]

    # ---- the design is the inverter of the other labs
    def test_the_design_is_the_inverter_of_the_other_labs(self):
        r = lab.analyse()
        self.assertEqual(v(r["design"]["dc_link_voltage"]), dev.V_DC)
        self.assertEqual(v(r["design"]["rated_peak_phase_current"]), dev.I_LOAD)
        self.assertEqual(v(r["design"]["phase_inductance"]), dev.INVERTER.l_phase)
        self.assertEqual(v(r["design"]["blocking_voltage"]), dev.MOSFET.v_rated)
        self.assertEqual(v(r["design"]["dc_link_series_resistance"]), lc.ESR_DC_LINK)
        currents = currents_lab.analyse()["switched_model"]
        self.assertEqual(v(r["overcurrent"]["peak_with_ripple_at_rated_load"]), v(currents["phase_current_peak"]))
        chain = chain_lab.analyse()
        hot = r["overtemperature"]
        self.assertEqual(v(hot["sink_at_rated_load"]), v(chain["temperatures"]["sink"]))
        self.assertEqual(v(hot["junction_at_rated_load"]), v(chain["temperatures"]["junction"]))
        self.assertEqual(v(hot["loss_per_device_at_rated_load"]), v(chain["loss"]["per_device"]))
        self.assertEqual(v(hot["junction_design_limit"]), v(chain["cooling"]["junction_design_limit"]))
        transient = transient_lab.analyse(overload=lab.OVERLOAD)
        self.assertAlmostEqual(v(hot["overload"]["extra_loss_per_device"]), v(transient["overload"]["extra_loss_per_device"]), places=9)
        self.assertAlmostEqual(v(hot["overload"]["ripple_peak_above_mean"]), v(transient["overload"]["peak_above_mean_during_overload"]), places=9)
        self.assertAlmostEqual(v(hot["overload"]["junction_if_it_lasted"]), v(transient["overload"]["junction_if_it_lasted"]), places=6)
        self.assertAlmostEqual(v(hot["overload"]["after_one_second"]["junction_rise"]), v(transient["overload"]["rise_after_one_second"]), places=9)
        self.assertAlmostEqual(v(hot["standstill"]["loss_of_the_most_loaded_device"]), v(transient["standstill"]["loss_of_the_most_loaded_device"]), places=9)
        # The turn-off overshoot is that of the sized gate drive (the 842 V peak of the gate-drive lessons).
        sized = sizing_lab.analyse()["overshoot"]
        self.assertLess(abs(v(r["overvoltage"]["turn_off_peak_at_nominal"]) - v(sized["turn_off_peak_voltage_sized"])), 0.1)
        self.assertEqual(f(v(r["overvoltage"]["turn_off_peak_at_nominal"]), 0, "V"), "842 V")
        self.assertEqual(v(r["overvoltage"]["design_limit"]), v(sized["design_limit_80_percent_of_blocking_voltage"]))
        # The shoot-through is the business of the gate-drive lesson: far faster, and limited by the device.
        short = dead_time_lab.analyse()["short_circuit"]
        self.assertGreater(v(r["overcurrent"]["shoot_through"]["current_slope"]), 1e4 * v(r["overcurrent"]["current_slope"]))
        self.assertGreater(v(short["short_circuit_current_hot"]), v(r["overcurrent"]["limit"]))

    # ---- the statements the lesson makes about its numbers
    def test_a_direct_connection_overshoots_past_the_blocking_voltage(self):
        d = lab.analyse()["direct_connection"]
        self.assertGreater(v(d["peak_capacitor_voltage"]), 1200.0)
        self.assertTrue(d["exceeds_blocking_voltage"])
        self.assertLess(v(d["peak_capacitor_voltage"]), v(d["lossless_peak_voltage"]))
        self.assertEqual(v(d["lossless_peak_voltage"]), 1600.0)
        self.assertLess(v(d["peak_current"]), v(d["lossless_peak_current"]))
        self.assertGreater(v(d["peak_current"]), 100 * v(lab.analyse()["precharge"]["peak_current"]))   # "too small to see"

    def test_the_resistor_absorbs_what_the_capacitor_stores_whatever_its_value(self):
        r = lab.analyse()
        p = r["precharge"]
        stored = 0.5 * 470e-6 * 800.0 ** 2
        self.assertAlmostEqual(v(p["stored_energy"]), stored, places=9)
        self.assertEqual(v(p["energy_in_resistor"]), v(p["stored_energy"]))
        rows = r["against_resistance"]["rows"]
        self.assertEqual([v(row["resistance"]) for row in rows], list(lab.RESISTANCES))
        for row in rows:
            resistance = v(row["resistance"])
            self.assertEqual(v(row["energy_in_resistor"]), v(p["stored_energy"]))
            self.assertAlmostEqual(lab.precharge_energy_numerical(800.0, resistance, 470e-6) / stored, 1.0, places=6)
            self.assertAlmostEqual(v(row["peak_current"]), 800.0 / resistance, places=9)
            self.assertAlmostEqual(v(row["time_to_close"]), resistance * 470e-6 * math.log(20.0), places=9)
        self.assertAlmostEqual(v(p["energy_of_the_attempts_in_a_row"]), 3 * stored, places=9)
        self.assertLess(v(p["energy_of_the_attempts_in_a_row"]), lab.PULSE_RATING)
        # The sequence: the contactor closes at 95 %, on a residue of 40 V that meets only the cable.
        self.assertAlmostEqual(v(p["close_at"]), 760.0, places=9)
        self.assertAlmostEqual(v(r["bypass"]["residual_step"]), 40.0, places=9)
        self.assertAlmostEqual(v(r["bypass"]["peak_current"]), 0.05 * v(r["direct_connection"]["peak_current"]), places=6)
        self.assertLess(v(r["bypass"]["peak_current"]), v(r["bypass"]["resistive_bound"]))
        self.assertAlmostEqual(v(r["discharge"]["time_to_low_voltage"]), 68e3 * 470e-6 * math.log(800.0 / 40.0), places=9)

    def test_a_shorted_link_needs_the_time_out(self):
        r = lab.analyse()
        fault, p = r["fault_during_precharge"], r["precharge"]
        self.assertAlmostEqual(v(fault["power_in_resistor"]), 800.0 ** 2 / 47.0, places=6)
        self.assertAlmostEqual(v(fault["timeout"]), 1.5 * v(p["time_to_close"]), places=12)
        self.assertGreater(v(fault["timeout"]), v(p["time_to_close"]))
        self.assertTrue(fault["within_pulse_rating"])
        self.assertLess(v(fault["energy_at_timeout"]), 2000.0)
        self.assertGreater(v(fault["time_to_pulse_rating"]), v(fault["timeout"]))
        self.assertGreater(v(fault["energy_at_timeout"]), 5 * v(p["stored_energy"]))         # "a part sized for one pulse"
        # A load above this current keeps the link below the closing threshold for ever.
        current = v(p["largest_load_current_that_still_reaches_the_threshold"])
        self.assertAlmostEqual(800.0 - 47.0 * current, 760.0, places=9)

    def test_the_delay_costs_current(self):
        o = lab.analyse()["overcurrent"]
        self.assertAlmostEqual(v(o["largest_normal_peak"]), 1.25 * dev.I_LOAD + v(o["ripple_peak"]), places=9)
        self.assertLess(v(o["sensor_reads_at_most"]), v(o["threshold"]))
        self.assertLess(v(o["trips_at_the_latest_at"]), v(o["limit"]))
        self.assertEqual(v(o["limit"]), 60.0)
        self.assertAlmostEqual(v(o["current_slope"]), 800.0 / 2.5e-3, places=6)
        for path in (o["hardware_trip"], o["sampled_trip"]):
            self.assertAlmostEqual(v(path["peak_current"]), v(o["trips_at_the_latest_at"]) + v(o["current_slope"]) * v(path["delay"]), places=9)
        self.assertTrue(o["hardware_trip"]["within_limit"])
        self.assertFalse(o["sampled_trip"]["within_limit"])
        self.assertLess(v(o["hardware_trip"]["delay"]), v(o["allowed_delay"]))
        self.assertGreater(v(o["sampled_trip"]["delay"]), v(o["allowed_delay"]))
        self.assertAlmostEqual(v(o["sampled_trip"]["delay"]), 2.0 / dev.F_SW, places=12)

    def test_the_voltage_ladder_is_in_order(self):
        o = lab.analyse()["overvoltage"]
        ladder = [v(o[k]) for k in ("nominal", "highest_normal", "threshold", "link_when_the_bridge_stops", "peak_at_the_device",
                                    "design_limit", "blocking_voltage")]
        self.assertEqual(ladder, sorted(ladder))
        self.assertEqual(len(set(ladder)), len(ladder))
        self.assertTrue(o["within_design_limit"])
        self.assertLess(v(o["lowest_threshold"]), v(o["threshold"]))
        self.assertLess(v(o["threshold"]), v(o["highest_threshold"]))
        self.assertAlmostEqual(v(o["rise_rate_at_nominal"]), 10e3 / (470e-6 * 800.0), places=6)
        self.assertAlmostEqual(v(o["time_from_nominal_to_threshold"]), 0.5 * 470e-6 * (880.0 ** 2 - 800.0 ** 2) / 10e3, places=12)
        self.assertAlmostEqual(v(o["peak_at_the_device"]), v(o["link_when_the_bridge_stops"]) + v(o["turn_off_overshoot"]), places=9)
        # What the reader adds up from the printed values is what the lesson prints.
        self.assertEqual(f(round(v(o["link_when_the_bridge_stops"]), 1) + round(v(o["turn_off_overshoot"]), 1), 1), f(v(o["peak_at_the_device"]), 1))
        self.assertAlmostEqual(v(o["link_when_the_bridge_stops"]), math.sqrt((880.0 * 1.01) ** 2 + 2.0 * 10e3 * 210e-6 / 470e-6), places=9)
        # The inductors add little once the bridge has stopped: the link stays below the peak at the device.
        self.assertLess(v(o["link_after_the_inductors_have_emptied"]), v(o["peak_at_the_device"]))
        # A threshold at the top of its window puts the device exactly on its design limit.
        top = lab.analyse(trip_voltage=v(o["highest_threshold"]))["overvoltage"]
        self.assertAlmostEqual(v(top["peak_at_the_device"]), 960.0, places=6)

    def test_the_sensor_is_behind_the_junction(self):
        t = lab.analyse()["overtemperature"]
        over, at = t["overload"], t["overload"]["at_the_trip"]
        self.assertAlmostEqual(v(t["trip_level_at_the_sensor"]), 150.0 - 10.0 - v(t["drop_junction_to_sink_at_rated_load"]), places=9)
        self.assertAlmostEqual(v(t["warning_level_at_the_sensor"]), v(t["trip_level_at_the_sensor"]) - 8.0, places=9)
        self.assertGreater(v(t["warning_level_at_the_sensor"]), v(t["sink_at_rated_load"]))
        # "reacts within a second where the sink needs minutes"
        self.assertGreater(v(over["after_one_second"]["junction_rise"]), 100 * v(over["after_one_second"]["sensor_rise"]))
        self.assertGreater(v(over["time_to_trip"]), 120.0)
        self.assertGreater(v(over["drop_junction_to_sink"]), v(t["drop_junction_to_sink_at_rated_load"]))
        self.assertGreater(v(at["sensor_behind_the_sink"]), 0.5)
        self.assertLess(v(at["junction_peak"]), 150.0)
        self.assertAlmostEqual(v(at["junction_peak"]), v(at["junction_mean"]) + v(over["ripple_peak_above_mean"]), places=9)
        self.assertAlmostEqual(v(at["junction_mean"]), v(at["sink"]) + v(over["drop_junction_to_sink"]), delta=0.01)
        self.assertTrue(at["within_design_limit"])
        self.assertGreater(v(at["margin_used"]), 0.7 * 10.0)            # the margin is nearly used up
        self.assertLess(v(over["time_to_warning"]), v(over["time_to_trip"]))
        # With half the margin the junction passes its design limit before the sensor trips.
        tight = lab.analyse(margin=5.0)["overtemperature"]["overload"]["at_the_trip"]
        self.assertFalse(tight["within_design_limit"])

    def test_the_answers_of_the_self_check_are_right(self):
        text = self.text()
        self.assertAlmostEqual(0.5 * 1000e-6 * 400.0 ** 2, 80.0)
        self.assertAlmostEqual(50.0 + 0.5 * 12.0, 56.0)
        self.assertAlmostEqual((60.0 - 50.0) / 0.5, 20.0)
        self.assertEqual(f(math.sqrt(600.0 ** 2 + 2 * 10.0 / 1000e-6), 1, "V"), "616.4 V")
        self.assertAlmostEqual(150.0 - 15.0 - 20.0 * 0.6, 123.0)
        for answer in ("80 J", "56 A", "20 \u03bcs", "616.4 V", "123 \u00b0C"):
            self.assertIn(answer, text)
            self.assertIn(answer, self.text(language="zh-CN"))

    # ---- the interactive figure
    def test_every_frame_of_the_energy_figure_shows_what_the_lab_computes(self):
        data = self.manifest("p5-energy")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.RESISTANCES))
        self.assertEqual(data["steps"][data["default"]]["number"], lab.R_PRECHARGE)
        energies = set()
        for step in data["steps"]:
            again = lab.analyse(resistance=step["number"])["precharge"]      # the same step computed as its own design
            expected = [f(v(again["peak_current"]), 1, "A"), f(1e3 * v(again["time_to_close"]), 1, "ms"), f(v(again["energy_in_resistor"]), 1, "J")]
            self.assertEqual([readout["value"]["en"] for readout in step["readouts"]], expected)
            self.assertEqual([readout["value"]["zh-CN"] for readout in step["readouts"]], expected)
            self.assertEqual(step["value"]["en"], f"{step['number']:.0f} {OMEGA}")
            for file, content in self.frame_texts("p5-energy", step).items():
                for text in expected + [f"{step['number']:.0f} {OMEGA}"]:
                    self.assertIn(text, content, file)
            for text in (f(v(again["peak_current"]), 1), f(1e3 * v(again["time_to_close"]), 1), f(v(again["energy_in_resistor"]), 1)):
                self.assertIn(text, step["alt"]["en"])
                self.assertIn(text, step["alt"]["zh-CN"])
            energies.add(expected[2])
        self.assertEqual(energies, {"150.4 J"})                              # the point of the figure: the same at every step

    def test_the_figures_show_the_numbers_of_the_lab(self):
        r = lab.analyse()
        outputs = self.outputs()
        import re
        def drawn(name: str) -> str:
            return re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}.svg"])
        d, p, fault, oc, ov, ot = (r[k] for k in ("direct_connection", "precharge", "fault_during_precharge", "overcurrent", "overvoltage", "overtemperature"))
        for text in (f(v(d["peak_current"]), 0, "A"), f(v(d["peak_capacitor_voltage"]), 0, "V"), f(v(p["peak_current"]), 1, "A"), f(1e3 * v(p["time_to_close"]), 1, "ms")):
            self.assertIn(text, drawn("p5-precharge"))
        for text in (f(v(fault["energy_at_timeout"]), 0, "J"), f(1e3 * v(fault["timeout"]), 1, "ms"), f(1e3 * v(fault["time_to_pulse_rating"]), 1, "ms"), "2000 J"):
            self.assertIn(text, drawn("p5-timeout"))
        for text in (f(v(oc["hardware_trip"]["peak_current"]), 1, "A"), f(v(oc["sampled_trip"]["peak_current"]), 1, "A"), f(v(oc["trips_at_the_latest_at"]), 1, "A")):
            self.assertIn(text, drawn("p5-overcurrent"))
        for text in (f(v(ov["peak_at_the_device"]), 1, "V"), f(v(ov["link_when_the_bridge_stops"]), 1, "V"), f(v(ov["margin_to_design_limit"]), 1, "V"), "880 V", "960 V", "1200 V"):
            self.assertIn(text, drawn("p5-voltage-ladder"))
        for text in (f(v(ot["trip_level_at_the_sensor"]), 1, DEGREE + "C"), f(v(ot["warning_level_at_the_sensor"]), 1, DEGREE + "C"),
                     f(v(ot["overload"]["at_the_trip"]["junction_peak"]), 1, DEGREE + "C"), f(v(ot["overload"]["time_to_trip"]), 1, "s")):
            self.assertIn(text, drawn("p5-temperature"))
        # Every figure says that it is a calculation or the circuit of the model; the circuit shows the lab's values.
        for name in figures.FIGURES:
            self.assertRegex(drawn(name), r"Model result|not a measurement|Circuit of the model", name)
        for text in ("47 \u03a9", "470 \u03bcF", "68 k\u03a9"):
            self.assertIn(text, drawn("p5-arrangement"))

    def test_the_lesson_says_what_it_is_and_is_not(self):
        text = self.text()
        self.assertIn("prepares for the laboratory and does not replace it", text)
        self.assertIn("not compliance guidance", text)
        self.assertIn("dead-time-miller-turn-on-and-protection.md", text)
        self.assertIn("No AIPE tool sizes a pre-charge circuit", text)
        self.assertNotRegex(text, r"\b(IEC|UL|CISPR|IPC)\b")


if __name__ == "__main__":
    unittest.main()
