"""The picture-first lesson on energy, power and efficiency: every number taught is computed by its lab from the
course plant, the lab agrees with the design and with an independent count of the day, and the inherited checks keep
the editions in step, the figures current and the interactive figure in its contract."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/renewable-energy"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import re_energy_and_efficiency as lab  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import re01_energy_efficiency  # noqa: E402

SLUG = "energy-power-and-conversion-efficiency"


class EnergyAndEfficiency(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/renewable-energy/energy-conversion", "re.conversion"
    FIGURES, LEAST_DELIMITERS, INTERACTIVE = re01_energy_efficiency, 20, ("re01-day",)
    GIVEN = ["1000"]  # W/m2: the irradiance of a clear noon, a round figure of the design

    def quoted(self):
        d = lab.analyse()
        day, wind = d["day"], d["chains"]["wind_to_network"]
        at_mean = next(row for row in d["resource"]["wind"]["table"] if v(row["speed"]) == plant.WIND_MEAN)
        return [
            f(v(day["pv"]["rated_power"]) / 1e3, 2, "kW"), f(v(day["pv"]["energy"]) / 1e3, 1, "kWh"), f(v(day["pv"]["full_load_hours"]), 1, "h"),
            f(100 * v(day["pv"]["capacity_factor"]), 1, "%"), f(v(day["wind"]["energy"]) / 1e3, 1, "kWh"), f(v(day["wind"]["full_load_hours"]), 1, "h"),
            f(100 * v(day["wind"]["capacity_factor"]), 1, "%"), f(v(day["load"]["energy"]) / 1e3, 1, "kWh"),
            f(v(day["sources_together"]["energy"]) / 1e3, 1, "kWh"), f(100 * v(day["sources_together"]["share_of_the_load_energy"]), 1, "%"),
            *[f(v(link["efficiency"]), 3 if link["link"] == "inverter" else 2) for link in wind["links"]], f(v(wind["efficiency"]), 3),
            f(v(at_mean["power_per_area"]), 0, "W"),
        ]

    def test_the_lab_counts_the_day_as_the_design_does(self):
        d = lab.analyse()
        design = plant.design()
        self.assertTrue(no_nan(d))
        for name, key in (("pv", "pv_power"), ("wind", "wind_power"), ("load", "load")):
            self.assertAlmostEqual(v(d["day"][name]["energy"]), v(design["day"]["clear"][key]), places=6)
        self.assertAlmostEqual(v(d["day"]["pv"]["rated_power"]), v(design["pv"]["power"]), places=9)
        self.assertAlmostEqual(v(d["day"]["wind"]["rated_power"]), v(design["wind"]["rated_power"]), places=9)
        # The plan quotes these.
        self.assertEqual(f(v(d["day"]["pv"]["energy"]) / 1e3, 1), "53.1")
        self.assertEqual(f(v(d["day"]["wind"]["energy"]) / 1e3, 1), "24.1")
        self.assertEqual(f(v(d["day"]["load"]["energy"]) / 1e3, 1), "101.2")
        self.assertEqual(f(v(d["day"]["pv"]["full_load_hours"]), 0), "6")

    def test_energy_is_the_area_under_the_power_curve(self):
        # An independent count: the trapezoid rule on a grid four times as fine, from the formulas of the day.
        n = 384
        step = 24.0 / n
        for name, function in (("pv", plant.pv_power), ("wind", lambda t: plant.wind_power(plant.wind_speed(t))), ("load", plant.site_load)):
            fine = sum(0.5 * (function(k * step) + function((k + 1) * step)) * step for k in range(n))
            self.assertAlmostEqual(v(lab.analyse()["day"][name]["energy"]), fine, delta=0.01 * fine, msg=name)
        rows = lab.analyse()["every_second_hour"]
        for key in ("pv_energy", "wind_energy", "load_energy"):
            values = [v(row[key]) for row in rows]
            self.assertEqual(values, sorted(values), key)
        # "Predict first": by noon the array has gathered about half of its day, the load clearly less than half.
        noon = lab.analyse(hour=12.0)["so_far"]
        day = lab.analyse()["day"]
        self.assertAlmostEqual(v(noon["pv_energy"]) / v(day["pv"]["energy"]), 0.5, delta=0.02)
        self.assertLess(v(noon["load_energy"]) / v(day["load"]["energy"]), 0.45)

    def test_capacity_factor_resource_and_chain(self):
        d = lab.analyse()
        for name in ("pv", "wind"):
            row = d["day"][name]
            self.assertAlmostEqual(v(row["capacity_factor"]) * 24.0, v(row["full_load_hours"]))
            self.assertAlmostEqual(v(row["full_load_hours"]) * v(row["rated_power"]), v(row["energy"]))
            self.assertLess(v(row["peak_power"]), v(row["rated_power"]))
        # The cube: twice the speed, eight times the power; and the speed at which wind equals full sunlight.
        self.assertAlmostEqual(lab.wind_power_density(10.0) / lab.wind_power_density(5.0), 8.0)
        equal = v(d["resource"]["wind_speed_that_equals_full_sunlight"])
        self.assertAlmostEqual(lab.wind_power_density(equal), plant.IRRADIANCE_PEAK)
        wind = d["resource"]["wind"]
        self.assertAlmostEqual(v(wind["power_at_the_dc_bus"]), v(wind["power_through_the_rotor"]) * plant.CP_MAX * plant.WIND_EFFICIENCY)
        for chain in d["chains"].values():
            product = math.prod(v(link["efficiency"]) for link in chain["links"])
            self.assertAlmostEqual(v(chain["efficiency"]), product)
            self.assertLessEqual(v(chain["efficiency"]), v(chain["weakest_efficiency"]))
        self.assertEqual(d["chains"]["wind_to_network"]["weakest_link"], "rotor")

    def test_statements_of_the_lesson(self):
        text, zh = self.text(), self.text(language="zh-CN")
        for phrase in ("representative and assumed", "synthetic day", "no measured series"):
            self.assertIn(phrase, text)
        for phrase in ("假设", "合成日", "没有任何实测数据"):
            self.assertIn(phrase, zh)

    def test_refusals_and_command_line(self):
        for kwargs in ({"hour": 0.0}, {"hour": 25.0}, {"wind_speed": -1.0}, {"wind_speed": float("nan")}, {"wind_speed": 80.0}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/renewable-energy/re_energy_and_efficiency.py", ["--hour", "30"])
        self.assertAlmostEqual(result["day"]["pv"]["energy"]["value"], plant.day()["energy"]["pv_power"], places=6)

    def test_day_frames_show_what_the_lab_computes(self):
        rows = []
        for hour in lab.HOURS:
            now = lab.analyse(hour=hour)["so_far"]
            wanted = [f(v(now[key]) / 1e3, 1, "kWh") for key in ("pv_energy", "wind_energy", "load_energy")]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("re01-day", [f"{hour:g} h" for hour in lab.HOURS], rows)


if __name__ == "__main__":
    unittest.main()
