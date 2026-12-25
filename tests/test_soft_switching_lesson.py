"""The picture-first lesson on soft switching: every number taught is computed by its lab, the statements the lesson
makes about those numbers hold, the lab agrees with the device and the inverter it continues, and the inherited
checks keep the editions in step, the figures current and the interactive figure within its contract."""
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/power-electronics"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import device_core as dev  # noqa: E402
import inverter_core as core  # noqa: E402
import soft_switching as lab  # noqa: E402
import lesson_checks  # noqa: E402
from lesson_checks import LessonChecks, f, v, no_nan  # noqa: E402
import z1_soft_switching  # noqa: E402

MU = "\u03bc"
SLUG = "soft-switching-zvs-and-zcs"


class SoftSwitching(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = SLUG, "curriculum/power-electronics/isolated-and-resonant", "pe.resonant"
    FIGURES, GIVEN, LEAST_DELIMITERS, LEAST_QUOTED, INTERACTIVE = z1_soft_switching, [], 6, 5, ("z1-transition",)

    def quoted(self):
        d = lab.analyse()
        row = {v(r["current"]): r for r in d["against_current"]}
        return [
            f(v(d["inputs"]["dc_link_voltage"]), 0, "V"), f(1e6 * v(d["inputs"]["inductance"]), 0, MU + "H"), f(1e9 * v(d["inputs"]["dead_time"]), 0, "ns"),
            f(1e9 * v(d["charge"]["output_charge"]), 0, "nC"), f(1e9 * v(d["charge"]["charge_the_leg_must_move"]), 0, "nC"),
            f(v(d["inputs"]["load_current"]), 1, "A"), f(1e9 * v(d["stiff_current"]["time_at_the_load_current"]), 0, "ns"),
            f(v(d["stiff_current"]["least_current_for_the_dead_time"]), 1, "A"), f(1e6 * v(d["charge"]["energy_the_inductor_must_give"]), 0, MU + "J"),
            f(v(d["energy_condition"]["least_current"]), 1, "A"), f(v(d["transition"]["current"]), 0, "A"), f(1e9 * v(d["transition"]["time"]), 0, "ns"),
            f(v(row[4.0]["current"]), 0, "A"), f(v(row[4.0]["voltage_left"]), 0, "V"), f(1e3 * v(d["hard_switching"]["turn_on_energy"]), 2, "mJ"),
        ]

    def test_charge_and_energy_conditions(self):
        d = lab.analyse()
        q_oss, v_dc = v(d["charge"]["output_charge"]), v(d["inputs"]["dc_link_voltage"])
        self.assertAlmostEqual(v(d["charge"]["charge_the_leg_must_move"]), 2.0 * q_oss)
        self.assertAlmostEqual(v(d["charge"]["energy_the_inductor_must_give"]), q_oss * v_dc)
        # Half L I squared at the least current is exactly that energy.
        least, inductance = v(d["energy_condition"]["least_current"]), v(d["inputs"]["inductance"])
        self.assertAlmostEqual(0.5 * inductance * least ** 2, q_oss * v_dc, delta=1e-9 * q_oss * v_dc)
        # A stiff current moves the charge in charge over current; the dead time sets the least such current.
        self.assertAlmostEqual(v(d["stiff_current"]["time_at_the_load_current"]), 2.0 * q_oss / v(d["inputs"]["load_current"]))
        self.assertAlmostEqual(v(d["stiff_current"]["least_current_for_the_dead_time"]), 2.0 * q_oss / v(d["inputs"]["dead_time"]))
        # The capacitance is far larger at low voltage, which is why the charge and not one capacitance is used.
        self.assertGreater(v(d["charge"]["capacitance_at_low_voltage"]), 10.0 * v(d["charge"]["capacitance_at_the_link_voltage"]))
        self.assertGreater(v(d["charge"]["charge_equivalent_capacitance"]), v(d["charge"]["energy_equivalent_capacitance"]))
        self.assertTrue(no_nan(d))

    def test_the_transition_reaches_the_rail_only_above_the_least_current(self):
        d = lab.analyse()
        least = v(d["energy_condition"]["least_current"])
        left = []
        for row in d["against_current"]:
            self.assertEqual(row["reaches_the_rail"], v(row["current"]) >= least, row["current"])
            self.assertEqual(v(row["energy_lost_if_turned_on_at_the_peak"]) == 0.0, row["reaches_the_rail"])
            left.append(v(row["voltage_left"]))
        self.assertEqual(left, sorted(left, reverse=True))
        self.assertEqual([v(r["current"]) for r in d["against_current"]], list(lab.CURRENTS))
        # "Predict first": five times the inductance needs the current divided by the square root of five.
        big = lab.analyse(inductance=50e-6)
        self.assertAlmostEqual(v(big["energy_condition"]["least_current"]), least / math.sqrt(5.0), delta=1e-6)
        # A larger inductor current arrives sooner.
        times = [v(r["time"]) for r in d["against_current"] if r["reaches_the_rail"]]
        self.assertEqual(times, sorted(times, reverse=True))

    def test_the_lab_continues_the_inverter_and_its_device(self):
        d = lab.analyse()
        op = core.OperatingPoint()
        self.assertAlmostEqual(v(d["inputs"]["load_current"]), op.current_peak, places=6)
        self.assertEqual(v(d["inputs"]["dc_link_voltage"]), op.v_dc)
        self.assertEqual(v(d["inputs"]["switching_frequency"]), op.f_sw)
        # The capacitive part of a hard turn-on is the energy the link gives to recharge the leg: Q_oss V_dc.
        hard = d["hard_switching"]
        self.assertAlmostEqual(v(hard["of_which_capacitive"]), v(d["charge"]["output_charge"]) * op.v_dc)
        self.assertLess(v(hard["of_which_capacitive"]), v(hard["turn_on_energy"]))
        self.assertAlmostEqual(v(hard["capacitive_loss_at_ten_times_the_frequency"]), 10.0 * v(hard["capacitive_loss_at_the_switching_frequency"]))
        # Zero-current switching: the IGBT tail and the diode recovery are larger than the MOSFET turn-off.
        zero = d["zero_current"]
        self.assertGreater(v(zero["igbt_turn_off_energy_at_the_load_current"]), v(zero["mosfet_turn_off_energy"]))
        self.assertGreater(v(zero["diode_recovery_event"]), v(zero["mosfet_turn_off_energy"]))

    def test_charge_and_best_case_loss_by_an_independent_quadrature(self):
        d = lab.analyse()
        device, v_dc, n = dev.MOSFET, v(d["inputs"]["dc_link_voltage"]), 200000

        def integral(function, a, b):
            h = (b - a) / n
            return h * (0.5 * function(a) + sum(function(a + k * h) for k in range(1, n)) + 0.5 * function(b))

        charge = lambda a, b: integral(device.c_oss, a, b)
        energy = lambda a, b: integral(lambda x: x * device.c_oss(x), a, b)
        self.assertAlmostEqual(v(d["charge"]["output_charge"]), charge(0.0, v_dc), delta=2e-4 * charge(0.0, v_dc))
        row = next(r for r in d["against_current"] if v(r["current"]) == 4.0)
        reached, left = v(row["voltage_reached"]), v(row["voltage_left"])
        lost = energy(0.0, left) + charge(reached, v_dc) * v_dc - energy(reached, v_dc)
        self.assertAlmostEqual(v(row["energy_lost_if_turned_on_at_the_peak"]), lost, delta=2e-3 * lost)

    def test_enough_energy_is_not_enough_without_the_dead_time(self):
        d = lab.analyse()
        for row in d["against_current"]:
            self.assertEqual(row["within_the_dead_time"], row["reaches_the_rail"] and v(row["time"]) <= v(d["inputs"]["dead_time"]))
        slow = lab.analyse(inductance=50e-6, current=2.3)       # above the least current, and still too late
        self.assertTrue(slow["energy_condition"]["satisfied"])
        self.assertFalse(slow["transition"]["within_the_dead_time"])

    def test_statements_of_the_lesson(self):
        text = self.text()
        self.assertIn("not a measurement", text)
        self.assertIn("describe no product", text)
        self.assertIn("read for this lesson and not run", text)
        self.assertIn("没有运行", self.text(language="zh-CN"))
        source = (ROOT / "labs/power-electronics/soft_switching.py").read_text(encoding="utf-8")
        self.assertNotRegex(source, r"import aipe_|from aipe_")

    def test_refusals_and_command_line(self):
        for kwargs in ({"inductance": 0.0}, {"current": -1.0}, {"dead_time": 0.0}, {"current": float("nan")}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                lab.analyse(**kwargs)
        result = lesson_checks.lab_runs_and_refuses(self, "labs/power-electronics/soft_switching.py", ["--current", "-1"])
        self.assertEqual(result["energy_condition"]["satisfied"], True)

    def test_transition_frames_show_what_the_lab_computes(self):
        rows = []
        for row in lab.analyse()["against_current"]:
            wanted = [f"{v(row['voltage_left']):.0f} V", f"{1e9 * v(row['time']):.0f} ns", f"{1e6 * v(row['energy_lost_if_turned_on_at_the_peak']):.2f} {MU}J"]
            rows.append({"readouts": {"en": wanted, "zh-CN": wanted}, "drawn": wanted})
        self.frames_show("z1-transition", [f"{c:.0f} A" for c in lab.CURRENTS], rows)


if __name__ == "__main__":
    unittest.main()
