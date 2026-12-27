"""The picture-first Foundations lessons and the lesson on the switching cell: every number taught is computed by its
lab, the statements the lessons make about those numbers hold, the English and Chinese editions are in step, the
figures are current, safe to serve and referenced, and the interactive figures follow their contract."""
import json
import math
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/foundations"))
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import periodic_waveforms as waves_lab  # noqa: E402
import phasors_ac_power as phasor_lab  # noqa: E402
import rates_and_areas as rates_lab  # noqa: E402
import storage_transients as storage_lab  # noqa: E402
import switching_cell as cell_lab  # noqa: E402
import build_cell_figures as cell_figures  # noqa: E402
import build_foundation_figures as figures  # noqa: E402
import interactive_figures as interactive  # noqa: E402
import visual_lesson_checks as checks  # noqa: E402

f = checks.f
MU = "\u03bc"
FOLDERS = {
    "rates-areas-and-first-order-equations": "curriculum/foundations/mathematics",
    "capacitors-inductors-and-rc-rl-transients": "curriculum/foundations/circuits",
    "periodic-waveforms-average-rms-and-harmonics": "curriculum/foundations/circuits",
    "phasors-impedance-and-ac-power": "curriculum/foundations/circuits",
    "switching-cells-and-steady-state-balance": "curriculum/power-electronics/dc-dc-conversion",
}
LESSONS = tuple(FOLDERS)
MODULES = dict(zip(LESSONS, ("f.calculus", "f.dynamics", "f.ac", "f.ac", "pe.topologies")))
CELL = LESSONS[4]
# What a lesson states and does not compute: round figures and the names of harmonics. Everything else a lesson
# teaches with must be a value of quoted_numbers().
GIVEN = dict(zip(LESSONS, ([], [], [], [], [])))


def text(slug: str, language: str = "en") -> str:
    return (ROOT / FOLDERS[slug] / f"{slug}{'.zh-CN' if language == 'zh-CN' else ''}.md").read_text(encoding="utf-8")


def v(quantity: dict) -> float:
    return quantity["value"]


def quoted_numbers() -> dict[str, list[str]]:
    """For each lesson: what its lab computes now, formatted as the lessons print it. A lesson quotes some of these
    and its lab prints them all; no other computed number may appear in the lesson."""
    rates = rates_lab.analyse()
    w, first = rates["waveform"], rates["first_order"]
    pieces = {p["name"]: p for p in w["pieces"]}
    lesson_1 = [
        f(v(pieces["rise"]["slope"]), 0, "A/s"), f(v(pieces["fall"]["slope"]), 0, "A/s"),
        *[f(1e3 * v(p["area"]), 0, "mC") for p in w["pieces"]], f(1e3 * v(w["charge"]), 0, "mC"), f(1e3 * v(w["duration"]), 0, "ms"),
        f(v(w["average"]), 1, "A"), f(v(first["distance_at_start"]), 0, "K"), f(-v(first["rate_at_start"]), 2, "K/s"),
        f(v(first["after_one_time_constant"]), 1, "°C"), f(v(first["after_three_time_constants"]), 1, "°C"),
        f(v(first["after_five_time_constants"]), 1, "°C"), f(100 * v(first["share_covered_after_one_time_constant"]), 0, "%"),
        f(v(first["stepped"]["ten_steps"]), 1, "°C"), f(-v(first["stepped"]["ten_steps_error"]), 1, "K"),
        f(v(rates["inputs"]["time_constant"]), 0, "s"), f(v(rates["inputs"]["time_constant"]) / 10, 0, "s"),
        f(v(rates["inputs"]["start"]), 0, "°C"), f(v(rates["inputs"]["end"]), 0, "°C"),
    ]
    storage = storage_lab.analyse()
    off = storage_lab.analyse(share=0.6)["balance"]
    rc, rl, bal = storage["rc_step"], storage["rl_step"], storage["balance"]
    lesson_2 = [
        f(1e6 * v(storage["inputs"]["capacitance"]), 0, MU + "F"), f(1e6 * v(storage["inputs"]["inductance"]), 0, MU + "H"),
        f(v(storage["inputs"]["voltage"]), 0, "V"), f(v(storage["inputs"]["resistance"]), 1, "Ω"), f(v(storage["inputs"]["current"]), 1, "A"),
        f(v(storage["inductor"]["slope_for_the_voltage"]) / 1e6, 2, "A/" + MU + "s"), f(v(storage["inductor"]["rise_in_the_positive_part"]), 1, "A"),
        f(1e3 * v(rc["time_constant"]), 2, "ms"), f(v(rc["current_at_start"]), 1, "A"), f(v(rc["after_one_time_constant"]), 2, "V"),
        f(1e6 * v(rl["time_constant"]), 2, MU + "s"), f(v(rl["final_current"]), 1, "A"), f(v(rl["after_one_time_constant"]), 2, "A"),
        f(1e6 * v(bal["positive_part"]["volt_seconds"]), 0, MU + "V·s"), f(v(off["change_of_current_per_period"]), 2, "A"),
    ]
    waves = waves_lab.analyse()
    rect, current = waves["rectangle"], waves["current"]
    lesson_3 = [
        f(v(waves["inputs"]["high"]), 0, "V"), f(1e6 * v(waves["inputs"]["period"]), 0, MU + "s"), f(v(waves["inputs"]["duty"]), 1),
        f(v(waves["inputs"]["dc_current"]), 1, "A"), f(v(waves["inputs"]["ripple_peak_to_peak"]), 1, "A"),
        f(v(rect["average"]), 0, "V"), f(v(rect["rms"]), 2, "V"), f(v(rect["rms_of_the_alternating_part"]), 0, "V"),
        f(v(current["ripple_rms"]), 3, "A"), f(v(current["rms"]), 3, "A"),
        f(v(current["while_the_rectangle_is_high"]["average"]), 2, "A"), f(v(current["while_the_rectangle_is_high"]["rms"]), 2, "A"),
        f(v(waves["inputs"]["frequency"]) / 1e3, 0, "kHz"), f(v(rect["fundamental_peak"]), 2, "V"), f(v(rect["harmonics"][2]["peak"]), 2, "V"),
    ]
    phasors = phasor_lab.analyse()
    phase, power = phasors["phase"], phasors["power"]["per_phase_at_the_source"]
    lesson_4 = [
        f(v(phasors["inputs"]["line_voltage_rms"]), 0, "V"), f(v(phasors["inputs"]["frequency"]), 0, "Hz"),
        f(v(phasors["inputs"]["power"]) / 1e3, 0, "kW"), f(v(phasors["inputs"]["power_factor"]), 1), f(1e3 * v(phasors["inputs"]["inductance"]), 1, "mH"),
        f(v(phase["voltage_rms"]), 1, "V"), f(v(phase["current_rms"]), 2, "A"), f(v(phase["current_lags_by"]), 1) + "°",
        f(v(phasors["inductor"]["voltage_rms"]), 1, "V"), f(v(phasors["sending_end"]["voltage_rms"]), 1, "V"),
        f(v(power["active"]), 0, "W"), f(v(power["reactive"]), 0, "var"), f(v(power["apparent"]), 0, "VA"),
        f(v(phasors["inductor"]["reactive_power"]), 0, "var"), f(v(phasors["sending_end"]["power_factor"]), 3),
    ]
    cell = cell_lab.analyse(simulate=False)
    buck, hb = cell["buck"], cell["half_bridge"]
    lesson_5 = [
        f(v(cell["inputs"]["v_high"]), 0, "V"), f(v(cell["inputs"]["duty"]), 1), f(100 * v(cell["inputs"]["duty"]), 0, "%"),
        f(v(cell["inputs"]["frequency"]) / 1e3, 0, "kHz"), f(1e6 * v(cell["inputs"]["inductance"]), 0, MU + "H"),
        f(1e6 * v(cell["inputs"]["capacitance"]), 0, MU + "F"), f(v(cell["inputs"]["load"]), 1, "Ω"),
        f(v(buck["output_voltage"]), 0, "V"), f(v(buck["inductor_current"]), 1, "A"), f(v(buck["power_out"]), 0, "W"),
        f(v(buck["inductor_ripple"]), 1, "A"), f(v(buck["upper_position"]["average"]), 2, "A"), f(v(buck["upper_position"]["rms"]), 2, "A"),
        f(v(cell["boost"]["output_voltage"]), 0, "V"), f(v(hb["dc_link"]), 0, "V"), f(v(hb["duty_min"]), 4), f(v(hb["duty_max"]), 4),
        f(v(hb["average_at_duty_max_from_midpoint"]), 1, "V"),
    ]
    return dict(zip(LESSONS, (lesson_1, lesson_2, lesson_3, lesson_4, lesson_5)))


