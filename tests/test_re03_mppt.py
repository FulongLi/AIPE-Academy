"""The picture-first lesson on maximum power point tracking: every number taught is computed by its lab on the array
of the course plant, the tracker behaves as the lesson says it does, and the inherited checks keep the editions in
step, the figures current and the interactive figure in its contract."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/renewable-energy"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import pv_model  # noqa: E402
import re_mppt_tracking as lab  # noqa: E402
import re_pv_string_shading as strings  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import re03_mppt  # noqa: E402

SLUG = "maximum-power-point-tracking"


def kw(value: float) -> str:
    return f(value / 1e3, 2, "kW")


class Tracking(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/renewable-energy/solar-photovoltaics", "re.mppt"
    FIGURES, LEAST_DELIMITERS, INTERACTIVE = re03_mppt, 20, ("re03-step",)
    GIVEN: list[str] = []
    LATIN_ALLOWED = ("d",)

    def quoted(self):
        d = lab.analyse()
        a, load, climb, shade = d["array"], d["fixed_load"], d["climb"], d["shade"]
        rows = {v(r["step"]): r for r in d["against_step"]}
        return [
            kw(v(a["p_mp"])), f(v(a["v_mp"]), 0, "V"), f(v(a["dc_bus"]), 0, "V"), f(v(a["duty_cycle"]), 3),
            f(v(climb["start"]), 0, "V"), f(1e3 * v(d["inputs"]["period"]), 0, "ms"), f(v(climb["time_to_the_first_reversal"]), 2, "s"),
            *[f(v(x), 0, "V") for x in climb["voltages_visited_in_steady_state"]], f(v(climb["power_lost"]), 1, "W"),
            f(v(rows[32.0]["step"]), 0, "V"), f(v(rows[32.0]["power_lost_at_standard_test_conditions"]), 1, "W"),
            kw(v(shade["tracker_from_open_circuit"]["mean_power"])), kw(v(shade["largest_maximum"]["power"])),
            f(v(shade["tracker_from_open_circuit"]["mean_voltage"]), 0, "V"), kw(v(shade["tracker_from_open_circuit"]["power_left_unused"])),
            f(v(load["resistance"]), 1, "Ω"), f(v(load["voltage"]), 0, "V"), kw(v(load["power"])), kw(v(load["maximum_power_there"])),
            f(v(rows[1.0]["largest_distance_from_the_maximum_during_the_edge"]), 1, "V"),
            f(v(rows[4.0]["largest_distance_from_the_maximum_during_the_edge"]), 1, "V"),
        ]

    def test_the_array_and_the_tracker_are_those_of_the_design(self):
        d = lab.analyse()
        self.assertTrue(no_nan(d))
        design = plant.design()["pv"]
        self.assertAlmostEqual(v(d["array"]["p_mp"]), v(design["power"]), places=9)
        self.assertAlmostEqual(v(d["array"]["duty_cycle"]), v(design["duty_at_mpp"]), places=12)
        self.assertEqual((v(d["inputs"]["step"]), v(d["inputs"]["period"])), (v(design["mppt_step"]), v(design["mppt_period"])))
        # The plan quotes these.
        self.assertEqual(f(v(d["array"]["duty_cycle"]), 3), "0.333")
        self.assertEqual(f(v(d["array"]["v_mp"]), 0), "533")
        self.assertEqual((f(v(d["inputs"]["step"]), 0), f(1e3 * v(d["inputs"]["period"]), 0)), ("4", "50"))
        # The array is twice the string of the module model, at any voltage.
        for voltage in (100.0, 400.0, 533.0, 650.0):
            self.assertAlmostEqual(lab.array_current(voltage), 2.0 * pv_model.current_at_voltage(voltage / 18.0, plant.PV_MODULE))

    def test_perturb_and_observe_climbs_and_then_visits_three_voltages(self):
        full = plant.array_point()
        for step in lab.STEPS:
            climb = lab.climb(step)
            visited = [v(x) for x in climb["voltages_visited_in_steady_state"]]
            self.assertEqual(len(visited), 3, step)
            self.assertAlmostEqual(visited[1] - visited[0], step)
            self.assertAlmostEqual(visited[2] - visited[1], step)
            self.assertLess(abs(visited[1] - full["v_mp"]), step)                  # the middle one is within a step of the maximum
            self.assertLessEqual(v(climb["mean_power"]), full["p_mp"])
            # The climb takes the distance from open circuit over the step, one period each.
            expected = (675.0 - visited[0]) / step * lab.PERIOD
            self.assertAlmostEqual(v(climb["time_to_the_first_reversal"]), expected, places=9)
        rows = lab.analyse()["against_step"]
        losses = [v(r["power_lost_at_standard_test_conditions"]) for r in rows]
        times = [v(r["time_from_open_circuit"]) for r in rows]
        self.assertEqual(losses, sorted(losses))
        self.assertEqual(times, sorted(times, reverse=True))
        # The loss goes roughly with the square of the step: a step 32 times as large loses several hundred times as much.
        self.assertGreater(losses[-1] / losses[0], 300.0)
        # An independent estimate of the steady loss at the step of the design: the mean of the power at the voltages visited.
        visited = [v(x) for x in lab.climb(4.0)["voltages_visited_in_steady_state"]]
        mean = sum(x * lab.array_current(x) for x in (visited[0], visited[1], visited[2], visited[1])) / 4.0
        self.assertAlmostEqual(v(lab.analyse()["climb"]["power_lost"]), full["p_mp"] - mean, places=6)

    def test_incremental_conductance(self):
        d = lab.analyse()
        inc = d["incremental_conductance"]
        self.assertAlmostEqual(v(inc["conductance_at_the_maximum"]), v(inc["incremental_conductance_at_the_maximum"]), delta=1e-5)
        self.assertTrue(inc["same_voltages_as_perturb_and_observe_in_steady_light"])
        left, right = lab.conductances(480.0), lab.conductances(600.0)
        self.assertLess(left[1], left[0])
        self.assertGreater(right[1], right[0])

    def test_the_two_failures(self):
        d = lab.analyse()
        shade = d["shade"]
        # The shaded array is twice the string of the shading lab, and its curve is that of the string.
        string = strings.shaded_string(500.0)["with_bypass_diodes"]
        self.assertAlmostEqual(v(shade["largest_maximum"]["power"]), 2.0 * v(string["largest"]["power"]))
        self.assertAlmostEqual(lab.shaded_array_current(v(string["second"]["voltage"])), 2.0 * v(string["second"]["current"]), delta=0.01)
        self.assertFalse(shade["tracker_from_open_circuit"]["on_the_largest_maximum"])
        self.assertLess(abs(v(shade["tracker_from_open_circuit"]["mean_voltage"]) - v(shade["second_maximum"]["voltage"])), 4.0)
        # "Predict first": steps of 32 V jump over the lower hill.
        self.assertTrue(lab.analyse(step=32.0)["shade"]["tracker_from_open_circuit"]["on_the_largest_maximum"])
        # The cloud: the smallest step strays farthest, the step of the design far less, and none takes long afterwards.
        rows = {v(r["step"]): r for r in d["against_step"]}
        stray = {step: v(r["largest_distance_from_the_maximum_during_the_edge"]) for step, r in rows.items()}
        self.assertGreater(stray[1.0], 4.0 * stray[4.0])
        self.assertGreater(stray[1.0], max(stray.values()) - 1e-9)
        self.assertTrue(all(v(r["time_to_find_the_maximum_after_the_edge"]) < 1.0 for r in rows.values()))
        missed = {step: v(r["energy_missed_during_the_edge"]) for step, r in rows.items()}
        self.assertEqual(min(missed, key=missed.get), plant.MPPT_STEP)   # the step of the design misses least while the edge passes
        # Under the cloud the voltage of the maximum moves little, because the cells cool as the light falls.
        self.assertLess(abs(v(d["cloud"]["maximum_before"]) - v(d["cloud"]["maximum_after"])), 15.0)
        self.assertAlmostEqual(v(d["incremental_conductance"]["largest_distance_from_the_maximum_during_the_edge"]), stray[4.0], delta=1.0)

    def test_a_fixed_resistance_misses_the_maximum_at_half_the_light(self):
        load = lab.analyse()["fixed_load"]
        self.assertAlmostEqual(v(load["voltage"]) / v(load["resistance"]), lab.array_current(v(load["voltage"]), 500.0), places=6)
        self.assertLess(v(load["share_of_the_maximum"]), 0.6)
        self.assertLess(abs(v(load["voltage_of_that_maximum"]) - plant.array_point()["v_mp"]), 10.0)

    def test_statements_of_the_lesson(self):
        text, zh = self.text(), self.text(language="zh-CN")
        for phrase in ("Every value is assumed", "idealised tracker", "ripple and noise"):
            self.assertIn(phrase, text)
        for phrase in ("所有数值均为假设", "理想化跟踪器", "（英文）"):
            self.assertIn(phrase, zh)

    def test_refusals_and_command_line(self):
        for step in (0.0, -4.0, 0.1, 80.0, float("nan")):
            with self.assertRaises(ValueError, msg=str(step)):
                lab.analyse(step=step)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/renewable-energy/re_mppt_tracking.py", ["--step", "0"])
        self.assertAlmostEqual(result["array"]["p_mp"]["value"], plant.array_point()["p_mp"], places=6)

    def test_step_frames_show_what_the_lab_computes(self):
        rows = []
        for row in lab.analyse()["against_step"]:
            wanted = [f(v(row["time_from_open_circuit"]), 2, "s"), f(v(row["power_lost_at_standard_test_conditions"]), 1, "W"),
                      f(v(row["largest_distance_from_the_maximum_during_the_edge"]), 1, "V")]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("re03-step", [f"{step:.0f} V" for step in lab.STEPS], rows)


if __name__ == "__main__":
    unittest.main()
