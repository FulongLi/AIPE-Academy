"""Tests of the lab "From specification to design review": every row of the review is what the lab that owns the
value returns, the margins follow from limit and value, the worst case and the sensitivity study move the way the
physics says, invalid inputs are refused and the command line works."""
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT / "labs/power-electronics"
sys.path.insert(0, str(LABS))

import design_review as lab  # noqa: E402
import device_core as dev  # noqa: E402
import device_datasheet as datasheet_lab  # noqa: E402
import gate_drive_dead_time as dead_time_lab  # noqa: E402
import gate_drive_sizing as sizing_lab  # noqa: E402
import inverter_core as core  # noqa: E402
import inverter_currents as currents_lab  # noqa: E402
import inverter_spwm as spwm_lab  # noqa: E402
import inverter_zero_sequence as zero_sequence_lab  # noqa: E402
import loss_budget as budget_lab  # noqa: E402
import loss_core as lc  # noqa: E402
import thermal_chain as chain_lab  # noqa: E402
import thermal_electro as electro_lab  # noqa: E402
import thermal_transient as transient_lab  # noqa: E402


def v(quantity: dict) -> float:
    return quantity["value"]


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(LABS / "design_review.py"), *args], capture_output=True, text=True, timeout=180)


def no_nan(value) -> bool:
    if isinstance(value, dict):
        return all(no_nan(x) for x in value.values())
    if isinstance(value, (list, tuple)):
        return all(no_nan(x) for x in value)
    return not isinstance(value, float) or math.isfinite(value)


class DesignReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()
        cls.rows = lab.by_id(cls.r["review"]["rows"])

    # ---- defaults
    def test_default_review(self):
        r, review = self.r, self.r["review"]
        self.assertEqual((r["model"], r["validation_status"]), ("design-review-v1", "analytical-example"))
        self.assertTrue(no_nan(r))
        self.assertEqual(len(review["rows"]), 10)
        self.assertEqual(review["tightest"], "voltage_peak")
        self.assertTrue(review["all_rows_meet"])
        self.assertEqual(review["rows_that_do_not_meet"], [])
        self.assertEqual(review["evidence"], {"analytical": 5, "simulated": 5, "measured": 0})
        self.assertEqual([row["id"] for row in review["rows"]][-1], "short_circuit")
        self.assertTrue(all(row["measured"] == "none" for row in review["rows"]))
        self.assertTrue(all(row["condition"] and row["verification"] and row["requirement"] for row in review["rows"]))
        self.assertEqual(len(r["assumed"]), len(lab.ASSUMED))
        self.assertFalse(r["aipe"]["executed"])
        self.assertIn("not a measurement", r["limitations"][0])

    def test_the_design_is_the_running_inverter(self):
        design, op = self.r["design"], core.OperatingPoint()
        self.assertEqual((v(design["power"]), v(design["dc_link_voltage"]), v(design["line_to_line_voltage_rms"])), (op.power, op.v_dc, op.v_ll_rms))
        self.assertEqual(v(design["switching_frequency"]), op.f_sw)
        self.assertEqual(v(design["switching_frequency"]), 10050.0)
        self.assertEqual(v(design["ambient_temperature"]), lc.T_AMBIENT)
        self.assertEqual(v(design["blocking_voltage"]), dev.MOSFET.v_rated)
        self.assertEqual(v(design["modulation_index_limit_with_third_harmonic_injection"]),
                         v(zero_sequence_lab.analyse()["schemes"]["thi"]["modulation_index_limit"]))

    # ---- every row is what the owning lab returns
    def test_the_inverter_rows_are_those_of_the_inverter_labs(self):
        spwm, currents = spwm_lab.analyse(), currents_lab.analyse(run_ngspice=False)
        row = self.rows["modulation_index"]
        self.assertEqual(v(row["value"]), v(spwm["operating_point"]["modulation_index"]))
        self.assertEqual(v(row["limit"]), v(spwm["linear_range"]["modulation_index_limit"]))
        self.assertAlmostEqual(v(row["margin"]), v(spwm["linear_range"]["margin_left"]), places=12)
        self.assertEqual(v(self.rows["device_current"]["value"]), v(currents["switched_model"]["high_side_position"]["position_current_rms"]))
        self.assertEqual(v(self.rows["capacitor_current"]["value"]), v(currents["switched_model"]["dc_link_capacitor_current_rms"]))
        self.assertEqual(v(self.rows["capacitor_current"]["limit"]), lab.CAPACITOR_RATING)

    def test_the_current_rating_is_that_of_the_datasheet_lab_at_the_case_temperature_of_the_chain(self):
        case = v(chain_lab.analyse()["temperatures"]["case"])
        rating = datasheet_lab.analyse(t_case=case)["current_rating"]["at_case_temperature"]
        self.assertEqual(v(rating["case_temperature"]), case)
        self.assertEqual(v(self.rows["device_current"]["limit"]), v(rating["continuous_current"]))

    def test_the_voltage_peak_is_that_of_the_gate_drive_labs(self):
        row = self.rows["voltage_peak"]
        self.assertEqual(v(row["value"]), dev.design_event("off").metrics["v_ds_peak"])
        self.assertEqual(v(row["value"]), sizing_lab.row(dev.R_G_OFF_EXT, dev.V_DC, dev.I_LOAD, 25.0, dev.L_LOOP)["v_peak"])
        self.assertEqual(v(row["limit"]), dead_time_lab.VOLTAGE_LIMIT_SHARE * dev.MOSFET.v_rated)
        # The sizing lab prints the peak with its unrounded resistance; the design uses the rounded one.
        sized = sizing_lab.analyse()["overshoot"]
        self.assertAlmostEqual(v(row["value"]), v(sized["turn_off_peak_voltage_sized"]), delta=0.1)
        self.assertEqual(v(row["limit"]), v(sized["design_limit_80_percent_of_blocking_voltage"]))
        self.assertAlmostEqual(v(row["margin"]), v(sized["margin_to_design_limit"]), delta=0.1)

    def test_the_gate_drive_rows_are_those_of_the_dead_time_lab(self):
        owner = dead_time_lab.analyse()
        timing, fault = owner["timing"], owner["short_circuit"]
        clamp = [case for case in owner["induced_gate_voltage"]
                 if v(case["off_resistance_external"]) == 0.0 and v(case["off_voltage"]) == dev.MOSFET.v_gs_off]
        self.assertEqual(len(clamp), 1)
        self.assertTrue(clamp[0]["stays_off"])
        row = self.rows["induced_gate"]
        self.assertEqual(v(row["value"]), v(clamp[0]["rise_above_off_level"]))
        self.assertAlmostEqual(v(row["margin"]), v(clamp[0]["margin_to_threshold"]), places=12)
        row = self.rows["dead_time"]
        self.assertEqual((v(row["value"]), v(row["limit"])), (v(timing["smallest_safe_dead_time"]), v(timing["chosen_dead_time"])))
        self.assertAlmostEqual(v(row["margin"]), v(timing["margin"]), places=18)
        row = self.rows["short_circuit"]
        self.assertEqual((v(row["value"]), v(row["limit"])), (v(fault["time_from_fault_to_off"]), v(fault["withstand_time"])))
        self.assertAlmostEqual(v(row["share_of_limit"]), v(fault["share_of_withstand_time"]), places=12)

    def test_the_loss_and_thermal_rows_are_those_of_the_loss_and_thermal_labs(self):
        budget = budget_lab.analyse()["budget"]
        row = self.rows["loss"]
        self.assertEqual(v(row["value"]), v(budget["total_loss"]))
        # The limit is the loss at which the efficiency is exactly the required one.
        self.assertAlmostEqual(v(budget["output_power"]) / (v(budget["output_power"]) + v(row["limit"])), lab.EFFICIENCY_MIN, places=12)
        electro = electro_lab.analyse()
        row = self.rows["junction_steady"]
        self.assertEqual(v(row["value"]), v(electro["loop"]["junction_temperature"]))
        self.assertAlmostEqual(v(row["margin"]), v(electro["limits"]["margin_to_design_limit"]), places=9)
        self.assertEqual(v(row["limit"]), lc.T_J_DESIGN)
        self.assertEqual(v(row["counted_from"]), lc.T_AMBIENT)
        transient = transient_lab.analyse()
        row = self.rows["junction_overload"]
        self.assertEqual(v(row["value"]), v(transient["overload"]["peak_at_end"]))
        self.assertEqual((v(transient["inputs"]["overload_share"]), v(transient["inputs"]["overload_time"])), (1.25, 10.0))

    # ---- the review's own arithmetic, written out again
    def test_margins_and_shares(self):
        for row in self.r["review"]["rows"]:
            limit, value, zero = v(row["limit"]), v(row["value"]), v(row["counted_from"])
            self.assertAlmostEqual(v(row["margin"]), limit - value, places=12)
            self.assertAlmostEqual(v(row["margin_share"]), (limit - value) / (limit - zero), places=12)
            self.assertAlmostEqual(v(row["share_of_limit"]), (value - zero) / (limit - zero), places=12)
            self.assertEqual(row["verdict"], "meets" if value <= limit else "does not meet")
            self.assertEqual(zero, lc.T_AMBIENT if row["limit"]["unit"] == "degC" else 0.0)
            self.assertIn(row["evidence"], ("analytical", "simulated"))
        shares = [v(row["margin_share"]) for row in self.r["review"]["rows"]]
        self.assertEqual(shares, sorted(shares))

    def test_every_row_belongs_to_one_word_of_the_application(self):
        words = self.r["application"]["rows_of_each_word"]
        self.assertEqual(sorted(key for keys in words.values() for key in keys), sorted(self.rows))
        self.assertEqual(words["compact"], [])
        self.assertEqual(words["efficient"], ["loss"])

    def test_efficiency_condition(self):
        e = self.r["efficiency_condition"]
        curve = budget_lab.analyse()["curve"]
        self.assertEqual([(v(p["load_share"]), v(p["efficiency"])) for p in e["curve"]], [(v(p["load_share"]), v(p["efficiency"])) for p in curve])
        self.assertTrue(e["holds_at_rated_power"])
        self.assertFalse(e["holds_at_the_lowest_load"])
        # The finer curve is the same model at more loads, and passes through the points of the loss-budget lab.
        fine = {round(v(p["load_share"]), 3): v(p["efficiency"]) for p in e["curve_fine"]}
        self.assertEqual((min(fine), max(fine)), (0.05, 1.2))
        for p in curve:
            self.assertAlmostEqual(fine[round(v(p["load_share"]), 3)], v(p["efficiency"]), places=12)
        load = v(e["holds_from_load_share"])
        self.assertAlmostEqual(budget_lab.budget(load, 150.0, lc.F_SW, 1)["efficiency"], lab.EFFICIENCY_MIN, places=9)
        # A requirement that holds everywhere, and one that holds nowhere, have no crossing.
        self.assertIsNone(lab.efficiency_condition(0.95)["holds_from_load_share"])
        self.assertIsNone(lab.efficiency_condition(0.995)["holds_from_load_share"])

    # ---- ambient, corner, sensitivity
    def test_ambient_study(self):
        steps = self.r["ambient"]
        self.assertEqual([v(s["ambient"]) for s in steps], [25.0, 40.0, 55.0, 70.0])
        junctions = [v(s["junction"]) for s in steps]
        self.assertEqual(junctions, sorted(junctions))
        for s in steps:
            t = v(s["ambient"])
            self.assertAlmostEqual(v(s["junction"]), electro_lab.solve(1.0, lc.R_SA, t, lc.MOSFET)["t_j"], places=12)
            self.assertAlmostEqual(v(s["junction_margin"]), lc.T_J_DESIGN - v(s["junction"]), places=12)
            # The overload row moves with the ambient exactly as the transient lab's network does.
            profile = lc.loss_profile(lc.peak_current(1.0), transient_lab.T_LOSS, transient_lab.WINDOWS)
            moved = transient_lab.junction_over_period(profile, lc.OP.f_out, t_ambient=t)["mean"] - transient_lab.junction_over_period(profile, lc.OP.f_out)["mean"]
            self.assertAlmostEqual(v(s["junction_overload"]) - v(self.rows["junction_overload"]["value"]), moved, places=9)
            # Rows that do not depend on the ambient keep their share.
            for key in ("voltage_peak", "modulation_index", "loss", "dead_time"):
                self.assertEqual(v(s["share_of_limit"][key]), v(self.rows[key]["share_of_limit"]))
        by_ambient = {v(s["ambient"]): s for s in steps}
        self.assertEqual(by_ambient[25.0]["tightest"], "voltage_peak")
        self.assertEqual(by_ambient[40.0]["tightest"], self.r["review"]["tightest"])
        self.assertEqual(by_ambient[55.0]["tightest"], "junction_overload")
        self.assertEqual(by_ambient[55.0]["rows_that_do_not_meet"], [])
        self.assertEqual(sorted(by_ambient[70.0]["rows_that_do_not_meet"]), ["junction_overload", "junction_steady"])

    def test_corner(self):
        c = self.r["corner"]
        rows = {row["id"]: row for row in c["rows"]}
        self.assertEqual((v(c["dc_link_high"]), v(c["dc_link_low"]), v(c["ambient"]), v(c["on_resistance_over_typical"])), (840.0, 760.0, 55.0, 1.3))
        self.assertEqual(v(c["on_resistance_over_typical"]), v(datasheet_lab.analyse()["inputs"]["maximum_over_typical_on_resistance"]))
        self.assertEqual(v(rows["voltage_peak"]["corner"]["value"]), sizing_lab.row(dev.R_G_OFF_EXT, 840.0, dev.I_LOAD, 25.0, dev.L_LOOP)["v_peak"])
        self.assertEqual(v(rows["modulation_index"]["corner"]["value"]), core.OperatingPoint(v_dc=760.0).modulation_index)
        import dataclasses
        worst = dataclasses.replace(lc.MOSFET, r_on_25=1.3 * lc.MOSFET.r_on_25)
        self.assertEqual(v(rows["junction_steady"]["corner"]["value"]), electro_lab.solve(1.0, lc.R_SA, 55.0, worst)["t_j"])
        for key, row in rows.items():
            self.assertEqual(row["nominal"]["value"], self.rows[key]["value"])
            self.assertLess(v(row["corner"]["margin_share"]), v(row["nominal"]["margin_share"]))
        self.assertEqual([rows[k]["corner"]["verdict"] for k in ("voltage_peak", "modulation_index", "junction_steady")],
                         ["meets", "meets", "does not meet"])

    def test_corner_trends_and_limiting_cases(self):
        # No tolerance and the nominal ambient: only the on-resistance moves, and only the junction row.
        none = {row["id"]: row for row in lab.analyse(t_ambient_max=lc.T_AMBIENT, dc_link_tolerance=0.0)["corner"]["rows"]}
        self.assertEqual(none["voltage_peak"]["corner"]["value"], none["voltage_peak"]["nominal"]["value"])
        self.assertEqual(none["modulation_index"]["corner"]["value"], none["modulation_index"]["nominal"]["value"])
        self.assertGreater(v(none["junction_steady"]["corner"]["value"]), v(none["junction_steady"]["nominal"]["value"]))
        wide = {row["id"]: row for row in lab.analyse(t_ambient_max=70.0, dc_link_tolerance=0.1)["corner"]["rows"]}
        default = {row["id"]: row for row in self.r["corner"]["rows"]}
        for key in wide:
            self.assertLess(v(wide[key]["corner"]["margin"]), v(default[key]["corner"]["margin"]))

    def test_sensitivity(self):
        s = self.r["sensitivity"]
        self.assertEqual(s["row"], self.r["review"]["tightest"])
        self.assertAlmostEqual(v(s["nominal_margin"]), v(self.rows["voltage_peak"]["margin"]), places=12)
        self.assertEqual([item["id"] for item in s["inputs"]][0], "dc_link_voltage")
        spans = [v(item["span"]) for item in s["inputs"]]
        self.assertEqual(spans, sorted(spans, reverse=True))
        items = {item["id"]: item for item in s["inputs"]}
        limit = v(s["limit"])
        peak = lambda **kw: dev.simulate("off", dev.MOSFET, kw.get("v_dc", dev.V_DC), kw.get("current", dev.I_LOAD), kw.get("r", dev.R_G_OFF_EXT), 25.0,
                                         kw.get("l", dev.L_LOOP)).metrics["v_ds_peak"]
        self.assertAlmostEqual(v(items["dc_link_voltage"]["margin_at_plus"]), limit - peak(v_dc=880.0), places=9)
        self.assertAlmostEqual(v(items["loop_inductance"]["margin_at_minus"]), limit - peak(l=18e-9), places=9)
        self.assertAlmostEqual(v(items["load_current"]["margin_at_plus"]), limit - peak(current=1.1 * dev.I_LOAD), places=9)
        self.assertAlmostEqual(v(items["gate_resistance"]["margin_at_minus"]), limit - peak(r=0.9 * dev.R_G_OFF_EXT), places=9)
        # More voltage, more loop inductance and more current cost margin; more gate resistance gains some.
        for key in ("dc_link_voltage", "loop_inductance", "load_current"):
            self.assertLess(v(items[key]["margin_at_plus"]), v(s["nominal_margin"]))
        self.assertGreater(v(items["gate_resistance"]["margin_at_plus"]), v(s["nominal_margin"]))
        self.assertAlmostEqual(v(s["loop_inductance_doubled"]["margin"]), limit - peak(l=40e-9), places=9)
        # A larger step widens every span.
        larger = {item["id"]: item for item in lab.sensitivity(0.2)["inputs"]}
        for key, item in items.items():
            self.assertGreater(v(larger[key]["span"]), v(item["span"]))

    def test_requirements_move_their_rows(self):
        strict = lab.by_id(lab.analyse(efficiency_min=0.99)["review"]["rows"])
        self.assertLess(v(strict["loss"]["margin"]), v(self.rows["loss"]["margin"]))
        self.assertEqual(v(strict["loss"]["value"]), v(self.rows["loss"]["value"]))
        failing = lab.analyse(efficiency_min=0.992)["review"]
        self.assertFalse(failing["all_rows_meet"])
        self.assertEqual(failing["rows_that_do_not_meet"], ["loss"])
        self.assertEqual(failing["tightest"], "loss")
        small = lab.analyse(capacitor_rating=9.0)["review"]
        self.assertEqual(small["rows_that_do_not_meet"], ["capacitor_current"])
        large = lab.by_id(lab.analyse(capacitor_rating=20.0)["review"]["rows"])
        self.assertGreater(v(large["capacitor_current"]["margin_share"]), v(self.rows["capacitor_current"]["margin_share"]))

    def test_findings_and_what_was_not_reviewed(self):
        findings = self.r["findings"]
        self.assertEqual(len(findings), 3)
        for finding in findings:
            self.assertEqual(list(finding), ["requirement", "evidence", "gap", "action", "owner"])
            self.assertIn("Measured: none", finding["evidence"])
        self.assertIn("153.5 degC", findings[1]["gap"])
        self.assertIn("does not meet", findings[1]["gap"])
        topics = " ".join(item["topic"] for item in self.r["not_reviewed"])
        for word in ("EMC", "insulation", "lifetime", "grid-side control", "mechanics"):
            self.assertIn(word, topics)

    # ---- invalid inputs
    def test_invalid_inputs(self):
        for kwargs in ({"t_ambient_max": 30.0}, {"t_ambient_max": 150.0}, {"t_ambient_max": float("nan")}, {"dc_link_tolerance": -0.01},
                       {"dc_link_tolerance": 0.3}, {"efficiency_min": 98.8}, {"efficiency_min": 0.5}, {"efficiency_min": 1.0},
                       {"capacitor_rating": 0.0}, {"capacitor_rating": float("inf")}, {"step": 0.0}, {"step": 0.5}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)

    def test_an_ambient_without_operating_point_is_refused(self):
        with self.assertRaises(ValueError):
            lab.junction_steady(140.0, 3.0)

    # ---- command line
    def test_cli(self):
        done = run_cli()
        self.assertEqual(done.returncode, 0, done.stderr)
        data = json.loads(done.stdout)
        self.assertEqual(data["model"], "design-review-v1")
        self.assertEqual(data["review"]["tightest"], "voltage_peak")
        self.assertAlmostEqual(v(lab.by_id(data["review"]["rows"])["junction_steady"]["value"]), v(self.rows["junction_steady"]["value"]), places=9)
        hot = run_cli("--t-ambient-max", "70")
        self.assertEqual(hot.returncode, 0, hot.stderr)
        self.assertEqual(v(json.loads(hot.stdout)["corner"]["ambient"]), 70.0)

    def test_cli_failure(self):
        done = run_cli("--efficiency-min", "98.8")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("error: "))
        self.assertEqual(done.stdout, "")


if __name__ == "__main__":
    unittest.main()