class WorkedExampleNumbers(unittest.TestCase):
    def test_every_number_taught_is_what_the_lab_computes(self):
        checks.numbers_come_from_the_lab(self, text, quoted_numbers(), GIVEN)

    def test_statements_about_the_numbers_hold(self):
        rates = rates_lab.analyse()["first_order"]
        # Lesson 1: 63 % after one time constant, less than 1 % left after five, and a hundred steps about ten times closer.
        self.assertAlmostEqual(v(rates["share_covered_after_one_time_constant"]), 0.632, places=3)
        self.assertLess(v(rates["left_after_five_time_constants"]), 0.01)
        self.assertAlmostEqual(v(rates["stepped"]["ten_steps_error"]) / v(rates["stepped"]["hundred_steps_error"]), 10.0, delta=0.6)
        # Lesson 2: equal volt-seconds leave the current where it was; the capacitor ripple of the converter is 5 mV.
        storage = storage_lab.analyse()["balance"]
        self.assertTrue(storage["periodic"])
        self.assertAlmostEqual(v(storage["capacitor_taking_the_ripple"]["voltage_ripple_peak_to_peak"]), 0.005)
        self.assertFalse(storage_lab.analyse(share=0.6)["balance"]["periodic"])
        # Lesson 3: the RMS value is above the average; a small ripple adds almost nothing; only odd harmonics at 50 %.
        waves = waves_lab.analyse()
        self.assertGreater(v(waves["rectangle"]["rms"]), v(waves["rectangle"]["average"]))
        self.assertLess(v(waves["current"]["rms_above_average"]), 0.002)
        self.assertTrue(all(v(h["peak"]) < 1e-9 for h in waves["rectangle"]["harmonics"] if h["order"] % 2 == 0))
        self.assertTrue(any(v(h["peak"]) > 1.0 for h in waves_lab.analyse(duty=0.25)["rectangle"]["harmonics"] if h["order"] % 2 == 0))
        # Lesson 4: the voltages add to less than the sum of their sizes; the inductor takes no active power.
        phasors = phasor_lab.analyse()
        self.assertLess(v(phasors["sending_end"]["voltage_rms"]), v(phasors["sending_end"]["plain_sum_of_the_magnitudes"]))
        self.assertAlmostEqual(v(phasors["power"]["per_phase_at_the_sending_end"]["active"]), v(phasors["power"]["per_phase_at_the_source"]["active"]))
        self.assertAlmostEqual(v(phasors["inductor"]["voltage_leads_the_current_by"]), 90.0)
        # Lesson 5: 5 mV of capacitor ripple; the ripple is smaller at a duty cycle of 0.25 than at 0.5.
        cell = cell_lab.analyse(simulate=False)
        self.assertAlmostEqual(v(cell["buck"]["capacitor_ripple"]), 0.005)
        self.assertLess(v(cell_lab.analyse(duty=0.25, simulate=False)["buck"]["inductor_ripple"]), v(cell["buck"]["inductor_ripple"]))

    def test_the_foundations_lead_to_the_inverter_of_the_later_modules(self):
        import inverter_core as core
        op = core.OperatingPoint()
        phasors = phasor_lab.analyse()
        self.assertAlmostEqual(v(phasors["phase"]["current_peak"]), op.current_peak, places=9)
        self.assertAlmostEqual(v(phasors["sending_end"]["voltage_peak"]), op.modulation_index * op.v_dc / 2.0, places=9)
        self.assertAlmostEqual(v(phasors["sending_end"]["power_factor"]), op.bridge_displacement_factor, places=9)
        hb = cell_lab.analyse(simulate=False)["half_bridge"]
        self.assertAlmostEqual(v(hb["average_at_duty_max_from_midpoint"]), v(phasors["sending_end"]["voltage_peak"]), places=9)
        for language in ("en", "zh-CN"):
            self.assertIn("334.7 V", text(LESSONS[3], language))
            self.assertIn("334.7 V", text(CELL, language))

    def test_self_check_answers(self):
        answers = {
            LESSONS[0]: ["3000 V/s", f(3 * 2 + 1 * 6, 0, "C"), f(20 + 80 * math.exp(-1), 1), f(120 * math.log(65 / 15), 0, "s"), f(100 * math.exp(-5), 1, "%")],
            LESSONS[1]: [f(2 / 470e-6, 0, "V/s"), f(5 * 2e-3 / 10e-3, 0, "A"), "10 ms", f(20 * 3 / 12, 0, MU + "s")],
            LESSONS[2]: [f(0.3 * 48, 1, "V"), f(48 * math.sqrt(0.3), 1, "V"), f(230 * math.sqrt(2), 0, "V"), f(3 / math.sqrt(12), 2, "A"),
                         f(math.hypot(10, 3 / math.sqrt(12)), 2, "A"), f(math.sqrt(0.2) * 10, 2, "A"), f(400 / math.pi, 0, "V"),
                         f(400 / math.pi / 3, 0, "V"), f(400 / math.pi / 5, 0, "V")],
            LESSONS[3]: [f(325 / math.sqrt(2), 0, "V"), f(2 * math.pi * 50 * 10e-3, 2, "Ω"), f(2 * math.pi * 10e3 * 10e-3, 0, "Ω"), "23 A",
                         f(math.degrees(math.atan(6 / 8)), 1) + "°", "3680 VA", "2944 W", "2208 var"],
            LESSONS[4]: [f(0.25 * 48, 0, "V"), f((48 - 12) * 1.25e-6 / 100e-6, 2, "A"), "3.75 A", "0.75"],
        }
        for slug, strings in answers.items():
            for language in ("en", "zh-CN"):
                body = text(slug, language).partition("<details>")[2]
                for string in strings:
                    self.assertIn(string, body, f"{slug} ({language}): the answers do not hold {string!r}")


