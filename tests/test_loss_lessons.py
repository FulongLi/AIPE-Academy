"""The modules "Switching losses and efficiency" and "Thermal management": every number quoted in a worked example
is computed by its lab, the statements the lessons make about those numbers hold, the English and Chinese editions
are in step, and the figures are current, safe to serve and referenced."""
import importlib.util
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import loss_budget as budget_lab  # noqa: E402
import loss_core as lc  # noqa: E402
import loss_position as position_lab  # noqa: E402
import thermal_chain as chain_lab  # noqa: E402
import thermal_electro as electro_lab  # noqa: E402
import thermal_transient as transient_lab  # noqa: E402
import build_loss_figures as figures  # noqa: E402
import visual_lesson_checks as checks  # noqa: E402

f = checks.f
HAVE_CHAIN = all(importlib.util.find_spec(name) is not None for name in ("aipe_devices", "aipe_electrical", "aipe_core"))
LESSONS = (
    "conduction-and-switching-loss-estimation",
    "loss-breakdown-and-efficiency-curves",
    "thermal-networks-and-heatsink-selection",
    "transient-thermal-design",
    "electro-thermal-iteration",
)
MODULES = dict(zip(LESSONS, ("pe.losses", "pe.losses", "pe.thermal", "pe.thermal", "pe.thermal")))
I = lc.I_RATED

# What a lesson states and does not compute: angles, harmonic orders, round figures, device classes and the assumed
# parameters it names. Everything else a lesson teaches with must be a value of quoted_numbers().
GIVEN = dict(zip(LESSONS, (
    ["25", "175"],
    ["48", "20"],
    [],
    ["125", "50", "10"],
    ["25"],
)))


def text(slug: str, language: str = "en") -> str:
    name = f"{slug}{'.zh-CN' if language == 'zh-CN' else ''}.md"
    return (ROOT / "curriculum/power-electronics/losses-and-thermal" / name).read_text(encoding="utf-8")


def v(quantity: dict) -> float:
    return quantity["value"]


