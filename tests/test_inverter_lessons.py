"""The pilot module "Three-phase inverter and modulation": every number quoted in a worked example is computed by
its lab, the English and Chinese editions are in step, the figures are current, safe to serve and referenced, and
the build refuses lessons that break the picture-first form."""
import dataclasses
import json
import math
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(ROOT / "scripts"))

import inverter_core as core  # noqa: E402
import inverter_currents as currents_lab  # noqa: E402
import inverter_dq_current_loop as dq_lab  # noqa: E402
import inverter_spwm as spwm_lab  # noqa: E402
import inverter_switching_states as states_lab  # noqa: E402
import inverter_zero_sequence as zero_lab  # noqa: E402
import build_inverter_figures as figures  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import visual_lesson_checks as checks  # noqa: E402

catalogue = checks.catalogue

FOLDER = ROOT / "curriculum/power-electronics/ac-dc-and-dc-ac"
LESSONS = ("two-level-inverter-switching-states", "sine-triangle-pwm", "third-harmonic-injection-and-svm",
           "inverter-device-and-dc-link-currents", "dq-frame-and-current-loop")

# What a lesson states and does not compute: angles, harmonic orders, round figures, device classes and the assumed
# parameters it names. Everything else a lesson teaches with must be a value of quoted_numbers().
GIVEN = dict(zip(LESSONS, (
    ["60", "180", "11", "13"],
    ["0.612", "200"],
    ["1.08", "30", "20", "60", "000", "100", "110", "111", "620"],
    ["16", "0.65", "0.6", "1200", "0.040"],
    ["90", "1.5", "360", "20", "60", "10"],
)))


def text(slug: str, language: str = "en") -> str:
    return (FOLDER / f"{slug}{'.zh-CN' if language == 'zh-CN' else ''}.md").read_text(encoding="utf-8")


f = checks.f


def v(quantity: dict) -> float:
    return quantity["value"]


