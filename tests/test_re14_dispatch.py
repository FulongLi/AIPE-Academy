"""The picture-first lesson on dispatch: every number taught is computed by its lab from the course plant, its
synthetic day and its made-up tariff, the best schedule keeps every constraint and is never dearer than the rule,
and the inherited checks keep the editions in step, the figures current and the interactive figure in its contract."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/renewable-energy"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import re_dispatch as lab  # noqa: E402
import re_hybrid_plant as hybrid  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import re14_dispatch  # noqa: E402

SLUG = "rule-based-and-optimal-dispatch"


class Dispatch(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/renewable-energy/grid-integration-and-systems", "re.energy-management"
    FIGURES, LEAST_DELIMITERS, INTERACTIVE = re14_dispatch, 10, ("re14-capacity",)
    GIVEN: list[str] = []

    def quoted(self):
        d = lab.analyse()
        tariff, forecast = d["tariff"], d["forecast"]
        return [
            f(v(tariff["peak"]), 2), f(v(tariff["off_peak"]), 2), f(v(tariff["export"]), 2), f(v(tariff["peak_from"]), 0, "h"), f(v(tariff["peak_to"]), 0, "h"),
            f(d["problem"]["decisions"], 0), f(d["problem"]["levels_of_state_of_charge"], 0),
            f(v(d["without_battery"]["cost"]), 2), f(v(d["rule"]["cost"]), 2), f(v(d["best"]["cost"]), 2), f(v(d["savings"]["best_over_the_rule"]), 2),
            f(v(d["best"]["discharged_in_the_peak_hours"]) / 1e3, 1, "kWh"), f(v(d["rule"]["discharged_in_the_peak_hours"]) / 1e3, 1, "kWh"),
            f(v(d["best"]["charged_from_the_network"]) / 1e3, 1, "kWh"),
            f(v(forecast["plan_for_the_clear_day"]), 2), f(v(forecast["plan_for_the_day_with_the_cloud"]), 2), f(v(forecast["rule"]), 2),
            f(v(forecast["cost_of_the_wrong_forecast"]), 2),
            f(lab.PRICES[-1], 2), f(lab.PRICES[1], 2), f(v(d["against_peak_price"][0]["best_saves_over_the_rule"]), 2), f(v(d["against_peak_price"][-1]["best_saves_over_the_rule"]), 2),
        ]

    def test_the_tariff_and_the_rule_are_those_of_the_design(self):
        d = lab.analyse()
        self.assertTrue(no_nan(d))
        tariff = d["tariff"]
        # The plan quotes the tariff.
        self.assertEqual([v(tariff[k]) for k in ("peak", "off_peak", "export", "peak_from", "peak_to")], [0.30, 0.15, 0.05, 17.0, 21.0])
        self.assertEqual((v(tariff["peak"]), v(tariff["off_peak"]), v(tariff["export"])), tuple(plant.TARIFF[k] for k in ("peak", "off_peak", "export")))
        # The rule is the day of the hybrid-plant lesson, costed.
        e = hybrid.the_day(True)["energy"]
        self.assertAlmostEqual(v(d["rule"]["cost"]), e["cost"], places=9)
        self.assertAlmostEqual(v(d["rule"]["import"]), e["import"], places=6)
        self.assertAlmostEqual(v(d["without_battery"]["cost"]), hybrid.the_day(False)["energy"]["cost"], places=9)
        self.assertAlmostEqual(v(d["rule"]["charged_from_the_network"]), 0.0, places=6)

    def test_the_best_schedule_keeps_every_constraint(self):
        for peak in (0.15, 0.30, 0.60):
            levels = lab.best(peak)
            self.assertEqual(len(levels), 96)
            self.assertEqual(levels[-1], lab.HOME)
            self.assertTrue(all(0 <= level < lab.LEVELS for level in levels))
            run, level = lab.carry_out(levels, peak), lab.HOME
            for row, nxt, (hour, pv, wind, load) in zip(run["rows"], levels, lab.the_day()):
                amps = abs(nxt - level) * lab.GRID * hybrid.CAPACITY / 900.0
                self.assertLessEqual(amps, hybrid.PACK["current"] / (1.0 if nxt < level else plant.COULOMBIC_EFFICIENCY) + 1e-9)
                self.assertLessEqual(abs(load - (row["import"] - row["export"])), plant.INVERTER.power + 1e-6)
                level = nxt
            self.assertAlmostEqual(run["end"], hybrid.START)
            self.assertGreaterEqual(min(row["soc"] for row in run["rows"]), plant.SOC_WINDOW[0] - 1e-9)
            self.assertLessEqual(max(row["soc"] for row in run["rows"]), plant.SOC_WINDOW[1] + 1e-9)

    def test_the_best_schedule_is_the_best(self):
        d = lab.analyse()
        costs = [v(d[k]["cost"]) for k in ("without_battery", "rule", "best")]
        self.assertEqual(costs, sorted(costs, reverse=True))
        # The figure says: the rule saves a quarter of the cost, the search a sixth of what is left.
        self.assertAlmostEqual(v(d["savings"]["rule_over_no_battery"]) / costs[0], 0.25, delta=0.01)
        self.assertAlmostEqual(v(d["savings"]["share_of_the_cost_of_the_rule"]), 1.0 / 6.0, delta=0.01)
        # No neighbouring schedule is cheaper: move one level at one quarter, where the limits allow it.
        peak, levels = 0.30, list(lab.best(0.30))
        base = lab.carry_out(tuple(levels), peak)["cost"]
        for k in range(0, 95, 5):
            for shift in (-1, 1):
                trial = levels[:]
                trial[k] += shift
                if not 0 <= trial[k] < lab.LEVELS:
                    continue
                try:
                    cost = lab.carry_out(tuple(trial), peak)["cost"]
                except (ValueError, TypeError):
                    continue
                self.assertGreaterEqual(cost, base - 1e-5, msg=(k, shift))

    def test_against_the_peak_price(self):
        rows = lab.analyse()["against_peak_price"]
        self.assertEqual([v(r["peak_price"]) for r in rows], list(lab.PRICES))
        saves = [v(r["best_saves_over_the_rule"]) for r in rows]
        self.assertEqual(saves, sorted(saves))
        self.assertTrue(all(x >= 0.0 for x in saves))
        # "Predict first": with one price all day the best schedule does not charge from the network.
        self.assertEqual(v(rows[0]["best_charges_from_the_network"]), 0.0)
        self.assertGreater(v(rows[3]["best_charges_from_the_network"]), 0.0)
        # The dearer the peak, the more is discharged in it, until the window is used up.
        peak_use = [v(r["best_discharges_in_the_peak_hours"]) for r in rows]
        self.assertEqual(peak_use, sorted(peak_use))

    def test_the_forecast(self):
        fc = lab.analyse()["forecast"]
        self.assertAlmostEqual(v(fc["cost_of_the_wrong_forecast"]), v(fc["plan_for_the_clear_day"]) - v(fc["plan_for_the_day_with_the_cloud"]))
        self.assertGreater(v(fc["cost_of_the_wrong_forecast"]), 0.0)
        # "Even a plan built on the wrong day beats the rule here", and the rule still ends the day where it began.
        self.assertLess(v(fc["plan_for_the_clear_day"]), v(fc["rule"]))
        self.assertAlmostEqual(v(fc["rule_ends_at"]), plant.SOC_START, places=3)
        self.assertGreater(v(fc["plan_for_the_day_with_the_cloud"]), v(fc["best_on_the_clear_day"]))

    def test_a_move_between_levels(self):
        self.assertEqual(lab.move(40, 40), 0.0)
        down, up = lab.move(40, 35), lab.move(35, 40)
        self.assertGreater(down, 0.0)
        self.assertLess(up, 0.0)
        self.assertGreater(-up, down)                      # the way up takes more than the way down gives back
        self.assertIsNone(lab.move(40, 20))                # more than the current limit allows in a quarter
        self.assertIsNone(lab.exchange(0.0, 0.0, 0.0, 12000.0))

    def test_statements_of_the_lesson(self):
        text, zh = self.text(), self.text(language="zh-CN")
        for phrase in ("The tariff is made up, in no currency", "Every value is assumed", "not a measurement", "That is not a law"):
            self.assertIn(phrase, text)
        for phrase in ("电价是虚构的，不对应任何货币", "所有数值均为假设", "不是测量值"):
            self.assertIn(phrase, zh)

    def test_refusals_and_command_line(self):
        for kwargs in ({"peak_price": 0.10}, {"peak_price": 0.65}, {"peak_price": 0.31}, {"peak_price": float("nan")}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/renewable-energy/re_dispatch.py", ["--peak-price", "1.0"])
        self.assertAlmostEqual(result["best"]["cost"]["value"], 6.53, places=2)

    def test_against_the_capacity(self):
        d = lab.analyse()
        rows = d["against_capacity"]
        self.assertEqual([v(r["size"]) for r in rows], list(lab.SIZES))
        self.assertEqual(len(rows), 7)                       # the plan: seven steps from none to about twice the design's
        self.assertEqual((v(rows[0]["usable_capacity"]), v(rows[3]["usable_capacity"]), v(rows[-1]["usable_capacity"])),
                         (0.0, hybrid.PACK["usable_energy"], 2.0 * hybrid.PACK["usable_energy"]))
        # With no battery there is nothing to schedule; the design's row is the lesson's day; the best never costs more than the rule.
        self.assertEqual((v(rows[0]["rule"]), v(rows[0]["best"])), (v(d["without_battery"]["cost"]),) * 2)
        self.assertAlmostEqual(v(rows[3]["rule"]), v(d["rule"]["cost"]), places=9)
        self.assertAlmostEqual(v(rows[3]["best"]), v(d["best"]["cost"]), places=9)
        for row in rows:
            self.assertGreaterEqual(v(row["best_saves_over_the_rule"]), 0.0)
        best = [v(r["best"]) for r in rows]
        self.assertEqual(best, sorted(best, reverse=True))  # a larger battery never makes the best schedule dearer
        for size in lab.SIZES[1:]:                           # every schedule ends where it began and stays in its window
            runs = lab.at_size(size)
            self.assertAlmostEqual(runs["best"]["end"], hybrid.START)
            self.assertAlmostEqual(runs["rule"]["end"], hybrid.START, places=3)

    def test_capacity_frames_show_what_the_lab_computes(self):
        rows, values = [], []
        for row in lab.analyse()["against_capacity"]:
            wanted = [f(v(row["rule"]), 2), f(v(row["best"]), 2), f(v(row["best_saves_over_the_rule"]), 2)]
            values.append(f(v(row["usable_capacity"]) / 1e3, 1, "kWh"))
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted + [values[-1]]})
        self.frames_show("re14-capacity", values, rows)


if __name__ == "__main__":
    unittest.main()