class EditionsInStep(unittest.TestCase):
    def test_english_and_chinese_have_the_same_structure_and_numbers(self):
        checks.editions_in_step(self, text, LESSONS, least_delimiters=10)

    def test_figures_follow_the_language(self):
        checks.figures_follow_the_language(self, text, LESSONS)


class FigureTests(unittest.TestCase):
    def test_committed_figures_are_what_the_scripts_draw(self):
        checks.committed_figures_are_drawn_by(self, figures, "scripts/build_foundation_figures.py")
        outputs = cell_figures.build()
        for relative, content in outputs.items():
            self.assertEqual((ROOT / relative).read_text(encoding="utf-8"), content, f"{relative} is stale: run scripts/build_cell_figures.py")
        self.assertEqual({p.name for p in (ROOT / cell_figures.OUT).iterdir()}, {Path(r).name for r in outputs})

    def test_every_figure_is_used_and_every_use_exists(self):
        checks.every_figure_is_used(self, text, LESSONS[:4], figures.OUT)
        used = set()
        for language in ("en", "zh-CN"):
            used |= {Path(target).name for _, target in checks.catalogue.IMAGE.findall(text(CELL, language))}
        expected = used | {name[:-4] + ".narrow.svg" for name in used}
        # The frames of the interactive figures are the only other pictures of the folder.
        for manifest in (ROOT / cell_figures.OUT).glob("*.interactive.json"):
            data = json.loads(manifest.read_text(encoding="utf-8"))
            for step in data["steps"]:
                expected |= {file.name for file in interactive.variants(manifest.parent, step["frame"], data["languages"]).values()}
        self.assertEqual(expected, {p.name for p in (ROOT / cell_figures.OUT).glob("*.svg")})

    def test_figures_are_static_accessible_vector_images(self):
        checks.figures_are_static_accessible_vector_images(self, figures.OUT)
        checks.figures_are_static_accessible_vector_images(self, cell_figures.OUT)


