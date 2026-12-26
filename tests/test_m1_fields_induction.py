"""The lesson on fields, flux and induction: the statements it makes about its numbers hold, its answers are
recomputed, and every frame of the interactive figure shows what the lab computes. The common checks are inherited."""
import re
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v  # noqa: E402

import fields_and_induction as fields_lab  # noqa: E402
import magnetic_circuits as magnetic_lab  # noqa: E402
import m1_fields_induction  # noqa: E402

MU = "\u03bc"
PM = "\u00b1"


class FieldsFluxAndInduction(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "fields-flux-and-induction", "curriculum/foundations/electromagnetism", "f.electromagnetism"
    FIGURES = m1_fields_induction
    GIVEN: list[str] = []
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 10
    INTERACTIVE = ("m1-turns",)

    def quoted(self) -> list[str]:
        d = fields_lab.analyse()
        i, core, at, w = d["inputs"], d["core"], d["core"]["at_the_average_current"], d["two_windings"]
        return [
            f(1e6 * v(i["inductance"]), 0, MU + "H"), f(v(i["voltage"]), 0, "V"), f(1e6 * v(i["half_period"]), 0, MU + "s"),
            f(v(i["current"]), 1, "A"), f(v(i["turns"]), 0), f(1e6 * v(i["area"]), 0, "mm²"), f(1e3 * v(i["path_length"]), 0, "mm"),
            f(v(i["plate_voltage"]), 0, "V"), f(1e6 * v(i["thickness"]), 0, MU + "m"), f(v(i["strength"]) / 1e6, 0, "V/" + MU + "m"),
            f(v(d["electric_field"]["field"]) / 1e6, 0, "V/" + MU + "m"),
            f(1e6 * v(d["flux_linkage"]["swing"]), 0, MU + "V·s"),
            f(1e6 * v(core["permeability_of_free_space"]), 3, MU + "H/m"), f(v(core["relative_permeability"]), 0),
            f(v(at["field_strength"]), 0, "A/m"), f(v(at["flux_density"]), 3, "T"), f(1e3 * v(at["flux_density_in_air"]), 2, "mT"),
            f(1e6 * v(core["swing"]["flux"]), 0, MU + "Wb"), f(1e3 * v(core["swing"]["flux_density"]), 0, "mT"), f(v(core["swing"]["current"]), 1, "A"),
            f(1e6 * v(d["energy"]["from_the_inductance"]), 0, MU + "J"), f(v(w["volts_per_turn"]), 1, "V"),
        ]

    def test_statements_about_the_numbers_hold(self):
        d = fields_lab.analyse()
        i, core = d["inputs"], d["core"]
        # The volt-seconds are the flux linkage, turns times flux; the ripple is that of the converter.
        self.assertAlmostEqual(v(d["flux_linkage"]["swing"]), v(i["turns"]) * v(core["swing"]["flux"]))
        self.assertAlmostEqual(v(core["swing"]["current"]), 0.4)
        self.assertAlmostEqual(v(d["energy"]["from_the_inductance"]), v(d["energy"]["in_the_field_of_the_core"]))
        self.assertTrue(d["electric_field"]["withstands"])
        # The ring has the inductance N^2 mu A / l, and the core gives hundreds of times the flux density of air.
        self.assertAlmostEqual(v(i["turns"]) ** 2 * v(core["permeability"]) * v(i["area"]) / v(i["path_length"]), v(i["inductance"]))
        self.assertGreater(v(core["relative_permeability"]), 100.0)
        # The voltage of a winding has no average: the positive and the negative volt-seconds cancel.
        self.assertAlmostEqual(v(d["flux_linkage"]["positive_volt_seconds"]) + v(d["flux_linkage"]["negative_volt_seconds"]), 0.0)
        # "A real core material would be near its limit": the ring is above the saturation the next lesson assumes.
        self.assertGreater(v(core["at_the_average_current"]["flux_density"]), v(magnetic_lab.analyse()["inputs"]["saturation_flux_density"]))
        # What "Try it" asks to predict: with 40 turns the swing of the flux density is smaller.
        self.assertLess(v(fields_lab.analyse(turns=40)["core"]["swing"]["flux_density"]), v(core["swing"]["flux_density"]))

    def test_the_inductor_is_that_of_the_next_lesson(self):
        d, m = fields_lab.analyse(), magnetic_lab.analyse()
        self.assertEqual(v(m["inputs"]["inductance"]), v(d["inputs"]["inductance"]))
        self.assertAlmostEqual(v(m["inputs"]["ripple"]), v(d["core"]["swing"]["current"]))
        lessons = {row["slug"]: row for row in lesson_checks.catalogue.build()[lesson_checks.catalogue.LESSONS_OUT]["lessons"]}
        self.assertIn(self.SLUG, lessons["magnetic-circuits-and-inductance"]["prerequisites"])
        self.assertIn("capacitors-inductors-and-rc-rl-transients", lessons[self.SLUG]["prerequisites"])
        self.assertEqual(lessons[self.SLUG]["track"], "physics")

    def test_self_check_answers(self):
        answers = [f(400 / 5, 0, "V/" + MU + "m"), f(50 * 0.2 / 0.08, 0, "A/m"), f(1e6 * 0.25 * 80e-6, 0, MU + "Wb"),
                   f(40 * 20, 0, MU + "V·s"), f(24 * 4, 0, MU + "V·s"), f(96 / 12, 0, MU + "Wb"), f(8e-6 / 80e-6, 1, "T"),
                   PM + f(48 * 25 / 100, 0, "V")]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("describes no product", "No AIPE tool is needed for this lesson.")), ("zh-CN", ("不对应任何产品",))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
            # The lessons that build on this one, planned when it was written, are linked, each edition to its own language.
            tail = ".md" if language == "en" else ".zh-CN.md"
            for target in ("magnetics-design/inductor-design-step-by-step", "magnetics-design/core-loss-and-winding-loss",
                           "isolated-and-resonant/transformer-design-for-converters"):
                self.assertIn(f"](../../power-electronics/{target}{tail})", self.text(language=language))

    def test_every_frame_of_the_turns_shows_what_the_lab_computes(self):
        w = fields_lab.analyse()["two_windings"]
        rows = w["against_secondary_turns"]
        data = self.manifest("m1-turns")
        self.assertEqual(len(rows), 7)
        self.assertEqual([step["number"] for step in data["steps"]], [round(v(r["turns"])) for r in rows])
        self.assertEqual(data["steps"][data["default"]]["number"], round(v(w["secondary"]["turns"])))
        primary = f(v(w["primary_turns"]), 0)
        wanted = []
        for row in rows:
            self.assertAlmostEqual(v(row["voltage"]), v(w["primary_voltage"]) * v(row["turns"]) / v(w["primary_turns"]))
            readouts = [f"{v(row['turns']):.0f} : {primary}", PM + f(v(row["voltage"]), 0, "V"), f(v(w["volts_per_turn"]), 1, "V")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts},
                           "drawn": readouts + [PM + f(v(w["primary_voltage"]), 0, "V")]})
        self.frames_show("m1-turns", [f"{v(r['turns']):.0f} turns" for r in rows], wanted)

    def test_no_chinese_text_of_the_manifest_holds_a_latin_word(self):
        # A text built outside the language being written would carry an English word into the Chinese edition.
        found = list(chinese_texts(self.manifest("m1-turns")))
        self.assertGreater(len(found), 20)
        for string in found:
            self.assertIsNone(re.search(r"[A-Za-z]{3,}", string), f"an untranslated word in {string!r}")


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


if __name__ == "__main__":
    unittest.main()