def quoted_numbers() -> dict[str, list[str]]:
    """For each lesson: what its labs compute now, formatted as the lessons print it. A lesson quotes some of these
    and its lab prints them all; no other computed number may appear in the lesson."""
    op = core.OperatingPoint()
    states = states_lab.analyse(800.0)
    v2 = next(s for s in states["states"] if s["name"] == "V2")
    six = states["six_step"]
    fifth = next(h for h in six["harmonics"] if h["order"] == 5)
    per_volt = states_lab.six_step(1.0)["line_voltage_fundamental_rms"]["value"]
    lesson_1 = [
        f(v2["phase_voltages_vs_n"]["a"]["value"], 0, "V", True), f(v2["phase_voltages_vs_n"]["c"]["value"], 0, "V", True),
        f(v2["common_mode_voltage_nO"]["value"], 0, "V", True), f(six["phase_voltage_fundamental_peak"]["value"], 1, "V"),
        f(six["line_voltage_fundamental_rms"]["value"], 1, "V"), f(six["line_voltage_rms"]["value"], 1, "V"),
        f(100 * six["line_voltage_thd"]["value"], 1, "%"), f(fifth["line_voltage_rms"]["value"], 1, "V"),
        f(400.0 / per_volt, 0, "V"),
    ]
    spwm = spwm_lab.analyse(op)
    point, groups = spwm["operating_point"], {g["order"]: g for g in spwm["harmonics"]["carrier_groups"]}
    lesson_2 = [
        f(point["source_phase_voltage_peak"]["value"], 1, "V"), f(point["phase_current_peak"]["value"], 2, "A"),
        f(point["phase_current_rms"]["value"], 2, "A"), f(point["inductor_reactance"]["value"], 3, "Ω"),
        f(point["inductor_voltage_peak"]["value"], 1, "V"), f(point["bridge_phase_voltage_peak"]["value"], 1, "V"),
        f(point["bridge_voltage_lead_angle"]["value"], 2) + "°", f(point["modulation_index"]["value"], 3),
        f(point["modulation_index_without_inductor_drop"]["value"], 3), f(spwm["linear_range"]["line_voltage_rms_at_limit"]["value"], 1, "V"),
        f(100 * spwm["linear_range"]["fraction_of_six_step_at_limit"]["value"], 1, "%"),
        f(groups[199]["line_voltage_rms"]["value"], 1, "V"), f(groups[401]["line_voltage_rms"]["value"], 1, "V"),
        f(spwm["current_ripple"]["ripple_rms"]["value"], 2, "A"), f(100 * spwm["current_ripple"]["ripple_rms_over_fundamental_rms"]["value"], 1, "%"),
        f(100 * spwm["line_voltage"]["thd"]["value"], 0, "%"),
    ]
    zero = zero_lab.analyse(op, 620.0)
    schemes, dwell = zero["schemes"], zero["space_vector"]["example_at_20_deg"]["space_vector_formula"]
    lesson_3 = [
        f(schemes["thi"]["reference_peak"]["value"], 3), f(schemes["spwm"]["minimum_dc_link_voltage_for_this_point"]["value"], 1, "V"),
        f(schemes["svm"]["minimum_dc_link_voltage_for_this_point"]["value"], 1, "V"), f(zero["sagging_dc_link"]["modulation_index_needed"]["value"], 3),
        f(zero["sagging_dc_link"]["reference_peak"]["svm"]["value"], 3), f(schemes["spwm"]["line_voltage_rms_at_limit"]["value"], 1, "V"),
        f(schemes["svm"]["line_voltage_rms_at_limit"]["value"], 1, "V"), f(dwell["d1"], 3), f(dwell["d2"], 3), f(dwell["d0"], 3),
        f(schemes["spwm"]["line_voltage_fundamental_rms"]["value"], 1, "V"), f(schemes["thi"]["pole_voltage_third_harmonic_peak"]["value"], 1, "V"),
        f(schemes["svm"]["pole_voltage_third_harmonic_peak"]["value"], 1, "V"), f(schemes["spwm"]["phase_current_ripple_rms"]["value"], 2, "A"),
        f(schemes["thi"]["phase_current_ripple_rms"]["value"], 2, "A"), f(schemes["svm"]["phase_current_ripple_rms"]["value"], 2, "A"),
        f(100 * zero["gain_in_linear_range"]["value"], 1, "%"), f(schemes["svm"]["modulation_index_limit"]["value"], 3),
        f(schemes["svm"]["reference_peak_per_modulation_index"]["value"], 3),
    ]
    currents = currents_lab.analyse(op, run_ngspice=False)
    closed, model, stress = currents["closed_forms"], currents["switched_model"], currents["device_stress"]
    position, loss = model["high_side_position"], stress["conduction_loss_example"]
    lesson_4 = [
        f(currents["operating_point"]["displacement_factor_at_bridge"]["value"], 3),
        f(op.modulation_index * op.bridge_displacement_factor, 3),
        f(closed["forward_current_avg"]["value"], 2, "A"), f(closed["forward_current_rms"]["value"], 2, "A"),
        f(closed["reverse_current_avg"]["value"], 2, "A"), f(closed["reverse_current_rms"]["value"], 2, "A"),
        f(closed["dc_link_current_avg"]["value"], 1, "A"), f(closed["dc_link_capacitor_current_rms"]["value"], 2, "A"),
        f(closed["dc_link_capacitor_current_rms"]["value"] / (op.current_peak / math.sqrt(2.0)), 2),
        f(position["forward_current_rms"]["value"], 2, "A"), f(model["dc_link_capacitor_current_rms"]["value"], 2, "A"),
        f(stress["peak_current"]["value"], 1, "A"), f(position["position_current_rms"]["value"], 2) + "²",
        f(loss["mosfet_position"]["loss"]["value"], 1, "W"), f(loss["igbt_with_diode_position"]["igbt_loss"]["value"], 2, "W"),
        f(loss["igbt_with_diode_position"]["diode_loss"]["value"], 2, "W"), f(loss["igbt_with_diode_position"]["loss"]["value"], 1, "W"),
    ]
    dq = dq_lab.analyse(op)
    state, margins, step = dq["steady_state"], dq["margins"], dq["step_response"]
    tenth = next(row for row in dq["bandwidth_sweep"] if row["crossover_target"] == "f_sw / 10")
    lesson_5 = [
        f(dq["transform"]["v_d"]["value"], 1, "V"), f(state["i_d"]["value"], 2, "A"), f(state["i_q"]["value"], 2, "A"),
        f(dq["transform"]["reactive_power"]["value"] / 1000.0, 2, "kvar"), f(state["bridge_voltage_d"]["value"], 1, "V"),
        f(state["bridge_voltage_q"]["value"], 1, "V"), f(state["bridge_voltage_magnitude"]["value"], 1, "V"),
        f(state["modulation_index"]["value"], 3), f(dq["controller"]["kp"]["value"], 2, "V/A"),
        f(dq["controller"]["ki"]["value"], 1, "V/(A·s)"), f(margins["phase_margin_delay_estimate"]["value"], 1) + "°",
        f(margins["gain_crossover"]["value"], 1, "Hz"), f(margins["phase_margin"]["value"], 1) + "°",
        f(margins["gain_margin"]["value"], 1, "dB"), f(100 * step["overshoot"]["value"], 1, "%"),
        f(1000 * step["settling_time_2_percent"]["value"], 2, "ms"), f(step["i_q_peak_deviation_with_decoupling"]["value"], 2, "A"),
        f(step["i_q_peak_deviation_without_decoupling"]["value"], 2, "A"), f(tenth["phase_margin"]["value"], 1) + "°",
        f(100 * tenth["step_overshoot"]["value"], 0, "%"), f(1000 * step["rise_time_10_90"]["value"], 1, "ms"),
        f(dq["transform"]["power_invariant_convention_for_comparison"]["v_d"]["value"], 0, "V"),
        f(step["bridge_voltage_peak"]["value"], 0, "V"), f(1000 * op.l_phase / 0.02, 0, "ms"),
    ]
    lesson_5.append(f(op.f_sw / 20.0, 1, "Hz"))
    # The operating point every lesson of the module starts from.
    design = [
        f(op.v_dc, 0, "V"), f(op.v_dc / 2.0, 0, "V"), f(op.v_ll_rms, 0, "V"), f(op.f_out, 0, "Hz"), str(op.pulses),
        f(op.power / 1000.0, 0, "kW"), f(op.power_factor, 1), f(1000 * op.l_phase, 1, "mH"), f(op.f_sw / 1000.0, 2, "kHz"),
        f(op.current_peak, 2, "A"), f(point["bridge_phase_voltage_peak"]["value"], 1, "V"), f(point["modulation_index"]["value"], 3),
    ]
    return {slug: numbers + design for slug, numbers in zip(LESSONS, (lesson_1, lesson_2, lesson_3, lesson_4, lesson_5))}


