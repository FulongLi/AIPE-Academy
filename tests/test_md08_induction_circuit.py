"""The lesson "The induction machine: slip and the equivalent circuit": its numbers are the lab's and those of the
course drive, the statements it makes about them hold, its answers are recomputed, and every frame of the interactive
figure shows what the lab computes. The common checks are inherited."""
import cmath
import math
import unittest

import lesson_checks
from lesson_checks import LessonChecks, f, v

import drive_design as drive  # noqa: E402  (lesson_checks puts the labs and the figure modules on the path)
import md_induction_circuit as lab  # noqa: E402
import md08_induction_circuit  # noqa: E402

OMEGA = "\u03a9"
SCRIPT = "labs/machines-and-drives/md_induction_circuit.py"


def slip_text(slip: float) -> str:
    return f"{100.0 * slip:.2f}".rstrip("0").rstrip(".") + " %"


def solve(slip: float) -> dict:
    """The circuit of the course drive solved here a second way: by the admittance at the terminals."""
    w, v_phase = 2.0 * math.pi * drive.IM_FREQUENCY, drive.IM_VOLTAGE / math.sqrt(3.0)
    rotor = complex(drive.IM_RR / slip, w * drive.IM_LLR)
    gap = 1.0 / (1.0 / rotor + 1.0 / complex(0.0, w * drive.IM_LM))
    winding = v_phase / (complex(drive.IM_RS, w * drive.IM_LLS) + gap)
    current = winding + v_phase / drive.IM_CORE_RESISTANCE
    rotor_current = winding * gap / rotor
    return {"current": abs(current), "power_factor": math.cos(cmath.phase(current)), "input": 3.0 * v_phase * current.real,
            "stator_copper": 3.0 * drive.IM_RS * abs(winding) ** 2, "air_gap": 3.0 * abs(rotor_current) ** 2 * drive.IM_RR / slip,
            "rotor_copper": 3.0 * abs(rotor_current) ** 2 * drive.IM_RR}