# The interactive figures of the four Foundations lessons, in the order each lesson links them.
STEPPED = {LESSONS[0]: ["a1-stepping"], LESSONS[1]: ["a2-balance"], LESSONS[2]: ["a3-spectrum"], LESSONS[3]: ["a4-adding"]}


class FoundationInteractiveFigures(unittest.TestCase):
    """One figure of each lesson can be stepped through on the website; every frame shows what the lab computes."""

    def test_they_follow_the_contract(self):
        checks.interactive_figures_follow_the_contract(self, text, figures.OUT, STEPPED)

    def test_the_stepped_solution_shows_the_lab_values_for_every_number_of_steps(self):
        first = rates_lab.analyse()["first_order"]
        rows, exact = first["stepped"]["against_step_count"], f(v(first["after_one_time_constant"]), 1, "°C")
        self.assertEqual([round(v(r["steps"])) for r in rows], list(rates_lab.STEP_COUNTS))
        wanted = []
        for row in rows:
            self.assertAlmostEqual(v(row["value"]), rates_lab.stepped(90.0, 25.0, 120.0, 120.0, round(v(row["steps"]))))
            readouts = [f(v(row["value"]), 1, "°C"), exact, f(v(row["error"]), 1, "K", sign=True)]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": readouts + [f"{v(row['step']):g} s"]})
        checks.frames_show(self, figures.OUT, "a1-stepping", [f"{n} steps" for n in rates_lab.STEP_COUNTS], wanted)
        # More steps come closer, and the default step is the one the worked example computes.
        errors = [abs(v(r["error"])) for r in rows]
        self.assertEqual(errors, sorted(errors, reverse=True))
        self.assertEqual(v(rows[2]["value"]), v(first["stepped"]["ten_steps"]))

    def test_the_balance_shows_the_lab_values_for_every_positive_share(self):
        storage = storage_lab.analyse()
        rows, inductance = storage["balance"]["against_positive_share"], v(storage["inputs"]["inductance"])
        self.assertEqual([v(r["positive_share"]) for r in rows], list(storage_lab.POSITIVE_SHARES))
        wanted = []
        for row in rows:
            readouts = [f(1e6 * v(row["positive_volt_seconds"]), 0, MU + "V·s", sign=True), f(1e6 * v(row["negative_volt_seconds"]), 0, MU + "V·s", sign=True),
                        f(v(row["change_of_current_per_period"]), 2, "A", sign=not row["periodic"])]
            parts = [f"{1e6 * v(row[part]):g} {MU}s" for part in ("positive_duration", "negative_duration")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": readouts + parts})
            # The current changes by the net area under the voltage, divided by the inductance.
            self.assertAlmostEqual(v(row["change_of_current_per_period"]), v(row["net_volt_seconds"]) / inductance, places=12)
        checks.frames_show(self, figures.OUT, "a2-balance", [f"{100 * share:.0f} %" for share in storage_lab.POSITIVE_SHARES], wanted)
        # A longer positive part leaves more current behind; equal parts leave none, and exchanging the parts changes only the sign.
        changes = [v(r["change_of_current_per_period"]) for r in rows]
        self.assertEqual(changes, sorted(changes))
        self.assertEqual([r["periodic"] for r in rows], [share == 0.5 for share in storage_lab.POSITIVE_SHARES])
        for change, mirrored in zip(changes, reversed(changes)):
            self.assertAlmostEqual(change, -mirrored, places=12)
        # The default step is the unbalanced case of the worked example; the balanced one is the row of equal parts.
        default = rows[storage_lab.POSITIVE_SHARES.index(0.6)]
        self.assertEqual(v(default["change_of_current_per_period"]), v(storage_lab.analyse(share=0.6)["balance"]["change_of_current_per_period"]))
        self.assertEqual(v(rows[2]["positive_volt_seconds"]), v(storage["balance"]["positive_part"]["volt_seconds"]))

    def test_the_spectrum_shows_the_lab_values_for_every_duty_cycle(self):
        waves = waves_lab.analyse()
        rect, high = waves["rectangle"], v(waves["inputs"]["high"])
        rows = rect["against_duty"]
        self.assertEqual([v(r["duty"]) for r in rows], list(waves_lab.DUTIES))
        wanted = []
        for row in rows:
            peaks = [v(h["peak"]) for h in row["harmonics"]]
            readouts = [f(v(row["average"]), 1, "V"), f(peaks[0], 2, "V"), f(peaks[1], 2, "V")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": readouts + [f"{100 * v(row['duty']):.0f} %"]})
            self.assertAlmostEqual(v(row["average"]), v(row["duty"]) * high)
        checks.frames_show(self, figures.OUT, "a3-spectrum", [f"{100 * d:.0f} %" for d in waves_lab.DUTIES], wanted)
        # Every frame draws one bar for each harmonic that exists, and none for one that vanishes.
        data = checks.manifest(figures.OUT, "a3-spectrum")
        for step, row in zip(data["steps"], rows):
            bars = sum(v(h["peak"]) > 0.0 for h in row["harmonics"])
            for file in interactive.variants(ROOT / figures.OUT, step["frame"], data["languages"]).values():
                self.assertEqual(len(re.findall(r'<rect [^>]*class="s1f"', file.read_text(encoding="utf-8"))), bars, file.name)
        # All even harmonics vanish at a duty cycle of one half and nowhere else; a pulse and the gap of the same
        # length have the same harmonics and differ in the average only.
        for row in rows:
            even = [v(h["peak"]) for h in row["harmonics"] if h["order"] % 2 == 0]
            self.assertEqual(all(peak == 0.0 for peak in even), v(row["duty"]) == 0.5, v(row["duty"]))
        for row, mirrored in zip(rows, reversed(rows)):
            for a, b in zip(row["harmonics"], mirrored["harmonics"]):
                self.assertAlmostEqual(v(a["peak"]), v(b["peak"]), places=9)
        # The default step is the rectangle of the worked example.
        default = rows[waves_lab.DUTIES.index(0.5)]
        self.assertEqual(v(default["average"]), v(rect["average"]))
        self.assertEqual([v(h["peak"]) for h in default["harmonics"]], [v(h["peak"]) for h in rect["harmonics"]])

    def test_the_sum_of_arrows_shows_the_lab_values_for_every_power_factor(self):
        phasors = phasor_lab.analyse()
        rows, e = phasors["sending_end"]["against_power_factor"], v(phasors["phase"]["voltage_rms"])
        self.assertEqual([v(r["power_factor"]) for r in rows], list(phasor_lab.POWER_FACTORS))
        values, wanted = [], []
        for row in rows:
            lag = f(v(row["current_lags_by"]), 1) + "°"
            readouts = [f(v(row["current_rms"]), 2, "A"), f(v(row["inductor_voltage_rms"]), 1, "V"), f(v(row["sending_end_voltage_rms"]), 1, "V")]
            values.append(f"{lag} (power factor {v(row['power_factor']):g})")
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts},
                           "drawn": readouts + [lag, f(e, 1, "V"), f(v(row["plain_sum_of_the_magnitudes"]), 1, "V")]})
            # The two voltages add as the sides of a right triangle, to less than the sum of their sizes.
            along, across = v(row["inductor_voltage_along_the_source_voltage"]), v(row["inductor_voltage_at_a_right_angle_to_it"])
            self.assertAlmostEqual(v(row["sending_end_voltage_rms"]), math.hypot(e + along, across), places=9)
            self.assertLess(v(row["sending_end_voltage_rms"]), v(row["plain_sum_of_the_magnitudes"]))
            self.assertAlmostEqual(math.cos(math.radians(v(row["current_lags_by"]))), v(row["power_factor"]), places=12)
        checks.frames_show(self, figures.OUT, "a4-adding", values, wanted)
        self.assertEqual([step["number"] for step in checks.manifest(figures.OUT, "a4-adding")["steps"]], [round(v(r["current_lags_by"]), 2) for r in rows])
        # At the same active power a larger lag needs more current, so the inductor takes more voltage and the converter
        # end stands higher; the part of the inductor voltage at a right angle to E belongs to the active current and stays.
        for key in ("current_lags_by", "current_rms", "inductor_voltage_rms", "sending_end_voltage_rms"):
            column = [v(r[key]) for r in rows]
            self.assertEqual(column, sorted(column), key)
        for row in rows:
            self.assertAlmostEqual(v(row["inductor_voltage_at_a_right_angle_to_it"]), v(rows[0]["inductor_voltage_at_a_right_angle_to_it"]), places=9)
        # The default step is the worked example.
        default = rows[phasor_lab.POWER_FACTORS.index(0.9)]
        self.assertEqual(v(default["current_rms"]), v(phasors["phase"]["current_rms"]))
        self.assertEqual(v(default["inductor_voltage_rms"]), v(phasors["inductor"]["voltage_rms"]))
        self.assertEqual(v(default["sending_end_voltage_rms"]), v(phasors["sending_end"]["voltage_rms"]))


