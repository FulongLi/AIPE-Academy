"""The picture-first lesson on PV system architectures and the DC link: every number taught is computed by its lab
from the course plant, the architectures are ordered as the lesson says, the day with the strings of the design is
the day of the design, and the inherited checks keep the editions in step, the figures current and the interactive
figure in its contract."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/renewable-energy"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import re_pv_inverter_sizing as lab  # noqa: E402
import re_pv_string_shading as strings  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import re05_inverter_architectures  # noqa: E402

SLUG = "pv-inverter-architectures"


def kw(value: float, digits: int = 2) -> str:
    return f(value / 1e3, digits, "kW")


def kwh(value: float) -> str:
    return f(value / 1e3, 1, "kWh")


class InverterArchitectures(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/renewable-energy/solar-photovoltaics", "re.pv-systems"
    FIGURES, LEAST_DELIMITERS, INTERACTIVE = re05_inverter_architectures, 16, ("re05-ratio",)
    GIVEN: list[str] = []

    def quoted(self):
        d = lab.analyse()
        two, three = (next(r for r in d["against_strings"] if r["strings"] == k) for k in (2, 3))
        a, link = d["architectures_under_shade"], d["dc_link"]
        return [
            kw(v(d["inverter"]["rated_power"]), 0), kw(v(two["rated_power"])), f(v(two["ratio_to_the_inverter"]), 2), kw(v(two["peak_at_the_dc_bus"])),
            kwh(v(two["energy_to_the_network"])), kw(v(three["rated_power"]), 1), f(v(three["ratio_to_the_inverter"]), 2),
            kw(v(three["peak_at_the_dc_bus"])), kw(v(three["limit_at_the_dc_bus"])), kwh(v(three["energy_clipped"])),
            f(v(three["hours_of_clipping"]), 1, "h"), f(100 * v(three["share_clipped"]), 1, "%"), kwh(v(three["energy_to_the_network"])),
            f(v(link["voltage"]), 0, "V"), f(v(link["energy"]), 0, "J"), f(v(link["voltage_loop_crossover"]), 0, "Hz"), f(1e3 * v(link["time_the_energy_lasts_at_rated_power"]), 0, "ms"),
            f(v(a["shade"]), 0, "W/m²"), kw(v(a["module"]["power"])), kw(v(a["string"]["power"])), kw(v(a["central"]["power"])),
            f(a["module"]["trackers"], 0), f(v(two["open_circuit_voltage_cold"]), 0, "V"),
        ]

    def test_the_plant_with_its_own_strings_is_the_design(self):
        d = lab.analyse()
        self.assertTrue(no_nan(d))
        design = plant.design()
        two = d["sizing"]
        self.assertEqual(two["strings"], plant.PV_STRINGS)
        self.assertAlmostEqual(v(two["rated_power"]), v(design["pv"]["power"]), places=9)
        self.assertAlmostEqual(v(two["energy_at_the_dc_bus"]), v(design["day"]["clear"]["pv_power"]), places=6)
        self.assertAlmostEqual(v(two["peak_at_the_dc_bus"]), v(design["day"]["pv_peak"]), places=6)
        self.assertEqual(v(two["energy_clipped"]), 0.0)
        self.assertAlmostEqual(v(two["open_circuit_voltage_cold"]), v(design["pv"]["v_oc_cold"]), places=9)
        # The plan quotes these.
        self.assertEqual(f(v(two["ratio_to_the_inverter"]), 2), "0.88")
        self.assertEqual(kw(v(lab.analyse(3)["sizing"]["rated_power"]), 1), "13.3 kW")
        self.assertEqual((v(d["dc_link"]["capacitance"]), v(d["inverter"]["rated_power"])), (1.0e-3, 10.0e3))

    def test_more_strings_more_clipping(self):
        rows = lab.analyse()["against_strings"]
        self.assertEqual([r["strings"] for r in rows], [1, 2, 3, 4])
        clipped = [v(r["energy_clipped"]) for r in rows]
        self.assertEqual(clipped[:2], [0.0, 0.0])
        self.assertLess(0.0, clipped[2])
        self.assertLess(clipped[2], clipped[3])
        for row in rows:
            self.assertAlmostEqual(v(row["energy_to_the_network"]), (v(row["energy_at_the_dc_bus"]) - v(row["energy_clipped"])) * plant.INVERTER_EFFICIENCY)
            self.assertAlmostEqual(v(row["current_at_the_maximum"]), row["strings"] * plant.module_point()["i_mp"])
            self.assertEqual(v(row["open_circuit_voltage_cold"]), v(rows[0]["open_circuit_voltage_cold"]))   # strings in parallel keep the voltage
            self.assertLessEqual(v(row["energy_to_the_network"]), v(row["limit_at_the_dc_bus"]) * plant.INVERTER_EFFICIENCY * 24.0)
        # An independent count of what three strings lose, from the day of the design.
        limit = 10.0e3 / plant.INVERTER_EFFICIENCY
        own = sum(max(1.5 * p - limit, 0.0) for p in plant.day()["pv_power"]) * plant.DAY_STEP
        self.assertAlmostEqual(v(rows[2]["energy_clipped"]), own, places=6)
        # "Predict first": the fourth string adds far less than a third to the energy that reaches the network.
        gain = v(rows[3]["energy_to_the_network"]) / v(rows[2]["energy_to_the_network"]) - 1.0
        self.assertLess(gain, 0.15)
        per_string = [v(r["energy_to_the_network_per_string"]) for r in rows]
        self.assertEqual(per_string, sorted(per_string, reverse=True))

    def test_the_architectures_under_shade(self):
        a = lab.analyse()["architectures_under_shade"]
        module, string, central = (v(a[name]["power"]) for name in ("module", "string", "central"))
        self.assertGreater(v(a["without_shade"]), module)
        self.assertGreater(module, string)
        self.assertGreater(string, central)
        self.assertAlmostEqual(module, v(a["sum_of_the_module_maxima"]))
        self.assertEqual([a[name]["trackers"] for name in ("central", "string", "module")], [1, 2, 36])
        # String level is one unshaded string and the shaded string of the shading lab at its largest maximum.
        shaded = strings.shaded_string(500.0)["with_bypass_diodes"]["largest"]["power"]["value"]
        self.assertAlmostEqual(string, 18 * plant.module_point()["p_mp"] + shaded)
        # Central: no voltage gives more than the one found (a scan independent of the lab's search).
        best = max(x * (lab.string_current(x, 1000.0) + lab.string_current(x, 500.0)) for x in [300.0 + 0.25 * k for k in range(1500)])
        self.assertAlmostEqual(central, best, delta=0.05)
        # Read from its curve, the unshaded string gives the current of the module model.
        self.assertAlmostEqual(lab.string_current(18 * plant.module_point()["v_mp"], 1000.0), plant.module_point()["i_mp"], delta=0.01)

    def test_the_dc_link(self):
        link = lab.analyse()["dc_link"]
        self.assertAlmostEqual(v(link["energy"]), 0.5 * plant.DC_LINK_CAPACITANCE * plant.DC_BUS ** 2)
        self.assertAlmostEqual(v(link["voltage_slope_for_one_kilowatt"]), 1250.0)
        self.assertAlmostEqual(1.5 * v(link["phase_voltage_peak"]) * v(link["active_current_peak_at_rated_power"]), plant.INVERTER.power)
        # At the power factor of the design the current is the active current over that power factor.
        self.assertAlmostEqual(v(link["active_current_peak_at_rated_power"]) / v(link["power_factor_of_the_design"]), v(link["current_peak_of_the_design"]), places=6)

    def test_statements_of_the_lesson(self):
        text, zh = self.text(), self.text(language="zh-CN")
        for phrase in ("All its parameters are assumed", "Every value is assumed", "not reproduced here"):
            self.assertIn(phrase, text)
        for phrase in ("所有参数都是假设的", "所有数值均为假设", "这里不转载"):
            self.assertIn(phrase, zh)

    def test_refusals_and_command_line(self):
        for count in (0, 5, -1, 2.5, True):
            with self.assertRaises(ValueError, msg=str(count)):
                lab.analyse(count)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/renewable-energy/re_pv_inverter_sizing.py", ["--strings", "7"])
        self.assertEqual(result["sizing"]["strings"], plant.PV_STRINGS)

    def test_ratio_frames_show_what_the_lab_computes(self):
        rows = []
        for count in lab.STRING_COUNTS:
            s = lab.analyse(count)["sizing"]
            wanted = [f(v(s["ratio_to_the_inverter"]), 2), kwh(v(s["energy_to_the_network"])), kwh(v(s["energy_clipped"]))]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted + [kw(v(s["rated_power"]))]})
        self.frames_show("re05-ratio", ["1 string", "2 strings", "3 strings", "4 strings"], rows)


if __name__ == "__main__":
    unittest.main()