def quoted_numbers() -> dict[str, list[str]]:
    """For each lesson: what its labs compute now, formatted as the lessons print it. A lesson quotes some of these
    and its lab prints them all; no other computed number may appear in the lesson."""
    position = position_lab.analyse(fit=False, chain=False)
    cold, hot = position["loss"]["cold_25C"], position["loss"]["at_junction_temperature"]
    energy, terms, freq, igbt = position["energy_coefficients"], position["switching_terms"], position["against_frequency"], position["igbt"]
    at_20k = next(r for r in freq["rows"] if v(r["switching_frequency"]) == 20e3)
    ripple_part = position["with_current_ripple"]
    lesson_1 = [
        f(1e3 * lc.MOSFET.r_on(150.0), 1, "mΩ"), f(1e3 * lc.MOSFET.r_on(25.0), 1, "mΩ"), f(I, 2) + "²", f(I * I / 4.0, 1, "A²"),
        f(v(hot["conduction"]), 2, "W"), f(v(cold["conduction"]), 2, "W"),
        f(1e6 * v(energy["e0"]), 1, "μJ"), f(1e6 * v(energy["e1"]), 2, "μJ/A"), f(1e6 * v(energy["e2"]), 3, "μJ/A²"),
        f(1e3 * v(energy["energy_per_period_at_peak_current"]), 3, "mJ"),
        f(v(terms["from_e0"]), 2, "W"), f(v(terms["from_e1"]), 2, "W"), f(v(terms["from_e2"]), 2, "W"), f(v(hot["switching"]), 2, "W"),
        f(v(hot["dead_time"]), 2, "W"), f(v(hot["total"]), 3, "W"), f(v(cold["total"]), 2, "W"), f(v(position["loss"]["hot_over_cold"]), 2),
        f(100 * v(hot["conduction_share"]), 0, "%"), f(100 * v(hot["switching_share"]), 0, "%"),
        f(v(position["loss"]["peak_of_the_loss_over_the_period"]), 1, "W"), f(v(position["loss"]["peak_over_mean"]), 1),
        f(v(freq["loss_per_kilohertz"]), 2, "W"), f(v(freq["frequency_where_switching_equals_conduction"]) / 1e3, 1, "kHz"),
        f(v(at_20k["total"]), 2, "W"),
        f(1e6 * v(position["at_very_small_current"]["energy_from_circuit_model"]), 0, "μJ"),
        f(v(ripple_part["added_by_ripple_at_junction_temperature"]), 2, "W"),
        f(v(ripple_part["position_rms_current_sinusoidal"]), 2, "A"), f(v(ripple_part["position_rms_current_with_ripple"]), 2, "A"),
        f(v(ripple_part["conduction_25C_with_ripple"]), 1, "W"),
    ]
    budget = budget_lab.analyse()
    b, parts, shape, variants = budget["budget"], budget["budget"]["parts"], budget["shape"], budget["variants"]
    twice, parallel = variants["twice_the_switching_frequency"], variants["two_devices_in_parallel"]
    light = budget["not_modelled"]["light_load"]
    lesson_2 = [
        f(v(hot["total"]), 3, "W"), f(v(light["current_that_swings_the_switch_node_within_the_dead_time"]), 1, "A"), f(v(light["difference"]), 1, "W"),
        f(v(b["semiconductors"]), 1, "W"), f(v(parts["semiconductor_conduction"]), 1, "W"), f(v(parts["semiconductor_switching"]), 1, "W"),
        f(v(parts["semiconductor_dead_time"]), 2, "W"), f(v(parts["inductor_winding"]), 1, "W"), f(v(parts["inductor_core"]), 1, "W"),
        f(v(parts["dc_link_capacitor"]), 2, "W"), f(v(parts["gate_drivers"]), 2, "W"), f(v(parts["control_and_auxiliary"]), 1, "W"),
        f(v(b["total_loss"]), 1, "W"), f(100 * v(b["efficiency"]), 2, "%"), f(100 * v(b["semiconductor_share"]), 0, "%"),
        f(v(shape["constant_loss_a"]), 1, "W"), f(v(shape["linear_loss_b_at_rated_load"]), 1, "W"),
        f(v(shape["quadratic_loss_c_at_rated_load"]), 1, "W"), f(v(shape["load_of_best_efficiency_from_fit"]), 2),
        f(100 * v(shape["load_of_best_efficiency_on_curve"]), 0, "%"), f(100 * v(shape["best_efficiency_on_curve"]), 2, "%"),
        f(v(shape["constant_and_quadratic_loss_at_the_peak"]), 1, "W"),
        *[f"{v(r['weight']):.2f} × {100 * v(r['efficiency']):.2f}" for r in budget["weighted"]["weights"]],
        f(100 * v(budget["weighted"]["weighted_efficiency"]), 2, "%"),
        f(v(twice["loss_at_rated_load"]), 1, "W"), f(100 * v(twice["efficiency_at_rated_load"]), 2, "%"),
        f(100 * v(twice["weighted_efficiency"]), 2, "%"),
        f(v(parallel["loss_at_rated_load"]), 1, "W"), f(100 * v(parallel["efficiency_at_rated_load"]), 2, "%"),
        f(100 * v(parallel["load_of_best_efficiency"]), 0, "%"), f(100 * v(parallel["weighted_efficiency"]), 2, "%"),
    ]
    chain = chain_lab.analyse()
    t, sink, grease = chain["temperatures"], chain["heat_sink"], chain["interface"]
    weak = chain_lab.analyse(r_sa=1.8)
    lesson_3 = [
        f(v(chain["loss"]["per_device"]), 3, "W"), f(v(sink["loss_at_device_limit"]), 2, "W"),
        f(v(chain["loss"]["on_the_sink"]), 1, "W"), f(v(t["sink"]), 1, "°C"),
        f(v(t["rise_case_to_sink"]), 2, "K"), f(v(t["case"]), 1, "°C"), f(v(t["rise_junction_to_case"]), 2, "K"), f(v(t["junction"]), 1, "°C"),
        f(v(chain["junction_to_ambient_per_watt_in_one_device"]), 2, "K/W"),
        f(v(sink["largest_resistance_for_design_limit"]), 2, "K/W"), f(v(sink["largest_resistance_for_device_limit"]), 2, "K/W"),
        f(v(sink["margin_to_design_limit"]), 1, "K"), f(v(grease["junction_lower_by"]), 1, "K"), f(v(grease["junction_with_grease"]), 1, "°C"),
        f(v(chain["ambient"]["highest_ambient_for_design_limit"]), 1, "°C"),
        f(v(weak["temperatures"]["junction"]), 1, "°C"), f(-v(weak["heat_sink"]["margin_to_design_limit"]), 1, "K"),
        f(100 * v(t["share_of_the_sink_in_the_rise"]), 0, "%"),
    ]
    transient = transient_lab.analyse()
    loss, ripple, still, over = transient["loss_over_the_period"], transient["ripple"], transient["standstill"], transient["overload"]
    z = {v(r["time"]): v(r["junction_to_case"]) for r in transient["impedance"]}
    rows = {v(r["output_frequency"]): r for r in ripple["against_output_frequency"]}
    lesson_4 = [
        f(v(loss["mean"]), 3, "W"), f(v(loss["peak"]), 1, "W"), f(z[1e-3], 3, "K/W"), f(z[1e-2], 3, "K/W"), f(z[0.1], 3, "K/W"),
        f(v(ripple["minimum"]), 2, "°C"), f(v(ripple["peak"]), 2, "°C"), f(v(ripple["peak_to_peak"]), 2, "K"), f(v(ripple["mean"]), 2, "°C"),
        f"{loss['windows']} ",
        f(v(rows[5.0]["peak_to_peak"]), 1, "K"), f(v(rows[5.0]["peak"]), 1, "°C"),
        f(v(rows[0.5]["peak_to_peak"]), 1, "K"), f(v(rows[0.5]["peak"]), 1, "°C"),
        f(v(still["loss_of_the_most_loaded_device"]), 1, "W"), f(v(still["ratio_to_mean_loss"]), 1), f(v(still["loss_on_the_sink"]), 1, "W"),
        f(v(still["junction"]), 1, "°C"), f(v(still["above_rotating_mean"]), 1, "K"), f(100 * v(still["load_share_at_design_limit"]), 0, "%"),
        f(v(over["extra_loss_per_device"]), 2, "W"), f(v(over["rise_after_one_second"]), 1, "K"), f(v(over["rise"]), 1, "K"),
        f(v(over["junction_at_end"]), 1, "°C"), f(v(over["junction_if_it_lasted"]), 1, "°C"), f(v(over["time_to_design_limit"]), 0, "s"),
        f(v(over["peak_above_mean_during_overload"]), 1, "K"), f(v(over["peak_at_end"]), 1, "°C"),
        f(v(over["time_until_the_peak_reaches_the_design_limit"]), 0, "s"),
    ]
    electro = electro_lab.analyse()
    loop, fixed, run = electro["loop"], electro["against_fixed_loss"], electro["runaway"]
    steep = electro_lab.analyse(steep=True)["loop"]
    lesson_5 = [
        f(v(loop["junction_to_ambient_per_watt"]), 2, "K/W"),
        *[f(value, 1, "°C") for value in v(loop["iterates"])[1:5]],
        f(v(loop["junction_temperature"]), 1, "°C"), f(v(loop["loss_per_device"]), 2, "W"), f(v(loop["loss_rise_per_kelvin"]), 3, "W/K"),
        f(v(loop["loop_gain"]), 2), f(v(fixed["loss_at_design_limit"]), 3, "W"), f(v(fixed["junction_with_that_loss"]), 1, "°C"),
        f(v(fixed["pessimism"]), 1, "K"), f(100 * v(fixed["loss_overstated_by"]), 1, "%"), f(v(fixed["junction_with_loss_at_25C"]), 1, "°C"),
        f(v(fixed["junction_with_the_loop_closed"]) - v(fixed["junction_with_loss_at_25C"]), 1, "K"),
        f(100 * v(run["this_device"]["load_at_design_limit"]), 0, "%"), f(100 * v(run["this_device"]["load_at_device_limit"]), 0, "%"),
        f(v(steep["junction_temperature"]), 1, "°C"), f(v(steep["loop_gain"]), 2),
        f(100 * v(run["other_device"]["load_at_design_limit"]), 0, "%"), f(100 * v(run["other_device"]["load_at_device_limit"]), 0, "%"),
        f(100 * v(run["other_device"]["load_beyond_which_no_operating_point_exists"]), 0, "%"),
    ]
    lesson_1.append(f(lc.MOSFET.r_on(150.0) / lc.MOSFET.r_on(25.0), 1))
    lesson_4.append(f(v(ripple["mean"]), 1, "°C"))
    # The design of the two modules: the inverter, the design limit and the assumed cooling path.
    design = [
        f(lc.OP.power / 1000.0, 0, "kW"), f(lc.I_RATED, 2, "A"), f(lc.F_SW / 1000.0, 2, "kHz"), f(lc.T_J_DESIGN, 0, "°C"), f(lc.T_AMBIENT, 0, "°C"),
        f(lc.R_JC, 1, "K/W"), f(lc.R_CS, 2, "K/W"), f(lc.R_SA, 1, "K/W"), f(v(weak["heat_sink"]["chosen_resistance"]), 1, "K/W"),
    ]
    return {slug: numbers + design for slug, numbers in zip(LESSONS, (lesson_1, lesson_2, lesson_3, lesson_4, lesson_5))}


