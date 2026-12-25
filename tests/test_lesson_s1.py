"""The lesson "Switching simulation with ngspice": its numbers are those of its lab's own solver, the statements it
makes about them hold, the netlist it prints is the one the lab writes, its interactive figure shows the lab's value
at every step, and its converter is the one of the other labs."""
import math
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "labs"))

import lesson_checks  # noqa: E402  (puts the labs and the figure modules on the path)
from lesson_checks import f  # noqa: E402

import buck_open  # noqa: E402
import s1_ngspice as figures  # noqa: E402
import simulation_netlist as lab  # noqa: E402
import switching_cell as cell_lab  # noqa: E402

MINUS = "\u2212"


def v(quantity: dict) -> float:
    return quantity["value"]


def small(value: float) -> str:
    """A small voltage as the interactive figure prints it: sign, one decimal, the unit that fits."""
    for scale, name in ((1e-3, "mV"), (1e-6, "μV"), (1e-9, "nV")):
        if abs(value) >= scale or name == "nV":
            return f(value / scale, 1, name, sign=True)


class NgspiceLesson(lesson_checks.LessonChecks, unittest.TestCase):
    SLUG = "switching-simulation-with-ngspice"
    FOLDER = "curriculum/power-electronics/modelling-and-control"
    MODULE = "pe.simulation"
    FIGURES = figures
    INTERACTIVE = ("s1-settling",)
    # The running design (24 V to 12 V) and the assumed values of the netlist the prose names: 20 mOhm, 50 ns, 20 ms,
    # and the coarse step of 400 ns that the lesson tries.
    GIVEN = ["24", "12", "20", "50", "400"]

    def quoted(self) -> list[str]:
        r = lab.default()
        ideal, model, filt = r["analytical"]["ideal_switches"], r["analytical"]["with_switch_resistance"], r["analytical"]["filter"]
        start, steady = r["startup"], r["steady_state"]
        last = steady["last_period"]
        coarse = next(row for row in r["against_time_step"] if row["steps_per_period"] == 25)
        return [
            f(v(start["peak_output_voltage"]), 2, "V"), f(v(start["peak_inductor_current"]), 2, "A"),
            f(1e3 * v(filt["time_constant_of_the_ring"]), 2, "ms"), f(v(filt["resonance"]) / 1e3, 2, "kHz"), f(v(filt["quality"]), 2),
            f(1e6 * v(coarse["on_time"]), 2, "μs"), f(v(coarse["output_mean"]), 3, "V"),
            f(v(last["output_voltage"]), 3, "V"), f(v(last["loss_in_the_switches"]), 2, "W"),
            f(v(ideal["output_voltage"]), 0, "V"), f(v(ideal["inductor_current"]), 1, "A"), f(v(ideal["inductor_ripple"]), 1, "A"),
            f(v(model["output_voltage"]), 3, "V"), f(1e3 * v(model["output_below_the_ideal_value"]), 1, "mV"),
            f(v(last["inductor_current"]), 3, "A"), f(v(last["inductor_ripple"]), 3, "A"), f(1e3 * v(last["capacitor_ripple"]), 2, "mV"),
            f(1e3 * v(steady["settled_after"]), 2, "ms"), f(v(steady["settled_after_time_constants"]), 1),
        ]

    def test_the_netlist_of_the_lesson_is_the_one_the_lab_writes(self):
        for language in ("en", "zh-CN"):
            blocks = re.findall(r"```text\n(.*?)```", self.text(language=language), flags=re.S)
            self.assertEqual(blocks, [lab.netlist()], language)
        self.assertEqual(lab.default()["netlist"]["text"], lab.netlist())
        # What the prose says of the netlist.
        inputs = lab.default()["inputs"]
        self.assertEqual((v(inputs["on_resistance"]), v(inputs["off_resistance"]), v(inputs["time_step"]), v(inputs["stop_time"])),
                         (0.02, 1e6, 50e-9, 20e-3))
        self.assertIn("S2    sw  0   hi  g   ideal", lab.netlist())     # the control voltage the other way round
        self.assertEqual(lab.netlist().count(".meas"), 5)
        self.assertEqual(sum("vout_mean" in line or "vout_prev" in line for line in lab.netlist().splitlines()), 2)  # "two of the .meas lines"

    def test_the_lesson_says_what_was_run_with_ngspice(self):
        # The netlist was run with ngspice 42 while the lesson was written; the lab keeps what it printed, and the
        # lesson's sentence is what that record says. The lesson's own numbers come from the lab's solver.
        record, last = lab.RECORDED_RUN, lab.default()["steady_state"]["last_period"]
        solver = {"vout_mean": v(last["output_voltage"]), "vout_pp": v(last["capacitor_ripple"]), "il_mean": v(last["inductor_current"]),
                  "il_pp": v(last["inductor_ripple"])}
        worst = max(abs(record[name] / solver[name] - 1.0) for name in solver)
        self.assertLess(worst, 1e-3)                                             # "within 0.1 %"
        self.assertAlmostEqual(worst, record["largest_relative_difference"], delta=5e-6)
        self.assertEqual(record["program"], "ngspice 42")
        self.assertIn("ngspice 42 ran this netlist; its mean output, mean inductor current and both ripples of the last period agreed with the "
                      "lab's solver within 0.1 %", self.text())
        self.assertEqual(set(record) - {"program", "largest_relative_difference"}, set(solver))     # the four quantities the sentence names
        self.assertIn("ngspice 42 运行过这份网表", self.text(language="zh-CN"))
        self.assertNotIn("not run here", self.text())
        self.assertNotIn("未在此运行", self.text(language="zh-CN"))
        self.assertIn("ngspice 42", lab.default()["netlist"]["status"])
        self.assertFalse(lab.default()["ngspice"]["executed"])                   # the figures and tests do not look for ngspice
        # Every figure says that it comes from the lab's solver.
        for name in figures.FIGURES:
            content = (ROOT / figures.OUT / f"{name}.svg").read_text(encoding="utf-8")
            self.assertRegex(content, r"solver")
            self.assertRegex((ROOT / figures.OUT / f"{name}.zh-CN.svg").read_text(encoding="utf-8"), "求解器")
            self.assertNotIn("ngspice", content)

    def test_statements_about_the_numbers_hold(self):
        r = lab.default()
        ideal, model, filt = r["analytical"]["ideal_switches"], r["analytical"]["with_switch_resistance"], r["analytical"]["filter"]
        start, steady = r["startup"], r["steady_state"]
        last = steady["last_period"]
        # The key picture: overshoot before settling; the steady state is the end of the run.
        self.assertGreater(v(start["peak_output_voltage"]), 1.6 * v(model["output_voltage"]))
        self.assertGreater(v(start["peak_inductor_current"]), 4.0 * v(model["inductor_current"]))
        self.assertLess(min(v(row["inductor_current_mean"]) for row in start["rows"]), 0.0)       # "swings below zero" (alternative text)
        # Steady state: the formula of the time constant, a straight line on the logarithmic scale, the trap.
        L, C, R, Rs = 150e-6, 100e-6, 4.8, v(model["resistance_in_series_with_the_inductor"])
        self.assertAlmostEqual(v(filt["time_constant_of_the_ring"]), 2 * L * C / (L / R + Rs * C), delta=1e-12)
        self.assertAlmostEqual(Rs, 0.02, delta=1e-8)                                              # "that of the closed switch"
        rows = steady["envelope"]
        logs = [math.log(v(row["largest_change"])) for row in rows]
        slopes = [(b - a) / (v(q["time"]) - v(p["time"])) for a, b, p, q in zip(logs, logs[1:], rows, rows[1:])]
        for slope in slopes[1:]:
            self.assertAlmostEqual(slope, -1.0 / v(filt["time_constant_of_the_ring"]), delta=0.03 / v(filt["time_constant_of_the_ring"]))
        self.assertTrue(steady["reached"])
        self.assertEqual(v(steady["tolerance"]), 1e-6)
        # The trap: at 12 ms the change from the period before is far below the tolerance while the run is not yet settled.
        early = next(row for row in r["against_stop_time"] if row["periods"] == 1200)
        self.assertLess(abs(v(early["change_from_the_period_before"])), v(steady["tolerance"]))
        self.assertLess(v(early["stop_time"]), v(steady["settled_after"]))
        self.assertEqual(steady["window_periods"], math.ceil(v(filt["periods_per_ring"]) / 2.0))
        self.assertAlmostEqual(v(steady["settled_after_time_constants"]), v(steady["settled_after"]) / v(filt["time_constant_of_the_ring"]))
        # The time step: three steps give the right mean, three do not; the error is not monotonic and stays in its bound.
        steps = r["against_time_step"]
        off = [abs(v(row["difference_from_the_analytical_value"])) > 1e-3 for row in steps]
        self.assertEqual(off, [False, True, False, True, False, True])
        self.assertEqual([round(1e9 * v(row["time_step"])) for row in steps], [50, 80, 200, 400, 1000, 2000])
        for row in steps:
            self.assertLessEqual(abs(v(row["difference_from_the_analytical_value"])), 24.0 * v(row["time_step"]) / 1e-5)
            self.assertAlmostEqual(v(row["output_mean"]), v(row["analytical_value_for_the_duty_seen"]), delta=1e-6)
        self.assertLess(v(steps[3]["on_time"]), 5e-6)                                             # "shrinks"
        self.assertAlmostEqual(v(steps[-1]["output_mean"]), 9.56, delta=0.01)                     # alternative text: "near 9.6 V"
        # Comparison: the prediction equals the simulation to every digit shown; the ripples stay.
        self.assertEqual(f(v(model["output_voltage"]), 3, "V"), f(v(last["output_voltage"]), 3, "V"))
        self.assertAlmostEqual(v(model["output_voltage"]), 0.5 * 24.0 * R / (R + Rs), delta=1e-9)
        self.assertLess(v(last["output_voltage"]), v(ideal["output_voltage"]))
        self.assertEqual(f(v(last["inductor_ripple"]), 1, "A"), f(v(ideal["inductor_ripple"]), 1, "A"))
        self.assertEqual(f(1e3 * v(last["capacitor_ripple"]), 0), f(1e3 * v(ideal["capacitor_ripple"]), 0))
        self.assertEqual(f(1e3 * v(ideal["capacitor_ripple"]), 0, "mV"), "5 mV")                  # the single digit of the worked example
        self.assertEqual(len(r["against_on_resistance"]), 5)
        self.assertAlmostEqual(v(r["against_on_resistance"][-1]["predicted_output"]), 11.76, delta=0.01)
        # What the simulation does not tell: conduction loss only; four steps closed, five open, nothing between.
        self.assertEqual(v(last["switching_loss"]), 0.0)
        self.assertAlmostEqual(v(last["input_power"]) - v(last["load_power"]), v(last["loss_in_the_switches"]), delta=1e-3)
        self.assertEqual([row["upper_switch_closed"] for row in r["edge"]["rows"]], [True] * 4 + [False] * 5)
        self.assertIn("switching loss", r["not_modelled"])
        # Worked example, step 5 and the tolerance.
        self.assertTrue(r["comparison"]["the_time_step_keeps_the_duty_cycle"])

    def test_the_answers_of_the_self_check(self):
        text = lab.netlist()
        self.assertIn("L1    lx  out", text)
        self.assertIn("Vil   sw  lx  DC 0", text)
        self.assertEqual(f(math.log(1e6), 1), "13.8")
        self.assertEqual(f(13.8 * 2.0, 1, "ms"), "27.6 ms")
        self.assertAlmostEqual(250e-9 * 200e3, 0.05)
        self.assertAlmostEqual(0.05 * 48.0, 2.4)
        answer = lab.balances(48.0, 0.25, 200e3, 150e-6, 100e-6, 6.0, 0.06, 1e9)
        self.assertEqual(f(answer["output"], 3, "V"), "11.881 V")
        last = lab.default()["steady_state"]["last_period"]
        self.assertEqual(f(100.0 * v(last["load_power"]) / v(last["input_power"]), 1), "99.6")
        # The prediction asked for in "Try it" has an answer the lab gives.
        tried = lab.analyse(on_resistance=0.05, ngspice=False)
        self.assertAlmostEqual(12.0 - v(tried["steady_state"]["last_period"]["output_voltage"]), 12.0 * 0.05 / 4.85, delta=1e-5)

    def test_every_frame_shows_the_lab_values_of_its_step(self):
        data = self.manifest("s1-settling")
        rows = lab.default()["against_stop_time"]
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual([step["number"] for step in data["steps"]], [round(1e3 * v(row["stop_time"]), 6) for row in rows])
        self.assertEqual([step["number"] for step in data["steps"]], [1.0, 2.0, 4.0, 8.0, 12.0, 16.0, 20.0])
        self.assertEqual(data["default"], len(rows) - 1)
        for step, row in zip(data["steps"], rows):
            expected = [f(v(row["output_mean"]), 3, "V"), small(v(row["change_from_the_period_before"])),
                        small(v(row["difference_from_the_analytical_value"]))]
            stop = f"{1e3 * v(row['stop_time']):g} ms"
            for language in ("en", "zh-CN"):
                self.assertEqual([readout["value"][language] for readout in step["readouts"]], expected)
                self.assertEqual(step["value"][language], stop)
                for text in expected + [stop, f"{row['periods']} "]:
                    self.assertIn(text, step["alt"][language])
            for file, content in self.frame_texts("s1-settling", step).items():
                for text in expected + [stop, "0.90 ms"]:
                    self.assertIn(text, content, file)
        default = data["steps"][data["default"]]
        self.assertEqual([r["value"]["en"] for r in default["readouts"]], ["11.950 V", MINUS + "0.2 nV", MINUS + "0.5 nV"])
        first = data["steps"][0]
        self.assertEqual([r["value"]["en"] for r in first["readouts"]], ["12.333 V", "+322.4 mV", "+382.7 mV"])

    def test_the_figures_show_the_lab_values(self):
        r = lab.default()
        texts = {name: re.sub(r"<[^>]+>", "", (ROOT / figures.OUT / f"{name}.svg").read_text(encoding="utf-8")) for name in figures.FIGURES}
        start, model = r["startup"], r["analytical"]["with_switch_resistance"]
        for text in (f(v(start["peak_output_voltage"]), 2, "V"), f(v(start["peak_inductor_current"]), 2, "A"),
                     f(v(model["output_voltage"]), 3, "V"), f(v(model["inductor_current"]), 3, "A")):
            self.assertIn(text, texts["s1-startup"])
        for row in r["against_time_step"]:
            if abs(v(row["difference_from_the_analytical_value"])) > 1e-3:
                self.assertIn(f(v(row["output_mean"]), 3, "V"), texts["s1-step"])
        here = next(row for row in r["against_on_resistance"] if abs(v(row["on_resistance"]) - 0.02) < 1e-12)
        self.assertIn(f(v(here["simulated_output"]), 3, "V"), texts["s1-resistance"])
        self.assertIn(f(1e3 * v(here["below_the_ideal_output"]), 1, "mV"), texts["s1-resistance"])
        last = r["steady_state"]["last_period"]
        edge = r["edge"]["rows"]
        for text in (f(v(last["loss_in_the_switches"]), 2, "W"), f(v(last["input_power"]), 2, "W"),
                     f(v(edge[3]["switch_node"]), 2, "V"), f(v(edge[4]["switch_node"]), 2, "V")):
            self.assertIn(text, texts["s1-edge"])

    def test_one_design(self):
        r = lab.default()
        ideal, inputs = r["analytical"]["ideal_switches"], r["inputs"]
        cell = cell_lab.analyse(simulate=False)
        for name in ("v_in", "duty", "frequency", "inductance", "capacitance", "load"):
            self.assertEqual(v(inputs[name]), v(cell["inputs"]["v_high" if name == "v_in" else name]), name)
        self.assertEqual(v(ideal["output_voltage"]), v(cell["buck"]["output_voltage"]))
        self.assertEqual(v(ideal["inductor_current"]), v(cell["buck"]["inductor_current"]))
        self.assertAlmostEqual(v(ideal["inductor_ripple"]), v(cell["buck"]["inductor_ripple"]), places=12)
        self.assertAlmostEqual(v(ideal["capacitor_ripple"]), v(cell["buck"]["capacitor_ripple"]), places=14)
        first = buck_open.calculate()
        self.assertAlmostEqual(v(ideal["inductor_ripple"]), v(first["inductor_ripple_pp"]), places=12)
        self.assertEqual(v(ideal["inductor_current"]), v(first["output_current"]))
        limit = r["ideal_limit"]
        self.assertAlmostEqual(v(limit["output_voltage"]["simulated"]), v(cell["buck"]["output_voltage"]), delta=1e-6)
        self.assertAlmostEqual(v(limit["inductor_ripple"]["simulated"]), v(cell["buck"]["inductor_ripple"]), delta=4e-4)
        self.assertAlmostEqual(v(limit["capacitor_ripple"]["simulated"]), v(cell["buck"]["capacitor_ripple"]), delta=5e-6)


if __name__ == "__main__":
    unittest.main()
