"""The picture-first lessons on inductor design, core and winding loss, and the transformer in a converter: every
number taught is computed by its lab, the statements the lessons make about those numbers hold, the labs agree with
the switching cell they continue, the English and Chinese editions are in step, the figures are current, safe to
serve and referenced, and the three interactive figures follow their contract."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(ROOT / "labs/foundations"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import inductor_design as inductor_lab  # noqa: E402
import magnetic_losses as loss_lab  # noqa: E402
import magnetics_core as mag  # noqa: E402
import transformer_design as transformer_lab  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v  # noqa: E402
import i1_inductor_design  # noqa: E402
import m1_magnetic_losses  # noqa: E402
import t1_transformer_design  # noqa: E402

checks = lesson_checks.checks
MU, OHM = "\u03bc", "\u03a9"
INDUCTOR, LOSSES, TRANSFORMER = "inductor-design-step-by-step", "core-loss-and-winding-loss", "transformer-design-for-converters"
LESSONS = (INDUCTOR, LOSSES, TRANSFORMER)
FOLDER = {INDUCTOR: "curriculum/power-electronics/magnetics-design", LOSSES: "curriculum/power-electronics/magnetics-design",
          TRANSFORMER: "curriculum/power-electronics/isolated-and-resonant"}
MODULE = {INDUCTOR: "pe.magnetics", LOSSES: "pe.magnetics", TRANSFORMER: "pe.isolated"}
GIVEN = {INDUCTOR: [], LOSSES: [], TRANSFORMER: []}
FOLDER_OF = FOLDER


def text(slug: str, language: str = "en") -> str:
    return (ROOT / FOLDER[slug] / f"{slug}{'.zh-CN' if language == 'zh-CN' else ''}.md").read_text(encoding="utf-8")


def quoted_numbers() -> dict[str, list[str]]:
    d = inductor_lab.analyse()
    chk, core = d["checks"], d["core"]
    lesson_inductor = [
        f(1e6 * v(d["inputs"]["inductance"]), 0, MU + "H"), f(v(d["inputs"]["current"]), 1, "A"), f(v(d["inputs"]["ripple"]), 1, "A"),
        f(1e6 * v(core["area"]), 0, "mm\u00b2"), f(v(core["design_flux_density"]), 2, "T"), f(v(d["requirement"]["peak_current"]), 1, "A"),
        f(d["steps"]["turns"]["value"], 0), f(1e3 * v(d["steps"]["gap"]["value"]), 2, "mm"), f(v(chk["saturation_current"]), 2, "A"),
        f(1e3 * v(d["steps"]["wire"]["diameter"]), 2, "mm"), f(100 * v(chk["window_fill"]), 0, "%"),
        f(1e3 * v(chk["winding_resistance"]), 0, "m" + OHM), f(v(chk["copper_loss"]), 2, "W"), f(v(chk["temperature_rise_from_copper_loss"]), 1, "K"),
        f(1e3 * v(core["path"]), 0, "mm"), f(v(core["relative_permeability"]), 0), f(v(core["saturation_flux_density"]), 2, "T"),
        f(1e3 * v(core["window_height"]), 0, "mm"), f(1e3 * v(core["window_width"]), 1, "mm"), f(1e3 * v(core["mean_turn"]), 0, "mm"),
        f(v(chk["thermal_resistance"]), 0, "K/W"),
    ]
    m = loss_lab.analyse()
    core_loss, winding, budget = m["core_loss"], m["winding"], m["budget"]
    duty = {round(v(r["duty"]), 1): v(r["triangle_over_sine"]) for r in core_loss["against_duty"]}
    wire = next(r for r in m["against_diameter"] if abs(v(r["diameter"]) - 0.8e-3) < 1e-12)
    lesson_losses = [
        f(v(m["material"]["alpha"]), 1), f(v(m["material"]["beta"]), 1), f(v(core_loss["doubling_the_flux_density_multiplies_by"]), 2),
        f(v(core_loss["doubling_the_frequency_multiplies_by"]), 2), f(duty[0.5], 2), f(duty[0.1], 2),
        f(v(m["inputs"]["frequency"]) / 1e3, 0, "kHz"), f(1e3 * v(winding["skin_depth"]), 2, "mm"), f(v(m["inputs"]["ac_current"]), 1, "A"),
        f(m["inputs"]["turns"], 0), f(1e3 * v(winding["wire_diameter"]), 2, "mm"), f(1e3 * v(winding["dc_resistance"]), 0, "m" + OHM),
        f(v(m["inputs"]["average_current"]), 1, "A"), f(v(m["inputs"]["ripple"]), 1, "A"),
        f(1e3 * v(core_loss["flux_swing_amplitude"]), 1, "mT"), f(v(core_loss["loss_density"]) / 1e3, 2, "kW/m\u00b3"),
        f(1e6 * v(core_loss["volume"]), 1, "cm\u00b3"), f(1e3 * v(core_loss["loss"]), 1, "mW"), f(v(winding["ripple_rms"]), 3, "A"),
        f(1e3 * v(winding["loss_of_the_ripple"]), 1, "mW"), f(1e3 * v(winding["loss_of_the_average_current"]), 0, "mW"),
        f(v(budget["total"]), 2, "W"), f(v(budget["temperature_rise"]), 1, "K"), f(1e3 * v(wire["diameter"]), 1, "mm"),
        f(100.0, 0, "\u00b0C"), f(v(m["material"]["loss_density_at_the_reference"]) / 1e3, 0, "kW/m\u00b3"),
        f(1e3 * v(m["material"]["reference_flux_density"]), 0, "mT"),
    ]
    t = transformer_lab.analyse()
    des, cur = t["design"], t["currents"]
    lesson_transformer = [
        f(v(t["inputs"]["primary_voltage"]), 0, "V"), f(v(t["inputs"]["frequency"]) / 1e3, 0, "kHz"), f(v(t["inputs"]["secondary_voltage"]), 0, "V"),
        f(v(t["inputs"]["power"]), 0, "W"), f(des["primary_turns"], 0), f(1e3 * v(des["peak_flux_density"]), 0, "mT"),
        f(1e6 * v(des["magnetising_inductance"]), 0, MU + "H"), f(v(cur["magnetising_peak"]), 2, "A"), f(v(cur["load_seen_from_the_primary"]), 2, "A"),
        f(v(des["core_loss"]), 2, "W"), f(v(des["copper_loss"]), 2, "W"), f(v(des["total_loss"]), 2, "W"), f(v(des["temperature_rise"]), 1, "K"),
        f(1e6 * v(des["leakage_inductance"]), 2, MU + "H"),
    ]
    return dict(zip(LESSONS, (lesson_inductor, lesson_losses, lesson_transformer)))


class WorkedExampleNumbers(unittest.TestCase):
    def test_statements_about_the_inductor_hold(self):
        d = inductor_lab.analyse()
        chk, core = d["checks"], mag.CORE
        turns, gap = d["steps"]["turns"]["value"], v(d["steps"]["gap"]["value"])
        # The turns are the least that keep the peak current at the design limit; the gap returns the inductance.
        self.assertGreater(150e-6 * 2.7 / ((turns - 1) * core.area), core.b_design)
        self.assertLessEqual(v(chk["peak_flux_density"]), core.b_design + 1e-12)
        self.assertAlmostEqual(turns * turns / (core.reluctance() + gap / (mag.MU0 * core.area)), 150e-6, places=12)
        # "The energy sits mostly in the gap"; "an ungapped core gives far too much inductance".
        self.assertGreater(v(chk["share_of_the_energy_in_the_gap"]), 0.85)
        self.assertGreater(turns * turns * v(d["core"]["inductance_factor_without_gap"]), 5 * 150e-6)
        # A wider gap lowers the inductance and raises the saturation current in the same measure.
        rows = d["against_gap"]
        for a, b in zip(rows, rows[1:]):
            self.assertLess(v(b["inductance"]), v(a["inductance"]))
            self.assertGreater(v(b["saturation_current"]), v(a["saturation_current"]))
            self.assertAlmostEqual(v(a["inductance"]) * v(a["saturation_current"]), v(b["inductance"]) * v(b["saturation_current"]), places=12)
        # The wire is sized by the RMS current; two layers; beyond saturation the current peaks in the same period.
        self.assertAlmostEqual(v(d["steps"]["wire"]["copper_area"]), v(d["requirement"]["rms_current"]) / 5e6, places=15)
        self.assertEqual(chk["layers"], 2)
        sat = d["saturation"]
        self.assertGreater(v(sat["load_current"]), v(sat["saturation_current"]) - 0.5 * 0.4)
        self.assertGreater(v(sat["peak_current"]), 2.0 * v(sat["peak_current_without_saturation"]))
        # "Predict first": at 3.5 A the turns, the gap and the copper loss all rise.
        more = inductor_lab.analyse(current=3.5)
        self.assertGreater(more["steps"]["turns"]["value"], turns)
        self.assertGreater(v(more["steps"]["gap"]["value"]), gap)
        self.assertGreater(v(more["checks"]["copper_loss"]), v(chk["copper_loss"]))

    def test_statements_about_the_losses_hold(self):
        m = loss_lab.analyse()
        core = mag.CORE
        self.assertAlmostEqual(v(m["core_loss"]["doubling_the_flux_density_multiplies_by"]), 2.0 ** 2.5, places=12)
        self.assertAlmostEqual(v(m["core_loss"]["doubling_the_frequency_multiplies_by"]), 2.0 ** 1.4, places=12)
        # A symmetrical triangle loses a little less than the sine; a fast rise loses more.
        ratios = [v(r["triangle_over_sine"]) for r in m["core_loss"]["against_duty"]]
        self.assertEqual(ratios, sorted(ratios, reverse=True))
        self.assertLess(ratios[-1], 1.0)
        self.assertGreater(ratios[0], 1.0)
        # The skin depth is less than the radius of the wire, and the closed form of the lesson gives it.
        self.assertAlmostEqual(v(m["winding"]["skin_depth"]), math.sqrt(mag.RHO_COPPER / (math.pi * 100e3 * mag.MU0)), places=12)
        self.assertLess(v(m["winding"]["skin_depth"]), v(m["winding"]["wire_diameter"]) / 2.0)
        # A best diameter exists for a purely alternating current, of the order of the skin depth; DC loss only falls.
        rows = m["against_diameter"]
        losses = [v(r["loss"]) for r in rows]
        best = losses.index(min(losses))
        self.assertTrue(0 < best < len(rows) - 1)
        # "A thicker wire then loses more": every thicker wire of the sweep loses more than the best one.
        self.assertTrue(all(x > 1.1 * losses[best] for x in losses[best + 1:]))
        # The designed wire and the sweep use one layout: the factor of the 0.8 mm row is that of the designed 0.80 mm wire.
        self.assertAlmostEqual(v(rows[5]["ac_factor"]), v(m["winding"]["ac_factor"]), delta=0.05)
        self.assertLess(v(rows[best]["thickness_in_skin_depths"]), 2.0)
        self.assertGreater(v(rows[best]["thickness_in_skin_depths"]), 0.5)
        dc = [v(r["loss_at_dc"]) for r in rows]
        self.assertEqual(dc, sorted(dc, reverse=True))
        factors = [v(r["ac_factor"]) for r in rows]
        self.assertEqual(factors, sorted(factors))
        # The inductor's loss is almost all direct-current copper loss; the parts add up.
        b = m["budget"]
        self.assertGreater(v(b["copper_average_current"]), 0.95 * v(b["total"]))
        self.assertAlmostEqual(v(b["copper_average_current"]) + v(b["copper_ripple"]) + v(b["core"]), v(b["total"]), places=12)
        self.assertAlmostEqual(v(b["total"]) * core.r_thermal, v(b["temperature_rise"]), places=12)
        # "Predict first": at 400 kHz, with a quarter of the ripple, the core loss falls.
        fast = loss_lab.analyse(frequency=400e3)
        self.assertAlmostEqual(v(fast["inputs"]["ripple"]), 0.1, places=12)
        self.assertLess(v(fast["core_loss"]["loss"]), v(m["core_loss"]["loss"]))

    def test_statements_about_the_transformer_hold(self):
        t = transformer_lab.analyse()
        des, core = t["design"], mag.CORE
        # The formulas of the lesson: flux density, magnetising current, leakage inductance.
        self.assertAlmostEqual(v(des["peak_flux_density"]), 24.0 / (4 * 14 * core.area * 100e3), places=12)
        self.assertAlmostEqual(v(t["currents"]["magnetising_peak"]), 24.0 / (4 * v(des["magnetising_inductance"]) * 100e3), places=12)
        w = t["window"]
        closed = mag.MU0 * 196 * core.mean_turn / core.window_height * (v(w["spacing"]) + (v(w["primary_thickness"]) + v(w["secondary_thickness"])) / 3.0)
        self.assertAlmostEqual(v(des["leakage_inductance"]), closed, places=15)
        self.assertAlmostEqual(v(t["model_elements"]["leakage_by_field_energy"]), closed, delta=1e-4 * closed)
        self.assertEqual(des["secondary_turns"] * 2, des["primary_turns"])
        # Core loss falls and copper loss rises with the turns; the total is lowest where they are of similar size, and flat.
        rows = t["against_turns"]
        for a, b in zip(rows, rows[1:]):
            self.assertLess(v(b["core_loss"]), v(a["core_loss"]))
            self.assertGreater(v(b["copper_loss"]), v(a["copper_loss"]))
            self.assertGreater(v(b["leakage_inductance"]), v(a["leakage_inductance"]))
        totals = [v(r["total_loss"]) for r in rows]
        best = rows[totals.index(min(totals))]
        self.assertTrue(0.6 < v(best["core_loss"]) / v(best["copper_loss"]) < 1.6)
        self.assertLess(sorted(totals)[1] / min(totals), 1.06)
        # The worked example is the design at that minimum.
        self.assertEqual(best["primary_turns"], des["primary_turns"])
        self.assertAlmostEqual(v(best["total_loss"]), v(des["total_loss"]), places=12)
        # The copper loss counts the harmonics of the square-wave current: more than the fundamental alone would give.
        for w in des["windings"].values():
            self.assertGreater(v(w["ac_factor"]), 1.2)
        # Loss, not saturation, limits the flux density: no row saturates, and the magnetising current is small.
        self.assertFalse(any(r["saturates"] for r in rows))
        # Every row of the curve is a transformer that fits into the window, as is every row against the spacing.
        for n in transformer_lab.TURNS:
            transformer_lab.analyse(primary_turns=n)
        for spacing in transformer_lab.SPACINGS:
            transformer_lab.analyse(spacing=spacing)
        self.assertLess(v(t["currents"]["magnetising_peak"]), 0.2 * v(t["currents"]["load_seen_from_the_primary"]))
        spacings = [v(r["leakage_inductance"]) for r in t["against_spacing"]]
        self.assertEqual(spacings, sorted(spacings))

    def test_one_design_runs_through_the_modules(self):
        # The inductor is the 150 uH of the switching cell with its current and ripple; the loss lab continues the
        # design lab; the transformer stands on the same core and carries the cell's power.
        import switching_cell  # noqa: E402
        cell = switching_cell.analyse()
        d = inductor_lab.analyse()
        self.assertEqual(d["switching_cell"]["inductance"], cell["inputs"]["inductance"])
        self.assertAlmostEqual(v(d["inputs"]["current"]), v(d["switching_cell"]["inductor_current"]), places=12)
        self.assertAlmostEqual(v(d["inputs"]["ripple"]), v(d["switching_cell"]["inductor_ripple"]), places=12)
        self.assertAlmostEqual(v(d["requirement"]["peak_current"]), v(d["switching_cell"]["inductor_current_max"]), places=12)
        m = loss_lab.analyse()
        self.assertEqual(m["inputs"]["turns"], d["steps"]["turns"]["value"])
        self.assertAlmostEqual(v(m["winding"]["dc_resistance"]), v(d["checks"]["winding_resistance"]), places=15)
        self.assertAlmostEqual(v(m["core_loss"]["flux_swing_amplitude"]), v(d["checks"]["flux_swing_amplitude"]), places=15)
        t = transformer_lab.analyse()
        self.assertAlmostEqual(v(t["inputs"]["power"]), v(t["inputs"]["secondary_voltage"]) * v(d["inputs"]["current"]), places=12)
        twelve = next(r for r in t["against_turns"] if r["primary_turns"] == 12)     # 12 turns swing the flux by 100 mT
        self.assertAlmostEqual(v(twelve["core_loss"]), v(m["core_loss"]["with_a_swing_of_100_mT"]["loss_triangle"]), places=12)

    def test_the_inductor_is_the_one_the_foundations_lesson_sketched(self):
        # Same core, same turns, same gap and the same peak flux density as labs/foundations/magnetic_circuits.py,
        # once that lab is in the tree (it arrives with the Foundations lessons).
        path = ROOT / "labs/foundations/magnetic_circuits.py"
        d, core = inductor_lab.analyse(), mag.CORE
        self.assertEqual((core.area, core.path, core.mu_r, core.b_sat), (50e-6, 0.08, 2000.0, 0.35))
        self.assertEqual(d["steps"]["turns"]["value"], 30)
        self.assertAlmostEqual(v(d["checks"]["peak_flux_density"]), 0.27, places=12)
        if not path.is_file():
            self.skipTest("labs/foundations/magnetic_circuits.py is not in this tree yet")
        import magnetic_circuits  # noqa: E402
        sketch = magnetic_circuits.analyse()
        self.assertEqual(v(sketch["inputs"]["turns"]), d["steps"]["turns"]["value"])
        for key, mine in (("area", core.area), ("path_length", core.path), ("relative_permeability", core.mu_r), ("saturation_flux_density", core.b_sat)):
            self.assertEqual(v(sketch["inputs"][key]), mine, key)
        self.assertAlmostEqual(v(sketch["design"]["peak_flux_density"]), v(d["checks"]["peak_flux_density"]), places=12)
        self.assertAlmostEqual(v(sketch["design"]["gap_length"]), v(d["steps"]["gap"]["value"]), places=12)

    def test_the_tool_comparison_agrees_when_the_tool_is_installed(self):
        section = loss_lab.analyse()["aipe_magnetics_design"]
        if section["available"]:
            self.assertTrue(section["agree"], section)
            self.assertLess(v(section["largest_relative_difference"]), 1e-6)
        else:
            self.assertIn("aipe_magnetics_design", section["skipped"])

    def test_self_check_answers(self):
        answers = {
            INDUCTOR: [f(200e-6 * 5 / (0.25 * 100e-6), 0), f(4e-7 * math.pi * 100e-6 * 1600 / 200e-6 * 1e3, 2, "mm"), f(5 * 0.35 / 0.25, 1, "A")],
            LOSSES: [f(0.5 ** 2.5, 3), f(2 ** 1.4, 3), f(2 ** 1.4 * 0.5 ** 2.5, 3), f(0.24 / 2, 2, "mm"), f(9 * 0.05, 2, "W"), f(0.25 * 4 * 0.05, 2, "W"),
                     f(9 * 0.05 + 0.25 * 4 * 0.05, 2, "W")],
            TRANSFORMER: [f(48 / (4 * 0.15 * 100e-6 * 50e3), 0), f(48 / (4 * 1.6e-3 * 50e3), 2, "A"), f(8 / 4, 0, "A"), f(2 * 4, 0, MU + "H")],
        }
        for slug, strings in answers.items():
            for language in ("en", "zh-CN"):
                body = text(slug, language).partition("<details>")[2]
                for string in strings:
                    self.assertIn(string, body, f"{slug} ({language}): the answers do not hold {string!r}")


class Registration(unittest.TestCase):
    def test_the_lessons_follow_each_other(self):
        lessons = {row["slug"]: row for row in checks.catalogue.build()[checks.catalogue.LESSONS_OUT]["lessons"]}
        # `next` is the reading order of the map: layout and EMI stand before the inductor, simulation and the rectifiers
        # between the losses and the transformer, which builds on the losses by its prerequisites.
        chain = ["grounding-and-shielding", INDUCTOR, LOSSES, "switching-simulation-with-ngspice"]
        for before, after in zip(chain, chain[1:]):
            self.assertIn(after, lessons[before]["next"], f"{before} does not lead to {after}")
        self.assertIn(LOSSES, lessons[TRANSFORMER]["prerequisites"])
        self.assertIn("magnetic-circuits-and-inductance", lessons[INDUCTOR]["prerequisites"])

    def test_every_lesson_says_what_kind_of_result_it_gives(self):
        for slug in LESSONS:
            self.assertIn("not a measurement", text(slug), slug)
            self.assertIn("不是测量值", text(slug, "zh-CN"), slug)
            self.assertIn("describe", text(slug), slug)
            self.assertIn("no product", text(slug), slug)
            self.assertIn("不代表任何产品", text(slug, "zh-CN"), slug)

    def test_no_maker_no_product_and_no_material_grade_is_named(self):
        for slug in LESSONS:
            for language in ("en", "zh-CN"):
                self.assertNotRegex(text(slug, language), r"(?i)\btdk\b|epcos|ferroxcube|magnetics inc|fair-rite|\bN87\b|\b3C9\d\b|\bN49\b|\bPC\d\d\b|\bETD ?\d|\bE ?\d\d/", slug)


class FigureDetails(unittest.TestCase):
    def test_the_windows_are_drawn_to_scale(self):
        # Every wire of the two window drawings lies inside the window, and the inductor shows all its turns.
        import re
        content = (ROOT / i1_inductor_design.OUT / "i1-window.svg").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"<circle ", content)), inductor_lab.analyse()["steps"]["turns"]["value"] + 1)   # and one legend dot
        content = (ROOT / i1_inductor_design.OUT / "t1-window.svg").read_text(encoding="utf-8")
        design = transformer_lab.analyse()["design"]
        self.assertEqual(len(re.findall(r"<circle ", content)), design["primary_turns"] + design["secondary_turns"] + 2)


class InductorDesign(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = INDUCTOR, FOLDER_OF[INDUCTOR], "pe.magnetics"
    FIGURES, GIVEN, LEAST_DELIMITERS, LEAST_QUOTED, INTERACTIVE = i1_inductor_design, GIVEN[INDUCTOR], 8, 5, ('i1-gap',)

    def quoted(self):
        return quoted_numbers()[INDUCTOR]

    def test_gap_frames_show_what_the_lab_computes(self):
        rows = []
        for row in inductor_lab.analyse()["against_gap"]:
            wanted = [f"{1e6 * v(row['inductance']):.0f} {MU}H", f"{v(row['saturation_current']):.2f} A", f"{1e3 * v(row['energy_at_saturation']):.2f} mJ"]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("i1-gap", [f"{1e3 * g:.2f} mm" for g in i1_inductor_design.GAP_STEPS], rows)
        # The default frame is the designed gap, which returns the inductance asked for.
        manifest = self.manifest("i1-gap")
        self.assertEqual(manifest["steps"][manifest["default"]]["readouts"][0]["value"]["en"], f"150 {MU}H")


class MagneticLosses(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = LOSSES, FOLDER_OF[LOSSES], "pe.magnetics"
    FIGURES, GIVEN, LEAST_DELIMITERS, LEAST_QUOTED, INTERACTIVE = m1_magnetic_losses, GIVEN[LOSSES], 8, 5, ('m1-diameter',)

    def quoted(self):
        return quoted_numbers()[LOSSES]

    def test_diameter_frames_show_what_the_lab_computes(self):
        rows = []
        for row in loss_lab.analyse()["against_diameter"]:
            wanted = [f"{1e3 * v(row['dc_resistance']):.0f} m{OHM}", f"{v(row['ac_factor']):.2f}", f"{v(row['loss']):.2f} W"]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("m1-diameter", [f"{1e3 * d:.1f} mm" for d in loss_lab.DIAMETERS], rows)


class TransformerDesign(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = TRANSFORMER, FOLDER_OF[TRANSFORMER], "pe.isolated"
    FIGURES, GIVEN, LEAST_DELIMITERS, LEAST_QUOTED, INTERACTIVE = t1_transformer_design, GIVEN[TRANSFORMER], 8, 5, ('t1-turns',)

    def quoted(self):
        return quoted_numbers()[TRANSFORMER]

    def test_turns_frames_show_what_the_lab_computes(self):
        rows = []
        for row in transformer_lab.analyse()["against_turns"]:
            wanted = [f"{1e3 * v(row['peak_flux_density']):.0f} mT", f"{v(row['core_loss']):.2f} W", f"{v(row['copper_loss']):.2f} W"]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted + [f"{v(row['total_loss']):.2f} W"]})
        self.frames_show("t1-turns", [f"{n} turns" for n in transformer_lab.TURNS], rows)


if __name__ == "__main__":
    unittest.main()
