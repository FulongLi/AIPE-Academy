"""The picture-first lesson on the solar resource and the yield of an array: every number taught is computed by its
lab from the course plant and its synthetic day, the lab counts the day as the design does, and the inherited checks
keep the editions in step, the figures current and the interactive figure in its contract."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/renewable-energy"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import re_array_yield as lab  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import re04_array_yield  # noqa: E402

SLUG = "solar-resource-and-array-yield"


def kwh(value: float) -> str:
    return f(value / 1e3, 1, "kWh")


class ArrayYield(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/renewable-energy/solar-photovoltaics", "re.pv-systems"
    FIGURES, LEAST_DELIMITERS, INTERACTIVE = re04_array_yield, 20, ("re04-cloud",)
    GIVEN = ["1000", "25"]  # W/m2 and degC: the standard test conditions

    def quoted(self):
        d = lab.analyse()
        y, warm, cloudy = d["yield"], d["warmest_cell"], d["with_the_cloud_of_the_design"]
        angles = {v(r["angle"]): r for r in d["angle_of_incidence"]}
        return [
            f(v(y["irradiation"]) / 1e3, 2, "kWh/m²"), f(v(y["peak_sun_hours"]), 2, "h"), f(v(d["array"]["rated_power"]) / 1e3, 2, "kW"),
            kwh(v(y["at_the_rating"])), f(v(warm["cell_temperature"]), 1, "°C"), f(v(warm["ambient"]), 1, "°C"),
            f(100 * v(warm["share_of_the_rating"]), 1, "%"), kwh(v(y["taken_by_cell_temperature"])), kwh(v(y["taken_by_low_irradiance"])),
            kwh(v(y["at_the_array_terminals"])), f(100 * v(d["array"]["converter_efficiency"]), 0, "%"), kwh(v(y["at_the_dc_bus"])),
            f(v(y["performance_ratio"]), 2), f(100 * v(d["inputs"]["share_of_the_design"]), 0, "%"), kwh(v(cloudy["at_the_dc_bus"])),
            f(v(d["array"]["cell_rise"]), 0, "K"), f(-100 * v(d["array"]["power_change_per_kelvin"]), 2, "%"),
            "30°", f(100 * v(angles[30.0]["share_of_the_beam"]), 1, "%"), "60°", f(100 * v(angles[60.0]["share_of_the_beam"]), 1, "%"),
        ]

    def test_the_lab_counts_the_day_as_the_design_does(self):
        d = lab.analyse()
        self.assertTrue(no_nan(d))
        design = plant.design()["day"]
        self.assertAlmostEqual(v(d["yield"]["at_the_dc_bus"]), v(design["clear"]["pv_power"]), places=6)
        self.assertAlmostEqual(v(d["yield"]["irradiation"]), v(design["clear"]["irradiance"]), places=6)
        self.assertAlmostEqual(v(d["with_the_cloud_of_the_design"]["at_the_dc_bus"]), v(design["with_cloud"]["pv_power"]), places=6)
        self.assertAlmostEqual(v(d["with_the_cloud_of_the_design"]["irradiation"]), v(design["with_cloud"]["irradiance"]), places=6)
        # The cloud scaled to the share of the design is the cloud of the design, at any hour, on its edges too.
        for hour in (9.0, 13.0, 13.004, 13.5, 14.5, 14.504, 16.0):
            self.assertAlmostEqual(lab.irradiance(hour, plant.CLOUD[2]), plant.irradiance(hour, cloud=True), places=9)
            self.assertAlmostEqual(lab.irradiance(hour, 1.0), plant.irradiance(hour), places=9)
        # The plan quotes these.
        y = d["yield"]
        self.assertEqual((f(v(y["irradiation"]) / 1e3, 2), kwh(v(y["at_the_rating"])), kwh(v(y["at_the_dc_bus"])), f(v(y["performance_ratio"]), 2)),
                         ("6.68", "59.0 kWh", "53.1 kWh", "0.90"))

    def test_what_each_step_takes(self):
        y = lab.analyse()["yield"]
        rated = plant.array_point()["p_mp"]
        self.assertAlmostEqual(v(y["at_the_rating"]), rated * v(y["peak_sun_hours"]))
        steps = [v(y[name]) for name in ("at_the_rating", "with_cells_at_25_degc", "at_the_array_terminals", "at_the_dc_bus", "at_the_network")]
        self.assertEqual(steps, sorted(steps, reverse=True))
        self.assertAlmostEqual(v(y["taken_by_low_irradiance"]) + v(y["taken_by_cell_temperature"]) + v(y["taken_by_the_converter"]),
                               v(y["at_the_rating"]) - v(y["at_the_dc_bus"]))
        self.assertGreater(v(y["taken_by_cell_temperature"]), 3.0 * v(y["taken_by_the_converter"]))   # "the largest step is the temperature of the cells"
        self.assertAlmostEqual(v(y["at_the_dc_bus"]), v(y["at_the_array_terminals"]) * plant.PV_CONVERTER_EFFICIENCY)
        # An independent count of the energy at the array terminals, from the module model and the laws of the design.
        own = 0.0
        for hour in plant.hours():
            sun = plant.irradiance(hour)
            if sun > 0.0:
                own += plant.module_point(sun, plant.ambient(hour) + plant.PV_CELL_RISE * sun)["p_mp"] * 36.0 * plant.DAY_STEP
        self.assertAlmostEqual(v(y["at_the_array_terminals"]), own, places=6)
        warm = lab.analyse()["warmest_cell"]
        self.assertAlmostEqual(v(warm["cell_temperature"]), v(warm["ambient"]) + plant.PV_CELL_RISE * v(warm["irradiance"]))

    def test_the_cloud_takes_energy_and_leaves_the_performance_ratio(self):
        rows = lab.analyse()["against_cloud_share"]
        energy = [v(r["at_the_dc_bus"]) for r in rows]
        self.assertEqual(energy, sorted(energy))
        ratios = [v(r["performance_ratio"]) for r in rows]
        self.assertLess(max(ratios) - min(ratios), 0.005)                 # "it hardly moves", and the answer to "Predict first"
        self.assertEqual([v(r["cloud_share"]) for r in rows], list(lab.SHARES))
        for row in lab.analyse()["angle_of_incidence"]:
            self.assertAlmostEqual(v(row["share_of_the_beam"]), max(math.cos(math.radians(v(row["angle"]))), 0.0))

    def test_statements_of_the_lesson(self):
        text, zh = self.text(), self.text(language="zh-CN")
        for phrase in ("every parameter is assumed", "no measured series", "synthetic day"):
            self.assertIn(phrase, text)
        for phrase in ("所有参数都是假设的", "没有实测数据", "合成日"):
            self.assertIn(phrase, zh)

    def test_refusals_and_command_line(self):
        for share in (0.0, -0.5, 1.2, 0.01, float("nan")):
            with self.assertRaises(ValueError, msg=str(share)):
                lab.analyse(cloud_share=share)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/renewable-energy/re_array_yield.py", ["--cloud-share", "2"])
        self.assertAlmostEqual(result["yield"]["at_the_dc_bus"]["value"], plant.day()["energy"]["pv_power"], places=6)

    def test_cloud_frames_show_what_the_lab_computes(self):
        rows = []
        for share in lab.SHARES:
            y = lab.analyse(cloud_share=share)["yield"]
            wanted = [f(v(y["irradiation"]) / 1e3, 2, "kWh/m²"), kwh(v(y["at_the_dc_bus"])), f(v(y["performance_ratio"]), 3)]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted + [f"{100 * share:.0f} %"]})
        self.frames_show("re04-cloud", [f"{100 * share:.0f} %" for share in lab.SHARES], rows)


if __name__ == "__main__":
    unittest.main()
