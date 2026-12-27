"""The lesson "The power-flow problem and the bus admittance matrix" (Power Systems, lesson 5): every number taught is
computed by its lab from the running design, the statements the lesson makes about those numbers hold, every frame of
the interactive figure shows what the lab computes for its round, and the lab keeps its contract."""
import math
import re
import unittest

import lesson_checks as course
from lesson_checks import MINUS, f, v

import network_design as nd  # noqa: E402
import ps_admittance as lab  # noqa: E402
import ps_network  # noqa: E402
import ps05_admittance as figures  # noqa: E402

checks = course.checks


def z(row: dict) -> complex:
    return complex(row["re"], row["im"])


def c(value: complex, digits: int, unit: str = "pu", real_digits: int | None = None) -> str:
    """A complex number as the lesson prints it: '11.76 − j2.94 pu', with a real minus sign."""
    head = f"{value.real:.{digits if real_digits is None else real_digits}f}".replace("-", MINUS)
    return f"{head} {MINUS if value.imag < 0 else '+'} j{abs(value.imag):.{digits}f} {unit}"


class PowerFlowProblem(course.LessonChecks, unittest.TestCase):
    SLUG = "power-flow-problem-and-bus-admittance"
    FOLDER = "curriculum/power-systems/network-analysis"
    MODULE = "ps.power-flow"
    FIGURES = figures
    INTERACTIVE = ("ps05-rounds",)
    # The design: per unit on 100 kVA.
    GIVEN = ["100"]

    @classmethod
    def setUpClass(cls):
        cls.r = lab.analyse()
        cls.twice = lab.analyse(2.0 * nd.LOAD_POWER)

    def y(self, key: str) -> complex:
        return z(self.r["branches"][key]["admittance"])

    def quoted(self) -> list[str]:
        r = self.r
        branch, matrix, hand, rows = r["branches"], r["matrix"], r["by_hand"], r["rounds"]
        return [
            c(z(branch["1-2"]["impedance"]), 5, real_digits=2), c(z(branch["2-3"]["impedance"]), 2), c(z(branch["2-4"]["impedance"]), 2),
            c(self.y("1-2"), 2), c(self.y("2-3"), 2), c(self.y("2-4"), 2),
            c(z(matrix[1][0]), 2), c(z(matrix[1][1]), 2), c(z(matrix[1][2]), 2), c(z(matrix[1][3]), 2), c(z(matrix[2][2]), 2),
            c(z(r["inputs"]["load"]), 4, real_digits=1), c(-z(hand["first_current_of_load"]), 4, real_digits=1),
            f(r["inputs"]["converter"]["re"], 1, "pu"), f(v(r["generator_on"]["power"]) / nd.S_BASE, 1, "pu"),
            c(z(hand["round_1"]["3"]), 4), c(z(hand["round_1"]["4"]), 4), c(z(hand["round_2"]["2"]), 4), c(z(hand["round_2"]["3"]), 4),
            f(hand["round_2"]["3"]["abs"], 3, "pu"), f(r["solution"]["voltage"]["3"]["abs"], 3, "pu"),
            f(v(r["not_linear"]["current_at_nominal"]), 3, "pu"), f(v(r["not_linear"]["current_at_solution"]), 3, "pu"),
            f(v(rows[0]["largest_distance"]), 4, "pu"), f(v(rows[-1]["largest_distance"]), 4, "pu"),
            str(r["solution"]["rounds_needed"]),
        ]

    # ---- the givens are the running design, and the lab restates none of it
    def test_the_givens_are_the_running_design(self):
        self.assertEqual(nd.S_BASE, 100e3)
        self.assertEqual(lab.ROUNDS, tuple(range(11)))
        self.assertEqual(v(self.r["inputs"]["load_power"]), nd.LOAD_POWER)
        self.assertEqual(z(self.r["inputs"]["load"]), nd.load())
        self.assertEqual(z(self.r["inputs"]["converter"]), complex(nd.CONVERTER_POWER / nd.S_BASE, 0.0))
        self.assertEqual(v(self.r["generator_on"]["power"]), nd.G_DISPATCH)
        for (m, n), impedance in nd.branches().items():
            self.assertEqual(z(self.r["branches"][f"{m}-{n}"]["impedance"]), impedance)
        source = (course.ROOT / "labs/power-systems/ps_admittance.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"^[A-Z_]+ = (?!\"|tuple\(range\(11\)\)|list\(nd\.|\[$|\{\(1, 2\): \"T1\")", source, flags=re.M), "a lab restates no parameter of the network")
        for name in ("0.01", "0.04", "0.32", "40e3", "100e3", "11e3"):
            self.assertNotIn(name, re.sub(r'""".*?"""', "", source, flags=re.S), f"the lab holds the number {name}")

    def test_the_plan_s_numbers_come_out_of_the_lab(self):
        r = self.r
        self.assertEqual([f(r["solution"]["voltage"][bus]["abs"], 3, "pu") for bus in "234"], ["0.989 pu", "0.951 pu", "0.993 pu"])
        self.assertEqual((len(r["matrix"]), {len(row) for row in r["matrix"]}), (4, {4}))
        self.assertEqual([row["round"] for row in r["rounds"]], list(range(11)))
        self.assertEqual(self.quoted()[3:6], [f"6.25 {MINUS} j24.21 pu", f"11.76 {MINUS} j2.94 pu", f"23.53 {MINUS} j5.88 pu"])
        self.assertEqual(self.quoted()[15:19], ["0.9641 + j0.0075 pu", "1.0040 + j0.0010 pu", f"0.9933 {MINUS} j0.0007 pu", "0.9560 + j0.0068 pu"])

    # ---- the statements the lesson makes
    def test_the_matrix_is_built_from_the_branches(self):
        r = self.r
        matrix = [[z(entry) for entry in row] for row in r["matrix"]]
        # An admittance is one over the impedance; the transformer's has the magnitude 1 / 0.04.
        for key, row in r["branches"].items():
            self.assertAlmostEqual(z(row["admittance"]) * z(row["impedance"]), 1.0, places=12)
        self.assertAlmostEqual(abs(self.y("1-2")), 1.0 / nd.T1_IMPEDANCE, places=9)
        # A branch adds its admittance to two diagonal entries and subtracts it from the two beside them.
        yt, ya, yb = self.y("1-2"), self.y("2-3"), self.y("2-4")
        by_hand = [[yt, -yt, 0, 0], [-yt, yt + ya + yb, -ya, -yb], [0, -ya, ya, 0], [0, -yb, 0, yb]]
        for i in range(4):
            for j in range(4):
                self.assertAlmostEqual(matrix[i][j], by_hand[i][j], places=12)
        # "Three branches fill ten of its sixteen places, and the rest are zero."
        self.assertEqual((r["non_zero_entries"], sum(not cell for row in r["pattern"] for cell in row)), (10, 6))
        self.assertEqual(len(r["branches"]), 3)
        # It is the matrix of the shared solver, it is symmetric, and without a branch to earth each row adds up to zero.
        shared = ps_network.admittance_matrix()
        for i in range(4):
            self.assertAlmostEqual(sum(matrix[i]), 0.0, places=9)
            for j in range(4):
                self.assertAlmostEqual(matrix[i][j], shared[i][j], places=12)
                self.assertEqual(matrix[i][j], matrix[j][i])
        self.assertTrue(all(r["checks"].values()))
        # The figure colours a cell with the branches that write into it: three on the diagonal of bus 2, none where the entry is zero.
        self.assertEqual(figures.stamps(2, 2), ["s1", "s2", "s3"])
        for i in range(4):
            for j in range(4):
                self.assertEqual(bool(figures.stamps(i + 1, j + 1)), r["pattern"][i][j])

    def test_the_buses_are_classified_and_counted(self):
        base, on = self.r["bus_types"]["base_case"], self.r["bus_types"]["generator_on"]
        self.assertEqual([base["buses"][bus]["type"] for bus in "1234"], ["slack", "PQ", "PQ", "PQ"])
        self.assertEqual([on["buses"][bus]["type"] for bus in "1234"], ["slack", "PV", "PQ", "PQ"])
        self.assertEqual((base["buses"]["2"]["connected"], on["buses"]["2"]["connected"]), ("nothing", "generator set"))
        # Two of four quantities are given at every bus; six unknowns for six equations, five for five.
        for case in (base, on):
            for row in case["buses"].values():
                self.assertEqual((len(row["given"]), len(row["asked"])), (2, 2))
        self.assertEqual((base["unknowns"], base["equations"], on["unknowns"], on["equations"]), (6, 6, 5, 5))
        self.assertEqual(on["buses"]["2"]["given"], ["P", "V"])
        # With the generator set on, the shared solver holds bus 2 at 1 pu with 0.3 pu injected, and its reactive power follows.
        solved = ps_network.solve(ps_network.Case(generator=nd.G_DISPATCH))
        self.assertAlmostEqual(abs(solved["voltage"][2]), 1.0, places=9)
        self.assertAlmostEqual(solved["generator"].real, 0.3, places=8)
        self.assertAlmostEqual(v(self.r["generator_on"]["generator_reactive_power"]), solved["generator"].imag * nd.S_BASE, places=6)
        self.assertEqual(f(v(self.r["generator_on"]["power"]) / nd.S_BASE, 1, "pu"), "0.3 pu")

    def test_the_power_balance_closes_and_is_not_linear(self):
        r = self.r
        matrix = [[z(entry) for entry in row] for row in r["matrix"]]
        voltage = [z(r["solution"]["voltage"][bus]) for bus in "1234"]
        # S_k = V_k (sum of Y V)*: at the solution it is the given power at buses 2, 3 and 4, and what the grid supplies at bus 1.
        for bus, wanted in ((2, 0j), (3, -nd.load()), (4, complex(nd.CONVERTER_POWER / nd.S_BASE, 0.0))):
            current = sum(matrix[bus - 1][m] * voltage[m] for m in range(4))
            self.assertAlmostEqual(voltage[bus - 1] * current.conjugate(), wanted, places=9)
            self.assertAlmostEqual(lab.injected_power(matrix, voltage, bus), wanted, places=9)
        self.assertAlmostEqual(lab.injected_power(matrix, voltage, 1), z(r["solution"]["from_grid"]), places=12)
        self.assertAlmostEqual(z(r["solution"]["from_grid"]), ps_network.solve()["slack"], places=12)
        # The current of a constant-power load is its apparent power over its voltage: more at the lower voltage.
        nl = r["not_linear"]
        self.assertAlmostEqual(v(nl["current_at_nominal"]), abs(nd.load()), places=12)
        self.assertAlmostEqual(v(nl["current_at_solution"]), abs(nd.load()) / abs(voltage[2]), places=12)
        self.assertGreater(v(nl["current_at_solution"]), v(nl["current_at_nominal"]))
        # "Twice the load does not give twice the voltage loss."
        self.assertGreater(v(nl["ratio_of_losses"]), 2.1)
        self.assertAlmostEqual(v(nl["loss_with_twice_the_load"]), 1.0 - abs(ps_network.solve(ps_network.Case(load_power=2.0 * nd.LOAD_POWER))["voltage"][3]), places=12)

    def test_the_rounds_of_substitution(self):
        r = self.r
        rows, hand = r["rounds"], r["by_hand"]
        za, zb = nd.cable_impedance(nd.CABLE_A_LENGTH), nd.cable_impedance(nd.CABLE_B_LENGTH)
        yt, ya, yb = self.y("1-2"), self.y("2-3"), self.y("2-4")
        s3, s4 = -nd.load(), complex(nd.CONVERTER_POWER / nd.S_BASE, 0.0)
        # Round 1 by the formulas of the worked example: bus 2 stays, bus 3 and bus 4 are bus 2 plus z (S / V)*.
        v2 = (yt + ya + yb) / (yt + ya + yb)
        v3 = v2 + za * (s3 / 1.0).conjugate()
        v4 = v2 + zb * (s4 / 1.0).conjugate()
        self.assertEqual(v2, 1.0)
        self.assertAlmostEqual(v3, z(hand["round_1"]["3"]), places=12)
        self.assertAlmostEqual(v4, z(hand["round_1"]["4"]), places=12)
        self.assertAlmostEqual(-(s3 / 1.0).conjugate(), nd.load().conjugate(), places=12)
        # Round 2: bus 2 is the mean of its neighbours weighted with the admittances, then bus 3 and bus 4 again.
        v2 = (yt * 1.0 + ya * v3 + yb * v4) / (yt + ya + yb)
        v3 = v2 + za * (s3 / v3).conjugate()
        v4 = v2 + zb * (s4 / v4).conjugate()
        for bus, value in (("2", v2), ("3", v3), ("4", v4)):
            self.assertAlmostEqual(value, z(hand["round_2"][bus]), places=12)
        # They are the rounds of the shared solver, and so is every row of the lab.
        for k, row in enumerate(rows):
            history = ps_network.solve(sweeps=k)["history"][-1]
            for bus in (1, 2, 3, 4):
                self.assertAlmostEqual(z(row["voltage"][str(bus)]), history[bus - 1], places=12)
        for name, k in (("round_1", 1), ("round_2", 2)):
            for bus in "234":
                self.assertAlmostEqual(z(hand[name][bus]), z(rows[k]["voltage"][bus]), places=12)
        # The general formula of the lesson, V_k <- [(S_k / V_k)* - sum of Y V] / Y_kk, gives the same for bus 3 in round 1.
        matrix = [[z(entry) for entry in row] for row in r["matrix"]]
        general = ((s3 / 1.0).conjugate() - matrix[2][1] * 1.0) / matrix[2][2]
        self.assertAlmostEqual(general, z(hand["round_1"]["3"]), places=12)
        # The distance to the solution falls in every round; after the first, each round removes about a third of it.
        distance = [v(row["largest_distance"]) for row in rows]
        self.assertTrue(all(b < a for a, b in zip(distance, distance[1:])))
        for a, b in zip(distance[1:], distance[2:]):
            self.assertTrue(0.6 < b / a < 0.75, b / a)
        self.assertEqual((f(distance[0], 4, "pu"), f(distance[-1], 4, "pu")), ("0.0488 pu", "0.0005 pu"))
        self.assertEqual(r["solution"]["rounds_needed"], ps_network.solve()["sweeps"])
        self.assertEqual(r["solution"]["rounds_needed"], 63)
        # The default frame is the round the worked example reaches.
        self.assertEqual(figures.DEFAULT_ROUND, 2)

    def test_try_it_and_answers(self):
        r, twice = self.r, self.twice
        # Prediction: with twice the load bus 3 loses more than twice the voltage.
        self.assertEqual(v(twice["inputs"]["load_power"]), 80e3)
        loss, more = 1.0 - r["solution"]["voltage"]["3"]["abs"], 1.0 - twice["solution"]["voltage"]["3"]["abs"]
        self.assertGreater(more, 2.0 * loss)
        self.assertAlmostEqual(more / loss, v(r["not_linear"]["ratio_of_losses"]), places=12)
        # Answer 1: a cable of 0.02 + j0.01 pu. Answer 2: row 4. Answer 3: ten buses. Answer 4: bus 4 in round 2. Answer 5.
        y = 1.0 / complex(0.02, 0.01)
        row4 = [z(entry) for entry in r["matrix"][3]]
        self.assertEqual((row4[0], row4[2]), (0j, 0j))
        slack, pv, pq = 1, 3, 6
        answers = [c(y, 0), c(-y, 0), c(row4[1], 2), c(row4[3], 2), str((pv + pq) + pq), str((pv + pq) + pq),
                   c(z(r["by_hand"]["round_2"]["4"]), 4), f(twice["solution"]["voltage"]["3"]["abs"], 3, "pu"),
                   f(more, 3, "pu"), f(loss, 3, "pu"), f(more / loss, 2)]
        self.assertEqual(slack + pv + pq, 10)
        self.assertEqual(answers, [f"40 {MINUS} j20 pu", f"{MINUS}40 + j20 pu", f"{MINUS}23.53 + j5.88 pu", f"23.53 {MINUS} j5.88 pu", "15", "15",
                                   "0.9973 + j0.0003 pu", "0.895 pu", "0.105 pu", "0.049 pu", "2.15"])
        for language in ("en", "zh-CN"):
            body = self.text(language=language)
            answer_part = body[body.index("<details>"):body.index("</details>")]
            for string in answers:
                self.assertIn(string, answer_part if string != "0.895 pu" else body, language)
            self.assertEqual(len(re.findall(r"(?<![\d.])15 ", answer_part)), 2)
            self.assertIn("ps_admittance.py --load-power 80e3", body)

    # ---- the interactive figure, frame by frame
    def test_every_frame_shows_what_the_lab_computes(self):
        rows = self.r["rounds"]
        values = [f"{k} round" + ("" if k == 1 else "s") for k in lab.ROUNDS]
        wanted = []
        for row in rows:
            readouts = [f(row["voltage"]["3"]["abs"], 4, "pu"), f(v(row["largest_distance"]), 4, "pu"), f(v(row["largest_mismatch"]), 4, "pu")]
            wanted.append({"readouts": {"en": readouts, "zh-CN": readouts}, "drawn": readouts + [str(self.r["solution"]["rounds_needed"])]})
            self.assertLessEqual(max(len(text) for text in readouts), 24)
            # The mismatch of a row is that of the shared solver stopped after that many rounds.
            self.assertAlmostEqual(v(row["largest_mismatch"]), ps_network.solve(sweeps=row["round"])["mismatch"], places=12)
            final = [z(self.r["solution"]["voltage"][bus]) for bus in "1234"]
            self.assertAlmostEqual(v(row["largest_distance"]), max(abs(z(row["voltage"][bus]) - final[int(bus) - 1]) for bus in "1234"), places=12)
        self.frames_show("ps05-rounds", values, wanted)
        data = self.manifest("ps05-rounds")
        self.assertEqual(data["parameter"]["kind"], "range")
        self.assertEqual(len(data["steps"]), 11)
        self.assertEqual(data["steps"][data["default"]]["value"]["en"], "2 rounds")
        self.assertEqual([step["number"] for step in data["steps"]], list(lab.ROUNDS))
        # Each frame says its round in its own language.
        for k, step in zip(lab.ROUNDS, data["steps"]):
            for file, content in self.frame_texts("ps05-rounds", step).items():
                self.assertIn(f"{k} 轮之后" if ".zh-CN" in file else f"after {values[k]}", content, file)
        # The frames differ visibly: the marker of the lower panel moves by more than a tenth of a decade from round to
        # round, and no two neighbouring frames print the same distance or the same voltage of bus 3.
        distance = [v(row["largest_distance"]) for row in rows]
        self.assertTrue(all(math.log10(a / b) > 0.1 for a, b in zip(distance, distance[1:])), "two neighbouring frames differ too little to be seen")
        for a, b in zip(wanted, wanted[1:]):
            self.assertNotEqual(a["drawn"][0], b["drawn"][0])
            self.assertNotEqual(a["drawn"][1], b["drawn"][1])
        # Every plotted point lies inside its panel: nothing is clipped.
        for row in rows:
            for bus in "234":
                self.assertTrue(0.94 < row["voltage"][bus]["abs"] < 1.01)
            self.assertTrue(-3.5 < math.log10(v(row["largest_distance"])) < -1.0)

    def test_figures_show_what_the_lab_computes(self):
        outputs = self.outputs()
        shown = lambda name: checks.visible_text(outputs[f"{figures.OUT}/{name}"])
        r = self.r
        parts = lambda value: [f"{value.real:.2f}".replace("-", MINUS), f"{MINUS if value.imag < 0 else '+'} j{abs(value.imag):.2f}"]
        for name in ("ps05-matrix.svg", "ps05-matrix.zh-CN.narrow.svg"):
            for row in r["matrix"]:
                for entry in row:
                    for string in parts(z(entry)) if z(entry) != 0 else ["0"]:
                        self.assertIn(string, shown(name), name)
            for key in r["branches"]:
                self.assertIn(c(self.y(key), 2, "").strip(), shown(name), name)
            self.assertEqual(len(re.findall(r'class="(?:accent|neutral f)"', outputs[f"{figures.OUT}/{name}"])), r["non_zero_entries"], name)
        for name in ("ps05-branch.svg", "ps05-branch.zh-CN.narrow.svg"):
            for string in [c(self.y("2-3"), 2, "").strip()] + parts(self.y("2-3")) + parts(-self.y("2-3")):
                self.assertIn(string, shown(name), name)
        for name in ("ps05-bus-types.svg", "ps05-bus-types.zh-CN.narrow.svg"):
            load = nd.load()
            for string in (f(-load.real, 1), f(-load.imag, 3), "0.3", "0.1", "PV", "PQ", "0°"):
                self.assertIn(string, shown(name), name)
            # A ring for every unknown: six in the base case and five with the generator set on.
            self.assertEqual(len(re.findall(r'<circle [^>]*class="s2"', outputs[f"{figures.OUT}/{name}"])), 6 + 5 + 1, name)
        for name in ("ps05-balance.svg", "ps05-balance.zh-CN.narrow.svg"):
            for string in (f(r["solution"]["voltage"]["3"]["abs"], 3, "pu"), f(v(r["not_linear"]["current_at_solution"]), 3, "pu"),
                           f(v(r["not_linear"]["current_at_nominal"]), 3, "pu")):
                self.assertIn(string, shown(name), name)
        # Every figure says that its data are assumed or that it is a calculation, in both languages.
        for name in figures.FIGURES:
            self.assertRegex(outputs[f"{figures.OUT}/{name}.svg"], r"(?i)assumed|not a measurement|not measured", name)
            self.assertRegex(outputs[f"{figures.OUT}/{name}.zh-CN.svg"], r"假设|不是测量值", name)

    def test_the_lesson_says_what_the_network_is_and_links_what_exists(self):
        en, zh = self.text(), self.text(language="zh-CN")
        self.assertIn("representative and assumed", en)
        self.assertIn("有代表性的假设值", zh)
        for edition, suffix in ((en, ".md"), (zh, ".zh-CN.md")):
            for target in re.findall(r"\]\(([^)#]+\.md)\)", edition):
                self.assertTrue(target.endswith(suffix) and (target.endswith(".zh-CN.md") == (suffix == ".zh-CN.md")), target)
                if "newton-raphson-power-flow" not in target:   # written in the same batch
                    self.assertTrue((course.ROOT / self.FOLDER / target).resolve().is_file(), target)
        self.assertTrue(en.rstrip().endswith("Next: [Newton-Raphson power flow: voltages, flows and losses](newton-raphson-power-flow.md)."))
        self.assertTrue(zh.rstrip().endswith("下一课：[牛顿-拉夫逊潮流：电压、潮流与损耗](newton-raphson-power-flow.zh-CN.md)。"))
        # Newton's method belongs to the next lesson: it is linked, not taught.
        self.assertNotIn("Jacobian", en)
        self.assertNotIn("雅可比", zh)


class LabContract(unittest.TestCase):
    def test_the_lab_runs_and_refuses(self):
        result = course.lab_runs_and_refuses(self, "labs/power-systems/ps_admittance.py", ["--load-power", "nan"])
        self.assertIn("not a measurement", result["design"])
        self.assertEqual(result["validation_status"], "numerical-simulation")
        self.assertTrue(all(result["checks"].values()))
        for bad in (["--load-power", "-1"], ["--load-power", "inf"], ["--load-power", "400e3"]):
            failed = course.run_cli("labs/power-systems/ps_admittance.py", *bad)
            self.assertEqual(failed.returncode, 2, bad)
            self.assertTrue(failed.stderr.startswith("error: "), failed.stderr)
        # A load the network can carry but not twice: the comparison is left out, the rest stands.
        heavy = lab.analyse(150e3)
        self.assertIsNone(heavy["not_linear"]["ratio_of_losses"])
        self.assertTrue(all(heavy["checks"].values()))
        idle = lab.analyse(0.0)
        self.assertTrue(course.no_nan(idle))


if __name__ == "__main__":
    unittest.main()
