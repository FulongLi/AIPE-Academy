"""The lesson "Weak grids and the short-circuit ratio" (Power Systems, lesson 16): every number taught is computed by
its lab from the running design, the statements the lesson makes about those numbers hold, the model of the PLL behind
a grid inductance is checked against a simulation of its equations, every frame of the interactive figure shows what
the lab computes for its step, and the lab keeps its contract."""
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f, v

import network_design as nd  # noqa: E402
import ps_pll  # noqa: E402
import ps_ride_through  # noqa: E402
import ps_voltage_stability  # noqa: E402
import ps_weak_grid as lab  # noqa: E402
import ps16_weak_grid as figures  # noqa: E402

SCRIPT = "labs/power-systems/ps_weak_grid.py"
OHM = "\u03a9"


def weak(result: dict, ratio: float = 1.5) -> dict:
    return next(row for row in result["weak"] if v(row["short_circuit_ratio"]) == ratio)


def kw(quantity: dict) -> str:
    return f(v(quantity) / 1e3, 2, "kW")


def readouts(row: dict) -> list[str]:
    point = row["at_reference"]
    return [f"{v(row['reactance']):.3f} pu, {v(row['reactance_ohm']):.2f} {OHM}",
            f"{v(row['power_limit']):.2f} pu, {kw(row['power_limit_w'])}",
            f"{v(point['voltage']):.3f} pu, {kw(point['power_w'])}"]


