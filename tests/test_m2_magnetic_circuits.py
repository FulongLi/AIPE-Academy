"""The lesson on magnetic circuits, inductance and saturation: the statements it makes about its numbers hold, its
answers are recomputed, and every frame of the interactive figure shows what the lab computes. The common checks are
inherited."""
import math
import re
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v  # noqa: E402

import magnetic_circuits as magnetic_lab  # noqa: E402
import m2_magnetic_circuits  # noqa: E402

MU = "\u03bc"
MU_0 = 4e-7 * math.pi


def chinese_texts(node):
    """Every Chinese text of a manifest."""
    if isinstance(node, dict):
        if isinstance(node.get("zh-CN"), str):
            yield node["zh-CN"]
        for value in node.values():
            yield from chinese_texts(value)
    elif isinstance(node, list):
        for value in node:
            yield from chinese_texts(value)


class MagneticCircuitsAndInductance(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "magnetic-circuits-and-inductance", "curriculum/foundations/electromagnetism", "f.magnetism"
    FIGURES = m2_magnetic_circuits
    GIVEN: list[str] = []
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 10
    INTERACTIVE = ("m2-gap",)

    def quoted(self) -> list[str]:
        m = magnetic_lab.analyse()
        j, design, s = m["inputs"], m["design"], m["saturation"]
        stop = s["under_constant_voltage"]["stop"]
        return [
            f(1e6 * v(j["inductance"]), 0, MU + "H"), f(v(design["peak_current"]), 1, "A"), f(1e6 * v(j["area"]), 0, "mm²"),
            f(1e3 * v(j["path_length"]), 0, "mm"), f(v(j["relative_permeability"]), 0), f(v(j["saturation_flux_density"]), 2, "T"),
            f(v(j["voltage"]), 0, "V"), f(v(design["least_turns"]), 1), f(v(design["turns"]), 0),
            f(v(design["reluctance_needed"]) / 1e6, 2, "MA/Wb"), f(v(design["core_reluctance"]) / 1e6, 2, "MA/Wb"),
            f(v(design["gap_reluctance"]) / 1e6, 2, "MA/Wb"), f(1e3 * v(design["gap_length"]), 2, "mm"),
            f(v(design["peak_flux_density"]), 2, "T"), f(100 * v(m["energy"]["share_in_the_gap"]), 0, "%"),
            f(1e6 * v(design["without_a_gap"]["inductance"]), 0, MU + "H"), f(v(design["without_a_gap"]["current_at_saturation"]), 2, "A"),
            f(1e6 * v(s["at_the_peak_current"]["inductance"]), 0, MU + "H"), f(1e6 * v(s["inductance_halved"]["inductance"]), 0, MU + "H"),
            f(v(s["inductance_halved"]["current"]), 2, "A"), f(1e6 * v(s["saturated_inductance"]), 1, MU + "H"),
            f(v(stop["current"]), 0, "A"), f(v(stop["linear_current"]), 1, "A"),
        ]

    def test_statements_about_the_numbers_hold(self):
        m = magnetic_lab.analyse()
        j, design, s = m["inputs"], m["design"], m["saturation"]
        # The peak current is that of the converter; 30 turns are above the least number; the gap dominates.
        self.assertAlmostEqual(v(design["peak_current"]), 2.5 + 0.4 / 2)
        self.assertGreater(v(design["turns"]), v(design["least_turns"]))
        self.assertGreater(v(design["gap_to_core_reluctance"]), 8.0)
        self.assertAlmostEqual(v(m["energy"]["share_in_the_gap"]), v(design["gap_share_of_the_reluctance"]))
        self.assertTrue(design["below_saturation"])
        # Saturation: the inductance sags before the limit, is halved above the peak current, and ends at what the
        # path would have with the permeability of air ("the core then guides the flux no better than air").
        self.assertLess(v(s["at_the_peak_current"]["inductance"]), v(j["inductance"]))
        self.assertLess(v(s["at_the_peak_current"]["flux_density"]), v(j["saturation_flux_density"]))
        self.assertGreater(v(s["inductance_halved"]["current"]), v(design["peak_current"]))
        self.assertAlmostEqual(v(s["saturated_inductance"]),
                               v(design["turns"]) ** 2 * MU_0 * v(j["area"]) / (v(j["path_length"]) + v(design["gap_length"])))
        stop = s["under_constant_voltage"]["stop"]
        self.assertAlmostEqual(v(stop["stepped_current"]), v(stop["current"]), delta=1e-3)
        # "Inductance" in the saturation section is the slope of the flux linkage, which is below flux linkage per ampere.
        at = s["at_the_peak_current"]
        linkage_per_ampere = v(design["turns"]) * v(j["area"]) * v(at["flux_density"]) / v(at["current"])
        self.assertLess(v(at["inductance"]), linkage_per_ampere)
        # What "Try it" asks to predict: with 24 turns the gap is shorter and little margin is left.
        fewer = magnetic_lab.analyse(turns=24)["design"]
        self.assertLess(v(fewer["gap_length"]), v(design["gap_length"]))
        self.assertLess(v(fewer["margin_to_saturation"]), 0.02)

    def test_the_lesson_follows_the_one_on_fields(self):
        lessons = {row["slug"]: row for row in lesson_checks.catalogue.build()[lesson_checks.catalogue.LESSONS_OUT]["lessons"]}
        self.assertIn("fields-flux-and-induction", lessons[self.SLUG]["prerequisites"])
        self.assertIn("capacitors-inductors-and-rc-rl-transients", lessons[self.SLUG]["prerequisites"])
        self.assertEqual(lessons[self.SLUG]["track"], "magnetism-and-measurement")

    def test_self_check_answers(self):
        answers = [f(0.06 / (1500 * MU_0 * 40e-6) / 1e6, 2, "MA/Wb"), f(0.5e-3 / (MU_0 * 40e-6) / 1e6, 2, "MA/Wb"),
                   f(1e6 * 20 ** 2 / 4e6, 0, MU + "H"), f(100e-6 * 3 / (20 * 40e-6), 3, "T"), f(100e-6 * 3 / (25 * 40e-6), 2, "T"),
                   f(1e6 * MU_0, 3, MU + "H/m")]
        self.assertGreater(0.5e-3 / (MU_0 * 40e-6) / (0.06 / (1500 * MU_0 * 40e-6)), 12.0)
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("describes no product", "No AIPE tool is needed for this lesson.")), ("zh-CN", ("不对应任何产品",))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
            # The two lessons that treat what this model leaves out are linked, each edition to its own language.
            tail = ".md" if language == "en" else ".zh-CN.md"
            for target in ("inductor-design-step-by-step", "core-loss-and-winding-loss"):
                self.assertIn(f"](../../power-electronics/magnetics-design/{target}{tail})", self.text(language=language))
        # The sketch of the core says of itself that its gap is not to scale.
        outputs = self.outputs()
        self.assertIn("drawn far wider than it is", outputs[f"{self.FIGURES.OUT}/m2-gapped-core.svg"])
        self.assertIn("比实际宽得多", outputs[f"{self.FIGURES.OUT}/m2-gapped-core.zh-CN.svg"])

    def test_every_frame_of_the_gap_shows_what_the_lab_computes(self):
        m = magnetic_lab.analyse()
        rows = m["against_gap"]
        data = self.manifest("m2-gap")
        self.assertEqual(len(rows), 7)
        # The default step is the gap the design asks for.
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], f(1e3 * v(m["design"]["gap_length"]), 2, "mm"))
        wanted = []
        for step, row in zip(data["steps"], rows):
            readouts = [f(1e6 * v(row["inductance"]), 0, MU + "H"), f(v(row["peak_flux_density"]), 2, "T"),
                        f(v(row["margin_to_saturation"]), 2, "T", sign=True)]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": readouts + [f(1e3 * v(row["gap"]), 2, "mm")]})
            self.assertAlmostEqual(step["number"], 1e3 * v(row["gap"]), places=4)
            self.assertEqual("below" in step["alt"]["en"], row["below_saturation"])
            self.assertIn("低于" if row["below_saturation"] else "高于", step["alt"]["zh-CN"])
            self.assertNotIn("高于" if row["below_saturation"] else "低于", step["alt"]["zh-CN"])
        self.frames_show("m2-gap", [f(1e3 * v(r["gap"]), 2, "mm") for r in rows], wanted)
        # Only the designed gap gives the inductance wanted, and a shorter gap saturates the core at the peak current.
        self.assertEqual([r["below_saturation"] for r in rows], [False, False, False, True, True, True, True])

    def test_no_chinese_text_of_the_manifest_holds_a_latin_word(self):
        # A text built outside the language being written would carry an English word ("above") into the Chinese edition.
        found = list(chinese_texts(self.manifest("m2-gap")))
        self.assertGreater(len(found), 20)
        for string in found:
            self.assertIsNone(re.search(r"[A-Za-z]{3,}", string), f"an untranslated word in {string!r}")


if __name__ == "__main__":
    unittest.main()