class WorkedExampleNumbers(unittest.TestCase):
    def test_every_number_taught_is_what_the_lab_computes(self):
        checks.numbers_come_from_the_lab(self, text, quoted_numbers(), GIVEN)

    @unittest.skipUnless(HAVE_CHAIN, "aipe_electrical with aipe_core and aipe_devices are not installed")
    def test_the_values_quoted_from_the_aipe_tools_are_what_they_give(self):
        section = position_lab.analyse(fit=False)["aipe_chain"]
        self.assertEqual((section["status"], section["device_record"], section["database_tag"]), ("executed", "wolfspeed_c3m0040120k", "v3.6.0"))
        rows = (section["loss"]["25C"], section["loss"]["at_junction_temperature"])
        strings = [f(v(row[key]), 2, "W") for row in rows for key in ("conduction", "switching")]
        for language in ("en", "zh-CN"):
            body = text(LESSONS[0], language)
            for string in strings + ["C3M0040120K", "`wolfspeed_c3m0040120k`", "v3.6.0"]:
                self.assertIn(string, body, f"{LESSONS[0]} ({language}) does not quote {string!r}")

    def test_statements_about_the_numbers_hold(self):
        # Lesson 1: the on-resistance rises 1.4 times; the mean of duty cycle times current squared is a quarter
        # whatever the modulation; the switching energy barely moves with temperature; only switching changes at 20 kHz.
        self.assertAlmostEqual(lc.MOSFET.r_on(150.0) / lc.MOSFET.r_on(25.0), 1.4)
        steps = 3600
        mean = sum(lc.duty_cycle(2 * math.pi * k / steps) * math.sin(2 * math.pi * k / steps) ** 2 for k in range(steps)) / steps
        self.assertAlmostEqual(mean, 0.25, places=9)
        self.assertAlmostEqual(lc.switching_loss(I, 25.0) / lc.switching_loss(I, 150.0), 1.0, delta=0.01)
        base, fast = lc.position_loss(I, 150.0), lc.position_loss(I, 150.0, 20e3)
        self.assertEqual(base["conduction"], fast["conduction"])
        self.assertGreater(fast["switching"], 1.9 * base["switching"])
        # Lesson 2: the peak lies at sqrt(a/c); b does not move it; twice the frequency is lower at every load; two
        # devices in parallel have less square-law and more constant loss and about the same weighted efficiency.
        analysed = budget_lab.analyse()
        shape, variants = analysed["shape"], analysed["variants"]
        self.assertAlmostEqual(math.sqrt(v(shape["constant_loss_a"]) / v(shape["quadratic_loss_c_at_rated_load"])),
                               v(shape["load_of_best_efficiency_on_curve"]), delta=0.005)
        for load in (0.1, 0.5, 1.0):
            self.assertLess(budget_lab.budget(load, 150.0, 2 * lc.F_SW, 1)["efficiency"], budget_lab.budget(load, 150.0, lc.F_SW, 1)["efficiency"])
        one, two = variants["design_of_the_lessons"], variants["two_devices_in_parallel"]
        self.assertLess(v(two["quadratic_loss_at_rated_load"]), v(one["quadratic_loss_at_rated_load"]))
        self.assertGreater(v(two["constant_loss"]), v(one["constant_loss"]))
        self.assertAlmostEqual(v(two["weighted_efficiency"]), v(one["weighted_efficiency"]), delta=2e-4)
        self.assertGreater(v(two["weighted_efficiency"]), v(one["weighted_efficiency"]))
        half, full = budget_lab.budget(0.5, 150.0, lc.F_SW, 1)["parts"], budget_lab.budget(1.0, 150.0, lc.F_SW, 1)["parts"]
        self.assertEqual({k for k in full if half[k] == full[k]}, {"inductor_core", "gate_drivers", "control_and_auxiliary"})
        # Lesson 3: the hand calculation of the worked example; the sink takes nine tenths of the rise.
        p = lc.position_loss(I, 150.0)["total"]
        self.assertAlmostEqual(40.0 + 7.95 * p, v(chain_lab.analyse()["temperatures"]["junction"]), places=6)
        self.assertAlmostEqual((150.0 - 40.0 - p * 0.75) / (6.0 * p), v(chain_lab.analyse()["heat_sink"]["largest_resistance_for_design_limit"]))
        # Lesson 4: ten milliseconds see less than half of junction to case; sixty seconds are not six times ten.
        self.assertLess(lc.foster_impedance(lc.FOSTER_JC, 0.01), 0.5 * lc.R_JC)
        ten, sixty = transient_lab.analyse()["overload"], transient_lab.analyse(overload_time=60.0)["overload"]
        self.assertLess(v(sixty["rise"]), 3.0 * v(ten["rise"]))
        others = sorted(transient_lab.standstill_powers(transient_lab.standstill(1.0)["angle"], I))[:-1]
        self.assertEqual((f(others[0], 1), f(others[-1], 1)), ("3.7", "14.6"))
        # Lesson 4: the peak of the ripple reaches the limit before the mean does; a pulse of power at standstill
        # leaves the total on the sink about as it is when the output rotates.
        self.assertLess(v(ten["time_until_the_peak_reaches_the_design_limit"]), v(ten["time_to_design_limit"]))
        still = transient_lab.analyse()["standstill"]
        self.assertAlmostEqual(v(still["loss_on_the_sink"]) / (6 * lc.position_loss(I, 150.0)["total"]), 1.0, delta=0.02)
        # Lesson 5: at the limit the fixed loss and the closed loop agree; a hotter ambient raises the loop gain; the
        # third command of "Try it" is refused.
        at_limit = electro_lab.analyse(r_sa=v(chain_lab.analyse()["heat_sink"]["largest_resistance_for_design_limit"]))
        self.assertAlmostEqual(v(at_limit["loop"]["junction_temperature"]), 150.0, delta=0.01)
        self.assertAlmostEqual(v(at_limit["against_fixed_loss"]["pessimism"]), 0.0, delta=0.01)
        self.assertGreater(v(electro_lab.analyse(steep=True)["loop"]["loop_gain"]), v(electro_lab.analyse()["loop"]["loop_gain"]))
        # Lesson 5: the load at the limit needs no iteration: the loss at the limit temperature gives the same load.
        run = electro_lab.analyse()["runaway"]["this_device"]
        at_load = lc.peak_current(v(run["load_at_design_limit"]))
        self.assertAlmostEqual(40.0 + lc.effective_resistance() * electro_lab.loss(at_load, 150.0), 150.0, delta=0.05)
        # Lesson 3 and 4: a fixed loss at 150 degC understates a result above 150 degC.
        self.assertGreater(v(electro_lab.analyse(r_sa=1.8)["loop"]["junction_temperature"]), v(chain_lab.analyse(r_sa=1.8)["temperatures"]["junction"]))
        with self.assertRaisesRegex(ValueError, "runs away"):
            electro_lab.analyse(load=1.2, steep=True)

    def test_self_check_answers(self):
        self.assertAlmostEqual(0.025 * 40.0 ** 2 / 4.0, 10.0)                                   # lesson 1, question 1
        self.assertEqual(f(100.0 / 2.0 + 20.0 * 30.0 / math.pi, 0), "241")                      # lesson 1, question 2
        self.assertEqual(f(20e3 * 241e-6, 1), "4.8")
        self.assertAlmostEqual(8.0 / 2.0 * 8.0, 32.0)                                           # lesson 1, question 5
        self.assertAlmostEqual(math.sqrt(30.0 / 120.0), 0.5)                                    # lesson 2, question 1
        self.assertEqual(f(100.0 * 2500.0 / (2500.0 + 30.0 + 120.0 * 0.25), 2), "97.66")        # lesson 2, question 2
        self.assertAlmostEqual(0.7 * 96.0 + 0.3 * 98.0, 96.6)                                   # lesson 2, question 4
        self.assertAlmostEqual(30.0 + 20.0 * 3.0, 90.0)                                         # lesson 3, question 1
        self.assertAlmostEqual(30.0 + 2.0 * 80.0 + 20.0 * 1.0, 210.0)                           # lesson 3, question 2
        self.assertEqual((125.0 - 30.0 - 20.0) / 80.0, 0.9375)                                  # lesson 3, question 3
        self.assertAlmostEqual(80.0 + 200.0 * 0.15, 110.0)                                      # lesson 4, question 1
        self.assertEqual(f(0.4 * (1.0 - math.exp(-1.0)), 2), "0.25")                            # lesson 4, question 2
        self.assertEqual(f(50.0 * (1.0 - math.exp(-0.1)), 1), "4.8")                            # lesson 4, question 5
        rise = 40.0 / 0.8                                                                       # lesson 5, question 1
        self.assertAlmostEqual(rise, 2.0 * (20.0 + 0.1 * rise))
        self.assertAlmostEqual(25.0 + rise - (25.0 + 2.0 * 20.0), 10.0)                         # lesson 5, question 3


