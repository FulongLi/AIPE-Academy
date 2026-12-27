"""The picture-first lesson on variability, ramps and smoothing: every number taught is computed by its lab from the
cloud of the course plant's synthetic day, the smoothed output keeps to its limit, and the inherited checks keep the
editions in step, the figures current and the interactive figure in its contract."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/renewable-energy"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plant_design as plant  # noqa: E402
import re_ramps_smoothing as lab  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import re12_ramps_smoothing  # noqa: E402

SLUG = "variability-ramps-and-smoothing"


def kw(value: float) -> str:
    return f(value / 1e3, 2, "kW")


class RampsAndSmoothing(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/renewable-energy/grid-integration-and-systems", "re.integration"
    FIGURES, LEAST_DELIMITERS, INTERACTIVE = re12_ramps_smoothing, 12, ("re12-cloud",)
    GIVEN: list[str] = []

    def quoted(self):
        d = lab.analyse()
        coming, going, smooth = d["cloud"]["coming"], d["cloud"]["going"], d["smoothing"]
        windows = {v(r["window"]): r for r in d["ramp_against_the_window"]}
        return [
            f(100 * v(d["inputs"]["cloud_share"]), 0, "%"), f(v(coming["lasts"]), 0, "s"), kw(v(coming["array_before"])), kw(v(coming["array_after"])),
            kw(-v(coming["change"])), f(100 * v(coming["ramp_over_the_inverter_rating"]), 1, "%"), f(v(d["inputs"]["inverter_rating"]) / 1e3, 0, "kW"),
            f(100 * v(d["inputs"]["ramp_limit"]), 0, "%"), kw(v(smooth["coming"]["battery_peak_power"])), f(v(smooth["coming"]["battery_energy"]), 0, "Wh"),
            f(v(smooth["coming"]["time_until_the_output_meets_the_array"]), 0, "s"), f(100 * v(smooth["coming"]["share_of_the_battery_power"]), 0, "%"),
            kw(v(going["change"])), kw(v(smooth["going"]["battery_peak_power"])), f(v(smooth["going"]["battery_energy"]), 0, "Wh"),
            f(100 * v(windows[60.0]["ramp_over_the_inverter_rating"]), 1, "%"), f(100 * v(windows[900.0]["ramp_over_the_inverter_rating"]), 1, "%"),
            f(v(d["headroom"]["energy_given_up"]) / 1e3, 1, "kWh"), f(v(d["headroom"]["energy_of_the_day"]) / 1e3, 1, "kWh"),
        ]

    def test_the_cloud_is_that_of_the_design(self):
        d = lab.analyse()
        self.assertTrue(no_nan(d))
        design = plant.design()["day"]
        self.assertEqual((v(d["cloud"]["coming"]["lasts"]), v(d["inputs"]["ramp_limit"])), (v(design["cloud_edge"]), v(design["ramp_limit"])))
        # The array through an edge is the day of the design at that moment, second by second.
        for edge, hour in lab.EDGES.items():
            for second in (-60, 0, 7, 15, 30, 31, 200, 1200):
                self.assertAlmostEqual(lab.at(edge, second), plant.pv_power(hour + second / 3600.0, cloud=True), delta=0.6, msg=(edge, second))
        # The plan quotes these: about 4.7 kW, 94 % of the rating per minute against 10 %.
        coming = d["cloud"]["coming"]
        self.assertEqual((f(-v(coming["change"]) / 1e3, 1), f(100 * v(coming["ramp_over_the_inverter_rating"]), 0)), ("4.7", "94"))
        self.assertAlmostEqual(v(d["headroom"]["energy_of_the_day"]), v(design["clear"]["pv_power"]), places=6)

    def test_the_output_keeps_to_its_limit_and_the_battery_fills_the_area(self):
        for limit in lab.RAMPS:
            for edge in lab.EDGES:
                run = lab.smooth(edge, limit)
                rows = run["rows"]
                rate = limit * lab.RATING / 60.0
                self.assertLessEqual(max(abs(b[2] - a[2]) for a, b in zip(rows, rows[1:])), rate * (1.0 + 1e-9) + 1e-9, (edge, limit))
                # The battery is the difference between output and array, and its energy the area of that difference.
                self.assertTrue(all(abs(o - a - b) < 1e-9 for _, a, o, b in rows))
                self.assertAlmostEqual(run["energy"], sum(b for _, _, _, b in rows) / 3600.0, places=9)
                # The battery discharges when the cloud comes and charges when it goes.
                self.assertGreaterEqual(run["peak"] * (1.0 if edge == "coming" else -1.0), 0.0)
        rows = lab.analyse()["against_ramp_limit"]
        power = [v(r["coming"]["battery_peak_power"]) for r in rows]
        energy = [v(r["coming"]["battery_energy"]) for r in rows]
        self.assertEqual(power, sorted(power, reverse=True))
        self.assertEqual(energy, sorted(energy, reverse=True))
        # "Predict first": half the limit, about twice the energy and hardly more power.
        self.assertAlmostEqual(energy[0] / energy[1], 2.0, delta=0.2)
        self.assertLess(power[0] / power[1], 1.1)
        # The triangle of the lesson: the energy is close to dP^2 / (2 R), and below it, because the edge takes its time.
        drop = -v(lab.analyse()["cloud"]["coming"]["change"])
        triangle = drop ** 2 / (2.0 * 0.10 * lab.RATING / 60.0) / 3600.0
        self.assertLess(energy[1], triangle)
        self.assertGreater(energy[1], 0.85 * triangle)
        # With a limit as steep as the cloud itself the battery has next to nothing to do.
        self.assertLess(power[-1], 0.01 * drop)

    def test_the_ramp_depends_on_the_window(self):
        rows = lab.analyse()["ramp_against_the_window"]
        ramps = [v(r["ramp_over_the_inverter_rating"]) for r in rows]
        self.assertEqual(ramps, sorted(ramps, reverse=True))
        self.assertLess(ramps[-1], plant.RAMP_LIMIT)          # a fifteen-minute series would call this cloud harmless
        self.assertGreater(ramps[0], 9.0 * plant.RAMP_LIMIT)
        # The 15-minute samples of the day show no more than that.
        day = plant.day(cloud=True)["pv_power"]
        largest = max(abs(b - a) for a, b in zip(day, day[1:]))
        self.assertAlmostEqual(largest / 15.0 / lab.RATING, ramps[-1], delta=0.004)

    def test_curtailment_and_headroom(self):
        d = lab.analyse()
        self.assertAlmostEqual(v(d["curtailment"]["energy_not_harvested_at_the_going_edge"]), v(d["smoothing"]["going"]["battery_energy"]))
        own = sum(min(1000.0, p) for p in plant.day()["pv_power"]) * plant.DAY_STEP
        self.assertAlmostEqual(v(d["headroom"]["energy_given_up"]), own, places=6)

    def test_statements_of_the_lesson(self):
        text, zh = self.text(), self.text(language="zh-CN")
        for phrase in ("They are assumed", "the day is synthetic", "no measured irradiance"):
            self.assertIn(phrase, text)
        for phrase in ("它们是假设的", "合成的", "没有任何实测的辐照度"):
            self.assertIn(phrase, zh)

    def test_refusals_and_command_line(self):
        for limit in (0.0, -0.1, 0.01, 1.5, float("nan")):
            with self.assertRaises(ValueError, msg=str(limit)):
                lab.analyse(ramp_limit=limit)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/renewable-energy/re_ramps_smoothing.py", ["--ramp-limit", "3"])
        self.assertEqual(result["inputs"]["ramp_limit"]["value"], plant.RAMP_LIMIT)

    def test_cloud_frames_show_what_the_lab_computes(self):
        rows = []
        for limit in lab.RAMPS:
            s = lab.analyse(ramp_limit=limit)["smoothing"]["coming"]
            wanted = [kw(v(s["battery_peak_power"])), f(v(s["battery_energy"]), 0, "Wh"), f(v(s["time_until_the_output_meets_the_array"]), 0, "s")]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("re12-cloud", [f"{100 * limit:.0f} % per minute" for limit in lab.RAMPS], rows)


if __name__ == "__main__":
    unittest.main()
