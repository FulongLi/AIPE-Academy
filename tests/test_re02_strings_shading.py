"""The picture-first lesson on modules, strings and shade: every number taught is computed by its lab from the module
of pv_model.py and the plant of plant_design.py, the lab's inverse solution agrees with the module model, and the
inherited checks keep the editions in step, the figures current and the interactive figure in its contract."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/renewable-energy"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import pv_model  # noqa: E402
import re_pv_string_shading as lab  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import re02_strings_shading  # noqa: E402

SLUG = "pv-modules-strings-and-partial-shading"


def kw(value: float) -> str:
    return f(value / 1e3, 2, "kW")


class StringsAndShade(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/renewable-energy/solar-photovoltaics", "re.pv"
    FIGURES, LEAST_DELIMITERS, INTERACTIVE = re02_strings_shading, 10, ("re02-power",)
    GIVEN: list[str] = []

    def quoted(self):
        d = lab.analyse()
        stc, window, shade, cell = d["standard_test_conditions"], d["voltage_window"], d["shaded_string"], d["shaded_cell"]
        diodes, bare = shade["with_bypass_diodes"], shade["without_bypass_diodes"]
        return [
            f(v(stc["module"]["p_mp"]), 1, "W"), f(stc["string"]["modules"], 0), kw(v(stc["string"]["p_mp"])), f(v(stc["string"]["v_mp"]), 0, "V"),
            kw(v(stc["array"]["p_mp"])), f(v(window["cold"]["cell_temperature"]), 0, "°C"), f(v(window["cold"]["v_oc"]), 0, "V"),
            f(v(window["dc_bus"]), 0, "V"), f(v(window["hot"]["v_mp"]), 0, "V"), f(v(d["inputs"]["shade"]), 0, "W/m²"),
            kw(v(diodes["largest"]["power"])), kw(v(diodes["second"]["power"])), f(v(diodes["second"]["voltage"]), 0, "V"),
            kw(v(bare["lost_to_mismatch"])), kw(v(diodes["lost_to_mismatch"])),
            f(v(cell["voltage_of_the_shaded_cell"]), 1, "V"), f(v(cell["heat_in_the_shaded_cell"]), 0, "W"),
            f(v(cell["power_of_one_cell_in_full_light"]), 1, "W"),
        ]

    def test_the_inverse_solution_is_the_module_of_pv_model(self):
        module = plant.PV_MODULE
        for irradiance, temperature in ((1000.0, 25.0), (500.0, 25.0), (800.0, 50.0), (200.0, -10.0)):
            top = pv_model.open_circuit_voltage(module, irradiance, temperature)
            for share in (0.0, 0.3, 0.7, 0.9, 1.0):
                voltage = share * top
                current = pv_model.current_at_voltage(voltage, module, irradiance, temperature)
                lab.state.cache_clear()
                self.assertAlmostEqual(lab.module_voltage(current, irradiance, temperature), voltage, places=6)
        # One cell is a sixtieth of the module, and a module forced beyond its photocurrent has a negative voltage.
        self.assertAlmostEqual(lab.module_voltage(5.0, cells=1) * 60.0, lab.module_voltage(5.0))
        self.assertLess(lab.module_voltage(5.0, 500.0), 0.0)
        self.assertGreater(lab.module_voltage(4.0, 500.0), 0.0)

    def test_string_and_array_are_those_of_the_design(self):
        d = lab.analyse()
        self.assertTrue(no_nan(d))
        design, stc = plant.design()["pv"], d["standard_test_conditions"]
        for key, name in (("p_mp", "power"), ("v_mp", "v_mp"), ("i_mp", "i_mp"), ("v_oc", "v_oc"), ("i_sc", "i_sc")):
            self.assertAlmostEqual(v(stc["array"][key]), v(design[name]), places=9)
        self.assertAlmostEqual(v(stc["string"]["p_mp"]) * 2.0, v(stc["array"]["p_mp"]))
        self.assertAlmostEqual(v(stc["string"]["v_mp"]), 18.0 * v(stc["module"]["v_mp"]))
        self.assertAlmostEqual(v(d["voltage_window"]["cold"]["v_oc"]), v(design["v_oc_cold"]), places=9)
        self.assertTrue(d["voltage_window"]["cold"]["below_the_bus"])
        # The plan quotes these.
        self.assertEqual(kw(v(stc["array"]["p_mp"])), "8.84 kW")
        self.assertEqual(f(v(stc["array"]["v_mp"]), 0), "533")
        self.assertEqual(f(v(d["voltage_window"]["cold"]["v_oc"]), 0), "749")
        # "Check yourself": 19 modules would stay below the bus, 20 would not.
        self.assertEqual(d["voltage_window"]["cold"]["most_modules_below_the_bus"], 19)
        self.assertEqual(f(v(d["voltage_window"]["cold"]["v_oc_of_one_module"]), 1), "41.6")
        rows = d["voltage_window"]["against_cell_temperature"]
        self.assertEqual([v(r["v_oc"]) for r in rows], sorted((v(r["v_oc"]) for r in rows), reverse=True))

    def test_shade_with_and_without_bypass_diodes(self):
        d = lab.analyse()
        module = v(d["standard_test_conditions"]["module"]["p_mp"])
        counts = []
        for row in d["against_shade"]:
            diodes, bare = row["with_bypass_diodes"], row["without_bypass_diodes"]
            counts.append(len(diodes["maxima"]))
            # With diodes the string never gives less than its 17 lit modules, and never less than without diodes.
            self.assertGreaterEqual(v(diodes["largest"]["power"]), 17.0 * module * (1.0 - 1e-6))
            self.assertGreaterEqual(v(diodes["largest"]["power"]), v(bare["largest"]["power"]) - 1e-6)
            self.assertLessEqual(v(diodes["largest"]["power"]), v(row["sum_of_the_module_maxima"]) + 1e-6)
            self.assertEqual(len(bare["maxima"]), 1)
            self.assertLess(v(bare["at_short_circuit"]["voltage_of_the_shaded_module"]), 1e-9)
        # Two maxima over the middle of the range, one at its ends (the plan says so).
        self.assertEqual(counts, [1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 1])
        # An independent search for the largest power of the default case, on the voltage axis.
        best = max(voltage * current for voltage, current, _ in lab.string_curve(500.0, True))
        self.assertAlmostEqual(v(d["shaded_string"]["with_bypass_diodes"]["largest"]["power"]), best, delta=0.5)
        # "Predict first": at 900 W/m2 the largest maximum is the one at which the module takes part.
        light = lab.analyse(shade=900.0)["shaded_string"]["with_bypass_diodes"]
        self.assertGreater(v(light["largest"]["voltage"]), v(light["second"]["voltage"]))
        deep = d["shaded_string"]["with_bypass_diodes"]
        self.assertLess(v(deep["largest"]["voltage"]), v(deep["second"]["voltage"]))

    def test_the_shaded_cell(self):
        cell = lab.analyse()["shaded_cell"]
        self.assertFalse(cell["bypass_diode_conducts"])
        self.assertGreater(v(cell["voltage_of_the_module"]), 0.0)
        self.assertAlmostEqual(v(cell["heat_in_the_shaded_cell"]), -v(cell["voltage_of_the_shaded_cell"]) * v(cell["current_through_the_cells"]))
        dark = lab.shaded_cell(0.0)
        self.assertTrue(dark["bypass_diode_conducts"])
        self.assertAlmostEqual(v(dark["voltage_of_the_module"]), 0.0, places=6)
        self.assertGreater(v(dark["heat_in_the_shaded_cell"]), 30.0 * v(dark["power_of_one_cell_in_full_light"]))

    def test_statements_of_the_lesson(self):
        text, zh = self.text(), self.text(language="zh-CN")
        for phrase in ("Every value is assumed", "breaks down long before", "several bypass diodes"):
            self.assertIn(phrase, text)
        for phrase in ("所有数值均为假设", "击穿", "（英文）"):
            self.assertIn(phrase, zh)

    def test_refusals_and_command_line(self):
        for shade in (-1.0, 1001.0, float("nan"), float("inf")):
            with self.assertRaises(ValueError, msg=str(shade)):
                lab.analyse(shade=shade)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/renewable-energy/re_pv_string_shading.py", ["--shade", "1500"])
        self.assertAlmostEqual(result["standard_test_conditions"]["array"]["p_mp"]["value"], plant.array_point()["p_mp"], places=6)

    def test_power_frames_show_what_the_lab_computes(self):
        rows = []
        for shade in lab.SHADES:
            diodes = lab.analyse(shade=shade)["shaded_string"]["with_bypass_diodes"]
            en, zh = [], []
            for row in (diodes["largest"], diodes["second"]):
                en.append("none" if row is None else f"{kw(v(row['power']))} at {v(row['voltage']):.0f} V")
                zh.append("无" if row is None else f"{v(row['voltage']):.0f} V 处 {kw(v(row['power']))}")
            rows.append({"readouts": {"en": en, "zh-CN": zh}, "drawn": [f"{shade:.0f} W/m²"]})
        self.frames_show("re02-power", [f"{shade:.0f} W/m²" for shade in lab.SHADES], rows)


if __name__ == "__main__":
    unittest.main()