class WorkedExampleNumbers(unittest.TestCase):
    def test_every_number_taught_is_what_the_lab_computes(self):
        checks.numbers_come_from_the_lab(self, text, quoted_numbers(), GIVEN)

    def test_statements_about_agreement_hold(self):
        op = core.OperatingPoint()
        currents = currents_lab.analyse(op, run_ngspice=False)
        # Lesson 4 says: "The closed forms are within about 0.2 %."
        self.assertLess(max(abs(v["value"]) for v in currents["difference_closed_form_vs_switched_model"].values()), 0.0021)
        # Lesson 5 says: unstable at f_sw / 6, usable at f_sw / 20.
        sweep = {row["crossover_target"]: row for row in dq_lab.analyse(op)["bandwidth_sweep"]}
        self.assertFalse(sweep["f_sw / 6"]["stable"])
        self.assertTrue(sweep["f_sw / 20"]["stable"])
        # Lesson 3 asks whether 570 V is enough: it is not, 580 V is.
        self.assertGreater(dataclasses.replace(op, v_dc=570.0).modulation_index, core.LINEAR_LIMIT["svm"])
        self.assertLess(dataclasses.replace(op, v_dc=580.0).modulation_index, core.LINEAR_LIMIT["svm"])
        # Lesson 2 says the inductor impedance is about 200 times larger at the switching frequency.
        self.assertEqual(op.pulses, 201)

    def test_self_check_answers(self):
        self.assertAlmostEqual(math.sqrt(3.0 / 8.0) * 0.9 * 600.0, 331.0, delta=0.5)                      # lesson 2, question 1
        self.assertAlmostEqual(core.duty_cycle(0.5), 0.75)                                                # lesson 2, question 2
        self.assertAlmostEqual(700.0 / math.sqrt(2.0), 495.0, delta=0.5)                                  # lesson 3, question 2
        dwell = zero_lab.space_vector_dwell(1.0, math.radians(30.0))
        self.assertAlmostEqual(dwell["d1"], 0.433, places=3)                                              # lesson 3, question 5
        self.assertAlmostEqual(dwell["d0"], 0.134, places=3)
        closed = core.closed_form_currents(30.0, 1.0, 0.5)
        self.assertAlmostEqual(closed["forward_avg"], 6.65, places=2)                                     # lesson 4, question 2
        self.assertAlmostEqual(closed["forward_rms"], 12.7, places=1)
        self.assertAlmostEqual(1.5 * 326.6 * 10.0 / 1000.0, 4.90, places=2)                               # lesson 5, question 2
        self.assertAlmostEqual(90.0 - 360.0 * 1000.0 * 1.5 / 20000.0, 63.0)                               # lesson 5, question 4
        self.assertAlmostEqual(core.phase_voltages((1, 0, 0), 600.0)[0], 400.0)                           # lesson 1, question 3
        self.assertAlmostEqual(core.phase_voltages((1, 0, 0), 600.0)[1], -200.0)


