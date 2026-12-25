"""The module "Power devices and gate driving": every number quoted in a worked example is computed by its lab, the
statements the lessons make about those numbers hold, the English and Chinese editions are in step, and the figures
are current, safe to serve and referenced."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import device_core as dev  # noqa: E402
import device_datasheet as datasheet_lab  # noqa: E402
import device_quadrants as quadrants_lab  # noqa: E402
import device_switching as switching_lab  # noqa: E402
import gate_drive_dead_time as dead_time_lab  # noqa: E402
import gate_drive_high_side as high_side_lab  # noqa: E402
import gate_drive_sizing as sizing_lab  # noqa: E402
import build_device_figures as figures  # noqa: E402
import visual_lesson_checks as checks  # noqa: E402

f = checks.f
FOLDERS = {
    "the-ideal-switch-and-real-devices": "devices-and-components",
    "reading-a-power-device-datasheet": "devices-and-components",
    "conduction-and-switching-behaviour": "devices-and-components",
    "gate-drive-requirements": "practical-design",
    "high-side-driving-and-isolation": "practical-design",
    "dead-time-miller-turn-on-and-protection": "practical-design",
}
LESSONS = tuple(FOLDERS)
MODULES = {"devices-and-components": "pe.devices", "practical-design": "pe.gate-driving"}
M = dev.MOSFET

# What a lesson states and does not compute: angles, harmonic orders, round figures, device classes and the assumed
# parameters it names. Everything else a lesson teaches with must be a value of quoted_numbers().
GIVEN = dict(zip(LESSONS, (
    ["1.0", "30", "80", "650"],
    ["25", "1.3", "100", "12", "18"],
    ["18", "12", "10"],
    ["10", "90", "20", "22", "12"],
    ["100", "10", "90", "50", "0.5"],
    ["25"],
)))


def text(slug: str, language: str = "en") -> str:
    name = f"{slug}{'.zh-CN' if language == 'zh-CN' else ''}.md"
    return (ROOT / "curriculum/power-electronics" / FOLDERS[slug] / name).read_text(encoding="utf-8")


def v(quantity: dict) -> float:
    return quantity["value"]


def quoted_numbers() -> dict[str, list[str]]:
    """For each lesson: what its labs compute now, formatted as the lessons print it. A lesson quotes some of these
    and its lab prints them all; no other computed number may appear in the lesson."""
    quadrants = quadrants_lab.analyse()
    cold, hot, position = quadrants["on_state"]["cold_25C"], quadrants["on_state"]["hot"], quadrants["inverter_position"]
    peak = dev.simulate("off").metrics["v_ds_peak"]
    lesson_1 = [
        f(v(cold["mosfet_drop"]), 2, "V"), f(v(hot["mosfet_drop"]), 2, "V"), f(v(cold["igbt_drop"]), 2, "V"),
        f(v(cold["crossover_current"]), 1, "A"), f(v(hot["crossover_current"]), 1, "A"),
        f(v(position["position_current_rms"]), 2, "A"), f(v(position["position_current_rms"]), 2) + "²",
        f(v(position["mosfet_loss_hot"]), 2, "W"), f(v(position["igbt_loss"]), 2, "W"), f(v(position["diode_loss"]), 2, "W"),
        f(v(position["igbt_with_diode_loss"]), 2, "W"),
        f(100 * v(quadrants["inverter_position_requirement"]["voltage_utilisation_of_1200V_device"]), 0, "%"),
        f(peak, 0, "V"), f(0.8 * M.v_rated, 0, "V"),
    ]
    sheet = datasheet_lab.analyse()
    hot_row = next(r for r in sheet["on_resistance"] if v(r["junction_temperature"]) == 150.0)
    caps = {v(r["drain_source_voltage"]): r for r in sheet["capacitances"]}
    charge, gate, rating = sheet["output_charge"], sheet["gate_charge"], sheet["current_rating"]
    lesson_2 = [
        f(1e3 * v(hot_row["typical"]), 1, "mΩ"), f(1e3 * v(hot_row["maximum"]), 1, "mΩ"),
        f(1e12 * v(caps[0.0]["c_oss"]), 0, "pF"), f(1e12 * v(caps[800.0]["c_oss"]), 1, "pF"),
        f(1e9 * v(charge["q_oss"]), 1, "nC"), f(1e6 * v(charge["e_oss"]), 1, "μJ"),
        f(1e12 * v(charge["charge_equivalent_capacitance"]), 1, "pF"), f(1e12 * v(charge["energy_equivalent_capacitance"]), 1, "pF"),
        f(1e6 * v(charge["energy_if_c_oss_at_voltage_were_constant"]), 1, "μJ"),
        f(1e9 * v(gate["q_gs"]), 1, "nC"), f(1e9 * v(gate["q_gd"]), 1, "nC"), f(1e9 * v(gate["q_g"]), 1, "nC"),
        f(v(gate["plateau_voltage"]), 2, "V"),
        f(v(rating["headline_at_25C_case"]["power_limit"]), 0, "W"), f(v(rating["headline_at_25C_case"]["continuous_current"]), 1, "A"),
        f(v(rating["at_case_temperature"]["power_limit"]), 0, "W"), f(v(rating["at_case_temperature"]["continuous_current"]), 1, "A"),
        f(v(sheet["in_use"]["junction_temperature"]), 1, "°C"),
    ]
    switching = switching_lab.analyse()
    estimate, model, average, igbt = switching["estimate"], switching["circuit_model"], switching["inverter_average"], switching["igbt"]
    on, off = estimate["turn_on"], estimate["turn_off"]
    lesson_3 = [
        f(v(switching["gate_charge"]["plateau_voltage"]), 2, "V"),
        f(1e9 * v(on["delay"]), 1, "ns"), f(1e9 * v(on["current_rise"]), 1, "ns"), f(1e9 * v(on["voltage_fall"]), 1, "ns"),
        f(1e9 * (v(on["current_rise"]) + v(on["voltage_fall"])), 1, "ns"),
        f(1e9 * v(switching["gate_charge"]["q_gd"]), 1, "nC"), f(1e6 * v(on["overlap_energy"]), 1, "μJ"),
        f(1e9 * v(switching["capacitive"]["q_oss"]), 1, "nC"), f(1e6 * v(switching["capacitive"]["turn_on_loss_of_a_leg"]), 1, "μJ"),
        f(1e6 * v(on["energy_with_capacitive_part"]), 1, "μJ"),
        f(1e6 * v(model["turn_on"]["energy_dissipated_in_channel"]), 1, "μJ"), f(v(model["turn_on"]["drain_current_peak"]), 1, "A"),
        f(1e6 * v(off["overlap_energy"]), 1, "μJ"), f(1e6 * v(model["turn_off"]["energy_dissipated_in_channel"]), 1, "μJ"),
        f(v(model["turn_off"]["drain_voltage_peak"]), 0, "V"), f(1e6 * v(model["energy_per_switching_period"]), 1, "μJ"),
        f(v(average["mosfet_switching_loss"]), 2, "W"), f(1e3 * v(igbt["energy_per_switching_period"]), 2, "mJ"),
        f(v(igbt["ratio_to_mosfet"]), 1), f(v(average["igbt_switching_loss"]), 2, "W"),
        f(v(model["turn_on"]["dv_dt"]) / 1e9, 1, "V/ns"), f(v(model["turn_off"]["dv_dt"]) / 1e9, 1, "V/ns"),
        f(v(estimate["gate_current_at_plateau_on"]), 3, "A"), f(1e9 * v(estimate["gate_time_constant"]), 1, "ns"),
        f(1e9 * v(estimate["input_capacitance"]), 2, "nF"), f(v(model["turn_on_current_above_load_at_peak"]), 1, "A"),
        f(1e9 * v(off["voltage_rise"]), 1, "ns"), f(1e9 * v(off["current_fall"]), 1, "ns"),
    ]
    sizing = sizing_lab.analyse()
    power, current, sized, overshoot = sizing["drive_power"], sizing["peak_current"], sizing["sizing"], sizing["overshoot"]
    first = sized["first_value_from_gate_charge"]
    lesson_4 = [
        f(1e9 * v(power["gate_charge"]), 1, "nC"), f(1e6 * v(power["energy_per_period"]), 2, "μJ"), f(1e3 * v(power["power"]), 1, "mW"),
        f(1e3 * v(power["average_supply_current"]), 2, "mA"), f(v(current["peak_gate_current"]), 2, "A"),
        f(v(current["gate_current_at_plateau_on"]), 2, "A"), f(v(current["gate_current_at_plateau_off"]), 2, "A"),
        f(v(model["turn_on"]["dv_dt"]) / 1e9, 1, "V/ns"), f(v(model["turn_off"]["dv_dt"]) / 1e9, 1, "V/ns"),
        f(v(sized["turn_on_resistance"]), 1, "Ω"), f(v(sized["turn_off_resistance"]), 1, "Ω"),
        f(1e3 * v(sized["energy_per_period_reference"]), 3, "mJ"), f(1e3 * v(sized["energy_per_period"]), 3, "mJ"),
        f(v(sized["energy_ratio_to_reference"]), 2), f(v(sized["average_switching_loss_of_a_position"]), 2, "W"),
        f(v(sized["average_switching_loss_of_a_position_reference"]), 2, "W"), f(v(overshoot["turn_off_peak_voltage_sized"]), 0, "V"),
        f(v(overshoot["margin_to_design_limit"]), 0, "V"),
        f(v(current["gate_current_while_voltage_falls_from_model"]), 2, "A"), f(1e9 * v(first["voltage_transition_time"]), 0, "ns"),
        f(v(first["plateau_gate_current"]), 2, "A"), f(v(first["total_gate_resistance"]), 1, "Ω"),
        f(v(first["external_gate_resistance"]), 1, "Ω"), f(v(sized["turn_on_dv_dt_at_a_tenth_of_the_current"]) / 1e9, 1, "V/ns"),
        f(v(sized["turn_on_dv_dt_hot"]) / 1e9, 1, "V/ns"),
    ]
    high = high_side_lab.analyse()
    boot, pwm, clamp, isolated = high["bootstrap"], high["bootstrap"]["ordinary_pwm"], high["bootstrap"]["with_clamp"], high["isolated"]
    lesson_5 = [
        f(v(high["switch_node"]["steepest_dv_dt"]) / 1e9, 1, "V/ns"),
        f(v(high["switch_node"]["turn_on_dv_dt_10_90_lowest"]) / 1e9, 1, "V/ns"),
        f(v(high["switch_node"]["turn_on_dv_dt_10_90_highest"]) / 1e9, 1, "V/ns"),
        f(v(high["switch_node"]["gate_resistance_on"]), 1, "Ω"), f(v(high["switch_node"]["gate_resistance_off"]), 1, "Ω"),
        f(v(boot["bootstrap_voltage"]), 1, "V"),
        f(1e9 * v(boot["gate_charge_0V_to_bootstrap_voltage"]), 1, "nC"), f(1e6 * v(pwm["on_time"]), 1, "μs"),
        f(1e9 * (v(pwm["charge_per_period"]) - v(boot["gate_charge_0V_to_bootstrap_voltage"])), 1, "nC"),
        f(1e9 * v(pwm["charge_per_period"]), 1, "nC"), f(1e6 * v(pwm["smallest_capacitance"]), 3, "μF"),
        f(1e6 * v(pwm["chosen_capacitance"]), 2, "μF"), f(1e6 * v(pwm["recharge_time_3_tau"]), 1, "μs"),
        f(100 * v(pwm["largest_duty_cycle_of_upper_switch"]), 1, "%"), f(1e3 * v(clamp["on_time"]), 2, "ms"),
        f(1e6 * v(clamp["charge"]), 2, "μC"), f(1e6 * v(clamp["smallest_capacitance"]), 2, "μF"),
        f(1e3 * v(isolated["gate_power"]), 1, "mW"), f(v(isolated["supply_power"]), 3, "W"),
        f(v(isolated["common_mode_current_signal_isolator"]), 3, "A"), f(v(isolated["common_mode_current_supply"]), 3, "A"),
        f(v(isolated["immunity_needed_with_factor_two"]) / 1e9, 0, "V/ns"),
    ]
    dead = dead_time_lab.analyse()
    timing, cost, long, short = dead["timing"], dead["cost"]["chosen"], dead["cost"]["two_microseconds"], dead["short_circuit"]
    cases = {(v(c["off_resistance_external"]), v(c["off_voltage"])): c for c in dead["induced_gate_voltage"]}
    r_off = dev.R_G_OFF_EXT
    lesson_6 = [
        f(1e9 * max(v(c["outgoing_channel_off_after"]) for c in timing["cases"]), 1, "ns"),
        f(1e9 * min(v(c["incoming_gate_at_threshold_after"]) for c in timing["cases"]), 1, "ns"),
        f(1e9 * v(timing["overlap_without_dead_time"]), 1, "ns"), f(1e9 * v(timing["smallest_safe_dead_time"]), 1, "ns"),
        f(1e9 * v(timing["chosen_dead_time"]), 0, "ns"),
        f(v(cost["average_voltage_error_per_period"]), 3, "V"), f(v(cost["fundamental_voltage_error_peak"]), 2, "V"),
        f(100 * v(cost["fundamental_error_over_bridge_voltage"]), 2, "%"), f(100 * v(long["fundamental_error_over_bridge_voltage"]), 1, "%"),
        f(v(long["fifth_harmonic_current_peak"]), 2, "A"), f(100 * v(long["fifth_harmonic_current_over_fundamental"]), 1, "%"),
        f(v(cases[(r_off, -4.0)]["threshold_when_hot"]), 2, "V"), f(v(cases[(r_off, -4.0)]["peak_gate_voltage"]), 2, "V"),
        f(v(cases[(r_off, -4.0)]["channel_current_at_the_peak"]), 2, "A"), f(v(cases[(r_off, 0.0)]["peak_gate_voltage"]), 2, "V"),
        f(v(cases[(r_off, 0.0)]["channel_current_at_the_peak"]), 1, "A"),
        f(v(cases[(0.0, -4.0)]["peak_gate_voltage"]), 2, "V"), f(v(cases[(0.0, 0.0)]["peak_gate_voltage"]), 2, "V"),
        f(dev.R_G_ON_EXT, 1, "Ω"), f(r_off, 1, "Ω"),
        f(v(short["short_circuit_current_hot"]), 1, "A"), f(v(short["ratio_to_load_current"]), 1),
        f(v(short["power_in_the_device"]) / 1e3, 1, "kW"), f(v(short["energy_at_withstand_time"]), 3, "J"),
        f(v(short["normal_turn_off"]["total_gate_resistance"]), 1, "Ω"),
        f(v(short["normal_turn_off"]["current_slope"]) / 1e9, 1, "A/ns"), f(v(short["normal_turn_off"]["overshoot"]), 0, "V"),
        f(v(short["normal_turn_off"]["peak_voltage"]), 0, "V"), f(v(short["soft_turn_off"]["allowed_current_slope"]) / 1e9, 1, "A/ns"),
        f(v(short["soft_turn_off"]["total_gate_resistance"]), 1, "Ω"),
        f(1e9 * v(short["soft_turn_off"]["time_until_channel_is_off"]), 0, "ns"), f(1e6 * v(short["time_from_fault_to_off"]), 2, "μs"),
        f(100 * v(short["share_of_withstand_time"]), 0, "%"),
    ]
    lesson_1 += [
        f(v(cold["mosfet_drop"]), 1, "V"), f(dev.I_LOAD * v(cold["mosfet_drop"]), 0, "W"), f(dev.V_DC * dev.I_LOAD / 1000.0, 0, "kW"),
        f(M.v_rated, 0, "V"),
    ]
    lesson_2.append(f(M.r_on(dev.T_HOT) / M.r_on(25.0), 1))
    lesson_4.append(f(0.8 * M.v_rated, 0, "V"))
    lesson_6.append(f(0.8 * M.v_rated, 0, "V"))
    # The switch position every lesson of the two modules works on, and the representative device at both temperatures.
    design = [
        f(dev.INVERTER.power / 1000.0, 0, "kW"), f(dev.V_DC, 0, "V"), f(dev.I_LOAD, 2, "A"), f(dev.I_LOAD, 1, "A"),
        f(dev.F_SW / 1000.0, 2, "kHz"), f(dev.T_HOT, 0, "°C"), f(1000 * M.r_on(25.0), 0, "mΩ"), f(1000 * M.r_on(dev.T_HOT), 0, "mΩ"),
    ]
    return {slug: numbers + design for slug, numbers in zip(LESSONS, (lesson_1, lesson_2, lesson_3, lesson_4, lesson_5, lesson_6))}


class WorkedExampleNumbers(unittest.TestCase):
    def test_every_number_taught_is_what_the_lab_computes(self):
        checks.numbers_come_from_the_lab(self, text, quoted_numbers(), GIVEN)

    def test_statements_about_the_numbers_hold(self):
        # Lesson 1: on at 22.7 A and 0.9 V is 21 W; full current at full voltage is 18 kW.
        self.assertAlmostEqual(dev.I_LOAD ** 2 * M.r_on(), 21.0, delta=0.5)
        self.assertAlmostEqual(dev.V_DC * dev.I_LOAD / 1e3, 18.0, delta=0.2)
        # Lesson 2: hot resistance 1.4 times; a constant capacitance gives a quarter too little energy; at half the
        # voltage the energy is more than a quarter; a higher drain voltage lengthens the plateau and leaves Q_GS.
        self.assertAlmostEqual(M.r_on(150.0) / M.r_on(25.0), 1.4)
        self.assertAlmostEqual(0.5 * M.c_oss(800.0) * 800.0 ** 2 / M.e_oss(800.0), 0.75, delta=0.02)
        self.assertGreater(M.e_oss(400.0), M.e_oss(800.0) / 4.0)
        low, high = dev.gate_charge(v_dc=400.0), dev.gate_charge(v_dc=800.0)
        self.assertGreater(high["q_gd"], 1.2 * low["q_gd"])
        self.assertAlmostEqual(high["q_gs"] / low["q_gs"], 1.0, delta=0.05)
        self.assertGreater(dev.gate_charge(current=40.0)["plateau"], high["plateau"])
        # Lesson 3: the estimate is close at turn-on and three times too high at turn-off; at 5 A turn-on costs more.
        comparison = switching_lab.analyse(average=False)["comparison"]
        self.assertAlmostEqual(comparison["turn_on_model_over_estimate"]["value"], 0.8, delta=0.05)
        self.assertAlmostEqual(1.0 / comparison["turn_off_model_over_estimate"]["value"], 3.0, delta=0.1)
        small = dev.switching_summary(M, dev.V_DC, 5.0)
        self.assertGreater(small["on"]["e_channel"], 10.0 * small["off"]["e_channel"])
        # Lesson 2, answer 4: the plateau charge at 400 V and at 800 V.
        self.assertEqual((f(1e9 * low["q_gd"], 1), f(1e9 * high["q_gd"], 1)), ("22.0", "29.8"))
        # Lesson 4: the first attempt is too fast for 20 V/ns; the design in device_core is what the lab sizes.
        sized = sizing_lab.analyse()["sizing"]
        self.assertAlmostEqual(sized["turn_on_resistance"]["value"], dev.R_G_ON_EXT, delta=0.05)
        self.assertAlmostEqual(sized["turn_off_resistance"]["value"], dev.R_G_OFF_EXT, delta=0.05)
        self.assertGreater(dev.simulate("on").metrics["dv_dt"], 20e9)
        # Lesson 5: the clamp needs twenty times the capacitance; at 50 kHz the smallest capacitance falls.
        boot = high_side_lab.analyse()["bootstrap"]
        self.assertAlmostEqual(boot["with_clamp"]["ratio_to_ordinary_pwm"]["value"], 20.0, delta=0.5)
        self.assertLess(high_side_lab.analyse(f_sw=50e3)["bootstrap"]["ordinary_pwm"]["smallest_capacitance"]["value"],
                        boot["ordinary_pwm"]["smallest_capacitance"]["value"])
        # Lesson 6: the hot fault current is nine times the load current; the third command of "Try it" is refused;
        # the sized turn-off resistance alone does not keep the off switch off, the clamp with -4 V does.
        self.assertAlmostEqual(M.saturation_current(M.v_gs_on, dev.T_HOT) / dev.I_LOAD, 9.0, delta=0.1)
        with self.assertRaisesRegex(ValueError, "would not survive"):
            dead_time_lab.analyse(blanking=3e-6)
        cases = {(c["off_resistance_external"]["value"], c["off_voltage"]["value"]): c["stays_off"]
                 for c in dead_time_lab.analyse()["induced_gate_voltage"]}
        self.assertEqual(cases, {(dev.R_G_OFF_EXT, -4.0): False, (dev.R_G_OFF_EXT, 0.0): False, (0.0, -4.0): True, (0.0, 0.0): False})

    def test_self_check_answers(self):
        self.assertAlmostEqual(0.9 / (0.025 - 0.015), 90.0)                       # lesson 1, question 3
        self.assertLess(0.8 * 650.0, 660.0)                                       # lesson 1, question 4
        self.assertLess(M.r_on(150.0) / 2.0, dev.IGBT.r_ce)                       # lesson 1, question 5
        self.assertAlmostEqual(0.030 * 1.6 * 20.0 ** 2, 19.2)                     # lesson 2, question 1
        self.assertAlmostEqual((150.0 - 90.0) / 0.8, 75.0)                        # lesson 2, question 3
        self.assertAlmostEqual(40e-9 / ((15.0 - 6.0) / 9.0) * 1e9, 40.0)          # lesson 3, question 2
        self.assertAlmostEqual(100e-9 * 400.0 * 100e3, 4.0)                       # lesson 3, question 3
        self.assertAlmostEqual(120e-9 * 20.0 * 40e3 * 1e3, 96.0)                  # lesson 4, question 1
        self.assertAlmostEqual(30e-9 / 40e-9, 0.75)                               # lesson 4, question 4
        self.assertAlmostEqual(30e-9 * 2e9, 60.0)                                 # lesson 4, question 5
        self.assertAlmostEqual((50e-9 + 0.5e-3 * 200e-6) / 0.3 * 1e6, 0.5)        # lesson 5, question 2
        self.assertAlmostEqual(5e-12 * 50e9, 0.25)                                # lesson 5, question 4
        self.assertAlmostEqual(600.0 * 1e-6 * 20e3, 12.0)                         # lesson 6, question 2
        self.assertAlmostEqual(150.0 / 25e-9 / 1e9, 6.0)                          # lesson 6, question 5
        self.assertEqual(math.isfinite(quadrants_lab.analyse(current=60.0)["on_state"]["hot"]["igbt_drop"]["value"]), True)


class EditionsInStep(unittest.TestCase):
    def test_english_and_chinese_have_the_same_structure_and_numbers(self):
        checks.editions_in_step(self, text, LESSONS, least_delimiters=10)

    def test_figures_follow_the_language(self):
        checks.figures_follow_the_language(self, text, LESSONS)


class FigureTests(unittest.TestCase):
    def test_committed_figures_are_what_the_script_draws(self):
        checks.committed_figures_are_drawn_by(self, figures, "scripts/build_device_figures.py")

    def test_every_figure_is_used_and_every_use_exists(self):
        checks.every_figure_is_used(self, text, LESSONS, figures.OUT)

    def test_figures_are_static_accessible_vector_images(self):
        checks.figures_are_static_accessible_vector_images(self, figures.OUT)


# The interactive figures of the six lessons, in the order each lesson links them.
STEPPED = dict(zip(LESSONS, (["d1-arrangements"], ["d2-r-on-temperature"], ["d3-turn-on"], ["d4-gate-current"],
                             ["d5-bootstrap-voltage"], ["d6-dead-time"])))
MU, OHM = "\u03bc", "\u03a9"


class DeviceInteractiveFigures(unittest.TestCase):
    """One figure of each lesson can be stepped through on the website; every frame shows what the lab computes."""

    def test_they_follow_the_contract(self):
        checks.interactive_figures_follow_the_contract(self, text, figures.OUT, STEPPED)

    def test_the_arrangements_are_marked_one_by_one_with_what_the_lab_says_of_each(self):
        table = quadrants_lab.analyse()["arrangements"]
        self.assertEqual(list(table), list(quadrants_lab.ARRANGEMENTS))
        names = [figures.ARRANGEMENT_NAMES[key] for key in table]
        nothing = {"readouts": {"en": [], "zh-CN": []}, "drawn": []}
        checks.frames_show(self, figures.OUT, "d1-arrangements", ["all five"] + [en for en, _ in names], [nothing] * (len(table) + 1))
        data = checks.manifest(figures.OUT, "d1-arrangements")
        # Each frame but the plain one says of its arrangement what the table of the lab holds; the plain figure marks none.
        directions = {1: ("current in one direction", "一个方向的电流"), 2: ("current in both directions", "两个方向的电流")}
        polarities = {1: ("one voltage polarity", "一种极性的电压"), 2: ("both voltage polarities", "两种极性的电压")}
        squeezed = lambda string: "".join(string.split())   # a sentence may be broken over lines of the figure  # noqa: E731
        sentences = []
        for step, (key, row), (en, zh) in zip(data["steps"][1:], table.items(), names):
            carries, blocks = directions[len(row["carries_current"])], polarities[len(row["blocks_voltage"])]
            if row["carries_current"] == ["-"]:     # the diode conducts against the reference direction of the position
                carries = ("current in the direction opposite to a transistor's", "与晶体管方向相反的电流")
            ends = (f": {row['quadrants']} quadrant" + ("s" if row["quadrants"] > 1 else "") + ".", f"：{row['quadrants']} 象限。") if row["controlled"] else (
                "; it has no gate.", "；不可控。")
            wanted = {"en": f"{en[0].upper()}{en[1:]}: carries {carries[0]} and blocks {blocks[0]}{ends[0]}",
                      "zh-CN": f"{zh}：承载{carries[1]}，阻断{blocks[1]}{ends[1]}"}
            sentences.append(wanted)
            self.assertEqual(row["quadrants"], len(row["carries_current"]) * len(row["blocks_voltage"]))
            for language in ("en", "zh-CN"):
                self.assertTrue(step["alt"][language].endswith(wanted[language]), step["alt"][language])
            for file, content in checks.frame_texts(figures.OUT, "d1-arrangements", step).items():
                self.assertIn(squeezed(wanted["zh-CN" if ".zh-CN" in file else "en"]), squeezed(content), file)
        self.assertEqual(len({s["en"] for s in sentences}), len(table))
        for file, content in checks.frame_texts(figures.OUT, "d1-arrangements", data["steps"][0]).items():
            for wanted in sentences:
                self.assertNotIn(squeezed(wanted["zh-CN" if ".zh-CN" in file else "en"]), squeezed(content), file)

    def test_the_on_resistance_is_read_at_every_temperature_the_lab_prints(self):
        sheet = datasheet_lab.analyse()
        rows = sheet["on_resistance_against_temperature"]
        self.assertEqual([v(r["junction_temperature"]) for r in rows], list(datasheet_lab.STEP_TEMPERATURES))
        wanted = []
        for row in rows:
            typical, maximum = f(1e3 * v(row["typical"]), 1, "m" + OHM), f(1e3 * v(row["maximum"]), 1, "m" + OHM)
            ratio = f(v(row["relative_to_25C"]), 2)
            wanted.append({"readouts": {"en": [typical, maximum, ratio + " times"], "zh-CN": [typical, maximum, ratio + " 倍"]},
                           "drawn": [typical, maximum, ratio, f(v(row["junction_temperature"]), 0, "°C")]})
        checks.frames_show(self, figures.OUT, "d2-r-on-temperature", [f(t, 0, "°C") for t in datasheet_lab.STEP_TEMPERATURES], wanted)
        # The resistance rises with temperature, and the default step is the hot value of the worked example.
        typical = [v(r["typical"]) for r in rows]
        self.assertEqual(typical, sorted(typical))
        default = checks.manifest(figures.OUT, "d2-r-on-temperature")["default"]
        self.assertEqual(v(rows[default]["junction_temperature"]), dev.T_HOT)
        self.assertEqual(rows[default], next(r for r in sheet["on_resistance"] if v(r["junction_temperature"]) == dev.T_HOT))
        self.assertIn(f(1e3 * v(rows[default]["typical"]), 1, "m" + OHM), text(LESSONS[1]))

    def test_the_turn_on_shows_the_lab_values_for_every_gate_resistance(self):
        model = switching_lab.analyse(average=False)["circuit_model"]
        rows = model["turn_on_against_gate_resistance"]
        self.assertEqual([v(r["external_gate_resistance"]) for r in rows], list(switching_lab.GATE_RESISTANCES))
        wanted = []
        for row in rows:
            down = f(1e9 * v(row["voltage_fallen_to_5_percent_after"]), 1, "ns")
            peak, energy = f(v(row["drain_current_peak"]), 1, "A"), f(1e6 * v(row["energy_dissipated_in_channel"]), 1, MU + "J")
            wanted.append({"readouts": {"en": [down, peak, energy], "zh-CN": [down, peak, energy]},
                           "drawn": [down, peak, energy, f"{v(row['external_gate_resistance']):g} {OHM}"]})
        checks.frames_show(self, figures.OUT, "d3-turn-on", [f"{r:g} {OHM}" for r in switching_lab.GATE_RESISTANCES], wanted)
        # More resistance: a later end, a smaller overshoot, more energy; the default step is the worked example.
        for key, rising in (("voltage_fallen_to_5_percent_after", True), ("drain_current_peak", False), ("energy_dissipated_in_channel", True)):
            values = [v(r[key]) for r in rows]
            self.assertEqual(values, sorted(values, reverse=not rising), key)
        default = rows[checks.manifest(figures.OUT, "d3-turn-on")["default"]]
        self.assertEqual(v(default["external_gate_resistance"]), dev.R_G_EXT)
        self.assertEqual(default["energy_dissipated_in_channel"], model["turn_on"]["energy_dissipated_in_channel"])
        self.assertIn(f(1e6 * v(default["energy_dissipated_in_channel"]), 1, MU + "J"), text(LESSONS[2]))
        # Every step fits on the time axis of the frames.
        self.assertLess(max(v(r["voltage_fallen_to_5_percent_after"]) for r in rows), 100e-9)
        self.assertLess(max(v(r["drain_current_peak"]) for r in rows), 50.0)

    def test_the_gate_current_shows_the_lab_values_for_every_gate_resistance(self):
        sizing = sizing_lab.analyse()
        rows = sizing["peak_current"]["against_gate_resistance"]
        self.assertEqual([v(r["external_gate_resistance"]) for r in rows], list(sizing_lab.GATE_CURRENT_STEPS))
        wanted = []
        for row in rows:
            total, peak = f"{v(row['total_gate_resistance']):g} {OHM}", f(v(row["peak_gate_current"]), 2, "A")
            during = f(v(row["gate_current_while_voltage_falls_from_model"]), 2, "A")
            wanted.append({"readouts": {"en": [total, peak, during], "zh-CN": [total, peak, during]},
                           "drawn": [total, peak, during, f"{v(row['external_gate_resistance']):g} {OHM}",
                                     f(v(sizing["drive_power"]["gate_voltage_swing"]), 0, "V")]})
        checks.frames_show(self, figures.OUT, "d4-gate-current", [f"{r:g} {OHM}" for r in sizing_lab.GATE_CURRENT_STEPS], wanted)
        # The peak is the swing across the whole gate resistance and falls as it grows; the default step is the worked example.
        for row in rows:
            self.assertAlmostEqual(v(row["peak_gate_current"]) * v(row["total_gate_resistance"]), v(sizing["drive_power"]["gate_voltage_swing"]))
        peaks = [v(r["peak_gate_current"]) for r in rows]
        self.assertEqual(peaks, sorted(peaks, reverse=True))
        default = rows[checks.manifest(figures.OUT, "d4-gate-current")["default"]]
        self.assertEqual(v(default["external_gate_resistance"]), dev.R_G_EXT)
        self.assertEqual(default["peak_gate_current"], sizing["peak_current"]["peak_gate_current"])
        self.assertIn(f(v(default["peak_gate_current"]), 2, "A"), text(LESSONS[3]))
        # Every step fits on the axes of the frames.
        self.assertLess(max(peaks), 3.4)
        self.assertLess(max(v(r["voltage_fallen_to_5_percent_after"]) for r in rows), 150e-9)

    def test_the_bootstrap_voltage_shows_the_lab_values_for_every_on_time(self):
        high = high_side_lab.analyse()
        pwm = high["bootstrap"]["ordinary_pwm"]
        rows = pwm["against_on_time"]
        wanted = []
        for row in rows:
            recharge = f(1e6 * v(row["recharge_time"]), 1, MU + "s")
            lowest, after = f(v(row["lowest_voltage_in_three_periods"]), 2, "V"), f(v(row["voltage_after_three_periods"]), 2, "V")
            wanted.append({"readouts": {"en": [recharge, lowest, after], "zh-CN": [recharge, lowest, after]},
                           "drawn": [recharge, lowest, after, f(1e6 * v(pwm["chosen_capacitance"]), 2, MU + "F")]})
        checks.frames_show(self, figures.OUT, "d5-bootstrap-voltage", [f(100 * v(r["upper_switch_on_share"]), 0, "%") for r in rows], wanted)
        # A longer on-time: a lower voltage; the default step leaves the three time constants of the worked example.
        lowest = [v(r["lowest_voltage_in_three_periods"]) for r in rows]
        self.assertEqual(lowest, sorted(lowest, reverse=True))
        default = rows[checks.manifest(figures.OUT, "d5-bootstrap-voltage")["default"]]
        self.assertEqual(default["upper_switch_on_share"], pwm["largest_duty_cycle_of_upper_switch"])
        self.assertAlmostEqual(v(default["recharge_time"]), v(pwm["recharge_time_3_tau"]))
        self.assertIn(f(1e6 * v(default["recharge_time"]), 1, MU + "s"), text(LESSONS[4]))
        # Every step fits on the voltage axis of the frames.
        self.assertGreater(min(lowest), 16.65)

    def test_the_dead_time_shows_the_lab_values_for_every_dead_time(self):
        dead = dead_time_lab.analyse()
        rows = dead["cost"]["against_dead_time"]
        self.assertEqual([v(r["dead_time"]) for r in rows], list(dead_time_lab.DEAD_TIME_STEPS))
        wanted = []
        for row in rows:
            share, error = f(100 * v(row["share_of_switching_period"]), 2, "%"), f(v(row["average_voltage_error_per_period"]), 3, "V")
            fundamental = f(100 * v(row["fundamental_error_over_bridge_voltage"]), 2, "%")
            wanted.append({"readouts": {"en": [share, error, fundamental], "zh-CN": [share, error, fundamental]},
                           "drawn": [share, error, fundamental, f(1e9 * v(row["dead_time"]), 0, "ns")]})
        checks.frames_show(self, figures.OUT, "d6-dead-time", [f(1e9 * t, 0, "ns") for t in dead_time_lab.DEAD_TIME_STEPS], wanted)
        # The error grows in proportion to the dead time; the default step is the dead time and the cost of the worked example.
        for row in rows:
            self.assertAlmostEqual(v(row["average_voltage_error_per_period"]) / v(row["dead_time"]), dev.V_DC * dev.F_SW)
        default = rows[checks.manifest(figures.OUT, "d6-dead-time")["default"]]
        self.assertEqual(default, dead["cost"]["chosen"])
        self.assertEqual(v(default["dead_time"]), v(dead["timing"]["chosen_dead_time"]))
        self.assertIn(f(v(default["average_voltage_error_per_period"]), 3, "V"), text(LESSONS[5]))
        # No step is shorter than the lab accepts, and the widest dead time still fits between the two edges drawn.
        self.assertGreaterEqual(min(dead_time_lab.DEAD_TIME_STEPS), v(dead["timing"]["smallest_safe_dead_time"]))
        self.assertLess(figures.DEAD_TIME_DRAWN * max(dead_time_lab.DEAD_TIME_STEPS), 0.25)


class Registration(unittest.TestCase):
    def test_the_lessons_are_registered_in_the_picture_first_form(self):
        lessons = {row["slug"]: row for row in checks.catalogue.build()[checks.catalogue.LESSONS_OUT]["lessons"]}
        for slug in LESSONS:
            for suffix, language in (("", "en"), ("-zh", "zh-CN")):
                row = lessons[slug + suffix]
                self.assertEqual((row["format"], row["language"], row["module"]), ("aipe-lesson-v3", language, MODULES[FOLDERS[slug]]))
                self.assertTrue(row["labs"])
                self.assertEqual(row["status"], "draft")
                self.assertEqual(row["translations"], {"en": slug, "zh-CN": slug + "-zh"})
            self.assertEqual(lessons[slug + "-zh"]["translation_status"], "machine-translation")
            self.assertEqual(lessons[slug]["sources_verification"], "not-verified-online")

    def test_every_lesson_says_what_kind_of_result_it_gives(self):
        for slug in LESSONS:
            self.assertIn("not measurements", text(slug), slug)
            self.assertIn("**assumed**", text(slug), slug)
            self.assertIn("不是测量值", text(slug, "zh-CN"), slug)
            self.assertIn("**假设值**", text(slug, "zh-CN"), slug)


if __name__ == "__main__":
    unittest.main()