class InteractiveFigures(unittest.TestCase):
    """The contract of docs/website-integration.md: frames beside the plain figure and one manifest."""

    def setUp(self):
        self.schema = json.loads((ROOT / interactive.SCHEMA_PATH).read_text(encoding="utf-8"))
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name) / "figures"
        shutil.copytree(ROOT / cell_figures.OUT, self.folder)

    def tearDown(self):
        self.temp.cleanup()

    def manifest(self, name: str) -> dict:
        return json.loads((self.folder / f"{name}.interactive.json").read_text(encoding="utf-8"))

    def refused(self, name: str, pattern: str) -> None:
        with self.assertRaisesRegex(ValueError, pattern):
            interactive.check(self.folder / f"{name}.interactive.json", self.schema)

    def rewrite(self, name: str, change) -> None:
        data = self.manifest(name)
        change(data)
        (self.folder / f"{name}.interactive.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_the_two_pilots_follow_the_contract(self):
        states = interactive.check(self.folder / "c1-states.interactive.json", self.schema)
        duty = interactive.check(self.folder / "c1-duty.interactive.json", self.schema)
        self.assertEqual((states["parameter"]["kind"], len(states["steps"])), ("steps", 2))
        self.assertEqual((duty["parameter"]["kind"], len(duty["steps"])), ("range", 9))
        for data in (states, duty):
            self.assertEqual(data["languages"], ["en", "zh-CN"])
            self.assertEqual(data["steps"][data["default"]]["frame"], data["figure"])  # the default step is the plain figure
            self.assertLessEqual(len(data["steps"]), interactive.MAX_STEPS)
            for step in data["steps"]:
                self.assertLessEqual(len(step["readouts"]), interactive.MAX_READOUTS)
                self.assertRegex(step["alt"]["zh-CN"], r"[\u4e00-\u9fff]")
        # The lesson links at most two interactive figures, and links them as plain figures.
        linked = [Path(target).name for _, target in checks.catalogue.IMAGE.findall(text(CELL))]
        self.assertEqual([name for name in linked if (ROOT / cell_figures.OUT / name.replace(".svg", ".interactive.json")).is_file()],
                         ["c1-states.svg", "c1-duty.svg"])

    def test_every_frame_shows_what_the_lab_computes(self):
        rows = {round(v(r["duty"]), 3): r for r in cell_lab.analyse(simulate=False)["against_duty"]}
        duty = self.manifest("c1-duty")
        self.assertEqual([step["value"]["en"] for step in duty["steps"]], [f"{100 * d:.0f} %" for d in cell_lab.DUTIES])
        for step, d in zip(duty["steps"], cell_lab.DUTIES):
            row = rows[round(d, 3)]
            wanted = [f(v(row["output_voltage"]), 1, "V"), f(v(row["inductor_current"]), 1, "A"), f(v(row["inductor_ripple"]), 2, "A")]
            self.assertEqual([r["value"]["en"] for r in step["readouts"]], wanted)
            self.assertEqual([r["value"]["zh-CN"] for r in step["readouts"]], wanted)
            for file in interactive.variants(self.folder, step["frame"], duty["languages"]).values():
                content = re.sub(r"<[^>]+>", "", file.read_text(encoding="utf-8"))
                for number in (f"{v(row['output_voltage']):.1f} V", f"{v(row['inductor_current']):.1f} A", f"{v(row['inductor_ripple']):.2f} A"):
                    self.assertIn(number, content, f"{file.name} does not show {number}")
        states = self.manifest("c1-states")
        lab_states = cell_lab.analyse(simulate=False)["states"]
        self.assertEqual([step["readouts"][0]["value"]["en"] for step in states["steps"]], [f(v(s["switch_node"]), 0, "V") for s in lab_states])
        self.assertEqual([step["readouts"][1]["value"]["en"] for step in states["steps"]], ["+12 V", checks.MINUS + "12 V"])

    def test_a_partial_set_of_frames_is_refused(self):
        (self.folder / "c1-duty.f03.zh-CN.narrow.svg").unlink()
        self.refused("c1-duty", "c1-duty.f03.zh-CN.narrow.svg is missing")

    def restore(self) -> None:
        shutil.rmtree(self.folder)
        shutil.copytree(ROOT / cell_figures.OUT, self.folder)

    def spoil(self, file: str, old: str, new: str, count: int = 1) -> None:
        path = self.folder / file
        content = path.read_text(encoding="utf-8")
        self.assertIn(old, content)
        path.write_text(content.replace(old, new, count), encoding="utf-8")

    def test_frames_of_different_size_are_refused(self):
        # A frame that is a correct figure in itself, on another canvas than its neighbours.
        frame = (self.folder / "c1-duty.f02.svg").read_text(encoding="utf-8")
        box = re.search(r'viewBox="0 0 440 ([0-9.]+)" width="720" height="([0-9.]+)"', frame)
        self.spoil("c1-duty.f02.svg", box.group(0), 'viewBox="0 0 440 330" width="720" height="540"')
        self.refused("c1-duty", "differ in size")
        self.restore()
        # The canvas is read from the root element: a viewBox in a comment, another height or a stretch do not pass.
        self.spoil("c1-duty.f02.svg", "<title", f'<!-- viewBox="0 0 440 {box.group(1)}" --><title')
        self.spoil("c1-duty.f02.svg", f'viewBox="0 0 440 {box.group(1)}" width', 'viewBox="0 0 440 999" width')
        self.refused("c1-duty", "must be 720 px wide")
        self.restore()
        self.spoil("c1-duty.f02.svg", f'height="{box.group(2)}"', 'height="900"')
        self.refused("c1-duty", "must be 720 px wide")
        self.restore()
        self.spoil("c1-duty.f02.svg", ' role="img"', ' role="img" preserveAspectRatio="none"')
        self.refused("c1-duty", "preserveAspectRatio")

    def test_a_default_step_that_is_not_the_plain_figure_is_refused(self):
        self.rewrite("c1-states", lambda d: d.__setitem__("default", 1))
        self.refused("c1-states", "must use the frame")

    def test_a_frame_is_a_static_drawing_and_nothing_else(self):
        cases = (
            ("</svg>", "<script>1</script></svg>", "holds <script>"),
            ("</svg>", '<svg:script xmlns:svg="http://www.w3.org/2000/svg">1</svg:script></svg>', "holds <script>"),
            ("</svg>", '<h:script xmlns:h="http://www.w3.org/1999/xhtml">1</h:script></svg>', "is not SVG"),
            ("</svg>", '<animate attributeName="x" from="0" to="9" dur="1s" repeatCount="indefinite"/></svg>', "holds <animate>"),
            ("</svg>", '<a><set attributeName="href" to="https://example.org"/></a></svg>', "holds <a>"),
            ("</svg>", '<image width="1" height="1"/></svg>', "holds <image>"),
            ("</svg>", '<rect width="1" height="1" onclick="1"/></svg>', "attribute 'onclick'"),
            ("</svg>", '<rect width="1" height="1" style="fill:url(https://example.org/p.svg#g)"/></svg>', "outside itself"),
            ("</svg>", '<g transform="scale(.2)"><text x="0" y="0">small</text></g></svg>', "transform other than a translation"),
            ("</svg>", '<text x="0" y="0" font-size="3">small</text></svg>', "11 px at least"),
            ("</svg>", '<text x="0" y="0" font-size=".2em">small</text></svg>', "the font size"),
            ("</svg>", '<text x="0" y="0" style="font-size: 3px">small</text></svg>', "font size in a style attribute"),
            ("<style>", '<style>@import url("https://example.org/x.css");', "outside itself in its style"),
            ("<style>", "<style>.tiny{font-size:3px}", "11 px at least"),
            ("<style>", "<style>.tiny{font-size:.2em}", "px only"),
            ("<svg ", '<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/hostname">]><svg ', "document type"),
        )
        for old, new, pattern in cases:
            with self.subTest(new=new):
                self.restore()
                self.spoil("c1-states.f02.narrow.svg", old, new)
                self.refused("c1-states", pattern)
        for tag in ("title", "desc"):
            with self.subTest(missing=tag):
                self.restore()
                path = self.folder / "c1-states.f02.svg"
                path.write_text(re.sub(rf"<{tag}[^>]*>.*?</{tag}>", "", path.read_text(encoding="utf-8"), flags=re.S), encoding="utf-8")
                self.refused("c1-states", f"has no <{tag}>")
        self.restore()
        (self.folder / "c1-states.f02.svg").write_text('viewBox="0 0 440 261.98"', encoding="utf-8")
        self.refused("c1-states", "not well-formed SVG")
        self.restore()
        (self.folder / "c1-states.f02.svg").write_bytes(b"\xff\xfe<svg/>")
        self.refused("c1-states", "c1-states.f02.svg is not UTF-8")
        self.restore()
        self.spoil("c1-states.f02.narrow.svg", "</svg>", "<!--" + "x" * interactive.MAX_FRAME_BYTES + "--></svg>")
        self.refused("c1-states", "larger than")
        self.restore()
        shutil.copyfile(self.folder / "c1-duty.f03.svg", self.folder / "c1-duty.f02.svg")
        self.refused("c1-duty", "are the same picture")

    def test_what_the_schema_cannot_say_is_checked(self):
        cases = (
            ("c1-duty", lambda d: d["steps"][0]["readouts"].append(d["steps"][0]["readouts"][0]), "does not follow"),
            ("c1-duty", lambda d: d["steps"].extend(d["steps"][:4]), "does not follow"),
            ("c1-duty", lambda d: d["steps"][2]["value"].pop("zh-CN"), "the value of step 3 is not given in exactly the languages"),
            ("c1-duty", lambda d: d["parameter"]["label"].pop("zh-CN"), "the label of the parameter is not given"),
            ("c1-duty", lambda d: d.__setitem__("languages", ["en"]), "must be those of the plain figure"),
            ("c1-duty", lambda d: d.__setitem__("languages", ["zh-CN"]), "does not follow"),
            ("c1-duty", lambda d: d.__setitem__("default", 11), "default step that does not exist"),
            ("c1-duty", lambda d: d.__setitem__("figure", "c1-other"), "the file must be c1-other.interactive.json"),
            ("c1-duty", lambda d: d.__setitem__("figure", "c1-duty\n"), "does not follow|the file must be"),
            ("c1-duty", lambda d: d["steps"][1].__setitem__("frame", "../x"), "does not follow"),
            ("c1-duty", lambda d: d["steps"][1].__setitem__("frame", "c1-duty.f03"), "must use the frame 'c1-duty.f02'"),
            ("c1-duty", lambda d: d["steps"][4].__setitem__("frame", "c1-duty.f05"), "the default step uses the plain figure"),
            ("c1-duty", lambda d: d["steps"][3].pop("number"), "does not follow"),
            ("c1-duty", lambda d: d["steps"][3].__setitem__("number", 0.05), "ascending order"),
            ("c1-duty", lambda d: d["steps"][3].__setitem__("number", d["steps"][3]["number"] + 1e-9), "six significant digits at most"),
            ("c1-duty", lambda d: d["steps"][3].__setitem__("value", d["steps"][2]["value"]), "two steps have the same value"),
            ("c1-duty", lambda d: d["steps"][3]["readouts"].pop(), "every step needs the same read-outs"),
            ("c1-duty", lambda d: d["steps"][3]["readouts"][0]["label"].__setitem__("en", "Another"), "every step needs the same read-outs"),
            ("c1-duty", lambda d: d["steps"][0]["value"].__setitem__("en", "<img src=x onerror=alert(1)>"), "does not follow"),
            ("c1-duty", lambda d: d["steps"][0]["alt"].__setitem__("en", "long " * 100), "does not follow"),
            ("c1-states", lambda d: d["steps"][0].__setitem__("number", 1), "does not follow"),
            ("c1-states", lambda d: d.__setitem__("schema_version", "2.0"), "does not follow"),
        )
        for name, change, pattern in cases:
            with self.subTest(pattern=pattern):
                self.restore()
                self.rewrite(name, change)
                self.refused(name, pattern)
        # Exchanging two steps of a range, texts and frames together, is seen by the order of the numbers.
        self.restore()

        def exchange(data: dict) -> None:
            first, last = data["steps"][0], data["steps"][-1]
            for key in ("number", "value", "alt", "readouts"):
                first[key], last[key] = last[key], first[key]

        self.rewrite("c1-duty", exchange)
        self.refused("c1-duty", "ascending order")

    def test_nothing_unchecked_lies_in_the_assets(self):
        assets = Path(self.temp.name) / "assets"
        linked = {(assets / "cell" / name).resolve() for name in ("c1-states.svg", "c1-duty.svg")}

        def tree(pattern: str | None = None) -> None:
            if assets.exists():
                shutil.rmtree(assets)
            shutil.copytree(ROOT / cell_figures.OUT, assets / "cell")
            if pattern is None:
                self.assertEqual(len(interactive.check_tree(assets, self.schema, linked)), 2)

        def refused(pattern: str) -> None:
            with self.assertRaisesRegex(ValueError, pattern):
                interactive.check_tree(assets, self.schema, linked)

        tree()
        (assets / "cell" / "c1-zzz.interactive.json").write_text("{", encoding="utf-8")
        refused("no picture-first lesson links c1-zzz.svg")
        tree("")
        (assets / "cell" / "c1-duty.f03.interactive.json").write_text("{}", encoding="utf-8")
        refused("no picture-first lesson links c1-duty.f03.svg")
        tree("")
        shutil.copyfile(assets / "cell" / "c1-duty.f09.narrow.svg", assets / "cell" / "c1-duty.f10.narrow.svg")
        refused("c1-duty.f10.narrow.svg is named by no manifest")
        tree("")
        (assets / "other").mkdir()
        shutil.copyfile(assets / "cell" / "c1-duty.interactive.json", assets / "other" / "c1-duty.interactive.json")
        refused("no picture-first lesson links c1-duty.svg")

    def test_the_build_refuses_a_lesson_with_a_broken_interactive_figure(self):
        root = Path(self.temp.name) / "repo"
        for path in ("schemas", "curriculum", "references", "labs", "assets"):
            shutil.copytree(ROOT / path, root / path)
        (root / cell_figures.OUT / "c1-states.f02.narrow.svg").unlink()
        with self.assertRaisesRegex(ValueError, "c1-states.f02.narrow.svg is missing"):
            checks.catalogue.build(root)

    def test_the_build_refuses_what_a_lesson_may_not_do_with_frames(self):
        root = Path(self.temp.name) / "repo"
        for path in ("schemas", "curriculum", "references", "labs", "assets"):
            shutil.copytree(ROOT / path, root / path)
        lesson = root / "curriculum/power-electronics/dc-dc-conversion/switching-cells-and-steady-state-balance.md"
        original = lesson.read_text(encoding="utf-8")
        lesson.write_text(original.replace("switching-cell/c1-duty.svg", "switching-cell/c1-duty.f03.svg"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "links a frame of an interactive figure"):
            checks.catalogue.build(root)
        lesson.write_text(original, encoding="utf-8")
        # A manifest beside a figure of a lesson that is not picture-first, and a stray frame, stop the build too.
        shutil.copyfile(root / cell_figures.OUT / "c1-duty.interactive.json", root / "assets/migrated/buck/buck-waveforms.interactive.json")
        with self.assertRaisesRegex(ValueError, "no picture-first lesson links buck-waveforms.svg"):
            checks.catalogue.build(root)
        (root / "assets/migrated/buck/buck-waveforms.interactive.json").unlink()
        shutil.copyfile(root / cell_figures.OUT / "c1-duty.f09.svg", root / cell_figures.OUT / "c1-duty.f10.svg")
        with self.assertRaisesRegex(ValueError, "c1-duty.f10.svg is named by no manifest"):
            checks.catalogue.build(root)


class Registration(unittest.TestCase):
    def test_the_lessons_are_registered_in_the_picture_first_form(self):
        lessons = {row["slug"]: row for row in checks.catalogue.build()[checks.catalogue.LESSONS_OUT]["lessons"]}
        for slug in LESSONS:
            for suffix, language in (("", "en"), ("-zh", "zh-CN")):
                row = lessons[slug + suffix]
                self.assertEqual((row["format"], row["language"], row["module"]), ("aipe-lesson-v3", language, MODULES[slug]))
                self.assertTrue(row["labs"])
                self.assertEqual(row["status"], "draft")
                self.assertEqual(row["translations"], {"en": slug, "zh-CN": slug + "-zh"})
            self.assertEqual(lessons[slug + "-zh"]["translation_status"], "machine-translation")
            self.assertEqual(lessons[slug]["sources_verification"], "not-verified-online")

    def test_every_lesson_says_what_kind_of_result_it_gives(self):
        for slug in LESSONS:
            self.assertIn("not a measurement", text(slug), slug)
            self.assertIn("不是测量值", text(slug, "zh-CN"), slug)

    def test_the_lessons_follow_one_another(self):
        lessons = {row["slug"]: row for row in checks.catalogue.build()[checks.catalogue.LESSONS_OUT]["lessons"]}
        # Lessons written since stand between these five; `next` is the reading order of the map (tests/test_reading_order.py),
        # so what is asserted here is that the five are still read in this order.
        chain = ["dc-circuit-fundamentals", *LESSONS, "the-ideal-switch-and-real-devices"]
        place, slug, at = {}, "quantities-units-and-estimation", 0
        while slug:
            place[slug], at = at, at + 1
            slug = (lessons[slug]["next"] or [None])[0]
        for before, after in zip(chain, chain[1:]):
            self.assertLess(place[before], place[after], f"{before} is not read before {after}")


if __name__ == "__main__":
    unittest.main()