class EditionsInStep(unittest.TestCase):
    def test_english_and_chinese_have_the_same_structure_and_numbers(self):
        checks.editions_in_step(self, text, LESSONS, least_delimiters=10)

    def test_figures_follow_the_language(self):
        checks.figures_follow_the_language(self, text, LESSONS)


class FigureTests(unittest.TestCase):
    def test_committed_figures_are_what_the_script_draws(self):
        checks.committed_figures_are_drawn_by(self, figures, "scripts/build_loss_figures.py")

    def test_every_figure_is_used_and_every_use_exists(self):
        checks.every_figure_is_used(self, text, LESSONS, figures.OUT)

    def test_figures_are_static_accessible_vector_images(self):
        checks.figures_are_static_accessible_vector_images(self, figures.OUT)


# The interactive figures of the five lessons, in the order each lesson links them.
STEPPED = dict(zip(LESSONS, (["t1-frequency"], ["t2-efficiency-curve"], ["t3-ladder"], ["t4-overload"], ["t5-iteration"])))


def against_limit(margin: float) -> dict[str, str]:
    """Where a temperature stands against a limit, as a frame says it in each language."""
    return {"en": f"{abs(margin):.1f} K {'below' if margin >= 0.0 else 'above'}", "zh-CN": f"{'低' if margin >= 0.0 else '高'} {abs(margin):.1f} K"}


