"""The picture-first lesson on wind generators and their converters: every number taught is computed by its lab from
the turbine of the course plant, the doubly-fed variant of the design and the induction machine of the course drive,
the power of the doubly-fed generator divides as the slip says, and the inherited checks keep the editions in step,
the figures current and the interactive figure in its contract."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/renewable-energy"))
sys.path.insert(0, str(ROOT / "labs/machines-and-drives"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import drive_design as drive  # noqa: E402
import re_wind_generators as lab  # noqa: E402
import re_wind_turbine as turbine  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import re10_wind_generators  # noqa: E402

SLUG = "wind-generator-and-converter-concepts"


class WindGenerators(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/renewable-energy/wind-energy", "re.wind"
    FIGURES, LEAST_DELIMITERS, INTERACTIVE = re10_wind_generators, 6, ("re10-split",)
    LATIN_ALLOWED = ("rpm",)
    GIVEN = ["1.30"]          # one plus the speed range, written out in the division of the worked example

    def quoted(self):
        d = lab.analyse()
        concept = {c["concept"]: c for c in d["concepts"]}
        fed, now, stage = d["doubly_fed"], d["doubly_fed"]["at_the_wind_speed"], d["course_turbine"]["at_the_wind_speed"]
        return [
            f(100 * v(concept["fixed speed"]["speed_range"]), 1, "%"), f(100 * v(fed["speed_range"]), 0, "%"),
            f(100 * v(now["slip"]), 1, "%"), f(v(now["stator_power"]) / 1e3, 2, "kW"), f(-v(now["rotor_power"]) / 1e3, 2, "kW"),
            f(v(d["turbine"]["rated_power"]) / 1e3, 0, "kW"), f(v(d["turbine"]["dc_bus"]), 0, "V"),
            f(v(fed["at_the_top"]["stator_power"]) / 1e3, 2, "kW"), f(v(fed["at_the_top"]["rotor_power"]) / 1e3, 2, "kW"),
            f(100 * v(fed["at_the_top"]["share_of_the_rating"]), 0, "%"),
            f(100 * v(concept["doubly fed"]["energy_against_the_full_converter"]), 1, "%"),
            f(100 * v(concept["fixed speed"]["energy_against_the_full_converter"]), 1, "%"),
            f(v(stage["shaft"]) / 1e3, 2, "kW"), f(v(stage["dc_bus"]) / 1e3, 2, "kW"), f(v(stage["ac_side"]) / 1e3, 2, "kW"),
        ]

    def test_the_machines_are_those_of_the_designs(self):
        d = lab.analyse()
        self.assertTrue(no_nan(d))
        concept = {c["concept"]: c for c in d["concepts"]}
        self.assertEqual(v(d["doubly_fed"]["speed_range"]), plant.DFIG_SPEED_RANGE)
        self.assertAlmostEqual(v(concept["doubly fed"]["converter_rating"]), plant.dfig_converter_power())
        self.assertAlmostEqual(v(concept["fixed speed"]["speed_range"]), drive.im_rated()["slip"])
        self.assertEqual(v(concept["full converter"]["converter_rating"]), plant.WIND_RATED_POWER)
        # The plan quotes these: 5 kW onto the 800 V bus; 30 % either side; 1.15 kW through the rotor converter, about a quarter.
        top = d["doubly_fed"]["at_the_top"]
        self.assertEqual([f(v(d["turbine"]["rated_power"]) / 1e3, 0), f(v(d["turbine"]["dc_bus"]), 0), f(100 * v(d["doubly_fed"]["speed_range"]), 0),
                          f(v(top["rotor_power"]) / 1e3, 2)], ["5", "800", "30", "1.15"])
        self.assertAlmostEqual(v(top["share_of_the_rating"]), 0.25, delta=0.03)

    def test_the_power_divides_by_the_slip(self):
        d = lab.analyse()
        fed = d["doubly_fed"]
        for row in fed["against_wind_speed"]:
            slip, stator, rotor, power = (v(row[k]) for k in ("slip", "stator_power", "rotor_power", "power"))
            self.assertAlmostEqual(stator + rotor, power, places=6)
            self.assertAlmostEqual(rotor, -slip * stator, places=6)
            self.assertLessEqual(abs(slip), plant.DFIG_SPEED_RANGE + 1e-9)
            self.assertEqual(row["rotor_circuit"], "delivers" if slip < 0.0 else "takes")
            self.assertLessEqual(abs(rotor), plant.dfig_converter_power() + 1e-6)
        self.assertEqual([v(r["wind_speed"]) for r in fed["against_wind_speed"]], list(lab.SPEEDS))
        # The rotor power changes sign at synchronous speed, on the way from 4 to 12 m/s.
        crossing = v(fed["wind_at_synchronous_speed"])
        self.assertTrue(lab.SPEEDS[0] < crossing < lab.SPEEDS[-1])
        self.assertAlmostEqual(lab.doubly_fed(crossing)["rotor_power"]["value"], 0.0, places=6)
        self.assertAlmostEqual(v(fed["highest_rotor_speed"]), v(d["turbine"]["rated_rotor_speed"]))
        # "Predict first": below synchronous speed the stator carries more than the turbine delivers.
        low = lab.analyse(6.0)["doubly_fed"]["at_the_wind_speed"]
        self.assertGreater(v(low["stator_power"]), v(low["power"]))
        # Below the band the rotor turns too fast for the wind.
        self.assertFalse(fed["against_wind_speed"][0]["at_the_best_tip_speed_ratio"])
        self.assertGreater(v(fed["against_wind_speed"][0]["rotor_speed"]) / lab.RPM, lab.best_omega(lab.SPEEDS[0]))

    def test_the_concepts_and_the_course_turbine(self):
        d = lab.analyse()
        energy = [v(c["energy_against_the_full_converter"]) for c in d["concepts"]]
        self.assertEqual(energy, sorted(energy))
        self.assertEqual(energy[-1], 1.0)
        # The full converter is the turbine of the wind lesson: the same year, the same fixed-speed share.
        year = turbine.year()
        self.assertAlmostEqual(lab.year("full converter"), v(year["mean_power"]), delta=1e-6 * v(year["mean_power"]))
        self.assertAlmostEqual(energy[0], v(year["fixed_speed"]["share_of_the_variable_speed_energy"]), places=6)
        shares = [v(c["converter_share"]) for c in d["concepts"]]
        self.assertEqual(shares, sorted(shares))
        stage = d["course_turbine"]["at_the_wind_speed"]
        self.assertAlmostEqual(v(stage["dc_bus"]), plant.wind_power(8.0))
        self.assertAlmostEqual(v(stage["shaft"]) * plant.WIND_EFFICIENCY, v(stage["dc_bus"]))
        self.assertAlmostEqual(v(stage["ac_side"]), v(stage["dc_bus"]) * plant.INVERTER_EFFICIENCY)
        self.assertIn("rectifier", stage["rotor_speed_is_set_by"])
        self.assertIn("inverter", stage["dc_bus_is_held_by"])

    def test_statements_of_the_lesson(self):
        text, zh = self.text(), self.text(language="zh-CN")
        for phrase in ("Every value is assumed", "Losses in the machine are left out here", "Every parameter is assumed", "not a measurement"):
            self.assertIn(phrase, text)
        for phrase in ("所有数值均为假设", "这里不计损耗", "所有参数都是假设的", "不是测量值"):
            self.assertIn(phrase, zh)

    def test_refusals_and_command_line(self):
        for kwargs in ({"wind_speed": 3.0}, {"wind_speed": 13.0}, {"wind_speed": 8.5}, {"wind_speed": float("nan")}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/renewable-energy/re_wind_generators.py", ["--wind-speed", "20"])
        self.assertAlmostEqual(result["doubly_fed"]["at_the_top"]["rotor_power"]["value"], 1153.846, places=2)

    def test_split_frames_show_what_the_lab_computes(self):
        rows = []
        for row in lab.analyse()["doubly_fed"]["against_wind_speed"]:
            power = abs(v(row["rotor_power"])) / 1e3
            rotor = {"delivers": (f"delivers {power:.2f} kW", f"送出 {power:.2f} kW"), "takes": (f"takes {power:.2f} kW", f"吸收 {power:.2f} kW")}[row["rotor_circuit"]]
            slip = f(100 * v(row["slip"]), 1, "%").replace("-", "−")
            stator = f(v(row["stator_power"]) / 1e3, 2, "kW")
            rows.append({"readouts": {"en": [slip, stator, rotor[0]], "zh-CN": [slip, stator, rotor[1]]}, "drawn": [slip, stator]})
        self.frames_show("re10-split", [f"{s:g} m/s" for s in lab.SPEEDS], rows)


if __name__ == "__main__":
    unittest.main()