class EditionsInStep(unittest.TestCase):
    def test_english_and_chinese_have_the_same_structure_and_numbers(self):
        checks.editions_in_step(self, text, LESSONS)

    def test_figures_follow_the_language(self):
        checks.figures_follow_the_language(self, text, LESSONS)


class FigureTests(unittest.TestCase):
    def test_committed_figures_are_what_the_script_draws(self):
        checks.committed_figures_are_drawn_by(self, figures, "scripts/build_inverter_figures.py")

    def test_every_figure_is_used_and_every_use_exists(self):
        checks.every_figure_is_used(self, text, LESSONS, figures.OUT)

    def test_figures_are_static_accessible_vector_images(self):
        checks.figures_are_static_accessible_vector_images(self, figures.OUT)


# The interactive figures of the five lessons, in the order each lesson links them.
STEPPED = dict(zip(LESSONS, (["l1-bridge-state"], ["l2-carrier-reference"], ["l3-references"], ["l4-who-conducts"], ["l5-step-response"])))


def volts(quantity: dict) -> str:
    """A voltage of the state table as the figures print it: signed, and a plain 0 for zero."""
    return "0 V" if round(quantity["value"]) == 0 else f(quantity["value"], 0, "V", sign=True)


def trimmed(value: float, digits: int) -> str:
    """A number without the zeros it does not need: 45, 25.8, 0.18, 0."""
    return f(value, digits).rstrip("0").rstrip(".")


def overshoot_percent(fraction: float) -> str:
    """An overshoot as the lessons print it: one decimal below ten percent, none above."""
    return f(max(100 * fraction, 0.0), 1 if 100 * fraction < 9.95 else 0)


