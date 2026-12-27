"""The lesson "Grid codes, reactive support and fault ride-through" (Power Systems, lesson 15): every number taught is
computed by its lab from the running design, the statements the lesson makes about those numbers hold, no number of
a grid code stands in it, every frame of the interactive figure shows what the lab computes for its step, and the lab
keeps its contract."""
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import f, v

import network_design as nd  # noqa: E402
import ps_faults  # noqa: E402
import ps_ride_through as lab  # noqa: E402
import ps15_ride_through as figures  # noqa: E402

SCRIPT = "labs/power-systems/ps_ride_through.py"


def weak(result: dict, ratio: float = 5.0) -> dict:
    return next(row for row in result["weak"] if v(row["short_circuit_ratio"]) == ratio)


def percent(quantity: dict, digits: int) -> str:
    return f(100.0 * v(quantity), digits, "%")


def readouts(row: dict) -> list[str]:
    return [f"{v(row['reactive_current']):.2f} pu, {v(row['reactive_current_a']):.1f} A",
            f"{v(row['active_current']):.2f} pu, {v(row['active_current_a']):.1f} A",
            f"{v(row['active_power']) / 1e3:.2f} kW, {v(row['reactive_power']) / 1e3:.2f} kvar"]


class RideThrough(course.LessonChecks, unittest.TestCase):
    SLUG = "grid-codes-and-fault-ride-through"
    FOLDER = "curriculum/power-systems/modern-grids"
    MODULE = "ps.grid-converters"
    FIGURES = figures
    INTERACTIVE = ("ps15-dip",)
    # The design's assumed values: the dip threshold of 0.9 pu (also the active current before the fault, 10 kW of
    # 11.11 kVA), the current limit of 1.2 pu, the low edge of the voltage band at 0.95 pu, and the step of the
    # interactive figure that the lesson shows, 0.7 pu.
    GIVEN = ["0.9", "1.2", "0.95", "0.7"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()
        cls.idle = lab.analyse(active_power=0.0)
        cls.near = lab.analyse(place=200.0)

    def quoted(self) -> list[str]:
        r = self.r
        d, s, w = r["dip"], r["strong"], weak(r)
        return [
            f(v(d["grid_alone"]["voltage_bus_2"]), 3, "pu"), f(v(d["converter"]["reactive_current"]), 3, "pu"), f(v(d["converter"]["reactive_current_a"]), 1, "A"),
            f(v(d["converter"]["active_current_a"]), 1, "A"), f(v(d["with_converter"]["voltage_bus_4"]), 3, "pu"),
            f(v(d["settled"]["voltage_bus_4"]), 3, "pu"), f(v(d["settled"]["reactive_current"]), 3, "pu"),
            f(v(r["reactive_power"]["available"]) / 1e3, 2, "kvar"), f(v(r["reactive_power"]["own_base"]), 3, "pu"), f(v(r["reactive_power"]["common_base"]), 4, "pu"),
            f(v(s["reactance"]), 4, "pu"), percent(s["change_first_order"], 2), f(v(w["reactance"]), 1, "pu"), percent(w["change_first_order"], 1),
            percent(s["change_by_power_flow"], 2),
            f(v(s["short_circuit_ratio"]), 0), f(v(s["settled"]["voltage"]), 4, "pu"), f(v(s["settled"]["share"]), 2),
            f(v(s["settled"]["reactive_power"]) / 1e3, 2, "kvar"),
            f(v(w["settled"]["voltage"]), 4, "pu"), f(v(w["settled"]["share"]), 2),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual([nd.DIP_THRESHOLD, nd.DIP_GAIN, nd.CONVERTER_CURRENT_LIMIT, nd.VOLTAGE_BAND, nd.VOLT_VAR_DEADBAND, nd.VOLT_VAR_FULL],
                         [0.9, 2.0, 1.2, 0.05, 0.02, 0.05])
        self.assertIn(5.0, nd.WEAK_GRID_RATIOS)
        self.assertEqual((f(nd.converter_rating() / 1e3, 2), f(nd.converter_rated_current(), 2)), ("11.11", "16.04"))
        self.assertAlmostEqual(lab.active_before(), 0.9, places=12)
        self.assertEqual(lab.VOLTAGES, tuple(k / 10.0 for k in range(11)))
        self.assertIn(figures.DEFAULT, lab.VOLTAGES)
        self.assertAlmostEqual(v(self.r["inputs"]["undisturbed_voltage"]), 0.95, places=12)
        source = (course.ROOT / SCRIPT).read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|tuple\(k / 10\.0|list|\[)", source, flags=re.M), "a lab restates no parameter of the network")
        # Every assumed number is called assumed where the lesson uses it.
        en, zh = self.text(), self.text(language="zh-CN")
        for phrase in ("an assumed 1.2 pu", "an assumed threshold of 0.9 pu", "assumed characteristic", "assumed band", "all three assumed"):
            self.assertIn(phrase, en)
        for phrase in ("假设为 1.2 pu", "假设的阈值 0.9 pu", "假设的特性", "假设的电压允许范围", "三者都是假设的"):
            self.assertIn(phrase, zh)
        self.assertIn("assumed", self.r["converter"]["these_are"])
        self.assertIn("assumed", self.r["characteristic"]["these_are"])

    def test_no_grid_code_is_quoted(self):
        # No code, standard, operator or edition is named, and no time stands in the lesson: the design holds none.
        for language in ("en", "zh-CN"):
            text = self.text(language=language)
            self.assertIsNone(re.search(r"IEEE|IEC|\bEN \d|VDE|ENTSO|NERC|FERC|\bGB/?T|国标|\bRfG\b|\bG99\b|AS/?NZS|15\d\d\b|\d\s*(ms|毫秒)\b|\d\s*(s|秒)\b", text), language)
        self.assertIn("no curve against time is drawn", self.text())
        self.assertIn("不画电压—时间曲线", self.text(language="zh-CN"))
        self.assertIn("none is quoted here", self.text())

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        r = self.r
        d, s, w = r["dip"], r["strong"], weak(r)
        # "A three-phase fault at bus 3 leaves about 0.75 pu at bus 2 and bus 4": the value of the fault lesson.
        self.assertEqual(f(v(d["grid_alone"]["voltage_bus_2"]), 2, "pu"), "0.75 pu")
        self.assertEqual(v(d["grid_alone"]["voltage_bus_2"]), v(d["grid_alone"]["voltage_bus_4"]))
        self.assertAlmostEqual(v(d["grid_alone"]["voltage_bus_2"]), v(ps_faults.at_place(nd.CABLE_A_LENGTH)["voltage_bus_2"]), places=12)
        self.assertEqual(f(v(d["with_converter"]["voltage_bus_4"]), 2, "pu"), "0.76 pu")
        # "... where the assumed characteristic asks for 0.5 pu of reactive current."
        self.assertEqual(f(v(d["converter"]["reactive_current"]), 1, "pu"), "0.5 pu")
        self.assertEqual(f(v(d["settled"]["reactive_current"]), 1, "pu"), "0.5 pu")
        # "All the reactive power of the converter moves bus 4 by about a quarter of a per cent; on the weak connection
        # with a ratio of 5 it moves the voltage by about 9 %": the reactive power the rating leaves beside 10 kW, by
        # the first-order rule, and the short-circuit ratio of 123.
        self.assertEqual((percent(s["change_first_order"], 2), percent(w["change_first_order"], 1)), ("0.26 %", "8.7 %"))
        self.assertEqual(f(100.0 * v(w["change_first_order"]), 0), "9")
        self.assertEqual(f(v(s["short_circuit_ratio"]), 0), "123")
        # The exact values beside the rule: the power flow with the load, and the source behind the reactance.
        self.assertEqual((percent(s["change_by_power_flow"], 2), percent(s["change_behind_thevenin"], 2), percent(w["change_exact"], 1)), ("0.24 %", "0.26 %", "8.4 %"))
        self.assertTrue(all(r["checks"].values()))

    # ---- the statements the lesson makes
    def test_statements_of_the_lesson(self):
        r = self.r
        d, s, w = r["dip"], r["strong"], weak(r)
        zs, za, zb = nd.thevenin(2), nd.cable_impedance(nd.CABLE_A_LENGTH), nd.cable_impedance(nd.CABLE_B_LENGTH)
        # v = |z_A| / |z_s + z_A|.
        self.assertAlmostEqual(v(d["grid_alone"]["voltage_bus_2"]), abs(za) / abs(zs + za), places=12)
        # z_4: cable B, then z_s and z_A in parallel.
        z4 = zb + zs * za / (zs + za)
        self.assertAlmostEqual(complex(d["impedance_seen_from_bus_4"]["re"], d["impedance_seen_from_bus_4"]["im"]), z4, places=12)
        # The rise of bus 4 is about (r_4 i_d + x_4 i_q) S_r / S_b, and small.
        c = d["converter"]
        rule = (z4.real * v(c["active_current"]) + z4.imag * v(c["reactive_current"])) * nd.converter_rating() / nd.S_BASE
        self.assertAlmostEqual(v(d["with_converter"]["rise_bus_4"]), rule, delta=1e-5)
        self.assertLess(v(d["with_converter"]["rise_bus_4"]), 0.01)
        # i_q = min(i_max, 2 (1 - v)) below 0.9 pu, none above; i_d = min(i_d0, sqrt(i_max^2 - i_q^2)).
        for row in r["currents"]:
            voltage = v(row["voltage"])
            wanted = min(1.2, 2.0 * (1.0 - voltage)) if voltage < 0.9 else 0.0
            self.assertAlmostEqual(v(row["reactive_current"]), wanted, places=12)
            self.assertAlmostEqual(v(row["active_current"]), min(0.9, math.sqrt(max(1.44 - wanted ** 2, 0.0))), places=7)
            self.assertLessEqual(v(row["current"]), 1.2 + 1e-12)
        # In the worked example the limit leaves room for the whole active current; the converter stays inside the limit.
        self.assertGreater(v(c["room_for_active_current"]), v(c["active_current"]))
        self.assertFalse(c["at_limit"])
        self.assertEqual(f(2.0 * (1.0 - 0.748), 3), f(v(c["reactive_current"]), 3))
        # Currents in A are printed to a tenth, so that the reader's product with the printed 16.04 A gives the lab's value.
        self.assertEqual((f(0.504 * 16.04, 1), f(0.9 * 16.04, 1)), (f(v(c["reactive_current_a"]), 1), f(v(c["active_current_a"]), 1)))
        self.assertEqual((f(v(c["reactive_current_a"]), 1), f(v(c["active_current_a"]), 1)), ("8.1", "14.4"))
        # Reactive power beside the active power: sqrt(S^2 - P^2); on the two bases.
        self.assertAlmostEqual(v(r["reactive_power"]["available"]), math.sqrt(11111.111111 ** 2 - 10e3 ** 2), places=2)
        self.assertEqual((f(4.84 / 11.11, 3), f(4.84 / 100.0, 4)), ("0.436", "0.0484"))
        # dv = x q: the reader's products with the printed numbers.
        self.assertEqual((f(100.0 * 0.0537 * 0.0484, 2), f(100.0 * 0.2 * 0.436, 1)), ("0.26", "8.7"))
        self.assertAlmostEqual(v(s["reactance"]), nd.thevenin(4).imag, places=12)
        # "On the converter's rating the pure reactance is one over the short-circuit ratio."
        for row in r["weak"]:
            self.assertAlmostEqual(v(row["reactance"]), 1.0 / v(row["short_circuit_ratio"]), places=12)
            self.assertAlmostEqual(v(row["reactance_ohm"]), nd.weak_grid_reactance(v(row["short_circuit_ratio"])), places=12)
        # The characteristic: nothing within 2 %, all of it at 5 %, a straight line between, absorbing above nominal.
        self.assertEqual([lab.volt_var(x) for x in (1.0, 0.985, 1.015, 0.95, 0.90, 1.05, 1.10)], [0.0, 0.0, 0.0, 1.0, 1.0, -1.0, -1.0])
        self.assertAlmostEqual(lab.volt_var(0.965), 0.5, places=9)
        self.assertAlmostEqual(lab.volt_var(1.035), -0.5, places=9)
        # Where converter and network settle: on the line of the network, and on the characteristic or, where the
        # characteristic asks for more, on the limit of the rated current at the settled voltage: sqrt((v S)^2 - P^2).
        rating, full = nd.converter_rating(), v(r["reactive_power"]["available"])
        for item in (s, w):
            settled, change = item["settled"], v(item["change_first_order"])
            asked = (0.98 - v(settled["voltage"])) / 0.03
            room = math.sqrt((v(settled["voltage"]) * rating) ** 2 - 10e3 ** 2)
            self.assertAlmostEqual(v(settled["share_asked"]), asked, places=6)
            self.assertAlmostEqual(v(settled["reactive_power_available"]), room, places=6)
            self.assertAlmostEqual(v(settled["share"]), min(asked, room / full), places=6)
            self.assertAlmostEqual(v(settled["reactive_power"]), v(settled["share"]) * full, places=6)
            self.assertAlmostEqual(v(settled["voltage"]), 0.95 + change * v(settled["share"]), places=6)
            # In normal operation the converter keeps within its rated current, 1 pu, at the voltage it has.
            self.assertAlmostEqual(v(settled["current"]), math.hypot(10e3, v(settled["reactive_power"])) / (v(settled["voltage"]) * rating), places=9)
            self.assertLessEqual(v(settled["current"]), 1.0 + 1e-9)
        # The strong bus is asked for nearly all the reactive power, gets what the rated current leaves and stays nearly
        # where it was; the weak one needs a quarter, which the rated current allows.
        self.assertGreater(v(s["settled"]["share_asked"]), 0.9)
        self.assertTrue(s["settled"]["at_rated_current"])
        self.assertAlmostEqual(v(s["settled"]["current"]), 1.0, places=9)
        self.assertLess(v(s["settled"]["raised_by"]), 0.003)
        self.assertFalse(w["settled"]["at_rated_current"])
        self.assertLess(v(w["settled"]["share"]), 0.3)
        self.assertGreater(v(w["settled"]["raised_by"]), 0.02)
        # What the characteristic asks for at that bus would need more than the rated current: 4.5 kvar beside 10 kW at 0.952 pu.
        self.assertGreater(math.hypot(10e3, v(s["settled"]["share_asked"]) * full) / (v(s["settled"]["voltage"]) * rating), 1.03)
        # The reader's numbers: the rated current at 0.9518 pu leaves 3.44 kvar, a share of 0.71, and x q returns the voltage.
        self.assertEqual((f(math.sqrt((0.9518 * 11.11) ** 2 - 10.0 ** 2), 2), f(3.44 / 4.84, 2), f(0.95 + 0.0537 * 0.0344, 4)), ("3.44", "0.71", "0.9518"))
        self.assertEqual((f(v(s["settled"]["voltage"]), 4), f(v(s["settled"]["share"]), 2), f(v(s["settled"]["reactive_power"]) / 1e3, 2)), ("0.9518", "0.71", "3.44"))
        self.assertEqual((f(v(w["settled"]["voltage"]), 4), f(v(w["settled"]["share"]), 2), f(v(w["settled"]["reactive_power"]) / 1e3, 2)), ("0.9723", "0.26", "1.24"))
        # The limit of normal operation is the rated current; at nominal voltage it leaves the 4.84 kvar, at the dip threshold nothing beside 10 kW.
        self.assertAlmostEqual(lab.reactive_available(10e3, 1.0), full, places=9)
        self.assertAlmostEqual(lab.reactive_available(10e3, nd.DIP_THRESHOLD), 0.0, delta=1e-3)
        self.assertEqual(f(v(r["reactive_power"]["available_at_undisturbed_voltage"]) / 1e3, 2), "3.38")
        # Steps 2 to 4 of the worked example: read at the voltage the grid alone leaves, the characteristic asks for 0.504 pu;
        # reading the voltage its own current helps to hold, the converter settles at the same 0.756 pu with a little less.
        self.assertEqual((f(v(d["settled"]["voltage_bus_4"]), 3), f(v(d["settled"]["reactive_current"]), 3)), ("0.756", "0.489"))
        self.assertAlmostEqual(v(d["settled"]["reactive_current"]), 2.0 * (1.0 - v(d["settled"]["voltage_bus_4"])), places=9)
        self.assertLess(v(d["settled"]["reactive_current"]), v(c["reactive_current"]))
        # "In this resistive low-voltage network the active current lifts more: the first term of the rise is the larger."
        self.assertGreater(z4.real * v(c["active_current"]), 2.0 * z4.imag * v(c["reactive_current"]))
        self.assertGreater(z4.real, z4.imag)

    def test_try_it_and_answers(self):
        r, idle, near = self.r, self.idle, self.near
        d = r["dip"]
        # Prediction: with the fault in the middle of cable A the dip is deeper and the active current gives way.
        c = near["dip"]["converter"]
        self.assertLess(v(near["dip"]["grid_alone"]["voltage_bus_2"]), 0.6)
        self.assertTrue(c["at_limit"])
        self.assertLess(v(c["active_current"]), lab.active_before())
        self.assertGreater(v(c["active_current"]), 0.0)
        # Answers.
        row = next(item for item in r["currents"] if v(item["voltage"]) == 0.6)
        z4 = d["impedance_seen_from_bus_4"]
        answers = [f(v(row["reactive_current"]), 2, "pu"), f(v(row["reactive_current_a"]), 1, "A"), f(v(row["active_current"]), 3, "pu"), f(v(row["active_current_a"]), 1, "A"),
                   f"{z4['re']:.4f} + j{z4['im']:.4f} pu", f(v(d["with_converter"]["rise_bus_4"]), 4, "pu"),
                   f(v(d["grid_alone"]["voltage_bus_4"]), 3, "pu"), f(v(d["with_converter"]["voltage_bus_4"]), 3, "pu"),
                   f(z4["re"] * v(d["converter"]["active_current"]), 3), f(z4["im"] * v(d["converter"]["reactive_current"]), 3),
                   percent(idle["strong"]["change_first_order"], 2), percent(weak(idle)["change_first_order"], 1), percent(weak(idle)["change_exact"], 1),
                   f(v(weak(r)["change_first_order"]), 4), f(v(weak(r)["settled"]["voltage"]), 4, "pu"), f(v(weak(r)["settled"]["share"]), 2),
                   percent(weak(r)["settled"]["raised_by"], 1)]
        self.assertEqual(answers, ["0.80 pu", "12.8 A", "0.894 pu", "14.3 A", "0.0588 + j0.0378 pu", "0.0080 pu", "0.748 pu", "0.756 pu", "0.053", "0.019",
                                   "0.60 %", "20.0 %", "17.1 %", "0.0872", "0.9723 pu", "0.26", "2.2 %"])
        for language in ("en", "zh-CN"):
            for string in answers + ["16.04 A", "11.11 kVA", "0.1111", "(0.98 - v)/0.03"]:
                self.assertIn(string, self.text(language=language))
        # The answers as a reader computes them from the printed numbers.
        self.assertEqual(f(math.sqrt(1.2 ** 2 - 0.8 ** 2), 3), "0.894")
        self.assertEqual((f(0.8 * 16.04, 1), f(0.894 * 16.04, 1)), ("12.8", "14.3"))
        self.assertEqual(f((0.0588 * 0.9 + 0.0378 * 0.504) * 11.11 / 100.0, 4), "0.0080")
        self.assertEqual((f(0.0588 * 0.9, 3), f(0.0378 * 0.504, 3)), ("0.053", "0.019"))
        self.assertEqual((f(100.0 * 0.0537 * 0.1111, 2), f(100.0 * 0.2 * 1.0, 1)), ("0.60", "20.0"))
        voltage = (0.95 + 0.0872 / 0.03 * 0.98) / (1.0 + 0.0872 / 0.03)
        self.assertEqual((f(voltage, 4), f((0.98 - voltage) / 0.03, 2), f(100.0 * (voltage - 0.95), 1)), ("0.9723", "0.26", "2.2"))
        # With no active power the whole rating is reactive power: 0.1111 pu on the common base, 1 pu on its own.
        self.assertAlmostEqual(v(idle["reactive_power"]["common_base"]), 0.1111, places=4)
        self.assertAlmostEqual(v(idle["reactive_power"]["own_base"]), 1.0, places=12)
        # "A fifth of the voltage is no small change": the rule is off by more than a tenth there.
        self.assertGreater(v(weak(idle)["change_first_order"]) - v(weak(idle)["change_exact"]), 0.1 * v(weak(idle)["change_exact"]))

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["currents"]
        values = [f"{voltage:.1f} pu" for voltage in lab.VOLTAGES]
        wanted = []
        for row, value in zip(rows, values):
            shown = readouts(row)
            wanted.append({"readouts": {"en": shown, "zh-CN": shown}, "drawn": shown + [value]})
            self.assertAlmostEqual(v(row["reactive_current_a"]), v(row["reactive_current"]) * nd.converter_rated_current(), places=9)
            self.assertAlmostEqual(v(row["active_power"]), v(row["voltage"]) * v(row["active_current"]) * nd.converter_rating(), places=6)
            self.assertAlmostEqual(v(row["reactive_power"]), v(row["voltage"]) * v(row["reactive_current"]) * nd.converter_rating(), places=6)
        self.frames_show("ps15-dip", values, wanted)
        data = self.manifest("ps15-dip")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(len(data["steps"]), 11)
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "0.7 pu")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.VOLTAGES))
        # Neighbouring frames differ: the marker moves a tenth of the voltage axis, and at least one read-out changes.
        shown = [readouts(row) for row in rows]
        self.assertTrue(all(a != b for a, b in zip(shown, shown[1:])))
        for step in data["steps"]:
            for readout in step["readouts"]:
                self.assertLessEqual(len(readout["value"]["en"]), 24)
        # The step the lesson shows.
        self.assertEqual(readouts(next(row for row in rows if v(row["voltage"]) == 0.7)), ["0.60 pu, 9.6 A", "0.90 pu, 14.4 A", "7.00 kW, 4.67 kvar"])

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        strip = lambda name: re.sub(r"<[^>]+>", "", outputs[f"{figures.OUT}/{name}"]).replace("&#8203;", "")
        for name in ("ps15-network.svg", "ps15-network.zh-CN.narrow.svg"):
            for string in ("0.748 pu", "0.751 pu", "0.756 pu", "0 pu", "0.504 pu", "0.90 pu"):
                self.assertIn(string, strip(name), name)
        for name in ("ps15-ranges.svg", "ps15-ranges.zh-CN.narrow.svg"):
            for string in ("0.9 pu", "5 %", "2 %"):
                self.assertIn(string, strip(name), name)
        # Between the dip threshold and the low edge of the band the figure says what applies.
        self.assertIn("Between 0.9 and 0.95 pu", " ".join(strip("ps15-ranges.svg").split()))
        # The single-line diagram shows one state, with the converter's current: bus 2 at 0.751 pu, as the circuit has it.
        d = self.r["dip"]
        self.assertEqual((f(v(d["with_converter"]["voltage_bus_2"]), 3), f(v(d["with_converter"]["voltage_bus_4"]), 3)), ("0.751", "0.756"))
        # The title of the interactive figure holds in every frame: no reactive current at or above the threshold.
        self.assertTrue(all((v(row["reactive_current"]) > 0.0) == (v(row["voltage"]) < nd.DIP_THRESHOLD) for row in self.r["currents"]))
        self.assertIn("Below the threshold", outputs[f"{figures.OUT}/ps15-dip.svg"])
        for name in ("ps15-divider.svg", "ps15-divider.zh-CN.narrow.svg"):
            for string in ("0.01 + j0.0437", "0.08 + j0.02", "0.04 + j0.01", "0.751 pu", "0.756 pu", "0.748 pu", "1.03 pu", "16.5 A", "0.0588 + j0.0378"):
                self.assertIn(string, strip(name), name)
        for name in ("ps15-volt-var.svg", "ps15-volt-var.zh-CN.narrow.svg"):
            for string in ("4.84 kvar", "10 kW", "0.95 pu", "0.26 %", "8.7 %", "0.9518 pu", "3.44 kvar", "0.71", "0.9723 pu", "1.24 kvar", "0.26", "123"):
                self.assertIn(string, strip(name), name)
        # Every figure says that its data are assumed or that it is a calculation, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)

    def test_the_lesson_links_what_it_builds_on(self):
        en, zh = self.text(), self.text(language="zh-CN")
        for target in ("../network-analysis/symmetrical-fault-currents", "grid-following-converter-and-pll"):
            self.assertIn(f"]({target}.md)", en)
            self.assertIn(f"]({target}.zh-CN.md)", zh)
        # The last lesson written so far: it names a previous lesson and no next one.
        self.assertIn("Previous: [The grid-following converter and its PLL](grid-following-converter-and-pll.md).", en)
        self.assertIn("上一课：[跟网型变换器及其锁相环](grid-following-converter-and-pll.zh-CN.md)。", zh)
        # The currents are an active and a reactive one; the q-axis current of the previous lesson has the other sign.
        for text in (en, zh):
            self.assertEqual(text.count("$$-i_q$$"), 1)
            self.assertNotRegex(text.replace("$$-i_q$$", ""), r"i_\{?[dq]")
            self.assertIn("i_r = \\min", text)
        self.assertIn("电流给定值", zh)
        self.assertNotIn("参考值", zh)
        # Riding through, in its four parts.
        self.assertIn("stay connected, limit the current, support the voltage, and return to the power from before", en)
        self.assertIn("保持并网，限制电流，支撑电压，故障切除后恢复到原来的功率", zh)


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, SCRIPT, ["--place", "500"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "analytical-example")
        self.assertEqual(len(result["currents"]), len(lab.VOLTAGES))
        self.assertEqual(len(result["weak"]), len(nd.WEAK_GRID_RATIOS))
        for bad in (["--place", "-1"], ["--place", "nan"], ["--place", "0"], ["--active-power", "-1"], ["--active-power", "2e4"],
                    ["--undisturbed-voltage", "0.5"], ["--undisturbed-voltage", "inf"]):
            failed = course.run_cli(SCRIPT, *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)

    def test_the_variations_hold_together(self):
        base = lab.analyse()
        # A nearer fault leaves less voltage and asks for more reactive current, up to the limit.
        places = [lab.analyse(place=place)["dip"] for place in (100.0, 200.0, 300.0, 400.0)]
        voltages = [v(row["grid_alone"]["voltage_bus_2"]) for row in places]
        self.assertEqual(voltages, sorted(voltages))
        currents = [v(row["converter"]["reactive_current"]) for row in places]
        self.assertEqual(currents, sorted(currents, reverse=True))
        self.assertTrue(all(v(row["converter"]["current"]) <= nd.CONVERTER_CURRENT_LIMIT + 1e-12 for row in places))
        # With no active power the converter has more reactive power and moves every bus further.
        idle = lab.analyse(active_power=0.0)
        self.assertGreater(v(idle["strong"]["change_first_order"]), v(base["strong"]["change_first_order"]))
        self.assertEqual(v(idle["dip"]["converter"]["active_current"]), 0.0)
        # The weaker the connection, the further the same reactive power moves the voltage and the smaller the share that settles it.
        changes = [v(row["change_first_order"]) for row in base["weak"]]
        shares = [v(row["settled"]["share"]) for row in base["weak"]]
        self.assertEqual(changes, sorted(changes))
        self.assertEqual(shares, sorted(shares, reverse=True))
        # A bus inside the dead band gets no reactive power; a high one makes the converter absorb.
        self.assertEqual(v(lab.analyse(undisturbed=0.99)["strong"]["settled"]["share"]), 0.0)
        high = weak(lab.analyse(undisturbed=1.05))["settled"]
        self.assertLess(v(high["share"]), 0.0)
        self.assertLess(v(high["voltage"]), 1.05)


if __name__ == "__main__":
    unittest.main()
