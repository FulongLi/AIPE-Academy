"""The picture-first lessons on power diodes, the structure of MOSFET and IGBT, and the safe operating area: every
number taught is computed by its lab, the statements the lessons make about those numbers hold, the labs agree with the
device, loss and thermal labs they are built on, the English and Chinese editions are in step, the figures are current,
safe to serve and referenced, and the three interactive figures follow their contract."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import device_core as dev  # noqa: E402
import device_soa as soa_lab  # noqa: E402
import device_structure as structure_lab  # noqa: E402
import diode_recovery as diode_lab  # noqa: E402
import loss_core  # noqa: E402
import build_semiconductor_figures as figures  # noqa: E402
import picture_lesson_suite as suite  # noqa: E402
import visual_lesson_checks as checks  # noqa: E402

f, v = checks.f, suite.v
MU, OHM, DEG = "\u03bc", "\u03a9", "\u00b0C"
FOLDER = "curriculum/power-electronics/devices-and-components"
LESSONS = ("power-diodes-and-reverse-recovery", "mosfet-and-igbt-structure", "safe-operating-area")
DIODE, STRUCTURE, SOA = LESSONS
GIVEN = {DIODE: [], STRUCTURE: [], SOA: []}
INTERACTIVE = {DIODE: {"d4-switch": ("range", 5)}, STRUCTURE: {"s4-resistance": ("range", 5)}, SOA: {"a4-derating": ("range", 6)}}


def text(slug: str, language: str = "en") -> str:
    return (ROOT / FOLDER / f"{slug}{'.zh-CN' if language == 'zh-CN' else ''}.md").read_text(encoding="utf-8")


def quoted_numbers() -> dict[str, list[str]]:
    d = diode_lab.analyse()
    pin, body, ref = d["diodes"]["pin"], d["diodes"]["body"], d["reference"]
    lesson_diode = [
        f(v(d["inputs"]["dc_link_voltage"]), 0, "V"), f(v(d["inputs"]["load_current"]), 1, "A"), f(1e9 * v(d["inputs"]["loop_inductance"]), 0, "nH"),
        f(v(d["inputs"]["di_dt"]) / 1e9, 2, "kA/" + MU + "s"), f(diode_lab.DI_DT_STEPS[2] / 1e9, 1, "kA/" + MU + "s"),
        f(1e6 * v(pin["recovery_charge"]), 1, MU + "C"), f(v(pin["peak_recovery_current"]), 1, "A"), f(1e9 * v(pin["t_a"]), 0, "ns"),
        f(v(pin["peak_switch_current"]), 1, "A"), f(1e3 * v(pin["energy_of_the_event"]), 2, "mJ"),
        f(1e3 * v(ref["turn_on_energy_without_recovery"]), 2, "mJ"), f(v(pin["overvoltage_at_snap_off"]), 0, "V"),
        f(v(pin["average_loss_per_position"]), 1, "W"), f(v(ref["switching_loss_per_position_hot"]), 1, "W"),
        f(1e6 * v(body["recovery_charge"]), 2, MU + "C"), f(1e3 * v(body["energy_of_the_event"]), 2, "mJ"), f(v(d["inputs"]["softness"]), 1),
        f(1e3 * v(d["diodes"]["schottky"]["energy_of_the_event"]), 2, "mJ"),
    ]
    s = structure_lab.analyse()
    si, sic, g = s["drift"]["silicon"], s["drift"]["silicon_carbide"], s["igbt"]
    lesson_structure = [
        f(v(s["inputs"]["blocking_voltage"]), 0, "V"), f(1e3 * v(s["inputs"]["resistance"]), 0, "m" + OHM),
        f(v(s["materials"]["silicon"]["critical_field"]) / 1e8, 1, "MV/cm"), f(v(s["materials"]["silicon_carbide"]["critical_field"]) / 1e8, 1, "MV/cm"),
        f(1e6 * v(si["thickness"]), 0, MU + "m"), f(1e7 * v(si["specific_resistance"]), 1, "m" + OHM + "\u00b7cm\u00b2"),
        f(1e6 * v(sic["thickness"]), 1, MU + "m"), f(1e7 * v(sic["specific_resistance"]), 3, "m" + OHM + "\u00b7cm\u00b2"),
        f(1e4 * v(si["area_for_the_resistance"]), 2, "cm\u00b2"), f(1e6 * v(sic["area_for_the_resistance"]), 2, "mm\u00b2"),
        f(v(s["inputs"]["dc_link_voltage"]), 0, "V"), f(v(g["tail_current_at_start"]), 1, "A"), f(1e9 * v(s["inputs"]["tail_time"]), 0, "ns"),
        f(1e6 * v(g["tail_charge"]), 2, MU + "C"), f(1e3 * v(g["tail_energy"]), 2, "mJ"), f(1e3 * v(g["turn_off_energy_of_the_representative_igbt"]), 2, "mJ"),
        f(1e4 * v(s["materials"]["silicon"]["mobility"]), 0), f(1e4 * v(s["materials"]["silicon_carbide"]["mobility"]), 0, "cm\u00b2/(V\u00b7s)"),
        f(v(s["materials"]["silicon"]["relative_permittivity"]), 1), f(v(s["materials"]["silicon_carbide"]["relative_permittivity"]), 1),
    ]
    a = soa_lab.analyse()
    hot = soa_lab.analyse(case_temperature=100.0)["pulse"]
    lines = {line["pulse"]: line for line in a["lines"]}
    on = a["edges"]["turn_on"]
    lesson_soa = [
        f(v(a["limits"]["junction_limit"]), 0, DEG), f(v(a["inputs"]["case_temperature"]), 0, DEG), f(v(lines["continuous"]["allowed_power"]), 0, "W"),
        f(v(a["limits"]["thermal_resistance_junction_to_case"]), 1), f(1e3 * v(a["inputs"]["pulse_duration"]), 0, "ms"),
        f(v(lines["1 ms"]["thermal_impedance"]), 4, "K/W"), f(v(lines["1 ms"]["allowed_power"]), 0, "W"),
        f(v(a["inputs"]["pulse_voltage"]), 0, "V"), f(v(a["inputs"]["pulse_current"]), 0, "A"), f(v(a["pulse"]["power"]), 0, "W"),
        f(v(a["pulse"]["temperature_rise"]), 1, "K"), f(v(a["pulse"]["junction_at_the_end"]), 1, DEG),
        f(v(hot["case_temperature"]), 0, DEG), f(v(hot["allowed_power_for_this_duration"]), 0, "W"), f(v(hot["junction_at_the_end"]), 0, DEG),
        f(v(on["peak_power"]) / 1e3, 1, "kW"), f(1e9 * v(on["duration"]), 0, "ns"), f(v(a["limits"]["largest_pulse_current"]), 0, "A"),
        f(1e3 * v(a["limits"]["shortest_time_constant_of_the_network"]), 1, "ms"),
    ]
    return dict(zip(LESSONS, (lesson_diode, lesson_structure, lesson_soa)))


class WorkedExampleNumbers(unittest.TestCase):
    def test_every_number_taught_is_what_the_lab_computes(self):
        checks.numbers_come_from_the_lab(self, text, quoted_numbers(), GIVEN)

    def test_statements_about_the_numbers_hold(self):
        # Diodes: the peak is the load current plus the recovery peak; the energy is v (q + i t_a); a slower turn-on
        # lowers the peak and raises the energy; the spike depends on di/dt and softness, not on the charge; a
        # Schottky diode adds nothing; the PiN diode drops least and the body diode most.
        d = diode_lab.analyse()
        pin = d["diodes"]["pin"]
        self.assertAlmostEqual(v(pin["peak_switch_current"]), v(d["inputs"]["load_current"]) + v(pin["peak_recovery_current"]), places=9)
        self.assertAlmostEqual(v(pin["energy_of_the_event"]), 800.0 * (v(pin["recovery_charge"]) + v(d["inputs"]["load_current"]) * v(pin["t_a"])), places=12)
        self.assertGreater(v(pin["extra_energy_in_the_switch"]), 10.0 * v(pin["energy_in_the_diode"]))
        slow = diode_lab.analyse(di_dt=0.5e9)["diodes"]["pin"]
        self.assertLess(v(slow["peak_switch_current"]), v(pin["peak_switch_current"]))
        self.assertGreater(v(slow["energy_of_the_event"]), v(pin["energy_of_the_event"]))
        self.assertAlmostEqual(v(pin["overvoltage_at_snap_off"]), v(d["diodes"]["body"]["overvoltage_at_snap_off"]), places=6)
        spikes = [v(r["overvoltage_at_snap_off"]) for r in d["against_softness"]]
        self.assertEqual(spikes, sorted(spikes, reverse=True))
        # A Schottky diode has no recovery; its capacitive charge crosses the DC link once.
        self.assertEqual(v(d["diodes"]["schottky"]["peak_recovery_current"]), 0.0)
        self.assertAlmostEqual(v(d["diodes"]["schottky"]["energy_of_the_event"]), 800.0 * 0.08e-6, places=12)
        drops = {k: v(x["forward_drop"]) for k, x in d["diodes"].items()}
        self.assertLess(drops["pin"], drops["schottky"])
        self.assertLess(drops["schottky"], 2.0)
        self.assertGreater(drops["body"], 3.0)
        # Structure: both field triangles hold the rated voltage; the resistance grows with the square of the voltage;
        # silicon lies more than two decades above silicon carbide; the capacitance halves at four times the voltage.
        s = structure_lab.analyse()
        for key, m in structure_lab.MATERIALS.items():
            self.assertAlmostEqual(0.5 * m["critical_field"] * v(s["drift"][key]["thickness"]), 1200.0, places=6)
        rows = {v(r["blocking_voltage"]): r for r in s["against_voltage"]}
        ratio = v(rows[1200.0]["silicon_carbide"]["specific_resistance"]) / v(rows[600.0]["silicon_carbide"]["specific_resistance"])
        self.assertAlmostEqual(ratio, 4.0, places=9)
        self.assertGreater(v(s["silicon_over_silicon_carbide"]["specific_resistance"]), 100.0)
        curve = {round(v(r["voltage"])): v(r["capacitance_per_area"]) for r in s["capacitance"]["curve"]}
        self.assertAlmostEqual(curve[300] / curve[1200], 2.0, places=9)
        self.assertAlmostEqual(v(s["capacitance"]["ratio_of_the_representative_mosfet"]), math.sqrt(2.0), delta=0.01)
        self.assertGreater(v(s["igbt"]["on_state_drop_igbt"]), 1.0)
        self.assertGreater(v(s["igbt"]["turn_off_energy_of_the_representative_igbt"]), v(s["igbt"]["turn_off_energy_of_the_representative_mosfet"]))
        # Safe operating area: shorter pulses allow more; the pulse is inside at 25 degC and outside at 100 degC; the
        # edges leave the continuous line and stay inside voltage and current limits; 10 ms no longer allows 2000 W.
        a = soa_lab.analyse()
        powers = [v(line["allowed_power"]) for line in a["lines"]]
        self.assertEqual(powers, sorted(powers))
        self.assertTrue(a["pulse"]["allowed"])
        self.assertFalse(soa_lab.analyse(case_temperature=100.0)["pulse"]["allowed"])
        for edge in (a["edges"]["turn_on"], a["edges"]["turn_off"]):
            self.assertGreater(v(edge["peak_power"]), 10.0 * powers[0])
            self.assertTrue(edge["within_voltage_and_current_limits"])
        self.assertLess(powers[1], 2000.0)

    def test_the_labs_stand_on_the_device_loss_and_thermal_labs(self):
        d = diode_lab.analyse()
        self.assertAlmostEqual(v(d["inputs"]["load_current"]), dev.I_LOAD, places=12)
        self.assertAlmostEqual(v(d["reference"]["turn_on_energy_without_recovery"]), dev.design_event("on").metrics["e_channel"], places=15)
        self.assertAlmostEqual(v(d["reference"]["switching_loss_per_position_hot"]), loss_core.position_loss(loss_core.I_RATED, 150.0)["switching"], places=12)
        self.assertAlmostEqual(v(d["diodes"]["body"]["forward_drop"]), dev.MOSFET.diode_v0 + dev.MOSFET.diode_r * dev.I_LOAD, places=12)
        self.assertAlmostEqual(v(d["diodes"]["pin"]["forward_drop"]), dev.IGBT.diode_v0 + dev.IGBT.diode_r * dev.I_LOAD, places=12)
        s = structure_lab.analyse()
        self.assertEqual(v(s["inputs"]["resistance"]), dev.MOSFET.r_on_25)
        self.assertAlmostEqual(v(s["igbt"]["turn_off_energy_of_the_representative_igbt"]), dev.IGBT.switching_energy(dev.V_DC, dev.I_LOAD)[1], places=15)
        a = soa_lab.analyse()
        self.assertEqual(v(a["limits"]["thermal_resistance_junction_to_case"]), dev.MOSFET.r_th_jc)
        self.assertAlmostEqual(v(a["lines"][2]["thermal_impedance"]), loss_core.foster_impedance(loss_core.FOSTER_JC, 1e-3), places=15)
        self.assertEqual(v(a["limits"]["junction_limit"]), dev.MOSFET.t_j_max)
        # The same turn-on energy stands in the lesson on switching (rounded there in microjoules at the first gate resistor)
        # and here at the sized gate drive: both come from one circuit model.
        self.assertAlmostEqual(v(a["edges"]["turn_on"]["energy"]), v(d["reference"]["turn_on_energy_without_recovery"]), places=15)

    def test_self_check_answers(self):
        i_rm = math.sqrt(2 * 0.5e-6 * 400e6 / 2)
        answers = {
            DIODE: [f(i_rm, 1, "A"), f(i_rm / 400e6 * 1e9, 0, "ns"), f(400 * (0.5e-6 + 10 * 35e-9) * 1e3, 2, "mJ"), f(0.34e-3 * 20e3, 1, "W")],
            STRUCTURE: [f(2 * 650 / 2.5e6 * 1e4, 1, MU + "m"), f((1200 / 650) ** 2, 2), f(2 * 200e-9 * 1e6, 1, MU + "C"), f(600 * 0.4e-6 * 1e3, 2, "mJ")],
            SOA: [f(75 / 0.6, 0, "W"), f(125 / 50, 1, "A"), f(75 / 0.075, 0, "W"), f(1200 * 0.075, 0, "K"), f(75 + 90, 0, DEG)],
        }
        for slug, strings in answers.items():
            for language in ("en", "zh-CN"):
                body = text(slug, language).partition("<details>")[2]
                for string in strings:
                    self.assertIn(string, body, f"{slug} ({language}): the answers do not hold {string!r}")


class Registration(unittest.TestCase):
    def test_the_lessons_are_registered_in_the_picture_first_form(self):
        lessons = {row["slug"]: row for row in checks.catalogue.build()[checks.catalogue.LESSONS_OUT]["lessons"]}
        for slug in LESSONS:
            for suffix, language in (("", "en"), ("-zh", "zh-CN")):
                row = lessons[slug + suffix]
                self.assertEqual((row["format"], row["language"], row["module"]), ("aipe-lesson-v3", language, "pe.devices"))
                self.assertTrue(row["labs"])
                self.assertEqual(row["status"], "draft")
                self.assertEqual(row["translations"], {"en": slug, "zh-CN": slug + "-zh"})
            self.assertEqual(lessons[slug + "-zh"]["translation_status"], "machine-translation")
            self.assertEqual(lessons[slug]["sources_verification"], "not-verified-online")
        chain = ["conduction-and-switching-behaviour", *LESSONS, "capacitors-in-power-converters"]
        for before, after in zip(chain, chain[1:]):
            self.assertIn(after, lessons[before]["next"], f"{before} does not lead to {after}")

    def test_every_lesson_says_what_kind_of_result_it_gives(self):
        for slug in LESSONS:
            self.assertIn("not a measurement", text(slug), slug)
            self.assertIn("不是测量值", text(slug, "zh-CN"), slug)
            self.assertRegex(text(slug), r"describe no product|data of a product", slug)
            self.assertRegex(text(slug, "zh-CN"), r"不代表任何产品|没有任何产品的数据", slug)

    def test_no_maker_and_no_product_is_named(self):
        for slug in LESSONS:
            for language in ("en", "zh-CN"):
                self.assertNotRegex(text(slug, language), r"(?i)wolfspeed|infineon|rohm|onsemi|stmicro|mitsubishi|semikron|C3M\d", slug)


class EditionsInStep(unittest.TestCase):
    def test_english_and_chinese_have_the_same_structure_and_numbers(self):
        checks.editions_in_step(self, text, LESSONS, least_delimiters=10)

    def test_figures_follow_the_language(self):
        checks.figures_follow_the_language(self, text, LESSONS)


class FigureTests(unittest.TestCase):
    def test_committed_figures_are_what_the_script_draws(self):
        suite.figures_are_current(self, figures, "scripts/build_semiconductor_figures.py")

    def test_every_figure_is_used_and_every_use_exists(self):
        suite.every_figure_is_used(self, text, LESSONS, figures.OUT)

    def test_figures_are_static_accessible_vector_images(self):
        checks.figures_are_static_accessible_vector_images(self, figures.OUT)

    def test_no_text_is_cut_off_at_the_edge_of_a_figure(self):
        suite.text_stays_on_the_canvas(self, figures.OUT, slack=12.0)

    def test_a_power_line_of_the_area_is_a_line_of_constant_power_in_every_frame(self):
        # At a hot case the continuous line ends below the lowest current the figure shows: it is cut there, not bent.
        for case in soa_lab.CASES:
            data = soa_lab.analyse(case_temperature=case)
            for line in data["lines"]:
                points = [(math.log10(v(p["voltage"])), math.log10(v(p["current"]))) for p in line["boundary"]]
                drawn = figures.clipped(points, figures.SOA_X[0], figures.SOA_Y[0])
                power = math.log10(v(line["allowed_power"]))
                for x, y in drawn:
                    on_power = abs(x + y - power) < 1e-9
                    on_other = (abs(y - 2.0) < 1e-9 or abs(x - math.log10(1200.0)) < 1e-9
                                or abs(y - x + math.log10(v(data["limits"]["on_resistance_at_the_limit"]))) < 1e-9)
                    self.assertTrue(on_power or on_other, (case, line["pulse"], x, y))


class InteractiveFigures(unittest.TestCase):
    def setUp(self):
        self.manifests = suite.interactive_figures_follow_the_contract(self, text, figures.OUT, INTERACTIVE)

    def test_diode_frames_show_what_the_lab_computes(self):
        rows = []
        for row in diode_lab.analyse()["against_di_dt"]:
            wanted = [f"{v(row['peak_recovery_current']):.1f} A", f"{v(row['peak_switch_current']):.1f} A", f"{1e3 * v(row['energy_of_the_event']):.2f} mJ"]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        suite.frames_show(self, figures.OUT, self.manifests["d4-switch"], [f"{r / 1e9:.1f} kA/{MU}s" for r in diode_lab.DI_DT_STEPS], rows)

    def test_resistance_frames_show_what_the_lab_computes(self):
        rows = []
        unit = f"m{OHM}\u00b7cm\u00b2"
        for row in structure_lab.analyse()["against_voltage"]:
            si, sic = 1e7 * v(row["silicon"]["specific_resistance"]), 1e7 * v(row["silicon_carbide"]["specific_resistance"])
            thick = f"{1e6 * v(row['silicon_carbide']['thickness']):.1f} {MU}m"
            wanted = [f"{si:.1f} {unit}", f"{sic:.3f} {unit}", thick]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": [f"{si:.1f}", f"{sic:.3f} {unit}", thick]})
        suite.frames_show(self, figures.OUT, self.manifests["s4-resistance"], [f"{u:.0f} V" for u in structure_lab.VOLTAGES], rows)

    def test_derating_frames_show_what_the_lab_computes(self):
        rows = []
        for row in soa_lab.analyse()["against_case"]:
            wanted = [f"{v(row['allowed_power_for_this_duration']):.0f} W", f"{v(row['allowed_power_continuous']):.0f} W", f"{v(row['junction_at_the_end']):.0f} {DEG}"]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
            # The verdict a frame prints is the lab's.
            verdict = {"en": "inside the area" if row["allowed"] else "outside the area", "zh-CN": "在安全工作区内" if row["allowed"] else "超出安全工作区"}
            step = self.manifests["a4-derating"]["steps"][len(rows) - 1]
            for language in ("en", "zh-CN"):
                self.assertIn(verdict[language], step["alt"][language])
        suite.frames_show(self, figures.OUT, self.manifests["a4-derating"], [f"{c:.0f} {DEG}" for c in soa_lab.CASES], rows)


if __name__ == "__main__":
    unittest.main()
