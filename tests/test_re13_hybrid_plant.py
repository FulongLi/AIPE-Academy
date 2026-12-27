"""The picture-first lesson on the hybrid plant: every number taught is computed by its lab from the course plant and
its synthetic day, the energies of the day close on the DC bus and on the AC side, and the inherited checks keep the
editions in step, the figures current and the interactive figure in its contract."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/renewable-energy"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import re_hybrid_plant as lab  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import re13_hybrid_plant  # noqa: E402

SLUG = "pv-storage-hybrid-system"


class HybridPlant(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/renewable-energy/grid-integration-and-systems", "re.hybrid-systems"
    FIGURES, LEAST_DELIMITERS, INTERACTIVE = re13_hybrid_plant, 6, ("re13-day",)
    GIVEN: list[str] = []

    def quoted(self):
        d = lab.analyse()
        day, bare, noon, limits = d["day"], d["without_battery"], d["at_the_hour"], d["limits"]
        kwh = lambda x: f(v(x) / 1e3, 1, "kWh")      # noqa: E731
        return [
            kwh(day["array"]), kwh(day["turbine"]), kwh(day["load"]), kwh(bare["import"]), kwh(bare["export"]), f(100 * v(bare["self_sufficiency"]), 1, "%"),
            f(100 * v(day["state_of_charge_at_midnight"]), 0, "%"), kwh(day["import"]), kwh(day["export"]),
            f(100 * v(day["self_sufficiency"]), 1, "%"), f(100 * v(day["self_consumption"]), 1, "%"),
            kwh(d["load_is_covered_by"]["battery"]), kwh(day["lost_in_the_battery_path"]),
            f(v(noon["array"]) / 1e3, 2, "kW"), f(v(noon["turbine"]) / 1e3, 2, "kW"), f(v(noon["load"]) / 1e3, 2, "kW"), f(-v(noon["battery"]) / 1e3, 2, "kW"),
            f(v(limits["battery_full"]["hours"]), 1, "h"), f(v(limits["battery_at_its_floor"]["first_after_noon"]), 0, "h"),
            f(v(limits["inverter_rating"]["largest_power"]) / 1e3, 2, "kW"), f(v(limits["inverter_rating"]["rating"]) / 1e3, 0, "kW"),
        ]

    def test_the_day_is_that_of_the_design(self):
        d = lab.analyse()
        self.assertTrue(no_nan({k: x for k, x in d.items() if k != "limits"}))
        day, energy = d["day"], plant.day()["energy"]
        self.assertAlmostEqual(v(day["array"]), energy["pv_power"])
        self.assertAlmostEqual(v(day["turbine"]), energy["wind_power"])
        self.assertAlmostEqual(v(day["load"]), energy["load"])
        # The plan quotes these, and the battery at half charge at midnight and again at the end.
        self.assertEqual([f(v(day[k]) / 1e3, 1) for k in ("array", "turbine", "load")], ["53.1", "24.1", "101.2"])
        self.assertEqual(v(day["state_of_charge_at_midnight"]), plant.SOC_START)
        self.assertAlmostEqual(v(day["state_of_charge_at_the_end"]), plant.SOC_START, places=3)
        self.assertGreaterEqual(v(day["lowest_state_of_charge"]), plant.SOC_WINDOW[0] - 1e-9)
        self.assertLessEqual(v(day["highest_state_of_charge"]), plant.SOC_WINDOW[1] + 1e-9)

    def test_the_energies_close(self):
        for battery in (True, False):
            run = lab.the_day(battery)
            e = run["energy"]
            # AC side: inverter + import = load + export, quarter by quarter.
            for row in run["run"]["rows"]:
                self.assertAlmostEqual(row["inverter_ac"] + row["import"], row["load"] + row["export"], places=6)
                self.assertAlmostEqual(row["pv"] + row["wind"] + row["battery"] - row["curtailed"], row["inverter_dc"], places=6)
                self.assertFalse(row["import"] > 0.0 and row["export"] > 0.0)
            # The day: generation less what the battery kept and what the inverter lost is the load plus the net export.
            self.assertAlmostEqual(e["pv"] + e["wind"] + e["discharged"] - e["charged"] - e["inverter_loss"], e["load"] + e["export"] - e["import"], delta=1e-6 * e["load"])
        e = lab.the_day(True)["energy"]
        # What the battery took and did not give back is its losses: the state of charge ends where it began.
        self.assertAlmostEqual(e["charged"] - e["discharged"], e["battery_loss"], delta=0.03 * e["charged"])
        self.assertGreater(e["charged"], e["discharged"])

    def test_the_battery_and_the_shares(self):
        d = lab.analyse()
        day, bare, covered = d["day"], d["without_battery"], d["load_is_covered_by"]
        self.assertAlmostEqual(sum(v(x) for x in covered.values()), v(day["load"]), delta=1e-6 * v(day["load"]))
        self.assertAlmostEqual(v(day["self_sufficiency"]), 1.0 - v(day["import"]) / v(day["load"]))
        self.assertAlmostEqual(v(day["self_consumption"]), 1.0 - v(day["export"]) / plant.INVERTER_EFFICIENCY / (v(day["array"]) + v(day["turbine"])))
        self.assertGreater(v(day["self_sufficiency"]), v(bare["self_sufficiency"]))
        self.assertGreater(v(day["self_consumption"]), v(bare["self_consumption"]))
        # Without the battery the import and the export are the two sides of the net power.
        rows = plant.day()
        net = [plant.INVERTER_EFFICIENCY * (pv + wind) - load for pv, wind, load in zip(rows["pv_power"], rows["wind_power"], rows["load"])]
        self.assertAlmostEqual(v(bare["import"]), -sum(x for x in net if x < 0.0) * plant.DAY_STEP, delta=1e-6 * v(bare["import"]))
        self.assertAlmostEqual(v(bare["export"]), sum(x for x in net if x > 0.0) * plant.DAY_STEP, delta=1e-6 * v(bare["export"]))
        # The battery saves less import than it takes from the export: the difference is lost on the way and in the inverter.
        adds = d["battery_adds"]
        self.assertGreater(v(adds["export_given_up"]), v(adds["import_saved"]))

    def test_where_the_limits_bind(self):
        d = lab.analyse()
        limits = d["limits"]
        self.assertGreater(v(limits["battery_full"]["hours"]), 0.0)
        self.assertEqual(v(limits["battery_current"]["hours"]), 0.0)
        self.assertEqual(v(limits["inverter_rating"]["hours"]), 0.0)
        self.assertLess(v(limits["inverter_rating"]["largest_power"]), plant.INVERTER.power)
        # "Predict first" and question 5: at the evening peak the battery rests at the charge of midnight.
        evening = lab.analyse(hour=19.0)["at_the_hour"]
        self.assertEqual(evening["battery_does"], "rests")
        self.assertAlmostEqual(v(evening["state_of_charge"]), plant.SOC_START, places=3)
        self.assertGreater(v(evening["import"]), 7.0e3)
        # While the battery is full the surplus is exported; while it is at its floor the deficit is imported.
        for row in lab.the_day()["run"]["rows"]:
            if "ceiling" in row["held"] and row["battery"] == 0.0:
                self.assertGreater(row["export"], 0.0)
            if "floor" in row["held"] and row["battery"] == 0.0:
                self.assertGreater(row["import"], 0.0)

    def test_the_battery_quarter(self):
        # A quarter of an hour at rest changes nothing; a discharge lowers the state of charge and delivers less than left the cells.
        self.assertEqual(lab.battery_quarter(0.5, 0.0, 0.1)["soc"], 0.5)
        out = lab.battery_quarter(0.5, 4000.0, 0.1)
        self.assertAlmostEqual(out["power"], 4000.0, delta=1.0)
        self.assertLess(out["soc"], 0.5)
        back = lab.battery_quarter(0.5, -4000.0, 0.1)
        self.assertAlmostEqual(back["power"], -4000.0, delta=1.0)
        self.assertLess(back["soc"] - 0.5, 0.5 - out["soc"])
        # The window and the current limit hold.
        self.assertEqual(lab.battery_quarter(0.1, 4000.0, 0.1)["power"], 0.0)
        self.assertEqual(lab.battery_quarter(0.9, -4000.0, 0.1)["power"], 0.0)
        self.assertIn("current", lab.battery_quarter(0.5, 20000.0, 0.1)["held"])

    def test_statements_of_the_lesson(self):
        text, zh = self.text(), self.text(language="zh-CN")
        for phrase in ("Every value is assumed", "not a measurement", "The day must be able to repeat"):
            self.assertIn(phrase, text)
        for phrase in ("所有数值均为假设", "不是测量值"):
            self.assertIn(phrase, zh)

    def test_refusals_and_command_line(self):
        for kwargs in ({"hour": -1.0}, {"hour": 24.0}, {"hour": 12.1}, {"hour": float("nan")}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/renewable-energy/re_hybrid_plant.py", ["--hour", "25"])
        self.assertAlmostEqual(result["day"]["load"]["value"] / 1e3, 101.2, places=1)

    def test_day_frames_show_what_the_lab_computes(self):
        rows = []
        for row in lab.analyse()["at_the_steps"]:
            power = abs(v(row["battery"])) / 1e3
            battery = {"discharges": (f"discharging {power:.2f} kW", f"放电 {power:.2f} kW"), "charges": (f"charging {power:.2f} kW", f"充电 {power:.2f} kW"),
                       "rests": ("at rest", "静置")}[row["battery_does"]]
            if v(row["import"]) > 0.5:
                grid = (f"import {v(row['import']) / 1e3:.2f} kW", f"购电 {v(row['import']) / 1e3:.2f} kW")
            elif v(row["export"]) > 0.5:
                grid = (f"export {v(row['export']) / 1e3:.2f} kW", f"上网 {v(row['export']) / 1e3:.2f} kW")
            else:
                grid = ("no exchange", "无交换")
            soc = f(100 * v(row["state_of_charge"]), 0, "%")
            rows.append({"readouts": {"en": [battery[0], grid[0], soc], "zh-CN": [battery[1], grid[1], soc]},
                         "drawn": [f(v(row[k]) / 1e3, 2, "kW") for k in ("array", "turbine", "load")] + [soc]})
        self.frames_show("re13-day", [f"{h:g} h" for h in lab.HOURS], rows)


if __name__ == "__main__":
    unittest.main()
