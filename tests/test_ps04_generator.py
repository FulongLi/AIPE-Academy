"""The lesson "The synchronous generator in the network: a voltage behind a reactance" (Power Systems, lesson 4): every
number taught is computed by its lab from the running design, the statements the lesson makes about those numbers
hold, every frame of the interactive figure shows what the lab computes for its step, and the lab keeps its contract."""
import cmath
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import MINUS, f, v

import network_design as nd  # noqa: E402
import ps_generator as lab  # noqa: E402
import ps04_generator as figures  # noqa: E402

DEGREE = "\u00b0"


def deg(value: float, digits: int = 1) -> str:
    return f(value, digits) + DEGREE


class GeneratorInTheNetwork(course.LessonChecks, unittest.TestCase):
    SLUG = "synchronous-generator-in-the-network"
    FOLDER = "curriculum/power-systems/machines-and-transformers"
    MODULE = "ps.machines"
    FIGURES = figures
    INTERACTIVE = ("ps04-phasor",)
    # The design: 60 kVA at 400 V, 48 kW at a power factor of 0.8; x_d 1.8, x_d' 0.25, x_d'' 0.15 pu; H = 1.0 s; and the
    # right angle of the largest power.
    GIVEN = ["60", "400", "48", "0.8", "1.8", "0.25", "0.15", "1.0", "90"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()
        cls.point = cls.r["point"]
        cls.low = cls.r["against_excitation"][0]

    def quoted(self) -> list[str]:
        p, low, lim = self.point, self.low, self.r["limits"]
        emf = complex(p["emf_phasor"]["re"], p["emf_phasor"]["im"])
        return [
            f(v(p["emf"]), 2, "pu"), deg(v(p["power_angle"])), f(v(low["emf"]), 2, "pu"), deg(v(low["power_angle"])),
            f(abs(v(low["reactive_power"])) / 1e3, 1, "kvar"), f(v(p["reactive_power"]) / 1e3, 1, "kvar"),
            f(v(p["largest_power_watts"]) / 1e3, 1, "kW"), f(v(low["largest_power_watts"]) / 1e3, 1, "kW"),
            f(abs(v(lim["steady_state_stability"]["reactive_power"])) / 1e3, 1, "kvar"),
            f(v(p["q"]), 1, "pu"), f(v(p["current_amps"]), 1, "A"), deg(abs(p["current"]["deg"])),
            f"{emf.real:.2f} + j{emf.imag:.2f} pu", f(v(p["emf_volts"]), 0, "V"), f(v(p["largest_power"]), 3, "pu"),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.G_RATING, nd.V_BASE_LV, nd.G_POWER_FACTOR, nd.G_XD, nd.G_XD_TRANSIENT, nd.G_XD_SUBTRANSIENT, nd.G_INERTIA_CONSTANT],
                         [60e3, 400.0, 0.8, 1.8, 0.25, 0.15, 1.0])
        self.assertEqual(lab.RATED_POWER, 48e3)
        self.assertEqual(v(self.r["inertia"]["kinetic_energy"]), 60e3)
        source = (course.ROOT / "labs/power-systems/ps_generator.py").read_text(encoding="utf-8")
        constants = re.findall(r"^([A-Z_]+) = ", source, flags=re.M)
        self.assertEqual(constants, ["MODEL", "EMF_BELOW_RATED", "ASSUMED", "LIMITATIONS", "RATED_POWER", "VOLTAGE"])
        self.assertIn("RATED_POWER = nd.G_RATING * nd.G_POWER_FACTOR", source)

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        self.assertEqual((f(v(self.point["emf"]), 2, "pu"), deg(v(self.point["power_angle"])), f(v(self.point["power"]) / 1e3, 0, "kW")),
                         ("2.53 pu", "34.7" + DEGREE, "48 kW"))
        steps = lab.emf_steps()
        self.assertEqual(len(steps), 8)
        self.assertEqual(steps[-1], lab.rated_emf())
        self.assertEqual(sorted(steps), list(steps))

    # ---- the statements the lesson makes
    def test_statements_of_the_lesson(self):
        p, low, lim = self.point, self.low, self.r["limits"]
        # E = V + j x_d I by hand, at 0.8 + j0.6 pu.
        emf = 1.0 + 1j * 1.8 * complex(0.8, -0.6)
        self.assertAlmostEqual(abs(emf), v(p["emf"]), places=12)
        self.assertAlmostEqual(math.degrees(cmath.phase(emf)), v(p["power_angle"]), places=9)
        self.assertAlmostEqual(v(p["current_amps"]), 60e3 / (math.sqrt(3.0) * 400.0), places=9)
        self.assertAlmostEqual(v(p["emf_volts"]), abs(emf) * 400.0, places=9)
        # The power-angle relation, and step 6 of the example.
        self.assertAlmostEqual(v(p["largest_power"]) * math.sin(math.radians(v(p["power_angle"]))), 0.8, places=12)
        self.assertAlmostEqual(v(p["largest_power"]), abs(emf) / 1.8, places=12)
        self.assertAlmostEqual((abs(emf) * math.cos(cmath.phase(emf)) - 1.0) / 1.8, 0.6, places=12)
        # "The tip of E slides along a horizontal line": the same height at every excitation, and the angle grows as the EMF falls.
        rows = self.r["against_excitation"]
        for row in rows:
            self.assertAlmostEqual(row["emf_phasor"]["im"], 1.8 * 0.8, places=12)
            self.assertAlmostEqual(v(row["power"]), 48e3, places=6)
            self.assertLess(v(row["power_angle"]), 90.0)
            self.assertTrue(row["within_stator_limit"] and row["within_field_limit"])
        angles = [v(row["power_angle"]) for row in rows]
        self.assertEqual(angles, sorted(angles, reverse=True))
        # "absorbs 19.3 kvar where it supplied 36.0 kvar": the sweep goes from absorbing to supplying.
        self.assertLess(v(low["q"]), 0.0)
        self.assertGreater(v(p["q"]), 0.0)
        self.assertEqual([row["state"] for row in rows].count("absorbs reactive power"), 3)
        # "barely above the 48 kW"
        self.assertLess(v(low["largest_power_watts"]) / 48e3, 1.05)
        # The four limits; the rated point is where three meet, and stability lies at Q = -V^2 / x_d.
        self.assertAlmostEqual(v(lim["steady_state_stability"]["q"]), -1.0 / 1.8, places=12)
        self.assertAlmostEqual(v(lim["field_current"]["radius"]), v(p["largest_power"]), places=12)
        for name in ("rated_point_on_stator_limit", "rated_point_on_prime_mover_limit", "rated_point_on_field_limit"):
            self.assertTrue(self.r["checks"][name])
        # "The stator circle only touches it, at the rated point": over the region that the field, the prime mover and
        # stability enclose, the apparent power is largest at the rated point and below the rating everywhere else.
        centre, radius, top = v(lim["steady_state_stability"]["q"]), v(lim["field_current"]["radius"]), v(lim["prime_mover"]["p"])
        inside = [(k / 400.0, centre + m / 400.0) for k in range(0, 321) for m in range(0, 700)
                  if k / 400.0 <= top and math.hypot(k / 400.0, m / 400.0) <= radius]
        furthest = max(inside, key=lambda point: math.hypot(*point))
        self.assertAlmostEqual(furthest[0], 0.8, delta=0.003)
        self.assertAlmostEqual(furthest[1], 0.6, delta=0.003)
        self.assertLessEqual(math.hypot(*furthest), 1.0)
        self.assertLess(v(lim["stator_current"]["apparent_at_the_stability_corner"]), 1.0)
        self.assertTrue(lim["stator_current"]["touches_the_region_only_at_the_rated_point"])
        # "A machine with a larger prime mover would reach the stator limit first": at 60 kW the field arc is outside the circle.
        self.assertGreater(math.hypot(1.0, centre + math.sqrt(radius ** 2 - 1.0)), 1.0)
        # The voltage behind the smaller reactances is not the EMF behind x_d: the lab's short-circuit currents are from 1 pu.
        for row in self.r["reactances"].values():
            self.assertAlmostEqual(v(row["current_into_a_short_circuit_from_1_pu_behind_it"]), 1.0 / v(row["own"]), places=12)
        self.assertTrue(all(self.r["checks"].values()))
        # The reactances: the faster the event, the smaller; on the common base they are those of the design.
        x = self.r["reactances"]
        self.assertLess(v(x["subtransient"]["own"]), v(x["transient"]["own"]))
        self.assertLess(v(x["transient"]["own"]), v(x["synchronous"]["own"]))
        self.assertEqual([x[k]["stands_for_the_machine_in"] for k in ("subtransient", "transient", "synchronous")],
                         ["a fault study", "a stability study", "a steady-state study"])
        for key, own in (("synchronous", nd.G_XD), ("transient", nd.G_XD_TRANSIENT), ("subtransient", nd.G_XD_SUBTRANSIENT)):
            self.assertAlmostEqual(v(x[key]["common_base"]), nd.generator_reactance(own), places=12)

    def test_try_it_and_answers(self):
        # Prediction: half the power at the same power factor does not halve the EMF.
        half = lab.analyse(24e3, sweep=False)["point"]
        self.assertEqual((f(v(half["emf"]), 2, "pu"), deg(v(half["power_angle"]))), ("1.70 pu", "25.1" + DEGREE))
        self.assertGreater(v(half["emf"]), 0.6 * v(self.point["emf"]))
        # Answer 1: 24 kW at a power factor of 1.
        one = lab.analyse(24e3, 1.0, sweep=False)["point"]
        self.assertEqual((f(one["emf_phasor"]["im"], 2), f(v(one["emf"]), 3, "pu"), deg(v(one["power_angle"]))), ("0.72", "1.232 pu", "35.8" + DEGREE))
        # Answer 2: 30 kW at the rated EMF.
        two = lab.at_emf(lab.rated_emf(), 30e3 / nd.G_RATING)
        self.assertEqual((deg(v(two["power_angle"])), f(v(two["q"]), 3, "pu"), f(v(two["reactive_power"]) / 1e3, 1, "kvar")),
                         ("20.8" + DEGREE, "0.758 pu", "45.5 kvar"))
        self.assertTrue(two["within_stator_limit"])
        # Answer 4: the field limit at no power lies inside the stator limit.
        field = self.r["limits"]["field_current"]
        self.assertEqual((f(v(field["largest_reactive_at_no_power"]), 3, "pu"), f(v(field["largest_reactive_at_no_power_var"]) / 1e3, 1, "kvar")),
                         ("0.850 pu", "51.0 kvar"))
        self.assertLess(v(field["largest_reactive_at_no_power"]), 1.0)
        # Answer 5.
        self.assertEqual((f(v(self.r["inertia"]["kinetic_energy"]) / 1e3, 0, "kJ"), f(2.0 * 500.0, 0, "kJ")), ("60 kJ", "1000 kJ"))
        for language in ("en", "zh-CN"):
            for string in ("1 + j0.72 pu", "1.232 pu", "35.8" + DEGREE, "20.8" + DEGREE, "0.758 pu", "45.5 kvar", "0.850 pu", "51.0 kvar", "60 kJ", "1000 kJ"):
                self.assertIn(string, self.text(language=language))

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["against_excitation"]
        values = [f(emf, 2, "pu") for emf in lab.emf_steps()]
        wanted = []
        for row in rows:
            numbers = [deg(v(row["power_angle"])), f(v(row["reactive_power"]) / 1e3, 1, "kvar"), f(v(row["current_amps"]), 1, "A")]
            wanted.append({"readouts": {"en": numbers, "zh-CN": numbers}, "drawn": numbers + [f(v(row["emf"]), 2, "pu")]})
            # Every file of the frame also says in words whether the machine supplies or absorbs.
            step = self.manifest("ps04-phasor")["steps"][rows.index(row)]
            for name, content in self.frame_texts("ps04-phasor", step).items():
                words = figures.machine_state(v(row["emf"]))[1 if ".zh-CN" in name else 0]
                self.assertIn(words, content, name)
            # What a row says is what the phasor equation gives for that EMF.
            angle = math.asin(0.8 * 1.8 / v(row["emf"]))
            self.assertAlmostEqual(v(row["power_angle"]), math.degrees(angle), places=9)
            self.assertAlmostEqual(v(row["q"]), (v(row["emf"]) * math.cos(angle) - 1.0) / 1.8, places=12)
            self.assertAlmostEqual(v(row["current_amps"]), math.hypot(0.8, v(row["q"])) * lab.base_current(), places=9)
        self.frames_show("ps04-phasor", values, wanted)
        data = self.manifest("ps04-phasor")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(data["default"], 7)
        self.assertEqual(data["steps"][7]["value"]["en"], "2.53 pu")
        self.assertIn(MINUS + "19.3 kvar", data["steps"][0]["readouts"][1]["value"]["en"])
        # The frames differ visibly: the angle more than doubles and the reactive power changes its sign.
        self.assertGreater(v(rows[0]["power_angle"]), 2.0 * v(rows[-1]["power_angle"]))

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"])
        for name in ("ps04-circuit.svg", "ps04-circuit.zh-CN.narrow.svg"):
            for string in ("2.53 pu", "j1.8 pu", "= 1 pu"):
                self.assertIn(string, strip(name), name)
        for name in ("ps04-power-angle.svg", "ps04-power-angle.zh-CN.narrow.svg"):
            for string in ("2.53 pu", "34.7" + DEGREE, "84.3 kW", "1.50 pu", "73.7" + DEGREE, "50.0 kW", "48 kW"):
                self.assertIn(string, strip(name), name)
        for name in ("ps04-limits.svg", "ps04-limits.zh-CN.narrow.svg"):
            for string in ("60 kVA", "2.53 pu", "48 kW", MINUS + "33.3 kvar"):
                self.assertIn(string, strip(name), name)
        for name in ("ps04-reactances.svg", "ps04-reactances.zh-CN.narrow.svg"):
            for string in ("0.15 pu", "0.25 pu", "1.80 pu", "0.250", "0.4167", "3.000 pu", "1.0 s", "60 kJ"):
                self.assertIn(string, strip(name), name)
        # Every figure says that its data are assumed or that it is a calculation, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)

    def test_the_lesson_says_what_the_model_is(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("a round rotor, one reactance, no resistance", en)
        self.assertIn("隐极转子，一个电抗，不计电阻", zh)
        self.assertIn("representative and assumed", en)
        self.assertIn("有代表性的假设值", zh)
        for language, tail in (("en", ".md"), ("zh-CN", ".zh-CN.md")):
            self.assertIn(f"](../../foundations/circuits/phasors-impedance-and-ac-power{tail})", self.text(language=language))
            self.assertTrue((course.ROOT / "curriculum/foundations/circuits" / f"phasors-impedance-and-ac-power{tail}").is_file())
        # The terms of the plan.
        for term in ("功角", "同步电抗", "暂态电抗", "次暂态电抗", "惯性常数", "发电机组", "电动势", "励磁"):
            self.assertIn(term, zh)


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, "labs/power-systems/ps_generator.py", ["--power", "60e3"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "analytical-example")
        for bad in (["--power", "0"], ["--power", "nan"], ["--power-factor", "1.2"], ["--power-factor", "0"]):
            failed = course.run_cli("labs/power-systems/ps_generator.py", *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)

    def test_an_emf_too_weak_for_the_power_is_refused(self):
        with self.assertRaises(ValueError):
            lab.at_emf(1.4, 0.8)
        # At a lower power the sweep keeps the steps that can carry it.
        self.assertEqual(len(lab.analyse(24e3)["against_excitation"]), 8)


if __name__ == "__main__":
    unittest.main()