class LossInteractiveFigures(unittest.TestCase):
    """One figure of each lesson can be stepped through on the website; every frame shows what the lab computes."""

    def test_they_follow_the_contract(self):
        checks.interactive_figures_follow_the_contract(self, text, figures.OUT, STEPPED)

    def test_the_loss_against_frequency_shows_the_lab_values_at_every_frequency(self):
        position = position_lab.analyse(fit=False, chain=False)
        rows, hot = position["against_frequency"]["sweep"], position["loss"]["at_junction_temperature"]
        self.assertEqual([v(r["switching_frequency"]) for r in rows], list(position_lab.FREQUENCY_STEPS))
        wanted = []
        for row in rows:
            total = f(v(row["total"]), 1, "W")
            parts = [(f(v(row[key]), 2, "W"), f(100 * v(row[key + "_share"]), 0)) for key in ("conduction", "switching")]
            wanted.append({"readouts": {"en": [total] + [f"{watts} ({share} %)" for watts, share in parts],
                                        "zh-CN": [total] + [f"{watts}（{share}%）" for watts, share in parts]},
                           "drawn": [total, f"{v(row['switching_frequency']) / 1000:g} kHz"] + [watts for watts, _ in parts]})
        checks.frames_show(self, figures.OUT, "t1-frequency", [f"{x / 1000:g} kHz" for x in position_lab.FREQUENCY_STEPS], wanted)
        # Conduction does not move with the frequency and switching is in proportion to it; the two change places at
        # the frequency the lesson names; the default step is the position of the worked example.
        self.assertEqual(len({v(r["conduction"]) for r in rows}), 1)
        for row in rows:
            self.assertAlmostEqual(v(row["switching"]) / v(row["switching_frequency"]), v(hot["switching"]) / lc.F_SW)
            self.assertEqual(v(row["switching"]) > v(row["conduction"]),
                             v(row["switching_frequency"]) > v(position["against_frequency"]["frequency_where_switching_equals_conduction"]))
        default = rows[position_lab.FREQUENCY_STEPS.index(lc.F_SW)]
        self.assertEqual([v(default[key]) for key in ("conduction", "switching", "total")], [v(hot[key]) for key in ("conduction", "switching", "total")])

    def test_the_efficiency_curve_shows_the_lab_values_at_every_load(self):
        budget = budget_lab.analyse()
        rows, shape = budget["against_load"], budget["shape"]
        self.assertEqual([v(r["load_share"]) for r in rows], list(budget_lab.LOAD_STEPS))
        wanted = []
        for row in rows:
            constant, square = f(v(row["constant_loss"]), 1, "W"), f(v(row["quadratic_loss"]), 1, "W")
            wanted.append({"readouts": {"en": [f(100 * v(row["efficiency"]), 2, "%"), constant, square],
                                        "zh-CN": [f(100 * v(row["efficiency"]), 2) + "%", constant, square]},
                           # The frame names all three parts of the loss and their sum, so that the efficiency can be checked by adding.
                           "drawn": [f(100 * v(row["efficiency"]), 2), constant, square, f(v(row["proportional_loss"]), 1, "W"), f(v(row["total_loss"]), 1, "W")]})
        checks.frames_show(self, figures.OUT, "t2-efficiency-curve", [f"{100 * x:.0f} %" for x in budget_lab.LOAD_STEPS], wanted)
        # The three parts are the fitted loss and add up to the loss of the budget; the square-law part passes the
        # constant one where the curve has its peak, and no step lies above that peak; the default step is rated power.
        best = v(shape["load_of_best_efficiency_on_curve"])
        for row in rows:
            x = v(row["load_share"])
            self.assertEqual(v(row["constant_loss"]), v(shape["constant_loss_a"]))
            self.assertAlmostEqual(v(row["quadratic_loss"]), v(shape["quadratic_loss_c_at_rated_load"]) * x * x)
            self.assertAlmostEqual(v(row["constant_loss"]) + v(row["proportional_loss"]) + v(row["quadratic_loss"]), v(row["total_loss"]), delta=0.05)
            self.assertEqual(v(row["quadratic_loss"]) > v(row["constant_loss"]), x > best)
            self.assertLessEqual(v(row["efficiency"]), v(shape["best_efficiency_on_curve"]))
        self.assertEqual(max(rows, key=lambda r: v(r["efficiency"])), min(rows, key=lambda r: abs(v(r["load_share"]) - best)))
        self.assertEqual(v(rows[-1]["efficiency"]), v(budget["budget"]["efficiency"]))

    def test_the_ladder_shows_the_lab_values_for_every_heat_sink(self):
        chain = chain_lab.analyse()
        rows = chain["against_sink_resistance"]
        self.assertEqual([v(r["sink_to_ambient"]) for r in rows], list(chain_lab.SINK_STEPS))
        wanted = []
        for row in rows:
            junction, sink, margin = f(v(row["junction"]), 1, "°C"), f(v(row["sink"]), 1, "°C"), against_limit(v(row["margin_to_design_limit"]))
            wanted.append({"readouts": {language: [junction, sink, margin[language]] for language in ("en", "zh-CN")},
                           "drawn": [junction, f(v(row["case"]), 1, "°C"), sink, f(v(row["ambient"]), 0, "°C"), f(v(row["rise_sink_to_ambient"]), 1, "K"),
                                     f"{v(row['sink_to_ambient']):.1f} K/W"]})
        checks.frames_show(self, figures.OUT, "t3-ladder", [f"{r:.1f} K/W" for r in chain_lab.SINK_STEPS], wanted)
        # Only the step across the heat sink grows, by the loss of the six devices on every K/W; the junction passes
        # its design limit at the largest resistance the lab allows; the default step is the ladder of the lesson and
        # the last one is the weak heat sink of its worked example.
        loss, largest = v(chain["loss"]["on_the_sink"]), v(chain["heat_sink"]["largest_resistance_for_design_limit"])
        for row in rows:
            self.assertAlmostEqual(v(row["rise_sink_to_ambient"]), loss * v(row["sink_to_ambient"]))
            self.assertAlmostEqual(v(row["junction"]) - v(row["sink"]), v(rows[0]["junction"]) - v(rows[0]["sink"]))
            self.assertEqual(row["within_design_limit"], v(row["sink_to_ambient"]) <= largest)
            self.assertEqual(row["within_design_limit"], v(row["margin_to_design_limit"]) >= 0.0)
        default = rows[chain_lab.SINK_STEPS.index(lc.R_SA)]
        self.assertEqual({key: default[key] for key in chain["temperatures"]}, chain["temperatures"])
        self.assertEqual(v(default["margin_to_design_limit"]), v(chain["heat_sink"]["margin_to_design_limit"]))
        self.assertAlmostEqual(v(rows[-1]["junction"]), v(chain_lab.analyse(r_sa=1.8)["temperatures"]["junction"]))

    def test_the_overload_shows_the_lab_values_for_every_duration(self):
        overload = transient_lab.analyse()["overload"]
        rows = overload["against_duration"]
        self.assertEqual([v(r["time"]) for r in rows], list(transient_lab.OVERLOAD_TIMES))
        wanted = []
        for row in rows:
            mean, peak, margin = f(v(row["junction"]), 1, "°C"), f(v(row["peak"]), 1, "°C"), against_limit(v(row["peak_margin_to_design_limit"]))
            wanted.append({"readouts": {language: [mean, peak, margin[language]] for language in ("en", "zh-CN")},
                           "drawn": [mean, peak, f"{v(row['time']):g} s"]})
        checks.frames_show(self, figures.OUT, "t4-overload", [f"{t:g} s" for t in transient_lab.OVERLOAD_TIMES], wanted)
        # The longer the overload, the hotter; the peak rides on the mean by the same amount throughout and is below
        # the limit exactly until the time the lab names; the longest step has all but reached the temperature the
        # overload would settle at; the default step is the overload of 10 s of the worked example.
        means = [v(r["junction"]) for r in rows]
        self.assertEqual(means, sorted(means))
        for row in rows:
            self.assertAlmostEqual(v(row["peak"]) - v(row["junction"]), v(overload["peak_above_mean_during_overload"]))
            self.assertEqual(row["peak_within_design_limit"], v(row["time"]) < v(overload["time_until_the_peak_reaches_the_design_limit"]))
            self.assertAlmostEqual(v(row["rise"]), v(row["junction"]) - v(overload["junction_before"]))
        self.assertLess(means[-1], v(overload["junction_if_it_lasted"]))
        self.assertAlmostEqual(means[-1], v(overload["junction_if_it_lasted"]), delta=0.1)
        default = rows[transient_lab.OVERLOAD_TIMES.index(10.0)]
        self.assertEqual((v(default["junction"]), v(default["peak"])), (v(overload["junction_at_end"]), v(overload["peak_at_end"])))

    def test_the_iteration_shows_the_lab_values_for_every_heat_sink_and_says_where_it_does_not_settle(self):
        electro = electro_lab.analyse()
        rows, loop = electro["against_sink_resistance"], electro["loop"]
        self.assertEqual([v(r["sink_to_ambient"]) for r in rows], list(electro_lab.SINK_STEPS))
        wanted, top = [], figures.ITERATION_SCALE[1]
        for row in rows:
            # A frame prints the passes it draws: the first five, or those before the line leaves the scale.
            passes = v(row["iterates"])
            drawn = [f"{v(row['sink_to_ambient']):.1f} K/W"] + [f(t, 1) for t in passes[:min(5, next((k for k, t in enumerate(passes) if t > top), 5))]]
            if row["settles"]:
                final, passes, gain = f(v(row["junction_temperature"]), 1, "°C"), row["iterations_to_within_one_kelvin"], f(v(row["loop_gain"]), 2)
                wanted.append({"readouts": {"en": [f"settles at {final}", f"{passes} pass{'' if passes == 1 else 'es'}", gain],
                                            "zh-CN": [f"稳定在 {final}", f"{passes} 圈", gain]}, "drawn": drawn + [final]})
            else:
                wanted.append({"readouts": {"en": ["does not settle", "never", "no operating point"], "zh-CN": ["不会稳定", "永远不会", "没有工作点"]},
                               "drawn": drawn})
        checks.frames_show(self, figures.OUT, "t5-iteration", [f"{r:.1f} K/W" for r in electro_lab.SINK_STEPS], wanted)
        # A run that does not settle has no settled temperature, no loop gain and no number of passes: its frame
        # says so in words and prints none of them.
        manifest = checks.manifest(figures.OUT, "t5-iteration")
        for step, row in zip(manifest["steps"], rows):
            for file, content in checks.frame_texts(figures.OUT, "t5-iteration", step).items():
                for phrase in ("稳定在", "环路增益") if ".zh-CN" in file else ("settles at", "loop gain"):
                    self.assertEqual(phrase in content, row["settles"], f"{file}: {phrase}")
                # The scale is the one of the lesson's own figure. A run that settles stays on it; the one that
                # does not leaves it, and its frame says so and prints no pass from beyond the scale.
                beyond = [f(t, 1) for t in v(row["iterates"]) if t > top]
                self.assertEqual(bool(beyond), not row["settles"], file)
                self.assertEqual(("超出刻度" if ".zh-CN" in file else "leaves the scale") in content, not row["settles"], file)
                for number in beyond:
                    self.assertNotIn(number, content, f"{file} prints {number}, which lies beyond its scale")
            self.assertEqual("does not settle" in step["alt"]["en"], not row["settles"])
            self.assertEqual("sketch" in step["alt"]["en"], row["settles"] and row["outside_the_fitted_range"])
        # Only the last heat sink of the sweep leaves no operating point, and the lab refuses it when asked for one.
        # Until then a worse heat sink gives a hotter junction, a larger loop gain below one and more passes.
        self.assertEqual([r["settles"] for r in rows], [True] * (len(rows) - 1) + [False])
        settled = rows[:-1]
        for key in ("junction_temperature", "loop_gain"):
            self.assertEqual([v(r[key]) for r in settled], sorted(v(r[key]) for r in settled))
        self.assertLess(v(settled[-1]["loop_gain"]), 1.0)
        counts = [r["iterations_to_within_one_kelvin"] for r in settled]
        self.assertEqual(counts, sorted(counts))
        for row in settled:
            self.assertEqual(row["outside_the_fitted_range"], v(row["junction_temperature"]) > lc.MOSFET.t_j_max)
            self.assertEqual(len(v(row["iterates"])), electro_lab.PASSES + 1)
        last = rows[-1]
        self.assertEqual((last["junction_temperature"], last["loop_gain"], last["iterations_to_within_one_kelvin"]), (None, None, None))
        run = electro_lab.solve(1.0, v(last["sink_to_ambient"]), lc.T_AMBIENT, lc.MOSFET)["iterates"]
        self.assertEqual(v(last["iterates"]), run[:electro_lab.PASSES + 1])
        self.assertEqual(run, sorted(run))
        self.assertGreater(run[-1], electro_lab.T_SEARCH)
        self.assertGreater(run[-1] - run[-2], run[-2] - run[-3])                  # the steps grow again: it runs away
        with self.assertRaisesRegex(ValueError, "runs away"):
            electro_lab.analyse(r_sa=v(last["sink_to_ambient"]))
        # The default step is the iteration of the worked example.
        default = rows[electro_lab.SINK_STEPS.index(lc.R_SA)]
        self.assertEqual(v(default["iterates"]), v(loop["iterates"])[:electro_lab.PASSES + 1])
        self.assertLess(figures.ITERATION_SCALE[0], lc.T_AMBIENT)                  # the first pass starts on the scale
        self.assertEqual((v(default["junction_temperature"]), v(default["loop_gain"]), default["iterations_to_within_one_kelvin"]),
                         (v(loop["junction_temperature"]), v(loop["loop_gain"]), loop["iterations_to_within_one_kelvin"]))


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
            self.assertIn("not measurements", text(slug), slug)
            self.assertIn("**assumed**", text(slug), slug)
            self.assertIn("不是测量值", text(slug, "zh-CN"), slug)
            self.assertIn("**假设值**", text(slug, "zh-CN"), slug)

    def test_a_named_device_is_cited_with_record_and_tag_and_no_other_maker_appears(self):
        for slug in LESSONS:
            for language in ("en", "zh-CN"):
                body = text(slug, language)
                if "Wolfspeed" in body:
                    self.assertIn("wolfspeed_c3m0040120k", body, slug)
                    self.assertIn("v3.6.0", body, slug)
                for maker in ("Infineon", "ROHM", "onsemi", "STMicro", "Mitsubishi", "Semikron", "Fuji"):
                    self.assertNotIn(maker, body, f"{slug} ({language}) names {maker}")


if __name__ == "__main__":
    unittest.main()
