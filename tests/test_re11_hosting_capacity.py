"""The picture-first lesson on voltage rise and hosting capacity: every number taught is computed by its lab from the
course network and the course plant, the sweep agrees with the estimate where it should and keeps the power balance,
and the inherited checks keep the editions in step, the figures current and the interactive figure in its contract."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/renewable-energy"))
sys.path.insert(0, str(ROOT / "labs/power-systems"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import network_design as net  # noqa: E402
import plant_design as plant  # noqa: E402
import re_hosting_capacity as lab  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import re11_hosting_capacity  # noqa: E402

SLUG = "hosting-capacity-and-voltage-rise"


class HostingCapacity(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/renewable-energy/grid-integration-and-systems", "re.integration"
    FIGURES, LEAST_DELIMITERS, INTERACTIVE = re11_hosting_capacity, 12, ("re11-rise",)
    GIVEN: list[str] = []

    def quoted(self):
        d = lab.analyse()
        path, own, h, a, r = d["path"], d["plant"], d["hosting_capacity"], d["absorbing_reactive_power"], d["reverse_flow"]
        edge = a["at_the_capacity_by_voltage"]
        return [
            f(v(path["total"]["r"]), 3, "Ω"), f(v(path["total"]["x"]), 3, "Ω"), f(v(path["base"]["voltage"]), 0, "V"),
            f(v(own["power"]) / 1e3, 0, "kW"), f(100 * v(own["rise"]), 1, "%"), f(100 * v(d["band"]), 0, "%"),
            f(v(h["by_the_estimate"]) / 1e3, 0, "kW"), f(v(h["by_voltage"]) / 1e3, 1, "kW"), f(v(h["by_the_rating_of_t1"]) / 1e3, 1, "kW"),
            f(v(a["power_factor"]), 1), f(100 * v(edge["rise_at_unity"]), 1, "%"), f(100 * v(edge["rise"]), 1, "%"),
            f(v(edge["losses_at_unity"]) / 1e3, 2, "kW"), f(v(edge["losses"]) / 1e3, 2, "kW"),
            f(100 * (v(own["rise"]) - v(own["rise_with_the_load_on"])), 1, "%"),
            f(v(r["load"]) / 1e3, 0, "kW"), f(v(r["generation_at_which_t1_reverses"]) / 1e3, 1, "kW"),
        ]

    def test_the_network_is_that_of_the_design(self):
        d = lab.analyse()
        self.assertTrue(no_nan(d))
        path = d["path"]
        ohm = net.z_base(net.V_BASE_LV)
        self.assertAlmostEqual(v(path["cable_b"]["r"]), net.cable_ohms(net.CABLE_B_LENGTH).real)
        self.assertAlmostEqual(v(path["total"]["r"]), (net.transformer_impedance() + net.cable_impedance(net.CABLE_B_LENGTH)).real * ohm)
        self.assertEqual(v(d["band"]), net.VOLTAGE_BAND)
        self.assertEqual(v(d["plant"]["power"]), plant.INVERTER.power)
        self.assertEqual(lab.POWER_FACTOR, plant.INVERTER.power_factor)
        # The plan quotes these: 10 kW raise the voltage by 0.5 %; the band is reached near 100 kW, the rating of T1.
        self.assertEqual(f(100 * v(d["plant"]["rise"]), 1), "0.5")
        self.assertAlmostEqual(v(d["hosting_capacity"]["by_voltage"]), 100e3, delta=10e3)
        self.assertEqual(v(d["hosting_capacity"]["by_the_estimate"]), v(d["hosting_capacity"]["rating_of_t1"]))
        self.assertEqual(d["hosting_capacity"]["binding"], "rating of T1")

    def test_the_sweep_against_the_estimate_and_the_balance(self):
        for generation in (1e3, 10e3, 30e3):
            for pf in (1.0, 0.9):
                exact = lab.solve(generation, pf)["v4"] - 1.0
                self.assertAlmostEqual(exact, lab.estimate(generation, pf), delta=0.05 * abs(lab.estimate(generation, pf)) + 2e-5, msg=(generation, pf))
        for generation in lab.STEPS:
            for share in (0.0, 1.0):
                s = lab.solve(generation, 1.0, share)
                self.assertAlmostEqual(s["through_t1"].real + generation - share * net.LOAD_POWER - s["losses"], 0.0, delta=1e-6 * net.LOAD_POWER)
        # At the capacity by voltage the voltage stands at the top of the band; at the capacity by T1 the transformer is full.
        h = lab.hosting()
        self.assertAlmostEqual(lab.solve(h["by_voltage"])["v4"], 1.0 + net.VOLTAGE_BAND, places=9)
        self.assertAlmostEqual(lab.solve(h["by_transformer"])["t1_loading"], 1.0, places=9)
        self.assertAlmostEqual(lab.solve(h["by_cable"])["cable_b_current"], net.CABLE_AMPACITY, places=6)

    def test_reactive_power_and_curtailment(self):
        d = lab.analyse()
        edge = d["absorbing_reactive_power"]["at_the_capacity_by_voltage"]
        # Absorbing lowers the rise and raises the losses and the loading; "halves the rise".
        self.assertAlmostEqual(v(edge["rise"]) / v(edge["rise_at_unity"]), 0.5, delta=0.02)
        self.assertGreater(v(edge["losses"]), v(edge["losses_at_unity"]))
        self.assertGreater(v(edge["loading_of_t1"]), 1.0)
        self.assertAlmostEqual(v(edge["reactive_power"]), v(edge["generation"]) * math.tan(math.acos(lab.POWER_FACTOR)))
        # With reactive power absorbed the transformer binds earlier.
        absorbing = d["absorbing_reactive_power"]["hosting_capacity"]
        self.assertEqual(absorbing["binding"], "rating of T1")
        self.assertLess(v(absorbing["capacity"]), v(d["hosting_capacity"]["capacity"]))
        beyond = d["beyond_the_capacity"]
        self.assertTrue(beyond["needed"])
        self.assertAlmostEqual(v(beyond["curtail"]["to"]), v(d["hosting_capacity"]["by_voltage"]))
        self.assertAlmostEqual(lab.solve(v(beyond["generation"]), v(beyond["absorb"]["power_factor"]))["v4"], 1.0 + net.VOLTAGE_BAND, places=6)
        # "Predict first": at 120 kW the transformer is past its rating.
        self.assertGreater(v(lab.analyse(120e3)["at_the_generation"]["least_load"]["loading_of_t1"]), 1.0)

    def test_the_least_load_is_the_worst_case_and_the_flow_reverses(self):
        d = lab.analyse()
        for row in d["against_generation"]:
            self.assertGreater(v(row["least_load"]["voltage_at_bus_4"]), v(row["full_load"]["voltage_at_bus_4"]))
            self.assertGreaterEqual(v(row["least_load"]["voltage_at_bus_4"]), v(row["absorbing"]["voltage_at_bus_4"]))
            self.assertEqual(row["least_load"]["flow_is_reversed"], v(row["least_load"]["generation"]) > 0.0)
        reverse = v(d["reverse_flow"]["generation_at_which_t1_reverses"])
        self.assertAlmostEqual(lab.solve(reverse, 1.0, 1.0)["through_t1"].real, 0.0, delta=1e-3)
        self.assertGreater(reverse, net.LOAD_POWER)           # the losses come on top of the load
        voltages = [v(row["least_load"]["voltage_at_bus_4"]) for row in d["against_generation"]]
        self.assertEqual(voltages, sorted(voltages))

    def test_statements_of_the_lesson(self):
        text, zh = self.text(), self.text(language="zh-CN")
        for phrase in ("Every parameter of this network is assumed", "no standard's number", "not a connection study"):
            self.assertIn(phrase, text)
        for phrase in ("所有参数都是假设的", "不是任何标准的数字", "电压允许范围", "不是接入系统研究"):
            self.assertIn(phrase, zh)

    def test_refusals_and_command_line(self):
        for kwargs in ({"generation": -12e3}, {"generation": 5e3}, {"generation": 132e3}, {"generation": float("nan")}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/renewable-energy/re_hosting_capacity.py", ["--generation", "7"])
        self.assertAlmostEqual(result["plant"]["rise"]["value"], 0.005, places=3)

    def test_rise_frames_show_what_the_lab_computes(self):
        rows = []
        for row in lab.analyse()["against_generation"]:
            least = row["least_load"]
            wanted = [f(v(least["voltage_at_bus_4"]), 3, "pu"), f(100 * v(least["rise"]), 2, "%"), f(100 * v(least["loading_of_t1"]), 0, "%")]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("re11-rise", [f"{g / 1e3:.0f} kW" for g in lab.STEPS], rows)


if __name__ == "__main__":
    unittest.main()