class WeakGrid(course.LessonChecks, unittest.TestCase):
    SLUG = "weak-grids-and-short-circuit-ratio"
    FOLDER = "curriculum/power-systems/modern-grids"
    MODULE = "ps.grid-converters"
    FIGURES = figures
    INTERACTIVE = ("ps16-voltage",)
    # The design: the 400 V network, the converter's 10 kW (0.9 pu of its rating as active current), the weak
    # connection's ratios from 20 down to 1.5, and the PLL's natural frequency of 20 Hz with a damping ratio of 0.707.
    # The converter's assumed current limit of 1.2 pu is the design's too.
    GIVEN = ["400", "10", "0.9", "20", "1.5", "0.707", "1.2"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()
        cls.fast = lab.analyse(bandwidth=60.0)
        cls.small = lab.analyse(power=5000.0)

    def quoted(self) -> list[str]:
        r = self.r
        w, two, three = weak(r), weak(r, 2.0), weak(r, 3.0)
        hold, point, pll = w["holding_nominal_voltage"], w["at_reference"], w["pll"]
        return [
            f(v(r["converter"]["rating"]) / 1e3, 2, "kVA"), f(v(r["converter"]["base_impedance"]), 1, OHM), f(v(r["bus_4"]["fault_level"]) / 1e6, 3, "MVA"),
            f(v(r["bus_4"]["short_circuit_ratio"]), 0), f(v(w["voltage_at_limit"]), 3, "pu"),
            f(v(w["reactance"]), 3, "pu"), f(v(w["reactance_ohm"]), 1, OHM),
            f(v(three["power_limit"]), 1, "pu"), f(v(two["power_limit"]), 1, "pu"), f(v(w["power_limit"]), 2, "pu"), kw(w["power_limit_w"]),
            f(v(point["voltage"]), 3, "pu"), kw(point["power_w"]),
            f(v(hold["reactive_power"]), 1, "pu"), f(v(hold["power_limit"]), 2, "pu"), f(v(hold["current"]), 3, "pu"),
            f(v(r["converter"]["reactive_room"]) / 1e3, 2, "kvar"), f(v(r["converter"]["reactive_room_own_base"]), 3, "pu"),
            f(v(w["with_reactive_power"]["power_limit"]), 2, "pu"),
            f(v(hold["current_at_limit"]), 2, "pu"), f(v(w["with_reactive_power"]["current_at_limit"]), 2, "pu"),
            f(v(w["with_reactive_power"]["at_reference_power"]["voltage"]), 2, "pu"),
            f(v(r["pll"]["nominal_voltage_peak"]), 1, "V"), f(v(pll["leading_coefficient_first_above"]), 1),
            f(v(r["pll"]["nominal_frequency"]), 1, "rad/s"), f(v(r["pll"]["kp"]), 1, "rad/s"),
            f(v(w["reactance"]) * v(point["current"]), 1), f(v(pll["gain_left"]), 3), f(v(pll["feedback"]), 3), f(v(pll["margin"]), 3), f(v(pll["loses_stability_at"]), 1, "Hz"),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual(nd.WEAK_GRID_RATIOS, (20.0, 10.0, 5.0, 3.0, 2.0, 1.5))
        self.assertEqual(lab.RATIOS, (1.5, 2.0, 3.0, 5.0, 10.0, 20.0))
        self.assertEqual((nd.PLL_BANDWIDTH, nd.PLL_DAMPING, nd.CONVERTER_POWER, nd.INVERTER.v_ll_rms, nd.FREQUENCY), (20.0, 0.707, 10e3, 400.0, 50.0))
        self.assertEqual((f(nd.converter_rating() / 1e3, 2), f(nd.converter_base_impedance(), 1)), ("11.11", "14.4"))
        self.assertAlmostEqual(v(self.r["converter"]["active_current"]), 0.9, places=12)
        self.assertIn(figures.DEFAULT, lab.RATIOS)
        self.assertTrue(self.r["inputs"]["bandwidth_is_design"] and self.r["inputs"]["power_is_design"])
        self.assertFalse(self.fast["inputs"]["bandwidth_is_design"])
        source = (course.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|tuple\(sorted\(nd\.|list|\[)", source, flags=re.M), "a lab restates no parameter of the network")
        self.assertNotRegex(source, r"(?<![\w.])(?:11\.11|14\.4|177\.7|0\.707|314)")
        # What is assumed is called assumed, and the model of the PLL says what it leaves out.
        self.assertIn("All parameters are representative and assumed", self.text())
        self.assertIn("所有参数都是有代表性的假设值", self.text(language="zh-CN"))
        self.assertIn("The model has no filter, delay or current loop", self.text())
        self.assertIn("模型里没有滤波、延时和电流环", self.text(language="zh-CN"))
        # The stated boundary is called a result of that model, where it stands: lesson, worked example, answer, figure, lab.
        self.assertEqual(self.text().count("the real boundary lies lower"), 3)
        self.assertEqual(self.text(language="zh-CN").count("实际的边界更低"), 3)
        self.assertIn("a real boundary lies lower", self.r["pll"]["limit_is"])
        # The name of the lab's argument, and no "margin" for a coefficient that is neither a gain nor a phase margin.
        self.assertIn("The design calls this natural frequency the bandwidth, and so does the lab's `--bandwidth`", self.text())
        self.assertIn("设计把这个自然频率称为带宽，实验的 `--bandwidth` 也是它", self.text(language="zh-CN"))
        self.assertNotIn("margin", self.text().split("## Where AIPE uses this")[0].replace("ps16-margin", ""))
        self.assertNotIn("裕度", self.text(language="zh-CN"))
        self.assertIn("divided by the nominal peak phase voltage $$V$$, 326.6 V", self.text())
        self.assertIn("除以额定相电压峰值 $$V$$（326.6 V）", self.text(language="zh-CN"))
        self.assertTrue(any("without filter or delay" in line for line in self.r["assumptions"]))

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        r = self.r
        # "Bus 4 of the course network has a short-circuit ratio of 123 for the one converter."
        self.assertEqual(f(v(r["bus_4"]["short_circuit_ratio"]), 0), "123")
        self.assertEqual(v(r["bus_4"]["short_circuit_ratio"]), nd.short_circuit_ratio())
        self.assertAlmostEqual(v(r["bus_4"]["impedance_magnitude"]), 1.0 / nd.short_circuit_ratio(), places=12)
        # "On the weak connection of the design the limit of power at unity power factor is half the ratio: 1.5, 1.0
        # and 0.75 times the rating at ratios of 3, 2 and 1.5."
        self.assertEqual([v(weak(r, ratio)["power_limit"]) for ratio in (3.0, 2.0, 1.5)], [1.5, 1.0, 0.75])
        for row in r["weak"]:
            self.assertAlmostEqual(v(row["power_limit"]), v(row["short_circuit_ratio"]) / 2.0, places=12)
            self.assertAlmostEqual(v(row["reactance"]), 1.0 / v(row["short_circuit_ratio"]), places=12)
            self.assertAlmostEqual(v(row["reactance_ohm"]), nd.weak_grid_reactance(v(row["short_circuit_ratio"])), places=12)
            # The nose of the voltage lesson for a pure reactance at unity power factor.
            nose = ps_voltage_stability.nose(complex(0.0, v(row["reactance"])), 0.0)
            self.assertAlmostEqual(nose["p"], v(row["power_limit"]), places=12)
            self.assertAlmostEqual(nose["v"], v(row["voltage_at_limit"]), places=7)
            self.assertAlmostEqual(v(row["voltage_at_limit"]), 1.0 / math.sqrt(2.0), places=7)
        # At a ratio of 1.5 the converter cannot deliver its rating at unity power factor; at 2 the limit is the rating.
        self.assertEqual([row["delivers_the_rating"] for row in r["weak"]], [False, True, True, True, True, True])
        self.assertTrue(all(r["checks"].values()))

    # ---- the statements the lesson makes
    def test_statements_of_the_lesson(self):
        r = self.r
        w = weak(r)
        x = v(w["reactance"])
        # E^2 = v^2 + (x p / v)^2, on both branches and at the limit.
        for row in r["weak"]:
            xr = v(row["reactance"])
            for share in (0.2, 0.6, 0.95, 1.0):
                p = share * v(row["power_limit"])
                for voltage in lab.voltages(xr, p):
                    self.assertAlmostEqual(voltage ** 2 + (xr * p / voltage) ** 2, 1.0, places=9)
            self.assertEqual(lab.voltages(xr, 1.001 * v(row["power_limit"])), ())
            # "The voltage falls from the start", at first in the second order of the power: about x^2 p^2 / 2.
            upper = [lab.voltages(xr, k / 50.0 * v(row["power_limit"]))[0] for k in range(51)]
            self.assertEqual(upper, sorted(upper, reverse=True))
            small = 0.05 * v(row["power_limit"])
            self.assertAlmostEqual(1.0 - lab.voltages(xr, small)[0], (xr * small) ** 2 / 2.0, delta=1e-5)
            # The current source: sin(delta_0) = x i_d, v = cos(delta_0), p = v i_d; the point lies on the curve.
            point = row["at_reference"]
            self.assertAlmostEqual(math.sin(math.radians(v(point["angle"]))), xr * 0.9, places=12)
            self.assertAlmostEqual(v(point["voltage"]), math.cos(math.radians(v(point["angle"]))), places=12)
            self.assertAlmostEqual(v(point["power"]), 0.9 * v(point["voltage"]), places=12)
            self.assertAlmostEqual(lab.voltages(xr, v(point["power"]))[0], v(point["voltage"]), places=9)
            self.assertTrue(point["on_upper_branch"])
        # The reader's numbers: 400 V squared over 11.11 kVA; 1.362 MVA over 11.11 kVA; 0.667 pu of 14.4 Ohm.
        self.assertEqual((f(400.0 ** 2 / 11.11e3, 1), f(1362.0 / 11.11, 0), f(0.667 * 14.4, 1)), ("14.4", "123", "9.6"))
        self.assertEqual((f(0.75 * 11.11, 2), f(0.9 * 0.8 * 11.11, 2), f(0.667 * 0.9, 1)), ("8.33", "8.00", "0.6"))
        self.assertEqual((f(math.hypot(0.9, 0.3), 3), f(4.84 / 11.11, 3)), ("0.949", "0.436"))
        # With reactive power: E^2 = (v - x q / v)^2 + (x p / v)^2 and the limit under the root.
        hold = w["holding_nominal_voltage"]
        for q, limit in ((v(hold["reactive_power"]), v(hold["power_limit"])), (v(w["with_reactive_power"]["reactive_power"]), v(w["with_reactive_power"]["power_limit"]))):
            self.assertAlmostEqual(limit, math.sqrt(1.0 / (4.0 * x * x) + q / x), places=12)
            for voltage in lab.voltages(x, 0.8 * limit, q):
                self.assertAlmostEqual((voltage - x * q / voltage) ** 2 + (x * 0.8 * limit / voltage) ** 2, 1.0, places=9)
            self.assertEqual(lab.voltages(x, 1.001 * limit, q), ())
            self.assertAlmostEqual(lab.voltages(x, 0.5, q)[0], ps_ride_through.behind_impedance(complex(0.0, x), 0.5, q), places=12)
        self.assertEqual((f(math.sqrt(0.5625 + 1.5 * 0.3), 2), f(math.sqrt(0.5625 + 1.5 * 0.436), 2)), ("1.01", "1.10"))
        # "Supplying reactive power lifts the voltage and moves the limit out; absorbing it does the opposite."
        self.assertGreater(lab.voltages(x, 0.5, 0.2)[0], lab.voltages(x, 0.5)[0])
        self.assertLess(lab.voltages(x, 0.5, -0.1)[0], lab.voltages(x, 0.5)[0])
        self.assertGreater(lab.power_limit(x, 0.2), lab.power_limit(x))
        self.assertLess(lab.power_limit(x, -0.1), lab.power_limit(x))
        # 0.3 pu is the reactive power for which v = 1 at 0.9 pu, and the current is then inside the rating.
        self.assertAlmostEqual(v(hold["reactive_power"]), 0.3, places=12)
        self.assertAlmostEqual(lab.voltages(x, 0.9, 0.3)[0], 1.0, places=12)
        self.assertTrue(hold["within_rated_current"])
        # The limits with reactive power are limits of the network equation, not powers this converter can give: the
        # current there is above its rated current and above its assumed limit, and the voltage is outside the band.
        room = w["with_reactive_power"]
        self.assertEqual((f(v(hold["current_at_limit"]), 2), f(v(room["current_at_limit"]), 2)), ("1.25", "1.33"))
        self.assertEqual(nd.CONVERTER_CURRENT_LIMIT, 1.2)
        for part in (hold, room):
            self.assertGreater(v(part["current_at_limit"]), nd.CONVERTER_CURRENT_LIMIT)
            self.assertEqual(part["limit_is"], {"within_current_limit": False, "within_rated_current": False, "within_voltage_band": False})
            xq, limit = x * v(part["reactive_power"]), v(part["power_limit"])
            self.assertAlmostEqual(v(part["voltage_at_limit"]), math.sqrt((1.0 + 2.0 * xq) / 2.0), places=12)
            self.assertAlmostEqual(v(part["current_at_limit"]), math.hypot(limit, v(part["reactive_power"])) / v(part["voltage_at_limit"]), places=12)
            self.assertAlmostEqual(lab.voltages(x, limit * (1.0 - 1e-12), v(part["reactive_power"]))[0], v(part["voltage_at_limit"]), places=5)
        # With all 4.84 kvar at the design's 10 kW the voltage is 1.10 pu: inside the current, outside the assumed band.
        full = room["at_reference_power"]
        self.assertEqual((f(v(full["voltage"]), 2), v(full["power"])), ("1.10", 0.9))
        self.assertAlmostEqual(v(full["voltage"]), lab.voltages(x, 0.9, v(room["reactive_power"]))[0], places=12)
        self.assertEqual(full["is"], {"within_current_limit": True, "within_rated_current": True, "within_voltage_band": False})
        self.assertGreater(v(full["voltage"]), 1.0 + nd.VOLTAGE_BAND)
        for phrase, language in (("limits of the network equation, not powers this converter can give", "en"), ("outside the design's assumed voltage band", "en"),
                                 ("网络方程的极限，不是这台变换器能送出的功率", "zh-CN"), ("超出本设计假设的电压允许范围", "zh-CN")):
            self.assertIn(phrase, self.text(language=language))
        # Without reactive power the design's 10 kW is beyond the limit at a ratio of 1.5.
        self.assertEqual(lab.voltages(x, 0.9), ())
        # All the rating leaves beside 10 kW: the 4.84 kvar of the two lessons before.
        self.assertAlmostEqual(v(r["converter"]["reactive_room"]), ps_ride_through.reactive_available(), places=6)

    def test_the_loop_of_the_pll(self):
        r = self.r
        omega_0 = 2.0 * math.pi * 50.0
        _, kp, ki = ps_pll.gains(20.0, 0.707)
        self.assertEqual((f(omega_0, 1), f(kp, 1)), ("314.2", "177.7"))
        self.assertAlmostEqual(v(r["pll"]["kp"]), kp, places=9)
        for row in r["weak"]:
            x, pll = v(row["reactance"]), row["pll"]
            model = lab.loop(x, 0.9, 20.0, 0.707)
            # In volts and amperes: K_p L i_d / V, with the peak values of the PLL lesson, is K_p x i_d / omega_0.
            in_si = kp * v(row["inductance"]) * v(r["pll"]["active_current_peak"]) / v(r["pll"]["nominal_voltage_peak"])
            self.assertAlmostEqual(v(pll["feedback"]), in_si, places=12)
            self.assertAlmostEqual(v(pll["feedback"]), kp * x * 0.9 / omega_0, places=12)
            self.assertAlmostEqual(v(pll["margin"]), 1.0 - v(pll["feedback"]), places=12)
            self.assertAlmostEqual(v(pll["gain_left"]), math.sqrt(1.0 - (0.9 * x) ** 2), places=12)
            # The polynomial of the lesson, and its roots.
            c, a = v(pll["gain_left"]), x * 0.9 / omega_0
            wanted = (1.0 - kp * a, kp * c - ki * a, ki * c)
            for got, want in zip(model["coefficients"], wanted):
                self.assertAlmostEqual(got, want, places=9)
            for root in model["roots"]:
                self.assertLess(abs(wanted[0] * root * root + wanted[1] * root + wanted[2]), 1e-6 * wanted[2])
                self.assertLess(root.real, 0.0)
            # "The design's PLL of 20 Hz stays stable at every ratio"; the simulated equations agree with the polynomial.
            self.assertTrue(pll["stable"])
            self.assertLess(v(pll["jump"]["largest_departure_from_closed_form"]), 1e-6)
            self.assertLess(v(pll["jump"]["final_error_with_sine"]), 1e-3)
            # "The leading coefficient reaches zero first only while cos(delta_0) exceeds 1 / (4 zeta^2), 0.5 here, as
            # at every ratio of the design", at f_0 / (2 zeta x i_d).
            self.assertLess(v(pll["limit_by_feedback"]), v(pll["limit_by_damping"]))
            self.assertTrue(pll["leading_coefficient_is_first"])
            self.assertEqual(f(v(pll["leading_coefficient_first_above"]), 1), "0.5")
            self.assertGreater(v(pll["gain_left"]), v(pll["leading_coefficient_first_above"]))
            self.assertAlmostEqual(v(pll["loses_stability_at"]), 50.0 / (2.0 * 0.707 * x * 0.9), places=9)
            edge = v(pll["loses_stability_at"])
            self.assertTrue(lab.loop(x, 0.9, 0.99 * edge, 0.707)["stable"])
            beyond = lab.loop(x, 0.9, 1.01 * edge, 0.707)
            self.assertFalse(beyond["stable"])
            self.assertTrue(any(root.real > 0.0 for root in beyond["roots"]))
        # The weaker the connection, the less is left of the gain and of the first coefficient, and the lower the damping.
        for key in ("gain_left", "margin", "damping", "loses_stability_at"):
            values = [v(row["pll"][key]) for row in r["weak"]]
            self.assertEqual(values, sorted(values), key)
        self.assertTrue(r["pll"]["stable_at_every_ratio"])
        # The numbers of the worked example as a reader computes them.
        self.assertEqual((f(177.7 * 0.6 / 314.2, 3), f(1.0 - 0.339, 3), f(50.0 / (2.0 * 0.707 * 0.6), 1)), ("0.339", "0.661", "58.9"))
        self.assertEqual(f(math.sqrt(1.0 - 0.6 ** 2), 3), "0.800")
        # Where the cosine is below 1 / (4 zeta^2) the middle coefficient is the first to reach zero: the condition is needed.
        low = lab.loop(1.0, 0.95, 20.0, 0.707)
        self.assertLess(low["gain_left"], 1.0 / (4.0 * 0.707 ** 2))
        self.assertLess(low["limit_by_damping"], low["limit_by_feedback"])
        # "Its closed loop's own frequency runs away before that point": the natural frequency of the modelled closed
        # loop grows without bound as the leading coefficient goes to zero.
        edge = v(weak(r)["pll"]["loses_stability_at"])
        own = [lab.loop(v(weak(r)["reactance"]), 0.9, share * edge, 0.707)["natural_frequency"] for share in (0.5, 0.9, 0.99, 0.999)]
        self.assertEqual(own, sorted(own))
        self.assertGreater(own[-1], 20.0 * edge)
        # A grid that is strong against the converter gives back the loop of the PLL lesson.
        strong = lab.loop(1e-9, 0.9, 20.0, 0.707)
        self.assertAlmostEqual(strong["damping"], 0.707, places=6)
        self.assertAlmostEqual(strong["natural_frequency"], 20.0, places=6)
        # With x i_d at the source voltage there is nothing to lock to.
        self.assertIsNone(lab.loop(1.0 / 0.9, 0.9, 20.0, 0.707))
        self.assertIsNone(lab.current_source(1.2, 0.9))
        # A simulated loop beyond the limit runs away; below it, it settles.
        gone = lab.simulate(v(weak(r)["reactance"]), 0.9, 70.0, 0.707, math.radians(1.0), window=0.01)
        self.assertGreater(abs(gone[-1][1]), 1.0)
        kept = lab.simulate(v(weak(r)["reactance"]), 0.9, 50.0, 0.707, math.radians(1.0))
        self.assertAlmostEqual(kept[-1][1], math.radians(1.0), places=6)

    def test_try_it_and_answers(self):
        r, fast, small = self.r, self.fast, self.small
        # The second command: a PLL of 60 Hz is unstable at a ratio of 1.5 only.
        self.assertEqual([row["pll"]["stable"] for row in fast["weak"]], [False, True, True, True, True, True])
        self.assertFalse(fast["pll"]["stable_at_every_ratio"])
        self.assertNotIn("jump", weak(fast)["pll"])
        # Prediction: with half the current a ratio of 1.5 has the first coefficient that a ratio of 3 had.
        self.assertAlmostEqual(v(weak(small)["pll"]["margin"]), v(weak(r, 3.0)["pll"]["margin"]), places=12)
        self.assertAlmostEqual(v(small["converter"]["active_current"]), 0.45, places=12)
        # Answers.
        two, three = weak(r, 2.0), weak(r, 3.0)
        rated, hold = two["at_rated_current"], three["holding_nominal_voltage"]
        answers = [f(lab.reactance(4.0), 2, "pu"), f(lab.power_limit(lab.reactance(4.0)), 0, "pu"), f(2.0 * lab.power_limit(lab.reactance(4.0)), 0, "MW"),
                   f(v(rated["voltage"]), 3, "pu"), kw(rated["power_w"]),
                   f(v(hold["reactive_power"]), 4, "pu"), f(v(hold["reactive_power_var"]) / 1e3, 2, "kvar"),
                   f(v(two["pll"]["feedback"]), 3), f(v(two["pll"]["margin"]), 3), f(v(two["pll"]["loses_stability_at"]), 1, "Hz")]
        self.assertEqual(answers, ["0.25 pu", "2 pu", "4 MW", "0.866 pu", "9.62 kW", "0.1382 pu", "1.54 kvar", "0.255", "0.745", "78.6 Hz"])
        for language in ("en", "zh-CN"):
            for string in answers + ["11.11 kVA", "$$x$$ = 1/3 pu", "177.7 × 0.5 × 0.9 / 314.2", "50 / (2 × 0.707 × 0.45)"]:
                self.assertIn(string, self.text(language=language))
        # The answers as a reader computes them from the printed numbers.
        self.assertEqual((f(8.0 / 2.0, 0), f(1.0 / 4.0, 2), f(4.0 / 2.0 * 2.0, 0)), ("4", "0.25", "4"))
        self.assertEqual((f(math.sqrt(1.0 - 0.5 ** 2), 3), f(0.866 * 11.11, 2)), ("0.866", "9.62"))
        self.assertAlmostEqual(v(rated["power"]), v(rated["voltage"]), places=12)
        reactive = (1.0 - math.sqrt(1.0 - 0.3 ** 2)) * 3.0
        self.assertEqual((f(reactive, 4), f(0.1382 * 11.11, 2)), ("0.1382", "1.54"))
        self.assertEqual((f(177.7 * 0.5 * 0.9 / 314.2, 3), f(1.0 - 0.255, 3), f(50.0 / (2.0 * 0.707 * 0.45), 1)), ("0.255", "0.745", "78.6"))
        # The remedies, as the lesson names them: a smaller K_p weakens the feedback; a higher voltage needs less current.
        self.assertLess(v(weak(lab.analyse(bandwidth=10.0))["pll"]["feedback"]), v(weak(r)["pll"]["feedback"]))
        self.assertLess(0.72 / 1.0, 0.72 / v(weak(r)["at_reference"]["voltage"]))
        for phrase in ("A slower PLL", "Voltage support", "Grid-forming control"):
            self.assertIn(phrase, self.text())
        for phrase in ("较慢的锁相环", "电压支撑", "构网型控制"):
            self.assertIn(phrase, self.text(language="zh-CN"))

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["weak"]
        values = [f"{ratio:g}" for ratio in lab.RATIOS]
        wanted = []
        for row in rows:
            shown = readouts(row)
            wanted.append({"readouts": {"en": shown, "zh-CN": shown}, "drawn": shown})
        self.frames_show("ps16-voltage", values, wanted)
        data = self.manifest("ps16-voltage")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(len(data["steps"]), 6)
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.RATIOS))
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "1.5")
        shown = [readouts(row) for row in rows]
        self.assertTrue(all(all(a != b for a, b in zip(one, other)) for one, other in zip(shown, shown[1:])))
        for step in data["steps"]:
            for readout in step["readouts"]:
                self.assertLessEqual(len(readout["value"]["en"]), 24)
        # A frame says whether its limit lies inside the plot or beyond its edge, and the lesson's step is the worked example's.
        for step, row in zip(data["steps"], rows):
            beyond = v(row["power_limit"]) > figures.POWER_AXIS
            for file, content in self.frame_texts("ps16-voltage", step).items():
                if ".zh-CN" in file:
                    self.assertIn("在图外" if beyond else "见圆环", content, file)
                else:
                    self.assertIn("beyond the plot" if beyond else "at the ring", content, file)
        self.assertEqual(readouts(weak(self.r)), [f"0.667 pu, 9.60 {OHM}", "0.75 pu, 8.33 kW", "0.800 pu, 8.00 kW"])
        self.assertEqual([v(row["power_limit"]) > figures.POWER_AXIS for row in rows], [False, False, False, False, True, True])

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"]).replace("&#8203;", "")
        for name in ("ps16-connection.svg", "ps16-connection.zh-CN.narrow.svg"):
            for string in ("1 pu", f"0.667 pu, 9.6 {OHM}", "0.800 pu", "0.9 pu", "14.4 A", "8.00 kW", "11.11 kVA"):
                self.assertIn(string, strip(name), name)
        for name in ("ps16-reactive.svg", "ps16-reactive.zh-CN.narrow.svg"):
            for string in ("3.33 kvar", "4.84 kvar", "0.75", "1.01", "1.10", "0.3 pu", "0.949 pu", "10 kW", "1.25", "1.33 pu", "1.2 pu"):
                self.assertIn(string, strip(name), name)
        for name in ("ps16-loop.svg", "ps16-loop.zh-CN.narrow.svg"):
            for string in ("0.800", "0.339", "177.7 rad/s", "326.6 V"):
                self.assertIn(string, strip(name), name)
        for name in ("ps16-margin.svg", "ps16-margin.zh-CN.narrow.svg"):
            for string in ("0.661", "0.745", "0.830", "58.9 Hz", "20 Hz"):
                self.assertIn(string, strip(name), name)
            # Even ticks on the frequency axis, and no "margin" in the figure.
            ticks = re.findall(r'<text x="[\d.]+" y="([\d.]+)" class="s secf num" text-anchor="(?:middle|end)">(\d+)</text>', outputs[f"{figures.OUT}/{name}"])
            self.assertEqual([label for _, label in ticks][-7:], ["0", "20", "40", "60", "80", "100", "120"], name)
            self.assertEqual(len({y for y, _ in ticks[-7:]}), 1, name)
            self.assertNotRegex(strip(name), "margin|裕度", name)
        for name, phrase in (("ps16-margin.svg", "the real boundary lies lower"), ("ps16-margin.zh-CN.svg", "实际的边界更低")):
            self.assertIn(phrase.replace(" ", ""), re.sub(r"\s", "", strip(name)), name)
        self.assertEqual([f(v(weak(self.r, ratio)["pll"]["margin"]), 3) for ratio in (1.5, 2.0, 3.0)], ["0.661", "0.745", "0.830"])
        self.assertEqual(f(v(weak(self.r)["holding_nominal_voltage"]["reactive_power_var"]) / 1e3, 2), "3.33")
        # The title of the margin figure holds: at the design's natural frequency every ratio keeps a positive first coefficient.
        self.assertTrue(all(v(row["pll"]["margin"]) > 0.6 for row in self.r["weak"]))
        # Every figure says that its data are assumed or that it is a calculation, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)

    def test_the_lesson_links_what_it_builds_on(self):
        en, zh = self.text(), self.text(language="zh-CN")
        for target in ("../network-analysis/symmetrical-fault-currents", "../dynamics-and-stability/voltage-stability-and-the-pv-curve",
                       "grid-following-converter-and-pll", "grid-forming-converters"):
            self.assertIn(f"]({target}.md)", en)
            self.assertIn(f"]({target}.zh-CN.md)", zh)
            self.assertTrue((course.ROOT / self.FOLDER / f"{target}.md").resolve().is_file(), target)
        self.assertTrue(en.rstrip().endswith("Previous: [Grid codes, reactive support and fault ride-through](grid-codes-and-fault-ride-through.md). "
                                             "Next: [Grid-forming converters: droop and virtual inertia](grid-forming-converters.md)."))
        self.assertTrue(zh.rstrip().endswith("上一课：[并网导则、无功支撑与故障穿越](grid-codes-and-fault-ride-through.zh-CN.md)。"
                                             "下一课：[构网型变换器：下垂与虚拟惯量](grid-forming-converters.zh-CN.md)。"))
        self.assertIn("no external source is reproduced or needed to follow it.", en)
        self.assertIn("没有转载任何外部资料，学习本课也不需要外部资料。", zh)
        # The terms of the course plan.
        for term in ("短路比", "短路容量", "锁相环", "跟网型", "构网型", "并网点"):
            self.assertIn(term, zh)


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, SCRIPT, ["--bandwidth", "0"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "analytical-example")
        self.assertEqual([v(row["short_circuit_ratio"]) for row in result["weak"]], list(lab.RATIOS))
        for bad in (["--power", "0"], ["--power", "nan"], ["--power", "2e4"], ["--reactive", "9000"], ["--bandwidth", "inf"], ["--bandwidth", "1000"],
                    ["--damping", "0.1"], ["--jump-deg", "90"]):
            failed = course.run_cli(SCRIPT, *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)

    def test_the_variations_hold_together(self):
        base = lab.analyse()
        # Less active current: more voltage is left, and more of the loop of the PLL.
        less = lab.analyse(power=5000.0)
        for a, b in zip(less["weak"], base["weak"]):
            self.assertGreater(v(a["at_reference"]["voltage"]), v(b["at_reference"]["voltage"]))
            self.assertGreater(v(a["pll"]["margin"]), v(b["pll"]["margin"]))
            self.assertEqual(v(a["power_limit"]), v(b["power_limit"]))
        # A faster PLL: the feedback through the inductance grows in proportion to its natural frequency.
        faster = lab.analyse(bandwidth=40.0)
        for a, b in zip(faster["weak"], base["weak"]):
            self.assertAlmostEqual(v(a["pll"]["feedback"]), 2.0 * v(b["pll"]["feedback"]), places=12)
            self.assertEqual(v(a["pll"]["loses_stability_at"]), v(b["pll"]["loses_stability_at"]))
        # Less reactive power for the second curve: a lower limit.
        none = lab.analyse(reactive=0.0)
        for a, b in zip(none["weak"], base["weak"]):
            self.assertAlmostEqual(v(a["with_reactive_power"]["power_limit"]), v(a["power_limit"]), places=12)
            self.assertLess(v(a["with_reactive_power"]["power_limit"]), v(b["with_reactive_power"]["power_limit"]))
        # A natural frequency at which the feedback is exactly one has no solution in the model, and the lab says so.
        edge = v(base["weak"][1]["pll"]["loses_stability_at"])
        with self.assertRaises(ValueError):
            lab.analyse(bandwidth=edge)


if __name__ == "__main__":
    unittest.main()