class InductionMachineSlipAndEquivalentCircuit(LessonChecks, unittest.TestCase):
    SLUG, FOLDER, MODULE = "induction-machine-slip-and-equivalent-circuit", "curriculum/machines-and-drives/dc-and-ac-machines", "md.induction-machines"
    FIGURES = md08_induction_circuit
    GIVEN = ["60"]                  # seconds in a minute, in n = 60 f / p
    LEAST_QUOTED = 6
    LEAST_DELIMITERS = 20
    INTERACTIVE = ("md08-flow",)

    def quoted(self) -> list[str]:
        d = lab.analyse()
        m, c, r, plate = d["machine"], d["circuit"], d["rated"], d["nameplate"]
        read = plate["read_from_the_lines"]
        low, mid, high = lab.point(0.01), lab.point(0.02), lab.point(0.05)
        return [
            f(v(m["power"]) / 1e3, 1, "kW"), f(v(m["voltage"]), 0, "V"), f(v(m["frequency"]), 0, "Hz"), f(v(m["phase_voltage"]), 1, "V"),
            f(v(m["synchronous_speed"]), 0, "rpm"), f(v(c["magnetising_reactance"]), 1, OMEGA), f(v(c["rotor_resistance"]), 2, OMEGA),
            f(v(r["speed"]), 0, "rpm"), f(v(r["slip_speed"]), 0, "rpm"), f(100 * v(r["slip"]), 2, "%"), f(v(r["rotor_frequency"]), 2, "Hz"),
            f(v(r["mechanical_resistance"]), 1, OMEGA),
            f(v(r["stator_current"]), 1, "A"), f(v(r["power_factor"]), 3), f(v(r["input_power"]), 0, "W"), f(v(r["input_power"]) / 1e3, 2, "kW"),
            f(v(r["core_loss"]), 0, "W"), f(v(r["stator_copper_loss"]), 0, "W"), f(v(r["air_gap_power"]), 0, "W"),
            f(v(r["rotor_copper_loss"]), 0, "W"), f(v(r["friction_loss"]), 0, "W"), f(v(r["shaft_power"]), 0, "W"),
            f(v(r["torque"]), 1, "N m"), f(v(r["shaft_torque"]), 1, "N m"), f(100 * v(r["efficiency"]), 1, "%"),
            f(v(low["stator_current"]), 1, "A"), f(v(low["power_factor"]), 3), f(v(low["torque"]), 1, "N m"), f(v(mid["torque"]), 1, "N m"),
            f(v(high["stator_current"]), 1, "A"), f(100 * v(high["efficiency"]), 1, "%"), f(100 * v(d["best_efficiency"]["efficiency"]), 1, "%"),
            f(v(plate["lines"]["speed"]), 0, "rpm"), f(v(plate["lines"]["current"]), 1, "A"), f(v(plate["lines"]["power_factor"]), 3),
            f(v(read["slip_speed"]), 0, "rpm"), f(100 * v(read["slip"]), 2, "%"), f(v(read["input_power"]) / 1e3, 2, "kW"),
            f(100 * v(read["efficiency"]), 1, "%"),
        ]

    def test_the_numbers_are_those_of_the_course_drive_and_of_its_plan(self):
        d = lab.analyse()
        m, r = d["machine"], d["rated"]
        # What the plan quotes: at 7.5 kW, slip 2.84 %, 1457 rpm, 14.3 A, power factor 0.840, 49.1 N m at the shaft, efficiency 90.2 %.
        self.assertEqual((f(v(r["shaft_power"]) / 1e3, 1), f(100 * v(r["slip"]), 2), f(v(r["speed"]), 0), f(v(r["stator_current"]), 1),
                          f(v(r["power_factor"]), 3), f(v(r["shaft_torque"]), 1), f(100 * v(r["efficiency"]), 1)),
                         ("7.5", "2.84", "1457", "14.3", "0.840", "49.1", "90.2"))
        # In the air gap the torque is larger by what friction and windage take: the "rated" point of the next lesson's curve.
        self.assertEqual(f(v(r["torque"]), 1), "49.6")
        self.assertGreater(v(r["torque"]), v(r["shaft_torque"]))
        # ... and they are the course drive's: the default of the lab is its rated point, the circuit its constants.
        design, rated = drive.design()["induction_machine"], drive.im_rated()
        self.assertEqual(v(d["inputs"]["slip"]), rated["slip"])
        self.assertEqual(d["operation"], r)
        for mine, theirs in (("slip", "slip"), ("speed", "speed"), ("stator_current", "current"), ("power_factor", "power_factor"),
                             ("input_power", "input_power"), ("torque", "air_gap_torque"), ("shaft_torque", "shaft_torque"),
                             ("efficiency", "efficiency"), ("core_loss", "core_loss"), ("friction_loss", "friction_loss")):
            self.assertAlmostEqual(v(r[mine]), v(design[theirs]), msg=mine)
        self.assertEqual((v(m["power"]), v(m["voltage"]), v(m["frequency"]), m["pole_pairs"], m["poles"]),
                         (drive.IM_POWER, drive.IM_VOLTAGE, drive.IM_FREQUENCY, drive.IM_POLE_PAIRS, 4))
        self.assertAlmostEqual(v(m["synchronous_speed"]), v(design["synchronous_speed"]))
        self.assertAlmostEqual(v(m["phase_voltage"]), 400.0 / math.sqrt(3.0))
        c, w = d["circuit"], 2.0 * math.pi * drive.IM_FREQUENCY
        self.assertEqual((v(c["stator_resistance"]), v(c["rotor_resistance"]), v(c["core_loss_resistance"]), v(c["friction_loss"])),
                         (drive.IM_RS, drive.IM_RR, drive.IM_CORE_RESISTANCE, drive.IM_FRICTION_LOSS))
        self.assertAlmostEqual(v(c["stator_leakage_reactance"]), w * drive.IM_LLS)
        self.assertAlmostEqual(v(c["rotor_leakage_reactance"]), w * drive.IM_LLR)
        self.assertAlmostEqual(v(c["magnetising_reactance"]), w * drive.IM_LM)
        # The figures print the elements.
        self.assertEqual((f(v(c["stator_resistance"]), 2), f(v(c["stator_leakage_reactance"]), 2), f(v(c["core_loss_resistance"]), 0),
                          f(v(r["rotor_branch_resistance"]), 1), f(v(r["mechanical_power"]), 0)), ("0.60", "1.26", "1000", "17.6", "7575"))

    def test_the_circuit_solved_a_second_way_gives_the_same_point(self):
        for slip in lab.slips() + (0.3, 1.0):
            mine, again = lab.point(slip), solve(slip)
            for key, other in (("stator_current", "current"), ("power_factor", "power_factor"), ("input_power", "input"),
                               ("stator_copper_loss", "stator_copper"), ("air_gap_power", "air_gap"), ("rotor_copper_loss", "rotor_copper")):
                self.assertAlmostEqual(v(mine[key]), again[other], delta=1e-9 * max(abs(again[other]), 1.0), msg=f"{key} at slip {slip}")

    def test_statements_about_the_numbers_hold(self):
        d = lab.analyse()
        m, r = d["machine"], d["rated"]
        # Slip, the speed of the field past the rotor and the frequency in the bars.
        n_s = 60.0 * drive.IM_FREQUENCY / drive.IM_POLE_PAIRS
        self.assertAlmostEqual(v(m["synchronous_speed"]), n_s)
        self.assertAlmostEqual(v(r["slip"]), (n_s - v(r["speed"])) / n_s)
        self.assertAlmostEqual(v(r["slip_speed"]), n_s - v(r["speed"]))
        self.assertAlmostEqual(v(r["rotor_frequency"]), v(r["slip"]) * drive.IM_FREQUENCY)
        # The split of the resistance, and the powers that go with its two parts.
        s = v(r["slip"])
        self.assertAlmostEqual(v(r["rotor_branch_resistance"]), drive.IM_RR + v(r["mechanical_resistance"]))
        self.assertAlmostEqual(v(r["mechanical_resistance"]), drive.IM_RR * (1.0 - s) / s)
        for row in d["against_slip"] + [r]:
            s = v(row["slip"])
            self.assertAlmostEqual(v(row["air_gap_power"]), 3.0 * v(row["rotor_current"]) ** 2 * drive.IM_RR / s, delta=1e-6)
            self.assertAlmostEqual(v(row["rotor_copper_loss"]), s * v(row["air_gap_power"]), delta=1e-6)
            self.assertAlmostEqual(v(row["mechanical_power"]), (1.0 - s) * v(row["air_gap_power"]), delta=1e-6)
            # The power from the terminals to the shaft: every loss on the way, and nothing else.
            self.assertAlmostEqual(v(row["input_power"]), v(row["core_loss"]) + v(row["stator_copper_loss"]) + v(row["air_gap_power"]), delta=1e-6)
            self.assertAlmostEqual(v(row["shaft_power"]), v(row["mechanical_power"]) - v(row["friction_loss"]), delta=1e-6)
            self.assertAlmostEqual(v(row["input_power"]), v(row["shaft_power"]) + v(row["total_loss"]), delta=1e-6)
            self.assertAlmostEqual(v(row["efficiency"]), v(row["shaft_power"]) / v(row["input_power"]))
            # Torque: the air-gap power over the synchronous angular speed; input = sqrt(3) V I cos(phi).
            self.assertAlmostEqual(v(row["torque"]), v(row["air_gap_power"]) / (2.0 * math.pi * n_s / 60.0))
            self.assertAlmostEqual(v(row["shaft_torque"]), v(row["shaft_power"]) / (2.0 * math.pi * v(row["speed"]) / 60.0))
            self.assertAlmostEqual(v(row["input_power"]), math.sqrt(3.0) * 400.0 * v(row["stator_current"]) * v(row["power_factor"]), delta=1e-6)
        # The worked example adds up in whole watts.
        whole = lambda key: round(v(r[key]))
        self.assertEqual(whole("input_power") - whole("core_loss") - whole("stator_copper_loss"), whole("air_gap_power"))
        self.assertEqual(whole("air_gap_power") - whole("rotor_copper_loss") - whole("friction_loss"), whole("shaft_power"))
        # "The air gap makes the magnetising reactance small, so the magnetising current is large": a large share of the rated current.
        magnetising = v(m["phase_voltage"]) / v(d["circuit"]["magnetising_reactance"])
        self.assertGreater(magnetising, 0.4 * v(r["stator_current"]))
        # "At 1 % most of that current magnetises the air gap": the power factor is poor, and it improves up to the rated slip.
        low, mid, high = lab.point(0.01), lab.point(0.02), lab.point(0.05)
        self.assertGreater(magnetising, 0.8 * v(low["stator_current"]))
        self.assertLess(v(low["power_factor"]), v(mid["power_factor"]))
        self.assertLess(v(mid["power_factor"]), v(r["power_factor"]))
        # "Up to the rated slip the torque grows nearly with the slip."
        self.assertAlmostEqual(v(mid["torque"]) / v(low["torque"]), 2.0, delta=0.1)
        self.assertAlmostEqual(v(r["torque"]) / v(low["torque"]), v(r["slip"]) / 0.01, delta=0.2)
        # "Beyond the rated slip the copper losses grow fast", and the efficiency falls from a best value a little below the rated slip.
        copper = lambda row: v(row["stator_copper_loss"]) + v(row["rotor_copper_loss"])
        self.assertGreater(copper(high), 2.5 * copper(r))
        best = d["best_efficiency"]
        self.assertLess(v(best["slip"]), v(r["slip"]))
        self.assertGreater(v(best["efficiency"]), v(r["efficiency"]))
        self.assertGreater(v(r["efficiency"]), v(high["efficiency"]))
        self.assertGreater(v(high["stator_current"]), v(r["stator_current"]))
        # The alternative text of the curves: the current starts at about half its rated value.
        self.assertAlmostEqual(v(d["against_slip"][0]["stator_current"]) / v(r["stator_current"]), 0.5, delta=0.05)
        # What "Try it" asks to predict: at a slip of 5 % that share of the air-gap power heats the rotor, and the efficiency is lower.
        there = lab.analyse(slip=0.05)["operation"]
        self.assertAlmostEqual(v(there["rotor_copper_loss"]) / v(there["air_gap_power"]), 0.05)
        self.assertLess(v(there["efficiency"]), v(r["efficiency"]))
        self.assertEqual(there, high)

    def test_the_nameplate_is_the_rated_point_and_reads_back(self):
        d = lab.analyse()
        r, plate = d["rated"], d["nameplate"]
        lines, read = plate["lines"], plate["read_from_the_lines"]
        self.assertIn("describe no product", plate["note"])
        # The lines are the rated point of the circuit, rounded as the lesson prints them.
        self.assertEqual((f(v(lines["power"]) / 1e3, 1), f(v(lines["voltage"]), 0), f(v(lines["frequency"]), 0), f(v(lines["speed"]), 0),
                          f(v(lines["current"]), 1), f(v(lines["power_factor"]), 3)), ("7.5", "400", "50", "1457", "14.3", "0.840"))
        self.assertEqual((f(v(lines["speed"]), 0), f(v(lines["current"]), 1), f(v(lines["power_factor"]), 3)),
                         (f(v(r["speed"]), 0), f(v(r["stator_current"]), 1), f(v(r["power_factor"]), 3)))
        # Read from the lines alone, by the steps of the lesson, recomputed here.
        speeds = [60.0 * v(lines["frequency"]) / p for p in (1, 2, 3)]
        self.assertEqual([v(row["speed"]) for row in plate["synchronous_speeds"]], speeds)
        self.assertEqual([row["poles"] for row in plate["synchronous_speeds"]], [2, 4, 6])
        just_above = min(n for n in speeds if n > v(lines["speed"]))
        self.assertEqual((just_above, read["poles"]), (v(read["synchronous_speed"]), 4))
        self.assertAlmostEqual(v(read["slip"]), (just_above - v(lines["speed"])) / just_above)
        power_in = math.sqrt(3.0) * v(lines["voltage"]) * v(lines["current"]) * v(lines["power_factor"])
        self.assertAlmostEqual(v(read["input_power"]), power_in)
        self.assertAlmostEqual(v(read["efficiency"]), v(lines["power"]) / power_in)
        # "The lines are rounded": what is read differs from the circuit in the last digit printed, and no more.
        self.assertEqual((f(100 * v(read["slip"]), 2), f(v(read["input_power"]) / 1e3, 2), f(100 * v(read["efficiency"]), 1)), ("2.87", "8.32", "90.1"))
        self.assertLess(abs(v(read["slip"]) - v(r["slip"])), 0.0005)
        self.assertLess(abs(v(read["input_power"]) - v(r["input_power"])), 0.002 * v(r["input_power"]))
        self.assertLess(abs(v(read["efficiency"]) - v(r["efficiency"])), 0.002)

    def test_the_lab_runs_and_refuses(self):
        result = lesson_checks.lab_runs_and_refuses(self, SCRIPT, ["--slip", "0"])
        self.assertEqual(result["inputs"]["slip"]["value"], drive.im_rated()["slip"])
        for bad in (["--slip", "-0.02"], ["--slip", "1.2"], ["--slip", "nan"]):
            self.assertEqual(lesson_checks.run_cli(SCRIPT, *bad).returncode, 2, bad)
        self.assertEqual(lesson_checks.run_cli(SCRIPT, "--slip", "1").returncode, 0)
        source = (lesson_checks.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIn("\nimport drive_design\n", source)
        for name in ("IM_POWER", "IM_VOLTAGE", "IM_FREQUENCY", "IM_POLE_PAIRS", "IM_RS", "IM_RR", "IM_LLS", "IM_LLR", "IM_LM",
                     "IM_CORE_RESISTANCE", "IM_FRICTION_LOSS"):
            self.assertNotRegex(source, rf"(?m)^{name}\s*=", "the lab restates a parameter of the design")
        # The lab reads the circuit through the design and does not solve it again.
        self.assertIn("drive.im_point(slip)", source)
        self.assertNotIn("0.0284", source)

    def test_self_check_answers(self):
        n_s = 60.0 * 50.0 / 3
        slip = (n_s - 970.0) / n_s
        gap, s2 = 20e3, 0.03
        r, s4 = 0.4, 0.02
        plate_sync = 60.0 * 50.0 / 2
        power_in = math.sqrt(3.0) * 400.0 * 21.0 * 0.85
        answers = [f(n_s, 0, "rpm"), f(n_s - 970.0, 0, "rpm"), f(100 * slip, 0, "%"), f(slip * 50.0, 1, "Hz"),
                   f(s2 * gap, 0, "W"), f((1.0 - s2) * gap / 1e3, 1, "kW"),
                   f(r / s4, 0, OMEGA), f(r * (1.0 - s4) / s4, 1, OMEGA),
                   f(plate_sync, 0, "rpm"), f(plate_sync - 1460.0, 0, "rpm"), f(100 * (plate_sync - 1460.0) / plate_sync, 2, "%"),
                   f(power_in / 1e3, 2, "kW"), f(100 * 11e3 / power_in, 1, "%")]
        for language in ("en", "zh-CN"):
            body = self.text(language=language).partition("<details>")[2]
            for string in answers:
                self.assertIn(string, body, f"({language}): the answers do not hold {string!r}")

    def test_what_the_lesson_must_say(self):
        for language, phrases in (("en", ("representative and assumed", "describe no product", "Assumed value", "No AIPE tool is needed for this lesson.",
                                          "one phase of the star equivalent", "line-to-line voltage $$V$$", "$$V_\\varphi = V/\\sqrt{3}$$", "air-gap torque",
                                          "49.6 N m in the air gap", "drawn for the field only", "course design places", "transformer-tests-losses-and-regulation.md", "windings-mmf-and-the-rotating-field.md",
                                          "induction-machine-torque-speed-and-starting.md")),
                                  ("zh-CN", ("假设值", "不对应任何产品", "$$V_\\varphi = V/\\sqrt{3}$$", "气隙转矩", "漏电抗", "一次侧", "二次侧", "摩擦与通风损耗", "转差率", "等效电路", "铭牌", "气隙", "定子", "转子",
                                             "induction-machine-torque-speed-and-starting.zh-CN.md"))):
            for phrase in phrases:
                self.assertIn(phrase, self.text(language=language))
        # The next lesson's subjects are linked, not taught here.
        for word in ("breakdown", "locked-rotor", "no-load test"):
            self.assertNotIn(word, self.text())
        self.assertTrue(any("assumed" in line for line in lab.analyse()["assumptions"]))
        # Words the Chinese edition does not use: the windings are 一次/二次, the reactance 漏电抗, the loss 摩擦与通风损耗.
        for word in ("原边", "副边", "风阻", "转子的铜", "途中"):
            self.assertNotIn(word, self.text(language="zh-CN"))
        self.assertNotRegex(self.text(language="zh-CN"), "漏抗")

    def test_the_figures_name_the_phase_voltage_and_round_a_half_up(self):
        rpm = md08_induction_circuit.rpm
        # A speed is printed in whole rpm with a half rounded up, in every figure and in this test alike.
        self.assertEqual([rpm(n) for n in (1492.5, 1477.5, 1485.0000000000002, 1457.3730424111116, 1350.0000000000002)],
                         ["1493 rpm", "1478 rpm", "1485 rpm", "1457 rpm", "1350 rpm"])
        for row in lab.analyse()["against_slip"]:
            self.assertLessEqual(abs(float(rpm(v(row["speed"])).split()[0]) - v(row["speed"])), 0.5)
        # The source of the circuit is the phase voltage, V with the subscript phi; V alone is line-to-line.
        for suffix in ("", ".zh-CN", ".narrow", ".zh-CN.narrow"):
            svg = (lesson_checks.ROOT / md08_induction_circuit.OUT / f"md08-circuit{suffix}.svg").read_text(encoding="utf-8")
            self.assertIn(md08_induction_circuit.V_PHASE, svg)
            self.assertIn("\u221a3", svg)
            for word in ("漏抗", "副边", "原边"):
                self.assertNotIn(word, svg)

    def test_every_frame_of_the_slip_shows_what_the_lab_computes(self):
        d = lab.analyse()
        rows = d["against_slip"]
        data = self.manifest("md08-flow")
        self.assertEqual(len(rows), 10)
        self.assertEqual([v(row["slip"]) for row in rows], list(lab.slips()))
        self.assertEqual((lab.slips()[0], lab.slips()[-1]), (0.005, 0.10))
        self.assertEqual(sorted(lab.slips()), list(lab.slips()))
        self.assertIn(drive.im_rated()["slip"], lab.slips())
        self.assertEqual([step["number"] for step in data["steps"]], [round(100.0 * v(row["slip"]), 4) for row in rows])
        # The default step is the rated point of the course drive, the case the lesson teaches.
        self.assertEqual(data["steps"][data["default"]]["number"], round(100.0 * drive.im_rated()["slip"], 4))
        self.assertEqual(rows[data["default"]], d["rated"])
        # The scales hold every step: no bar is clipped.
        top_power, top_loss = md08_induction_circuit.scales()
        self.assertTrue(all(v(row["input_power"]) <= top_power for row in rows))
        self.assertTrue(all(max(v(row["stator_copper_loss"]), v(row["rotor_copper_loss"]), v(row["core_loss"])) <= top_loss for row in rows))
        values, wanted = [], []
        for row in rows:
            values.append(slip_text(v(row["slip"])))
            readouts = [f(v(row["shaft_power"]) / 1e3, 2, "kW"), f(100 * v(row["efficiency"]), 1, "%"), f(v(row["stator_current"]), 1, "A")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts},
                           "drawn": readouts + [values[-1], md08_induction_circuit.rpm(v(row["speed"])), f(v(row["input_power"]) / 1e3, 2, "kW"),
                                                f(v(row["air_gap_power"]) / 1e3, 2, "kW"), f(v(row["core_loss"]), 0, "W"),
                                                f(v(row["stator_copper_loss"]), 0, "W"), f(v(row["rotor_copper_loss"]), 0, "W"),
                                                f(v(row["friction_loss"]), 0, "W"), f(top_power / 1e3, 0, "kW"), f(top_loss, 0, "W")]})
        self.assertEqual(values[data["default"]], "2.84 %")
        self.frames_show("md08-flow", values, wanted)


if __name__ == "__main__":
    unittest.main()