class InverterInteractiveFigures(unittest.TestCase):
    """One figure of each lesson can be stepped through on the website; every frame shows what the lab computes."""

    def test_they_follow_the_contract(self):
        checks.interactive_figures_follow_the_contract(self, text, figures.OUT, STEPPED)

    def test_the_bridge_shows_the_lab_voltages_in_each_of_its_eight_states(self):
        rows = states_lab.analyse(800.0)["states"]
        self.assertEqual([tuple(row["state"][leg] for leg in "abc") for row in rows], list(states_lab.STATES))
        values, wanted = [], []
        for row in rows:
            triple = "({a}, {b}, {c})".format(**row["state"])
            shown = {name: volts(q) for name, q in row["line_voltages"].items()}
            shown.update({leg + "n": volts(q) for leg, q in row["phase_voltages_vs_n"].items()})
            shown["nO"] = volts(row["common_mode_voltage_nO"])
            readouts = [shown["ab"], shown["an"], shown["nO"]]
            values.append(f"{row['name']} {triple}")
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": [triple] + [f"v{name} = {text}" for name, text in shown.items()]})
            # What a physicist checks in every state: no voltage is left over round the load, and a pole voltage is
            # the phase voltage plus that of the star point.
            self.assertAlmostEqual(sum(q["value"] for q in row["line_voltages"].values()), 0.0)
            self.assertAlmostEqual(sum(q["value"] for q in row["phase_voltages_vs_n"].values()), 0.0)
            for leg in "abc":
                self.assertAlmostEqual(row["phase_voltages_vs_n"][leg]["value"] + row["common_mode_voltage_nO"]["value"], row["pole_voltages_vs_O"][leg]["value"])
        checks.frames_show(self, figures.OUT, "l1-bridge-state", values, wanted)
        # The plain figure is the state the caption names, and the state of the worked example shows its numbers.
        self.assertEqual(checks.manifest(figures.OUT, "l1-bridge-state")["default"], values.index("V1 (1, 0, 0)"))
        self.assertIn("state (1, 0, 0)", text(LESSONS[0]))
        example = dict(catalogue.split_sections(text(LESSONS[0])))["Worked example"]
        self.assertIn("V2 = (1, 1, 0)", example)
        for string in wanted[values.index("V2 (1, 1, 0)")]["drawn"][1:]:
            self.assertIn(string.split(" = ")[1], example)
        # The two zero states put no voltage on the load, and only they do.
        for value, row in zip(values, wanted):
            self.assertEqual(row["drawn"][1:7] == [f"v{name} = 0 V" for name in ("ab", "bc", "ca", "an", "bn", "cn")], value[:2] in ("V0", "V7"))

    def test_carrier_and_reference_show_the_lab_values_for_every_modulation_index(self):
        result = spwm_lab.analyse(core.OperatingPoint())
        rows, values, wanted = result["against_modulation_index"], [], []
        for row in rows:
            m_index, low, high = v(row["modulation_index"]), 100 * v(row["duty_cycle_smallest"]), 100 * v(row["duty_cycle_largest"])
            pole, line = f(v(row["pole_voltage_fundamental_peak"]), 0, "V"), f(v(row["line_voltage_fundamental_rms"]), 0, "V")
            values.append(f"M = {f(m_index, 2)}")
            wanted.append({"readouts": {"en": [pole, line, f"{f(low, 0)} % to {f(high, 0)} %"], "zh-CN": [pole, line, f"{f(low, 0)}% 至 {f(high, 0)}%"]},
                           "drawn": [f"M = {f(m_index, 2)}", pole, line]})
        checks.frames_show(self, figures.OUT, "l2-carrier-reference", values, wanted)
        # The fundamental is proportional to the modulation index; the plain figure is the operating point of the
        # worked example, and the last step is the end of the linear range.
        gains = [v(row["line_voltage_fundamental_rms"]) / v(row["modulation_index"]) for row in rows]
        self.assertAlmostEqual(max(gains), min(gains), places=6)
        default = rows[checks.manifest(figures.OUT, "l2-carrier-reference")["default"]]
        self.assertTrue(default["is_the_operating_point"])
        self.assertEqual(v(default["modulation_index"]), v(result["operating_point"]["modulation_index"]))
        self.assertIn(f"= {f(v(default['modulation_index']), 3)}", dict(catalogue.split_sections(text(LESSONS[1])))["Worked example"])
        self.assertAlmostEqual(v(rows[-1]["line_voltage_fundamental_rms"]), v(result["linear_range"]["line_voltage_rms_at_limit"]), places=6)
        self.assertEqual((v(rows[-1]["duty_cycle_smallest"]), v(rows[-1]["duty_cycle_largest"])), (0.0, 1.0))

    def test_the_references_show_the_lab_values_for_each_added_signal(self):
        sag = zero_lab.analyse(core.OperatingPoint(), 620.0)["sagging_dc_link"]
        rows, needed, wanted = sag["by_scheme"], f(v(sag["modulation_index_needed"]), 2), []
        self.assertEqual([row["scheme"] for row in rows], list(zero_lab.SCHEMES))
        for row in rows:
            peak, added = f(v(row["reference_peak"]), 2), trimmed(v(row["injected_signal_peak"]), 2)
            inside = row["inside_carrier_range"]
            wanted.append({"readouts": {"en": [peak, added, "inside the carrier range" if inside else "beyond the carrier range"],
                                        "zh-CN": [peak, added, "在载波范围之内" if inside else "超出载波范围"]},
                           "drawn": [f" {peak}", f" {added}", f" {needed}"]})  # its own peak, that of the added signal, and that of the sine alone
        checks.frames_show(self, figures.OUT, "l3-references", ["Sine alone", "One-sixth third harmonic", "Min-max (space-vector)"], wanted)
        # The sine alone has the peak the lesson names and leaves the range; both added signals bring it back to the
        # same peak, which the lesson's caption and text describe for the third harmonic, the plain figure.
        self.assertEqual([row["inside_carrier_range"] for row in rows], [False, True, True])
        self.assertEqual(f(v(rows[0]["reference_peak"]), 2), needed)
        self.assertAlmostEqual(v(rows[1]["reference_peak"]), v(rows[2]["reference_peak"]), places=6)
        self.assertEqual(rows[checks.manifest(figures.OUT, "l3-references")["default"]]["scheme"], "thi")
        self.assertIn(f"one-sixth third harmonic, at $$M$$ = {needed}", text(LESSONS[2]))

    def test_who_conducts_shows_the_lab_values_for_every_angle_of_lag(self):
        result = currents_lab.analyse(core.OperatingPoint(), run_ngspice=False)
        rows, values, wanted = result["against_current_angle"], [], []
        for row in rows:
            angle = trimmed(v(row["current_lag_angle"]), 1) + "°"
            amps = [f(v(row[key]), 1, "A") for key in ("forward_current_avg", "reverse_current_avg", "forward_current_rms", "reverse_current_rms")]
            readouts = amps[:2] + [f(v(row["modulation_index_times_displacement_factor"]), 2)]
            values.append(angle)
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": readouts + amps[2:] + [f" {angle}"]})
        checks.frames_show(self, figures.OUT, "l4-who-conducts", values, wanted)
        # The further the current falls behind, the more of it the diode carries; the plain figure is the operating
        # point of the worked example.
        switch, diode = [v(row["forward_current_avg"]) for row in rows], [v(row["reverse_current_avg"]) for row in rows]
        self.assertEqual(switch, sorted(switch, reverse=True))
        self.assertEqual(diode, sorted(diode))
        default = rows[checks.manifest(figures.OUT, "l4-who-conducts")["default"]]
        self.assertTrue(default["is_the_operating_point"])
        position = result["switched_model"]["high_side_position"]
        self.assertEqual(v(default["forward_current_avg"]), v(position["forward_current_avg"]))
        self.assertEqual(v(default["reverse_current_avg"]), v(position["reverse_current_avg"]))
        self.assertIn(f"= {f(v(default['modulation_index_times_displacement_factor']), 3)}", dict(catalogue.split_sections(text(LESSONS[3])))["Worked example"])

    def test_the_step_response_shows_the_lab_values_for_every_crossover(self):
        result = dq_lab.analyse(core.OperatingPoint())
        rows, values, wanted = result["step_response_sweep"], [], []
        for row, divisor in zip(rows, dq_lab.STEP_DIVISORS):
            margin, settled = f(v(row["phase_margin"]), 1) + "°", f(1000 * v(row["settling_time_2_percent"]), 2, "ms")
            overshoot = overshoot_percent(v(row["overshoot"]))
            values.append(f"1/{divisor:g}")
            wanted.append({"readouts": {"en": [margin, f"{overshoot} %", settled], "zh-CN": [margin, f"{overshoot}%", settled]},
                           "drawn": [f" 1/{divisor:g}", margin, settled, f" {overshoot}"]})
        checks.frames_show(self, figures.OUT, "l5-step-response", values, wanted)
        # A higher crossover costs phase margin and buys overshoot; the plain figure is the design of the worked
        # example, with the numbers the lesson quotes for it.
        margins, overshoots = [v(row["phase_margin"]) for row in rows], [v(row["overshoot"]) for row in rows]
        self.assertEqual(margins, sorted(margins, reverse=True))
        self.assertEqual(overshoots, sorted(overshoots))
        default = checks.manifest(figures.OUT, "l5-step-response")["default"]
        self.assertEqual(values[default], "1/20")
        self.assertEqual(v(rows[default]["overshoot"]), v(result["step_response"]["overshoot"]))
        self.assertAlmostEqual(v(rows[default]["phase_margin"]), v(result["margins"]["phase_margin"]))
        example = dict(catalogue.split_sections(text(LESSONS[4])))["Worked example"]
        self.assertIn(wanted[default]["readouts"]["en"][0], example)
        self.assertIn(wanted[default]["readouts"]["en"][1], example)
        # Every response stays inside the axes of the frames, which are the same for all steps.
        state = dq_lab.steady_state(core.OperatingPoint(), 0.02)
        for row in rows:
            for decoupling in (True, False):
                trace = dq_lab.simulate_step(core.OperatingPoint(), 0.02, v(row["kp"]), v(row["ki"]), 0.1, decoupling=decoupling, periods=30)["trace"]
                self.assertTrue(all(18.0 < d < 22.2 for _, d, *_ in trace), row["crossover_target"])
                self.assertTrue(all(-0.45 < q_ - state["i_q"] < 0.25 for _, _, q_, *_ in trace), row["crossover_target"])


