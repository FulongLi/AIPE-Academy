"""The picture-first lesson on the design study: every number taught is computed by its lab from the course plant and
its synthetic day, the design reproduces the day of the hybrid-plant lesson, every day of the sweep can repeat, and
the inherited checks keep the editions in step, the figures current and the interactive figure in its contract."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/renewable-energy"))
sys.path.insert(0, str(ROOT / "labs/power-systems"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import network_design as net  # noqa: E402
import re_design_study as lab  # noqa: E402
import re_hybrid_plant as hybrid  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import re15_design_study  # noqa: E402

SLUG = "renewable-system-design-study"


class DesignStudy(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/renewable-energy/grid-integration-and-systems", "re.system-design"
    FIGURES, LEAST_DELIMITERS, INTERACTIVE = re15_design_study, 4, ("re15-sweep",)
    GIVEN: list[str] = []

    def quoted(self):
        d = lab.analyse()
        need, design, more, checks = d["requirements"], d["design"], d["more_than_the_design"], d["checks"]
        knee = {k["strings"]: k for k in d["knee"]}
        bare = next(r for r in d["sweep"][1]["rows"] if v(r["capacity"]) == 0.0)
        return [
            f(v(need["load_energy"]) / 1e3, 1, "kWh"), f(v(need["load_peak"]) / 1e3, 1, "kW"),
            f(v(need["resource"]["array_per_string"]) / 1e3, 1, "kWh"), f(v(need["resource"]["turbine"]) / 1e3, 1, "kWh"),
            f(lab.CAPACITIES[-1] / 1e3, 0, "kWh"), f(v(knee[1]["capacity"]) / 1e3, 0, "kWh"), f(v(knee[2]["capacity"]) / 1e3, 0, "kWh"),
            f(v(more["a_third_string"]["curtailed"]) / 1e3, 1, "kWh"),
            f(v(design["capacity"]) / 1e3, 1, "kWh"), f(100 * v(design["self_sufficiency"]), 1, "%"), f(v(design["cost"]), 2),
            f(100 * v(bare["self_sufficiency"]), 1, "%"),
            f(100 * v(more["a_third_string"]["self_sufficiency"]), 1, "%"), f(100 * v(more["double_the_battery"]["self_sufficiency"]), 1, "%"),
            f(100 * v(more["both"]["self_sufficiency"]), 1, "%"),
            f(v(checks[0]["value"]), 0, "V"), f(v(checks[0]["limit"]), 0, "V"), f(100 * v(checks[0]["margin"]), 1, "%"),
            f(v(checks[1]["value"]) / 1e3, 2, "kW"), f(v(checks[1]["limit"]) / 1e3, 0, "kW"),
            f(v(checks[2]["value"]), 1, "A"), f(v(checks[2]["limit"]), 0, "A"),
        ]

    def test_the_design_is_the_course_plant(self):
        d = lab.analyse()
        self.assertTrue(no_nan({k: x for k, x in d.items() if k not in ("table", "knee")}))
        design, reference = d["design"], hybrid.the_day(True)["energy"]
        self.assertEqual((design["strings"], v(design["capacity"])), (plant.PV_STRINGS, hybrid.PACK["energy"]))
        for key in ("import", "export", "self_sufficiency", "cost"):
            self.assertAlmostEqual(v(design[key]), reference[key], places=9)
        # The plan quotes 2 strings and 20.5 kWh.
        self.assertEqual(f(v(design["capacity"]) / 1e3, 1), "20.5")
        self.assertAlmostEqual(v(d["requirements"]["generation_over_load"]), 0.75, delta=0.01)      # "three quarters"

    def test_the_sweep(self):
        d = lab.analyse()
        self.assertEqual([s["strings"] for s in d["sweep"]], [1, 2, 3])
        for s in d["sweep"]:
            self.assertEqual([v(r["capacity"]) for r in s["rows"]], list(lab.CAPACITIES))
            shares = [v(r["self_sufficiency"]) for r in s["rows"]]
            for a, b in zip(shares, shares[1:]):
                self.assertGreaterEqual(b, a - 1e-9)                       # more battery never lowers the self-sufficiency
            for capacity in lab.CAPACITIES:
                day = lab.closed_day(s["strings"], capacity)
                self.assertAlmostEqual(day["end"], day["start"], places=6)  # every day can repeat
                self.assertGreaterEqual(day["lowest"], plant.SOC_WINDOW[0] - 1e-9)
                self.assertLessEqual(day["highest"], plant.SOC_WINDOW[1] + 1e-9)
        # More strings never lower it either, at any capacity.
        for k in range(len(lab.CAPACITIES)):
            column = [v(s["rows"][k]["self_sufficiency"]) for s in d["sweep"]]
            self.assertEqual(column, sorted(column))
        # Where more adds little: about 9 kWh for one string and about 34 kWh for two; three strings do not bend inside the sweep.
        knee = {k["strings"]: k for k in d["knee"]}
        self.assertAlmostEqual(v(knee[1]["capacity"]), 8.6e3, delta=0.5e3)
        self.assertAlmostEqual(v(knee[2]["capacity"]), 33.9e3, delta=0.5e3)
        self.assertFalse(knee[3]["reached_inside_the_sweep"])
        for strings in (1, 2):                              # before the bend a kilowatt-hour gains as much as the first, after it hardly anything
            bend, share = v(knee[strings]["capacity"]), lambda c: lab.closed_day(strings, c)["energy"]["self_sufficiency"]   # noqa: E731
            first = v(knee[strings]["gain_of_the_first_kilowatt_hour"])
            self.assertGreater(share(bend - 2.0e3) - share(bend - 3.0e3), 0.8 * first)
            self.assertLess(share(bend + 3.0e3) - share(bend + 2.0e3), 0.2 * first)
        # "Past the bend the bill turns up again: with two strings the day costs least at 34 kWh."
        cheapest = {c["strings"]: c for c in d["cheapest"]}
        self.assertEqual(v(cheapest[2]["capacity"]), 34.0e3)
        self.assertGreater(v(cheapest[2]["cost_at_the_largest_capacity"]), v(cheapest[2]["cost"]) + 0.2)
        # "Predict first": with one string 40 kWh is hardly better than 8 kWh.
        one = d["sweep"][0]["rows"]
        self.assertLess(v(one[-1]["self_sufficiency"]) - v(one[2]["self_sufficiency"]), 0.01)
        # The design sits on the straight part of its curve.
        self.assertLess(v(d["design"]["capacity"]), v(knee[2]["capacity"]) - 4.0e3)

    def test_array_and_battery_together(self):
        d = lab.analyse()
        base, more = v(d["design"]["self_sufficiency"]), d["more_than_the_design"]
        gain = {name: v(row["self_sufficiency"]) - base for name, row in more.items()}
        self.assertGreater(gain["both"], gain["a_third_string"] + gain["double_the_battery"])
        # With a third string the inverter is at its rating and energy is curtailed.
        self.assertAlmostEqual(v(more["a_third_string"]["largest_inverter_power"]), plant.INVERTER.power)
        self.assertGreater(v(more["a_third_string"]["curtailed"]), 0.0)
        self.assertEqual(v(d["design"]["curtailed"]), 0.0)

    def test_the_checks_and_the_table(self):
        d = lab.analyse()
        checks = d["checks"]
        self.assertEqual(len(checks), 4)
        for check in checks:
            self.assertAlmostEqual(v(check["margin"]), 1.0 - v(check["value"]) / v(check["limit"]))
            self.assertGreater(v(check["margin"]), 0.0)
            self.assertIn(".py", check["evidence"])
        self.assertEqual([v(c["limit"]) for c in checks], [plant.DC_BUS, plant.INVERTER.power, hybrid.PACK["current"], net.VOLTAGE_BAND])
        # "The smallest margin is the voltage of the cold string."
        self.assertEqual(min(checks, key=lambda c: v(c["margin"]))["requirement"], checks[0]["requirement"])
        self.assertEqual(len(d["table"]), 6)
        self.assertEqual([row["requirement"] for row in d["table"][2:]], [c["requirement"] for c in checks])

    def test_statements_of_the_lesson(self):
        text, zh = self.text(), self.text(language="zh-CN")
        for phrase in ("Every parameter is assumed", "none is assumed here", "not a measurement and not a design for a real site", "The tariff is made up, in no currency"):
            self.assertIn(phrase, text)
        for phrase in ("所有参数都是假设的", "一个都没有假设", "不是为真实场址做的设计"):
            self.assertIn(phrase, zh)

    def test_refusals_and_command_line(self):
        for kwargs in ({"capacity": -4e3}, {"capacity": 5e3}, {"capacity": 44e3}, {"capacity": float("nan")}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/renewable-energy/re_design_study.py", ["--capacity", "21"])
        self.assertAlmostEqual(result["design"]["self_sufficiency"]["value"], 0.631, places=3)

    def test_sweep_frames_show_what_the_lab_computes(self):
        d = lab.analyse()
        rows = []
        for k in range(len(lab.CAPACITIES)):
            wanted = [f(100 * v(s["rows"][k]["self_sufficiency"]), 1, "%") for s in d["sweep"]]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("re15-sweep", [f"{c / 1e3:.0f} kWh" for c in lab.CAPACITIES], rows)


if __name__ == "__main__":
    unittest.main()
