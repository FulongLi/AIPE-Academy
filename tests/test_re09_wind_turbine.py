"""The picture-first lesson on the wind turbine: every number taught is computed by its lab from the turbine and the
wind of the course plant, the power curve is that of the design, and the inherited checks keep the editions in step,
the figures current and the interactive figure in its contract."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/renewable-energy"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import re_wind_turbine as lab  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import re09_wind_turbine  # noqa: E402

SLUG = "wind-turbine-power-and-control-regions"


def kw(value: float, digits: int = 2) -> str:
    return f(value / 1e3, digits, "kW")


class WindTurbine(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/renewable-energy/wind-energy", "re.wind"
    FIGURES, LEAST_DELIMITERS, INTERACTIVE = re09_wind_turbine, 20, ("re09-curve",)
    GIVEN: list[str] = []
    LATIN_ALLOWED = ("rpm",)

    def quoted(self):
        d = lab.analyse()
        r, p, y = d["rotor"], d["operating_point"], d["year"]
        return [
            f(v(r["diameter"]), 1, "m"), f(v(r["swept_area"]), 2, "m²"), kw(v(p["power_of_the_wind"]), 1), f(v(r["largest_power_coefficient"]), 2),
            kw(v(p["power_at_the_shaft"])), f(100 * v(r["efficiency_of_generator_and_rectifier"]), 0, "%"), kw(v(p["power_at_the_dc_bus"])),
            f(v(p["rotor_speed"]), 0, "rpm"), f(v(r["rated_wind_speed"]), 1, "m/s"), f(v(r["rated_rotor_speed"]), 0, "rpm"), f(v(r["cut_out"]), 0, "m/s"),
            kw(v(y["mean_power"])), f(100 * v(y["capacity_factor"]), 1, "%"), f(v(y["energy"]) / 1e6, 1, "MWh"),
            f(100 * v(r["limit_of_an_ideal_rotor"]), 1, "%"), f(100 * v(r["share_of_that_limit"]), 0, "%"),
            f(100 * v(y["fixed_speed"]["share_of_the_variable_speed_energy"]), 1, "%"), f(100 * v(y["share_of_the_time"]["rated power"]), 1, "%"),
            f(100 * v(y["share_of_the_energy"]["rated power"]), 1, "%"), f(v(y["mean_power_over_power_at_the_mean_speed"]), 1),
        ]

    def test_the_turbine_is_that_of_the_design(self):
        d = lab.analyse()
        self.assertTrue(no_nan(d))
        design = plant.design()["wind"]
        self.assertAlmostEqual(v(d["rotor"]["rated_wind_speed"]), v(design["rated_wind_speed"]), places=12)
        self.assertAlmostEqual(v(d["rotor"]["rated_rotor_speed"]), v(design["rated_rotor_speed"]), places=9)
        self.assertAlmostEqual(v(d["rotor"]["swept_area"]), v(design["swept_area"]), places=12)
        for row in d["against_wind_speed"]:
            self.assertAlmostEqual(v(row["power_at_the_dc_bus"]), plant.wind_power(v(row["wind_speed"])), places=9)
        # The plan quotes these.
        p = d["operating_point"]
        self.assertEqual([kw(v(p["power_of_the_wind"]), 1), kw(v(p["power_at_the_dc_bus"])), f(v(d["rotor"]["rated_wind_speed"]), 1),
                          f(v(d["rotor"]["rated_rotor_speed"]), 0)], ["5.2 kW", "1.97 kW", "10.9", "317"])

    def test_the_operating_point_in_each_region(self):
        rows = {v(r["wind_speed"]): r for r in lab.analyse()["against_wind_speed"]}
        self.assertEqual([rows[s]["region"] for s in lab.SPEEDS],
                         ["below cut-in"] + ["best tip-speed ratio"] * 4 + ["rated power"] * 5 + ["above cut-out"])
        for speed, row in rows.items():
            self.assertLessEqual(v(row["power_coefficient"]), lab.BETZ)
            wind = 0.5 * plant.AIR_DENSITY * math.pi * plant.ROTOR_DIAMETER ** 2 / 4.0 * speed ** 3      # own formula
            self.assertAlmostEqual(v(row["power_of_the_wind"]), wind, places=6)
            if row["region"] == "best tip-speed ratio":
                self.assertAlmostEqual(v(row["tip_speed_ratio"]), plant.TIP_SPEED_RATIO)
                self.assertAlmostEqual(v(row["power_coefficient"]), plant.CP_MAX)
                self.assertAlmostEqual(v(row["power_at_the_dc_bus"]), plant.WIND_EFFICIENCY * plant.CP_MAX * wind, places=6)
                self.assertAlmostEqual(v(row["torque_at_the_shaft"]) * v(row["rotor_speed"]) * math.pi / 30.0, v(row["power_at_the_shaft"]), places=6)
            if row["region"] == "rated power":
                self.assertEqual(v(row["power_at_the_dc_bus"]), plant.WIND_RATED_POWER)
                self.assertAlmostEqual(v(row["rotor_speed"]), v(lab.analyse()["rotor"]["rated_rotor_speed"]))
                # Pitched blades take less than they could: the point lies below the curve of the power coefficient.
                self.assertLess(v(row["power_coefficient"]), v(row["power_coefficient_the_blades_could_give"]))
        # "Predict first": at 14 m/s against 8 m/s the speed and the power are higher, the power coefficient lower.
        self.assertGreater(v(rows[14.0]["rotor_speed"]), v(rows[8.0]["rotor_speed"]))
        self.assertGreater(v(rows[14.0]["power_at_the_dc_bus"]), v(rows[8.0]["power_at_the_dc_bus"]))
        self.assertLess(v(rows[14.0]["power_coefficient"]), v(rows[8.0]["power_coefficient"]))

    def test_a_fixed_speed_never_delivers_more(self):
        for k in range(1, 240):
            speed = 0.1 * k
            self.assertLessEqual(lab.fixed_speed_power(speed), plant.wind_power(speed) + 1e-9, speed)
        self.assertAlmostEqual(lab.fixed_speed_power(lab.RATED_SPEED), plant.WIND_RATED_POWER, places=6)
        self.assertLess(v(lab.analyse()["year"]["fixed_speed"]["share_of_the_variable_speed_energy"]), 0.9)

    def test_the_year(self):
        y = lab.analyse()["year"]
        self.assertAlmostEqual(v(y["mean_wind_speed"]), plant.WIND_MEAN, places=4)
        self.assertAlmostEqual(sum(v(x) for x in y["share_of_the_time"].values()), 1.0, places=6)
        self.assertAlmostEqual(sum(v(x) for x in y["share_of_the_energy"].values()), 1.0, places=9)
        # An independent integral: Simpson's rule on the closed form of the distribution, piece by piece of the power curve.
        c = plant.weibull_scale()
        density = lambda s: 2.0 * s / c ** 2 * math.exp(-(s / c) ** 2)                                  # shape 2
        def simpson(function, a, b, n=2000):
            h = (b - a) / n
            return h / 3.0 * (function(a) + function(b) + sum((4 if k % 2 else 2) * function(a + k * h) for k in range(1, n)))
        cube = plant.WIND_EFFICIENCY * 0.5 * plant.AIR_DENSITY * plant.swept_area() * plant.CP_MAX
        own = simpson(lambda s: cube * s ** 3 * density(s), plant.CUT_IN, lab.RATED_SPEED) + \
            plant.WIND_RATED_POWER * (math.exp(-(lab.RATED_SPEED / c) ** 2) - math.exp(-(plant.CUT_OUT / c) ** 2))
        self.assertAlmostEqual(v(y["mean_power"]), own, delta=0.5)
        self.assertAlmostEqual(v(y["share_of_the_time"]["below cut-in"]), 1.0 - math.exp(-(plant.CUT_IN / c) ** 2), places=4)
        self.assertAlmostEqual(v(y["capacity_factor"]) * lab.HOURS_OF_A_YEAR, v(y["full_load_hours"]))
        self.assertGreater(v(y["mean_power"]), v(y["power_at_the_mean_wind_speed"]))

    def test_statements_of_the_lesson(self):
        text, zh = self.text(), self.text(language="zh-CN")
        for phrase in ("every parameter is assumed", "Every value is assumed", "assumed, not measured"):
            self.assertIn(phrase, text)
        for phrase in ("所有参数都是假设的", "所有数值均为假设", "不是实测的"):
            self.assertIn(phrase, zh)

    def test_refusals_and_command_line(self):
        for speed in (0.0, -3.0, 0.2, 45.0, float("nan")):
            with self.assertRaises(ValueError, msg=str(speed)):
                lab.analyse(wind_speed=speed)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/renewable-energy/re_wind_turbine.py", ["--wind-speed", "-1"])
        self.assertAlmostEqual(result["operating_point"]["power_at_the_dc_bus"]["value"], plant.wind_power(8.0), places=9)

    def test_curve_frames_show_what_the_lab_computes(self):
        rows = []
        for row in lab.analyse()["against_wind_speed"]:
            wanted = [kw(v(row["power_at_the_dc_bus"])), f(v(row["rotor_speed"]), 0, "rpm"), f(v(row["power_coefficient"]), 3)]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("re09-curve", [f"{speed:.0f} m/s" for speed in lab.SPEEDS], rows)


if __name__ == "__main__":
    unittest.main()