class PictureFirstFormRules(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for path in ("schemas", "curriculum", "references", "labs", "assets"):
            shutil.copytree(ROOT / path, self.root / path)
        self.lesson = self.root / "curriculum/power-electronics/ac-dc-and-dc-ac/sine-triangle-pwm.md"

    def tearDown(self):
        self.temp.cleanup()

    def rewrite(self, function, path: Path | None = None) -> None:
        path = path or self.lesson
        path.write_text(function(path.read_text(encoding="utf-8")), encoding="utf-8")

    def refused(self, pattern: str) -> None:
        with self.assertRaisesRegex(ValueError, pattern):
            catalogue.build(self.root)

    def test_the_pilot_lessons_are_registered_in_the_form(self):
        lessons = {row["slug"]: row for row in catalogue.build()[catalogue.LESSONS_OUT]["lessons"]}
        for slug in LESSONS:
            for suffix, language in (("", "en"), ("-zh", "zh-CN")):
                row = lessons[slug + suffix]
                # The lesson on the current loop is taught with the control module, after the inverter is built.
                module = "pe.control" if slug == "dq-frame-and-current-loop" else "pe.inverters"
                self.assertEqual((row["format"], row["language"], row["module"]), ("aipe-lesson-v3", language, module))
                self.assertTrue(row["labs"])
                self.assertEqual(row["translations"], {"en": slug, "zh-CN": slug + "-zh"})
            self.assertEqual(lessons[slug + "-zh"]["translation_status"], "machine-translation")
            self.assertEqual(lessons[slug]["sources_verification"], "not-verified-online")

    def test_section_without_a_figure_is_refused(self):
        self.rewrite(lambda t: re.sub(r"!\[[^\]]*\]\([^)]*l2-duty-cycle\.svg\)\n", "", t))
        self.refused("exactly one figure")

    def test_missing_caption_is_refused(self):
        self.rewrite(lambda t: t.replace("*Figure 2.", "Figure 2."))
        self.refused("without a caption")

    def test_missing_alternative_text_is_refused(self):
        self.rewrite(lambda t: re.sub(r"!\[[^\]]*\]\(([^)]*l2-spectrum\.svg)\)", r"![spectrum](\1)", t))
        self.refused("alternative text")

    def test_figure_outside_assets_is_refused(self):
        self.rewrite(lambda t: t.replace("../../../assets/power-electronics/three-phase-inverter/l2-spectrum.svg", "../../../labs/buck_open.py"))
        self.refused("vector image under assets")

    def test_wrong_sections_are_refused(self):
        self.rewrite(lambda t: t.replace("## Try it", "## Laboratory"))
        self.refused("picture-first lesson sections")

    def test_too_few_idea_sections_are_refused(self):
        self.rewrite(lambda t: re.sub(r"## Why the current is smooth.*?(?=## Worked example)", "", t, flags=re.S))
        self.rewrite(lambda t: re.sub(r"## Where the harmonics go.*?(?=## Worked example)", "", t, flags=re.S))
        self.refused("four to six idea sections")

    def test_four_objectives_are_refused(self):
        self.rewrite(lambda t: t.replace("## The key picture", "- One objective too many.\n\n## The key picture", 1))
        self.refused("three at most")

    def test_four_questions_are_refused(self):
        self.rewrite(lambda t: re.sub(r"^5\. The switching frequency is doubled.*\n", "", t, flags=re.M))
        self.refused("self-check questions")

    def test_long_paragraph_is_refused(self):
        self.rewrite(lambda t: t.replace("## Worked example\n", "## Worked example\n\nOne. Two. Three. Four.\n", 1))
        self.refused("more than 3 sentences")

    def test_too_many_words_are_refused(self):
        filler = "\n\n".join("These words only make the lesson longer than its form allows. " * 3 for _ in range(12))
        self.rewrite(lambda t: t.replace("## Worked example\n", "## Worked example\n\n" + filler + "\n", 1))
        self.refused("words outside captions")

    def test_too_many_numbers_in_the_worked_example_are_refused(self):
        # The limit itself: one number more than allowed is refused, the allowed count passes.
        example = dict(catalogue.split_sections(self.lesson.read_text(encoding="utf-8")))["Worked example"]
        room = catalogue.VISUAL_EXAMPLE_NUMBERS - len(catalogue.example_numbers(example))
        original = self.lesson.read_text(encoding="utf-8")
        room -= len(catalogue.worded_numbers(example, "en"))
        words = ("about a seventh of it", "nine times as much", "two thirds of the rating", "a fifth low", "twice that")
        for extras, accepted in (
            ([f"{7000 + k}.5 V" for k in range(room)], True),
            ([f"{7000 + k}.5 V" for k in range(room + 1)], False),
            # A number written as a fraction or a multiple counts like any other.
            (list(words[:room]), True),
            (list(words[:room + 1]), False),
            # A name that only looks like one does not.
            ([f"{7000 + k}.5 V" for k in range(room)] + ["one half-bridge leg"], True),
        ):
            self.assertEqual(len(extras), len(set(extras)))
            self.lesson.write_text(original.replace("## Worked example\n", f"## Worked example\n\nAlso {', '.join(extras)}.\n", 1), encoding="utf-8")
            if accepted:
                catalogue.build(self.root)
            else:
                self.refused("numbers in its worked example")

    def test_chinese_lesson_must_use_chinese_figures(self):
        path = self.lesson.with_name("sine-triangle-pwm.zh-CN.md")
        self.rewrite(lambda t: t.replace("l2-spectrum.zh-CN.svg", "l2-spectrum.svg"), path)
        self.refused("Chinese edition of the figure")

    def test_figure_without_a_narrow_edition_is_refused(self):
        (self.root / "assets/power-electronics/three-phase-inverter/l2-spectrum.narrow.svg").unlink()
        self.refused("narrow edition")

    def test_bare_bar_inside_mathematics_is_refused(self):
        self.rewrite(lambda t: t.replace("\\lvert E", "|E", 1))
        self.refused("bare \\| inside mathematics")

    def test_lesson_without_a_lab_is_refused(self):
        path = self.root / "curriculum/catalogue.json"
        rows = json.loads(path.read_text(encoding="utf-8"))
        next(r for r in rows if r["slug"] == "sine-triangle-pwm")["labs"] = []
        path.write_text(json.dumps(rows), encoding="utf-8")
        self.refused("needs a lab")


if __name__ == "__main__":
    unittest.main()
