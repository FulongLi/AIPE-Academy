"""The picture-first lesson on storage: every number taught is computed by its lab from the battery and the synthetic
day of the course plant, the discharge and the round trip keep their energy balance, and the inherited checks keep
the editions in step, the figures current and the interactive figure in its contract."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/renewable-energy"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import re_storage_sizing as lab  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import re06_storage_sizing  # noqa: E402

SLUG = "storage-technologies-and-sizing"


class StorageSizing(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/renewable-energy/energy-storage", "re.storage"
    FIGURES, LEAST_DELIMITERS, INTERACTIVE = re06_storage_sizing, 6, ("re06-duration",)
    GIVEN: list[str] = []

    def quoted(self):
        d = lab.analyse()
        store, duty, trip, own = d["store"], d["duty"], d["round_trip"], d["map_of_power_against_duration"]["of_the_plant"]
        full, low = d["against_power"][-1], d["against_power"][0]
        links = {r["link"]: v(r["efficiency"]) for r in trip["links"]}
        return [
            f(store["cells"], 0), f(v(store["nominal_voltage"]), 1, "V"), f(plant.CELL_CAPACITY, 0, "Ah"), f(v(store["nominal_energy"]) / 1e3, 1, "kWh"),
            f(100 * v(store["window"][0]), 0, "%"), f(100 * v(store["window"][1]), 0, "%"), f(v(store["usable_energy"]) / 1e3, 1, "kWh"),
            f(v(store["current"]), 0, "A"), f(v(store["power"]) / 1e3, 1, "kW"), f(v(store["duration_at_full_power"]), 1, "h"),
            f(v(full["power"]) / 1e3, 0, "kW"), f(v(full["duration"]), 2, "h"), f(100 * v(full["share_taken_by_the_resistance"]), 1, "%"),
            f(v(low["duration"]), 1, "h"), f(100 * v(low["share_taken_by_the_resistance"]), 1, "%"),
            f(100 * v(trip["efficiency"]), 1, "%"), f(100 * v(d["round_trip_against_power"][0]["efficiency"]), 1, "%"),
            f(100 * links["converter, charging"], 1, "%"), f(100 * links["resistance, charging"], 1, "%"),
            f(100 * links["resistance, discharging"], 1, "%"), f(100 * links["charge not returned"], 1, "%"),
            f(v(duty["surplus"]["energy"]) / 1e3, 1, "kWh"), f(v(duty["surplus"]["peak_power"]) / 1e3, 2, "kW"),
            f(v(duty["deficit"]["of_which_in_the_evening"]) / 1e3, 1, "kWh"), f(v(duty["deficit"]["peak_power"]) / 1e3, 2, "kW"),
            f(v(duty["store_for_all_the_surplus"]["nominal_energy"]) / 1e3, 1, "kWh"),
            f(100 * v(duty["battery_of_the_plant"]["share_of_the_surplus_it_can_hold"]), 0, "%"),
            f(v(own["dc_link"]["energy"]), 0, "J"), f(1e3 * v(own["dc_link"]["duration"]), 0, "ms"),
        ]

    def test_the_store_is_that_of_the_design(self):
        d = lab.analyse()
        self.assertTrue(no_nan(d))
        store, design = d["store"], plant.design()["battery"]
        self.assertEqual(store["cells"], plant.CELLS)
        self.assertAlmostEqual(v(store["nominal_energy"]), v(design["energy"]))
        self.assertAlmostEqual(v(store["usable_energy"]), v(design["usable_energy"]))
        self.assertAlmostEqual(v(store["duration_at_full_power"]), v(store["usable_energy"]) / v(store["power"]))
        # The plan quotes these.
        self.assertEqual([f(v(store["nominal_energy"]) / 1e3, 1), f(v(store["usable_energy"]) / 1e3, 1), f(v(store["power"]) / 1e3, 1),
                          f(v(store["duration_at_full_power"]), 1)], ["20.5", "16.4", "10.2", "1.6"])

    def test_the_discharge_keeps_its_energy_balance(self):
        d = lab.analyse()
        rows = d["against_power"]
        self.assertEqual([v(r["power"]) for r in rows], list(lab.POWERS))
        for row in rows:
            parts = v(row["energy_delivered_to_the_dc_bus"]) + v(row["taken_by_the_resistance"]) + v(row["taken_by_the_converter"])
            self.assertAlmostEqual(parts, v(row["energy_out_of_the_cells"]), delta=1e-6 * parts)
            if not row["current_held_at_its_limit"]:
                self.assertAlmostEqual(v(row["energy_delivered_to_the_dc_bus"]), v(row["power"]) * v(row["duration"]), delta=1e-9 * parts)
            else:                                    # at its current limit the pack delivers less than was asked for
                self.assertLess(v(row["energy_delivered_to_the_dc_bus"]), v(row["power"]) * v(row["duration"]))
            self.assertAlmostEqual(v(row["share_taken_by_the_resistance"]), v(row["taken_by_the_resistance"]) / v(row["energy_out_of_the_cells"]))
        # More power: shorter, and a larger share to the resistance. "Predict first": half the power lasts more than twice as long.
        self.assertEqual([v(r["duration"]) for r in rows], sorted((v(r["duration"]) for r in rows), reverse=True))
        shares = [v(r["share_taken_by_the_resistance"]) for r in rows]
        self.assertEqual(shares, sorted(shares))
        self.assertGreater(v(rows[4]["duration"]), 2.0 * v(rows[9]["duration"]))
        self.assertEqual(d["discharge"]["trace"][0]["state_of_charge"]["value"], plant.SOC_WINDOW[1])

    def test_the_round_trip_is_the_product_of_its_links(self):
        d = lab.analyse()
        trip = d["round_trip"]
        product = 1.0
        for link in trip["links"]:
            product *= v(link["efficiency"])
            self.assertAlmostEqual(v(link["after_this_link"]), product)
        self.assertAlmostEqual(product, v(trip["efficiency"]))
        self.assertAlmostEqual(v(trip["efficiency"]), v(trip["energy_returned_to_the_dc_bus"]) / v(trip["energy_taken_from_the_dc_bus"]))
        rows = [v(r["efficiency"]) for r in d["round_trip_against_power"]]
        self.assertEqual(rows, sorted(rows, reverse=True))

    def test_the_duty_is_the_synthetic_day(self):
        duty = lab.analyse()["duty"]
        day, step = plant.day(), plant.DAY_STEP
        net = [pv + wind - load / plant.INVERTER_EFFICIENCY for pv, wind, load in zip(day["pv_power"], day["wind_power"], day["load"])]
        self.assertAlmostEqual(v(duty["surplus"]["energy"]), sum(max(x, 0.0) for x in net) * step, delta=1e-6 * v(duty["surplus"]["energy"]))
        self.assertAlmostEqual(v(duty["deficit"]["energy"]), sum(max(-x, 0.0) for x in net) * step, delta=1e-6 * v(duty["deficit"]["energy"]))
        self.assertAlmostEqual(v(duty["surplus"]["peak_power"]), max(net))
        need, have = duty["store_for_all_the_surplus"], duty["battery_of_the_plant"]
        self.assertAlmostEqual(v(need["nominal_energy"]) * (plant.SOC_WINDOW[1] - plant.SOC_WINDOW[0]), v(need["energy_into_the_cells"]))
        self.assertAlmostEqual(v(have["share_of_the_surplus_it_can_hold"]), v(have["usable_energy"]) / v(need["energy_into_the_cells"]))
        self.assertTrue(have["power_is_enough"])

    def test_the_map_is_that_of_the_design(self):
        m = lab.analyse()["map_of_power_against_duration"]
        self.assertEqual([r["kind"] for r in m["kinds"]], [k[0] for k in plant.STORAGE_KINDS])
        for row, kind in zip(m["kinds"], plant.STORAGE_KINDS):
            self.assertEqual(tuple(v(x) for x in row["duration"]) + tuple(v(x) for x in row["power"]), tuple(kind[1:5]))
        own = m["of_the_plant"]
        self.assertAlmostEqual(v(own["dc_link"]["energy"]), 0.5 * plant.DC_LINK_CAPACITANCE * plant.DC_BUS ** 2)
        self.assertAlmostEqual(v(own["battery"]["duration"]), 3600.0 * v(own["battery"]["energy"]) / v(own["battery"]["power"]))
        self.assertIn("assumed", m["note"])

    def test_statements_of_the_lesson(self):
        text, zh = self.text(), self.text(language="zh-CN")
        for phrase in ("The day is synthetic and every parameter is assumed", "orders of magnitude assumed for this picture", "Cycle life is not modelled"):
            self.assertIn(phrase, text)
        for phrase in ("这一天是合成的，所有参数都是假设的", "假设的数量级", "不对循环寿命建模"):
            self.assertIn(phrase, zh)

    def test_refusals_and_command_line(self):
        for kwargs in ({"power": 0.0}, {"power": -1.0}, {"power": 20000.0}, {"power": float("nan")}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/renewable-energy/re_storage_sizing.py", ["--power", "0"])
        self.assertAlmostEqual(result["store"]["nominal_energy"]["value"], 20480.0, places=6)

    def test_duration_frames_show_what_the_lab_computes(self):
        rows = []
        for row in lab.analyse()["against_power"]:
            wanted = [f(v(row["duration"]), 2, "h"), f(v(row["energy_delivered_to_the_dc_bus"]) / 1e3, 2, "kWh"), f(100 * v(row["share_taken_by_the_resistance"]), 1, "%")]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("re06-duration", [f"{p / 1e3:.0f} kW" for p in lab.POWERS], rows)


if __name__ == "__main__":
    unittest.main()
